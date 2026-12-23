"""bs12~bs14 공용 그림 도구(_kitC): 말랑 광택 도형, 사람 인형, 다리, 머리 옆모습, 심장, 뇌, 계기, 귀여운 얼굴.
bsx.py 위에 얹어 쓰는 도우미. 모두 cv(720x550 float)에 직접 그린다.
"""
import math, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from bsx import *
from bsx import _box, FONT

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def sstep(a, b, x): return ease((x - a) / (b - a))
def mixc(a, b, t): return np.asarray(a, np.float32) * (1 - t) + np.asarray(b, np.float32) * t
def u8(a): return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
def f32(im): return np.asarray(im).astype(np.float32) / 255
def overshoot(x, k=1.70158):
    x = clamp(x); x -= 1; return x * x * ((k + 1) * x + k) + 1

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


def _box1(a, w, ax):
    if w <= 1: return a
    p = w // 2; pad = [(0, 0)] * a.ndim; pad[ax] = (p + 1, w - p)
    c = np.cumsum(np.pad(a, pad, mode='edge'), axis=ax, dtype=np.float32)
    n = a.shape[ax]; hi = np.take(c, np.arange(w, w + n), axis=ax); lo = np.take(c, np.arange(0, n), axis=ax)
    return (hi - lo) / w

def fblur(a, r):
    """실수 배열 가우시안 근사 흐림(상자 흐림 3번)."""
    if r <= 0.3: return a
    w = max(1, int(round(math.sqrt(4 * r * r + 1))))
    for _ in range(3):
        a = _box1(a, w, 0); a = _box1(a, w, 1)
    return a

def handheld(t, k=1.0, seed=0):
    """살짝 손에 든 카메라 흔들림(월드 단위)."""
    return (k * (2.2 * math.sin(t * 1.7 + seed) + 1.1 * math.sin(t * 3.9 + seed * 2)),
            k * (1.8 * math.sin(t * 2.3 + seed * 3) + 0.9 * math.sin(t * 4.7 + seed)))

# ---------------------------------------------------------------- 광택 도형
def vtube(cv, pts, rads, col, a=1.0, spec=0.5, rim=0.35, sss=0.25, cols=None):
    """점마다 반지름이 다른 관(이음매 없이)."""
    pts = np.asarray(pts, np.float32); rads = np.broadcast_to(np.asarray(rads, np.float32), (len(pts),)).copy()
    rm = rads.max() + 2
    b = _box(cv, pts[:, 0].min() - rm, pts[:, 1].min() - rm, pts[:, 0].max() + rm, pts[:, 1].max() + rm)
    if not b or rads.max() < 0.5: return
    x0, y0, x1, y1 = b; yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    best = np.full(xx.shape, 1e9, np.float32); bvx = np.zeros_like(xx); bvy = np.zeros_like(xx); brad = np.ones_like(xx); bi = np.zeros_like(xx)
    for i in range(len(pts) - 1):
        ax, ay = pts[i]; bx, by = pts[i + 1]; vx, vy = bx - ax, by - ay; ll = vx * vx + vy * vy + 1e-6
        tt = np.clip(((xx - ax) * vx + (yy - ay) * vy) / ll, 0, 1)
        qx, qy = ax + tt * vx - xx, ay + tt * vy - yy; d = np.hypot(qx, qy)
        rad = rads[i] + (rads[i + 1] - rads[i]) * tt + 1e-3; dn = d / rad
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

def _puff_mask(cv, mask, x0, y0, col, soft, spec, rim, sss, a, cols=None, shin=24, inner=None):
    rr = max(2, int(soft))
    h = fblur(mask.astype(np.float32), rr)
    h = np.sqrt(np.clip(h, 0, 1)) * rr * 1.6
    gy, gx = np.gradient(h); n = np.stack([-gx, -gy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    cc = np.asarray(col, np.float32) if cols is None else cols
    c = shade(n, cc, spec, shin, 0.32, rim, None, sss)
    H, W = mask.shape; m = (mask * a)[..., None]
    reg = cv[y0:y0 + H, x0:x0 + W]; reg[:] = reg * (1 - m) + c * m

def puff_poly(cv, pts, col, soft=12, spec=0.5, rim=0.4, sss=0.3, a=1.0, col2=None, gdir=(0, 1), holes=None):
    """다각형을 말랑하게 부푼 광택 덩어리로. col2 주면 gdir 방향 그라데이션."""
    pts = np.asarray(pts, float); pad = soft * 2 + 4
    b = _box(cv, pts[:, 0].min() - pad, pts[:, 1].min() - pad, pts[:, 0].max() + pad, pts[:, 1].max() + pad)
    if not b: return
    x0, y0, x1, y1 = b; S = 2
    if x1 - x0 < 3 or y1 - y0 < 3: return
    im = Image.new('L', ((x1 - x0) * S, (y1 - y0) * S), 0); d = ImageDraw.Draw(im)
    d.polygon([((x - x0) * S, (y - y0) * S) for x, y in pts], fill=255)
    for hp in (holes or []):
        d.polygon([((x - x0) * S, (y - y0) * S) for x, y in hp], fill=0)
    mask = f32(im.resize((x1 - x0, y1 - y0), Image.BOX))
    cols = None
    if col2 is not None:
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        pr = xx * gdir[0] + yy * gdir[1]; pp = pts[:, 0] * gdir[0] + pts[:, 1] * gdir[1]
        f = np.clip((pr - pp.min()) / max(1, pp.max() - pp.min()), 0, 1)[..., None]
        cols = np.asarray(col, np.float32) * (1 - f) + np.asarray(col2, np.float32) * f
    _puff_mask(cv, mask, x0, y0, col, soft, spec, rim, sss, a, cols)

def soft_blob(cv, pts, col, spec=0.5, rim=0.45, sss=0.35, a=1.0, soft=0.28, col2=None):
    """매끈한 말랑 덩어리: 메타볼 모양 + 흐린 높이맵 법선."""
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]; rm = max(p[2] for p in pts) * 2.2
    b = _box(cv, min(xs) - rm, min(ys) - rm, max(xs) + rm, max(ys) + rm)
    if not b: return
    x0, y0, x1, y1 = b; yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32); f = np.zeros_like(xx)
    for (px, py, r) in pts: f += r * r / ((xx - px) ** 2 + (yy - py) ** 2 + 1.0)
    m = np.clip((f - 1.0) * 6, 0, 1)
    rr = max(2, int(np.median([p[2] for p in pts]) * soft))
    cols = None
    if col2 is not None:
        fy = np.clip((yy - min(ys)) / max(1, max(ys) - min(ys)), 0, 1)[..., None]
        cols = np.asarray(col, np.float32) * (1 - fy) + np.asarray(col2, np.float32) * fy
    _puff_mask(cv, m, x0, y0, col, rr, spec, rim, sss, a, cols)

