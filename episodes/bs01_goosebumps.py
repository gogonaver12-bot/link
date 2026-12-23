"""#1 소름이 돋는 진짜 이유 — 장면 모듈.
피부 단면(표피 세포층·진피 콜라겐·모세혈관·땀샘·지방층 + 모낭·피지샘·입모근·교감신경·줄기세포)을
고해상도 정적 텍스처(프로세스마다 한 번, /tmp 캐시)로 만들고, 움직이는 것(근육 수축·털·신경 신호·세포)은 매 프레임 그린다.
"""
import math, os, numpy as np
from PIL import Image, ImageDraw, ImageFilter
from bsx import *

# ====================================================================== 공통 도구
def u8(a): return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
def f32(im): return np.asarray(im).astype(np.float32) / 255
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def sstep(a, b, x): return ease((x - a) / (b - a))
def mixc(a, b, t): return np.asarray(a, np.float32) * (1 - t) + np.asarray(b, np.float32) * t


class Ink:
    """2배로 그린 뒤 줄여 붙이는 매끈한 선/도형 레이어(premultiplied 알파). 그린 영역(bbox)만 줄이고 붙여서 빠름."""
    def __init__(self, cv, ss=2):
        self.cv = cv; self.ss = ss; self.H, self.W = cv.shape[:2]
        self.c = Image.new('RGB', (self.W * ss, self.H * ss), (0, 0, 0)); self.a = Image.new('L', (self.W * ss, self.H * ss), 0)
        self.dc = ImageDraw.Draw(self.c); self.da = ImageDraw.Draw(self.a); self.n = 0
        self.bb = [1e9, 1e9, -1e9, -1e9]

    def _grow(self, xs, ys, pad):
        b = self.bb; b[0] = min(b[0], min(xs) - pad); b[1] = min(b[1], min(ys) - pad); b[2] = max(b[2], max(xs) + pad); b[3] = max(b[3], max(ys) + pad)

    def _c(self, col, a): return tuple(int(255 * clamp(float(v) * a)) for v in col)

    def line(self, pts, col, w, a=1.0):
        if len(pts) < 2: return
        s = self.ss; P = [(float(x) * s, float(y) * s) for x, y in pts]; wi = max(1, int(round(w * s)))
        self.dc.line(P, fill=self._c(col, a), width=wi, joint='curve'); self.da.line(P, fill=int(255 * clamp(a)), width=wi, joint='curve'); self.n += 1
        self._grow([p[0] for p in pts], [p[1] for p in pts], w + 2)

    def ellipse(self, x, y, rx, ry, col, a=1.0):
        s = self.ss; bb = [(x - rx) * s, (y - ry) * s, (x + rx) * s, (y + ry) * s]
        if bb[2] <= bb[0] or bb[3] <= bb[1]: return
        self.dc.ellipse(bb, fill=self._c(col, a)); self.da.ellipse(bb, fill=int(255 * clamp(a))); self.n += 1
        self._grow([x - rx, x + rx], [y - ry, y + ry], 2)

    def ring(self, x, y, r, col, w, a=1.0):
        s = self.ss; bb = [(x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s]
        if r <= 0: return
        self.dc.ellipse(bb, outline=self._c(col, a), width=max(1, int(w * s))); self.da.ellipse(bb, outline=int(255 * clamp(a)), width=max(1, int(w * s))); self.n += 1
        self._grow([x - r, x + r], [y - r, y + r], 2)

    def polygon(self, pts, col, a=1.0):
        s = self.ss; P = [(float(x) * s, float(y) * s) for x, y in pts]
        self.dc.polygon(P, fill=self._c(col, a)); self.da.polygon(P, fill=int(255 * clamp(a))); self.n += 1
        self._grow([p[0] for p in pts], [p[1] for p in pts], 2)

    def get(self, blur_r=0):
        pad = int(blur_r * 3) + 2; b = self.bb
        x0, y0 = max(0, int(b[0]) - pad), max(0, int(b[1]) - pad); x1, y1 = min(self.W, int(b[2]) + pad + 1), min(self.H, int(b[3]) + pad + 1)
        if x1 <= x0 or y1 <= y0: return None
        s = self.ss; box = (x0 * s, y0 * s, x1 * s, y1 * s)
        c = self.c.crop(box).resize((x1 - x0, y1 - y0), Image.BOX); a = self.a.crop(box).resize((x1 - x0, y1 - y0), Image.BOX)
        if blur_r: c = c.filter(ImageFilter.GaussianBlur(blur_r)); a = a.filter(ImageFilter.GaussianBlur(blur_r))
        return f32(c), f32(a)[..., None], (x0, y0, x1, y1)

    def over(self, blur_r=0, k=1.0):
        if not self.n: return
        r = self.get(blur_r)
        if r is None: return
        c, a, (x0, y0, x1, y1) = r; v = self.cv[y0:y1, x0:x1]; v[:] = v * (1 - a * k) + c * k

    def add(self, blur_r=0, k=1.0):
        if not self.n: return
        r = self.get(blur_r)
        if r is None: return
        c, a, (x0, y0, x1, y1) = r; self.cv[y0:y1, x0:x1] += c * k


_BGC = {}
def bgx(cv, top, bot, glow=None, glow_xy=(0.5, 0.45), glow_r=0.6):
    """bsx.bg와 같은 결과를 캐시(매 프레임 mgrid 안 만듦)."""
    key = (cv.shape, top, bot, glow, glow_xy, glow_r)
    if key not in _BGC:
        a = np.zeros(cv.shape, np.float32); bg(a, top, bot, glow, glow_xy, glow_r); _BGC[key] = a
    cv[:] = _BGC[key]; return cv


_VIG = {}
def fin(cv, rng=None, vig=0.45, grain=0.018):
    """bsx.finish와 같은 결과(비네트 캐시)."""
    H, W, _ = cv.shape; key = (H, W, vig)
    if key not in _VIG:
        yy, xx = np.mgrid[0:H, 0:W]; d = np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2))
        _VIG[key] = (1 - vig * np.clip(d - 0.55, 0, 1) ** 1.4)[..., None].astype(np.float32)
    cv *= _VIG[key]
    if rng is not None and grain: cv += rng.normal(0, grain, (H, W, 1)).astype(np.float32)
    np.clip(cv, 0, 1, out=cv); return cv


def vnoise(shape, cell, seed):
    """부드러운 값 잡음 0..1."""
    h, w = shape; R = np.random.default_rng(seed)
    gh, gw = h // cell + 3, w // cell + 3
    g = R.random((gh, gw)).astype(np.float32)
    im = Image.fromarray(g, mode='F').resize((gw * cell, gh * cell), Image.BICUBIC)
    a = np.asarray(im)[cell:cell + h, cell:cell + w]
    return np.clip(a, 0, 1)


def screen_grid(cv, cam):
    H, W = cv.shape[:2]
    X = np.arange(W, dtype=np.float32)[None, :]; Y = np.arange(H, dtype=np.float32)[:, None]
    return cam.cx + (X - W / 2) / cam.z, cam.cy + (Y - H / 2) / cam.z


def affine_sample(levels, S0, mat, size):
    """levels: [PIL 이미지(밀도 S0), S0/2, ...]. mat: (a,b,c,d,e,f) — 밀도 S0 기준 화면→텍스처. 축소 비율 보고 단계 고름."""
    a, b, c, d, e, f = mat; ratio = math.hypot(a, d); lv = 0
    while ratio > 1.45 and lv + 1 < len(levels): lv += 1; ratio /= 2
    k = 0.5 ** lv
    im = levels[lv].transform(size, Image.AFFINE, (a * k, b * k, c * k, d * k, e * k, f * k), resample=Image.BILINEAR)
    return f32(im)


def rrect_mask(W, H, x0, y0, x1, y1, rad, ss=2):
    im = Image.new('L', (W * ss, H * ss), 0)
    ImageDraw.Draw(im).rounded_rectangle([x0 * ss, y0 * ss, x1 * ss, y1 * ss], rad * ss, fill=255)
    return f32(im.resize((W, H), Image.BOX))


def panel(cv, x0, y0, x1, y1, rad, ctop, cbot, a=1.0, bevel=0.35, gloss=0.18):
    """둥근 사각 판(위 밝은 테두리·아래 그림자·윗면 광택)."""
    H, W = cv.shape[:2]
    m = rrect_mask(W, H, x0, y0, x1, y1, rad)
    Y = np.arange(H, dtype=np.float32)[:, None]
    tt = np.clip((Y - y0) / max(1, (y1 - y0)), 0, 1)[..., None]
    col = C(ctop) * (1 - tt) + C(cbot) * tt
    sh = np.zeros_like(m); sh[3:, :] = m[:-3, :]
    up = np.zeros_like(m); up[:-3, :] = m[3:, :]
    top_edge = np.clip(m - sh, 0, 1)[..., None]; bot_edge = np.clip(m - up, 0, 1)[..., None]
    g = (np.exp(-((Y - (y0 + (y1 - y0) * 0.12)) / ((y1 - y0) * 0.1 + 1)) ** 2) * gloss)[..., None]
    col = col + top_edge * bevel - bot_edge * bevel * 0.8 + g
    mm = (m * a)[..., None]; cv[:] = cv * (1 - mm) + col * mm
    return m


def star4(ink, x, y, r, col, a=1.0, rot=0.0):
    pts = []
    for k in range(8):
        an = rot + k * math.pi / 4; rr = r if k % 2 == 0 else r * 0.22
        pts.append((x + rr * math.cos(an), y + rr * math.sin(an)))
    ink.polygon(pts, col, a)


def snowflake(ink, x, y, r, rot, col, a=1.0, w=2.0):
    for k in range(6):
        an = rot + k * math.pi / 3; ex, ey = x + r * math.cos(an), y + r * math.sin(an)
        ink.line([(x, y), (ex, ey)], col, w, a)
        for f in (0.42, 0.68):
            bx, by = x + r * f * math.cos(an), y + r * f * math.sin(an); L = r * 0.34 * (1.15 - f)
            for s in (-1, 1):
                an2 = an + s * 0.85; ink.line([(bx, by), (bx + L * math.cos(an2), by + L * math.sin(an2))], col, w * 0.8, a)


def bokeh(cv, seed, n, t, cols, area=None, r=(8, 30), a=0.12, drift=(6, -4)):
    H, W = cv.shape[:2]; R = np.random.default_rng(seed); x0, y0, x1, y1 = area or (0, 0, W, H)
    for i in range(n):
        x = x0 + (R.uniform(0, x1 - x0) + drift[0] * t) % (x1 - x0); y = y0 + (R.uniform(0, y1 - y0) + drift[1] * t) % (y1 - y0)
        rr = R.uniform(*r); col = cols[i % len(cols)]; k = a * (0.6 + 0.4 * math.sin(t * 1.3 + i))
        glow_dot(cv, x, y, rr, C(col) if isinstance(col, str) else col, k)


def spindle(cv, pts, radii, col, a=1.0, spec=0.5, rim=0.35, sss=0.3, rimcol=None):
    """굵기가 점마다 다른 매끈한 관(근육 다발·몸통 등)."""
    pts = np.asarray(pts, np.float32); radii = np.asarray(radii, np.float32)
    rm = float(radii.max()) + 2
    b = (max(0, int(pts[:, 0].min() - rm)), max(0, int(pts[:, 1].min() - rm)), min(cv.shape[1], int(pts[:, 0].max() + rm) + 1), min(cv.shape[0], int(pts[:, 1].max() + rm) + 1))
    if b[2] <= b[0] or b[3] <= b[1]: return
    x0, y0, x1, y1 = b; yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    best = np.full(xx.shape, 1e9, np.float32); bvx = np.zeros_like(xx); bvy = np.zeros_like(xx); brad = np.ones_like(xx)
    for i in range(len(pts) - 1):
        ax, ay = pts[i]; bx_, by_ = pts[i + 1]; vx, vy = bx_ - ax, by_ - ay; ll = vx * vx + vy * vy + 1e-6
        tt = np.clip(((xx - ax) * vx + (yy - ay) * vy) / ll, 0, 1)
        qx, qy = ax + tt * vx - xx, ay + tt * vy - yy; d = np.hypot(qx, qy)
        rad = radii[i] + (radii[i + 1] - radii[i]) * tt
        sel = d / rad < best
        best = np.where(sel, d / rad, best); bvx = np.where(sel, -qx, bvx); bvy = np.where(sel, -qy, bvy); brad = np.where(sel, rad, brad)
    s = np.clip(best, 0, 1); dz = np.sqrt(np.clip(1 - s * s, 0, 1)); nn = np.hypot(bvx, bvy) + 1e-6
    n = np.stack([bvx / nn * s, bvy / nn * s, dz], -1)
    m = np.clip((1 - best) * brad * 0.9, 0, 1)
    c = shade(n, np.asarray(col, np.float32), spec, 26, 0.3, rim, None if rimcol is None else np.asarray(rimcol, np.float32), sss)
    m = (m * a)[..., None]; cv[y0:y1, x0:x1] = cv[y0:y1, x0:x1] * (1 - m) + c * m


# ====================================================================== 피부 단면 정적 텍스처
SURF = -120.0; EPI = 34.0
TX0, TY0, TX1, TY1, TS = -600.0, -170.0, 600.0, 480.0, 2.0
EY0, EY1 = -170.0, -40.0
TOPS, TOPDEP = 2.0, 150.0
CACHE = '/tmp/bs01_tex_v4.npz'
_TEX = {}


def ridge(wx): return 7 * np.sin(wx * 0.09) + 3 * np.sin(wx * 0.23 + 1.0)
def trunk_y(x): return 236 + 6 * np.sin(x * 0.011 + 0.4)
def _wp(x, y): return ((x - TX0) * TS, (y - TY0) * TS)


