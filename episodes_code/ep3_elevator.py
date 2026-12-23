"""엘리베이터 편(2세대, 3D 도트). 원리 #36 · 도시 속. 단위 1 = 1mm. 승강로 옆 절개도(가까운 쪽 절반을 잘라냄).
실제 비율 근거(예시 건물: 3개 층, 층 높이 3,000mm)
  정원 1,000kg(13명, 1명 75kg: EN 81-20 표 6), 카 안쪽 1,100 x 2,100 x 높이 2,200mm(1,000kg 카 바닥 넓이 2.40m² 이하)
  속도 1.0m/s(저층 승객용에 흔한 값, 예시), 1:1 로핑, 꼭대기 기계실 + 권상기(트랙션 도르래) + 반사 도르래(deflector)
  로프 지름 12mm, 도르래 지름 480mm(로프 지름의 40배 — 유럽 규정의 최소 비율, 그림 가정), 로프 6가닥(보통 4~8가닥)
  균형추 = 카 무게 + 정원의 40~50%(TK Elevator, Wikipedia). 카 무게 1,200kg은 가정 → 추 = 1,200 + 0.45 x 1,000 = 1,650kg
  피트 깊이 1,500mm, 꼭대기층 위 여유(오버헤드) 3,800mm, 기계실 높이 2,600mm(예시)
박: beats/s-elevator 72bpm 12마디(박 0.833초, 원래 100bpm을 느리게). CYCLE_BEATS=4, 모든 구간 slow=1 → 한 사이클 = 한 마디(SFX 위상 0, .25, .5, .75 = 1~4박).
움직임은 상태 없이 시간(박에 맞춰 당긴 시간)으로 계산: 카 높이 yc → 추 높이 6,600 - yc, 로프 길이 일정."""
import numpy as np, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import *
from PIL import Image, ImageDraw, ImageFont

ENGINE3 = True
SCENE_Y = 120
LOOP_MODE = 'rewind'          # 첫 구간은 카가 한 방향으로 올라가는 장면 → 끝 1박은 되감기로 첫 장면에 이어짐
NEXT_TEXT = '다음 원리: 에니그마는 어떻게 암호를 만들었을까?'
V_REAL = 1000.0               # mm/s (1.0 m/s)
CYCLE_BEATS = 4
BPM = 72.0                    # beats/s-elevator
BEAT = 60 / BPM
REAL_PERIOD = CYCLE_BEATS * BEAT   # 한 사이클 = 한 마디(3.33초) 동안 실제 속도로 3.33m (카 움직임은 실제 초로 계산)
TW_Y0, TW_Y1 = 600.0, 6000.0  # 반전 구간: 1층 위 0.6m → 3층, 5.4m를 1m/s로(5.4초), 남은 시간은 3층에 멈춤

TC = {'rope': (200, 130, 30), 'sheave': (196, 80, 40), 'tr': (190, 60, 50), 'cw': (40, 110, 200), 'buf': (170, 140, 20),
      'bal': (60, 140, 80), 'ropes': (150, 110, 40), 'over': (200, 40, 60), 'gov': (130, 70, 180), 'gear': (200, 60, 60),
      'brake': (200, 50, 60)}
SEGMENTS = [
    dict(id='real', bars=1, slow=1, label='실제 속도', sub='1m/s · 정원 13명(1,000kg)',
         caps=[(0, '엘리베이터', '왜 안 무겁지?', 'It lifts 1,000 kg. Why so easy?')]),
    dict(id='rope', bars=2, slow=1, label='1/4 속도', sub='승강로 절개도 · 층 높이 3m',
         caps=[(0, '차와 추가', '같은 로프 양끝에', 'Car and weight share the ropes'),
               (4, '꼭대기 모터가', '도르래를 돌린다', 'A motor turns the sheave on top')],
         tags=[(0, 4, '메인 로프|HOIST ROPES', TC['rope']), (4, 8, '구동 도르래|TRACTION SHEAVE', TC['sheave'])]),
    dict(id='traction', bars=1, slow=1, label='1/4 속도', sub='도르래 지름 480mm · 로프 6가닥',
         caps=[(0, '로프를 감지 않고', '마찰로 끌어올린다', 'Not wound up: friction pulls'),
               (2, '홈에 꽉 낀 로프', '미끄러지지 않는다', 'Grooves grip the ropes')],
         tags=[(0, 4, '트랙션(마찰)|TRACTION', TC['tr'])]),
    dict(id='twist', bars=2, slow=1, label='평균 1m/s', sub='승강로 전체 · 3개 층',
         caps=[(0, '반전! 내가 오르면', '추는 내려간다', 'Twist: you go up, it goes down'),
               (4, '추 = 엘리베이터 +', '정원의 40~50%', 'Weight = car + 40-50% of load')],
         tags=[(0, 4, '균형추|COUNTERWEIGHT', TC['cw']), (4, 8, '차 + 40~50%|CAR + 40-50%', TC['cw'])]),
    dict(id='balance', bars=2, slow=1, label='멈춤 · 타는 중', sub='차 1,200kg 가정 · 1명 75kg',
         caps=[(0, '모터는 무게 차이만', '들면 된다', 'The motor lifts only the difference'),
               (6, '꽉 차도 차이는', '550kg뿐!', 'Full car: just 550 kg to lift')],
         tags=[(0, 8, '무게 차이|IMBALANCE', TC['bal'])]),
    dict(id='ropes', bars=1, slow=1, label='1/4 속도', sub='카 위 · 로프 고정부',
         caps=[(0, '로프는 보통 4~8가닥', '한 가닥도 차를 버텨', '4-8 ropes; one can hold the car')],
         tags=[(0, 4, '로프 6가닥(그림)|6 ROPES', TC['ropes'])]),
    dict(id='gear', bars=1, slow=1, label='과속 상황(연출)', sub='카 아래 · 가이드 레일',
         caps=[(0, '너무 빨라지면', '쐐기가 레일을 꽉!', 'Overspeed: wedges grip the rails')],
         tags=[(0, 1, '과속|OVERSPEED', TC['over']), (1, 2, '조속기|GOVERNOR', TC['gov']), (2, 4, '비상정지장치|SAFETY GEAR', TC['gear'])]),
    dict(id='brake', bars=1, slow=1, label='정전', sub='기계실 · 권상기 브레이크',
         caps=[(0, '정전되면 스프링이', '브레이크를 꽉', 'Power off: springs clamp the brake'),
               (2, '정전돼도 브레이크가', '차를 꽉 잡는다', 'Power off: the brake holds the car')],
         tags=[(0, 2, '기계 브레이크|BRAKE', TC['brake'])]),
    dict(id='end', bars=1, slow=1, label='실제 속도', sub='엘리베이터 · 균형추'),
]
BARS_BEFORE = {}
_b = 0
for _s in SEGMENTS:
    BARS_BEFORE[_s['id']] = _b; _b += _s['bars']
assert _b == 12
# 이 편만의 소리: 모터 '웅'(buzz) + 층 지나가는 '틱' + 사람 타는 '딸깍' + 쐐기 '쾅'
SFX = {
    'real': [(0.0, 'buzz', 0.55), (0.25, 'tick', 0.45), (0.5, 'buzz', 0.4), (0.75, 'tick', 0.45)],
    'rope': [(0.0, 'whoosh', 0.45), (0.25, 'tick', 0.45), (0.5, 'buzz', 0.5), (0.75, 'tick', 0.45)],
    'traction': [(0.0, 'hiss', 0.4), (0.25, 'click', 0.55), (0.5, 'hiss', 0.4), (0.75, 'click', 0.55)],
    'twist': [(0.0, 'clunk', 0.6), (0.25, 'tick', 0.5), (0.5, 'whoosh', 0.45), (0.75, 'tick', 0.5)],
    'balance': [(0.0, 'click', 0.7), (0.25, 'click', 0.6), (0.5, 'click', 0.7), (0.75, 'click', 0.6)],
    'ropes': [(0.0, 'tick', 0.6), (0.25, 'tick', 0.6), (0.5, 'tick', 0.6), (0.75, 'clunk', 0.55)],
    'gear': [(0.0, 'whoosh', 0.6), (0.25, 'clunk', 0.75), (0.5, 'hit', 0.85), (0.75, 'tick', 0.4)],
    'brake': [(0.0, 'buzz', 0.5), (0.25, 'clunk', 0.85), (0.5, 'whoosh', 0.4), (0.75, 'tick', 0.45)],
    'end': [(0.0, 'buzz', 0.3), (0.5, 'tick', 0.3)],
}

