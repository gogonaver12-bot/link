"""bs15~bs17 공용 그림 도구(작업자 D). bsx 위에 얹는 것: 매끈한 선(Ink), 아무 모양 광택 입체(gshape),
귀여운 얼굴(face), 이름표 튀어나오기(pop_tag), 숫자 알약(num_pill), 보케·반짝이·파동 고리."""
import math, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from bsx import *
from bsx import _box, FONT
DJV = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'

def u8(a): return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
def f32(im): return np.asarray(im).astype(np.float32) / 255
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def sstep(a, b, x): return ease((x - a) / (b - a)) if b != a else float(x >= a)
def mixc(a, b, t): return np.asarray(a, np.float32) * (1 - t) + np.asarray(b, np.float32) * t
def eback(x, s=1.70158):
    """작게 넘쳤다 돌아오는 이징(카메라 오버슈트)."""
    x = clamp(x); x -= 1; return x * x * ((s + 1) * x + s) + 1
def bounce_in(x):
    x = clamp(x); return 1 + 0.25 * math.sin(x * math.pi) * (1 - x) if x > 0 else 0.0


class Ink:
    """2배로 그린 뒤 줄여 붙이는 매끈한 선/도형 레이어. 그린 영역만 줄여 붙여서 빠름."""
    def __init__(self, cv, ss=2):
        self.cv = cv; self.ss = ss; self.H, self.W = cv.shape[:2]
        self.c = Image.new('RGB', (self.W * ss, self.H * ss), (0, 0, 0)); self.a = Image.new('L', (self.W * ss, self.H * ss), 0)
        self.dc = ImageDraw.Draw(self.c); self.da = ImageDraw.Draw(self.a); self.n = 0
        self.bb = [1e9, 1e9, -1e9, -1e9]

    def _grow(self, xs, ys, pad):
        b = self.bb; b[0] = min(b[0], min(xs) - pad); b[1] = min(b[1], min(ys) - pad); b[2] = max(b[2], max(xs) + pad); b[3] = max(b[3], max(ys) + pad)

    def _c(self, col, a=1.0): return tuple(int(255 * clamp(float(v) * clamp(a))) for v in col)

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

    def ring(self, x, y, r, col, w, a=1.0, ry=None):
        ry = r if ry is None else ry
        s = self.ss; bb = [(x - r) * s, (y - ry) * s, (x + r) * s, (y + ry) * s]
        if r <= 0 or ry <= 0: return
        self.dc.ellipse(bb, outline=self._c(col, a), width=max(1, int(w * s))); self.da.ellipse(bb, outline=int(255 * clamp(a)), width=max(1, int(w * s))); self.n += 1
        self._grow([x - r, x + r], [y - ry, y + ry], 2)

    def arc(self, x, y, r, a0, a1, col, w, a=1.0):
        s = self.ss; bb = [(x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s]
        if r <= 0: return
        self.dc.arc(bb, a0, a1, fill=self._c(col, a), width=max(1, int(w * s))); self.da.arc(bb, a0, a1, fill=int(255 * clamp(a)), width=max(1, int(w * s))); self.n += 1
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

    def text(self, x, y, txt, size, col, a=1.0, stroke=0, scol=(0, 0, 0), anchor='mm', font=None):
        if font is None and 'μ' in txt:
            return self.mtext(x, y, txt, size, col, a, stroke, scol)
        s = self.ss; f = ImageFont.truetype(font or FONT, max(6, int(size * s)))
        self.dc.text((x * s, y * s), txt, font=f, fill=self._c(col, a), anchor=anchor, stroke_width=int(stroke * s), stroke_fill=self._c(scol, a))
        self.da.text((x * s, y * s), txt, font=f, fill=int(255 * clamp(a)), anchor=anchor, stroke_width=int(stroke * s), stroke_fill=int(255 * clamp(a)))
        self.n += 1; tw = f.getlength(txt) / s
        self._grow([x - tw, x + tw], [y - size, y + size], stroke + 4)

    def mtext(self, x, y, txt, size, col, a=1.0, stroke=0, scol=(0, 0, 0)):
        """μ만 다른 글꼴로(검은한산스에 μ 없음)."""
        segs = []; cur = ''
        for ch in txt:
            if ch == 'μ':
                if cur: segs.append((cur, FONT)); cur = ''
                segs.append(('μ', DJV))
            else: cur += ch
        if cur: segs.append((cur, FONT))
        ws = [ImageFont.truetype(fp, max(6, int(size * (0.92 if fp == DJV else 1)))).getlength(tx) for tx, fp in segs]
        xx = x - sum(ws) / 2
        for (tx, fp), w in zip(segs, ws):
            self.text(xx, y + (size * 0.04 if fp == DJV else 0), tx, size * (0.92 if fp == DJV else 1), col, a, stroke, scol, 'lm', font=fp); xx += w

    def get(self, blur_r=0):
        pad = int(blur_r * 3) + 2; b = self.bb
        x0, y0 = max(0, int(b[0]) - pad), max(0, int(b[1]) - pad); x1, y1 = min(self.W, int(b[2]) + pad + 1), min(self.H, int(b[3]) + pad + 1)
        if x1 <= x0 or y1 <= y0: return None
        s = self.ss; box = (x0 * s, y0 * s, x1 * s, y1 * s)
        c = self.c.crop(box).resize((x1 - x0, y1 - y0), Image.BOX); a = self.a.crop(box).resize((x1 - x0, y1 - y0), Image.BOX)
        if blur_r: c = c.filter(ImageFilter.GaussianBlur(blur_r)); a = a.filter(ImageFilter.GaussianBlur(blur_r))
        ca = f32(c); aa = f32(a)[..., None]
        return ca, aa, (x0, y0, x1, y1)

    def over(self, blur_r=0, k=1.0):
        if not self.n: return
        r = self.get(blur_r)
        if r is None: return
        c, a, (x0, y0, x1, y1) = r; v = self.cv[y0:y1, x0:x1]
        # c는 알파가 곱해진 색(premultiplied)
        v[:] = v * (1 - a * k) + c * k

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

_VIG = {}
def fin(cv, rng=None, vig=0.42, grain=0.014):
    H, W, _ = cv.shape; key = (H, W, vig)
    if key not in _VIG:
        yy, xx = np.mgrid[0:H, 0:W]; d = np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2))
        _VIG[key] = (1 - vig * np.clip(d - 0.55, 0, 1) ** 1.4)[..., None].astype(np.float32)
    cv *= _VIG[key]
    if rng is not None and grain: cv += rng.normal(0, grain, (H, W, 1)).astype(np.float32)
    np.clip(cv, 0, 1, out=cv); return cv

