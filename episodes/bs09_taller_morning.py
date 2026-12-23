"""#9 아침에 키가 더 큰 진짜 이유 — 장면 모듈(작업자 B).
과학: 척추 사이 디스크(섬유륜 + 가운데 수핵, 수핵은 물 약 70%)는 척추 길이의 약 1/4. 서 있으면 몸무게 압력으로
디스크 물이 빠져 하루 약 1~2cm 줄고(절반 넘게는 일어나 첫 1시간), 누우면 압력이 빠져 물을 다시 빨아들임.
우주(무중력)에선 키가 약 3% 커짐. 뼈가 자라는 게 아님.
"""
import math, numpy as np
from bsx import *
from _kitB import *

BONE = C('#efe0c4'); BONE_D = C('#c9b08a'); ANN = C('#d6e8f4'); NUC = C('#3fa9ff'); NUC_HI = C('#9fe0ff')
CORD = C('#f3c96a'); BODYC = C('#7fc6ff'); WATER = C('#6fd0ff')


# ====================================================================== 허리뼈 가까이(옆모습)
def _trab(cam):
    smp = world_tex(cam, trab_tex(), 1.1)
    def f(xx, yy):
        k = smp(xx, yy)[..., None]
        return C('#b8925f') * (1 - k) + C('#f4e4c4') * k
    return f


def _annulus(cam, cx, cy, w, h, dry=0.0):
    col_a = mixc(ANN, C('#c9c3b4'), dry * 0.6)
    def f(xx, yy):
        wx = cam.cx + (xx - cam.W / 2) / cam.z - cx
        r = np.abs(wx) / (w / 2)
        s = 0.5 + 0.5 * np.sin(r * 26)
        k = (np.clip((r - 0.45) * 3, 0, 1) * s * 0.22)[..., None]
        return col_a * (1 - k) + C('#9fb9cc') * k
    return f


def vertebra(cv, cam, cx, cy, w=170, h=104, rot=0.0, t=0.0, glow=0.0, arch=True):
    """허리뼈 하나(옆모습): 몸통(겉 피질 + 속 해면뼈) + 뒤쪽 뼈고리·도끼 모양 가시돌기. 앞=왼쪽."""
    c_, s_ = math.cos(rot), math.sin(rot)
    def P(dx, dy): return cam.p(cx + dx * c_ - dy * s_, cy + dx * s_ + dy * c_)
    if arch:
        A = [(0.42, -0.34), (0.78, -0.36), (0.86, -0.6), (1.0, -0.6), (1.04, -0.30), (1.42, -0.06), (1.58, 0.26), (1.54, 0.46),
             (1.34, 0.40), (1.02, 0.30), (0.98, 0.64), (0.86, 0.66), (0.8, 0.12), (0.42, 0.06)]
        A = np.array(A); 
        for _ in range(2):
            q = np.vstack([A, A[:1]]); A = np.concatenate([np.stack([q[:-1] * 0.75 + q[1:] * 0.25, q[:-1] * 0.25 + q[1:] * 0.75], 1).reshape(-1, 2)])
        gshape(cv, [P(w * a, h * b) for a, b in A], BONE * 0.9, soft=cam.s(12), spec=0.45, rim=0.45, sss=0.25, rimcol=C('#fff1d8'))
    outer = [P(*p) for p in rr_pts(0, 0, w, h, h * 0.2, 0, 0.07)]
    gshape(cv, outer, BONE, soft=cam.s(12), spec=0.55, rim=0.5, sss=0.2, rimcol=C('#fff6e0'))
    inner = [P(*p) for p in rr_pts(0, 0, w - 22, h - 20, h * 0.15, 0, 0.07)]
    gshape(cv, inner, None, soft=cam.s(4), spec=0.2, rim=0.1, sss=0.2, colfn=_trab(cam), a=0.85)
    if glow: glow_dot(cv, *P(0, 0), cam.s(w * 0.45), C('#ffe9b0'), glow)


def disc(cv, cam, cx, cy, w=172, h=36, rot=0.0, t=0.0, glow=0.0, nuc=1.0, bulge=0.0, wob=0.0, dry=0.0):
    c_, s_ = math.cos(rot), math.sin(rot)
    def P(dx, dy): return cam.p(cx + dx * c_ - dy * s_, cy + dx * s_ + dy * c_)
    ww = w * (1 + bulge)
    pts = [P(*p) for p in rr_pts(0, 0, ww, h, h * 0.42, 0, -0.04 * (1 + bulge * 8))]
    gshape(cv, pts, None, soft=cam.s(h * 0.3), spec=0.75, rim=0.55, sss=0.45, colfn=_annulus(cam, cx, cy, ww, h, dry), rimcol=C('#e6f7ff'))
    # 수핵(젤리) — 가운데보다 살짝 뒤쪽
    nw = w * 0.42 * (0.85 + 0.15 * nuc); nh = h * 0.6 * (0.7 + 0.3 * nuc)
    jw = 1 + wob * 0.05 * math.sin(t * 9)
    npts = [P(*p) for p in ell_pts(w * 0.06, 0, nw / 2 * jw, nh / 2 / jw, 40)]
    ncol = mixc(C('#6b8fa8'), NUC, nuc)
    gshape(cv, npts, ncol, soft=cam.s(nh * 0.35), spec=0.9, rim=0.6, sss=0.5, a=0.92, emis=0.25 * nuc + glow * 0.4)
    x, y = P(w * 0.06, 0)
    glow_dot(cv, x - cam.s(nw * 0.18), y - cam.s(nh * 0.18), cam.s(nh * 0.12), C('#ffffff'), 0.6 * nuc)
    if glow: glow_dot(cv, x, y, cam.s(nw * 0.6), NUC_HI, glow * 0.6)


def lumbar(cv, cam, t, n=3, disc_h=36.0, glow_disc=None, nuc=1.0, bulge=0.0, cord=True, y0=None, gap_v=104, rot=0.0, wob=0.0, dry=0.0, cglow=0.0):
    """세로로 쌓인 허리뼈 n개 + 사이 디스크. 가운데 정렬. 반환: 디스크 중심 목록(월드)."""
    tot = n * gap_v + (n - 1) * disc_h; y = -tot / 2 if y0 is None else y0
    c_, s_ = math.cos(rot), math.sin(rot)
    def R(dx, dy): return (dx * c_ - dy * s_, dx * s_ + dy * c_)
    if cord:
        a_ = R(170 * 0.62, -tot / 2 - 140); b_ = R(170 * 0.62, tot / 2 + 140)
        tube(cv, [cam.p(*a_), cam.p(*b_)], cam.s(15), CORD, a=0.85, spec=0.6)
        if cglow: pulse_along(cv, np.array([cam.p(*a_), cam.p(*b_)]), (t * 0.8) % 1, C('#fff2b0'), r=cam.s(8), n=2, spacing=0.5)
    discs = []
    items = []
    for i in range(n):
        yc = y + gap_v / 2; items.append(('v', yc)); y += gap_v
        if i < n - 1:
            yc = y + disc_h / 2; items.append(('d', yc)); discs.append(yc); y += disc_h
    for kind, yc in items:
        if kind == 'v': vertebra(cv, cam, *R(0, yc), rot=rot, t=t)
    for j, (kind, yc) in enumerate([it for it in items if it[0] == 'd']):
        g = 0.0 if glow_disc is None else (glow_disc[j] if hasattr(glow_disc, '__len__') else glow_disc)
        disc(cv, cam, *R(0, yc), h=disc_h, rot=rot, t=t + j, glow=g, nuc=nuc, bulge=bulge, wob=wob, dry=dry)
    return [R(0, yc) for yc in discs]


