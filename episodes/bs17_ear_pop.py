"""#17 귀가 먹먹한 진짜 이유 — 장면 모듈.
과학: 고막 안쪽 중이(공기 찬 작은 방)는 이관(유스타키오관, 약 36mm)으로 코 뒤(비인두)와 이어진다. 평소 닫혀 있다가
삼키기·하품 때 구개범장근 등이 당겨 잠깐 열리며 공기가 드나들어 압력을 맞춘다('뽁'). 비행기 오르내림·고속열차 터널에서
바깥 기압이 빨리 변하면 고막 양쪽 압력이 달라져 고막이 잘 못 떨리고 소리가 먹먹해진다. 내려갈 때는 압력 차를 거슬러 관을 열어야 해 더 힘들다.
"""
import math, numpy as np
from _kitD import *

TIS = C('#f2b8a6'); BONE = C('#f4e6cf'); AIR = C('#160a1e'); DRUM = C('#e8d9ff'); OSS = C('#fff1d6')
COCH = C('#d9a6ff'); TUBEW = C('#ff9c9c'); CYAN = C('#5fe0ff'); HI = C('#bff6ff'); MUS = C('#e8505c')

# ======================================================================= 귀 단면(앞에서 본 오른쪽 귀: 왼쪽 = 바깥, 오른쪽 = 머리 안쪽)
TUBE = resample(chaikin([(22, 44), (58, 86), (110, 132), (168, 182), (226, 226), (268, 254)], 3), 4)
def tube_r(f, open_):
    """관 반지름(벽) — 귀 쪽 뼈 부분, 좁은 협부, 코 쪽 넓어짐."""
    wall = 13 + 10 * f - 6 * math.exp(-((f - 0.33) / 0.1) ** 2)
    lum = (2.0 + 6.5 * open_) * (1 + 0.6 * f) * (1 - 0.45 * math.exp(-((f - 0.33) / 0.1) ** 2))
    return wall, lum

def drum_pts(bulge=0.0, vib=0.0):
    """고막: 비스듬한 얇은 막. bulge>0 = 안쪽(오른쪽)으로 밀림."""
    return bez((-74, -46), (-48 + 30 * bulge + vib, 2), (-52, 44), 18)

