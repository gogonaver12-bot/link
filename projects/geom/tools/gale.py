# 바람 검사 게일 (핀 자리): 전투 그림·각성(오라) 그림·컷인 그림
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mkit import *
from PIL import Image, ImageDraw
import numpy as np
def tex_strand(ang=0.6, per=3.2, amt=1.0):
    def f(s, a, b):
        v = (s.xx * np.cos(ang) + s.yy * np.sin(ang)) % per
        return -amt * (v < 0.9) + 0.5 * ((v > 1.6) & (v < 2.1))
    return f

M = {
 'hair': dict(ramp=['#0c2620', '#174436', '#256a52', '#38906e', '#5cb890', '#9ee0bc'], spec='#e6fff2', spec_t=0.95, out='#06140f'),
 'skin': dict(ramp=['#c47c6a', '#eaa890', '#f8ceb4', '#ffe8d6'], amb=0.55, out='#5a2a24', noao=True, noline=True),
 'white': dict(ramp=['#3a4256', '#66708a', '#a0aac0', '#d4dcea', '#f6f9ff'], amb=0.35, out='#1a1e2a'),
 'green': dict(ramp=['#08221a', '#0f3a28', '#185836', '#247846', '#3a9a58', '#66c070'], out='#04120c'),
 'gold': dict(ramp=['#3a2408', '#7a5214', '#c08a26', '#ecc254', '#fff0a0'], spec='#ffffff', out='#1e1204'),
 'boot': dict(ramp=['#1e120c', '#3e2616', '#603c22', '#86582e', '#aa7a44'], out='#0e0806'),
 'steel': dict(ramp=['#1c2030', '#3a4258', '#6a7690', '#a6b2c8', '#e0e8f4'], spec='#ffffff', out='#0a0c14'),
 'wind': dict(ramp=['#9ef0c8'], out='#1a5a40'),
 'windw': dict(ramp=['#e8fff4'], out='#3a8a66'),
 'scarf': dict(ramp=['#0a2a2a', '#124444', '#1c6460', '#2a8a7e', '#46b09a'], out='#041414'),
 'leaf': dict(ramp=['#2a6a2a', '#4aa040', '#8ad86a'], out='#0a2a0a'),
}
EYE_L = ['.dddd..', 'dddddd.', 'dIWggdk', 'dWgggd.', '.hppgh.', '.llllh.', '..rrr..']
EYE_R = ['.ddd.', 'ddddd', 'dWggd', 'dgpgd', 'hlllh', '.rr..']
EP = {'d': '#1a1018', 'k': '#2a1a20', 'I': '#0e3a2c', 'W': '#ffffff', 'g': '#1e7a52', 'h': '#2c9e66', 'p': '#06180f', 'l': '#62d494', 'r': '#b87a70'}

