"""만약에 #18 — 바닷물이 다 빠지면? / What if the oceans drained?"""
import math, numpy as np
from whatif_core import *
from wlib1723 import *

N = 18
FT = 0.3048
AVG_M = 3682                 # NOAA 평균 깊이
DEEP_M = 10935               # 챌린저 해연 (NOAA)
EVEREST_M = 8849             # 에베레스트(2020 중·네팔 공동 측량)
SPARE_M = DEEP_M - EVEREST_M
VOL_KM3 = 1.335e9            # 바닷물 부피(NOAA 약 13억 3,500만 km³)
KM3_TO_MI3 = 0.239912759
NIAGARA_M3S = 2400           # 나이아가라 폭포 연평균 유량
YEAR_S = 365.25 * 86400
DRAIN_YR = VOL_KM3 * 1e9 / NIAGARA_M3S / YEAR_S        # 1,760만 년
ESB_ROOF_M = 381; LOTTE_M = 555
FACTS = {'avg_depth_m': AVG_M, 'avg_depth_ft': AVG_M / FT, 'deep_m': DEEP_M, 'deep_ft': DEEP_M / FT, 'everest_m': EVEREST_M, 'everest_ft': EVEREST_M / FT,
         'spare_m': SPARE_M, 'spare_ft': SPARE_M / FT, 'spare_mi': SPARE_M / 1609.344, 'volume_km3': VOL_KM3, 'volume_mi3': VOL_KM3 * KM3_TO_MI3,
         'niagara_drain_years': DRAIN_YR, 'avg_depth_in_esb': AVG_M / ESB_ROOF_M, 'avg_depth_in_lotte': AVG_M / LOTTE_M}
CHECKS = [f'Average ocean depth 3,682 m = {AVG_M / FT:,.0f} ft; Challenger Deep 10,935 m = {DEEP_M / FT:,.0f} ft (NOAA)',
          f'Everest 8,849 m = {EVEREST_M / FT:,.0f} ft; 10,935 - 8,849 = {SPARE_M:,} m = {SPARE_M / FT:,.0f} ft = {SPARE_M / 1609.344:.1f} miles to spare',
          f'Ocean volume ~1.335e9 km^3 = {VOL_KM3 * KM3_TO_MI3 / 1e6:,.0f} million mi^3; / Niagara 2,400 m^3/s = {DRAIN_YR / 1e6:.1f} million years',
          f'3,682 m / 381 m (Empire State roof) = {AVG_M / ESB_ROOF_M:.1f}; / 555 m (Lotte World Tower) = {AVG_M / LOTTE_M:.1f}']

TX = {
 'en': dict(h1='What if the', h2='oceans drained?', b1='Mount Everest would fit', b2='inside the deepest trench', next='Living on Mars?',
            s1a='Pull the plug!', s1b='Oceans cover 71% of Earth', s1c='Water left: {v}%',
            s2a='Average depth', s2u='ft', s2b='Nearly 10 Empire State', s2c='Buildings stacked up',
            s3a='Challenger Deep', s3d=f'{fmt(DEEP_M / FT)} ft', s3e='Everest', s3f=f'{fmt(EVEREST_M / FT)} ft', s3g=f'{fmt(SPARE_M / FT)} ft', s3b='Everest fits, with', s3c=f'{SPARE_M / 1609.344:.1f} miles to spare',
            s4a='Niagara Falls', s4b="To drain it at Niagara's pace:", s4c='{v} million years', s4d='about'),
 'ko': dict(h1='바닷물이 다', h2='빠지면?', b1='에베레스트가 통째로', b2='해구 속에 쏙 들어가요', next='화성에 살면?',
            s1a='마개를 뽑으면!', s1b='바다는 지구 표면의 71%', s1c='남은 물 {v}%',
            s2a='평균 깊이', s2u='m', s2b='롯데월드타워(555m)', s2c=f'약 {AVG_M / LOTTE_M:.1f}개를 쌓은 깊이',
            s3a='챌린저 해연', s3d=f'{fmt(DEEP_M)}m', s3e='에베레스트', s3f=f'{fmt(EVEREST_M)}m', s3g=f'{fmt(SPARE_M)}m', s3b='에베레스트를 넣어도', s3c=f'{fmt(SPARE_M)}m가 남아요',
            s4a='나이아가라로', s4b='바닷물을 다 빼려면', s4c='{v}만 년', s4d='약'),
}
TXS = {'s1a': 2, 's2a': 2, 's3a': 2, 's4a': 2, 's4c': 2}

