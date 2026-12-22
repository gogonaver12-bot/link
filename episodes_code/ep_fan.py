"""선풍기(스탠드형) 원리. 135x240 도트.
구조: 앞 안전망(둥근 테 + 동심원 고리 + 바큇살 철사, 가운데 배지) / 날개 3장(반투명 파랑, 비틀림) / 스피너 캡 /
뒤 안전망 / 모터 몸통(단상 콘덴서 유도 모터: 고정자 철심 + 구리 코일, 농형 회전자 = 알루미늄 막대 + 끝 고리) /
목(고개 돌리기 기어박스: 모터 축 끝 웜 → 웜휠 → 크랭크 → 연결봉이 기둥에 고정) / 기둥 / 둥근 받침.
회전: 앞에서 보면 시계 방향. 날개 앞 가장자리(회전 쪽)는 뒤로, 뒤 가장자리는 앞으로 기울어 공기를 앞으로 민다.
모터: 주권선 전류 cos(ωt), 보조권선(콘덴서) 전류 sin(ωt) → 자기장이 90°씩 돌아감(2극 그림으로 단순화)."""
import numpy as np, math
from dp_core import *

RPM = 1200
REAL_PERIOD = 60 / RPM / 3          # 날개 3장: 한 장이 다음 장 자리로 가는 시간(1/60초)
CYCLE_BEATS = 1                      # 한 박마다 날개 한 장이 맨 위를 지남
AC_HZ = 60

SEGMENTS = [
    dict(id='real', bars=1, label='실제 속도', sub='약 1,200rpm · 강풍',
         caps=[(0, '선풍기 날개는', '1초에 20바퀴', 'About 20 turns a second')]),
    dict(id='blades', bars=3, sub='1,200rpm을 느리게',
         caps=[(0, '날개 3장이 돌며', '공기를 앞으로 민다', '3 blades push air forward'),
               (4, '한 장 지날 때마다', '바람이 훅!', 'Each blade: one puff'),
               (8, '날개가 비틀려 있어', '바깥까지 고르게', 'Twisted for even push')]),
    dict(id='side', bars=2, sub='날개를 옆에서 자른 단면',
         caps=[(0, '날개는 비스듬히', '기울어져 있다', 'The blade is tilted'),
               (2, '공기를 앞으로 밀면', '날개는 뒤로 밀린다', 'Action and reaction'),
               (5, '뒤에서 들어온 공기가', '앞으로 빨라져 나감', 'Air speeds up forward')],
         tags=[(2, 8, '작용과 반작용', c('8a5a10'))]),
    dict(id='motor', bars=3, label='1/144 속도', sub='모터 단면 · 60Hz 교류',
         caps=[(0, '날개를 돌리는 건', '안쪽 모터', 'An AC motor inside'),
               (2, '코일 전기가 바뀌며', '자기장이 빙글', 'The field rotates'),
               (4, '회전자가 자기장을', '따라 돈다', 'The rotor follows'),
               (6, '콘덴서가 한쪽 전류를', '앞당겨 준다', 'Capacitor leads current'),
               (8, '회전자는 자기장보다', '조금 느리게 돈다', 'Rotor lags the field')]),
    dict(id='swing', bars=3, label='고개 돌리기', sub='위에서 본 모습',
         caps=[(0, '모터 축 끝 웜기어가', '아주 느리게 줄여서', 'Worm gear slows it down'),
               (4, '크랭크와 연결봉이', '고개를 좌우로', 'Crank swings the head'),
               (8, '웜휠 한 바퀴에', '고개 한 번 왕복', 'One turn, one sweep')]),
]
SFX = {
    'real': [(0.0, 'buzz', 0.7)],
    'blades': [(0.0, 'whoosh', 0.9)],
    'side': [(0.0, 'whoosh', 1.0)],
    'motor': [(0.0, 'buzz', 0.9)],
    'swing': [(0.0, 'tick', 1.0), (0.5, 'tick', 0.7)],
}

# ---------- 색 ----------
BLADE = np.array([c('0c2a52'), c('14467e'), c('2266ae'), c('3a8ad2'), c('6ab2ec'), c('a8dcfa'), c('e2f6ff')])
PLAST = np.array([c('4a4e5a'), c('7a808e'), c('a8aebb'), c('cfd4de'), c('eceff4'), c('fbfcff')])   # 흰 플라스틱
WIRE = np.array([c('3e4656'), c('6c7688'), c('9aa4b4'), c('c8d0dc'), c('f0f4fa')])
COPPER = np.array([c('4a1e08'), c('7a3810'), c('b0581c'), c('d8823a'), c('f4b46c'), c('ffe2b0')])
LAM = np.array([c('1c2028'), c('2c323e'), c('424a58'), c('5e6878'), c('808a9a')])
ALU = np.array([c('6a7280'), c('9aa2ae'), c('c8ced8'), c('eef2f6')])
AIR = c('d8f2ff')
LX, LY = -0.7071, -0.7071

def wrap(a): return (a + np.pi) % (2 * np.pi) - np.pi
def smooth(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)

def blend(img, m, col, a):
    img[m] = img[m] * (1 - a) + col * a

