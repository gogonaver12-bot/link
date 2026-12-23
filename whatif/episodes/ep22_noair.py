"""만약에 #22 — 지구에 공기가 없으면? / What if Earth lost its atmosphere?"""
import math, numpy as np
from whatif_core import *
from wlib1723 import *

N = 22
S0 = 1361.0                 # 태양 상수 W/m²
ALB = 0.30                  # 지구 반사율(지금 값 그대로 둠)
SIG = 5.670374e-8
T_EFF = (S0 * (1 - ALB) / (4 * SIG)) ** 0.25        # 254.6 K
T_EFF_C = T_EFF - 273.15                             # -18.6 °C
T_NOW_C = 15.0
T_SHOW_C = -18.0                                     # 화면엔 '약 -18°C(약 0°F)'
GH = T_NOW_C - T_EFF_C                               # 온실 효과 약 33°C
def c2f(x): return x * 9 / 5 + 32
METEOR_T, METEOR_KG = 48.5, 44000                    # NASA: 하루 약 48.5톤(44,000kg)
CONSCIOUS_S = 15                                     # NASA: 진공에서 약 15초 의식
FACTS = {'t_effective_K': T_EFF, 't_effective_C': T_EFF_C, 't_effective_F': c2f(T_EFF_C), 'greenhouse_C': GH, 't_now_F': c2f(T_NOW_C),
         'meteor_tons_per_day': METEOR_T, 'meteor_kg_per_day': METEOR_KG, 'conscious_s': CONSCIOUS_S}
CHECKS = [f'Effective temperature T = (S(1-A)/(4 sigma))^0.25 with S = 1361 W/m^2, A = 0.30 -> {T_EFF:.1f} K = {T_EFF_C:.1f} C = {c2f(T_EFF_C):.0f} F',
          f'Today average about 15 C (59 F), so the greenhouse effect adds about {GH:.0f} C; shown as 15 C -> about -18 C (59 F -> about 0 F), albedo kept at 0.30',
          'NASA: about 48.5 US tons (44,000 kg) of meteoritic material falls on Earth each day; without air it would hit at full speed (11-72 km/s)',
          '1965 NASA vacuum-chamber accident: consciousness lost after about 12-15 seconds; sound cannot travel through air that is not there']

TX = {
 'en': dict(h1='What if Earth', h2='lost its air?', b1='The sky would turn black', b2='...and totally silent', next='Jump from space?',
            s1a='Sky goes black', s1b='No air to scatter sunlight', s1c='Stars at noon',
            s2a='Total silence', s2b='No air to carry sound', s2c=f"You'd pass out in ~{CONSCIOUS_S} seconds", s2d='HEY!',
            s3a='Deep freeze', s3b=f'Average: {c2f(T_NOW_C):.0f}°F -> about 0°F', s3c=f'({T_NOW_C:.0f}°C -> about {T_SHOW_C:.0f}°C)',
            s4a='Space rocks hit', s4b='No air to burn them up', s4c=f'About {METEOR_T:g} tons land every day'),
 'ko': dict(h1='지구에 공기가', h2='없으면?', b1='하늘이 까맣게 변하고', b2='소리가 사라져요', next='우주에서 점프?',
            s1a='하늘이 까맣게', s1b='햇빛을 흩뿌릴 공기가 없어요', s1c='한낮에도 별이 보여요',
            s2a='완전한 침묵', s2b='소리를 전할 공기가 없어요', s2c=f'약 {CONSCIOUS_S}초 만에 정신을 잃어요', s2d='야!',
            s3a='꽁꽁 얼어요', s3b=f'평균 {T_NOW_C:.0f}°C → 약 {T_SHOW_C:.0f}°C', s3c=f'온실효과 약 {T_NOW_C - T_SHOW_C:.0f}°C가 사라져요',
            s4a='운석이 그대로', s4b='공기가 없어 타지 않아요', s4c=f'하루 약 {METEOR_KG / 1000:.0f}톤이 떨어져요'),
}
TXS = {'s1a': 2, 's2a': 2, 's3a': 2, 's4a': 2}

