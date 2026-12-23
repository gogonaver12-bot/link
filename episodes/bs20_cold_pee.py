"""#20 추우면 오줌이 마려운 이유(한랭 이뇨) — 장면 모듈.
과학: 추우면 교감신경이 손발·피부 혈관을 조여(혈관 수축) 열 손실을 줄이고, 그쪽 피가 몸 중심(몸통)으로 옮겨감 →
중심 혈액량 증가 → 심장(심방)·큰 혈관(대동맥궁·경동맥)의 압력·늘어남 센서가 감지 → 몸은 물이 남는다고 판단 →
소변을 붙잡는 호르몬(바소프레신/ADH) 분비가 줄어드는 경로가 제안됨(ANP 변화도) → 콩팥이 물을 덜 재흡수 → 방광이 빨리 참.
어떤 호르몬이 주역인지는 실험마다 엇갈림(바소프레신 고정해도 이뇨, 사람 실험에선 ANP·유로딜라틴 증가) → 아직 연구 중.
장기는 깨끗한 반짝 일러스트로만(신체 노출 없음).
"""
import math, numpy as np
from bsx import *
from bsx import _box
from _kitE import *

ICE = C('#bfe6ff'); CYAN = C('#6fd6ff'); WARM = C('#ff8a3d'); BLOODC = C('#d8323a'); URINE = C('#f6c93a')


def cold_bg(cv, t, glow='#4a7ab0', xy=(0.5, 0.4)):
    bgx(cv, '#10233a', '#040a14', glow=glow, glow_xy=xy, glow_r=0.8)


# ---------------------------------------------------------------- 눈사람처럼 귀여운 캐릭터
def snow_buddy(cv, x, y, s, t, shiver=1.0, urge=0.0, mood='worry', knees=1.0):
    """둥근 반짝 캐릭터(모자·목도리), 덜덜 떨며 다리를 꼬고 있음. (x,y)=몸 중심."""
    jx = shiver * s * 0.04 * math.sin(t * 55); jy = shiver * s * 0.02 * math.sin(t * 47)
    x += jx; y += jy
    for sg in (-1, 1):   # 다리(안으로 모음)
        wig = knees * 0.12 * math.sin(t * 9 + sg)
        capsules(cv, [(x + sg * s * 0.32, y + s * 0.7, x - sg * s * (0.02 + wig) , y + s * 1.25, s * 0.2, s * 0.17)], C('#4a5a8a'), k=s * 0.05, spec=0.5, rim=0.4)
        ell(cv, x - sg * s * (0.08 + wig), y + s * 1.33, s * 0.24, s * 0.12, C('#2a2a3a'), 1, 0, 0.6, 0.3)
    sphere(cv, x, y, s, C('#ffcf9a'), 1, 0.55, 0.45, None, 0.4, squash=0.95)      # 몸(둥근 얼굴 겸 몸)
    # 귀여운 겨울 옷(아래 반) — 파란 패딩
    B = _box(cv, x - s, y - s, x + s, y + s)
    if B:
        yy, xx = grid(B); d = np.hypot(xx - x, (yy - y) / 0.95) / s; dz = np.sqrt(np.clip(1 - d * d, 0, 1))
        coat = (d < 0.995) & (yy > y + s * 0.28 + s * 0.04 * np.sin((xx - x) / s * 6))
        cc = C('#3f7ae0') * (0.5 + 0.65 * dz[..., None]) + 0.25 * dz[..., None] ** 20
        m = (coat * np.clip((0.995 - d) * s, 0, 1))[..., None]
        cv[B[1]:B[3], B[0]:B[2]] = cv[B[1]:B[3], B[0]:B[2]] * (1 - m) + cc * m
    # 목도리
    sc = [(x - s * 0.9, y + s * 0.24), (x - s * 0.3, y + s * 0.36), (x + s * 0.3, y + s * 0.36), (x + s * 0.9, y + s * 0.22)]
    tube(cv, sc, s * 0.13, C('#e5483f'), spec=0.5, rim=0.4)
    tube(cv, [(x + s * 0.45, y + s * 0.38), (x + s * 0.55 + s * 0.08 * math.sin(t * 6), y + s * 0.85)], s * 0.11, C('#e5483f'), spec=0.5)
    # 털모자
    B = _box(cv, x - s, y - s * 1.2, x + s, y - s * 0.2)
    if B:
        yy, xx = grid(B); d = np.hypot(xx - x, (yy - y) / 0.95) / s
        hat = (d < 1.02) & (yy < y - s * 0.45)
        dz = np.sqrt(np.clip(1 - d * d, 0, 1)); hc = C('#f2f6ff') * (0.55 + 0.5 * dz[..., None]) * (0.9 + 0.1 * np.sin((xx - x) / s * 30))[..., None]
        m = (hat * np.clip((1.02 - d) * s, 0, 1))[..., None]
        cv[B[1]:B[3], B[0]:B[2]] = cv[B[1]:B[3], B[0]:B[2]] * (1 - m) + hc * m
    tube(cv, [(x - s * 0.88, y - s * 0.45), (x + s * 0.88, y - s * 0.45)], s * 0.1, C('#5ab0f0'), spec=0.6)
    sphere(cv, x + s * 0.05, y - s * 1.08, s * 0.2, C('#ffffff'), 1, 0.6, 0.5)
    face(cv, x, y - s * 0.08, s * 0.28, t, mood=mood, blush=1.0)
    # 이 딱딱(입김)
    for j in range(2):
        ph = (t * 0.8 + j / 2) % 1
        glow_dot(cv, x + s * 0.55 + ph * s * 0.6, y + s * 0.05 - ph * s * 0.3, s * (0.08 + 0.12 * ph), C('#ffffff'), 0.35 * (1 - ph))
    if urge > 0:   # 배 아래 작은 방울 아이콘(깔끔하게)
        bx, by = x, y + s * 0.62
        rings(cv, bx, by, t, C('#ffd24a'), n=3, rate=1.4, r0=s * 0.12, maxr=s * 0.55, w=3, k=0.8 * urge)
        sweat(cv, bx, by + s * 0.05, s * 0.13, a=urge)


