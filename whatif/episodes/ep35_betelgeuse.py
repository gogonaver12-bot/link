"""만약에 #35 — 베텔게우스가 폭발하면? / What if Betelgeuse exploded?  (STYLE v2)"""
import math, numpy as np
from whatif_core import *
from kit2430 import vgrad, smooth_cols, ellipse, ell_mask, mix, poly, line, outline_out, edge_of, OUT
import render_whatif as rw

N = 35
STYLE = 'v2'
# --- 사실 (NASA Watch the Skies 2024-09-06, ANU 2020, Chandra 2023, astronomy.com/UCSB Goldberg & Bauer) ---
D_LY = 548.0                 # NASA: roughly 548 light-years (uncertain; ANU 2020: ~530)
R_SUN_X = 724.0              # NASA: radius ~724 x Sun
R_SUN_KM = 695700.0
AU_KM = 149597870.7
R_BETEL_AU = R_SUN_X * R_SUN_KM / AU_KM
ORB = {'Mercury': 0.387, 'Venus': 0.723, 'Earth': 1.0, 'Mars': 1.524, 'Jupiter': 5.203}   # AU, NASA planetary fact sheet
SAFE_LY = 160.0              # Chandra (Brunton et al. 2023): X-ray danger up to ~160 ly
FARTHER = D_LY / SAFE_LY
LIFE_YR = 100000             # NASA/ANU: explode within ~100,000 years
HALF_MOON_FAINTER = 9        # astronomy.com: half Moon ~9x fainter than full Moon
LY_KM = 9.4607e12
FACTS = {'distance_ly': D_LY, 'radius_x_sun': R_SUN_X, 'radius_au': R_BETEL_AU, 'mars_orbit_au': ORB['Mars'],
         'jupiter_orbit_au': ORB['Jupiter'], 'xray_danger_ly': SAFE_LY, 'times_farther_than_danger': FARTHER,
         'distance_miles': D_LY * LY_KM * MPH, 'explode_within_years': LIFE_YR}
CHECKS = [f'Betelgeuse radius: 724 x 695,700 km = {R_SUN_X * R_SUN_KM:,.0f} km = {R_BETEL_AU:.2f} AU > Mars orbit 1.524 AU, < Jupiter 5.203 AU',
          f'Width ratio equals radius ratio: diameter = 724 x Sun diameter',
          f'Safety: 548 ly / 160 ly X-ray danger radius = {FARTHER:.2f}x farther',
          f'Distance in miles: 548 x 9.4607e12 km x 0.6214 = {D_LY * LY_KM * MPH:.3g} miles',
          'Light seen today left Betelgeuse about 548 years earlier (light-year definition)']

HOOK_NUM = {'en': (D_LY, 0), 'ko': (D_LY, 0)}
TX = {
 'en': dict(t1='What if Betelgeuse exploded?', t2='{n} ly away', next='Poles flip?',
            l_orion='ORION', l_bet='BETELGEUSE', l_sun='SUN', l_mars='MARS ORBIT', l_jup='JUPITER',
            l_sn='SUPERNOVA', l_moon='HALF MOON', l_earth='EARTH', l_safe='SAFE', l_zone='X-RAY ZONE', l_day='DAY'),
 'ko': dict(t1='베텔게우스가 폭발하면?', t2='거리 {n}광년', next='자기장 역전?',
            l_orion='오리온', l_bet='베텔게우스', l_sun='태양', l_mars='화성 궤도', l_jup='목성',
            l_sn='초신성', l_moon='반달', l_earth='지구', l_safe='안전', l_zone='X선 위험', l_day='일'),
}
CAPS = {
 'en': [(0.2, 2.0, f'{D_LY:.0f} light-years away, yet seen in daylight'), (2.0, 4.0, "Here's what you'd actually see"),
        (4.0, 7.0, "Betelgeuse is the red star on Orion's shoulder"),
        (7.0, 10.0, f'About {R_SUN_X:.0f} times wider than the Sun, past Mars'),
        (10.0, 13.0, 'One day its core collapses and the star explodes'),
        (13.0, 16.0, "In a split second, the Sun's lifetime of energy"),
        (16.0, 19.0, 'From Earth, it could shine like a half Moon'),
        (19.0, 22.0, 'Bright enough to see in daylight for months'),
        (22.0, 25.0, f'Its deadly X-rays reach only about {SAFE_LY:.0f} light-years'),
        (25.0, 28.6, f'At {D_LY:.0f} light-years away, Earth would be safe')],
 'ko': [(0.2, 2.0, f'{D_LY:.0f}광년 떨어졌는데 낮에도 보여요'), (2.0, 4.0, '실제로 보이는 모습은'),
        (4.0, 7.0, '베텔게우스는 오리온자리 어깨의 붉은 별'),
        (7.0, 10.0, f'지름이 태양의 약 {R_SUN_X:.0f}배라 화성 궤도보다 커요'),
        (10.0, 13.0, '언젠가 중심핵이 무너지면 별이 폭발해요'),
        (13.0, 16.0, '순식간에 태양이 평생 낼 에너지를 내뿜어요'),
        (16.0, 19.0, '지구에선 반달만큼 밝게 빛날 수 있어요'),
        (19.0, 22.0, '몇 달 동안 낮에도 보일 만큼 밝아요'),
        (22.0, 25.0, f'위험한 X선은 약 {SAFE_LY:.0f}광년까지만 닿아요'),
        (25.0, 28.6, f'{D_LY:.0f}광년 떨어진 지구는 안전해요')],
}
SFX = [(0.0, 'rise', 0.8), (1.0, 'boom', 0.7), (4.0, 'whoosh', 0.8), (7.0, 'ding', 0.5), (10.0, 'rumble', 0.6),
       (11.5, 'boom', 1.0), (13.5, 'zap', 0.5), (16.0, 'whoosh', 0.8), (19.0, 'ding', 0.5), (22.0, 'whoosh', 0.8),
       (24.0, 'beep', 0.5), (26.0, 'ding', 0.6)]

