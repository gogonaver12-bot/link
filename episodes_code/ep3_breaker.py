"""배선용 차단기(MCB) 편(2세대, 3D 도트). 단위 1 = 1mm, 실제 비율.
몸통: 폭 17.5mm(1모듈 18mm) x 높이 88mm x 깊이 69mm(ABB S201 기준), 앞면 45mm, TH35 DIN 레일.
옆에서 본 절개도(z>0 반쪽을 잘라냄). x = 깊이(앞 +x, 레일 쪽 -x), y = 높이(위 = 전원 단자), z = 폭.
전기 길: 위 단자 → 자석 코일 → 고정 접점 → 움직이는 접점(팔) → 꼰선 → 바이메탈 → 아래 단자.
과부하: 바이메탈이 데워져 천천히 휨 → 밀대가 트립 바를 밀어 걸쇠 풀림 → 스프링이 접점을 '탁' 엶.
단락: 코일 자기장이 플런저를 순간 끌어당김 → 핀이 접점 팔을 침 + 트립 바를 돌림 → 아크는 소호실 철판에서 쪼개져 꺼짐.
누전: 영상변류기(ZCT)가 들어간 전류와 나온 전류의 차이를 봄(30mA, 0.03초).
구조 배치는 원리 설명용으로 단순화(제조사마다 배치가 다름).
비트 beats/s-breaker 85bpm 13마디. CYCLE_BEATS=4."""
import numpy as np, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import *
from PIL import Image, ImageDraw, ImageFont

ENGINE3 = True
SCENE_Y = 120
NEXT_TEXT = '다음 원리: 전자레인지 가운데는 왜 차가울까?'
BPM = 85.0
BEAT = 60 / BPM
HALF = 1 / 120                  # 60Hz 반 주기 = 8.33ms (단락 때 이 안에 끊음)
REAL_PERIOD = HALF
CYCLE_BEATS = 4

TC = {'term': (90, 105, 136), 'coil': (196, 96, 30), 'cont': (140, 150, 170), 'arc': (200, 150, 20), 'bim': (190, 74, 47),
      'trip': (30, 140, 120), 'hdl': (58, 68, 102), 'path': (200, 150, 20), 'hot': (210, 70, 40), 'mag': (40, 110, 200),
      'rcd': (104, 56, 108), 'ok': (62, 137, 72)}
SEGMENTS = [
    dict(id='real', bars=1, slow=1, label='실제 속도', sub='배선용 차단기 · 폭 18mm',
         caps=[(0, '합선 땐 8.3ms', "'탁!' 왜 내려갈까?", 'Short circuit? Off in under 8.3 ms')]),
    dict(id='parts', bars=2, slow=1, label='반으로 자르면', sub='절개도 · 실제 비율(88 x 69mm)',
         caps=[(0, '반으로 잘라 보면', '전기 길은 딱 한 줄', 'One path for the current'),
               (4, '길 위에 지키는', '장치가 세 개', 'Three guards on the path')],
         tags=[(0, 1, '단자|TERMINAL', TC['term']), (1, 2, '자석 코일|MAGNETIC COIL', TC['coil']), (2, 3, '접점|CONTACTS', TC['cont']),
               (3, 4, '소호실|ARC CHUTE', TC['arc']), (4, 5, '바이메탈|BIMETAL', TC['bim']), (5, 6, '트립 바·걸쇠|TRIP BAR', TC['trip']),
               (6, 7, '손잡이|HANDLE', TC['hdl']), (7, 8, '전기 길|CURRENT PATH', TC['path'])]),
    dict(id='over', bars=2, slow=2, label=f'최대 {3600 / (6 * BEAT):,.0f}배 빠르게', sub=f'과부하 · 1시간을 {6 * BEAT:.0f}초로',
         caps=[(0, '과부하: 전기를', '너무 많이 오래 쓰면', 'Overload: too much, too long'),
               (4, '바이메탈이 데워져', "휘다가 '탁!'", 'The bimetal bends, then trips')],
         tags=[(0, 3, '과부하 1.45배|OVERLOAD 1.45x', TC['hot']), (3, 6, '바이메탈 휨|BIMETAL BENDS', TC['bim']),
               (6, 8, '트립!|TRIPPED', TC['trip'])]),
    dict(id='short', bars=2, slow=4, sub='단락(합선) · 0~4.2ms',
         caps=[(0, '합선! 전류 폭증', '코일이 자석이 된다', 'Short: the coil becomes a magnet'),
               (4, '반전! 떨어져도', '불꽃으로 흐른다', 'Twist: current jumps the gap as an arc')],
         tags=[(0, 2, '자석 코일|COIL PULLS', TC['mag']), (2, 4, '핀이 접점을 침|HAMMER', TC['coil']),
               (4, 8, '아크(불꽃)|ARC', TC['arc'])]),
    dict(id='arc', bars=2, slow=4, sub='소호실 · 4.2~8.3ms',
         caps=[(0, '소호실 철판이', '불꽃을 잘게 쪼갠다', 'Splitter plates chop the arc'),
               (4, '8.3ms 전에 0A,', "손잡이는 그다음 '탁'", 'Zero amps before 8.3 ms')],
         tags=[(0, 4, '철판 10장|10 SPLITTER PLATES', TC['arc']), (4, 8, '전류 0A|CURRENT ZERO', TC['ok'])]),
    dict(id='rcd', bars=2, slow=2, label='누전차단기', sub='영상변류기(ZCT) · 들어간 전류 vs 나온 전류',
         caps=[(0, '누전차단기는', '들어간 = 나온 전류?', 'RCD: current in = current out?'),
               (4, '30mA만 새도', '0.03초 안에 끊는다', '30 mA leak: off within 0.03 s')],
         tags=[(0, 4, '영상변류기|ZERO-SEQUENCE CT', TC['rcd']), (4, 8, '누전 30mA|LEAK 30 mA', TC['hot'])]),
    dict(id='sum', bars=1, slow=1, label='정리', sub='과부하 · 단락 · 누전',
         caps=[(0, '과부하는 열로', '합선은 자석으로', 'Overload: heat · Short: magnet'),
               (2, '누전은 차이로', "그래서 '탁!'", 'Leak: difference. Then: snap!')]),
    dict(id='end', bars=1, slow=1, label='배선용 차단기', sub='MCB · 18mm 1극'),
]
SFX = {
    'real': [(0.0, 'tick', 0.5), (0.25, 'clunk', 1.0), (0.252, 'hiss', 0.5), (0.5, 'tick', 0.4), (0.75, 'click', 0.8)],
    'parts': [(0.0, 'click', 0.6), (0.25, 'tick', 0.6), (0.5, 'click', 0.6), (0.75, 'tick', 0.6)],
    'over': [(k / 8, 'tick', 0.45 + 0.07 * k) for k in range(6)] + [(0.75, 'clunk', 1.0), (0.755, 'click', 0.7), (0.875, 'tick', 0.4)],
    'short': [(0.0, 'buzz', 0.9), (0.125, 'buzz', 0.7), (0.25, 'hit', 0.9), (0.375, 'hiss', 0.8), (0.4375, 'hiss', 0.4)],
    'arc': [(0.0, 'hiss', 0.9), (0.0625, 'click', 0.5), (0.125, 'hiss', 0.6), (0.1875, 'click', 0.4), (0.25, 'tick', 0.6),
            (0.3125, 'tick', 0.5), (0.375, 'tick', 0.5), (0.4375, 'clunk', 0.8)],
    'rcd': [(0.0, 'buzz', 0.4), (0.125, 'tick', 0.4), (0.25, 'buzz', 0.4), (0.375, 'tick', 0.4), (0.5, 'buzz', 0.7),
            (0.625, 'hit', 0.8), (0.75, 'clunk', 0.9), (0.875, 'tick', 0.4)],
    'sum': [(0.0, 'tick', 0.6), (0.25, 'buzz', 0.6), (0.5, 'click', 0.6), (0.75, 'clunk', 0.8)],
    'end': [(0.0, 'tick', 0.4), (0.25, 'tick', 0.3), (0.5, 'tick', 0.3), (0.75, 'click', 0.6)],
}
SEG_B0 = {}
_b = 0
for _s in SEGMENTS:
    SEG_B0[_s['id']] = _b; _b += 4 * _s['bars']
TOTAL_BEATS = _b