# =====================================================================
# 앞에서 본 선풍기 머리
# =====================================================================
def _static_front(st, cx0, cy0, R):
    key = ('front', cx0, cy0, R)
    if key in st: return st[key]
    dx = XX + 0.5 - cx0; dy = YY + 0.5 - cy0
    r = np.hypot(dx, dy); th = np.arctan2(dy, dx)
    rn = r / R
    S = {'r': r, 'th': th, 'rn': rn}
    # 뒤쪽: 모터 몸통 앞면(흰 플라스틱, 통풍 홈) + 뒤 안전망(어두운 철사)
    back = np.zeros((H, W, 3)); bm = np.zeros((H, W), bool)
    hous = rn < 0.34
    v = np.clip(0.42 + 0.35 * np.sqrt(np.clip(1 - (rn / 0.34) ** 2, 0, 1)) * 0.6 + 0.25 * (-(dx * LX + dy * LY) / (0.34 * R)) * -1 * 0.5
                + (THR - 0.5) * 0.18, 0, 0.999)
    back[hous] = PLAST[(v * 4).astype(int)][hous]
    vent = hous & (rn > 0.22) & ((r % 3) < 1) & (np.abs(wrap(th * 4)) > 0.35)
    back[vent] = PLAST[0]
    bm |= hous
    sp = 2 * np.pi / 18
    fr = th / sp; d = np.abs(fr - np.round(fr)) * sp * r
    rw = (d < 0.5) & (rn > 0.34) & (rn < 0.99)
    for rr in (0.5, 0.74):
        rw |= np.abs(r - rr * R) < 0.5
    rw &= rn < 0.99
    back[rw] = c('2a3244'); bm |= rw
    S['back'], S['bm'] = back, bm
    # 앞 안전망: 테(두께 3) + 고리 + 나선 바큇살 + 가운데 배지
    front = np.zeros((H, W, 3)); fm = np.zeros((H, W), bool)
    lit = np.clip(-(np.cos(th) * LX + np.sin(th) * LY), -1, 1)       # 왼쪽 위가 밝게
    twist = 0.55
    for (n, r0) in ((32, 0.17), (32, 0.6)):
        spk = 2 * np.pi / n; off = 0 if r0 < 0.3 else spk / 2
        ph = (th - twist * rn - off) / spk; dd = np.abs(ph - np.round(ph)) * spk * r
        m = (dd < 0.55) & (rn > r0) & (rn < 1.0)
        fm |= m
    for rr in (0.17, 0.38, 0.6, 0.82):
        fm |= np.abs(r - rr * R) < 0.55
    wv = np.clip(0.55 + 0.35 * lit + (THR - 0.5) * 0.3, 0, 0.999)
    front[fm] = WIRE[(wv * len(WIRE)).astype(int)][fm]
    rim = (r >= R - 0.5) & (r < R + 2.6)
    kk = np.clip((r - (R + 1.05)) / 1.6, -1, 1)
    rv = np.clip(0.5 + 0.3 * lit * np.sqrt(1 - kk ** 2) - 0.25 * kk * 0 + (THR - 0.5) * 0.2 + 0.15 * (1 - np.abs(kk)), 0, 0.999)
    front[rim] = PLAST[(rv * len(PLAST)).astype(int)][rim]
    edge = (np.abs(r - (R + 2.6)) < 0.6) | (np.abs(r - (R - 0.9)) < 0.5)
    front[edge] = c('20242e'); fm |= rim | edge
    # 테 고정 클립(위·아래·좌우 작은 덩어리)
    for a in (-90, 0, 90, 180):
        ar = math.radians(a)
        m = np.hypot(XX + 0.5 - (cx0 + (R + 1) * math.cos(ar)), YY + 0.5 - (cy0 + (R + 1) * math.sin(ar))) < 2.6
        front[m] = PLAST[2]; front[m & (THR < 0.3)] = PLAST[4]; fm |= m
    # 배지
    bdg = rn < 0.13
    bv = np.clip(0.55 + 0.4 * (-(dx * LX + dy * LY) * -1) / (0.13 * R) * -0.5 + (THR - 0.5) * 0.2, 0, 0.999)
    front[bdg] = PLAST[(bv * len(PLAST)).astype(int)][bdg]
    ring = bdg & (rn > 0.085); front[ring] = BLADE[2]; front[ring & (dy + dx < 0)] = BLADE[4]
    front[(r < R * 0.13 + 0.6) & (r > R * 0.13 - 0.4)] = c('20242e')
    front[rn < 0.035] = BLADE[3]
    fm |= bdg | (r < R * 0.13 + 0.6)
    S['front'], S['fm'] = front, fm
    S['shell'] = r < R + 2.6
    st[key] = S
    return S

def blade_geom(S, R, rot, k):
    r, th, rn = S['r'], S['th'], S['rn']
    r0, Rb = 0.2 * R, 0.96 * R
    rr = np.clip((r - r0) / (Rb - r0), 0, 1)
    ch = np.where(rr < 0.66, 0.2 + 0.62 * np.sin(np.pi / 2 * rr / 0.66),
                  0.82 * np.sqrt(np.clip(1 - ((rr - 0.66) / 0.34) ** 2, 0, 1))) * Rb
    hw = ch / (2 * np.maximum(r, 1))
    a = -math.pi / 2 + rot + k * 2 * math.pi / 3
    rel = wrap(th - a + 0.42 * rr ** 2)               # 끝이 뒤로 휘어 있음
    m = (r > r0) & (r < Rb) & (rel > -hw * 0.92) & (rel < hw * 1.08)
    p = np.clip(rel / np.maximum(hw, 1e-6), -1, 1)    # -1 뒤 가장자리, +1 앞 가장자리
    return m, p, rr

def draw_blades_sharp(img, S, R, rot, flash=None):
    th = S['th']
    for k in range(3):
        m, p, rr = blade_geom(S, R, rot, k)
        if not m.any(): continue
        # 비틀림: 날개 면이 회전 쪽으로 기울어 있음(뿌리 35° → 끝 15°)
        pitch = np.radians(35 - 20 * rr)
        tx, ty = -np.sin(th), np.cos(th)
        tilt = (tx * LX + ty * LY) * np.sin(pitch)
        v = 0.42 + 0.55 * tilt + 0.22 * (1 - p * p) + 0.12 * rr + 0.1 * p + (THR - 0.5) * 0.22
        if flash is not None and flash[k] > 0: v = v + 0.25 * flash[k]
        v = np.clip(v, 0, 0.999)
        col = BLADE[(v * len(BLADE)).astype(int)]
        a = 0.82
        img[m] = img[m] * (1 - a) + col[m] * a
        e = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
        img[e & (p > 0.2)] = BLADE[6]                  # 앞 가장자리 반짝
        img[e & (p <= 0.2)] = BLADE[0]
        hl = m & (p > 0.45) & (p < 0.7) & (rr > 0.25) & (rr < 0.8) & (THR < 0.5)
        img[hl] = BLADE[6]

def draw_blades_blur(img, S, R, t):
    """실제 속도: 셔터 동안 날개가 한 칸(120°) 넘게 돌아 반투명 원판처럼 보인다."""
    r, th, rn = S['r'], S['th'], S['rn']
    r0, Rb = 0.2 * R, 0.96 * R
    rr = np.clip((r - r0) / (Rb - r0), 0, 1)
    ch = np.where(rr < 0.66, 0.2 + 0.62 * np.sin(np.pi / 2 * rr / 0.66),
                  0.82 * np.sqrt(np.clip(1 - ((rr - 0.66) / 0.34) ** 2, 0, 1))) * Rb
    cov = np.clip(3 * ch / (2 * np.pi * np.maximum(r, 1)), 0, 1)
    m = (r > r0) & (r < Rb)
    v = np.clip(0.35 + 0.35 * cov + 0.15 * (-(np.cos(th) * LX + np.sin(th) * LY)) + 0.06 * np.sin(r * 1.3 - t * 40) + (THR - 0.5) * 0.25, 0, 0.999)
    col = BLADE[(v * len(BLADE)).astype(int)]
    a = (0.25 + 0.55 * cov)[..., None]
    img[m] = img[m] * (1 - a[m]) + col[m] * a[m]
    # 희미한 잔상(카메라 셔터 때문에 날개가 천천히 도는 듯 보이는 착시)
    for k in range(3):
        mk, p, _ = blade_geom(S, R, t * 1.3, k)
        mk &= THR < 0.22
        img[mk] = BLADE[5]

