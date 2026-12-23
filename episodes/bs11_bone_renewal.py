"""#11 뼈가 몰래 새것으로 바뀐다 — 장면 모듈(작업자 B).
과학: 뼈는 살아 있는 조직. 파골세포(여러 핵, 주름 가장자리)가 낡은 뼈를 녹여 없애고(몇 주), 조골세포가 그 자리를 새 뼈 층으로 채움(몇 달).
1년에 리모델링 300만 곳 넘게 시작, 어느 순간이든 약 100만 곳 진행. 미세 손상 수리 + 칼슘 은행. 해마다 약 10% → 약 10년이면 어른 뼈 대부분이 새 뼈.
"""
import math, numpy as np
from PIL import Image, ImageDraw
from bsx import *
from _kitB import *

OLD = C('#c9b58c'); NEW = C('#f4f8ff'); BONEC = C('#efe2c6'); OCL = C('#a66ad8'); OBL = C('#4fc2c8'); OSTEOID = C('#f2a6b8')
MARROW = C('#7a2a3a'); VES = C('#e2474e'); CA = C('#dff3ff')


# ====================================================================== 뼈대(앞모습)
def _bone(cv, cam, a, b, r, col, knob=1.35, a_=1.0):
    tube(cv, [cam.p(*a), cam.p(*b)], cam.s(r), col, a=a_, spec=0.6, rim=0.45, sss=0.25)
    for p in (a, b): sphere(cv, *cam.p(*p), cam.s(r * knob), col, a_, 0.6, 0.45, None, 0.25)


def skeleton(cv, cam, t, renew=lambda x, y: 0.0, glow=0.0, sway=0.0):
    """앞에서 본 반짝 뼈대(키 약 1000 월드, 머리 꼭대기 y≈-495). renew(x,y) 0 낡음 → 1 새 뼈."""
    def col(x, y):
        k = clamp(renew(x, y)); return mixc(OLD, NEW, k) * (1 + 0.15 * glow * k)
    sw = sway * math.sin(t * 1.6)
    def S(p): return (p[0] + sw * (p[1] + 500) * 0.02, p[1])
    # 다리
    for s in (-1, 1):
        _bone(cv, cam, S((s * 48, 95)), S((s * 58, 300)), 15, col(s * 50, 200))
        _bone(cv, cam, S((s * 58, 312)), S((s * 60, 485)), 12, col(s * 58, 400))
        sphere(cv, *cam.p(*S((s * 70, 500))), cam.s(18), col(s * 70, 500), 1, 0.5, 0.3, squash=0.5)
    # 골반
    pc = col(0, 50)
    soft_blob(cv, [(*cam.p(*S((s * 58, 32))), cam.s(48)) for s in (-1, 1)] + [(*cam.p(*S((s * 34, 70))), cam.s(28)) for s in (-1, 1)] + [(*cam.p(*S((0, 50))), cam.s(26))], pc, spec=0.6, rim=0.45)
    for s in (-1, 1): sphere(cv, *cam.p(*S((s * 30, 74))), cam.s(12), C('#1a1410'), 0.55, 0.1, 0.0)
    # 척추
    for i in range(22):
        y = -352 + i * 17.5; w = 12 + 8 * i / 21
        gshape(cv, [cam.p(*S(p)) for p in rr_pts(0, y, w * 2, 13, 5)], col(0, y), soft=cam.s(3), spec=0.6, rim=0.4)
    # 갈비뼈
    for k in range(8):
        y = -318 + k * 25; Wk = 66 + 34 * math.sin(math.pi * (k + 1.5) / 10)
        for s in (-1, 1):
            pts = bez((s * 8, y), (s * Wk * 1.15, y - 16), (s * Wk, y + 44), 14, (s * 20, y + 58 + k * 3))
            tube(cv, [cam.p(*S(p)) for p in pts], cam.s(5.8), col(s * Wk * 0.6, y + 20), spec=0.6, rim=0.4)
    tube(cv, [cam.p(*S((0, -332))), cam.p(*S((0, -170)))], cam.s(10), col(0, -250), spec=0.6, rim=0.4, r1=cam.s(6))
    # 쇄골·팔
    for s in (-1, 1):
        tube(cv, [cam.p(*S((s * 10, -336))), cam.p(*S((s * 55, -350))), cam.p(*S((s * 100, -342)))], cam.s(7), col(s * 55, -345), spec=0.6, rim=0.4)
        sphere(cv, *cam.p(*S((s * 108, -330))), cam.s(18), col(s * 108, -330), 1, 0.6, 0.4)
        _bone(cv, cam, S((s * 112, -318)), S((s * 135, -160)), 12, col(s * 122, -240))
        _bone(cv, cam, S((s * 133, -150)), S((s * 148, -10)), 7, col(s * 140, -80), knob=1.5)
        _bone(cv, cam, S((s * 145, -152)), S((s * 162, -12)), 6, col(s * 154, -80), knob=1.5)
        soft_blob(cv, [(*cam.p(*S((s * 160, 10 + j * 10))), cam.s(11 - j * 2)) for j in range(3)], col(s * 160, 20), spec=0.5, rim=0.3)
    # 두개골
    sc = col(0, -430)
    tube(cv, [cam.p(*S((0, -372))), cam.p(*S((0, -355)))], cam.s(10), col(0, -360))
    sphere(cv, *cam.p(*S((0, -440))), cam.s(60), sc, 1, 0.65, 0.5, None, 0.3, squash=1.08)
    soft_blob(cv, [(*cam.p(*S((0, -392))), cam.s(36)), (*cam.p(*S((-22, -398))), cam.s(24)), (*cam.p(*S((22, -398))), cam.s(24))], sc, spec=0.6, rim=0.4)
    for s in (-1, 1): gshape(cv, [cam.p(*S(p)) for p in ell_pts(s * 22, -432, 15, 13, 24)], C('#20160e'), soft=cam.s(5), spec=0.3, rim=0.2, a=0.9)
    gshape(cv, [cam.p(*S(p)) for p in [(0, -418), (-7, -402), (7, -402)]], C('#20160e'), soft=cam.s(3), a=0.85)
    ink = Ink(cv)
    for j in range(-3, 4):
        x0, y0 = cam.p(*S((j * 7, -388))); x1, y1 = cam.p(*S((j * 7, -378)))
        ink.line([(x0, y0), (x1, y1)], (0.3, 0.24, 0.16), cam.s(1.4))
    ink.over()


