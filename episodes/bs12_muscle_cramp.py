"""#12 근육에 쥐가 나는 진짜 이유 — 장면 모듈.
과학: 쥐 = 골격근의 불수의적 강한 수축. 종아리(비복근)에 흔함. 물·염분 가설은 일부만 설명.
운동 중 쥐는 '신경 피로설'(근육 피로 → 근방추(늘어남 감지, '더 당겨') 발화↑, 골지힘줄기관(장력 감지, '그만 당겨') 억제↓
→ 척수 α 운동신경 흥분이 멈추지 않음 → 지속 수축)이 유력, 아직 연구 중.
"""
import math, numpy as np
from bsx import *
from bsx import _box
from _kitC import *

RED = C('#e0434b'); FIB = C('#d9474f'); GREEN = C('#46e08a'); STOP = C('#ff4d5a'); ORANGE = C('#ffa53a'); NERVE = C('#ffd46a')
CYAN = C('#6fd6ff'); NIGHT = ('#0d1430', '#03050d')

# ------------------------------------------------------------ 공통 장면
def night_bed(cv, cam, t):
    """밤 침대: 매트리스 + 이불(다리 아래·왼쪽)."""
    bg(cv, *NIGHT, glow='#2a3f7a', glow_xy=(0.8, 0.15), glow_r=0.6)
    glow_dot(cv, 610, 60, 26, C('#fff6d0'), 0.9); sphere(cv, 610, 60, 22, C('#fff4c8'), 1, 0.3, 0.6)
    particles(cv, 5, 18, t, C('#bcd0ff'), area=(0, 0, 720, 200), r=(0.8, 1.6), speed=(-2, -5), a=0.5)

def leg_lying(cv, cam, t, foot, bulge, tension, tremor=0.0):
    """누운 다리(무릎 왼쪽, 발 오른쪽, 정강이가 위). cam.rot = -pi/2 기준."""
    # 매트리스
    H, W = cv.shape[:2]
    my = cam.p(-105, 0)[1]
    poly(cv, [(0, my), (W, my), (W, H), (0, H)], C('#2b3a6e'), a=1.0)
    cv[int(my):int(my) + 6] += C('#8fa6ff') * 0.25
    leg(cv, cam, foot=foot, bulge=bulge, t=t, tension=tension, skin_a=0.62, tremor=tremor)
    # 이불(허벅지 쪽 덮음)
    bx = cam.p(0, -330)[0]
    pts = [(-40, my - 150), (bx + 40, my - 160), (bx + 70, my - 60), (bx + 60, my + 10), (-40, my + 20)]
    puff_poly(cv, chaikin(pts, 3, True), C('#5b78d6'), soft=26, spec=0.4, rim=0.5, col2=C('#3a4fa0'))
    for k in range(3):
        tube(cv, bez((bx - 160 + k * 60, my - 140), (bx - 120 + k * 60, my - 60), (bx - 150 + k * 60, my + 10), 12), 3, C('#3a4fa0'), a=0.5, spec=0.2)

def muscle_cut(cv, cam, t, u, twitch=0.0, stripe_k=1.0):
    """근육 덩어리를 잘라 본 모습: 몸통 → 단면(근다발 원) → 튀어나온 근섬유(가로무늬)."""
    top = [(-340 + 340 * f, -16 - 92 * math.sin(f * math.pi * 0.5 + 0.0) ** 0.8) for f in np.linspace(0, 1, 14)]
    outline = [(-380, 0)] + top + [(0, 92)] + [(x, -y) for x, y in reversed(top)]
    puff_poly(cv, [cam.p(*q) for q in chaikin(outline, 2, True)], FIB, soft=cam.s(30), spec=0.6, rim=0.5, sss=0.35, col2=FIB * 0.62)
    for k in range(-4, 5):
        ln = [cam.p(x, k * 19 * min(1, (x + 380) / 300) ** 0.7) for x in np.linspace(-370, -10, 16)]
        tube(cv, ln, cam.s(1.5), FIB * 0.6, a=0.35, spec=0.1, rim=0)
    # 근섬유(앞으로 튀어나옴)
    R = np.random.default_rng(12)
    fibers = []
    for i in range(46):
        ang = R.uniform(0, 6.283); rr = math.sqrt(R.uniform(0, 1)) * 84
        fy = rr * math.sin(ang) * 1.0; depth = rr * math.cos(ang)
        L = R.uniform(150, 330); fibers.append((depth, fy, L, R.uniform(0, 6)))
    fibers.sort()
    cx0 = 0
    ex, ey = cam.p(cx0, 0)
    ellipse_puff(cv, ex, ey, cam.s(34), cam.s(94), C('#c23a44'), spec=0.4, rim=0.3)
    Rf = np.random.default_rng(5)
    for i in range(26):          # 근다발 단면(작은 원)
        a_ = Rf.uniform(0, 6.283); rr = math.sqrt(Rf.uniform(0, 0.9)) * 80
        sphere(cv, ex + cam.s(rr * 0.3 * math.cos(a_)), ey + cam.s(rr * math.sin(a_)), cam.s(9), C('#e0646c'), 0.9, 0.5, 0.3, squash=1.0)
    before = cv.copy()
    for depth, fy, L, ph in fibers:
        wig = twitch * 2.5 * math.sin(t * 22 + ph)
        x0 = cx0 + depth * 0.25; x1 = x0 + L
        pts = [cam.p(x0 + (x1 - x0) * f, fy + 4 * math.sin(f * 4 + ph) + wig * f) for f in np.linspace(0, 1, 8)]
        k = 0.75 + 0.25 * (depth + 84) / 168
        tube(cv, pts, cam.s(6.5), C('#e8555c') * k, spec=0.6, rim=0.45, sss=0.3)
        sphere(cv, *pts[-1], cam.s(6.5), C('#f07a80') * k, 1, 0.6, 0.3)
    fm = np.clip(np.abs(cv - before).sum(-1) * 8, 0, 1)
    # 가로무늬(근섬유 마디)
    H, W = cv.shape[:2]; xs = (np.arange(W, dtype=np.float32) - W / 2) / cam.z + cam.cx
    st = 1 - 0.18 * stripe_k * (np.sin(xs * 0.42 - t * twitch * 3) > 0.55)
    cv *= (1 - fm[..., None] * (1 - st[None, :, None]))

def fibers_bg(cv, cam, t, n=9, ys=(-200, 200), col=FIB, stretch=0.0, r=16, a=1.0):
    """가로로 놓인 근섬유 다발(배경용)."""
    for i in range(n):
        y = ys[0] + (ys[1] - ys[0]) * i / max(1, n - 1) + 6 * math.sin(i * 2.3)
        pts = [cam.p(x * (1 + 0.04 * stretch), y + 5 * math.sin(x * 0.01 + i)) for x in np.linspace(-700, 700, 12)]
        tube(cv, pts, cam.s(r), col * (0.8 + 0.2 * math.sin(i * 1.7)), a=a, spec=0.55, rim=0.4)

