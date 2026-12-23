"""만약에 #8 — 지구가 공전을 멈추면? / What if Earth stopped orbiting the Sun?"""
import math, numpy as np
from whatif_core import *
from wk_lib import *

N = 8
G_N = 6.674e-11
M_SUN = 1.98847e30
GM = G_N * M_SUN
AU = 1.495978707e11
R_SUN = 6.957e8
YEAR_D = 365.256
V_ORB_KMS = 29.78
T_FALL_CENTRE_D = YEAR_D / (4 * math.sqrt(2))                 # 64.57 days (free fall to the centre)
def t_of_x(x):                                                 # radial free fall from rest at 1 AU, x = r / AU
    return math.sqrt(AU ** 3 / (2 * GM)) * (math.sqrt(x * (1 - x)) + math.acos(math.sqrt(x))) / 86400
_XS = np.linspace(1.0, R_SUN / AU, 4000)
_TS = np.array([t_of_x(x) for x in _XS])
T_IMPACT_D = float(_TS[-1])                                    # 64.56 days to the Sun's surface
def x_at(days):
    return float(np.interp(days, _TS, _XS))
def v_at(x):                                                   # km/s
    return math.sqrt(2 * GM * (1 / (x * AU) - 1 / AU)) / 1e3
D_VENUS = t_of_x(0.723); D_MERC = t_of_x(0.387)
V_IMPACT = v_at(R_SUN / AU)                                    # ~616 km/s
MASS_RATIO = 333000
FACTS = {'fall_days_to_centre': T_FALL_CENTRE_D, 'fall_days_to_surface': T_IMPACT_D, 'cross_venus_orbit_day': D_VENUS,
         'cross_mercury_orbit_day': D_MERC, 'impact_kms': V_IMPACT, 'impact_mps': V_IMPACT * MPH, 'impact_kmh': V_IMPACT * 3600}
CHECKS = [f'Free-fall time from 1 AU = orbital period / (4*sqrt(2)) = 365.256 / 5.657 = {T_FALL_CENTRE_D:.2f} days',
          f'Radial fall t(x) = sqrt(a^3/2GM) (sqrt(x(1-x)) + acos(sqrt(x))): reaches the Sun surface (x = 0.00465) at {T_IMPACT_D:.2f} days',
          f'Crosses Venus orbit (0.723 AU) on day {D_VENUS:.1f}, Mercury orbit (0.387 AU) on day {D_MERC:.1f}',
          f'Impact speed sqrt(2GM(1/R_sun - 1/AU)) = {V_IMPACT:.0f} km/s = {V_IMPACT * MPH:.0f} mi/s',
          'Sunlight intensity scales as 1/r^2 and the Sun\'s apparent width as 1/r (pure geometry)',
          'Not claimed: oceans boiling away (evaporating them needs ~3.6e27 J, far more than Earth absorbs in 65 days)']

DAYS_R = int(round(T_IMPACT_D))
TX = {
 'en': dict(h1='What if Earth', h2='stopped orbiting', b1='It would fall into the Sun', b2=f'in about {DAYS_R} days', next='All ice melts?',
            s1a='Full stop!', s1b=f'{V_ORB_KMS * MPH:.1f} mi/s → 0', s1c='Nothing keeps it up anymore', s1d='Day {d}',
            ven='Venus orbit', mer='Mercury orbit', sunl='Sun',
            s2a='Falling...', s2b='Speed: {s}', s2c=f'Crosses Venus orbit: day {D_VENUS:.0f}', s2d=f'Mercury orbit: day {D_MERC:.0f}',
            s3a='Sunlight x{n}', s3b='The Sun looks {w}x wider', s3c='Day {d}',
            s4a=f'Day {DAYS_R}: SPLASH', s4b=f'Hits at {V_IMPACT * MPH:.0f} miles per second', s4c='The Sun barely notices', s4d=f'It is {MASS_RATIO:,}x heavier'),
 'ko': dict(h1='지구가 공전을', h2='멈추면?', b1='태양으로 떨어져', b2=f'약 {DAYS_R}일 만에 충돌', next='얼음 다 녹으면?',
            s1a='완전 정지!', s1b=f'초속 {V_ORB_KMS:.1f}km → 0', s1c='이제 붙잡아 줄 게 없어요', s1d='{d}일째',
            ven='금성 궤도', mer='수성 궤도', sunl='태양',
            s2a='떨어지는 중', s2b='속도: {s}', s2c=f'{D_VENUS:.0f}일째 금성 궤도 통과', s2d=f'{D_MERC:.0f}일째 수성 궤도 통과',
            s3a='햇빛 {n}배', s3b='태양이 {w}배 커 보여요', s3c='{d}일째',
            s4a=f'{DAYS_R}일째: 풍덩', s4b=f'초속 {V_IMPACT:.0f}km로 충돌', s4c='태양은 끄떡없어요', s4d=f'지구보다 {MASS_RATIO // 10000}만 배 무거워요'),
}

