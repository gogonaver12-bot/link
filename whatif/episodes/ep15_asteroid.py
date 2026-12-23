"""만약에 #15 — 공룡을 끝낸 소행성이 오늘 떨어지면? / What if the dinosaur asteroid hit today?"""
import math, numpy as np
from whatif_core import *
from kit1016 import *

N = 15
D_KM = 10.0                         # 칙술루브 충돌체 지름 약 10 km
V_KMS = 20.0                        # 충돌 속도 약 20 km/s
RHO = 2600                          # 밀도 가정 kg/m³ (암석)
MT_J = 4.184e15                     # 1 메가톤 TNT = 4.184e15 J
TSAR_MT = 50                        # 차르 봄바 약 50 메가톤
E_LO, E_HI = 1e23, 1e24             # 문헌 에너지 범위 J (위키 K-Pg impactor)
MASS = 4 / 3 * math.pi * (D_KM * 500) ** 3 * RHO
E_CALC = 0.5 * MASS * (V_KMS * 1000) ** 2      # 약 2.7e23 J
TSAR_X = E_CALC / MT_J / TSAR_MT               # 약 130만
TSAR_LO, TSAR_HI = E_LO / MT_J / TSAR_MT, E_HI / MT_J / TSAR_MT
CRATER_KM = (180, 200)
NYC_PHL_KM, SEO_DJ_KM = 130, 140    # 직선거리(대략)
DART_MIN = 32                       # DART 후 디모르포스 공전 주기 32분 단축 (NASA)
EXTINCT = 75                        # 동식물 종의 약 75% 멸종
FACTS = {'impactor_mass_kg': MASS, 'energy_calc_J': E_CALC, 'energy_calc_Mt': E_CALC / MT_J, 'tsar_bombas_calc': TSAR_X,
         'tsar_bombas_range': [TSAR_LO, TSAR_HI], 'speed_kmh': V_KMS * 3600, 'speed_mph': V_KMS * 3600 * MPH, 'speed_mi_s': V_KMS * MPH,
         'crater_mi': [CRATER_KM[0] * MPH, CRATER_KM[1] * MPH], 'diameter_mi': D_KM * MPH, 'atmosphere_cross_s_vertical': 100 / V_KMS}
CHECKS = [f'Mass = 4/3 pi (5,000 m)^3 x 2,600 kg/m^3 = {MASS:.2e} kg; KE = 1/2 m v^2 at 20 km/s = {E_CALC:.2e} J = {E_CALC / MT_J:.2e} Mt TNT',
          f'{E_CALC / MT_J:.2e} Mt / 50 Mt (Tsar Bomba) = {TSAR_X:,.0f}; literature range 1e23-1e24 J -> {TSAR_LO:,.0f} to {TSAR_HI:,.0f} Tsar Bombas, so "about a million"',
          f'20 km/s = {V_KMS * 3600:,.0f} km/h = {V_KMS * 3600 * MPH:,.0f} mph; 10 km = {D_KM * MPH:.1f} mi',
          f'Crater 180-200 km = {CRATER_KM[0] * MPH:.0f}-{CRATER_KM[1] * MPH:.0f} mi, wider than NYC-Philadelphia (~130 km) or Seoul-Daejeon (~140 km)',
          'NASA DART (2022) shortened Dimorphos orbital period by 32 minutes; about 75% of species went extinct after Chicxulub', 'Soot darkness: Bardeen et al. 2017 model, little sunlight for over a year, photosynthesis inhibited 1-2 years', 'NYC-Philadelphia great-circle ~130 km; Seoul-Daejeon ~140 km (haversine from city-centre coordinates)']