# ---------- 그림 도구 (이 편 전용) ----------
REDR = ramp('3a0a06', '7a1a0a', 'b8360e', 'e0601c', 'ff9a3a')
HOTR = ramp('6a2a10', 'c86a28', 'f8b048', 'fff0a0', 'ffffff')
BLUW = c('cfe6ff')
NOISE = rw.vnoise(96, 96, 4, 35)
NOISE2 = rw.vnoise(96, 96, 3, 77)

def _voronoi(n=64, pts=70, seed=5):
    r = np.random.default_rng(seed); P = r.random((pts, 2)) * n
    yy, xx = np.mgrid[0:n, 0:n]
    ds = []
    for (px, py) in P:
        dx = np.abs(xx - px); dx = np.minimum(dx, n - dx); dy = np.abs(yy - py); dy = np.minimum(dy, n - dy)
        ds.append(np.hypot(dx, dy))
    ds = np.sort(np.array(ds), 0)
    lane = np.clip((ds[1] - ds[0]) / 2.2, 0, 1)          # 0 = 칸 경계(어두운 골)
    cen = 1 - np.clip(ds[0] / (ds[0].max() * 0.8), 0, 1)  # 칸 가운데 밝음
    return lane * (0.55 + 0.45 * cen)
GRAN = _voronoi()

def lbl(ctx, s, ax, ay, col=WHITE, scale=1):
    """그림 좌표(ax, ay) 가운데 맞춤 이름표. 화면 밖으로 안 나가게 x를 자름."""
    w = UNI.getlength(s) * scale
    x = min(max(4, ax * 1.5 - w / 2), 266 - w)
    ctx.text(s, max(120, min(262, ay * 1.5)), col, scale, center=False, x=x)

def night_sky(img, t, seed=35, n=170, drift=1.5, ymax=H):
    """밤하늘 + 계속 반짝이는 별(밝기가 매 프레임 조금씩 바뀜 → 정지 화면 방지)."""
    vgrad(img, smooth_cols([c('04050f'), c('0a0c24'), c('141a3c')], 12), 0, H)
    r = np.random.default_rng(seed)
    X = r.random(n) * W; Y = r.random(n) * ymax; B = r.random(n); PH = r.random(n) * 6.28; F = 4 + r.random(n) * 5
    xs = ((X - t * drift * (0.4 + B)) % W).astype(int); ys = Y.astype(int)
    v = np.clip(B * (0.55 + 0.45 * np.sin(t * F + PH)), 0, 1)
    cool = (B > 0.75)
    tint = np.where(cool[:, None], np.array([[200, 215, 255]]), np.array([[255, 255, 255]]))
    ok = ys < H
    img[ys[ok], xs[ok]] = img[ys[ok], xs[ok]] * (1 - v[ok, None]) + tint[ok] * v[ok, None]

def meteors(img, t, n=3, period=1.4, ymax=170):
    """별똥별: 짧고 빠른 빛줄기(매 프레임 크게 움직임)."""
    for k in range(n):
        q = (t + k * period / n) / period; cyc = math.floor(q); p = q - cyc
        if p > 0.4: continue
        r = np.random.default_rng(int(cyc) * 7 + k * 101 + 1000)
        x0 = r.random() * W; y0 = 70 + r.random() * (ymax - 110)
        ang = 2.3 + r.random() * 0.5
        d = p / 0.4 * 70
        for j in range(10):
            dd = d - j * 1.2
            if dd < 0: break
            a = (1 - j / 10) * (1 - max(0, p - 0.3) / 0.1)
            x, y = x0 + dd * math.cos(ang), y0 + dd * math.sin(ang) * 0.6
            xi, yi = int(x), int(y)
            if 0 <= xi < W and 0 <= yi < H: img[yi, xi] = img[yi, xi] * (1 - a) + c('e8f0ff') * a

def star_pt(img, x, y, col, s=1, spikes=0, ph=0.0):
    """도트 별: 가운데 + 십자 빛."""
    put(img, x, y, c('ffffff'))
    for k in range(1, s + 1):
        a = 1 - k / (s + 1)
        for dx, dy in ((k, 0), (-k, 0), (0, k), (0, -k)):
            xi, yi = int(x + dx), int(y + dy)
            if 0 <= xi < W and 0 <= yi < H: img[yi, xi] = img[yi, xi] * (1 - a) + np.array(col) * a
    if spikes:
        L = spikes * (0.85 + 0.15 * math.sin(ph))
        for k in range(s + 1, int(L)):
            a = (1 - k / L) * 0.9
            for dx, dy in ((k, 0), (-k, 0), (0, k), (0, -k)):
                xi, yi = int(x + dx), int(y + dy)
                if 0 <= xi < W and 0 <= yi < H: img[yi, xi] = img[yi, xi] * (1 - a) + np.array(col) * a

