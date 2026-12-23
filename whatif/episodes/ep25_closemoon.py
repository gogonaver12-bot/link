"""만약에 #25 — 달이 2배 가까우면? / What if the Moon were twice as close?"""
import math, numpy as np
from whatif_core import *
from kit2430 import *

N = 25
D0 = 384400.0; D1 = D0 / 2                         # 평균 거리 km
R_MOON = 1737.4
ANG0 = math.degrees(2 * math.atan(R_MOON / D0))    # 0.518°
ANG1 = math.degrees(2 * math.atan(R_MOON / D1))    # 1.036°
TIDE_X = (D0 / D1) ** 3                            # 조석력 ∝ 1/r³ → 8
SUN_RATIO = 0.46                                   # 태양 조석력 / 지금 달 조석력(NOAA)
SPRING_X = (TIDE_X + SUN_RATIO) / (1 + SUN_RATIO)  # 사리 조석(평형 조석 이론) 약 5.8배
AREA_X = (ANG1 / ANG0) ** 2                        # 약 4배(넓이·보름달 밝기)
SID0 = 27.3217
SID1 = SID0 * (D1 / D0) ** 1.5                     # 케플러 제3법칙 9.66일
SYN1 = 1 / (1 / SID1 - 1 / 365.256)                # 삭망월 9.92일
SYN0 = 1 / (1 / SID0 - 1 / 365.256)                # 지금 29.53일
FACTS = {'moon_km_now': D0, 'moon_km_new': D1, 'moon_mi_new': D1 * MPH, 'ang_deg_now': ANG0, 'ang_deg_new': ANG1,
         'tidal_x': TIDE_X, 'spring_tide_x': SPRING_X, 'area_x': AREA_X, 'sidereal_days_new': SID1, 'synodic_days_new': SYN1, 'synodic_days_now': SYN0}
CHECKS = [f'Half of 384,400 km = {D1:,.0f} km = {D1 * MPH:,.0f} miles',
          f'Angular size 2*atan(1737.4/384400) = {ANG0:.3f} deg -> at half distance {ANG1:.3f} deg (2x wider, {AREA_X:.2f}x area)',
          f'Tidal force ~ M/r^3 -> (2)^3 = {TIDE_X:.0f}x',
          f'Equilibrium spring tide: (8 + 0.46)/(1 + 0.46) = {SPRING_X:.2f}x today (Sun tide = 0.46 of Moon tide, NOAA)',
          f'Kepler: 27.32 d * 0.5^1.5 = {SID1:.2f} d sidereal; synodic 1/(1/{SID1:.2f} - 1/365.256) = {SYN1:.2f} d (now {SYN0:.2f} d)']

TX = {
 'en': dict(h1='What if the Moon', h2='was 2x closer?', b1='It would look 2x wider', b2='with 8x the tidal pull on Earth', next='No seasons?',
            s1a='2x wider', s1b='4x the area: full moons', s1c='about 4x brighter', s1l='NOW', s1r='2x CLOSER',
            s2a='8x tidal pull', s2b='Tidal pull grows with 1/distance³', s2c='2 × 2 × 2 = 8', s2d='{d}',
            s3a='Tides ~6x higher', s3b="With the Sun's pull added,", s3c='spring tides could be ~6x bigger', s3l='TODAY', s3r='2x CLOSER',
            s4a='A 10-day month', s4b=f'One orbit in {SID1:.1f} days', s4c='Full moon about every 10 days', s4d='Day {d}'),
 'ko': dict(h1='달이 지금보다', h2='2배 가까우면?', b1='달이 2배 크게 보이고', b2='조석력은 8배가 돼요', next='계절이 없으면?',
            s1a='2배 크게', s1b='넓이 4배: 보름달이', s1c='약 4배 밝아져요', s1l='지금', s1r='2배 가까이',
            s2a='조석력 8배', s2b='조석력은 거리의 세제곱에 반비례', s2c='2 × 2 × 2 = 8', s2d='{d}',
            s3a='밀물 약 6배', s3b='태양이 당기는 힘까지 더하면', s3c='사리 때 밀물·썰물이 약 6배', s3l='지금', s3r='2배 가까이',
            s4a='한 달이 10일', s4b=f'한 바퀴 도는 데 {SID1:.1f}일', s4c='보름달이 약 10일마다', s4d='{d}일째'),
}