def spinal_section(cv, cam, cx, cy, s, t, a=1.0):
    """척수 단면: 흰질(바깥) + 나비 모양 회색질 + 중심관."""
    P = lambda x, y: cam.p(cx + x * s, cy + y * s); R = lambda r: cam.s(r * s)
    ang = np.linspace(0, 2 * np.pi, 60, endpoint=False)
    outer = [P(150 * math.cos(q), 112 * math.sin(q)) for q in ang]
    puff_poly(cv, outer, C('#f1e4ea'), soft=R(30), spec=0.5, rim=0.5, sss=0.3, a=a, col2=C('#d6c2cf'))
    wing = [(0, -30), (30, -40), (55, -95), (75, -100), (70, -60), (45, -12), (72, 30), (95, 70), (80, 88), (40, 60), (0, 42)]
    full = wing + [(-x, y) for x, y in reversed(wing)]
    puff_poly(cv, [P(*q) for q in chaikin(full, 3, True)], C('#b9879a'), soft=R(14), spec=0.45, rim=0.3, a=a)
    sphere(cv, *P(0, 6), R(7), C('#3a2030'), a, 0.6, 0.2)

def neuron(cv, cam, x, y, r, col, t, n_dend=6, seed=0, a=1.0):
    R_ = np.random.default_rng(seed)
    for i in range(n_dend):
        ang = i / n_dend * 6.283 + R_.uniform(-0.3, 0.3); L = r * R_.uniform(2.0, 3.0)
        mid = (x + math.cos(ang) * L * 0.5 + R_.uniform(-8, 8), y + math.sin(ang) * L * 0.5 + R_.uniform(-8, 8))
        end = (x + math.cos(ang) * L, y + math.sin(ang) * L)
        tube(cv, [cam.p(*q) for q in bez((x, y), mid, end, 10)], cam.s(r * 0.22), col * 0.9, a=a, spec=0.5, r1=cam.s(r * 0.06))
        for sg in (-1, 1):
            a2 = ang + sg * 0.6; e2 = (end[0] + math.cos(a2) * r * 0.8, end[1] + math.sin(a2) * r * 0.8)
            tube(cv, [cam.p(*end), cam.p(*e2)], cam.s(r * 0.07), col * 0.85, a=a, spec=0.4, r1=cam.s(r * 0.03))
    sphere(cv, *cam.p(x, y), cam.s(r), col, a, 0.65, 0.5, None, 0.35)
    sphere(cv, *cam.p(x + r * 0.12, y + r * 0.1), cam.s(r * 0.42), col * 0.6 + C('#ffffff') * 0.15, a * 0.8, 0.5, 0.3)

def scene_glow(cv, rng, thr=0.75, k=0.55, vig=0.45):
    bloom(cv, thr, 10, k); finish(cv, rng, vig=vig)

# ------------------------------------------------------------ 장면
def grab_hand(cv, cam, t, g):
    """종아리 위쪽(무릎 쪽)을 움켜쥐는 손: 위(정강이 쪽)에서 내려와 손가락이 감싸며 꽉꽉."""
    sq = 0.5 + 0.5 * math.sin(t * 14)
    off = (1 - g) * 160
    P = lambda x, y: cam.p(x + off, y)
    # 손목·손등(정강이 위)
    vtube(cv, [P(420, -330), P(240, -290), P(110, -240), P(62, -222)], [cam.s(30), cam.s(27), cam.s(26), cam.s(30)], SKIN * 0.96, a=g, spec=0.55, rim=0.5, sss=0.35)
    ellipse_puff(cv, *P(48, -222), cam.s(36), cam.s(46), SKIN, ang=0.0, a=g, spec=0.55, rim=0.5, sss=0.35)
    # 손가락 네 개(정강이 → 종아리 쪽으로 감쌈)
    for i, yy in enumerate((-262, -238, -212, -188)):
        bend = 4 * sq * (1 if i % 2 else 0.7)
        pts = [P(40, yy), P(8, yy + 2), P(-24 - bend, yy + 6), P(-44 - bend, yy + 12)]
        vtube(cv, pts, [cam.s(11.5), cam.s(11), cam.s(10), cam.s(9)], SKIN * (0.98 - 0.03 * i), a=g, spec=0.6, rim=0.45, sss=0.4)
        sphere(cv, *pts[-1], cam.s(8.5), C('#f7c2b0'), g * 0.9, 0.7, 0.3)
    # 엄지(정강이 앞쪽, 짧게)
    vtube(cv, [P(58, -190), P(48, -170)], [cam.s(11), cam.s(10)], SKIN * 0.97, a=g, spec=0.6, rim=0.45, sss=0.4)

def calf_cramp_grab(c):
    """훅: 밤에 누운 다리 — 종아리가 불끈 뭉치고 발끝이 확 펴지며 떨림, 통증 파동(아래 2/3)."""
    hx, hy = handheld(c.t, 1.0 + 2.0 * sstep(0.1, 0.3, c.u))
    sh = 2.2 * math.sin(c.t * 53) * sstep(0.08, 0.25, c.u)
    cam = cam_push(c.cv, c.u, 1.08, 1.24, cx=(48 + sh, 50 + sh), cy=(-40 + hx, 0 + hy), rot=(-math.pi / 2 - 0.03, -math.pi / 2 + 0.02))
    night_bed(c.cv, cam, c.t)
    k = eout(sstep(0.05, 0.35, c.u))
    foot = 0.85 * k + 0.05 * math.sin(c.t * 40) * k
    leg_lying(c.cv, cam, c.t, foot, 1.15 * k, k, tremor=k)
    g = eout(sstep(0.12, 0.4, c.u))
    if g > 0: grab_hand(c.cv, cam, c.t, g)
    px, py = cam.p(-60, -110)
    if k > 0.05:
        pain_burst(c.cv, px, py - 10, 34 * (0.7 + 0.3 * k), c.t, k=k)
        bolt(c.cv, px - 70, py - 70, 22, a=k, ang=-0.4 + 0.1 * math.sin(c.t * 9)); bolt(c.cv, px + 80, py - 64, 18, a=k, ang=0.5)
    c.cv *= 1.15; scene_glow(c.cv, c.rng, 0.72, 0.65, 0.3)

