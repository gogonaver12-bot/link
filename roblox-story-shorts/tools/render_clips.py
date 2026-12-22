#!/usr/bin/env python3
"""대본의 scene3d 설명으로 블록 3D 장면을 컷마다 움직이는 영상 클립으로 렌더 (녹화·다운로드 없이).
  python tools/render_clips.py episodes/ep01_video.json   -> clips/ep01/v01.mp4 ...
"""
import json, os, subprocess, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import storyscene as ss
import blockrender as br

ROOT = Path(__file__).resolve().parent.parent
FPS = 30


STYLE = "roblox"


def render(job):
    spec, dur, out, style, fps = job
    br.STYLE = style
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{br.W}x{br.H}",
                          "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                          "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for i in range(int(round(dur * fps))):
        p.stdin.write(ss.render_frame(spec, i / fps, dur).convert("RGB").tobytes())
    p.stdin.close(); p.wait()
    return out


def main():
    ep = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    d = ROOT / "clips" / ep.get("clip_tag", f"ep{ep['episode']:02d}"); d.mkdir(parents=True, exist_ok=True)
    only = set(sys.argv[2:])
    jobs = [(sc["scene3d"], sc.get("rec", 6), str(d / f"{sc['id']}.mp4"), ep.get("style", "roblox"), ep.get("fps", 30))
            for sc in ep["scenes"] if not only or sc["id"] in only]
    with Pool(max(1, (os.cpu_count() or 2))) as pool:
        for o in pool.imap(render, jobs):
            print("렌더 완료:", Path(o).name)


if __name__ == "__main__":
    main()