# ---------------------------------------------------------------- 혈관(가로 단면 관)
def hvessel(cv, cam, y_w, x0_w, x1_w, rfn, t, flow=1.0, col=BLOODC, cut=True, rbc_speed=90, seed=1):
    """가로로 지나는 동맥(반쯤 잘라 본 모습). rfn(x_world 배열)->반지름."""
    H, W = cv.shape[:2]; X = np.arange(W, dtype=np.float32)
    xw = (X - W / 2) / cam.z + cam.cx; valid = (xw >= x0_w) & (xw <= x1_w)
    R = rfn(xw) * cam.z; yc = H / 2 + (y_w - cam.cy) * cam.z
    Rmax = float(R[valid].max()) if valid.any() else 0
    if Rmax <= 0: return
    y0 = int(max(0, yc - Rmax * 1.25 - 2)); y1 = int(min(H, yc + Rmax * 1.25 + 2))
    yy = np.arange(y0, y1, dtype=np.float32)[:, None]
    wall = R * 1.22
    s = (yy - yc) / wall[None, :]; m = np.clip((1 - np.abs(s)) * wall[None, :] * 0.9, 0, 1) * valid[None, :]
    sc = np.clip(s, -1, 1); n = np.stack([np.zeros_like(sc), sc, np.sqrt(1 - sc * sc)], -1)
    c = shade(n, C('#e86a6a'), 0.6, 26, 0.32, 0.4, None, 0.3)
    mm = m[..., None]; v = cv[y0:y1]; v[:] = v * (1 - mm) + c * mm
    if cut:   # 앞쪽 벽을 잘라 속(혈관 속)이 보임
        s2 = (yy - yc) / R[None, :]; m2 = np.clip((1 - np.abs(s2)) * R[None, :] * 0.9, 0, 1) * valid[None, :]
        sc2 = np.clip(s2, -1, 1); n2 = np.stack([np.zeros_like(sc2), -sc2, np.sqrt(1 - sc2 * sc2)], -1)
        c2 = shade(n2, C('#5a121c'), 0.25, 20, 0.35, 0.1, None, 0.4)
        mm2 = (m2 * 0.95)[..., None]; v[:] = v * (1 - mm2) + c2 * mm2
    # 적혈구
    Rr = np.random.default_rng(seed)
    for i in range(26):
        xw_i = x0_w + (Rr.uniform(0, x1_w - x0_w) + t * rbc_speed * flow) % (x1_w - x0_w)
        r_here = float(rfn(np.array([xw_i]))[0])
        f = Rr.uniform(-0.6, 0.6)
        px, py = cam.p(xw_i, y_w + f * r_here)
        rr = cam.s(min(9.0, r_here * 0.42))
        if rr > 1: ell(cv, px, py, rr, rr * 0.62, col, 1, Rr.uniform(0, 3) + t, 0.6, 0.4, 0.3)


def muscle_rings(cv, cam, y_w, xs_w, rfn, squeeze, t):
    for xw_i in xs_w:
        r = float(rfn(np.array([xw_i]))[0]) * 1.3
        a_ = cam.p(xw_i, y_w - r); b_ = cam.p(xw_i, y_w + r)
        tube(cv, [a_, b_], cam.s(5.5), C('#ffb070') * (0.8 + 0.4 * squeeze), a=0.85, spec=0.8)
        glow_dot(cv, *cam.p(xw_i, y_w - r), cam.s(8), C('#ffb070'), 0.5 * squeeze)


