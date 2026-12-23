"""만약에 #45 — 토성을 욕조에 넣으면? / What if you dropped Saturn in a bathtub?  (STYLE v2)"""
import math, numpy as np
from whatif_core import *
from kit2430 import vgrad, smooth_cols, stars, ellipse, ell_mask, glow_disc, sparkle, mix, poly, mask_poly, line, edge_of, outline_out, OUT

N = 45
STYLE = 'v2'
# --- 사실 (NASA Planetary Fact Sheets) ---
RHO_SAT, RHO_W, RHO_E, RHO_J = 0.687, 1.000, 5.514, 1.326   # g/cm³
D_SAT_EQ, D_E_EQ = 120536.0, 12756.0                        # km, 적도 지름
R_SAT_EQ, R_SAT_POL = 60268.0, 54364.0                      # km
FLAT = R_SAT_POL / R_SAT_EQ
VOL_RATIO = 763.59                                          # Saturn/Earth 부피 (NASA)
N_EARTHS = round(VOL_RATIO)
WIDER = D_SAT_EQ / D_E_EQ
CIRC_E = 2 * math.pi * 6378.137                             # km, 지구 적도 둘레
TUB_KM = D_SAT_EQ; TUB_MI = TUB_KM * MPH
LAPS = TUB_KM / CIRC_E
SUB_FRAC = RHO_SAT / RHO_W                                  # 잠기는 부피 비율 (민물 1.0 g/cm³ 기준)
def _cap_depth(f):
    lo, hi = 0.0, 2.0                                       # 구: 잠긴 깊이 h/R, 부피비 = x²(3-x)/4
    for _ in range(60):
        mid = (lo + hi) / 2
        if mid * mid * (3 - mid) / 4 < f: lo = mid
        else: hi = mid
    return (lo + hi) / 2
SUB_DEPTH = _cap_depth(SUB_FRAC)                            # 약 1.25 → 물 높이는 중심보다 0.25R 위
E_VS_W, J_VS_W = RHO_E / RHO_W, RHO_J / RHO_W
FACTS = {'saturn_density': RHO_SAT, 'wider_than_earth': WIDER, 'earths_by_volume': VOL_RATIO, 'tub_km': TUB_KM, 'tub_mi': TUB_MI,
         'laps_of_earth_equator': LAPS, 'submerged_fraction': SUB_FRAC, 'waterline_depth_over_R': SUB_DEPTH,
         'earth_density_vs_water': E_VS_W, 'jupiter_density_vs_water': J_VS_W, 'polar_over_equatorial': FLAT}
CHECKS = [f'Saturn mean density 687 kg/m3 = 0.687 g/cm3 < water 1.0 -> floats; submerged volume fraction = 0.687/1.0 = {SUB_FRAC:.1%}',
          f'Sphere cap: x^2(3-x)/4 = 0.687 -> x = {SUB_DEPTH:.3f}, waterline {SUB_DEPTH - 1:.2f} R above center',
          f'Width: 120,536 / 12,756 = {WIDER:.2f}x (NASA says about 9 times wider)',
          f'Volume ratio Saturn/Earth = 763.59 (NASA) -> about {N_EARTHS} Earths',
          f'Tub at least 120,536 km = {TUB_MI:,.0f} mi; Earth equator 2*pi*6,378.137 = {CIRC_E:,.0f} km -> {LAPS:.2f} laps',
          f'Earth 5.514 g/cm3 = {E_VS_W:.1f}x water; Jupiter 1.326 -> sinks; only Saturn is below 1.0 (NASA)']

