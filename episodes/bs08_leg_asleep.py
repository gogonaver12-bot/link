"""#8 다리가 저릴 때 찌릿한 진짜 이유 — 장면 모듈.
다리 꼬기 → 신경 단면 압박 → 혈관 꺾임·느린 피 → 산소·영양 부족 → 신호 멈춤 → 감각 사라짐(회색)
→ 압박 풀림 → 피가 몰려옴 → 깨어난 신경 예민 → 마구 발화 → 굵은 유수 섬유 → 뇌 감각 지도 → 몇 분 안에 진정.
"""
import math, numpy as np
from PIL import Image, ImageFilter
from _kitA import *

SKIN = '#f0b49a'
NERVE = '#ffd36a'


def navy_bg(cv, t, glow_xy=(0.5, 0.45), glow='#1f4a9a', top='#0b1430', bot='#03060f'):
    bgx(cv, top, bot, glow=glow, glow_xy=glow_xy, glow_r=0.85)
    bokeh(cv, 91, 14, t, ['#6ab8ff', '#ffe07a', '#9a8aff'], r=(10, 34), a=0.09)


def zaps(cv, pts, t, k=1.0, n=6, seed=0, col='#bff0ff', reach=60, w=2.5):
    """신경을 따라 튀는 작은 번개(찌릿)."""
    fr = int(t * 14)
    for i in range(n):
        R = np.random.default_rng(fr * 31 + i * 7 + seed)
        if R.random() > 0.8: continue
        p, d = point_on(pts, R.uniform(0.05, 0.98)); nx, ny = -d[1], d[0]; s = 1 if R.random() < 0.5 else -1
        L = reach * R.uniform(0.5, 1.0)
        lightning(cv, p[0], p[1], p[0] + nx * s * L + d[0] * R.uniform(-20, 20), p[1] + ny * s * L, fr + i, col=col, w=w, k=0.8 * k, segs=5, jag=0.35)
        glow_dot(cv, p[0], p[1], 8, C(col), 0.7 * k)


# ---------------------------------------------------------------- 다리 장면(공용)
def leg_scene(cv, cam, t, zap=0.0, nerve_k=1.0, numb=None, glass=0.88, calm=0.0):
    P, S = cam.p, cam.s
    lx, ly = P(0, 0); s = S(1.0)
    shadow_ellipse(cv, lx + S(20), ly + S(70), S(330), S(22), 0.4)
    if numb is None:
        leg(cv, lx, ly, s, a=glass)
    else:   # 발 쪽부터 회색으로 번짐: numb 0..1
        a = cv.copy(); b = cv.copy()
        leg(a, lx, ly, s, a=glass); leg(b, lx, ly, s, a=glass, sat=0.1, tint=(0.72, 0.74, 0.8))
        edge = lx + S(330) - S(680) * numb
        X = np.arange(W, dtype=np.float32)[None, :, None]
        m = np.clip((X - edge) / S(40) + 0.5, 0, 1)
        cv[:] = a * (1 - m) + b * m
    npts = leg_nerve_pts(lx, ly, s); vpts = leg_vessel_pts(lx, ly, s)
    dimv = 0.0 if numb is None else clamp(numb)
    tube(cv, resample(vpts, 30), S(5), mixc(C('#e0404a'), C('#7a5a64'), dimv), a=0.75, spec=0.6)
    nerve_fiber(cv, npts, S(6.5), t, myelin=False, glow=0.4 * nerve_k, dim=0.7 * dimv, a=0.95)
    return npts


# ---------------------------------------------------------------- 0 훅: 찌릿함
def leg_zap_glow(c):
    cv = c.cv; t, u = c.t, c.u
    navy_bg(cv, t, (0.6, 0.65))
    cam = cam_move(cv, u, 1.05, 1.28, cx=(0, 110), cy=(-100, -82), t=t, sh=1.5 + 1.5 * math.sin(t * 9) ** 2)
    npts = leg_scene(cv, cam, t, nerve_k=1.4)
    zaps(cv, npts, t, k=1.5, n=15, reach=cam.s(95), w=max(3.0, cam.s(4.2)))
    zaps(cv, npts, t + 0.37, k=1.1, n=8, seed=5, col='#fff2a0', reach=cam.s(70), w=max(2.5, cam.s(3)))
    for j in range(3):
        q = (t * 1.3 + j / 3) % 1; p, _ = point_on(npts, q); glow_dot(cv, p[0], p[1], cam.s(12), C('#fff6b0'), 1.0)
    glow_bloom(cv, 0.68, 12, 0.6); fin(cv, c.rng)