def ellipse_puff(cv, x, y, rx, ry, col, ang=0.0, **kw):
    t = np.linspace(0, 2 * np.pi, 48, endpoint=False); c, s = math.cos(ang), math.sin(ang)
    pts = np.stack([x + rx * np.cos(t) * c - ry * np.sin(t) * s, y + rx * np.cos(t) * s + ry * np.sin(t) * c], 1)
    kw.setdefault('soft', max(3, min(rx, ry) * 0.45)); puff_poly(cv, pts, col, **kw)

def round_rect_pts(x0, y0, x1, y1, r, n=8):
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n); pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts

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

def sparkles(cv, t, cx, cy, rx, ry, n=8, col=C('#fff0b0'), size=16, seed=0):
    for i in range(n):
        ang = i / n * 6.28 + t * 0.6 + seed; k = (0.5 + 0.5 * math.sin(t * 5 + i * 1.7 + seed)) ** 2
        sparkle(cv, cx + rx * math.cos(ang), cy + ry * math.sin(ang), size * (0.6 + 0.6 * k), col, k)

def bubble(cv, x, y, r, a=0.6, col=C('#dff4ff'), rimc=C('#6fd6ff')):
    sphere(cv, x, y, r, col * 0.9, a * 0.55, 0.95, 0.9, rimc, 0.1)
    glow_dot(cv, x - r * 0.35, y - r * 0.4, max(1.0, r * 0.18), C('#ffffff'), 0.7 * a)

def glow_line(cv, pts, col, w=3, k=1.0, blur_r=5, a=1.0):
    """빛나는 선(신호 경로·그래프)."""
    im = Image.new('L', (cv.shape[1], cv.shape[0]), 0); dl = ImageDraw.Draw(im)
    pts = [tuple(map(float, p)) for p in pts]
    if len(pts) < 2: return
    dl.line(pts, fill=255, width=max(1, int(w)), joint='curve')
    s = f32(im); g = f32(im.filter(ImageFilter.GaussianBlur(blur_r)))
    cv += np.asarray(col, np.float32) * (g * 1.3 * k)[..., None]
    cv[:] = cv * (1 - s[..., None] * a) + np.minimum(1, np.asarray(col, np.float32) * 0.5 + 0.55) * s[..., None] * a

def dash_line(cv, pts, col, w=3, on=14, off=10, phase=0.0, a=1.0):
    pts = resample(pts, 2.0); seg = np.hypot(*np.diff(pts, axis=0).T); cum = np.concatenate([[0], np.cumsum(seg)])
    im = Image.new('L', (cv.shape[1], cv.shape[0]), 0); dl = ImageDraw.Draw(im)
    per = on + off
    for i in range(len(pts) - 1):
        if ((cum[i] - phase) % per) < on: dl.line([tuple(pts[i]), tuple(pts[i + 1])], fill=255, width=int(w))
    s = f32(im.filter(ImageFilter.GaussianBlur(0.6)))[..., None] * a
    cv[:] = cv * (1 - s) + np.asarray(col, np.float32) * s

