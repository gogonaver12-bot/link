"""#4 위산에 위가 녹지 않는 진짜 이유 — 장면 모듈.
장면: 금속 부식(훅) · 위 단면 · pH 측정기 · 레몬즙 비교 · 위벽 단면(점액층·중탄산염·세포 손상·세포 교체) · 달력 · 빛나는 위 · 끝 캐릭터.
모든 그림은 코드로 그림(사진·외부 이미지 없음)."""
import math, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from bsx import *

ACID = C('#b6ff3c'); ACID_D = C('#2f7d14'); MUC = C('#bfe9ff'); CELL = C('#f08f86'); NUC = C('#7a3a8c')
TISS_T, TISS_B = '#b8434a', '#4a0f1c'; BIC = C('#4fc3ff'); HION = C('#d8ff3a')

# ---------------- 공통 도우미 ----------------
def _F(size): return ImageFont.truetype(FONT, int(size))

def layer_img(cv): return Image.new('RGBA', (cv.shape[1], cv.shape[0]), (0, 0, 0, 0))

def comp(cv, im, blur_r=0, a=1.0):
    if blur_r: im = im.filter(ImageFilter.GaussianBlur(blur_r))
    arr = np.asarray(im).astype(np.float32) / 255
    m = arr[..., 3:4] * a; cv[:] = cv * (1 - m) + arr[..., :3] * m

def col8(c, a=1.0): return tuple(int(max(0, min(1, v)) * 255) for v in c) + (int(255 * a),)

def text(cv, s, x, y, size, col=(1, 1, 1), anchor='mm', stroke=0, scol=(0, 0, 0), a=1.0):
    im = layer_img(cv); d = ImageDraw.Draw(im)
    d.text((x, y), s, font=_F(size), fill=col8(col, a), anchor=anchor, stroke_width=stroke, stroke_fill=col8(scol, a))
    comp(cv, im)

def add_glow(cv, x, y, r, col, k):
    glow_dot(cv, x, y, r, np.asarray(col, np.float32), k)

def bokeh(cv, seed, n, t, col, a=0.18, r=(6, 18)):
    H, W = cv.shape[:2]; R = np.random.default_rng(seed)
    for i in range(n):
        x = (R.uniform(0, W) + t * R.uniform(-12, 12)) % W; y = (R.uniform(0, H) + t * R.uniform(-8, -2)) % H
        add_glow(cv, x, y, R.uniform(*r), col, a * (0.6 + 0.4 * math.sin(t * 2 + i)))

# ---------------- 부드럽게 하기 ----------------
def fblur(a, r):
    r = max(1, int(r))
    for _ in range(3):
        p = np.pad(a, ((r + 1, r), (0, 0)), mode='edge'); c = np.cumsum(p, axis=0); a = (c[2 * r + 1:] - c[:-2 * r - 1]) / (2 * r + 1)
        p = np.pad(a, ((0, 0), (r + 1, r)), mode='edge'); c = np.cumsum(p, axis=1); a = (c[:, 2 * r + 1:] - c[:, :-2 * r - 1]) / (2 * r + 1)
    return a

def spline_closed(pts, n=10):
    P = np.asarray(pts, np.float32); N = len(P); out = []
    for i in range(N):
        p0, p1, p2, p3 = P[(i - 1) % N], P[i], P[(i + 1) % N], P[(i + 2) % N]
        for s in np.linspace(0, 1, n, endpoint=False):
            s2, s3 = s * s, s * s * s
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * s + (2 * p0 - 5 * p1 + 4 * p2 - p3) * s2 + (-p0 + 3 * p1 - 3 * p2 + p3) * s3))
    return np.array(out)

