"""만약에 #2 — 달이 사라지면? / What if the Moon vanished?"""
import math, numpy as np
from whatif_core import *

N = 2
M_SUN_KG, M_MOON_KG, AU_KM = 1.98847e30, 7.342e22, 149597870.7
TIDE_SUN_RATIO = 0.46                       # (Ms/Mm)*(d_moon/d_sun)^3 = 0.459; NASA: 'a little less than half'
TIDE_LEFT = TIDE_SUN_RATIO                  # vs an average (Moon-driven) tide: 46%
TIDE_LEFT_SPRING = TIDE_SUN_RATIO / (1 + TIDE_SUN_RATIO)   # vs a spring tide (Moon+Sun): 0.315
MOON_KM = 384400
FACTS = {'tide_ratio_sun_moon_calc': (M_SUN_KG / M_MOON_KG) * (384400 / AU_KM) ** 3, 'tide_left_vs_average': TIDE_LEFT, 'tide_left_vs_spring': TIDE_LEFT_SPRING, 'moon_distance_km': MOON_KM, 'moon_distance_mi': MOON_KM * MPH}
CHECKS = [f'Tidal force ratio Sun/Moon = (1.988e30/7.342e22) x (384,400/149,597,871)^3 = {(M_SUN_KG / M_MOON_KG) * (384400 / AU_KM) ** 3:.3f}',
          f'Without the Moon only the Sun tide is left: 0.46 of an average Moon-driven tide, 0.46/1.46 = {TIDE_LEFT_SPRING:.2f} of a spring tide -> under half either way',
          f'Moon distance 384,400 km = {MOON_KM * MPH:,.0f} miles']

TX = {
 'en': dict(h1='What if the Moon', h2='vanished?', b1='Ocean tides would shrink', b2='to less than half', next='What if the Sun',
            s1a='Poof!', s1b='{d} of empty sky', s2a='Tides: under 1/2', s2b="Only the Sun's pull is left", s2c="(46% of the Moon's)", s2l='With Moon', s2r='Without',
            s3a='Nights go dark', s3b='No moonlight. No lunar eclipses.', s4a='Earth wobbles', s4b='Tilt could swing from 0° to 45°', s4c='within about 10 million years', s4m='{m} million years'),
 'ko': dict(h1='달이 갑자기', h2='사라지면?', b1='바다의 밀물·썰물이', b2='절반 아래로 줄어요', next='태양이 사라지면?',
            s1a='펑!', s1b='{d}가 텅 비어요', s2a='조수 절반 이하', s2b='남는 건 태양이 당기는 힘', s2c='(달의 46%)', s2l='달 있을 때', s2r='달 없을 때',
            s3a='밤이 깜깜해져요', s3b='달빛도, 월식도 끝', s4a='지구가 비틀거려요', s4b='자전축이 0°~45°까지', s4c='약 천만 년 안에 흔들릴 수 있어요', s4m='{m}백만 년 뒤'),
}
TX['en']['next'] = 'Sun vanished?'
TX['en']['note'] = ''

def _orbit(ctx, cx, cy, R, rot, moon_alpha=1.0, mr=7, orbit_r=58, ang=None):
    img = ctx.img
    space_bg(img, ctx.t)
    a = ctx.th * 0.9 if ang is None else ang
    # 궤도 점선
    for k in range(0, 360, 6):
        put(img, cx + orbit_r * math.cos(math.radians(k)), cy + orbit_r * 0.32 * math.sin(math.radians(k)), c('2a3a6a'))
    mx, my = cx + orbit_r * math.cos(a), cy + orbit_r * 0.32 * math.sin(a)
    behind = math.sin(a) < 0
    if behind and moon_alpha > 0: _moon_dissolve(img, mx, my, mr, moon_alpha)
    globe(img, cx, cy, R * (1 + 0.03 * ctx.kp), rot, t=ctx.t)
    if not behind and moon_alpha > 0: _moon_dissolve(img, mx, my, mr, moon_alpha)

def _moon_dissolve(img, mx, my, mr, alpha):
    if alpha >= 1: moon(img, mx, my, mr); return
    tmp = img.copy(); moon(tmp, mx, my, mr)
    m = (THR < alpha)
    img[m] = tmp[m]

def hook_art(ctx):
    # 달이 깜빡이며 사라지려는 모습(반복 장면도 같은 그림)
    blink = 1.0 if (ctx.th % 1.0) < 0.75 else 0.55
    _orbit(ctx, W / 2, 200, 52, 20 + ctx.th * 30, moon_alpha=blink, mr=9, orbit_r=74)

def cta_art(ctx):
    space_bg(ctx.img, ctx.t)
    sun(ctx.img, W / 2 + 40, 150, 16, ctx.t)
    globe(ctx.img, W / 2 - 20, 210, 40 * (1 + 0.03 * ctx.kp), 20 + ctx.th * 30, t=ctx.t)