TX = {
 'en': dict(h1='Dino asteroid', h2='hits today?', b1='6-mile rock at 44,700 mph', b2='like ~1 million Tsar Bombas', next='Day on Venus?',
            s1a='Incoming!', s1b='IMPACT!', s1v='{v} mph', s1c='12 miles every second', s1d='Through the sky in seconds',
            s2a='The crater', s2d='110-125 mi', s2c='Wider than NYC to Philly', s2p='NYC', s2q='Philly',
            s3a='The energy', s3t='Tsar Bomba (50 Mt)', s3x='x{n}', s3c='the biggest bomb ever tested',
            s4a='Then: darkness', s4c='Soot dims the Sun for 1-2 years', s4d='Last time: 75% of species died', s4g='Good news', s4e="NASA's DART (2022) cut an", s4f="asteroid's orbit time by 32 min"),
 'ko': dict(h1='공룡 소행성이', h2='오늘 떨어지면?', b1='지름 10km, 초속 20km', b2='차르 봄바 약 100만 개', next='금성의 하루?',
            s1a='온다!', s1b='쾅!', s1v='시속 {v}km', s1c='1초에 20km씩', s1d='하늘을 몇 초 만에 지나요',
            s2a='충돌구', s2d='180~200km', s2c='서울~대전보다 넓어요', s2p='서울', s2q='대전',
            s3a='에너지는', s3t='차르 봄바(50메가톤)', s3x='×{n}', s3c='역사상 가장 큰 핵폭탄의',
            s4a='그리고 어둠', s4c='그을음이 1~2년 해를 가려요', s4d='그때 생물 종 75%가 사라졌어요', s4g='다행히', s4e='NASA DART(2022)가', s4f='소행성 공전 주기 32분 단축'),
}