def survey_people_grid(c):
    """열 명 중 세 명: 사람 인형 10개, 차례로 3명이 빨갛게 '찌릿'."""
    cam = cam_push(c.cv, c.u, 1.0, 1.1, cx=(-20, 15), cy=(10, -5))
    bg(c.cv, '#16203f', '#05070f', glow='#3b4f9a', glow_xy=(0.5, 0.4), glow_r=0.75)
    particles(c.cv, 9, 16, c.t, C('#9fb4ff'), r=(0.8, 1.8), speed=(-4, -9), a=0.4)
    hot = {2: 0.12, 6: 0.3, 8: 0.48}
    for i in range(10):
        r_, col_ = divmod(i, 5)
        x, y = -240 + col_ * 120, -70 + r_ * 175
        bob = 5 * math.sin(c.t * 3 + i * 0.9)
        on = sstep(hot[i], hot[i] + 0.1, c.u) if i in hot else 0.0
        jump = (12 * math.sin(min(1, (c.u - hot[i]) / 0.12) * math.pi) if i in hot and c.u > hot[i] and c.u < hot[i] + 0.12 else 0)
        col = mixc(C('#8a9bd0'), C('#ff5a5a'), on)
        sx, sy = cam.p(x, y + bob - jump)
        person_icon(c.cv, sx, sy, cam.s(36), col, mood=('pain' if on > 0.5 else 'smile'), t=c.t)
        if on > 0.3:
            bolt(c.cv, sx + cam.s(40), sy + cam.s(62), cam.s(15), a=on, ang=0.3 + 0.15 * math.sin(c.t * 12 + i))
            rings(c.cv, sx, sy + cam.s(50), c.t + i, C('#ff6a6a'), n=2, rate=1.4, r0=cam.s(40), maxr=cam.s(95), w=3, k=0.45 * on)
    p = pop_k(c.u, 0.62)
    if p > 0: puff_text(c.cv, '3/10', 360, 520 - 10 * p, 52 * min(1.15, p), C('#ffe14a'), col2=C('#ff9a2a'))
    scene_glow(c.cv, c.rng, 0.8, 0.45)

def muscle_fiber_zoom(c):
    """근육을 잘라 들어가 근섬유로: 카메라가 단면 쪽으로 쭉 밀고 들어감."""
    z = 0.85 + 1.25 * ease(c.u) ** 1.3
    cam = Cam(c.cv, lerp(-120, 130, ease(c.u)), lerp(0, -10, ease(c.u)), z, 0.12 - 0.1 * ease(c.u))
    bg(c.cv, '#2a0e18', '#08030a', glow='#7a2238', glow_xy=(0.55, 0.45), glow_r=0.8)
    back = c.cv.copy(); fibers_bg(back, Cam(c.cv, cam.cx * 0.4, 0, 0.6), c.t, n=7, ys=(-420, 420), col=FIB * 0.55, r=22)
    c.cv[:] = blur(back, 6)
    muscle_cut(c.cv, cam, c.t, c.u, twitch=0.6)
    if c.u > 0.55: tag(c.cv, '근섬유', 560, 470, (0.75, 0.2, 0.28), 32, pop=pop_k(c.u, 0.55))
    scene_glow(c.cv, c.rng)

def sarcomere(cv, cam, h, t, lock=0.0, rows=5):
    """근육 마디(두 칸): Z선(보라) · 가는 액틴(분홍) · 굵은 마이오신(주황 + 머리)."""
    Zs = [-2 * h, 0, 2 * h]
    for r in range(rows):
        y = -120 + r * 60
        for z in Zs:
            for dirn in (-1, 1):
                if (z == -2 * h and dirn < 0) or (z == 2 * h and dirn > 0): continue
                tube(cv, [cam.p(z, y - 15), cam.p(z + dirn * 130, y - 15)], cam.s(3.6), C('#ff8fae'), spec=0.6)
                tube(cv, [cam.p(z, y + 15), cam.p(z + dirn * 130, y + 15)], cam.s(3.6), C('#ff8fae'), spec=0.6)
        for m in (-h, h):
            x0, x1 = m - 110, m + 110
            tube(cv, [cam.p(x0, y), cam.p(x1, y)], cam.s(8.5), mixc(C('#f2a03d'), C('#ff5a4a'), lock * 0.5), spec=0.65, rim=0.4)
            for k in range(-5, 6):
                if abs(k) < 1: continue
                hx = m + k * 19; sw = 4 * math.sin(t * 18 + k) * (1 - lock * 0.7)
                for sg in (-1, 1):
                    tube(cv, [cam.p(hx, y + sg * 6), cam.p(hx + (6 if k > 0 else -6) * -1 + sw, y + sg * 13)], cam.s(2.6), C('#ffc070'), spec=0.6)
    for z in Zs:
        zz = [cam.p(z + 7 * (1 if i % 2 else -1), -160 + i * 20) for i in range(15)]
        tube(cv, zz, cam.s(5), C('#9a7bff'), spec=0.7, rim=0.5)

def muscle_lock(c):
    """꽉 수축한 채: 근육 마디가 확 줄어든 뒤 그대로 잠겨 떨림 + 빨간 경고빛."""
    con = eout(sstep(0.0, 0.42, c.u)); lock = sstep(0.4, 0.55, c.u)
    h = lerp(170, 116, con) + lock * 1.2 * math.sin(c.t * 46)
    cam = cam_push(c.cv, c.u, 0.98, 1.12, cx=(0, 0), cy=(-8, 0), rot=(0.05, -0.03))
    bg(c.cv, '#1b0d24', '#06030a', glow='#5a2050', glow_xy=(0.5, 0.45), glow_r=0.8)
    sarcomere(c.cv, cam, h, c.t, lock)
    if lock > 0:
        g = lock * (0.6 + 0.4 * math.sin(c.t * 10))
        glow_dot(c.cv, 360, 275, 240, C('#ff2a3a'), 0.25 * g)
        for sx in (-1, 1):
            arrow(c.cv, 360 + sx * 330, 40, 360 + sx * 230, 40, col=(1, 0.35, 0.35), w=7, a=lock)
    if c.u > 0.45: tag(c.cv, '수축', 360, 500, (0.85, 0.25, 0.25), 34, pop=pop_k(c.u, 0.45))
    scene_glow(c.cv, c.rng, 0.78, 0.5)

def water_drop_shape(x, y, r, sq=1.0):
    t = np.linspace(0, 2 * np.pi, 50, endpoint=False); pts = []
    for q in t:
        rr = r * (1 - 0.0 * math.cos(q)); px = x + rr * math.sin(q) * (1.0 - 0.55 * max(0, -math.cos(q)) ** 2)
        py = y + (-rr * 1.55 * math.cos(q) if math.cos(q) > 0 else -rr * math.cos(q)) * sq
        pts.append((px, py))
    return pts

