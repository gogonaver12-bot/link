"""만약에 #14 — 80억 명이 한곳에 모이면? / What if all 8 billion people stood together?"""
import math, numpy as np
from whatif_core import *
from kit1016 import *
from render_whatif import SHIRT

N = 14
POP = 8.2e9                         # 세계 인구 (UN WPP 2024: 8.2 billion)
DENS = 2.0                          # 1 m²에 2명 (서서 붐비는 정도)
AREA_KM2 = POP / DENS / 1e6         # 4,100 km²
SIDE_KM = math.sqrt(AREA_KM2)       # 64.0 km
LAND_KM2 = 148.94e6                 # 지구 육지 면적 km²
LAND_PCT = AREA_KM2 / LAND_KM2 * 100
SEOUL_KM2 = 605.2                   # 서울 면적 km²
WALK_KMH = 5.0
WALK_H = SIDE_KM / WALK_KMH         # 12.8 h
SHOULDER_M = 0.5                    # 한 사람 어깨 폭 약 0.5 m (가정)
LINE_KM = POP * SHOULDER_M / 1000   # 410만 km
MOON_KM = 384400
MOON_X = LINE_KM / MOON_KM          # 10.7
SQFT = 10.7639
FACTS = {'population': POP, 'area_km2': AREA_KM2, 'area_sqmi': AREA_KM2 / 2.58999, 'side_km': SIDE_KM, 'side_mi': SIDE_KM * MPH,
         'land_pct': LAND_PCT, 'seoul_x': AREA_KM2 / SEOUL_KM2, 'walk_hours': WALK_H, 'line_km': LINE_KM, 'moon_distances': MOON_X,
         'sqft_per_person': 1 / DENS * SQFT, 'walk_mph': WALK_KMH * MPH, 'rhode_island_ratio': AREA_KM2 / 4001, 'jeju_ratio': AREA_KM2 / 1850}
CHECKS = [f'8.2e9 people / 2 per m^2 = {AREA_KM2:,.0f} km^2 -> square side sqrt = {SIDE_KM:.1f} km ({SIDE_KM * MPH:.1f} mi)',
          f'{AREA_KM2:,.0f} km^2 / 148.94 million km^2 of land = {LAND_PCT:.4f}%', f'{AREA_KM2:,.0f} / Seoul 605.2 km^2 = {AREA_KM2 / SEOUL_KM2:.1f}x',
          f'Walking {SIDE_KM:.1f} km at 5 km/h ({WALK_KMH * MPH:.1f} mph) = {WALK_H:.1f} h',
          f'Line at 0.5 m per person: 8.2e9 x 0.5 m = {LINE_KM:,.0f} km = {MOON_X:.1f} x the Moon distance (384,400 km)',
          f'0.5 m^2 each = {0.5 * SQFT:.1f} sq ft', f'Rhode Island total area 4,001 km^2 -> {AREA_KM2 / 4001:.2f}x; Jeju 1,850 km^2 -> {AREA_KM2 / 1850:.1f}x']

TX = {
 'en': dict(h1='What if everyone', h2='stood together?', b1='8.2 billion people fit in', b2='a square 40 miles wide', next='Dino rock hits?',
            s1a='Squeeze in', s1c='Each person gets 5 sq ft', s1s='40 miles', s1d='All of humanity',
            s2a='Walk across?', s2h='{h} hours', s2c='at 5 km/h (3.1 mph), nonstop', s2w='40 mi',
            s3a='From space', s3p='0.003%', s3c="of Earth's land", s3z='ZOOM',
            s4a='Line them up', s4s='Shoulder to shoulder', s4x='{x}x', s4c='the distance to the Moon', s4e='EARTH', s4m='MOON'),
 'ko': dict(h1='80억 명이', h2='한곳에 모이면?', b1='한 변 64km 정사각형에', b2='다 들어가요', next='공룡 소행성이?',
            s1a='빽빽하게', s1c='1m²에 2명씩 서면', s1s='64km', s1d='서울의 약 6.8배',
            s2a='걸어서 건너면?', s2h='약 {h}시간', s2c='시속 5km로 쉬지 않고', s2w='64km',
            s3a='우주에서 보면', s3p='0.003%', s3c='지구 육지 중 이만큼', s3z='확대',
            s4a='한 줄로 서면', s4s='어깨를 붙여 한 줄로', s4x='{x}배', s4c='달까지 거리와 비교', s4e='지구', s4m='달'),
}

