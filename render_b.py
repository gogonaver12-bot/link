"""우주 크기 비교: 도트 행성들이 나란히 서고 카메라가 마디마다 줌아웃. 135x240 -> 1080x1920."""
import numpy as np, subprocess, sys, math
from PIL import Image, ImageDraw, ImageFont
import chip

W, H, S, FPS = 135, 240, 8, 30
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
THR = np.tile(BAYER, (H // 4 + 1, W // 4 + 1))[:H, :W]
TTF = '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'
F12 = ImageFont.truetype(TTF, 12, index=1); F10 = ImageFont.truetype(TTF, 10, index=1)
F16 = ImageFont.truetype(TTF, 16, index=1)
def c(h): return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)

BPM = 100; BAR = 4 * 60 / BPM  # 2.4초
audio, EV, DUR = chip.build(bpm=BPM, bars=8)
audio = audio * 0.8
chip.save_wav('music_b.wav', audio)
NF = int(DUR * FPS)

# 이름, 지름(km, NASA 행성 자료표 적도 지름 / 태양 평균 지름), 색 램프(어두움->밝음), 무늬 종류
EARTH = 12756
BODIES = [
    ('달', 3475, ['1e1e26', '4a4850', '7a7880', 'a8a6ac', 'd8d6d8'], 'crater'),
    ('수성', 4879, ['20181a', '4e4440', '7e7068', 'a89a8e', 'd2c6b8'], 'crater'),
    ('화성', 6792, ['2a0e0a', '6a2414', 'a84424', 'd8703c', 'f4a86a'], 'rock'),
    ('지구', 12756, ['0a1230', '163c8a', '2a74d0', '5ab8f0', 'e8f6ff'], 'earth'),
    ('해왕성', 49528, ['0a1240', '1a2e8a', '2e58d0', '5a8cf0', 'a8cfff'], 'band'),
    ('토성', 120536, ['2a1e10', '6a5430', 'b0905a', 'dcc08a', 'f8ecc8'], 'band'),
    ('목성', 142984, ['2a1610', '6a3c24', 'b07850', 'e0b48a', 'fae8d0'], 'jupiter'),
    ('태양', 1391400, ['7a1a00', 'd04a00', 'ff8a10', 'ffc840', 'fff4b0'], 'sun'),
]
RAMPS = [np.array([c(h) for h in b[2]]) for b in BODIES]

rng = np.random.default_rng(11)
def vnoise(h, w, octaves=4):
    out = np.zeros((h, w))
    for o in range(octaves):
        g = rng.random((4 * 2 ** o + 1, 8 * 2 ** o + 1))
        img = Image.fromarray((g * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        out += np.array(img, float) / 255 / 2 ** o
    return out / out.max()
TEX = []
for (_, _, _, kind) in BODIES:
    n = vnoise(64, 128)
    lat = np.linspace(-1, 1, 64)[:, None]
    if kind == 'crater':
        t = 0.55 + 0.35 * n
        for _ in range(26):
            cy, cx, r = rng.integers(0, 64), rng.integers(0, 128), rng.integers(2, 7)
            yy, xx = np.mgrid[0:64, 0:128]
            d = np.hypot(yy - cy, (xx - cx + 64) % 128 - 64)
            t[d < r] *= 0.7; t[(d >= r) & (d < r + 1)] *= 1.12
    elif kind == 'rock':
        t = 0.45 + 0.55 * n; t[np.abs(lat[:, 0]) > 0.88] = 1.4
    elif kind == 'earth':
        land = n > 0.52
        t = np.where(land, 2.0, 0.6 + 0.2 * n)  # 2.0 = 땅 표시
        t[np.abs(lat[:, 0]) > 0.86] = 3.0       # 극지방 얼음
    elif kind == 'band':
        t = 0.65 + 0.25 * np.sin(lat * 14 + n * 2) + 0.1 * n
    elif kind == 'jupiter':
        t = 0.6 + 0.3 * np.sin(lat * 18 + n * 2.5) + 0.1 * n
        yy, xx = np.mgrid[0:64, 0:128]
        spot = ((xx - 40) / 9) ** 2 + ((yy - 40) / 4) ** 2 < 1
        t[spot] = -1  # 대적점
    else:
        t = n
    TEX.append(t)

# 나란히 세운 위치(km): 앞 천체 오른쪽에 간격 두고
POS = []; x = 0.0
for i, (_, d, _, kind) in enumerate(BODIES):
    half = d / 2 * (2.3 if kind == 'band' and BODIES[i][0] == '토성' else 1)
    if i: x += half + BODIES[i - 1][1] * 0.18 + d * 0.12
    POS.append(x); x += half
CY = 128

def ease(u): return u * u * (3 - 2 * u)
def camera(t):
    i = min(int(t / BAR), len(BODIES) - 1)
    u = t - i * BAR
    def target(k):
        k = min(k, len(BODIES) - 1)
        d = BODIES[k][1] * (2.3 if BODIES[k][0] == '토성' else 1)
        fill = 80 if BODIES[k][3] == 'sun' else 62
        return POS[k], fill / d
    x1, s1 = target(i)
    if i == 0 or u > 0.9: return x1, s1, i
    x0, s0 = target(i - 1); e = ease(u / 0.9)
    return x0 + (x1 - x0) * e, math.exp(math.log(s0) + (math.log(s1) - math.log(s0)) * e), i

L = np.array([-0.55, -0.45, 0.70]); L /= np.linalg.norm(L)
YY, XX = np.mgrid[0:H, 0:W].astype(float)

def draw_body(img, k, sx, sy, r, t):
    name, d, ramp, kind = BODIES[k]; R = RAMPS[k]
    if r < 0.8:
        xi, yi = int(round(sx)), int(round(sy))
        if 0 <= xi < W and 0 <= yi < H: img[yi, xi] = R[3]
        return
    x0, x1 = max(0, int(sx - r - 2)), min(W, int(sx + r + 3)); y0, y1 = max(0, int(sy - r - 2)), min(H, int(sy + r + 3))
    if x0 >= x1 or y0 >= y1: return
    xs = XX[y0:y1, x0:x1]; ys = YY[y0:y1, x0:x1]
    nx = (xs + 0.5 - sx) / r; ny = (ys + 0.5 - sy) / r
    rr = nx * nx + ny * ny; m = rr < 1
    if kind == 'sun':  # 코로나 빛(디더링)
        dd = np.sqrt(rr)
        cor = (dd >= 1) & (dd < 1.35 + 0.05 * math.sin(t * 4)) & (THR[y0:y1, x0:x1] < (1.35 - dd) * 2.2)
        img[y0:y1, x0:x1][cor] = img[y0:y1, x0:x1][cor] * 0.3 + R[2] * 0.7
    if kind == 'band' and name == '토성':
        draw_ring(img, sx, sy, r, behind=True)
    nz = np.sqrt(np.clip(1 - rr, 0, 1))
    rot = t * (0.35 if kind != 'sun' else 0.12)
    lon = (np.arctan2(nx, nz) / (2 * np.pi) + 0.5 + rot) % 1.0
    lat = np.clip(np.arcsin(np.clip(ny, -1, 1)) / np.pi + 0.5, 0, 0.999)
    T = TEX[k][(lat * 64).astype(int), (lon * 128).astype(int) % 128]
    shade = np.clip(nx * L[0] + ny * L[1] + nz * L[2], 0, 1)
    if kind == 'sun':
        v = 0.55 + 0.45 * T * (0.8 + 0.2 * math.sin(t * 3)) + 0.25 * nz - 0.15
    else:
        v = 0.12 + 0.95 * shade * np.where(T > 1.5, 1.0, T)
    v = np.clip(v * 4 + THR[y0:y1, x0:x1] - 0.5, 0, 4).astype(int)
    col = R[v]
    if kind == 'earth':  # 땅(초록/갈색), 얼음, 구름
        land = (T > 1.5) & (T < 2.5)
        lc = np.array([c('0e2410'), c('1e4a1e'), c('3a7a2c'), c('7aa848'), c('c8d890')])
        col[land] = lc[v[land]]
        ice = T > 2.5; col[ice] = np.array([c('6a7a90'), c('a8b8cc'), c('d8e4f0'), c('f4f8ff'), c('ffffff')])[v[ice]]
    if kind == 'jupiter':
        spot = T < 0; col[spot] = np.array([c('4a140a'), c('8a2a14'), c('c04a24'), c('e07040'), c('f8a070')])[v[spot]]
    # 윤곽 어둡게(테두리 1칸)
    edge = m & (rr > (1 - 1.6 / max(r, 1)) ** 2) & (kind != 'sun')
    col[edge] = col[edge] * 0.55
    img[y0:y1, x0:x1][m] = col[m]
    if kind == 'band' and name == '토성':
        draw_ring(img, sx, sy, r, behind=False)

def draw_ring(img, sx, sy, r, behind):
    ro, ri = r * 2.3, r * 1.25; tilt = 0.28
    x0, x1 = max(0, int(sx - ro - 1)), min(W, int(sx + ro + 2)); y0, y1 = max(0, int(sy - ro * tilt - 1)), min(H, int(sy + ro * tilt + 2))
    if x0 >= x1 or y0 >= y1: return
    xs = XX[y0:y1, x0:x1] + 0.5 - sx; ys = (YY[y0:y1, x0:x1] + 0.5 - sy) / tilt
    d = np.hypot(xs, ys)
    m = (d < ro) & (d > ri) & ((ys < 0) if behind else (ys >= 0))
    if not behind:  # 행성 앞쪽만
        pass
    band = ((d - ri) / (ro - ri) * 6).astype(int)
    pal = np.array([c('8a7450'), c('c8b080'), c('e8d4a4'), c('5a4c38'), c('d8c090'), c('b09a70'), c('b09a70')])
    col = pal[np.clip(band, 0, 6)]
    gap = (np.abs((d - ri) / (ro - ri) - 0.62) < 0.05)
    m &= ~gap
    img[y0:y1, x0:x1][m] = col[m]

STARS = [(rng.random() * W, rng.random() * H, rng.random(), rng.random() * 6.28) for _ in range(90)]
def text(img, s, x, y, col, font, center=False, shadow=True):
    tmp = Image.new('1', (W * 2, 24), 0); d = ImageDraw.Draw(tmp); d.text((0, 0), s, font=font, fill=1)
    a = np.array(tmp, bool); ys, xs = np.nonzero(a)
    if len(xs) == 0: return
    if center: x = x - (xs.max() + 1) // 2
    for (dx, dy, cc) in ([(1, 1, c('05030c')), (-1, 0, c('05030c')), (0, 1, c('05030c'))] if shadow else []) + [(0, 0, col)]:
        Y = ys + y + dy; X = xs + x + dx; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W)
        img[Y[ok], X[ok]] = cc

def fmt(n): return f'{int(n):,}'
def frame(fi):
    t = fi / FPS
    cx, s, i = camera(t)
    img = np.zeros((H, W, 3)); img[:] = c('07051a')
    # 깊은 하늘 그라데이션(디더)
    # 별: 줌 속도에 따라 흐르게
    for (x, y, b, ph) in STARS:
        xx = int((x - cx * s * 0.0 - t * 3 * (0.3 + b)) % W); yy = int(y)
        tw = 0.5 + 0.5 * math.sin(t * 2.5 + ph)
        img[yy, xx] = c('ffffff') if tw * b > 0.45 else c('5a5a9a')
    for k in range(len(BODIES)):
        sx = W / 2 + (POS[k] - cx) * s; r = BODIES[k][1] / 2 * s
        if sx + r * 2.4 < -2 or sx - r * 2.4 > W + 2: continue
        if k > i + 1: continue
        if k == i + 1 and t - i * BAR < 2.0: continue  # 다음 천체는 마디 시작에 등장
        draw_body(img, k, sx, CY, r, t)
    # 글자
    name, d, _, _ = BODIES[i]
    u = t - i * BAR
    text(img, '우주 크기 비교', W // 2, 8, c('9a9ad8'), F10, center=True)
    pop = 0 if u > 0.15 else int((0.15 - u) / 0.15 * 4)
    text(img, name, W // 2, 24 - pop, c('ffffff'), F16, center=True)
    shown = d * min(1.0, u / 0.7)
    text(img, f'지름 {fmt(shown)} km', W // 2, 46, c('ffd86a'), F12, center=True)
    ratio = d / EARTH
    if name == '지구': line = '기준 = 1'
    elif ratio < 1: line = f'지구의 {ratio:.2f}배'
    else: line = f'지구의 약 {ratio:.0f}배' if ratio >= 10 else f'지구의 약 {ratio:.1f}배'
    text(img, line, W // 2, 62, c('7fe8ff'), F12, center=True)
    if name == '태양' and u > 1.0:
        text(img, '지구 109개가', W // 2, 172, c('ffffff'), F12, center=True)
        text(img, '일렬로 들어가요', W // 2, 186, c('ffffff'), F12, center=True)
    # 하단 진행 막대(천체 8개 점)
    for k in range(len(BODIES)):
        px = W // 2 - 28 + k * 8
        img[204:206, px:px + 5] = RAMPS[k][3] if k <= i else c('2a2a4a')
    return np.clip(img, 0, 255).astype(np.uint8)

if __name__ == '__main__':
    out = sys.argv[1]
    if len(sys.argv) > 2:
        Image.fromarray(frame(int(sys.argv[2]))).resize((W * S, H * S), Image.NEAREST).save(out); sys.exit()
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-i', 'music_b.wav', '-vf', f'scale={W*S}:{H*S}:flags=neighbor', '-c:v', 'libx264', '-preset', 'medium', '-crf', '16',
                          '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for f in range(NF): p.stdin.write(frame(f).tobytes())
    p.stdin.close(); p.wait(); print('done', out, NF)
