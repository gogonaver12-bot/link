"""만약에 #19 — 화성에서 살면? / What if you lived on Mars?"""
import math, numpy as np
from whatif_core import *
from wlib1723 import *

N = 19
G0 = 9.80665
G_MARS = 3.73                     # NASA 화성 자료표(평균 표면 중력)
GR = G_MARS / G0                  # 0.380
SOL_H = 24.6597                   # 화성 태양일(시간)
YEAR_D = 686.980                  # 화성 공전 주기(지구 일)
P_MARS_MB, P_EARTH_MB = 6.36, 1013.25
P_PCT = P_MARS_MB / P_EARTH_MB * 100     # 0.63 %
ARMSTRONG_MB = 63.0               # 암스트롱 한계 약 6.3 kPa
T_MARS_C = -59.0                  # NASA 자료표 평균 약 214 K
T_SHOW = -60.0                    # 화면 표시는 '약 -60°C(-76°F)'로 반올림
A_AU = 1.5237                     # 화성 궤도 긴반지름
SUN_SIZE = 1 / A_AU               # 0.66
AGE = 30; AGE_MARS = AGE * 365.25 / YEAR_D
sol_h = int(SOL_H); sol_m = int((SOL_H - sol_h) * 60); sol_s = round(((SOL_H - sol_h) * 60 - sol_m) * 60)
W_LB, W_KG = 150, 70
FACTS = {'gravity_ratio': GR, 'weight_150lb_on_mars': W_LB * GR, 'weight_70kg_on_mars': W_KG * GR, 'jump_x': 1 / GR,
         'sol': f'{sol_h}h {sol_m}m {sol_s}s', 'year_days': YEAR_D, 'age30_in_mars_years': AGE_MARS, 'pressure_pct': P_PCT,
         'armstrong_over_mars': ARMSTRONG_MB / P_MARS_MB, 'avg_temp_c': T_MARS_C, 'avg_temp_f': T_MARS_C * 9 / 5 + 32, 'sun_apparent_size': SUN_SIZE}
CHECKS = [f'Mars surface gravity 3.73 m/s^2 / 9.807 = {GR:.3f} -> 150 lb feels like {W_LB * GR:.0f} lb, 70 kg like {W_KG * GR:.1f} kg; same push jumps {1 / GR:.1f}x higher',
          f'Mars solar day 24.6597 h = {sol_h} h {sol_m} min {sol_s} s; year 686.98 Earth days; age 30 x 365.25 / 686.98 = {AGE_MARS:.1f} Mars years',
          f'Surface pressure 6.36 mb / 1013.25 mb = {P_PCT:.2f}%; Armstrong limit ~63 mb is {ARMSTRONG_MB / P_MARS_MB:.0f}x higher, so exposed body fluids would boil',
          f'Average temperature ~214 K = {T_MARS_C:.0f} C = {T_MARS_C * 9 / 5 + 32:.0f} F (rounded to about -60 C / -76 F)',
          f'Sun looks 1/1.524 = {SUN_SIZE:.2f} (about 2/3) as wide from Mars']

TX = {
 'en': dict(h1='What if you', h2='lived on Mars?', b1="Gravity: 38% of Earth's", b2=f'{W_LB} lb would feel like {W_LB * GR:.0f} lb', next='Marble Earth?',
            s1a='Gravity: 38%', s1b=f'{W_LB} lb feels like {W_LB * GR:.0f} lb', s1c=f'Jumps go {1 / GR:.1f}x higher', s1e='Earth', s1m='Mars',
            s2a='Year: 687 days', s2b=f'A day: {sol_h} h {sol_m} min {sol_s} s', s2c=f'Age {AGE} on Earth = {AGE_MARS:.0f} on Mars', s2e='Earth', s2m='Mars',
            s3a='Thin air', s3b=f"{P_PCT:.1f}% of Earth's air pressure", s3c='No suit? Your spit would boil', s3d='95% CO2',
            s4a='Blue sunsets', s4b='Average: about -76°F (-60°C)', s4c='The Sun looks 2/3 as big'),
 'ko': dict(h1='화성에서', h2='산다면?', b1='중력은 지구의 38%', b2=f'{W_KG}kg이 {W_KG * GR:.1f}kg처럼', next='구슬만 한 지구?',
            s1a='중력 38%', s1b=f'{W_KG}kg이 {W_KG * GR:.1f}kg처럼 가벼워요', s1c=f'점프는 {1 / GR:.1f}배 높이', s1e='지구', s1m='화성',
            s2a='1년 = 687일', s2b=f'하루는 {sol_h}시간 {sol_m}분 {sol_s}초', s2c=f'지구 {AGE}살 = 화성 {AGE_MARS:.0f}살', s2e='지구', s2m='화성',
            s3a='희박한 공기', s3b=f'기압은 지구의 {P_PCT:.1f}%', s3c='우주복 없으면 침이 끓어요', s3d='CO2 95%',
            s4a='푸른 노을', s4b='평균 기온 약 -60°C', s4c='해는 2/3 크기로 보여요'),
}
TXS = {'s1a': 2, 's2a': 2, 's3a': 2, 's4a': 2}

