"""선풍기 편(2세대, 3D 도트). 실제 스탠드 선풍기 비율(단위: 1 = 25cm, 치수는 cm로 적고 S로 줄임).
날개 지름 40cm(3장, 뿌리 34° → 끝 21° 비틀림, 끝이 뒤로 휜 모양), 안전망 지름 47cm(앞 볼록·뒤 볼록, 철사),
모터: 콘덴서 운전 유도 모터(PSC, 4극) — 적층 고정자 24슬롯 + 주권선/보조권선, 농형 회전자(알루미늄 막대 18개, 비스듬히 + 끝 고리),
뒤쪽 웜 → 웜휠(16이) → 크랭크 → 연결봉(기둥에 고정) 으로 고개가 좌우로.
시간 구조·자막은 1세대 ep_fan과 같음(12마디). 노래 beats/s-fan 92bpm(원래 100bpm을 느리게)."""
import numpy as np, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import *
from PIL import Image, ImageDraw, ImageFont

ENGINE3 = True

# ---------- 쇼츠 화면 배치: 샷을 화면에서 px칸 위로(음수면 아래로) 평행 이동 ----------
def lift_shot(sh, px, H=480):
    """(eye, target, fov) 샷을 카메라 위쪽 방향으로 옮겨 그림이 화면에서 px칸 올라가게(정사영 도트 배율 기준)."""
    if not px: return sh
    e = np.asarray(sh[0], float); tg = np.asarray(sh[1], float); fv = sh[2]
    d = e - tg; dist = np.linalg.norm(d); f = -d / dist
    r = np.cross(f, (0.0, 1.0, 0.0)); r /= np.linalg.norm(r); up = np.cross(r, f)
    ortho = dist * math.tan(math.radians(fv) / 2); ppu = round((H / 2) / ortho * 2) / 2
    w = px / ppu
    return (tuple(e - up * w), tuple(tg - up * w), fv)
RPM = 1200
REAL_PERIOD = 60 / RPM / 3          # 날개 3장: 한 장이 다음 장 자리로 가는 시간(1/60초)
CYCLE_BEATS = 1                      # 한 박마다 날개 한 장이 맨 위를 지남
BPM = 92                             # beats/s-fan
BEAT = 60 / BPM
AC_HZ = 60
MOTOR_SLOW = round(4 * BEAT * AC_HZ)  # 모터 그림: 교류 1주기(1/60초) = 4박 → 1/157

TC = {'air': (30, 120, 200), 'blade': (40, 140, 170), 'react': (190, 60, 50), 'motor': (190, 110, 30),
      'field': (150, 60, 170), 'gear': (70, 130, 60)}
SEGMENTS = [
    dict(id='real', bars=1, label='실제 속도', sub='약 1,200rpm · 강풍',
         caps=[(0, '선풍기 날개는', '1초에 20바퀴', 'About 20 turns a second')]),
    dict(id='blades', bars=3, sub='1,200rpm을 느리게',
         caps=[(0, '날개 3장이 돌며', '공기를 앞으로 민다', '3 blades push air forward'),
               (4, '한 장 지날 때마다', '바람이 훅!', 'Each blade: one puff'),
               (8, '날개가 비틀려 있어', '바깥까지 고르게', 'Twisted for even push')],
         tags=[(0, 4, '날개 3장|3 BLADES', TC['blade']), (4, 8, '바람 훅!|PUFF', TC['air']),
               (8, 12, '비틀림|TWIST', TC['blade'])]),
    dict(id='side', bars=2, sub='날개를 옆에서 자른 단면',
         caps=[(0, '날개는 비스듬히', '기울어져 있다', 'The blade is tilted'),
               (2, '공기를 앞으로 밀면', '날개는 뒤로 밀린다', 'Action and reaction'),
               (5, '뒤에서 들어온 공기가', '앞으로 빨라져 나감', 'Air speeds up forward')],
         tags=[(0, 2, '날개 단면|SECTION', TC['blade']), (2, 8, '작용과 반작용|ACTION-REACTION', TC['react'])]),
    dict(id='motor', bars=3, label=f'1/{MOTOR_SLOW:,} 속도', sub='모터 단면 · 60Hz 교류',
         caps=[(0, '날개를 돌리는 건', '안쪽 모터', 'An AC motor inside'),
               (2, '코일 전기가 바뀌며', '자기장이 빙글', 'The field rotates'),
               (4, '회전자가 자기장을', '따라 돈다', 'The rotor follows'),
               (6, '콘덴서가 한쪽 전류를', '앞당겨 준다', 'Capacitor leads current'),
               (8, '회전자는 자기장보다', '조금 느리게 돈다', 'Rotor lags the field')],
         tags=[(0, 2, '유도 모터|INDUCTION MOTOR', TC['motor']), (2, 4, '회전 자기장|ROTATING FIELD', TC['field']),
               (4, 6, '농형 회전자|SQUIRREL CAGE', TC['motor']), (6, 8, '콘덴서|CAPACITOR', TC['field']),
               (8, 12, '미끄럼|SLIP', TC['motor'])]),
    dict(id='swing', bars=3, label='고개 돌리기', sub='뒤에서 본 기어 상자',
         caps=[(0, '모터 축 끝 웜기어가', '아주 느리게 줄여서', 'Worm gear slows it down'),
               (4, '크랭크와 연결봉이', '고개를 좌우로', 'Crank swings the head'),
               (8, '웜휠 한 바퀴에', '고개 한 번 왕복', 'One turn, one sweep')],
         tags=[(0, 4, '웜기어|WORM GEAR', TC['gear']), (4, 8, '크랭크|CRANK + LINK', TC['gear']),
               (8, 12, '한 바퀴 = 왕복|1 TURN = 1 SWEEP', TC['gear'])]),
]
SFX = {
    'real': [(0.0, 'buzz', 0.7)],
    'blades': [(0.0, 'whoosh', 0.9)],
    'side': [(0.0, 'whoosh', 1.0)],
    'motor': [(0.0, 'buzz', 0.9)],
    'swing': [(0.0, 'tick', 1.0), (0.5, 'tick', 0.7)],
}

# =====================================================================
# 재료
# =====================================================================
M = dict(MATS)
M.update({
    'fanw':  ramp('2a2e3c', '545a6c', '868da0', 'b6bdcc', 'dde2ea', 'ffffff'),
    'fang':  ramp('15171f', '23262f', '343844', '4a4f5d', '666c7c', '9aa0b0'),
    'fanbl': ramp('0c2c56', '18508c', '3078bc', '5aa2dc', '8ecaf2', 'e2f6ff'),
    'chrome': ramp('181c26', '363e4e', '626c80', '949eb2', 'ccd4e0', 'ffffff'),
    'lam':   ramp('14181f', '20252f', '30363f', '444b58', '5e6676', '8c95a6'),
    'cophot': ramp('5a2a08', '9a4a10', 'd2701e', 'f6a040', 'ffd27a', 'fff6d8'),
    'auxw':  ramp('2a2006', '54400c', '86681a', 'b89430', 'e2c25a', 'fff0b0'),
    'auxhot': ramp('4a3a08', '86701a', 'c4a432', 'ecd25a', 'fff09a', 'fffbe6'),
    'copdk': ramp('2a1206', '48200c', '683212', '86461c', 'a85e2a', 'd08648'),
    'auxdk': ramp('262006', '403410', '5e4c18', '7c6624', '9c8434', 'c4aa58'),
    'nred':  ramp('3a0a10', '6e1420', 'a8202c', 'dc3a36', 'ff6a50', 'ffc0a8'),
    'sblue': ramp('0a1840', '12307a', '1c4eb4', '2e76e0', '58a4ff', 'c0e2ff'),
    'capbk': ramp('08080c', '121219', '1c1d26', '282a35', '3a3d4c', '6a6e80'),
    'cord':  ramp('060608', '0c0c10', '15151b', '1f1f27', '2c2c36', '4a4a58'),
    'win':   ramp('0b0f22', '121a36', '1a2650', '24346a', 'd77643', 'feae34'),
})
M['_shiny'] = set(MATS['_shiny']) | {'fanbl', 'chrome', 'cophot', 'auxhot'}

S = 0.04                    # cm → 무대 단위
HC_Y = 108.0                # 머리(날개 중심) 높이 cm
Z_PIV = -13.0               # 고개 회전축(기둥 축)의 머리 기준 z
R_BL, R_HUB = 20.0, 4.2     # 날개 끝·허브 반지름
R_G = 23.0                  # 안전망 테 반지름
Z_RIM = -1.0                # 안전망 테 평면
LIGHTV = LIGHT

def head_M(yaw=0.0):
    return chain(Sc(S), T(0, HC_Y, 0), Ry(yaw), T(0, 0, -Z_PIV))

def xf_pts(Mx, P):
    P = np.asarray(P, float)
    return (np.c_[P.reshape(-1, 3), np.ones(P.reshape(-1, 3).shape[0])] @ Mx.T)[:, :3].reshape(P.shape)

def zax(m):
    """y축으로 만든 회전체를 z축(앞)으로 돌림: y → z."""
    return m.xf(Rx(math.pi / 2))

# =====================================================================
# 날개(두께 있는 꼬인 면)
# =====================================================================
NR, NC = 13, 8
def chord(q):
    if q <= 0.62: return 5.5 + 8.5 * math.sin(math.pi / 2 * q / 0.62)
    return 14.0 * math.sqrt(max(0.0, 1 - ((q - 0.62) / 0.38) ** 2))
def beta(q): return math.radians(34 - 13 * q)
def theta_c(q): return math.radians(-6) + math.radians(24) * q ** 2      # 끝이 뒤로(회전 반대쪽) 휨
Q_REF = 0.6
TH_REF = theta_c(Q_REF)

def blade_point(q, s01, side=0.0):
    r = R_HUB - 0.3 + (R_BL - R_HUB + 0.3) * q
    cq = max(chord(q), 0.25)
    b = beta(q)
    s = (s01 - 0.42) * cq                          # s<0 앞 가장자리(회전 쪽, 뒤로 들어감)
    camb = 0.05 * cq * (1 - (2 * s01 - 1) ** 2)
    th = theta_c(q) + (s * math.cos(b) + camb * math.sin(b)) / r
    z = s * math.sin(b) - camb * math.cos(b) + side
    return (r * math.cos(th), r * math.sin(th), z)

def blade_mesh_local(k):
    qs = np.linspace(0, 1, NR) ** 0.9; ss = np.linspace(0, 1, NC)
    V = []
    for side in (0.16, -0.16):
        for q in qs:
            for s in ss: V.append(blade_point(q, s, side))
    V = np.array(V); n = NR * NC
    idx = lambda i, j, sd: sd * n + i * NC + j
    F = []
    for i in range(NR - 1):
        for j in range(NC - 1):
            a, b, c_, d = idx(i, j, 0), idx(i, j + 1, 0), idx(i + 1, j + 1, 0), idx(i + 1, j, 0)
            F += [(a, b, c_), (a, c_, d)]
            a, b, c_, d = idx(i, j, 1), idx(i, j + 1, 1), idx(i + 1, j + 1, 1), idx(i + 1, j, 1)
            F += [(a, c_, b), (a, d, c_)]
    # 둘레 띠
    ring = [(0, j) for j in range(NC)] + [(i, NC - 1) for i in range(1, NR)] + [(NR - 1, j) for j in range(NC - 2, -1, -1)] + [(i, 0) for i in range(NR - 2, 0, -1)]
    for k2 in range(len(ring)):
        p, q2 = ring[k2], ring[(k2 + 1) % len(ring)]
        a, b = idx(p[0], p[1], 0), idx(q2[0], q2[1], 0); c_, d = idx(q2[0], q2[1], 1), idx(p[0], p[1], 1)
        F += [(a, d, c_), (a, c_, b)]
    F = [(a, c_, b) for (a, b, c_) in F]
    return Mesh(V, F, 'fanbl', oid=110 + k)