HOOK_NUM = {'en': (RHO_SAT, 3), 'ko': (RHO_SAT, 3)}
TUB_MI_R = round(TUB_MI, -2)
TX = {
 'en': dict(t1='Would Saturn float in a bath?', t2='{n} g/cm³', next='Two moons?',
            l_sat='SATURN', l_earth='EARTH', l_cnt='{n} EARTHS', l_len=f'{TUB_MI_R:,.0f} mi', l_lap='LAP {n}',
            l_water='WATER', l_j='JUPITER', l_under=f'{SUB_FRAC * 100:.0f}% UNDER', l_core='CORE', l_gas='H + He', l_grav='GRAVITY'),
 'ko': dict(t1='토성을 욕조에 넣으면?', t2='밀도 {n}g/cm³', next='달이 두 개?',
            l_sat='토성', l_earth='지구', l_cnt='지구 {n}개', l_len=f'{TUB_KM:,.0f} km', l_lap='{n}바퀴',
            l_water='물', l_j='목성', l_under=f'{SUB_FRAC * 100:.0f}% 잠김', l_core='핵', l_gas='수소+헬륨', l_grav='중력'),
}
CAPS = {
 'en': [(0.2, 2.0, 'Water is 1.0, so Saturn is lighter'), (2.0, 4.0, 'So would it really float?'),
        (4.0, 7.0, 'Saturn is about 9 times wider than Earth'),
        (7.0, 10.0, f'About {N_EARTHS} Earths could fit inside it'),
        (10.0, 13.0, f'So the tub must be over {TUB_MI_R:,.0f} miles long'),
        (13.0, 16.0, f"That's about {LAPS:.0f} trips around Earth's equator"),
        (16.0, 19.0, f'Earth is {E_VS_W:.1f} times denser than water, so it sinks'),
        (19.0, 22.0, f'Jupiter, at {RHO_J:.1f}, sinks too. Only Saturn floats'),
        (22.0, 25.0, 'No tub could hold it, and its gravity would grab the water'),
        (25.0, 28.6, f'But by density alone, yes: it floats about {SUB_FRAC * 100:.0f}% underwater')],
 'ko': [(0.2, 2.0, '물은 1.0, 토성은 물보다 가벼워요'), (2.0, 4.0, '정말 물에 뜰까요?'),
        (4.0, 7.0, '토성 지름은 지구의 약 9배'),
        (7.0, 10.0, f'토성 안에는 지구가 약 {N_EARTHS}개나 들어가요'),
        (10.0, 13.0, '욕조 길이는 12만km가 넘어야 해요'),
        (13.0, 16.0, f'지구 적도를 약 {LAPS:.0f}바퀴 도는 길이예요'),
        (16.0, 19.0, f'지구는 밀도가 물의 {E_VS_W:.1f}배라 가라앉고'),
        (19.0, 22.0, f'목성도 {RHO_J:.1f}이라 가라앉아요. 토성만 떠요'),
        (22.0, 25.0, '그런 욕조는 없고, 토성 중력이 물을 끌어당기겠지만'),
        (25.0, 28.6, f'밀도만 보면 정답은 떠요. 약 {SUB_FRAC * 100:.0f}%가 물에 잠겨요')],
}
SFX = [(0.0, 'whoosh', 0.8), (0.5, 'splash', 0.9), (0.55, 'boom', 0.4), (4.0, 'whoosh', 0.7), (7.0, 'rise', 0.6), (9.5, 'ding', 0.6),
       (10.0, 'whoosh', 0.8), (11.0, 'tick', 0.6), (12.5, 'tick', 0.6), (14.0, 'tick', 0.6), (15.5, 'ding', 0.5), (16.0, 'whoosh', 0.7),
       (16.3, 'splash', 0.6), (16.8, 'splash', 0.6), (17.3, 'splash', 0.6), (18.0, 'boom', 0.4), (22.0, 'whoosh', 0.8), (22.5, 'rise', 0.5),
       (25.0, 'splash', 0.5), (26.0, 'ding', 0.6)]

# ---------- 토성 ----------
BANDS = [c('f2e2b4'), c('dcc088'), c('e8d4a0'), c('c8a468'), c('ecdcae'), c('b88c58'), c('e0c890')]
SHADE = [0.50, 0.68, 0.84, 1.0]
K_C, K_B, K_CAS0, K_CAS1, K_AOUT = 74658 / R_SAT_EQ, 92000 / R_SAT_EQ, 117580 / R_SAT_EQ, 122170 / R_SAT_EQ, 136775 / R_SAT_EQ
RINGC = [c('6a5a44'), c('a89470'), c('dccca0'), c('f4e8c4')]

def _ring_layer(cx, cy, R, tilt):
    sy = max(0.03, tilt)
    dx = XX + 0.5 - cx; dy = (YY + 0.5 - cy) / sy
    k = np.hypot(dx, dy) / R
    col = np.zeros((H, W, 3)); a = np.zeros((H, W))
    m = (k >= K_C) & (k < K_B); col[m] = RINGC[1]; a[m] = 0.45
    m = (k >= K_B) & (k < K_CAS0); col[m] = np.where(((k[m] * 14).astype(int) % 3 == 0)[:, None], RINGC[2], RINGC[3]); a[m] = 0.95
    m = (k >= K_CAS1) & (k < K_AOUT); col[m] = RINGC[2]; a[m] = 0.85
    m = (k >= 2.205) & (k < 2.225); a[m] = 0.15             # 엥케 간극
    edge = (k >= K_AOUT) & (k < K_AOUT + 1.2 / R); col[edge] = RINGC[0]; a[edge] = 0.9
    return col, a, dy < 0

