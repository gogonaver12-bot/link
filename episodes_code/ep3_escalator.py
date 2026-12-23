"""에스컬레이터 편(2세대, 3D 도트). 단위 1 = 1mm. 옆 절개도(가까운 쪽 절반을 잘라냄).
실제 비율 근거
  경사 30°, 속도 0.5m/s, 폭 1000mm, 평평한 계단 2개, 꺾임 반지름 위·아래 1050mm (KONE 설계 안내서, TK Elevator 설계 안내서)
  계단 깊이 400mm (Elevator World: 'A typical step depth ... is 400 mm') → 30°에서 단 높이 400·sin30 = 200mm
  트러스 깊이 1050mm, 구덩이 1150mm, 체인 롤러 지름 75mm (TK velino/tugela)
  스텝 체인 피치 133.33mm(계단 하나에 3마디), 구동 스프로킷 16이빨 → 반지름 16·133.33/2π ≈ 340mm
  층 높이 3,000mm로 그림. 고리 길이를 계단 53개(= 53·400mm)에 딱 맞게 평평한 구간 길이를 계산함.
움직임: 계단은 체인 롤러(앞바퀴)가 체인에 붙어 끌려가고, 뒷바퀴는 따로 놓인 둘째 선로를 탄다.
  뒷바퀴 선로 = 체인 선로를 (-280, -100)mm 옮긴 모양 → 계단은 기울지 않고 평행 이동만 함(위 구간).
  경사에서는 뒷바퀴 선로가 같은 x에서 체인 선로보다 62mm 위, 평지에서는 100mm 아래 → 꼭대기에서 뒷바퀴가 내려가며 계단이 납작해짐.
  스프로킷을 돌 때 계단은 통째로 180° 돌아 뒤집히고, 아래 귀환 구간을 거꾸로 달린다.
노래: beats/s-escalator 85bpm 13마디(약 36.7초). 한 사이클 = 계단 한 칸(400mm) 지나감, slow=1이면 1박."""
import numpy as np, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import *
from PIL import Image, ImageDraw, ImageFont

ENGINE3 = True
SCENE_Y = 120
NEXT_TEXT = "다음 원리: 차단기는 왜 '탁' 내려갈까?"
BPM = 85.0
BEAT = 60 / BPM
SPEED = 500.0                    # mm/s
PITCH = 400.0                    # 계단 한 칸(mm)
REAL_PERIOD = PITCH / SPEED      # 0.8초에 한 칸
CYCLE_BEATS = 1
SLOW_REAL = REAL_PERIOD / (CYCLE_BEATS * BEAT)   # 1.13 → 실제 속도
def slow_label(slow): return f'1/{slow * CYCLE_BEATS * BEAT / REAL_PERIOD:.1f} 속도'   # slow 2 → 1/1.8, slow 4 → 1/3.5

TC = {'chain': (200, 150, 30), 'trail': (30, 150, 170), 'sprk': (200, 80, 40), 'comb': (200, 160, 20),
      'flip': (200, 50, 60), 'rail': (60, 150, 70), 'flat': (110, 90, 200)}
SEGMENTS = [
    dict(id='real', bars=1, slow=SLOW_REAL, label='실제 속도', sub='0.5m/s · 30° · 폭 1m',
         caps=[(0, '계단은 어디로', '사라질까?', '0.5 m/s. Where do the steps go?')]),
    dict(id='loop', bars=2, slow=2, label=slow_label(2), sub='절개도 · 층 높이 3m',
         caps=[(0, '계단 53개가', '사슬 고리에 줄줄이', '53 steps on one loop chain'),
               (4, '꼭대기 모터가', '톱니바퀴로 감는다', 'A motor turns the top sprocket')],
         tags=[(0, 4, '스텝 체인|STEP CHAIN', TC['chain']), (4, 8, '구동 스프로킷|DRIVE SPROCKET', TC['sprk'])]),
    dict(id='wheels', bars=2, slow=4, label=slow_label(4), sub='계단 바퀴 확대',
         caps=[(0, '계단마다 바퀴 2쌍', '선로도 2줄', '2 wheel pairs, 2 tracks'),
               (4, '두 선로 높이 차가', '계단을 수평으로', 'The track gap keeps steps level')],
         tags=[(0, 4, '체인 롤러|CHAIN ROLLER', TC['chain']), (4, 8, '뒷바퀴 선로|TRAILING TRACK', TC['trail'])]),
    dict(id='flat', bars=2, slow=4, label=slow_label(4), sub='위층 도착 구간',
         caps=[(0, '꼭대기에선 뒷바퀴', '선로가 쑥 내려가', 'Up top the trailing track dips'),
               (4, '계단이 납작한', '바닥으로 변신!', 'Steps flatten into a floor')],
         tags=[(0, 4, '계단 펴짐|FLATTENING', TC['flat']), (4, 8, '콤 플레이트|COMB PLATE', TC['comb'])]),
    dict(id='under', bars=2, slow=2, label=slow_label(2), sub='바닥 밑 · 스프로킷',
         caps=[(0, '반전! 계단은', '통째로 뒤집혀', 'Twist: each step flips over'),
               (4, '바닥 밑으로', '거꾸로 돌아간다', 'and rides back upside down')],
         tags=[(0, 4, '180° 회전|FLIP', TC['flip']), (4, 8, '귀환 구간|RETURN RUN', TC['flip'])]),
    dict(id='rail', bars=2, slow=2, label=slow_label(2), sub='손잡이 · 같은 모터',
         caps=[(0, '손잡이도 같은 모터', '계단과 같은 속도', 'Handrail runs in sync'),
               (4, '폭 1m면 1시간에', '6,000명을 나른다', 'Up to 6,000 people an hour')],
         tags=[(0, 8, '핸드레일|HANDRAIL', TC['rail'])]),
    dict(id='sum', bars=1, slow=2, label=slow_label(2), sub='보이는 계단 vs 숨은 계단',
         caps=[(0, '계단 53개 중', '31개는 늘 숨어 있다', '31 of 53 steps are always hidden')]),
    dict(id='end', bars=1, slow=2, label='에스컬레이터', sub='계단 53개 · 고리 1개'),
]
SFX = {
    'real': [(0.0, 'click', 0.5)],
    'loop': [(0.0, 'tick', 0.6), (0.5, 'buzz', 0.35)],
    'wheels': [(0.0, 'click', 0.6), (0.25, 'tick', 0.45), (0.5, 'tick', 0.55), (0.75, 'tick', 0.45)],
    'flat': [(0.0, 'clunk', 0.45), (0.25, 'tick', 0.4), (0.5, 'click', 0.6), (0.75, 'tick', 0.4)],
    'under': [(0.0, 'whoosh', 0.55), (0.5, 'clunk', 0.6)],
    'rail': [(0.0, 'hiss', 0.35), (0.5, 'tick', 0.5)],
    'sum': [(0.0, 'click', 0.5), (0.5, 'click', 0.5)],
    'end': [(0.0, 'whoosh', 0.3), (0.5, 'click', 0.45)],
}

