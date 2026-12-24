"""#7 재채기할 때 눈이 감기는 이유 — 장면 모듈.
속설(눈알 튀어나옴) → 코 점막·꽃가루 → 삼차신경 → 숨뇌 재채기 중추 → 들숨·압력·폭발 → 침방울 4만 개
→ 눈둘레근 → 질끈 → 보호설(방패) → 눈 뜨고도 가능 → 눈알 안전.
"""
import math, numpy as np
from PIL import Image, ImageFilter
from _kitA import *

SKIN = '#f0b296'


def cool_bg(cv, t, glow_xy=(0.5, 0.45), glow='#1f7aa8', top='#0b2436', bot='#03090f'):
    bgx(cv, top, bot, glow=glow, glow_xy=glow_xy, glow_r=0.8)
    bokeh(cv, 81, 14, t, ['#6ad8ff', '#9affe0', '#a8b8ff'], r=(10, 34), a=0.1)


def spring_coil(cv, x0, y0, x1, y1, n=7, w=4, col=(0.85, 0.85, 0.9)):
    dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy) + 1e-6; nx, ny = -dy / L, dx / L; amp = 10
    pts = [(x0 + dx * q + nx * amp * math.sin(q * n * 2 * math.pi), y0 + dy * q + ny * amp * math.sin(q * n * 2 * math.pi)) for q in np.linspace(0, 1, n * 8)]
    stroke(cv, pts, col, w)


def sneeze_env(t, t0, rise=0.08, dec=0.45):
    a = t - t0
    if a < 0: return 0.0
    return min(1, a / rise) * math.exp(-max(0, a - rise) / dec)


# ---------------------------------------------------------------- 0 훅: 눈알이 튀어나온다?
def eyeball_pop_myth(c):
    cv = c.cv; t, u = c.t, c.u
    cool_bg(cv, t, (0.5, 0.62))
    cam = cam_move(cv, u, 1.0, 1.12, cy=(20, 40), t=t, sh=2.0)
    P, S = cam.p, cam.s
    x, y = P(0, 150); r = S(112)
    hit = 0.03; e = sneeze_env(u, hit, 0.05, 0.5)   # 첫 프레임 직후 바로 '에취!' → 첫 움직임 0.2초 안
    puff(cv, x + r * 0.1, y + r * 0.3, 0.8, 0.45, clamp((u - hit) * 1.6), seed=3, dist=S(230), size=S(22), a=0.6, col='#cfeeff')
    buddy(cv, x, y, r * (1 + 0.06 * e), '#8fd4ff', mouth=0.55 * e + 0.1, eyes='none', squash=1 - 0.08 * e)
    # 장난감처럼 '뿅' 튀어나오는 눈알(상상 속 장면)
    pop = spring(clamp((u - hit) * 1.5), 7, 3.2)
    for s in (-1, 1):
        ex, ey = x + s * r * 0.34, y - r * 0.12
        tx, ty = ex + s * S(85) * pop, ey - S(72) * pop
        if pop > 0.05: spring_coil(cv, ex, ey, tx, ty, n=6, w=max(2, S(4)))
        ink_r = r * 0.2
        sphere(cv, ex, ey, ink_r * 0.95, C('#2a1a20'), 1, 0.2, 0.1)
        eyeball(cv, tx, ty, ink_r * (1 + 0.5 * pop), look=(-s * 0.3, 0.3), iris='#3f8fd8')
    q = clamp((u - 0.35) * 2)
    if q > 0:
        for s, xx in ((-1, -175), (1, 175)):
            gtext(cv, '?', *P(xx, 45 + 10 * math.sin(t * 5 + s)), int(S(80) * spring(q, 8, 4)), C('#ffe04a'), a=q)
    glow_bloom(cv, 0.7, 12, 0.55); fin(cv, c.rng)


# ---------------------------------------------------------------- 1 근거 없는 속설(도장)
def myth_stamp_crack(c):
    cv = c.cv; t, u = c.t, c.u
    cool_bg(cv, t, (0.5, 0.45))
    slam = 0.28; hit = u >= slam
    sh_ = 7 * math.exp(-max(0, u - slam) * 12) if hit else 0
    cam = cam_move(cv, u, 1.1, 1.0, t=t, sh=0.5)
    cam.cx += sh_ * math.sin(t * 60); cam.cy += sh_ * math.cos(t * 53)
    P, S = cam.p, cam.s
    ex, ey = P(0, 10)
    eyeball(cv, ex, ey, S(125), look=(0.25 * math.sin(t * 2), -0.1))
    if hit:
        q = (u - slam) / (1 - slam)
        ring(cv, ex, ey, S(140 + 260 * eout(q * 2)), S(8), C('#ff6a5a'), 0.7 * (1 - clamp(q * 2)))
    sc = 2.2 - 1.2 * eout(clamp(u / slam)) if not hit else 1 + 0.12 * math.exp(-(u - slam) * 10) * math.cos((u - slam) * 40)
    a = clamp(u / slam * 1.5)
    bw, bh = S(170) * sc, S(70) * sc; cx_, cy_ = P(0, 30)
    panel(cv, cx_ - bw, cy_ - bh, cx_ + bw, cy_ + bh, S(18) * sc, '#ff4a3a', '#c81e1e', a=0.92 * a, bevel=0.35)
    panel(cv, cx_ - bw + S(10) * sc, cy_ - bh + S(10) * sc, cx_ + bw - S(10) * sc, cy_ + bh - S(10) * sc, S(12) * sc, '#ff6a5a', '#e02a2a', a=0.9 * a, bevel=0.15)
    gtext(cv, '속설', cx_, cy_, int(S(92) * sc), C('#ffffff'), a=a, shadow=0.4)
    glow_bloom(cv, 0.72, 10, 0.5); fin(cv, c.rng)