def s1(ctx):
    u = ctx.u
    alpha = max(0.0, 1 - u / 0.6)
    _orbit(ctx, W / 2, 200, 52, 20 + (ctx.t - 4) * 30 + 4 * 30, moon_alpha=alpha, mr=9, orbit_r=74, ang=4 * 0.9)
    if u < 0.3: flash(ctx.img, (0.3 - u) / 0.3 * 0.8)
    # 사라진 자리에 흩어지는 조각
    mx, my = W / 2 + 74 * math.cos(3.6), 200 + 74 * 0.32 * math.sin(3.6)
    r = np.random.default_rng(4)
    for k in range(40):
        a, v = r.random() * 6.28, 20 + r.random() * 50
        d = v * u
        if d < 90: put(ctx.img, mx + d * math.cos(a), my + d * math.sin(a), MOONR[3] if k % 2 else MOONR[2])
    ctx.text(ctx.TX['s1a'], pop_y(u, 40), GOLD, 3)
    if u > 0.8: ctx.text(ctx.tx('s1b', d=ctx.dist(MOON_KM)), 400, CYAN)

def _beach(img, x0, x1, y_base, amp, ph, label_col):
    # 모래 해안 단면 + 오르내리는 바닷물
    for x in range(x0, x1):
        sand = y_base + 18 - (x - x0) * 0.25
        rect(img, x, sand, x + 1, y_base + 40, c('c8a868') if (x + int(sand)) % 5 else c('a88848'))
        lvl = y_base + 6 - amp * math.sin(ph)
        top = lvl + math.sin(x * 0.5 + ph * 3) * 0.8
        if top < sand:
            for y in range(int(top), int(sand)):
                k = min(4, int((y - top) / 3))
                put(img, x, y, OCEAN[4 - k] if y > top + 1 else c('e8f6ff'))

def s2(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t, 0.5)
    ph = ctx.t * 2.2
    rect(img, 6, 120, 88, 220, c('0a1838')); rect(img, 92, 120, 174, 220, c('0a1838'))
    _beach(img, 8, 87, 160, 14, ph, CYAN)
    shrink = 1 - (1 - TIDE_LEFT) * ease((u - 0.8) / 1.5)
    _beach(img, 94, 173, 160, 14 * shrink, ph, CYAN)
    for (x0, x1, amp) in ((8, 87, 14), (94, 173, 14 * shrink)):
        for x in range(x0, x1, 4):
            put(img, x, 166 - amp, c('ffd85a')); put(img, x, 166 + amp, c('ffd85a'))
        for y in range(int(166 - amp), int(166 + amp) + 1):
            put(img, x0 + 3, y, c('ffd85a'))
    moon(img, 30, 135, 6)
    sun(img, 160, 134, 5, ctx.t)
    ctx.text(ctx.TX['s2a'], 40, GOLD, 2)
    ctx.text(ctx.TX['s2l'], 340, WHITE, center=False, x=14); ctx.text(ctx.TX['s2r'], 340, ORANGE, center=False, x=142)
    if u > 1.0: ctx.text(ctx.TX['s2b'], 390); ctx.text(ctx.TX['s2c'], 410, CYAN)