def glow_rings(img, cx, cy, R, col, a=0.5):
    for k, f in enumerate((1.0, 0.68, 0.42)):
        m = ell_mask(cx, cy, R * f, R * f)
        aa = a * (0.25 + 0.25 * k)
        img[m] = img[m] * (1 - aa) + np.array(col) * aa

# 오리온 (그림 기준 좌표, 가운데 0,0 / 단위 px): 베텔게우스·벨라트릭스·허리띠 셋·사이프·리겔
ORION = {'bet': (-16, -26), 'bel': (14, -22), 'a1': (-6, 2), 'a2': (0, 0), 'a3': (6, -2), 'sai': (-12, 28), 'rig': (16, 26), 'head': (-1, -36)}
OLINES = [('bet', 'head'), ('head', 'bel'), ('bet', 'a1'), ('bel', 'a3'), ('a1', 'a2'), ('a2', 'a3'), ('a1', 'sai'), ('a3', 'rig')]

def orion(img, cx, cy, s, t, bet_boost=0.0, line_a=0.35):
    P = {k: (cx + x * s, cy + y * s) for k, (x, y) in ORION.items()}
    for a, b in OLINES:
        (x0, y0), (x1, y1) = P[a], P[b]
        n = int(max(abs(x1 - x0), abs(y1 - y0)))
        for i in range(2, n - 1):
            if (i + int(t * 6)) % 3 == 0: continue
            u = i / max(1, n); xi, yi = int(x0 + (x1 - x0) * u), int(y0 + (y1 - y0) * u)
            if 0 <= xi < W and 0 <= yi < H: img[yi, xi] = img[yi, xi] * (1 - line_a) + c('6a78c8') * line_a
    for k, (x, y) in P.items():
        if k == 'bet': continue
        col = c('a8c8ff') if k in ('rig', 'bel', 'sai') else c('d8e4ff')
        star_pt(img, x, y, col, 1 if k != 'rig' else 2, spikes=3 if k == 'rig' else 0, ph=t * 3)
    bx, by = P['bet']
    pulse = 0.5 + 0.5 * math.sin(t * 2.6)
    if bet_boost <= 0.02:
        glow_rings(img, bx, by, 5 + pulse * 1.5, c('ff6a2a'), 0.45)
        star_pt(img, bx, by, c('ff8a3a'), 2, spikes=4 + pulse * 2, ph=t * 4)
    else:
        R = 6 + 26 * bet_boost
        glow_rings(img, bx, by, R, c('fff0d0'), 0.55)
        glow_rings(img, bx, by, R * 0.45, c('ffffff'), 0.7)
        star_pt(img, bx, by, c('ffffff'), 3, spikes=10 + 40 * bet_boost, ph=t * 9)
        # 대각선 빛줄기
        for k in range(4, int(10 + 16 * bet_boost)):
            a = (1 - k / (10 + 16 * bet_boost)) * 0.6
            for dx, dy in ((k, k), (-k, k), (k, -k), (-k, -k)):
                xi, yi = int(bx + dx * 0.7), int(by + dy * 0.7)
                if 0 <= xi < W and 0 <= yi < H: img[yi, xi] = img[yi, xi] * (1 - a) + c('fff4d8') * a
    return P

def ground_silhouette(img, t, y0=176, lit=0.0, scroll=0.0):
    """언덕 + 나무 + 집 실루엣. lit: 초신성 빛으로 밝아짐."""
    base = mix(c('080a18'), c('3a3048'), lit)
    top = mix(c('10142a'), c('5a4a5a'), lit)
    for x in range(W):
        xx = x + scroll
        h = 10 + 5 * math.sin(xx * 0.045) + 3 * math.sin(xx * 0.11 + 1.3)
        yt = int(y0 - h)
        img[yt:H, x] = base
        img[yt, x] = top
    r = np.random.default_rng(8)
    for k in range(9):   # 나무
        tx = (r.random() * 260 - scroll) % 260 - 40
        th = 7 + r.random() * 7
        yb = y0 - 10 - 5 * math.sin((tx + scroll) * 0.045)
        for j in range(int(th)):
            wdt = (th - j) * 0.45
            rect(img, tx - wdt, yb - j, tx + wdt + 1, yb - j + 1, base * 0.9)
    for k in range(3):   # 집 + 창 불빛
        hx = (60 + k * 70 - scroll) % 240 - 30
        yb = y0 - 8 - 5 * math.sin((hx + scroll) * 0.045)
        rect(img, hx, yb - 7, hx + 11, yb + 2, base * 1.1)
        for j in range(6):
            rect(img, hx - 1 + j, yb - 7 - j, hx + 12 - j, yb - 6 - j, base * 1.1)
        if int(t * 1.3 + k) % 4 != 0: rect(img, hx + 3, yb - 4, hx + 5, yb - 2, c('ffd85a'))

