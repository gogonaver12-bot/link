"""#16 울면 콧물이 나는 이유 — 장면 모듈.
과학: 눈물샘(눈 위 바깥쪽)이 늘 눈물을 조금씩(분당 약 1~2μL) 만든다. 눈물은 눈 표면을 적신 뒤 눈 안쪽 구석의
위·아래 눈물점(지름 0.2~0.3mm) → 눈물소관 → 눈물주머니 → 코눈물관 → 아래콧길(아래코선반 밑)으로 빠진다.
눈이 머금는 양은 3~10μL. 펑펑 울면 넘친 눈물은 뺨으로, 나머지는 코로 쏟아져 콧물과 섞인다.
"""
import math, numpy as np
from _kitD import *

TEAR = C('#6fd3ff'); TEAR2 = C('#bff0ff'); GLAND = C('#ff8fb4'); HOLO = C('#5fe0ff')
MUCO = C('#f08a8a'); AIRC = C('#3a0f22'); SEPT = C('#f39a92')

# ======================================================================= 눈 가까이(앞에서, 화면 왼쪽 눈 → 오른쪽이 코)
EO = (-206.0, -34.0); EI = (14.0, -28.0); IRIS = (-94.0, -42.0); IR = 42.0

def almond(open_=1.0, n=36):
    up, lo = [], []
    for i in range(n + 1):
        s = i / n; x = EO[0] + (EI[0] - EO[0]) * s; yb = EO[1] + (EI[1] - EO[1]) * s
        hu = 62 * math.sin(math.pi * s ** 1.12) ** 0.78; hl = 33 * math.sin(math.pi * s ** 0.92) ** 0.95
        yu = yb - hu * open_ + (1 - open_) * hl * 0.85
        up.append((x, yu)); lo.append((x, yb + hl))
    return up, lo

def lid_pt(which, s):
    up, lo = almond(1.0, 200); P = up if which == 'up' else lo
    i = int(round(clamp(s) * 200)); return P[i]

PU = lid_pt('up', 0.885); PL = lid_pt('lo', 0.9)          # 위·아래 눈물점(안쪽 구석 가까이 눈꺼풀 가장자리)
SAC_TOP, SAC_BOT, SAC_X = -104.0, -26.0, 66.0
CAN_U = [PU, (PU[0], PU[1] - 12), (PU[0] + 30, PU[1] - 16), (SAC_X - 10, -62)]
CAN_L = [PL, (PL[0], PL[1] + 11), (PL[0] + 30, PL[1] + 8), (SAC_X - 10, -50)]
DUCT = resample(chaikin([(SAC_X, SAC_BOT), (SAC_X + 4, 30), (SAC_X + 10, 100), (SAC_X + 16, 176), (SAC_X + 20, 205)], 3), 6)
GLAND_C = (-196.0, -118.0)

def skin_col(cam):
    def f(xx, yy):
        wx = cam.cx + (xx - cam.W / 2) / cam.z; wy = cam.cy + (yy - cam.H / 2) / cam.z
        base = mixc(C('#ffd9bf'), C('#ffc7a6'), np.clip((wy + 100) / 400, 0, 1)[..., None])
        blush = np.exp(-(((wx + 120) / 120) ** 2 + ((wy - 110) / 70) ** 2))[..., None]
        nose_sh = np.exp(-((wx - 105) / 45) ** 2) * np.clip((wy + 160) / 120, 0, 1)
        ridge = np.exp(-((wx - 175) / 40) ** 2) * np.clip((wy + 200) / 150, 0, 1)
        base = base * (1 - 0.13 * nose_sh[..., None]) + C('#ffffff') * ridge[..., None] * 0.06 * (1 - 0.08 * blush) + C('#ff8a8a') * blush * 0.1
        return base
    return f

