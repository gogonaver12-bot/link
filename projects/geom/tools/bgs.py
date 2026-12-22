# 전투 배경 3곳 (480x400 기기 픽셀 = 논리 240x200): 디더링 하늘, 겹겹 실루엣, 빛, 질감
import numpy as np, sys
from PIL import Image
W, H = 480, 400; GY = 276  # 땅 시작 (논리 138)
B4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
YY, XX = np.mgrid[0:H, 0:W].astype(float)
BAY = B4[(YY.astype(int)) % 4, (XX.astype(int)) % 4]

def hx(h): h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)

def ramp_fill(img, mask, t, cols):
    """t(0..1) 값을 색 단계로 바꾸되 경계는 4x4 순서 디더링"""
    cols = [hx(c) for c in cols]; n = len(cols)
    v = np.clip(t, 0, 0.9999) * (n - 1); i0 = np.floor(v).astype(int); fr = v - i0
    idx = np.clip(i0 + (fr > BAY), 0, n - 1)
    pal = np.array(cols)
    img[mask] = pal[idx][mask]

def noise(seed, scale, octaves=4):
    rng = np.random.default_rng(seed); out = np.zeros((H, W)); amp = 1; tot = 0
    for o in range(octaves):
        s = scale / (2 ** o); gh, gw = int(H / s) + 3, int(W / s) + 3
        g = rng.random((gh, gw)); y = YY / s; x = XX / s; y0 = y.astype(int); x0 = x.astype(int); fy = y - y0; fx = x - x0
        fy = fy * fy * (3 - 2 * fy); fx = fx * fx * (3 - 2 * fx)
        v = (g[y0, x0] * (1 - fx) + g[y0, x0 + 1] * fx) * (1 - fy) + (g[y0 + 1, x0] * (1 - fx) + g[y0 + 1, x0 + 1] * fx) * fy
        out += v * amp; tot += amp; amp *= 0.5
    return out / tot

def noise1(seed, scale, n=W, octaves=4):
    rng = np.random.default_rng(seed); x = np.arange(n, dtype=float); out = np.zeros(n); amp = 1; tot = 0
    for o in range(octaves):
        s = scale / (2 ** o); g = rng.random(int(n / s) + 3); xi = (x / s).astype(int); f = x / s - xi; f = f * f * (3 - 2 * f)
        out += (g[xi] * (1 - f) + g[xi + 1] * f) * amp; tot += amp; amp *= 0.5
    return out / tot

def sh1(m):
    o = np.zeros_like(m); o[:-1] = m[1:]; return o

def put(img, mask, col): img[mask] = hx(col)

def circle(cx, cy, r): return (XX - cx) ** 2 + (YY - cy) ** 2 < r * r

def poly_mask(pts):
    from PIL import ImageDraw
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).polygon([tuple(p) for p in pts], fill=1); return np.array(m) > 0

def pine(img, cx, base, h, w, dark, lit, seed, lit_side=1):
    """층진 전나무: 층마다 톱니 가장자리, 달빛 쪽 가장자리 밝게"""
    rng = np.random.default_rng(seed); layers = max(3, int(h / 14))
    put(img, (abs(XX - cx) < max(1.5, w * 0.06)) & (YY > base - h * 0.25) & (YY < base), dark)
    for i in range(layers):
        t = i / layers; top = base - h + h * t * 0.92; bot = top + h / layers * 1.7; half = w * (0.22 + 0.78 * (t + 1 / layers) * 0.95) / 2
        pts = [(cx, top)]
        k = 7
        for j in range(k + 1):
            u = j / k; pts.append((cx + half * u + rng.uniform(-1.5, 1.5), top + (bot - top) * (0.4 + 0.6 * u) + (2 if j % 2 else -1)))
        for j in range(k, -1, -1):
            u = j / k; pts.append((cx - half * u + rng.uniform(-1.5, 1.5), top + (bot - top) * (0.4 + 0.6 * u) + (2 if j % 2 else -1)))
        m = poly_mask(pts); put(img, m, dark)
        if lit:
            edge = m & ~np.roll(m, -2 * lit_side, 1) | (m & ~np.roll(m, 2, 0) & ((XX - cx) * lit_side > 0))
            put(img, edge & ((XX - cx) * lit_side > -half * 0.2), lit)