# ---------------------------------------------------------------- 2 눈이 왜 저절로 감길까(천천히 감김)
def eyelid_close_slow(c):
    cv = c.cv; t, u = c.t, c.u
    cool_bg(cv, t, (0.5, 0.45), glow='#2a5a8a')
    cam = cam_move(cv, u, 0.95, 1.18, cy=(0, 0), t=t, sh=0.6)
    P, S = cam.p, cam.s
    op = 1 - 0.92 * ease(clamp((u - 0.1) / 0.85))
    eye_almond(cv, *P(0, 0), S(165), open_=op, look=(0.0, 0.05), skin=SKIN, iris='#4a7fc0', patch='soft')
    glow_bloom(cv, 0.75, 10, 0.4); fin(cv, c.rng)


# ---------------------------------------------------------------- 3 코 점막에 꽃가루
def mucosa(cv, cam, t, flash_x=None, flash_k=0.0):
    P, S = cam.p, cam.s
    surf = lambda wx: 70 + 14 * np.sin(wx * 0.018 + 0.5) + 6 * np.sin(wx * 0.05)
    xs = np.linspace(-520, 520, 80)
    top = [P(x, surf(x)) for x in xs]
    # 점막층(분홍) + 아래 조직
    poly(cv, top + [(W + 50, H + 50), (-50, H + 50)], C('#d95a6e'), 1.0)
    poly(cv, [(x, y + S(18)) for x, y in top] + [(W + 50, H + 50), (-50, H + 50)], C('#b8405a'), 1.0, blur_r=S(6))
    poly(cv, [(x, y + S(70)) for x, y in top] + [(W + 50, H + 50), (-50, H + 50)], C('#8a2a46'), 1.0, blur_r=S(10))
    # 점막 세포(위층 둥근 세포 줄)
    for x in np.arange(-520, 520, 26):
        px, py = P(x, surf(x) + 14); sphere(cv, px, py, S(13), C('#f07a8a'), 0.9, 0.55, 0.5, None, 0.45, squash=0.85)
    # 신경 끝(노랑 가지)
    ink = Ink(cv)
    for bx in np.arange(-480, 520, 120):
        base = P(bx, surf(bx) + 120); tip1 = P(bx - 25, surf(bx - 25) + 22); tip2 = P(bx + 30, surf(bx + 30) + 24); mid = P(bx, surf(bx) + 60)
        on = flash_k * math.exp(-((bx - flash_x) / 90) ** 2) if flash_x is not None else 0
        col = tuple(mixc(C('#e8c26a'), C('#fff4a0'), on))
        ink.line([base, mid, tip1], col, S(3.5), 0.9); ink.line([mid, tip2], col, S(3), 0.9)
    ink.over()
    if flash_x is not None and flash_k > 0:
        fx, fy = P(flash_x, surf(flash_x) + 50)
        glow_dot(cv, fx, fy, S(45), C('#ffe06a'), 0.55 * flash_k)
    # 섬모(위로 흔들리는 가는 털)
    ink = Ink(cv)
    for x in np.arange(-520, 520, 7):
        y0 = surf(x); ph = x * 0.05 - t * 6; L = 16 + 4 * math.sin(x * 0.3)
        b = P(x, y0); e_ = P(x + 7 * math.sin(ph), y0 - L); m_ = P(x + 3 * math.sin(ph - 0.6), y0 - L * 0.5)
        ink.line([b, m_, e_], (1.0, 0.72, 0.78), S(1.6), 0.85)
    ink.over()
    # 점액 광택 띠
    stroke(cv, [P(x, surf(x) - 14) for x in xs], (1, 0.9, 0.95), S(3), 0.25)
    return surf


