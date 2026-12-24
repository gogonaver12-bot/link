"""목소리 편(원리 #56, 2세대 3D 도트, 속도 사다리 + 사건 계수기 변형). 몸속 원리 시리즈.
실제 구조(Wikipedia Vocal cords / Voice frequency / Vocal tract / Formant, 확인 2026-12-24):
  폐가 민 공기 → 닫힌 성대 아래에 압력이 쌓임 → 성대 아래쪽 가장자리부터 벌어짐 → 공기 한 덩어리가 빠져나감
  → 압력이 떨어지고 성대의 탄력으로 아래쪽부터 다시 닫힘(근육이 한 번씩 당기는 게 아니라 바람과 탄력이 저절로 되풀이)
  → 1초에 약 125번(성인 남성 평균) → 그 '부—' 소리를 목과 입(약 17cm 관)이 걸러 아·이·우가 됨.
장면 축척: 성대 단면·위에서 본 장면 1단위 = 1mm, 머리 단면 1단위 = 1cm.
속도 사다리(2배씩): 실제 속도(노래하는 머리 1마디) → 384배 느리게(성대 단면) → 192배(바람과 압력) → 96배(위에서, 당기면 한 옥타브 위)
  → 48배(울림통) → 24배(아·이·우) → 실제 속도(첫 장면과 같음).
계수기 = 성대가 떨린 누적 횟수(화면에서 한 번 여닫을 때마다 1).
노래 beats/n-voice 78bpm 12마디(36.9초). 예시 진동수 F0 = 96/박 = 124.8Hz(남성 평균 약 125Hz에 박자를 맞춤)."""
import numpy as np, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import MATS, ease, lerp, hash01, arrow2, magnifier
from PIL import Image, ImageDraw, ImageFont
import dp_core as _dpc, chip as _chip

ENGINE3 = True
WATERMARK = True
TEXT_PLATE = True
NEXT_TEXT = '매일 원리 하나씩!'
SCENE_Y = 120
CYCLE_BEATS = 1
BPM = 78.0
BEAT = 60.0 / BPM
BAR = 4 * BEAT
F0 = 96.0 / BEAT                       # 124.8Hz: 성인 남성 평균 약 125Hz(Wikipedia Vocal cords)를 박자에 맞춘 예시
REAL_PERIOD = 1.0 / F0                 # 한 번 여닫는 데 약 8ms
PERIOD_MS = 1000.0 / F0
CPB = {'fold': 0.25, 'air': 0.5, 'pitch': 1.0, 'tract': 2.0, 'vowel': 4.0}     # 화면에서 1박에 여닫는 횟수
F = {k: int(round(BEAT / v * F0)) for k, v in CPB.items()}                      # 느린 배율 384·192·96·48·24
F['real'] = 1; F['end'] = 1
STEP = {'real': 6, 'fold': 1, 'air': 2, 'pitch': 3, 'tract': 4, 'vowel': 5, 'end': 6}
CH_REAL_MS = 2 * BAR / F['fold'] * 1000   # 384배 장(2마디)이 담는 실제 시간 약 16ms
FOLD_MM = 20.0                         # 그림 속 성대 길이(남성 17.5~25mm 범위 안)
TRACT_CM = 16.9                        # 성도(성대~입술) 남성 평균 16.9cm
C_SOUND = 350.0                        # 따뜻하고 축축한 몸속 공기의 음속 어림(m/s)
RES = [(2 * k - 1) * C_SOUND / (4 * TRACT_CM / 100) for k in (1, 2, 3)]         # 한쪽 막힌 관의 울림 518·1553·2589Hz
RES_TXT = '·'.join(f'{int(round(r, -2)):,}' for r in RES)                       # '500·1,600·2,600'
OCT = 2 * F0
HZ = f'{F0:.0f}'; HZ2 = f'{OCT:.0f}'
# 모음별 울림(포먼트) F1·F2: Wikipedia Formant 표(남성 평균). F3는 표에 없어 어림(그래프 모양에만 씀)
FORM = {'a': (850, 1610, 2500), 'i': (240, 2400, 3000), 'u': (250, 595, 2400), 'n': tuple(RES)}

SEGMENTS = [
    dict(id='real', bars=1, label='실제 속도',
         caps=[(0, '네 목 속에서', f'1초에 {HZ}번', f'Your voice: {HZ} vibrations a second'),
               (2, '성대가 떨려야', '목소리가 난다', 'Vocal folds vibrate to make your voice')]),
    dict(id='fold', bars=2, label=f"{F['fold']}배 느리게",
         caps=[(0, f"{F['fold']}배 느리게", '성대를 보자', f"{F['fold']}x slower: the vocal folds"),
               (2, '폐가 민 공기가', '아래부터 벌리고', 'Air from the lungs pushes them open'),
               (4, '공기가 빠지면', '아래부터 닫힌다', 'then they close from the bottom up'),
               (6, '이 한 번이', f'단 {PERIOD_MS:.0f}ms', f'One cycle takes just {PERIOD_MS:.0f} ms')]),
    dict(id='air', bars=2, label=f"{F['air']}배 느리게",
         caps=[(0, '닫히면 아래에', '압력이 쌓이고', 'Closed: pressure builds below'),
               (2, '열리면 공기가', '훅 빠져나간다', 'Open: a puff of air escapes'),
               (4, '반전! 근육이', '떠는 게 아니다', f'Twist: no muscle twitches {HZ}x a second'),
               (6, '바람과 탄력이', '저절로 여닫는다', 'Airflow and elasticity do it')]),
    dict(id='pitch', bars=2, label=f"{F['pitch']}배 느리게",
         caps=[(0, '위에서 보면', 'V자 틈이 깜빡', 'From above: a V-shaped slit blinks'),
               (2, '틈이 닫힐 때마다', '공기 덩어리 하나', 'Each closure chops off one puff'),
               (4, '성대를 당기면', '2배 빨리 떤다', 'Stretch them: twice as fast'),
               (6, f'{HZ2}Hz', '한 옥타브 위', f'{HZ2} Hz: one octave up')]),
    dict(id='tract', bars=2, label=f"{F['tract']}배 느리게", no_snap=True,
         caps=[(0, '하지만 성대 소리는', '그냥 "부—"', 'But the folds alone just buzz'),
               (2, f'목과 입 {TRACT_CM:.0f}cm가', '울림통이 된다', f'Throat and mouth: a {TRACT_CM:.0f} cm resonator'),
               (4, '어떤 높이는 키우고', '어떤 높이는 줄여', 'It boosts some pitches, cuts others'),
               (6, '그게 네', '목소리 색깔', 'That is the colour of your voice')]),
    dict(id='vowel', bars=2, label=f"{F['vowel']}배 느리게", no_snap=True,
         caps=[(0, '혀를 낮추면', '"아"', 'Tongue low: "ah"'),
               (2, '혀를 앞으로 올려', '"이"', 'Tongue high and front: "ee"'),
               (4, '입술을 모으면', '"우"', 'Lips rounded: "oo"'),
               (6, '떨림은 성대가', '글자는 입이 만든다', 'Folds make the buzz, the mouth makes the words')]),
    dict(id='end', bars=1, label='실제 속도'),
]
BANNER = {'fold': ('1', '무엇이 떠나?', f'성대 두 장(약 {FOLD_MM / 10:.0f}cm)'),
          'air': ('2', '누가 여닫나?', '근육 아닌 바람'),
          'pitch': ('3', '높낮이는?', '당기면 빨리 떤다'),
          'tract': ('4', '왜 웅웅 울리나?', f'목과 입이 {TRACT_CM:.0f}cm 울림통'),
          'vowel': ('5', '아·이·우는?', '혀와 입술이 통을 바꿈')}
PAIN = {'fold': '속삭일 땐 성대가 안 떨린다',
        'air': '감기로 성대가 부으면 쉰 목소리',
        'pitch': '변성기: 성대가 길고 두꺼워진다',
        'tract': '헬륨: 떨림은 그대로, 울림만 높아짐',
        'vowel': '속삭여도 글자가 들리는 이유'}
