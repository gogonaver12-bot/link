"""칩튠 음악 생성기: 악보를 코드로 쓰고 numpy로 합성. 이벤트 목록(박자 시각)도 같이 돌려준다."""
import numpy as np, wave

SR = 44100

def note_hz(n):  # MIDI
    return 440.0 * 2 ** ((n - 69) / 12)

def env(nsamp, a=0.004, r=0.06, sustain=0.75):
    t = np.arange(nsamp) / SR
    e = np.ones(nsamp) * sustain
    ai = max(1, int(a * SR)); e[:ai] = np.linspace(0, 1, ai)
    dec = int(0.05 * SR); e[ai:ai + dec] = np.linspace(1, sustain, len(e[ai:ai + dec]))
    ri = min(nsamp, int(r * SR)); e[-ri:] *= np.linspace(1, 0, ri)
    return e

def pulse(hz, dur, duty=0.25, vib=0.0):
    n = int(dur * SR); t = np.arange(n) / SR
    ph = (hz * t + vib * np.sin(2 * np.pi * 5.5 * t) * (t > 0.12)) % 1.0
    return np.where(ph < duty, 1.0, -1.0) * env(n)

def tri(hz, dur):
    n = int(dur * SR); t = np.arange(n) / SR
    ph = (hz * t) % 1.0
    w = 4 * np.abs(ph - 0.5) - 1
    w = np.round(w * 8) / 8  # 4비트 계단 느낌
    return w * env(n, r=0.03, sustain=0.9)

rng = np.random.default_rng(7)
def noise(dur, decay):
    n = int(dur * SR)
    # NES식 계단 노이즈
    step = 4
    v = rng.choice([-1.0, 1.0], size=n // step + 1).repeat(step)[:n]
    return v * np.exp(-np.arange(n) / SR / decay)

def kick(dur=0.18):
    n = int(dur * SR); t = np.arange(n) / SR
    f = 150 * np.exp(-t * 30) + 45
    ph = np.cumsum(f) / SR
    return np.sin(2 * np.pi * ph) * np.exp(-t * 14)

def build(bpm=120, bars=8):
    """A단조 Am-F-C-G. 반환: (오디오 float32, 이벤트 dict)"""
    beat = 60 / bpm; s16 = beat / 4
    total = bars * 4 * beat + 0.6
    out = np.zeros(int(total * SR) + SR)
    ev = {'kick': [], 'snare': [], 'hat': [], 'lead': [], 'arp': [], 'chord': []}
    def add(sig, t, g):
        i = int(t * SR); out[i:i + len(sig)] += sig * g
    chords = [(57, [57, 60, 64]), (53, [53, 57, 60]), (48, [48, 52, 55]), (55, [55, 59, 62])]  # Am F C G
    # 멜로디(16분 단위, -1=쉼) 2마디 x4 패턴, 화음 구성음 위주
    mel = [
        [76, -1, 74, 72, -1, 72, 74, -1, 76, -1, 79, -1, 76, 74, 72, -1,  74, -1, 72, -1, 69, -1, 72, -1, 74, -1, -1, -1, -1, -1, -1, -1],
        [72, -1, 74, 76, -1, 77, 76, -1, 72, -1, 69, -1, 72, -1, 74, -1,  76, -1, 77, -1, 76, -1, 72, -1, 69, -1, -1, -1, -1, -1, -1, -1],
        [79, -1, 76, -1, 72, -1, 76, -1, 79, -1, 81, 79, 76, -1, 72, -1,  76, -1, 74, -1, 72, -1, 67, -1, 72, -1, -1, -1, -1, -1, -1, -1],
        [74, -1, 79, -1, 83, -1, 81, 79, 77, -1, 74, -1, 79, -1, 83, -1,  86, -1, 83, -1, 79, -1, 74, -1, 81, -1, -1, -1, -1, -1, 79, -1],
    ]
    for bar in range(bars):
        ci = (bar // 2) % 4 if bars > 4 else bar % 4
        root, tones = chords[(bar // 2) % 4]
        t0 = bar * 4 * beat
        if bar % 2 == 0:
            ev['chord'].append((t0, (bar // 2) % 4))
        intro = bar < 2
        for k in range(16):
            t = t0 + k * s16
            # 아르페지오(12.5% 펄스, 한 옥타브 위)
            n = tones[k % 3] + 12
            add(pulse(note_hz(n), s16 * 0.9, duty=0.125), t, 0.10)
            ev['arp'].append((t, n))
            # 하이햇 8분
            if k % 2 == 0:
                add(noise(0.05, 0.012), t, 0.10 if k % 4 else 0.06)
                ev['hat'].append(t)
            if not intro:
                # 베이스 삼각파 8분
                if k % 2 == 0:
                    bn = root - 12 + (12 if k in (6, 14) else 0)
                    add(tri(note_hz(bn), s16 * 1.8), t, 0.38)
                if k in (0, 8, 10):
                    add(kick(), t, 0.85); ev['kick'].append(t)
                if k in (4, 12):
                    add(noise(0.16, 0.06), t, 0.36); ev['snare'].append(t)
        if not intro:
            pat = mel[((bar - 2) // 2) % 4]
            half = (bar % 2) * 16
            for k in range(16):
                n = pat[half + k]
                if n < 0: continue
                ln = 1
                while k + ln < 16 and pat[half + k + ln] < 0 and ln < 4: ln += 1
                t = t0 + k * s16
                add(pulse(note_hz(n), s16 * ln * 0.95, duty=0.25, vib=0.0), t, 0.17)
                # 에코(한 박 반 뒤, 작게)
                add(pulse(note_hz(n), s16 * ln * 0.9, duty=0.5), t + 3 * s16, 0.05)
                ev['lead'].append((t, n, s16 * ln))
    # 마지막 한 번 크게 끝
    tend = bars * 4 * beat
    add(kick(0.4), tend, 0.9); ev['kick'].append(tend)
    add(pulse(note_hz(69), 0.5, 0.25), tend, 0.15); ev['lead'].append((tend, 81, 0.5))
    add(noise(0.4, 0.15), tend, 0.25)
    out = out[:int((tend + 0.6) * SR)]
    # 마스터: 부드러운 클립 + 정규화
    out = np.tanh(out * 1.3)
    out = out / np.max(np.abs(out)) * 0.89
    return out.astype(np.float32), ev, tend + 0.6

def save_wav(path, a):
    s = (a * 32767).astype(np.int16)
    st = np.stack([s, s], 1)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes())

if __name__ == '__main__':
    a, ev, d = build()
    save_wav('music_a.wav', a)
    print('dur', d, 'kicks', len(ev['kick']), 'lead', len(ev['lead']), 'peak', float(np.abs(a).max()))
