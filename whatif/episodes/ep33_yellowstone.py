"""만약에 #33 — 옐로스톤이 터지면? / What if Yellowstone erupted?  (STYLE v2)"""
import math, numpy as np
from whatif_core import *
import render_whatif as rw
from kit2430 import text_w, vgrad, smooth_cols, stars, ellipse, glow_disc, sparkle, mix, poly, line, outline_out, ell_mask, mask_poly, edge_of, OUT
from wlib1723 import thermometer, motes, fdisc

N = 33
STYLE = 'v2'
# --- 사실 (USGS Yellowstone Volcano Observatory) ---
LC_AGE = 631000                  # 라바 크릭 분화(가장 최근 초대형) 약 63만 1천 년 전
LC_KM3 = 1000.0                  # 퇴적물 약 1,000 km³
HR_KM3 = 2450.0                  # 허클베리 리지 약 2,450 km³ (약 208만~210만 년 전)
HR_AGE_MA = 2.08
MSH_KM3 = 1.3                    # 세인트헬렌스 1980 화산재(다져지기 전) 약 1.3 km³ = 0.3 mi³
KM3_MI3 = 0.239913
LC_MI3, HR_MI3, MSH_MI3 = LC_KM3 * KM3_MI3, HR_KM3 * KM3_MI3, MSH_KM3 * KM3_MI3
CAL_KM = (85.0, 45.0)            # 옐로스톤 칼데라 85 x 45 km
CAL_MI = (CAL_KM[0] * MPH, CAL_KM[1] * MPH)
ODDS = 730000                    # USGS: 1년 확률 약 1/730,000 (0.00014%)
ODDS_PCT = 100.0 / ODDS
NEAR_KM = 500.0                  # 500 km 안 도시: 수 cm ~ 1 m 넘게 (USGS 2014 모델)
EDGE = {k: v ** (1 / 3) for k, v in (('msh', MSH_KM3), ('lc', LC_KM3), ('hr', HR_KM3))}
FACTS = {'lava_creek_years_ago': LC_AGE, 'lava_creek_km3': LC_KM3, 'lava_creek_mi3': LC_MI3, 'huckleberry_km3': HR_KM3,
         'huckleberry_mi3': HR_MI3, 'st_helens_ash_km3': MSH_KM3, 'st_helens_ash_mi3': MSH_MI3, 'caldera_mi': CAL_MI,
         'annual_odds_pct': ODDS_PCT, 'lc_over_msh': LC_KM3 / MSH_KM3, 'cube_edge_km': EDGE, 'near_zone_mi': NEAR_KM * MPH}
CHECKS = [f'Lava Creek 1,000 km3 * 0.2399 = {LC_MI3:.0f} cubic miles; Huckleberry Ridge 2,450 km3 = {HR_MI3:.0f} cubic miles',
          f'Mount St. Helens 1980 ash about 1.3 km3 = {MSH_MI3:.2f} cubic miles; Lava Creek / St. Helens = {LC_KM3 / MSH_KM3:.0f} (different measures, so "hundreds of times")',
          f'Caldera 85 x 45 km = {CAL_MI[0]:.0f} x {CAL_MI[1]:.0f} miles',
          f'Annual odds 1/730,000 = {ODDS_PCT:.5f} %',
          f'Cube edges (km): St. Helens {EDGE["msh"]:.2f}, Lava Creek {EDGE["lc"]:.1f}, Huckleberry {EDGE["hr"]:.1f}',
          f'Near zone 500 km = {NEAR_KM * MPH:.0f} miles']

