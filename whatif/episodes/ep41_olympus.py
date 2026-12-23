"""만약에 #41 — 화성 올림푸스산에 오르면? / What if you climbed Olympus Mons on Mars?  (STYLE v2)"""
import math, numpy as np
from whatif_core import *
from kit2430 import vgrad, smooth_cols, stars, ellipse, sparkle, mix, poly, line, edge_of, outline_out, mask_poly, OUT
from wlib1723 import mars, proj, mountain, suit_person, motes
from kit1016 import label

N = 41
STYLE = 'v2'
# ---------- 사실 (factcheck.json 참고) ----------
H_OM_KM = 21.9              # 올림푸스산 정상 높이(화성 기준면 위), MOLA 값 약 21.9 km (출처마다 21~26 km)
EVEREST_M = 8848.86         # 에베레스트 2020 중국·네팔 공동 측량
WIDTH_KM = 600.0            # 너비 약 600 km
AREA_KM2 = 300000.0         # 밑면 약 30만 km² (NASA JPL: '애리조나 주만 한 넓이')
AZ_KM2 = 295234.0           # 애리조나 총면적 113,990 sq mi
KOREA_KM2 = 100413.0        # 남한 면적
CLIFF_KM = (6.0, 8.0)       # 바깥 절벽 최대 약 6 km (NASA StarChild) ~ 8 km (Wikipedia)
SLOPE = 0.05                # 평균 경사 약 5%
CALDERA_KM = (60.0, 80.0)   # 정상 칼데라 60 x 80 km
R_MARS_KM = 3389.5          # NASA Mars fact sheet, 부피 평균 반지름
P_MARS_PA = 636.0           # 평균 반지름에서 기압 6.36 mb
SCALE_H_KM = 11.0           # 대기 규모 높이
P_EARTH_PA = 101325.0
EYE_M = 1.7
FT = 3.28084
H_FT = H_OM_KM * 1000 * FT
EV_FT = EVEREST_M * FT
RATIO = H_OM_KM * 1000 / EVEREST_M
WIDTH_MI = WIDTH_KM * MPH
CLIFF_MI = (CLIFF_KM[0] * MPH, CLIFF_KM[1] * MPH)
SLOPE_DEG = math.degrees(math.atan(SLOPE))
CALDERA_MI = CALDERA_KM[1] * MPH
HORIZON_KM = math.sqrt(2 * R_MARS_KM * 1000 * EYE_M) / 1000
P_TOP_PA = P_MARS_PA * math.exp(-H_OM_KM / SCALE_H_KM)
P_TOP_PCT = P_TOP_PA / P_EARTH_PA * 100
KOREA_X = AREA_KM2 / KOREA_KM2
FACTS = {'height_km': H_OM_KM, 'height_ft': H_FT, 'everest_ft': EV_FT, 'ratio_vs_everest': RATIO, 'width_mi': WIDTH_MI,
         'area_vs_arizona': AREA_KM2 / AZ_KM2, 'area_vs_south_korea': KOREA_X, 'cliff_mi': CLIFF_MI, 'slope_deg': SLOPE_DEG,
         'caldera_mi': CALDERA_MI, 'horizon_km': HORIZON_KM, 'horizon_mi': HORIZON_KM * MPH, 'summit_pressure_pa': P_TOP_PA,
         'summit_pressure_pct_earth': P_TOP_PCT}
CHECKS = [f'Height ratio: 21.9 km / 8.849 km = {RATIO:.2f} (about 2.5x Everest)',
          f'21.9 km x 3,280.84 ft/km = {H_FT:,.0f} ft (about 72,000 ft); Everest 8,848.86 m = {EV_FT:,.0f} ft',
          f'Width 600 km x 0.6214 = {WIDTH_MI:.0f} miles (about 370 miles)',
          f'Area: about 300,000 km2 vs Arizona 295,234 km2 = {AREA_KM2 / AZ_KM2:.2f}; vs South Korea 100,413 km2 = {KOREA_X:.2f}',
          f'Cliff up to 6-8 km = {CLIFF_MI[0]:.1f}-{CLIFF_MI[1]:.1f} miles (about 4-5 miles)',
          f'5% grade: atan(0.05) = {SLOPE_DEG:.2f} degrees',
          f'Horizon for 1.7 m eye on Mars: sqrt(2 x 3,389.5 km x 1.7 m) = {HORIZON_KM:.2f} km = {HORIZON_KM * MPH:.1f} miles',
          f'Summit pressure: 636 Pa x exp(-21.9/11.0) = {P_TOP_PA:.0f} Pa = {P_TOP_PCT:.3f}% of 101,325 Pa (under 0.1%)',
          f'Caldera 80 km x 0.6214 = {CALDERA_MI:.0f} miles']

