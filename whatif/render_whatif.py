"""만약에 #1 — 지구가 1초 만에 멈추면? 도트 과학 시뮬 쇼츠.
그림 180x320(x3) + 도트 글자층 270x480(x2) -> 540x960 합성 -> ffmpeg x2 = 1080x1920, 30fps.
실행: python3 render_whatif.py out.mp4        (프레임 한 장: python3 render_whatif.py out.png 번호)
"""
import numpy as np, subprocess, sys, math, os
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import chip
from worldmap import masks

W, H, FPS = 180, 320, 30
TW, TH = 270, 480
BPM = 120; BEAT = 60 / BPM; BAR = 4 * BEAT
BARS = 16
UNI = ImageFont.truetype('/usr/share/fonts/opentype/unifont/unifont.otf', 16)
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
THR = np.tile(BAYER, (H // 4 + 1, W // 4 + 1))[:H, :W]
YY, XX = np.mgrid[0:H, 0:W]

def c(h): return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)
def ramp(*hs): return np.array([c(h) for h in hs])

# ---- 숫자(모두 계산으로) ----
CIRC = 40075.0                     # 적도 둘레 km
SIDEREAL_H = 23 + 56 / 60 + 4 / 3600  # 항성일
V_EQ = CIRC / SIDEREAL_H           # 1674 km/h
LANG = os.environ.get('WF_LANG', 'ko')
if LANG == 'en':
    SEOUL_LAT, CITY_LON = 40.71, -74.0   # 뉴욕
else:
    SEOUL_LAT, CITY_LON = 37.57, 127.0   # 서울
V_SEOUL = V_EQ * math.cos(math.radians(SEOUL_LAT))  # 서울 1327 / 뉴욕 1269 km/h
G_SEOUL = V_SEOUL / 3.6 / 1.0 / 9.81                  # 1초에 멈출 때 감속 G
V_SOUND = 340.3 * 3.6              # 해수면 15도 소리 속도 1225 km/h
V_PLANE = 900                      # 여객기 순항 약 900 km/h
BULGE = 6378.137 - 6356.752        # 적도-극 반지름 차 21.4 km
FACTS = {'V_EQ': V_EQ, 'V_SEOUL': V_SEOUL, 'G_SEOUL': G_SEOUL, 'V_SOUND': V_SOUND, 'BULGE': BULGE}

# ---- 지도 ----
TXW, TXH = 720, 360
LAND, DESERT, ICE, _, _ = masks(TXW, TXH)
LATG = 90 - (np.arange(TXH) + 0.5) / 2
rng = np.random.default_rng(5)
def vnoise(h, w, octaves=4, seed=1):
    r = np.random.default_rng(seed); out = np.zeros((h, w))
    for o in range(octaves):
        g = r.random((3 * 2 ** o + 1, 6 * 2 ** o + 1))
        out += np.array(Image.fromarray((g * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), float) / 255 / 2 ** o
    return out / out.max()
CLOUD = (vnoise(TXH, TXW, 4, 9) * 0.4 + np.roll(vnoise(TXH * 2, TXW * 2, 4, 12)[::2, ::2], 0) * 0.6)
CLOUD = CLOUD / CLOUD.max()
LANDN = vnoise(TXH, TXW, 4, 4)

OCEAN = ramp('061a3a', '0c2f66', '15509c', '2a78c8', '6ab4ec')
LANDR = ramp('0e2a12', '1c4a1c', '2e7228', '5c9a3a', 'a8c86a')
DES = ramp('3a2812', '7a5a2a', 'b8904a', 'dcbc78', 'f4e0a8')
ICER = ramp('5a6a84', '9aacc4', 'c8d6e6', 'e8f0f8', 'ffffff')
SEABED = ramp('3a2418', '6a4428', '9a6a3c', 'c49858', 'e4c488')
NIGHT = ramp('02040c', '060c1e', '0c1834', '18284c', '2a3c66')
HOT = ramp('3a0c04', '7a2008', 'c04a10', 'f08a28', 'ffd070')

def globe(img, cx, cy, R, rot, light=(-0.55, -0.35, 0.76), clouds=True, ocean_p=0.0, day_mode=None, seoul=False, t=0.0, winds=None):
    """정사영 지구본. rot: 경도 회전(도). ocean_p: 바다가 극으로 몰린 정도 0~1. day_mode: (태양 방향 경도) 고정 낮밤."""
    x0, x1 = max(0, int(cx - R - 1)), min(W, int(cx + R + 2)); y0, y1 = max(0, int(cy - R - 1)), min(H, int(cy + R + 2))
    if x0 >= x1 or y0 >= y1: return
    X = (XX[y0:y1, x0:x1] + 0.5 - cx) / R; Y = (YY[y0:y1, x0:x1] + 0.5 - cy) / R
    rr = X * X + Y * Y; m = rr <= 1
    Z = np.sqrt(np.clip(1 - rr, 0, 1))
    lat = np.degrees(np.arcsin(np.clip(-Y, -1, 1)))
    lon = (np.degrees(np.arctan2(X, Z)) + rot + 540) % 360 - 180
    ty = np.clip(((90 - lat) * 2).astype(int), 0, TXH - 1); tx = np.clip(((lon + 180) * 2).astype(int), 0, TXW - 1)
    land = LAND[ty, tx]; des = DESERT[ty, tx]; ice = ICE[ty, tx]
    L = np.array(light) / np.linalg.norm(light)
    shade = np.clip(X * L[0] + Y * L[1] + Z * L[2], 0, 1)
    if day_mode is not None:
        sun_lon = day_mode
        nx = np.cos(np.radians(lat)) * np.sin(np.radians(lon - sun_lon)); nz = np.cos(np.radians(lat)) * np.cos(np.radians(lon - sun_lon))
        shade = np.clip(nz, 0, 1)
    v = np.clip((0.18 + 0.9 * shade ** 0.8) * 4 + THR[y0:y1, x0:x1] - 0.5, 0, 4).astype(int)
    col = OCEAN[v]
    col[land] = LANDR[v[land]]
    dd = land & des; col[dd] = DES[v[dd]]
    ii = land & ice; col[ii] = ICER[v[ii]]
    if ocean_p > 0:
        alat = np.abs(lat)
        exposed = (~land) & (alat < 38 * ocean_p + (LANDN[ty, tx] - 0.5) * 8 * ocean_p)
        col[exposed] = SEABED[v[exposed]]
        er = np.zeros_like(exposed); er[1:-1, 1:-1] = exposed[1:-1, 1:-1] & ~(exposed[:-2, 1:-1] & exposed[2:, 1:-1] & exposed[1:-1, :-2] & exposed[1:-1, 2:])
        col[er] = c('ffe6a0')
        flood = land & (alat > 90 - 40 * ocean_p + (LANDN[ty, tx] - 0.5) * 8)
        col[flood] = OCEAN[np.clip(v[flood], 0, 4)]
    if day_mode is not None:
        night = shade < 0.04
        k = np.clip(((0.04 - shade) * 30 + THR[y0:y1, x0:x1] * 1.5).astype(int), 0, 4)
        nc = NIGHT[4 - k]
        col[night] = nc[night]
        nl = night & land
        frost = ICER[0] * 0.55 + NIGHT[2] * 0.45
        col[nl] = frost
        sparkle = nl & (CLOUD[ty, tx] > 0.8) & (((XX[y0:y1, x0:x1] * 7 + YY[y0:y1, x0:x1] * 13 + int(t * 8)) % 23) == 0)
        col[sparkle] = ICER[4]
        hot = (shade > 0.3) & land
        hv = np.clip(((shade - 0.3) / 0.7 * 4.5 + THR[y0:y1, x0:x1] - 0.5), 0, 4).astype(int)
        col[hot] = HOT[hv[hot]]
    if clouds:
        cl = CLOUD[ty, (tx + int(t * 6)) % TXW]
        cm = (cl > 0.73) & (cl + THR[y0:y1, x0:x1] * 0.10 > 0.78)
        cv = np.clip((0.3 + shade) * 3 + 1, 0, 4).astype(int)
        col[cm] = ICER[cv[cm]]
    if winds is not None:
        wm = winds(lat, lon, X, Y) & m
        col[wm] = col[wm] * 0.3 + c('e8f6ff') * 0.7
    # 대기 테두리(림)
    rim = m & (rr > (1 - 2.2 / R) ** 2)
    col[rim] = col[rim] * 0.6 + c('7ac8ff') * 0.4
    img[y0:y1, x0:x1][m] = col[m]
    # 바깥 대기 빛 1칸
    halo = (rr > 1) & (rr < (1 + 1.6 / R) ** 2)
    img[y0:y1, x0:x1][halo] = img[y0:y1, x0:x1][halo] * 0.5 + c('2a5aa8') * 0.5
    if seoul:
        slon = (CITY_LON - rot + 540) % 360 - 180
        if abs(slon) < 80:
            sx = cx + R * math.cos(math.radians(SEOUL_LAT)) * math.sin(math.radians(slon))
            sy = cy - R * math.sin(math.radians(SEOUL_LAT))
            if int(t * 4) % 2 == 0:
                img[int(sy) - 1:int(sy) + 2, int(sx) - 1:int(sx) + 2] = c('ff3040')
            img[int(sy), int(sx)] = c('ffffff')

STARS = [(rng.random() * W, rng.random() * H, rng.random(), rng.random() * 6.28) for _ in range(120)]
def space_bg(img, t, drift=2.0):
    img[:] = c('04030e')
    for (x, y, b, ph) in STARS:
        xx = int((x - t * drift * (0.3 + b)) % W); yy = int(y)
        tw = 0.5 + 0.5 * math.sin(t * 3 + ph)
        img[yy, xx] = c('ffffff') if tw * b > 0.5 else (c('6a6aa8') if b > 0.3 else c('2a2a5a'))

def kick_pulse(t, kicks):
    k = [t - x for x in kicks if 0 <= t - x < 0.4]
    return math.exp(-min(k) * 10) if k else 0.0

# ---- 도시(옆모습) ----
CITY_RNG = np.random.default_rng(21)
BUILD = []
x = -4
while x < W + 10:
    w = int(CITY_RNG.integers(16, 30)); h = int(CITY_RNG.integers(50, 120)); tone = CITY_RNG.integers(0, 3)
    BUILD.append((x, w, h, tone, CITY_RNG.random(), CITY_RNG.integers(0, 100000))); x += w + int(CITY_RNG.integers(1, 5))
GROUND = 252
CITY_W = x + 4
PEOPLE = [(float(i * 30 + CITY_RNG.random() * 14), float(CITY_RNG.choice([-1, 1]) * (6 + CITY_RNG.random() * 6)), int(i % 4), CITY_RNG.random()) for i in range(6)]
CARS = [(float(i * 95 + 10), 30.0 + i * 6, i % 3) for i in range(2)]
TREES = [12, 70, 132]
CARC = [ramp('7a1018', 'd02830', 'ff6a5a'), ramp('103a7a', '2a6ad0', '7ab0ff'), ramp('5a4a10', 'd0a828', 'ffe07a')]
SHIRT = [c('e04040'), c('3a7ae0'), c('f0c030'), c('40b060')]

def draw_person(img, x, y, shirt, ph, rot=0.0, stretch=1.0, px2=2):
    # 8칸 키 사람: 머리, 몸, 다리 걷기
    pts = []
    leg = int(round(math.sin(ph * 6.28) * 1.5))
    parts = [(0, -8, c('f2c8a0')), (1, -8, c('f2c8a0')), (0, -9, c('2a1a10')), (1, -9, c('2a1a10')),
             (0, -7, shirt), (1, -7, shirt), (-1, -6, shirt), (0, -6, shirt), (1, -6, shirt), (2, -6, shirt), (0, -5, shirt), (1, -5, shirt),
             (0, -4, c('2a3050')), (1, -4, c('2a3050')), (0 - (leg > 0), -3, c('2a3050')), (1 + (leg < 0), -3, c('2a3050')),
             (0 - (leg > 0), -2, c('2a3050')), (1 + (leg < 0), -2, c('2a3050')), (0 - (leg > 0), -1, c('101018')), (1 + (leg < 0), -1, c('101018'))]
    cr, sr = math.cos(rot), math.sin(rot)
    for (dx, dy, col) in parts:
        px = x + (dx * cr - dy * sr) * stretch * px2; py = y + (dx * sr + dy * cr) * px2
        ix, iy = int(px), int(py)
        for a2 in range(px2):
            for b2 in range(px2):
                if 0 <= ix + a2 < W and 0 <= iy + b2 < H: img[iy + b2, ix + a2] = col

def draw_car(img, x, y, k, rot=0.0, wheel=0.0, px2=2):
    R3 = CARC[k]; pts = []
    for dx in range(-9, 10):
        for dy in range(-6, 0):
            if dy <= -5 and (dx < -5 or dx > 4): continue
            col = R3[1] if dy > -3 else R3[2]
            if dy in (-5, -4) and -4 <= dx <= 3 and dx != -1: col = c('9ad8ff') if dx > -1 else c('6ab0e0')
            if dy == -1: col = R3[0]
            pts.append((dx, dy, col))
    for wx in (-6, 5):
        for (ddx, ddy) in [(0, 0), (1, 0), (0, 1), (1, 1), (-1, 0), (-1, 1), (0, -1), (1, -1)]:
            pts.append((wx + ddx, ddy, c('101014') if (ddx, ddy) != (0, 0) else c('8a8a90')))
    cr, sr = math.cos(rot), math.sin(rot)
    for (dx, dy, col) in pts:
        ix = int(x + (dx * cr - dy * sr) * px2); iy = int(y + (dx * sr + dy * cr) * px2)
        for a2 in range(px2):
            for b2 in range(px2):
                if 0 <= ix + a2 < W and 0 <= iy + b2 < H: img[iy + b2, ix + a2] = col

def city(img, t, t_stop, shake):
    # 하늘
    sky = ramp('3a6ad0', '5a8ae0', '8ab4f0', 'b8d8f8')
    for y in range(GROUND):
        k = np.clip(y / GROUND * 3 + THR[y, :] * 0.9 - 0.45, 0, 3).astype(int)
        img[y] = sky[k]
    after = t - t_stop
    shift = ((after ** 1.3) * 260 + after * 60) if after > 0 else 0.0  # 카메라가 날아가는 사람을 따라감
    # 먼 산(북한산 느낌) + 남산타워
    for xx in range(W):
        xm = xx + shift * 0.15; hm = 150 + 18 * math.sin(xm * 0.05 + 1) + 9 * math.sin(xm * 0.13) + 4 * math.sin(xm * 0.4)
        img[int(hm):GROUND, xx] = c('5a7aa8')
    tx = int(128 - shift * 0.15)
    if not (-6 < tx < W + 6): tx = -100
    img[118:170, tx:tx + 2] = c('d8dce8'); img[110:118, tx:tx + 2] = c('ff4040') if int(t * 3) % 2 else c('ffffff')
    img[134:142, tx - 3:tx + 5] = c('c0c4d4'); img[136:139, tx - 3:tx + 5] = c('ffe080')
    # 건물
    for (bx, bw, bh, tone, r, seed) in BUILD:
        x0 = int((bx - shift + 4) % CITY_W - 4 + shake[0]); y0 = GROUND - bh + int(shake[1])
        base = [c('8a94b0'), c('a8aec0'), c('707a98')][tone]
        x0c, x1c = max(0, x0), min(W, x0 + bw)
        if x0c >= x1c: continue
        img[max(0, y0):GROUND, x0c:x1c] = base
        img[max(0, y0):GROUND, x0c:min(W, x0c + 1)] = base * 0.7
        img[max(0, y0):max(0, y0) + 2, x0c:x1c] = base * 1.15
        wr = np.random.default_rng(seed)
        for wy in range(y0 + 5, GROUND - 6, 7):
            for wx in range(x0 + 3, x0 + bw - 3, 5):
                lit = wr.random()
                if wy < 0 or wx < 0 or wx + 2 >= W: continue
                broken = after > 0 and lit < min(0.95, after * 0.8)
                col = c('2a3a5a') if broken else (c('ffe8a0') if lit > 0.82 else c('6aa0d8'))
                img[wy:wy + 3, wx:wx + 3] = col
    # 도로
    img[GROUND:H] = c('3a3a44'); img[GROUND:GROUND + 2] = c('8a8a94')
    for xx in range(0, W, 16):
        ox = int(xx - shift) % 16
    for xx in range(-16, W, 16):
        a0 = xx + (int(-shift) % 16); img[GROUND + 22:GROUND + 24, max(0, a0):max(0, min(W, a0 + 8))] = c('f0f0f0')
    img[GROUND + 44:H] = c('5a5a64'); img[GROUND + 44] = c('9a9aa4')
    # 나무
    for i, tx0 in enumerate(TREES):
        if after > 0:
            dx = after * 8 * (i - 1) ; rot = min(1.5, after * 2.5) + after * 0.8 * i
        else:
            dx = 0; rot = 0
        cx, cy = tx0 + dx, GROUND - 2 - (after > 0) * (min(100, after * 70) - 10 * math.sin(after * 3 + i))
        for dy in range(0, 10):
            ix = int(cx + math.sin(rot) * dy); iy = int(cy - math.cos(rot) * dy)
            if 0 <= ix < W and 0 <= iy < H: img[iy, ix] = c('5a3a1a')
        for a in range(0, 360, 20):
            for rr2 in range(0, 7):
                ix = int(cx + math.sin(rot) * 12 + rr2 * math.cos(math.radians(a))); iy = int(cy - math.cos(rot) * 12 + rr2 * math.sin(math.radians(a)))
                if 0 <= ix < W and 0 <= iy < H: img[iy, ix] = c('2e7a2e') if rr2 < 5 else c('1a4a1a')
    # 차
    for (x0, v, k) in CARS:
        if after <= 0:
            x = (x0 + v * t) % (W + 30) - 15; rot = 0; y = GROUND + 18
        else:
            xs = (x0 + v * t_stop) % (W + 30) - 15
            x = xs + after * 6; y = GROUND + 30 - min(120, after * 75) + 6 * math.sin(after * 5 + k); rot = after * (2.5 + k)
        draw_car(img, x, y if after > 0 else GROUND + 30, k, rot)
    # 사람
    for i, (x0, v, s, ph) in enumerate(PEOPLE):
        if after <= 0:
            x = (x0 + v * t) % W; y = GROUND + 62; rot = 0; st = 1
        else:
            xs = (x0 + v * t_stop) % W
            x = xs + after * 4 * (i % 3 - 1); y = GROUND + 62 - min(150, after * 95 * (0.7 + 0.1 * i)) - 8 * math.sin(after * 4 + i); rot = after * (3 + i * 0.7); st = 1
        draw_person(img, x, y, SHIRT[s], ph + t * abs(v) * 0.15, rot, st, 3 if after > 0 else 2)
    # 속도선
    if after > 0:
        sr = np.random.default_rng(int(t * 30))
        for _ in range(int(min(40, after * 60))):
            yy = int(sr.integers(20, H - 10)); xx = int(sr.integers(-40, W)); ln = int(sr.integers(10, 40))
            img[yy, max(0, xx):min(W, xx + ln)] = img[yy, max(0, xx):min(W, xx + ln)] * 0.4 + c('ffffff') * 0.6
        # 먼지·유리 조각
        for j in range(int(min(60, after * 50))):
            sr2 = np.random.default_rng(j * 7 + 3)
            x0d = sr2.random() * W; y0d = GROUND - sr2.random() * 140; vd = 60 + sr2.random() * 120
            xd = (x0d - vd * after * 1.5) % W; yd = y0d - 20 * after
            if True: put(img, xd, yd, c('dfe8f0') if j % 3 else c('9ad8ff'))

# ---- 막대 비교 ----
def bars_scene(img, u, kicks, t):
    space_bg(img, t, 1)
    items = [('plane', V_PLANE, c('d8dce8')), ('sound', V_SOUND, c('7fe8ff')), ('seoul', V_SEOUL, c('ff5a5a')), ('eq', V_EQ, c('ffd040'))]
    top = 96
    for i, (k, v, col) in enumerate(items):
        y = top + i * 44
        appear = u - i * BEAT * 0.8
        if appear < 0: continue
        g = min(1.0, appear / 0.26); g = 1 - (1 - g) ** 3
        bw = int(150 * v / V_EQ * g)
        img[y:y + 12, 14:14 + bw] = col
        img[y:y + 2, 14:14 + bw] = col * 1.2 if col.max() < 200 else col
        img[y + 10:y + 12, 14:14 + bw] = col * 0.6
        # 끝 반짝
        if 0 < appear < 0.5 and bw > 2:
            img[y - 2:y + 14, 12 + bw:14 + bw] = c('ffffff')
        # 아이콘(움직임)
        ix, iy = 14 + bw + 4, y + 2
        if k == 'plane':
            bob = int(math.sin(t * 6) * 1)
            for dx in range(0, 10): put(img, ix + dx, iy + 4 + bob, c('e8ecf4'))
            for dy in range(-2, 3): put(img, ix + 5, iy + 4 + bob + dy * 1, c('c0c8d8'))
            put(img, ix, iy + 2 + bob, c('c0c8d8')); put(img, ix, iy + 3 + bob, c('c0c8d8'))
        elif k == 'sound':
            for r2 in range(3):
                rr2 = 3 + r2 * 3 + (t * 8) % 3
                for a in range(-50, 51, 10):
                    put(img, int(ix + rr2 * math.cos(math.radians(a))), int(iy + 5 + rr2 * math.sin(math.radians(a))), c('7fe8ff'))
        elif k == 'seoul':
            draw_person(img, ix + 3, iy + 10, c('e04040'), t * 2, 0.4 + 0.2 * math.sin(t * 10), 1.4)
        else:
            globe(img, ix + 6, iy + 5, 6, t * 60, clouds=False, t=t)

def put(img, x, y, col):
    if 0 <= x < W and 0 <= y < H: img[int(y), int(x)] = col

# ---- 글자층 ----
def tlayer():
    return Image.new('RGBA', (TW, TH), (0, 0, 0, 0))
def ttext(lay, s, y, col=(255, 255, 255), center=True, x=None, scale=1, outline=(10, 6, 24)):
    d = ImageDraw.Draw(lay)
    w = d.textlength(s, font=UNI)
    if scale != 1:
        tmp = Image.new('RGBA', (int(w) + 4, 20), (0, 0, 0, 0)); td = ImageDraw.Draw(tmp)
        for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1), (1, 1), (-1, 1), (1, -1), (-1, -1), (2, 2), (1, 2)]:
            td.text((2 + dx, 2 + dy), s, font=UNI, fill=outline + (255,))
        td.text((2, 2), s, font=UNI, fill=tuple(col) + (255,))
        tmp = tmp.resize((tmp.width * scale, tmp.height * scale), Image.NEAREST)
        xx = (TW - tmp.width) // 2 if center else x
        lay.alpha_composite(tmp, (int(xx), int(y)))
        return
    xx = (TW - w) / 2 if center else x
    for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1), (1, 1), (-1, 1), (1, -1), (-1, -1), (2, 2), (1, 2)]:
        d.text((xx + dx, y + dy), s, font=UNI, fill=outline + (255,))
    d.text((xx, y), s, font=UNI, fill=tuple(col) + (255,))