def mask_poly(cv, pts, ss=2):
    H, W = cv.shape[:2]; im = Image.new('L', (W * ss, H * ss), 0)
    ImageDraw.Draw(im).polygon([(x * ss, y * ss) for x, y in pts], fill=255)
    return np.asarray(im.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255

# ---------------- 위(장기) ----------------
# 해부학 정면(환자의 왼쪽 = 화면 오른쪽): 식도→들문, 위저부는 오른쪽 위로 불룩, 큰굽이는 오른쪽·아래, 작은굽이는 안쪽 오목, 유문은 왼쪽.
ST_OUT = [(20, -150), (52, -196), (108, -198), (150, -156), (168, -84), (164, -4), (144, 72), (100, 130), (34, 158), (-38, 156),
          (-98, 138), (-146, 108), (-176, 74), (-186, 52), (-178, 30), (-134, 36), (-82, 46), (-36, 28), (-8, -26), (-8, -96), (-18, -150)]

def stomach_outline(t, peri=1.0):
    out = []
    for i, (x, y) in enumerate(ST_OUT):
        dx, dy = x - 10, y - 10; r = math.hypot(dx, dy) + 1e-6
        w = 0.0
        if 2 <= i <= 14: w = 6 * peri * math.sin(t * 4.0 - i * 0.75)          # 큰굽이 쪽 꿈틀(연동)
        out.append((x + dx / r * w, y + dy / r * w))
    return out

def stomach_tubes(cv, cam, t, col=C('#e58a84'), a=1.0):
    eso = bez(cam.p(-6, -320), cam.p(-2, -230), cam.p(2, -140), 16)
    tube(cv, eso, cam.s(22), col * 0.9, a=a, spec=0.5, rim=0.45)
    duo = bez(cam.p(-178, 52), cam.p(-226, 40), cam.p(-246, 120), 18, p3=cam.p(-218, 210))
    tube(cv, duo, cam.s(19), col * 0.92, a=a, spec=0.5, rim=0.45, r1=cam.s(17))

def stomach_geom(cv, cam, t, peri=1.0, xf=None):
    ol = stomach_outline(t, peri)
    if xf: ol = [xf(x, y) for x, y in ol]
    sp = spline_closed([cam.p(x, y) for x, y in ol], 8)
    H, W = cv.shape[:2]; R = cam.s(44)
    x0, y0 = max(0, int(sp[:, 0].min() - 4)), max(0, int(sp[:, 1].min() - 4)); x1, y1 = min(W, int(sp[:, 0].max() + 5)), min(H, int(sp[:, 1].max() + 5))
    if x1 <= x0 or y1 <= y0: return None
    m = mask_poly(cv, sp)[y0:y1, x0:x1]
    h = fblur(m, R / 2.2)
    gy, gx = np.gradient(h); k = R * 1.7
    n = np.stack([-gx * k, -gy * k, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    return (x0, y0, x1, y1), m, h, n, xx, yy, ol

def stomach_vessels(cv, cam, t, ol, a=0.85):
    # 큰굽이를 따라가는 혈관(위그물막 동맥 느낌) + 짧은 가지
    pts = [ol[i] for i in range(3, 13)]
    cx, cy = 10, 10
    inner = []
    for x, y in pts:
        dx, dy = x - cx, y - cy; r = math.hypot(dx, dy); inner.append((x - dx / r * 16, y - dy / r * 16))
    sp = [cam.p(*p) for p in inner]
    tube(cv, sp, cam.s(3.6), C('#b3222e'), a=a, spec=0.7, rim=0.3)
    for j in range(1, len(inner) - 1):
        x, y = inner[j]; dx, dy = cx - x, cy - y; r = math.hypot(dx, dy); dx, dy = dx / r, dy / r
        p2 = (x + dx * 42 - dy * 10 * (1 if j % 2 else -1), y + dy * 42 + dx * 10 * (1 if j % 2 else -1))
        tube(cv, bez(cam.p(x, y), cam.p(x + dx * 20, y + dy * 20), cam.p(*p2), 8), cam.s(2.2), C('#a61f2b'), a=a * 0.8, spec=0.6, r1=cam.s(1.0))
    pulse_along(cv, sp, t * 0.6, C('#ff7070'), cam.s(4.5), n=2, spacing=0.5)

def stomach_section(cv, cam, t, acid_lvl=0.0, slosh=1.0, peri=1.0, mucus=1.0, glow_rim=0.0):
    """관상면으로 자른 위: 두툼한 분홍 벽 + 안쪽 위주름 + 점액 띠 + 아래 고인 위산."""
    stomach_tubes(cv, cam, t)
    g = stomach_geom(cv, cam, t, peri)
    if g is None: return
    (x0, y0, x1, y1), m, h, n, xx, yy, ol = g
    fold = 0.05 * np.sin(xx * 0.16 / cam.z + np.sin(yy * 0.05 / cam.z) * 2.0) + 0.025 * np.sin(yy * 0.23 / cam.z + xx * 0.04 / cam.z)
    thr = 0.87 + fold * 0.5
    cav = np.clip((h - thr) * 30, 0, 1)
    wall = shade(n, CELL * 0.95, 0.55, 24, 0.33, 0.5, C('#ffb6a8'), 0.3)
    wall = wall * (0.85 + 0.15 * np.clip((thr - h) / 0.3, 0, 1))[..., None]
    # 속: 어두운 붉은 공간 + 위산
    rel = np.clip((yy - y0) / max(1, y1 - y0), 0, 1)[..., None]
    inner = C('#40141f') * (1 - rel) + C('#1c070d') * rel
    cx = cam.p(0, 0)[0]
    lvl = cam.p(0, 70 - 80 * acid_lvl)[1] + cam.s(7) * slosh * np.sin((xx - cx) * 0.035 / cam.z + t * 3.2) + (xx - cx) * 0.05 * slosh * math.sin(t * 1.7)
    in_acid = np.clip((yy - lvl) * 0.7, 0, 1)[..., None]
    depth = np.clip((yy - lvl) / cam.s(110), 0, 1)[..., None]
    caus = 0.10 * (np.sin(xx * 0.07 + t * 2.4 + np.sin(yy * 0.05 + t)) * np.sin(yy * 0.06 - t * 1.6)) ** 2
    acid_col = ACID * (1 - depth) * 0.9 + ACID_D * depth + C('#eaffa0') * caus[..., None]
    inner = inner * (1 - in_acid) + acid_col * in_acid
    inner += C('#f0ffc0') * np.exp(-((yy - lvl) / 2.0) ** 2)[..., None] * 0.8
    # 점액 띠: 벽 안쪽 가장자리
    band = np.clip(1 - np.abs(h - (thr - 0.035)) / 0.035, 0, 1) * mucus
    out = wall * (1 - cav[..., None]) + inner * cav[..., None]
    out = out * (1 - band[..., None] * 0.7) + (MUC * 1.05 + C('#7fe0ff') * glow_rim * 0.5) * band[..., None] * 0.7
    mm = m[..., None]; cv[y0:y1, x0:x1] = cv[y0:y1, x0:x1] * (1 - mm) + out * mm
    # 위산 속 거품
    R = np.random.default_rng(5)
    for i in range(18):
        bx = R.uniform(-150, 140); ph = R.uniform(0, 1); sp_ = R.uniform(0.4, 0.9)
        k = (t * sp_ + ph) % 1.0; by = lerp(150, 70 - 80 * acid_lvl, k)
        px, py = cam.p(bx + 5 * math.sin(t * 3 + i), by)
        ix, iy = int(px) - x0, int(py) - y0
        if 0 <= iy < cav.shape[0] and 0 <= ix < cav.shape[1] and cav[iy, ix] > 0.5 and py > lvl[iy, ix] + 3:
            sphere(cv, px, py, cam.s(R.uniform(2, 4.2)), C('#f0ffd0'), 0.6, 0.9, 0.5)

def stomach_solid(cv, cam, t, peri=1.0, wave=None, xf=None, vessels=True):
    """겉에서 본 반짝이는 위. wave: 0..1 새 세포 빛 물결(왼→오), 지나간 곳은 생생한 분홍."""
    stomach_tubes(cv, cam, t)
    g = stomach_geom(cv, cam, t, peri, xf)
    if g is None: return None
    (x0, y0, x1, y1), m, h, n, xx, yy, ol = g
    k = 0.30 / cam.z
    cellpat = np.abs(np.sin(xx * k + np.sin(yy * k * 0.5)) * np.sin(yy * k)) ** 0.5
    base = CELL * (0.9 + 0.1 * cellpat[..., None])
    if wave is not None:
        wx = cam.p(lerp(-240, 230, wave), 0)[0] + (yy - y0) * 0.25
        front = np.clip((wx - xx) / cam.s(26), 0, 1)[..., None]
        dull = C('#a98582'); fresh_c = C('#ff8b86')
        base = dull * (0.85 + 0.15 * cellpat[..., None]) * (1 - front) + fresh_c * (0.85 + 0.2 * cellpat[..., None]) * front
        edge = np.exp(-((xx - wx) / cam.s(14)) ** 2)[..., None]
        base = base + C('#fff0b0') * edge * 0.8 * (0.5 + 0.5 * cellpat[..., None])
    c = shade(n, base, 0.65, 26, 0.32, 0.55, C('#ffc2b4'), 0.35)
    mm = m[..., None]; cv[y0:y1, x0:x1] = cv[y0:y1, x0:x1] * (1 - mm) + c * mm
    if vessels: stomach_vessels(cv, cam, t, ol, 0.8)
    return ol

# ---------------- 위벽 단면 ----------------
PIT_SP, PIT_W, PIT_D, CORNER = 400.0, 70.0, 250.0, 78.0
CL, CS = 62.0, 23.0            # 세포 길이·간격(월드)

def half_profile():
    """왼쪽 반쪽: 탈락점(x=-200, y=0) → 깔때기 입구 → 구멍 벽 → 바닥 가운데(x=0, y=D)."""
    hw = PIT_W / 2; pts = []
    for x in np.arange(-PIT_SP / 2, -hw - CORNER, 5.0): pts.append((x, 0.0))
    for a in np.linspace(0, math.pi / 2, 14):
        pts.append((-hw - CORNER + math.sin(a) * CORNER, CORNER - math.cos(a) * CORNER))
    for y in np.arange(CORNER + 5, PIT_D - hw, 5.0): pts.append((-hw, y))
    for a in np.linspace(math.pi, math.pi * 1.5, 10)[1:]:
        pts.append((math.cos(a) * hw, PIT_D - hw - math.sin(a) * hw))
    p = np.array(pts, np.float32); seg = np.hypot(*np.diff(p, axis=0).T); s = np.concatenate([[0], np.cumsum(seg)])
    return p, s

HP, HS = half_profile()
NECK_S = float(np.interp(CORNER + (PIT_D - CORNER) * 0.35, HP[:, 1], HS))     # 줄기세포 자리(구멍 목)

def hp_at(s):
    s = min(max(s, 0), HS[-1]); i = int(np.clip(np.searchsorted(HS, s) - 1, 0, len(HS) - 2))
    f = (s - HS[i]) / max(1e-6, HS[i + 1] - HS[i]); p = HP[i] + (HP[i + 1] - HP[i]) * f
    tv = HP[i + 1] - HP[i]; tv = tv / (np.linalg.norm(tv) + 1e-6); n = np.array([-tv[1], tv[0]])
    return p, n

def surface_path(pits):
    path = []
    for cx in pits:
        L = HP + np.array([cx, 0]); R = (HP * np.array([-1, 1]) + np.array([cx, 0]))[::-1]
        path += [tuple(q) for q in L] + [tuple(q) for q in R]
    return path

def _w(cx, side, p): return (cx + side * p[0], p[1])

def cell_quads(pits, t, flow, damage):
    """세포 목록: (q 네 점, 위쪽 q, 핵 중심·축, 색, 알파, 손상, 새것 정도, 탈락)."""
    out = []
    for cx in pits:
        for side in (-1, 1):
            spans = []
            ph = (t * flow / CS) % 1.0 if flow else 0.0
            k = 0
            while True:     # 목 위쪽: 목 → 표면 쪽으로 밀려 올라감
                sa = NECK_S - (k + ph) * CS; sb = min(NECK_S, sa + CS)
                if sb < -CS * 1.2: break
                spans.append((sa, sb, k + ph, 'up')); k += 1
            s = NECK_S
            while s < HS[-1] - 2:
                spans.append((s, min(HS[-1], s + CS), -1, 'down')); s += CS
            for sa, sb, age_k, kind in spans:
                shed = 0.0; lift = 0.0; L = CL
                if sa < 0:
                    if not flow: sa2, sb2 = 0.0, sb
                    elif sb > 0.35 * CS: sa2, sb2 = 0.0, sb; lift = (1 - sb / CS) * L * 0.9      # 이웃에 밀려 위로 솟음
                    else: shed = float(np.clip((0.35 * CS - sb) / (1.4 * CS), 0, 1)); sa2, sb2 = 0.0, 0.5 * CS; lift = 0.6 * L
                else: sa2, sb2 = sa, sb
                if sb2 - sa2 < 0.5: continue
                pa, na = hp_at(sa2); pb, nb = hp_at(sb2)
                dmg = 0.0
                if damage is not None and kind == 'up':
                    pm, _ = hp_at((sa2 + sb2) / 2); dmg = damage(cx + side * pm[0], pm[1])
                q = [pa - na * lift, pb - nb * lift, pb + nb * L, pa + na * L]
                qa = [q[0], q[1], pb + nb * (L * 0.3 - lift * 0.7), pa + na * (L * 0.3 - lift * 0.7)]
                newness = 0.0
                if flow and kind == 'up': newness = np.clip(1 - age_k / 2.0, 0, 1)
                ageing = np.clip(age_k / ((NECK_S) / CS + 1), 0, 1) if (flow and kind == 'up') else 0.4
                cen = (pa + pb) / 2; nn = (na + nb) / 2; nn = nn / (np.linalg.norm(nn) + 1e-6)
                if shed > 0:   # 떨어져 나가 내강으로 떠오름
                    c0 = (pa + pb) / 2 + nn * (L - lift) / 2
                    off = np.array([side * -shed * 22, -shed * 90])
                    ang = side * shed * 1.4; ca, sa_ = math.cos(ang), math.sin(ang)
                    def rot(p, c0=c0, off=off, ca=ca, sa_=sa_):
                        d = (p - c0) * (1 - 0.25 * shed); return c0 + off + np.array([d[0] * ca - d[1] * sa_, d[0] * sa_ + d[1] * ca])
                    q = [rot(p) for p in q]; qa = [rot(p) for p in qa]; cen = rot(cen); nn = np.array([nn[0] * ca - nn[1] * sa_, nn[0] * sa_ + nn[1] * ca])
                    pa = rot(pa)
                out.append(dict(q=[_w(cx, side, p) for p in q], qa=[_w(cx, side, p) for p in qa],
                                nuc=_w(cx, side, cen + nn * L * 0.68), ax=(side * nn[0], nn[1]),
                                dmg=dmg, new=newness, age=ageing, shed=shed, kind=kind))
    return out

def draw_epithelium(cv, cam, cells, t, renew_glow=0.0, ss=2):
    H, W = cv.shape[:2]
    im = Image.new('RGBA', (W * ss, H * ss), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    hl = Image.new('RGBA', (W * ss, H * ss), (0, 0, 0, 0)); dh = ImageDraw.Draw(hl)
    glows = []
    for cdef in cells:
        sq = [cam.p(*p) for p in cdef['q']]
        xs = [p[0] for p in sq]; ys = [p[1] for p in sq]
        if max(xs) < -20 or min(xs) > W + 20 or max(ys) < -20 or min(ys) > H + 20: continue
        dmg, new, age, shed = cdef['dmg'], cdef['new'], cdef['age'], cdef['shed']
        body = C('#f39a90') * (1 - age) * 1.02 + C('#d97c76') * age
        if new: body = body * (1 - new) + C('#ffc2b2') * new
        body = body * (1 - dmg) + C('#6e3a2a') * dmg
        if shed: body = body * (1 - 0.5 * shed) + C('#8a5a50') * 0.5 * shed
        a = 1.0 - shed
        ap = C('#ffe9ec') * (1 - dmg) + C('#8a5a40') * dmg
        S = lambda pts: [(x * ss, y * ss) for x, y in pts]
        d.polygon(S(sq), fill=col8(body, a), outline=col8(body * 0.5, a), width=max(1, int(ss * cam.z * 0.9)))
        d.polygon(S([cam.p(*p) for p in cdef['qa']]), fill=col8(ap, a * 0.85))
        # 볼록 광택(왼쪽 위 빛)
        cxm = sum(xs) / 4; cym = sum(ys) / 4
        sh = [(cxm + (x - cxm) * 0.55 - 2 * cam.z, cym + (y - cym) * 0.8 - 2 * cam.z) for x, y in sq]
        dh.polygon(S(sh), fill=(255, 255, 255, int(60 * a)))
        # 핵(긴 타원)
        nx_, ny_ = cam.p(*cdef['nuc']); ax, ay = cdef['ax']; bx, by = -ay, ax
        ra, rb = cam.s(CL * 0.16), cam.s(CS * 0.28)
        ell = [(nx_ + ax * ra * math.cos(th) + bx * rb * math.sin(th), ny_ + ay * ra * math.cos(th) + by * rb * math.sin(th)) for th in np.linspace(0, 6.283, 14)]
        ncol = NUC * (1 - 0.5 * dmg) + C('#3a2a30') * 0.5 * dmg
        d.polygon(S(ell), fill=col8(ncol, a))
        dh.ellipse([(nx_ - rb * 0.6 - 1) * ss, (ny_ - rb * 0.6 - 1) * ss, (nx_ - 1) * ss, (ny_ - 1) * ss], fill=(255, 220, 255, int(110 * a)))
        if dmg > 0.45:
            m0 = ((sq[0][0] + sq[1][0]) / 2, (sq[0][1] + sq[1][1]) / 2); m1 = ((sq[2][0] + sq[3][0]) / 2, (sq[2][1] + sq[3][1]) / 2)
            pts = [(m0[0] + (m1[0] - m0[0]) * f + (2.5 * cam.z if j % 2 else -2.5 * cam.z), m0[1] + (m1[1] - m0[1]) * f) for j, f in enumerate([0.05, 0.2, 0.35, 0.5])]
            d.line(S(pts), fill=col8(C('#140806'), min(1, (dmg - 0.45) * 2.5)), width=max(1, int(ss * cam.z * 1.2)))
        if new and renew_glow: glows.append((cam.p(*cdef['nuc']), new))
    im = im.resize((W, H), Image.LANCZOS); hl = hl.resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.6 * cam.z))
    comp(cv, im); comp(cv, hl)
    for (x, y), k in glows: add_glow(cv, x, y, cam.s(10), C('#7dffd8'), 0.3 * k * renew_glow)

def wall_section(cv, cam, t, pits=(-400, 0, 400), mucus=1.0, flow=0.0, damage=None, acid=1.0, renew_glow=0.0,
                 ph_grad=False, secrete=0.0):
    H, W = cv.shape[:2]
    bg(cv, '#2c4210', '#0c1406', glow='#7aa818', glow_xy=(0.5, 0.0), glow_r=0.9)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    path = surface_path(pits); sp = [cam.p(x, y) for x, y in path]
    # 고유판 조직
    mask = mask_poly(cv, sp + [(sp[-1][0], H + 600), (sp[0][0], H + 600)], ss=1)
    y_surf = cam.p(0, 0)[1]
    rel = np.clip((yy - y_surf) / cam.s(380), 0, 1)[..., None]
    tiss = C('#c0525a') * (1 - rel) + C('#4a0f1c') * rel
    tiss = tiss * (0.92 + 0.08 * np.sin(xx * 0.045 / cam.z + np.sin(yy * 0.03 / cam.z) * 2 + t * 0.6))[..., None]
    cv[:] = cv * (1 - mask[..., None]) + tiss * mask[..., None]
    # 모세혈관 고리(구멍 사이 조직) + 흐르는 적혈구
    for cx in list(pits) + [pits[0] - PIT_SP]:
        m_ = cx + PIT_SP / 2
        for j, dx in enumerate((-1, 1)):
            loop = bez(cam.p(m_ - 34, 420), cam.p(m_ - 40, 120), cam.p(m_ + 40, 120), 22, p3=cam.p(m_ + 34, 420))
            tube(cv, loop, cam.s(6.5), C('#b8202f'), a=0.9, spec=0.6, rim=0.3)
            pulse_along(cv, loop, (t * 0.45 + cx * 0.001) % 1, C('#ff4a4a'), cam.s(5), n=3, spacing=0.33)
            break
    # 원주상피 세포
    cells = cell_quads(pits, t, flow, damage)
    draw_epithelium(cv, cam, cells, t, renew_glow)
    # 기저막(세포 아래 선)
    # 점액층: 표면 + 깔때기·구멍까지 채우는 젤
    if mucus > 0:
        thick = 72 * mucus
        xw = np.linspace(path[0][0], path[-1][0], 120)
        top = [cam.p(x, -thick - 5 * math.sin(x * 0.02 + t * 1.5) - 3 * math.sin(x * 0.05 - t)) for x in xw]
        gel = mask_poly(cv, top + sp[::-1], ss=1)
        ytop = cam.p(0, -thick)[1]; ybot = cam.p(0, 0)[1]
        g = np.clip((yy - ytop) / max(1, ybot - ytop), 0, 1)[..., None]
        if ph_grad: gcol = C('#efff9a') * (1 - g) + C('#86d4ff') * g
        else: gcol = C('#e4f8ff') * (1 - 0.12 * g) + C('#9adfff') * 0.15
        tex = 0.06 * np.sin(xx * 0.05 / cam.z + yy * 0.02 / cam.z + t * 0.8)[..., None]
        a_gel = (gel * 0.68)[..., None]
        cv[:] = cv * (1 - a_gel) + (gcol + tex) * a_gel
        im = layer_img(cv); d = ImageDraw.Draw(im)
        d.line(top, fill=(240, 252, 255, 230), width=max(2, int(cam.s(2.4))))
        comp(cv, im, blur_r=0.8)
        im = layer_img(cv); d = ImageDraw.Draw(im)
        d.line([(x, y + cam.s(7)) for x, y in top], fill=(255, 255, 255, 70), width=max(2, int(cam.s(6))))
        comp(cv, im, blur_r=3)
        R = np.random.default_rng(21)
        for i in range(34):
            bx = R.uniform(path[0][0], path[-1][0]); by = R.uniform(-thick + 8, -6)
            px, py = cam.p(bx + 8 * math.sin(t * 0.8 + i), by + 3 * math.sin(t * 1.3 + i * 2))
            if 0 <= px < W and 0 <= py < H: sphere(cv, px, py, cam.s(R.uniform(1.4, 3.0)), C('#f6fdff'), 0.5, 0.9, 0.5)
    if secrete:
        R = np.random.default_rng(31)
        for i in range(36):
            bx = R.uniform(-560, 560)
            if abs(((bx + PIT_SP / 2) % PIT_SP) - PIT_SP / 2) > PIT_SP / 2 - PIT_W / 2 - CORNER: continue
            ph = R.uniform(0, 1); k = (t * 0.7 + ph) % 1.0
            px, py = cam.p(bx, lerp(-2, -70 * mucus, k))
            sphere(cv, px, py, cam.s(4.5 * (1 - 0.5 * k)), C('#eefaff'), secrete * 0.75 * math.sin(k * math.pi), 0.9, 0.6)
    if acid:
        R = np.random.default_rng(41); top_y = -72 * mucus - 12
        for i in range(44):
            bx = R.uniform(-700, 700); by = R.uniform(-560, top_y) + 10 * math.sin(t * 1.1 + i)
            px, py = cam.p(bx + 14 * math.sin(t * 0.7 + i * 1.7), by)
            if -10 <= px < W + 10 and -10 <= py < H + 10:
                sphere(cv, px, py, cam.s(R.uniform(2.2, 4.4)), HION, 0.75 * acid, 0.8, 0.6)
                add_glow(cv, px, py, cam.s(5), C('#b0ff30'), 0.12 * acid)

# ---------------- 장면 ----------------
def acid_metal(c):
    """훅: 비커 속 위산에 담긴 금속 너트가 거품을 내며 천천히 부식."""
    cv = c.cv; t = c.t
    cam = cam_push(cv, c.u, 1.05, 1.28, cx=(0, 0), cy=(40, 95))
    bg(cv, '#0b1410', '#020403', glow='#2d5a1a', glow_xy=(0.5, 0.75), glow_r=0.75)
    bokeh(cv, 7, 10, t, C('#5aff7a'), 0.08)
    bw, top_y, bot_y, liq_y = 150, -70, 230, 10
    L = cam.p(-bw, 0)[0]; Rr = cam.p(bw, 0)[0]
    yT = cam.p(0, top_y)[1]; yB = cam.p(0, bot_y)[1]; yL = cam.p(0, liq_y)[1]
    ew = (Rr - L) / 2; eh = cam.s(26)
    # 뒤쪽 유리벽
    im = layer_img(cv); d = ImageDraw.Draw(im)
    d.rounded_rectangle([L, yT, Rr, yB + eh], radius=int(cam.s(30)), fill=(150, 200, 170, 35))
    comp(cv, im)
    # 액체(뒤)
    im = layer_img(cv); d = ImageDraw.Draw(im)
    d.rectangle([L + 3, yL, Rr - 3, yB], fill=(255, 255, 255, 255)); d.ellipse([L + 3, yB - eh, Rr - 3, yB + eh], fill=(255, 255, 255, 255))
    lm = np.asarray(im)[..., 3].astype(np.float32) / 255
    H, W = cv.shape[:2]; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    g = np.clip((yy - yL) / max(1, yB - yL), 0, 1)[..., None]
    lc = C('#a8ff40') * (1 - g) * 0.85 + C('#1f5a10') * g
    caus = 0.12 * (np.sin(xx * 0.06 + t * 2.2 + np.sin(yy * 0.04 + t)) * np.sin(yy * 0.05 - t * 1.6)) ** 2
    lc = lc + C('#eaffa0') * caus[..., None]
    cv[:] = cv * (1 - lm[..., None] * 0.92) + lc * lm[..., None] * 0.92
    # 금속 너트(바닥)
    nx_, ny_ = cam.p(0, 168); R_ = cam.s(62); corr = eout(c.u) * 0.9 + 0.1
    hexs = [(nx_ + R_ * math.cos(a), ny_ + R_ * 0.45 * math.sin(a)) for a in [math.pi / 6 + k * math.pi / 3 for k in range(6)]]
    hh = cam.s(30)
    im = layer_img(cv); d = ImageDraw.Draw(im)
    # 옆면(앞쪽 3면)
    for k, shadeval in ((0, 0.42), (1, 0.62), (2, 0.5)):
        a1 = hexs[k]; a2 = hexs[(k + 1) % 6]
        if a1[1] < ny_ - 1 and a2[1] < ny_ - 1: continue
        q = [a1, a2, (a2[0], a2[1] + hh), (a1[0], a1[1] + hh)]
        d.polygon(q, fill=col8(C('#8a989a') * shadeval * 1.3))
    d.polygon(hexs, fill=col8(C('#a7b3b4')))
    d.ellipse([nx_ - R_ * 0.48, ny_ - R_ * 0.22, nx_ + R_ * 0.48, ny_ + R_ * 0.22], fill=col8(C('#2a3230')))
    d.arc([nx_ - R_ * 0.48, ny_ - R_ * 0.22, nx_ + R_ * 0.48, ny_ + R_ * 0.22], 200, 340, fill=col8(C('#e8f0f0')), width=max(1, int(cam.s(2))))
    comp(cv, im)
    # 금속 광택 띠
    add_glow(cv, nx_ - R_ * 0.35, ny_ - R_ * 0.12, cam.s(10), C('#ffffff'), 0.35)
    # 부식 반점(서서히 번짐)
    Rg = np.random.default_rng(9)
    im = layer_img(cv); d = ImageDraw.Draw(im)
    for i in range(22):
        ang = Rg.uniform(0, 6.28); rad = Rg.uniform(0.15, 0.95); onside = Rg.uniform() < 0.45
        px = nx_ + math.cos(ang) * R_ * rad * 0.95; py = ny_ + (math.sin(ang) * R_ * 0.42 * rad if not onside else R_ * 0.35 + Rg.uniform(0, hh))
        if onside: px = nx_ + Rg.uniform(-0.85, 0.85) * R_
        st = Rg.uniform(0, 0.6); s = np.clip((corr - st) / 0.4, 0, 1)
        if s <= 0: continue
        rr = cam.s(Rg.uniform(3, 8)) * s
        d.ellipse([px - rr, py - rr * 0.6, px + rr, py + rr * 0.6], fill=col8(C('#5b3a1c') * (0.8 + 0.4 * Rg.uniform()), 0.85 * s))
    comp(cv, im, blur_r=0.8)
    # 거품: 너트 표면에서 올라감
    Rb = np.random.default_rng(13)
    for i in range(46):
        ox = Rb.uniform(-0.9, 0.9) * R_; ph = Rb.uniform(0, 1); spd = Rb.uniform(0.55, 1.2)
        k = (t * spd * 0.6 + ph) % 1.0
        sy = ny_ - cam.s(4) + (yL - ny_) * k; sx = nx_ + ox + cam.s(6) * math.sin(t * 5 + i) * k
        rr = cam.s(1.6 + 3.8 * k * Rb.uniform(0.6, 1.2))
        if sy > yL + 2: sphere(cv, sx, sy, rr, C('#f4ffe0'), 0.65, 0.95, 0.7, sss=0.0)
    # 수면 + 터지는 거품
    im = layer_img(cv); d = ImageDraw.Draw(im)
    d.ellipse([L + 3, yL - eh * 0.8, Rr - 3, yL + eh * 0.8], fill=(200, 255, 120, 120), outline=(235, 255, 190, 200), width=2)
    comp(cv, im)
    for i in range(12):
        ph = Rb.uniform(0, 1); k = (t * 1.6 + ph) % 1.0; px = nx_ + Rb.uniform(-0.8, 0.8) * R_ * 1.2
        add_glow(cv, px, yL + Rb.uniform(-0.4, 0.4) * eh, cam.s(4 + 6 * k), C('#eaffc0'), 0.5 * (1 - k))
    # 김(옅은 연기)
    for i in range(5):
        k = (t * 0.35 + i / 5) % 1.0
        add_glow(cv, nx_ + cam.s(40 * math.sin(i * 2.1 + t)), yL - cam.s(20 + 120 * k), cam.s(26 + 30 * k), C('#9fdf80'), 0.10 * (1 - k))
    # 앞 유리(반사 줄)
    im = layer_img(cv); d = ImageDraw.Draw(im)
    d.line([(L + cam.s(18), yT + cam.s(30)), (L + cam.s(18), yB - cam.s(10))], fill=(255, 255, 255, 110), width=max(2, int(cam.s(7))))
    d.line([(L + cam.s(36), yT + cam.s(40)), (L + cam.s(36), yB - cam.s(30))], fill=(255, 255, 255, 50), width=max(1, int(cam.s(3))))
    d.line([(Rr - cam.s(22), yT + cam.s(30)), (Rr - cam.s(22), yB - cam.s(20))], fill=(255, 255, 255, 60), width=max(1, int(cam.s(4))))
    d.ellipse([L, yT - eh, Rr, yT + eh], outline=(220, 255, 230, 170), width=max(2, int(cam.s(3))))
    d.arc([L, yB - eh, Rr, yB + eh], 0, 180, fill=(200, 240, 210, 140), width=max(2, int(cam.s(3))))
    d.line([(L, yT), (L, yB)], fill=(200, 240, 210, 120), width=2); d.line([(Rr, yT), (Rr, yB)], fill=(200, 240, 210, 120), width=2)
    comp(cv, im, blur_r=0.6)
    add_glow(cv, nx_, ny_, cam.s(60), C('#9cff4a'), 0.25 + 0.1 * math.sin(t * 6))
    label(cv, '금속', *cam.p(bw + 70, 168), size=32, box=(0.35, 0.42, 0.45)) if c.u > 0.3 else None
    bloom(cv, 0.72, 10, 0.6); finish(cv, c.rng)

def stomach_hero(c):
    cv = c.cv
    cam = cam_push(cv, c.u, 0.98, 1.1, cx=(-20, -10), cy=(-10, 0), rot=(0.03, -0.02))
    bg(cv, '#2a0c16', '#08030a', glow='#6a1d2e', glow_xy=(0.55, 0.45), glow_r=0.75)
    bokeh(cv, 3, 12, c.t, C('#ff7a8a'), 0.07)
    stomach_section(cv, cam, c.t, acid_lvl=0.35, slosh=1.0, peri=1.0, glow_rim=0.35 + 0.25 * math.sin(c.t * 4))
    # 반짝이(멀쩡!)
    for i in range(6):
        k = (c.t * 0.9 + i / 6) % 1.0; ang = i * 1.05 + c.t * 0.3
        x, y = cam.p(-10 + math.cos(ang) * 210, 0 + math.sin(ang) * 190)
        add_glow(cv, x, y, cam.s(4 + 5 * math.sin(k * math.pi)), C('#fff1c0'), 0.8 * math.sin(k * math.pi))
    if c.u > 0.25: label(cv, '위', *cam.p(150, -160), size=34, box=(0.75, 0.25, 0.3))
    bloom(cv, 0.75, 10, 0.55); finish(cv, c.rng)

def ph_meter(c):
    cv = c.cv; t = c.t; u = c.u
    cam = cam_push(cv, u, 1.0, 1.12, cx=(-10, 10), cy=(-20, -10))
    bg(cv, '#0e1418', '#030507', glow='#1f4a3a', glow_xy=(0.4, 0.5), glow_r=0.8)
    bokeh(cv, 4, 8, t, C('#7affd0'), 0.06)
    # 비커(왼쪽)
    bx, bw = -150, 95; yT, yB, yL = cam.p(0, -40)[1], cam.p(0, 170)[1], cam.p(0, 30)[1]
    L, Rr = cam.p(bx - bw, 0)[0], cam.p(bx + bw, 0)[0]; eh = cam.s(16)
    im = layer_img(cv); d = ImageDraw.Draw(im)
    d.rectangle([L, yL, Rr, yB], fill=col8(C('#8fe83a'), 0.85)); d.ellipse([L, yB - eh, Rr, yB + eh], fill=col8(C('#3f8a1a'), 0.9))
    d.ellipse([L, yL - eh, Rr, yL + eh], fill=col8(C('#d8ff80'), 0.8))
    comp(cv, im)
    H, W = cv.shape[:2]
    Rg = np.random.default_rng(2)
    for i in range(14):
        k = (t * Rg.uniform(0.4, 0.8) + Rg.uniform()) % 1.0; px = Rg.uniform(L + 10, Rr - 10); py = lerp(yB - 5, yL + 4, k)
        sphere(cv, px, py, cam.s(2 + 2 * k), C('#f4ffe0'), 0.6, 0.9, 0.5)
    # 전극(유리 막대) 담금
    dip = eout(min(1, u * 3))
    ex = bx + 10; etop = -200; ebot = lerp(-10, 120, dip)
    tube(cv, [cam.p(ex, etop), cam.p(ex, ebot)], cam.s(11), C('#dfe8ee'), a=0.9, spec=0.9, rim=0.6)
    sphere(cv, *cam.p(ex, ebot + 6), cam.s(13), C('#e8f4ff'), 0.85, 0.95, 0.6)
    tube(cv, [cam.p(ex, etop - 40), cam.p(ex, etop)], cam.s(13), C('#30363a'), spec=0.5)
    # 선 → 측정기
    cable = bez(cam.p(ex, etop - 40), cam.p(ex - 10, -300), cam.p(100, -300), 22, p3=cam.p(120, -150))
    tube(cv, cable, cam.s(4), C('#1a1d20'), spec=0.5)
    # 비커 유리
    im = layer_img(cv); d = ImageDraw.Draw(im)
    d.line([(L + cam.s(12), yT + cam.s(20)), (L + cam.s(12), yB - cam.s(8))], fill=(255, 255, 255, 110), width=max(2, int(cam.s(5))))
    d.ellipse([L, yT - eh, Rr, yT + eh], outline=(220, 255, 230, 170), width=2)
    d.line([(L, yT), (L, yB)], fill=(200, 240, 210, 130), width=2); d.line([(Rr, yT), (Rr, yB)], fill=(200, 240, 210, 130), width=2)
    d.arc([L, yB - eh, Rr, yB + eh], 0, 180, fill=(200, 240, 210, 140), width=2)
    comp(cv, im, blur_r=0.5)
    # 측정기 본체(오른쪽)
    mx0, my0 = cam.p(40, -150); mx1, my1 = cam.p(250, 150)
    im = layer_img(cv); d = ImageDraw.Draw(im)
    d.rounded_rectangle([mx0 + 6, my0 + 8, mx1 + 6, my1 + 8], radius=int(cam.s(28)), fill=(0, 0, 0, 120))
    d.rounded_rectangle([mx0, my0, mx1, my1], radius=int(cam.s(28)), fill=col8(C('#2b3a44')))
    d.rounded_rectangle([mx0 + cam.s(4), my0 + cam.s(4), mx1 - cam.s(4), my0 + cam.s(40)], radius=int(cam.s(22)), fill=(255, 255, 255, 30))
    sx0, sy0 = cam.p(62, -120); sx1, sy1 = cam.p(228, -10)
    d.rounded_rectangle([sx0, sy0, sx1, sy1], radius=int(cam.s(10)), fill=col8(C('#0d1f14')))
    # 버튼
    for k in range(3):
        bxx, byy = cam.p(85 + k * 55, 60); rr = cam.s(16)
        d.ellipse([bxx - rr, byy - rr, bxx + rr, byy + rr], fill=col8(C('#4a5a64') if k != 1 else C('#d04848')))
    comp(cv, im, blur_r=0)
        # 화면 숫자: 7.0 에서 내려와 1.5 근처에 멈춤(1~2 사이)
    k = eout(np.clip((u - 0.08) / 0.32, 0, 1))
    val = lerp(7.0, 1.5, k) + (0.05 * math.sin(t * 13) if k > 0.98 else 0)
    hot = k > 0.95
    colnum = (0.75, 1.0, 0.45) if not hot else (1.0, 0.45, 0.35)
    text(cv, 'pH', *cam.p(86, -96), size=cam.s(26), col=(0.6, 0.9, 0.6), anchor='lm')
    text(cv, f'{val:.1f}', *cam.p(205, -62), size=cam.s(66), col=colnum, anchor='rm')
    add_glow(cv, *cam.p(160, -64), cam.s(40), C('#7aff70') if not hot else C('#ff6a50'), 0.25)
    # 아래 pH 눈금 띠(왼쪽 산성 빨강 → 가운데 초록 → 오른쪽 보라)
    gx0, gx1 = cam.p(-250, 0)[0], cam.p(250, 0)[0]; gy = cam.p(0, 205)[1]; gh = cam.s(20)
    xs = np.linspace(0, 1, max(2, int(gx1 - gx0)))
    stops = [(0, C('#ff2a2a')), (0.18, C('#ff8a1a')), (0.35, C('#ffe23a')), (0.5, C('#3ad04a')), (0.7, C('#2a8aff')), (1.0, C('#7a2ad0'))]
    band = np.zeros((len(xs), 3), np.float32)
    for (a0, c0), (a1, c1) in zip(stops[:-1], stops[1:]):
        m = (xs >= a0) & (xs <= a1); f = ((xs[m] - a0) / (a1 - a0))[:, None]; band[m] = c0 * (1 - f) + c1 * f
    y0i, y1i = int(gy - gh / 2), int(gy + gh / 2); x0i = int(gx0)
    for yi in range(max(0, y0i), min(H, y1i)):
        shade_ = 1.0 + 0.25 * (1 - abs((yi - gy) / (gh / 2)))
        xa = max(0, x0i); xb = min(W, x0i + len(xs))
        if xb > xa: cv[yi, xa:xb] = band[xa - x0i:xb - x0i] * shade_ * 0.9
    # 1~2 구간 강조 + 화살표 포인터
    p1 = gx0 + (gx1 - gx0) * (1 / 14); p2 = gx0 + (gx1 - gx0) * (2 / 14)
    im = layer_img(cv); d = ImageDraw.Draw(im)
    pa = 0.5 + 0.5 * math.sin(t * 8) if hot else 0.0
    d.rounded_rectangle([p1 - 4, gy - gh / 2 - 6, p2 + 4, gy + gh / 2 + 6], radius=6, outline=col8((1, 1, 1), 0.5 + 0.5 * pa if hot else 0.0), width=3)
    pv = gx0 + (gx1 - gx0) * (val / 14)
    d.polygon([(pv, gy - gh / 2 - 2), (pv - cam.s(11), gy - gh / 2 - cam.s(20)), (pv + cam.s(11), gy - gh / 2 - cam.s(20))], fill=(255, 255, 255, 255))
    comp(cv, im)
    if hot: text(cv, '1~2', (p1 + p2) / 2 + cam.s(70), gy - gh / 2 - cam.s(22), size=cam.s(28), col=(1, 0.55, 0.45), stroke=3)
    bloom(cv, 0.75, 9, 0.5); finish(cv, c.rng)

def lemon(cv, cam, x, y, r, t):
    lx, ly = cam.p(x, y); R = cam.s(r)
    sphere(cv, lx, ly, R, C('#ffd21f'), 1, 0.4, 0.3, sss=0.2)
    sphere(cv, lx, ly, R * 0.9, C('#fff3c4'), 1, 0.2, 0.1, sss=0.1)
    im = layer_img(cv); d = ImageDraw.Draw(im)
    for k in range(9):
        a0 = k * 40 + 3 + t * 6; a1 = a0 + 34
        d.pieslice([lx - R * 0.82, ly - R * 0.82, lx + R * 0.82, ly + R * 0.82], a0, a1, fill=col8(C('#ffd94a'), 0.95))
    comp(cv, im)
    for k in range(9):    # 과육 알갱이 광택
        a = math.radians(k * 40 + 20 + t * 6)
        add_glow(cv, lx + math.cos(a) * R * 0.5, ly + math.sin(a) * R * 0.5, R * 0.08, C('#ffffff'), 0.35)
    sphere(cv, lx, ly, R * 0.1, C('#fff6d8'), 1, 0.3, 0.2)

def strength_bar(cv, cam, x, ybot, h_full, frac, col, t, w=46):
    x0, x1 = cam.p(x - w / 2, 0)[0], cam.p(x + w / 2, 0)[0]
    yb = cam.p(0, ybot)[1]; yt_full = cam.p(0, ybot - h_full)[1]; yt = yb - (yb - yt_full) * frac
    im = layer_img(cv); d = ImageDraw.Draw(im)
    d.rounded_rectangle([x0 - 4, yt_full - 4, x1 + 4, yb + 4], radius=int(cam.s(14)), fill=(255, 255, 255, 35), outline=(255, 255, 255, 90), width=2)
    if yb - yt > 2: d.rounded_rectangle([x0, yt, x1, yb], radius=int(cam.s(12)), fill=col8(col))
    comp(cv, im)
    if yb - yt > (x1 - x0) * 1.2:
        tube(cv, [((x0 + x1) / 2, yb - cam.s(6)), ((x0 + x1) / 2, yt + cam.s(6))], (x1 - x0) / 2 * 0.85, col, a=0.85, spec=0.8, rim=0.4)
        add_glow(cv, (x0 + x1) / 2, yt, cam.s(14), col, 0.6 + 0.3 * math.sin(t * 7))

def lemon_compare(c):
    cv = c.cv; t = c.t; u = c.u
    cam = cam_push(cv, u, 1.0, 1.08, cx=(-30, 20), cy=(0, 10))
    bg(cv, '#151208', '#040302', glow='#3a3010', glow_xy=(0.5, 0.45), glow_r=0.8)
    bokeh(cv, 8, 10, t, C('#ffe27a'), 0.06)
    # 레몬(왼쪽) + 즙 방울
    lemon(cv, cam, -170, -70, 82, t)
    for i in range(2):
        k = (t * 0.9 + i * 0.5) % 1.0
        px, py = cam.p(-170, 20 + k * 40); sphere(cv, px, py, cam.s(7), C('#ffe45a'), 0.85 * (1 - k * 0.6), 0.9, 0.5, squash=1.25)
    # 위산(오른쪽): 빛나는 큰 방울
    dx, dy = cam.p(150, -70); R = cam.s(70) * (1 + 0.03 * math.sin(t * 5))
    add_glow(cv, dx, dy + cam.s(10), cam.s(90), C('#8aff30'), 0.35)
    sphere(cv, dx, dy + cam.s(14), R, C('#a6ff3a'), 0.95, 0.95, 0.6, rimcol=C('#eaffb0'), sss=0.5)
    poly(cv, [cam.p(150, -70 - 130), cam.p(150 - 50, -70 - 26), cam.p(150 + 50, -70 - 26)], C('#a6ff3a'), a=0.95, blur_r=1)
    sphere(cv, dx, dy + cam.s(14), R * 0.98, C('#a6ff3a'), 0.25, 0.95, 0.5)
    Rg = np.random.default_rng(4)
    for i in range(12):
        k = (t * Rg.uniform(0.5, 1.0) + Rg.uniform()) % 1.0; a = Rg.uniform(0, 6.28); rr = Rg.uniform(0.1, 0.7) * R
        sphere(cv, dx + math.cos(a) * rr, dy + cam.s(14) + math.sin(a) * rr * 0.6 - k * cam.s(30), cam.s(2.5 + 2 * k), C('#f4ffe0'), 0.7 * (1 - k), 0.9, 0.6)
    add_glow(cv, dx - R * 0.35, dy - R * 0.2, cam.s(12), C('#ffffff'), 0.5)
    # 세기 막대(정성적: 위산이 훨씬 큼)
    g = eout(np.clip((u - 0.1) / 0.55, 0, 1))
    strength_bar(cv, cam, -170, 235, 165, 0.62 * g, C('#ffd23a'), t, w=58)
    strength_bar(cv, cam, 150, 235, 165, 1.0 * g, C('#9cff2a'), t, w=58)
    label(cv, '레몬즙', *cam.p(-170, -175), size=30, box=(0.7, 0.55, 0.05))
    label(cv, '위산', *cam.p(150, -225), size=32, box=(0.3, 0.6, 0.08))
    if g > 0.97:     # 막대 꼭대기에서 넘치는 반짝임
        for i in range(6):
            k = (t * 1.4 + i / 6) % 1.0; a = -1.57 + (i - 2.5) * 0.4
            x, y = cam.p(150 + math.cos(a) * 40 * k, 70 + math.sin(a) * 40 * k)
            add_glow(cv, x, y, cam.s(4), C('#eaffa0'), 0.8 * (1 - k))
    bloom(cv, 0.72, 10, 0.55); finish(cv, c.rng)

def mucus_layer(c):
    cv = c.cv; t = c.t; u = c.u
    cam = cam_push(cv, u, 0.78, 0.9, cx=(-60, -20), cy=(40, 40))
    thick = lerp(0.35, 1.0, eout(min(1, u * 1.5)))
    wall_section(cv, cam, t, mucus=thick, secrete=1.0)
    if u > 0.3: label(cv, '점액', *cam.p(-170, -70 * thick - 50), size=34, box=(0.15, 0.5, 0.75))
    bloom(cv, 0.78, 9, 0.45); finish(cv, c.rng)

def bicarb_shield(c):
    cv = c.cv; t = c.t; u = c.u
    cam = cam_push(cv, u, 1.85, 2.05, cx=(-200, -190), cy=(-40, -30))
    wall_section(cv, cam, t, mucus=1.0, acid=0.0, ph_grad=True)
    H, W = cv.shape[:2]
    # 산(H+)이 내려오고, 중탄산염이 세포에서 올라와 점액 속에서 만나 중화(반짝 후 사라짐)
    Rg = np.random.default_rng(17)
    for i in range(16):
        x = Rg.uniform(-380, -20); ph = Rg.uniform(); P = Rg.uniform(1.1, 1.6)
        tau = (t / P + ph) % 1.0; ym = Rg.uniform(-48, -28)
        if tau < 0.72:
            k = tau / 0.72
            hx, hy = cam.p(x + 6 * math.sin(t * 3 + i), lerp(-170, ym, ease(k)))
            sphere(cv, hx, hy, cam.s(5.5), HION, 0.95, 0.9, 0.6); add_glow(cv, hx, hy, cam.s(6), C('#c8ff30'), 0.25)
            bx_, by_ = cam.p(x - 4 * math.sin(t * 3 + i), lerp(8, ym + 2, ease(k)))
            sphere(cv, bx_, by_, cam.s(5), BIC, 0.95, 0.9, 0.6); add_glow(cv, bx_, by_, cam.s(6), C('#40b0ff'), 0.25)
        else:
            k = (tau - 0.72) / 0.28; px, py = cam.p(x, ym)
            add_glow(cv, px, py, cam.s(6 + 14 * k), C('#ffffff'), 0.9 * (1 - k))
            sphere(cv, px, py - cam.s(16 * k), cam.s(3 * (1 - k) + 1), C('#ffffff'), 0.6 * (1 - k), 0.9, 0.5)
    # 왼쪽 pH 기울기 막대
    x0, x1 = 18, 34; y0, y1 = cam.p(0, -95)[1], cam.p(0, 20)[1]
    for yi in range(int(max(0, y0)), int(min(H, y1))):
        g = (yi - y0) / max(1, y1 - y0); cv[yi, x0:x1] = C('#e8ff4a') * (1 - g) + C('#4ab0ff') * g
    text(cv, '산성', 44, y0 + 4, 26, col=(0.9, 1, 0.4), anchor='lm', stroke=3)
    if u > 0.2:
        bx_, by_ = cam.p(-300, -10)
        lx, ly = cam.p(-75, -118); label(cv, '중탄산염', lx, ly, size=30, box=(0.1, 0.45, 0.8))
    bloom(cv, 0.75, 9, 0.55); finish(cv, c.rng)

def cell_damage(c):
    cv = c.cv; t = c.t; u = c.u
    cam = cam_push(cv, u, 2.2, 2.45, cx=(-170, -150), cy=(10, 20), rot=(-0.06, -0.03))
    targets = [-247, -224, -155]
    def dmg(px, py):
        best = 0.0
        for j, tx in enumerate(targets):
            if abs(px - tx) < CS * 0.5 and py < 30:
                best = max(best, np.clip((u - 0.12 - j * 0.15) / 0.4, 0, 1) * 0.9)
        return best
    wall_section(cv, cam, t, mucus=0.55, acid=1.0, damage=dmg)
    # 점액을 뚫고 들어온 산 몇 개
    for j, tx in enumerate(targets):
        k = np.clip((u - j * 0.15) / 0.35, 0, 1)
        if 0 < k < 1:
            px, py = cam.p(tx + 3 * math.sin(t * 6), lerp(-90, 4, k))
            sphere(cv, px, py, cam.s(5), HION, 0.95, 0.9, 0.6); add_glow(cv, px, py, cam.s(7), C('#d0ff30'), 0.4)
        elif k >= 1:
            px, py = cam.p(tx, 6); add_glow(cv, px, py, cam.s(8), C('#ff9050'), 0.4 * (0.6 + 0.4 * math.sin(t * 10 + j)))
    # 상한 세포에서 떨어지는 작은 부스러기
    Rg = np.random.default_rng(23)
    for j, tx in enumerate(targets):
        dj = np.clip((u - 0.12 - j * 0.15) / 0.4, 0, 1)
        if dj < 0.4: continue
        for i in range(5):
            k = (t * Rg.uniform(0.5, 0.9) + Rg.uniform()) % 1.0
            px, py = cam.p(tx + Rg.uniform(-9, 9) + 6 * math.sin(t * 2 + i), lerp(-2, -40, k))
            sphere(cv, px, py, cam.s(Rg.uniform(1.4, 2.4)), C('#8a5a3a'), (dj - 0.4) * 1.6 * (1 - k), 0.6, 0.3)
    if u > 0.35:
        lx, ly = cam.p(-235, 110); label(cv, '표면 세포', lx, ly, size=30, box=(0.6, 0.25, 0.2))
    bloom(cv, 0.75, 9, 0.5); finish(cv, c.rng)

def calendar_flip(c):
    cv = c.cv; t = c.t; u = c.u
    cam = cam_push(cv, u, 1.0, 1.1, cx=(0, 0), cy=(0, -10), rot=(-0.02, 0.02))
    bg(cv, '#1c0c14', '#060206', glow='#5a2036', glow_xy=(0.5, 0.45), glow_r=0.75)
    # 뒤에 떠다니는 세포들(흐림)
    for i in range(9):
        a = i * 0.7 + t * 0.25; x, y = cam.p(math.cos(a) * 270, math.sin(a * 1.3) * 170)
        cell(cv, x, y, cam.s(16 + (i % 3) * 6), C('#f29a90'), NUC, a=0.35, t=t)
    cv[:] = blur(cv, 3)
    pw, ph_ = 230, 250
    top = cam.p(0, -95)[1]; cx = cam.p(0, 0)[0]
    Wp, Hp = cam.s(pw), cam.s(ph_)
    # 진행: 1→6일, 페이지 넘김 5번
    steps = 5; prog = np.clip((u - 0.05) / 0.8, 0, 1) * steps
    cur = int(min(steps, math.floor(prog))); f = prog - cur if cur < steps else 0.0
    f = ease(min(1, f * 1.5))
    def page_img(day):
        im = Image.new('RGBA', (int(Wp), int(Hp)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 0, Wp - 1, Hp - 1], radius=int(cam.s(18)), fill=(250, 248, 244, 255))
        hot = day >= 3
        d.rounded_rectangle([0, 0, Wp - 1, Hp * 0.26], radius=int(cam.s(18)), fill=(60, 190, 120, 255) if hot else (220, 70, 70, 255))
        d.rectangle([0, Hp * 0.15, Wp - 1, Hp * 0.26], fill=(60, 190, 120, 255) if hot else (220, 70, 70, 255))
        d.text((Wp / 2, Hp * 0.6), f'{day}일', font=_F(cam.s(96)), fill=(40, 40, 50, 255), anchor='mm')
        return im
    def paste(img, x, y, a=1.0, dark=0.0):
        arr = np.asarray(img).astype(np.float32) / 255; h, w = arr.shape[:2]
        x0, y0 = int(x), int(y); H, W = cv.shape[:2]
        xa, ya = max(0, x0), max(0, y0); xb, yb = min(W, x0 + w), min(H, y0 + h)
        if xb <= xa or yb <= ya: return
        sub = arr[ya - y0:yb - y0, xa - x0:xb - x0]; m = sub[..., 3:4] * a
        cv[ya:yb, xa:xb] = cv[ya:yb, xa:xb] * (1 - m) + sub[..., :3] * (1 - dark) * m
    # 그림자 + 받침 페이지들
    im = layer_img(cv); d = ImageDraw.Draw(im)
    d.rounded_rectangle([cx - Wp / 2 + 10, top + 14, cx + Wp / 2 + 10, top + Hp + 16], radius=int(cam.s(18)), fill=(0, 0, 0, 140))
    for k in range(3, 0, -1):
        d.rounded_rectangle([cx - Wp / 2, top + k * 3, cx + Wp / 2, top + Hp + k * 3], radius=int(cam.s(18)), fill=(210 - k * 20, 205 - k * 20, 200 - k * 20, 255))
    comp(cv, im, blur_r=1)
    day = 1 + cur
    nxt = page_img(min(6, day + 1)) if cur < steps else page_img(6)
    paste(nxt if cur < steps else page_img(6), cx - Wp / 2, top)
    if cur < steps:
        th = f * math.pi; ch = math.cos(th)
        pg = page_img(day) if ch > 0 else Image.new('RGBA', (int(Wp), int(Hp)), (235, 230, 225, 255))
        hh = max(2, int(Hp * abs(ch))); ww = int(Wp * (1 + 0.12 * math.sin(th)))
        pg = pg.resize((ww, hh), Image.BILINEAR)
        y = top if ch > 0 else top - hh
        paste(pg, cx - ww / 2, y, dark=0.35 * math.sin(th) if ch > 0 else 0.2 + 0.2 * math.sin(th))
    # 고리
    for k in range(5):
        rx = cx - Wp * 0.36 + k * Wp * 0.18
        tube(cv, [(rx, top - cam.s(14)), (rx, top + cam.s(10))], cam.s(5), C('#cfd6dc'), spec=0.9, rim=0.5)
    # 3일 이후: 초록 새 세포 반짝
    if day >= 3 or (day == 2 and f > 0.5):
        for i in range(8):
            a = i * 0.785 + t * 1.5; rr = cam.s(160)
            add_glow(cv, cx + math.cos(a) * rr, top + Hp / 2 + math.sin(a) * rr * 0.8, cam.s(5), C('#8affb0'), 0.6)
    bloom(cv, 0.78, 10, 0.5); finish(cv, c.rng)

def cell_renew(c):
    cv = c.cv; t = c.t; u = c.u
    cam = cam_push(cv, u, 1.4, 1.55, cx=(0, 0), cy=(70, 60))
    wall_section(cv, cam, t, pits=(-400, 0, 400), mucus=0.45, acid=0.6, flow=40.0, renew_glow=1.0)
    # 목(줄기세포 자리) 빛
    p, n = hp_at(NECK_S)
    for side in (-1, 1):
        x, y = cam.p(p[0] * side + n[0] * side * 30, p[1] + n[1] * 30)
        add_glow(cv, x, y, cam.s(15), C('#6affd0'), 0.16 + 0.08 * math.sin(t * 5 + side))
    if u > 0.25:
        x, y = cam.p(p[0] * 1 + 120, p[1] + 10)
        label(cv, '새 세포', x, y, size=30, box=(0.1, 0.55, 0.45))
    bloom(cv, 0.75, 9, 0.55); finish(cv, c.rng)

def stomach_glow(c):
    cv = c.cv; t = c.t; u = c.u
    cam = cam_push(cv, u, 1.0, 1.1, cx=(0, -5), cy=(0, 10), rot=(-0.1, -0.06))
    bg(cv, '#241018', '#06030a', glow='#7a2a44', glow_xy=(0.5, 0.45), glow_r=0.75)
    bokeh(cv, 12, 12, t, C('#ffb0c0'), 0.08)
    stomach_solid(cv, cam, t, peri=1.0, wave=np.clip(u * 1.15, 0, 1))
    Rg = np.random.default_rng(6)
    for i in range(18):
        k = (t * Rg.uniform(0.6, 1.2) + Rg.uniform()) % 1.0
        x, y = cam.p(Rg.uniform(-170, 120), Rg.uniform(-140, 130))
        add_glow(cv, x, y - k * cam.s(20), cam.s(3 + 3 * math.sin(k * math.pi)), C('#fff2c8'), 0.7 * math.sin(k * math.pi))
    bloom(cv, 0.72, 11, 0.6); finish(cv, c.rng)

def end(c):
    """끝: 귀여운 위 캐릭터가 통통 튀며, 점액 방패에 산 방울이 튕겨 나감(화면 위쪽 2/3)."""
    cv = c.cv; t = c.t; H, W = cv.shape[:2]
    bounce = abs(math.sin(t * 4.0)); land = 1 - bounce
    sx, sy = 1 + 0.07 * land ** 3, 1 - 0.07 * land ** 3
    bg(cv, '#2a1020', '#080308', glow='#8a3050', glow_xy=(0.5, 0.32), glow_r=0.7)
    bokeh(cv, 15, 14, t, C('#ffc0d0'), 0.1)
    z = 0.62; yoff = bounce * 26
    cam2 = Cam(cv, -5, 135 + yoff, z)
    xf = lambda x, y: ((x - 0) * sx, (y - 150) * sy + 150)
    # 바닥 그림자
    gx, gy = cam2.p(0, 150)[0], Cam(cv, -5, 135, z).p(0, 215)[1]
    add_glow(cv, gx, gy, cam2.s(120) * (0.8 + 0.2 * land), C('#000000'), 0.0)
    im = layer_img(cv); d = ImageDraw.Draw(im); rw = cam2.s(150) * (0.75 + 0.25 * land)
    d.ellipse([gx - rw, gy - rw * 0.12, gx + rw, gy + rw * 0.12], fill=(0, 0, 0, 120)); comp(cv, im, blur_r=8)
    stomach_solid(cv, cam2, t, peri=0.6, xf=xf, vessels=False)
    # 얼굴
    for dx in (-44, 44):
        x, y = cam2.p(*xf(18 + dx, -10))
        sphere(cv, x, y, cam2.s(21), C('#ffffff'), 1, 0.6, 0.2, sss=0)
        blink = 1.0 if (t % 2.4) > 0.12 else 0.12
        sphere(cv, x + cam2.s(3), y + cam2.s(3), cam2.s(12), C('#1a1018'), 1, 0.9, 0.1, sss=0, squash=blink)
        if blink > 0.5: add_glow(cv, x - cam2.s(2), y - cam2.s(5), cam2.s(3.5), C('#ffffff'), 1.0)
        bx, by = cam2.p(*xf(18 + dx * 1.5, 30)); add_glow(cv, bx, by, cam2.s(13), C('#ff5078'), 0.4)
    im = layer_img(cv); d = ImageDraw.Draw(im)
    mx, my = cam2.p(*xf(18, 34)); mr = cam2.s(22) * (1 + 0.15 * land)
    d.chord([mx - mr, my - mr * 0.75, mx + mr, my + mr * 0.95], 8, 172, fill=(110, 20, 40, 255))
    d.ellipse([mx - mr * 0.42, my + mr * 0.28, mx + mr * 0.42, my + mr * 0.85], fill=(255, 120, 140, 255))
    comp(cv, im)
    # 점액 방패(투명 거품)
    cx, cy = cam2.p(*xf(-10, -20)); R = cam2.s(270); Ry = R * 0.84
    x0, y0, x1, y1 = max(0, int(cx - R - 10)), max(0, int(cy - Ry - 10)), min(W, int(cx + R + 10)), min(H, int(cy + Ry + 10))
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dd = np.hypot((xx - cx) / R, (yy - cy) / Ry)
    ring = np.exp(-((dd - 1) / 0.03) ** 2) * 0.55 + np.clip(1 - dd, 0, 1) ** 0.6 * 0.05 * (dd < 1)
    hi = np.exp(-(((xx - cx + R * 0.45) / (R * 0.18)) ** 2 + ((yy - cy + Ry * 0.55) / (Ry * 0.1)) ** 2)) * 0.35
    cv[y0:y1, x0:x1] += C('#8fdcff') * ring[..., None] * (0.8 + 0.2 * math.sin(t * 3)) + C('#ffffff') * hi[..., None]
    Rg = np.random.default_rng(8)
    for i in range(7):
        ang = Rg.choice([-1, 1]) * 0 + (Rg.uniform(-3.0, -2.0) if i % 2 else Rg.uniform(-1.1, -0.1)); P = Rg.uniform(0.9, 1.3); tau = (t / P + Rg.uniform()) % 1.0
        hx, hy = cx + math.cos(ang) * R, cy + math.sin(ang) * Ry
        if tau < 0.5:
            k = tau / 0.5; f = 1 + 0.9 * (1 - k)
            sphere(cv, cx + math.cos(ang) * R * f, cy + math.sin(ang) * Ry * f, cam2.s(10), ACID, 0.95, 0.9, 0.6)
        else:
            k = (tau - 0.5) / 0.5
            add_glow(cv, hx, hy, cam2.s(10 + 22 * k), C('#d8f4ff'), 0.8 * (1 - k))
            tx = hx + math.cos(ang + 0.7) * cam2.s(90 * k); ty = hy + math.sin(ang + 0.7) * cam2.s(90 * k) - cam2.s(30 * k) + cam2.s(80 * k * k)
            sphere(cv, tx, ty, cam2.s(8 * (1 - k * 0.6)), ACID, 0.9 * (1 - k), 0.9, 0.6)
    for i in range(10):
        k = (t * 0.8 + i / 10) % 1.0; a = i * 0.63 + t * 0.4
        add_glow(cv, cx + math.cos(a) * R * 1.1, cy + math.sin(a) * Ry * 1.1, cam2.s(6 + 7 * math.sin(k * math.pi)), C('#fff0b0'), 0.8 * math.sin(k * math.pi))
    bloom(cv, 0.72, 11, 0.6); finish(cv, c.rng)

SHOTS = {'acid_metal': acid_metal, 'stomach_hero': stomach_hero, 'ph_meter': ph_meter, 'lemon_compare': lemon_compare,
         'mucus_layer': mucus_layer, 'bicarb_shield': bicarb_shield, 'cell_damage': cell_damage, 'calendar_flip': calendar_flip,
         'cell_renew': cell_renew, 'stomach_glow': stomach_glow, 'end': end}
