"""만약에 #3 — 태양이 사라지면? / What if the Sun vanished?"""
import math, numpy as np
from whatif_core import *
from wk_lib import *

N = 3
AU_KM = 149597870.7
C_KMS = 299792.458
LIGHT_S = AU_KM / C_KMS                       # 499.0 s = 8 min 19 s
V_ORB_KMS = 29.78                             # NASA Earth fact sheet, mean orbital velocity
V_ORB_KMH = V_ORB_KMS * 3600                  # 107,208 km/h
KM_PER_DAY = V_ORB_KMH * 24                   # 2.573 million km per day
DAYS_PER_AU = AU_KM / KM_PER_DAY              # 58.1 days
MOON_SIDEREAL_D = 27.32
DAYS_PER_SEC = 17.0                           # time-lapse speed in scene 2
FACTS = {'light_travel_s': LIGHT_S, 'light_travel_min': LIGHT_S / 60, 'orbital_speed_kmh': V_ORB_KMH,
         'orbital_speed_mph': V_ORB_KMH * MPH, 'km_per_day': KM_PER_DAY, 'days_per_AU': DAYS_PER_AU}
CHECKS = [f'1 AU 149,597,870.7 km / c 299,792.458 km/s = {LIGHT_S:.1f} s = {int(LIGHT_S // 60)} min {LIGHT_S % 60:.0f} s',
          f'Earth orbital speed 29.78 km/s x 3600 = {V_ORB_KMH:,.0f} km/h = {V_ORB_KMH * MPH:,.0f} mph',
          f'At that speed Earth covers {KM_PER_DAY / 1e6:.3f} million km per day, so 1 AU takes {DAYS_PER_AU:.1f} days (scene 2 time-lapse uses the same ratio)',
          'Changes in gravity travel at the speed of light, so Earth keeps orbiting the empty spot for the same 8 min 19 s',
          'Live Science (Summers, GMU): Earth would cool ~20 C (36 F) per day at first; most of the world below freezing within 2-3 days; deep-sea vents could keep some life going']

SPD_EN = f'{fmt(V_ORB_KMH * MPH)} mph'
TX = {
 'en': dict(h1='What if the Sun', h2='vanished?', b1='Earth would fly off in a straight', b2=f'line at {SPD_EN}', next='Fall thru Earth?',
            s1a='Still sunny for', s1b='Light takes that long to get here', s1c='Gravity changes travel that fast', s1d='Lights out.', s1e='Sun',
            s2a='Straight line!', s2b='Day {d}', s2c='{s}, no turning', s2d='{d} so far', s2e='The Moon still orbits Earth', s2f='old orbit', s2g='Mars orbit',
            s3a='Deep freeze', s3b='Day {d}', s3c='Most places drop below', s3d='freezing in just 2 to 3 days', s3f='32°F',
            s4a='Plants stop', s4b='No light, no photosynthesis', s4c='But deep-sea vents could keep', s4d='some life going for a long time'),
 'ko': dict(h1='태양이 갑자기', h2='사라지면?', b1='지구가 시속 10만 7천km로', b2='일직선으로 날아가요', next='지구 관통 터널?',
            s1a='아직 밝은 시간', s1b='햇빛이 지구까지 오는 시간', s1c='중력이 끊기는 것도 빛의 속도', s1d='불이 꺼졌다', s1e='태양',
            s2a='일직선 직진!', s2b='{d}일째', s2c='시속 {s}로 직진', s2d='지금까지 {d}', s2e='달은 계속 지구를 돌아요', s2f='원래 궤도', s2g='화성 궤도',
            s3a='꽁꽁 얼어요', s3b='{d}일째', s3c='2~3일이면 대부분 지역이', s3d='영하로 떨어져요', s3f='0°C',
            s4a='식물 멈춤', s4b='빛이 없으면 광합성도 끝', s4c='하지만 심해 열수구 근처', s4d='생명은 오래 버틸 수 있어요'),
}

EARTH_LIGHT = (-0.92, -0.12, 0.38)

