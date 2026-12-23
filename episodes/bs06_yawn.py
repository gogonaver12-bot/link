"""#6 하품이 옮는 진짜 이유 — 장면 모듈.
귀여운 광택 캐릭터(버디)들의 하품 전염 + 뇌·공감·실험 그래프·저울·개/침팬지·피곤 배터리.
"""
import math, numpy as np
from PIL import Image, ImageFilter
from _kitA import *

NIGHT = ('#1c1238', '#07040f', '#5a3a9a')


def night_bg(cv, t, glow_xy=(0.5, 0.42), glow='#5a3a9a', top='#1c1238', bot='#07040f'):
    bgx(cv, top, bot, glow=glow, glow_xy=glow_xy, glow_r=0.8)
    bokeh(cv, 61, 14, t, ['#8a6aff', '#ff9ad6', '#6ac8ff'], r=(10, 34), a=0.1)


def blur_layer(cv, fn, r=5, k=1.0):
    """뒤쪽 흐린 층(깊이감)."""
    lay = cv.copy(); fn(lay)
    d = np.clip(np.abs(lay - cv).sum(-1, keepdims=True) * 3, 0, 1)
    bl = blur(lay, r); dm = blur(np.repeat(d, 3, -1), r)[..., :1] * k
    cv[:] = cv * (1 - dm) + bl * dm


def yawn_rings(cv, x, y, t, col='#c9b8ff', n=4, rate=0.8, r0=40, maxr=420, k=0.7, w=6):
    for i in range(n):
        q = (t * rate + i / n) % 1
        ring(cv, x, y, r0 + (maxr - r0) * q, w * (1 + q), C(col), k * (1 - q) ** 1.5)


# ---------------------------------------------------------------- 0 훅
def yawn_face_wave(c):
    cv = c.cv; t, u = c.t, c.u
    night_bg(cv, t, (0.5, 0.62))
    cam = cam_move(cv, u, 1.0, 1.12, cy=(10, 30), t=t, sh=1.5)
    P, S = cam.p, cam.s
    def back(l):
        for i, (bx, by, col, d) in enumerate([(-255, 80, '#8fd4ff', 0.3), (255, 90, '#ff9ec4', 0.45), (-175, 20, '#b9f08a', 0.6), (180, 15, '#ffe07a', 0.72)]):
            x, y = P(bx, by); buddy_yawn(l, x, y, S(48), col, clamp((u - d) * 1.6) * 0.9 + 0.02, shadow=False)
    blur_layer(cv, back, 4)
    x, y = P(0, 140)
    yawn_rings(cv, x, y + S(20), t, n=4, rate=0.9, r0=S(90), maxr=S(460), k=0.55)
    m = buddy_yawn(cv, x, y, S(122), '#ffb37a', clamp(u * 0.82 + 0.06))
    if m > 0.5:
        for i in range(6):
            an = -2.4 + i * 0.95; rr = S(150 + 25 * math.sin(t * 6 + i))
            sparkle(cv, x + rr * math.cos(an), y - S(10) + rr * math.sin(an) * 0.8, S(9), C('#fff2c0'), 0.8 * m)
    glow_bloom(cv, 0.7, 12, 0.55); fin(cv, c.rng)


# ---------------------------------------------------------------- 1 눈이 화면 속 하품을 봄
def phone(cv, x, y, s, t, p, glow=1.0):
    panel(cv, x - 70 * s, y - 130 * s, x + 70 * s, y + 130 * s, 22 * s, '#2a2a36', '#101018', bevel=0.35)
    panel(cv, x - 60 * s, y - 116 * s, x + 60 * s, y + 116 * s, 14 * s, '#3a2a70', '#1a1440', bevel=0.0, gloss=0.25)
    glow_dot(cv, x, y, 55 * s, C('#8a6aff'), 0.35 * glow)
    buddy_yawn(cv, x, y + 6 * s, 44 * s, '#8fd4ff', p, shadow=False)
    sphere(cv, x, y - 122 * s, 3.5 * s, C('#000000'), 1, 0.9, 0.1)