def _foll_static(cv, bx, by, ang_deg, wp, k=1.0):
    a = math.radians(ang_deg); d = np.array([-math.sin(a), -math.cos(a)]); base = np.array([bx, by])
    top = base + d * ((SURF - by) / d[1])
    tube(cv, [wp(*base), wp(*top)], 26 * TS * k, C('#b45d57'), spec=.15, r1=22 * TS * k)
    tube(cv, [wp(*base), wp(*top)], 19 * TS * k, C('#e9b39b'), spec=.2, r1=16 * TS * k)
    tube(cv, [wp(*(base + d * 10)), wp(*top)], 7 * TS * k, C('#3b2419'), spec=.5)
    sphere(cv, *wp(bx, by + 4), 34 * TS * k, C('#e3a98b'), 1, .25, .3)
    sphere(cv, *wp(bx, by + 14), 14 * TS * k, C('#cf4a58'), 1, .3, .3)


def _build_dermis():
    Wt, Ht = int((TX1 - TX0) * TS), int((TY1 - TY0) * TS)
    R = np.random.default_rng(101)
    wy = np.arange(Ht, dtype=np.float32) / TS + TY0
    stops = [(-170, '#f4a690'), (-70, '#ef9783'), (40, '#de7d6e'), (200, '#c05c55'), (330, '#a04946'), (392, '#8e403c'), (480, '#7a3530')]
    ys = [s[0] for s in stops]; cols = np.array([C(s[1]) for s in stops])
    col = np.stack([np.interp(wy, ys, cols[:, i]) for i in range(3)], -1).astype(np.float32)
    D = np.broadcast_to(col[:, None, :], (Ht, Wt, 3)).copy()
    n1 = vnoise((Ht, Wt), 90, 3); n2 = vnoise((Ht, Wt), 20, 4)
    D *= (0.9 + 0.16 * n1 + 0.1 * (n2 - 0.5))[..., None]
    # 지방층(피하): 노란 지방 덩이 + 분홍 격막
    hyp = wy[:, None] > (392 + 6 * np.sin(np.arange(Wt)[None, :] / TS * 0.03))
    D[hyp] = D[hyp] * 0.55 + C('#b55a45') * 0.45
    for gy in np.arange(405, 490, 27):
        for gx in np.arange(TX0, TX1, 29):
            x = gx + R.uniform(-7, 7) + (13 if int(gy / 27) % 2 else 0); y = gy + R.uniform(-5, 5); r = R.uniform(12, 16.5)
            sphere(D, *_wp(x, y), r * TS, C('#f6d36c') * R.uniform(0.9, 1.05), 1, .55, .45, C('#fff1b0'), .35)
    # 콜라겐 다발
    im = u8(D); dr = ImageDraw.Draw(im, 'RGBA')
    for i in range(1300):
        y = R.uniform(-85, 392); x = R.uniform(TX0, TX1)
        deep = clamp((y + 40) / 220)
        ang = R.normal(0, 0.28 + 0.9 * (1 - deep))
        L = R.uniform(25, 60) + 120 * deep * R.random()
        wd = (1.0 + 5.5 * deep * R.random()) * TS
        amp = R.uniform(1.5, 4.5); fr = R.uniform(0.07, 0.16); ph = R.uniform(0, 6.28)
        s = np.linspace(-L / 2, L / 2, 14)
        px = x + s * math.cos(ang) - amp * np.sin(s * fr + ph) * math.sin(ang)
        py = y + s * math.sin(ang) + amp * np.sin(s * fr + ph) * math.cos(ang)
        P = [_wp(a, b) for a, b in zip(px, py)]
        dr.line([(a, b + wd * 0.55) for a, b in P], fill=(105, 30, 36, 30), width=int(wd) + 1, joint='curve')
        dr.line(P, fill=(255, 206, 192, 30), width=max(1, int(wd)), joint='curve')
        if wd > 6: dr.line([(a, b - wd * 0.15) for a, b in P], fill=(255, 236, 228, 38), width=max(1, int(wd * 0.3)), joint='curve')
    for i in range(380):      # 섬유모세포
        x = R.uniform(TX0, TX1); y = R.uniform(-80, 385); an = R.uniform(-0.5, 0.5); L = R.uniform(4, 7); w = L * 0.32
        pts = [_wp(x + L * math.cos(an) * math.cos(q) - w * math.sin(an) * math.sin(q), y + L * math.sin(an) * math.cos(q) + w * math.cos(an) * math.sin(q)) for q in np.linspace(0, 6.28, 10)]
        dr.polygon(pts, fill=(120, 45, 80, 70))
    im = im.filter(ImageFilter.GaussianBlur(1.3)); D = f32(im)
    # 모세혈관: 진피 유두마다 고리 + 얕은 혈관망
    k0 = int((TX0 + 17.45) / 69.8) - 1
    for k in range(k0, k0 + 20):
        x = -17.45 + 69.8 * k
        if x < TX0 + 10 or x > TX1 - 10: continue
        loop = bez((x - 7, -52), (x - 9, -100), (x + 9, -100), 12, (x + 7, -52))
        tube(D, [_wp(*p) for p in loop[:7]], 2.4 * TS, C('#d23a45'), spec=.5, r1=2.0 * TS)
        tube(D, [_wp(*p) for p in loop[6:]], 2.0 * TS, C('#9d4a86'), spec=.5, r1=2.5 * TS)
    xs = np.arange(TX0, TX1 + 1, 30)
    tube(D, [_wp(x, -50 + 4 * math.sin(x * 0.04)) for x in xs], 3.0 * TS, C('#c9343f'), spec=.5)
    tube(D, [_wp(x, -42 + 4 * math.sin(x * 0.035 + 1)) for x in xs], 3.6 * TS, C('#7e4a8e'), spec=.5)
    xs = np.arange(TX0, TX1 + 1, 24)
    tube(D, [_wp(x, 352 + 7 * math.sin(x * 0.012)) for x in xs], 7.5 * TS, C('#d33b3c'), spec=.55)
    tube(D, [_wp(x, 370 + 6 * math.sin(x * 0.014 + 2)) for x in xs], 9.5 * TS, C('#6c4c95'), spec=.55)
    for bx0 in (-470, -250, 90, 330, 520):
        br = bez((bx0, 350), (bx0 + 30, 200), (bx0 - 20, 60), 12, (bx0 + 10, -48))
        tube(D, [_wp(*p) for p in br], 3.4 * TS, C('#cf3a44'), spec=.5, r1=2.4 * TS)
    tube(D, [_wp(*p) for p in bez((20, 352), (40, 260), (-10, 230), 10, (0, 168))], 2.8 * TS, C('#d23a45'), spec=.5)
    # 신경 줄기(노랑)
    tube(D, [_wp(x, trunk_y(x)) for x in xs], 7.5 * TS, C('#e8c66a'), spec=.55, rim=.35)
    tube(D, [_wp(x, trunk_y(x) - 2) for x in xs], 2.2 * TS, C('#fff0b8'), spec=.6, a=0.6)
    # 땀샘(엉킨 관) + 관
    tt = np.linspace(0, 4 * math.pi, 80)
    coil = np.stack([215 + 30 * np.cos(tt) + 11 * np.cos(3.1 * tt), 300 + 22 * np.sin(tt * 1.3) + 9 * np.sin(2.7 * tt)], -1)
    tube(D, [_wp(*p) for p in coil], 5.8 * TS, C('#f2bdb6'), spec=.55, rim=.4)
    duct = [(220 + 8 * math.sin(s * 9), 270 - s * 370) for s in np.linspace(0, 1, 30)]
    tube(D, [_wp(*p) for p in duct], 4.0 * TS, C('#e2a49c'), spec=.5)
    # 흐린 뒤쪽 모낭(깊이감)
    lay = D.copy()
    _foll_static(lay, -505, 175, 26, _wp, 0.9); _foll_static(lay, 505, 165, 32, _wp, 0.9)
    diff = np.clip(np.abs(lay - D).sum(-1, keepdims=True) * 4, 0, 1)
    bl = blur(lay, 6); am = blur(np.repeat(diff, 3, -1), 6)[..., :1]
    D = D * (1 - am * 0.55) + bl * am * 0.55
    return D


def _build_epi():
    Wt, He = int((TX1 - TX0) * TS), int((EY1 - EY0) * TS)
    R = np.random.default_rng(202)
    wx = (np.arange(Wt, dtype=np.float32) / TS + TX0)[None, :]
    wy = (np.arange(He, dtype=np.float32) / TS + EY0)[:, None]
    bot = EPI + ridge(wx); rel = np.clip((wy - SURF) / bot, 0, 1.2)
    st = [(0, '#fbe4d3'), (0.1, '#f6cfb6'), (0.22, '#f0b89d'), (0.75, '#e8a389'), (1.0, '#c77c6c'), (1.2, '#c77c6c')]
    ys = [s[0] for s in st]; cols = np.array([C(s[1]) for s in st])
    E = np.stack([np.interp(rel, ys, cols[:, i]) for i in range(3)], -1).astype(np.float32)
    E *= (0.94 + 0.1 * vnoise((He, Wt), 12, 5))[..., None]

    def P(x, y): return ((x - TX0) * TS, (y - EY0) * TS)

    def bo(x): return EPI + 7 * math.sin(x * 0.09) + 3 * math.sin(x * 0.23 + 1.0)
    for row, rr in enumerate((0.03, 0.075)):           # 각질층(납작한 비늘)
        for x in np.arange(TX0, TX1, 15):
            x2 = x + R.uniform(-4, 4) + 7 * row
            sphere(E, *P(x2, SURF + rr * bo(x2)), 9 * TS, C('#fde9da') * R.uniform(.96, 1.03), 0.55, .5, .3, None, .2, 0.22)
    for x in np.arange(TX0, TX1, 10):                  # 과립층
        x2 = x + R.uniform(-3, 3); y = SURF + 0.15 * bo(x2)
        sphere(E, *P(x2, y), 5.5 * TS, C('#f1bd9f'), 0.6, .45, .3, None, .25, 0.5)
        for j in range(2): glow_dot(E, *P(x2 + R.uniform(-3, 3), y + R.uniform(-1, 1)), 0.7 * TS, C('#5a2a2a') * -1, 0.5)
    for rr in (0.32, 0.5, 0.68):                       # 가시층(다각형 세포)
        for x in np.arange(TX0, TX1, 8.5):
            x2 = x + R.uniform(-2.5, 2.5) + (4 if rr == 0.5 else 0); y = SURF + rr * bo(x2) + R.uniform(-1, 1)
            sphere(E, *P(x2, y), 4.6 * TS, C('#eba78d') * R.uniform(.95, 1.04), 0.55, .5, .35, None, .3, 0.85)
            sphere(E, *P(x2 + 0.6, y + 0.4), 1.6 * TS, C('#b56a78'), 0.5, .4, .2)
    for x in np.arange(TX0, TX1, 5.2):                 # 기저층(세로로 긴 세포 + 멜라닌)
        y = SURF + bo(x) - 3.6
        sphere(E, *P(x, y), 2.9 * TS, C('#c9796c'), 0.85, .45, .3, None, .3, 1.5)
        sphere(E, *P(x, y + 0.5), 1.3 * TS, C('#7a3d55'), 0.7, .4, .2, None, .1, 1.4)
        if R.random() < 0.35: glow_dot(E, *P(x + R.uniform(-2, 2), y - 3), 0.8 * TS, -C('#a06a40') * 0.6, 0.6)
    return np.clip(E, 0, 1)


def _build_top():
    """조각(블록) 윗면: 피부 겉면(주름·땀구멍·결)."""
    Wt, Ht = int(920 * TOPS), int(TOPDEP * TOPS)
    R = np.random.default_rng(303)
    yy, xx = np.mgrid[0:Ht, 0:Wt].astype(np.float32); sx = xx / TOPS - 460; dd = yy / TOPS / TOPDEP
    T = np.broadcast_to(C('#f1b79b'), (Ht, Wt, 3)).copy()
    T *= (0.93 + 0.12 * vnoise((Ht, Wt), 40, 7) + 0.06 * (vnoise((Ht, Wt), 8, 8) - 0.5))[..., None]
    q = sx * 0.9; r = dd * TOPDEP * 2.2
    cr = np.exp(-(np.sin((q + r) * 0.11) * 5) ** 2) * 0.5 + np.exp(-(np.sin((q - r) * 0.13 + 1) * 5) ** 2) * 0.4
    T *= (1 - 0.12 * cr * vnoise((Ht, Wt), 30, 9))[..., None]
    T *= (1.04 - 0.22 * dd)[..., None]
    im = u8(T); dr = ImageDraw.Draw(im, 'RGBA')
    for i in range(700):
        x, y = R.uniform(0, Wt), R.uniform(0, Ht); rr = R.uniform(0.8, 1.6) * TOPS
        dr.ellipse([x - rr, y - rr * 0.6, x + rr, y + rr * 0.6], fill=(150, 80, 70, 90))
    im = im.filter(ImageFilter.GaussianBlur(0.6))
    return f32(im)