HOOK_NUM = {'en': (72000, 0), 'ko': (22, 0)}
TX = {
 'en': dict(t1='Could you climb Olympus Mons?', t2='~{n} ft tall', next='Cat 5 hurricane?',
            l_ev='EVEREST', l_om='OLYMPUS MONS', l_x='x2.5', l_w='370 mi', l_az='ARIZONA', l_cliff='CLIFFS 4-5 mi',
            l_slope='5% SLOPE', l_cal='CALDERA ~50 mi', l_air='AIR', l_earth='EARTH', l_top='TOP <0.1%', l_mars='MARS'),
 'ko': dict(t1='올림푸스산에 오르면?', t2='약 {n}km 높이', next='허리케인 속?',
            l_ev='에베레스트', l_om='올림푸스산', l_x='x2.5', l_w='600km', l_az='남한', l_az2='x3', l_cliff='절벽 6~8km',
            l_slope='경사 5%', l_cal='칼데라 약 80km', l_air='기압', l_earth='지구', l_top='정상 <0.1%', l_mars='화성'),
}
CAPS = {
 'en': [(0.2, 2.0, '2.5 times taller than Mount Everest'), (2.0, 4.0, 'Could you actually climb it?'),
        (4.0, 7.0, 'Everest tops out at 29,032 feet'),
        (7.0, 10.0, 'Olympus Mons on Mars stands near 72,000 feet'),
        (10.0, 13.0, "And it's about 370 miles wide"),
        (13.0, 16.0, 'Its base would cover roughly all of Arizona'),
        (16.0, 19.0, 'At the edge, cliffs rise up to 4-5 miles'),
        (19.0, 22.0, 'Then a gentle 5% slope that looks almost flat'),
        (22.0, 25.0, "Up top, the air is under 0.1% of Earth's"),
        (25.0, 28.6, 'So yes, you could walk up, but only in a spacesuit')],
 'ko': [(0.2, 2.0, '에베레스트의 약 2.5배 높이'), (2.0, 4.0, '정말 걸어서 오를 수 있을까?'),
        (4.0, 7.0, '지구 최고봉 에베레스트는 해발 8,849m'),
        (7.0, 10.0, '화성 올림푸스산은 약 22km 높이예요'),
        (10.0, 13.0, '옆으로 펼친 폭은 무려 약 600km나 돼요'),
        (13.0, 16.0, '밑면 넓이가 남한의 약 3배예요'),
        (16.0, 19.0, '가장자리엔 높이 6~8km 절벽'),
        (19.0, 22.0, '그 위는 경사 5% 비탈이라 거의 평지 같아요'),
        (22.0, 25.0, '꼭대기 기압은 지구의 0.1%도 안 돼요'),
        (25.0, 28.6, '그래서 걸어서 오를 순 있지만 우주복은 필수예요')],
}
SFX = [(0.0, 'rise', 0.8), (4.0, 'whoosh', 0.8), (5.0, 'tick', 0.6), (7.5, 'ding', 0.6), (10.0, 'whoosh', 0.8),
       (13.0, 'beep', 0.5), (16.0, 'whoosh', 0.8), (16.5, 'rumble', 0.5), (19.0, 'whoosh', 0.7), (22.0, 'whoosh', 0.8),
       (23.5, 'beep', 0.5), (25.5, 'ding', 0.5)]

# ---------- 그림 도구 ----------
ROCK = ramp('3a160c', '6a2c18', '9a4a2a', 'c4703e', 'e8a068')
SKY_DAY = smooth_cols([c('4a2026'), c('8a4a3c'), c('c88a62'), c('e0b088')], 14)
SKY_TOP = smooth_cols([c('0c0614'), c('2a1222'), c('5a2a2c'), c('a0644a')], 14)
NAVYG = smooth_cols([c('080a20'), c('0e1236'), c('161a48')], 10)

def lx(x): return x * 1.5

def shield_profile(r):
    """r = 중심에서 거리/반지름(0~1+). 높이 비율 0~1: 바깥 절벽(약 27%) + 완만한 방패 + 정상 칼데라 움푹."""
    if r >= 1: return 0.0
    f = 0.27 + 0.73 * (1 - r ** 1.5)
    if r > 0.965: f *= (1 - r) / 0.035          # 절벽
    if r < 0.11: f -= 0.06 * (1 - (r / 0.11) ** 2)
    return f