def _glitch_sun(img, cx, cy, R, t, a):
    tmp = img.copy(); sun(tmp, cx, cy, R, t)
    if a < 1:
        # scan-line glitch: some rows vanish / shift while the Sun "flickers"
        for y in range(int(cy - R * 1.5), int(cy + R * 1.5)):
            if 0 <= y < H:
                k = (y * 7 + int(t * 20)) % 5
                if k < 2: tmp[y] = np.roll(tmp[y], 3 if k == 0 else -3, 0)
                elif k == 2: tmp[y] = img[y]
    img[:] = tmp

def hook_art(ctx):
    img, th = ctx.img, ctx.th
    space_bg(img, ctx.t)
    ph = th % 2.0
    a = 0.4 if (0.75 < ph < 1.0 or 1.75 < ph < 1.9) else 1.0
    _glitch_sun(img, 18, 150, 26, ctx.t, a)
    rings_glow(img, 18, 150, 30, c('ff9a30'), n=3, step=4, strength=0.22 * a)
    globe(img, 104, 196, 46 * (1 + 0.03 * ctx.kp), 40 + th * 30, light=EARTH_LIGHT, t=ctx.t)
    if a < 1:
        m = ellipse_mask(104, 196, 47, 47); darken(img, 0.35, m)

def cta_art(ctx):
    img, th = ctx.img, ctx.th
    space_bg(img, ctx.t)
    cx, cy, R = 90, 200, 54
    globe(img, cx, cy, R * (1 + 0.03 * ctx.kp), 20 + th * 30, t=ctx.t)
    rect(img, cx - 4, cy - R + 1, cx + 5, cy + R, c('0c0604'))
    rect(img, cx - 5, cy - R + 1, cx - 4, cy + R, c('8a5a30')); rect(img, cx + 5, cy - R + 1, cx + 6, cy + R, c('4a2a14'))
    yy = cy - (R - 10) * math.cos(th * 2.4)
    up = math.sin(th * 2.4) < 0
    person(img, cx + 1, yy + 6, 1, upside=False)
    for k in range(1, 4):
        put(img, cx - 2, yy - 6 - k * 3 * (1 if not up else -1) + 12 * up, c('c8d8ff')); put(img, cx + 3, yy - 8 - k * 3 * (1 if not up else -1) + 12 * up, c('c8d8ff'))

def s1(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t, 1.0)
    sx, sy, ex, ey = 24, 176, 146, 176
    # ghost of the Sun
    if u > 0.3:
        circle(img, sx, sy, 16, c('5a3a2a'), dash=2, ph=ctx.t * 0.5)
        label(ctx, ctx.TX['s1e'], sx + 2, sy + 20, (170, 110, 80))
    # debris where the Sun was
    if u < 2.4:
        r = np.random.default_rng(31)
        for k in range(90):
            a, v = r.random() * 6.28, 10 + r.random() * 36
            d = v * u; col = SUNR[4 - min(4, int(u * 2.0))] if k % 3 else SUNR[2]
            if u < 2.4 - r.random() * 1.0: blk(img, sx + d * math.cos(a), sy + d * math.sin(a), 1 + (k % 5 == 0), col)
    frontu = min(1.0, u / 5.0)
    fx = sx + 18 + (ex - 26 - sx - 18) * frontu
    # last sunlight still travelling toward Earth (a widening beam)
    for row in range(9):
        for x0 in range(0, W, 10):
            x = (x0 + row * 5 + ctx.t * 46) % (W + 10) - 5
            if fx < x < ex - 24:
                spread = (x - sx) / (ex - sx)
                yy = sy + (row - 4) * (2 + 3.2 * spread)
                rect(img, x, yy, x + 5, yy + 1, c('ffe07a') if row % 2 else c('ffaa3a'))
    globe(img, ex, ey, 26 * (1 + 0.03 * ctx.kp), 40 + ctx.t * 30, light=EARTH_LIGHT, t=ctx.t)
    if u >= 5.0:
        k = ease((u - 5.0) / 0.4); m = ellipse_mask(ex, ey, 28, 28)
        darken(img, 0.8 * k, m)
        r = np.random.default_rng(5)
        for _ in range(34):
            a, d = r.random() * 6.28, r.random() * 22
            if math.sin(ctx.t * 5 + a * 9) > -0.2: put(img, ex + d * math.cos(a), ey + d * math.sin(a), c('ffd070'))
    if u < 0.25: flash(img, (0.25 - u) / 0.25 * 0.85, c('fff4c0'))
    rem = LIGHT_S * (1 - frontu)
    ctx.text(ctx.TX['s1a'], 40, GOLD, 2)
    ctx.text(tclock(rem), 84, RED if u >= 5.0 else WHITE, 3)
    if u >= 5.0: ctx.text(ctx.TX['s1d'], 316, WHITE, 2)
    if u > 1.0: ctx.text(ctx.TX['s1b'], 376)
    if u > 2.5: ctx.text(ctx.TX['s1c'], 396, CYAN)

