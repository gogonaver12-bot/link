"""손가락 '뚝' 편(2세대, 3D 도트). 검지 손허리손가락관절(MCP) 세로(시상면) 절개도. 단위 1 = 1mm.
실제 치수(남성 검지 기준, 근사):
  손허리뼈(2번) 길이 68.8mm, 머리 폭 13.4mm(앞뒤)·13.2mm(좌우)  → 머리 반지름 6.7mm   (PMC11436343)
  첫마디뼈 약 41mm, 바닥 오목면 지름 약 12mm, 몸통 지름 약 8mm, 중간마디 24mm, 끝마디 17mm (해부학 평균 근사)
  관절 연골 두께: 머리 0.8mm, 바닥 0.6mm (근사)
  관절 틈: 꺾기 전 0.93mm → 꺾은 뒤 1.89mm (Kawchuk 2015 PLOS ONE, MRI)
  거품(공동) 생기는 현상 전체 약 10ms (Chandran Suja & Barakat 2018, Sci Rep)
  다시 꺾이려면 약 20분 (Roston & Wheeler Haines 1947, Kawchuk 2015 인용)
비트: beats/s-knuckle 78bpm 12마디(박 0.77초). CYCLE_BEATS=4(한 사이클 = 한 마디), 구간 모두 slow 1 또는 2."""
import numpy as np, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import *
from PIL import Image, ImageDraw, ImageFont

ENGINE3 = True
SCENE_Y = 120
BPM = 78.0
BEAT = 60 / BPM
REAL_PERIOD = 4 * BEAT     # 실제 속도 구간: 당기고-뚝-놓기 한 번(사람이 꺾는 한 동작) = 한 마디(3.08초)
CYCLE_BEATS = 4
NEXT_TEXT = '다음 원리: 터보는 어떻게 힘을 더할까?'
SLOW = f'1/{4 * BEAT / 0.01:.0f} 속도'   # 거품 생기는 10ms를 4박(3.08초)으로: (60/78*4)/0.01 = 308

TC = {'bone': (176, 120, 70), 'cart': (40, 130, 200), 'cap': (170, 60, 130), 'fluid': (200, 140, 30),
      'gas': (60, 70, 120), 'mri': (90, 100, 130), 'time': (40, 150, 120), 'ok': (50, 150, 70), 'p': (200, 70, 60)}
SEGMENTS = [
    dict(id='real', bars=1, label='실제 속도', sub='손가락 관절(MCP) 세로 절개도',
         caps=[(0, "손가락 '뚝!'", '정체는 거품?', 'What makes the crack?')]),
    dict(id='parts', bars=1, label='관절 속 구조', sub='검지 · 실제 비율(mm)',
         caps=[(0, '뼈 끝은 연골로 덮여', '주머니 속에 맞물림', 'Cartilage-capped bones in a capsule'),
               (2, '주머니 안은', '윤활액으로 가득', 'Filled with synovial fluid')],
         tags=[(0, 1, '손허리뼈|METACARPAL', TC['bone']), (1, 2, '첫마디뼈|PROXIMAL PHALANX', TC['bone']),
               (2, 3, '연골|CARTILAGE', TC['cart']), (3, 4, '관절낭 + 윤활액|CAPSULE + FLUID', TC['fluid'])]),
    dict(id='pull', bars=2, label='당기면', sub='틈 0.9mm · 안쪽 압력',
         caps=[(0, '당겨도 연골끼리', '쉽게 안 떨어진다', 'The surfaces stick together'),
               (4, '안쪽 압력은 쭉 내려가고', '녹은 기체가 나오려 함', 'Pressure drops, gas wants out')],
         tags=[(0, 4, '압력 ↓|PRESSURE DROPS', TC['p']), (4, 8, '녹아 있는 기체|DISSOLVED GAS', TC['gas'])]),
    dict(id='crack', bars=2, slow=2, label=SLOW, sub='거품이 생기는 순간',
         caps=[(0, '한계를 넘는 순간', '틈이 확! 거품 탄생', 'Snap: a cavity is born'),
               (4, '틈 0.9 → 1.9mm', '순식간에 뚝!', 'The gap nearly doubles')],
         tags=[(0, 4, '거품(공동)|CAVITY', TC['gas']), (4, 8, '틈 2배|GAP x2', TC['cart'])]),
    dict(id='twist', bars=2, slow=2, label='반전', sub='2015년 실시간 MRI',
         caps=[(0, '반전! MRI로 보니', '거품이 그대로 있다', 'Twist: the bubble is still there'),
               (4, '터지는 소리가 아니라', '생기는 소리였다', 'Not a pop: a bubble forming')],
         tags=[(0, 8, 'MRI 1장 = 0.31초|1 FRAME = 0.31 s', TC['mri'])]),
    dict(id='wait', bars=1, label='약 20분', sub='손을 놓으면',
         caps=[(0, '남은 기체가 다시', '녹는 데 약 20분', '~20 min to redissolve'),
               (2, '그 전엔', '다시 안 꺾인다', 'No re-crack until then')],
         tags=[(0, 4, '다시 녹는 중|REDISSOLVING', TC['time'])]),
    dict(id='myth', bars=2, slow=2, label='관절염?', sub='왼손만 꺾은 의사 실험',
         caps=[(0, '왼손만 50년 꺾은', '의사의 실험', 'One doctor, one hand, 50 years'),
               (2, '36,500번 꺾어도', '양손 다 관절염 없음', '36,500 cracks: no arthritis'),
               (4, '뚝! 소리는', '거품이 태어나는 소리', 'The crack: a bubble is born')],
         tags=[(0, 4, '왼손 vs 오른손|LEFT vs RIGHT', TC['ok'])]),
    dict(id='end', bars=1, label='원리 #12', sub='몸 속 · 비트 머신'),
]
SFX = {
    # 뚝 = 낮은 쿵(hit) + 마른 딸깍(click)을 같은 순간에 겹침. 압력은 쉭(hiss), 거품 커짐은 휙(whoosh), MRI는 셔터 딸깍.
    'real': [(0.0, 'hit', 1.0), (0.0, 'click', 1.0), (0.25, 'tick', 0.5), (0.5, 'whoosh', 0.35), (0.75, 'hiss', 0.45)],
    'parts': [(0.0, 'tick', 0.7), (0.25, 'tick', 0.7), (0.5, 'tick', 0.7), (0.75, 'tick', 0.7)],
    'pull': [(0.0, 'clunk', 0.35), (0.0, 'hiss', 0.3), (0.25, 'clunk', 0.35), (0.5, 'clunk', 0.35), (0.5, 'hiss', 0.35), (0.75, 'clunk', 0.4)],
    'crack': [(0.0, 'hit', 1.0), (0.0, 'click', 1.0), (0.125, 'whoosh', 0.6), (0.25, 'tick', 0.6), (0.375, 'tick', 0.5),
              (0.5, 'click', 0.6), (0.625, 'tick', 0.5), (0.75, 'tick', 0.5), (0.875, 'tick', 0.5)],
    'twist': [(k / 8, 'click', 0.55) for k in range(8)] + [(0.125, 'hit', 0.7)],
    'wait': [(0.0, 'tick', 0.8), (0.25, 'tick', 0.8), (0.5, 'tick', 0.8), (0.75, 'tick', 0.8)],
    'myth': [(0.0, 'click', 0.8), (0.125, 'click', 0.8), (0.25, 'clunk', 0.5), (0.375, 'clunk', 0.5),
             (0.5, 'whoosh', 0.5), (0.625, 'tick', 0.5), (0.75, 'tick', 0.5), (0.875, 'tick', 0.5)],
    'end': [(0.0, 'tick', 0.4), (0.25, 'click', 0.6), (0.5, 'click', 0.6), (0.75, 'hiss', 0.45)],
}