SEA = ramp('04102a', '082048', '0e3266', '1a4a8a')
def night_sky(img, t, horizon=236):
    vgrad(img, smooth_cols([c('02030f'), c('070b26'), c('121c44')], 14), 0, horizon)
    stars(img, t, 80, seed=5, ymax=horizon)

def sea(img, t, horizon, mx, mr, glow=1.0):
    vgrad(img, smooth_cols([SEA[2], SEA[1], SEA[0]], 8), horizon, H)
    rect(img, 0, horizon, W, horizon + 1, SEA[3])
    r = np.random.default_rng(3)
    for k in range(60):  # 물결(움직임)
        x = (r.random() * W + t * 5 * (1 + k % 3)) % W; y = horizon + 3 + r.random() * (H - horizon - 3)
        line(img, x, y, x + 3 + k % 3, y, SEA[3])
    # 달빛 기둥: 가로 물결 줄(달 크기만큼 넓어짐)
    for i, y in enumerate(range(horizon + 2, H, 4)):
        d = (y - horizon) / (H - horizon)
        hw = mr * (0.5 + d * 1.2) * glow
        rr = np.random.default_rng(i)
        for j in range(3):
            off = math.sin(t * 2.5 + i * 1.3 + j * 2) * hw * 0.6 + (j - 1) * hw * 0.5
            L = hw * (0.25 + 0.2 * rr.random())
            line(img, mx + off - L, y, mx + off + L, y, c('d8d0a0') if j == 1 else c('8a8a80'))

def big_moon(img, cx, cy, R, t):
    glow_disc(img, cx, cy, R * 1.9, c('8a90b8'), 0.35)
    moon(img, cx, cy, R, seed=4)
    ring(img, cx, cy, R + 1, OUT)

def hook_art(ctx):
    img, th = ctx.img, ctx.th
    night_sky(img, th, 236)
    R = 26 + 0.6 * math.sin(th * math.pi)
    big_moon(img, 90, 170 + 2 * math.sin(th * math.pi / 2), R, th)
    sea(img, th, 236, 90, R)
    # 등대 실루엣
    poly(img, [(150, 236), (162, 236), (159, 196), (153, 196)], c('0a0c18'))
    rect(img, 151, 190, 162, 197, c('0a0c18'))
    if math.sin(th * math.pi) > 0: rect(img, 153, 191, 160, 195, c('ffe080'))

def cta_art(ctx):
    img, th = ctx.img, ctx.th
    stars(img, th, 90, seed=8)
    sun(img, 40, 160, 14, th)
    globe(img, 116, 210, 40 * (1 + 0.03 * ctx.kp), 40 + th * 30, t=th)
    a = math.radians(23.4 * (1 - min(1, max(0, th) / 2.0)))
    for s in (-1, 1):
        for k in range(42, 58): put(img, 116 + s * k * math.sin(a), 210 - s * k * math.cos(a), c('ff5a5a'))

def s1(ctx):
    img, u = ctx.img, ctx.u
    g = ease((u - 0.5) / 2.5)
    R = 13 + 13 * g
    night_sky(img, ctx.t, 236)
    mx, my = 90, 168
    big_moon(img, mx, my, R, ctx.t)
    # 지금 크기 점선 원(비교)
    if g > 0.05:
        for k in range(0, 360, 12):
            a = math.radians(k + ctx.t * 20); put(img, mx + 14 * math.cos(a), my + 14 * math.sin(a), c('ffd85a'))
    sea(img, ctx.t, 236, mx, R)
    ctx.text(ctx.TX['s1a'], 40, GOLD, 2)
    ang = ANG0 + (ANG1 - ANG0) * g
    ctx.text(f'{ang:.2f}°', 92, CYAN)
    if u > 3.0: ctx.text(ctx.TX['s1b'], 384); ctx.text(ctx.TX['s1c'], 404, GOLD)