# =====================================================================
# 재료(Endesga 32 색과 맞춤)
# =====================================================================
M = dict(MATS)
M.update({
    'conc':  ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),
    'cutf':  ramp('3e2731', '5a3a3a', '733e39', 'b86f50', 'e4a672', 'ead4aa'),
    'shaftw': ramp('0e1022', '141832', '1c2240', '262b44', '3a4466', '5a6988'),
    'rail':  ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),
    'carw':  ramp('262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff'),
    'carf':  ramp('3e2731', '733e39', 'b86f50', 'c28569', 'e4a672', 'ead4aa'),
    'sling': ramp('3e2731', '733e39', 'be4a2f', 'f77622', 'feae34', 'fee761'),
    'cwm':   ramp('0a1636', '124e89', '2f6db8', '0099db', '86c8f0', 'ffffff'),
    'cwf':   ramp('124e89', '2f6db8', '0099db', '2ce8f5', '86c8f0', 'ffffff'),
    'gearm': ramp('181425', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff'),
    'motor': ramp('0a1636', '124e89', '2f6db8', '0099db', '86c8f0', 'ffffff'),
    'brk':   ramp('3e2731', 'a22633', 'e43b44', 'f77622', 'feae34', 'fee761'),
    'rope':  ramp('3e2731', '733e39', 'be8a3a', 'feae34', 'fee761', 'ffffff'),
    'ropeg': ramp('181425', '181425', '262b44', '3a4466', '5a6988', '8b9bb4'),
    'hot':   ramp('733e39', 'be4a2f', 'f77622', 'feae34', 'fee761', 'ffffff'),
    'buf':   ramp('3e2731', '733e39', 'be4a2f', 'feae34', 'fee761', 'ffffff'),
    'hl':    ramp('3e2731', 'a22633', 'e43b44', 'f77622', 'feae34', 'fee761'),
    'cab':   ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),
    'skin':  ramp('3e2731', '733e39', 'b86f50', 'c28569', 'e8b796', 'ead4aa'),
    'p1':    ramp('3e2731', 'a22633', 'e43b44', 'f6757a', 'f6757a', 'ffffff'),
    'p2':    ramp('124e89', '124e89', '0099db', '2ce8f5', '86c8f0', 'ffffff'),
    'p3':    ramp('265c42', '3e8948', '63c74d', 'a8f0a0', 'a8f0a0', 'ffffff'),
    'p4':    ramp('68386c', '68386c', 'b55088', 'f6757a', 'e8b796', 'ffffff'),
    'p5':    ramp('733e39', 'be4a2f', 'f77622', 'feae34', 'fee761', 'ffffff'),
    'pants': ramp('181425', '181425', '262b44', '3a4466', '5a6988', '8b9bb4'),
    'wedge': ramp('3e2731', 'a22633', 'e43b44', 'f77622', 'feae34', 'fee761'),
    'lamp':  ramp('3a2804', '6e4c08', 'feae34', 'fee761', 'fff4b0', 'ffffff'),
})
M['_shiny'] = set(MATS['_shiny']) | {'gearm', 'carw', 'rope', 'rail', 'hot'}

# =====================================================================
# 치수(mm)
# =====================================================================
FLOORS = [0.0, 3000.0, 6000.0]
PIT = -1500.0
SH_TOP = 9800.0                 # 승강로 천장(기계실 바닥 밑면)
MR_F = 10000.0                  # 기계실 바닥
MR_TOP = 12600.0
SX0, SX1, SZ0, SZ1 = -1050.0, 1050.0, -1300.0, 1300.0
WT = 200.0
XC = -250.0                     # 카 가운데 x
CW_, CD_, CH_ = 1100.0, 2100.0, 2200.0   # 카 안쪽 폭·깊이·높이
HITCH = 2550.0                  # 카 바닥에서 로프 고정부(크로스헤드 위)까지
CW_X, CW_T, CW_W, CW_H = 760.0, 200.0, 900.0, 2400.0
R_TS = 240.0; TS = np.array([XC + R_TS, 10800.0])     # 구동 도르래(로프가 카 쪽으로 똑바로 내려가게)
R_DF = 200.0; DF = np.array([CW_X - R_DF, 9550.0])    # 반사 도르래(로프가 추 쪽으로 똑바로)
RAIL_L, RAIL_R = XC - 725.0, XC + 725.0
RZ = [-125.0 + 50.0 * i for i in range(6)]
RROPE = 6.0
CAR_KG, LOAD_KG = 1200.0, 1000.0
CW_KG = CAR_KG + 0.45 * LOAD_KG                      # 1,650kg
def cw_bottom(yc): return 6600.0 - yc
GOV = np.array([XC - 655.0, 10350.0])                # 조속기 도르래(축은 x 방향), 로프 두 가닥 z=-560, -260
GOV_Z = (-560.0, -260.0)

def _tangent():
    d = DF - TS; L = np.linalg.norm(d); phi = math.atan2(d[1], d[0]); beta = math.acos((R_TS - R_DF) / L)
    a = phi + beta
    return a, TS + R_TS * np.array([math.cos(a), math.sin(a)]), DF + R_DF * np.array([math.cos(a), math.sin(a)])
A_T, P_T1, P_T2 = _tangent()
WRAP_DEG = math.degrees(math.pi - A_T)

def rope_path(yc, step=40.0):
    """카 고정부 → 구동 도르래 위 → 반사 도르래 → 추 고정부. (N,2) 점과 누적 길이."""
    pts = []
    y0 = yc + HITCH
    for y in np.arange(y0, TS[1], step): pts.append((XC, y))
    for a in np.linspace(math.pi, A_T, 22): pts.append(tuple(TS + R_TS * np.array([math.cos(a), math.sin(a)])))
    n = max(2, int(np.linalg.norm(P_T2 - P_T1) / step))
    for k in range(1, n): pts.append(tuple(P_T1 + (P_T2 - P_T1) * k / n))
    for a in np.linspace(A_T, 0, 6): pts.append(tuple(DF + R_DF * np.array([math.cos(a), math.sin(a)])))
    yb = cw_bottom(yc) + CW_H + 150
    for y in np.arange(DF[1] - step, yb, -step): pts.append((CW_X, y))
    pts.append((CW_X, yb))
    P = np.array(pts); S = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    return P, S