CR = np.random.default_rng(14)
_CP = np.array([c('d84a4a'), c('3a6ad0'), c('e8b830'), c('3a9a50'), c('e8e0d0'), c('8a4ac0'), c('e07a30'), c('4ab0c0')])
_cells = CR.integers(0, len(_CP), size=(H // 3 + 4, W // 3 + 4))
_bob = CR.random((H // 3 + 4, W // 3 + 4))
def _crowd(t):
    out = np.zeros((H + 6, W + 6, 3)); out[:] = c('24402a')
    ys, xs = np.mgrid[0:H + 6, 0:W + 6]
    cy_, cx_ = ys // 3, (xs + (ys // 3) % 2) // 3
    lx, ly = (xs + (ys // 3) % 2) % 3, ys % 3
    sh = _CP[_cells[cy_ % _cells.shape[0], cx_ % _cells.shape[1]]]
    body = (ly >= 1)
    out[body] = sh[body]
    out[(ly == 2) & body] = sh[(ly == 2) & body] * 0.72
    bob = _bob[cy_ % _bob.shape[0], cx_ % _bob.shape[1]]
    hx = np.where(np.sin(t * 6 + bob * 40) > 0.6, 0, 1)
    head = (ly == 1) & (lx == hx)
    out[head] = c('2a1a10')
    return out
_CROWD_CACHE = {}
def carpet(img, x0, y0, x1, y1, t, dim=1.0):
    x0, y0, x1, y1 = int(max(0, x0)), int(max(0, y0)), int(min(W, x1)), int(min(H, y1))
    if x0 >= x1 or y0 >= y1: return
    k = int(t * 8) % 16
    if k not in _CROWD_CACHE: _CROWD_CACHE[k] = _crowd(k / 8)
    img[y0:y1, x0:x1] = _CROWD_CACHE[k][y0:y1, x0:x1] * dim

def person_top(img, x, y, shirt, s=2, ph=0.0):
    """위에서 본 사람: 어깨(옷) + 머리."""
    b = int(round(math.sin(ph) * 0.6))
    rect(img, x - 2 * s, y - s + b, x + 2 * s, y + s + b, shirt); rect(img, x - 2 * s, y + s * 0.5 + b, x + 2 * s, y + s + b, shirt * 0.7)
    fill_circle(img, x, y + b, s * 1.1, c('2a1a10')); put(img, x - s * 0.4, y - s * 0.4 + b, c('5a3a20'))

# ---------- 훅 ----------
def hook_art(ctx):
    img, th = ctx.img, ctx.th
    img[:] = c('1a3a1a')
    for y in range(0, H, 6):
        for x in range((y // 6) % 2 * 3, W, 6): put(img, x, y, c('22482a'))
    s = 66 + 3 * ctx.kp; cx, cy = W / 2, 182
    carpet(img, cx - s, cy - s, cx + s, cy + s, th)
    for k in range(int(-s), int(s), 2):
        put(img, cx + k, cy - s - 1, c('ff5a5a')); put(img, cx + k, cy + s, c('ff5a5a')); put(img, cx - s - 1, cy + k, c('ff5a5a')); put(img, cx + s, cy + k, c('ff5a5a'))
    for i in range(7):
        for j in range(7):
            x = cx - 30 + i * 10 + (j % 2) * 5; y = cy - 30 + j * 10
            person_top(img, x, y, SHIRT[(i * 3 + j) % 4], 2, th * 6 + i + j)

def cta_art(ctx):
    img = ctx.img
    space_bg(img, ctx.th, 0.6)
    globe(img, W / 2 - 14, 214, 40 * (1 + 0.03 * ctx.kp), 100 + ctx.th * 20, t=ctx.th)
    a = (ctx.th % 2.4) / 2.4
    ax, ay = 160 - a * 40, 110 + a * 40
    for k in range(1, 26): put(img, ax + k * 0.9, ay - k * 0.9, c('ffd040') if k < 8 else (c('ff7a20') if k < 16 else c('7a2a10')))
    asteroid(img, ax, ay, 7, ctx.th * 3)

# ---------- 1: 확대 → 축소 ----------
def _cnt(ctx, n):
    if ctx.L == 'en':
        if n < 1e6: return fmt(n)
        if n < 1e9: return f'{n / 1e6:.0f} million'
        return f'{n / 1e9:.1f} billion'
    if n < 1e4: return fmt(n) + '명'
    if n < 1e8: return f'{n / 1e4:,.0f}만 명'
    return f'{n / 1e8:.0f}억 명'

def s1(ctx):
    img, u = ctx.img, ctx.u
    img[:] = c('1a3a1a')
    p = max(0.0, min(1.0, (u - 0.3) / 4.6))
    view_m = 3 * (SIDE_KM * 1000 / 3) ** p          # 보이는 한 변(m)
    cx, cy, side = W / 2, 170, 136
    ppm = side / view_m
    x0, y0 = cx - side / 2, cy - side / 2
    if ppm > 11:
        sp = 1 / math.sqrt(DENS) * ppm
        n = int(side / sp) + 2
        for i in range(n):
            for j in range(n):
                x = x0 + (i + 0.5 + (j % 2) * 0.5) * sp; y = y0 + (j + 0.5) * sp
                if x0 <= x <= x0 + side and y0 <= y <= y0 + side:
                    person_top(img, x, y, _CP[(i * 7 + j * 3) % 8], max(1.5, min(4, sp / 6)), ctx.t * 5 + i * 1.3 + j)
        if ppm > 18:
            q = ppm
            for k in range(int(q)): put(img, x0 + 4 + k, y0 + 4, c('ffffff')); put(img, x0 + 4 + k, y0 + 4 + q, c('ffffff'))
            for k in range(int(q)): put(img, x0 + 4, y0 + 4 + k, c('ffffff')); put(img, x0 + 4 + q, y0 + 4 + k, c('ffffff'))
            label(ctx, '1 m', x0 + 4 + q / 2, y0 + q + 12, WHITE)
    else:
        carpet(img, x0, y0, x0 + side, y0 + side, ctx.t)
    if p >= 1.0:
        for k in range(0, side, 2):
            put(img, x0 + k, y0 - 1, c('ff5a5a')); put(img, x0 + k, y0 + side, c('ff5a5a')); put(img, x0 - 1, y0 + k, c('ff5a5a')); put(img, x0 + side, y0 + k, c('ff5a5a'))
        label(ctx, ctx.TX['s1s'], cx, y0 - 7, RED)
    count = DENS * view_m ** 2
    ctx.text(ctx.TX['s1a'], pop_y(u, 36), GOLD, 2)
    ctx.text(_cnt(ctx, min(POP, count)), 364, WHITE if p < 1 else GOLD, 2)
    ctx.text(ctx.TX['s1c'] if p < 1 else ctx.TX['s1d'], 404, (170, 175, 215) if p < 1 else CYAN)

# ---------- 2: 걸어서 건너기 ----------
def s2(ctx):
    img, u = ctx.img, ctx.u
    img[:] = c('1a3a1a')
    for y in range(0, H, 6):
        for x in range((y // 6) % 2 * 3, W, 6): put(img, x, y, c('22482a'))
    cx, cy, side = W / 2, 170, 128
    x0, y0 = cx - side / 2, cy - side / 2
    carpet(img, x0, y0, x0 + side, y0 + side, ctx.t)
    p = max(0.0, min(1.0, (u - 0.3) / 3.2))
    wx = x0 + side * p
    rect(img, x0, y0 - 12, x0 + side, y0 - 10, c('5a5a64'))
    rect(img, x0, y0 - 12, wx, y0 - 10, c('ffd85a'))
    draw_person(img, wx - 2, y0 - 12, c('ffffff'), ctx.t * 2.5, 0, 1.0, 2)
    for k in range(int(side)):
        put(img, x0 + k, y0 - 1, c('ff5a5a')); put(img, x0 + k, y0 + side, c('ff5a5a'))
    for k in range(int(side)):
        put(img, x0 - 1, y0 + k, c('ff5a5a')); put(img, x0 + side, y0 + k, c('ff5a5a'))
    label(ctx, ctx.TX['s2w'], x0 + side, y0 - 22, RED, align='r')
    ctx.text(ctx.TX['s2a'], pop_y(u, 36), GOLD, 2)
    ctx.text(ctx.tx('s2h', h=f'{WALK_H * p:.1f}'), 364, WHITE, 2)
    ctx.text(ctx.TX['s2c'], 404, (170, 175, 215))

# ---------- 3: 우주에서 보면 ----------
def s3(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t, 0.5)
    gx, gy, R = 74, 196, 50
    globe(img, gx, gy, R * (1 + 0.02 * ctx.kp), 40 + ctx.t * 3, t=ctx.t)
    dx, dy = gx + 8, gy - 16
    if int(ctx.t * 4) % 2 == 0: put(img, dx, dy, c('ff3040')); put(img, dx + 1, dy, c('ff3040'))
    else: put(img, dx, dy, c('ffffff'))
    mx, my, mr = 136, 112, 30
    if u > 0.8:
        z = eob((u - 0.8) / 0.4)
        line(img, dx + 1, dy, mx - mr * 0.7 * z, my + mr * 0.7 * z, c('ff5a5a'), dash=2)
        fill_circle(img, mx, my, mr * z + 2, c('c8ccd8'))
        fill_circle(img, mx, my, mr * z, c('1a3a1a'))
        if z > 0.9:
            tmp = img.copy(); carpet(tmp, mx - 12, my - 12, mx + 12, my + 12, ctx.t)
            m = (XX + 0.5 - mx) ** 2 + (YY + 0.5 - my) ** 2 <= (mr - 1) ** 2
            img[m] = tmp[m]
            for k in range(-12, 12, 2):
                put(img, mx + k, my - 13, c('ff5a5a')); put(img, mx + k, my + 12, c('ff5a5a')); put(img, mx - 13, my + k, c('ff5a5a')); put(img, mx + 12, my + k, c('ff5a5a'))
            label(ctx, ctx.TX['s3z'], mx, my + mr + 9, (150, 155, 200))
    ctx.text(ctx.TX['s3a'], pop_y(u, 36), GOLD, 2)
    if u > 1.6: ctx.text(ctx.TX['s3p'], 364, RED, 2); ctx.text(ctx.TX['s3c'], 404, WHITE)

# ---------- 4: 한 줄로 서면 ----------
def s4(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t, 0.4)
    ex, mx, yy = 22, 160, 214
    globe(img, ex, yy, 16, 100 + ctx.t * 20, t=ctx.t)
    moon(img, mx, yy, 6)
    p = max(0.0, min(1.0, (u - 0.6) / 6.0))
    trips = MOON_X * p
    k_full = int(trips); frac = trips - k_full
    xa, xb = ex + 17, mx - 8
    def arc(k, upto):
        hk = 10 + k * 7
        n = int((xb - xa) * 1.3)
        pts = []
        for i in range(int(n * upto)):
            s_ = i / n
            xx = xa + (xb - xa) * (s_ if k % 2 == 0 else 1 - s_)
            pts.append((xx, yy - 4 - hk * math.sin(math.pi * s_)))
        return pts
    for k in range(k_full + 1):
        pts = arc(k, 1.0 if k < k_full else frac)
        col = SHIRT[k % 4]
        for i, (xx, y_) in enumerate(pts):
            put(img, xx, y_, col if i % 3 else c('f2c8a0'))
            if k == k_full: put(img, xx, y_ - 1, col * 0.6)
        if k == k_full and pts:
            draw_person(img, pts[-1][0] - 1, pts[-1][1] + 1, SHIRT[k % 4], ctx.t * 4, 0, 1.0, 2)
    label(ctx, ctx.TX['s4e'], ex, yy + 24, (150, 160, 210)); label(ctx, ctx.TX['s4m'], mx, yy + 14, (150, 160, 210))
    ctx.text(ctx.TX['s4a'], pop_y(u, 36), GOLD, 2)
    ctx.text(ctx.TX['s4s'], 76, (170, 175, 215))
    ctx.text(ctx.tx('s4x', x=f'{trips:.1f}'), 364, WHITE if p < 1 else GOLD, 2)
    if u > 1.0: ctx.text(ctx.TX['s4c'], 404, CYAN)

SCENES = [(4, 10, s1), (10, 14, s2), (14, 20, s3), (20, 29, s4)]
SFX = [(4.0, 'whoosh', 0.7), (4.3, 'rise', 0.9), (8.9, 'ding', 0.9), (10.0, 'whoosh', 0.6)] + [(10.5 + k * 0.5, 'tick', 0.6) for k in range(6)] + \
      [(14.0, 'whoosh', 0.7), (14.8, 'zap', 0.7), (20.0, 'whoosh', 0.6), (26.6, 'ding', 1.0)]

SRC_EN = ['UN World Population Prospects 2024: nearly 8.2 billion people by mid-2024', 'Standing crowd density of 2 people per m² (0.5 m² each) assumed; 8.2e9 / 2 = 4,100 km², a 64 km (40 mi) square',
          'Earth land area about 148.9 million km² (CRC Handbook) -> 0.003%; Rhode Island total area 4,001 km² (1,545 sq mi)', 'Moon distance 384,400 km (NASA); 0.5 m shoulder width assumed']
SRC_KO = ['UN 세계인구전망 2024: 세계 인구 82억 명', '1m²에 2명(한 명 0.5m²) 가정: 82억 ÷ 2 = 4,100km², 한 변 64km 정사각형',
          '지구 육지 약 1억 4,890만km² → 0.003%, 서울 면적 605.2km² → 약 6.8배', '달까지 384,400km (NASA), 어깨 폭 0.5m 가정']
META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'title': 'What if all 8 billion people stood together?', 'series': 'What If', 'ep': 14,
        'hook': 'Pack all 8.2 billion people at 2 per square meter and they fit in a square just 40 miles wide.',
        'body': ['Each person gets about 5 square feet. Walking across the crowd at 5 km/h (3.1 mph) would take about 13 hours.', 'From space it would cover only about 0.003% of Earth’s land.',
                 'Line everyone up shoulder to shoulder and the line would reach the Moon and back about five times (10.7 Moon distances).', 'Simplified visuals for education. All art and music are made with code.'],
        'next': 'What If #15: What if the dinosaur asteroid hit today?', 'bonus': 'That square is about 4,100 km² (1,580 sq mi), close to Rhode Island’s total area of 1,545 sq mi.', 'question': 'Where on Earth would you put everyone?',
        'extra_tags': ['world population', '8 billion people', 'human scale'], 'sources': SRC_EN},
 'ko': {'channel': 'whatif_ko', 'title': '80억 명이 한곳에 모이면? 한 변 64km', 'series': '만약에', 'ep': 14,
        'hook': '82억 명이 1m²에 2명씩 서면 한 변 64km 정사각형에 다 들어가요.',
        'body': ['서울 면적의 약 6.8배예요. 시속 5km로 가로질러 걸으면 약 13시간.', '우주에서 보면 지구 땅의 약 0.003%밖에 안 돼요.',
                 '어깨를 붙여 한 줄로 서면 달까지 거리의 약 10.7배, 달을 다섯 번 넘게 왕복하는 길이예요.', '이해를 돕기 위해 단순화한 그림입니다. 그림과 음악은 모두 코드로 만들었습니다.'],
        'next': '만약에 #15 공룡을 끝낸 소행성이 오늘 떨어지면?', 'bonus': '모두 모여도 4,100km², 제주도의 약 2.2배예요.', 'question': '80억 명을 어디에 모으면 좋을까요?',
        'extra_tags': ['세계인구', '80억명'], 'sources': SRC_KO},
}
