"""만약에 #23 — 우주에서 뛰어내리면? / What if you jumped from space?"""
import math, numpy as np
from whatif_core import *
from wlib1723 import *

N = 23
FT = 0.3048
EXIT_M = 38969.4               # FAI 공인: 바움가르트너 출발 고도 (2012-10-14)
VMAX_KMH = 1357.6              # FAI 공인 최고 수직 속도
MACH = 1.25                    # 레드불 스트라토스 발표
FREEFALL_M = 36402.6           # FAI 공인 자유낙하 거리
KARMAN_KM = 100.0
PLANE_KM = 11.0                # 여객기 순항 고도 약 11km(36,000ft)
ISS_KM = 400.0
ISS_V_KMS = 7.66
PCT = EXIT_M / 1000 / KARMAN_KM * 100
FACTS = {'exit_m': EXIT_M, 'exit_ft': EXIT_M / FT, 'exit_mi': EXIT_M / 1609.344, 'vmax_kmh': VMAX_KMH, 'vmax_mph': VMAX_KMH * MPH,
         'freefall_m': FREEFALL_M, 'karman_mi': KARMAN_KM * MPH, 'pct_of_karman': PCT, 'iss_kmh': ISS_V_KMS * 3600, 'iss_mph': ISS_V_KMS * 3600 * MPH}
CHECKS = [f'FAI: exit altitude 38,969.4 m = {EXIT_M / FT:,.0f} ft = {EXIT_M / 1609.344:.1f} miles; max vertical speed 1,357.6 km/h = {VMAX_KMH * MPH:.1f} mph (Mach 1.25)',
          f'Karman line 100 km = {KARMAN_KM * MPH:.0f} miles; 38.97 / 100 = {PCT:.0f}% of the way to space',
          f'ISS ~400 km, 7.66 km/s = {ISS_V_KMS * 3600:,.0f} km/h = {ISS_V_KMS * 3600 * MPH:,.0f} mph sideways, so a jumper keeps orbiting',
          'Airliners cruise around 11 km (36,000 ft)']

TX = {
 'en': dict(h1='What if you', h2='fell from space?', b1=f'One man jumped from {EXIT_M / 1609.344:.0f} miles', b2='and broke the sound barrier', next='Catch lightning?',
            s1a='Edge of space', s1b='Felix Baumgartner, 2012', s1c=f'Jumped from {fmt(EXIT_M / FT)} ft', s1u='ft',
            s2a=f'MACH {MACH}', s2b=f'Top speed: {VMAX_KMH * MPH:.1f} mph', s2c='Faster than sound, no plane',
            s3a='Is that space?', s3b=f'Most count space from {KARMAN_KM * MPH:.0f} miles', s3c=f'He made it {PCT:.0f}% of the way', s3l=['Airliner', 'The jump', 'Space', 'ISS'],
            s4a='From the ISS?', s4y='you', s4b="You'd keep orbiting, not drop", s4c=f'Moving sideways at {fmt(round(ISS_V_KMS * 3600 * MPH, -2))} mph'),
 'ko': dict(h1='우주에서', h2='뛰어내리면?', b1=f'{EXIT_M / 1000:.0f}km 위에서 뛴 사람', b2='소리보다 빨리 떨어졌어요', next='번개를 담으면?',
            s1a='우주의 문턱', s1b='펠릭스 바움가르트너, 2012', s1c=f'고도 {fmt(EXIT_M)}m에서 점프', s1u='m',
            s2a=f'마하 {MACH}', s2b=f'최고 시속 {VMAX_KMH:,.1f}km', s2c='비행기 없이 소리보다 빠르게',
            s3a='여기가 우주?', s3b=f'우주는 보통 고도 {KARMAN_KM:.0f}km부터', s3c=f'그는 {PCT:.0f}% 지점에서 뛰었어요', s3l=['여객기', '점프', '우주', 'ISS'],
            s4a='우주정거장에서?', s4y='나', s4b='지구로 안 떨어지고 같이 돌아요', s4c=f'옆으로 시속 {fmt(round(ISS_V_KMS * 3600, -2))}km'),
}
TXS = {'s1a': 2, 's2a': 3, 's3a': 2, 's4a': 2}

