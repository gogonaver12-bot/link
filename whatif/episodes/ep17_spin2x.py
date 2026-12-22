"""만약에 #17 — 지구가 2배 빨리 돌면? / What if Earth spun twice as fast?"""
import math, numpy as np
from whatif_core import *
from wlib1723 import *

N = 17
# ---- 숫자(모두 계산) ----
SIDEREAL_S = 86164.0905                 # 항성일(초)
YEAR_D = 365.256363                     # 항성년(일)
R_EQ_M = 6378137.0                      # 적도 반지름(m, WGS84)
GM = 3.986004418e14                     # 지구 GM (m^3/s^2)
G0 = 9.80665                            # 표준 중력
OMEGA = 2 * math.pi / SIDEREAL_S
CIRC_KM = 2 * math.pi * R_EQ_M / 1000
V_NOW = CIRC_KM / (SIDEREAL_S / 3600)                     # 1,674 km/h
V_2X = 2 * V_NOW                                          # 3,349 km/h
SID2_H = SIDEREAL_S / 2 / 3600                            # 11.97 h
SOLAR2_H = 1 / (1 / SID2_H - 1 / (YEAR_D * 24))           # 11.98 h (태양일)
A_NOW = OMEGA ** 2 * R_EQ_M                               # 0.0339 m/s^2
A_2X = 4 * A_NOW
PCT_NOW = A_NOW / G0 * 100                                # 0.35 %
PCT_2X = A_2X / G0 * 100                                  # 1.38 %
LESS_THAN_TODAY = (1 - (1 - PCT_2X / 100) / (1 - PCT_NOW / 100)) * 100   # 1.04 %
W_LB, W_KG = 150.0, 70.0
W_LB_2X = W_LB * (1 - LESS_THAN_TODAY / 100); W_KG_2X = W_KG * (1 - LESS_THAN_TODAY / 100)
V_SOUND = 340.3 * 3.6
MACH_2X = V_2X / V_SOUND
G_GRAV_EQ = GM / R_EQ_M ** 2
FLOAT_DAY_H = 2 * math.pi * math.sqrt(R_EQ_M / G_GRAV_EQ) / 3600   # 1.41 h
FLOAT_X = SIDEREAL_S / 3600 / FLOAT_DAY_H                          # 17x
SEA_SHIFT_KM = 1.5 * OMEGA ** 2 * R_EQ_M ** 2 / G0 / 1000          # 33 km (평형 해수면 적도-극 차이 변화)
FACTS = {'v_equator_now_kmh': V_NOW, 'v_equator_2x_kmh': V_2X, 'v_equator_2x_mph': V_2X * MPH, 'day_2x_solar_h': SOLAR2_H,
         'centrifugal_now_pct_g': PCT_NOW, 'centrifugal_2x_pct_g': PCT_2X, 'lighter_than_today_pct': LESS_THAN_TODAY,
         'mach_2x': MACH_2X, 'float_day_h': FLOAT_DAY_H, 'float_speedup_x': FLOAT_X, 'equilibrium_sea_shift_km': SEA_SHIFT_KM}
CHECKS = [f'Equator speed = 2*pi*6378.137 km / 23.934 h = {V_NOW:,.0f} km/h ({V_NOW * MPH:,.0f} mph); doubled = {V_2X:,.0f} km/h ({V_2X * MPH:,.0f} mph)',
          f'Sidereal day halves to {SID2_H:.2f} h; solar day = 1/(1/{SID2_H:.3f} - 1/8766) = {SOLAR2_H:.2f} h (about 12 h, ~6 h daylight at the equator)',
          f'Centrifugal acceleration now = omega^2 R = {A_NOW:.4f} m/s^2 = {PCT_NOW:.2f}% of g; at 2x spin it is 4x = {A_2X:.4f} m/s^2 = {PCT_2X:.2f}% of g',
          f'Weight vs today at the equator = (1-{PCT_2X / 100:.4f})/(1-{PCT_NOW / 100:.4f}) -> {LESS_THAN_TODAY:.2f}% lighter: 150 lb -> {W_LB_2X:.1f} lb, 70 kg -> {W_KG_2X:.1f} kg',
          f'{V_2X:,.0f} km/h / 1,225 km/h (speed of sound) = Mach {MACH_2X:.1f}; the air spins along, so nobody feels it',
          f'Floating at the equator needs omega^2 R = GM/R^2 -> day of {FLOAT_DAY_H:.2f} h = {FLOAT_X:.0f}x today',
          f'Extra centrifugal potential 1.5*omega^2*R^2 -> equilibrium sea level equator-minus-pole change ~ {SEA_SHIFT_KM:.0f} km (>> 3.7 km mean ocean depth), so water piles toward the equator']