def sweep_fn(y0, width=60):
    return lambda x, y: clamp((y0 - y) / width + 0.5)


# ====================================================================== 뼈 표면 단면(세포 장면)
def marrow_bg(cv, t, glow=(0.5, 0.35)):
    bgx(cv, '#3a1222', '#120408', glow='#8a2a40', glow_xy=glow, glow_r=0.7)
    R = np.random.default_rng(3)
    for i in range(12):   # 흐린 골수 지방·세포
        x = R.uniform(0, 720); y = R.uniform(0, 260); r = R.uniform(20, 45)
        glow_dot(cv, x + 8 * math.sin(t * 0.7 + i), y, r, C('#ffb0a0'), 0.08)


def bone_surface(cv, cam, t, surf, layers=None, base_y=60.0, x_rng=(-700, 700)):
    """뼈 표면(겹겹 층판). surf(wx 배열) → 월드 y. 아래는 뼈."""
    H, W = cv.shape[:2]; xs = np.arange(W, dtype=np.float32)
    def sy(xs_):
        wx = cam.cx + (xs_ - W / 2) / cam.z; return H / 2 + (surf(wx) - cam.cy) * cam.z
    layer(cv, sy, '#f4e8d0', '#d8c6a2', a=1.0, spec=0.45)
    # 층판 줄무늬(파인 곳은 건너뜀)
    ink = Ink(cv)
    for k in range(1, 12):
        y = base_y + k * 18; seg = []
        for wx in np.arange(x_rng[0], x_rng[1], 14):
            if surf(np.array([wx]))[0] < y - 3:
                seg.append(cam.p(wx, y + 3 * math.sin(wx * 0.02 + k)))
            else:
                if len(seg) > 1: ink.line(seg, (0.72, 0.62, 0.45), cam.s(1.6), 0.55)
                seg = []
        if len(seg) > 1: ink.line(seg, (0.72, 0.62, 0.45), cam.s(1.6), 0.55)
    ink.over()
    # 뼈세포(층 속 작은 거미 모양)
    R = np.random.default_rng(9)
    for i in range(14):
        wx = R.uniform(x_rng[0], x_rng[1]); wy = base_y + R.uniform(40, 220)
        if surf(np.array([wx]))[0] > wy - 10: continue
        x, y = cam.p(wx, wy)
        if -20 < x < W + 20 and -20 < y < H + 20:
            gshape(cv, ell_pts(x, y, cam.s(9), cam.s(4.5), 16), C('#b08a6a'), soft=cam.s(2), spec=0.4, a=0.8)


def osteoclast(cv, cam, x, y, r, t, n_nuc=4, ruff=1.0, a=1.0, face_k=0.0):
    """파골세포: 큰 보라 세포(핵 여러 개), 아래쪽 주름 가장자리가 꿈틀."""
    pts = [(*cam.p(x, y - r * 0.2), cam.s(r)), (*cam.p(x - r * 0.75, y), cam.s(r * 0.62)), (*cam.p(x + r * 0.75, y), cam.s(r * 0.62))]
    pts += [(*cam.p(x + (k - 2) * r * 0.42, y + r * 0.42 + 6 * math.sin(t * 9 + k * 1.7) * ruff), cam.s(r * 0.28)) for k in range(5)]
    soft_blob(cv, pts, OCL, spec=0.75, rim=0.6, sss=0.5, a=a)
    for k in range(n_nuc):
        nx = x + (k - (n_nuc - 1) / 2) * r * 0.42; ny = y - r * 0.25 + 6 * math.sin(k * 2.1)
        gshape(cv, [cam.p(*p) for p in ell_pts(nx, ny, r * 0.17, r * 0.13, 20, 0.3 * k)], C('#5a3a9a'), soft=cam.s(3), spec=0.6, rim=0.3, a=0.9 * a)
    if face_k: face(cv, *cam.p(x, y - r * 0.55), cam.s(r * 0.14), t, 'smile')


def osteoblast(cv, cam, x, y, s, t, ang=0.0, a=1.0, k=0):
    gshape(cv, [cam.p(*p) for p in rr_pts(x, y, s * 1.1, s * 1.3, s * 0.4, ang + 0.05 * math.sin(t * 3 + k))], OBL, soft=cam.s(s * 0.3), spec=0.75, rim=0.55, sss=0.4, a=a)
    sphere(cv, *cam.p(x + s * 0.05, y - s * 0.15), cam.s(s * 0.3), C('#2a6a9a'), 0.85 * a, 0.6, 0.3)


def acid(cv, cam, x, y, w, t, k=1.0, seed=1):
    R = np.random.default_rng(seed)
    for i in range(18):
        ph = (R.uniform() + t * R.uniform(0.8, 1.4)) % 1
        px = x + R.uniform(-w, w); py = y - 10 + 30 * ph
        glow_dot(cv, *cam.p(px, py), cam.s(3.5), C('#f0ff8a'), k * math.sin(ph * math.pi))


def bone_char(cv, x, y, L, r, col, t, rot=0.0, a=1.0, colfn=None, soft=None):
    """만화 뼈 캐릭터 몸(막대 + 양끝 혹). r=혹 반지름 비슷."""
    dog_bone(cv, x, y, L, r * 0.82, col, rot=rot, a=a, colfn=colfn)


