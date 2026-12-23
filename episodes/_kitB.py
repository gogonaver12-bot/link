"""bs09·bs10·bs11 공용 도구(작업자 B). bsx 위에 얹는 반짝이 도형·판·선·귀여운 얼굴·장난감 사람.
다른 편 파일은 고치지 않고 필요한 것만 여기로 옮겨 씀.
"""
import math, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from bsx import *
from bsx import _box, FONT
import bsx as _bsx


def glow_dot(cv, x, y, r, col, k=1.0):
    """bsx.glow_dot과 같지만 반지름 0(튀어나오기 시작 순간)에서 NaN이 안 생기게."""
    if r < 0.6 or k <= 0: return
    return _bsx.glow_dot(cv, x, y, r, col, k)


def u8(a): return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
def f32(im): return np.asarray(im).astype(np.float32) / 255
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def sstep(a, b, x): return ease((x - a) / (b - a)) if b != a else float(x >= a)
def mixc(a, b, t): return np.asarray(a, np.float32) * (1 - t) + np.asarray(b, np.float32) * t
def back_out(x, k=1.6):
    """작게 넘쳤다 돌아오는 이징(오버슈트)."""
    x = clamp(x); x -= 1; return 1 + x * x * ((k + 1) * x + k)


def mixramp(stops, t):
    """stops=[(t0,col),(t1,col)...] 사이 색 보간."""
    t = clamp(t)
    for (a, ca), (b, cb) in zip(stops[:-1], stops[1:]):
        if t <= b: return mixc(ca, cb, ease((t - a) / max(1e-6, b - a)))
    return np.asarray(stops[-1][1], np.float32)


class Ink:
    """2배로 그린 뒤 줄여 붙이는 매끈한 선/도형 레이어(그린 영역만 처리)."""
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
        if r <= 0: return
        s = self.ss; bb = [(x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s]
        self.dc.ellipse(bb, outline=self._c(col, a), width=max(1, int(w * s))); self.da.ellipse(bb, outline=int(255 * clamp(a)), width=max(1, int(w * s))); self.n += 1
        self._grow([x - r, x + r], [y - r, y + r], w + 2)

    def arc(self, x, y, r, a0, a1, col, w, a=1.0):
        """a0,a1 각도(도, 12시=-90)."""
        if r <= 0 or a1 <= a0: return
        s = self.ss; bb = [(x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s]
        self.dc.arc(bb, a0, a1, fill=self._c(col, a), width=max(1, int(w * s))); self.da.arc(bb, a0, a1, fill=int(255 * clamp(a)), width=max(1, int(w * s))); self.n += 1
        self._grow([x - r, x + r], [y - r, y + r], w + 2)

    def pie(self, x, y, r, a0, a1, col, a=1.0):
        if r <= 0 or a1 <= a0: return
        s = self.ss; bb = [(x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s]
        self.dc.pieslice(bb, a0, a1, fill=self._c(col, a)); self.da.pieslice(bb, a0, a1, fill=int(255 * clamp(a))); self.n += 1
        self._grow([x - r, x + r], [y - r, y + r], 2)

    def polygon(self, pts, col, a=1.0):
        s = self.ss; P = [(float(x) * s, float(y) * s) for x, y in pts]
        self.dc.polygon(P, fill=self._c(col, a)); self.da.polygon(P, fill=int(255 * clamp(a))); self.n += 1
        self._grow([p[0] for p in pts], [p[1] for p in pts], 2)

    def rrect(self, x0, y0, x1, y1, rad, col, a=1.0):
        s = self.ss
        if x1 <= x0 or y1 <= y0: return
        self.dc.rounded_rectangle([x0 * s, y0 * s, x1 * s, y1 * s], max(0, rad * s), fill=self._c(col, a)); self.da.rounded_rectangle([x0 * s, y0 * s, x1 * s, y1 * s], max(0, rad * s), fill=int(255 * clamp(a))); self.n += 1
        self._grow([x0, x1], [y0, y1], 2)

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
    key = (cv.shape, top, bot, glow, glow_xy, glow_r)
    if key not in _BGC:
        a = np.zeros(cv.shape, np.float32); bg(a, top, bot, glow, glow_xy, glow_r); _BGC[key] = a
    cv[:] = _BGC[key]; return cv


def bg_mix(cv, a, b, t):
    """두 바탕(bgx 인자 튜플) 사이를 섞음(낮→밤 등)."""
    A = np.zeros(cv.shape, np.float32); B = np.zeros(cv.shape, np.float32); bgx(A, *a); bgx(B, *b)
    cv[:] = A * (1 - t) + B * t


_VIG = {}
def fin(cv, rng=None, vig=0.42, grain=0.016):
    H, W, _ = cv.shape; key = (H, W, vig)
    if key not in _VIG:
        yy, xx = np.mgrid[0:H, 0:W]; d = np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2))
        _VIG[key] = (1 - vig * np.clip(d - 0.55, 0, 1) ** 1.4)[..., None].astype(np.float32)
    cv *= _VIG[key]
    if rng is not None and grain: cv += rng.normal(0, grain, (H, W, 1)).astype(np.float32)
    np.clip(cv, 0, 1, out=cv); return cv


def bokeh(cv, seed, n, t, cols, area=None, r=(8, 30), a=0.12, drift=(6, -4)):
    H, W = cv.shape[:2]; R = np.random.default_rng(seed); x0, y0, x1, y1 = area or (0, 0, W, H)
    for i in range(n):
        x = x0 + (R.uniform(0, x1 - x0) + drift[0] * t) % (x1 - x0); y = y0 + (R.uniform(0, y1 - y0) + drift[1] * t) % (y1 - y0)
        rr = R.uniform(*r); col = cols[i % len(cols)]; k = a * (0.6 + 0.4 * math.sin(t * 1.3 + i))
        glow_dot(cv, x, y, rr, C(col) if isinstance(col, str) else col, k)


def vnoise(shape, cell, seed):
    h, w = shape; R = np.random.default_rng(seed)
    gh, gw = h // cell + 3, w // cell + 3
    g = R.random((gh, gw)).astype(np.float32)
    im = Image.fromarray(g, mode='F').resize((gw * cell, gh * cell), Image.BICUBIC)
    return np.clip(np.asarray(im)[cell:cell + h, cell:cell + w], 0, 1)


def _box1(a, r, axis):
    if r < 1: return a
    pad = [(0, 0)] * a.ndim; pad[axis] = (r + 1, r)
    c = np.cumsum(np.pad(a, pad, mode='edge'), axis=axis, dtype=np.float64)
    n = a.shape[axis]
    hi = np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=axis); lo = np.take(c, np.arange(0, n), axis=axis)
    return ((hi - lo) / (2 * r + 1)).astype(np.float32)


