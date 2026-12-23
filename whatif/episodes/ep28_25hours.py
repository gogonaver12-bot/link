"""만약에 #28 — 하루가 25시간이면? / What if a day were 25 hours?"""
import math, numpy as np
from whatif_core import *
from kit2430 import *

N = 28
LOD_MEAS = 1.78                                   # ms/100년, 실제 측정 평균(Stephenson 외 2016)
LOD_TIDE = 2.3                                    # ms/100년, 조석 마찰만 계산한 값
HOUR_MS = 3600 * 1000
YRS_MEAS = HOUR_MS / LOD_MEAS * 100               # 약 2억 년
YRS_TIDE = HOUR_MS / LOD_TIDE * 100               # 약 1.6억 년
SLOWER = 1 - 24 / 25                              # 자전 4% 느리게
YEAR_D = 365.2422
YEAR_25 = YEAR_D * 24 / 25                        # 약 350.6일
DINO_DAY_H = 23.5; DINO_YEAR_D = 372              # de Winter 외 2020(7천만 년 전 조개 화석)
MOON_CM = 3.8                                     # 달이 멀어지는 속도 cm/년(레이저 측정)
FACTS = {'lod_ms_per_century_measured': LOD_MEAS, 'lod_ms_per_century_tidal': LOD_TIDE, 'years_to_plus_1h_measured': YRS_MEAS, 'years_to_plus_1h_tidal': YRS_TIDE,
         'spin_slower_fraction': SLOWER, 'days_per_year_if_25h': YEAR_25, 'dino_day_h': DINO_DAY_H, 'dino_year_days': DINO_YEAR_D}
CHECKS = [f'1 hour = 3,600,000 ms; at 1.78 ms per century -> 3,600,000/1.78 = {HOUR_MS / LOD_MEAS:,.0f} centuries = {YRS_MEAS / 1e6:.0f} million years',
          f'At the tidal-only rate 2.3 ms per century -> {YRS_TIDE / 1e6:.0f} million years (so roughly 150-200 million years, assuming a steady rate)',
          f'25 h day means spinning 24/25 as fast = {SLOWER * 100:.0f}% slower',
          f'Same year length: 365.2422 days * 24 h / 25 h = {YEAR_25:.1f} days',
          f'70 million years ago: about {DINO_YEAR_D} days per year -> 365.2422*24/{DINO_YEAR_D} = {YEAR_D * 24 / DINO_YEAR_D:.2f} h per day (de Winter et al. 2020)']

TX = {
 'en': dict(h1='What if a day', h2='were 25 hours?', b1="Earth's spin would need about", b2='200 million years to slow down', next='Live on the ISS?',
            s1a='+1 hour a day', s1b='Earth would have to spin', s1c=f'{SLOWER * 100:.0f}% slower than today',
            s2a='200M years', s2b="The Moon's tides brake Earth", s2c=f'Days grow ~{LOD_MEAS:.1f} ms per century', s2d='{y} years',
            s3a='70M years ago', s3b=f'Dinosaur days were ~{DINO_DAY_H} hours', s3c=f'with {DINO_YEAR_D} days in a year',
            s4a='351-day years', s4b='Same orbit, longer days:', s4c='365 × 24 ÷ 25 ≈ 351 days', s4d='{d} days'),
 'ko': dict(h1='하루가', h2='25시간이면?', b1='지구가 그만큼 느려지려면', b2='약 2억 년이 걸려요', next='우주정거장 생활?',
            s1a='하루 +1시간', s1b='지구가 지금보다', s1c=f'{SLOWER * 100:.0f}% 느리게 돌아야 해요',
            s2a='약 2억 년', s2b='달이 만드는 밀물이 브레이크', s2c=f'100년에 약 {LOD_MEAS:.1f}ms씩 길어져요', s2d='{y}년',
            s3a='7천만 년 전', s3b=f'공룡 시대 하루는 약 {DINO_DAY_H}시간', s3c=f'1년은 {DINO_YEAR_D}일이었어요',
            s4a='1년이 351일', s4b='공전은 그대로, 하루만 길어지면', s4c='365 × 24 ÷ 25 ≈ 351일', s4d='{d}일'),
}