def s2(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t, 0.6)
    ox, oy, R = 46, 200, 70                       # 70 px = 1 AU
    circle(img, ox, oy, R * 1.524, c('3a2420'), dash=2)
    label(ctx, ctx.TX['s2g'], 128, 100, (170, 110, 90))
    circle(img, ox, oy, R, c('2a3468'), dash=3, ph=0.0)
    for k in (-3, -2, -1, 0, 1, 2, 3):
        put(img, ox + k, oy + k, c('5a4a6a')); put(img, ox + k, oy - k, c('5a4a6a'))
    label(ctx, ctx.TX['s2f'], ox, oy + 8, (110, 120, 170))
    days = u * DAYS_PER_SEC
    px = days / DAYS_PER_AU * R
    exx, eyy = ox + px, oy - R
    for x in range(int(ox), int(exx), 3): put(img, x, eyy, c('6a8ad0'))
    globe(img, exx, eyy, 11 * (1 + 0.04 * ctx.kp), 40 + ctx.t * 60, clouds=False, light=(-0.4, -0.4, 0.8), t=ctx.t)
    ma = days / MOON_SIDEREAL_D * 2 * math.pi
    mx, my = exx + 19 * math.cos(ma), eyy + 19 * math.sin(ma) * 0.9
    circle(img, exx, eyy, 19, c('202850'), dash=2, sy=0.9)
    ball(img, mx, my, 3.2, MOONR[1:], outline_col=c('000000'))
    for k in range(1, 5):
        put(img, exx + 14 + k * 3 + (ctx.t * 20) % 3, eyy - 4 + (k % 3) * 4, c('8ab4ff'))
    ctx.text(ctx.TX['s2a'], 40, GOLD, 2)
    ctx.text(ctx.tx('s2b', d=int(days)), 84, WHITE, 2)
    s = ctx.spd(V_ORB_KMH) if ctx.L == 'en' else f'{fmt(V_ORB_KMH)}km'
    ctx.text(ctx.tx('s2c', s=s), 376)
    ctx.text(ctx.tx('s2d', d=ctx.dist(days * KM_PER_DAY)), 396, ORANGE)
    if u > 2.0: ctx.text(ctx.TX['s2e'], 416, CYAN)

SNOW = None
def _lake_mask():
    return ellipse_mask(104, 238, 62, 14)