def _horizon(img, t, cy=600, R=430, rot=-150.0, spd=1.0):
    """성층권에서 본 둥근 지평선 + 대기 띠."""
    sky_grad(img, c('000006'), c('0a1430'), 0, H)
    stars_fade(img, t, 0.9, 19, 90, 200)
    for k, col in enumerate((c('0c1c48'), c('163274'), c('2a5ab0'), c('6aa8e8'))):
        fdisc(img, W / 2, cy, R + 14 - k * 4, col)
    sphere(img, W / 2, cy, R, rot - t * 0.6 * spd, _hz_tex(t * spd), light=(-0.2, -0.9, 0.35), ambient=0.3)

CLD = rw.CLOUD
def _hz_tex(t):
    """높은 곳에서 본 바다+구름(지도를 크게 늘리지 않고 구름 무늬를 촘촘히)."""
    def f(lat, lon, v, X, Y):
        col = OCEAN[np.clip(v, 0, 4)].copy()
        tyy = ((90 - lat) * 14).astype(int) % (2 * rw.TXH); ty = np.where(tyy < rw.TXH, tyy, 2 * rw.TXH - 1 - tyy); tx = ((lon + 180) * 14 + t * 20).astype(int) % rw.TXW
        cl = CLD[ty, tx]
        m1 = cl > 0.62; m2 = cl > 0.72
        col[m1] = col[m1] * 0.35 + ICER[np.clip(v[m1], 0, 4)] * 0.65
        col[m2] = ICER[np.clip(v[m2] + 1, 0, 4)]
        return col
    return f

def _capsule(img, x, y, t, door=1.0):
    # 풍선 줄
    for yy in range(0, int(y - 14)):
        put(img, x + 0.6 * math.sin(yy * 0.05 + t), yy, c('8a8aa8'))
    for yy in range(-14, 12):
        hw = 9 if yy > -8 else 9 - (-8 - yy)
        for xx in range(-hw, hw + 1):
            col = c('d8dce8') if xx < 0 else c('9aa0b4')
            if abs(xx) == hw: col = c('0a0614')
            put(img, x + xx, y + yy, col)
    # 문(열림)
    rect(img, x - 4, y - 6, x + 4, y + 8, c('1a1a2a') if door > 0.5 else c('6a7088'))
    rect(img, x - 11, y + 8, x + 12, y + 10, c('c0c4d4'))           # 발판
    for xx in (-9, 9): put(img, x + xx, y - 12, c('ff3040') if int(t * 3) % 2 else c('ffffff'))

def hook_art(ctx):
    img = ctx.img
    _horizon(img, ctx.th, 600, 430, spd=4.0)
    cx, cy = 120 + 3 * math.sin(ctx.th * 2.2), 120
    _capsule(img, cx, cy, ctx.th)
    # 발판 끝에 선 사람(살짝 흔들)
    suit_person(img, cx + 4, cy + 8, 0.08 * math.sin(ctx.th * 3), 2, ctx.th)
    motes(img, ctx.th, 70, 0, 0, W, 210, c('ffffff'), 16, 2, 81, 2)

def cta_art(ctx):
    img = ctx.img
    # 비 오는 밤 + 번개 담은 병
    sky_grad(img, c('0a0a1e'), c('2a2a48'), 0, H)
    clouds_band(img, ctx.t, 70, 110, 10.0, c('4a4a6a'), 8)
    if int(ctx.u * 5) % 4 == 0:
        flash(img, 0.25, c('c8c8ff'))
    for k in range(70):
        x = (k * 41 + ctx.t * 30) % W; y = (k * 67 + ctx.t * 240) % H
        put(img, x, y, c('6a7ab8')); put(img, x - 1, y - 2, c('4a5a8a'))
    bottle(img, W / 2, 210, ctx.t)

def s1(ctx):
    img, u = ctx.img, ctx.u
    _horizon(img, ctx.t, 600, 430)
    cx, cy = 120, 110
    _capsule(img, cx, cy, ctx.t)
    t_jump = 1.0
    if u < t_jump:
        suit_person(img, cx + 4, cy + 8, 0.0, 2, ctx.t)
        alt = EXIT_M
    else:
        a = u - t_jump
        fall = 0.5 * 9.8 * a * a * 2.2         # 화면 낙하(과장)
        x = cx + 4 + a * 12 - fall * 0.05; y = cy + 8 + fall
        if y < H + 20: suit_person(img, x, y, min(2.6, a * 1.8), 2, ctx.t, limbs=1.0)
        alt = EXIT_M - 0.5 * 9.8 * a * a                     # 실제: 처음엔 거의 자유낙하
    val = alt / FT if ctx.L == 'en' else alt
    ctx.text(f'{fmt(val)} {ctx.TX["s1u"]}', 120, WHITE if u < t_jump else GOLD, center=False, x=12)
    ctx.text(ctx.TX['s1a'], pop_y(u, 40), GOLD, 2)
    ctx.text(ctx.TX['s1b'], 384, (200, 210, 240))
    if u > 0.8: ctx.text(ctx.TX['s1c'], 404, CYAN)

