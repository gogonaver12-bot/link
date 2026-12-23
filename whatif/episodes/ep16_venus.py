"""만약에 #16 — 금성에서 살면? / What if you lived on Venus?"""
import math, numpy as np
from whatif_core import *
from kit1016 import *

N = 16
SPIN_D = 243.025                    # 항성 자전 주기(일, 역방향) — NASA Venus fact sheet
YEAR_D = 224.701                    # 공전 주기(일)
SOLAR_D = 1 / (1 / YEAR_D + 1 / SPIN_D)   # 역자전이므로 태양일 = 1/(1/P + 1/S) = 116.75일
T_C = 464                           # 평균 표면 온도 °C
P_BAR = 92                          # 표면 기압 bar
LEAD_C = 327.46                     # 납 녹는점 °C (LANL 주기율표)
VENERA13_MIN = 127                  # 베네라 13호 생존 시간(1982)
SEA_RHO, G0 = 1025, 9.80665
DEPTH_M = (P_BAR - 1.01325) * 1e5 / (SEA_RHO * G0)    # 같은 압력의 바닷속 깊이 약 905 m
def c2f(x): return x * 9 / 5 + 32
FACTS = {'spin_days': SPIN_D, 'year_days': YEAR_D, 'solar_day_days': SOLAR_D, 'surface_C': T_C, 'surface_F': c2f(T_C),
         'lead_melt_F': c2f(LEAD_C), 'pressure_bar': P_BAR, 'sea_depth_m': DEPTH_M, 'sea_depth_ft': DEPTH_M * 3.28084, 'venera13_min': VENERA13_MIN}
CHECKS = [f'Retrograde spin: solar day = 1/(1/224.701 + 1/243.025) = {SOLAR_D:.2f} days', f'Sidereal day 243.0 d > year 224.7 d',
          f'464 C = {c2f(464):.0f} F; lead melts at 327.46 C = {c2f(LEAD_C):.0f} F', f'92 bar - 1 atm = {(P_BAR - 1.01325):.1f} bar -> seawater depth {DEPTH_M:.0f} m ({DEPTH_M * 3.28084:,.0f} ft)',
          'Venera 13 (1982) transmitted from the surface for 127 minutes']

TX = {
 'en': dict(h1='Living on Venus?', h2='A day > a year', b1='It spins once in 243 days', b2='but its year is 225 days', next='Earth spins 2x?',
            s1a='Sun rises west', s1c='Venus spins backward', s1d='Sunrise to sunrise: 117 days', s1w='W', s1e='E',
            s2a='Day vs year', l1='One spin', l2='One year', l3='Sunrise to sunrise', v='{d} days', s2c='Its day outlasts its year',
            s3a='Melts lead', s3t='{f}', s3c='Lead melts at 621°F (327°C)', s3l='LEAD', s3b='boiling water',
            s4a='92x pressure', s4c='Like 3,000 ft underwater', s4d='Venera 13 lasted 127 min', s4s='SIGNAL LOST'),
 'ko': dict(h1='금성에서 살면?', h2='하루 > 1년', b1='한 바퀴 자전에 243일', b2='1년은 225일인데!', next='자전이 2배면?',
            s1a='해가 서쪽에서', s1c='금성은 거꾸로 돌아요', s1d='해 뜨고 다시 뜨기까지 117일', s1w='서', s1e='동',
            s2a='하루 vs 1년', l1='자전 한 바퀴', l2='1년(공전)', l3='해 뜨고 다시 뜨기', v='{d}일', s2c='하루가 1년보다 길어요',
            s3a='납도 녹아요', s3t='{f}', s3c='납은 327°C에서 녹아요', s3l='납', s3b='물 끓는 점',
            s4a='기압 92배', s4c='바닷속 900m와 같은 압력', s4d='베네라 13호는 127분 버텼어요', s4s='신호 끊김'),
}