_BL = None
def blades(rot, Mh, clip_r=None):
    global _BL
    if _BL is None: _BL = [blade_mesh_local(k) for k in range(3)]
    out = []
    for k in range(3):
        a = math.pi / 2 - TH_REF + 2 * math.pi * k / 3 + rot
        m = _BL[k].xf(chain(Mh, Rz(a)))
        if clip_r is not None:
            # 자기 반지름 방향에 수직인 면으로 자름(원통 절단과 같음)
            q = (clip_r - R_HUB + 0.3) / (R_BL - R_HUB + 0.3)
            ang = a + theta_c(q)
            nl = np.array([math.cos(ang), math.sin(ang), 0.0])
            nw = (Mh[:3, :3] @ nl); nw /= np.linalg.norm(nw)
            pw = xf_pts(Mh, nl * clip_r)
            m.clip = (tuple(nw), float(nw @ pw)); m.cap = 'cut2'
        out.append(m)
    return out

def blade_ang(k, rot):
    return math.pi / 2 - TH_REF + 2 * math.pi * k / 3 + rot

# =====================================================================
# 머리 고정 부품(머리 좌표 cm)
# =====================================================================
def vent_pat(Pw):
    L = (Pw / S - _CUR['off']) @ _CUR['Rinv'].T
    x, y, z = L[:, 0], L[:, 1], L[:, 2]
    a = np.arctan2(y, x)
    side = (z < -20.5) & (z > -26.5) & (((z + 20.5) % 1.5) < 0.55) & (np.abs(np.sin(a)) < 0.82)
    rear = (z < -27.6) & ((np.abs(((a * 12 / np.pi) % 2) - 1) < 0.32)) & (np.hypot(x, y) > 2.2)
    seam = np.abs(z + 19.0) < 0.25
    return np.where(side | rear, -3, np.where(seam, -1, 0))

_CUR = {'Rinv': np.eye(3), 'off': np.zeros(3)}
def set_cur(yaw):
    Mh = chain(T(0, HC_Y, 0), Ry(yaw), T(0, 0, -Z_PIV))
    _CUR['Rinv'] = Mh[:3, :3].T.copy(); _CUR['off'] = Mh[:3, 3].copy()

HOUS_PROF = [(0.0, -36.6), (3.2, -36.4), (5.6, -35.6), (7.0, -34.0), (7.6, -31.5), (8.2, -27.0), (8.6, -22.0),
             (8.6, -15.0), (8.1, -11.0), (7.0, -9.4), (6.4, -8.8)]
def housing(clip=None):
    return [zax(lathe(HOUS_PROF, 32, 'fanw', oid=200, pattern=vent_pat, clip=clip, cap='cut'))]

def housing_shell(clips):
    """잘라 보이는 모터 몸통 껍데기(두께 0.5cm)."""
    outer = [(r, z) for (r, z) in HOUS_PROF if z > -27.5]
    inner = [(max(r - 0.5, 0.3), z) for (r, z) in outer]
    prof = [(r, z) for (r, z) in outer] + [(r, z) for (r, z) in inner[::-1]]
    # lathe(profile (r,y)) — 닫힌 윤곽: 바깥 앞→뒤, 안 뒤→앞
    P = [(r, z) for (r, z) in prof] + [prof[0]]
    m = lathe(P, 36, 'fanw', close=False, oid=201, clip=clips, cap='cut', pattern=vent_pat)
    return [zax(m)]

def rear_cap_open(clips):
    """기어 상자 칸(뒤 뚜껑) — 위를 잘라낸 껍데기."""
    outer = [(r, z) for (r, z) in HOUS_PROF if z <= -26.0]
    inner = [(max(r - 0.5, 0.2), z + 0.5) for (r, z) in outer]
    P = outer + inner[::-1] + [outer[0]]
    m = lathe(P, 36, 'fanw', close=False, oid=202, clip=clips, cap='cut', pattern=vent_pat)
    return [zax(m)]

def guard_parts():
    ms = []
    # 테(플라스틱 고리)와 클립 4개
    ms.append(zax(tube(R_G + 0.9, R_G - 0.2, 1.8, 48, 'fanw', oid=210)).xf(T(0, 0, Z_RIM)))
    for a in (math.pi / 2, -math.pi / 2, 0, math.pi):
        ms.append(box(2.6, 2.6, 3.0, 'fanw', oid=211).xf(chain(Rz(a), T(R_G + 0.9, 0, Z_RIM))))
    # 배지(앞 가운데)
    zf0 = gz_front(0.0)
    ms.append(zax(cyl(5.4, 1.0, 28, 'fanw', oid=212)).xf(T(0, 0, zf0 + 0.2)))
    ms.append(zax(tube(4.3, 3.4, 0.4, 28, 'blue', oid=213)).xf(T(0, 0, zf0 + 0.85)))
    ms.append(zax(cyl(1.3, 0.4, 12, 'blue', oid=214)).xf(T(0, 0, zf0 + 0.85)))
    # 뒤 안전망 가운데 고정 너트(큰 플라스틱 링)
    ms.append(zax(cyl(6.6, 1.4, 28, 'fanw', oid=215)).xf(T(0, 0, -8.4)))
    ms.append(zax(tube(6.9, 5.6, 0.8, 28, 'fang', oid=216)).xf(T(0, 0, -7.6)))
    return ms

def hub_parts():
    ms = []
    ms.append(zax(lathe([(0.0, -3.2), (3.6, -3.2), (4.4, -2.0), (4.4, 1.2), (3.8, 2.0), (0.0, 2.0)], 18, 'fanbl', oid=120)))
    sp = [(0.0, 1.8), (3.4, 1.8), (3.4, 3.4), (3.0, 4.8), (2.2, 5.8), (1.0, 6.4), (0.0, 6.5)]
    ms.append(zax(lathe(sp, 12, 'fanw', oid=121)))
    return ms

def shaft_front():
    return [zax(cyl(0.45, 6.0, 8, 'steel', oid=122)).xf(T(0, 0, -5.5))]

def neck_parts():
    """모터 아래 받침(요크)·각도 조절 손잡이 — 머리와 함께 돈다."""
    ms = []
    ms.append(box(5.0, 3.0, 9.0, 'fanw', oid=230).xf(T(0, -9.2, -15.0)))
    ms.append(box(3.6, 4.5, 4.0, 'fanw', oid=231).xf(T(0, -12.0, -13.0)))
    ms.append(cyl(1.7, 1.2, 14, 'fang', oid=232).xf(chain(T(-3.0, -10.0, -14.5), Rz(math.pi / 2))))
    ms.append(cyl(2.6, 1.0, 16, 'fanw', oid=233).xf(chain(T(-3.6, -10.0, -14.5), Rz(math.pi / 2))))
    ms.append(cyl(2.8, 3.0, 20, 'fanw', oid=234).xf(T(0, -15.0, -13.0)))
    return ms

def knob_part():
    return [cyl(1.4, 2.2, 14, 'fang', oid=240).xf(T(0, 8.9, -29.0)), cyl(1.8, 0.6, 14, 'fanw', oid=241).xf(T(0, 8.0, -29.0))]

# ---------- 안전망 철사 ----------
def gz_front(r): return Z_RIM + 1.6 + 7.4 * max(0.0, 1 - (r / R_G) ** 2) ** 0.75
def gz_back(r): return Z_RIM - 1.4 - 5.6 * max(0.0, 1 - (r / R_G) ** 2) ** 0.75

def guard_lines():
    """[(P0s, P1s, kind)] 머리 좌표. kind 0=앞, 1=뒤."""
    segs0, segs1, kind = [], [], []
    def add(P, kd):
        P = np.asarray(P); segs0.append(P[:-1]); segs1.append(P[1:]); kind.append(np.full(len(P) - 1, kd))
    # 앞: 고리 3개 + 바큇살(바깥 32, 안쪽 16) 살짝 비틀림 — 휴대폰에서 촘촘한 철사가 노이즈로 보이지 않게 실제보다 성기게
    for rr in (6.2, 13.0, 19.6):
        a = np.linspace(0, 2 * math.pi, 97)
        add(np.stack([rr * np.cos(a), rr * np.sin(a), np.full_like(a, gz_front(rr))], 1), 0)
    for (n, r0, r1) in ((16, 6.2, 13.0), (32, 13.0, R_G)):
        for i in range(n):
            rs = np.linspace(r0, r1, 10)
            a = 2 * math.pi * (i + (0.5 if n == 32 else 0)) / n + 0.22 * rs / R_G
            add(np.stack([rs * np.cos(a), rs * np.sin(a), [gz_front(r) for r in rs]], 1), 0)
    # 뒤: 고리 2개 + 바큇살 24
    for rr in (11.0, 18.0):
        a = np.linspace(0, 2 * math.pi, 85)
        add(np.stack([rr * np.cos(a), rr * np.sin(a), np.full_like(a, gz_back(rr))], 1), 1)
    for i in range(24):
        rs = np.linspace(6.6, R_G, 9); a = 2 * math.pi * (i + 0.5) / 24
        add(np.stack([rs * np.cos(a), rs * np.sin(a), [gz_back(r) for r in rs]], 1), 1)
    return np.concatenate(segs0), np.concatenate(segs1), np.concatenate(kind)

_GL = None
WIRE_F = [hx('5a6988'), hx('8b9bb4'), hx('8b9bb4'), hx('8b9bb4')]      # 흰 반짝이 없이 중간 톤 두 단계
WIRE_B = [hx('262b44'), hx('3a4466'), hx('3a4466'), hx('3a4466')]

def draw_wires(fr, P0, P1, cols, tol=0.012, step=0.45):
    """깊이 비교하는 3D 선분 여러 개를 한 번에. cols: (N,3)."""
    if len(P0) == 0: return
    S0, Z0 = fr.cam.proj(P0); S1, Z1 = fr.cam.proj(P1)
    L = np.maximum(np.abs(S1 - S0).max(1), 0)
    n = np.clip((L / step).astype(int) + 2, 2, 400)
    rep = np.repeat(np.arange(len(P0)), n)
    tt = np.concatenate([np.linspace(0, 1, k) for k in n]) if len(n) < 50 else (np.arange(rep.size) - np.repeat(np.cumsum(n) - n, n)) / np.repeat(n - 1, n)
    P = P0[rep] * (1 - tt[:, None]) + P1[rep] * tt[:, None]
    Sx, Zz = fr.cam.proj(P)
    H, W = fr.col.shape[:2]
    x = np.round(Sx[:, 0]).astype(int); y = np.round(Sx[:, 1]).astype(int)
    ok = (x >= 0) & (x < W) & (y >= 0) & (y < H) & (Zz > 0.05)
    ok[ok] &= Zz[ok] <= fr.z[y[ok], x[ok]] + tol
    C = np.asarray(cols)[rep]
    fr.col[y[ok], x[ok]] = C[ok]

def guard_wires(fr, Mh, which=(0, 1), alpha_disc=None):
    global _GL
    if _GL is None: _GL = guard_lines()
    P0, P1, kd = _GL
    sel = np.isin(kd, which)
    P0, P1, kd = P0[sel], P1[sel], kd[sel]
    mid = (P0 + P1) / 2
    # 밝기: 볼록 면의 바깥 방향과 빛
    nrm = mid.copy(); nrm[:, 2] = np.where(kd == 0, 14.0, -14.0); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    nw = nrm @ Mh[:3, :3].T; nw /= np.linalg.norm(nw, axis=1, keepdims=True)
    lam = nw @ LIGHTV
    t = np.clip(np.digitize(lam, [-0.25, 0.2, 0.6]), 0, 3)
    cols = np.where((kd == 0)[:, None], np.array(WIRE_F)[t], np.array(WIRE_B)[t])
    draw_wires(fr, xf_pts(Mh, P0), xf_pts(Mh, P1), cols)