def eye_scene(cv, cam, t, open_=1.0, tear=0.15, look=(0.0, 0.0), flow=0.6, lashes=True, brow=True):
    """앞에서 본 눈 + 코 옆. tear: 아래 눈꺼풀 눈물띠 두께(0..1)."""
    H, W = cv.shape[:2]
    bgx(cv, '#2a1420', '#12070c')
    up, lo = almond(open_)
    poly_w = [cam.p(*p) for p in up] + [cam.p(*p) for p in lo[::-1]]
    # 흰자
    def scl(xx, yy):
        wx = cam.cx + (xx - cam.W / 2) / cam.z
        k = np.clip((wx - (-40)) / 60, 0, 1)[..., None]; k2 = np.clip((-150 - wx) / 60, 0, 1)[..., None]
        return mixc(C('#fff7f4'), C('#ffc9c4'), k * 0.8 + k2 * 0.35)
    xs = [p[0] for p in poly_w]; ys = [p[1] for p in poly_w]
    def dsc(d, P, s): d.polygon([P(*p) for p in poly_w], fill=255)
    gshape(cv, (min(xs), min(ys), max(xs), max(ys)), dsc, None, soft=cam.s(10), height=1.2, spec=0.7, rim=0.1, colfn=scl, shin=30)
    # 눈물언덕(안쪽 구석 분홍 살)
    cx_, cy_ = cam.p(EI[0] - 16, EI[1] - 1); g_ellipse(cv, cx_, cy_, cam.s(13), cam.s(10), C('#ff9da0'), soft=cam.s(5), spec=0.8, rim=0.3)
    # 홍채·동공
    ix, iy = cam.p(IRIS[0] + look[0] * 14, IRIS[1] + look[1] * 6 + (1 - open_) * 10)
    sphere(cv, ix, iy, cam.s(IR), C('#7a4426'), 1, 0.3, 0.25, C('#c98a4f'), 0.3)
    ink = Ink(cv)
    for k in range(18):
        an = k / 18 * 2 * math.pi + 0.2; r0, r1 = cam.s(IR * 0.45), cam.s(IR * 0.93)
        ink.line([(ix + r0 * math.cos(an), iy + r0 * math.sin(an)), (ix + r1 * math.cos(an + 0.08), iy + r1 * math.sin(an + 0.08))], (0.95, 0.68, 0.38), cam.s(1.6), 0.45)
    ink.ring(ix, iy, cam.s(IR * 0.97), (0.22, 0.1, 0.05), cam.s(3), 0.8)
    ink.over(0.6)
    sphere(cv, ix, iy, cam.s(IR * 0.42 * (1 + 0.04 * math.sin(t * 2))), C('#0b0506'), 1, 0.9, 0.1)
    glow_dot(cv, ix - cam.s(14), iy - cam.s(15), cam.s(6), C('#ffffff'), 1.0)
    glow_dot(cv, ix + cam.s(12), iy + cam.s(10), cam.s(2.6), C('#ffffff'), 0.6)
    # 피부(눈 구멍 뚫린 판) — 구멍 가장자리가 둥근 눈꺼풀이 됨
    X0, Y0, X1, Y1 = -2, -2, W + 2, H + 2
    def dsk(d, P, s):
        d.rectangle([*P(X0, Y0), *P(X1, Y1)], fill=255)
        d.polygon([P(*p) for p in poly_w], fill=0)
    gshape(cv, (X0, Y0, X1, Y1), dsk, None, soft=cam.s(13), height=1.5, spec=0.32, rim=0.15, sss=0.4, colfn=skin_col(cam), shin=18)
    # 쌍꺼풀 주름 + 눈꺼풀 가장자리
    ink = Ink(cv)
    crease = [cam.p(x, y - 26 - 8 * math.sin(math.pi * clamp((x - EO[0]) / (EI[0] - EO[0])))) for x, y in up[3:-4]]
    ink.line(crease, (0.75, 0.45, 0.38), cam.s(3), 0.45)
    ink.over(cam.s(1.5))
    ink = Ink(cv)
    ink.line([cam.p(x, y - 1.5) for x, y in lo[2:-1]], (0.93, 0.55, 0.55), cam.s(3.2), 0.85)
    ink.over(0.6)
    # 눈물띠(아래 눈꺼풀 위)
    if tear > 0:
        tp = [cam.p(x, y - 2 - 2.5 * tear) for x, y in lo[3:-2]]
        rads = [cam.s(1.6 + 5.5 * tear * math.sin(math.pi * (i / (len(tp) - 1))) ** 0.6) for i in range(len(tp))]
        vtube(cv, tp, rads, TEAR, a=0.75, spec=1.0, rim=0.7, sss=0.5, shin=40)
        for j in range(6):
            q = (t * 0.25 * (0.5 + flow) + j / 6) % 1; i = int(q * (len(tp) - 1))
            glow_dot(cv, tp[i][0], tp[i][1] - rads[i] * 0.3, cam.s(2.2), C('#ffffff'), 0.55 * math.sin(q * math.pi))
    if lashes:
        ink = Ink(cv)
        for i in range(2, len(up) - 3):
            x, y = cam.p(*up[i]); s = i / len(up); L = cam.s(16 + 10 * math.sin(math.pi * s)) * (0.4 + 0.6 * open_)
            an = -math.pi / 2 - 0.9 * (0.5 - s) - 0.25
            tx, ty = x + L * math.cos(an), y + L * math.sin(an)
            ink.line([(x, y), ((x + tx) / 2 - cam.s(2), (y + ty) / 2), (tx - cam.s(4), ty + cam.s(1))], (0.12, 0.06, 0.05), cam.s(2.2), 0.9)
        for i in range(6, len(lo) - 8, 3):
            x, y = cam.p(*lo[i]); ink.line([(x, y + cam.s(2)), (x - cam.s(2), y + cam.s(8))], (0.2, 0.1, 0.08), cam.s(1.4), 0.6)
        ink.over()
    if brow:
        def by(s): return -146 - 24 * math.sin(math.pi * s ** 0.8)
        top = [cam.p(-240 + 268 * s, by(s) - 13 * (1 - 0.7 * s) ** 0.5 - 4) for s in np.linspace(0, 1, 16)]
        bot = [cam.p(-240 + 268 * s, by(s) + 10 * (1 - 0.6 * s)) for s in np.linspace(1, 0, 16)]
        g_poly(cv, top + bot, C('#4a2c22'), soft=cam.s(5), spec=0.25, rim=0.1, a=0.75)
        ink = Ink(cv); R = np.random.default_rng(16)
        for k in range(80):
            s = R.uniform(0, 1); x = -236 + 262 * s; y = by(s) + R.uniform(-9, 8) * (1 - 0.5 * s)
            an = -0.5 + 0.55 * s + R.uniform(-0.12, 0.12); L = 14 + R.uniform(-3, 5)
            p0 = cam.p(x, y); p1 = cam.p(x + L * math.cos(an), y + L * math.sin(an) * 0.5 - 3)
            ink.line([p0, p1], (0.2, 0.11, 0.08), cam.s(1.5), 0.8)
        ink.over(0.3)

def holo(cv, cam, t, gland=0.0, ducts=0.0, puncta=0.0, can=0.0, sac=0.0, duct=0.0, flow=0.0, fill=0.0, speed=1.0, n_flow=6):
    """피부 밑 눈물 길을 홀로그램처럼(반투명 관 + 흐르는 빛)."""
    if gland > 0:
        gx, gy = GLAND_C; R = np.random.default_rng(3); pts = []
        for k in range(12):
            an = k / 12 * 6.28; rr = R.uniform(0.2, 0.85)
            x, y = cam.p(gx + 36 * rr * math.cos(an), gy + 16 * rr * math.sin(an))
            pts.append((x, y, cam.s(12 + 2 * math.sin(t * 3 + k))))
        glow_at(cv, *cam.p(gx, gy), cam.s(55), GLAND * 0.4, gland * (0.6 + 0.3 * math.sin(t * 4)))
        g_blobs(cv, pts, GLAND, soft=cam.s(5), spec=0.75, rim=0.5, sss=0.4, a=0.9 * gland, rimcol=C('#ffe0ec'))
    if ducts > 0:
        for k in range(4):
            x0 = GLAND_C[0] + 10 + k * 9; p = [cam.p(x0, GLAND_C[1] + 12), cam.p(x0 + 4, GLAND_C[1] + 30)]
            tube(cv, p, cam.s(2.2), GLAND * 1.1, a=0.7 * ducts, spec=0.8)
    if can > 0 or sac > 0 or duct > 0:
        cu = resample(chaikin(CAN_U, 2), 3); cl = resample(chaikin(CAN_L, 2), 3)
        for P in (cu, cl):
            vtube(cv, [cam.p(*p) for p in P], [cam.s(5.5)] * len(P), HOLO * 0.6, a=0.45 * can, spec=0.9, rim=0.9, sss=0.2)
            vtube(cv, [cam.p(*p) for p in P], [cam.s(2.8)] * len(P), TEAR, a=0.8 * can * fill, spec=1.0, rim=0.6)
        sp = [cam.p(SAC_X, y) for y in np.linspace(SAC_TOP, SAC_BOT, 8)]
        vtube(cv, sp, [cam.s(15 * math.sin(math.pi * (0.15 + 0.7 * i / 7)) + 6) for i in range(8)], HOLO * 0.55, a=0.5 * sac, spec=0.9, rim=0.95)
        if sac * fill > 0:
            lev = SAC_BOT - (SAC_BOT - SAC_TOP) * clamp(fill)
            fp = [cam.p(SAC_X, y) for y in np.linspace(lev, SAC_BOT, 6)]
            vtube(cv, fp, [cam.s(11)] * 6, TEAR, a=0.85 * sac, spec=1.0, rim=0.5, sss=0.4)
        dp = [cam.p(*p) for p in DUCT]
        vtube(cv, dp, np.linspace(cam.s(10), cam.s(8), len(dp)), HOLO * 0.55, a=0.5 * duct, spec=0.9, rim=0.95)
        vtube(cv, dp, np.linspace(cam.s(5), cam.s(4), len(dp)), TEAR, a=0.7 * duct * fill, spec=1.0, rim=0.5)
    if puncta > 0:
        for p in (PU, PL):
            x, y = cam.p(*p); g_ellipse(cv, x, y, cam.s(6), cam.s(4.5), C('#ffb3b0'), soft=cam.s(2.5), spec=0.8, a=puncta)
            sphere(cv, x, y, cam.s(2.6), C('#3a0d16'), puncta, 0.6, 0.1)
            glow_dot(cv, x, y, cam.s(7), HOLO, 0.5 * puncta * (0.7 + 0.3 * math.sin(t * 6)))
    if flow > 0:
        paths = []
        cu = resample(chaikin(CAN_U, 2), 3); cl = resample(chaikin(CAN_L, 2), 3)
        sacp = np.array([(SAC_X - 6, -56), (SAC_X, -40), (SAC_X, SAC_BOT)])
        full_u = np.vstack([cu, sacp, DUCT]); full_l = np.vstack([cl, sacp[1:], DUCT])
        for P in (full_u, full_l):
            Pw = np.array([cam.p(*p) for p in P])
            for j in range(n_flow):
                q = (t * 0.45 * speed + j / n_flow) % 1
                p_, _ = path_at(Pw, q); glow_dot(cv, p_[0], p_[1], cam.s(4.5), TEAR2, 0.9 * flow)