# ---------------------------------------------------------------- 1 다리 꼬고 앉기
def _legs_cross_build():
    Wt, Ht = 760, 620; ox, oy = 280, 250
    def bottom(cv):
        panel(cv, ox - 300, oy - 40, ox - 120, oy + 330, 26, '#3a4a7a', '#1a2240', bevel=0.3)        # 의자
        sblob(cv, [(ox - 230, oy + 30, 80), (ox - 150, oy + 40, 70)], C('#4a5a90'), k=40, spec=0.4, rim=0.4)   # 방석
        P = [(ox - 220, oy + 10), (ox - 100, oy + 12), (ox + 40, oy + 18)]
        spindle(cv, resample(P, 16), np.linspace(58, 40, 16), C(SKIN) * 0.82, spec=0.45, rim=0.5, sss=0.5)
        Q = [(ox + 40, oy + 18), (ox + 52, oy + 140), (ox + 58, oy + 262)]
        sblob(cv, [(ox + 30, oy + 110, 34), (ox + 38, oy + 150, 30)], C(SKIN) * 0.82, k=25, spec=0.45, rim=0.5, sss=0.5)
        spindle(cv, resample(Q, 16), np.interp(np.linspace(0, 1, 16), [0, 0.3, 1], [38, 34, 18]), C(SKIN) * 0.82, spec=0.45, rim=0.5, sss=0.5)
        foot = [(ox + 52, oy + 262), (ox + 90, oy + 282), (ox + 150, oy + 290)]
        spindle(cv, resample(foot, 12), np.interp(np.linspace(0, 1, 12), [0, 0.4, 1], [20, 17, 11]), C(SKIN) * 0.82, spec=0.45, rim=0.5)
        sphere(cv, ox + 48, oy + 278, 18, C(SKIN) * 0.82, 1, 0.4, 0.4)
    return render_layer(Wt, Ht, bottom), (ox, oy)


def _leg_top_build():
    Wt, Ht = 900, 700; ox, oy = 450, 350      # 기준점 = 엉덩이
    def top(cv):
        P = [(ox, oy), (ox + 130, oy - 30), (ox + 255, oy - 52)]
        spindle(cv, resample(P, 16), np.linspace(60, 41, 16), C(SKIN), spec=0.55, rim=0.6, sss=0.6)
        K = (ox + 255, oy - 52); A = (ox + 365, oy + 150)
        sblob(cv, [(ox + 285, oy + 30, 34), (ox + 308, oy + 70, 31)], C(SKIN), k=25, spec=0.55, rim=0.6, sss=0.6)
        spindle(cv, resample([K, ((K[0] + A[0]) / 2 + 8, (K[1] + A[1]) / 2), A], 16), np.interp(np.linspace(0, 1, 16), [0, 0.3, 1], [40, 35, 18]), C(SKIN), spec=0.55, rim=0.6, sss=0.6)
        foot = [A, (ox + 395, oy + 160), (ox + 445, oy + 150)]
        spindle(cv, resample(foot, 12), np.interp(np.linspace(0, 1, 12), [0, 0.4, 1], [20, 17, 11]), C(SKIN), spec=0.55, rim=0.55)
        sphere(cv, ox + 357, oy + 166, 17, C(SKIN), 1, 0.5, 0.45)
    return render_layer(Wt, Ht, top), (ox, oy)


def crossed_legs(cv, cam, t, bob, press=1.0):
    P, S = cam.p, cam.s
    def bb():
        (rgb, al), anc = _legs_cross_build(); return rgb, al, anc
    def tb():
        (rgb, al), anc = _leg_top_build(); return rgb, al, anc
    sprite_put(cv, 'legs_bottom', bb, *P(0, 0), S(0.6))
    hip = P(-130 * 0.6 / 0.6 * 1.0 - 0, -20)
    hx, hy = P(-132, -18)
    sprite_put(cv, 'leg_top', tb, hx, hy, S(0.6), rot=-0.03 * bob)
    # 맞닿는 곳: 위 다리 무릎 뒤(종아리신경) ↔ 아래 무릎
    cx, cy = P(28, -12)
    return cx, cy


def crossed_legs_press(c):
    cv = c.cv; t, u = c.t, c.u
    navy_bg(cv, t, (0.45, 0.5), glow='#2a3a7a')
    cam = cam_move(cv, u, 0.95, 1.12, cx=(-10, 20), cy=(40, 20), t=t, sh=0.8)
    P, S = cam.p, cam.s
    bob = math.sin(t * 2.2)
    cx, cy = crossed_legs(cv, cam, t, bob)
    pr = ease(clamp(u * 1.6))
    # 앉아 있는 귀여운 몸(엉덩이 위): 다리가 몸에서 이어지게
    bx_, by_ = P(-168, -92 + 3 * math.sin(t * 2.2))
    buddy(cv, bx_, by_, S(98), '#8fd4ff', mouth=0.08, eyes='open', look=(0.55, 0.35 + 0.1 * pr), squash=1 - 0.03 * math.sin(t * 2.2),
          lid=0.35 * pr, shadow=False)
    glow_dot(cv, cx, cy, S(40), C('#ff5a4a'), 0.35 * pr * (0.8 + 0.2 * math.sin(t * 9)))
    for k in range(2):
        q = (t * 1.2 + k / 2) % 1; ring(cv, cx, cy, S(18 + 50 * q), S(3), C('#ff8a6a'), 0.7 * pr * (1 - q))
    for k in range(3):
        ax = cx + S(-30 + 30 * k); ay = cy - S(110) + S(10) * math.sin(t * 5 + k)
        arrow(cv, ax, ay, ax, ay + S(55), col=(1, 0.75, 0.3), w=max(3, int(S(6))), a=0.8 * pr)
    glow_bloom(cv, 0.72, 10, 0.5); fin(cv, c.rng)