# =====================================================================
# 기둥·받침(바닥 좌표 cm, 움직이지 않음)
# =====================================================================
def stand_parts():
    ms = []
    base = [(0.0, 0.0), (16.6, 0.0), (17.2, 0.8), (17.0, 2.4), (15.6, 4.4), (11.0, 6.0), (5.2, 7.0), (3.4, 7.6), (0.0, 7.6)]
    ms.append(lathe(base, 40, 'fanw', oid=300))
    ms.append(lathe([(0.0, -0.4), (16.0, -0.4), (16.0, 0.2), (0.0, 0.2)], 32, 'fang', oid=301))
    ms.append(cyl(3.0, 4.0, 18, 'fanw', y0=7.0, oid=302))
    ms.append(cyl(1.75, 44.0, 14, 'fanw', y0=10.0, oid=303))                 # 아래 기둥(흰 도장)
    ms.append(cyl(2.4, 5.0, 18, 'fang', y0=52.0, oid=304))                   # 높이 조절 고리
    ms.append(cyl(1.1, 1.8, 10, 'fang', oid=305).xf(chain(T(0, 54.5, 2.6), Rx(math.pi / 2))))
    ms.append(cyl(1.6, 0.8, 12, 'fang', oid=306).xf(chain(T(0, 54.5, 3.6), Rx(math.pi / 2))))
    ms.append(cyl(1.1, 38.0, 12, 'chrome', y0=56.0, oid=307))                # 위 기둥(크롬)
    ms.append(cyl(3.0, 2.0, 18, 'fang', y0=HC_Y - 19.0, oid=308))           # 회전 받침(고정)
    # 피아노 건반 4개: 정지(빨강)·미풍·약풍·강풍(눌림)
    tilt = math.radians(17)
    for i, (x, mat, dy) in enumerate(((-4.8, 'red', 0.0), (-1.6, 'fanw', 0.0), (1.6, 'fanw', 0.0), (4.8, 'teal', -0.5))):
        ms.append(box(2.7, 1.2, 3.6, mat, oid=320 + i).xf(chain(T(x, 6.4 + dy, 10.0), Rx(tilt))))
    ms.append(box(13.6, 0.6, 4.6, 'fang', oid=319).xf(chain(T(0, 5.6, 10.0), Rx(tilt))))
    return [m.xf(Sc(S)) for m in ms]

def cord_line():
    a = np.linspace(0, 1, 30)
    x = 2 + 20 * a + 6 * np.sin(a * 3)
    z = -16.5 - 50 * a - 8 * np.sin(a * 2.2)
    y = np.where(a < 0.05, 3.0 - 36 * a, 1.4)
    return np.stack([x, y, z], 1) * S

# =====================================================================
# 무대(뒤·앞 벽)
# =====================================================================
def city_calm(Pw):
    """창밖 도시: 불 켜진 창을 드물게(뒤 배경이 기계를 가리지 않게)."""
    x = Pw[:, 0]; y = Pw[:, 1]
    bh = 1.4 + 1.2 * np.abs(np.sin(np.floor(x * 3.1) * 1.7)) + 0.5 * np.abs(np.sin(np.floor(x * 7.3) * 2.3))
    bld = y < bh
    cx_, cy_ = np.floor(x * 10), np.floor(y * 7)
    lit = bld & ((cx_ + cy_) % 2 == 0) & (np.sin(cx_ * 12.9898 + cy_ * 78.233) * 43758.5 % 1.0 > 0.86)
    sky = np.clip(((3.6 - y) * 1.2).astype(int) - 3, -4, -2)
    return np.where(lit, 0, np.where(bld, -4, sky))

def room():
    ms = lab(width=20, depth=21, wall_z=-6.5, windows=False)
    for i, x in enumerate(np.arange(-10 + 1.2, 10 - 0.8, 2.0)):
        ms.append(box(1.5, 2.2, 0.05, 'win', emit=True, pattern=city_calm, oid=910 + i, outline=False).xf(T(x, 2.6, -6.5 + 0.02)))
        for dx in (-0.78, 0.78):
            ms.append(box(0.08, 2.4, 0.2, 'trim', oid=930 + i).xf(T(x + dx, 2.6, -6.5 + 0.08)))
        ms.append(box(1.66, 0.1, 0.25, 'trim', oid=950 + i).xf(T(x, 1.45, -6.5 + 0.1)))
    zw = 14.0
    ms.append(box(20, 6, 0.3, 'wall', pattern=wall_panels, outline=False, oid=903).xf(T(0, 3, zw + 0.15)))
    for i, x in enumerate(np.arange(-10 + 1.2, 10 - 0.8, 2.0)):
        ms.append(box(1.5, 2.2, 0.05, 'win', emit=True, pattern=city_calm, oid=990 + i, outline=False).xf(T(x, 2.6, zw - 0.02)))
        for dx in (-0.78, 0.78):
            ms.append(box(0.08, 2.4, 0.2, 'trim', oid=1010 + i).xf(T(x + dx, 2.6, zw - 0.08)))
        ms.append(box(1.66, 0.1, 0.25, 'trim', oid=1030 + i).xf(T(x, 1.45, zw - 0.1)))
    ms.append(shadow(0.05, 0.05, 0.85, 0.85))
    return [cull_inward(m) for m in ms]

def cull_inward(m, center=(0.0, 2.5, 3.5)):
    """방 안에서는 절대 안 보이는 면(벽 뒷면·바깥 옆면 등)을 미리 버려 그리는 시간을 줄임."""
    V, F = m.V, m.F
    A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    N = np.cross(B - A, C - A); cen = (A + B + C) / 3
    keep = ((np.asarray(center) - cen) * N).sum(1) > 0
    if m.oid == 899: keep = N[:, 1] > 0           # 그림자: 윗면만
    return m.copy(F=F[keep]) if keep.any() else None

# =====================================================================
# 모터 내부(머리 좌표 cm) — 단면 z = ZCUT 앞쪽을 걷어 냄
# =====================================================================
ZCUT = -15.6
Z_ST0 = -19.4               # 고정자 철심 뒤 끝
R_SO, R_SY, R_SI = 6.3, 5.0, 2.75   # 바깥, 요크 안, 이빨 끝(구멍) 반지름
N_SLOT = 24
R_RO = 2.6; N_BAR = 18

def stator_tooth_poly(k):
    a = 2 * math.pi * k / N_SLOT
    hw = 0.36                                   # 이빨 반폭 cm
    shoe = 0.95
    pts = [(R_SY + 0.05, -hw * 1.05), (R_SI + 0.45, -hw), (R_SI + 0.25, -shoe), (R_SI, -shoe * 0.9),
           (R_SI, shoe * 0.9), (R_SI + 0.25, shoe), (R_SI + 0.45, hw), (R_SY + 0.05, hw * 1.05)]
    ca, sa = math.cos(a), math.sin(a)
    return [(r * ca - t * sa, r * sa + t * ca) for (r, t) in pts]

def slot_poly(k):
    a = 2 * math.pi * (k + 0.5) / N_SLOT
    pts = []
    for (r, w) in ((R_SY - 0.05, 0.6), (R_SI + 0.55, 0.32)):
        pts.append((r, -w))
    pts = [(R_SY - 0.1, -0.62), (R_SI + 0.6, -0.30), (R_SI + 0.6, 0.30), (R_SY - 0.1, 0.62)]
    ca, sa = math.cos(a), math.sin(a)
    return [(r * ca - t * sa, r * sa + t * ca) for (r, t) in pts]

def ring_poly(r0, r1, a0, a1, n=6):
    A = np.linspace(a0, a1, n)
    return [(r1 * math.cos(a), r1 * math.sin(a)) for a in A] + [(r0 * math.cos(a), r0 * math.sin(a)) for a in A[::-1]]

def cutface_pat(Pw):
    """단면: 촘촘한 45도 빗금 / 옆면: 적층 철판 줄."""
    L = (Pw / S - _CUR['off']) @ _CUR['Rinv'].T
    face = L[:, 2] > ZCUT - 0.05
    h = ((L[:, 0] + L[:, 1]) / 0.62) % 1.0
    lam = (np.abs(((L[:, 2] - Z_ST0) / 0.35) % 1.0 - 0.5) < 0.12)
    return np.where(face, np.where(h < 0.2, -1, 1), np.where(lam, -1, 0))