def pollen_nose_lining(c):
    cv = c.cv; t, u = c.t, c.u
    bgx(cv, '#3a1222', '#12050a', glow='#8a3a50', glow_xy=(0.5, 0.25), glow_r=0.8)
    particles(cv, 21, 12, t, C('#ffd6e0'), area=(0, 0, W, H * 0.6), r=(1, 2.2), speed=(8, 20), a=0.25)
    cam = cam_move(cv, u, 1.08, 1.2, cx=(-40, 40), cy=(-10, 10), t=t, sh=0.8)
    P, S = cam.p, cam.s
    land = 0.55; fx = 40
    surf = mucosa(cv, cam, t, flash_x=fx, flash_k=clamp((u - land) * 4) * (0.7 + 0.3 * math.sin(t * 20)))
    # 떨어지는 꽃가루·먼지
    items = [(-210, 0.0, 22, 'p'), (fx, 0.0, 30, 'p'), (230, 0.15, 20, 'p'), (-90, 0.25, 9, 'd'), (140, 0.1, 8, 'd'), (-300, 0.3, 7, 'd')]
    for (x, d, r, kind) in items:
        q = clamp((u - d) / land)
        ytop = -260; yb = float(surf(x)) - r - 14
        y = lerp(ytop, yb, ease(q)); xx = x + 18 * math.sin(t * 2 + x)
        if kind == 'p': pollen(cv, *P(xx, y), S(r), t)
        else: sphere(cv, *P(xx, y), S(r), C('#b8a48a'), 0.9, 0.3, 0.3)
    ly = lerp(-260, float(surf(fx)) - 44, ease(clamp(u / land)))
    if u > 0.12: label(cv, '꽃가루', *P(fx + 95, ly - 30), size=30, col=(1, 0.95, 0.6))
    glow_bloom(cv, 0.72, 10, 0.5); fin(cv, c.rng)


# ---------------------------------------------------------------- 4 삼차신경 → 뇌(숨뇌)
PROFILE = [(-60, -230), (-120, -205), (-160, -150), (-172, -95), (-168, -60), (-185, -30), (-212, 5), (-200, 20), (-178, 28), (-180, 48), (-170, 62),
           (-176, 80), (-160, 100), (-130, 118), (-95, 120), (-70, 150), (-60, 260), (90, 260), (95, 150), (120, 80), (150, 10), (160, -70), (140, -160), (80, -220)]


def head_glass(cv, cam, t, col='#6ad8ff'):
    P, S = cam.p, cam.s
    pts = [P(x, y) for x, y in PROFILE]
    poly(cv, pts, C('#123a52'), 0.65, blur_r=S(4))
    poly(cv, pts, C('#1e5a7a'), 0.35, blur_r=S(30))
    glines(cv, [pts + [pts[0]]], C(col), w=S(2.5), blur_r=10, k=0.25, core=0.55)


def trigeminal_signal_run(c):
    cv = c.cv; t, u = c.t, c.u
    cool_bg(cv, t, (0.45, 0.45), glow='#1a5a8a')
    cam = cam_move(cv, u, 0.9, 1.02, cx=(-20, 20), cy=(-30, -45), t=t, sh=0.8)
    P, S = cam.p, cam.s
    head_glass(cv, cam, t)
    bx, by = P(10, -110)
    brain(cv, bx, by, S(0.82), a=0.92)
    sx, sy = brain_pt(bx, by, S(0.82), 'medulla')
    nose = P(-185, -10); gang = P(-40, -10)
    path = [nose, P(-150, -20), P(-100, -18), gang, P(-10, -20), (sx - S(6), sy - S(4))]
    path = bez(path[0], path[2], path[3], 12).tolist() + bez(path[3], path[4], path[5], 12).tolist()
    nerve_fiber(cv, path, S(6), t, myelin=False, glow=0.6)
    for br in ((-70, -60), (-60, 40)):   # 삼차신경 세 가지(눈·위턱·아래턱) 느낌
        stroke(cv, [gang, P(-90, br[0] * 0.5), P(-150, br[0])], (0.95, 0.8, 0.4), S(3.5), 0.75)
    sphere(cv, *gang, S(12), C('#ffd36a'), 1, 0.7, 0.5)
    for j in range(3):
        q = (u * 1.4 + j * 0.33) % 1
        p, _ = point_on(path, q); glow_dot(cv, p[0], p[1], S(10), C('#fff2a0'), 1.0)
    g = clamp(u * 2 - 0.4)
    glow_dot(cv, sx, sy, S(28), C('#ffd84a'), 0.3 + 0.6 * g * (0.7 + 0.3 * math.sin(t * 14)))
    ring(cv, sx, sy, S(20 + 30 * ((t * 2) % 1)), S(3), C('#ffe06a'), 0.6 * g * (1 - (t * 2) % 1))
    label(cv, '삼차신경', *P(-95, 70), size=30, col=(1, 0.92, 0.55))
    glow_bloom(cv, 0.72, 10, 0.55); fin(cv, c.rng)