def hook_art(ctx):
    img = ctx.img
    space_bg(img, ctx.t)
    cx, cy, R = W / 2, 196, 58 * (1 + 0.03 * ctx.kp)
    sphere(img, cx, cy, R, -10 - ctx.th * 35, earth_tex(1.0, clouds_t=ctx.th * 2), rim=c('7ac8ff'), halo=c('2a5aa8'))
    # 공기가 벗겨져 날아감(파란 입자)
    r = np.random.default_rng(7)
    for k in range(220):
        a = r.random() * 6.283; sp = 0.5 + r.random()
        d = R + 1 + ((r.random() * 40 + ctx.th * 18 * sp) % 46)
        a2 = a + (d - R) * 0.01
        col = c('dff4ff') if d < R + 10 else (c('7ac8ff') if d < R + 24 else c('2a5aa8'))
        x, y = cx + d * math.cos(a2), cy + d * math.sin(a2)
        put(img, x, y, col)
        if d < R + 18: put(img, x + 1, y, col); put(img, x, y + 1, col * 0.8)

def cta_art(ctx):
    img = ctx.img
    space_bg(img, ctx.t)
    # 지구 곡선 위 성층권에서 떨어지는 사람
    for k, col in enumerate((c('0a1a40'), c('16306a'), c('2a5aa8'))):
        fdisc(img, W / 2, 470, 272 - k * 4, col)
    sphere(img, W / 2, 470, 260, -160 - ctx.u * 4, earth_tex(1.0, clouds_t=ctx.u), rim=c('9adcff'), light=(-0.3, -0.9, 0.3))
    y = 120 + ctx.u * 26
    suit_person(img, W / 2 - 3 + 4 * math.sin(ctx.u * 3), y, ctx.u * 2.2, 3, ctx.t, limbs=1.0)

