"""비트 사이언스 채널 이미지: 배너 2560x1440(가운데 안전 영역 1546x423), 프로필 800x800. 도트 그림 x8."""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import render_whatif as rw
c = rw.c
UNI = ImageFont.truetype('/usr/share/fonts/opentype/unifont/unifont.otf', 16)
BG0, BG1 = c('041a20'), c('07303a')       # 깊은 청록(비트 머신 보라·블록sull 회색과 다름)
LIME, CORAL, CYAN = c('b8ff3c'), c('ff5a5a'), c('6ae8ff')

def setup(W, H):
    rw.W, rw.H = W, H
    rw.YY, rw.XX = np.mgrid[0:H, 0:W]
    rw.THR = np.tile(rw.BAYER, (H // 4 + 1, W // 4 + 1))[:H, :W]

def background(W, H, seed=3):
    img = np.zeros((H, W, 3))
    g = (rw.YY / H)[..., None]
    k = np.clip(g * 3 + rw.THR[..., None] * 0.9 - 0.45, 0, 3).astype(int)[..., 0]
    ramp = np.array([BG1, (BG0 + BG1) / 2, BG0, c('03121a')])
    img[:] = ramp[k]
    # 옅은 모눈(과학 노트 느낌)
    grid = ((rw.XX % 16 == 0) | (rw.YY % 16 == 0))
    img[grid] = img[grid] * 0.75 + c('0e4a56') * 0.25
    r = np.random.default_rng(seed)
    for _ in range(int(W * H / 180)):
        x, y, b = int(r.random() * W), int(r.random() * H), r.random()
        img[y, x] = c('ffffff') if b > 0.85 else (c('7ab8c8') if b > 0.5 else c('2a6a78'))
    return img

def put(img, x, y, col):
    H, W = img.shape[:2]
    if 0 <= x < W and 0 <= y < H: img[int(y), int(x)] = col

def disc(img, cx, cy, R, ramp, light=(-0.6, -0.5)):
    for yy in range(int(-R) - 1, int(R) + 2):
        for xx in range(int(-R) - 1, int(R) + 2):
            d = math.hypot(xx, yy)
            if d <= R:
                z = math.sqrt(max(0, 1 - (d / R) ** 2))
                sh = max(0, (xx / R) * light[0] + (yy / R) * light[1] + z * 0.6)
                k = min(len(ramp) - 1, int(sh * (len(ramp) - 0.2) + rw.THR[int(cy + yy) % rw.H, int(cx + xx) % rw.W] * 0.9))
                put(img, cx + xx, cy + yy, ramp[k])

def moon(img, cx, cy, R):
    disc(img, cx, cy, R, rw.ramp('2a2a30', '5a5860', '8a8890', 'b8b6bc', 'e8e6ea'))
    r = np.random.default_rng(int(cx))
    for _ in range(int(R)):
        a, d = r.random() * 6.28, r.random() * R * 0.75; cr = 1 + int(r.random() * R / 5)
        for yy in range(-cr, cr + 1):
            for xx in range(-cr, cr + 1):
                if xx * xx + yy * yy <= cr * cr:
                    x, y = int(cx + d * math.cos(a) + xx), int(cy + d * math.sin(a) + yy)
                    if 0 <= x < rw.W and 0 <= y < rw.H: img[y, x] = img[y, x] * 0.8

def saturn(img, cx, cy, R):
    for a in np.linspace(0, 2 * math.pi, 400):
        for rr in np.linspace(R * 1.4, R * 2.1, 7):
            x, y = cx + rr * math.cos(a), cy + rr * math.sin(a) * 0.3
            if math.sin(a) < 0: put(img, x, y, c('c8b080') if int(rr) % 3 else c('8a7450'))
    disc(img, cx, cy, R, rw.ramp('3a2a14', '7a5a2a', 'b8904a', 'dcbc78', 'f4e0a8'))
    for a in np.linspace(0, 2 * math.pi, 400):
        for rr in np.linspace(R * 1.4, R * 2.1, 7):
            x, y = cx + rr * math.cos(a), cy + rr * math.sin(a) * 0.3
            if math.sin(a) >= 0: put(img, x, y, c('e8d4a4') if int(rr) % 3 else c('a8905a'))

def comet(img, x, y, L):
    for i in range(L):
        t = i / L
        col = c('ffffff') * (1 - t) + BG1 * t
        put(img, x + i, y + i * 0.45, col); put(img, x + i, y + i * 0.45 + 1, col * 0.7 + BG1 * 0.3)
    disc(img, x, y, 2, rw.ramp('6ae8ff', 'c8f8ff', 'ffffff'))

def atom(img, cx, cy, R):
    for k in range(3):
        th = k * math.pi / 3
        for a in np.linspace(0, 2 * math.pi, 220):
            ex, ey = R * math.cos(a), R * 0.36 * math.sin(a)
            put(img, cx + ex * math.cos(th) - ey * math.sin(th), cy + ex * math.sin(th) + ey * math.cos(th), CYAN * 0.8)
        a = 1.3 + k * 2
        ex, ey = R * math.cos(a), R * 0.36 * math.sin(a)
        disc(img, cx + ex * math.cos(th) - ey * math.sin(th), cy + ex * math.sin(th) + ey * math.cos(th), 1.5, rw.ramp('b8ff3c', 'ffffff'))
    disc(img, cx, cy, R * 0.22, rw.ramp('8a1a1a', 'ff5a5a', 'ffb0a0'))

def flask(img, cx, cy, s):
    for yy in range(-s * 2, s * 2 + 1):
        w = s * 0.35 if yy < 0 else s * (0.35 + 0.65 * yy / (s * 2))
        for xx in range(int(-w), int(w) + 1):
            edge = abs(abs(xx) - int(w)) < 1 or yy == s * 2
            col = c('d8f4ff') if edge else (LIME * (0.75 + 0.25 * ((xx + yy) % 3 == 0)) if yy > s * 0.4 else c('0c3a44'))
            put(img, cx + xx, cy + yy, col)
    for k in range(3):
        disc(img, cx + (k - 1) * 3, cy - s * 2 - 3 - k * 3, 1.2, rw.ramp('b8ff3c', 'f0ffc0'))

QM = ['.###.', '#...#', '....#', '...#.', '..#..', '.....', '..#..']
def qmark(img, cx, cy, sc=1, col=None):
    col = c('0a2a10') if col is None else col
    for j, row in enumerate(QM):
        for i, ch in enumerate(row):
            if ch == '#':
                for a in range(sc):
                    for b in range(sc):
                        put(img, cx - 2.5 * sc + i * sc + a, cy - 3.5 * sc + j * sc + b, col)

def wave(img, y0, x0, x1, amp, ph=0.0, col=None):
    col = LIME if col is None else col
    for x in range(int(x0), int(x1)):
        u = (x - x0) / max(1, x1 - x0)
        env = math.sin(math.pi * u) ** 0.6
        yv = y0 + amp * env * math.sin(x * 0.42 + ph) * (0.6 + 0.4 * math.sin(x * 0.07))
        put(img, x, yv, col); put(img, x, yv + 1, col * 0.55 + BG0 * 0.45)

def text_layer(size, items):
    lay = Image.new('RGBA', size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for (s, x, y, col, scale, center) in items:
        w = d.textlength(s, font=UNI)
        tmp = Image.new('RGBA', (int(w) + 6, 22), (0, 0, 0, 0)); td = ImageDraw.Draw(tmp)
        for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1), (1, 1), (2, 2), (1, 2), (2, 1)]:
            td.text((2 + dx, 2 + dy), s, font=UNI, fill=(2, 14, 18, 255))
        td.text((2, 2), s, font=UNI, fill=tuple(int(v) for v in col) + (255,))
        tmp = tmp.resize((tmp.width * scale, tmp.height * scale), Image.NEAREST)
        lay.alpha_composite(tmp, (int(x - tmp.width / 2) if center else int(x), int(y)))
    return lay

def banner(out):
    W, H = 320, 180; setup(W, H)
    img = background(W, H)
    # 안전 영역: 가운데 193x53 (y 63~117)
    # 바깥 장식(TV·PC에서만 보임)
    moon(img, 262, 34, 9); saturn(img, 44, 140, 7); comet(img, 20, 22, 26); atom(img, 292, 146, 12); flask(img, 30, 72, 5)
    for (x, y) in [(84, 28), (236, 150), (140, 160), (196, 20)]:
        put(img, x, y, c('ffffff')); put(img, x - 1, y, c('6ab0c0')); put(img, x + 1, y, c('6ab0c0')); put(img, x, y - 1, c('6ab0c0')); put(img, x, y + 1, c('6ab0c0'))
    # 지구(안전 영역 왼쪽)
    GX = 96
    rw.globe(img, GX, 90, 22, 127 - 25, seoul=False, t=0.0)
    # 지구를 도는 비트 파형 고리
    for a in np.linspace(0, 2 * math.pi, 700):
        rr = 30 + 1.8 * math.sin(a * 18)
        x, y = GX + rr * math.cos(a), 90 + rr * math.sin(a) * 0.32
        if math.sin(a) > 0 or math.hypot(x - GX, (y - 90)) > 22: put(img, x, y, LIME); put(img, x, y + 1, LIME * 0.5 + BG0 * 0.5)
    # 물음표 배지
    disc(img, GX + 19, 71, 7, rw.ramp('5a8a10', '8ad020', 'b8ff3c', 'e8ffb0'))
    qmark(img, GX + 19, 71)
    # 아래 비트 파형(안전 영역 밖 가로)
    wave(img, 172, 0, W, 4, 0.3, c('1e6a74'))
    art = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((1280, 720), Image.NEAREST).convert('RGBA')
    # 글자(1280x720 위, 안전 영역 = 가운데 773x212: x 253~1027, y 254~466)
    lay = text_layer((1280, 720), [
        ('비트 사이언스', 770, 282, (240, 248, 255), 4, True),
        ('‘만약에’를 도트로 보는 과학', 770, 396, LIME, 2, True),
    ])
    art.alpha_composite(lay)
    d = ImageDraw.Draw(art); d.rectangle([600, 382, 940, 386], fill=(255, 90, 90, 255))
    art.convert('RGB').resize((2560, 1440), Image.NEAREST).save(out)

def profile(out):
    W, H = 100, 100; setup(W, H)
    img = background(W, H, 7)
    rw.globe(img, 50, 52, 30, 127 - 25, seoul=False, t=0.0)
    for a in np.linspace(0, 2 * math.pi, 900):
        rr = 39 + 2.2 * math.sin(a * 16)
        x, y = 50 + rr * math.cos(a), 52 + rr * math.sin(a) * 0.34
        if math.sin(a) > 0 or math.hypot(x - 50, y - 52) > 30: put(img, x, y, LIME); put(img, x, y + 1, LIME * 0.5 + BG0 * 0.5)
    disc(img, 74, 26, 10, rw.ramp('5a8a10', '8ad020', 'b8ff3c', 'e8ffb0'))
    qmark(img, 74, 26, 2)
    art = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((400, 400), Image.NEAREST).convert('RGBA')
    art.convert('RGB').resize((800, 800), Image.NEAREST).save(out)

if __name__ == '__main__':
    o = os.path.join(HERE, 'channel'); os.makedirs(o, exist_ok=True)
    banner(os.path.join(o, 'beatscience_banner.png')); profile(os.path.join(o, 'beatscience_profile.png')); print('ok')