# =====================================================================
# 재료(Endesga 32 팔레트 색만)
# =====================================================================
M = dict(MATS)
M.update({
    'bone':  ramp('3e2731', '733e39', 'c28569', 'e8b796', 'ead4aa', 'ffffff'),   # 뼈 겉면, 단면 = 치밀뼈(상아색)
    'sponge': ramp('3e2731', '733e39', 'b86f50', 'e4a672', 'e8b796', 'ead4aa'),  # 해면뼈 단면
    'cart':  ramp('124e89', '2f6db8', '0099db', '86c8f0', 'c0cbdc', 'ffffff'),   # 연골(하늘색)
    'fluid': ramp('733e39', 'be4a2f', 'f77622', 'feae34', 'fee761', 'ffffff'),   # 윤활액(호박색)
    'gas':   ramp('181425', '181425', '262b44', '262b44', '3a4466', 'ffffff'),   # 거품(어두운 빈 공간)
    'capsule': ramp('3e2731', '68386c', 'b55088', 'b55088', 'f6757a', 'e8b796'), # 관절낭
    'skin':  ramp('3e2731', '733e39', 'b86f50', 'c28569', 'e8b796', 'ead4aa'),   # 피부 겉면
    'tissue': ramp('3e2731', '733e39', 'b86f50', 'f6757a', 'e8b796', 'ffffff'),  # 피부·살 단면(분홍)
    'tendon': ramp('262b44', '3a4466', '5a6988', 'c0cbdc', '8b9bb4', '8b9bb4'),  # 힘줄
    'nail':  ramp('733e39', 'c28569', 'e8b796', 'ead4aa', 'ffffff', 'ffffff'),
    'scan':  ramp('262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff'),   # MRI 기계
    'scanb': ramp('124e89', '124e89', '2f6db8', '0099db', '2ce8f5', 'ffffff'),
    'stand': ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),
    'hi':    ramp('feae34', 'feae34', 'fee761', 'fee761', 'ffffff', 'ffffff'),   # 강조 번쩍
    'okg':   ramp('193c3e', '265c42', '3e8948', '63c74d', '63c74d', 'ffffff'),
})
M['_shiny'] = set(MATS['_shiny']) | {'gas', 'nail', 'scan'}
# MRI 화면용 흑백(윤활액 밝게, 거품 까맣게)
MRI = dict(M)
for k, v in {'bone': ('181425', '262b44', '3a4466', '3a4466', '5a6988', '8b9bb4'),
             'sponge': ('181425', '262b44', '3a4466', '5a6988', '5a6988', '8b9bb4'),
             'cart': ('3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'c0cbdc', 'ffffff'),
             'fluid': ('8b9bb4', 'c0cbdc', 'ffffff', 'ffffff', 'ffffff', 'ffffff'),
             'gas': ('181425', '181425', '181425', '181425', '181425', '262b44'),
             'capsule': ('262b44', '3a4466', '5a6988', '5a6988', '8b9bb4', 'c0cbdc'),
             'tissue': ('262b44', '3a4466', '5a6988', '8b9bb4', '8b9bb4', 'c0cbdc'),
             'skin': ('262b44', '3a4466', '5a6988', '8b9bb4', '8b9bb4', 'c0cbdc'),
             'tendon': ('181425', '181425', '262b44', '262b44', '3a4466', '5a6988')}.items():
    MRI[k] = ramp(*v)
MRI['_shiny'] = set()

# =====================================================================
# 치수와 모양(mm). x = 손가락 방향(끝 쪽 +), y = 손등 +, z = 보는 쪽(+z 반은 잘라냄)
# =====================================================================
RH = 6.7            # 손허리뼈 머리 반지름(폭 13.4mm)
TH = 0.8            # 머리 연골 두께
RC = RH + TH        # 머리 연골 겉면 7.5
TP = 0.6            # 첫마디뼈 바닥 연골
GAP0, GAP1 = 0.93, 1.89
RIM = 6.0           # 바닥 오목면 가장자리 반지름
CLIP = [((0, 0, 1), 0.0), ((-1, 0, 0), 50.0)]   # z>0 잘라냄, x<-50 잘라냄(손바닥 쪽 단면)

def ccw(p):
    """lathe 윤곽 방향 맞추기(넓이 양수 = 겉면이 바깥): 단면이 제대로 칠해지게."""
    q = np.asarray(p, float); a = 0.5 * np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1])
    return list(p) if a >= 0 else list(p)[::-1]

def to_x(m):
    """lathe(축 y) → 축 x."""
    return m.xf(Rz(-math.pi / 2))

def arc(R, th0, th1, n, c=0.0):
    """구(중심 x=c, 반지름 R) 위 점들(r, s): 각도는 +x축에서."""
    return [(R * math.sin(a), c + R * math.cos(a)) for a in np.linspace(th0, th1, n)]

def inset(prof, d_shaft, d_end):
    """해면뼈: 바깥 윤곽을 안쪽으로 줄인 것."""
    out = []
    for (r, s) in prof:
        out.append((max(0.0, r - (d_shaft if r > 3.0 else d_end)), s))
    return out

def mc_profile():
    p = [(6.4, -62.0), (5.6, -58.0), (4.5, -50.0), (4.2, -32.0), (4.4, -18.0), (5.1, -10.0), (5.9, -5.0)]
    p += arc(RH, math.radians(105), 0.0, 16)
    return p

def pp_profile():
    Rb = RC + GAP0 + TP   # 바닥 뼈 오목면 반지름(쉴 때 머리와 같은 중심)
    p = [(r, math.sqrt(Rb * Rb - r * r)) for r in np.linspace(0.0, RIM, 9)]
    s_rim = p[-1][1]
    p += [(7.2, s_rim + 0.9), (7.4, s_rim + 2.8), (6.2, s_rim + 6.0), (4.5, s_rim + 13.0), (3.9, s_rim + 23.0),
          (4.3, s_rim + 33.0), (4.8, s_rim + 37.0), (4.4, s_rim + 39.5), (2.8, s_rim + 41.0), (0.0, s_rim + 41.5)]
    return p

PP_END = pp_profile()[-1][1]                 # 첫마디뼈 끝(약 48.2)
MP0 = PP_END + 1.4                           # 중간마디 시작
def mp_profile():
    a = MP0
    return [(0.0, a + 0.6), (3.0, a), (4.5, a + 0.6), (4.5, a + 2.8), (3.4, a + 7.0), (3.0, a + 16.0), (3.6, a + 21.5), (2.2, a + 23.5), (0.0, a + 24.0)]
DP0 = MP0 + 25.3
def dp_profile():
    a = DP0
    return [(0.0, a + 0.4), (3.2, a), (3.8, a + 1.2), (2.4, a + 5.0), (2.0, a + 11.0), (3.1, a + 15.0), (2.2, a + 16.8), (0.0, a + 17.2)]

def skin_profile():
    return [(14.0, -52.0), (14.0, -32.0), (12.6, -16.0), (11.4, -5.0), (11.2, 3.0), (10.4, 12.0), (9.8, 28.0), (10.0, 46.0),
            (9.4, 53.0), (8.8, 64.0), (9.1, 74.0), (8.7, 82.0), (7.6, 90.0), (5.4, DP0 + 19.0), (2.6, DP0 + 20.8), (0.0, DP0 + 21.2)]

def capsule_profile():
    out = [(5.2, -10.6), (8.0, -8.6), (9.2, -5.0), (9.3, 0.5), (8.9, 5.5), (8.2, 8.6), (7.9, 10.0)]
    inn = [(7.4, 9.6), (7.6, 8.4), (8.3, 5.4), (8.55, 0.5), (8.45, -4.8), (7.4, -8.2), (4.9, -10.0)]
    return out + inn + [out[0]]

def fluid_profile():
    return [(0.0, -9.6), (4.85, -9.9), (7.35, -8.1), (8.4, -4.8), (8.5, 0.5), (8.25, 5.4), (7.55, 8.4), (7.35, 9.5), (0.0, 9.5)]

def fluid_mesh(dx):
    """윤활액: 관절낭 안쪽 ~ 뼈·연골 겉면 사이(뼈 속으로 들어가지 않게 윤곽을 뼈에 맞춤)."""
    key = ('fl', round(dx, 3))
    if key in _ST: return _ST[key]
    def kf(x): return dx * min(1.0, max(0.0, (x + 3.0) / 10.0))
    Rf = RC + GAP0 - 0.05
    P = [(5.15, -9.6), (5.5, -7.5), (6.0, -4.6), (6.55, -2.4)]
    P += arc(RC + 0.05, math.radians(100), 0.0, 14)
    P += [(r, dx + math.sqrt(Rf * Rf - r * r)) for r in np.linspace(0.0, RIM - 0.25, 10)]
    P += [(6.3, dx + 6.6), (7.2, dx + 7.5), (7.3, dx + 9.3)]
    for (r, sd) in [(7.5, 8.4), (8.2, 5.4), (8.45, 0.5), (8.35, -4.8), (7.3, -8.1), (5.0, -9.75)]:
        P.append((r, sd + kf(sd)))
    m = to_x(lathe(ccw(P + [P[0]]), 28, 'fluid', clip=CLIP, cap='fluid', oid=13, close=False))
    _ST[key] = m
    return m

def stretch(m, dx, a, b):
    """x가 a~b 사이에서 0→dx로 늘어나게(관절이 벌어질 때 살·관절낭이 따라 늘어남)."""
    if abs(dx) < 1e-9: return m
    m = m.copy(); V = m.V.copy()
    k = np.clip((V[:, 0] - a) / (b - a), 0, 1)
    V[:, 0] += dx * k; m.V = V
    return m

