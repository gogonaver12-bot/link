"""영상 보기·듣기 도구: 장면 전환과 효과음 시각을 제대로 찾는지 (ffmpeg로 만든 테스트 영상)."""
import json, shutil, subprocess, sys
from pathlib import Path
import pytest

pytestmark = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg 없음")
TOOL = Path(__file__).resolve().parents[1] / "tools" / "game" / "video_frames.py"


def test_scene_and_sound(tmp_path):
    v = tmp_path / "t.mp4"
    cols = ["red", "blue", "green", "white", "black", "yellow", "purple", "orange"]
    ins = sum([["-f", "lavfi", "-i", f"color={c}:s=160x120:d=1.5:r=10"] for c in cols], [])
    beep = ["-f", "lavfi", "-i", "aevalsrc='0.9*sin(2*PI*800*t)*between(mod(t\\,3)\\,1\\,1.15)':d=12:s=8000"]
    cat = "".join(f"[{i}:v]" for i in range(len(cols))) + f"concat=n={len(cols)}:v=1:a=0[v]"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *ins, *beep, "-filter_complex", cat,
                    "-map", "[v]", "-map", f"{len(cols)}:a", "-shortest", str(v)], check=True)
    out = tmp_path / "o"
    r = subprocess.run([sys.executable, str(TOOL), str(v), "--out", str(out)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    info = json.loads(next(out.glob("*/index.json")).read_text(encoding="utf-8"))
    assert info["mode"] == "smart" and 7 <= info["frames"] <= 9  # 색이 8번 바뀜, 같은 화면 반복은 버림
    assert all(abs(t - 1.5 * k) <= 0.5 for k, t in enumerate(info["times_s"]))
    tl = (next(out.glob("*/timeline.md"))).read_text(encoding="utf-8")
    assert tl.count("\n") >= info["frames"] + 2 and "dB" in tl
    hits = [h["t"] for h in info["sound_hits"]]
    assert any(abs(h - 1.0) < .25 for h in hits) and any(abs(h - 4.0) < .25 for h in hits)