SKY = [c('6a3010'), c('8a4414'), c('a8601c'), c('c07a28'), c('d49434'), c('e0aa48')]
ROCK = [c('2a1c14'), c('3e2a1c'), c('523824'), c('6a4a30')]
def _venus_land(img, t, gy=228, sunx=None, suny=None, haze=1.0):
    band_sky(img, 0, gy, SKY)
    if sunx is not None:
        glow(img, sunx, suny, 26, c('fff0c0'), 0.45, 5); fill_circle(img, sunx, suny, 7, c('fff4d0'))
        for k in range(3):
            yy = int(suny) + k * 3 - 3
            if 0 <= yy < gy: img[yy, int(max(0, sunx - 12)):int(min(W, sunx + 12))] = img[yy, int(max(0, sunx - 12)):int(min(W, sunx + 12))] * 0.85 + c('ffe8b0') * 0.15
    for x in range(W):
        hy = gy - 14 + 5 * math.sin(x * 0.03 + 1) + 3 * math.sin(x * 0.11)
        rect(img, x, hy, x + 1, gy, c('8a5a2a'))
    rect(img, 0, gy, W, H, ROCK[1])
    r = np.random.default_rng(16)
    for k in range(40):
        x0, y0 = r.random() * W, gy + 4 + r.random() * (H - gy)
        w = 6 + r.random() * 18; h = 2 + r.random() * 3
        rect(img, x0, y0, x0 + w, y0 + h, ROCK[2]); rect(img, x0, y0, x0 + w, y0 + 1, ROCK[3]); rect(img, x0, y0 + h, x0 + w, y0 + h + 1, ROCK[0])
    for k in range(6):
        yy = int((gy - 6 - k * 9 - t * 12) % gy)
        for x in range(W):
            if (x + k * 7 + int(t * 20)) % 13 < 3: put(img, x, yy + math.sin(x * 0.3 + t * 4) * 1.2, SKY[5] * 0.5 + img[yy, x] * 0.5)

def _suit(img, x, y, ph=0.0, s=3):
    """우주복 사람(헬멧 유리)."""
    draw_person(img, x, y, c('e8ecf4'), ph, 0, 1.0, s)
    rect(img, x - s, y - 10 * s, x + 3 * s, y - 7 * s, c('e8ecf4')); rect(img, x, y - 9 * s, x + 2 * s, y - 8 * s, c('ffb040'))

# ---------- 훅 ----------
def hook_art(ctx):
    img, th = ctx.img, ctx.th
    p = (th + 1.2) / 5.2
    _venus_land(img, th, 236, 30 + p * 10, 214 - p * 26)
    label(ctx, ctx.TX['s1w'], 8, 246, WHITE, 2); label(ctx, ctx.TX['s1e'], 172, 246, (200, 170, 140), 2)
    er = np.random.default_rng(32)
    for k in range(70):
        x0, sp = er.random() * W, 18 + er.random() * 36
        yy = 236 - ((er.random() * 236 + th * sp) % 236)
        xx = x0 + 3 * math.sin(th * 3 + k)
        rect(img, xx, yy, xx + 2, yy + 2, c('ffd060') if k % 3 else c('ff7a30'))
    _suit(img, 120 + 2 * math.sin(th * 2), 262, th * 0.5, 3)
    for k in range(-3, 4):
        a = th * 2.2 + k
        put(img, 120 + 10 * math.cos(a), 236 - 18 + 4 * math.sin(a * 1.3), c('fff0c0'))

def cta_art(ctx):
    img = ctx.img
    space_bg(img, ctx.th, 0.5)
    gx, gy, R = W / 2, 196, 42
    globe(img, gx, gy, R * (1 + 0.03 * ctx.kp), ctx.th * 240, t=ctx.th)
    for k in range(5):
        a0 = ctx.th * 6 + k * 1.25
        circ(img, gx, gy, R + 6 + k % 2 * 3, c('7fe8ff') if k % 2 else c('3a8ac0'), 0.3, math.degrees(a0), math.degrees(a0) + 40)

# ---------- 1: 서쪽에서 해 ----------
def s1(ctx):
    img, u = ctx.img, ctx.u
    p = u / 6.0
    sx = 22 + p * 34; sy = 222 - p * 70 + p * p * 12
    _venus_land(img, ctx.t, 228, sx, sy)
    for k in range(int(p * 30)):
        q = k / 30; put(img, 22 + q * 34, 222 - q * 70 + q * q * 12 + 8, c('fff0c0') * 0.6 + img[int(222 - q * 70 + q * q * 12 + 8), int(22 + q * 34)] * 0.4)
    _suit(img, 112, 258, ctx.t * 0.4, 3)
    label(ctx, ctx.TX['s1w'], 8, 236, WHITE, 2); label(ctx, ctx.TX['s1e'], 172, 236, (200, 170, 140), 2)
    ctx.text(ctx.TX['s1a'], pop_y(u, 36), GOLD, 2)
    if u > 0.8: ctx.text(ctx.TX['s1c'], 380, WHITE)
    if u > 2.4: ctx.text(ctx.TX['s1d'], 400, CYAN)