# ---------------------------------------------------------------- 장면
def cold_wind_bladder(c):
    """훅: 눈보라 속 캐릭터가 덜덜 떨며 다리를 꼬고, 배 아래 노란 신호가 깜빡(아래 2/3)."""
    cv = c.cv; t = c.t; u = c.u
    cold_bg(cv, t, xy=(0.5, 0.55))
    cam = cam_push(cv, u, 1.0, 1.14, cx=(0, 0), cy=(60, 70), rot=(-0.02, 0.02))
    panel(cv, -20, int(cam.p(0, 205)[1]), 740, 560, 6, '#e8f2ff', '#9ab8d8', bevel=0.2, gloss=0.3)
    snow_buddy(cv, *cam.p(0, 62), cam.s(118), t, shiver=1.0, urge=0.6 + 0.4 * math.sin(t * 6) ** 2)
    wind_streaks(cv, t, n=12, a=0.4)
    snow(cv, t, n=55, a=0.85, wind=140, big=8)
    glossy_text(cv, '!', *cam.p(130, -40 + 6 * math.sin(t * 8)), cam.s(70), C('#ffd24a'), a=min(1, u * 4))
    bloom(cv, 0.82, 9, 0.4); fin(cv, c.rng, vig=0.35)


def label_cold_diuresis(c):
    """콩팥 둘과 방광이 반짝이고 옆에서 눈꽃 결정이 자라남 + 이름표 '한랭 이뇨'."""
    cv = c.cv; t = c.t; u = c.u
    cold_bg(cv, t, glow='#5a8ac0')
    cam = cam_push(cv, u, 0.92, 1.04, cx=(20, -10), cy=(-10, -20), rot=(0.03, -0.02))
    for sg in (-1, 1):
        kidney(cv, cam, sg * 110, -60, 0.95, t, mirror=-sg, flow=1.0)
    bladder(cv, cam, 0, 175, 0.75, t, level=0.45 + 0.1 * math.sin(t * 2))
    ink = Ink(cv)
    g = eout(min(1, u * 1.4))
    for i, (sx, sy, sr) in enumerate(((-250, -150, 60), (255, 40, 48), (240, -170, 30))):
        snowflake(ink, *cam.p(sx, sy), cam.s(sr) * g, t * 0.4 + i, (0.85, 0.95, 1.0), 0.95, cam.s(4))
    ink.add(3, 0.8); ink.over()
    if u > 0.12: label(cv, '한랭 이뇨', *cam.p(0, -205), size=34, box=(0.15, 0.4, 0.75))
    bloom(cv, 0.8, 10, 0.5); fin(cv, c.rng)


def body_heat_map(c):
    """열화상처럼: 추워질수록 손발은 파랗게 식고 몸통·머리는 주황으로 열을 지킴."""
    cv = c.cv; t = c.t; u = c.u
    bgx(cv, '#0a1426', '#02050c', glow='#1a3a6a', glow_xy=(0.5, 0.45), glow_r=0.8)
    cam = cam_push(cv, u, 0.86, 0.95, cx=(0, 0), cy=(-20, -40))
    cold = 0.1 + 0.85 * ease(min(1, u * 1.2))
    sh = 0.02 * math.sin(t * 40) * cold
    mannequin(cv, cam, t, colfn=heat_colfn(cam, cold), arms=sh * 10)
    glow_dot(cv, *cam.p(0, -80), cam.s(120), WARM, 0.25 + 0.1 * math.sin(t * 3))
    snow(cv, t, n=30, a=0.6, wind=60, big=4)
    # 온도 막대
    x0, y0 = 640, 70; panel(cv, x0 - 14, y0, x0 + 14, 470, 14, '#1e2a3a', '#0c1220', a=0.9)
    B = _box(cv, x0 - 8, y0 + 8, x0 + 8, 462)
    if B:
        yy, xx = grid(B); f = (yy - y0) / 400
        col = C('#ff3b2a')[None, None] * (1 - f[..., None]) + C('#2a3bd6')[None, None] * f[..., None]
        cv[B[1]:B[3], B[0]:B[2]] = cv[B[1]:B[3], B[0]:B[2]] * 0.2 + col * 0.8
    if u > 0.2: label(cv, '열', *cam.p(0, -80), size=34, box=(0.85, 0.35, 0.1))
    bloom(cv, 0.8, 10, 0.5); fin(cv, c.rng)


