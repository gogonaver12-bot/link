"""게임 영상 분석 준비: 영상(유튜브·Steam 트레일러·파일) → 장면 사진 + 한 장 요약(콘택트 시트) + 자막.

사용: python tools/game/video_frames.py <URL|파일> [--every 4] [--max 36] [--out research/video]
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


def main():
    p = argparse.ArgumentParser()
    p.add_argument("src"); p.add_argument("--every", type=float, default=4)
    p.add_argument("--max", type=int, default=36); p.add_argument("--out", default="research/video")
    a = p.parse_args()
    d = Path(a.out) / hashlib.md5(a.src.encode()).hexdigest()[:10]
    (d / "frames").mkdir(parents=True, exist_ok=True)
    src, subs = fetch(a.src, d)
    dur = duration(src)
    step = max(a.every, dur / a.max) if dur else a.every
    r = run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-vf", f"fps=1/{step:.2f},scale=640:-2",
             "-frames:v", str(a.max), str(d / "frames" / "f%03d.jpg")])
    frames = sorted((d / "frames").glob("*.jpg"))
    if not frames:
        sys.exit("장면 추출 실패: " + r.stderr[-300:])
    # 콘택트 시트: 6장씩 한 장(3x2)
    for i in range(0, len(frames), 6):
        part = frames[i:i + 6]
        n = len(part)
        if n == 1:
            shutil.copy(part[0], d / f"sheet_{i // 6 + 1:02d}.jpg")
            continue
        ins = sum([["-i", str(f)] for f in part], [])
        layout = "|".join(f"{'0' if k % 3 == 0 else '+'.join(['w0'] * (k % 3))}_{'0' if k // 3 == 0 else 'h0'}" for k in range(n))
        run(["ffmpeg", "-y", "-loglevel", "error", *ins, "-filter_complex",
             f"{''.join(f'[{k}:v]' for k in range(n))}xstack=inputs={n}:layout={layout}:fill=black",
             str(d / f"sheet_{i // 6 + 1:02d}.jpg")])
    if subs:
        text = re.sub(r"\d+\n[\d:,]+ --> [\d:,]+\n", "", subs)
        (d / "subs.txt").write_text(re.sub(r"\n{2,}", "\n", text)[:20000], encoding="utf-8")
    info = {"src": a.src, "duration_s": round(dur, 1), "every_s": round(step, 2), "frames": len(frames),
            "sheets": sorted(p.name for p in d.glob("sheet_*.jpg")), "subs": bool(subs)}
    (d / "index.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"✅ 장면 {len(frames)}장 ({step:.1f}초 간격), 요약 {len(info['sheets'])}장 → {d}")


if __name__ == "__main__":
    main()