# ---------- 2: 하루 vs 1년 막대 ----------
def s2(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t, 0.4)
    items = [('l1', SPIN_D, c('ffb040')), ('l2', YEAR_D, c('7fe8ff')), ('l3', SOLAR_D, c('b8ff3c'))]
    for i, (k, v, col) in enumerate(items):
        ap = u - 0.3 - i * 0.6
        y = 118 + i * 44
        label(ctx, ctx.TX[k], 12, y - 8, col, align='l')
        if ap < 0: continue
        g = eob(ap / 0.4); bw = 150 * v / SPIN_D * g
        rect(img, 12, y, 12 + bw, y + 14, col); rect(img, 12, y + 11, 12 + bw, y + 14, col * 0.6); rect(img, 12, y, 12 + bw, y + 2, np.minimum(255, col * 1.2))
        if ap < 0.5: rect(img, 10 + bw, y - 2, 13 + bw, y + 16, c('ffffff'))
        sw = 12 + ((ctx.t * 70 + i * 40) % 190)
        if sw < 12 + bw - 3: rect(img, sw, y + 2, sw + 4, y + 11, np.minimum(255, col * 1.35 + 40))
        label(ctx, ctx.tx('v', d=f'{v * g:.0f}'), 12 + bw - 2, y + 7, (20, 14, 30) if bw > 60 else WHITE, align='r' if bw > 60 else 'l')
    disc(img, 150, 92, 12, ramp('6a3a10', 'b87a30', 'e0b060', 'f4d890', 'fff4d0'))
    for k in range(-11, 12, 4):
        w_ = math.sqrt(max(0, 144 - k * k))
        for x in range(int(-w_), int(w_)):
            if (x - int(ctx.t * 10) + k * 2) % 9 < 3: put(img, 150 + x, 92 + k, c('fff0c0'))
    a = -ctx.t * 1.5
    for k in range(14):
        put(img, 150 + 17 * math.cos(a + k * 0.1), 92 + 5 * math.sin(a + k * 0.1), c('ffb040'))
    arrow(img, 150 + 17 * math.cos(a), 92 + 5 * math.sin(a), 150 + 17 * math.cos(a - 0.3), 92 + 5 * math.sin(a - 0.3), c('ffb040'), 2)
    ctx.text(ctx.TX['s2a'], pop_y(u, 36), GOLD, 2)
    if u > 2.4: ctx.text(ctx.TX['s2c'], 390, WHITE)

# ---------- 3: 납도 녹아요 ----------
def s3(ctx):
    img, u = ctx.img, ctx.u
    _venus_land(img, ctx.t, 236)
    img[:236] = img[:236] * 0.75 + c('a02a10') * 0.25
    p = eob(max(0.0, u - 0.3) / 3.0)
    temp = 15 + (T_C - 15) * p
    tx, ty0, ty1 = 34, 92, 218
    rect(img, tx - 7, ty0 - 4, tx + 8, ty1 + 4, c('e8ecf4')); rect(img, tx - 5, ty0 - 2, tx + 6, ty1 + 2, c('2a1a1a'))
    fill_circle(img, tx + 0.5, ty1 + 8, 10, c('e8ecf4')); fill_circle(img, tx + 0.5, ty1 + 8, 8, c('ff3020'))
    lv = ty1 - (ty1 - ty0) * (temp - 0) / 500
    rect(img, tx - 3, lv, tx + 4, ty1 + 4, c('ff3020')); rect(img, tx - 3, lv, tx - 1, ty1 + 4, c('ff7a60'))
    for (tc, kk, col) in ((100, 's3b', c('7fe8ff')), (LEAD_C, 's3l', c('c8ccd8'))):
        yy = ty1 - (ty1 - ty0) * tc / 500
        line(img, tx + 9, yy, tx + 16, yy, col)
        label(ctx, (f'{int(c2f(tc))}°F ' if ctx.L == 'en' else f'{int(tc)}°C ') + ctx.TX[kk], tx + 18, yy, tuple(int(v) for v in col), align='l')
    yy = ty1 - (ty1 - ty0) * T_C / 500
    line(img, tx + 9, yy, tx + 16, yy, c('ffd85a'))
    lx, ly = 128, 222
    melt = ease((temp - LEAD_C) / 80) if temp > LEAD_C else 0.0
    bh = 16 * (1 - melt); bw = 30 + melt * 26
    if bh > 1:
        poly(img, [(lx - 15 + melt * 4, ly - bh), (lx + 15 - melt * 4, ly - bh), (lx + 18, ly), (lx - 18, ly)], c('8a90a0'))
        rect(img, lx - 12 + melt * 4, ly - bh, lx + 12 - melt * 4, ly - bh + 2, c('c8ccd8'))
        label(ctx, ctx.TX['s3l'], lx, ly - bh / 2 - 1, (40, 40, 60)) if bh > 8 else None
    pw = 18 + melt * 30
    rect(img, lx - pw, ly - 1, lx + pw, ly + 2, c('a8b0c0')); rect(img, lx - pw + 3, ly - 2, lx + pw - 3, ly - 1, c('d8dce8'))
    if melt > 0:
        for k in range(4):
            bx = lx - pw + ((k * 37 + ctx.t * 30) % (2 * pw)); put(img, bx, ly - 3 - (ctx.t * 8 + k) % 4, c('ffffff'))
    er = np.random.default_rng(31)
    for k in range(60):
        x0, sp = er.random() * W, 20 + er.random() * 40
        yy = 236 - ((er.random() * 200 + ctx.t * sp) % 200)
        xx = x0 + 3 * math.sin(ctx.t * 3 + k)
        col = c('ffd060') if k % 3 else c('ff7a30')
        rect(img, xx, yy, xx + 2, yy + 2, col)
    bub = 2 * math.sin(ctx.t * 9)
    rect(img, tx - 3, lv - 2 + bub, tx + 4, lv + 1, c('ff7a60'))
    ctx.text(ctx.TX['s3a'], pop_y(u, 36), GOLD, 2)
    ctx.text(f'{c2f(temp):.0f}°F' if ctx.L == 'en' else f'{temp:.0f}°C', 364, RED if temp > 300 else WHITE, 2)
    if u > 2.0: ctx.text(ctx.TX['s3c'], 404, (230, 210, 200))