# ---------------------------------------------------------------- 5 숨을 크게 들이마심
def chest(cv, cam, t, inflate, shake_k=0.0, glottis=0.0, air_in=0.0, air_out=0.0):
    P, S = cam.p, cam.s
    jx = shake_k * S(3) * math.sin(t * 50)
    # 갈비뼈 실루엣(은은)
    ink = Ink(cv)
    for k in range(6):
        yy = -70 + k * 38; w_ = 150 + 10 * k - 5 * k * k * 0.3
        for s in (-1, 1):
            ink.line([P(s * 12, yy - 10), P(s * w_ * 0.7, yy + 8), P(s * w_ * (1 + 0.05 * inflate), yy + 40)], (0.55, 0.8, 1.0), S(5), 0.18)
    ink.over(1.5)
    lungs(cv, *P(0, 60), S(1.25), inflate=inflate)
    cx, cy = P(0, 60 - 150 * 1.25 - 10)
    # 성문(목) — 닫히면 두 접힘이 만남
    gap = S(14) * (1 - glottis)
    for s in (-1, 1):
        sblob(cv, [(cx + jx + s * (gap + S(14)), cy, S(14)), (cx + jx + s * (gap + S(30)), cy, S(16))], C('#ff8aa0'), k=S(10), spec=0.7, rim=0.5)
    if air_in > 0:
        for i in range(14):
            q = (t * 1.6 + i / 14) % 1; x = cx + S(6) * math.sin(i * 2.3); y = lerp(cy - S(140), cy + S(150), q)
            if y > cy + S(20):
                side = 1 if i % 2 else -1; x = x + side * S(90) * (q - 0.55) / 0.45 * 1.1
            glow_dot(cv, x, y, S(5), C('#cff4ff'), 0.8 * air_in * math.sin(q * math.pi))
    return cx, cy


def lungs_inhale_big(c):
    cv = c.cv; t, u = c.t, c.u
    cool_bg(cv, t, (0.5, 0.55), glow='#1f6aa8')
    cam = cam_move(cv, u, 0.98, 1.04, cy=(10, 0), t=t, sh=0.8)
    inf = -0.45 + 1.45 * ease(clamp(u * 1.15))
    chest(cv, cam, t, inf, air_in=1.0)
    glow_bloom(cv, 0.72, 10, 0.5); fin(cv, c.rng)


# ---------------------------------------------------------------- 6 목을 닫아 압력
def gauge(cv, x, y, r, val, t):
    sphere(cv, x, y, r, C('#e8eef8'), 1, 0.7, 0.4)
    sphere(cv, x, y, r * 0.84, C('#1a2230'), 1, 0.4, 0.2)
    ink = Ink(cv)
    for k in range(11):
        an = math.radians(210 - k * 24); c0 = (0.9, 0.9, 0.95) if k < 7 else (1, 0.35, 0.3)
        ink.line([(x + r * 0.62 * math.cos(an), y - r * 0.62 * math.sin(an)), (x + r * 0.76 * math.cos(an), y - r * 0.76 * math.sin(an))], c0, max(1, r * 0.05))
    an = math.radians(210 - 240 * clamp(val)) + 0.03 * math.sin(t * 40) * val
    ink.line([(x, y), (x + r * 0.66 * math.cos(an), y - r * 0.66 * math.sin(an))], (1, 0.3, 0.25), max(2, r * 0.07))
    ink.over()
    sphere(cv, x, y, r * 0.1, C('#ff4a3a'), 1, 0.8, 0.3)


def pressure_build_chest(c):
    cv = c.cv; t, u = c.t, c.u
    cool_bg(cv, t, (0.45, 0.5), glow='#5a2a6a', top='#1a1030')
    cam = cam_move(cv, u, 1.0, 1.15, cx=(40, 20), cy=(-10, -30), t=t, sh=0.6)
    P, S = cam.p, cam.s
    pr = ease(clamp(u * 1.2))
    cx, cy = chest(cv, cam, t, 1.0 - 0.06 * pr, shake_k=pr, glottis=1.0)
    glow_dot(cv, *P(0, 60), S(170), C('#ff5a4a'), 0.22 * pr * (0.8 + 0.2 * math.sin(t * 20)))
    # 닫힌 목 표시: 반짝 고리
    ring(cv, cx, cy, S(40), S(4), C('#ffd84a'), 0.6 + 0.3 * math.sin(t * 10))
    gauge(cv, *P(200, -110), S(62), 0.15 + 0.8 * pr, t)
    label(cv, '압력', *P(200, -20), size=30, col=(1, 0.8, 0.75))
    glow_bloom(cv, 0.72, 10, 0.5); fin(cv, c.rng)


