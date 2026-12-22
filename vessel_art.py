"""대동맥 확대(세로로 자른 단면) 장면 + 흐름 화살표. 135x240 좌표.
박동 파동(맥박)이 왼쪽(심장 쪽)에서 오른쪽으로 지나가며 벽이 부풀고, 적혈구가 밀려 흐른다.
실제 구조: 안막(얇은 안쪽 막) → 중막(탄력 섬유가 물결처럼 겹친 두꺼운 층) → 외막(바깥 결합조직, 작은 영양혈관)."""
import numpy as np, math

W, H = 135, 240
YY, XX = np.mgrid[0:H, 0:W].astype(float)
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
THR = np.tile(BAYER, (H // 4 + 1, W // 4 + 1))[:H, :W]
def c(h): return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)

YC, R0, WALL = 146.0, 25.0, 11.0
V_WAVE = 240.0                     # 화면에서 맥박 파동 속도(px/초)
PLASMA = np.array([c('2a0408'), c('48080e'), c('6a0e16'), c('8a1820')])
INTIMA = c('f0c8b8')
MEDIA = np.array([c('7a2a34'), c('a23e48'), c('c45a60'), c('e08a84')])
ELASTIN = c('f4c0a8')
ADV = np.array([c('5a3630'), c('7e4c40'), c('a06a58'), c('c89078')])
TISSUE = np.array([c('1c0e14'), c('2a161c'), c('3a2026')])
RBC = {'A': c('d8383a'), 'B': c('8e1820'), 'C': c('ff8670'), '.': None}
SPR_FACE = ["...CCC...", ".CAAAAAC.", "CAAABAAAC", "CAABBBAAC", "CAAABAAAC", ".AAAAAAA.", "...AAA..."]
SPR_SIDE = [".CAAAAAC.", "AAB...BAA", "AABBBBBAA", ".AAAAAAA."]

rng = np.random.default_rng(21)
N = 64
CELLS = {'x': rng.random(N) * (W + 20) - 10, 'yf': rng.uniform(-0.9, 0.9, N), 'kind': rng.random(N),
         'ph': rng.random(N) * 6.28}
FAT = [(rng.uniform(0, W), rng.choice([rng.uniform(80, 104), rng.uniform(188, 214)]), rng.uniform(3, 6)) for _ in range(22)]
VASA = [(rng.uniform(0, W), s) for s in (-1, 1) for _ in range(3)]

def pulse_field(t, lubs):
    """x마다 맥박 세기 0~1: 파동 앞부분 + 지나간 뒤 천천히 줄어드는 꼬리(탄력 반동)."""
    x = np.arange(W, dtype=float); P = np.zeros(W)
    for tl in lubs:
        if tl > t or t - tl > 1.6: continue
        xf = (t - tl) * V_WAVE - 15
        front = np.exp(-((x - xf) / 20) ** 2)
        tail = np.where(x < xf, 0.45 * np.exp(-(xf - x) / 70), 0)
        P = np.maximum(P, (front + tail) * math.exp(-(t - tl) * 0.6))
    return np.clip(P, 0, 1)

def draw(img, t, dt, lubs, show_labels, text_fn, font):
    P = pulse_field(t, lubs)
    r = R0 * (1 + 0.15 * P)                  # 안쪽 반지름(부풂)
    w = WALL * (1 - 0.15 * P)                 # 늘어나면 벽이 얇아짐
    d = np.abs(YY - YC)
    rr = r[None, :].repeat(H, 0); ww = w[None, :].repeat(H, 0)
    lumen = d < rr
    intima = (d >= rr) & (d < rr + 1.2)
    media = (d >= rr + 1.2) & (d < rr + ww * 0.72)
    adv = (d >= rr + ww * 0.72) & (d < rr + ww)
    tissue = ~(lumen | intima | media | adv) & (YY > 74) & (YY < 218)
    # 바깥 조직 + 지방세포 + 작은 혈관
    tv = 0.35 + 0.25 * np.sin(XX * 0.21 + YY * 0.13) * np.sin(YY * 0.27 - XX * 0.09) + (THR - 0.5) * 0.3
    img[tissue] = TISSUE[np.clip((tv * 3).astype(int), 0, 2)][tissue]
    for (fx, fy, fr) in FAT:
        m = tissue & (np.hypot(XX - fx, YY - fy) < fr)
        img[m] = c('b89c60'); img[m & (np.hypot(XX - fx + 1, YY - fy + 1) < fr - 1.2)] = c('f4e2b0')
    # 외막: 결이 거친 바깥층 + 영양혈관(vasa vasorum)
    av = 0.5 + 0.35 * np.sin(XX * 0.5 + np.sin(YY) * 2) + (THR - 0.5) * 0.5
    img[adv] = ADV[np.clip((av * 4).astype(int), 0, 3)][adv]
    for (vx, side) in VASA:
        vy = YC + side * (R0 + WALL * 0.86)
        m = adv & (np.hypot(XX - vx, (YY - vy) * 1.6) < 2.2)
        img[m] = c('c02030')
    # 중막: 탄력 섬유가 물결처럼(부풀면 펴짐)
    amp = 1.4 * (1 - 0.8 * P)[None, :]
    wave = np.sin((d - rr) * 2.3 + np.sin(XX * 0.32 - t * 0.6) * amp * 2.2)
    shade = np.clip(0.55 + 0.25 * np.cos((d - rr) / ww * 3.1) + (THR - 0.5) * 0.3, 0, 0.99)
    img[media] = MEDIA[(shade * 4).astype(int)][media]
    img[media & (wave > 0.78)] = ELASTIN
    img[intima] = INTIMA
    # 혈관 속: 원통처럼 가운데가 밝게
    k = np.clip(d / rr, 0, 1)
    lv = np.clip(np.sqrt(1 - k * k) * 0.85 + (THR - 0.5) * 0.3, 0, 0.99)
    img[lumen] = PLASMA[(lv * 4).astype(int)][lumen]
    # 적혈구·백혈구·혈소판: 가운데가 빠르게(포물선), 맥박이 지날 때 확 밀림
    x = CELLS['x']; yf = CELLS['yf']
    xi = np.clip(x.astype(int), 0, W - 1)
    u = 34 * (1 - yf ** 2) * (0.35 + 2.2 * P[xi])
    CELLS['x'] = x + u * dt
    wrap = CELLS['x'] > W + 8
    CELLS['x'][wrap] -= W + 16; CELLS['yf'][wrap] = rng.uniform(-0.9, 0.9, wrap.sum())
    order = np.argsort(np.abs(CELLS['yf']))[::-1]
    for i in order:
        X = int(CELLS['x'][i]); kind = CELLS['kind'][i]
        if X < -8 or X > W + 8: continue
        Y = int(YC + CELLS['yf'][i] * r[min(W - 1, max(0, X))] * 0.86)
        if kind < 0.015:   # 백혈구
            for yy in range(-3, 4):
                for xx in range(-3, 4):
                    if xx * xx + yy * yy <= 10 and 0 <= X + xx < W:
                        img[Y + yy, X + xx] = c('d8cce8') if xx * xx + yy * yy > 2 else c('8a6aa8')
            continue
        if kind < 0.12:   # 혈소판
            if 0 <= X < W - 1: img[Y, X:X + 2] = c('e8c070')
            continue
        spr = SPR_FACE if (kind + 0.3 * math.sin(t * 2 + CELLS['ph'][i])) % 1 < 0.55 else SPR_SIDE
        oy, ox = len(spr) // 2, len(spr[0]) // 2
        for yy, row in enumerate(spr):
            for xx, ch in enumerate(row):
                if RBC.get(ch) is not None:
                    X2, Y2 = X + xx - ox, Y + yy - oy
                    if 0 <= X2 < W and 0 <= Y2 < H and lumen[Y2, X2]: img[Y2, X2] = RBC[ch]
    # 흐름 화살표(혈관 속) + 부푸는 곳 위아래 화살표
    for k_ in range(4):
        ax = (k_ * 40 + t * 40 * (1 + 2 * P.mean())) % (W + 20) - 10
        chevron(img, ax, YC, 1, 0, c('ffffff'), size=4)
    peak = int(np.argmax(P))
    if P[peak] > 0.55 and 6 < peak < W - 6:
        top = YC - r[peak] - w[peak] - 4; bot = YC + r[peak] + w[peak] + 4
        chevron(img, peak, top, 0, -1, c('ffd84a'), size=3); chevron(img, peak, bot, 0, 1, c('ffd84a'), size=3)
    if show_labels:
        text_fn(img, '중막(탄력섬유)', 4, int(YC - R0 - WALL - 14), c('ffc0b0'), font, box=c('1c0e14'))
        text_fn(img, '적혈구', 92, int(YC + R0 + WALL + 4), c('ffa0a0'), font, box=c('1c0e14'))
    return P

def chevron(img, x, y, dx, dy, col, size=3):
    """방향(dx,dy)으로 향하는 '>' 모양 화살표, 어두운 그림자 포함."""
    nx, ny = -dy, dx
    pts = []
    for s in np.linspace(0, 1, size * 3):
        for sign in (-1, 1):
            px = x + dx * size * (1 - s) * 0.9 - dx * size * 0.1 + nx * sign * size * s
            py = y + dy * size * (1 - s) * 0.9 - dy * size * 0.1 + ny * sign * size * s
            pts.append((px - dx * s * size * 0.6, py - dy * s * size * 0.6))
    for (px, py) in pts:
        X, Y = int(round(px)), int(round(py))
        if 0 <= X + 1 < W and 0 <= Y + 1 < H: img[Y + 1, X + 1] = c('100408')
    for (px, py) in pts:
        X, Y = int(round(px)), int(round(py))
        if 0 <= X < W and 0 <= Y < H: img[Y, X] = col

def path_arrows(img, P, G, moving, offset, col, spacing=20):
    """경로를 따라 흐르는 화살표. moving[g]가 참인 구간에서만 보임."""
    n = len(P)
    for k in range(int(offset) % spacing, n - 3, spacing):
        g = G[k]
        if not moving[g]: continue
        x, y = P[k]; x2, y2 = P[min(n - 1, k + 3)]
        dx, dy = x2 - x, y2 - y; ln = math.hypot(dx, dy) or 1
        chevron(img, x, y, dx / ln, dy / ln, col, size=3)