def saturn(img, cx, cy, R, tilt=0.22, t=0.0, cut=0.0, rings=True):
    """토성: 뒤 고리 → 행성(띠 + 4단 명암 + 외곽선) → 앞 고리. cut>0 이면 앞쪽 오른쪽 1/4 단면(속 구조)."""
    if rings:
        rc, ra, back = _ring_layer(cx, cy, R, tilt)
        a = (ra * back)[..., None]; img[:] = img * (1 - a) + rc * a
    Rp = R * FLAT
    X = (XX + 0.5 - cx) / R; Y = (YY + 0.5 - cy) / Rp
    rr = X * X + Y * Y; m = rr <= 1
    Z = np.sqrt(np.clip(1 - rr, 0, 1))
    lat = -Y
    wob = 0.03 * np.sin(X * 9 + t * 1.3)
    bi = (((lat + wob + 1) * 6.5).astype(int)) % len(BANDS)
    base = np.array(BANDS)[bi]
    sh = np.clip(-0.55 * X - 0.45 * Y + 0.75 * Z, 0, 1)
    lev = np.clip((sh * 4.2).astype(int), 0, 3)
    col = base * np.array(SHADE)[lev][..., None]
    # 움직이는 폭풍 점(자전)
    for (la, sp, s) in ((0.32, 1.0, 0.10), (-0.22, 0.8, 0.07), (0.55, 1.2, 0.06)):
        lon = ((t * 0.35 * sp + la * 3) % 2.0) - 1.0
        sm = ((X - lon * np.sqrt(max(0.05, 1 - la * la))) / s) ** 2 + ((lat - la) / (s * 0.55)) ** 2 < 1
        col[sm] = col[sm] * 0.82 + c('fff8e0') * 0.18
    if cut > 0:   # 앞쪽 오른쪽 4분의 1 단면
        cm = m & (X > 0) & (Y < 0.0) & (np.hypot(X, Y) <= 1)
        rq = np.sqrt(rr)
        cc = np.where((rq < 0.22)[..., None], c('b0603a'), np.where((rq < 0.55)[..., None], c('7a8aa8'), c('e8dcb8')))
        cc = np.where(((rq > 0.20) & (rq < 0.24) | (rq > 0.53) & (rq < 0.57))[..., None], cc * 0.7, cc)
        sel = cm & (np.hypot(X, Y) < cut * 1.02)
        col[sel] = cc[sel]
    img[m] = col[m]
    outline_out(img, m, OUT)
    # 고리 그림자(행성 위 얇은 띠)
    if rings:
        sd = m & (np.abs(Y - (-0.18 if tilt > 0 else 0.18)) < 0.035)
        img[sd] = img[sd] * 0.6
        a = (ra * (~back))[..., None]; img[:] = img * (1 - a) + rc * a
    return m

def earth_ball(img, cx, cy, R, rot, t):
    if R >= 3: globe(img, cx, cy, R, rot, t=t, clouds=R > 5)
    else:
        ellipse(img, cx, cy, R, R, c('2a78c8')); put(img, cx, cy, c('5c9a3a'))

def jupiter(img, cx, cy, R, t):
    X = (XX + 0.5 - cx) / R; Y = (YY + 0.5 - cy) / (R * 0.935); rr = X * X + Y * Y; m = rr <= 1
    Z = np.sqrt(np.clip(1 - rr, 0, 1))
    JB = [c('e8d8c0'), c('c08a5a'), c('f0e4d0'), c('a86a44'), c('e4cca8'), c('b8805a')]
    bi = (((-Y + 0.02 * np.sin(X * 8 + t)) + 1) * 4.5).astype(int) % len(JB)
    sh = np.clip(-0.55 * X - 0.45 * Y + 0.75 * Z, 0, 1); lev = np.clip((sh * 4.2).astype(int), 0, 3)
    col = np.array(JB)[bi] * np.array(SHADE)[lev][..., None]
    spot = ((X - 0.25 - 0.1 * math.sin(t * 0.5)) / 0.22) ** 2 + ((Y - 0.3) / 0.12) ** 2 < 1
    col[spot] = c('c0503a') * 0.9
    img[m] = col[m]; outline_out(img, m, OUT)

# ---------- 욕조 ----------
ENAM = [c('8a94a8'), c('c4ccd8'), c('e8eef4'), c('ffffff')]
GOLD3 = [c('7a5410'), c('c89a28'), c('ffd86a')]
WATER = c('2a7ad0')

def tub_masks(x0, x1, yr, yb, wall=4, rad=14):
    outer = np.zeros((H, W), bool); inner = np.zeros((H, W), bool)
    def rr(xa, xb, ya, yb2, r):
        m = (XX >= xa) & (XX < xb) & (YY >= ya) & (YY < yb2)
        for (ccx, ccy) in ((xa + r, yb2 - r), (xb - r, yb2 - r)):
            corner = (YY > ccy) & (((XX < ccx) & (ccx == xa + r)) | ((XX >= ccx) & (ccx == xb - r)))
            m &= ~(corner & ((XX + 0.5 - ccx) ** 2 + (YY + 0.5 - ccy) ** 2 > r * r))
        return m
    outer = rr(x0, x1, yr, yb, rad)
    inner = rr(x0 + wall, x1 - wall, yr - 10, yb - wall, max(2, rad - wall))
    return outer, inner

