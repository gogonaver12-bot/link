"""굴착기 편(원리 #50, 건설 기계, 2세대 3D 도트, 속도 사다리). 단위 1 = 1m.
실제 숫자(Komatsu PC200-8M0 사양서 CEN00489-04): 엔진 정격 2,000rpm, 가변 용량 피스톤 펌프 최대 439L/분,
작업 회로 안전밸브 37.3MPa, 붐 실린더 2개(안지름 120mm·행정 1,334mm·로드 85mm), 암 실린더 135×1,490×95,
버킷 실린더(2.93m 암) 115×1,120×80, 붐 5.7m, 암 2.925m, 뒤 선회 반지름 2.75m, 궤도 길이 4.07m·간격 2.2m·슈 폭 0.6m,
운전실 위 높이 3.04m, 평형추 바닥 높이 1.085m, 버킷 굴착력 149kN(ISO 6015, 2.925m 암).
원리: 엔진이 사판식 피스톤 펌프를 돌림(위키백과 Axial piston pump) → 스풀 밸브가 길을 정함 → 실린더 피스톤 면적 × 압력 = 힘(파스칼).
반전: 펌프는 흐름을 만들 뿐, 압력은 짐이 버텨서 생김(Machinery Lubrication 'Hydraulic Pressure vs. Flow').
속도 사다리: 실제 속도 1마디 → 1/32(펌프) → 1/16(밸브) → 1/8(실린더) → 1/4(팔 지렛대) → 1/2(되돌아가는 기름) → 실제 속도.
노래 beats/n-excavator 80bpm 12마디(36초). 장면 7개(평균 5.1초, 장면 사이는 코어가 확대 글라이드)."""
import numpy as np, math, sys, os, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import MATS, ease, lerp, hash01, arrow2
from PIL import Image, ImageDraw, ImageFont
import dp_core as _dpc, chip as _chip

ENGINE3 = True
WATERMARK = True
TEXT_PLATE = True
LOOP_MODE = 'rewind'          # 첫 구간은 바위를 들어 올리는 이야기 → 끝 1박은 되감기로 첫 장면에 이어짐
NEXT_TEXT = '다음 원리: 근육은 어떻게 힘을 낼까?'
SCENE_Y = 120
CYCLE_BEATS = 8

_HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BPM = json.load(open(os.path.join(_HERE, 'dot-principle', 'beats', 'n-excavator', 'beat.json')))['bpm']
BEAT = 60.0 / BPM; BAR = 4 * BEAT

# ---------- 실제 숫자 ----------
RPM = 2000.0                       # 엔진 정격 = 펌프 회전수(엔진에 바로 붙음)
RPS = RPM / 60.0
N_PIST = 9                         # 피스톤 수(보통 홀수, 그림은 9개)
Q_LPM = 439.0                      # 펌프 최대 흐름 L/분
P_MPA = 37.3                       # 작업 회로 안전밸브 압력
KGF_CM2 = P_MPA * 1e6 / 9.80665 / 1e4          # 1cm²에 약 380kg
BORE_B, ROD_B, STROKE_B = 0.120, 0.085, 1.334  # 붐 실린더
BORE_A, ROD_A, STROKE_A = 0.135, 0.095, 1.490  # 암
BORE_K, ROD_K, STROKE_K = 0.115, 0.080, 1.120  # 버킷
A_B_CM2 = math.pi * (BORE_B * 100 / 2) ** 2    # 113cm²
F_B_T = P_MPA * 1e6 * math.pi * (BORE_B / 2) ** 2 / 9.80665 / 1000   # 실린더 하나 약 43톤
F_K_T = P_MPA * 1e6 * math.pi * (BORE_K / 2) ** 2 / 9.80665 / 1000   # 버킷 실린더 약 39톤
DIG_T = 149e3 / 9.80665 / 1000                 # 버킷 끝 약 15톤
V_BOOM = Q_LPM / 1000 / 60 / 2 / (math.pi * (BORE_B / 2) ** 2)      # 붐 실린더 최대 늘어나는 속도 약 0.32m/s
V_HOSE = Q_LPM / 2 / 1000 / 60 / (math.pi * 0.0125 ** 2)            # 안지름 25mm 호스 속 기름 약 7.5m/s
F = {'real': 1, 'pump': 32, 'valve': 16, 'cyl': 8, 'link': 4, 'ret': 2, 'end': 1}
STEP = {'real': 6, 'pump': 1, 'valve': 2, 'cyl': 3, 'link': 4, 'ret': 5, 'end': 6}
def rpm_txt(f):
    r = RPM / f
    return f'{r:,.1f}' if r < 100 else f'{r:,.0f}'
F_TXT = f'{F_B_T:.0f}'

def hook_caps():
    out = []; n = 12
    for k in range(n + 1):
        b = 2.0 * k / n; e = 1 - (1 - k / n) ** 3
        out.append((round(b, 4), '실린더 하나가', f'{F_B_T * e:.0f}톤을 민다', f'One cylinder pushes {F_TXT} tonnes'))
    out.append((2.0, '굴착기는 어떻게', '바위를 들까?', 'How does it lift a rock?'))
    return out

SEGMENTS = [
    dict(id='real', bars=1, label='실제 속도', caps=hook_caps()),
    dict(id='pump', bars=2, label=f"{F['pump']}배 느리게",
         caps=[(0, f"{F['pump']}배 느리게", '속을 열어 보자', f"{F['pump']}x slower: look inside"),
               (2, '엔진이 펌프를', f'1분에 {RPM:,.0f}바퀴', f'The engine spins the pump'),
               (4, '기운 판 때문에', '피스톤이 들락날락', 'A tilted plate moves the pistons'),
               (6, '1초에 기름', f'{Q_LPM / 60:.1f}L를 민다', f'{Q_LPM / 60:.1f} L of oil a second')]),
    dict(id='valve', bars=2, label=f"{F['valve']}배 느리게",
         caps=[(0, '기름 길은', '스풀이 정한다', 'A spool picks the path'),
               (2, '레버를 당기면', '스풀이 밀리고', 'Pull the lever, the spool slides'),
               (4, '더 당길수록', '길이 넓어진다', 'Pull more, open more'),
               (6, '기름은 실린더', '아래쪽으로', 'Oil goes under the piston')]),
    dict(id='cyl', bars=2, label=f"{F['cyl']}배 느리게",
         caps=[(0, '기름이 피스톤을', '아래에서 민다', 'Oil pushes the piston'),
               (2, f'1cm²마다 {KGF_CM2:.0f}kg', f'x {A_B_CM2:.0f}cm² = {F_TXT}톤', f'{KGF_CM2:.0f} kg per cm2 x {A_B_CM2:.0f} cm2'),
               (4, '반전! 펌프는', '압력을 안 만든다', 'Twist: pumps make flow, not pressure'),
               (6, '바위가 버텨야', '압력이 생긴다', 'The load makes the pressure')]),
    dict(id='link', bars=2, label=f"{F['link']}배 느리게",
         caps=[(0, '팔은 지렛대', '세 개가 이어짐', 'Three levers in a row'),
               (2, '버킷 실린더', f'{F_K_T:.0f}톤으로 밀면', f'Bucket cylinder: {F_K_T:.0f} t'),
               (4, '버킷 끝에선', f'약 {DIG_T:.0f}톤', f'Bucket tip: about {DIG_T:.0f} t'),
               (6, '힘을 내주고', '빠르기를 얻는다', 'Trade force for speed')]),
    dict(id='ret', bars=2, label=f"{F['ret']}배 느리게",
         caps=[(0, '내릴 땐 기름이', '탱크로 돌아가', 'Lowering: oil goes back'),
               (2, '탱크→펌프→실린더', '계속 돈다', 'Tank, pump, cylinder, repeat'),
               (4, '너무 무거우면?', f'{P_MPA}MPa에서', 'Too heavy? At 37.3 MPa...'),
               (6, '안전밸브가 열려', '기계를 지킨다', 'a relief valve opens')]),
    dict(id='end', bars=1, label='실제 속도', caps=[]),
]
BANNER = {'pump': ('1', '무엇이 밀어주나?', '엔진이 돌리는 피스톤 펌프'),
          'valve': ('2', '누가 길을 정하나?', '레버가 미는 스풀 밸브'),
          'cyl': ('3', '힘은 어디서?', '압력 x 피스톤 넓이'),
          'link': ('4', '팔은 어떻게 굽나?', '실린더 3개 + 지렛대'),
          'ret': ('5', '기름은 어디로?', '탱크로 돌아와 또 돈다')}
PAIN = {'pump': '엔진 rpm 올리면 = 팔이 빨라짐',
        'valve': '레버 살살 = 길이 조금만 열림',
        'cyl': f'손톱만 한 곳에 {KGF_CM2:.0f}kg',
        'link': '팔 끝으로 갈수록 = 약하고 빠름',
        'ret': '실린더 기름 새면 = 팔이 스르르'}