def body(c, aura=False):
    h, sk, wh, gr, go, bo, st, sc = (M[k] for k in ('hair', 'skin', 'white', 'green', 'gold', 'boot', 'steel', 'scarf'))
    # 바람에 날리는 목도리 꼬리 (뒤)
    c.poly([(40, 50), (30, 46), (14, 50), (4, 44), (10, 56), (22, 58), (36, 56)], 0, sc, bevel=2)
    c.poly([(38, 54), (24, 60), (10, 66), (18, 70), (30, 64), (40, 58)], 1, sc, bevel=2)
    # 뒷머리 + 날리는 포니테일
    c.ell(45, 30, 17, 16, 2, h, tex=tex_strand(1.2, 3.5, 0.8))
    c.poly([(30, 26), (14, 22), (2, 30), (12, 32), (4, 40), (18, 38), (10, 50), (26, 42), (32, 36)], 3, h, bevel=3, tex=tex_strand(-0.35, 3.4, 1.0))
    c.poly([(28, 34), (16, 46), (22, 60), (30, 48), (34, 40)], 2.5, h, bevel=2.5)
    # 다리
    c.cap(42, 78, 39, 94, 3.6, 3.2, 6, wh); c.cap(53, 78, 57, 94, 3.6, 3.2, 5, wh)
    c.cap(39, 92, 38, 100, 4, 4, 9, bo); c.ell(36, 102, 6, 2.6, 10, bo)
    c.cap(57, 92, 58, 100, 4, 4, 8, bo); c.ell(60, 102, 6, 2.6, 9, bo)
    c.cap(35, 92, 43, 92, 1.2, 1.2, 12, go); c.cap(53, 92, 62, 92, 1.2, 1.2, 11, go)
    # 뒷팔
    c.cap(37, 58, 30, 70, 3.2, 2.8, 7, wh); c.ell(29, 72, 3, 3, 9, sk)
    # 치마 (초록, 흰 단)
    c.poly([(36, 66), (58, 66), (66, 84), (58, 82), (52, 86), (46, 82), (40, 86), (32, 82), (28, 84)], 10, gr, bevel=3, tex=lambda s,a,b: -1.0 * (np.sin(np.arctan2(s.xx - 47, s.yy - 50) * 22) > 0.6))
    c.poly([(28, 84), (32, 82), (40, 86), (46, 82), (52, 86), (58, 82), (66, 84), (66, 86), (58, 84.5), (52, 88), (46, 84.5), (40, 88), (32, 84.5), (28, 86)], 11, wh, bevel=1)
    # 몸통
    c.ell(47, 60, 10.5, 9, 12, wh, tex=lambda s,a,b: -1.0 * (np.sin((s.xx - 47) * 0.9 + s.yy * 0.2) > 0.85))
    c.poly([(38, 54), (44, 54), (47, 66), (40, 68)], 15, gr, bevel=1.5); c.poly([(56, 54), (50, 54), (47, 66), (54, 68)], 15, gr, bevel=1.5)
    c.cap(37, 66, 57, 66, 1.8, 1.8, 18, bo); c.ell(47, 66, 2, 1.8, 20, go)
    c.poly([(52, 66), (57, 66), (57, 72), (52, 72)], 19, bo, bevel=1); c.cap(52.5, 67, 56.5, 67, 0.6, 0.6, 21, go)
    c.cap(40, 54, 54, 54, 0.8, 0.8, 16, go)
    # 목도리 (목)
    c.ell(47, 50, 10, 4.5, 22, sc, tex=lambda s,a,b: 0.8 * ((s.xx % 5) < 1.2))
    c.poly([(40, 50), (46, 51), (44, 60), (40, 58)], 23, sc, bevel=1.5)
    # 앞팔 + 검 (앞으로 겨눔)
    c.cap(55, 56, 63, 63, 3.2, 2.8, 24, wh); c.cap(63, 63, 70, 60, 2.8, 2.4, 25, wh)
    c.cap(65, 62, 68, 60.5, 3.3, 3.3, 25.5, go); c.cap(31, 68, 32, 70, 3.1, 3.1, 8.5, go)
    c.poly([(70, 57), (75, 60), (74, 61.5), (69, 59)], 27, go, bevel=1)                       # 코등이
    c.poly([(72, 57.5), (76, 60.5), (97, 39), (96, 35.5)], 28, st, bevel=0.9, tilt=(-0.3, -0.7))   # 칼날
    c.cap(73.5, 58, 96, 36.5, 0.5, 0.35, 30, M['wind'], glow=True)
    c.ell(71, 60, 3, 3, 29, sk)
    # 머리
    c.ell(47, 31, 15, 14, 20, sk, flat=0.8); c.ell(47, 41, 9, 5, 20.5, sk, flat=0.8)
    c.ell(47, 21, 16.5, 11, 23, h, tex=tex_strand(1.35, 3.2, 0.9))                                                           # 정수리 머리
    # 옆머리
    c.poly([(32, 26), (36, 30), (35, 48), (30, 44), (31, 36)], 26, h, bevel=2)
    c.poly([(62, 26), (58, 30), (59, 46), (63, 42), (63, 34)], 26, h, bevel=2)
    # 앞머리 (톱니)
    c.poly([(30, 30), (31, 18), (40, 12), (54, 12), (63, 20), (64, 30), (61, 25), (58, 29), (55, 22), (52, 28), (49, 21), (46, 28), (43, 21), (40, 28), (37, 22), (34, 29)], 27, h, bevel=2.5, tex=tex_strand(1.45, 3.0, 0.9))
    for k in range(15): c.px(36 + k, 15 + abs(k - 7) // 3, '#c8f4dc')
    c.poly([(44, 14), (50, 4), (52, 6), (49, 14)], 26, h, bevel=1.2)                         # 바람 머리카락
    # 머리띠 + 깃털
    c.cap(32, 20, 61, 17, 1.2, 1.2, 29, go)
    c.poly([(58, 18), (70, 8), (74, 10), (62, 20)], 30, M['white'], bevel=1.2); c.cap(59, 18, 72, 9, 0.4, 0.4, 31, M['leaf'], glow=True)
    # 얼굴
    c.pxs(37, 29, EYE_L, EP); c.pxs(51, 29, EYE_R, EP)
    for (x, y) in ((36, 38), (37, 38), (56, 38)): c.px(x, y, '#f4a8a4')
    for (x, y) in ((37, 26), (38, 26), (39, 25), (40, 25), (41, 25), (52, 25), (53, 25), (54, 26)): c.px(x, y, '#1e4a3a')
    c.px(49, 37, '#d88a78')
    c.px(47, 41, '#a0504a'); c.px(48, 41, '#a0504a'); c.px(49, 40, '#c06a60')
    if aura:
        pass

def hero():
    c = Canvas(98, 106, pad=2); body(c); return c.render()

def wing(c, sign=-1, z=-10):
    # 바람 날개: 깃털 여러 장
    for i in range(6):
        ang = -0.3 - i * 0.28; ln = 34 - i * 2
        x0, y0 = 40, 52; x1 = x0 + sign * np.cos(ang) * ln * -1; y1 = y0 + np.sin(ang) * ln
        c.cap(x0, y0, x1, y1, 4.5, 1.5, z + i * 0.1, M['white'])
        c.cap(x0, y0, x1, y1, 1.2, 0.4, z + 6 + i * 0.1, M['wind'], glow=True)

def aura():
    c = Canvas(132, 120, pad=2)
    c.xx, c.yy = c.xx - 17, c.yy - 12
    for side, cx in ((-1, 40), (1, 54)):
        for i in range(6):
            a0 = -np.pi / 2 + side * (0.5 + i * 0.25); ln = 58 - i * 4
            x1, y1 = cx + np.cos(a0) * ln, 50 + np.sin(a0) * ln
            c.cap(cx, 50, x1, y1, 6.5 - i * 0.4, 2.2, -30 + i * 0.5, M['white'], flat=0.3)
            c.cap(cx + np.cos(a0) * ln * 0.55, 50 + np.sin(a0) * ln * 0.55, x1, y1, 2.6, 1.2, -20 + i * 0.5, M['scarf'])
            c.cap(cx, 50, x1, y1, 0.8, 0.4, -12 + i * 0.5, M['wind'], glow=True)
    # 바람 고리 (머리 위)
    for k in range(18):
        t = k / 18 * 6.283; c.ell(47 + np.cos(t) * 14, 6 + np.sin(t) * 3.2, 1.3, 1.3, -5 if np.sin(t) < 0 else 60, M['wind'], glow=True)
    body(c, aura=True)
    for k in range(26):
        t = k / 26 * 6.283; r = 40 + (k % 3) * 3
        if np.sin(t) > -0.2: c.ell(47 + np.cos(t) * r, 80 + np.sin(t) * 10, 1.1, 1.1, 70 if np.sin(t) > 0 else -30, M['windw'], glow=True)
    return c.render()

def cut():
    W, H = 160, 200
    bg = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(bg)
    import numpy as np
    yy = np.mgrid[0:H, 0:W][0] / H; B = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16
    cols = np.array([[8, 20, 18], [12, 34, 30], [16, 52, 42], [22, 70, 54]])
    v = (1 - np.abs(yy - 0.55) * 1.6).clip(0, 0.999) * 3; i0 = v.astype(int); idx = np.clip(i0 + ((v - i0) > B[np.arange(H)[:, None] % 4, np.arange(W)[None, :] % 4]), 0, 3)
    arr = np.dstack([cols[idx], np.full((H, W), 255)]).astype(np.uint8); bg = Image.fromarray(arr, 'RGBA'); d = ImageDraw.Draw(bg)
    rng = np.random.default_rng(3)
    for k in range(16):   # 바람 줄기 (곡선)
        y0 = rng.uniform(10, 190); amp = rng.uniform(6, 16); ph = rng.uniform(0, 6); col = (158, 240, 200, 255) if k % 3 else (232, 255, 244, 255)
        pts = [(x, y0 + np.sin(x / 26 + ph) * amp) for x in range(0, W, 3)]
        seg = rng.integers(20, 50); st = rng.integers(0, len(pts) - seg)
        d.line(pts[st:st + seg], fill=col, width=1)
    for k in range(22):   # 나뭇잎
        x, y = rng.uniform(4, W - 4), rng.uniform(4, H - 4); c2 = [(60, 140, 60, 255), (120, 200, 90, 255)][k % 2]
        d.polygon([(x, y - 2), (x + 3, y), (x, y + 2), (x - 3, y)], fill=c2)
    c = Canvas(98, 106, pad=2, scale=2.1); body(c); ch = c.render()
    bg.alpha_composite(ch, (W // 2 - ch.width // 2 - 6, 44))
    return bg

if __name__ == '__main__':
    for n, f in (('hero', hero), ('aura', aura), ('cut', cut)):
        im = f(); im.save(f'/tmp/gale_{n}.png'); im.resize((im.width * 3, im.height * 3), Image.NEAREST).save(f'/tmp/gale_{n}_x3.png'); print(n, im.size)