def supergiant(img, cx, cy, R, t, hot=0.0):
    """붉은 초거성: 끓는 대류 무늬 + 가장자리 어두움(4단계) + 외곽선."""
    x0, x1 = max(0, int(cx - R - 3)), min(W, int(cx + R + 4)); y0, y1 = max(0, int(cy - R - 3)), min(H, int(cy + R + 4))
    if x0 >= x1 or y0 >= y1: return
    X = (XX[y0:y1, x0:x1] + 0.5 - cx) / R; Y = (YY[y0:y1, x0:x1] + 0.5 - cy) / R
    rr = X * X + Y * Y
    wob = 1 + 0.012 * np.sin(np.arctan2(Y, X) * 5 + t * 2.0)
    m = rr <= wob ** 2
    Z = np.sqrt(np.clip(1 - rr, 0, 1))
    # 대류 칸: 구면 좌표로 노이즈를 읽고 천천히 흐르게
    gs = max(1.0, 40.0 / R)
    u = ((np.arctan2(X, Z + 1e-6) / math.pi * 0.5 + 0.5) * 64 / gs * 1.6 + t * 1.6) % 64
    v = ((np.arcsin(np.clip(Y, -1, 1)) / math.pi + 0.5) * 64 / gs * 0.9 + t * 0.4) % 64
    g = GRAN[v.astype(int), u.astype(int)]
    n1 = NOISE[(v * 1.4).astype(int) % 95, ((u * 1.4 + t * 3) % 95).astype(int)]
    flick = 0.12 * np.sin(t * 3.0 + n1 * 12)
    cell = g * 0.75 + n1 * 0.35 + flick
    lv = Z ** 0.6 * 0.95 + (cell - 0.55) * 0.75
    k = np.clip((lv * 4.6).astype(int), 0, 4)
    rmp = REDR if hot <= 0 else np.array([mix(a, b, hot) for a, b in zip(REDR, HOTR)])
    sub = img[y0:y1, x0:x1]
    sub[m] = np.asarray(rmp)[k][m]
    e = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
    sub[e] = np.asarray(rmp)[1] * 0.8
    halo = (~m) & (rr < (1 + 4.0 / R) ** 2)
    sub[halo] = sub[halo] * 0.55 + np.asarray(rmp)[2] * 0.45

def dotted_orbit(img, cx, cy, r, col, sy=0.45, ph=0.0, a=0.8, step=3):
    n = max(12, int(2 * math.pi * r / step))
    for i in range(n):
        q = i / n * 2 * math.pi + ph
        x, y = cx + r * math.cos(q), cy + r * sy * math.sin(q)
        xi, yi = int(x), int(y)
        if 0 <= xi < W and 0 <= yi < H: img[yi, xi] = img[yi, xi] * (1 - a) + np.array(col) * a