# ---------------------------------------------------------------- 2·8 신경 단면 압박
FASC = [(0, 0, 30), (-38, -22, 22), (36, -24, 24), (-34, 28, 23), (34, 30, 22), (0, -48, 17), (2, 46, 18)]


def nerve_xsec(cv, x, y, R, squash, t, glow=0.0, dim=0.0):
    """신경 단면: 신경바깥막 + 다발(속에 축삭 점들)."""
    sy = squash; sx = 1 + (1 - squash) * 0.6
    base = mixc(C('#f3d58a'), C('#9a9aa0'), dim)
    sphere(cv, x, y, R * sx, base, 1, 0.6, 0.5, None, 0.4, squash=sy / sx)
    for (fx, fy, fr) in FASC:
        px, py = x + fx / 60 * R * sx, y + fy / 60 * R * sy
        sphere(cv, px, py, fr / 60 * R * min(sx, 1.15), mixc(C('#ffe9b0'), C('#b8b8be'), dim), 1, 0.5, 0.4, None, 0.3, squash=sy / sx)
        ink = Ink(cv)
        R2 = np.random.default_rng(int(fx * 7 + fy) + 1000)
        for i in range(int(fr * 0.9)):
            an = R2.uniform(0, 6.283); rr = math.sqrt(R2.random()) * fr * 0.78
            ax_, ay_ = px + rr / 60 * R * math.cos(an) * sx, py + rr / 60 * R * math.sin(an) * sy
            ink.ellipse(ax_, ay_, R * 0.028 * sx, R * 0.028 * sy, tuple(mixc(C('#c88a2a'), C('#707078'), dim)), 0.8)
        ink.over()
    if glow: glow_dot(cv, x, y, R * 1.3, C('#ffe06a'), 0.35 * glow)


def tissue_bg(cv, t, warm=1.0):
    bgx(cv, '#3a1420', '#12060a', glow='#7a2a3a', glow_xy=(0.5, 0.5), glow_r=0.85)
    ink = Ink(cv)
    for k in range(14):     # 근육 섬유(뒤, 흐림)
        y = 30 + k * 40 + 6 * math.sin(t * 0.8 + k)
        ink.line([(-20, y), (240, y + 10), (480, y - 8), (740, y + 6)], (0.62, 0.22, 0.28), 22, 0.35)
    ink.over(4)


def press_mass(cv, x, y, w, h, t, lab=True):
    sblob(cv, [(x - w * 0.5, y, h * 0.6), (x, y - h * 0.1, h * 0.7), (x + w * 0.5, y, h * 0.6)], C('#e8a890'), k=h * 0.5, spec=0.5, rim=0.5, sss=0.55)
    if lab: label(cv, '몸무게', x, y - h * 0.15, size=30, col=(0.35, 0.12, 0.08), box=(1, 0.92, 0.85))


def nerve_squeeze_closeup(c):
    cv = c.cv; t, u = c.t, c.u
    tissue_bg(cv, t)
    cam = cam_move(cv, u, 1.0, 1.12, cy=(10, 20), t=t, sh=0.8)
    P, S = cam.p, cam.s
    pr = ease(clamp(u * 1.4)); sq = 1 - 0.42 * pr + 0.02 * math.sin(t * 9) * pr
    nx, ny = P(0, 80); R = S(115)
    sphere(cv, nx + S(170), ny + S(40), S(38) * (1 + 0.4 * (1 - sq)) , C('#d8333c'), 1, 0.6, 0.5, squash=sq * 0.9)   # 옆 혈관(단면)
    nerve_xsec(cv, nx, ny + R * (1 - sq) * 0.5, R, sq, t)
    top = ny + R * (1 - sq) * 0.5 - R * sq
    press_mass(cv, nx, top - S(78), S(300), S(120), t)
    for k in range(3):
        ax = nx + S(-110 + 110 * k); ay = top - S(230) + S(8) * math.sin(t * 6 + k)
        arrow(cv, ax, ay, ax, ay + S(48), col=(1, 0.8, 0.35), w=max(3, int(S(6))), a=0.85 * pr)
    label(cv, '신경', nx - S(185), ny + S(10), size=32, col=(1, 0.95, 0.7))
    glow_bloom(cv, 0.75, 10, 0.45); fin(cv, c.rng)


def pressure_release_pop(c):
    cv = c.cv; t, u = c.t, c.u
    tissue_bg(cv, t)
    cam = cam_move(cv, u, 1.12, 1.0, cy=(20, 10), t=t, sh=0.8)
    P, S = cam.p, cam.s
    rel = 0.18; q = clamp((u - rel) / 0.5)
    sq = 0.58 + 0.42 * spring(q, 11, 4.5) if u > rel else 0.58
    nx, ny = P(0, 80); R = S(115)
    sphere(cv, nx + S(170), ny + S(40), S(38) * (1 + 0.4 * (1 - sq)), C('#e8333c'), 1, 0.6, 0.5, squash=sq * 0.9)
    nerve_xsec(cv, nx, ny + R * (1 - sq) * 0.5, R, sq, t, glow=clamp(q * 2) * (1 - q))
    lift = eout(q)
    press_mass(cv, nx, ny - R * 0.58 - S(78) - S(340) * lift, S(300), S(120), t, lab=False)
    if u > rel:
        qq = clamp((u - rel) * 2.2)
        ring(cv, nx, ny, R * (1.1 + 1.6 * qq), S(8), C('#fff0a0'), 0.8 * (1 - qq))
        for i in range(10):
            an = i / 10 * 6.283; d = R * (1.1 + 1.2 * qq)
            sparkle(cv, nx + d * math.cos(an), ny + d * math.sin(an) * 0.8, S(10) * (1 - qq), C('#fff6c0'), 1 - qq)
    glow_bloom(cv, 0.72, 10, 0.5); fin(cv, c.rng)


