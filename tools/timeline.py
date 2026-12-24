"""목소리 길이로 컷 시간표 만들기: python3 tools/timeline.py <voice폴더> <plan.json> <scenes/ep.json> <timeline.json>. 앞뒤 무음을 자르고, 줄 사이 0.07초, 듣기 구간은 plan 줄의 pause_after."""
import json, subprocess, sys, glob
import numpy as np
vd, plan, sc, tl = sys.argv[1:5]; SR = 48000; P = json.load(open(plan))['lines']; t = 0.03; sp = []; caps = []
out = np.zeros(SR * 60, np.float32)
for k, l in enumerate(P):
    x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{vd}/{k:02d}.mp3', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout, np.float32)
    on = np.nonzero(np.abs(x) > 0.012)[0]; a, b = max(0, on[0] - 300), min(len(x), on[-1] + 1800); c = x[a:b]; d = len(c) / SR
    i = int(t * SR); out[i:i + len(c)] += c; W = json.load(open(f'{vd}/{k:02d}.json')); off = t - a / SR
    # 자막 덩어리 시각: 글자 수 비율로 단어 경계에 맞춤
    toks = [len(c_.replace(' ', '')) for c_ in l['cap']]; ws = [w[0] + off for w in W]; cum = np.cumsum([0] + toks) / sum(toks); wl = np.cumsum([0] + [len(w[2]) for w in W]) / max(1, sum(len(w[2]) for w in W))
    st = [t] + [ws[int(np.argmin(np.abs(wl[:-1] - q)))] for q in cum[1:-1]]
    caps += [[round(s, 3), c_, k] for s, c_ in zip(st, l['cap'])]
    sp.append([round(t, 3), round(t + d, 3)]); t += d + 0.07 + l.get('pause_after', 0)
tot = t + 0.25; fps = 30; st = [0] + [max(1, round((s[0] - 0.04) * fps)) for s in sp[1:]] + [round(tot * fps)]
json.dump({'fps': fps, 'shots': [[a, b] for a, b in zip(st, st[1:])]}, open(sc, 'w'))
json.dump({'spans': sp, 'caps': caps, 'total': st[-1] / fps, 'shots': [[a / fps, b / fps] for a, b in zip(st, st[1:])]}, open(tl, 'w'), ensure_ascii=False, indent=0)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', vd + '/line.wav'], input=out[:int(tot * SR)].tobytes(), check=True)
for k, (a, b) in enumerate(zip(st, st[1:])): print(k, a, b, round((b - a) / fps, 2), P[k]['say'])
print('total', st[-1] / fps)