def draw_spinner(img, S, R, rot):
    r, th, rn = S['r'], S['th'], S['rn']
    m = rn < 0.22
    dx = r * np.cos(th); dy = r * np.sin(th)
    nz = np.sqrt(np.clip(1 - (rn / 0.22) ** 2, 0, 1))
    v = 0.25 + 0.55 * nz + 0.35 * (-(dx * LX + dy * LY)) / (0.22 * R) * -1 * -1 * 0.6 + (THR - 0.5) * 0.2
    rib = (np.abs(wrap((th - rot) * 3)) < 0.35) & (rn > 0.1)
    v = np.where(rib, v - 0.25, v)
    v = np.clip(v, 0, 0.999)
    img[m] = BLADE[(v * 5).astype(int)][m]
    e = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
    img[e] = BLADE[0]

def draw_stand(img, cx0, cy0, R):
    # 목(머리 뒤에서 내려옴), 기둥(위는 가는 크롬 관, 아래는 굵은 흰 관), 높이 조절 손잡이, 받침
    top = cy0 + R + 3
    tube(img, [(cx0, top - 4), (cx0, 186)], 2.2, WIRE)
    tube(img, [(cx0, 184), (cx0, 202)], 3.6, PLAST)
    box_shade(img, cx0 - 6, 182, cx0 + 6, 187, PLAST[1:5]); img[187, cx0 - 6:cx0 + 6] = c('20242e')
    img[183:186, cx0 + 6:cx0 + 9] = PLAST[2]
    # 그림자
    sh = ell(cx0 + 2, 210, 38, 5) < 1; img[sh] = img[sh] * 0.55
    base = ell(cx0, 205, 33, 7.5) < 1
    yy = (YY + 0.5 - 205) / 7.5; xx = (XX + 0.5 - cx0) / 33
    nz = np.sqrt(np.clip(1 - xx ** 2 - yy ** 2, 0, 1))
    v = np.clip(0.25 + 0.6 * nz + 0.25 * (-xx * 0.6 - yy * 0.7) + (THR - 0.5) * 0.2, 0, 0.999)
    img[base] = PLAST[(v * len(PLAST)).astype(int)][base]
    outline(img, base, c('20242e'))
    # 앞쪽 버튼 4개(풍속 1·2·3, 끄기)
    cols = [c('eceff4'), c('eceff4'), c('eceff4'), c('e05a4a')]
    for i in range(4):
        x0 = cx0 - 13 + i * 7
        img[206:210, x0:x0 + 5] = cols[i]; img[209, x0:x0 + 5] = PLAST[1]; img[206, x0:x0 + 5] = PLAST[5] if i < 3 else c('ff9a88')

def wind_particles(img, cx, key, cx0, cy0, R, speed, swirl, n=46, puff=False):
    st = cx.state
    rng = st.setdefault('rng', np.random.default_rng(7))
    P = st.get(key)
    if P is None:
        a = rng.random(n) * 2 * np.pi; rr = R * (0.3 + 0.65 * np.sqrt(rng.random(n)))
        P = {'x': rr * np.cos(a), 'y': rr * np.sin(a), 'z': rng.uniform(0.3, 1.0, n)}
        st[key] = P
    dt = 1 / 30
    if puff:
        a = rng.uniform(-2.2, -0.9, 10); rr = R * rng.uniform(0.45, 0.9, 10)
        P['x'] = np.concatenate([P['x'], rr * np.cos(a)]); P['y'] = np.concatenate([P['y'], rr * np.sin(a)])
        P['z'] = np.concatenate([P['z'], np.ones(10)])
    z0 = P['z'].copy(); x0 = P['x'].copy(); y0 = P['y'].copy()
    P['z'] = P['z'] - speed * dt * P['z'] ** 0.5
    ca, sa = math.cos(swirl * dt), math.sin(swirl * dt)
    P['x'], P['y'] = P['x'] * ca - P['y'] * sa, P['x'] * sa + P['y'] * ca
    for i in range(len(P['z'])):
        X0 = cx0 + x0[i] / z0[i]; Y0 = cy0 + y0[i] / z0[i]
        X1 = cx0 + P['x'][i] / P['z'][i]; Y1 = cy0 + P['y'][i] / P['z'][i]
        close = 1 - P['z'][i]
        steps = max(1, int(math.hypot(X1 - X0, Y1 - Y0)))
        for s in range(steps + 1):
            X = int(X0 + (X1 - X0) * s / steps); Y = int(Y0 + (Y1 - Y0) * s / steps)
            if 0 <= X < W and 77 <= Y < 214:
                k = 0.25 + 0.6 * close * (0.4 + 0.6 * s / steps)
                img[Y, X] = img[Y, X] * (1 - k) + AIR * k
    # 다 날아간 것은 다시 날개 쪽에서
    dead = (P['z'] < 0.28) | (np.abs(cx0 + P['x'] / P['z'] - 67) > 80)
    if len(P['z']) > n:                       # 한숨(퍼프)으로 늘어난 몫은 죽으면 버림
        keep = ~dead | (np.arange(len(dead)) < n)
        for kk in P: P[kk] = P[kk][keep]
        dead = dead[keep]
    nd = int(dead.sum())
    if nd:
        a = rng.random(nd) * 2 * np.pi; rr = R * (0.3 + 0.65 * np.sqrt(rng.random(nd)))
        P['x'][dead] = rr * np.cos(a); P['y'][dead] = rr * np.sin(a); P['z'][dead] = 1.0