# ---------------------------------------------------------------- 3·4·9 혈관(세로 흐름)
def vessel_kink_hose(c):
    cv = c.cv; t, u = c.t, c.u
    tissue_bg(cv, t)
    cam = cam_move(cv, u, 1.0, 1.1, cx=(-20, 10), t=t, sh=0.8)
    P, S = cam.p, cam.s
    pr = ease(clamp(u * 1.5))
    yc = P(0, 0)[1]
    R_fn = lambda x: S(52) * (1 - 0.78 * pr * math.exp(-((x - P(0, 0)[0]) / S(70)) ** 2))
    # 아래 신경도 같이 눌림
    npts = [(P(x, 120)[0], P(x, 120 - 50 * pr * math.exp(-(x / 90) ** 2))[1]) for x in np.linspace(-420, 420, 30)]
    nerve_fiber(cv, npts, S(15) * 1.0, t, glow=0.2)
    # 느려지는 흐름: 왼쪽에 쌓임
    xs0 = P(-400, 0)[0]; xs1 = P(400, 0)[0]
    vessel_long(cv, xs0, xs1, yc, R_fn, t, flow=S(160) * (1 - 0.85 * pr), n_rbc=18)
    press_mass(cv, *P(0, -150 + 60 * pr), S(170), S(90), t, lab=False)
    label(cv, '혈관', *P(-250, -90), size=32, col=(1, 0.85, 0.85))
    glow_bloom(cv, 0.75, 10, 0.45); fin(cv, c.rng)


def blood_flow_slow(c):
    cv = c.cv; t, u = c.t, c.u
    bgx(cv, '#2a0c14', '#0a0305', glow='#6a1a2a', glow_xy=(0.5, 0.5), glow_r=0.8)
    cam = cam_move(cv, u, 1.25, 1.35, cx=(-30, 30), rot=(-0.18, -0.12), t=t, sh=0.5)
    P, S = cam.p, cam.s
    # 위치 = 속도 적분(점점 느려짐)
    dur = max(0.5, c.dur); pos = S(150) * (t - 0.42 * t * t / dur)
    yc = P(0, 0)[1]
    R_fn = lambda x: S(48)
    pts = [P(x, 0) for x in np.linspace(-500, 500, 30)]
    spindle(cv, pts, [S(48)] * 30, C('#d65a64') * (1 - 0.3 * u), a=0.55, spec=0.6, rim=0.6)
    spindle(cv, pts, [S(40)] * 30, C('#4a0a14'), a=0.6, spec=0.2, rim=0.1)
    R = np.random.default_rng(5)
    for i in range(16):
        x0 = R.uniform(-520, 520); x = (x0 + pos / max(1e-3, cam.z) + 520) % 1040 - 520; y = R.uniform(-22, 22)
        rbc(cv, *P(x, y), S(17), ang=R.uniform(0, 3) + t * (1.5 - u), col=mixc(C('#e8323c'), C('#8a3a48'), 0.6 * u))
    stroke(cv, [P(x, -36) for x in np.linspace(-480, 480, 20)], (1, 0.85, 0.85), S(3), 0.3)
    # 속도 표시(화살표가 짧아짐)
    L = S(150) * (1 - 0.8 * ease(u))
    arrow(cv, 360 - L / 2, 470, 360 + L / 2, 470, col=(1, 0.85, 0.3), w=8, a=0.9)
    glow_bloom(cv, 0.75, 10, 0.4); fin(cv, c.rng)


def blood_rush_back(c):
    cv = c.cv; t, u = c.t, c.u
    bgx(cv, '#3a0c14', '#0a0305', glow='#a02a3a', glow_xy=(0.5, 0.5), glow_r=0.85)
    cam = cam_move(cv, u, 1.25, 1.45, cx=(-40, 40), t=t, sh=1.2)
    P, S = cam.p, cam.s
    op = ease(clamp(u * 2.5))
    yc = P(0, 0)[1]
    R_fn = lambda x: S(55) * (0.35 + 0.65 * op)
    xs0, xs1 = P(-420, 0)[0], P(420, 0)[0]
    vessel_long(cv, xs0, xs1, yc, R_fn, t, flow=S(700) * (0.3 + 0.7 * op), n_rbc=24, bright=1.15, rmax=26)
    R = np.random.default_rng(2); L = []
    for i in range(18):
        y = yc + R.uniform(-1, 1) * S(48) * op; x = xs0 + ((R.uniform(0, 1) + t * 1.8) % 1) * (xs1 - xs0)
        L.append([(x - S(60), y), (x, y)])
    glines(cv, L, C('#ffd0d0'), w=2, blur_r=4, k=0.15, core=0.5 * op)
    for i in range(8):   # 산소 반짝
        x = xs0 + ((R.uniform(0, 1) + t * 1.2) % 1) * (xs1 - xs0); y = yc + R.uniform(-1, 1) * S(70)
        sphere(cv, x, y, S(7), C('#8ad8ff'), 0.8, 0.9, 0.6)
    label(cv, '산소', 560, 120, size=30, col=(0.75, 0.92, 1))
    glow_bloom(cv, 0.7, 12, 0.55); fin(cv, c.rng)