# ====================================================================== 척추 전체(옆, S자)
_SEG = [('c', 0.55, 0.62, 0.30)] * 7 + [('t', 0.72 + 0.28 * k / 11, 0.74 + 0.3 * k / 11, 0.20) for k in range(12)] + [('l', 1.1 + 0.05 * k, 1.12 + 0.06 * k, 0.33) for k in range(5)]
_CURVE_Y = np.array([0.0, 0.12, 0.25, 0.5, 0.72, 0.86, 1.0]); _CURVE_X = np.array([4, -14, 0, 30, 2, -24, 6], float)


def spine_items(L, squeeze=0.0):
    """S자 척추 아이템: (종류, 중심 s, 길이 비율, 폭 비율). 위=0."""
    hs = []
    for kind, bh, bw, dr in _SEG:
        hs.append(('v', bh, bw)); hs.append(('d', bh * dr * 1.15 * (1 - squeeze), bw))
    hs = hs[:-1]
    tot = sum(h for _, h, _ in hs)
    return hs, tot


def full_spine(cv, cam, t, L=420, squeeze=0.0, glow_fn=None, top=(0, -210), disc_col=None, bone_a=1.0):
    """옆모습 S자 척추(경추 7·흉추 12·요추 5 + 엉치뼈). 앞=왼쪽, 뒤(가시돌기)=오른쪽."""
    hs, tot = spine_items(L, 0.0); k = L / tot
    hs2, tot2 = spine_items(L, squeeze)
    ybot = top[1] + L; s = ybot - tot2 * k; centers = []
    for kind, h, w in hs2:
        centers.append((kind, s + h * k / 2, h * k, w)); s += h * k
    sc = L / 420
    def X(y):
        f = (y - top[1]) / L; return top[0] + float(cr_interp(_CURVE_Y, _CURVE_X, f)) * sc
    def ang(y):
        e = 3.0; return math.atan2(X(y + e) - X(y - e), 2 * e)
    sx = X(ybot)
    sac = [cam.p(sx - 22 * sc, ybot - 2), cam.p(sx + 30 * sc, ybot - 6), cam.p(sx + 40 * sc, ybot + 34 * sc), cam.p(sx + 22 * sc, ybot + 74 * sc), cam.p(sx + 4 * sc, ybot + 52 * sc)]
    gshape(cv, sac, BONE * 0.95, soft=cam.s(7), spec=0.5, rim=0.4, a=bone_a)
    for kind, c, h, w in centers:
        if kind != 'v': continue
        x = X(c); r = ang(c); ww = 44 * w * sc
        ca, sa = math.cos(-r), math.sin(-r)
        px, py = x + ww * 0.45 * ca, c + ww * 0.45 * sa
        dx, dy = ww * 0.55, h * 0.75
        tube(cv, [cam.p(px, py), cam.p(px + dx * ca - dy * sa * 0.3, py + dy * 0.9)], cam.s(h * 0.26), BONE * 0.86, a=bone_a, spec=0.4, r1=cam.s(h * 0.14))
        gshape(cv, [cam.p(*p) for p in rr_pts(x, c, ww, h, h * 0.25, -r, 0.06)], BONE, soft=cam.s(min(6, h * 0.3)), spec=0.55, rim=0.45, sss=0.2, a=bone_a)
    idx_d = 0
    for kind, c, h, w in centers:
        if kind != 'd': continue
        x = X(c); r = ang(c); ww = 44 * w * sc * (1 + 0.15 * squeeze)
        g = glow_fn(idx_d) if glow_fn else 0.0
        col = mixc(C('#b9d9ee'), C('#58b8ff'), 0.5 + 0.5 * g) if disc_col is None else disc_col
        gshape(cv, [cam.p(*p) for p in rr_pts(x, c, ww, max(1.5, h), max(0.7, h * 0.45), -r, 0)], col, soft=cam.s(max(1.2, h * 0.35)), spec=0.85, rim=0.6, sss=0.4, emis=0.2 + 0.6 * g)
        if g > 0.05: glow_dot(cv, *cam.p(x, c), cam.s(ww * 0.45), C('#8fdcff'), 0.45 * g)
        idx_d += 1
    return centers, X


# ====================================================================== 앞모습 곧은 척추(피규어 속 엑스레이)
def straight_spine(cv, p_top, p_bot, k=1.0, squeeze=0.0, glow=0.0, w=None, t=0.0):
    (x0, y0), (x1, y1) = p_top, p_bot; L = math.hypot(x1 - x0, y1 - y0)
    if L < 4: return
    ux, uy = (x1 - x0) / L, (y1 - y0) / L; n = 17
    w = w or L * 0.11
    dh = 0.3 * (1 - squeeze); unit = L / (n + (n - 1) * dh); y = 0
    yy = 0.0
    for i in range(n):
        bh = unit; cxx, cyy = x0 + ux * (yy + bh / 2), y0 + uy * (yy + bh / 2); ww = w * (0.75 + 0.45 * i / n)
        gshape(cv, rr_pts(cxx, cyy, ww, bh * 0.98, bh * 0.3, math.atan2(uy, ux) - math.pi / 2), BONE, soft=max(1.5, bh * 0.25), spec=0.6, rim=0.5, a=k)
        yy += bh
        if i < n - 1:
            dh_ = unit * dh; cxx, cyy = x0 + ux * (yy + dh_ / 2), y0 + uy * (yy + dh_ / 2)
            gshape(cv, rr_pts(cxx, cyy, ww * (1.03 + 0.1 * squeeze), max(1.2, dh_), max(0.6, dh_ * 0.45), math.atan2(uy, ux) - math.pi / 2), mixc(C('#9fd4f2'), C('#4fb6ff'), 0.4 + 0.6 * glow), soft=max(1, dh_ * 0.4), spec=0.85, rim=0.5, a=k, emis=0.25 + 0.6 * glow)
            yy += dh_