_b = lambda k: k / 8
SFX = {
    'real': [(0.0, 'clunk', 0.8), (_b(1), 'hiss', 0.5), (_b(2), 'clunk', 0.6), (_b(3), 'hiss', 0.5)],
    'pump': [(0.0, 'clunk', 0.8)] + [(_b(k), 'tick', 0.75 if k % 2 == 0 else 0.5) for k in range(8)],
    'valve': [(_b(k), 'click', 0.7 if k in (2, 4) else 0.4) for k in range(8)] + [(_b(2), 'clunk', 0.6), (_b(4), 'hiss', 0.7)],
    'cyl': [(_b(k), 'hiss', 0.5) for k in range(8)] + [(_b(k), 'clunk', 0.55) for k in (0, 2, 4, 6)] + [(_b(4), 'hit', 0.7)],
    'link': [(_b(k), 'clunk', 0.6 if k % 2 == 0 else 0.4) for k in range(8)] + [(_b(k), 'tick', 0.4) for k in range(1, 8, 2)],
    'ret': [(_b(k), 'whoosh', 0.5) for k in range(8)] + [(_b(4), 'buzz', 0.7), (_b(6), 'hiss', 0.8)],
    'end': [(0.0, 'clunk', 0.8), (_b(1), 'hiss', 0.5), (_b(2), 'clunk', 0.6), (_b(3), 'hiss', 0.5)],
}

# =====================================================================
# 펌프 윙 소리: 실제 피스톤 맥동 = 9 x 2,000/60 = 300Hz. 한 칸(2배) 느려질 때마다 6반음 낮게.
_orig_music = _dpc.Episode.music
def _music(self):
    out = _orig_music(self)
    if getattr(self.m, '__name__', '') != __name__: return out
    SR = _chip.SR; n = len(out); t = np.arange(n) / SR
    fq = np.zeros(n); amp = np.zeros(n); rum = np.zeros(n)
    for s in self.segs:
        i0, i1 = int(s['t0'] * SR), min(n, int(s['t1'] * SR))
        st = STEP[s['id']]; fq[i0:i1] = N_PIST * RPS * 2 ** (-(6 - st) * 0.5)
        amp[i0:i1] = 0.45 + 0.1 * st; rum[i0:i1] = 0.3 + 0.7 * (st / 6) ** 2
    k = int(0.12 * SR); ker = np.ones(k) / k
    fq = np.convolve(fq, ker, 'same'); amp = np.convolve(amp, ker, 'same'); rum = np.convolve(rum, ker, 'same')
    fq[:k] = fq[k]; fq[-k:] = fq[-k - 1]; amp[:k] = amp[k]; amp[-k:] = amp[-k - 1]; rum[:k] = rum[k]; rum[-k:] = rum[-k - 1]
    ph = 2 * np.pi * np.cumsum(fq * (1 + 0.003 * np.sin(2 * np.pi * 4.0 * t))) / SR
    wh = (np.sin(ph) + 0.45 * np.sin(2 * ph) + 0.2 * np.sin(3 * ph)) * amp
    eng = np.sin(2 * np.pi * np.cumsum(fq / N_PIST * 1.5) / SR)        # 엔진 낮은 웅웅(펌프 회전수 따라)
    rng = np.random.default_rng(50); nz = rng.standard_normal(n)
    nz = np.convolve(nz, np.ones(8) / 8, 'same') - np.convolve(nz, np.ones(80) / 80, 'same')
    wh = wh + eng * 0.5 * rum + nz * rum * 1.4
    rm = np.sqrt(np.mean(out ** 2)) + 1e-9; rw = np.sqrt(np.mean(wh ** 2)) + 1e-9
    out = out + wh * (rm / rw) * 0.5            # 음악보다 약 6dB 작게
    out = out / max(1e-6, np.abs(out).max()) * 0.85
    return out.astype(np.float32)
_dpc.Episode.music = _music

# =====================================================================
# 기계 시간 τ(실제 초): 장마다 1/F 빠르기로 흐름(박 강세로 휜 시간을 써서 박마다 '탁')
_K = [0.0]
for _s in SEGMENTS[:-1]: _K.append(_K[-1] + _s['bars'] * BAR / F[_s['id']])
K_REAL, K_PUMP, K_VALVE, K_CYL, K_LINK, P_CYC = _K[1], _K[2], _K[3], _K[4], _K[5], _K[6]
def u_warp(cx):
    s = cx.seg
    if s.get('label') == '실제 속도': return cx.u
    return min(cx.seg_len, max(0.0, cx.mt * CYCLE_BEATS * cx.beat - s['t0']))
def tau(cx):
    segs = cx.ep.segs; tot = 0.0
    for j, s in enumerate(segs):
        if j < cx.si: tot += (s['t1'] - s['t0']) / F[s['id']]
        else: tot += u_warp(cx) / F[s['id']]; break
    return tot

def sm(a, b, x):
    k = np.clip((np.asarray(x, float) - a) / max(1e-9, b - a), 0, 1); r = k * k * (3 - 2 * k)
    return float(r) if np.ndim(r) == 0 else r

# ---------- 동작 시간표(τ, 한 바퀴 P_CYC 뒤 처음과 같음) ----------
T_LEV2 = K_PUMP + 0.42 * (K_VALVE - K_PUMP)        # 밸브 장 약 3.4박: 레버를 끝까지 당김
def o_boom(tt):
    """붐 스풀 열림 -1~1(+ = 올림)."""
    up = 0.42 * sm(0.0, 0.3, tt) - 0.27 * sm(1.6, 2.7, tt) + 0.35 * sm(T_LEV2, T_LEV2 + 0.09, tt)
    up *= 1 - sm(K_CYL, K_CYL + 0.15, tt)
    dn = sm(K_LINK + 0.2, K_LINK + 0.55, tt) * (1 - sm(P_CYC - 0.75, P_CYC - 0.2, tt))
    return up, dn
_TG = np.linspace(0, P_CYC, 4001)
_up, _dn = o_boom(_TG)
_R = np.trapezoid(_up, _TG); _D = np.trapezoid(_dn, _TG)
DN_AMP = _R / _D                                    # 내린 만큼 = 올린 만큼(한 바퀴 뒤 제자리)
_O = _up - DN_AMP * _dn
_LB = np.concatenate([[0.0], np.cumsum((_O[1:] + _O[:-1]) / 2 * np.diff(_TG))]) * V_BOOM
def boom_open(tt): return float(np.interp(tt % P_CYC, _TG, _O))
def arm_phi(tt):
    tt = tt % P_CYC
    return 1.88 + 0.40 * sm(K_CYL + 0.15, K_LINK - 0.05, tt) * (1 - sm(K_LINK + 0.35, P_CYC - 0.3, tt))
def bucket_psi(tt):
    tt = tt % P_CYC
    return 1.80 + 0.50 * sm(K_CYL + 0.35, K_LINK, tt) * (1 - sm(K_LINK + 0.5, P_CYC - 0.25, tt))
def demand(tt):
    d = abs(boom_open(tt))
    h = 0.004
    d += abs(arm_phi(tt + h) - arm_phi(tt - h)) / (2 * h) * 0.9 + abs(bucket_psi(tt + h) - bucket_psi(tt - h)) / (2 * h) * 0.6
    return float(np.clip(d, 0.25, 1.0))

# =====================================================================
# 치수(m). x = 앞(버킷 쪽), y = 위, z = 오른쪽(카메라 쪽). 붐·암·버킷은 z=0 평면에서 움직임.
FOOT = np.array([0.62, 1.72])                       # 붐 발 핀
B_PIN = np.array([2.8, -0.38])                      # 붐 실린더 로드 핀(붐 좌표)
C0 = np.array([0.98, 0.98])                         # 붐 실린더 아래 핀(회전체 앞)
L_BOOM, L_ARM = 5.7, 2.925
A_BASE = np.array([2.35, 0.86])                     # 암 실린더 아래 핀(붐 좌표, 붐 등)
A_TAIL = np.array([-0.72, 0.42])                    # 암 실린더 로드 핀(암 좌표, 꼬리)
K_BASE = np.array([0.45, 0.40])                     # 버킷 실린더 아래 핀(암 좌표)
LNK_A = np.array([L_ARM - 0.475, 0.05])             # 사이드 링크 핀(암 좌표)
LNK_K = np.array([0.05, 0.30])                     # H 링크 핀(버킷 좌표)
L1, L2 = 0.45, 0.55
Z_BC = 0.40                                          # 붐 실린더 두 개 z=±0.40
def R2(a): return np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
def boomL(th): return float(np.linalg.norm(FOOT + R2(th) @ B_PIN - C0))
_TH = np.linspace(-0.8, 1.1, 800); _LT = np.array([boomL(x) for x in _TH])
TH0 = 0.33
L_B0 = boomL(TH0)
LMIN_B = L_B0 - 0.12                                # 붐 실린더 다 줄었을 때 핀 사이
def boom_theta(tt):
    L = L_B0 + float(np.interp(tt % P_CYC, _TG, _LB))
    return float(np.interp(L, _LT, _TH)), L