# ---------------------------------------------------------------- 5 산소·영양 부족
def axon_scene(cv, cam, t, dim=0.0, jitter=0.0, glow=0.0, y=0.0, r=34, myelin=True, seed=0):
    P, S = cam.p, cam.s
    pts = []
    for x in np.linspace(-460, 460, 40):
        jy = jitter * 4 * math.sin(x * 0.07 + t * 40 + seed) * math.sin(t * 13 + seed)
        pts.append(P(x, y + 12 * math.sin(x * 0.006 + seed) + jy))
    nerve_fiber(cv, pts, S(r), t, myelin=myelin, glow=glow, dim=dim)
    return pts


def neuron_fuel_low(c):
    cv = c.cv; t, u = c.t, c.u
    navy_bg(cv, t, (0.5, 0.5), glow='#2a3a6a')
    cam = cam_move(cv, u, 1.05, 1.15, cx=(-30, 30), t=t, sh=0.6)
    P, S = cam.p, cam.s
    pts = axon_scene(cv, cam, t, dim=0.55 * u, y=30)
    lv = 1 - ease(u)
    R = np.random.default_rng(4)
    for i in range(16):
        x0 = R.uniform(-430, 430); y0 = R.choice([-120, 170]) + R.uniform(-30, 30)
        if R.random() > lv * 1.1 + 0.05: continue
        q = (t * 0.6 + R.uniform(0, 1)) % 1; x = x0 + 20 * math.sin(t + i); y = lerp(y0, 30 + (-30 if y0 < 0 else 30), q * 0.8)
        if i % 2:
            glow_dot(cv, *P(x, y), S(14), C('#4ab8ff'), 0.5 * (1 - q)); sphere(cv, *P(x, y), S(14), C('#6ac8ff'), 0.95 * (1 - q * 0.7), 0.9, 0.6)
        else:
            px, py = P(x, y); ss = S(14)
            glow_dot(cv, px, py, S(14), C('#ffc84a'), 0.5 * (1 - q))
            poly(cv, [(px + ss * math.cos(k * 1.047), py + ss * math.sin(k * 1.047)) for k in range(6)], C('#ffd24a'), 0.95 * (1 - q * 0.7))
    # 에너지 막대(줄어듦)
    bx, by = 360, 70
    panel(cv, bx - 120, by - 24, bx + 120, by + 24, 14, '#2a3450', '#141a2a', bevel=0.3)
    col = '#5ae06a' if lv > 0.5 else ('#ffc23a' if lv > 0.25 else '#ff4a3a')
    if lv > 0.03: panel(cv, bx - 110, by - 14, bx - 110 + 220 * lv, by + 14, 9, col, col, bevel=0.25, gloss=0.3)
    label(cv, '산소', 110, 140, size=30, col=(0.7, 0.88, 1))
    label(cv, '영양', 110, 470, size=30, col=(1, 0.9, 0.55))
    glow_bloom(cv, 0.75, 10, 0.45); fin(cv, c.rng)


# ---------------------------------------------------------------- 6 신호를 멈춤
def spike_trace(cv, x0, x1, y, amp, spikes, t, col='#7ae8ff', k=1.0, upto=1.0):
    xs = np.linspace(x0, x0 + (x1 - x0) * upto, 160)
    ys = []
    for x in xs:
        f = (x - x0) / (x1 - x0); v = 0.0
        for (sf, a) in spikes:
            d = (f - sf) * 60
            v += a * (math.exp(-d * d * 3) - 0.35 * math.exp(-((d - 0.8) ** 2) * 1.2))
        ys.append(y - amp * v + 1.2 * math.sin(x * 0.3 + t * 20))
    glines(cv, [list(zip(xs, ys))], C(col), w=3, blur_r=6, k=0.3 * k, core=0.9 * k)


