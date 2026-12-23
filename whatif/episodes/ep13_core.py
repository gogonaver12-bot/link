"""만약에 #13 — 지구 중심까지 땅을 파면? / What if you dug to Earth's core?"""
import math, numpy as np
from whatif_core import *
from kit1016 import *
from render_whatif import SHIRT

N = 13
FT = 3.28084
KOLA_M = 12262                      # 콜라 초심층 시추공 최종 깊이 m (1989)
KOLA_YEARS = 1989 - 1970            # 1970년 시작 → 1989년 12,262 m
KOLA_C = 180                        # 바닥 근처 온도 °C (위키: 1992년 11,882 m에서 180°C)
R_E_KM = 6371.0
EVEREST_M, TRENCH_M = 8849, 10935   # 에베레스트 높이, 챌린저 해연 깊이
CMB_KM, ICB_KM, CRUST_KM = 2900, 5150, 35
CORE_C, CORE_ATM = 5200, 3.6e6      # 내핵 약 5,200°C, 중심 약 360만 기압 (National Geographic)
BALL_CM = 24.0                      # 농구공 지름 약 24 cm
FRAC = KOLA_M / 1000 / R_E_KM                      # 0.19%
BALL_MM = BALL_CM / 2 * 10 * FRAC                  # 0.23 mm
YEARS_TO_CENTER = R_E_KM / (KOLA_M / 1000) * KOLA_YEARS   # 약 9,900년
def c2f(x): return x * 9 / 5 + 32
FACTS = {'kola_m': KOLA_M, 'kola_ft': KOLA_M * FT, 'kola_mi': KOLA_M / 1000 * MPH, 'fraction_of_radius_pct': FRAC * 100,
         'basketball_scratch_mm': BALL_MM, 'basketball_scratch_in': BALL_MM / 25.4, 'years_to_center_at_kola_pace': YEARS_TO_CENTER,
         'kola_F': c2f(KOLA_C), 'core_F': c2f(CORE_C), 'center_mi': R_E_KM * MPH, 'everest_ft': EVEREST_M * FT, 'trench_ft': TRENCH_M * FT}
CHECKS = [f'12.262 km / 6,371 km = {FRAC * 100:.3f}% of the way to the center',
          f'Basketball radius 12 cm x {FRAC:.5f} = {BALL_MM:.2f} mm ({BALL_MM / 25.4:.4f} in)',
          f'Kola took 1970-1989 = 19 years for 12.262 km -> 6,371 km at that pace = {YEARS_TO_CENTER:,.0f} years',
          f'12,262 m = {KOLA_M * FT:,.0f} ft (= {KOLA_M / 1000 * MPH:.2f} mi); 180 C = {c2f(180):.0f} F; 5,200 C = {c2f(5200):,.0f} F',
          f'Deeper than Everest is tall ({EVEREST_M} m) and deeper than the Challenger Deep ({TRENCH_M} m)',
          'Gravity at the exact center is zero because the mass pulls equally from all sides']

TX = {
 'en': dict(h1='What if you dug', h2='to the core?', b1='Deepest hole ever: 7.6 miles', b2='only 0.19% of the way', next='All 8B together?',
            s1a='Deepest hole', s1c='Kola, Russia: 19 years', s1d='{t} down there', s1e='Everest (upside down)', s1o='Deepest ocean',
            s2a='Only 0.19%', s2k='Kola hole', s2c='Like a 0.009-inch scratch', s2d='on a basketball',
            s3a='To the center', l0='Crust', l1='Mantle: hot rock', l2='Outer core: liquid iron', l3='Inner core: solid iron',
            s4a='The center', s4c='About 9,400°F (5,200°C)', s4d='3.6 million times air pressure', s4e='And you would weigh nothing', s4f="At Kola's pace: ~9,900 years"),
 'ko': dict(h1='지구 중심까지', h2='땅을 파면?', b1='가장 깊은 구멍 12.3km', b2='겨우 0.19% 왔어요', next='인류가 한곳에?',
            s1a='가장 깊은 구멍', s1c='러시아 콜라 시추공: 19년', s1d='바닥 근처 약 {t}', s1e='에베레스트(거꾸로)', s1o='가장 깊은 바다',
            s2a='겨우 0.19%', s2k='콜라 구멍', s2c='농구공에 0.23mm 흠집', s2d='정도예요',
            s3a='중심을 향해', l0='지각', l1='맨틀: 뜨거운 암석', l2='외핵: 녹은 철', l3='내핵: 단단한 철',
            s4a='지구 중심', s4c='약 5,200°C', s4d='공기 압력의 약 360만 배', s4e='그리고 몸무게는 0', s4f='콜라 속도면 약 9,900년'),
}