def draw_front(img, cx, cx0, cy0, R, rot, blur=False, stand=False, flash=None):
    S = _static_front(cx.state, cx0, cy0, R)
    if stand: draw_stand(img, cx0, cy0, R)
    sh = S['shell']
    img[sh] = img[sh] * 0.82 + c('0a1430') * 0.18          # 안전망 안쪽 살짝 어둡게
    img[S['bm']] = S['back'][S['bm']]
    if blur: draw_blades_blur(img, S, R, cx.t)
    else: draw_blades_sharp(img, S, R, rot, flash)
    draw_spinner(img, S, R, rot if not blur else cx.t * 1.3)
    img[S['fm']] = S['front'][S['fm']]

# =====================================================================
# 날개 단면(옆에서 자른 모습을 펼침)
# =====================================================================
SP_SIDE, YROW, ANG = 66, 146, math.radians(28)
CHORD = 50
NX, NY = math.sin(ANG), math.cos(ANG)          # 압력면 방향(앞+회전 쪽)
UX, UY = math.cos(ANG), -math.sin(ANG)         # 뒤 가장자리 → 앞 가장자리

def airfoil_poly(xc, yc):
    up, lo = [], []
    for s in np.linspace(0, 1, 24):
        u = (s - 0.5) * CHORD
        camber = -3.0 * math.sin(math.pi * s)                 # 뒤쪽(흡입면)으로 볼록
        thick = 7.0 * math.sqrt(max(0.0, math.sin(math.pi * s))) * (0.45 + 0.55 * s)
        bx = xc + u * UX + camber * NX; by = yc + u * UY + camber * NY
        up.append((bx - thick * NX * 0.5, by - thick * NY * 0.5)); lo.append((bx + thick * NX * 0.5, by + thick * NY * 0.5))
    return np.array(up + lo[::-1])

def draw_side(img, cx):
    st = cx.state; dt = 1 / 30
    shift = (cx.cyc + cx.ph) * SP_SIDE
    xs = [67 + (k * SP_SIDE + shift) - SP_SIDE * round(shift / SP_SIDE) for k in range(-2, 3)]
    vb = SP_SIDE / cx.beat                               # 화면 속 날개 속도(px/초)
    # 회전 방향 기준선
    img[YROW, ::4] = c('2a3456'); img[YROW, 1::4] = c('2a3456')
    # 공기 알갱이
    P = st.get('side_p')
    if P is None:
        rng = np.random.default_rng(3); n = 110
        P = {'x': rng.uniform(0, W, n), 'y': rng.uniform(78, 214, n), 'vx': np.zeros(n), 'vy': np.zeros(n), 'rng': rng}
        st['side_p'] = P
    vin, vout = 0.32 * vb, 0.75 * vb
    for i in range(len(P['x'])):
        x, y = P['x'][i], P['y'][i]
        k = smooth((y - 132) / 30)
        vx = 0.42 * vb * k; vy = vin * (1 - k) + vout * k
        for xb in xs:
            du = (x - xb) * UX + (y - YROW) * UY; dn = (x - xb) * NX + (y - YROW) * NY
            if abs(du) < CHORD / 2 + 2 and -3 < dn < 6:
                push = vb * NX                              # 날개 면이 공기를 미는 속도(면에 수직)
                vx, vy = push * NX + vb * 0.15, push * NY + vin
                if dn < 3: x += (3 - dn) * NX; y += (3 - dn) * NY
        x2, y2 = x + vx * dt, y + vy * dt
        spd = math.hypot(vx, vy)
        L = max(1.0, spd * 0.06)
        for s in np.linspace(0, 1, int(L) + 1):
            X = int(x2 - vx / max(spd, 1e-6) * L * s); Y = int(y2 - vy / max(spd, 1e-6) * L * s)
            if 0 <= X < W and 77 <= Y < 214:
                kk = (0.35 + 0.55 * min(1, spd / vout)) * (1 - 0.6 * s)
                img[Y, X] = img[Y, X] * (1 - kk) + AIR * kk
        if y2 > 214 or x2 > W + 2:
            x2 = P['rng'].uniform(-10, W); y2 = P['rng'].uniform(78, 90)
        P['x'][i], P['y'][i] = x2, y2
    # 날개 단면
    for xb in xs:
        if xb < -30 or xb > W + 30: continue
        poly = airfoil_poly(xb, YROW); m = poly_mask(poly)
        du = (XX + 0.5 - xb) * UX + (YY + 0.5 - YROW) * UY
        dn = (XX + 0.5 - xb) * NX + (YY + 0.5 - YROW) * NY
        v = np.clip(0.5 - 0.12 * dn + 0.006 * du + (THR - 0.5) * 0.2, 0, 0.999)
        img[m] = BLADE[(v * len(BLADE)).astype(int)][m]
        outline(img, m, BLADE[0])
        top = m & ~np.roll(m, 1, 0); img[top] = BLADE[6]
    # 화살표: 날개 이동(→), 공기(앞으로), 반작용(뒤로)
    for xb in xs:
        if 8 < xb + 26 < W - 4:
            chevron(img, xb + 24, YROW - 20, 1, 0, c('ffd84a'), 3)
    off = (cx.t * 30) % 20
    for k in range(4):
        ax = 18 + k * 33 + 6; ay = 186 + off * 0.8 - 8
        if ay < 210: chevron(img, ax + off * 0.4, ay, 0.43, 0.9, c('9fe0ff'), 3)
    near = min(xs, key=lambda q: abs(q - 67))
    if cx.u >= 2 * cx.beat or abs(near - 67) < 14:
        k = max(0.0, 1 - abs(near - 67) / 30)
        for j in range(2):
            chevron(img, near - NX * (12 + 4 * j), YROW - NY * (12 + 4 * j), -NX, -NY, c('ff8a4a') if k > 0.3 else c('b06040'), 3)
    label(img, '뒤쪽 공기', 3, 80, c('9fb8d8'))
    label(img, '앞으로 바람', 3, 202, c('d8f2ff'))
    # 작은 그림: 앞에서 본 날개에서 어느 부분을 잘랐는지
    S = _static_front(st, 118, 92, 11)
    sub = img.copy()
    sub[S['shell']] = c('0a1430')
    draw_blades_sharp(sub, S, 11, (cx.cyc + cx.ph) * 2 * math.pi / 3)
    ring = np.abs(S['r'] - 8) < 0.6; sub[ring & (THR < 0.6)] = c('ffd84a')
    rimm = np.abs(S['r'] - 11.5) < 0.7; sub[rimm] = WIRE[3]
    mm = S['r'] < 12.2; img[mm] = sub[mm]