MW = None
def s3(ctx):
    global MW
    img, u = ctx.img, ctx.u
    for y in range(H):
        img[y] = c('03061a') * (1 - y / H) + c('0a1030') * (y / H)
    if MW is None:
        r = np.random.default_rng(9); MW = []
        for _ in range(900):
            # 은하수: 대각선 띠 둘레에 몰린 별
            tt = r.random(); off = r.normal(0, 14)
            MW.append((tt * W * 1.3 - 20, 30 + tt * 170 + off, r.random(), abs(off) < 8))
        for _ in range(160): MW.append((r.random() * W, r.random() * 230, r.random(), False))
    bright = ease(u / 2.0)
    for (x, y, b, core) in MW:
        if not (0 <= x < W and 0 <= y < 232): continue
        tw = 0.6 + 0.4 * math.sin(ctx.t * 3 + x * 1.7)
        v = b * tw * (0.25 + 0.75 * bright)
        if v > 0.55: img[int(y), int(x)] = c('ffffff')
        elif v > 0.3: img[int(y), int(x)] = c('9a9ae8') if not core else c('c8b8ff')
        elif core and v > 0.15: img[int(y), int(x)] = img[int(y), int(x)] * 0.5 + c('5a5aa8') * 0.5
    ma = max(0.0, 1 - u / 1.2)
    if ma > 0:
        tmp = img.copy(); moon(tmp, 140, 60, 12); m = THR < ma; img[m] = tmp[m]
    # 언덕·나무·하늘 보는 사람 실루엣
    for x in range(W):
        hy = 236 + 10 * math.sin(x * 0.05) + 4 * math.sin(x * 0.17)
        lit = c('1a3020') * ma + c('050a08') * (1 - ma)
        rect(img, x, hy, x + 1, H, lit)
        if x % 37 == 5:
            for k in range(14):
                rect(img, x - 4 + abs(k - 7) // 2, hy - 18 + k, x + 4 - abs(k - 7) // 2, hy - 17 + k, lit * 0.7)
    draw_person(img, 96, 236, c('202838'), 0.0, -0.35, 1.0)
    ctx.text(ctx.TX['s3a'], 372, WHITE, 2)
    if u > 1.0: ctx.text(ctx.TX['s3b'], 414, CYAN)
def s4(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t)
    tilt = 23.4 + ease(u / 1.5) * (19 * math.sin(u * 1.6) + 7 * math.sin(u * 3.3 + 1))
    tilt = max(0.5, min(45.0, tilt))   # Li & Batygin 2014: ~0-45 deg chaotic zone crossed in a few to ~10 Myr
    cx, cy, R = W / 2, 200, 56 * (1 + 0.03 * ctx.kp)
    globe(img, cx, cy, R, 20 + ctx.t * 25, t=ctx.t)
    a = math.radians(tilt)
    for s in (-1, 1):
        for k in range(int(R * 0.95), int(R * 1.45)):
            put(img, cx + s * k * math.sin(a), cy - s * k * math.cos(a), c('ff5a5a'))
    sun(img, 12, 120, 10, ctx.t)
    ctx.text(ctx.TX['s4a'], 40, GOLD, 2)
    ctx.text(f'{tilt:4.1f}°', 110, RED, 2)
    ctx.text(ctx.TX['s4b'], 384); ctx.text(ctx.TX['s4c'], 404, CYAN)
    ctx.text(ctx.tx('s4m', m=int(u * 1.5) + 1), 428, (150, 150, 190))

SCENES = [(4, 10, s1), (10, 16, s2), (16, 22, s3), (22, 29, s4)]
SFX = [(4.0, 'zap', 1.0), (4.0, 'boom', 0.7), (10.5, 'splash', 1.0), (16.0, 'whoosh', 0.8), (22.0, 'rise', 1.0)]

SRC_EN = ['NASA Science (Tides): the Sun’s tide-generating force is a little less than half the Moon’s; computed (Ms/Mm)(d_moon/d_sun)^3 = 0.46', 'Moon distance: 384,400 km (238,855 miles); Moon recedes about 3.8 cm (1.5 in) a year (NASA JPL)',
          'Laskar et al. 1993 (Nature): without the Moon, obliquity could range chaotically from 0° to ~85°; Li & Batygin 2014 (ApJ): the 0-45° zone is crossed in a few to ~10 million years, the full range takes far longer']
SRC_KO = ['NASA Science(조석): 태양의 조석력은 달의 절반이 조금 안 됨, 계산 (태양질량/달질량)×(달거리/태양거리)³ = 0.46', '달까지 거리 384,400km, 해마다 약 3.8cm씩 멀어짐(NASA JPL)', 'Laskar 외 1993(Nature): 달이 없으면 자전축 기울기가 0°~약 85°로 흔들릴 수 있음, Li & Batygin 2014(ApJ): 0°~45° 구간은 수백만~천만 년 만에 오감']
META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'title': 'What if the Moon vanished? Tides drop below 50%', 'series': 'What If', 'ep': 2,
        'hook': 'If the Moon vanished, ocean tides would shrink to less than half, nights would go dark, and Earth’s tilt could start to wobble.',
        'body': ['Only the Sun’s tidal pull would be left, about 46% of the Moon’s, so tides drop to less than half (about a third of today’s spring tides).', 'No moonlight, no lunar eclipses, no total solar eclipses.', 'The Moon steadies Earth’s tilt. Without it, the tilt could wander chaotically: roughly 0° to 45° within millions of years, maybe up to 85° over far longer.', 'Simplified visuals for education. All art and music are made with code.'],
        'next': 'What If #3: What if the Sun vanished?', 'bonus': 'The Moon is drifting away by about 3.8 cm a year.', 'question': 'Would you miss it?', 'extra_tags': ['moon disappeared', 'no moon', 'tides'], 'sources': SRC_EN},
 'ko': {'channel': 'whatif_ko', 'title': '달이 사라지면? 밀물·썰물이 50% 아래로', 'series': '만약에', 'ep': 2,
        'hook': '달이 사라지면 밀물·썰물은 절반 아래로 줄고, 밤은 깜깜해지고, 지구 자전축이 흔들릴 수 있어요.',
        'body': ['남는 건 태양의 조석력뿐(달의 약 46%)이라 밀물·썰물이 절반 아래로 줄어요(지금 사리의 약 1/3).', '달빛도, 월식도, 개기일식도 사라져요.', '달은 지구 자전축을 붙잡아 줘요. 없으면 수백만 년 안에 0°~45°쯤, 훨씬 긴 세월엔 85°까지도 흔들릴 수 있어요.', '이해를 돕기 위해 단순화한 그림입니다. 그림과 음악은 모두 코드로 만들었습니다.'],
        'next': '만약에 #3 태양이 사라지면?', 'bonus': '달은 해마다 약 3.8cm씩 멀어지고 있어요.', 'question': '달이 없으면 뭐가 제일 아쉬울까요?', 'extra_tags': ['달이사라지면', '밀물썰물'], 'sources': SRC_KO},
}