SX, SY, AUPX = 90, 174, 72
EANG = math.radians(-55)

def sun_disc(img, cx, cy, R, t):
    D = np.hypot(XX + 0.5 - cx, YY + 0.5 - cy) / max(1e-3, R)
    m = D < 1
    if not m.any(): return
    Z = np.sqrt(np.clip(1 - D * D, 0, 1))
    gran = (np.sin(XX * 1.3 + t * 2) + np.sin(YY * 1.7 - t * 1.6) + np.sin((XX + YY) * 0.9 + t)) * 0.15
    k = np.clip((Z * 3.6 + 0.9 + gran).astype(int), 0, 4)
    img[m] = SUNR[k[m]]
    rings_glow(img, cx, cy, R, c('ff9a30'), n=3, step=max(2, int(R * 0.12)), strength=0.3)

def corona(img, cx, cy, r0, t, n=12):
    for j in range(n):
        ra = j / n * 2 * math.pi + t * 0.9
        ln = r0 * 1.9 + r0 * 0.5 * math.sin(t * 5 + j * 1.7)
        line(img, cx + r0 * 1.1 * math.cos(ra), cy + r0 * 1.1 * math.sin(ra), cx + ln * math.cos(ra), cy + ln * math.sin(ra), SUNR[2] if j % 2 else SUNR[3])

def topview(ctx, days, trail=True, label_orbits=True):
    img = ctx.img
    space_bg(img, ctx.t, 0.5)
    corona(img, SX, SY, 9, ctx.t)
    circle(img, SX, SY, AUPX, c('2a3a6a'), dash=3, ph=ctx.t * 0.05)
    circle(img, SX, SY, AUPX * 0.723, c('6a5a3a'), dash=2)
    circle(img, SX, SY, AUPX * 0.387, c('6a4a4a'), dash=2)
    if label_orbits:
        label(ctx, ctx.TX['ven'], SX - 20, SY - AUPX * 0.723 - 10, (200, 170, 110))
        label(ctx, ctx.TX['mer'], SX - 20, SY - AUPX * 0.387 - 10, (200, 140, 140))
    sun_disc(img, SX, SY, 9 * (1 + 0.05 * ctx.kp), ctx.t)
    x = x_at(days)
    ex, ey = SX + AUPX * x * math.cos(EANG), SY + AUPX * x * math.sin(EANG)
    if trail:
        for k in range(0, int(AUPX * (1 - x)), 3):
            put(img, SX + (AUPX - k) * math.cos(EANG), SY + (AUPX - k) * math.sin(EANG), c('6a8ad0'))
    globe(img, ex, ey, 7, 40 + ctx.t * 80, clouds=False, light=(-math.cos(EANG), -math.sin(EANG), 0.5), t=ctx.t)
    return ex, ey, x

def hook_art(ctx):
    img, th = ctx.img, ctx.th
    space_bg(img, ctx.t)
    circle(img, 90, 200, 74, c('2a3a6a'), dash=3, ph=th * 0.4)
    for j in range(16):                              # rotating corona rays
        ra = j / 16 * 2 * math.pi + th * 0.8
        ln = 38 + 8 * math.sin(th * 5 + j * 1.7)
        line(img, 90 + 28 * math.cos(ra), 200 + 28 * math.sin(ra), 90 + ln * math.cos(ra), 200 + ln * math.sin(ra), SUNR[2] if j % 2 else SUNR[3])
    sun_disc(img, 90, 200, 26, ctx.t)
    a = math.radians(-50)
    k = ((th + 1.2) % 2.0) / 2.0                    # Earth creeps sunward and resets each bar
    r = 74 - 26 * k * k
    ex, ey = 90 + r * math.cos(a), 200 + r * math.sin(a)
    for j in range(1, 6): put(img, ex - j * 3 * math.cos(a) * -1, ey - j * 3 * math.sin(a) * -1, c('6a8ad0'))
    globe(img, ex, ey, 10, 40 + th * 60, clouds=False, light=(-math.cos(a), -math.sin(a), 0.5), t=ctx.t)