def circ_x(p0, r0, p1, r1, sgn=1):
    d = np.linalg.norm(p1 - p0); r0 = r0; a = (r0 * r0 - r1 * r1 + d * d) / (2 * d)
    h = math.sqrt(max(0.0, r0 * r0 - a * a)); m = p0 + a * (p1 - p0) / d
    perp = np.array([-(p1 - p0)[1], (p1 - p0)[0]]) / d
    return m + sgn * h * perp

def pose(tt):
    """기계 시간 tt의 모든 핀 위치(2D, z=0 평면)."""
    th, Lb = boom_theta(tt)
    Rb = R2(th); tip = FOOT + Rb @ np.array([L_BOOM, 0.0])
    phi = arm_phi(tt); aw = th - phi; Ra = R2(aw)
    bpin = tip + Ra @ np.array([L_ARM, 0.0])
    bw = aw + bucket_psi(tt); Rk = R2(bw)
    A = tip + Ra @ LNK_A; Kp = bpin + Rk @ LNK_K
    J = circ_x(A, L1, Kp, L2, 1)
    P = dict(th=th, aw=aw, bw=bw, tip=tip, bpin=bpin, Lb=Lb,
             bpin_b=FOOT + Rb @ B_PIN, abase=FOOT + Rb @ A_BASE, atail=tip + Ra @ A_TAIL,
             kbase=tip + Ra @ K_BASE, A=A, K=Kp, J=J)
    P['La'] = float(np.linalg.norm(P['atail'] - P['abase'])); P['Lk'] = float(np.linalg.norm(J - P['kbase']))
    return P
_P0 = pose(0.0)
_LA = [pose(x)['La'] for x in np.linspace(0, P_CYC, 60)]; _LK = [pose(x)['Lk'] for x in np.linspace(0, P_CYC, 60)]
LMIN_A = min(_LA) - 0.15; LMIN_K = min(_LK) - 0.12

M = dict(MATS)
M['body'] = ramp('3a2804', '6e4c08', 'b8860e', 'e8b020', 'ffd23c', 'fff4b0')
M['body2'] = ramp('2e1e04', '5a3c08', '946a0c', 'c8941a', 'eec036', 'fff0a0')
M['inner'] = ramp('0c0c14', '15151f', '1e1f2c', '2a2c3c', '3a3d52', '565a72')
M['track'] = ramp('08080c', '121218', '1c1c24', '282834', '3a3a48', '5a5a6c')
M['glass'] = ramp('0a1636', '163262', '22509a', '3474c8', '5aa0ea', 'c4e4ff')
M['hot'] = ramp('5a1000', 'a02a00', 'e05a08', 'ff9420', 'ffd060', 'fffbe0')
M['cold'] = ramp('0a1636', '122a62', '1a4496', '2a66c4', '4e92e6', 'b4dcff')
M['dim'] = ramp('3a1408', '5a220c', '7a3414', 'a04a1c', 'c06a30', 'e0a070')
M['rock'] = ramp('2e262a', '4a3e40', '6a5a5a', '8a7a76', 'a89890', 'd0c4b8')
M['dirt'] = ramp('1a1008', '2c1c10', '402a18', '553a22', '6e4c2e', '8a6440')
M['cut'] = ramp('3e2731', '5a3a3a', '733e39', '8b5a4a', 'b86f50', 'e4a672')
M['_shiny'] = {'steel', 'alu2', 'brass', 'copper', 'glass'}
CUTZ = ((0, 0, 1), 0.0)

def at2(p, z=0.0): return np.array([p[0], p[1], z])
def rod_between(a, b, r, mat, oid, n=14, clip=None, cap=None, z=0.0):
    """a→b(2D, z 평면) 원통."""
    a = np.asarray(a, float); b = np.asarray(b, float); d = b - a; L = float(np.linalg.norm(d))
    if L < 1e-6: return None
    ang = math.atan2(d[1], d[0])
    return cyl(r, L, n, mat, y0=0.0, oid=oid, clip=clip, cap=cap).xf(chain(T(a[0], a[1], z), Rz(ang - math.pi / 2)))
def pin(p, z0, z1, r, mat='steel', oid=99):
    return cyl(r, z1 - z0, 10, mat, y0=z0, oid=oid).xf(chain(T(p[0], p[1], 0), Rx(math.pi / 2)))

def hcyl(base, rodpin, Lmin, stroke, bore, rod, z, oid, cut=False, oil_dir=1, ext_rate=0.0):
    """유압 실린더: 통(아래 핀 쪽) + 피스톤 + 로드. cut이면 z 평면으로 반 잘라 속 기름을 보임.
    oil_dir +1 = 아래쪽(머리 쪽)이 높은 압력(늘어남), -1 = 로드 쪽이 높은 압력(줄어듦)."""
    base = np.asarray(base, float); rp = np.asarray(rodpin, float); d = rp - base; L = float(np.linalg.norm(d))
    u = d / L; ang = math.atan2(d[1], d[0]); X = chain(T(base[0], base[1], z), Rz(ang - math.pi / 2))
    Lb = stroke + 0.30; rin = bore / 2; rout = rin + 0.022
    lrod = Lmin - 0.14                                  # 로드 핀 → 피스톤 길이
    sp = float(np.clip(L - lrod, 0.10, Lb - 0.03))      # 피스톤 위치(아래 핀에서)
    clip = ((0, 0, 1), z) if cut else None
    ms = [cyl(rout, Lb, 16, 'steel' if not cut else 'body2', y0=0.0, oid=oid, clip=clip, cap='inner').xf(X),
          cyl(rout + 0.012, 0.10, 16, 'dark', y0=Lb - 0.10, oid=oid + 1, clip=clip, cap='dark').xf(X),
          cyl(rout * 0.9, 0.12, 12, 'dark', y0=-0.06, oid=oid + 1, clip=clip, cap='dark').xf(X)]
    if cut:
        hi, lo = ('hot', 'cold') if oil_dir > 0 else ('cold', 'hot')
        if oil_dir == 0: hi, lo = 'dim', 'dim'
        ms.append(cyl(rin * 0.97, max(0.01, sp - 0.04), 14, hi, y0=0.03, oid=oid + 2, clip=clip, cap=hi).xf(X))
        ms.append(cyl(rin * 0.97, max(0.01, Lb - 0.1 - (sp + 0.05)), 14, lo, y0=sp + 0.05, oid=oid + 3, clip=clip, cap=lo).xf(X))
        ms.append(cyl(rin * 0.97, 0.06, 14, 'alu2', y0=sp - 0.03, oid=oid + 4, clip=clip, cap='alu2').xf(X))
    ms.append(cyl(rod / 2, L - sp + 0.05, 12, 'steel', y0=sp, oid=oid + 5, clip=clip, cap='steel').xf(X))
    ms.append(cyl(rod / 2 + 0.03, 0.10, 12, 'dark', y0=L - 0.05, oid=oid + 6).xf(X))
    info = dict(base=base, u=u, sp=sp, Lb=Lb, L=L, rin=rin, z=z)
    return ms, info

# ---------- 아래 몸통·위 몸통(고정) ----------
def stadium(L, R, n=10):
    pts = []
    for a in np.linspace(-math.pi / 2, math.pi / 2, n): pts.append((L / 2 - R + R * math.cos(a), R + R * math.sin(a)))
    for a in np.linspace(math.pi / 2, 3 * math.pi / 2, n): pts.append((-L / 2 + R + R * math.cos(a), R + R * math.sin(a)))
    return pts
_ST = {}
def lower():
    if 'lo' in _ST: return _ST['lo']
    ms = []
    for zc in (1.1, -1.1):
        ms.append(extrude(stadium(4.07, 0.45), 0.6, 'track', oid=1).xf(T(0, 0.0, zc)))
        ms.append(extrude(stadium(3.3, 0.28), 0.62, 'dark', oid=2).xf(T(0, 0.17, zc)))
        for xx in (-1.58, 1.58):
            ms.append(cyl(0.3, 0.64, 14, 'steel', oid=3).xf(chain(T(xx, 0.45, zc), Rx(math.pi / 2))))
    ms.append(box(2.4, 0.5, 1.6, 'dark', oid=4).xf(T(0, 0.7, 0)))
    ms.append(cyl(0.95, 0.12, 24, 'steel', oid=5).xf(T(0, 1.02, 0)))
    ms.append(box(40.0, 0.3, 8.0, 'dirt', oid=6, outline=False).xf(T(2.0, -0.15, 0)))
    _ST['lo'] = ms
    return ms