def fblur(a, sigma):
    """실수 가우시안 근사 블러(상자 3번) — 8비트 계단 없음."""
    if sigma < 0.5: return a
    r = max(1, int(round(math.sqrt(12 * sigma * sigma / 3 + 1) / 2)))
    for _ in range(3):
        a = _box1(a, r, 0); a = _box1(a, r, 1)
    return a


# ---------- 모양 ----------
def ell_pts(cx, cy, rx, ry, n=48, rot=0.0, wob=None):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); r = np.ones(n) if wob is None else wob(a)
    x = rx * r * np.cos(a); y = ry * r * np.sin(a); c, s = math.cos(rot), math.sin(rot)
    return np.stack([cx + x * c - y * s, cy + x * s + y * c], 1)


def rr_pts(cx, cy, w, h, rad, rot=0.0, pinch=0.0, n=10):
    """둥근 사각 외곽점. pinch>0이면 좌우 허리가 잘록(척추 몸통 옆모습)."""
    rad = min(rad, w / 2 - 0.1, h / 2 - 0.1); P = []
    hw, hh = w / 2, h / 2
    for (qx, qy, a0) in ((hw - rad, -hh + rad, -90), (hw - rad, hh - rad, 0), (-hw + rad, hh - rad, 90), (-hw + rad, -hh + rad, 180)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n); P.append((qx + rad * math.cos(a), qy + rad * math.sin(a)))
    P = np.array(P)
    if pinch:
        P[:, 0] *= 1 - pinch * (1 - (P[:, 1] / hh) ** 2)
    c, s = math.cos(rot), math.sin(rot)
    return np.stack([cx + P[:, 0] * c - P[:, 1] * s, cy + P[:, 0] * s + P[:, 1] * c], 1)


def hook_punch(cam, t, k=0.24, d=0.45):
    """훅 첫 0.4초: 크게 들어왔다가 빠르게 자리 잡는 카메라 펀치(첫 움직임을 0.2초 안에)."""
    cam.z *= 1 + k * (1 - eout(t / d)); return cam


def _grad(h):
    """화면 끝에 걸려 아주 작게 잘린 조각에서도 안 터지는 기울기."""
    if h.shape[0] < 2 or h.shape[1] < 2: return np.zeros_like(h), np.zeros_like(h)
    return np.gradient(h)


