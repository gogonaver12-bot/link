"""만약에 #21 — 태양이 농구공만 하면? / What if the Sun were a basketball?"""
import math, numpy as np
from whatif_core import *
from wlib1723 import *

N = 21
D_SUN_KM = 2 * 695700                  # 태양 지름(IAU 공칭 반지름 695,700km)
BALL_M = 29.5 * 0.0254 / math.pi       # NBA 공 둘레 29.5인치 -> 지름 0.2385m
S = BALL_M / (D_SUN_KM * 1000)         # 축척
AU_KM = 149597870.7; LY_KM = 9.4607e12
def sc_m(km): return km * 1000 * S
EARTH_D_MM = sc_m(12742) * 1000
EARTH_DIST_M = sc_m(AU_KM)
MOON_DIST_CM = sc_m(384400) * 100
JUP_D_CM = sc_m(139820) * 100; JUP_DIST_M = sc_m(778.5e6)
NEP_DIST_M = sc_m(4514.95e6)            # NASA 해왕성 자료표 긴반지름 4,514.953백만 km
PROX_KM = sc_m(4.2465 * LY_KM) / 1000
PROX_D_CM = sc_m(0.1542 * D_SUN_KM) * 100
COURT_FT = 94; FT = 0.3048
NYC, ROME = (40.7128, -74.0060), (41.9028, 12.4964)
SEOUL, ABU = (37.5665, 126.9780), (24.4539, 54.3773)
LIGHT_CM_S = sc_m(299792.458) * 100
NY_ROME_KM = haversine(NYC, ROME); SEOUL_ABU_KM = haversine(SEOUL, ABU)
FACTS = {'ball_diameter_cm': BALL_M * 100, 'scale': S, 'earth_diameter_mm': EARTH_D_MM, 'earth_distance_m': EARTH_DIST_M, 'earth_distance_ft': EARTH_DIST_M / FT,
         'moon_distance_cm': MOON_DIST_CM, 'jupiter_diameter_cm': JUP_D_CM, 'jupiter_distance_m': JUP_DIST_M, 'neptune_distance_m': NEP_DIST_M,
         'neptune_distance_mi': NEP_DIST_M / 1609.344, 'proxima_distance_km': PROX_KM, 'proxima_distance_mi': PROX_KM * MPH, 'proxima_diameter_cm': PROX_D_CM,
         'light_cm_per_s': LIGHT_CM_S, 'ny_rome_km': NY_ROME_KM, 'seoul_abudhabi_km': SEOUL_ABU_KM}
CHECKS = [f'NBA ball circumference 29.5 in -> diameter {BALL_M * 100:.2f} cm (9.4 in); scale = 0.2385 m / 1,391,400 km = {S:.3e}',
          f'Earth 12,742 km -> {EARTH_D_MM:.2f} mm; 1 AU -> {EARTH_DIST_M:.1f} m = {EARTH_DIST_M / FT:.0f} ft (NBA court 94 ft)',
          f'Moon 384,400 km -> {MOON_DIST_CM:.1f} cm; Jupiter 139,820 km -> {JUP_D_CM:.1f} cm at {JUP_DIST_M:.0f} m; Neptune 30.07 AU -> {NEP_DIST_M:.0f} m ({NEP_DIST_M / 1609.344:.2f} mi)',
          f'Proxima Centauri 4.2465 ly -> {PROX_KM:,.0f} km ({PROX_KM * MPH:,.0f} mi); radius 0.154 Sun -> {PROX_D_CM:.1f} cm ball',
          f'Great-circle New York-Rome = {NY_ROME_KM:,.0f} km; Seoul-Abu Dhabi = {SEOUL_ABU_KM:,.0f} km']