# ====================================================================== 장면
def skeleton_fade_swap(c):
    """훅: 낡은 누런 뼈대 위로 빛나는 띠가 위에서 아래로 훑으며 새하얀 새 뼈로 바뀜 + 반짝(아래 2/3)."""
    cv = c.cv; u = c.u; t = c.t
    bgx(cv, '#10223a', '#04080f', glow='#2a5a8a', glow_xy=(0.5, 0.7), glow_r=0.7)
    bokeh(cv, 5, 10, t, ['#8fd8ff', '#ffffff'], r=(10, 30), a=0.12)
    cam = cam_push(cv, u, 0.8, 0.88, cx=(0, 0), cy=(-445, -415))
    hook_punch(cam, t)
    sy = lerp(-540, -60, sstep(0.05, 0.95, u))
    skeleton(cv, cam, t, renew=sweep_fn(sy, 50), glow=1.0)
    x0, yv = cam.p(-260, sy); x1, _ = cam.p(260, sy)
    glow_line(cv, [(x0, yv), (x1, yv)], (0.5, 0.9, 1.0), w=4, glow=12)
    sparkles(cv, int(sy) % 97 + 3, 8, t, (x0 + 60, yv - 30, x1 - 60, yv + 10), col=(0.85, 0.97, 1), size=(12, 22), rate=2.0)
    tag(cv, '10년', cam.p(240, 0)[0], cam.p(0, -300)[1], size=34, box=(0.15, 0.5, 0.85), pop=sstep(0.3, 0.5, u))
    bloom(cv, 0.78, 10, 0.55); fin(cv, c.rng, vig=0.3)


_FEMUR = None
def femur_img():
    """넓적다리뼈 세로 단면(미리 한 번 그림): 매끈한 긴뼈(위 머리·돌기, 아래 두 관절 혹), 겉 치밀뼈, 끝 해면뼈, 가운데 골수."""
    global _FEMUR
    if _FEMUR is None:
        W, H = 520, 1100; cv = np.zeros((H, W, 3), np.float32); X0, Y0 = W / 2, H / 2
        def hw(yy):   # 몸통 반폭: 가운데 가늘고 끝으로 갈수록 부드럽게 넓어짐
            f = np.clip((abs(yy) - 180) / 260, 0, 1); return 60 + 70 * f * f * (3 - 2 * f)
        ys = np.linspace(-450, 450, 80)
        def body(d, ox, oy, ss, inset=0.0, ymin=0.0):
            yy_ = [y for y in ys if abs(y) >= ymin]
            for sgn in ((-1, 1) if ymin else (0,)):
                seg = [y for y in yy_ if (sgn == 0 or np.sign(y) == sgn)]
                if len(seg) < 2: continue
                R_ = [(X0 + hw(y) - inset, Y0 + y) for y in seg]; L_ = [(X0 - hw(y) + inset, Y0 + y) for y in seg[::-1]]
                d.polygon([((x - ox) * ss, (y - oy) * ss) for x, y in R_ + L_], fill=255)
            for (cx, cy, r) in ((-28, -440, 104), (92, -392, 62), (-66, 452, 86), (66, 452, 86)):
                r2 = r - inset
                if r2 > 0: d.ellipse([(X0 + cx - r2 - ox) * ss, (Y0 + cy - r2 - oy) * ss, (X0 + cx + r2 - ox) * ss, (Y0 + cy + r2 - oy) * ss], fill=255)
        al = Image.new('L', (W, H), 0); body(ImageDraw.Draw(al), 0, 0, 1)
        gmask(cv, lambda d, ox, oy, ss: body(d, ox, oy, ss), (0, 0, W, H), BONEC, soft=34, spec=0.65, rim=0.5, sss=0.3, rimcol=(1, 0.97, 0.9))
        tex = trab_tex()
        def spong(xx, yy):
            k = tex[(yy * 0.9).astype(int) % 512, (xx * 0.9).astype(int) % 512][..., None]
            return C('#d07a6a') * (1 - k) + C('#f6e8cc') * k
        gmask(cv, lambda d, ox, oy, ss: body(d, ox, oy, ss, inset=20, ymin=250), (0, 0, W, H), None, soft=6, spec=0.2, rim=0.1, colfn=spong, a=0.95)
        gshape(cv, rr_pts(X0, Y0, 84, 600, 40), C('#b8504a'), soft=14, spec=0.45, rim=0.3, sss=0.5)
        gshape(cv, rr_pts(X0, Y0, 58, 560, 28), C('#f0c060'), soft=10, spec=0.3, rim=0.2, a=0.45)
        rgba = np.concatenate([cv, f32(al)[..., None]], -1)
        _FEMUR = Image.fromarray((np.clip(rgba, 0, 1) * 255).astype(np.uint8), 'RGBA')
    return _FEMUR


def bone_living_glow(c):
    """돌 같지만 살아 있는 조직: 넓적다리뼈 단면 속 혈관으로 피가 맥박처럼 흐르고 뼈세포 빛이 깜빡."""
    cv = c.cv; u = c.u; t = c.t
    bgx(cv, '#1e1626', '#07050c', glow='#5a2a4a', glow_xy=(0.5, 0.5), glow_r=0.8)
    cam = cam_push(cv, u, 0.46, 0.56, cx=(0, 0), cy=(-30, -80), rot=(0.42, 0.3))
    blit_world(cv, femur_img(), cam, -260, -550, 260, 550)
    beat = math.exp(-((t * 1.3) % 1 / 0.12) ** 2)
    v_in = [(-280, 60), (-150, 20), (-60, -10), (-10, -40)]
    up = [(-10, -40), (-14, -200), (-6, -330), (-30, -420), (-60, -470)]
    dn = [(-10, -40), (12, 120), (6, 300), (40, 400), (66, 470)]
    for path, rr in ((v_in, 11), (up, 9), (dn, 9)):
        pp = [cam.p(*p) for p in path]
        tube(cv, pp, cam.s(rr), VES, spec=0.7, rim=0.5, r1=cam.s(rr * 0.7))
        pulse_along(cv, np.array(pp), (t * 0.9) % 1, C('#ffb0a0'), r=cam.s(10), n=2, spacing=0.5)
    for branch in ((-6, -330, -80, -360), (6, 300, 80, 330), (-14, -200, 40, -230)):
        tube(cv, [cam.p(*branch[:2]), cam.p(*branch[2:])], cam.s(5), VES, spec=0.6)
    R = np.random.default_rng(11)
    for i in range(22):
        y = R.uniform(-260, 260); x = R.choice([-1, 1]) * R.uniform(46, 56)
        k = 0.5 + 0.5 * math.sin(t * 3 + i * 1.3)
        glow_dot(cv, *cam.p(x, y), cam.s(7), C('#ffe9a0'), 0.6 * k)
    x, y = cam.p(-10, -40); glow_dot(cv, x, y, cam.s(80), C('#ff6a6a'), 0.25 + 0.45 * beat)
    rings(cv, x, y, t, C('#ff9a9a'), n=2, rate=1.3, r0=cam.s(60), maxr=cam.s(260), w=3, k=0.5)
    tag(cv, '살아 있는', 160, 110, size=32, box=(0.85, 0.3, 0.35), pop=sstep(0.25, 0.5, u))
    bloom(cv, 0.8, 10, 0.5); fin(cv, c.rng)