def s3(ctx):
    img, u = ctx.img, ctx.u
    vgrad(img, 0, 240, c('02030c'), c('0c1430'))
    stars(img, ctx.t, seed=8, n=160, y1=200, bright=1.15)
    # hills
    for x in range(W):
        hy = 206 + 9 * math.sin(x * 0.045 + 1) + 4 * math.sin(x * 0.13)
        rect(img, x, hy, x + 1, H, c('0e1a1c'))
        rect(img, x, hy, x + 1, hy + 1, mix(c('20343a'), c('c8d8f0'), ease(u / 4)))
    # little house with a warm window
    hx, hy = 40, 214
    rect(img, hx, hy - 12, hx + 18, hy + 2, c('2a2230')); outline(img, poly_mask([(hx, hy - 12), (hx + 18, hy - 12), (hx + 18, hy + 2), (hx, hy + 2)]), c('080610'))
    roof = poly_mask([(hx - 3, hy - 12), (hx + 9, hy - 22), (hx + 21, hy - 12)])
    fill(img, roof, mix(c('4a2a2a'), c('d8e4f4'), ease(u / 3))); outline(img, roof, c('080610'))
    flick = 0.8 + 0.2 * math.sin(ctx.t * 13)
    rect(img, hx + 6, hy - 8, hx + 12, hy - 3, c('ffb850') * flick)
    rect(img, hx + 13, hy - 26, hx + 16, hy - 16, c('2a2230'))
    particles(img, 4, 10, ctx.t, hx + 14, hy - 28, 3, -9, 3, 2.2, [c('6a6a7a'), c('4a4a58'), c('2a2a36')])
    # lake that freezes from the shore inward
    lk = _lake_mask()
    D = np.hypot((XX + 0.5 - 104) / 62, (YY + 0.5 - 238) / 14)
    fr = 1.0 - ease(u / 5.2) * 1.05
    water = lk & (D < fr)
    ice = lk & ~water
    wave = (np.sin(XX * 0.6 + ctx.t * 4) > 0.75) & water
    img[water] = c('0a2a4a'); img[wave] = c('2a5a8a')
    img[ice] = c('a8c8e8')
    crack = ice & (((XX * 3 + YY * 7) % 23 == 0) | ((XX * 5 - YY * 3) % 31 == 0))
    img[crack] = c('6a90c0')
    outline(img, lk, c('050a12'))
    # thermometer
    tx0, ty0, ty1 = 10, 108, 222
    rect(img, tx0, ty0, tx0 + 7, ty1, c('101826')); outline(img, poly_mask([(tx0, ty0), (tx0 + 7, ty0), (tx0 + 7, ty1), (tx0, ty1)]), c('c8d0e0'))
    ball(img, tx0 + 3.5, ty1 + 4, 6, ramp('7a1010', 'c02020', 'ff5050', 'ffa0a0'), outline_col=c('c8d0e0'))
    zero_y = 170
    level = 120 + ease(u / 6.0) * 75          # crosses the freezing mark around day 2
    rect(img, tx0 + 2, level, tx0 + 5, ty1 + 1, c('e02828'))
    rect(img, tx0 + 2, level, tx0 + 3, ty1 + 1, c('ff7070'))
    for yy in range(ty0 + 6, ty1, 8): rect(img, tx0 + 7, yy, tx0 + 10, yy + 1, c('8a92a8'))
    rect(img, tx0 + 7, zero_y, tx0 + 14, zero_y + 1, c('7fe8ff'))
    ctx.text(ctx.TX['s3f'], LY(zero_y) - 8, CYAN, center=False, x=LX(tx0 + 16))
    # snow / frost flakes
    r = np.random.default_rng(12)
    for k in range(70):
        x = (r.random() * W + math.sin(ctx.t * 1.3 + k) * 4) % W
        y = (r.random() * 260 + ctx.t * (10 + 10 * r.random())) % 260
        if u > 0.4 + (k % 9) * 0.3: put(img, x, y, c('e8f0ff') if k % 3 else c('a8b8d8'))
    d = min(3.0, u / 5.5 * 3.0)  # day 0 -> 3
    ctx.text(ctx.TX['s3a'], 40, GOLD, 2)
    ctx.text(ctx.tx('s3b', d=f'{d:.1f}'), 84, WHITE, 2)
    if u > 1.0: ctx.text(ctx.TX['s3c'], 376)
    if u > 1.0: ctx.text(ctx.TX['s3d'], 396, CYAN)

LEAF = ramp('1a4a1a', '2e7a2a', '5aaa3a', '9ad060')
DEAD = ramp('3a2a14', '6a4a20', '8a6a30', 'a88a48')
def _plant(img, x, y, wilt, t):
    # stem curve droops as it wilts
    px, py = float(x), float(y)
    for k in range(22):
        ang = -math.pi / 2 + wilt * 1.6 * (k / 22) ** 1.6 + 0.05 * math.sin(t * 2)
        px += math.cos(ang) * 1.3; py += math.sin(ang) * 1.3
        blk(img, px, py, 2, mix(c('3a8a2a'), c('6a5020'), wilt))
        if k in (7, 12, 17, 21):
            for s in (-1, 1):
                for j in range(7):
                    lx = px + s * j * 1.2; ly = py + j * (0.2 + wilt * 1.0) - (3.5 - abs(j - 3.5)) * (0.7 - wilt * 0.6)
                    blk(img, lx, ly, 2, mix(LEAF[3 - (j > 2) - (j > 4)], DEAD[3 - (j > 2) - (j > 4)], wilt))