def tidal_globe(img, cx, cy, R, rot, t, bulge, ang):
    """지구 + 달 쪽으로 부푼 바다(과장)."""
    ca, sa = math.cos(ang), math.sin(ang)
    X = XX + 0.5 - cx; Y = YY + 0.5 - cy
    xr = X * ca + Y * sa; yr = -X * sa + Y * ca
    m = (xr / (R * (1 + bulge))) ** 2 + (yr / (R * (1 - bulge * 0.3))) ** 2 <= 1
    img[m] = c('2a78c8'); edge_of(img, m, c('8ad0ff'))
    k = ((xr / (R * (1 + bulge))) ** 2 + (yr / (R * (1 - bulge * 0.3))) ** 2)
    img[m & (k > 0.9)] = c('6ab4ec')
    globe(img, cx, cy, R, rot, t=t, clouds=False)

def s2(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t)
    cx, cy = 62, 176
    g = ease((u - 0.3) / 2.0)
    d = 104 - 52 * g                                # 화면 거리(비율 그대로 반)
    a = 0.4 * math.sin(ctx.t * 0.6)
    mx, my = cx + d * math.cos(a), cy + d * math.sin(a)
    # 지금 궤도·새 궤도
    ring(img, cx, cy, 104, c('2a3a6a'), 3); ring(img, cx, cy, 52, c('3a5a9a') if g > 0.5 else c('1a2a4a'), 3)
    bul = 0.08 + 0.42 * ease((u - 0.6) / 2.0)
    tidal_globe(img, cx, cy, 24, 30 + ctx.t * 30, ctx.t, bul, a)
    moon(img, mx, my, 7, seed=2)
    # 거리 화살표
    line(img, cx + 26 * math.cos(a), cy + 26 * math.sin(a), mx - 8 * math.cos(a), my - 8 * math.sin(a), c('ffd85a'))
    dist = D0 - (D0 - D1) * g
    # 1배 → 8배 막대
    bx, by = 150, 236
    hh = 10 + 60 * ease((u - 0.6) / 2.0)
    rect(img, bx - 8, by - 10, bx - 2, by, c('6a7ab0')); rect(img, bx + 2, by - hh, bx + 10, by, c('ffd85a'))
    rect(img, bx + 2, by - hh, bx + 4, by, c('fff0a0'))
    outline_out(img, (XX >= bx + 2) & (XX < bx + 10) & (YY >= by - hh) & (YY < by), OUT)
    ctx.text(f'{1 + 7 * ease((u - 0.6) / 2.0):.0f}x', (by - hh - 12) * 1.5, GOLD, center=False, x=(bx + 0) * 1.5)
    ctx.text('1x', (by + 2) * 1.5, (150, 160, 230), center=False, x=(bx - 10) * 1.5)
    ctx.text(ctx.TX['s2a'], 40, GOLD, 2)
    ctx.text(ctx.dist(dist), 92, CYAN)
    # 1/r³ 막대 3개가 차례로 곱해짐
    if u > 2.0:
        ctx.text(ctx.TX['s2b'], 384)
        if u > 2.6: ctx.text(ctx.TX['s2c'], 406, GOLD, 1)

