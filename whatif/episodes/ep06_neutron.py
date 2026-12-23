"""만약에 #6 — 중성자별을 한 스푼 뜨면? / What if you had a teaspoon of neutron star?"""
import math, numpy as np
from whatif_core import *
from wk_lib import *

N = 6
M_SUN = 1.98847e30
NS_MASS = 1.4 * M_SUN
NS_R_M = 12e3                                          # typical radius ~12 km
RHO_AVG = NS_MASS / (4 / 3 * math.pi * NS_R_M ** 3)    # 3.85e17 kg/m^3
RHO = 4e17                                             # rounded typical density used for the spoon
TSP_M3 = 5e-6                                          # 1 teaspoon = 5 mL
TSP_KG = RHO * TSP_M3                                  # 2.0e12 kg
TSP_T = TSP_KG / 1e3                                   # 2.0 billion metric tons
SHORT_TON = 907.18474
TSP_ST = TSP_KG / SHORT_TON                            # 2.2 billion US tons
ESB_ST = 365000                                        # Empire State Building, official: ~365,000 tons (US)
ESB_T = ESB_ST * SHORT_TON / 1e3                       # 331,122 metric tons
N_ESB = TSP_KG / (ESB_ST * SHORT_TON)                  # ~6,040
HUMANS_KG = 8.2e9 * 62                                 # ~8.2 billion people (UN WPP 2024) x 62 kg average adult (Walpole 2012): generous upper estimate
X_HUMANS = TSP_KG / HUMANS_KG                          # ~4x
SPIN_HZ = 716                                          # PSR J1748-2446ad, fastest known pulsar
DIAM_KM = 2 * NS_R_M / 1e3
FACTS = {'rho_avg_1p4Msun_12km': RHO_AVG, 'rho_used': RHO, 'teaspoon_kg': TSP_KG, 'teaspoon_metric_t': TSP_T, 'teaspoon_us_tons': TSP_ST,
         'esb_metric_t': ESB_T, 'n_empire_state': N_ESB, 'x_all_humans': X_HUMANS, 'diameter_km': DIAM_KM, 'diameter_mi': DIAM_KM * MPH}
CHECKS = [f'1.4 solar masses in a 12 km radius ball: {NS_MASS:.3e} kg / {4 / 3 * math.pi * NS_R_M ** 3:.3e} m^3 = {RHO_AVG:.2e} kg/m^3 (typical range ~3.7e17-5.9e17); use 4e17',
          f'Teaspoon 5 mL = 5e-6 m^3 -> 4e17 x 5e-6 = {TSP_KG:.2e} kg = {TSP_T / 1e9:.1f} billion metric tons = {TSP_ST / 1e9:.1f} billion US tons',
          'NASA: one sugar cube of neutron star material would weigh about 1 trillion kg (consistent: a teaspoon is a few sugar cubes)',
          f'Empire State Building ~365,000 US tons (esbnyc.com) = {ESB_T:,.0f} t -> {TSP_KG:.2e} / {ESB_ST * SHORT_TON:.3e} = {N_ESB:,.0f} buildings (~6,000)',
          f'All humans ~8.2e9 x 62 kg (upper estimate; children weigh less, so the real ratio is a bit higher) = {HUMANS_KG:.2e} kg -> teaspoon is {X_HUMANS:.1f}x heavier',
          'Outside a neutron star there is no gravity to hold the matter at nuclear density, so it would expand explosively']

TX = {
 'en': dict(h1='A teaspoon of', h2='neutron star?', b1='It would weigh more than', b2='2 billion tons', next='Everyone jumps?',
            s1a='City-sized star', s1b=f"1.4 Suns of mass, {DIAM_KM * MPH:.0f} miles wide", s1c='The densest matter we can see', s1d=f'Some spin {SPIN_HZ} times a second',
            s1e=f'~{DIAM_KM * MPH:.0f} mi', s2a='One teaspoon', s2b='tons', s2c='About 4x the weight of', s2d='all 8 billion humans',
            s3a='= {n}', s3b='Empire State Buildings', s3c='Each weighs ~365,000 tons', s3d='(1 icon = 100 buildings)',
            s4a='Then... BOOM', s4b="Without the star's gravity", s4c='to squeeze it, it blows apart'),
 'ko': dict(h1='중성자별을', h2='한 스푼 뜨면?', b1='무게가 무려', b2='약 20억 톤', next='다 같이 점프?',
            s1a='도시 크기 별', s1b=f'태양 1.4배 질량이 지름 {DIAM_KM:.0f}km에', s1c='관측되는 가장 빽빽한 물질', s1d=f'1초에 {SPIN_HZ}번 도는 것도 있어요',
            s1e=f'약 {DIAM_KM:.0f}km', s2a='딱 한 스푼', s2b='톤', s2c='전 인류 80억 명 몸무게의', s2d='약 4배',
            s3a='= {n}채', s3b='엠파이어스테이트빌딩', s3c='한 채가 약 33만 톤', s3d='(그림 1개 = 100채)',
            s4a='그런데... 펑!', s4b='별의 엄청난 중력이 없으면', s4c='순식간에 터져 버려요'),
}