# =====================================================================
# 모터 단면
# =====================================================================
MC = (67, 140)
R_SO, R_SB, R_SI, R_R = 49, 43, 31, 29.2
N_SLOT = 12

def _static_motor(st):
    if 'motor' in st: return st['motor']
    dx = XX + 0.5 - MC[0]; dy = YY + 0.5 - MC[1]
    r = np.hypot(dx, dy); th = np.arctan2(dy, dx)
    lay = np.zeros((H, W, 3))
    shell = (r >= R_SO) & (r < R_SO + 3)
    lit = -(np.cos(th) * LX + np.sin(th) * LY)
    lay[shell] = PLAST[np.clip((0.5 + 0.3 * lit + (THR - 0.5) * 0.2) * 6, 0, 5).astype(int)][shell]
    core = (r >= R_SI) & (r < R_SO)
    sp = 2 * np.pi / N_SLOT
    fr = th / sp; sidx = np.round(fr).astype(int) % N_SLOT
    ang_d = np.abs(fr - np.round(fr)) * sp           # 홈 중심에서 각도
    slot = (r > R_SI + 1.2) & (r < R_SB) & (ang_d * r < 2.2 + (r - R_SI) * 0.22)
    mouth = (r >= R_SI) & (r <= R_SI + 1.6) & (ang_d * r < 0.9)
    v = np.clip(0.45 + 0.25 * lit * 0.5 + (THR - 0.5) * 0.25 + 0.08 * np.sin(r * 2.2), 0, 0.999)
    lay[core] = LAM[(v * len(LAM)).astype(int)][core]
    lay[core & (np.abs(r - R_SO + 0.5) < 0.6)] = LAM[0]
    # 철심을 고정하는 리벳 4개
    for a in (45, 135, 225, 315):
        ar = math.radians(a); m = np.hypot(dx - 46 * math.cos(ar) * 0.0 - 46 * math.cos(ar), dy - 46 * math.sin(ar)) < 1.6
        lay[m] = LAM[4]
    rot_area = r < R_R
    st['motor'] = dict(r=r, th=th, dx=dx, dy=dy, lay=lay, core=core | shell, slot=slot, mouth=mouth, sidx=sidx, rot_area=rot_area, lit=lit)
    return st['motor']

def draw_motor(img, cx, theta_f, rot, flash):
    S = _static_motor(cx.state)
    r, th = S['r'], S['th']
    img[S['core']] = S['lay'][S['core']]
    img[S['mouth']] = c('0a0e18')
    # 코일 전류: 주권선 cos, 보조권선(콘덴서) sin. 홈 각도 = 오른쪽 0°부터 시계 방향 30°씩
    Im, Ia = math.cos(theta_f), math.sin(theta_f)
    sl = S['slot']
    wire_tex = ((XX.astype(int) + YY.astype(int)) % 2 == 0)
    dots = ((XX.astype(int) % 2 == 0) & (YY.astype(int) % 2 == 0))
    centers = []
    for k in range(N_SLOT):
        a = k * 30
        if a in (330, 0, 30): cur = Im; ph = 'M'
        elif a in (150, 180, 210): cur = -Im; ph = 'M'
        elif a in (60, 90, 120): cur = Ia; ph = 'A'
        else: cur = -Ia; ph = 'A'
        m = sl & (S['sidx'] == k)
        g = abs(cur)
        base = np.clip(0.28 + 0.42 * g + 0.25 * g * flash + (THR - 0.5) * 0.3, 0, 0.999)
        col = COPPER[(base * len(COPPER)).astype(int)]
        img[m] = col[m]
        img[m & dots] = img[m & dots] * 0.7
        ar = math.radians(a); xc, yc = MC[0] + 37 * math.cos(ar), MC[1] + 37 * math.sin(ar)
        centers.append((xc, yc, cur, ph))
        if g > 0.35:
            glow = (np.abs(r - 37) < 9) & (np.abs(wrap(th - ar)) * r < 4.5) & ~sl & ~S['core']
            # 홈 둘레 빛(전류 세면)
            e = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
            img[e] = COPPER[5] if g > 0.7 else COPPER[4]
    # 전류 방향 기호: ⊗ 들어감, ⊙ 나옴
    for (xc, yc, cur, ph) in centers:
        if abs(cur) < 0.3: continue
        X, Y = int(round(xc)), int(round(yc))
        img[Y - 2:Y + 3, X - 2:X + 3] = c('fff4e0')
        img[Y - 2, X - 2] = img[Y - 2, X + 2] = img[Y + 2, X - 2] = img[Y + 2, X + 2] = COPPER[2]
        if cur > 0:
            for d in (-1, 0, 1): img[Y + d, X + d] = c('3a1a08'); img[Y + d, X - d] = c('3a1a08')
        else:
            img[Y, X] = c('3a1a08')
    # 극 색: 자기장이 고정자에서 나오는 쪽(N)=빨강, 들어가는 쪽(S)=파랑 (치아 끝)
    Bx, By = Ia, -Im                      # 주권선+ → 위로, 보조권선+ → 오른쪽
    tip = (r >= R_SI) & (r < R_SI + 2.2) & ~S['mouth'] & ~sl
    dot = -(np.cos(th) * Bx + np.sin(th) * By)       # 자기장이 안쪽으로 향하면 N
    nm = tip & (dot > 0.5); sm = tip & (dot < -0.5)
    img[nm] = img[nm] * 0.4 + c('ff4a3a') * 0.6
    img[sm] = img[sm] * 0.4 + c('4a8aff') * 0.6
    # 회전자: 얇은 철판 철심 + 알루미늄 막대 18개 + 축
    ra = S['rot_area']
    v = np.clip(0.4 + 0.3 * np.sqrt(np.clip(1 - (r / R_R) ** 2, 0, 1)) * 0.5 + 0.2 * (-(S['dx'] * LX + S['dy'] * LY)) / R_R * -1 * -1 + (THR - 0.5) * 0.22, 0, 0.999)
    img[ra] = LAM[(v * len(LAM)).astype(int)][ra]
    nb = 18
    for k in range(nb):
        a = rot + k * 2 * math.pi / nb
        bx, by = MC[0] + 25.5 * math.cos(a), MC[1] + 25.5 * math.sin(a)
        m = ell(bx, by, 1.6, 3.0, a) < 1
        # 막대에 유도 전류: 자기장과 직각인 곳에서 가장 셈
        fa = math.atan2(By, Bx)
        ind = abs(math.sin(a - fa))
        img[m] = ALU[2]
        hl = m & (THR < 0.4); img[hl] = ALU[3]
        if ind > 0.6:
            g = (ind - 0.6) / 0.4
            img[m] = img[m] * (1 - 0.6 * g) + c('ffb040') * 0.6 * g
    sh = r < 5.5
    img[sh] = WIRE[2]; img[sh & (S['dx'] + S['dy'] < -1)] = WIRE[4]; img[(r < 5.5) & (r > 4.6)] = WIRE[0]
    img[(np.abs(S['dx'] - 0) < 1) & (S['dy'] > -5.5) & (S['dy'] < -3)] = WIRE[0]
    outline(img, ra, c('0a0c12'))
    # 자기장 화살표(회전자를 가로지름)
    for s in np.linspace(-15, 15, 31):
        X = int(round(MC[0] + Bx * s)); Y = int(round(MC[1] + By * s))
        if (X - MC[0]) ** 2 + (Y - MC[1]) ** 2 > 36:
            img[Y, X] = img[Y, X] * 0.3 + c('ffe86a') * 0.7
    chevron(img, MC[0] + Bx * 16, MC[1] + By * 16, Bx, By, c('ffe86a'), 4)
    # 콘덴서(보조권선에 연결)
    box_shade(img, 106, 79, 131, 89, PLAST[0:4])
    img[81:88, 109] = c('20242e'); text(img, 'µF', 113, 79, c('eceff4'), shadow=False)
    for (x0, y0, x1, y1) in ((110, 89, 104, 100), (126, 89, 112, 104)):
        for s in np.linspace(0, 1, 30):
            X = int(x0 + (x1 - x0) * s); Y = int(y0 + (y1 - y0) * s); img[Y, X] = c('d03a2a') if x0 == 110 else c('202020')
    # 아래: 농형 회전자(철심 빼고 본 옆모습) — 알루미늄 막대 + 양쪽 끝 고리
    yc, rr_ = 203, 8.5
    tube(img, [(40, yc), (124, yc)], 1.4, WIRE)
    for k in range(nb):
        a = rot + k * 2 * math.pi / nb
        z = math.cos(a); yb = yc + rr_ * math.sin(a)
        if z < 0:
            img[int(round(yb)), 54:110] = ALU[0]
    for x0 in (52, 108):
        m = ell(x0, yc, 2.6, rr_ + 1.5) < 1; img[m] = ALU[1]; img[m & (XX < x0)] = ALU[2]; outline(img, m, c('0a0c12'))
    for k in range(nb):
        a = rot + k * 2 * math.pi / nb
        z = math.cos(a); yb = yc + rr_ * math.sin(a)
        if z >= 0:
            Y = int(round(yb)); img[Y, 54:107] = ALU[3] if z > 0.6 else ALU[2]
            if Y + 1 < 214: img[Y + 1, 54:107] = img[Y + 1, 54:107] * 0.6