def dial(img, cx, cy, R, marks, t, extra=0.0, spin=1.0):
    """시간 원판: marks칸, 마지막 칸(추가 1시간)은 금색으로 extra만큼."""
    ellipse(img, cx, cy, R + 3, R + 3, c('c8a040'), outline=OUT)
    ellipse(img, cx, cy, R + 1, R + 1, c('8a6a20'))
    X = XX + 0.5 - cx; Y = YY + 0.5 - cy
    rr = np.hypot(X, Y); ang = (np.degrees(np.arctan2(X, -Y)) + 360) % 360
    m = rr <= R
    img[m] = c('f4f0e0'); img[m & (rr > R - 3)] = c('e0d8c0')
    if extra > 0:
        sl = 360 / marks
        em = m & (ang >= 360 - sl * extra)
        img[em] = c('ffd85a'); img[em & (rr > R - 3)] = c('e8b030')
    for k in range(marks):
        a = math.radians(k / marks * 360)
        for d in range(int(R - 6), int(R - 1)):
            put(img, cx + d * math.sin(a), cy - d * math.cos(a), OUT if k % 6 == 0 else c('6a6050'))
    a = t * spin
    line(img, cx, cy, cx + R * 0.82 * math.sin(a), cy - R * 0.82 * math.cos(a), c('d02a2a'), 1)
    line(img, cx, cy, cx + R * 0.5 * math.sin(a / 12), cy - R * 0.5 * math.cos(a / 12), c('2a2a3a'), 2)
    ellipse(img, cx, cy, 2, 2, OUT)

def hook_art(ctx):
    img, th = ctx.img, ctx.th
    space_bg(img, th, 0.0); stars(img, th, 40, seed=2)
    globe(img, 90, 186, 60, 20 + th * 45, t=th * 3, clouds=True)
    dial(img, 90, 186, 38, 25, th, extra=1.0, spin=2 * math.pi)
    pulse = 0.5 + 0.5 * math.sin(th * 2 * math.pi * 2)
    X = XX + 0.5 - 90; Y = YY + 0.5 - 186
    ang = (np.degrees(np.arctan2(X, -Y)) + 360) % 360; rr = np.hypot(X, Y)
    wm = (rr <= 38) & (rr > 6) & (ang >= 360 - 360 / 25)
    img[wm] = img[wm] * (1 - 0.5 * pulse) + c('fff6c0') * 0.5 * pulse
    for k in range(8):   # 금색 반짝이가 원판 둘레를 돎
        a = th * 2 + k * math.pi / 4
        sparkle(img, 90 + 46 * math.sin(a), 186 - 46 * math.cos(a), th * 6 + k, c('ffd85a'))
    ttext(ctx.lay, '25', (186 - 31) * 1.5 - 8, (150, 100, 10), outline=(255, 240, 180))

def cta_art(ctx):
    img, th = ctx.img, ctx.th
    space_bg(img, th, 0.0); stars(img, th, 30, seed=4)
    globe(img, 90, 300, 110, 20 + th * 8, t=th)
    iss(img, 90 + 50 * math.sin(th * 0.8), 170, th)

def iss(img, cx, cy, t, s=1):
    """ISS 옆모습: 가운데 몸통 + 태양전지판 8장."""
    rect(img, cx - 14 * s, cy - 1 * s, cx + 14 * s, cy + 2 * s, c('c8c8d0'))
    rect(img, cx - 6 * s, cy - 3 * s, cx + 6 * s, cy + 4 * s, c('e8e8ec')); rect(img, cx - 6 * s, cy + 2 * s, cx + 6 * s, cy + 4 * s, c('a8a8b4'))
    for k, dx in enumerate((-22, -16, 10, 16)):
        for sy in (-1, 1):
            y0 = cy + (sy * 3 - (8 if sy < 0 else 0)) * s
            rect(img, cx + dx * s, y0, cx + (dx + 5) * s, y0 + 8 * s, c('2a3a8a'))
            rect(img, cx + dx * s, y0, cx + (dx + 5) * s, y0 + 1 * s, c('6a8ad8'))
            for yy in range(0, 8, 2): rect(img, cx + dx * s, y0 + yy * s, cx + (dx + 5) * s, y0 + yy * s + 1, c('1a2a6a'))
            outline_out(img, (XX >= cx + dx * s) & (XX < cx + (dx + 5) * s) & (YY >= y0) & (YY < y0 + 8 * s), OUT)
    rect(img, cx - 26 * s, cy, cx + 26 * s, cy + 1 * s, c('8a8a94'))
    if int(t * 3) % 2 == 0: put(img, cx + 6 * s, cy - 3 * s, c('ff3030'))