# ======================================================================= 코 단면(앞에서 자른 모습)
def concha(xl, cy, w, h, sd):
    """코선반: 바깥벽에 붙어 안쪽으로 볼록 나왔다가 아래로 말린 두루마리(콩 모양)."""
    loc = [(-0.05, -0.55), (0.35, -0.62), (0.75, -0.48), (1.0, -0.08), (0.97, 0.38), (0.8, 0.66), (0.6, 0.6), (0.48, 0.38), (0.25, 0.3), (-0.05, 0.28)]
    return chaikin([(xl - sd * m * w, cy + v * h) for m, v in loc], 3, closed=True)

def nasal_section(cv, cam, t, drip=0.0, flood=0.0, mucus=0.0, both=True, duct_glow=1.0):
    bgx(cv, '#2b0d1c', '#0d0408', glow='#ff7aa0', glow_xy=(0.5, 0.42), glow_r=0.7)
    sides = (1, -1) if both else (1,)
    def air_poly(sd):
        ys = np.linspace(-226, 190, 24)
        right = [(sd * lat_x(y), y) for y in ys]
        return chaikin([(sd * 18, -232)] + right + [(sd * (lat_x(190) - 18), 214), (sd * 40, 218), (sd * 18, 196)], 2, closed=True)
    def dtis(d, P, s):
        d.rounded_rectangle([*P(*cam.p(-340, -265)), *P(*cam.p(340, 262))], int(cam.s(70) * s), fill=255)
        for sd in sides: d.polygon([P(*cam.p(*p)) for p in air_poly(sd)], fill=0)
    gshape(cv, (*cam.p(-350, -275), *cam.p(350, 272)), dtis, MUCO, soft=cam.s(18), height=1.6, spec=0.55, rim=0.4, sss=0.45)
    # 공기 길 안쪽 은은한 빛(깊이)
    for sd in sides:
        glow_at(cv, *cam.p(sd * 110, -20), cam.s(130), C('#ff6f9a') * 0.35, 0.5)
    sx0, sy0 = cam.p(0, -236); sx1, sy1 = cam.p(0, 206)
    g_rrect(cv, sx0 - cam.s(18), sy0, sx0 + cam.s(18), sy1, cam.s(16), SEPT, soft=cam.s(9), spec=0.65, rim=0.4, sss=0.4)
    for sd in sides:
        for (cy, w, h) in ((-152, 46, 28), (-50, 82, 46), (86, 112, 58)):
            xl = sd * (lat_x(cy) + 4)
            g_poly(cv, [cam.p(*p) for p in concha(xl, cy, w, h, sd)], C('#f8a69c'), soft=cam.s(13), height=1.7, spec=0.7, rim=0.45, sss=0.45, rimcol=C('#ffd6cc'))
        P = resample(chaikin([(sd * 236, -262), (sd * 238, -120), (sd * 232, 40), (sd * 222, 112), (sd * 202, 146)], 2), 5)
        dp = [cam.p(*p) for p in P]
        vtube(cv, dp, [cam.s(8)] * len(dp), HOLO * 0.5, a=0.5 * duct_glow, spec=0.9, rim=0.9)
        vtube(cv, dp, [cam.s(4)] * len(dp), TEAR, a=0.85 * duct_glow, spec=1.0, rim=0.5)
        for j in range(4):
            q = (t * 0.6 * (1 + 2 * flood) + j / 4) % 1; p_, _ = path_at(np.array(dp), q)
            glow_dot(cv, p_[0], p_[1], cam.s(3.6), TEAR2, 0.85 * duct_glow)
        ox, oy = cam.p(sd * 200, 148)
        glow_dot(cv, ox, oy, cam.s(9), HOLO, 0.55 * duct_glow * (0.7 + 0.3 * math.sin(t * 5)))
        # 아래로 떨어지는 눈물 방울(관 끝 → 바닥)
        nd = int(2 + 10 * flood)
        if drip + flood > 0:
            for j in range(nd):
                q = (t * (0.8 + 1.2 * flood) + j / nd) % 1
                x = sd * (198 - q * (12 + 20 * ((j * 37) % 5) / 5)); y = 150 + 58 * q ** 1.7
                px, py = cam.p(x, y)
                drop(cv, px, py, cam.s(6.5 + 3 * flood), TEAR, a=min(1, (1 - q) * 5) * min(1, q * 8 + 0.3), stretch=0.5)
        # 바닥에 고인 맑은 물(눈물 + 콧물)
        pool = mucus * 0.6 + flood
        if pool > 0:
            pts = []
            for k in range(8):
                x = sd * (44 + k * 20); hgt = 6 + 8 * pool + 3 * math.sin(t * 4 + k * 0.9)
                pts.append((*cam.p(x, 210 - hgt * 0.4), cam.s(16 + 2 * k * 0.3), cam.s(hgt)))
            glow_at(cv, *cam.p(sd * 120, 206), cam.s(80), TEAR * 0.4, 0.3 * pool)
            g_blobs(cv, pts, mixc(C('#eaf8ff'), TEAR, 0.35 + 0.45 * flood), soft=cam.s(5), spec=1.0, rim=0.8, sss=0.6, a=0.65 + 0.3 * min(1, pool), shin=40, amb=0.6)
            for k in range(4):
                q = (t * 0.7 + k / 4) % 1; px, py = cam.p(sd * (190 - q * 140), 206)
                glow_dot(cv, px, py, cam.s(3), C('#ffffff'), 0.7 * math.sin(q * math.pi))
        if mucus > 0:
            # 점막을 덮은 맑은 콧물 막(아래코선반 아래쪽)
            cy, w, h = 86, 112, 58
            pts = [(*cam.p(sd * (lat_x(cy) - m * w), cy + h * 0.62 + 4 * math.sin(t * 3 + m * 5)), cam.s(8 + 3 * mucus)) for m in np.linspace(0.3, 0.85, 5)]
            g_blobs(cv, pts, mixc(C('#f2fbff'), TEAR, 0.3 * flood), soft=cam.s(4), spec=1.0, rim=0.8, sss=0.6, a=0.75 * mucus, shin=40, amb=0.6)