def gshape(cv, pts, col, soft=8.0, a=1.0, spec=0.5, rim=0.4, sss=0.25, shin=24, colfn=None, rimcol=None, emis=0.0, hole=None):
    """반짝이는 입체 도형(아무 다각형). 가장자리만 둥글게 솟은 높이맵 → 법선 → 광택.
    colfn(xx,yy)->(h,w,3) 주면 픽셀마다 색. hole=다각형이면 구멍."""
    pts = np.asarray(pts, np.float32); pad = soft * 2 + 3
    b = _box(cv, pts[:, 0].min() - pad, pts[:, 1].min() - pad, pts[:, 0].max() + pad, pts[:, 1].max() + pad)
    if not b: return None
    x0, y0, x1, y1 = b; w, h = x1 - x0, y1 - y0; ss = 2
    im = Image.new('L', (w * ss, h * ss), 0); d = ImageDraw.Draw(im)
    d.polygon([((x - x0) * ss, (y - y0) * ss) for x, y in pts], fill=255)
    if hole is not None: d.polygon([((x - x0) * ss, (y - y0) * ss) for x, y in hole], fill=0)
    m_im = im.resize((w, h), Image.BOX); m = f32(m_im)
    if not m.any(): return None
    hh = fblur(m, max(1, soft))
    hh = np.sqrt(np.clip(hh, 0, 1)) * soft * 1.5
    gy, gx = _grad(hh); n = np.stack([-gx, -gy, np.ones_like(hh)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    if colfn is not None:
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32); cc = colfn(xx, yy)
    else: cc = np.asarray(col, np.float32)
    c = shade(n, cc, spec, shin, 0.32, rim, None if rimcol is None else np.asarray(rimcol, np.float32), sss)
    if emis: c = c + cc * emis
    mm = (m * a)[..., None]; cv[y0:y1, x0:x1] = cv[y0:y1, x0:x1] * (1 - mm) + c * mm
    return (x0, y0, x1, y1), m


def vtube(cv, pts, rads, col, a=1.0, spec=0.5, rim=0.35, sss=0.25, cols=None):
    pts = np.asarray(pts, np.float32); rads = np.asarray(rads, np.float32)
    rm = rads.max() + 2
    b = _box(cv, pts[:, 0].min() - rm, pts[:, 1].min() - rm, pts[:, 0].max() + rm, pts[:, 1].max() + rm)
    if not b: return
    x0, y0, x1, y1 = b; yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    best = np.full(xx.shape, 1e9, np.float32); bvx = np.zeros_like(xx); bvy = np.zeros_like(xx); brad = np.ones_like(xx); bi = np.zeros_like(xx)
    for i in range(len(pts) - 1):
        ax, ay = pts[i]; bx, by = pts[i + 1]; vx, vy = bx - ax, by - ay; ll = vx * vx + vy * vy + 1e-6
        tt = np.clip(((xx - ax) * vx + (yy - ay) * vy) / ll, 0, 1)
        qx, qy = ax + tt * vx - xx, ay + tt * vy - yy; d = np.hypot(qx, qy)
        rad = rads[i] + (rads[i + 1] - rads[i]) * tt; dn = d / rad
        sel = dn < best
        best = np.where(sel, dn, best); bvx = np.where(sel, -qx, bvx); bvy = np.where(sel, -qy, bvy); brad = np.where(sel, rad, brad); bi = np.where(sel, i + tt, bi)
    s_ = np.clip(best, 0, 1); dz = np.sqrt(np.clip(1 - s_ * s_, 0, 1)); nn = np.hypot(bvx, bvy) + 1e-6
    n = np.stack([bvx / nn * s_, bvy / nn * s_, dz], -1)
    m = np.clip((1 - best) * brad * 0.9, 0, 1)
    if cols is not None:
        cols = np.asarray(cols, np.float32); k = np.clip(bi, 0, len(cols) - 1)
        i0 = np.floor(k).astype(int); i1 = np.minimum(i0 + 1, len(cols) - 1); f = (k - i0)[..., None]
        cc = cols[i0] * (1 - f) + cols[i1] * f
    else: cc = np.asarray(col, np.float32)
    c = shade(n, cc, spec, 26, 0.3, rim, None, sss)
    m = (m * a)[..., None]; cv[y0:y1, x0:x1] = cv[y0:y1, x0:x1] * (1 - m) + c * m


def soft_blob(cv, pts, col, spec=0.5, rim=0.45, sss=0.35, a=1.0, soft=0.28, colfn=None):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]; rm = max(p[2] for p in pts) * 2.2
    b = _box(cv, min(xs) - rm, min(ys) - rm, max(xs) + rm, max(ys) + rm)
    if not b: return
    x0, y0, x1, y1 = b; yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32); f = np.zeros_like(xx)
    for (px, py, r) in pts: f += r * r / ((xx - px) ** 2 + (yy - py) ** 2 + 1.0)
    m = np.clip((f - 1.0) * 6, 0, 1)
    rr = max(2, int(np.median([p[2] for p in pts]) * soft))
    h = fblur(m.astype(np.float32), rr)
    h = np.sqrt(np.clip(h, 0, 1)) * rr * 1.6
    gy, gx = _grad(h); n = np.stack([-gx, -gy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    cc = colfn(xx, yy) if colfn is not None else np.asarray(col, np.float32)
    c = shade(n, cc, spec, 24, 0.32, rim, None, sss)
    m = (m * a)[..., None]; cv[y0:y1, x0:x1] = cv[y0:y1, x0:x1] * (1 - m) + c * m


def rings(cv, x, y, t, col, n=4, rate=0.9, r0=10, maxr=260, w=5, k=0.8, damp=1.6, sq=1.0):
    b = _box(cv, x - maxr - 3 * w, y - maxr * sq - 3 * w, x + maxr + 3 * w, y + maxr * sq + 3 * w)
    if not b: return
    x0, y0, x1, y1 = b; yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    d = np.hypot(xx - x, (yy - y) / sq); g = np.zeros_like(d)
    for i in range(n):
        ph = (t * rate + i / n) % 1.0; R = r0 + ph * (maxr - r0); amp = k * (1 - ph) ** damp * min(1, ph * 8)
        g += np.exp(-((d - R) / w) ** 2) * amp
    cv[y0:y1, x0:x1] += np.asarray(col, np.float32) * g[..., None]


def sparkle(cv, x, y, s, col, k=1.0):
    b = _box(cv, x - s, y - s, x + s, y + s)
    if not b or s < 2: return
    x0, y0, x1, y1 = b; yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dx = np.abs(xx - x) / s; dy = np.abs(yy - y) / s
    g = np.exp(-(dx * 12) ** 2) * np.clip(1 - dy, 0, 1) ** 2 + np.exp(-(dy * 12) ** 2) * np.clip(1 - dx, 0, 1) ** 2 + np.exp(-(dx * dx + dy * dy) * 40)
    cv[y0:y1, x0:x1] += np.asarray(col, np.float32) * (g * k)[..., None]


def sparkles(cv, seed, n, t, area, col=(1, 0.95, 0.7), size=(10, 20), rate=1.0, k=1.0):
    R = np.random.default_rng(seed); x0, y0, x1, y1 = area
    for i in range(n):
        x = R.uniform(x0, x1); y = R.uniform(y0, y1); ph = R.uniform(0, 1); sp = R.uniform(0.6, 1.4) * rate
        q = (t * sp + ph) % 1; kk = math.sin(q * math.pi) ** 3
        if kk > 0.02: sparkle(cv, x, y, R.uniform(*size) * (0.5 + 0.5 * kk), np.asarray(col, np.float32), kk * k)


def droplet(cv, x, y, r, col=None, a=1.0):
    """물방울(반짝이는 파란 구 + 하이라이트)."""
    col = C('#7fd3ff') if col is None else col
    sphere(cv, x, y, r, col, a * 0.85, 0.95, 0.7, C('#e8fbff'), 0.25)
    glow_dot(cv, x - r * 0.35, y - r * 0.4, max(1.0, r * 0.2), C('#ffffff'), 0.8 * a)


def glow_line(cv, pts, col, w=4, glow=10, k=1.0, core=(1, 1, 1), core_k=0.6):
    """빛나는 선(그래프·신호)."""
    if len(pts) < 2: return
    g = Ink(cv); g.line(pts, col, w * 2.2); g.add(glow, 0.9 * k)
    l = Ink(cv); l.line(pts, col, w); l.over(0, k)
    if core_k: c_ = Ink(cv); c_.line(pts, core, max(1, w * 0.35)); c_.over(0, core_k * k)


def text(cv, s, x, y, size=32, col=(1, 1, 1), stroke=4, anchor='mm', a=1.0):
    f = ImageFont.truetype(FONT, int(size)); tw = f.getlength(s) + stroke * 2 + 8; th = size * 1.5 + stroke * 2
    x0, y0 = int(x - tw if anchor[0] == 'r' else (x if anchor[0] == 'l' else x - tw / 2)) - 2, int(y - th / 2) - 2
    x0 = max(0, x0); y0 = max(0, y0); x1 = min(cv.shape[1], int(x0 + tw + 6)); y1 = min(cv.shape[0], int(y0 + th + 6))
    if x1 <= x0 or y1 <= y0: return
    im = Image.new('RGBA', (x1 - x0, y1 - y0), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((x - x0, y - y0), s, font=f, fill=tuple(int(255 * clamp(c)) for c in col) + (255,), anchor=anchor, stroke_width=stroke, stroke_fill=(0, 0, 0, 255))
    arr = f32(im); al = arr[..., 3:4] * a
    cv[y0:y1, x0:x1] = cv[y0:y1, x0:x1] * (1 - al) + arr[..., :3] * al


def tag(cv, s, x, y, size=32, box=(0.9, 0.3, 0.3), col=(1, 1, 1), pop=1.0):
    """둥근 상자 이름표(톡 튀어나옴). pop 0..1."""
    if pop <= 0.01: return
    sc = back_out(pop, 2.2); f = ImageFont.truetype(FONT, max(8, int(size * sc)))
    tw = f.getlength(s); sz = size * sc; ink = Ink(cv)
    ink.rrect(x - tw / 2 - 14 * sc, y - sz * 0.72, x + tw / 2 + 14 * sc, y + sz * 0.72, 11 * sc, (0, 0, 0), 0.35)
    ink.over(4)
    p = Ink(cv); p.rrect(x - tw / 2 - 14 * sc, y - sz * 0.75 - 2, x + tw / 2 + 14 * sc, y + sz * 0.75 - 2, 11 * sc, box); p.over()
    hl = Ink(cv); hl.rrect(x - tw / 2 - 10 * sc, y - sz * 0.7, x + tw / 2 + 10 * sc, y - sz * 0.05, 9 * sc, (1, 1, 1), 0.16); hl.over(1)
    text(cv, s, x, y - 2, size * sc, col, stroke=0)


def panel(cv, x0, y0, x1, y1, rad=22, ctop='#1d2b3c', cbot='#0d1520', a=0.92, gloss=0.12):
    """유리판(그래프 바탕)."""
    sh = Ink(cv); sh.rrect(x0 + 4, y0 + 10, x1 + 4, y1 + 10, rad, (0, 0, 0), 0.5); sh.over(10)
    H = cv.shape[0]; p = Ink(cv)
    p.rrect(x0, y0, x1, y1, rad, (1, 1, 1)); r = p.get()
    if r is None: return
    _, m, (bx0, by0, bx1, by1) = r
    yy = np.arange(by0, by1, dtype=np.float32)[:, None, None]; tt = np.clip((yy - y0) / max(1, y1 - y0), 0, 1)
    col = C(ctop) * (1 - tt) + C(cbot) * tt
    col = col + np.exp(-((yy - (y0 + (y1 - y0) * 0.1)) / ((y1 - y0) * 0.08 + 1)) ** 2) * gloss
    v = cv[by0:by1, bx0:bx1]; v[:] = v * (1 - m * a) + col * m * a
    e = Ink(cv); e.rrect(x0, y0, x1, y1, rad, (0, 0, 0), 0); e.n = 0
    o = Ink(cv)
    o.dc.rounded_rectangle([x0 * 2, y0 * 2, x1 * 2, y1 * 2], rad * 2, outline=(140, 190, 230), width=3); o.da.rounded_rectangle([x0 * 2, y0 * 2, x1 * 2, y1 * 2], rad * 2, outline=150, width=3); o.n = 1; o._grow([x0, x1], [y0, y1], 3)
    o.over()


# ---------- 귀여운 얼굴 ----------
def face(cv, x, y, s, t, mood='smile', look=(0, 0), blink_every=2.4, blush=True, mouth_open=0.0, seed=0):
    """반짝이는 검은 눈 + 볼터치 + 입. s=눈 사이 반간격 단위(대략 얼굴 크기/4)."""
    blink = ((t + seed * 0.7) % blink_every) < 0.11
    for sg in (-1, 1):
        ex, ey = x + sg * s * 1.0, y
        if mood == 'worry':
            br = Ink(cv); br.line([(ex - s * 0.4, ey - s * 0.95 - sg * 0 + (s * 0.18 if sg < 0 else -0.0)), (ex + s * 0.4, ey - s * 0.95 + (0 if sg < 0 else s * 0.18))], (0.12, 0.06, 0.08), max(2, s * 0.14)); br.over()
        if blink or mood == 'happy':
            k = Ink(cv)
            if mood == 'happy' and not blink:
                k.arc(ex, ey + s * 0.15, s * 0.38, 200, 340, (0.1, 0.05, 0.06), max(2, s * 0.16))
            else:
                k.line([(ex - s * 0.36, ey), (ex + s * 0.36, ey)], (0.1, 0.05, 0.06), max(2, s * 0.16))
            k.over()
        else:
            sphere(cv, ex + look[0] * s * 0.12, ey + look[1] * s * 0.12, s * 0.42, C('#160c10'), 1, 0.95, 0.35)
            glow_dot(cv, ex - s * 0.13 + look[0] * s * 0.12, ey - s * 0.17, max(1.2, s * 0.11), C('#ffffff'), 1.1)
            glow_dot(cv, ex + s * 0.13 + look[0] * s * 0.12, ey + s * 0.14, max(0.8, s * 0.06), C('#ffffff'), 0.7)
    if blush:
        bl = Ink(cv)
        for sg in (-1, 1): bl.ellipse(x + sg * s * 1.75, y + s * 0.62, s * 0.42, s * 0.24, (1, 0.42, 0.55), 0.55)
        bl.over(max(1, s * 0.15))
    mo = Ink(cv); my = y + s * 0.62
    if mood in ('smile', 'happy'):
        mw = s * 0.42; oh = s * (0.25 + 0.35 * mouth_open)
        mo.polygon([(x - mw, my)] + [(x + mw * math.cos(a), my + oh * math.sin(a)) for a in np.linspace(0, math.pi, 12)] + [(x + mw, my)], (0.45, 0.08, 0.13))
        if mouth_open > 0.2: mo.ellipse(x, my + oh * 0.62, mw * 0.5, oh * 0.3, (1, 0.5, 0.55))
    elif mood == 'worry':
        mo.arc(x, my + s * 0.35, s * 0.3, 200, 340, (0.35, 0.06, 0.1), max(2, s * 0.13))
    elif mood == 'o':
        mo.ellipse(x, my + s * 0.1, s * 0.2, s * (0.22 + 0.1 * mouth_open), (0.4, 0.06, 0.12))
    mo.over()


# ---------- 장난감 사람(반짝이 피규어) ----------
def toy_person(cv, cam, x, y, hgt, t, col=None, shrink=1.0, mood='smile', tilt=0.0, look=(0, 0), arms_up=0.0, xray=0.0, spine_fn=None, a=1.0):
    """발이 (x,y)에 닿고 키 hgt(월드)인 둥근 피규어. shrink<1이면 몸통이 눌려 짧아짐. spine_fn(cv, top, bottom) 있으면 엑스레이 척추."""
    col = C('#7fc6ff') if col is None else col
    hh = hgt
    leg = hh * 0.44; torso = hh * 0.31 * shrink; headr = hh * 0.105
    ct, st = math.cos(tilt), math.sin(tilt)
    def P(dx, dy):     # 발 기준 몸 좌표(위가 -)
        return cam.p(x + dx * ct - dy * st, y + dx * st + dy * ct)
    hip = -leg; sh_ = hip - torso; neck = sh_ - hh * 0.03; hc = neck - headr * 0.95
    lw = cam.s(hh * 0.055); aw = cam.s(hh * 0.042)
    sw = math.sin(t * 3) * 0.04
    for sg in (-1, 1):
        tube(cv, [P(sg * hh * 0.055, hip + 4), P(sg * hh * 0.06, -hh * 0.01)], lw, col * 0.86, a=a, spec=0.5)
        sphere(cv, *P(sg * hh * 0.07, -hh * 0.005), cam.s(hh * 0.05), col * 0.8, a, 0.6, 0.3, squash=0.6)
    body = [P(0, hip - torso * 0.1), P(0, sh_ + torso * 0.25)]
    tube(cv, body, cam.s(hh * 0.11), col, a=a, spec=0.55, rim=0.45)
    if xray > 0 and spine_fn is not None:
        spine_fn(cv, P(0, sh_ - hh * 0.005), P(0, hip + hh * 0.01), xray)
    for sg in (-1, 1):
        up = arms_up
        hx = sg * hh * (0.17 + 0.1 * up); hy = sh_ + torso * (0.85 - 1.9 * up) + sg * sw * hh
        tube(cv, [P(sg * hh * 0.11, sh_ + hh * 0.03), P((sg * hh * 0.11 + hx) / 2 + sg * hh * 0.02, (sh_ + hy) / 2), P(hx, hy)], aw, col * 0.92, a=a, spec=0.5)
        sphere(cv, *P(hx, hy), cam.s(hh * 0.045), col * 0.95, a, 0.6, 0.3)
    tube(cv, [P(0, sh_ + 2), P(0, neck - 2)], cam.s(hh * 0.04), col * 0.9, a=a)
    hx_, hy_ = P(0, hc)
    sphere(cv, hx_, hy_, cam.s(headr), col * 1.05, a, 0.65, 0.5, C('#ffffff'), 0.25)
    if a > 0.5:
        face(cv, hx_ + cam.s(headr * 0.05), hy_ + cam.s(headr * 0.05), cam.s(headr * 0.3), t, mood, look)
    return dict(head=(hx_, hy_), headr=cam.s(headr), top=P(0, hc - headr), hip=P(0, hip), shoulder=P(0, sh_))


# ---------- 시계 ----------
def clockface(cv, x, y, r, hand_frac, t, minute_frac=None, sector=None, sector_col=(0.35, 0.75, 1.0), rim_col='#3a8fb8'):
    """둥근 시계. hand_frac 0..1(시침 한 바퀴=12시간), minute_frac 분침, sector=(a0,a1) 0..1 부채꼴."""
    sphere(cv, x, y, r * 1.1, C(rim_col), 1, 0.85, 0.55, C('#bdf0ff'), 0.1)
    b = _box(cv, x - r, y - r, x + r, y + r)
    if not b: return
    x0, y0, x1, y1 = b
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32); dx, dy = (xx - x) / r, (yy - y) / r; d = np.hypot(dx, dy)
    ang = (np.arctan2(dx, -dy) / (2 * np.pi)) % 1.0
    m = np.clip((0.93 - d) * r * 0.8, 0, 1)[..., None]
    face_ = C('#f4f9ff') * (1 - 0.22 * np.clip(dy + 0.3, 0, 1))[..., None]
    reg = cv[y0:y1, x0:x1]; reg[:] = reg * (1 - m) + face_ * m
    if sector is not None:
        a0, a1 = sector
        sec = (((ang - a0) % 1.0) <= ((a1 - a0) % 1.0 if a1 - a0 < 1 else 1)) & (d < 0.86)
        reg[:] = reg * (1 - (sec * 0.55)[..., None]) + np.asarray(sector_col, np.float32) * (sec * 0.55)[..., None]
    ink = Ink(cv)
    for i in range(12):
        a = i / 12 * 2 * math.pi; L = 0.16 if i % 3 == 0 else 0.08
        ink.line([(x + math.sin(a) * r * 0.86, y - math.cos(a) * r * 0.86), (x + math.sin(a) * r * (0.86 - L), y - math.cos(a) * r * (0.86 - L))], (0.12, 0.2, 0.28), r * (0.045 if i % 3 == 0 else 0.025))
    ink.over()
    a = hand_frac * 2 * math.pi
    tube(cv, [(x, y), (x + math.sin(a) * r * 0.5, y - math.cos(a) * r * 0.5)], r * 0.05, C('#203448'), spec=0.7, r1=r * 0.035)
    if minute_frac is not None:
        a = minute_frac * 2 * math.pi
        tube(cv, [(x, y), (x + math.sin(a) * r * 0.74, y - math.cos(a) * r * 0.74)], r * 0.035, C('#ff7a3d'), spec=0.7, r1=r * 0.022)
    sphere(cv, x, y, r * 0.07, C('#ff8a3d'), 1, 0.8, 0.4)


def stars(cv, seed, n, t, area=None, k=1.0):
    H, W = cv.shape[:2]; R = np.random.default_rng(seed); x0, y0, x1, y1 = area or (0, 0, W, H)
    for i in range(n):
        x = R.uniform(x0, x1); y = R.uniform(y0, y1); tw = 0.5 + 0.5 * math.sin(t * R.uniform(1.5, 4) + i)
        glow_dot(cv, x, y, R.uniform(0.8, 2.0), C('#ffffff'), k * (0.35 + 0.65 * tw))


def shadow(cv, x, y, rx, ry, a=0.4):
    s = Ink(cv); s.ellipse(x, y, rx, ry, (0, 0, 0), a); s.over(max(2, ry * 0.6))


def cr_interp(xk, yk, x):
    """Catmull-Rom 매끈 보간(xk 오름차순)."""
    xk = np.asarray(xk, float); yk = np.asarray(yk, float); x = np.clip(np.asarray(x, float), xk[0], xk[-1])
    i = np.clip(np.searchsorted(xk, x) - 1, 0, len(xk) - 2)
    x0, x1 = xk[i], xk[i + 1]; tt = (x - x0) / (x1 - x0)
    p0 = yk[np.maximum(i - 1, 0)]; p1 = yk[i]; p2 = yk[i + 1]; p3 = yk[np.minimum(i + 2, len(yk) - 1)]
    t2, t3 = tt * tt, tt * tt * tt
    return 0.5 * ((2 * p1) + (-p0 + p2) * tt + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)


_TRAB = {}
def trab_tex(N=512, seed=5):
    """해면뼈(뼈 잔기둥) 그물 무늬 0..1(1=잔기둥). 한 번 만들어 둠."""
    if N not in _TRAB:
        a = vnoise((N + 64, N + 64), 22, seed)[:N, :N] * 0.65 + vnoise((N + 64, N + 64), 11, seed + 1)[:N, :N] * 0.35
        b = vnoise((N + 64, N + 64), 17, seed + 2)[:N, :N]
        s1 = np.exp(-((a - 0.5) / 0.035) ** 2); s2 = np.exp(-((b - 0.5) / 0.03) ** 2) * 0.8
        t = np.clip(s1 + s2, 0, 1)
        _TRAB[N] = f32(u8(np.repeat(t[..., None], 3, -1)).filter(ImageFilter.GaussianBlur(1.0)))[..., 0]
    return _TRAB[N]


def world_tex(cam, tex, scale=1.0):
    """화면 좌표 → 월드 좌표로 텍스처를 붙이는 colfn용 샘플러."""
    N = tex.shape[0]
    def f(xx, yy):
        wx = cam.cx + (xx - cam.W / 2) / cam.z; wy = cam.cy + (yy - cam.H / 2) / cam.z
        if cam.rot:
            c, s = math.cos(-cam.rot), math.sin(-cam.rot)
            dx, dy = (xx - cam.W / 2) / cam.z, (yy - cam.H / 2) / cam.z
            wx = cam.cx + dx * c - dy * s; wy = cam.cy + dx * s + dy * c
        return tex[(wy * scale).astype(int) % N, (wx * scale).astype(int) % N]
    return f


def blit_world(cv, img, cam, wx0, wy0, wx1, wy1, a=1.0):
    """미리 그린 RGBA(PIL) 그림을 월드 사각형(wx0,wy0)-(wx1,wy1)에 카메라대로 붙임(회전 포함)."""
    W, H = cv.shape[1], cv.shape[0]; iw, ih = img.size
    sx = iw / (wx1 - wx0); sy = ih / (wy1 - wy0)
    c, s = math.cos(-cam.rot), math.sin(-cam.rot); z = cam.z
    # 화면 (X,Y) → 월드: dx=(X-W/2)/z, dy=(Y-H/2)/z, 회전 역 → wx = cx + dx*c - dy*s ...
    a_ = c / z * sx; b_ = -s / z * sx; c_ = (cam.cx - wx0) * sx - (W / 2 * c / z - H / 2 * s / z) * sx
    d_ = s / z * sy; e_ = c / z * sy; f_ = (cam.cy - wy0) * sy - (W / 2 * s / z + H / 2 * c / z) * sy
    im = img.transform((W, H), Image.AFFINE, (a_, b_, c_, d_, e_, f_), resample=Image.BILINEAR)
    arr = f32(im); al = arr[..., 3:4] * a
    cv[:] = cv * (1 - al) + arr[..., :3] * al


def gmask(cv, draw, bbox, col, soft=8.0, a=1.0, spec=0.5, rim=0.4, sss=0.25, shin=24, colfn=None, rimcol=None, emis=0.0):
    """draw(d, ox, oy, ss): PIL ImageDraw에 (화면 좌표 - ox)*ss로 그려 마스크를 만들고 gshape처럼 입체로."""
    pad = soft * 2 + 3
    b = _box(cv, bbox[0] - pad, bbox[1] - pad, bbox[2] + pad, bbox[3] + pad)
    if not b: return
    x0, y0, x1, y1 = b; w, h = x1 - x0, y1 - y0; ss = 2
    im = Image.new('L', (w * ss, h * ss), 0); d = ImageDraw.Draw(im); draw(d, x0, y0, ss)
    m = f32(im.resize((w, h), Image.BOX))
    if not m.any(): return
    hh = np.sqrt(np.clip(fblur(m, max(1, soft)), 0, 1)) * soft * 1.5
    gy, gx = _grad(hh); n = np.stack([-gx, -gy, np.ones_like(hh)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    if colfn is not None:
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32); cc = colfn(xx, yy)
    else: cc = np.asarray(col, np.float32)
    c = shade(n, cc, spec, shin, 0.32, rim, None if rimcol is None else np.asarray(rimcol, np.float32), sss)
    if emis: c = c + cc * emis
    mm = (m * a)[..., None]; cv[y0:y1, x0:x1] = cv[y0:y1, x0:x1] * (1 - mm) + c * mm


def dog_bone(cv, x, y, L, r, col, rot=0.0, a=1.0, colfn=None, spec=0.7, rim=0.55, emis=0.0):
    """만화 뼈: 가는 막대 + 양끝 둥근 혹 2개씩. L=혹 중심 사이 길이, r=혹 반지름."""
    c_, s_ = math.cos(rot), math.sin(rot)
    def R(px, py): return (x + px * c_ - py * s_, y + px * s_ + py * c_)
    hw = r * 0.62; ko = r * 0.62
    shaft = [R(-L / 2, -hw), R(L / 2, -hw), R(L / 2, hw), R(-L / 2, hw)]
    knobs = [R(sx * L / 2, sy * ko) for sx in (-1, 1) for sy in (-1, 1)]
    ext = L / 2 + r * 1.8
    bb = (x - ext, y - ext, x + ext, y + ext)
    def draw(d, ox, oy, ss):
        d.polygon([((px - ox) * ss, (py - oy) * ss) for px, py in shaft], fill=255)
        for kx, ky in knobs: d.ellipse([(kx - r - ox) * ss, (ky - r - oy) * ss, (kx + r - ox) * ss, (ky + r - oy) * ss], fill=255)
    gmask(cv, draw, bb, col, soft=r * 0.55, a=a, spec=spec, rim=rim, sss=0.3, colfn=colfn, emis=emis, rimcol=(1, 1, 1))