def eye_watch_screen(c):
    cv = c.cv; t, u = c.t, c.u
    night_bg(cv, t, (0.35, 0.45), glow='#3a3aa0')
    cam = cam_move(cv, u, 1.12, 1.0, cx=(-30, 20), t=t, sh=1.0)
    P, S = cam.p, cam.s
    px, py = P(-175, 10); ex, ey = P(150, -10)
    # 화면 빛줄기
    for k in range(5):
        a0 = (k - 2) * 0.09
        glines(cv, [[(px + S(60), py + S(-40 + 20 * k)), (ex - S(90), ey + S(-30 + 15 * k))]], C('#9a8aff'), w=S(2), blur_r=10, k=0.12, core=0.12)
    phone(cv, px, py, S(1.0), t, clamp(u * 1.3), 1.0)
    # 큰 눈(옆얼굴 피부 위)
    poly(cv, [(ex + S(60) + S(230) * math.cos(q), ey + S(20) + S(190) * math.sin(q)) for q in np.linspace(0, 6.28, 40)], C('#c98a70'), 0.9, blur_r=S(40))
    look = (-0.55 + 0.05 * math.sin(t * 2), 0.05)
    eye_almond(cv, ex, ey, S(105), open_=1.0 - 0.15 * clamp((u - 0.7) * 3), look=look, skin='#e9a888', iris='#7a5a3a')
    # 눈동자에 비친 화면
    glow_dot(cv, ex - S(42), ey - S(6), S(6), C('#b8a8ff'), 0.7)
    glow_bloom(cv, 0.72, 10, 0.5); fin(cv, c.rng)


# ---------------------------------------------------------------- 2 30~60%가 따라 함
def crowd(cv, cam, t, wave_x, wave_t, yes_frac=0.5, seed=5, rows=3, cols=6, glow=True):
    P, S = cam.p, cam.s; R = np.random.default_rng(seed)
    yes = R.random(rows * cols) < yes_frac
    for rj in range(rows):
        depth = rows - 1 - rj; sc = 1.0 - 0.18 * depth; yy = -110 + rj * 95
        for ci in range(cols):
            i = rj * cols + ci; xx = (ci - (cols - 1) / 2) * 118 * sc + (20 if rj % 2 else 0)
            dist = math.hypot(xx - wave_x, (yy - 60) * 1.5)
            p = clamp((t - wave_t - dist / 330) / 1.3) if yes[i] else 0.0
            x, y = P(xx, yy); col = BUDDY_COLS[i % len(BUDDY_COLS)]
            if p > 0.05 and glow: glow_dot(cv, x, y, S(55 * sc), C('#c9b8ff'), 0.18 * yawn_curve(p) + 0.08)
            if yes[i]: buddy_yawn(cv, x, y, S(46 * sc), col, p * 0.92 + 0.0)
            else: buddy(cv, x, y, S(46 * sc), col, look=(clamp((wave_x - xx) / 300, -1, 1), 0))
    return yes


def crowd_yawn_ripple(c):
    cv = c.cv; t, u = c.t, c.u
    night_bg(cv, t, (0.5, 0.6))
    cam = cam_move(cv, u, 1.08, 0.95, cy=(10, -10), t=t, sh=1.0)
    yawn_rings(cv, *cam.p(0, 60), t, n=3, rate=0.7, r0=cam.s(40), maxr=cam.s(520), k=0.35)
    crowd(cv, cam, t, 0, -0.2, yes_frac=0.5)
    p = spring(clamp((u - 0.12) * 2.2), 8, 4)
    if p > 0: gtext(cv, '30~60%', 360, 70 + 8 * math.sin(t * 3), int(86 * (0.6 + 0.4 * p)), C('#ffe04a'), a=clamp(p * 1.5))
    glow_bloom(cv, 0.72, 10, 0.5); fin(cv, c.rng)