# ======================================================================= 장면들
def bgw(cv, t, top='#3b1630', bot='#120612', glow='#ff8fb4'):
    bgx(cv, top, bot, glow=glow, glow_xy=(0.5, 0.42), glow_r=0.75)
    bokeh(cv, 61, 12, t, ['#ffd2e0', '#a8e8ff', '#fff0b0'], r=(10, 34), a=0.14, drift=(5, -8))

def tear_streams(cv, x, y, r, t, k=1.0, tilt=0.0, sq=1.0, rate=1.0):
    """아기 캐릭터 눈물 줄기(볼 따라 흐름) + 턱 끝에서 똑똑."""
    for s_ in (-1, 1):
        ex, ey = x + s_ * 0.36 * r, y + 0.2 * r * sq
        pts = [(ex + s_ * r * 0.06, ey), (ex + s_ * r * 0.12, ey + r * 0.35), (ex + s_ * r * 0.13, ey + r * 0.7), (ex + s_ * r * 0.1, ey + r * 0.92)]
        P = resample(chaikin(pts, 2), 3)
        n = len(P)
        rads = [r * 0.045 * k * (0.7 + 0.3 * math.sin(i * 0.4 - t * 10)) + 1 for i in range(n)]
        vtube(cv, P, rads, TEAR, a=0.75 * min(1, k), spec=1.0, rim=0.8, sss=0.5, shin=40)
        for j in range(3):
            q = (t * 1.2 * rate + j / 3 + (s_ > 0) * 0.17) % 1
            dx, dy = ex + s_ * r * 0.1, ey + r * 0.95 + q * r * 0.75
            drop(cv, dx, dy, r * 0.055 * k + 2, TEAR, a=min(1, (1 - q) * 3) * min(1, k), stretch=0.6)

def nose_drip(cv, x, y, r, t, k=1.0, period=1.4):
    """코끝 맑은 방울이 커졌다 똑 떨어짐(깨끗·귀엽게)."""
    ph = (t / period) % 1
    nx, ny = x, y + 0.36 * r
    if ph < 0.7:
        g = ph / 0.7; drop(cv, nx + r * 0.05, ny + r * 0.04 + r * 0.06 * g, r * (0.03 + 0.05 * g) * k + 1.5, TEAR, a=0.95, stretch=0.3)
    else:
        q = (ph - 0.7) / 0.3; drop(cv, nx + r * 0.05, ny + r * 0.1 + q * q * r * 1.2, r * 0.08 * k + 1.5, TEAR, a=1 - q * 0.5, stretch=0.9)

def crying_face_nose_drip(c):
    cv = c.cv; t = c.t; u = c.u
    bgw(cv, t, '#4a1a3a', '#160818', '#ff9ec4')
    rings(cv, 360, 370, t, C('#ff9ec4'), n=3, rate=0.8, r0=120, maxr=330, w=10, k=0.18)
    z = 1.0 + 0.16 * eback(u * 1.3); sh = 3 * math.sin(t * 37) * (1 - u * 0.5)
    cam = Cam(cv, -sh, -10 + 2 * math.sin(t * 29), z)
    x, y = cam.p(0, 62); r = cam.s(132)
    face(cv, x, y, r, t, 'cry', sq=0.96 + 0.03 * math.sin(t * 16), tilt=0.04 * math.sin(t * 9))
    tear_streams(cv, x, y, r, t, 1.15, rate=1.3)
    nose_drip(cv, x, y, r, t, 1.2, period=1.1)
    # 양옆으로 튀는 귀여운 눈물방울
    for j in range(6):
        q = (t * 1.6 + j / 6) % 1; s_ = -1 if j % 2 else 1
        px = x + s_ * (r * 0.5 + q * r * 1.1); py = y + r * 0.05 - r * 0.5 * math.sin(q * math.pi) + q * q * r * 0.4
        drop(cv, px, py, r * 0.06, TEAR, a=1 - q, stretch=0.4, ang=s_ * (0.6 + q))
    bloom(cv, 0.86, 10, 0.4); fin(cv, c.rng, 0.35)

def lacrimal_gland_drip(c):
    cv = c.cv; t = c.t; u = c.u
    cam = cam_push(cv, u, 1.55, 1.85, cx=(-150, -135), cy=(-90, -70))
    eye_scene(cv, cam, t, 1.0, 0.25, look=(-0.4, -0.2))
    holo(cv, cam, t, gland=1.0, ducts=1.0)
    # 눈물샘에서 작은 방울이 나와 눈 위로 퍼짐
    for j in range(7):
        q = (t * 0.7 + j / 7) % 1; x0 = GLAND_C[0] + 14 + (j % 4) * 9
        wx = x0 + q * 70 * (0.6 + 0.4 * (j % 3) / 2); wy = GLAND_C[1] + 32 + q * 66 - 26 * math.sin(q * math.pi) * 0.3
        px, py = cam.p(wx, wy); drop(cv, px, py, cam.s(4.2), TEAR, a=min(1, q * 6) * min(1, (1 - q) * 3), stretch=0.5, ang=-0.6)
    gx, gy = cam.p(*GLAND_C)
    pop_tag(cv, '눈물샘', gx + cam.s(10), gy - cam.s(52), u, 0.15, 32, box=(0.85, 0.22, 0.45))
    bloom(cv, 0.92, 9, 0.35); fin(cv, c.rng)

