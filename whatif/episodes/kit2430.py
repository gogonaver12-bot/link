"""#24~#30 편 전용 그림 도구(이 작업자 것만 씀). whatif_core는 고치지 않음."""
import math, numpy as np
from PIL import Image, ImageDraw
from whatif_core import W, H, THR, XX, YY, c, ramp, put, rect, UNI

OUT = c('0a0614')

def mix(a, b, u):
    return np.array(a, float) * (1 - u) + np.array(b, float) * u

def vgrad(img, cols, y0=0, y1=H):
    """세로 단색 띠 하늘(디더 없이 단계만)."""
    n = len(cols)
    for y in range(int(y0), int(y1)):
        k = min(n - 1, int((y - y0) / max(1, (y1 - y0)) * n))
        img[y] = cols[k]

def mask_poly(pts):
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).polygon([(float(x), float(y)) for x, y in pts], fill=255)
    return np.array(m) > 0

def poly(img, pts, col, outline=None):
    m = mask_poly(pts)
    img[m] = col
    if outline is not None:
        edge_of(img, m, outline)
    return m

def edge_of(img, m, col):
    e = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
    img[e] = col

def outline_out(img, m, col):
    """마스크 바깥 1칸 테두리."""
    d = (np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)) & ~m
    img[d] = col

def ell_mask(cx, cy, rx, ry):
    return ((XX + 0.5 - cx) / max(0.5, rx)) ** 2 + ((YY + 0.5 - cy) / max(0.5, ry)) ** 2 <= 1

def ellipse(img, cx, cy, rx, ry, col, outline=None):
    m = ell_mask(cx, cy, rx, ry); img[m] = col
    if outline is not None: edge_of(img, m, outline)
    return m