# ---------------------------------------------------------------- 7 한 번에 확(정면 폭발)
def sneeze_burst_air(c):
    cv = c.cv; t, u = c.t, c.u
    cool_bg(cv, t, (0.5, 0.5), glow='#2a8ac8')
    hit = 0.22; e = sneeze_env(u, hit, 0.04, 0.35)
    cam = cam_move(cv, u, 1.0, 1.1, t=t, sh=1.0 + 6 * e)
    P, S = cam.p, cam.s
    x, y = P(0, 20)
    pre = ease(clamp(u / hit))
    if e > 0:
        R = np.random.default_rng(4); L = []
        q = clamp((u - hit) * 1.4)
        for i in range(40):
            an = R.uniform(0, 6.283); d0 = S(80) + S(300) * eout(q) * R.uniform(0.3, 1); d1 = d0 + S(120) * R.uniform(0.4, 1.2) * (1 - q * 0.5)
            L.append([(x + math.cos(an) * d0, y + S(30) + math.sin(an) * d0 * 0.8), (x + math.cos(an) * d1, y + S(30) + math.sin(an) * d1 * 0.8)])
        glines(cv, L, C('#e8fbff'), w=S(3), blur_r=6, k=0.3 * (1 - q), core=0.9 * (1 - q))
        ring(cv, x, y + S(30), S(100 + 380 * eout(q)), S(14), C('#bff0ff'), 0.6 * (1 - q))
        for i in range(24):
            an = R.uniform(0, 6.283); d = S(60) + S(330) * eout(q) * R.uniform(0.4, 1.1)
            sphere(cv, x + math.cos(an) * d, y + S(30) + math.sin(an) * d * 0.8, S(4 + 7 * q) * R.uniform(0.6, 1.2), C('#d8f6ff'), 0.85 * (1 - q * 0.6), 0.9, 0.6)
    tilt = -0.25 * pre * (1 - clamp((u - hit) * 5)) + 0.0
    buddy(cv, x, y - S(20) * pre + S(30) * e, S(125) * (1 + 0.1 * e), '#8fd4ff', mouth=0.35 * pre + 0.7 * e if u < hit else 0.85 * e + 0.1,
          eyes='squeeze', squash=1 + 0.08 * pre - 0.15 * e)
    if e > 0.3: gtext(cv, '에취!', *P(0, -190), int(S(80) * (0.8 + 0.2 * e)), C('#ffffff'), a=clamp(e * 1.5))
    glow_bloom(cv, 0.7, 12, 0.6); fin(cv, c.rng)


# ---------------------------------------------------------------- 8 침방울 최대 4만 개
def droplet_cloud_spray(c):
    cv = c.cv; t, u = c.t, c.u
    bgx(cv, '#0a1f30', '#02070c', glow='#1a6a9a', glow_xy=(0.3, 0.5), glow_r=0.9)
    cam = cam_move(cv, u, 1.04, 0.93, cx=(-30, 10), t=t, sh=0.8)
    P, S = cam.p, cam.s
    sx_, sy_ = P(-235, 70)
    # 옆모습 작은 캐릭터(오른쪽을 보고 재채기)
    buddy(cv, sx_, sy_, S(84), '#8fd4ff', mouth=0.7, eyes='squeeze', squash=0.95 + 0.03 * math.sin(t * 9), look=(0.6, 0))
    R = np.random.default_rng(12); n = 420
    mx, my = sx_ + S(60), sy_ + S(25)
    for i in range(n):
        q = clamp(u * 1.25 - R.uniform(0, 0.35))
        if q <= 0: continue
        an = R.normal(0, 0.28); sp = R.uniform(0.08, 0.85)
        d = S(620) * eout(q) * sp
        x = mx + math.cos(an) * d; y = my + math.sin(an) * d + S(60) * q * q * sp
        r = S(R.uniform(1.6, 5.5)) * (0.6 + 0.4 * sp)
        if r > S(3.0): sphere(cv, x, y, r, C('#c8f0ff'), 0.85, 0.95, 0.6)
        else: glow_dot(cv, x, y, r * 0.8, C('#bfeaff'), 0.5)
    cnt = int(40000 * ease(clamp(u * 1.35)))
    gtext(cv, f'{cnt:,}', *P(110, -150), int(S(84)), C('#ffe04a'))
    glow_bloom(cv, 0.72, 10, 0.5); fin(cv, c.rng)


