"""만약에 #10~#16 공용 그림 도구(이 작업자 전용). whatif_core 는 고치지 않고 여기서만 보탠다."""
import math, numpy as np
from PIL import Image, ImageDraw
from whatif_core import *
from render_whatif import UNI

def tw(s, scale=1):
    return UNI.getlength(s) * scale

def label(ctx, s, ix, iy, col=WHITE, scale=1, align='c'):
    """그림 좌표(ix, iy)에 글자를 붙인다. align c=가운데 l=왼쪽 끝 r=오른쪽 끝. 화면 밖으로 안 나가게 민다."""
    w = tw(s, scale); X = ix * 1.5
    x = X - w / 2 if align == 'c' else (X if align == 'l' else X - w)
    x = max(3, min(267 - w, x))
    if scale != 1: x -= 2 * scale
    col = tuple(int(v) for v in col)
    ctx.text(s, iy * 1.5 - 8 * scale, col, scale, center=False, x=x)

def line(img, x0, y0, x1, y1, col, dash=0, ph=0):
    n = int(math.ceil(max(abs(x1 - x0), abs(y1 - y0)) * 1.2)) + 2
    for i in range(n):
        if dash and ((int(i / 1.2) + ph) // dash) % 2: continue
        u = i / max(1, n - 1); put(img, x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, col)

def thick(img, x0, y0, x1, y1, col, w=2):
    for k in range(w):
        for j in range(w):
            line(img, x0 + k, y0 + j, x1 + k, y1 + j, col)

def circ(img, cx, cy, r, col, flat=1.0, a0=0, a1=360, dash=0, ph=0):
    n = max(12, int(r * 7))
    for i in range(n):
        a = math.radians(a0 + (a1 - a0) * i / n)
        if dash and ((i + ph) // dash) % 2: continue
        put(img, cx + r * math.cos(a), cy + r * flat * math.sin(a), col)

def fill_circle(img, cx, cy, r, col):
    y0, y1 = max(0, int(cy - r - 1)), min(H, int(cy + r + 2)); x0, x1 = max(0, int(cx - r - 1)), min(W, int(cx + r + 2))
    if y0 >= y1 or x0 >= x1: return
    m = (XX[y0:y1, x0:x1] + 0.5 - cx) ** 2 + (YY[y0:y1, x0:x1] + 0.5 - cy) ** 2 <= r * r
    img[y0:y1, x0:x1][m] = col

def glow(img, cx, cy, r, col, a=0.6, steps=4):
    """단계 있는 빛무리(디더 없이 3~4겹 동심원)."""
    col = np.asarray(col, float)
    y0, y1 = max(0, int(cy - r - 1)), min(H, int(cy + r + 2)); x0, x1 = max(0, int(cx - r - 1)), min(W, int(cx + r + 2))
    if y0 >= y1 or x0 >= x1: return
    d = np.sqrt((XX[y0:y1, x0:x1] + 0.5 - cx) ** 2 + (YY[y0:y1, x0:x1] + 0.5 - cy) ** 2) / r
    k = np.floor((1 - np.clip(d, 0, 1)) * steps) / steps
    al = (k * a)[..., None]
    sub = img[y0:y1, x0:x1]
    img[y0:y1, x0:x1] = sub * (1 - al) + col * al

def poly(img, pts, col, outline=None):
    im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im)
    d.polygon([(float(x), float(y)) for x, y in pts], fill=255, outline=255 if outline is None else 0)
    m = np.array(im) > 0
    img[m] = col
    if outline is not None:
        im2 = Image.new('L', (W, H), 0); ImageDraw.Draw(im2).polygon([(float(x), float(y)) for x, y in pts], outline=255)
        img[np.array(im2) > 0] = outline

def band_sky(img, y0, y1, cols):
    """단색 띠 하늘(디더 없음)."""
    n = len(cols)
    for y in range(max(0, int(y0)), min(H, int(y1))):
        k = min(n - 1, int((y - y0) / max(1, (y1 - y0)) * n)); img[y] = cols[k]

def stars(img, t, n=90, seed=3, y0=0, y1=H, drift=1.5, bright=1.0):
    r = np.random.default_rng(seed)
    for i in range(n):
        x, y, b, ph = r.random() * W, y0 + r.random() * (y1 - y0), r.random(), r.random() * 6.28
        xx = int((x - t * drift * (0.3 + b)) % W)
        tw_ = (0.5 + 0.5 * math.sin(t * 3 + ph)) * b * bright
        img[int(y), xx] = c('ffffff') if tw_ > 0.5 else (c('7a7ab8') if tw_ > 0.25 else c('2e2e60'))

def ttime(sec):
    """초 -> 짧은 시간 글자(영어)."""
    if sec < 60: return f'{sec:.2f} s'
    if sec < 3600: m, s = divmod(int(sec), 60); return f'{m} min {s:02d} s'
    h, rem = divmod(int(sec), 3600); return f'{h} h {rem // 60:02d} min'

def ttime_ko(sec):
    if sec < 60: return f'{sec:.2f}초'
    if sec < 3600: m, s = divmod(int(sec), 60); return f'{m}분 {s:02d}초'
    h, rem = divmod(int(sec), 3600); return f'{h}시간 {rem // 60:02d}분'

def shake(ctx, amp):
    if amp <= 0: return
    dx = int(round(math.sin(ctx.t * 61) * amp)); dy = int(round(math.cos(ctx.t * 47) * amp))
    ctx.img[:] = np.roll(np.roll(ctx.img, dx, 1), dy, 0)

def sparks(img, cx, cy, u, n=30, v=60, seed=1, cols=None, g=40):
    cols = cols or [c('fff4b0'), c('ffc840'), c('ff8a10')]
    r = np.random.default_rng(seed)
    for k in range(n):
        a, s = r.random() * 6.28, v * (0.3 + r.random())
        x = cx + s * u * math.cos(a); y = cy + s * u * math.sin(a) + g * u * u
        put(img, x, y, cols[k % len(cols)])

def person_big(img, x, y, shirt, ph=0.0, s=3):
    draw_person(img, x, y, shirt, ph, 0.0, 1.0, s)

CRUSTR = ramp('3a2414', '6a4428', '8a5a34')
MANTR = ramp('6a1a08', '9a2a0a', 'c0400e', 'd85a14', 'e87a20')
OCORR = ramp('c86a10', 'e88a18', 'f8b030', 'ffd060')
ICORR = ramp('ffe080', 'fff0b0', 'fffae0', 'ffffff')
LAYER_F = (1.0, 0.975, 3480 / 6371, 1220 / 6371)   # 지각(과장), 맨틀, 외핵, 내핵 경계 비율
def earth_cut(img, cx, cy, R, rot, t, a0=-90.0, a1=0.0, globe_on=True):
    """지구 단면(쐐기 잘라냄). a0~a1: 화면 각도(도, 0=오른쪽, -90=위)."""
    if globe_on: globe(img, cx, cy, R, rot, t=t)
    y0, y1 = max(0, int(cy - R - 1)), min(H, int(cy + R + 2)); x0, x1 = max(0, int(cx - R - 1)), min(W, int(cx + R + 2))
    if y0 >= y1 or x0 >= x1: return
    X = XX[y0:y1, x0:x1] + 0.5 - cx; Y = YY[y0:y1, x0:x1] + 0.5 - cy
    d = np.sqrt(X * X + Y * Y) / R; ang = np.degrees(np.arctan2(Y, X))
    m = (d <= 1) & (ang >= a0) & (ang <= a1)
    out = img[y0:y1, x0:x1].copy()
    f = d
    cr = (f > LAYER_F[1]); ma = (f <= LAYER_F[1]) & (f > LAYER_F[2]); oc = (f <= LAYER_F[2]) & (f > LAYER_F[3]); ic = f <= LAYER_F[3]
    k = np.clip(((LAYER_F[1] - f) / (LAYER_F[1] - LAYER_F[2]) * 5).astype(int), 0, 4)
    out[m & ma] = MANTR[4 - k[m & ma]]
    k2 = np.clip(((LAYER_F[2] - f) / (LAYER_F[2] - LAYER_F[3]) * 4 + 0.6 * np.sin(ang / 9 + t * 3 + f * 30) * 0.5).astype(int), 0, 3)
    out[m & oc] = OCORR[k2[m & oc]]
    k3 = np.clip(((LAYER_F[3] - f) / LAYER_F[3] * 4).astype(int), 0, 3)
    out[m & ic] = ICORR[k3[m & ic]]
    out[m & cr] = CRUSTR[np.clip((d[m & cr] - LAYER_F[1]) / (1 - LAYER_F[1]) * 3, 0, 2).astype(int)]
    for lf in LAYER_F[2:]:
        b = m & (np.abs(f - lf) < 0.6 / R)
        out[b] = out[b] * 0.6
    edge = (d <= 1) & ((np.abs(ang - a0) < 40 / (d * R + 1)) | (np.abs(ang - a1) < 40 / (d * R + 1))) & m
    out[edge] = out[edge] * 0.75
    img[y0:y1, x0:x1] = out

def black_hole(img, cx, cy, r, t, ring=True, lens=True, seed=12, nstars=260):
    """블랙홀: 렌즈로 휜 별 + 빛 고리(광자 고리) + 검은 그림자."""
    if lens:
        rr = np.random.default_rng(seed)
        for i in range(nstars):
            a, dd = rr.random() * 6.283, r * (1.1 + rr.random() * 5)
            d2 = dd + r * r * 1.4 / dd
            aa = a + t * 0.12 * (r / dd) ** 1.2
            col = c('ffffff') if rr.random() > 0.6 else c('8a8ad8')
            put(img, cx + d2 * math.cos(aa), cy + d2 * math.sin(aa), col)
    if ring:
        glow(img, cx, cy, r * 2.0, c('ff9a40'), 0.35, 4)
        for k, col in enumerate([c('7a3010'), c('ff9a40'), c('ffe8b0'), c('ffffff')]):
            circ(img, cx, cy, r * 1.25 + 1.5 - k * 0.5, col)
    fill_circle(img, cx, cy, r * 1.15, c('000000'))