def s2(ctx):
    img, u = ctx.img, ctx.u
    sky_grad(img, c('020414'), c('2a5ab0'), 0, H)
    # 위로 흐르는 속도선 + 구름(아래에서 다가옴)
    r = np.random.default_rng(int(ctx.t * 30))
    for _ in range(30):
        x = r.random() * W; y = r.random() * H; ln = 8 + r.random() * 20
        for k in range(int(ln)): put(img, x, y - k, c('9ad0f4') if k < 4 else c('4a7ac8'))
    clouds_band(img, ctx.t * 6, 240, 300, -30.0, c('e8f0ff'), 3)
    vp = min(1.0, ease(u / 3.2))
    v = VMAX_KMH * vp
    cx, cy = W / 2, 170
    # 음속 돌파 후 충격파 원뿔
    if v > VMAX_KMH / MACH:
        k = (v - VMAX_KMH / MACH) / (VMAX_KMH - VMAX_KMH / MACH)
        for s in (-1, 1):
            for j in range(40):   # 원뿔 꼭짓점은 몸 앞(아래), 뒤(위)로 벌어짐
                put(img, cx + s * j * 0.8, cy + 12 - j * 1.1, c('ffffff') if (j + int(ctx.t * 20)) % 3 else c('9adcff'))
        if 0 < u - 2.5 < 0.25: flash(img, 0.4)
    suit_person(img, cx - 2, cy - 8, math.pi + 0.15 * math.sin(ctx.t * 4), 3, ctx.t, limbs=0.5)
    sp = f'{v * MPH:.1f} mph' if ctx.L == 'en' else f'{v:,.1f} km/h'
    ctx.text(sp, 300, WHITE if v < VMAX_KMH / MACH else GOLD, 2)
    ctx.text(ctx.TX['s2a'] if v > VMAX_KMH / MACH else '...', pop_y(max(0, u - 2.5), 30), RED, 3)
    if u > 3.0: ctx.text(ctx.TX['s2b'], 384)
    if u > 3.5: ctx.text(ctx.TX['s2c'], 404, CYAN)

def _iss(img, x, y, s=1.0, t=0.0):
    rect(img, x - 9 * s, y, x + 10 * s, y + 1, c('c0c4d4'))
    for dx in (-8, -5, 5, 8):
        rect(img, x + dx * s - 1, y - 5 * s, x + dx * s + 1, y + 6 * s, c('2a4a9a'))
        put(img, x + dx * s - 1, y - 5 * s, c('e8c060'))
    rect(img, x - 2, y - 1, x + 3, y + 3, c('e8ecf4')); put(img, x + 1, y - 1, c('ffffff'))