def xray_person(cv, cam, x, y, hgt, t, squeeze=0.0, glow=0.0, mood='smile', tilt=0.0, arms_up=0.0, col=None, look=(0, 0), extra_len=0.0):
    """반투명 피규어 + 속 곧은 척추. squeeze에 따라 몸통이 짧아짐(과장)."""
    shrink = 1 - 0.16 * squeeze + extra_len
    def sp(cv_, top, bot, k):
        straight_spine(cv_, top, bot, k, squeeze, glow, t=t)
    return toy_person(cv, cam, x, y, hgt, t, col=col if col is not None else BODYC, shrink=shrink, mood=mood, tilt=tilt, arms_up=arms_up, xray=1.0, spine_fn=sp, look=look)


def ruler(cv, cam, x, ytop, ybot, unit, w=70, t=0.0):
    """세로 자(노란 반짝 플라스틱). unit=1cm 월드 길이, 눈금만(숫자 없음)."""
    pts = [cam.p(*p) for p in rr_pts(x, (ytop + ybot) / 2, w, ybot - ytop, 10)]
    gshape(cv, pts, C('#ffd25a'), soft=cam.s(8), spec=0.7, rim=0.45, sss=0.2)
    ink = Ink(cv); n = int((ybot - ytop) / (unit / 10))
    for i in range(n + 1):
        yy = ybot - i * unit / 10
        if yy < ytop + 4: break
        L = w * (0.55 if i % 10 == 0 else (0.35 if i % 5 == 0 else 0.2))
        ink.line([cam.p(x - w / 2 + 3, yy), cam.p(x - w / 2 + 3 + L, yy)], (0.35, 0.22, 0.05), cam.s(3.2 if i % 10 == 0 else 1.6))
    ink.over()


# ====================================================================== 장면
def height_ruler_drop(c):
    """훅: 자 옆 피규어 머리, 낮→저녁으로 바뀌며 머리 높이 표시선이 1cm 넘게 뚝 내려감(아래 2/3)."""
    cv = c.cv; u = c.u; t = c.t
    day = sstep(0.12, 0.7, u)
    bg_mix(cv, ('#ffd9a0', '#ff9a5a', '#fff1c0', (0.25, 0.55), 0.55), ('#2a1d5a', '#0a0a22', '#5a3a8a', (0.75, 0.5), 0.6), day)
    sx = lerp(80, 600, day); sy = 330 - 130 * math.sin(day * math.pi * 0.9)
    glow_dot(cv, sx, sy, 44, mixc(C('#fff3b0'), C('#e8eeff'), day), 0.9)
    sphere(cv, sx, sy, 28, mixc(C('#ffd34a'), C('#f2f4ff'), day), 1, 0.4, 0.3)
    if day > 0.5: stars(cv, 3, 26, t, (0, 0, 720, 420), k=(day - 0.5) * 2)
    sh = 1.5 * math.sin(t * 23)
    cam = cam_push(cv, u, 0.92, 1.0, cx=(20 + sh, 30), cy=(-140, -110))
    hook_punch(cam, t)
    unit = 52.0
    drop = unit * 1.25 * eout(sstep(0.22, 0.75, u))
    ruler(cv, cam, 120, -520, 500, unit, t=t)
    top_y = -130 + drop
    col = BODYC; hx, hr = -80, 74; hy = top_y + hr
    soft_blob(cv, [(*cam.p(hx + dx, top_y + 225 + dy), cam.s(r)) for dx, dy, r in ((-105, 40, 62), (105, 40, 62), (0, 30, 72), (0, 120, 100))], col * 0.9, spec=0.55, rim=0.45)
    tube(cv, [cam.p(hx, top_y + 190), cam.p(hx, top_y + 130)], cam.s(34), col * 0.88)
    sphere(cv, *cam.p(hx, hy), cam.s(hr), col * 1.05, 1, 0.65, 0.5, C('#ffffff'), 0.25)
    mood = 'smile' if u < 0.4 else 'o'
    face(cv, *cam.p(hx + 8, hy + 8), cam.s(21), t, mood, look=(1, -0.6), mouth_open=sstep(0.4, 0.7, u))
    ink = Ink(cv)
    yA = cam.p(0, -130)[1]; yN = cam.p(0, top_y)[1]
    x0_ = cam.p(hx - 30, 0)[0]; x1_ = cam.p(120 + 40, 0)[0]
    for xx in np.arange(x0_, x1_, 22): ink.line([(xx, yA), (xx + 12, yA)], (1, 0.92, 0.6), 3)
    ink.over()
    glow_line(cv, [(x0_, yN), (x1_, yN)], (1, 0.35, 0.3), w=4, glow=8)
    if drop > 6:
        ax = cam.p(196, 0)[0]
        arrow(cv, ax, yA + 2, ax, yN - 2, col=(1, 0.4, 0.35), w=7, a=min(1, drop / 30))
        tag(cv, '1cm+', ax + 64, (yA + yN) / 2, size=34, box=(0.92, 0.25, 0.25), pop=sstep(0.45, 0.65, u))
    bloom(cv, 0.78, 10, 0.5); fin(cv, c.rng, vig=0.3)


def spine_stretch_breathe(c):
    """키가 줄었다 늘었다: 반투명 피규어 속 척추 디스크가 눌렸다 펴지며 키 재는 선이 오르내림."""
    cv = c.cv; u = c.u; t = c.t
    bgx(cv, '#0f2236', '#050a12', glow='#1f5f8a', glow_xy=(0.5, 0.45), glow_r=0.7)
    bokeh(cv, 11, 10, t, ['#4fb6ff', '#9fe0ff'], r=(10, 30), a=0.12)
    cam = cam_push(cv, u, 0.98, 0.9, cx=(-30, -10), cy=(10, 0), rot=(0.03, -0.02))
    q = 0.5 + 0.5 * math.sin(t * 4.2 - 1.2)
    shadow(cv, *cam.p(0, 262), cam.s(80), cam.s(14))
    info = xray_person(cv, cam, 0, 262, 500, t, squeeze=q, glow=1 - q, mood='happy' if q < 0.5 else 'smile')
    hy = info['top'][1]; fy = cam.p(0, 262)[1]; x = cam.p(150, 0)[0]
    ink = Ink(cv)
    for yy in (hy, fy): ink.line([(x - 22, yy), (x + 22, yy)], (0.6, 0.92, 1), 4)
    ink.line([(cam.p(40, 0)[0], hy), (x - 22, hy)], (0.6, 0.92, 1), 2, 0.5)
    ink.over()
    arrow(cv, x, (hy + fy) / 2, x, hy + 6, col=(0.6, 0.92, 1), w=5); arrow(cv, x, (hy + fy) / 2, x, fy - 6, col=(0.6, 0.92, 1), w=5)
    glow_dot(cv, x, hy, 10, C('#9fe8ff'), 0.8)
    bloom(cv, 0.78, 10, 0.5); fin(cv, c.rng)