PUMP_C = np.array([-1.35, 1.62, 0.80])      # 펌프 가운데(축 = z)
VALVE_C = np.array([0.52, 1.55, 0.78])      # 제어 밸브(스풀 축 = x)
TANK = (-0.45, 0.32, 0.7, 1.32)              # 탱크 x0, x1, z0, z1
HZ = 0.98                                   # 위 몸통 오른쪽 옆판을 이 z에서 잘라 속을 보임
def upper(open_side=True):
    key = ('up', open_side)
    if key in _ST: return _ST[key]
    clip = ((0, 0, 1), HZ) if open_side else None
    ms = []
    # 평형추(뒤 반원) + 기관실 + 앞 상자
    cw = [(-1.98 - 0.77 * math.sin(a), 1.67 - 0.56 * math.cos(a)) for a in np.linspace(math.pi, 0, 11)]
    ms.append(extrude(cw, 2.7, 'body2', oid=10, clip=clip, cap='inner'))
    ms.append(box(2.3, 1.05, 2.7, 'body', oid=11, clip=clip, cap='inner').xf(T(-0.85, 1.68, 0)))
    ms.append(box(1.25, 0.12, 2.7, 'dark', oid=12, clip=clip, cap='dark').xf(T(-1.0, 2.26, 0)))
    ms.append(box(1.4, 0.9, 0.95, 'body', oid=13, clip=clip, cap='inner').xf(T(0.15, 1.55, 0.88)))
    ms.append(box(2.5, 0.25, 2.7, 'dark', oid=14).xf(T(-0.3, 1.0, 0)))
    # 운전실(왼쪽 앞)
    ms.append(box(1.75, 1.85, 0.95, 'body', oid=15).xf(T(0.85, 2.12, -0.9)))
    ms.append(box(1.5, 1.0, 0.97, 'glass', oid=16).xf(T(0.92, 2.42, -0.9)))
    ms.append(box(0.06, 1.0, 0.85, 'glass', oid=16).xf(T(1.74, 2.42, -0.9)))
    # 엔진(가로 놓임) 덩어리 + 펌프 집
    ms.append(box(0.9, 0.75, 1.3, 'iron', oid=17).xf(T(-1.35, 1.65, -0.15)))
    ms.append(cyl(0.21, 0.12, 18, 'iron', oid=18).xf(chain(T(PUMP_C[0], PUMP_C[1], 0.53), Rx(math.pi / 2))))
    # 탱크(속 기름이 보이게 잘림)
    x0, x1, z0, z1 = TANK
    ms.append(box(x1 - x0, 0.8, z1 - z0, 'alu', oid=19, clip=((0, 0, 1), HZ + 0.02), cap='inner').xf(T((x0 + x1) / 2, 1.5, (z0 + z1) / 2)))
    ms.append(box(x1 - x0 - 0.04, 0.5, z1 - z0 - 0.04, 'cold', oid=20, clip=((0, 0, 1), HZ + 0.02), cap='cold').xf(T((x0 + x1) / 2, 1.36, (z0 + z1) / 2)))
    _ST[key] = ms
    return ms

# ---------- 붐·암·버킷(자세 따라) ----------
BOOM_POLY = [(-0.25, 0.0), (-0.12, -0.24), (1.2, -0.2), (2.8, -0.08), (4.6, -0.16), (5.75, -0.16), (5.85, 0.06), (5.6, 0.26),
             (4.2, 0.48), (2.7, 0.95), (2.2, 0.98), (0.6, 0.5), (-0.1, 0.28)]
ARM_POLY = [(-0.88, 0.36), (-0.62, 0.56), (0.5, 0.48), (1.6, 0.28), (2.75, 0.12), (3.0, 0.06), (3.0, -0.08), (2.6, -0.17),
            (1.0, -0.26), (0.2, -0.24), (-0.25, -0.12), (-0.78, 0.2)]
BUCKET_POLY = [(-0.06, 0.2), (0.12, -0.22), (0.45, -0.5), (0.9, -0.56), (1.25, -0.4), (1.45, -0.08), (1.5, 0.05), (1.36, 0.06),
               (1.12, -0.26), (0.85, -0.38), (0.5, -0.33), (0.25, -0.12), (0.12, 0.22)]
ROCK_POLY = [(-0.42, -0.1), (-0.25, -0.38), (0.15, -0.42), (0.42, -0.2), (0.46, 0.15), (0.2, 0.4), (-0.18, 0.38), (-0.44, 0.15)]
def arm_set(P, cut_cyl=None, oil=None):
    """붐·암·버킷·실린더 3종. cut_cyl: 자를 실린더 이름 집합. oil: 이름 → 방향."""
    cut_cyl = cut_cyl or set(); oil = oil or {}
    ms = []; info = {}
    th, aw, bw = P['th'], P['aw'], P['bw']
    ms.append(extrude(BOOM_POLY, 0.5, 'body', oid=30).xf(chain(T(FOOT[0], FOOT[1], 0), Rz(th))))
    ms.append(extrude([(2.6, -0.1), (3.0, -0.1), (2.95, -0.5), (2.65, -0.5)], 0.56, 'body2', oid=31).xf(chain(T(FOOT[0], FOOT[1], 0), Rz(th))))
    ms.append(extrude([(2.15, 0.9), (2.55, 0.9), (2.5, 1.02), (2.2, 1.02)], 0.3, 'body2', oid=31).xf(chain(T(FOOT[0], FOOT[1], 0), Rz(th))))
    ms.append(extrude(ARM_POLY, 0.38, 'body', oid=32).xf(chain(T(P['tip'][0], P['tip'][1], 0), Rz(aw))))
    ms.append(extrude(BUCKET_POLY, 1.05, 'body2', oid=33).xf(chain(T(P['bpin'][0], P['bpin'][1], 0), Rz(bw))))
    for zz in (-0.2, 0.2):
        ms.append(extrude([(-0.1, 0.12), (0.12, -0.12), (0.2, 0.36), (0.0, 0.4)], 0.06, 'body2', oid=34)
                  .xf(chain(T(P['bpin'][0], P['bpin'][1], zz), Rz(bw))))
    for k in range(5):
        zz = -0.42 + k * 0.21
        ms.append(box(0.16, 0.06, 0.1, 'dark', oid=35).xf(chain(T(P['bpin'][0], P['bpin'][1], zz), Rz(bw), T(1.55, 0.03, 0))))
    # 바위(버킷 안)
    rk = R2(bw) @ np.array([0.78, 0.12]) + P['bpin']
    ms.append(extrude(ROCK_POLY, 0.75, 'rock', oid=36).xf(chain(T(rk[0], rk[1], 0.05), Rz(bw * 0.6 + 0.3))))
    # 링크
    for zz in (-0.26, 0.26):
        r1 = rod_between(P['A'], P['J'], 0.045, 'body2', 37, 8, z=zz); r2 = rod_between(P['J'], P['K'], 0.05, 'body2', 38, 8, z=zz)
        ms += [r1, r2]
    # 실린더: 붐 두 개(z=±0.40), 암, 버킷
    for zz in (Z_BC, -Z_BC):
        c, inf = hcyl(C0, P['bpin_b'], LMIN_B, STROKE_B, BORE_B, ROD_B, zz, 40 if zz > 0 else 50, cut=('boom' in cut_cyl and zz > 0), oil_dir=oil.get('boom', 1))
        ms += c
        if zz > 0: info['boom'] = inf
    c, inf = hcyl(P['abase'], P['atail'], LMIN_A, STROKE_A, BORE_A, ROD_A, 0.0, 60, cut='arm' in cut_cyl, oil_dir=oil.get('arm', 1)); ms += c; info['arm'] = inf
    c, inf = hcyl(P['kbase'], P['J'], LMIN_K, STROKE_K, BORE_K, ROD_K, 0.0, 70, cut='bucket' in cut_cyl, oil_dir=oil.get('bucket', 1)); ms += c; info['bucket'] = inf
    for (p, z0, z1) in ((FOOT, -0.3, 0.3), (P['tip'], -0.25, 0.25), (P['bpin'], -0.55, 0.55), (C0, -0.5, 0.5), (P['bpin_b'], -0.5, 0.5)):
        ms.append(pin(p, z0, z1, 0.055))
    return ms, info

