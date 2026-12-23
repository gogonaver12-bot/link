"""차동기어(디퍼렌셜) 편(2세대, 3D 도트). 뒷바퀴굴림 승용차 오픈 디퍼렌셜 절개도. 단위 1 = 1mm, 실제 비율:
  링기어 바깥지름 190.5mm(Ford 7.5인치 액슬, Mustang 1979-2011), 링 41T / 피니언 11T(3.73:1, 이 액슬 기어비 중 하나),
  사이드 기어 16T, 스파이더(디퍼렌셜 피니언) 10T 2개, 크로스 핀, 액슬축 지름 30.7mm(1.21인치, 28스플라인),
  액슬 튜브 지름 71mm(2.80인치), 뒤 트레드 1,598mm(2010 Mustang V6 62.9인치), 타이어 P215/60R17(지름 690mm).
  그림 단순화: 하이포이드 오프셋 없이 직선 베벨 기어, 피니언 베어링·심 생략.
축: 액슬 = x(+x = 코너 바깥쪽 바퀴), 위 = y, 앞(드라이브축 쪽) = +z. 원점 = 캐리어 가운데(스파이더·사이드 기어 꼭짓점).
노래: beats/s-differential 85bpm 13마디(원래 112bpm을 느리게). CYCLE_BEATS=4: 한 사이클 = 링기어 1바퀴. slow=1이면 1마디에 1바퀴 = 60km/h의 1/22."""
import numpy as np, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import *
from PIL import Image, ImageDraw, ImageFont

ENGINE3 = True
SCENE_Y = 120
NEXT_TEXT = '다음 원리: 자동변속기는 어떻게 혼자 기어를 바꿀까?'
LOOP_MODE = 'cycle'

BPM = 85                         # beats/s-differential
BEAT = 60 / BPM
TIRE_D = 17 * 25.4 + 2 * 215 * 0.60          # P215/60R17 = 689.8mm
V_KMH = 60.0
REAL_PERIOD = 1.0 / ((V_KMH / 3.6) / (math.pi * TIRE_D / 1000.0))   # 60km/h에서 바퀴(=링기어) 1바퀴 0.130초
CYCLE_BEATS = 4
REAL_SLOW = REAL_PERIOD / (CYCLE_BEATS * BEAT)

TRACK = 1598.0; HT = TRACK / 2                # 뒤 트레드(바퀴 가운데 사이)
TIRE_R = TIRE_D / 2; RIM_R = 17 * 25.4 / 2
R_TURN = 5000.0                               # 예시 코너: 액슬 가운데 반지름 5m(가정)
E_TURN = HT / R_TURN                          # 바깥 +16%, 안쪽 -16%

TC = {'pin': (200, 150, 30), 'ring': (220, 100, 40), 'spd': (30, 150, 130), 'side': (50, 110, 200), 'ok': (60, 150, 70),
      'out': (210, 60, 60), 'in': (40, 120, 220), 'ice': (40, 150, 210), 'tq': (200, 70, 60)}
SEGMENTS = [
    dict(id='real', bars=1, slow=REAL_SLOW, label='실제 속도', sub='바퀴는 60km/h 속도 · 코너는 예시',
         caps=[(0, '90도 꺾으면', '바깥 2.5m 더!', '90° turn: outer wheel rolls 2.5 m more')]),
    dict(id='parts', bars=2, slow=1, sub='60km/h를 느리게 · 직진 · 절개도',
         caps=[(0, '드라이브축이 피니언을', '피니언이 링기어를 돌림', 'Driveshaft turns pinion, pinion turns ring'),
               (4, '링기어는 캐리어와 한 몸', '속엔 작은 기어 4개', 'Ring bolts to the carrier: 4 small gears inside')],
         tags=[(0, 2, '피니언 11T|PINION', TC['pin']), (2, 4, '링기어 41T|RING GEAR', TC['ring']),
               (4, 6, '스파이더 기어 2개|SPIDER GEARS', TC['spd']), (6, 8, '사이드 기어 → 바퀴|SIDE GEARS', TC['side'])]),
    dict(id='straight', bars=2, slow=1, sub='직진 · 캐리어 확대',
         caps=[(0, '직진할 땐', '스파이더가 안 돈다', "Straight: spiders don't spin"),
               (4, '통째로 같이 돌아', '양쪽 바퀴 같은 속도', 'One piece: both wheels at ring speed')],
         tags=[(0, 4, '직진|STRAIGHT', TC['ok']), (4, 8, '왼쪽 = 오른쪽|LEFT = RIGHT', TC['ok'])]),
    dict(id='turn_wide', bars=2, slow=0.5, sub='코너 반지름 5m(예) · 위에서',
         caps=[(0, '코너에선 바깥 바퀴가', '더 먼 길을 간다', 'In a turn the outer wheel goes farther'),
               (4, '90도 돌면 바깥이', '2.5m 더 굴러간다', '1.6 m track × π/2 = 2.5 m')],
         tags=[(0, 8, '바깥 5.8m · 안쪽 4.2m|TURN RADIUS', TC['out'])]),
    dict(id='turn_gears', bars=2, slow=1, sub='코너 · 캐리어 확대',
         caps=[(0, '그래서 스파이더가', '제자리에서 돈다', 'So the spiders spin on their pin'),
               (4, '바깥 116 · 안쪽 84', '평균은 링기어 100', 'Outer +16%, inner -16%, average = ring')],
         tags=[(0, 4, '스파이더 회전|SPIDERS SPIN', TC['spd']), (4, 8, '(116+84)÷2 = 100|AVERAGE = RING', TC['ring'])]),
    dict(id='ice', bars=2, slow=1, sub='오른쪽 바퀴만 빙판',
         caps=[(0, '반전! 한쪽이 얼음이면', '그쪽만 헛돈다', 'Twist: the wheel on ice just spins'),
               (4, '힘은 늘 양쪽 똑같이', '얼음이 버틴 만큼만', 'Equal torque, only what the ice holds')],
         tags=[(0, 4, '얼음 쪽 200%|ICE WHEEL 2×', TC['ice']), (4, 8, '토크 반반|EQUAL TORQUE', TC['tq'])]),
    dict(id='sum', bars=1, slow=1, sub='오픈 디퍼렌셜',
         caps=[(0, '기어 6개로', '두 바퀴를 따로!', 'Six gears let two wheels split')]),
    dict(id='end', bars=1, slow=1, label='차동기어', sub='피니언 · 링기어 · 스파이더 · 사이드 기어'),
]
SFX = {
    'real': [(0.0, 'tick', 0.32), (0.5, 'tick', 0.22)],                     # 링기어 톱니 지나는 소리(1초 15번)
    'parts': [(0.0, 'clunk', 0.7), (0.25, 'click', 0.55), (0.5, 'clunk', 0.6), (0.75, 'click', 0.55)],
    'straight': [(0.0, 'whoosh', 0.35), (0.25, 'tick', 0.55), (0.5, 'whoosh', 0.35), (0.75, 'tick', 0.55)],
    'turn_wide': [(0.0, 'hiss', 0.8), (0.5, 'hiss', 0.55)],                  # 타이어 끽(박마다)
    'turn_gears': [(0.0, 'click', 0.75), (0.25, 'tick', 0.6), (0.5, 'click', 0.75), (0.75, 'tick', 0.6)],
    'ice': [(0.0, 'clunk', 0.85), (0.25, 'whoosh', 0.7), (0.5, 'whoosh', 0.7), (0.75, 'whoosh', 0.7)],
    'sum': [(0.0, 'hit', 0.6), (0.25, 'click', 0.5), (0.5, 'click', 0.5), (0.75, 'click', 0.5)],
    'end': [(0.0, 'whoosh', 0.35), (0.25, 'click', 0.45), (0.5, 'click', 0.45), (0.75, 'tick', 0.3)],
}
# 구간별 바깥/안쪽 속도 차(e): 바깥(오른쪽 사이드 기어) = 링 × (1+e), 안쪽 = 링 × (1-e). (시작값, 끝값, 바뀌는 사이클)
E_OF = {'real': (E_TURN, E_TURN, 0.0), 'parts': (0.0, 0.0, 0.0), 'straight': (0.0, 0.0, 0.0), 'turn_wide': (E_TURN, E_TURN, 0.0),
        'turn_gears': (0.0, E_TURN, 0.25), 'ice': (E_TURN, 1.0, 0.25), 'sum': (E_TURN, E_TURN, 0.0), 'end': (E_TURN, E_TURN, 0.0)}