def hook_art(ctx):
    img = ctx.img
    space_bg(img, ctx.t)
    w = 0.0
    sphere(img, W / 2, 196, 62 * (1 + 0.03 * ctx.kp), -30 - ctx.th * 22, earth_tex(w), rim=c('d8b880'), ambient=0.2)

def cta_art(ctx):
    img = ctx.img
    space_bg(img, ctx.t)
    mars(img, W / 2, 196, 56 * (1 + 0.03 * ctx.kp), -60 - ctx.u * 30)

def s1(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t)
    w = 1 - ease((u - 0.5) / 4.6)
    cx, cy, R = W / 2, 184, 62 * (1 + 0.025 * ctx.kp)
    rot = 170 - u * 12
    sphere(img, cx, cy, R, rot, earth_tex(w), rim=c('7ac8ff') if w > 0.5 else c('d8b880'), halo=c('2a5aa8') if w > 0.3 else None, ambient=0.2)
    # 빠져나가는 물방울(구 밖으로 흩어짐)
    if 0.3 < u < 5.4:
        r = np.random.default_rng(int(u * 10))
        for _ in range(26):
            a = r.random() * 6.283; d = R + 2 + r.random() * 22
            put(img, cx + d * math.cos(a), cy + d * math.sin(a), c('7ab8f0') if r.random() > 0.4 else c('bfe8ff'))
    ctx.text(ctx.TX['s1a'], pop_y(u, 40), GOLD, 2)
    ctx.text(ctx.TX['s1b'], 384)
    left = max(0, int(round(w * 100)))
    ctx.text(ctx.tx('s1c', v=left), 404, CYAN)

def _seabed_y(x):
    # 왼쪽 대륙붕 -> 비탈 -> 깊은 바닥
    if x < 36: return 120 + x * 0.15
    if x < 86: return 125 + (x - 36) / 50 * 108 + 3 * math.sin(x * 0.5)
    return 233 + 3 * math.sin(x * 0.21) + 2 * math.sin(x * 0.7)