def pop_y(u, base, amt=6):
    return base - (amt * (1 - u / 0.15) if 0 <= u < 0.15 else 0)

def fmt(n): return f'{int(round(n)):,}'


MPH = 1 / 1.609344
def spd(kmh):
    return f'{fmt(kmh * MPH)} mph' if LANG == 'en' else f'{fmt(kmh)} km/h'
TX = {
 'ko': dict(top='만약에 #1', h1='지구가 1초 만에', h2='멈추면?', b1='서울은 시속', b2='{v} km로 날아가요', note='(지구 회전은 빠르게 돌린 그림)',
   c1='지금 서울', c2='시속 {v}km로', c3='돌고 있어요', c4='(땅·건물·사람 모두 같이 돌아서', c5='아무도 못 느낌)', stop='멈춤!', s1='땅만 멈추고 나머지는', s2='시속 {v}km 그대로',
   g1='땅에 붙어 있었다면 약 {g}G', g2='(전투기 조종사 한계 약 9G)', q='얼마나 빠르냐면', lb=['여객기', '소리', '서울', '적도'], fast='소리보다 빨라요',
   w1='공기는 안 멈춰요', w2='적도엔 시속 {v}km 바람', w3='소리보다 빠른 폭풍이', w4='지구 한 바퀴를 휩쓸어요', o1='시간이 지나면 바다가', o2='남극·북극으로', o3='적도의 바다 불룩함(약 8km)이', o4='꺼지고 적도엔 거대한 대륙 하나',
   d1='하루 = 1년', d2='6개월 낮 · 6개월 밤', d3='낮 {m}개월째', d4='한쪽은 뜨겁고, 한쪽은 얼어요', n1='다음 만약에 #2', n2='달이 사라지면?', sub='구독 = 다음 편 알림', pill='구독 = #2 알림'),
 'en': dict(top='BIT SCIENCE · WHAT IF #1', h1='What if Earth', h2='stopped in 1s?', b1='New York would fly off at', b2='{v} mph', note='(spin sped up for the visual)',
   c1='Right now, New York is', c2='spinning at', c3='{v} mph', c4='Ground, buildings and you move', c5='together, so nobody feels it', stop='STOP!', s1='Ground stops. Everything else', s2='keeps going at {v} mph',
   g1='Bolted down: about {g} G', g2='(fighter pilot limit: about 9 G)', q='How fast is that?', lb=['Airliner', 'Sound', 'New York', 'Equator'], fast='Supersonic!',
   w1='Air keeps moving', w2='{v} mph winds at the equator', w3='A supersonic storm', w4='rips around the globe', o1='Over time, the oceans flow', o2='to the poles', o3='The 5-mile ocean bulge flattens', o4='One giant continent appears',
   d1='1 day = 1 year', d2='6 months day · 6 months night', d3='Daylight: month {m}', d4='One side bakes, one freezes', n1='Next: WHAT IF #2', n2='No more Moon?', sub='Subscribe for #2', pill='Subscribe'),
}[LANG]

