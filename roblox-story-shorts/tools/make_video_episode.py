#!/usr/bin/env python3
"""영상 클립으로 쇼츠 조립 (정지 그림 없음).
episodes/epXX_video.json + clips/epXX/<id>.mp4  ->  out/epXX_video.mp4

  python tools/make_video_episode.py episodes/ep01_video.json [--voice none|sapi|edge]

- 각 장면 길이 = 대사(목소리) 길이와 클립 길이 중 긴 쪽에 맞춰 클립을 자연스럽게 늦추거나 자름
- 9:16(1080x1920)로 맞추고, 굵은 자막·화자 이름표·효과음·배경음(클립 원래 소리 작게) 합성
"""
import argparse, json, subprocess, sys, tempfile, wave
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from assemble import caption_png, make_voice, run, duration
from make_episode import sfx, music, read_wav, SR, thumbnail_from_frame


from PIL import Image, ImageDraw
from assemble import font, outlined


def title_bar_png(ep, path):
    """참고 쇼츠 방식: 위쪽 검은 띠에 제목 두 줄(흰 줄 + 노란 줄)이 영상 내내 고정."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    l1, l2 = ep.get("title_bar", [ep["title"].split("｜")[0], ""])
    d.rectangle([0, 0, W, 330], fill=(0, 0, 0, 255))
    size = 92
    while size > 50 and max(d.textlength(l1, font=font(size)), d.textlength(l2, font=font(size))) > W - 80:
        size -= 4
    f = font(size)
    d.text((W // 2, 120), l1, font=f, fill=(255, 255, 255), anchor="mm")
    d.text((W // 2, 235), l2, font=f, fill=(255, 222, 40), anchor="mm")
    img.save(path)


def chunks(line, maxlen=9):
    words, out, cur = line.split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > maxlen:
            out.append(cur); cur = w
        else:
            cur = (cur + " " + w).strip()
    if cur:
        out.append(cur)
    return out


def words_png(words, upto, speaker, path):
    """단어가 하나씩 뜨는 자막: 지금까지 나온 단어만 그리고, 방금 나온 단어는 노란색. 전체 줄 기준으로 가운데 고정."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    y = int(H * 0.76)   # 아래쪽 (쇼츠 하단 버튼 위)
    if speaker:
        lab = font(54); tw = d.textlength(speaker, font=lab)
        d.rounded_rectangle([W // 2 - tw / 2 - 28, y - 150, W // 2 + tw / 2 + 28, y - 70], radius=20,
                            fill=(255, 205, 40, 245), outline=(0, 0, 0, 255), width=5)
        d.text((W // 2, y - 110), speaker, font=lab, fill=(25, 20, 15), anchor="mm")
    f = font(104)
    space = d.textlength(" ", font=f)
    widths = [d.textlength(w, font=f) for w in words]
    total = sum(widths) + space * (len(words) - 1)
    x = W / 2 - total / 2
    for i, w in enumerate(words):
        if i <= upto:
            col = (255, 222, 40) if i == upto and len(words) > 1 else (255, 255, 255)
            d.text((x, y), w, font=f, fill=col, anchor="lm", stroke_width=14, stroke_fill=(0, 0, 0))
        x += widths[i] + space
    img.save(path)


def chunk_png(text, speaker, path):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    y = int(H * 0.76)   # 아래쪽 (쇼츠 하단 버튼 위)
    if speaker:
        lab = font(54); tw = d.textlength(speaker, font=lab)
        d.rounded_rectangle([W // 2 - tw / 2 - 28, y - 150, W // 2 + tw / 2 + 28, y - 70], radius=20,
                            fill=(255, 205, 40, 245), outline=(0, 0, 0, 255), width=5)
        d.text((W // 2, y - 110), speaker, font=lab, fill=(25, 20, 15), anchor="mm")
    outlined(d, (W // 2, y), text, font(104), (255, 255, 255), stroke=14)
    img.save(path)

ROOT = Path(__file__).resolve().parent.parent
W, H = 1080, 1920


def clean_voice(v):
    """앞뒤 무음을 잘라내고 10ms 페이드로 '툭' 소리 없애기."""
    import numpy as np
    a = np.abs(v); th = max(0.01, a.max() * 0.03)
    idx = np.where(a > th)[0]
    if len(idx):
        v = v[max(0, idx[0] - int(0.03 * SR)): idx[-1] + int(0.06 * SR)]
    n = min(len(v) // 2, int(0.012 * SR))
    if n > 0:
        v = v.copy(); v[:n] *= np.linspace(0, 1, n); v[-n:] *= np.linspace(1, 0, n)
    return v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("--voice", choices=["sapi", "edge", "wav", "none"])
    a = ap.parse_args()
    ep = json.loads(Path(a.episode).read_text(encoding="utf-8"))
    backend = a.voice or ep.get("voice", {}).get("backend", "none")
    tag = f"ep{ep['episode']:02d}"
    cdir = ROOT / "clips" / ep.get("clip_tag", tag)
    tmp = Path(tempfile.mkdtemp(prefix="rsv_"))
    parts, durs, voices = [], [], []
    for sc in ep["scenes"]:
        clip = cdir / f"{sc['id']}.mp4"
        if not clip.exists():
            sys.exit(f"영상 클립이 없어요: {clip}")
        cd = duration(clip)
        if backend == "none":
            v = None; need = sc.get("dur") or max(2.8, len(sc["line"]) * 0.14 + 0.6)
        else:
            if not sc["line"].strip():
                v = None; need = sc.get("dur", 1.4)
            else:
                cfg = dict(ep.get("voice", {})); cfg["dir"] = ep.get("clip_tag", tag)
                wav = make_voice(sc, backend, cfg, tmp)
                v = clean_voice(read_wav(wav)); need = len(v) / SR + 0.45
                need = max(need, min(sc.get("dur", need), need + 0.6))
        d = max(need, min(cd, need + 1.5)) if cd >= need else need
        speed = cd / d if cd < d else 1.0  # 클립이 짧으면 살짝 느리게(최대 0.7배까지)
        speed = max(speed, 0.7)
        d = min(d, cd / speed)
        durs.append(d); voices.append(v)
        out = tmp / f"{sc['id']}.mp4"
        bar = tmp / "bar.png"
        if not bar.exists():
            title_bar_png(ep, bar)
        # 대사를 2~4단어 조각으로 나눠 글자 수 비율로 시간 배분
        cs = chunks(sc["line"]) if sc["line"].strip() else []
        t = sc.get("cap_at", 0.08 if d < 2 else 0.15)
        talk = d - t - 0.1
        if v is not None:
            t = 0.15; talk = min(d - t - 0.05, len(v) / SR + 0.05)
        tot = sum(len(c) for c in cs) or 1
        inputs, filt, last = ["-i", str(clip), "-i", str(bar)], [], "b"
        filt.append(f"[0:v]setpts=PTS/{speed},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps=30,setsar=1[b]")
        k_in = 2
        for ci, c in enumerate(cs):
            dt = talk * len(c) / tot
            t1 = d if ci == len(cs) - 1 else t + dt
            ws = c.split()
            wtot = sum(len(w) for w in ws)
            ta = t
            for wi in range(len(ws)):
                tb = t1 if wi == len(ws) - 1 else ta + (t1 - t) * min(0.6, 0.6 * len(ws[wi]) / max(1, wtot)) * (len(ws) / max(1, len(ws)))
                pth = tmp / f"{sc['id']}_c{ci}_{wi}.png"
                words_png(ws, wi, sc.get("speaker") if ci == 0 else None, pth)
                inputs += ["-i", str(pth)]
                filt.append(f"[{last}][{k_in}:v]overlay=0:0:enable='between(t,{ta:.2f},{tb:.2f})'[o{k_in}]")
                last = f"o{k_in}"; k_in += 1; ta = tb
            t = t1
        filt.append(f"[{last}][1:v]overlay=0:0[v]")
        sc["_chunks"] = cs
        run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(filt),
             "-map", "[v]", "-t", f"{d:.2f}", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
             "-pix_fmt", "yuv420p", str(out)])
        # 클립 원래 소리(있으면)
        ca = tmp / f"{sc['id']}_a.wav"
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(clip), "-vn", "-ac", "1", "-ar", str(SR),
                            "-af", f"atempo={max(0.5, speed):.3f}", "-t", f"{d:.2f}", str(ca)], capture_output=True)
        parts.append((out, ca if r.returncode == 0 and ca.exists() else None))
        print("장면", sc["id"], f"{d:.1f}초 (클립 {cd:.1f}초, 속도 {speed:.2f})")
    lst = tmp / "list.txt"
    lst.write_text("".join(f"file '{p.as_posix()}'\n" for p, _ in parts), encoding="utf-8")
    video = tmp / "video.mp4"
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(video)])
    total = sum(durs)
    mus = music(total, ep.get("music", "calm")) * 0.5
    mix = np.zeros_like(mus); venv = np.zeros_like(mus)
    t0 = 0.0
    for sc, d, v, (_, ca) in zip(ep["scenes"], durs, voices, parts):
        st = int(t0 * SR)
        if ca:
            with wave.open(str(ca)) as w:
                amb = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16) / 32768.0
            mix[st:st + len(amb)] += 0.35 * amb[:len(mix) - st]
        if sc.get("mute"):  # 정적: 배경음 끊기
            a0, a1 = st, min(len(mix), int((t0 + d) * SR))
            env = np.ones(a1 - a0); r = min(len(env), int(0.08 * SR)); env[-r:] = np.linspace(0, 1, r)
            mus[a0:a1] *= 1 - env
        for name in sc.get("sfx", []):
            off = 0.0
            if "@" in name:
                name, o = name.split("@"); off = float(o)
            s = sfx(name, d) * sc.get("sfx_gain", 0.55)
            nf = min(len(s) // 2, int(0.015 * SR))
            if nf > 0:
                s = s.copy(); s[:nf] *= np.linspace(0, 1, nf); s[-nf:] *= np.linspace(1, 0, nf)
            s2 = st + int(off * SR)
            mix[s2:s2 + len(s)] += s[:max(0, len(mix) - s2)]
        if v is not None:
            s2 = int((t0 + 0.15) * SR); mix[s2:s2 + len(v)] += 0.95 * v[:len(mix) - s2]
            venv[s2:s2 + len(v)] = 1.0
        t0 += d
    k = int(0.2 * SR); venv = np.convolve(venv, np.ones(k) / k, mode="same")
    mix += mus * (1 - 0.75 * venv)   # 목소리 나올 때 배경음 줄이기
    mix = mix / max(1.0, np.abs(mix).max() / 0.95)
    aud = tmp / "audio.wav"
    with wave.open(str(aud), "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())
    (ROOT / "out").mkdir(exist_ok=True)
    final = ROOT / "out" / f"{tag}_{ep.get('out_name', 'video')}_{backend}.mp4"
    run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-i", str(aud), "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac",
         "-b:a", "160k", "-ac", "2", "-shortest", str(final)])
    thumbnail_from_frame(ep, final, final.with_suffix(".jpg"))
    final.with_suffix(".txt").write_text(ep["title"] + "\n\n" + "\n".join(s["line"] for s in ep["scenes"]), encoding="utf-8")
    print(f"완성: {final} ({duration(final):.1f}초)")


if __name__ == "__main__":
    main()