def cta_art(ctx):
    img, th = ctx.img, ctx.th
    vgrad(img, 0, H, c('0a1838'), c('1a3a6a'))
    k = (th * 0.3) % 1.0
    s = 26 * (1 - 0.5 * k)
    cx, cy = 90, 230 - s
    # isometric ice cube melting into a puddle
    top = poly_mask([(cx, cy - s * 0.5), (cx + s, cy), (cx, cy + s * 0.5), (cx - s, cy)])
    left = poly_mask([(cx - s, cy), (cx, cy + s * 0.5), (cx, cy + s * 1.5), (cx - s, cy + s)])
    right = poly_mask([(cx + s, cy), (cx, cy + s * 0.5), (cx, cy + s * 1.5), (cx + s, cy + s)])
    pud = ellipse_mask(90, 232, 30 + 40 * k, 6 + 5 * k)
    img[pud] = c('3a8ad8'); outline(img, pud, c('0a2a5a'))
    img[left] = c('9ad0f0'); img[right] = c('6aa8d8'); img[top] = c('e0f4ff')
    outline(img, top | left | right, c('1a3a6a'))
    for j in range(4):
        dy = ((th * 30 + j * 13) % 26)
        blk(img, cx - s * 0.6 + j * s * 0.4, cy + s * 1.2 + dy * 0.4, 2, c('7ac8ff'))

def s1(ctx):
    u = ctx.u
    if u < 1.0:
        # still orbiting: Earth slides along the orbit, then brakes
        img = ctx.img
        space_bg(img, ctx.t, 0.5)
        circle(img, SX, SY, AUPX, c('2a3a6a'), dash=3)
        circle(img, SX, SY, AUPX * 0.723, c('6a5a3a'), dash=2)
        circle(img, SX, SY, AUPX * 0.387, c('6a4a4a'), dash=2)
        corona(img, SX, SY, 9, ctx.t)
        sun_disc(img, SX, SY, 9 * (1 + 0.05 * ctx.kp), ctx.t)
        a = EANG + 0.5 * (1 - eob(u / 1.0))
        ex, ey = SX + AUPX * math.cos(a), SY + AUPX * math.sin(a)
        globe(img, ex, ey, 7, 40 + ctx.t * 80, clouds=False, light=(-math.cos(a), -math.sin(a), 0.5), t=ctx.t)
        for j in range(1, 6):
            aa = a + j * 0.03
            put(img, SX + AUPX * math.cos(aa), SY + AUPX * math.sin(aa), c('8ab4ff'))
        days = 0.0
    else:
        days = (u - 1.0) / 5.0 * 20
        ex, ey, x = topview(ctx, days)
        if u < 1.6:
            for k in range(6):
                a = k * 1.05 + u * 8
                put(ctx.img, ex + 10 * math.cos(a), ey + 10 * math.sin(a), c('ff5a5a'))
    ctx.text(ctx.TX['s1a'], 40, RED if 0.9 < u < 1.6 else GOLD, 2)
    ctx.text(ctx.tx('s1d', d=int(days)), 84, WHITE, 2)
    if u > 1.0: ctx.text(ctx.TX['s1b'], 376)
    if u > 2.0: ctx.text(ctx.TX['s1c'], 396, CYAN)

def s2(ctx):
    u = ctx.u
    days = 20 + (D_MERC - 20) * (u / 6.0)
    ex, ey, x = topview(ctx, days)
    for k in range(1, 4):
        put(ctx.img, ex - k * 3 * math.cos(EANG), ey - k * 3 * math.sin(EANG), c('ffffff'))
    v = v_at(x)
    ctx.text(ctx.TX['s2a'], 40, GOLD, 2)
    ctx.text(ctx.tx('s1d', d=int(days)), 84, WHITE, 2)
    ctx.text(ctx.tx('s2b', s=ctx.spd(v * 3600)), 376)
    if days >= D_VENUS: ctx.text(ctx.TX['s2c'], 396, (230, 200, 130))
    if days >= D_MERC - 0.3: ctx.text(ctx.TX['s2d'], 416, (230, 160, 160))