def tex():
    if _TEX: return _TEX
    data = None
    if os.path.exists(CACHE):
        try: data = dict(np.load(CACHE))
        except Exception: data = None
    if data is None:
        data = {'D': (np.clip(_build_dermis(), 0, 1) * 255).astype(np.uint8), 'E': (_build_epi() * 255).astype(np.uint8),
                'T': (_build_top() * 255).astype(np.uint8)}
        tmp = CACHE + f'.{os.getpid()}.npz'; np.savez(tmp, **data); os.replace(tmp, CACHE)
    for k in ('D', 'E', 'T'):
        im = Image.fromarray(data[k]); lv = [im]
        for _ in range(2): im = im.resize((im.width // 2, im.height // 2), Image.LANCZOS); lv.append(im)
        _TEX[k] = lv
    return _TEX


def sec_mat(cam, W, H, X0, Y0, S):
    a = S / cam.z
    return (a, 0, (cam.cx - W / 2 / cam.z - X0) * S, 0, a, (cam.cy - H / 2 / cam.z - Y0) * S)


# ====================================================================== 모낭 한 세트
class Fol:
    pass


def fol_geom(bx, by, pull, surf_fn):
    g = Fol(); a = math.radians(30 - 22 * pull); g.a = a
    g.d = np.array([-math.sin(a), -math.cos(a)]); g.nr = np.array([math.cos(a), -math.sin(a)])
    g.base = np.array([bx, by], float); s = (SURF - by) / g.d[1]
    for _ in range(2):
        ex = g.base + g.d * s; sy = float(surf_fn(np.array([ex[0]]))[0]); s = (sy - by) / g.d[1]
    g.s_top = s; g.P = lambda q: g.base + g.d * q
    g.A = g.P(0.47 * s) + g.nr * 17                     # 입모근 → 모낭(팽대부, 피지샘 아래)
    g.B = np.array([bx + 158, -64.0])                    # 입모근 → 진피 위쪽(표피 바로 아래)
    sag = 22 * (1 - pull); mid = (g.A + g.B) / 2 + np.array([0, sag])
    g.mus = bez(g.A, mid, g.B, 13)
    g.exit = g.P(s)
    return g


def surf_maker(t, fols, pull, wave=4.0):
    ex = []
    for (bx, by) in fols:
        a = math.radians(30 - 22 * pull); ex.append((bx - math.tan(a) * (by - SURF), bx + 158))

    def f(wx):
        y = SURF + wave * np.sin(wx * 0.025 + t * 0.5)
        for e, m in ex:
            y = y - pull * 17 * np.exp(-((wx - e) / 72) ** 2) + pull * 7 * np.exp(-((wx - m) / 36) ** 2)
        return y
    return f


def draw_follicle(cv, cam, t, g, pull, nerve=0.0, stem=None, hair_out=True, hair_len=1.0, glow_mus=0.0):
    z = cam.z; S = lambda p: cam.p(float(p[0]), float(p[1])); P = g.P; d, nr, st = g.d, g.nr, g.s_top
    # 결합조직초 · 바깥뿌리집 · 속뿌리집
    tube(cv, [S(P(-6)), S(P(st - 30))], z * 27, C('#b65e57'), spec=.18, rim=.3, r1=z * 24)
    tube(cv, [S(P(-2)), S(P(st - 26))], z * 21, C('#efbfa5'), spec=.3, rim=.25, r1=z * 18.5, sss=.4)
    tube(cv, [S(P(20)), S(P(st * 0.6))], z * 12.5, C('#f7e2b6'), spec=.35, r1=z * 10.5)
    # 모구(털망울) + 멜라닌 + 진피유두
    sphere(cv, *S(g.base + np.array([0, 4])), z * 38, C('#ecb594'), 1, .35, .35, None, .35)
    ink = Ink(cv); R = np.random.default_rng(17)
    for i in range(26):
        an = R.uniform(-2.6, -0.5); rr = R.uniform(20, 33)
        x, y = S(g.base + np.array([math.cos(an) * rr, 4 + math.sin(an) * rr * 0.8]))
        ink.ellipse(x, y, z * 1.6, z * 1.6, (0.35, 0.2, 0.12), 0.7)
    ink.over()
    sphere(cv, *S(g.base + np.array([0, 16])), z * 15.5, C('#d4495a'), 1, .5, .35)
    # 털줄기(안쪽): 아래는 덜 굳은 밝은 갈색
    tube(cv, [S(P(12)), S(P(70))], z * 7.4, C('#9a6a47'), spec=.5, r1=z * 7.3)
    tube(cv, [S(P(62)), S(P(st))], z * 7.3, C('#3a2318'), spec=.75, r1=z * 7)
    # 피지샘(모낭 옆 노란 꽈리, 입모근보다 위)
    g0 = P(0.70 * st) + nr * 46; L = lambda a, b, r: (*S(g0 + d * a + nr * b), z * r * 1.3)
    tube(cv, [S(g0 - nr * 12 + d * 6), S(P(0.74 * st) + nr * 14)], z * 6, C('#e9c27a'), spec=.4)
    for (a_, b_, r_, cc) in [(-13, 2, 12, '#f5d27e'), (13, 4, 11.5, '#f3cc74'), (0, 14, 11, '#f7d888'), (2, -6, 12.5, '#f2c96e'), (-6, 20, 8, '#f5d27e')]:
        x, y, rr = L(a_, b_, r_); sphere(cv, x, y, rr, C(cc), 0.97, .6, .5, C('#fff4c0'), .45)
    ink = Ink(cv)
    for i, (a, b) in enumerate([(-13, 2), (13, 4), (0, 14), (2, -6), (-8, 6), (8, 10), (-4, 18)]):
        x, y = S(g0 + d * a * 1.3 + nr * b * 1.3); ink.ellipse(x, y, z * 2.4, z * 2.4, (0.85, 0.62, 0.3), 0.45)
    ink.over(0.6)
    # 입모근(민무늬근 다발) — 수축하면 짧고 굵고 밝아짐
    pts = g.mus; n = len(pts); sc = [cam.p(*p) for p in pts]
    col = mixc(C('#c23e3d'), C('#f0584b'), pull)
    balls = []
    for i in range(n):
        s = i / (n - 1); r = (4.5 + 8.5 * math.sin(math.pi * s) ** 0.8) * (1 + 0.38 * pull)
        balls.append((sc[i][0], sc[i][1], z * r))
    fine = bez(*[np.array(sc[i]) for i in (0, n // 2, n - 1)], 24)
    fr_ = [z * (5.0 + 10.5 * math.sin(math.pi * i / 23) ** 0.8) * (1 + 0.38 * pull) for i in range(24)]
    spindle(cv, fine, fr_, col, spec=.55, rim=.45, sss=.35)
    ink = Ink(cv)
    for k in (-0.45, 0.0, 0.45):
        q = []
        for i in range(1, n - 1):
            a_ = np.array(sc[i + 1]) - np.array(sc[i - 1]); a_ /= np.linalg.norm(a_) + 1e-6
            pp = np.array([-a_[1], a_[0]]); q.append(tuple(np.array(sc[i]) + pp * balls[i][2] * k * 0.8))
        ink.line(q, (1.0, 0.75, 0.68), z * 1.3, 0.28 + 0.25 * pull)
    ink.over(0.5)
    if pull > 0.05 or glow_mus > 0:
        for j in range(3):
            s = (t * 1.6 + j / 3) % 1; i = int(s * (n - 1)); glow_dot(cv, *sc[i], z * 9, C('#ff8a6a'), 0.35 * max(pull, glow_mus))
    # 교감신경: 줄기 → 근육을 감고 → 팽대부(줄기세포)까지
    if nerve > 0:
        N0 = np.array([g.base[0] + 255, trunk_y(g.base[0] + 255)]); M = pts[7]
        npts = bez(N0, (g.base[0] + 240, 110), M + np.array([40, 46]), 18, M + np.array([4, 10]))
        ns = [cam.p(*p) for p in npts]
        tube(cv, ns, z * 4.6, C('#f2d27c'), spec=.65, rim=.4, r1=z * 3.2)
        ink_b = Ink(cv); ink_f = Ink(cv); wraps = []
        for j in range(2):
            line_pts = []
            for i in range(1, n - 1):
                s = i / (n - 1)
                a_ = np.array(sc[i + 1]) - np.array(sc[i - 1]); a_ /= np.linalg.norm(a_) + 1e-6; pp = np.array([-a_[1], a_[0]])
                ph = s * 15 + j * math.pi; r = balls[i][2] * 1.05
                line_pts.append((np.array(sc[i]) + pp * r * math.cos(ph), math.sin(ph)))
            line_pts = line_pts[::-1]
            pl = [p for p, _ in line_pts]
            for i in range(len(pl) - 1):
                (ink_f if line_pts[i][1] > 0 else ink_b).line([tuple(pl[i]), tuple(pl[i + 1])], (1.0, 0.9, 0.55), z * 1.6, 0.95)
            wraps.append(pl)
        bul = [cam.p(*(P(st * (0.47 - 0.1 * q)) + nr * (24 - 4 * math.sin(q * 6)))) for q in np.linspace(0, 1, 8)]
        ink_f.line(bul, (1.0, 0.9, 0.55), z * 1.4, 0.85)
        ink_b.over(); ink_f.over()
        pulse_along(cv, ns, (t * 1.2) % 1, C('#ffd84a'), z * 7, n=2, spacing=0.5)
        for pl in wraps:
            pulse_along(cv, np.array(pl), (t * 1.2 + 0.3) % 1, C('#fff2a0'), z * 4.5, n=1)
        pulse_along(cv, np.array(bul), (t * 1.2 + 0.6) % 1, C('#fff2a0'), z * 4, n=1)
        glow_dot(cv, *ns[-1], z * 10, C('#ffd84a'), 0.25 * nerve)
    # 줄기세포(팽대부)
    if stem is not None:
        R = np.random.default_rng(5); cc = mixc(C('#8ea2b6'), C('#8ff2ff'), clamp(stem * 1.4))
        for i in range(9):
            side = 1 if i % 2 == 0 else -1; s = st * (0.38 + 0.18 * i / 8)
            p = P(s) + nr * side * (22 + R.uniform(-1, 2)); x, y = cam.p(*p)
            div = clamp((stem - 0.45) * 2.2); off = d * (-10 * div)
            r = z * 6.8 * (1 + 0.04 * math.sin(t * 5 + i))
            if stem > 0.05: glow_dot(cv, x, y, z * 12, C('#5fd8ff'), 0.32 * stem)
            cell(cv, x, y, r, cc, nuc=mixc(C('#506078'), C('#2a8fb0'), stem), a=0.95, t=t)
            if div > 0:
                x2, y2 = cam.p(*(p + off)); cell(cv, x2, y2, r * (0.6 + 0.4 * div), cc, nuc=C('#2a8fb0'), a=0.9 * div, t=t)
        if stem > 0.4:      # 깨어난 신호가 모구(털 만드는 곳) 쪽으로 흐름
            for i in range(10):
                fr = (t * 0.9 + i / 10) % 1; s = st * 0.42 * (1 - fr) + 8 * fr
                x, y = cam.p(*(P(s) + nr * (14 if i % 2 else -14)))
                glow_dot(cv, x, y, z * 4, C('#7fe8ff'), 0.9 * clamp((stem - 0.4) * 2.5) * math.sin(fr * math.pi))
    if hair_out: draw_hair_out(cv, cam, g, hair_len, t)


def draw_hair_out(cv, cam, g, hair_len, t):
    z = cam.z; E = g.exit; d = g.d; nr = g.nr; Lh = 235 * hair_len
    sway = 0.03 * math.sin(t * 2.1)
    dd = d * math.cos(sway) + nr * math.sin(sway)
    pts = bez(cam.p(*(E - d * 4)), cam.p(*(E + dd * Lh * 0.5 - nr * 5)), cam.p(*(E + dd * Lh - nr * 16)), 8)
    tube(cv, pts, z * 7, C('#33201a'), spec=.85, rim=.45, r1=z * 3)
    ink = Ink(cv); hl = [(x - z * 2.2, y - z * 1.2) for x, y in pts[1:-1]]
    ink.line(hl, (1, 0.9, 0.85), z * 1.4, 0.35); ink.over(0.6)


# ====================================================================== 단면 장면
def air_bg(cv, cold=0.0, t=0.0):
    if cold <= 0: bgx(cv, '#2a0f14', '#120507', glow='#6a2228', glow_xy=(0.42, 0.18), glow_r=0.75)
    else:
        a = cv.copy(); b = cv.copy()
        bgx(a, '#2a0f14', '#120507', glow='#6a2228', glow_xy=(0.42, 0.18), glow_r=0.75)
        bgx(b, '#0a1a33', '#040914', glow='#2a6aa8', glow_xy=(0.42, 0.15), glow_r=0.8)
        cv[:] = a * (1 - cold) + b * cold


def section(cv, cam, t, pull=0.0, fols=((0, 150),), nerve=0.0, stem=None, hair_out=True, wave=4.0, cold=0.0, hair_len=1.0, glow_mus=0.0, dust=True):
    H, W = cv.shape[:2]; tx = tex()
    air_bg(cv, cold, t)
    if dust:
        particles(cv, 11, 14, t, C('#ffd9c8') if cold < 0.5 else C('#cfe8ff'), area=(0, 0, W, H * 0.5), r=(1, 2.4), speed=(-4, -12), a=0.25)
    sf = surf_maker(t, fols, pull, wave)
    Dw = affine_sample(tx['D'], TS, sec_mat(cam, W, H, TX0, TY0, TS), (W, H))
    xs = np.arange(W, dtype=np.float32); wx = cam.cx + (xs - W / 2) / cam.z
    sw = sf(wx); sy = H / 2 + (sw - cam.cy) * cam.z
    bw = sw + EPI + ridge(wx); by = H / 2 + (bw - cam.cy) * cam.z
    Y = np.arange(H, dtype=np.float32)[:, None]
    md = np.clip(Y - sy[None, :] + 0.5, 0, 1)[..., None]
    cv[:] = cv * (1 - md) + Dw * md
    # 표피(세로로 밀어 올려 소름 볼록 반영)
    Es = affine_sample(tx['E'], TS, sec_mat(cam, W, H, TX0, EY0, TS), (W, H))
    off = (sw - SURF) * cam.z
    yi = np.clip(np.round(Y - off[None, :]).astype(np.int32), 0, H - 1); xi = np.broadcast_to(np.arange(W)[None, :], (H, W))
    Ed = Es[yi, xi]
    me = (np.clip(Y - sy[None, :] + 0.5, 0, 1) * np.clip(by[None, :] - Y + 0.5, 0, 1))[..., None]
    cv[:] = cv * (1 - me) + Ed * me
    sh = np.exp(-((Y - by[None, :] - 1.5 * cam.z) / (2.2 * cam.z)) ** 2)[..., None] * 0.18     # 기저막 그림자
    cv[:] -= sh * C('#6a2020')
    gl = np.exp(-((Y - sy[None, :] - 1.2) / max(1.0, 1.1 * cam.z)) ** 2)[..., None]
    cv[:] += gl * (C('#ffe9de') * 0.45 if cold < 0.5 else C('#d8f0ff') * 0.5)
    gs = []
    for (bx, by_) in fols:
        g = fol_geom(bx, by_, pull, sf); gs.append(g)
        draw_follicle(cv, cam, t, g, pull, nerve=nerve, stem=stem, hair_out=hair_out, hair_len=hair_len, glow_mus=glow_mus)
    return gs, sf


def fg_bokeh(cv, t, seed=5, col='#ffb8a0', n=5):
    H, W = cv.shape[:2]; R = np.random.default_rng(seed)
    for i in range(n):
        x = (R.uniform(0, W) + 14 * t * (1 + i % 3)) % (W + 120) - 60; y = R.uniform(0, H); r = R.uniform(18, 40)
        glow_dot(cv, x, y, r, C(col), 0.06 + 0.04 * math.sin(t + i))


def follicle_muscle(c):
    cam = cam_push(c.cv, c.u, 1.12, 1.42, cx=(-10, 25), cy=(-30, -5))
    section(c.cv, cam, c.t, pull=0.04 * (1 + math.sin(c.t * 3)) / 2)
    if c.u > 0.3: label(c.cv, '입모근', *cam.p(150, 10), size=32, box=(0.82, 0.18, 0.2))
    fg_bokeh(c.cv, c.t); bloom(c.cv, 0.8, 8, 0.4); fin(c.cv, c.rng)


def muscle_pull(c):
    p = eout(clamp((c.u - 0.08) * 2.4)) * (0.9 + 0.1 * math.sin(c.t * 14) * (1 - c.u))
    cam = cam_push(c.cv, c.u, 0.98, 1.1, cx=(-40, -50), cy=(-60, -70))
    section(c.cv, cam, c.t, pull=p, glow_mus=0.4)
    if 0.12 < c.u < 0.9:
        a = min(1, (c.u - 0.12) * 5) * min(1, (0.9 - c.u) * 6)
        g = fol_geom(0, 150, p, surf_maker(c.t, ((0, 150),), p))
        m = g.mus[6]; arrow(c.cv, *cam.p(m[0] + 40, m[1] - 10), *cam.p(m[0] - 30, m[1] + 20), col=(1, 0.86, 0.1), w=7, a=a)
    fg_bokeh(c.cv, c.t); bloom(c.cv, 0.78, 8, 0.45); fin(c.cv, c.rng)


def nerve_signal(c):
    cam = cam_push(c.cv, c.u, 1.25, 1.5, cx=(110, 80), cy=(60, 30))
    section(c.cv, cam, c.t, pull=0.25 + 0.06 * math.sin(c.t * 6), nerve=1.0, dust=False)
    if c.u > 0.25:
        x, y = cam.p(255, 170); label(c.cv, '교감신경', min(615, x + 70), y, size=32, box=(0.72, 0.56, 0.05))
    fg_bokeh(c.cv, c.t, col='#ffe08a'); bloom(c.cv, 0.72, 10, 0.6); fin(c.cv, c.rng)


def stem_cell_wake(c):
    cam = cam_push(c.cv, c.u, 1.7, 2.15, cx=(-40, -55), cy=(10, 15))
    section(c.cv, cam, c.t, pull=0.25, nerve=1.0, stem=eout(clamp(c.u * 1.5)), dust=False)
    if c.u > 0.35: label(c.cv, '줄기세포', *cam.p(-160, 45), size=32, box=(0.08, 0.45, 0.72))
    fg_bokeh(c.cv, c.t, col='#8fe8ff'); bloom(c.cv, 0.7, 10, 0.7); fin(c.cv, c.rng)


# ====================================================================== 피부 조각(블록) 장면
SLX0, SLX1, SLY1 = -460.0, 460.0, 430.0
SLO = np.array([95.0, -150.0])
_TOPHAIR = None


def top_hairs():
    global _TOPHAIR
    if _TOPHAIR is None:
        R = np.random.default_rng(44); L = []
        for dd in np.arange(0.12, 0.98, 0.14):
            for sx in np.arange(-440, 445, 48):
                L.append((sx + R.uniform(-14, 14), dd + R.uniform(-0.04, 0.04), R.uniform(0.8, 1.15), R.uniform(-0.12, 0.12)))
        L.sort(key=lambda q: -q[1]); _TOPHAIR = L
    return _TOPHAIR


def slab(cv, cam, t, pull, stem=None, nerve=0.0, cold=0.0):
    H, W = cv.shape[:2]; tx = tex(); z = cam.z
    bgx(cv, '#1c0b12', '#06030a', glow='#4c1c2c', glow_xy=(0.55, 0.42), glow_r=0.75)
    if cold > 0:
        b2 = cv.copy(); bgx(b2, '#0a1730', '#03060f', glow='#24508a', glow_xy=(0.55, 0.42), glow_r=0.75); cv[:] = cv * (1 - cold) + b2 * cold
    bokeh(cv, 9, 10, t, ['#ff9a80', '#ffd0a0', '#ff6a7a'], r=(10, 34), a=0.08)
    sx0, sy0 = cam.p(SLX0 + 40, SLY1 + 10); sx1, _ = cam.p(SLX1 + SLO[0] * 0.6, SLY1)
    ink = Ink(cv); ink.ellipse((sx0 + sx1) / 2, sy0 + 6 * z, (sx1 - sx0) / 2 + 30 * z, 26 * z, (0, 0, 0), 0.7); ink.over(14 * z + 2)
    bgc = cv.copy()
    fols = ((-330, 150), (0, 150), (330, 150))
    tmp = np.zeros_like(cv)
    gs, sf = section(tmp, cam, t, pull=pull, fols=fols, nerve=nerve, stem=stem, hair_out=False, wave=0.0, cold=cold, dust=False)
    WX, WY = screen_grid(cv, cam)
    soft = 1.2 / z
    m = (np.clip((WX - SLX0) / soft, 0, 1) * np.clip((SLX1 - WX) / soft, 0, 1) * np.clip((WY - SURF) / soft + 0.5, 0, 1) * np.clip((SLY1 - WY) / soft, 0, 1))[..., None]
    shade_f = np.clip(1.02 - (WY - SURF) / 1400, 0.7, 1.05)[..., None]
    cv[:] = bgc * (1 - m) + tmp * shade_f * m
    # 윗면
    k = SLO[0] / SLO[1]; S = TOPS
    mat = (S / z, -S * k / z, S * (cam.cx - W / 2 / z - k * (cam.cy - H / 2 / z - SURF) + 460),
           0, S * TOPDEP / (SLO[1] * z), (S * TOPDEP / SLO[1]) * (cam.cy - H / 2 / z - SURF))
    Tw = affine_sample(tx['T'], S, mat, (W, H))
    dd = (WY - SURF) / SLO[1]; sxx = WX - SLO[0] * dd
    mt = (np.clip(dd / (soft / 150) + 0.5, 0, 1) * np.clip((1 - dd) / (soft / 150), 0, 1) * np.clip((sxx - SLX0) / soft, 0, 1) * np.clip((SLX1 - sxx) / soft, 0, 1))[..., None]
    sheen = (np.exp(-((dd - 0.35) / 0.25) ** 2) * 0.1)[..., None]
    if cold > 0: Tw = Tw * (1 - 0.18 * cold) + C('#bcd8ff') * 0.18 * cold
    cv[:] = cv * (1 - mt) + (Tw + sheen) * mt
    # 오른쪽 옆면(진피 텍스처 잘라 붙이고 어둡게)
    a = TS * 120 / (SLO[0] * z); c0 = TS * (460 - TX0 + 120 * (cam.cx - W / 2 / z - 460) / SLO[0])
    a2 = -TS * SLO[1] / (SLO[0] * z); b2 = TS / z; c2 = TS * (cam.cy - H / 2 / z - SLO[1] * (cam.cx - W / 2 / z - 460) / SLO[0] - TY0)
    Sw = affine_sample(tx['D'], TS, (a, 0, c0, a2, b2, c2), (W, H))
    ds = (WX - SLX1) / SLO[0]; ys_ = WY - SLO[1] * ds
    ms = (np.clip(ds / (soft / 95) + 0.5, 0, 1) * np.clip((1 - ds) / (soft / 95), 0, 1) * np.clip((ys_ - SURF) / soft + 0.5, 0, 1) * np.clip((SLY1 - ys_) / soft, 0, 1))[..., None]
    epi = (np.clip((SURF + EPI - ys_) / 2, 0, 1))[..., None]
    side = Sw * (1 - epi) + C('#eaa58b') * epi
    cv[:] = cv * (1 - ms) + side * 0.62 * ms
    ink = Ink(cv)      # 모서리 빛
    ink.line([cam.p(SLX0, SURF), cam.p(SLX1, SURF)], (1, 0.92, 0.86), 1.6 * z + 0.6, 0.75)
    ink.line([cam.p(SLX1, SURF), cam.p(SLX1 + SLO[0], SURF + SLO[1])], (1, 0.9, 0.85), 1.2 * z + 0.4, 0.5)
    ink.line([cam.p(SLX1, SURF), cam.p(SLX1, SLY1)], (1, 0.85, 0.8), 1.0 * z + 0.4, 0.35)
    ink.over(0.4)
    # 윗면 소름 돌기 + 털
    pa = math.radians(30 - 22 * pull)
    sh = Ink(cv); hi = Ink(cv); hs = Ink(cv)
    for (sx, d_, s_, yaw) in top_hairs():
        x, y = cam.p(sx + SLO[0] * d_, SURF + SLO[1] * d_)
        if pull > 0.02:
            sh.ellipse(x + 3 * z, y + 2.5 * z, 15 * z, 6 * z, (0.35, 0.12, 0.1), 0.45 * pull)
            hi.ellipse(x - 2 * z, y - 2 * z, 11 * z, 4.4 * z, (1, 0.86, 0.78), 0.5 * pull)
        hs.ellipse(x, y, 1.8 * z, 1.0 * z, (0.25, 0.1, 0.08), 0.8)
    sh.over(3 * z); hi.over(2.5 * z); hs.over()
    ink = Ink(cv); hl = Ink(cv)
    for (sx, d_, s_, yaw) in top_hairs():
        x, y = cam.p(sx + SLO[0] * d_, SURF + SLO[1] * d_)
        ang = pa + yaw + 0.04 * math.sin(t * 2 + sx); L = 78 * s_ * z
        dv = np.array([-math.sin(ang), -math.cos(ang)])
        mid = (x + dv[0] * L * 0.5 - 3 * z, y + dv[1] * L * 0.5); tip = (x + dv[0] * L - 9 * z, y + dv[1] * L)
        ink.line([(x, y), mid], (0.2, 0.12, 0.09), 3.6 * z, 0.95); ink.line([mid, tip], (0.2, 0.12, 0.09), 2.2 * z, 0.95)
        hl.line([(x - 1.2 * z, y - 0.5 * z), (mid[0] - 1.2 * z, mid[1])], (1, 0.9, 0.85), 1.0 * z, 0.35)
    ink.over(); hl.over(0.5)
    for g in gs: draw_hair_out(cv, cam, g, 0.9, t)
    return gs


def skin_zoom(c):
    e = ease(c.u)
    cam = Cam(c.cv, lerp(40, -30, e), lerp(70, 20, e), lerp(0.7, 1.1, e))
    slab(c.cv, cam, c.t, 0.0)
    ink = Ink(c.cv)      # 털마다 동그라미 표시(하나씩 켜짐)
    for i, bx in enumerate((-330, 0, 330)):
        a = clamp((c.u - 0.15 - i * 0.12) * 5) * (1 if i == 1 else clamp((0.85 - c.u) * 4))
        if a <= 0: continue
        g = fol_geom(bx, 150, 0.0, lambda xs: np.full_like(xs, SURF))
        x, y = cam.p(*g.P(g.s_top * 0.55)); ink.ring(x, y, cam.z * (44 + 4 * math.sin(c.t * 6)), (1, 0.86, 0.2), 3.2, a)
    ink.over()
    bloom(c.cv, 0.82, 8, 0.4); fin(c.cv, c.rng)


def skin_zoom_out(c):
    e = ease(c.u)
    cam = Cam(c.cv, lerp(-20, 55, e), lerp(30, 90, e), lerp(1.15, 0.58, e))
    slab(c.cv, cam, c.t, 0.85 + 0.1 * math.sin(c.t * 5), nerve=1.0, stem=0.8)
    bloom(c.cv, 0.78, 9, 0.5); fin(c.cv, c.rng)




# ====================================================================== 훅: 팔에 소름이 쫙
ARM_R = 150.0
_ARM = None
_NT = None


def arm_pts():
    global _ARM
    if _ARM is None:
        R = np.random.default_rng(7); L = []
        for al in np.arange(-600, 640, 26):
            for arc in np.arange(-240, 241, 23):
                L.append((al + R.uniform(-9, 9), arc + R.uniform(-8, 8), R.uniform(0.75, 1.25), R.uniform(-0.35, 0.35), R.uniform(0.8, 1.2)))
        _ARM = np.array(L, np.float32)
    return _ARM


def noise_tile():
    global _NT
    if _NT is None: _NT = (vnoise((512, 512), 6, 31) * 0.6 + vnoise((512, 512), 24, 32) * 0.4).astype(np.float32)
    return _NT


def arm_yc(wx): return 98 - 0.05 * wx + 0.00008 * wx ** 2


def arm_goosebumps(c):
    cv = c.cv; H, W = cv.shape[:2]; u, t = c.u, c.t
    cam = cam_push(cv, u, 1.25, 1.45, cx=(-40, 30), cy=(8, 0))
    sk = clamp(u * 2.5) * (1 - 0.6 * u)
    cam.cx += 1.6 * math.sin(t * 37) * sk; cam.cy += 0.9 * math.sin(t * 43) * sk
    z = cam.z
    bgx(cv, '#050a18', '#0a1730', glow='#1e5a96', glow_xy=(0.3, 0.1), glow_r=0.9)
    bokeh(cv, 3, 14, t, ['#6ab8ff', '#9fd8ff', '#3a7ad0'], r=(8, 26), a=0.1, drift=(-30, 8))
    front = lerp(-640, 660, eout(clamp(u * 1.3)))
    xs = np.arange(W, dtype=np.float32); wxs = cam.cx + (xs - W / 2) / z; ycs = arm_yc(wxs)
    y0 = max(0, int((H / 2 + (ycs - ARM_R - cam.cy) * z).min()) - 2); y1 = min(H, int((H / 2 + (ycs + ARM_R - cam.cy) * z).max()) + 3)
    Y = np.arange(y0, y1, dtype=np.float32)[:, None]; wy = cam.cy + (Y - H / 2) / z
    v = (wy - ycs[None, :]) / ARM_R; vc = np.clip(v, -0.999, 0.999); nz = np.sqrt(1 - vc * vc)
    arc = ARM_R * np.arcsin(vc)
    hf = np.zeros(v.shape, np.float32)
    P = arm_pts(); va = np.sin(P[:, 1] / ARM_R); nza = np.cos(P[:, 1] / ARM_R)
    sxa = W / 2 + (P[:, 0] - cam.cx) * z; sya = H / 2 + (arm_yc(P[:, 0]) + ARM_R * va - cam.cy) * z
    amp = np.clip((front - P[:, 0]) / 160, 0, 1); amp = amp * amp * (3 - 2 * amp)
    vis = (nza > 0.12) & (sxa > -30) & (sxa < W + 30)
    for i in np.nonzero(vis & (amp > 0.02))[0]:
        sx_, sy_ = 6.5 * z, 6.5 * z * nza[i]; x, y = sxa[i], sya[i] - y0
        a0, a1 = int(x - 3 * sx_), int(x + 3 * sx_) + 1; b0, b1 = int(y - 3 * sy_ - 1), int(y + 3 * sy_) + 2
        a0c, a1c, b0c, b1c = max(0, a0), min(W, a1), max(0, b0), min(hf.shape[0], b1)
        if a1c <= a0c or b1c <= b0c: continue
        gx_ = np.arange(a0c, a1c, dtype=np.float32)[None, :] - x; gy_ = np.arange(b0c, b1c, dtype=np.float32)[:, None] - y
        hf[b0c:b1c, a0c:a1c] += amp[i] * P[i, 2] * 3.6 * z * np.exp(-(gx_ ** 2 / (2 * sx_ ** 2) + gy_ ** 2 / (2 * sy_ ** 2)))
    gy, gx = np.gradient(hf)
    n = np.stack([-gx * 0.9, vc - gy * 0.9, nz], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    NT = noise_tile()
    ti = (np.broadcast_to(wxs[None, :], v.shape).astype(np.int32) % 512); tj = (arc.astype(np.int32) % 512)
    nn = NT[tj, ti]
    cr = np.exp(-(np.sin(wxs[None, :] * 0.08 + arc * 0.05) * 4) ** 2) * 0.5 + np.exp(-(np.sin(wxs[None, :] * 0.06 - arc * 0.09) * 4) ** 2) * 0.4
    alb = C('#eba88c') * (0.92 + 0.14 * nn - 0.07 * cr)[..., None]
    L1 = np.array([-0.35, -0.8, 0.5]); L1 /= np.linalg.norm(L1); Hh = L1 + np.array([0, 0, 1.0]); Hh /= np.linalg.norm(Hh)
    nd = (n * L1).sum(-1); diff = np.clip((nd + 0.3) / 1.3, 0, 1)[..., None]
    L2 = np.array([0.6, 0.5, 0.6]); L2 /= np.linalg.norm(L2); fill = np.clip((n * L2).sum(-1), 0, 1)[..., None]
    sp = np.clip((n * Hh).sum(-1), 0, 1)[..., None]
    rimk = ((1 - n[..., 2:3]) ** 2.4) * np.clip(-vc[..., None] * 1.5 + 0.2, 0, 1)
    col = alb * (0.14 + 0.78 * diff * C('#eef4ff')) + alb * fill * C('#7a4a3a') * 0.35 + alb * C('#5a0c06') * diff * (1 - diff) * 1.6
    col = col + sp ** 30 * 0.14 + sp ** 6 * 0.04 + rimk * C('#6ac8ff') * 0.9
    fz = np.exp(-((wxs[None, :] - front) / 55) ** 2)[..., None]
    col = col + fz * C('#7fd4ff') * 0.28 * (nz[..., None] ** 0.5)
    m = np.clip((1 - np.abs(v)) * ARM_R * z * 0.5, 0, 1)[..., None]
    cv[y0:y1] = cv[y0:y1] * (1 - m) + col * m
    # 털 그림자 + 털
    shd = Ink(cv); hr = Ink(cv); hl = Ink(cv)
    for i in np.nonzero(vis)[0]:
        x, y = sxa[i], sya[i]; a = amp[i]; q = (front - P[i, 0]) / 70
        spring = 14 * math.sin(clamp(q) * math.pi) if 0 < q < 1 else 0.0
        th = math.radians(9 + 62 * a + spring)
        yaw = P[i, 3]; T = np.array([math.cos(yaw), math.sin(yaw) * nza[i], -math.sin(yaw) * va[i]])
        N = np.array([0, va[i], nza[i]]); d = T * math.cos(th) + N * math.sin(th)
        L = 30 * P[i, 4] * z
        tip = (x + d[0] * L, y + d[1] * L); mid = (x + d[0] * L * 0.5 + 1.2 * z, y + d[1] * L * 0.5 + 0.6 * z)
        st_ = (x + d[0] * L * math.cos(th) + 0.3 * L * math.sin(th), y + d[1] * L + 0.45 * L * math.sin(th))
        shd.line([(x, y), st_], (0.25, 0.08, 0.06), 1.8 * z, 0.3)
        hr.line([(x, y), mid], (0.17, 0.1, 0.07), 1.9 * z, 0.95); hr.line([mid, tip], (0.17, 0.1, 0.07), 1.2 * z, 0.95)
        if va[i] < 0.2: hl.line([(x - 0.6, y - 0.8), (mid[0] - 0.6, mid[1] - 0.8)], (0.6, 0.85, 1.0), 0.8 * z, 0.35)
    shd.over(1.0); hr.over(); hl.over()
    particles(cv, 5, 40, t, C('#e6f4ff'), area=(0, 0, W, H), r=(0.8, 2.2), speed=(20, 60), a=0.5)
    fg = Ink(cv)
    R = np.random.default_rng(12)
    for i in range(7):      # 앞쪽 흐린 눈송이(깊이감)
        x = (R.uniform(0, W) + 60 * t * R.uniform(0.6, 1.4)) % (W + 80) - 40; y = (R.uniform(0, H) + 40 * t) % (H + 60) - 30
        snowflake(fg, x, y, R.uniform(10, 18), t * R.uniform(-1, 1), (0.85, 0.95, 1.0), 0.6, 2.2)
    fg.over(2.2)
    bloom(cv, 0.75, 10, 0.55); fin(cv, c.rng, vig=0.5)


# ====================================================================== 추위·공포
_FROST = None


def frost_maps(H, W):
    global _FROST
    if _FROST is None:
        n = vnoise((H, W), 5, 41) * 0.5 + vnoise((H, W), 16, 42) * 0.35 + vnoise((H, W), 48, 43) * 0.15
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        dist = 1.0 - np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2)) / 1.414
        _FROST = (n.astype(np.float32), dist.astype(np.float32))
    return _FROST


def cold_snow(c):
    cv = c.cv; H, W = cv.shape[:2]; u, t = c.u, c.t
    cam = cam_push(cv, u, 1.0, 1.1, cx=(0, 0), cy=(25, 10)); z = cam.z
    bgx(cv, '#071430', '#020610', glow='#2a6ab0', glow_xy=(0.5, 0.42), glow_r=0.8)
    fl = math.exp(-((u - 0.52) / 0.035) ** 2) + 0.5 * math.exp(-((u - 0.62) / 0.02) ** 2)
    # 어둠 속 눈(공포) — 희미하게 깜빡
    blink = 1 if (t % 1.3) > 0.12 else 0.1
    for ex in (585, 625):
        glow_dot(cv, ex, 118, 6, C('#ff3030'), 0.55 * blink * (0.4 + 0.6 * clamp(u * 2)))
    far = Ink(cv); R = np.random.default_rng(3)
    for i in range(36):
        x = (R.uniform(0, W) + 25 * t * R.uniform(0.5, 1.5)) % W; y = (R.uniform(0, H) + 45 * t * R.uniform(0.6, 1.3)) % H
        snowflake(far, x, y, R.uniform(3, 7), t * R.uniform(-1, 1), (0.75, 0.88, 1.0), 0.55, 1.2)
    far.over(0.8)
    # 온도계
    lvl = lerp(-150, 75, eout(clamp(u * 1.35)))
    S = cam.p
    tube(cv, [S(0, -215), S(0, 112)], z * 26, C('#13203a'), a=0.75, spec=.2)
    sphere(cv, *S(0, 152), z * 50, C('#13203a'), 0.75, .2, .3)
    sphere(cv, *S(0, 152), z * 37, C('#ff2f3f'), 1, .75, .4, C('#ff9a9a'), .4)
    tube(cv, [S(0, 140), S(0, lvl)], z * 10, C('#ff2f3f'), spec=.8, rim=.4)
    glow_dot(cv, *S(0, lvl), z * 10, C('#ff6060'), 0.5)
    tk = Ink(cv)
    for j, yy_ in enumerate(np.arange(-195, 100, 22)):
        L = 16 if j % 2 == 0 else 9; tk.line([S(32, yy_), S(32 + L, yy_)], (0.85, 0.93, 1.0), 2.4 * z, 0.8)
    tk.over()
    tube(cv, [S(0, -215), S(0, 112)], z * 26, C('#cfe8ff'), a=0.22, spec=.95, rim=.8)
    sphere(cv, *S(0, 152), z * 50, C('#cfe8ff'), 0.22, .95, .8)
    hl = Ink(cv); hl.line([S(-13, -205), S(-13, 100)], (1, 1, 1), 4 * z, 0.55); hl.ellipse(*S(-20, 132), 7 * z, 11 * z, (1, 1, 1), 0.5); hl.over(1.2)
    # 유리에 낀 성에
    fr = Ink(cv); R = np.random.default_rng(9)
    for i in range(int(40 * clamp(u * 1.5))):
        yy_ = R.uniform(-210, 110); xx_ = R.choice([-1, 1]) * R.uniform(14, 24)
        fr.ellipse(*S(xx_, yy_), R.uniform(1, 2.6) * z, R.uniform(1, 2.6) * z, (0.95, 0.98, 1.0), 0.7)
    fr.over(0.6)
    # 앞쪽 큰 눈송이
    near = Ink(cv); R = np.random.default_rng(4)
    for i in range(9):
        x = (R.uniform(0, W) + 40 * t * R.uniform(0.6, 1.4)) % (W + 80) - 40; y = (R.uniform(0, H) + 70 * t * R.uniform(0.7, 1.3)) % (H + 80) - 40
        if 250 < x < 470 and 60 < y < 500: x += 260
        snowflake(near, x, y, R.uniform(14, 26), t * R.uniform(-1.2, 1.2), (0.9, 0.97, 1.0), 0.85, 3.0)
    near.over(0.7); bloomk = 0.5
    n, dist = frost_maps(H, W)
    fm = np.clip((n * 0.8 + (0.3 - dist) * 3.0 + u * 0.35 - 0.75) * 3, 0, 1)[..., None] * (0.55 + 0.45 * n[..., None])
    cv[:] = cv * (1 - fm * 0.42) + C('#dceeff') * fm * 0.42
    cv += fl * C('#cfe2ff') * 0.22
    bloom(cv, 0.72, 10, bloomk); fin(cv, c.rng)


# ====================================================================== 털(부푸는 털 실) 시스템
FTHR = math.exp(-1)


def _field(X, Y, B):
    """가우스 메타볼 장(한 공이면 반지름 r에서 값 e^-1). 멀리 안 퍼져서 실루엣이 또렷함."""
    return np.exp(-((X[..., None] - B[:, 0]) ** 2 + (Y[..., None] - B[:, 1]) ** 2) / (B[:, 2] ** 2 + 1e-6)).sum(-1)


def mblobs(cv, balls, col, spec=0.4, rim=0.4, sss=0.25, a=1.0, rimcol=None, shin=24, flat=0.55):
    """매끈한 메타볼 몸통(가우스 장 → 높이 → 법선)."""
    B = np.asarray(balls, np.float32); H, W = cv.shape[:2]
    rm = B[:, 2].max() * 1.3
    x0, y0 = max(0, int((B[:, 0] - B[:, 2] * 1.3).min())), max(0, int((B[:, 1] - B[:, 2] * 1.3).min()))
    x1, y1 = min(W, int((B[:, 0] + B[:, 2] * 1.3).max()) + 1), min(H, int((B[:, 1] + B[:, 2] * 1.3).max()) + 1)
    if x1 <= x0 or y1 <= y0: return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    f = np.zeros_like(xx); wr = np.zeros_like(xx)
    for bx, by, r in B:
        e = np.exp(-((xx - bx) ** 2 + (yy - by) ** 2) / (r * r + 1e-6)); f += e; wr += e * r
    rl = np.full_like(f, float(np.median(B[:, 2])))
    q = np.clip(1 + np.log(np.maximum(f, 1e-6)), 0, 1)
    h = np.sqrt(q) * rl * flat + np.sqrt(np.clip(f - 1, 0, None)) * rl * 0.15
    gy, gx = np.gradient(h)
    n = np.stack([-gx, -gy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    m = np.clip(q * 6, 0, 1)
    c = shade(n, np.asarray(col, np.float32), spec, shin, 0.32, rim, None if rimcol is None else np.asarray(rimcol, np.float32), sss)
    m = (m * a)[..., None]; cv[y0:y1, x0:x1] = cv[y0:y1, x0:x1] * (1 - m) + c * m


def fur(cv, balls, t, seed, n=900, length=16, stand=0.3, lay=(-0.6, 0.8), root=(0.1, 0.07, 0.06), tip=(1.0, 0.6, 0.3),
        width=1.6, inner=0, inner_col=None, grow=None, sway=1.0, lit=None):
    B = np.asarray(balls, np.float32); R = np.random.default_rng(seed)
    w = B[:, 2] ** 2; idx = R.choice(len(B), n, p=w / w.sum())
    ang = R.uniform(0, 2 * math.pi, n); lens = R.uniform(0.55, 1.25, n); ph = R.uniform(0, 6.28, n); birth = R.random(n); br = R.uniform(0.75, 1.15, n)
    cx, cy, cr = B[idx, 0], B[idx, 1], B[idx, 2]; dx, dy = np.cos(ang), np.sin(ang)
    steps = np.linspace(0.05, 2.6, 44)
    X = cx[:, None] + dx[:, None] * cr[:, None] * steps[None, :]; Y = cy[:, None] + dy[:, None] * cr[:, None] * steps[None, :]
    F = _field(X, Y, B); out = F < FTHR
    k = np.argmax(out, axis=1); valid = out.any(1) & (k > 0)
    ii = np.arange(n); k1 = np.maximum(k, 1)
    f0 = F[ii, k1 - 1]; f1 = F[ii, k1]; a = np.clip((f0 - FTHR) / (f0 - f1 + 1e-6), 0, 1)
    rx = X[ii, k1 - 1] + (X[ii, k1] - X[ii, k1 - 1]) * a; ry = Y[ii, k1 - 1] + (Y[ii, k1] - Y[ii, k1 - 1]) * a
    gx = _field(rx + 1, ry, B) - _field(rx - 1, ry, B); gy = _field(rx, ry + 1, B) - _field(rx, ry - 1, B)
    gn = np.hypot(gx, gy) + 1e-6; nx, ny = -gx / gn, -gy / gn
    lay = np.asarray(lay, np.float32); lay = lay / np.linalg.norm(lay)
    ink = Ink(cv)
    if inner:
        R2 = np.random.default_rng(seed + 1); j = R2.choice(len(B), inner, p=w / w.sum())
        aa = R2.uniform(0, 6.28, inner); rr = np.sqrt(R2.random(inner)) * 0.85 * B[j, 2]
        px, py = B[j, 0] + np.cos(aa) * rr, B[j, 1] + np.sin(aa) * rr
        ok = _field(px, py, B) > 0.75; ic = inner_col or root
        for q in np.nonzero(ok)[0]:
            L = length * 0.55 * R2.uniform(0.6, 1.2); an = R2.normal(0, 0.35)
            ddx = lay[0] * math.cos(an) - lay[1] * math.sin(an); ddy = lay[0] * math.sin(an) + lay[1] * math.cos(an)
            ink.line([(px[q], py[q]), (px[q] + ddx * L, py[q] + ddy * L)], ic, width * 0.8, 0.4)
    order = np.argsort(R.random(n))
    for q in order:
        if not valid[q]: continue
        g = 1.0; al = 1.0
        if grow is not None:
            gcx, gcy, grx, gry, gg = grow
            if ((rx[q] - gcx) / grx) ** 2 + ((ry[q] - gcy) / gry) ** 2 < 1:
                if birth[q] > gg * 1.1: continue
                g = max(0.06, gg)
        st = stand
        dvx = nx[q] * (0.25 + 0.75 * st) + lay[0] * (1 - st); dvy = ny[q] * (0.25 + 0.75 * st) + lay[1] * (1 - st)
        dn = math.hypot(dvx, dvy) + 1e-6; dvx /= dn; dvy /= dn
        sw = 0.1 * sway * math.sin(t * 2.3 + ph[q]); cs, sn = math.cos(sw), math.sin(sw)
        dvx, dvy = dvx * cs - dvy * sn, dvx * sn + dvy * cs
        L = length * lens[q] * (0.75 + 0.5 * st) * g
        p0 = (rx[q] - nx[q] * L * 0.3, ry[q] - ny[q] * L * 0.3)
        bend = 0.28 * L * math.sin(ph[q])
        p1 = (rx[q] + dvx * L * 0.45 - dvy * bend, ry[q] + dvy * L * 0.45 + dvx * bend)
        p2 = (rx[q] + dvx * L, ry[q] + dvy * L)
        tc = np.asarray(tip) * br[q]
        if lit is not None: tc = tc * (0.45 + 0.75 * max(0.0, nx[q] * lit[0] + ny[q] * lit[1]))
        ink.line([p0, p1], root, width, al); ink.line([p1, p2], tuple(tc), width * 0.7, al * 0.95)
    ink.over()


APE = [(-30, 120, 46), (-40, 70, 44), (-30, 20, 44), (-5, -25, 42), (10, 70, 38), (25, 10, 36), (-40, 158, 34),   # 등·배·엉덩이
       (35, -50, 24), (55, -84, 34), (82, -94, 14), (92, -68, 22), (78, -52, 18), (38, -82, 11),                   # 목·머리·눈두덩·주둥이·턱·귀
       (30, -15, 22), (50, 30, 17), (60, 70, 15), (72, 110, 14), (80, 150, 13), (92, 172, 15),                     # 긴 앞팔(땅 짚음, 아래서 촘촘히 보간)
       (5, 120, 30), (55, 105, 22), (60, 145, 17), (80, 178, 16)]                                               # 다리(무릎 세움)


def ape(cv, cam, t, puff, k=1.0, ox=0, oy=0, tip=(1.0, 0.62, 0.28), body=(0.09, 0.05, 0.04), seed=8, stand0=0.12, stand1=0.85, len0=13, len1=17):
    z = cam.z; B = [(*cam.p(ox + x * k, oy + y * k), r * k * z) for x, y, r in APE]
    body_b = B[:13] + B[19:]
    ak = np.array(B[13:19], np.float32); arm_b = []
    for i in range(len(ak) - 1):
        for f in np.linspace(0, 1, 5, endpoint=False): arm_b.append(tuple(ak[i] * (1 - f) + ak[i + 1] * f))
    arm_b.append(tuple(ak[-1])); arm_b = [(x, y, r * 0.8) for x, y, r in arm_b]
    kw = dict(length=(len0 + len1 * puff) * z * k, stand=stand0 + (stand1 - stand0) * puff, lay=(-0.55, 0.85),
              root=tuple(np.asarray(body) * 1.4), tip=tip, width=1.05 * z * k + 0.3, inner_col=(0.2, 0.12, 0.08), lit=(-0.5, -0.6))
    mblobs(cv, body_b, body, spec=.15, rim=.6, sss=.1, rimcol=tip)
    fur(cv, body_b, t, seed, n=2000, inner=500, **kw)
    mblobs(cv, arm_b, tuple(np.asarray(body) * 1.15), spec=.2, rim=.9, sss=.1, rimcol=tip)
    fur(cv, arm_b, t, seed + 5, n=500, inner=120, **kw)
    ex, ey = cam.p(ox + 80 * k, oy - 84 * k)
    glow_dot(cv, ex, ey, 3.2 * z * k, C('#ffd0a0'), 0.8)
    return B


def savanna(cv, t, horizon=430, col=(0.05, 0.025, 0.02)):
    H, W = cv.shape[:2]; R = np.random.default_rng(66); ink = Ink(cv)
    ink.polygon([(0, horizon), (W, horizon - 10), (W, H), (0, H)], col, 1.0)
    for i in range(160):
        x = R.uniform(0, W); h = R.uniform(10, 46); lean = R.uniform(-8, 8) + 4 * math.sin(t * 1.5 + x * 0.05)
        ink.line([(x, horizon + 4 - 0.01 * x), (x + lean, horizon - h)], col, R.uniform(1.2, 2.4), 1.0)
    ink.over()


def fur_ancestor(c):
    cv = c.cv; H, W = cv.shape[:2]; u, t = c.u, c.t
    cam = cam_push(cv, u, 0.98, 1.1, cx=(0, 25), cy=(20, 10))
    bgx(cv, '#3a1a0a', '#0c0503', glow='#ff9a3a', glow_xy=(0.43, 0.42), glow_r=0.62)
    sx, sy = cam.p(-40, -20); glow_dot(cv, sx, sy, 150 * cam.z, C('#ffb860'), 0.5); glow_dot(cv, sx, sy, 60 * cam.z, C('#fff0c0'), 0.6)
    bokeh(cv, 21, 12, t, ['#ffb870', '#ffd8a0'], r=(4, 12), a=0.12, drift=(10, -6))
    savanna(cv, t, horizon=int(cam.p(0, 210)[1]))
    puff = 0.5 + 0.5 * math.sin(t * 2.2) * 0.3 + 0.2 * eout(c.u)
    ape(cv, cam, t, puff, stand0=0.05, stand1=0.45, len0=12, len1=10)
    particles(cv, 7, 22, t, C('#ffcf90'), area=(0, 0, W, H), r=(0.8, 2.0), speed=(-6, -18), a=0.45)
    bloom(cv, 0.7, 12, 0.6); fin(cv, c.rng, vig=0.55)


def puff_up(c):
    cv = c.cv; H, W = cv.shape[:2]; u, t = c.u, c.t
    cam = cam_push(cv, u, 1.05, 1.0, cx=(30, 20), cy=(-10, 0))
    bgx(cv, '#3a0a08', '#0a0202', glow='#ff4a2a', glow_xy=(0.5, 0.45), glow_r=0.65)
    bokeh(cv, 22, 10, t, ['#ff7050', '#ffb070'], r=(4, 12), a=0.12)
    savanna(cv, t, horizon=int(cam.p(0, 212)[1]), col=(0.06, 0.015, 0.01))
    g = eout(clamp((u - 0.05) * 1.8)); thr = 1 + 0.03 * math.sin(t * 10) * g
    # 원래 크기(파란 그림자 윤곽)
    z = cam.z; B0 = [(*cam.p(x, y), r * z) for x, y, r in APE]
    mblobs(cv, B0, C('#3aa0ff'), spec=0, rim=.2, a=0.3 * g)
    k = (1 + 0.2 * g) * thr
    ape(cv, cam, t, 0.55 + 0.45 * g, k=k, ox=-20 * g, oy=-40 * g, tip=(1.0, 0.45, 0.22), body=(0.08, 0.03, 0.025))
    if g > 0.2:
        a = clamp((g - 0.2) * 3); off = 18 * math.sin(t * 8)
        for (x0, y0, x1, y1) in [(-210, -30, -270, -30), (240, -20, 300, -20), (40, -250, 40, -300)]:
            arrow(cv, *cam.p(x0 + (x1 - x0) * 0.3 * (1 + math.sin(t * 8)) / 2, y0 + (y1 - y0) * 0.3 * (1 + math.sin(t * 8)) / 2), *cam.p(x1, y1), col=(1, 0.85, 0.15), w=8, a=a)
    bloom(cv, 0.68, 12, 0.65); fin(cv, c.rng, vig=0.55)


# ====================================================================== 공기층
def air_layer(c):
    cv = c.cv; H, W = cv.shape[:2]; u, t = c.u, c.t
    cam = cam_push(cv, u, 1.0, 1.1, cx=(-30, 30), cy=(10, 0)); z = cam.z
    bgx(cv, '#08142a', '#02060f', glow='#1c4a80', glow_xy=(0.5, 0.05), glow_r=0.9)
    hx = np.arange(-470, 480, 54.0)
    def surf(wx):
        y = 175 + 3 * np.sin(wx * 0.02)
        for x in hx: y = y - 15 * np.exp(-((wx - x) / 25) ** 2)
        return y
    top = -45
    xs = np.arange(W, dtype=np.float32); wx = cam.cx + (xs - W / 2) / z
    sy = H / 2 + (surf(wx) - cam.cy) * z
    ty = H / 2 + (top + 10 * np.sin(wx * 0.02 + t * 1.5) - cam.cy) * z
    Y = np.arange(H, dtype=np.float32)[:, None]
    wm = np.clip((Y - ty[None, :]) / (25 * z), 0, 1) * np.clip((sy[None, :] - Y) / 3, 0, 1)
    fade = np.clip((Y - ty[None, :]) / (sy[None, :] - ty[None, :] + 1), 0, 1)
    cv[:] = cv * (1 - (wm * 0.55)[..., None]) + (wm * (0.3 + 0.5 * fade))[..., None] * C('#ff8a3a') * (0.9 + 0.1 * math.sin(t * 3))
    # 뒷줄 털(흐리게 = 깊이감)
    back = cv.copy(); Rb = np.random.default_rng(30)
    for i, x in enumerate(hx[:-1] + 27):
        b = cam.p(x, 168); sw = 5 * math.sin(t * 1.7 + i); hh = Rb.uniform(-30, 20)
        pts = bez(b, cam.p(x + 8, 60), cam.p(x - 6 + sw, -40 + hh), 6)
        tube(back, pts, z * 5, C('#4a2c22'), spec=.5, r1=z * 2.2)
    cv[:] = blur(back, 2.2)
    R = np.random.default_rng(31)      # 따뜻한 공기 분자(천천히, 갇혀 있음)
    for i in range(30):
        x0 = R.uniform(-480, 480); y0 = R.uniform(top + 30, 150); ph = R.uniform(0, 6.28)
        x = x0 + 14 * math.sin(t * 0.9 + ph); y = y0 + 10 * math.sin(t * 1.1 + ph * 1.3)
        px, py = cam.p(x, y); glow_dot(cv, px, py, z * 9, C('#ff8a3a'), 0.35); sphere(cv, px, py, z * 5.5, C('#ffb060'), 0.95, .7, .4)
    layer(cv, lambda xs_: H / 2 + (surf(cam.cx + (xs_ - W / 2) / z) - cam.cy) * z, '#f2b195', '#b8604f', thick=z * 160, spec=0.45)
    for i, x in enumerate(hx):        # 앞줄 털(선 채로)
        b = cam.p(x, float(surf(np.array([x]))[0]) + 6); sw = 7 * math.sin(t * 1.9 + i * 0.7); hh = 18 * math.sin(i * 2.3)
        pts = bez(b, cam.p(x + 10 * math.sin(i), 60), cam.p(x - 8 + sw, -58 + hh), 8)
        tube(cv, pts, z * 7, C('#33201a'), spec=.85, rim=.45, r1=z * 2.6)
        hk = Ink(cv); hk.line([(p[0] - 2.2 * z, p[1]) for p in pts[1:-2]], (1, 0.85, 0.7), 1.3 * z, 0.35); hk.over(0.6)
    R = np.random.default_rng(32)      # 찬 공기 분자(빠르게 와서 튕겨 나감)
    for i in range(26):
        ph = R.uniform(0, 1); x0 = R.uniform(-520, 520); sp = R.uniform(0.7, 1.3)
        q = (t * 0.8 * sp + ph) % 1; tri = 1 - abs(2 * q - 1)
        y = -300 + (top - 40 + 300) * tri; x = x0 + 120 * (q - 0.5)
        px, py = cam.p(x, y); glow_dot(cv, px, py, z * 7, C('#4ab0ff'), 0.35); sphere(cv, px, py, z * 4.5, C('#9fd8ff'), 0.95, .8, .4)
        if tri > 0.93: glow_dot(cv, px, py + 6 * z, z * 10, C('#bfe6ff'), 0.5 * (tri - 0.93) / 0.07)
    if u > 0.25: label(cv, '공기층', 108, int(H / 2 + (60 - cam.cy) * z), size=32, box=(0.85, 0.42, 0.08))
    bloom(cv, 0.72, 10, 0.55); fin(cv, c.rng)


# ====================================================================== 연구실 현미경
def lab_microscope(c):
    cv = c.cv; H, W = cv.shape[:2]; u, t = c.u, c.t
    cam = cam_push(cv, u, 0.86, 0.96, cx=(30, 0), cy=(-45, -60)); z = cam.z; S = cam.p
    bgx(cv, '#0b1628', '#03060c', glow='#2a5a8a', glow_xy=(0.6, 0.3), glow_r=0.8)
    bokeh(cv, 51, 16, t, ['#4aa0ff', '#7fe0ff', '#ffc070', '#a080ff'], r=(10, 34), a=0.1, drift=(-14, 0))
    ink = Ink(cv)          # 책상
    ink.polygon([S(-600, 205), S(600, 205), S(600, 600), S(-600, 600)], (0.06, 0.08, 0.12), 1.0); ink.over()
    glow_dot(cv, *S(40, 215), 160 * z, C('#3a7ac0'), 0.18)
    ink = Ink(cv)
    ink.polygon([S(-175, 160), S(175, 160), S(215, 205), S(-135, 205)], (0.78, 0.8, 0.84), 1.0)   # 받침 윗면
    ink.polygon([S(-135, 205), S(215, 205), S(215, 228), S(-135, 228)], (0.3, 0.32, 0.36), 1.0)
    ink.line([S(-175, 160), S(175, 160)], (1, 1, 1), 2 * z, 0.8); ink.over(0.5)
    spindle(cv, bez(S(-80, 175), S(-170, 40), S(-130, -150), 14, S(-25, -175)), [z * (34 - 10 * i / 13) for i in range(14)], C('#e9ecf2'), spec=.9, rim=.5)
    # 재물대 + 표본
    ink = Ink(cv)
    ink.polygon([S(-40, 0), S(140, 0), S(170, 26), S(-10, 26)], (0.2, 0.22, 0.26), 1.0)
    ink.polygon([S(-10, 26), S(170, 26), S(170, 38), S(-10, 38)], (0.08, 0.09, 0.11), 1.0)
    ink.polygon([S(10, 6), S(110, 6), S(126, 20), S(26, 20)], (0.75, 0.9, 1.0), 0.45)
    ink.line([S(-40, 0), S(140, 0)], (0.8, 0.85, 0.9), 1.6 * z, 0.7); ink.over(0.4)
    pul = 0.75 + 0.25 * math.sin(t * 4)
    glow_dot(cv, *S(66, 14), 9 * z, C('#ff5a9a'), 0.9 * pul)
    bm = Ink(cv)          # 빛줄기
    bm.polygon([S(40, 120), S(92, 120), S(78, -50), S(54, -50)], (0.5, 0.85, 1.0), 0.18 * pul); bm.add(6)
    glow_dot(cv, *S(66, 118), 26 * z, C('#8fdcff'), 0.7 * pul)
    sphere(cv, *S(66, 135), z * 26, C('#2a3038'), 1, .6, .3, None, .1, 0.55)
    # 대물렌즈 회전판 + 렌즈
    tube(cv, [S(66, -110), S(14, -52)], z * 10, C('#c8ccd4'), spec=.95, r1=z * 8)
    tube(cv, [S(66, -110), S(66, -44)], z * 13, C('#d6dae2'), spec=.95, r1=z * 10)
    bandk = Ink(cv); bandk.line([S(54, -70), S(78, -70)], (0.9, 0.2, 0.25), 4 * z, 0.9); bandk.over(0.5)
    sphere(cv, *S(60, -116), z * 38, C('#30343c'), 1, .8, .4, None, .1, 0.55)
    # 몸통 + 접안렌즈
    spindle(cv, [S(30, -150), S(-20, -215), S(-62, -268)], [z * 30, z * 26, z * 22], C('#e9ecf2'), spec=.9, rim=.5)
    tube(cv, [S(-62, -268), S(-90, -305)], z * 18, C('#1c1f25'), spec=.8, rim=.5)
    glow_dot(cv, *S(-92, -308), 9 * z, C('#9fe0ff'), 0.6)
    sphere(cv, *S(-128, 64), z * 28, C('#9aa0aa'), 1, .9, .5, None, .1)
    sphere(cv, *S(-128, 64), z * 15, C('#d0d4da'), 1, .9, .4, None, .1)
    particles(cv, 17, 18, t, C('#bfe6ff'), area=(0, 0, W, H), r=(0.8, 2.0), speed=(-5, -15), a=0.35)
    if u > 0.15: label(cv, '2020년', 585, 120, size=34, box=(0.95, 0.75, 0.08), col=(0.1, 0.07, 0.02))
    if u > 0.3: label(cv, '하버드', 585, 182, size=32, box=(0.62, 0.08, 0.12))
    bloom(cv, 0.72, 10, 0.55); fin(cv, c.rng)


# ====================================================================== 밝혀짐(형광 현미경 시야)
def reveal_flash(c):
    cv = c.cv; H, W = cv.shape[:2]; u, t = c.u, c.t
    cam = cam_push(cv, u, 1.12, 1.3, cx=(20, 10), cy=(-10, -20)); z = cam.z
    cv[:] = C('#020306')
    tmp = np.zeros_like(cv)
    Dw = affine_sample(tex()['D'], TS, sec_mat(cam, W, H, TX0, TY0, TS), (W, H))
    WX, WY = screen_grid(cv, cam)
    tmp += Dw.mean(-1, keepdims=True) ** 2 * C('#2a1a50') * 0.6 * np.clip((WY - SURF) / 30, 0, 1)[..., None]
    g = fol_geom(0, 150, 0.2, lambda xs: np.full_like(xs, SURF))
    P = g.P; d, nr, st = g.d, g.nr, g.s_top
    ink = Ink(tmp)
    for sgn in (-1, 1):
        ink.line([cam.p(*(P(0) + nr * sgn * 26)), cam.p(*(P(st) + nr * sgn * 22))], (0.25, 1.0, 0.45), 2.4 * z, 0.9)
        ink.line([cam.p(*(P(20) + nr * sgn * 12)), cam.p(*(P(st) + nr * sgn * 10))], (0.2, 0.7, 0.35), 1.4 * z, 0.6)
    ink.polygon([cam.p(*(P(0) - nr * 26)), cam.p(*(P(st) - nr * 22)), cam.p(*(P(st) + nr * 22)), cam.p(*(P(0) + nr * 26))], (0.1, 0.6, 0.25), 0.18)
    bx, by = cam.p(*(g.base + np.array([0, 4]))); ink.ring(bx, by, 38 * z, (0.3, 1.0, 0.5), 2.4 * z, 0.9)
    mus = [cam.p(*p) for p in g.mus]
    fine = bez(np.array(mus[0]), np.array(mus[6]), np.array(mus[-1]), 24)
    ink.over()
    spindle(tmp, fine, [z * (5 + 10.5 * math.sin(math.pi * i / 23) ** 0.8) for i in range(24)], (0.95, 0.15, 0.55), a=0.6, spec=.3, rim=.6)
    nv = Ink(tmp); R = np.random.default_rng(13)
    N0 = np.array([255.0, trunk_y(255)]); M = g.mus[7]
    npts = [cam.p(*p) for p in bez(N0, (240, 110), M + np.array([40, 46]), 18, M)]
    nv.line(npts, (1.0, 0.95, 0.55), 3.0 * z, 1.0)
    for j in range(3):           # 근육을 감는 가지
        pl = []
        for i in range(1, len(fine) - 1):
            a_ = fine[i + 1] - fine[i - 1]; a_ = a_ / (np.linalg.norm(a_) + 1e-6); pp = np.array([-a_[1], a_[0]])
            pl.append(tuple(fine[i] + pp * z * 11 * math.cos(i * 0.9 + j * 2.1)))
        nv.line(pl, (1.0, 0.95, 0.6), 1.6 * z, 0.9)
    for j in range(7):           # 팽대부 쪽 잔가지
        p = np.array(cam.p(*(P(st * 0.47) + nr * 24)), float); a_ = R.uniform(0, 6.28); pl = [tuple(p)]
        for k in range(6):
            a_ += R.normal(0, 0.6); p = p + np.array([math.cos(a_), math.sin(a_)]) * 9 * z; pl.append(tuple(p))
        nv.line(pl, (1.0, 0.92, 0.6), 1.2 * z, 0.8)
    nv.add(6, 1.3); nv.over()
    for i in range(14):
        p = P(st * (0.36 + 0.2 * R.random())) + nr * R.choice([-1, 1]) * R.uniform(18, 26); x, y = cam.p(*p)
        glow_dot(tmp, x, y, 4.5 * z, C('#4ab8ff'), 0.9 + 0.3 * math.sin(t * 6 + i))
    rr = 60 + 420 * eout(clamp(u * 1.6))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); dist = np.hypot(xx - W / 2, yy - H / 2)
    rev = np.clip((rr - dist) / 40, 0, 1)[..., None]
    cv += tmp * rev
    k = 1 - clamp(u / 0.22)
    if k > 0: cv += k * 0.85
    ry = Ink(cv)
    for j in range(14):
        an = j * math.pi / 7 + t * 0.4; w_ = 0.06
        ry.polygon([(W / 2, H / 2), (W / 2 + 900 * math.cos(an - w_), H / 2 + 900 * math.sin(an - w_)), (W / 2 + 900 * math.cos(an + w_), H / 2 + 900 * math.sin(an + w_))], (1, 0.95, 0.8), 1.0)
    ry.add(8, 0.12 * (1 - 0.6 * u))
    em = np.clip((dist - 248) / 4, 0, 1)[..., None]
    cv[:] = cv * (1 - em * 0.92)
    ringk = np.exp(-((dist - 250) / 3.5) ** 2)[..., None]; cv += ringk * C('#a8c8e8') * 0.5
    sp = Ink(cv)
    for j in range(6):
        an = j * 1.05 + t * 0.7; q = (t * 1.3 + j * 0.17) % 1
        star4(sp, W / 2 + 262 * math.cos(an), H / 2 + 262 * math.sin(an), 12 * math.sin(q * math.pi) + 2, (1, 0.95, 0.7), 1.0, t)
    sp.add(1.0); bloom(cv, 0.7, 12, 0.7); fin(cv, c.rng)


# ====================================================================== 쥐 실험: 추위에 털이 더
MOUSE = [(-62, 42, 60), (-20, 30, 66), (30, 32, 64), (68, 40, 52), (-55, 78, 44), (112, 20, 44), (146, 32, 30), (170, 44, 20), (186, 50, 13)]


def hair_grow(c):
    cv = c.cv; H, W = cv.shape[:2]; u, t = c.u, c.t
    cam = cam_push(cv, u, 1.0, 1.12, cx=(10, 10), cy=(30, 15)); z = cam.z; S = cam.p
    bgx(cv, '#1a4270', '#06122a', glow='#6ab0f0', glow_xy=(0.5, 0.3), glow_r=0.8)
    bokeh(cv, 61, 12, t, ['#9fd0ff', '#ffffff'], r=(6, 20), a=0.1, drift=(-8, 10))
    ink = Ink(cv); ink.polygon([S(-600, 128), S(600, 118), S(600, 600), S(-600, 600)], (0.86, 0.93, 1.0), 1.0); ink.over()
    gl = Ink(cv); gl.polygon([S(-600, 128), S(600, 118), S(600, 140), S(-600, 150)], (1, 1, 1), 0.6); gl.over(3)
    sh = Ink(cv); sh.ellipse(*S(40, 126), 230 * z, 18 * z, (0.2, 0.3, 0.5), 0.6); sh.over(8)
    tube(cv, bez(S(-110, 85), S(-210, 128), S(-290, 50), 10), z * 7, C('#e89aa0'), spec=.6, r1=z * 3)
    for fx, fy in ((-62, 104), (22, 108), (108, 76)):
        sphere(cv, *S(fx, fy), z * 12, C('#f3a9ad'), 1, .6, .3, None, .3, 0.6)
    B = [(*S(x, y), r * z) for x, y, r in MOUSE]
    body = (0.13, 0.12, 0.14)
    mblobs(cv, B, body, spec=.45, rim=.8, sss=.15, rimcol=C('#9fd0ff'))
    gg = eout(clamp((u - 0.06) * 1.25))
    pc = S(-15, -30); prx, pry = 80 * z, 34 * z
    pk = Ink(cv); pk.ellipse(pc[0], pc[1] + 8 * z, prx * 0.9, pry * 0.75, (0.93, 0.66, 0.7), 1 - 0.8 * gg); pk.over(3 * z)
    fur(cv, B, t, 23, n=1500, length=13 * z, stand=0.3, lay=(-0.9, 0.35), root=(0.1, 0.09, 0.11), tip=(0.55, 0.7, 0.9),
        width=1.3 * z + 0.3, inner=500, inner_col=(0.25, 0.24, 0.28), grow=(pc[0], pc[1], prx, pry, lerp(0.05, 1.3, gg)), lit=(-0.4, -0.8))
    sphere(cv, *S(104, -36), z * 30, C('#2a262c'), 1, .5, .6, C('#9fd0ff'), .2)          # 귀
    sphere(cv, *S(106, -34), z * 20, C('#f2a0b2'), 1, .5, .3, None, .4)
    sphere(cv, *S(150, 16), z * 11, C('#050306'), 1, 1.0, .4)
    glow_dot(cv, *S(146, 11), 2.8 * z, C('#ffffff'), 1.0); glow_dot(cv, *S(154, 20), 1.4 * z, C('#ffffff'), 0.6)
    sphere(cv, *S(196, 50), z * 8, C('#f58a9a'), 1, .7, .4)
    wk = Ink(cv)
    for j, an in enumerate((-0.25, 0.0, 0.25)):
        wk.line([S(190, 54), S(190 + 70 * math.cos(an + 0.05 * math.sin(t * 3)), 54 + 70 * math.sin(an))], (0.95, 0.95, 1.0), 1.2 * z, 0.75)
    wk.over()
    sp = Ink(cv); R = np.random.default_rng(71)
    for j in range(6):
        q = (t * 1.1 + j / 6) % 1; x = pc[0] + R.uniform(-1, 1) * prx; y = pc[1] - 20 * z - q * 70 * z
        star4(sp, x, y, (9 * math.sin(q * math.pi) + 1) * z, (1, 0.95, 0.6), 0.9 * gg, t)
    sp.add(1.2)
    fl = Ink(cv); R = np.random.default_rng(72)
    for i in range(26):
        x = (R.uniform(0, W) + 20 * t * R.uniform(0.5, 1.5)) % W; y = (R.uniform(0, H) + 50 * t * R.uniform(0.6, 1.3)) % H
        snowflake(fl, x, y, R.uniform(4, 11), t * R.uniform(-1, 1), (1, 1, 1), 0.8, 1.6)
    fl.over(0.8)
    bloom(cv, 0.8, 10, 0.45); fin(cv, c.rng)


# ====================================================================== 난방 스위치
def heat_switch(c):
    cv = c.cv; H, W = cv.shape[:2]; u, t = c.u, c.t
    cam = cam_push(cv, u, 1.0, 1.08, cx=(0, 0), cy=(0, -8)); z = cam.z; S = cam.p
    flip = eout(clamp((u - 0.1) * 4.5)); warm = clamp((u - 0.15) * 2.2)
    a = cv.copy(); b = cv.copy()
    bgx(a, '#0a1830', '#03070f', glow='#2a5a9a', glow_xy=(0.5, 0.45), glow_r=0.7)
    bgx(b, '#3a1406', '#0e0402', glow='#ff7a20', glow_xy=(0.5, 0.45), glow_r=0.75)
    cv[:] = a * (1 - warm) + b * warm
    rg = Ink(cv)
    for j in range(4):
        q = (t * 0.7 + j / 4) % 1; rg.ring(*S(0, 30), (60 + 320 * q) * z, (1, 0.6, 0.2), 6 * z, warm * (1 - q))
    rg.add(4, 0.9)
    hw = Ink(cv)
    for j in range(5):
        x0 = -120 + j * 60; pts = [S(x0 + 9 * math.sin(k * 0.8 + t * 5 + j), -190 - k * 14 - (t * 40 % 14)) for k in range(7)]
        hw.line(pts, (1, 0.6, 0.25), 3 * z, 0.55 * warm)
    hw.add(2)
    x0, y0 = S(-170, -150); x1, y1 = S(170, 165)
    panel(cv, x0, y0, x1, y1, 40 * z, '#ffe8da', '#e9b49c', bevel=0.3, gloss=0.2)
    x0, y0 = S(-62, -70); x1, y1 = S(62, 100)
    panel(cv, x0, y0, x1, y1, 26 * z, '#3a2a2e', '#1a1014', bevel=0.25, gloss=0.08)
    # 패널 위 털(스위치 켜면 선다)
    for j in range(7):
        bx_ = -135 + j * 45; bt = S(bx_, -150); an = math.radians(lerp(68, 4, eout(clamp((u - 0.18 - j * 0.03) * 4))) + 4 * math.sin(t * 3 + j))
        tip = S(bx_ - 60 * math.sin(an), -150 - 60 * math.cos(an)); mid = S(bx_ - 30 * math.sin(an) + 3, -150 - 30 * math.cos(an))
        tube(cv, [bt, mid, tip], z * 5, C('#33201a'), spec=.8, r1=z * 2.4)
    ang = lerp(-0.62, 0.62, flip) + 0.14 * math.sin(clamp((u - 0.32) * 6) * math.pi * 2) * math.exp(-max(0, u - 0.32) * 8) * (u > 0.32)
    pv = (0, 30); kn = (pv[0] + 100 * math.sin(ang), pv[1] - 100 * math.cos(ang))
    sphere(cv, *S(*pv), z * 34, C('#15151a'), 1, .6, .4, None, .1, 0.6)
    tube(cv, [S(*pv), S(*kn)], z * 12, C('#d8dce4'), spec=.95, rim=.5, r1=z * 10)
    kc = mixc(C('#3aa0ff'), C('#ff8a2a'), flip)
    glow_dot(cv, *S(*kn), z * 40, kc, 0.35 + 0.3 * warm)
    sphere(cv, *S(*kn), z * 31, kc, 1, .9, .5, C('#ffffff'), .3)
    ic = Ink(cv)
    snowflake(ic, *S(-120, -102), 28 * z, t * 0.3, (0.15, 0.45, 0.9), 0.25 + 0.75 * (1 - warm), 4.2 * z)
    fx, fy = S(118, -96); fs = 32 * z * (1 + 0.06 * math.sin(t * 12))
    flame = [(fx, fy - fs * 1.3), (fx + fs * 0.7, fy - fs * 0.1), (fx + fs * 0.45, fy + fs * 0.6), (fx, fy + fs * 0.8), (fx - fs * 0.45, fy + fs * 0.6), (fx - fs * 0.7, fy - fs * 0.1)]
    ic.polygon(flame, (1, 0.45, 0.1), 0.2 + 0.8 * warm)
    ic.polygon([(fx, fy - fs * 0.5), (fx + fs * 0.35, fy + fs * 0.2), (fx, fy + fs * 0.6), (fx - fs * 0.35, fy + fs * 0.2)], (1, 0.9, 0.4), 0.2 + 0.8 * warm)
    ic.over(0.5)
    if warm > 0.2: glow_dot(cv, fx, fy, 30 * z, C('#ff9a30'), 0.5 * warm)
    if warm > 0.3: label(cv, 'ON', *S(118, 125), size=34, box=(0.95, 0.45, 0.08))
    bloom(cv, 0.72, 12, 0.6); fin(cv, c.rng)


# ====================================================================== 끝: 귀여운 소름 캐릭터
def end(c):
    cv = c.cv; H, W = cv.shape[:2]; t = c.T if c.end else c.t
    bgx(cv, '#ffcbb8', '#f08aa4', glow='#ffd8c8', glow_xy=(0.5, 0.3), glow_r=0.5)
    bokeh(cv, 81, 14, t, ['#ffffff', '#ffe6a0', '#ffc0d8'], r=(8, 26), a=0.25, drift=(4, -10))
    ph = (t * 1.9) % 1; hop = abs(math.sin(math.pi * ph))
    land = math.exp(-(min(ph, 1 - ph) / 0.07) ** 2)
    sq = 1 - 0.16 * land + 0.06 * hop
    cx, cy = 360, 232 - 32 * hop; r = 84
    sh = Ink(cv); sh.ellipse(cx, 312, r * (1.0 - 0.3 * hop), 12, (0.6, 0.25, 0.3), 0.35 * (1 - 0.5 * hop)); sh.over(5)
    for s_ in (-1, 1):       # 작은 팔
        ax = cx + s_ * r * 0.98 / (sq ** 0.5); ay = cy + 18 - 14 * math.sin(t * 8 + s_)
        sphere(cv, ax, ay, 17, C('#f6b296'), 1, .5, .4, C('#ffffff'), .3)
    top_y = cy - r * sq
    hair_ang = 0.5 * math.sin(t * 11) * math.exp(-ph * 3.5) + 0.06 * math.sin(t * 3)
    hb = (cx, top_y + 8); hm = (cx + 40 * math.sin(hair_ang * 0.5) + 5, top_y - 28); ht = (cx + 56 * math.sin(hair_ang), top_y - 54 * math.cos(hair_ang))
    curl = [(ht[0] + 10 * math.cos(a_), ht[1] + 10 * math.sin(a_) - 8) for a_ in np.linspace(math.pi * 0.5, math.pi * 2.3, 9)]
    tube(cv, list(bez(hb, hm, ht, 8)) + curl[1:], 9, C('#3a2318'), spec=.9, rim=.4, r1=5.5)
    sphere(cv, cx, cy, r, C('#ffc3a8'), 1, .6, .5, C('#fff0e8'), .6, sq)
    for dx_, dy_ in ((-38, -30), (30, -44), (46, 18), (-50, 22), (4, -62)):     # 몸에 돋은 작은 소름 돌기
        sphere(cv, cx + dx_, cy + dy_ * sq, 7, C('#ffc4aa'), 0.9, .7, .3)
    blink = (t % 2.6) < 0.12
    for s_ in (-1, 1):
        ex, ey = cx + s_ * 32, cy - 4 * sq
        if blink:
            ek = Ink(cv); ek.line([(ex - 11, ey), (ex + 11, ey)], (0.1, 0.05, 0.06), 4); ek.over()
        else:
            sphere(cv, ex, ey, 14, C('#1a0e10'), 1, .9, .4)
            glow_dot(cv, ex - 5, ey - 6, 3, C('#ffffff'), 1.0); glow_dot(cv, ex + 4, ey + 4, 1.6, C('#ffffff'), 0.7)
    bl = Ink(cv)
    for s_ in (-1, 1): bl.ellipse(cx + s_ * 56, cy + 20 * sq, 15, 9, (1, 0.45, 0.55), 0.6)
    bl.over(4)
    mo = Ink(cv); mw = 20 + 6 * hop
    mo.polygon([(cx - mw, cy + 22 * sq)] + [(cx + mw * math.cos(a_), cy + 22 * sq + (14 + 6 * hop) * math.sin(a_)) for a_ in np.linspace(0, math.pi, 12)] + [(cx + mw, cy + 22 * sq)], (0.55, 0.1, 0.15), 1.0)
    mo.ellipse(cx, cy + 22 * sq + 9 + 3 * hop, 9, 5, (1, 0.5, 0.55), 1.0)
    mo.over()
    sp = Ink(cv)
    for j in range(7):
        q = (t * 0.9 + j / 7) % 1; an = j * 0.9 + 0.3
        x = cx + (130 + 40 * q) * math.cos(an); y = cy - 20 + (100 + 30 * q) * math.sin(an) * 0.8
        star4(sp, x, y, 14 * math.sin(q * math.pi) + 1, (1, 0.95, 0.55) if j % 2 else (1, 1, 1), 1.0, t * 0.5)
    sp.add(1.2); sp.over()
    fl = Ink(cv); R = np.random.default_rng(84)
    for i in range(10):
        x = (R.uniform(0, W) + 15 * t) % W; y = (R.uniform(0, 300) + 25 * t * R.uniform(0.6, 1.2)) % 320
        snowflake(fl, x, y, R.uniform(5, 9), t, (1, 1, 1), 0.8, 1.6)
    fl.over(0.5)
    bloom(cv, 0.93, 10, 0.3); fin(cv, c.rng, vig=0.3, grain=0.01)


SHOTS = {'arm_goosebumps': arm_goosebumps, 'skin_zoom': skin_zoom, 'follicle_muscle': follicle_muscle, 'cold_snow': cold_snow,
         'muscle_pull': muscle_pull, 'fur_ancestor': fur_ancestor, 'air_layer': air_layer, 'puff_up': puff_up,
         'lab_microscope': lab_microscope, 'reveal_flash': reveal_flash, 'nerve_signal': nerve_signal, 'stem_cell_wake': stem_cell_wake,
         'hair_grow': hair_grow, 'skin_zoom_out': skin_zoom_out, 'heat_switch': heat_switch, 'end': end}