def disc_between_vertebrae(c):
    """등뼈 사이 디스크: 허리뼈 세 개 옆모습, 가운데 디스크가 빛나며 말랑하게 숨 쉼(밀며 들어감)."""
    cv = c.cv; u = c.u; t = c.t
    bgx(cv, '#1a1a2e', '#07070f', glow='#3a4a7a', glow_xy=(0.45, 0.5), glow_r=0.7)
    bokeh(cv, 21, 8, t, ['#ffd9a0', '#9fd8ff'], r=(14, 34), a=0.1)
    cam = cam_push(cv, back_out(u * 1.1, 1.2), 0.95, 1.32, cx=(60, 20), cy=(0, 0), rot=(-0.08, 0.04))
    dh = 38 + 3 * math.sin(t * 5)
    g = 0.5 + 0.5 * math.sin(t * 6)
    ds = lumbar(cv, cam, t, n=3, disc_h=dh, glow_disc=[0.15, 0.6 + 0.4 * g], wob=1.0)
    x, y = cam.p(*ds[1]); rings(cv, x, y, t, C('#8fdcff'), n=3, rate=0.9, r0=cam.s(50), maxr=cam.s(150), w=3, k=0.45, sq=0.4)
    tag(cv, '디스크', cam.p(-120, 0)[0], y + cam.s(60), size=32, box=(0.15, 0.5, 0.85), pop=sstep(0.15, 0.4, u))
    bloom(cv, 0.8, 10, 0.5); fin(cv, c.rng)


def spine_disc_stack(c):
    """척추 길이의 약 1/4: S자 척추 전체, 디스크가 위에서 아래로 차례로 빛나고, 옆 막대 4칸 중 1칸이 파랗게 참."""
    cv = c.cv; u = c.u; t = c.t
    bgx(cv, '#0c1a2a', '#04080e', glow='#1d4a6e', glow_xy=(0.4, 0.5), glow_r=0.75)
    cam = cam_push(cv, u, 1.04, 0.96, cx=(30, 40), cy=(0, 10))
    wave = u * 1.4 * 23
    # 몸 윤곽(흐린 옆모습 띠)
    full_spine(cv, cam, t, L=430, glow_fn=lambda i: clamp(1 - abs(i - wave) / 3) * 0.9 + 0.25 * sstep(0.6, 1, u), top=(-40, -235))
    x0, y0 = cam.p(170, -200); x1, y1 = cam.p(235, 215)
    panel(cv, x0, y0, x1, y1, rad=16, ctop='#22364a', cbot='#121c28')
    hq = (y1 - y0 - 16) / 4
    for i in range(4):
        yy0 = y0 + 8 + i * hq; yy1 = yy0 + hq - 6
        fill = sstep(0.25, 0.55, u) if i == 3 else 0
        gshape(cv, rr_pts((x0 + x1) / 2, (yy0 + yy1) / 2, x1 - x0 - 16, yy1 - yy0, 8), mixc(C('#d8c8a8'), C('#4fb6ff'), fill), soft=5, spec=0.6, rim=0.4, emis=0.3 * fill)
    text(cv, '뼈', (x0 + x1) / 2, y0 + 8 + hq * 1.5, 28, (0.35, 0.28, 0.18), stroke=0)
    tag(cv, '1/4', (x0 + x1) / 2, y1 - hq / 2 - 4, size=32, box=(0.15, 0.5, 0.85), pop=sstep(0.45, 0.65, u))
    bloom(cv, 0.8, 10, 0.5); fin(cv, c.rng)


def nucleus_jelly_core(c):
    """가운데는 물 70% 젤리: 디스크를 위에서 본 모습(섬유륜 겹겹 + 출렁이는 수핵) + 70% 고리."""
    cv = c.cv; u = c.u; t = c.t
    bgx(cv, '#0a1e30', '#03070d', glow='#1a5a88', glow_xy=(0.42, 0.5), glow_r=0.7)
    cam = cam_push(cv, u, 1.25, 1.42, cx=(40, 20), cy=(0, 0), rot=(0.12, -0.05))
    # 콩팥 모양 디스크 외곽(뒤쪽 = 아래가 오목)
    def kid(a, s=1.0):
        return 1.0 - 0.18 * np.exp(-((a - np.pi / 2) / 0.45) ** 2)
    for i in range(7, 0, -1):
        f = i / 7; rx, ry = 210 * (0.45 + 0.55 * f), 150 * (0.45 + 0.55 * f)
        col = mixc(C('#6f93ad'), C('#b9d2e2'), (i % 2) * 0.6 + 0.2 * f)
        gshape(cv, [cam.p(*p) for p in ell_pts(0, 8, rx, ry, 64, 0, kid)], col, soft=cam.s(7), spec=0.4, rim=0.25, sss=0.2)
    # 수핵 젤리(출렁)
    wob = lambda a: 1 + 0.06 * np.sin(a * 3 + t * 6) + 0.04 * np.sin(a * 5 - t * 4)
    gshape(cv, [cam.p(*p) for p in ell_pts(0, 14, 92, 66, 64, 0, wob)], NUC, soft=cam.s(22), spec=0.95, rim=0.7, sss=0.6, a=0.95, emis=0.35, rimcol=NUC_HI)
    R = np.random.default_rng(4)
    for i in range(14):
        a = R.uniform(0, 6.28) + t * R.uniform(0.6, 1.2); r = R.uniform(10, 55)
        droplet(cv, *cam.p(r * math.cos(a), 14 + r * 0.7 * math.sin(a)), cam.s(R.uniform(4, 8)), a=0.8)
    x, y = cam.p(-30, -10); glow_dot(cv, x, y, cam.s(16), C('#ffffff'), 0.5)
    # 70% 고리
    gx, gy, gr = 590, 150, 70
    ink = Ink(cv); ink.ring(gx, gy, gr, (0.15, 0.25, 0.35), 16); ink.over()
    fr = 0.7 * eout(sstep(0.1, 0.7, u))
    glow_line(cv, [(gx + gr * math.sin(a), gy - gr * math.cos(a)) for a in np.linspace(0, fr * 2 * math.pi, 50)], (0.35, 0.8, 1), w=14, glow=8, core_k=0.3)
    droplet(cv, gx, gy - 4, 26)
    tag(cv, '물 70%', gx, gy + gr + 38, size=30, box=(0.15, 0.5, 0.85), pop=sstep(0.45, 0.7, u))
    tag(cv, '수핵', cam.p(0, 14)[0], cam.p(0, 14)[1] + cam.s(100), size=28, box=(0.1, 0.35, 0.65), pop=sstep(0.2, 0.4, u))
    bloom(cv, 0.86, 10, 0.4); fin(cv, c.rng)


