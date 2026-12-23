"""voice-lab: 줄별로 여러 목소리(제미나이 TTS, Edge)를 만들고 제미나이가 들어 보고 점수를 매긴다.
키는 환경변수(깃허브 시크릿)에서만 읽고 출력하지 않는다."""
import asyncio, base64, json, os, subprocess, sys, time, urllib.request, urllib.error, wave
from pathlib import Path
ROOT = Path(__file__).parent; OUT = ROOT / "out"; OUT.mkdir(exist_ok=True)
CFG = json.loads((ROOT / "lines.json").read_text(encoding="utf-8"))
KEYS = [k for k in (os.getenv("GEMINI_API_KEY"), os.getenv("GOOGLE_AI_API_KEY")) if k]
BASE = "https://generativelanguage.googleapis.com/v1beta"
log = []
T0 = time.time(); BUDGET = int(os.getenv("BUDGET", "900")); STATE = {"g429": 0}
PICKS = json.loads(os.getenv("PICKS", "{}") or "{}")
def say(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); log.append(s)

def post(path, body, key, timeout=120):
    req = urllib.request.Request(f"{BASE}/{path}", data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "x-goog-api-key": key})
    with urllib.request.urlopen(req, timeout=timeout) as r: return json.loads(r.read())

def get(path, key):
    req = urllib.request.Request(f"{BASE}/{path}", headers={"x-goog-api-key": key})
    with urllib.request.urlopen(req, timeout=60) as r: return json.loads(r.read())

def pick_models():
    tts, judge = [], None
    for key in KEYS:
        try:
            ms = get("models?pageSize=200", key).get("models", [])
        except urllib.error.HTTPError as e:
            say("models list failed", e.code); continue
        names = [m["name"].split("/")[-1] for m in ms]
        tts = [n for n in names if "tts" in n]
        order = ["gemini-3.8-flash-tts", "gemini-3.1-flash-tts-preview", "gemini-2.5-flash-preview-tts", "gemini-2.5-pro-preview-tts", "gemini-3.8-flash-lite-tts"]
        tts.sort(key=lambda n: order.index(n) if n in order else 99)
        for pref in ("gemini-flash-latest", "gemini-2.5-flash", "gemini-pro-latest"):
            if pref in names: judge = pref; break
        say("tts models:", tts, "judge:", judge)
        return key, tts, judge
    return None, [], None

DEAD = set()
def gemini_tts(key, models, voice, style, text, dst):
    """새 모델부터 시도, 한도(429) 걸린 모델은 이번 실행에서 빼고 다음 모델로."""
    if time.time() - T0 > BUDGET: return None
    body = {"contents": [{"parts": [{"text": f"{style} {text}"}]}],
            "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
    for m in models:
        if m in DEAD: continue
        try:
            r = post(f"models/{m}:generateContent", body, key, timeout=60)
            pcm = base64.b64decode(r["candidates"][0]["content"]["parts"][0]["inlineData"]["data"])
            secs = len(pcm) / 48000
            if secs > len(text) * 0.22 + 2.5:  # 지시문까지 읽어 버린 경우 버림
                say(f"  tts {m} {voice} too long {secs:.1f}s -> reject"); DEAD.add(m); continue
            with wave.open(str(dst), "wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(pcm)
            return m
        except urllib.error.HTTPError as e:
            say(f"  tts {m} {voice} http {e.code}")
            if e.code in (429, 404, 400, 403): DEAD.add(m)
        except Exception as e:
            say(f"  tts {m} {voice} err {type(e).__name__}")
    return None

async def edge(spec, text, dst):
    import edge_tts
    v, rate, pitch = spec.split("|")
    mp3 = dst.with_suffix(".mp3")
    await edge_tts.Communicate(text, v, rate=rate, pitch=pitch).save(str(mp3))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mp3), "-ar", "24000", "-ac", "1", str(dst)], check=True)
    mp3.unlink()

