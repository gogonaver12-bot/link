"""voice-lab: 줄별로 여러 목소리(제미나이 TTS, Edge)를 만들고 제미나이가 들어 보고 점수를 매긴다.
키는 환경변수(깃허브 시크릿)에서만 읽고 출력하지 않는다."""
import asyncio, base64, json, os, subprocess, sys, time, urllib.request, urllib.error, wave
from pathlib import Path
ROOT = Path(__file__).parent; OUT = ROOT / "out"; OUT.mkdir(exist_ok=True)
CFG = json.loads((ROOT / "lines.json").read_text(encoding="utf-8"))
KEYS = [k for k in (os.getenv("GEMINI_API_KEY"), os.getenv("GOOGLE_AI_API_KEY")) if k]
BASE = "https://generativelanguage.googleapis.com/v1beta"
log = []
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
        tts.sort(key=lambda n: (0 if "pro" in n else 1, n))
        for pref in ("gemini-flash-latest", "gemini-2.5-flash", "gemini-pro-latest"):
            if pref in names: judge = pref; break
        say("tts models:", tts, "judge:", judge)
        return key, tts, judge
    return None, [], None

def gemini_tts(key, models, voice, style, text, dst):
    body = {"contents": [{"parts": [{"text": f"{style} {text}"}]}],
            "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
    for m in models:
        for attempt in range(3):
            try:
                r = post(f"models/{m}:generateContent", body, key)
                part = r["candidates"][0]["content"]["parts"][0]["inlineData"]
                pcm = base64.b64decode(part["data"])
                with wave.open(str(dst), "wb") as w:
                    w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(pcm)
                return m
            except urllib.error.HTTPError as e:
                say(f"  tts {m} {voice} http {e.code}")
                if e.code == 429: time.sleep(20 * (attempt + 1)); continue
                break
            except Exception as e:
                say(f"  tts {m} {voice} err {type(e).__name__}"); break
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
    try:
        r = post(f"models/{model}:generateContent", {"contents": [{"parts": parts}], "generationConfig": {"responseMimeType": "application/json", "temperature": 0}}, key, timeout=300)
        return json.loads(r["candidates"][0]["content"]["parts"][0]["text"])
    except Exception as e:
        say("judge failed", type(e).__name__, getattr(e, "code", ""))
        return None

def concat(files, dst):
    lst = dst.with_suffix(".txt")
    lst.write_text("".join(f"file '{f.resolve()}'\n" for f in files))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-af", "apad=pad_dur=0.4", "-ar", "24000", "-ac", "1", str(dst)], check=True)
    lst.unlink()

def main():
    key, tts_models, jm = pick_models()
    styles = {"narr": CFG["narr_style"], "rank": CFG["rank_style"], "sys": CFG["sys_style"]}
    report = {"tts_models": tts_models, "judge": jm, "roles": {}}
    for role, cands in CFG["candidates"].items():
        lines = [l for l in CFG["lines"] if l["role"] == role]
        takes = []
        for eng, spec in cands:
            name = f"{role}_{eng}_{spec.split('|')[0].replace('ko-KR-','').replace('Neural','')}"
            files, ok, used = [], True, None
            for l in lines:
                dst = OUT / f"{name}__{l['id']}.wav"
                if eng == "gemini":
                    if not key or not tts_models: ok = False; break
                    used = gemini_tts(key, tts_models, spec, styles[role], l["text"], dst)
                    if not used: ok = False; break
                    time.sleep(7)
                else:
                    try: asyncio.run(edge(spec, l["text"], dst)); used = "edge"
                    except Exception as e: say("edge fail", name, type(e).__name__); ok = False; break
                files.append(dst)
            if ok:
                allf = OUT / f"{name}__ALL.wav"; concat(files, allf)
                takes.append({"name": name, "model": used, "all": allf.name})
                say("made", name, used)
        scores = judge(key, jm, role, [OUT / t["all"] for t in takes], [l["text"] for l in lines]) if (key and jm and takes) else None
        if scores:
            for t, s in zip(takes, scores): t["score"] = s
        report["roles"][role] = takes
        say(role, json.dumps(takes, ensure_ascii=False))
    (OUT / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    (OUT / "log.txt").write_text("\n".join(log), encoding="utf-8")

if __name__ == "__main__":
    main()
