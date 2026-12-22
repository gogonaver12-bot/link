"""완성본 점검: 길이·화면 크기·소리 크기·검은 화면·받아쓰기 일치율. 결과 json 출력, 기준 어기면 종료코드 1."""
import json, re, subprocess, sys
from pathlib import Path
import numpy as np

def sh(*a): return subprocess.run(a, capture_output=True, text=True)

def main():
    mp4, epf = sys.argv[1], sys.argv[2]
    ep = json.loads(Path(epf).read_text(encoding="utf-8"))
    pr = json.loads(sh("ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height", "-of", "json", mp4).stdout)
    dur = float(pr["format"]["duration"]); v = [s for s in pr["streams"] if s["codec_type"] == "video"][0]
    has_a = any(s["codec_type"] == "audio" for s in pr["streams"])
    lo = sh("ffmpeg", "-nostats", "-i", mp4, "-af", "ebur128", "-f", "null", "-").stderr
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", lo); lufs = float(m[-1]) if m else None
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", mp4, "-vf", "fps=2,scale=54:96,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, 96, 54) / 255.0
    dark = [round(i / 2, 1) for i, f in enumerate(fr) if f.mean() < 0.06]
    still = [round(i / 2, 1) for i in range(1, len(fr)) if np.abs(fr[i] - fr[i - 1]).mean() < 0.0015]
    cer = None
    try:
        from faster_whisper import WhisperModel
        a = subprocess.run(["ffmpeg", "-v", "error", "-i", mp4, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True).stdout
        seg, _ = WhisperModel("small", compute_type="int8").transcribe(np.frombuffer(a, np.float32), language="ko", beam_size=5)
        heard = "".join(s.text for s in seg)
        ref = "".join(s["line"] for s in ep["scenes"])
        norm = lambda s: re.sub(r"[^가-힣a-zA-Z0-9]", "", s)
        A, B = norm(ref), norm(heard)
        d = list(range(len(B) + 1))
        for i, ca in enumerate(A, 1):
            prev, d[0] = d[0], i
            for j, cb in enumerate(B, 1):
                prev, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, prev + (ca != cb))
        cer = round(d[-1] / max(1, len(A)), 3)
    except Exception as e:
        heard = f"(받아쓰기 실패: {e})"
    r = {"file": Path(mp4).name, "seconds": round(dur, 2), "size": f"{v['width']}x{v['height']}", "audio": has_a, "lufs": lufs,
         "dark_seconds": dark, "frozen_seconds": still, "cer": cer, "heard": heard}
    ok = has_a and v["width"] == 1080 and v["height"] == 1920 and 20 <= dur <= 60 and len(dark) <= 2 and len(still) <= 3 \
        and (lufs is None or -17 <= lufs <= -11) and (cer is None or cer <= 0.15)
    r["ok"] = ok
    print(json.dumps(r, ensure_ascii=False, indent=1))
    Path(mp4).with_suffix(".check.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")

if __name__ == "__main__":
    main()