# ---------- 4: 기압 92배, 베네라 13호 ----------
def _venera(img, x, y, crush=0.0, t=0.0, S=1.7):
    sq = 1 - 0.35 * crush
    rect(img, x - 22 * S, y - 3 * S, x + 22 * S, y, c('8a8a90')); rect(img, x - 22 * S, y - 3 * S, x + 22 * S, y - 2 * S, c('b8bcc8'))
    for k in range(-20, 21, 5): rect(img, x + k * S, y - 6 * S, x + (k + 3) * S, y - 2 * S, c('c8ccd8')); rect(img, x + (k + 2) * S, y - 6 * S, x + (k + 3) * S, y - 2 * S, c('7a7e8a'))
    poly(img, [(x - 16 * S, y - 4 * S), (x + 16 * S, y - 4 * S), (x + 12 * S, y - 12 * S * sq), (x - 12 * S, y - 12 * S * sq)], c('d8dce8'), c('7a7e8a'))
    disc(img, x, y - 21 * S * sq, 11 * S * (1 - 0.15 * crush), ramp('6a6e7a', '9a9eaa', 'c8ccd8', 'e8ecf4', 'ffffff'))
    rect(img, x - 13 * S, y - 33 * S * sq, x + 13 * S, y - 31 * S * sq, c('a8acb8')); rect(img, x - 13 * S, y - 32 * S * sq, x + 13 * S, y - 31 * S * sq, c('6a6e7a'))
    line(img, x, y - 33 * S * sq, x, y - 46 * S * sq, c('c8ccd8')); line(img, x + 1, y - 33 * S * sq, x + 1, y - 46 * S * sq, c('7a7e8a'))
    if crush < 0.5 and int(t * 4) % 2: fill_circle(img, x, y - 47 * S * sq, 2, c('ff3040'))
    for k in range(4):
        rect(img, x - 7 * S + k * 4 * S, y - 18 * S * sq, x - 7 * S + k * 4 * S + 2, y - 18 * S * sq + 2, c('2a4a8a'))

def s4(ctx):
    img, u = ctx.img, ctx.u
    _venus_land(img, ctx.t, 228)
    for k in range(10):
        a = ctx.t * 0.7 + k * 0.63
        r = 70 - ((ctx.t * 30 + k * 13) % 50)
        for j in range(5): put(img, 90 + r * math.cos(a + j * 0.03), 190 + r * 0.6 * math.sin(a + j * 0.03), c('ffe8b0') * 0.5 + img[int(190 + r * 0.6 * math.sin(a)) % H, int(90 + r * math.cos(a)) % W] * 0.5)
    mins = VENERA13_MIN * min(1.0, max(0.0, (u - 1.8) / 3.6))
    crush = ease((u - 5.5) / 0.6)
    _venera(img, 90, 236, crush, ctx.t)
    if u > 5.5: sparks(img, 90, 216, u - 5.5, 26, 40, 4, g=30)
    ctx.text(ctx.TX['s4a'], pop_y(u, 36), GOLD, 2)
    if u < 1.8:
        if u > 0.5: ctx.text(ctx.TX['s4c'], 384, WHITE)
    else:
        h, m = divmod(int(mins), 60)
        ctx.text(f'{h}:{m:02d}', 364, WHITE if u < 5.5 else RED, 2)
        ctx.text(ctx.TX['s4d'] if u < 5.5 else ctx.TX['s4s'], 404, CYAN if u < 5.5 else RED)