def olympus_side(img, cx, base, R, Hpx, grow=1.0, x_shift=0.0):
    """옆모습 올림푸스산(명암 4단계 + 외곽선 + 용암 흐름 줄)."""
    h = Hpx * grow
    tops = {}
    for x in range(int(cx - R) - 1, int(cx + R) + 2):
        if not (0 <= x < W): continue
        r = abs(x + 0.5 - cx) / R
        f = shield_profile(r)
        if f <= 0: continue
        top = base - h * f
        tops[x] = top
        left = x < cx
        for y in range(int(math.ceil(top)), int(base)):
            dy = (y - top)
            k = 3 if left else 2
            if dy < 2: k = 4 if left else 3
            if r > 0.93: k = 2 if left else 1
            if (y + int(x * 0.35 + x_shift)) % 7 == 0 and dy > 3: k -= 1
            img[y, x] = ROCK[max(0, k)]
        put(img, x, int(math.ceil(top)) - 1, OUT)
    return tops

def ground_strip(img, y0, y1, scroll=0.0, seed=4):
    vgrad(img, smooth_cols([ROCK[3], ROCK[2], ROCK[1]], 6), y0, y1)
    r = np.random.default_rng(seed)
    for k in range(30):
        x = (r.random() * (W + 20) - scroll * (0.6 + 0.4 * (k % 3))) % (W + 20) - 10
        y = y0 + 1 + r.random() * max(1, (y1 - y0 - 2))
        rect(img, x, y, x + 2, y + 1, ROCK[1]); put(img, x, y - 1, ROCK[4])

def dust(img, t, n=36, y0=80, y1=200, col=None, vx=9.0, seed=11):
    motes(img, t, n=n, x0=0, y0=y0, x1=W, y1=y1, col=c('f0c8a0') if col is None else col, vx=vx, vy=-1.5, seed=seed, size=2)

def flag(img, x, y, t, col=c('ff8a2a'), h=10):
    line(img, x, y - h, x, y, c('e8e8f0'))
    for k in range(6):
        wav = int(round(math.sin(t * 7 - k * 0.9)))
        for j in range(4): put(img, x + 1 + k, y - h + j + wav * (k > 1), col if j < 3 else col * 0.7)

# ---------- 훅 / 끝 ----------
OM_LAT, OM_LON = 18.65, -134.0

def mars_space(img, t, seed=41):
    vgrad(img, NAVYG, 0, H)
    stars(img, t, 90, seed=seed, drift=9.0)

def mars_marker(img, cx, cy, R, rot, t, a=1.0):
    x, y, vis = proj(OM_LAT, OM_LON, rot, cx, cy, R)
    if not vis: return
    rr = R * 0.16 + 2.5 * (0.5 + 0.5 * math.sin(t * 6))
    for q in range(0, 360, 6):
        aa = math.radians(q)
        for d in (rr, rr + 1):
            put(img, x + d * math.cos(aa), y + d * math.sin(aa), c('ff8a2a') if d == rr else c('7a2a0a'))
    for d in range(3, 7):
        put(img, x + rr + d, y - rr - d, c('ffd85a'))
    put(img, x, y, c('fff4c8')); put(img, x + 1, y, c('fff4c8'))

def hook_art(ctx):
    img, th = ctx.img, ctx.th
    cy = 130
    if th >= 0:
        k = eob(th / 1.6); R = 24 + 16 * k + 1.5 * max(0, th - 1.6); rot = OM_LON + 75 * (1 - k) - 14 * max(0, th - 1.6)
    else:   # 반복 이음새(끝 1.2초): 끝 장면(cta) 상태에서 처음 상태로 감김
        f = ease((th + 1.2) / 1.2); R = CTA_R + (24 - CTA_R) * f; cy = CTA_CY + (130 - CTA_CY) * f
        rot = (OM_LON + 16 * 2.4) * (1 - f) + (OM_LON + 75) * f
    mars(img, 90, cy, R, rot)
    mars_marker(img, 90, cy, R, rot, th)

CTA_CY, CTA_R = 106, 28      # 끝 장면: 구독 알약(그림 y 약 136~151) 위로 화성을 올림