def salt_cube(cv, x, y, s, rot, a=1.0):
    c_, s_ = math.cos(rot), math.sin(rot)
    def P(px, py): return (x + (px * c_ - py * s_) * s, y + (px * s_ + py * c_) * s)
    top = [P(-1, -0.45), P(0, -0.9), P(1, -0.45), P(0, 0)]
    lf = [P(-1, -0.45), P(0, 0), P(0, 1.0), P(-1, 0.55)]
    rf = [P(0, 0), P(1, -0.45), P(1, 0.55), P(0, 1.0)]
    poly(cv, lf, C('#cfd8e6'), a); poly(cv, rf, C('#aab6c9'), a); poly(cv, top, C('#ffffff'), a)
    glow_dot(cv, *P(0, -0.45), s * 0.35, C('#ffffff'), 0.35 * a)

def water_salt_drop(c):
    """흔히 말하는 물·소금 부족: 물방울과 소금 결정이 근육에서 빠져나가 작아짐."""
    cam = cam_push(c.cv, c.u, 1.0, 1.1, cx=(-30, 10), cy=(20, 0))
    bg(c.cv, '#0d2236', '#03070d', glow='#1f5a7a', glow_xy=(0.5, 0.5), glow_r=0.8)
    back = c.cv.copy(); fibers_bg(back, Cam(c.cv, 0, 60, 0.9), c.t, n=6, ys=(80, 330), col=FIB * 0.8, r=26); c.cv[:] = blur(back, 5)
    drift = ease(c.u)
    dx, dy = cam.p(-110, -40 - 70 * drift)
    sc = 1 - 0.35 * drift; wob = 1 + 0.05 * math.sin(c.t * 7)
    pts = water_drop_shape(dx, dy, cam.s(62) * sc, wob)
    puff_poly(c.cv, pts, C('#7fd0ff'), soft=cam.s(18) * sc, spec=0.95, rim=0.8, sss=0.5, a=0.92, col2=C('#2f8fd6'))
    glow_dot(c.cv, dx - cam.s(18) * sc, dy - cam.s(20) * sc, cam.s(9) * sc, C('#ffffff'), 0.9)
    R = np.random.default_rng(4)
    for i in range(6):
        bx, by = cam.p(80 + R.uniform(-60, 90), -10 - 90 * drift * R.uniform(0.6, 1.2) + R.uniform(-60, 40))
        salt_cube(c.cv, bx, by, cam.s(R.uniform(16, 26)) * (1 - 0.4 * drift), R.uniform(0, 6) + c.t * R.uniform(-1.5, 1.5))
    for i in range(10):     # 빠져나가는 작은 물방울
        ph = (R.uniform() + c.t * 0.6) % 1
        sphere(c.cv, *cam.p(-200 + R.uniform(0, 400), 120 - 260 * ph), cam.s(R.uniform(3, 6)), C('#9fdcff'), min(1, (1 - ph) * 3) * 0.7, 0.9, 0.6)
    tag(c.cv, '물', *cam.p(-110, 60), (0.15, 0.5, 0.85), 32, pop=pop_k(c.u, 0.2))
    tag(c.cv, '소금', *cam.p(110, 60), (0.45, 0.5, 0.6), 32, pop=pop_k(c.u, 0.32))
    scene_glow(c.cv, c.rng, 0.8, 0.5)

def evidence_scale(c):
    """그것만으론 부족: 저울에서 물·소금 쪽이 가볍게 올라가고, 다른 원인(?) 쪽이 내려감."""
    cam = cam_push(c.cv, c.u, 1.04, 0.96, cx=(0, 0), cy=(-20, -10))
    bg(c.cv, '#1d1830', '#06050c', glow='#4a3a7a', glow_xy=(0.5, 0.35), glow_r=0.75)
    ang = 0.32 * overshoot(sstep(0.1, 0.6, c.u), 2.0) + 0.015 * math.sin(c.t * 3)
    # 기둥
    vtube(c.cv, [cam.p(0, 230), cam.p(0, -110)], cam.s(12), C('#c9a25a'), spec=0.8)
    ellipse_puff(c.cv, *cam.p(0, 238), cam.s(90), cam.s(22), C('#b48a46'), spec=0.7)
    L = 230; ca, sa = math.cos(ang), math.sin(ang)
    pl = (-L * ca, -120 - L * sa); pr = (L * ca, -120 + L * sa)
    vtube(c.cv, [cam.p(*pl), cam.p(0, -120), cam.p(*pr)], cam.s(9), C('#e0b860'), spec=0.85)
    sphere(c.cv, *cam.p(0, -120), cam.s(17), C('#f2c96a'), 1, 0.9, 0.5)
    for side, p in ((-1, pl), (1, pr)):
        bx, by = p[0], p[1] + 120
        for dx in (-50, 50): tube(c.cv, [cam.p(*p), cam.p(bx + dx, by)], cam.s(1.8), C('#e8d6a0'), a=0.8, spec=0.6)
        ellipse_puff(c.cv, *cam.p(bx, by + 6), cam.s(78), cam.s(16), C('#d7b060'), spec=0.85)
        if side < 0:
            pts = water_drop_shape(*cam.p(bx - 22, by - 34), cam.s(20))
            puff_poly(c.cv, pts, C('#7fd0ff'), soft=cam.s(7), spec=0.9, rim=0.7, col2=C('#2f8fd6'))
            salt_cube(c.cv, *cam.p(bx + 26, by - 18), cam.s(13), 0.3)
        else:
            k = 0.85 + 0.15 * math.sin(c.t * 5)
            glow_dot(c.cv, *cam.p(bx, by - 48), cam.s(50), C('#b08aff'), 0.45 * k)
            puff_text(c.cv, '?', *cam.p(bx, by - 52), cam.s(86), C('#c8a8ff'), col2=C('#7a4ae0'))
    if c.u > 0.55: tag(c.cv, '부족', *cam.p(pl[0], pl[1] + 175), (0.85, 0.3, 0.3), 32, pop=pop_k(c.u, 0.55))
    scene_glow(c.cv, c.rng, 0.8, 0.5)

