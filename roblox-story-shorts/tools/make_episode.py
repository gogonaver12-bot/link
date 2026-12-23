#!/usr/bin/env python3
"""녹화 없이 쇼츠 완성본 만들기: 대본(json) -> 목소리 -> 3D 블록 장면 렌더 -> 자막 -> 효과음·배경음 -> mp4

  python tools/make_episode.py episodes/ep01.json                # json에 적힌 목소리(sapi=윈도우 기본 음성)
  python tools/make_episode.py episodes/ep01.json --voice edge   # 더 자연스러운 목소리 (pip install edge-tts)
  python tools/make_episode.py episodes/ep01.json --voice none   # 목소리 없이 자막+효과음만

필요: Python 3, pip install numpy pillow, ffmpeg
장면은 각 scene의 "preset"(tools/blockrender.py 의 PRESETS)으로 그려요.
"""
import argparse, json, math, os, subprocess, sys, tempfile, wave
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import blockrender as br
import storyscene as ss
from check_episode import check
from assemble import caption_png, make_voice, run, duration

ROOT = Path(__file__).resolve().parent.parent
FPS = 30
SR = 44100


_IMG_CACHE = {}


def kenburns(sc, t, dur):
    """AI 그림 한 장을 천천히 확대·이동 + 흔들림·번쩍임·페이드로 움직이게."""
    path = ROOT / sc["image"]
    if path not in _IMG_CACHE:
        im = Image.open(path).convert("RGB")
        # 9:16로 맞춰 자르고 여유 있게 키우기
        w, h = im.size
        tw = int(h * 9 / 16)
        if w > tw:
            im = im.crop(((w - tw) // 2, 0, (w - tw) // 2 + tw, h))
        else:
            th = int(w * 16 / 9); im = im.crop((0, max(0, (h - th) // 2), w, max(0, (h - th) // 2) + min(h, th)))
        _IMG_CACHE[path] = im.resize((int(br.W * 1.25), int(br.H * 1.25)), Image.LANCZOS)
    big = _IMG_CACHE[path]
    k = t / dur
    e = br.ease(k)
    mv = sc.get("move", "in")
    z0, z1 = {"in": (1.0, 1.14), "out": (1.14, 1.0), "left": (1.08, 1.08), "right": (1.08, 1.08),
              "up": (1.08, 1.1), "down": (1.1, 1.08), "punch": (1.0, 1.2)}.get(mv, (1.0, 1.14))
    if mv == "punch":
        e = 1 - (1 - k) ** 4
    z = z0 + (z1 - z0) * e
    cw, ch = big.size[0] / 1.25 / z, big.size[1] / 1.25 / z
    cx, cy = big.size[0] / 2, big.size[1] / 2
    fx, fy = sc.get("focus", [0.5, 0.45])
    cx += (fx - 0.5) * (big.size[0] - cw) * e
    cy += (fy - 0.5) * (big.size[1] - ch) * e
    if mv == "left":
        cx += (0.5 - e) * (big.size[0] - cw) * 0.8
    elif mv == "right":
        cx -= (0.5 - e) * (big.size[0] - cw) * 0.8
    elif mv == "up":
        cy += (0.5 - e) * (big.size[1] - ch) * 0.8
    elif mv == "down":
        cy -= (0.5 - e) * (big.size[1] - ch) * 0.8
    sh = sc.get("shake")
    if sh and sh[0] <= k <= sh[1]:
        cx += math.sin(t * 53) * 14; cy += math.cos(t * 41) * 14
    cx = min(max(cx, cw / 2), big.size[0] - cw / 2); cy = min(max(cy, ch / 2), big.size[1] - ch / 2)
    frame = big.crop((int(cx - cw / 2), int(cy - ch / 2), int(cx + cw / 2), int(cy + ch / 2))).resize((br.W, br.H), Image.BILINEAR)
    arr = np.asarray(frame).astype(np.float32)
    if sc.get("flash") is not None:
        a = max(0.0, 1 - abs(k - sc["flash"]) / 0.05) * 0.5
        arr = arr * (1 - a) + 255 * a
    if sc.get("glow"):  # 속성 색으로 화면 숨쉬기
        col = np.array(sc["glow"], np.float32)
        arr = arr + col * (0.06 + 0.05 * math.sin(t * 5))
    if sc.get("fade_out"):
        arr *= 1 - br.ease((k - 0.75) / 0.25) * 0.9
    if k < 0.08 and sc.get("fade_in", True):  # 장면 시작 살짝 밝아지기
        arr *= 0.55 + 0.45 * (k / 0.08)
    # 가장자리 어둡게 + 아래쪽 자막 받침 그라데이션
    arr *= _VIG
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def _vignette():
    yy, xx = np.mgrid[0:br.H, 0:br.W]
    v = 1 - 0.35 * (((xx - br.W / 2) / (br.W * 0.8)) ** 2 + ((yy - br.H / 2) / (br.H * 0.75)) ** 2)
    band = np.clip((yy - br.H * 0.55) / (br.H * 0.3), 0, 1) * 0.35
    return (np.clip(v, 0.4, 1) * (1 - band))[:, :, None].astype(np.float32)


_VIG = _vignette()


def scene_frame(sc, t, dur):
    if "image" in sc and (ROOT / sc["image"]).exists():
        return kenburns(sc, t, dur)
    return ss.render_frame(sc, t, dur) if "set" in sc else br.render_frame(sc["preset"], t, dur)


def render_scene(job):
    sc, dur, tmp = job
    cap = Image.open(Path(tmp) / f"{sc['id']}_cap.png").convert("RGBA")
    out = Path(tmp) / f"{sc['id']}_v.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{br.W}x{br.H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", str(out)],
                         stdin=subprocess.PIPE)
    n = int(round(dur * FPS))
    for i in range(n):
        t = i / FPS
        frame = scene_frame(sc, t, dur).convert("RGBA")
        # 자막은 첫 0.15초 동안 살짝 떠오르게
        a = min(1.0, t / 0.15)
        c = cap if a >= 1 else Image.fromarray((np.asarray(cap) * [1, 1, 1, a]).astype(np.uint8))
        frame.alpha_composite(c)
        p.stdin.write(frame.convert("RGB").tobytes())
    p.stdin.close(); p.wait()
    return str(out)


# ---------- 효과음·배경음 (전부 코드로 합성, 저작권 걱정 없음) ----------
def env(n, a=0.01, r=0.3):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / r)


def tone(f, secs, r=0.5, a=0.01):
    n = int(secs * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * f * t) * env(n, a, r)


def noise(secs, lo=200, hi=3000, seed=0):
    n = int(secs * SR)
    x = np.random.default_rng(seed).standard_normal(n)
    X = np.fft.rfft(x); fr = np.fft.rfftfreq(n, 1 / SR)
    X[(fr < lo) | (fr > hi)] = 0
    y = np.fft.irfft(X, n)
    return y / (np.abs(y).max() + 1e-9)


def sfx(name, dur):
    if name == "heart":
        out = np.zeros(int((max(dur, 2.0) + 0.6) * SR))
        for b in np.arange(0, max(dur, 2.0) - 0.3, 0.75):
            for off, a in ((0, 1.0), (0.16, 0.7)):
                s = int((b + off) * SR); tt = np.arange(int(0.18 * SR)) / SR
                out[s:s + len(tt)] += a * 0.6 * np.sin(2 * np.pi * 55 * tt) * np.exp(-tt * 22)
        return out
    if name == "siren":
        tt = np.arange(int(max(dur, 2.0) * SR)) / SR
        f = 600 + 250 * np.sin(2 * np.pi * 0.8 * tt)
        return 0.12 * np.sin(2 * np.pi * np.cumsum(f) / SR)
    if name == "splash":
        tt = np.arange(int(1.2 * SR)) / SR
        nz = np.random.default_rng(5).standard_normal(len(tt))
        nz = np.convolve(nz, np.ones(6) / 6, mode="same")
        return 0.5 * nz * np.exp(-tt * 4) * (1 - np.exp(-tt * 60))
    if name == "coins":
        out = np.zeros(int(1.6 * SR)); rng = np.random.default_rng(3)
        for i in range(14):
            s = int(rng.uniform(0, 1.2) * SR); tt = np.arange(int(0.25 * SR)) / SR; f = rng.uniform(2200, 3600)
            out[s:s + len(tt)] += 0.12 * np.sin(2 * np.pi * f * tt) * np.exp(-tt * 18)
        return out
    if name == "glitch":
        tt = np.arange(int(0.9 * SR)) / SR
        sq = np.sign(np.sin(2 * np.pi * (180 + 900 * (np.floor(tt * 24) % 3)) * tt))
        return 0.18 * sq * (np.floor(tt * 30) % 2) * np.exp(-tt * 2)
    if name == "scream":
        tt = np.arange(int(1.0 * SR)) / SR
        f = 900 + 300 * np.sin(2 * np.pi * 7 * tt) + 400 * tt
        nz = np.random.default_rng(9).standard_normal(len(tt)) * 0.3
        return 0.22 * (np.sin(2 * np.pi * np.cumsum(f) / SR) + nz) * np.exp(-tt * 2.5) * (1 - np.exp(-tt * 30))
    if name == "creak":
        tt = np.arange(int(1.0 * SR)) / SR
        f = 140 + 60 * np.sin(2 * np.pi * 1.3 * tt)
        return 0.2 * np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * np.exp(-tt * 2) * (0.5 + 0.5 * np.sin(2 * np.pi * 37 * tt))
    if name == "fanfare":
        out = np.zeros(int(2.0 * SR))
        for i, f in enumerate((523, 659, 784, 1046)):
            s = int(i * 0.14 * SR); tt = np.arange(int(1.2 * SR)) / SR
            seg = 0.16 * (np.sin(2 * np.pi * f * tt) + 0.4 * np.sin(2 * np.pi * 2 * f * tt)) * np.exp(-tt * 2.5)
            out[s:s + len(seg)] += seg[:len(out) - s]
        return out
    if name == "chime":
        return 0.35 * sum(tone(f, 2.5, 0.8) for f in (880, 1320, 1760)) / 3
    if name == "chime3":
        out = np.zeros(int(dur * SR))
        for i, f in enumerate((523, 659, 784)):
            s = 0.35 * (tone(f, 1.5, 0.5) + 0.5 * tone(f * 2, 1.5, 0.3))
            st = int(i * dur / 3 * SR); out[st:st + len(s)] += s[:len(out) - st]
        return out
    if name == "steps":
        out = np.zeros(int(dur * SR)); k = noise(0.08, 80, 900, 1) * env(int(0.08 * SR), 0.002, 0.03)
        for i in range(int(dur / 0.45)):
            st = int((0.2 + i * 0.45) * SR)
            if st + len(k) < len(out): out[st:st + len(k)] += 0.4 * k
        return out
    if name == "powerdown":
        n = int(2.2 * SR); t = np.arange(n) / SR
        f = 600 * np.exp(-t * 1.6)
        return 0.3 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.2) * np.minimum(1, t / 0.6)
    if name == "murmur":
        n = int(dur * SR); t = np.arange(n) / SR
        return 0.18 * noise(dur, 250, 1200, 2) * (0.6 + 0.4 * np.sin(2 * np.pi * 3.1 * t) ** 2)
    if name == "whoosh":
        n = int(1.0 * SR); t = np.arange(n) / SR
        return 0.35 * noise(1.0, 300, 4000, 3) * np.sin(np.pi * t / 1.0) ** 2
    if name == "laugh":
        out = np.zeros(int(dur * SR)); rng = np.random.default_rng(4)
        for i in range(int(dur / 0.16)):
            f = rng.uniform(260, 420); s = 0.12 * tone(f, 0.12, 0.05) * (1 + 0.5 * tone(f * 2, 0.12, 0.04))
            st = int((0.1 + i * 0.16 + rng.uniform(0, 0.05)) * SR)
            if st + len(s) < len(out): out[st:st + len(s)] += s
        return out + 0.08 * noise(dur, 300, 1500, 5)
    if name == "fire":
        n = int(dur * SR); t = np.arange(n) / SR
        start = 0.3 * dur
        body = 0.3 * noise(dur, 100, 2500, 6) * np.clip((t - start) / 0.3, 0, 1)
        crack = (np.random.default_rng(7).random(n) > 0.9993) * np.clip((t - start), 0, 1)
        whoosh = np.zeros(n); w = sfx("whoosh", 1.0); st = int(start * SR); whoosh[st:st + len(w)] = w[:n - st]
        return body + 0.6 * crack + whoosh
    if name == "ice":
        out = 0.25 * noise(1.2, 3000, 9000, 9) * env(int(1.2 * SR), 0.005, 0.25)
        for i, f in enumerate((1568, 2093, 2637, 3136)):
            s = 0.12 * tone(f, 1.2, 0.35); st = int(i * 0.07 * SR); out[st:st + len(s)] += s[:len(out) - st]
        return out
    if name == "knock":   # 똑똑똑: 나무문 두드리는 소리 세 번
        out = np.zeros(int(max(dur, 1.4) * SR)); n = int(0.09 * SR); tt = np.arange(n) / SR
        k = (0.8 * np.sin(2 * np.pi * 180 * tt) + 0.4 * np.sin(2 * np.pi * 410 * tt)) * np.exp(-tt * 55)
        k += 0.25 * np.random.default_rng(3).standard_normal(n) * np.exp(-tt * 120)
        for b in (0.05, 0.28, 0.51):
            st = int(b * SR); out[st:st + n] += k[:len(out) - st]
        return out
    if name == "shove":
        out = np.zeros(int(dur * SR)); st = int(dur * 0.58 * SR)
        k = 0.7 * np.sin(2 * np.pi * 70 * np.arange(int(0.3 * SR)) / SR) * env(int(0.3 * SR), 0.003, 0.08)
        out[st:st + len(k)] += k[:len(out) - st]
        return out
    if name == "sting":
        n = int(2.0 * SR); t = np.arange(n) / SR
        return 0.25 * (np.sin(2 * np.pi * 110 * t) + np.sin(2 * np.pi * 155.6 * t) + 0.5 * np.sin(2 * np.pi * 233 * t)) * np.exp(-t * 1.3) * np.minimum(1, t / 0.02)
    if name == "boom":
        n = int(3 * SR); t = np.arange(n) / SR
        return 0.6 * np.sin(2 * np.pi * 55 * t) * np.exp(-t * 1.5) + 0.2 * noise(3, 30, 200, 8) * np.exp(-t * 2)
    return np.zeros(1)


def music(total, style="calm"):
    n = int(total * SR); t = np.arange(n) / SR
    if style == "dark":   # 공포·긴장: 낮은 드론 + 맥박
        out = 0.06 * np.sin(2 * np.pi * 55 * t) + 0.04 * np.sin(2 * np.pi * 58.3 * t) + 0.03 * np.sin(2 * np.pi * 82.4 * t)
        gate = (np.sin(2 * np.pi * 1.2 * t) > 0.92).astype(float)
        onset = np.maximum(0, np.diff(gate, prepend=0))   # 박마다 한 번만(예전엔 덩어리를 통째로 더해 소리가 찢어졌음)
        env = np.convolve(onset, np.exp(-np.arange(int(0.35 * SR)) / (0.07 * SR)))[:n]
        out += 0.14 * env * np.sin(2 * np.pi * 45 * t)
        return out * (0.8 + 0.2 * np.sin(2 * np.pi * 0.11 * t))
    if style == "upbeat":   # 밝은 비트
        out = np.zeros(n)
        beat = 60 / 112
        for b in np.arange(0, total, beat):
            s = int(b * SR); tt = np.arange(int(0.25 * SR)) / SR
            k = 0.35 * np.sin(2 * np.pi * (60 + 80 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 14)
            out[s:s + len(k)] += k[:n - s]
        chords = [(261.6, 329.6, 392), (220, 261.6, 329.6), (174.6, 220, 261.6), (196, 246.9, 293.7)]
        for i in range(int(total / 2) + 1):
            a, b2 = int(i * 2 * SR), min(n, int((i + 1) * 2 * SR))
            if a >= n: break
            tt = t[a:b2] - i * 2
            for f in chords[i % 4]:
                out[a:b2] += 0.03 * np.sin(2 * np.pi * f * tt) * np.exp(-tt * 0.8)
        return out
    chords = [(110, 130.8, 164.8), (87.3, 110, 130.8), (98, 123.5, 146.8), (82.4, 103.8, 123.5)]
    out = np.zeros(n)
    seg = 4.0
    for i in range(int(total / seg) + 1):
        a, b = int(i * seg * SR), min(n, int((i + 1) * seg * SR) + SR // 2)
        if a >= n: break
        tt = t[a:b] - i * seg
        e = np.minimum(1, tt / 0.8) * np.minimum(1, (seg + 0.5 - tt) / 0.8).clip(0, 1)
        for f in chords[i % 4]:
            out[a:b] += 0.05 * e * (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * f * 2.003 * tt))
    return out * (0.85 + 0.15 * np.sin(2 * np.pi * 0.2 * t))


def read_wav(path):
    mono = str(path) + ".m.wav"
    run(["ffmpeg", "-y", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), mono])
    with wave.open(mono) as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16) / 32768.0


