"""완성 영상 합치기: 줄별 목소리(역할별 고른 후보) + 효과음 + 원본 배경음(목소리 나올 때 자동으로 줄임).
python mix.py lines.json voices_dir picks.json sfx_dir video.mp4 out.mp4
picks.json = {"narr": "<후보 이름>", "rank": "...", "sys": "..."}  sfx 시간표는 lines.json 의 "sfx"."""
import json, subprocess, sys, wave
from pathlib import Path
import numpy as np
SR = 48000
FX = {  # 역할별 목소리 다듬기
    "narr": "highpass=f=75,equalizer=f=200:t=q:w=1:g=1.5,equalizer=f=3200:t=q:w=1.2:g=2.5,acompressor=threshold=-20dB:ratio=3:attack=5:release=80:makeup=3,aecho=0.9:0.25:28:0.12",
    "rank": "highpass=f=90,equalizer=f=3500:t=q:w=1.2:g=2,acompressor=threshold=-20dB:ratio=3:attack=5:release=80:makeup=3",
    "sys":  "highpass=f=120,equalizer=f=2500:t=q:w=1:g=3,chorus=0.7:0.8:25:0.4:0.3:2,aecho=0.85:0.55:45|90:0.35|0.2,acompressor=threshold=-18dB:ratio=4:makeup=3",
}
def run(*a): subprocess.run(list(a), check=True)
def load(p):
    w = wave.open(str(p)); n = w.getnframes(); ch = w.getnchannels()
    a = np.frombuffer(w.readframes(n), np.int16).astype(np.float32) / 32768
    return a.reshape(-1, ch).mean(1) if ch > 1 else a
def dur(p): return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(p)]))
def save(p, a):
    a = np.clip(a, -1, 1); st = np.stack([a, a], 1)
    w = wave.open(str(p), "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes()); w.close()

def main(lines_json, vdir, picks_json, sfx_dir, video, out):
    cfg = json.loads(Path(lines_json).read_text(encoding="utf-8")); picks = json.loads(Path(picks_json).read_text(encoding="utf-8"))
    vdir, sfx_dir, out = Path(vdir), Path(sfx_dir), Path(out); tmp = out.parent / "mix_tmp"; tmp.mkdir(exist_ok=True)
    total = dur(video); n = int(total * SR) + SR
    voice = np.zeros(n, np.float32); sfx = np.zeros(n, np.float32); report = []
    for l in cfg["lines"]:
        src = vdir / f"{picks[l['role']]}__{l['id']}.wav"
        d = tmp / f"{l['id']}.wav"
        # 앞뒤 무음 자르기 → 역할별 다듬기
        run("ffmpeg","-v","error","-y","-i",str(src),"-af",
            "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse," + FX[l["role"]],
            "-ar",str(SR),"-ac","1",str(d))
        slot = l["end"] - l["t"]; ld = dur(d); tempo = 1.0
        if ld > slot - 0.1:  # 자리에 안 들어가면 살짝 빠르게(최대 1.3배)
            tempo = min(ld / (slot - 0.1), 1.3)
            d2 = tmp / f"{l['id']}_t.wav"; run("ffmpeg","-v","error","-y","-i",str(d),"-af",f"atempo={tempo:.3f}","-ar",str(SR),str(d2)); d = d2
        a = load(d); act = a[np.abs(a) > 0.01]
        if len(act):  # 줄마다 말소리 크기를 같은 수준(-16dB)으로 맞춤
            a = a * 10 ** ((-16 - 20 * np.log10(np.sqrt((act ** 2).mean()) + 1e-9)) / 20)
            pk = np.abs(a).max()
            if pk > 0.89: a = np.tanh(a / 0.89 * 1.2) * 0.89 / np.tanh(1.2)
        a = a * 10 ** (l.get("gain", 0) / 20); s = int(l["t"] * SR); voice[s:s + len(a)] += a[: n - s]
        report.append({"id": l["id"], "len": round(len(a) / SR, 2), "slot": round(slot, 2), "tempo": round(tempo, 2), "overflow": round(l["t"] + len(a) / SR - l["end"], 2)})
    for t, name, g in cfg.get("sfx", []):
        p = tmp / f"sfx_{name}.wav"; run("ffmpeg","-v","error","-y","-i",str(sfx_dir / f"{name}.wav"),"-ar",str(SR),"-ac","1",str(p))
        a = load(p) * 10 ** (g / 20); s = int(t * SR); sfx[s:s + len(a)] += a[: n - s]
    save(tmp / "voice.wav", voice); save(tmp / "sfx.wav", sfx)
    fc = ("[0:a]aresample=48000,volume=-6dB[bg];[1:a]asplit=2[v][key];"
          "[bg][key]sidechaincompress=threshold=0.02:ratio=10:attack=15:release=400[duck];"
          "[duck][v][2:a]amix=inputs=3:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=11[a]")
    run("ffmpeg","-v","error","-y","-i",str(video),"-i",str(tmp/"voice.wav"),"-i",str(tmp/"sfx.wav"),"-filter_complex",fc,
        "-map","0:v","-map","[a]","-c:v","copy","-c:a","aac","-b:a","192k","-ar","48000","-shortest",str(out))
    (out.with_suffix(".mix.json")).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))

if __name__ == "__main__":
    main(*sys.argv[1:7])