HOOK_NUM = {'en': (LC_AGE, 0), 'ko': (LC_AGE, 0)}
TX = {
 'en': dict(t1='What if Yellowstone erupted?', t2='{n} yrs ago', next='Deepest dive?',
            l_cal='CALDERA', l_size=f'{CAL_MI[0]:.0f} x {CAL_MI[1]:.0f} mi', l_lake='LAKE', l_mush='CRYSTAL MUSH', l_solid='MOSTLY SOLID',
            l_melt='MELT', l_msh='ST. HELENS', l_lc='LAVA CREEK', l_hr='HUCKLEBERRY RIDGE',
            v_msh=f'{MSH_MI3:.1f} mi³', v_lc=f'{LC_MI3:.0f} mi³', v_hr=f'{HR_MI3:.0f} mi³', l_ys='YELLOWSTONE',
            r1='3+ FT', r2='INCHES', r3='DUSTING', l_cool='COOLER', l_dot='1 DOT = 1,000 YEARS', l_odds='1 IN 730,000 / YEAR',
            l_magma='MAGMA', l_geyser='GEYSER'),
 'ko': dict(t1='옐로스톤이 터지면?', t2='{n}년 전', next='심해 압력?',
            l_cal='칼데라', l_size=f'{CAL_KM[0]:.0f} x {CAL_KM[1]:.0f} km', l_lake='호수', l_mush='결정 덩어리', l_solid='대부분 고체',
            l_melt='녹은 곳', l_msh='세인트헬렌스', l_lc='라바 크릭', l_hr='허클베리 리지',
            v_msh=f'{MSH_KM3:.1f} km³', v_lc=f'{LC_KM3:,.0f} km³', v_hr=f'{HR_KM3:,.0f} km³', l_ys='옐로스톤',
            r1='1m 넘게', r2='수 cm', r3='수 mm', l_cool='기온 하강', l_dot='점 하나 = 1,000년', l_odds='1년에 73만분의 1',
            l_magma='마그마', l_geyser='간헐천'),
}
CAPS = {
 'en': [(0.2, 2.0, 'Its last giant blast was that long ago'), (2.0, 4.0, 'So what if it blew today?'),
        (4.0, 7.0, f'Under the geysers, a caldera {CAL_MI[0]:.0f} miles long'),
        (7.0, 10.0, "Below sits magma, but it's mostly solid crystal mush"),
        (10.0, 13.0, 'Mount St. Helens in 1980 was a tiny cube'),
        (13.0, 16.0, "Yellowstone's blasts were hundreds of times bigger"),
        (16.0, 19.0, "Ash would spread out in all directions, like a bull's-eye"),
        (19.0, 22.0, '3+ feet nearby, inches across the Midwest'),
        (22.0, 25.0, 'Global climate could cool for years to decades'),
        (25.0, 28.6, f'The odds: about one in {ODDS:,} each year')],
 'ko': [(0.2, 2.0, '마지막 초대형 분화가 이만큼 전'), (2.0, 4.0, '오늘 터지면 어떻게 될까요?'),
        (4.0, 7.0, f'간헐천 아래 칼데라는 길이 약 {CAL_KM[0]:.0f}km'),
        (7.0, 10.0, '그 아래 마그마는 대부분 굳은 결정이에요'),
        (10.0, 13.0, '1980년 세인트헬렌스는 아주 작은 상자'),
        (13.0, 16.0, '옐로스톤 초대형 분화는 수백 배 더 컸어요'),
        (16.0, 19.0, '화산재는 과녁처럼 사방으로 퍼져요'),
        (19.0, 22.0, '가까운 곳은 1m 넘게, 중서부는 수 cm'),
        (22.0, 25.0, '지구 기후가 수년에서 수십 년 식을 수 있어요'),
        (25.0, 28.6, '하지만 확률은 해마다 약 73만분의1')],
}
SFX = [(0.0, 'rise', 0.8), (0.5, 'splash', 0.6), (4.0, 'whoosh', 0.8), (7.0, 'zap', 0.4), (10.0, 'whoosh', 0.8), (10.8, 'tick', 0.8),
       (12.0, 'boom', 0.5), (13.5, 'boom', 0.7), (16.0, 'whoosh', 0.8), (16.5, 'rumble', 0.6), (19.5, 'rumble', 0.4),
       (22.0, 'whoosh', 0.8), (25.0, 'ding', 0.6), (27.0, 'beep', 0.5)]

# ---------- 공통 그림 ----------
SKY = [c('2a4a8a'), c('3a64a8'), c('5a84c0'), c('84a8d4'), c('b0c8e0')]
MTN1, MTN2 = c('4a5a7a'), c('3a4660')
PINE = ramp('0e2418', '1a3a24', '2a5432', '3e7040')
ROCK = [c('5a4434'), c('4a382c'), c('3c2e26'), c('302620')]
MAGR = ramp('5a1406', 'a02a08', 'e05a10', 'ff9a30', 'ffd870')
XTAL = ramp('3a3430', '5a5048', '7a6e60', '9a8c78')

def pine(img, x, y, h, col_i=2):
    for k in range(int(h)):
        w = (h - k) * 0.42
        rect(img, x - w, y - k, x + w + 1, y - k + 1, PINE[col_i] if k % 3 else PINE[col_i - 1])
    rect(img, x, y, x + 1, y + 2, c('3a2414'))

def geyser(img, x, y, t, power):
    """간헐천 물기둥 + 김. power 0..1"""
    r = np.random.default_rng(5)
    hgt = 60 * power
    for k in range(120):
        ph = r.random(); life = 1.2
        a = (t * 1.0 + ph) % 1.0
        vy = hgt * (0.7 + 0.3 * r.random()); vx = (r.random() - 0.5) * 6
        yy = y - vy * 2.2 * a + 60 * a * a * power; xx = x + vx * a * 4
        if a < 0.9 and yy < y:
            col = c('ffffff') if a < 0.4 else c('c8d8f0')
            put(img, xx, yy, col)
            if a < 0.5: put(img, xx + 1, yy, c('e8f0ff'))
    for k in range(5):   # 김 구름
        a = (t * 0.35 + k / 5) % 1
        ellipse(img, x + 8 * math.sin(k * 2 + t) + a * 18, y - 10 - a * 60 * (0.4 + power), 3 + a * 10, 2 + a * 6, mix(c('f0f4ff'), c('9ab0d0'), a))