def _depth_txt(ctx, m):
    if ctx.L == 'en':
        ft = m * FT
        return f'{fmt(ft)} ft' if ft < 52800 else f'{fmt(m / 1000 * MPH)} miles'
    return f'{fmt(m)} m' if m < 100000 else f'{fmt(m / 1000)} km'

def _drill(img, x, y, t, s=1):
    """아래를 향한 드릴 머리(나선이 돌아감)."""
    for k in range(9):
        w = max(0, 4 - k // 2) * s
        for dx in range(-w, w + 1):
            col = c('d8dce8') if ((dx + k + int(t * 20)) // 2) % 2 else c('7a8090')
            put(img, x + dx, y + k * s, col)
    put(img, x, y + 9 * s, c('ffffff'))

# ---------- 훅 ----------
def hook_art(ctx):
    img, th = ctx.img, ctx.th
    space_bg(img, th, 0.5)
    cx, cy, R = W / 2, 186, 62
    earth_cut(img, cx, cy, R * (1 + 0.02 * ctx.kp), 30 + th * 15, th, -90, 0)
    p = (th * 0.25) % 1.0
    dep = p * R
    for y in range(int(cy - R), int(cy - R + dep)):
        put(img, cx, y, c('1a0a04')); put(img, cx + 1, y, c('ffb040') if (y + int(th * 30)) % 4 == 0 else c('3a1a08'))
    glow(img, cx, cy - R + dep + 8, 10, c('ffd060'), 0.5)
    _drill(img, cx, cy - R + dep - 2, th)
    rect(img, cx - 2, cy - R - 16, cx + 3, cy - R + dep - 2, c('9aa2b4'))

def cta_art(ctx):
    img = ctx.img
    space_bg(img, ctx.th, 0.4)
    r = np.random.default_rng(14)
    for i in range(26):
        for j in range(18):
            x = 36 + i * 4 + (j % 2) * 2; y = 150 + j * 5 + math.sin(ctx.th * 6 + i * 0.7 + j) * 1
            if (x - 90) ** 2 / 55 ** 2 + (y - 196) ** 2 / 46 ** 2 > 1: continue
            put(img, x, y - 1, c('f2c8a0')); put(img, x, y, SHIRT[int(r.integers(0, 4))]); put(img, x + 1, y, SHIRT[int(r.integers(0, 4))])

# ---------- 1: 콜라 시추공 ----------
STR = [(0, c('5a3a1a')), (0.04, c('7a6a5a')), (0.18, c('6a6470')), (0.4, c('5a5260')), (0.62, c('4a4250')), (0.82, c('3e3044')), (1.0, c('342838'))]
def s1(ctx):
    img, u = ctx.img, ctx.u
    top, bot = 92, 238
    band_sky(img, 0, top, [c('3a6ad0'), c('5a8ae0'), c('8ab4f0')])
    for i, (f, col) in enumerate(STR):
        f2 = STR[i + 1][0] if i + 1 < len(STR) else 2.0
        rect(img, 0, top + f * (bot - top), W, top + f2 * (bot - top), col)
    r = np.random.default_rng(13)
    for k in range(260):
        x, y = r.random() * W, top + 4 + r.random() * (H - top)
        put(img, x, y, c('8a8090') if k % 3 else c('2a2430'))
    rect(img, 0, top, W, top + 3, c('3a7a2a'))
    hx = 66
    for k in range(40):
        put(img, hx - 8 + k * 0.2, top - k, c('c0c4d0')); put(img, hx + 8 - k * 0.2, top - k, c('c0c4d0'))
        if k % 6 == 0: line(img, hx - 8 + k * 0.2, top - k, hx + 8 - k * 0.2, top - k, c('8a90a0'))
    put(img, hx, top - 41, c('ff4040') if int(ctx.t * 3) % 2 else c('ffffff'))
    p = max(0.0, min(1.0, (u - 0.2) / 4.6)); p = 1 - (1 - p) ** 1.6
    dep = KOLA_M * p; y = top + (bot - top) * dep / KOLA_M
    for yy in range(top, int(y)): put(img, hx, yy, c('d8dce8')); put(img, hx + 1, yy, c('5a6070'))
    heat = dep / KOLA_M
    glow(img, hx, y + 6, 6 + 6 * heat, c('ff9a30') * (0.5 + 0.5 * heat) + c('7a7a7a') * (0.5 - 0.5 * heat), 0.5)
    _drill(img, hx, y - 2, ctx.t)
    for (m, k, col) in ((EVEREST_M, 's1e', c('e8f0ff')), (TRENCH_M, 's1o', c('6ab4ec'))):
        ly = top + (bot - top) * m / KOLA_M
        line(img, 90, ly, W - 6, ly, col * 0.8, dash=2)
        if dep > m * 0.6: label(ctx, ctx.TX[k], W - 6, ly - 6, col, align='r')
    ex = 140
    if dep > EVEREST_M * 0.6:
        ly = top + (bot - top) * EVEREST_M / KOLA_M
        hh = ly - top - 4
        L_ = [(ex - 30, top + 4), (ex - 24, top + 4 + hh * 0.2), (ex - 18, top + 4 + hh * 0.35), (ex - 13, top + 4 + hh * 0.5), (ex - 9, top + 4 + hh * 0.62),
              (ex - 5, top + 4 + hh * 0.8), (ex, ly)]
        Rr = [(ex, ly), (ex + 4, top + 4 + hh * 0.78), (ex + 9, top + 4 + hh * 0.66), (ex + 13, top + 4 + hh * 0.45), (ex + 20, top + 4 + hh * 0.32),
              (ex + 25, top + 4 + hh * 0.15), (ex + 30, top + 4)]
        poly(img, L_ + [(ex, top + 4)], c('9a98a8'))
        poly(img, [(ex, top + 4)] + Rr, c('6a6878'))
        poly(img, [(ex - 7, top + 4 + hh * 0.72), (ex - 3, top + 4 + hh * 0.66), (ex + 2, top + 4 + hh * 0.7), (ex + 6, top + 4 + hh * 0.68), (ex, ly)], c('ffffff'))
        for (a_, b_) in zip(L_[:-1], L_[1:]): line(img, a_[0], a_[1], b_[0], b_[1], c('c8ccd8'))
        for (a_, b_) in zip(Rr[:-1], Rr[1:]): line(img, a_[0], a_[1], b_[0], b_[1], c('4a4858'))
    line(img, 8, top, 8, bot, c('ffd85a'))
    for k in range(0, 13): put(img, 9, top + (bot - top) * k * 1000 / KOLA_M, c('ffd85a')); put(img, 10, top + (bot - top) * k * 1000 / KOLA_M, c('ffd85a'))
    ctx.text(ctx.TX['s1a'], pop_y(u, 36), GOLD, 2)
    ctx.text(_depth_txt(ctx, dep), 364, WHITE, 2)
    if u > 4.6:
        t_ = f'{c2f(KOLA_C):.0f}°F ({KOLA_C}°C)' if ctx.L == 'en' else f'{KOLA_C}°C'
        ctx.text(ctx.TX['s1c'], 402, (170, 175, 215)); ctx.text(ctx.tx('s1d', t=t_), 418, ORANGE)
        if int(u * 4) % 2 == 0: glow(img, hx, y + 6, 14, c('ff5a20'), 0.4)

# ---------- 2: 겨우 0.19% ----------
def _basketball(img, cx, cy, R, rot):
    if R < 1.5: return
    disc(img, cx, cy, R, ramp('5a2008', '9a3a10', 'd05a18', 'f07a28', 'ffa050'))
    for k in range(-int(R), int(R) + 1):
        put(img, cx + k, cy + math.sin(rot) * 3, c('1a0a04'))
        yy = math.sqrt(max(0, R * R - k * k))
        put(img, cx + R * 0.45 * math.cos(rot) * math.sqrt(max(0, 1 - (k / R) ** 2)) * 1.0, cy + k, c('1a0a04'))
        put(img, cx - R * 0.45 * math.cos(rot) * math.sqrt(max(0, 1 - (k / R) ** 2)), cy + k, c('1a0a04'))

def s2(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t, 0.4)
    cx, cy, R = W / 2, 176, 62
    if u < 3.0:
        z = eob(u / 0.6)
        earth_cut(img, cx, cy, R * (0.5 + 0.5 * z), 30 + ctx.t * 15, ctx.t, -90, 0)
        put(img, cx, cy - R * (0.5 + 0.5 * z), c('ff3040')); put(img, cx + 1, cy - R * (0.5 + 0.5 * z), c('ff3040'))
        if u > 0.6:
            ay = cy - R - 4 - 3 * abs(math.sin(ctx.t * 6))
            arrow(img, cx + 30, ay - 22, cx + 3, ay, c('ff5a5a'), 3)
            label(ctx, ctx.TX['s2k'], cx + 34, ay - 28, RED, align='l')
    else:
        v = u - 3.0
        _basketball(img, cx, cy, R * eob(v / 0.4), ctx.t * 0.6)
        if v > 0.4:
            fill_circle(img, cx - 8, cy - 46, 0.8, c('ffffff'))
            circ(img, cx - 8, cy - 46, 6 + 2 * math.sin(ctx.t * 8), c('ffffff'), 1.0, dash=1)
    ctx.text(ctx.TX['s2a'], pop_y(u, 36), GOLD, 2)
    if u > 3.4: ctx.text(ctx.TX['s2c'], 380, WHITE); ctx.text(ctx.TX['s2d'], 398, WHITE)

# ---------- 3: 층 지나기 ----------
LAY = [(0, 'l0', c('c8a070')), (CRUST_KM, 'l1', c('ff8a40')), (CMB_KM, 'l2', c('ffd060')), (ICB_KM, 'l3', c('fff4c0'))]
def s3(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t, 0.3)
    cx, cy, R = 26, 226, 146
    earth_cut(img, cx, cy, R, 40 + ctx.t * 3, ctx.t, -90, 0)
    img[int(cy) + 1:] = img[int(cy) + 1:] * 0.3
    p = max(0.0, min(1.0, (u - 0.3) / 5.0))
    km = R_E_KM * (p ** 1.15)
    y = cy - R + R * km / R_E_KM
    for yy in range(int(cy - R), int(y)): put(img, cx, yy, c('1a0a04')); put(img, cx + 1, yy, c('ffe0a0') if (yy + int(ctx.t * 40)) % 5 == 0 else c('2a1408'))
    glow(img, cx, y + 4, 9, c('ffffff'), 0.4)
    _drill(img, cx, y - 6, ctx.t)
    cur = 'l0'
    for (d, k, col) in LAY:
        if km >= d:
            cur = k
            mid = {'l0': -7, 'l1': 1200, 'l2': 3900, 'l3': 5600}[k]
            ly = cy - R + R * mid / R_E_KM if mid > 0 else cy - R - 7
            label(ctx, ctx.TX[k], cx + 10, ly, col, align='l')
    ctx.text(ctx.TX['s3a'], pop_y(u, 36), GOLD, 2)
    ctx.text(f'{fmt(km * MPH)} miles' if ctx.L == 'en' else f'{fmt(km)} km', 364, WHITE, 2)

# ---------- 4: 중심 ----------
def s4(ctx):
    img, u = ctx.img, ctx.u
    img[:] = OCORR[0] * 0.25
    cx, cy = W / 2, 176
    for k in range(5):
        a0 = ctx.t * (0.5 + k * 0.15)
        for j in range(120):
            a = a0 + j / 120 * 6.283; r = 70 + k * 9 + 3 * math.sin(a * 5 + ctx.t * 2)
            put(img, cx + r * math.cos(a), cy + r * math.sin(a), OCORR[(k + j // 30) % 4])
    disc(img, cx, cy, 58, ramp('e89a30', 'ffc850', 'ffe080', 'fff0b0', 'ffffff'))
    glow(img, cx, cy, 40, c('ffffff'), 0.25)
    fill_circle(img, cx, cy, 15, c('2a4a8a')); circ(img, cx, cy, 15, c('c8f0ff')); circ(img, cx, cy, 14, c('7ab0e8'))
    draw_person(img, cx + 2 * math.sin(ctx.t), cy + 10, c('e04040'), ctx.t * 0.3, ctx.t * 0.9, 1.0, 2)
    ctx.text(ctx.TX['s4a'], pop_y(u, 36), GOLD, 2)
    if u > 0.5: ctx.text(ctx.TX['s4c'], 76, ORANGE)
    if u > 1.5: ctx.text(ctx.TX['s4d'], 94, WHITE)
    if u > 2.8: ctx.text(ctx.TX['s4e'], 372, CYAN)
    if u > 4.2: ctx.text(ctx.TX['s4f'], 394, GOLD)

SCENES = [(4, 10, s1), (10, 16, s2), (16, 22, s3), (22, 29, s4)]
SFX = [(4.0, 'rumble', 0.8), (4.0, 'whoosh', 0.5), (8.8, 'ding', 0.9), (10.0, 'whoosh', 0.6), (13.0, 'zap', 0.8), (16.0, 'rumble', 0.9),
       (19.0, 'beep', 0.7), (21.0, 'beep', 0.7), (22.0, 'boom', 0.7), (24.8, 'ding', 0.8), (26.2, 'ding', 0.8)]

SRC_EN = ['Kola Superdeep Borehole: 12,262 m (40,230 ft) true vertical depth, reached in 1989 after drilling began in 1970; 180 °C measured at about 11.9 km (Wikipedia)',
          'National Geographic: inner core about 5,200 °C (9,392 °F); pressure at the center nearly 3.6 million atmospheres', 'Earth mean radius 6,371 km (NASA); core–mantle boundary ~2,900 km deep',
          'Everest 8,848.86 m (China-Nepal survey, 2020); Challenger Deep about 10,900-11,000 m (NOAA NCEI: 10,994 ± 40 m)']
SRC_KO = ['콜라 초심층 시추공: 12,262m, 1970년 시작 1989년 도달, 약 11.9km 깊이에서 180°C (위키백과)', 'National Geographic: 내핵 약 5,200°C, 중심 압력 약 360만 기압',
          '지구 평균 반지름 6,371km (NASA), 핵-맨틀 경계 약 2,900km', '에베레스트 8,848.86m(2020 중국·네팔 측량), 챌린저 해연 약 10,900~11,000m (NOAA)']
META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'title': "What if you dug to Earth's core? We got 0.19%", 'series': 'What If', 'ep': 13,
        'hook': 'The deepest hole ever dug is 7.6 miles deep. That is only 0.19% of the way to Earth’s center.',
        'body': ['Russia’s Kola hole took 19 years and hit about 356°F (180°C) nearly 12 km down.', 'On a basketball, that hole would be a 0.009-inch scratch.',
                 'At the center it is about 9,400°F (5,200°C), the pressure is 3.6 million times air pressure, and you would weigh nothing.', 'Simplified visuals for education. All art and music are made with code.'],
        'next': 'What If #14: What if all 8 billion people stood together?', 'bonus': 'At Kola’s pace, digging to the center would take about 9,900 years.', 'question': 'How deep would you go?',
        'extra_tags': ['kola superdeep borehole', 'earth core', 'deepest hole'], 'sources': SRC_EN},
 'ko': {'channel': 'whatif_ko', 'title': '지구 중심까지 땅을 파면? 인류는 0.19%', 'series': '만약에', 'ep': 13,
        'hook': '인류가 판 가장 깊은 구멍은 12.3km. 지구 중심까지 겨우 0.19%예요.',
        'body': ['러시아 콜라 시추공은 19년이 걸렸고 약 12km 깊이에서 180°C였어요.', '농구공으로 치면 0.23mm 흠집 정도예요.',
                 '중심은 약 5,200°C, 압력은 공기의 약 360만 배, 그리고 몸무게는 0이 돼요.', '이해를 돕기 위해 단순화한 그림입니다. 그림과 음악은 모두 코드로 만들었습니다.'],
        'next': '만약에 #14 80억 명이 한곳에 모이면?', 'bonus': '콜라 속도로 중심까지 파면 약 9,900년 걸려요.', 'question': '어디까지 파 보고 싶어요?',
        'extra_tags': ['콜라시추공', '지구중심'], 'sources': SRC_KO},
}