def weight_press_down(c):
    """낮에 몸무게가 누름: 해 아래 피규어, 머리 위로 노란 화살표가 꾹꾹, 척추 디스크가 점점 납작."""
    cv = c.cv; u = c.u; t = c.t
    bgx(cv, '#ffcf7a', '#c86a3a', glow='#fff2c0', glow_xy=(0.5, 0.0), glow_r=0.6)
    for i in range(7):
        a = math.pi / 2 + (i - 3) * 0.28 + 0.03 * math.sin(t * 2 + i)
        poly(cv, [(360, -40), (360 + 900 * math.cos(a - 0.05), -40 + 900 * math.sin(a - 0.05)), (360 + 900 * math.cos(a + 0.05), -40 + 900 * math.sin(a + 0.05))], C('#fff6d8'), a=0.08)
    cam = cam_push(cv, u, 1.08, 1.22, cx=(0, 0), cy=(-120, -80))
    sq = 0.15 + 0.85 * sstep(0.0, 0.9, u)
    shadow(cv, *cam.p(0, 250), cam.s(90), cam.s(14))
    info = xray_person(cv, cam, 0, 250, 470, t, squeeze=sq, mood='worry', col=C('#8fcaff'))
    hx, hy = info['top']
    for k, dx in enumerate((-80, 0, 80)):
        ph = (t * 2.2 + k * 0.33) % 1
        yy = hy - cam.s(120) + cam.s(60) * ph
        x = cam.p(dx, 0)[0]
        arrow(cv, x, yy, x, yy + cam.s(55), col=(1, 0.8, 0.1), w=10, a=math.sin(ph * math.pi))
    tag(cv, '몸무게', cam.p(165, 0)[0], cam.p(0, -60)[1], size=32, box=(0.85, 0.45, 0.1), pop=sstep(0.2, 0.45, u))
    bloom(cv, 0.85, 10, 0.4); fin(cv, c.rng, vig=0.35)


def water_squeeze_out(c):
    """디스크 속 물이 빠져나감: 비스듬한 가까이, 위 뼈가 내려오고 디스크가 얇아지며 물방울이 옆으로 새어 나감."""
    cv = c.cv; u = c.u; t = c.t
    bgx(cv, '#1e1626', '#08060c', glow='#5a3a3a', glow_xy=(0.5, 0.5), glow_r=0.75)
    cam = cam_push(cv, u, 1.55, 1.75, cx=(30, 40), cy=(0, 0), rot=(0.22, 0.17))
    sq = sstep(0.0, 0.9, u)
    dh = 44 - 16 * sq
    ds = lumbar(cv, cam, t, n=2, disc_h=dh, nuc=1 - 0.45 * sq, bulge=0.05 * sq, glow_disc=0.1, gap_v=104, rot=0.0, dry=sq)
    dx, dy = ds[0]
    R = np.random.default_rng(12)
    for i in range(26):
        ph = (R.uniform() + t * R.uniform(0.5, 0.9)) % 1
        if ph > 0.2 + 0.8 * sstep(0, 0.4, u): continue
        side = -1 if i % 2 else 1
        x = dx + side * (70 + 160 * ph + R.uniform(-10, 10)); y = dy + R.uniform(-dh * 0.3, dh * 0.3) + 40 * ph * R.uniform(-1, 1)
        droplet(cv, *cam.p(x, y), cam.s(R.uniform(5, 9) * (1 - 0.3 * ph)), a=min(1, (1 - ph) * 2))
    yt = cam.p(0, -200)[1]
    for dx_ in (-60, 40):
        arrow(cv, cam.p(dx_, -230)[0], yt - 50 + 10 * math.sin(t * 8), cam.p(dx_, -150)[0], yt + 20 + 10 * math.sin(t * 8), col=(1, 0.85, 0.2), w=8, a=0.85)
    tag(cv, '물', cam.p(-220, 0)[0], cam.p(0, dy)[1] - cam.s(60), size=32, box=(0.15, 0.5, 0.85), pop=sstep(0.2, 0.4, u))
    bloom(cv, 0.8, 10, 0.5); fin(cv, c.rng)


def _height_curve(f):
    """아침(0)~밤(1) 키 줄어든 비율 0..1: 첫 1시간(16시간 중) 54%, 나머지는 천천히."""
    h1 = 1 / 16
    return np.where(f < h1, 0.54 * (1 - (1 - f / h1) ** 2), 0.54 + 0.46 * (1 - np.exp(-(f - h1) * 3.2)) / (1 - math.exp(-(1 - h1) * 3.2)))


def day_height_graph(c):
    """하루에 약 1~2cm: 아침→밤 키 그래프가 그려짐(처음 빠르게 뚝, 뒤엔 천천히) + 1~2cm 괄호."""
    cv = c.cv; u = c.u; t = c.t
    bgx(cv, '#13202e', '#060a10', glow='#2a4a6a', glow_xy=(0.5, 0.4), glow_r=0.8)
    cam = cam_push(cv, u, 1.0, 1.07, cx=(0, 12), cy=(0, 6))
    ox, oy = cam.p(0, 0)
    x0, y0, x1, y1 = ox - 300, oy - 210, ox + 300, oy + 230
    panel(cv, x0, y0, x1, y1, rad=24)
    gx0, gx1, gy0, gy1 = x0 + 60, x1 - 120, y0 + 90, y1 - 70
    ink = Ink(cv)
    for k in range(5): ink.line([(gx0, gy0 + (gy1 - gy0) * k / 4), (gx1, gy0 + (gy1 - gy0) * k / 4)], (0.3, 0.45, 0.6), 1.2, 0.5)
    ink.line([(gx0, gy1), (gx1, gy1)], (0.6, 0.75, 0.9), 2.5); ink.over()
    pen = eout(sstep(0.02, 0.85, u))
    fs = np.linspace(0, pen, 90); hs = _height_curve(fs)
    pts = [(gx0 + (gx1 - gx0) * f, gy0 + 10 + (gy1 - gy0 - 30) * 0.8 * h) for f, h in zip(fs, hs)]
    glow_line(cv, pts, (0.35, 0.85, 1), w=6, glow=10)
    glow_dot(cv, *pts[-1], 9, C('#c8f4ff'), 1.3)
    # 해 → 달 아이콘
    sphere(cv, gx0 + 6, gy0 - 40, 18, C('#ffd34a'), 1, 0.5, 0.3); glow_dot(cv, gx0 + 6, gy0 - 40, 22, C('#ffcf5a'), 0.4)
    mk = sstep(0.75, 0.95, u)
    sphere(cv, gx1 - 6, gy0 - 40, 16, C('#eef2ff'), mk, 0.5, 0.3)
    text(cv, '아침', gx0 + 46, gy0 - 40, 28, (1, 0.9, 0.6), stroke=3)
    text(cv, '밤', gx1 - 40, gy0 - 40, 28, (0.85, 0.9, 1), stroke=3, a=max(0.3, mk))
    # 괄호
    if u > 0.55:
        bx = gx1 + 30; ya = gy0 + 10; yb = gy0 + 10 + (gy1 - gy0 - 30) * 0.8
        k = sstep(0.55, 0.75, u)
        glow_line(cv, [(bx - 10, ya), (bx, ya), (bx, ya + (yb - ya) * k), (bx - 10, ya + (yb - ya) * k)], (1, 0.5, 0.35), w=4, glow=6, core_k=0.2)
        tag(cv, '1~2cm', bx + 0, (ya + yb) / 2 + 60, size=30, box=(0.9, 0.3, 0.25), pop=sstep(0.65, 0.85, u))
    bloom(cv, 0.85, 10, 0.4); fin(cv, c.rng)


