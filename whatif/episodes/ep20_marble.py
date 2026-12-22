"""만약에 #20 — 지구를 구슬만 하게 누르면? / What if Earth were crushed to a marble?"""
import math, numpy as np
from whatif_core import *
from wlib1723 import *

N = 20
G = 6.67430e-11; M_E = 5.9722e24; C = 299792458.0
R_E_M = 6371.0e3
RS = 2 * G * M_E / C ** 2                         # 8.87 mm
DIAM_MM = RS * 2 * 1000
SQUEEZE = R_E_M / RS                              # 7.2억 배
RHO = M_E / (4 / 3 * math.pi * RS ** 3)
V_ESC = math.sqrt(2 * G * M_E / R_E_M) / 1000     # 11.19 km/s
MOON_KM = 384400
FACTS = {'schwarzschild_radius_mm': RS * 1000, 'diameter_mm': DIAM_MM, 'diameter_in': DIAM_MM / 25.4, 'squeeze_factor': SQUEEZE,
         'density_kg_m3': RHO, 'escape_now_km_s': V_ESC, 'escape_now_mph': V_ESC * 3600 * MPH, 'moon_km': MOON_KM}
CHECKS = [f'Schwarzschild radius r = 2GM/c^2 = 2 x 6.674e-11 x 5.972e24 / (2.998e8)^2 = {RS * 1000:.2f} mm -> diameter {DIAM_MM:.1f} mm = {DIAM_MM / 25.4:.2f} in (marble-sized)',
          f'6,371 km / {RS * 1000:.2f} mm = {SQUEEZE / 1e6:,.0f} million times smaller in radius',
          f'Escape speed today sqrt(2GM/R) = {V_ESC:.1f} km/s = {V_ESC * 3600 * MPH:,.0f} mph; at the horizon it equals the speed of light',
          'Gravity outside depends only on mass, so the Moon (384,400 km) keeps the same orbit']

def _r_str(ctx, m):
    if ctx.L == 'en':
        mi = m / 1609.344
        if mi >= 10: return f'{fmt(mi)} mi'
        ft = m / 0.3048
        if ft >= 10: return f'{fmt(ft)} ft'
        return f'{m / 0.0254:.2f} in'
    if m >= 10000: return f'{fmt(m / 1000)} km'
    if m >= 10: return f'{fmt(m)} m'
    if m >= 0.1: return f'{m * 100:.0f} cm'
    return f'{m * 1000:.1f} mm'

TX = {
 'en': dict(h1='What if Earth', h2='became a marble?', b1='It would become a black hole', b2=f'just {DIAM_MM / 25.4:.1f} inches wide', next='Basketball Sun?',
            s1a='Squeeze it...', s1b=f'{SQUEEZE / 1e6:,.0f} million times smaller', s1c='Radius: {v}',
            s2a='A black hole', s2b=f'Only {DIAM_MM / 25.4:.1f} in ({DIAM_MM / 10:.1f} cm) wide', s2c='About the size of a marble', s2m='marble',
            s3a='Moon keeps going', s3b='Same mass = same pull', s3c=f'Orbit unchanged: {fmt(MOON_KM * MPH)} mi',
            s4a='Escape speed', s4l='Today', s4r='Marble', s4b=f'{fmt(round(V_ESC * 3600 * MPH, -3))} mph -> light speed', s4c='Not even light gets out'),
 'ko': dict(h1='지구를 구슬만큼', h2='누르면?', b1='블랙홀이 돼요', b2=f'지름 겨우 {DIAM_MM / 10:.1f}cm', next='태양이 농구공?',
            s1a='꾹 누르면...', s1b=f'반지름이 약 {SQUEEZE / 1e8:.1f}억 배 작게', s1c='반지름 {v}',
            s2a='블랙홀 탄생', s2b=f'지름 겨우 {DIAM_MM / 10:.1f}cm', s2c='딱 구슬만 해요', s2m='구슬',
            s3a='달은 그대로', s3b='질량이 같으면 당기는 힘도 같아요', s3c=f'달까지 {fmt(MOON_KM)}km 그대로',
            s4a='탈출 속도', s4l='지금', s4r='구슬 지구', s4b=f'초속 {V_ESC:.1f}km → 빛의 속도', s4c='빛조차 못 빠져나와요'),
}
TXS = {'s1a': 2, 's2a': 2, 's3a': 2, 's4a': 2}

