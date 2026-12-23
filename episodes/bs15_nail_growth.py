"""#15 손톱이 발톱보다 빨리 자라는 이유 — 장면 모듈.
과학: 손톱이 새로 다 자라는 데 최소 약 6개월, 발톱은 12~18개월. Yaemsiri 외(2010): 미국 젊은 성인 22명,
손톱 월 3.47mm(약 3.5mm) vs 발톱 1.62mm(약 1.6mm) → 2배 넘게. 손발톱은 뿌리 쪽 조갑기질(nail matrix)에서
새 케라틴을 만들어 손발톱판을 앞으로 밀어냄. 작은 충격·많이 쓰임이 빠른 성장과 관련(정확한 이유는 연구 중).
"""
import math, numpy as np
from _kitD import *

NAILP = C('#ffb6bd'); NAILW = C('#fff3ea'); LUNU = C('#ffe6e6'); OLDN = C('#f3d9b8'); GLOWN = C('#ffd34d')
FSKIN = C('#ffc9a8'); FSKIN2 = C('#f4ad8a'); MATRIX = C('#ff6f9a'); KER = C('#ffe9c8')

# ======================================================================= 손톱/발톱 위에서 본 모습
def finger_top(cv, cam, x, y, w, L, t, free=8.0, newf=None, toe=False, mark=None, skin=None, glow_root=0.0, nail_only=False):
    """(x,y)=손끝 위쪽 끝(월드). w=손가락 폭, L=보이는 길이. free=손톱 끝 흰 부분 길이(월드).
    newf: 새로 자란 부분 비율(0..1, 뿌리→끝). mark: 뿌리에서 잰 표시선 위치(월드 길이)."""
    skin = FSKIN if skin is None else skin
    if not nail_only:
        x0, y0 = cam.p(x - w / 2, y); x1, y1 = cam.p(x + w / 2, y + L)
        shadow(cv, (x0 + x1) / 2 + cam.s(8), (y0 + y1) / 2 + cam.s(10), (x1 - x0) * 0.55, (y1 - y0) * 0.5, 0.35, cam.s(12))
        g_rrect(cv, x0, y0, x1, y1, (x1 - x0) * (0.5 if not toe else 0.46), skin, soft=cam.s(w * 0.22), height=1.5, spec=0.35, rim=0.35, sss=0.5, rimcol=C('#ffe2cf'))
        ink = Ink(cv)
        for k, yy in enumerate((y + L * 0.62, y + L * 0.66) if not toe else (y + L * 0.7,)):
            a_, b_ = cam.p(x - w * 0.32, yy), cam.p(x + w * 0.32, yy + 2)
            ink.line([a_, ((a_[0] + b_[0]) / 2, a_[1] - cam.s(5)), b_], (0.78, 0.5, 0.4), cam.s(2.2), 0.45)
        ink.over(cam.s(1))
    nw = w * (0.74 if not toe else 0.8)
    bed_top = y + w * (0.17 if not toe else 0.14)
    base = y + w * (1.02 if not toe else 0.84)
    ytop = bed_top - free
    nx0, ny0 = cam.p(x - nw / 2, ytop); nx1, ny1 = cam.p(x + nw / 2, base)
    nb = None if newf is None else base - clamp(newf) * (base - ytop)
    def colfn(xx, yy):
        wy = cam.cy + (yy - cam.H / 2) / cam.z; wx = cam.cx + (xx - cam.W / 2) / cam.z
        col = np.broadcast_to(NAILP, xx.shape + (3,)).copy()
        lun = ((wx - x) / (nw * 0.36)) ** 2 + ((wy - base) / (w * (0.26 if not toe else 0.2))) ** 2 < 1
        col[lun] = LUNU
        fe = wy < bed_top
        col[fe] = NAILW
        k = np.clip((bed_top - wy) / 3 + 0.5, 0, 1)[..., None]
        col = col * (1 - k) + NAILW * k
        if nb is not None:
            old = np.clip((nb - wy) / 4 + 0.5, 0, 1)[..., None]
            col = col * (1 - old * 0.55) + OLDN * old * 0.55
        return col
    g_rrect(cv, nx0, ny0, nx1, ny1, (nx1 - nx0) * (0.42 if not toe else 0.3), None, soft=cam.s(nw * 0.12), height=1.2, spec=0.85, rim=0.25, sss=0.35, colfn=colfn, shin=40)
    if nb is not None and newf < 0.995:
        bx0, by = cam.p(x - nw * 0.47, nb); bx1, _ = cam.p(x + nw * 0.47, nb)
        ink = Ink(cv); ink.line([(bx0, by), ((bx0 + bx1) / 2, by - cam.s(3)), (bx1, by)], GLOWN, cam.s(4), 1.0); ink.add(cam.s(3), 1.2); ink.over()
    if mark is not None:
        my = base - mark; mx0, myy = cam.p(x - nw * 0.25, my); mx1, _ = cam.p(x + nw * 0.25, my)
        ink = Ink(cv); ink.line([(mx0, myy), (mx1, myy)], (0.15, 0.2, 0.45), cam.s(3.2), 0.95); ink.over()
    # 큐티클(뿌리를 덮은 피부 주름)
    if not nail_only:
        arc1 = [cam.p(x + nw * 0.52 * math.cos(a_), base - w * 0.005 - w * 0.06 * math.sin(a_)) for a_ in np.linspace(0, math.pi, 18)]
        arc2 = [cam.p(x + nw * 0.5 * math.cos(a_), base + w * 0.05 - w * 0.045 * math.sin(a_)) for a_ in np.linspace(0.15, math.pi - 0.15, 14)]
        ink = Ink(cv); ink.line(arc1, (0.8, 0.5, 0.42), cam.s(w * 0.03), 0.7); ink.over(cam.s(w * 0.012))
        ink = Ink(cv); ink.line(arc2, (1, 0.9, 0.82), cam.s(w * 0.02), 0.45); ink.over(cam.s(w * 0.015))
    if glow_root > 0:
        gx, gy = cam.p(x, base + w * 0.08); glow_at(cv, gx, gy, cam.s(w * 0.35), GLOWN * 0.8, glow_root)
    # 광택 줄
    ink = Ink(cv); hx, hy0 = cam.p(x - nw * 0.2, ytop + 6); _, hy1 = cam.p(x, base - w * 0.25)
    ink.rrect(hx - cam.s(nw * 0.06), hy0, hx + cam.s(nw * 0.06), hy1, cam.s(nw * 0.06), (1, 1, 1), 0.45); ink.add(cam.s(2), 0.8)
    return base, ytop