# ---- 시간표 ----
T_STOP = 6.0
SC = [(0, 4, 'hook'), (4, 10, 'city'), (10, 14, 'bars'), (14, 18, 'wind'), (18, 24, 'ocean'), (24, 29, 'daynight'), (29, 31.4, 'cta'), (31.4, 99, 'loop')]

AUDIO_EV = None
def frame(fi):
    t = fi / FPS
    kicks = AUDIO_EV['kick']
    kp = kick_pulse(t, kicks)
    img = np.zeros((H, W, 3))
    lay = tlayer()
    name = next(n for a, b, n in SC if a <= t < b)
    sc0 = next(a for a, b, n in SC if a <= t < b)
    u = t - sc0
    if name in ('hook', 'loop'):
        space_bg(img, t)
        tt = t if name == 'hook' else t - DUR_TOTAL
        globe(img, W / 2, 196, 66 * (1 + 0.035 * kp), CITY_LON - 25 + tt * 40, seoul=True, t=t)
        ttext(lay, TX['top'], 30, (150, 160, 230))
        ttext(lay, TX['h1'], 52, scale=2)
        ttext(lay, TX['h2'], 90, (255, 216, 90), scale=2)
        if True:
            uu = 1
            ttext(lay, TX['b1'], pop_y(uu, 400))
            ttext(lay, TX['b2'].format(v=fmt(V_SEOUL * (MPH if LANG == 'en' else 1))), pop_y(uu, 420), (255, 90, 90))
        ttext(lay, TX['note'], 456, (110, 110, 150))
    elif name == 'city':
        sh = (0, 0)
        if t > T_STOP:
            a = t - T_STOP; amp = (7 if a < 0.12 else 3) * math.exp(-a * 1.5)
            sh = (int(round(math.sin(t * 70) * amp)), int(round(math.cos(t * 53) * amp)))
        city(img, t, T_STOP if t > T_STOP else 1e9, sh)
        if t < T_STOP:
            ttext(lay, TX['c1'], 30)
            ttext(lay, TX['c2'].format(v=fmt(V_SEOUL)), 50, scale=2)
            ttext(lay, TX['c3'].format(v=fmt(V_SEOUL * MPH)), 88, scale=2)
            ttext(lay, TX['c4'], 128, (220, 230, 255))
            ttext(lay, TX['c5'], 146, (220, 230, 255))
            # 카운트다운
            cd = int(math.ceil(T_STOP - t))
            if cd <= 2: ttext(lay, f'{cd}', 190, (255, 216, 90), scale=3)
        else:
            a = t - T_STOP
            if a < 0.25:
                fl = np.clip(1 - a / 0.25, 0, 1); img[:] = img * (1 - fl) + c('ffffff') * fl
            ttext(lay, TX['stop'], pop_y(a, 30), (255, 80, 80), scale=3)
            if a > 0.5:
                ttext(lay, TX['s1'], 90)
                ttext(lay, TX['s2'].format(v=fmt(V_SEOUL * (MPH if LANG == 'en' else 1))), 110, (255, 216, 90))
            if a > 2.0:
                ttext(lay, TX['g1'].format(g=f'{G_SEOUL:.0f}'), pop_y(a - 2.0, 150), (255, 120, 120))
                ttext(lay, TX['g2'], 170, (200, 200, 230))
    elif name == 'bars':
        bars_scene(img, u, kicks, t)
        ttext(lay, TX['q'], 30)
        labels = list(zip(TX['lb'], [V_PLANE, V_SOUND, V_SEOUL, V_EQ]))
        for i, (lb, v) in enumerate(labels):
            if u - i * BEAT * 0.8 >= 0:
                y = (96 + i * 44) * 1.5 - 22
                cl = [(220, 225, 235), (127, 232, 255), (255, 110, 110), (255, 216, 90)][i]
                ttext(lay, f'{lb} {spd(v)}', y, cl, center=False, x=21)
        if u > 2.2:
            ttext(lay, TX['fast'], pop_y(u - 2.2, 400), (255, 216, 90), scale=2)
    elif name == 'wind':
        space_bg(img, t)
        cx, cy, R = W / 2, 190, 70 * (1 + 0.03 * kp)
        def winds(lat, lon, X, Y, uu=u):
            sp = np.cos(np.radians(lat))
            ph = (lon * 0.5 + uu * 90 * sp) % 12
            band = (np.abs((lat + 2.5) % 9 - 4.5) < 0.6)
            return band & (ph < 3.5 * sp)
        globe(img, cx, cy, R, 127 - 20 + 4 * 40, winds=winds, t=t)
        # 충격파 고리(소닉붐)
        for k in range(3):
            rr = (u * 50 - k * 22)
            if 0 < rr < 110:
                for a in range(0, 360, 3):
                    put(img, cx + (R + rr * 0.6) * math.cos(math.radians(a)), cy + (R + rr * 0.6) * math.sin(math.radians(a)), c('9adcff') if k == 0 else c('4a7ab8'))
        ttext(lay, TX['w1'], 30, scale=2)
        ttext(lay, TX['w2'].format(v=fmt(V_EQ * (MPH if LANG == 'en' else 1))), 70, (127, 232, 255))
        ttext(lay, TX['w3'], 400)
        ttext(lay, TX['w4'], 420, (255, 216, 90))
    elif name == 'ocean':
        space_bg(img, t)
        p = np.clip((u - 0.6) / 4.2, 0, 1); p = p * p * (3 - 2 * p)
        cx, cy, R = W / 2, 188, 72 * (1 + 0.03 * kp)
        globe(img, cx, cy, R, 20 + u * 3, ocean_p=p, t=t)
        # 극으로 흐르는 화살표
        for side in (-1, 1):
            for k in range(3):
                ph = (u * 1.6 + k / 3) % 1
                ay = cy + side * (R * (0.25 + 0.5 * ph)); ax = cx - 30 + k * 30
                for d in range(5):
                    put(img, ax, ay - side * d, c('ffffff'))
                put(img, ax - 1, ay - side * 3, c('ffffff')); put(img, ax + 1, ay - side * 3, c('ffffff'))
        ttext(lay, TX['o1'], 30)
        ttext(lay, TX['o2'], 50, (127, 232, 255), scale=2)
        ttext(lay, TX['o3'].format(b=f'{BULGE * (MPH if LANG == "en" else 1):.0f}'), 392)
        ttext(lay, TX['o4'], 412, (255, 216, 90))
        if 0 <= u - 0.0 < 2.0 and t >= 18:
            pass
    elif name == 'daynight':
        space_bg(img, t, 0.5)
        cx, cy, R = W / 2 + 14, 196, 70 * (1 + 0.03 * kp)
        sun_lon = (127 - 30) - 80 + u * 5   # 태양 쪽(왼쪽)이 낮, 1년이 압축되어 천천히
        # 태양
        sx, sy = 10, 196
        for yy in range(-26, 27):
            for xx in range(-26, 27):
                d = math.hypot(xx, yy)
                if d < 22 + 1.5 * math.sin(t * 6 + math.atan2(yy, xx) * 6):
                    k = min(4, int((22 - d) / 4.4 + THR[(sy + yy) % H, (sx + xx) % W]))
                    put(img, sx + xx, sy + yy, HOT[k])
        globe(img, cx, cy, R, 127 - 30, day_mode=sun_lon, clouds=False, t=t)
        months = int(u / 5 * 6) + 1
        ttext(lay, TX['d1'], 30, scale=2)
        ttext(lay, TX['d2'], 70, (255, 216, 90))
        ttext(lay, TX['d3'].format(m=months), 400, (255, 160, 80))
        ttext(lay, TX['d4'], 420)
    elif name == 'cta':
        space_bg(img, t)
        globe(img, W / 2, 196, 60 * (1 + 0.035 * kp), 127 - 20 - (2.4 - u) * 40, seoul=False, t=t)
        # 달이 다가옴
        mx = int(W - 30 - u * 10); my = 120
        for yy in range(-10, 11):
            for xx in range(-10, 11):
                d = math.hypot(xx, yy)
                if d <= 10:
                    sh = np.clip(0.3 + 0.7 * ((-xx - yy * 0.5) / 10 + 0.5), 0, 1)
                    k = min(4, int(sh * 4 + THR[(my + yy) % H, (mx + xx) % W]))
                    put(img, mx + xx, my + yy, ramp('2a2a30', '5a5860', '8a8890', 'b8b6bc', 'e0dee2')[k])
        ttext(lay, TX['n1'], 30, (150, 160, 230))
        ttext(lay, TX['n2'], 52, (255, 216, 90), scale=2)
        # 구독 버튼(움직임)
        bscale = 1 + 0.08 * kp
        d = ImageDraw.Draw(lay)
        bw, bh = 150 * bscale, 30 * bscale; bx, by = (TW - bw) / 2, 396 - (bh - 30) / 2
        d.rectangle([bx, by, bx + bw, by + bh], fill=(230, 30, 40, 255), outline=(10, 6, 24, 255), width=2)
        ttext(lay, TX['sub'], by + bh / 2 - 8, (255, 255, 255))
        hx = TW / 2 + 60 - min(1, u / 0.8) * 20; hy = 432 - min(1, u / 0.8) * 10
        d.polygon([(hx, hy), (hx + 10, hy + 22), (hx + 4, hy + 18), (hx + 2, hy + 26), (hx - 2, hy + 25), (hx, hy + 17), (hx - 6, hy + 20)], fill=(255, 255, 255, 255), outline=(10, 6, 24, 255))
    # 가운데 구독 알림(18~20.5초, 끝까지 안 보는 사람용)
    if 18.0 <= t < 20.5:
        m2 = t - 18.0; sl = min(1, m2 / 0.25) * (1 if m2 < 2.2 else max(0, 1 - (m2 - 2.2) / 0.3))
        d = ImageDraw.Draw(lay); bx = TW - 8 - 124 * sl
        d.rectangle([bx, 448, bx + 120, 470], fill=(230, 30, 40, 255), outline=(10, 6, 24, 255), width=2)
        ttext(lay, TX['pill'], 451, (255, 255, 255), center=False, x=bx + 6 + (16 if LANG == 'en' else 0))
    import whatif_core as _wc
    _wc.watermark(lay, LANG)
    # 박자 번쩍(가장자리)
    if kp > 0.6 and name not in ('city',):
        img[:2] = img[:2] * 0.5 + c('ffffff') * 0.5
    a = np.clip(img, 0, 255).astype(np.uint8)
    art = Image.fromarray(a).resize((540, 960), Image.NEAREST).convert('RGBA')
    art.alpha_composite(lay.resize((540, 960), Image.NEAREST))
    return np.array(art.convert('RGB'))