# ---------------------------------------------------------------- 9 반사가 눈꺼풀 근육도 움직임
def orbicularis(cv, cx, cy, w, con, t, a=1.0):
    """눈둘레근: 눈을 둘러싼 넓은 고리 근육 띠(동심 섬유)."""
    k = 1 - 0.12 * con
    ro, ri = (w * 2.05 * k, w * 1.35 * k), (w * 1.12, w * 0.62)
    outer = [(cx + ro[0] * math.cos(q), cy + ro[1] * math.sin(q)) for q in np.linspace(0, 6.283, 72)]
    col = mixc(C('#b23234'), C('#f0554a'), con)
    poly(cv, outer, col * 0.7, a, blur_r=w * 0.05)
    poly(cv, [(cx + ro[0] * 0.92 * math.cos(q), cy - w * 0.04 + ro[1] * 0.9 * math.sin(q)) for q in np.linspace(0, 6.283, 72)], col, a, blur_r=w * 0.12)
    ink = Ink(cv)
    for j in range(14):
        f = j / 13; rx = lerp(ri[0], ro[0], f); ry = lerp(ri[1], ro[1], f)
        pts = [(cx + rx * math.cos(q), cy + ry * math.sin(q)) for q in np.linspace(0, 6.283, 72)]
        ink.line(pts, tuple(np.clip(col * (1.35 if j % 2 else 0.75), 0, 1)), w * 0.022, 0.55 * a)
    ink.over(0.6)
    glow_dot(cv, cx - w * 0.6, cy - ro[1] * 0.75, w * 0.5, np.array([1, 0.8, 0.75], np.float32), 0.18 * a)
    poly(cv, [(cx + ri[0] * 1.08 * math.cos(q), cy + ri[1] * 1.15 * math.sin(q)) for q in np.linspace(0, 6.283, 60)], C(SKIN) * 0.95, a, blur_r=w * 0.08)


def eyelid_muscle_squeeze(c):
    cv = c.cv; t, u = c.t, c.u
    bgx(cv, '#2a0e16', '#0a0306', glow='#7a2a3a', glow_xy=(0.5, 0.45), glow_r=0.8)
    cam = cam_move(cv, u, 1.12, 1.0, cx=(30, 0), t=t, sh=0.6)
    P, S = cam.p, cam.s
    con = ease(clamp((u - 0.3) / 0.6))
    ex, ey = P(30, 0); w = S(95)
    poly(cv, [(ex + w * 2.6 * math.cos(q), ey + w * 1.9 * math.sin(q)) for q in np.linspace(0, 6.28, 40)], C(SKIN) * 0.5, 0.9, blur_r=w * 0.4)
    orbicularis(cv, ex, ey, w, con, t)
    eye_almond(cv, ex, ey, w, open_=1 - 0.95 * con, skin=SKIN, patch=False, squeeze=con)
    # 얼굴신경 가지에서 들어오는 신호
    path = [P(-330, 120), P(-230, 90), P(-150, 60), (ex - w * 1.5, ey + w * 0.2)]
    nerve_fiber(cv, bez(*path[:3], 10).tolist() + [path[3]], S(4.5), t, myelin=False, glow=0.5)
    for j in range(2):
        q = (u * 1.6 + j * 0.5) % 1; p, _ = point_on(bez(*path[:3], 10).tolist() + [path[3]], q)
        glow_dot(cv, p[0], p[1], S(9), C('#fff2a0'), 1.0)
    if con > 0.05:
        for k in range(10):
            an = k / 10 * 6.283 + t; glow_dot(cv, ex + w * 1.5 * math.cos(an), ey + w * 1.0 * math.sin(an), S(5), C('#ffb0a0'), 0.5 * con)
    label(cv, '눈꺼풀 근육', *P(30, 222), size=30, col=(1, 0.85, 0.8))
    glow_bloom(cv, 0.72, 10, 0.5); fin(cv, c.rng)


# ---------------------------------------------------------------- 10 질끈 감김(아주 가까이)
def eyes_shut_tight(c):
    cv = c.cv; t, u = c.t, c.u
    cool_bg(cv, t, (0.5, 0.45), glow='#2a8ac8')
    hit = 0.4; e = sneeze_env(u, hit, 0.05, 0.4)
    cam = cam_move(cv, u, 1.0, 1.1, cy=(0, -10), t=t, sh=0.8 + 5 * e)
    P, S = cam.p, cam.s
    x, y = P(0, 130); r = S(250)
    sq = clamp(u / hit)
    buddy(cv, x, y + S(20) * e, r, '#8fd4ff', mouth=0.15 + 0.5 * e, eyes='squeeze' if sq > 0.3 else 'open', squash=1 - 0.05 * sq, shadow=False)
    # 질끈 주름선
    for s in (-1, 1):
        ex, ey = x + s * r * 0.34, y - r * 0.12
        for k in range(3):
            an = (-0.5 + k * 0.5) * s
            stroke(cv, [(ex + s * r * 0.2 * math.cos(an), ey + r * 0.2 * math.sin(an)), (ex + s * r * (0.2 + 0.08 * sq) * math.cos(an), ey + r * (0.2 + 0.08 * sq) * math.sin(an))], (0.15, 0.25, 0.4), S(5), 0.8 * sq)
    if e > 0: puff(cv, x, y + r * 0.3, 0, 1, clamp((u - hit) * 1.8), seed=5, dist=S(180), size=S(30))
    glow_bloom(cv, 0.72, 12, 0.5); fin(cv, c.rng)