def nerve_fatigue_label(c):
    """신경 피로설: 운동신경 세포 → 축삭 → 근육. 신호가 들쭉날쭉, 지친 세포(땀방울)."""
    cam = cam_push(c.cv, c.u, 1.0, 1.12, cx=(-60, 20), cy=(10, 0))
    bg(c.cv, '#0e1730', '#03050c', glow='#2a3f80', glow_xy=(0.3, 0.45), glow_r=0.7)
    back = c.cv.copy(); fibers_bg(back, Cam(c.cv, 200, 0, 0.8), c.t, n=6, ys=(-250, 250), col=FIB * 0.7, r=24); c.cv[:] = blur(back, 7) * 0.8 + c.cv * 0.2
    sx, sy = -230, -20
    neuron(c.cv, cam, sx, sy, 46, C('#8a7cff'), c.t, 7, seed=3)
    ax = [(sx + 40, sy + 10), (-60, 40), (100, -10), (260, 30), (340, 10)]
    ax = resample(chaikin(ax, 3), 6)
    tube(c.cv, [cam.p(*p) for p in ax], cam.s(7), C('#9a8cff'), spec=0.6)
    for i in range(0, len(ax) - 6, 9):        # 말이집 마디
        tube(c.cv, [cam.p(*ax[i]), cam.p(*ax[i + 5])], cam.s(11), C('#e9e3ff'), spec=0.7, a=0.9)
    for k in range(4):                        # 근육 쪽 끝 가지
        e = (340 + 40 * math.cos(k * 1.4 - 0.6), 10 + 50 * math.sin(k * 1.4 - 0.6))
        tube(c.cv, [cam.p(340, 10), cam.p(*e)], cam.s(4), C('#9a8cff'), spec=0.6); sphere(c.cv, *cam.p(*e), cam.s(7), NERVE, 1, 0.8, 0.4)
    # 들쭉날쭉한 신호(점점 흐려지고 깜빡)
    pp = [cam.p(*p) for p in ax]
    for j in range(3):
        ph = (c.t * 1.3 + j * 0.37) % 1.0
        flick = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(c.t * 23 + j * 4)) ** 2
        k = (1 - 0.6 * c.u) * flick
        i = int(ph * (len(pp) - 1)); glow_dot(c.cv, *pp[i], cam.s(9), NERVE, k)
    fl = 0.75 + 0.25 * math.sin(c.t * 13)
    glow_dot(c.cv, *cam.p(sx, sy), cam.s(60), C('#b0a0ff'), 0.25 * fl)
    dx, dy = cam.p(sx + 46, sy - 56 + 6 * math.sin(c.t * 4))
    puff_poly(c.cv, water_drop_shape(dx, dy, cam.s(10)), C('#9fdcff'), soft=cam.s(4), spec=0.9, rim=0.7)
    if c.u > 0.3: tag(c.cv, '신경 피로', 360, 490, (0.42, 0.32, 0.85), 34, pop=pop_k(c.u, 0.3))
    scene_glow(c.cv, c.rng, 0.78, 0.55)

def helix(x0, x1, y, r, turns, ph=0.0, n=120, sq=0.45):
    xs = np.linspace(x0, x1, n); q = (xs - x0) / (x1 - x0) * turns * 6.283 + ph
    return np.stack([xs + r * sq * np.sin(q) * 0.2, y + r * np.cos(q)], 1), np.sin(q)

def spindle_sensor_green(c):
    """근방추('더 당겨' 센서): 근섬유 사이 방추, 가운데 초록 나선 신경 → 늘어나면 초록 신호가 위로."""
    st = 0.5 + 0.5 * math.sin(c.t * 3.2)
    cam = cam_push(c.cv, c.u, 1.3, 1.45, cx=(-20, 10), cy=(20, 10), rot=(0.04, -0.02))
    bg(c.cv, '#1d0b16', '#070308', glow='#4a1830', glow_xy=(0.5, 0.5), glow_r=0.8)
    back = c.cv.copy(); fibers_bg(back, Cam(c.cv, 0, 0, 0.7), c.t, n=8, ys=(-380, 380), col=FIB * 0.6, r=26, stretch=st); c.cv[:] = blur(back, 6)
    fibers_bg(c.cv, cam, c.t, n=2, ys=(-120, 130), col=FIB, r=34, stretch=st)
    L = 230 * (1 + 0.06 * st)
    ang = np.linspace(0, 2 * np.pi, 60, endpoint=False)
    caps = [cam.p(L * math.cos(q), 46 * math.sin(q) * (abs(math.cos(q)) ** 0.0) * (1 - 0.6 * abs(math.cos(q)) ** 6)) for q in ang]
    puff_poly(c.cv, caps, C('#f6d7e0'), soft=cam.s(12), spec=0.8, rim=0.8, a=0.45)
    for yy in (-14, 0, 14):
        tube(c.cv, [cam.p(-L * 0.92, yy * 0.6), cam.p(0, yy), cam.p(L * 0.92, yy * 0.6)], cam.s(5), C('#e86a78'), spec=0.6)
    hp, sn = helix(-60 * (1 + 0.15 * st), 60 * (1 + 0.15 * st), 0, 26, 5, c.t * 2)
    back_seg = [cam.p(*p) for p, s in zip(hp, sn)]
    tube(c.cv, back_seg, cam.s(3.6), GREEN, spec=0.9, rim=0.6)
    nerve = [(0, -24), (10, -90), (-10, -160), (10, -300)]
    nv = [cam.p(*p) for p in chaikin(nerve, 3)]
    tube(c.cv, nv, cam.s(5.5), GREEN * 0.85, spec=0.7)
    pulse_along(c.cv, nv[::-1], (c.t * (1.2 + 1.6 * st)) % 1, GREEN, r=cam.s(8), n=3, spacing=0.33)
    glow_dot(c.cv, *cam.p(0, 0), cam.s(40), GREEN, 0.3 + 0.3 * st)
    for sx in (-1, 1): arrow(c.cv, *cam.p(sx * (L + 20), 0), *cam.p(sx * (L + 70 + 20 * st), 0), col=(1, 0.9, 0.5), w=6, a=0.9)
    if c.u > 0.25: tag(c.cv, '더 당겨', 360, 470, (0.15, 0.65, 0.35), 34, pop=pop_k(c.u, 0.25))
    scene_glow(c.cv, c.rng, 0.78, 0.6)