def finish(img, path):
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), 'RGB').save(path)

# ---------------- 어두운 숲 ----------------
def forest():
    img = np.zeros((H, W, 3))
    sky = YY < GY
    ramp_fill(img, sky, YY / GY, ['#0a1424', '#0f1d30', '#14283c', '#1a3448', '#224354', '#2c5560', '#3a6866', '#4c7a6c'])
    # 달 + 달무리
    mx, my = 372, 70; d = np.sqrt((XX - mx) ** 2 + (YY - my) ** 2)
    halo = sky & (d < 110); t = np.clip(1 - d / 110, 0, 1) ** 2
    base = img.copy(); ramp_fill(base, halo, t, ['#1a3448', '#2a4e5a', '#3e6a6a', '#5a8a7a'])
    sel = halo & (t * 4 > BAY); img[sel] = base[sel]
    put(img, circle(mx, my, 23), '#dfe8c8'); put(img, circle(mx, my, 23) & ~circle(mx - 3, my - 3, 21), '#b8c8a4')
    for (u, v, r) in ((-7, -5, 4), (6, 4, 5), (-3, 9, 3), (9, -8, 2.5)): put(img, circle(mx + u, my + v, r), '#c4d2ae')
    # 별
    rng = np.random.default_rng(4)
    for _ in range(70):
        x, y = rng.integers(0, W), rng.integers(0, 150)
        if d[y, x] > 40: img[y, x] = hx('#c8dce8' if rng.random() < 0.7 else '#ffffff')
    # 구름 띠 (달 앞을 지나감)
    n = noise(11, 90); cl = sky & (n > 0.6) & (YY < 160) & (np.abs(YY - (60 + 40 * np.sin(XX / 120))) < 34)
    t = (n - 0.6) / 0.25; tmp = img.copy(); ramp_fill(tmp, cl, t, ['#1e3a4c', '#2a4c5a', '#3c6468', '#5a8278']); img[cl] = tmp[cl]
    # 먼 산 능선
    ridge = 170 + noise1(3, 160) * 70 - 20
    m = (YY > ridge[None, :]) & sky; ramp_fill(img, m, (YY - 150) / 130, ['#1c3644', '#1a3340', '#18303c'])
    put(img, m & ~np.roll(m, 1, 0) & (XX > 200), '#2e5058')
    # 안개 띠
    fog = sky & (np.abs(YY - 222) < 16); tmp = img.copy(); ramp_fill(tmp, fog, 1 - np.abs(YY - 222) / 16, ['#1a3340', '#24434e', '#2e525a']); img[fog & (BAY < 0.6)] = tmp[fog & (BAY < 0.6)]
    # 먼 나무 줄
    rng = np.random.default_rng(7)
    for i in range(24):
        cx = i * 21 + rng.uniform(-9, 9); h = rng.uniform(40, 86); pine(img, cx, GY + 6 + rng.uniform(-6, 4), h, h * rng.uniform(0.42, 0.68), '#132a32', '#20424a', 100 + i)
    fog2 = (np.abs(YY - 262) < 12) & (YY < GY + 4); tmp = img.copy(); ramp_fill(tmp, fog2, 1 - np.abs(YY - 262) / 12, ['#16303a', '#203e48', '#2a4c54']); img[fog2 & (BAY < 0.45)] = tmp[fog2 & (BAY < 0.45)]
    # 가까운 나무 줄
    for i in range(14):
        cx = i * 37 + rng.uniform(-12, 12); h = rng.uniform(96, 175); pine(img, cx, GY + 14 + rng.uniform(-4, 6), h, h * rng.uniform(0.36, 0.56), '#0a1a1e', '#173238', 200 + i)
    # 땅
    g = YY >= GY
    gn = noise(21, 40)
    ramp_fill(img, g, np.clip((YY - GY) / (H - GY) * 0.8 + (gn - 0.5) * 0.5, 0, 1), ['#2a4630', '#223c28', '#1b3222', '#15291c', '#102016', '#0a1610'])
    # 흙길 (오른쪽 안쪽으로 굽어 사라짐)
    pc = 300 - (YY - GY) * 0.9 + 26 * np.sin((YY - GY) / 22); pw = 5 + (YY - GY) * 0.42
    path = g & (np.abs(XX - pc) < pw); tp = (np.abs(XX - pc) / pw)
    tmp = img.copy(); ramp_fill(tmp, path, np.clip(tp * 0.7 + (gn - 0.5) * 0.6, 0, 1), ['#5a4a34', '#4a3c2a', '#3a3022', '#2c2418']); img[path] = tmp[path]
    # 풀 잎
    rng = np.random.default_rng(9)
    for _ in range(650):
        x, y = rng.integers(0, W), rng.integers(GY + 2, H)
        if path[y, x] and rng.random() < 0.8: continue
        hgt = 2 + int((y - GY) / 30) + rng.integers(0, 3); col = hx(['#305a34', '#3c6a3a', '#2a4e2e'][rng.integers(0, 3)])
        for k in range(hgt):
            yy, xx = y - k, x + (k // 2) * (1 if rng.random() < 0.5 else -1)
            if 0 <= yy < H and 0 <= xx < W: img[yy, xx] = col if k < hgt - 1 else col * 1.25
    # 작은 꽃·버섯 빛
    for _ in range(26):
        x, y = rng.integers(8, W - 8), rng.integers(GY + 8, H - 4)
        if path[y, x]: continue
        c = hx(['#8ad8c8', '#e8d070', '#c8a0e0'][rng.integers(0, 3)]); img[y, x] = c; img[y - 1, x] = c * 0.8
    # 달빛 비추는 땅 (밝은 얼룩)
    lt = g & (noise(31, 50) > 0.62) & (YY < 330); img[lt & (BAY < 0.35)] = img[lt & (BAY < 0.35)] * 1.18
    # 앞쪽 테두리: 왼쪽·오른쪽 큰 나무줄기와 가지
    for (x0, x1) in ((0, 26), (W - 22, W)):
        trunk = (XX >= x0) & (XX < x1); put(img, trunk, '#0a1410')
        bark = trunk & (((YY + XX * 3) % 11) < 2); put(img, bark, '#14221c')
        edge = trunk & ((XX == x1 - 1) if x0 == 0 else (XX == x0)); put(img, edge, '#1e3a34')
    leaves = (noise(41, 22) > 0.52) & (YY < 70) & ((XX < 110) | (XX > 400)); put(img, leaves, '#0a1612')
    put(img, leaves & ~np.roll(leaves, 1, 0) & (noise(42, 6) > 0.5), '#183028')
    fg = (YY > H - 10 - noise1(5, 30)[None, :] * 14); put(img, fg, '#08120c')
    return img

# ---------------- 버려진 성 ----------------
def castle():
    img = np.zeros((H, W, 3)); sky = YY < GY
    ramp_fill(img, sky, YY / GY, ['#0e0820', '#1a0e30', '#28143e', '#3a1c4a', '#522650', '#6e3254', '#8e4256', '#b05a56'])
    rng = np.random.default_rng(2)
    for _ in range(60):
        x, y = rng.integers(0, W), rng.integers(0, 120); img[y, x] = hx('#ffd8e8' if rng.random() < 0.6 else '#ffffff')
    # 큰 달 (낮게, 붉은 기운)
    mx, my = 96, 92; d = np.sqrt((XX - mx) ** 2 + (YY - my) ** 2)
    halo = sky & (d < 80); t = np.clip(1 - d / 80, 0, 1) ** 2; tmp = img.copy(); ramp_fill(tmp, halo, t, ['#3a1c4a', '#5a2a58', '#7e3c5e', '#a05462']); img[halo & (t > 0.1)] = tmp[halo & (t > 0.1)]
    put(img, circle(mx, my, 30), '#f4d0c0'); put(img, circle(mx, my, 30) & ~circle(mx - 4, my - 4, 28), '#d8a8a0')
    for (u, v, r) in ((-9, -6, 5), (8, 6, 6), (-2, 13, 4), (12, -10, 3)): put(img, circle(mx + u, my + v, r), '#e0b8ac')
    # 구름
    n = noise(13, 80); cl = sky & (n > 0.58) & (YY < 200) & (YY > 40); t = (n - 0.58) / 0.25
    tmp = img.copy(); ramp_fill(tmp, cl, t, ['#2a1640', '#3e2050', '#5a2e5a', '#7a4060']); img[cl] = tmp[cl]
    # 먼 산
    ridge = 200 + noise1(8, 150) * 50 - 10; m = sky & (YY > ridge[None, :]); put(img, m, '#2a163a'); put(img, m & ~np.roll(m, 1, 0), '#4a2a52')
    # 성 실루엣 (먼 성)
    far = np.zeros((H, W), bool); wins = []
    def tower(x, y, w, h, roof=True, wl=None):
        nonlocal far
        far |= (XX >= x) & (XX < x + w) & (YY >= y) & (YY < y + h)
        if roof:
            far |= poly_mask([(x - 3, y), (x + w + 3, y), (x + w / 2, y - w * 1.3)])
            far |= (np.abs(XX - (x + w / 2)) < 0.8) & (YY > y - w * 1.3 - 8) & (YY < y - w * 1.3)
        else:
            for k in range(0, w, 6): far |= (XX >= x + k) & (XX < x + k + 3) & (YY >= y - 5) & (YY < y)
        for j in range(2 if h > 70 else 1): wins.append((x + w / 2 - 1.5, y + 14 + j * 30))
    tower(150, 120, 26, 160); tower(196, 150, 60, 130, roof=False); tower(262, 96, 30, 184); tower(306, 140, 46, 140, roof=False); tower(356, 118, 24, 162)
    tower(120, 170, 30, 110, roof=False)
    for (x, y, w) in ((150, 120, 26), (262, 96, 30), (356, 118, 24)):   # 뾰족 첨탑 장식
        tip = y - w * 1.3; far |= (np.abs(XX - (x + w / 2)) < 1.6) & (np.abs(YY - (tip - 10)) < 1.6)
    rub = poly_mask([(196, 150), (204, 142), (214, 150)]) | poly_mask([(300, 140), (312, 132), (320, 140)]); far |= rub
    far &= sky | (YY < GY + 4)
    put(img, far, '#1c1028')
    put(img, far & ~np.roll(far, -1, 1) & (XX > 200), '#3a2240')   # 달 반대쪽 아닌… 윤곽
    put(img, far & ~np.roll(far, 1, 1) & (XX < 330), '#4e2c4e')   # 달빛 왼쪽 가장자리
    # 무너진 틈
    gap = poly_mask([(222, 150), (236, 150), (230, 176)]); put(img, gap & far, '#3a1c4a')
    for (wx, wy) in wins:
        put(img, (XX >= wx) & (XX < wx + 3) & (YY >= wy) & (YY < wy + 6), '#ffb84a'); put(img, (XX >= wx) & (XX < wx + 3) & (YY >= wy) & (YY < wy + 2), '#ffe08a')
    for (wx, wy) in ((210, 190), (226, 200), (318, 170), (334, 196), (130, 200)):
        put(img, (XX >= wx) & (XX < wx + 3) & (YY >= wy) & (YY < wy + 5), '#ff9a3a')
    # 안개
    fog = sky & (np.abs(YY - 250) < 20); tmp = img.copy(); ramp_fill(tmp, fog, 1 - np.abs(YY - 250) / 20, ['#2a163a', '#3a2048', '#4c2a54']); img[fog & (BAY < 0.5)] = tmp[fog & (BAY < 0.5)]
    # 가까운 부서진 성벽
    wall = (YY > 232 + noise1(14, 40) * 26) & (YY < GY + 4); put(img, wall, '#160c20')
    for r in range(232, GY, 7):
        put(img, wall & (YY == r) & (noise(15, 30) > 0.45), '#24162e')
    put(img, wall & ~np.roll(wall, 1, 0), '#3a2442')
    # 바닥: 돌판 (원근)
    g = YY >= GY; tt = (YY - GY) / (H - GY)
    ramp_fill(img, g, np.clip(tt * 0.9 + (noise(16, 30) - 0.5) * 0.4, 0, 1), ['#4a3e5a', '#3e344e', '#342b42', '#2a2236', '#20192a', '#16111e'])
    rows = [GY]; y = GY; hgt = 6
    while y < H: y += hgt; rows.append(y); hgt *= 1.32
    for i, ry in enumerate(rows):
        ry = int(ry)
        if ry < H: put(img, (YY == ry), '#1a1424');
        if ry + 1 < H: img[ry + 1, :] = np.maximum(img[ry + 1, :] * 1.15, 0)
        if i + 1 < len(rows):
            y0, y1 = ry, min(H, int(rows[i + 1])); seg = max(12, (y1 - y0) * 3.2)
            off = (i % 2) * seg / 2
            for x in np.arange(-off, W + seg, seg):
                xx = int(240 + (x - 240) * (1 + (y0 - GY) / 220))
                if 0 <= xx < W: img[y0:y1, xx] = hx('#1a1424')
    # 이끼·금
    moss = g & (noise(17, 14) > 0.76); put(img, moss & (BAY < 0.4), '#34402e')
    cr = g & (noise(18, 5) > 0.83); put(img, cr, '#1a1424')
    # 기둥과 깃발 (양옆 앞쪽)
    for x0, w in ((4, 30), (W - 34, 30)):
        col = (XX >= x0) & (XX < x0 + w) & (YY > 40); put(img, col, '#2a2236')
        put(img, col & (XX < x0 + 6), '#4a3e58'); put(img, col & (XX > x0 + w - 6), '#1a1424')
        for k in range(48, H, 22): put(img, col & (YY >= k) & (YY < k + 2), '#1a1424')
        put(img, (XX >= x0 - 4) & (XX < x0 + w + 4) & (YY >= 36) & (YY < 46), '#3a3048'); put(img, (XX >= x0 - 4) & (XX < x0 + w + 4) & (YY == 36), '#5a4e68')
        bx = x0 + (w + 10 if x0 < 100 else -26)
        ban = poly_mask([(bx, 70), (bx + 18, 70), (bx + 18, 140), (bx + 9, 130), (bx, 140)]); put(img, ban, '#7a1e2a')
        put(img, ban & (XX < bx + 4), '#9a2a34'); put(img, ban & (XX > bx + 14), '#561420')
        put(img, ban & circle(bx + 9, 96, 5), '#d9a441'); put(img, ban & circle(bx + 9, 96, 2.5), '#7a1e2a')
        put(img, (XX >= bx - 2) & (XX < bx + 20) & (YY >= 66) & (YY < 70), '#d9a441')
    return img

# ---------------- 화산 요새 ----------------
def volcano():
    img = np.zeros((H, W, 3)); sky = YY < GY
    ramp_fill(img, sky, YY / GY, ['#0e0408', '#1c060c', '#2e0a10', '#481014', '#6a1a16', '#922a18', '#ba421a', '#de6420'])
    # 재 구름
    for (y0, amp, sd, c1, c2) in ((18, 26, 40, '#16060a', '#3a1410'), (58, 30, 41, '#22080c', '#5a1e12'), (120, 18, 42, '#3a0e10', '#8a3016')):
        top = y0 + noise1(sd, 90) * amp; bot = top + 10 + noise1(sd + 50, 60) * 22
        band = sky & (YY > top[None, :]) & (YY < bot[None, :]); put(img, band & (BAY < 0.75), c1); put(img, band & ~sh1(band), c2)
    # 먼 화산 두 개
    v1 = poly_mask([(40, GY), (170, 96), (210, 96), (330, GY)]); v2 = poly_mask([(250, GY), (370, 150), (392, 150), (480, 240), (480, GY)])
    for m, c1, c2 in ((v2, '#24080c', '#3a1012'), (v1, '#2a0a0e', '#46141a')):
        put(img, m, c1); put(img, m & (noise(22, 18) > 0.62), c2)
    # 분화구 빛과 연기 기둥
    pn = noise(33, 10); plume = sky & (np.abs(XX - 192 - (96 - YY) * 0.25) < 5 + (96 - YY) * 0.32 + (pn - 0.5) * 14) & (YY < 96)
    tmp = img.copy(); ramp_fill(tmp, plume, np.clip(noise(23, 16) * 1.2 - 0.1, 0, 1), ['#1a0608', '#2a0c0e', '#3a120e', '#5a1c10']); img[plume] = tmp[plume]
    put(img, (np.abs(XX - 190) < 20) & (YY >= 94) & (YY < 100) & v1 | ((np.abs(XX - 190) < 20) & (YY >= 94) & (YY < 98)), '#ff8a2a')
    put(img, (np.abs(XX - 190) < 12) & (YY >= 94) & (YY < 96), '#ffd060')
    # 용암 줄기 (구불구불)
    rng = np.random.default_rng(5)
    for k, (sx, dx) in enumerate(((184, -0.55), (196, 0.5), (190, 0.05))):
        x, y = float(sx), 98.0; pts = []
        while y < GY:
            x += dx + rng.normal(0, 0.6); y += 1; pts.append((x, y))
        for i, (x, y) in enumerate(pts):
            w = 1.2 + i / len(pts) * 2.4; xi = int(x); yi = int(y)
            img[yi, max(0, int(x - w - 1)):int(x + w + 2)] = hx('#6a1a10')
            img[yi, max(0, int(x - w)):int(x + w + 1)] = hx('#ff6a1a')
            img[yi, max(0, int(x - w * 0.4)):int(x + w * 0.4 + 1)] = hx('#ffc04a')
    # 요새 실루엣 (오른쪽 능선 위)
    fort = np.zeros((H, W), bool)
    for (x, y, w, h) in ((330, 180, 18, 70), (352, 200, 50, 60), (404, 170, 20, 80), (426, 196, 34, 60)):
        fort |= (XX >= x) & (XX < x + w) & (YY >= y) & (YY < y + h)
        for k in range(0, w, 6): fort |= (XX >= x + k) & (XX < x + k + 3) & (YY >= y - 5) & (YY < y)
    fort |= poly_mask([(328, 180), (350, 180), (339, 156)]) | poly_mask([(402, 170), (426, 170), (414, 142)])
    put(img, fort, '#14060a'); put(img, fort & ~np.roll(fort, 1, 0), '#5a1a14')
    for (wx, wy) in ((337, 196), (337, 216), (370, 214), (386, 214), (412, 186), (412, 210), (440, 212)):
        put(img, (XX >= wx) & (XX < wx + 3) & (YY >= wy) & (YY < wy + 5), '#ff8a2a')
    # 가까운 바위 능선
    ridge = 236 + noise1(24, 50) * 34; m = sky & (YY > ridge[None, :]) | ((YY >= GY - 2) & (YY < GY + 2))
    put(img, m, '#1a080a'); put(img, m & ~np.roll(m, 2, 0), '#6a2414')
    # 땅: 현무암과 용암 균열
    g = YY >= GY
    ramp_fill(img, g, np.clip((YY - GY) / (H - GY) * 0.8 + (noise(25, 24) - 0.5) * 0.5, 0, 1), ['#3e1c16', '#321612', '#28110e', '#1e0d0b', '#160909', '#0e0606'])
    rock = g & (noise(26, 12) > 0.64); put(img, rock & (BAY < 0.5), '#4a241a')
    # 용암 균열: 보로노이 경계
    pts = np.random.default_rng(27).random((26, 2)) * [W, H - GY] + [0, GY]
    dd = np.stack([np.sqrt((XX - px) ** 2 + ((YY - py) * 1.8) ** 2) for px, py in pts]); s = np.sort(dd, 0)
    cn = noise(29, 40) > 0.5
    crack = g & (s[1] - s[0] < 1.6) & (YY > GY + 6) & cn
    glow = g & (s[1] - s[0] < 5) & (YY > GY + 6) & cn
    put(img, g & (s[1] - s[0] < 1.2) & ~cn & (YY > GY + 6), '#120707')
    img[glow & ~crack & (BAY < 0.45)] = hx('#5a1c10')
    put(img, crack, '#e04a12'); put(img, crack & (s[1] - s[0] < 0.6), '#ffa030')
    # 양옆 앞쪽 바위
    for side in (0, 1):
        edge = noise1(28 + side, 40, H)
        m = (XX < 16 + edge[:, None] * 30) if side == 0 else (XX > W - 16 - edge[:, None] * 30)
        m &= YY > 120; put(img, m, '#0e0506')
        put(img, m & ~(np.roll(m, -1, 1) if side == 0 else np.roll(m, 1, 1)), '#6a2414')
    fg = (YY > H - 8 - noise1(6, 26)[None, :] * 12); put(img, fg, '#0a0405')
    return img

BGS = {'forest': forest, 'castle': castle, 'volcano': volcano}
if __name__ == '__main__':
    for k in (sys.argv[1:] or BGS):
        finish(BGS[k](), f'/tmp/bg_{k}.png'); print(k)