def _trail(img, x, y, dx, dy, n=40, w=3):
    L = math.hypot(dx, dy); ux, uy = dx / L, dy / L
    for k in range(n):
        col = c('fff4b0') if k < 4 else (c('ffd040') if k < 12 else (c('ff7a20') if k < 24 else c('7a2a10')))
        ww = max(0, w - k // 12)
        for j in range(-ww, ww + 1):
            put(img, x - ux * k - uy * j, y - uy * k + ux * j, col)

# ---------- 훅 ----------
def hook_art(ctx):
    img, th = ctx.img, ctx.th
    space_bg(img, th, 0.6)
    globe(img, W / 2 - 8, 214, 46 * (1 + 0.02 * ctx.kp), 260 + th * 6, t=th)
    p = (th + 1.2) / 5.2
    ax, ay = 172 - p * 46, 96 + p * 58
    _trail(img, ax, ay, -1.0, 1.3, 46, 4)
    glow(img, ax, ay, 14, c('ffb040'), 0.45)
    asteroid(img, ax, ay, 9 * (1 + 0.05 * ctx.kp), th * 2)

def _venus(img, cx, cy, R, t):
    disc(img, cx, cy, R, ramp('6a3a10', 'b87a30', 'e0b060', 'f4d890', 'fff4d0'))
    for k in range(-int(R), int(R), 4):
        w = math.sqrt(max(0, R * R - k * k))
        for x in range(int(-w), int(w)):
            if (x + int(t * 8) + k * 3) % 11 < 4: put(img, cx + x, cy + k + math.sin(x * 0.2 + t) * 1.2, c('fff0c0') * 0.4 + img[int(cy + k) % H, int(cx + x) % W] * 0.6)

def cta_art(ctx):
    img = ctx.img
    space_bg(img, ctx.th, 0.5)
    _venus(img, W / 2, 196, 42 * (1 + 0.03 * ctx.kp), ctx.th)

# ---------- 1: 날아온다 ----------
CITY = []
_r = np.random.default_rng(15); _x = 0
while _x < W:
    w = int(_r.integers(8, 18)); h = int(_r.integers(12, 44)); CITY.append((_x, w, h, _r.random())); _x += w + int(_r.integers(0, 3))
def s1(ctx):
    img, u = ctx.img, ctx.u
    T_HIT = 4.0
    pre = u < T_HIT
    sky = [c('2a1a4a'), c('4a2a6a'), c('7a3a7a'), c('c05a6a'), c('f08a5a'), c('ffc070')]
    band_sky(img, 0, 236, sky)
    if pre:
        p = u / T_HIT
        ax, ay = 172 - p ** 1.4 * 120, 30 + p ** 1.4 * 196
        sz = 2 + p ** 2 * 10
        glow(img, ax, ay, 8 + sz * 1.8, c('fff0a0'), 0.5)
        _trail(img, ax, ay, -1.0, 1.6, int(30 + p * 60), int(1 + sz / 3))
        asteroid(img, ax, ay, sz, ctx.t * 2)
        lit = p ** 3
        img[:236] = img[:236] * (1 - lit * 0.5) + c('ffe8c0') * lit * 0.5
    gy = 236
    for (x, w, h, r) in CITY:
        col = c('1a1424') if pre else c('2a1010')
        rect(img, x, gy - h, x + w, gy, col)
        if pre:
            for wy in range(int(gy - h + 3), gy - 2, 4):
                for wx in range(x + 2, x + w - 2, 3):
                    if (wx * 7 + wy * 3) % 5 < 2: put(img, wx, wy, c('ffe080'))
    rect(img, 0, gy, W, H, c('120c18'))
    if not pre:
        v = u - T_HIT
        R = 20 + v * 70
        img[:236] = img[:236] * 0.5 + np.array([c('ff5a20') * 0.6 + c('3a0a0a') * 0.4]) * 0.5
        wx = 40 + v * 110
        for x in range(int(min(W, wx))):
            hgt = 40 + 30 * (1 - x / max(1, wx)) + 4 * math.sin(x * 0.4 + ctx.t * 6)
            rect(img, x, 236 - hgt, x + 1, 236, c('3a2418') if (x + int(ctx.t * 10)) % 7 else c('5a3a24'))
        for yy in range(int(gy - R * 0.9), gy):
            for xx in range(int(40 - R), int(40 + R)):
                d = math.hypot((xx - 40) / R, (yy - gy) / (R * 0.9))
                if d < 1: put(img, xx, yy, HOT[min(4, int((1 - d) * 5.5 + 0.35 * math.sin(xx * 0.5 + yy * 0.3 - ctx.t * 9)))])
        if v < 1.2: flash(img, max(0.0, 1.0 - v / 1.2) ** 1.5)
        shake(ctx, 3 * max(0, 1 - v / 1.5))
    ctx.text(ctx.TX['s1a'] if pre else ctx.TX['s1b'], pop_y(u if pre else u - T_HIT, 36), RED if pre else GOLD, 2 if pre else 3)
    if pre:
        ctx.text(ctx.tx('s1v', v=fmt(V_KMS * 3600 * (MPH if ctx.L == 'en' else 1))), 364, WHITE, 2)
        ctx.text(ctx.TX['s1c'] if u < 2 else ctx.TX['s1d'], 404, (220, 200, 200))

# ---------- 2: 충돌구 ----------
def s2(ctx):
    img, u = ctx.img, ctx.u
    img[:] = OCEAN[1]
    for y in range(H):
        cx_ = 40 + 30 * math.sin(y * 0.03) + 10 * math.sin(y * 0.11)
        rect(img, cx_, y, W, y + 1, LANDR[2])
        rect(img, cx_, y, cx_ + 2, y + 1, DES[3])
    cx, cy = 104, 172
    pxkm = 150 / 190
    R = (CRATER_KM[0] + CRATER_KM[1]) / 4 * pxkm * eob(u / 0.8)
    r = np.random.default_rng(3)
    for k in range(70):
        a = r.random() * 6.283; L = R * (1.1 + r.random() * 0.8)
        for j in range(int(R * 0.95), int(L)): put(img, cx + j * math.cos(a), cy + j * math.sin(a), DES[2] if j % 3 else DES[1])
    if R > 2:
        disc(img, cx, cy, R, ramp('2a1a10', '4a3020', '6a4a30', '8a6a48', 'a88a68'), light=(0.6, 0.5))
        disc(img, cx, cy, R * 0.55, ramp('1a100a', '3a2416', '5a3a22', '7a5a3a', '9a7a5a'), light=(0.6, 0.5))
        circ(img, cx, cy, R, c('c8a878')); circ(img, cx, cy, R + 1, c('5a4030'))
        fill_circle(img, cx, cy, R * 0.18, c('ffb040') if int(ctx.t * 6) % 2 else c('ff7a20'))
    if u > 1.0:
        d = (NYC_PHL_KM if ctx.L == 'en' else SEO_DJ_KM) * pxkm
        a0 = -0.5
        x1, y1 = cx - d / 2 * math.cos(a0), cy - d / 2 * math.sin(a0); x2, y2 = cx + d / 2 * math.cos(a0), cy + d / 2 * math.sin(a0)
        line(img, x1, y1, x2, y2, c('ffffff'), dash=2, ph=int(ctx.t * 6))
        for (x, y) in ((x1, y1), (x2, y2)): fill_circle(img, x, y, 2.2, c('ff3040')); put(img, x, y, c('ffffff'))
        label(ctx, ctx.TX['s2p'], x1, y1 + 8, WHITE); label(ctx, ctx.TX['s2q'], x2, y2 - 8, WHITE)
    ctx.text(ctx.TX['s2a'], pop_y(u, 36), GOLD, 2)
    ctx.text(ctx.TX['s2d'], 364, WHITE, 2)
    if u > 1.0: ctx.text(ctx.TX['s2c'], 404, CYAN)

# ---------- 3: 에너지 ----------
def _mush(img, x, y, s, col_ph=0):
    """버섯구름(s=1: 7x9 칸)."""
    pal = [c('fff4b0'), c('ffc040'), c('ff7a20'), c('8a4a30'), c('c8b0a0')]
    cap = ['..222..', '.21012.', '2110112', '.22322.']
    stem = ['..434..', '...4...', '...4...', '..444..', '.44444.']
    for j, row in enumerate(cap + stem):
        for i, ch in enumerate(row):
            if ch == '.': continue
            col = pal[int(ch)]
            if s <= 1: put(img, x + i, y + j, col)
            else: rect(img, x + i * s, y + j * s, x + (i + 1) * s, y + (j + 1) * s, col)

def s3(ctx):
    img, u = ctx.img, ctx.u
    img[:] = c('140a14')
    stars(img, ctx.t, 40, 9, 0, H, 0.5)
    stage = min(4, int(max(0, u - 0.4) / 1.1))
    cx, cy = W / 2, 172
    if stage == 0:
        s = 8; _mush(img, cx - 3.5 * s, cy - 4.5 * s + math.sin(ctx.t * 6) * 2, s)
        label(ctx, ctx.TX['s3t'], cx, cy + 46, ORANGE)
        n = 1
    else:
        n = [10, 100, 10000, 1000000][stage - 1]
        cols = [5, 10, 22, 44][stage - 1]
        s = [3, 1, 1, 1][stage - 1]
        pitch = 140 / cols
        for i in range(cols):
            for j in range(int(cols * (2 if stage == 1 else 1))):
                if stage == 1 and j >= 2: break
                x = cx - 70 + i * pitch; y = cy - (30 if stage == 1 else 70) + j * pitch
                if stage <= 2:
                    _mush(img, x + math.sin(ctx.t * 6 + i + j) * 0.6, y, s)
                else:
                    col = [c('fff4b0'), c('ffc040'), c('ff7a20')][(i + j + int(ctx.t * 8)) % 3]
                    put(img, x, y, col); put(img, x + 1, y, col * 0.7)
                    if stage == 3: put(img, x, y + 1, c('8a4a30'))
        if stage == 4 and int(ctx.t * 8) % 2 == 0:
            m = img.sum(2) > 200; img[m] = np.minimum(255, img[m] * 1.25 + 30)
    ctx.text(ctx.TX['s3a'], pop_y(u, 36), GOLD, 2)
    nn = f'{n:,}' if ctx.L == 'en' or n < 10000 else ('1만' if n == 10000 else '100만')
    ctx.text(ctx.tx('s3x', n=nn), 364, WHITE if stage < 4 else RED, 2)
    if stage > 0: ctx.text(ctx.TX['s3c'], 404, (220, 200, 200))

# ---------- 4: 어둠, 그리고 좋은 소식 ----------
def s4(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t, 0.4)
    if u < 3.6:
        globe(img, W / 2, 178, 54, 260 + ctx.t * 10, t=ctx.t)
        soot = ease(u / 2.8)
        px, py = W / 2 - 18, 166
        y0, y1, x0, x1 = 178 - 56, 178 + 57, int(W / 2 - 56), int(W / 2 + 57)
        X = XX[y0:y1, x0:x1] + 0.5; Y = YY[y0:y1, x0:x1] + 0.5
        dd = np.sqrt((X - W / 2) ** 2 + (Y - 178) ** 2) / 54
        dp = np.sqrt((X - px) ** 2 + (Y - py) ** 2)
        ang = np.arctan2(Y - py, X - px)
        edge = soot * 130 + 6 * np.sin(ang * 5 + ctx.t) + 4 * np.sin(ang * 11 - ctx.t * 2)
        cover = (dd <= 1.0) & (dp < edge)
        sub = img[y0:y1, x0:x1]
        k = np.clip(((np.sin(X * 0.13 + ctx.t * 0.7) * np.sin(Y * 0.11 - ctx.t * 0.5) + np.sin((X - Y) * 0.07 + ctx.t) * 0.6 + 1.2) * 1.4).astype(int), 0, 3)
        gp = np.array([c('2a2026'), c('3e3238'), c('544648'), c('6a5a58')])
        sub[cover] = sub[cover] * 0.25 + gp[k[cover]] * 0.75
        rim = cover & (dp > edge - 2.5)
        sub[rim] = c('8a7a70')
        if u < 1.0: glow(img, px, py, 10 * (1 - u), c('ffb040'), 0.7)
        ctx.text(ctx.TX['s4a'], pop_y(u, 36), (200, 190, 190), 2)
        if u > 0.8: ctx.text(ctx.TX['s4c'], 372, WHITE)
        if u > 2.0: ctx.text(ctx.TX['s4d'], 394, RED)
    else:
        v = u - 3.6
        bx, by = 118, 170
        asteroid(img, bx, by, 22, ctx.t * 0.4, seed=7)
        ma = ctx.t * 1.4 + (0.6 if v > 1.2 else 0) * 0
        mx, my = bx + 46 * math.cos(ma), by + 16 * math.sin(ma)
        asteroid(img, mx, my, 6, ctx.t, seed=9)
        if v < 1.2:
            q = v / 1.2
            sx, sy = 10 + (mx - 10) * q, 60 + (my - 60) * q
            rect(img, sx - 2, sy - 2, sx + 3, sy + 3, c('d8dce8')); rect(img, sx - 7, sy, sx - 2, sy + 1, c('3a5aa8')); rect(img, sx + 3, sy, sx + 8, sy + 1, c('3a5aa8'))
            for k in range(1, 8): put(img, sx - k * (mx - 10) / 60, sy - k * (my - 60) / 60, c('7fe8ff') * (1 - k / 8))
        elif v < 1.8:
            sparks(img, mx, my, v - 1.2, 40, 50, 3, g=0)
            glow(img, mx, my, 16 * (1.8 - v) / 0.6, c('ffffff'), 0.8)
        circ(img, bx, by, 46, c('3a5a8a'), 0.35, dash=2)
        ctx.text(ctx.TX['s4g'], pop_y(v, 36), LIME, 2)
        if v > 0.6: ctx.text(ctx.TX['s4e'], 372, WHITE); ctx.text(ctx.TX['s4f'], 390, CYAN)

SCENES = [(4, 10, s1), (10, 16, s2), (16, 22, s3), (22, 29, s4)]
SFX = [(4.0, 'whoosh', 0.8), (5.0, 'rise', 1.0), (8.0, 'boom', 1.0), (8.0, 'rumble', 1.0), (10.0, 'rumble', 0.6), (11.0, 'ding', 0.7),
       (16.4, 'boom', 0.5), (17.5, 'beep', 0.7), (18.6, 'beep', 0.7), (19.7, 'beep', 0.8), (20.8, 'boom', 0.8), (22.0, 'rumble', 0.6),
       (25.6, 'whoosh', 0.6), (26.8, 'zap', 1.0), (26.8, 'ding', 0.8)]

SRC_EN = ['Chicxulub impactor: about 10 km wide, about 20 km/s; crater about 180–200 km; energy estimates 10²³–10²⁴ J (Wikipedia, K–Pg impactor)',
          'Tsar Bomba (1961): about 50 megatons, the largest nuclear explosion ever', 'About 75% of plant and animal species went extinct, including all non-bird dinosaurs',
          'NASA DART (2022): impact shortened the moonlet Dimorphos’s orbit around Didymos by 32 minutes (±2 min)', 'Bardeen et al. 2017 (PNAS): soot from the impact could have blocked most sunlight for 1-2 years']
SRC_KO = ['칙술루브 충돌체: 지름 약 10km, 초속 약 20km, 충돌구 약 180~200km, 에너지 10²³~10²⁴J (위키백과)', '차르 봄바(1961): 약 50메가톤, 역사상 가장 큰 핵폭발',
          '동식물 종의 약 75%가 멸종(새를 뺀 모든 공룡 포함)', 'NASA DART(2022): 충돌로 위성 소행성 디모르포스의 공전 주기가 32분(±2분) 줄어듦', 'Bardeen 외 2017(PNAS): 충돌 그을음이 1~2년 동안 햇빛을 거의 막았을 수 있음']
META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'title': 'What if the dinosaur asteroid hit today? 44,700 mph', 'series': 'What If', 'ep': 15,
        'hook': 'The asteroid that ended the dinosaurs was about 6 miles wide and hit at about 44,700 mph.',
        'body': ['It left a crater about 110–125 miles wide, wider than New York to Philadelphia.', 'Its energy was roughly a million times the biggest bomb ever tested (estimates range about 0.5–5 million).',
                 'Soot could block most sunlight for a year or two. Last time about 75% of species died. Good news: NASA’s DART mission showed we can nudge an asteroid.', 'Simplified visuals for education. All art and music are made with code.'],
        'next': 'What If #16: What if you lived on Venus?', 'bonus': 'DART shortened a small asteroid’s orbit by 32 minutes in 2022.', 'question': 'Should we build more planetary defense?',
        'extra_tags': ['asteroid impact', 'chicxulub', 'dinosaur extinction'], 'sources': SRC_EN},
 'ko': {'channel': 'whatif_ko', 'title': '공룡 소행성이 오늘 떨어지면? 차르 봄바 100만 개', 'series': '만약에', 'ep': 15,
        'hook': '공룡을 끝낸 소행성은 지름 약 10km, 초속 약 20km로 떨어졌어요.',
        'body': ['충돌구 지름은 약 180~200km, 서울에서 대전보다 넓어요.', '에너지는 역사상 가장 큰 핵폭탄의 약 100만 배(추정 범위 약 50만~500만 배).',
                 '그을음이 1~2년 동안 햇빛을 거의 막고, 그때 생물 종의 약 75%가 사라졌어요. 다행히 NASA DART가 소행성 궤도를 바꿀 수 있다는 걸 보여 줬어요.', '이해를 돕기 위해 단순화한 그림입니다. 그림과 음악은 모두 코드로 만들었습니다.'],
        'next': '만약에 #16 금성에서 살면?', 'bonus': 'DART는 2022년 작은 소행성의 공전 주기를 32분 줄였어요.', 'question': '소행성 방어, 더 해야 할까요?',
        'extra_tags': ['소행성충돌', '공룡멸종'], 'sources': SRC_KO},
}