# =====================================================================
# 재료
# =====================================================================
M = dict(MATS)
M.update({
    'gear':  ramp('181425', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff'),
    'ringg': ramp('3e2731', '733e39', 'be4a2f', 'f77622', 'feae34', 'fff4b0'),   # 링기어(주황 강조)
    'ping':  ramp('3e2731', '8a5a14', 'c08a24', 'feae34', 'fee761', 'fff4b0'),   # 피니언(금색)
    'spd':   ramp('193c3e', '265c42', '3e8948', '63c74d', 'a8f0a0', 'ffffff'),   # 스파이더(초록)
    'sideo': ramp('3e2731', '733e39', 'a22633', 'e43b44', 'f6757a', 'ffd0c0'),   # 바깥 사이드 기어(빨강)
    'sidei': ramp('181425', '124e89', '2f6db8', '0099db', '86c8f0', 'ffffff'),   # 안쪽 사이드 기어(파랑)
    'carr':  ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),   # 캐리어(주철)
    'house': ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),   # 하우징(주철)
    'shaft': ramp('181425', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff'),
    'tire':  ramp('0e0c18', '181425', '262b44', '3a4466', '5a6988', '8b9bb4'),
    'rim':   ramp('262b44', '5a6988', '8b9bb4', 'c0cbdc', 'dfe6f0', 'ffffff'),
    'ice':   ramp('124e89', '2f6db8', '0099db', '86c8f0', 'c0e8ff', 'ffffff'),
    'road':  ramp('0e0c18', '181425', '262b44', '3a4466', '5a6988', '8b9bb4'),
    'mat':   ramp('080b18', '0e1326', '141b34', '1a2442', '222e54', '2e3c6a'),
    'capc':  ramp('3e2731', '5a3a3a', '733e39', 'b86f50', 'e4a672', 'ead4aa'),   # 단면(따뜻한 색)
})
M['_shiny'] = set(MATS['_shiny']) | {'gear', 'ringg', 'ping', 'shaft', 'rim', 'spd', 'sideo', 'sidei'}

# =====================================================================
# 치수
# =====================================================================
Z_RING, Z_PIN, Z_SIDE, Z_SPD = 41, 11, 16, 10
D_RING = math.atan2(Z_RING, Z_PIN); D_PIN = math.pi / 2 - D_RING          # 링 75.0°, 피니언 15.0°
RP_RING = 94.0                                                             # 링 피치 반지름(바깥 끝) → 바깥지름 약 190mm
A_RING = RP_RING / math.sin(D_RING)
M_RING = 2 * RP_RING / Z_RING
D_SIDE = math.atan2(Z_SIDE, Z_SPD); D_SPD = math.pi / 2 - D_SIDE           # 사이드 58.0°, 스파이더 32.0°
A_DIFF = 40.0
M_DIFF = 2 * A_DIFF * math.sin(D_SIDE) / Z_SIDE
R_AXLE = 30.7 / 2
R_TUBE = 71.0 / 2

# =====================================================================
# 도형
# =====================================================================
def loft(loops, mat, **kw):
    """같은 점 수 고리들을 차례로 잇고 마지막을 처음과 이음(닫힌 관)."""
    L = [np.asarray(l, float) for l in loops]; n = len(L[0]); k = len(L)
    V = np.vstack(L); F = []
    for j in range(k):
        j2 = (j + 1) % k
        for i in range(n):
            i2 = (i + 1) % n
            a, b, c_, d = j * n + i, j * n + i2, j2 * n + i2, j2 * n + i
            F += [(a, b, c_), (a, c_, d)]
    return Mesh(V, F, mat, **kw)

def bevel_local(z, delta, A_out, f, mod, T, phase):
    """베벨 기어(로컬): 축 = +y, 피치 원뿔 꼭짓점 = 원점, 톱니는 꼭짓점 쪽을 봄. phase: 톱니 사이 골 가운데 각."""
    p = 2 * math.pi / z; add, ded = 0.9 * mod, 1.15 * mod
    ang, hh = [], []
    for k in range(z):
        a0 = phase + k * p
        for (fr, h) in ((0.0, -ded), (0.12, -ded), (0.34, add), (0.66, add), (0.88, -ded)):
            ang.append(a0 + fr * p); hh.append(h)
    ang = np.array(ang); hh = np.array(hh)
    rad = np.stack([np.cos(ang), np.zeros_like(ang), -np.sin(ang)], 1)
    sd, cd = math.sin(delta), math.cos(delta)
    def loop(s, hvals):
        k_ = s / A_out
        P = s * (sd * rad + np.array([0, cd, 0])[None]) + (hvals * k_)[:, None] * (cd * rad + np.array([0, -sd, 0])[None])
        return P
    back = np.full_like(hh, -ded - T)
    return loft([loop(A_out, hh), loop(A_out * f, hh), loop(A_out * f, back), loop(A_out, back)], 'gear')

def lathe_x(profile, n, mat, **kw):
    return lathe(profile, n, mat, close=False, **kw).xf(Rz(-math.pi / 2))

def lathe_z(profile, n, mat, **kw):
    return lathe(profile, n, mat, close=False, **kw).xf(Rx(math.pi / 2))

def closed(prof): return list(prof) + [prof[0]]

def spin_pat(theta, n=8, width=0.2, deep=-2):
    """x축 둘레 줄무늬(돌아가는 게 보이게)."""
    def pat(Pw):
        a = np.arctan2(Pw[:, 1], -Pw[:, 2]) - theta
        fr = (a * n / (2 * math.pi)) % 1.0
        return np.where(fr < width, deep, 0)
    return pat

_cache = {}
def cached(key, fn):
    if key not in _cache: _cache[key] = fn()
    return _cache[key]

def place(m, Mx, mat=None, oid=None, pattern=None):
    q = m.xf(Mx)
    if mat is not None: q.mat = mat
    if oid is not None: q.oid = oid
    if pattern is not None: q.pattern = pattern
    return q