# =====================================================================
# 재료
# =====================================================================
M = dict(MATS)
M.update({
    'step':  ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),
    'stepl': ramp('262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff'),
    'hl':    ramp('3e2731', 'a22633', 'e43b44', 'f77622', 'feae34', 'fee761'),
    'yel':   ramp('733e39', 'be4a2f', 'f77622', 'feae34', 'fee761', 'ffffff'),
    'trkA':  ramp('3e2731', '733e39', 'be8a3a', 'feae34', 'fee761', 'ffffff'),
    'trkB':  ramp('193c3e', '124e89', '0099db', '2ce8f5', '86c8f0', 'ffffff'),
    'trk':   ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),
    'gearm': ramp('181425', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff'),
    'truss': ramp('0e1022', '141832', '1c2240', '28335a', '3a4a78', '5a6988'),
    'chord': ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),
    'slab':  ramp('262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'dfe6f0'),
    'cutf':  ramp('3e2731', '5a3a3a', '733e39', 'b86f50', 'e4a672', 'ead4aa'),
    'plate': ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),
    'rub':   ramp('08080c', '101016', '181425', '262b44', '3a4466', '5a6988'),
    'motor': ramp('0a1636', '124e89', '2f6db8', '0099db', '86c8f0', 'ffffff'),
    'rail':  ramp('08080c', '101016', '181425', '262b44', '3e8948', '63c74d'),
    'clad':  ramp('262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff'),
    'mat':   ramp('080b18', '0e1326', '141b34', '1a2442', '222e54', '2e3c6a'),
})
M['_shiny'] = set(MATS['_shiny']) | {'gearm', 'stepl', 'clad', 'trkA'}

# =====================================================================
# 치수(mm)
# =====================================================================
RISE = 3000.0
ANG = math.radians(30)
R_UP, R_LO = 1050.0, 1050.0
AXL = 110.0                         # 체인 롤러 축이 디딤판 윗면보다 110mm 아래
LINK = PITCH / 3                    # 스텝 체인 피치 133.33mm
NT = 16
R_SP = NT * LINK / (2 * math.pi)    # 339.5mm
DD = 2 * R_SP                       # 위·아래 줄 간격
NSTEP = 53
RR = 37.5                           # 롤러 반지름(지름 75mm)
DTR = np.array([-280.0, -100.0])    # 뒷바퀴 = 체인 롤러 + DTR (계단 좌표)
Z_CH, Z_TR, Z_STEP = 560.0, 520.0, 495.0
STEP_POLY = [(-330, 110), (70, 110), (70, 82), (32, -22), (-8, -40), (-262, -128), (-330, -96)]

def _upper(flat_lo, flat_up, ds=4.0):
    """위 구간(체인 롤러 축의 길): 아래층 평지 → 오목 꺾임 → 30° 경사 → 볼록 꺾임 → 위층 평지."""
    inc = (RISE - 2 * R_UP * (1 - math.cos(ANG))) / math.sin(ANG)
    pts, phi = [], []
    def add(p, a):
        pts.append(p); phi.append(a)
    y0 = -AXL
    for x in np.arange(-flat_lo, 0, ds): add((x, y0), 0.0)
    n = int(R_LO * ANG / ds)
    for k in range(n):
        a = ANG * k / n; add((R_LO * math.sin(a), y0 + R_LO * (1 - math.cos(a))), a)
    p1 = np.array([R_LO * math.sin(ANG), y0 + R_LO * (1 - math.cos(ANG))])
    for d in np.arange(0, inc, ds): add(tuple(p1 + d * np.array([math.cos(ANG), math.sin(ANG)])), ANG)
    p2 = p1 + inc * np.array([math.cos(ANG), math.sin(ANG)])
    c2 = p2 + R_UP * np.array([math.sin(ANG), -math.cos(ANG)])
    n = int(R_UP * ANG / ds)
    for k in range(n):
        a = ANG * (1 - k / n); add((c2[0] - R_UP * math.sin(a), c2[1] + R_UP * math.cos(a)), a)
    xf = c2[0]; ytop = RISE - AXL
    for x in np.arange(xf, xf + flat_up + 1e-6, ds): add((x, ytop), 0.0)
    return np.array(pts), np.array(phi), xf

def _build():
    # 고리 길이를 계단 53개에 딱 맞춤(평평한 구간 길이 F/2씩)
    def loop_len(F):
        P, _, _ = _upper(F, F)
        d = np.hypot(*np.diff(P, axis=0).T)
        return 2 * d.sum() + 2 * math.pi * R_SP
    F = 1000.0
    for _ in range(4):
        F += (NSTEP * PITCH - loop_len(F)) / 4
    P, PH, xf = _upper(F, F)
    nr = np.stack([np.sin(PH), -np.cos(PH)], 1)          # 진행 방향 오른쪽(아래) 법선
    ret = (P + DD * nr)[::-1]
    def semi(c, a0, a1, n=240):
        a = np.linspace(a0, a1, n)
        return np.stack([c[0] + R_SP * np.cos(a), c[1] + R_SP * np.sin(a)], 1)
    ct = np.array([P[-1, 0], P[-1, 1] - R_SP]); cb = np.array([P[0, 0], P[0, 1] - R_SP])
    top = semi(ct, math.pi / 2, -math.pi / 2)[1:-1]
    bot = semi(cb, -math.pi / 2, -3 * math.pi / 2)[1:-1]
    pieces = [P, top, ret, bot]
    th = [np.zeros(len(P)), np.linspace(0, -math.pi, len(top) + 2)[1:-1], np.full(len(ret), -math.pi), np.linspace(-math.pi, -2 * math.pi, len(bot) + 2)[1:-1]]
    X = np.vstack(pieces); TH = np.concatenate(th)
    Xc = np.vstack([X, X[:1]])
    S = np.r_[0, np.cumsum(np.hypot(*np.diff(Xc, axis=0).T))]
    return dict(P=P, PH=PH, nr=nr, ret=ret, X=X, TH=TH, S=S[:-1], L=S[-1], ct=ct, cb=cb, F=F, xf=xf, nU=len(P))
G = _build()
LOOP = G['L']
XL0, XR0 = G['P'][0, 0], G['P'][-1, 0]
XF = G['xf']                        # 위층 평지 시작 x
X_COMB = XR0 - 430.0                # 위층 콤 끝
X_COMB_LO = XL0 + 430.0
X_END = XR0 + 1350.0                # 트러스 위 끝
X_BEG = XL0 - 750.0
UPPER_LEN = G['S'][G['nU'] - 1]