def tendon(path, th, z0, z1, mat, oid):
    top = [(x, y) for (x, y) in path]; bot = [(x, y - th) for (x, y) in path[::-1]]
    poly = top[::-1] + bot[::-1]
    m = extrude(poly, z1 - z0, mat, clip=CLIP, cap=mat, oid=oid, outline=False)
    return m.xf(T(0, 0, (z0 + z1) / 2))

EXT = [(-50, 8.0), (-14, 7.7), (-2, 9.5), (8, 9.4), (16, 6.3), (30, 5.1), (44, 5.5), (MP0 + 1.5, 5.2)]
FDP = [(-50, -7.0), (-12, -7.6), (0, -9.4), (8, -9.3), (16, -6.4), (30, -5.3), (44, -5.8), (MP0 + 4, -5.3), (MP0 + 16, -4.4), (DP0 + 1.5, -4.0)]
FDS = [(-50, -8.0), (-12, -8.6), (0, -10.4), (8, -10.3), (16, -7.4), (30, -6.3), (44, -6.8), (MP0 + 3, -6.4)]

_ST = {}
def cached(key, fn):
    if key not in _ST: _ST[key] = fn()
    return _ST[key]

def finger_static():
    """움직이지 않는 쪽: 손허리뼈(머리 연골 포함)."""
    ms = []
    p = mc_profile()
    ms.append(to_x(lathe(p, 28, 'bone', clip=CLIP, cap='bone', oid=1)))
    ms.append(to_x(lathe(inset(p, 1.3, 0.55)[1:-1] + [(0.0, RH - 0.55)], 28, 'sponge', clip=CLIP, cap='sponge', oid=2)))
    # 머리 연골: 손바닥 쪽으로 12° 기울인 구껍질(손바닥 쪽이 더 넓게 덮임)
    shell = arc(RC, 0.0, math.radians(82), 12) + arc(RH + 0.04, math.radians(82), 0.0, 12)
    ms.append(to_x(lathe(ccw(shell), 28, 'cart', clip=CLIP, cap='cart', oid=3, close=False)).xf(Rz(-math.radians(12))))
    return ms

def finger_moving(dx):
    """첫마디뼈부터 끝까지(관절이 벌어지면 dx만큼 끝 쪽으로)."""
    key = ('mv', round(dx, 3))
    if key in _ST: return _ST[key]
    ms = []
    pp = pp_profile()
    ms.append(to_x(lathe(pp, 28, 'bone', clip=CLIP, cap='bone', oid=4)))
    ppi = [(r, sd + 0.55) for (r, sd) in pp[:8]] + inset(pp[10:-1], 1.2, 0.5) + [(0.0, pp[-1][1] - 0.6)]
    ms.append(to_x(lathe(ppi, 28, 'sponge', clip=CLIP, cap='sponge', oid=5)))
    Rf, Rb = RC + GAP0, RC + GAP0 + TP - 0.04
    cart = [(r, math.sqrt(Rb * Rb - r * r)) for r in np.linspace(0, RIM - 0.2, 9)] + \
           [(r, math.sqrt(Rf * Rf - r * r)) for r in np.linspace(RIM - 0.2, 0, 9)]
    ms.append(to_x(lathe(ccw(cart), 28, 'cart', clip=CLIP, cap='cart', oid=6, close=False)))
    for k, prof in enumerate((mp_profile(), dp_profile())):
        ms.append(to_x(lathe(prof, 24, 'bone', clip=CLIP, cap='bone', oid=7 + k)))
        ms.append(to_x(lathe(inset(prof, 1.0, 0.45), 24, 'sponge', clip=CLIP, cap='sponge', oid=9 + k)))
    # 손톱
    a = DP0 + 2.0
    ms.append(extrude([(a, 6.2), (a + 14.5, 4.2), (a + 14.5, 5.0), (a, 7.0)], 8.0, 'nail', clip=CLIP, cap='nail', oid=18).xf(T(0, 0, -4.0 + 0.0)))
    ms = [m.xf(T(dx, 0, 0)) for m in ms]
    if len(_ST) > 400: _ST.clear()
    _ST[key] = ms
    return ms

def soft(dx, fluid=True):
    ms = []
    sk = to_x(lathe(skin_profile(), 32, 'skin', clip=CLIP, cap='tissue', oid=15)).xf(T(0, -0.8, 0))
    ms.append(stretch(sk, dx, -2.0, 12.0))
    ms.append(stretch(to_x(lathe(capsule_profile(), 28, 'capsule', clip=CLIP, cap='capsule', oid=11, close=False)), dx, -3.0, 7.0))
    if fluid:
        ms.append(fluid_mesh(dx))
    ms.append(stretch(tendon(EXT, 0.9, -3.5, 3.5, 'tendon', 16), dx, 0.0, 14.0))
    ms.append(stretch(tendon(FDP, 0.9, -3.2, 3.2, 'tendon', 17), dx, 0.0, 14.0))
    ms.append(stretch(tendon(FDS, 0.8, -3.6, 3.6, 'tendon', 17), dx, 0.0, 14.0))
    return ms

def bubble(dx, size, wob=0.0):
    """관절 틈을 채우는 거품(공동): 머리 연골 겉면 ~ 바닥 연골 겉면 사이, 가운데 반지름 size(mm)."""
    if size <= 0.05: return []
    rb = size * (1 + 0.06 * wob)
    Rin, Rout = RC + 0.05, RC + GAP0 - 0.05
    n = 7
    inner = [(r, math.sqrt(Rin * Rin - r * r)) for r in np.linspace(0, rb, n)]
    outer = [(r, dx + math.sqrt(Rout * Rout - r * r)) for r in np.linspace(rb, 0, n)]
    mid = (inner[-1][1] + outer[0][1]) / 2
    prof = ccw(inner + [(rb + 0.25 * (outer[0][1] - inner[-1][1]), mid)] + outer)
    return [to_x(lathe(prof, 24, 'gas', clip=CLIP, cap='gas', oid=14, close=False)).xf(Rz(-math.radians(6)))]

def flat_gap(dx):
    """관절 틈의 윤활액을 자른 면 바로 뒤 얇은 판으로(틈 너머 오목면이 비쳐 보이지 않게)."""
    ym = 5.7
    a1 = math.asin(ym / RC); b1 = math.asin(ym / (RC + GAP0))
    head = [(RC * math.cos(a), RC * math.sin(a)) for a in np.linspace(-a1, a1, 14)]
    dish = [(dx + (RC + GAP0) * math.cos(b), (RC + GAP0) * math.sin(b)) for b in np.linspace(b1, -b1, 14)]
    m = extrude(head + dish, 0.2, 'fluid', oid=13, pattern=lambda Pw: np.full(len(Pw), 1), outline=True)
    return m.xf(T(0, 0, -0.13))

def flat_bubble(dx, size, wob=0.0):
    if size <= 0.05: return []
    rb = min(5.6, size * (1 + 0.06 * wob))
    a1 = math.asin(rb / (RC + 0.04)); b1 = math.asin(rb / (RC + GAP0 - 0.04))
    head = [(RC * math.cos(a) + 0.04, RC * math.sin(a)) for a in np.linspace(-a1, a1, 12)]
    tip = ((RC * math.cos(a1) + dx + (RC + GAP0) * math.cos(b1)) / 2 + 0.25 * dx, rb + 0.15)
    dish = [(dx + (RC + GAP0 - 0.04) * math.cos(b), (RC + GAP0 - 0.04) * math.sin(b)) for b in np.linspace(b1, -b1, 12)]
    tip2 = (tip[0], -rb - 0.15)
    m = extrude(head + [tip] + dish + [tip2], 0.01, 'gas', oid=14, pattern=lambda Pw: np.full(len(Pw), 1))
    return [m.xf(chain(Rz(-math.radians(6)), T(0, 0, -0.012)))]

def grip(dx, squeeze):
    """당기는 다른 손의 엄지(위)·검지(아래): 뒤쪽 반(z<0)에서 중간마디를 잡음."""
    ms = []
    x = MP0 + 11 + dx
    for (sy, ry) in ((1, 13.0 - squeeze), (-1, -14.0 + squeeze)):
        m = sphere(1.0, 16, 'skin', oid=20).xf(chain(T(x, ry, -7.0), Sc(11.0, 4.6, 5.2)))
        ms.append(m)
    ms.append(box(26, 3, 3, 'skin', oid=21).xf(T(x + 14, 9.0 - squeeze, -9.0)))
    return ms