def tub_back(img, inner, yr, yb, x0=0, x1=W):
    ytop = int(yr) + 10                     # 뒤쪽 테두리(행성 뒤)
    rect(img, x0 - 3, ytop - 3, x1 + 3, ytop + 1, c('c4ccd8')); rect(img, x0, ytop, x1, ytop + 1, c('8a94a8'))
    for y in range(int(yr), int(yb)):
        f = (y - yr) / max(1, yb - yr)
        row = inner[y]; img[y][row] = mix(c('b8c4d4'), c('8a98ae'), f)

def water_fill(img, inner, x0, x1, yw, t, bump=None):
    xs = np.arange(W)
    surf = yw + 1.0 * np.sin(xs * 0.22 + t * 3.0) + 0.6 * np.sin(xs * 0.53 - t * 4.4)
    if bump is not None: surf = surf - bump(xs)
    S = surf[None, :]
    wm = inner & (YY >= S)
    deep = wm & (YY >= S + 10)
    img[wm] = img[wm] * 0.5 + WATER * 0.5
    img[deep] = img[deep] * 0.85 + c('15509c') * 0.15
    top = inner & (YY >= S) & (YY < S + 1.2)
    img[top] = c('bfe8ff')
    for k in range(10):   # 반짝이
        x = int((k * 17 + t * 9) % (x1 - x0 - 10) + x0 + 5); y = surf[min(W - 1, x)] + 3 + (k % 3) * 4
        if math.sin(t * 5 + k * 1.9) > 0.3: put(img, x, y, c('a8dcff')); put(img, x + 1, y, c('a8dcff'))
    return surf

def tub_front(img, outer, inner, x0, x1, yr, yb, t, faucet=True, wall=4):
    wallm = outer & ~inner
    xs = (XX + 0.5 - x0) / max(1, x1 - x0)
    lev = np.where(xs < 0.12, 3, np.where(xs > 0.86, 1, 2))
    lev = np.where(YY > yb - 4, np.minimum(lev, 1), lev)
    img[wallm] = np.array(ENAM)[lev][wallm]
    lip = np.zeros((H, W), bool)
    for (a0, a1) in ((x0 - 3, x0 + wall + 1), (x1 - wall - 1, x1 + 3)):
        rect(img, a0, yr - 2, a1, yr + 2, ENAM[3]); rect(img, a0, yr + 1, a1, yr + 2, ENAM[1])
        lip[max(0, int(yr) - 2):int(yr) + 2, max(0, int(a0)):max(0, min(W, int(a1)))] = True
    outline_out(img, (outer & ~inner) | lip, OUT)
    for fx in (x0 + 12, x1 - 16):   # 발
        rect(img, fx - 1, yb - 1, fx + 6, yb + 6, OUT); rect(img, fx, yb, fx + 5, yb + 5, GOLD3[1]); rect(img, fx, yb, fx + 2, yb + 5, GOLD3[2])
        rect(img, fx - 1, yb + 4, fx + 7, yb + 6, GOLD3[0])
    if faucet:
        fx = x0 + 6
        rect(img, fx - 1, yr - 16, fx + 4, yr - 1, OUT); rect(img, fx, yr - 15, fx + 3, yr - 2, GOLD3[1]); rect(img, fx, yr - 15, fx + 1, yr - 2, GOLD3[2])
        rect(img, fx, yr - 17, fx + 11, yr - 13, OUT); rect(img, fx + 1, yr - 16, fx + 10, yr - 14, GOLD3[2])
        dy = (t * 40) % 14
        put(img, fx + 9, yr - 12 + dy, c('bfe8ff')); put(img, fx + 9, yr - 11 + dy, c('7ac0ff'))

def bathroom(img, t):
    vgrad(img, smooth_cols([c('0c1030'), c('141a44'), c('1c2456')], 10), 0, H)
    stars(img, t, 40, seed=45)

def floating_y(yw, R):
    return yw + (SUB_DEPTH - 1) * R * FLAT