def preview(ep):
    thumbs = []
    for sc in ep["scenes"]:
        d = 4.0
        img = scene_frame(sc, d * 0.6, d)
        thumbs.append(img.resize((270, 480)))
    cols = 5
    rows = (len(thumbs) + cols - 1) // cols
    sheet = Image.new("RGB", (270 * cols, 480 * rows), (20, 20, 24))
    for i, im in enumerate(thumbs):
        sheet.paste(im, ((i % cols) * 270, (i // cols) * 480))
    (ROOT / "out").mkdir(exist_ok=True)
    out = ROOT / "out" / f"ep{ep['episode']:02d}_preview.png"
    sheet.save(out)
    print("미리보기:", out)


def thumbnail(ep, path):
    from assemble import font, outlined
    from PIL import ImageDraw
    import textwrap
    sc = ep["scenes"][ep.get("thumb_scene", len(ep["scenes"]) - 1)]
    img = scene_frame(sc, 0.0, 4.0).convert("RGB")
    arr = np.asarray(img).astype(np.float32)
    yy = np.arange(br.H)[:, None, None]
    arr *= np.clip(0.35 + yy / (br.H * 0.45), 0, 1)  # 위쪽 어둡게 → 제목 잘 보이게
    img = Image.fromarray(arr.astype(np.uint8))
    d = ImageDraw.Draw(img)
    title = ep.get("thumb_text") or ep["title"].split("｜")[0]
    outlined(d, (540, 300), "\n".join(textwrap.wrap(title, 9)), font(108), (255, 226, 70), stroke=14)
    outlined(d, (540, 1810), f"{ep['series']} #{ep['episode']}", font(64), (255, 255, 255), stroke=9)
    img.save(path)


def thumbnail_from_frame(ep, video, path):
    """완성 영상의 한 장면 프레임 위에 제목을 얹은 썸네일."""
    from assemble import font, outlined
    from PIL import ImageDraw
    import textwrap
    t = ep.get("thumb_time", 2.0)
    fr = Path(str(path) + ".frame.png")
    run(["ffmpeg", "-y", "-v", "error", "-ss", str(t), "-i", str(video), "-frames:v", "1", str(fr)])
    img = Image.open(fr).convert("RGB")
    arr = np.asarray(img).astype(np.float32)
    yy = np.arange(img.size[1])[:, None, None]
    arr *= np.clip(0.35 + yy / (img.size[1] * 0.45), 0, 1)
    img = Image.fromarray(arr.astype(np.uint8)); d = ImageDraw.Draw(img)
    title = ep.get("thumb_text") or ep["title"].split("｜")[0]
    outlined(d, (540, 300), "\n".join(textwrap.wrap(title, 9)), font(108), (255, 226, 70), stroke=14)
    outlined(d, (540, 1810), f"{ep['series']} #{ep['episode']}", font(64), (255, 255, 255), stroke=9)
    img.save(path); fr.unlink()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("--voice", choices=["sapi", "edge", "wav", "none"])
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument("--preview", action="store_true", help="장면마다 한 장씩 미리보기 그림만 만들기(빠름)")
    a = ap.parse_args()
    ep = json.loads(Path(a.episode).read_text(encoding="utf-8"))
    problems = check(ep)
    for pr in problems:
        print("검사:", pr)
    if any(pr.startswith("오류") for pr in problems):
        sys.exit("대본 오류를 먼저 고쳐 주세요")
    if a.preview:
        return preview(ep)
    backend = a.voice or ep.get("voice", {}).get("backend", "none")
    tmp = Path(tempfile.mkdtemp(prefix="rss_"))
    durs, voices = [], []
    for sc in ep["scenes"]:
        if backend == "none":
            d = max(2.8, len(sc["line"]) * 0.14 + 0.6); v = None
        else:
            wav = make_voice(sc, backend, ep.get("voice", {}), tmp)
            v = read_wav(wav); d = len(v) / SR + 0.4
        durs.append(d); voices.append(v)
        caption_png(sc, tmp / f"{sc['id']}_cap.png")
    print(f"장면 {len(durs)}개, 총 {sum(durs):.1f}초, 렌더 시작 (작업자 {a.workers})")
    with Pool(a.workers) as pool:
        parts = pool.map(render_scene, [(sc, d, str(tmp)) for sc, d in zip(ep["scenes"], durs)])
    (tmp / "list.txt").write_text("".join(f"file '{Path(p).as_posix()}'\n" for p in parts), encoding="utf-8")
    video = tmp / "video.mp4"
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(tmp / "list.txt"), "-c", "copy", str(video)])
    total = sum(durs)
    mix = music(total) * (0.6 if backend != "none" else 1.0)
    t0 = 0.0
    for sc, d, v in zip(ep["scenes"], durs, voices):
        st = int(t0 * SR)
        for name in sc.get("sfx", []):
            s = sfx(name, d) * (0.7 if backend != "none" else 1.0)
            mix[st:st + len(s)] += s[:len(mix) - st]
        if v is not None:
            st2 = int((t0 + 0.15) * SR)
            mix[st2:st2 + len(v)] += 0.95 * v[:len(mix) - st2]
        t0 += d
    mix = mix / max(1.0, np.abs(mix).max() / 0.95)
    aud = tmp / "audio.wav"
    with wave.open(str(aud), "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())
    (ROOT / "out").mkdir(exist_ok=True)
    final = ROOT / "out" / f"ep{ep['episode']:02d}_{'novoice' if backend == 'none' else backend}.mp4"
    run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-i", str(aud), "-c:v", "copy",
         "-c:a", "aac", "-b:a", "160k", "-ac", "2", "-shortest", str(final)])
    thumbnail(ep, final.with_suffix(".jpg"))
    (final.with_suffix(".txt")).write_text(
        ep["title"] + "\n\n" + "\n".join(s["line"] for s in ep["scenes"]) + "\n\n#로블록스 #스토리 #열일곱의구슬 #쇼츠",
        encoding="utf-8")
    print(f"완성: {final}  ({duration(final):.1f}초)  썸네일·제목 파일도 같이 만들었어요")


if __name__ == "__main__":
    main()