# ---------- 펌프(사판식 피스톤 펌프, 축 = z) ----------
R_BLK, R_PIT, R_PIS = 0.085, 0.055, 0.012
Z_VP, Z_SW = PUMP_C[2] - 0.09, PUMP_C[2] + 0.12     # 밸브판 z, 사판 z
PUMP_CUT = ((-1, 0, 0), -PUMP_C[0])                  # x < 펌프 가운데를 잘라냄(뒤에서 보면 속이 보임)
def pump_parts(th, alpha, cut=True):
    """th = 실린더 블록 회전각, alpha = 사판 기울기(라디안). 피스톤 깊이 = R_PIT·tan(alpha)·sin."""
    clip = PUMP_CUT if cut else None
    cx, cy, cz = PUMP_C
    ms = []
    ms.append(cyl(0.135, 0.34, 22, 'alu', y0=-0.15, oid=80, clip=clip, cap='inner').xf(chain(T(cx, cy, cz), Rx(math.pi / 2))))
    ms.append(cyl(0.1, 0.03, 18, 'brass', y0=-0.105, oid=81, clip=clip, cap='brass').xf(chain(T(cx, cy, cz), Rx(math.pi / 2))))
    # 사판(기운 판)
    sw = chain(T(cx, cy, Z_SW), Rx(alpha), Rx(math.pi / 2))
    ms.append(cyl(0.105, 0.02, 20, 'steel', oid=82, clip=clip, cap='steel').xf(sw))
    # 축
    ms.append(cyl(0.022, 0.62, 10, 'steel', y0=-0.36, oid=83, clip=clip, cap='steel').xf(chain(T(cx, cy, cz), Rx(math.pi / 2), Ry(th))))
    # 실린더 블록(돎)
    blk = chain(T(cx, cy, cz), Rz(0), Rx(math.pi / 2))
    ms.append(cyl(R_BLK, 0.15, 24, 'copper', y0=-0.08, oid=84, clip=clip, cap='cut').xf(blk))
    info = []
    for k in range(N_PIST):
        a = th + 2 * math.pi * k / N_PIST
        px, py = cx + R_PIT * math.cos(a), cy + R_PIT * math.sin(a)
        # 사판 면에서 피스톤 끝 z(사판이 x축으로 기움 → y에 따라 z가 달라짐)
        zf = Z_SW - 0.012 + (py - cy) * math.tan(alpha)
        zb = zf - 0.13
        ms.append(cyl(R_PIS, zf - zb, 10, 'alu2', y0=0.0, oid=85, clip=clip, cap='alu2').xf(chain(T(px, py, zb), Rx(math.pi / 2))))
        ms.append(cyl(R_PIS * 1.6, 0.012, 10, 'brass', y0=0.0, oid=86, clip=clip, cap='brass').xf(chain(T(px, py, zf - 0.004), Rx(math.pi / 2))))
        # 피스톤 앞 기름 방(밸브판까지): 나가는 쪽(뜨거움) / 들어오는 쪽(파랑)
        vz = math.cos(a)                                 # dz/dθ 부호 ∝ -cos → 피스톤이 밸브판 쪽으로 가면 내보냄
        chamber = zb - (Z_VP + 0.01)
        if chamber > 0.004:
            mat = 'hot' if vz < 0 else 'cold'
            ms.append(cyl(R_PIS * 0.95, chamber, 10, mat, y0=0.0, oid=87, clip=clip, cap=mat).xf(chain(T(px, py, Z_VP + 0.01), Rx(math.pi / 2))))
        info.append((px, py, zb, zf, vz))
    return ms, info

# ---------- 제어 밸브(스풀, 축 = x) ----------
VB = (0.36, 0.17, 0.15)
VALVE_CUT = ((0, 0, 1), VALVE_C[2])
PORTS = {'T1': -0.12, 'A': -0.065, 'P': 0.0, 'B': 0.065, 'T2': 0.12}   # 통로 x(밸브 좌표)
PW = 0.024                                                            # 통로 폭
LANDS = [(-0.134, -0.106), (-0.015, 0.015), (0.106, 0.134)]           # 스풀 땅(막는 부분): 통로보다 2mm씩 겹침
XS_MAX = 0.014
def spool_x(o): return XS_MAX * float(np.clip(o / 0.5, -1, 1))
def valve_state(xs):
    """스풀 위치 → 통로 색(hot/cold/dim)과 열림 0~1. xs>0: P→A(왼쪽 홈), B→T2. xs<0: P→B, A→T1. 가운데면 A·B가 갇혀 짐을 붙잡음."""
    op = float(np.clip((abs(xs) - 0.002) / 0.010, 0, 1))
    if op > 0 and xs > 0: return {'A': 'hot', 'P': 'hot', 'B': 'cold', 'T2': 'cold', 'T1': 'cold', 'gL': 'hot', 'gR': 'cold'}, op
    if op > 0 and xs < 0: return {'B': 'hot', 'P': 'hot', 'A': 'cold', 'T1': 'cold', 'T2': 'cold', 'gL': 'cold', 'gR': 'hot'}, op
    return {'A': 'dim', 'B': 'dim', 'P': 'dim', 'T1': 'cold', 'T2': 'cold', 'gL': 'dim', 'gR': 'dim'}, 0.0
def valve_parts(xs):
    """제어 밸브 단면: 몸통(잘림) + 기름 통로 + 스풀 홈 기름 + 스풀."""
    cx, cy, cz = VALVE_C; ms = []; stt, op = valve_state(xs)
    ms.append(box(*VB, 'alu', oid=90, clip=VALVE_CUT, cap='inner').xf(T(cx, cy, cz)))
    zb = cz - 0.028
    ms.append(box(0.30, 0.04, 0.008, 'black', oid=94).xf(T(cx, cy, zb - 0.008)))
    hy = VB[1] / 2
    for name, px in PORTS.items():
        up = name in ('A', 'B'); m_ = stt[name]
        h = hy - 0.018; yc = cy + (0.018 + h / 2) * (1 if up else -1)
        ms.append(box(PW, h + 0.004, 0.012, m_, oid=95, emit=True).xf(T(cx + px, yc, zb)))
    for (g, x0, x1) in (('gL', LANDS[0][1], LANDS[1][0]), ('gR', LANDS[1][1], LANDS[2][0])):
        ms.append(box(x1 - x0, 0.03, 0.012, stt[g], oid=96, emit=True).xf(T(cx + xs + (x0 + x1) / 2, cy, zb)))
    for (x0, x1) in ((-0.15, LANDS[0][0]), (LANDS[2][1], 0.15)):
        ms.append(box(x1 - x0, 0.03, 0.012, 'cold', oid=97, emit=True).xf(T(cx + xs * 0 + (x0 + x1) / 2, cy, zb)))
    return ms, stt, op
def spool_mesh(xs):
    cx, cy, cz = VALVE_C; ms = []
    ms.append(cyl(0.009, 0.34, 12, 'steel', y0=-0.15, oid=91, clip=VALVE_CUT, cap='steel').xf(chain(T(cx + xs, cy, cz), Rz(-math.pi / 2))))
    for (a, b) in LANDS:
        ms.append(cyl(0.0165, b - a, 14, 'alu2', y0=a, oid=92, clip=VALVE_CUT, cap='alu2').xf(chain(T(cx + xs, cy, cz), Rz(-math.pi / 2))))
    ms.append(cyl(0.012, 0.05, 10, 'dark', y0=0.18, oid=93).xf(chain(T(cx + xs, cy, cz), Rz(-math.pi / 2))))
    return ms

# =====================================================================
# 카메라
ELEV = 14.4775
def shot(target, half, ycen=292, yaw=-45):
    y, e = math.radians(yaw), math.radians(ELEV)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    tg = np.asarray(target, float); fov = 2 * math.degrees(math.atan(half / 40.0))
    eye = tg + d * 40.0
    f = -d; r = np.cross(f, (0.0, 1.0, 0.0)); r /= np.linalg.norm(r); up = np.cross(r, f)
    ppu = round(240 / half * 2) / 2; w = (240 - ycen) / ppu
    return (eye - up * w, tg - up * w, fov)
def cam_of(sh): return Cam(sh[0], sh[1], fov=sh[2])
def mix(a, b, k):
    e = ease(float(np.clip(k, 0, 1))); return (lerp(a[0], b[0], e), lerp(a[1], b[1], e), float(lerp(a[2], b[2], e)))
FULL = ((2.25, 2.7, 0.0), 10.5, 302, 0)
def tau_cam(cx):
    """카메라용 기계 시간(박 강세로 휘지 않은 시간 → 부드럽게 따라감)."""
    segs = cx.ep.segs; tot = 0.0
    for j, s in enumerate(segs):
        if j < cx.si: tot += (s['t1'] - s['t0']) / F[s['id']]
        else: tot += cx.u / F[s['id']]; break
    return tot