def s1(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t, 0.0); stars(img, ctx.t, 40, seed=3)
    g = ease((u - 0.6) / 1.6)
    marks = 24 if g < 0.5 else 25
    globe(img, 90, 186, 60, 20 + ctx.t * 15 * (1 - SLOWER * g), t=ctx.t)
    dial(img, 90, 186, 40, marks, ctx.t, extra=g if marks == 25 else 0, spin=math.pi / 2)
    ctx.text(ctx.TX['s1a'], 40, GOLD, 2)
    ctx.text(f'{24 + g:.1f} h', 92, CYAN)
    if u > 2.0: ctx.text(ctx.TX['s1b'], 384); ctx.text(ctx.TX['s1c'], 404, GOLD)

def tidal_globe(img, cx, cy, R, rot, t, bulge, ang):
    ca, sa = math.cos(ang), math.sin(ang)
    X = XX + 0.5 - cx; Y = YY + 0.5 - cy
    xr = X * ca + Y * sa; yr = -X * sa + Y * ca
    k = (xr / (R * (1 + bulge))) ** 2 + (yr / (R * (1 - bulge * 0.3))) ** 2
    m = k <= 1
    img[m] = c('2a78c8'); img[m & (k > 0.88)] = c('6ab4ec'); edge_of(img, m, c('8ad0ff'))
    globe(img, cx, cy, R, rot, t=t, clouds=False)

def s2(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t, 0.3)
    cx, cy = 74, 178
    a = ctx.t * 0.5
    lead = 0.35                                    # 지구가 도는 탓에 부푼 바다가 달보다 앞섬
    tidal_globe(img, cx, cy, 38, 20 + ctx.t * 40, ctx.t, 0.2, a + lead)
    mx, my = cx + 88 * math.cos(a), cy + 88 * math.sin(a) * 0.6
    ring(img, cx, cy, 0, c('000000'))
    for k in range(0, 360, 8):
        put(img, cx + 88 * math.cos(math.radians(k)), cy + 88 * 0.6 * math.sin(math.radians(k)), c('2a3a6a'))
    moon(img, mx, my, 8, seed=3)
    # 브레이크 화살표(자전 반대 방향 곡선)
    for k in range(22):
        ang = math.radians(150 + k * 4)
        if (k + int(ctx.t * 8)) % 3 == 0: continue
        for d in (50, 51): put(img, cx + d * math.cos(ang), cy + d * math.sin(ang), c('ff5a5a'))
    ang = math.radians(150); arrow(img, cx + 50 * math.cos(ang + 0.25), cy + 50 * math.sin(ang + 0.25), cx + 50 * math.cos(ang), cy + 50 * math.sin(ang), c('ff5a5a'), 4)
    ctx.text('BRAKE' if ctx.L == 'en' else '브레이크', (cy - 52) * 1.5 - 18, RED, center=False, x=(cx - 62) * 1.5)
    yrs = YRS_MEAS * ease((u - 0.3) / 4.5)
    ctx.text(ctx.TX['s2a'], 40, GOLD, 2)
    ctx.text(ctx.tx('s2d', y=f'{yrs:,.0f}' if ctx.L == 'en' else f'{yrs:,.0f}'), 92, CYAN)
    ctx.text(ctx.TX['s2b'], 384); ctx.text(ctx.TX['s2c'], 404, GOLD)

REX = ["..............oooooooo....",
       ".............oggggggggo...",
       "............oggggwegggo...",
       "............ogggggggggoo..",
       "............ogggggggggggo.",
       "............oggggllwwwwwo.",
       "............ogggglloooooo.",
       "...........oggggglo.......",
       "oo........oggggglllo......",
       "ogo......ogggggglllo.oo...",
       ".ogo....ogggggggllllogo...",
       "..oggoooggggggggllllo.o...",
       "...ogggggggggggglllo......",
       "....oddggggggggglllo......",
       ".....ooddgggggggllo.......",
       ".......oodggoddgo........."]