def skin_vessel_constrict(c):
    """피부 단면: 차가운 겉피부 아래 동맥을 감싼 근육 고리가 꽉 조여 관이 가늘어지고 피 흐름이 느려짐."""
    cv = c.cv; t = c.t; u = c.u
    bgx(cv, '#3a1a20', '#120608', glow='#7a3a3a', glow_xy=(0.5, 0.6), glow_r=0.9)
    cam = cam_push(cv, u, 1.05, 1.18, cx=(-40, 40), cy=(30, 30))
    # 피부층(위) — 차가운 서리
    layer(cv, lambda x: 70 + 6 * np.sin(x * 0.03 + 1), '#f4c2b0', '#d98a7a', thick=70, spec=0.35)
    layer(cv, lambda x: 140 + 5 * np.sin(x * 0.02), '#c96a64', '#8a3a3a', thick=420, spec=0.15)
    cv[:70] = cv[:70] * 0.6 + C('#9fd8ff') * 0.15
    snow(cv, t, n=16, a=0.7, wind=50, area=(0, 0, 720, 70), big=3)
    for k in range(5):
        sparkle(cv, 60 + k * 150 + 20 * math.sin(t + k), 72 + 4 * math.sin(t * 3 + k), 10, C('#e8f8ff'), 0.6)
    sq = ease(min(1, u * 1.3))
    xs = [-160, -60, 40, 140, 240]
    def rfn(x):
        base = 46.0
        q = np.zeros_like(np.asarray(x, float))
        for xi in xs: q = q + np.exp(-((np.asarray(x, float) - xi) / 55) ** 2)
        return base * (1 - 0.5 * sq * np.clip(q, 0, 1)) + 0 * np.asarray(x, float)
    hvessel(cv, cam, 80, -420, 420, rfn, t, flow=1 - 0.75 * sq)
    muscle_rings(cv, cam, 80, xs, rfn, sq, t)
    if u > 0.2: label(cv, '혈관', *cam.p(-60, -10), size=32, box=(0.75, 0.25, 0.2))
    if u > 0.35:
        for xi in (-110, 90):
            p0 = cam.p(xi, 80 - 95); p1 = cam.p(xi, 80 - 55)
            arrow(cv, *p0, *p1, col=(1, 0.85, 0.3), w=6)
            p0 = cam.p(xi, 80 + 95); p1 = cam.p(xi, 80 + 55)
            arrow(cv, *p0, *p1, col=(1, 0.85, 0.3), w=6)
    bloom(cv, 0.82, 9, 0.45); fin(cv, c.rng)


LIMB_PATHS = [((-105, 40), (-95, -60), (-40, -130)), ((105, 40), (95, -60), (40, -130)), ((-38, 255), (-32, 130), (-15, 20)), ((38, 255), (32, 130), (15, 20))]


def blood_shift_core(c):
    """유리 몸: 손발 혈관 속 피(빨간 구슬)가 몸통 한가운데로 몰려가고 몸통 혈관이 빨갛게 차오름."""
    cv = c.cv; t = c.t; u = c.u
    bgx(cv, '#0c1a2c', '#03070c', glow='#3a2030', glow_xy=(0.5, 0.45), glow_r=0.8)
    cam = cam_push(cv, u, 0.98, 0.9, cx=(0, 0), cy=(-40, -20))
    mannequin(cv, cam, t, col='#9fd8ff', a=0.25, spec=0.9)
    g = ease(min(1, u * 1.3))
    glow_dot(cv, *cam.p(0, -80), cam.s(110), C('#ff4a3a'), 0.15 + 0.35 * g)
    core = [cam.p(x_, y_) for x_, y_ in bez((0, -190), (8, -80), (0, 20), 20)]
    tube(cv, core, cam.s(10 + 6 * g), BLOODC, a=0.85, spec=0.7)
    for (p0, p1, p2) in LIMB_PATHS:
        pts = [cam.p(x_, y_) for x_, y_ in bez(p0, p1, p2, 18)]
        tube(cv, pts, cam.s(6 - 3 * g), C('#c84a5a') * (1 - 0.4 * g) + C('#4a6ad8') * 0.4 * g, a=0.7, spec=0.6)
        for j in range(5):
            ph = (j / 5 + t * 0.7) % 1; k = int(ph * (len(pts) - 1)); x, y = pts[k]
            ell(cv, x, y, cam.s(6), cam.s(4), C('#ff4a4a'), 1, 0.5 + t, 0.6, 0.3)
    R = np.random.default_rng(3)
    for i in range(int(6 + 14 * g)):
        k = R.integers(0, len(core)); x, y = core[k]
        ell(cv, x + cam.s(R.uniform(-6, 6)), y + cam.s(8) * math.sin(t * 4 + i), cam.s(6), cam.s(4), C('#ff5a5a'), 1, t + i, 0.6, 0.3)
    if u > 0.3: label(cv, '몸 중심', *cam.p(150, -110), size=32, box=(0.75, 0.2, 0.2))
    snow(cv, t, n=18, a=0.5, wind=40, big=2)
    bloom(cv, 0.8, 10, 0.5); fin(cv, c.rng)


def heart_volume_up(c):
    """심장 가까이: 들어오는 피가 늘며 심장이 더 부풀어 뛰고 옆 혈액량 막대가 차오름."""
    cv = c.cv; t = c.t; u = c.u
    bgx(cv, '#1e0c14', '#070306', glow='#7a2030', glow_xy=(0.45, 0.45), glow_r=0.8)
    bokeh(cv, 91, 8, c.T, C('#ff9a9a'), 0.06)
    cam = cam_push(cv, u, 0.92, 1.04, cx=(10, 20), cy=(-40, -45))
    g = ease(min(1, u * 1.3))
    heart(cv, cam, -40, 20, 1.15, t, beat=1.0 + 0.5 * g, fill=g, glow=g)
    vc = [cam.p(-103, -280 + k * 20) for k in range(8)]
    for j in range(int(3 + 6 * g)):
        ph = (j / 9 + t * 0.9) % 1; y = cam.p(0, -330 + ph * 220)[1]
        ell(cv, cam.p(-103, 0)[0] + cam.s(4) * math.sin(j), y, cam.s(7), cam.s(4.5), C('#ff5a6a'), 1, t + j, 0.6, 0.3)
    mx, my = cam.p(210, 140)
    panel(cv, mx - cam.s(34), my - cam.s(250), mx + cam.s(34), my + cam.s(10), cam.s(18), '#2a1420', '#10060a', a=0.9)
    bar3d(cv, mx, my - cam.s(8), cam.s(40), cam.s(70 + 160 * g), '#ff4a4a')
    glossy_text(cv, '+', mx, my - cam.s(290), cam.s(50), C('#ff7a6a'), a=g)
    if u > 0.25: label(cv, '심장', *cam.p(-40, 185), size=32, box=(0.75, 0.2, 0.2))
    bloom(cv, 0.8, 10, 0.5); fin(cv, c.rng)