def glow_at(cv, x, y, r, col, k=1.0):
    """넓고 부드러운 빛(배경 키 라이트)."""
    b = _box(cv, x - r * 2, y - r * 2, x + r * 2, y + r * 2)
    if not b: return
    x0, y0, x1, y1 = b; yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    d = np.hypot(xx - x, yy - y) / r; g = np.exp(-d * d * 1.4) * k
    cv[y0:y1, x0:x1] += np.asarray(col, np.float32) * g[..., None]

def bokeh(cv, seed, n, t, cols, area=None, r=(8, 30), a=0.12, drift=(6, -4)):
    H, W = cv.shape[:2]; R = np.random.default_rng(seed); x0, y0, x1, y1 = area or (0, 0, W, H)
    for i in range(n):
        x = x0 + (R.uniform(0, x1 - x0) + drift[0] * t) % (x1 - x0); y = y0 + (R.uniform(0, y1 - y0) + drift[1] * t) % (y1 - y0)
        rr = R.uniform(*r); col = cols[i % len(cols)]; k = a * (0.6 + 0.4 * math.sin(t * 1.3 + i))
        glow_dot(cv, x, y, rr, C(col) if isinstance(col, str) else col, k)

def star4(ink, x, y, r, col, a=1.0, rot=0.0):
    pts = []
    for k in range(8):
        an = rot + k * math.pi / 4; rr = r if k % 2 == 0 else r * 0.22
        pts.append((x + rr * math.cos(an), y + rr * math.sin(an)))
    ink.polygon(pts, col, a)

def sparkles(cv, cx, cy, t, n=7, rx=150, ry=110, size=14, rate=0.9, cols=((1, 0.95, 0.55), (1, 1, 1))):
    sp = Ink(cv)
    for j in range(n):
        q = (t * rate + j / n) % 1; an = j * 2.39 + 0.3
        x = cx + (rx + 30 * q) * math.cos(an); y = cy + (ry + 24 * q) * math.sin(an)
        star4(sp, x, y, size * math.sin(q * math.pi) + 1, cols[j % len(cols)], 1.0, t * 0.6 + j)
    sp.add(1.0); sp.over()