SKY_DAY = (c('8a5a3a'), c('d8a070'))
def landscape(img, t, sky=SKY_DAY, horizon=212, ground_dark=0.0):
    sky_grad(img, sky[0], sky[1], 0, horizon)
    # 먼 언덕 2겹
    for x in range(W):
        h1 = horizon - 18 - 10 * math.sin(x * 0.035 + 1) - 5 * math.sin(x * 0.11)
        h2 = horizon - 6 - 6 * math.sin(x * 0.06 + 3) - 3 * math.sin(x * 0.23)
        rect(img, x, h1, x + 1, horizon, c('a8603a') * (1 - ground_dark) + c('2a1a20') * ground_dark)
        put(img, x, h1, c('c87a4a') * (1 - ground_dark) + c('3a2028') * ground_dark)
        rect(img, x, h2, x + 1, horizon, c('904a2a') * (1 - ground_dark) + c('20141a') * ground_dark)
    # 땅
    for y in range(horizon, H):
        f = (y - horizon) / (H - horizon)
        img[y] = (c('b4623a') * (1 - f) + c('8a4426') * f) * (1 - ground_dark) + c('1a1014') * ground_dark
    r = np.random.default_rng(12)
    for _ in range(60):
        x, y = r.random() * W, horizon + 3 + r.random() ** 1.6 * (H - horizon - 3)
        s = 1 + (y - horizon) / 30
        for yy in range(int(-s), 1):
            for xx in range(int(-s * 1.4), int(s * 1.4) + 1):
                put(img, x + xx, y + yy, c('5a2a18') * (1 - ground_dark) + c('0a0608') * ground_dark if yy < 0 else c('3a1a10'))
        put(img, x - s * 0.6, y - s, c('d88a5a') * (1 - ground_dark) + c('3a2028') * ground_dark)
    # 먼지 입자
    for k in range(30):
        x = (k * 37 + t * (8 + k % 5 * 3)) % W; y = horizon - 30 + (k * 53) % 80 + 3 * math.sin(t * 2 + k)
        put(img, x, y, c('f0c090') * 0.6 + img[int(y) % H, int(x) % W] * 0.4)

def hook_art(ctx):
    img = ctx.img
    space_bg(img, ctx.t)
    # 작은 위성 포보스(뒤쪽이면 화성 먼저)
    a = ctx.th * 1.6; px, py = W / 2 + 84 * math.cos(a), 196 + 26 * math.sin(a)
    if math.sin(a) < 0: asteroid(img, px, py, 4, ctx.th, 5)
    mars(img, W / 2, 196, 64 * (1 + 0.03 * ctx.kp), -40 - ctx.th * 60)
    if math.sin(a) >= 0: asteroid(img, px, py, 4, ctx.th, 5)
    # 데이모스(더 바깥, 더 느림)
    a2 = -ctx.th * 0.9 + 2.0; dx, dy = W / 2 + 80 * math.cos(a2) * -1, 150 + 10 * math.sin(a2)
    asteroid(img, dx, dy, 2.5, ctx.th, 9)
    motes(img, ctx.t, 40, 0, 100, W, 300, c('ffffff'), 14, 0, 31, 1)

def cta_art(ctx):
    img = ctx.img
    space_bg(img, ctx.t)
    R = 30 - 16 * ease(ctx.u / 2.0)
    sphere(img, W / 2, 196, R * (1 + 0.04 * ctx.kp), 20 - ctx.u * 60, earth_tex(1.0), rim=c('bfe8ff'), ambient=0.3)
    # 유리 구슬 반짝
    for k in range(3): put(img, W / 2 - R * 0.45 + k, 196 - R * 0.5, c('ffffff'))
    circle(img, W / 2, 196, R + 1, c('bfe8ff'))