def baroreceptor_ping(c):
    """대동맥궁·목동맥·심방의 센서(파란 점)가 늘어남을 느끼고 '핑' 파동 + 신호가 위(뇌)로 올라감."""
    cv = c.cv; t = c.t; u = c.u
    bgx(cv, '#0c1420', '#03060a', glow='#2a3a6a', glow_xy=(0.5, 0.4), glow_r=0.8)
    cam = cam_push(cv, u, 0.86, 0.98, cx=(20, 30), cy=(-60, -80), rot=(0.02, 0.0))
    heart(cv, cam, 0, 60, 1.0, t, beat=1.2, fill=0.6)
    sensors = [(48, -133), (20, -205), (70, -210), (-60, 20)]
    k = ease(min(1, u * 2))
    for i, (sx, sy) in enumerate(sensors):
        p = cam.p(sx, sy)
        node(cv, *p, cam.s(9), CYAN, k, t)
        rings(cv, *p, t + i * 0.2, CYAN, n=3, rate=1.3, r0=cam.s(10), maxr=cam.s(60), w=3, k=0.8 * k)
    nerve = [cam.p(x_, y_) for x_, y_ in bez((45, -150), (100, -250), (60, -360), 18)]
    add_glow_line(cv, nerve, CYAN, w=4, k=0.7 * k)
    for j in range(3): pulse_along(cv, np.array(nerve), (t * 1.1 + j / 3) % 1, C('#d8f6ff'), r=cam.s(6))
    if u > 0.2: label(cv, '센서', *cam.p(-130, -150), size=32, box=(0.1, 0.45, 0.7))
    bloom(cv, 0.8, 10, 0.5); fin(cv, c.rng)


def water_tank(cv, x, y, w, h, level, t, over=0.0):
    panel(cv, x - w / 2 - 8, y - h - 8, x + w / 2 + 8, y + 8, 14, '#cfe6ff', '#8ab0d8', a=0.35, bevel=0.5, gloss=0.4)
    lev = y - h * min(1.05, level)
    B = _box(cv, x - w / 2, lev - 6, x + w / 2, y)
    if B:
        yy, xx = grid(B); surf = lev + 4 * np.sin((xx - x) * 0.06 + t * 4)
        m = np.clip(yy - surf, 0, 1)[..., None]
        col = C('#3aa8ff') * (0.8 + 0.3 * ((yy - lev) / max(1, h))[..., None] * -1 + 0.3)
        cv[B[1]:B[3], B[0]:B[2]] = cv[B[1]:B[3], B[0]:B[2]] * (1 - m * 0.85) + col * m * 0.85
        cv[B[1]:B[3], B[0]:B[2]] += C('#e0f6ff') * (np.exp(-((yy - surf) / 2) ** 2) * 0.6)[..., None]
    if over > 0:
        for j in range(5):
            ph = (t * 1.2 + j / 5) % 1; sx = x + (w / 2 + 10) * (1 if j % 2 else -1) + (j % 2 * 2 - 1) * ph * 20
            sy = y - h + ph * h * 1.1
            sweat(cv, sx, sy, 10, a=over * (1 - ph * 0.5))