def line(img, x0, y0, x1, y1, col, w=1):
    n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    for i in range(n):
        u = i / max(1, n - 1); x, y = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
        for a in range(w):
            for b in range(w):
                put(img, x + a - w // 2, y + b - w // 2, col)

def ring(img, cx, cy, R, col, step=1.0):
    n = int(2 * math.pi * R / step) + 8
    for k in range(n):
        a = k / n * 2 * math.pi; put(img, cx + R * math.cos(a), cy + R * math.sin(a), col)

def shade_ball(img, cx, cy, R, rmp, light=(-0.6, -0.55)):
    """디더 없는 단계 명암 공 + 외곽선."""
    m = ell_mask(cx, cy, R, R)
    X = (XX + 0.5 - cx) / R; Y = (YY + 0.5 - cy) / R
    Z = np.sqrt(np.clip(1 - X * X - Y * Y, 0, 1))
    sh = np.clip(X * light[0] + Y * light[1] + Z * 0.65, 0, 1)
    k = np.clip((sh * len(rmp)).astype(int), 0, len(rmp) - 1)
    img[m] = np.array(rmp)[k][m]
    outline_out(img, m, OUT)
    return m

CLOUDR = ramp('2a2c44', '3e4260', '565c80', '7a82a4')
def cloud(img, cx, cy, w, t=0.0, rmp=CLOUDR, seed=1, flash=0.0):
    """뭉게 먹구름: 원 여러 개 + 아래 평평, 위쪽 밝게. flash>0 이면 속에서 번쩍."""
    r = np.random.default_rng(seed)
    blobs = []
    n = max(3, int(w / 10))
    for i in range(n):
        u = i / (n - 1)
        bx = cx - w / 2 + u * w + r.normal(0, 2)
        rr = (6 + r.random() * 6) * (1 - abs(u - 0.5) * 0.8) * w / 60 + 4
        by = cy - rr * 0.4 + math.sin(t * 0.8 + i) * 0.8
        blobs.append((bx, by, rr))
    m = np.zeros((H, W), bool); top = np.zeros((H, W), bool)
    for (bx, by, rr) in blobs:
        mm = ell_mask(bx, by, rr, rr * 0.85); m |= mm
        top |= ell_mask(bx - rr * 0.25, by - rr * 0.3, rr * 0.7, rr * 0.55)
    m &= (YY < cy + 6)
    rm = np.array(rmp)
    img[m] = rm[1]
    img[m & top] = rm[2]
    img[m & ell_mask(cx - w * 0.2, cy - w * 0.12, w * 0.25, w * 0.1)] = rm[3]
    img[m & (YY > cy + 2)] = rm[0]
    if flash > 0:
        fl = m & ell_mask(cx + w * 0.1, cy, w * 0.5, w * 0.25)
        img[fl] = img[fl] * (1 - flash) + c('d8d8ff') * flash
    outline_out(img, m, c('12121e'))
    return m

def bolt_path(x0, y0, x1, y1, seed, rough=6.0, steps=14):
    r = np.random.default_rng(seed); pts = [(x0, y0)]
    for i in range(1, steps):
        u = i / steps
        pts.append((x0 + (x1 - x0) * u + r.normal(0, rough), y0 + (y1 - y0) * u + r.normal(0, 1)))
    pts.append((x1, y1)); return pts

def bolt(img, x0, y0, x1, y1, seed, a=1.0, branches=2, core=c('ffffff'), glow=c('9ab8ff'), rough=6.0):
    if a <= 0: return
    seed = int(seed) % 1000003
    pts = bolt_path(x0, y0, x1, y1, seed, rough)
    segs = [pts]
    r = np.random.default_rng(seed + 7)
    for b in range(branches):
        i = int(2 + r.random() * (len(pts) - 5)); bx, by = pts[i]
        segs.append(bolt_path(bx, by, bx + r.normal(0, 18), by + 18 + r.random() * 20, seed + 11 * b, rough * 0.7, 6))
    for k, s in enumerate(segs):
        for (p, q) in zip(s, s[1:]):
            line(img, p[0], p[1], q[0], q[1], glow * a + img[int(min(H - 1, max(0, p[1]))), int(min(W - 1, max(0, p[0])))] * (1 - a), w=3 if k == 0 else 1)
        for (p, q) in zip(s, s[1:]):
            line(img, p[0], p[1], q[0], q[1], core, w=1)

def glow_disc(img, cx, cy, R, col, a=0.5):
    """빛 번짐을 단계 고리로(디더 없이)."""
    for k, f in enumerate((1.0, 0.7, 0.45)):
        m = ell_mask(cx, cy, R * f, R * f)
        img[m] = img[m] * (1 - a * (0.35 + 0.3 * k)) + np.array(col) * a * (0.35 + 0.3 * k)

def digits_counter(v, nd=0):
    return f'{v:,.{nd}f}'

def thermo(img, x, y_top, h, frac, col=c('ff4a3a')):
    """세로 온도계: 유리관 + 구 + 채움."""
    rect(img, x - 3, y_top, x + 4, y_top + h, OUT)
    rect(img, x - 2, y_top + 1, x + 3, y_top + h, c('dfe8f0'))
    fh = int((h - 4) * max(0, min(1, frac)))
    rect(img, x - 1, y_top + h - fh, x + 2, y_top + h + 2, col)
    ellipse(img, x + 0.5, y_top + h + 4, 5, 5, col, outline=OUT)
    put(img, x - 1, y_top + h + 2, c('ffd0c0'))
    for k in range(1, 6):
        put(img, x + 4, y_top + h - k * h / 6, OUT); put(img, x + 5, y_top + h - k * h / 6, OUT)

def clock(img, cx, cy, R, marks=12, hand=0.0, hand2=None, face=c('f4f0e0'), rim=c('c8a040')):
    ellipse(img, cx, cy, R + 2, R + 2, rim, outline=OUT)
    ellipse(img, cx, cy, R, R, face)
    ellipse(img, cx + R * 0.15, cy + R * 0.2, R * 0.85, R * 0.8, face * 0.92)
    ellipse(img, cx, cy, R, R, face) if False else None
    for k in range(marks):
        a = k / marks * 2 * math.pi - math.pi / 2
        for d in (R - 3, R - 2):
            put(img, cx + d * math.cos(a), cy + d * math.sin(a), OUT)
    def hd(ang, L, col, w):
        a = ang - math.pi / 2; line(img, cx, cy, cx + L * math.cos(a), cy + L * math.sin(a), col, w)
    if hand2 is not None: hd(hand2, R * 0.5, c('2a2a3a'), 2)
    hd(hand, R * 0.8, c('d02a2a'), 1)
    ellipse(img, cx, cy, 1.5, 1.5, OUT)

def sparkle(img, x, y, ph, col=c('ffffff')):
    s = int(1 + 2 * abs(math.sin(ph)))
    for k in range(-s, s + 1):
        put(img, x + k, y, col); put(img, x, y + k, col)

def stars(img, t, n=70, seed=3, ymax=H, drift=0.0):
    r = np.random.default_rng(seed)
    for _ in range(n):
        x, y, b, ph = r.random() * W, r.random() * ymax, r.random(), r.random() * 6.28
        tw = 0.5 + 0.5 * math.sin(t * 3 + ph)
        xx = int((x - t * drift * (0.3 + b)) % W)
        col = c('ffffff') if tw * b > 0.5 else (c('7a7ab8') if b > 0.3 else c('34346a'))
        if int(y) < H: img[int(y), xx] = col

def text_w(s):
    """글자층 기준 1배 폭(px)."""
    d = ImageDraw.Draw(Image.new('L', (4, 4)))
    return d.textlength(s, font=UNI)

def smooth_cols(cols, n):
    """색 몇 개를 n단계로 나눔(넓은 띠 대신 얇은 단계)."""
    cols = [np.array(x, float) for x in cols]; out = []
    for i in range(n):
        f = i / max(1, n - 1) * (len(cols) - 1); k = min(len(cols) - 2, int(f))
        out.append(mix(cols[k], cols[k + 1], f - k))
    return out

MARSR = ramp('3a160c', '6a2a14', '9a4422', 'c86a38', 'e89a60')
def rover(img, x, y, s=1, t=0.0, mast=0.0):
    """옆모습 화성 탐사차(바퀴 6개, 몸통, 기둥 카메라, 뒤 RTG). x,y = 바퀴 바닥 가운데."""
    def R(x0, y0, x1, y1, col):
        rect(img, x + x0 * s, y + y0 * s, x + x1 * s, y + y1 * s, col)
    # 바퀴 + 다리(로커 보기)
    for k, wx in enumerate((-14, -2, 11)):
        bob = (math.sin(t * 6 + k * 1.7) > 0.6) * 1
        R(wx - 4, -8 - bob, wx + 4, 0 - bob, c('1a1a20'))
        R(wx - 3, -7 - bob, wx + 3, -1 - bob, c('5a5a64'))
        R(wx - 1, -5 - bob, wx + 1, -3 - bob, c('a8a8b0'))
        rr = int(t * 8 + k) % 3
        R(wx - 3 + rr * 2, -7 - bob, wx - 2 + rr * 2, -1 - bob, c('3a3a44'))
    R(-14, -12, 12, -10, c('8a8a94')); R(-15, -11, -13, -7, c('8a8a94')); R(10, -11, 12, -7, c('8a8a94')); R(-3, -11, -1, -7, c('8a8a94'))
    # 몸통
    R(-17, -20, 14, -12, c('e8e8ec')); R(-17, -20, 14, -18, c('ffffff')); R(-17, -14, 14, -12, c('a8a8b4'))
    R(-12, -18, -4, -14, c('d8a030')); R(-11, -18, -5, -16, c('ffd060'))
    # RTG(뒤)
    R(-22, -22, -16, -12, c('5a5a64')); R(-21, -22, -19, -12, c('8a8a94'))
    for k in range(3): R(-23, -21 + k * 3, -22, -20 + k * 3, c('3a3a44'))
    # 기둥 + 카메라 머리
    R(8, -34, 10, -20, c('c8c8d0'))
    hx = 6 + int(round(math.sin(mast) * 1))
    R(hx - 1, -38, hx + 7, -33, c('e8e8ec')); R(hx - 1, -34, hx + 7, -33, c('a8a8b4'))
    R(hx + 4, -37, hx + 6, -35, c('2a3a5a')); R(hx, -37, hx + 2, -35, c('2a3a5a'))
    # 안테나 접시
    R(-8, -26, -2, -24, c('d8d8e0')); R(-6, -24, -4, -20, c('a8a8b4'))
    # 로봇 팔
    R(14, -18, 22, -16, c('c8c8d0')); R(20, -16, 22, -10, c('c8c8d0')); R(19, -11, 24, -8, c('8a8a94'))

def mars_ground(img, t, top=230, scroll=0.0, seed=4):
    vgrad(img, smooth_cols([c('2a1a22'), c('6a3e34'), c('b07858')], 14), 0, top)
    vgrad(img, smooth_cols([MARSR[3], MARSR[2], MARSR[1]], 10), top, H)
    r = np.random.default_rng(seed)
    for k in range(40):
        x = (r.random() * W * 2 - scroll * (0.5 + 0.5 * (k % 3) / 2)) % (W + 20) - 10
        y = top + 4 + r.random() * (H - top - 4)
        sz = 1 + int(r.random() * 3 * (y - top) / (H - top))
        rect(img, x, y, x + sz + 1, y + sz, MARSR[1]); rect(img, x, y, x + sz, y + 1, MARSR[4])
    # 먼 언덕
    for x in range(W):
        hy = top - 6 - 5 * math.sin((x + scroll * 0.2) * 0.04) - 3 * math.sin((x + scroll * 0.2) * 0.11 + 2)
        rect(img, x, hy, x + 1, top, MARSR[2])
        put(img, x, hy, MARSR[3])