def cam_for(cx, P):
    sid = cx.seg['id']; b = cx.u / cx.beat
    if sid in ('real', 'end'): return cam_of(shot(*FULL))
    Pc = pose(tau_cam(cx))
    if sid == 'pump':
        a = shot(PUMP_C + (0.0, 0.01, 0.0), 0.46, 300, -90); c = shot(PUMP_C + (0.0, 0.0, 0.03), 0.38, 300, -90)
        return cam_of(mix(a, c, b / 8))
    if sid == 'valve':
        a = shot(VALVE_C + (0.03, 0.01, 0.0), 0.44, 300, 0); c = shot(VALVE_C + (0.0, 0.0, 0.0), 0.37, 300, 0)
        return cam_of(mix(a, c, b / 8))
    if sid == 'cyl':
        u = Pc['bpin_b'] - C0; L = np.linalg.norm(u); u = u / L
        sp = float(np.clip(Pc['Lb'] - (LMIN_B - 0.14), 0.1, STROKE_B + 0.27))
        pc = C0 + u * sp
        a = shot((pc[0] - 0.05, pc[1] - 0.05, Z_BC), 1.0, 300, 0); c = shot((pc[0] + 0.1, pc[1] + 0.05, Z_BC), 1.3, 300, 0)
        return cam_of(mix(a, c, b / 8))
    if sid == 'link':
        tip = Pc['bpin'] + R2(Pc['bw']) @ np.array([0.7, -0.2])
        m = (Pc['J'] * 0.6 + tip * 0.4)
        a = shot((m[0] - 0.1, m[1] + 0.35, 0.0), 2.9, 300, 0); c = shot((m[0], m[1] + 0.15, 0.0), 2.5, 300, 0)
        return cam_of(mix(a, c, b / 8))
    if sid == 'ret':
        a = shot((0.2, 2.0, 0.0), 3.4, 300, 0)
        if b < 3: return cam_of(mix(shot((-0.1, 1.9, 0.0), 3.0, 300, 0), a, b / 3))
        return cam_of(mix(a, shot(*FULL), (b - 3) / 4.5))
    return cam_of(shot(*FULL))

# =====================================================================
# 2D 도구(원본 270x480)
_TXT = {}
def tmask(s, bold=True):
    key = (s, bold)
    if key not in _TXT:
        f = ImageFont.truetype(os.path.join(_HERE, 'fonts', 'Galmuri11-Bold.ttf' if bold else 'Galmuri11.ttf'), 11)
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
INKC = (8, 8, 16); WH = (255, 255, 255); YL = (254, 231, 97); OR = (247, 118, 34); RD = (228, 59, 68); NAV = (38, 43, 68)
HOTC = np.array([255, 148, 32.0]); HOTC2 = np.array([255, 224, 120.0]); COLDC = np.array([90, 160, 240.0]); COLDC2 = np.array([180, 220, 255.0])

def chip_box(img, s, x, y, bg, fg, center=False, bold=None, pad=3):
    if bold is None: bold = not any(ch.isdigit() for ch in s)
    w = tw(s, bold) + 2 * pad
    if center: x = x - w // 2
    x = int(max(4, min(266 - w, x)))
    rect(img, x - 1, y - 1, x + w + 1, y + 14, INKC); rect(img, x, y, x + w, y + 13, bg)
    ntext(img, s, x + pad, y + 1, fg, bold, shadow=False)
    return x, w
def star(img, x, y, r, col=YL):
    for a in np.linspace(0, 2 * math.pi, 8, endpoint=False):
        line2(img, x + 2 * math.cos(a), y + 2 * math.sin(a), x + r * math.cos(a), y + r * math.sin(a), col)
def callout(img, s, ax, ay, bx, by):
    w = tw(s) + 6; bx = int(max(4, min(266 - w, bx)))
    cxb = bx + w / 2; cyb = by + 7
    ex = bx if ax < bx else (bx + w if ax > bx + w else cxb); ey = by + 13 if ay > by + 13 else (by if ay < by else cyb)
    line2(img, ex, ey, ax, ay, INKC); line2(img, ex + 1, ey, ax + 1, ay, WH)
    rect(img, ax - 1, ay - 1, ax + 2, ay + 2, YL)
    rect(img, bx - 1, by - 1, bx + w + 1, by + 15, INKC); rect(img, bx, by, bx + w, by + 14, WH)
    ntext(img, s, bx + 3, by + 1, INKC, True, shadow=False)