def half_pie_fill(c):
    """한 연구에선 절반 넘게: 3D 원판 그래프가 돌며 절반 넘게(54%) 주황으로 차오름."""
    cv = c.cv; u = c.u; t = c.t
    bgx(cv, '#241a2e', '#0a070f', glow='#6a3a5a', glow_xy=(0.5, 0.45), glow_r=0.75)
    bokeh(cv, 31, 10, t, ['#ffb070', '#ff7aa0'], r=(10, 28), a=0.12)
    cam = cam_push(cv, u, 0.98, 1.12, cx=(0, 0), cy=(10, 0))
    cx, cy = cam.p(0, 0); R = cam.s(190); sq = 0.55 + 0.05 * math.sin(t * 1.5); th = cam.s(34)
    frac = 0.54 * eout(sstep(0.05, 0.7, u)); rot0 = -90 + 25 * math.sin(t * 0.8)
    # 옆면(두께)
    for k in range(int(th), 0, -2):
        ink = Ink(cv); y = cy + k
        ink.ellipse(cx, y, R, R * sq, (0.32, 0.3, 0.42)); ink.over()
    side = Ink(cv)
    side.pie(cx, cy + th * 0.5, R, rot0, rot0 + 360 * frac, (0.75, 0.32, 0.08)) if frac > 0.002 else None
    top = np.zeros_like(cv); top[:] = cv
    ink = Ink(cv); ink.ellipse(cx, cy, R, R * sq, (0.82, 0.84, 0.92)); ink.over()
    # 부채꼴(타원 투영): 원으로 그리고 세로로 납작하게
    pts = [(cx, cy)] + [(cx + R * math.cos(math.radians(a)), cy + R * sq * math.sin(math.radians(a))) for a in np.linspace(rot0, rot0 + 360 * frac, 80)]
    if frac > 0.002: gshape(cv, pts, C('#ff8a2a'), soft=10, spec=0.8, rim=0.5, emis=0.2)
    hl = Ink(cv); hl.ellipse(cx - R * 0.25, cy - R * sq * 0.45, R * 0.55, R * sq * 0.18, (1, 1, 1), 0.12); hl.over(8)
    if frac > 0.45:
        a = math.radians(rot0 + 360 * frac)
        glow_dot(cv, cx + R * math.cos(a), cy + R * sq * math.sin(a), 14, C('#ffd08a'), 0.9)
    tag(cv, '절반 넘게', cx, cy + R * sq + th + 46, size=32, box=(0.9, 0.45, 0.1), pop=sstep(0.5, 0.75, u))
    bloom(cv, 0.82, 10, 0.5); fin(cv, c.rng)


def morning_clock_spin(c):
    """일어나고 1시간 안에: 해 뜨는 하늘 앞 시계, 분침이 한 바퀴(60분) 휙 돌며 부채꼴이 차고 옆 디스크가 눌림."""
    cv = c.cv; u = c.u; t = c.t
    bgx(cv, '#ffb98a', '#5a3a6a', glow='#fff0c0', glow_xy=(0.3, 0.75), glow_r=0.6)
    sp = 0.15 + 0.6 * eout(u)
    glow_dot(cv, 130, 520 - 160 * sp, 60, C('#fff0b0'), 0.8); sphere(cv, 130, 520 - 160 * sp, 40, C('#ffd34a'), 1, 0.4, 0.2)
    cam = cam_push(cv, u, 1.08, 0.98, cx=(60, 40), cy=(10, 0), rot=(-0.05, 0.02))
    x, y = cam.p(-40, 0); r = cam.s(180)
    m = eout(sstep(0.05, 0.85, u))
    shadow(cv, x + 10, y + r + 30, r * 0.8, r * 0.08, 0.35)
    clockface(cv, x, y, r, (7 + m) / 12, t, minute_frac=m, sector=(0.0, max(0.001, m)), sector_col=(1.0, 0.6, 0.25))
    cam2 = Cam(cv, -300, 30, 0.6)
    lumbar(cv, cam2, t, n=2, disc_h=42 - 16 * m, nuc=1 - 0.4 * m, cord=False, dry=m, glow_disc=0.15)
    tag(cv, '1시간', x, y + r + 44, size=32, box=(0.9, 0.45, 0.1), pop=sstep(0.55, 0.8, u))
    bloom(cv, 0.85, 10, 0.4); fin(cv, c.rng, vig=0.35)


def lying_spine_relax(c):
    """밤에 누우면: 달빛 아래 침대에 누운 피규어, 몸무게 화살표가 사라지고 척추 디스크가 다시 부풀며 Z가 떠오름."""
    cv = c.cv; u = c.u; t = c.t
    bgx(cv, '#1c2050', '#070818', glow='#3a4a9a', glow_xy=(0.78, 0.2), glow_r=0.55)
    stars(cv, 9, 40, t, (0, 0, 720, 330))
    glow_dot(cv, 590, 95, 50, C('#dfe6ff'), 0.45); sphere(cv, 590, 95, 34, C('#f0f3ff'), 1, 0.4, 0.3)
    cam = cam_push(cv, u, 1.12, 1.25, cx=(-40, 20), cy=(40, 40))
    # 침대
    gshape(cv, [cam.p(*p) for p in rr_pts(0, 150, 560, 60, 24)], C('#6a78c8'), soft=cam.s(14), spec=0.5, rim=0.4)
    gshape(cv, [cam.p(*p) for p in rr_pts(0, 112, 540, 30, 14)], C('#e8ecff'), soft=cam.s(8), spec=0.4, rim=0.3)
    gshape(cv, [cam.p(*p) for p in rr_pts(-225, 82, 110, 44, 20)], C('#ffffff'), soft=cam.s(12), spec=0.4, rim=0.3)
    sq = 1 - sstep(0.0, 0.85, u)
    xray_person(cv, cam, 250, 70, 470, t, squeeze=sq * 0.9, glow=1 - sq, mood='happy', tilt=-math.pi / 2 + 0.0, col=C('#8fb8ff'))
    # 사라지는 화살표
    if u < 0.5:
        for k, dx in enumerate((-120, 0, 120)):
            arrow(cv, *cam.p(dx, -150), *cam.p(dx, -90), col=(1, 0.85, 0.2), w=8, a=(1 - u / 0.5) * 0.85)
    for i in range(3):
        ph = (t * 0.7 + i / 3) % 1
        text(cv, 'Z', *cam.p(-260 + 50 * ph + 12 * i, 20 - 160 * ph), size=26 + 12 * ph, col=(0.85, 0.9, 1), stroke=3, a=math.sin(ph * math.pi))
    tag(cv, '누우면', cam.p(160, 0)[0], cam.p(0, -60)[1], size=30, box=(0.3, 0.35, 0.8), pop=sstep(0.2, 0.45, u))
    bloom(cv, 0.8, 10, 0.5); fin(cv, c.rng)