def droplet_counter(c):
    cv = c.cv; t = c.t; u = c.u
    bgx(cv, '#0f2a3e', '#050d16', glow='#3fb6ff', glow_xy=(0.5, 0.45), glow_r=0.6)
    bokeh(cv, 33, 10, t, ['#9fe6ff', '#ffffff'], r=(8, 26), a=0.12, drift=(3, -7))
    cam = cam_push(cv, u, 1.0, 1.1, cx=(10, 0), cy=(10, 0), rot=(0.02, -0.01))
    cx, cy = cam.p(-60, 40)
    # 1분 타이머 고리
    R_ = cam.s(165); ink = Ink(cv)
    ink.ring(cx, cy, R_, (0.25, 0.6, 0.85), cam.s(10), 0.35)
    sweep = (t / max(0.8, c.dur)) * 360
    ink.arc(cx, cy, R_, -90, -90 + sweep, (0.45, 0.88, 1.0), cam.s(10), 1.0)
    for k in range(12):
        an = k / 12 * 2 * math.pi; r0, r1 = R_ - cam.s(26), R_ - cam.s(16)
        ink.line([(cx + r0 * math.cos(an), cy + r0 * math.sin(an)), (cx + r1 * math.cos(an), cy + r1 * math.sin(an))], (0.7, 0.9, 1), cam.s(3), 0.7)
    ink.over(); ink = Ink(cv)
    hx, hy = cx + (R_ - cam.s(4)) * math.cos(math.radians(-90 + sweep)), cy + (R_ - cam.s(4)) * math.sin(math.radians(-90 + sweep))
    ink.ellipse(hx, hy, cam.s(9), cam.s(9), (1, 1, 1)); ink.add(3, 0.8); ink.over()
    # 작은 유리 눈금병 + 떨어지는 방울
    vx, vy0, vy1, vw = cx, cy - cam.s(30), cy + cam.s(110), cam.s(34)
    lev = 0.18 + 0.22 * u
    fy = vy1 - (vy1 - vy0) * lev
    g_rrect(cv, vx - vw * 0.86, fy, vx + vw * 0.86, vy1 - cam.s(4), cam.s(20), TEAR, soft=cam.s(6), spec=0.9, rim=0.6, a=0.85)
    g_rrect(cv, vx - vw, vy0, vx + vw, vy1, cam.s(28), C('#cfefff'), soft=cam.s(8), spec=1.0, rim=0.9, a=0.25, sss=0.1)
    ink = Ink(cv)
    for k in range(5):
        yy = vy1 - cam.s(18) - k * cam.s(24); ink.line([(vx - vw * 0.95, yy), (vx - vw * 0.45, yy)], (1, 1, 1), cam.s(2), 0.6)
    ink.over()
    per = 0.9; ph = (t / per) % 1
    if ph < 0.45:
        g = ph / 0.45; drop(cv, vx, cy - cam.s(118) + cam.s(6) * g, cam.s(6 + 8 * g), TEAR, a=1, stretch=0.4)
    else:
        q = (ph - 0.45) / 0.55; yq = cy - cam.s(106) + (fy - (cy - cam.s(106))) * q * q
        if q < 0.95: drop(cv, vx, yq, cam.s(13), TEAR, a=1, stretch=0.4 + q)
        else: ring_once(cv, vx, fy, (q - 0.95) / 0.05 * 0.5, TEAR2, maxr=cam.s(30), w=3, sq=0.3)
    ring_once(cv, vx, fy, ((t / per - 0.45) % 1) * 1.0 if ph > 0.45 else 0, TEAR2, maxr=cam.s(34), w=2.5, k=0.6, sq=0.3)
    # 위 꼭지(눈물이 맺히는 곳)
    g_ellipse(cv, vx, cy - cam.s(134), cam.s(24), cam.s(12), GLAND, soft=cam.s(6), spec=0.7)
    px, py = cam.p(170, -20)
    num_pill(cv, '1~2μL', px, py, u, 0.08, 50)
    pop_tag(cv, '1분', px, py + cam.s(78), u, 0.3, 34, box=(0.15, 0.45, 0.75))
    bloom(cv, 0.92, 9, 0.35); fin(cv, c.rng)

def eye_inner_corner_zoom(c):
    cv = c.cv; t = c.t; u = c.u
    e = eback(u, 1.2)
    cam = Cam(cv, lerp(-90, -10, e), lerp(-40, -38, e), lerp(1.25, 2.6, e))
    eye_scene(cv, cam, t, 1.0, 0.35, look=(0.3, 0), flow=1.0)
    # 눈물막 흐름(바깥 → 안쪽 구석)
    up, lo = almond(1.0, 60)
    for P, off in ((lo, -3), (up, 4)):
        for j in range(9):
            q = (t * 0.5 + j / 9) % 1; i = int(8 + q * (len(P) - 12)); x, y = P[i]
            px, py = cam.p(x, y + off); glow_dot(cv, px, py, cam.s(3.4), TEAR2, 0.85 * math.sin(q * math.pi))
    cx_, cy_ = cam.p(EI[0] - 14, EI[1])
    glow_at(cv, cx_, cy_, cam.s(36), HOLO * 0.6, 0.35 + 0.15 * math.sin(t * 5))
    pop_tag(cv, '눈 안쪽', cx_ + cam.s(10), cy_ - cam.s(70), u, 0.35, 32, box=(0.1, 0.45, 0.7))
    bloom(cv, 0.92, 9, 0.35); fin(cv, c.rng)