def month_dial(cv, x, y, R, frac, nmax, cur_txt, t, col=(1, 0.82, 0.25), unit_ticks=None):
    ink = Ink(cv)
    ink.ring(x, y, R, (0.4, 0.3, 0.25), R * 0.13, 0.45)
    ink.arc(x, y, R, -90, -90 + 360 * clamp(frac), col, R * 0.13, 1.0)
    n = unit_ticks or nmax
    for k in range(n):
        an = -math.pi / 2 + k / n * 2 * math.pi; r0, r1 = R * 0.66, R * 0.78
        ink.line([(x + r0 * math.cos(an), y + r0 * math.sin(an)), (x + r1 * math.cos(an), y + r1 * math.sin(an))], (1, 1, 1), max(2, R * 0.04), 0.7)
    ink.over()
    an = -math.pi / 2 + clamp(frac) * 2 * math.pi
    glow_dot(cv, x + R * math.cos(an), y + R * math.sin(an), R * 0.12, C('#fff4c0'), 1.0)
    g_ellipse(cv, x, y, R * 0.6, R * 0.6, C('#2d1b22'), soft=R * 0.1, spec=0.5, rim=0.3)
    ink = Ink(cv); ink.text(x, y + 2, cur_txt, R * 0.34, (1, 1, 1)); ink.over()

def warm_bg(cv, t, top='#3a1f2a', bot='#120a0e', glow='#ffb07a', gxy=(0.5, 0.45)):
    bgx(cv, top, bot, glow=glow, glow_xy=gxy, glow_r=0.75)
    bokeh(cv, 15, 12, t, ['#ffd9b0', '#ffffff', '#ffc0c8'], r=(10, 32), a=0.12, drift=(4, -8))

# ======================================================================= 장면
def nail_regrow_timelapse(c):
    cv = c.cv; t = c.t; u = c.u
    warm_bg(cv, t, '#46202e', '#140a10', '#ffb07a', (0.36, 0.7))
    rings(cv, 250, 380, t, C('#ffcf80'), n=3, rate=1.0, r0=90, maxr=330, w=9, k=0.14)
    e = eback(u, 1.0); sh = 2 * math.sin(t * 31) * (1 - u)
    cam = Cam(cv, sh, 0, lerp(1.0, 1.1, e), lerp(-0.05, -0.02, e))
    nf = clamp(u * 1.15)
    finger_top(cv, cam, -120, -95, 210, 520, t, free=10 + 24 * nf, newf=nf)
    for j in range(10):
        q = (t * 1.6 + j / 10) % 1; px, py = cam.p(-120 + 80 * math.sin(j * 2.1), 260 - q * 330)
        glow_dot(cv, px, py, 3, C('#fff0c0'), 0.6 * math.sin(q * math.pi))
    m = min(6, int(nf * 6.999))
    month_dial(cv, 560, 395, 92, nf, 6, f'{m}개월', t)
    num_pill(cv, '최소 6개월', 560, 262, u, 0.55, 40)
    bloom(cv, 0.86, 10, 0.4); fin(cv, c.rng)

def toenail_slow_clock(c):
    cv = c.cv; t = c.t; u = c.u
    warm_bg(cv, t, '#1f2a3e', '#0a0e16', '#7ab8ff', (0.35, 0.5))
    e = ease(u); cam = Cam(cv, lerp(0, -10, e), lerp(-45, -55, e), lerp(1.0, 1.08, e), 0.05)
    nf = 0.15 + 0.35 * u
    finger_top(cv, cam, 20, -10, 140, 420, t, free=4, toe=True, skin=C('#f6b898'))
    finger_top(cv, cam, -150, -170, 250, 560, t, free=8 + 6 * nf, newf=nf, toe=True, skin=C('#ffc4a4'))
    months = 12 + 6 * u
    txt = '1년' if months < 15 else '1년 반'
    month_dial(cv, 575, 230, 90, months / 18, 18, txt, t, col=(0.5, 0.8, 1.0), unit_ticks=18)
    num_pill(cv, '1년~1년 반', 575, 375, u, 0.25, 38, bgc=(0.55, 0.85, 1.0))
    bloom(cv, 0.88, 10, 0.35); fin(cv, c.rng)

def person_icon(cv, x, y, s, col, t, ph=0.0):
    g_rrect(cv, x - s * 0.42, y - s * 0.05, x + s * 0.42, y + s * 0.85, s * 0.35, col, soft=s * 0.12, spec=0.55, rim=0.35)
    sphere(cv, x, y - s * 0.35 - s * 0.04 * abs(math.sin(t * 6 + ph)), s * 0.3, C('#ffd0b0'), 1, 0.6, 0.4, C('#ffffff'), 0.3)

def nail_mark_measure(c):
    cv = c.cv; t = c.t; u = c.u
    bgx(cv, '#1d2c3c', '#080d14', glow='#6fb7ff', glow_xy=(0.5, 0.4), glow_r=0.7)
    bokeh(cv, 7, 10, t, ['#bfe0ff', '#ffffff'], r=(8, 26), a=0.1, drift=(4, -6))
    cam = cam_push(cv, u, 1.0, 1.08, cx=(0, 10), cy=(0, 10))
    cols = [C('#ff8a7a'), C('#7fc8ff'), C('#ffd166'), C('#9be08a'), C('#c9a0ff')]
    n_on = int(clamp(u * 1.5) * 22 + 0.001)
    for i in range(22):
        row, colm = divmod(i, 11); x = -300 + colm * 60; y = -190 + row * 100
        p = clamp(u * 1.5 * 22 - i)
        if p <= 0: continue
        sc = bounce_in(min(1, p)); px, py = cam.p(x, y)
        person_icon(cv, px, py, cam.s(42) * sc, cols[i % 5], t, i)
    fx, fy = -60, 30
    mk = 8 + 6 * sstep(0.3, 1.0, u)
    base, ytop = finger_top(cv, cam, fx, fy, 170, 300, t, free=10, mark=mk)
    pen_y = base - mk; px, py = cam.p(fx + 50 - 100 * ((t * 1.2) % 1), pen_y)
    tube(cv, [(px, py), (px + cam.s(150), py - cam.s(130))], cam.s(12), C('#3a5bd0'), spec=0.8, r1=cam.s(15))
    tube(cv, [(px, py), (px + cam.s(16), py - cam.s(14))], cam.s(3), C('#20263a'), spec=0.6, r1=cam.s(8))
    num_pill(cv, f'{max(1, n_on)}명' if u < 0.68 else '22명', *cam.p(220, 150), u, 0.05, 46)
    bloom(cv, 0.88, 9, 0.35); fin(cv, c.rng)