# ---------------------------------------------------------------- 3 하품 글만 읽어도
def page(cv, x, y, s, t, hi=1.0, rot=0.0):
    panel(cv, x - 95 * s, y - 120 * s, x + 95 * s, y + 120 * s, 10 * s, '#fbf6ec', '#e8dcc8', bevel=0.2, gloss=0.1)
    ink = Ink(cv)
    for k in range(9):
        yy = y - 92 * s + k * 22 * s; L = 150 if k % 3 != 2 else 100
        ink.line([(x - 75 * s, yy), (x - 75 * s + L * s, yy)], (0.55, 0.5, 0.48), 5 * s, 0.6)
    ink.over()
    for (k, xo) in ((2, -20), (5, 10), (7, -40)):
        yy = y - 92 * s + k * 22 * s
        label(cv, '하품', x + xo * s, yy, size=max(10, int(19 * s)), col=(0.25, 0.12, 0.05), box=(1, 0.86 * hi + 0.1, 0.3))


def brain_reading_glow(c):
    cv = c.cv; t, u = c.t, c.u
    night_bg(cv, t, (0.45, 0.45), glow='#4a2a8a')
    cam = cam_move(cv, u, 0.95, 1.12, cx=(0, -40), t=t, sh=1.0)
    P, S = cam.p, cam.s
    bx, by = P(-110, 0); px, py = P(190, 30)
    page(cv, px, py, S(1.0), t, hi=0.6 + 0.4 * math.sin(t * 5) ** 2)
    vx, vy = brain_pt(bx, by, S(1.0), 'visual')
    brain(cv, bx, by, S(1.0))
    # 글자 빛 알갱이가 눈→시각 영역(뒤통수)으로
    for i in range(10):
        q = (t * 0.9 + i / 10) % 1
        x = lerp(px - S(70), vx, q); y = lerp(py + S(-40 + 9 * (i % 9)), vy, q) - S(60) * math.sin(q * math.pi)
        glow_dot(cv, x, y, S(5), C('#ffe06a'), 0.9 * math.sin(q * math.pi))
    g = clamp(u * 1.6)
    glow_dot(cv, vx - S(15), vy, S(40), C('#ffd84a'), 0.5 * g)
    # 퍼지는 빛(시각 → 앞쪽 언어·운동 영역)
    for k in range(3):
        q = clamp(u * 1.4 - 0.25 * k)
        if q > 0:
            x, y = lerp(vx, bx - S(60), q), lerp(vy, by - S(10), q) + S(15 * math.sin(k * 2))
            glow_dot(cv, x, y, S(28), C('#ffb84a'), 0.35 * math.sin(q * math.pi))
    glow_bloom(cv, 0.72, 10, 0.5); fin(cv, c.rng)


