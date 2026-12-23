"""영상용 노래를 따로 만드는 단계. 칩튠을 코드로 작곡·합성하고, 영상이 맞춰 움직일 박자표(JSON)를 같이 낸다.
사용: python3 music_make.py 이름 --bpm 72 --bars 8 --style calm --seed 3
결과: 이름.wav(노래), 이름.json(bpm, 마디·박·킥·스네어·멜로디 시각)
스타일: calm(잔잔), bright(밝게), drive(빠르게 몰아치기), tick(째깍 정밀), electric(전기 흐름)"""
import argparse, json, numpy as np, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chip

STYLES = {
    'calm':   dict(prog=[(57, [57, 60, 64]), (53, [53, 57, 60]), (48, [48, 52, 55]), (52, [52, 56, 59])], kick=[], snare=[], hat=2, arp=0.07, lead=0.12, bass=4),
    'bright': dict(prog=[(48, [48, 52, 55]), (55, [55, 59, 62]), (57, [57, 60, 64]), (53, [53, 57, 60])], kick=[0, 8], snare=[4, 12], hat=2, arp=0.09, lead=0.15, bass=2),
    'drive':  dict(prog=[(57, [57, 60, 64]), (53, [53, 57, 60]), (48, [48, 52, 55]), (55, [55, 59, 62])], kick=[0, 8, 10], snare=[4, 12], hat=1, arp=0.10, lead=0.17, bass=2),
    # 째깍째깍: 킥 한 번 + 뒤 스네어, 잔잔한 단조 (시계·자물쇠처럼 정밀한 기계)
    'tick':   dict(prog=[(50, [50, 53, 57]), (46, [46, 50, 53]), (48, [48, 52, 55]), (45, [45, 49, 52])], kick=[0], snare=[8], hat=2, arp=0.08, lead=0.13, bass=4),
    # 전기: 16분 베이스가 계속 흐르고 킥이 엇박 (변압기·모터·차단기)
    'electric': dict(prog=[(52, [52, 55, 59]), (48, [48, 52, 55]), (50, [50, 53, 57]), (47, [47, 50, 54])], kick=[0, 6, 8, 14], snare=[4, 12], hat=1, arp=0.09, lead=0.15, bass=1),
}

def compose(bpm, bars, style, seed, intro_bars=1):
    st = STYLES[style]; rng = np.random.default_rng(seed)
    beat = 60 / bpm; s16 = beat / 4; SR = chip.SR
    dur = bars * 4 * beat
    out = np.zeros(int((dur + 1) * SR))
    ev = {'bpm': bpm, 'style': style, 'seed': seed, 'duration': dur, 'bars': [], 'beats': [], 'kick': [], 'snare': [], 'lead': [], 'chord': []}
    def add(sig, t, g):
        i = int(t * SR); seg = out[i:i + len(sig)]; seg += sig[:len(seg)] * g
    # 멜로디: 2마디짜리 동기(모티프)를 만들고 화음에 맞게 옮겨 반복 → 귀에 남게
    motif = []
    k = 0
    while k < 16:
        if rng.random() < 0.7:
            ln = int(rng.choice([1, 2, 2, 3])); motif.append((k, ln, int(rng.integers(0, 3)), int(rng.choice([0, 12, 12]))))
            k += ln + int(rng.choice([0, 1]))
        else: k += 1
    for bar in range(bars):
        root, tones = st['prog'][bar % 4]; t0 = bar * 4 * beat
        ev['bars'].append(round(t0, 4)); ev['chord'].append([round(t0, 4), bar % 4])
        for b in range(4): ev['beats'].append(round(t0 + b * beat, 4))
        intro = bar < intro_bars
        for k in range(16):
            t = t0 + k * s16
            add(chip.pulse(chip.note_hz(tones[k % 3] + 12), s16 * 0.85, duty=0.125), t, st['arp'])
            if k % st['hat'] == 0 and (st['hat'] == 1 or k % 2 == 0):
                add(chip.noise(0.04, 0.01), t, 0.05 if k % 4 else 0.07)
            if not intro:
                if k % st['bass'] == 0: add(chip.tri(chip.note_hz(root - 12), s16 * st['bass'] * 0.9), t, 0.32)
                if k in st['kick']: add(chip.kick(), t, 0.8); ev['kick'].append(round(t, 4))
                if k in st['snare']: add(chip.noise(0.15, 0.05), t, 0.32); ev['snare'].append(round(t, 4))
        if not intro:
            for (k, ln, deg, octv) in motif:
                n = tones[deg] + octv + (12 if bar % 4 == 3 and deg == 2 else 0)
                t = t0 + k * s16
                add(chip.pulse(chip.note_hz(n), s16 * ln * 0.95, duty=0.25), t, st['lead'])
                add(chip.pulse(chip.note_hz(n), s16 * ln * 0.9, duty=0.5), t + 3 * s16, st['lead'] * 0.3)
                ev['lead'].append([round(t, 4), int(n), round(s16 * ln, 4)])
    out = out[:int(dur * SR)]
    # 끝 0.3초 부드럽게 줄이기(반복 재생해도 튀지 않게)
    fade = int(0.3 * SR); out[-fade:] *= np.linspace(1, 0, fade)
    out = np.tanh(out * 1.25); out = out / np.abs(out).max() * 0.85
    return out.astype(np.float32), ev

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('name'); ap.add_argument('--bpm', type=float, default=100); ap.add_argument('--bars', type=int, default=8)
    ap.add_argument('--style', default='bright', choices=list(STYLES)); ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--intro', type=int, default=1)
    a = ap.parse_args()
    audio, ev = compose(a.bpm, a.bars, a.style, a.seed, a.intro)
    chip.save_wav(a.name + '.wav', audio)
    json.dump(ev, open(a.name + '.json', 'w'), ensure_ascii=False)
    print('노래', a.name + '.wav', f"{ev['duration']:.2f}초", 'bpm', a.bpm, '박', len(ev['beats']))