def pose(s):
    """고리 위 거리 s → (x, y, 계단 회전각)."""
    s = np.mod(s, LOOP)
    Sx = np.r_[G['S'], LOOP]; X = np.vstack([G['X'], G['X'][:1]]); TH = np.r_[G['TH'], -2 * math.pi]
    return np.interp(s, Sx, X[:, 0]), np.interp(s, Sx, X[:, 1]), np.interp(s, Sx, TH)

def xy_on_upper(x):
    P = G['P']; return np.interp(x, P[:, 0], P[:, 1])

def s_of_upper_x(x):
    P = G['P']; return np.interp(x, P[:, 0], G['S'][:G['nU']])

# 보이는 계단: 아래 콤에서 위 콤까지(디딤판 앞 끝 기준)
VIS_LEN = s_of_upper_x(X_COMB) - s_of_upper_x(X_COMB_LO)
N_VIS = VIS_LEN / PITCH

# =====================================================================
# 도형 도구
# =====================================================================
def strip(pts, half_t, z0, z1, mat, normal=None, **kw):
    """xy 꺾은선을 따라 두께(법선 방향 ±half_t) · z 폭(z0~z1)인 띠."""
    pts = np.asarray(pts, float)
    if normal is None:
        d = np.gradient(pts, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
        normal = np.stack([-d[:, 1], d[:, 0]], 1)
    a = pts + half_t * normal; b = pts - half_t * normal
    n = len(pts); V = []
    for (q, z) in ((a, z0), (a, z1), (b, z1), (b, z0)):
        V.append(np.c_[q, np.full(n, z)])
    V = np.vstack(V); F = []
    for i in range(n - 1):
        for r in range(4):
            r2 = (r + 1) % 4
            p, q_, w, v = r * n + i, r * n + i + 1, r2 * n + i + 1, r2 * n + i
            F += [(p, q_, w), (p, w, v)]
    for (i, s) in ((0, -1), (n - 1, 1)):
        F += [(0 * n + i, 1 * n + i, 2 * n + i), (0 * n + i, 2 * n + i, 3 * n + i)]
    return Mesh(V, F, mat, **kw)

def ring_poly(r0, r1, n=24):
    return [(r1 * math.cos(a), r1 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]

def gear_poly(z, rp_, ht=30.0, phase=0.0):
    pts = []; p = 2 * math.pi / z
    for k in range(z):
        a = phase + k * p
        for (r, f) in ((rp_ - ht * 0.6, 0.0), (rp_ - ht * 0.6, 0.18), (rp_ + ht * 0.55, 0.38), (rp_ + ht * 0.55, 0.62), (rp_ - ht * 0.6, 0.82)):
            pts.append((r * math.cos(a + f * p), r * math.sin(a + f * p)))
    return pts

def zcyl(r, z0, z1, n, mat, **kw):
    """z축 방향 원기둥."""
    return cyl(r, z1 - z0, n, mat, y0=z0, **kw).xf(Rx(math.pi / 2))

def place(ms, Mx): return [m.xf(Mx) for m in ms]

_CACHE = {}
def cached(key, fn):
    if key not in _CACHE: _CACHE[key] = fn()
    return _CACHE[key]

# =====================================================================
# 고정 부품
# =====================================================================
CLIP_NEAR = [((0, 0, 1), 0.0)]       # 가까운 쪽 절반 잘라냄(건물·트러스·바닥판)

def truss_poly():
    P, nr = G['P'], G['nr']
    top = P + np.array([0, 300.0])
    bot = P + 1180.0 * nr
    top = np.vstack([[X_BEG, top[0, 1]], top[::8], [X_END, top[-1, 1]]])
    bot = np.vstack([[X_BEG, bot[0, 1]], bot[::8], [X_END, bot[-1, 1]]])
    return np.vstack([top, bot[::-1]])

def statics(mode):
    ms = []
    def wallp(Pw):
        gx = np.abs(((Pw[:, 0] / 1500) + 0.5) % 1 - 0.5) < 0.012
        gy = np.abs(((Pw[:, 1] / 1200) + 0.5) % 1 - 0.5) < 0.012
        return np.where(gx | gy, -2, 0)
    ms.append(box(30000, 14000, 40, 'wall', pattern=wallp, outline=False, oid=901).xf(T(3000, 1000, -2600)))
    for i, x in enumerate((-2800, 900, 4600, 8300)):
        ms.append(box(2200, 2600, 20, 'win', emit=True, pattern=lambda Pw: city(Pw / 900.0), oid=910 + i, outline=False).xf(T(x, RISE + 2200, -2570)))
    # 바닥(아래층)·위층 슬래브: 단면(빗금)으로
    cl = CLIP_NEAR if mode == 'cut' else None
    gp = lambda Pw: np.where(np.abs(((Pw[:, 0] / 600) + 0.5) % 1 - 0.5) < 0.03, -2, -1)
    pit0, pit1 = X_BEG - 150, XL0 + 1300
    ms.append(box(pit0 - (-9000), 1600, 3200, 'slab', clip=cl, cap='cutf', oid=100, pattern=gp).xf(T((pit0 - 9000) / 2, -800, 0)))
    ms.append(box(14000, 1600, 3200, 'slab', clip=cl, cap='cutf', oid=100, pattern=gp).xf(T(pit1 + 7000, -800, 0)))
    ms.append(box(pit1 - pit0, 450, 3200, 'slab', clip=cl, cap='cutf', oid=100).xf(T((pit0 + pit1) / 2, -1150 - 225, 0)))
    # 위층: 트러스 끝 오른쪽 슬래브 + 받침
    ms.append(box(9000, 350, 3200, 'slab', clip=cl, cap='cutf', oid=101, pattern=gp).xf(T(X_END + 150 + 4500, RISE - 175, 0)))
    ms.append(box(300, 1150, 3200, 'slab', clip=cl, cap='cutf', oid=101).xf(T(X_END + 150, RISE - 575, 0)))
    # 트러스: 먼 쪽 판(격자)
    def lattice(Pw):
        a = np.abs((((Pw[:, 0] + Pw[:, 1] * 0.9) / 900) + 0.5) % 1 - 0.5) < 0.05
        b = np.abs((((Pw[:, 0] - Pw[:, 1] * 0.9) / 900) + 0.5) % 1 - 0.5) < 0.05
        v = np.abs(((Pw[:, 0] / 900) + 0.5) % 1 - 0.5) < 0.035
        return np.where(a | b | v, 0, -2)
    tp = truss_poly()
    ms.append(extrude(tp, 30, 'truss', pattern=lattice, outline=False, oid=110).xf(T(0, 0, -640)))
    P, nr = G['P'], G['nr']
    for z in ((-640, 640) if mode == 'cut' else (-640, 640)):
        clz = None if z < 0 else (CLIP_NEAR if mode == 'cut' else None)
        if z > 0 and mode == 'cut':
            continue
        ms.append(strip(np.vstack([[X_BEG, P[0, 1] + 300], (P + np.array([0, 300.0]))[::6], [X_END, P[-1, 1] + 300]]), 45, z - 60, z + 60, 'chord', oid=111))
        bot = P + 1180 * nr
        ms.append(strip(np.vstack([[X_BEG, bot[0, 1]], bot[::6], [X_END, bot[-1, 1]]]), 45, z - 60, z + 60, 'chord', oid=111))
    # 가까운 쪽 트러스 위·아래 현(잘린 모습으로 굵은 선만)
    if mode == 'cut':
        bot = P + 1180 * nr
        ms.append(strip(np.vstack([[X_BEG, bot[0, 1]], bot[::6], [X_END, bot[-1, 1]]]), 40, 600, 700, 'chord', oid=112))
    else:
        clad = np.vstack([tp])
        ms.append(extrude(tp, 30, 'clad', oid=113, pattern=lambda Pw: np.where(np.abs(((Pw[:, 0] / 1200) + 0.5) % 1 - 0.5) < 0.01, -1, 0)).xf(T(0, 0, 660)))
    # 스커트(계단 옆 벽)·데크
    nose = P + np.array([70.0, 110.0])
    for zs in (-1, 1):
        if zs > 0 and mode == 'cut': continue
        ms.append(strip(nose[::6] + np.array([0, 60.0]), 70, zs * 505, zs * 530, 'clad', oid=120))
        ms.append(strip(nose[::6] + np.array([0, 210.0]), 35, zs * 520, zs * 610, 'clad', oid=121))
    # 위·아래 바닥판 + 콤
    clp = CLIP_NEAR if mode == 'cut' else None
    platep = lambda Pw: np.where((np.abs(((Pw[:, 0] / 120) + 0.5) % 1 - 0.5) < 0.12) | (np.abs(((Pw[:, 2] / 120) + 0.5) % 1 - 0.5) < 0.12), -1, 0)
    ms.append(box(X_END - X_COMB - 200, 40, 1300, 'plate', clip=clp, cap='dark', oid=130, pattern=platep).xf(T((X_COMB + 200 + X_END) / 2, RISE - 20, 0)))
    ms.append(box(X_COMB_LO - 200 - X_BEG, 40, 1300, 'plate', clip=clp, cap='dark', oid=131, pattern=platep).xf(T((X_COMB_LO - 200 + X_BEG) / 2, -20, 0)))
    for (xc, sgn, y) in ((X_COMB, 1, RISE), (X_COMB_LO, -1, 0.0)):
        ms.append(box(200, 40, 1000, 'chord', clip=clp, cap='dark', oid=132).xf(T(xc + sgn * 100, y - 20, 0)))
        teeth = [(0, 0), (-sgn * 70, -14), (-sgn * 70, -24), (0, -40)]
        ms.append(extrude([(x, yy) for (x, yy) in teeth] if sgn < 0 else [(x, yy) for (x, yy) in teeth][::-1], 1000, 'yel', clip=clp, cap='dark', oid=133)
                  .xf(T(xc, y, 0)))
    # 고정 축 받침(기둥처럼 보이는 브래킷)
    ct, cb = G['ct'], G['cb']
    for (c, oid) in ((ct, 140), (cb, 141)):
        ms.append(box(160, 900, 40, 'chord', oid=oid).xf(T(c[0], c[1] - 380, -620)))
    # 모터(위층 끝 기계실)
    mx, my = XR0 + 760, RISE - 820
    ms.append(box(520, 330, 360, 'motor', oid=150).xf(T(mx, my, 330)))
    ms.append(zcyl(150, 150, 520, 14, 'motor', oid=151).xf(T(mx - 360, my + 20, 0)))
    ms.append(box(80, 240, 420, 'chord', oid=152).xf(T(mx, my - 250, 330)))
    for k in range(6):
        ms.append(box(14, 300, 370, 'motor', oid=153).xf(T(mx - 200 + k * 80, my, 330)))
    return ms

# =====================================================================
# 움직이는 부품
# =====================================================================
def step_meshes(mat='step'):
    ms = [extrude(STEP_POLY, 2 * Z_STEP, mat, oid=None,
                  pattern=lambda Pw: np.where(((Pw[:, 2] / 50.0) % 1) < 0.35, -1, 0))]
    ms.append(box(30, 14, 2 * Z_STEP, 'yel', oid=None).xf(T(55, 104, 0)))           # 앞 끝 노란 선
    for zs in (-1, 1):
        ms.append(zcyl(RR, zs * Z_CH - 14, zs * Z_CH + 14, 10, 'rub', oid=None))     # 체인 롤러
        ms.append(zcyl(14, min(zs * Z_STEP, zs * Z_CH), max(zs * Z_STEP, zs * Z_CH), 6, 'gearm', oid=None))
        ms.append(zcyl(RR, zs * Z_TR - 12, zs * Z_TR + 12, 10, 'rub', oid=None).xf(T(DTR[0], DTR[1], 0)))  # 뒷바퀴
    return ms

def step_world(s, oid, mat='step'):
    x, y, th = pose(s)
    key = 'step_' + mat
    base = cached(key, lambda: step_meshes(mat))
    Mx = chain(T(x, y, 0), Rz(th))
    out = []
    for i, m in enumerate(base):
        mm = m.xf(Mx); mm.oid = oid * 10 + i if i else oid * 10
        mm.oid = oid if i == 0 else (oid * 10 + (1 if i == 1 else 2))
        out.append(mm)
    return out

def step_s(k, mt): return (mt * PITCH + k * PITCH) % LOOP

def rails():
    """선로: 체인 롤러 선로(위·귀환), 뒷바퀴 선로(위·귀환)."""
    P, nr = G['P'], G['nr']
    off = RR + 8
    sel = slice(20, -20)
    upA = P + off * nr; reA = P + (DD + off) * nr
    upB = P + DTR + off * nr; reB = P + DD * nr - DTR + off * nr
    out = {}
    for name, pts, z in (('upA', upA, Z_CH), ('reA', reA, Z_CH), ('upB', upB, Z_TR), ('reB', reB, Z_TR)):
        out[name] = (pts[sel][::5], z)
    return out

def rail_meshes(hiA=False, hiB=False, near=True):
    ms = []
    for name, (pts, z) in rails().items():
        mat = 'trk'
        if name.endswith('A') and hiA: mat = 'trkA'
        if name.endswith('B') and hiB: mat = 'trkB'
        for zs in ((-1, 1) if near else (-1,)):
            ms.append(strip(pts, 8, zs * z - 16, zs * z + 16, mat, oid=160 + (0 if name.endswith('A') else 1) + (zs > 0) * 2))
    return ms

def sprockets(theta, hi=False):
    ms = []
    gp = cached('gp', lambda: gear_poly(NT, R_SP, 36))
    for (c, sgn, oid) in ((G['ct'], 1, 170), (G['cb'], 1, 172)):
        for zs in (-1, 1):
            g = extrude(gp, 26, 'hot' if (hi and oid == 170) else 'gearm', oid=oid + (zs > 0),
                        pattern=lambda Pw: np.full(len(Pw), 0))
            ms.append(g.xf(chain(T(c[0], c[1], zs * Z_CH), Rz(theta))))
            ms.append(zcyl(70, zs * Z_CH - 22, zs * Z_CH + 22, 12, 'steel', oid=174).xf(T(c[0], c[1], 0)))
        ms.append(zcyl(45, -Z_CH, Z_CH + 120, 12, 'steel', oid=175).xf(T(c[0], c[1], 0)))
    # 구동 체인 휠(주축 쪽, 가까운 끝)
    c = G['ct']
    g2 = extrude(gear_poly(24, 250, 22), 24, 'hot' if hi else 'gearm', oid=176)
    ms.append(g2.xf(chain(T(c[0], c[1], Z_CH + 100), Rz(theta * R_SP / R_SP))))
    mx, my = XR0 + 760 - 360, RISE - 820 + 20
    g3 = extrude(gear_poly(10, 105, 20), 24, 'gearm', oid=177)
    ms.append(g3.xf(chain(T(mx, my, Z_CH + 100), Rz(theta * 250 / 105))))
    ms.append(zcyl(30, 150, Z_CH + 120, 8, 'steel', oid=178).xf(T(mx, my, 0)))
    return ms

M['hot'] = ramp('733e39', 'be4a2f', 'f77622', 'feae34', 'fee761', 'ffffff')

# ---------- 손잡이 ----------
def handrail_loop():
    P = G['P']
    a, b = X_COMB_LO - 700 + 250, X_COMB + 700 - 250
    sel = (P[:, 0] >= a) & (P[:, 0] <= b)
    top = P[sel][::4] + np.array([70.0, 110 + 900.0])
    ph = G['PH'][sel][::4]
    nr = np.stack([np.sin(ph), -np.cos(ph)], 1)
    ret = (top + 500 * nr)[::-1]
    def semi(c, a0, a1, n=30):
        aa = np.linspace(a0, a1, n)
        return np.stack([c[0] + 250 * np.cos(aa), c[1] + 250 * np.sin(aa)], 1)
    ct = top[-1] + np.array([0, -250.0]); cb = top[0] + np.array([0, -250.0])
    loop = np.vstack([top, semi(ct, math.pi / 2, -math.pi / 2)[1:-1], ret, semi(cb, -math.pi / 2, -3 * math.pi / 2)[1:-1]])
    Lc = np.vstack([loop, loop[:1]])
    S = np.r_[0, np.cumsum(np.hypot(*np.diff(Lc, axis=0).T))]
    return loop, S, ct, cb, len(top)
HR = handrail_loop()

def handrail_meshes(near=False):
    loop, S, ct, cb, nt = HR
    ms = []
    for zs in ((-1, 1) if near else (-1,)):
        Lc = np.vstack([loop, loop[:2]])
        ms.append(strip(Lc, 28, zs * 560 - 40, zs * 560 + 40, 'rail', oid=180 + (zs > 0)))
        ms.append(zcyl(250 - 40, zs * 560 - 30, zs * 560 + 30, 20, 'gearm', oid=182).xf(T(ct[0], ct[1], 0)))
    return ms

def hr_point(s):
    loop, S, *_ = HR
    Lc = np.vstack([loop, loop[:1]])
    s = np.mod(s, S[-1])
    return np.interp(s, S, Lc[:, 0]), np.interp(s, S, Lc[:, 1])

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

def rend(static_key, ms, cam):
    st = cached('S_' + static_key, lambda: [_scale(m) for m in statics(static_key)])
    out = list(st) + [_scale(m) for m in ms if m is not None]
    fr = render(out, cam.inner, M, bg=BG)
    fr.cam = cam
    return fr

def pshot(target, yaw, elev, ppu, dist=20000.0):
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    return (tuple(np.asarray(target, float) + d * dist), tuple(target), 240.0 / ppu)
def lift_shot(sh, px):
    """샷을 화면에서 px칸 위로(음수면 아래로) 평행 이동."""
    e = np.asarray(sh[0], float); tg = np.asarray(sh[1], float); o_ = sh[2]
    f = (tg - e) / np.linalg.norm(tg - e); r = np.cross(f, (0.0, 1.0, 0.0)); r /= np.linalg.norm(r); up = np.cross(r, f)
    w = px / (240.0 / o_)
    return (tuple(e - up * w), tuple(tg - up * w), o_)
def camof(sh): return MCam(sh[0], sh[1], sh[2])
def cam_lerp(a, b, k):
    e = ease(k); return MCam(lerp(a[0], b[0], e), lerp(a[1], b[1], e), float(lerp(a[2], b[2], e)))
def drift(sh, t, ax=20.0, ay=14.0):
    e, tg, o_ = sh
    o = np.array([ax * math.sin(t * 0.7), ay * math.sin(t * 0.53 + 1.0), 0.0])
    return (tuple(np.asarray(e) + o), tuple(np.asarray(tg) + o), o_)

EL = 14.4775
SHOT0 = {
    'open':  pshot((X_COMB - 150, RISE - 700, -150.0), -45, 30, 0.085),
    'ov':    pshot((3300.0, 1100.0, 0.0), -45, 30, 0.028),
    'top':   pshot((XF - 60, RISE - 380, 0.0), 0, EL, 0.105),
    'under': pshot((XR0 - 200, RISE - 520, 0.0), 0, EL, 0.085),
    'rail':  pshot((XF - 900, RISE - 200, 0.0), -45, 30, 0.06),
}
SHOT = dict(SHOT0)
SHOT['ov'] = lift_shot(SHOT0['ov'], -44)
SHOT['open'] = lift_shot(SHOT0['open'], -16)

# =====================================================================
# 2D 덧그림(기어박스 편과 같은 도구)
# =====================================================================
FONTDIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts')
_F11 = ImageFont.truetype(os.path.join(FONTDIR, 'Galmuri11-Bold.ttf'), 11)
_F9 = ImageFont.truetype(os.path.join(FONTDIR, 'Galmuri9.ttf'), 9)
_F11R = ImageFont.truetype(os.path.join(FONTDIR, 'Galmuri11.ttf'), 11)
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
            for r in _re.findall(r'[0-9.,]+|[^0-9.,]+', s):   # 굵은 11px는 5가 6처럼 보여서 숫자만 보통 글꼴을 한 칸 겹쳐 굵게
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

def P2(cam, p):
    s, _ = cam.proj(np.asarray(p, float)); return float(s[0]), float(s[1])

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

def arc_arrow(img, cxp, cyp, rx, ry, a0, a1, col):
    n = 16; A = np.linspace(a0, a1, n)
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

def thick_line(img, a, b, col, w=1):
    for o in range(w):
        line2(img, a[0], a[1] + o, b[0], b[1] + o, col)

def accent(cx): return math.exp(-cx.beat_since / 0.09)
def bidx(cx): return int(round((cx.u - cx.beat_since) / cx.beat))

# ---------- 체인(2D 선, 깊이 확인) ----------
def draw_chain(fr, mt, zs=(1, -1), col_hi=None):
    s0 = (mt * PITCH) % LOOP
    n = int(round(LOOP / LINK))
    ss = (s0 + np.arange(n + 1) * LINK) % LOOP
    x, y, _ = pose(ss)
    for z in zs:
        P = np.stack([x, y, np.full_like(x, z * Z_CH)], 1)
        for i in range(n):
            c_ = hx('8b9bb4') if i % 2 else hx('5a6988')
            if col_hi is not None: c_ = col_hi if i % 2 else col_hi * 0.7
            line3(fr, P[i] * 1.0, P[i + 1] * 1.0, c_)
        points(fr, P, hx('c0cbdc'), 1)

# line3/points는 렌더 단위(K)로 들어가야 하므로 포장
_line3, _points = line3, points
def line3(fr, P0, P1, col, depth=True, step=0.5):
    _line3(_FrK(fr), np.asarray(P0, float), np.asarray(P1, float), col, depth, step)
def points(fr, P, col, size=1, depth=True):
    _points(_FrK(fr), np.asarray(P, float), col, size, depth)
class _FrK:
    def __init__(self, fr): self.fr = fr; self.col = fr.col; self.z = fr.z; self.cam = fr.cam
    def __getattr__(self, k): return getattr(self.fr, k)

# =====================================================================
# 장면
# =====================================================================
def sp_theta(mt): return -(mt * PITCH) / R_SP   # 스프로킷 각(시계 방향)

def scene(mt, mode='cut', hl=None, step_mat=None, hiA=False, hiB=False, hi_sp=False, near_rail=False, skip_near=False):
    ms = []
    for k in range(NSTEP):
        s = step_s(k, mt)
        mat = 'step'
        if step_mat is not None: mat = step_mat(k, s)
        if hl is not None and k == hl: mat = 'hl'
        ms += step_world(s, 200 + k, mat)
    ms += rail_meshes(hiA, hiB, near=not skip_near)
    ms += sprockets(sp_theta(mt), hi_sp)
    ms += handrail_meshes(near=near_rail)
    return ms

def frame_of(cx, cam, mode='cut', blur=1, **kw):
    acc = None; fr = None
    for j in range(blur):
        mt = cx.mt + cx.dt_cyc * j / blur
        fr = rend(mode, scene(mt, mode, **kw), cam)
        acc = fr.col.copy() if acc is None else acc + fr.col
    fr.col = acc / blur
    return fr

def overlay_common(fr, cx, chain=True, zs=(1,)):
    if chain: draw_chain(fr, cx.mt, zs)
    # 손잡이 표시점(800mm마다 노란 점) — 계단과 같은 속도로
    loop, S, *_ = HR
    s0 = (cx.mt * PITCH) % S[-1]
    ss = s0 + np.arange(0, S[-1], 800.0)
    x, y = hr_point(ss)
    points(fr, np.stack([x, y, np.full_like(x, -560 + 45)], 1), hx('fee761'), 2)

def drive_chain_2d(fr, cam, mt):
    """모터 휠 → 주축 휠 구동 체인(가까운 쪽)."""
    c = G['ct']; mx, my = XR0 + 760 - 360, RISE - 820 + 20
    z = Z_CH + 100
    for (ra, rb) in ((250 + 8, 105 + 8),):
        d = np.array([mx - c[0], my - c[1]]); L = np.linalg.norm(d); u = d / L; nrm = np.array([-u[1], u[0]])
        for s in (1, -1):
            a = np.array([c[0], c[1]]) + s * ra * nrm; b = np.array([mx, my]) + s * rb * nrm
            line3(fr, (a[0], a[1], z), (b[0], b[1], z), hx('c0cbdc'))
            n = 10; off = ((mt * PITCH) % 80) / 80
            for i in range(n):
                q = a + (b - a) * ((i + off) / n)
                points(fr, (q[0], q[1], z), hx('5a6988'), 1)

def step_xy(k, mt, local=(0, 0)):
    x, y, th = pose(step_s(k, mt))
    c, s = math.cos(th), math.sin(th)
    return (x + c * local[0] - s * local[1], y + s * local[0] + c * local[1])

def k_at_s(target_s, mt):
    """target_s에 가장 가까운(그 뒤) 계단 번호."""
    best = None
    for k in range(NSTEP):
        d = (target_s - step_s(k, mt)) % LOOP
        if best is None or d < best[0]: best = (d, k)
    return best[1]

# ---------- 구간별 ----------
def mt_at(cx, t):
    return cx.ep.mech(t)[5]

def draw_real(cx, calm=False):
    k = min(1.0, cx.u / max(cx.seg_len, 1e-6))
    sh = SHOT['open']
    cam = MCam(sh[0], sh[1], sh[2] * (1 - (0.0 if calm else 0.05) * k))
    fr = frame_of(cx, cam, 'cut', blur=1 if calm else 2)
    img = fr.col
    overlay_common(fr, cx, zs=(1, -1))
    a = accent(cx)
    if a > 0.15 and (not calm or bidx(cx) == 0):
        bi = bidx(cx)
        p = [(X_COMB, RISE, 300), (X_COMB, RISE, -300), (G['ct'][0], G['ct'][1] + R_SP, Z_CH), (X_COMB, RISE, 0)][bi % 4]
        x, y = P2(cam, p); star(img, x, y, 2 + 6 * a)
    # 속도계
    x, y = P2(cam, (X_COMB - 1500, RISE - 900, 500))
    ntext(img, '0.5m/s', 60, 168, hx('feae34'), center=True, box=hx('feae34'))
    # 사라지는 곳 물음표
    x, y = P2(cam, (X_COMB + 80, RISE + 120, 0))
    if not calm: ntext(img, '?', x, y - 22 - (3 if a > 0.5 else 0), hx('fee761'), center=True, box=hx('feae34'))
    cx.tag_xy = None
    return img

def draw_loop(cx):
    db = cx.u / cx.beat; t = cx.t
    cam = camof(drift(SHOT['ov'], t, 30, 20))
    stage = 0 if db < 4 else 1
    up_end = s_of_upper_x(XR0)
    fr = frame_of(cx, cam, 'cut', hi_sp=(stage == 1), step_mat=lambda k, s: 'stepl' if s <= up_end else 'step')
    img = fr.col
    draw_chain(fr, cx.mt, (1,), col_hi=hx('feae34') if stage == 0 else None)
    drive_chain_2d(fr, cam, cx.mt)
    # 방향 화살표: 위 줄은 오른쪽 위로, 아래 줄은 왼쪽 아래로
    a1 = P2(cam, (1500, 700, 700)); a2 = P2(cam, (3200, 1700, 700))
    arrow2(img, a1[0], a1[1], a2[0], a2[1], hx('fee761'), 4, 1)
    b1 = P2(cam, (3800, 1000 - 900, 700)); b2 = P2(cam, (2100, 0 - 900, 700))
    arrow2(img, b1[0], b1[1], b2[0], b2[1], hx('86c8f0'), 4, 1)
    if stage == 1:
        c = G['ct']; x, y = P2(cam, (c[0], c[1], Z_CH))
        arc_arrow(img, x, y, R_SP * 0.028 * 0.71 + 6, R_SP * 0.028 * 0.95 + 6, -2.4, 0.6, hx('fee761'))
        mx, my = P2(cam, (XR0 + 760, RISE - 820, 600)); ntext(img, '모터', mx + 4, my + 12, hx('86c8f0'), center=True, box=hx('2f6db8'))
    a = accent(cx)
    if a > 0.15:
        bi = bidx(cx); c, b = G['ct'], G['cb']
        pts = [(c[0], c[1] + R_SP, Z_CH), (2600, xy_on_upper(2600) , Z_CH), (b[0], b[1] - R_SP, Z_CH), (XR0 + 760, RISE - 820, 600)]
        p = pts[bi % 4] if stage == 0 else [pts[0], pts[3]][bi % 2]
        x, y = P2(cam, p); star(img, x, y, 2 + 6 * a)
    # 계단 수
    n = NSTEP
    ntext(img, f'계단 {n}개', 135, 382, hx('ffffff'), center=True, box=hx('5a6988'))
    cx.tag_xy = (150, 160) if stage == 0 else (8, 160)
    return img

WHEEL_K = None
def follow_cam(cx, k_follow, ppu, local=(-130, 0), dy=0.0, lag_beats=0.0):
    x, y = step_xy(k_follow, mt_at(cx, cx.t), local)   # 카메라는 박 강세로 휘지 않은 시간으로 따라감(계단만 박에 '툭')
    return MCam(*pshot((x, y + dy, 0.0), 0, EL, ppu)[:2], 240.0 / ppu)

def draw_wheels(cx):
    seg = cx.seg; mt0 = mt_at(cx, seg['t0'])
    kf = k_at_s(s_of_upper_x(2300), mt0)
    db = cx.u / cx.beat
    cam = follow_cam(cx, kf, 0.16, dy=-60)
    fr = frame_of(cx, cam, 'cut', hl=kf, hiA=True, hiB=(db >= 4))
    img = fr.col
    draw_chain(fr, cx.mt, (1,), col_hi=hx('feae34'))
    A = step_xy(kf, cx.mt); B = step_xy(kf, cx.mt, DTR)
    pa = P2(cam, (A[0], A[1], Z_CH)); pb = P2(cam, (B[0], B[1], Z_TR))
    # 두 선로 높이 차 표시(같은 x에서)
    if db >= 4:
        xq = B[0]
        yA = xy_on_upper(xq) - (RR + 8); yB = B[1] - (RR + 8)
        q1 = P2(cam, (xq, yA, Z_CH)); q2 = P2(cam, (xq, yB, Z_TR))
        x0 = q1[0] - 16
        line2(img, x0, q1[1], x0, q2[1], hx('ffffff')); line2(img, x0 - 3, q1[1], x0 + 3, q1[1], hx('ffffff')); line2(img, x0 - 3, q2[1], x0 + 3, q2[1], hx('ffffff'))
        ntext(img, '62mm', x0 - 30, (q1[1] + q2[1]) / 2 - 6, hx('2ce8f5'), center=True, box=hx('0099db'))
    # 수평 표시(디딤판 위 수평선)
    T0 = step_xy(kf, cx.mt, (-330, 125)); T1 = step_xy(kf, cx.mt, (70, 125))
    t0 = P2(cam, (T0[0], T0[1], 0)); t1 = P2(cam, (T1[0], T1[1], 0))
    line2(img, t0[0] - 8, t0[1] - 6, t1[0] + 8, t1[1] - 6, hx('fee761'), dash=3)
    ntext(img, '수평 0°', (t0[0] + t1[0]) / 2, t0[1] - 22, hx('fee761'), center=True)
    a = accent(cx)
    if a > 0.15:
        p = pa if bidx(cx) % 2 == 0 else pb
        star(img, p[0], p[1], 2 + 6 * a, hx('fee761') if bidx(cx) % 2 == 0 else hx('2ce8f5'))
    ntext(img, '앞바퀴', pa[0] + 24, pa[1] + 12, hx('feae34'), center=True, box=hx('be8a3a'))
    ntext(img, '뒷바퀴', pb[0] + 6, pb[1] + 26, hx('2ce8f5'), center=True, box=hx('0099db'))
    cx.tag_xy = (8, 160)
    return img

def draw_flat(cx):
    db = cx.u / cx.beat
    cam = camof(drift(SHOT['top'], cx.t, 8, 6))
    seg = cx.seg; mt0 = mt_at(cx, seg['t0'])
    kf = k_at_s(s_of_upper_x(XF - 760), mt0)
    fr = frame_of(cx, cam, 'cut', hl=kf, hiA=True, hiB=True)
    img = fr.col
    draw_chain(fr, cx.mt, (1,))
    # 단 높이: 강조 계단과 바로 앞 계단의 높이 차
    k2 = (kf + 1) % NSTEP
    y1 = step_xy(kf, cx.mt)[1]; y2 = step_xy(k2, cx.mt)[1]
    hgt = max(0, int(round((y2 - y1) / 10.0)) * 10)
    T1 = step_xy(kf, cx.mt, (70, 110)); T2 = step_xy(k2, cx.mt, (-330, 110))
    p1 = P2(cam, (T1[0], T1[1], Z_STEP)); p2 = P2(cam, (T2[0], T2[1], Z_STEP))
    if hgt > 5:
        x0 = p1[0] + 4
        line2(img, x0, p1[1], x0, p2[1], hx('ffffff'))
    ntext(img, f'단 높이 {hgt}mm', 135, 392, hx('fee761') if hgt < 30 else hx('ffffff'), center=True, box=hx('5a6988'))
    # 콤 표시
    if db >= 4:
        x, y = P2(cam, (X_COMB, RISE + 10, 0))
        arrow2(img, x - 2, y - 30, x - 2, y - 6, hx('fee761'), 4, 1)
    a = accent(cx)
    if a > 0.15:
        bi = bidx(cx)
        if db >= 4 and bi % 2 == 1: x, y = P2(cam, (X_COMB, RISE, 300))
        else:
            B = step_xy(kf, cx.mt, DTR); x, y = P2(cam, (B[0], B[1], Z_TR))
        star(img, x, y, 2 + 6 * a, hx('2ce8f5') if not (db >= 4 and bi % 2 == 1) else None)
    cx.tag_xy = (8, 160)
    return img

def draw_under(cx):
    seg = cx.seg; mt0 = mt_at(cx, seg['t0'])
    kf = k_at_s(s_of_upper_x(X_COMB - 280), mt0)
    db = cx.u / cx.beat
    # 카메라: 강조 계단을 따라 스프로킷을 돌아 아래로(카메라는 휘지 않은 시간으로 부드럽게, 계단은 박에 '툭')
    x, y, _ = pose(step_s(kf, mt_at(cx, cx.t)))
    th = pose(step_s(kf, cx.mt))[2]
    ct = G['ct']
    tx = 0.55 * x + 0.45 * (ct[0] - 150); ty = 0.55 * y + 0.45 * (ct[1] - 150)
    cam = MCam(*pshot((tx, ty, 0.0), 0, EL, 0.115)[:2], 240.0 / 0.115)
    fr = frame_of(cx, cam, 'cut', hl=kf, hi_sp=True)
    img = fr.col
    draw_chain(fr, cx.mt, (1,))
    # 회전 각
    ang = int(round(-math.degrees(th)))
    ang = max(0, min(180, ang))
    ntext(img, f'회전 {ang}°', 135, 392, hx('fee761') if ang >= 175 else hx('ffffff'), center=True, box=hx('a22633'))
    c = P2(cam, (ct[0], ct[1], Z_CH)); r = R_SP * 0.115 + 10
    arc_arrow(img, c[0], c[1], r, r, -1.8, 1.4, hx('fee761'))
    if db >= 4:
        b1 = P2(cam, (ct[0] - 300, ct[1] - R_SP - 260, 700)); b2 = P2(cam, (ct[0] - 1300, ct[1] - R_SP - 260, 700))
        chevrons(img, b1[0], b1[1], b2[0], b2[1], cx.t, hx('f6757a'), gap=10, size=4)
        ntext(img, '거꾸로!', (b1[0] + b2[0]) / 2, b1[1] + 10, hx('f6757a'), center=True)
    a = accent(cx)
    if a > 0.15:
        P_ = step_xy(kf, cx.mt, (-130, 110)); x_, y_ = P2(cam, (P_[0], P_[1], 0))
        star(img, x_, y_, 2 + 6 * a)
    cx.tag_xy = (8, 160)
    return img

def draw_rail(cx):
    db = cx.u / cx.beat
    k = min(1.0, cx.u / cx.seg_len)
    sh = SHOT['rail']
    sh2 = pshot((XF - 1700, RISE - 700, 0.0), -45, 30, 0.06)
    cam = cam_lerp(sh, sh2, ease(k)) if True else camof(sh)
    seg = cx.seg; mt0 = mt_at(cx, seg['t0'])
    kf = k_at_s(s_of_upper_x(XF - 2600), mt0)
    fr = frame_of(cx, cam, 'full', hl=kf, near_rail=True, skip_near=True)
    img = fr.col
    # 손잡이 표시점(가까운 쪽) — 계단 강조와 나란히 움직임
    loop, S, *_ = HR
    s0 = (cx.mt * PITCH) % S[-1]
    ss = s0 + np.arange(0, S[-1], 800.0)
    x, y = hr_point(ss)
    points(fr, np.stack([x, y, np.full_like(x, 560 + 45)], 1), hx('fee761'), 2)
    # 강조 계단 바로 위 손잡이 점(같이 감)
    A = step_xy(kf, cx.mt, (70, 110))
    hp = P2(cam, (A[0], A[1] + 900 + 30, 560)); sp = P2(cam, (A[0], A[1] + 20, 400))
    line2(img, hp[0], hp[1] + 4, sp[0], sp[1] - 4, hx('ffffff'), dash=2)
    ntext(img, '0.5m/s', hp[0], hp[1] - 22, hx('63c74d'), center=True, box=hx('3e8948'))
    ntext(img, '0.5m/s', sp[0] + 4, sp[1] + 8, hx('feae34'), center=True, box=hx('be8a3a'))
    if db >= 4:
        ntext(img, '1시간 6,000명', 135, 392, hx('ffffff'), center=True, box=hx('5a6988'))
    a = accent(cx)
    if a > 0.15:
        p = hp if bidx(cx) % 2 == 0 else sp
        star(img, p[0], p[1], 2 + 6 * a)
    cx.tag_xy = (150, 160)
    return img

def draw_sum(cx):
    cam = camof(drift(SHOT['ov'], cx.t, 30, 20))
    def sm(k, s):
        x, y, th = pose(s)
        vis = (s_of_upper_x(X_COMB_LO) - 40 <= s <= s_of_upper_x(X_COMB))
        return 'stepl' if vis else 'hl'
    fr = frame_of(cx, cam, 'cut', step_mat=sm)
    img = fr.col
    draw_chain(fr, cx.mt, (1,))
    nv = sum(1 for k in range(NSTEP) if s_of_upper_x(X_COMB_LO) - 40 <= step_s(k, cx.mt) <= s_of_upper_x(X_COMB))
    x0, y0, x1, y1 = 30, 368, 240, 400
    panel(img, x0, y0, x1, y1, edge=hx('feae34'))
    ntext(img, f'보임 {nv}', 80, y0 + 10, hx('c0cbdc'), center=True)
    ntext(img, f'숨음 {NSTEP - nv}', 190, y0 + 10, hx('f6757a'), center=True)
    a = accent(cx)
    if a > 0.15:
        bi = bidx(cx)
        p = [(X_COMB + 300, RISE - 500, 700), (2500, xy_on_upper(2500) - 900, 700), (XL0, -900, 700), (2500, xy_on_upper(2500) + 200, 700)][bi % 4]
        x, y = P2(cam, p); star(img, x, y, 2 + 6 * a, hx('f6757a') if bi % 4 < 3 else None)
    cx.tag_xy = None
    return img

def draw_end(cx):
    return draw_real(cx, calm=True)

DRAW = {'real': draw_real, 'loop': draw_loop, 'wheels': draw_wheels, 'flat': draw_flat, 'under': draw_under,
        'rail': draw_rail, 'sum': draw_sum, 'end': draw_end}

def draw3(cx):
    return DRAW[cx.seg['id']](cx)

if __name__ == '__main__':
    print('loop', LOOP, 'F', G['F'], 'XL0', XL0, 'XR0', XR0, 'XF', XF, 'R_SP', R_SP, 'vis', VIS_LEN, N_VIS, 'upper', UPPER_LEN)