def backdrop():
    def wallp(Pw):
        gx = np.abs(((Pw[:, 0] / 40) + 0.5) % 1 - 0.5) < 0.02
        gy = np.abs(((Pw[:, 1] / 34) + 0.5) % 1 - 0.5) < 0.02
        return np.where(gx | gy, -2, 0)
    def matp(Pw):
        g = (np.abs(((Pw[:, 0] / 18) + 0.5) % 1 - 0.5) < 0.03) | (np.abs(((Pw[:, 2] / 18) + 0.5) % 1 - 0.5) < 0.03)
        return np.where(g, -2, -1)
    ms = [box(700, 460, 4, 'wall', pattern=wallp, outline=False, oid=901).xf(T(20, 90, -90))]
    ms.append(box(700, 4, 300, 'floor', pattern=matp, outline=False, oid=900).xf(T(20, -46, 40)))
    for i, x in enumerate((-110, -20, 70, 160)):
        ms.append(box(64, 90, 1, 'win', emit=True, pattern=lambda Pw: city(Pw / 26.0), oid=910 + i, outline=False).xf(T(x, 70, -87.5)))
        for ddx in (-33, 33):
            ms.append(box(3, 96, 4, 'trim', oid=930 + i).xf(T(x + ddx, 70, -87)))
        ms.append(box(70, 4, 6, 'trim', oid=950 + i).xf(T(x, 23, -86.5)))
    # 손 받침대
    ms.append(box(34, 30, 30, 'stand', oid=960).xf(T(-38, -30, -6)))
    ms.append(box(40, 3, 36, 'trim', oid=961).xf(T(-38, -14.5, -6)))
    ms.append(shadow(30, -6, 70, 18, floor_y=-44))
    return ms

def scanner():
    """MRI 기계 고리(반쪽 잘린 모습)."""
    ms = []
    ms.append(to_x(tube(46, 34, 30, 40, 'scan', clip=[((0, 0, 1), 0.0)], cap='stand', oid=30)).xf(T(8, 0, 0)))
    ms.append(to_x(tube(34.2, 33.2, 30.4, 40, 'scanb', clip=[((0, 0, 1), 0.0)], cap='scanb', oid=31)).xf(T(8, 0, 0)))
    ms.append(box(40, 30, 50, 'stand', oid=32).xf(T(8, -58, -10)))
    return ms

# =====================================================================
# 카메라
# =====================================================================
def oshot(target, yaw, elev, half, dist=400.0):
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    fov = 2 * math.degrees(math.atan(half / dist))
    return (tuple(np.asarray(target, float) + d * dist), tuple(target), fov)

def lift_shot(sh, px, H=480):
    """그림을 화면에서 px칸 위로(음수면 아래로)."""
    if not px: return sh
    e = np.asarray(sh[0], float); tg = np.asarray(sh[1], float); fv = sh[2]
    d = e - tg; dist = np.linalg.norm(d); f = -d / dist
    r = np.cross(f, (0.0, 1.0, 0.0)); r /= np.linalg.norm(r); up = np.cross(r, f)
    ortho = dist * math.tan(math.radians(fv) / 2); ppu = round((H / 2) / ortho * 2) / 2
    w = px / ppu
    return (tuple(e - up * w), tuple(tg - up * w), fv)

SHOT = {
    'iso':  oshot((12.0, -2.0, 0.0), 45, 30, 52.0),
    'side': oshot((3.0, 0.0, 0.0), 0, 14.4775, 40.0),
    'gap':  oshot((7.6, 0.5, 0.0), 0, 0.0, 20.0),
    'gapz': oshot((8.2, 0.0, 0.0), 0, 0.0, 13.333),
    'mri':  oshot((6.0, 0.0, 0.0), 0, 0.0, 21.818),
    'two':  oshot((14.0, 0.0, 0.0), 0, 30, 64.0),
}
# 쇼츠 배치: 자막(원본 y 0~150)·아래 가림(440~) 피해 그림 가운데를 원본 y 약 280으로
SHOT_LIFT = {'iso': -36, 'side': -40, 'gap': -40, 'gapz': -40, 'mri': -40, 'two': -38}
SHOT = {k: lift_shot(v, SHOT_LIFT.get(k, 0)) for k, v in SHOT.items()}

def drift(sh, t, ax=0.5, ay=0.35):
    e, tg, fv = sh
    o = np.array([ax * math.sin(t * 0.8), ay * math.sin(t * 0.61 + 1.0), 0.0])
    return (tuple(np.asarray(e) + o), tuple(np.asarray(tg) + o), fv)
def camof(sh): return Cam(sh[0], sh[1], fov=sh[2])
def blend(a, b, k): return cam_blend(a, b, k)
def blend_free(a, b, k):
    """각도가 바뀌는 이동용: 45° 칸 맞춤(snap) 없이 방향·크기를 연속으로 섞은 정사영 카메라(이동 중만)."""
    e = ease(k); ea, ta = np.asarray(a[0], float), np.asarray(a[1], float); eb, tb = np.asarray(b[0], float), np.asarray(b[1], float)
    da, db_ = ea - ta, eb - tb; la, lb = np.linalg.norm(da), np.linalg.norm(db_)
    d = da / la * (1 - e) + db_ / lb * e; d /= np.linalg.norm(d)
    oa = la * math.tan(math.radians(a[2]) / 2); ob = lb * math.tan(math.radians(b[2]) / 2)
    tg = ta * (1 - e) + tb * e; L = la * (1 - e) + lb * e
    return Cam(tg + d * L, tg, ortho=oa * (1 - e) + ob * e, snap=False)
def dither_mix(a, b, e):
    """도트 디더로 a→b 섞기(e 0~1)."""
    H, W = a.shape[:2]
    bay = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], float) / 16 + 1 / 32
    th = np.tile(bay, (H // 4 + 1, W // 4 + 1))[:H, :W]
    return np.where((th < e)[..., None], b, a)
def rend(ms, cam, mats=None): return render([m for m in ms if m is not None], cam, mats or M, bg=BG)
def P2(cam, p):
    s, _ = cam.proj(np.asarray(p, float)); return float(s[0]), float(s[1])

# =====================================================================
# 2D 도구(도트 글꼴 Galmuri11)
# =====================================================================
FONTD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts')
_GF = {}
def _glyph(s, bold=True):
    key = (s, bold)
    if key not in _GF:
        f = ImageFont.truetype(os.path.join(FONTD, 'Galmuri11-Bold.ttf' if bold else 'Galmuri11.ttf'), 11)
        im = Image.new('L', (len(s) * 12 + 8, 16), 0); d = ImageDraw.Draw(im); d.fontmode = '1'; d.text((1, 1), s, font=f, fill=255)
        a = np.asarray(im) > 127; ys, xs = np.nonzero(a)
        if len(xs): ys = ys - ys.min(); xs = xs - xs.min()
        _GF[key] = (ys, xs)
    return _GF[key]

def ptext(img, s, x, y, col, box=True, center=False, border=None, bold=True):
    ys, xs = _glyph(s, bold)
    if len(xs) == 0: return 0
    w = xs.max() + 1; h = ys.max() + 1
    x = int(round(x - (w / 2 if center else 0))); y = int(round(y))
    H, W = img.shape[:2]
    x = int(min(max(x, 5), W - w - 5)); y = int(min(max(y, 4), H - h - 4))
    col = np.asarray(col, float)
    if box:
        bc = col * 0.65 if border is None else np.asarray(border, float)
        img[y - 4:y + h + 4, x - 4:x + w + 4] = INK
        img[y - 3:y + h + 3, x - 3:x + w + 3] = bc
        img[y - 2:y + h + 2, x - 2:x + w + 2] = hx('181425')
    else:
        for (oy, ox) in ((1, 0), (0, 1), (1, 1), (-1, 0), (0, -1), (-1, -1), (1, -1), (-1, 1)):
            Y = ys + y + oy; X = xs + x + ox; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W); img[Y[ok], X[ok]] = INK
    Y = ys + y; X = xs + x; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W)
    img[Y[ok], X[ok]] = col
    return w

def bigword(img, s, x, y, col, sc=2):
    """큰 도트 글자(11px 글꼴을 sc배): 검은 테두리 2칸."""
    ys, xs = _glyph(s, True)
    if len(xs) == 0: return
    w = (xs.max() + 1) * sc; x = int(round(x - w / 2)); y = int(round(y))
    H, W = img.shape[:2]
    for oy, ox, c_ in [(dy, dx_, INK) for dy in (-2, 0, 2, 3) for dx_ in (-2, 0, 2)] + [(0, 0, None)]:
        for a in range(sc):
            for b in range(sc):
                Y = ys * sc + y + oy + a; X = xs * sc + x + ox + b
                ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W)
                img[Y[ok], X[ok]] = INK if c_ is not None else col