def s3(ctx):
    img, u = ctx.img, ctx.u
    sky_grad(img, c('000006'), c('3a6ad0'), 0, 250)
    stars_fade(img, ctx.t, 1.0, 29, 70, 130)
    clouds_band(img, ctx.t, 205, 245, 14.0, c('e8f0ff'), 5)
    motes(img, ctx.t, 60, 0, 40, W, 248, c('ffffff'), 6, 0, 83, 2)
    rect(img, 0, 250, W, H, c('2a6a2a')); rect(img, 0, 250, W, 252, c('4a9a3a'))
    Y0, KM2PX = 250, 150 / 110.0
    def yk(km): return Y0 - km * KM2PX
    AX = 44
    rect(img, AX, yk(110), AX + 1, Y0, c('ffffff'))
    for km in range(0, 111, 10): rect(img, AX - 3, yk(km), AX, yk(km) + 1, c('ffffff'))
    # 우주 경계선
    for x in range(0, W, 4): put(img, x, yk(KARMAN_KM), c('ff7a5a') if (x // 4 + int(ctx.t * 6)) % 2 else c('8a3a2a'))
    # 오르는 막대(0 -> 39km)
    p = eob((u - 0.4) / 1.6)
    top = yk(EXIT_M / 1000 * p)
    rect(img, AX + 4, top, AX + 10, Y0, c('ffd85a')); rect(img, AX + 8, top, AX + 10, Y0, c('c8a030'))
    # 비행기
    pyk = yk(PLANE_KM); px = 70 + (ctx.t * 20) % 110
    for dx in range(-6, 7): put(img, px + dx, pyk, c('e8ecf4'))
    for dy in range(-3, 4): put(img, px - 1 + abs(dy) * 0.5, pyk + dy, c('c0c8d8'))
    put(img, px - 6, pyk - 2, c('c0c8d8'))
    # 점프 높이의 캡슐
    if p > 0.95:
        _cap_y = yk(EXIT_M / 1000)
        for yy in range(-4, 5):
            for xx in range(-3, 4): put(img, 158 + xx, _cap_y + yy, c('d8dce8') if xx < 1 else c('9aa0b4'))
        for yy in range(0, int(_cap_y - 4)): pass
    # 위로 벗어난 ISS 화살표
    arrow(img, 150, yk(108), 150, yk(108) - 12 - 2 * math.sin(ctx.t * 4), c('7fe8ff'), 3)
    _iss(img, 150, yk(108) - 22 - 2 * math.sin(ctx.t * 4), 0.8, ctx.t)
    L = ctx.TX['s3l']
    km_lab = lambda km: (f'{km * MPH:.0f} mi' if ctx.L == 'en' else f'{km:.0f}km')
    ctx.text(f'{L[0]} {km_lab(PLANE_KM)}', yk(PLANE_KM) * 1.5 - 22, (220, 225, 235), center=False, x=(AX + 14) * 1.5)
    if p > 0.95: ctx.text(f'{L[1]} {km_lab(EXIT_M / 1000)}', yk(EXIT_M / 1000) * 1.5 - 8, GOLD, center=False, x=(AX + 14) * 1.5)
    ctx.text(f'{L[2]} {km_lab(KARMAN_KM)}', yk(KARMAN_KM) * 1.5 + 4, (255, 140, 110), center=False, x=(AX + 6) * 1.5)
    ctx.text(f'{L[3]} {km_lab(ISS_KM)}', (yk(108) - 18) * 1.5, CYAN, center=False, x=TW - 10 - text_w(f'{L[3]} {km_lab(ISS_KM)}') - 40)
    ctx.text(ctx.TX['s3a'], pop_y(u, 34), GOLD, 2)
    if u > 1.6: ctx.text(ctx.TX['s3b'], 384)
    if u > 2.4: ctx.text(ctx.TX['s3c'], 404, GOLD)

def s4(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t)
    cx, cy, R = W / 2, 196, 54 * (1 + 0.02 * ctx.kp)
    orx, ory = 76, 26
    a = -ctx.t * 0.9
    # 궤도 뒤쪽 점선
    for k in range(0, 360, 6):
        b = math.radians(k)
        if math.sin(b) < 0: put(img, cx + orx * math.cos(b), cy + ory * math.sin(b), c('2a4a7a'))
    def obj(a_):
        x, y = cx + orx * math.cos(a_), cy + ory * math.sin(a_)
        return x, y, math.sin(a_) >= 0
    ix, iy, front = obj(a); jx, jy, jf = obj(a + 0.16 + 0.03 * math.sin(ctx.t * 2))
    if not front: _iss(img, ix, iy, 1.0, ctx.t)
    if not jf: suit_person(img, jx, jy + 4, ctx.t * 1.5, 1, ctx.t, limbs=1.0)
    sphere(img, cx, cy, R, -ctx.t * 20, earth_tex(1.0, clouds_t=ctx.t), rim=c('7ac8ff'), halo=c('2a5aa8'))
    for k in range(0, 360, 6):
        b = math.radians(k)
        if math.sin(b) >= 0: put(img, cx + orx * math.cos(b), cy + ory * math.sin(b), c('4a6aaa'))
    if front: _iss(img, ix, iy, 1.0, ctx.t)
    if jf: suit_person(img, jx, jy + 4, ctx.t * 1.5, 1, ctx.t, limbs=1.0)
    if jf or True:
        ctx.text(ctx.TX['s4y'], (jy - 16) * 1.5, GOLD, center=False, x=jx * 1.5 - text_w(ctx.TX['s4y']) / 2)
    # 진행 방향 화살표(옆으로)
    tx_, ty_ = -math.sin(a) * orx, math.cos(a) * ory
    n = math.hypot(tx_, ty_) or 1
    arrow(img, ix, iy - 8, ix - tx_ / n * 14, iy - 8 - ty_ / n * 14, c('ffd85a'), 2)
    ctx.text(ctx.TX['s4a'], pop_y(u, 40), GOLD, 2)
    if u > 1.0: ctx.text(ctx.TX['s4b'], 384)
    if u > 1.8: ctx.text(ctx.TX['s4c'], 404, CYAN)

SCENES = [(4, 10, s1), (10, 16, s2), (16, 22, s3), (22, 29, s4)]
SFX = [(0.0, 'rise', 0.5), (4.0, 'beep', 0.8), (5.0, 'whoosh', 1.0), (10.0, 'whoosh', 1.0), (12.5, 'boom', 0.9), (12.5, 'zap', 0.7),
       (16.0, 'rise', 0.8), (18.0, 'ding', 0.6), (22.0, 'whoosh', 0.7), (24.0, 'beep', 0.6)]

SRC_EN = ['FAI ratified records (Felix Baumgartner, 14 Oct 2012): exit altitude 38,969.4 m, max vertical speed 1,357.6 km/h, freefall 36,402.6 m',
          'Red Bull Stratos mission data: top speed Mach 1.25; FAI uses the 100 km Karman line as the edge of space',
          'NASA: the ISS circles Earth about every 90 minutes; at about 400 km up, orbital speed sqrt(GM/r) is about 7.66 km/s (about 17,100 mph)']
SRC_KO = ['FAI 공인 기록(펠릭스 바움가르트너, 2012-10-14): 출발 고도 38,969.4m, 최고 수직 속도 시속 1,357.6km, 자유낙하 36,402.6m',
          '레드불 스트라토스 발표: 최고 마하 1.25, 국제항공연맹(FAI)은 고도 100km 카르만 선을 우주 경계로 씀', 'NASA: 국제우주정거장은 약 90분마다 지구를 한 바퀴, 고도 약 400km 궤도 속도 sqrt(GM/r) 초속 약 7.66km(시속 약 27,600km)']
META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'title': f'What if you jumped from space? Mach {MACH}', 'series': 'What If', 'ep': 23,
        'hook': f'In 2012 Felix Baumgartner jumped from {fmt(EXIT_M / FT)} ft and fell faster than sound: {VMAX_KMH * MPH:.1f} mph.',
        'body': ['The air up there is so thin that a falling body can go supersonic.',
                 f'But space is usually counted from 62 miles up (100 km, the Karman line), so he made it about {PCT:.0f}% of the way.',
                 f'Jump from the ISS and you would not drop to Earth: you would keep orbiting with it at about {fmt(round(ISS_V_KMS * 3600 * MPH, -2))} mph.',
                 'Simplified visuals for education. All art and music are made with code.'],
        'next': 'What If #24: What if you could bottle lightning?', 'bonus': f'His freefall alone covered {FREEFALL_M / 1609.344:.1f} miles.',
        'question': 'Would you take that step?', 'extra_tags': ['space jump', 'felix baumgartner', 'red bull stratos'], 'sources': SRC_EN},
 'ko': {'channel': 'whatif_ko', 'title': f'우주에서 뛰어내리면? 마하 {MACH}', 'series': '만약에', 'ep': 23,
        'hook': f'2012년 펠릭스 바움가르트너는 고도 {fmt(EXIT_M)}m에서 뛰어 소리보다 빠른 시속 {VMAX_KMH:,.1f}km로 떨어졌어요.',
        'body': ['그 높이는 공기가 아주 희박해서 사람도 음속을 넘을 수 있어요.', f'하지만 우주는 보통 고도 100km(카르만 선)부터라 그는 약 {PCT:.0f}% 지점에서 뛴 거예요.',
                 f'우주정거장에서 뛰면 지구로 떨어지지 않고 시속 약 {fmt(round(ISS_V_KMS * 3600, -2))}km로 같이 돌아요.', '이해를 돕기 위해 단순화한 그림입니다. 그림과 음악은 모두 코드로 만들었습니다.'],
        'next': '만약에 #24 번개를 병에 담으면?', 'bonus': f'자유낙하 거리만 {FREEFALL_M / 1000:.1f}km였어요.',
        'question': '그 한 걸음, 뛸 수 있나요?', 'extra_tags': ['우주점프', '바움가르트너'], 'sources': SRC_KO},
}