def s1(ctx):
    img, u = ctx.img, ctx.u
    landscape(img, ctx.t)
    gx = 90; ground = 262
    # 박자에 맞춘 점프(2초에 한 번)
    f = (u % 2.0) / 2.0
    hm = 70; he = hm * GR
    yoff = hm * 4 * f * (1 - f)
    # 높이 표시 선
    for x in range(30, 150, 3):
        put(img, x, ground - hm - 18, c('ffd85a'))
        put(img, x, ground - he - 18, c('7fe8ff'))
    suit_person(img, gx - 3, ground - yoff, 0.0, 3, ctx.t, limbs=1.0 if 0.05 < f < 0.95 else 0.0)
    if f < 0.12 or f > 0.92:
        for k in range(8):
            a = math.pi + k / 7 * math.pi; d = 6 + (f if f < 0.5 else f - 0.92) * 60
            put(img, gx + d * math.cos(a) * 1.4, ground + 1 + d * math.sin(a) * 0.3, c('e8b080'))
    ctx.text(ctx.TX['s1a'], pop_y(u, 40), GOLD, 2)
    ctx.text(ctx.TX['s1m'], (ground - hm - 18) * 1.5 - 18, GOLD, center=False, x=8)
    ctx.text(ctx.TX['s1e'], (ground - he - 18) * 1.5 - 18, CYAN, center=False, x=8)
    ctx.text(ctx.TX['s1b'], 384)
    if u > 1.0: ctx.text(ctx.TX['s1c'], 404, CYAN)

def s2(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t, 0.6)
    cx, cy = W / 2, 182
    Re, Rm = 44, 44 * A_AU
    for k in range(0, 360, 5):
        put(img, cx + Re * math.cos(math.radians(k)), cy + Re * 0.55 * math.sin(math.radians(k)), c('2a4a8a'))
        put(img, cx + Rm * math.cos(math.radians(k + 2)), cy + Rm * 0.55 * math.sin(math.radians(k + 2)), c('6a3a2a'))
    sun(img, cx, cy, 9 + ctx.kp, ctx.t)
    motes(img, ctx.t, 40, 0, 90, W, 250, c('6a6ac8'), 5, 2, 21)
    TE = 2.0; TM = TE * YEAR_D / 365.25
    ae = -u / TE * 6.283 + 1.0; am = -u / TM * 6.283 + 1.0
    # 꼬리
    for j in range(1, 14):
        put(img, cx + Re * math.cos(ae + j * 0.09), cy + Re * 0.55 * math.sin(ae + j * 0.09), c('4a7ac8'))
        put(img, cx + Rm * math.cos(am + j * 0.05), cy + Rm * 0.55 * math.sin(am + j * 0.05), c('c86a3a'))
    ex, ey = cx + Re * math.cos(ae), cy + Re * 0.55 * math.sin(ae)
    mx, my = cx + Rm * math.cos(am), cy + Rm * 0.55 * math.sin(am)
    sphere(img, ex, ey, 5, -ctx.t * 90, earth_tex(1.0), light=((cx - ex), (cy - ey), 4))
    mars(img, mx, my, 5, -ctx.t * 90, light=((cx - mx), (cy - my), 4))
    ne = int(u / TE); nm = int(u / TM)
    ctx.text(f'{ctx.TX["s2e"]} x{ne}', 348, CYAN, center=False, x=8)
    ctx.text(f'{ctx.TX["s2m"]} x{nm}', 348, ORANGE, center=False, x=TW - 8 - text_w(f'{ctx.TX["s2m"]} x{nm}'))
    ctx.text(ctx.TX['s2a'], pop_y(u, 40), GOLD, 2)
    ctx.text(ctx.TX['s2b'], 384)
    if u > 1.2: ctx.text(ctx.TX['s2c'], 404, CYAN)