def ruler(cv, cam, x, y0, y1, mm_px, t, side=1, label_every=1):
    """세로 투명 자(월드 x, y0=0mm 위치, 위로 갈수록 +mm)."""
    w = 70; x0, ya = cam.p(x - w / 2, y1); x1, yb = cam.p(x + w / 2, y0 + 20)
    g_rrect(cv, x0, ya, x1, yb, cam.s(10), C('#d8f0ff'), soft=cam.s(6), spec=0.95, rim=0.6, a=0.32, sss=0.1)
    ink = Ink(cv); n = int((y0 - y1) / mm_px)
    for k in range(n + 1):
        yy = y0 - k * mm_px; L = 26 if k % 5 == 0 else 14
        a_ = cam.p(x - side * w / 2, yy); b_ = cam.p(x - side * (w / 2 - L), yy)
        ink.line([a_, b_], (1, 1, 1), cam.s(2.2 if k % 5 == 0 else 1.5), 0.9)
        if k % 5 == 0 and k > 0:
            tx, ty = cam.p(x + side * 8, yy); ink.text(tx, ty, str(k), cam.s(18), (1, 1, 1))
    ink.over()

def grow_measure(c, toe=False):
    cv = c.cv; t = c.t; u = c.u
    if toe: warm_bg(cv, t, '#1f2a3e', '#0a0e16', '#7ab8ff', (0.4, 0.5))
    else: warm_bg(cv, t, '#3a1f2a', '#120a0e', '#ffb07a', (0.4, 0.5))
    mmp = 26.0; amt = 1.6 if toe else 3.5
    g = ease(clamp(u * 1.25))
    cam = cam_push(cv, u, 1.0, 1.07, cx=(0, -10), cy=(0, -20), rot=(0.02 if toe else -0.02, 0))
    w = 240 if toe else 200; fx, fy = -130, -205
    base_y = fy + w * (0.84 if toe else 1.02)
    mark0 = 2.6 * mmp
    finger_top(cv, cam, fx, fy, w, 560, t, free=8 + amt * mmp * g * 0.3, toe=toe, mark=mark0 + amt * mmp * g, skin=C('#ffc4a4') if toe else None)
    y0 = base_y - mark0; rx = fx + w * 0.5 + 70
    ruler(cv, cam, rx, y0, y0 - 5.4 * mmp, mmp, t, side=1)
    ink = Ink(cv)
    ink.line([cam.p(fx - w * 0.25, y0), cam.p(rx - 35, y0)], (1, 1, 1), 2, 0.55)
    ym = y0 - amt * mmp * g
    ink.line([cam.p(fx + w * 0.2, ym), cam.p(rx - 35, ym)], GLOWN, cam.s(3), 1.0); ink.over()
    ax, ay0 = cam.p(rx + 55, y0); _, ay1 = cam.p(rx + 55, ym)
    if g > 0.05: arrow(cv, ax, ay0, ax, ay1, (1, 0.83, 0.2), 6, 1.0)
    cx_, cy_ = cam.p(195, -110)
    g_rrect(cv, cx_ - 52, cy_ - 50, cx_ + 52, cy_ + 50, 12, C('#ffffff'), soft=6, spec=0.4, rim=0.2)
    g_rrect(cv, cx_ - 52, cy_ - 50, cx_ + 52, cy_ - 20, 10, C('#ff5a5a'), soft=4, spec=0.5)
    ink = Ink(cv); ink.text(cx_, cy_ + 16, '1달', 30, (0.15, 0.1, 0.1)); ink.over()
    fl = (t * 3) % 1
    if g < 0.98:
        ink = Ink(cv); ink.polygon([(cx_ - 52, cy_ - 20), (cx_ + 52, cy_ - 20), (cx_ + 52 - 104 * fl, cy_ - 20 + 70 * math.sin(fl * math.pi)), (cx_ - 52, cy_ - 20 + 2)], (1, 1, 1), 0.7 * (1 - fl)); ink.over()
    num_pill(cv, f'약 {amt * g:.1f}mm', *cam.p(195, 40), u, 0.08, 42, bgc=(0.55, 0.85, 1.0) if toe else (1, 0.86, 0.12))
    bloom(cv, 0.88, 9, 0.35); fin(cv, c.rng)

def ruler_fingernail(c): grow_measure(c, False)
def ruler_toenail(c): grow_measure(c, True)

def race_finger_toe(c):
    cv = c.cv; t = c.t; u = c.u
    warm_bg(cv, t, '#2b1d36', '#0c0812', '#ff9fd0', (0.5, 0.5))
    cam = cam_push(cv, u, 1.12, 1.2, cx=(-25, -10), cy=(10, 10), rot=(0.02, -0.01))
    g = eout(clamp(u * 1.5)); unit = 100; x0w = -190
    for k, (y, val, col, toe, txt) in enumerate(((-85, 3.5, C('#ffb347'), False, '3.5mm'), (105, 1.6, C('#6fc3ff'), True, '1.6mm'))):
        L = val * unit * g
        a_ = cam.p(x0w, y - 40); b_ = cam.p(x0w + max(L, 30), y + 40)
        g_rrect(cv, *a_, *b_, cam.s(36), col, soft=cam.s(14), spec=0.75, rim=0.4, sss=0.3)
        for j in range(3):
            q = (t * 1.2 + j / 3) % 1; px, py = cam.p(x0w + L * q, y - 18)
            glow_dot(cv, px, py, cam.s(4), C('#ffffff'), 0.5 * math.sin(q * math.pi))
        hx, hy = cam.p(x0w - 70, y + 55)
        finger_char(cv, hx, hy, cam.s(160 if not toe else 115), t, 'surprised' if not toe else 'sleepy', toe=toe, sq=1 + 0.03 * math.sin(t * 7 + k))
        tx, ty = cam.p(x0w + L + 75, y)
        ink = Ink(cv); ink.text(tx, ty, txt, cam.s(34), (1, 1, 1), 1, 4); ink.over()
    num_pill(cv, '2배 넘게!', *cam.p(130, -180), u, 0.55, 46, bgc=(1, 0.35, 0.3), fg=(1, 1, 1))
    if u > 0.55: sparkles(cv, *cam.p(x0w + 3.5 * unit - 60, -85), t, 6, 70, 50, 13)
    bloom(cv, 0.88, 9, 0.35); fin(cv, c.rng)