def text(cv, s, x, y, size=34, col=(1, 1, 1), stroke=4, anchor='mm', a=1.0, scol=(0, 0, 0)):
    f = ImageFont.truetype(FONT, int(size))
    lay = Image.new('RGBA', (cv.shape[1], cv.shape[0]), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.text((x, y), s, font=f, fill=tuple(int(c * 255) for c in col) + (255,), anchor=anchor, stroke_width=stroke, stroke_fill=tuple(int(c * 255) for c in scol) + (255,))
    arr = f32(lay); al = arr[..., 3:4] * a
    cv[:] = cv * (1 - al) + arr[..., :3] * al

def tag(cv, s, x, y, box, size=32, a=1.0, pop=1.0):
    """둥근 상자 이름표(튀어나오는 크기 pop)."""
    if a <= 0.01 or pop <= 0.02: return
    size = max(8, int(size * pop)); f = ImageFont.truetype(FONT, size); tw = f.getlength(s)
    lay = Image.new('RGBA', (cv.shape[1], cv.shape[0]), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    bc = tuple(int(c * 255) for c in box)
    d.rounded_rectangle([x - tw / 2 - 14 * pop, y - size * 0.78, x + tw / 2 + 14 * pop, y + size * 0.78], int(12 * pop), fill=bc + (255,), outline=(0, 0, 0, 255), width=max(1, int(3 * pop)))
    d.text((x, y), s, font=f, fill=(255, 255, 255, 255), anchor='mm', stroke_width=max(1, int(2 * pop)), stroke_fill=(0, 0, 0, 255))
    arr = f32(lay); al = arr[..., 3:4] * a; cv[:] = cv * (1 - al) + arr[..., :3] * al

def pop_k(u, a, d=0.18):
    """u가 a를 지나면 0→1(약간 튀어나옴)."""
    return clamp(overshoot((u - a) / d, 2.2), 0, 1.3) if u > a else 0.0

def snowflake(cv, x, y, s, col=C('#dff6ff'), a=1.0, rot=0.0):
    for k in range(6):
        ang = rot + k * math.pi / 3; ex, ey = x + s * math.cos(ang), y + s * math.sin(ang)
        tube(cv, [(x, y), (ex, ey)], max(0.8, s * 0.09), col, a=a, spec=0.9)
        for f in (0.55,):
            mx, my = x + s * f * math.cos(ang), y + s * f * math.sin(ang)
            for sg in (-1, 1):
                a2 = ang + sg * 0.7; tube(cv, [(mx, my), (mx + s * 0.3 * math.cos(a2), my + s * 0.3 * math.sin(a2))], max(0.7, s * 0.07), col, a=a, spec=0.9)
    glow_dot(cv, x, y, s * 0.5, col, 0.35 * a)

def bolt(cv, x, y, s, col=C('#ffd23a'), a=1.0, ang=0.0):
    p = [(-0.25, -1), (0.35, -0.15), (0.0, -0.05), (0.3, 1), (-0.35, 0.1), (0.0, 0.0)]
    c, sn = math.cos(ang), math.sin(ang)
    pts = [(x + s * (px * c - py * sn), y + s * (px * sn + py * c)) for px, py in p]
    puff_poly(cv, pts, col, soft=max(2, s * 0.12), spec=0.8, rim=0.5, a=a)
    glow_dot(cv, x, y, s * 0.7, col, 0.4 * a)

def pain_burst(cv, x, y, r, t, col=C('#ff3b3b'), k=1.0):
    """통증 표시: 톱니 별 + 퍼지는 고리(만화식, 징그럽지 않게)."""
    n = 10; pts = []
    for i in range(n * 2):
        ang = i / (n * 2) * 6.283 + t * 0.8; rr = r * (1.0 if i % 2 == 0 else 0.55) * (1 + 0.08 * math.sin(t * 20 + i))
        pts.append((x + rr * math.cos(ang), y + rr * math.sin(ang)))
    puff_poly(cv, pts, col, soft=max(2, r * 0.12), spec=0.7, rim=0.5, a=0.85 * k)
    glow_dot(cv, x, y, r * 0.8, C('#ffd0a0'), 0.5 * k)
    rings(cv, x, y, t, col, n=3, rate=1.6, r0=r * 0.8, maxr=r * 2.6, w=4, k=0.7 * k)

# ---------------------------------------------------------------- 귀여운 얼굴
def face(cv, x, y, s, t, mood='happy', look=(0, 0), blush=0.45):
    """s = 눈 사이 거리 기준 크기. mood: happy, smile, dizzy, pain, wink, oh, calm."""
    ex = s * 0.5; er = s * 0.27
    blink = 0.12 if (t % 2.6) < 0.1 and mood in ('happy', 'smile', 'oh') else 1.0
    for sg in (-1, 1):
        cx, cy = x + sg * ex, y
        if mood == 'dizzy':
            sp = [(cx + er * (1 - k / 30) * math.cos(k * 0.55 + t * 9 * sg), cy + er * (1 - k / 30) * math.sin(k * 0.55 + t * 9 * sg)) for k in range(30)]
            tube(cv, sp, max(1, s * 0.045), C('#2a1424'), spec=0.3)
        elif mood == 'pain' or (mood == 'wink' and sg == 1):
            for dy in (-1, 1):
                tube(cv, [(cx - er * 0.8 * sg, cy + dy * er * 0.55), (cx + er * 0.7 * sg, cy)], max(1, s * 0.05), C('#2a1424'), spec=0.3)
        elif mood == 'calm':
            arc = bez((cx - er, cy), (cx, cy + er * 0.9), (cx + er, cy), 12)
            tube(cv, arc, max(1, s * 0.05), C('#2a1424'), spec=0.3)
        else:
            sphere(cv, cx, cy, er, C('#ffffff'), 1, 0.6, 0.2, squash=blink)
            if blink > 0.5:
                sphere(cv, cx + look[0] * er * 0.35 + er * 0.08, cy + look[1] * er * 0.35 + er * 0.1, er * 0.62, C('#1c1020'), 1, 0.9, 0.2)
                glow_dot(cv, cx - er * 0.15, cy - er * 0.25, er * 0.2, C('#ffffff'), 1.0)
        if blush: glow_dot(cv, cx + sg * s * 0.28, cy + s * 0.42, s * 0.16, C('#ff4f7a'), blush)
    my = y + s * 0.45
    if mood in ('happy', 'wink'):
        poly(cv, [(x - s * 0.22, my - s * 0.05)] + [tuple(p) for p in bez((x - s * 0.22, my - s * 0.05), (x, my + s * 0.45), (x + s * 0.22, my - s * 0.05), 12)], C('#5a1222'))
        glow_dot(cv, x, my + s * 0.14, s * 0.08, C('#ff7a8a'), 0.6)
    elif mood in ('smile', 'calm'):
        tube(cv, bez((x - s * 0.18, my), (x, my + s * 0.2), (x + s * 0.18, my), 12), max(1, s * 0.045), C('#5a1222'), spec=0.3)
    elif mood == 'oh':
        sphere(cv, x, my + s * 0.08, s * 0.12, C('#5a1222'), 1, 0.4, 0.2, squash=1.2)
    elif mood == 'pain':
        wv = [(x - s * 0.25 + s * 0.5 * k / 12, my + s * 0.05 + s * 0.05 * math.sin(k * 1.6 + t * 14)) for k in range(13)]
        tube(cv, wv, max(1, s * 0.045), C('#5a1222'), spec=0.3)
    elif mood == 'dizzy':
        wv = [(x - s * 0.2 + s * 0.4 * k / 12, my + s * 0.06 * math.sin(k * 1.2 + t * 6)) for k in range(13)]
        tube(cv, wv, max(1, s * 0.045), C('#5a1222'), spec=0.3)

def orbit_stars(cv, x, y, rx, t, n=4, col=C('#ffe066'), size=12, k=1.0):
    for i in range(n):
        ang = t * 5 + i / n * 6.283; px, py = x + rx * math.cos(ang), y + rx * 0.32 * math.sin(ang)
        front = math.sin(ang) > 0; s = size * (1.15 if front else 0.8)
        pts = []
        for j in range(10):
            a2 = j / 10 * 6.283 - math.pi / 2 + t * 3; rr = s * (1 if j % 2 == 0 else 0.45); pts.append((px + rr * math.cos(a2), py + rr * math.sin(a2)))
        puff_poly(cv, pts, col, soft=max(2, s * 0.25), spec=0.8, rim=0.4, a=k * (1 if front else 0.7))
        glow_dot(cv, px, py, s * 0.8, col, 0.35 * k)

# ---------------------------------------------------------------- 사람 인형(옆모습)
SKIN = C('#f2b48e'); SHIRT = C('#3fb0c9'); PANTS = C('#34426a'); SHOE = C('#f4f4f4'); HAIR = C('#3a2a2a')

def ik(hip, ankle, L1, L2, bend=1):
    hx, hy = hip; ax, ay = ankle; dx, dy = ax - hx, ay - hy; d = min(L1 + L2 - 1e-3, max(abs(L1 - L2) + 1e-3, math.hypot(dx, dy)))
    a = math.atan2(dy, dx); b = math.acos(clamp((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d), -1, 1))
    ang = a - bend * b
    return hx + L1 * math.cos(ang), hy + L1 * math.sin(ang)

def figure(cv, cam, hip, ankle, torso, arm=(0.15, -0.3), head_tilt=0.0, mood='smile', t=0.0, s=1.0, shirt=SHIRT, pants=PANTS, a=1.0, cap=None, face_k=1.0):
    """옆모습(오른쪽을 봄) 사람 인형. hip/ankle 월드 좌표, torso = 앞으로 기울기(라디안, 0=곧게).
    arm=(위팔, 아래팔) 아래 방향 기준 각도(+ = 앞으로)."""
    L1, L2, LT = 92 * s, 92 * s, 120 * s
    knee = ik(hip, ankle, L1, L2, -1)
    neck = (hip[0] + LT * math.sin(torso), hip[1] - LT * math.cos(torso))
    sh = (hip[0] + LT * 0.86 * math.sin(torso), hip[1] - LT * 0.86 * math.cos(torso))
    elb = (sh[0] + 62 * s * math.sin(arm[0]), sh[1] + 62 * s * math.cos(arm[0]))
    hand = (elb[0] + 58 * s * math.sin(arm[1] + arm[0] * 0.3 + 0.6), elb[1] + 58 * s * math.cos(arm[1] + arm[0] * 0.3 + 0.6))
    ht = torso * 0.5 + head_tilt; hc = (neck[0] + 46 * s * math.sin(ht), neck[1] - 46 * s * math.cos(ht))
    P = lambda q: cam.p(*q); R = lambda r: cam.s(r * s)
    # 뒤쪽 다리(어둡게, 살짝 뒤)
    off = (-6 * s, -4 * s)
    hipb = (hip[0] + off[0], hip[1] + off[1]); ankb = (ankle[0] - 10 * s, ankle[1]); kneeb = ik(hipb, ankb, L1, L2, -1)
    vtube(cv, [P(hipb), P(kneeb), P(ankb)], [R(19), R(16), R(12)], pants * 0.7, a=a)
    vtube(cv, [P((ankb[0] - 6 * s, ankb[1] + 6 * s)), P((ankb[0] + 26 * s, ankb[1] + 8 * s))], [R(12), R(11)], SHOE * 0.75, a=a, spec=0.6)
    # 뒤쪽 팔
    elb2 = (sh[0] + 62 * s * math.sin(arm[0] - 0.35), sh[1] + 62 * s * math.cos(arm[0] - 0.35))
    hand2 = (elb2[0] + 56 * s * math.sin(arm[1] - 0.2), elb2[1] + 56 * s * math.cos(arm[1] - 0.2))
    vtube(cv, [P(sh), P(elb2), P(hand2)], [R(13), R(11), R(9)], shirt * 0.7, a=a)
    sphere(cv, *P(hand2), R(10), SKIN * 0.75, a)
    # 몸통
    tp = [hip, ((hip[0] + neck[0]) / 2, (hip[1] + neck[1]) / 2), neck]
    vtube(cv, [P(q) for q in tp], [R(30), R(33), R(26)], shirt, a=a, spec=0.45, sss=0.2)
    # 앞 다리
    vtube(cv, [P(hip), P(knee), P(ankle)], [R(21), R(17), R(12)], pants, a=a, spec=0.45)
    vtube(cv, [P((ankle[0] - 6 * s, ankle[1] + 6 * s)), P((ankle[0] + 28 * s, ankle[1] + 8 * s))], [R(13), R(12)], SHOE, a=a, spec=0.7)
    # 목·머리
    vtube(cv, [P(neck), P(((neck[0] + hc[0]) / 2, (neck[1] + hc[1]) / 2))], [R(11), R(11)], SKIN, a=a)
    hx, hy = P(hc); hr = R(40)
    sphere(cv, hx, hy, hr, SKIN, a, 0.45, 0.35, None, 0.3)
    # 머리카락(뒤·위)
    soft_blob(cv, [(hx - hr * 0.35, hy - hr * 0.45, hr * 0.62), (hx - hr * 0.6, hy - hr * 0.05, hr * 0.5), (hx + hr * 0.1, hy - hr * 0.7, hr * 0.48)], HAIR, spec=0.55, rim=0.4, a=a)
    if cap is not None:
        soft_blob(cv, [(hx - hr * 0.1, hy - hr * 0.62, hr * 0.6), (hx + hr * 0.3, hy - hr * 0.55, hr * 0.45)], cap, spec=0.6, a=a)
        vtube(cv, [(hx + hr * 0.25, hy - hr * 0.42), (hx + hr * 1.15, hy - hr * 0.35)], [hr * 0.12, hr * 0.1], cap * 0.85, a=a)
    sphere(cv, hx - hr * 0.15, hy + hr * 0.05, hr * 0.2, SKIN * 0.9, a, 0.3, 0.2)       # 귀
    if face_k > 0: face(cv, hx + hr * 0.42, hy + hr * 0.05, hr * 0.55, t, mood, blush=0.4)
    # 앞 팔
    vtube(cv, [P(sh), P(elb), P(hand)], [R(14), R(12), R(10)], shirt * 1.05, a=a)
    sphere(cv, *P(hand), R(11), SKIN, a)
    return dict(knee=knee, neck=neck, head=hc, hand=hand, sh=sh)

# ---------------------------------------------------------------- 머리 옆모습(오른쪽 봄)
_HEAD = [(-58, 240), (-66, 150), (-112, 96), (-146, 10), (-144, -80), (-110, -146), (-50, -182), (20, -188), (80, -166), (116, -122), (126, -72),
         (119, -46), (127, -28), (160, 14), (144, 30), (134, 40), (140, 57), (131, 70), (138, 82), (126, 98), (130, 120), (112, 141), (62, 150), (52, 240)]
HEAD_P = chaikin(_HEAD, 3)
BRAIN_SAG = [(-128, -40), (-128, -96), (-98, -146), (-44, -170), (20, -172), (70, -150), (100, -110), (104, -66), (86, -36), (40, -26),
             (-10, -24), (-60, -10), (-100, -6)]

def head_side(cv, cam, col=SKIN, a=1.0, soft=16, spec=0.45, col2=None):
    pts = [cam.p(*p) for p in HEAD_P]
    puff_poly(cv, pts, col, soft=cam.s(soft), spec=spec, rim=0.45, sss=0.35, a=a, col2=col2)
    return pts

def ear_hair(cv, cam, t=0.0, a=1.0, hair=HAIR):
    """머리카락(뒤통수·정수리) + 귀."""
    hp = [(-150, 20), (-150, -86), (-112, -152), (-50, -190), (22, -196), (84, -172), (118, -132), (96, -128), (40, -150), (-20, -150), (-70, -120), (-100, -70), (-110, 0), (-120, 40)]
    puff_poly(cv, [cam.p(*p) for p in chaikin(hp, 3, True)], hair, soft=cam.s(12), spec=0.55, rim=0.45, a=a)
    ellipse_puff(cv, *cam.p(-40, 10), cam.s(20), cam.s(30), SKIN * 0.95, ang=0.2, a=a, spec=0.4)

_BR = np.random.default_rng(11); _BTH = _BR.uniform(0, np.pi, 9); _BPH = _BR.uniform(0, 6.283, 9); _BTH2 = _BR.uniform(0, np.pi, 7); _BPH2 = _BR.uniform(0, 6.283, 7)

def _brain_field(xl, yl, t=0.0):
    """뇌 표면 주름 높이(뇌 좌표): 잡음의 0 등고선 = 꼬불꼬불한 고랑."""
    n = np.zeros_like(xl)
    for th, ph in zip(_BTH, _BPH): n += np.cos(0.105 * (xl * math.cos(th) + yl * math.sin(th)) + ph)
    for th, ph in zip(_BTH2, _BPH2): n += 0.6 * np.cos(0.045 * (xl * math.cos(th) + yl * math.sin(th)) + ph)
    return np.clip(np.abs(n) / 1.3, 0, 1) ** 0.55

def brain_side(cv, cam, cx=0, cy=0, s=1.0, t=0.0, col=C('#f4a6b8'), a=1.0, glow=0.0, dim=0.0, gyri=True, stem=True, front_glow=0.0):
    """옆에서 본 뇌(왼쪽 반구 겉모습, 앞 = 오른쪽): 대뇌 + 소뇌 + 뇌줄기. 폭 약 260*s."""
    P = lambda x, y: cam.p(cx + x * s, cy + y * s); R = lambda r: cam.s(r * s)
    col = mixc(col, C('#6a6070'), dim)
    if stem: vtube(cv, [P(-22, 30), P(-34, 90), P(-42, 140)], [R(19), R(16), R(14)], col * 0.82, a=a)
    # 대뇌: 모양 마스크 + 주름 높이
    blobs_ = [(-82, -12, 56), (-34, -44, 62), (30, -46, 62), (80, -18, 50), (46, 16, 36), (-8, 22, 40), (-60, 18, 44), (100, 2, 30)]
    pts = [(*P(x, y), R(r)) for x, y, r in blobs_]
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]; rm = max(p[2] for p in pts) * 1.6
    b = _box(cv, min(xs) - rm, min(ys) - rm, max(xs) + rm, max(ys) + rm)
    if not b: return
    x0, y0, x1, y1 = b; yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32); f = np.zeros_like(xx)
    for (px, py, r) in pts: f += r * r / ((xx - px) ** 2 + (yy - py) ** 2 + 1.0)
    m = np.clip((f - 1.0) * 6, 0, 1)
    rr = max(2, int(R(14)))
    hbase = np.sqrt(np.clip(fblur(m, rr), 0, 1)) * rr * 1.6
    # 화면 → 뇌 좌표
    wx = (xx - cv.shape[1] / 2) / cam.z + cam.cx; wy = (yy - cv.shape[0] / 2) / cam.z + cam.cy
    xl = (wx - cx) / s; yl = (wy - cy) / s
    g = _brain_field(xl, yl, t) if gyri else np.ones_like(xl)
    gs = fblur(g.astype(np.float32), max(0.6, R(1.2)))
    h = hbase + gs * R(7)
    gy, gx = np.gradient(h); n = np.stack([-gx, -gy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    cc = np.asarray(col, np.float32) * (0.62 + 0.38 * gs[..., None])
    if front_glow > 0:
        fz = np.clip((xl - 40) / 70, 0, 1)[..., None]; cc = cc * (1 - 0.5 * fz * front_glow) + C('#ff5a5a') * 0.5 * fz * front_glow
    c = shade(n, cc, 0.5, 22, 0.32, 0.5, None, 0.4)
    mm = (m * a)[..., None]; cv[y0:y1, x0:x1] = cv[y0:y1, x0:x1] * (1 - mm) + c * mm
    # 소뇌(줄무늬)
    cb = [(*P(-92, 74), R(30)), (*P(-62, 80), R(22))]
    soft_blob(cv, cb, col * 0.9, a=a, spec=0.5)
    for k in range(5):
        arc = [P(-116 + 4 * k + 60 * f, 64 + 7 * k - 4 * math.sin(f * 3.1) * 3) for f in np.linspace(0, 1, 9)]
        tube(cv, arc, R(1.6), col * 0.55, a=0.5 * a, spec=0.1, rim=0)
    if glow > 0: glow_dot(cv, *P(0, -20), R(110), C('#ffd0e0'), 0.35 * glow)

# ---------------------------------------------------------------- 심장
HEART_C = C('#e5484d'); VEIN_C = C('#5b7bd6')

HEART_OUT = chaikin([(-50, -58), (-80, -20), (-78, 30), (-52, 74), (-10, 106), (36, 130), (62, 112), (84, 64), (88, 10), (72, -40), (36, -64), (-8, -66)], 3, True)

def heart(cv, cam, cx, cy, s=1.0, beat=0.0, t=0.0, col=HEART_C, a=1.0, vessels=True, face_mood=None, flow=0.0):
    """앞에서 본 심장(보는 사람 기준 오른쪽 아래가 심장 끝). 대동맥 활·위대정맥·폐동맥. beat 0..1 수축량."""
    sq = 1 - 0.07 * beat
    P = lambda x, y: cam.p(cx + x * s * sq, cy + (y + 20) * s * (1 - 0.06 * beat) - 20 * s); R = lambda r: cam.s(r * s * sq)
    if vessels:
        vtube(cv, [P(-44, -40), P(-46, -110), P(-46, -175)], [R(17), R(17), R(17)], VEIN_C, a=a, spec=0.55)        # 위대정맥
        arch = [P(*q) for q in bez((6, -50), (0, -165), (96, -150), 18, p3=(92, -50))]
        vtube(cv, arch, R(20), C('#e8605a'), a=a, spec=0.65)                                                        # 대동맥 활
        for bx, by in ((14, -128), (34, -140), (56, -142)):
            vtube(cv, [P(bx, by), P(bx - 2, -195)], [R(8), R(7)], C('#e8605a'), a=a, spec=0.6)
        vtube(cv, [P(32, -45), P(36, -96), P(10, -118)], [R(16), R(15), R(13)], C('#6f86e0'), a=a, spec=0.55)        # 폐동맥
    pts = [P(*q) for q in HEART_OUT]
    puff_poly(cv, pts, col, soft=R(30), spec=0.7, rim=0.55, sss=0.35, a=a, col2=col * 0.68, gdir=(0.4, 1))
    tube(cv, [P(*q) for q in bez((-8, -40), (6, 30), (40, 118), 14)], R(4), C('#ffc77a'), a=0.75 * a, spec=0.6)     # 관상 혈관
    tube(cv, [P(*q) for q in bez((60, -40), (90, 10), (70, 80), 12)], R(3), C('#ffc77a'), a=0.5 * a, spec=0.6)
    if flow > 0:
        glow_dot(cv, *P(10, 30), R(80), C('#ff8080'), 0.25 * flow)
    if face_mood: face(cv, *P(0, 34), R(52), t, face_mood)

# ---------------------------------------------------------------- 다리(옆모습, 오른쪽이 발끝)
LEG_SKIN = C('#f0b393'); CALF = C('#d8424a'); TENDON = C('#f2e6d6'); BONE = C('#efe4cf')

def _rot(p, c, a):
    x, y = p[0] - c[0], p[1] - c[1]; cs, sn = math.cos(a), math.sin(a); return (c[0] + x * cs - y * sn, c[1] + x * sn + y * cs)

def leg_geom(foot=0.0, bulge=0.0):
    """무릎~발 옆모습 윤곽. foot = 발 각도(+ = 발끝이 아래로, 쥐 날 때 발바닥 굽힘)."""
    ank = (0, 150)
    back = [(-56, -420), (-60, -300), (-66, -170), (-86 - 22 * bulge, -95), (-80 - 16 * bulge, -30), (-52, 50), (-32, 115), (-30, 140)]
    heel = [(-36, 168), (-26, 196)]
    sole = [(10, 204), (70, 206), (130, 208), (166, 204)]
    top = [(176, 190), (150, 176), (90, 164), (40, 148)]
    front = [(30, 110), (34, 40), (42, -60), (46, -170), (50, -300), (52, -420)]
    fp = [_rot(p, ank, foot) for p in heel + sole + top]
    return back + fp + front, ank

def leg(cv, cam, foot=0.0, bulge=0.0, t=0.0, tension=0.0, skin_a=0.42, show_bone=True, tremor=0.0):
    outline, ank = leg_geom(foot, bulge)
    P = lambda q: cam.p(*q); R = cam.s
    poly_pts = [P(q) for q in chaikin(outline, 3)]
    # 안쪽: 정강뼈, 종아리 근육, 아킬레스 힘줄
    if show_bone:
        vtube(cv, [P((20, -420)), P((18, -240)), P((14, 0)), P((10, 140))], [R(15), R(15), R(11), R(14)], BONE * 0.8, spec=0.4, sss=0.2, a=0.75)
    tw = tremor * math.sin(t * 60) * 1.6
    cp = [(-38 + tw, -200, 30 + 4 * bulge), (-50 - 8 * bulge + tw, -130, 36 + 9 * bulge), (-52 - 7 * bulge, -70, 33 + 8 * bulge), (-40, -15, 25 + 4 * bulge), (-28, 30, 15)]
    cc = mixc(CALF, C('#ff3a3a'), tension * 0.4)
    soft_blob(cv, [(*P(q[:2]), R(q[2])) for q in cp], cc, spec=0.65, rim=0.5, sss=0.4, col2=cc * 0.75)
    # 근섬유 결
    for k in range(-3, 4):
        line = [P((-45 + k * 7 - 6 * bulge * (1 - abs(k) / 4) + tw, y)) for y in np.linspace(-205, 20, 12)]
        line = [(x + k * 2.5 * math.sin(i / 11 * 3.1) * (1 + bulge), y) for i, (x, y) in enumerate(line)]
        tube(cv, line, R(1.6), cc * 0.6, a=0.35, spec=0.1, rim=0)
    heel = _rot((-22, 176), ank, foot)
    vtube(cv, [P((-34, 20)), P((-30, 100)), P(heel)], [R(9), R(7), R(8)], TENDON, spec=0.7)
    if tension > 0:
        glow_dot(cv, *P((-50, -100)), R(70), C('#ff3030'), 0.35 * tension * (0.7 + 0.3 * math.sin(t * 16)))
    # 피부(반투명 껍질 + 테두리)
    puff_poly(cv, poly_pts, LEG_SKIN, soft=R(14), spec=0.5, rim=0.7, sss=0.3, a=skin_a)
    return poly_pts

# ---------------------------------------------------------------- 사람 아이콘(앞모습)
def person_icon(cv, x, y, s, col, a=1.0, mood=None, t=0.0):
    soft_blob(cv, [(x, y + s * 0.95, s * 0.62), (x, y + s * 1.35, s * 0.7)], col * 0.92, spec=0.6, rim=0.5, a=a)
    sphere(cv, x, y, s * 0.5, col, a, 0.6, 0.45, None, 0.25)
    if mood: face(cv, x, y + s * 0.04, s * 0.48, t, mood, blush=0.3)

# ---------------------------------------------------------------- 계기
def stopwatch(cv, x, y, r, frac, t, col=C('#2a6b84'), arc=C('#4fb8e8'), ticks=12):
    sphere(cv, x, y - r * 1.12, r * 0.13, col * 1.2, 1, 0.8, 0.4)
    vtube(cv, [(x, y - r * 1.02), (x, y - r * 1.1)], r * 0.07, col, spec=0.7)
    sphere(cv, x, y, r * 1.1, col, 1, 0.85, 0.55, C('#6fd6ff'), 0.1)
    b = _box(cv, x - r, y - r, x + r, y + r)
    if not b: return
    x0, y0, x1, y1 = b
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32); dx, dy = (xx - x) / r, (yy - y) / r; d = np.hypot(dx, dy)
    ang = (np.arctan2(dx, -dy) / (2 * np.pi)) % 1.0
    m = np.clip((0.93 - d) * r * 0.8, 0, 1)[..., None]
    face_c = C('#f2f8ff') * (1 - 0.25 * np.clip(dy + 0.3, 0, 1))[..., None]
    reg = cv[y0:y1, x0:x1]; reg[:] = reg * (1 - m) + face_c * m
    sec = ((ang <= frac % 1.0) if frac < 1 else np.ones_like(ang, bool)) & (d < 0.86)
    reg[:] = reg * (1 - (sec * 0.45)[..., None]) + np.asarray(arc, np.float32) * (sec * 0.45)[..., None]
    im = u8(cv); dr = ImageDraw.Draw(im)
    for i in range(ticks):
        a = i / ticks * 2 * math.pi; L = 0.16 if i % 3 == 0 else 0.08
        dr.line([(x + math.sin(a) * r * 0.88, y - math.cos(a) * r * 0.88), (x + math.sin(a) * r * (0.88 - L), y - math.cos(a) * r * (0.88 - L))],
                fill=(30, 50, 70), width=max(2, int(r * (0.04 if i % 3 == 0 else 0.022))))
    cv[:] = f32(im)
    a = frac * 2 * math.pi
    tube(cv, [(x, y), (x + math.sin(a) * r * 0.74, y - math.cos(a) * r * 0.74)], r * 0.045, C('#203448'), spec=0.7, r1=r * 0.025)
    sphere(cv, x, y, r * 0.07, C('#ff8a3d'), 1, 0.8, 0.4)

def gauge(cv, x, y, r, val, t, label_s=None):
    """반원 압력계: val 0(낮음)~1(정상)."""
    sphere(cv, x, y, r * 1.08, C('#2b3446'), 1, 0.8, 0.5, C('#8fd0ff'), 0.1, squash=1.0)
    b = _box(cv, x - r, y - r, x + r, y + r); x0, y0, x1, y1 = b
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32); dx, dy = (xx - x) / r, (yy - y) / r; d = np.hypot(dx, dy)
    m = np.clip((0.92 - d) * r * 0.8, 0, 1)[..., None]
    reg = cv[y0:y1, x0:x1]; reg[:] = reg * (1 - m) + C('#f4f7fb') * m
    ang = np.arctan2(dy, dx)                      # -pi..pi, 위쪽 반원 -pi..0
    f = (ang + math.pi) / math.pi                 # 0(왼쪽)..1(오른쪽) on top
    band = (d > 0.62) & (d < 0.84) & (dy < 0.05)
    colb = np.where((f < 0.33)[..., None], C('#ff5a4e'), np.where((f < 0.6)[..., None], C('#ffc23a'), C('#3ccf7a')))
    reg[:] = np.where(band[..., None], reg * 0.1 + colb * 0.9, reg)
    na = math.pi + val * math.pi
    tube(cv, [(x, y), (x + math.cos(na) * r * 0.78, y + math.sin(na) * r * 0.78)], r * 0.05, C('#1d2533'), spec=0.7, r1=r * 0.02)
    sphere(cv, x, y, r * 0.09, C('#ff8a3d'), 1, 0.8, 0.4)