NSR = ramp('2a4ab0', '4a8ae8', '8ac8ff', 'd8f0ff', 'ffffff')
STEEL = ramp('4a505e', '7a8090', 'a8aebc', 'd8dce6', 'f4f6fa')

def pulsar(img, cx, cy, R, t, spin=1.6, beam_len=150):
    a = t * spin * 2 * math.pi / 2.0
    # magnetic field loops (dipole)
    for side in (-1, 1):
        for L in (1.6, 2.3, 3.1):
            for k in range(60):
                th = 0.15 + k / 60 * (math.pi - 0.3)
                r = R * L * math.sin(th) ** 2
                if r < R: continue
                x = side * r * math.sin(th); y = -r * math.cos(th)
                ca, sa = math.cos(0.4), math.sin(0.4)
                put(img, cx + x * ca - y * sa, cy + x * sa + y * ca, c('3a5aa8') if (k + int(t * 20)) % 6 else c('8ab4ff'))
    # sweeping beams
    for s in (0, math.pi):
        bx, by = math.cos(a + s), math.sin(a + s) * 0.45
        for k in range(int(R), beam_len):
            w = 1 + k // 40
            for j in range(-w, w + 1):
                x = cx + bx * k - by * j; y = cy + by * k + bx * j
                if 0 <= x < W and 0 <= y < H:
                    f = (0.85 if j == 0 else 0.5) * (1 - k / beam_len)
                    img[int(y), int(x)] = img[int(y), int(x)] * (1 - f) + (c('ffffff') if j == 0 else c('8ad0ff')) * f
    rings_glow(img, cx, cy, R, c('7fc0ff'), n=4, step=max(2, R // 6), strength=0.35)
    ball(img, cx, cy, R * (1 + 0.04 * math.sin(t * 9)), NSR, outline_col=None)
    # hot spots
    for s in (0, math.pi):
        hx, hy = cx + math.cos(a + s) * R * 0.55, cy + math.sin(a + s) * R * 0.25
        if math.cos(a + s) > -0.2: blk(img, hx - 1, hy - 1, max(2, R // 6), c('ffffff'))

def spoon(img, bx, by, scale=1.0, ang=-0.35, blob=0.0, t=0.0):
    hl = 64 * scale
    ca, sa = math.cos(ang), math.sin(ang)
    hx0, hy0 = bx + 22 * scale * ca, by + 22 * scale * sa
    pts = [(hx0 - 3 * scale * sa * -1, hy0 - 3 * scale * ca), (hx0 + hl * ca, hy0 + hl * sa - 3 * scale), (hx0 + hl * ca + 2, hy0 + hl * sa + 3 * scale), (hx0, hy0 + 4 * scale)]
    handle = poly_mask(pts)
    bowl = ellipse_mask(bx, by, 24 * scale, 13 * scale)
    m = handle | bowl
    shade_fill(img, m, STEEL, lx=-0.4, ly=-0.9, cx=bx, cy=by, r=30 * scale)
    inner = ellipse_mask(bx, by - 1 * scale, 19 * scale, 9 * scale)
    img[inner] = STEEL[1]
    hi = ellipse_mask(bx - 8 * scale, by - 4 * scale, 6 * scale, 2 * scale) & inner; img[hi] = STEEL[3]
    outline(img, m, c('000000'))
    if blob > 0:
        p = 1 + 0.08 * math.sin(t * 11)
        rings_glow(img, bx, by - 2 * scale, 6 * scale * blob * p, c('7fd0ff'), n=4, step=3, strength=0.3)
        ball(img, bx, by - 2 * scale, 6 * scale * blob * p, NSR)
    return m

ESB = ["....a....", "....a....", "....a....", "...ABb...", "...ABb...", "..AABbb..", "..AwBwb..", "..AABbb..", ".AAwBwbb.", ".AAABbbb.", ".AwABwbb.", ".AAABbbb.", ".AwABwbb.",
       "AAAABbbbb", "AwAwBwbwb", "AAAABbbbb", "AwAwBwbwb", "AAAABbbbb", "AwAwBwbwb", "AAAABbbbb"]
def esb_icon(img, x, y, col):
    pal = {'a': col * 0.8, 'A': col, 'B': col * 0.85, 'b': col * 0.62, 'w': c('ffe890') * 0.9}
    sprite(img, ESB, pal, x, y, 1)

def hook_art(ctx):
    img, th = ctx.img, ctx.th
    space_bg(img, ctx.t)
    pulsar(img, 128, 118, 10, th, beam_len=120)
    sh = math.sin(th * 30) * 0.6
    spoon(img, 70 + sh, 214, 1.15, -0.32, 1.0, th)

def cta_art(ctx):
    img, th = ctx.img, ctx.th
    space_bg(img, ctx.t)
    cx, cy, R = 90, 210, 50
    globe(img, cx, cy, R, 30 + th * 25, t=ctx.t)
    for k in range(9):
        a = -math.pi / 2 + (k - 4) * 0.28
        hop = abs(math.sin(th * math.pi * 2)) * 5
        x = cx + (R + 1 + hop) * math.cos(a); y = cy + (R + 1 + hop) * math.sin(a)
        person(img, x, y + 1, 1, shirt=[c('e83a3a'), c('3a7ae0'), c('f0c030'), c('40b060')][k % 4])

def s1(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t, 0.8)
    R = 34 * eob(u / 0.5) + 0.01
    pulsar(img, 90, 176, int(R), ctx.t, beam_len=180)
    if u > 1.0:
        a = ease((u - 1.0) / 0.6)
        y = 176 + 46
        line(img, 90 - R * a, y, 90 + R * a, y, c('ffd85a'))
        rect(img, 90 - R * a, y - 3, 90 - R * a + 1, y + 4, c('ffd85a')); rect(img, 90 + R * a - 1, y - 3, 90 + R * a, y + 4, c('ffd85a'))
        if a >= 1: label(ctx, ctx.TX['s1e'], 90, y + 5, GOLD)
    ctx.text(ctx.TX['s1a'], 40, GOLD, 2)
    ctx.text(ctx.TX['s1b'], 84, WHITE)
    if u > 1.5: ctx.text(ctx.TX['s1c'], 376)
    if u > 3.0: ctx.text(ctx.TX['s1d'], 396, CYAN)

def _surface(img, t, y0=288):
    R = 520
    D = np.hypot(XX + 0.5 - 90, YY + 0.5 - (y0 + R))
    m = D < R
    k = np.clip(((R - D) / 7).astype(int), 0, 4)
    img[m] = NSR[4 - k[m]]
    grid = m & ((((XX + int(t * 8)) % 12) == 0) | ((YY % 6) == 0)) & (D < R - 3)
    img[grid] = img[grid] * 0.8
    rings_glow(img, 90, y0 + R, R, c('7fc0ff'), n=3, step=4, strength=0.25)

def s2(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t, 0.5)
    _surface(img, ctx.t)
    # spoon path: dips in (0-1.5s), scoops (1.5-2.2), lifts (2.2-3.2)
    if u < 1.5: bx, by, blob = 120 - 30 * ease(u / 1.5), 150 + 134 * ease(u / 1.5), 0.0
    elif u < 2.2: bx, by, blob = 90 - 6 * math.sin((u - 1.5) / 0.7 * math.pi), 284, ease((u - 1.5) / 0.7)
    else: bx, by, blob = 90, 284 - 96 * eob((u - 2.2) / 1.0), 1.0
    sh = math.sin(ctx.t * 40) * (1.0 if u > 3.0 else 0)
    if 1.5 <= u < 2.4:
        r = np.random.default_rng(int(u * 10))
        for k in range(20): put(img, bx + r.normal(0, 14), 282 - abs(r.normal(0, 8)), c('ffffff'))
    spoon(img, bx + sh, by, 1.25, -0.32, blob, ctx.t)
    tons = TSP_ST if ctx.L == 'en' else TSP_T
    v = round(tons * ease((u - 3.0) / 1.8), -7)
    ctx.text(ctx.TX['s2a'], 40, GOLD, 2)
    if u > 2.8:
        ctx.text(counter_str(v), 84, WHITE if v < tons else RED, 2)
        ctx.text(ctx.TX['s2b'], 124, (200, 200, 230))
    if u > 4.2: ctx.text(ctx.TX['s2c'], 376); ctx.text(ctx.TX['s2d'], 396, CYAN)

def s3(ctx):
    img, u = ctx.img, ctx.u
    vgrad(img, 0, H, c('0a1030'), c('2a3a6a'))
    stars(img, ctx.t, seed=17, n=60, y1=120)
    for k, ph in enumerate((0.0, 2.1)):          # two searchlights sweeping the sky
        a = -math.pi / 2 + 0.6 * math.sin(ctx.t * 1.3 + ph)
        bx = 40 + k * 100
        ca, sa = math.cos(a), math.sin(a)
        L, w = 280, 12
        pts = [(bx, 300), (bx + L * ca - w * sa, 300 + L * sa + w * ca), (bx + L * ca + w * sa, 300 + L * sa - w * ca)]
        m = poly_mask(pts)
        img[m] = img[m] * 0.78 + c('5a6aa8') * 0.22
    cols, rows = 10, 6
    n_show = int(min(60, (u / 4.0) * 60 + 1)) if u > 0.2 else 0
    for i in range(n_show):
        cx = 10 + (i % cols) * 16; cy = 104 + (i // cols) * 24
        pop_k = min(1.0, (u - 0.2 - i * 4.0 / 60) / 0.15)
        col = mix(c('ffd85a'), c('c8ccd8'), pop_k)
        bob = round(1.2 * math.sin(ctx.t * 7 - i * 0.45)) if u > 4.0 else 0
        esb_icon(img, cx + 1, cy + (1 - pop_k) * 4 + bob, col)
        if (i + int(ctx.t * 4)) % 13 == 0: put(img, cx + 5, cy + 1, c('ff4040'))
    nn = int(round(N_ESB * min(1.0, u / 4.0), -1)) if u < 4.0 else 6000
    if ctx.L == 'ko': ns = '약 6천' if u >= 4.0 else fmt(nn)
    else: ns = '~6,000' if u >= 4.0 else fmt(nn)
    ctx.text(ctx.tx('s3a', n=ns), 40, GOLD, 2)
    ctx.text(ctx.TX['s3b'], 84, WHITE)
    if u > 1.5: ctx.text(ctx.TX['s3c'], 376)
    if u > 1.5: ctx.text(ctx.TX['s3d'], 396, CYAN)

def s4(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t, 0.5)
    T = 2.0                                  # explosion on the beat at 24.0 s
    if u < T:
        sh = math.sin(ctx.t * 60) * (u / T) * 2
        spoon(img, 76 + sh, 196, 1.3, -0.3, 1.0 + 0.25 * (u / T) ** 3, ctx.t)
        for k in range(int(u / T * 14)):
            a = k * 2.4 + ctx.t * 3
            line(img, 76 + 4 * math.cos(a), 193 + 3 * math.sin(a), 76 + (9 + u * 3) * math.cos(a), 193 + (6 + u * 2) * math.sin(a), c('ffffff'))
    else:
        a = u - T
        spoon(img, 76 + math.sin(ctx.t * 30) * max(0, 1 - a) * 3, 196 + a * 14, 1.3, -0.3 - a * 0.25, 0.0, ctx.t)
        r = np.random.default_rng(66)
        for k in range(260):
            ang = r.random() * 6.28; sp = 30 + r.random() * 120
            d = sp * a * (1 - 0.06 * a)
            x, y = 76 + d * math.cos(ang), 193 + d * math.sin(ang)
            col = [c('ffffff'), c('d8f0ff'), c('8ac8ff'), c('4a8ae8'), c('2a4ab0')][min(4, int(a * 1.2 + (k % 3) * 0.5))]
            blk(img, x, y, 2 if k % 4 == 0 else 1, col)
        ring = 20 + a * 70
        circle(img, 76, 193, ring, c('ffffff') if a < 1.5 else c('7fc0ff'), dash=0)
        circle(img, 76, 193, ring * 0.8, c('8ac8ff'), dash=3, ph=a)
        if a < 0.35: flash(img, (0.35 - a) / 0.35 * 0.95)
        shake(ctx, max(0, 3 * (1 - a)))
    ctx.text(ctx.TX['s4a'], 40, GOLD if u < T else RED, 2)
    if u > 2.4: ctx.text(ctx.TX['s4b'], 376); ctx.text(ctx.TX['s4c'], 396, CYAN)

SCENES = [(4, 10, s1), (10, 16, s2), (16, 22, s3), (22, 29, s4)]
SFX = [(4.0, 'zap', 0.9), (4.0, 'whoosh', 0.6), (10.0, 'whoosh', 0.8), (11.5, 'rumble', 0.7), (13.0, 'rise', 0.9), (14.8, 'ding', 0.7),
       (16.2, 'tick', 0.6), (17.2, 'tick', 0.6), (18.2, 'tick', 0.6), (19.2, 'tick', 0.6), (20.0, 'ding', 0.7), (22.0, 'rise', 1.0), (24.0, 'boom', 1.0)]

SRC_EN = ['NASA, "Neutron Stars Are Weird!": a sugar cube of neutron star matter would weigh about 1 trillion kg; up to 2 solar masses in a city-size ball',
          f'Typical neutron star: ~1.4 solar masses, ~12 km radius -> ~4e17 kg/m^3; 5 mL x 4e17 = 2e12 kg (2.2 billion US tons)',
          'Empire State Building weighs approximately 365,000 tons (esbnyc.com); fastest known pulsar PSR J1748-2446ad spins 43,000 times a minute = 716 per second (NASA)', 'Humans: ~8.2 billion (UN WPP 2024) x 62 kg average adult (Walpole et al. 2012)']
SRC_KO = ['NASA "중성자별은 이상해": 각설탕 한 개 분량이 약 1조 kg, 태양 2배 질량까지 도시만 한 공에',
          '일반적인 중성자별: 태양의 약 1.4배 질량, 반지름 약 12km → 약 4×10¹⁷ kg/m³, 5mL × 4×10¹⁷ = 2×10¹² kg(20억 톤)',
          '엠파이어스테이트빌딩 약 36만 5천 미국톤(약 33만 톤, esbnyc.com), 가장 빠른 펄서 PSR J1748-2446ad 1분에 4만 3천 번 = 1초에 716번(NASA)', '인류: 약 82억 명(UN 2024) × 성인 평균 62kg(Walpole 외 2012)']
META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'title': 'What if you had a teaspoon of neutron star? 2 billion tons', 'series': 'What If', 'ep': 6,
        'hook': 'One teaspoon of neutron star would weigh over 2 billion tons, about as much as 6,000 Empire State Buildings.',
        'body': ['A neutron star packs about 1.4 Suns of mass into a ball only ~15 miles wide.',
                 'One teaspoon (5 mL) weighs about 2.2 billion tons, roughly 4x the weight of every human on Earth.',
                 "But it can't stay that way: without the star's gravity squeezing it, it would blow apart instantly.",
                 'Simplified visuals for education. All art and music are made with code.'],
        'next': 'What If #7: What if everyone on Earth jumped at once?', 'bonus': 'The fastest known pulsar spins 716 times every second.',
        'question': 'What would you compare it to?', 'extra_tags': ['neutron star', 'teaspoon of neutron star', 'pulsar'], 'sources': SRC_EN},
 'ko': {'channel': 'whatif_ko', 'title': '중성자별을 한 스푼 뜨면? 무게 20억 톤', 'series': '만약에', 'ep': 6,
        'hook': '중성자별을 한 스푼만 떠도 무게가 약 20억 톤, 엠파이어스테이트빌딩 약 6천 채만큼이에요.',
        'body': ['중성자별은 태양의 약 1.4배 질량을 지름 약 24km 공에 꽉 눌러 담은 별이에요.',
                 '한 스푼(5mL)이 약 20억 톤, 전 인류 몸무게를 다 합친 것의 약 4배예요.',
                 '하지만 별의 엄청난 중력이 눌러 주지 않으면 순식간에 터져 버려요.',
                 '이해를 돕기 위해 단순화한 그림입니다. 그림과 음악은 모두 코드로 만들었습니다.'],
        'next': '만약에 #7 모든 사람이 동시에 점프하면?', 'bonus': '가장 빠른 펄서는 1초에 716번이나 돌아요.',
        'question': '20억 톤, 뭐랑 비교하면 실감 날까요?', 'extra_tags': ['중성자별', '펄서'], 'sources': SRC_KO},
}