def s3(ctx):
    img, u = ctx.img, ctx.u
    landscape(img, ctx.t)
    motes(img, ctx.t, 50, 0, 80, W, 210, c('f8d8b0'), 9, -2, 23, 2)
    p = ease((u - 0.3) / 1.8)
    hpa = P_EARTH_MB - (P_EARTH_MB - P_MARS_MB) * p
    gauge(img, 58, 176, 34, hpa / P_EARTH_MB)
    # 컵 속 물이 끓음
    cx, cb = 128, 232
    for yy in range(0, 30):
        hw = 13 - yy * 0.1
        for xx in range(int(-hw), int(hw) + 1):
            edge = abs(abs(xx) - int(hw)) < 1
            put(img, cx + xx, cb - yy, c('d8f0ff') if edge else (c('3a8ad8') if yy < 22 else c('b8dcf8')))
    rect(img, cx - 13, cb, cx + 14, cb + 1, c('d8f0ff'))
    boil = ease((u - 1.0) / 1.0)
    if boil > 0:
        r = np.random.default_rng(int(ctx.t * 15))
        for _ in range(int(24 * boil)):
            x = cx + r.uniform(-10, 10); y = cb - r.uniform(1, 22)
            put(img, x, y, c('ffffff'))
        for k in range(8):
            y = cb - 26 - ((ctx.t * 22 + k * 9) % 34); x = cx - 8 + k * 2.2 + 2 * math.sin(ctx.t * 3 + k)
            put(img, x, y, c('f4f0ec')); put(img, x + 1, y, c('d8d0c8'))
    ctx.text(ctx.TX['s3a'], pop_y(u, 40), GOLD, 2)
    ctx.text(f'{hpa:,.0f} hPa', 214 * 1.5 + 6, RED if p > 0.5 else WHITE, center=False, x=(58 - 28) * 1.5)
    ctx.text(ctx.TX['s3d'], 116 * 1.5, ORANGE, center=False, x=(128 - 22) * 1.5)
    if u > 1.0: ctx.text(ctx.TX['s3b'], 384)
    if u > 1.8: ctx.text(ctx.TX['s3c'], 404, CYAN)

def s4(ctx):
    img, u = ctx.img, ctx.u
    p = ease(u / 7.0)
    top = c('3a2a3a') * (1 - p) + c('0a0a1a') * p
    bot = c('b08a70') * (1 - p) + c('3a3448') * p
    sky_grad(img, top, bot, 0, 212)
    stars_fade(img, ctx.t, p, 9, 90, 180)
    # 해 주변 푸른 빛(화성 노을)
    sx, sy = 92, 150 + 50 * p
    for yy in range(-40, 41):
        for xx in range(-52, 53):
            d = math.hypot(xx, yy * 1.3)
            if d < 50:
                a = (1 - d / 50) ** 1.6 * 0.85
                x, y = int(sx + xx), int(sy + yy)
                if 0 <= x < W and 0 <= y < 212: img[y, x] = img[y, x] * (1 - a) + c('8ac8ff') * a
    fdisc(img, sx, sy, 5, c('f4fbff')); fdisc(img, sx, sy, 3, c('ffffff'))
    landscape_ground(img, ctx.t, p, u)
    motes(img, ctx.t, 40, 0, 120, W, 300, c('e8c8a8'), 8, -2, 17, 2)
    # 온도계
    temp_c = 0 - (0 - T_SHOW) * ease((u - 0.5) / 3.0)
    thermometer(img, 152, 96, 92, (temp_c + 80) / 110, c('7fe8ff') if temp_c < -20 else c('ff4a3a'))
    ctx.text(ctx.TX['s4a'], pop_y(u, 40), CYAN, 2)
    tv = f'{temp_c * 9 / 5 + 32:.0f}°F' if ctx.L == 'en' else f'{temp_c:.0f}°C'
    ctx.text(tv, 90 * 1.5 - 22, WHITE, center=False, x=TW - 12 - text_w(tv))
    if u > 1.0: ctx.text(ctx.TX['s4b'], 384)
    if u > 1.8: ctx.text(ctx.TX['s4c'], 404, CYAN)

def landscape_ground(img, t, dark, u=0.0):
    horizon = 212
    for x in range(W):
        h1 = horizon - 18 - 10 * math.sin(x * 0.035 + 1) - 5 * math.sin(x * 0.11)
        h2 = horizon - 6 - 6 * math.sin(x * 0.06 + 3) - 3 * math.sin(x * 0.23)
        rect(img, x, h1, x + 1, horizon, c('6a3a2a') * (1 - dark) + c('1a1018') * dark)
        put(img, x, h1, c('8a8aa8') * 0.4 + c('6a3a2a') * 0.6)
        rect(img, x, h2, x + 1, horizon, c('4a2a20') * (1 - dark) + c('120a10') * dark)
    for y in range(horizon, H):
        f = (y - horizon) / (H - horizon)
        img[y] = (c('6a3420') * (1 - f) + c('3a1a10') * f) * (1 - dark * 0.7)
    r = np.random.default_rng(12)
    for _ in range(40):
        x, y = r.random() * W, horizon + 3 + r.random() ** 1.6 * (H - horizon - 3)
        s = 1 + (y - horizon) / 30
        for yy in range(int(-s), 1):
            for xx in range(int(-s * 1.4), int(s * 1.4) + 1):
                put(img, x + xx, y + yy, c('1a0a08'))
    # 천천히 걷는 우주인
    step = int(t * 4) % 2
    suit_person(img, 22 + u * 9, 236 - step, 0.0, 3, t, limbs=0.5 * step)