def slot_main(k):
    """24슬롯 4극: 극 하나(6슬롯) 안에서 주권선 3슬롯, 보조권선 3슬롯."""
    return ((k + 1) // 3) % 2 == 0

def motor_static():
    """고정자 요크·슬롯 코일·뒤 코일 끝·뒤 베어링·콘덴서·프레임(머리 좌표 cm)."""
    d = ZCUT - Z_ST0
    zc = (ZCUT + Z_ST0) / 2
    ms = []
    for k in range(N_SLOT):
        a0 = 2 * math.pi * (k - 0.5) / N_SLOT; a1 = 2 * math.pi * (k + 0.5) / N_SLOT
        ms.append(extrude(ring_poly(R_SY, R_SO, a0, a1, 4), d, 'lam', oid=400, pattern=cutface_pat).xf(T(0, 0, zc)))
    coils = []
    for k in range(N_SLOT):
        mat = 'copper' if slot_main(k) else 'auxw'
        coils.append((k, extrude(slot_poly(k), d - 0.04, mat, oid=420 + (0 if slot_main(k) else 1), outline=True).xf(T(0, 0, zc - 0.03))))
    # 뒤 코일 끝(주권선 바깥쪽 고리, 보조권선 안쪽 고리)
    ends = []
    for (r0, r1, mat, oid) in ((4.25, 5.1, 'copper', 430), (3.15, 4.15, 'auxw', 431)):
        prof = [(r0, 0.0), (r1, 0.0), (r1 + 0.15, -0.7), (r1 - 0.1, -1.5), (r0 + 0.1, -1.5), (r0 - 0.15, -0.7)]
        P = prof + [prof[0]]
        m = lathe(P, 28, mat, close=False, oid=oid)
        ends.append((mat, zax(m).xf(T(0, 0, Z_ST0))))
    # 뒤 베어링 받침(엔드벨)과 소결 베어링(황동)
    return ms, coils, ends

def bell_mesh(clips):
    # 뒤 엔드벨(알루미늄 주물) + 베어링 칸
    prof = [(1.25, -27.0), (2.6, -27.0), (2.6, -25.6), (7.6, -24.6), (8.0, -20.4), (7.5, -20.4), (7.1, -24.0), (2.2, -24.9), (2.2, -24.0), (1.25, -24.0)]
    P = [(r, z) for (r, z) in prof] + [prof[0]]
    m = lathe(P, 32, 'alu', close=False, oid=441, clip=clips, cap='cut')
    b = lathe([(0.48, -26.8), (1.25, -26.8), (1.25, -24.2), (0.48, -24.2), (0.48, -26.8)], 20, 'brass', close=False, oid=442, clip=clips, cap='brass')
    return [zax(m), zax(b)]

def capacitor():
    ms = []
    body = cyl(1.0, 4.4, 16, 'capbk', oid=450).xf(chain(T(-3.6, -5.6, -24.0), Rx(math.pi / 2), Sc(1.35, 1.0, 1.0)))
    ms.append(body)
    ms.append(cyl(1.02, 1.4, 16, 'white', oid=451).xf(chain(T(-3.6, -5.6, -23.7), Rx(math.pi / 2), Sc(1.36, 1.0, 1.0))))
    return ms

_ROT = {}
def rotor_meshes(ang):
    if 'r' not in _ROT:
        _ROT['r'] = _rotor_meshes0(0.0)
    R = Rz(ang)
    out = []
    for m in _ROT['r']:
        out.append(m if m.oid in (463,) else m.xf(R))
    return out

def _rotor_meshes0(ang):
    """회전자 철심(단면 빗금) + 비스듬한 알루미늄 막대 18개 단면 + 뒤 끝 고리 + 축."""
    d = ZCUT - Z_ST0; zc = (ZCUT + Z_ST0) / 2
    ms = []
    core = []
    for k in range(N_BAR):
        a0 = 2 * math.pi * k / N_BAR + ang; a1 = 2 * math.pi * (k + 1) / N_BAR + ang
        core.append(extrude(ring_poly(0.5, R_RO, a0, a1, 3), d, 'lam', oid=460, pattern=cutface_pat).xf(T(0, 0, zc)))
    ms += core
    skew = 2 * math.pi / N_BAR * 0.9 / 1.0          # 철심 길이 동안 막대가 비스듬히 돌아감(한 칸)
    for k in range(N_BAR):
        a = 2 * math.pi * (k + 0.5) / N_BAR + ang
        rb = R_RO - 0.38
        pts = [(rb + 0.3 * math.cos(t), 0.26 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 9, endpoint=False)]
        ca, sa = math.cos(a), math.sin(a)
        poly = [(x * ca - y * sa, x * sa + y * ca) for (x, y) in pts]
        ms.append(extrude(poly, 0.3, 'alu2', oid=461).xf(T(0, 0, ZCUT - 0.13)))
    ms.append(zax(tube(R_RO, 1.4, 0.7, 24, 'alu2', oid=462)).xf(T(0, 0, Z_ST0 - 0.75)))
    ms.append(zax(cyl(0.5, ZCUT + 0.2 + 26.8, 10, 'steel', oid=463)).xf(T(0, 0, (ZCUT + 0.2 - 26.8) / 2)))
    return ms

def cage_inset_meshes(ang):
    if 'c' not in _ROT: _ROT['c'] = _cage0(0.0)
    R = Rz(ang)
    return [m.xf(R) for m in _ROT['c']]

def _cage0(ang):
    """확대경 안: 철심을 뺀 농형(다람쥐 쳇바퀴) 회전자 — 비스듬한 막대 + 양 끝 고리."""
    ms = []
    L = 4.0
    for k in range(N_BAR):
        a = 2 * math.pi * k / N_BAR + ang
        b = a + 2 * math.pi / N_BAR * 0.9
        p0 = np.array([R_RO * 0.85 * math.cos(a), R_RO * 0.85 * math.sin(a), -L / 2])
        p1 = np.array([R_RO * 0.85 * math.cos(b), R_RO * 0.85 * math.sin(b), L / 2])
        dvec = p1 - p0; ln = np.linalg.norm(dvec)
        m = cyl(0.22, ln, 6, 'alu2', oid=470)
        # y축 막대를 dvec 방향으로
        yv = dvec / ln; xv = np.cross(yv, [0, 0, 1.0]);
        if np.linalg.norm(xv) < 1e-6: xv = np.array([1.0, 0, 0])
        xv /= np.linalg.norm(xv); zv = np.cross(xv, yv)
        R4 = np.eye(4); R4[:3, 0] = xv; R4[:3, 1] = yv; R4[:3, 2] = zv; R4[:3, 3] = (p0 + p1) / 2
        ms.append(m.xf(R4))
    for z in (-L / 2 - 0.25, L / 2 + 0.25):
        ms.append(zax(tube(R_RO, 1.5, 0.55, 28, 'alu', oid=471)).xf(T(0, 0, z)))
    ms.append(zax(cyl(0.45, L + 7.0, 10, 'steel', oid=472)))
    for z in (-L / 2 - 2.4, L / 2 + 2.4):
        ms.append(zax(tube(1.05, 0.46, 1.4, 16, 'brass', oid=473)).xf(T(0, 0, z)))
    return ms

# =====================================================================
# 고개 돌리기 기구(머리 좌표 cm)
# =====================================================================
WORM_Z0, WORM_Z1, WORM_R = -34.6, -31.0, 0.75
WH_C = np.array([3.1, 0.0, -32.8]); WH_R = 2.35; N_T = 16
CR_Y = -10.2; CR_R = 2.8
ANCHOR = np.array([-3.4, -4.0])        # 기둥(고정) 쪽 연결봉 핀, 회전축 기준 (x, z) cm
O_XZ = np.array([WH_C[0], WH_C[2] - Z_PIV])

def gear_poly(r, n, depth=0.32):
    pts = []
    for i in range(n * 4):
        a = 2 * math.pi * i / (n * 4)
        k = i % 4
        rr = r + (depth if k in (1, 2) else -depth * 0.6)
        aa = a + (0.03 if k == 1 else -0.03 if k == 2 else 0)
        pts.append((rr * math.cos(aa), rr * math.sin(aa)))
    return pts

_GEAR = {}
def wheel_mesh(psi):
    if 'w' not in _GEAR:
        _GEAR['w'] = extrude(gear_poly(WH_R, N_T), 0.8, 'brass', oid=500)
    # 바퀴는 y축(세로)으로 돎: xy면 다각형 → xz면(Rx(-90°))
    return _GEAR['w'].xf(chain(T(*WH_C), Ry(-psi), Rx(-math.pi / 2)))

def link_len():
    """연결봉 길이: 고개가 좌우 같은 각도(±38°)로 돌도록 이분법으로 맞춤(프로세스마다 같은 값)."""
    if 'L' not in _GEAR:
        ps = np.linspace(0, 2 * math.pi, 240)
        base = float(np.linalg.norm(O_XZ - ANCHOR)); lo, hi = base - 3, base + 3
        for _ in range(36):
            _GEAR['L'] = L = (lo + hi) / 2
            ys = np.array([yaw_from_psi(p) for p in ps])
            if ys.max() + ys.min() > 0: lo = L
            else: hi = L
        _GEAR['L'] = (lo + hi) / 2
    return _GEAR['L']

def yaw_from_psi(psi):
    """크랭크각 psi(머리 기준)에서 연결봉 길이를 지키는 고개 각 yaw(회전축 기준 xz)."""
    L = link_len()
    v = O_XZ + CR_R * np.array([math.cos(psi), math.sin(psi)])
    a = ANCHOR
    # Ry(yaw): x' = x c + z s,  z' = -x s + z c
    A_ = a[0] * v[0] + a[1] * v[1]; B_ = a[0] * v[1] - a[1] * v[0]
    K = (v @ v + a @ a - L * L) / 2
    rho = math.hypot(A_, B_); dl = math.atan2(B_, A_)
    cval = max(-1.0, min(1.0, K / rho))
    c1 = dl + math.acos(cval); c2 = dl - math.acos(cval)
    w = lambda x: (x + math.pi) % (2 * math.pi) - math.pi
    return w(c1) if abs(w(c1)) < abs(w(c2)) else w(c2)

def crank_pin_world_xz(psi, yaw):
    v = O_XZ + CR_R * np.array([math.cos(psi), math.sin(psi)])
    c, s = math.cos(yaw), math.sin(yaw)
    return np.array([v[0] * c + v[1] * s, -v[0] * s + v[1] * c])

def swing_parts(psi, yaw, worm_rot):
    """머리 좌표 메시(웜·웜휠·출력축·크랭크) + 바닥 좌표 메시(연결봉·고정 핀)."""
    loc = []
    loc.append(zax(cyl(0.45, 4.4, 8, 'steel', oid=501)).xf(T(0, 0, -29.6 - 2.2 + 0.4)))
    loc.append(zax(cyl(WORM_R * 0.8, WORM_Z1 - WORM_Z0, 12, 'steel', oid=502)).xf(T(0, 0, (WORM_Z0 + WORM_Z1) / 2)))
    loc.append(wheel_mesh(psi))
    loc.append(cyl(0.5, 10.6, 8, 'steel', oid=503).xf(T(WH_C[0], (CR_Y + 0.4) / 2, WH_C[2])))
    loc.append(cyl(1.0, 0.8, 12, 'brass', oid=504).xf(T(WH_C[0], 0.9, WH_C[2])))
    # 크랭크 판 + 핀
    crank = extrude([(-0.9, -0.9), (CR_R + 0.8, -0.8), (CR_R + 1.0, 0.0), (CR_R + 0.8, 0.8), (-0.9, 0.9)], 0.5, 'steel', oid=505)
    loc.append(crank.xf(chain(T(WH_C[0], CR_Y, WH_C[2]), Ry(-psi), Rx(-math.pi / 2))))
    pin = np.array([WH_C[0] + CR_R * math.cos(psi), CR_Y, WH_C[2] + CR_R * math.sin(psi)])
    loc.append(cyl(0.45, 1.6, 8, 'steel', oid=506).xf(T(pin[0], CR_Y - 0.6, pin[2])))
    # 출력축 베어링 보스(기어칸 바닥)
    loc.append(cyl(1.1, 1.2, 12, 'fang', oid=507).xf(T(WH_C[0], -6.6, WH_C[2])))
    return loc, pin

# =====================================================================
# 글자(270 해상도 도트)
# =====================================================================
_FT = {}
_GM = {}
def _glyphs(s, size, bold=True):
    """도트 글자 마스크(굵게: 세로획 2칸). 캐시."""
    key = (s, size, bold)
    if key in _GM: return _GM[key]
    f = _FT.get(size)
    if f is None: f = _FT[size] = ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', size, index=0)
    im = Image.new('L', (len(s) * size + 8, size + 8), 0); d = ImageDraw.Draw(im); d.text((1, 0), s, font=f, fill=255)
    a = np.asarray(im) > 110
    if bold: a = a | np.roll(a, 1, 1)
    ys, xs = np.nonzero(a)
    if len(xs): ys = ys - ys.min(); xs = xs - xs.min()
    _GM[key] = (ys, xs)
    return ys, xs

def ptext(img, s, x, y, col, size=12, box=True, center=False, border=None, bold=True):
    """이름표: 굵은 15px 도트 글자 + 꽉 찬 어두운 상자(테두리 색 1칸 + 검은 1칸)."""
    size = 15 if size <= 12 else size
    ys, xs = _glyphs(s, size, bold)
    if len(xs) == 0: return 0
    w = xs.max() + 1; h = ys.max() + 1
    x = int(round(x - (w / 2 if center else 0))); y = int(round(y))
    H, W = img.shape[:2]
    x = int(min(max(x, 6), W - w - 6)); y = int(min(max(y, 5), H - h - 5))
    col = np.asarray(col, float)
    if box:
        bc = col * 0.7 if border is None else np.asarray(border, float)
        img[y - 5:y + h + 5, x - 6:x + w + 6] = INK
        img[y - 4:y + h + 4, x - 5:x + w + 5] = bc
        img[y - 3:y + h + 3, x - 4:x + w + 4] = hx('0e1222')
    else:
        for (oy, ox) in ((1, 0), (0, 1), (1, 1), (-1, 0), (0, -1)):
            Y = ys + y + oy; X = xs + x + ox; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W); img[Y[ok], X[ok]] = INK
    Y = ys + y; X = xs + x; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W)
    img[Y[ok], X[ok]] = col
    return w

def label_box(img, s, x, y, col, center=True):
    return ptext(img, s, x, y, col, 15, box=True, center=center)

def _pil(img): return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
def _back(img, im): img[:] = np.asarray(im, float)
def _c(v): return tuple(int(round(t)) for t in np.asarray(v, float))
INKC = _c(INK)

def tline(d, pts, col, w=2, ink=True):
    if ink: d.line(pts, fill=INKC, width=w + 2)
    d.line(pts, fill=_c(col), width=w)

def tarrow(d, x0, y0, x1, y1, col, w=3, head=None, ink=True):
    """굵은 화살표(검은 테두리)."""
    head = head or (w * 2 + 3)
    a = math.atan2(y1 - y0, x1 - x0); ca, sa = math.cos(a), math.sin(a)
    bx, by = x1 - head * ca, y1 - head * sa
    hw = head * 0.8
    tri = [(x1, y1), (bx - hw * sa, by + hw * ca), (bx + hw * sa, by - hw * ca)]
    if ink:
        d.line([(x0, y0), (bx, by)], fill=INKC, width=w + 2)
        for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            d.polygon([(px + ox, py + oy) for px, py in tri], fill=INKC)
    d.line([(x0, y0), (bx + ca, by + sa)], fill=_c(col), width=w)
    d.polygon(tri, fill=_c(col))

def callout(img, s, tx, ty, px, py, col):
    """이름표 + 굵은 지시선(대상 점에 2칸 점)."""
    ty = min(max(ty, 178), 424)          # 쇼츠: 자막(원본 y ~160) 아래, 아래 가림(440) 위
    im = _pil(img); d = ImageDraw.Draw(im)
    tline(d, [(tx, ty), (px, py)], col * 0.85, w=1)
    d.rectangle([px - 2, py - 2, px + 2, py + 2], fill=INKC); d.rectangle([px - 1, py - 1, px + 1, py + 1], fill=_c(col))
    _back(img, im)
    ptext(img, s, tx, ty - 9, col, 15, box=True, center=True)