# ======================================================================= 손끝 옆 단면
def section(cv, cam, t, push=0.0, cells=1.0, glow=1.0, plate_flow=0.0):
    """손끝을 옆에서 자른 단면(왼쪽 = 몸쪽, 오른쪽 = 손끝). 손톱판·뿌리(조갑기질)·손톱바닥·뼈. 두께는 보기 좋게 과장."""
    bgx(cv, '#2c1220', '#0e050a', glow='#ff8aa6', glow_xy=(0.45, 0.45), glow_r=0.75)
    TH = 24
    def ptop(x): return -96 - 26 * clamp((x + 110) / 110) + 4 * clamp((x - 200) / 70) ** 2
    out = [(-560, -146), (-120, -146), (-10, -132), (0, -98), (130, -94), (230, -84), (262, -48), (268, 6), (246, 64), (180, 104), (60, 122), (-560, 128)]
    g_poly(cv, [cam.p(*p) for p in chaikin(out, 3)], C('#ff9f94'), soft=cam.s(16), height=1.5, spec=0.45, rim=0.4, sss=0.45)
    inner = [(-560, -60), (-100, -66), (130, -62), (214, -40), (234, 4), (216, 48), (150, 80), (40, 96), (-560, 102)]
    g_poly(cv, [cam.p(*p) for p in chaikin(inner, 3)], C('#ffc89a'), soft=cam.s(14), height=1.0, spec=0.25, rim=0.12, sss=0.5, a=0.85)
    bone = [(-560, -34), (-200, -36), (60, -34), (130, -30), (164, -18), (166, 8), (140, 18), (60, 14), (-200, 20), (-560, 22)]
    g_poly(cv, [cam.p(*p) for p in chaikin(bone, 3)], C('#eadcc4'), soft=cam.s(10), height=1.4, spec=0.25, rim=0.2, sss=0.3)
    ink = Ink(cv); ink.line([cam.p(-200, -40), cam.p(-200, 26)], (0.6, 0.4, 0.35), cam.s(3), 0.5); ink.over(1)
    # 손톱바닥
    bed = [(10, ptop(10) + TH), (236, ptop(236) + TH - 2), (238, ptop(238) + TH + 10), (10, ptop(10) + TH + 12)]
    g_poly(cv, [cam.p(*p) for p in bed], C('#ff6f84'), soft=cam.s(4), spec=0.5, a=0.95)
    # 조갑기질
    mat = [(-116, ptop(-116) + TH - 3), (20, ptop(20) + TH - 2), (24, ptop(24) + TH + 12), (-40, ptop(-40) + TH + 30), (-120, ptop(-120) + TH + 34)]
    mp = [cam.p(*p) for p in chaikin(mat, 2, closed=True)]
    mx, my = cam.p(-50, ptop(-50) + TH + 14)
    glow_at(cv, mx, my, cam.s(70), MATRIX * 0.6, 0.55 * glow * (0.75 + 0.25 * math.sin(t * 5)))
    g_poly(cv, mp, MATRIX, soft=cam.s(6), spec=0.75, rim=0.5, sss=0.5)
    # 손톱판
    xs = np.linspace(-112, 276 + push, 44)
    tp = [(x, ptop(x)) for x in xs]; bp = [(x, ptop(x) + TH * (0.55 + 0.45 * clamp((x + 112) / 80))) for x in xs[::-1]]
    g_poly(cv, [cam.p(*p) for p in tp + bp], C('#ffd9c6'), soft=cam.s(6), height=1.4, spec=0.95, rim=0.55, sss=0.45, a=0.95, shin=40, rimcol=C('#fff4ea'))
    ink = Ink(cv)
    for k in range(18):
        xk = -100 + ((k * 22 + plate_flow * 50 * t) % 396)
        if xk > 268 + push: continue
        ink.line([cam.p(xk, ptop(xk) + 3), cam.p(xk - 7, ptop(xk) + TH - 4)], (0.85, 0.55, 0.45), cam.s(1.8), 0.4)
    ink.over(0.5)
    if cells > 0:
        R = np.random.default_rng(5)
        for i in range(22):
            ph = (t * 0.35 + i / 22) % 1
            sx = -114 + 136 * ph + R.uniform(-4, 4); dep = (1 - ph) * R.uniform(8, 26)
            sy = ptop(sx) + TH * 0.6 + dep
            px, py = cam.p(sx, sy)
            sphere(cv, px, py, cam.s(7), mixc(C('#ff9ab9'), C('#ffe3cf'), ph), cells * min(1, (1 - ph) * 4 + 0.2), 0.7, 0.45, C('#ffffff'), 0.4, squash=1 - 0.6 * ph)
    fold = [(-560, -146), (-120, -147), (-50, -142), (-6, -134), (6, -126)] + [(x, ptop(x) - 1) for x in np.linspace(0, -112, 8)] + [(-140, -98), (-560, -98)]
    g_poly(cv, [cam.p(*p) for p in chaikin(fold, 2, closed=True)], C('#ffb59a'), soft=cam.s(10), height=1.5, spec=0.45, rim=0.4, sss=0.5)
    return mx, my

def nail_matrix_cells(c):
    cv = c.cv; t = c.t; u = c.u
    e = eback(u, 1.0)
    cam = Cam(cv, lerp(-20, -40, e), lerp(-20, -100, e), lerp(1.15, 2.1, e))
    mx, my = section(cv, cam, t, cells=1.0, glow=1.0, plate_flow=0.3)
    pop_tag(cv, '조갑기질', mx, my + cam.s(62), u, 0.45, 32, box=(0.8, 0.22, 0.42))
    arrow(cv, mx, my + cam.s(46), mx, my + cam.s(18), (1, 0.85, 0.2), 5, sstep(0.5, 0.65, u))
    if u < 0.4:
        px, py = cam.p(140, -200); pop_tag(cv, '손끝 단면', px, py, u, 0.0, 30, box=(0.3, 0.25, 0.4))
    bloom(cv, 0.9, 9, 0.35); fin(cv, c.rng)