def punctum_drain(c):
    """아래 눈꺼풀 가장자리의 눈물점(구멍) 아주 가까이."""
    cv = c.cv; t = c.t; u = c.u; H, W = cv.shape[:2]
    bgx(cv, '#3a0f1c', '#14050a')
    e = ease(u); cam = Cam(cv, lerp(30, 20, e), lerp(150, 158, e), lerp(1.55, 1.8, e), lerp(0.04, -0.02, e))
    # 위: 젖은 눈알 표면(흰자, 반사광)
    def dsurf(d, P, s): d.ellipse([*P(*cam.p(-700, -900)), *P(*cam.p(700, 260))], fill=255)
    gshape(cv, (*cam.p(-720, -920), *cam.p(720, 280)), dsurf, None, soft=cam.s(60), height=1.2, spec=0.9, rim=0.2, shin=50, amb=0.62,
           colfn=lambda xx, yy: mixc(C('#fff4f0'), C('#ffd2cc'), np.clip((yy - 40) / 200, 0, 1)[..., None]))
    ink = Ink(cv)
    for k, (x0, y0) in enumerate(((-260, -120), (210, -150))):
        pts = [cam.p(x0 + 60 * q, y0 + 40 * math.sin(q * 3 + k) + 70 * q) for q in np.linspace(0, 1, 8)]
        ink.line(pts, (1, 0.55, 0.55), cam.s(2), 0.35)
    ink.over(0.8)
    ink = Ink(cv); ink.rrect(*cam.p(-120, -210), *cam.p(-20, -170), cam.s(18), (1, 1, 1), 0.55); ink.over(cam.s(10))
    # 아래: 눈꺼풀 가장자리(분홍 살 띠) + 앞쪽 피부
    def lidy(x): return 120 + 10 * math.sin(x * 0.004)
    def dlid(d, P, s):
        pts = [cam.p(x, lidy(x)) for x in range(-600, 601, 25)] + [cam.p(600, 700), cam.p(-600, 700)]
        d.polygon([P(*p) for p in pts], fill=255)
    gshape(cv, (*cam.p(-620, 90), *cam.p(620, 720)), dlid, None, soft=cam.s(34), height=1.6, spec=0.55, rim=0.25, sss=0.5,
           colfn=lambda xx, yy: mixc(C('#ffa9a4'), C('#f4c0a8'), np.clip((yy - cam.p(0, 230)[1]) / cam.s(120), 0, 1)[..., None]))
    ink = Ink(cv)
    for x in range(-560, 561, 34):
        if abs(x - 20) < 150: continue
        p0 = cam.p(x, 262); ink.line([p0, cam.p(x - 8, 330)], (0.15, 0.08, 0.06), cam.s(4), 0.85)
    ink.over(0.5)
    # 눈물띠(눈알과 눈꺼풀 사이)
    tp = [cam.p(x, lidy(x) - 6) for x in range(-600, 601, 40)]
    vtube(cv, tp, [cam.s(14)] * len(tp), TEAR, a=0.6, spec=1.0, rim=0.8, sss=0.5, shin=40)
    # 눈물점: 볼록 언덕 + 가운데 구멍
    px, py = cam.p(20, 152)
    g_ellipse(cv, px, py, cam.s(120), cam.s(58), C('#ffb8b0'), soft=cam.s(24), height=1.6, spec=0.75, rim=0.3, sss=0.4)
    pr = cam.s(36) * (1 + 0.05 * math.sin(t * 5))
    g_ellipse(cv, px, py, pr * 1.25, pr * 0.78, C('#ff8f8f'), soft=cam.s(6), height=1.0, spec=0.6, rim=0.2)
    g_ellipse(cv, px, py + cam.s(2), pr, pr * 0.58, C('#3c0a16'), soft=cam.s(8), height=-1.2, spec=0.2, rim=0.0)
    glow_dot(cv, px, py + cam.s(4), pr * 0.5, C('#000000'), -0.25)
    # 소용돌이치며 빨려 들어가는 눈물
    for j in range(18):
        q = (t * 0.5 + j / 18) % 1; an = j * 2.4 + q * 6.0; rr = cam.s(260) * (1 - q) ** 1.4 + pr * 0.2
        x = px + rr * math.cos(an); y = py + rr * math.sin(an) * 0.4 - cam.s(40) * (1 - q) ** 2
        r_ = cam.s(7) * (0.45 + 0.55 * (1 - q)) + 1
        drop(cv, x, y, r_, TEAR, a=min(1, q * 5) * min(1, (1 - q) * 8), stretch=0.15)
    ring_once(cv, px, py, (t * 1.2) % 1, TEAR2, maxr=cam.s(110), w=3, k=0.5, sq=0.45)
    # 크기 눈금
    ink = Ink(cv); bx0, bx1, by = px - pr, px + pr, py + cam.s(78)
    ink.line([(bx0, by), (bx1, by)], (1, 1, 1), 4); ink.line([(bx0, by - 11), (bx0, by + 11)], (1, 1, 1), 4); ink.line([(bx1, by - 11), (bx1, by + 11)], (1, 1, 1), 4)
    ink.over()
    num_pill(cv, '0.2~0.3mm', px + cam.s(10), min(H - 46, by + 62), u, 0.12, 44)
    bloom(cv, 0.92, 9, 0.35); fin(cv, c.rng)

def canaliculi_to_sac(c):
    cv = c.cv; t = c.t; u = c.u
    cam = cam_push(cv, u, 2.1, 2.35, cx=(20, 34), cy=(-58, -62))
    eye_scene(cv, cam, t, 1.0, 0.4, look=(0.5, 0))
    cv *= 0.78
    holo(cv, cam, t, puncta=1.0, can=1.0, sac=1.0, duct=0.6, flow=0.0, fill=0.2 + 0.8 * ease(u))
    cu = resample(chaikin(CAN_U, 2), 3); cl = resample(chaikin(CAN_L, 2), 3)
    for P in (cu, cl):
        Pw = np.array([cam.p(*p) for p in P])
        for j in range(4):
            q = (t * 0.8 + j / 4) % 1; p_, _ = path_at(Pw, q); glow_dot(cv, p_[0], p_[1], cam.s(3.5), TEAR2, 1.0)
    sx, sy = cam.p(SAC_X, SAC_TOP)
    pop_tag(cv, '눈물주머니', sx + cam.s(4), sy - cam.s(18), u, 0.25, 32, box=(0.1, 0.45, 0.7))
    bloom(cv, 0.9, 9, 0.4); fin(cv, c.rng)

def nasolacrimal_duct_flow(c):
    cv = c.cv; t = c.t; u = c.u
    e = ease(u)
    cam = Cam(cv, lerp(40, 70, e), lerp(-40, 120, e), lerp(1.7, 1.45, e))
    eye_scene(cv, cam, t, 1.0, 0.4, look=(0.5, 0.2))
    cv *= 0.7
    holo(cv, cam, t, puncta=0.8, can=0.8, sac=1.0, duct=1.0, flow=1.0, fill=1.0, speed=1.6, n_flow=8)
    dp = np.array([cam.p(*p) for p in DUCT])
    for j in range(5):
        q = (t * 0.9 + j / 5) % 1; p_, _ = path_at(dp, q); drop(cv, p_[0], p_[1], cam.s(4), TEAR, a=0.9, stretch=0.8)
    ex, ey = cam.p(*DUCT[-1])
    glow_at(cv, ex, ey, cam.s(30), HOLO * 0.7, 0.5)
    lx, ly = cam.p(SAC_X + 70, 90)
    pop_tag(cv, '코눈물관', lx + cam.s(20), ly, u, 0.25, 32, box=(0.1, 0.45, 0.7))
    arrow(cv, lx + cam.s(20), ly + cam.s(26), lx + cam.s(20), ly + cam.s(70), (1, 0.85, 0.2), 6, 0.9 * sstep(0.3, 0.5, u))
    bloom(cv, 0.9, 9, 0.4); fin(cv, c.rng)

def inferior_meatus_exit(c):
    cv = c.cv; t = c.t; u = c.u
    cam = cam_push(cv, u, 1.3, 1.55, cx=(120, 140), cy=(20, 80), rot=(-0.02, 0.0))
    nasal_section(cv, cam, t, drip=1.0, flood=0.0, mucus=0.3, both=False)
    ox, oy = cam.p(200, 148)
    glow_at(cv, ox, oy, cam.s(36), HOLO * 0.6, 0.5 + 0.2 * math.sin(t * 6))
    x, y = cam.p(110, 176)
    pop_tag(cv, '아래콧길', x, y, u, 0.3, 32, box=(0.1, 0.45, 0.7))
    bloom(cv, 0.92, 9, 0.35); fin(cv, c.rng)