E_FT = EARTH_DIST_M / FT
TX = {
 'en': dict(h1='What if the Sun', h2='were a ball?', b1=f'A {BALL_M / 0.0254:.1f}-inch basketball Sun:', b2=f'Earth is a pinhead {E_FT:.0f} ft away', next='No atmosphere?',
            s1a='Shrink the Sun', s1b=f'Basketball: {BALL_M / 0.0254:.1f} in ({BALL_M * 100:.0f} cm)', s1c=f'Earth: a {EARTH_D_MM / 25.4:.2f} in pinhead', s1e='Earth',
            s2a=f'{E_FT:.0f} feet away', s2b=f'Almost a full NBA court ({COURT_FT} ft)', s2c=f'The Moon: {MOON_DIST_CM / 2.54:.1f} in from Earth', s2e='Earth', s2s='Sun',
            s3a='Farther out', s3l=[f'Earth {E_FT:.0f} ft', f'Jupiter {fmt(JUP_DIST_M / FT)} ft', f'Neptune {NEP_DIST_M / 1609.344:.1f} mi'],
            s3b=f'Jupiter: a {JUP_D_CM / 2.54:.1f} in grape', s3c='Neptune: half a mile away',
            s4a='Nearest star', s4b=f'Proxima: {fmt(round(PROX_KM * MPH, -1))} miles away', s4c='New York to Rome!', s4d='ping-pong ball'),
 'ko': dict(h1='태양이 농구공', h2='만 하다면?', b1=f'태양이 농구공({BALL_M * 100:.0f}cm)이면', b2=f'지구는 {EARTH_DIST_M:.0f}m 밖 핀 머리', next='공기가 없으면?',
            s1a='태양을 줄이면', s1b=f'농구공 지름 {BALL_M * 100:.0f}cm', s1c=f'지구는 {EARTH_D_MM:.1f}mm 핀 머리', s1e='지구',
            s2a=f'{EARTH_DIST_M:.1f}m 거리', s2b=f'농구 코트({COURT_FT * FT:.1f}m) 거의 끝', s2c=f'달은 지구에서 {MOON_DIST_CM:.1f}cm', s2e='지구', s2s='태양',
            s3a='더 먼 행성', s3l=[f'지구 {EARTH_DIST_M:.0f}m', f'목성 {JUP_DIST_M:.0f}m', f'해왕성 {NEP_DIST_M:.0f}m'],
            s3b=f'목성은 {JUP_D_CM:.1f}cm 포도알', s3c=f'해왕성은 {NEP_DIST_M:.0f}m 밖',
            s4a='가장 가까운 별', s4b=f'프록시마: {fmt(round(PROX_KM, -1))}km 밖', s4c='서울에서 아부다비만큼!', s4d='탁구공'),
}
TXS = {'s1a': 2, 's2a': 2, 's3a': 2, 's4a': 2}

def _glow(img, cx, cy, R, kp=0.0):
    fdisc(img, cx, cy, R + 9 + kp * 2, c('2a1008')); fdisc(img, cx, cy, R + 5 + kp * 2, c('5a2008'))

def hook_art(ctx):
    img = ctx.img
    space_bg(img, ctx.t)
    cx, cy, R = 70, 196, 40 * (1 + 0.03 * ctx.kp)
    _glow(img, cx, cy, R, ctx.kp)
    basketball(img, cx, cy, R, 40 + ctx.th * 60)
    # 멀리 핀 머리 지구 + 동그라미 표시
    ex, ey = 160, 196
    put(img, ex, ey, c('6ab4ec'))
    if int(ctx.th * 3) % 2 == 0: circle(img, ex, ey, 5 + ctx.kp * 2, c('ffd85a'))
    for x in range(int(cx + R + 12), int(ex - 8), 3): put(img, x, cy, c('3a3a6a'))

def cta_art(ctx):
    img = ctx.img
    space_bg(img, ctx.t)
    # 공기가 날아가는 지구(파란 테두리가 흩어짐)
    cx, cy, R = W / 2, 196, 56 * (1 + 0.03 * ctx.kp)
    sphere(img, cx, cy, R, -20 - ctx.u * 25, earth_tex(1.0, dull=0.25), ambient=0.18)
    r = np.random.default_rng(5)
    for k in range(80):
        a = r.random() * 6.283; d = R + 2 + ((r.random() * 30 + ctx.u * 24) % 34)
        put(img, cx + d * math.cos(a), cy + d * math.sin(a), c('7ac8ff') if d < R + 16 else c('2a5aa8'))