def cta_art(ctx):
    img, u = ctx.img, ctx.u
    mars_space(img, u + 29)
    rot = OM_LON + 16 * u
    mars(img, 90, CTA_CY, CTA_R, rot)
    mars_marker(img, 90, CTA_CY, CTA_R, rot, u)

# ---------- 장면 ----------
PXKM = 3.9

def s1(ctx):  # 4~10: 에베레스트 vs 올림푸스산 높이 비교(같은 세로 축척)
    img, u, t = ctx.img, ctx.u, ctx.t
    vgrad(img, NAVYG, 0, H)
    # 움직이는 격자(모눈)
    off = (u * 6) % 12
    for gx in np.arange(-off, W, 12):
        for y in range(80, 170, 2): put(img, gx, y, c('1e2456'))
    base = 170
    for km in (5, 10, 15, 20):
        y = base - km * PXKM
        for x in range(0, W, 3): put(img, x, y, c('262c66'))
        rect(img, 0, y, 4, y + 1, c('8a90c8'))
    dx = -2.0 * u
    ev_cx = 34 + dx
    mountain(img, ev_cx, base, EVEREST_M / 1000 * PXKM, 20)
    flag(img, int(ev_cx), int(base - EVEREST_M / 1000 * PXKM), t, h=7)
    grow = ease((u - 0.9) / 2.3)
    om_cx = 120 + dx
    if grow > 0:
        olympus_side(img, om_cx, base, 58, H_OM_KM * PXKM, grow, x_shift=u * 2)
    ground_strip(img, base, base + 10, scroll=u * 4)
    # 에베레스트 높이 점선 + 높이 화살표
    ey = base - EVEREST_M / 1000 * PXKM
    if u > 0.6:
        for x in range(int(ev_cx + 6), int(om_cx + 30), 4): put(img, x, ey, c('ffd85a'))
    if grow > 0.05:
        ty = base - H_OM_KM * PXKM * grow * 0.94
        arrow(img, om_cx + 50, base - 2, om_cx + 50, ty, c('ff8a2a'), head=3)
    dust(img, t, 26, 84, 170, col=c('8a90d0'), vx=6)
    label(ctx, ctx.TX['l_ev'], ev_cx, ey - 8, (220, 226, 255))
    if grow > 0.6:
        label(ctx, ctx.TX['l_om'], om_cx, 150, WHITE)
    if u > 3.4:
        sc = 2 if (u - 3.4) > 0.12 else 1
        label(ctx, ctx.TX['l_x'], om_cx + 26, 95 + 2 * math.sin(t * 3), V2_ORANGE, scale=sc)