def keratin_push(c):
    cv = c.cv; t = c.t; u = c.u
    e = ease(u)
    cam = Cam(cv, lerp(20, 110, e), lerp(-110, -112, e), lerp(2.1, 1.9, e), -0.03)
    section(cv, cam, t, push=12 * e, cells=1.0, glow=0.8, plate_flow=1.4)
    for j in range(3):
        q = (t * 0.9 + j / 3) % 1; x0 = 0 + 200 * q
        arrow(cv, *cam.p(x0, -160), *cam.p(x0 + 40, -160), (1, 0.85, 0.2), 6, math.sin(q * math.pi))
    pop_tag(cv, '케라틴', *cam.p(140, -188), u, 0.3, 32, box=(0.7, 0.45, 0.15))
    bloom(cv, 0.9, 9, 0.35); fin(cv, c.rng)

# ======================================================================= 캐릭터
def finger_char(cv, x, y, h, t, mood='surprised', toe=False, sq=1.0, tilt=0.0):
    """손가락(또는 발가락) 캐릭터: 둥근 기둥 몸 + 위에 손톱 + 얼굴."""
    w = h * (0.48 if not toe else 0.62)
    hh = h * sq
    shadow(cv, x, y + hh * 0.02, w * 0.8, w * 0.14, 0.35, 6)
    g_rrect(cv, x - w / 2, y - hh, x + w / 2, y, w * 0.5, FSKIN if not toe else C('#ffc4a4'), soft=w * 0.2, height=1.5, spec=0.45, rim=0.45, sss=0.5, rimcol=C('#ffe6d6'))
    nw = w * 0.72; ny0 = y - hh + w * 0.08; ny1 = ny0 + w * (0.9 if not toe else 0.66)
    g_rrect(cv, x - nw / 2, ny0, x + nw / 2, ny1, nw * 0.42, NAILP, soft=nw * 0.12, spec=0.9, rim=0.3, sss=0.3, shin=40)
    g_ellipse(cv, x, ny1 - w * 0.08, nw * 0.32, w * 0.12, LUNU, soft=3, spec=0.5, a=0.8)
    ink = Ink(cv); ink.rrect(x - nw * 0.28, ny0 + w * 0.08, x - nw * 0.16, ny1 - w * 0.2, 4, (1, 1, 1), 0.5); ink.add(1.5)
    fy = ny1 + (y - ny1) * 0.42
    face(cv, x, fy, w * 0.5, t, mood, hair=False, nose=False, cheek=0.7, tilt=tilt) if False else _face_on(cv, x, fy, w, t, mood)

def _face_on(cv, x, y, w, t, mood):
    ink = Ink(cv); er = w * 0.075; ex = w * 0.17
    for s_ in (-1, 1):
        if mood == 'sleepy':
            ink.arc(x + s_ * ex, y - er * 0.3, er, 20, 160, (0.15, 0.07, 0.07), max(2, w * 0.03))
        elif mood == 'happy':
            ink.arc(x + s_ * ex, y + er * 0.5, er, 200, 340, (0.15, 0.07, 0.07), max(2, w * 0.03))
        else:
            ink.ellipse(x + s_ * ex, y, er * 0.9, er * 1.2, (0.1, 0.05, 0.06))
            ink.ellipse(x + s_ * ex - er * 0.3, y - er * 0.45, er * 0.35, er * 0.35, (1, 1, 1))
        ink.ellipse(x + s_ * w * 0.3, y + w * 0.12, w * 0.07, w * 0.04, (1, 0.45, 0.5), 0.5)
    if mood == 'surprised': ink.ellipse(x, y + w * 0.17, w * 0.05, w * 0.065, (0.45, 0.08, 0.12))
    elif mood == 'happy':
        ink.polygon([(x - w * 0.1, y + w * 0.13)] + [(x + w * 0.1 * math.cos(q), y + w * 0.13 + w * 0.09 * math.sin(q)) for q in np.linspace(0, math.pi, 10)], (0.5, 0.1, 0.14))
    elif mood == 'sleepy': ink.ellipse(x, y + w * 0.16, w * 0.03, w * 0.025, (0.45, 0.1, 0.14))
    else: ink.arc(x, y + w * 0.1, w * 0.07, 25, 155, (0.4, 0.1, 0.12), max(2, w * 0.025))
    ink.over()

def qmark(cv, x, y, s, t, col=(1, 0.85, 0.2)):
    ink = Ink(cv); ink.text(x, y, '?', s, col, 1, s * 0.08); ink.over()

def question_nail(c):
    cv = c.cv; t = c.t; u = c.u
    warm_bg(cv, t, '#2d2140', '#0d0914', '#ffb0e0', (0.5, 0.5))
    cam = cam_push(cv, u, 1.0, 1.1, cx=(-20, 0), cy=(0, -10))
    hop = abs(math.sin(t * 5)) * 12
    x, y = cam.p(-100, 210); finger_char(cv, x, y - hop, cam.s(300), t, 'surprised', sq=1 + 0.02 * math.sin(t * 10))
    x2, y2 = cam.p(130, 210); finger_char(cv, x2, y2, cam.s(170), t, 'sleepy', toe=True, sq=1 + 0.03 * math.sin(t * 2))
    for j in range(2):
        q = (t * 0.6 + j / 2) % 1; zx, zy = x2 + cam.s(60 + 30 * q), y2 - cam.s(190 + 60 * q)
        ink = Ink(cv); ink.text(zx, zy, 'z', cam.s(26 + 10 * q), (0.8, 0.9, 1), 1 - q, 3); ink.over()
    qx, qy = cam.p(-100 + 120, -150 + 6 * math.sin(t * 6))
    sc = bounce_in(clamp(u / 0.25))
    if sc > 0: qmark(cv, qx, qy, cam.s(110) * sc, t)
    bloom(cv, 0.88, 9, 0.35); fin(cv, c.rng)