def s1(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t)
    cx, cy = W / 2, 190
    t_sw = 2.0                     # 6초 박자에 공으로 바뀜
    if u < t_sw:
        R = 150 - (150 - 34) * ease(u / t_sw)
        big_sun(img, cx, cy, R, ctx.t)
    else:
        a = u - t_sw
        R = 34 * (1 + 0.04 * ctx.kp)
        _glow(img, cx, cy, R, ctx.kp)
        basketball(img, cx, cy, R, ctx.t * 50)
        if a < 0.25: flash(img, (0.25 - a) / 0.25 * 0.7)
        # 핀 머리 지구 + 돋보기
        if a > 0.8:
            ex, ey = 156, 132
            put(img, ex, ey, c('6ab4ec'))
            lx, ly = 140, 104
            for k in range(6): put(img, ex - (ex - lx) * k / 6 * 0.7, ey - (ey - ly) * k / 6 * 0.7, c('ffd85a'))
            fdisc(img, lx, ly, 15, c('0a0614')); fdisc(img, lx, ly, 14, c('1a1a3a'))
            sphere(img, lx, ly, 9, -ctx.t * 40, earth_tex(1.0), light=(-1, 0, 0.6))
            circle(img, lx, ly, 14, c('ffd85a')); circle(img, lx, ly, 15, c('a88a2a'))
            ctx.text(ctx.TX['s1e'], (ly - 24) * 1.5, CYAN, center=False, x=(lx - 12) * 1.5)
    ctx.text(ctx.TX['s1a'], pop_y(u, 40), GOLD, 2)
    if u > t_sw: ctx.text(ctx.TX['s1b'], 384)
    if u > t_sw + 0.8: ctx.text(ctx.TX['s1c'], 404, CYAN)

