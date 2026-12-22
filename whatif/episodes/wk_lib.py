"""Shared drawing helpers for What If #3-#9 (own module; does not change the shared engine).
All drawing works on the 180x320 art image. Text helpers work on the 270x480 text layer (x1.5)."""
import math, numpy as np
from PIL import Image, ImageDraw
from whatif_core import *
from whatif_core import W, H, THR, XX, YY, c, ramp, put, rect, ease, eob

# ---------- colour / fills ----------
def mix(a, b, u):
    u = max(0.0, min(1.0, u)); return np.array(a, float) * (1 - u) + np.array(b, float) * u

def vgrad(img, y0, y1, top, bot, steps=None):
    """Smooth vertical gradient (row by row, no dither). steps quantises into flat bands (pixel-art banding)."""
    y0, y1 = int(max(0, y0)), int(min(H, y1))
    for y in range(y0, y1):
        u = (y - y0) / max(1, y1 - y0 - 1)
        if steps: u = math.floor(u * steps) / max(1, steps - 1)
        img[y] = mix(top, bot, u)

def poly_mask(pts, w=W, h=H):
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).polygon([(float(x), float(y)) for x, y in pts], fill=255)
    return np.array(m) > 0

def ellipse_mask(cx, cy, rx, ry):
    return ((XX + 0.5 - cx) / max(0.5, rx)) ** 2 + ((YY + 0.5 - cy) / max(0.5, ry)) ** 2 <= 1.0

def outline(img, mask, col, inner=False):
    """1px outline around a mask (outside by default)."""
    m = mask
    n = np.zeros_like(m)
    n[1:] |= m[:-1]; n[:-1] |= m[1:]; n[:, 1:] |= m[:, :-1]; n[:, :-1] |= m[:, 1:]
    edge = (m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))) if inner else (n & ~m)
    img[edge] = col
    return edge

def fill(img, mask, col):
    img[mask] = col

def shade_fill(img, mask, rmp, lx=-0.6, ly=-0.6, cx=None, cy=None, r=None):
    """Fill a mask with a 3-5 tone ramp lit from the upper-left (flat bands, no dither)."""
    ys, xs = np.nonzero(mask)
    if len(xs) == 0: return
    cx = xs.mean() if cx is None else cx; cy = ys.mean() if cy is None else cy
    r = max(np.ptp(xs), np.ptp(ys), 2) / 2 if r is None else r
    v = 0.55 - ((xs - cx) * lx + (ys - cy) * ly) / r * -0.5
    k = np.clip((v * len(rmp)).astype(int), 0, len(rmp) - 1)
    img[ys, xs] = rmp[k]

def ball(img, cx, cy, R, rmp, light=(-0.6, -0.55), rim=None, outline_col=None):
    """Banded pixel-art sphere (no dither): crisp tone bands + optional outline."""
    m = ellipse_mask(cx, cy, R, R)
    if not m.any(): return m
    X = (XX + 0.5 - cx) / R; Y = (YY + 0.5 - cy) / R
    Z = np.sqrt(np.clip(1 - X * X - Y * Y, 0, 1))
    sh = np.clip(X * light[0] + Y * light[1] + Z * 0.7, 0, 1.2)
    k = np.clip((sh * (len(rmp) - 0.01) / 1.15).astype(int), 0, len(rmp) - 1)
    img[m] = rmp[k[m]]
    if rim is not None:
        e = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
        img[e] = rim
    if outline_col is not None: outline(img, m, outline_col)
    return m

def rings_glow(img, cx, cy, r0, col, n=3, step=3, strength=0.35):
    """Stepped halo rings (pixel-art glow, no dither)."""
    D = np.hypot(XX + 0.5 - cx, YY + 0.5 - cy)
    for i in range(n, 0, -1):
        m = (D < r0 + i * step) & (D >= r0 + (i - 1) * step)
        a = strength * (1 - (i - 1) / n)
        img[m] = img[m] * (1 - a) + np.array(col, float) * a

def darken(img, a, mask=None):
    if mask is None: img[:] = img * (1 - a)
    else: img[mask] = img[mask] * (1 - a)

def line(img, x0, y0, x1, y1, col, w=1):
    n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    for i in range(n):
        u = i / max(1, n - 1); x = x0 + (x1 - x0) * u; y = y0 + (y1 - y0) * u
        for a in range(w):
            for b in range(w): put(img, x + a, y + b, col)

def dline(img, x0, y0, x1, y1, col, on=2, off=2, ph=0):
    n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    for i in range(n):
        if (i + ph) % (on + off) < on:
            u = i / max(1, n - 1); put(img, x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, col)