# 렌즈 효과용 별밭(2배 크기, 흐르며 반복)
_r = np.random.default_rng(42)
SF = np.zeros((H * 2, W * 2, 3)); SF[:] = c('04030e')
for _ in range(2600):
    x, y, b = _r.integers(0, W * 2), _r.integers(0, H * 2), _r.random()
    SF[y, x] = c('ffffff') if b > 0.8 else (c('9a9ae8') if b > 0.45 else c('3a3a7a'))
for _ in range(60):   # 큰 별 몇 개
    x, y = _r.integers(1, W * 2 - 1), _r.integers(1, H * 2 - 1)
    SF[y, x] = c('ffffff'); SF[y - 1, x] = SF[y + 1, x] = SF[y, x - 1] = SF[y, x + 1] = c('8a8ad8')
for _ in range(5):    # 은하 얼룩
    gx, gy = _r.integers(0, W * 2), _r.integers(0, H * 2)
    for k in range(120):
        a, d = _r.random() * 6.28, abs(_r.normal(0, 6))
        x, y = int(gx + d * math.cos(a) * 1.8) % (W * 2), int(gy + d * math.sin(a)) % (H * 2)
        SF[y, x] = SF[y, x] * 0.5 + c('6a4a9a') * 0.5

def lens_bg(img, cx, cy, thetaE, shadow, t, drift=(10.0, 4.0)):
    """점 질량 렌즈: 보이는 자리 θ -> 원래 자리 β = θ - θE²/θ. 별밭이 흐르며 블랙홀 둘레로 휘어 보임."""
    dx = XX + 0.5 - cx; dy = YY + 0.5 - cy
    r = np.hypot(dx, dy) + 1e-6
    beta = r - thetaE ** 2 / r
    sx = (cx + dx * beta / r + t * drift[0]).astype(int) % (W * 2)
    sy = (cy + dy * beta / r + t * drift[1]).astype(int) % (H * 2)
    out = SF[sy, sx]
    # 아인슈타인 고리 근처 살짝 밝게
    ring = np.exp(-((r - thetaE) / 1.6) ** 2)[..., None]
    out = out + ring * c('2a2a5a') * 0.6
    out[r < shadow] = 0
    # 광자 고리(주황 테두리, 위쪽이 더 밝게 반짝 돌기)
    edge = (r >= shadow) & (r < shadow + 1.6)
    ang = np.arctan2(dy, dx)
    br = 0.6 + 0.4 * np.cos(ang + 2.2 - t * 1.5)
    out[edge] = (c('ffd890')[None] * br[edge][:, None] + c('a04010')[None] * (1 - br[edge][:, None]))
    img[:] = out

def _squeeze_arrows(img, cx, cy, R, t, col=None):
    col = c('ffd85a') if col is None else col
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        d = R + 10 + 4 * math.sin(t * 6.283 * 2)
        x0, y0 = cx + (d + 12) * math.cos(a), cy + (d + 12) * math.sin(a)
        x1, y1 = cx + d * math.cos(a), cy + d * math.sin(a)
        arrow(img, x0, y0, x1, y1, col, 3); arrow(img, x0 + 1, y0, x1 + 1, y1, col, 3)

def hook_art(ctx):
    img = ctx.img
    space_bg(img, ctx.t)
    sq = 1 - 0.05 * abs(math.sin(ctx.th * math.pi))
    R = 56 * sq * (1 + 0.02 * ctx.kp)
    sphere(img, W / 2, 196, R, -20 - ctx.th * 30, earth_tex(1.0, clouds_t=ctx.th), rim=c('7ac8ff'), halo=c('2a5aa8'))
    _squeeze_arrows(img, W / 2, 196, R, ctx.th)