# ---------- 기어 ----------
def ring_gear(th_c):
    g = cached('ring', lambda: bevel_local(Z_RING, D_RING, A_RING, 0.70, M_RING, 12.0, -math.pi / 2 - 0.5 * (2 * math.pi / Z_RING)))
    # 로컬 y → 월드 +x, 접점(+z)에 톱니 가운데
    return place(g, chain(Rx(th_c), Rz(-math.pi / 2)), 'ringg', 21)

def pinion(th_p):
    g = cached('pin', lambda: bevel_local(Z_PIN, D_PIN, A_RING, 0.70, M_RING, 14.0, 0.0))
    ms = [place(g, chain(Rz(th_p), Rx(math.pi / 2)), 'ping', 22)]
    zt = A_RING * math.cos(D_PIN)
    sh = cached('pinsh', lambda: lathe_z([(0, zt - 4), (19, zt - 4), (19, zt + 40), (16, zt + 44), (16, zt + 120), (0, zt + 120)], 16, 'shaft'))
    q = place(sh, Rz(th_p), 'shaft', 23, spin_pat_z(th_p)); q.clip = CLIP_P; q.cap = 'capc'; ms.append(q)
    yk = cached('yoke', lambda: lathe_z([(0, zt + 120), (40, zt + 120), (40, zt + 132), (24, zt + 136), (24, zt + 170), (0, zt + 170)], 20, 'steel'))
    q = place(yk, Rz(th_p), 'steel', 24, spin_pat_z(th_p, 4, 0.18)); q.clip = CLIP_P; q.cap = 'capc'; ms.append(q)
    return ms

def spin_pat_z(theta, n=6, width=0.2):
    def pat(Pw):
        a = np.arctan2(Pw[:, 1], Pw[:, 0]) - theta
        fr = (a * n / (2 * math.pi)) % 1.0
        return np.where(fr < width, -2, 0)
    return pat

def side_gears(th_L, th_R):
    p = 2 * math.pi / Z_SIDE
    g = cached('side', lambda: bevel_local(Z_SIDE, D_SIDE, A_DIFF, 0.68, M_DIFF, 7.0, -0.5 * p))
    hub = cached('sidehub', lambda: lathe([(R_AXLE + 1, 22), (22, 22), (22, 52), (R_AXLE + 1, 52)], 18, 'gear', close=False))
    ms = []
    for (th, Mrot, mat, oid) in ((th_R, Rz(-math.pi / 2), 'sideo', 31), (th_L, Rz(math.pi / 2), 'sidei', 32)):
        Mx = chain(Rx(th), Mrot)
        ms.append(place(g, Mx, mat, oid)); ms.append(place(hub, Mx, mat, oid))
    return ms

def spiders(th_c, phi):
    g = cached('spd', lambda: bevel_local(Z_SPD, D_SPD, A_DIFF, 0.68, M_DIFF, 6.0, 0.0))
    ms = []
    for (flip, oid) in ((np.eye(4), 33), (Rx(math.pi), 34)):
        ms.append(place(g, chain(Rx(th_c), flip, Ry(phi)), 'spd', oid))
    # 크로스 핀(캐리어와 같이 돎)
    ms.append(place(cached('pin8', lambda: cyl(8.0, 104, 10, 'steel')), Rx(th_c), 'steel', 35))
    return ms

def carrier(th_c, clip=None):
    O = [(24, -84), (24, -54), (34, -48), (46, -34), (53, -14), (53, 14), (50, 30), (74, 32), (74, 44), (40, 46), (28, 54), (24, 58), (24, 84)]
    I = [(17, 84), (17, 52), (30, 40), (40, 26), (46, 8), (46, -8), (42, -24), (32, -38), (17, -48), (17, -84)]
    key = ('carr', clip is None)
    m = cached(key, lambda: lathe_x(closed(O + I), 32, 'carr', clip=clip, cap='capc'))
    q = place(m, Rx(th_c), 'carr', 25, spin_pat(th_c, 8, 0.08, -1))
    q.clip = clip; q.cap = 'capc'
    return [q]

# ---------- 하우징·축·바퀴 ----------
CLIP_H = ((0, 1, 0), -18.0)          # 하우징: y > -18 잘라냄(윗부분 걷어낸 절개도)
CLIP_C = ((0, 0, 1), 0.0)            # 캐리어: 앞 절반 잘라냄
CLIP_P = ((0, 1, 0), 0.0)            # 피니언 축: 위 절반 잘라냄(피니언 톱니가 보이게)
CLIP_CB = ((0, 0, -1), 0.0)          # 캐리어: 뒤 절반 잘라냄(뒤에서 보는 화면)
def housing():
    O = [(R_TUBE, -690), (R_TUBE, -160), (62, -140), (98, -112), (118, -70), (124, -20), (124, 20), (118, 70), (98, 112), (62, 140), (R_TUBE, 160), (R_TUBE, 690)]
    I = [(R_TUBE - 6, 690), (R_TUBE - 6, 156), (58, 134), (92, 106), (111, 66), (117, 18), (117, -18), (111, -66), (92, -106), (58, -134), (R_TUBE - 6, -156), (R_TUBE - 6, -690)]
    ms = [lathe_x(closed(O + I), 36, 'house', clip=CLIP_H, cap='capc', oid=1)]
    nose = [(70, 40), (60, 120), (48, 150), (44, 190), (38, 190), (42, 150), (54, 118), (63, 40)]
    ms.append(lathe_z(closed(nose), 24, 'house', clip=CLIP_H, cap='capc', oid=1))
    # 기름(바닥에 고인)
    ms.append(lathe_x([(0, -100), (90, -100), (90, 100), (0, 100)], 24, 'oil', oid=2, clip=[((0, 1, 0), -78.0)], cap='oil'))
    for s in (-1, 1):
        ms.append(cyl(150, 26, 24, 'dark', oid=3).xf(chain(T(s * 700, 0, 0), Rz(math.pi / 2))))
        # 판스프링 받침(실제 액슬처럼)
        ms.append(box(70, 16, 120, 'house', oid=4).xf(T(s * 470, -R_TUBE - 8, 0)))
    return ms

def axle_shafts(th_L, th_R):
    ms = []
    for (s, th) in ((1, th_R), (-1, th_L)):
        m = cached(('ax', s), lambda s=s: cyl(R_AXLE, 760, 10, 'shaft', y0=0.0).xf(chain(T(s * 22 if s > 0 else -782, 0, 0), Rz(-math.pi / 2))))
        ms.append(place(m, Rx(th), 'shaft', 40 + (s > 0), spin_pat(th, 6, 0.18)))
    return ms