def research_page(c):
    cv = c.cv; t = c.t; u = c.u
    bgx(cv, '#1a2636', '#070b12', glow='#7fb8ff', glow_xy=(0.5, 0.45), glow_r=0.7)
    bokeh(cv, 9, 10, t, ['#bfe0ff', '#ffffff'], r=(8, 24), a=0.1, drift=(3, -6))
    cam = cam_push(cv, u, 1.0, 1.1, cx=(0, 10), cy=(0, -10), rot=(-0.06, -0.02))
    # 종이(살짝 기울어 떠 있음)
    fl = 6 * math.sin(t * 2)
    pw, ph_ = 250, 320; corners = [(-pw / 2, -ph_ / 2 + fl), (pw / 2, -ph_ / 2 + fl), (pw / 2, ph_ / 2 + fl), (-pw / 2, ph_ / 2 + fl)]
    P = [cam.p(-60 + a, b) for a, b in corners]
    shadow(cv, cam.p(-50, 175)[0], cam.p(-50, 175)[1], cam.s(140), cam.s(18), 0.4, 10)
    g_poly(cv, P, C('#fbfbf6'), soft=cam.s(6), spec=0.35, rim=0.15, sss=0.2, amb=0.6)
    ink = Ink(cv)
    for k in range(4):
        y = -120 + k * 22 + fl; a_ = cam.p(-160, y); b_ = cam.p(-160 + (190 if k else 140), y)
        ink.line([a_, b_], (0.55, 0.58, 0.65) if k else (0.25, 0.3, 0.45), cam.s(7 if k == 0 else 5), 1)
    # 막대 그래프(손톱 vs 발톱)
    g = eout(clamp(u * 1.4))
    for k, (hv, col) in enumerate(((3.5, (1, 0.7, 0.3)), (1.6, (0.45, 0.75, 1.0)))):
        x0 = -130 + k * 80; hh = hv * 36 * g
        a_ = cam.p(x0, 110 + fl - hh); b_ = cam.p(x0 + 50, 110 + fl)
        ink.rrect(min(a_[0], b_[0]), min(a_[1], b_[1]), max(a_[0], b_[0]), max(a_[1], b_[1]), 6, col, 1)
    for k in range(3):
        y = 135 + k * 0 + fl; a_ = cam.p(-170, y); b_ = cam.p(50, y)
    ink.line([cam.p(-170, 112 + fl), cam.p(50, 112 + fl)], (0.3, 0.3, 0.35), cam.s(2.5), 1)
    ink.over()
    # 돋보기가 훑음
    q = t * 1.3; mx, my = cam.p(-60 + 90 * math.sin(q), -10 + 60 * math.sin(q * 0.7 + 1))
    g_ellipse(cv, mx, my, cam.s(58), cam.s(58), C('#d8f0ff'), soft=cam.s(10), spec=1.0, rim=0.8, a=0.28, sss=0.1)
    ink = Ink(cv); ink.ring(mx, my, cam.s(60), (0.25, 0.25, 0.3), cam.s(10))
    ink.line([(mx + cam.s(44), my + cam.s(44)), (mx + cam.s(100), my + cam.s(100))], (0.45, 0.28, 0.16), cam.s(18)); ink.over()
    # '연구 중' + 도는 로딩
    tx, ty = cam.p(170, -110)
    pop_tag(cv, '연구 중', tx, ty, u, 0.25, 34, box=(0.15, 0.4, 0.75))
    ink = Ink(cv); a0 = (t * 360) % 360
    ink.arc(tx, ty + cam.s(80), cam.s(30), a0, a0 + 260, (0.6, 0.85, 1.0), cam.s(7)); ink.over()
    bloom(cv, 0.88, 9, 0.3); fin(cv, c.rng)

def side_finger(cv, cam, x, y, ang, L, w, t, glow=0.0):
    """옆에서 본 손가락: 끝 (x,y), ang = 끝에서 손목 쪽 방향. 손톱은 위쪽(등) 면."""
    ca, sa = math.cos(ang), math.sin(ang)
    def P(a, b): return cam.p(x + a * ca - b * sa, y + a * sa + b * ca)
    outline = [P(w * 0.5 + w * 0.5 * math.cos(q), w * 0.5 * math.sin(q)) for q in np.linspace(math.pi * 0.5, math.pi * 1.5, 16)] + [P(L, -w * 0.5), P(L, w * 0.5)]
    g_poly(cv, outline, FSKIN, soft=cam.s(w * 0.2), height=1.5, spec=0.4, rim=0.4, sss=0.5, rimcol=C('#ffe6d6'))
    sd = 1 if math.sin(ang) * 0 + (ca * 0 - sa) < 0 else -1
    # 등 쪽 = 화면에서 위쪽에 가까운 면
    up_b = 1 if (P(0, 1)[1] < P(0, -1)[1]) else -1
    nail = [P(w * 0.02, up_b * w * 0.3), P(w * 0.14, up_b * w * 0.5), P(w * 1.3, up_b * w * 0.58), P(w * 1.34, up_b * w * 0.4), P(w * 0.2, up_b * w * 0.26)]
    g_poly(cv, nail, NAILP, soft=cam.s(3), spec=0.95, rim=0.4, shin=40)
    if glow > 0:
        gx, gy = P(w * 1.15, up_b * w * 0.46); glow_at(cv, gx, gy, cam.s(w * 0.4), GLOWN, glow * 0.6)
        sparkles(cv, gx, gy - cam.s(10), t, 4, cam.s(w * 0.45), cam.s(w * 0.3), cam.s(12) * glow + 1, 1.5)
    return P

def tap_impact_nail(c):
    cv = c.cv; t = c.t; u = c.u; H, W = cv.shape[:2]
    bgx(cv, '#2e1c18', '#0e0806', glow='#ffb070', glow_xy=(0.5, 0.4), glow_r=0.7)
    cam = cam_push(cv, u, 1.1, 1.25, cx=(-20, -10), cy=(40, 70))
    ty = 160
    def dtab(d, P, s): d.rectangle([*P(*cam.p(-700, ty)), *P(*cam.p(700, 700))], fill=255)
    gshape(cv, (*cam.p(-700, ty), *cam.p(700, 700)), dtab, None, soft=cam.s(10), spec=0.5, rim=0.1, amb=0.5,
           colfn=lambda xx, yy: mixc(C('#c98a55'), C('#6a3f22'), np.clip((yy - cam.p(0, ty)[1]) / cam.s(200), 0, 1)[..., None]))
    per = 0.5; ph = (t / per) % 1
    lift = 1 - math.exp(-(ph / 0.13) ** 2) - math.exp(-((ph - 1.0) / 0.13) ** 2)
    hit = math.exp(-((min(ph, 1 - ph)) / 0.07) ** 2)
    tipy = ty - 38 - 70 * clamp(lift)
    shadow(cv, *cam.p(60, ty + 6), cam.s(130 - 40 * lift), cam.s(14), 0.4 * (1 - 0.5 * lift), 8)
    side_finger(cv, cam, 0, tipy, -0.62 - 0.12 * clamp(lift), 460, 96, t, glow=0.35 + 0.65 * hit)
    ix, iy = cam.p(0, ty)
    ring_once(cv, ix, iy, (ph * 2.2) if ph < 0.45 else 0, C('#ffe2a0'), maxr=cam.s(170), w=5, k=0.9, sq=0.3)
    pop_tag(cv, '작은 충격', W / 2 - 150, 110, u, 0.3, 32, box=(0.85, 0.35, 0.15))
    bloom(cv, 0.88, 10, 0.35); fin(cv, c.rng)