# =====================================================================
# 재료
# =====================================================================
M = dict(MATS)
M.update({
    'hsg':   ramp('262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff'),   # 몸통(밝은 회색 수지)
    'cav':   ramp('181425', '262b44', '3a4466', '4a5878', '5a6988', '8b9bb4'),   # 몸통 속(어두움)
    'sect':  ramp('3a4466', '5a6988', '8b9bb4', 'a6b2c8', 'c0cbdc', 'e4e8f0'),   # 잘린 벽 단면
    'hdl':   ramp('08080c', '101016', '181425', '262b44', '3a4466', '8b9bb4'),   # 손잡이(검정)
    'cop':   ramp('3e2731', '733e39', 'b86f50', 'd77643', 'e4a672', 'ead4aa'),   # 구리
    'cophot': ramp('733e39', 'be4a2f', 'f77622', 'feae34', 'fee761', 'ffffff'),
    'coil':  ramp('3e2731', '733e39', 'be4a2f', 'd77643', 'f77622', 'feae34'),   # 코일(에나멜 구리)
    'silver': ramp('3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'e4e8f0', 'ffffff'),
    'fe':    ramp('16181f', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),   # 철(요크·플런저)
    'feon':  ramp('124e89', '2f6db8', '0099db', '2ce8f5', '86c8f0', 'ffffff'),   # 자석이 된 철
    'plate': ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),   # 소호실 철판
    'bmA':   ramp('3e2731', '733e39', 'c28569', 'e4a672', 'ead4aa', 'fff4dc'),   # 바이메탈 잘 늘어나는 층(황동)
    'bmB':   ramp('262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'e4e8f0'),   # 바이메탈 덜 늘어나는 층(인바)
    'hot1':  ramp('3e2731', '733e39', 'b86f50', 'e4a672', 'f6757a', 'ffc0a8'),
    'hot2':  ramp('3e2731', 'a22633', 'e43b44', 'f77622', 'feae34', 'fee761'),
    'trip':  ramp('193c3e', '265c42', '3e8948', '63c74d', 'a8f0a0', 'e8ffe0'),   # 트립 바(초록 수지)
    'latch': ramp('3a2804', '6e4c08', 'a8780e', 'e0aa1c', 'ffd23c', 'fff4b0'),   # 걸쇠
    'rail':  ramp('16181f', '262a34', '3c4250', '5c6474', '8a93a6', 'c8d0dc'),
    'panel': ramp('0a0d1e', '10152c', '161d3a', '1e2748', '28335a', '384676'),
    'plateg': ramp('181425', '262b44', '2e3a5a', '3a4466', '4a5878', '5a6988'),   # 분전반 철판(아연 도금)
    'duct':  ramp('262b44', '3a4466', '5a6988', '8b9bb4', 'aab4c8', 'c0cbdc'),   # 배선 덕트
    'wireL': ramp('181425', '3e2731', '5a3a3a', '733e39', 'b86f50', 'e4a672'),   # 갈색 전선(L)
    'wireN': ramp('0a1636', '124e89', '1a4496', '2f6db8', '0099db', '86c8f0'),   # 파랑 전선(N)
    'wireG': ramp('0a2010', '193c3e', '265c42', '3e8948', '63c74d', 'a8f0a0'),
    'ferr':  ramp('181425', '262b44', '3a4466', '68386c', 'b55088', 'f6757a'),   # 영상변류기 철심
    'relay': ramp('16181f', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),
    'bulb':  ramp('3a2804', '6e4c08', 'a8780e', 'e0aa1c', 'ffd23c', 'fff4b0'),
})
M['_shiny'] = set(MATS['_shiny']) | {'silver', 'cop', 'cophot', 'rail'}
BG = hx('0b0e1c')

def eo(f, p=2.2):
    f = min(1.0, max(0.0, f)); return 1 - (1 - f) ** p
def clamp01(f): return min(1.0, max(0.0, f))

# =====================================================================
# 치수(mm)
# =====================================================================
X_BACK, X_SH, X_FRONT = -36.0, 12.0, 33.0     # 레일 쪽 뒷면, 단자 어깨, 앞면(깊이 69)
Y_TOP, Y_NOSE = 44.0, 22.5                      # 높이 88, 앞면 45
ZW = 8.75                                       # 반폭(17.5mm)
WALL = 1.6
PROFILE = [(X_BACK, -Y_TOP), (X_SH, -Y_TOP), (X_SH, -Y_NOSE), (X_FRONT, -Y_NOSE), (X_FRONT, Y_NOSE), (X_SH, Y_NOSE),
           (X_SH, Y_TOP), (X_BACK, Y_TOP)]
CX_COIL, CY0_COIL, CY1_COIL = -8.0, 5.0, 21.0   # 코일 축 x, 아래·위
COIL_RO, COIL_RI, NTURN = 6.0, 4.2, 7
PLG_R, PLG_Y0, PLG_Y1, PIN_BOT, STROKE = 2.6, 10.0, 21.5, -1.5, 5.0
PV = np.array([5.0, -11.0])                     # 접점 팔 회전축
ARM_L, ARM_T = 19.8, 4.4
TH_C = math.atan2(7.1, -18.5)                   # 닫힘 각도(약 159°)
TH_O = TH_C + math.radians(24)
FIX_PAD = (-13.5, -1.2)
TB = np.array([3.0, 2.8]); TB_L, TB_R = -12.0, 12.5
CP0 = np.array([20.0, -1.5]); CPIN = np.array([-2.6, 2.5])
H0 = np.array([24.0, 8.0]); PSI_ON, PSI_OFF = math.radians(28), math.radians(-28)
BM_X0, BM_L, BM_Y = -3.0, 17.0, -21.0           # 바이메탈 고정 끝, 길이, 높이
ROD_X = 13.0
CH_X0, CH_X1 = -33.0, -19.5                     # 소호실 철판 x 범위
PLATES_Y = [-7.0 - 2.0 * k for k in range(10)]  # 철판 10장(간격 2mm)
UP_RUN = [(-15.0, -0.6), (-19.0, -3.2), (-33.0, -4.8)]
LO_RUN = [(-14.6, -13.6), (-19.0, -26.6), (-33.0, -27.4)]

def rot2(v, a):
    c, s = math.cos(a), math.sin(a); return np.array([c * v[0] - s * v[1], s * v[0] + c * v[1]])

def arm_tip(th): return PV + ARM_L * np.array([math.cos(th), math.sin(th)])
def arm_tail(th): return PV - ARM_T * np.array([math.cos(th), math.sin(th)])
def arm_y_at(th, x):
    return PV[1] + (x - PV[0]) * math.tan(th)

L_LINK = float(np.linalg.norm((CP0 + CPIN) - arm_tail(TH_C)))
def cradle_phi(th):
    """접점 팔 각도에 맞게 걸쇠(크래들) 각도를 찾음(링크 길이 유지)."""
    T_ = arm_tail(th); best, bv = 0.0, 1e9
    for ph in np.linspace(0, math.radians(-70), 71):
        d = abs(np.linalg.norm(CP0 + rot2(CPIN, ph) - T_) - L_LINK)
        if d < bv: bv, best = d, ph
    return best

def bim_dy(x, d):
    s = clamp01((x - BM_X0) / BM_L); return d * s * s

# =====================================================================
# 메시 도구
# =====================================================================
def slab(poly, mat, oid, z=0.0, d=0.06):
    return extrude(poly, d, mat, oid=oid).xf(T(0, 0, z - d / 2))
def rect(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
def bar3(p, q, w, dz, mat, oid, z=0.0):
    """두 점 사이 막대(xy 평면, 두께 w, 폭 dz)."""
    p = np.asarray(p, float); q = np.asarray(q, float); v = q - p; L = float(np.linalg.norm(v)) + 1e-9
    a = math.atan2(v[1], v[0])
    return box(L, w, dz, mat, oid=oid).xf(chain(T((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, z), Rz(a)))
def strip(pts, w, dz, mat, oid, z=0.0):
    return [bar3(pts[i], pts[i + 1], w, dz, mat, oid, z) for i in range(len(pts) - 1)]
def cylz(r, h, n, mat, x, y, z=0.0, **kw):
    """z 방향 원통(가운데 z)."""
    return cyl(r, h, n, mat, **kw).xf(chain(T(x, y, z), Rx(math.pi / 2)))
def cylx(r, h, n, mat, x0, y, z=0.0, **kw):
    """x 방향 원통(x0부터 +x로 h)."""
    return cyl(r, h, n, mat, y0=0, **kw).xf(chain(T(x0, y, z), Rz(-math.pi / 2)))

CLIPZ = ((0, 0, 1), 0.0)
_ST = {}

def housing(clip=True, oid=10, zoff=0.0, handle_psi=None):
    key = ('hs', clip, oid, zoff)
    if key in _ST and handle_psi is None: return _ST[key]
    ms = []
    if clip:
        ms.append(extrude(PROFILE, 2 * ZW, 'hsg', clip=CLIPZ, cap='cav', oid=oid))
        w = WALL
        walls = [rect(X_BACK, -Y_TOP, X_BACK + w, -25.5), rect(X_BACK, -24.0, X_BACK + w, -21.5), rect(X_BACK, -20.0, X_BACK + w, -17.5),
                 rect(X_BACK, -16.0, X_BACK + w, Y_TOP),                              # 뒷벽(소호실 배기 틈 3개)
                 rect(X_BACK, Y_TOP - w, -11.5, Y_TOP), rect(-4.5, Y_TOP - w, X_SH, Y_TOP),        # 윗벽(전선 구멍)
                 rect(X_BACK, -Y_TOP, -11.5, -Y_TOP + w), rect(-4.5, -Y_TOP, X_SH, -Y_TOP + w),
                 rect(X_SH - w, Y_NOSE, X_SH, 32.5), rect(X_SH - w, 37.5, X_SH, Y_TOP),            # 어깨(나사 구멍)
                 rect(X_SH - w, -32.5, X_SH, -Y_NOSE), rect(X_SH - w, -Y_TOP, X_SH, -37.5),
                 rect(X_SH, Y_NOSE - w, X_FRONT, Y_NOSE), rect(X_SH, -Y_NOSE, X_FRONT, -Y_NOSE + w),
                 rect(X_FRONT - w, -Y_NOSE, X_FRONT, 0.0), rect(X_FRONT - w, 17.0, X_FRONT, Y_NOSE),  # 앞벽(손잡이 구멍)
                 rect(-21.0, 27.4, -10.5, 28.8), rect(-5.5, 27.4, X_SH - w, 28.8),                # 단자 칸 바닥
                 rect(-21.0, -28.8, -10.5, -27.4), rect(-5.5, -28.8, X_SH - w, -27.4),
                 rect(-21.0, 28.8, -19.6, Y_TOP - w), rect(-21.0, -Y_TOP + w, -19.6, -28.8),
                 rect(CH_X0 - 1.4, -29.0, CH_X1 - 0.5, -28.2)]                                   # 소호실 바닥
        for k, p in enumerate(walls): ms.append(slab(p, 'sect', oid + 1))
    else:
        ms.append(extrude(PROFILE, 2 * ZW, 'hsg', oid=oid).xf(T(0, 0, zoff)))
        # 앞면 라벨 띠·나사 구멍(이웃 차단기)
        ms.append(box(0.4, 14, 12, 'white', oid=oid + 2).xf(T(X_FRONT + 0.2, -12, zoff)))
        for y in (35.0, -35.0):
            ms.append(cylx(2.4, 0.6, 10, 'dark', X_SH, y, zoff, oid=oid + 3))
    _ST[key] = ms
    return ms

def handle_meshes(psi, zoff=0.0, oid=60):
    ms = [cylz(5.0, 8.0, 16, 'hdl', H0[0], H0[1], zoff, oid=oid)]
    tip = H0 + 16.5 * np.array([math.cos(psi), math.sin(psi)])
    ms.append(bar3(H0, tip, 5.6, 6.0, 'hdl', oid, zoff))
    ms.append(bar3(H0 + 13.0 * np.array([math.cos(psi), math.sin(psi)]), tip, 5.8, 6.4, 'hdl', oid + 1, zoff))
    return ms

def plate_holes(Pw):
    y = Pw[:, 1] / US; z = Pw[:, 2] / US
    h = (np.abs(((y / 25.0) + 0.5) % 1 - 0.5) < 0.06) & (np.abs(((z / 25.0) + 0.5) % 1 - 0.5) < 0.06)
    return np.where(h, -2, 0)

def duct_slots(Pw):
    z = Pw[:, 2] / US
    return np.where(((z / 6.0) % 1.0) < 0.3, -2, 0)

def ducts():
    if 'duct' in _ST: return _ST['duct']
    ms = []
    for s in (1, -1):
        ms.append(box(36.0, 18.0, 110.0, 'duct', oid=7, clip=CLIPZ, cap='cav', pattern=duct_slots).xf(T(-24.0, s * 71.0, -31.0)))
        for k in range(1, 4):
            z = -18.0 * k
            ms.append(cyl(2.3, 18.0, 10, ('wireL', 'black', 'wireL')[k - 1], y0=(46.0 if s > 0 else -64.0), oid=8).xf(T(-8.0, 0, z)))
    _ST['duct'] = ms
    return ms

def rail_meshes(clip=True, zlen=160.0, zc=-50.0):
    key = ('rail', clip)
    if key in _ST: return _ST[key]
    prof = [(-43.5, -13.5), (-37.0, -13.5), (-37.0, -17.5), (-36.0, -17.5), (-36.0, -12.5), (-42.5, -12.5), (-42.5, 12.5),
            (-36.0, 12.5), (-36.0, 17.5), (-37.0, 17.5), (-37.0, 13.5), (-43.5, 13.5)]
    ms = [extrude(prof, zlen, 'rail', clip=CLIPZ if clip else None, cap='rail', oid=5).xf(T(0, 0, zc))]
    ms.append(box(3.0, 220, 200, 'plateg', oid=4, outline=False, pattern=plate_holes).xf(T(-45.0, 0, zc - 20)))
    # 레일 고정 클립(아래 뒤, 빨강 걸쇠)
    ms.append(box(3.0, 5.0, 12.0, 'red', oid=6).xf(T(X_BACK + 2.5, -Y_TOP - 2.0, -1.0)))
    _ST[key] = ms
    return ms

def static_inner():
    """안쪽에 고정된 부품(단자, 요크, 고정 접점, 소호실, 바이메탈 받침, 띠)."""
    if 'in' in _ST: return _ST['in']
    ms = []
    for s in (1, -1):
        yc = 34.5 * s
        # 상자형 단자(새장 클램프): 위·아래·뒤 판 + 나사
        ms.append(box(17.0, 0.9, 7.0, 'alu', oid=20).xf(T(-8.5, yc + 4.6 * s, 0)))
        ms.append(box(17.0, 0.9, 7.0, 'alu', oid=20).xf(T(-8.5, yc - 3.4 * s, 0)))
        ms.append(box(0.9, 8.9, 7.0, 'alu', oid=20).xf(T(-16.6, yc + 0.6 * s, 0)))
        ms.append(cylx(1.8, 12.0, 10, 'steel', -1.0, yc, 0, oid=21))
        ms.append(cylx(2.9, 1.6, 12, 'steel', 9.0, yc, 0, oid=22))
        ms.append(box(0.4, 3.6, 0.8, 'black', oid=23).xf(T(10.7, yc, 0)))   # 나사 홈
        # 전선(절연 피복 + 구리 심)
        ms.append(cyl(2.3, 30.0, 12, 'wireL', y0=(yc + 4.0 * s) if s > 0 else (yc - 4.0 - 30.0), oid=24).xf(T(-8.0, 0, 0)))
        ms.append(cyl(1.4, 9.0, 10, 'cop', y0=(yc - 4.0) if s > 0 else (yc - 5.0), oid=25).xf(T(-8.0, 0, 0)))
    # 위 단자 → 코일 위 구리띠
    ms += strip([(-8.0, 30.5), (-8.0, 23.4)], 1.2, 4.0, 'cop', 26)
    ms += strip([(-8.0, 23.4), (-6.0, 23.4)], 1.2, 4.0, 'cop', 26)
    # 자기 요크(ㄷ자 철판) + 보빈 + 고정 철심
    ms.append(box(0.9, 19.0, 7.0, 'fe', oid=30).xf(T(-14.6, 13.0, 0)))
    ms.append(box(14.0, 0.9, 7.0, 'fe', oid=30).xf(T(-8.0, 22.6, 0)))
    ms.append(box(0.9, 19.0, 7.0, 'fe', oid=30).xf(T(-1.4, 13.0, 0)))
    ms.append(box(14.0, 0.9, 7.0, 'fe', oid=30).xf(T(-8.0, 3.8, 0)))
    ms.append(tube(COIL_RI, 3.1, 17.0, 16, 'dark', y0=4.4, oid=31).xf(T(CX_COIL, 0, 0)))
    ms.append(cyl(PLG_R, 1.4, 14, 'fe', y0=4.3, oid=32).xf(T(CX_COIL, 0, 0)))
    # 코일 아래 → 고정 접점 띠, 은 접점, 위 아크 러너
    ms += strip([(-12.5, 4.6), (-14.2, 3.0), (-14.2, -0.2)], 1.1, 4.0, 'cop', 33)
    ms += strip([(-11.4, -0.2), (-15.6, -0.2)], 1.0, 4.0, 'cop', 33)
    ms.append(box(4.0, 1.2, 3.6, 'silver', oid=34).xf(T(FIX_PAD[0], FIX_PAD[1], 0)))
    ms += strip(UP_RUN, 0.9, 5.0, 'cop', 35)
    ms += strip(LO_RUN, 0.9, 5.0, 'cop', 36)
    # 소호실 철판 10장(앞쪽에 V 홈: 길이를 번갈아)
    for k, y in enumerate(PLATES_Y):
        ms.append(box(CH_X1 - CH_X0 - (1.4 if k % 2 else 0.0), 0.8, 9.0, 'plate', oid=40 + k).xf(T((CH_X0 + CH_X1) / 2 - (0.7 if k % 2 else 0), y, -0.5)))
    ms.append(box(0.8, 22.0, 9.0, 'dark', oid=50).xf(T(CH_X0 - 0.6, -16.5, -0.5)))   # 철판 받침(뒤)
    # 바이메탈 받침 블록 + 아래 단자로 가는 띠
    ms.append(box(3.4, 5.0, 6.0, 'cop', oid=51).xf(T(BM_X0 - 1.6, BM_Y - 1.5, 0)))
    ms += strip([(BM_X0 - 2.0, BM_Y - 4.0), (-8.0, -27.0), (-8.0, -30.5)], 1.2, 4.0, 'cop', 52)
    # 여는 스프링 걸이(몸통 쪽)
    ms.append(cylz(0.9, 4.0, 8, 'steel', -9.5, -16.8, 0, oid=53))
    _ST['in'] = ms
    return ms

def coil_meshes(hot=0.0, mag=0.0):
    ms = []
    mat = 'cophot' if hot > 0.5 else 'coil'
    pitch = (CY1_COIL - CY0_COIL) / NTURN
    for k in range(NTURN):
        ms.append(tube(COIL_RO, COIL_RI, pitch * 0.86, 18, mat, y0=CY0_COIL + k * pitch, oid=70 + k).xf(T(CX_COIL, 0, 0)))
    return ms

def plunger_meshes(stroke, mag=0.0):
    mat = 'feon' if mag > 0.5 else 'fe'
    ms = [cyl(PLG_R, PLG_Y1 - PLG_Y0, 14, mat, y0=PLG_Y0 - stroke, oid=80).xf(T(CX_COIL, 0, 0)),
          cyl(0.9, PLG_Y0 - PIN_BOT, 8, 'steel', y0=PIN_BOT - stroke, oid=81).xf(T(CX_COIL, 0, 0)),
          cyl(3.0, 0.8, 12, 'steel', y0=7.4 - stroke, oid=82).xf(T(CX_COIL, 0, 0))]   # 트립 바를 미는 턱
    return ms

def arm_meshes(th, hl=False):
    mat = 'cophot' if hl else 'cop'
    ms = [box(ARM_L + ARM_T, 1.8, 3.6, mat, oid=90).xf(chain(T(PV[0], PV[1], 0), Rz(th), T((ARM_L - ARM_T) / 2, 0, 0)))]
    ms.append(box(4.0, 1.2, 3.6, 'silver', oid=91).xf(chain(T(PV[0], PV[1], 0), Rz(th), T(ARM_L - 1.0, -1.5, 0))))
    ms.append(cylz(2.2, 4.6, 12, 'steel', PV[0], PV[1], 0, oid=92))
    return ms

def trip_meshes(beta, rod_lift, phi, psi, hl=False):
    ms = []
    mt = 'trip'
    c_, s_ = math.cos(beta), math.sin(beta)
    ms.append(box(TB_R - TB_L, 1.6, 2.0, mt, oid=100).xf(chain(T(TB[0], TB[1], 3.6), Rz(beta), T((TB_L + TB_R) / 2, 0, 0))))
    ms.append(box(1.5, 1.8, 2.0, mt, oid=100).xf(chain(T(TB[0], TB[1], 3.6), Rz(beta), T(TB_R - 0.75, 1.6, 0))))   # 걸이 이
    ms.append(cylz(1.3, 2.6, 10, 'steel', TB[0], TB[1], 3.6, oid=101))
    # 밀대(바이메탈 → 트립 바)
    ms.append(box(1.4, 20.6, 2.0, mt, oid=102).xf(T(ROD_X, -9.0 + rod_lift, 3.6)))
    # 걸쇠(크래들)
    tip = CP0 + rot2(np.array([-5.2, 5.0]), phi); pin = CP0 + rot2(CPIN, phi)
    ms.append(bar3(CP0, tip, 2.0, 2.4, 'latch', 110, 1.8))
    ms.append(cylz(1.4, 3.0, 10, 'steel', CP0[0], CP0[1], 1.8, oid=111))
    ms.append(cylz(0.9, 3.0, 8, 'steel', pin[0], pin[1], 1.8, oid=112))
    return ms, pin

def links_meshes(th, pin, psi):
    T_ = arm_tail(th)
    ms = [bar3(T_, pin, 1.3, 1.6, 'steel', 120, -2.2)]
    hk = H0 + 3.8 * np.array([math.cos(psi + math.radians(205)), math.sin(psi + math.radians(205))])
    ms.append(bar3(hk, pin, 1.3, 1.6, 'steel', 121, 1.2))
    return ms

def bimetal_meshes(d, heat):
    ms = []
    n = 10
    matA = 'bmA' if heat < 0.35 else ('hot1' if heat < 0.7 else 'hot2')
    for k in range(n):
        x0 = BM_X0 + BM_L * k / n; x1 = BM_X0 + BM_L * (k + 1) / n
        y0 = BM_Y + bim_dy(x0, d); y1 = BM_Y + bim_dy(x1, d)
        ms.append(bar3((x0, y0 - 0.35), (x1, y1 - 0.35), 0.7, 5.0, matA, 130))
        ms.append(bar3((x0, y0 + 0.35), (x1, y1 + 0.35), 0.7, 5.0, 'bmB', 131))
    return ms

def neighbors():
    if 'nb' in _ST: return _ST['nb']
    ms = []
    for k in range(1, 4):
        z = -18.0 * k
        ms += housing(clip=False, oid=200 + 10 * k, zoff=z)
        ms += handle_meshes(PSI_ON, z, oid=205 + 10 * k)
    _ST['nb'] = ms
    return ms

# =====================================================================
# 상태
# =====================================================================
class St:
    def __init__(self, **kw):
        self.th = TH_C; self.stroke = 0.0; self.beta = 0.0; self.d = 0.0; self.heat = 0.0; self.psi = PSI_ON
        self.mag = 0.0; self.hot_coil = 0.0; self.hl = set(); self.amp = 1.0; self.on = True
        for k, v in kw.items(): setattr(self, k, v)

def breaker(st, clip=True, nb=False, rail=True):
    ms = list(housing(clip)) + list(static_inner())
    if rail: ms += rail_meshes(clip)
    if nb: ms += neighbors() + ducts()
    ms += coil_meshes(st.hot_coil, st.mag) + plunger_meshes(st.stroke, st.mag) + arm_meshes(st.th, 'arm' in st.hl)
    lift = max(0.0, BM_Y + bim_dy(ROD_X, st.d) + 0.7 - (BM_Y + 0.7 + 1.0))
    phi = cradle_phi(st.th)
    tm, pin = trip_meshes(st.beta, lift, phi, st.psi)
    ms += tm + links_meshes(st.th, pin, st.psi) + bimetal_meshes(st.d, st.heat) + handle_meshes(st.psi)
    hl = st.hl
    out = []
    for m in ms:
        if m is None: continue
        if hl and highlight_oid(m.oid, hl):
            m = m.copy(mat='latch' if m.mat not in ('cophot', 'hot2') else m.mat)
        out.append(m)
    return out

HL_OIDS = {'term': (20, 21, 22, 24, 25), 'coil': tuple(range(70, 77)) + (80,), 'cont': (34, 91), 'chute': tuple(range(40, 50)),
           'bim': (130, 131), 'trip': (100, 102, 110), 'hdl': (60, 61)}
def highlight_oid(oid, hl):
    return any(oid in HL_OIDS.get(h, ()) for h in hl)

# =====================================================================
# 카메라
# =====================================================================
def oshot(target, yaw, elev, half, dist=600.0):
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    fov = 2 * math.degrees(math.atan(half / dist))
    return (tuple(np.asarray(target, float) + d * dist), tuple(target), fov)
def frame_shot(cx_, cy_, ppu, yaw=0, elev=0, sy=278, cz=0.0):
    """(cx_, cy_) 지점이 화면 원본 y=sy에 오게(270x480, 1mm = ppu칸)."""
    dy = (sy - 240) / ppu / max(0.3, math.cos(math.radians(elev)))
    return oshot((cx_, cy_ + dy, cz), yaw, elev, 240.0 / ppu)
def tmod(t): return t % (4 * BEAT)
def drift(sh, t, ax=0.6, ay=0.4):
    e, tg, fv = sh; ph = 2 * math.pi * tmod(t) / (4 * BEAT)
    o = np.array([ax * math.sin(ph), ay * math.sin(2 * ph + 1.0), 0.0])
    return (tuple(np.asarray(e) + o), tuple(np.asarray(tg) + o), fv)
def cam_lerp(a, b, k):
    return (tuple(lerp(a[0], b[0], k)), tuple(lerp(a[1], b[1], k)), float(lerp(a[2], b[2], k)))
US = 0.1     # 렌더는 1단위 = 10mm(외곽선 깊이 문턱이 맞게). 모델·카메라 좌표는 mm로 쓰고 여기서만 줄임
def camof(sh): return Cam(np.asarray(sh[0], float) * US, np.asarray(sh[1], float) * US, fov=sh[2])
L_ISO = np.array([0.3, 0.8, 0.55]); L_ISO = L_ISO / np.linalg.norm(L_ISO)
_USM = Sc(US)
def rend(ms, cam, light=None): return render([m.xf(_USM) for m in ms if m is not None], cam, M, bg=BG, light=LIGHT if light is None else light)
def P2(cam, p):
    p = np.asarray(p, float)
    if len(p) == 2: p = np.array([p[0], p[1], 0.0])
    s, _ = cam.proj(p * US); return float(s[0]), float(s[1])

SHOT = {
    'iso': oshot((-2.0, 27.0, 0.0), 45, 30, 116.0),
    'side': frame_shot(-5.0, 0.0, 2.5, sy=280),
    'over': frame_shot(4.0, -8.0, 4.5, sy=280),
    'short': frame_shot(-11.0, 2.0, 4.5, sy=268),
    'arc': frame_shot(-22.0, -13.0, 6.5, sy=262),
    'sum': oshot((-2.0, 27.0, 0.0), 45, 30, 116.0),
}

# =====================================================================
# 2D 도구(270 해상도, Galmuri 도트 글꼴)
# =====================================================================
_FT = {}; _GM = {}
FONTD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts')
def _glyphs(s, size):
    key = (s, size)
    if key in _GM: return _GM[key]
    f = _FT.get(size)
    if f is None:
        fn = 'Galmuri11-Bold.ttf' if size % 11 == 0 else 'Galmuri9.ttf'
        f = _FT[size] = ImageFont.truetype(os.path.join(FONTD, fn), size)
    im = Image.new('L', (len(s) * size + 8, size + 8), 0); d = ImageDraw.Draw(im); d.fontmode = '1'
    if size == 11:
        import re as _re
        fr_ = _FT.get('r11') or _FT.setdefault('r11', ImageFont.truetype(os.path.join(FONTD, 'Galmuri11.ttf'), 11))
        xx = 1
        for run in _re.findall(r'\d+|\D+', s):
            if run[0].isdigit():
                d.text((xx, 0), run, font=fr_, fill=255); d.text((xx + 1, 0), run, font=fr_, fill=255); xx += d.textlength(run, font=fr_) + 1
            else:
                d.text((xx, 0), run, font=f, fill=255); xx += d.textlength(run, font=f)
    else:
        d.text((1, 0), s, font=f, fill=255)
    a = np.asarray(im) > 110
    ys, xs = np.nonzero(a)
    if len(xs): ys = ys - ys.min(); xs = xs - xs.min()
    _GM[key] = (ys, xs); return ys, xs

def ptext(img, s, x, y, col, size=11, box=True, center=False, border=None):
    ys, xs = _glyphs(s, size)
    if len(xs) == 0: return 0
    w = xs.max() + 1; h = ys.max() + 1
    x = int(round(x - (w / 2 if center else 0))); y = int(round(y))
    H, W = img.shape[:2]
    x = int(min(max(x, 6), W - w - 6)); y = int(min(max(y, 5), H - h - 5))
    col = np.asarray(col, float)
    if box:
        bc = col * 0.7 if border is None else np.asarray(border, float)
        img[y - 4:y + h + 4, x - 5:x + w + 5] = INK
        img[y - 3:y + h + 3, x - 4:x + w + 4] = bc
        img[y - 2:y + h + 2, x - 3:x + w + 3] = hx('0e1222')
    else:
        for (oy, ox) in ((1, 0), (0, 1), (1, 1), (-1, 0), (0, -1)):
            Y = ys + y + oy; X = xs + x + ox; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W); img[Y[ok], X[ok]] = INK
    Y = ys + y; X = xs + x; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W)
    img[Y[ok], X[ok]] = col
    return w

def callout(img, s, tx, ty, px, py, col, size=11):
    n = int(max(abs(px - tx), abs(py - ty))) + 1
    for o in ((1, 0), (0, 1), (0, 0)):
        c_ = INK if o != (0, 0) else np.asarray(col, float)
        for i in range(n + 1):
            k = i / max(n, 1); x = int(round(tx + (px - tx) * k)) + o[0]; y = int(round(ty + (py - ty) * k)) + o[1]
            if 0 <= x < img.shape[1] and 0 <= y < img.shape[0]: img[y, x] = c_
    if 2 <= px < img.shape[1] - 2 and 2 <= py < img.shape[0] - 2:
        img[int(py) - 2:int(py) + 3, int(px) - 2:int(px) + 3] = INK
        img[int(py) - 1:int(py) + 2, int(px) - 1:int(px) + 2] = col
    ptext(img, s, tx, ty - 7, col, size, box=True, center=True)

def star(img, x, y, r, col=None, ink=True):
    col = hx('fee761') if col is None else col
    H, W = img.shape[:2]; x = int(round(x)); y = int(round(y)); r = int(round(r))
    def P(xx, yy, c_):
        if 0 <= xx < W and 0 <= yy < H: img[yy, xx] = c_
    for c_, g in (((INK, 1), (col, 0)) if ink else ((col, 0),)):
        for k in range(-r - g, r + g + 1):
            for t in range(-g, g + 1):
                P(x + k, y + t, c_); P(x + t, y + k, c_)
        rd = max(1, r // 2)
        for k in range(-rd - g, rd + g + 1):
            P(x + k, y + k, c_); P(x + k, y - k, c_)
    P(x, y, WHT)

def burst(img, x, y, k, col=None, n=8, r0=3, r1=11):
    col = hx('fee761') if col is None else col
    r = r0 + (r1 - r0) * k
    for a in np.linspace(0, 2 * math.pi, n, endpoint=False):
        line2(img, x + 0.45 * r * math.cos(a), y + 0.45 * r * math.sin(a), x + r * math.cos(a), y + r * math.sin(a), col)

def thick_arrow(img, x0, y0, x1, y1, col, head=5):
    for o in ((1, 1), (1, 0), (0, 1)):
        arrow2(img, x0 + o[0], y0 + o[1], x1 + o[0], y1 + o[1], INK, head, 1)
    arrow2(img, x0, y0, x1, y1, col, head, 1)
    if abs(y1 - y0) >= abs(x1 - x0): arrow2(img, x0 - 1, y0, x1 - 1, y1, col, head, 1)
    else: arrow2(img, x0, y0 - 1, x1, y1 - 1, col, head, 1)

def bg_dots(fr, t):
    H, W = fr.col.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]; o = int(14 * tmod(t) / (4 * BEAT))
    m = (fr.oid == 0) & (((xx + o) % 14) == 0) & (((yy + o // 2) % 14) == 0)
    fr.col[m] = hx('1c2442')

def accent(cx): return math.exp(-cx.beat_since / 0.09)
def flash(img, k, col=(255, 255, 255)):
    if k > 0.01: img[:] = img * (1 - 0.45 * k) + np.array(col, float) * 0.45 * k

def panel(img, x0, y0, w, h, border=None):
    img[y0 - 2:y0 + h + 2, x0 - 2:x0 + w + 2] = INK
    img[y0 - 1:y0 + h + 1, x0 - 1:x0 + w + 1] = hx('3a4466') if border is None else border
    img[y0:y0 + h, x0:x0 + w] = hx('0e1222')

# ---------- 전류 알갱이(상태 없이 시간의 함수) ----------
def path_pts(th_closed=True):
    P = [(-8.0, 75.0, 2.5), (-8.0, 36.0, 2.5), (-8.0, 30.0, 2.3), (-8.0, 23.6, 2.3), (-6.4, 23.0, 2.3)]
    pitch = (CY1_COIL - CY0_COIL) / NTURN
    for k in range(NTURN * 12 + 1):          # 코일: 앞 반원만 그림(z>0일 때만 찍음)
        a = 2 * math.pi * k / 12; y = CY1_COIL - 0.6 - (CY1_COIL - CY0_COIL - 1.2) * k / (NTURN * 12)
        P.append((CX_COIL + (COIL_RO + 0.4) * math.cos(a), y, (COIL_RO + 0.4) * math.sin(a)))
    P += [(-12.5, 4.6, 2.3), (-14.2, 3.0, 2.3), (-14.2, -0.2, 2.3), (-13.5, -1.9, 2.3)]
    t0 = arm_tip(TH_C); P += [(t0[0], t0[1] + 1.0, 2.3), (PV[0], PV[1], 2.6)]
    bt = (BM_X0 + BM_L, BM_Y)
    P += [(9.0, -15.0, 2.8), (bt[0], bt[1] + 0.8, 3.0), (BM_X0, BM_Y + 0.8, 3.0), (BM_X0 - 2.0, BM_Y - 4.0, 2.3),
          (-8.0, -27.0, 2.3), (-8.0, -30.5, 2.3), (-8.0, -36.0, 2.5), (-8.0, -75.0, 2.5)]
    return np.array(P, float)
_PATH = path_pts()
_SEG = np.linalg.norm(np.diff(_PATH, axis=0), axis=1); _CUM = np.r_[0, np.cumsum(_SEG)]; _PL = _CUM[-1]

def path_at(s):
    s = np.clip(s, 0, _PL - 1e-6); j = np.searchsorted(_CUM, s, side='right') - 1
    f = (s - _CUM[j]) / _SEG[j]
    return _PATH[j] + (_PATH[j + 1] - _PATH[j]) * f[:, None]

def current_dots(img, cam, t, amt=1.0, col=None, spacing=7.0, cut=None, speed_bars=3.0):
    """전기 길 위 알갱이. 한 마디에 정수 칸만큼 움직여 반복(이음새 없음). cut: 이 거리 넘으면 안 그림(끊김)."""
    if amt <= 0.02: return
    col = hx('fee761') if col is None else col
    ph = tmod(t) / (4 * BEAT)
    n = int(_PL / spacing) + 1
    s = (np.arange(n) * spacing + ph * spacing * speed_bars * 2) % (n * spacing)
    s = s[s < _PL]
    if cut is not None: s = s[s < cut]
    P = path_at(s)
    S, _ = cam.proj(P * US)
    H, W = img.shape[:2]
    for (x, y), p in zip(S, P):
        if p[2] < 0: continue
        xi, yi = int(round(x)), int(round(y))
        if 1 <= xi < W - 2 and 1 <= yi < H - 2:
            img[yi - 1:yi + 2, xi - 1:xi + 2] = INK
            img[yi:yi + 2, xi:xi + 2] = col

def S_PATH(name):
    """경로 위 특정 지점까지 거리."""
    idx = {'coil_in': 4, 'pad': 5 + NTURN * 12 + 1 + 3, 'pivot': 5 + NTURN * 12 + 1 + 5}[name]
    return _CUM[idx]

def zigzag(img, cam, p, q, n=7, w=1.1, col=None):
    col = hx('c0cbdc') if col is None else col
    p = np.asarray(p, float); q = np.asarray(q, float); v = q - p; L = np.linalg.norm(v) + 1e-9; u = v / L; nrm = np.array([-u[1], u[0]])
    pts = [p]
    for k in range(1, 2 * n):
        pts.append(p + v * k / (2 * n) + nrm * w * (1 if k % 2 else -1))
    pts.append(q)
    S = [P2(cam, (a[0], a[1], 2.0)) for a in pts]
    for i in range(len(S) - 1):
        line2(img, S[i][0] + 1, S[i][1] + 1, S[i + 1][0] + 1, S[i + 1][1] + 1, INK)
    for i in range(len(S) - 1):
        line2(img, *S[i], *S[i + 1], col)

def braid(img, cam, th, d):
    a = arm_tail(th) * 0.0 + PV + np.array([1.0, -1.6]); b = np.array([BM_X0 + BM_L, BM_Y + bim_dy(BM_X0 + BM_L, d) - 0.8])
    pts = []
    for k in range(13):
        f = k / 12; p = a * (1 - f) + b * f
        p = p + np.array([0.0, -3.0 * math.sin(math.pi * f)]) + np.array([0.5, 0.0]) * math.sin(f * 18)
        pts.append(P2(cam, (p[0], p[1], 3.2)))
    for i in range(len(pts) - 1):
        line2(img, pts[i][0], pts[i][1] + 1, pts[i + 1][0], pts[i + 1][1] + 1, INK)
        line2(img, *pts[i], *pts[i + 1], hx('d77643'))
        line2(img, pts[i][0], pts[i][1] - 1, pts[i + 1][0], pts[i + 1][1] - 1, hx('feae34') if i % 2 else hx('be4a2f'))

def arc_line(img, a, b, fi, seed=0, amp=2.0, col_core=None):
    """지그재그 불꽃(아크). a, b: 화면 좌표. fi로 매 프레임 모양이 바뀜(상태 없음)."""
    col_core = WHT if col_core is None else col_core
    ax_, ay_ = a; bx_, by_ = b; n = max(3, int(math.hypot(bx_ - ax_, by_ - ay_) / 3))
    pts = []
    for k in range(n + 1):
        f = k / n; j = (hash01(k + seed * 31, fi % 997) - 0.5) * 2 * amp * math.sin(math.pi * f)
        L = math.hypot(bx_ - ax_, by_ - ay_) + 1e-9; nx, ny = -(by_ - ay_) / L, (bx_ - ax_) / L
        pts.append((ax_ + (bx_ - ax_) * f + nx * j, ay_ + (by_ - ay_) * f + ny * j))
    for i in range(n):
        for o in ((-2, 0), (2, 0), (0, -2), (0, 2), (-1, -1), (1, 1)):
            line2(img, pts[i][0] + o[0], pts[i][1] + o[1], pts[i + 1][0] + o[0], pts[i + 1][1] + o[1], hx('be4a2f'))
    for i in range(n):
        for o in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            line2(img, pts[i][0] + o[0], pts[i][1] + o[1], pts[i + 1][0] + o[0], pts[i + 1][1] + o[1], hx('f77622'))
    for i in range(n):
        line2(img, *pts[i], *pts[i + 1], col_core)

def field_lines(img, cam, t, k):
    """코일 자기장(파란 점선 고리, 플런저 → 요크로 도는 길)."""
    if k < 0.05: return
    o = int(tmod(t) * 30)
    for side in (-1, 1):
        for j, r in enumerate((8.2, 10.5)):
            if j == 1 and k < 0.5: continue
            pts = []
            for a in np.linspace(-math.pi / 2, math.pi / 2, 28):
                x = CX_COIL + side * (3.0 + (r - 3.0) * math.cos(a)); y = 13.0 + (9.5 + j * 1.5) * math.sin(a)
                pts.append(P2(cam, (x, y, 7.0)))
            for i in range(len(pts) - 1):
                if ((i + o) // 2) % 2: continue
                line2(img, pts[i][0] + 1, pts[i][1] + 1, pts[i + 1][0] + 1, pts[i + 1][1] + 1, INK)
                line2(img, *pts[i], *pts[i + 1], hx('2ce8f5') if k > 0.6 else hx('0099db'))

# =====================================================================
# 1. 실제 속도(아이소): 합선 → 순식간에 '탁', 다시 올림
# =====================================================================
def real_state(B):
    if B < 1.0 or B >= 3.7: return St()
    if B < 3.4: return St(th=TH_O, psi=PSI_OFF, on=False)
    k = eo((B - 3.4) / 0.3, 2.0)
    return St(th=TH_O, psi=PSI_OFF + (PSI_ON - PSI_OFF) * k, on=False)

def draw_iso_common(cx, st, B, extra_hl=None):
    sh = SHOT['iso']
    cam = camof(drift(sh, cx.t, 0.8, 0.5))
    fr = rend(breaker(st, clip=True, nb=True), cam, L_ISO)
    bg_dots(fr, cx.t)
    img = fr.col
    braid(img, cam, st.th, st.d)
    tip = arm_tip(st.th)
    zigzag(img, cam, (tip[0] + 4.6 * math.cos(st.th) * -1, arm_y_at(st.th, -9.5) - 0.9), (-9.5, -16.8))
    return fr, cam, img

def draw_real(cx):
    u = cx.u; B = u / cx.beat
    st = real_state(B)
    fr, cam, img = draw_iso_common(cx, st, B)
    a = accent(cx); bi = int(B + 1e-6)
    if st.on: current_dots(img, cam, cx.t)
    # 1박: 합선 → 실제 속도로 '탁'(한 프레임 안에 열림)
    if 1.0 <= B < 1.22:
        k = (B - 1.0) / 0.22
        x, y = P2(cam, (-14.0, -6.0, 2.0)); arc_line(img, P2(cam, (-13.5, -1.8, 2.0)), P2(cam, (-15.0, -10.5, 2.0)), cx.fi, 3, 2.5)
        star(img, x, y, 4 + 8 * (1 - k)); burst(img, x, y, k, n=10, r0=8, r1=26)
        hx_, hy_ = P2(cam, (H0[0] + 16, H0[1] - 7, 0)); burst(img, hx_, hy_, k, hx('ffffff'), n=8, r0=6, r1=18)
        flash(img, max(0.0, 1 - k * 2.5))
    elif bi == 0 and a > 0.1:
        x, y = P2(cam, (-8.0, 30.0, 3.0)); star(img, x, y, 2 + 5 * a)
    elif bi == 2 and a > 0.1:
        x, y = P2(cam, (H0[0] + 15, H0[1] - 7, 0)); star(img, x, y, 2 + 5 * a, hx('ff5a3c'))
    elif bi == 3 and a > 0.1:
        x, y = P2(cam, (H0[0] + 15, H0[1] + 6, 0)); star(img, x, y, 2 + 5 * a, hx('63c74d'))
    # 이름표
    x, y = P2(cam, (H0[0] + 16, H0[1] + (7 if st.psi > 0 else -7), 0))
    lab = 'ON' if st.psi > 0.2 else 'OFF'
    callout(img, lab, x + 26, y - 18, x + 2, y, hx('63c74d') if lab == 'ON' else hx('ff5a3c'))
    x, y = P2(cam, (-13.5, -2.0, 2.0))
    callout(img, '접점', x - 34, min(392, y + 52), x, y, hx('c0cbdc'))
    cx.tag_xy = None
    return img

def draw_end(cx):
    u = cx.u; B = u / cx.beat
    st = St()
    fr, cam, img = draw_iso_common(cx, st, B)
    current_dots(img, cam, cx.t)
    a = accent(cx)
    if a > 0.1:
        x, y = P2(cam, (-8.0, 30.0, 3.0)); star(img, x, y, 2 + 4 * a)
    cx.tag_xy = None
    return img

# =====================================================================
# 2. 부품(옆 절개, 박마다 부품 하나씩)
# =====================================================================
PART_ORDER = ['term', 'coil', 'cont', 'chute', 'bim', 'trip', 'hdl', None]
def part_point(name):
    return {'term': (-8.0, 34.5), 'coil': (CX_COIL + COIL_RO, 13.0), 'cont': (-13.5, -2.0), 'chute': (-26.0, -16.0),
            'bim': (6.0, BM_Y), 'trip': (ROD_X, -4.0), 'hdl': (H0[0] + 15, H0[1] + 8)}[name]
PART_LBL = {'term': ('전원 단자', (-62, -6)), 'coil': ('자석 코일', (40, -30)), 'cont': ('접점', (-36, 30)), 'chute': ('소호실', (-8, 54)),
            'bim': ('바이메탈', (34, 34)), 'trip': ('트립 바', (40, -8)), 'hdl': ('손잡이', (6, -36))}

def draw_parts(cx):
    B = cx.u / cx.beat; bi = min(7, int(B + 1e-6)); a = accent(cx)
    name = PART_ORDER[bi]
    st = St(hl={name} if name else set())
    k = ease(B / 2.0)   # 장 안 카메라 이동: 0→2박(약 1.4초) smoothstep
    sh = cam_lerp(frame_shot(-5.0, 0.0, 2.0, sy=282), SHOT['side'], k)
    cam = camof(drift(sh, cx.t, 0.4, 0.3))
    fr = rend(breaker(st), cam); bg_dots(fr, cx.t)
    img = fr.col
    braid(img, cam, st.th, st.d)
    zigzag(img, cam, (-9.5, arm_y_at(st.th, -9.5) - 0.9), (-9.5, -16.8))
    current_dots(img, cam, cx.t, col=hx('fee761') if bi < 7 else hx('ffffff'))
    if name:
        px, py = P2(cam, part_point(name)); lbl, (dx, dy) = PART_LBL[name]
        callout(img, lbl, int(np.clip(px + dx, 40, 230)), int(np.clip(py + dy, 175, 395)), px, py, hx('fee761'))
        if a > 0.1: star(img, px, py, 3 + 6 * a)
    else:
        # 마지막 박: 전기 길 전체 강조(위 → 아래 화살표)
        x0, y0 = P2(cam, (-8.0, 52.0, 3.0)); x1, y1 = P2(cam, (-8.0, -52.0, 3.0))
        thick_arrow(img, x0 - 18, y0, x0 - 18, y0 + 22, hx('fee761'))
        thick_arrow(img, x1 - 18, y1 - 22, x1 - 18, y1, hx('fee761'))
        if a > 0.1:
            for nm in ('coil', 'cont', 'bim'):
                px, py = P2(cam, part_point(nm)); star(img, px, py, 2 + 5 * a)
    cx.tag_xy = (8, 374)
    return img

# =====================================================================
# 3. 과부하(바이메탈)
# =====================================================================
D_TRIP = 2.75
def over_state(B):
    if B < 6:
        d = D_TRIP * (B / 6.0) ** 1.15; heat = B / 6.0
        lift = max(0.0, bim_dy(ROD_X, d) - 1.0)
        beta = min(math.radians(9), math.asin(min(1.0, lift / 10.0)))
        return St(d=d, heat=heat, beta=beta)
    k = eo((B - 6) / 0.25, 2.0)
    d = D_TRIP * (1 - 0.18 * clamp01((B - 6) / 2)); heat = 1.0 - 0.3 * clamp01((B - 6) / 2)
    return St(d=d, heat=heat, beta=math.radians(9), th=TH_C + (TH_O - TH_C) * k, psi=PSI_ON + (PSI_OFF - PSI_ON) * k, on=False)

def bimetal_inset(d, heat):
    key = ('bmi', round(d, 2), round(heat, 2))
    if key in _ST: return _ST[key]
    cam = Cam((0, 0, 400), (0, 0, 0), fov=2 * math.degrees(math.atan(13.0 / 400)), W=96, H=96)
    ms = []
    n = 12; L = 22.0
    for k in range(n):
        x0 = -11 + L * k / n; x1 = -11 + L * (k + 1) / n
        y0 = -4 + d * 2.2 * ((x0 + 11) / L) ** 2; y1 = -4 + d * 2.2 * ((x1 + 11) / L) ** 2
        ms.append(bar3((x0, y0 - 1.0), (x1, y1 - 1.0), 2.0, 4, 'bmA' if heat < 0.35 else ('hot1' if heat < 0.7 else 'hot2'), 10))
        ms.append(bar3((x0, y0 + 1.0), (x1, y1 + 1.0), 2.0, 4, 'bmB', 11))
    ms.append(box(4, 7, 4, 'cop', oid=12).xf(T(-12.5, -4, 0)))
    img = render(ms, cam, M, bg=hx('0c1226')).col
    _ST[key] = img
    return img

def draw_over(cx):
    B = cx.u / cx.beat; bi = min(7, int(B + 1e-6)); a = accent(cx)
    st = over_state(B)
    sh = SHOT['over'] if B < 6 else cam_lerp(SHOT['over'], frame_shot(8.0, -4.0, 4.0, sy=280), ease((B - 6) / 2.0))   # 6→8박 smoothstep
    cam = camof(drift(sh, cx.t, 0.3, 0.2))
    fr = rend(breaker(st), cam); bg_dots(fr, cx.t)
    img = fr.col
    braid(img, cam, st.th, st.d)
    zigzag(img, cam, (-9.5, arm_y_at(st.th, -9.5) - 0.9), (-9.5, -16.8))
    if st.on:
        current_dots(img, cam, cx.t, col=hx('f77622') if B > 1 else hx('fee761'), spacing=4.5, speed_bars=4.0)
    # 열 아지랑이(바이메탈 위로 올라가는 점)
    if st.heat > 0.15:
        for j in range(14):
            f = (hash01(j, 1) + tmod(cx.t) / (4 * BEAT) * 2) % 1.0
            x = BM_X0 + BM_L * hash01(j, 2); y = BM_Y + bim_dy(x, st.d) + 1.5 + 7 * f
            px, py = P2(cam, (x, y, 3.0))
            if f < 0.85 and 0 <= int(py) < 480 and 0 <= int(px) < 270:
                img[int(py), int(px)] = hx('f77622') if f < 0.5 else hx('be4a2f')
    # 바이메탈 확대경(두 금속 층)
    if B < 6:
        bx, by = P2(cam, (BM_X0 + BM_L * 0.55, BM_Y, 3.0))
        magnifier(img, bimetal_inset(st.d, st.heat), 58, 344, 40, src_xy=(int(bx), int(by)), ring=hx('f77622'))
        ptext(img, '아래: 황동(잘 늘어남)', 62, 296, hx('e4a672'), 9, box=True, center=True)
        ptext(img, '위: 인바(거의 그대로)', 62, 392, hx('c0cbdc'), 9, box=True, center=True)
    # 전류·온도 판(왼쪽 위)
    panel(img, 12, 168, 92, 38)
    amp = 1.0 + 0.45 * clamp01(B / 0.6) if st.on else 0.0
    ptext(img, f'전류 {amp:.2f}배' if st.on else '전류 0', 58, 172, hx('feae34') if st.on else hx('63c74d'), 11, box=False, center=True)
    hb = int(78 * st.heat)
    img[190:200, 18:96] = hx('262b44'); img[190:200, 18:18 + hb] = hx('e43b44') if st.heat > 0.6 else hx('f77622')
    for k in range(1, 6): img[190:192, 18 + k * 13] = hx('5a6988')
    # 박 강세
    tipx = BM_X0 + BM_L
    if bi < 6 and a > 0.1:
        x, y = P2(cam, (tipx, BM_Y + bim_dy(tipx, st.d), 3.0)); star(img, x, y, 2 + 5 * a, hx('ff5a3c'))
    if bi == 6:
        x, y = P2(cam, (TB[0] + TB_R, TB[1] + 2.0, 4.0)); star(img, x, y, 3 + 8 * a); burst(img, x, y, 1 - a, n=10, r0=8, r1=24)
        hx_, hy_ = P2(cam, (H0[0] + 12, H0[1], 0)); burst(img, hx_, hy_, 1 - a, hx('ffffff'), n=8, r0=6, r1=16)
        flash(img, a * 0.8)
    if bi == 7 and a > 0.1:
        x, y = P2(cam, (-13.5, -6.0, 2.0)); star(img, x, y, 2 + 5 * a, hx('63c74d'))
    # 밀대 화살표(휠 때)
    if 2 <= B < 6:
        x, y = P2(cam, (ROD_X + 2.4, -8.0, 3.6)); thick_arrow(img, x + 4, y + 10, x + 4, y - 8, hx('ff5a3c'), 4)
    if B >= 6:
        x, y = P2(cam, (H0[0] + 14, H0[1] - 7, 0)); callout(img, "'탁!' OFF", min(228, x + 10), y + 40, x, y, hx('ff5a3c'))
        x, y = P2(cam, (-13.5, -6.0, 2.0)); callout(img, '접점 열림', x + 10, min(392, y + 60), x, y, hx('c0cbdc'))
    cx.tag_xy = (8, 224)
    return img

# =====================================================================
# 4. 단락: 코일 → 플런저 → 접점 열림 → 아크
# =====================================================================
def short_state(B):
    """B: 단락 시작부터 박(0~8 = 0~4.17ms)."""
    stroke = 0.0 if B < 1 else (3.5 * eo((B - 1) / 1.0, 1.8) if B < 2 else 3.5 + 1.5 * eo((B - 2) / 0.6, 1.8))
    mag = clamp01(B / 0.5)
    lift_plg = max(0.0, stroke - 3.1)
    beta = min(math.radians(9), math.asin(min(1.0, lift_plg / 12.0)))
    th = TH_C if B < 2 else TH_C + (TH_O - TH_C) * eo((B - 2) / 1.6, 1.6)
    return St(stroke=stroke, mag=mag, hot_coil=1.0, beta=beta, th=th)

def arc_roots(B, st):
    """아크 양끝(xy). B 2~4: 접점 사이, 4.5~7: 러너 따라 왼쪽, 7~8: 소호실 입구."""
    tip = arm_tip(st.th); top = np.array([-13.5, -1.8]); bot = np.array([tip[0], tip[1] - 1.0])
    k = eo((B - 4.5) / 2.5, 1.6) if B >= 4.5 else 0.0
    def along(run, k):
        pts = np.array(run); seg = np.linalg.norm(np.diff(pts, axis=0), axis=1); L = seg.sum(); s = k * L
        j = 0
        while j < len(seg) - 1 and s > seg[j]: s -= seg[j]; j += 1
        return pts[j] + (pts[j + 1] - pts[j]) * min(1.0, s / seg[j])
    if k > 0:
        top = top * (1 - min(1, k * 3)) + along(UP_RUN, k * 0.62) * min(1, k * 3)
        bot = bot * (1 - min(1, k * 3)) + along(LO_RUN, k * 0.62) * min(1, k * 3)
    return top, bot

def current_graph(img, tms, y0=330, h=62, title=True):
    """반 주기 그래프: 점선 = 예상 단락 전류(sin), 굵은 선 = 실제(제한) 전류. tms: 지금 시각(ms)."""
    x0, w = 14, 242
    panel(img, x0, y0, w, h)
    ym = y0 + h - 8; amp = h - 22
    T_end = 8.333
    xs = np.arange(x0 + 4, x0 + w - 4)
    tt = (xs - (x0 + 4)) / (w - 8) * T_end
    pros = np.sin(math.pi * tt / T_end)
    act = np.array([i_act(x) for x in tt])
    img[ym, x0 + 2:x0 + w - 2] = hx('3a4466')
    for xi, p in zip(xs[::3], pros[::3]):
        yy = int(round(ym - p * amp)); img[yy, xi] = hx('5a6988')
    for xi, tv, v in zip(xs, tt, act):
        if tv > tms: break
        yy = int(round(ym - v * amp)); img[yy - 1:yy + 2, xi] = hx('fee761')
    xn = int(x0 + 4 + min(1.0, tms / T_end) * (w - 8))
    img[y0 + 14:ym + 1, xn] = WHT
    vn = i_act(min(tms, T_end)); yy = int(round(ym - vn * amp))
    img[yy - 2:yy + 3, xn - 2:xn + 3] = INK; img[yy - 1:yy + 2, xn - 1:xn + 2] = hx('fee761')
    ptext(img, '예상 전류', x0 + 92, y0 + 4, hx('8b9bb4'), 9, box=False)
    ptext(img, '실제 전류', x0 + 8, y0 + 4, hx('fee761'), 9, box=False)
    ptext(img, '8.3ms', x0 + w - 32, ym - 12, WHT, 9, box=False)
    ptext(img, f'{min(tms, T_end):.1f}ms', xn, ym + 1 - 0, WHT, 9, box=False, center=True) if False else None

T_OPEN, T_EXT = 1.05, 5.73
def i_act(tms):
    """실제(제한) 전류 모양(예상 최대 = 1): 접점이 열리면(1.05ms) 아크 전압이 커져 5.7ms에 0."""
    p = math.sin(math.pi * tms / 8.333)
    if tms < T_OPEN: return p
    if tms >= T_EXT: return 0.0
    f = (tms - T_OPEN) / (T_EXT - T_OPEN)
    p0 = math.sin(math.pi * T_OPEN / 8.333)
    return (p0 + 0.55 * math.sin(math.pi * f) * (1 - f) * 2.2) * (1 - f) ** 1.3

def draw_short(cx):
    B = cx.u / cx.beat; bi = min(7, int(B + 1e-6)); a = accent(cx)
    st = short_state(B)
    sh = SHOT['short']
    if B >= 4: sh = cam_lerp(SHOT['short'], frame_shot(-16.0, -6.0, 4.5, sy=268), ease((B - 4) / 2.0))   # 4→6박 smoothstep
    cam = camof(drift(sh, cx.t, 0.25, 0.2))
    fr = rend(breaker(st), cam); bg_dots(fr, cx.t)
    img = fr.col
    braid(img, cam, st.th, st.d)
    zigzag(img, cam, (-9.5, arm_y_at(st.th, -9.5) - 0.9), (-9.5, -16.8))
    field_lines(img, cam, cx.t, st.mag)
    tms = B / 8 * 4.1667
    cut = None if B < 2 else None
    current_dots(img, cam, cx.t, col=WHT, spacing=3.2, speed_bars=6.0)
    if B >= 2:
        top, bot = arc_roots(B, st)
        arc_line(img, P2(cam, (top[0], top[1], 2.4)), P2(cam, (bot[0], bot[1], 2.4)), cx.fi, 1, 2.0 + 1.5 * (B > 4))
        if bi >= 4:
            # 반전: 불꽃 속으로도 전류 알갱이가 지나감
            for j in range(4):
                f = ((tmod(cx.t) / BEAT) * 1.5 + j / 4) % 1.0
                p = top * (1 - f) + bot * f; x, y = P2(cam, (p[0], p[1], 2.6))
                img[int(y) - 1:int(y) + 2, int(x) - 1:int(x) + 2] = INK; img[int(y):int(y) + 2, int(x):int(x) + 2] = WHT
    # 박 강세
    if a > 0.1:
        if bi == 0: x, y = P2(cam, (CX_COIL + COIL_RO, 13.0, 3.0)); star(img, x, y, 3 + 6 * a, hx('2ce8f5'))
        elif bi == 1: x, y = P2(cam, (CX_COIL, PLG_Y1 - st.stroke, 3.0)); star(img, x, y, 3 + 6 * a, hx('2ce8f5'))
        elif bi == 2:
            x, y = P2(cam, (CX_COIL, arm_y_at(TH_C, CX_COIL) + 1.0, 3.0)); star(img, x, y, 3 + 8 * a); burst(img, x, y, 1 - a, n=10, r0=6, r1=20)
            flash(img, a * 0.7)
        elif bi == 3: x, y = P2(cam, (TB[0] + TB_R, TB[1] + 2.0, 4.0)); star(img, x, y, 2 + 6 * a, hx('63c74d'))
        else:
            top, bot = arc_roots(B, st); m_ = (top + bot) / 2; x, y = P2(cam, (m_[0], m_[1], 3.0)); star(img, x, y, 3 + 6 * a, hx('feae34'))
    # 이름표
    if B < 4:
        x, y = P2(cam, (CX_COIL - 4.0, PLG_Y1 - st.stroke - 2.0, 3.0)); callout(img, '플런저', max(40, x - 46), y - 6, x, y, hx('86c8f0'))
        if B >= 1.5:
            x, y = P2(cam, (CX_COIL + 0.4, arm_y_at(st.th, CX_COIL) + 1.4, 3.0)); callout(img, '핀이 쾅!', min(226, x + 60), y - 22, x, y, hx('fee761'))
    else:
        top, bot = arc_roots(B, st); m_ = (top + bot) / 2; x, y = P2(cam, (m_[0], m_[1], 3.0))
        callout(img, '아크 = 불꽃 전류', min(214, x + 70), max(186, y - 40), x + 4, y, hx('feae34'))
    current_graph(img, tms)
    cx.tag_xy = (8, 162)
    return img

# =====================================================================
# 5. 소호실: 아크 쪼개짐 → 식음 → 0A
# =====================================================================
def draw_arc(cx):
    B = cx.u / cx.beat; bi = min(7, int(B + 1e-6)); a = accent(cx)
    st = short_state(8.0); st.mag = max(0.0, 1 - B / 3.0); st.hot_coil = 1.0 if B < 3 else 0.0
    if B < 4: sh = SHOT['arc']
    else: sh = cam_lerp(SHOT['arc'], frame_shot(-14.0, -9.0, 4.5, sy=262), ease((B - 4) / 2.0))   # 4→6박 smoothstep
    cam = camof(drift(sh, cx.t, 0.2, 0.15))
    fr = rend(breaker(st), cam); bg_dots(fr, cx.t)
    img = fr.col
    zigzag(img, cam, (-9.5, arm_y_at(st.th, -9.5) - 0.9), (-9.5, -16.8))
    tms = 4.1667 + B / 8 * 4.1667
    ext = tms >= T_EXT
    if not ext:
        life = clamp01((T_EXT - tms) / (T_EXT - 4.1667))
        xr = (CH_X0 + CH_X1) / 2 + 1.0 + 2.0 * (1 - life)
        ys = [UP_RUN[-1][1] - 0.4] + [y for y in PLATES_Y] + [LO_RUN[-1][1] + 0.4]
        if B < 0.35:
            arc_line(img, P2(cam, (xr, ys[0], 5.0)), P2(cam, (xr, ys[-1], 5.0)), cx.fi, 2, 3.0)
        else:
            for j in range(len(ys) - 1):
                ya, yb = ys[j] - 0.45, ys[j + 1] + 0.45
                if j > 0: ya = ys[j] - 0.4
                gap_pts = (P2(cam, (xr + 0.8 * math.sin(j * 1.7), ya, 5.0)), P2(cam, (xr + 0.8 * math.sin(j * 1.7 + 1), yb, 5.0)))
                if hash01(j, cx.fi % 13) < 0.55 + 0.45 * life:
                    arc_line(img, gap_pts[0], gap_pts[1], cx.fi, 10 + j, 1.2 * life + 0.4, col_core=WHT if life > 0.4 else hx('feae34'))
            # 식는 열(철판이 열을 가져감): 주황 점
            for j in range(18):
                f = (hash01(j, 4) + tmod(cx.t) / (4 * BEAT) * 3) % 1.0
                px, py = P2(cam, (xr - 2 - 9 * f, PLATES_Y[j % 10] - 1.0, 5.0))
                if 0 <= int(py) < 480 and 0 <= int(px) < 270: img[int(py), int(px)] = hx('f77622') if f < 0.5 else hx('733e39')
        # 철판에 숫자: 작은 아크 10+1개
        if B >= 0.35 and B < 4:
            x, y = P2(cam, (CH_X0 - 1.5, -16.0, 5.0))
            ptext(img, '작은 불꽃 11개', max(46, x - 6), y - 70, hx('feae34'), 11, box=True, center=True)
    # 박 강세
    if a > 0.1:
        if bi < 4 and not ext:
            for j in (0, 4, 9):
                x, y = P2(cam, (CH_X1 - 1.0, PLATES_Y[j], 5.0)); star(img, x, y, 1 + 4 * a, hx('feae34'))
        elif bi >= 3 and ext and bi < 5:
            x, y = P2(cam, ((CH_X0 + CH_X1) / 2, -16.0, 5.0)); star(img, x, y, 3 + 8 * a, hx('63c74d')); burst(img, x, y, 1 - a, hx('63c74d'), n=10, r0=8, r1=22)
        else:
            x, y = P2(cam, (-13.5, -6.0, 2.0)); star(img, x, y, 2 + 5 * a, hx('63c74d'))
    if ext:
        x, y = P2(cam, (-13.5, -6.0, 2.0)); callout(img, '0A · 끊김', min(220, x + 70), max(186, y - 30), x, y, hx('63c74d'))
    current_graph(img, tms)
    if ext:
        xe = 14 + 4 + int(T_EXT / 8.333 * 234)
        ptext(img, f'{T_EXT:.1f}ms에 0A', xe + 6, 330 + 18, hx('63c74d'), 9, box=False, center=True)
    cx.tag_xy = (8, 162)
    return img

# =====================================================================
# 6. 누전차단기(영상변류기)
# =====================================================================
ZR_O, ZR_I, ZH = 15.0, 9.0, 7.0
def rcd_static():
    if 'rcd' in _ST: return _ST['rcd']
    ms = []
    # 바닥판(회로 기판 느낌)
    ms.append(box(90, 1.2, 60, 'dark', oid=300, outline=False).xf(T(8, -36, 0)))
    for s, mat, x in ((1, 'wireL', -3.2), (-1, 'wireN', 3.2)):
        ms.append(cyl(2.0, 64.0, 12, mat, y0=-34.0, oid=310 if s > 0 else 311).xf(T(x, 0, 0)))
    # 계전기(트립 코일) 상자
    ms.append(box(12, 14, 10, 'relay', oid=330).xf(T(34, 6, 0)))
    ms.append(box(12.4, 4, 10.4, 'dark', oid=331).xf(T(34, 14.5, 0)))
    _ST['rcd'] = ms
    return ms

def rcd_dynamic(leak, tripped, plg):
    ms = [lathe([(ZR_I, -ZH / 2), (ZR_O, -ZH / 2), (ZR_O, ZH / 2), (ZR_I, ZH / 2), (ZR_I, -ZH / 2)], 28, 'feon' if leak > 0.5 and not tripped else 'ferr', close=False, oid=320)]
    # 감지 코일(철심 오른쪽에 감긴 구리 띠)
    for k in range(7):
        a = math.radians(-30 + 10 * k)
        ms.append(box(7.5, 8.6, 1.2, 'cophot' if (leak > 0.5 and not tripped) else 'cop', oid=321).xf(chain(Ry(-a), T((ZR_O + ZR_I) / 2, 0, 0))))
    ms.append(cyl(1.6, 8.0, 10, 'steel', y0=12.0 - plg, oid=332).xf(T(34, 0, 0)))
    return ms

def draw_rcd(cx):
    B = cx.u / cx.beat; bi = min(7, int(B + 1e-6)); a = accent(cx)
    leak = 1.0 if B >= 4 else 0.0
    tripped = B >= 5.0
    plg = 4.0 * eo((B - 4.6) / 0.3, 2.0) if B >= 4.6 else 0.0
    sh = frame_shot(8.0, -4.0, 4.5, yaw=45, elev=30, sy=300)
    cam = camof(drift(sh, cx.t, 0.4, 0.3))
    fr = rend(rcd_static() + rcd_dynamic(leak, tripped, plg), cam); bg_dots(fr, cx.t)
    img = fr.col
    # 감지 코일 → 계전기 선
    p0 = P2(cam, (ZR_O, 2.0, 0)); p1 = P2(cam, (28.0, 4.0, 0))
    line2(img, p0[0], p0[1] + 1, p1[0], p1[1] + 1, INK); line2(img, *p0, *p1, hx('feae34') if leak and not tripped else hx('733e39'))
    # 전류 알갱이: L은 아래로(들어감), N은 위로(나옴)
    ph = tmod(cx.t) / (4 * BEAT)
    if not tripped:
        for x, sgn, col in ((-3.2, -1, hx('feae34')), (3.2, 1, hx('86c8f0'))):
            for j in range(9):
                f = (j / 9 + ph * 2) % 1.0; y = 30 - 60 * f if sgn < 0 else -30 + 60 * f
                if sgn > 0 and leak and j % 9 == 0: continue
                px, py = P2(cam, (x, y, 2.2)); img[int(py) - 1:int(py) + 2, int(px) - 1:int(px) + 2] = INK; img[int(py):int(py) + 2, int(px):int(px) + 2] = col
        # 자기장 고리(각 선 둘레, 반대 방향 → 상쇄)
        for x, sgn, col in ((-3.2, 1, hx('f77622')), (3.2, -1, hx('2ce8f5'))):
            pts = [P2(cam, (x + 6.5 * math.cos(q), 9.0, 6.5 * math.sin(q))) for q in np.linspace(0, 2 * math.pi, 30)]
            off = int(ph * 60) * sgn
            for i in range(len(pts) - 1):
                if ((i + off) // 3) % 2: continue
                line2(img, *pts[i], *pts[i + 1], col)
    # 누전 길: L선 아래에서 땅으로(초록 점선 + 30mA)
    if leak and not tripped:
        g0 = (-3.2, -22.0, 0.0); g1 = (-24.0, -22.0, 0.0); g2 = (-24.0, -34.0, 0.0)
        for (p, q) in ((g0, g1), (g1, g2)):
            A_ = P2(cam, p); B_ = P2(cam, q); line2(img, *A_, *B_, hx('63c74d'), dash=2)
        x, y = P2(cam, g2)
        for k in range(3): line2(img, x - 8 + 2 * k, y + 3 * k, x + 8 - 2 * k, y + 3 * k, hx('63c74d'))
        for j in range(4):
            f = (ph * 4 + j / 4) % 1.0; q = P2(cam, (-3.2 - 20.8 * min(1, f * 2), -22.0 - (12 * max(0, f * 2 - 1)), 0))
            img[int(q[1]) - 1:int(q[1]) + 2, int(q[0]) - 1:int(q[0]) + 2] = INK; img[int(q[1]):int(q[1]) + 2, int(q[0]):int(q[0]) + 2] = hx('a8f0a0')
        callout(img, '누전 30mA', max(44, x - 10), min(392, y + 28), x, y, hx('63c74d'))
    for x, lb, col in ((-3.2, 'L', hx('feae34')), (3.2, 'N', hx('86c8f0'))):
        px, py = P2(cam, (x, 20.0, 0)); ptext(img, lb, px + (-14 if lb == 'L' else 14), py - 6, col, 11, box=True, center=True)
    # 숫자 판(위): 들어감 / 나옴 / 차이
    panel(img, 12, 166, 246, 44, border=hx('68386c'))
    ina = '20.000A'; outa = '20.000A' if not leak else '19.970A'
    if tripped: ina = outa = '0.000A'
    ptext(img, '들어감(L)', 50, 170, hx('feae34'), 9, box=False, center=True)
    ptext(img, ina, 50, 184, WHT, 11, box=False, center=True)
    ptext(img, '나옴(N)', 135, 170, hx('86c8f0'), 9, box=False, center=True)
    ptext(img, outa, 135, 184, WHT, 11, box=False, center=True)
    dif = '0mA' if not leak else '30mA'
    if tripped: dif = '차단!'
    ptext(img, '차이', 220, 170, hx('f6757a'), 9, box=False, center=True)
    ptext(img, dif, 220, 184, hx('63c74d') if not leak else hx('ff5a3c'), 11, box=False, center=True)
    if leak:
        tms = min(25.0, (B - 4) / 1.0 * 25.0)
        ptext(img, (f'{tms:.0f}ms' if not tripped else '25ms에 차단') + ' (30ms 이내)', 135, 216, hx('fee761') if not tripped else hx('63c74d'), 9, box=True, center=True)
    # 이름표
    x, y = P2(cam, ((ZR_O + ZR_I) / 2 + 1.0, ZH / 2 + 2.0, 1.0))
    callout(img, '감지 코일', min(214, x + 20), min(392, y + 64), x, y, hx('feae34'))
    x, y = P2(cam, (34, 12, 5)); callout(img, '트립 코일', min(226, x + 14), y - 28, x, y, hx('c0cbdc'))
    if not leak:
        x, y = P2(cam, (0, 9.0, 0)); ptext(img, '상쇄 = 0', x, y - 34, hx('2ce8f5'), 11, box=True, center=True)
    # 박 강세
    if a > 0.1:
        if bi < 4:
            x, y = P2(cam, ((-3.2, 3.2)[bi % 2], 20.0 - 10 * (bi // 2), 2.0)); star(img, x, y, 2 + 5 * a)
        elif bi == 4:
            x, y = P2(cam, (ZR_O, 0.0, 0)); star(img, x, y, 3 + 7 * a, hx('ff5a3c')); burst(img, x, y, 1 - a, hx('ff5a3c'), n=10, r0=6, r1=20)
        elif bi == 5:
            x, y = P2(cam, (34, 14, 5)); star(img, x, y, 3 + 8 * a); burst(img, x, y, 1 - a, n=10, r0=8, r1=24); flash(img, a * 0.7)
        else:
            x, y = P2(cam, (0, 0, 2)); star(img, x, y, 2 + 5 * a, hx('63c74d'))
    cx.tag_xy = (8, 236)
    return img

# =====================================================================
# 7. 정리(아이소, 박마다 지키는 장치)
# =====================================================================
def draw_sum(cx):
    B = cx.u / cx.beat; bi = min(3, int(B + 1e-6)); a = accent(cx)
    nm = ['bim', 'coil', None, 'hdl'][bi]
    st = St(hl={nm} if nm else set())
    fr, cam, img = draw_iso_common(cx, st, B)
    current_dots(img, cam, cx.t)
    if nm is None:
        ptext(img, '누전 → 누전차단기(ZCT)', 135, 176, hx('f6757a'), 11, box=True, center=True, border=hx('b55088'))
        if a > 0.1: star(img, 135, 200, 3 + 6 * a, hx('f6757a'))
    else:
        lbl = {'bim': ('열 → 바이메탈', hx('ff5a3c')), 'coil': ('자석 → 코일', hx('2ce8f5')), 'hdl': ("'탁!'", hx('fee761'))}[nm]
        px, py = P2(cam, (*part_point(nm), 2.0))
        callout(img, lbl[0], int(np.clip(px + (60 if nm != 'hdl' else 30), 60, 210)), int(np.clip(py + 46, 180, 392)), px, py, lbl[1])
        if a > 0.1: star(img, px, py, 3 + 6 * a, lbl[1])
    cx.tag_xy = None
    return img

DRAW = {'real': draw_real, 'parts': draw_parts, 'over': draw_over, 'short': draw_short, 'arc': draw_arc, 'rcd': draw_rcd,
        'sum': draw_sum, 'end': draw_end}

def draw3(cx):
    return DRAW[cx.seg['id']](cx)