def body_think_excess(c):
    """뇌가 생각 풍선 속 물탱크를 봄: 물이 넘칠 만큼 차오르고 방울이 흘러내림 → '물 남음'."""
    cv = c.cv; t = c.t; u = c.u
    bgx(cv, '#0c1828', '#03060c', glow='#2a5a8a', glow_xy=(0.55, 0.35), glow_r=0.8)
    cam = cam_push(cv, u, 1.06, 0.96, cx=(-20, 10), cy=(10, 0))
    bc = Cam(cv, 0, 0, cam.z * 0.85); bc.cx = -((cam.p(-150, 110)[0] - 360) / bc.z); bc.cy = -((cam.p(-150, 110)[1] - 275) / bc.z)
    brain_side(cv, bc, t)
    face(cv, *bc.p(-40, 0), bc.s(26), t, mood='worry', blush=0.7)
    for i, (bx_, by_, br) in enumerate(((-50, -20, 10), (-15, -55, 16))):
        sphere(cv, *cam.p(bx_, by_ + 4 * math.sin(t * 3 + i)), cam.s(br), C('#eef6ff'), 0.9, 0.7, 0.5)
    cx_, cy_ = cam.p(95, -95)
    soft_blob(cv, [(cx_, cy_, cam.s(105)), (cx_ - cam.s(95), cy_ + cam.s(20), cam.s(60)), (cx_ + cam.s(95), cy_ + cam.s(10), cam.s(62)), (cx_, cy_ - cam.s(60), cam.s(70))],
              C('#eef6ff'), spec=0.5, rim=0.5, sss=0.3, a=0.95)
    lvl = 0.35 + 0.75 * eout(min(1, u * 1.2))
    water_tank(cv, cx_, cy_ + cam.s(75), cam.s(130), cam.s(140), lvl, t, over=max(0, (lvl - 0.95) * 8))
    if u > 0.45: label(cv, '물 남음', cx_, cy_ - cam.s(95), size=32, box=(0.1, 0.45, 0.75))
    bloom(cv, 0.82, 9, 0.45); fin(cv, c.rng)


def hormone_drop(c):
    """뇌 아래 뇌하수체에서 나오던 호르몬 알갱이(바소프레신)가 점점 줄고 옆 막대가 뚝 떨어짐."""
    cv = c.cv; t = c.t; u = c.u
    bgx(cv, '#120c22', '#04030a', glow='#4a2a7a', glow_xy=(0.45, 0.4), glow_r=0.8)
    cam = cam_push(cv, u, 1.5, 1.68, cx=(-20, 0), cy=(-10, 10))
    brain_side(cv, cam, t, dim=0.1)
    stalk = [cam.p(-5, 55), cam.p(-12, 85), cam.p(-14, 100)]
    tube(cv, stalk, cam.s(5), C('#f0a0b0'), spec=0.6, r1=cam.s(4))
    px, py = cam.p(-14, 112)
    soft_blob(cv, [(px - cam.s(8), py, cam.s(12)), (px + cam.s(8), py + cam.s(2), cam.s(13))], C('#ffb8a0'), spec=0.7, rim=0.5)
    vessel = [cam.p(x_, y_) for x_, y_ in bez((-14, 120), (30, 180), (160, 175), 20)]
    tube(cv, vessel, cam.s(7), BLOODC, a=0.75, spec=0.6)
    rate = 1 - 0.85 * ease(min(1, u * 1.2))
    R = np.random.default_rng(7)
    for i in range(18):
        if R.uniform() > rate: continue
        ph = (i / 18 + t * 0.6) % 1; k = int(ph * (len(vessel) - 1)); x, y = vessel[k]
        sphere(cv, x, y + cam.s(R.uniform(-3, 3)), cam.s(4.2), C('#c08aff'), 1, 0.9, 0.4)
        glow_dot(cv, x, y, cam.s(5), C('#c08aff'), 0.5)
    glow_dot(cv, px, py, cam.s(30), C('#c08aff'), 0.4 * rate)
    mx, my = 640, 470
    panel(cv, mx - 30, my - 300, mx + 30, my + 12, 16, '#22183a', '#0c0818', a=0.9)
    bar3d(cv, mx, my - 6, 36, 40 + 230 * rate, '#c08aff')
    arrow(cv, mx - 70, my - 260, mx - 70, my - 150, col=(1, 0.5, 0.5), w=7, a=min(1, u * 3))
    if u > 0.2: label(cv, '호르몬', *cam.p(70, 150), size=32, box=(0.5, 0.3, 0.75))
    bloom(cv, 0.8, 10, 0.5); fin(cv, c.rng)


def kidney_filter(c):
    """잘라 본 콩팥: 물방울이 다시 붙잡히지 않고 깔때기 → 요관으로 줄줄이 더 많이 빠져나감."""
    cv = c.cv; t = c.t; u = c.u
    bgx(cv, '#1c0c10', '#060304', glow='#7a3030', glow_xy=(0.4, 0.45), glow_r=0.8)
    cam = cam_push(cv, u, 1.12, 1.26, cx=(-10, 10), cy=(10, 20), rot=(0.02, -0.02))
    g = ease(min(1, u * 1.3))
    ur = kidney(cv, cam, -40, -20, 1.6, t, mirror=1, cut=1.0, flow=0.0)
    ur = np.array(ur)
    R = np.random.default_rng(11)
    for i in range(int(6 + 18 * g)):        # 겉질 → 깔때기로 모이는 물방울
        ph = (i / 24 + t * 0.5) % 1
        ang = R.uniform(-1.1, 1.1); sx, sy = -40 - 70 * 1.6 * math.cos(ang) * 0.6, -20 + 75 * 1.6 * math.sin(ang)
        ex, ey = -40 + 25 * 1.6, -20 + 5 * 1.6
        x = lerp(sx, ex, ph); y = lerp(sy, ey, ph)
        sphere(cv, *cam.p(x, y), cam.s(3.5), C('#8fdcff'), 0.95 * min(1, ph * 4), 0.95, 0.6)
    for j in range(int(3 + 7 * g)):         # 요관으로 빠져나가는 소변
        ph = (j / 10 + t * (0.5 + 0.6 * g)) % 1
        pulse_along(cv, ur, ph, C('#fff0a0'), r=cam.s(5))
    if u > 0.2: label(cv, '콩팥', *cam.p(-150, -150), size=32, box=(0.6, 0.2, 0.2))
    if g > 0.4:
        p0 = cam.p(60, 60); p1 = cam.p(60, 130); arrow(cv, *p0, *p1, col=(1, 0.9, 0.4), w=7, a=min(1, (g - 0.4) * 3))
    bloom(cv, 0.8, 10, 0.5); fin(cv, c.rng)