def judge(key, model, role, files, texts):
    """제미나이가 후보 목소리를 듣고 사람 같은 정도·발음 정확도를 채점."""
    parts = [{"text": (
        "You are a strict Korean voice-over director for YouTube Shorts. Below are audio takes. "
        f"Each take should say exactly these Korean lines (role: {role}): " + " / ".join(texts) + ". "
        "For EACH take, in order, give: naturalness 1-10 (10 = indistinguishable from a skilled human Korean voice actor), "
        "accuracy 1-10 (every word correct, natural Korean pronunciation and intonation), any mispronounced words, and a short reason. "
        "Answer ONLY JSON: [{\"take\":1,\"natural\":n,\"accuracy\":n,\"errors\":\"...\",\"why\":\"...\"},...]")}]
    for i, f in enumerate(files, 1):
        parts.append({"text": f"Take {i}:"})
        parts.append({"inlineData": {"mimeType": "audio/wav", "data": base64.b64encode(f.read_bytes()).decode()}})
    for attempt in range(int(os.getenv("JUDGE_TRIES", "1"))):
        for m in (model, "gemini-2.5-flash", "gemini-pro-latest"):
            try:
                r = post(f"models/{m}:generateContent", {"contents": [{"parts": parts}], "generationConfig": {"responseMimeType": "application/json", "temperature": 0}}, key, timeout=300)
                say("judge by", m)
                return json.loads(r["candidates"][0]["content"]["parts"][0]["text"])
            except Exception as e:
                say("judge failed", m, type(e).__name__, getattr(e, "code", ""))
        time.sleep(30)
    return None

def concat(files, dst):
    lst = dst.with_suffix(".txt")
    lst.write_text("".join(f"file '{f.resolve()}'\n" for f in files))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-af", "apad=pad_dur=0.4", "-ar", "24000", "-ac", "1", str(dst)], check=True)
    lst.unlink()

def main():
    # 대사가 바뀐 줄은 예전 목소리 파일을 지워 새로 만들게 함
    tf = OUT / "texts.json"; old = json.loads(tf.read_text(encoding="utf-8")) if tf.exists() else {}
    first = not tf.exists()
    cur = {l["id"]: l["text"] for l in CFG["lines"]}
    force = set(filter(None, os.getenv("FORCE", "").split(",")))
    for i, t in cur.items():
        if (tf.exists() and old.get(i) != t) or i in force:
            for f in OUT.glob(f"*__{i}.wav"): f.unlink()
    tf.write_text(json.dumps(cur, ensure_ascii=False, indent=1), encoding="utf-8")
    key, tts_models, jm = pick_models()
    styles = {"narr": CFG["narr_style"], "rank": CFG["rank_style"], "sys": CFG["sys_style"]}
    report = {"tts_models": tts_models, "judge": jm, "roles": {}}
    for role, cands in CFG["candidates"].items():
        lines = [l for l in CFG["lines"] if l["role"] == role]
        takes = []
        if role in PICKS: cands = [PICKS[role]]
        for eng, spec in cands:
            name = f"{role}_{eng}_{spec.split('|')[0].replace('ko-KR-','').replace('Neural','')}"
            files, ok, used = [], True, None
            for l in lines:
                dst = OUT / f"{name}__{l['id']}.wav"
                if dst.exists() and 1000 < dst.stat().st_size < (len(l["text"]) * 0.22 + 2.5) * 48000:  # 이전 실행에서 만든 건 그대로 씀
                    files.append(dst); used = used or "cached"; continue
                if eng == "gemini":
                    if not key or not tts_models: ok = False; break
                    used = gemini_tts(key, tts_models, spec, styles[role], l["text"], dst)
                    if not used: ok = False; break
                    time.sleep(int(os.getenv("GAP", "20")))
                else:
                    try: asyncio.run(edge(spec, l["text"], dst)); used = "edge"
                    except Exception as e: say("edge fail", name, type(e).__name__); ok = False; break
                files.append(dst)
            if ok:
                allf = OUT / f"{name}__ALL.wav"; concat(files, allf)
                takes.append({"name": name, "model": used, "all": allf.name})
                say("made", name, used)
        scores = judge(key, jm, role, [OUT / t["all"] for t in takes], [l["text"] for l in lines]) if (key and jm and takes and CFG.get("judge", True)) else None
        if scores:
            for t, s in zip(takes, scores): t["score"] = s
        report["roles"][role] = takes
        say(role, json.dumps(takes, ensure_ascii=False))
    (OUT / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    (OUT / "log.txt").write_text("\n".join(log), encoding="utf-8")

if __name__ == "__main__":
    main()
