"""아무 노래 파일(wav/mp3/m4a)에서 박자표 JSON을 뽑는다. 다른 데서 만든 비트나 노래에도 영상을 맞출 수 있게.
사용: python3 beat_analyze.py 노래.mp3 결과.json
방법: 소리 에너지가 갑자기 커지는 순간(온셋)을 찾고, 그 간격의 자기상관으로 bpm을 잡은 뒤 박 격자를 온셋에 맞춘다."""
import sys, json, subprocess, numpy as np

SR = 22050
def load(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768

def analyze(x):
    hop, win = 256, 1024
    n = (len(x) - win) // hop
    frames = np.lib.stride_tricks.sliding_window_view(x, win)[::hop][:n] * np.hanning(win)
    sp = np.abs(np.fft.rfft(frames, axis=1))
    flux = np.maximum(0, np.diff(np.log1p(sp), axis=0)).sum(1)
    flux = np.concatenate([[0], flux]); flux -= np.convolve(flux, np.ones(16) / 16, 'same'); flux = np.maximum(flux, 0)
    fps = SR / hop
    # bpm: 60~180 사이 자기상관 최대
    ac = np.correlate(flux, flux, 'full')[len(flux) - 1:]
    lags = np.arange(len(ac)); bpms = 60 * fps / np.maximum(lags, 1)
    # 반·두 배 착각 줄이기: 70~180 후보마다 그 박 간격과 두 배 간격 둘 다 맞아야 점수가 높게
    ok = (bpms >= 70) & (bpms <= 180)
    cand = lags[ok]
    def sc(l): return ac[int(l)] + 0.5 * ac[min(len(ac) - 1, int(2 * l))] + 0.25 * ac[min(len(ac) - 1, int(4 * l))]
    scores = np.array([sc(l) for l in cand])
    lag = cand[np.argmax(scores)]
    # 140 넘고 두 배 간격도 강하면 실제론 절반 빠르기(8분음표 하이햇을 박으로 착각한 경우)
    if 60 * fps / lag > 140 and ac[int(2 * lag)] > 0.6 * ac[int(lag)]: lag = 2 * lag
    if len(sys.argv) > 3: lag = int(round(60 * fps / float(sys.argv[3])))  # bpm 직접 지정
    # 소수 lag 보정(포물선)
    if 1 <= lag < len(ac) - 1:
        a, b, c = ac[lag - 1], ac[lag], ac[lag + 1]; lag = lag + 0.5 * (a - c) / (a - 2 * b + c + 1e-9)
    bpm = 60 * fps / lag
    period = lag
    # 시작 위치: 격자를 밀어 가며 온셋 합이 최대인 곳
    best, off = -1, 0
    for o in np.arange(0, period, 0.25):
        idx = np.round(np.arange(o, len(flux) - 1, period)).astype(int)
        s = flux[idx].sum()
        if s > best: best, off = s, o
    beats = np.arange(off, len(flux) - 1, period) / fps + win / 2 / SR  # 창 가운데 보정(약 23ms)
    # 온셋(센 순간) 목록: 지역 최대 + 문턱
    thr = flux.mean() + 1.5 * flux.std()
    pk = [i for i in range(1, len(flux) - 1) if flux[i] > thr and flux[i] >= flux[i - 1] and flux[i] > flux[i + 1]]
    return {'bpm': round(float(bpm), 2), 'duration': len(x) / SR, 'beats': [round(float(b), 4) for b in beats],
            'bars': [round(float(b), 4) for b in beats[::4]], 'onsets': [round(i / fps + win / 2 / SR, 4) for i in pk]}

if __name__ == '__main__':
    r = analyze(load(sys.argv[1]))
    json.dump(r, open(sys.argv[2], 'w'))
    print('bpm', r['bpm'], '박', len(r['beats']), '센 순간', len(r['onsets']))