def tendon_sensor_red(c):
    """골지힘줄기관('그만 당겨' 센서): 근섬유가 힘줄로 이어지는 곳, 콜라겐 사이 빨간 신경 가지."""
    cam = cam_push(c.cv, c.u, 1.25, 1.4, cx=(10, -20), cy=(10, 0), rot=(-0.05, 0.02))
    bg(c.cv, '#1c0d14', '#060306', glow='#4a2230', glow_xy=(0.55, 0.5), glow_r=0.8)
    pull = 0.5 + 0.5 * math.sin(c.t * 3.0)
    for i in range(7):                       # 근섬유 → 힘줄
        y = -150 + i * 50
        pts = [cam.p(x, y * (1 - 0.55 * sstep(-120, 60, x)) + 3 * math.sin(x * 0.02 + i)) for x in np.linspace(-520, 60, 14)]
        tube(c.cv, pts, cam.s(22 - 8 * 0), FIB * (0.85 + 0.15 * math.sin(i)), spec=0.55, rim=0.4)
    for i in range(10):                      # 콜라겐 다발(물결 → 팽팽)
        y = -90 + i * 20; amp = 6 * (1 - pull)
        pts = [cam.p(x, y * 0.95 + amp * math.sin(x * 0.06 + i)) for x in np.linspace(0, 560, 30)]
        tube(c.cv, pts, cam.s(8), C('#f3e9dc') * (0.9 + 0.1 * math.sin(i * 2)), spec=0.75, rim=0.5)
    caps = [cam.p(80 + 85 * math.cos(q), 70 * math.sin(q)) for q in np.linspace(0, 2 * np.pi, 50, endpoint=False)]
    puff_poly(c.cv, caps, C('#ffe2e6'), soft=cam.s(12), spec=0.8, rim=0.8, a=0.35)
    R = np.random.default_rng(8)
    tips = []
    for j in range(6):                       # 신경 가지(콜라겐 사이로)
        y0 = -50 + j * 20; pts = [(20 + 25 * k, y0 + 10 * math.sin(k * 1.7 + j)) for k in range(7)]
        tube(c.cv, [cam.p(*p) for p in pts], cam.s(2.8), STOP, spec=0.8)
        tips += [pts[2], pts[5]]
    nv = [cam.p(*p) for p in chaikin([(80, -60), (90, -130), (60, -200), (80, -320)], 3)]
    tube(c.cv, nv, cam.s(6), STOP * 0.85, spec=0.7)
    for p in tips: glow_dot(c.cv, *cam.p(*p), cam.s(5), STOP, 0.5 + 0.5 * pull)
    pulse_along(c.cv, nv, (c.t * (1.0 + 1.5 * pull)) % 1, STOP, r=cam.s(8), n=3, spacing=0.33)
    arrow(c.cv, *cam.p(450, 140), *cam.p(560, 140), col=(1, 0.9, 0.5), w=6, a=0.6 + 0.4 * pull)
    if c.u > 0.25: tag(c.cv, '그만 당겨', 360, 470, (0.85, 0.2, 0.28), 34, pop=pop_k(c.u, 0.25))
    scene_glow(c.cv, c.rng, 0.78, 0.6)

def two_paths(cv, cam, t, u, red_k, green_k=1.0, red_rate=1.0):
    """근육(아래)에서 척수(위)로 가는 두 신경: 초록(더 당겨) + 빨강(그만)."""
    gx = [cam.p(*p) for p in chaikin([(-110, 210), (-140, 60), (-90, -80), (-60, -230)], 3)]
    rx = [cam.p(*p) for p in chaikin([(110, 210), (140, 60), (90, -80), (60, -230)], 3)]
    tube(cv, gx, cam.s(7), GREEN * 0.8, spec=0.7)
    tube(cv, rx, cam.s(7), STOP * (0.35 + 0.5 * red_k), spec=0.7, a=0.5 + 0.5 * red_k)
    pulse_along(cv, gx[::-1], (t * 1.6) % 1, GREEN, r=cam.s(10), n=4, spacing=0.25)
    for j in range(3):
        ph = (t * red_rate + j * 0.33) % 1
        fl = (0.5 + 0.5 * math.sin(t * 19 + j * 3)) ** 2
        i = int((1 - ph) * (len(rx) - 1)); glow_dot(cv, *rx[i], cam.s(10), STOP, red_k * (0.4 + 0.6 * fl))

def inhibit_signal_fade(c):
    """지치면 '그만' 신호가 약해짐: 초록 신호는 그대로, 빨간 신호는 깜빡이며 흐려짐."""
    cam = cam_push(c.cv, c.u, 1.2, 1.05, cx=(0, 0), cy=(-10, 0))
    bg(c.cv, '#121a2c', '#04060b', glow='#2a3a5a', glow_xy=(0.5, 0.2), glow_r=0.7)
    sp = c.cv.copy(); spinal_section(sp, Cam(c.cv, 0, -10, 0.9), 0, -330, 1.0, c.t); c.cv[:] = blur(sp, 5)
    fibers_bg(c.cv, cam, c.t, n=3, ys=(200, 280), col=FIB, r=30, stretch=0.5 + 0.5 * math.sin(c.t * 3))
    rk = 1 - 0.85 * ease(c.u)
    two_paths(c.cv, cam, c.t, c.u, rk, red_rate=1.2 - 0.7 * c.u)
    tag(c.cv, '더 당겨', *cam.p(-210, 0), (0.15, 0.65, 0.35), 30)
    tag(c.cv, '그만', *cam.p(215, 0), (0.85, 0.2, 0.28), 30, a=0.3 + 0.7 * rk)
    scene_glow(c.cv, c.rng, 0.78, 0.6)

def spinal_signal_loop(c):
    """척수의 수축 명령이 멈추지 않음: 감각 신호(초록) 들어가고 운동신경(주황)이 근육으로 신호를 계속 쏨."""
    cam = cam_push(c.cv, c.u, 1.0, 1.12, cx=(60, 40), cy=(-10, 0), rot=(0.06, -0.04))
    bg(c.cv, '#10162a', '#04050b', glow='#2a3460', glow_xy=(0.4, 0.45), glow_r=0.75)
    mus = c.cv.copy(); fibers_bg(mus, Cam(c.cv, -300, 0, 0.8), c.t, n=5, ys=(-180, 180), col=FIB, r=30, stretch=0.8); c.cv[:] = blur(mus, 4)
    spinal_section(c.cv, cam, -120, 0, 1.0, c.t)
    dr = [cam.p(*p) for p in chaikin([(-60, -80), (20, -150), (160, -150), (330, -60), (460, -20)], 3)]
    vr = [cam.p(*p) for p in chaikin([(-70, 80), (10, 150), (160, 150), (330, 60), (460, 20)], 3)]
    tube(c.cv, dr, cam.s(9), GREEN * 0.8, spec=0.7)
    sphere(c.cv, *cam.p(100, -158), cam.s(20), GREEN * 0.9, 1, 0.7, 0.5)       # 뒤뿌리 신경절
    tube(c.cv, vr, cam.s(10), ORANGE * 0.85, spec=0.7)
    mx, my = cam.p(-80, 60)
    sphere(c.cv, mx, my, cam.s(18), ORANGE, 1, 0.8, 0.5); glow_dot(c.cv, mx, my, cam.s(30), ORANGE, 0.5 + 0.3 * math.sin(c.t * 14))
    pulse_along(c.cv, dr[::-1], (c.t * 1.1) % 1, GREEN, r=cam.s(9), n=2, spacing=0.5)
    pulse_along(c.cv, vr, (c.t * 1.9) % 1, ORANGE, r=cam.s(11), n=4, spacing=0.25)
    ix, iy = cam.p(-120, -20)
    sphere(c.cv, ix, iy, cam.s(9), STOP * 0.6, 0.6 + 0.2 * math.sin(c.t * 20), 0.6, 0.3)       # 약해진 억제 세포
    # 되도는 고리 화살표
    lp = [cam.p(-120 + 70 * math.cos(q), 70 * math.sin(q)) for q in np.linspace(-2.2 + c.t * 3, 1.8 + c.t * 3, 30)]
    dash_line(c.cv, lp, (1, 0.8, 0.3), w=4, phase=c.t * 40, a=0.8)
    tag(c.cv, '척수', *cam.p(-120, -175), (0.5, 0.4, 0.65), 32, pop=pop_k(c.u, 0.15))
    scene_glow(c.cv, c.rng, 0.78, 0.6)