# ---------- 장면 ----------
TB = dict(x0=16, x1=164, yr=118, yb=172, yw=134, wall=4, rad=14)
def tub_scene(ctx, R=28, th=0.0, drop=False, cut=0.0, grav=0.0, rot_t=None, geom=TB):
    img = ctx.img; t = ctx.t if rot_t is None else rot_t
    bathroom(img, t)
    x0, x1, yr, yb = geom['x0'], geom['x1'], geom['yr'], geom['yb']
    outer, inner = tub_masks(x0, x1, yr, yb, geom['wall'], geom['rad'])
    tub_back(img, inner, yr - 10, yb, x0, x1)
    yw0 = geom['yw']
    yf = floating_y(yw0, R)
    if drop:
        top = 102.0
        if th < 0:
            u = ease((th + 1.2) / 1.2); cy = yf + (top - yf) * u
        else:
            fall = min(1.0, th / 0.5); cy = top + (yf - top) * fall * fall
            if th > 0.5: cy = yf + 6 * math.exp(-(th - 0.5) * 2.2) * math.sin((th - 0.5) * 7) + 1.2 * math.sin(t * 2.0) * min(1, th - 0.5)
    else:
        cy = yf + 1.2 * math.sin(t * 2.0)
    sub = max(0.0, min(1.0, (cy + R * FLAT - yw0) / (2 * R * FLAT)))
    yw = yw0 - 3 * sub   # 넣으면 물이 조금 오름
    sm = saturn(img, 90, cy, R, 0.2 + 0.03 * math.sin(t * 0.6), t * 2.5, cut=cut)
    bump = None
    if grav > 0:
        bump = lambda xs: grav * 7 * np.exp(-((xs - 90) / (R * 1.6)) ** 2)
    surf = water_fill(img, inner, x0, x1, yw, t, bump)
    for k in range(3):   # 퍼지는 물결 고리
        ph = (t * 0.6 + k / 3) % 1.0
        rx = R * 1.05 + ph * (x1 - x0) * 0.45; ry = rx * 0.10
        colr = mix(c('e8f8ff'), c('4a9ae0'), ph)
        for q in np.arange(0, 6.283, 1.2 / max(8, rx)):
            x = 90 + rx * math.cos(q); y = yw + 2 + ry * math.sin(q)
            ix, iy = int(x), int(y)
            if 0 <= ix < W and 0 <= iy < H and inner[iy, ix] and not (math.sin(q) < 0 and sm[iy, ix]):
                img[iy, ix] = colr
    tub_front(img, outer, inner, x0, x1, yr, yb, t, faucet=geom.get('faucet', True), wall=geom['wall'])
    if drop and 0.45 < th < 1.6:   # 물보라
        k = (th - 0.45) / 1.15
        r = np.random.default_rng(3)
        for i in range(40):
            vx = (r.random() - 0.5) * 120; vy = -60 - r.random() * 70
            x = 90 + vx * k * 0.5; y = yw + vy * k * 0.5 + 90 * k * k
            if y < yw + 2:
                rect(img, x, y, x + 2, y + 2, c('bfe8ff') if i % 3 else c('ffffff'))
    if grav > 0:   # 물방울이 토성으로 끌려감
        r = np.random.default_rng(8)
        for i in range(26):
            ph = (r.random() + t * 0.6) % 1.0; ang = r.random() * 3.14
            sx = 90 + math.cos(ang) * R * 2.3 * (1 - ph * 0.3); sy = yw - 2
            ex, ey = 90 + math.cos(ang) * R * 0.9, cy - math.sin(ang) * R * 0.6
            x = sx + (ex - sx) * ph + math.sin(ph * 6 + i) * 4 * (1 - ph); y = sy + (ey - sy) * ph
            rect(img, x, y, x + 2, y + 2, c('7ac8ff') if i % 2 else c('bfe8ff'))
            if grav < 0.6: break
    return cy, yw

def hook_art(ctx):
    tub_scene(ctx, th=ctx.th, drop=True, rot_t=ctx.th)

def cta_art(ctx):
    tub_scene(ctx, th=-5, drop=False, rot_t=ctx.th)

def s1(ctx):  # 4~10: 지름 9배 → 지구 764개
    img, u, t = ctx.img, ctx.u, ctx.t
    vgrad(img, smooth_cols([c('050616'), c('0a0e2c'), c('10143e')], 10), 0, H)
    stars(img, t, 70, seed=31, drift=2.0)
    z = 1 + 0.10 * ease(u / 6)
    R = 34 * z; cx, cy = 78, 130
    saturn(img, cx, cy, R, 0.18 + 0.04 * math.sin(t * 0.5), t)
    er = R / WIDER
    ex, ey = 156 + 2 * math.sin(t * 0.8), cy - 34
    earth_ball(img, ex, ey, er, 40 + t * 40, t)
    # 지름 비교 자: 토성 9칸 = 지구 지름 9개
    if u < 3.2:
        g = eob((u - 0.4) / 1.6)
        n = int(WIDER * g)
        for i in range(n + 1):
            x = cx - R + i * 2 * er
            if x <= cx + R: rect(img, x, cy + R * FLAT + 6, x + 1, cy + R * FLAT + 9, V2_YELLOW)
        rect(img, cx - R, cy + R * FLAT + 9, cx - R + 2 * R * g, cy + R * FLAT + 10, V2_YELLOW)
        ctx.text(ctx.TX['l_earth'], (ey - 18) * 1.5, (150, 200, 255), center=False, x=min(266 - len(ctx.TX['l_earth']) * (8 if ctx.L == 'en' else 16), ex * 1.5 - len(ctx.TX['l_earth']) * (4 if ctx.L == 'en' else 8)))
        ctx.text('9x', (cy + R * FLAT + 12) * 1.5, V2_YELLOW, center=False, x=(cx - 6) * 1.5)
    else:   # 부피: 지구 764개(점 하나 = 지구 하나, 크기는 안 맞춤)
        k = eob((u - 3.2) / 2.2); n = int(N_EARTHS * k)
        Rp = R * FLAT; pts = []
        for j, yy in enumerate(np.arange(cy + Rp - 2, cy - Rp, -2.2)):
            for xx in np.arange(cx - R + 1 + (j % 2), cx + R, 2):
                if ((xx - cx) / (R - 1.5)) ** 2 + ((yy - cy) / (Rp - 1.5)) ** 2 < 1: pts.append((xx, yy))
        for i, (x, y) in enumerate(pts[:n]):
            put(img, x, y, c('4aa8ff') if (i * 7) % 5 else c('7ad86a'))
        ctx.text(ctx.tx('l_cnt', n=f'{n:,}'), 122, V2_ORANGE, 2)