def signal_fade_out(c):
    cv = c.cv; t, u = c.t, c.u
    navy_bg(cv, t, (0.5, 0.45), glow='#1a2a5a')
    cam = cam_move(cv, u, 1.1, 1.0, cx=(-60, 40), t=t, sh=0.5)
    P, S = cam.p, cam.s
    pts = axon_scene(cv, cam, t, dim=0.3 + 0.4 * u, y=-30, r=30)
    # 앞으로 가며 약해지다 멈추는 신호
    q = clamp(u * 1.3); s_ = 0.08 + 0.5 * eout(q)
    amp = (1 - q) ** 1.3
    p, _ = point_on(pts, s_)
    glow_dot(cv, p[0], p[1], S(28) * (0.4 + 0.6 * amp), C('#fff2a0'), 1.2 * amp + 0.05)
    ring(cv, p[0], p[1], S(40) * (0.5 + amp), S(4), C('#ffe06a'), 0.6 * amp)
    spikes = [(0.08, 1.0), (0.22, 0.65), (0.36, 0.38), (0.5, 0.18), (0.64, 0.06)]
    spike_trace(cv, *P(-400, 150)[:1], P(400, 150)[0], P(0, 150)[1], S(70), spikes, t, upto=clamp(0.15 + u))
    glow_bloom(cv, 0.72, 10, 0.5); fin(cv, c.rng)


# ---------------------------------------------------------------- 7 감각이 사라짐(회색)
def leg_numb_grey(c):
    cv = c.cv; t, u = c.t, c.u
    navy_bg(cv, t, (0.5, 0.5), glow='#2a2a4a', top='#10121c')
    cam = cam_move(cv, u, 1.12, 0.98, cx=(60, 0), cy=(-20, -30), t=t, sh=0.5)
    P, S = cam.p, cam.s
    nb = ease(clamp(u * 1.3))
    npts = leg_scene(cv, cam, t, numb=nb, nerve_k=1 - nb)
    for i in range(5):   # 사라지는 감각 점(느낌 표시)
        p, _ = point_on(npts, 0.55 + i * 0.09)
        k = clamp(1 - nb * 1.6 + i * 0.05)
        ring(cv, p[0], p[1] - S(70), S(14 + 4 * math.sin(t * 5 + i)), S(3), C('#ffe06a'), 0.7 * k)
    label(cv, '감각', *P(200, -120), size=32, col=tuple(mixc(C('#ffe06a'), C('#8a8a96'), nb)))
    glow_bloom(cv, 0.75, 10, 0.4); fin(cv, c.rng)


# ---------------------------------------------------------------- 10 깨어난 신경이 예민
def neuron_wake_jitter(c):
    cv = c.cv; t, u = c.t, c.u
    navy_bg(cv, t, (0.5, 0.5), glow='#4a3a9a')
    cam = cam_move(cv, u, 1.2, 1.32, cx=(20, -20), t=t, sh=1.0 + u)
    P, S = cam.p, cam.s
    jit = 0.3 + 0.7 * ease(u)
    pts = axon_scene(cv, cam, t, jitter=jit, glow=0.5 + 0.6 * jit, y=20, r=36)
    R = np.random.default_rng(3)
    for i in range(26):   # 나트륨 이온이 막으로 몰림
        x0 = R.uniform(-420, 420); side = -1 if i % 2 else 1
        q = (t * 1.4 + R.uniform(0, 1)) % 1
        y = 20 + side * (140 - 100 * q)
        sphere(cv, *P(x0 + 10 * math.sin(t * 3 + i), y), S(8), C('#ff9a3a'), 0.9 * math.sin(q * math.pi), 0.9, 0.6)
    zaps(cv, pts, t, k=0.6 + 0.9 * jit, n=6 + int(8 * jit), seed=5, col='#fff0a0', reach=S(75), w=max(2.5, S(3.5)))
    label(cv, '예민', *P(-140, -130), size=32, col=(1, 0.85, 0.6))
    glow_bloom(cv, 0.7, 12, 0.55); fin(cv, c.rng)


# ---------------------------------------------------------------- 11 마구 발화
def signal_burst_random(c):
    cv = c.cv; t, u = c.t, c.u
    navy_bg(cv, t, (0.5, 0.45), glow='#3a2a7a')
    cam = cam_move(cv, u, 1.0, 1.1, cy=(-10, 10), rot=(0.02, -0.02), t=t, sh=1.2)
    P, S = cam.p, cam.s
    rows = (-150, -60, 30)
    allp = []
    for j, yy in enumerate(rows):
        pts = axon_scene(cv, cam, t, y=yy, r=18, glow=0.3, seed=j * 2)
        allp.append(pts)
    for j, pts in enumerate(allp):
        R = np.random.default_rng(j * 17 + 3)
        for k in range(5):
            t0 = R.uniform(-0.6, c.dur if c.dur else 1.8); sp = R.uniform(0.4, 0.8); st = R.uniform(0, 0.6)
            q = (t - t0) * sp
            if 0 < q < 1:
                p, _ = point_on(pts, st + q * (1 - st) * 0.9)
                glow_dot(cv, p[0], p[1], S(14), C('#fff2a0'), 1.0 * math.sin(q * math.pi) + 0.2)
                if q < 0.12: ring(cv, p[0], p[1], S(10 + 200 * q), S(3), C('#ffe06a'), 0.8)
    R = np.random.default_rng(int(t * 6))
    spikes = [(f, 0.5 + 0.5 * a) for f, a in zip(np.sort(np.random.default_rng(11).uniform(0.02, 0.98, 14)), np.random.default_rng(12).random(14))]
    spike_trace(cv, P(-400, 150)[0], P(400, 150)[0], P(0, 150)[1], S(60), spikes, t, col='#ffd84a', upto=clamp(0.2 + u * 0.9))
    glow_bloom(cv, 0.7, 12, 0.55); fin(cv, c.rng)


