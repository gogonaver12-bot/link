"""목소리·소리 다듬기 (2026-12-23 흡수: Gavin Herman 'How To Sound Design ANY Video' 순서를 무료 ffmpeg 필터로).
목소리: 잡음 살짝 줄이기 → 80Hz 아래·14kHz 위 자르기 → 따뜻함 EQ → 압축(-20dB, 2:1) → 치찰음 줄이기 → 리미터.
배경음: 목소리 있을 때 볼륨만 내리는 게 아니라 중음(1~3kHz)을 파서 목소리 자리를 비움(사이드체인).
효과음: 원본 + 낮게 + 높게 3겹(꽉 찬 소리).

사용:
  python3 voice_chain.py voice in.wav out.wav            # 목소리 한 파일
  python3 voice_chain.py mix voice.wav music.wav out.wav # 목소리 + 배경음(덕킹·중음 파기) → -14 LUFS
  python3 voice_chain.py sfx in.wav out.wav              # 효과음 3겹
"""
import subprocess, sys

VOICE = ("afftdn=nf=-30,highpass=f=80,lowpass=f=14000,"
         "equalizer=f=200:t=q:w=1:g=2,equalizer=f=3500:t=q:w=1.2:g=1.5,"
         "acompressor=threshold=-20dB:ratio=2:attack=5:release=60:makeup=2,"
         "deesser=i=0.4,alimiter=limit=0.89")

def run(args):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y'] + args, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(r.stderr)

def voice(i, o):
    run(['-i', i, '-af', VOICE, '-ar', '48000', o])

def mix(v, m, o, music_db=-16):
    fc = (f"[0:a]{VOICE},asplit=2[v][sc];"
          f"[1:a]volume={music_db}dB,equalizer=f=2000:t=q:w=1.5:g=-5[m0];"
          f"[m0][sc]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=250[m];"
          f"[v][m]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[out]")
    run(['-i', v, '-stream_loop', '-1', '-i', m, '-filter_complex', fc, '-map', '[out]', '-ar', '48000', o])

def sfx(i, o):
    fc = ("[0:a]asplit=3[a][b][c];"
          "[b]asetrate=44100*0.8,aresample=44100,volume=0.7[lo];"
          "[c]asetrate=44100*1.25,aresample=44100,volume=0.5[hi];"
          "[a][lo][hi]amix=inputs=3:normalize=0,alimiter=limit=0.9")
    run(['-i', i, '-filter_complex', fc, '-ar', '44100', o])

if __name__ == '__main__':
    cmd, *a = sys.argv[1:]
    {'voice': voice, 'mix': mix, 'sfx': sfx}[cmd](*a)
    print('ok', a[-1])