def s2(ctx):  # 10~16: 욕조 길이(토성 지름 이상) = 지구 적도 약 3바퀴
    img, u, t = ctx.img, ctx.u, ctx.t
    bathroom(img, t)
    R = 29 + 2 * ease(u / 6)                       # 천천히 다가감
    Rp = R * FLAT; ro = R * K_AOUT                 # 고리 바깥 반지름
    x0, x1 = 90 - ro - 7, 90 + ro + 7
    yw = 140; cy = floating_y(yw, R) + 0.8 * math.sin(t * 2)
    yr, yb = yw - 10, min(178, cy + Rp + 5)
    outer, inner = tub_masks(x0, x1, yr, yb, wall=3, rad=10)
    tub_back(img, inner, yr - 10, yb, x0, x1)
    saturn(img, 90, cy, R, 0.16 + 0.02 * math.sin(t * 0.7), t * 2.5, rings=True)
    water_fill(img, inner, x0, x1, yw, t)
    tub_front(img, outer, inner, x0, x1, yr, yb, t, faucet=True, wall=3)
    # 토성 적도 지름 자 = 욕조 최소 길이
    ya = 113
    g = eob((u - 0.2) / 0.8)
    xa, xb = 90 - R * g, 90 + R * g
    for xx in (90 - R, 90 + R):                    # 지름 끝 점선
        if g > 0.9:
            for yy in range(int(ya + 2), int(cy), 3): put(img, xx, yy, np.array(V2_YELLOW) * 0.7)
    line(img, xa, ya, xb, ya, V2_YELLOW); rect(img, xa, ya - 3, xa + 1, ya + 3, V2_YELLOW); rect(img, xb - 1, ya - 3, xb, ya + 3, V2_YELLOW)
    # 지구가 자 위를 굴러감: 한 바퀴 = 지구 적도 둘레
    L = 2 * R; r = L / (LAPS * 2 * math.pi)
    p = ease((u - 1.6) / 3.8) if u > 1.6 else 0.0
    d = L * p; x = 90 - R + d
    lap = min(3, int(p * LAPS) + (0 if p >= 0.999 else 1))
    if g > 0.9:
        for k in range(1, 4):
            xm = 90 - R + L * k / LAPS
            col = V2_ORANGE if d >= L * k / LAPS - 0.5 else (90, 96, 140)
            rect(img, min(xm, 90 + R) - 1, ya - 5, min(xm, 90 + R), ya - 1, col)
        rect(img, 90 - R, ya - 1, x, ya, V2_ORANGE)
        earth_ball(img, x, ya - r - 1, max(3.2, r), -math.degrees(d / max(3.2, r)), t)
    if u < 1.6:
        if g > 0.6: ctx.text(ctx.TX['l_len'], 122, V2_YELLOW, 2)
    else:
        ctx.text(ctx.tx('l_lap', n=lap), 122, V2_ORANGE, 2)