def typing_hands(c):
    cv = c.cv; t = c.t; u = c.u; H, W = cv.shape[:2]
    bgx(cv, '#1a1f2c', '#07090e', glow='#7fa8ff', glow_xy=(0.5, 0.35), glow_r=0.7)
    cam = cam_push(cv, u, 1.0, 1.1, cx=(0, 20), cy=(-20, 0), rot=(0.05, 0.02))
    x0, y0 = cam.p(-340, -230); x1, y1 = cam.p(340, 110)
    g_rrect(cv, x0, y0, x1, y1, cam.s(26), C('#2b3040'), soft=cam.s(10), spec=0.5, rim=0.3)
    keys = {}
    for r_ in range(4):
        for k in range(11):
            keys[(r_, k)] = (-290 + k * 54 + r_ * 12, -190 + r_ * 66)
    fingers = [(-1, 1), (-1, 2), (-1, 3), (-1, 4), (1, 6), (1, 7), (1, 8), (1, 9)]
    press = {i: math.exp(-((((t * 3.0 + i * 0.37 + (i % 2) * 0.5) % 1) - 0.5) / 0.1) ** 2) for i in range(8)}
    for (r_, k), (kx, ky) in keys.items():
        d = max([press[i] for i, (sd, kk) in enumerate(fingers) if r_ == 1 and k == kk] or [0])
        a_ = cam.p(kx - 22, ky - 24 + 3 * d); b_ = cam.p(kx + 22, ky + 24 + 3 * d)
        g_rrect(cv, *a_, *b_, cam.s(9), mixc(C('#e9edf5'), C('#9fc4ff'), d), soft=cam.s(6), spec=0.6, rim=0.3, amb=0.45)
    sp = math.exp(-((((t * 1.5) % 1) - 0.5) / 0.08) ** 2)
    g_rrect(cv, *cam.p(-150, 50 + 3 * sp), *cam.p(150, 92 + 3 * sp), cam.s(10), mixc(C('#e9edf5'), C('#9fc4ff'), sp), soft=cam.s(6), spec=0.6, rim=0.3, amb=0.45)
    for side in (-1, 1):
        # 엄지(스페이스바 위): 손바닥 안쪽 가장자리에서 나와 가운데로
        d = sp if side > 0 else 0.0
        ra = cam.p(side * 95, 210); rm = cam.p(side * 55, 125); rt = cam.p(side * 26, 74 + 6 * d)
        tube(cv, [ra, rm, rt], cam.s(32), FSKIN * 0.96, spec=0.4, rim=0.4, sss=0.5)
        ang = math.atan2(rt[1] - rm[1], rt[0] - rm[0]); w = cam.s(32)
        g_ellipse(cv, rt[0] - math.cos(ang) * w * 0.5, rt[1] - math.sin(ang) * w * 0.5, w * 0.58, w * 0.68, NAILP, soft=3, spec=0.95, rim=0.3, shin=40)
    for side in (-1, 1):
        g_poly(cv, [cam.p(side * 165 + dx, dy) for dx, dy in chaikin([(-120, 60), (-40, 40), (60, 44), (125, 70), (120, 400), (-110, 400)], 3, closed=True)], FSKIN, soft=cam.s(36), height=1.3, spec=0.35, rim=0.35, sss=0.5)
    for i, (side, kk) in enumerate(fingers):
        kx, ky = keys[(1, kk)]; d = press[i]
        idx = kk - 1 if side < 0 else 9 - kk
        root = (side * 165 + (kk - (2.5 if side < 0 else 7.5)) * 44, 70)
        tip = (kx, ky - 4 + 10 * d)
        a_ = cam.p(*root); b_ = cam.p(*tip)
        w = cam.s(25 if idx == 0 else 28) * (1 - 0.06 * d)
        mid = ((a_[0] + b_[0]) / 2, (a_[1] + b_[1]) / 2)
        tube(cv, [a_, mid, b_], w, FSKIN * (1 - 0.07 * d), spec=0.4, rim=0.4, sss=0.5)
        ink = Ink(cv)
        for f in (0.45,):
            px, py = a_[0] + (b_[0] - a_[0]) * f, a_[1] + (b_[1] - a_[1]) * f
            ink.arc(px, py + w * 0.2, w * 0.6, 200, 340, (0.75, 0.48, 0.38), 2, 0.5)
        ink.over(1)
        ang = math.atan2(b_[1] - a_[1], b_[0] - a_[0])
        nx, ny = b_[0] - math.cos(ang) * w * 0.5, b_[1] - math.sin(ang) * w * 0.5
        g_ellipse(cv, nx, ny, w * 0.6, w * 0.72, NAILP, soft=3, spec=0.95, rim=0.3, shin=40)
        if d > 0.5: ring_once(cv, b_[0], b_[1] - w * 0.6, (d - 0.5) / 0.5 * 0.6 + 0.2, C('#ffe2a0'), maxr=cam.s(46), w=3, k=0.8)
    pop_tag(cv, '톡톡톡', W / 2, 60, u, 0.3, 32, box=(0.85, 0.35, 0.15))
    bloom(cv, 0.9, 9, 0.3); fin(cv, c.rng)