def muscle_knot_tight(c):
    """근육이 그대로 굳음: 큰 근육 덩어리가 짧고 굵게 뭉친 채 잠겨 부들부들, 양쪽 힘줄이 안으로 당겨짐."""
    k = overshoot(sstep(0.0, 0.35, c.u), 2.5); sh = 1.6 * math.sin(c.t * 57) * sstep(0.25, 0.4, c.u)
    cam = cam_push(c.cv, c.u, 1.05, 1.2, cx=(0 + sh, 0 + sh), cy=(10, 0), rot=(-0.1, -0.05))
    bg(c.cv, '#1a0a14', '#060208', glow='#5a1430', glow_xy=(0.5, 0.5), glow_r=0.8)
    back = c.cv.copy(); fibers_bg(back, Cam(c.cv, 0, 0, 0.7), c.t, n=7, ys=(-380, 380), col=FIB * 0.45, r=26); c.cv[:] = blur(back, 8)
    L = lerp(260, 175, k); Wd = lerp(70, 112, k)
    for sg in (-1, 1):
        vtube(c.cv, [cam.p(sg * (L - 10), 0), cam.p(sg * (L + 140), 0)], [cam.s(16), cam.s(11)], TENDON, spec=0.8)
    top = [(L * f, -Wd * (1 - f * f) ** 0.75 - 8) for f in np.linspace(-1, 1, 21)]
    outline = top + [(x, -y) for x, y in reversed(top)]
    puff_poly(c.cv, [cam.p(*q) for q in outline], mixc(FIB, C('#ff3b3b'), 0.3 * k), soft=cam.s(34), spec=0.65, rim=0.5, sss=0.35, col2=FIB * 0.6)
    for j in range(-4, 5):
        ln = [cam.p(L * f * 0.95, j * (Wd / 5.2) * (1 - f * f) ** 0.75 + 2 * math.sin(f * 9 + j) * k) for f in np.linspace(-1, 1, 22)]
        tube(c.cv, ln, cam.s(1.8), FIB * 0.55, a=0.4, spec=0.1, rim=0)
    g = k * (0.6 + 0.4 * math.sin(c.t * 12))
    glow_dot(c.cv, *cam.p(0, 0), cam.s(150), C('#ff2a3a'), 0.3 * g)
    for sg in (-1, 1):
        x0 = sg * (L + 150); arrow(c.cv, *cam.p(x0, -60), *cam.p(x0 - sg * 70, -60), col=(1, 0.4, 0.4), w=7, a=min(1, k))
    nv = [cam.p(*p) for p in chaikin([(-40, -320), (-30, -200), (-10, -Wd + 6)], 3)]
    tube(c.cv, nv, cam.s(5), ORANGE * 0.85, spec=0.7)
    pulse_along(c.cv, nv, (c.t * 2.2) % 1, ORANGE, r=cam.s(9), n=3, spacing=0.33)
    if c.u > 0.3: tag(c.cv, '굳음', 360, 490, (0.85, 0.2, 0.28), 34, pop=pop_k(c.u, 0.3))
    scene_glow(c.cv, c.rng, 0.78, 0.55)

def research_page(c):
    """원인은 아직 연구 중: 기울어진 논문 위로 글줄이 써지고 돋보기가 훑음, 여러 원인 아이콘이 맴돎."""
    cam = cam_push(c.cv, c.u, 1.0, 1.1, cx=(0, 10), cy=(0, -10), rot=(-0.06, 0.0))
    bg(c.cv, '#13203a', '#04070d', glow='#2c4a7a', glow_xy=(0.5, 0.45), glow_r=0.8)
    pg = [cam.p(*p) for p in [(-170, -200), (170, -215), (185, 200), (-160, 215)]]
    poly(c.cv, [(x + 12, y + 14) for x, y in pg], C('#000000'), a=0.35, blur_r=10)
    puff_poly(c.cv, pg, C('#f6f8fc'), soft=10, spec=0.4, rim=0.3, col2=C('#d8e0ee'))
    n_lines = 9; prog = c.u * 1.2
    for i in range(n_lines):
        f = clamp(prog * n_lines - i);
        if f <= 0: continue
        y = -150 + i * 36; L = (260 if i % 3 != 2 else 170) * f
        tube(c.cv, [cam.p(-135, y), cam.p(-135 + L, y)], cam.s(4.5), C('#8a9ab8') if i else C('#3a6ad0'), spec=0.3)
    ang = c.t * 1.6; mx, my = cam.p(40 + 90 * math.cos(ang), -10 + 70 * math.sin(ang))
    sphere(c.cv, mx, my, cam.s(52), C('#cfefff'), 0.28, 0.98, 0.9, CYAN, 0.1)
    tube(c.cv, [(mx, my), (mx, my)], 1, C('#000000'), a=0)
    from bsx import tube as _t
    ring = [(mx + cam.s(54) * math.cos(q), my + cam.s(54) * math.sin(q)) for q in np.linspace(0, 6.3, 40)]
    tube(c.cv, ring, cam.s(6), C('#3a4660'), spec=0.8)
    tube(c.cv, [(mx + cam.s(38), my + cam.s(38)), (mx + cam.s(95), my + cam.s(95))], cam.s(10), C('#3a4660'), spec=0.8)
    for i, kind in enumerate(('drop', 'salt', 'bolt', 'q')):
        a2 = c.t * 0.9 + i * 1.57; ox, oy = cam.p(260 * math.cos(a2), -10 + 170 * math.sin(a2))
        if kind == 'drop': puff_poly(c.cv, water_drop_shape(ox, oy, cam.s(18)), C('#7fd0ff'), soft=cam.s(6), spec=0.9, rim=0.7, col2=C('#2f8fd6'))
        elif kind == 'salt': salt_cube(c.cv, ox, oy, cam.s(16), c.t)
        elif kind == 'bolt': bolt(c.cv, ox, oy, cam.s(22))
        else: puff_text(c.cv, '?', ox, oy, cam.s(56), C('#c8a8ff'), col2=C('#7a4ae0'))
    if c.u > 0.4: tag(c.cv, '연구 중', 360, 495, (0.2, 0.45, 0.8), 34, pop=pop_k(c.u, 0.4))
    scene_glow(c.cv, c.rng, 0.82, 0.45)