def ear_scene(cv, cam, t, bulge=0.0, vib=0.0, open_=0.0, glow=0.0, air_in=0.0, air_out=0.0, flow=0.0, dense_out=0.0, dim_bg=False):
    bgx(cv, '#221020', '#0a0408', glow='#ff9aa8', glow_xy=(0.45, 0.4), glow_r=0.8)
    # 뼈·조직 덩어리(관자뼈) — 귓길·중이·이관·비인두를 파냄
    canal = chaikin([(-420, -26), (-300, -30), (-200, -22), (-120, -30), (-70, -46), (-50, 44), (-120, 28), (-210, 24), (-300, 30), (-420, 34)], 2, closed=True)
    mid = chaikin([(-60, -58), (-20, -78), (40, -70), (52, -30), (46, 20), (30, 52), (-10, 60), (-48, 46)], 3, closed=True)
    naso = chaikin([(250, 230), (330, 200), (420, 210), (420, 420), (240, 420), (226, 290)], 2, closed=True)
    def dtis(d, P, s):
        d.rectangle([*P(*cam.p(-460, -300)), *P(*cam.p(460, 440))], fill=255)
        for poly_ in (canal, mid, naso): d.polygon([P(*cam.p(*p)) for p in poly_], fill=0)
    gshape(cv, (*cam.p(-470, -310), *cam.p(470, 450)), dtis, None, soft=cam.s(16), height=1.5, spec=0.4, rim=0.3, sss=0.45,
           colfn=lambda xx, yy: mixc(TIS, BONE, np.clip((cam.cx + (xx - cam.W / 2) / cam.z + 60) / 260, 0, 1)[..., None] * 0.7))
    # 귓바퀴(왼쪽 끝 연골)
    pin = chaikin([(-470, -200), (-400, -230), (-360, -150), (-372, -60), (-350, -34), (-430, -30), (-470, -30)], 2, closed=True)
    g_poly(cv, [cam.p(*p) for p in pin], C('#ffc1a6'), soft=cam.s(18), spec=0.45, rim=0.4, sss=0.5)
    pin2 = chaikin([(-470, 36), (-350, 40), (-360, 110), (-410, 160), (-470, 170)], 2, closed=True)
    g_poly(cv, [cam.p(*p) for p in pin2], C('#ffc1a6'), soft=cam.s(18), spec=0.45, rim=0.4, sss=0.5)
    # 공기 안쪽 은은한 빛
    glow_at(cv, *cam.p(-5, -8), cam.s(55), C('#7fb0ff') * 0.5, 0.35 + 0.25 * glow)
    glow_at(cv, *cam.p(-220, 0), cam.s(80), C('#ffb38a') * 0.35, 0.25)
    # 달팽이관 + 반고리관
    cx, cy = 112, 0
    sp = [(cx + (44 - 4.5 * a) * math.cos(a * 1.0 + 0.6), cy + (44 - 4.5 * a) * math.sin(a * 1.0 + 0.6) * 0.92) for a in np.linspace(0, 8.4, 60)]
    vtube(cv, [cam.p(*p) for p in sp], np.linspace(cam.s(11), cam.s(5), 60), COCH, spec=0.7, rim=0.5, sss=0.4)
    for (ox, oy, r, sq_) in ((96, -92, 30, 1.0), (128, -80, 26, 0.55), (72, -76, 22, 0.7)):
        ring = [(ox + r * math.cos(a), oy + r * math.sin(a) * sq_) for a in np.linspace(0, 2 * math.pi, 40)]
        vtube(cv, [cam.p(*p) for p in ring], [cam.s(5.5)] * 40, COCH * 0.95, spec=0.7, rim=0.5, sss=0.4, a=0.95)
    g_ellipse(cv, *cam.p(66, -22), cam.s(20), cam.s(16), COCH, soft=cam.s(6), spec=0.6)
    # 이관(벽 + 안쪽 공기 길)
    n = len(TUBE); fs = np.linspace(0, 1, n)
    walls = [cam.s(tube_r(f, open_)[0]) for f in fs]; lums = [cam.s(tube_r(f, open_)[1]) for f in fs]
    TP = [cam.p(*p) for p in TUBE]
    vtube(cv, TP, walls, TUBEW, spec=0.55, rim=0.4, sss=0.45)
    vtube(cv, TP, lums, AIR * 1.6 + C('#2a1030'), spec=0.3, rim=0.15, sss=0.1)
    if glow > 0:
        vtube(cv, TP, [w * 1.05 for w in walls], CYAN, a=0.28 * glow, spec=0.9, rim=0.9)
        for j in range(5):
            q = (t * 0.6 + j / 5) % 1; p_, _ = path_at(np.array(TP), q); glow_dot(cv, p_[0], p_[1], cam.s(9), HI, glow * 0.9)
    # 고막
    dp = [cam.p(*p) for p in drum_pts(bulge, vib)]
    glow_at(cv, *cam.p(-56, 0), cam.s(34), DRUM * 0.4, 0.3)
    vtube(cv, dp, [cam.s(3.6)] * len(dp), DRUM, spec=0.95, rim=0.6, sss=0.5, shin=40)
    # 이소골(망치·모루·등자)
    um = drum_pts(bulge, vib)[9]
    tube(cv, [cam.p(*um), cam.p(-40, -40), cam.p(-30, -58)], cam.s(4), OSS, spec=0.7, r1=cam.s(5))
    sphere(cv, *cam.p(-28, -60), cam.s(10), OSS, 1, 0.6, 0.35)
    g_ellipse(cv, *cam.p(-8, -56), cam.s(13), cam.s(11), OSS, soft=cam.s(4), spec=0.6)
    tube(cv, [cam.p(-4, -48), cam.p(2, -24), cam.p(10, -16)], cam.s(3.5), OSS, spec=0.7)
    stp = [cam.p(12, -16), cam.p(26, -24), cam.p(40, -20), cam.p(26, -8), cam.p(12, -16)]
    vtube(cv, stp, [cam.s(2.6)] * 5, OSS, spec=0.7)
    # 공기 입자
    if air_out > 0:
        R = np.random.default_rng(2)
        for i in range(int(14 + 40 * dense_out)):
            x = -330 + R.uniform(0, 255); y = R.uniform(-22, 24)
            x += 6 * math.sin(t * 3 + i); y += 3 * math.sin(t * 4 + i * 1.7)
            glow_dot(cv, *cam.p(x, y), cam.s(2.6), C('#ffe9b0'), 0.7 * air_out)
    if air_in > 0:
        R = np.random.default_rng(3)
        for i in range(int(6 + 22 * air_in)):
            a = R.uniform(0, 6.28); rr = math.sqrt(R.uniform(0, 1))
            x = -5 + 44 * rr * math.cos(a) + 5 * math.sin(t * 2.5 + i); y = -6 + 46 * rr * math.sin(a) + 4 * math.sin(t * 3 + i)
            glow_dot(cv, *cam.p(x, y), cam.s(2.6), HI, 0.75 * min(1, air_in * 1.5))
    if flow != 0:
        for j in range(10):
            q = ((t * 0.7 * abs(flow) + j / 10) % 1); q = q if flow > 0 else 1 - q
            p_, _ = path_at(np.array(TP), 1 - q); glow_dot(cv, p_[0], p_[1], cam.s(3.4), HI, 0.9)
    return TP

def bracket_along(cv, cam, P, frac, off=34, col=(1, 0.86, 0.2)):
    """관 옆 평행 눈금선(길이 표시)."""
    P = np.asarray(P, float); sub = sub_path(P, 0, frac)
    if sub is None: return
    d = np.gradient(sub, axis=0); nrm = np.stack([d[:, 1], -d[:, 0]], 1); nrm /= (np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-6)
    line = sub + nrm * off
    ink = Ink(cv); ink.line([cam.p(*p) for p in line], col, cam.s(4), 1.0)
    for i in (0, -1):
        a_ = line[i] - nrm[i] * 12; b_ = line[i] + nrm[i] * 12
        ink.line([cam.p(*a_), cam.p(*b_)], col, cam.s(4), 1.0)
    ink.add(2, 0.6); ink.over()

def dark(cv, k): cv *= k