# ---------------------------------------------------------------- 4 30%가 하품한 실험
def jaw_stretch_open(c):
    cv = c.cv; t, u = c.t, c.u
    night_bg(cv, t, (0.5, 0.55), glow='#6a3a9a')
    cam = cam_move(cv, u, 1.07, 0.97, cx=(-25, 15), cy=(40, 30), t=t, sh=1.0)
    P, S = cam.p, cam.s
    yes = {1, 4, 8}
    for i in range(10):
        xx = (i % 5 - 2) * 112 + (40 if i >= 5 else -40) * 0; x, y = P(xx, 40 + (i // 5) * 105)
        col = BUDDY_COLS[i % len(BUDDY_COLS)]
        if i in yes:
            d = {1: 0.0, 4: 0.18, 8: 0.36}[i]; p = clamp((u - d) * 1.8)
            glow_dot(cv, x, y, S(70), C('#ffe06a'), 0.2 + 0.25 * min(1.0, p * 3))
            buddy_yawn(cv, x, y, S(44), col, p)
        else:
            buddy(cv, x, y, S(44), col, eyes='open', look=(0.2 * math.sin(t * 2 + i), 0), a=0.85)
    # 책 페이지(실험: 글 읽기) 작은 아이콘이 위에서 흔들림
    p = spring(clamp(u * 2.0), 8, 4)
    gtext(cv, '30%', *P(0, -125 + 6 * math.sin(t * 3)), int(S(110) * (0.6 + 0.4 * p)), C('#ffe04a'), a=clamp(p * 1.4))
    glow_bloom(cv, 0.72, 10, 0.5); fin(cv, c.rng)


# ---------------------------------------------------------------- 5 왜 옮을까?
def question_brain_spark(c):
    cv = c.cv; t, u = c.t, c.u
    night_bg(cv, t, (0.5, 0.5), glow='#2a3a9a')
    cam = cam_move(cv, u, 1.2, 1.0, cy=(20, 0), t=t, sh=1.2)
    P, S = cam.p, cam.s
    bx, by = P(0, 40)
    glow_dot(cv, bx, by, S(170), C('#4a6aff'), 0.25)
    brain(cv, bx, by, S(1.15), tint=(0.95, 0.95, 1.05))
    for i in range(5):
        R = np.random.default_rng(int(t * 8) + i * 31)
        if R.random() < 0.7:
            a0 = R.uniform(-2.8, 0.2); a1 = a0 + R.uniform(0.4, 1.0); r = S(95)
            lightning(cv, bx + r * math.cos(a0), by - S(10) + r * 0.7 * math.sin(a0), bx + r * math.cos(a1) * 0.6, by - S(10) + r * 0.6 * math.sin(a1), int(t * 8) + i, col='#a8d8ff', w=S(2.5), k=0.7)
    p = spring(clamp(u * 2.2), 7, 3.5)
    gtext(cv, '?', *P(0, -140 + 10 * math.sin(t * 4)), int(S(130) * (0.5 + 0.5 * p)), C('#ffe04a'), a=clamp(p * 1.5))
    for s in (-1, 1):
        q = clamp(u * 1.8 - 0.3)
        if q > 0: gtext(cv, '?', *P(s * 190, -60 + 12 * math.sin(t * 3 + s)), int(S(60) * q), C('#ffc8f0'), a=q)
    glow_bloom(cv, 0.7, 12, 0.55); fin(cv, c.rng)


# ---------------------------------------------------------------- 6 공감
def heart(cv, x, y, s, col='#ff5a8a', a=1.0):
    sblob(cv, [(x - s * 0.5, y - s * 0.2, s * 0.62), (x + s * 0.5, y - s * 0.2, s * 0.62), (x, y + s * 0.45, s * 0.42), (x - s * 0.22, y + s * 0.2, s * 0.5), (x + s * 0.22, y + s * 0.2, s * 0.5)],
          C(col), k=s * 0.35, a=a, spec=0.85, rim=0.6, sss=0.5)


def two_brains_link(c):
    cv = c.cv; t, u = c.t, c.u
    night_bg(cv, t, (0.5, 0.45), glow='#7a3a8a')
    cam = cam_move(cv, u, 1.0, 1.12, cx=(-20, 10), t=t, sh=1.0)
    P, S = cam.p, cam.s
    ax, ay = P(-180, 60); bx_, by_ = P(180, 60)
    arc = bez((ax, ay - S(95)), ((ax + bx_) / 2, ay - S(260)), (bx_, by_ - S(95)), 30)
    glines(cv, [arc], C('#ff8ad0'), w=S(5), blur_r=12, k=0.45, core=0.6)
    for j in range(3):
        q = (t * 0.8 + j / 3) % 1; p, _ = point_on(arc, q)
        heart(cv, p[0], p[1], S(16), a=math.sin(q * math.pi))
    pa = clamp(u * 1.6); pb = clamp(u * 1.6 - 0.45)
    buddy_yawn(cv, ax, ay, S(95), '#ffb37a', pa)
    buddy_yawn(cv, bx_, by_, S(95), '#8fd4ff', pb, look=(-0.6, 0))
    heart(cv, *P(0, -40 + 6 * math.sin(t * 4)), S(34 * (1 + 0.08 * math.sin(t * 8))))
    label(cv, '공감', *P(0, 20), size=32, col=(1, 0.9, 0.95))
    glow_bloom(cv, 0.72, 10, 0.5); fin(cv, c.rng)


# ---------------------------------------------------------------- 7 낯선 사람
def stranger_faces_far(c):
    cv = c.cv; t, u = c.t, c.u
    night_bg(cv, t, (0.5, 0.5), glow='#2a2a6a', top='#121430')
    cam = cam_move(cv, u, 1.06, 0.9, t=t, sh=0.8, k=0.03)
    P, S = cam.p, cam.s
    ax, ay = P(-230, 40); bx_, by_ = P(230, 40)
    # 끊어지는 점선
    n = 16
    for i in range(n):
        q = i / (n - 1); x = lerp(ax + S(90), bx_ - S(90), q); y = ay - S(10) + S(8) * math.sin(q * 9 + t * 3)
        k = 0.5 * (1 - abs(q - 0.5) * 2 * clamp(u * 1.5)) * (0.6 + 0.4 * math.sin(t * 6 + i))
        glow_dot(cv, x, y, S(4), C('#a0a8d0'), k)
    buddy_yawn(cv, ax, ay, S(88), '#ffb37a', clamp(u * 1.4))
    # 낯선 사람: 다른 색, 살짝 반응만(입 조금)
    buddy(cv, bx_, by_, S(88), '#9aa6c8', mouth=0.15 * yawn_curve(clamp(u * 1.4 - 0.3)), eyes='open', look=(-0.5, 0), blush=0.15)
    label(cv, '낯선 사람', bx_, by_ + S(130), size=30, col=(0.85, 0.88, 1))
    glow_bloom(cv, 0.75, 10, 0.4); fin(cv, c.rng)


# ---------------------------------------------------------------- 8 가족·친구끼리
def family_yawn_chain(c):
    cv = c.cv; t, u = c.t, c.u
    night_bg(cv, t, (0.5, 0.55), glow='#a04a6a', top='#2a1230')
    cam = cam_move(cv, u, 0.98, 1.14, cy=(20, 30), t=t, sh=1.2)
    P, S = cam.p, cam.s
    mem = [(-200, 50, 82, '#ffb37a'), (-70, 80, 62, '#ff9ec4'), (50, 85, 56, '#ffe07a'), (180, 45, 80, '#8fd4ff')]
    pos = [(*P(x, y), S(r), col) for x, y, r, col in mem]
    for i in range(3):   # 이어지는 빛 고리
        (x0, y0, r0, _), (x1, y1, r1, _) = pos[i], pos[i + 1]
        q = clamp(u * 2.2 - i * 0.45)
        if q > 0:
            pts = bez((x0, y0 - r0 * 0.9), ((x0 + x1) / 2, min(y0, y1) - S(80)), (x1, y1 - r1 * 0.9), 16)
            glines(cv, [pts[:max(2, int(16 * q))]], C('#ffb0d8'), w=S(4), blur_r=10, k=0.4, core=0.7)
    for i, (x, y, r, col) in enumerate(pos):
        p = clamp(u * 2.2 - i * 0.45)
        buddy_yawn(cv, x, y, r, col, p, look=(0.5 if i < 2 else -0.5, 0))
    for i in range(6):
        an = t * 1.2 + i * 1.05
        heart(cv, *P(160 * math.cos(an) * 1.6, -120 + 30 * math.sin(an * 1.3)), S(10), a=0.7)
    glow_bloom(cv, 0.72, 10, 0.5); fin(cv, c.rng)


# ---------------------------------------------------------------- 9 공감과 상관없다는 연구
def empathy_meter_flat(c):
    cv = c.cv; t, u = c.t, c.u
    night_bg(cv, t, (0.5, 0.5), glow='#2a4a7a', top='#0f1a30')
    cam = cam_move(cv, u, 1.12, 1.0, cx=(30, 0), t=t, sh=0.8)
    P, S = cam.p, cam.s
    x0, y0 = P(-230, -170); x1, y1 = P(230, 170)
    panel(cv, x0, y0, x1, y1, S(22), '#1c2a48', '#0e1628', bevel=0.3)
    ox, oy = P(-180, 120); ex_, ey_ = P(190, -130)
    stroke(cv, [(ox, ey_), (ox, oy), (ex_, oy)], (0.85, 0.9, 1), S(4))
    label(cv, '공감', (ox + ex_) / 2, oy + S(28), size=28, col=(0.85, 0.9, 1))
    label(cv, '하품', ox - S(34), (oy + ey_) / 2, size=28, col=(0.85, 0.9, 1))
    R = np.random.default_rng(9); n = 26
    for i in range(n):
        xx = R.uniform(0.06, 0.96); yy = 0.5 + R.normal(0, 0.15)
        q = clamp(u * 2.4 - i / n)
        if q <= 0: continue
        x = lerp(ox, ex_, xx); y = lerp(oy, ey_, clamp(yy, 0.08, 0.92))
        sphere(cv, x, y, S(9) * spring(q, 10, 5), C(BUDDY_COLS[i % 7]), 1, 0.8, 0.5)
    # 거의 평평한 추세선
    q = clamp(u * 1.6 - 0.35)
    if q > 0:
        yl = lerp(oy, ey_, 0.5)
        pts = [(lerp(ox, ex_, s), yl + S(4) * math.sin(s * 8 + t * 4) * (1 - q)) for s in np.linspace(0.03, 0.03 + 0.94 * q, 20)]
        glines(cv, [pts], C('#ffe04a'), w=S(5), blur_r=8, k=0.35, core=0.9)
    glow_bloom(cv, 0.75, 10, 0.45); fin(cv, c.rng)


# ---------------------------------------------------------------- 10 아직 결론은 안 남(저울)
def balance_scale_tilt(c):
    cv = c.cv; t, u = c.t, c.u
    night_bg(cv, t, (0.5, 0.45), glow='#6a4a2a', top='#20160e')
    cam = cam_move(cv, u, 1.0, 1.12, cy=(10, 20), t=t, sh=1.0)
    P, S = cam.p, cam.s
    gold = C('#f0c050')
    ang = 0.22 * math.sin(t * 3.2) * (0.8 + 0.2 * math.sin(t * 1.3))
    px, py = P(0, -60)
    tube(cv, [P(0, 180), P(0, -60)], S(12), gold * 0.9, spec=0.9, rim=0.5)
    sblob(cv, [(*P(-80, 190), S(26)), (*P(80, 190), S(26)), (*P(0, 180), S(40))], gold * 0.85, k=S(20), spec=0.9, rim=0.5)
    L = S(220); ca, sa = math.cos(ang), math.sin(ang)
    lx, ly = px - L * ca, py - L * sa; rx, ry = px + L * ca, py + L * sa
    tube(cv, [(lx, ly), (rx, ry)], S(9), gold, spec=0.95, rim=0.5)
    sphere(cv, px, py, S(18), gold, 1, 0.95, 0.5)
    for sx_, sy_, item in ((lx, ly, 'heart'), (rx, ry, 'q')):
        hy = sy_ + S(120)
        for d in (-1, 1): stroke(cv, [(sx_, sy_), (sx_ + d * S(62), hy)], (0.95, 0.85, 0.6), S(2.5), 0.9)
        sblob(cv, [(sx_ - S(55), hy, S(18)), (sx_, hy + S(12), S(30)), (sx_ + S(55), hy, S(18))], gold * 0.95, k=S(25), spec=0.9, rim=0.5, flat=0.4)
        if item == 'heart': heart(cv, sx_, hy - S(38), S(32))
        else:
            sphere(cv, sx_, hy - S(38), S(36), C('#6a8aff'), 1, 0.8, 0.6, None, 0.4)
            gtext(cv, '?', sx_, hy - S(38), int(S(50)), C('#ffffff'), shadow=0.3)
    label(cv, '공감', lx, ly + S(170), size=28, col=(1, 0.9, 0.95))
    glow_bloom(cv, 0.72, 10, 0.5); fin(cv, c.rng)


# ---------------------------------------------------------------- 11 개·침팬지
def dog_chimp_yawn(c):
    cv = c.cv; t, u = c.t, c.u
    bgx(cv, '#12301e', '#040c07', glow='#3a7a3a', glow_xy=(0.5, 0.45), glow_r=0.85)
    bokeh(cv, 71, 16, t, ['#9aff7a', '#ffe07a', '#6affc8'], r=(10, 36), a=0.12)
    cam = cam_move(cv, u, 1.06, 1.06, cx=(-70, 70), t=t, sh=1.0)
    P, S = cam.p, cam.s
    dx_, dy_ = P(-175, 40); cx_, cy_ = P(175, 40)
    yd = yawn_curve(clamp(u * 1.7)); yc = yawn_curve(clamp(u * 1.7 - 0.55))
    dog(cv, dx_, dy_ - S(10) * yd, S(115), yawn=yd, t=t)
    chimp(cv, cx_, cy_ - S(10) * yc, S(115), yawn=yc, t=t)
    label(cv, '개', dx_, dy_ + S(150), size=30, col=(1, 1, 1))
    label(cv, '침팬지', cx_, cy_ + S(150), size=30, col=(1, 1, 1))
    glow_bloom(cv, 0.72, 10, 0.5); fin(cv, c.rng)


# ---------------------------------------------------------------- 12 피곤함
def battery(cv, x, y, s, level, t):
    panel(cv, x - 40 * s, y - 70 * s, x + 40 * s, y + 70 * s, 12 * s, '#e8eef8', '#9aa6ba', bevel=0.3)
    panel(cv, x - 16 * s, y - 82 * s, x + 16 * s, y - 66 * s, 4 * s, '#e8eef8', '#9aa6ba', bevel=0.2)
    panel(cv, x - 31 * s, y - 61 * s, x + 31 * s, y + 61 * s, 8 * s, '#1a1e28', '#0a0c12', bevel=0.0)
    col = '#5ae06a' if level > 0.5 else ('#ffc23a' if level > 0.25 else '#ff4a3a')
    for k in range(4):
        f = clamp(level * 4 - k)
        if f <= 0: continue
        yb = y + 52 * s - k * 28 * s
        a = f if not (level < 0.25 and k == 0) else 0.55 + 0.45 * abs(math.sin(t * 8))
        panel(cv, x - 24 * s, yb - 11 * s, x + 24 * s, yb + 11 * s, 4 * s, col, col, a=a, bevel=0.25, gloss=0.3)


def tired_battery_drain(c):
    cv = c.cv; t, u = c.t, c.u
    night_bg(cv, t, (0.45, 0.5), glow='#3a2a6a')
    cam = cam_move(cv, u, 1.05, 1.18, cx=(-20, 30), cy=(20, 30), t=t, sh=1.0)
    P, S = cam.p, cam.s
    lv = 1.0 - 0.85 * ease(clamp(u * 1.4))
    battery(cv, *P(-190, 0), S(1.2), lv, t)
    bx, by = P(90, 60)
    p = clamp((u - 0.45) * 1.6)
    if p > 0: buddy_yawn(cv, bx, by, S(120), '#c9a8ff', p, ztext=0.0)
    else: buddy(cv, bx, by + S(4) * math.sin(t * 2), S(120), '#c9a8ff', eyes='open', lid=0.25 + 0.5 * ease(u / 0.45), squash=0.97, ztext=t * 0.5)
    glow_bloom(cv, 0.72, 10, 0.5); fin(cv, c.rng)


# ---------------------------------------------------------------- 13 이유는 연구 중
def yawn_ripple_out(c):
    cv = c.cv; t, u = c.t, c.u
    night_bg(cv, t, (0.5, 0.5))
    cam = cam_move(cv, u, 1.35, 0.9, rot=(0.05, -0.05), t=t, sh=0.8, k=0.03)
    P, S = cam.p, cam.s
    yawn_rings(cv, *P(0, 0), t, n=4, rate=0.6, r0=S(60), maxr=S(600), k=0.4)
    items = []
    for ring_i, (rr, n) in enumerate(((0, 1), (150, 7), (285, 12), (420, 16))):
        for k in range(n):
            an = k / n * 6.283 + ring_i * 0.3
            items.append((rr * math.cos(an), rr * math.sin(an) * 0.62, rr, ring_i, k))
    items.sort(key=lambda a: a[1])
    for (xx, yy, rr, ri, k) in items:
        sc = 1.0 + yy / 900
        p = clamp((t + 0.3 - rr / 260) / 1.4)
        x, y = P(xx, yy); col = BUDDY_COLS[(ri * 3 + k) % 7]
        buddy_yawn(cv, x, y, S((60 if ri == 0 else 40) * sc), col, p)
    glow_bloom(cv, 0.72, 10, 0.5); fin(cv, c.rng)


# ---------------------------------------------------------------- 끝
def end(c):
    cv = c.cv; t = c.T
    night_bg(cv, t, (0.5, 0.32), glow='#7a4ab0', top='#2a1440')
    cam = Cam(cv, 0, -10 + 4 * math.sin(t * 0.9), 1.03 + 0.03 * math.sin(t * 0.6))
    P, S = cam.p, cam.s
    per = 2.4; ph = (t % per) / per
    x, y = P(0, -95)
    stretch = yawn_curve(ph)
    arms = (0.6 + 1.6 * stretch, 0.6 + 1.6 * stretch)
    yawn_rings(cv, x, y, t, n=3, rate=0.6, r0=S(70), maxr=S(330), k=0.3)
    buddy(cv, x, y - S(8) * stretch, S(105), '#ffb37a', mouth=stretch, eyes='squeeze' if stretch > 0.5 else ('closed' if stretch > 0.2 else 'open'),
          squash=1 + 0.1 * stretch, tear=clamp((stretch - 0.6) * 2.5), arms=arms)
    if stretch > 0.4: label(cv, '하~암', *P(170, -200), size=34, col=(1, 0.95, 0.6))
    for i in range(7):
        a = t * 0.9 + i * 0.9; r = 175 + 15 * math.sin(t * 2 + i)
        sparkle(cv, *P(math.cos(a) * r, -100 + math.sin(a) * r * 0.5), S(7 + 5 * math.sin(t * 6 + i)), C('#ffe6ff'), 0.8)
    glow_bloom(cv, 0.72, 12, 0.6); fin(cv, c.rng, vig=0.4)


SHOTS = {'yawn_face_wave': yawn_face_wave, 'eye_watch_screen': eye_watch_screen, 'crowd_yawn_ripple': crowd_yawn_ripple,
         'brain_reading_glow': brain_reading_glow, 'jaw_stretch_open': jaw_stretch_open, 'question_brain_spark': question_brain_spark,
         'two_brains_link': two_brains_link, 'stranger_faces_far': stranger_faces_far, 'family_yawn_chain': family_yawn_chain,
         'empathy_meter_flat': empathy_meter_flat, 'balance_scale_tilt': balance_scale_tilt, 'dog_chimp_yawn': dog_chimp_yawn,
         'tired_battery_drain': tired_battery_drain, 'yawn_ripple_out': yawn_ripple_out, 'end': end}
