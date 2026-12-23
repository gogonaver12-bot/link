"""몸 상식 과학 쇼츠용 그림 도구(코드로 그리는 의학 일러스트 느낌: 반짝이는 3D 세포·관·근육·빛 신호).
모든 함수는 cv(H x W x 3 float 0..1)에 직접 그린다. 좌표는 픽셀(cv 기준, 720x550).
- 정지 화면 금지: 장면 함수는 ctx.u / ctx.t로 늘 무언가를 움직인다(카메라 밀기 cam_push 기본).
"""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts', 'BlackHanSans.ttf')
LIGHT = np.array([-0.45, -0.6, 0.66]); LIGHT = LIGHT / np.linalg.norm(LIGHT)

def C(h):
    h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)

def ease(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)
def eout(x): x = min(1, max(0, x)); return 1 - (1 - x) ** 3
def lerp(a, b, t): return a + (b - a) * t

# ---------- 바탕 ----------
def bg(cv, top, bot, glow=None, glow_xy=(0.5, 0.45), glow_r=0.6):
    H, W, _ = cv.shape; y = np.linspace(0, 1, H)[:, None, None]
    cv[:] = C(top) * (1 - y) + C(bot) * y
    if glow is not None:
        yy, xx = np.mgrid[0:H, 0:W]; d = np.hypot((xx / W - glow_xy[0]) * W / H, yy / H - glow_xy[1])
        g = np.clip(1 - d / glow_r, 0, 1) ** 2; cv += C(glow) * g[..., None] * 0.55
    return cv

def blur(cv, r):
    im = Image.fromarray((np.clip(cv, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))
    return np.asarray(im).astype(np.float32) / 255

def bloom(cv, thr=0.72, r=10, k=0.6):
    hi = np.clip(cv - thr, 0, 1) / (1 - thr)
    cv += blur(hi, r) * k
    return cv

def finish(cv, rng=None, vig=0.45, grain=0.018):
    H, W, _ = cv.shape; yy, xx = np.mgrid[0:H, 0:W]
    d = np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2)); cv *= (1 - vig * np.clip(d - 0.55, 0, 1) ** 1.4)[..., None]
    if rng is not None and grain: cv += rng.normal(0, grain, (H, W, 1)).astype(np.float32)
    np.clip(cv, 0, 1, out=cv); return cv

# ---------- 카메라 ----------
class Cam:
    """월드 좌표(가운데 0,0, 위가 -) → 화면 픽셀. zoom 1 = 화면 높이 550이 월드 550."""
    def __init__(self, cv, cx=0.0, cy=0.0, zoom=1.0, rot=0.0):
        self.H, self.W = cv.shape[:2]; self.cx, self.cy, self.z, self.rot = cx, cy, zoom, rot
    def p(self, x, y):
        x, y = x - self.cx, y - self.cy
        if self.rot: c, s = math.cos(self.rot), math.sin(self.rot); x, y = x * c - y * s, x * s + y * c
        return self.W / 2 + x * self.z, self.H / 2 + y * self.z
    def s(self, r): return r * self.z

def cam_push(cv, u, z0=1.0, z1=1.18, cx=(0, 0), cy=(0, 0), rot=(0, 0)):
    """장면 내내 천천히 밀고 들어가는 기본 카메라(정지 금지)."""
    e = ease(u); return Cam(cv, lerp(cx[0], cx[1], e), lerp(cy[0], cy[1], e), lerp(z0, z1, e), lerp(rot[0], rot[1], e))

# ---------- 3D 느낌 도형 ----------
def _box(cv, x0, y0, x1, y1):
    H, W = cv.shape[:2]; x0, y0 = max(0, int(x0)), max(0, int(y0)); x1, y1 = min(W, int(x1) + 1), min(H, int(y1) + 1)
    return (x0, y0, x1, y1) if x1 > x0 and y1 > y0 else None

def shade(n, col, spec=0.55, shin=28, amb=0.32, rim=0.35, rimcol=None, sss=0.0):
    """n: (...,3) 법선. 반짝이는 플라스틱/젤 느낌."""
    nd = np.clip((n * LIGHT).sum(-1), 0, 1)[..., None]
    h = LIGHT + np.array([0, 0, 1.0]); h /= np.linalg.norm(h)
    sp = np.clip((n * h).sum(-1), 0, 1)[..., None] ** shin * spec
    fr = (1 - np.clip(n[..., 2:3], 0, 1)) ** 2.5 * rim
    rc = col if rimcol is None else rimcol
    out = col * (amb + (1 - amb) * nd) + sp + rc * fr + col * sss * (1 - nd) * 0.5
    return out