# ---------------------------------------------------------------- 12 굵은 신경(유수 섬유)
def thick_fiber_spark(c):
    cv = c.cv; t, u = c.t, c.u
    bgx(cv, '#141a34', '#04060f', glow='#3a4a9a', glow_xy=(0.5, 0.48), glow_r=0.8)
    cam = cam_move(cv, u, 0.92, 1.04, cx=(0, -30), cy=(20, 10), t=t, sh=0.6)
    P, S = cam.p, cam.s
    cx, cy = P(0, 0); R = S(200)
    sphere(cv, cx, cy, R, C('#d8c08a'), 1, 0.4, 0.4, None, 0.3)
    sphere(cv, cx, cy, R * 0.94, C('#5a3a2a'), 1, 0.2, 0.2)
    Rn = np.random.default_rng(8); fibers = []
    tries = 0
    while len(fibers) < 34 and tries < 2000:
        tries += 1; big = len(fibers) < 13
        r = Rn.uniform(26, 34) if big else Rn.uniform(8, 13)
        an = Rn.uniform(0, 6.283); d = math.sqrt(Rn.random()) * (190 - r)
        x, y = d * math.cos(an), d * math.sin(an)
        if all(math.hypot(x - fx, y - fy) > r + fr + 3 for fx, fy, fr, _ in fibers): fibers.append((x, y, r, big))
    for (x, y, r, big) in fibers:
        px, py = cx + x / 210 * R, cy + y / 210 * R; rr = r / 210 * R
        if big:
            sphere(cv, px, py, rr, C('#f6f2ea'), 1, 0.85, 0.5, None, 0.3)          # 수초(흰 고리)
            sphere(cv, px + rr * 0.04, py + rr * 0.04, rr * 0.45, C('#e8b05a'), 1, 0.5, 0.3)   # 축삭
            fl = 0.5 + 0.5 * math.sin(t * 9 + x * 0.3 + y * 0.2)
            glow_dot(cv, px, py, rr * 0.8, C('#ffe880'), (0.15 + 0.35 * fl) * clamp(u * 2 + 0.3))
        else:
            sphere(cv, px, py, rr, C('#b89a7a'), 0.9, 0.3, 0.3)
    q = clamp(u * 2)
    for (x, y, r, big) in fibers[:13]:
        if (int(t * 10) + int(x)) % 4 == 0:
            px, py = cx + x / 210 * R, cy + y / 210 * R; sparkle(cv, px + S(r * 0.7), py - S(r * 0.7), S(12), C('#fff6c0'), q)
    label(cv, '굵은 신경', *P(0, 232), size=32, col=(1, 0.93, 0.7))
    glow_bloom(cv, 0.7, 12, 0.55); fin(cv, c.rng)


# ---------------------------------------------------------------- 13 뇌가 찌릿함으로 느낌
def brain_tingle_map(c):
    cv = c.cv; t, u = c.t, c.u
    navy_bg(cv, t, (0.5, 0.4), glow='#3a2a7a')
    cam = cam_move(cv, u, 0.95, 1.18, cx=(0, 0), cy=(30, -10), t=t, sh=0.8)
    P, S = cam.p, cam.s
    bx, by = P(0, 40); sc = S(1.15)
    brain(cv, bx, by, sc)
    # 신호가 척수 → 뇌간 → 감각 피질(정수리 쪽 다리 영역)로
    stem = brain_pt(bx, by, sc, 'stem')
    path = [(stem[0] - S(5), stem[1] + S(140)), stem, (bx + 6 * sc, by - 30 * sc), (bx + 14 * sc, by - 112 * sc)]
    path = bez(path[0], path[1], path[2], 10).tolist() + bez(path[2], (bx + 12 * sc, by - 80 * sc), path[3], 8).tolist()
    for j in range(3):
        q = (u * 1.5 + j * 0.33) % 1; p, _ = point_on(path, q); glow_dot(cv, p[0], p[1], S(10), C('#fff2a0'), 0.9)
    # 감각 띠(중심고랑 바로 뒤)
    band = [(bx + x * sc, by + y * sc) for x, y in [(20, -120), (13, -88), (1, -50), (-9, -12)]]
    glines(cv, [band], C('#ffd84a'), w=S(10), blur_r=14, k=0.45 * clamp(u * 2), core=0.35 * clamp(u * 2))
    top = brain_pt(bx, by, sc, 'sensory_leg')
    g = clamp(u * 1.8 - 0.3)
    for i in range(8):
        an = i / 8 * 6.283 + t * 2; d = S(30 + 14 * math.sin(t * 9 + i))
        sparkle(cv, top[0] + d * math.cos(an), top[1] + d * math.sin(an) * 0.8, S(10), C('#fff6c0'), g * (0.6 + 0.4 * math.sin(t * 12 + i)))
    glow_dot(cv, *top, S(30), C('#ffe06a'), 0.6 * g)
    if g > 0: label(cv, '찌릿!', top[0] + S(120), top[1] + S(10), size=34, col=(1, 0.95, 0.5))
    glow_bloom(cv, 0.7, 12, 0.55); fin(cv, c.rng)