SFX = {
    'real': [(0.0, 'whoosh', 0.4)],
    'fold': [(0.0, 'tick', 0.5)],
    'air': [(0.0, 'click', 0.5)],
    'pitch': [(0.0, 'tick', 0.5)],
    'tract': [(0.0, 'tick', 0.4)],
    'vowel': [(0.0, 'click', 0.4)],
    'end': [(0.0, 'whoosh', 0.4)],
}
SNAP_POW = 3.5   # 코어(dp3_core.SNAP_POW)와 같은 값: 박 직후로 몰린 시간에서 소리 시각을 되짚을 때 씀

# =====================================================================
# 시간·위상
def u_warp(cx):
    """박 강세로 휜 장 안 시간(실제 속도·no_snap 장은 그대로)."""
    if cx.seg.get('label') == '실제 속도' or cx.seg.get('no_snap'): return cx.u
    return min(cx.seg_len, max(0.0, cx.mt * CYCLE_BEATS * cx.beat - cx.seg['t0']))
def cycles_of(sid, bw):
    """장 안에서 bw박까지 성대가 여닫은 횟수. 높낮이 장은 4박부터 2배(한 옥타브 위)."""
    if sid == 'pitch': return bw if bw < 4 else 4 + 2 * (bw - 4)
    return bw * CPB[sid]
def seg_total(s, beat):
    nb = (s['t1'] - s['t0']) / beat
    if s['id'] in ('real', 'end'): return F0 * (s['t1'] - s['t0'])
    return cycles_of(s['id'], nb)
def counter(cx):
    tot = 0.0
    for j, s in enumerate(cx.ep.segs):
        if j < cx.si: tot += seg_total(s, cx.beat)
        elif j == cx.si:
            if s['id'] in ('real', 'end'): tot += F0 * cx.u
            else: tot += cycles_of(s['id'], u_warp(cx) / cx.beat)
            break
    return tot
def bump(x): return math.sin(math.pi * x) ** 0.8 if 0.0 < x < 1.0 else 0.0
GAP = 1.3                                    # 한쪽 성대가 가운데에서 벌어지는 최대 폭(mm, 보이게 조금 과장)
def gaps(ph):
    """한 번 여닫는 동안(위상 0~1) 아래 가장자리·위 가장자리의 반쪽 틈(mm). 아래가 먼저 열리고 먼저 닫힘. 위상 0 = 막 닫힌 순간."""
    return GAP * bump((ph - 0.30) / 0.50), GAP * bump((ph - 0.50) / 0.50)
def pressure(ph):
    """성대 아래 압력(상대값 0~1): 닫힌 동안 쌓이고 열리면 떨어짐."""
    if ph < 0.30: return 0.55 + 0.45 * ease(ph / 0.30)
    if ph < 0.80: return 1.0 - 0.45 * ease((ph - 0.30) / 0.50)
    return 0.55
_QN = 400
_QT = np.cumsum([min(*gaps(i / _QN)) for i in range(_QN + 1)]); _QT = _QT / _QT[-1]
def flowed(cyc):
    """지금까지 성대 틈으로 빠져나간 공기량(한 번 여닫을 때 1)."""
    k = math.floor(cyc); return k + float(_QT[int((cyc - k) * _QN)])

# =====================================================================
# 소리: (1) 성대 '부—' 소리(톱니 떨림을 모음 울림으로 거름; 속도 2배마다 +6반음, 실제 속도에서 진짜 124.8Hz '아')
#       (2) 느린 장에서는 성대가 닫힐 때마다 '톡'(한 번의 공기 덩어리가 울림통을 치는 소리), 열릴 때 '훅'
def _formant(x, forms, SR, tilt=1.0):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); H = np.ones(len(f))
    for (Fi, Bw) in zip(forms, (90.0, 110.0, 170.0)):
        H *= Fi * Fi / np.sqrt((Fi * Fi - f * f) ** 2 + (f * Bw) ** 2)
    H *= 1 / (1 + (f / 3800.0) ** 4)
    return np.fft.irfft(X * H, len(x))