def callout(img, s, tx, ty, px, py, col):
    """글 상자(tx,ty 가운데) → 점(px,py) 지시선."""
    n = int(max(abs(px - tx), abs(py - ty))) + 1
    for o, c_ in (((1, 1), INK), ((0, 0), np.asarray(col, float))):
        for i in range(n + 1):
            k = i / max(n, 1); x = int(round(tx + (px - tx) * k)) + o[0]; y = int(round(ty + (py - ty) * k)) + o[1]
            if 0 <= x < img.shape[1] and 0 <= y < img.shape[0]: img[y, x] = c_
    if 2 <= py < img.shape[0] - 3 and 2 <= px < img.shape[1] - 3:
        img[int(py) - 2:int(py) + 3, int(px) - 2:int(px) + 3] = INK
        img[int(py) - 1:int(py) + 2, int(px) - 1:int(px) + 2] = col
    ptext(img, s, tx, ty - 6, col, box=True, center=True)

def star(img, x, y, k, col=None, r0=2, r1=10):
    """박 강세 별: k 0→1(퍼지며 사라짐)."""
    col = hx('fee761') if col is None else col
    H, W = img.shape[:2]
    if not (-20 < x < W + 20 and -20 < y < H + 20): return
    r = r0 + (r1 - r0) * k
    for j, a in enumerate(np.linspace(0, 2 * math.pi, 8, endpoint=False)):
        rr = r if j % 2 == 0 else r * 0.6
        line2(img, x + 2 * math.cos(a) + 1, y + 2 * math.sin(a) + 1, x + rr * math.cos(a) + 1, y + rr * math.sin(a) + 1, INK)
        line2(img, x + 2 * math.cos(a), y + 2 * math.sin(a), x + rr * math.cos(a), y + rr * math.sin(a), col if k < 0.8 else hx('feae34'))
    if k < 0.5 and 1 <= x < W - 2 and 1 <= y < H - 2:
        img[int(y) - 1:int(y) + 2, int(x) - 1:int(x) + 2] = WHT

def rings(img, x, y, k, n=3, col=None, sy=1.0):
    """소리 물결(동심 원호)."""
    col = hx('ffffff') if col is None else col
    H, W = img.shape[:2]
    for j in range(n):
        r = 8 + 26 * ((k + j / n) % 1.0)
        fade = 1 - ((k + j / n) % 1.0)
        if fade < 0.2: continue
        cc = col if fade > 0.55 else hx('8b9bb4')
        for side in (-1, 1):
            A = np.linspace(-0.7, 0.7, 24)
            pts = [(x + side * r * math.cos(a), y + r * math.sin(a) * sy) for a in A]
            for i in range(len(pts) - 1):
                line2(img, pts[i][0], pts[i][1] + 1, pts[i + 1][0], pts[i + 1][1] + 1, INK)
                line2(img, *pts[i], *pts[i + 1], cc)

def arrow_t(img, x0, y0, x1, y1, col, head=5):
    for (o, c_) in ((1, INK), (0, col)):
        for w in (0, 1):
            line2(img, x0 + o, y0 + o + w, x1 + o, y1 + o + w, c_)
        a = math.atan2(y1 - y0, x1 - x0)
        for s in (-1, 1):
            for w in (0, 1):
                line2(img, x1 + o, y1 + o + w, x1 - head * math.cos(a + s * 0.65) + o, y1 - head * math.sin(a + s * 0.65) + o + w, c_)