def face_holo(cv, x, y, r, t, k=1.0, flow=1.0, speed=1.0, ndots=3):
    """캐릭터 얼굴 위 눈물길(눈 안쪽 → 코) 빛 선."""
    for s_ in (-1, 1):
        P = np.array([(x + s_ * r * 0.22, y + r * 0.1), (x + s_ * r * 0.18, y + r * 0.15), (x + s_ * r * 0.14, y + r * 0.24), (x + s_ * r * 0.1, y + r * 0.33)])
        P = resample(chaikin(P, 2), 2)
        tube(cv, P, r * 0.028, HOLO * 0.8, a=0.6 * k, spec=0.9, rim=0.9)
        for j in range(ndots):
            q = (t * 0.8 * speed + j / ndots) % 1; p_, _ = path_at(P, q); glow_dot(cv, p_[0], p_[1], r * 0.022, TEAR2, 0.7 * flow * k)

def tiny_trickle(c):
    cv = c.cv; t = c.t; u = c.u
    bgw(cv, t, '#283048', '#0c0f1c', '#8fc8ff')
    cam = cam_push(cv, u, 1.0, 1.08, cx=(60, 50), cy=(0, -10), rot=(0.03, 0.0))
    x, y = cam.p(-60, 20); r = cam.s(115); yb = y + 4 * math.sin(t * 3)
    face(cv, x, yb, r, t, 'neutral', look=(0.6 * math.sin(t * 1.5), 0))
    face_holo(cv, x, yb, r, t, 0.55, 0.5, 0.35, 1)
    # 오른쪽 확대 원: 코눈물관 속 아주 작은 방울 하나
    mx, my, mr = x + r * 1.9, y - r * 0.15, r * 0.78
    ink = Ink(cv); ink.line([(x + r * 0.15, yb + r * 0.28), (mx - mr * 0.92, my + mr * 0.3)], (0.75, 0.85, 1), 2.5, 0.6); ink.over()
    g_ellipse(cv, mx, my, mr, mr, C('#2b1a30'), soft=6, spec=0.3, rim=0.2)
    sub = [(mx - mr * 0.15, my - mr * 0.95), (mx - mr * 0.05, my - mr * 0.3), (mx + mr * 0.08, my + mr * 0.4), (mx + mr * 0.15, my + mr * 0.95)]
    P = resample(chaikin(sub, 2), 4)
    vtube(cv, P, [mr * 0.2] * len(P), HOLO * 0.55, a=0.55, spec=0.9, rim=0.9)
    ph = (t * 0.45) % 1; p_, _ = path_at(P, 0.1 + 0.8 * ph)
    drop(cv, p_[0], p_[1], mr * 0.07, TEAR, a=1.0, stretch=0.5)
    ink = Ink(cv); ink.ring(mx, my, mr, (0.85, 0.92, 1), 6); ink.over()
    g_ellipse(cv, mx - mr * 0.3, my - mr * 0.4, mr * 0.35, mr * 0.18, C('#ffffff'), soft=6, spec=0.2, a=0.18)
    pop_tag(cv, '아주 조금', mx, my - mr - 30, u, 0.3, 30, box=(0.2, 0.35, 0.6))
    bloom(cv, 0.88, 9, 0.3); fin(cv, c.rng)

def tear_flood(c):
    cv = c.cv; t = c.t; u = c.u
    bgw(cv, t, '#2c3c70', '#0c1028', '#7fc8ff')
    rings(cv, 360, 300, t, C('#9fd8ff'), n=3, rate=1.2, r0=150, maxr=360, w=12, k=0.18)
    z = 1.0 + 0.12 * eback(u * 1.4); sh = 4 * math.sin(t * 41)
    cam = Cam(cv, sh, 40, z, 0.04)
    x, y = cam.p(0, 40); r = cam.s(160)
    # 분수 줄기(눈 바깥으로 뿜어져 나와 떨어짐)
    for s_ in (-1, 1):
        ex, ey = x + s_ * 0.5 * r, y + 0.06 * r
        pts = []
        for q in np.linspace(0, 1, 22):
            wob = 0.03 * r * math.sin(q * 9 - t * 14)
            pts.append((ex + s_ * q * r * 0.95, ey - r * 0.32 * math.sin(q * math.pi * 0.7) + q * q * r * 1.1 + wob))
        rads = [r * (0.055 + 0.03 * q) for q in np.linspace(0, 1, 22)]
        vtube(cv, pts, rads, TEAR, a=0.8, spec=1.0, rim=0.8, sss=0.5, shin=40)
        for j in range(4):
            q = (t * 1.5 + j / 4) % 1; i = int(q * 21)
            glow_dot(cv, pts[i][0], pts[i][1] - rads[i] * 0.4, r * 0.025, C('#ffffff'), 0.9)
        for j in range(6):
            q = (t * 1.7 + j / 6 + (s_ > 0) * 0.3) % 1
            px = pts[-1][0] + s_ * r * 0.1 * ((j % 3) - 1) + s_ * q * r * 0.15; py = pts[-1][1] + q * q * r * 0.6
            drop(cv, px, py, r * 0.05, TEAR, a=1 - q, stretch=0.6)
    face(cv, x, y, r, t, 'cry', sq=0.95 + 0.04 * math.sin(t * 20), tilt=-0.04)
    tear_streams(cv, x, y, r, t, 1.3, rate=1.8)
    nose_drip(cv, x, y, r, t, 1.4, period=0.8)
    bloom(cv, 0.88, 10, 0.4); fin(cv, c.rng, 0.35)

def tear_film_fill(c):
    cv = c.cv; t = c.t; u = c.u
    cam = cam_push(cv, u, 1.5, 1.7, cx=(-80, -70), cy=(-20, -10))
    lev = 0.25 + 0.75 * ease(u * 1.2)
    eye_scene(cv, cam, t, 1.0, lev * 1.3, look=(0, 0.3), flow=1.0)
    # 반짝이는 물기(가득 찬 눈)
    up, lo = almond(1.0, 40)
    for i in range(5, 36, 5):
        x, y = cam.p(lo[i][0], lo[i][1] - 6 - 6 * lev)
        glow_dot(cv, x, y, cam.s(3), C('#ffffff'), 0.5 * lev * (0.6 + 0.4 * math.sin(t * 4 + i)))
    # 오른쪽 계량 막대 3~10μL
    gx, gy0, gy1, gw = 600, 120, 420, 26
    g_rrect(cv, gx - gw, gy0, gx + gw, gy1, gw, C('#d6f3ff'), soft=7, spec=1.0, rim=0.9, a=0.3, sss=0.1)
    fy = gy1 - (gy1 - gy0) * lev
    if gy1 - fy > 8: g_rrect(cv, gx - gw * 0.8, fy, gx + gw * 0.8, gy1 - 4, gw * 0.8, TEAR, soft=6, spec=0.9, rim=0.6)
    ink = Ink(cv); my = gy0 + 8
    ink.line([(gx - gw - 12, my), (gx + gw + 12, my)], (1, 0.35, 0.3), 4, 0.9); ink.over()
    num_pill(cv, '3~10μL', 470, 70, u, 0.15, 44)
    pop_tag(cv, '가득', gx, gy0 - 26, u, 0.55, 28, box=(0.8, 0.2, 0.25))
    bloom(cv, 0.92, 9, 0.35); fin(cv, c.rng)