def vowel_at(sid, b):
    """(앞 모음, 뒤 모음, 섞임 0~1)."""
    if sid == 'tract': return ('n', 'a', ease((b - 7.0) / 1.0))
    if sid == 'vowel':
        seq = ['a', 'i', 'u', 'a']; k = min(3, int(b // 2)); f = b - 2 * k
        if k == 0: return ('a', 'a', 0.0)
        return (seq[k - 1], seq[k], ease(f / 0.5))
    return ('a', 'a', 0.0)
def _unwarp(w):
    """박 안에서 휜 위치 w(0~1)가 실제로 보이는 위치."""
    return 1 - (1 - w) ** (1 / SNAP_POW)
_orig_music = _dpc.Episode.music
def _music(self):
    out = _orig_music(self)
    if getattr(self.m, '__name__', '') != __name__: return out
    SR = _chip.SR; n = len(out); t = np.arange(n) / SR; beat = self.beat
    fq = np.zeros(n); amp = np.zeros(n)
    for s in self.segs:
        i0, i1 = int(s['t0'] * SR), min(n, int(s['t1'] * SR)); st = STEP[s['id']]
        fq[i0:i1] = F0 * 2 ** (-(6 - st) * 0.5); amp[i0:i1] = 0.45 + 0.09 * st
        if s['id'] == 'pitch': fq[int((s['t0'] + 4 * beat) * SR):i1] *= 2
        if st == 6:
            fb = ((t[i0:i1] - s['t0']) / beat) % 1.0
            amp[i0:i1] = 0.55 + 0.45 * np.exp(-fb * 3.0)                 # 박마다 '아! 아!'
    k = int(0.06 * SR); ker = np.ones(k) / k
    fq = np.convolve(fq, ker, 'same'); amp = np.convolve(amp, ker, 'same')
    fq[:k] = fq[k]; fq[-k:] = fq[-k - 1]; amp[:k] = amp[k]; amp[-k:] = amp[-k - 1]
    fq = fq * (1 + 0.012 * np.sin(2 * np.pi * 5.2 * t))                  # 사람 목소리처럼 살짝 떨림
    ph = np.cumsum(fq) / SR
    src = (2 * (ph % 1.0) - 1) * amp
    voice = np.zeros(n); fade = int(0.02 * SR)
    def chunk(t0, t1, v):
        i0, i1 = max(0, int(t0 * SR) - fade), min(n, int(t1 * SR) + fade)
        if i1 - i0 < 4 * fade: return
        y = _formant(src[i0:i1], FORM[v], SR) if v != 'raw' else src[i0:i1] * 3.0
        w = np.ones(i1 - i0); w[:2 * fade] = np.linspace(0, 1, 2 * fade); w[-2 * fade:] = np.linspace(1, 0, 2 * fade)
        voice[i0:i1] += y * w
    pops = np.zeros(n)
    def pop(tp, v, g):
        i0 = int(tp * SR); L = int(0.16 * SR)
        if i0 < 0 or i0 + L > n: return
        tt = np.arange(L) / SR; f1, f2, f3 = FORM[v]
        sig = (np.sin(2 * np.pi * f1 * tt) + 0.6 * np.sin(2 * np.pi * f2 * tt) + 0.3 * np.sin(2 * np.pi * f3 * tt)) * np.exp(-tt / 0.014)
        sig += 0.9 * np.sin(2 * np.pi * 110 * tt) * np.exp(-tt / 0.035)
        pops[i0:i0 + L] += sig * g
    rng = np.random.RandomState(7)
    def puff(tp, g):
        i0 = int(tp * SR); L = int(0.14 * SR)
        if i0 < 0 or i0 + L > n: return
        x = rng.randn(L); X = np.fft.rfft(x); f = np.fft.rfftfreq(L, 1 / SR); X *= np.exp(-((f - 1800) / 1400.0) ** 2)
        tt = np.arange(L) / SR
        pops[i0:i0 + L] += np.fft.irfft(X, L) * np.sin(np.pi * tt / tt[-1]) ** 1.5 * g * 0.06
    for s in self.segs:
        sid = s['id']; t0 = s['t0']; nb = int(round((s['t1'] - t0) / beat))
        if sid in ('real', 'end'): chunk(t0, s['t1'], 'a'); continue
        if sid == 'tract':
            chunk(t0, t0 + 2 * beat, 'raw'); chunk(t0 + 2 * beat, s['t1'], 'n')
        elif sid == 'vowel':
            for k2, v in enumerate(['a', 'i', 'u', 'a']): chunk(t0 + 2 * k2 * beat, t0 + 2 * (k2 + 1) * beat, v)
        else: chunk(t0, s['t1'], 'a')
        # 닫히는 순간(위상 0)과 열려 공기가 빠지는 순간(위상 0.5)
        tot = cycles_of(sid, nb)
        for j in range(int(round(tot * 2))):
            c = j / 2.0
            if sid == 'pitch': bw = c if c < 4 else 4 + (c - 4) / 2
            else: bw = c / CPB[sid]
            if not s.get('no_snap'):
                kb = math.floor(bw + 1e-9); bw = kb + _unwarp(bw - kb)
            tp = t0 + bw * beat
            if sid == 'tract': v = 'n'
            elif sid == 'vowel': v = ['a', 'i', 'u', 'a'][min(3, int(bw // 2))]
            else: v = 'a'
            on_beat = abs(bw - round(bw)) < 1e-6
            if j % 2 == 0: pop(tp, v, 1.0 if on_beat else 0.6)
            elif CPB[sid] <= 1.0: puff(tp, 1.0)
    rm = np.sqrt(np.mean(out ** 2)) + 1e-9
    out = out + voice * (rm / (np.sqrt(np.mean(voice ** 2)) + 1e-9)) * 0.42 + pops * (rm / (np.sqrt(np.mean(pops ** 2)) + 1e-9)) * 0.40
    out = out / max(1e-6, np.abs(out).max()) * 0.85
    return out.astype(np.float32)
_dpc.Episode.music = _music

# =====================================================================
M = dict(MATS)
M['skin'] = ramp('3e2731', '733e39', 'b86f50', 'd8946a', 'e8b796', 'f6d8c0')
M['hair'] = ramp('0c0a12', '181425', '2a2030', '3e2731', '5a3a3a', '7a5248')
M['muc'] = ramp('2a0a18', '4a1020', '68182c', '8a2438', 'a22633', 'c03a48')
M['pad'] = ramp('a22633', 'b55088', 'd8506a', 'f6757a', 'f6757a', 'f6757a')
M['lum'] = ramp('3e2731', '3e2731', '3e2731', '3e2731', '3e2731', '3e2731')
M['mucc'] = ramp('f6757a', 'f6757a', 'f6757a', 'f6757a', 'f6757a', 'f6757a')
M['cart'] = ramp('2a3450', '465878', '6e86a8', '9cb4d0', 'c8dcec', 'f0f8ff')
M['fold'] = ramp('8b9bb4', 'c0cbdc', 'e4eaf4', 'ffffff', 'ffffff', 'ffffff')
M['dark'] = ramp('07060c', '0b0a14', '100e1c', '141224', '181628', '1e1c30')
M['epi'] = ramp('5a3a2a', '8a5a40', 'c08a60', 'e8b890', 'f6d8b8', 'fff0dc')
M['_shiny'] = {'fold'}

ELEV = 14.4775
def shot(target, half, ycen=300, yaw=0, elev=ELEV):
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    tg = np.asarray(target, float); dist = 400.0 * half / 20
    fov = 2 * math.degrees(math.atan(half / dist))
    eye = tg + d * dist
    f = -d; r = np.cross(f, (0.0, 1.0, 0.0)); r /= np.linalg.norm(r); up = np.cross(r, f)
    ppu = round(240 / half * 2) / 2; w = (240 - ycen) / ppu
    return (eye - up * w, tg - up * w, fov)
def cam_of(sh): return Cam(sh[0], sh[1], fov=sh[2])

# =====================================================================
# 2D 도구(원본 270x480)
FONTD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts')
_TXT = {}
def tmask(s, bold=True):
    key = (s, bold)
    if key not in _TXT:
        f = ImageFont.truetype(os.path.join(FONTD, 'Galmuri11-Bold.ttf' if bold else 'Galmuri11.ttf'), 11)
        w = int(ImageDraw.Draw(Image.new('L', (1, 1))).textlength(s, font=f)) + 2
        im = Image.new('L', (w, 15), 0); d = ImageDraw.Draw(im); d.fontmode = '1'; d.text((0, 0), s, font=f, fill=255)
        _TXT[key] = np.asarray(im) > 127
    return _TXT[key]
def ntext(img, s, x, y, col, bold=True, center=False, shadow=True, right=False):
    m = tmask(s, bold); h, w = m.shape
    if center: x = x - w // 2
    if right: x = x - w
    x, y = int(x), int(y); H, W = img.shape[:2]
    for (ox, oy, c_) in ([(1, 1, (5, 6, 12))] if shadow else []) + [(0, 0, col)]:
        ys, xs = np.nonzero(m); ys = ys + y + oy; xs = xs + x + ox
        ok = (ys >= 0) & (ys < H) & (xs >= 0) & (xs < W); img[ys[ok], xs[ok]] = c_
    return w
def tw(s, bold=True): return tmask(s, bold).shape[1]
def rect(img, x0, y0, x1, y1, col):
    H, W = img.shape[:2]; x0, x1 = max(0, int(x0)), min(W, int(x1)); y0, y1 = max(0, int(y0)), min(H, int(y1))
    if x1 > x0 and y1 > y0: img[y0:y1, x0:x1] = col
def dot(img, x, y, col, s=2): rect(img, x, y, x + s, y + s, col)
INKC = (8, 8, 16); WH = (255, 255, 255); YL = (254, 231, 97); OR = (247, 118, 34); RD = (228, 59, 68); NAV = (38, 43, 68)
CYAN = (44, 232, 245); SKY = (134, 200, 240)

def chip_box(img, s, x, y, bg, fg, center=False, bold=None, pad=3):
    if bold is None: bold = not any(ch.isdigit() for ch in s)
    w = tw(s, bold) + 2 * pad
    if center: x = x - w // 2
    x = int(min(266 - w, max(4, x)))
    rect(img, x - 1, y - 1, x + w + 1, y + 14, INKC); rect(img, x, y, x + w, y + 13, bg)
    ntext(img, s, x + pad, y + 1, fg, bold, shadow=False)
    return x, w
def star(img, x, y, r, col=YL):
    for a in np.linspace(0, 2 * math.pi, 8, endpoint=False):
        line2(img, x + 2 * math.cos(a), y + 2 * math.sin(a), x + r * math.cos(a), y + r * math.sin(a), col)
def callout(img, s, ax, ay, bx, by):
    """흰 상자 + 가는 지시선 이름표."""
    w = tw(s) + 6
    bx = int(min(264 - w, max(6, bx)))
    cxb = bx + w / 2; cyb = by + 7
    ex = bx if ax < bx else (bx + w if ax > bx + w else cxb); ey = by + 13 if ay > by + 13 else (by if ay < by else cyb)
    line2(img, ex, ey, ax, ay, INKC); line2(img, ex + 1, ey, ax + 1, ay, WH)
    rect(img, ax - 1, ay - 1, ax + 2, ay + 2, YL)
    rect(img, bx - 1, by - 1, bx + w + 1, by + 15, INKC); rect(img, bx, by, bx + w, by + 14, WH)
    ntext(img, s, bx + 3, by + 1, INKC, True, shadow=False)

class Paint:
    """잘린 면 위 2D 덧그림: 장면 좌표 다각형을 화면에 투영해 도트로 칠함."""
    def __init__(self, img, cam, z=0.0):
        self.im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)); self.d = ImageDraw.Draw(self.im); self.d.fontmode = '1'
        self.cam = cam; self.z = z
    def P(self, pts):
        a = np.asarray(pts, float).reshape(-1, 2)
        s = self.cam.proj(np.c_[a, np.full(len(a), self.z)])[0]
        return [(float(x), float(y)) for x, y in s]
    def poly(self, pts, col, outline=INKC):
        q = self.P(pts); self.d.polygon(q, fill=tuple(int(v) for v in col))
        if outline is not None: self.d.line(q + [q[0]], fill=tuple(outline), width=1)
    def line(self, pts, col, width=1):
        self.d.line(self.P(pts), fill=tuple(int(v) for v in col), width=width)
    def out(self): return np.asarray(self.im).astype(float)

def cnt_txt(v): return f'{int(v):04d}'
def hud(img, cx):
    """위쪽 고정 계기판(원본 y 155~173): 왼쪽 속도 눈금 6칸, 가운데 속도 칩('2배 빨리!'), 오른쪽 누적 떨림 수."""
    sid = cx.seg['id']; f = F[sid]; st = STEP[sid]; age = cx.u
    y = 158
    rect(img, 4, y - 3, 266, y + 16, (12, 12, 24)); rect(img, 4, y - 3, 266, y - 2, (58, 68, 102))
    ntext(img, '속도', 8, y, (139, 155, 180), True, shadow=False)
    for k in range(6):
        x0 = 34 + k * 9; on = k < st
        col = (254, 174, 52) if k < 4 else (247, 118, 34) if k < 5 else (228, 59, 68)
        rect(img, x0, y + 1, x0 + 7, y + 12, col if on else (38, 43, 68))
        if on: rect(img, x0, y + 1, x0 + 7, y + 3, (254, 231, 97))
    prev = cx.ep.segs[cx.si - 1]['id'] if cx.si > 0 else None
    if prev and age < 0.75:
        if sid == 'fold': s = f"{F['fold']}배 느리게!"
        elif sid == 'end': s = '실제 속도!'
        else: s = f"{F[prev] // f}배 빨리!"
        pop = 2 if age < 0.12 else 1 if age < 0.3 else 0
        x, w = chip_box(img, s, 128, y - pop, YL, INKC, center=True)
        if age < 0.12: rect(img, x - 3, y - pop - 3, x + w + 3, y - pop - 2, WH)
    else:
        s = '실제 속도' if f == 1 else f'1/{f}'
        chip_box(img, s, 128, y, (58, 68, 102) if f > 1 else RD, WH, center=True)
    x0, x1 = 176, 264; rect(img, x0, y - 1, x1, y + 14, INKC); rect(img, x0 + 1, y, x1 - 1, y + 13, (40, 18, 36))
    ntext(img, '떨림', x0 + 4, y + 1, (246, 117, 122), True, shadow=False)
    ntext(img, cnt_txt(counter(cx)), x1 - 4, y + 1, (255, 200, 210), False, shadow=False, right=True)

def banner(img, cx):
    sid = cx.seg['id']
    if sid not in BANNER: return
    n, q, a = BANNER[sid]; age = cx.u
    y = 176; x0, x1 = 6, 264
    slide = int(max(0.0, 1 - age / 0.25) * 30)
    rect(img, x0 - 1 - slide, y - 1, x1 + 1 - slide, y + 18, INKC)
    for xx in range(x0 - slide, x1 - slide):
        on = ((xx // 3) % 2) == 0
        rect(img, xx, y, xx + 1, y + 2, YL if on else INKC); rect(img, xx, y + 15, xx + 1, y + 17, YL if on else INKC)
    rect(img, x0 - slide, y + 2, x1 - slide, y + 15, (24, 20, 37))
    disc = disc_mask(img.shape[0], img.shape[1], x0 + 10 - slide, y + 8, 6); img[disc] = YL
    ntext(img, n, x0 + 8 - slide, y + 2, INKC, False, shadow=False)
    ntext(img, q, x0 + 22 - slide, y + 2, WH, True)
    b_ = not any(ch.isdigit() for ch in a)
    aw = tw(a, b_) + 8
    rect(img, 135 - aw // 2 - 1, y + 19, 135 + aw // 2 + 1, y + 33, INKC); rect(img, 135 - aw // 2, y + 20, 135 + aw // 2, y + 32, (60, 18, 24))
    ntext(img, a, 135, y + 20, (255, 96, 96), b_, center=True, shadow=False)

def end_sign(img, a):
    s = '구독 + 댓글'; w = tw(s) + 12; x = 135 - w // 2; y = 386
    sub = img.copy()
    rect(sub, x, y, x + w, y + 14, OR); rect(sub, x + 2, y - 1, x + w - 2, y + 15, OR)
    ntext(sub, s, x + 6, y + 1, WH, True, shadow=False)
    img[:] = img * (1 - a) + sub * a

def background(t):
    bg = np.zeros((480, 270, 3)); bg[:] = (24, 20, 37)
    yy, xx = np.mgrid[0:480, 0:270]
    g = (((xx + int(t * 4)) % 18 == 0) | ((yy + int(t * 3)) % 18 == 0))
    bg[g] = (38, 43, 68)
    return bg

def gauge_v(img, x, y0, y1, k, col, label, val):
    """작은 세로 계기(부품 옆에서 같이 움직임)."""
    rect(img, x - 9, y0 - 14, x + 27, y1 + 16, INKC); rect(img, x - 8, y0 - 13, x + 26, y1 + 15, (24, 20, 37))
    ntext(img, label, x + 9, y0 - 13, (192, 203, 220), True, center=True, shadow=False)
    rect(img, x + 6, y0, x + 13, y1, (58, 68, 102))
    yt = int(y1 - np.clip(k, 0, 1) * (y1 - y0)); rect(img, x + 7, yt, x + 12, y1, col)
    ntext(img, val, x + 9, y1 + 2, WH, True, center=True, shadow=False)

# =====================================================================
# 장면 B: 성대 단면(앞에서 본 관상 단면, 단위 mm). 숨길을 세로로 반 갈라 앞 절반을 떼어 냄. 성문 = y 0.
CLZ = ((0, 0, 1), 0.0)
def inner_profile(gl, gu, bulge=0.0):
    gl = max(gl, 0.06); gu = max(gu, 0.06)
    return [(9.0, -46.0), (9.0, -17.0), (8.6, -11.0), (6.2, -6.6), (gl + 1.5, -4.7 + bulge), (gl, -3.5 + bulge), (gu, -0.8 + bulge),
            (gu + 0.9, 0.5 + bulge), (7.5, 1.8), (11.5, 3.8), (11.5, 7.0), (8.2, 9.0), (6.6, 11.5), (7.6, 15.0), (11.0, 22.0), (13.0, 31.0)]
def larynx_mesh(gl, gu, bulge):
    prof = inner_profile(gl, gu, bulge) + [(18.0, 31.0), (18.0, -9.0), (14.0, -15.0), (13.0, -46.0), (9.0, -46.0)]
    return [lathe(prof, 28, 'muc', close=False, clip=CLZ, cap='lum', oid=1)]
def coronal(cx, bg, cam, cyc):
    ph = cyc % 1.0; gl, gu = gaps(ph)
    bulge = 0.35 * math.sin(math.pi * min(1.0, ph / 0.3)) if ph < 0.3 else 0.0     # 압력에 살짝 들림
    fr = render(larynx_mesh(gl, gu, bulge), cam, M, bg=bg); img = fr.col
    pa = Paint(img, cam)
    for sg in (-1, 1):
        X = lambda pts: [(sg * x, y) for (x, y) in pts]
        pa.poly(X(inner_profile(gl, gu, bulge) + [(18.0, 31.0), (18.0, -9.0), (14.0, -15.0), (13.0, -46.0)]), (246, 117, 122))   # 잘린 살(점막)
        pa.poly(X([(14.8, -7.0), (17.4, -7.0), (17.4, 30.0), (14.8, 30.0)]), (156, 180, 208))                 # 갑상 연골(방패)
        pa.poly(X([(10.4, -19.5), (13.4, -19.5), (13.4, -11.0), (10.4, -11.0)]), (156, 180, 208))             # 윤상 연골(반지)
        for yc in (-27.0, -35.0, -43.0): pa.poly(X([(10.2, yc - 2.2), (12.4, yc - 2.2), (12.4, yc + 2.2), (10.2, yc + 2.2)]), (200, 220, 236))   # 기관 고리
        mus = X([(gl + 2.5, -3.6 + bulge), (gu + 2.2, -1.0 + bulge), (8.6, 0.9), (13.4, 1.6), (13.4, -7.0), (9.4, -8.2), (7.2, -6.0)])
        pa.poly(mus, (162, 38, 51))                                                                            # 성대근(갑상피열근)
        for k in range(4):
            y = -6.4 + 1.6 * k; pa.line(X([(gl + 3.0 + 0.5 * k, y), (12.6, y - 0.2)]), (228, 59, 68))
        pa.line(X([(gl + 1.2, -4.6 + bulge), (gl, -3.5 + bulge), (gu, -0.8 + bulge), (gu + 0.9, 0.5 + bulge)]), (255, 255, 255), 2)    # 흰 성대 인대(가장자리)
    img = pa.out()
    proj = lambda P: cam.proj(np.asarray(P, float))[0]
    return img, proj, ph, gl, gu
_INY = None
def lumen_r(y, gl, gu):
    pr = inner_profile(gl, gu); return float(np.interp(y, [p[1] for p in pr], [p[0] for p in pr]))
def air_dots(img, proj, cyc, t, gl, gu, n=120, span=(-46.0, 34.0)):
    q = flowed(cyc); p = pressure(cyc % 1.0)
    for i in range(n):
        s = (hash01(i, 1) + q * 0.21) % 1.0
        y = span[0] + (span[1] - span[0]) * s + 0.5 * math.sin(t * 5 + i)
        R = lumen_r(y, gl, gu)
        if R < 0.35: continue
        x = (hash01(i, 2) * 2 - 1) * 0.78 * R + 0.25 * math.sin(t * 4 + i * 1.3)
        sp = proj((x, y, 0.2))
        if y < -3.5:
            col = WH if (p > 0.85 and i % 2 == 0) else CYAN
            if p > 0.8 and y > -16: sp = (sp[0], sp[1] + (1 if i % 3 == 0 else 0))
        else: col = SKY
        dot(img, sp[0], sp[1], col)
def puffs(img, proj, cyc, gl, gu):
    """열릴 때마다 위로 올라가는 공기 덩어리(=소리의 압력 한 번)."""
    for j in range(int(cyc) - 2, int(cyc) + 1):
        a = cyc - j - 0.55
        if j < 0 or not (0 < a < 1.3): continue
        y = 2.0 + a * 24.0; R = lumen_r(y, gl, gu) * 0.85
        for k in range(-6, 7):
            x = R * k / 6.0; sp = proj((x, y - 1.6 * (k / 6.0) ** 2, 0.3))
            dot(img, sp[0], sp[1], YL if a < 0.9 else (254, 174, 52))

def draw_fold(cx, bg):
    uw = u_warp(cx); bw = uw / cx.beat; b = cx.u / cx.beat; cyc = cycles_of('fold', bw)
    cam = cam_of(shot(lerp((0.0, -5.5, 0.0), (0.0, -1.5, 0.0), ease(b / 8)), 27.0, 300))
    img, proj, ph, gl, gu = coronal(cx, bg, cam, cyc)
    air_dots(img, proj, cyc, cx.t, gl, gu); puffs(img, proj, cyc, gl, gu)
    c0 = proj((0, -2.0, 0.3)); since = (cyc % 1.0) * 4 * cx.beat
    if b > 0.5 and since < 0.14: star(img, c0[0], c0[1], 3 + 60 * since)                      # '탁' 닫힘
    if ph < 0.30:                                                                              # 압력이 아래에서 밀어 올림
        for sx in (-3.2, 3.2):
            p0 = proj((sx, -10.5 + 1.2 * (ph / 0.3), 0.3)); arrow2(img, p0[0], p0[1] + 9, p0[0], p0[1], YL, 3)
    elif 0.30 <= ph < 0.5:
        for sg in (-1, 1):
            p0 = proj((sg * (gl + 0.2), -3.6, 0.3)); arrow2(img, p0[0] - sg * 2, p0[1], p0[0] + sg * 8, p0[1], YL, 3)
    elif 0.58 <= ph < 0.82:
        for sg in (-1, 1):
            p0 = proj((sg * (gl + 3.0), -4.0, 0.3)); arrow2(img, p0[0] + sg * 6, p0[1], p0[0] - sg * 3, p0[1], CYAN, 3)
    lab = '닫힘: 압력 쌓임' if ph < 0.30 else '아래부터 열림' if ph < 0.5 else '공기 빠져나감' if ph < 0.62 else '아래부터 닫힘'
    chip_box(img, lab, 8, 366, NAV, WH)
    p1 = proj((-6.5, -2.6, 0.2)); callout(img, '성대', p1[0], p1[1], 10, 232)
    if b >= 2:
        p2 = proj((7.0, -8.5, 0.2)); callout(img, '폐에서 온 공기', p2[0] - 14, p2[1] + 6, 176, 366)
    chip_box(img, f'실제 시간: {CH_REAL_MS:.0f}ms', 262, 214, (58, 68, 102), WH)
    return img

def draw_air(cx, bg):
    uw = u_warp(cx); bw = uw / cx.beat; b = cx.u / cx.beat; cyc = cycles_of('air', bw)
    cam = cam_of(shot(lerp((-2.0, -1.0, 0.0), (-2.0, -8.5, 0.0), ease(b / 8)), 48.0, 300))
    img, proj, ph, gl, gu = coronal(cx, bg, cam, cyc)
    air_dots(img, proj, cyc, cx.t, gl, gu, n=170); puffs(img, proj, cyc, gl, gu)
    c0 = proj((0, -2.0, 0.3)); since = ph * 2 * cx.beat
    if b > 0.5 and since < 0.14: star(img, c0[0], c0[1], 3 + 60 * since)
    if 0.5 <= ph < 0.62:
        p0 = proj((0, 4.0, 0.3)); star(img, p0[0], p0[1], 2 + 30 * (ph - 0.5) * 2 * cx.beat, WH)
    if ph < 0.30:
        for sx in (-4.0, 0.0, 4.0):
            p0 = proj((sx, -12.0 + 2.0 * (ph / 0.3), 0.3)); arrow2(img, p0[0], p0[1] + 10, p0[0], p0[1], YL, 3)
    p = pressure(ph)
    gauge_v(img, 232, 240, 322, p, RD if p > 0.85 else OR, '압력', '쌓임' if ph < 0.30 else '빠짐' if ph < 0.8 else '낮음')
    p1 = proj((-9.0, -30.0, 0.2)); callout(img, '기관(숨길)', p1[0] + 4, p1[1], 8, 352)
    if b >= 4:
        p2 = proj((-10.5, -3.0, 0.2)); callout(img, '성대근: 조이기만', p2[0], p2[1], 8, 222)
    return img

# =====================================================================
# 장면 C: 위에서 내려다본 성대(후두 내시경 방향, 단위 mm). 숨길 축이 카메라 쪽(+z), 위쪽이 몸 앞.
YP = -10.0                                   # 성대 뒤 끝(피열 연골 쪽)
def top_meshes(g, k):
    """g: 반쪽 틈(mm), k: 당김 0~1(앞 끝이 3mm 앞으로)."""
    ya = YP + FOLD_MM + 3.0 * k; sh = 3.0 * k
    ms = [box(60, 64, 1, 'dark', oid=1).xf(T(0, 2, -9))]
    arc = [(22 * math.cos(a), 2 + sh * max(0.0, math.sin(a)) + 23 * math.sin(a)) for a in np.radians(np.linspace(215, -35, 26))]
    arc2 = [(19 * math.cos(a), 2 + sh * max(0.0, math.sin(a)) + 20 * math.sin(a)) for a in np.radians(np.linspace(-35, 215, 26))]
    ms.append(extrude(arc + arc2, 5.0, 'cart', oid=2).xf(T(0, 0, -1.0)))
    for sg in (1, -1):
        outer = [(sg * 17 * math.cos(a), 1.5 + sh * max(0.0, math.sin(a)) + 18.5 * math.sin(a)) for a in np.radians(np.linspace(90, -90, 20))]
        yin = ya + 2.0
        inner = [(sg * (0.7 + 4.4 * math.sin(math.pi * s) ** 0.7), -13.0 + s * (yin + 13.0)) for s in np.linspace(0, 1, 14)]
        ms.append(extrude(outer + inner, 4.0, 'pad', oid=3).xf(T(0, 0, 0)))
        med = [(sg * (0.12 + 0.3 * s + g * math.sin(math.pi * s) ** 0.9), ya + (YP - ya) * s) for s in np.linspace(0, 1, 11)]
        ms.append(extrude(med + [(sg * 7.0, YP), (sg * 7.0, ya - 1.0)], 2.0, 'fold', oid=4).xf(T(0, 0, -2.5)))
        ms.append(sphere(2.8, 12, 'pad', oid=5).xf(T(sg * 2.7, -12.6, 1.2)))
    leaf = [(-7, 17), (-5, 23), (0, 25.5), (5, 23), (7, 17), (3, 15.6), (0, 15.2), (-3, 15.6)]
    ms.append(extrude([(x, y + sh) for (x, y) in leaf], 3.0, 'epi', oid=6).xf(T(0, 0, 2.6)))
    return ms, ya
def draw_pitch(cx, bg):
    uw = u_warp(cx); bw = uw / cx.beat; b = cx.u / cx.beat; cyc = cycles_of('pitch', bw); ph = cyc % 1.0
    k = ease((bw - 4.0) / 0.5)
    gl, gu = gaps(ph); g = gu * (1 - 0.4 * k)
    cam = cam_of(shot(lerp((0.0, 2.0, 0.0), (0.0, 4.5, 0.0), ease(b / 8)), 42.0, 300))
    ms, ya = top_meshes(g, k)
    fr = render(ms, cam, M, bg=bg); img = fr.col
    proj = lambda P: cam.proj(np.asarray(P, float))[0]
    c0 = proj((0, (ya + YP) / 2, -1.4))
    per = cx.beat / (1 if bw < 4 else 2); since = ph * per
    if b > 0.4 and since < 0.12: star(img, c0[0], c0[1], 3 + 60 * since)                        # 닫힐 때마다 '탁'
    if 0.55 < ph < 1.0:                                                                          # 빠져나온 공기 덩어리(카메라 쪽으로 퍼짐)
        r = 3 + 26 * (ph - 0.55) / 0.45
        circle2(img, c0[0], c0[1], r, YL if ph < 0.85 else (254, 174, 52), 1)
    # 성대 길이 자
    a0, a1 = proj((9.5, YP, 2.2)), proj((9.5, ya, 2.2))
    line2(img, a0[0], a0[1], a1[0], a1[1], YL); line2(img, a0[0] - 3, a0[1], a0[0] + 3, a0[1], YL); line2(img, a1[0] - 3, a1[1], a1[0] + 3, a1[1], YL)
    ntext(img, f'약 {FOLD_MM / 10:.0f}cm' if k < 0.5 else '당겨서 팽팽', a0[0] + 5, (a0[1] + a1[1]) / 2 - 6, YL, True)
    if k > 0:
        for sx in (-6, 6):
            p0 = proj((sx, ya + 4.0, 3.0)); arrow2(img, p0[0], p0[1] + 8, p0[0], p0[1] - 4 * k, YL, 3)
    ntext(img, '몸 앞쪽', 8, 214, (192, 203, 220), True)
    ntext(img, '뒤쪽', 232, 348, (192, 203, 220), True)
    p1 = proj((-3.2, 2.0, -1.4)); callout(img, '성대(흰 띠)', p1[0], p1[1], 8, 232)
    if 2 <= b < 4: callout(img, '성문(공기 틈)', c0[0], c0[1] + 8, 8, 364)
    hz = F0 if bw < 4 else OCT
    chip_box(img, f'{hz:.0f}Hz', 262, 232, OR, WH)
    if bw >= 4: chip_box(img, '한 옥타브 위(예시)', 262, 364, NAV, WH)
    return img

# =====================================================================
# 장면 A: 머리 정중 단면(단위 cm). 얼굴은 오른쪽(+x), 원점 = 입 높이의 목구멍 뒷벽.
TMJ = np.array([-1.0, 2.2])
HEAD = [(9.3, 0.25), (9.75, 0.9), (9.25, 2.2), (11.2, 3.3), (10.9, 4.2), (9.0, 7.3), (9.4, 9.0), (9.2, 11.5), (7.5, 14.6), (3.5, 16.6),
        (-1.5, 16.9), (-6.5, 15.2), (-9.3, 11.5), (-10.0, 7.0), (-9.0, 3.0), (-7.2, -0.5), (-7.0, -6.0), (-7.6, -16.0), (4.7, -16.0),
        (4.6, -10.5), (4.9, -7.8), (4.4, -6.2), (4.6, -5.2), (2.0, -2.0), (0.5, 0.2)]
JAW = [(9.2, -0.25), (9.65, -0.9), (8.9, -1.9), (9.3, -3.4), (8.6, -4.6), (5.0, -5.5), (4.3, -5.3), (1.5, -2.2), (0.3, 0.3), (5.0, 0.4)]
HAIR = [(9.3, 11.6), (9.6, 12.4), (7.9, 15.2), (3.7, 17.2), (-1.6, 17.5), (-6.9, 15.8), (-9.9, 11.8), (-10.6, 7.0), (-9.6, 2.6), (-7.6, -1.0),
        (-7.2, -0.4), (-9.0, 3.0), (-10.0, 7.0), (-9.3, 11.5), (-6.5, 15.2), (-1.5, 16.9), (3.5, 16.6), (7.5, 14.6), (9.2, 11.5)]
SKULL = [(8.6, 8.0), (8.5, 11.3), (7.0, 14.0), (3.3, 15.9), (-1.4, 16.2), (-6.1, 14.6), (-8.6, 11.2), (-9.3, 7.0), (-8.3, 3.6), (-5.5, 2.4),
         (-1.5, 3.0), (2.5, 4.4), (6.0, 6.2)]
_SC = np.mean(np.array(SKULL), 0)
BRAIN = [tuple(_SC + (np.array(p) - _SC) * 0.9) for p in SKULL]
ROOF = [(8.9, 0.5), (8.6, 0.95), (7.5, 1.5), (5.5, 1.8), (4.2, 1.7), (2.4, 1.3), (1.0, 0.9)]       # 입천장 아랫면(앞니 → 물렁입천장)
TONGUE = {   # 혀 윗면: 끝 → 뿌리 8점
    'n': [(8.0, -0.5), (7.0, 0.3), (5.5, 0.7), (4.0, 0.6), (2.6, 0.0), (1.9, -1.5), (1.9, -3.5), (2.4, -4.8)],
    'a': [(7.9, -1.3), (6.8, -1.0), (5.4, -0.9), (4.0, -0.9), (2.6, -1.2), (1.3, -2.2), (1.0, -3.6), (2.0, -4.9)],
    'i': [(8.2, -0.2), (7.3, 0.85), (5.8, 1.4), (4.4, 1.3), (3.3, 0.5), (3.0, -1.2), (3.0, -3.2), (2.9, -4.8)],
    'u': [(7.0, -0.9), (6.2, -0.2), (4.8, 0.6), (3.2, 1.0), (1.9, 0.7), (1.5, -0.9), (1.9, -3.0), (2.5, -4.8)]}
JOPEN = {'n': 0.7, 'a': 1.3, 'i': 0.35, 'u': 0.5}     # 앞니 사이 벌어짐(cm)
LIPPR = {'n': 0.0, 'a': 0.0, 'i': 0.0, 'u': 0.55}     # 입술 내밀기(cm)
_HEADM = {}
def jrot(pts, th):
    a = np.asarray(pts, float).reshape(-1, 2) - TMJ; c, s = math.cos(th), math.sin(th)
    return np.c_[a[:, 0] * c - a[:, 1] * s, a[:, 0] * s + a[:, 1] * c] + TMJ
def shape_of(v0, v1, k):
    tg = lerp(np.array(TONGUE[v0]), np.array(TONGUE[v1]), k)
    return tg, float(lerp(JOPEN[v0], JOPEN[v1], k)), float(lerp(LIPPR[v0], LIPPR[v1], k))
def tract_path(tg, jo):
    """성대 → 입술까지 숨길 가운데 선(울림통)."""
    pts = [(2.8, -8.05), (2.7, -6.6), (1.5, -5.4)]
    for (x, y) in tg[::-1][:3]: pts.append(((0.25 + x) / 2, y))
    for (x, y) in tg[::-1][3:]:
        ry = float(np.interp(x, [p[0] for p in ROOF[::-1]], [p[1] for p in ROOF[::-1]])); pts.append((x, (y + ry) / 2))
    pts.append((9.5, 0.2 - jo * 0.45))
    return np.array(pts)
def path_at(path, s):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]; q = s * d[-1]
    return np.array([np.interp(q, d, path[:, 0]), np.interp(q, d, path[:, 1])])
def head_scene(cx, bg, cam, tg, jo, pr, fold_open, t):
    """머리 단면을 그림. tg: 혀 윗면 8점, jo: 턱 벌림(cm), pr: 입술 내밀기, fold_open: 성대 틈 0~1."""
    th = -jo / 10.2
    if 'head' not in _HEADM:
        _HEADM['head'] = extrude(HEAD, 7.5, 'skin', oid=1).xf(T(0, 0, -3.75))
        _HEADM['hair'] = extrude(HAIR, 8.1, 'hair', oid=3).xf(T(0, 0, -4.05))
    jaw = extrude([tuple(p) for p in jrot(JAW, th)], 7.3, 'skin', oid=2).xf(T(0, 0, -3.65))
    fr = render([_HEADM['head'], _HEADM['hair'], jaw], cam, M, bg=bg); img = fr.col
    pa = Paint(img, cam); J = lambda pts: [tuple(p) for p in jrot(pts, th)]
    FLESH = (232, 183, 150); BONE = (234, 212, 170); MUCO = (246, 117, 122); AIRC = (18, 60, 110); CART = (156, 180, 208)
    pa.poly(J(JAW), FLESH); pa.poly(HEAD, FLESH); pa.poly(HAIR, (62, 39, 49))
    pa.poly(SKULL, BONE); pa.poly(BRAIN, (246, 170, 176))
    for k in range(5):                                                                 # 뇌 주름
        a = _SC + np.array([-5.5 + 2.6 * k, 0.8 * math.sin(k * 1.7)])
        pa.line([tuple(a + (0, -2.2)), tuple(a + (0.7, 0)), tuple(a + (0, 2.4))], (228, 120, 140))
    for k in range(7):                                                                 # 목뼈 7개
        yc = 1.3 - 2.35 * k; xc = -1.85 - 0.03 * (k - 3) ** 2
        pa.poly([(xc - 0.8, yc - 0.85), (xc + 0.8, yc - 0.85), (xc + 0.8, yc + 0.85), (xc - 0.8, yc + 0.85)], BONE)
    # 코안
    pa.poly([(9.2, 2.7), (9.5, 3.4), (8.5, 6.0), (5.5, 6.0), (2.0, 4.4), (0.35, 3.3), (0.35, 2.4), (1.4, 2.6), (4.4, 2.6), (8.8, 2.45)], AIRC)
    pa.poly([(8.2, 3.2), (4.0, 3.2), (3.0, 3.7), (7.8, 4.0)], MUCO, None); pa.poly([(7.6, 4.6), (4.4, 4.5), (3.6, 4.9), (7.0, 5.4)], MUCO, None)
    # 숨길(입안 + 목구멍 + 후두 + 기관)
    lipy = 0.2
    floor = J([(8.1, -1.9), (5.5, -4.0)])
    air = [(9.75 + pr, lipy), (8.9, 0.45)] + ROOF[1:] + [(0.3, 1.5), (0.2, 0.0), (0.25, -4.0), (0.5, -7.0), (1.7, -7.0), (1.9, -8.4), (1.7, -10.0), (1.2, -16.0),
          (3.0, -16.0), (3.3, -10.5), (3.7, -8.6), (3.7, -7.6), (3.4, -6.6), (3.0, -5.6), (2.6, -4.9)] + [tuple(floor[1]), tuple(floor[0])] + J([(8.6, -0.35), (9.6 + pr, -0.3)])
    pa.poly(air, AIRC)
    pa.line([(0.55, -7.1), (0.5, -10.0), (0.3, -16.0)], (115, 62, 57))                 # 식도(닫혀 있음)
    # 입천장 뼈, 물렁입천장(올라가 코 쪽을 막음), 이
    pa.poly([(8.95, 2.35), (4.4, 2.5), (4.2, 1.7), (5.5, 1.8), (7.5, 1.5), (8.6, 0.95), (8.95, 0.5)], BONE)
    pa.poly([(4.3, 2.45), (4.2, 1.7), (2.4, 1.3), (1.0, 0.9), (0.7, 1.4), (0.3, 2.3), (1.3, 2.6)], MUCO)
    pa.poly([(8.75, 0.95), (9.1, 0.95), (9.05, 0.05), (8.82, 0.1)], WH)
    pa.poly(J([(8.3, -1.3), (8.95, -1.3), (8.95, -3.6), (8.0, -4.3), (7.3, -3.6)]), BONE)
    pa.poly(J([(8.5, -0.3), (8.82, -0.25), (8.9, -1.25), (8.55, -1.25)]), WH)
    # 혀(윗면은 모음마다 다름)
    tb = [tuple(p) for p in tg] + [(3.2, -5.4)] + J([(6.0, -4.7), (8.3, -2.4)])
    pa.poly(tb, (228, 59, 68)); pa.line([tuple(p) for p in tg], (246, 117, 122), 1)
    # 입술
    pa.poly([(9.2, 0.2), (9.8 + pr, 0.5), (9.78 + pr, 1.0), (9.3, 1.1)], MUCO)
    pa.poly(J([(9.1, -0.25), (9.7 + pr, -0.5), (9.62 + pr, -1.0), (9.0, -1.0)]), MUCO)
    # 후두: 후두덮개, 갑상·윤상 연골, 기관 고리, 목뿔뼈
    pa.poly([(3.45, -6.9), (3.2, -6.95), (2.2, -4.75), (2.42, -4.62)], (200, 220, 236))
    pa.poly([(3.85, -6.6), (4.5, -7.6), (4.25, -8.9), (3.85, -8.8)], CART)
    pa.poly([(3.5, -9.2), (4.0, -9.2), (4.0, -9.9), (3.5, -9.9)], CART); pa.poly([(1.0, -8.3), (1.65, -8.3), (1.55, -10.0), (0.9, -10.0)], CART)
    for k in range(6):
        y = -10.6 - 0.9 * k; pa.poly([(3.38 - 0.03 * k, y), (3.78 - 0.03 * k, y), (3.76 - 0.03 * k, y - 0.55), (3.36 - 0.03 * k, y - 0.55)], (200, 220, 236), None)
    pa.poly([(3.7, -5.1), (4.3, -5.2), (4.3, -5.6), (3.7, -5.5)], BONE)
    # 성대(옆에서 보면 가로 띠): 닫히면 밝고 두껍게, 열리면 가늘게
    hgt = 0.2 - 0.1 * fold_open
    pa.poly([(1.95, -8.05 + hgt), (3.65, -8.05 + hgt), (3.65, -8.05 - hgt), (1.95, -8.05 - hgt)], (255, 255, 255) if fold_open < 0.5 else (254, 231, 97), None)
    return pa.out()

def folds_inset(open_k, t, blur, r=24):
    """확대경 속: 위에서 본 성대(흰 띠 두 장, V자 틈). blur면 실제 속도라 겹쳐 보임."""
    S = 2 * r + 4; im = Image.new('RGB', (S, S), (216, 80, 106)); d = ImageDraw.Draw(im); c = S / 2
    d.ellipse([c - 17, c - 22, c + 17, c + 22], fill=(246, 117, 122))
    for (k_, col) in ([(1.0, (200, 160, 176)), (open_k, (255, 255, 255))] if blur else [(open_k, (255, 255, 255))]):
        g = 1.0 + 5.0 * k_
        for sg in (-1, 1):
            d.polygon([(c + sg * 0.5, c - 17), (c + sg * (g + 1), c), (c + sg * 1.5, c + 16), (c + sg * 9, c + 16), (c + sg * 8, c - 12)], fill=col)
        d.polygon([(c, c - 16), (c + g, c), (c + 1, c + 16), (c - 1, c + 16), (c - g, c)], fill=(24, 20, 37))
    return np.asarray(im).astype(float)

def sound_arcs(img, x0, y0, t, beat, n=4, col=YL):
    """입에서 퍼지는 소리 고리(반 박마다 하나씩, 박에 맞음)."""
    q = (t / (beat / 2)) % 1.0
    for j in range(n):
        r = 6 + (j + q) * 13
        for a in np.radians(np.arange(-48, 49, 4)):
            x, y = x0 + r * math.cos(a), y0 + r * math.sin(a)
            if 0 <= x < 269 and 0 <= y < 479 and (j + q) < n - 0.3: dot(img, x, y, col if j % 2 == 0 else (254, 174, 52), 1 if j >= 2 else 2)

def draw_head_real(cx, bg, ending=False):
    t = cx.t; fb = (t / cx.beat) % 1.0
    jo = 1.3 * (0.55 + 0.45 * math.exp(-fb * 3.0))                       # 박마다 '아!' 하고 크게 벌림
    cam = cam_of(shot((1.2, 1.0, 0.0), 37.0, 300))
    tg = np.array(TONGUE['a']) + np.array([0, 0.25 * (1 - math.exp(-fb * 3.0))])
    flick = (cx.fi % 2)
    img = head_scene(cx, bg, cam, tg, jo, 0.0, flick, t)
    proj = lambda P: cam.proj(np.asarray(P, float))[0]
    lp = proj((9.9, 0.2 - jo * 0.45, 0)); sound_arcs(img, lp[0] + 3, lp[1], t, cx.beat)
    lx = proj((2.8, -8.05, 0))
    for k in range(3):                                                    # 성대 떨림 표시
        o = 2 + 2 * k + flick
        line2(img, lx[0] + 14 + 3 * k, lx[1] - o, lx[0] + 14 + 3 * k, lx[1] + o, YL)
    magnifier(img, folds_inset(0.9 if flick else 0.15, t, True), 40, 350, 22, src_xy=(int(lx[0]), int(lx[1])))
    ntext(img, '성대', 40, 375, WH, True, center=True)
    if cx.beat_since < 0.12: star(img, lp[0] + 6, lp[1], 3 + 50 * cx.beat_since)
    chip_box(img, '아—', lp[0] + 30, lp[1] - 34 - int(3 * math.exp(-fb * 4)), WH, INKC)
    if not ending:
        k = 1 - (1 - min(1.0, t / 1.5)) ** 3
        chip_box(img, f'1초에 {int(round(F0) * k)}번 떨림', 8, 214, OR, WH)
    else:
        chip_box(img, f'1초에 {HZ}번 떨림', 8, 214, OR, WH)
    return img

def spectrum(img, x0, y0, forms0, forms1, k, env_k, cyc):
    """살아 있는 계기: 소리 성분(배음) 막대. env_k=0이면 성대 소리 그대로, 1이면 울림통을 지난 소리."""
    W_, H_ = 92, 58
    rect(img, x0 - 1, y0 - 1, x0 + W_ + 1, y0 + H_ + 1, INKC); rect(img, x0, y0, x0 + W_, y0 + H_, (24, 20, 37))
    ntext(img, '소리 성분', x0 + 3, y0 + 1, (192, 203, 220), True, shadow=False)
    base = y0 + H_ - 13; nb = int(3000 / F0)
    def env(f, forms):
        h = 1.0
        for (Fi, Bw) in zip(forms, (90.0, 110.0, 170.0)): h *= Fi * Fi / math.sqrt((Fi * Fi - f * f) ** 2 + (f * Bw) ** 2)
        return 20 * math.log10(h)
    for j in range(1, nb + 1):
        f = j * F0; src = -12 * math.log2(j)
        e = (env(f, forms0) * (1 - k) + env(f, forms1) * k) * env_k
        db = src + e; h = int(np.clip((db + 62) / 80, 0.04, 1.0) * 30)
        if (cyc * 1.0) % 1.0 < 0.25 and j % 2 == 0: h += 1                 # 닫힐 때마다 살짝 튐
        x = x0 + 4 + (j - 1) * 3.5
        rect(img, x, base - h, x + 2, base, OR if e > 6 else (254, 231, 97) if e > 0 else (90, 105, 136))
    rect(img, x0 + 2, base, x0 + W_ - 2, base + 1, (139, 155, 180))
    for kk, lab in ((1000, '1k'), (2000, '2k'), (3000, '3k')):
        x = x0 + 4 + (kk / F0 - 1) * 3.5; rect(img, x, base, x + 1, base + 3, (139, 155, 180))
        ntext(img, lab, x - 4, base + 1, (139, 155, 180), False, shadow=False)

def draw_tract(cx, bg, mode):
    b = cx.u / cx.beat; cyc = cycles_of(mode, b); ph = cyc % 1.0; t = cx.t
    v0, v1, k = vowel_at(mode, b)
    tg, jo, pr = shape_of(v0, v1, k)
    if mode == 'tract': cam = cam_of(shot(lerp((2.0, -4.0, 0.0), (2.6, -2.6, 0.0), ease(b / 8)), 18.5, 300))
    else: cam = cam_of(shot(lerp((2.6, -2.6, 0.0), (3.6, -2.2, 0.0), ease(b / 8)), 18.5, 300))
    gl, gu = gaps(ph)
    img = head_scene(cx, bg, cam, tg, jo, pr, gu / GAP, t)
    proj = lambda P: cam.proj(np.asarray(P, float))[0]
    path = tract_path(tg, jo)
    if mode == 'tract' and b >= 2:                                           # 울림통 길이 자(점선)
        for s in np.linspace(0, 1, 46)[::2]:
            p = proj(tuple(path_at(path, s)) + (0,)); dot(img, p[0], p[1], YL, 1)
        pm = proj(tuple(path_at(path, 0.45)) + (0,))
    # 닫힐 때마다 생긴 공기 덩어리가 울림통을 지나 입 밖으로
    per = 1.0
    for j in range(int(cyc) - 3, int(cyc) + 1):
        a = (cyc - j) / 1.6
        if j < 0 or a <= 0: continue
        if a < 1.0:
            p = proj(tuple(path_at(path, a)) + (0,))
            dot(img, p[0] - 1, p[1] - 1, WH, 3); circle2(img, p[0], p[1], 3 + (cx.fi % 2), YL, 1)
        elif a < 2.2:
            lp = proj(tuple(path[-1]) + (0,)); r = 5 + (a - 1.0) * 26
            for ang in np.radians(np.arange(-50, 51, 5)):
                x, y = lp[0] + 6 + r * math.cos(ang), lp[1] + r * math.sin(ang)
                if 0 <= x < 268 and 0 <= y < 478: dot(img, x, y, YL if a < 1.6 else (254, 174, 52), 1)
    gp = proj((2.8, -8.05, 0))
    if ph * cx.beat / CPB[mode] < 0.09: star(img, gp[0], gp[1], 4)
    env_k = 1.0 if mode == 'vowel' else ease((b - 2.0) / 1.0)
    spectrum(img, 6, 322, FORM[v0], FORM[v1], k, env_k, cyc)
    lp = proj(tuple(path[-1]) + (0,))
    if mode == 'tract':
        if b < 2: callout(img, '성대: "부—"', gp[0], gp[1], 150, 366)
        else:
            callout(img, f'울림통 약 {TRACT_CM:.0f}cm', pm[0], pm[1], 150, 366)
            if b >= 4: chip_box(img, f'잘 울리는 높이 {RES_TXT}Hz', 262, 214, NAV, WH)
    else:
        seq = ['아', '이', '우', '아']; kk = min(3, int(b // 2)); age = (b - 2 * kk) * cx.beat
        pop = 3 if age < 0.1 else 0
        chip_box(img, f'"{seq[kk]}"', min(238, lp[0] + 6), lp[1] - 38 - pop, OR, WH)
        if age < 0.14: star(img, lp[0] + 2, lp[1], 3 + 50 * age)
        tp = proj(tuple(tg[2 if kk != 2 else 4]) + (0,))
        callout(img, ['혀 낮게', '혀 앞·위로', '입술 동그랗게', '혀 낮게'][kk], tp[0] if kk != 2 else lp[0] - 4, tp[1] if kk != 2 else lp[1], 150, 366)
    return img

# =====================================================================
def draw3(cx):
    sid = cx.seg['id']; b = cx.u / cx.beat
    bg = background(cx.t)
    if sid in ('real', 'end'): img = draw_head_real(cx, bg, ending=(sid == 'end'))
    elif sid == 'fold': img = draw_fold(cx, bg)
    elif sid == 'air': img = draw_air(cx, bg)
    elif sid == 'pitch': img = draw_pitch(cx, bg)
    else: img = draw_tract(cx, bg, sid)
    if sid in PAIN and b >= 1:
        chip_box(img, PAIN[sid], 135, 386, (60, 18, 24), (255, 200, 200), center=True)
    img[:150] = bg[:150]; img[404:] = bg[404:]
    img[150:151] = (58, 68, 102); img[403:404] = (58, 68, 102)
    hud(img, cx); banner(img, cx)
    if sid in ('real', 'end'): end_sign(img, 0.35)
    return img