def beaker(cv, x, y, w, h, level, t, liq=C('#d8303f'), ticks=None):
    """눈금 비커: (x,y)=바닥 가운데, level 0..1."""
    x0, x1 = x - w / 2, x + w / 2; ytop = y - h
    # 뒤 유리
    cv[int(ytop):int(y), int(x0):int(x1)] = cv[int(ytop):int(y), int(x0):int(x1)] * 0.82 + C('#9fd4ff') * 0.05
    if level > 0:
        ly = y - h * 0.94 * level
        xs = np.linspace(x0 + 4, x1 - 4, 40); wav = ly + 4 * np.sin(xs * 0.05 + t * 6) + 2 * np.sin(xs * 0.11 - t * 4)
        pts = [(x0 + 4, y - 4)] + list(zip(xs, wav)) + [(x1 - 4, y - 4)]
        puff_poly(cv, pts, liq, soft=10, spec=0.7, rim=0.35, sss=0.5, col2=liq * 0.6)
        glow_line(cv, list(zip(xs, wav)), liq * 1.3 + 0.2, w=2, k=0.5, blur_r=3)
        R = np.random.default_rng(3)
        for i in range(8):
            ph = (R.uniform() + t * R.uniform(0.2, 0.5)) % 1; bx = R.uniform(x0 + 12, x1 - 12); by = y - 8 - (y - 8 - ly) * ph
            if by > ly + 4: bubble(cv, bx, by, R.uniform(2, 4), 0.5)
    # 유리 테두리·반사
    for xx_ in (x0, x1):
        tube(cv, [(xx_, ytop), (xx_, y)], 3, C('#cfe9ff'), a=0.6, spec=0.9)
    tube(cv, [(x0, y), (x1, y)], 4, C('#cfe9ff'), a=0.6, spec=0.9)
    tube(cv, [(x0 - 6, ytop), (x1 + 4, ytop)], 4, C('#cfe9ff'), a=0.6, spec=0.9)
    tube(cv, [(x0 + w * 0.12, ytop + 14), (x0 + w * 0.12, y - 14)], 5, C('#ffffff'), a=0.18, spec=1.0)
    if ticks:
        for frac, lab in ticks:
            yy_ = y - h * 0.94 * frac
            tube(cv, [(x1 - 4, yy_), (x1 - w * 0.25, yy_)], 2, C('#ffffff'), a=0.85, spec=0.6)
            if lab: text(cv, lab, x1 + 10, yy_, 24, (1, 1, 1), 3, 'lm')