# --- 위에서 본 지도 (미리 계산) ---
TC = (90.0, 127.0); TR = 40.0
_dx = (XX + 0.5 - TC[0]) / TR; _dy = (YY + 0.5 - TC[1]) / TR
_r = np.hypot(_dx, _dy)
_h = np.vectorize(shield_profile)(np.minimum(_r, 1.2))
_rng = np.random.default_rng(41)
_n = np.zeros((H, W))
for sc_, amp in ((24, 0.5), (10, 0.3), (5, 0.2)):
    g = _rng.random((H // sc_ + 2, W // sc_ + 2))
    yi = (np.arange(H) / sc_); xi = (np.arange(W) / sc_)
    y0i = yi.astype(int); x0i = xi.astype(int); fy = (yi - y0i)[:, None]; fx = (xi - x0i)[None, :]
    a = g[y0i][:, x0i]; b = g[y0i][:, x0i + 1]; cc = g[y0i + 1][:, x0i]; d = g[y0i + 1][:, x0i + 1]
    _n += amp * ((a * (1 - fx) + b * fx) * (1 - fy) + (cc * (1 - fx) + d * fx) * fy)
# 칼데라: 겹친 구덩이 여러 개
_cal = np.zeros((H, W), bool)
for (ox, oy, rr) in ((0, 0, 4.6), (2.6, 1.6, 3.4), (-2.4, -1.4, 3.0), (1.2, -2.4, 2.4), (-1.9, 2.4, 2.6)):
    _cal |= np.hypot(XX + 0.5 - TC[0] - ox, YY + 0.5 - TC[1] - oy) < rr
_gy, _gx = np.gradient(_h * 3.2 + _n * 0.35)

def lonlat_poly(pts, lon0, lat0, scale):
    out = []
    for lo, la in pts:
        x = (lo - lon0) * math.cos(math.radians(lat0)) * 111.32 * scale
        y = -(la - lat0) * 110.57 * scale
        out.append((TC[0] + x, TC[1] + y))
    return out

ARIZONA = [(-114.05, 37.0), (-109.05, 37.0), (-109.05, 31.33), (-111.07, 31.33), (-114.81, 32.5), (-114.72, 32.72), (-114.47, 32.85),
           (-114.6, 33.4), (-114.43, 34.1), (-114.63, 34.87), (-114.57, 35.2), (-114.65, 35.6), (-114.05, 36.2)]
SKOREA = [(126.6, 37.75), (127.1, 38.3), (128.35, 38.6), (129.0, 37.9), (129.45, 36.9), (129.55, 36.0), (129.35, 35.4), (128.9, 35.1),
          (128.0, 34.85), (127.5, 34.6), (126.55, 34.35), (126.3, 34.75), (126.5, 35.5), (126.75, 36.0), (126.35, 36.6), (126.7, 37.1)]

def dashed_poly(img, pts, col, ph):
    k = 0
    for i in range(len(pts)):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % len(pts)]
        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for j in range(n):
            k += 1
            if ((k + int(ph)) // 3) % 2 == 0:
                put(img, x0 + (x1 - x0) * j / n, y0 + (y1 - y0) * j / n, col)
                put(img, x0 + (x1 - x0) * j / n + 1, y0 + (y1 - y0) * j / n, col * 0.6)

def s2(ctx):  # 10~16: 위에서 본 올림푸스산 + 폭 + 애리조나(남한) 비교
    img, u, t = ctx.img, ctx.u, ctx.t
    ang = math.radians(200 + 30 * u)               # 해가 천천히 돎 → 산 전체 명암이 계속 바뀜
    lxv, lyv = math.cos(ang), math.sin(ang)
    sh = 0.5 + (_gx * lxv + _gy * lyv) * 3.2 + (_n - 0.5) * 0.35 + _h * 0.12
    k = np.clip((sh * 5).astype(int), 0, 4)
    terr = np.array(ROCK)[k]
    inside = _r < 1
    bg = np.array(ROCK)[np.clip((1.2 + (_n - 0.5) * 3 + (_gx * lxv + _gy * lyv) * 0.6).astype(int), 0, 2)]
    img[:] = bg
    img[inside] = terr[inside]
    img[_cal & inside] = img[_cal & inside] * 0.55
    ring_m = (_r >= 0.97) & (_r < 1.03)
    img[ring_m] = img[ring_m] * 0.45
    # 정상 표시 반짝
    if u > 0.3: sparkle(img, TC[0], TC[1], t * 6, c('fff4c8'))
    # 폭 화살표
    g = eob((u - 0.4) / 0.6)
    if g > 0:
        half = TR * g
        line(img, TC[0] - half, TC[1] + TR + 6, TC[0] + half, TC[1] + TR + 6, c('ffd85a'))
        for s_ in (-1, 1):
            line(img, TC[0] + s_ * half, TC[1] + TR + 3, TC[0] + s_ * half, TC[1] + TR + 9, c('ffd85a'))
        if g > 0.9: label(ctx, ctx.TX['l_w'], TC[0], TC[1] + TR - 1, V2_YELLOW)
    if u > 2.8:
        a = ease((u - 2.8) / 0.4)
        if ctx.L == 'en':
            pts = lonlat_poly(ARIZONA, -111.66, 34.17, TR / 300.0)
        else:
            pts = lonlat_poly(SKOREA, 127.85, 36.45, TR / 300.0)
            pts = [(x - 0, y) for x, y in pts]
        m = mask_poly(pts)
        img[m] = img[m] * (1 - 0.25 * a) + c('4ab0ff') * 0.25 * a
        dashed_poly(img, pts, mix(c('ffffff'), c('8ad8ff'), 0.3), t * 10)
        label(ctx, ctx.TX['l_az'], TC[0], TC[1] - 16 if ctx.L == 'en' else TC[1] + 14, (190, 236, 255))
        if ctx.L == 'ko': label(ctx, ctx.TX['l_az2'], TC[0] + 52, TC[1] - 4, V2_ORANGE, scale=2 if u > 3.4 else 1)
    dust(img, t, 30, 82, 176, vx=7)

_CR = np.random.default_rng(17).random(400)

def cliff_scene(img, u, t, L):
    """절벽 아래서 위로 훑어 올라감(지층 + 금 + 명암 4단계)."""
    cam = 130 * ease(u / 2.6)                      # 카메라가 위로(그림이 아래로 내려옴)
    vgrad(img, SKY_DAY, 0, 200)
    # 먼 평원 지평선
    hz = 150 + cam * 0.3
    if hz < 200: rect(img, 0, hz, W, 200, mix(ROCK[3], c('e0b088'), 0.4))
    for y in range(0, 200):
        wy = y - cam
        edge = 112 + 9 * math.sin(wy * 0.045) + 5 * math.sin(wy * 0.15 + 1) + 2 * math.sin(wy * 0.5)
        band = int((wy + 4000) / 8)
        k0 = (2, 3, 2, 1, 2, 3)[band % 6]
        jit = int(_CR[band % 400] * 6)
        for x in range(0, int(edge)):
            k = k0
            if x > edge - 3: k = 4
            elif x > edge - 10: k = min(4, k + 1)
            elif x < 30 + jit * 3: k = max(0, k - 1)
            if (x + jit * 7) % 23 == 0 and (wy % 8) > 1: k = max(0, k - 1)   # 세로 금
            img[y, x] = ROCK[k]
        if (wy % 8) < 1: rect(img, max(0, edge - 40), y, edge - 2, y + 1, ROCK[max(0, k0 - 1)])
        put(img, edge, y, OUT); put(img, edge + 1, y, OUT * 0.5 + img[y, min(W - 1, int(edge) + 1)] * 0.5)
    # 바닥(카메라가 올라가면 아래로 사라짐)
    gy = 170 + cam
    if gy < 200:
        rect(img, 0, gy, W, 200, ROCK[1]); line(img, 0, gy, W, gy, ROCK[3])
        suit_person(img, 140, gy, s=3, t=t, rot=-0.15)
    # 떨어지는 작은 돌
    r = np.random.default_rng(3)
    for k in range(10):
        ph = r.random(); x = 110 + r.random() * 30
        y = ((t * 40 + ph * 200) % 200)
        rect(img, x + y * 0.04, y, x + 2 + y * 0.04, y + 2, ROCK[0]); put(img, x + y * 0.04, y, ROCK[3])

def slope_scene(img, u, t):
    """완만한 5% 비탈(실제 비율)을 걷는 우주인. 평지처럼 보임."""
    vgrad(img, SKY_DAY, 0, 200)
    scroll = u * 30
    def gy(x): return 162 - SLOPE * (x - 90)
    for layer, (off, colk, amp, sp) in enumerate(((34, 0.6, 3, 0.15), (20, 0.35, 4, 0.4))):
        cc = mix(ROCK[3], c('e8c0a0'), colk)
        for x in range(W):
            hy = gy(x) - off - amp * math.sin((x + scroll * sp) * 0.04 + layer) - 1.5 * math.sin((x + scroll * sp) * 0.13)
            rect(img, x, hy, x + 1, gy(x), cc)
            put(img, x, hy, mix(cc, c('fff0e0'), 0.4))
    for x in range(W):
        y0 = gy(x)
        rect(img, x, y0, x + 1, 200, ROCK[2]); put(img, x, y0, ROCK[4])
        rect(img, x, y0 + 8, x + 1, 200, ROCK[1])
    r = np.random.default_rng(8)
    for k in range(30):
        bx = (r.random() * (W + 40) - scroll * (1.0 + 0.5 * (k % 3))) % (W + 40) - 20
        dep = r.random()
        y = gy(bx) + 2 + dep * 34
        s_ = 1 + int(dep * 3)
        rect(img, bx, y - s_, bx + s_ * 2, y, ROCK[0]); rect(img, bx, y - s_, bx + s_ * 2 - 1, y - s_ + 1, ROCK[3])
    px = 70
    for k in range(9):      # 발자국
        fx = px - 6 - ((scroll + k * 10) % 90)
        rect(img, fx, gy(fx) + 1, fx + 2, gy(fx) + 2, ROCK[0])
    sw = math.sin(t * 7)
    suit_person(img, px, gy(px) + 1, rot=-0.05, s=3, t=t, limbs=0.5 + 0.5 * sw)
    # 경사 표시 삼각형(실제 비율 5%)
    x0, x1 = 100, 172
    yA = gy(x0) - 16; yB = gy(x1) - 16
    line(img, x0, yA, x1, yB, c('ff8a2a'), w=2); line(img, x0, yA, x1, yA, c('ffd85a'))
    line(img, x1, yA, x1, yB, c('ffd85a'))

def s3(ctx):  # 16~22: 절벽 → 완만한 비탈
    img, u, t = ctx.img, ctx.u, ctx.t
    if u < 3.0:
        cliff_scene(img, u, t, ctx.L)
        dust(img, t, 30, 82, 176, vx=10)
        if u > 0.5: label(ctx, ctx.TX['l_cliff'], 150, 100 + 6 * ease((u - 0.5) / 0.4), V2_YELLOW)
    else:
        v = u - 3.0
        slope_scene(img, v, t)
        if v < 0.25: flash(img, 0.5 * (1 - v / 0.25), c('f0d0b0'))
        dust(img, t, 30, 82, 176, vx=-14)
        label(ctx, ctx.TX['l_slope'], 138, 118, V2_ORANGE)

def caldera_view(img, u, t):
    """정상 테두리에서 칼데라를 내려다봄: 먼 테두리, 계단 벽, 바닥 구덩이, 아래 먼지 폭풍."""
    pan = u * 8.0 + 6 * math.sin(u * 0.6)
    vgrad(img, SKY_TOP, 0, 118)
    stars(img, t, 30, seed=9, ymax=80)
    def rim(x): return 108 + 2.5 * math.sin((x + pan) * 0.05) + 1.2 * math.sin((x + pan) * 0.19)
    # 칼데라 밖 멀리 먼지 폭풍 층(양옆 아래)
    for x in range(W):
        y = 114 + 1.5 * math.sin((x + t * 14) * 0.09)
        rect(img, x, y, x + 1, 124, mix(c('c88a62'), c('f0d0b0'), 0.5 + 0.5 * math.sin(x * 0.17 + t * 2.2)))
    # 먼 안쪽 벽(계단)
    for x in range(W):
        top = rim(x)
        for y in range(int(top), 140):
            d = y - top
            k = 3 if d < 3 else (2 if d < 11 else (3 if d < 14 else (1 if d < 24 else 2)))
            if int(x + pan * 1.0) % 17 == 0 and d > 3: k = max(0, k - 1)
            img[y, x] = ROCK[k]
        put(img, x, top, ROCK[4]); put(img, x, top - 1, OUT)
    # 칼데라 바닥 + 겹친 구덩이
    rect(img, 0, 134, W, 160, ROCK[1])
    for (ox, oy, rx, ry, k) in ((40, 141, 36, 5, 0), (120, 146, 44, 7, 0), (85, 152, 28, 4, 2)):
        x0 = ((ox - pan * 1.6) % (W + 100)) - 50
        m = ellipse(img, x0, oy, rx, ry, ROCK[k])
        edge_of(img, m & (YY < oy), ROCK[3])
    # 가까운 테두리 땅
    for x in range(W):
        y = 160 + 3 * math.sin((x + pan * 2.2) * 0.06) + 0.06 * (x - 90)
        rect(img, x, y, x + 1, 200, ROCK[2]); put(img, x, y, ROCK[4]); rect(img, x, y + 6, x + 1, 200, ROCK[1])
    r = np.random.default_rng(12)
    for k in range(14):
        bx = (r.random() * (W + 40) - pan * 2.2) % (W + 40) - 20
        y = 168 + r.random() * 20
        rect(img, bx, y, bx + 3, y + 2, ROCK[0]); rect(img, bx, y, bx + 2, y + 1, ROCK[3])

def gauge(img, cx, cy, R, frac, t):
    for yy in range(-R, R + 1):
        for xx in range(-R, R + 1):
            d = math.hypot(xx, yy)
            if d <= R: put(img, cx + xx, cy + yy, c('f4f0e0') if d < R - 1.5 else c('2a2a40'))
    for k in range(9):
        a = math.radians(210 - k * 30)
        for dd in (R - 4, R - 3): put(img, cx + dd * math.cos(a), cy - dd * math.sin(a), c('2a2a40'))
    a = math.radians(210 - 240 * frac + 2 * math.sin(t * 20) * (frac < 0.05))
    for dd in range(0, R - 3): put(img, cx + dd * math.cos(a), cy - dd * math.sin(a), c('e83a3a'))
    put(img, cx, cy, c('2a2a40'))

def s4(ctx):  # 22~29: 정상 칼데라, 기압 계기판, 우주복
    img, u, t = ctx.img, ctx.u, ctx.t
    caldera_view(img, u, t)
    # 기압 계기판: 지구(1) → 정상(0.0009)
    frac = 1 - eob((u - 0.6) / 1.6) * (1 - P_TOP_PCT / 100)
    gauge(img, 156, 101, 13, frac, t)
    label(ctx, ctx.TX['l_air'], 132, 98, (220, 226, 255))
    if u > 2.0: label(ctx, ctx.TX['l_top'], 146, 124, V2_ORANGE)
    # 우주인 + 깃발
    walk = ease((u - 3.0) / 1.5)
    px = 26 + 18 * walk
    suit_person(img, px, 171, s=3, t=t, limbs=(0.5 + 0.5 * math.sin(t * 8)) * (0 < walk < 1))
    if u > 4.6: flag(img, int(px + 12), 171, t, h=14)
    if u > 1.0: label(ctx, ctx.TX['l_cal'], 96, 150, (255, 230, 200))
    dust(img, t, 22, 84, 176, vx=5, col=c('fff0e0'))

SCENES = [(4.0, 10.0, s1), (10.0, 16.0, s2), (16.0, 22.0, s3), (22.0, 29.0, s4)]

META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'series': 'What If', 'ep': N,
        'title': 'What if you climbed Olympus Mons on Mars? 72,000 ft',
        'hook': f'Olympus Mons on Mars peaks about 72,000 ft (21.9 km) high, about {RATIO:.1f}x Mount Everest.',
        'body': [f'[Size] About {WIDTH_MI:.0f} miles wide, with a base roughly the size of Arizona.',
                 f'[The climb] Cliffs up to about 4-5 miles (6-8 km) high ring the edge, then the flanks average only a 5% slope ({SLOPE_DEG:.1f} degrees).',
                 f'[Why it looks flat] On Mars your horizon is only about {HORIZON_KM * MPH:.0f} miles away, so the summit stays hidden and the slope feels like a plain.',
                 f'[At the top] A caldera up to about {CALDERA_MI:.0f} miles across, and air pressure under 0.1% of Earth\'s, so you need a spacesuit the whole way.',
                 'Simplified for a short video; visuals made with code for explanation.'],
        'extra_tags': ['olympus mons', 'what if you climbed olympus mons', 'mars', 'largest volcano in the solar system',
                       'tallest mountain in the solar system', 'mount everest', 'mars facts', 'space facts', 'astronomy'],
        'sources': ['NASA JPL: PIA25223 Olympus Mons (jpl.nasa.gov)', 'NASA StarChild: Olympus Mons (starchild.gsfc.nasa.gov)',
                    'NASA Mars Fact Sheet (nssdc.gsfc.nasa.gov)', 'Olympus Mons, MOLA heights and caldera size (Plescia 2004, JGR; via Wikipedia)'],
        'next': 'What If #42: You stood in a Category 5 hurricane',
        'bonus': f'Mars gravity is 38% of Earth\'s, so your gear would feel much lighter on the climb.', 'question': 'Would you make the climb?'},
 'ko': {'channel': 'whatif_ko', 'series': '만약에', 'ep': N,
        'title': '화성 올림푸스산에 오르면? 높이 약 22km',
        'hook': f'화성 올림푸스산은 높이 약 22km(21.9km), 에베레스트의 약 {RATIO:.1f}배예요.',
        'body': [f'[크기] 폭 약 600km, 밑면 넓이가 남한의 약 {KOREA_X:.0f}배예요.',
                 f'[오르는 길] 가장자리엔 높이 최대 약 6~8km 절벽, 그 위 비탈은 평균 경사 5%({SLOPE_DEG:.1f}도)뿐이에요.',
                 f'[평지 같은 이유] 화성에선 지평선이 약 {HORIZON_KM:.1f}km 앞이라 꼭대기가 안 보이고 평지처럼 느껴져요.',
                 '[꼭대기] 칼데라 폭 약 60~80km, 기압은 지구의 0.1%도 안 돼 내내 우주복이 필요해요.',
                 '짧은 영상을 위해 단순화했어요. 그림은 설명용으로 코드로 만들었어요.'],
        'extra_tags': ['올림푸스산', '화성', '태양계에서 가장 높은 산', '에베레스트', '우주 상식', '천문학', '과학 쇼츠', '만약에'],
        'sources': ['NASA JPL: PIA25223 Olympus Mons', 'NASA StarChild: Olympus Mons', 'NASA Mars Fact Sheet', 'Plescia 2004, JGR (올림푸스산 높이·칼데라)'],
        'next': '만약에 #42 5등급 허리케인 속에 서 있으면?',
        'bonus': '화성 중력은 지구의 38%라 짐이 훨씬 가볍게 느껴져요.', 'question': '여러분은 올라가 볼래요?'},
}