def osteoclast_dig(c):
    """파골세포가 낡은 뼈를 녹임: 보라 파골세포 아래 주름 가장자리에서 산이 반짝, 뼈 표면이 점점 오목하게 파임."""
    cv = c.cv; u = c.u; t = c.t
    marrow_bg(cv, t)
    cam = cam_push(cv, u, 1.0, 1.15, cx=(-30, 0), cy=(-10, 20), rot=(0.0, 0.04))
    depth = 18 + 62 * eout(sstep(0.0, 0.95, u))
    surf = lambda wx: 60 + 4 * np.sin(wx * 0.02) + depth * np.exp(-(wx / 175) ** 4)
    bone_surface(cv, cam, t, surf)
    acid(cv, cam, 0, 60 + depth - 4, 150, t, k=1.0)
    glow_dot(cv, *cam.p(0, 60 + depth - 10), cam.s(90), C('#e8ff9a'), 0.18)
    osteoclast(cv, cam, 0, 60 + depth - 58, 72, t, n_nuc=4)
    R = np.random.default_rng(4)
    for i in range(14):
        ph = (R.uniform() + t * 0.6) % 1
        sphere(cv, *cam.p(R.uniform(-170, 170) * (1 + 0.6 * ph), 60 + depth * 0.6 - 150 * ph), cam.s(3.5), C('#f6ead2'), 1 - ph, 0.6, 0.3)
    for s in (-1, 1):
        arrow(cv, *cam.p(s * 120, 40), *cam.p(s * 150, 60 + depth * 0.7), col=(1, 0.95, 0.5), w=5, a=0.7 * sstep(0.2, 0.4, u))
    tag(cv, '파골세포', cam.p(0, 0)[0], cam.p(0, -130)[1], size=32, box=(0.55, 0.3, 0.8), pop=sstep(0.1, 0.35, u))
    bloom(cv, 0.82, 10, 0.45); fin(cv, c.rng)


def osteoblast_fill(c):
    """조골세포가 새 뼈로 채움: 파인 자리에 청록 조골세포들이 줄지어 분홍 새 뼈 층을 깔며 차오름."""
    cv = c.cv; u = c.u; t = c.t
    marrow_bg(cv, t, glow=(0.4, 0.3))
    cam = cam_push(cv, u, 1.5, 1.65, cx=(20, -10), cy=(20, 40), rot=(-0.06, -0.02))
    fill = eout(sstep(0.0, 0.95, u))
    depth0 = 90; depth = depth0 * (1 - 0.85 * fill)
    pit = lambda wx: np.exp(-(wx / 120) ** 4)
    old_surf = lambda wx: 60 + 4 * np.sin(wx * 0.02) + depth0 * pit(wx)
    surf = lambda wx: 60 + 4 * np.sin(wx * 0.02) + depth * pit(wx)
    bone_surface(cv, cam, t, old_surf)
    # 새로 깔린 층(분홍 → 아래쪽은 이미 단단해져 흰색)
    H, W = cv.shape[:2]
    def sy(fn):
        return lambda xs: H / 2 + (fn(cam.cx + (xs - W / 2) / cam.z) - cam.cy) * cam.z
    new_band = lambda wx: surf(wx)
    xs = np.arange(W, dtype=np.float32); top = sy(new_band)(xs); bot = sy(old_surf)(xs)
    yy = np.arange(H, dtype=np.float32)[:, None]
    m = np.clip(yy - top[None, :], 0, 1) * np.clip(bot[None, :] - yy, 0, 1)
    rel = np.clip((yy - top[None, :]) / np.maximum(1, bot - top)[None, :], 0, 1)
    colb = OSTEOID[None, None, :] * (1 - rel[..., None]) + C('#fbf2e2')[None, None, :] * rel[..., None]
    hl = np.exp(-((yy - top[None, :]) / 3) ** 2)[..., None] * 0.35
    cv[:] = cv * (1 - m[..., None]) + (colb + hl) * m[..., None]
    for k in range(9):
        wx = -128 + k * 32
        y = surf(np.array([wx]))[0] - 15
        osteoblast(cv, cam, wx, y, 22, t, ang=math.atan2(surf(np.array([wx + 2]))[0] - surf(np.array([wx - 2]))[0], 4), k=k)
    sparkles(cv, 7, 6, t, (cam.p(-140, 0)[0], cam.p(0, 60)[1], cam.p(140, 0)[0], cam.p(0, 150)[1]), col=(1, 0.85, 0.9), size=(8, 16))
    tag(cv, '조골세포', cam.p(0, 0)[0], cam.p(0, -100)[1], size=32, box=(0.15, 0.55, 0.6), pop=sstep(0.1, 0.35, u))
    bloom(cv, 0.82, 10, 0.45); fin(cv, c.rng)