def beach(img, t, x0, x1, top, bot, lvl, sea_col=OCEAN):
    rect(img, x0, top, x1, bot, c('0a1838'))
    # 모래 경사 + 작은 집
    def sand_y(x): return bot - 10 - (x - x0) * (bot - top - 40) / (x1 - x0)
    for x in range(x0, x1):
        sand = sand_y(x)
        rect(img, x, sand, x + 1, bot, c('c8a868') if (x // 3) % 4 else c('b09050'))
        rect(img, x, sand, x + 1, sand + 1, c('e8d090'))
    hx = x1 - 20; hy = int(sand_y(hx + 6)) + 1
    rect(img, hx, hy - 8, hx + 12, hy, c('e8e0d0')); poly(img, [(hx - 2, hy - 8), (hx + 6, hy - 15), (hx + 14, hy - 8)], c('c84a3a'))
    rect(img, hx + 4, hy - 5, hx + 7, hy, c('6a4a2a'))
    for k in range(3): rect(img, hx + 1 + k * 4, hy, hx + 2 + k * 4, hy + 6, c('6a4a2a'))
    # 바닷물(왼쪽에서 경사를 따라 올라옴)
    wy = bot - 10 - lvl
    for x in range(x0, x1):
        sand = sand_y(x)
        top_w = wy + math.sin(x * 0.5 + t * 4) * 0.8
        if top_w < sand:
            rect(img, x, top_w, x + 1, sand, sea_col[2])
            rect(img, x, top_w + 3, x + 1, sand, sea_col[1])
            put(img, x, top_w, c('e8f6ff'))
    edge_of(img, (XX >= x0) & (XX < x1) & (YY >= top) & (YY < bot), OUT)

def s3(ctx):
    img, u = ctx.img, ctx.u
    vgrad(img, [c('060a20'), c('0a1230'), c('0e1838')], 0, H)
    stars(img, ctx.t, 50, seed=7)
    ph = math.sin(ctx.t * 2.2)
    g = ease((u - 0.6) / 1.5)
    amp0 = 7.0; amp1 = amp0 * (1 + (SPRING_X - 1) * g)
    beach(img, ctx.t, 8, 88, 110, 230, 45 + amp0 * ph)
    beach(img, ctx.t, 92, 172, 110, 230, 45 + amp1 * ph)
    for (x0, a) in ((8, amp0), (92, amp1)):   # 썰물·밀물 눈금
        for x in range(x0 + 2, x0 + 30, 3):
            put(img, x, 220 - 45 - a, c("ffd85a")); put(img, x, 220 - 45 + a, c("ffd85a"))
    moon(img, 22, 124, 4, seed=1); moon(img, 108, 126, 8, seed=1)
    ctx.text(ctx.TX['s3a'], 40, GOLD, 2)
    ctx.text(ctx.TX['s3l'], 226 * 1.5, WHITE, center=False, x=14 * 1.5)
    ctx.text(ctx.TX['s3r'], 226 * 1.5, ORANGE, center=False, x=96 * 1.5)
    if u > 1.6: ctx.text(ctx.TX['s3b'], 384); ctx.text(ctx.TX['s3c'], 404, CYAN)

def phase_moon(img, cx, cy, R, ph):
    """ph 0=삭, 0.5=보름. 밝은 부분만 칠함."""
    moon(img, cx, cy, R, seed=6)
    X = (XX + 0.5 - cx) / R; Y = (YY + 0.5 - cy) / R
    m = X * X + Y * Y <= 1
    k = math.cos(ph * 2 * math.pi)          # 1 삭, -1 보름
    xs = np.sqrt(np.clip(1 - Y * Y, 0, 1))
    if ph < 0.5: dark = X < k * xs * (1 if True else 1) * 1.0
    else: dark = X > -k * xs
    if ph < 0.5: dark = X < (k * xs)
    img[m & dark] = img[m & dark] * 0.18 + c('0a0c20') * 0.82
    ring(img, cx, cy, R + 1, c('2a2a44'))

def s4(ctx):
    img, u = ctx.img, ctx.u
    night_sky(img, ctx.t, H)
    days = u * 3.3                                   # 6초에 약 20일(2바퀴)
    ph = (days / SYN1) % 1
    phase_moon(img, 90, 150, 30, ph)
    # 아래 달력: 10칸 = 한 달
    for i in range(10):
        x = 10 + i * 16.2; y = 214
        cur = int(days) % 10 == i
        rect(img, x, y, x + 14, y + 14, c('1a1e3a') if not cur else c('5a4a1a'))
        outline_out(img, (XX >= x) & (XX < x + 14) & (YY >= y) & (YY < y + 14), c('ffd85a') if cur else c('3a3e6a'))
        p2 = ((i + 0.5) / SYN1) % 1
        mx0, my0 = x + 7, y + 7
        mm = ell_mask(mx0, my0, 5, 5)
        img[mm] = c('2e2e44')
        X = (XX + 0.5 - mx0) / 5; Y = (YY + 0.5 - my0) / 5
        xs = np.sqrt(np.clip(1 - Y * Y, 0, 1))
        kk = math.cos(p2 * 2 * math.pi)
        lit = (X > kk * xs) if p2 < 0.5 else (X < -kk * xs)
        img[mm & lit] = c('e8e6ea')
    ctx.text(ctx.TX['s4a'], 40, GOLD, 2)
    ctx.text(ctx.tx('s4d', d=int(days) % 10 + 1), 92, CYAN)
    ctx.text(ctx.TX['s4b'], 384); ctx.text(ctx.TX['s4c'], 404, GOLD)

SCENES = [(4, 10, s1), (10, 16, s2), (16, 22, s3), (22, 29, s4)]
SFX = [(4.5, 'rise', 1.0), (8.0, 'ding', 0.6), (10.0, 'whoosh', 0.8), (12.0, 'boom', 0.6), (16.0, 'splash', 1.0), (18.0, 'splash', 0.7), (22.0, 'ding', 0.7),
       (24.0, 'tick', 0.8), (26.0, 'tick', 0.8)]

SRC_EN = ['NASA Moon fact sheet: mean distance 384,400 km, radius 1,737.4 km; angular size 0.52° -> 1.04° at half distance',
          'NOAA tides tutorial: tidal force varies with 1/distance³, and the Sun’s is about half the Moon’s (0.46 by calculation from masses and distances)',
          'Kepler’s third law: period ∝ distance^1.5 -> 27.3 days × 0.354 = 9.7 days']
SRC_KO = ['NASA 달 자료: 평균 거리 384,400km, 반지름 1,737.4km, 겉보기 지름 0.52° → 반 거리에서 1.04°',
          'NOAA 조석 교재: 조석력은 거리의 세제곱에 반비례, 태양 조석력은 달의 약 절반(질량·거리로 계산하면 0.46)',
          '케플러 제3법칙: 주기 ∝ 거리^1.5 → 27.3일 × 0.354 = 9.7일']
META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'title': 'What if the Moon were 2x closer? 8x the tidal pull', 'series': 'What If', 'ep': 25,
        'hook': 'Bring the Moon to half its distance and it looks twice as wide, has 8x the tidal pull on our oceans, and laps Earth about every 10 days.',
        'body': ['At 119,000 miles it would look 2x wider (about 1° across) and full moons would be about 4x brighter.', 'Tidal pull grows with 1/distance³: 2 × 2 × 2 = 8x. With the Sun added, simple tide theory gives spring tides about 6x bigger.',
                 'Kepler’s third law: one orbit in about 9.7 days, so a full moon about every 10 days.', 'Simplified visuals for education. All art and music are made with code.'],
        'next': 'What If #26: What if Earth had no tilt?', 'bonus': 'The real Moon is drifting away by about 1.5 inches a year.', 'question': 'Would you live near the coast?',
        'extra_tags': ['moon closer', 'tides', 'moon'], 'sources': SRC_EN},
 'ko': {'channel': 'whatif_ko', 'title': '달이 2배 가까우면? 조석력 8배', 'series': '만약에', 'ep': 25,
        'hook': '달을 지금 거리의 절반으로 당기면 2배 크게 보이고, 조석력이 8배가 되고, 약 10일마다 지구를 한 바퀴 돌아요.',
        'body': ['약 192,200km 거리면 달이 2배 크게(약 1°) 보이고 보름달은 약 4배 밝아요.', '조석력은 거리의 세제곱에 반비례: 2×2×2 = 8배. 태양까지 더하면 단순 계산으로 사리 때 밀물·썰물이 약 6배.',
                 '케플러 제3법칙으로 한 바퀴 약 9.7일, 보름달이 약 10일마다 떠요.', '이해를 돕기 위해 단순화한 그림입니다. 그림과 음악은 모두 코드로 만들었습니다.'],
        'next': '만약에 #26 지구 자전축이 똑바로 서면?', 'bonus': '실제 달은 해마다 약 3.8cm씩 멀어지고 있어요.', 'question': '바닷가에 살 수 있을까요?',
        'extra_tags': ['달이가까우면', '밀물썰물'], 'sources': SRC_KO},
}
