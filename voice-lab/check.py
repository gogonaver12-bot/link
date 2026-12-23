"""받아쓰기로 목소리 검수: 고른 후보의 줄마다 위스퍼로 받아 적고 대본과 글자 오차율(CER)을 잰다.
python voice-lab/check.py  (PICKS 환경변수 = {"narr":"후보이름",...})"""
import json, os, sys, subprocess
import numpy as np
from pathlib import Path
from faster_whisper import WhisperModel
ROOT = Path(__file__).parent; OUT = ROOT / "out"
cfg = json.loads((ROOT / "lines.json").read_text(encoding="utf-8"))
picks_list = cfg.get("check_picks") or json.loads(os.getenv("CHECK_PICKS", "[]"))
if isinstance(picks_list, dict): picks_list = [picks_list]
def norm(s): return "".join(ch for ch in s if ch.isalnum())
def cer(a, b):
    a, b = norm(a), norm(b); d = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        p, d[0] = d[0], i
        for j, cb in enumerate(b, 1):
            p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (ca != cb))
    return d[len(b)] / max(1, len(a))
LANG = cfg.get("lang", "ko")
m = WhisperModel("small", device="cpu", compute_type="int8")
res = []
for picks in picks_list:
  for l in cfg["lines"]:
    name = picks.get(l["role"]); f = OUT / f"{name}__{l['id']}.wav"
    if not name or not f.exists(): continue
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-f", "s16le", "-ac", "1", "-ar", "16000", "-"], capture_output=True, check=True).stdout
    audio = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
    segs, _ = m.transcribe(audio, language=LANG, beam_size=5, word_timestamps=bool(cfg.get("words")))
    segs = list(segs)
    heard = "".join(s.text for s in segs).strip()
    words = [[w.word.strip(), round(w.start, 3), round(w.end, 3)] for s in segs for w in (s.words or [])]
    res.append({"id": l["id"], "take": name, "script": l["text"], "heard": heard, "cer": round(cer(l["text"], heard), 3), **({"words": words} if cfg.get("words") else {})})
    print(res[-1], flush=True)
(OUT / "check.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
bad = [r for r in res if r["cer"] > 0.25]
print("CHECK", "OK" if not bad else f"{len(bad)} lines need a look", flush=True)