def landscape(img, t, zoom=1.0, glow=1.0, gpow=0.5):
    """옐로스톤 단면 풍경: 하늘·산·숲·간헐천 / 땅속 마그마 저장소."""
    gy = 126
    vgrad(img, smooth_cols(SKY, 10), 0, gy)
    # 먼 산 2겹(천천히 흐름)
    for L, (col, amp, base, sp) in enumerate(((MTN1, 18, 104, 1.5), (MTN2, 12, 112, 3.0))):
        for x in range(W):
            xx = x + t * sp
            hh = base - amp * (0.5 + 0.5 * math.sin(xx * 0.045 + L * 2)) - 5 * math.sin(xx * 0.13 + L)
            rect(img, x, hh, x + 1, gy, col)
            if L == 0 and hh < base - amp * 0.75: put(img, x, hh, c('e8eef8'))
    # 숲
    r = np.random.default_rng(3)
    for k in range(26):
        x = (r.random() * 220 + t * 5) % 220 - 20
        pine(img, x, gy - 1, 6 + r.random() * 7, 2 + (k % 2))
    rect(img, 0, gy - 2, W, gy, c('5a6a3a'))
    # 온천(그랜드 프리즈매틱 느낌)
    for (cx, rx, ry) in ((34, 13, 3),):
        ellipse(img, cx, gy - 1, rx + 3, ry + 1.5, c('e07a2a'))
        ellipse(img, cx, gy - 1, rx + 1.5, ry + 0.8, c('e8c840'))
        ellipse(img, cx, gy - 1, rx, ry, c('3ab0d8'))
        ellipse(img, cx - 2, gy - 1.5, rx * 0.5, ry * 0.5, c('2a7ab8'))
        for k in range(4):
            a = (t * 0.4 + k / 4) % 1
            ellipse(img, cx + (k - 1.5) * 6 + a * 8, gy - 4 - a * 26, 2 + a * 5, 1 + a * 3, mix(c('f0f4ff'), c('9ab0d0'), a))
    geyser(img, 128, gy - 2, t, gpow)
    # 땅속 지층
    for k, col in enumerate(ROCK):
        y0 = gy + k * 16
        rect(img, 0, y0, W, y0 + 16, col)
        for x in range(0, W, 2):
            put(img, x, y0 + 3 * math.sin(x * 0.09 + k * 1.7), mix(col, c('000000'), 0.25))
    # 마그마 저장소(결정 덩어리 + 녹은 틈 빛)
    cx, cy, rx, ry = 90, 160, 64, 13
    m = ell_mask(cx, cy, rx, ry)
    pulse = 0.5 + 0.5 * math.sin(t * 3.2)
    D = np.sqrt(((XX + 0.5 - cx) / rx) ** 2 + ((YY + 0.5 - cy) / ry) ** 2)
    lv = np.clip(((1 - D) * 4.2 + 0.4 * pulse * glow).astype(int), 0, 4)
    img[m] = np.array([XTAL[1], XTAL[2], MAGR[1], MAGR[2], MAGR[3]])[lv[m]]
    r = np.random.default_rng(19)
    for k in range(9):   # 빛나는 틈(녹은 마그마 줄)
        x, y = cx - rx * 0.8 + r.random() * rx * 1.6, cy - ry * 0.5 + r.random() * ry
        for j in range(14):
            nx = x + 1.6 + r.random() * 1.2; ny = y + (r.random() - 0.5) * 2.2
            if ((nx - cx) / rx) ** 2 + ((ny - cy) / ry) ** 2 < 0.85:
                line(img, x, y, nx, ny, MAGR[4] if (j + int(t * 6)) % 5 else MAGR[3])
            x, y = nx, ny
    outline_out(img, m, OUT)
    glow_disc(img, cx, cy, 26 * glow, MAGR[3], 0.18 * glow * (0.7 + 0.3 * pulse))
    # 열 올라오는 선
    for k in range(7):
        x = 30 + k * 20; ph = (t * 0.8 + k * 0.37) % 1
        for j in range(6):
            yy = cy - ry - 4 - ph * 30 - j * 2
            if yy > gy + 2: put(img, x + 1.5 * math.sin(yy * 0.4 + t * 3), yy, mix(MAGR[3], ROCK[1], 0.3 + 0.1 * j))

def hook_art(ctx):
    img, th = ctx.img, ctx.th
    burst = 0.4 + 0.6 * ease((th + 0.2) / 0.8) * (1 - 0.6 * ease((th - 2.6) / 1.2))
    landscape(img, th, gpow=burst)
    ctx.text(ctx.TX['l_magma'], 160 * 1.5 - 8, (255, 240, 200))

def cta_art(ctx):
    img, th = ctx.img, ctx.th
    landscape(img, th, gpow=0.4)

