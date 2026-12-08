"""게임 영상 분석 준비: 영상(유튜브·Steam 트레일러·파일) → 장면 사진 + 한 장 요약(콘택트 시트) + 자막.

사용: python tools/game/video_frames.py <URL|파일> [--max 36] [--mode smart|interval] [--thr 7] [--out research/video]
  smart(기본): 화면이 실제로 바뀐 순간만 골라 같은 화면 반복을 버림(컷·느린 전환 모두).
  --audio(기본 켜짐): 효과음·쿵 소리 시각을 sound_hits에 기록, 시트에 SOUND 표시. --no-audio로 끔.
  결과: sheet_*.jpg(번호·시각 표시), timeline.md(장면·소리·자막 시간표), index.json.
  (아이디어: bradautomates/claude-video·Leonxlnx/earshot, MIT — 코드는 ffmpeg·Pillow로 직접 작성)
결과 폴더의 sheet.jpg를 Claude가 보고 skills/game-video-analysis.md 형식으로 분석한다.
"""
import argparse, hashlib, json, re, shutil, subprocess, sys
from pathlib import Path


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def fetch(src, d):
    """유튜브 등은 yt-dlp(480p 이하)로 받고, 파일·직접 영상 주소는 그대로 쓴다."""
    if Path(src).exists() or re.search(r"\.(m3u8|mp4|webm|mkv|mov)(\?|$)|steamstatic", src):
        return src, ""
    if not shutil.which("yt-dlp"):
        sys.exit("yt-dlp 없음: pip install yt-dlp")
    js = ["--js-runtimes", "node"] if shutil.which("node") else []
    r = run(["yt-dlp", *js, "-f", "bv*[height<=480]+ba/b[height<=480]/b", "--write-auto-subs", "--write-subs",
             "--sub-langs", "ko,en", "--convert-subs", "srt", "--max-filesize", "300M",
             "-o", str(d / "video.%(ext)s"), "--print-json", "--no-simulate", src])
    if r.returncode != 0:
        sys.exit("다운로드 실패(로그인·봇 확인일 수 있음). 영상을 PC에서 받아 파일 경로로 다시 실행:\n" + r.stderr[-400:])
    meta = json.loads(r.stdout.strip().splitlines()[-1])
    (d / "meta.json").write_text(json.dumps({k: meta.get(k) for k in
        ("title", "uploader", "duration", "view_count", "like_count", "upload_date", "webpage_url")},
        ensure_ascii=False, indent=1), encoding="utf-8")
    vid = next(p for p in d.glob("video.*") if p.suffix not in (".srt", ".vtt"))
    subs = "\n".join(p.read_text(encoding="utf-8", errors="ignore") for p in d.glob("*.srt"))
    return str(vid), subs


def duration(src):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src])
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def sound_hits(src, top=20):
    """소리 지도: 0.1초마다 음량을 재서 주변보다 갑자기 커지는 순간(효과음·쿵 소리)을 초 단위로 찾는다.
    (아이디어: Leonxlnx/earshot, MIT — 코드는 ffmpeg로 직접 작성)"""
    r = run(["ffmpeg", "-hide_banner", "-nostats", "-loglevel", "error", "-i", src, "-vn", "-af",
             "aresample=8000,asetnsamples=800,astats=metadata=1:reset=1,"
             "ametadata=print:key=lavfi.astats.Overall.RMS_level:file=-", "-f", "null", "-"])
    t, lv = [], []
    for a, b in re.findall(r"pts_time:([\d.]+)\s+lavfi\.astats\.Overall\.RMS_level=(-?[\d.]+|-inf)", r.stdout + r.stderr):
        t.append(float(a)); lv.append(-90.0 if b == "-inf" else max(-90.0, float(b)))
    hits = []
    for i in range(len(lv)):
        base = sorted(lv[max(0, i - 10):i] or [lv[i]])[len(lv[max(0, i - 10):i] or [0]) // 2]
        jump = lv[i] - base
        if jump >= 8 and lv[i] > -35 and (not hits or t[i] - hits[-1][0] >= 0.4):
            hits.append((round(t[i], 1), round(jump, 1), round(lv[i], 1)))
    hits.sort(key=lambda h: -h[1])
    return sorted(hits[:top]), (round(sum(lv) / len(lv), 1) if lv else None)


def smart_frames(src, d, dur, mx, thr):
    """장면 고르기: 촘촘히 뽑은 후보 사진을 서로 비교해 화면이 실제로 바뀐 순간만 남긴다.
    컷 전환뿐 아니라 천천히 바뀌는 화면(자막·UI 애니메이션)도 잡고, 같은 화면 반복은 버린다."""
    import numpy as np
    from PIL import Image
    cand = d / "cand"
    shutil.rmtree(cand, ignore_errors=True); cand.mkdir()
    fps = min(4.0, max(0.5, 240 / dur)) if dur else 1.0
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-vf", f"fps={fps:.3f},scale=640:-2", "-q:v", "3",
         str(cand / "c%04d.jpg")])
    files = sorted(cand.glob("*.jpg"))
    if not files:
        return [], []
    sig = lambda f: np.asarray(Image.open(f).convert("L").resize((36, 64)), dtype=np.float32)
    keep, scores, last = [0], [255.0], sig(files[0])
    gap = max(0.6, dur / (mx * 3)) if dur else 0.6
    for k in range(1, len(files)):
        cur = sig(files[k])
        diff = float(np.abs(cur - last).mean())
        if diff >= thr and (k - keep[-1]) / fps >= gap:
            keep.append(k); scores.append(diff); last = cur
    if len(keep) > mx:  # 너무 많으면 변화가 큰 순서로 남기되 첫 장면은 유지
        best = sorted(sorted(range(1, len(keep)), key=lambda q: -scores[q])[:mx - 1])
        keep = [keep[0]] + [keep[q] for q in best]
    out = []
    for n, k in enumerate(keep, 1):
        f = d / "frames" / f"f{n:03d}.jpg"
        shutil.copy(files[k], f); out.append(f)
    shutil.rmtree(cand, ignore_errors=True)
    return out, [round((k + .5) / fps, 1) for k in keep]