TX = {
 'en': dict(h1='What if Earth', h2='spun 2x faster?', b1='A day would last 12 hours', b2=f'Equator: {fmt(V_2X * MPH)} mph', next='Oceans drained?',
            s1a='1 day = 12 hours', s1b='6 hours of day, 6 of night', s1c='(at the equator)', s1d='DAY', s1e='NIGHT',
            s2a='Equator speed', s2l=['Airliner', 'Sound', 'Today', 'At 2x spin'], s2b=f'That is Mach {MACH_2X:.1f}...', s2c="but you'd never feel it",
            s3a="You'd weigh less", s3b=f'About {LESS_THAN_TODAY:.0f}% lighter at the equator', s3c=f'(spin already takes off {PCT_NOW:.2f}%)', s3u='lb',
            s4a='Oceans rush to', s4b='the equator', s4c='High latitudes could drain', s4d='Equator land goes under'),
 'ko': dict(h1='지구가 2배', h2='빨리 돌면?', b1='하루가 12시간으로', b2=f'적도 시속 {fmt(V_2X)}km', next='바다가 빠지면?',
            s1a='하루 = 12시간', s1b='낮 6시간, 밤 6시간', s1c='(적도 기준)', s1d='낮', s1e='밤',
            s2a='적도의 속도', s2l=['여객기', '소리', '지금', '2배 회전'], s2b=f'마하 {MACH_2X:.1f}의 속도지만', s2c='우리는 전혀 못 느껴요',
            s3a='몸무게가 줄어요', s3b=f'적도에서 약 {LESS_THAN_TODAY:.0f}% 가벼워져요', s3c=f'(지금도 {PCT_NOW:.2f}% 덜 나가요)', s3u='kg',
            s4a='바다가 적도로', s4b='몰려가요', s4c='고위도 바다는 마를 수도', s4d='적도의 낮은 땅은 잠겨요'),
}
TXS = {'s1a': 2, 's2a': 2, 's3a': 2, 's4a': 2, 's4b': 2}

SUN_L = (-0.85, -0.2, 0.45)

def _streaks(img, cx, cy, R, t, n=10):
    for k in range(n):
        a0 = t * 7 + k * 6.283 / n; rr = R + 5 + (k % 3) * 4
        for j in range(9):
            a = a0 - j * 0.045
            put(img, cx + rr * math.cos(a), cy + rr * 0.42 * math.sin(a), c('ffffff') if j < 3 else c('5a7ab8'))

def hook_art(ctx):
    img = ctx.img; th = ctx.th
    space_bg(img, ctx.t, 3.0)
    sun(img, 18, 118, 11, ctx.t)
    cx, cy, R = W / 2, 196, 60 * (1 + 0.03 * ctx.kp)
    _streaks(img, cx, cy, R, th, 12)
    sphere(img, cx, cy, R, 60 - th * 150, earth_tex(1.0, clouds_t=th * 4), light=SUN_L, rim=c('7ac8ff'), halo=c('2a5aa8'), ambient=0.12)
    # 앞쪽 띠(뒤 띠 위에 다시)
    for k in range(12):
        a0 = th * 7 + k * 6.283 / 12; rr = R + 5 + (k % 3) * 4
        if math.sin(a0) > 0.1:
            for j in range(9):
                a = a0 - j * 0.045
                put(img, cx + rr * math.cos(a), cy + rr * 0.42 * math.sin(a), c('ffffff') if j < 3 else c('5a7ab8'))

def cta_art(ctx):
    img = ctx.img
    space_bg(img, ctx.t)
    w = 0.55 + 0.45 * math.cos(ctx.u * 2.6)
    sphere(img, W / 2, 196, 58 * (1 + 0.03 * ctx.kp), 160 - ctx.u * 25, earth_tex(w), rim=c('d8b880'), ambient=0.2)