def s4(ctx):
    img, u = ctx.img, ctx.u
    # top: frozen surface at night
    vgrad(img, 0, 150, c('03040e'), c('101838'))
    stars(img, ctx.t, seed=21, n=90, y1=130)
    rect(img, 0, 140, W, 150, c('c8d4e8')); rect(img, 0, 140, W, 141, c('ffffff'))
    wilt = ease((u - 0.5) / 4.0)
    for i, x in enumerate((30, 68, 108, 148)):
        rect(img, x - 6, 132, x + 7, 141, c('6a3a24')); rect(img, x - 7, 130, x + 8, 132, c('8a4a2a'))
        _plant(img, x, 130, min(1, wilt * (0.8 + 0.1 * i)), ctx.t + i)
    r = np.random.default_rng(12)
    for k in range(40):
        x = (r.random() * W + math.sin(ctx.t * 1.3 + k) * 4) % W
        y = 70 + (r.random() * 70 + ctx.t * (8 + 8 * r.random())) % 70
        put(img, x, y, c('e8f0ff') if k % 3 else c('a8b8d8'))
    # band for the caption
    rect(img, 0, 150, W, 186, c('06060e')); rect(img, 0, 150, W, 151, c('2a2a40')); rect(img, 0, 185, W, 186, c('2a2a40'))
    # bottom: deep sea vent
    vgrad(img, 186, H, c('03102a'), c('000308'))
    for x in range(W):
        fy = 300 + 4 * math.sin(x * 0.08) + 2 * math.sin(x * 0.31)
        rect(img, x, fy, x + 1, H, c('1e1812')); put(img, x, fy, c('3a2e22'))
    chim = poly_mask([(76, 302), (83, 246), (97, 246), (106, 302)])
    shade_fill(img, chim, ramp('1a1410', '3a2e24', '5a4a38'), lx=-0.8, ly=0.0)
    outline(img, chim, c('000000'))
    glow = 0.8 + 0.2 * math.sin(ctx.t * 9)
    rect(img, 84, 245, 96, 249, c('ff6a20') * glow)
    rings_glow(img, 90, 246, 4, c('ff7a30'), n=3, step=3, strength=0.25 * glow)
    r = np.random.default_rng(7)
    for k in range(60):
        life = 2.6; a = (ctx.t + r.random() * life) % life
        x = 90 + (r.random() - 0.5) * 8 + (r.random() - 0.5) * 18 * a + math.sin(ctx.t * 2 + k) * a * 2
        y = 242 - 22 * a * (0.7 + 0.5 * r.random())
        if y > 190: blk(img, int(x), int(y), 2, [c('5a5048'), c('3a342e'), c('24201c'), c('16120e')][min(3, int(a / life * 4))])
    for i, wx in enumerate((44, 52, 58, 64, 118, 124, 132, 140, 148)):
        sway = math.sin(ctx.t * 2 + i) * 2
        hgt = 14 + (i * 5) % 10
        for k in range(hgt):
            put(img, wx + sway * k / hgt, 300 - k, c('e8e0d0') if k % 4 else c('c8c0b0'))
        blk(img, wx + sway - 1, 300 - hgt - 2, 3, c('e83040'))
    for k in range(16):
        x = (r.random() * W + math.sin(ctx.t + k) * 3); y = 300 - ((ctx.t * 12 + r.random() * 100) % 100)
        put(img, x, y, c('3a8aa8'))
    ctx.text(ctx.TX['s4a'], 40, GOLD, 2)
    ctx.text(ctx.TX['s4b'], 84, WHITE)
    if u > 2.0: ctx.text(ctx.TX['s4c'], 236)
    if u > 2.0: ctx.text(ctx.TX['s4d'], 256, CYAN)