def tears_overflow_cheek(c):
    cv = c.cv; t = c.t; u = c.u
    e = ease(u)
    cam = Cam(cv, lerp(-110, -100, e), lerp(-10, 80, e), lerp(1.55, 1.4, e), lerp(0.0, 0.03, e))
    eye_scene(cv, cam, t, 0.92, 1.5, look=(0, 0.4), flow=1.0)
    # 아래 눈꺼풀 넘어 뺨으로 흐르는 눈물 줄기
    up, lo = almond(1.0, 40)
    for (i, ph) in ((19, 0.0), (27, 0.45)):
        x0, y0 = lo[i]
        L = 260 * clamp(e * 1.3 + 0.2 - ph * 0.4)
        pts = [(x0, y0 - 2), (x0 - 3, y0 + 20), (x0 - 10, y0 + L * 0.5), (x0 - 6, y0 + L)]
        if L > 20:
            P = resample(chaikin(pts, 2), 3); Pw = [cam.p(*p) for p in P]
            vtube(cv, Pw, [cam.s(5.5 + 1.5 * math.sin(k * 0.3 - t * 8)) for k in range(len(Pw))], TEAR, a=0.7, spec=1.0, rim=0.8, sss=0.5, shin=40)
            hx, hy = Pw[-1]; drop(cv, hx, hy, cam.s(10), TEAR, a=0.95, stretch=0.7)
        for j in range(2):
            q = (t * 0.9 + j / 2 + ph) % 1; px, py = cam.p(x0 - 4, y0 + q * L)
            glow_dot(cv, px, py, cam.s(3.5), C('#ffffff'), 0.7)
    x, y = cam.p(-150, 150)
    pop_tag(cv, '뺨으로', x, y, u, 0.3, 32, box=(0.1, 0.45, 0.7))
    bloom(cv, 0.92, 9, 0.35); fin(cv, c.rng)

def nose_flood_mix(c):
    cv = c.cv; t = c.t; u = c.u
    cam = cam_push(cv, u, 0.98, 1.12, cx=(0, 0), cy=(30, 60))
    nasal_section(cv, cam, t, drip=0.0, flood=1.0, mucus=1.0, both=True)
    # 바닥에 고인 맑은 물(눈물+콧물)이 출렁
    for sd in (1, -1):
        for j in range(5):
            x = sd * (60 + j * 34); px, py = cam.p(x, 212 + 4 * math.sin(t * 6 + j))
            glow_dot(cv, px, py, cam.s(4), C('#ffffff'), 0.5)
    x, y = cam.p(0, 248)
    pop_tag(cv, '콧물', x, y - cam.s(4), u, 0.35, 34, box=(0.1, 0.45, 0.7))
    bloom(cv, 0.92, 9, 0.35); fin(cv, c.rng)

def cry_nose_reveal(c):
    cv = c.cv; t = c.t; u = c.u
    bgw(cv, t, '#3a1a48', '#120818', '#c89cff')
    e = ease(u)
    cam = Cam(cv, 0, lerp(40, 10, e), lerp(1.3, 1.0, eback(u, 1.0)))
    x, y = cam.p(0, 30); r = cam.s(130)
    face(cv, x, y, r, t, 'cry', sq=0.97 + 0.02 * math.sin(t * 14))
    tear_streams(cv, x, y, r, t, 0.9, rate=1.0)
    face_holo(cv, x, y, r, t, 1.0, 1.0, 1.6, 3)
    nose_drip(cv, x, y, r, t, 1.2, period=1.0)
    pop_tag(cv, '눈물 → 콧물', x, y - r * 1.25, u, 0.4, 32, box=(0.1, 0.45, 0.7))
    bloom(cv, 0.9, 10, 0.35); fin(cv, c.rng, 0.35)

def end(c):
    cv = c.cv; t = c.T if c.end else c.t
    bgx(cv, '#7d3f68', '#241026', glow='#ffa8cc', glow_xy=(0.5, 0.3), glow_r=0.6)
    bokeh(cv, 81, 14, t, ['#ffffff', '#bff0ff', '#ffe6a0'], r=(8, 26), a=0.22, drift=(4, -10))
    ph = (t * 1.8) % 1; hop = abs(math.sin(math.pi * ph)); land = math.exp(-(min(ph, 1 - ph) / 0.07) ** 2)
    sq = 1 - 0.1 * land + 0.04 * hop
    x, y, r = 360, 178 - 26 * hop, 100
    wave = math.sin(t * 7)
    hands = chibi_body(cv, x, y, r, t, C('#6fc3ff'), arm_l=(0.1, 0.2), arm_r=(-0.1 * wave, -0.95 - 0.15 * wave))
    face(cv, x, y, r, t, 'happy', sq=sq, a_mouth=hop)
    hx, hy = hands[1]
    tissue = [(hx - 22, hy - 44), (hx + 20, hy - 56 + 6 * wave), (hx + 34, hy - 14), (hx + 22, hy + 2), (hx - 18, hy - 4)]
    g_poly(cv, chaikin(tissue, 2, closed=True), C('#ffffff'), soft=8, spec=0.4, rim=0.2, sss=0.4)
    sphere(cv, hx, hy, r * 0.17, SKIN2, 1, 0.5, 0.4, C('#ffffff'), 0.3)
    drop(cv, x - r * 0.42, y + r * 0.35 * sq, 7, TEAR, a=0.9 * (0.6 + 0.4 * math.sin(t * 3)), stretch=0.4)
    sparkles(cv, x, y + 20, t, 8, 190, 120, 15)
    bloom(cv, 0.9, 10, 0.3); fin(cv, c.rng)

def lat_x(y):
    return 112 + 92 * clamp((y + 230) / 320)

SHOTS = {'crying_face_nose_drip': crying_face_nose_drip, 'lacrimal_gland_drip': lacrimal_gland_drip, 'droplet_counter': droplet_counter,
         'eye_inner_corner_zoom': eye_inner_corner_zoom, 'punctum_drain': punctum_drain, 'canaliculi_to_sac': canaliculi_to_sac,
         'nasolacrimal_duct_flow': nasolacrimal_duct_flow, 'inferior_meatus_exit': inferior_meatus_exit, 'tiny_trickle': tiny_trickle,
         'tear_flood': tear_flood, 'tear_film_fill': tear_film_fill, 'tears_overflow_cheek': tears_overflow_cheek,
         'nose_flood_mix': nose_flood_mix, 'cry_nose_reveal': cry_nose_reveal, 'end': end}