def sphere(cv, x, y, r, col, a=1.0, spec=0.55, rim=0.35, rimcol=None, sss=0.15, squash=1.0):
    b = _box(cv, x - r - 1, y - r * squash - 1, x + r + 1, y + r * squash + 1)
    if not b or r < 0.6: return
    x0, y0, x1, y1 = b; yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dx, dy = (xx - x) / r, (yy - y) / (r * squash); d2 = dx * dx + dy * dy
    m = np.clip((1 - d2) * r * 0.9, 0, 1)            # 부드러운 가장자리
    if not m.any(): return
    dz = np.sqrt(np.clip(1 - d2, 0, 1)); n = np.stack([dx, dy, dz], -1)
    c = shade(n, np.asarray(col, np.float32), spec, 28, 0.3, rim, None if rimcol is None else np.asarray(rimcol, np.float32), sss)
    m = (m * a)[..., None]; cv[y0:y1, x0:x1] = cv[y0:y1, x0:x1] * (1 - m) + c * m

def cell(cv, x, y, r, col, nuc=None, a=1.0, wob=0.0, t=0.0):
    """반투명 세포(겉막 + 속 핵)."""
    sphere(cv, x, y, r * (1 + 0.03 * math.sin(t * 3 + x)), col, a * 0.92, 0.6, 0.55, None, 0.35)
    if nuc is not None:
        sphere(cv, x + r * 0.12, y + r * 0.08, r * 0.42, nuc, a * 0.8, 0.4, 0.2)