def remodel_timer(c):
    """녹이는 데 몇 주, 채우는 데 몇 달: 보라 막대는 짧게 금방 차고, 청록 막대는 길게 천천히 참."""
    cv = c.cv; u = c.u; t = c.t
    bgx(cv, '#1a1a2c', '#07070f', glow='#3a3a6a', glow_xy=(0.5, 0.45), glow_r=0.8)
    cam = cam_push(cv, u, 1.0, 1.06, cx=(-10, 10), cy=(5, -5))
    ox, oy = cam.p(0, 0)
    rows = [(-85, OCL, 0.2, sstep(0.0, 0.25, u), '몇 주'), (85, OBL, 1.0, eout(sstep(0.25, 0.95, u)), '몇 달')]
    bx0, bx1 = ox - 140, ox + 300
    for i, (dy, col, L, f, lab) in enumerate(rows):
        y = oy + dy
        panel(cv, bx0 - 20, y - 34, bx1 + 20, y + 34, rad=30, ctop='#22324a', cbot='#141c2a')
        w = (bx1 - bx0) * L * f
        if w > 6: gshape(cv, rr_pts(bx0 + w / 2, y, w, 40, 20), col, soft=10, spec=0.8, rim=0.5, emis=0.25)
        if w > 6: glow_dot(cv, bx0 + w, y, 14, col * 1.3, 0.6)
        ic = Cam(cv, -(ox - 225 - 360), -(y - 275), 1.0)
        if i == 0: osteoclast(cv, ic, 0, 0, 42, t, n_nuc=3)
        else: osteoblast(cv, ic, 0, 0, 46, t)
        tag(cv, lab, bx0 + max(w, 60) + (60 if i == 0 else -70), y - 60, size=32, box=(col * 0.85).tolist(), pop=sstep(0.05 + 0.3 * i, 0.25 + 0.3 * i, u))
    bloom(cv, 0.85, 10, 0.4); fin(cv, c.rng)


def remodel_sites_map(c):
    """1년에 300만 곳 넘게: 전신 뼈대 곳곳에 공사 불빛(주황)이 톡톡 켜지며 점점 빼곡해짐."""
    cv = c.cv; u = c.u; t = c.t
    bgx(cv, '#0f1a2c', '#04070d', glow='#2a4a6a', glow_xy=(0.5, 0.5), glow_r=0.8)
    cam = cam_push(cv, u, 0.5, 0.56, cx=(0, 0), cy=(10, -10), rot=(-0.04, 0.04))
    skeleton(cv, cam, t, renew=lambda x, y: 0.35)
    R = np.random.default_rng(21)
    pts = []
    for i in range(160):
        # 뼈 위 점 고르기
        kind = R.integers(0, 6)
        if kind == 0: x, y = R.uniform(-8, 8), R.uniform(-350, 30)
        elif kind == 1: s = R.choice([-1, 1]); x, y = s * R.uniform(45, 60), R.uniform(100, 480)
        elif kind == 2: s = R.choice([-1, 1]); f = R.uniform(); x, y = s * (112 + 40 * f), -318 + 300 * f
        elif kind == 3: s = R.choice([-1, 1]); k = R.integers(0, 8); x, y = s * R.uniform(30, 90), -310 + k * 25 + R.uniform(0, 30)
        elif kind == 4: s = R.choice([-1, 1]); x, y = s * R.uniform(20, 80), R.uniform(10, 70)
        else: a = R.uniform(0, 6.28); x, y = 50 * math.cos(a), -440 + 55 * math.sin(a)
        pts.append((x, y, R.uniform(0, 1)))
    n_on = int(len(pts) * (0.08 + 0.92 * eout(u)))
    for i, (x, y, ph) in enumerate(pts[:n_on]):
        k = 0.6 + 0.4 * math.sin(t * 6 + ph * 6.28)
        X, Y = cam.p(x, y); glow_dot(cv, X, Y, cam.s(9), C('#ffa040'), 0.9 * k)
        if i >= n_on - 6: rings(cv, X, Y, t + ph, C('#ffd08a'), n=1, rate=2.0, r0=2, maxr=cam.s(40), w=2, k=0.6)
    tag(cv, '300만+', cam.p(260, 0)[0], cam.p(0, -320)[1], size=34, box=(0.92, 0.5, 0.15), pop=sstep(0.3, 0.55, u))
    bloom(cv, 0.8, 10, 0.55); fin(cv, c.rng)


_XS = None  # v2
def xsec_img():
    """긴뼈 가로 단면(미리 한 번): 바깥 치밀뼈 고리 안 뼈단위(동심원 층판 + 가운데 관), 가운데 골수."""
    global _XS
    if _XS is None:
        N = 900; cv = np.zeros((N, N, 3), np.float32); c0 = N / 2
        al = Image.new('L', (N, N), 0); ImageDraw.Draw(al).ellipse([c0 - 420, c0 - 420, c0 + 420, c0 + 420], fill=255)
        gshape(cv, ell_pts(c0, c0, 420, 420, 90), BONEC, soft=30, spec=0.55, rim=0.4, sss=0.25)
        gshape(cv, ell_pts(c0, c0, 235, 235, 90, 0, lambda a: 1 + 0.04 * np.sin(a * 5)), C('#9a3a42'), soft=26, spec=0.4, rim=0.3, sss=0.5)
        R = np.random.default_rng(2)
        for i in range(14):
            a = R.uniform(0, 6.28); r = R.uniform(10, 190)
            sphere(cv, c0 + r * math.cos(a), c0 + r * math.sin(a), R.uniform(18, 30), C('#f6dc9a'), 0.45, 0.4, 0.3)
        ink = Ink(cv, ss=1); osteons = []
        for i in range(400):
            a = R.uniform(0, 6.28); r = R.uniform(262, 395); x, y = c0 + r * math.cos(a), c0 + r * math.sin(a); rr = R.uniform(22, 32)
            if any((x - ox) ** 2 + (y - oy) ** 2 < (rr + orr) ** 2 * 0.8 for ox, oy, orr in osteons): continue
            osteons.append((x, y, rr))
        for x, y, rr in osteons:
            ink.ellipse(x, y, rr, rr, (0.93, 0.86, 0.72), 1.0)
            for k in range(1, 5): ink.ring(x, y, rr * k / 5, (0.74, 0.62, 0.46), 1.4, 0.9)
            ink.ellipse(x, y, rr * 0.2, rr * 0.2, (0.55, 0.15, 0.18), 1.0)
        ink.over(0.6)
        rgba = np.concatenate([cv, f32(al)[..., None]], -1)
        _XS = (Image.fromarray((np.clip(rgba, 0, 1) * 255).astype(np.uint8), 'RGBA'), osteons)
    return _XS