def _boat(img, x, y, rot):
    pts = []
    for dx in range(-7, 8):
        for dy in range(0, 3):
            if abs(dx) <= 7 - dy: pts.append((dx, dy, c('d04030') if dy < 2 else c('8a2018')))
    for dy in range(-9, 0): pts.append((0, dy, c('e8e0d0')))
    for dy in range(-8, -1):
        for dx in range(1, 1 + (dy + 9) // 2): pts.append((dx, dy, c('ffffff')))
    cr, sr = math.cos(rot), math.sin(rot)
    for dx, dy, col in pts: put(img, x + dx * cr - dy * sr, y + dx * sr + dy * cr, col)

def s2(ctx):
    img, u = ctx.img, ctx.u
    p = ease((u - 0.3) / 4.2)
    sky_grad(img, c('3a6ad0'), c('b8d8f8'), 0, 100)
    rect(img, 0, 100, W, H, c('0a0f20'))
    wy = 100 + (233 - 100) * p
    for x in range(W):
        sb = _seabed_y(x)
        # 물
        top = wy + math.sin(x * 0.3 + ctx.t * 4) * 1.2
        if top < sb:
            for y in range(int(top), int(sb)):
                k = min(4, int((y - top) / 18))
                put(img, x, y, OCEAN[4 - k] if y > top + 1 else c('e8f6ff'))
        # 드러난 공기(어두운 하늘색)
        for y in range(100, int(min(top, sb))):
            f = (y - 100) / 135
            put(img, x, y, c('b8d8f8') * (1 - f) + c('7a9ac8') * f)
        # 바닥 암석(표면을 따라가는 지층)
        for y in range(int(sb), H):
            dd = y - sb
            k = 3 if dd < 2 else (2 if int(dd / 7) % 2 == 0 else 1)
            put(img, x, y, SEAB[k])
    clouds_band(img, ctx.t, 18, 70, 9.0)
    # 갈매기
    for k in range(3):
        gx = (ctx.t * (14 + k * 4) + k * 60) % (W + 20) - 10; gy = 60 + k * 9 + 2 * math.sin(ctx.t * 5 + k)
        fl = 1 if int(ctx.t * 6 + k) % 2 else -1
        for dx in (-3, -2, -1, 1, 2, 3): put(img, gx + dx, gy - (abs(dx) == 2) * fl - (abs(dx) == 3) * fl * 2 * 0 , c('ffffff'))
        put(img, gx, gy, c('ffffff'))
    motes(img, ctx.t, 50, 0, 100, W, 235, c('ffffff'), 10, -4, 3)
    # 해수면 점선(원래 높이)
    for x in range(0, W, 4): put(img, x, 100, c('ffd85a') if (x // 4 + int(ctx.t * 6)) % 2 else c('8a7a3a'))
    # 배: 물 위 -> 바닥에 얹힘
    bx = 128; by = min(wy, _seabed_y(bx)) - 1
    rot = 0.08 * math.sin(ctx.t * 3) if wy < 230 else 0.22
    _boat(img, bx, by - 2, rot)
    # 마른 대륙붕 위 펄떡이는 물고기
    for i, fx in enumerate((14, 26)):
        if wy > _seabed_y(fx) + 2:
            fy = _seabed_y(fx) - 2 - abs(math.sin(ctx.t * 8 + i)) * 4
            for dx in range(-3, 4): put(img, fx + dx, fy, c('ffb050'))
            put(img, fx + 4, fy - 1, c('ffb050')); put(img, fx + 4, fy + 1, c('ffb050')); put(img, fx - 2, fy, c('101018'))
    # 자(오른쪽)
    for k in range(0, 5):
        y = 100 + k * (133 / 4); rect(img, 170, y, 176, y + 1, c('ffffff'))
    rect(img, 173, 100, 174, 233, c('ffffff'))
    rect(img, 168, wy, 178, wy + 1, c('ff5a5a'))
    ctx.text(ctx.TX['s2a'], 34, GOLD, 2)
    depth = AVG_M * p
    val = depth / FT if ctx.L == 'en' else depth
    ctx.text(f'-{fmt(val)} {ctx.TX["s2u"]}', 76, RED, 2)
    if u > 2.4: ctx.text(ctx.TX['s2b'], 384)
    if u > 2.9: ctx.text(ctx.TX['s2c'], 404, CYAN)

SEA_Y, FLOOR_Y = 96, 248
SCALE = (FLOOR_Y - SEA_Y) / DEEP_M
def _wall_x(y, side):
    f = (y - SEA_Y) / (FLOOR_Y - SEA_Y)
    return (10 + 32 * f + 3 * math.sin(y * 0.4)) if side < 0 else (170 - 32 * f + 3 * math.sin(y * 0.37 + 1))

def s3(ctx):
    img, u = ctx.img, ctx.u
    sky_grad(img, c('0a1838'), c('3a5a9a'), 0, SEA_Y)
    stars_fade(img, ctx.t, 0.6, 7, 40, SEA_Y - 10)
    # 해구 안 공기
    for y in range(SEA_Y, H):
        f = (y - SEA_Y) / (FLOOR_Y - SEA_Y)
        img[y] = c('1e2c50') * (1 - f) + c('0a0e1c') * f
    # 해구 벽(지층)
    for y in range(SEA_Y, H):
        xl, xr = _wall_x(min(y, FLOOR_Y), -1), _wall_x(min(y, FLOOR_Y), 1)
        band = int((y - SEA_Y) / 9) % 3
        cl = [SEAB[2], SEAB[1], SEAB[2] * 0.9 + SEAB[3] * 0.1][band]
        rect(img, 0, y, xl, y + 1, cl); rect(img, xr, y, W, y + 1, cl * 0.85)
        put(img, xl, y, SEAB[4]); put(img, xr, y, SEAB[0])
    rect(img, 0, FLOOR_Y, W, H, SEAB[1]); rect(img, 0, FLOOR_Y, W, FLOOR_Y + 1, SEAB[3])
    rect(img, 0, SEA_Y - 1, 10, SEA_Y, SEAB[4]); rect(img, 170, SEA_Y - 1, W, SEA_Y, SEAB[4])
    clouds_band(img, ctx.t, 10, 80, 7.0, c('5a6a9a'))
    motes(img, ctx.t, 60, 44, SEA_Y + 4, 136, FLOOR_Y - 2, c('9aa8d0'), 4, -5, 8, 2)
    # 원래 해수면
    for x in range(0, W, 4): put(img, x, SEA_Y, c('7ab8f0') if (x // 4 + int(ctx.t * 6)) % 2 else c('2a4a7a'))
    # 에베레스트가 위에서 떨어져 바닥에 쿵(16.5초)
    h = EVEREST_M * SCALE
    t_land = 0.5
    if u < t_land: off = -(1 - (u / t_land) ** 2) * 190
    else:
        a = u - t_land; off = -abs(math.sin(a * 9)) * 6 * math.exp(-a * 5)
    mountain(img, W / 2, FLOOR_Y + off, h, 40)
    if u >= t_land:
        a = u - t_land
        r = np.random.default_rng(3)
        for k in range(40):
            vx = r.uniform(-60, 60); vy = r.uniform(-50, -10)
            x = W / 2 + vx * a; y = FLOOR_Y - 1 + vy * a + 60 * a * a
            if a < 1.5 and y < FLOOR_Y: put(img, x, y, SEAB[4] if k % 2 else SEAB[3])
        # 남는 높이 화살표
        if a > 0.6:
            top = FLOOR_Y - h
            for yy in range(int(SEA_Y + 1), int(top)):
                put(img, W / 2 + 26, yy, GOLD_A if (yy + int(ctx.t * 20)) % 4 < 2 else c('8a6a20'))
            # 남는 공간 반짝 테두리
            for xx in range(int(W / 2 - 30), int(W / 2 + 22), 2):
                put(img, xx, top - 1 if (xx // 2 + int(ctx.t * 8)) % 3 else top - 2, c('ffd85a'))
            arrow(img, W / 2 + 26, top - 2, W / 2 + 26, SEA_Y + 2, GOLD_A, 2)
            arrow(img, W / 2 + 26, SEA_Y + 2, W / 2 + 26, top - 2, GOLD_A, 2)
    # 깊이 자(왼쪽 아래 -> 위)
    for yy in range(SEA_Y, FLOOR_Y): put(img, 4, yy, c('ff7a7a'))
    ctx.text(ctx.TX['s3a'], 34, GOLD, 2)
    ctx.text(ctx.TX['s3d'], (SEA_Y + FLOOR_Y) / 2 * 1.5 + 30, (255, 122, 122), center=False, x=12)
    if u >= t_land + 0.2:
        ctx.text(ctx.TX['s3e'], (FLOOR_Y - h * 0.45) * 1.5, WHITE, center=False, x=150)
        ctx.text(ctx.TX['s3f'], (FLOOR_Y - h * 0.45) * 1.5 + 18, (200, 210, 230), center=False, x=150)
    if u > t_land + 0.8:
        ctx.text(ctx.TX['s3g'], (SEA_Y + 6) * 1.5 + 8, GOLD, center=False, x=(W / 2 + 32) * 1.5)
        ctx.text(ctx.TX['s3b'], 384); ctx.text(ctx.TX['s3c'], 404, GOLD)
GOLD_A = c('ffd85a')

def s4(ctx):
    img, u = ctx.img, ctx.u
    sky_grad(img, c('3a6ad0'), c('c8e4fa'), 0, 150)
    # 먼 숲
    for x in range(W):
        th = 140 + 4 * math.sin(x * 0.3) + 3 * math.sin(x * 0.11)
        rect(img, x, th, x + 1, 150, c('2a5a3a'))
    # 협곡 공기 + 먼 절벽(오른쪽)
    EDGE, FW = 70, 30
    for y in range(150, 246):
        f = (y - 150) / 96; img[y, EDGE:] = c('c8e4fa') * (1 - f) + c('8ab4d8') * f
    for y in range(176, 246):
        xr = 166 + 3 * math.sin(y * 0.4)
        rect(img, xr, y, W, y + 1, c('6a5a4a') if (y // 6) % 2 else c('5a4a3a'))
    rect(img, 160, 170, W, 176, c('5a7a4a'))
    # 위 강(왼쪽 고원) + 절벽 면
    rect(img, 0, 150, EDGE, 160, OCEAN[3]); rect(img, 0, 160, EDGE, 168, c('6a5a4a'))
    for x in range(0, EDGE, 5): put(img, (x + int(ctx.t * 30)) % EDGE, 152 + (x // 5) % 3 * 2, c('e8f6ff'))
    for y in range(168, 246):
        rect(img, 0, y, EDGE, y + 1, c('6a5a4a') if (y // 6) % 2 else c('5a4a3a'))
    # 떨어지는 물(가장자리에서 둥글게 넘어가며 아래로 흐름)
    for y in range(150, 246):
        lip = max(0, 8 - (y - 150)) if y < 158 else 0
        for x in range(EDGE - 2, EDGE + FW - lip // 2):
            ph = (y * 0.25 - ctx.t * 14 + x * 1.7) % 6
            col = c('f4fbff') if ph < 1.2 else (c('9ad0f4') if ph < 3.4 else c('5aa0dc'))
            put(img, x + (8 - lip) * 0 + max(0, 6 - (y - 150)) * 0.6, y, col)
    # 아래 웅덩이 + 물보라
    rect(img, 0, 246, W, H, OCEAN[2]); rect(img, 0, 246, W, 248, c('bfe8ff'))
    r = np.random.default_rng(int(ctx.t * 12))
    for _ in range(80):
        x = EDGE - 14 + r.random() * (FW + 28); y = 246 - r.random() * 28
        put(img, x, y, c('ffffff') if r.random() > 0.5 else c('d8ecf8'))
    for x in range(0, W, 7): put(img, (x + int(ctx.t * 10)) % W, 252 + (x // 7) % 4 * 3, c('6ab4ec'))
    # 작은 지구(바다 줄어듦) — 오른쪽
    p = ease((u - 0.6) / 4.6)
    sphere(img, 132, 206, 18, -20 - ctx.t * 20, earth_tex(1 - p), ambient=0.25)
    ctx.text(ctx.TX['s4a'], 34, GOLD, 2)
    ctx.text(ctx.TX['s4b'], 92, WHITE)
    yrs = DRAIN_YR * p
    if ctx.L == 'en': s = ctx.tx('s4c', v=f'{yrs / 1e6:.0f}')
    else: s = ctx.tx('s4c', v=fmt(round(yrs / 1e6) * 100))
    ctx.text(ctx.TX['s4d'], 364, (190, 190, 220))
    ctx.text(s, 386, RED if p < 0.99 else GOLD, 2)

SCENES = [(4, 10, s1), (10, 16, s2), (16, 22, s3), (22, 29, s4)]
SFX = [(0.0, 'whoosh', 0.6), (4.0, 'whoosh', 1.0), (4.5, 'splash', 1.0), (10.0, 'rumble', 0.8), (14.5, 'tick', 1.0),
       (16.5, 'boom', 1.0), (17.5, 'ding', 0.6), (22.0, 'splash', 1.0), (27.0, 'ding', 0.8)]

SRC_EN = ['NOAA Ocean Service: average ocean depth about 3,682 m (12,080 ft); Challenger Deep about 10,935 m (35,876 ft)',
          'Mount Everest 8,848.86 m (2020 China-Nepal survey); Niagara Falls average flow about 2,400 m^3/s',
          'NOAA: total ocean volume about 1.335 billion km^3 (about 321 million cubic miles); oceans cover about 71% of Earth; the mid-ocean ridge is about 90% underwater']
SRC_KO = ['NOAA: 바다 평균 깊이 약 3,682m, 챌린저 해연 약 10,935m', '에베레스트 8,848.86m(2020 중국·네팔 공동 측량), 나이아가라 폭포 평균 유량 약 2,400m³/s',
          'NOAA: 바닷물 전체 부피 약 13억 3,500만 km³, 바다는 지구 표면의 약 71%']
META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'title': 'What if the oceans drained? 35,876 ft deep', 'series': 'What If', 'ep': 18,
        'hook': 'Drain every ocean and the seafloor appears: average depth 12,080 ft, and a trench deep enough to swallow Mount Everest.',
        'body': ['The deepest spot, Challenger Deep, is about 35,876 ft down.',
                 f'Drop Everest in and its peak would still be {SPARE_M / 1609.344:.1f} miles below sea level.',
                 f'Draining it all at Niagara Falls’ average rate would take about {DRAIN_YR / 1e6:.0f} million years.',
                 'Simplified visuals for education. All art and music are made with code.'],
        'next': 'What If #19: What if you lived on Mars?', 'bonus': 'The longest mountain range on Earth, the mid-ocean ridge, is about 90% underwater.',
        'question': 'What would you explore first?', 'extra_tags': ['oceans drained', 'challenger deep', 'mariana trench'], 'sources': SRC_EN},
 'ko': {'channel': 'whatif_ko', 'title': '바닷물이 다 빠지면? 깊이 10,935m', 'series': '만약에', 'ep': 18,
        'hook': '바닷물을 다 빼면 바다 밑이 드러나요. 평균 깊이 3,682m, 가장 깊은 곳엔 에베레스트가 통째로 들어가요.',
        'body': ['가장 깊은 챌린저 해연은 약 10,935m예요.', f'에베레스트(8,849m)를 넣어도 꼭대기 위로 {fmt(SPARE_M)}m가 남아요.',
                 f'나이아가라 폭포 평균 유량으로 다 빼려면 약 {fmt(round(DRAIN_YR / 1e6) * 100)}만 년이 걸려요.',
                 '이해를 돕기 위해 단순화한 그림입니다. 그림과 음악은 모두 코드로 만들었습니다.'],
        'next': '만약에 #19 화성에서 살면?', 'bonus': '지구에서 가장 긴 산맥인 해령은 약 90%가 바닷속에 있어요.',
        'question': '바다 밑에서 제일 먼저 가 보고 싶은 곳은?', 'extra_tags': ['바닷물이빠지면', '마리아나해구'], 'sources': SRC_KO},
}