# ---------- 장면 1: 위에서 본 칼데라 → 결정 덩어리 확대 ----------
def map_view(img, t, u):
    vgrad(img, smooth_cols([c('2a4a2a'), c('325430'), c('3a5c34')], 6), 0, H)
    r = np.random.default_rng(11)
    for k in range(70):   # 숲 덩어리
        x, y, s = r.random() * W, 70 + r.random() * 130, 2 + r.random() * 4
        ellipse(img, x, y, s, s * 0.7, c('1e3a22') if k % 3 else c('2a4a28'))
    for k in range(10):   # 산 능선(밝은 점선)
        x0, y0 = r.random() * W, 80 + r.random() * 110
        for j in range(14): put(img, x0 + j * 2, y0 + 2 * math.sin(j * 0.8 + k), c('5a6e44'))
    # 옐로스톤 호수
    lake = [(96, 132), (108, 128), (118, 134), (114, 142), (120, 150), (110, 156), (104, 150), (98, 156), (92, 148), (94, 140)]
    m = mask_poly(lake); img[m] = c('2a6aa8')
    img[m & (YY < 140)] = c('3a7ab8')
    outline_out(img, m, c('1a3a5a'))
    sh = (XX + t * 6 + YY * 0.3) % 40 < 1
    img[m & sh] = c('6aa8d8')
    # 칼데라 테두리(점선이 그려짐)
    cx, cy, rx, ry = 88, 132, 56, 30
    prog = ease(u / 2.0)
    n = 140
    for k in range(int(n * prog)):
        a = k / n * 2 * math.pi - math.pi / 2
        if (k // 3) % 2 == 0:
            for d in (-0.8, 0, 0.8, 1.6):
                put(img, cx + (rx + d) * math.cos(a), cy + (ry + d) * math.sin(a), c('ff8a2a') if d < 1 else c('7a2a0a'))
    # 간헐천 분지의 김
    for (gx, gy) in ((58, 128), (62, 140), (72, 120), (50, 150)):
        for k in range(3):
            a = (t * 0.5 + k / 3 + gx * 0.01) % 1
            ellipse(img, gx + a * 6, gy - a * 14, 1 + a * 4, 1 + a * 2.5, mix(c('ffffff'), c('7a9a7a'), a))
    # 구름 그림자
    for k in range(3):
        x = (k * 80 + t * 10) % 260 - 40
        mm = ell_mask(x, 100 + k * 35, 26, 9)
        img[mm] = img[mm] * 0.75
    # 축척 막대
    if u > 1.6:
        g = eob((u - 1.6) / 0.4)
        rect(img, cx - rx, 170, cx - rx + 2 * rx * g, 172, c('ffd85a'))
        rect(img, cx - rx, 167, cx - rx + 1, 175, c('ffd85a')); rect(img, cx - rx + 2 * rx * g - 1, 167, cx - rx + 2 * rx * g, 175, c('ffd85a'))

def mush(img, t, u, zoom=1.0):
    """결정 덩어리(보로노이 알갱이) + 사이의 녹은 마그마(주황)."""
    vgrad(img, [c('201410')], 0, H)
    r = np.random.default_rng(8)
    n = 70
    px = r.random(n) * 220 - 20; py = 70 + r.random(n) * 130
    px = 90 + (px - 90) * zoom + 2 * np.sin(t * 0.7 + np.arange(n)); py = 135 + (py - 135) * zoom + 1.5 * np.cos(t * 0.6 + np.arange(n) * 1.3)
    ys, xs = slice(60, 210), slice(0, W)
    X = XX[ys, xs] + 0.5; Y = YY[ys, xs] + 0.5
    d = (X[..., None] - px) ** 2 + (Y[..., None] - py) ** 2
    o = np.argsort(d, axis=2)
    i1 = o[..., 0]; i2 = o[..., 1]
    d1 = np.sqrt(np.take_along_axis(d, i1[..., None], 2)[..., 0]); d2 = np.sqrt(np.take_along_axis(d, i2[..., None], 2)[..., 0])
    gap = d2 - d1
    shade = (i1 % 4)
    grad = ((X - px[i1]) * -0.6 + (Y - py[i1]) * -0.5) / (8 * zoom)
    k = np.clip((shade * 0.5 + grad + 1.2).astype(int), 0, 3)
    sub = img[ys, xs]
    sub[:] = np.array(XTAL)[k]
    pulse = 0.5 + 0.5 * np.sin(t * 3 + X * 0.05)
    melt = gap < (1.6 + 0.9 * pulse) * zoom
    core = gap < 0.7 * zoom
    sub[melt] = np.array(MAGR[2])
    sub[core] = np.array(MAGR[4]) * 0.5 + np.array(MAGR[3]) * 0.5
    edge = (gap >= (1.6 + 0.9 * pulse) * zoom) & (gap < (2.4 + 0.9 * pulse) * zoom)
    sub[edge] = np.array(XTAL[0])
    # 반짝이는 결정면
    for j in range(12):
        if math.sin(t * 5 + j * 1.9) > 0.6: sparkle(img, px[j * 5 % n] - 3, py[j * 5 % n] - 3, t * 7 + j, c('e8e0d0'))

def s1(ctx):
    img, u, t = ctx.img, ctx.u, ctx.t
    if u < 3.2:
        map_view(img, t, u)
        ctx.text(ctx.TX['l_cal'], 128 * 1.5 - 8, (255, 138, 42), center=False, x=150 * 1.5 - 20)
        ctx.text(ctx.TX['l_lake'], 142 * 1.5 - 8, (190, 220, 255), center=False, x=122 * 1.5)
        if u > 1.8: ctx.text(ctx.TX['l_size'], 178 * 1.5 - 4, (255, 216, 90))
        if u > 2.9: flash(img, (u - 2.9) / 0.3 * 0.6, c('ff9a30'))
    else:
        uu = u - 3.2
        mush(img, t, uu, zoom=1.0 + 0.35 * ease(uu / 2.8))
        if uu < 0.25: flash(img, 0.6 * (1 - uu / 0.25), c('ff9a30'))
        ctx.text(ctx.TX['l_mush'], 126, (255, 240, 220))
        if uu > 0.6: ctx.text(ctx.TX['l_solid'], 236, (255, 216, 90))
        if uu > 1.3: ctx.text(ctx.TX['l_melt'] + ' →', 178, (255, 138, 42), center=False, x=20)

# ---------- 장면 2: 부피 상자 비교 ----------
def iso_cube(img, cx, by, e, cols, outline=OUT):
    """아래 꼭짓점이 (cx, by)인 등각 정육면체. e = 한 변(px)."""
    if e < 1.5:
        rect(img, cx - 1, by - 2, cx + 1, by, cols[0]); return
    a = e * 0.866; b = e * 0.5
    top = [(cx, by - e - 2 * b), (cx + a, by - e - b), (cx, by - e), (cx - a, by - e - b)]
    left = [(cx - a, by - e - b), (cx, by - e), (cx, by), (cx - a, by - b)]
    right = [(cx, by - e), (cx + a, by - e - b), (cx + a, by - b), (cx, by)]
    m1 = mask_poly(top); m2 = mask_poly(left); m3 = mask_poly(right)
    img[m2] = cols[1]; img[m3] = cols[2]; img[m1] = cols[0]
    mm = m1 | m2 | m3
    outline_out(img, mm, outline)
    line(img, cx, by - e, cx, by, mix(cols[2], c('000000'), 0.3))
    line(img, cx - a, by - e - b, cx, by - e, mix(cols[0], c('ffffff'), 0.25))
    line(img, cx, by - e, cx + a, by - e - b, mix(cols[0], c('ffffff'), 0.25))

ASHC = [c('c8c0b4'), c('8a8478'), c('5e5a52')]
ASHO = [c('ffb060'), c('e07a2a'), c('a04a1a')]
def s2(ctx):
    img, u, t = ctx.img, ctx.u, ctx.t
    vgrad(img, smooth_cols([c('0e1230'), c('161a40'), c('1e2250')], 8), 0, H)
    # 바닥 격자(원근)
    hz = 178
    stars(img, t, 50, seed=12, ymax=hz)
    for k in range(9):
        kk = (k + t * 0.9) % 9
        y = hz + kk * kk * 0.8
        rect(img, 0, y, W, y + 1, c('2e3670'))
    for k in range(-12, 13):
        o = (t * 3) % 8
        line(img, 90 + k * 8 + o * 0.27, hz, 90 + k * 30 + o, 240, c('2e3670'))
    z = 1.0 + 0.1 * ease(u / 6)
    s = 28 / EDGE['hr'] * z
    items = [('msh', 24, ASHC, 0.2), ('lc', 86, ASHO, 1.4), ('hr', 140, ASHO, 3.2)]
    for (k, x, cols, t0) in items:
        g = eob((u - t0) / 0.5)
        if g <= 0: continue
        e = EDGE[k] * s * g
        bob = 1.0 * math.sin(t * 2 + x) * g
        xx = 90 + (x - 90) * z
        iso_cube(img, xx, 176 + bob, max(e, 1.0), cols)
        if g < 1 and k != 'msh':
            for q in range(24):   # 솟는 재 가루
                a = (q * 0.37 + t * 1.5) % 1
                put(img, xx + (q - 12) * 2.2 * g, 176 - e * 1.6 - a * 20, ASHC[q % 3])
    # 화산재 알갱이 떠다님
    motes(img, t, 46, 0, 70, W, 176, c('9a948a'), vx=4, vy=-6, seed=33)
    if u > 0.35:   # 작은 상자 강조 원
        rr = 7 + math.sin(t * 6)
        for q in range(32):
            a = q / 32 * 6.28
            if q % 2 == 0: put(img, 24 * z + 90 * (1 - z) + rr * math.cos(a), 174 + rr * math.sin(a) * 0.8, c('ffd85a'))
    def lab(name, val, y, u0, x=None, right=False):
        if u <= u0: return
        for (key, yy, col) in ((name, y, (255, 240, 220)), (val, y + 16, (255, 138, 42))):
            sw = text_w(ctx.TX[key]) if ctx.L == 'en' else text_w(ctx.TX[key])
            xx = (266 - sw) if right else (x - sw / 2 if x is not None else 4)
            ctx.text(ctx.TX[key], yy, col, center=False, x=max(4, xx))
    lab('l_msh', 'v_msh', 192, 0.4)
    lab('l_lc', 'v_lc', 162, 1.7, x=86 * 1.5)
    lab('l_hr', 'v_hr', 124, 3.5, right=True)

# ---------- 장면 3: 미국 지도 + 화산재 과녁 ----------
LON0, LON1, LAT0, LAT1 = -126.0, -65.0, 24.0, 50.0
KX = math.cos(math.radians(40))
MX0, MW = 10, 160
SC = MW / ((LON1 - LON0) * KX)
MY0 = 86
def mxy(lat, lon):
    return MX0 + (lon - LON0) * KX * SC, MY0 + (LAT1 - lat) * SC

MEX = [(-117.1, 32.5), (-114.7, 32.7), (-111.0, 31.3), (-108.2, 31.3), (-106.5, 31.8), (-104.5, 29.6), (-103.0, 29.0), (-101.4, 29.8), (-99.5, 27.5), (-97.2, 25.9)]
LAKES = [(47.7, -87.5, 2.6, 0.9), (44.0, -87.0, 0.7, 2.2), (44.8, -82.4, 1.0, 1.5), (42.2, -81.2, 1.9, 0.5), (43.7, -77.9, 1.3, 0.4)]
YS = (44.6, -110.5)
CITIES = [('Billings', 45.8, -108.5), ('Minneapolis', 44.98, -93.27), ('Denver', 39.74, -104.99), ('New York', 40.71, -74.0), ('Miami', 25.76, -80.19)]
def us_map(img, t):
    vgrad(img, smooth_cols([c('0c1a3a'), c('102248'), c('142a54')], 8), 0, H)
    lon = LON0 + (XX + 0.5 - MX0) / (KX * SC); lat = LAT1 - (YY + 0.5 - MY0) / SC
    ok = (lon >= LON0) & (lon < LON1) & (lat > LAT0 - 1) & (lat < LAT1 + 0.6)
    ty = np.clip(((90 - lat) * 2).astype(int), 0, rw.TXH - 1); tx = np.clip(((lon + 180) * 2).astype(int), 0, rw.TXW - 1)
    land = rw.LAND[ty, tx] & ok
    # 미국 밖(캐나다·멕시코) 어둡게
    mex_lat = np.interp(lon, [p[0] for p in MEX], [p[1] for p in MEX], left=32.5, right=25.9)
    us = land & (lat < 49.0 + (lon > -95) * (lon < -67) * (3.0 - 0.0)) & (lat > mex_lat)
    us &= ~((lon > -95) & (lat > 48.9) & (lon < -89)) | (lat < 49)
    img[land] = c('3a4a3a')
    img[us] = c('6a7a52')
    img[us & ((XX + YY) % 7 == 0)] = c('7a8a5e')
    outline_out(img, land, c('aac0d8'))
    # 49도 국경 점선
    for lo in np.arange(-123, -95, 0.5):
        x, y = mxy(49.0, lo)
        if int(lo * 2) % 2 == 0: put(img, x, y, c('c8d0b0'))
    for (la, lo, rlo, rla) in LAKES:
        x, y = mxy(la, lo)
        ellipse(img, x, y, rlo * KX * SC, rla * SC, c('142a54'))

def s3(ctx):
    img, u, t = ctx.img, ctx.u, ctx.t
    us_map(img, t)
    yx, yy = mxy(*YS)
    km_px = SC / 111.0
    rings = [(NEAR_KM, c('3a3634'), 0.92), (1400.0, c('6a645c'), 0.75), (2900.0, c('a8a298'), 0.42)]
    grow = ease(u / 3.6)
    for (rk, col, a) in reversed(rings):
        R = rk * km_px * min(1, grow * 2900 / rk if rk < 2900 else grow)
        R = rk * km_px * ease(u / (0.8 + 2.8 * rk / 2900))
        if R < 1: continue
        D = np.hypot(XX + 0.5 - yx, YY + 0.5 - yy)
        wob = 1 + 0.03 * np.sin(np.arctan2(YY - yy, XX - yx) * 7 + t * 2)
        m = (D < R * wob) & (YY >= 82)
        img[m] = img[m] * (1 - a) + col * a
        e = m & (D > R * wob - 1.2)
        img[e] = mix(col, c('ffffff'), 0.3)
    # 떠다니는 재 입자(퍼짐)
    r = np.random.default_rng(2)
    for k in range(90):
        ang = r.random() * 6.28; sp = 20 + r.random() * 70
        d = ((t * 0.5 + r.random()) % 1) * sp * (0.4 + grow)
        py_ = yy + d * math.sin(ang) * 0.9
        if py_ >= 82: put(img, yx + d * math.cos(ang), py_, c('d8d0c4') if k % 2 else c('8a8478'))
    # 옐로스톤 점
    pr = 2 + math.sin(t * 8)
    fdisc(img, yx, yy, 3 + pr * 0.5, c('ff5a2a')); fdisc(img, yx, yy, 1.5, c('fff0a0'))
    for (nm, la, lo) in CITIES:
        x, y = mxy(la, lo); put(img, x, y, c('ffffff')); put(img, x + 1, y, c('ffffff'))
    L = ctx.L
    ctx.text(ctx.TX['l_ys'], (yy - 14) * 1.5, (255, 216, 90), center=False, x=(yx - 4) * 1.5)
    if u > 1.4: ctx.text(ctx.TX['r1'], (yy + 4) * 1.5, (255, 255, 255), center=False, x=(yx - 20) * 1.5)
    if u > 2.6: ctx.text(ctx.TX['r2'], (yy + 26) * 1.5, (255, 255, 255), center=False, x=(yx + 26) * 1.5)
    if u > 3.6: ctx.text(ctx.TX['r3'], (mxy(40.7, -74)[1] - 12) * 1.5, (255, 255, 255), center=False, x=(mxy(40.7, -74)[0] - 26) * 1.5)

# ---------- 장면 4: 기후 식음 → 1/730,000 점판 ----------
def s4(ctx):
    img, u, t = ctx.img, ctx.u, ctx.t
    vgrad(img, smooth_cols([c('060818'), c('0c1030'), c('121644')], 10), 0, H)
    stars(img, t, 60, seed=44)
    if u < 3.0:
        haze = ease(u / 2.2)
        globe(img, 78, 132, 40, -100 + t * 18, t=t)
        D = np.hypot(XX + 0.5 - 78, YY + 0.5 - 132)
        ang = np.arctan2(YY - 132, XX - 78)
        m = (D < 40 + 3) & (D < (6 + 40 * haze) * (1 + 0.08 * np.sin(ang * 6 + t * 3)))
        dd = np.hypot(XX + 0.5 - (78 - 18), YY + 0.5 - (132 - 16))   # 옐로스톤 쪽에서 퍼짐
        m = (D < 41) & (dd < 8 + 70 * haze)
        img[m] = img[m] * 0.55 + c('b8b0a0') * 0.45
        img[(D < 41.5) & (D > 40.5) & (dd < 8 + 70 * haze)] = c('d8d0c4')
        thermometer(img, 150, 100, 46, 0.7 - 0.35 * haze, c('4ab0ff'), t)
        ctx.text(ctx.TX['l_cool'], 126, (127, 200, 255), center=False, x=150 * 1.5 - text_w(ctx.TX['l_cool']) / 2)
        if u > 2.75: flash(img, (u - 2.75) / 0.25 * 0.5, c('0c1030'))
    else:
        uu = u - 3.0
        if uu < 0.25: flash(img, 0.5 * (1 - uu / 0.25), c('0c1030'))
        cols_n, rows_n = 35, 21          # 735칸 중 730칸 = 73만 년(1칸 = 1,000년)
        hot = 517
        hx0 = (hot % cols_n) * 4 + 1.5; hy0 = (hot // cols_n) * 3.0 + 1.0
        zz = 1.0 + 0.08 * ease((uu - 1.6) / 2.4)            # 천천히 빨간 점 쪽으로 다가감
        GX0, GY0 = 20, 96
        def P(gx, gy):
            return 90 + (GX0 + gx - 90) * zz, 128 + (GY0 + gy - 128) * zz
        nfill = int(730 * ease(uu / 2.0))
        sweep = (t * 9.0) % (rows_n + 8) - 4              # 위에서 아래로 계속 훑는 빛 줄
        for i in range(730):
            gx = (i % cols_n) * 4; gy = (i // cols_n) * 3.0
            if i >= nfill: continue
            x0, y0 = P(gx, gy); x1, y1 = P(gx + 3, gy + 2)
            row = i // cols_n
            dd = abs(row - sweep)
            col = c('4a5aa8') if row % 2 else c('42519a')
            if dd < 2.5: col = mix(col, c('9ab0ff'), 0.55 * (1 - dd / 2.5))
            tw = math.sin(t * 3.1 + i * 0.77)
            if tw > 0.93: col = mix(col, c('c8d4ff'), 0.6)
            if i == hot:
                b = 0.5 + 0.5 * math.sin(t * 8)
                col = mix(c('ff8a2a'), c('ffd85a'), b)
            rect(img, x0, y0, x1, y1, col)
        if nfill > hot:
            hx, hy = P(hx0, hy0)
            rr = 5 + 2 * math.sin(t * 6)
            for q in range(24):
                a = q / 24 * 6.28 + t
                put(img, hx + rr * math.cos(a), hy + rr * math.sin(a), c('ffd85a'))
            for k in range(3):                         # 퍼지는 고리
                ph = (t * 0.8 + k / 3) % 1
                r2 = 4 + ph * 16
                for q in range(36):
                    a = q / 36 * 6.28
                    if q % 2 == 0: put(img, hx + r2 * math.cos(a), hy + r2 * math.sin(a), mix(c('ff8a2a'), c('121644'), ph))
        motes(img, t, 30, 0, 84, W, 180, c('6a74b8'), vx=5, vy=-4, seed=45)
        ctx.text(ctx.TX['l_dot'], 120, (190, 196, 230))
        if uu > 1.6: ctx.text(ctx.TX['l_odds'], 248, (255, 138, 42))

SCENES = [(4.0, 10.0, s1), (10.0, 16.0, s2), (16.0, 22.0, s3), (22.0, 29.0, s4)]

META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'series': 'What If', 'ep': N,
        'title': f'What if Yellowstone erupted today? {LC_MI3:.0f} cubic miles of rock',
        'hook': f"Yellowstone's last super-eruption, about {LC_AGE:,} years ago, left about {LC_MI3:.0f} cubic miles (1,000 km³) of rock.",
        'body': [f'[Size] Its caldera is about {CAL_MI[0]:.0f} x {CAL_MI[1]:.0f} miles. The magma below is mostly solid crystal mush, not a lake of lava.',
                 f'[Compared] Mount St. Helens (1980) made about 0.3 cubic miles of ash; Yellowstone\'s Huckleberry Ridge eruption left about {HR_MI3:.0f} cubic miles.',
                 "[Ash] A USGS model shows a bull's-eye: up to 3+ feet near the park, inches in the Midwest, fractions of an inch on the coasts. Climate could cool for years to decades.",
                 f'[Odds] USGS puts it at about 1 in {ODDS:,} per year, and Yellowstone is not "overdue".',
                 'Simplified for a short video; visuals made with code for explanation.'],
        'extra_tags': ['what if yellowstone erupted', 'yellowstone supervolcano', 'yellowstone', 'supervolcano', 'yellowstone eruption',
                       'volcano', 'caldera', 'usgs', 'geology', 'what if'],
        'sources': ['USGS Yellowstone Volcano Observatory: Summary of Yellowstone eruption history (usgs.gov)',
                    'USGS: Questions about supervolcanoes (usgs.gov/volcanoes/yellowstone/questions-about-supervolcanoes)',
                    'USGS FAQ: Is Yellowstone overdue for an eruption? (usgs.gov/faqs)',
                    'USGS: Modeling ash distribution from a Yellowstone supereruption, 2014 (Mastin et al., G-cubed)',
                    'USGS FAQ: How do giant Yellowstone eruptions compare with other large eruptions? (Mount St. Helens ash volume)'],
        'next': 'What If #34: You dove to the deepest ocean point', 'bonus': 'USGS says the most likely Yellowstone hazards in the coming centuries are steam explosions and earthquakes, not a super-eruption.', 'question': 'Did you know it was mostly solid?'},
 'ko': {'channel': 'whatif_ko', 'series': '만약에', 'ep': N,
        'title': f'옐로스톤 화산이 오늘 터지면? 분출량 {LC_KM3:,.0f}km³',
        'hook': f'옐로스톤의 마지막 초대형 분화는 약 {LC_AGE // 10000}만 1천 년 전, 약 {LC_KM3:,.0f}km³의 암석을 쏟아냈어요.',
        'body': [f'[크기] 칼데라는 약 {CAL_KM[0]:.0f}×{CAL_KM[1]:.0f}km. 아래 마그마는 용암 호수가 아니라 대부분 굳은 결정 덩어리예요.',
                 f'[비교] 1980년 세인트헬렌스 화산재는 약 1.3km³, 옐로스톤 허클베리 리지 분화는 약 {HR_KM3:,.0f}km³.',
                 '[화산재] USGS 모델로는 과녁 모양: 가까운 곳 1m 넘게, 중서부 수 cm, 동부 해안 수 mm. 기후는 몇 년~수십 년 식을 수 있어요.',
                 f'[확률] USGS 추정 1년에 약 73만분의 1. "곧 터질 때가 됐다"는 말은 사실이 아니에요.',
                 '짧은 영상을 위해 단순화했어요. 그림은 설명용으로 코드로 만들었어요.'],
        'extra_tags': ['옐로스톤', '옐로스톤 화산', '슈퍼화산', '화산 폭발', '칼데라', '지구과학', '만약에'],
        'sources': ['USGS 옐로스톤 화산 관측소: 분화 역사 요약', 'USGS: 슈퍼화산 질문과 답', 'USGS 2014 옐로스톤 화산재 분포 모델'],
        'next': '만약에 #34 가장 깊은 바다에 내려가면?', 'bonus': 'USGS는 앞으로 수백 년 동안 가장 가능성 큰 위험을 초대형 분화가 아니라 수증기 폭발과 지진으로 봐요.', 'question': '마그마가 대부분 고체인 거 알았나요?'},
}