SCENES = [(4, 10, s1), (10, 16, s2), (16, 22, s3), (22, 29, s4)]
SFX = [(4.0, 'rise', 0.8), (6.5, 'ding', 0.7), (10.0, 'whoosh', 0.6), (10.3, 'beep', 0.8), (10.9, 'beep', 0.8), (11.5, 'beep', 0.8),
       (16.0, 'rumble', 0.6), (17.5, 'tick', 1.0), (18.5, 'splash', 0.7), (22.0, 'rumble', 0.7), (23.8, 'beep', 0.6), (27.5, 'boom', 0.8), (27.5, 'zap', 0.9)]

SRC_EN = ['NASA Venus Fact Sheet: rotation 243.025 days (retrograde), orbit 224.701 days, solar day 116.75 days, surface 464 °C, pressure 92 bar',
          'NASA Science (Venus facts): surface pressure is like being more than 3,000 ft (about 900 m) underwater; the Sun rises in the west', 'Los Alamos National Lab periodic table: lead melts at 327.46 °C (621.4 °F)', 'Guinness World Records / NASA NSSDC: Venera 13 (USSR, 1982) survived 127 minutes on the surface, the longest on Venus']
SRC_KO = ['NASA 금성 자료: 자전 243.025일(역방향), 공전 224.701일, 태양일 116.75일, 표면 464°C, 기압 92bar', 'NASA: 금성 표면 기압은 바닷속 약 900m(3,000피트 이상)와 비슷, 해가 서쪽에서 뜸',
          '로스앨러모스 국립연구소 주기율표: 납 녹는점 327.46°C', '기네스 세계기록·NASA NSSDC: 베네라 13호(소련, 1982) 표면에서 127분 버팀(금성 최장 기록)']
META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'title': 'What if you lived on Venus? One day = 243 days', 'series': 'What If', 'ep': 16,
        'hook': 'Venus spins once every 243 Earth days, but goes around the Sun in just 225. Its day outlasts its year.',
        'body': ['It spins backward, so the Sun rises in the west. Sunrise to sunrise takes about 117 days.', 'The surface is about 867°F (464°C), hot enough to melt lead.',
                 'The air pressure is 92 times Earth’s, like 3,000 ft underwater. The longest-lasting lander, Venera 13, survived 127 minutes.', 'Simplified visuals for education. All art and music are made with code.'],
        'next': 'What If #17: What if Earth spun twice as fast?', 'bonus': 'Venus is hotter than Mercury even though it is farther from the Sun, thanks to its thick CO₂ air.', 'question': 'Would you visit if you could?',
        'extra_tags': ['venus', 'planet facts', 'venera 13'], 'sources': SRC_EN},
 'ko': {'channel': 'whatif_ko', 'title': '금성에서 살면? 하루가 1년보다 긴 243일', 'series': '만약에', 'ep': 16,
        'hook': '금성은 한 바퀴 자전에 243일, 태양을 한 바퀴 도는 데는 225일. 하루가 1년보다 길어요.',
        'body': ['거꾸로 돌아서 해가 서쪽에서 떠요. 해 뜨고 다시 뜨기까지 약 117일.', '표면은 약 464°C, 납도 녹는 온도예요.',
                 '기압은 지구의 92배, 바닷속 약 900m와 같아요. 가장 오래 버틴 탐사선 베네라 13호도 127분이었어요.', '이해를 돕기 위해 단순화한 그림입니다. 그림과 음악은 모두 코드로 만들었습니다.'],
        'next': '만약에 #17 지구가 2배 빨리 돌면?', 'bonus': '금성은 수성보다 태양에서 멀지만 두꺼운 이산화탄소 대기 때문에 더 뜨거워요.', 'question': '갈 수 있다면 가 볼래요?',
        'extra_tags': ['금성', '베네라13호'], 'sources': SRC_KO},
}