def brake_release_muscle(c):
    """지친 근육의 브레이크가 약해짐: 빨간 캘리퍼가 힘이 빠져 벌어지고, 원판(수축)이 멈추지 않고 돔."""
    cam = cam_push(c.cv, c.u, 1.0, 1.15, cx=(0, 0), cy=(0, -15), rot=(0.05, -0.02))
    bg(c.cv, '#1a0d14', '#050306', glow='#5a2030', glow_xy=(0.5, 0.45), glow_r=0.8)
    back = c.cv.copy(); fibers_bg(back, Cam(c.cv, 0, 0, 0.7), c.t, n=7, ys=(-380, 380), col=FIB * 0.55, r=26); c.cv[:] = blur(back, 7)
    rel = ease(sstep(0.2, 0.7, c.u))
    spin = c.t * (0.6 + 5.5 * rel ** 1.5) + rel * 2
    cx, cy = cam.p(0, 20); R = cam.s(165)
    sphere(c.cv, cx, cy, R, C('#b9c2cf'), 1, 0.9, 0.6, None, 0.1, squash=1.0)
    sphere(c.cv, cx, cy, R * 0.82, C('#8f99a8'), 1, 0.7, 0.3)
    for k in range(10):
        a = spin + k * 0.628; hx, hy = cx + R * 0.62 * math.cos(a), cy + R * 0.62 * math.sin(a)
        sphere(c.cv, hx, hy, R * 0.07, C('#2a2f3a'), 1, 0.4, 0.2)
        if rel > 0.3:
            for j in range(1, 4): sphere(c.cv, cx + R * 0.62 * math.cos(a - j * 0.07), cy + R * 0.62 * math.sin(a - j * 0.07), R * 0.06, C('#2a2f3a'), 0.25 * rel / j, 0.3, 0.1)
    sphere(c.cv, cx, cy, R * 0.32, C('#d33a45'), 1, 0.8, 0.5)
    glow_dot(c.cv, cx, cy, R * 0.3, C('#ff7a5a'), 0.2 + 0.5 * rel * (0.7 + 0.3 * math.sin(c.t * 20)))
    # 캘리퍼(위쪽)
    gap = 34 * rel; cal_y = cy - R * 0.84
    for sg in (-1, 1):
        pts = round_rect_pts(cx - R * 0.42, cal_y - R * 0.22 + sg * (R * 0.0) - (gap if sg < 0 else -gap) * 0, cx + R * 0.42, cal_y + R * 0.22, R * 0.12)
    pad_k = 1 - 0.6 * rel
    puff_poly(c.cv, round_rect_pts(cx - R * 0.45, cal_y - R * 0.3 - gap, cx + R * 0.45, cal_y + R * 0.05 - gap, R * 0.14), mixc(C('#e8323f'), C('#7a4a50'), rel * 0.6), soft=R * 0.1, spec=0.8, rim=0.5)
    face(c.cv, cx, cal_y - R * 0.13 - gap, R * 0.2, c.t, 'pain' if rel > 0.4 else 'smile', blush=0.25)
    if rel > 0.4:
        puff_poly(c.cv, water_drop_shape(cx + R * 0.5, cal_y - R * 0.35 - gap + 4 * math.sin(c.t * 5), R * 0.06), C('#9fdcff'), soft=4, spec=0.9)
    if c.u > 0.35: tag(c.cv, '브레이크', 360, 500, (0.85, 0.2, 0.28), 34, pop=pop_k(c.u, 0.35))
    scene_glow(c.cv, c.rng, 0.78, 0.55)

def end(c):
    """끝: 귀여운 종아리 근육 캐릭터가 쭉 기지개 켜고 통통 튀며 웃음(위 2/3)."""
    bg(c.cv, '#2a1030', '#0a0512', glow='#7a3a6a', glow_xy=(0.5, 0.3), glow_r=0.7)
    hop = abs(math.sin(c.t * 4.0)); land = (1 - hop) ** 4
    stretch = 1 + 0.12 * math.sin(c.t * 2.2)
    cx, cy = 360, 175 - 36 * hop
    rings(c.cv, cx, cy, c.t, C('#ffd27a'), n=3, rate=0.8, r0=110, maxr=210, w=3, k=0.35)
    L = 120 * stretch; W_ = 62 / math.sqrt(stretch) * (1 + 0.08 * land)
    vtube(c.cv, [(cx - L - 70, cy), (cx - L + 10, cy)], [10, 14], TENDON, spec=0.8)
    vtube(c.cv, [(cx + L - 10, cy), (cx + L + 70, cy)], [14, 10], TENDON, spec=0.8)
    top = [(cx + L * f, cy - (W_ * 1.05 * (1 - f * f) ** 0.8 + 6) + 3 * math.sin(c.t * 6 + f * 3)) for f in np.linspace(-1, 1, 21)]
    bot = [(cx + L * f, cy + (W_ * 1.05 * (1 - f * f) ** 0.8 + 6) + 3 * math.sin(c.t * 6 + f * 3)) for f in np.linspace(1, -1, 21)]
    puff_poly(c.cv, top + bot, C('#e9505a'), soft=26, spec=0.65, rim=0.5, sss=0.35, col2=C('#b8333e'))
    for k in range(-2, 3):
        ln = [(cx + L * f, cy + 24 + k * 9 * (1 - f * f)) for f in np.linspace(-0.85, 0.85, 14)]
        tube(c.cv, ln, 1.6, C('#b8333e'), a=0.35, spec=0.1, rim=0)
    face(c.cv, cx, cy - 10, 56, c.t, 'happy' if (c.t % 3) < 2.2 else 'wink')
    for sg in (-1, 1):     # 작은 팔(만세)
        vtube(c.cv, [(cx + sg * 88, cy - 14), (cx + sg * 128, cy - 52 - 10 * hop), (cx + sg * 124, cy - 86 - 10 * hop)], [9, 8, 7], C('#e9505a'), spec=0.6)
        sphere(c.cv, cx + sg * 124, cy - 90 - 10 * hop, 11, C('#f06a72'), 1, 0.7, 0.4)
    sparkles(c.cv, c.t, 360, 170, 270, 120, n=9)
    particles(c.cv, 77, 14, c.t, C('#ffc0e0'), area=(40, 20, 680, 340), r=(1.5, 3.5), speed=(-15, -35), a=0.5)
    bloom(c.cv, 0.8, 10, 0.5); finish(c.cv, c.rng, vig=0.35)

SHOTS = {'calf_cramp_grab': calf_cramp_grab, 'survey_people_grid': survey_people_grid, 'muscle_fiber_zoom': muscle_fiber_zoom,
         'muscle_lock': muscle_lock, 'water_salt_drop': water_salt_drop, 'evidence_scale': evidence_scale,
         'nerve_fatigue_label': nerve_fatigue_label, 'spindle_sensor_green': spindle_sensor_green, 'tendon_sensor_red': tendon_sensor_red,
         'inhibit_signal_fade': inhibit_signal_fade, 'spinal_signal_loop': spinal_signal_loop, 'muscle_knot_tight': muscle_knot_tight,
         'research_page': research_page, 'brake_release_muscle': brake_release_muscle, 'end': end}