def bone_cross_section_busy(c):
    """지금도 약 100만 곳 공사 중: 긴뼈 단면의 뼈단위들 곳곳에서 주황(녹임)·청록(채움) 불빛이 동시에 깜빡, 카메라가 밀고 들어감."""
    cv = c.cv; u = c.u; t = c.t
    bgx(cv, '#141a28', '#05070c', glow='#3a4a6a', glow_xy=(0.5, 0.5), glow_r=0.8)
    cam = cam_push(cv, u, 0.6, 1.25, cx=(0, 0), cy=(0, -300), rot=(0.0, 0.2))
    img, osteons = xsec_img()
    blit_world(cv, img, cam, -450, -450, 450, 450)
    R = np.random.default_rng(5)
    for i, (x, y, rr) in enumerate(osteons):
        if R.uniform() > 0.3: continue
        ph = R.uniform(0, 1); k = math.sin(((t * R.uniform(0.6, 1.2) + ph) % 1) * math.pi) ** 2
        col = C('#ff9a30') if i % 2 else C('#3fe0e0')
        X, Y = cam.p(x - 450, y - 450)
        ink = Ink(cv); ink.ring(X, Y, cam.s(rr * 0.9), tuple(col), max(2, cam.s(3)), 0.9 * k); ink.add(cam.s(2), 1.0); ink.over(0, 0.8)
        glow_dot(cv, X, Y, cam.s(rr * 0.25), col, 0.5 * k)
    tag(cv, '100만 곳', 360, 470, size=34, box=(0.92, 0.5, 0.15), pop=sstep(0.3, 0.55, u))
    bloom(cv, 0.88, 8, 0.35); fin(cv, c.rng)


def question_bone(c):
    """왜 멀쩡한 뼈를 갈아엎을까: 귀여운 뼈 캐릭터가 고개를 갸웃, 머리 위 물음표가 통통."""
    cv = c.cv; u = c.u; t = c.t
    bgx(cv, '#2a2a4a', '#0c0c1a', glow='#6a6aaa', glow_xy=(0.5, 0.4), glow_r=0.7)
    bokeh(cv, 9, 12, t, ['#ffffff', '#c8d8ff'], r=(10, 28), a=0.15)
    tilt = 0.18 * math.sin(t * 2.5) + 0.12
    cam = cam_push(cv, u, 1.0, 1.12, cx=(0, 0), cy=(10, 0))
    cx, cy = cam.p(0, 40)
    shadow(cv, cx, cy + cam.s(120), cam.s(170), cam.s(16), 0.35)
    bone_char(cv, cx, cy, cam.s(300), cam.s(58), BONEC, t, rot=tilt)
    face(cv, cx + cam.s(6), cy - cam.s(4), cam.s(16), t, 'o', look=(0.5, -1), mouth_open=0.3)
    hop = abs(math.sin(t * 4))
    qx, qy = cx + cam.s(40), cy - cam.s(150) - cam.s(30) * hop
    text(cv, '?', qx, qy, 34 * 1.0 + 0 * hop, (1, 0.85, 0.3), stroke=5)
    text(cv, '?', qx - cam.s(90), qy + cam.s(20), 28, (1, 0.85, 0.3), stroke=4, a=0.7 + 0.3 * math.sin(t * 6))
    tag(cv, '왜?', cx + cam.s(220), cy - cam.s(90), size=32, box=(0.85, 0.45, 0.15), pop=sstep(0.2, 0.45, u))
    bloom(cv, 0.85, 10, 0.4); fin(cv, c.rng)


def microcrack_repair(c):
    """미세 손상 수리: 뼈 표면 속 가는 금(빨간 빛)을 따라 파골세포가 앞장서 지우고, 뒤로 조골세포가 새 뼈로 메움(카메라가 따라감)."""
    cv = c.cv; u = c.u; t = c.t
    marrow_bg(cv, t, glow=(0.5, 0.3))
    front = lerp(-260, 260, sstep(0.0, 1.0, u))
    cam = Cam(cv, front * 0.75 - 40, 30, 1.15, rot=0.04)
    surf = lambda wx: -60 + 3 * np.sin(wx * 0.02) + 40 * np.exp(-((wx - front + 10) / 80) ** 2)
    bone_surface(cv, cam, t, surf, base_y=-60, x_rng=(-800, 800))
    R = np.random.default_rng(3)
    xs = np.arange(-700, 701, 16); ys = 50 + np.cumsum(R.uniform(-7, 7, len(xs))) * 0.6
    ahead = [cam.p(x, y) for x, y in zip(xs, ys) if x > front - 10]
    if len(ahead) > 1:
        ink = Ink(cv); ink.line(ahead, (0.35, 0.08, 0.06), cam.s(4)); ink.over()
        glow_line(cv, ahead, (1, 0.3, 0.25), w=2.5, glow=6, core_k=0.3, k=0.8 + 0.2 * math.sin(t * 8))
    behind = [cam.p(x, y) for x, y in zip(xs, ys) if x < front - 70]
    if len(behind) > 1: glow_line(cv, behind, (0.8, 0.97, 1.0), w=5, glow=7, k=0.3, core_k=0.0)
    # 앞장선 파골세포가 금을 따라 파고듦(표면 아래로 길)
    osteoclast(cv, cam, front + 20, -60 + 40 - 50, 58, t, n_nuc=3)
    acid(cv, cam, front + 20, -20, 60, t, k=0.9, seed=5)
    for k in range(4):
        wx = front - 90 - k * 40
        osteoblast(cv, cam, wx, surf(np.array([wx]))[0] - 13, 17, t, k=k)
    tag(cv, '미세 손상', min(615.0, cam.p(front + 200, 0)[0]), cam.p(0, 150)[1], size=32, box=(0.85, 0.3, 0.3), pop=sstep(0.05, 0.3, u))
    bloom(cv, 0.85, 10, 0.4); fin(cv, c.rng)