LEGS = [["........ogo..ogo..........", "........ogo..ogo..........", ".......oggo..oggo.........", ".......oooo..oooo........."],
        [".......ogo....ogo.........", "......ogo.....ogo.........", ".....oggo.....oggo........", ".....oooo.....oooo........"]]
REXC = {'o': c('10180e'), 'g': c('4a9a3a'), 'd': c('2a6a24'), 'l': c('b8d890'), 'w': c('ffffff'), 'e': c('10100a')}
def rex(img, x, y, fr, s=2):
    rows = REX + LEGS[fr]
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch != '.': rect(img, x + i * s, y + j * s, x + (i + 1) * s, y + (j + 1) * s, REXC[ch])

def s3(ctx):
    img, u = ctx.img, ctx.u
    # 쥐라기 하늘·화산·고사리
    vgrad(img, smooth_cols([c('3a2a5a'), c('a85a4a'), c('f0a860')], 14), 0, 226)
    sun(img, 140, 150, 12, ctx.t)
    poly(img, [(0, 226), (30, 170), (44, 168), (80, 226)], c('3a2a2a'), outline=OUT)
    rect(img, 30, 168, 45, 172, c('ff6a20'))
    for k in range(8):   # 연기
        sy = 160 - ((ctx.t * 14 + k * 9) % 70); sx = 38 + math.sin(ctx.t + k) * 4 + (160 - sy) * 0.2
        ellipse(img, sx, sy, 4 + (160 - sy) * 0.06, 3 + (160 - sy) * 0.05, c('5a4a4a'))
    rect(img, 0, 226, W, H, c('3a5a20')); rect(img, 0, 226, W, 228, c('6a8a30'))
    r = np.random.default_rng(3)
    for k in range(9):   # 고사리
        fx = (r.random() * W + 0) ; fy = 228 + r.random() * 8
        for j in range(5):
            line(img, fx, fy, fx - 6 + j * 3, fy - 10 - abs(j - 2) * -2 + math.sin(ctx.t * 2 + k) * 1, c('2a6a1a'))
    x = (ctx.t * 22) % (W + 70) - 60
    rex(img, x, 186, int(ctx.t * 4) % 2, 2)
    # 시계 23.5
    dial(img, 150, 96, 16, 24, ctx.t, extra=0, spin=math.pi)
    ctx.text(ctx.TX['s3a'], 40, GOLD, 2)
    ctx.text('23.5 h', 116 * 1.5, WHITE, center=False, x=150 * 1.5 - 24)
    ctx.text(ctx.TX['s3b'], 384); ctx.text(ctx.TX['s3c'], 404, CYAN)

def s4(ctx):
    img, u = ctx.img, ctx.u
    vgrad(img, smooth_cols([c('0e1028'), c('16183a'), c('1e2248')], 10), 0, H)
    stars(img, ctx.t, 40, seed=6)
    d = YEAR_D - (YEAR_D - YEAR_25) * ease((u - 0.4) / 3.5)
    # 달력 더미: 페이지가 계속 넘어감
    cx, cy = 90, 176
    for k in range(4, 0, -1):
        rect(img, cx - 40 + k * 2, cy - 36 + k * 2, cx + 40 + k * 2, cy + 40 + k * 2, c('c8c0b0'))
    rect(img, cx - 40, cy - 36, cx + 40, cy + 40, c('f4f0e8')); rect(img, cx - 40, cy - 36, cx + 40, cy - 20, c('d83a3a'))
    outline_out(img, (XX >= cx - 40) & (XX < cx + 40) & (YY >= cy - 36) & (YY < cy + 40), OUT)
    for k in (-24, 0, 24): rect(img, cx + k - 2, cy - 42, cx + k + 2, cy - 30, c('3a3a44'))
    flip = (ctx.t * 3) % 1
    fh = int(56 * (1 - flip))
    rect(img, cx - 40, cy - 20, cx + 40, cy - 20 + max(1, 56 - fh), c('e4ddd0'))
    line(img, cx - 40, cy - 20 + 56 - fh, cx + 39, cy - 20 + 56 - fh, c('9a948a'))
    for j in range(4):
        for i in range(7):
            put(img, cx - 33 + i * 11, cy - 10 + j * 12, c('8a8478')); put(img, cx - 32 + i * 11, cy - 10 + j * 12, c('8a8478'))
    ctx.text(ctx.TX['s4a'], 40, GOLD, 2)
    ttext(ctx.lay, f'{d:.0f}', (cy - 6) * 1.5, (200, 40, 40), scale=2, outline=(244, 240, 232))
    ttext(ctx.lay, 'days' if ctx.L == 'en' else '일', (cy + 22) * 1.5, (90, 80, 70), outline=(244, 240, 232))
    ctx.text(ctx.TX['s4b'], 384); ctx.text(ctx.TX['s4c'], 404, GOLD)