def s3(ctx):
    img, u = ctx.img, ctx.u
    days = D_MERC + (T_IMPACT_D - 0.5 - D_MERC) * ease(u / 6.0)
    x = x_at(days)
    k = 1 / x ** 2; w = 1 / x
    heat = min(1.0, max(0.0, math.log(k / 6.7) / math.log(280 / 6.7)))
    top = mix(c('1a4ab0'), c('a8401a'), heat); bot = mix(c('a8d4f8'), c('ffe0a0'), heat)
    vgrad(img, 0, 236, top, bot, steps=7)
    R = 2.6 * w                                   # today's Sun ~2.6 px wide here; grows as 1/r
    sun_disc(img, 90, 120, R, ctx.t)
    # sea + shore under a blazing sky
    rect(img, 0, 236, W, H, mix(c('1a5aa8'), c('6a8aa8'), heat))
    for x0 in range(0, W, 6):
        yy = 236 + 2 + int(2 * math.sin(x0 * 0.3 + ctx.t * 3))
        rect(img, x0, yy, x0 + 3, yy + 1, mix(c('8ac8ff'), c('ffffff'), heat))
    shore = poly_mask([(0, 226), (60, 232), (80, 240), (0, 246)])
    img[shore] = mix(c('d8c088'), c('a86a3a'), heat)
    outline(img, shore, c('3a2a14'))
    r = np.random.default_rng(9)
    for j in range(int(40 * heat) + 6):           # heat shimmer rising off the water
        x0 = r.random() * W; ph = r.random()
        y = 236 - ((ctx.t * 20 + ph * 60) % 60)
        put(img, x0 + math.sin(ctx.t * 4 + j) * 2, y, mix(c('ffffff'), c('ffe0a0'), 0.5))
    ctx.text(ctx.tx('s3a', n=f'{k:,.0f}'), 40, GOLD, 2)
    ctx.text(ctx.tx('s3c', d=f'{days:.1f}'), 84, WHITE)
    ctx.text(ctx.tx('s3b', w=f'{w:.0f}'), 376)

def s4(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t, 0.3)
    hit = 1.0                                     # impact on the beat at 23.0 s
    # Sun surface: Earth radius 4 px -> Sun radius 109x = 436 px, almost flat
    RS = 436; cy = 250 + RS
    D = np.hypot(XX + 0.5 - 90, YY + 0.5 - cy)
    m = D < RS
    gran = (np.sin(XX * 0.9 + ctx.t * 2) + np.sin(YY * 1.3 - ctx.t * 1.4) + np.sin((XX - YY) * 0.6 + ctx.t * 0.8)) * 0.35
    kk = np.clip(((RS - D) / 6 + 1.2 + gran).astype(int), 0, 4)
    img[m] = SUNR[np.clip(kk[m], 1, 4)]
    rings_glow(img, 90, cy, RS, c('ff8a20'), n=4, step=5, strength=0.3)
    for j in range(3):                            # prominences
        ph = (ctx.t * 0.5 + j / 3) % 1.0
        bx = 20 + j * 60
        for q in range(30):
            a = q / 30 * math.pi
            put(img, bx + 12 * math.cos(a) + 12, 252 - 14 * math.sin(a) * ph, SUNR[3] if q % 3 else SUNR[2])
    if u < hit:
        ey = 60 + (250 - 60) * (u / hit) ** 2
        globe(img, 90, ey, 4, 40 + ctx.t * 90, clouds=False, light=(0, 0.9, 0.4), t=ctx.t)
        for k in range(1, 7): put(img, 90, ey - 5 - k * 4, c('8ab4ff')); put(img, 89, ey - 6 - k * 4, c('ffffff'))
    else:
        a = u - hit
        r = np.random.default_rng(80)
        for k in range(140):
            ang = math.pi + r.random() * math.pi; sp = 20 + r.random() * 70
            x = 90 + math.cos(ang) * sp * a; y = 250 + math.sin(ang) * sp * a + 40 * a * a
            if y < 252: blk(img, x, y, 2 if k % 5 == 0 else 1, SUNR[4 - min(3, int(a * 2 + (k % 3)))])
        for q in range(3):
            rr = (a * 50 + q * 12)
            if rr < 120:
                for i in range(0, 360, 4):
                    t_ = math.radians(i)
                    put(img, 90 + rr * math.cos(t_), 250 + rr * 0.12 * math.sin(t_), SUNR[4])
        if a < 0.3: flash(img, (0.3 - a) / 0.3 * 0.9, c('fff4c0'))
        shake(ctx, max(0, 2.5 * (1 - a * 1.5)))
    ctx.text(ctx.TX['s4a'], 40, GOLD if u < hit else RED, 2)
    if u > hit + 0.5: ctx.text(ctx.TX['s4b'], 84, WHITE)
    if u > 2.0: ctx.text(ctx.TX['s4c'], 236); ctx.text(ctx.TX['s4d'], 256, CYAN)