# 농구 코트(위에서 본 모습): 아래 끝 = 태양, 위 = 지구
CT, CB, CL, CR = 92, 252, 40, 140
def _court(img, t):
    for y in range(CT - 6, CB + 6):
        for x in range(CL - 6, CR + 6):
            plank = (x // 6) % 2
            img[y, x] = c('c8904a') if plank else c('b8803a')
            if (y + x * 3) % 23 == 0: img[y, x] = c('a87030')
    line = c('f4f0e8')
    outline_rect(img, CL, CT, CR, CB, line)
    rect(img, CL, (CT + CB) // 2, CR, (CT + CB) // 2 + 1, line)
    circle(img, (CL + CR) / 2, (CT + CB) / 2, 12, line)
    for yb, s in ((CT, 1), (CB, -1)):
        outline_rect(img, (CL + CR) // 2 - 12, min(yb, yb + s * 30), (CL + CR) // 2 + 12, max(yb, yb + s * 30) + 1, line)
        for k in range(0, 181, 6):
            a = math.radians(k); put(img, (CL + CR) / 2 + 40 * math.cos(a), yb + s * 26 * math.sin(a), line)
        rect(img, (CL + CR) // 2 - 6, yb + s * 4, (CL + CR) // 2 + 7, yb + s * 4 + 1, c('ff5a3a'))

def s2(ctx):
    img, u = ctx.img, ctx.u
    rect(img, 0, 0, W, H, c('1a1028'))
    _court(img, ctx.t)
    motes(img, ctx.t, 60, 0, 60, W, 280, c('fff0c8'), 3, -6, 41, 2)
    L = CB - CT
    sy = CB - 6; ey = CB - 6 - L * (E_FT / COURT_FT)
    bx = (CL + CR) / 2
    basketball(img, bx, sy, 5 + ctx.kp, ctx.t * 80)
    p = eob((u - 0.4) / 2.0)
    yy = sy - (sy - ey) * p
    for y in range(int(yy), int(sy - 7)):
        if (y + int(ctx.t * 12)) % 4 < 2: put(img, bx + 16, y, c('ffffff'))
    arrow(img, bx + 16, sy - 7, bx + 16, yy, c('ffffff'), 2)
    if p > 0.95:
        put(img, bx, ey, c('2a78c8'))
        circle(img, bx, ey, 4 + ctx.kp * 2, c('ffd85a'))
        # 달(지구 바로 옆, 6.6cm = 코트에선 0.4칸)
        ctx.text(ctx.TX['s2e'], (ey - 4) * 1.5 - 8, CYAN, center=False, x=(bx - 32) * 1.5)
    ctx.text(ctx.TX['s2s'], (sy - 3) * 1.5 - 8, ORANGE, center=False, x=(bx - 10) * 1.5 - 4 - text_w(ctx.TX['s2s']))
    dist = E_FT * p if ctx.L == 'en' else EARTH_DIST_M * p
    ctx.text(f'{dist:.0f} ft' if ctx.L == 'en' else f'{dist:.1f}m', (sy - 60) * 1.5, WHITE, center=False, x=(bx + 22) * 1.5)
    ctx.text(ctx.TX['s2a'], pop_y(u, 40), GOLD, 2)
    if u > 2.4: ctx.text(ctx.TX['s2b'], 392)
    if u > 3.0: ctx.text(ctx.TX['s2c'], 412, CYAN)

def s3(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t, 3)
    motes(img, ctx.t, 60, 0, 60, W, 300, c('c8c8ff'), 12, 1, 43, 2)
    items = [(ctx.TX['s3l'][0], EARTH_DIST_M, (127, 232, 255)), (ctx.TX['s3l'][1], JUP_DIST_M, (255, 200, 140)), (ctx.TX['s3l'][2], NEP_DIST_M, (120, 150, 255))]
    top, gap = 104, 46
    bars(ctx, items, top=top, gap=gap, maxv=NEP_DIST_M)
    # 막대 끝 행성
    for i, (lb, v, col) in enumerate(items):
        ap = u - i * BEAT * 0.8
        if ap < 0: continue
        bw = int(150 * v / NEP_DIST_M * eob(ap / 0.26)); y = top + i * gap + 6
        x = min(W - 8, 14 + bw + 6)
        if i == 0: sphere(img, x, y, 3, -ctx.t * 60, earth_tex(1.0))
        elif i == 1:
            sphere(img, x, y, 6, -ctx.t * 30, lambda la, lo, v, X, Y: ramp('5a3a20', '9a6a40', 'c89a6a', 'e8c8a0', 'f8e8d0')[np.clip(v + (np.abs(np.sin(np.radians(la * 6))) > 0.6), 0, 4)])
        else:
            sphere(img, x, y, 4, -ctx.t * 30, lambda la, lo, v, X, Y: ramp('0a1a5a', '1a3a9a', '3a6ad8', '6a9aff', 'aac8ff')[v])
    # 태양 공(왼쪽 위)
    _glow(img, 12, 64, 4); basketball(img, 12, 64, 4, ctx.t * 80)
    ctx.text(ctx.TX['s3a'], pop_y(u, 34), GOLD, 2)
    if u > 2.0: ctx.text(ctx.TX['s3b'], 384, (255, 200, 140))
    if u > 2.6: ctx.text(ctx.TX['s3c'], 404, (150, 170, 255))

def s4(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t)
    A, B = (NYC, ROME) if ctx.L == 'en' else (SEOUL, ABU)
    mid = (A[1] + B[1]) / 2
    rot = mid + 6 * math.sin(ctx.t * 0.8)
    cx, cy, R = W / 2, 200, 66 * (1 + 0.02 * ctx.kp)
    sphere(img, cx, cy, R, rot, earth_tex(1.0, clouds_t=ctx.t), rim=c('7ac8ff'), halo=c('2a5aa8'), light=(-0.3, -0.5, 0.8))
    p = ease((u - 0.5) / 2.5)
    pts = gc_points((A[0], A[1]), (B[0], B[1]), 90)
    n = int(len(pts) * p)
    prev = None
    for i, (la, lo) in enumerate(pts[:max(1, n)]):
        h = 10 * math.sin(math.pi * i / (len(pts) - 1))
        x, y, vis = proj(la, lo, rot, cx, cy, R + h)
        if vis:
            put(img, x, y, c('ffd85a')); put(img, x, y + 1, c('8a6a20'))
    ax, ay, _ = proj(A[0], A[1], rot, cx, cy, R)
    _glow(img, ax, ay, 3); basketball(img, ax, ay, 4, ctx.t * 90)
    if p > 0.98:
        bx, by, _ = proj(B[0], B[1], rot, cx, cy, R)
        fdisc(img, bx, by, 3.5, c('ffe8c0')); fdisc(img, bx, by, 2.2, c('ffffff'))
        circle(img, bx, by, 6 + ctx.kp * 2, c('ff7a5a'))
        ctx.text(ctx.TX['s4d'], (by - 18) * 1.5, (255, 180, 160), center=False, x=min(TW - 8 - text_w(ctx.TX['s4d']), (bx - 10) * 1.5))
    ctx.text(ctx.TX['s4a'], pop_y(u, 40), GOLD, 2)
    if u > 1.0: ctx.text(ctx.TX['s4b'], 384)
    if u > 3.0: ctx.text(ctx.TX['s4c'], 404, GOLD)

SCENES = [(4, 10, s1), (10, 16, s2), (16, 22, s3), (22, 29, s4)]
SFX = [(0.0, 'ding', 0.5), (4.0, 'whoosh', 1.0), (6.0, 'boom', 0.8), (7.0, 'beep', 0.8), (10.0, 'tick', 1.0), (10.5, 'whoosh', 0.7), (12.5, 'ding', 0.7),
       (16.0, 'beep', 0.8), (16.4, 'beep', 0.8), (16.8, 'beep', 0.8), (22.5, 'rise', 1.0), (25.0, 'ding', 0.8)]

SRC_EN = ['IAU 2015 Resolution B3: nominal solar radius 695,700 km; size 7 (NBA) ball circumference 29.5 in (diameter 9.4 in); NBA court 94 ft long',
          'NASA planetary fact sheets: Earth mean diameter 12,742 km, Jupiter mean diameter 139,820 km at 778.5 million km, Neptune at 4,515 million km; 1 AU = 149,597,871 km',
          'Proxima Centauri: 4.2465 light-years, radius 0.154 solar; great-circle distances computed from city coordinates']
SRC_KO = ['IAU 태양 공칭 반지름 695,700km, NBA 공 둘레 29.5인치(지름 23.85cm)',
          'NASA 행성 자료표: 지구 평균 지름 12,742km, 목성 평균 지름 139,820km·7억 7,850만km, 해왕성 45억 1,500만km, 1AU = 149,597,871km',
          '프록시마 센타우리 4.2465광년, 반지름 태양의 0.154배, 도시 사이 거리는 좌표로 계산한 대권 거리']
META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'title': f'What if the Sun were a basketball? Earth: {E_FT:.0f} ft', 'series': 'What If', 'ep': 21,
        'hook': f'Shrink the Sun to a basketball and Earth becomes a {EARTH_D_MM:.1f} mm pinhead about {E_FT:.0f} feet away, almost a full NBA court.',
        'body': [f'The Moon would sit just {MOON_DIST_CM / 2.54:.1f} inches from Earth.', f'Jupiter is a {JUP_D_CM / 2.54:.1f}-inch grape {fmt(JUP_DIST_M / FT)} feet out, and Neptune is half a mile away.',
                 f'The nearest star, Proxima Centauri, would be a ping-pong ball {fmt(round(PROX_KM * MPH, -1))} miles away, about New York to Rome.',
                 'Simplified visuals for education. All art and music are made with code.'],
        'next': 'What If #22: What if Earth lost its atmosphere?', 'bonus': f'At this scale light would crawl at about {LIGHT_CM_S:.0f} cm ({LIGHT_CM_S / 2.54:.0f} inches) per second.',
        'question': 'Did you expect space to be this empty?', 'extra_tags': ['solar system scale', 'sun basketball', 'scale model'], 'sources': SRC_EN},
 'ko': {'channel': 'whatif_ko', 'title': f'태양이 농구공이면? 지구는 {EARTH_DIST_M:.0f}m 밖', 'series': '만약에', 'ep': 21,
        'hook': f'태양을 농구공만큼 줄이면 지구는 {EARTH_DIST_M:.0f}m 떨어진 {EARTH_D_MM:.1f}mm 핀 머리예요. 농구 코트 거의 끝이에요.',
        'body': [f'달은 지구에서 겨우 {MOON_DIST_CM:.1f}cm.', f'목성은 {JUP_DIST_M:.0f}m 밖 {JUP_D_CM:.1f}cm 포도알, 해왕성은 {NEP_DIST_M:.0f}m 밖이에요.',
                 f'가장 가까운 별 프록시마는 {fmt(round(PROX_KM, -1))}km 밖 탁구공, 서울에서 아부다비만큼 떨어져 있어요.',
                 '이해를 돕기 위해 단순화한 그림입니다. 그림과 음악은 모두 코드로 만들었습니다.'],
        'next': '만약에 #22 지구에 공기가 없으면?', 'bonus': f'이 축척에선 빛도 1초에 약 {LIGHT_CM_S:.0f}cm밖에 못 가요.',
        'question': '우주가 이렇게 텅 비었을 줄 알았나요?', 'extra_tags': ['태양계크기', '태양계축척'], 'sources': SRC_KO},
}