def rings(cv, x, y, t, col, n=4, rate=0.9, r0=10, maxr=260, w=5, k=0.8, damp=1.6, sq=1.0):
    b = _box(cv, x - maxr - 3 * w, y - maxr * sq - 3 * w, x + maxr + 3 * w, y + maxr * sq + 3 * w)
    if not b: return
    x0, y0, x1, y1 = b; yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    d = np.hypot(xx - x, (yy - y) / sq); g = np.zeros_like(d)
    for i in range(n):
        ph = (t * rate + i / n) % 1.0; R = r0 + ph * (maxr - r0); amp = k * (1 - ph) ** damp * min(1, ph * 8)
        g += np.exp(-((d - R) / w) ** 2) * amp
    cv[y0:y1, x0:x1] += np.asarray(col, np.float32) * g[..., None]

def ring_once(cv, x, y, ph, col, maxr=200, w=6, k=1.0, sq=1.0):
    """한 번 퍼지는 충격 고리(ph 0..1)."""
    if ph <= 0 or ph >= 1: return
    R = 8 + ph * maxr; amp = k * (1 - ph) ** 1.5
    b = _box(cv, x - R - 4 * w, y - R * sq - 4 * w, x + R + 4 * w, y + R * sq + 4 * w)
    if not b: return
    x0, y0, x1, y1 = b; yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    d = np.hypot(xx - x, (yy - y) / sq); g = np.exp(-((d - R) / w) ** 2) * amp
    cv[y0:y1, x0:x1] += np.asarray(col, np.float32) * g[..., None]

# ---------- 경로 ----------
def chaikin(pts, it=3, closed=False):
    p = np.asarray(pts, float)
    for _ in range(it):
        if closed:
            q = p * 0.75 + np.roll(p, -1, 0) * 0.25; r = p * 0.25 + np.roll(p, -1, 0) * 0.75
            p = np.stack([q, r], 1).reshape(-1, 2)
        else:
            q = p[:-1] * 0.75 + p[1:] * 0.25; r = p[:-1] * 0.25 + p[1:] * 0.75
            p = np.vstack([p[:1], np.stack([q, r], 1).reshape(-1, 2), p[-1:]])
    return p

def resample(pts, step):
    pts = np.asarray(pts, float); seg = np.hypot(*np.diff(pts, axis=0).T); cum = np.concatenate([[0], np.cumsum(seg)])
    n = max(2, int(cum[-1] / step) + 1); s = np.linspace(0, cum[-1], n)
    return np.stack([np.interp(s, cum, pts[:, 0]), np.interp(s, cum, pts[:, 1])], 1)

def arclen(p):
    return np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])

def path_at(P, f):
    """폴리라인 P에서 길이 비율 f(0..1) 위치와 접선."""
    S = arclen(P); s = clamp(f) * S[-1]
    x = np.interp(s, S, P[:, 0]); y = np.interp(s, S, P[:, 1])
    i = int(np.clip(np.searchsorted(S, s), 1, len(S) - 1)); d = P[i] - P[i - 1]; d = d / (np.hypot(*d) + 1e-6)
    return np.array([x, y]), d

def sub_path(P, f0, f1):
    S = arclen(P); s0, s1 = clamp(f0) * S[-1], clamp(f1) * S[-1]
    if s1 - s0 < 1: return None
    ss = np.linspace(s0, s1, max(2, int((s1 - s0) / 4)))
    return np.stack([np.interp(ss, S, P[:, 0]), np.interp(ss, S, P[:, 1])], 1)