def sneaker(cv, cam, x, y, s, t, col=None):
    """옆에서 본 운동화 + 청바지 다리. (x,y)=밑창 가운데."""
    col = C('#5f7dff') if col is None else col
    def P(a, b): return cam.p(x + a * s, y + b * s)
    shadow(cv, *P(0, 0.12), cam.s(s * 1.05), cam.s(s * 0.1), 0.45, 8)
    # 다리(바지) — 화면 위까지
    leg = [P(-0.98, -0.6), P(-0.95, -2.4), P(-0.15, -2.4), P(-0.25, -0.6)]
    g_poly(cv, leg, C('#3d5f9a'), soft=cam.s(s * 0.12), height=1.3, spec=0.3, rim=0.35, sss=0.2)
    ink = Ink(cv); ink.line([P(-0.58, -0.7), P(-0.56, -2.4)], (0.55, 0.7, 0.95), cam.s(2), 0.35); ink.over()
    upper = [(-1.0, -0.15), (-1.02, -0.55), (-0.85, -0.85), (-0.5, -0.92), (-0.25, -0.78), (0.1, -0.62), (0.55, -0.5), (0.88, -0.36), (1.02, -0.2), (1.0, -0.08)]
    up = [P(*p) for p in chaikin(upper + [(0.6, -0.02), (-0.8, -0.02)], 2, closed=True)]
    g_poly(cv, up, col, soft=cam.s(s * 0.12), height=1.5, spec=0.55, rim=0.4, sss=0.3)
    # 바짓단
    g_rrect(cv, *P(-1.02, -0.86), *P(-0.18, -0.64), cam.s(s * 0.08), C('#34528a'), soft=cam.s(s * 0.05), spec=0.35, rim=0.3)
    sole = [(-1.05, -0.2), (1.06, -0.18), (1.08, -0.05), (0.9, 0.08), (-0.95, 0.08), (-1.08, -0.05)]
    g_poly(cv, [P(*p) for p in chaikin(sole, 2, closed=True)], C('#f4f4f0'), soft=cam.s(s * 0.05), spec=0.5, rim=0.3, amb=0.5)
    ink = Ink(cv)
    for k in range(4):
        ink.line([P(-0.12 + k * 0.17, -0.72 + k * 0.055), P(0.0 + k * 0.17, -0.58 + k * 0.05)], (1, 1, 1), cam.s(s * 0.035), 0.9)
    ink.line([P(-0.95, -0.3), P(0.95, -0.28)], (1, 1, 1), cam.s(s * 0.02), 0.5)
    ink.over()
    g_ellipse(cv, *P(0.72, -0.28), cam.s(s * 0.26), cam.s(s * 0.15), C('#ffffff'), soft=cam.s(s * 0.06), spec=0.5, a=0.35)

def foot_rest_shoe(c):
    cv = c.cv; t = c.t; u = c.u
    bgx(cv, '#1d2a3a', '#080c12', glow='#8fb8e0', glow_xy=(0.5, 0.45), glow_r=0.7)
    bokeh(cv, 19, 10, t, ['#cfe6ff', '#ffffff'], r=(10, 30), a=0.1, drift=(2, -4))
    cam = cam_push(cv, u, 1.0, 1.1, cx=(-20, 20), cy=(10, -10))
    def dfl(d, P, s): d.rectangle([*P(*cam.p(-600, 170)), *P(*cam.p(600, 600))], fill=255)
    gshape(cv, (*cam.p(-600, 170), *cam.p(600, 600)), dfl, C('#2f3b4e'), soft=cam.s(8), spec=0.3, rim=0.05, amb=0.6)
    rock = 0.02 * math.sin(t * 1.6)
    cam2 = Cam(cv, cam.cx, cam.cy, cam.z, rock)
    sneaker(cv, cam2, 0, 160, 190, t)
    for j in range(3):
        q = (t * 0.45 + j / 3) % 1; zx, zy = cam.p(150 + 40 * q, -120 - 90 * q)
        ink = Ink(cv); ink.text(zx, zy, 'z', cam.s(28 + 16 * q), (0.8, 0.9, 1), 1 - q, 3); ink.over()
    bloom(cv, 0.9, 9, 0.3); fin(cv, c.rng)

def nail_grow_race_finish(c):
    cv = c.cv; t = c.t; u = c.u; H, W = cv.shape[:2]
    warm_bg(cv, t, '#2e1a2e', '#0e080e', '#ffc070', (0.5, 0.4))
    cam = cam_push(cv, u, 1.0, 1.06, cx=(0, 0), cy=(0, -10))
    g = ease(clamp(u * 1.2))
    fy = -200
    ink = Ink(cv)
    for k in range(18):
        x = -300 + k * 34
        for r_ in range(2):
            a_ = cam.p(x, fy - 14 + r_ * 14); b_ = cam.p(x + 34, fy + r_ * 14)
            ink.rrect(a_[0], a_[1], b_[0], b_[1], 0, (1, 1, 1) if (k + r_) % 2 == 0 else (0.1, 0.1, 0.1), 0.9)
    ink.over()
    finger_top(cv, cam, -120, -40, 160, 300, t, free=12 + 140 * g)
    finger_top(cv, cam, 130, 0, 200, 300, t, free=10 + 62 * g, toe=True, skin=C('#ffc4a4'))
    pop_tag(cv, '많이 쓰는', *cam.p(-120, 200), u, 0.2, 30, box=(0.85, 0.35, 0.15))
    pop_tag(cv, '덜 쓰는', *cam.p(130, 210), u, 0.3, 30, box=(0.2, 0.4, 0.7))
    if g > 0.85: sparkles(cv, *cam.p(-120, fy), t, 9, 130, 60, 16, 1.4)
    bloom(cv, 0.88, 9, 0.35); fin(cv, c.rng)

def end(c):
    cv = c.cv; t = c.T if c.end else c.t
    bgx(cv, '#8a4a63', '#2a1222', glow='#ffb59a', glow_xy=(0.5, 0.32), glow_r=0.6)
    bokeh(cv, 81, 14, t, ['#ffffff', '#ffe6a0', '#ffc0d8'], r=(8, 26), a=0.22, drift=(4, -10))
    ph = (t * 1.8) % 1; hop = abs(math.sin(math.pi * ph)); land = math.exp(-(min(ph, 1 - ph) / 0.07) ** 2)
    sq = 1 - 0.08 * land + 0.04 * hop
    x, y = 300, 300 - 30 * hop
    finger_char(cv, x, y, 250, t, 'happy', sq=sq)
    x2, y2 = 450, 300 - 18 * abs(math.sin(math.pi * ((t * 1.8 + 0.5) % 1)))
    finger_char(cv, x2, y2, 150, t, 'happy', toe=True, sq=1 + 0.04 * math.sin(t * 6))
    sparkles(cv, 370, 170, t, 8, 200, 110, 15)
    bloom(cv, 0.9, 10, 0.3); fin(cv, c.rng)

SHOTS = {'nail_regrow_timelapse': nail_regrow_timelapse, 'toenail_slow_clock': toenail_slow_clock, 'nail_mark_measure': nail_mark_measure,
         'ruler_fingernail': ruler_fingernail, 'ruler_toenail': ruler_toenail, 'race_finger_toe': race_finger_toe,
         'nail_matrix_cells': nail_matrix_cells, 'keratin_push': keratin_push, 'question_nail': question_nail,
         'research_page': research_page, 'tap_impact_nail': tap_impact_nail, 'typing_hands': typing_hands,
         'foot_rest_shoe': foot_rest_shoe, 'nail_grow_race_finish': nail_grow_race_finish, 'end': end}