def cta_art(ctx):
    img = ctx.img
    space_bg(img, ctx.t)
    bounce = abs(math.sin(ctx.u * math.pi)) * 18
    y = 214 - bounce
    fdisc(img, W / 2, y, 34 + ctx.kp * 2, c('3a1a08')); fdisc(img, W / 2, y, 30 + ctx.kp * 2, c('7a3010'))
    basketball(img, W / 2, y, 26, ctx.u * 140)
    rect(img, W / 2 - 22 + bounce * 0.3, 244, W / 2 + 22 - bounce * 0.3, 246, c('1a1028'))

def s1(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t)
    p = ease((u - 0.4) / 3.6)
    logR = math.log(R_E_M) * (1 - p) + math.log(RS) * p
    rm = math.exp(logR)
    Rpx = 66 * (1 - p) + 0.8 * p            # 화면 크기는 로그 눈금으로 줄어듦
    cx, cy = W / 2, 196
    t_bh = 4.0
    if u < t_bh:
        if Rpx >= 1.2:
            sphere(img, cx, cy, Rpx, -20 - ctx.t * 30, earth_tex(1.0), rim=c('ffd8a0') if p > 0.6 else c('7ac8ff'), ambient=0.18 + 0.5 * p)
        else:
            fdisc(img, cx, cy, 1.0, c('ffffff'))
        _squeeze_arrows(img, cx, cy, max(Rpx, 3), ctx.t)
        # 뜨거워지는 빛 입자
        r = np.random.default_rng(int(ctx.t * 20))
        for _ in range(int(30 * p)):
            a = r.random() * 6.28; d = Rpx + 3 + r.random() * 14
            put(img, cx + d * math.cos(a), cy + d * math.sin(a), SUNR[3])
    else:
        a = u - t_bh
        lens_bg(img, cx, cy, 6 + 10 * eob(a / 0.6), 3 + 3 * eob(a / 0.6), ctx.t)
        if a < 0.3: flash(img, (0.3 - a) / 0.3 * 0.9)
    ctx.text(ctx.TX['s1a'], pop_y(u, 40), GOLD, 2)
    ctx.text(ctx.TX['s1b'], 384)
    ctx.text(ctx.tx('s1c', v=_r_str(ctx, rm)), 404, CYAN if u < t_bh else GOLD)

def _marble(img, cx, cy, R, t):
    for yy in range(int(-R) - 1, int(R) + 2):
        for xx in range(int(-R) - 1, int(R) + 2):
            d = math.hypot(xx, yy)
            if d <= R:
                sw = math.sin(math.atan2(yy, xx) * 2 + d * 0.6 - t * 2)
                col = c('2a8ad8') if sw > 0.4 else (c('8ad8ff') if sw > -0.2 else c('1a4a9a'))
                if d > R - 1.2: col = c('bfe8ff')
                put(img, cx + xx, cy + yy, col)
    put(img, cx - R * 0.4, cy - R * 0.45, c('ffffff')); put(img, cx - R * 0.4 + 1, cy - R * 0.45, c('ffffff'))

def s2(ctx):
    img, u = ctx.img, ctx.u
    cx, cy = 76, 186
    lens_bg(img, cx, cy, 22 * (1 + 0.04 * ctx.kp), 9, ctx.t)
    # 옆에 진짜 구슬(같은 크기 비교)
    _marble(img, 150, 186, 9, ctx.t)
    # 자: 두 지름
    for (x0, x1) in ((cx - 9, cx + 9), (141, 159)):
        rect(img, x0, 205, x1 + 1, 206, c('ffd85a')); rect(img, x0, 202, x0 + 1, 209, c('ffd85a')); rect(img, x1, 202, x1 + 1, 209, c('ffd85a'))
    ctx.text(f'{DIAM_MM / 10:.1f} cm' if ctx.L == 'ko' else f'{DIAM_MM / 25.4:.1f} in', 212 * 1.5, GOLD, center=False, x=(cx - 14) * 1.5)
    ctx.text(ctx.TX['s2m'], 212 * 1.5, (200, 220, 255), center=False, x=(150 - 13) * 1.5)
    ctx.text(ctx.TX['s2a'], pop_y(u, 40), GOLD, 2)
    if u > 0.8: ctx.text(ctx.TX['s2b'], 384)
    if u > 1.4: ctx.text(ctx.TX['s2c'], 404, CYAN)