def s1(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t, 1.0)
    cx, cy, R = 104, 196, 56 * (1 + 0.025 * ctx.kp)
    sun(img, 4, 196, 24, ctx.t)
    rot = 120 - ctx.t * 60
    sphere(img, cx, cy, R, rot, earth_tex(1.0, clouds_t=ctx.t * 3), light=(-0.9, -0.05, 0.3), rim=c('7ac8ff'), halo=c('2a5aa8'), ambient=0.1, night=0.04)
    # 밤쪽 도시 불빛(땅 위 점)
    r = np.random.default_rng(3)
    for _ in range(140):
        la, lo = r.uniform(-55, 65), r.uniform(-180, 180)
        x, y, vis = proj(la, lo, rot, cx, cy, R)
        if vis and x > cx + R * 0.12:
            ty, tx = int((90 - la) * 2), int((lo + 180) * 2) % TXW
            if LAND[ty, tx] and ((int(ctx.t * 5) + int(lo)) % 7): put(img, x, y, c('ffd870'))
    # 시계: 시침이 2배 빨리
    clockface(img, 150, 110, 15, ctx.t * 4.0)
    put(img, 150, 92, c('ff5a5a'))
    # 적도 점(사람) — 낮↔밤 넘나듦
    ex, ey, vis = proj(0, 20, rot, cx, cy, R)
    if vis:
        rect(img, ex - 1, ey - 1, ex + 2, ey + 2, c('ff3040') if int(ctx.t * 4) % 2 else c('ffffff'))
    ctx.text(ctx.TX['s1a'], pop_y(u, 40), GOLD, 2)
    ctx.text(ctx.TX['s1d'], 340, GOLD, center=False, x=8)
    ctx.text(ctx.TX['s1e'], 340, (150, 160, 230), center=False, x=TW - 8 - text_w(ctx.TX['s1e']))
    if u > 0.8: ctx.text(ctx.TX['s1b'], 384)
    if u > 1.3: ctx.text(ctx.TX['s1c'], 404, CYAN)

def s2(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t, 6.0)
    # 속도선
    r = np.random.default_rng(int(ctx.t * 20))
    for _ in range(16):
        y = int(r.integers(80, 250)); x = int(r.integers(-30, W)); ln = int(r.integers(8, 26))
        for xx in range(max(0, x), min(W, x + ln)): img[y, xx] = img[y, xx] * 0.5 + c('5a6aa8') * 0.5
    items = [(f'{ctx.TX["s2l"][0]} {ctx.spd(900)}', 900, (220, 225, 235)), (f'{ctx.TX["s2l"][1]} {ctx.spd(V_SOUND)}', V_SOUND, (127, 232, 255)),
             (f'{ctx.TX["s2l"][2]} {ctx.spd(V_NOW)}', V_NOW, (255, 216, 90)), (f'{ctx.TX["s2l"][3]} {ctx.spd(V_2X)}', V_2X, (255, 90, 90))]
    bars(ctx, items, top=100, gap=40, maxv=V_2X)
    # 마지막 막대 끝 지구(회전)
    ap = u - 3 * BEAT * 0.8
    if ap > 0:
        bw = int(150 * eob(ap / 0.26)); y = 100 + 3 * 40
        sphere(img, min(W - 9, 14 + bw + 2), y + 6, 7, -ctx.t * 300, earth_tex(1.0), light=SUN_L)
    ctx.text(ctx.TX['s2a'], 40, GOLD, 2)
    if u > 2.4: ctx.text(ctx.TX['s2b'], pop_y(u - 2.4, 384), RED)
    if u > 3.0: ctx.text(ctx.TX['s2c'], 404, CYAN)

SKYD = ramp('3a6ad0', '5a8ae0', '8ab4f0', 'b8d8f8')
def _palm(img, x, base, t):
    for k in range(34):
        bx = x + int(3 * math.sin(k / 34 * 1.6)); put(img, bx, base - k, c('6a4a2a')); put(img, bx + 1, base - k, c('4a3018'))
    tx, ty = x + 3, base - 34
    for i in range(6):
        a = -math.pi + i / 5 * math.pi + 0.08 * math.sin(t * 3 + i)
        for d in range(16):
            sag = (d / 16) ** 2 * 6
            put(img, tx + d * math.cos(a), ty + d * math.sin(a) * 0.5 + sag, c('2e8a2e') if d % 3 else c('1a5a1a'))
            put(img, tx + d * math.cos(a), ty + d * math.sin(a) * 0.5 + sag + 1, c('1a5a1a'))