def wheels(th_L, th_R, blur=False):
    tire = cached('tire', lambda: lathe_x(closed([(RIM_R, -100), (300, -108), (334, -104), (TIRE_R, -86), (TIRE_R, 86), (334, 104), (300, 108), (RIM_R, 100)]), 40, 'tire'))
    rim = cached('rim', lambda: lathe_x(closed([(0, 30), (90, 30), (RIM_R - 10, 40), (RIM_R - 2, 95), (RIM_R - 2, -95), (RIM_R - 20, -95), (RIM_R - 20, 20), (90, 20), (0, 20)]), 28, 'rim'))
    ms = []
    for (s, th, oid) in ((1, th_R, 50), (-1, th_L, 52)):
        S = np.diag([s, 1, 1, 1.0])
        Mx = chain(T(s * HT, 0, 0), S, Rx(th * s if False else th))
        def tread(Pw, th=th):
            a = np.arctan2(Pw[:, 1], -Pw[:, 2]) - th
            fr = (a * 30 / (2 * math.pi)) % 1.0
            return np.where(fr < 0.35, -1, 0)
        def spokes(Pw, th=th):
            a = np.arctan2(Pw[:, 1], -Pw[:, 2]) - th
            r = np.hypot(Pw[:, 1], Pw[:, 2])
            fr = (a * 5 / (2 * math.pi)) % 1.0
            return np.where((r > 80) & (r < RIM_R - 18) & (fr > 0.2), -3, 0)
        ms.append(place(tire, chain(T(s * HT, 0, 0), S), 'tire', oid, tread))
        ms.append(place(rim, chain(T(s * HT, 0, 0), S), 'rim', oid + 1, spokes))
    return ms

FLOOR_Y = -TIRE_R
def backdrop_rear():
    """뒤에서 보는 화면용: 앞쪽(+z) 벽."""
    def wallp(Pw):
        gx = np.abs(((Pw[:, 0] / 600) + 0.5) % 1 - 0.5) < 0.02
        gy = np.abs(((Pw[:, 1] / 500) + 0.5) % 1 - 0.5) < 0.02
        return np.where(gx | gy, -2, 0)
    ms = [box(9000, 5000, 40, 'wall', pattern=wallp, outline=False, oid=902).xf(T(0, 1800, 2200))]
    for i, x in enumerate((-2700, -900, 900, 2700)):
        ms.append(box(1100, 1300, 10, 'win', emit=True, pattern=lambda Pw: city(Pw / 420.0), oid=920 + i, outline=False).xf(T(x, 1300, 2170)))
        for ddx in (-560, 560):
            ms.append(box(40, 1360, 50, 'trim', oid=940 + i).xf(T(x + ddx, 1300, 2160)))
        ms.append(box(1180, 50, 80, 'trim', oid=960 + i).xf(T(x, 620, 2150)))
    return ms

def backdrop():
    def wallp(Pw):
        gx = np.abs(((Pw[:, 0] / 600) + 0.5) % 1 - 0.5) < 0.02
        gy = np.abs(((Pw[:, 1] / 500) + 0.5) % 1 - 0.5) < 0.02
        return np.where(gx | gy, -2, 0)
    ms = [box(9000, 5000, 40, 'wall', pattern=wallp, outline=False, oid=901).xf(T(0, 1800, -2200))]
    for i, x in enumerate((-2700, -900, 900, 2700)):
        ms.append(box(1100, 1300, 10, 'win', emit=True, pattern=lambda Pw: city(Pw / 420.0), oid=910 + i, outline=False).xf(T(x, 1300, -2170)))
        for ddx in (-560, 560):
            ms.append(box(40, 1360, 50, 'trim', oid=930 + i).xf(T(x + ddx, 1300, -2160)))
        ms.append(box(1180, 50, 80, 'trim', oid=950 + i).xf(T(x, 620, -2150)))
    return ms

def floor_mesh(gam):
    """바닥: 코너 중심 둘레로 도는 줄눈(차가 앞으로 가는 게 보이게). gam = 지금까지 돈 각(rad)."""
    C = np.array([-R_TURN, 0.0])
    def pat(Pw, gam=gam):
        dx = Pw[:, 0] - C[0]; dz = Pw[:, 2] - C[1]
        r = np.hypot(dx, dz); a = np.arctan2(dz, dx) + gam
        radial = np.abs(((a * R_TURN / 900.0) + 0.5) % 1 - 0.5) < 0.03 * (R_TURN / np.maximum(r, 1))
        lane = (np.abs(r - (R_TURN + HT + 260)) < 40) | (np.abs(r - (R_TURN - HT - 260)) < 40)
        return np.where(lane, 1, np.where(radial, -4, -2))
    return box(16000, 20, 16000, 'road', pattern=pat, outline=False, oid=900).xf(T(0, FLOOR_Y - 10, 0))

def floor_tiles_mm():
    def pat(Pw):
        g = (np.abs(((Pw[:, 0] / 400) + 0.5) % 1 - 0.5) < 0.03) | (np.abs(((Pw[:, 2] / 400) + 0.5) % 1 - 0.5) < 0.03)
        chk = ((np.floor(Pw[:, 0] / 400) + np.floor(Pw[:, 2] / 400)) % 2) == 0
        return np.where(g, -4, np.where(chk, -2, -3))
    return box(16000, 20, 16000, 'road', pattern=pat, outline=False, oid=900).xf(T(0, FLOOR_Y - 10, 0))

def ice_patch():
    def pat(Pw):
        s = np.sin(Pw[:, 0] * 0.03 + Pw[:, 2] * 0.05) + np.sin(Pw[:, 2] * 0.011 - Pw[:, 0] * 0.02)
        return np.where(s > 1.1, 1, np.where(s < -1.2, -1, 0))
    return box(560, 6, 1500, 'ice', pattern=pat, outline=False, oid=905).xf(T(HT + 20, FLOOR_Y - 1, -200))

# =====================================================================
# 시간 → 각도
# =====================================================================
def e_int(sid, c):
    """구간 안 c 사이클 동안 ∫e dc."""
    e0, e1, cr = E_OF.get(sid, (0.0, 0.0, 0.0))
    if cr <= 0: return e1 * c
    if c < cr: return e0 * c + (e1 - e0) * c * c / (2 * cr)
    return e0 * c + (e1 - e0) * (c - cr / 2)

def e_now(sid, c):
    e0, e1, cr = E_OF.get(sid, (0.0, 0.0, 0.0))
    if cr <= 0: return e1
    return e0 + (e1 - e0) * min(1.0, c / cr)

def angles(cx, extra=0.0):
    """링(=캐리어), 피니언, 왼(안쪽)·오른(바깥) 사이드 기어, 스파이더(캐리어 기준) 각도."""
    ep = cx.ep; i = cx.si
    psi_rev = 0.0
    for k, s in enumerate(ep.segs[:i]):
        psi_rev += e_int(s['id'], (s['t1'] - s['t0']) / ep.cyc_len(s))
    c_loc = cx.cyc + cx.ph + extra
    psi_rev += e_int(cx.seg['id'], c_loc)
    th_c = 2 * math.pi * (cx.mt + extra)
    psi = 2 * math.pi * psi_rev
    return dict(c=th_c, p=-(Z_RING / Z_PIN) * th_c, R=th_c + psi, L=th_c - psi, phi=-(Z_SIDE / Z_SPD) * psi,
                e=e_now(cx.seg['id'], c_loc))

# =====================================================================
# 렌더(1단위 = 10mm로 줄여서)
# =====================================================================
US = 0.1
S01 = Sc(US)
def _wrap(f): return lambda Pw: f(Pw / US)
_SC = {}
def rend(ms, cam):
    out = []
    for m in ms:
        if m is None: continue
        k = id(m); mm = _SC.get(k)
        if mm is None or mm[0] is not m:
            q = m.xf(S01)
            if m.pattern is not None: q.pattern = _wrap(m.pattern)
            if m.clip is not None:
                cl = m.clip if isinstance(m.clip, list) else [m.clip]
                q.clip = [(n, d * US) for (n, d) in cl]
            mm = (m, q)
            if len(_SC) > 4000: _SC.clear()
            _SC[k] = mm
        out.append(mm[1])
    return render(out, cam, M, bg=BG)