def parse_srt(text):
    cues = []
    for m in re.finditer(r"(\d+):(\d+):(\d+)[,.](\d+) --> (\d+):(\d+):(\d+)[,.](\d+)\s*\n(.*?)(?:\n\n|\Z)", text, re.S):
        g = [int(x) for x in m.groups()[:8]]
        cues.append((g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000, g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000,
                     re.sub(r"<[^>]+>|\s+", " ", m.group(9)).strip()))
    return cues


def sheets(d, frames, times, hits):
    """콘택트 시트: 6장(3x2)씩, 각 장면에 번호·시각·소리 표시(♪)를 찍는다."""
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.load_default(size=26)
    hit_t = [h[0] for h in hits]
    for s in d.glob("sheet_*.jpg"):
        s.unlink()
    for i in range(0, len(frames), 6):
        part = [Image.open(f).convert("RGB") for f in frames[i:i + 6]]
        w, h = part[0].size
        cols = min(3, len(part)); rows = (len(part) + 2) // 3
        sh = Image.new("RGB", (w * cols, h * rows))
        for k, im in enumerate(part):
            im = im.resize((w, h)); dr = ImageDraw.Draw(im)
            t = times[i + k]
            snd = any(abs(t - x) <= 1.0 for x in hit_t)
            label = f"#{i + k + 1}  {int(t // 60)}:{t % 60:04.1f}" + ("  SOUND" if snd else "")
            dr.rectangle([0, 0, 22 + 15 * len(label), 40], fill=(200, 40, 30) if snd else (0, 0, 0))
            dr.text((10, 6), label, fill=(255, 255, 255), font=font)
            sh.paste(im, ((k % 3) * w, (k // 3) * h))
        sh.save(d / f"sheet_{i // 6 + 1:02d}.jpg", quality=88)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("src"); p.add_argument("--max", type=int, default=36)
    p.add_argument("--mode", choices=["smart", "interval"], default="smart")
    p.add_argument("--every", type=float, default=4, help="interval 모드 간격(초)")
    p.add_argument("--thr", type=float, default=7.0, help="smart 모드 화면 변화 기준(0~255, 낮을수록 많이)")
    p.add_argument("--audio", action=argparse.BooleanOptionalAction, default=True)
    p.add_argument("--out", default="research/video")
    a = p.parse_args()
    d = Path(a.out) / hashlib.md5(a.src.encode()).hexdigest()[:10]
    shutil.rmtree(d / "frames", ignore_errors=True)
    (d / "frames").mkdir(parents=True, exist_ok=True)
    src, subs = fetch(a.src, d)
    dur = duration(src)
    frames, times, mode = [], [], a.mode
    if a.mode == "smart":
        frames, times = smart_frames(src, d, dur, a.max, a.thr)
        if len(frames) < 4:  # 화면이 거의 안 바뀌는 영상
            for f in frames:
                f.unlink()
            frames, mode = [], "interval"
    if not frames:
        step = max(a.every, dur / a.max) if dur else a.every
        r = run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-vf", f"fps=1/{step:.2f},scale=640:-2",
                 "-frames:v", str(a.max), str(d / "frames" / "f%03d.jpg")])
        frames = sorted((d / "frames").glob("*.jpg"))
        times = [round(step * (k + .5), 1) for k in range(len(frames))]
        if not frames:
            sys.exit("장면 추출 실패: " + r.stderr[-300:])
    hits, avg = sound_hits(src) if a.audio else ([], None)
    sheets(d, frames, times, hits)
    cues = parse_srt(subs) if subs else []
    if subs:
        (d / "subs.txt").write_text("\n".join(c[2] for c in cues)[:20000] or subs[:20000], encoding="utf-8")
    # 타임라인: 장면·자막·소리를 한 줄 시간표로 (Claude가 장면마다 무슨 말·소리인지 같이 봄)
    lines = ["| # | 시각 | 소리 | 자막 |", "|---|---|---|---|"]
    for k, t in enumerate(times):
        nxt = times[k + 1] if k + 1 < len(times) else dur or t + 4
        sd = " ".join(f"{h[0]}s(+{h[1]:.0f}dB)" for h in hits if t - .5 <= h[0] < nxt - .5)
        tx = " / ".join(c[2] for c in cues if c[1] > t and c[0] < nxt)[:160]
        lines.append(f"| {k + 1} | {int(t // 60)}:{t % 60:04.1f} | {sd} | {tx} |")
    (d / "timeline.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    info = {"src": a.src, "duration_s": round(dur, 1), "mode": mode, "times_s": times, "frames": len(frames),
            "cuts_per_10s": round(len(frames) / dur * 10, 1) if dur else None,
            "sound_hits": [{"t": h[0], "jump_db": h[1], "level_db": h[2]} for h in hits], "avg_level_db": avg,
            "sheets": sorted(p.name for p in d.glob("sheet_*.jpg")), "subs": bool(subs), "timeline": "timeline.md"}
    (d / "index.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"✅ 장면 {len(frames)}장 ({mode}), 요약 {len(info['sheets'])}장, 소리 포인트 {len(hits)}개 → {d}")
    if hits:
        print("🔊 " + " · ".join(f"{h[0]}초(+{h[1]}dB)" for h in hits))


if __name__ == "__main__":
    main()