def s3(ctx):
    img, u = ctx.img, ctx.u
    # 해가 6초 동안 빠르게 하늘을 가로지름 → 하늘색이 바뀜
    ph = u / ctx.dur
    sx = -10 + ph * (W + 20); sy = 190 - 70 * math.sin(math.pi * ph)
    lowness = 1 - math.sin(math.pi * ph)
    top = c('2a5ac0') * (1 - lowness * 0.5) + c('1a1a50') * lowness * 0.5
    bot = c('a8d0f8') * (1 - lowness * 0.6) + c('ff9a5a') * lowness * 0.6
    sky_grad(img, top, bot, 0, 236)
    sun(img, sx, sy, 10, ctx.t)
    # 바다·모래
    rect(img, 0, 222, W, 236, c('2a78c8'))
    for x in range(0, W, 6):
        put(img, (x + int(ctx.t * 8)) % W, 224 + (x // 6) % 3 * 4, c('bfe8ff'))
    rect(img, 0, 236, W, H, c('e4c488')); rect(img, 0, 236, W, 238, c('f4e0a8'))
    for x in range(0, W, 7): put(img, x + 3, 250 + (x * 7) % 30, c('c49858'))
    _palm(img, 22, 238, ctx.t); _palm(img, 158, 240, ctx.t + 1)
    # 저울 + 사람
    sxc, sbase = W / 2, 238
    sbase = 246
    rect(img, sxc - 24, sbase - 8, sxc + 24, sbase, c('d8dce8')); rect(img, sxc - 24, sbase - 8, sxc + 24, sbase - 6, c('ffffff'))
    rect(img, sxc - 24, sbase - 2, sxc + 24, sbase, c('8a94b0')); rect(img, sxc - 8, sbase - 6, sxc + 8, sbase - 3, c('1a2a1a'))
    outline_rect(img, sxc - 25, sbase - 9, sxc + 25, sbase + 1, c('0a0614'))
    # 숫자판으로 가는 줄
    for yy in range(124, sbase - 9, 3): put(img, sxc + 28, yy, c('ffffff'))
    lift = int(2 * ease((u - 0.8) / 2.0))
    draw_person(img, sxc - 6, sbase - 8 - lift, c('e04040'), 0.0, 0.0, 1.0, 4)
    # 위로 당기는 화살표(바깥쪽 힘)
    if u > 0.8:
        for k in range(2):
            yy = sbase - 52 - ((ctx.t * 20 + k * 10) % 20)
            arrow(img, sxc - 22, yy + 14, sxc - 22, yy, c('7fe8ff'), 3); arrow(img, sxc - 21, yy + 14, sxc - 21, yy, c('7fe8ff'), 3)
    # 숫자판
    rect(img, sxc - 32, 92, sxc + 32, 122, c('0a0614')); rect(img, sxc - 30, 94, sxc + 30, 120, c('1a2a1a'))
    for k in range(5): rect(img, sxc - 30, 96 + k * 5, sxc + 30, 97 + k * 5, c('16261a'))
    p = ease((u - 0.8) / 2.2)
    if ctx.L == 'en': val = W_LB - (W_LB - W_LB_2X) * p
    else: val = W_KG - (W_KG - W_KG_2X) * p
    jit = 0.1 * math.sin(ctx.t * 25) * (0 < p < 1)
    ctx.text(f'{val + jit:5.1f} {ctx.TX["s3u"]}', 92 * 1.5 + 2, LIME, 2)
    ctx.text(ctx.TX['s3a'], pop_y(u, 40), GOLD, 2)
    if u > 1.0: ctx.text(ctx.TX['s3b'], 384)
    if u > 1.6: ctx.text(ctx.TX['s3c'], 404, CYAN)

def s4(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t, 1.0)
    p = ease((u - 0.6) / 4.0)
    cx, cy, R = W / 2, 194, 64 * (1 + 0.025 * ctx.kp)
    nz = lambda lat, lon: 4 * np.sin(np.radians(lon * 3)) + 3 * np.sin(np.radians(lon * 7 + 40))
    dryfn = lambda lat, lon, dep: (np.abs(lat) > 72 - 34 * p + nz(lat, lon)) & (dep < 0.15 + 0.9 * p)
    floodfn = lambda lat, lon: np.abs(lat) < (13 + nz(lat, lon) * 0.5) * p
    rot = 0 - u * 14
    sphere(img, cx, cy, R, rot, earth_tex(1.0, dryfn=dryfn, floodfn=floodfn, clouds_t=None), rim=c('7ac8ff'), halo=c('2a5aa8'))
    # 적도로 흐르는 화살표
    for side in (-1, 1):
        for k in range(3):
            f = (u * 1.1 + k / 3) % 1
            ay = cy + side * R * (0.85 - 0.6 * f); ax = cx - 32 + k * 32
            # 바깥(위·아래)에서 적도 쪽을 가리키는 화살표: 꼬리 ay -> 머리 ay - side*10
            for d in range(11):
                for w0 in (-1, 1): put(img, ax + w0, ay - side * d, c('0a1838'))
                put(img, ax, ay - side * d, c('ffffff'))
            for k2 in range(1, 4):
                for w0 in range(-k2, k2 + 1): put(img, ax + w0, ay - side * (10 - k2), c('ffffff'))
    # 적도선
    for lo in range(-180, 180, 4):
        x, y, vis = proj(0, lo, rot, cx, cy, R)
        if vis and (lo // 4) % 2: put(img, x, y, c('ffd85a'))
    ctx.text(ctx.TX['s4a'], pop_y(u, 36), GOLD, 2); ctx.text(ctx.TX['s4b'], 76, GOLD, 2)
    if u > 1.2: ctx.text(ctx.TX['s4c'], 384, ORANGE)
    if u > 2.0: ctx.text(ctx.TX['s4d'], 404, CYAN)

SCENES = [(4, 10, s1), (10, 16, s2), (16, 22, s3), (22, 29, s4)]
SFX = [(0.0, 'whoosh', 0.7), (4.0, 'whoosh', 1.0), (4.5, 'tick', 1.0), (5.0, 'tick', 1.0), (10.0, 'rise', 1.0), (11.5, 'zap', 0.8),
       (16.0, 'beep', 1.0), (17.0, 'beep', 1.0), (18.0, 'ding', 0.8), (22.0, 'splash', 1.0), (22.5, 'rumble', 0.8)]

SRC_EN = ['WGS84: equatorial radius 6,378.137 km; sidereal day 23 h 56 m 4 s -> equator speed 1,674 km/h (1,040 mph)',
          'Centrifugal acceleration at the equator = omega^2 R = 0.0339 m/s^2 (0.35% of g); it scales with spin rate squared',
          'NOAA Ocean Service: average ocean depth about 3,682 m; equilibrium sea level shift from extra spin computed from the centrifugal potential']
SRC_KO = ['WGS84 적도 반지름 6,378.137km, 항성일 23시간 56분 4초 → 적도 속도 시속 1,674km',
          '적도의 원심 가속도 = ω²R = 0.0339m/s²(중력의 0.35%), 회전 속도의 제곱에 비례',
          'NOAA: 바다 평균 깊이 약 3,682m — 회전이 빨라질 때 바닷물 이동은 원심 퍼텐셜로 계산']
META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'title': 'What if Earth spun 2x faster? A 12-hour day', 'series': 'What If', 'ep': 17,
        'hook': f'If Earth spun twice as fast, a day would last 12 hours and the equator would whip around at {fmt(V_2X * MPH)} mph.',
        'body': [f'Sunrise to sunset at the equator would take only about 6 hours.',
                 f'You would weigh about {LESS_THAN_TODAY:.0f}% less at the equator (the spin already takes off {PCT_NOW:.2f}% today).',
                 'Oceans would rush toward the equator, flooding low land there while high-latitude seas drain.',
                 'Simplified visuals for education. All art and music are made with code.'],
        'next': 'What If #18: What if the oceans drained?', 'bonus': f'To float at the equator, Earth would need to spin {FLOAT_X:.0f}x faster: a {FLOAT_DAY_H:.1f}-hour day.',
        'question': 'What would you do with a 12-hour day?', 'extra_tags': ['earth spin faster', '12 hour day', 'earth rotation'], 'sources': SRC_EN},
 'ko': {'channel': 'whatif_ko', 'title': '지구가 2배 빨리 돌면? 하루가 12시간', 'series': '만약에', 'ep': 17,
        'hook': f'지구가 2배 빨리 돌면 하루는 12시간, 적도는 시속 {fmt(V_2X)}km로 돌아요.',
        'body': ['적도에서는 해가 뜨고 지는 데 약 6시간이면 끝나요.',
                 f'적도에서 몸무게가 약 {LESS_THAN_TODAY:.0f}% 가벼워져요(지금도 회전 때문에 {PCT_NOW:.2f}% 덜 나가요).',
                 '바닷물이 적도로 몰려 적도의 낮은 땅은 잠기고, 고위도 바다는 마를 수 있어요.',
                 '이해를 돕기 위해 단순화한 그림입니다. 그림과 음악은 모두 코드로 만들었습니다.'],
        'next': '만약에 #18 바닷물이 다 빠지면?', 'bonus': f'적도에서 몸이 둥 뜨려면 지금보다 {FLOAT_X:.0f}배, 하루 {FLOAT_DAY_H:.1f}시간으로 돌아야 해요.',
        'question': '하루가 12시간이면 뭘 하고 싶나요?', 'extra_tags': ['지구자전', '하루12시간'], 'sources': SRC_KO},
}