SKY = (c('2a6ad0'), c('a8d4f8'))
def _land(img, t, p):
    HZ = 222
    sky_grad(img, SKY[0], SKY[1], 0, HZ)
    if p > 0:   # 위에서부터 검게 벗겨짐
        front = p * (HZ + 60) - 30
        for y in range(HZ):
            a = np.clip((front - y) / 30.0, 0, 1)
            if a > 0: img[y] = img[y] * (1 - a) + c('000004') * a
    stars_fade(img, t, ease((p - 0.3) / 0.7), 13, 150, HZ - 30)
    # 해: 파란 하늘에선 노랗게 번지고, 공기가 없으면 하얀 원반
    sx, sy = 132, 76
    if p < 1:
        for yy in range(-24, 25):
            for xx in range(-24, 25):
                d = math.hypot(xx, yy)
                if d < 22:
                    a = (1 - d / 22) ** 2 * 0.7 * (1 - p)
                    x, y = sx + xx, sy + yy
                    if 0 <= x < W and 0 <= y < HZ: img[y, x] = img[y, x] * (1 - a) + c('fff0b0') * a
    fdisc(img, sx, sy, 7, c('ffe890') * (1 - p) + c('ffffff') * p); fdisc(img, sx, sy, 5, c('ffffff'))
    if p < 0.6:
        tmp = img.copy(); clouds_band(tmp, t, 20, 120, 8.0); m = (THR < (1 - p / 0.6)); img[m] = tmp[m]
    # 언덕·나무
    for x in range(W):
        h1 = HZ - 20 - 12 * math.sin(x * 0.03 + 0.6) - 5 * math.sin(x * 0.12)
        rect(img, x, h1, x + 1, HZ + 2, c('3a7a4a') * (1 - p * 0.5) + c('1a2a20') * p * 0.5)
    for y in range(HZ, H):
        f = (y - HZ) / (H - HZ); img[y] = (c('4a9a3a') * (1 - f) + c('2a6a2a') * f) * (1 - 0.45 * p)
    for tx0 in (18, 52, 150, 168):
        for k in range(16):
            rect(img, tx0 - 6 + abs(k - 8) // 2, HZ - 16 + k, tx0 + 6 - abs(k - 8) // 2, HZ - 15 + k, c('1e5a28') * (1 - 0.5 * p))
        rect(img, tx0, HZ, tx0 + 2, HZ + 5, c('5a3a1a'))
    return HZ

def s1(ctx):
    img, u = ctx.img, ctx.u
    p = ease((u - 1.0) / 2.2)
    HZ = _land(img, ctx.t, p)
    # 벗겨지는 경계에서 위로 날아가는 공기 입자
    if 0.8 < u < 3.6:
        front = p * (HZ + 60) - 30
        r = np.random.default_rng(int(ctx.t * 15))
        for _ in range(60):
            x = r.random() * W; y = front - r.random() * 24
            put(img, x, y, c('9ad0f4')); put(img, x, y - 1, c('dff4ff'))
    motes(img, ctx.t, 60, 0, 0, W, HZ - 30, c('ffffff'), 3, 0, 71, 2)
    draw_person(img, 60 + u * 9, 248, c('e04040'), ctx.t * 1.6, 0.0, 1.0, 4)
    ctx.text(ctx.TX['s1a'], pop_y(u, 40), GOLD, 2)
    if u > 1.6: ctx.text(ctx.TX['s1b'], 384)
    if u > 2.6: ctx.text(ctx.TX['s1c'], 404, CYAN)

def s2(ctx):
    img, u = ctx.img, ctx.u
    _land(img, ctx.t, 1.0)
    motes(img, ctx.t, 60, 0, 0, W, 190, c('ffffff'), 4, 0, 51, 2)
    px, py = 52, 250
    draw_person(img, px, py, c('3a7ae0'), 0.0, 0.0, 1.0, 3)
    draw_person(img, 140 - 3 * math.sin(ctx.t * 2), 250, c('f0c030'), ctx.t * 1.2, 0.0, 1.0, 3)
    # 외치는 소리 물결: 처음엔 나가다가 곧 사라짐
    fade = max(0.0, 1 - u / 1.4)
    for k in range(4):
        rr = ((u * 30 + k * 9) % 36) + 6
        if fade <= 0: break
        for a in range(-40, 41, 8):
            if THR[int(py - 20) % H, (a + 40) // 8 % W] < fade:
                put(img, px + 8 + rr * math.cos(math.radians(a)), py - 20 + rr * math.sin(math.radians(a)), c('ffffff'))
    # 물음표 말풍선(소리가 안 감)
    if u > 1.6:
        bob = 2 * math.sin(ctx.t * 5)
        bx, by = 146, 200 + bob
        rect(img, bx - 11, by - 13, bx + 12, by + 9, c('ffffff')); outline_rect(img, bx - 12, by - 14, bx + 13, by + 10, c('0a0614'))
        for k in range(4): rect(img, bx - 4 - k, by + 9 + k, bx - 2 - k, by + 10 + k, c('ffffff'))
        ctx.text('?', (by - 13) * 1.5 + 2, RED, 2, center=False, x=bx * 1.5 - 10)
    # 초시계
    clockface(img, 30, 112, 14, 0.0)
    a = (u / CONSCIOUS_S) * 6.283 - math.pi / 2
    for d in range(11): put(img, 30 + d * math.cos(a), 112 + d * math.sin(a), c('ff3040'))
    ctx.text(f'{max(0, CONSCIOUS_S - int(u))} s', 132 * 1.5, RED, center=False, x=30 * 1.5 - 10)
    if u < 1.4: ctx.text(ctx.TX['s2d'], (py - 40) * 1.5, WHITE, center=False, x=(px - 4) * 1.5)
    ctx.text(ctx.TX['s2a'], pop_y(u, 40), GOLD, 2)
    if u > 1.0: ctx.text(ctx.TX['s2b'], 384)
    if u > 2.0: ctx.text(ctx.TX['s2c'], 404, RED)

def s3(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t)
    p = ease((u - 0.5) / 3.5)
    lim = 72 - 46 * p
    def frost(lat, lon, v, X, Y, base=earth_tex(1.0, clouds_t=None)):
        col = base(lat, lon, v, X, Y)
        nz = 5 * np.sin(np.radians(lon * 4)) + 3 * np.sin(np.radians(lon * 9 + 30))
        ice = np.abs(lat) > lim + nz
        col[ice] = ICER[np.clip(v[ice], 0, 4)]
        return col
    sphere(img, 72, 190, 54 * (1 + 0.02 * ctx.kp), -ctx.t * 20, frost)
    tc = T_NOW_C + (T_SHOW_C - T_NOW_C) * ease((u - 0.5) / 3.0)
    thermometer(img, 152, 108, 96, (tc + 30) / 55, c('ff4a3a') if tc > 0 else c('7fe8ff'))
    tv = f'{int(round(c2f(tc))) + 0}°F' if ctx.L == 'en' else f'{int(round(tc)) + 0}°C'
    ctx.text(tv, 100 * 1.5 - 20, WHITE, center=False, x=TW - 10 - text_w(tv))
    # 눈송이
    motes(img, ctx.t, 50, 0, 70, W, 260, c('ffffff'), 2, 8, 61, 1)
    ctx.text(ctx.TX['s3a'], pop_y(u, 40), CYAN, 2)
    if u > 1.0: ctx.text(ctx.TX['s3b'], 384)
    if u > 1.8: ctx.text(ctx.TX['s3c'], 404, CYAN)

def s4(ctx):
    img, u = ctx.img, ctx.u
    HZ = 222
    rect(img, 0, 0, W, HZ, c('000004'))
    stars_fade(img, ctx.t, 1.0, 13, 150, HZ - 10)
    # 메마른 회색 땅
    for x in range(W):
        h1 = HZ - 14 - 8 * math.sin(x * 0.04 + 1) - 3 * math.sin(x * 0.17)
        rect(img, x, h1, x + 1, HZ + 2, c('4a4a50')); put(img, x, h1, c('8a8a90'))
    for y in range(HZ, H):
        f = (y - HZ) / (H - HZ); img[y] = c('6a6a6a') * (1 - f) + c('3a3a3e') * f
    # 떨어지는 돌(빛나지 않음 — 공기가 없으니까) + 부딪힐 때 번쩍
    for k in range(8):
        period = 1.0; t0 = k * 0.29
        ph = ((u - t0) % period) / period
        n = int((u - t0) // period)
        if u < t0: continue
        r = np.random.default_rng(k * 31 + n)
        gx = 14 + r.random() * 152; gy = HZ + 5 + r.random() * 26
        sx, sy = gx - 70, gy - 260
        if ph < 0.35:
            f = ph / 0.35
            x, y = sx + (gx - sx) * f, sy + (gy - sy) * f
            for j in range(22):
                put(img, x - j * 0.27, y - j, c('7a7a84') if j < 10 else c('3a3a44')); put(img, x - j * 0.27 + 1, y - j, c('3a3a44'))
            fdisc(img, x, y, 3, c('6a625a')); fdisc(img, x - 0.6, y - 0.6, 2, c('b8b0a8')); put(img, x - 1.5, y - 1.5, c('f0e8e0'))
        else:
            a = ph - 0.35
            # 남는 구덩이
            for yy in range(-3, 4):
                for xx in range(-8, 9):
                    e = (xx / 8) ** 2 + (yy / 3) ** 2
                    if e <= 1: put(img, gx + xx, gy + yy, c('2a2a2e') if e < 0.55 else (c('a8a8ae') if yy < 0 else c('4a4a50')))
            if a < 0.14:
                fdisc(img, gx, gy - 2, 11 - a * 50, c('fff8e0')); fdisc(img, gx, gy - 2, 6 - a * 30, c('ffffff'))
            for j in range(18):
                aa = math.pi + j / 17 * math.pi
                d = a * 70 * (0.6 + 0.4 * ((j * 7) % 5) / 4)
                put(img, gx + d * math.cos(aa) * 1.3, gy + d * math.sin(aa) * 0.9 + a * a * 90, c('c8c0b8')); put(img, gx + d * math.cos(aa) * 1.3 + 1, gy + d * math.sin(aa) * 0.9 + a * a * 90, c('8a8a90'))
    ctx.text(ctx.TX['s4a'], pop_y(u, 40), GOLD, 2)
    if u > 1.0: ctx.text(ctx.TX['s4b'], 384)
    if u > 1.8: ctx.text(ctx.TX['s4c'], 404, ORANGE)

SCENES = [(4, 10, s1), (10, 16, s2), (16, 22, s3), (22, 29, s4)]
SFX = [(0.0, 'whoosh', 0.8), (5.0, 'whoosh', 1.0), (6.0, 'zap', 0.7), (10.0, 'beep', 0.9), (16.0, 'rise', 0.6), (17.0, 'tick', 1.0),
       (22.35, 'boom', 0.6), (22.72, 'boom', 0.5), (23.09, 'boom', 0.5), (24.0, 'boom', 0.5), (26.0, 'boom', 0.5)]

SRC_EN = ['NASA Earth Fact Sheet: black-body temperature 254 K (about -19 C) vs average 288 K (15 C); radiative balance with S = 1361 W/m^2, albedo 0.30 gives about 255 K',
          'NASA: about 48.5 tons (44,000 kg) of meteoritic material falls on Earth each day',
          'Scientific American (1965 NASA vacuum-chamber accident): consciousness lost after about 12-15 seconds; NASA Moon Fact Sheet: airless Moon equator swings from about 95 K to 390 K (-290 °F to +240 °F)']
SRC_KO = ['NASA 지구 자료표: 흑체 온도 254K(약 -19°C), 평균 288K(15°C) — 복사 평형 S = 1361W/m², 반사율 0.30 → 약 255K(-18°C)',
          'NASA: 하루 약 44,000kg(약 44톤)의 운석 물질이 지구에 떨어짐', '사이언티픽 아메리칸(1965년 NASA 진공실 사고): 약 12~15초 만에 의식 잃음, NASA 달 자료표: 공기 없는 달은 약 -178°C~+117°C']
META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'title': 'What if Earth lost its air? A 0°F planet', 'series': 'What If', 'ep': 22,
        'hook': 'Strip away the atmosphere and the sky turns black, no sound can travel through the air, and you would pass out in about 15 seconds.',
        'body': ['Without air to scatter sunlight, you could see stars at noon.',
                 f'With no greenhouse effect, the average temperature drops from about 59°F (15°C) to about 0°F ({T_SHOW_C:.0f}°C), and with no air to spread heat, days bake and nights freeze.',
                 f'About {METEOR_T:g} tons of space rock and dust arrive every day. With no air, it would hit the ground at full speed.',
                 'Simplified visuals for education. All art and music are made with code.'],
        'next': 'What If #23: What if you jumped from space?', 'bonus': 'The Moon has almost no air, which is why its sky is black even in daylight.',
        'question': 'What would you miss most: sound, blue sky, or breathing?', 'extra_tags': ['no atmosphere', 'earth without air', 'greenhouse effect'], 'sources': SRC_EN},
 'ko': {'channel': 'whatif_ko', 'title': f'지구에 공기가 없으면? 평균 {T_SHOW_C:.0f}°C', 'series': '만약에', 'ep': 22,
        'hook': '공기가 사라지면 하늘은 까맣게, 소리는 완전히 사라지고, 사람은 약 15초 만에 정신을 잃어요.',
        'body': ['햇빛을 흩뿌릴 공기가 없어 한낮에도 별이 보여요.', f'온실효과가 사라져 평균 기온이 약 15°C에서 약 {T_SHOW_C:.0f}°C로 떨어지고, 열을 옮길 공기가 없어 낮엔 뜨겁고 밤엔 꽁꽁 얼어요.',
                 f'하루 약 {METEOR_KG / 1000:.0f}톤의 우주 돌과 먼지가 타지 않고 그대로 땅에 부딪혀요.', '이해를 돕기 위해 단순화한 그림입니다. 그림과 음악은 모두 코드로 만들었습니다.'],
        'next': '만약에 #23 우주에서 뛰어내리면?', 'bonus': '달은 공기가 거의 없어서 낮에도 하늘이 까매요.',
        'question': '소리, 파란 하늘, 숨쉬기 중 뭐가 제일 아쉬울까요?', 'extra_tags': ['공기가없으면', '온실효과'], 'sources': SRC_KO},
}