# ======================================================================= 장면
def ear_cutaway_tube_glow(c):
    cv = c.cv; t = c.t; u = c.u
    e = eback(u, 1.2); sh = 2.5 * math.sin(t * 33) * (1 - u)
    cam = Cam(cv, lerp(40, 70, e) + sh, lerp(-40, -10, e), lerp(0.95, 1.12, e), lerp(-0.05, 0.0, e))
    TP = ear_scene(cv, cam, t, glow=1.0, open_=0.15, air_in=0.3)
    bracket_along(cv, cam, TUBE, ease(clamp((u - 0.1) * 1.6)), off=-40)
    p_, _ = path_at(TUBE, 0.6)
    num_pill(cv, '약 3.6cm', *cam.p(p_[0] + 120, p_[1] - 70), u, 0.45, 46)
    rings(cv, *cam.p(*TUBE[len(TUBE) // 3]), t, CYAN, n=3, rate=1.2, r0=10, maxr=cam.s(140), w=5, k=0.3)
    bloom(cv, 0.84, 10, 0.45); fin(cv, c.rng)

def middle_ear_cutaway(c):
    cv = c.cv; t = c.t; u = c.u
    cam = cam_push(cv, u, 1.9, 2.2, cx=(-40, -20), cy=(-6, -6), rot=(0.02, 0))
    vib = 2.2 * math.sin(t * 26)
    ear_scene(cv, cam, t, vib=vib, open_=0.1, air_in=0.8, air_out=0.6)
    rings(cv, *cam.p(-170, 0), t, C('#ffe3a0'), n=3, rate=1.4, r0=6, maxr=cam.s(80), w=3, k=0.4, sq=0.9)
    pop_tag(cv, '고막', *cam.p(-110, -86), u, 0.2, 32, box=(0.5, 0.35, 0.8))
    arrow(cv, *cam.p(-96, -70), *cam.p(-70, -44), (1, 0.85, 0.2), 5, sstep(0.25, 0.4, u))
    pop_tag(cv, '공기 방', *cam.p(8, 92), u, 0.5, 28, box=(0.15, 0.45, 0.7))
    bloom(cv, 0.86, 9, 0.4); fin(cv, c.rng)

def eustachian_tube_path(c):
    cv = c.cv; t = c.t; u = c.u
    e = ease(u)
    p0, _ = path_at(TUBE, 0.1); p1, _ = path_at(TUBE, 0.85)
    cam = Cam(cv, lerp(p0[0] - 20, p1[0] - 20, e), lerp(p0[1] - 10, p1[1] - 20, e), lerp(1.7, 1.45, e), lerp(0.0, -0.12, e))
    ear_scene(cv, cam, t, glow=0.9, open_=0.25, air_in=0.5, flow=-1.0)
    pt, _ = path_at(TUBE, 0.35 + 0.35 * e)
    pop_tag(cv, '이관', *cam.p(pt[0] + 70, pt[1] - 60), u, 0.25, 34, box=(0.1, 0.5, 0.65))
    nx, ny = cam.p(310, 300)
    pop_tag(cv, '코 뒤쪽', nx, ny, u, 0.55, 28, box=(0.6, 0.25, 0.35))
    bloom(cv, 0.86, 9, 0.4); fin(cv, c.rng)

def swallow_yawn(c):
    cv = c.cv; t = c.t; u = c.u
    bgx(cv, '#2b2a4a', '#0d0c1a', glow='#b8a8ff', glow_xy=(0.5, 0.45), glow_r=0.7)
    bokeh(cv, 27, 12, t, ['#d8d0ff', '#ffffff', '#ffd8f0'], r=(10, 30), a=0.13, drift=(4, -8))
    cam = cam_push(cv, u, 1.0, 1.1, cx=(0, 0), cy=(10, 0))
    o = math.sin(clamp(u * 1.3) * math.pi) ** 0.7
    x, y = cam.p(0, 20); r = cam.s(130)
    face(cv, x, y, r, t, 'yawn', a_mouth=o, sq=1 + 0.06 * o)
    # 하품 손(입 가리기 직전)
    # 양쪽 귀에서 '열림' 빛
    for s_ in (-1, 1):
        ex, ey = x + s_ * r * 0.98, y + r * 0.08
        ring_once(cv, ex, ey, (t * 1.5 + (s_ > 0) * 0.5) % 1, CYAN, maxr=r * 0.7, w=4, k=0.8 * o + 0.2)
        glow_at(cv, ex, ey, r * 0.25, CYAN * 0.6, 0.4 * o)
    ink = Ink(cv); ink.text(x + r * 1.05, y - r * 0.95, '하~암', cam.s(34), (1, 1, 1), sstep(0.15, 0.3, u), 4); ink.over()
    bloom(cv, 0.88, 10, 0.35); fin(cv, c.rng)

def tube_cross(cv, cam, t, open_, pull, strain=0.0, press=0.0, air=0.0):
    """이관 가로 단면: 위·안쪽 연골(갈고리) + 바깥쪽 근육(구개범장근)이 벽을 당기면 틈이 열림."""
    bgx(cv, '#2a1020', '#0c0408', glow='#ff8aa0', glow_xy=(0.5, 0.45), glow_r=0.7)
    jit = strain * 3 * math.sin(t * 47)
    # 주변 점막 덩어리
    g_ellipse(cv, *cam.p(0, 10), cam.s(230), cam.s(200), TUBEW, soft=cam.s(40), spec=0.4, rim=0.35, sss=0.5)
    # 공기 틈(관 속)
    w = 70 + 0 * open_; h = 5 + 42 * open_
    def dl(d, P, s):
        pts = [cam.p(-w * math.cos(a) + 10 * open_ * math.cos(a), h * math.sin(a) * (1 if math.sin(a) > 0 else 1.0)) for a in np.linspace(0, 2 * math.pi, 40)]
        d.polygon([P(*p) for p in pts], fill=255)
    gshape(cv, (*cam.p(-90, -60), *cam.p(90, 60)), dl, C('#2a0c1c'), soft=cam.s(5), height=-1.2, spec=0.3, rim=0.1)
    if air > 0:
        R = np.random.default_rng(4)
        for i in range(14):
            q = (t * 0.8 + i / 14) % 1; x = -60 + 120 * R.uniform(); y = (q - 0.5) * 2 * h * 0.8
            glow_dot(cv, *cam.p(x, y), cam.s(3), HI, air * 0.9)
    # 연골(위·안쪽 갈고리)
    cart = [(-150, 40), (-160, -40), (-120, -96), (-40, -112), (50, -100), (60, -78), (-30, -86), (-104, -70), (-124, -20), (-112, 40)]
    g_poly(cv, [cam.p(*p) for p in chaikin(cart, 2, closed=True)], C('#dfe8ff'), soft=cam.s(12), spec=0.75, rim=0.5, sss=0.35)
    # 근육(바깥쪽, 오른쪽 아래로 뻗음) — 당기면 짧고 굵어짐
    k = clamp(pull)
    a0 = (74 + 20 * open_ + jit, 0); a1 = (250 - 40 * k, 150 + 10 * k)
    pts = [a0, ((a0[0] + a1[0]) / 2, (a0[1] + a1[1]) / 2 - 10), a1]
    rads = [cam.s(14), cam.s(30 + 12 * k), cam.s(18)]
    P = resample(chaikin([cam.p(*p) for p in pts], 2), 4)
    rr = np.interp(np.linspace(0, 1, len(P)), [0, 0.5, 1], rads)
    vtube(cv, P, rr, MUS * (1 + 0.15 * k), spec=0.6, rim=0.45, sss=0.4)
    ink = Ink(cv)
    for j in range(9):
        f = 0.1 + j * 0.09 + 0.02 * k * math.sin(t * 20)
        p_, d_ = path_at(np.array(P), f); nrm = np.array([-d_[1], d_[0]]); rad = np.interp(f, [0, 0.5, 1], rads) * 0.8
        ink.line([tuple(p_ - nrm * rad), tuple(p_ + nrm * rad)], (1, 0.75, 0.75), 2, 0.5)
    ink.over(0.6)
    if k > 0.1:
        e_, _ = path_at(np.array(P), 0.85); arrow(cv, e_[0] - cam.s(40), e_[1] - cam.s(25), e_[0] + cam.s(10), e_[1] + cam.s(5), (1, 0.85, 0.2), 6, k)
    if press > 0:
        for an in np.linspace(0, 2 * math.pi, 8, endpoint=False):
            r0 = 230 - 20 * math.sin(t * 6 + an); r1 = 150
            arrow(cv, *cam.p(r0 * math.cos(an), r0 * math.sin(an) * 0.85), *cam.p(r1 * math.cos(an), r1 * math.sin(an) * 0.85), (1, 0.45, 0.35), 7, press)

def tensor_muscle_open(c):
    cv = c.cv; t = c.t; u = c.u
    cam = cam_push(cv, u, 1.0, 1.12, cx=(30, 20), cy=(0, 10), rot=(0.03, 0))
    k = sstep(0.1, 0.6, u)
    tube_cross(cv, cam, t, open_=k, pull=k, air=k)
    pop_tag(cv, '근육', *cam.p(250, 70), u, 0.15, 32, box=(0.8, 0.22, 0.3))
    pop_tag(cv, '열림!', *cam.p(0, 110), u, 0.6, 30, box=(0.1, 0.5, 0.65))
    bloom(cv, 0.88, 9, 0.35); fin(cv, c.rng)

def gauge(cv, x, y, R, val, t, label, col=(1, 0.86, 0.2)):
    """압력 바늘 계기(val 0..1)."""
    g_ellipse(cv, x, y, R, R, C('#f4f4f8'), soft=R * 0.15, spec=0.7, rim=0.3, amb=0.55)
    ink = Ink(cv)
    ink.arc(x, y, R * 0.8, 150, 210, (0.3, 0.6, 1.0), R * 0.12, 0.9); ink.arc(x, y, R * 0.8, 210, 330, (0.4, 0.85, 0.4), R * 0.12, 0.9); ink.arc(x, y, R * 0.8, 330, 390, (1, 0.4, 0.3), R * 0.12, 0.9)
    an = math.radians(150 + 240 * clamp(val))
    ink.line([(x, y), (x + R * 0.72 * math.cos(an), y + R * 0.72 * math.sin(an))], (0.15, 0.12, 0.15), max(3, R * 0.07))
    ink.ellipse(x, y, R * 0.1, R * 0.1, (0.15, 0.12, 0.15))
    ink.text(x, y + R * 0.5, label, R * 0.32, (0.15, 0.15, 0.2))
    ink.over()

def air_equalize(c):
    cv = c.cv; t = c.t; u = c.u
    cam = cam_push(cv, u, 1.35, 1.5, cx=(20, 30), cy=(40, 40))
    ear_scene(cv, cam, t, open_=0.9, air_in=0.4 + 0.5 * u, air_out=0.6, flow=1.0, glow=0.4)
    e = ease(clamp(u * 1.3))
    gauge(cv, 120, 90, 60, 0.5, t, '밖')
    gauge(cv, 300, 90, 60, lerp(0.15, 0.5, e) + 0.01 * math.sin(t * 9), t, '안')
    ink = Ink(cv); ink.text(210, 92, '=' if e > 0.9 else '→', 46, (1, 1, 1), 1, 4); ink.over()
    pop_tag(cv, '압력 맞춤', 600, 480, u, 0.5, 30, box=(0.1, 0.5, 0.65))
    bloom(cv, 0.86, 9, 0.4); fin(cv, c.rng)

def pop_burst(c):
    cv = c.cv; t = c.t; u = c.u
    ph = clamp(u / 0.35)
    snap = 1 - eout(ph); wob = 0.25 * math.sin(t * 40) * math.exp(-t * 4) if ph >= 1 else 0
    sh = 6 * math.exp(-((u - 0.35) / 0.06) ** 2) * math.sin(t * 60)
    cam = Cam(cv, -54 + sh, 0, lerp(3.0, 3.3, ease(u)))
    ear_scene(cv, cam, t, bulge=-0.8 * snap + wob, open_=0.6 * (1 - snap), air_in=0.8, air_out=0.6)
    dx, dy = cam.p(-56, 0)
    if ph >= 1:
        q = clamp((u - 0.35) / 0.5)
        ring_once(cv, dx, dy, q, C('#fff0b0'), maxr=cam.s(120), w=7, k=1.0)
        ring_once(cv, dx, dy, clamp(q * 1.4 - 0.2), CYAN, maxr=cam.s(90), w=5, k=0.8)
        ink = Ink(cv)
        for k_ in range(10):
            an = k_ / 10 * 6.28; r0 = cam.s(30 + 60 * q); r1 = r0 + cam.s(24) * (1 - q)
            ink.line([(dx + r0 * math.cos(an), dy + r0 * math.sin(an)), (dx + r1 * math.cos(an), dy + r1 * math.sin(an))], (1, 0.95, 0.6), 6, 1 - q)
        ink.add(2, 0.8); ink.over()
        sc = bounce_in(clamp(q * 2.5))
        ink = Ink(cv); ink.text(dx + 150, dy - 120, '뽁!', 110 * sc, (1, 0.86, 0.2), 1, 9); ink.over()
    bloom(cv, 0.84, 10, 0.45); fin(cv, c.rng)

def sky(cv, t, top='#3d8fe0', bot='#bfe6ff', speed=(0, 0), seed=5, n=9, cloud_a=0.95):
    bgx(cv, top, bot, glow='#fff6d8', glow_xy=(0.8, 0.15), glow_r=0.5)
    H, W = cv.shape[:2]; R = np.random.default_rng(seed)
    for i in range(n):
        depth = R.uniform(0.4, 1.0); s = 40 + 60 * depth
        x = (R.uniform(0, W + 300) + speed[0] * depth * t) % (W + 300) - 150
        y = (R.uniform(0, H + 200) + speed[1] * depth * t) % (H + 200) - 100
        pts = [(x + s * dx, y + s * dy, s * r) for dx, dy, r in ((-0.6, 0.1, 0.45), (0, -0.15, 0.6), (0.6, 0.05, 0.5), (0.2, 0.25, 0.4), (-0.25, 0.25, 0.4))]
        g_blobs(cv, pts, C('#ffffff'), soft=s * 0.18, spec=0.15, rim=0.35, sss=0.6, a=cloud_a * (0.55 + 0.45 * depth), amb=0.75, rimcol=C('#dff2ff'))

def airplane(cv, x, y, s, ang, t, col=None):
    col = C('#f6f8fc') if col is None else col
    ca, sa = math.cos(ang), math.sin(ang)
    def P(a, b): return (x + (a * ca - b * sa) * s, y + (a * sa + b * ca) * s)
    shadow(cv, *P(0, 0.9), s * 1.0, s * 0.08, 0.0, 6)
    wing_far = [P(0.15, -0.05), P(-0.25, -0.55), P(-0.4, -0.55), P(-0.2, -0.05)]
    g_poly(cv, wing_far, col * 0.8, soft=s * 0.05, spec=0.6, rim=0.3)
    tail = [P(-0.85, -0.05), P(-1.08, -0.5), P(-0.95, -0.5), P(-0.68, -0.05)]
    g_poly(cv, tail, C('#4f7cff'), soft=s * 0.05, spec=0.7, rim=0.3)
    body = [P(1.05, 0.0), P(0.95, -0.1), P(0.6, -0.14), P(-0.8, -0.12), P(-1.05, -0.06), P(-1.05, 0.04), P(-0.8, 0.12), P(0.6, 0.14), P(0.95, 0.1)]
    g_poly(cv, chaikin(body, 2, closed=True), col, soft=s * 0.1, height=1.5, spec=0.8, rim=0.4, sss=0.2, amb=0.45)
    ink = Ink(cv)
    for k in range(9):
        wx, wy = P(0.55 - k * 0.14, -0.03); ink.ellipse(wx, wy, s * 0.028, s * 0.035, (0.2, 0.35, 0.6))
    ink.line([P(-0.9, 0.04), P(0.85, 0.04)], (0.3, 0.5, 1.0), max(2, s * 0.025), 0.9)
    ink.over()
    wing = [P(0.2, 0.05), P(-0.3, 0.62), P(-0.45, 0.62), P(-0.25, 0.05)]
    g_poly(cv, wing, col * 0.95, soft=s * 0.05, spec=0.7, rim=0.3)
    g_ellipse(cv, *P(-0.1, 0.25), s * 0.1, s * 0.05, C('#c9d2e0'), soft=s * 0.03, spec=0.6)

def cabin_pressure_gauge(c):
    cv = c.cv; t = c.t; u = c.u; H, W = cv.shape[:2]
    sky(cv, t, speed=(-160, 0))
    cam = cam_push(cv, u, 1.0, 1.06)
    # 비행 경로(오르고 내림)
    path = [(60 + 600 * q, 380 - 300 * math.sin(math.pi * q)) for q in np.linspace(0, 1, 40)]
    ink = Ink(cv); ink.line(path, (1, 1, 1), 4, 0.6); ink.over()
    q = clamp(u * 1.05); px = 60 + 600 * q; py = 380 - 300 * math.sin(math.pi * q)
    ang = math.atan2(-300 * math.pi * math.cos(math.pi * q), 600)
    airplane(cv, px, py, 70, ang, t)
    gauge(cv, 610, 450, 70, 0.5 + 0.38 * math.sin(math.pi * q) * (1 if q < 0.5 else 1) - 0.0, t, '기압')
    pop_tag(cv, '기압 변화', 150, 80, u, 0.3, 32, box=(0.15, 0.4, 0.75))
    bloom(cv, 0.95, 9, 0.25); fin(cv, c.rng, 0.3)

def pressure_imbalance(c):
    cv = c.cv; t = c.t; u = c.u
    cam = cam_push(cv, u, 1.8, 2.0, cx=(-80, -60), cy=(0, 0))
    b = 0.7 * sstep(0.1, 0.6, u)
    ear_scene(cv, cam, t, bulge=b, open_=0.0, air_in=0.25, air_out=1.0, dense_out=1.0)
    for k_, yy in enumerate((-30, 0, 30)):
        x0 = -190 + 8 * math.sin(t * 6 + k_)
        arrow(cv, *cam.p(x0, yy * 0.6), *cam.p(x0 + 70, yy * 0.6), (1, 0.45, 0.35), 8, 0.95)
    arrow(cv, *cam.p(20, 0), *cam.p(-8, 0), (0.5, 0.8, 1), 4, 0.8)
    # 닫힌 관 표시
    tx, ty = cam.p(*TUBE[6])
    ink = Ink(cv); ink.line([(tx - 14, ty - 14), (tx + 14, ty + 14)], (1, 0.3, 0.3), 6); ink.line([(tx - 14, ty + 14), (tx + 14, ty - 14)], (1, 0.3, 0.3), 6); ink.over()
    pop_tag(cv, '밖', *cam.p(-200, -60), u, 0.15, 32, box=(0.85, 0.3, 0.25))
    pop_tag(cv, '안', *cam.p(10, -100), u, 0.3, 32, box=(0.2, 0.45, 0.75))
    bloom(cv, 0.86, 9, 0.4); fin(cv, c.rng)

def eardrum_stiff(c):
    cv = c.cv; t = c.t; u = c.u
    cam = cam_push(cv, u, 2.7, 3.0, cx=(-70, -62), cy=(-4, 0), rot=(0.0, 0.02))
    vib = 0.6 * math.sin(t * 26)
    ear_scene(cv, cam, t, bulge=0.75, vib=vib, air_out=0.8, dense_out=0.8, air_in=0.2)
    rings(cv, *cam.p(-150, 0), t, C('#ffe3a0'), n=3, rate=1.4, r0=6, maxr=cam.s(80), w=3, k=0.5, sq=0.9)
    # 팽팽한 긴장(빨간 빛)
    dp = [cam.p(*p) for p in drum_pts(0.75, vib)]
    vtube(cv, dp, [cam.s(5)] * len(dp), C('#ff5a5a'), a=0.35 + 0.15 * math.sin(t * 10), spec=0.9, rim=0.9)
    # 평소 떨림(흐린 유령선)
    gp = [cam.p(*p) for p in drum_pts(0.0, 6 * math.sin(t * 26))]
    ink = Ink(cv); ink.line(gp, (1, 1, 1), 2, 0.35); ink.over()
    pop_tag(cv, '팽팽', *cam.p(-20, -50), u, 0.3, 32, box=(0.85, 0.25, 0.25))
    bloom(cv, 0.86, 9, 0.4); fin(cv, c.rng)

def muffled_soundwave(c):
    cv = c.cv; t = c.t; u = c.u; H, W = cv.shape[:2]
    bgx(cv, '#1b2238', '#080a14', glow='#8aa0ff', glow_xy=(0.5, 0.45), glow_r=0.7)
    cam = cam_push(cv, u, 1.0, 1.08, cx=(0, 20), cy=(0, 0))
    # 왼쪽 또렷한 소리 → 오른쪽 귀(먹먹)
    xs = np.linspace(-360, 100, 120)
    sharp = [cam.p(x, -80 + 70 * math.sin(x * 0.06 - t * 12) * (0.6 + 0.4 * math.sin(x * 0.013 - t * 3))) for x in xs]
    ink = Ink(cv); ink.line(sharp, (1, 0.85, 0.3), cam.s(6)); ink.add(4, 0.7); ink.over()
    xs2 = np.linspace(100, 360, 60)
    soft = [cam.p(x, -80 + 18 * math.sin(x * 0.03 - t * 6)) for x in xs2]
    ink = Ink(cv); ink.line(soft, (0.6, 0.65, 0.8), cam.s(8), 0.7); ink.over(4)
    # 귀 앞 뿌연 구름
    for j in range(5):
        q = (t * 0.3 + j / 5) % 1
        g_ellipse(cv, *cam.p(110 + 40 * math.sin(j * 2 + t), -80 + 50 * math.cos(j * 1.7 + t)), cam.s(40 + 10 * q), cam.s(34), C('#c8d0e8'), soft=cam.s(14), spec=0.1, a=0.35, amb=0.8)
    x, y = cam.p(205, 115); r = cam.s(100)
    face(cv, x, y, r, t, 'wince', tilt=0.08 * math.sin(t * 2))
    for s_ in (-1, 1):
        g_ellipse(cv, x + s_ * r * 1.02, y + r * 0.08, r * 0.2, r * 0.26, C('#8fa0c8'), soft=4, spec=0.3, a=0.6)
    pop_tag(cv, '먹먹~', x - r * 1.6, y - r * 0.2, u, 0.4, 32, box=(0.35, 0.4, 0.6))
    bloom(cv, 0.86, 9, 0.35); fin(cv, c.rng)

def plane_descent(c):
    cv = c.cv; t = c.t; u = c.u; H, W = cv.shape[:2]
    sky(cv, t, '#5a6fb0', '#f3c7a0', speed=(-220, -140), seed=11, n=10)
    sh = 2 * math.sin(t * 17)
    airplane(cv, 360 + 20 * math.sin(t * 0.8), 230 + sh, 150, 0.26 + 0.02 * math.sin(t * 2), t)
    # 바깥 공기 압력 커짐(사방에서 누르는 화살)
    k = sstep(0.1, 0.7, u)
    for an in np.linspace(0, 2 * math.pi, 8, endpoint=False):
        r0 = 300 - 18 * math.sin(t * 6 + an); r1 = 240
        arrow(cv, 360 + r0 * math.cos(an), 240 + r0 * math.sin(an) * 0.7, 360 + r1 * math.cos(an), 240 + r1 * math.sin(an) * 0.7, (1, 0.45, 0.35), 7, k)
    ink = Ink(cv)
    for j in range(8):
        q = (t * 2 + j / 8) % 1; x = 640 - q * 300; y = 60 + j * 50
        ink.line([(x, y - 40 + q * 0), (x + 60, y - 40 - 18)], (1, 1, 1), 2, 0.5 * (1 - q))
    ink.over()
    pop_tag(cv, '하강', 110, 470, u, 0.3, 34, box=(0.85, 0.3, 0.25))
    arrow(cv, 110, 400, 110, 440, (1, 1, 1), 6, 0.9)
    bloom(cv, 0.95, 9, 0.25); fin(cv, c.rng, 0.3)

def tube_push_open(c):
    cv = c.cv; t = c.t; u = c.u
    cam = cam_push(cv, u, 1.05, 1.15, cx=(20, 40), cy=(0, 10), rot=(-0.02, 0.0))
    k = sstep(0.55, 0.9, u)
    tube_cross(cv, cam, t, open_=0.6 * k, pull=0.5 + 0.5 * sstep(0.05, 0.4, u), strain=1 - k, press=1 - 0.6 * k, air=k)
    pop_tag(cv, '압력 차', *cam.p(0, -170), u, 0.15, 32, box=(0.85, 0.3, 0.25))
    pop_tag(cv, '영차!', *cam.p(260, 40), u, 0.25, 28, box=(0.8, 0.22, 0.3))
    bloom(cv, 0.88, 9, 0.35); fin(cv, c.rng)

def train(cv, x, y, s, t):
    """옆에서 본 고속열차(오른쪽으로 달림). (x,y)=앞코 끝."""
    nose = [(x, y), (x - s * 0.15, y - s * 0.22), (x - s * 0.55, y - s * 0.36), (x - s * 4, y - s * 0.38), (x - s * 4, y + s * 0.12), (x - s * 0.3, y + s * 0.12)]
    g_poly(cv, chaikin(nose, 2, closed=True), C('#f6f7fb'), soft=s * 0.08, height=1.5, spec=0.85, rim=0.4, amb=0.45)
    ink = Ink(cv); ink.line([(x - s * 0.2, y - s * 0.02), (x - s * 4, y - s * 0.04)], (0.2, 0.45, 1.0), s * 0.05)
    ink.polygon([(x - s * 0.22, y - s * 0.2), (x - s * 0.55, y - s * 0.31), (x - s * 0.7, y - s * 0.31), (x - s * 0.6, y - s * 0.17)], (0.1, 0.15, 0.25))
    for k in range(10):
        wx = x - s * (0.95 + k * 0.3); ink.rrect(wx, y - s * 0.28, wx + s * 0.18, y - s * 0.17, s * 0.03, (0.12, 0.18, 0.3))
    ink.over()

def train_tunnel_wave(c):
    cv = c.cv; t = c.t; u = c.u; H, W = cv.shape[:2]
    bgx(cv, '#7fb6e8', '#d8ecff', glow='#fff4d8', glow_xy=(0.2, 0.2), glow_r=0.5)
    cam = cam_push(cv, u, 1.0, 1.08, cx=(0, 30), cy=(0, 0))
    # 산 + 터널 입구
    hill = [(-60, 560), (-60, 250), (100, 160), (300, 120), (480, 150), (700, 230), (800, 300), (800, 560)]
    g_poly(cv, chaikin(hill, 2), C('#5fae6a'), soft=30, spec=0.25, rim=0.3, sss=0.3, amb=0.5)
    tx = 470; ty = 400
    def dport(d, P, s): d.rounded_rectangle([*P(tx - 10, ty - 190), *P(tx + 220, ty + 20)], 90 * s, fill=255)
    gshape(cv, (tx - 10, ty - 190, tx + 220, ty + 20), dport, C('#9aa0a8'), soft=12, spec=0.4, rim=0.3)
    g_rrect(cv, tx + 14, ty - 168, tx + 196, ty + 20, 80, C('#0e0f14'), soft=10, height=-1, spec=0.1)
    # 선로
    ink = Ink(cv); ink.line([(-10, ty + 12), (W + 10, ty + 12)], (0.3, 0.25, 0.22), 8); ink.over()
    # 압력파(터널 안 앞쪽으로 퍼짐)
    k = sstep(0.0, 0.5, u)
    for j in range(4):
        q = (t * 1.3 + j / 4) % 1
        xw = tx + 40 + q * 220
        if xw < W:
            ink = Ink(cv); ink.arc(xw, ty - 70, 90, -60, 60, (0.5, 0.9, 1.0), 6, (1 - q) * k); ink.add(3, 0.9); ink.over()
    # 열차(들어가는 중)
    nx = lerp(150, 560, ease(u))
    train(cv, nx, ty - 40, 120, t)
    # 터널이 열차 앞쪽을 가림(입구 앞 벽)
    if nx > tx + 14:
        pass
    ink = Ink(cv)
    for j in range(10):
        q = (t * 3 + j / 10) % 1; x = nx - 200 - q * 400; y = ty - 120 + j * 10
        ink.line([(x, y), (x - 80, y)], (1, 1, 1), 2, 0.6 * (1 - q))
    ink.over()
    pop_tag(cv, '터널', tx + 105, ty - 230, u, 0.3, 32, box=(0.15, 0.4, 0.75))
    bloom(cv, 0.95, 9, 0.25); fin(cv, c.rng, 0.3)

def eardrum_balance_glow(c):
    cv = c.cv; t = c.t; u = c.u
    cam = cam_push(cv, u, 2.4, 2.6, cx=(-70, -60), cy=(-4, -4))
    b = 0.55 + 0.12 * math.sin(t * 5)
    ear_scene(cv, cam, t, bulge=b, air_out=1.0, dense_out=1.0, air_in=0.25)
    dp = [cam.p(*p) for p in drum_pts(b)]
    vtube(cv, dp, [cam.s(6)] * len(dp), C('#ffd34d'), a=0.35 + 0.2 * math.sin(t * 6), spec=0.9, rim=0.9)
    for yy in (-24, 0, 24):
        arrow(cv, *cam.p(-150, yy * 0.8), *cam.p(-90, yy * 0.8), (1, 0.45, 0.35), 9, 1)
        arrow(cv, *cam.p(30, yy * 0.8), *cam.p(0, yy * 0.8), (0.5, 0.8, 1), 5, 1)
    pop_tag(cv, '안팎 압력 차', *cam.p(-60, -70), u, 0.25, 32, box=(0.85, 0.3, 0.25))
    bloom(cv, 0.86, 9, 0.4); fin(cv, c.rng)

def end(c):
    cv = c.cv; t = c.T if c.end else c.t
    bgx(cv, '#3d5f93', '#0f1a32', glow='#a8d4ff', glow_xy=(0.5, 0.3), glow_r=0.6)
    bokeh(cv, 81, 14, t, ['#ffffff', '#ffe6a0', '#d0f0ff'], r=(8, 26), a=0.22, drift=(4, -10))
    ph = (t * 1.8) % 1; hop = abs(math.sin(math.pi * ph)); land = math.exp(-(min(ph, 1 - ph) / 0.07) ** 2)
    sq = 1 - 0.1 * land + 0.04 * hop
    x, y, r = 360, 200 - 26 * hop, 95
    # 머리 주위를 도는 작은 비행기(뒤쪽 반)
    an = t * 2.2
    def plane_at(front):
        px, py = x + 175 * math.cos(an), y + 15 + 115 * math.sin(an)
        if (math.sin(an) > 0) == front: airplane(cv, px, py, 46, 0.0 if math.cos(an) < 0 else math.pi, t) if False else airplane(cv, px, py, 46, -math.atan2(60 * math.cos(an), -175 * math.sin(an)) * 0 + (math.pi if math.sin(an) < 0 else 0), t)
    plane_at(False)
    face(cv, x, y, r, t, 'happy', sq=sq, a_mouth=hop)
    for s_ in (-1, 1):
        ex, ey = x + s_ * r * 0.98, y + r * 0.08 * sq
        ring_once(cv, ex, ey, (t * 1.2 + (s_ > 0) * 0.5) % 1, C('#ffffff'), maxr=60, w=3, k=0.8)
    plane_at(True)
    ink = Ink(cv); ink.text(x + r * 1.25, y - r * 0.9, '뽁!', 46 + 6 * hop, (1, 0.86, 0.2), 1, 6); ink.over()
    sparkles(cv, x, y, t, 8, 190, 120, 14)
    bloom(cv, 0.9, 10, 0.3); fin(cv, c.rng)

SHOTS = {'ear_cutaway_tube_glow': ear_cutaway_tube_glow, 'middle_ear_cutaway': middle_ear_cutaway, 'eustachian_tube_path': eustachian_tube_path,
         'swallow_yawn': swallow_yawn, 'tensor_muscle_open': tensor_muscle_open, 'air_equalize': air_equalize, 'pop_burst': pop_burst,
         'cabin_pressure_gauge': cabin_pressure_gauge, 'pressure_imbalance': pressure_imbalance, 'eardrum_stiff': eardrum_stiff,
         'muffled_soundwave': muffled_soundwave, 'plane_descent': plane_descent, 'tube_push_open': tube_push_open,
         'train_tunnel_wave': train_tunnel_wave, 'eardrum_balance_glow': eardrum_balance_glow, 'end': end}