# ---------------------------------------------------------------- 14 몇 분 안에 진정
def clock(cv, x, y, r, frac, t):
    sphere(cv, x, y, r, C('#eef2fa'), 1, 0.8, 0.4)
    sphere(cv, x, y, r * 0.86, C('#1a2030'), 1, 0.4, 0.2)
    an0 = -math.pi / 2; an1 = an0 + frac * 2 * math.pi
    poly(cv, [(x, y)] + [(x + r * 0.8 * math.cos(a), y + r * 0.8 * math.sin(a)) for a in np.linspace(an0, an1, 30)], C('#5ad8a0'), 0.55)
    stroke(cv, [(x, y), (x + r * 0.7 * math.cos(an1), y + r * 0.7 * math.sin(an1))], (1, 1, 1), max(2, r * 0.08))
    sphere(cv, x, y, r * 0.09, C('#ffffff'), 1, 0.8, 0.3)


def leg_calm_fade(c):
    cv = c.cv; t, u = c.t, c.u
    navy_bg(cv, t, (0.5, 0.55), glow='#2a6a7a', top='#0b1e2a')
    cam = cam_move(cv, u, 1.18, 0.98, cx=(60, 10), cy=(-60, -40), t=t, sh=0.4, k=0.03)
    P, S = cam.p, cam.s
    npts = leg_scene(cv, cam, t, nerve_k=0.4 + 0.6 * (1 - u))
    zaps(cv, npts, t, k=clamp(1 - u * 1.5), n=5, reach=S(50))
    for j in range(2):
        q = (t * 0.5 + j / 2) % 1; p, _ = point_on(npts, q); glow_dot(cv, p[0], p[1], S(10), C('#a0ffe0'), 0.7 * (0.4 + 0.6 * u))
    clock(cv, *P(230, -190), S(52), ease(u), t)
    glow_bloom(cv, 0.72, 10, 0.5); fin(cv, c.rng)


# ---------------------------------------------------------------- 끝
def end(c):
    cv = c.cv; t = c.T
    navy_bg(cv, t, (0.5, 0.32), glow='#4a4ab0', top='#141a44')
    cam = Cam(cv, 0, -10 + 4 * math.sin(t * 0.9), 1.03 + 0.03 * math.sin(t * 0.6))
    P, S = cam.p, cam.s
    per = 2.6; ph = (t % per) / per
    tingle = 1.0 - ease(clamp((ph - 0.25) / 0.45))
    bx, by = P(0, -140); r = S(88)
    shake_x = S(5) * math.sin(t * 40) * tingle
    # 작은 다리 두 개(오른쪽 다리가 찌릿)
    lp = []
    for s in (-1, 1):
        kick = (0.35 * math.sin(t * 22) * tingle if s > 0 else 0.0)
        hx, hy = bx + s * r * 0.38, by + r * 0.8
        fx, fy = hx + s * S(10) + S(60) * math.sin(kick) * s, hy + S(70) * math.cos(kick)
        tube(cv, [(hx, hy), (fx, fy)], S(15), C('#ffd36a') * 0.95, spec=0.6, rim=0.5)
        sphere(cv, fx + s * S(8), fy + S(6), S(18), C('#ffd36a'), 1, 0.7, 0.5, squash=0.7)
        lp.append([(hx, hy), (fx, fy)])
    if tingle > 0.05: zaps(cv, lp[1], t, k=tingle, n=4, reach=S(45), col='#fff6a0')
    buddy(cv, bx + shake_x, by, r, '#ffd36a', mouth=0.25 * tingle, eyes='squeeze' if tingle > 0.5 else ('happy' if ph > 0.7 else 'open'), squash=1 - 0.04 * tingle)
    if tingle > 0.5: label(cv, '찌릿찌릿', *P(175, -215), size=32, col=(1, 0.95, 0.5))
    for i in range(7):
        a = t * 0.9 + i * 0.9; rr = 175 + 15 * math.sin(t * 2 + i)
        sparkle(cv, *P(math.cos(a) * rr, -110 + math.sin(a) * rr * 0.5), S(7 + 5 * math.sin(t * 6 + i)), C('#fff0d0'), 0.8)
    glow_bloom(cv, 0.72, 12, 0.6); fin(cv, c.rng, vig=0.4)


SHOTS = {'leg_zap_glow': leg_zap_glow, 'crossed_legs_press': crossed_legs_press, 'nerve_squeeze_closeup': nerve_squeeze_closeup,
         'vessel_kink_hose': vessel_kink_hose, 'blood_flow_slow': blood_flow_slow, 'neuron_fuel_low': neuron_fuel_low,
         'signal_fade_out': signal_fade_out, 'leg_numb_grey': leg_numb_grey, 'pressure_release_pop': pressure_release_pop,
         'blood_rush_back': blood_rush_back, 'neuron_wake_jitter': neuron_wake_jitter, 'signal_burst_random': signal_burst_random,
         'thick_fiber_spark': thick_fiber_spark, 'brain_tingle_map': brain_tingle_map, 'leg_calm_fade': leg_calm_fade, 'end': end}