def build_audio():
    global AUDIO_EV, DUR_TOTAL
    a, ev, dur = chip.build(bpm=BPM, bars=BARS)
    SR = chip.SR
    def add(sig, t0, g):
        i = int(t0 * SR); n = min(len(sig), len(a) - i)
        if n > 0: a[i:i + n] += sig[:n] * g
    # 멈춤: 쾅 + 쉬익(내려가는 소리)
    add(chip.kick(0.7), T_STOP, 1.0)
    add(chip.noise(1.4, 0.45), T_STOP, 0.55)
    n = int(1.2 * SR); tt = np.arange(n) / SR; f = 900 * np.exp(-tt * 3) + 60
    add(np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * np.exp(-tt * 2.5), T_STOP, 0.18)
    # 소닉붐 두 번
    for dt in (0, 0.16):
        add(chip.kick(0.4), 14.0 + dt, 0.8); add(chip.noise(0.5, 0.12), 14.0 + dt, 0.35)
    # 카운트다운 삑
    for k, tt0 in enumerate([4.0, 5.0]):
        add(chip.pulse(chip.note_hz(84), 0.12, 0.5), tt0, 0.18)
    # 바다 쏴아
    add(chip.noise(4.0, 1.5) * np.sin(np.linspace(0, np.pi, int(4.0 * SR))), 19.0, 0.16)
    # 구독 띠링
    for k, nn in enumerate([76, 79, 84, 88]):
        add(chip.pulse(chip.note_hz(nn), 0.12, 0.25), 29.0 + k * 0.1, 0.2)
    a = np.tanh(a * 1.1); a = a / np.max(np.abs(a)) * 0.89
    chip.save_wav(os.path.join(HERE, f'whatif01_{LANG}.wav'), a.astype(np.float32))
    AUDIO_EV = ev; DUR_TOTAL = dur
    return dur

DUR_TOTAL = None
def init():
    build_audio_quiet()
def build_audio_quiet():
    global AUDIO_EV, DUR_TOTAL
    a, ev, dur = chip.build(bpm=BPM, bars=BARS); AUDIO_EV = ev; DUR_TOTAL = dur

if __name__ == '__main__':
    out = sys.argv[1]
    dur = build_audio()
    if len(sys.argv) > 2:
        Image.fromarray(frame(int(sys.argv[2]))).save(out); sys.exit()
    NF = int(dur * FPS)
    import whatif_core as _wc
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '540x960', '-r', str(FPS), '-i', '-',
                          '-i', os.path.join(HERE, f'whatif01_{LANG}.wav')] + _wc.ff_video(LANG)[0] + _wc.ff_video(LANG)[1] + [
                          '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-ar', '44100',
                          '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k',
                          '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    with Pool(4, initializer=init) as pool:
        for fr in pool.imap(frame, range(NF), chunksize=8):
            p.stdin.write(fr.tobytes())
    p.stdin.close(); p.wait(); print('done', out, NF, {k: round(v, 2) for k, v in FACTS.items()})