def blobs(cv, pts, col, thr=1.0, spec=0.5, rim=0.4, a=1.0, sss=0.25, bbox=None):
    """메타볼: pts=[(x,y,r),...] → 말랑한 하나의 덩어리(조직·장·위 모양)."""
    if not pts: return
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]; rm = max(p[2] for p in pts) * 1.6
    b = bbox or _box(cv, min(xs) - rm, min(ys) - rm, max(xs) + rm, max(ys) + rm)
    if not b: return
    x0, y0, x1, y1 = b; yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    f = np.zeros_like(xx)
    for (px, py, r) in pts:
        f += r * r / ((xx - px) ** 2 + (yy - py) ** 2 + 1.0)
    gy, gx = np.gradient(f)
    k = 1.0 / (np.abs(f) + 1e-3) * 6
    n = np.stack([-gx * k, -gy * k, np.ones_like(f)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    m = np.clip((f - thr) * 6, 0, 1)
    c = shade(n, np.asarray(col, np.float32), spec, 22, 0.32, rim, None, sss)
    m = (m * a)[..., None]; cv[y0:y1, x0:x1] = cv[y0:y1, x0:x1] * (1 - m) + c * m

def tube(cv, pts, r, col, a=1.0, spec=0.5, rim=0.3, r1=None, sss=0.2):
    """굵기 있는 관(혈관·털·신경·근육). pts 폴리라인, r 시작 반지름 → r1 끝 반지름."""
    pts = np.asarray(pts, np.float32)
    if len(pts) < 2: return
    r1 = r if r1 is None else r1; rm = max(r, r1) + 2
    b = _box(cv, pts[:, 0].min() - rm, pts[:, 1].min() - rm, pts[:, 0].max() + rm, pts[:, 1].max() + rm)
    if not b: return
    x0, y0, x1, y1 = b; yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    best = np.full(xx.shape, 1e9, np.float32); bvx = np.zeros_like(xx); bvy = np.zeros_like(xx); brad = np.zeros_like(xx)
    L = len(pts) - 1
    for i in range(L):
        ax, ay = pts[i]; bx, by = pts[i + 1]; vx, vy = bx - ax, by - ay; ll = vx * vx + vy * vy + 1e-6
        tt = np.clip(((xx - ax) * vx + (yy - ay) * vy) / ll, 0, 1)
        qx, qy = ax + tt * vx - xx, ay + tt * vy - yy; d = np.hypot(qx, qy)
        rad = r + (r1 - r) * ((i + tt) / L)
        sel = d / rad < best
        best = np.where(sel, d / rad, best); bvx = np.where(sel, -qx, bvx); bvy = np.where(sel, -qy, bvy); brad = np.where(sel, rad, brad)
    s = np.clip(best, 0, 1); dz = np.sqrt(np.clip(1 - s * s, 0, 1))
    nn = np.hypot(bvx, bvy) + 1e-6
    n = np.stack([bvx / nn * s, bvy / nn * s, dz], -1)
    m = np.clip((1 - best) * brad * 0.9, 0, 1)
    c = shade(n, np.asarray(col, np.float32), spec, 26, 0.3, rim, None, sss)
    m = (m * a)[..., None]; cv[y0:y1, x0:x1] = cv[y0:y1, x0:x1] * (1 - m) + c * m

def bez(p0, p1, p2, n=24, p3=None):
    t = np.linspace(0, 1, n)[:, None]; p0, p1, p2 = map(np.asarray, (p0, p1, p2))
    if p3 is None: return (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t * t * p2
    p3 = np.asarray(p3); return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t * t * p2 + t ** 3 * p3

def glow_dot(cv, x, y, r, col, k=1.0):
    b = _box(cv, x - r * 3, y - r * 3, x + r * 3, y + r * 3)
    if not b: return
    x0, y0, x1, y1 = b; yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    d = np.hypot(xx - x, yy - y) / r; g = np.exp(-d * d) * k + np.exp(-d * 0.9) * 0.25 * k
    cv[y0:y1, x0:x1] += np.asarray(col, np.float32) * g[..., None]

def pulse_along(cv, pts, u, col, r=6, n=1, spacing=0.3):
    """선을 따라 빛 신호가 지나감(신경 신호)."""
    pts = np.asarray(pts, np.float32); seg = np.hypot(*np.diff(pts, axis=0).T); cum = np.concatenate([[0], np.cumsum(seg)]); L = cum[-1]
    for j in range(n):
        s = ((u - j * spacing) % 1.0) * L; i = min(len(seg) - 1, np.searchsorted(cum, s) - 1); i = max(0, i)
        f = (s - cum[i]) / max(1e-6, seg[i]); x, y = pts[i] + (pts[i + 1] - pts[i]) * f
        glow_dot(cv, x, y, r, col, 1.0)

def layer(cv, y_of_x, col_top, col_bot, x0=0, x1=None, thick=None, a=1.0, spec=0.25):
    """물결 지층(피부층·위벽층): y_of_x(x 배열) 위쪽 경계 아래를 채움. thick 있으면 그 두께만."""
    H, W = cv.shape[:2]; x1 = W if x1 is None else x1
    xs = np.arange(W, dtype=np.float32); top = y_of_x(xs); yy = np.arange(H, dtype=np.float32)[:, None]
    bot = top + (thick if thick is not None else H * 2)
    m = np.clip(yy - top[None, :] + 1, 0, 1) * np.clip(bot[None, :] - yy + 1, 0, 1)
    m[:, :int(x0)] = 0; m[:, int(x1):] = 0
    rel = np.clip((yy - top[None, :]) / (thick if thick else 160), 0, 1)[..., None]
    col = C(col_top) * (1 - rel) + C(col_bot) * rel
    # 위 경계 하이라이트(표면 광택)
    hl = np.exp(-((yy - top[None, :]) / 3.0) ** 2)[..., None] * spec
    col = col + hl
    m = (m * a)[..., None]; cv[:] = cv * (1 - m) + col * m

def label(cv, text, x, y, size=34, col=(1, 1, 1), anchor='mm', box=None):
    """그림 안 작은 이름표(검은 테두리). box=(r,g,b) 주면 둥근 상자."""
    H, W = cv.shape[:2]; f = ImageFont.truetype(FONT, size)
    im = Image.fromarray((np.clip(cv, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    if box is not None:
        tw = f.getlength(text); bx0 = x - tw / 2 - 14 if anchor == 'mm' else x - 14
        d.rounded_rectangle([bx0, y - size * 0.75, bx0 + tw + 28, y + size * 0.75], 10, fill=tuple(int(c * 255) for c in box))
    d.text((x, y), text, font=f, fill=tuple(int(c * 255) for c in col), anchor=anchor, stroke_width=0 if box is not None else 4, stroke_fill=(0, 0, 0))
    cv[:] = np.asarray(im).astype(np.float32) / 255

def arrow(cv, x0, y0, x1, y1, col=(1, 0.85, 0.1), w=6, a=1.0):
    im = Image.fromarray((np.clip(cv, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(im, 'RGBA')
    c = tuple(int(v * 255) for v in col) + (int(255 * a),)
    d.line([x0, y0, x1, y1], fill=c, width=w)
    ang = math.atan2(y1 - y0, x1 - x0); L = w * 3.2
    d.polygon([(x1, y1), (x1 - L * math.cos(ang - 0.45), y1 - L * math.sin(ang - 0.45)), (x1 - L * math.cos(ang + 0.45), y1 - L * math.sin(ang + 0.45))], fill=c)
    cv[:] = np.asarray(im).astype(np.float32) / 255

def poly(cv, pts, col, a=1.0, blur_r=0):
    im = Image.new('L', (cv.shape[1], cv.shape[0]), 0); ImageDraw.Draw(im).polygon([tuple(p) for p in pts], fill=255)
    if blur_r: im = im.filter(ImageFilter.GaussianBlur(blur_r))
    m = (np.asarray(im).astype(np.float32) / 255 * a)[..., None]; cv[:] = cv * (1 - m) + np.asarray(col, np.float32) * m

def particles(cv, rng_seed, n, t, col, area=None, r=(1.5, 4), speed=(-10, -40), a=0.7):
    """떠다니는 입자(물방울·먼지·분자). 매 프레임 같은 씨앗 → 이어지는 움직임."""
    H, W = cv.shape[:2]; R = np.random.default_rng(rng_seed); x0, y0, x1, y1 = area or (0, 0, W, H)
    xs = R.uniform(x0, x1, n); ys = R.uniform(y0, y1, n); rs = R.uniform(min(r), max(r), n); vs = R.uniform(min(speed), max(speed), n); ph = R.uniform(0, 6.28, n)
    for i in range(n):
        y = y0 + (ys[i] - y0 + vs[i] * t) % max(1, (y1 - y0)); x = xs[i] + 6 * math.sin(t * 1.3 + ph[i])
        sphere(cv, x, y, rs[i], col, a, 0.7, 0.4)