# ---------------------------------------------------------------- 11·12 보호설(방패)
def shield(cv, x, y, s, a, t):
    pts = [(x, y - 1.0 * s), (x + 0.78 * s, y - 0.72 * s), (x + 0.72 * s, y + 0.1 * s), (x, y + 1.0 * s), (x - 0.72 * s, y + 0.1 * s), (x - 0.78 * s, y - 0.72 * s)]
    sm = bez(pts[0], pts[1], pts[2], 8).tolist() + bez(pts[2], (x + 0.4 * s, y + 0.7 * s), pts[3], 8).tolist()
    sm = sm + [(2 * x - px, py) for px, py in sm[::-1]]
    poly(cv, sm, C('#4ad8ff'), 0.18 * a, blur_r=3)
    glines(cv, [sm + [sm[0]]], C('#7ae8ff'), w=max(2, s * 0.04), blur_r=10, k=0.4 * a, core=0.9 * a)
    for k in range(4):
        q = (t * 0.6 + k / 4) % 1; yy = y - s + 2 * s * q
        glines(cv, [[(x - 0.6 * s, yy), (x + 0.6 * s, yy)]], C('#bff4ff'), w=1, blur_r=3, k=0.0, core=0.25 * a * math.sin(q * math.pi))


def eye_shield_question(c):
    cv = c.cv; t, u = c.t, c.u
    cool_bg(cv, t, (0.5, 0.5), glow='#1a5a8a')
    cam = cam_move(cv, u, 1.12, 1.0, cx=(-40, 0), t=t, sh=0.6)
    P, S = cam.p, cam.s
    ex, ey = P(-40, 40)
    eye_almond(cv, ex, ey, S(120), open_=0.0, skin=SKIN, patch='soft')
    sa = clamp(u * 1.5) * (0.5 + 0.3 * math.sin(t * 6))
    shield(cv, ex, ey, S(190), sa, t)
    p = spring(clamp((u - 0.15) * 2), 8, 4)
    gtext(cv, '?', *P(185, -110 + 10 * math.sin(t * 4)), int(S(130) * (0.5 + 0.5 * p)), C('#ffe04a'), a=clamp(p * 1.4))
    glow_bloom(cv, 0.72, 10, 0.5); fin(cv, c.rng)


def eye_shield_block(c):
    cv = c.cv; t, u = c.t, c.u
    cool_bg(cv, t, (0.5, 0.5), glow='#1a6aa8')
    cam = cam_move(cv, u, 0.98, 1.12, t=t, sh=0.8)
    P, S = cam.p, cam.s
    ex, ey = P(0, 20)
    eye_almond(cv, ex, ey, S(115), open_=0.0, skin=SKIN, patch='soft', squeeze=0.6)
    shield(cv, ex, ey, S(200), 0.9 + 0.1 * math.sin(t * 8), t)
    R = np.random.default_rng(31)
    for i in range(9):
        d0 = R.uniform(0, 0.6); side = -1 if i % 2 else 1; yy = R.uniform(-160, 160)
        q = clamp((u - d0 * 0.6) * 1.6)
        if q <= 0: continue
        hx = side * S(150)
        if q < 0.5: x = lerp(side * S(420), hx, q / 0.5); y = S(yy) * (1 - q)
        else:
            b = (q - 0.5) / 0.5; x = hx + side * S(260) * b; y = S(yy) * 0.5 - S(140) * b + S(160) * b * b
            if b < 0.2: ring(cv, ex + hx, ey + y, S(20 + 60 * b), S(4), C('#bff4ff'), 0.8 * (1 - b * 5))
        if i % 3 == 0: pollen(cv, ex + x, ey + y, S(12), t)
        else: sphere(cv, ex + x, ey + y, S(8), C('#c8f0ff'), 0.9, 0.9, 0.6)
    label(cv, '보호', *P(0, 215), size=32, col=(0.75, 0.95, 1))
    glow_bloom(cv, 0.72, 10, 0.5); fin(cv, c.rng)


# ---------------------------------------------------------------- 13 눈 뜨고도 가능
def check_mark(cv, x, y, s, q, col='#5ae06a'):
    sphere(cv, x, y, s, C(col), 1, 0.85, 0.5)
    pts = [(x - 0.45 * s, y + 0.02 * s), (x - 0.12 * s, y + 0.35 * s), (x + 0.5 * s, y - 0.35 * s)]
    if q > 0:
        seg = resample(pts, 20)[:max(2, int(20 * q))]
        stroke(cv, seg, (1, 1, 1), s * 0.18)


def open_eye_sneeze(c):
    cv = c.cv; t, u = c.t, c.u
    cool_bg(cv, t, (0.5, 0.5), glow='#2a9a8a', top='#0b2a2a')
    hit = 0.3; e = sneeze_env(u, hit, 0.05, 0.45)
    cam = cam_move(cv, u, 1.1, 1.0, cx=(30, -20), t=t, sh=0.6 + 4 * e)
    P, S = cam.p, cam.s
    x, y = P(-40, 50)
    if e > 0: puff(cv, x + S(60), y + S(40), 1, 0.25, clamp((u - hit) * 1.6), seed=8, dist=S(260), size=S(20), a=0.6, col='#d8fff4')
    buddy(cv, x, y, S(120) * (1 + 0.05 * e), '#7ae8d4', mouth=0.2 + 0.6 * e, eyes='wide', look=(0.4, 0), squash=1 - 0.08 * e)
    q = clamp((u - 0.45) * 2.5)
    if q > 0: check_mark(cv, *P(190, -120), S(48) * spring(q, 9, 5), q)
    glow_bloom(cv, 0.72, 10, 0.5); fin(cv, c.rng)


