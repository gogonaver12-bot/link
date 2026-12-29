#!/usr/bin/env python3
"""영상 클립으로 쇼츠 조립 (정지 그림 없음).
episodes/epXX_video.json + clips/epXX/<id>.mp4  ->  out/epXX_video.mp4

  python tools/make_video_episode.py episodes/ep01_video.json [--voice none|sapi|edge]

- 각 장면 길이 = 대사(목소리) 길이와 클립 길이 중 긴 쪽에 맞춰 클립을 자연스럽게 늦추거나 자름
- 9:16(1080x1920)로 맞추고, 굵은 자막·화자 이름표·효과음·배경음(클립 원래 소리 작게) 합성
"""
import argparse, json, re, subprocess, sys, tempfile, wave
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
    if ep.get("style2") == "infocard":   # 정보 카드형: 제목 2줄을 위 16~22%에 고정, 둘째 줄은 주황 + 'N화'
        for y in range(0, 500):
            a = 255 if y < 380 else int(255 * (1 - (y - 380) / 120))
            d.line([(0, y), (W, y)], fill=(8, 10, 22, a))
        l2 = (l2 + f" {ep['episode']}화").strip()
        size = 84
        while size > 50 and max(d.textlength(l1, font=cap_font(size - 16)), d.textlength(l2, font=cap_font(size))) > W - 150:
            size -= 4
        d.text((W // 2, 300), l1, font=cap_font(size - 16), fill=(255, 255, 255), anchor="mm")
        d.text((W // 2, 398), l2, font=cap_font(size), fill=(255, 138, 42), anchor="mm", stroke_width=3, stroke_fill=(8, 10, 22))
        img.save(path); return
    d.rectangle([0, 0, W, 400], fill=(0, 0, 0, 255))
    size = 80
    while size > 50 and max(d.textlength(l1, font=cap_font(size)), d.textlength(l2, font=cap_font(size))) > W - 160:
        size -= 4
    f = cap_font(size)
    d.text((W // 2, 270), l1, font=f, fill=(255, 255, 255), anchor="mm")
    d.text((W // 2, 358), l2, font=f, fill=(255, 222, 40), anchor="mm")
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


# ---- 깔끔한 자막 (민님 12-22 "자막을 좀 깔끔하게"): 구절 단위로 한 번에, 흰 굵은 고딕 + 얇은 외곽선 + 그림자, 최대 2줄, 화면 안전 영역 ----
CAP_FONTS = [("/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc", 1), ("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", 1),
             (str(Path(__file__).resolve().parents[2] / "shorts_factory/assets/BlackHanSans.ttf"), 0)]
CAP_Y = int(1920 * 0.585)   # 쇼츠 안전 영역(위 12%·아래 25%·오른쪽 12% 비움) 안
LINE_MAX = 11
GRADE = "eq=contrast=1.07:saturation=1.14:gamma=1.06,colorbalance=rs=-0.03:bs=0.05:rh=0.05:bh=-0.04"   # 쇼츠식 색감: 그림자는 푸르게, 밝은 곳은 따뜻하게
LOOK = GRADE
HL = set()   # 노란색으로 강조할 단어(에피소드 hl)
DET = {'열', '백', '일', '그', '이', '저', '내', '제', '한', '두', '세', '네', '새', '첫', '각', '몇', '딱', '안', '못', '질', '할', '될', '날'}


def cap_font(size):
    from PIL import ImageFont
    import os
    for f, i in CAP_FONTS:
        if os.path.exists(f):
            return ImageFont.truetype(f, size, index=i)
    return font(size)


def phrases(line):
    """문장부호에서 끊고, 한 줄 13자 넘으면 두 줄, 두 줄도 넘으면 조각을 나눔. 끝의 마침표·쉼표는 뺌."""
    import re
    parts = [p.strip() for p in re.split(r"(?<=[,.?!…])\s+", line.strip()) if p.strip()]
    merged = []
    for p in parts:   # 짧은 조각은 한 줄 안에서 합침
        if merged and len(merged[-1]) + 1 + len(p) <= LINE_MAX:
            merged[-1] = merged[-1] + " " + p
        else:
            merged.append(p)
    parts = [re.sub(r"(?<![.])\.(?=\s)", "", p) for p in merged]
    out = []
    def best2(ws):   # 두 줄로 나눌 때 줄 길이가 가장 고르게
        best = None
        for i in range(1, len(ws)):
            a, b = " ".join(ws[:i]), " ".join(ws[i:])
            m = max(len(a), len(b)) + (4 if ws[i - 1] in DET else 0) + (0 if ws[i] in DET else (3 if len(ws[i]) == 1 else (1 if len(ws[i]) == 2 else 0)))
            if best is None or m < best[0]:
                best = (m, a + "\n" + b)
        return best
    for p in parts:
        ws = p.split()
        if len(p) <= LINE_MAX or len(ws) == 1:
            out.append(p); continue
        b2 = best2(ws)
        if b2 and b2[0] <= LINE_MAX + 2:
            out.append(b2[1]); continue
        cur, piece = [], []
        for w in ws:   # 너무 길면 두 줄씩 조각으로
            if len(" ".join(cur + [w])) > LINE_MAX * 2 and cur:
                piece.append(cur); cur = [w]
            else:
                cur.append(w)
        piece.append(cur)
        for pc in piece:
            t = " ".join(pc)
            out.append(t if len(t) <= LINE_MAX else best2(pc)[1])
    clean = lambda t: re.sub(r"[.,]+$", "", re.sub(r"[.,]+\n", "\n", t))
    return [clean(o) for o in out if clean(o)]


def chunk_caps(line):
    """정보 카드형: 쉼표·마침표에서 먼저 끊고, 2~4어절 덩어리로 나눈다(관형어 뒤에선 안 끊음)."""
    out = []
    for part in re.split(r"[.,!?…]+\s*", line):
        ws = part.split()
        if not ws: continue
        n = len(ws); best = {0: (0, [])}
        for i in range(1, n + 1):
            for j in range(max(0, i - 4), i):
                if j not in best: continue
                seg = ws[j:i]; txt = " ".join(seg)
                c = best[j][0] + 10 + max(0, len(txt) - 9) * 4 + (6 if len(seg) == 1 and n > 1 else 0)
                if i < n and seg[-1] in DET: c += 20
                if i < n and len(ws[i]) == 1: c += 8
                if i not in best or c < best[i][0]: best[i] = (c, best[j][1] + [txt])
        out += best[n][1]
    return out


def box_cap_png(text, speaker, path, scale=1.0):
    """정보 카드형 자막: 진한 반투명 둥근 상자 위 흰 굵은 글자, 강조어는 주황."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    fs = int(84 * scale); ws = text.split(" ")
    while True:
        f = cap_font(fs); sp = d.textlength(" ", font=f)
        wl = [d.textlength(w, font=f) for w in ws]; tw = sum(wl) + sp * (len(ws) - 1)
        if tw <= W - 200 or fs < 50: break
        fs -= 4
    hgt = fs + 44
    d.rounded_rectangle([W / 2 - tw / 2 - 34, CAP_Y - hgt / 2, W / 2 + tw / 2 + 34, CAP_Y + hgt / 2], radius=hgt // 2, fill=(10, 12, 26, 190))
    x = W / 2 - tw / 2
    for w, wd in zip(ws, wl):
        core = w.strip("?!,.…")
        col = (255, 138, 42, 255) if (any(h and h in core for h in HL) or re.search(r"\d", core)) else (255, 255, 255, 255)
        d.text((x, CAP_Y), w, font=f, fill=col, anchor="lm")
        x += wd + sp
    if speaker:
        lf = cap_font(40); sw = d.textlength(speaker, font=lf); y0 = CAP_Y - hgt / 2 - 70
        d.rounded_rectangle([W // 2 - sw / 2 - 24, y0, W // 2 + sw / 2 + 24, y0 + 56], radius=28, fill=(255, 217, 61, 235))
        d.text((W // 2, y0 + 28), speaker, font=lf, fill=(20, 20, 24), anchor="mm")
    img.save(path)


def clean_cap_png(text, speaker, path, scale=1.0):
    from PIL import ImageFilter
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    f = cap_font(int(76 * scale))
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ds = ImageDraw.Draw(sh)
    ds.multiline_text((W // 2, CAP_Y + 6), text, font=f, fill=(0, 0, 0, 170), anchor="mm", align="center", spacing=20,
                      stroke_width=7, stroke_fill=(0, 0, 0, 170))
    img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(7)))
    d = ImageDraw.Draw(img)
    lines = text.split("\n"); lh = int(76 * scale) + 20
    y0 = CAP_Y - (len(lines) - 1) * lh / 2
    for li, ln in enumerate(lines):
        ws = ln.split(" "); sp = d.textlength(" ", font=f)
        wl = [d.textlength(w, font=f) for w in ws]; x = W / 2 - (sum(wl) + sp * (len(ws) - 1)) / 2
        for w, wd in zip(ws, wl):
            core = w.strip("?!,.…")
            col = (255, 217, 61, 255) if any(h and h in core for h in HL) else (255, 255, 255, 255)
            d.text((x, y0 + li * lh), w, font=f, fill=col, anchor="lm", stroke_width=7, stroke_fill=(10, 10, 14, 255))
            x += wd + sp
    if speaker:
        top = d.multiline_textbbox((W // 2, CAP_Y), text, font=f, anchor="mm", align="center", spacing=20, stroke_width=7)[1]
        lf = cap_font(40); tw = d.textlength(speaker, font=lf)
        y0 = top - 74
        d.rounded_rectangle([W // 2 - tw / 2 - 24, y0, W // 2 + tw / 2 + 24, y0 + 58], radius=29, fill=(14, 14, 18, 200))
        d.text((W // 2, y0 + 29), speaker, font=lf, fill=(255, 217, 61), anchor="mm")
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
    HL.clear(); HL.update(ep.get("hl", []))
    global LOOK
    lk = ep.get("look", {}); w = float(lk.get("warm", 0)); sat = float(lk.get("sat", 1.14))
    LOOK = (f"eq=contrast=1.07:saturation={sat}:gamma=1.06,"
            f"colorbalance=rs={-0.03 + w:.3f}:bs={0.05 - w:.3f}:rh={0.05 + w:.3f}:bh={-0.04 - w:.3f}")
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
                v = clean_voice(read_wav(wav)); need = len(v) / SR + 0.32
                need = max(need, min(sc.get("dur", need), need + 0.6))
                if sc.get("voice_raw"):   # 다시 편집본: 장면 소리 통째(자르지 않고 장면 길이 그대로)
                    v = read_wav(wav); need = len(v) / SR
        d = max(need, min(cd, need + 1.5)) if cd >= need else need
        speed = cd / d if cd < d else 1.0  # 클립이 짧으면 살짝 느리게(최대 0.7배까지)
        speed = max(speed, 0.7)
        d = min(d, cd / speed)
        durs.append(d); voices.append(v)
        out = tmp / f"{sc['id']}.mp4"
        bar = tmp / "bar.png"
        if not bar.exists():
            title_bar_png(ep, bar)
        # 대사를 구절 조각으로 나눠 글자 수 비율로 시간 배분 (조각마다 한 번에 표시)
        IC = ep.get("style2") == "infocard"
        cs = (chunk_caps(sc["line"]) if IC else phrases(sc["line"])) if sc["line"].strip() else []
        t = sc.get("cap_at", 0.08 if d < 2 else 0.15)
        talk = d - t - 0.1
        if v is not None:
            t = 0.15; talk = min(d - t - 0.05, len(v) / SR + 0.05)
        tot = sum(len(c) for c in cs) or 1
        inputs, filt, last = ["-i", str(clip), "-i", str(bar)], [], "b"
        filt.append(f"[0:v]setpts=PTS/{speed},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps=30,setsar=1,{LOOK}[b]")
        k_in = 2
        for ci, c in enumerate(cs):
            dt = talk * len(c) / tot
            t1 = d if ci == len(cs) - 1 else t + dt
            # 톡 튀어나오는 자막: 0.05초씩 1.16배 → 1.06배 → 1배
            steps = [(1.16, t, min(t1, t + 0.05)), (1.06, min(t1, t + 0.05), min(t1, t + 0.10)), (1.0, min(t1, t + 0.10), t1)]
            for si, (scl, a0, a1) in enumerate(steps):
                if a1 - a0 <= 0.001:
                    continue
                pth = tmp / f"{sc['id']}_c{ci}_{si}.png"
                (box_cap_png if IC else clean_cap_png)(c, sc.get("speaker") if ci == 0 else None, pth, scale=scl)
                inputs += ["-i", str(pth)]
                filt.append(f"[{last}][{k_in}:v]overlay=0:0:enable='between(t,{a0:.3f},{a1:.3f})'[o{k_in}]")
                last = f"o{k_in}"; k_in += 1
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
    mus = np.zeros(int(total * SR)) if ep.get("music") == "none" else music(total, ep.get("music", "calm")) * 0.5   # none: 소리 통째로 가져온 다시 편집본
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
            s2 = int((t0 + sc.get("voice_at", 0.15)) * SR); mix[s2:s2 + len(v)] += sc.get("voice_gain", 0.95) * v[:len(mix) - s2]
            venv[s2:s2 + len(v)] = 1.0
        t0 += d
    k = int(0.2 * SR); venv = np.convolve(venv, np.ones(k) / k, mode="same")
    tl = min(len(mus), int(3.0 * SR)); mus[-tl:] *= np.linspace(1.0, 1.8, tl)   # 끝 3초 소리 살리기(성장 규칙: 끝까지 소리)
    mix += mus * (1 - 0.75 * venv)   # 목소리 나올 때 배경음 줄이기
    w_ = sfx("whoosh", 0.6) * 0.22; e0 = max(0, len(mix) - len(w_))   # 끝→처음 반복 이음새에 휙
    mix[e0:e0 + len(w_)] += w_[:len(mix) - e0]
    fo = min(len(mix), int(0.15 * SR)); mix[-fo:] *= np.linspace(1, 0, fo)   # 끝 '틱' 소리 없게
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