def bladder_fill(c):
    """반투명 방광에 요관 두 줄로 소변이 들어와 수위가 빠르게 차오르고 출렁 + 경고 물결."""
    cv = c.cv; t = c.t; u = c.u
    bgx(cv, '#1e1608', '#070502', glow='#8a6a2a', glow_xy=(0.5, 0.4), glow_r=0.8)
    cam = cam_push(cv, u, 1.25, 1.12, cx=(0, 0), cy=(10, 20))
    lev = 0.25 + 0.65 * ease(min(1, u * 1.1))
    for sg in (-1, 1):
        pts = [cam.p(x_, y_) for x_, y_ in bez((sg * 190, -230), (sg * 160, -80), (sg * 55, -20), 18)]
        tube(cv, pts, cam.s(8), C('#f2d27a'), spec=0.7)
        for j in range(3): pulse_along(cv, np.array(pts), (t * 1.2 + j / 3 + sg * 0.1) % 1, C('#fff0a0'), r=cam.s(6))
    bladder(cv, cam, 0, 60, 1.35, t, level=lev, wob=0.5 + 0.5 * u, urge=max(0, (lev - 0.6) * 2.5))
    if u > 0.2: label(cv, '방광', *cam.p(-210, 120), size=32, box=(0.75, 0.55, 0.1))
    bloom(cv, 0.8, 10, 0.5); fin(cv, c.rng)


def hormone_mol(cv, x, y, s, col, t, seed=1, a=1.0):
    R = np.random.default_rng(seed); pts = [(x, y)]
    for i in range(7):
        px, py = pts[-1]; ang = R.uniform(0, 6.28) + 0.3 * math.sin(t + i)
        pts.append((px + s * 0.42 * math.cos(ang), py + s * 0.42 * math.sin(ang)))
    for i in range(len(pts) - 1): tube(cv, [pts[i], pts[i + 1]], s * 0.07, C('#d8dde8'), a=a, spec=0.6)
    for i, (px, py) in enumerate(pts): sphere(cv, px, py, s * (0.2 if i % 3 else 0.26), C(col) * (0.85 + 0.15 * (i % 2)), a, 0.8, 0.45)


def hormone_question(c):
    """후보 호르몬 두 개(바소프레신·ANP)가 빙글 돌고, 조명이 번갈아 비추며 물음표가 떠오름."""
    cv = c.cv; t = c.t; u = c.u
    bgx(cv, '#160c26', '#05030a', glow='#4a2a7a', glow_xy=(0.5, 0.45), glow_r=0.8)
    cam = cam_push(cv, u, 1.04, 0.96, cx=(0, 0), cy=(0, 10), rot=(0.0, 0.03))
    spot = 0.5 + 0.5 * math.sin(t * 3.2)
    for i, (nm, col, sg) in enumerate((('ADH', '#c08aff', -1), ('ANP', '#6fd6ff', 1))):
        ang = t * 0.8 + i * math.pi
        x, y = cam.p(sg * 150 + 20 * math.cos(ang), 10 + 20 * math.sin(ang))
        k = spot if i == 0 else 1 - spot
        glow_dot(cv, x, y, cam.s(110), C(col), 0.15 + 0.25 * k)
        hormone_mol(cv, x, y, cam.s(120), col, t, seed=3 + i)
        label(cv, nm, x, y + cam.s(120), size=32, box=(0.25, 0.2, 0.45))
    for i in range(3):
        bob = 10 * math.sin(t * 3 + i * 2)
        glossy_text(cv, '?', *cam.p(-60 + 60 * i, -170 + bob - 20 * (i == 1)), cam.s(70 + 20 * (i == 1)), C('#ffd24a'), a=min(1, max(0, u * 3 - i * 0.3)))
    bloom(cv, 0.8, 10, 0.5); fin(cv, c.rng)


def research_page_cold(c):
    """서리 낀 연구 논문 두 장(한쪽은 바소프레신↓, 한쪽은 ANP↑) 위를 돋보기가 오감 + '연구 중'."""
    def deco(cv, cam, t, g):
        snow(cv, t, n=20, a=0.55, wind=40, big=4)
    research_scene(c.cv, c, tint='#3a6aa8', bars=((0.9, 0.35), (0.4, 0.9)), cols=(('#c08aff', '#c08aff'), ('#6fd6ff', '#6fd6ff')), deco=deco)