SCENES = [(4, 10, s1), (10, 16, s2), (16, 22, s3), (22, 29, s4)]
SFX = [(4.0, 'tick', 1.0), (5.0, 'ding', 0.7), (10.0, 'whoosh', 0.7), (12.0, 'rumble', 0.5), (16.0, 'boom', 0.7), (18.0, 'rumble', 0.4), (22.0, 'tick', 0.9), (24.0, 'tick', 0.8), (26.0, 'ding', 0.7)]

SRC_EN = ['Stephenson et al. 2016 (Proc. R. Soc. A): day length grows about 1.8 ms per century on average (tidal friction alone: about 2.3 ms)',
          'de Winter et al. 2020 (AGU Paleoceanography & Paleoclimatology): 70 million years ago a year had 372 days and a day about 23.5 hours',
          'Lunar laser ranging: the Moon moves away about 3.8 cm per year as tides slow Earth’s spin']
SRC_KO = ['Stephenson 외 2016(영국 왕립학회보 A): 하루 길이는 100년에 평균 약 1.8ms씩 길어짐(조석 마찰만으로는 약 2.3ms)',
          'de Winter 외 2020(미국지구물리학회지): 7천만 년 전 1년은 372일, 하루는 약 23.5시간',
          '달 레이저 거리 측정: 밀물이 지구 자전을 늦추면서 달은 해마다 약 3.8cm씩 멀어짐']
META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'title': 'What if a day were 25 hours? 200 million years away', 'series': 'What If', 'ep': 28,
        'hook': 'Wish you had one more hour every day? Earth is working on it, but it needs about 200 million years.',
        'body': [f'A 25-hour day means Earth spinning {SLOWER * 100:.0f}% slower.', 'The Moon’s tides act like a brake: days grow about 1.8 ms per century, so one extra hour would take roughly 150-200 million years if that rate held.',
                 'Going back, dinosaurs 70 million years ago had about 23.5-hour days and 372-day years. With 25-hour days, a year would have about 351 days.', 'Simplified visuals for education. All art and music are made with code.'],
        'next': 'What If #29: What if you lived on the ISS?', 'bonus': 'The Moon drifts about 3.8 cm farther away every year.', 'question': 'What would you do with the extra hour?',
        'extra_tags': ['25 hour day', 'earth rotation', 'day length'], 'sources': SRC_EN},
 'ko': {'channel': 'whatif_ko', 'title': '하루가 25시간이면? 약 2억 년 걸려요', 'series': '만약에', 'ep': 28,
        'hook': '하루에 1시간만 더 있었으면? 지구가 실제로 하고 있지만, 약 2억 년이 걸려요.',
        'body': [f'하루 25시간이 되려면 지구가 {SLOWER * 100:.0f}% 느리게 돌아야 해요.', '달이 만드는 밀물이 브레이크처럼 작용해 하루가 100년에 약 1.8ms씩 길어져요. 이 속도가 이어지면 1시간 늘어나는 데 약 1.5억~2억 년.',
                 '거꾸로 7천만 년 전 공룡 시대엔 하루 약 23.5시간, 1년 372일이었어요. 하루 25시간이면 1년은 약 351일.', '이해를 돕기 위해 단순화한 그림입니다. 그림과 음악은 모두 코드로 만들었습니다.'],
        'next': '만약에 #29 우주정거장에서 살면?', 'bonus': '달은 해마다 약 3.8cm씩 멀어지고 있어요.', 'question': '1시간이 더 생기면 뭘 할 건가요?',
        'extra_tags': ['하루25시간', '지구자전'], 'sources': SRC_KO},
}