# ---------------------------------------------------------------- 14 눈알은 안전
def eyeball_safe_glow(c):
    cv = c.cv; t, u = c.t, c.u
    cool_bg(cv, t, (0.5, 0.45), glow='#2aa87a', top='#0a2a20')
    cam = cam_move(cv, u, 0.92, 1.12, t=t, sh=0.6)
    P, S = cam.p, cam.s
    ex, ey = P(0, 0)
    for k in range(3):
        q = (t * 0.7 + k / 3) % 1; ring(cv, ex, ey, S(140 + 120 * q), S(6), C('#6affb8'), 0.5 * (1 - q))
    glow_dot(cv, ex, ey, S(150), C('#4affa0'), 0.25)
    eyeball(cv, ex, ey, S(130), look=(0.45 * math.sin(t * 1.8), 0.2 * math.sin(t * 2.6)), iris='#3f8fd8')
    for i in range(6):
        an = t * 1.1 + i * 1.05; r = S(185)
        sparkle(cv, ex + r * math.cos(an), ey + r * 0.8 * math.sin(an), S(10 + 4 * math.sin(t * 7 + i)), C('#e0fff0'), 0.85)
    label(cv, '안전', *P(0, 200), size=34, col=(0.8, 1, 0.88))
    glow_bloom(cv, 0.72, 10, 0.5); fin(cv, c.rng)


# ---------------------------------------------------------------- 끝
def end(c):
    cv = c.cv; t = c.T
    cool_bg(cv, t, (0.5, 0.32), glow='#2a7ac8', top='#0e2a44')
    cam = Cam(cv, 0, -10 + 4 * math.sin(t * 0.9), 1.03 + 0.03 * math.sin(t * 0.6))
    P, S = cam.p, cam.s
    per = 2.2; ph = (t % per) / per
    pre = ease(clamp(ph / 0.35)) if ph < 0.35 else 0.0
    e = sneeze_env(ph, 0.35, 0.03, 0.12)
    x, y = P(0, -95)
    if ph > 0.35:
        for i in range(10):
            an = -0.6 + i * 0.13 + (i % 3) * 0.05; q = clamp((ph - 0.35) * 2.2); d = S(60 + 160 * eout(q) * (0.5 + 0.5 * ((i * 7) % 5) / 4))
            sphere(cv, x + S(30) + d * math.cos(an), y + S(30) + d * math.sin(an), S(5), C('#d8f6ff'), 0.85 * (1 - q), 0.9, 0.6)
    buddy(cv, x, y - S(10) * pre + S(10) * e, S(105), '#8fd4ff', mouth=0.3 * pre + 0.6 * e if ph < 0.6 else 0.0,
          eyes='squeeze' if 0.15 < ph < 0.6 else ('happy' if ph >= 0.6 else 'open'), squash=1 + 0.06 * pre - 0.12 * e, arms=(0.5 + 0.8 * pre, 0.5 + 0.8 * pre))
    if 0.35 < ph < 0.75: label(cv, '에취!', *P(165, -200), size=34, col=(1, 1, 1))
    for i in range(7):
        a = t * 0.9 + i * 0.9; r = 175 + 15 * math.sin(t * 2 + i)
        sparkle(cv, *P(math.cos(a) * r, -100 + math.sin(a) * r * 0.5), S(7 + 5 * math.sin(t * 6 + i)), C('#e0f6ff'), 0.8)
    glow_bloom(cv, 0.72, 12, 0.6); fin(cv, c.rng, vig=0.4)


SHOTS = {'eyeball_pop_myth': eyeball_pop_myth, 'myth_stamp_crack': myth_stamp_crack, 'eyelid_close_slow': eyelid_close_slow,
         'pollen_nose_lining': pollen_nose_lining, 'trigeminal_signal_run': trigeminal_signal_run, 'lungs_inhale_big': lungs_inhale_big,
         'pressure_build_chest': pressure_build_chest, 'sneeze_burst_air': sneeze_burst_air, 'droplet_cloud_spray': droplet_cloud_spray,
         'eyelid_muscle_squeeze': eyelid_muscle_squeeze, 'eyes_shut_tight': eyes_shut_tight, 'eye_shield_question': eye_shield_question,
         'eye_shield_block': eye_shield_block, 'open_eye_sneeze': open_eye_sneeze, 'eyeball_safe_glow': eyeball_safe_glow, 'end': end}