def planet_dot(img, x, y, col, s=2):
    rect(img, x - s // 2 - 1, y - s // 2 - 1, x + s - s // 2 + 1, y + s - s // 2 + 1, OUT)
    rect(img, x - s // 2, y - s // 2, x + s - s // 2, y + s - s // 2, col)

RIMP = [c('4a1424'), c('a8302a'), c('f07a34'), c('ffd890'), c('fffaf0')]
INNP = [c('101a44'), c('2a52a8'), c('6aa8f0'), c('c8ecff'), c('ffffff')]

def shell(img, cx, cy, R, t, a=1.0, cut=1.0):
    """초신성 잔해 껍질: 바깥 밝은 테(주황→빨강) + 안쪽 바큇살 실 무늬(파랑→흰). 명암 5단계, 디더 없음."""
    if R < 2: return
    x0, x1 = max(0, int(cx - R * 1.25)), min(W, int(cx + R * 1.25) + 1); y0, y1 = max(0, int(cy - R * 1.25)), min(H, int(cy + R * 1.25) + 1)
    if x0 >= x1 or y0 >= y1: return
    dx = XX[y0:y1, x0:x1] + 0.5 - cx; dy = YY[y0:y1, x0:x1] + 0.5 - cy
    d = np.hypot(dx, dy); ang = np.arctan2(dy, dx)
    ai = ((ang / math.pi * 0.5 + 0.5) * 95).astype(int) % 95
    rough = 1 + 0.10 * (NOISE[(ai * 0 + 11), ai] - 0.5) * 2 + 0.035 * np.sin(ang * 13 + t * 1.5)
    k = d / (R * rough)
    rad = NOISE2[(ai * 5 + 3) % 95, (np.clip(k, 0, 1.2) * 14 + t * 0.8).astype(int) % 95] * 0.7 + NOISE[(ai * 11) % 95, (np.clip(k, 0, 1.2) * 30).astype(int) % 95] * 0.3          # 바큇살(가는 실)
    b = np.exp(-((k - 0.94) / 0.075) ** 2) * 1.05 + (rad > 0.6) * (k > 0.3) * (k < 0.92) * (0.3 + 0.45 * k) + np.clip(0.3 - k, 0, 1) * 0.8
    b = b * a
    lv = np.clip((b * 4.6).astype(int), 0, 4)
    sub = img[y0:y1, x0:x1]
    on = (lv >= 1) & (k < 1.08)
    pal = np.where((k > 0.6)[..., None], np.asarray(RIMP)[lv], np.asarray(INNP)[lv])
    sub[on] = sub[on] * 0.15 + pal[on] * 0.85
    edge = (k >= 1.0) & (k < 1.0 + 1.6 / R)
    sub[edge] = sub[edge] * 0.4 + np.asarray(RIMP[1]) * 0.6 * a

def supernova(img, cx, cy, v, t, Rmax=46):
    """폭발 후 v초: 커지는 껍질 + 흰 중심 + 바깥으로 튀는 파편."""
    R = 5 + (Rmax - 5) * (1 - math.exp(-v / 1.1))
    glow_rings(img, cx, cy, R * 0.9, c('3a2a6a'), 0.35)
    shell(img, cx, cy, R, t, a=min(1.0, 0.5 + v * 0.8))
    core = max(0.0, 1 - v / 3.5)
    glow_rings(img, cx, cy, 6 + 10 * core, c('ffffff'), 0.5 + 0.3 * core)
    star_pt(img, cx, cy, c('ffffff'), 2, spikes=8 + 22 * core + 2 * math.sin(t * 9), ph=t * 9)
    debris(img, cx, cy, min(1.6, v / 2.4) + 0.05, n=50, v=Rmax * 1.25)
    return R

def debris(img, cx, cy, u, n=46, v=48, seed=3):
    r = np.random.default_rng(seed)
    for k in range(n):
        q = r.random() * 2 * math.pi; sp = v * (0.5 + 0.7 * r.random())
        d = sp * u ** 0.8
        x, y = cx + d * math.cos(q), cy + d * math.sin(q) * 0.92
        col = [c('ffffff'), c('ffe08a'), c('ff9a3a'), c('d04a2a')][min(3, int(u * 1.2 + r.random()))]
        put(img, x, y, col)
        put(img, x - math.cos(q), y - math.sin(q), col * 0.6)

def half_moon(img, cx, cy, R, t):
    m = ell_mask(cx, cy, R, R)
    X = (XX + 0.5 - cx) / R; Y = (YY + 0.5 - cy) / R
    lit = m & (X < 0)   # 왼쪽 반이 밝음(일출 하늘 쪽)
    dark = m & ~lit
    img[dark] = img[dark] * 0.82 + c('b8c8e8') * 0.18
    rmp = MOONR
    Z = np.sqrt(np.clip(1 - X * X - Y * Y, 0, 1))
    k = np.clip(((Z * 0.6 - X * 0.5) * 4.4 + 0.8).astype(int), 1, 4)
    img[lit] = np.asarray(rmp)[k][lit]
    for (ox, oy, cr) in ((-0.5, -0.3, 0.18), (-0.35, 0.35, 0.14), (-0.7, 0.15, 0.1), (-0.2, -0.05, 0.1)):
        cm = lit & (((X - ox) ** 2 + (Y - oy) ** 2) < cr * cr)
        img[cm] = img[cm] * 0.82
    edge_of(img, lit, c('8a8890'))

def day_sky(img, t, warm=0.0):
    cols = smooth_cols([c('2a64c0'), c('4a8ae0'), c('7ab4f0'), c('b8dcf8')], 12)
    vgrad(img, cols, 0, 200)
    rect(img, 0, 200, W, H, c('b8dcf8'))

def cloud_puff(img, x, y, w, col):
    h = max(3, w // 4)
    for yy in range(h):
        inset = abs(yy - h * 0.6) * 1.8
        rect(img, x + inset, y + yy, x + w - inset, y + yy + 1, col if yy < h - 1 else col * 0.88)
    rect(img, x + w * 0.25, y - 2, x + w * 0.6, y, col)

def earth_small(img, cx, cy, R, rot, t):
    globe(img, cx, cy, R, rot, t=t)

# ---------- 장면 ----------
OC = (98, 130); OS = 1.4
BET0 = (OC[0] + ORION['bet'][0] * OS, OC[1] + ORION['bet'][1] * OS)

def orion_view(img, t, z=1.0, boost=0.0):
    """베텔게우스를 고정점으로 확대한 오리온."""
    cx = BET0[0] + (OC[0] - BET0[0]) * z; cy = BET0[1] + (OC[1] - BET0[1]) * z
    return orion(img, cx, cy, OS * z, t, bet_boost=boost)

def hook_art(ctx):
    img, th = ctx.img, ctx.th
    boost = eob((th - 0.9) / 1.2) if th > 0.9 else 0.0
    if th > 2.4: boost = 1.0 - 0.2 * ease((th - 2.4) / 1.6)
    night_sky(img, th, drift=4.0)
    meteors(img, th)
    z = 1.0 + 0.3 * ease(th / 2.0) if th >= 0 else 1.0
    P = orion_view(img, th, z, boost)
    if boost > 0.05:
        img[:205] = img[:205] * (1 - 0.06 * boost) + c('ffe8c8') * 0.06 * boost
        if 0.9 <= th < 1.35:
            a = 0.55 * (1 - (th - 0.9) / 0.45); img[:205] = img[:205] * (1 - a) + c('ffffff') * a
    ground_silhouette(img, th, 200, lit=0.55 * boost, scroll=th * 10)
    if th > 1.5:
        bx, by = P['bet']; lbl(ctx, ctx.TX['l_bet'], bx + 10, by + 26, V2_YELLOW)

def cta_art(ctx):
    img, th = ctx.img, ctx.th
    night_sky(img, th, drift=4.0)
    meteors(img, th)
    orion_view(img, th)
    ground_silhouette(img, th, 200, scroll=th * 10)

def s1(ctx):  # 4~10: 오리온 → 초거성 크기 + 태양계 궤도
    img, u, t = ctx.img, ctx.u, ctx.t
    night_sky(img, t, seed=11, drift=2.0)
    if u < 1.6:   # 오리온에서 베텔게우스로 확대
        z = 1 + 2.4 * ease(u / 1.6)
        P = orion_view(img, t, z)
        if u < 0.9: lbl(ctx, ctx.TX['l_orion'], OC[0] + 20, OC[1] + 4, (170, 180, 240))
        bx, by = P['bet']
        m = ease((u - 0.9) / 0.7)
        R = 3 + 40 * m
        if R > 4: supergiant(img, bx + (90 - bx) * m, by + (130 - by) * m, R, t)
        if u < 1.0: lbl(ctx, ctx.TX['l_bet'], bx + 6, by + 14, V2_YELLOW)
        return
    w = ease((u - 1.6) / 1.0)
    cx, cy = 90, 130
    R = 43 + 5 * w + 1.2 * math.sin(t * 2.2)
    supergiant(img, cx, cy, R, t)
    sc = R / R_BETEL_AU
    if u > 2.6:
        g = ease((u - 2.6) / 0.8)
        ph = t * 0.9
        for name, col in (('Mercury', c('c8b8a0')), ('Venus', c('f0d890')), ('Earth', c('6ab4ff')), ('Mars', c('ff7a4a')), ('Jupiter', c('e8c8a0'))):
            r = ORB[name] * sc
            dotted_orbit(img, cx, cy, r, c('ffffff') if name != 'Mars' else c('ffd85a'), sy=0.42, ph=ph * 0.2, a=0.55 * g + (0.3 * g if name == 'Mars' else 0))
            q = t * (2.2 / ORB[name] ** 1.5) + len(name)
            if g > 0.4: planet_dot(img, cx + r * math.cos(q), cy + r * 0.42 * math.sin(q), col, 2 if name != 'Jupiter' else 3)
        # 태양: 1픽셀보다 작음 → 노란 점 + 화살표
        if int(t * 4) % 2 == 0 or g < 1: put(img, cx, cy, c('fff4b0'))
        if u > 3.4:
            lbl(ctx, ctx.TX['l_sun'], cx, cy - 13, V2_YELLOW)
            arrow(img, cx, cy - 4, cx, cy - 1, c('ffd85a'), 1)
            lbl(ctx, ctx.TX['l_mars'], cx, cy + ORB['Mars'] * sc * 0.42 + 4, V2_YELLOW)
        if u > 4.2:
            jx = cx + ORB['Jupiter'] * sc * math.cos(t * 2.2 / ORB['Jupiter'] ** 1.5 + 7)
            lbl(ctx, ctx.TX['l_jup'], 150, 100, (232, 200, 160))

def s2(ctx):  # 10~16: 중심핵 붕괴 → 초신성
    img, u, t = ctx.img, ctx.u, ctx.t
    night_sky(img, t, seed=21, drift=1.0)
    cx, cy = 90, 130
    T0 = 1.5
    if u < T0:
        e = ease(u / T0)
        R = 46 - 5 * e + 1.2 * math.sin(u * 30) * e
        cx2 = cx + 1.2 * math.sin(u * 47) * e
        supergiant(img, cx2, cy, R, t, hot=0.45 * ease((u - 0.7) / 0.8))
        # 잘라 본 중심핵: 노란 테 + 하얀 점이 쪼그라듦
        cr = 7 * (1 - e) + 1
        ellipse(img, cx2, cy, cr + 3, cr + 3, c('3a0a06'))
        ellipse(img, cx2, cy, cr + 2, cr + 2, c('ffd060'))
        ellipse(img, cx2, cy, cr, cr, c('ffffff'))
        for k in range(16):   # 안으로 떨어지는 물질
            q = k / 16 * 2 * math.pi + t * 0.7
            d = 34 * (1 - ((u * 1.8 + k * 0.137) % 1))
            put(img, cx2 + d * math.cos(q), cy + d * math.sin(q), c('fff0a0'))
            put(img, cx2 + (d + 2) * math.cos(q), cy + (d + 2) * math.sin(q), c('ff8a3a'))
        return
    v = u - T0
    if v < 0.45:
        a = 0.9 * (1 - v / 0.45); img[:205] = img[:205] * (1 - a) + c('ffffff') * a
    supernova(img, cx, cy, v, t)
    # 반짝 중성자별
    if int(t * 10) % 2: put(img, cx, cy, BLUW)
    if v > 0.6: lbl(ctx, ctx.TX['l_sn'], 150, 84, V2_ORANGE)

def s3(ctx):  # 16~22: 낮 하늘에 반달만큼 밝은 점
    img, u, t = ctx.img, ctx.u, ctx.t
    day_sky(img, t)
    pan = u * 3.0
    for k, (x0, y0, w, sp) in enumerate(((10, 92, 34, 7), (110, 108, 28, 5), (60, 150, 40, 9), (150, 132, 24, 6), (-20, 124, 30, 8))):
        x = (x0 - pan + t * sp) % 230 - 40
        cloud_puff(img, x, y0, w, c('f4f8ff') if k % 2 == 0 else c('e4eefc'))
    half_moon(img, 48 - pan * 0.3, 110, 14, t)
    sx, sy = 128 - pan * 0.3, 100
    glow_rings(img, sx, sy, 15 + 2 * math.sin(t * 5), c('fffbe8'), 0.5)
    glow_rings(img, sx, sy, 6, c('ffffff'), 0.8)
    star_pt(img, sx, sy, c('ffffff'), 3, spikes=18 + 2 * math.sin(t * 7), ph=t * 6)
    for k in range(5, 10):   # 대각선 빛
        a = (1 - k / 10) * 0.6
        for dx, dy in ((k, k), (-k, k), (k, -k), (-k, -k)):
            put(img, sx + dx * 0.7, sy + dy * 0.7, mix(img[int(sy) % H, int(sx) % W], c('ffffff'), a))
    # 새 떼
    for k in range(4):
        bx = (k * 23 + t * 26) % 220 - 20; by = 140 + 6 * math.sin(k * 1.7) + 2 * math.sin(t * 2 + k)
        fl = int(t * 6 + k) % 2
        put(img, bx, by, c('1a2a4a')); put(img, bx - 1, by - fl, c('1a2a4a')); put(img, bx + 1, by - fl, c('1a2a4a'))
        put(img, bx - 2, by - 1 + fl, c('1a2a4a')); put(img, bx + 2, by - 1 + fl, c('1a2a4a'))
    # 땅: 낮 언덕·집
    for x in range(W):
        xx = x + pan * 2
        h = 12 + 4 * math.sin(xx * 0.05) + 2 * math.sin(xx * 0.13)
        yt = int(186 - h)
        img[yt:H, x] = c('3a7a3a'); img[yt, x] = c('5aa04a'); img[yt + 1, x] = c('4a8a40')
    r = np.random.default_rng(4)
    for k in range(4):
        hx = (30 + k * 52 - pan * 2) % 230 - 30
        yb = 186 - 12 - 4 * math.sin((hx + pan * 2) * 0.05)
        rect(img, hx - 1, yb - 9, hx + 13, yb + 3, OUT)
        rect(img, hx, yb - 8, hx + 12, yb + 3, c('f0e0c8'))
        for j in range(7): rect(img, hx - 2 + j, yb - 9 - j, hx + 14 - j, yb - 8 - j, c('c04a3a') if j else OUT)
        rect(img, hx + 3, yb - 5, hx + 6, yb - 2, c('4a7ab8')); rect(img, hx + 8, yb - 4, hx + 11, yb + 3, c('7a4a2a'))
    lbl(ctx, ctx.TX['l_moon'], 48 - pan * 0.3, 128, WHITE)
    lbl(ctx, ctx.TX['l_bet'], sx, 120, V2_YELLOW)
    if u > 3.0:   # 달력 넘김 (몇 달)
        g = eob((u - 3.0) / 0.3); x0, y0 = 150, 134
        rect(img, x0 - 1, y0 - 1, x0 + 22, y0 + 21 * g, OUT)
        rect(img, x0, y0, x0 + 21, y0 + 20 * g - 1, c('f8f4ec'))
        rect(img, x0, y0, x0 + 21, y0 + 5, c('d84a3a'))
        mon = int((u - 3.0) / 0.55)
        for i in range(min(mon, 16)):
            gx, gy = x0 + 2 + (i % 4) * 5, y0 + 7 + (i // 4) * 3
            if gy < y0 + 19: rect(img, gx, gy, gx + 3, gy + 2, c('3a3a4a'))
        flip = ((u - 3.0) / 0.55) % 1
        if flip < 0.4:
            fy = y0 + 20 * (flip / 0.4)
            rect(img, x0, y0, x0 + 21, fy, c('e8e0d0'))

def s4(ctx):  # 22~29: 안전 거리 지도
    img, u, t = ctx.img, ctx.u, ctx.t
    night_sky(img, t, seed=41, n=130, drift=2.5)
    sx, sy = 138, 126
    ex, ey = 24, 126
    s = (sx - ex) / D_LY
    zr = SAFE_LY * s * ease(u / 1.6)
    # 위험 구역: 붉은 거품, 가장자리가 출렁임
    if zr > 2:
        m = ell_mask(sx, sy, zr, zr)
        img[m] = img[m] * 0.55 + c('8a1a2a') * 0.45
        for q in range(0, 360, 4):
            a0 = math.radians(q); rr = zr + 1.2 * math.sin(a0 * 6 + t * 4)
            put(img, sx + rr * math.cos(a0), sy + rr * math.sin(a0), c('ff5a4a'))
        for k in range(18):   # 안에서 튀는 X선 입자
            q = k * 2.4 + t * 0.6; d = (t * 22 + k * 7) % max(3, zr)
            put(img, sx + d * math.cos(q), sy + d * math.sin(q), c('ffb0a0'))
    # 초신성 잔해
    shell(img, sx, sy, 10 + 1.5 * math.sin(t * 2), t, a=0.9)
    star_pt(img, sx, sy, BLUW, 1, spikes=3, ph=t * 8)
    # 빛 파동: 초신성 → 지구 (반복)
    wave = ((u * 0.55) % 1.0) * (sx - ex + 10)
    for q in range(150, 211, 2):
        a0 = math.radians(q)
        put(img, sx + wave * math.cos(a0), sy + wave * 0.9 * math.sin(a0), c('fff4c0'))
    # 지구
    earth_small(img, ex, ey, 9, 40 + t * 40, t)
    hit = 1 - min(1, abs(wave - (sx - ex)) / 6)
    if hit > 0: glow_rings(img, ex, ey, 10, c('fff4c0'), 0.4 * hit)
    # 자(ruler)
    ry = 158
    g = ease((u - 0.4) / 1.2)
    xe = ex + (sx - ex) * g
    line(img, ex, ry, xe, ry, c('c8ccf0'))
    for k in range(0, 6):
        x = sx - k * 100 * s
        if x >= xe - 0.5 or x < ex: continue
        line(img, x, ry - 2, x, ry + 2, c('c8ccf0'))
    line(img, sx - zr, ry - 4, sx - zr, ry + 4, c('ff5a4a'), 1)
    lbl(ctx, ctx.TX['l_earth'], ex, ey + 13, (170, 200, 255))
    if u > 1.2:
        lbl(ctx, f'{SAFE_LY:.0f} ly' if ctx.L == 'en' else f'{SAFE_LY:.0f}광년', sx - zr / 2, ry + 3, (255, 120, 100))
        lbl(ctx, ctx.TX['l_zone'], sx, sy - zr - 12, (255, 120, 100))
    if u > 2.0:
        lbl(ctx, f'{D_LY:.0f} ly' if ctx.L == 'en' else f'{D_LY:.0f}광년', (ex + sx - zr) / 2, ry + 3, WHITE)
    if u > 3.4:
        p = eob((u - 3.4) / 0.4)
        lbl(ctx, ctx.TX['l_safe'], ex + 6, ey - 26 - 3 * (1 - p), (120, 255, 140), 2 if p > 0.5 else 1)

SCENES = [(4.0, 10.0, s1), (10.0, 16.0, s2), (16.0, 22.0, s3), (22.0, 29.0, s4)]

META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'series': 'What If', 'ep': N,
        'title': f'What if Betelgeuse exploded? {D_LY:.0f} light-years away',
        'hook': f'A Betelgeuse supernova could shine about as bright as a half Moon, even though it is roughly {D_LY:.0f} light-years away.',
        'body': [f'[The star] Betelgeuse, the red shoulder of Orion, is a red supergiant about {R_SUN_X:.0f} times wider than the Sun. In the Sun\'s place it would swallow the orbits of Mercury, Venus, Earth and Mars.',
                 "[The blast] When its core collapses it explodes as a supernova, releasing as much energy in a split second as the Sun makes in its whole life.",
                 '[From Earth] Simulations suggest it could look about as bright as a half Moon and stay visible in daylight for months.',
                 f'[Are we safe?] Supernova X-rays are dangerous out to about {SAFE_LY:.0f} light-years. Betelgeuse is over 3x farther, so Earth would be safe. It could blow anytime in roughly the next {LIFE_YR:,} years.',
                 'Simplified for a short video; visuals made with code for explanation.'],
        'extra_tags': ['what if betelgeuse exploded', 'betelgeuse supernova', 'betelgeuse', 'supernova', 'orion constellation',
                       'red supergiant', 'astronomy', 'space facts', 'is betelgeuse dangerous'],
        'sources': ['NASA Watch the Skies: Betelgeuse (Sep 2024, nasa.gov)', 'ANU: Betelgeuse smaller, closer than first thought (2020)',
                    'NASA Chandra: new stellar danger to planets, 160 light-years (Apr 2023)', 'Astronomy.com: Goldberg & Bauer (UCSB) supernova simulations'],
        'next': "What If #36: Earth's magnetic poles flipped", 'bonus': f'The light we see from Betelgeuse today left it about {D_LY:.0f} years ago, so it may already have exploded.',
        'question': 'Would you want to see it in your lifetime?'},
 'ko': {'channel': 'whatif_ko', 'series': '만약에', 'ep': N,
        'title': f'베텔게우스가 폭발하면? {D_LY:.0f}광년 밖 초신성',
        'hook': f'약 {D_LY:.0f}광년 떨어진 베텔게우스가 터지면 반달만큼 밝게 빛날 수 있어요.',
        'body': [f'[별] 오리온자리 어깨의 붉은 별 베텔게우스는 지름이 태양의 약 {R_SUN_X:.0f}배인 적색 초거성이에요. 태양 자리에 두면 화성 궤도까지 삼켜요.',
                 '[폭발] 중심핵이 무너지면 초신성으로 터지며, 태양이 평생 내는 만큼의 에너지를 순식간에 내뿜어요.',
                 '[지구에서] 시뮬레이션으로는 반달만큼 밝아 몇 달 동안 낮에도 보일 수 있어요.',
                 f'[안전할까?] 초신성 X선 위험 거리는 약 {SAFE_LY:.0f}광년. 베텔게우스는 3배 넘게 멀어 지구는 안전해요. 앞으로 약 10만 년 안 언제든 터질 수 있어요.',
                 '짧은 영상을 위해 단순화했어요. 그림은 설명용으로 코드로 만들었어요.'],
        'extra_tags': ['베텔게우스', '초신성', '베텔게우스 폭발', '오리온자리', '적색 초거성', '천문학', '우주'],
        'sources': ['NASA Watch the Skies: Betelgeuse (2024)', 'ANU (2020) 베텔게우스 거리 연구', 'NASA 찬드라 (2023) X선 위험 160광년', 'Astronomy.com: UCSB 초신성 시뮬레이션'],
        'next': '만약에 #36 지구 자기장이 뒤집히면?', 'bonus': f'지금 보는 베텔게우스 빛은 약 {D_LY:.0f}년 전에 출발했어요. 이미 터졌을 수도 있어요.',
        'question': '살아 있을 때 보고 싶나요?'},
}