def circle(img, cx, cy, r, col, dash=0, ph=0.0, sy=1.0):
    n = max(12, int(2 * math.pi * r))
    for i in range(n):
        if dash and (i // dash) % 2: continue
        a = i / n * 2 * math.pi + ph
        put(img, cx + r * math.cos(a), cy + r * math.sin(a) * sy, col)

def blk(img, x, y, s, col):
    """s x s block (a 'big pixel')."""
    rect(img, x, y, x + s, y + s, col)

def sprite(img, rows, pal, x, y, s=1, flip=False, alpha=1.0):
    """Draw string pixel-art. rows: list of strings, '.' = clear. pal: char->rgb."""
    hgt = len(rows); wid = max(len(r) for r in rows)
    for j, r in enumerate(rows):
        for i, ch in enumerate(r):
            if ch == '.' or ch == ' ': continue
            ii = (wid - 1 - i) if flip else i
            col = pal[ch]
            for a in range(s):
                for b in range(s):
                    px, py = int(x + ii * s + a), int(y + j * s + b)
                    if 0 <= px < W and 0 <= py < H:
                        img[py, px] = col if alpha >= 1 else img[py, px] * (1 - alpha) + np.array(col) * alpha

def stars(img, t, seed=3, n=110, y1=H, drift=0.0, bright=1.0):
    r = np.random.default_rng(seed)
    for _ in range(n):
        x, y, b, ph = r.random() * W, r.random() * y1, r.random(), r.random() * 6.28
        xx = int((x - t * drift * (0.3 + b)) % W)
        tw = (0.55 + 0.45 * math.sin(t * 3 + ph)) * b * bright
        if tw > 0.55: img[int(y), xx] = c('ffffff')
        elif tw > 0.3: img[int(y), xx] = c('8a8ad0')
        elif tw > 0.12: img[int(y), xx] = c('34345e')

def particles(img, seed, n, t, x0, y0, vx, vy, spread, life, cols, g=0.0, size=1):
    """Looping particle fountain."""
    r = np.random.default_rng(seed)
    for k in range(n):
        ph = r.random() * life; a = (t + ph) % life
        dx = (r.random() - 0.5) * spread
        vxx = vx + (r.random() - 0.5) * spread * 0.6; vyy = vy * (0.6 + 0.8 * r.random())
        x = x0 + dx + vxx * a; y = y0 + vyy * a + 0.5 * g * a * a
        col = cols[min(len(cols) - 1, int(a / life * len(cols)))]
        blk(img, int(x), int(y), size, col)

def counter_str(v, unit=''):
    return f'{int(round(v)):,}{unit}'

def tclock(sec):
    m, s = divmod(int(round(sec)), 60); return f'{m}:{s:02d}'

# layer coords from art coords
def LY(y): return y * 1.5
def LX(x): return x * 1.5

def label(ctx, s, x, y, col=WHITE, scale=1):
    """Text centred on art-coordinate x, top at art y (clamped inside the layer)."""
    from PIL import ImageDraw as _D
    w = _D.Draw(ctx.lay).textlength(s, font=UNI) * scale + (4 if scale > 1 else 0)
    lx = min(max(3, LX(x) - w / 2), 267 - w)
    ctx.text(s, LY(y), col, scale, center=False, x=lx)

def shake(ctx, amp):
    if amp <= 0: return
    dx = int(round(math.sin(ctx.t * 71) * amp)); dy = int(round(math.cos(ctx.t * 53) * amp))
    ctx.img[:] = np.roll(np.roll(ctx.img, dx, 1), dy, 0)

def pop(u, t0, d=0.18):
    """0->1 overshoot pop at local time t0."""
    a = (u - t0) / d
    if a <= 0: return 0.0
    if a >= 1.6: return 1.0
    return 1 + 0.25 * math.sin(min(a, 1.6) * math.pi / 1.6) if a > 1 else eob(a)

PERSON = ["..HH..", ".HSSH.", ".HSSH.", "..SS..", ".RRRR.", "RRRRRR", "SRRRRS", "S.RR.S", "..BB..", ".B..B.", ".B..B.", "KK..KK"]
PERSON_PAL = {'H': c('3a2214'), 'S': c('f2c8a0'), 'R': c('e83a3a'), 'B': c('2a4a9a'), 'K': c('14141c')}
def person(img, x, y, s=1, flip=False, upside=False, shirt=None):
    """6x12 pixel person, (x, y) = feet centre."""
    pal = dict(PERSON_PAL)
    if shirt is not None: pal['R'] = shirt
    rows = PERSON[::-1] if upside else PERSON
    sprite(img, rows, pal, x - 3 * s, (y - 12 * s) if not upside else y, s, flip)

def clouds(img, t, items=((30, 60, 1.0), (120, 96, 0.8), (70, 150, 0.6)), speed=6):
    for i, (cx0, cy0, s) in enumerate(items):
        x = (cx0 + t * speed * s) % (W + 40) - 20
        for (dx, dy, r) in ((0, 0, 7), (8, -3, 9), (17, 0, 7), (8, 3, 6)):
            m = ellipse_mask(x + dx * s, cy0 + dy * s, r * s, r * s * 0.7); img[m] = c('ffffff')
        m2 = ellipse_mask(x + 8 * s, cy0 + 4 * s, 14 * s, 3 * s); img[m2] = c('d8e8f8')