def calcium_bank(c):
    """칼슘 은행: 뼈 금고 문이 빙글 열리고 칼슘 알갱이가 위 혈관으로 나갔다가 다시 들어와 저금됨."""
    cv = c.cv; u = c.u; t = c.t
    bgx(cv, '#141e30', '#05080e', glow='#2a4a7a', glow_xy=(0.5, 0.55), glow_r=0.75)
    cam = cam_push(cv, u, 1.05, 0.95, cx=(0, 0), cy=(30, 10))
    # 혈관(위)
    vp = [cam.p(x, -170 + 14 * math.sin(x * 0.01)) for x in range(-520, 521, 40)]
    tube(cv, vp, cam.s(40), VES, spec=0.7, rim=0.5)
    tube(cv, vp, cam.s(22), C('#ff8a80'), a=0.25, spec=0.2)
    for j in range(10):
        x = -520 + ((j * 113 + t * 140) % 1040)
        sphere(cv, *cam.p(x, -170 + 14 * math.sin(x * 0.01)), cam.s(11), C('#ff5a5a'), 0.9, 0.7, 0.4, squash=0.6)
    # 뼈 금고
    cx, cy = cam.p(0, 110)
    bone_char(cv, cx, cy, cam.s(380), cam.s(80), BONEC, t, rot=0.0)
    door = 0.6 * math.sin(t * 1.5)
    sphere(cv, cx, cy, cam.s(62), C('#c8b07a'), 1, 0.8, 0.5)
    ink = Ink(cv); ink.ring(cx, cy, cam.s(50), (0.5, 0.4, 0.22), cam.s(5)); ink.ring(cx, cy, cam.s(28), (0.5, 0.4, 0.22), cam.s(4))
    for k in range(6):
        a = door + k * math.pi / 3; ink.line([(cx + cam.s(28) * math.cos(a), cy + cam.s(28) * math.sin(a)), (cx + cam.s(50) * math.cos(a), cy + cam.s(50) * math.sin(a))], (0.5, 0.4, 0.22), cam.s(4))
    ink.over()
    sphere(cv, cx, cy, cam.s(14), C('#ffd27a'), 1, 0.9, 0.4)
    # 칼슘 오가기
    for i in range(10):
        ph = (t * 0.6 + i / 10) % 1; out = i % 2 == 0
        q = ph if out else 1 - ph
        sx = -150 + i * 32
        x = lerp(sx * 0.4, sx, q); y = lerp(70, -170, q)
        X, Y = cam.p(x, y); a = math.sin(ph * math.pi)
        sphere(cv, X, Y, cam.s(15), CA, a, 0.9, 0.6, C('#9fe0ff'), 0.2)
        if a > 0.4: text(cv, 'Ca', X, Y, cam.s(15), (0.1, 0.3, 0.5), stroke=0, a=a)
    arrow(cv, *cam.p(230, 40), *cam.p(230, -110), col=(0.7, 0.9, 1), w=6, a=0.9)
    arrow(cv, *cam.p(280, -110), *cam.p(280, 40), col=(1, 0.85, 0.4), w=6, a=0.9)
    tag(cv, '칼슘 은행', cx, cy + cam.s(130), size=32, box=(0.85, 0.6, 0.15), pop=sstep(0.2, 0.45, u))
    bloom(cv, 0.82, 10, 0.45); fin(cv, c.rng)


def percent_fill_bar(c):
    """해마다 약 10%: 큰 뼈 모양 막대의 왼쪽 10%가 새 뼈(빛나는 흰색)로 쓱 차오름 + '1년'."""
    cv = c.cv; u = c.u; t = c.t
    bgx(cv, '#1a2030', '#07090f', glow='#3a4a6a', glow_xy=(0.5, 0.45), glow_r=0.8)
    cam = cam_push(cv, u, 1.0, 0.92, cx=(-30, 0), cy=(10, 0))
    cx, cy = cam.p(0, 30); L = cam.s(400); r = cam.s(72)
    x_l = cx - L / 2 - r * 1.0; x_r = cx + L / 2 + r * 1.0
    f = 0.1 * eout(sstep(0.1, 0.75, u))
    x_edge = x_l + (x_r - x_l) * f
    def colf(xx, yy):
        k = np.clip((x_edge - xx) / 6, 0, 1)[..., None]
        return OLD * 0.72 * (1 - k) + (NEW * 1.1 + np.array([0.05, 0.22, 0.35], np.float32) * 0.6) * k
    shadow(cv, cx, cy + r * 1.7, L * 0.6, r * 0.15, 0.35)
    dog_bone(cv, cx, cy, L, r, None, colfn=colf, spec=0.35, rim=0.35)
    # 10칸 눈금(한 칸 = 10%) — 1칸만 새 뼈로 차는 게 한눈에 보이게
    ink = Ink(cv)
    for i in range(1, 10):
        xi = x_l + (x_r - x_l) * i / 10; hh_ = r * (0.5 if r * 1.0 < abs(xi - cx) < L / 2 else 0.5)
        ink.line([(xi, cy - hh_ * 1.25), (xi, cy + hh_ * 1.25)], (0.25, 0.2, 0.15), 2.5, 0.55 * sstep(0.0, 0.2, u))
    ink.over(1)
    if f > 0.01:
        glow_line(cv, [(x_edge, cy - r * 1.5), (x_edge, cy + r * 1.5)], (0.6, 0.95, 1), w=3, glow=8, core_k=0.5)
        sparkles(cv, 4, 6, t, (x_l, cy - r, x_edge, cy + r), col=(0.85, 0.97, 1), size=(10, 18))
    tag(cv, '약 10%', x_edge + 10, cy - r * 2.0, size=34, box=(0.15, 0.5, 0.85), pop=sstep(0.4, 0.65, u))
    tag(cv, '1년', cx + L * 0.3, cy - r * 2.0, size=30, box=(0.4, 0.4, 0.5), pop=sstep(0.05, 0.25, u))
    bloom(cv, 0.85, 10, 0.4); fin(cv, c.rng)