def core_warm_glow(c):
    """정리: 바깥은 눈보라, 몸통 안쪽은 따뜻한 주황 빛으로 열을 지키고 손발에서 피가 안쪽으로 모임."""
    cv = c.cv; t = c.t; u = c.u
    cold_bg(cv, t, glow='#2a4a7a')
    cam = cam_push(cv, u, 0.82, 0.92, cx=(0, 0), cy=(-30, -40), rot=(0.02, -0.01))
    mannequin(cv, cam, t, colfn=heat_colfn(cam, 0.9, warm_core=1.0))
    for k in range(3):
        rings(cv, *cam.p(0, -80), t + k * 0.3, WARM, n=2, rate=0.7, r0=cam.s(40), maxr=cam.s(140), w=4, k=0.35)
    glow_dot(cv, *cam.p(0, -80), cam.s(100), C('#ffb060'), 0.3 + 0.1 * math.sin(t * 3))
    for (p0, p1, p2) in LIMB_PATHS:
        pts = [cam.p(x_, y_) for x_, y_ in bez(p0, p1, p2, 18)]
        for j in range(3): pulse_along(cv, np.array(pts), (t * 0.6 + j / 3) % 1, C('#ff7a6a'), r=cam.s(6))
    snow(cv, t, n=40, a=0.75, wind=100, big=6)
    wind_streaks(cv, t, n=8, a=0.3)
    if u > 0.25: label(cv, '안쪽', *cam.p(0, -260), size=32, box=(0.85, 0.4, 0.1))
    bloom(cv, 0.8, 10, 0.5); fin(cv, c.rng)


def end(c):
    """끝: 목도리 두른 귀여운 콩팥 두 개가 눈 속에서 통통 튀며 손 흔듦(위 2/3)."""
    cv = c.cv; t = c.t
    cold_bg(cv, t, glow='#5a8ac0', xy=(0.5, 0.3))
    for i, sg in enumerate((-1, 1)):
        hop = abs(math.sin(t * 4.2 + i * 1.3)); land = (1 - hop) ** 4
        x = 360 + sg * 115; y = 190 - 32 * hop
        ell(cv, x, 318, 60 * (1 + 0.2 * land), 10, C('#000000'), 0.35, 0, 0, 0)
        cam = Cam(cv, 0, 0, 1.0)
        pts = [(-10, -50, 36), (-20, -12, 40), (-20, 25, 40), (-10, 58, 34), (8, -72, 24), (8, 72, 22)]
        soft_blob(cv, [(x - sg * px * 0.95, y + py * 0.95 * (1 - 0.08 * land), r) for px, py, r in pts], C('#c9524e'), spec=0.75, rim=0.55, sss=0.35)
        face(cv, x - sg * 18, y - 18, 17, t + i, mood='happy', blush=1.0)
        tube(cv, [(x - 60, y + 22), (x - 20, y + 30), (x + 20, y + 30), (x + 58, y + 20)], 11, C('#ffd24a' if i else '#5ab0f0'), spec=0.5)
        tube(cv, [(x + sg * 25, y + 32), (x + sg * 32 + 5 * math.sin(t * 6), y + 70)], 9, C('#ffd24a' if i else '#5ab0f0'), spec=0.5)
        wv = math.sin(t * 8 + i) * 0.5
        hx, hy = x + sg * 62, y - 30
        tube(cv, [(x + sg * 38, y - 5), (hx + sg * 10 * wv, hy)], 8, C('#c9524e'), spec=0.6)
        sphere(cv, hx + sg * 10 * wv, hy, 11, C('#d9625e'), 1, 0.6, 0.4)
    snow(cv, t, n=35, a=0.7, wind=30, big=6, area=(0, 0, 720, 340))
    for i in range(7):
        ang = i / 7 * 6.28 + t * 0.6; rad = 210 + 20 * math.sin(t * 2 + i)
        k = (0.5 + 0.5 * math.sin(t * 5 + i * 1.7)) ** 2
        sparkle(cv, 360 + rad * math.cos(ang) * 1.3, 175 + rad * math.sin(ang) * 0.55, 14 + 8 * k, C('#e0f4ff'), k)
    bloom(cv, 0.8, 10, 0.5); fin(cv, c.rng, vig=0.35)


SHOTS = {'cold_wind_bladder': cold_wind_bladder, 'label_cold_diuresis': label_cold_diuresis, 'body_heat_map': body_heat_map,
         'skin_vessel_constrict': skin_vessel_constrict, 'blood_shift_core': blood_shift_core, 'heart_volume_up': heart_volume_up,
         'baroreceptor_ping': baroreceptor_ping, 'body_think_excess': body_think_excess, 'hormone_drop': hormone_drop,
         'kidney_filter': kidney_filter, 'bladder_fill': bladder_fill, 'hormone_question': hormone_question,
         'research_page_cold': research_page_cold, 'core_warm_glow': core_warm_glow, 'end': end}