def Cm(eye, target, fov): return Cam(np.asarray(eye, float) * US, np.asarray(target, float) * US, fov=fov)

def oshot(target, yaw, elev, half, dist=6000.0):
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    fov = 2 * math.degrees(math.atan(half / dist))
    return (tuple(np.asarray(target, float) + d * dist), tuple(target), fov)

def lift_shot(sh, px, H=480):
    if not px: return sh
    e = np.asarray(sh[0], float); tg = np.asarray(sh[1], float); fv = sh[2]
    d = e - tg; dist = np.linalg.norm(d); f = -d / dist
    r = np.cross(f, (0.0, 1.0, 0.0)); r /= np.linalg.norm(r); up = np.cross(r, f)
    ortho = dist * US * math.tan(math.radians(fv) / 2); ppu = round((H / 2) / ortho * 2) / 2
    w = px / ppu / US
    return (tuple(e - up * w), tuple(tg - up * w), fv)

def cam_lerp(a, b, k):
    return (tuple(lerp(a[0], b[0], k)), tuple(lerp(a[1], b[1], k)), float(lerp(a[2], b[2], k)))

def drift(sh, t, ax=3.0, ay=2.0):
    e, tg, fv = sh
    o = np.array([ax * math.sin(t * 0.8), ay * math.sin(t * 0.61 + 1.0), 0.0])
    return (tuple(np.asarray(e) + o), tuple(np.asarray(tg) + o), fv)

SHOT = {
    'open':  lift_shot(oshot((10.0, -10.0, 20.0), -45, 30, 255.0), -50),     # 첫 화면: 절개도 아이소
    'pin':   lift_shot(oshot((0.0, 0.0, 95.0), -45, 30, 165.0), -45),
    'ring':  lift_shot(oshot((20.0, 0.0, 40.0), -45, 30, 200.0), -45),
    'core':  lift_shot(oshot((0.0, 0.0, 0.0), -45, 30, 120.0), -45),
    'axle':  lift_shot(oshot((0.0, -60.0, 0.0), -45, 30, 560.0), -45),
    'front': lift_shot(oshot((0.0, 0.0, 10.0), -45, 30, 170.0), -58),       # 직진: 캐리어 중간 확대
    'wide':  lift_shot(oshot((0.0, 0.0, 0.0), 0, 30, 2300.0), -118),         # 코너: 위에서 바퀴 자국(액슬은 아래, 자국은 위로)
    'back':  lift_shot(oshot((0.0, 10.0, 0.0), -45, 30, 130.0), -60),       # 코너: 캐리어 더 확대
    'back2': lift_shot(oshot((0.0, 20.0, 0.0), -45, 30, 105.0), -62),       # 코너 4박째 펀치 줌
    'ice':   lift_shot(oshot((420.0, -120.0, 0.0), -45, 30, 760.0), -55),   # 반전: 디퍼렌셜 + 얼음 위 오른쪽 바퀴
    'mid':   lift_shot(oshot((0.0, -120.0, 0.0), -45, 30, 1400.0), -60),   # 정리: 액슬 전체 대각선
}
def camof(sh): return Cm(*sh)
def smooth_cam(sa, sb, k, W=270, H=480):
    """샷 sa → sb (eye, target, fov) 사이를 부드럽게(ease-in-out).
    끝점은 도트 각도(45° 계단)·0.5칸 배율로 맞춘 카메라 그대로, 그 사이는 각도·배율·위치를 연속으로 보간한
    정사영 카메라(스냅 없음)라 각도가 한 프레임에 툭 바뀌거나 배율이 계단처럼 튀지 않음."""
    k = ease(k)
    ca = Cam(sa[0], sa[1], fov=sa[2], W=W, H=H)
    if k <= 0: return ca
    cb = Cam(sb[0], sb[1], fov=sb[2], W=W, H=H)
    if k >= 1: return cb
    if not ca.ortho or not cb.ortho: return cam_blend(sa, sb, k)
    da = ca.eye - ca.target; db = cb.eye - cb.target
    ra = float(np.linalg.norm(da)); rb = float(np.linalg.norm(db))
    ya, ea = math.atan2(da[0], da[2]), math.asin(max(-1.0, min(1.0, da[1] / ra)))
    yb, eb = math.atan2(db[0], db[2]), math.asin(max(-1.0, min(1.0, db[1] / rb)))
    y = ya + ((yb - ya + math.pi) % (2 * math.pi) - math.pi) * k; el = ea + (eb - ea) * k
    d = np.array([math.sin(y) * math.cos(el), math.sin(el), math.cos(y) * math.cos(el)])
    o = ca.ortho * (cb.ortho / ca.ortho) ** k
    tg = ca.target * (1 - k) + cb.target * k; r = ra + (rb - ra) * k
    c = Cam(tg + d * r, tg, ortho=o, W=W, H=H)
    c.off = ca.off * (1 - k) + cb.off * k
    return c

def smooth_cm(sa, sb, k):
    """mm 샷 두 개 사이 연속 이동(Cm과 같은 축척 US)."""
    sc = lambda sh: (np.asarray(sh[0], float) * US, np.asarray(sh[1], float) * US, sh[2])
    return smooth_cam(sc(sa), sc(sb), k)
def P2(cam, p):
    s, _ = cam.proj(np.asarray(p, float) * US); return float(s[0]), float(s[1])