def disc_refill_swell(c):
    """디스크가 물을 다시 빨아들임: 밤빛 가까이, 주변 물방울이 디스크로 빨려 들어가고 디스크가 통통 부풀며 빛남."""
    cv = c.cv; u = c.u; t = c.t
    bgx(cv, '#0f1a3a', '#040714', glow='#2a4aa0', glow_xy=(0.5, 0.5), glow_r=0.7)
    cam = cam_push(cv, u, 1.7, 1.5, cx=(-10, 20), cy=(0, 0), rot=(-0.12, -0.2))
    k = eout(sstep(0.05, 0.9, u))
    dh = 28 + 18 * k
    ds = lumbar(cv, cam, t, n=2, disc_h=dh, nuc=0.55 + 0.45 * k, glow_disc=0.2 + 0.6 * k, wob=1.0, dry=1 - k)
    dx, dy = ds[0]
    R = np.random.default_rng(14)
    for i in range(28):
        ph = (R.uniform() + t * R.uniform(0.5, 0.9)) % 1
        side = -1 if i % 2 else 1; ang = R.uniform(-0.8, 0.8)
        dist = 260 * (1 - ph) + 60
        x = dx + side * dist * math.cos(ang); y = dy + dist * math.sin(ang) * 0.8
        droplet(cv, *cam.p(x, y), cam.s(R.uniform(5, 9)), a=min(1, ph * 3) * min(1, (1 - ph) * 5))
    x, y = cam.p(dx, dy); rings(cv, x, y, t, C('#8fdcff'), n=3, rate=1.0, r0=cam.s(90), maxr=cam.s(40), w=3, k=0.35, sq=0.5)
    bloom(cv, 0.78, 10, 0.55); fin(cv, c.rng)


def astronaut_spine_float(c):
    """우주에선 약 3%: 지구 위 무중력에 둥둥 뜬 귀여운 우주인, 속 척추 디스크가 늘어나며 키가 쭉."""
    cv = c.cv; u = c.u; t = c.t
    bgx(cv, '#0a0f24', '#02030a', glow='#2a2a6a', glow_xy=(0.3, 0.3), glow_r=0.6)
    stars(cv, 17, 60, t)
    cam = cam_push(cv, u, 1.0, 1.12, cx=(0, 0), cy=(0, -10), rot=(0.0, 0.05))
    # 지구 가장자리
    ex, ey = cam.p(-120, 760); er = cam.s(560)
    glow_dot(cv, ex, ey, er * 0.62, C('#3a8aff'), 0.5)
    sphere(cv, ex, ey, er, C('#2f6fd0'), 1, 0.3, 0.9, C('#9fd8ff'), 0.2)
    R = np.random.default_rng(3)
    for i in range(7):
        a = -math.pi / 2 + R.uniform(-0.9, 0.9) + t * 0.02
        soft_blob(cv, [(ex + er * 0.92 * math.cos(a) + j * 14, ey + er * 0.92 * math.sin(a) + 3 * j, cam.s(R.uniform(14, 26))) for j in range(3)], C('#4caf6a'), spec=0.2, rim=0.1, a=0.8)
    el = 0.03 * eout(sstep(0.1, 0.8, u))
    bob = 10 * math.sin(t * 1.8)
    info = xray_person(cv, cam, 30, 200 + bob, 400, t, squeeze=0.0, glow=1.0, mood='happy', tilt=0.25 + 0.05 * math.sin(t * 1.2), arms_up=0.6 + 0.2 * math.sin(t * 2), col=C('#f2f4fa'), extra_len=el * 3.2)
    hx, hy = info['head']; hr = info['headr']
    sphere(cv, hx, hy, hr * 1.28, C('#9fd8ff'), 0.22, 1.0, 0.9, C('#ffffff'), 0.0)
    glow_dot(cv, hx - hr * 0.5, hy - hr * 0.55, hr * 0.18, C('#ffffff'), 0.9)
    tag(cv, '약 3%', cam.p(230, 0)[0], cam.p(0, -60)[1], size=32, box=(0.4, 0.3, 0.85), pop=sstep(0.35, 0.6, u))
    bloom(cv, 0.8, 10, 0.5); fin(cv, c.rng)


def bone_vs_disc_compare(c):
    """뼈가 자라서가 아니라: 왼쪽 뼈(척추 몸통)는 그대로 — 높이 괄호 고정, 오른쪽 디스크만 부풀었다 줄었다."""
    cv = c.cv; u = c.u; t = c.t
    bgx(cv, '#1a1a26', '#07070c', glow='#3a3a5a', glow_xy=(0.5, 0.45), glow_r=0.75)
    cam = cam_push(cv, u, 1.0, 1.08, cx=(-10, 10), cy=(0, 0))
    z_ = cam.z * 1.45; lc = Cam(cv, cam.cx + 175 / z_ * 1.0 + 0 * z_, cam.cy + 10, z_)
    vertebra(cv, lc, 0, 0, t=t, arch=False)
    x0, y0 = lc.p(-100, -52); x1, y1 = lc.p(-100, 52)
    ink = Ink(cv)
    for yy in (y0, y1): ink.line([(x0 - 24, yy), (x0 + 4, yy)], (1, 1, 1), 3)
    ink.line([(x0 - 10, y0), (x0 - 10, y1)], (1, 1, 1), 2, 0.7); ink.over()
    cx_, cy_ = lc.p(0, -100); k = sstep(0.25, 0.45, u)
    if k > 0:
        for s_ in (-1, 1): glow_line(cv, [(cx_ - 20 * k, cy_ - 20 * k * s_), (cx_ + 20 * k, cy_ + 20 * k * s_)], (0.85, 0.85, 0.9), w=7, glow=4, core_k=0)
    tag(cv, '뼈', lc.p(0, 0)[0], lc.p(0, 0)[1] + lc.s(95), size=32, box=(0.55, 0.5, 0.45), pop=sstep(0.1, 0.3, u))
    rc = Cam(cv, cam.cx - 170 / z_, cam.cy + 10, z_)
    pump = 0.5 + 0.5 * math.sin(t * 4.5)
    dh = 34 + 30 * pump
    disc(cv, rc, 0, 0, h=dh, t=t, glow=0.3 + 0.5 * pump, wob=1.0)
    xx, yy = rc.p(0, 0)
    for sg in (-1, 1):
        arrow(cv, xx, yy + sg * rc.s(dh / 2 + 10), xx, yy + sg * rc.s(dh / 2 + 40), col=(0.45, 0.85, 1), w=6, a=0.9)
    sparkles(cv, 41, 6, t, (xx - 120, yy - 80, xx + 120, yy + 80), col=(0.8, 0.95, 1), size=(8, 16))
    tag(cv, '디스크', xx, lc.p(0, 0)[1] + lc.s(95), size=32, box=(0.15, 0.5, 0.85), pop=sstep(0.35, 0.55, u))
    bloom(cv, 0.8, 10, 0.5); fin(cv, c.rng)