def dither_mix(a, b, k):
    H, W = a.shape[:2]
    bay = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
    thr = np.tile(bay, (H // 4 + 1, W // 4 + 1))[:H, :W]
    out = a.copy(); m = thr < k; out[m] = b[m]; return out

BIG = {'0': ['111', '101', '101', '101', '111'], '1': ['010', '110', '010', '010', '111'], '2': ['111', '001', '111', '100', '111'],
       '3': ['111', '001', '111', '001', '111'], '4': ['101', '101', '111', '001', '001'], '5': ['111', '100', '111', '001', '111'],
       '6': ['111', '100', '111', '101', '111'], '7': ['111', '001', '010', '010', '010'], '8': ['111', '101', '111', '101', '111'],
       '9': ['111', '101', '111', '001', '111'], ',': ['000', '000', '000', '010', '100'], '.': ['000', '000', '000', '000', '010']}
def bigdigits(img, s, x, y, col, sc=3):
    """굵은 도트 숫자(테두리 포함). 반환: 폭."""
    cx_ = x
    for ch in s:
        g = BIG.get(ch)
        if g is None: cx_ += 2 * sc; continue
        for pass_, c_ in ((1, INK), (0, col)):
            for j, row in enumerate(g):
                for i, b in enumerate(row):
                    if b == '1':
                        if pass_: img[y + j * sc - 1:y + (j + 1) * sc + 1, cx_ + i * sc - 1:cx_ + (i + 1) * sc + 1] = c_
                        else: img[y + j * sc:y + (j + 1) * sc, cx_ + i * sc:cx_ + (i + 1) * sc] = c_
        cx_ += 4 * sc if ch not in ',.' else 3 * sc
    return cx_ - x

def trabecular(fr):
    """해면뼈 단면에 그물 무늬(월드 좌표로 고정)."""
    P = fr.P; o = fr.oid
    m = np.isin(o, [2, 5, 9, 10])
    if not m.any(): return
    x, y = P[..., 0], P[..., 1]
    n = np.sin(x * 2.3 + np.sin(y * 1.9) * 1.6) * np.sin(y * 2.1 + np.sin(x * 1.7) * 1.8)
    fr.col[m & (n > 0.72)] = hx('c28569')

def bg_dots(fr, t):
    H, W = fr.col.shape[:2]; yy, xx = np.mgrid[0:H, 0:W]; o = int(t * 12)
    m = (fr.oid == 0) & (((xx + o) % 14) == 0) & (((yy + o // 2) % 14) == 0)
    fr.col[m] = hx('262b44')

# ---------- 관절 속 점(녹은 기체·작은 거품) ----------
RNG = np.random.default_rng(17)
_SAMP = RNG.uniform([-9.0, -8.6], [9.6, 8.6], (2600, 2))
def in_fluid(x, y, dx):
    r = np.abs(y)
    inside_cap = (x > -9.0) & (x < 9.0 + dx) & (r < 8.2)
    head = np.hypot(x, y) > RC + 0.15
    shaft = ~((x < -2.5) & (r < np.interp(x, [-10, -5, -2.5], [5.4, 6.2, 6.5]) + 0.2))
    dish = np.hypot(x - dx, y) < RC + GAP0 - 0.15
    phal = (x < 6.2 + dx) | dish
    rim = ~((x > 6.0 + dx) & (r > RIM - 0.3) & (r < 7.6))
    return inside_cap & head & shaft & phal & rim

def gas_points(dx, n, seed=0, gap_only=False, shake=0.0, t=0.0):
    S = _SAMP if seed == 0 else np.random.default_rng(seed).uniform([-9.0, -8.6], [9.6, 8.6], (2600, 2))
    ok = in_fluid(S[:, 0], S[:, 1], dx)
    if gap_only: ok &= S[:, 0] > 5.0
    P = S[ok][:n].copy()
    if shake:
        P += shake * np.stack([np.sin(np.arange(len(P)) * 7.3 + t * 9), np.cos(np.arange(len(P)) * 5.1 + t * 11)], 1)
    return P

def dots(fr, P2d, col, oids=(13,), size=1):
    if len(P2d) == 0: return
    P = np.c_[P2d, np.zeros(len(P2d))]
    S, Z = fr.cam.proj(P); H, W = fr.col.shape[:2]
    xs = np.round(S[:, 0]).astype(int); ys = np.round(S[:, 1]).astype(int)
    ok = (xs >= 0) & (xs < W - size) & (ys >= 0) & (ys < H - size)
    xs, ys = xs[ok], ys[ok]
    ok2 = np.isin(fr.oid[ys, xs], oids)
    for (x, y) in zip(xs[ok2], ys[ok2]):
        fr.col[y:y + size, x:x + size] = col

def flash_oids(fr, oids, k, col=None):
    """박에 그 부품 테두리를 노랗게 번쩍."""
    if k <= 0: return
    col = hx('fee761') if col is None else col
    m = np.isin(fr.oid, oids)
    e = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
    if k > 0.35:
        g = e | np.roll(e, 1, 0) | np.roll(e, 1, 1)
        fr.col[g & m] = col
    else:
        fr.col[e] = col

# =====================================================================
# 상태: 박 시간 db(박마다 몰린 시간)에서 틈·거품
# =====================================================================
def seg_db(cx):
    return CYCLE_BEATS * cx.seg.get('slow', 1) * (cx.cyc + cx.ph)

def accent(cx, tau=0.09): return math.exp(-cx.beat_since / tau)
def eo(f, p=2.2): f = min(1.0, max(0.0, f)); return 1 - (1 - f) ** p
def ei(f, p=2.0): f = min(1.0, max(0.0, f)); return f ** p

def real_state(p):
    """실제 속도 한 동작(p 0~1): 0 뚝 → 0.45까지 잡고 있음 → 놓음 → 0.75부터 다시 당김."""
    if p < 0.45:
        return GAP1, 1.0, 0.0
    if p < 0.6:
        k = eo((p - 0.45) / 0.15)
        return GAP1 + (GAP0 - GAP1) * k, 1.0 - k, 0.0
    if p < 0.75:
        return GAP0, 0.0, 0.0
    k = ei((p - 0.75) / 0.25, 1.6)
    return GAP0 + 0.22 * k, 0.0, k

def joint(dx, bsize, wob=0.0, squeeze=0.0, grip_on=True, bub=True, fluid=True):
    ms = list(cached('back', backdrop)) + list(cached('mc', finger_static)) + finger_moving(dx) + soft(dx, fluid)
    if fluid: ms.append(flat_gap(dx))
    if bub: ms += bubble(dx, bsize, wob) + flat_bubble(dx, bsize, wob)
    return ms

def finish(fr, t):
    trabecular(fr); bg_dots(fr, t)
    return fr

# =====================================================================
# 구간별 그림
# =====================================================================
JOINT_P = (8.4, 0.0, 0.0)

def gap_inset(dx, bs, wob=0.0, size=84):
    """확대경 안: 관절 틈을 옆에서 크게(12칸/mm)."""
    key = ('ins', round(dx, 2), round(bs, 1), round(wob, 1))
    if key not in _ST:
        sh = oshot((RC + 0.7, 1.9, 0.0), 0, 0.0, 5.25)
        cam = Cam(sh[0], sh[1], fov=sh[2], W=size, H=size)
        ms = list(cached('mc', finger_static)) + finger_moving(dx) + soft(dx) + [flat_gap(dx)] + bubble(dx, bs, wob) + flat_bubble(dx, bs, wob)
        fr = render(ms, cam, M, bg=BG); trabecular(fr)
        _ST[key] = fr.col
    return _ST[key]

def mag(img, cx, cam, dx, bs, wob=0.0, at=(206, 214), r=40):
    ins = gap_inset(dx, bs, wob, 2 * r + 4).copy()
    sx, sy = P2(cam, JOINT_P)
    magnifier(img, ins, at[0], at[1], r, src_xy=(sx, sy))
    ptext(img, '틈 확대', at[0], at[1] + r + 8, WHT, box=False, center=True)

def draw_real(cx, cam=None, p=None, decor=True):
    t = cx.t
    live = p is None
    p = (cx.u / cx.seg_len) % 1.0 if live else p
    gap, bub, pull = real_state(p)
    dx = gap - GAP0
    cam = cam or Cam(*drift(SHOT['iso'], t, 0.6, 0.4)[:2], fov=SHOT['iso'][2])
    wob = math.sin(p * 60) * math.exp(-p * 9)
    fr = finish(rend(joint(dx, 3.6 * bub, wob, squeeze=1.2 * pull + (1.2 if p < 0.5 else 0)), cam), t)
    img = fr.col
    mag(img, cx, cam, dx, 3.6 * bub, round(wob, 1))
    if not decor: return img
    jx, jy = P2(cam, JOINT_P)
    bi = int(p * 4 + 1e-6) % 4
    a = accent(cx)
    if p < 0.25:     # 뚝!
        k = p / 0.25
        star(img, jx, jy, min(1, k * 1.6), r1=18)
        rings(img, jx, jy, k * 1.2, 3)
        if p < 0.2: bigword(img, '뚝!', jx + 10, jy - 58 - int(8 * (1 - k)), hx('fee761'), 3)
        if p < 0.2: star(img, 206, 214, min(1, k * 1.6), r1=22)
    elif bi == 1 or bi == 2:
        star(img, jx, jy - 4, cx.beat_since / 0.25 if cx.beat_since < 0.25 else 1.0, col=hx('ffffff'), r1=8)
    if p >= 0.72:    # 다시 당기는 화살표
        gx, gy = P2(cam, (MP0 + 30, 0, 0))
        arrow_t(img, gx - 4, gy + 14, gx + 22, gy + 26, hx('fee761'))
        if cx.beat_since < 0.25: star(img, gx + 22, gy + 26, cx.beat_since / 0.25, r1=8)
    if p >= 0.45 and p < 0.75 and cx.beat_since < 0.25:
        star(img, jx, jy - 3, cx.beat_since / 0.25, col=hx('ffffff'), r1=8)
    return img

def cam_parts(cx, db):
    # 장 시작은 자기 장면에서(이전 장면과의 이음은 코어 글라이드)
    sh = drift(SHOT['side'], cx.t, 0.2, 0.15); return camof(sh)

def draw_parts(cx):
    db = seg_db(cx)
    cam = cam_parts(cx, db)
    fr = finish(rend(joint(0.0, 0.0, grip_on=db < 0.7), cam), cx.t)
    k = max(0.0, 1 - cx.beat_since / 0.3)
    bi = min(3, int(cx.u / cx.beat + 1e-6))
    groups = [[1, 2, 3], [4, 5, 6], [3, 6], [11, 13]]
    flash_oids(fr, groups[bi], k)
    img = fr.col
    # 이름표(이미 나온 부품은 계속)
    L = []
    if bi >= 0: L.append(('손허리뼈', (-20, 1.5, 0), 40, 196))
    if bi >= 1: L.append(('첫마디뼈', (24, 1.5, 0), 218, 196))
    if bi >= 2: L.append(('연골', (7.2, 3.0, 0), 150, 176))
    if bi >= 3: L.append(('윤활액', (5.5, 7.0, 0), 210, 236)); L.append(('관절낭', (-2.0, -9.0, 0), 70, 366))
    if db >= 0.7:
        for (s, pw, tx, ty) in L:
            px, py = P2(cam, pw); callout(img, s, tx, ty, px, py, WHT)
        jx, jy = P2(cam, [(-20, 0, 0), (24, 0, 0), (7.6, 2.6, 0), (6, 7.4, 0)][bi])
        if cx.beat_since < 0.3: star(img, jx, jy, cx.beat_since / 0.3, r1=10)
    cx.tag_xy = (8, 380)
    return img

def gauge(img, x, y, val, k):
    """압력계: val 1(보통) → 0(낮음)."""
    r = 17
    img[y - r - 3:y + 8, x - r - 3:x + r + 4] = INK
    img[y - r - 2:y + 7, x - r - 2:x + r + 3] = hx('3a4466')
    img[y - r:y + 5, x - r:x + r + 1] = hx('181425')
    for j in range(9):
        a = math.pi + j * math.pi / 8
        c_ = hx('e43b44') if j < 3 else hx('c0cbdc')
        line2(img, x + (r - 4) * math.cos(a), y + (r - 4) * math.sin(a), x + (r - 1) * math.cos(a), y + (r - 1) * math.sin(a), c_)
    a = math.pi + val * math.pi
    for o, c_ in ((1, INK), (0, hx('fee761') if k > 0.4 else WHT)):
        line2(img, x + o, y + o, x + (r - 3) * math.cos(a) + o, y + (r - 3) * math.sin(a) + o, c_)
    img[y - 1:y + 2, x - 1:x + 2] = hx('e43b44')
    ptext(img, '압력', x, y + 12, WHT, box=False, center=True)

def gap_ruler(img, cam, gap, dx, y_w=-2.0, col=None):
    col = hx('2ce8f5') if col is None else col
    x0, y0 = P2(cam, (RC, y_w, 0)); x1, y1 = P2(cam, (RC + gap, y_w, 0))
    yy = int(round(y0)) + 0
    for x in (x0, x1):
        line2(img, x, yy - 5, x, yy + 5, INK); line2(img, x - 1, yy - 5, x - 1, yy + 5, col)
    return x0, x1, yy

def draw_pull(cx):
    db = seg_db(cx); t = cx.t
    cam = camof(drift(SHOT['gap'], t, 0.08, 0.06))   # 장 시작 당김 제거(코어 글라이드가 이음)
    f = db / 8.0
    gap = GAP0 + 0.28 * ei(f, 1.3)            # 연골끼리 버팀: 조금만 벌어짐
    dx = gap - GAP0
    fr = finish(rend(joint(dx, 0.0), cam), t)
    a = accent(cx)
    # 녹은 기체: 압력이 내려갈수록 더 많이·크게 떨림
    n = int(60 + 120 * f)
    P = gas_points(dx, n, shake=0.06 + 0.25 * f, t=t)
    dots(fr, P, hx('ffffff'), size=1 if f < 0.5 else 2)
    img = fr.col
    # 버티는 연골: 틈을 가로지르는 짧은 줄(박마다 팽팽)
    for yw in np.linspace(-4.5, 4.5, 7):
        xa, ya = P2(cam, (math.sqrt(RC ** 2 - yw ** 2) - 0.05, yw, 0)); xb, yb = P2(cam, (dx + math.sqrt((RC + GAP0) ** 2 - yw ** 2) + 0.05, yw, 0))
        c_ = hx('fee761') if a > 0.3 else hx('feae34')
        line2(img, xa, ya, xb, yb, c_)
    # 당기는 화살표(오른쪽), 박마다 한 칸씩 길어짐
    bx, by = P2(cam, (14.0, 0.0, 0.0))
    L = 14 + 3 * min(7, int(db + 1e-6))
    arrow_t(img, bx, by, bx + L, by, hx('fee761'))
    if cx.beat_since < 0.25: star(img, bx + L, by, cx.beat_since / 0.25, r1=9)
    gauge(img, 228, 196, 1.0 - 0.85 * min(1.0, (int(db + 1e-6) + eo(db % 1, 4)) / 8.0), a)
    cx.tag_xy = (8, 380)
    return img

def cam_crack(cx, db):
    if db < 4.0:
        sh = SHOT['gap']
        sx = 0.9 * accent(cx, 0.06) * math.sin(cx.t * 90)   # 뚝 순간 화면 떨림
        e, tg, fv = drift(sh, cx.t, 0.06, 0.05)
        return Cam(np.asarray(e) + (sx, 0, 0), np.asarray(tg) + (sx, 0, 0), fov=fv)
    ub = cx.u / cx.beat   # 카메라는 박 강세로 휘지 않은 시간으로(부드럽게)
    if ub < 6.0: return blend(drift(SHOT['gap'], cx.t, 0.06, 0.05), drift(SHOT['gapz'], cx.t, 0.05, 0.04), (ub - 4.0) / 2.0)   # 4→6박 smoothstep(cam_blend 안 ease)
    return camof(drift(SHOT['gapz'], cx.t, 0.05, 0.04))

def crack_state(db):
    """느린 화면(1/308 속도): db 0~4 = 실제 10ms. 0박에 틈이 확 벌어지고, 거품이 1박 안에 커짐."""
    if db < 0.0: return GAP0 + 0.28, 0.0
    g = GAP0 + 0.28 + (GAP1 - GAP0 - 0.28) * eo(db / 0.6, 3)
    b = 3.6 * eo(db / 1.4, 2.4)
    return g, b

def draw_crack(cx):
    db = seg_db(cx); t = cx.t
    cam = cam_crack(cx, db)
    gap, bs = crack_state(db)
    dx = gap - GAP0
    wob = math.sin(db * 9) * math.exp(-db * 0.8)
    fr = finish(rend(joint(dx, bs, wob), cam), t)
    # 기체가 거품 쪽으로 빨려 들어감
    P = gas_points(dx, int(max(20, 170 - 40 * db)), shake=0.05, t=t)
    if len(P):
        tgt = np.array([RC + gap / 2, 0.0])
        pull = min(1.0, db / 3.0)
        d = tgt - P; dist = np.linalg.norm(d, axis=1, keepdims=True) + 1e-6
        P = P + d / dist * np.minimum(dist, pull * 3.0)
        P = P[in_fluid(P[:, 0], P[:, 1], dx)]
    dots(fr, P, hx('ffffff'), size=2)
    img = fr.col
    jx, jy = P2(cam, (RC + gap / 2, 0.0, 0))
    a = accent(cx)
    bi = int(cx.u / cx.beat + 1e-6)
    if db < 4.0:
        k = (db % 1.0)
        rings(img, jx, jy, db * 0.5, 3)
        star(img, jx, jy - 2, min(1.0, cx.beat_since / 0.3), r1=16 if bi == 0 else 10)
        if bi == 0 and cx.beat_since < 0.4:
            bigword(img, '뚝!', jx + 56, jy - 70 + int(10 * cx.beat_since), hx('fee761'), 3)
        # 경과 시간(실제)
        ms_ = min(10.0, db * 2.5)
        w = bigdigits(img, f'{ms_:.1f}'.replace('10.0', '10'), 168, 166, hx('ffffff'), 3)
        ptext(img, 'ms', 168 + w + 4, 170, hx('2ce8f5'), box=False)
        ptext(img, '실제 시간', 196, 190, hx('8b9bb4'), box=False, center=True, bold=False)
    else:
        # 틈 자: 0.9 → 1.9mm 비교
        x0, x1, yy = gap_ruler(img, cam, gap, dx, y_w=-5.6)
        ptext(img, '1.9mm', (x0 + x1) / 2, yy + 10, hx('2ce8f5'), box=True, center=True)
        rx0, ry = P2(cam, (RC, 5.6, 0)); rx1, _ = P2(cam, (RC + GAP0, 5.6, 0))
        yy2 = int(ry)
        for x in (rx0, rx1): line2(img, x, yy2 - 5, x, yy2 + 5, INK); line2(img, x - 1, yy2 - 5, x - 1, yy2 + 5, hx('8b9bb4'))
        ptext(img, '전 0.9mm', (rx0 + rx1) / 2, yy2 - 22, hx('c0cbdc'), box=True, center=True)
        if cx.beat_since < 0.3:
            star(img, x1, yy, cx.beat_since / 0.3, r1=10)
        # 거품 반짝(박마다 하이라이트가 돈다)
        hx_, hy_ = P2(cam, (RC + 0.4, 1.6 + 0.5 * math.sin(bi), 0))
        img[int(hy_):int(hy_) + 2, int(hx_):int(hx_) + 3] = WHT
    cx.tag_xy = (8, 380)
    return img

def mri_thumb(dx, bs, size=34):
    key = ('thumb', round(dx, 2), round(bs, 2))
    if key not in _ST:
        sh = oshot((RC + 0.9, 0.0, 0.0), 0, 0.0, 17.0 * 34 / size)
        cam = Cam(sh[0], sh[1], fov=sh[2], W=size, H=size)
        ms = list(cached('mc', finger_static)) + finger_moving(dx) + soft(dx) + [flat_gap(dx)] + bubble(dx, bs) + flat_bubble(dx, bs)
        _ST[key] = render(ms, cam, MRI, bg=hx('181425'), outline_all=False).col
    return _ST[key]

MRI_SEQ = [(GAP0 + 0.25, 0.0), (GAP1, 3.4), (GAP1, 3.4), (GAP1, 3.3), (GAP1, 3.3), (GAP1, 3.2), (GAP1, 3.2), (GAP1, 3.1)]
def draw_twist(cx):
    """실시간 MRI 화면(흑백): 박마다 한 장씩 찍힘(셔터). 1장 = 0.31초. 2번째 장에 뚝 + 거품, 그 뒤에도 거품이 남아 있음."""
    db = seg_db(cx); t = cx.t
    bi = min(7, int(db + 1e-6))
    gap, bs = MRI_SEQ[bi]
    dx = gap - GAP0
    cam = camof(drift(SHOT['mri'], t, 0.12, 0.08))
    ms = list(cached('mc', finger_static)) + finger_moving(dx) + soft(dx) + [flat_gap(dx)] + bubble(dx, bs) + flat_bubble(dx, bs)
    fr = render(ms, cam, MRI, bg=hx('181425'))
    img = fr.col
    H, W = img.shape[:2]
    # MRI 느낌: 가는 가로줄 + 테두리 눈금
    img[::3] = img[::3] * 0.86
    k = cx.beat_since / cx.beat
    yscan = int(150 + 260 * eo(k, 2))
    if k < 0.9: img[yscan:yscan + 2, :] = np.minimum(255, img[yscan:yscan + 2, :] * 0.6 + hx('2ce8f5') * 0.6)
    for x in range(8, W - 8, 12): img[152:156, x] = hx('5a6988'); img[410:414, x] = hx('5a6988')
    ptext(img, 'MRI', 14, 160, hx('2ce8f5'), box=False)
    ptext(img, '실시간', 14, 175, hx('8b9bb4'), box=False, bold=False)
    # 필름 띠: 지금까지 찍힌 장들
    X0, Y0, S = 64, 158, 34
    for j in range(min(bi + 1, 5)):
        jj = max(0, bi - 4) + j
        g, b = MRI_SEQ[jj]
        th = mri_thumb(g - GAP0, b, S)
        x = X0 + j * (S + 6)
        img[Y0 - 2:Y0 + S + 2, x - 2:x + S + 2] = hx('fee761') if jj == bi else hx('5a6988')
        img[Y0:Y0 + S, x:x + S] = th
        ptext(img, f'{jj + 1}', x + S - 6, Y0 + S - 9, hx('ffffff'), box=False, bold=False)
    if cx.beat_since < 0.08:     # 셔터
        img[150:420] = np.minimum(255, img[150:420] + 60)
    jx, jy = P2(cam, (RC + gap / 2, 0.0, 0))
    if bi >= 1:
        callout(img, '거품 그대로' if bi >= 2 else '거품!', jx - 70, jy + 92, jx - 2, jy + 12, hx('fee761'))
        if bi == 1 and cx.beat_since < 0.4:
            bigword(img, '뚝!', jx + 50, jy - 66 + int(10 * cx.beat_since), hx('fee761'), 3)
            rings(img, jx, jy, cx.beat_since / 0.5, 2)
    else:
        callout(img, '아직 없음', jx - 70, jy + 92, jx - 2, jy + 12, hx('c0cbdc'))
    if cx.beat_since < 0.25:
        star(img, jx, jy, cx.beat_since / 0.25, r1=12)
    cx.tag_xy = (8, 384)
    return img

def draw_wait(cx):
    db = seg_db(cx); t = cx.t
    cam = camof(drift(SHOT['gap'], t, 0.08, 0.06))   # 장 시작 당김 제거(코어 글라이드가 이음)
    bi = min(3, int(db + 1e-6))
    fr = finish(rend(joint(0.0, 0.0, grip_on=False), cam), t)
    # 작은 거품들이 박마다 줄어듦(다시 녹음)
    left = [1.0, 0.55, 0.25, 0.08][bi] * (1 - 0.3 * eo(db % 1, 3))
    P = gas_points(0.0, int(140 * left) + 3, seed=5, gap_only=False, shake=0.03, t=t)
    dots(fr, P, hx('2ce8f5'), size=2)
    img = fr.col
    # 시계: 0 → 5 → 10 → 20분
    mins = ['0', '5', '10', '20'][bi]
    X, Y = 176, 168
    img[Y - 6:Y + 30, X - 8:X + 84] = INK; img[Y - 5:Y + 29, X - 7:X + 83] = hx('265c42'); img[Y - 3:Y + 27, X - 5:X + 81] = hx('181425')
    w = bigdigits(img, mins, X, Y, hx('63c74d') if bi < 3 else hx('fee761'), 4)
    ptext(img, '분', X + w + 4, Y + 8, WHT, box=False)
    # 시계 바늘(작은 원)
    cxp, cyp = X + 66, Y + 12
    circle2(img, cxp, cyp, 8, hx('c0cbdc'))
    a = -math.pi / 2 + (bi + eo(db % 1, 4)) * math.pi / 2
    line2(img, cxp, cyp, cxp + 7 * math.cos(a), cyp + 7 * math.sin(a), hx('fee761'))
    if cx.beat_since < 0.25: star(img, X + w // 2, Y - 2, cx.beat_since / 0.25, r1=9)
    cx.tag_xy = (8, 380)
    return img

def two_fingers(cam, dxL, bL, t, okk):
    sh = 17.0
    ms = list(cached('back', backdrop))
    for sgn, dx, bsz in ((1, dxL, bL), (-1, 0.0, 0.0)):
        part = list(cached('mc', finger_static)) + finger_moving(dx) + soft(dx) + bubble(dx, bsz)
        ms += [m.xf(T(0, sgn * sh, 0)) for m in part]
    fr = finish(rend(ms, cam), t)
    if okk > 0:
        P = np.array([[RC + 0.4, sh + 2.5], [RC + 0.4, -sh + 2.5]])
    return fr

def draw_myth(cx):
    db = seg_db(cx); t = cx.t
    bi = min(7, int(db + 1e-6))
    if db < 4.0:
        cam = camof(drift(SHOT['two'], t, 0.4, 0.3))   # 장 시작 당김 제거(코어 글라이드가 이음)
        k = db % 1.0
        g, b, _ = real_state(min(0.99, k * 0.9)) if bi < 2 else (GAP0, 0.0, 0.0)
        fr = two_fingers(cam, g - GAP0, 3.4 * b, t, 0)
        img = fr.col
        jL = P2(cam, (RC + 0.5, 17.0, 0)); jR = P2(cam, (RC + 0.5, -17.0, 0))
        ptext(img, '왼손', 30, jL[1] - 34, hx('fee761'))
        ptext(img, '오른손', 30, jR[1] - 34, hx('c0cbdc'))
        if bi < 2:
            if cx.beat_since < 0.3:
                star(img, jL[0], jL[1], cx.beat_since / 0.3, r1=12); rings(img, jL[0], jL[1], cx.beat_since / 0.6, 2)
            cnt = ['50년', '하루 2번'][bi]
            ptext(img, cnt, 200, jL[1] - 34, WHT)
            ptext(img, '0번', 200, jR[1] - 34, hx('8b9bb4'))
        else:
            w = bigdigits(img, '36,500', 150, int(jL[1]) - 42, hx('fee761'), 3)
            ptext(img, '번', 150 + w + 3, int(jL[1]) - 38, WHT, box=False)
            for j, (jx, jy) in enumerate((jL, jR)):
                if bi >= 2 + j:
                    x0, y0 = int(jx) + 30, int(jy) + 8
                    img[y0 - 9:y0 + 10, x0 - 9:x0 + 10] = INK; img[y0 - 8:y0 + 9, x0 - 8:x0 + 9] = hx('3e8948')
                    for o in (0, 1):
                        line2(img, x0 - 5, y0 + o, x0 - 1, y0 + 4 + o, WHT); line2(img, x0 - 1, y0 + 4 + o, x0 + 5, y0 - 4 + o, WHT)
                    ptext(img, '관절염 없음', x0 + 52, y0 - 4, hx('63c74d'), box=True, center=True)
                    if bi == 2 + j and cx.beat_since < 0.3: star(img, x0, y0, cx.beat_since / 0.3, r1=12)
        cx.tag_xy = (8, 382)
        return img
    # 마무리: 처음 장면(iso)으로 돌아가며 정리 문장
    k = min(1.0, max(0.0, cx.u / cx.beat - 4.0) / 2.0)   # 4→6박(약 1.5초) smoothstep(cam_blend 안 ease)
    cam = blend_free(drift(SHOT['two'], t, 0.4, 0.3), drift(SHOT['iso'], t, 0.6, 0.4), k) if 0 < k < 1 else camof(drift(SHOT['two' if k <= 0 else 'iso'], t, 0.4 if k <= 0 else 0.6, 0.3 if k <= 0 else 0.4))
    p = 0.0 + 0.24 * min(1.0, (db - 4.0) / 4.0)
    if k >= 1: img = draw_real(cx, cam=cam, p=0.3, decor=False)
    elif k > 0.55:   # 두 손가락 → 한 관절: 이동 뒷부분에 도트 디더로 바꿈(한 번에 바뀌지 않게)
        img = dither_mix(two_fingers(cam, 0.0, 0.0, t, 0).col, np.asarray(draw_real(cx, cam=cam, p=0.3, decor=False), float), ease((k - 0.55) / 0.45))
    else: img = two_fingers(cam, 0.0, 0.0, t, 0).col
    jx, jy = P2(cam, JOINT_P)
    if k < 1 and cx.beat_since < 0.3: star(img, jx, jy, cx.beat_since / 0.3, r1=12)
    if k >= 1:
        # 박마다 거품이 '퐁' 반짝 + 이름표
        if cx.beat_since < 0.3: star(img, jx, jy, cx.beat_since / 0.3, r1=12)
        callout(img, '거품', jx - 60, jy + 56, jx, jy, hx('fee761'))
    cx.tag_xy = None
    return img

def draw_end(cx):
    """마지막 마디: 처음 장면에서 쉬는 손가락(가운데 아래 구독 판 뒤), 박마다 작은 반짝."""
    cam = Cam(*drift(SHOT['iso'], cx.t, 0.6, 0.4)[:2], fov=SHOT['iso'][2])
    img = draw_real(cx, cam=cam, p=0.65, decor=False)
    if cx.beat_since < 0.25:
        jx, jy = P2(cam, JOINT_P)
        star(img, jx, jy - 6, cx.beat_since / 0.25, r1=8)
    cx.tag_xy = None
    return img

DRAW = {'real': draw_real, 'parts': draw_parts, 'pull': draw_pull, 'crack': draw_crack, 'twist': draw_twist,
        'wait': draw_wait, 'myth': draw_myth, 'end': draw_end}

def draw3(cx):
    return DRAW[cx.seg['id']](cx)
