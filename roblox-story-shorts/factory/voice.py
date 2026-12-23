"""장면마다 목소리 wav를 만들고(edge-tts), 길이에 맞춰 장면 길이(rec/dur)를 다시 적는다.
python factory/voice.py episodes/X.json  -> voice/<clip_tag>/<id>.wav, episodes/X.json 갱신"""
import asyncio, json, subprocess, sys, wave
from pathlib import Path
import numpy as np
import edge_tts

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from make_episode import SR

OTHER = {"ko-KR-InJoonNeural": "ko-KR-HyunsuMultilingualNeural", "ko-KR-HyunsuMultilingualNeural": "ko-KR-InJoonNeural"}

def role_voice(role, narr):
    if role == "narr":
        return narr, "+10%", "+0Hz", None
    if role == "rank":
        return OTHER.get(narr, "ko-KR-InJoonNeural"), "+12%", "+15Hz", "highpass=f=120,acompressor=threshold=-18dB:ratio=3"
    if role == "res":
        return "ko-KR-SunHiNeural", "+10%", "+12Hz", "acompressor=threshold=-18dB:ratio=3"
    if role == "creep":
        return "ko-KR-SunHiNeural", "-12%", "-28Hz", "aecho=0.8:0.7:60|120:0.35|0.2,lowpass=f=3800"
    return "ko-KR-SunHiNeural", "-4%", "-15Hz", "chorus=0.6:0.9:50|60:0.4|0.32:0.25|0.4:2|1.3,aecho=0.8:0.6:40:0.25"

async def tts(text, voice, rate, pitch, out):
    await edge_tts.Communicate(text, voice, rate=rate, pitch=pitch).save(str(out))

def main():
    p = Path(sys.argv[1]); ep = json.loads(p.read_text(encoding="utf-8"))
    vd = ROOT / "voice" / ep["clip_tag"]; vd.mkdir(parents=True, exist_ok=True)
    narr = ep.get("narr_voice", "ko-KR-InJoonNeural")
    n = len(ep["scenes"])
    for i, sc in enumerate(ep["scenes"]):
        voice, rate, pitch, fx = role_voice(sc.get("role", "narr"), narr)
        mp3 = vd / f"{sc['id']}.mp3"; wav = vd / f"{sc['id']}.wav"
        for attempt in range(6):
            try:
                asyncio.run(tts(sc["line"], voice, rate, pitch, mp3))
                ok = mp3.exists() and mp3.stat().st_size > 2000 and subprocess.run(
                    ["ffprobe", "-v", "error", str(mp3)], capture_output=True).returncode == 0
                if ok: break
                print("빈 음성, 재시도", sc["id"])
            except Exception as e:
                print("재시도", sc["id"], e)
            import time; time.sleep(3 + attempt * 3)
        af = "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse"
        if fx:
            af += "," + fx
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(mp3), "-af", af, "-ac", "1", "-ar", str(SR), str(wav)], check=True)
        with wave.open(str(wav)) as w:
            x = np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768.0
        rms = np.sqrt(np.mean(x ** 2)) + 1e-9
        x = np.clip(x * (10 ** (-16 / 20) / rms), -0.98, 0.98)
        with wave.open(str(wav), "w") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype(np.int16).tobytes())
        L = len(x) / SR
        need = L + 0.32 + (1.4 if i == n - 1 else 0.0)
        sc["rec"] = round(max(1.5, need), 2); sc["dur"] = sc["rec"]; sc["voice_len"] = round(L, 2)
        mp3.unlink()
        print(sc["id"], sc.get("role"), voice, f"{L:.2f}s", sc["line"])
    p.write_text(json.dumps(ep, ensure_ascii=False, indent=1), encoding="utf-8")
    print("합계", round(sum(s["rec"] for s in ep["scenes"]), 1), "초")

if __name__ == "__main__":
    main()