def dither_mix(a, b, k):
    """a→b 디더 녹아듦(도트 느낌)."""
    H, W = a.shape[:2]
    bay = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
    thr = np.tile(bay, (H // 4 + 1, W // 4 + 1))[:H, :W]
    out = a.copy(); m = thr < k; out[m] = b[m]; return out

# =====================================================================
# 흐린 날개 원판(실제 속도)
# =====================================================================
def blur_disc(fr, Mh, rot, strength=1.0):
    cam = fr.cam; H, W = fr.col.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    dcam = np.stack([(xx + 0.5 - W / 2) / cam.f, -(yy + 0.5 - H / 2) / cam.f, -np.ones_like(xx, float)], -1)
    dw = dcam @ cam.R                         # 월드 방향(정규화 안 함, 카메라 z=-1 기준)
    nrm = Mh[:3, 2] / np.linalg.norm(Mh[:3, 2]); c0 = Mh[:3, 3]
    den = dw @ nrm
    tt = ((c0 - cam.eye) @ nrm) / np.where(np.abs(den) < 1e-9, 1e-9, den)
    Ph = cam.eye + dw * tt[..., None]
    Lc = (Ph - c0) @ (Mh[:3, :3] / np.linalg.norm(Mh[:3, 0])) / np.linalg.norm(Mh[:3, 0])
    Lc = Lc / S if False else ((Ph - c0) @ Mh[:3, :3]) / (S * S)
    r = np.hypot(Lc[..., 0], Lc[..., 1]); th = np.arctan2(Lc[..., 1], Lc[..., 0])
    m = (tt > 0) & (r > R_HUB) & (r < R_BL) & (fr.z > tt + 0.003)
    if not m.any(): return
    q = np.clip((r - R_HUB + 0.3) / (R_BL - R_HUB + 0.3), 0, 1)
    chq = np.where(q <= 0.62, 5.5 + 8.5 * np.sin(np.pi / 2 * q / 0.62), 14.0 * np.sqrt(np.clip(1 - ((q - 0.62) / 0.38) ** 2, 0, 1)))
    cov = np.clip(3 * chq * np.cos(np.radians(34 - 13 * q)) / (2 * np.pi * np.maximum(r, 1)), 0, 1)
    lobe = 0.16 * np.cos(3 * (th - rot - math.pi / 2))
    a = np.clip(cov * (0.95 + lobe) * strength, 0, 0.9)
    lv = np.digitize(a * 1.35, [0.1, 0.28, 0.46, 0.64])   # 도트 단계
    av = np.array([0.0, 0.3, 0.48, 0.62, 0.76])[lv]
    tone = np.clip(2 + (q > 0.45).astype(int) + ((xx + yy) % 2 == 0) * 0, 0, 5)
    colb = M['fanbl'][tone]
    streak = (np.abs(((r - R_HUB) / 2.7) % 1.0 - 0.5) < 0.08) & (q > 0.15)
    colb = np.where(streak[..., None], M['fanbl'][4], colb)
    out = fr.col * (1 - av[..., None]) + colb * av[..., None]
    fr.col[m] = out[m]
    # 끝 가장자리 얇은 밝은 원
    tip = m & (r > R_BL - 0.9)
    fr.col[tip] = fr.col[tip] * 0.5 + M['fanbl'][4] * 0.5


# =====================================================================
# 바람 입자(머리 좌표 cm) — 상태 없이 시간으로만
# =====================================================================
def air_paths(t, n=110, seed=3, rate=0.7, z0=-34.0, z1=70.0, swirl=0.55, dl=0.016):
    i = np.arange(n)
    r0 = 5.5 + 13.5 * np.sqrt(hash01(i, seed))
    a0 = hash01(i, seed + 1) * 2 * math.pi
    sp = rate * (0.8 + 0.4 * hash01(i, seed + 2))
    s = (t * sp + hash01(i, seed + 3)) % 1.0
    def pos(s):
        z = z0 + (z1 - z0) * s ** 1.7
        k = np.clip((z + 12) / 14, 0, 1)
        r = r0 * (1.35 - 0.35 * k) * (1 + 0.12 * np.clip(z / 70, 0, 1))
        a = a0 - swirl * np.clip(z / 40, 0, 1.5)
        return np.stack([r * np.cos(a), r * np.sin(a), z], 1), z
    P, z = pos(s); Pb, _ = pos(np.maximum(s - dl, 0))
    ok = s > dl
    return P[ok], Pb[ok], z[ok]

# =====================================================================
# 카메라
# =====================================================================
HEADW = np.array([0, HC_Y * S, -Z_PIV * S])       # 머리 중심(월드)
def shot(target, yaw, elev, dist, fov):
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([-math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    return (tuple(np.asarray(target, float) + dist * d), tuple(target), fov)

SHOT = {
    'real0': shot((0.0, 3.62, 0.2), 30, 12, 10.6, 46),
    'real1': shot((0.0, 3.70, 0.2), 25, 10, 10.2, 46),
    'blades': shot((0.05, 4.95, 0.45), 38, 13, 6.8, 36),
    'twist': shot((0.05, 4.95, 0.45), 56, 9, 6.6, 36),
    'motor': shot((-0.14, 4.6, -0.16), 33, 21, 2.75, 32),
}
# 쇼츠 배치: 위 자막(원본 y 0~150)·아래 가림(원본 y 440~) 피해 기계를 원본 y 약 160~420 안에
SHOT_LIFT = {'real0': -2, 'real1': -2, 'blades': 30, 'twist': 30, 'motor': 22}
SHOT = {k: lift_shot(v, SHOT_LIFT.get(k, 0)) for k, v in SHOT.items()}

def drift_shot(sh, t, amp=0.18):
    e, tg, fv = sh
    e = np.asarray(e, float) + np.array([amp * math.sin(t * 0.85), 0.5 * amp * math.sin(t * 0.66 + 1), amp * 0.6 * math.cos(t * 1.04)])
    return (tuple(e), tg, fv)
def camof(sh): return Cam(sh[0], sh[1], fov=sh[2])

# =====================================================================
# 장면 공통
# =====================================================================
_ST = {}
def static_common():
    if 'c' not in _ST:
        _ST['c'] = [m for m in room() if m is not None] + stand_parts()
    return _ST['c']

def head_static(yaw):
    key = ('full', round(yaw, 6))
    if key in _ST: return _ST[key]
    Mh = head_M(yaw)
    ms = [m.xf(Mh) for m in guard_parts() + neck_parts() + knob_part() + shaft_front() + housing()]
    if abs(yaw) < 1e-9: _ST[key] = ms
    return ms

def rend(ms, cam): return render(ms, cam, M, bg=BG)

def dim_room(fr, k=0.55):
    """방(바닥·벽·창)만 어둡게: 기계가 주인공."""
    m = (fr.oid >= 899) & (fr.oid < 1100)
    fr.col[m] = fr.col[m] * k + hx('0e1222') * (1 - k) * 0.6

def cord_pts():
    P = cord_line()
    cols = np.tile(hx('2c2c36'), (len(P) - 1, 1)); cols[::3] = hx('4a4a58')
    return P[:-1], P[1:], cols

def scene_full(cam, rot, yaw=0.0, blur=False):
    set_cur(yaw)
    Mh = head_M(yaw)
    ms = list(static_common()) + head_static(yaw)
    ms += [m.xf(chain(Mh, Rz(rot))) for m in hub_parts()]
    if not blur: ms += blades(rot, Mh)
    fr = rend(ms, cam)
    draw_wires(fr, *cord_pts())
    guard_wires(fr, Mh, which=(1,))
    if blur: blur_disc(fr, Mh, rot)
    guard_wires(fr, Mh, which=(0,))
    return fr, Mh

def rot_for(cx): return -(2 * math.pi / 3) * cx.mt      # 앞에서 보면 시계 방향, 한 박에 날개 한 칸

def dash3(fr, P0w, P1w, cols, maxlen=6.0, tol=0.02, n=6):
    """깊이 비교하는 2칸 굵기 짧은 줄(바람 대시·고리). 길이는 화면에서 maxlen 칸까지만."""
    if len(P0w) == 0: return
    cam = fr.cam
    S0, Z0 = cam.proj(np.asarray(P0w, float)); S1, Z1 = cam.proj(np.asarray(P1w, float))
    v = S1 - S0; L = np.linalg.norm(v, axis=1) + 1e-6
    k = np.minimum(1.0, maxlen / L)
    S0 = S1 - v * k[:, None]; Z0 = Z1 - (Z1 - Z0) * k
    H, W = fr.col.shape[:2]; cols = np.asarray(cols, float)
    if cols.ndim == 1: cols = np.tile(cols, (len(S0), 1))
    for t in np.linspace(0, 1, n):
        S_ = S0 + (S1 - S0) * t; Z = Z0 + (Z1 - Z0) * t
        x = np.floor(S_[:, 0]).astype(int); y = np.floor(S_[:, 1]).astype(int)
        for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
            X = x + dx; Y = y + dy; ok = (X >= 0) & (X < W) & (Y >= 0) & (Y < H) & (Z > 0.05)
            ok[ok] &= Z[ok] <= fr.z[Y[ok], X[ok]] + tol
            fr.col[Y[ok], X[ok]] = cols[ok]

AIR_DIM, AIR_MID, AIR_HI = hx('3a6c9c'), hx('6aa6d6'), hx('c0e8ff')

def puff_ring(fr, Mh, cx, z0=10.0, z1=60.0, r0=13.0, r1=23.0, life=0.62):
    """박마다 안전망 앞에서 터져 앞으로 퍼지는 바람 고리(끊긴 굵은 원)."""
    k = cx.beat_since / cx.beat
    if k > life: return
    e = 1 - (1 - k / life) ** 2
    z = z0 + (z1 - z0) * e; r = r0 + (r1 - r0) * e
    a = np.linspace(0, 2 * math.pi, 73) + 0.3 * e
    P = np.stack([r * np.cos(a), r * np.sin(a), np.full_like(a, z)], 1)
    keep = (np.arange(72) // 3) % 2 == 0
    col = hx('ffffff') if k < 0.16 else AIR_HI if k < 0.36 else AIR_MID
    Pw = xf_pts(Mh, P)
    dash3(fr, Pw[:-1][keep], Pw[1:][keep], col, maxlen=99, tol=0.03, n=5)

def air_overlay(fr, Mh, cx, fast=False):
    """바람: 1칸 노이즈 대신 2칸 굵기 짧은 대시 몇 개 + 박마다 바람 고리."""
    P, Pb, z = air_paths(cx.t, n=56 if fast else 64, rate=1.4 if fast else 0.6, dl=0.03 if fast else 0.035)
    r = np.hypot(P[:, 0], P[:, 1])
    inside = (z > -9) & (z < 10) & (r < R_G + 1)          # 안전망 안은 비움
    vis = (z > -30) & (z < 62) & ~inside
    tone = np.where(z < -8, 0, np.where(z < 30, 1, 2))
    pal = np.array([AIR_DIM, AIR_MID, AIR_HI])
    dash3(fr, xf_pts(Mh, Pb[vis]), xf_pts(Mh, P[vis]), pal[tone][vis], maxlen=7 if fast else 5)
    puff_ring(fr, Mh, cx)

def proj1(cam, P):
    Sx, _ = cam.proj(np.asarray(P, float)[None]); return Sx[0]

# =====================================================================
# 1. 실제 속도
# =====================================================================
def draw_real(cx):
    k = ease(cx.u / cx.seg_len)
    a, b_ = SHOT['real0'], SHOT['real1']
    cam = Cam(lerp(a[0], b_[0], k), lerp(a[1], b_[1], k), fov=a[2])
    rot = -2 * math.pi * (RPM / 60) * cx.t
    fr, Mh = scene_full(cam, rot, blur=True)
    img = fr.col
    air_overlay(fr, Mh, cx, fast=True)
    if cx.u > cx.beat * 0.75:
        p1 = proj1(cam, xf_pts(Mh, np.array([R_G * 0.7, R_G * 0.72, gz_front(R_G * 0.95)])))
        p2 = proj1(cam, xf_pts(Mh, np.array([-12.0, -8.0, 1.0])))
        p3 = proj1(cam, np.array([0, 0.25, 0.42]))
        callout(img, '안전망', p1[0] + 34, p1[1] - 18, p1[0], p1[1], hx('dfe6f0'))
        callout(img, '날개', p2[0] - 26, p2[1] + 40, p2[0], p2[1], hx('8ecaf2'))
    return img

# =====================================================================
# 2. 날개(느리게) — 바람 알갱이, 박마다 훅
# =====================================================================
def twist_inset():
    if 'twist' in _ST: return _ST['twist']
    Wd = 100; im = Image.new('RGB', (Wd, Wd), (14, 18, 34)); d = ImageDraw.Draw(im)
    for yy in range(0, Wd, 8): d.line([(50, yy), (50, yy + 3)], fill=(58, 68, 102), width=2)     # 회전면
    for (q, fc, hc, oc) in ((0.06, (254, 174, 52), (254, 231, 97), (62, 39, 49)), (0.88, (0, 153, 219), (134, 200, 240), (18, 78, 137))):
        P = []
        for side, ss in ((0.42, np.linspace(0, 1, 16)), (-0.42, np.linspace(1, 0, 16))):
            for s01 in ss:
                x, y, z = blade_point(q, s01, side)
                r = math.hypot(x, y); th = math.atan2(y, x) - theta_c(q)
                P.append((z, -r * th))
        P = np.array(P); P -= P.mean(0)
        sc = 66 / max(chord(q), 1)
        pts = [(50 + px * sc, 50 + py * sc) for (px, py) in P]
        d.polygon([(x0 - 1, y0 - 1) for (x0, y0) in pts], fill=hc)
        d.polygon(pts, fill=fc)
        d.line(pts + [pts[0]], fill=oc, width=1)
    _ST['twist'] = np.asarray(im, float)
    return _ST['twist']

def draw_blades(cx):
    b = cx.beat; u = cx.u
    sb, stw = drift_shot(SHOT['blades'], cx.t), drift_shot(SHOT['twist'], cx.t)
    # 카메라는 박에서 시작해 2박(1.3초) 동안 부드럽게 이동(컷처럼 보이지 않게)
    if u < 2 * b: cam = cam_blend(SHOT['real1'], sb, u / (2 * b))
    elif u < 7 * b: cam = camof(sb)
    elif u < 9 * b: cam = cam_blend(sb, stw, (u - 7 * b) / (2 * b))
    else: cam = camof(stw)
    rot = rot_for(cx)
    fr, Mh = scene_full(cam, rot)
    img = fr.col
    # 박마다 맨 위를 지나는 순간 날개 3장이 '번쩍'(박 강세)
    bf = math.exp(-cx.beat_since / 0.07)
    if bf > 0.05:
        bm = np.isin(fr.oid, (110, 111, 112))
        img[bm] = img[bm] * (1 - 0.5 * bf) + M['fanbl'][5] * 0.5 * bf
    air_overlay(fr, Mh, cx)
    fl = math.exp(-cx.beat_since / 0.18)
    im = _pil(img); d = ImageDraw.Draw(im)
    # 바람 방향 큰 화살표(박마다 길어짐)
    A = proj1(cam, xf_pts(Mh, np.array([0.0, -6.0, 16.0]))); B = proj1(cam, xf_pts(Mh, np.array([0.0, -6.0, 34.0 + 10 * fl])))
    tarrow(d, A[0], A[1], B[0], B[1], hx('ffffff') if fl > 0.45 else hx('86c8f0'), w=4, head=9)
    # 맨 위를 지나는 날개: 박마다 반짝
    top = proj1(cam, xf_pts(Mh, np.array([0.0, 15.0, 2.0])))
    if fl > 0.2:
        rr = 9 + 18 * (1 - fl)
        for aa in np.linspace(0, 2 * math.pi, 8, endpoint=False):
            tline(d, [(top[0] + rr * 0.45 * math.cos(aa), top[1] + rr * 0.45 * math.sin(aa)), (top[0] + rr * math.cos(aa), top[1] + rr * math.sin(aa))], hx('ffffff') if fl > 0.5 else hx('fee761'), w=3)
    _back(img, im)
    if u < 4 * b:
        pq = proj1(cam, xf_pts(chain(Mh, Rz(blade_ang(1, rot))), np.array(blade_point(0.62, 0.5))))
        callout(img, '날개', pq[0] - 44, pq[1] + 16, pq[0], pq[1], hx('8ecaf2'))
    elif u < 8 * b:
        pass
    else:
        im = _pil(img); d = ImageDraw.Draw(im)
        for k in range(3):
            Mk = chain(Mh, Rz(blade_ang(k, rot)))
            for (q, col) in ((0.06, hx('feae34')), (0.88, hx('86c8f0'))):
                A = proj1(cam, xf_pts(Mk, np.array(blade_point(q, -0.1, 0.4)))); B = proj1(cam, xf_pts(Mk, np.array(blade_point(q, 1.1, 0.4))))
                tline(d, [(A[0], A[1]), (B[0], B[1])], col, w=2)
        _back(img, im)
        magnifier(img, twist_inset(), 214, 212, 40)
        ptext(img, '뿌리 34도', 214, 262, hx('feae34'), 12, center=True)
        ptext(img, '끝 21도', 214, 286, hx('86c8f0'), 12, center=True)
    cx.tag_xy = (8, 380)
    return img

# =====================================================================
# 3. 날개 단면(반지름 14cm에서 자른 단면 줄, 실제 날개 모양·각도)
# =====================================================================
SEC_R = 14.0
SEC_SP = 2 * math.pi * SEC_R / 3
def sec_poly(r, r_ref, thick=1.8, n=16):
    q = (r - R_HUB + 0.3) / (R_BL - R_HUB + 0.3)
    q0 = (r_ref - R_HUB + 0.3) / (R_BL - R_HUB + 0.3)
    th0 = theta_c(q0)
    pts = []
    for side, ss in ((thick / 2, np.linspace(0, 1, n)), (-thick / 2, np.linspace(1, 0, n))):
        for s01 in ss:
            x, y, z = blade_point(q, s01, side)
            u = r * (math.atan2(y, x) - th0)
            pts.append((z, -u))                 # X = 앞(오른쪽), Y = 회전 방향(위)
    return pts

def sec_pat(Pw):
    face = Pw[:, 2] > -0.06
    return np.where(face, 1, 0)

def blade_slab():
    if 'slab' in _ST: return _ST['slab']
    A = sec_poly(SEC_R, SEC_R); B = sec_poly(SEC_R - 3.5, SEC_R)
    n = len(A)
    V = [(x, y, 0.0) for (x, y) in A] + [(x, y, -3.5) for (x, y) in B]
    F = []
    for i in range(n):
        j = (i + 1) % n
        F += [(i, j, n + j), (i, n + j, n + i)]
    for (a, b, c_) in earclip(np.array(A)): F.append((a, b, c_))
    for (a, b, c_) in earclip(np.array(B)): F.append((n + c_, n + b, n + a))
    m = Mesh(V, F, 'fanbl', oid=600, pattern=sec_pat)
    _ST['slab'] = m
    return m

SIDE_K = 7.0                      # 단면 그림: 1cm = 7.6칸
SIDE_X0 = 124                     # 회전면(날개 단면 중심) x
SIDE_PANEL = (5, 192, 265, 400)   # 실험실 모니터 판

def side_panel(img):
    x0, y0, x1, y1 = SIDE_PANEL
    img[:] = BG
    img[y0 - 1:y1 + 1, x0 - 1:x1 + 1] = INK
    img[y0:y1, x0:x1] = hx('3a4466')
    img[y0:y0 + 1, x0:x1] = hx('5a6988'); img[y0:y1, x0:x0 + 1] = hx('5a6988')
    img[y0 + 3:y1 - 3, x0 + 3:x1 - 3] = INK
    img[y0 + 4:y1 - 4, x0 + 4:x1 - 4] = hx('101626')
    for (sx, sy) in ((x0 + 1, y0 + 1), (x1 - 3, y0 + 1), (x0 + 1, y1 - 3), (x1 - 3, y1 - 3)):
        img[sy:sy + 2, sx:sx + 2] = hx('8b9bb4')

_SBP = {}
def side_blade_pts(cy):
    """반지름 14cm 단면: 실제 시위선·휨(blade_point 가운데 면) + 둥근 앞전·얇은 뒷전 두께(도트로 보이게 2.2cm로 키움)."""
    if 'p' not in _SBP:
        q = (SEC_R - R_HUB + 0.3) / (R_BL - R_HUB + 0.3)
        th0 = theta_c(q)
        ss = 0.5 - 0.5 * np.cos(np.linspace(0, math.pi, 22))
        C = []
        for s01 in ss:
            x, y, z = blade_point(q, s01, 0.0)
            C.append((z, -SEC_R * (math.atan2(y, x) - th0)))
        C = np.array(C)
        tg = np.gradient(C, axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True)
        nv = np.stack([-tg[:, 1], tg[:, 0]], 1)
        T_ = 2.2
        th = T_ * (1.4845 * np.sqrt(ss) - 0.63 * ss - 1.758 * ss ** 2 + 1.4215 * ss ** 3 - 0.5075 * ss ** 4) / 2 / 0.6
        th = np.maximum(th, 0.12)
        Up = C + nv * th[:, None]; Lo = C - nv * th[:, None]
        P = np.concatenate([Up, Lo[::-1]]); P -= P.mean(0)
        _SBP['p'] = P
    P = _SBP['p']
    return [(SIDE_X0 + px * SIDE_K, cy - py * SIDE_K) for (px, py) in P]

def draw_side(cx):
    """날개를 반지름 14cm에서 자른 단면(실제 날개 모양·각도), 회전 방향 = 위, 앞 = 오른쪽.
    2D 도트 판에 크게: 단면 판은 두께감(뒤로 밀린 어두운 면) + 평평한 칠 + 검은 테두리."""
    b = cx.beat; u = cx.u
    H, W = 480, 270
    img = np.zeros((H, W, 3)); side_panel(img)
    x0p, y0p, x1p, y1p = SIDE_PANEL
    frac = cx.mt % 1.0
    SP = SEC_SP * SIDE_K
    kb = cx.beat_since / b
    pulse = math.exp(-cx.beat_since / 0.2)
    base = 296
    cys = [base + SP * (j - frac) for j in range(-2, 3)]
    beta_c = beta((SEC_R - R_HUB + 0.3) / (R_BL - R_HUB + 0.3))
    keep = img.copy()
    im = _pil(img); d = ImageDraw.Draw(im)
    # 회전면(점선)
    for yy in range(y0p + 8, y1p - 8, 10): d.line([(SIDE_X0, yy), (SIDE_X0, yy + 4)], fill=_c(hx('3a4466')), width=2)
    # 바람 줄(뒤=왼쪽에서 느리게 → 날개를 지나 앞=오른쪽으로 빠르게, 회전 방향으로 살짝 휨)
    lanes = np.arange(y0p + 30, y1p - 10, 21)
    for li, ly in enumerate(lanes):
        for kk in range(2):
            ph = (cx.t * 0.55 + kk * 0.5 + hash01(li, 31) * 0.5) % 1.0
            xs = x0p + 8 + (x1p - x0p - 16) * ph ** 1.35
            spd = 0.6 + 1.6 * np.clip((xs - SIDE_X0 + 10) / 40, 0, 1)
            yy = ly - 7 * np.clip((xs - SIDE_X0) / 60, 0, 1)
            L = 4 + 5 * spd
            col = AIR_MID if xs < SIDE_X0 - 30 else AIR_MID if xs < SIDE_X0 + 40 else AIR_HI
            d.line([(xs - L, yy + 7 * min(L / 60, 1) * (xs > SIDE_X0)), (xs, yy)], fill=_c(col), width=2)
    # 날개 단면들
    for j, cy in enumerate(cys):
        if cy < y0p - 70 or cy > y1p + 70: continue
        pts = side_blade_pts(cy)
        for k in range(8, 0, -1):                       # 반지름 안쪽으로 이어진 날개 판(두께감)
            d.polygon([(x + k, y - k * 0.75) for (x, y) in pts], fill=_c(M['fanbl'][0] if k == 8 else M['fanbl'][1]))
        hi = M['fanbl'][5] if kb < 0.12 else M['fanbl'][4]
        d.polygon([(x - 1, y - 1) for (x, y) in pts], fill=_c(hi))
        d.polygon(pts, fill=_c(M['fanbl'][3] if kb < 0.12 else M['fanbl'][2]))
        d.line(pts + [pts[0]], fill=INKC, width=1)
        # 박마다: 뒤 가장자리에서 앞으로 퍼지는 바람 물결
        te = max(pts, key=lambda p: p[0])
        if kb < 0.6:
            rr = 8 + 34 * (kb / 0.6)
            colr = hx('ffffff') if kb < 0.18 else AIR_HI if kb < 0.38 else AIR_MID
            d.arc([te[0] - rr, te[1] - rr * 1.2, te[0] + rr, te[1] + rr * 1.2], -50, 50, fill=_c(colr), width=2)
        le = min(pts, key=lambda p: p[1])
        # 회전 방향(위)
        tarrow(d, le[0] - 4, le[1] - 6, le[0] - 4, le[1] - 26 - 4 * pulse, hx('fee761'), w=3, head=8)
        if u >= 2 * b:
            mx = np.mean([p[0] for p in pts]); my = np.mean([p[1] for p in pts]) + 12
            L = 30 + 10 * pulse
            tarrow(d, mx + 10, my, mx + 10 + L, my, hx('0099db'), w=4, head=9)           # 공기를 앞으로
            tarrow(d, mx - 10, my, mx - 10 - L * 0.8, my, hx('e43b44'), w=4, head=9)     # 날개는 뒤로
    # 각도 표시(처음 2박)
    if u < 2 * b:
        cy = min(cys, key=lambda c: abs(c - 320))
        pts = side_blade_pts(cy)
        top = min(pts, key=lambda p: p[1]); bot = max(pts, key=lambda p: p[1])
        tline(d, [top, bot], hx('fee761'), w=1)
        R_ = 34; c0 = bot
        a0 = -90; a1 = -90 - math.degrees(beta_c)
        d.arc([c0[0] - R_, c0[1] - R_, c0[0] + R_, c0[1] + R_], a1, a0, fill=_c(hx('fee761')), width=2)
    _back(img, im)
    inner = np.zeros((H, W), bool); inner[y0p + 4:y1p - 4, x0p + 4:x1p - 4] = True
    img[~inner] = keep[~inner]
    if u < 2 * b:
        ptext(img, f'{math.degrees(beta_c):.0f}도', bot[0] - 62, bot[1] - 40, hx('fee761'), 12, center=True)
        ptext(img, '회전면', SIDE_X0, y0p + 12, hx('8b9bb4'), 12, center=True)
    ptext(img, '뒤', x0p + 12, y0p + 12, hx('8b9bb4'), 12)
    ptext(img, '앞', x1p - 26, y0p + 12, hx('8b9bb4'), 12)
    if 2 * b <= u < 5 * b:
        ptext(img, '← 날개는 뒤로', 70, 410, hx('f6757a'), 12, center=True)
        ptext(img, '공기는 앞으로 →', 200, 410, hx('86c8f0'), 12, center=True)
    elif u >= 5 * b:
        im = _pil(img); d = ImageDraw.Draw(im)
        tarrow(d, 50, 416, 90, 416, AIR_MID, w=4, head=8)
        tarrow(d, 168, 416, 250, 416, hx('ffffff'), w=5, head=11)
        _back(img, im)
        ptext(img, '느리게', 10, 408, AIR_MID, 12)
        ptext(img, '빠르게', 128, 408, hx('ffffff'), 12)
    if u < 2 * b:
        magnifier(img, side_inset(cx.mt), 222, 262, 32)
    cx.tag_xy = (8, 160)
    return img

def side_inset(mt):
    set_cur(0.0)
    rot = -(2 * math.pi / 3) * mt
    Mh = head_M(0.0)
    cam = Cam(HEADW + np.array([0, 0.03, 3.4]), HEADW + np.array([0, 0.03, 0]), fov=33, W=80, H=80)
    ms = [m.xf(Mh) for m in housing() + guard_parts()[:6]] + [m.xf(chain(Mh, Rz(rot))) for m in hub_parts()] + blades(rot, Mh)
    fr = render(ms, cam, M, bg=hx('0c1226'))
    guard_wires(fr, Mh, which=(1,))
    a = np.linspace(0, 2 * math.pi, 120)
    P = xf_pts(Mh, np.stack([SEC_R * np.cos(a), SEC_R * np.sin(a), np.full_like(a, 4.0)], 1))
    Sx, _ = cam.proj(P)
    for j in range(0, 119, 3):
        line2(fr.col, Sx[j][0], Sx[j][1], Sx[j + 1][0], Sx[j + 1][1], hx('ffd23c'))
    return fr.col

# =====================================================================
# 4. 모터 단면
# =====================================================================
_MOT = {}
def draw_motor(cx):
    b = cx.beat; u = cx.u
    set_cur(0.0)
    Mh = head_M(0.0)
    cam = camof(drift_shot(SHOT['motor'], cx.t, amp=0.05))
    nb = u / b
    thf = -(math.pi / 4) * nb                             # 4극 회전 자기장: 한 박에 45°(전기각 90°), 앞에서 보면 시계 방향
    thr = (2.0 / 3.0) * thf + 0.2                         # 회전자: 1200 ÷ 1800rpm (미끄럼)
    e = 2 * thf
    i_main = math.cos(e); i_aux = -math.sin(e)            # 콘덴서 쪽(보조권선) 전류가 90° 앞섬
    if 'st' not in _MOT:
        st, coils, ends = motor_static()
        _MOT['st'] = [m for m in st if m is not None]; _MOT['coils'] = coils; _MOT['ends'] = ends
    loc = list(_MOT['st'])
    hm, ha = abs(i_main) > 0.7, abs(i_aux) > 0.7
    for k, m in _MOT['coils']:
        loc.append(m.copy(mat=('cophot' if hm else 'copdk') if slot_main(k) else ('auxhot' if ha else 'auxdk')))
    for mat, m in _MOT['ends']:
        loc.append(m.copy(mat=('cophot' if hm else 'copdk') if mat == 'copper' else ('auxhot' if ha else 'auxdk')))
    d = ZCUT - Z_ST0; zc = (ZCUT + Z_ST0) / 2
    if 'teeth' not in _MOT:
        _MOT['teeth'] = [extrude(stator_tooth_poly(k), d, 'lam', oid=405).xf(T(0, 0, zc)) for k in range(N_SLOT)]
    for k in range(N_SLOT):
        a = 2 * math.pi * k / N_SLOT
        Bv = math.cos(2 * (a - thf))
        mat = 'nred' if Bv > 0.5 else 'sblue' if Bv < -0.5 else 'lam'
        loc.append(_MOT['teeth'][k].copy(mat=mat, pattern=cutface_pat if mat == 'lam' else None))
    loc += rotor_meshes(thr) + capacitor() + neck_parts() + knob_part()
    ms = list(static_common()) + [m.xf(Mh) for m in loc]
    zcw = (ZCUT - Z_PIV) * S
    sh = housing_shell(None)[0].xf(Mh); sh.clip = [((0, 0, 1), zcw), ((-1, 0, 0), 0.0)]; sh.cap = 'cut'; ms.append(sh)
    rc = zax(lathe([(0.0, -36.6), (3.2, -36.4), (5.6, -35.6), (7.0, -34.0), (7.6, -31.5), (8.2, -27.0), (8.2, -26.6), (0.0, -26.6)], 32, 'fanw', oid=203, pattern=vent_pat)).xf(Mh)
    rc.clip = [((-1, 0, 0), 0.0)]; rc.cap = 'cut'; ms.append(rc)
    for m in bell_mesh(None):
        mm = m.xf(Mh); mm.clip = [((-1, 0, 0), 0.0)]; mm.cap = 'cut' if m.mat == 'alu' else 'brass'; ms.append(mm)
    fr = rend(ms, cam)
    dim_room(fr, 0.5)
    img = fr.col
    # 콘덴서 전선
    for wv, col in ((np.array([[-3.2, -4.6, -21.8], [-3.0, -4.4, -20.8], [-2.9, -3.7, -20.4]]), hx('cc3030')),
                    (np.array([[-4.0, -4.6, -21.8], [-4.6, -4.0, -21.0], [-4.1, -3.2, -20.4]]), hx('e6e6ee'))):
        P = xf_pts(Mh, wv); draw_wires(fr, P[:-1], P[1:], np.tile(col, (len(P) - 1, 1)), tol=0.02)
    fl = math.exp(-cx.beat_since / 0.12)               # 박마다 자기장이 45° 넘어가는 순간 번쩍
    # 자기장 방향(굵은 노랑 호) / 회전자 표시(굵은 흰 선)
    im = _pil(img); d = ImageDraw.Draw(im)
    arc = [tuple(proj1(cam, xf_pts(Mh, np.array([(R_SI - 0.2) * math.cos(thf + aa), (R_SI - 0.2) * math.sin(thf + aa), ZCUT + 0.1])))) for aa in np.linspace(0.7, -0.5, 12)]
    tline(d, arc, hx('ffffff') if fl > 0.4 else hx('fee761'), w=2)
    e0 = proj1(cam, xf_pts(Mh, np.array([(R_SI - 0.2) * math.cos(thf - 0.5), (R_SI - 0.2) * math.sin(thf - 0.5), ZCUT + 0.1])))
    e1 = proj1(cam, xf_pts(Mh, np.array([(R_SI - 0.2) * math.cos(thf - 0.75), (R_SI - 0.2) * math.sin(thf - 0.75), ZCUT + 0.1])))
    tarrow(d, e0[0], e0[1], e1[0], e1[1], hx('ffffff') if fl > 0.4 else hx('fee761'), w=2, head=6)
    p0 = proj1(cam, xf_pts(Mh, np.array([0, 0, ZCUT + 0.1]))); p1 = proj1(cam, xf_pts(Mh, np.array([1.9 * math.cos(thr), 1.9 * math.sin(thr), ZCUT + 0.1])))
    tline(d, [tuple(p0), tuple(p1)], hx('ffffff'), w=2)
    _back(img, im)
    # N/S 글자(박마다 크게 튐)
    for j in range(4):
        a = thf + j * math.pi / 2
        p = proj1(cam, xf_pts(Mh, np.array([(R_SO + 1.9) * math.cos(a), (R_SO + 1.9) * math.sin(a), ZCUT + 0.05])))
        isN = j % 2 == 0
        bc = hx('ffffff') if fl > 0.4 else (hx('e43b44') if isN else hx('2f6db8'))
        ptext(img, 'N' if isN else 'S', p[0], p[1] - 8 - 3 * fl, hx('ffffff'), 16 if fl > 0.4 else 15, center=True, border=bc)
    P_st = proj1(cam, xf_pts(Mh, np.array([-R_SO * 0.6, R_SO * 0.75, ZCUT])))
    P_ro = proj1(cam, xf_pts(Mh, np.array([R_RO * 0.55, -R_RO * 0.55, ZCUT])))
    P_ca = proj1(cam, xf_pts(Mh, np.array([-3.6, -5.6, -25.0])))
    P_co = proj1(cam, xf_pts(Mh, np.array([-4.7, 0.5, Z_ST0 - 0.8])))
    P_be = proj1(cam, xf_pts(Mh, np.array([-1.0, 0.0, -25.6])))
    if u < 2 * b:
        callout(img, '고정자', P_st[0] - 34, P_st[1] - 46, P_st[0], P_st[1], hx('aab4ca'))
        callout(img, '회전자', P_ro[0] - 16, P_ro[1] + 72, P_ro[0], P_ro[1], hx('d8e0ec'))
    elif u < 4 * b:
        callout(img, '코일', P_co[0] - 30, P_co[1] + 30, P_co[0], P_co[1], hx('ffb464'))
    elif u < 6 * b:
        callout(img, '회전자', P_ro[0] - 16, P_ro[1] + 72, P_ro[0], P_ro[1], hx('d8e0ec'))
    else:
        callout(img, '콘덴서', P_ca[0] - 10, P_ca[1] + 44, P_ca[0], P_ca[1], hx('ffe27a') if ha else hx('e2e6ee'))
    if u >= 6 * b:
        bx, by = 112, 170
        img[by - 6:by + 44, bx - 6:bx + 146] = INK
        img[by - 5:by + 43, bx - 5:bx + 145] = hx('3a4466')
        img[by - 4:by + 42, bx - 4:bx + 144] = hx('0e1222')
        for j, (nm, val, col) in enumerate((('주권선', i_main, hx('f77622')), ('보조권선', i_aux, hx('feae34')))):
            y0 = by + j * 20
            ptext(img, nm, bx, y0, col, 12, box=False)
            x0 = bx + 72
            img[y0 + 1:y0 + 15, x0:x0 + 66] = hx('181425')
            mid = x0 + 33; L = int(round(31 * val))
            if L > 0: img[y0 + 3:y0 + 13, mid:mid + L] = col
            elif L < 0: img[y0 + 3:y0 + 13, mid + L:mid] = col
            img[y0 + 1:y0 + 15, mid] = hx('8b9bb4')
    if u >= 4 * b:
        IX, IY = 218, 360
        magnifier(img, cage_inset(thr), IX, IY, 40, src_xy=(int(P_ro[0]), int(P_ro[1])))
        if u < 6 * b:
            ci = Cam((6.2, 3.6, 8.4), (0, 0, 0), fov=44, W=96, H=96)
            pb = proj1(ci, (0, 0, 4.4)); pa = proj1(ci, (0, R_RO * 0.85, 0.0))
            callout(img, '베어링', IX + pb[0] - 48 - 34, IY + pb[1] - 48 - 36, IX + pb[0] - 48, IY + pb[1] - 48, hx('e6ba48'))
            ptext(img, '알루미늄 막대', IX - 4, IY + 46, hx('d8e0ec'), 12, center=True, border=hx('6a7488'))
    cx.tag_xy = (8, 160)
    return img

def cage_inset(ang):
    cam = Cam((6.2, 3.6, 8.4), (0, 0, 0), fov=44, W=96, H=96)
    return render(cage_inset_meshes(ang), cam, M, bg=hx('0c1226')).col

# =====================================================================
# 5. 고개 돌리기(뒤에서 본 기어 상자)
# =====================================================================
def swing_state(cx):
    nb = cx.u / cx.beat
    if 'psi0' not in _GEAR:
        ps = np.linspace(0, 2 * math.pi, 721); ys = np.array([yaw_from_psi(p) for p in ps])
        dy = np.gradient(ys)
        _GEAR['psi0'] = float(ps[np.argmin(np.abs(ys) + (dy < 0) * 9)]); _GEAR['amp'] = float(np.max(np.abs(ys)))
    psi = _GEAR['psi0'] + 2 * math.pi * nb / 8         # 8박에 크랭크 한 바퀴 = 웜휠 16이 × 반 박
    return nb, psi, yaw_from_psi(psi)

def swing_cam(cx, yaw):
    G = xf_pts(head_M(yaw), np.array([1.6, -4.0, -30.0]))
    sh = shot(G + np.array([0.0, 0.20, 0]), 216 + 3 * math.sin(cx.t * 0.45), 34 + 2 * math.sin(cx.t * 0.7), 1.6, 40)
    return camof(lift_shot(sh, 20))

def worm_inset(psi, worm_rot):
    cam = Cam((-3.5, 8.5, -40.0), (1.6, -0.5, -32.6), fov=32, W=88, H=88)
    ms = [zax(cyl(WORM_R * 0.8, WORM_Z1 - WORM_Z0, 12, 'steel', oid=502)).xf(T(0, 0, (WORM_Z0 + WORM_Z1) / 2)),
          zax(cyl(0.45, 8.0, 8, 'steel', oid=501)).xf(T(0, 0, -30.0)), wheel_mesh(psi)]
    fr = render(ms, cam, M, bg=hx('0c1226'))
    tt = np.linspace(0, 1, 200); ah = -worm_rot + tt * 2 * math.pi * 5
    Pw = np.stack([WORM_R * np.cos(ah), WORM_R * np.sin(ah), WORM_Z0 + (WORM_Z1 - WORM_Z0) * tt], 1)
    cols = np.where((np.sin(ah) > 0)[:, None], hx('f2f6fc'), hx('6c7488'))
    draw_wires(fr, Pw[:-1], Pw[1:], cols[:-1], tol=0.3)
    return fr.col

def draw_swing(cx):
    b = cx.beat; u = cx.u
    nb, psi, yaw = swing_state(cx)
    worm_rot = 2 * math.pi * nb * 2                     # 반 박에 한 바퀴(웜휠 이 하나)
    rot = -worm_rot
    cam = swing_cam(cx, yaw)
    set_cur(yaw)
    Mh = head_M(yaw)
    loc, pin = swing_parts(psi, yaw, worm_rot)
    ms = list(static_common())
    ms += [m.xf(Mh) for m in guard_parts() + neck_parts() + shaft_front()]
    ms += [m.xf(chain(Mh, Rz(rot))) for m in hub_parts()]
    front_h = [(0.0, -27.2), (8.2, -27.2)] + [(r, z) for (r, z) in HOUS_PROF if z > -27.2]
    ms.append(zax(lathe(front_h, 32, 'fanw', oid=200, pattern=vent_pat)).xf(Mh))
    # 뒤 기어칸 뚜껑은 떼어 냄(자리만 점선) · 모터 뒤 엔드벨은 그대로
    ms.append(zax(lathe([(0.0, -28.4), (2.4, -28.4), (6.6, -27.8), (8.2, -27.2), (0.0, -27.2)], 28, 'alu', oid=204)).xf(Mh))
    ms += [m.xf(Mh) for m in loc]
    ms.append(cyl(0.35, 7.0, 8, 'steel', oid=242).xf(chain(Mh, T(0, 4.9, -29.0))))
    ms += [m.xf(Mh) for m in knob_part()]
    # 연결봉(고정 핀 ↔ 크랭크 핀)
    pw = crank_pin_world_xz(psi, yaw)
    ycr = HC_Y + CR_Y - 1.1
    pA = np.array([ANCHOR[0], ycr, ANCHOR[1]]); pP = np.array([pw[0], ycr, pw[1]])
    dv = pP - pA; ln = float(np.linalg.norm(dv)); ang = math.atan2(dv[0], dv[2])
    ms.append(box(1.1, 0.5, ln + 1.4, 'yellow', oid=510).xf(chain(Sc(S), T(*((pA + pP) / 2)), Ry(ang))))
    ms.append(cyl(0.6, 1.4, 10, 'steel', oid=511).xf(chain(Sc(S), T(pA[0], ycr, pA[1]))))
    ms.append(box(1.8, 6.6, 1.8, 'fang', oid=512).xf(chain(Sc(S), T(ANCHOR[0], ycr - 3.6, ANCHOR[1]))))
    arm_c = (np.array([ANCHOR[0], 0, ANCHOR[1]]) * 0.5)
    ms.append(box(1.8, 1.4, float(np.hypot(*ANCHOR)) + 1.0, 'fang', oid=513).xf(chain(Sc(S), T(arm_c[0], HC_Y - 17.6, arm_c[2]), Ry(math.atan2(ANCHOR[0], ANCHOR[1])))))
    lt = np.array([0.45, 0.8, -0.4]); lt /= np.linalg.norm(lt)      # 뒤에서 보는 장면: 뒤쪽 위에서 빛
    fr = render(ms, cam, M, bg=BG, light=lt)
    img = fr.col
    guard_wires(fr, Mh, which=(1,))
    blur_disc(fr, Mh, rot, strength=0.5)
    guard_wires(fr, Mh, which=(0,))
    # 기어 상자만 또렷하게: 나머지(날개 원판·몸통·방)는 어둡고 차분하게
    mech = np.isin(fr.oid, [500, 501, 502, 503, 504, 505, 506, 507, 510, 511, 512, 513, 242])
    far = ~mech
    img[far] = img[far] * 0.42 + hx('101626') * 0.35
    im = _pil(img); d = ImageDraw.Draw(im)
    # 떼어 낸 뚜껑 자리(굵은 점선)
    for (zr, rr) in ((-31.5, 7.6), (-35.6, 5.6)):
        aa = np.linspace(0, 2 * math.pi, 49)
        Pq = xf_pts(Mh, np.stack([rr * np.cos(aa), rr * np.sin(aa), np.full_like(aa, zr)], 1))
        Sq, _ = cam.proj(Pq)
        for j in range(0, 48, 2): d.line([tuple(Sq[j]), tuple(Sq[j + 1])], fill=_c(hx('5a6988')), width=1)
    _back(img, im)
    # 웜 나사산(돌아가는 나선)
    tt = np.linspace(0, 1, 260); ah = -worm_rot + tt * 2 * math.pi * 5
    Pw = np.stack([WORM_R * np.cos(ah), WORM_R * np.sin(ah), WORM_Z0 + (WORM_Z1 - WORM_Z0) * tt], 1)
    cols = np.where((np.sin(ah) > 0)[:, None], hx('ffffff'), hx('5a6988'))
    draw_wires(fr, xf_pts(Mh, Pw[:-1]), xf_pts(Mh, Pw[1:]), cols[:-1], tol=0.008)
    im = _pil(img); d = ImageDraw.Draw(im)
    # 박·반박마다 이 하나가 맞물림: 맞물린 자리에 굵은 반짝 + 웜휠 테두리 번쩍
    ph2 = (nb * 2) % 1.0
    fl = math.exp(-ph2 / 0.12)
    flb = math.exp(-cx.beat_since / 0.12)          # 정박(웜휠 테두리 번쩍은 정박에만)
    pm = proj1(cam, xf_pts(Mh, np.array([WORM_R + 0.2, 0.5, WH_C[2]])))
    if fl > 0.15:
        rr = (4 + 7 * (1 - fl)) * (1.5 if flb > 0.15 else 0.8)
        for aa in np.linspace(0, 2 * math.pi, 8, endpoint=False):
            tline(d, [(pm[0] + rr * 0.45 * math.cos(aa), pm[1] + rr * 0.45 * math.sin(aa)), (pm[0] + rr * math.cos(aa), pm[1] + rr * math.sin(aa))], hx('fee761'), w=2)
    if flb > 0.4:
        aa = np.linspace(0, 2 * math.pi, 41)
        Pr = xf_pts(Mh, np.stack([WH_C[0] + (WH_R + 0.45) * np.cos(aa), np.full_like(aa, 0.45), WH_C[2] + (WH_R + 0.45) * np.sin(aa)], 1))
        Sr, _ = cam.proj(Pr)
        d.line([tuple(p) for p in Sr], fill=_c(hx('fee761')), width=2)
    # 고개가 도는 방향(큰 굵은 화살표)
    dyaw = yaw_from_psi(psi + 0.02) - yaw
    _back(img, im)
    Pw_ = proj1(cam, xf_pts(Mh, np.array([0.0, 0.9, (WORM_Z0 + WORM_Z1) / 2])))
    Pwh = proj1(cam, xf_pts(Mh, np.array([WH_C[0] + 1.2, 0.4, WH_C[2] - 1.4])))
    Pcr = proj1(cam, xf_pts(Mh, pin))
    Pli = proj1(cam, (pA + pP) / 2 * S)
    if u < 4 * b:
        callout(img, '웜', Pw_[0] + 26, Pw_[1] + 72, Pw_[0], Pw_[1], hx('dfe6f0'))
        callout(img, '웜휠', Pwh[0] - 58, Pwh[1] + 46, Pwh[0], Pwh[1], hx('feae34'))
    else:
        callout(img, '크랭크', 52, 386, Pcr[0], Pcr[1], hx('dfe6f0'))
        callout(img, '연결봉', 214, 378, Pli[0], Pli[1], hx('fee761'))
    ptext(img, f'고개 {"→" if dyaw > 0 else "←"} {abs(math.degrees(yaw)):2.0f}도', 206, 172, hx('fee761'), 12, center=True)
    magnifier(img, worm_inset(psi, worm_rot), 52, 240, 40, src_xy=(int(Pw_[0]), int(Pw_[1])))
    cx.tag_xy = (8, 160)
    return img

# =====================================================================
def draw3(cx):
    sid = cx.seg['id']
    fn = {'real': draw_real, 'blades': draw_blades, 'side': draw_side, 'motor': draw_motor, 'swing': draw_swing}[sid]
    img = fn(cx)
    # 구간 경계는 dp3_core가 0.8초 확대 글라이드로 이어 주므로 따로 섞지 않음(예전 0.2초 디더 섞기는 끔)
    if False and sid in ('side', 'motor', 'swing') and cx.u < 0.2:
        prev = {'side': 'blades', 'motor': 'side', 'swing': 'motor'}[sid]
        tag = cx.tag_xy
        a = {'blades': draw_blades, 'side': draw_side, 'motor': draw_motor}[prev](_prev_ctx(cx, prev))
        cx.tag_xy = tag
        img = dither_mix(a, img, ease(cx.u / 0.2))
    return img

class _C: pass
def _prev_ctx(cx, prev):
    ep = cx.ep
    s = [sg for sg in ep.segs if sg['id'] == prev][0]
    t = s['t1'] - 1e-3
    _, _, u, ph, cyc, mt = ep.mech(t)
    pc = _C()
    pc.t = t; pc.seg = s; pc.u = u; pc.ph = ph; pc.cyc = cyc; pc.mt = mt; pc.beat = cx.beat
    pc.seg_len = s['t1'] - s['t0']; pc.beat_since = t % cx.beat; pc.beat_idx = int(t / cx.beat); pc.tag_xy = None
    pc.dt_cyc = cx.dt_cyc; pc.ep = ep; pc.state = {}
    return pc