def hud(img, cx):
    """위쪽 고정 계기판(원본 y 155~172): 속도 눈금 6칸, 가운데 속도 칩, 오른쪽 펌프 rpm."""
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
        if sid == 'pump': s = f"{F['pump']}배 느리게!"
        elif sid == 'end': s = '실제 속도!'
        else: s = f"{F[prev] // f}배 빨리!"
        pop = 2 if age < 0.12 else 1 if age < 0.3 else 0
        x, w = chip_box(img, s, 126, y - pop, YL, INKC, center=True)
        if age < 0.12: rect(img, x - 3, y - pop - 3, x + w + 3, y - pop - 2, WH)
    else:
        s = '실제 속도' if f == 1 else f'1/{f}'
        chip_box(img, s, 126, y, (58, 68, 102) if f > 1 else RD, WH, center=True)
    x1 = 264; rect(img, 176, y - 1, x1, y + 14, INKC); rect(img, 177, y, x1 - 1, y + 13, (18, 40, 36))
    if sid == 'real' and cx.t < 1.5:
        k = 1 - (1 - cx.t / 1.5) ** 3; val = f'{int(RPM * k):,}'; old = None
    else:
        val = rpm_txt(f); old = rpm_txt(F[prev]) if (prev and age < 0.3) else None
    ntext(img, 'rpm', x1 - 3, y + 1, (99, 199, 77), False, shadow=False, right=True)
    if old is None or old == val:
        ntext(img, val, x1 - 24, y + 1, (190, 255, 160), False, shadow=False, right=True)
    else:
        k = ease(age / 0.3); off = int(round(14 * k))
        sub = np.zeros_like(img[y:y + 13]); sub[:] = (18, 40, 36)
        ntext(sub, old, x1 - 24, 1 - off, (190, 255, 160), False, shadow=False, right=True)
        ntext(sub, val, x1 - 24, 15 - off, (190, 255, 160), False, shadow=False, right=True)
        img[y:y + 13, 177:x1 - 22] = sub[:, 177:x1 - 22]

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
    aw = tw(a) + 8
    rect(img, 135 - aw // 2 - 1, y + 19, 135 + aw // 2 + 1, y + 33, INKC); rect(img, 135 - aw // 2, y + 20, 135 + aw // 2, y + 32, (60, 18, 24))
    ntext(img, a, 135, y + 20, (255, 96, 96), not any(ch.isdigit() for ch in a), center=True, shadow=False)

def end_sign(img, a):
    s = '구독 + 댓글'; w = tw(s) + 12; x = 135 - w // 2; y = 404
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

def flow_dots(img, pts, speed_px, phase, col, col2, n=None, size=1, gap=7.0):
    """2D 경로 위로 흐르는 기름 알갱이(줄무늬처럼 꼬리)."""
    P = np.asarray(pts, float)
    if len(P) < 2: return
    seg = np.hypot(*(P[1:] - P[:-1]).T); Lt = seg.sum()
    if Lt < 1: return
    k = int(Lt / gap) + 1
    off = (phase * speed_px) % gap
    cum = np.concatenate([[0], np.cumsum(seg)])
    tail = int(min(6, max(0, speed_px / 60)))
    for j in range(k):
        for q in range(tail + 1):
            d = j * gap + off - q * 1.0
            if d < 0 or d > Lt: continue
            i = min(len(seg) - 1, np.searchsorted(cum, d, 'right') - 1); w = (d - cum[i]) / max(seg[i], 1e-6)
            x, y = P[i] + (P[i + 1] - P[i]) * w
            c_ = col2 if q == 0 else col * (1 - 0.12 * q)
            rect(img, x - (size // 2), y - (size // 2), x - (size // 2) + size, y - (size // 2) + size, c_)

def hose(img, pts, col, w=1):
    for k in range(len(pts) - 1):
        line2(img, *pts[k], *pts[k + 1], INKC)
        line2(img, pts[k][0], pts[k][1] - 1, pts[k + 1][0], pts[k + 1][1] - 1, col)

# =====================================================================
def draw3(cx):
    sid = cx.seg['id']; b = cx.u / cx.beat; f = F[sid]
    tt = tau(cx); P = pose(tt); ob = boom_open(tt); dm = demand(tt)
    cam = cam_for(cx, P)
    th = 2 * math.pi * RPS * tt                        # 펌프 회전각
    alpha = math.radians(4 + 14 * dm)                  # 사판 기울기
    bs = cx.beat_since; kb = int(cx.u / cx.beat + 1e-6)
    bg = background(cx.t)
    proj = lambda p3: cam.proj(np.asarray(p3, float))[0]
    oil_boom = 1 if ob > 0.03 else (-1 if ob < -0.03 else 0)
    ms = []
    if sid in ('real', 'end', 'ret', 'link', 'cyl'):
        ms += lower() + upper(True)
        cut = {'boom'} if sid in ('cyl', 'real', 'end', 'ret') else {'arm', 'bucket'}
        dphi = arm_phi(tt + 0.01) - arm_phi(tt - 0.01); dpsi = bucket_psi(tt + 0.01) - bucket_psi(tt - 0.01)
        oil = {'boom': oil_boom, 'arm': 1 if dphi > 1e-4 else (-1 if dphi < -1e-4 else 0), 'bucket': 1 if dpsi > 1e-4 else (-1 if dpsi < -1e-4 else 0)}
        am, info = arm_set(P, cut, oil); ms += am
        if sid in ('real', 'end', 'ret'):
            pm, _ = pump_parts(th, alpha, cut=False); ms += pm
            ms.append(box(*VB, 'alu', oid=90).xf(T(*VALVE_C)))
        fr = render(ms, cam, M, bg=bg)
    elif sid == 'pump':
        ms.append(box(0.9, 0.75, 1.3, 'iron', oid=17, clip=PUMP_CUT, cap='iron').xf(T(-1.35, 1.65, -0.15)))
        ms.append(cyl(0.21, 0.12, 18, 'iron', oid=18, clip=PUMP_CUT, cap='iron').xf(chain(T(PUMP_C[0], PUMP_C[1], 0.53), Rx(math.pi / 2))))
        pm, pinfo = pump_parts(th, alpha, cut=True); ms += pm
        fr = render(ms, cam, M, bg=bg)
    else:   # valve
        xs = spool_x(ob); vm, vstt, vop = valve_parts(xs)
        ms += upper(True) + vm + spool_mesh(xs)
        fr = render(ms, cam, M, bg=bg)
    img = fr.col; big = 240 / cam.ortho

    # ----- 기름 호스(펌프 → 밸브 → 붐 실린더, 되돌아오는 길 → 탱크): 전체 장면에서 -----
    v_px = V_HOSE / f * big                              # 화면에서 기름이 흐르는 빠르기(칸/초)
    if sid in ('real', 'end', 'ret'):
        pc = proj((PUMP_C[0], PUMP_C[1] + 0.14, PUMP_C[2])); vc = proj(VALVE_C + (0, 0.09, 0))
        inf = info['boom']; head = inf['base'] + inf['u'] * 0.15; rodend = inf['base'] + inf['u'] * (inf['Lb'] - 0.12)
        ph3 = proj((head[0], head[1], Z_BC + 0.1)); pr3 = proj((rodend[0], rodend[1], Z_BC + 0.1))
        tk = proj(((TANK[0] + TANK[1]) / 2, 1.95, HZ))
        pa = [pc, (pc[0], pc[1] - 6), (vc[0], vc[1] - 6), vc]
        pb = [vc, (vc[0] + 4, vc[1] + 10), ph3]
        pt = [pr3, (pr3[0] - 3, pr3[1] - 8), (vc[0] + 6, vc[1] - 2), tk]
        for pth, c_ in ((pa, (228, 120, 40)), (pb, (228, 120, 40) if ob >= 0 else (80, 140, 220)), (pt, (80, 140, 220) if ob >= 0 else (228, 120, 40))):
            hose(img, pth, c_)
        ph = cx.t if sid != 'ret' else tt * 2
        sp = min(220.0, v_px * 0.04) * (0.3 + 0.7 * dm)
        flow_dots(img, pa, sp, ph, HOTC, HOTC2)
        if ob >= 0: flow_dots(img, pb, sp * max(0.2, ob), ph, HOTC, HOTC2); flow_dots(img, pt, sp * max(0.2, ob), ph, COLDC, COLDC2)
        else:
            flow_dots(img, pb[::-1], sp * 0.8, ph, COLDC, COLDC2); flow_dots(img, pt[::-1], sp * 0.8, ph, HOTC, HOTC2)
    # ----- 실린더 속 기름 알갱이(잘린 붐 실린더) -----
    if sid in ('cyl', 'real', 'end', 'ret'):
        inf = info['boom']; base = inf['base']; u = inf['u']; nrm = np.array([-u[1], u[0]])
        hi_c, lo_c = (HOTC2, COLDC2) if oil_boom >= 0 else (COLDC2, HOTC2)
        n = 26 if sid == 'cyl' else 12
        vrel = V_BOOM * ob / f
        for j in range(n):
            r = (hash01(j, 7) - 0.5) * 1.7 * inf['rin']; side = hash01(j, 8)
            if side < 0.55:
                s = 0.05 + (hash01(j, 9) * (inf['sp'] - 0.08) + (cx.t * (0.3 + 0.6 * abs(ob)) / max(1, f / 8)) * 0.0) % max(0.02, inf['sp'] - 0.08)
                s = 0.05 + ((hash01(j, 9) + cx.t * 0.25 * np.sign(ob)) % 1.0) * max(0.02, inf['sp'] - 0.1); c_ = hi_c
            else:
                rng = inf['Lb'] - 0.1 - inf['sp'] - 0.08
                s = inf['sp'] + 0.08 + ((hash01(j, 9) + cx.t * 0.25 * np.sign(ob)) % 1.0) * max(0.02, rng); c_ = lo_c
            p2 = base + u * s + nrm * r
            q = proj((p2[0], p2[1], inf['z'] - 0.01))
            rect(img, q[0], q[1], q[0] + (2 if big > 60 else 1), q[1] + (2 if big > 60 else 1), c_)

    # ----- 박마다 '탁': 지금 일하는 곳에 노란 별 -----
    if bs < 0.12:
        r = 3 + 50 * bs
        if sid == 'pump':
            a = th; p = proj((PUMP_C[0], PUMP_C[1] + R_PIT * math.sin(kb * 2 * math.pi / N_PIST), Z_SW - 0.01)); star(img, p[0], p[1], r)
        elif sid == 'valve':
            p = proj((VALVE_C[0] + 0.012 * float(np.clip(ob, -1, 1)) + 0.2, VALVE_C[1], VALVE_C[2])); star(img, p[0], p[1], r)
        elif sid == 'cyl':
            inf = info['boom']; pp = inf['base'] + inf['u'] * inf['sp']; p = proj((pp[0], pp[1], Z_BC)); star(img, p[0], p[1], r)
        elif sid == 'link':
            pts = [P['J'], P['atail'], P['bpin']]; pp = pts[kb % 3]; p = proj((pp[0], pp[1], 0.25)); star(img, p[0], p[1], r)
        elif sid == 'ret':
            p = proj(((TANK[0] + TANK[1]) / 2, 1.62, HZ)); star(img, p[0], p[1], r, (180, 220, 255))
        else:
            tip = P['bpin'] + R2(P['bw']) @ np.array([1.5, 0.05]); p = proj((tip[0], tip[1], 0.5)); star(img, p[0], p[1], r + 1)

    # ----- 장별 2D 설명 -----
    if sid == 'pump':
        # 회전 화살표 + 내보내는 쪽/들어오는 쪽 표시
        c0 = proj((PUMP_C[0], PUMP_C[1], PUMP_C[2] - 0.17)); R0 = 0.07 * big
        pts = [(c0[0] + R0 * 0.35 * math.cos(-th + q), c0[1] + R0 * math.sin(-th + q)) for q in np.linspace(0, 1.8, 14)]
        for k in range(len(pts) - 1): line2(img, *pts[k], *pts[k + 1], YL)
        arrow2(img, *pts[-2], *pts[-1], YL, 4)
        p = proj((PUMP_C[0], PUMP_C[1] + 0.1, Z_SW)); callout(img, '기운 판(사판)', p[0], p[1], 170, 222)
        if b >= 4:
            p2 = proj((PUMP_C[0], PUMP_C[1] + R_PIT, Z_SW - 0.08)); callout(img, '피스톤 9개', p2[0], p2[1], 10, 356)
        chip_box(img, f'실제: 1바퀴 {60 / RPM * 1000:.0f}ms', 8, 212, (58, 68, 102), WH)
        # 나가는 기름(주황, 위) / 들어오는 기름(파랑, 아래)
        po = proj((PUMP_C[0], PUMP_C[1] + 0.16, Z_VP)); pi_ = proj((PUMP_C[0], PUMP_C[1] - 0.16, Z_VP))
        flow_dots(img, [(po[0], po[1] + 8), (po[0], po[1] - 30)], 40 + 60 * dm, cx.t, HOTC, HOTC2, size=2)
        flow_dots(img, [(pi_[0], pi_[1] + 30), (pi_[0], pi_[1] - 8)], 40 + 60 * dm, cx.t, COLDC, COLDC2, size=2)
        chip_box(img, '나감', po[0] + 6, po[1] - 26, OR, WH); chip_box(img, '들어옴', pi_[0] + 6, pi_[1] + 12, (42, 102, 196), WH)
        if b >= 6:
            q = Q_LPM / 60 if b >= 6.5 else Q_LPM / 60 * ease((b - 6) / 0.5)
            chip_box(img, f'{q:.1f}L / 초', 196, 300, OR, WH)
    if sid == 'valve':
        vx, vy, vz = VALVE_C; zf = vz - 0.03
        def pp(dx, dy): return proj((vx + dx, vy + dy, zf))
        hy = VB[1] / 2
        cols = {'hot': (HOTC, HOTC2), 'cold': (COLDC, COLDC2)}
        if vop > 0:
            hotP = ['P', 'A', 'gL'] if xs > 0 else ['P', 'B', 'gR']
            pA = 'A' if xs > 0 else 'B'; pT = 'T2' if xs > 0 else 'T1'; pB = 'B' if xs > 0 else 'A'
            spd = 30 + 70 * vop
            # 펌프 → 홈 → 실린더 쪽(위)
            path = [pp(0, -hy), pp(0, -0.012), pp(PORTS[pA] * 0.5, 0), pp(PORTS[pA], 0.0), pp(PORTS[pA], hy)]
            flow_dots(img, path, spd, cx.t, HOTC, HOTC2, size=2, gap=6)
            path2 = [pp(PORTS[pB], hy), pp(PORTS[pB], 0.0), pp(PORTS[pT], 0.0), pp(PORTS[pT], -hy)]
            flow_dots(img, path2, spd * 0.8, cx.t, COLDC, COLDC2, size=2, gap=6)
        for name, px in PORTS.items():
            up = name in ('A', 'B'); q = pp(px, (hy + 0.012) if up else -(hy + 0.004))
            lab = {'T1': 'T', 'T2': 'T'}.get(name, name)
            ntext(img, lab, q[0], q[1] - (12 if up else 0), WH, True, center=True)
        # 레버(오른쪽 끝 손잡이) + 열림 게이지
        pe = proj((vx + xs + 0.205, vy, vz)); ang = -0.8 * float(np.clip(ob / 0.5, -1, 1))
        lx, ly = pe[0] + 40 * math.sin(ang), pe[1] - 40 * math.cos(ang)
        line2(img, pe[0], pe[1], lx, ly, INKC); line2(img, pe[0] + 1, pe[1], lx + 1, ly, (192, 203, 220)); line2(img, pe[0] - 1, pe[1], lx - 1, ly, (139, 155, 180))
        rect(img, lx - 3, ly - 3, lx + 4, ly + 4, RD); rect(img, lx - 2, ly - 3, lx + 3, ly - 2, (246, 117, 122))
        qa = pp(PORTS['A'], hy + 0.02); callout(img, '붐 실린더 아래쪽', qa[0], qa[1], 8, 222)
        if b < 4: callout(img, '펌프에서 온 기름', *pp(0, -hy - 0.01), 112, 354)
        else: callout(img, '스풀(밀리는 막대)', *proj((vx + xs - 0.03, vy + 0.016, vz)), 112, 354)
        gx, gy = 208, 318; opv = vop if xs > 0 else 0.0
        rect(img, gx - 1, gy - 1, gx + 52, gy + 9, INKC); rect(img, gx, gy, gx + 51, gy + 8, NAV)
        rect(img, gx, gy, gx + int(51 * opv), gy + 8, OR)
        ntext(img, f'열림 {int(round(100 * opv))}%', gx + 26, gy + 10, WH, False, center=True)
    if sid == 'cyl':
        inf = info['boom']
        pa = inf['base'] + inf['u'] * (inf['sp'] * 0.5); q = proj((pa[0], pa[1], Z_BC))
        callout(img, '피스톤 아래 기름', q[0], q[1], 10, 224)
        pr = inf['base'] + inf['u'] * (inf['sp'] + 0.02); q2 = proj((pr[0], pr[1], Z_BC))
        if b < 4: callout(img, f'피스톤 지름 {BORE_B * 1000:.0f}mm', q2[0], q2[1], 140, 360)
        # 압력계(살아 있는 계기): 짐이 버티는 만큼만 오름, 빨간 칸 = 안전밸브 37.3MPa
        gx, gy, R0 = 228, 296, 20
        circle2(img, gx, gy, R0 + 2, INKC, 3); dmask = disc_mask(480, 270, gx, gy, R0); img[dmask] = (230, 232, 240)
        for k in range(9):
            a = math.radians(225 - 270 * k / 8)
            line2(img, gx + (R0 - 4) * math.cos(a), gy - (R0 - 4) * math.sin(a), gx + R0 * math.cos(a), gy - R0 * math.sin(a), INKC)
        for k in range(12):
            a = math.radians(225 - 270 * (0.93 + 0.07 * k / 11))
            line2(img, gx + (R0 - 5) * math.cos(a), gy - (R0 - 5) * math.sin(a), gx + R0 * math.cos(a), gy - R0 * math.sin(a), RD)
        if b < 4: pv = 23.0 + 1.5 * math.sin(cx.t * 9)
        elif b < 6: pv = 23.0 * (1 - ease((b - 4) / 0.6)) + 4.0 * ease((b - 4) / 0.6) if b < 5 else 4.0 + 19.0 * ease((b - 5) / 0.8)
        else: pv = 23.0 + 1.5 * math.sin(cx.t * 9)
        a = math.radians(225 - 270 * pv / 40.0)
        line2(img, gx, gy, gx + (R0 - 3) * math.cos(a), gy - (R0 - 3) * math.sin(a), RD); rect(img, gx - 1, gy - 1, gx + 2, gy + 2, INKC)
        ntext(img, 'MPa', gx, gy + 6, INKC, False, center=True, shadow=False)
        if 4 <= b < 6: chip_box(img, '짐 없으면 압력 뚝', 135, 330, YL, INKC, center=True)
        elif b >= 6: chip_box(img, '짐이 버티면 압력 쑥', 135, 330, YL, INKC, center=True)
        if b >= 2:
            k2 = ease((b - 2) / 0.5)
            p0 = inf['base'] + inf['u'] * (inf['sp'] + 0.06); p1 = inf['base'] + inf['u'] * (inf['sp'] + 0.06 + 0.55 * k2)
            q0 = proj((p0[0], p0[1], Z_BC + 0.12)); q1 = proj((p1[0], p1[1], Z_BC + 0.12))
            for o in (-1, 0, 1):
                line2(img, q0[0] + o, q0[1], q1[0] + o, q1[1], OR)
            if k2 > 0.3: arrow2(img, q0[0], q0[1], q1[0], q1[1], OR, 6)
            if b < 4: chip_box(img, f'{F_B_T * k2:.0f}톤', q1[0] + 6, q1[1] - 6, OR, WH)
    if sid == 'link':
        pk = (P['kbase'] + P['J']) / 2; q = proj((pk[0], pk[1], 0.0))
        callout(img, '버킷 실린더', q[0], q[1], 10, 222)
        tip = P['bpin'] + R2(P['bw']) @ np.array([1.5, 0.05]); qt = proj((tip[0], tip[1], 0.5))
        if b >= 2: callout(img, '버킷 끝', qt[0], qt[1], 168, 360)
        # 힘 막대(실린더 힘 vs 버킷 끝 힘)
        if b >= 2:
            k2 = ease((b - 2) / 0.6); k3 = ease((b - 4) / 0.6) if b >= 4 else 0
            x0, y0 = 200, 214
            rect(img, x0 - 1, y0 - 1, x0 + 63, y0 + 33, INKC); rect(img, x0, y0, x0 + 62, y0 + 32, (24, 20, 37))
            rect(img, x0 + 4, y0 + 4, x0 + 4 + int(54 * k2), y0 + 12, OR); ntext(img, f'{F_K_T:.0f}t', x0 + 6, y0 + 2, WH, False, shadow=True)
            rect(img, x0 + 4, y0 + 18, x0 + 4 + int(54 * DIG_T / F_K_T * k3), y0 + 26, YL); ntext(img, f'{DIG_T:.0f}t', x0 + 6, y0 + 16, INKC, False, shadow=False)
    if sid == 'ret':
        p = proj(((TANK[0] + TANK[1]) / 2, 1.4, HZ + 0.02))
        if b < 4.5: callout(img, '기름 탱크 135L', p[0], p[1], 150, 352)
        if b >= 4:
            vc = proj(VALVE_C + (0, 0.1, 0))
            on = b >= 6
            chip_box(img, f'{P_MPA}MPa 넘으면 열림' if on else '안전밸브', vc[0] - 30, vc[1] - 40, RD if on else (58, 68, 102), WH)
            if on and (cx.t * 6) % 1 < 0.5:
                tk = proj(((TANK[0] + TANK[1]) / 2, 1.9, HZ)); line2(img, vc[0], vc[1], tk[0], tk[1], YL, dash=2)
    if sid in ('real', 'end'):
        # 첫 1.5초: 머리기사 숫자가 실린더 옆에서 0부터 세어 올라감
        inf = info['boom']; pp_ = inf['base'] + inf['u'] * 0.6; q = proj((pp_[0], pp_[1], Z_BC))
        k = 1.0 if (sid == 'end' or cx.t >= 1.5) else 1 - (1 - cx.t / 1.5) ** 3
        chip_box(img, f'{F_B_T * k:.0f}톤', q[0] - 40, q[1] + 4, OR, WH)
    if sid in PAIN and b >= 1:
        chip_box(img, PAIN[sid], 135, 386, (60, 18, 24), (255, 200, 200), center=True)
    img[:150] = bg[:150]; img[404:] = bg[404:]
    img[150:151] = (58, 68, 102); img[403:404] = (58, 68, 102)
    hud(img, cx); banner(img, cx)
    if sid in ('real', 'end'): end_sign(img, 0.35)
    return img
