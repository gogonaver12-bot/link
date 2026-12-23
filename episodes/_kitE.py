"""bs18~bs20 공용 그림 도구(kitE). bs01·bs02·bs03의 검증된 도우미를 복사 + 눈·뇌·사람·심장·콩팥·방광·귀여운 얼굴 등."""
import math, os, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from bsx import *
from bsx import _box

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

def ell(cv, x, y, rx, ry, col, a=1.0, ang=0.0, spec=0.5, rim=0.35, sss=0.2, shin=28, amb=0.3, rimcol=None):
    """돌아간 타원 3D 덩어리(손톱·지방·눈·구슬)."""
    R = max(rx, ry) + 1.5
    b = _box(cv, x - R, y - R, x + R, y + R)
    if not b or min(rx, ry) < 0.5: return
    x0, y0, x1, y1 = b; yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    c, s = math.cos(ang), math.sin(ang); dx, dy = xx - x, yy - y
    lu = (dx * c + dy * s) / rx; lv = (-dx * s + dy * c) / ry; d2 = lu * lu + lv * lv
    m = np.clip((1 - d2) * min(rx, ry) * 0.9, 0, 1)
    if not m.any(): return
    dz = np.sqrt(np.clip(1 - d2, 0, 1)); n = np.stack([lu * c - lv * s, lu * s + lv * c, dz], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-6
    col = shade(n, np.asarray(col, np.float32), spec, shin, amb, rim, None if rimcol is None else np.asarray(rimcol, np.float32), sss)
    m = (m * a)[..., None]; cv[y0:y1, x0:x1] = cv[y0:y1, x0:x1] * (1 - m) + col * m


def ring(cv, x, y, rx, ry, col, a=1.0, w=3):
    """물결 고리·외곽선."""
    b = _box(cv, x - rx - w - 2, y - ry - w - 2, x + rx + w + 2, y + ry + w + 2)
    if not b or a <= 0.01: return
    x0, y0, x1, y1 = b; im = Image.new('L', (x1 - x0, y1 - y0), 0)
    ImageDraw.Draw(im).ellipse([x - rx - x0, y - ry - y0, x + rx - x0, y + ry - y0], outline=255, width=max(1, int(w)))
    im = im.filter(ImageFilter.GaussianBlur(0.8))
    m = (np.asarray(im).astype(np.float32) / 255 * a)[..., None]
    cv[y0:y1, x0:x1] = cv[y0:y1, x0:x1] * (1 - m) + np.asarray(col, np.float32) * m


def add_glow_line(cv, pts, col, w=6, k=0.8, blur_r=4):
    """빛나는 선(신경 빛)."""
    pts = np.asarray(pts, np.float32)
    b = _box(cv, pts[:, 0].min() - 20, pts[:, 1].min() - 20, pts[:, 0].max() + 20, pts[:, 1].max() + 20)
    if not b: return
    x0, y0, x1, y1 = b; im = Image.new('L', (x1 - x0, y1 - y0), 0)
    ImageDraw.Draw(im).line([(float(p[0] - x0), float(p[1] - y0)) for p in pts], fill=255, width=int(w), joint='curve')
    g = np.asarray(im.filter(ImageFilter.GaussianBlur(blur_r))).astype(np.float32) / 255
    cv[y0:y1, x0:x1] += np.asarray(col, np.float32) * g[..., None] * k


def glossy_text(cv, text, x, y, size, col, a=1.0):
    """도톰한 3D 글자(물음표)."""
    f = ImageFont.truetype(FONT, int(size)); H, W = cv.shape[:2]
    w = int(f.getlength(text)) + 40; h = int(size * 1.5) + 40
    X0, Y0 = int(round(x - w / 2)), int(round(y - h / 2))
    x0, y0, x1, y1 = max(0, X0), max(0, Y0), min(W, X0 + w), min(H, Y0 + h)
    if x1 <= x0 or y1 <= y0: return
    im = Image.new('L', (w, h), 0); ImageDraw.Draw(im).text((w / 2, h / 2), text, font=f, fill=255, anchor='mm')
    m0 = np.asarray(im).astype(np.float32) / 255
    hgt = np.asarray(im.filter(ImageFilter.GaussianBlur(size * 0.06))).astype(np.float32) / 255
    gy, gx = np.gradient(hgt); n = np.stack([-gx * 9, -gy * 9, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    c = shade(n, np.asarray(col, np.float32), 0.8, 30, 0.35, 0.3)
    sh = np.asarray(im.filter(ImageFilter.GaussianBlur(8))).astype(np.float32) / 255
    sh = np.roll(np.roll(sh, 8, 0), 8, 1)
    sl = (slice(y0 - Y0, y1 - Y0), slice(x0 - X0, x1 - X0))
    cv[y0:y1, x0:x1] *= (1 - 0.45 * sh[sl] * a)[..., None]
    m = (m0[sl] * a)[..., None]; cv[y0:y1, x0:x1] = cv[y0:y1, x0:x1] * (1 - m) + c[sl] * m


def sparkle(cv, x, y, r, col, k=1.0):
    """반짝이 별(+ 모양 빛)."""
    glow_dot(cv, x, y, r * 0.35, col, k)
    b = _box(cv, x - r * 2, y - r * 2, x + r * 2, y + r * 2)
    if not b: return
    x0, y0, x1, y1 = b; yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dx, dy = np.abs(xx - x) / r, np.abs(yy - y) / r
    g = np.exp(-dy * dy * 60) * np.clip(1 - dx / 2, 0, 1) ** 2 + np.exp(-dx * dx * 60) * np.clip(1 - dy / 2, 0, 1) ** 2
    cv[y0:y1, x0:x1] += np.asarray(col, np.float32) * g[..., None] * k


def bokeh(cv, seed, n, t, col, k=0.12, rr=(10, 30)):
    R = np.random.default_rng(seed); H, W = cv.shape[:2]
    for i in range(n):
        x = R.uniform(0, W) + 12 * math.sin(t * 0.4 + i); y = R.uniform(0, H) + 8 * math.cos(t * 0.3 + i * 2)
        glow_dot(cv, x, y, R.uniform(*rr), col, k * R.uniform(0.5, 1.0))


def soft_blob(cv, pts, col, spec=0.5, rim=0.45, sss=0.35, a=1.0, soft=0.28):
    """매끈한 말랑 덩어리: 메타볼 모양 + 흐린 높이맵 법선(혹 없음)."""
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]; rm = max(p[2] for p in pts) * 2.2
    b = _box(cv, min(xs) - rm, min(ys) - rm, max(xs) + rm, max(ys) + rm)
    if not b: return
    x0, y0, x1, y1 = b; yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32); f = np.zeros_like(xx)
    for (px, py, r) in pts: f += r * r / ((xx - px) ** 2 + (yy - py) ** 2 + 1.0)
    m = np.clip((f - 1.0) * 6, 0, 1)
    rr = max(2, int(np.median([p[2] for p in pts]) * soft))
    h = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(rr))).astype(np.float32) / 255
    h = np.sqrt(np.clip(h, 0, 1)) * rr * 1.6
    gy, gx = np.gradient(h); n = np.stack([-gx, -gy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    c = shade(n, np.asarray(col, np.float32), spec, 24, 0.32, rim, None, sss)
    m = (m * a)[..., None]; cv[y0:y1, x0:x1] = cv[y0:y1, x0:x1] * (1 - m) + c * m

# ---------- 효과 도우미 ----------
def rings(cv, x, y, t, col, n=4, rate=0.9, r0=10, maxr=260, w=5, k=0.8, damp=1.6, sq=1.0):
    b = _box(cv, x - maxr - 3 * w, y - maxr * sq - 3 * w, x + maxr + 3 * w, y + maxr * sq + 3 * w)
    if not b: return
    x0, y0, x1, y1 = b; yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    d = np.hypot(xx - x, (yy - y) / sq); g = np.zeros_like(d)
    for i in range(n):
        ph = (t * rate + i / n) % 1.0; R = r0 + ph * (maxr - r0); amp = k * (1 - ph) ** damp * min(1, ph * 8)
        g += np.exp(-((d - R) / w) ** 2) * amp
    cv[y0:y1, x0:x1] += np.asarray(col, np.float32) * g[..., None]



# ====================================================================== kitE 새 도구
def grid(b):
    x0, y0, x1, y1 = b; return np.mgrid[y0:y1, x0:x1].astype(np.float32)


def hshade(cv, b, h, m, col, spec=0.55, rim=0.4, sss=0.25, a=1.0, shin=26, amb=0.32, nk=1.0):
    """높이맵 h(bbox 크기)와 마스크 m으로 반짝이는 3D 면 칠하기. col: (3,) 또는 (h,w,3)."""
    x0, y0, x1, y1 = b
    gy, gx = np.gradient(h); n = np.stack([-gx * nk, -gy * nk, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    c = shade(n, np.asarray(col, np.float32), spec, shin, amb, rim, None, sss)
    mm = (m * a)[..., None]; v = cv[y0:y1, x0:x1]; v[:] = v * (1 - mm) + c * mm
    return n


def capsules(cv, caps, col, k=6.0, spec=0.5, rim=0.4, sss=0.3, a=1.0, colfn=None, pad=4, ret=False, amb=0.32):
    """캡슐(선분+반지름) 여러 개를 매끈하게 이어 붙인 3D 덩어리(사람 몸·벌레·뼈 모양).
    caps: [(x0,y0,x1,y1,r0,r1)] 화면 픽셀. colfn(xx,yy)->(h,w,3) 주면 자리마다 색."""
    caps = [c for c in caps if max(c[4], c[5]) > 0.5]
    if not caps: return None
    X = [c[0] for c in caps] + [c[2] for c in caps]; Y = [c[1] for c in caps] + [c[3] for c in caps]; R = max(max(c[4], c[5]) for c in caps) + pad
    b = _box(cv, min(X) - R, min(Y) - R, max(X) + R, max(Y) + R)
    if not b: return None
    yy, xx = grid(b); acc = np.zeros_like(xx); racc = np.zeros_like(xx)
    for (ax, ay, bx, by, r0, r1) in caps:
        vx, vy = bx - ax, by - ay; ll = vx * vx + vy * vy + 1e-6
        tt = np.clip(((xx - ax) * vx + (yy - ay) * vy) / ll, 0, 1)
        d = np.hypot(ax + tt * vx - xx, ay + tt * vy - yy); r = r0 + (r1 - r0) * tt
        w = np.exp(-(d - r) / k); acc += w; racc += w * r
    sdf = -k * np.log(acc + 1e-12); Rl = racc / (acc + 1e-12)
    e = np.clip(-sdf, 0, None); e = np.minimum(e, Rl)
    h = np.sqrt(np.clip(Rl * Rl - (Rl - e) ** 2, 0, None))
    m = np.clip(-sdf * 0.9 + 0.5, 0, 1)
    cc = colfn(xx, yy) if colfn is not None else col
    hshade(cv, b, h, m, cc, spec, rim, sss, a, amb=amb)
    if ret: return b, m, h
    return b


def gtext(cv, text, x, y, size, col=(1, 1, 1), glow=None, gk=0.8, stroke=5, a=1.0, anchor='mm'):
    """굵은 글자 + 검은 테두리 + (선택) 빛 번짐. 숫자 카운터용."""
    f = ImageFont.truetype(FONT, int(size)); H, W = cv.shape[:2]
    w = int(f.getlength(text)) + 4 * stroke + 60; h = int(size * 1.6) + 60
    X0, Y0 = int(round(x - w / 2)), int(round(y - h / 2))
    x0, y0, x1, y1 = max(0, X0), max(0, Y0), min(W, X0 + w), min(H, Y0 + h)
    if x1 <= x0 or y1 <= y0: return
    im = Image.new('L', (w, h), 0); ImageDraw.Draw(im).text((w / 2, h / 2), text, font=f, fill=255, anchor='mm')
    st = Image.new('L', (w, h), 0); ImageDraw.Draw(st).text((w / 2, h / 2), text, font=f, fill=255, anchor='mm', stroke_width=stroke, stroke_fill=255)
    m0 = f32(im); ms = f32(st); sl = (slice(y0 - Y0, y1 - Y0), slice(x0 - X0, x1 - X0)); v = cv[y0:y1, x0:x1]
    if glow is not None:
        g = f32(im.filter(ImageFilter.GaussianBlur(size * 0.18)))
        v += np.asarray(glow, np.float32) * (g[sl] * gk * a)[..., None]
    v[:] = v * (1 - (ms[sl] * a * 0.92)[..., None])
    Yg = np.linspace(0, 1, h, dtype=np.float32)[:, None, None][sl[0]]
    cc = np.asarray(col, np.float32) * (1.08 - 0.22 * Yg)
    mm = (m0[sl] * a)[..., None]; v[:] = v * (1 - mm) + cc * mm


def zzz(cv, x, y, t, s=1.0, col=(0.85, 0.92, 1.0), a=1.0):
    for i in range(3):
        ph = (t * 0.55 + i / 3) % 1.0
        gtext(cv, 'Z', x + 40 * s * ph + 10 * math.sin(t * 2 + i), y - 90 * s * ph, (22 + 22 * ph) * s, col, glow=(0.4, 0.6, 1.0), gk=0.5, stroke=3,
              a=a * min(1, ph * 5) * min(1, (1 - ph) * 3))


def face(cv, x, y, s, t, mood='happy', blink=None, look=(0, 0), blush=0.5, sleepy=0.0, mouth_open=0.0):
    """귀여운 반짝 눈·볼터치·입(어떤 덩어리 위에도). s=눈 간격 기준 크기."""
    if blink is None: blink = 1.0 if (t % 2.6) > 0.13 else 0.1
    open_ = blink * (1 - sleepy * 0.85)
    for sg in (-1, 1):
        ex, ey = x + sg * s, y
        if open_ > 0.3:
            sphere(cv, ex, ey, s * 0.42, C('#ffffff'), 1, 0.6, 0.2, squash=open_)
            sphere(cv, ex + look[0] * s * 0.12, ey + look[1] * s * 0.1 + s * 0.04, s * 0.27 * min(1, open_ * 1.2), C('#1c1020'), 1, 0.9, 0.2, squash=min(1, open_ * 1.1))
            glow_dot(cv, ex - s * 0.08 + look[0] * s * 0.1, ey - s * 0.12, s * 0.08, C('#ffffff'), 1.0)
        else:   # 감은 눈(곡선)
            arc = bez((ex - s * 0.34, ey), (ex, ey + (s * 0.22 if mood != 'sleep' else s * 0.12)), (ex + s * 0.34, ey), 10)
            if mood == 'happy': arc = bez((ex - s * 0.34, ey + s * 0.06), (ex, ey - s * 0.22), (ex + s * 0.34, ey + s * 0.06), 10)
            tube(cv, arc, s * 0.07, C('#2a1420'), spec=0.3, rim=0)
        if sleepy > 0.2 and open_ > 0.3:   # 처진 눈꺼풀
            poly(cv, [(ex - s * 0.46, ey - s * 0.46), (ex + s * 0.46, ey - s * 0.46), (ex + s * 0.46, ey - s * 0.42 + s * 0.6 * sleepy * 0.9), (ex - s * 0.46, ey - s * 0.42 + s * 0.6 * sleepy * 0.9)],
                 (0, 0, 0), a=0.0)
        glow_dot(cv, x + sg * s * 1.55, y + s * 0.5, s * 0.25, C('#ff5a7e'), 0.45 * blush)
    if mouth_open > 0.05:
        ell(cv, x, y + s * 0.62, s * 0.22 * (0.7 + 0.3 * mouth_open), s * 0.26 * mouth_open, C('#7a1e2e'), 1, 0, 0.4, 0.2)
    else:
        if mood == 'happy': m = bez((x - s * 0.36, y + s * 0.48), (x, y + s * 0.85), (x + s * 0.36, y + s * 0.48), 12)
        elif mood == 'worry': m = bez((x - s * 0.3, y + s * 0.72), (x, y + s * 0.5), (x + s * 0.3, y + s * 0.72), 12)
        else: m = bez((x - s * 0.22, y + s * 0.62), (x, y + s * 0.7), (x + s * 0.22, y + s * 0.62), 10)
        tube(cv, m, s * 0.075, C('#5a1222'), spec=0.4, rim=0)


def sweat(cv, x, y, s, a=1.0):
    pts = [(x, y - s * 0.9, s * 0.25), (x, y - s * 0.4, s * 0.45), (x, y, s * 0.62)]
    soft_blob(cv, [(px, py, r) for px, py, r in pts], C('#9fd8ff'), spec=0.9, rim=0.7, sss=0.1, a=0.85 * a)
    glow_dot(cv, x - s * 0.2, y - s * 0.1, s * 0.12, C('#ffffff'), 0.8 * a)


# ---------------------------------------------------------------- 눈(앞모습, 사실풍 반짝 일러스트)
_LASH = {}
def eye_front(cv, x, y, w, close=0.0, t=0.0, look=(0.0, 0.0), iris=('#7fc3ea', '#1f5d93'), skin='#e9b39a', pupil=0.36, lashes=True, wet=1.0):
    a = w / 2; b = w * 0.33
    B = _box(cv, x - a * 1.08, y - b * 2.0, x + a * 1.08, y + b * 1.25)
    if not B: return
    x0, y0, x1, y1 = B; yy, xx = grid(B)
    dx = (xx - x) / a; base = np.clip(1 - dx * dx, 0, 1)
    up_open = y - b * base ** 0.72 * (1 + 0.1 * dx)
    lo = y + b * 0.52 * base ** 0.9 * (1 - 0.06 * dx)
    up = up_open * (1 - close) + (lo - 0.5) * close
    inside = (np.abs(dx) < 1)
    em = np.clip(yy - up, 0, 1) * np.clip(lo - yy, 0, 1) * inside
    yc = y + b * 0.25; Rb = a * 0.98
    sx, sy = (xx - x) / Rb, (yy - yc) / Rb; sz = np.sqrt(np.clip(1 - sx * sx - sy * sy, 0.02, 1))
    nb = np.stack([sx, sy, sz], -1)
    v = cv[y0:y1, x0:x1]
    # 흰자
    scl = C('#f6efe9') * (1 - 0.35 * np.clip(np.abs(dx) ** 3, 0, 1))[..., None] + C('#e7a7a0') * (0.35 * np.clip(np.abs(dx) ** 3, 0, 1))[..., None]
    col = shade(nb, scl * 1.06, 0.3, 30, 0.72, 0.12, None, 0.2)
    # 홍채
    ix = x + look[0] * a * 0.35; iy = y - b * 0.08 + look[1] * b * 0.25; ri = b * 0.98
    di = np.hypot(xx - ix, yy - iy) / ri; th = np.arctan2(yy - iy, xx - ix)
    fib = 0.5 + 0.5 * np.sin(th * 41 + 2.5 * np.sin(th * 7) + di * 3)
    fib2 = 0.5 + 0.5 * np.sin(th * 17 - di * 9)
    ci, co = C(iris[0]), C(iris[1])
    icol = ci[None, None] * (1 - np.clip(di, 0, 1) ** 1.3)[..., None] + co[None, None] * (np.clip(di, 0, 1) ** 1.3)[..., None]
    icol = icol * (0.72 + 0.22 * fib[..., None] + 0.1 * fib2[..., None])
    icol += C('#f2c46a')[None, None] * (np.exp(-((di - pupil - 0.12) / 0.07) ** 2) * 0.35)[..., None]     # 동공 둘레 금빛 고리
    icol *= (1 - 0.75 * np.clip((di - 0.84) / 0.16, 0, 1))[..., None]                                    # 테두리(윤부) 어둡게
    icol = shade(nb, icol, 0.0, 30, 0.6, 0.0, None, 0.0)
    pm = np.clip((pupil - di) * ri * 0.8, 0, 1)[..., None]
    icol = icol * (1 - pm) + C('#05070b') * pm
    im_ = np.clip((1 - di) * ri * 0.7, 0, 1)[..., None]
    col = col * (1 - im_) + icol * im_
    # 윗눈꺼풀 그림자 · 아래 눈물띠
    shd = 1 - 0.5 * np.exp(-np.clip(yy - up, 0, None) / (b * 0.28))
    col *= shd[..., None]
    col += C('#ffffff') * (np.exp(-((lo - yy - 1.5) / 1.6) ** 2) * 0.45 * wet)[..., None]
    # 각막 반사(창문 모양)
    hx, hy = ix - ri * 0.36, iy - ri * 0.38
    hm = np.clip(1 - np.maximum(np.abs(xx - hx) / (ri * 0.2), np.abs(yy - hy) / (ri * 0.15)), 0, 1)
    col += (np.clip(hm * 3, 0, 1) * 0.75 * wet)[..., None]
    col += (np.exp(-(((xx - ix - ri * 0.3) ** 2 + (yy - iy + ri * 0.45) ** 2) / (ri * 0.06) ** 2)) * 0.8 * wet)[..., None]
    mm = em[..., None]; v[:] = v * (1 - mm) + col * mm
    # 눈꺼풀 피부(감길 때 안구 위로 덮임)
    lid = np.clip(up - yy + 0.5, 0, 1) * np.clip(yy - (up_open - b * 0.9), 0, 1) * inside
    fe = np.clip((yy - (up_open - b * 0.9)) / (b * 0.6), 0, 1)
    sk = shade(nb, C(skin), 0.18, 16, 0.5, 0.2, None, 0.35)
    sk *= (1 - 0.35 * np.exp(-np.clip(up - yy, 0, None) / (b * 0.12)))[..., None]   # 속눈썹 선 어둡게
    lm = (lid * fe * np.clip(close * 3, 0, 1))[..., None]
    v[:] = v * (1 - lm) + sk * lm
    # 쌍꺼풀 주름
    cr = up_open - b * 0.42 * (1 - 0.6 * close) - b * 0.05
    v *= (1 - 0.22 * np.exp(-((yy - cr) / 2.2) ** 2) * inside * base ** 0.5)[..., None]
    # 속눈썹(2배 그리기)
    if lashes:
        ink = Ink(cv); n = 26
        for i in range(n):
            q = -0.92 + 1.84 * i / (n - 1); px = x + q * a
            bq = max(0.0, 1 - q * q)
            uo = y - b * bq ** 0.72 * (1 + 0.1 * q); lq = y + b * 0.52 * bq ** 0.9 * (1 - 0.06 * q)
            py = uo * (1 - close) + (lq - 0.5) * close
            L = b * (0.42 + 0.25 * bq) * (0.6 + 0.4 * bq)
            ang = (-math.pi / 2 + q * 0.95) * (1 - close) + (math.pi / 2 + q * 0.5) * close
            L *= 0.85 + 0.3 * ((i * 7) % 5) / 4
            ca, sa = math.cos(ang), math.sin(ang); px_, py_ = -sa, ca      # 옆 방향
            curl = (1 if q >= 0 else -1) * 0.35 * (1 - close) + 0.15 * q
            p1 = (px + L * 0.45 * ca, py + L * 0.45 * sa)
            p2 = (px + L * 0.8 * ca + curl * L * 0.25 * abs(px_), py + L * 0.8 * sa - (1 - close) * L * 0.18)
            p3 = (px + L * 0.95 * ca + curl * L * 0.55 * abs(px_), py + L * 0.85 * sa - (1 - close) * L * 0.45)
            lw = max(1.2, w * 0.0065)
            ink.line([(px, py), p1, p2], (0.07, 0.045, 0.04), lw, 0.95); ink.line([p2, p3], (0.07, 0.045, 0.04), lw * 0.6, 0.85)
        for i in range(14):      # 아래 속눈썹
            q = -0.8 + 1.6 * i / 13; bq = max(0.0, 1 - q * q); px = x + q * a; py = y + b * 0.52 * bq ** 0.9 * (1 - 0.06 * q) + 1
            L = b * 0.18 * (0.5 + bq); ang = math.pi / 2 + q * 0.6
            ink.line([(px, py), (px + L * math.cos(ang), py + L * math.sin(ang))], (0.15, 0.09, 0.08), max(1.0, w * 0.0035), 0.7)
        ink.over()


def eye_skin(cv, x, y, w, skin=('#f0c2a8', '#c98a72'), t=0.0, brows=True):
    """눈 둘레 피부 바탕(눈두덩·광대 볼륨)."""
    H, W = cv.shape[:2]
    bgx(cv, skin[0], skin[1], glow='#ffd9c4', glow_xy=(0.45, 0.25), glow_r=0.9)
    pts = [(x - w * 0.15, y - w * 0.42, w * 0.38), (x + w * 0.2, y - w * 0.4, w * 0.36), (x, y + w * 0.55, w * 0.45), (x - w * 0.55, y + w * 0.1, w * 0.3), (x + w * 0.6, y + w * 0.08, w * 0.3)]
    soft_blob(cv, pts, C(skin[0]) * 1.02, spec=0.18, rim=0.15, sss=0.4, a=0.55, soft=0.5)
    # 눈확 그늘
    B = _box(cv, x - w * 0.9, y - w * 0.6, x + w * 0.9, y + w * 0.5)
    if B:
        yy, xx = grid(B); d = np.hypot((xx - x) / (w * 0.62), (yy - y + w * 0.05) / (w * 0.34))
        cv[B[1]:B[3], B[0]:B[2]] *= (1 - 0.28 * np.exp(-((d - 1.0) / 0.35) ** 2))[..., None]
    if not brows: return
    # 눈썹(털 결)
    ink = Ink(cv); R = np.random.default_rng(3)
    for i in range(90):
        q = R.uniform(-0.95, 0.95); bx = x + q * w * 0.62; by = y - w * 0.62 + (q * q) * w * 0.08 - (1 - q * q) * w * 0.06 + R.normal(0, w * 0.018)
        L = w * R.uniform(0.05, 0.09); ang = -0.35 + q * 0.4 + R.normal(0, 0.08)
        ink.line([(bx, by), (bx + L * math.cos(ang), by + L * math.sin(ang))], (0.22, 0.13, 0.1), max(1.0, w * 0.006), 0.75)
    ink.over()


# ---------------------------------------------------------------- 눈(옆 단면): 안구 + 각막 + 눈꺼풀 와이퍼 + 눈물막
def eye_side(cv, cam, t, lid=0.0, film=1.0, dry=0.0, gland=0.0, fresh=None):
    """오른쪽(앞)을 보는 눈의 옆 단면. lid 0(열림)~1(감김). 월드 원점 = 안구 중심, 안구 반지름 120.
    fresh: 눈물막이 새로 발린 정도(0..1, 없으면 lid 위쪽만 고름)."""
    R = 120; cx, cy = cam.p(0, 0); CC = (52.0, 0.0); RC = 86.0
    tube(cv, [cam.p(-105, 8), cam.p(-190, 26), cam.p(-260, 22)], cam.s(24), C('#f0cf86'), spec=0.55, r1=cam.s(20))      # 시신경
    sphere(cv, cx, cy, cam.s(R), C('#f6f0ea'), 1, 0.55, 0.45, C('#bcdcff'), 0.2)                                              # 공막
    B = _box(cv, cx - cam.s(R), cy - cam.s(R), cx + cam.s(R), cy + cam.s(R))
    if B:   # 맥락막 비침(뒤쪽 붉은 띠)
        yy, xx = grid(B); d = np.hypot(xx - cx, yy - cy) / cam.s(R); ang = np.arctan2(yy - cy, xx - cx)
        rimband = np.exp(-((d - 0.9) / 0.06) ** 2) * (np.cos(ang) < 0.55)
        cv[B[1]:B[3], B[0]:B[2]] = cv[B[1]:B[3], B[0]:B[2]] * (1 - 0.25 * rimband[..., None]) + C('#d06a5a') * (0.25 * rimband[..., None])
    ell(cv, *cam.p(78, 0), cam.s(16), cam.s(44), C('#e6f6ff'), 0.6, 0, 0.95, 0.6, 0.1)                                          # 수정체
    for sg in (-1, 1): tube(cv, [cam.p(92, sg * 66), cam.p(95, sg * 24)], cam.s(4.5), C('#3f86c4'), spec=0.6)                # 홍채
    th = np.linspace(-0.95, 0.95, 36)
    cor = [cam.p(CC[0] + RC * math.cos(a_), CC[1] + RC * math.sin(a_)) for a_ in th]
    tube(cv, cor, cam.s(5), C('#dff4ff'), a=0.75, spec=1.0, rim=0.7)                                                          # 각막
    # 눈꺼풀 가장자리 각도(각막 둘레 원 위)
    e_up = -1.05 + 1.75 * lid; e_lo = 1.0
    # 눈물막
    for i in range(len(th) - 1):
        a0, a1 = th[i], th[i + 1]
        if a0 < e_up - 0.02 or a0 > e_lo: continue
        wiped = fresh if fresh is not None else (1.0 if a0 < e_up + 0.05 else 0.0)
        k = 1.0 if dry <= 0 else (1 - dry * (1 - wiped))
        thick = 3.2 + 2.6 * k
        p0 = cam.p(CC[0] + (RC + 7) * math.cos(a0), CC[1] + (RC + 7) * math.sin(a0)); p1 = cam.p(CC[0] + (RC + 7) * math.cos(a1), CC[1] + (RC + 7) * math.sin(a1))
        tube(cv, [p0, p1], cam.s(thick), C('#4fd2ff') * (0.75 + 0.35 * k), a=(0.55 + 0.35 * k) * film, spec=1.0, rim=0.6, sss=0.1)
        if k < 0.6 and i % 3 == 0: glow_dot(cv, *p0, cam.s(4), C('#ff9a5a'), 0.35 * (1 - k))
    # 위 눈꺼풀: 각막 둘레를 따라 내려오는 두꺼운 살 + 속눈썹
    RL = RC + 26
    arc = np.linspace(-2.05, e_up, 12)
    caps = []
    for i in range(len(arc) - 1):
        p0 = cam.p(CC[0] + RL * math.cos(arc[i]) - 6, CC[1] + RL * math.sin(arc[i])); p1 = cam.p(CC[0] + RL * math.cos(arc[i + 1]) - 6, CC[1] + RL * math.sin(arc[i + 1]))
        caps.append((*p0, *p1, cam.s(24), cam.s(22 if i < len(arc) - 2 else 17)))
    capsules(cv, caps, C('#eab39b'), k=cam.s(4), spec=0.35, rim=0.45, sss=0.45)
    ex, ey = cam.p(CC[0] + RL * math.cos(e_up) - 6, CC[1] + RL * math.sin(e_up))
    nx, ny = math.cos(e_up), math.sin(e_up); tx, ty = -ny, nx
    glow_dot(cv, ex - cam.s(nx * 16), ey - cam.s(ny * 16), cam.s(7), C('#ff6f70'), 0.35)          # 결막 안쪽 분홍
    ink = Ink(cv)
    for j in range(6):
        o = (j - 2.5) * 2.2; L = 40 + 4 * (j % 3)
        bx, by = ex + cam.s(tx * o * 0.6 + nx * 14), ey + cam.s(ty * o * 0.6 + ny * 14)
        ux, uy = nx * 0.8 + tx * 0.6, ny * 0.8 + ty * 0.6
        ink.line([(bx, by), (bx + cam.s(ux * L * 0.5), by + cam.s(uy * L * 0.5)), (bx + cam.s((ux - tx * 0.6) * L), by + cam.s((uy - ty * 0.6) * L))], (0.1, 0.06, 0.05), cam.s(2.4), 0.95)
    ink.over()
    # 아래 눈꺼풀
    arc = np.linspace(2.05, e_lo, 8); caps = []
    for i in range(len(arc) - 1):
        p0 = cam.p(CC[0] + RL * math.cos(arc[i]) - 6, CC[1] + RL * math.sin(arc[i])); p1 = cam.p(CC[0] + RL * math.cos(arc[i + 1]) - 6, CC[1] + RL * math.sin(arc[i + 1]))
        caps.append((*p0, *p1, cam.s(22), cam.s(20 if i < len(arc) - 2 else 16)))
    capsules(cv, caps, C('#e6aa92'), k=cam.s(4), spec=0.35, rim=0.45, sss=0.45)
    if gland > 0:   # 눈물샘(위 바깥 눈꺼풀 뒤)
        gx, gy = cam.p(-10, -150)
        soft_blob(cv, [(gx, gy, cam.s(20)), (gx + cam.s(24), gy + cam.s(6), cam.s(17)), (gx - cam.s(20), gy + cam.s(8), cam.s(15))], C('#ffd59a'), spec=0.7, rim=0.5, a=gland)
    return ex, ey, e_up


# ---------------------------------------------------------------- 뇌(옆모습, 반짝 일러스트)
_BRAINTEX = {}
def _chaikin(pts, it=3):
    p = np.asarray(pts, float)
    for _ in range(it):
        q = p[:-1] * 0.75 + p[1:] * 0.25; r = p[:-1] * 0.25 + p[1:] * 0.75
        p = np.vstack([np.stack([q, r], 1).reshape(-1, 2)])
    return p


def _gyri(sz, seed=2):
    """뇌 주름 결(0..1, 골=0) — 크기별 캐시."""
    key = (sz, seed)
    if key not in _BRAINTEX:
        n = vnoise((sz, sz), max(6, sz // 5), seed) * 0.7 + vnoise((sz, sz), max(4, sz // 10), seed + 1) * 0.3
        n2 = vnoise((sz, sz), max(3, sz // 14), seed + 5)
        xx = np.mgrid[0:sz, 0:sz][1].astype(np.float32) / sz
        f = np.sin(xx * 34 + n * 10 + n2 * 4)
        g = np.clip(np.abs(f) * 1.3, 0, 1) ** 0.7    # 0 근처가 골
        _BRAINTEX[key] = g.astype(np.float32)
    return _BRAINTEX[key]


def brain_side(cv, cam, t, col='#f2a3ad', dim=0.0, pulse=0.0, a=1.0):
    """왼쪽 옆에서 본 뇌(앞 = 화면 왼쪽): 대뇌 + 소뇌 + 뇌줄기. 월드 원점 대뇌 중심, 폭 약 340."""
    # 뇌줄기
    tube(cv, [cam.p(40, 40), cam.p(52, 105), cam.p(56, 150)], cam.s(26), C('#e5949e') * (1 - 0.3 * dim), a=a, spec=0.4, r1=cam.s(20))
    # 소뇌(가는 줄무늬)
    cbx, cby = cam.p(98, 66)
    ell(cv, cbx, cby, cam.s(62), cam.s(40), C('#e88d9a') * (1 - 0.3 * dim), a, -0.25, 0.5, 0.35, 0.3)
    B = _box(cv, cbx - cam.s(64), cby - cam.s(44), cbx + cam.s(64), cby + cam.s(44))
    if B:
        yy, xx = grid(B); du = ((xx - cbx) * math.cos(-0.25) + (yy - cby) * math.sin(-0.25)) / cam.s(62); dv = (-(xx - cbx) * math.sin(-0.25) + (yy - cby) * math.cos(-0.25)) / cam.s(40)
        m = (du * du + dv * dv < 0.95)
        stripes = 0.5 + 0.5 * np.sin(dv * 22 + du * 3)
        cv[B[1]:B[3], B[0]:B[2]] *= (1 - (0.18 * a) * m * (1 - stripes))[..., None]
    # 대뇌(옆모습 윤곽: 앞이마엽·위·뒤통수엽·관자엽, 관자엽 아래 홈)
    out = [(-150, 32), (-174, -20), (-155, -78), (-100, -122), (-20, -142), (65, -125), (132, -78), (165, -22), (152, 22), (112, 38), (70, 56),
           (10, 80), (-55, 88), (-98, 70), (-112, 44), (-128, 46)]
    sp = [cam.p(x, y) for x, y in _chaikin(out + [out[0]], 3)]
    xs = [p[0] for p in sp]; ys = [p[1] for p in sp]; pad = cam.s(30) * 2 + 4
    B = _box(cv, min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad)
    if not B: return
    yy, xx = grid(B)
    im = Image.new('L', ((B[2] - B[0]) * 2, (B[3] - B[1]) * 2), 0)
    ImageDraw.Draw(im).polygon([((x - B[0]) * 2, (y - B[1]) * 2) for x, y in sp], fill=255)
    m = f32(im.resize((B[2] - B[0], B[3] - B[1]), Image.BOX))
    rr = max(2, int(cam.s(30)))
    hb = f32(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(rr)))
    hb = np.sqrt(np.clip(hb, 0, 1)) * rr * 1.7
    # 주름: 월드 좌표 → 텍스처
    sz = 256; g = _gyri(sz)
    wx = cam.cx + (xx - cv.shape[1] / 2) / cam.z; wy = cam.cy + (yy - cv.shape[0] / 2) / cam.z
    ti = np.clip(((wy + 200) / 400 * (sz - 1)).astype(int), 0, sz - 1); tj = np.clip(((wx + 250) / 500 * (sz - 1)).astype(int), 0, sz - 1)
    gg = g[ti, tj]
    gg = f32(Image.fromarray((gg * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(max(0.6, cam.z * 0.9))))
    h = hb + gg * cam.s(11)
    base = C(col) * (1 - 0.35 * dim)
    colarr = base[None, None] * (0.62 + 0.38 * gg[..., None])
    hshade(cv, B, h, m * a, colarr, spec=0.42, rim=0.5, sss=0.35, nk=1.0)
    # 실비우스 고랑(옆 큰 골)
    sy = [cam.p(x_, y_) for x_, y_ in bez((-112, 44), (-40, 10), (70, -25), 14)]
    tube(cv, sy, cam.s(4.5), C('#8a3a48') * (1 - 0.3 * dim), a=0.7 * a, spec=0.1, rim=0)
    cs = [cam.p(x_, y_) for x_, y_ in bez((-5, -127), (-30, -60), (-20, 18), 14)]
    tube(cv, cs, cam.s(3.5), C('#8a3a48') * (1 - 0.3 * dim), a=0.55 * a, spec=0.1, rim=0)
    return B


def node(cv, x, y, r, col, k=1.0, t=0.0):
    glow_dot(cv, x, y, r * 2.2, col, 0.35 * k)
    sphere(cv, x, y, r, col, min(1, k * 1.2), 0.8, 0.5)
    glow_dot(cv, x - r * 0.3, y - r * 0.35, r * 0.25, C('#ffffff'), 0.7 * k)


def arc_link(cv, p, q, col, k=1.0, lift=60, t=0.0, w=4):
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 - lift)
    pts = bez(p, mid, q, 24)
    add_glow_line(cv, pts, col, w=w, k=0.9 * k, blur_r=3)
    if k > 0.2: pulse_along(cv, pts, (t * 0.8) % 1, col, r=5, n=2, spacing=0.5)


# ---------------------------------------------------------------- 사람 몸(앞모습 반짝 마네킹)
def body_caps(cam, ox=0.0, oy=0.0, sway=0.0, arms=0.0, knees=0.0):
    """월드: 키 약 520, 원점 = 배꼽. 캡슐 목록(화면)."""
    P = lambda x, y: cam.p(ox + x, oy + y); S = cam.s
    sh = 8 * sway
    caps = [
        (*P(0, -235 + sh * 0.3), *P(0, -235 + sh * 0.3), S(46), S(46)),           # 머리
        (*P(0, -195), *P(0, -165), S(16), S(18)),                                 # 목
        (*P(-46, -150), *P(46, -150), S(30), S(30)),                              # 어깨
        (*P(0, -140), *P(0, -20), S(52), S(46)),                                  # 몸통
        (*P(0, -10), *P(0, 30), S(48), S(52)),                                    # 골반
        (*P(-82, -145), *P(-100 - 20 * arms, -55), S(17), S(14)),                 # 위팔
        (*P(82, -145), *P(100 + 20 * arms, -55), S(17), S(14)),
        (*P(-100 - 20 * arms, -55), *P(-108 - 10 * arms, 30), S(14), S(11)),      # 아래팔
        (*P(100 + 20 * arms, -55), *P(108 + 10 * arms, 30), S(14), S(11)),
        (*P(-108 - 10 * arms, 34), *P(-110 - 10 * arms, 58), S(13), S(10)),       # 손
        (*P(108 + 10 * arms, 34), *P(110 + 10 * arms, 58), S(13), S(10)),
        (*P(-28, 40), *P(-34 + 10 * knees, 150), S(26), S(19)),                   # 넓적다리
        (*P(28, 40), *P(34 - 10 * knees, 150), S(26), S(19)),
        (*P(-34 + 10 * knees, 150), *P(-38, 255), S(18), S(13)),                  # 종아리
        (*P(-38, 260), *P(-50, 272), S(13), S(11)),                               # 발
        (*P(34 - 10 * knees, 150), *P(38, 255), S(18), S(13)),
        (*P(38, 260), *P(50, 272), S(13), S(11)),
    ]
    return caps


def heat_colfn(cam, cold, ox=0.0, oy=0.0, warm_core=1.0):
    """체온 지도: 몸 중심(가슴·배) 빨강~주황, 손발로 갈수록 cold만큼 파랑."""
    stops = np.array([C('#ff3b2a'), C('#ffa21f'), C('#ffe45a'), C('#58d38a'), C('#2f8bff'), C('#2a3bd6')])
    def fn(xx, yy):
        wx = (xx - cv_w2[0]) / cam.z + cam.cx - ox; wy = (yy - cv_w2[1]) / cam.z + cam.cy - oy
        ty = np.clip(wy, -240, 10); d = np.hypot(wx * 1.0, (wy - ty) * 0.8) / 150 + np.clip(np.abs(wy + 90) - 80, 0, None) / 600   # 몸통 축에서 거리
        v = np.clip(d * (0.35 + 1.25 * cold) - 0.12 * warm_core, 0, 0.999) * (len(stops) - 1)
        i0 = np.floor(v).astype(int); f = (v - i0)[..., None]
        return stops[i0] * (1 - f) + stops[np.minimum(i0 + 1, len(stops) - 1)] * f
    return fn
cv_w2 = (360.0, 275.0)


def mannequin(cv, cam, t, col='#cfe3f2', colfn=None, ox=0.0, oy=0.0, sway=0.0, arms=0.0, knees=0.0, a=1.0, spec=0.6):
    caps = body_caps(cam, ox, oy, sway, arms, knees)
    return capsules(cv, caps, C(col), k=cam.s(6), spec=spec, rim=0.55, sss=0.3, a=a, colfn=colfn, ret=True)


# ---------------------------------------------------------------- 심장(앞모습, 반짝)
def heart(cv, cam, x, y, s, t, beat=1.0, fill=0.0, a=1.0, glow=0.0):
    """월드 (x,y) 중심, s 크기(1 ≈ 폭 220). beat: 뛰는 세기. fill: 피가 더 참(부풂)."""
    ph = (t * 1.25) % 1.0; sq = 1 - beat * 0.06 * math.exp(-((ph - 0.15) / 0.08) ** 2) - beat * 0.03 * math.exp(-((ph - 0.45) / 0.1) ** 2)
    sw = (1 + 0.1 * fill) * sq
    P = lambda px, py: cam.p(x + px * s, y + py * s); S = lambda r: cam.s(r * s)
    # 큰 혈관(대동맥궁·대정맥·폐동맥)
    arch = bez((10, -40), (20, -190), (110, -150), 18, p3=(115, -60)) if False else None
    tube(cv, [P(-55, -40), P(-60, -140), P(-58, -190)], S(20 * (1 + 0.08 * fill)), C('#4b6fd8'), a=a, spec=0.6)                       # 위대정맥(파랑)
    aorta = [P(x_, y_) for x_, y_ in bez((0, -50), (-5, -200), (90, -175), 20, p3=(95, -40))]
    tube(cv, aorta, S(24 * (1 + 0.08 * fill)), C('#e2433f'), a=a, spec=0.7, rim=0.45)                                             # 대동맥궁
    for bx_ in (25, 50, 72):
        tube(cv, [P(bx_ - 5, -158 + abs(bx_ - 48) * 0.3), P(bx_ - 2, -225)], S(9), C('#e2433f'), a=a, spec=0.6)                       # 목으로 가는 가지
    tube(cv, [P(25, -40), P(60, -95), P(120, -100)], S(19), C('#5a83e6'), a=a, spec=0.6)                                           # 폐동맥(파랑)
    pts = [(-55, -15, 46), (-5, -25, 50), (45, -5, 50), (-35, 35, 46), (20, 40, 52), (55, 55, 40), (40, 95, 30), (60, 118, 16), (-5, 80, 36)]
    soft_blob(cv, [(*P(px * sw, py * sw), S(r * sw)) for px, py, r in pts], C('#d9483f'), spec=0.65, rim=0.5, sss=0.4, a=a)
    # 관상동맥(표면 혈관)
    cor = [P(x_ * sw, y_ * sw) for x_, y_ in bez((0, -25), (5, 60), (58, 120), 14)]
    tube(cv, cor, S(5), C('#ffb3a0'), a=0.75 * a, spec=0.6)
    cor2 = [P(x_ * sw, y_ * sw) for x_, y_ in bez((-30, -10), (-90, 30), (-60, 90), 14)]
    tube(cv, cor2, S(4), C('#ffb3a0'), a=0.6 * a, spec=0.6)
    if glow > 0: glow_dot(cv, *P(0, 40), S(110), C('#ff6a5a'), 0.35 * glow)


# ---------------------------------------------------------------- 콩팥·방광
def kidney(cv, cam, x, y, s, t, mirror=1, a=1.0, cut=0.0, flow=0.0, col='#b5413f'):
    """콩팥 하나(콩 모양, 오목한 쪽이 몸 가운데 = mirror 방향). cut>0 이면 잘라 본 속(겉질·속질 피라미드·깔때기)."""
    P = lambda px, py: cam.p(x + mirror * px * s, y + py * s); S = lambda r: cam.s(r * s)
    pts = [(-10, -70, 46), (-25, -20, 50), (-25, 30, 50), (-10, 75, 44), (10, -95, 30), (10, 95, 28)]
    soft_blob(cv, [(*P(px, py), S(r)) for px, py, r in pts], C(col), spec=0.7, rim=0.5, sss=0.35, a=a)
    # 오목한 곳(문) 쪽 그늘
    glow_dot(cv, *P(28, 0), S(26), C('#000000'), 0.0)
    if cut > 0:
        inner = [(-12, -55, 34), (-22, -15, 37), (-22, 25, 37), (-12, 62, 32)]
        soft_blob(cv, [(*P(px, py), S(r)) for px, py, r in inner], C('#e07a6a'), spec=0.3, rim=0.2, sss=0.5, a=cut * a)
        for k_ in range(6):      # 속질 피라미드
            an = -1.2 + 2.4 * k_ / 5; bx, by = -30 + 45 * math.cos(an) * -1, 75 * math.sin(an)
            tip = (8, by * 0.45)
            poly(cv, [P(bx - 6 * math.sin(an), by - 14 * math.cos(an)), P(bx + 6 * math.sin(an), by + 14 * math.cos(an)), P(*tip)], C('#b2403f'), a=0.8 * cut * a, blur_r=1)
        # 깔때기(신우) + 요관
        soft_blob(cv, [(*P(18, -10), S(14)), (*P(22, 10), S(15)), (*P(30, 25), S(10))], C('#f3dc9a'), spec=0.6, rim=0.4, a=cut * a)
    # 콩팥 동·정맥 + 요관
    tube(cv, [P(30, -18), P(90, -22)], S(9), C('#e2433f'), a=a, spec=0.6)
    tube(cv, [P(30, -2), P(90, 2)], S(10), C('#4b6fd8'), a=a, spec=0.6)
    ur = [P(x_, y_) for x_, y_ in bez((30, 20), (60, 90), (50, 260), 16)]
    tube(cv, ur, S(6), C('#f2d27a'), a=a, spec=0.7)
    if flow > 0:
        for j in range(4):
            u_ = (t * 0.7 * flow + j / 4) % 1
            pulse_along(cv, np.array(ur), u_, C('#fff3a0'), r=S(5), n=1)
    return ur


def bladder(cv, cam, x, y, s, t, level=0.4, a=1.0, wob=0.0, urge=0.0):
    """방광(반투명 풍선) + 안의 노란 소변 수위."""
    sw = 0.75 + 0.35 * level
    P = lambda px, py: cam.p(x + px * s, y + py * s); S = lambda r: cam.s(r * s)
    wb = 1 + wob * 0.04 * math.sin(t * 18)
    pts = [(0, 0, 70 * sw * wb), (-40 * sw, 15, 50 * sw), (40 * sw, 15, 50 * sw), (0, 50 * sw, 45), (0, -40 * sw, 45 * sw)]
    sp = [(*P(px, py), S(r)) for px, py, r in pts]
    # 뒤 벽
    soft_blob(cv, sp, C('#e9a5a0') * 0.7, spec=0.2, rim=0.3, sss=0.4, a=0.8 * a)
    # 소변(위가 평평한 수면)
    xs = [p[0] for p in sp]; ys = [p[1] for p in sp]; rm = max(p[2] for p in sp) * 2.2
    B = _box(cv, min(xs) - rm, min(ys) - rm, max(xs) + rm, max(ys) + rm)
    if B:
        yy, xx = grid(B); f = np.zeros_like(xx)
        for (px, py, r) in sp: f += r * r / ((xx - px) ** 2 + (yy - py) ** 2 + 1.0)
        m = np.clip((f - 1.25) * 6, 0, 1)
        top = (np.where(m > 0.5, yy, 1e9).min(), np.where(m > 0.5, yy, -1e9).max())
        lev_y = top[1] - (top[1] - top[0]) * level + 3 * math.sin(t * 3 + 0.0) * (1 + 3 * wob) * 0.6 + 4 * wob * np.sin(xx * 0.05 + t * 9) * 0.5
        lm = m * np.clip(yy - lev_y, 0, 1)
        ccol = C('#ffd84a') * (0.75 + 0.35 * ((yy - lev_y) / max(1, top[1] - top[0]))[..., None] * 0) + 0
        v = cv[B[1]:B[3], B[0]:B[2]]
        lmm = (lm * 0.85 * a)[..., None]; v[:] = v * (1 - lmm) + C('#f6c93a') * lmm
        v += C('#fff2a0') * (np.exp(-((yy - lev_y) / 2.0) ** 2) * m * 0.6 * a)[..., None]   # 수면 반짝
    # 앞 벽(반투명 광택)
    soft_blob(cv, sp, C('#ffc8c0'), spec=1.0, rim=0.8, sss=0.0, a=0.32 * a)
    tube(cv, [P(0, 58 * sw + 20), P(0, 58 * sw + 70)], S(10), C('#e9a5a0'), a=a, spec=0.5)   # 요도 시작(짧게)
    if urge > 0:
        rings(cv, *P(0, 0), t, C('#ffd24a'), n=3, rate=1.2, r0=S(80 * sw), maxr=S(150), w=4, k=0.7 * urge)


# ---------------------------------------------------------------- 연구 종이
def paper(cv, cam, x, y, w, h, ang, t, bars, a=1.0, bar_cols=('#e06a4a', '#4a8ae0')):
    cs, sn = math.cos(ang), math.sin(ang)
    P = lambda px, py: cam.p(x + px * cs - py * sn, y + px * sn + py * cs)
    poly(cv, [P(-w / 2 + 14, -h / 2 + 18), P(w / 2 + 14, -h / 2 + 18), P(w / 2 + 14, h / 2 + 18), P(-w / 2 + 14, h / 2 + 18)], (0, 0, 0), a=0.45 * a, blur_r=10)
    poly(cv, [P(-w / 2, -h / 2), P(w / 2, -h / 2), P(w / 2, h / 2), P(-w / 2, h / 2)], C('#f4f1ea'), a=a)
    poly(cv, [P(-w / 2, -h / 2), P(w / 2, -h / 2), P(w / 2, -h / 2 + 10), P(-w / 2, -h / 2 + 10)], C('#ffffff'), a=0.6 * a)
    for i in range(4):
        ww = w * (0.75 if i else 0.55)
        tube(cv, [P(-w / 2 + 22, -h / 2 + 34 + i * 20), P(-w / 2 + 22 + ww, -h / 2 + 34 + i * 20)], cam.s(4), C('#9aa3ad'), a=a, spec=0.0, rim=0.0)
    base_y = h / 2 - 30; nb = len(bars)
    for j, val in enumerate(bars):
        bx = (j - (nb - 1) / 2) * 70; bh = val * (h * 0.42); col = bar_cols[j % len(bar_cols)]
        poly(cv, [P(bx - 22, base_y), P(bx + 22, base_y), P(bx + 22, base_y - bh), P(bx - 22, base_y - bh)], C(col), a=a)
        poly(cv, [P(bx - 22, base_y - bh), P(bx - 10, base_y - bh), P(bx - 10, base_y), P(bx - 22, base_y)], (1, 1, 1), a=0.18 * a)
    tube(cv, [P(-w / 2 + 25, base_y), P(w / 2 - 25, base_y)], cam.s(2), C('#555b63'), a=a, spec=0, rim=0)


def magnifier(cv, px, py, R):
    region = _box(cv, px - R, py - R, px + R, py + R)
    if region:
        x0, y0, x1, y1 = region; yy, xx = grid(region)
        d = np.hypot(xx - px, yy - py) / R; m = np.clip((1 - d) * R * 0.5, 0, 1)
        sx = np.clip((px + (xx - px) * 0.7).astype(int), 0, cv.shape[1] - 1); sy = np.clip((py + (yy - py) * 0.7).astype(int), 0, cv.shape[0] - 1)
        mag = cv[sy, sx] * 1.05 + 0.04
        cv[y0:y1, x0:x1] = cv[y0:y1, x0:x1] * (1 - m[..., None]) + mag * m[..., None]
    ring(cv, px, py, R, R, C('#d8dde4'), 1.0, R * 0.14)
    hx, hy = px + R * 0.72, py + R * 0.72
    tube(cv, [(hx, hy), (hx + R * 1.1, hy + R * 1.1)], R * 0.18, C('#3a2a22'), spec=0.5)
    glow_dot(cv, px - R * 0.45, py - R * 0.45, R * 0.12, C('#ffffff'), 0.6)


def research_scene(cv, c, tint='#3a4f6a', bars=((0.95, 0.4), (0.45, 0.9)), cols=(('#e06a4a', '#4a8ae0'), ('#e06a4a', '#4a8ae0')), deco=None):
    u, t = c.u, c.t
    bgx(cv, '#14202e', '#05080d', glow=tint, glow_xy=(0.5, 0.4), glow_r=0.8)
    bokeh(cv, 71, 8, c.T, C('#a0c8ff'), 0.07)
    cam = cam_push(cv, u, 0.92, 1.1, cx=(-10, 10), cy=(-10, -25), rot=(-0.02, 0.02))
    g = eout(min(1, u * 2.2))
    paper(cv, cam, -150, -10 + 6 * math.sin(t * 1.5), 230, 300, -0.07, t, tuple(v * g for v in bars[0]), bar_cols=cols[0])
    paper(cv, cam, 150, -10 + 6 * math.sin(t * 1.5 + 1.5), 230, 300, 0.07, t, tuple(v * g for v in bars[1]), bar_cols=cols[1])
    if deco: deco(cv, cam, t, g)
    mx = 160 * math.sin(t * 2.4); my = 40 + 20 * math.cos(t * 2.4)
    px, py = cam.p(mx, my); magnifier(cv, px, py, cam.s(62))
    for i, (qx, qy) in enumerate(((-260, -190), (250, -200), (0, -230))):
        bob = 8 * math.sin(t * 3 + i * 2)
        glossy_text(cv, '?', *cam.p(qx, qy + bob), cam.s(64), C('#ffd24a'), a=min(1, max(0, u * 3 - i * 0.4)))
    label(cv, '연구 중' + '.' * (1 + int(t * 3) % 3), *cam.p(0, 205), size=34, box=(0.2, 0.3, 0.45))
    bloom(cv, 0.8, 9, 0.45); fin(cv, c.rng)


# ---------------------------------------------------------------- 시계·눈금판
def dial(cv, x, y, r, t, face_col='#f2f8ff', rim_col='#2a6b84', ticks=12):
    sphere(cv, x, y, r * 1.1, C(rim_col), 1, 0.85, 0.55, C('#6fd6ff'), 0.1)
    B = _box(cv, x - r, y - r, x + r, y + r)
    if not B: return None
    yy, xx = grid(B); dx, dy = (xx - x) / r, (yy - y) / r; d = np.hypot(dx, dy)
    m = np.clip((0.93 - d) * r * 0.8, 0, 1)[..., None]
    face = C(face_col) * (1 - 0.22 * np.clip(dy + 0.3, 0, 1))[..., None]
    reg = cv[B[1]:B[3], B[0]:B[2]]; reg[:] = reg * (1 - m) + face * m
    ang = (np.arctan2(dx, -dy) / (2 * np.pi)) % 1.0
    ink = Ink(cv)
    for i in range(ticks):
        a = i / ticks * 2 * math.pi; L = 0.14 if i % (ticks // 4 if ticks >= 4 else 1) == 0 else 0.07
        ink.line([(x + math.sin(a) * r * 0.86, y - math.cos(a) * r * 0.86), (x + math.sin(a) * r * (0.86 - L), y - math.cos(a) * r * (0.86 - L))], (0.12, 0.2, 0.28), max(2, r * 0.03))
    ink.over()
    return B, ang, d


def sector(cv, B, ang, d, f0, f1, col, k=0.5, r0=0.0, r1=0.86):
    if B is None: return
    if f1 < f0: return
    sel = (((ang - f0) % 1.0) <= (f1 - f0)) & (d < r1) & (d >= r0)
    reg = cv[B[1]:B[3], B[0]:B[2]]; m = (sel * k).astype(np.float32)[..., None]
    reg[:] = reg * (1 - m) + C(col) * m


def hand(cv, x, y, r, frac, col='#203448', w=0.045, L=0.74):
    a = frac * 2 * math.pi
    tube(cv, [(x, y), (x + math.sin(a) * r * L, y - math.cos(a) * r * L)], r * w, C(col), spec=0.7, r1=r * w * 0.55)


def snow(cv, t, seed=5, n=40, a=0.8, wind=60, area=None, big=6):
    H, W = cv.shape[:2]; R = np.random.default_rng(seed); x0, y0, x1, y1 = area or (0, 0, W, H)
    ink = Ink(cv)
    for i in range(n):
        sp = R.uniform(40, 110); z = R.uniform(0.4, 1.0)
        x = x0 + (R.uniform(0, x1 - x0) + wind * t * z + 14 * math.sin(t * 1.5 + i)) % (x1 - x0)
        y = y0 + (R.uniform(0, y1 - y0) + sp * t * z) % (y1 - y0)
        if i < big: snowflake(ink, x, y, 9 + 8 * z, t * 0.8 + i, (0.9, 0.96, 1.0), a * z, 1.6)
        else: ink.ellipse(x, y, 1.5 + 2.5 * z, 1.5 + 2.5 * z, (0.92, 0.97, 1.0), a * z * 0.8)
    ink.add(0.6, 0.6); ink.over()


def wind_streaks(cv, t, seed=9, n=10, col=(0.75, 0.88, 1.0), a=0.35, speed=520):
    H, W = cv.shape[:2]; R = np.random.default_rng(seed); ink = Ink(cv)
    for i in range(n):
        y = R.uniform(20, H - 20); L = R.uniform(80, 200); x = (R.uniform(0, W + 400) + speed * t) % (W + 400) - 200
        pts = [(x - L + j * L / 8, y + 8 * math.sin((x - L + j * L / 8) * 0.02 + i)) for j in range(9)]
        ink.line(pts, col, 2.2, a)
    ink.add(1.2, 1.0)


def bar3d(cv, x, y_base, w, h, col, a=1.0):
    """세운 3D 기둥(둥근 캡슐 막대)."""
    if h < 2: return
    capsules(cv, [(x, y_base - w / 2, x, y_base - h + w / 2, w / 2, w / 2)], C(col), k=2, spec=0.7, rim=0.5, sss=0.2, a=a)


# ---------------------------------------------------------------- 깜빡임 시간 곡선
def blink_curve(tt, close_t=0.075, hold=0.03, open_t=0.16):
    if tt < 0: return 0.0
    if tt < close_t: return ease(tt / close_t)
    if tt < close_t + hold: return 1.0
    return 1 - ease((tt - close_t - hold) / open_t)


def blink_at(t, period, phase=0.0, **kw):
    return blink_curve((t + phase) % period, **kw)


def eye_icon(cv, x, y, s, close, iris=('#7fc3ea', '#1f5d93'), skin='#efbfa5', disc=True):
    """작은 눈 아이콘(피부 원판 + 눈)."""
    if disc: sphere(cv, x, y + s * 0.05, s * 0.62, C(skin), 1, 0.35, 0.35, None, 0.4)
    eye_front(cv, x, y, s, close=close, iris=iris, skin=skin, lashes=False)