def puff_text(cv, s, x, y, size, col, a=1.0, spec=0.7, outline=True, col2=None):
    """말랑한 3D 광택 글자(숫자 강조용)."""
    f = ImageFont.truetype(FONT, int(size)); tw = f.getlength(s); pad = int(size * 0.4)
    x0, y0 = int(x - tw / 2 - pad), int(y - size * 0.7 - pad); x1, y1 = int(x + tw / 2 + pad), int(y + size * 0.7 + pad)
    b = _box(cv, x0, y0, x1, y1)
    if not b: return
    bx0, by0, bx1, by1 = b
    im = Image.new("L", (x1 - x0 + 2, y1 - y0 + 2), 0); d = ImageDraw.Draw(im); d.text((x - x0, y - y0), s, font=f, fill=255, anchor="mm")
    m = f32(im)[by0 - y0:by1 - y0, bx0 - x0:bx1 - x0]
    if outline:
        im2 = Image.new("L", (x1 - x0 + 2, y1 - y0 + 2), 0); d2 = ImageDraw.Draw(im2)
        d2.text((x - x0, y - y0), s, font=f, fill=255, anchor='mm', stroke_width=max(2, int(size * 0.07)))
        mo = fblur(f32(im2)[by0 - y0:by1 - y0, bx0 - x0:bx1 - x0], 1.0)[..., None] * a
        reg = cv[by0:by1, bx0:bx1]; reg[:] = reg * (1 - mo * 0.9)
    cols = None
    if col2 is not None:
        fy = np.linspace(0, 1, by1 - by0, dtype=np.float32)[:, None, None]
        cols = np.asarray(col, np.float32) * (1 - fy) + np.asarray(col2, np.float32) * fy
    _puff_mask(cv, m, bx0, by0, col, max(2, size * 0.06), spec, 0.4, 0.2, a, cols)