def vtube(cv, pts, rads, col, a=1.0, spec=0.5, rim=0.35, sss=0.25, shin=26):
    """점마다 반지름이 다른 관."""
    pts = np.asarray(pts, np.float32); rads = np.asarray(rads, np.float32)
    if len(pts) < 2: return
    rm = rads.max() + 2
    b = _box(cv, pts[:, 0].min() - rm, pts[:, 1].min() - rm, pts[:, 0].max() + rm, pts[:, 1].max() + rm)
    if not b: return
    x0, y0, x1, y1 = b; yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    best = np.full(xx.shape, 1e9, np.float32); bvx = np.zeros_like(xx); bvy = np.zeros_like(xx); brad = np.ones_like(xx)
    for i in range(len(pts) - 1):
        ax, ay = pts[i]; bx, by = pts[i + 1]; vx, vy = bx - ax, by - ay; ll = vx * vx + vy * vy + 1e-6
        tt = np.clip(((xx - ax) * vx + (yy - ay) * vy) / ll, 0, 1)
        qx, qy = ax + tt * vx - xx, ay + tt * vy - yy; d = np.hypot(qx, qy)
        rad = rads[i] + (rads[i + 1] - rads[i]) * tt; dn = d / np.maximum(rad, 0.3)
        sel = dn < best
        best = np.where(sel, dn, best); bvx = np.where(sel, -qx, bvx); bvy = np.where(sel, -qy, bvy); brad = np.where(sel, rad, brad)
    s_ = np.clip(best, 0, 1); dz = np.sqrt(np.clip(1 - s_ * s_, 0, 1)); nn = np.hypot(bvx, bvy) + 1e-6
    n = np.stack([bvx / nn * s_, bvy / nn * s_, dz], -1)
    m = np.clip((1 - best) * brad * 0.9, 0, 1)
    c = shade(n, np.asarray(col, np.float32), spec, shin, 0.3, rim, None, sss)
    m = (m * a)[..., None]; cv[y0:y1, x0:x1] = cv[y0:y1, x0:x1] * (1 - m) + c * m

# ---------- 아무 모양 광택 입체 ----------
def _box1(a, r, ax):
    if r < 1: return a
    n = a.shape[ax]; pad = [(0, 0)] * a.ndim; pad[ax] = (r + 1, r); p = np.pad(a, pad, mode='edge')
    c = np.cumsum(p, axis=ax, dtype=np.float32)
    hi = np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=ax); lo = np.take(c, np.arange(0, n), axis=ax)
    return (hi - lo) / (2 * r + 1)

def fblur(a, sigma):
    """실수 배열 가우시안 근사(상자 3번) — 8비트 계단 없는 매끈한 높이맵용."""
    r = max(1, int(round(sigma * 0.85)))
    for _ in range(3): a = _box1(_box1(a, r, 0), r, 1)
    return a