# =====================================================================
# 2D 도구
# =====================================================================
_FT = {}; _GM = {}
def _glyphs(s, size, bold=True):
    key = (s, size, bold)
    if key in _GM: return _GM[key]
    f = _FT.get(size)
    if f is None:
        fn = 'Galmuri11-Bold.ttf' if size % 11 == 0 else 'Galmuri9.ttf'
        f = _FT[size] = ImageFont.truetype(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts', fn), size)
    im = Image.new('L', (len(s) * size + 8, size + 8), 0); d = ImageDraw.Draw(im); d.fontmode = '1'; d.text((1, 0), s, font=f, fill=255)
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

def ring2(img, x, y, r, col):
    for (o, c_) in ((1, INK), (0, col)):
        n = max(12, int(r * 6))
        for a in np.linspace(0, 2 * math.pi, n, endpoint=False):
            xx = int(round(x + r * math.cos(a))) + o; yy = int(round(y + r * math.sin(a))) + o
            if 0 <= xx < img.shape[1] and 0 <= yy < img.shape[0]: img[yy, xx] = c_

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
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * 0.2 + np.array([14, 16, 32]) * 0.8
    if edge is not None: img[y0:y0 + 2, x0:x1] = edge

def bar(img, x0, y0, w, h, frac, col, mark=None):
    img[y0 - 1:y0 + h + 1, x0 - 1:x0 + w + 1] = INK
    img[y0:y0 + h, x0:x0 + w] = hx('262b44')
    fw = int(round(w * max(0.0, min(1.0, frac))))
    if fw > 0:
        img[y0:y0 + h, x0:x0 + fw] = col
        img[y0:y0 + 1, x0:x0 + fw] = np.minimum(255, np.asarray(col) * 1.3 + 30)
    if mark is not None:
        mx = x0 + int(round(w * mark)); img[y0 - 3:y0 + h + 3, mx:mx + 1] = WHT

def speed_panel(img, vL, vC, vR, y0=162, hi=None, labels=('안쪽', '링기어', '바깥')):
    """속도 막대 3줄(링기어 = 100%). 막대 끝 200%."""
    x0 = 12
    panel(img, x0 - 4, y0 - 4, 258, y0 + 50, edge=hx('feae34'))
    rows = ((labels[0], vL, hx('0099db')), (labels[1], vC, hx('f77622')), (labels[2], vR, hx('e43b44')))
    for j, (nm, v, col) in enumerate(rows):
        yy = y0 + j * 16
        ptext(img, nm, x0, yy, col if hi != j else hx('fee761'), box=False)
        bar(img, x0 + 50, yy + 2, 140, 7, v / 2.0, col, mark=0.5)
        ptext(img, f'{int(round(v * 100)):d}%', x0 + 200, yy, hx('ffffff') if hi != j else hx('fee761'), box=False)

def accent(cx): return math.exp(-cx.beat_since / 0.09)
def bidx(cx): return int(round((cx.u - cx.beat_since) / cx.beat))
def db_of(cx): return (cx.cyc + cx.ph) * CYCLE_BEATS * cx.seg.get('slow', 1)
def tag_at(cx, y, x=8): cx.tag_xy = (x, int(max(165, min(385, y))))

# =====================================================================
# 장면 조립
# =====================================================================
def assembly(A, clip_c=CLIP_C, with_wheels=True, floor=None, ice=False, back=True):
    ms = []
    if back == 'rear': ms += cached('backr', backdrop_rear)
    elif back: ms += cached('back', backdrop)
    ms.append(floor if floor is not None else cached('floor0', floor_tiles_mm))
    if ice: ms.append(cached('ice', ice_patch))
    ms += cached('house', housing)
    ms.append(ring_gear(A['c']))
    ms += pinion(A['p'])
    ms += carrier(A['c'], clip_c)
    ms += side_gears(A['L'], A['R'])
    ms += spiders(A['c'], A['phi'])
    ms += axle_shafts(A['L'], A['R'])
    if with_wheels: ms += wheels(A['L'], A['R'])
    return ms

def spider_pts(A):
    """두 스파이더 바깥 끝(월드)."""
    out = []
    for s in (1, -1):
        y = s * (A_DIFF * math.cos(D_SPD) + 4)
        out.append((0.0, y * math.cos(A['c']), y * math.sin(A['c'])))
    return out

def mesh_pt_ring(): return (A_RING * math.cos(D_RING), 0.0, A_RING * math.sin(D_RING))   # 링·피니언 접점

def render_at(cx, cam, extra=0.0, **kw):
    A = angles(cx, extra)
    fr = rend(assembly(A, **kw), cam)
    return fr, A

# ---------- 1) 실제 속도 ----------
def draw_real(cx):
    k = min(1.0, cx.u / cx.seg_len)
    sh = drift(SHOT['open'], cx.t, 2.0, 1.5)
    cam = Cm(sh[0], sh[1], sh[2] * (1 - 0.05 * k))
    acc = None
    for j in range(3):
        fr, A = render_at(cx, cam, extra=cx.dt_cyc * j / 3)
        acc = fr.col.copy() if acc is None else acc + fr.col
    img = acc / 3
    a = accent(cx)
    if a > 0.15:
        bi = bidx(cx)
        p = [mesh_pt_ring(), (HT * 0.32, 0, 0), (0, 0, 0), (-HT * 0.32, 0, 0)][bi % 4]
        x, y = P2(cam, p); star(img, x, y, 2 + 6 * a)
    x, y = P2(cam, (0, 0, A_RING + 150)); ptext(img, '드라이브축', x, y + 8, hx('feae34'), center=True)
    x, y = P2(cam, (HT * 0.45, 0, 0)); ptext(img, '바깥 바퀴 →', min(x, 214), max(y - 18, 212), hx('f6757a'), center=True)
    x, y = P2(cam, (-HT * 0.45, 0, 0)); ptext(img, '← 안쪽', x, y - 18, hx('86c8f0'), center=True)
    cx.tag_xy = None
    return img

# ---------- 2) 부품: 힘의 길을 따라 확대 체인 ----------
PART_SHOTS = ['pin', 'ring', 'core', 'axle']
def draw_parts(cx):
    db = db_of(cx); st = min(3, int(db // 2)); kk = db - 2 * st
    prev = 'open' if st == 0 else PART_SHOTS[st - 1]
    k = min(1.0, max(0.0, (cx.u / cx.beat - 2 * st) / 2.0))   # 단계 첫 박에서 출발해 2박(1.4초) 내내 부드럽게 다음 부품으로
    cam = smooth_cm(SHOT[prev], SHOT[PART_SHOTS[st]], k)
    fr, A = render_at(cx, cam)
    img = fr.col
    a = accent(cx)
    if st == 0:
        x, y = P2(cam, (0, 0, 200)); x2, y2 = P2(cam, (0, 0, 120))
        thick_arrow(img, x, y, x2, y2, hx('feae34'))
        arc_arrow(img, *P2(cam, (0, 0, 150)), 14, 10, -2.6, 0.3, hx('feae34'))
        callout(img, '피니언', x - 34, y - 40, *P2(cam, (0, 0, 88)), hx('feae34'))
        p = mesh_pt_ring()
    elif st == 1:
        callout(img, '링기어', 200, 190, *P2(cam, (30, 80, -30)), hx('f77622'))
        p = mesh_pt_ring()
        xr, yr = P2(cam, (40, 0, 0)); arc_arrow(img, xr, yr, 60, 60, -2.4, -1.0, hx('f77622'))
    elif st == 2:
        sp = spider_pts(A)
        callout(img, '스파이더', 60, 200, *P2(cam, sp[0]), hx('63c74d'))
        callout(img, '사이드', 215, 205, *P2(cam, (-24, 26, 0)), hx('86c8f0'))
        p = sp[bidx(cx) % 2]
    else:
        for s, txt, col in ((1, '오른쪽 바퀴로', hx('f6757a')), (-1, '왼쪽 바퀴로', hx('86c8f0'))):
            x, y = P2(cam, (s * 320, 0, 0)); x2, y2 = P2(cam, (s * 520, 0, 0))
            thick_arrow(img, x, y + 14, x2, y2 + 14, col)
            ptext(img, txt, x2, y2 + 24, col, center=True)
        p = (HT * 0.6 if bidx(cx) % 2 else -HT * 0.6, 0, 0)
    if a > 0.15:
        x, y = P2(cam, p); star(img, x, y, 2 + 6 * a)
    tag_at(cx, 372 if st < 3 else 165, 8 if st < 3 else 150)
    return img

def thick_arrow(img, x0, y0, x1, y1, col, head=5):
    for o in ((1, 1), (1, 0), (0, 1)):
        arrow2(img, x0 + o[0], y0 + o[1], x1 + o[0], y1 + o[1], INK, head, 1)
    arrow2(img, x0, y0, x1, y1, col, head, 1)
    if abs(y1 - y0) >= abs(x1 - x0): arrow2(img, x0 - 1, y0, x1 - 1, y1, col, head, 1)
    else: arrow2(img, x0, y0 - 1, x1, y1 - 1, col, head, 1)

# ---------- 3) 직진 ----------
def spider_marks(img, cam, A, col=None, spin=False):
    """스파이더 등에 하얀 점(제자리 회전이 보이게)."""
    for s, flip in ((1, np.eye(4)), (-1, Rx(math.pi))):
        y = A_DIFF * math.cos(D_SPD) + 6
        r = 9.0
        loc = np.array([r * math.cos(0.0), y, -r * math.sin(0.0), 1.0])
        Mx = chain(Rx(A['c']), flip, Ry(A['phi']))
        P = (Mx @ loc)[:3]
        x, yy = P2(cam, P)
        img[int(yy) - 2:int(yy) + 3, int(x) - 2:int(x) + 3] = INK
        img[int(yy) - 1:int(yy) + 2, int(x) - 1:int(x) + 2] = col if col is not None else WHT

def draw_straight(cx):
    bi = bidx(cx)
    sh = SHOT['front']
    nud = 1.5 * accent(cx)
    cam = Cm(np.asarray(sh[0]) + (0, nud, 0), np.asarray(sh[1]) + (0, nud, 0), sh[2])
    fr, A = render_at(cx, cam)
    img = fr.col
    spider_marks(img, cam, A)
    db = db_of(cx)
    x, y = P2(cam, (0, 0, 0)); arc_arrow(img, x, y, 64, 64, -2.3, -0.9, hx('f77622'))
    if db < 4:
        for p in spider_pts(A):
            px, py = P2(cam, p); ptext(img, '안 돎', px + 22, py - 6, hx('63c74d'), box=True)
    speed_panel(img, 1.0, 1.0, 1.0, hi=None, labels=('왼쪽', '링기어', '오른쪽'))
    a = accent(cx)
    if a > 0.15:
        p = spider_pts(A)[bi % 2]
        x, y = P2(cam, p); star(img, x, y, 2 + 6 * a)
        ring2(img, x, y, 6 + 10 * (1 - a), hx('a8f0a0'))
    tag_at(cx, 372)
    return img

# ---------- 4) 코너: 위에서 바퀴 자국 ----------
def gamma_of(cx):
    """코너 구간에서 돈 각(rad): 액슬 가운데 이동거리 / 반지름."""
    c = cx.cyc + cx.ph
    return c * math.pi * TIRE_D / R_TURN

def draw_turn_wide(cx):
    gam = gamma_of(cx)
    cam = smooth_cm(SHOT['front'], SHOT['wide'], cx.u / (2 * cx.beat))   # 2박 동안 위로 물러남(각도도 연속으로)
    A = angles(cx)
    fl = floor_mesh(gam)
    fr = rend(assembly(A, floor=fl, back=False), cam)
    img = fr.col
    C = np.array([-R_TURN, 0.0])
    # 바퀴 자국: 땅에 찍힌 점들(차 기준으로는 코너 중심 둘레로 돎)
    for s, col in ((1, hx('e43b44')), (-1, hx('0099db'))):
        R = R_TURN + s * HT
        step = 220.0
        n0 = int(math.floor(gam * R / step)) - 1
        for j in range(n0 - 30, n0 + 1):
            ang_ground = j * step / R            # 땅에 찍힌 각
            a = ang_ground - gam                  # 차 기준 각(0 = 바퀴 바로 밑, 음수 = 뒤)
            a2 = a - 0.55 * step / R
            if a > -0.002 or a < -0.95: continue
            Pa = (C[0] + R * math.cos(a), FLOOR_Y + 2, C[1] + R * math.sin(a))
            Pb = (C[0] + R * math.cos(a2), FLOOR_Y + 2, C[1] + R * math.sin(a2))
            xa, ya = P2(cam, Pa); xb, yb = P2(cam, Pb)
            fade = 1.0 if a > -0.45 else 0.55
            cc = col * fade + (1 - fade) * hx('262b44')
            for o in (-1, 0, 1):
                line2(img, xa - 2 + o, ya + 1, xb - 2 + o, yb + 1, INK)
                line2(img, xa + 2 + o, ya + 1, xb + 2 + o, yb + 1, INK)
            for o in (-1, 0, 1):
                line2(img, xa + o, ya, xb + o, yb, cc)
    # 차 윤곽(바닥에 점선): 뒤 액슬이 차의 어디인지
    cw = 940.0; zr, zf = -850.0, 3400.0
    fp = [(-cw, FLOOR_Y + 3, zr), (cw, FLOOR_Y + 3, zr), (cw, FLOOR_Y + 3, zf), (-cw, FLOOR_Y + 3, zf)]
    S = [P2(cam, q) for q in fp]
    for i in range(4):
        (xa, ya), (xb, yb) = S[i], S[(i + 1) % 4]
        line2(img, xa, ya + 1, xb, yb + 1, INK, dash=3); line2(img, xa, ya, xb, yb, hx('c0cbdc'), dash=3)
    x, y = P2(cam, (0, FLOOR_Y, zf - 300)); ptext(img, '차 앞 ↓', x, y, hx('c0cbdc'), center=True, box=False)
    # 거리 계기판
    s_out = gam * (R_TURN + HT) / 1000; s_in = gam * (R_TURN - HT) / 1000
    deg = math.degrees(gam)
    x0 = 12; y0 = 162
    panel(img, x0 - 4, y0 - 4, 258, y0 + 50, edge=hx('feae34'))
    ptext(img, f'돈 각도 {min(deg, 90.0):4.0f}°', x0, y0, hx('fee761') if deg >= 90 else hx('ffffff'), box=False)
    ptext(img, f'바깥 {min(s_out, (math.pi / 2) * (R_TURN + HT) / 1000):4.1f}m', x0, y0 + 16, hx('f6757a'), box=False)
    ptext(img, f'안쪽 {min(s_in, (math.pi / 2) * (R_TURN - HT) / 1000):4.1f}m', x0, y0 + 32, hx('86c8f0'), box=False)
    diff = min(s_out - s_in, (math.pi / 2) * TRACK / 1000)
    ptext(img, f'차이 {diff:3.1f}m', 160, y0 + 24, hx('fee761') if deg >= 90 else hx('c0cbdc'), box=True)
    # 바퀴 위 이름
    for s, txt, col in ((1, '바깥', hx('f6757a')), (-1, '안쪽', hx('86c8f0'))):
        x, y = P2(cam, (s * HT, TIRE_R + 40, 0)); ptext(img, txt, x, y - 10, col, center=True)
    x, y = P2(cam, (-HT - 380, FLOOR_Y, -300)); thick_arrow(img, x + 16, y - 20, x - 2, y - 46, hx('fee761'))
    a = accent(cx)
    if a > 0.15:
        s = 1 if bidx(cx) % 2 == 0 else -1
        x, y = P2(cam, (s * HT, FLOOR_Y, 0)); star(img, x, y, 2 + 6 * a, hx('f6757a') if s > 0 else hx('86c8f0'))
    if deg >= 90 and cx.beat_since < 0.3 and abs(deg - 90) < 25:
        x, y = P2(cam, (0, FLOOR_Y, 0)); star(img, 135, 230, 3 + 8 * accent(cx))
    tag_at(cx, 226)
    return img

# ---------- 5) 코너: 스파이더가 돈다 ----------
def draw_turn_gears(cx):
    bi = bidx(cx)
    nud = 1.5 * accent(cx)
    nd = lambda sh: (np.asarray(sh[0]) + (0, nud, 0), np.asarray(sh[1]) + (0, nud, 0), sh[2])
    cam = smooth_cm(nd(SHOT['back']), nd(SHOT['back2']), (cx.u - 4 * cx.beat) / (2 * cx.beat))   # 4박째부터 2박 동안 부드럽게 당겨 들어감
    fr, A = render_at(cx, cam)
    img = fr.col
    spider_marks(img, cam, A, hx('fee761'))
    e = A['e']
    for p in spider_pts(A):
        x, y = P2(cam, p)
        if e > 0.02: arc_arrow(img, x, y, 13, 6, 0.4, 2.8, hx('a8f0a0'))
    db = db_of(cx)
    xo, yo = P2(cam, (34, 0, -20)); xi, yi = P2(cam, (-34, 0, -20))
    ptext(img, '바깥 쪽', xo, yo + 58, hx('f6757a'), center=True)
    ptext(img, '안쪽', xi, yi + 58, hx('86c8f0'), center=True)
    speed_panel(img, 1 - e, 1.0, 1 + e, hi=(1 if db >= 4 and cx.beat_since < 0.25 else None))
    if db >= 4:
        ptext(img, '평균 = 100%', 135, 228, hx('fee761'), center=True)
    a = accent(cx)
    if a > 0.15:
        p = spider_pts(A)[bi % 2]
        x, y = P2(cam, p); star(img, x, y, 2 + 6 * a)
    tag_at(cx, 372)
    return img

# ---------- 6) 반전: 얼음 ----------
def draw_ice(cx):
    bi = bidx(cx); db = db_of(cx)
    cam = smooth_cm(drift(SHOT['back2'], cx.t, 4.0, 2.0), drift(SHOT['ice'], cx.t, 4.0, 2.0), cx.u / (2 * cx.beat))   # 2박 동안 얼음 바퀴 쪽으로
    fr, A = render_at(cx, cam, ice=True)
    img = fr.col
    e = A['e']
    # 얼음 위 바퀴: 눈가루 튐
    x, y = P2(cam, (HT, FLOOR_Y, 60))
    for j in range(10):
        ph = (cx.t * 3.0 + j * 0.13) % 1.0
        ax = x - 6 - 30 * ph * (0.6 + hash01(j, 3)); ay = y - 4 - 18 * math.sin(math.pi * ph) * (0.5 + hash01(j, 7))
        if 0 <= ax < 268 and 0 <= ay < 478: img[int(ay):int(ay) + 2, int(ax):int(ax) + 2] = hx('dff4ff') if j % 2 else hx('86c8f0')
    xr, yr = P2(cam, (HT, 0, 0)); arc_arrow(img, xr, yr, 24, 40, -2.2, 0.9, hx('86c8f0'))
    # 왼쪽 바퀴(화면 밖): 정지 표시
    xl, yl = P2(cam, (-HT * 0.55, 0, 0)); xl = max(26, xl); yl = min(300, max(228, yl))
    thick_arrow(img, xl + 6, yl + 24, xl - 14, yl + 24 - 10, hx('ff6a50'))
    ptext(img, '왼쪽 바퀴 정지', xl + 34, yl + 30, hx('ff6a50'), center=True, box=True)
    ptext(img, '빙판', *P2(cam, (HT + 20, FLOOR_Y, -650)), hx('86c8f0'), center=True)
    if db < 4:
        speed_panel(img, max(0.0, 1 - e), 1.0, 1 + e, labels=('왼쪽', '링기어', '얼음 쪽'), hi=2 if cx.beat_since < 0.2 else None)
    else:
        # 토크 막대: 양쪽 똑같이 작다(얼음이 버티는 만큼). 점선 = 마른 노면이면 받을 수 있는 힘
        x0, y0 = 12, 162
        panel(img, x0 - 4, y0 - 4, 258, y0 + 50, edge=hx('e43b44'))
        ptext(img, '토크', x0, y0, hx('ffffff'), box=False)
        for j, (nm, col) in enumerate((('왼쪽', hx('0099db')), ('얼음 쪽', hx('86c8f0')))):
            yy = y0 + 16 + j * 16
            ptext(img, nm, x0, yy, col, box=False)
            bar(img, x0 + 50, yy + 2, 140, 7, 0.1, hx('e43b44'))
            if j == 0:
                for xx in range(x0 + 50, x0 + 190, 4): img[yy + 2, xx:xx + 2] = hx('63c74d')
            ptext(img, '조금', x0 + 200, yy, hx('ffffff'), box=False)
        ptext(img, '- 마른 길이면', 150, y0, hx('63c74d'), box=False)
    a = accent(cx)
    if a > 0.15:
        p = [(HT, FLOOR_Y, 0), (0, 0, 0), (HT, FLOOR_Y, 0), (-HT, FLOOR_Y, 0)][bi % 4]
        x, y = P2(cam, p); star(img, x, y, 2 + 6 * a, hx('86c8f0') if p[0] > 0 else None)
    tag_at(cx, 372)
    return img

# ---------- 7) 정리 ----------
def draw_sum(cx):
    gam = gamma_of(cx)
    sh = drift(SHOT['mid'], cx.t, 6.0, 3.0)
    cam = camof(sh)
    A = angles(cx)
    fr = rend(assembly(A, floor=floor_mesh(gam)), cam)
    img = fr.col
    for s, txt, col in ((1, '116%', hx('f6757a')), (-1, '84%', hx('86c8f0'))):
        x, y = P2(cam, (s * HT, TIRE_R + 30, 0)); ptext(img, txt, x, y - 8, col, center=True)
    x, y = P2(cam, (0, 140, 0)); ptext(img, '100%', x, y - 10, hx('feae34'), center=True)
    a = accent(cx); bi = bidx(cx)
    if a > 0.15:
        p = [(0, 0, 0), (HT, 0, 0), (0, 0, 0), (-HT, 0, 0)][bi % 4]
        x, y = P2(cam, p); star(img, x, y, 2 + 6 * a)
    cx.tag_xy = None
    return img

# ---------- 8) 끝(구독 판 뒤, 차분하게 첫 화면 구도로) ----------
def draw_end(cx):
    cam = camof(SHOT['open'])
    fr, A = render_at(cx, cam)
    img = fr.col
    a = accent(cx)
    if a > 0.15 and bidx(cx) == 3:
        x, y = P2(cam, mesh_pt_ring()); star(img, x, y, 2 + 6 * a)
    cx.tag_xy = None
    return img

DRAW = {'real': draw_real, 'parts': draw_parts, 'straight': draw_straight, 'turn_wide': draw_turn_wide,
        'turn_gears': draw_turn_gears, 'ice': draw_ice, 'sum': draw_sum, 'end': draw_end}

def draw3(cx):
    return DRAW[cx.seg['id']](cx)
