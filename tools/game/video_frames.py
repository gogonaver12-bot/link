"""게임 영상 분석 준비: 영상(유튜브·Steam 트레일러·파일) → 장면 사진 + 한 장 요약(콘택트 시트) + 자막.

사용: python tools/game/video_frames.py <URL|파일> [--scene 0.3] [--every 4] [--max 36] [--out research/video]
  --audio(기본 켜짐): 효과음·쿵 소리가 터지는 시각(초)을 index.json sound_hits에 기록. --no-audio로 끔.
  --scene: 장면이 바뀌는 순간만 뽑는다(같은 화면 반복 제거, 각 장면 시각 기록). 0이면 일정 간격.
  (장면 전환 방식 아이디어: bradautomates/claude-video, MIT — 코드는 직접 작성)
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


def main():
    p = argparse.ArgumentParser()
    p.add_argument("src"); p.add_argument("--every", type=float, default=4)
    p.add_argument("--max", type=int, default=36); p.add_argument("--scene", type=float, default=0.3); p.add_argument("--audio", action=argparse.BooleanOptionalAction, default=True); p.add_argument("--out", default="research/video")
    a = p.parse_args()
    d = Path(a.out) / hashlib.md5(a.src.encode()).hexdigest()[:10]
    (d / "frames").mkdir(parents=True, exist_ok=True)
    src, subs = fetch(a.src, d)
    dur = duration(src)
    step = max(a.every, dur / a.max) if dur else a.every
    times = []
    if a.scene > 0:  # 장면 전환 + 최소 간격(같은 장면 반복 방지)
        gap = max(0.8, dur / (a.max * 2)) if dur else 0.8
        r = run(["ffmpeg", "-y", "-i", src, "-vf",
                 f"select='eq(n\\,0)+gt(scene\\,{a.scene})*gte(t-prev_selected_t\\,{gap:.2f})',showinfo,scale=640:-2",
                 "-fps_mode", "vfr", "-frames:v", str(a.max), str(d / "frames" / "f%03d.jpg")])
        times = [round(float(t), 1) for t in re.findall(r"pts_time:([\d.]+)", r.stderr)]
        if len(times) < 6:  # 장면 전환이 거의 없는 영상은 일정 간격으로
            for f in (d / "frames").glob("*.jpg"):
                f.unlink()
            times = []
    if not times:
        r = run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-vf", f"fps=1/{step:.2f},scale=640:-2",
                 "-frames:v", str(a.max), str(d / "frames" / "f%03d.jpg")])
    frames = sorted((d / "frames").glob("*.jpg"))
    if not times:
        times = [round(step * (k + .5), 1) for k in range(len(frames))]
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
    hits, avg = sound_hits(src) if a.audio else ([], None)
    if subs:
        text = re.sub(r"\d+\n[\d:,]+ --> [\d:,]+\n", "", subs)
        (d / "subs.txt").write_text(re.sub(r"\n{2,}", "\n", text)[:20000], encoding="utf-8")
    info = {"src": a.src, "duration_s": round(dur, 1), "mode": "scene" if a.scene > 0 and len(times) == len(frames) and times[:1] == [0.0] else "interval",
            "times_s": times[:len(frames)], "frames": len(frames),
            "sound_hits": [{"t": h[0], "jump_db": h[1], "level_db": h[2]} for h in hits], "avg_level_db": avg,
            "sheets": sorted(p.name for p in d.glob("sheet_*.jpg")), "subs": bool(subs)}
    (d / "index.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"✅ 장면 {len(frames)}장 ({info['mode']}), 요약 {len(info['sheets'])}장, 소리 포인트 {len(hits)}개 → {d}")
    if hits:
        print("🔊 " + " · ".join(f"{h[0]}초(+{h[1]}dB)" for h in hits))


if __name__ == "__main__":
    main()