# =====================================================================
# 고개 돌리기(위에서 본 모습): 웜 → 웜휠(크랭크와 같은 축) → 연결봉 → 기둥에 고정된 점
# =====================================================================
PV = np.array([67.0, 188.0])         # 고개가 도는 축(기둥 꼭대기)
ANCH = np.array([67.0, 202.0])       # 연결봉이 붙은 기둥 고정점
O_H = (-2.0, 8.0)                    # 크랭크 축(웜휠 축) 위치(머리 기준 f, s)
CR, LINK = 5.0, 14.0                 # 크랭크 반지름, 연결봉 길이
N_TEETH = 16

def hpos(f, s, phi):
    return PV + f * np.array([math.sin(phi), -math.cos(phi)]) + s * np.array([math.cos(phi), math.sin(phi)])

def crank_pin(phi, psi):
    return hpos(O_H[0] + CR * math.sin(psi), O_H[1] + CR * math.cos(psi), phi)

def _phi_table():
    psis = np.linspace(0, 2 * math.pi, 721); out = []; ph = 0.0
    for psi in psis:
        for _ in range(40):
            g = lambda p: np.linalg.norm(crank_pin(p, psi) - ANCH) - LINK
            d = (g(ph + 1e-5) - g(ph - 1e-5)) / 2e-5
            if abs(d) < 1e-9: break
            step = g(ph) / d; ph -= max(-0.2, min(0.2, step))
        out.append(ph)
    return psis, np.array(out)

def head_frame(phi):
    dx = XX + 0.5 - PV[0]; dy = YY + 0.5 - PV[1]
    f = dx * math.sin(phi) - dy * math.cos(phi); s = dx * math.cos(phi) + dy * math.sin(phi)
    return f, s