SCENES = [(4, 10, s1), (10, 16, s2), (16, 22, s3), (22, 29, s4)]
SFX = [(4.0, 'whoosh', 0.7), (5.0, 'zap', 1.0), (5.0, 'boom', 0.5), (10.0, 'rise', 0.8), (16.0, 'rumble', 0.6), (18.0, 'rise', 0.6), (22.0, 'rise', 0.9), (23.0, 'boom', 1.0), (23.0, 'splash', 0.8)]
D_V, D_M = round(D_VENUS), round(D_MERC)
D_SUN_KO = T_IMPACT_D
SRC_EN = ['Free-fall time = orbital period / (4 sqrt 2) = 64.6 days (radial Kepler orbit; standard result)',
          'NASA fact sheets: Earth orbital speed 29.78 km/s, Venus 0.723 AU, Mercury 0.387 AU, Sun radius 696,000 km, Sun/Earth mass ratio 333,000',
          f'Impact speed from energy conservation: sqrt(2GM(1/R_sun - 1/AU)) = {V_IMPACT:.0f} km/s']
SRC_KO = ['자유낙하 시간 = 공전 주기 ÷ (4√2) = 약 64.6일(직선 케플러 궤도 표준 결과)',
          'NASA 자료: 지구 공전 속도 초속 29.78km, 금성 0.723AU, 수성 0.387AU, 태양 반지름 69만 6천 km, 태양/지구 질량비 33만',
          f'충돌 속도(에너지 보존): √(2GM(1/R태양 − 1/AU)) = 초속 {V_IMPACT:.0f}km']
META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'title': f'What if Earth stopped orbiting? {DAYS_R} days to the Sun', 'series': 'What If', 'ep': 8,
        'hook': f'If Earth suddenly stopped moving around the Sun, it would fall straight in and hit the Sun in about {DAYS_R} days.',
        'body': [f'Earth moves at {V_ORB_KMS * MPH:.1f} miles per second. Stop that, and nothing keeps it from falling.',
                 f'It crosses Venus\'s orbit on day {D_V} and Mercury\'s on day {D_M}. Sunlight keeps getting stronger as 1/distance².',
                 f'On day {DAYS_R} it hits the Sun at about {V_IMPACT * MPH:.0f} miles per second. The Sun, 333,000x heavier, barely notices.',
                 'Simplified visuals for education. All art and music are made with code.'],
        'next': 'What If #9: What if all the ice melted?', 'bonus': 'Any planet stopped in its tracks would fall into its star in about its orbital period divided by 5.66.',
        'question': 'What would you do with 65 days left?', 'extra_tags': ['earth falls into the sun', 'orbit', 'gravity'], 'sources': SRC_EN},
 'ko': {'channel': 'whatif_ko', 'title': f'지구가 공전을 멈추면? {DAYS_R}일 뒤 태양 충돌', 'series': '만약에', 'ep': 8,
        'hook': f'지구가 갑자기 공전을 멈추면 태양으로 곧장 떨어져 약 {DAYS_R}일 만에 충돌해요.',
        'body': [f'지구는 초속 {V_ORB_KMS:.1f}km로 돌고 있어요. 이게 멈추면 떨어지는 걸 막아 줄 게 없어요.',
                 f'{D_V}일째 금성 궤도, {D_M}일째 수성 궤도를 지나고, 햇빛은 거리의 제곱에 반비례해 점점 세져요.',
                 f'{DAYS_R}일째 초속 약 {V_IMPACT:.0f}km로 태양에 충돌. 지구보다 33만 배 무거운 태양은 끄떡없어요.',
                 '이해를 돕기 위해 단순화한 그림입니다. 그림과 음악은 모두 코드로 만들었습니다.'],
        'next': '만약에 #9 얼음이 다 녹으면?', 'bonus': '어떤 행성이든 멈추면 공전 주기의 약 1/5.66 만에 별로 떨어져요.',
        'question': '남은 65일, 뭘 하실 건가요?', 'extra_tags': ['지구가태양으로', '공전'], 'sources': SRC_KO},
}