def s3(ctx):
    img, u = ctx.img, ctx.u
    cx, cy = W / 2, 190
    lens_bg(img, cx, cy, 9, 3, ctx.t, (6.0, 2.0))
    orx, ory = 70, 24
    for k in range(0, 360, 6):
        put(img, cx + orx * math.cos(math.radians(k)), cy + ory * math.sin(math.radians(k)), c('3a4a7a'))
    a = -ctx.t * 1.3
    mx, my = cx + orx * math.cos(a), cy + ory * math.sin(a)
    # 꼬리
    for j in range(1, 16):
        aj = a + j * 0.05; put(img, cx + orx * math.cos(aj), cy + ory * math.sin(aj), c('8a8aa8') if j < 8 else c('4a4a6a'))
    moon(img, mx, my, 8 + 2 * math.sin(a) * 0.5, 3)
    # 예전 지구 크기 유령(점선 원)
    for k in range(0, 360, 10):
        if int(ctx.t * 4) % 2 or k % 20 == 0:
            put(img, cx + 26 * math.cos(math.radians(k)), cy + 26 * math.sin(math.radians(k)), c('2a5aa8'))
    ctx.text(ctx.TX['s3a'], pop_y(u, 40), GOLD, 2)
    if u > 0.8: ctx.text(ctx.TX['s3b'], 384)
    if u > 1.4: ctx.text(ctx.TX['s3c'], 404, CYAN)

def s4(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t)
    # 가운데 칸막이
    for y in range(92, 252, 3): put(img, W / 2, y, c('3a3a6a'))
    # 왼쪽: 지금 지구에서 로켓이 빠져나감
    ex, ey = 45, 210
    sphere(img, ex, ey, 26, -ctx.t * 40, earth_tex(1.0), rim=c('7ac8ff'))
    f = (u % 2.0) / 2.0
    ry = ey - 32 - f * 110
    rocket(img, ex, ry, 1.0, 0.6 + 0.4 * math.sin(ctx.t * 30))
    for k in range(6): put(img, ex + (k % 2) - 0.5, ry + 14 + k * 3 + f * 6, c('ffd040') if k < 3 else c('9a9aa8'))
    # 오른쪽: 구슬 블랙홀 — 빛이 나가다 꺾여 돌아옴
    bx, by = 135, 180
    for yy in range(-10, 11):
        for xx in range(-10, 11):
            d = math.hypot(xx, yy)
            if d < 7: put(img, bx + xx, by + yy, c('000000'))
            elif d < 8.5: put(img, bx + xx, by + yy, c('ffb050') if (math.atan2(yy, xx) + ctx.t * 2) % 6.28 < 4 else c('ffe0a0'))
    for k in range(10):
        a0 = k / 10 * 6.283 + 0.3
        ph = (u * 0.9 + k * 0.13) % 1.0
        dmax = 9 + 26 * math.sin(math.pi * ph)
        for j in range(4):
            d = max(9.0, dmax - j * 2)
            put(img, bx + d * math.cos(a0 + j * 0.03), by + d * math.sin(a0 + j * 0.03), c('fff4a0') if j == 0 else c('8a7a3a'))
    ctx.text(ctx.TX['s4a'], pop_y(u, 40), GOLD, 2)
    ctx.text(ctx.TX['s4l'], 258 * 1.5 - 10, CYAN, center=False, x=45 * 1.5 - text_w(ctx.TX['s4l']) / 2)
    ctx.text(ctx.TX['s4r'], 258 * 1.5 - 10, ORANGE, center=False, x=135 * 1.5 - text_w(ctx.TX['s4r']) / 2)
    if u > 1.0: ctx.text(ctx.TX['s4b'], 396)
    if u > 1.6: ctx.text(ctx.TX['s4c'], 416, RED)