def gshape(cv, bbox, draw, col, soft=8, height=1.6, spec=0.5, rim=0.35, sss=0.25, a=1.0, shin=24, amb=0.32, rimcol=None, colfn=None, ret_mask=False, flat=0.0):
    """draw(d, P, s): PIL ImageDraw(L, 2배) 위에 흰색(255)으로 모양을 그림. P(x,y)→2배 로컬 좌표, s=2.
    흐린 마스크를 높이로 써서 법선을 만들고 광택 셰이딩 → 젤리·플라스틱·조직 같은 입체감."""
    pad = int(soft * 2 + 3)
    b = _box(cv, bbox[0] - pad, bbox[1] - pad, bbox[2] + pad, bbox[3] + pad)
    if not b: return None
    x0, y0, x1, y1 = b; w, h = x1 - x0, y1 - y0; ss = 2
    im = Image.new('L', (w * ss, h * ss), 0); d = ImageDraw.Draw(im)
    draw(d, lambda x, y: ((x - x0) * ss, (y - y0) * ss), ss)
    mi = im.resize((w, h), Image.BOX); m = f32(mi)
    if not m.any(): return None
    hh = fblur(m, max(1, soft))
    hh = np.sqrt(np.clip(hh, 0, 1)) * soft * height
    gy, gx = np.gradient(hh); n = np.stack([-gx, -gy, np.ones_like(hh) * (1 + flat * 4)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    if colfn is not None:
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32); cc = colfn(xx, yy)
    else: cc = np.asarray(col, np.float32)
    c = shade(n, cc, spec, shin, amb, rim, None if rimcol is None else np.asarray(rimcol, np.float32), sss)
    mm = (m * a)[..., None]; cv[y0:y1, x0:x1] = cv[y0:y1, x0:x1] * (1 - mm) + c * mm
    if ret_mask: return m, (x0, y0, x1, y1)
    return True

def g_ellipse(cv, x, y, rx, ry, col, **kw):
    def dr(d, P, s): d.ellipse([*P(x - rx, y - ry), *P(x + rx, y + ry)], fill=255)
    return gshape(cv, (x - rx, y - ry, x + rx, y + ry), dr, col, **kw)

def g_poly(cv, pts, col, **kw):
    pts = np.asarray(pts, float)
    def dr(d, P, s): d.polygon([P(*p) for p in pts], fill=255)
    return gshape(cv, (pts[:, 0].min(), pts[:, 1].min(), pts[:, 0].max(), pts[:, 1].max()), dr, col, **kw)

def g_rrect(cv, x0, y0, x1, y1, rad, col, **kw):
    def dr(d, P, s): d.rounded_rectangle([*P(x0, y0), *P(x1, y1)], rad * s, fill=255)
    return gshape(cv, (x0, y0, x1, y1), dr, col, **kw)

def shadow(cv, x, y, rx, ry, k=0.4, blur_r=8):
    ink = Ink(cv); ink.ellipse(x, y, rx, ry, (0, 0, 0), 1.0)
    r = ink.get(blur_r)
    if r is None: return
    c, a, (x0, y0, x1, y1) = r; cv[y0:y1, x0:x1] *= (1 - a * k)

def drop(cv, x, y, r, col=None, a=0.9, stretch=1.0, ang=0.0):
    """반짝이는 물방울(눈물): 아래 둥글고 위가 뾰족. ang=흐르는 방향(0=아래)."""
    col = C('#7fd8ff') if col is None else col
    ca, sa = math.cos(ang), math.sin(ang)
    pts = []
    for k in range(28):
        th = k / 28 * 2 * math.pi
        px = math.sin(th) * r; py = -math.cos(th) * r
        if py < 0: px *= (1 + py / r) ** 1.2 * 1.0 + 0.0; py *= 1.0 + 1.3 * stretch
        pts.append((x + px * ca - py * sa, y + px * sa + py * ca))
    g_poly(cv, pts, col, soft=max(2, r * 0.45), height=1.8, spec=0.95, rim=0.8, sss=0.5, a=a, shin=40, rimcol=C('#e8fbff'))
    glow_dot(cv, x - r * 0.35 * ca + r * 0.2 * sa, y - r * 0.1, max(1.0, r * 0.22), C('#ffffff'), 0.9 * a)

# ---------- 글자 ----------
def pop_tag(cv, text, x, y, u, t0=0.12, size=32, col=(1, 1, 1), box=None, fg=None):
    """이름표가 톡 튀어나옴(크기 28~34)."""
    p = clamp((u - t0) / 0.18)
    if p <= 0: return
    sc = bounce_in(p); s = int(size * sc)
    if s < 6: return
    if box is not None:
        ink = Ink(cv); f = ImageFont.truetype(FONT, s); tw = f.getlength(text)
        ink.rrect(x - tw / 2 - 14 * sc, y - s * 0.72, x + tw / 2 + 14 * sc, y + s * 0.72, 10 * sc, box, 0.95)
        ink.text(x, y + 1, text, s, fg or (1, 1, 1)); ink.over()
    else:
        ink = Ink(cv); ink.text(x, y, text, s, col, 1.0, stroke=4); ink.over()

def num_pill(cv, text, x, y, u, t0=0.1, size=40, bgc=(1, 0.86, 0.12), fg=(0.08, 0.05, 0.02), glow=True):
    """숫자 알약(대본 숫자 강조)."""
    p = clamp((u - t0) / 0.2)
    if p <= 0: return
    sc = bounce_in(p); s = max(6, int(size * sc)); f = ImageFont.truetype(FONT, s)
    tw = sum(ImageFont.truetype(DJV, int(s * 0.92)).getlength(ch) if ch == 'μ' else f.getlength(ch) for ch in text)
    if glow: glow_dot(cv, x, y, s * 1.2, np.asarray(bgc, np.float32) * 0.5, 0.5 * p)
    g_rrect(cv, x - tw / 2 - 18 * sc, y - s * 0.78, x + tw / 2 + 18 * sc, y + s * 0.78, s * 0.7, np.asarray(bgc, np.float32), soft=6, spec=0.6, rim=0.25)
    ink = Ink(cv); ink.text(x, y + 2, text, s, fg); ink.over()

# ---------- 귀여운 얼굴 ----------
SKIN = C('#ffcfae'); SKIN2 = C('#f6b293'); HAIR = C('#3b2620')
def face(cv, x, y, r, t, mood='happy', sq=1.0, tilt=0.0, blink=True, look=(0.0, 0.0), hair=True, cheek=0.6, a_mouth=0.0, eye_scale=1.0, nose=True):
    """반짝이는 둥근 캐릭터 머리. mood: happy, cry, sad, yawn, surprised, neutral, sleepy, wow, wince."""
    ca, sa = math.cos(tilt), math.sin(tilt)
    def P(dx, dy): return (x + (dx * ca - dy * sa) * r, y + (dx * sa + dy * ca) * r * sq)
    shadow(cv, x, y + r * sq * 1.06, r * 0.8, r * 0.12, 0.35, 6)
    # 귀
    for s_ in (-1, 1):
        ex, ey = P(s_ * 0.97, 0.08); g_ellipse(cv, ex, ey, r * 0.17, r * 0.22, SKIN2, soft=4, spec=0.4)
    g_ellipse(cv, x, y, r, r * sq, SKIN, soft=r * 0.35, height=1.4, spec=0.45, rim=0.45, rimcol=C('#ffe9dc'), sss=0.5)
    if hair:
        def dh(d, PP, s):
            pts = []
            for k in range(25):
                th = math.pi + k / 24 * math.pi; rr = 1.04
                pts.append(PP(*P(rr * math.cos(th), rr * math.sin(th) * 1.0 - 0.02)))
            pts += [PP(*P(0.78, -0.18)), PP(*P(0.45, -0.42)), PP(*P(0.1, -0.30)), PP(*P(-0.3, -0.44)), PP(*P(-0.72, -0.22)), PP(*P(-0.98, 0.05))]
            d.polygon(pts, fill=255)
        xs = [P(-1.1, -1.1)[0], P(1.1, 0.1)[0]]; ys = [P(0, -1.1)[1], P(0, 0.2)[1]]
        gshape(cv, (min(xs), min(ys), max(xs), max(ys)), dh, HAIR, soft=r * 0.15, spec=0.7, rim=0.3, shin=30)
    ink = Ink(cv)
    bl = blink and (t % 2.7) < 0.12 and mood not in ('cry', 'yawn', 'sleepy')
    ex_o = 0.36; ey_o = 0.08
    for s_ in (-1, 1):
        ex, ey = P(s_ * ex_o, ey_o); er = r * 0.17 * eye_scale
        if mood in ('happy',) :
            ink.arc(ex, ey + er * 0.4, er * 0.9, 200, 340, (0.15, 0.07, 0.07), max(2, r * 0.05))
        elif mood == 'cry':
            # 꽉 감은 눈 ><
            w = max(2, r * 0.05); k = er * 0.9
            ink.line([(ex - s_ * k, ey - k * 0.7), (ex + s_ * k * 0.4, ey), (ex - s_ * k, ey + k * 0.7)], (0.15, 0.07, 0.07), w)
        elif mood in ('sleepy', 'yawn'):
            ink.arc(ex, ey - er * 0.2, er * 0.8, 20, 160, (0.15, 0.07, 0.07), max(2, r * 0.05))
        elif bl:
            ink.line([(ex - er, ey), (ex + er, ey)], (0.15, 0.07, 0.07), max(2, r * 0.05))
        else:
            ry_ = er * (1.25 if mood in ('surprised', 'wow') else 1.1)
            ink.ellipse(ex, ey, er * 0.92, ry_, (0.1, 0.05, 0.06))
            ink.ellipse(ex + look[0] * er * 0.2 - er * 0.28, ey - ry_ * 0.38 + look[1] * er * 0.2, er * 0.34, er * 0.34, (1, 1, 1))
            ink.ellipse(ex + er * 0.3, ey + ry_ * 0.35, er * 0.14, er * 0.14, (1, 1, 1), 0.9)
        if mood in ('sad', 'cry', 'wince'):
            bx, by = P(s_ * ex_o, ey_o - 0.3)
            ink.line([(bx - s_ * er * 1.0, by - er * 0.1), (bx + s_ * er * 0.9, by - er * 0.55)], (0.25, 0.14, 0.12), max(2, r * 0.045))
    # 볼
    for s_ in (-1, 1):
        cx_, cy_ = P(s_ * 0.6, 0.36); ink.ellipse(cx_, cy_, r * 0.16, r * 0.09, (1, 0.45, 0.5), cheek * 0.6)
    ink.over()
    if nose:
        nx, ny = P(0, 0.3); g_ellipse(cv, nx, ny, r * 0.1, r * 0.075, C('#f7b898'), soft=max(2, r * 0.05), spec=0.55, rim=0.2)
    mo = Ink(cv); mx, my = P(0, 0.52)
    if mood == 'happy' or mood == 'wow':
        w = r * 0.2; hgt = r * (0.16 + 0.06 * a_mouth)
        mo.polygon([(mx - w, my)] + [(mx + w * math.cos(q), my + hgt * math.sin(q)) for q in np.linspace(0, math.pi, 14)], (0.5, 0.1, 0.14))
        mo.ellipse(mx, my + hgt * 0.62, w * 0.45, hgt * 0.3, (1, 0.5, 0.55))
    elif mood == 'cry':
        w = r * 0.24; hgt = r * (0.16 + 0.05 * math.sin(t * 18))
        mo.polygon([(mx + w * math.cos(q), my + hgt * 0.3 - hgt * math.sin(q) * 0.9) for q in np.linspace(0, math.pi, 14)] + [(mx - w * 0.7, my + hgt * 0.45), (mx + w * 0.7, my + hgt * 0.45)], (0.45, 0.08, 0.12))
    elif mood == 'yawn':
        o = 0.4 + 0.6 * a_mouth
        mo.ellipse(mx, my + r * 0.04, r * 0.15 * (0.7 + 0.3 * o), r * 0.22 * o + 2, (0.42, 0.07, 0.11))
        mo.ellipse(mx, my + r * 0.04 + r * 0.12 * o, r * 0.09, r * 0.06 * o + 1, (1, 0.5, 0.55))
    elif mood in ('surprised',):
        mo.ellipse(mx, my + r * 0.02, r * 0.09, r * 0.12, (0.45, 0.08, 0.12))
    elif mood in ('sad', 'wince'):
        mo.arc(mx, my + r * 0.16, r * 0.15, 205, 335, (0.4, 0.1, 0.12), max(2, r * 0.045))
    elif mood == 'sleepy':
        mo.ellipse(mx, my, r * 0.06, r * 0.05, (0.45, 0.1, 0.14))
    else:
        mo.arc(mx, my - r * 0.08, r * 0.14, 25, 155, (0.4, 0.1, 0.12), max(2, r * 0.045))
    mo.over()
    return P

def g_blobs(cv, pts, col, **kw):
    """둥근 덩어리 여러 개를 합친 매끈한 입체(샘·젤·구름). pts=[(x,y,r) 또는 (x,y,rx,ry)]."""
    if not pts: return None
    def dr(d, P, s):
        for p in pts:
            x, y, rx = p[0], p[1], p[2]; ry = p[3] if len(p) > 3 else rx
            d.ellipse([*P(x - rx, y - ry), *P(x + rx, y + ry)], fill=255)
    xs = [p[0] - p[2] for p in pts] + [p[0] + p[2] for p in pts]
    ys = [p[1] - (p[3] if len(p) > 3 else p[2]) for p in pts] + [p[1] + (p[3] if len(p) > 3 else p[2]) for p in pts]
    return gshape(cv, (min(xs), min(ys), max(xs), max(ys)), dr, col, **kw)

def chibi_body(cv, x, y, r, t, shirt=None, arm_l=(0.0, 0.0), arm_r=(0.0, 0.0)):
    """머리(x,y,r) 아래 작은 몸 + 두 팔. arm_*=(손 dx, dy) 반지름 단위 추가 이동."""
    shirt = C('#5fb8ff') if shirt is None else shirt
    bx, by = x, y + r * 1.12
    shadow(cv, bx, by + r * 0.62, r * 0.7, r * 0.1, 0.3, 6)
    g_blobs(cv, [(bx, by, r * 0.62, r * 0.55), (bx, by + r * 0.25, r * 0.55, r * 0.38)], shirt, soft=r * 0.18, spec=0.5, rim=0.4, sss=0.3)
    hands = []
    for s_, (dx, dy) in ((-1, arm_l), (1, arm_r)):
        sx, sy = bx + s_ * r * 0.5, by - r * 0.18
        hx, hy = bx + s_ * r * (0.85 + dx * s_), by + r * (0.25 + dy)
        tube(cv, bez((sx, sy), (sx + s_ * r * 0.3, sy + r * 0.05), (hx, hy), 10), r * 0.13, shirt * 0.92, spec=0.5)
        sphere(cv, hx, hy, r * 0.17, SKIN2, 1, 0.5, 0.4, C('#ffffff'), 0.3); hands.append((hx, hy))
    return hands
