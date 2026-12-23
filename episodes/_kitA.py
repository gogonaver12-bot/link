"""bs06~bs08 공용 그림 도구(_kitA).
귀여운 광택 캐릭터(버디)·뇌·눈알·신경 섬유·혈관·적혈구·다리·폐·개·침팬지 등.
무거운 모양(뇌 주름·다리)은 프로세스마다 한 번 스프라이트로 만들어 캐시하고, 매 프레임 크기·위치만 바꿔 붙인다.
"""
import math, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from bsx import *

W, H = 720, 550


# ====================================================================== 기본 도구
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def sstep(a, b, x): return ease((x - a) / (b - a))
def mixc(a, b, t): return np.asarray(a, np.float32) * (1 - t) + np.asarray(b, np.float32) * t
def spring(a, f=9.0, damp=5.0):
    if a <= 0: return 0.0
    return 1 - math.exp(-damp * a) * math.cos(f * a)
def ovs(x, k=0.12):
    """살짝 넘쳤다 돌아오는 ease(카메라 끝 오버슈트)."""
    x = clamp(x); return x + k * math.sin(math.pi * x) * x
def shake(t, amp=2.0, f=7.0, seed=0.0):
    return amp * math.sin(t * f + seed) * 0.6 + amp * 0.4 * math.sin(t * f * 1.7 + 1.3 + seed), amp * math.sin(t * f * 1.3 + 2.1 + seed) * 0.6


def cam_move(cv, u, z0, z1, cx=(0, 0), cy=(0, 0), rot=(0, 0), t=0.0, sh=1.2, k=0.08):
    e = ovs(ease(u), k); dx, dy = shake(t, sh)
    return Cam(cv, lerp(cx[0], cx[1], e) + dx / max(0.3, lerp(z0, z1, e)), lerp(cy[0], cy[1], e) + dy / max(0.3, lerp(z0, z1, e)),
               lerp(z0, z1, e), lerp(rot[0], rot[1], e))


_BGC = {}
def bgx(cv, top, bot, glow=None, glow_xy=(0.5, 0.45), glow_r=0.6):
    key = (cv.shape, top, bot, glow, glow_xy, glow_r)
    if key not in _BGC:
        a = np.zeros(cv.shape, np.float32); bg(a, top, bot, glow, glow_xy, glow_r); _BGC[key] = a
    cv[:] = _BGC[key]; return cv


_VIG = {}
def fin(cv, rng=None, vig=0.45, grain=0.016):
    Hh, Ww, _ = cv.shape; key = (Hh, Ww, vig)
    if key not in _VIG:
        yy, xx = np.mgrid[0:Hh, 0:Ww]; d = np.hypot((xx - Ww / 2) / (Ww / 2), (yy - Hh / 2) / (Hh / 2))
        _VIG[key] = (1 - vig * np.clip(d - 0.55, 0, 1) ** 1.4)[..., None].astype(np.float32)
    cv *= _VIG[key]
    if rng is not None and grain: cv += rng.normal(0, grain, (Hh, Ww, 1)).astype(np.float32)
    np.clip(cv, 0, 1, out=cv); return cv