# =====================================================================
# 도형 도구
# =====================================================================
def strip(pts, half_t, z0, z1, mat, **kw):
    pts = np.asarray(pts, float)
    d = np.gradient(pts, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    normal = np.stack([-d[:, 1], d[:, 0]], 1)
    a = pts + half_t * normal; b = pts - half_t * normal
    n = len(pts); V = []
    for (q, z) in ((a, z0), (a, z1), (b, z1), (b, z0)): V.append(np.c_[q, np.full(n, z)])
    V = np.vstack(V); F = []
    for i in range(n - 1):
        for r in range(4):
            r2 = (r + 1) % 4
            p, q_, w, v = r * n + i, r * n + i + 1, r2 * n + i + 1, r2 * n + i
            F += [(p, q_, w), (p, w, v)]
    for i in (0, n - 1):
        F += [(i, n + i, 2 * n + i), (i, 2 * n + i, 3 * n + i)]
    return Mesh(V, F, mat, **kw)

def zcyl(r, z0, z1, n, mat, **kw):
    """z축 원기둥(z0~z1)."""
    return cyl(r, z1 - z0, n, mat, y0=z0, **kw).xf(Rx(math.pi / 2))

def xcyl(r, x0, x1, n, mat, **kw):
    return cyl(r, x1 - x0, n, mat, y0=x0, **kw).xf(Rz(-math.pi / 2))

def bx(x0, x1, y0, y1, z0, z1, mat, **kw):
    return box(x1 - x0, y1 - y0, z1 - z0, mat, **kw).xf(T((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))

def ang_pat(c, theta, n=8, w=0.16, lo=-2):
    """회전 표시 무늬: (cx, cy) 둘레 각도 줄무늬가 theta만큼 돌아감."""
    def f(Pw):
        a = np.arctan2(Pw[:, 1] - c[1], Pw[:, 0] - c[0]) - theta
        return np.where(((a / (2 * math.pi) * n) % 1) < w, lo, 0)
    return f

def sheave_mesh(R, zlist, mat, c, theta, hw=26.0, depth=12.0, oid=None):
    """홈 파인 도르래(z축). zlist = 홈 가운데 z들."""
    z0, z1 = min(zlist) - hw - 10, max(zlist) + hw + 10
    prof = [(R * 0.25, z0), (R, z0)]
    for z in zlist:
        prof += [(R, z - hw * 0.6), (R - depth, z - hw * 0.25), (R - depth, z + hw * 0.25), (R, z + hw * 0.6)]
    prof += [(R, z1), (R * 0.25, z1)]
    m = lathe(prof, 32, mat, oid=oid, pattern=ang_pat(c, theta, 6, 0.12)).xf(Rx(math.pi / 2))
    return m.xf(T(c[0], c[1], 0))

_CACHE = {}
def cached(key, fn):
    if key not in _CACHE: _CACHE[key] = fn()
    return _CACHE[key]

CLIP = [((0, 0, 1), 0.0)]

# =====================================================================
# 고정 부품: 건물·승강로·레일·기계실·피트
# =====================================================================
def statics(mode):
    ms = []
    cl = CLIP
    def slabp(Pw):
        return np.where(np.abs(((Pw[:, 0] / 600) + 0.5) % 1 - 0.5) < 0.03, -1, 0)
    def wallp(Pw):
        gx = np.abs(((Pw[:, 0] / 1200) + 0.5) % 1 - 0.5) < 0.012
        gy = np.abs(((Pw[:, 1] / 600) + 0.5) % 1 - 0.5) < 0.02
        return np.where(gx | gy, -1, 0)
    # 건물 뒤 바깥벽 + 층마다 창(밤 도시)
    ms.append(bx(-9000, 9000, PIT - 300, MR_TOP + 200, -4300, -4000, 'wall', pattern=wallp, outline=False, oid=100))
    for i, fy in enumerate(FLOORS):
        for k, x in enumerate((-4200, -2600, 2600, 4200)):
            ms.append(bx(x - 600, x + 600, fy + 900, fy + 2300, -4000, -3990, 'win', emit=True, pattern=lambda Pw: city(Pw / 700.0), outline=False, oid=190 + i * 4 + k))
    # 승강로 뒷벽·옆벽(콘크리트), 앞쪽 절반은 잘라냄
    ms.append(bx(SX0 - WT, SX1 + WT, PIT - 300, MR_F, SZ0 - WT, SZ0, 'shaftw', pattern=wallp, outline=False, oid=101))
    for (x0, x1) in ((SX0 - WT, SX0), (SX1, SX1 + WT)):
        ms.append(bx(x0, x1, PIT - 300, MR_F, SZ0 - WT, SZ1 + WT, 'conc', clip=cl, cap='cutf', oid=102))
    # 층 바닥(승강로 밖) + 승강장 문틀(뒤쪽 끝만 보임)
    for i, fy in enumerate(FLOORS):
        for (x0, x1) in ((-7000, SX0 - WT), (SX1 + WT, 7000)):
            ms.append(bx(x0, x1, fy - 250, fy, -4000, 3000, 'conc', clip=cl, cap='cutf', pattern=slabp, oid=110 + i))
        # 승강로 안 층 표시 띠(문턱 높이, 뒷벽)
        ms.append(bx(SX0, SX1, fy - 60, fy, SZ0, SZ0 + 30, 'trim', oid=120 + i))
    # 피트 바닥
    ms.append(bx(SX0 - WT, SX1 + WT, PIT - 300, PIT, SZ0 - WT, SZ1 + WT, 'conc', clip=cl, cap='cutf', oid=130))
    ms.append(bx(-7000, SX0 - WT, PIT - 300, -250, -4000, 3000, 'conc', clip=cl, cap='cutf', oid=131))
    ms.append(bx(SX1 + WT, 7000, PIT - 300, -250, -4000, 3000, 'conc', clip=cl, cap='cutf', oid=131))
    # 완충기(피트): 카 밑 스프링, 추 밑 스프링
    for (x, r, top, oid) in ((XC, 110, PIT + 700, 140), (CW_X, 80, PIT + 600, 141)):
        ms.append(cyl(r, top - PIT - 120, 14, 'buf', y0=PIT + 60, oid=oid,
                      pattern=lambda Pw: np.where(((Pw[:, 1] / 60) % 1) < 0.4, -2, 0)))
        ms.append(cyl(r + 30, 60, 14, 'gearm', y0=PIT, oid=oid + 2))
        ms.append(cyl(r * 0.8, 60, 14, 'rub' if 'rub' in M else 'dark', y0=top - 60, oid=oid + 4))
    # 레일(카 좌우 T레일, 추 앞뒤 레일)
    rl = lambda Pw: np.where(np.abs(((Pw[:, 1] / 5000) + 0.5) % 1 - 0.5) < 0.012, -2, 0)   # 5m마다 이음판
    for x, s in ((RAIL_L, -1), (RAIL_R, 1)):
        ms.append(bx(x - 35, x + 35, PIT, SH_TOP, -8, 8, 'rail', oid=150, pattern=rl, clip=cl, cap='dark'))
        ms.append(bx(x + s * 35, x + s * 50, PIT, SH_TOP, -65, 65, 'rail', oid=150, pattern=rl, clip=cl, cap='dark'))
    for z in (-CW_W / 2 - 40, CW_W / 2 + 40):
        s = 1 if z > 0 else -1
        ms.append(bx(CW_X - 8, CW_X + 8, PIT, SH_TOP, z - 30, z + 30, 'rail', oid=151, pattern=rl, clip=cl, cap='dark'))
        ms.append(bx(CW_X - 55, CW_X + 55, PIT, SH_TOP, z + s * 30, z + s * 44, 'rail', oid=151, pattern=rl, clip=cl, cap='dark'))
    # 기계실: 바닥 슬래브, 뒷벽, 옆벽, 지붕
    ms.append(bx(-2600, 2600, SH_TOP, MR_F, -2000, 2000, 'conc', clip=cl, cap='cutf', oid=160, pattern=slabp))
    ms.append(bx(-2600, 2600, MR_F, MR_TOP, -2200, -2000, 'wall', pattern=wallp, outline=False, oid=161))
    for (x0, x1) in ((-2800, -2600), (2600, 2800)):
        ms.append(bx(x0, x1, MR_F, MR_TOP + 200, -2200, 2000, 'conc', clip=cl, cap='cutf', oid=162))
    ms.append(bx(-2800, 2800, MR_TOP, MR_TOP + 200, -2200, 2000, 'conc', clip=cl, cap='cutf', oid=163))
    # 기계실 창(밤 도시)
    ms.append(bx(1100, 2300, MR_F + 1100, MR_F + 2200, -2000, -1990, 'win', emit=True, pattern=lambda Pw: city(Pw / 700.0), outline=False, oid=164))
    # 권상기: 받침판, 모터 몸통(뒤), 받침대
    ms.append(bx(TS[0] - 700, TS[0] + 700, MR_F, MR_F + 180, -1000, 500, 'dark', oid=170))
    ms.append(zcyl(380, -980, -240, 28, 'motor', oid=171, pattern=lambda Pw: np.where(np.abs(((Pw[:, 2] / 90) + 0.5) % 1 - 0.5) < 0.1, -1, 0)).xf(T(TS[0], TS[1], 0)))
    ms.append(zcyl(300, -1010, -980, 24, 'gearm', oid=172).xf(T(TS[0], TS[1], 0)))
    ms.append(bx(TS[0] - 300, TS[0] + 300, MR_F + 180, TS[1] - 300, -900, -320, 'motor', oid=173))
    ms.append(bx(TS[0] - 120, TS[0] + 120, MR_F + 180, TS[1] - 200, 380, 480, 'dark', oid=174))   # 앞 베어링 받침
    ms.append(zcyl(60, -240, 480, 12, 'steel', oid=175).xf(T(TS[0], TS[1], 0)))                  # 축
    # 반사 도르래 걸이(슬래브 밑)
    for z in (-220, 220):
        ms.append(bx(DF[0] - 40, DF[0] + 40, DF[1], SH_TOP, z - 20, z + 20, 'dark', oid=176))
    ms.append(zcyl(40, -240, 240, 10, 'steel', oid=177).xf(T(DF[0], DF[1], 0)))
    # 제어반(기계실 오른쪽)
    ms.append(bx(1500, 2300, MR_F, MR_F + 1900, -1990, -1500, 'cab', oid=178))
    for k in range(4):
        ms.append(bx(1600 + k * 180, 1700 + k * 180, MR_F + 1500, MR_F + 1580, -1500, -1490, 'lamp', emit=True, oid=179))
    # 조속기 받침 + 피트의 인장 도르래
    ms.append(bx(GOV[0] - 90, GOV[0] + 90, MR_F, GOV[1] - 120, -560, -260, 'dark', oid=180))
    ms.append(xcyl(150, GOV[0] - 30, GOV[0] + 30, 16, 'gearm', oid=181).xf(T(0, PIT + 400, -410)))
    ms.append(bx(GOV[0] - 60, GOV[0] + 60, PIT, PIT + 400, -440, -380, 'dark', oid=182))
    return ms

# =====================================================================
# 움직이는 부품
# =====================================================================
PCOL = ['p1', 'p2', 'p3', 'p4', 'p5']
PSLOTS = [(-380, -860), (-120, -880), (140, -860), (380, -880), (-250, -560), (10, -580), (260, -560),
          (-400, -300), (-140, -300), (120, -300), (380, -300), (-300, -1000 + 900), (250, -80)]
def person(x, y, z, k, bob=0.0):
    c = PCOL[k % len(PCOL)]; h = 1.0 - 0.06 * (k % 3)
    ms = [bx(x - 120, x + 120, y, y + 820 * h, z - 80, z + 80, 'pants', oid=300 + k)]
    ms.append(bx(x - 190, x + 190, y + 820 * h, y + 1450 * h + bob, z - 110, z + 110, c, oid=320 + k))
    ms.append(sphere(115, 10, 'skin', oid=340 + k).xf(T(x, y + 1450 * h + 130 + bob, z)))
    return ms

def car_meshes(yc, npeople=0, hi=None, wedge=0.0, bob_t=0.0):
    ms = []; cl = CLIP
    mat_w = 'hl' if hi == 'car' else 'carw'
    x0, x1 = XC - CW_ / 2, XC + CW_ / 2; z0, z1 = -CD_ / 2, CD_ / 2
    ms.append(bx(x0 - 50, x1 + 50, yc - 150, yc, z0 - 50, z1 + 50, 'carf', clip=cl, cap='cutw', oid=200,
                 pattern=lambda Pw: np.where(np.abs(((Pw[:, 0] / 300) + 0.5) % 1 - 0.5) < 0.04, -1, 0)))
    ms.append(bx(x0 - 50, x1 + 50, yc, yc + CH_, z0 - 50, z0, mat_w, oid=201,
                 pattern=lambda Pw: np.where(np.abs(((Pw[:, 0] - XC) / 370 + 0.5) % 1 - 0.5) < 0.02, -1, 0)))
    # 왼쪽 벽은 뒤쪽 모서리만 남김(비스듬히 보는 화면에서 안이 보이게), 오른쪽 벽은 앞 절반만 잘라냄
    ms.append(bx(x0 - 50, x0, yc, yc + CH_, z0 - 50, z1 + 50, mat_w, clip=[((0, 0, 1), -760.0)], cap='cutw', oid=202))
    ms.append(bx(x1, x1 + 50, yc, yc + CH_, z0 - 50, z1 + 50, mat_w, clip=cl, cap='cutw', oid=202))
    ms.append(bx(x0 - 50, x1 + 50, yc + CH_, yc + CH_ + 100, z0 - 50, z1 + 50, mat_w, clip=cl, cap='cutw', oid=203))
    ms.append(bx(x0 + 200, x1 - 200, yc + CH_ - 20, yc + CH_, z0 + 300, z1 - 300, 'lamp', emit=True, clip=cl, oid=204, outline=False))
    ms.append(bx(x0 + 60, x1 - 60, yc + 880, yc + 930, z0, z0 + 50, 'steel', oid=205))                 # 손잡이
    ms.append(bx(x1 - 10, x1, yc + 1100, yc + 1500, -700, -500, 'cab', oid=206))                         # 버튼판
    # 카 틀(sling): 기둥·위 빔(크로스헤드)·아래 빔
    for xs in (XC - 650, XC + 650):
        ms.append(bx(xs - 40, xs + 40, yc - 350, yc + HITCH, -80, 80, 'sling', oid=210))
        for yy in (yc - 300, yc + HITCH - 120):
            ms.append(bx(xs + (-90 if xs < XC else -30), xs + (30 if xs < XC else 90), yy - 80, yy + 80, -70, 70, 'dark', oid=211))  # 가이드 슈
    ms.append(bx(XC - 690, XC + 690, yc + HITCH - 200, yc + HITCH, -110, 110, 'sling', oid=212))
    ms.append(bx(XC - 690, XC + 690, yc - 350, yc - 150, -110, 110, 'sling', oid=213))
    # 로프 고정 스프링(6개)
    for z in RZ:
        ms.append(cyl(18, 140, 8, 'buf', y0=yc + HITCH, oid=214, pattern=lambda Pw: np.where(((Pw[:, 1] / 28) % 1) < 0.45, -2, 0)).xf(T(XC, 0, z)))
        ms.append(cyl(8, 60, 6, 'steel', y0=yc + HITCH + 140, oid=215).xf(T(XC, 0, z)))
    # 비상정지장치(카 아래, 레일 양쪽): 몸통 + 쐐기 2개
    for xr in (RAIL_L, RAIL_R):
        ms += safety_meshes(xr, yc, wedge)
    # 조속기 로프 연결 레버
    ms.append(bx(XC - 690, XC - 640, yc - 200, yc + 300, -580, -540, 'brk', oid=218))
    # 사람
    for k in range(min(npeople, len(PSLOTS))):
        px, pz = PSLOTS[k]
        bob = 15 * math.sin(bob_t * 6 + k)
        ms += person(XC + px, yc, pz, k, bob)
    return ms

def safety_meshes(xr, yc, wedge):
    ms = []
    for zs in (-1, 1):
        ms.append(bx(xr - 90, xr + 90, yc - 600, yc - 360, zs * 60 if zs > 0 else -120, 120 if zs > 0 else -60, 'dark', oid=216))
    lift = 70 * wedge
    for zs in (-1, 1):
        zi = zs * (8 + 16 + 34 * (1 - wedge))
        ms.append(bx(xr - 40, xr + 40, yc - 580 + lift, yc - 440 + lift, zi - 16, zi + 16, 'wedge', oid=217))
        # 쐐기 빗면(위로 갈수록 레일 쪽으로) — 몸통 안쪽 경사판
        ms.append(bx(xr - 40, xr + 40, yc - 600, yc - 360, zs * 42 - 4 if zs > 0 else -46, zs * 42 + 4 if zs > 0 else -38, 'steel', oid=219))
    ms.append(bx(xr - 30, xr + 30, yc - 470 + lift, yc - 440 + lift, -40, 40, 'brk', oid=218))   # 쐐기 들어올림 막대
    return ms

def cw_meshes(yc, hi=False):
    yb = cw_bottom(yc); ms = []
    mat = 'hot' if hi else 'cwm'
    fill = lambda Pw, yb=yb: np.where(((Pw[:, 1] - yb) / 100 % 1) < 0.18, -2, 0)
    ms.append(bx(CW_X - CW_T / 2 + 30, CW_X + CW_T / 2 - 30, yb + 150, yb + CW_H - 150, -CW_W / 2 + 20, CW_W / 2 - 20, 'cwf', pattern=fill, oid=230))
    for x in (CW_X - CW_T / 2, CW_X + CW_T / 2 - 30):
        ms.append(bx(x, x + 30, yb, yb + CW_H, -CW_W / 2, CW_W / 2, mat, oid=231))
    for y in (yb, yb + CW_H - 150):
        ms.append(bx(CW_X - CW_T / 2 - 10, CW_X + CW_T / 2 + 10, y, y + 150, -CW_W / 2, CW_W / 2, mat, oid=232))
    for z in (-CW_W / 2 - 40, CW_W / 2 + 40):
        for y in (yb + 60, yb + CW_H - 120):
            ms.append(bx(CW_X - 40, CW_X + 40, y, y + 80, z - 20 if z > 0 else z - 20, z + 20, 'dark', oid=233))
    for z in RZ:
        ms.append(cyl(16, 150, 8, 'buf', y0=yb + CW_H, oid=234).xf(T(CW_X, 0, z)))
    return ms

def theta_ts(yc): return -(yc) / R_TS
def theta_df(yc): return -(yc) / R_DF

def sheave_meshes(yc, hi=False, brake=0.0, no_brake=False):
    ms = []
    th = theta_ts(yc)
    ms.append(sheave_mesh(R_TS, RZ, 'hot' if hi else 'gearm', TS, th, oid=250))
    ms.append(sheave_mesh(R_DF, RZ, 'gearm', DF, theta_df(yc), oid=251))
    if no_brake: return ms
    # 브레이크 드럼 + 슈 2개 + 팔 + 스프링(앞쪽 z 250~350)
    ms.append(zcyl(250, 240, 360, 28, 'steel', oid=252, pattern=ang_pat(TS, th, 4, 0.06, -2)).xf(T(TS[0], TS[1], 0)))
    gap = 60 * (1 - brake)
    for s in (-1, 1):
        xin = TS[0] + s * (250 + gap)
        ms.append(bx(min(xin, xin + s * 60), max(xin, xin + s * 60), TS[1] - 170, TS[1] + 170, 250, 350, 'brk', oid=253))
        xa = xin + s * 60
        ms.append(bx(min(xa, xa + s * 60), max(xa, xa + s * 60), MR_F + 180, TS[1] + 420, 270, 330, 'dark', oid=254))
    # 위 스프링 막대(양 팔을 당김)
    xl, xr = TS[0] - 250 - gap - 120, TS[0] + 250 + gap + 120
    ms.append(bx(xl, xr, TS[1] + 380, TS[1] + 420, 285, 315, 'steel', oid=255))
    ms.append(bx(TS[0] - 140, TS[0] + 140, TS[1] + 360, TS[1] + 440, 270, 330, 'buf', oid=256,
                 pattern=lambda Pw: np.where(((Pw[:, 0] / 40) % 1) < 0.45, -2, 0)))
    # 조속기 도르래(축 x)
    ms.append(xcyl(150, GOV[0] - 30, GOV[0] + 30, 16, 'gearm', oid=257,
                   pattern=lambda Pw: np.where(((np.arctan2(Pw[:, 1] - GOV[1], Pw[:, 2] + 410) + yc / 150) / (2 * math.pi) * 6 % 1) < 0.15, -2, 0)).xf(T(0, GOV[1], -410)))
    return ms

def rope_meshes(yc, hi=None, only=None):
    P, S = rope_path(yc, 30.0)
    ms = []
    for i, z in enumerate(RZ):
        mat = 'rope'
        if hi is not None: mat = 'rope' if hi(i) else 'ropeg'
        ms.append(strip(P, RROPE, z - RROPE, z + RROPE, mat, oid=260 + i))
    return ms

# =====================================================================
# 카메라·렌더
# =====================================================================
K = 0.01
class MCam:
    def __init__(self, eye, target, ortho):
        self.inner = Cam(np.asarray(eye, float) * K, np.asarray(target, float) * K, ortho=float(ortho) * K)
        self.W, self.H, self.ortho = 270, 480, float(ortho)
    def proj(self, P):
        return self.inner.proj(np.asarray(P, float) * K)

def _wrap_pat(f): return lambda Pw: f(Pw / K)
def _scale(m):
    m2 = m.xf(Sc(K))
    if m.pattern is not None: m2.pattern = _wrap_pat(m.pattern)
    if m.clip is not None:
        cl = m.clip if isinstance(m.clip, list) else [m.clip]
        m2.clip = [(n, d * K) for (n, d) in cl]
    return m2

def rend(ms, cam, static=True):
    st = cached('S', lambda: [_scale(m) for m in statics('cut')]) if static else []
    out = list(st) + [_scale(m) for m in ms if m is not None]
    fr = render(out, cam.inner, M, bg=BG)
    fr.cam = cam
    return fr

def pshot(target, yaw, elev, ppu, dist=30000.0):
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    return (tuple(np.asarray(target, float) + d * dist), tuple(target), 240.0 / ppu)

def shot_cam(target, yaw, elev, ppu, dy_px=0.0):
    """dy_px: 화면에서 대상을 아래로(양수) 옮김."""
    e, tg, o = pshot(target, yaw, elev, ppu)
    e = np.asarray(e); tg = np.asarray(tg)
    f = (tg - e) / np.linalg.norm(tg - e); r = np.cross(f, (0.0, 1.0, 0.0)); r /= np.linalg.norm(r); up = np.cross(r, f)
    w = dy_px / ppu
    return MCam(e + up * w, tg + up * w, o)

EL = 14.4775

# line3/points 포장(mm 단위)
_line3, _points = line3, points
class _FrK:
    def __init__(self, fr): self.fr = fr; self.col = fr.col; self.z = fr.z; self.cam = fr.cam
    def __getattr__(self, k): return getattr(self.fr, k)
def L3(fr, P0, P1, col, depth=True): _line3(_FrK(fr), np.asarray(P0, float), np.asarray(P1, float), col, depth, 0.5)
def PT(fr, P, col, size=1, depth=True): _points(_FrK(fr), np.asarray(P, float), col, size, depth)
def P2(cam, p):
    s, _ = cam.proj(np.asarray(p, float)); return float(s[0]), float(s[1])

# =====================================================================
# 2D 덧그림
# =====================================================================
FONTDIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts')
_F11 = ImageFont.truetype(os.path.join(FONTDIR, 'Galmuri11-Bold.ttf'), 11)
_F11R = ImageFont.truetype(os.path.join(FONTDIR, 'Galmuri11.ttf'), 11)
_F9 = ImageFont.truetype(os.path.join(FONTDIR, 'Galmuri9.ttf'), 9)
_GL = {}
def glyphs(s, small=False):
    key = (s, small)
    if key not in _GL:
        f = _F9 if small else _F11
        im = Image.new('L', (len(s) * 12 + 8, 16), 0); d = ImageDraw.Draw(im); d.fontmode = '1'
        if small: d.text((1, 1), s, font=f, fill=255)
        else:
            import re as _re
            xx = 1
            for r in _re.findall(r'[0-9.,]+|[^0-9.,]+', s):
                if r[0].isdigit() or r[0] in '.,':
                    d.text((xx, 1), r, font=_F11R, fill=255); d.text((xx + 1, 1), r, font=_F11R, fill=255); xx += d.textlength(r, font=_F11R) + 1
                else:
                    d.text((xx, 1), r, font=f, fill=255); xx += d.textlength(r, font=f)
        a = np.asarray(im) > 127; ys, xs = np.nonzero(a)
        if len(xs): ys = ys - ys.min(); xs = xs - xs.min()
        _GL[key] = (ys, xs)
    return _GL[key]

def ntext(img, s, x, y, col, center=False, box=None, small=False):
    ys, xs = glyphs(s, small)
    if len(xs) == 0: return 0
    w = xs.max() + 1; h = ys.max() + 1
    x = int(round(x - (w / 2 if center else 0))); y = int(round(y))
    H, W = img.shape[:2]
    x = int(min(max(x, 4), W - w - 4)); y = int(min(max(y, 4), H - h - 4))
    if box is not None:
        img[y - 4:y + h + 4, x - 5:x + w + 5] = INK
        img[y - 3:y + h + 3, x - 4:x + w + 4] = np.asarray(box, float)
        img[y - 2:y + h + 2, x - 3:x + w + 3] = np.asarray(box, float) * 0.35
    else:
        for (oy, ox) in ((1, 0), (0, 1), (1, 1), (-1, 0), (0, -1), (-1, -1), (1, -1), (-1, 1)):
            Y = ys + y + oy; X = xs + x + ox; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W); img[Y[ok], X[ok]] = INK
    Y = ys + y; X = xs + x; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W)
    img[Y[ok], X[ok]] = np.asarray(col, float)
    return w