SCENES = [(4, 10, s1), (10, 16, s2), (16, 22, s3), (22, 29, s4)]
SFX = [(0.0, 'rumble', 0.6), (4.0, 'rise', 1.0), (5.0, 'rumble', 0.8), (8.0, 'boom', 1.0), (8.0, 'zap', 0.8), (10.0, 'whoosh', 0.7),
       (16.0, 'ding', 0.7), (22.0, 'whoosh', 0.8), (24.0, 'whoosh', 0.6), (26.0, 'whoosh', 0.6)]

SRC_EN = ['Schwarzschild radius r = 2GM/c^2 with G = 6.674e-11, Earth mass 5.972e24 kg (NASA Earth Fact Sheet), c = 299,792,458 m/s -> 8.87 mm',
          'Escape speed of Earth 11.19 km/s (NASA Earth Fact Sheet)', 'Gravity outside a spherical mass depends only on that mass (shell theorem), so orbits stay the same']
SRC_KO = ['슈바르츠실트 반지름 r = 2GM/c², 지구 질량 5.972×10²⁴kg(NASA 지구 자료표), 빛의 속도 299,792,458m/s → 8.87mm',
          '지구 탈출 속도 초속 11.19km(NASA 지구 자료표)', '구 바깥의 중력은 질량에만 달려 있어서(껍질 정리) 달의 궤도는 그대로']
META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'title': f'What if Earth became a {DIAM_MM / 25.4:.1f}-inch marble?', 'series': 'What If', 'ep': 20,
        'hook': f'Crush Earth down to {DIAM_MM / 25.4:.1f} inches across and it becomes a black hole the size of a marble.',
        'body': [f'Its radius would shrink from 3,959 miles to {RS * 1000:.1f} mm, about {SQUEEZE / 1e6:,.0f} million times smaller.',
                 'The Moon would keep orbiting exactly as before: same mass, same pull.',
                 f'Escape speed jumps from about 25,000 mph to the speed of light, so nothing gets out.',
                 'Simplified visuals for education. All art and music are made with code.'],
        'next': 'What If #21: What if the Sun were a basketball?', 'bonus': 'To become a black hole, the Sun would need to be crushed to about 3.7 miles across.',
        'question': 'What else would you shrink?', 'extra_tags': ['earth black hole', 'schwarzschild radius', 'black hole'], 'sources': SRC_EN},
 'ko': {'channel': 'whatif_ko', 'title': f'지구를 구슬만 하게 누르면? 지름 {DIAM_MM / 10:.1f}cm', 'series': '만약에', 'ep': 20,
        'hook': f'지구를 지름 {DIAM_MM / 10:.1f}cm까지 누르면 구슬만 한 블랙홀이 돼요.',
        'body': [f'반지름 6,371km가 {RS * 1000:.1f}mm로, 약 {SQUEEZE / 1e8:.1f}억 배 작아져요.', '질량이 같으니 달은 예전처럼 그대로 돌아요.',
                 f'탈출 속도는 초속 {V_ESC:.1f}km에서 빛의 속도가 되어 아무것도 못 빠져나와요.', '이해를 돕기 위해 단순화한 그림입니다. 그림과 음악은 모두 코드로 만들었습니다.'],
        'next': '만약에 #21 태양이 농구공만 하면?', 'bonus': '태양이 블랙홀이 되려면 지름 약 6km까지 눌러야 해요.',
        'question': '또 뭘 줄여 보고 싶나요?', 'extra_tags': ['블랙홀', '슈바르츠실트반지름'], 'sources': SRC_KO},
}