def glow_bloom(cv, thr=0.72, r=10, k=0.55):
    """bloom을 절반 해상도로(빠름)."""
    hi = np.clip(cv - thr, 0, 1) / (1 - thr)
    im = Image.fromarray((np.clip(hi, 0, 1) * 255).astype(np.uint8)).resize((W // 2, H // 2), Image.BILINEAR)
    im = im.filter(ImageFilter.GaussianBlur(r / 2)).resize((W, H), Image.BILINEAR)
    cv += np.asarray(im).astype(np.float32) / 255 * k
    return cv


def vnoise(shape, cell, seed):
    h, w = shape; R = np.random.default_rng(seed)
    gh, gw = h // cell + 3, w // cell + 3
    g = R.random((gh, gw)).astype(np.float32)
    im = Image.fromarray(g, mode='F').resize((gw * cell, gh * cell), Image.BICUBIC)
    return np.clip(np.asarray(im)[cell:cell + h, cell:cell + w], 0, 1)


def _paste(cv, X0, Y0, col, m):
    h, w = m.shape
    x0, y0 = max(0, X0), max(0, Y0); x1, y1 = min(W, X0 + w), min(H, Y0 + h)
    if x1 <= x0 or y1 <= y0: return
    mm = m[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0][..., None]
    cc = col[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0] if np.ndim(col) == 3 else col
    cv[y0:y1, x0:x1] = cv[y0:y1, x0:x1] * (1 - mm) + cc * mm


def gtext(cv, text, x, y, size, col, a=1.0, shadow=0.7, outline=True):
    """광택 입체 글자(숫자용)."""
    size = max(8, int(size)); f = ImageFont.truetype(FONT, size)
    l, t_, r, b = f.getbbox(text, anchor='mm'); pad = int(size * 0.18) + 8
    w, h = int(r - l + 2 * pad), int(b - t_ + 2 * pad); ox, oy = pad - l, pad - t_
    im = Image.new('L', (w, h), 0); ImageDraw.Draw(im).text((ox, oy), text, font=f, fill=255, anchor='mm')
    m = np.asarray(im, np.float32) / 255
    hg = np.asarray(im.filter(ImageFilter.GaussianBlur(max(1.5, size * 0.04))), np.float32) / 255
    gy, gx = np.gradient(hg); k = size * 0.16
    n = np.stack([-gx * k, -gy * k, np.ones_like(hg)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    c = shade(n, np.asarray(col, np.float32), 0.95, 22, 0.5, 0.25)
    c = c * np.linspace(1.18, 0.78, h, dtype=np.float32)[:, None, None]
    X0, Y0 = int(x - ox), int(y - oy)
    if shadow:
        sm = np.asarray(im.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(size * 0.06)), np.float32) / 255
        _paste(cv, X0 + int(size * 0.03), Y0 + int(size * 0.06), np.zeros((h, w, 3), np.float32), sm * shadow * a)
    if outline:
        om = np.asarray(im.filter(ImageFilter.MaxFilter(5 if size < 80 else 7)), np.float32) / 255
        _paste(cv, X0, Y0, np.full((h, w, 3), 0.05, np.float32), om * a)
    _paste(cv, X0, Y0, c, m * a)


def glines(cv, lines, col, w=3, blur_r=6, k=0.8, core=0.9):
    """빛나는 선(더하기)."""
    im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im)
    for pts in lines:
        pts = [tuple(map(float, p)) for p in pts]
        if len(pts) >= 2: d.line(pts, fill=255, width=max(1, int(round(w))), joint='curve')
    m = np.asarray(im, np.float32) / 255
    if k:
        sm = im.resize((W // 2, H // 2), Image.BILINEAR).filter(ImageFilter.GaussianBlur(max(1, blur_r / 2))).resize((W, H), Image.BILINEAR)
        m = m * core + np.asarray(sm, np.float32) / 255 * (k * 2.2)
    else:
        m = m * core
    cv += np.asarray(col, np.float32) * m[..., None]


class Ink:
    """2배로 그려 줄여 붙이는 매끈한 선·도형(알파 덮기)."""
    def __init__(self, cv, ss=2):
        self.cv = cv; self.ss = ss
        self.c = Image.new('RGB', (W * ss, H * ss), (0, 0, 0)); self.a = Image.new('L', (W * ss, H * ss), 0)
        self.dc = ImageDraw.Draw(self.c); self.da = ImageDraw.Draw(self.a); self.n = 0; self.bb = [1e9, 1e9, -1e9, -1e9]

    def _grow(self, xs, ys, pad):
        b = self.bb; b[0] = min(b[0], min(xs) - pad); b[1] = min(b[1], min(ys) - pad); b[2] = max(b[2], max(xs) + pad); b[3] = max(b[3], max(ys) + pad)

    def _c(self, col): return tuple(int(255 * clamp(float(v))) for v in col)

    def line(self, pts, col, w, a=1.0):
        if len(pts) < 2: return
        s = self.ss; P = [(float(x) * s, float(y) * s) for x, y in pts]; wi = max(1, int(round(w * s)))
        self.dc.line(P, fill=self._c(col), width=wi, joint='curve'); self.da.line(P, fill=int(255 * clamp(a)), width=wi, joint='curve'); self.n += 1
        for p in (P[0], P[-1]):    # 둥근 끝
            r = wi / 2; self.dc.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=self._c(col)); self.da.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=int(255 * clamp(a)))
        self._grow([p[0] for p in pts], [p[1] for p in pts], w + 2)

    def ellipse(self, x, y, rx, ry, col, a=1.0):
        s = self.ss; bb = [(x - rx) * s, (y - ry) * s, (x + rx) * s, (y + ry) * s]
        if bb[2] <= bb[0] or bb[3] <= bb[1]: return
        self.dc.ellipse(bb, fill=self._c(col)); self.da.ellipse(bb, fill=int(255 * clamp(a))); self.n += 1
        self._grow([x - rx, x + rx], [y - ry, y + ry], 2)

    def polygon(self, pts, col, a=1.0):
        s = self.ss; P = [(float(x) * s, float(y) * s) for x, y in pts]
        self.dc.polygon(P, fill=self._c(col)); self.da.polygon(P, fill=int(255 * clamp(a))); self.n += 1
        self._grow([p[0] for p in pts], [p[1] for p in pts], 2)

    def over(self, blur_r=0, k=1.0):
        if not self.n: return
        pad = int(blur_r * 3) + 2; b = self.bb
        x0, y0 = max(0, int(b[0]) - pad), max(0, int(b[1]) - pad); x1, y1 = min(W, int(b[2]) + pad + 1), min(H, int(b[3]) + pad + 1)
        if x1 <= x0 or y1 <= y0: return
        s = self.ss; box = (x0 * s, y0 * s, x1 * s, y1 * s)
        c = self.c.crop(box).resize((x1 - x0, y1 - y0), Image.BOX); a = self.a.crop(box).resize((x1 - x0, y1 - y0), Image.BOX)
        if blur_r: c = c.filter(ImageFilter.GaussianBlur(blur_r)); a = a.filter(ImageFilter.GaussianBlur(blur_r))
        c = np.asarray(c, np.float32) / 255; a = (np.asarray(a, np.float32) / 255)[..., None] * k
        v = self.cv[y0:y1, x0:x1]; v[:] = v * (1 - a) + c * a


def stroke(cv, pts, col, w, a=1.0):
    ink = Ink(cv); ink.line(pts, col, w, a); ink.over()


def ring(cv, x, y, r, w, col, k=1.0):
    if k <= 0.003 or r <= 0: return
    b = (max(0, int(x - r - 3 * w)), max(0, int(y - r - 3 * w)), min(W, int(x + r + 3 * w) + 1), min(H, int(y + r + 3 * w) + 1))
    if b[2] <= b[0] or b[3] <= b[1]: return
    yy, xx = np.mgrid[b[1]:b[3], b[0]:b[2]].astype(np.float32)
    d = np.hypot(xx - x, yy - y); g = np.exp(-((d - r) / w) ** 2) * k
    cv[b[1]:b[3], b[0]:b[2]] += np.asarray(col, np.float32) * g[..., None]


def sparkle(cv, x, y, s, col, k=1.0):
    glow_dot(cv, x, y, s * 0.25, col, 0.9 * k)
    ink = Ink(cv)
    ink.polygon([(x - s, y), (x - s * 0.12, y - s * 0.12), (x, y - s), (x + s * 0.12, y - s * 0.12), (x + s, y), (x + s * 0.12, y + s * 0.12), (x, y + s), (x - s * 0.12, y + s * 0.12)], col, 0.9 * k)
    ink.over()


def bokeh(cv, seed, n, t, cols, area=None, r=(8, 30), a=0.12, drift=(6, -4)):
    R = np.random.default_rng(seed); x0, y0, x1, y1 = area or (0, 0, W, H)
    for i in range(n):
        x = x0 + (R.uniform(0, x1 - x0) + drift[0] * t) % (x1 - x0); y = y0 + (R.uniform(0, y1 - y0) + drift[1] * t) % (y1 - y0)
        rr = R.uniform(*r); col = cols[i % len(cols)]; k = a * (0.6 + 0.4 * math.sin(t * 1.3 + i))
        glow_dot(cv, x, y, rr, C(col) if isinstance(col, str) else col, k)


def sblob(cv, pts, col, k=12.0, a=1.0, spec=0.5, rim=0.4, sss=0.25, shin=24, rimcol=None, flat=0.6, cols=None):
    """매끈한 말랑 덩어리(부드러운 합집합 → 광택). cols 주면 점마다 색을 섞음."""
    pts = [(float(x), float(y), float(r)) for x, y, r in pts if r > 0.5]
    if not pts: return
    x0 = max(0, int(min(p[0] - p[2] for p in pts) - k - 2)); y0 = max(0, int(min(p[1] - p[2] for p in pts) - k - 2))
    x1 = min(W, int(max(p[0] + p[2] for p in pts) + k + 3)); y1 = min(H, int(max(p[1] + p[2] for p in pts) + k + 3))
    if x1 <= x0 + 1 or y1 <= y0 + 1: return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    d = rho = cc = None
    for i, (px, py, r) in enumerate(pts):
        di = np.hypot(xx - px, yy - py) - r
        ci = None if cols is None else np.asarray(cols[i], np.float32)
        if d is None:
            d = di; rho = np.full_like(di, r)
            if cols is not None: cc = np.broadcast_to(ci, di.shape + (3,)).copy()
            continue
        h = np.clip(0.5 + 0.5 * (di - d) / k, 0, 1)
        d = di + (d - di) * h - k * h * (1 - h); rho = r + (rho - r) * h
        if cols is not None: cc = ci + (cc - ci) * h[..., None]
    m = np.clip(0.5 - d, 0, 1)
    if not m.any(): return
    s = np.clip(-d / (rho * flat), 0, 1); z = rho * flat * np.sqrt(np.clip(1 - (1 - s) ** 2, 0, 1))
    gy, gx = np.gradient(z)
    idx = m > 0
    n = np.stack([-gx[idx], -gy[idx], np.ones(idx.sum(), np.float32)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    colv = np.asarray(col, np.float32) if cols is None else cc[idx]
    c = shade(n, colv, spec, shin, 0.32, rim, None if rimcol is None else np.asarray(rimcol, np.float32), sss)
    mm = (m[idx] * a)[:, None]; reg = cv[y0:y1, x0:x1]; reg[idx] = reg[idx] * (1 - mm) + c * mm


def spindle(cv, pts, radii, col, a=1.0, spec=0.5, rim=0.35, sss=0.3, rimcol=None):
    """굵기가 점마다 다른 매끈한 관."""
    pts = np.asarray(pts, np.float32); radii = np.asarray(radii, np.float32)
    rm = float(radii.max()) + 2
    b = (max(0, int(pts[:, 0].min() - rm)), max(0, int(pts[:, 1].min() - rm)), min(W, int(pts[:, 0].max() + rm) + 1), min(H, int(pts[:, 1].max() + rm) + 1))
    if b[2] <= b[0] or b[3] <= b[1]: return
    x0, y0, x1, y1 = b; yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    best = np.full(xx.shape, 1e9, np.float32); bvx = np.zeros_like(xx); bvy = np.zeros_like(xx); brad = np.ones_like(xx)
    for i in range(len(pts) - 1):
        ax, ay = pts[i]; bx_, by_ = pts[i + 1]; vx, vy = bx_ - ax, by_ - ay; ll = vx * vx + vy * vy + 1e-6
        tt = np.clip(((xx - ax) * vx + (yy - ay) * vy) / ll, 0, 1)
        qx, qy = ax + tt * vx - xx, ay + tt * vy - yy; d = np.hypot(qx, qy)
        rad = np.maximum(radii[i] + (radii[i + 1] - radii[i]) * tt, 0.3)
        sel = d / rad < best
        best = np.where(sel, d / rad, best); bvx = np.where(sel, -qx, bvx); bvy = np.where(sel, -qy, bvy); brad = np.where(sel, rad, brad)
    s = np.clip(best, 0, 1); dz = np.sqrt(np.clip(1 - s * s, 0, 1)); nn = np.hypot(bvx, bvy) + 1e-6
    n = np.stack([bvx / nn * s, bvy / nn * s, dz], -1)
    m = np.clip((1 - best) * brad * 0.9, 0, 1)
    c = shade(n, np.asarray(col, np.float32), spec, 26, 0.3, rim, None if rimcol is None else np.asarray(rimcol, np.float32), sss)
    m = (m * a)[..., None]; cv[y0:y1, x0:x1] = cv[y0:y1, x0:x1] * (1 - m) + c * m


def shadow_ellipse(cv, x, y, rx, ry, a=0.45, blur_r=8):
    poly(cv, [(x + rx * math.cos(q), y + ry * math.sin(q)) for q in np.linspace(0, 6.28, 28)], C('#000000'), a, blur_r=blur_r)


def resample(pts, n):
    pts = np.asarray(pts, np.float32); seg = np.hypot(*np.diff(pts, axis=0).T); cum = np.concatenate([[0], np.cumsum(seg)])
    s = np.linspace(0, cum[-1], n); return np.stack([np.interp(s, cum, pts[:, 0]), np.interp(s, cum, pts[:, 1])], -1)


def point_on(pts, s):
    pts = np.asarray(pts, np.float32); seg = np.hypot(*np.diff(pts, axis=0).T); cum = np.concatenate([[0], np.cumsum(seg)])
    L = cum[-1] * clamp(s); i = int(max(0, min(len(seg) - 1, np.searchsorted(cum, L) - 1))); f = (L - cum[i]) / max(1e-6, seg[i])
    p = pts[i] + (pts[i + 1] - pts[i]) * f; d = pts[i + 1] - pts[i]; d = d / (np.linalg.norm(d) + 1e-6)
    return p, d


# ====================================================================== 스프라이트(캐시)
_SPR = {}
def sprite_put(cv, key, builder, x, y, scale, a=1.0, rot=0.0, tint=None, sat=1.0):
    """builder() → (rgb (h,w,3), alpha (h,w), anchor(ax,ay)). 한 번 만들어 캐시, scale로 크기 바꿔 붙임."""
    if key not in _SPR:
        rgb, al, anc = builder()
        _SPR[key] = (Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8)), Image.fromarray((np.clip(al, 0, 1) * 255).astype(np.uint8)), anc)
    im, al, (ax, ay) = _SPR[key]
    w, h = max(2, int(im.width * scale)), max(2, int(im.height * scale))
    im2 = im.resize((w, h), Image.LANCZOS if scale < 1 else Image.BICUBIC); al2 = al.resize((w, h), Image.LANCZOS if scale < 1 else Image.BICUBIC)
    if rot:
        im2 = im2.rotate(math.degrees(-rot), Image.BICUBIC, expand=False, center=(ax * scale, ay * scale)); al2 = al2.rotate(math.degrees(-rot), Image.BICUBIC, expand=False, center=(ax * scale, ay * scale))
    X0, Y0 = int(round(x - ax * scale)), int(round(y - ay * scale))
    c = np.asarray(im2, np.float32) / 255; m = np.asarray(al2, np.float32) / 255 * a
    if sat != 1.0:
        g = c.mean(-1, keepdims=True); c = g + (c - g) * sat
    if tint is not None: c = c * np.asarray(tint, np.float32)
    _paste(cv, X0, Y0, c, m)


def render_layer(Wt, Ht, fn):
    """임시 캔버스에 그린 뒤 (rgb, alpha) 추출: 검정/흰 두 바탕 차이로 알파 계산."""
    global W, H
    oW, oH = W, H; W, H = Wt, Ht
    try:
        a = np.zeros((Ht, Wt, 3), np.float32); b = np.ones((Ht, Wt, 3), np.float32)
        fn(a); fn(b)
    finally:
        W, H = oW, oH
    al = np.clip(1 - (b - a).mean(-1), 0, 1)
    rgb = np.where(al[..., None] > 1e-3, a / np.maximum(al[..., None], 1e-3), 0)
    return np.clip(rgb, 0, 1), al


# ====================================================================== 귀여운 광택 캐릭터(버디)
BUDDY_COLS = ['#ffb37a', '#8fd4ff', '#ff9ec4', '#b9f08a', '#c9a8ff', '#ffe07a', '#7ae8d4']


def buddy(cv, x, y, r, col='#ffb37a', mouth=0.0, eyes='open', look=(0.0, 0.0), squash=1.0, tear=0.0, a=1.0, shadow=True,
          blush=0.55, lid=0.0, grey=0.0, arms=None, ztext=0.0):
    """동글동글 광택 캐릭터. mouth 0(미소)~1(하품 크게). eyes: open/closed/squeeze/happy/wide. lid 0~1 눈꺼풀 처짐."""
    if r < 2: return
    colv = C(col) if isinstance(col, str) else np.asarray(col, np.float32)
    if grey: colv = mixc(colv, np.array([0.62, 0.64, 0.68], np.float32), grey)
    sx = 1 + (1 - squash) * 0.5; sy = squash
    if shadow: shadow_ellipse(cv, x, y + r * sy * 0.98, r * 0.85 * sx, r * 0.16, 0.4 * a, blur_r=max(2, r * 0.08))
    # 몸(살짝 달걀형 + 위쪽 광택)
    sblob(cv, [(x, y - r * 0.05 * sy, r * 0.96 * sx), (x, y + r * 0.22 * sy, r * 0.86 * sx)], colv, k=r * 0.4, a=a, spec=0.75, rim=0.65, sss=0.55, shin=30, flat=0.95)
    glow_dot(cv, x - r * 0.35, y - r * 0.5 * sy, r * 0.16, np.array([1, 1, 1], np.float32), 0.35 * a)
    if arms is not None:   # 작은 팔(손 흔들기): arms = 각도(라디안)
        for s, ang in ((-1, arms[0]), (1, arms[1])):
            bx, by = x + s * r * 0.82 * sx, y + r * 0.25 * sy
            ex, ey = bx + s * r * 0.42 * math.cos(ang), by - r * 0.42 * math.sin(ang)
            tube(cv, [(bx, by), (ex, ey)], r * 0.13, colv * 0.96, a=a, spec=0.6, rim=0.5)
            sphere(cv, ex, ey, r * 0.15, colv, a, 0.7, 0.5)
    lx, ly = look
    ey0 = y - r * 0.12 * sy - mouth * r * 0.12
    ink = Ink(cv); dark = (0.12, 0.06, 0.08)
    for s in (-1, 1):
        ex, ey = x + s * r * 0.34, ey0
        if eyes in ('open', 'wide'):
            er = r * (0.17 if eyes == 'open' else 0.2) * (1 - 0.25 * mouth)
            cx_, cy_ = ex + lx * r * 0.06, ey + ly * r * 0.06
            if lid > 0.02:   # 졸린 눈: 윗부분이 잘린 눈 + 눈꺼풀 선
                cut = cy_ - er * 1.08 + er * 2.0 * lid
                pts = [(cx_ + er * 0.9 * math.cos(q), max(cut, cy_ + er * 1.08 * math.sin(q))) for q in np.linspace(0, 6.283, 40)]
                ink.polygon(pts, dark, a)
                hw = er * 0.9 * math.sqrt(max(0.0, 1 - ((cut - cy_) / (er * 1.08)) ** 2)) + er * 0.25
                ink.line([(cx_ - hw, cut - er * 0.05), (cx_ + hw, cut - er * 0.05)], dark, max(1.5, r * 0.045), a)
                if lid < 0.55: ink.ellipse(cx_ - er * 0.3, max(cut + er * 0.3, cy_ - er * 0.38), er * 0.25, er * 0.25, (1, 1, 1), a)
            else:
                ink.ellipse(cx_, cy_, er * 0.9, er * 1.08, dark, a)
                ink.ellipse(cx_ - er * 0.3, cy_ - er * 0.38, er * 0.33, er * 0.33, (1, 1, 1), a)
                ink.ellipse(cx_ + er * 0.32, cy_ + er * 0.35, er * 0.14, er * 0.14, (1, 1, 1), a * 0.9)
        elif eyes == 'closed':
            pts = [(ex + q * r * 0.15, ey + r * 0.02 + r * 0.05 * (1 - q * q)) for q in np.linspace(-1, 1, 9)]
            ink.line(pts, dark, max(1.5, r * 0.055), a)
        elif eyes == 'happy':
            pts = [(ex + q * r * 0.14, ey + r * 0.04 - r * 0.08 * (1 - q * q)) for q in np.linspace(-1, 1, 9)]
            ink.line(pts, dark, max(1.5, r * 0.055), a)
        elif eyes == 'squeeze':     # > <
            k = -s
            ink.line([(ex - k * r * 0.13, ey - r * 0.11), (ex + k * r * 0.1, ey), (ex - k * r * 0.13, ey + r * 0.11)], dark, max(1.5, r * 0.06), a)
    ink.over()
    if blush and not grey:
        for s in (-1, 1): glow_dot(cv, x + s * r * 0.56, y + r * 0.1 * sy, r * 0.12, C('#ff4a70'), blush * a)
    # 입
    mx, my = x, y + r * (0.2 + 0.08 * mouth) * sy
    if mouth > 0.06:
        mw, mh = r * (0.14 + 0.14 * mouth), r * (0.06 + 0.36 * mouth)
        ink = Ink(cv)
        ink.ellipse(mx, my, mw, mh, (0.35, 0.05, 0.1), a)
        ink.ellipse(mx, my + mh * 0.55, mw * 0.72, mh * 0.42, (1.0, 0.45, 0.5), a)     # 혀
        ink.over()
        glow_dot(cv, mx - mw * 0.3, my - mh * 0.55, r * 0.03, np.array([1, 1, 1], np.float32), 0.25 * a)
    else:
        pts = [(mx + q * r * 0.13, my + r * 0.06 * (1 - q * q)) for q in np.linspace(-1, 1, 9)]
        stroke(cv, pts, (0.35, 0.05, 0.1), max(1.5, r * 0.05), a)
    if tear > 0.02:
        for s in (-1, 1):
            tx, ty = x + s * r * 0.52, ey0 + r * 0.05 + tear * r * 0.25
            sphere(cv, tx, ty, r * 0.07 * min(1, tear * 2), C('#9fe0ff'), 0.9 * a, 0.9, 0.6, squash=1.25)
    if ztext > 0.02:
        for i in range(3):
            q = (ztext * 1.3 + i * 0.33) % 1
            label(cv, 'z', x + r * (0.8 + 0.5 * q), y - r * (0.9 + 0.9 * q), size=max(12, int(r * (0.22 + 0.12 * i))), col=(1, 1, 1))


def yawn_curve(p):
    """하품 한 번(0~1): 천천히 크게 벌리고 → 잠깐 멈추고 → 닫힘."""
    if p <= 0 or p >= 1: return 0.0
    if p < 0.45: return ease(p / 0.45)
    if p < 0.7: return 1.0 - 0.05 * math.sin((p - 0.45) / 0.25 * math.pi)
    return 1 - ease((p - 0.7) / 0.3)


def buddy_yawn(cv, x, y, r, col, p, **kw):
    m = yawn_curve(p)
    eyes = 'squeeze' if m > 0.55 else ('closed' if m > 0.25 else kw.pop('eyes', 'open'))
    kw.pop('eyes', None)
    buddy(cv, x, y - r * 0.06 * m, r * (1 + 0.04 * m), col, mouth=m, eyes=eyes, squash=1 + 0.08 * m, tear=clamp((m - 0.6) * 2.5), **kw)
    return m


# ====================================================================== 뇌(옆모습, 앞이 왼쪽) — 주름 스프라이트
BRAIN_PTS = [(-96, 2, 46), (-82, -38, 50), (-48, -64, 52), (-2, -74, 54), (44, -66, 52), (80, -42, 48), (100, -8, 40), (96, 16, 30),
             (-46, 28, 36), (-4, 40, 38), (40, 34, 36), (0, -18, 70), (-55, -10, 55), (55, -12, 55)]


def _ridge_shade(rgb, al, rid, S, k=5.0, blur_r=1.4):
    im = Image.fromarray((np.clip(rid, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(blur_r * S))
    hg = np.asarray(im, np.float32) / 255
    gy, gx = np.gradient(hg)
    nrm = np.stack([-gx * k * S, -gy * k * S, np.ones_like(hg)], -1); nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    lit = np.clip((nrm * LIGHT).sum(-1), 0, 1)
    hv = (LIGHT + np.array([0, 0, 1.0])); hv /= np.linalg.norm(hv)
    sp = np.clip((nrm * hv).sum(-1), 0, 1) ** 24 * 0.3
    out = rgb * (0.6 + 0.52 * lit[..., None]) * (0.7 + 0.3 * hg[..., None]) + sp[..., None] * (hg[..., None] > 0.35)
    return np.clip(out, 0, 1)


def _brain_build():
    S = 2.0; Wt, Ht = int(330 * S), int(300 * S); ox, oy = Wt / 2, 140 * S
    def f_back(cv):
        sblob(cv, [(ox + 70 * S, oy + 60 * S, 30 * S), (ox + 46 * S, oy + 68 * S, 26 * S)], C('#e48ea0'), k=10 * S, spec=0.5, rim=0.4, sss=0.4)
        tube(cv, [(ox + 18 * S, oy + 40 * S), (ox + 28 * S, oy + 88 * S), (ox + 24 * S, oy + 122 * S)], 15 * S, C('#eaa2b0'), spec=0.5, r1=11 * S)
    def f_cer(cv):
        sblob(cv, [(ox + x * S, oy + y * S, r * S) for x, y, r in BRAIN_PTS], C('#f5a9b8'), k=24 * S, spec=0.55, rim=0.5, sss=0.45, flat=0.8)
    rb, ab = render_layer(Wt, Ht, f_back); rc, ac = render_layer(Wt, Ht, f_cer)
    yy, xx = np.mgrid[0:Ht, 0:Wt].astype(np.float32)
    warp = vnoise((Ht, Wt), int(45 * S), 43)
    n = vnoise((Ht, Wt), int(34 * S), 41) * 0.7 + vnoise((Ht, Wt), int(17 * S), 42) * 0.3
    rid = np.abs(np.sin((n * 4.2 + warp * 1.6) * math.pi)) ** 0.55
    # 큰 고랑: 가쪽고랑(실비우스) · 중심고랑
    def groove(pts, w):
        im = Image.new('L', (Wt, Ht), 0); ImageDraw.Draw(im).line([(ox + x * S, oy + y * S) for x, y in pts], fill=255, width=int(w * S), joint='curve')
        return np.asarray(im.filter(ImageFilter.GaussianBlur(2.5 * S)), np.float32) / 255
    g = np.clip(groove([(-95, 22), (-50, 15), (0, 6), (50, -10), (82, -26)], 7) * 1.6 + groove([(6, -126), (-2, -90), (-14, -50), (-26, -8)], 5) * 1.4, 0, 1)
    rid = rid * (1 - g)
    rc = _ridge_shade(rc, ac, rid, S, 5.5)
    ridb = np.abs(np.sin((yy / (5.0 * S) + warp * 1.2) * math.pi)) ** 0.6
    rb = _ridge_shade(rb, ab, ridb, S, 4.0, 0.8)
    rgb = rb * (1 - ac[..., None]) + rc * ac[..., None]; al = np.clip(ab + ac - ab * ac, 0, 1)
    rgb = np.where(al[..., None] > 1e-3, (rb * ab[..., None] * (1 - ac[..., None]) + rc * ac[..., None]) / np.maximum(al[..., None], 1e-3), 0)
    return np.clip(rgb, 0, 1), al, (ox, oy)


def brain(cv, x, y, scale, a=1.0, tint=None, sat=1.0):
    """뇌 스프라이트(원래 크기 약 300x230 px, scale=1이면 그 크기). 좌표는 대뇌 가운데."""
    sprite_put(cv, 'brain', _brain_build, x, y, scale * 0.5, a=a, tint=tint, sat=sat)


def brain_pt(x, y, scale, part):
    """뇌 부위 위치(scale 1 기준 오프셋)."""
    P = {'visual': (115, -5), 'front': (-118, -15), 'stem': (25, 110), 'medulla': (26, 98), 'top': (2, -122), 'sensory_leg': (14, -118),
         'sensory': (10, -88), 'temporal': (10, 42), 'language': (-60, 15), 'center': (0, -20)}[part]
    return x + P[0] * scale, y + P[1] * scale


# ====================================================================== 눈알·눈
def eyeball(cv, x, y, r, look=(0, 0), iris='#3f8fd8', a=1.0, pupil=1.0, glow=0.0):
    """광택 눈알(정면). look: -1..1."""
    sphere(cv, x, y, r, C('#f7f3f0'), a, 0.7, 0.35, C('#ffd9d9'), 0.35)
    # 가장자리 실핏줄 대신 부드러운 분홍 그늘
    ring(cv, x, y, r * 0.93, r * 0.08, C('#ff9a9a') * -0.25, 0.6 * a)
    ix, iy = x + look[0] * r * 0.35, y + look[1] * r * 0.35
    ri = r * 0.46
    sphere(cv, ix, iy, ri, C(iris), a, 0.5, 0.4, None, 0.4, squash=1 - abs(look[1]) * 0.15)
    ink = Ink(cv)
    for k in range(18):   # 홍채 무늬
        an = k / 18 * 6.283
        ink.line([(ix + ri * 0.45 * math.cos(an), iy + ri * 0.45 * math.sin(an)), (ix + ri * 0.92 * math.cos(an + 0.08), iy + ri * 0.92 * math.sin(an + 0.08))], tuple(C(iris) * 1.35), max(1, r * 0.02), 0.35 * a)
    ink.over()
    ring(cv, ix, iy, ri * 0.97, ri * 0.07, C('#000000') * -0.6, 0.8 * a)
    sphere(cv, ix, iy, ri * 0.42 * pupil, C('#07070b'), a, 0.9, 0.1)
    glow_dot(cv, ix - ri * 0.38, iy - ri * 0.42, r * 0.07, np.array([1, 1, 1], np.float32), 1.0 * a)
    glow_dot(cv, ix + ri * 0.3, iy + ri * 0.35, r * 0.03, np.array([1, 1, 1], np.float32), 0.6 * a)
    if glow: glow_dot(cv, x, y, r * 0.9, C('#7affc8'), glow * 0.3)


def eye_almond(cv, x, y, w, open_=1.0, look=(0, 0), skin='#f2b89c', iris='#4a7fc0', lash=True, squeeze=0.0, a=1.0, patch=True):
    """얼굴의 눈(아몬드 모양 눈꺼풀). open_ 0 감김 ~ 1 뜸. 주변 피부는 sblob."""
    hgt = w * 0.42
    # 피부 판(눈 주변)
    if patch == 'soft':
        poly(cv, [(x + w * 2.2 * math.cos(q), y + w * 0.15 + w * 1.6 * math.sin(q)) for q in np.linspace(0, 6.28, 40)], C(skin) * 0.85, 0.95 * a, blur_r=w * 0.4)
        poly(cv, [(x + w * 1.5 * math.cos(q), y - w * 0.1 + w * 0.9 * math.sin(q)) for q in np.linspace(0, 6.28, 40)], C(skin) * 1.05, 0.6 * a, blur_r=w * 0.35)
        glow_dot(cv, x - w * 0.3, y - w * 0.75, w * 0.4, np.array([1, 0.9, 0.85], np.float32), 0.12 * a)
        qs_ = np.linspace(-1, 1, 21)
        stroke(cv, [(x + q * w * 1.25, y - w * 0.95 - w * 0.22 * (1 - q * q) + w * 0.1 * q) for q in qs_], (0.38, 0.22, 0.16), w * 0.13, 0.85 * a)   # 눈썹
        stroke(cv, [(x + q * w * 0.9, y - w * (0.3 + 0.3 * clamp(open_)) - w * 0.12 * (1 - q * q)) for q in qs_], (0.6, 0.32, 0.26), max(1, w * 0.03), 0.6 * a)  # 쌍꺼풀 주름
    elif patch:
        sblob(cv, [(x, y, w * 1.05), (x - w * 0.6, y + w * 0.1, w * 0.7), (x + w * 0.6, y + w * 0.1, w * 0.7)], C(skin), k=w * 0.4, a=a, spec=0.35, rim=0.25, sss=0.5, flat=0.5)
    oo = clamp(open_)
    top = lambda q: y - hgt * (1 - q * q) * (0.15 + 0.85 * oo) - w * 0.02
    bot = lambda q: y + hgt * 0.55 * (1 - q * q) * (0.3 + 0.7 * oo) + w * 0.02
    qs = np.linspace(-1, 1, 25)
    if oo > 0.04:
        # 눈알 부분만 잘라 그림(마스크)
        tmp = cv.copy()
        eyeball(tmp, x + look[0] * w * 0.1, y + w * 0.02, w * 0.62, look=look, iris=iris, a=1.0)
        im = Image.new('L', (W * 2, H * 2), 0)
        pts = [((x + q * w) * 2, top(q) * 2) for q in qs] + [((x + q * w) * 2, bot(q) * 2) for q in qs[::-1]]
        ImageDraw.Draw(im).polygon(pts, fill=255)
        m = (np.asarray(im.resize((W, H), Image.BOX), np.float32) / 255)[..., None] * a
        cv[:] = cv * (1 - m) + tmp * m
        # 윗눈꺼풀 그림자
        stroke(cv, [(x + q * w, top(q) + w * 0.03) for q in qs[2:-2]], (0.25, 0.1, 0.1), w * 0.06, 0.35 * a)
    # 눈꺼풀 선·속눈썹
    stroke(cv, [(x + q * w, top(q)) for q in qs], (0.18, 0.08, 0.08), max(1.5, w * 0.05), a)
    if oo > 0.04: stroke(cv, [(x + q * w * 0.95, bot(q)) for q in qs[3:-3]], (0.45, 0.22, 0.2), max(1, w * 0.025), 0.6 * a)
    if lash:
        ink = Ink(cv)
        for q in np.linspace(-0.85, 0.9, 9):
            px, py = x + q * w, top(q); dirx = q * 0.5 + 0.25; L = w * (0.16 + 0.05 * (1 - abs(q)))
            if oo < 0.2: ink.line([(px, py), (px + dirx * L * 0.6, py + L * 0.6)], (0.1, 0.05, 0.05), max(1, w * 0.025), a)
            else: ink.line([(px, py), (px + dirx * L * 0.5, py - L)], (0.1, 0.05, 0.05), max(1, w * 0.025), a)
        ink.over()
    if squeeze > 0.02:   # 질끈: 주름선
        for s in (-1, 1):
            for k in range(3):
                bx = x + s * w * (1.08 + 0.05 * k); by = y - w * 0.15 + k * w * 0.15
                stroke(cv, [(bx, by), (bx + s * w * 0.18 * squeeze, by + (k - 1) * w * 0.08)], (0.55, 0.25, 0.22), max(1, w * 0.03), 0.7 * squeeze * a)


# ====================================================================== 신경·혈관
def nerve_fiber(cv, pts, r, t=0.0, col='#ffd36a', myelin=True, a=1.0, glow=0.0, dim=0.0):
    """신경 섬유(축삭 + 수초 마디). pts 화면 좌표."""
    pts = resample(pts, max(8, int(len(pts) * 3)))
    colv = mixc(C(col), np.array([0.45, 0.45, 0.5], np.float32), dim)
    tube(cv, pts, r, colv, a=a, spec=0.7, rim=0.45, sss=0.35)
    if myelin:
        seg = np.hypot(*np.diff(pts, axis=0).T); L = seg.sum(); n = max(2, int(L / (r * 3.2)))
        ink = Ink(cv)
        for i in range(1, n):
            p, d = point_on(pts, i / n); nx, ny = -d[1], d[0]
            ink.line([(p[0] + nx * r * 0.95, p[1] + ny * r * 0.95), (p[0] - nx * r * 0.95, p[1] - ny * r * 0.95)], tuple(colv * 0.45), max(1, r * 0.22), 0.65 * a)
        ink.over(0.5)
    hl = pts + np.array([-0.3, -0.45]) * r * 0.5
    stroke(cv, hl, (1, 1, 1), max(1, r * 0.22), 0.25 * a * (1 - dim))
    if glow: glines(cv, [pts], C(col), w=r * 0.6, blur_r=r * 1.6, k=0.25 * glow, core=0.25 * glow)


def rbc(cv, x, y, r, ang=0.0, a=1.0, col='#e8323c'):
    """적혈구(가운데 오목한 원반, 비스듬히)."""
    sq = 0.55 + 0.35 * abs(math.sin(ang)); cc = C(col) if isinstance(col, str) else np.asarray(col, np.float32)
    sphere(cv, x, y, r, cc, a, 0.65, 0.45, C('#ff8a8a'), 0.35, squash=sq)
    sphere(cv, x + r * 0.05, y + r * 0.04 * sq, r * 0.45, cc * 0.72, a * 0.7, 0.2, 0.1, squash=sq)


def vessel_long(cv, x0, x1, yc, R_fn, t, flow=1.0, n_rbc=14, col='#c8303c', a=1.0, seed=3, wall='#e46a72', bright=1.0, rmax=16):
    """가로 혈관(세로 반지름 R_fn(x))과 그 속을 흐르는 적혈구. flow: 초당 진행 px."""
    xs = np.linspace(x0, x1, 40)
    radii = [max(1.0, R_fn(x)) for x in xs]
    spindle(cv, [(x, yc) for x in xs], radii, C(wall) * bright, a=0.55 * a, spec=0.6, rim=0.6, sss=0.5)
    spindle(cv, [(x, yc) for x in xs], [r * 0.82 for r in radii], C('#5a0f18') * bright, a=0.5 * a, spec=0.2, rim=0.1)
    R = np.random.default_rng(seed); L = x1 - x0
    for i in range(n_rbc):
        x = x0 + (R.uniform(0, L) + flow * t) % L; rr = R_fn(x)
        if rr < 6: continue
        y = yc + R.uniform(-0.55, 0.55) * rr * 0.7
        rbc(cv, x, y, min(rr * 0.55, rmax), ang=R.uniform(0, 3) + t * 2, a=a * clamp((x - x0) / 30) * clamp((x1 - x) / 30), col=mixc(C('#e8323c'), C('#7a2a3a'), 1 - bright))
    # 위 광택 띠(유리관 느낌)
    stroke(cv, [(x, yc - R_fn(x) * 0.7) for x in xs[2:-2]], (1, 0.85, 0.85), 2.5, 0.35 * a)


# ====================================================================== 다리(옆모습, 반투명 유리 몸)
def _leg_pts():
    spine = [(-300, -16), (-200, -10), (-100, -3), (-20, 0), (40, 2), (120, 5), (200, 7), (250, 8)]
    radii = [60, 55, 46, 38, 34, 33, 24, 18]
    return spine, radii


def _leg_build(skin='#f0b49a'):
    Wt, Ht = 720, 260; ox, oy = 340, 140
    sp, rr = _leg_pts()
    def fn(cv):
        P = [(ox + x, oy + y) for x, y in sp]
        sblob(cv, [(ox + 100, oy + 16, 34), (ox + 140, oy + 14, 30), (ox + 60, oy + 10, 30)], C(skin), k=30, spec=0.5, rim=0.55, sss=0.55, flat=0.9)   # 종아리(뒤쪽 볼록)
        spindle(cv, resample(P, 40), np.interp(np.linspace(0, 1, 40), np.linspace(0, 1, len(rr)), rr), C(skin), spec=0.55, rim=0.6, sss=0.6)
        sblob(cv, [(ox - 18, oy - 22, 16)], C(skin), k=8, spec=0.5, rim=0.3, sss=0.5, a=0.35)      # 무릎뼈
        sphere(cv, ox + 262, oy + 20, 17, C(skin), 1, 0.5, 0.5, None, 0.55)                         # 뒤꿈치
        foot = [(ox + 248, oy + 8), (ox + 272, oy - 4), (ox + 290, oy - 40), (ox + 298, oy - 74), (ox + 300, oy - 90)]
        spindle(cv, resample(foot, 16), np.interp(np.linspace(0, 1, 16), [0, 0.25, 0.6, 0.9, 1], [19, 21, 17, 12, 9]), C(skin), spec=0.55, rim=0.55, sss=0.55)
        for k in range(4):   # 발가락 끝
            sphere(cv, ox + 296 + k * 2.5, oy - 92 + k * 9, 7.5 - k, C(skin) * 1.02, 1, 0.6, 0.4)
    rgb, al = render_layer(Wt, Ht, fn)
    return rgb, al, (ox, oy)


def leg(cv, x, y, scale, a=1.0, sat=1.0, tint=None):
    sprite_put(cv, 'leg', _leg_build, x, y, scale, a=a, sat=sat, tint=tint)


def leg_nerve_pts(x, y, s):
    """다리 속 좌골신경 → 종아리신경 경로(화면 좌표)."""
    raw = [(-300, 8), (-200, 10), (-100, 14), (-30, 14), (10, 10), (60, 4), (120, 6), (190, 6), (245, 4)]
    return [(x + px * s, y + py * s) for px, py in raw]


def leg_vessel_pts(x, y, s):
    raw = [(-300, -6), (-200, -2), (-100, 2), (-30, 0), (10, -4), (60, -8), (120, -6), (190, -4), (245, -6)]
    return [(x + px * s, y + py * s) for px, py in raw]


# ====================================================================== 폐
def lungs(cv, x, y, s, inflate=0.0, col='#ff9fb0', a=1.0, t=0.0):
    k = 1 + 0.22 * inflate
    inflate = max(inflate, -0.5)
    tube(cv, [(x, y - 150 * s), (x, y - 70 * s)], 13 * s, C('#ffd0d6'), a=a, spec=0.7)
    for sd in (-1, 1):
        tube(cv, [(x, y - 75 * s), (x + sd * 30 * s, y - 50 * s), (x + sd * 48 * s * k, y - 30 * s)], 8 * s, C('#ffd0d6'), a=a, spec=0.7, r1=6 * s)
    for k_ in range(5):
        yy = y - 140 * s + k_ * 15 * s
        stroke(cv, [(x - 12 * s, yy), (x + 12 * s, yy)], (1, 1, 1), max(1, 2 * s), 0.35 * a)
    for sd in (-1, 1):
        pts = [(sd * 62, -50, 38), (sd * 75, -5, 48), (sd * 70, 45, 46), (sd * 48, 60, 36), (sd * 45, 0, 40), (sd * 50, -60, 26)]
        sblob(cv, [(x + px * s * k * (1.04 if abs(px) > 60 else 1), y + py * s * (1 + 0.12 * inflate), r * s * k) for px, py, r in pts], C(col), k=18 * s, a=a, spec=0.7, rim=0.6, sss=0.55)
        # 기관지 가지(하얀 선, 은은하게)
        for j in range(3):
            stroke(cv, [(x + sd * 48 * s * k, y - 30 * s), (x + sd * (60 + 8 * j) * s * k, y + (-10 + 25 * j) * s), (x + sd * (78 + 4 * j) * s * k, y + (5 + 25 * j) * s)], (1, 0.88, 0.9), max(1, 3 * s), 0.35 * a)


# ====================================================================== 동물
def dog(cv, x, y, r, yawn=0.0, t=0.0, a=1.0):
    """귀여운 강아지 얼굴(정면, 광택)."""
    fur, dark, light = C('#d99b5c'), C('#8a5428'), C('#f6dcb8')
    shadow_ellipse(cv, x, y + r * 1.02, r * 0.85, r * 0.15, 0.4 * a)
    # 늘어진 귀
    for s in (-1, 1):
        sw = 0.06 * math.sin(t * 3 + s)
        sblob(cv, [(x + s * r * 0.78, y - r * 0.35, r * 0.28), (x + s * r * (0.95 + sw), y + r * 0.05, r * 0.3), (x + s * r * (0.92 + sw), y + r * 0.42, r * 0.24)], dark, k=r * 0.2, a=a, spec=0.45, rim=0.4, sss=0.3)
    sblob(cv, [(x, y - r * 0.15, r * 0.82), (x, y + r * 0.2, r * 0.72)], fur, k=r * 0.4, a=a, spec=0.55, rim=0.5, sss=0.45, flat=0.9)
    # 주둥이
    mz = r * (0.18 + 0.1 * yawn)
    sblob(cv, [(x - r * 0.18, y + r * 0.28, r * 0.3), (x + r * 0.18, y + r * 0.28, r * 0.3), (x, y + r * 0.4 + mz * 0.3, r * 0.3)], light, k=r * 0.2, a=a, spec=0.5, rim=0.3, sss=0.5)
    if yawn > 0.05:
        ink = Ink(cv); mh = r * 0.32 * yawn; mw = r * (0.16 + 0.1 * yawn)
        ink.ellipse(x, y + r * 0.5 + mh * 0.5, mw, mh, (0.32, 0.05, 0.1), a)
        ink.ellipse(x, y + r * 0.5 + mh * 0.95, mw * 0.6, mh * 0.5, (1, 0.45, 0.55), a)     # 혀
        ink.over()
    else:
        stroke(cv, [(x - r * 0.15, y + r * 0.48), (x - r * 0.05, y + r * 0.54), (x, y + r * 0.48), (x + r * 0.05, y + r * 0.54), (x + r * 0.15, y + r * 0.48)], (0.25, 0.12, 0.08), max(1.5, r * 0.035), a)
    sphere(cv, x, y + r * 0.2, r * 0.13, C('#1c1210'), a, 0.95, 0.3, squash=0.75)     # 코
    ink = Ink(cv)
    for s in (-1, 1):
        ex, ey = x + s * r * 0.3, y - r * 0.15
        if yawn > 0.5:
            ink.line([(ex - r * 0.1, ey), (ex, ey + r * 0.04), (ex + r * 0.1, ey)], (0.12, 0.06, 0.06), max(1.5, r * 0.05), a)
        else:
            ink.ellipse(ex, ey, r * 0.12, r * 0.13, (0.1, 0.05, 0.05), a); ink.ellipse(ex - r * 0.04, ey - r * 0.05, r * 0.04, r * 0.04, (1, 1, 1), a)
    ink.over()
    # 눈썹 점
    for s in (-1, 1): glow_dot(cv, x + s * r * 0.28, y - r * 0.38, r * 0.05, C('#5a3010') * -1, 0.5 * a)


def chimp(cv, x, y, r, yawn=0.0, t=0.0, a=1.0):
    """귀여운 침팬지 얼굴(정면, 광택)."""
    fur, face, ear = C('#4a3024'), C('#e8bf98'), C('#d9a882')
    shadow_ellipse(cv, x, y + r * 1.02, r * 0.85, r * 0.15, 0.4 * a)
    for s in (-1, 1):   # 큰 귀
        sphere(cv, x + s * r * 0.95, y - r * 0.02, r * 0.27, ear, a, 0.45, 0.35, None, 0.5)
        sphere(cv, x + s * r * 0.97, y - r * 0.02, r * 0.15, ear * 0.85, a * 0.8, 0.3, 0.2)
    sblob(cv, [(x, y - r * 0.12, r * 0.86), (x, y + r * 0.22, r * 0.74)], fur, k=r * 0.4, a=a, spec=0.45, rim=0.55, sss=0.25, flat=0.9)
    # 얼굴 판(하트 모양: 두 눈 자리 + 주둥이)
    mzh = 0.1 * yawn
    sblob(cv, [(x - r * 0.3, y - r * 0.2, r * 0.32), (x + r * 0.3, y - r * 0.2, r * 0.32), (x, y + r * (0.32 + mzh), r * 0.45)], face, k=r * 0.25, a=a, spec=0.5, rim=0.3, sss=0.5)
    # 눈썹뼈
    tube(cv, [(x - r * 0.52, y - r * 0.36), (x, y - r * 0.42), (x + r * 0.52, y - r * 0.36)], r * 0.09, face * 0.88, a=a, spec=0.4)
    ink = Ink(cv)
    for s in (-1, 1):
        ex, ey = x + s * r * 0.27, y - r * 0.18
        if yawn > 0.5:
            ink.line([(ex - r * 0.09, ey), (ex, ey + r * 0.04), (ex + r * 0.09, ey)], (0.12, 0.06, 0.06), max(1.5, r * 0.05), a)
        else:
            ink.ellipse(ex, ey, r * 0.1, r * 0.11, (0.15, 0.07, 0.04), a); ink.ellipse(ex - r * 0.035, ey - r * 0.04, r * 0.035, r * 0.035, (1, 1, 1), a)
    # 콧구멍
    for s in (-1, 1): ink.ellipse(x + s * r * 0.07, y + r * 0.1, r * 0.035, r * 0.025, (0.3, 0.15, 0.1), a)
    if yawn > 0.05:
        mh = r * 0.34 * yawn; mw = r * (0.22 + 0.08 * yawn)
        ink.ellipse(x, y + r * 0.42 + mh * 0.4, mw, mh, (0.3, 0.05, 0.08), a)
        ink.ellipse(x, y + r * 0.42 + mh * 0.85, mw * 0.65, mh * 0.45, (1, 0.5, 0.55), a)
    else:
        ink.line([(x - r * 0.2, y + r * 0.42), (x, y + r * 0.47), (x + r * 0.2, y + r * 0.42)], (0.3, 0.12, 0.08), max(1.5, r * 0.035), a)
    ink.over()


# ====================================================================== 물건
def panel(cv, x0, y0, x1, y1, rad, ctop, cbot, a=1.0, bevel=0.3, gloss=0.16):
    im = Image.new('L', (W * 2, H * 2), 0); ImageDraw.Draw(im).rounded_rectangle([x0 * 2, y0 * 2, x1 * 2, y1 * 2], rad * 2, fill=255)
    m = np.asarray(im.resize((W, H), Image.BOX), np.float32) / 255
    by0, by1 = max(0, int(y0) - 2), min(H, int(y1) + 3); bx0, bx1 = max(0, int(x0) - 2), min(W, int(x1) + 3)
    if by1 <= by0 or bx1 <= bx0: return
    m = m[by0:by1, bx0:bx1]
    Y = np.arange(by0, by1, dtype=np.float32)[:, None]
    tt = np.clip((Y - y0) / max(1, (y1 - y0)), 0, 1)[..., None]
    col = C(ctop) * (1 - tt) + C(cbot) * tt
    sh = np.zeros_like(m); sh[3:, :] = m[:-3, :]; up = np.zeros_like(m); up[:-3, :] = m[3:, :]
    col = col + np.clip(m - sh, 0, 1)[..., None] * bevel - np.clip(m - up, 0, 1)[..., None] * bevel * 0.8
    col = col + (np.exp(-((Y - (y0 + (y1 - y0) * 0.1)) / ((y1 - y0) * 0.1 + 1)) ** 2) * gloss)[..., None]
    mm = (m * a)[..., None]; reg = cv[by0:by1, bx0:bx1]; reg[:] = reg * (1 - mm) + col * mm


def pollen(cv, x, y, r, t=0.0, col='#ffcf3a', a=1.0):
    """꽃가루(가시 돋친 공)."""
    ink = Ink(cv)
    for k in range(14):
        an = k / 14 * 6.283 + t * 0.6
        ink.line([(x + r * 0.8 * math.cos(an), y + r * 0.8 * math.sin(an)), (x + r * 1.3 * math.cos(an), y + r * 1.3 * math.sin(an))], tuple(C(col) * 0.85), max(1, r * 0.18), a)
    ink.over()
    sphere(cv, x, y, r, C(col), a, 0.6, 0.5, C('#fff0a0'), 0.4)
    for k in range(5):
        an = k * 1.3 + 0.4; glow_dot(cv, x + r * 0.45 * math.cos(an), y + r * 0.45 * math.sin(an), r * 0.12, C('#a06a00') * -1, 0.5 * a)


def lightning(cv, x0, y0, x1, y1, seed, col='#fff0a0', w=3, k=1.0, segs=7, jag=0.25):
    R = np.random.default_rng(seed); pts = [(x0, y0)]
    dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy); nx, ny = -dy / (L + 1e-6), dx / (L + 1e-6)
    for i in range(1, segs):
        f = i / segs; o = R.uniform(-1, 1) * L * jag / segs * 2
        pts.append((x0 + dx * f + nx * o, y0 + dy * f + ny * o))
    pts.append((x1, y1))
    glines(cv, [pts], C(col), w=w, blur_r=8, k=0.4 * k, core=0.9 * k)


def puff(cv, x, y, dirx, diry, q, seed=1, col='#e8f6ff', n=9, spread=0.5, dist=220, size=26, a=1.0):
    """재채기 공기 구름(q 0→1 퍼짐)."""
    R = np.random.default_rng(seed); pts = []
    for i in range(n):
        an = math.atan2(diry, dirx) + R.uniform(-spread, spread); d = dist * eout(q) * R.uniform(0.35, 1.0)
        pts.append((x + math.cos(an) * d, y + math.sin(an) * d, size * (0.5 + 1.1 * q) * R.uniform(0.6, 1.2)))
    sblob(cv, pts, C(col), k=size * 0.8, a=a * (1 - q) ** 0.7 * 0.85, spec=0.4, rim=0.6, sss=0.6)
    L = []
    for i in range(10):
        an = math.atan2(diry, dirx) + R.uniform(-spread * 1.2, spread * 1.2); d0 = dist * eout(q) * 0.3; d1 = d0 + dist * 0.5 * R.uniform(0.5, 1.2)
        L.append([(x + math.cos(an) * d0, y + math.sin(an) * d0), (x + math.cos(an) * d1, y + math.sin(an) * d1)])
    glines(cv, L, C('#ffffff'), w=2, blur_r=4, k=0.15 * (1 - q), core=0.6 * (1 - q) * a)