def star(img, x, y, r, col=None):
    col = hx('fee761') if col is None else col
    H, W = img.shape[:2]; x = int(round(x)); y = int(round(y)); r = int(round(r))
    def P(xx, yy, c_):
        if 0 <= xx < W and 0 <= yy < H: img[yy, xx] = c_
    for c_, g in ((INK, 1), (col, 0)):
        for k in range(-r - g, r + g + 1):
            for t in range(-g, g + 1):
                P(x + k, y + t, c_); P(x + t, y + k, c_)
        rd = max(1, r // 2)
        for k in range(-rd - g, rd + g + 1):
            P(x + k, y + k, c_); P(x + k, y - k, c_)
    P(x, y, WHT)

def arrow_v(img, x, y0, y1, col, w=3):
    """굵은 세로 화살표(y0→y1)."""
    x = int(round(x)); s = 1 if y1 > y0 else -1
    for (o, cc) in ((1, INK), (0, col)):
        for k in range(-w // 2, w // 2 + 1):
            line2(img, x + k + o, y0 + o, x + k + o, y1 - s * 4 + o, cc)
        for k in range(6):
            line2(img, x - 6 + k + o, y1 - s * (6 - k) + o, x + 6 - k + o, y1 - s * (6 - k) + o, cc)
    img[int(y1) - s * 6, x] = WHT

def arc_arrow(img, cxp, cyp, rx, ry, a0, a1, col):
    n = 18; A = np.linspace(a0, a1, n)
    pts = [(cxp + rx * math.cos(a), cyp + ry * math.sin(a)) for a in A]
    for (o, cc) in ((1, INK), (0, col)):
        for i in range(n - 1):
            line2(img, pts[i][0] + o, pts[i][1] + o, pts[i + 1][0] + o, pts[i + 1][1] + o, cc)
            if o == 0: line2(img, pts[i][0], pts[i][1] - 1, pts[i + 1][0], pts[i + 1][1] - 1, cc)
    x1, y1 = pts[-1]; x0, y0 = pts[-3]; ang = math.atan2(y1 - y0, x1 - x0)
    for (o, cc) in ((1, INK), (0, col)):
        for s in (-1, 1):
            line2(img, x1 + o, y1 + o, x1 - 5 * math.cos(ang + s * 0.6) + o, y1 - 5 * math.sin(ang + s * 0.6) + o, cc)

def panel(img, x0, y0, x1, y1, edge=None):
    img[y0 - 2:y1 + 2, x0 - 2:x1 + 2] = INK
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * 0.25 + np.array([14, 16, 32]) * 0.75
    if edge is not None: img[y0:y0 + 2, x0:x1] = edge

def sparks(img, x, y, a, seed=0, col=None):
    col = hx('fee761') if col is None else col
    for k in range(7):
        ang = hash01(k, seed) * 2 * math.pi; r = 3 + 9 * (1 - a) + 4 * hash01(k, seed + 3)
        xx, yy = x + r * math.cos(ang), y + r * math.sin(ang) * 0.8
        line2(img, x + (r - 3) * math.cos(ang), y + (r - 3) * math.sin(ang) * 0.8, xx, yy, col if k % 2 else hx('f77622'))

def accent(cx): return math.exp(-cx.beat_since / 0.09)
def bidx(cx): return int(round((cx.u - cx.beat_since) / cx.beat))
def uwarp(cx):
    """박에 맞춰 당긴 구간 안 시간(초)."""
    if cx.seg.get('label') == '실제 속도': return cx.u
    return (cx.mt - BARS_BEFORE[cx.seg['id']]) * CYCLE_BEATS * cx.beat

# =====================================================================
# 공통 덧그림: 로프(먼 화면은 선), 로프 표시점, 층 이름
# =====================================================================
def rope_lines(fr, yc, col=None, marks=True, zs=(-125.0, 125.0)):
    P, S = rope_path(yc, 60.0)
    c0 = hx('feae34') if col is None else col
    for z in zs:
        Q = np.c_[P, np.full(len(P), z)]
        for i in range(len(Q) - 1): L3(fr, Q[i], Q[i + 1], c0)
    if marks:
        # 로프에 붙은 표시점(로프와 함께 움직임): 카 고정부에서 같은 거리
        sm = np.arange(300.0, S[-1], 700.0)
        x = np.interp(sm, S, P[:, 0]); y = np.interp(sm, S, P[:, 1])
        PT(fr, np.c_[x, y, np.full(len(x), 130.0)], hx('ffffff'), 2)

def gov_lines(fr, yc, col=None):
    c0 = hx('e43b44') if col is None else col
    for z in GOV_Z:
        L3(fr, (GOV[0], GOV[1], z), (GOV[0], PIT + 400, z), c0)

def floor_labels(img, cam, which=(0, 1, 2)):
    for i in which:
        x, y = P2(cam, (SX0 - WT - 250, FLOORS[i] + 120, 0))
        ntext(img, f'{i + 1}F', x - 4, y - 14, hx('c0cbdc'), center=True, box=hx('3a4466'))

def car_y_real(t): return 2100.0 + V_REAL * t      # 2,100→5,433(72bpm 한 마디): 카와 추가 가운데(약 3,275)에서 엇갈림

# =====================================================================
# 장면
# =====================================================================
def open_cam(yc):
    return shot_cam((60.0, yc + 1300, 0.0), 0, 30, 0.072, dy_px=46)

def draw_open(cx, yc, calm=False, arrows=True, hi_cw=False):
    cam = open_cam(yc)
    ms = car_meshes(yc, npeople=3, bob_t=cx.t) + cw_meshes(yc, hi_cw) + rope_meshes(yc)
    fr = rend(ms, cam)
    img = fr.col
    gov_lines(fr, yc)
    # 로프 표시점(움직임 방향이 보이게)
    P, S = rope_path(yc, 60.0)
    sm = np.arange(150.0, S[-1], 500.0)
    x = np.interp(sm, S, P[:, 0]); y = np.interp(sm, S, P[:, 1])
    PT(fr, np.c_[x, y, np.full(len(x), 140.0)], hx('ffffff'), 1)
    floor_labels(img, cam)
    if arrows:
        up = cx.seg['id'] != 'end'
        ax = P2(cam, (505.0, yc + 1200, 0))[0]; ay = 290
        arrow_v(img, ax, ay + 18, ay - 18, hx('fee761')) if up else arrow_v(img, ax, ay - 18, ay + 18, hx('fee761'))
        ntext(img, '차', ax, ay + 24, hx('fee761'), center=True, box=hx('be4a2f'))
        bxp = P2(cam, (SX1 + 700, 0, 0))[0]; cwy = min(392, max(200, P2(cam, (CW_X, cw_bottom(yc) + CW_H / 2, 0))[1]))
        arrow_v(img, bxp, cwy - 18, cwy + 18, hx('86c8f0')) if up else arrow_v(img, bxp, cwy + 18, cwy - 18, hx('86c8f0'))
        ntext(img, '추', bxp, cwy + 24, hx('86c8f0'), center=True, box=hx('124e89'))
    a = accent(cx)
    if a > 0.15 and not calm:
        bi = bidx(cx) % 4
        pts = [(XC, yc + HITCH + 140, 0), (CW_X, cw_bottom(yc) + CW_H + 150, 0), (RAIL_L, yc - 300, 0), (CW_X, cw_bottom(yc) + 200, 0)]
        x_, y_ = P2(cam, pts[bi]); star(img, x_, y_, 2 + 6 * a)
    ntext(img, '1m/s', 34, 168 if not calm else 168, hx('feae34'), center=True, box=hx('be4a2f'))
    cx.tag_xy = None
    return img

def draw_real(cx):
    return draw_open(cx, car_y_real(cx.t))

def draw_end(cx):
    # 끝 마디: 실제 속도로 내려옴 → 마지막 1박(되감기)의 첫 장면(yc 첫 박 끝 → 2,100)으로 그대로 이어짐
    yc = car_y_real(cx.beat) + V_REAL * (3 * cx.beat - cx.u)
    return draw_open(cx, yc, calm=True, arrows=True)

def draw_rope(cx):
    uw = uwarp(cx); db = uw / cx.beat
    yc = 3100.0 + 250.0 * uw                # 1/4 속도(0.25m/s)
    # 카메라는 박 몰림 없는 실제 시간(cx.u)으로 부드럽게 따라감(카는 박마다 툭 올라가도 화면 전체는 미끄러지듯)
    ul = cx.u; dl = ul / cx.beat; yc_cam = 3100.0 + 250.0 * ul
    k = ease(min(1.0, dl / 4.0))
    ty = lerp(yc_cam + 2600, TS[1] - 250, k)
    tx = lerp(XC + 400, TS[0] + 350, k)
    ppu = float(lerp(0.06, 0.095, ease(min(1.0, max(0.0, (dl - 3) / 2)))))
    cam = shot_cam((tx, ty, 0.0), -45, 30, ppu, dy_px=40)
    stage = 0 if db < 4 else 1
    ms = car_meshes(yc, 0) + cw_meshes(yc) + rope_meshes(yc) + sheave_meshes(yc, hi=(stage == 1))
    fr = rend(ms, cam)
    img = fr.col
    gov_lines(fr, yc)
    P, S = rope_path(yc, 60.0)
    sm = np.arange(150.0, S[-1], 400.0)
    x = np.interp(sm, S, P[:, 0]); y = np.interp(sm, S, P[:, 1])
    PT(fr, np.c_[x, y, np.full(len(x), 140.0)], hx('ffffff'), 1)
    a = accent(cx); bi = bidx(cx)
    if stage == 1:
        c = P2(cam, (TS[0], TS[1], 200)); r = R_TS * ppu + 8
        arc_arrow(img, c[0], c[1], r * 0.85, r, -2.6, -0.5, hx('fee761'))
        m = P2(cam, (TS[0], TS[1] - 420, -900))
        ntext(img, '모터', m[0] - 18, m[1], hx('86c8f0'), center=True, box=hx('2f6db8'))
        d = P2(cam, (DF[0], DF[1] - 260, 0))
        ntext(img, '반사 도르래', d[0] + 30, d[1] + 4, hx('c0cbdc'), center=True, box=hx('3a4466'))
        if a > 0.15:
            p = [(TS[0], TS[1] + R_TS, 0), (TS[0] - 400, TS[1] - 200, -900), (DF[0] + R_DF, DF[1], 0), (P_T1[0], P_T1[1], 0)][bi % 4]
            x_, y_ = P2(cam, p); star(img, x_, y_, 2 + 6 * a)
    else:
        # 로프 따라 올라가는 별(박마다 한 칸씩 위로)
        if a > 0.15:
            yy = lerp(yc + HITCH + 200, TS[1], (bi % 4 + 1) / 4.5)
            x_, y_ = P2(cam, (XC, yy, 0)); star(img, x_, y_, 2 + 6 * a)
        h = P2(cam, (XC, yc + HITCH, 0))
        ntext(img, '카(차)', h[0] - 40, h[1] - 6, hx('ffffff'), center=True, box=hx('5a6988'))
    cx.tag_xy = (150, 168)
    return img

def groove_inset(cx, th, hot):
    """확대경 안: 도르래 홈 단면(그림) — U자 홈에 로프가 꽉 낌, 박마다 마찰 불꽃."""
    S_ = 90; img = np.zeros((S_, S_, 3)); img[:] = hx('181425')
    yy, xx = np.mgrid[0:S_, 0:S_]
    cy0 = 52
    # 도르래 테(아래), 홈 3개
    rim = yy > cy0
    img[rim] = hx('8b9bb4')
    img[rim & (yy > cy0 + 18)] = hx('5a6988')
    img[rim & (yy > cy0 + 30)] = hx('3a4466')
    for k, gx in enumerate((18, 45, 72)):
        gm = ((xx - gx) ** 2 + (yy - cy0) ** 2 <= 12 ** 2) & (yy >= cy0 - 1)
        img[gm] = hx('262b44')
        rm = (xx - gx) ** 2 + (yy - (cy0 - 2)) ** 2 <= 10 ** 2
        img[rm] = hx('be8a3a')
        img[rm & ((xx - gx) ** 2 + (yy - (cy0 - 6)) ** 2 <= 5 ** 2)] = hx('feae34')
        # 로프 가닥 무늬(돌아가는 꼬임)
        for j in range(6):
            a = j * math.pi / 3 + th * 3
            px, py = gx + 6 * math.cos(a), cy0 - 2 + 6 * math.sin(a)
            if 0 <= int(py) < S_ and 0 <= int(px) < S_: img[int(py), int(px)] = hx('fee761') if j % 2 else hx('733e39')
        if hot:
            for s in (-1, 1):
                ex, ey = gx + s * 9, cy0 + 5
                img[int(ey) - 1:int(ey) + 2, int(ex) - 1:int(ex) + 2] = hx('ff0044')
    # 홈 표면 무늬가 흘러감
    off = int((-th * R_TS * 0.3) % 8)
    img[(yy > cy0 + 12) & (yy < cy0 + 14) & (((xx + off) % 8) < 3)] = hx('c0cbdc')
    return img

def draw_traction(cx):
    uw = uwarp(cx); db = uw / cx.beat
    yc = 4300.0 + 250.0 * uw
    cam = shot_cam((TS[0] + 60, TS[1] - 30, 0.0), 0, 30, 0.24, dy_px=60)
    ms = sheave_meshes(yc, no_brake=True) + rope_meshes(yc)
    fr = rend(ms, cam)
    img = fr.col
    # 로프 표시점(z 가까운 쪽)
    P, S = rope_path(yc, 20.0)
    sm = np.arange(40.0, S[-1], 160.0)
    x = np.interp(sm, S, P[:, 0]); y = np.interp(sm, S, P[:, 1])
    PT(fr, np.c_[x, y, np.full(len(x), RZ[-1] + 8)], hx('ffffff'), 2)
    c = P2(cam, (TS[0], TS[1], 200))
    r = R_TS * 0.24 + 10
    arc_arrow(img, c[0], c[1], r, r * 0.97, math.pi + 0.5, math.pi * 1.95, hx('fee761'))
    # 감김 각
    ntext(img, f'감김 {WRAP_DEG:.0f}°', c[0] + 40, c[1] + 58, hx('fee761'), center=True, box=hx('a22633'))
    ul = P2(cam, (XC, TS[1] - 380, 0)); ur = P2(cam, (P_T1[0] + 200, P_T1[1] - 250, 0))
    arrow_v(img, ul[0] - 14, ul[1] + 22, ul[1] - 14, hx('fee761'))
    ntext(img, '카 쪽 ↑', ul[0] - 14, ul[1] + 28, hx('fee761'), center=True)
    a = accent(cx); bi = bidx(cx)
    hot = a > 0.3
    inset = groove_inset(cx, theta_ts(yc), hot)
    magnifier(img, inset, 196, 222, 40, src_xy=P2(cam, (TS[0] - 120, TS[1] + R_TS - 10, 0)))
    ntext(img, '홈 단면', 196, 270, hx('ffffff'), center=True, box=hx('a22633'))
    if a > 0.15:
        ang = math.pi - (bi % 4) * 0.45
        p = (TS[0] + R_TS * math.cos(ang), TS[1] + R_TS * math.sin(ang), RZ[-1])
        x_, y_ = P2(cam, p); star(img, x_, y_, 2 + 6 * a)
        sparks(img, 196, 232, a, bi)
    cx.tag_xy = (8, 300)
    return img

def ov_cam():
    return shot_cam((0.0, 4300.0, 0.0), -45, 30, 0.028, dy_px=52)

def draw_twist(cx):
    uw = uwarp(cx); db = uw / cx.beat
    yc = TW_Y0 + V_REAL * min(uw, (TW_Y1 - TW_Y0) / V_REAL)   # 평균 1m/s, 박마다 툭 → 3층 도착 후 멈춤
    cam = ov_cam()
    stage = 0 if db < 4 else 1
    ms = car_meshes(yc, 2, hi='car') + cw_meshes(yc) + sheave_meshes(yc)
    fr = rend(ms, cam)
    img = fr.col
    rope_lines(fr, yc, marks=False, zs=(0.0,))
    gov_lines(fr, yc)
    floor_labels(img, cam)
    cxp = P2(cam, (XC, yc + 1100, 0)); cwp = P2(cam, (CW_X, cw_bottom(yc) + CW_H / 2, 0))
    arrow_v(img, cxp[0] - 32, cxp[1] + 14, cxp[1] - 18, hx('fee761'))
    arrow_v(img, cwp[0] + 26, cwp[1] - 16, cwp[1] + 16, hx('86c8f0'))
    d = yc - TW_Y0
    ntext(img, f'+{d / 1000:.1f}m', cxp[0] - 32, cxp[1] + 22, hx('fee761'), center=True, box=hx('be4a2f'))
    ntext(img, f'-{d / 1000:.1f}m', cwp[0] + 28, cwp[1] + 22, hx('86c8f0'), center=True, box=hx('124e89'))
    if stage == 1:
        panel(img, 30, 364, 240, 398, edge=hx('2f6db8'))
        ntext(img, '추 1,650 = 차 1,200 + 450', 135, 368, hx('ffffff'), center=True)
        ntext(img, '(차 무게 가정 · 정원의 45%)', 135, 384, hx('86c8f0'), center=True, small=True)
        b = P2(cam, (CW_X, PIT + 300, 0))
        ntext(img, '완충기', b[0] + 26, b[1] - 6, hx('feae34'), center=True, small=True)
    a = accent(cx)
    if a > 0.15:
        bi = bidx(cx)
        p = (cxp[0], cxp[1] - 30) if bi % 2 == 0 else (cwp[0], cwp[1] + 30)
        star(img, p[0], p[1], 2 + 6 * a, hx('fee761') if bi % 2 == 0 else hx('86c8f0'))
    cx.tag_xy = (150, 168)
    return img

LOADS = [0, 150, 300, 450, 600, 750, 900, 1000]
PEOPLE = [0, 2, 4, 6, 8, 10, 12, 13]
def draw_balance(cx):
    db = cx.u / cx.beat; bi = min(7, int(db + 1e-6)); f = db - bi
    yc = 3000.0
    n = PEOPLE[bi]
    # 사람이 박마다 '툭' 들어오며 카가 아주 살짝 출렁(로프 늘어남 연출, 실제는 수 mm)
    sink = 22 * math.exp(-f * 4) * math.sin(f * 14) if bi > 0 else 0.0
    t = cx.t
    tx = XC + 520 + 60 * math.sin(t * 0.9)
    cam = shot_cam((tx, 4300.0, 0.0), 0, EL, 0.058, dy_px=28)
    ms = car_meshes(yc - sink, n, bob_t=t) + cw_meshes(yc) + rope_meshes(yc - sink)
    fr = rend(ms, cam)
    img = fr.col
    gov_lines(fr, yc)
    load = LOADS[bi]
    car_w = CAR_KG + load; diff = car_w - CW_KG
    # 저울 판(2D)
    x0, y0, x1, y1 = 22, 330, 248, 400
    panel(img, x0, y0, x1, y1, edge=hx('63c74d'))
    ntext(img, f'차 {int(car_w):,}kg', 70, y0 + 6, hx('fee761'), center=True)
    ntext(img, f'추 {int(CW_KG):,}kg', 200, y0 + 6, hx('86c8f0'), center=True)
    # 시소 막대: 차이만큼 기울기(감쇠 흔들림)
    tilt_t = max(-1, min(1, diff / 600.0))
    prev = max(-1, min(1, (CAR_KG + LOADS[max(0, bi - 1)] - CW_KG) / 600.0))
    k = 1 - math.exp(-f * 6)
    tilt = prev + (tilt_t - prev) * k + 0.08 * math.exp(-f * 3) * math.sin(f * 18) * (bi > 0)
    cxm, cym = 135, y0 + 34
    dx, dy = 70 * math.cos(tilt * 0.35), 70 * math.sin(tilt * 0.35)
    for o in range(2): line2(img, cxm - dx, cym - dy + o, cxm + dx, cym + dy + o, hx('c0cbdc'))
    for k2 in range(5): line2(img, cxm - k2, cym + 2 + k2, cxm + k2, cym + 2 + k2, hx('5a6988'))
    img[int(cym - dy) - 4:int(cym - dy), int(cxm - dx) - 5:int(cxm - dx) + 6] = hx('feae34')
    img[int(cym + dy) - 4:int(cym + dy), int(cxm + dx) - 5:int(cxm + dx) + 6] = hx('0099db')
    if abs(diff) < 1:
        ntext(img, '균형! 차이 0kg', 135, y0 + 50, hx('63c74d'), center=True)
    else:
        ntext(img, f'모터가 들 차이 {int(abs(diff)):,}kg', 135, y0 + 50, hx('ffffff'), center=True)
    ntext(img, f'{n}명', P2(cam, (XC, yc + CH_ + 300, 0))[0], P2(cam, (XC, yc + CH_ + 300, 0))[1] - 10, hx('ffffff'), center=True, box=hx('5a6988'))
    if db >= 6:
        ntext(img, '추 없으면 2,200kg', 135, 300, hx('f6757a'), center=True, box=hx('a22633'))
    a = accent(cx)
    if a > 0.15:
        p = P2(cam, (XC + PSLOTS[max(0, n - 1)][0], yc + 1700, PSLOTS[max(0, n - 1)][1])) if n > 0 else P2(cam, (XC, yc + 1000, -500))
        star(img, p[0], p[1], 2 + 6 * a, hx('63c74d') if abs(diff) < 1 else None)
    cx.tag_xy = (8, 168)
    return img

def draw_ropes(cx):
    uw = uwarp(cx); db = uw / cx.beat; bi = min(3, int(db + 1e-6))
    yc = 1800.0 + 250.0 * uw
    cam = shot_cam((XC + 40, yc + HITCH + 260, 0.0), -45, 30, 0.3, dy_px=10)
    if bi < 3:
        hi = lambda i, b=bi: i < 2 * (b + 1)
    else:
        hi = lambda i: i == 2
    ms = car_meshes(yc, 0) + rope_meshes(yc, hi=hi)
    fr = rend(ms, cam)
    img = fr.col
    cnt = 2 * (bi + 1) if bi < 3 else 1
    for i, z in enumerate(RZ):
        if hi(i):
            p = P2(cam, (XC, yc + HITCH + 420, z))
            ntext(img, str(i + 1), p[0] + (i - 2.5) * 6, p[1] - 30 - (i % 2) * 14, hx('fee761'), center=True, box=hx('be4a2f'))
    if bi < 3:
        ntext(img, f'로프 {cnt}가닥', 200, 388, hx('ffffff'), center=True, box=hx('be8a3a'))
    else:
        ntext(img, '1가닥만으로도 OK', 190, 388, hx('fee761'), center=True, box=hx('a22633'))
    a = accent(cx)
    if a > 0.15:
        i = min(5, 2 * bi + 1) if bi < 3 else 2
        p = P2(cam, (XC, yc + HITCH + 150, RZ[i])); star(img, p[0], p[1], 2 + 6 * a)
    cx.tag_xy = (8, 384)
    return img

def gov_inset(spd, trip, th):
    """조속기(옆에서 본 도르래 + 원심추 2개 + 멈춤 갈고리)."""
    ms = [zcyl(150, -20, 20, 24, 'gearm', oid=1, pattern=ang_pat((0, 0), th, 6, 0.14))]
    spread = min(1.0, spd)
    for s in (0, 1):
        a = th + s * math.pi
        r = 40 + 55 * spread
        ms.append(box(70, 34, 30, 'brk' if spread > 0.9 else 'cut2', oid=2 + s).xf(chain(T(r * math.cos(a), r * math.sin(a), 30), Rz(a))))
    ms.append(box(40, 120, 30, 'hot' if trip else 'dark', oid=5).xf(chain(T(0, 230 - 40 * trip, 30), Rz(0.5 - 0.5 * trip))))
    cam = MCam((0, 0, 30000), (0, 0, 0), 240.0 / 0.28)
    out = [_scale(m) for m in ms]
    fr = render(out, cam.inner, M, bg=hx('181425'))
    img = fr.col
    return img[240 - 45:240 + 45, 135 - 45:135 + 45].copy()

def gear_motion(uw, beat):
    """과속 연출: 0~1박 내려가며 빨라짐, 1박 조속기 걸림, 2박 쐐기 잡음 → 멈춤. (내려간 거리 mm, 속도 비, 쐐기 0~1, 걸림)"""
    b = uw / beat
    if b < 2.0:
        fall = 260 * b * b
    else:
        fall = 260 * 4 + 300 * (1 - math.exp(-(b - 2) * 8))
    spd = min(1.6, 0.6 + 0.5 * b) if b < 2 else max(0.0, 1.6 * math.exp(-(b - 2) * 6))
    wedge = 0.0 if b < 2 else min(1.0, (b - 2) * 5)
    trip = 1.0 if b >= 1 else 0.0
    return fall, spd, wedge, trip

def draw_gear(cx):
    uw = uwarp(cx); bi = min(3, bidx(cx))
    fall, spd, wedge, trip = gear_motion(uw, cx.beat)
    yc = 4200.0 - fall
    # 옆(+x)에서 레일을 정면으로: 화면 가로 = z. 카 몸통은 빼고 레일·비상정지장치만(앞을 가리지 않게)
    cam = shot_cam((RAIL_L, yc - 420, -190.0), -90, 0, 0.5, dy_px=40)
    wp = lambda Pw: np.where((np.abs(((Pw[:, 1] / 600) + 0.5) % 1 - 0.5) < 0.02) | (np.abs(((Pw[:, 2] / 1200) + 0.5) % 1 - 0.5) < 0.012), -1, 0)
    rl = lambda Pw: np.where(np.abs(((Pw[:, 1] / 500) + 0.5) % 1 - 0.5) < 0.03, -2, 0)
    ms = [bx(-500, -480, yc - 2500, yc + 2500, -1300, 1300, 'shaftw', pattern=wp, outline=False, oid=101),
          bx(RAIL_L - 35, RAIL_L + 35, yc - 2500, yc + 2500, -8, 8, 'rail', pattern=rl, oid=150),
          bx(RAIL_L + 60, RAIL_L + 140, yc - 350, yc - 150, -900, 400, 'sling', oid=213),
          bx(RAIL_L + 60, RAIL_L + 140, yc - 150, yc, -900, 400, 'carf', oid=200),
          bx(RAIL_L + 60, RAIL_L + 140, yc, yc + 900, -900, 400, 'carw', oid=202,
             pattern=lambda Pw: np.where(np.abs(((Pw[:, 2] / 400) + 0.5) % 1 - 0.5) < 0.02, -1, 0))]
    ms += safety_meshes(RAIL_L, yc, wedge)
    lift = 70 * wedge
    ms.append(bx(RAIL_L - 20, RAIL_L + 20, yc - 470 + lift, yc - 440 + lift, -560, -40, 'brk', oid=220))     # 레버 → 쐐기
    ms.append(bx(RAIL_L - 20, RAIL_L + 20, yc - 470 + lift, yc + 100, -580, -540, 'brk', oid=221))
    fr = rend(ms, cam, static=False)
    img = fr.col
    # 조속기 로프(빨강, z=-560) — 걸리면 멈춰서 레버를 당김
    gxs = max(12.0, P2(cam, (RAIL_L, yc, -560))[0])
    for o in range(2): line2(img, gxs + o, 150, gxs + o, 440, hx('e43b44'))
    if trip:
        ntext(img, '조속기 로프 멈춤', gxs + 34, 300, hx('f6757a'), center=True, small=True)
    # 속도 막대
    PX0 = 96
    panel(img, PX0, 330, PX0 + 70, 400, edge=hx('e43b44'))
    w_ = int(min(1.6, spd) / 1.6 * 60)
    img[372:384, PX0 + 5:PX0 + 5 + w_] = hx('63c74d') if spd <= 1.0 else hx('e43b44')
    lx = PX0 + 5 + int(1.0 / 1.6 * 60)
    line2(img, lx, 366, lx, 390, hx('ffffff'), dash=2)
    ntext(img, '속도', PX0 + 35, 335, hx('fee761'), center=True, small=True)
    ntext(img, '정격', lx, 350, hx('ffffff'), center=True, small=True)
    gi = gov_inset(spd if trip < 1 else 1.0, trip, -uw * 6 * (1 if wedge < 1 else 0) - fall / 150)
    magnifier(img, gi, 130, 222, 38, src_xy=None, ring=hx('b55088'))
    ntext(img, '조속기', 130, 266, hx('ffffff'), center=True, box=hx('68386c'))
    a = accent(cx)
    wx, wy = P2(cam, (RAIL_L, yc - 450 + lift, 0))
    ntext(img, '레일', P2(cam, (RAIL_L, yc - 900, 0))[0], 384, hx('c0cbdc'), center=True, box=hx('3a4466'))
    ntext(img, '쐐기', wx - 40, wy + 10, hx('feae34'), center=True, box=hx('a22633'))
    if wedge > 0.5:
        sparks(img, wx, wy - 14, max(0.0, 1 - (uw / cx.beat - 2)), 7)
        ntext(img, '꽉!', wx - 36, wy - 30, hx('fee761'), center=True, box=hx('a22633'))
    if a > 0.15:
        p = [(130, 222), (gxs, 230), (wx, wy - 14), (wx, wy - 14)][bi]
        star(img, p[0], p[1], 2 + 6 * a)
    cx.tag_xy = (150, 168)
    return img

def draw_brake(cx):
    db = cx.u / cx.beat
    if db >= 2:
        # 끝맺음: 첫 장면 구도 — 내가 오르면 추는 내려감. 순간 컷 대신 1박(0.83초) 동안 확대 글라이드로 넘어감(dp3_core와 같은 방식)
        yc = car_y_real(cx.u - 2 * cx.beat)
        img = draw_open(cx, yc)
        p = db - 2.0
        if p < 1.0:
            from dp3_core import glide_mix
            tag = cx.tag_xy
            prev = brake_img(cx, 2 * cx.beat - 1e-3, 2 * cx.beat, 0.0, 1)
            cx.tag_xy = tag
            img = glide_mix(prev, img, p)
        return img
    return brake_img(cx, cx.u, uwarp(cx), accent(cx), bidx(cx))

def brake_img(cx, u, uw, a, bi):
    """정전 브레이크 장면(u = 구간 안 시간, uw = 박에 당긴 시간, a = 박 강세)."""
    db = u / cx.beat
    br = 0.0 if uw < cx.beat else min(1.0, (uw - cx.beat) / 0.08)
    yc = 5000.0 + 250.0 * min(uw, cx.beat)       # 1박에 브레이크 → 멈춤
    ppu = 0.17 + 0.01 * (u / (2 * cx.beat))
    cam = shot_cam((TS[0] + 120, TS[1] + 60, 100.0), 45, 30, ppu, dy_px=40)
    ms = sheave_meshes(yc, brake=br) + rope_meshes(yc)
    fr = rend(ms, cam)
    img = fr.col
    dim = 0.55 if db >= 0.0 else 1.0
    img *= dim if uw >= 0.02 else 1.0
    ntext(img, '전원 OFF', 60, 168, hx('f6757a'), center=True, box=hx('a22633'))
    sp = P2(cam, (TS[0], TS[1] + 400, 300))
    ntext(img, '스프링', sp[0], sp[1] - 26, hx('feae34'), center=True, box=hx('be4a2f'))
    if br > 0.5:
        for s in (-1, 1):
            p = P2(cam, (TS[0] + s * 260, TS[1], 340))
            star(img, p[0], p[1], 2 + 5 * a)
        ntext(img, '정지!', 135, 380, hx('fee761'), center=True, box=hx('a22633'))
    elif a > 0.15:
        x_, y_ = P2(cam, (TS[0], TS[1] + R_TS, 0)); star(img, x_, y_, 2 + 6 * a)
    cx.tag_xy = (150, 300)
    return img

DRAW = {'real': draw_real, 'rope': draw_rope, 'traction': draw_traction, 'twist': draw_twist, 'balance': draw_balance,
        'ropes': draw_ropes, 'gear': draw_gear, 'brake': draw_brake, 'end': draw_end}

def draw3(cx):
    return DRAW[cx.seg['id']](cx)

if __name__ == '__main__':
    P, S = rope_path(0.0)
    print('wrap', WRAP_DEG, 'rope len', S[-1], 'CW kg', CW_KG, 'P_T1', P_T1, 'P_T2', P_T2)
    P, S = rope_path(6000.0); print('rope len at 6000', S[-1])