def s3(ctx):  # 16~22: 밀도 경주 — 지구·목성 가라앉고 토성만 뜸
    img, u, t = ctx.img, ctx.u, ctx.t
    bathroom(img, t)
    x0, x1, yt, yb, yw = 10, 170, 104, 176, 124
    rect(img, x0 - 1, yt - 1, x1 + 1, yb + 1, OUT); rect(img, x0, yt, x1, yb, c('1a2a48'))
    xs = np.arange(W); surf = yw + 0.8 * np.sin(xs * 0.3 + t * 3)
    cols = [(34, 'EARTH', RHO_E, 9), (76, 'JUPITER', RHO_J, 12), (118, 'SATURN', RHO_SAT, 8)]
    pos = []
    for i, (x, nm, rho, R) in enumerate(cols):
        t0 = 0.3 + i * 0.5; a = u - t0
        top = 103.0 + R
        if a < 0: y = top
        elif a < 0.25: y = top + (yw - top) * (a / 0.25) ** 2
        else:
            b = a - 0.25
            if rho > 1:
                v = 46 * (rho - 1) ** 0.5            # 단순화: 가라앉는 속도 ∝ √(밀도 차)
                y = min(yb - R * 0.95 - 2, yw + v * b)
            else:
                yf = yw + (SUB_DEPTH - 1) * R * FLAT
                y = yf + 5 * math.exp(-b * 2.5) * math.sin(b * 9) + 0.8 * math.sin(t * 2.2 + i)
        pos.append((x, y, a))
    # 물 뒤로 공들, 그 위에 물 색
    for (x, nm, rho, R), (xx, y, a) in zip(cols, pos):
        if a < 0: continue
        R = R * min(1.0, 0.4 + a / 0.12 * 0.6)      # 톡 나타남
        if nm == 'EARTH': earth_ball(img, x, y, R, t * 40, t)
        elif nm == 'JUPITER': jupiter(img, x, y, R, t)
        else: saturn(img, x, y, R, 0.25, t)
    wm = (XX >= x0) & (XX < x1) & (YY < yb) & (YY >= surf[None, :])
    img[wm] = img[wm] * 0.55 + WATER * 0.45
    # 물속 빛 무늬(코스틱): 탱크 전체에서 천천히 흐름
    ca = np.sin(XX * 0.21 + YY * 0.07 + t * 1.7) + np.sin(XX * 0.13 - YY * 0.11 - t * 1.3) + 0.6 * np.sin(YY * 0.3 + t * 2.1)
    cm = wm & (ca > 1.55); img[cm] = img[cm] * 0.7 + c('5aa8ee') * 0.3
    cm2 = wm & (ca > 2.05); img[cm2] = img[cm2] * 0.6 + c('9ad4ff') * 0.4
    tm = (XX >= x0) & (XX < x1) & (np.abs(YY - surf[None, :]) < 0.7); img[tm] = c('bfe8ff')
    rect(img, x0, yt, x0 + 2, yb, c('8ab8e0')); rect(img, x1 - 2, yt, x1, yb, c('5a88b0'))   # 유리 빛
    # 거품: 가라앉는 공 위로
    for (x, nm, rho, R), (xx, y, a) in zip(cols, pos):
        if rho > 1 and a > 0.4:
            for k in range(6):
                f = (t * 1.2 + k / 6) % 1.0
                by = y - R - f * (y - R - yw); bx = x + math.sin(k * 2 + t * 3) * 3
                if by > yw + 1: put(img, bx, by, c('bfe8ff'))
    names = {'EARTH': ctx.TX['l_earth'], 'JUPITER': ctx.TX['l_j'], 'SATURN': ctx.TX['l_sat']}
    for (x, nm, rho, R), (xx, y, a) in zip(cols, pos):
        if a < -0.1: continue
        s = names[nm]; w = len(s) * (8 if ctx.L == 'en' else 16)
        ctx.text(s, 120, WHITE, center=False, x=x * 1.5 - w / 2)
        v = f'{rho:.2f}' if rho < 1 else f'{rho:.1f}'
        ctx.text(v, 136, (120, 230, 140) if rho < 1 else V2_ORANGE, center=False, x=x * 1.5 - len(v) * 4)
    ctx.text(ctx.TX['l_water'], 120, (150, 200, 255), center=False, x=244 - len(ctx.TX['l_water']) * (4 if ctx.L == 'en' else 8))
    ctx.text('1.0', 136, (150, 200, 255), center=False, x=232)