def calendar_decade(c):
    """이 속도면 약 10년: 1~10 해 타일이 차례로 켜지고 아래 뼈 막대가 10%씩 새 뼈로 채워짐."""
    cv = c.cv; u = c.u; t = c.t
    bgx(cv, '#1c1a2e', '#08070f', glow='#4a3a7a', glow_xy=(0.5, 0.4), glow_r=0.8)
    cam = cam_push(cv, u, 1.0, 1.08, cx=(0, 0), cy=(0, 15), rot=(0.02, -0.02))
    ox, oy = cam.p(0, 0)
    n_on = sstep(0.02, 0.85, u) * 10
    for i in range(10):
        r_, col_ = divmod(i, 5)
        x = ox + (col_ - 2) * 112; y = oy - 120 + r_ * 108
        on = clamp(n_on - i)
        sc = 1 + 0.12 * math.sin(on * math.pi)
        gshape(cv, rr_pts(x, y, 92 * sc, 84 * sc, 18), mixc(C('#3a4060'), C('#ffcf5a'), on), soft=12, spec=0.7, rim=0.5, emis=0.25 * on)
        text(cv, str(i + 1), x, y - 2, 34, (1, 1, 1) if on > 0.5 else (0.65, 0.7, 0.85), stroke=3)
    f = clamp(n_on / 10)
    bx0, bx1, by = ox - 250, ox + 250, oy + 175
    xe = bx0 + (bx1 - bx0) * f
    def colf(xx, yy):
        k = np.clip((xe - xx) / 6, 0, 1)[..., None]; return OLD * (1 - k) + NEW * k
    dog_bone(cv, (bx0 + bx1) / 2, by, bx1 - bx0 - 80, 34, None, colfn=colf)
    tag(cv, '10년', ox + 300, oy - 175, size=34, box=(0.9, 0.55, 0.15), pop=sstep(0.75, 0.95, u))
    bloom(cv, 0.85, 10, 0.4); fin(cv, c.rng)


def skeleton_renew_glow(c):
    """어른 뼈 대부분이 새 뼈로: 새하얗게 빛나는 전신 뼈대가 살짝 흔들, 반짝이가 온몸을 감싸며 뒤로 빠짐."""
    cv = c.cv; u = c.u; t = c.t
    bgx(cv, '#13284a', '#050a16', glow='#4a8ad0', glow_xy=(0.5, 0.45), glow_r=0.7)
    cam = cam_push(cv, u, 0.62, 0.5, cx=(0, 0), cy=(-90, -20), rot=(0.06, -0.03))
    skeleton(cv, cam, t, renew=lambda x, y: 0.92, glow=1.0, sway=1.0)
    sparkles(cv, 61, 20, t, (180, 0, 540, 550), col=(0.85, 0.97, 1), size=(12, 24), rate=1.4)
    rings(cv, *cam.p(0, -100), t, C('#8fdcff'), n=3, rate=0.7, r0=cam.s(200), maxr=cam.s(700), w=4, k=0.35)
    tag(cv, '새 뼈', cam.p(230, 0)[0], cam.p(0, -200)[1], size=34, box=(0.15, 0.5, 0.85), pop=sstep(0.2, 0.45, u))
    bloom(cv, 0.75, 12, 0.6); fin(cv, c.rng)


def end(c):
    """끝: 서 있는 튼튼한 뼈 캐릭터가 통통 튀며 작은 팔을 들어 뽐냄, 반짝이(위 2/3)."""
    cv = c.cv; t = c.T if c.end else c.t
    bgx(cv, '#2a3a6a', '#0c1228', glow='#a0c8ff', glow_xy=(0.5, 0.3), glow_r=0.6)
    bokeh(cv, 81, 14, t, ['#ffffff', '#cfe6ff', '#ffe6a0'], r=(8, 26), a=0.22, drift=(4, -10))
    ph = (t * 1.7) % 1; hop = abs(math.sin(math.pi * ph)); land = math.exp(-(min(ph, 1 - ph) / 0.08) ** 2)
    cx, cy = 360, 172 - 18 * hop
    shadow(cv, cx, 318, 80 * (1 - 0.3 * hop), 11, 0.35)
    rot = math.pi / 2 + 0.08 * math.sin(t * 3.4)
    sq = 1 - 0.1 * land
    for s in (-1, 1):
        a = -0.9 + 0.4 * math.sin(t * 6 + s)
        bx, by = cx + s * 20, cy + 6
        ex, ey = bx + s * 72 * math.cos(a), by + 72 * math.sin(a)
        mx, my = (bx + ex) / 2 + s * 10, (by + ey) / 2 + 12
        tube(cv, [(bx, by), (mx, my), (ex, ey)], 10, C('#f2ead8'), spec=0.6)
        sphere(cv, ex, ey, 15, C('#f2ead8'), 1, 0.6, 0.4)
    dog_bone(cv, cx, cy, 196 * sq, 30, C('#f6f0e2'), rot=rot)
    face(cv, cx, cy - 4, 13, t, 'happy' if hop > 0.5 else 'smile', mouth_open=hop)
    for j in range(8):
        q = (t * 0.8 + j / 8) % 1; an = j * 0.8 + 0.3
        sparkle(cv, cx + (170 + 40 * q) * math.cos(an), cy + (100 + 25 * q) * math.sin(an) * 0.8, 18 * math.sin(q * math.pi) + 2, C('#fff3b0'), 1.0)
    bloom(cv, 0.85, 10, 0.45); fin(cv, c.rng, vig=0.3, grain=0.01)


SHOTS = {'skeleton_fade_swap': skeleton_fade_swap, 'bone_living_glow': bone_living_glow, 'osteoclast_dig': osteoclast_dig,
         'osteoblast_fill': osteoblast_fill, 'remodel_timer': remodel_timer, 'remodel_sites_map': remodel_sites_map,
         'bone_cross_section_busy': bone_cross_section_busy, 'question_bone': question_bone, 'microcrack_repair': microcrack_repair,
         'calcium_bank': calcium_bank, 'percent_fill_bar': percent_fill_bar, 'calendar_decade': calendar_decade,
         'skeleton_renew_glow': skeleton_renew_glow, 'end': end}