SCENES = [(4, 10, s1), (10, 16, s2), (16, 22, s3), (22, 29, s4)]
SFX = [(4.0, 'zap', 1.0), (4.0, 'boom', 0.8), (9.0, 'whoosh', 0.9), (10.0, 'rise', 0.7), (16.0, 'rumble', 0.5), (22.0, 'ding', 0.6), (24.0, 'splash', 0.5)]

SRC_EN = ['NASA Earth fact sheet: mean distance 149.6 million km, mean orbital speed 29.78 km/s',
          'Light travel time: 149,597,870.7 km / 299,792.458 km/s = 499 s (8 min 19 s)',
          'Live Science, "What would happen to Earth if the sun suddenly vanished?" (M. Summers, George Mason Univ.; T. Cronin, MIT): cools ~36 F (20 C) a day at first, almost the whole world below freezing in 2 to 3 days; vent microbes survive by chemosynthesis', 'NASA Science, Sun facts: the Sun holds 99.8% of the solar system’s mass']
SRC_KO = ['NASA 지구 자료: 태양까지 평균 1억 4,960만 km, 평균 공전 속도 초속 29.78km',
          '빛 이동 시간: 149,597,870.7km ÷ 초속 299,792.458km = 499초(8분 19초)',
          'Live Science "태양이 갑자기 사라지면 지구는?" (조지메이슨대 M. Summers, MIT T. Cronin): 처음엔 하루 약 20℃씩 식고 2~3일이면 거의 전 세계가 영하, 열수구 미생물은 화학합성으로 생존', 'NASA Science 태양 자료: 태양은 태양계 질량의 99.8%']
META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'title': 'What if the Sun vanished? 8 minutes of daylight left', 'series': 'What If', 'ep': 3,
        'hook': f'If the Sun vanished, we would not notice for 8 minutes 19 seconds. Then Earth would fly off in a straight line at {SPD_EN}.',
        'body': ['Sunlight and gravity both travel at the speed of light, so for 8 min 19 s nothing changes.',
                 f'After that Earth leaves its orbit in a straight line at about {SPD_EN}. The Moon keeps orbiting Earth.',
                 'Most places would drop below freezing within 2 to 3 days. Plants stop photosynthesis, but life near deep-sea vents could hang on.',
                 'Simplified visuals for education. All art and music are made with code.'],
        'next': 'What If #4: What if you fell through a tunnel through Earth?', 'bonus': 'The Sun holds 99.8% of all the mass in the solar system.',
        'question': 'What would you do with the last 8 minutes?', 'extra_tags': ['sun disappeared', 'no sun', 'speed of light'], 'sources': SRC_EN},
 'ko': {'channel': 'whatif_ko', 'title': '태양이 사라지면? 8분 뒤 생기는 일', 'series': '만약에', 'ep': 3,
        'hook': '태양이 사라져도 8분 19초 동안은 아무도 몰라요. 그다음 지구는 시속 약 10만 7천km로 일직선으로 날아가요.',
        'body': ['햇빛도 중력의 변화도 빛의 속도로 오기 때문에 8분 19초 동안은 그대로예요.',
                 '그 뒤 지구는 궤도를 벗어나 시속 약 107,208km로 똑바로 날아가요. 달은 계속 지구를 돌아요.',
                 '2~3일이면 대부분 지역이 영하로 떨어지고 광합성도 멈춰요. 하지만 심해 열수구 근처 생명은 오래 버틸 수 있어요.',
                 '이해를 돕기 위해 단순화한 그림입니다. 그림과 음악은 모두 코드로 만들었습니다.'],
        'next': '만약에 #4 지구를 관통하는 터널에 떨어지면?', 'bonus': '태양은 태양계 전체 질량의 99.8%를 차지해요.',
        'question': '마지막 8분 동안 뭘 하실 건가요?', 'extra_tags': ['태양이사라지면', '빛의속도'], 'sources': SRC_KO},
}