def draw_swing(img, cx):
    st = cx.state
    if 'phi_tab' not in st: st['phi_tab'] = _phi_table()
    psis, phs = st['phi_tab']
    psi0 = st.setdefault('psi0', float(psis[np.argmin(np.abs(phs - 0.0) + (np.gradient(phs) < 0) * 9)]))
    psi = psi0 + 2 * math.pi * cx.u / (8 * cx.beat)       # 2마디에 크랭크 한 바퀴 = 고개 한 번 왕복
    phi = float(np.interp(psi % (2 * math.pi), psis, phs)); st['psi'] = psi
    dphi = float(np.interp((psi + 0.01) % (2 * math.pi), psis, phs)) - phi
    f, s = head_frame(phi)
    # 바람: 머리 방향으로 날아감
    Fv = np.array([math.sin(phi), -math.cos(phi)])
    P = st.get('sw_p')
    rng = st.setdefault('rng', np.random.default_rng(7))
    if P is None:
        P = [[rng.uniform(0, 1), rng.uniform(-1, 1), None] for _ in range(36)]; st['sw_p'] = P
    for p in P:
        if p[2] is None:
            base = hpos(54, p[1] * 40, phi); p[2] = (base, Fv.copy())
        base, dv = p[2]
        p[0] += 1 / 30 * 0.9
        if p[0] > 1: p[0] = 0; p[1] = rng.uniform(-1, 1); p[2] = None; continue
        d = 4 + p[0] * 70
        for j in range(4):
            X = int(base[0] + dv[0] * (d - j)); Y = int(base[1] + dv[1] * (d - j))
            if 0 <= X < W and 77 <= Y < 214:
                k = 0.55 * (1 - p[0]) * (1 - j / 4); img[Y, X] = img[Y, X] * (1 - k) + AIR * k
    for j in range(3):
        d = 64 + ((cx.t * 40 + j * 14) % 42)
        q = hpos(d, (j - 1) * 22, phi)
        if 78 < q[1] < 212 and 2 < q[0] < W - 3: chevron(img, q[0], q[1], Fv[0], Fv[1], c('9fe0ff'), 3)
    # 기둥 꼭대기 받침(고정)
    m = np.hypot(XX + 0.5 - PV[0], YY + 0.5 - PV[1] - 6) < 9
    img[m] = PLAST[1]; img[m & (THR < 0.4)] = PLAST[2]; outline(img, m, c('20242e'))
    am = np.hypot(XX + 0.5 - ANCH[0], YY + 0.5 - ANCH[1]) < 3; img[am] = WIRE[3]; outline(img, am, c('20242e'))
    # 뒤 안전망 + 날개(위에서 보면 얇은 띠) + 앞 안전망(볼록)
    gs = 48.0
    cage = (np.abs(s) < gs) & (f > 30 - 6 * np.sqrt(np.clip(1 - (s / gs) ** 2, 0, 1))) & (f < 32 + 13 * np.sqrt(np.clip(1 - (s / gs) ** 2, 0, 1)))
    img[cage] = img[cage] * 0.7 + c('1a2440') * 0.3
    bl = (np.abs(s) < 44) & (np.abs(f - 33) < 1.6)
    img[bl & (THR < 0.75)] = BLADE[4]; img[bl & (THR < 0.3)] = BLADE[6]
    sx = np.clip(s / gs, -1, 1)
    front_edge = np.abs(f - (32 + 13 * np.sqrt(np.clip(1 - sx ** 2, 0, 1)))) < 0.7
    back_edge = np.abs(f - (30 - 6 * np.sqrt(np.clip(1 - sx ** 2, 0, 1)))) < 0.6
    img[(front_edge | back_edge) & (np.abs(s) < gs)] = WIRE[3]
    for k in range(-5, 6):
        s0 = k * 8.5
        wire = (np.abs(s - s0) < 0.55) & cage & (f > 31)
        img[wire & (THR < 0.8)] = WIRE[2]
    rim = (np.abs(f - 31) < 1.2) & (np.abs(s) < gs + 2)
    img[rim] = PLAST[3]; img[rim & (f > 31.3)] = PLAST[1]
    # 모터 몸통(둥근 원통, 축 방향 = 앞)
    mot = (f > 8) & (f < 29) & (np.abs(s) < 16 - np.clip(8 - f, 0, 99) * 0 - np.clip(f - 25, 0, 99) * 1.5)
    cyl_shade(img, mot, s * (1 if math.cos(phi) > 0 else 1), 16, PLAST[1:6])
    vent = mot & (np.abs(f - 15) < 4) & ((np.round(s).astype(int) % 3) == 0) & (np.abs(s) < 11)
    img[vent] = PLAST[0]
    outline(img, mot, c('20242e'))
    # 기어박스(뚜껑을 떼어 낸 모습)
    gb = (f > -12) & (f < 9) & (np.abs(s) < 13)
    cyl_shade(img, gb, s, 13, PLAST[1:6]); outline(img, gb, c('20242e'))
    inner = (f > -9) & (f < 7) & (np.abs(s) < 10.5)
    img[inner] = c('1a1c24')
    # 웜(모터 축 끝 나사): 축 방향 f를 따라 나사산이 흘러감
    worm_rot = cx.u / (cx.beat / 2) * 2 * math.pi            # 이 하나 지날 때 웜 한 바퀴
    wm = inner & (np.abs(s + 1) < 2.6)
    thread = np.sin((f * 1.4 + s * 0.9) - worm_rot) > 0.2
    img[wm] = WIRE[1]; img[wm & thread] = WIRE[3]
    # 웜휠(크랭크와 같은 축)
    O = hpos(O_H[0], O_H[1], phi)
    rw = np.hypot(XX + 0.5 - O[0], YY + 0.5 - O[1]); aw = np.arctan2(YY + 0.5 - O[1], XX + 0.5 - O[0])
    gear_a = -psi - phi
    teeth = rw < 4.2 + 0.9 * (np.cos((aw - gear_a) * N_TEETH) > 0)
    img[teeth & inner] = COPPER[3]; img[teeth & inner & (rw < 2)] = COPPER[1]
    # 크랭크(웜휠 아래, 투시로 보여 줌) + 연결봉
    C = crank_pin(phi, psi)
    tube(img, [tuple(O), tuple(C)], 1.6, METAL)
    tube(img, [tuple(C), tuple(ANCH)], 1.5, c('e0c060')[None, :] * np.array([[0.35], [0.55], [0.75], [0.9], [1.0], [1.0]]))
    for pt in (O, C):
        m = np.hypot(XX + 0.5 - pt[0], YY + 0.5 - pt[1]) < 1.8; img[m] = WIRE[4]
    # 고개 회전 화살표
    if abs(dphi) > 1e-4:
        side = 1 if dphi > 0 else -1
        a = phi + side * 0.55
        tip = hpos(56, side * 34, phi)
        chevron(img, tip[0], tip[1], math.cos(phi) * side, math.sin(phi) * side, c('ffd84a'), 3)
    # 확대 원: 웜이 웜휠을 한 이씩 민다
    ix, iy, ir = 34, 104, 24
    circ = np.hypot(XX + 0.5 - ix, YY + 0.5 - iy)
    zm = circ < ir
    img[zm] = c('0c1226')
    # 웜(가로) — 나사산이 오른쪽으로 흐름
    wy = iy - 9
    wmask = zm & (np.abs(YY + 0.5 - wy) < 5)
    tf = np.sin((XX + 0.5) * 0.85 - (YY + 0.5 - wy) * 0.5 - worm_rot) > 0.1
    rel = (YY + 0.5 - wy) / 5
    v = np.clip(0.35 + 0.5 * np.sqrt(np.clip(1 - rel ** 2, 0, 1)) - 0.2 * rel + (THR - 0.5) * 0.2, 0, 0.999)
    img[wmask] = WIRE[(v * 5).astype(int)][wmask]
    img[wmask & ~tf] = img[wmask & ~tf] * 0.55
    # 웜휠 — 이 16개, 반 박마다 한 이
    gx, gy, gr = ix, iy + 9, 13
    rg = np.hypot(XX + 0.5 - gx, YY + 0.5 - gy); ag = np.arctan2(YY + 0.5 - gy, XX + 0.5 - gx)
    ga = psi * 1.0
    tooth = (np.cos((ag + ga) * N_TEETH) > 0.05)
    gm = zm & ((rg < gr - 2) | ((rg < gr + 1) & tooth))
    vv = np.clip(0.4 + 0.3 * (-(np.cos(ag) * LX + np.sin(ag) * LY)) * (rg / gr) + (THR - 0.5) * 0.2, 0, 0.999)
    img[gm] = COPPER[(vv * 6).astype(int)][gm]
    img[zm & (rg < 3)] = WIRE[3]
    # 박에 맞춰 맞물린 이 반짝
    fl = math.exp(-((cx.u % (cx.beat / 2)) / 0.1))
    mesh = zm & (np.hypot(XX + 0.5 - gx, YY + 0.5 - (gy - gr)) < 3) & gm
    img[mesh] = img[mesh] * (1 - fl) + COPPER[5] * fl
    ring = (circ >= ir) & (circ < ir + 1.5); img[ring] = WIRE[3]
    outl = (circ >= ir + 1.5) & (circ < ir + 2.3); img[outl] = c('0a0c12')
    # 확대 원과 기어박스를 잇는 선
    O2 = hpos(-1, 0, phi)
    for s_ in np.linspace(0, 1, 40):
        X = int(ix + 17 + (O2[0] - ix - 17) * s_); Y = int(iy + 17 + (O2[1] - iy - 17) * s_)
        if 0 <= X < W and 0 <= Y < H and (int(s_ * 40) % 3 != 0) and np.hypot(X - ix, Y - iy) > ir + 2: img[Y, X] = c('6a7290')
    return phi