def disc_full_glow(c):
    """밤새 디스크가 물을 채움: 아침 햇살 속 허리뼈 네 개, 디스크마다 파랗게 꽉 차 빛나고 반짝(뒤로 빠지며)."""
    cv = c.cv; u = c.u; t = c.t
    bgx(cv, '#2a3a6a', '#0a1020', glow='#ffd9a0', glow_xy=(0.5, 0.05), glow_r=0.7)
    for i in range(6):
        a = math.pi / 2 + (i - 2.5) * 0.18 + 0.02 * math.sin(t + i)
        poly(cv, [(360, -60), (360 + 900 * math.cos(a - 0.04), -60 + 900 * math.sin(a - 0.04)), (360 + 900 * math.cos(a + 0.04), -60 + 900 * math.sin(a + 0.04))], C('#fff2d0'), a=0.06)
    cam = cam_push(cv, u, 1.05, 0.82, cx=(80, 70), cy=(0, 0), rot=(0.1, -0.06))
    g = 0.65 + 0.35 * math.sin(t * 5)
    ds = lumbar(cv, cam, t, n=4, disc_h=44, glow_disc=[g, 0.65 + 0.35 * math.sin(t * 5 + 1), 0.65 + 0.35 * math.sin(t * 5 + 2)], wob=1.0)
    for (dx, dy) in ds:
        x, y = cam.p(dx, dy); sparkle(cv, x - cam.s(60), y - cam.s(10), 16 + 6 * math.sin(t * 7 + dy), C('#e8fbff'), 0.9)
    sparkles(cv, 51, 12, t, (60, 30, 660, 520), col=(0.8, 0.95, 1), size=(10, 20), rate=1.3)
    particles(cv, 52, 12, t, WATER, area=(60, 0, 660, 550), r=(2, 4), speed=(-20, -40), a=0.5)
    bloom(cv, 0.75, 12, 0.6); fin(cv, c.rng)


def end(c):
    """끝: 통통한 파란 젤리 디스크 캐릭터가 위아래로 쭉 늘었다 통 튀며 웃음(위 2/3), 반짝이."""
    cv = c.cv; t = c.T if c.end else c.t
    bgx(cv, '#2a5a9a', '#0c1a38', glow='#9fe0ff', glow_xy=(0.5, 0.32), glow_r=0.6)
    bokeh(cv, 61, 14, t, ['#ffffff', '#bff0ff', '#ffe6a0'], r=(8, 26), a=0.22, drift=(4, -10))
    ph = (t * 1.6) % 1; hop = abs(math.sin(math.pi * ph)); land = math.exp(-(min(ph, 1 - ph) / 0.08) ** 2)
    stretch = 1 + 0.22 * hop - 0.2 * land
    cx, cy = 360, 215 - 40 * hop
    shadow(cv, cx, 340, 120 * (1 - 0.3 * hop), 14, 0.35 * (1 - 0.4 * hop))
    # 위·아래 뼈 모자(귀엽게)
    w = 230 / stretch ** 0.5; h = 96 * stretch
    gshape(cv, rr_pts(cx, cy - h / 2 - 16, w * 0.92, 34, 16), BONE, soft=10, spec=0.6, rim=0.5)
    gshape(cv, rr_pts(cx, cy + h / 2 + 16, w * 0.92, 34, 16), BONE, soft=10, spec=0.6, rim=0.5)
    gshape(cv, rr_pts(cx, cy, w, h, min(h, w) * 0.45), C('#5fbfff'), soft=26, spec=0.95, rim=0.7, sss=0.6, emis=0.2, rimcol=C('#d8f6ff'))
    glow_dot(cv, cx - w * 0.28, cy - h * 0.25, 10, C('#ffffff'), 0.8)
    for sg in (-1, 1):
        sphere(cv, cx + sg * (w / 2 + 14), cy + 10 - 16 * math.sin(t * 8 + sg), 16, C('#5fbfff'), 1, 0.7, 0.5)
    face(cv, cx, cy - 6, 22, t, 'happy' if hop > 0.5 else 'smile', mouth_open=hop)
    for j in range(7):
        q = (t * 0.8 + j / 7) % 1; an = j * 0.9 + 0.3
        sparkle(cv, cx + (170 + 40 * q) * math.cos(an), cy + (110 + 30 * q) * math.sin(an) * 0.8, 18 * math.sin(q * math.pi) + 2, C('#fff3b0'), 1.0)
    particles(cv, 62, 10, t, WATER, area=(60, 20, 660, 360), r=(2, 4.5), speed=(-15, -35), a=0.55)
    bloom(cv, 0.85, 10, 0.45); fin(cv, c.rng, vig=0.3, grain=0.01)


SHOTS = {'height_ruler_drop': height_ruler_drop, 'spine_stretch_breathe': spine_stretch_breathe, 'disc_between_vertebrae': disc_between_vertebrae,
         'spine_disc_stack': spine_disc_stack, 'nucleus_jelly_core': nucleus_jelly_core, 'weight_press_down': weight_press_down,
         'water_squeeze_out': water_squeeze_out, 'day_height_graph': day_height_graph, 'half_pie_fill': half_pie_fill,
         'morning_clock_spin': morning_clock_spin, 'lying_spine_relax': lying_spine_relax, 'disc_refill_swell': disc_refill_swell,
         'astronaut_spine_float': astronaut_spine_float, 'bone_vs_disc_compare': bone_vs_disc_compare, 'disc_full_glow': disc_full_glow, 'end': end}