SCENES = [(4, 10, s1), (10, 16, s2), (16, 22, s3), (22, 29, s4)]
SFX = [(0.0, 'whoosh', 0.6), (4.0, 'rise', 0.8), (5.0, 'tick', 1.0), (7.0, 'tick', 1.0), (9.0, 'tick', 1.0), (10.0, 'ding', 0.8),
       (16.0, 'zap', 0.8), (17.0, 'splash', 0.7), (22.0, 'whoosh', 0.8), (24.0, 'beep', 0.8)]

SRC_EN = ['NASA Mars Fact Sheet: surface gravity 3.73 m/s^2, solar day 24.6597 h, year 686.98 days, surface pressure 6.36 mb, ~95% CO2, average ~214 K',
          'Armstrong limit about 6.3 kPa (63 mb): below it, exposed body fluids like saliva boil at body temperature',
          'NASA/JPL: Mars sunsets look blue because fine dust scatters blue light near the Sun', 'NASA: Olympus Mons stands about 26 km above the surrounding plains (about 22 km above the Mars datum)']
SRC_KO = ['NASA 화성 자료표: 표면 중력 3.73m/s², 하루 24.6597시간, 1년 686.98일, 기압 6.36mb, 이산화탄소 약 95%, 평균 약 214K',
          '암스트롱 한계 약 6.3kPa(63mb): 이보다 낮으면 체온에서 침 같은 체액이 끓음', 'NASA/JPL: 화성 노을은 고운 먼지가 해 근처에서 푸른빛을 흩어서 푸르게 보임', 'NASA: 올림푸스 산은 주변 평원에서 약 26km(화성 기준면에서 약 22km)']
META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'title': 'What if you lived on Mars? 38% gravity', 'series': 'What If', 'ep': 19,
        'hook': f'On Mars you would weigh 38% of your Earth weight: {W_LB} lb feels like {W_LB * GR:.0f} lb, and every jump goes {1 / GR:.1f}x higher.',
        'body': [f'A day lasts {sol_h} h {sol_m} min {sol_s} s and a year 687 Earth days, so a 30-year-old is about {AGE_MARS:.0f} in Mars years.',
                 f'The air pressure is just {P_PCT:.1f}% of ours, and the air is 95% carbon dioxide. Without a suit, your saliva would boil.',
                 'It averages about -76°F (-60°C), and sunsets glow blue.', 'Simplified visuals for education. All art and music are made with code.'],
        'next': 'What If #20: What if Earth were crushed to a marble?', 'bonus': 'Olympus Mons on Mars is about 2.5 to 3 times as tall as Everest.',
        'question': 'Would you take a one-way ticket?', 'extra_tags': ['living on mars', 'mars gravity', 'mars colony'], 'sources': SRC_EN},
 'ko': {'channel': 'whatif_ko', 'title': '화성에서 산다면? 중력은 38%', 'series': '만약에', 'ep': 19,
        'hook': f'화성에선 몸무게가 지구의 38%예요. {W_KG}kg이 {W_KG * GR:.1f}kg처럼 느껴지고 점프는 {1 / GR:.1f}배 높아져요.',
        'body': [f'하루는 {sol_h}시간 {sol_m}분 {sol_s}초, 1년은 지구의 687일이라 지구 30살은 화성 나이로 약 {AGE_MARS:.0f}살이에요.',
                 f'기압은 지구의 {P_PCT:.1f}%뿐이고 공기의 95%가 이산화탄소. 우주복 없으면 침이 끓어요.',
                 '평균 기온은 약 -60°C, 노을은 푸르게 빛나요.', '이해를 돕기 위해 단순화한 그림입니다. 그림과 음악은 모두 코드로 만들었습니다.'],
        'next': '만약에 #20 지구를 구슬만 하게 누르면?', 'bonus': '화성의 올림푸스 산은 에베레스트의 약 2.5~3배 높이예요.',
        'question': '편도 티켓이라도 갈 건가요?', 'extra_tags': ['화성', '화성이주'], 'sources': SRC_KO},
}