def leader(img, a, b, col):
    n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1]))) + 1
    for i in range(0, n, 2):
        X = int(a[0] + (b[0] - a[0]) * i / n); Y = int(a[1] + (b[1] - a[1]) * i / n)
        if 0 <= X < W and 77 <= Y < 214: img[Y, X] = col

# =====================================================================
def draw(img, cx):
    sid = cx.seg['id']; st = cx.state
    rot = (cx.cyc + cx.ph) * 2 * math.pi / 3
    if st.get('si') != cx.si:
        st['from'] = st.get('last'); st['si'] = cx.si
    if sid == 'real':
        draw_front(img, cx, 67, 122, 40, 0, blur=True, stand=True)
        wind_particles(img, cx, 'wp_real', 67, 122, 40, speed=2.4, swirl=1.0, n=44,
                       puff=cx.beat_since < 1 / 30 + 1e-6)
        leader(img, (110, 88), (97, 93), c('dfe6f0')); label(img, '안전망', 98, 80, c('dfe6f0'))
        leader(img, (22, 118), (42, 118), c('a8dcfa')); label(img, '날개', 4, 112, c('a8dcfa'))
    elif sid == 'blades':
        flash = []
        for k in range(3):
            a = (-math.pi / 2 + rot + k * 2 * math.pi / 3) % (2 * math.pi)
            flash.append(max(0.0, 1 - abs(wrap(a + math.pi / 2)) / 0.5) * math.exp(-cx.beat_since / 0.25))
        draw_front(img, cx, 67, 144, 57, rot, flash=flash)
        wind_particles(img, cx, 'wp_bl', 67, 144, 57, speed=0.55, swirl=0.5, n=34,
                       puff=cx.beat_since < 1 / 30 + 1e-6)
        for k in range(6):
            a = -math.pi / 2 + rot + k * math.pi / 3 + 0.5
            x, y = 67 + 63.5 * math.cos(a), 144 + 63.5 * math.sin(a)
            if 78 < y < 212: chevron(img, x, y, -math.sin(a), math.cos(a), c('ffffff'), 3)
        if cx.u < 4 * cx.beat:
            leader(img, (14, 88), (40, 118), c('a8dcfa')); label(img, '날개', 4, 80, c('a8dcfa'))
            leader(img, (114, 88), (108, 102), c('dfe6f0')); label(img, '안전망', 98, 80, c('dfe6f0'))
        else:
            leader(img, (16, 88), (58, 136), c('a8dcfa')); label(img, '스피너', 4, 80, c('a8dcfa'))
            leader(img, (118, 88), (72, 141), c('dfe6f0')); label(img, '배지', 110, 80, c('dfe6f0'))
    elif sid == 'side':
        draw_side(img, cx)
    elif sid == 'motor':
        zt = 0.9                                    # 처음: 날개 가운데로 확대 → 모터 단면
        theta_f = 2 * math.pi * (cx.u / (4 * cx.beat))
        fl = math.exp(-cx.beat_since / 0.15)
        mot = img.copy(); draw_motor(mot, cx, theta_f, theta_f * 0.9, fl)
        if cx.u < zt:
            fr = img.copy(); draw_front(fr, cx, 67, 144, 57, rot)
            z = 1 + 1.3 * smooth(cx.u / zt)
            fz = zoom(fr, 67, 144, z)
            k = smooth((cx.u - zt * 0.25) / (zt * 0.5))
            out = dissolve(fz, mot, k); img[76:216] = out[76:216]
            label(img, '모터', 4, 80, c('f4b46c'))
        else:
            img[76:216] = mot[76:216]
            if cx.u < 4 * cx.beat:
                leader(img, (14, 94), (35, 121), c('f4b46c')); label(img, '코일', 4, 86, c('f4b46c'))
            else:
                leader(img, (16, 94), (24, 132), c('c8ced8')); label(img, '고정자', 4, 86, c('c8ced8'))
            leader(img, (20, 192), (34, 166), c('c8ced8')); label(img, '회전자', 4, 196, c('c8ced8'))
            label(img, '콘덴서', 98, 92, c('eceff4'))
    elif sid == 'swing':
        st['phi'] = draw_swing(img, cx)
        phi = st.get('phi', 0.0)
        label(img, '웜기어', 4, 80, c('f4b46c'))
        C = crank_pin(phi, st.get('psi', 0.0))
        leader(img, (100, 200), C, c('e0c060')); label(img, '크랭크', 100, 196, c('e0c060'))
        leader(img, (34, 205), (ANCH[0] - 2, ANCH[1]), c('cfd4de')); label(img, '연결봉', 4, 202, c('cfd4de'))
    # 구간이 바뀔 때 디더로 녹아듦(모터는 자체 확대 전환)
    if st.get('from') is not None and cx.u < 0.25 and sid not in ('motor', 'real'):
        out = dissolve(st['from'], img, smooth(cx.u / 0.25)); img[76:216] = out[76:216]
    st['last'] = img.copy()