CLOSE = dict(x0=-24, x1=204, yr=104, yb=214, yw=120, wall=5, rad=18, faucet=False)
def s4(ctx):  # 22~29: 중력이 물을 끌어당김 → 그래도 밀도로는 뜸, 69% 잠김 + 단면
    img, u, t = ctx.img, ctx.u, ctx.t
    grav = ease(u / 0.6) * (1 - ease((u - 2.6) / 0.5))
    cut = ease((u - 3.2) / 0.8)
    R = 44 + 2 * ease(u / 7)
    cy, yw = tub_scene(ctx, R=R, cut=cut, grav=grav, geom=CLOSE)
    Rp = R * FLAT
    if grav > 0.3:
        ctx.text(ctx.TX['l_grav'], 124, (150, 200, 255))
    if u > 3.4:   # 잠긴 깊이 괄호(왼쪽)
        g = eob((u - 3.4) / 0.5)
        xb = 90 - R - 5
        ytop, ybot = yw, cy + Rp
        yb2 = ytop + (ybot - ytop) * g
        rect(img, xb, ytop, xb + 1, yb2, V2_ORANGE); rect(img, xb, ytop, xb + 4, ytop + 1, V2_ORANGE); rect(img, xb, yb2 - 1, xb + 4, yb2, V2_ORANGE)
        s = ctx.TX['l_under']
        ctx.text(s, ((ytop + ybot) / 2 - 6) * 1.5, V2_ORANGE, center=False, x=4)
    if cut > 0.7:   # 단면 이름표(오른쪽 위 4분의 1)
        line(img, 90 + 4, cy - 4, 90 + R + 8, cy - 22, (255, 200, 160)); line(img, 90 + R * 0.75, cy - Rp * 0.55, 90 + R + 8, cy - Rp * 0.9, (230, 220, 190))
        ctx.text(ctx.TX['l_core'], (cy - 30) * 1.5, (255, 200, 160), center=False, x=min(266 - 40, (90 + R + 9) * 1.5))
        gs = ctx.TX['l_gas']; gw = UNI.getlength(gs) + 2
        ctx.text(gs, (cy - Rp * 0.9 - 12) * 1.5, (240, 230, 200), center=False, x=min(266 - gw, (90 + R + 9) * 1.5))

SCENES = [(4.0, 10.0, s1), (10.0, 16.0, s2), (16.0, 22.0, s3), (22.0, 29.0, s4)]

META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'series': 'What If', 'ep': N,
        'title': f'Would Saturn float in a bathtub? Its density is {RHO_SAT}',
        'hook': f'Saturn averages {RHO_SAT} g/cm³, less than water (1.0), so on paper it floats about {SUB_FRAC * 100:.0f}% underwater.',
        'body': [f'[Size] Saturn is about 9 times wider than Earth, and about {N_EARTHS} Earths could fit inside it.',
                 f"[The tub] It would need to be over {TUB_MI_R:,.0f} miles ({TUB_KM:,.0f} km) long, about {LAPS:.0f} laps of Earth's equator.",
                 f'[Density] Earth ({RHO_E} g/cm³) and Jupiter ({RHO_J}) would sink. Saturn is the only planet less dense than water.',
                 "Know this: no such tub exists, and Saturn's gravity would pull the water onto it.",
                 'Simplified for a short video; visuals made with code for explanation.'],
        'extra_tags': ['would saturn float in water', 'saturn density', 'saturn in a bathtub', 'saturn', 'planet density',
                       'what if', 'astronomy', 'solar system', 'space facts', 'science'],
        'sources': ['NASA Saturn Fact Sheet (nssdc.gsfc.nasa.gov)', 'NASA Planetary Fact Sheet (nssdc.gsfc.nasa.gov)',
                    'NASA Science: Saturn facts (science.nasa.gov/saturn/facts)', 'NASA Planetary Fact Sheet: Earth diameter'],
        'next': 'What If #46: Earth had two moons', 'bonus': f'A day on Saturn lasts only about 10.7 hours.',
        'question': 'Did you know Saturn was lighter than water?'},
 'ko': {'channel': 'whatif_ko', 'series': '만약에', 'ep': N,
        'title': f'토성을 욕조에 넣으면 뜰까? 밀도 {RHO_SAT}g/cm³',
        'hook': f'토성의 평균 밀도는 {RHO_SAT}g/cm³로 물(1.0)보다 작아서, 이론상 약 {SUB_FRAC * 100:.0f}%만 잠긴 채 떠요.',
        'body': [f'[크기] 토성 지름은 지구의 약 9배, 부피로는 지구가 약 {N_EARTHS}개 들어가요.',
                 f'[욕조] 길이가 {TUB_KM:,.0f}km보다 길어야 해요. 지구 적도를 약 {LAPS:.0f}바퀴 도는 길이예요.',
                 f'[밀도] 지구({RHO_E})와 목성({RHO_J})은 가라앉아요. 물보다 밀도가 낮은 행성은 토성뿐이에요.',
                 '알아 둘 것: 그런 욕조는 없고, 실제로는 토성 중력이 물을 끌어당겨요.',
                 '짧은 영상을 위해 단순화했어요. 그림은 설명용으로 코드로 만들었어요.'],
        'extra_tags': ['토성', '토성 밀도', '토성 물에 뜨나', '행성 밀도', '만약에', '천문학', '태양계', '과학'],
        'sources': ['NASA Saturn Fact Sheet', 'NASA Planetary Fact Sheet', 'NASA Science: Saturn facts', 'NASA 행성 비교표(지구 지름)'],
        'next': '만약에 #46 달이 두 개라면?', 'bonus': '토성의 하루는 약 10.7시간밖에 안 돼요.',
        'question': '토성이 물보다 가벼운 거 알았나요?'},
}
