"""만약에 #10 — 빛의 속도로 여행하면? / What if you traveled at light speed?"""
import math, numpy as np
from whatif_core import *
from kit1016 import *

N = 10
C_KMS = 299792.458                 # 빛의 속도 km/s (정의값)
EARTH_CIRC = 40075.017             # 적도 둘레 km
MOON_KM = 384400                   # 달 평균 거리 km (NASA)
AU_KM = 149597870.7                # 1 AU km (IAU)
JUP_AU, NEP_AU = 5.2038, 30.07     # 궤도 긴반지름 AU (NASA fact sheet)
PROX_LY = 4.2465                   # 프록시마 센타우리 광년
MW_LY = 100000                     # 우리 은하 지름 약 10만 광년
BETA = 0.9999
LAPS = C_KMS / EARTH_CIRC                         # 7.48 바퀴/초
T_MOON = MOON_KM / C_KMS                          # 1.282 s
T_SUN = AU_KM / C_KMS                             # 499.0 s
T_JUP, T_NEP = JUP_AU * T_SUN, NEP_AU * T_SUN     # 2597 s, 15005 s
GAMMA = 1 / math.sqrt(1 - BETA ** 2)              # 70.7
SHIP_DAYS = PROX_LY / BETA / GAMMA * 365.25       # 21.9 일
FACTS = {'laps_per_s': LAPS, 'moon_s': T_MOON, 'moon_roundtrip_s': 2 * T_MOON, 'sun_s': T_SUN, 'jupiter_s': T_JUP, 'neptune_s': T_NEP,
         'neptune_h': T_NEP / 3600, 'proxima_ly': PROX_LY, 'gamma_99_99': GAMMA, 'ship_days_to_proxima': SHIP_DAYS,
         'earth_circ_mi': EARTH_CIRC * MPH}
CHECKS = [f'299,792.458 km/s / 40,075 km = {LAPS:.2f} laps of Earth per second',
          f'384,400 km / 299,792.458 km/s = {T_MOON:.3f} s (round trip {2 * T_MOON:.2f} s)',
          f'1 AU 149,597,870.7 km / c = {T_SUN:.1f} s = 8 min {T_SUN - 480:.0f} s',
          f'Jupiter 5.2038 AU x 499.0 s = {T_JUP:.0f} s = {T_JUP / 60:.1f} min; Neptune 30.07 AU x 499.0 s = {T_NEP:.0f} s = {T_NEP / 3600:.2f} h',
          f'Lorentz factor at 0.9999c = 1/sqrt(1-0.9999^2) = {GAMMA:.1f}; ship time to Proxima = 4.2465/0.9999/{GAMMA:.1f} yr = {SHIP_DAYS:.1f} days',
          'Light speed is the trip time for light itself; objects with mass can only approach it', 'Proxima 4.2465 ly rounds to 4.25 ly (NASA: 4.25 ly)']

TX = {
 'en': dict(h1='What if you flew', h2='at light speed?', b1='7.5 laps around Earth', b2='in a single second', next='Space elevator?',
            s1a='In 1 second', s1s='SLOW MOTION', s1l='{n} laps', s1c='24,901 miles per lap',
            s2a='To the Moon', s2e='EARTH', s2m='MOON', s2n='(not to scale)', s2c='One way', s2d='Scientists still time it', s2f='with lasers today',
            s3a='From the Sun', s3c='The sunlight you see', s3d='left the Sun 8 min ago', p_earth='Earth', p_jup='Jupiter', p_nep='Neptune',
            s4a='Nearest star', s4y='{y} years', s4c='Proxima Centauri', s4b='The Milky Way', s4g='100,000 years', s4d='to cross it at light speed', s4u='YOU',
            s5a='The catch', s5s='Nothing with mass can reach it', s5e='EARTH', s5u='YOU', s5ey='{v} yr', s5ud='{v} days',
            s5c='At 99.99% of light speed,', s5d='your clock runs 71x slower'),
 'ko': dict(h1='빛의 속도로', h2='여행하면?', b1='지구를 1초에 7.5바퀴', b2='그럼 더 멀리 가면?', next='우주 엘리베이터?',
            s1a='1초 동안', s1s='느린 화면', s1l='{n}바퀴', s1c='한 바퀴 40,075km',
            s2a='달까지', s2e='지구', s2m='달', s2n='(크기·거리 비율 아님)', s2c='편도', s2d='왕복 시간은 지금도', s2f='레이저로 재요',
            s3a='태양에서 출발', s3c='지금 보는 햇빛은', s3d='8분 전에 태양을 떠난 빛', p_earth='지구', p_jup='목성', p_nep='해왕성',
            s4a='가장 가까운 별', s4y='{y}년', s4c='프록시마 센타우리', s4b='우리 은하', s4g='10만 년', s4d='빛으로 가로지르는 데', s4u='우리',
            s5a='함정이 있어요', s5s='질량이 있으면 빛 속도는 불가능', s5e='지구', s5u='나', s5ey='{v}년', s5ud='{v}일',
            s5c='빛의 99.99% 속도면', s5d='내 시계는 71배 느려져요'),
}

def _ttl(ctx, sec):
    return ttime(sec) if ctx.L == 'en' else ttime_ko(sec)

# ---------- 훅: 빛의 속도 터널 ----------
WR = np.random.default_rng(10)
WARP = [(WR.random() * 6.283, WR.random(), WR.random()) for _ in range(170)]
def _warp(img, th, cx, cy, speed=0.45, dim=1.0):
    img[:] = c('03020c')
    for (a, z0, b) in WARP:
        z = (z0 - th * speed) % 1.0
        r1 = 4 + 160 * (1 - z) ** 2.3; r0 = r1 * (0.80 + 0.12 * z)
        col = c('ffffff') if z < 0.35 else (c('9ad8ff') if z < 0.7 else c('3a4a9a'))
        col = col * dim
        for k in range(int(r1 - r0) + 1):
            rr = r0 + k
            put(img, cx + rr * math.cos(a), cy + rr * math.sin(a) * 1.05, col if k > (r1 - r0) * 0.4 else col * 0.55)

def _photon(img, x, y, kp=0.0, r=9):
    glow(img, x, y, r * (1 + 0.25 * kp), c('7fe8ff'), 0.55, 4)
    fill_circle(img, x, y, 2.6, c('ffffff'))
    for k in range(-5, 6):
        put(img, x + k, y, c('e8ffff')); put(img, x, y + k * 0.6, c('e8ffff'))

def hook_art(ctx):
    cx, cy = W / 2, 176
    _warp(ctx.img, ctx.th, cx, cy)
    for j in range(3):
        rr = ((ctx.th * 1.0 + j / 3) % 1.0) * 70
        circ(ctx.img, cx, cy, rr, c('1e5a8a') if rr > 35 else c('3a8ac0'), 1.0, dash=2)
    _photon(ctx.img, cx, cy, ctx.kp, 12)

def cta_art(ctx):
    img = ctx.img
    space_bg(img, ctx.th)
    gx, gy, R = W / 2, 214, 40
    line(img, gx, gy - R, gx, 112, c('c8ccd8')); line(img, gx + 1, gy - R, gx + 1, 112, c('7a7e8a'))
    rect(img, gx - 5, 104, gx + 7, 112, c('9aa2b4')); rect(img, gx - 5, 110, gx + 7, 112, c('5a6274'))
    globe(img, gx, gy, R * (1 + 0.03 * ctx.kp), 40 + ctx.th * 20, t=ctx.th)
    py = gy - R - 6 - ((ctx.th * 0.35) % 1.0) * (gy - R - 120)
    rect(img, gx - 3, py - 3, gx + 5, py + 3, c('ffd85a')); rect(img, gx - 3, py + 1, gx + 5, py + 3, c('c09a30'))

# ---------- 1: 1초에 7.5바퀴 ----------
def s1(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t)
    cx, cy, R = W / 2, 172, 42
    sec = max(0.0, min(1.0, (u - 0.3) / 3.5))
    ang = sec * LAPS * 2 * math.pi + max(0, u - 3.8) * 2.5
    def ring(front):
        for k in range(110):
            a = ang - k * 0.05
            if (math.sin(a) > 0) != front: continue
            x, y = cx + 58 * math.cos(a), cy + 16 * math.sin(a)
            col = c('ffffff') if k < 4 else (c('7fe8ff') if k < 22 else c('2a6a9a'))
            put(img, x, y, col); put(img, x, y + 1, col * 0.6)
    for k in range(0, 360, 4):
        a = math.radians(k)
        if math.sin(a) <= 0: put(img, cx + 58 * math.cos(a), cy + 16 * math.sin(a), c('16305a'))
    ring(False)
    globe(img, cx, cy, R * (1 + 0.025 * ctx.kp), 60 + ctx.t * 12, t=ctx.t)
    for k in range(0, 360, 4):
        a = math.radians(k)
        if math.sin(a) > 0: put(img, cx + 58 * math.cos(a), cy + 16 * math.sin(a), c('1e4070'))
    ring(True)
    x, y = cx + 58 * math.cos(ang), cy + 16 * math.sin(ang)
    if math.sin(ang) > 0 or abs(x - cx) > R: _photon(img, x, y, 0, 6)
    ctx.text(ctx.TX['s1a'], pop_y(u, 36), GOLD, 2)
    ctx.text(ctx.TX['s1s'], 74, (130, 140, 190))
    ctx.text(f'{sec:.2f} s' if ctx.L == 'en' else f'{sec:.2f}초', 92, WHITE, 2)
    ctx.text(ctx.tx('s1l', n=f'{sec * LAPS:.1f}'), 364, CYAN, 2)
    ctx.text(ctx.TX['s1c'], 404, (170, 175, 215))

# ---------- 2: 달까지 1.28초 ----------
def s2(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t)
    ex, mx, yy = 28, 156, 168
    for x in range(ex + 20, mx - 9, 3): put(img, x, yy, c('243a6a'))
    globe(img, ex, yy, 18, 100 + ctx.t * 20, t=ctx.t)
    moon(img, mx, yy, 7)
    t0 = 0.5; el = max(0.0, u - t0)
    if el <= 0: px = ex + 19
    elif el < T_MOON: px = ex + 19 + (mx - 8 - ex - 19) * el / T_MOON
    elif el < 2 * T_MOON: px = mx - 8 - (mx - 8 - ex - 19) * (el - T_MOON) / T_MOON
    else: px = None
    if px is not None:
        back = el > T_MOON
        for k in range(1, 26):
            put(img, px + (k if not back else -k), yy, c('7fe8ff') if k < 10 else c('2a5a8a'))
        _photon(img, px, yy, 0, 7)
    if T_MOON < el < T_MOON + 0.4: glow(img, mx, yy, 16, c('ffffff'), 0.7 * (1 - (el - T_MOON) / 0.4))
    if el > 2 * T_MOON:
        k = (el - 2 * T_MOON)
        for j in range(3):
            rr = ((k * 0.8 + j / 3) % 1) * 30
            circ(img, ex, yy, 19 + rr, c('3a8ac0') if rr < 15 else c('1e4a7a'), 1.0, dash=2)
    label(ctx, ctx.TX['s2e'], ex, yy + 26, (150, 160, 210)); label(ctx, ctx.TX['s2m'], mx, yy + 26, (150, 160, 210))
    ctx.text(ctx.TX['s2a'], pop_y(u, 40), GOLD, 2)
    ctx.text(ctx.TX['s2n'], 324, (100, 105, 150))
    shown = min(el, 2 * T_MOON)
    ctx.text(f'{shown:.2f} s' if ctx.L == 'en' else f'{shown:.2f}초', 364, WHITE if el < T_MOON else CYAN, 2)
    if el < T_MOON + 0.2: ctx.text(ctx.TX['s2c'], 404, (170, 175, 215))
    else:
        ctx.text(ctx.TX['s2d'], 402, (170, 175, 215)); ctx.text(ctx.TX['s2f'], 418, (170, 175, 215))

# ---------- 3: 태양에서 해왕성까지 ----------
PLAN = [(0.387, 1.5, c('b0a8a0')), (0.723, 2.2, c('e8c888')), (1.0, 2.5, c('4a9aff')), (1.524, 2.0, c('e05a3a')),
        (JUP_AU, 6.5, c('d8a878')), (9.58, 5.0, c('e8d098')), (19.2, 3.6, c('8ae0e8')), (NEP_AU, 3.6, c('4a6aff'))]
def _px(au): return 22 + 148 * math.sqrt(au / NEP_AU)
def s3(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t, 1.0)
    yy = 172
    for (au, r, col) in PLAN:
        x = _px(au); rr = x + 20
        circ(img, -20, yy, rr, c('1a2448'), 1.0, -14, 14, dash=2)
    sun(img, -14, yy, 30, ctx.t)
    s = max(0.0, min(1.0, (u - 0.3) / 3.2)); s = s if u < 3.5 else 1.0
    au_now = NEP_AU * s * s; px = 22 + 148 * s
    for x in range(14, int(px)):
        put(img, x, yy, c('ffe8a0') if (x + int(ctx.t * 40)) % 6 else c('fff8e0'))
    for (au, r, col) in PLAN:
        x = _px(au)
        if au == JUP_AU:
            disc(img, x, yy, r, ramp('5a3a20', '9a6a40', 'c89a68', 'e8c898', 'fff0d0'))
            rect(img, x - 5, yy - 2, x + 6, yy - 1, c('a86a3a')); rect(img, x - 5, yy + 2, x + 6, yy + 3, c('b87a4a'))
            put(img, x + 2, yy + 1, c('c04a2a')); put(img, x + 3, yy + 1, c('c04a2a'))
        elif au == 9.58:
            disc(img, x, yy, r, ramp('6a5a30', 'a8905a', 'd8c088', 'f0e0b0', 'fff8e0'))
            for k in range(-11, 12):
                if abs(k) > 5: put(img, x + k, yy + k * 0.2, c('d8c090')); put(img, x + k, yy + 1 + k * 0.2, c('8a7a50'))
        else:
            disc(img, x, yy, r, np.array([col * 0.35, col * 0.6, col * 0.85, np.minimum(255, col * 1.1), np.minimum(255, col * 1.35)]))
    _photon(img, px, yy, 0, 8)
    lab = [(1.0, 'p_earth', 148, CYAN), (JUP_AU, 'p_jup', 196, ORANGE), (NEP_AU, 'p_nep', 148, (140, 160, 255))]
    for (au, k, ly, col) in lab:
        if au_now >= au * 0.999:
            x = _px(au); al = 'l' if au < 20 else 'r'
            label(ctx, ctx.TX[k], x - (2 if al == 'l' else -3), ly, col, align=al)
            label(ctx, _ttl(ctx, au * T_SUN), x - (2 if al == 'l' else -3), ly + 11, WHITE, align=al)
    ctx.text(ctx.TX['s3a'], pop_y(u, 40), GOLD, 2)
    ctx.text(_ttl(ctx, au_now * T_SUN) if au_now * T_SUN >= 60 else (f'{au_now * T_SUN:.0f} s' if ctx.L == 'en' else f'{au_now * T_SUN:.0f}초'), 364, WHITE, 2)
    if u > 1.2: ctx.text(ctx.TX['s3c'], 402, (170, 175, 215)); ctx.text(ctx.TX['s3d'], 418, (170, 175, 215))

# ---------- 4: 가까운 별, 은하 ----------
def _star(img, x, y, r, rmp, t, gcol):
    glow(img, x, y, r * 2.4, gcol, 0.45)
    for k in range(int(r * 2.2)):
        a = 0.7 + 0.3 * math.sin(t * 5)
        for (dx, dy) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if k > r: put(img, x + dx * k, y + dy * k, rmp[3] * a + img[int(y + dy * k) % H, int(x + dx * k) % W] * (1 - a))
    disc(img, x, y, r, rmp)
GR = np.random.default_rng(44)
GAL = []
for i in range(1500):
    arm = i % 2; tt = GR.random() ** 0.8
    r = 4 + tt * 72; a = arm * math.pi + math.log(r / 4 + 1) * 2.4 + GR.normal(0, 0.28)
    GAL.append((r + GR.normal(0, 2.5), a, GR.random()))
for i in range(500):
    r = abs(GR.normal(0, 13)); GAL.append((r, GR.random() * 6.283, GR.random()))
for i in range(300):
    GAL.append((GR.random() * 78, GR.random() * 6.283, GR.random() * 0.5))
def s4(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t, 0.6)
    yy = 172
    if u < 2.6:
        sx, qx = 36, 146
        _star(img, sx, yy, 9, SUNR, ctx.t, c('ffd040'))
        _star(img, qx, yy, 6, ramp('5a0a04', 'a02010', 'e04a28', 'ff8a60', 'ffd0b0'), ctx.t + 1, c('ff5a3a'))
        for x in range(sx + 12, qx - 8, 3): put(img, x, yy, c('2a4478'))
        p = max(0.0, min(1.0, (u - 0.4) / 1.9))
        _photon(img, sx + 11 + (qx - sx - 19) * p, yy, 0, 7)
        label(ctx, 'Sun' if ctx.L == 'en' else '태양', sx, yy + 24, (200, 190, 140)); label(ctx, 'Proxima' if ctx.L == 'en' else '프록시마', qx, yy + 24, (255, 150, 130))
        ctx.text(ctx.TX['s4a'], pop_y(u, 40), GOLD, 2)
        ctx.text(ctx.tx('s4y', y=f'{PROX_LY * p:.2f}'), 364, WHITE if p < 1 else GOLD, 2)
        ctx.text(ctx.TX['s4c'], 404, (255, 150, 130))
        if u > 2.3: flash(img, (u - 2.3) / 0.3 * 0.9)
    else:
        v = u - 2.6; rot = v * 0.10
        zoom = 0.35 + 0.65 * eob(v / 0.8)
        cx = W / 2
        glow(img, cx, yy, 30 * zoom, c('ffe8b0'), 0.35)
        for (r, a, b) in GAL:
            aa = a + rot * (1.6 - r / 80)
            x = cx + r * zoom * math.cos(aa); y = yy + r * zoom * 0.55 * math.sin(aa)
            tw_ = b * (0.75 + 0.25 * math.sin(ctx.t * 4 + a * 9))
            if r < 12: col = c('fff4d0') if tw_ > 0.4 else c('e8c890')
            elif r < 35: col = c('d8dcff') if tw_ > 0.55 else c('8a90d8')
            else: col = c('9ab8ff') if tw_ > 0.6 else c('4a5aa8')
            if tw_ > 0.15: put(img, x, y, col)
        fill_circle(img, cx, yy, 3 * zoom + 1, c('fffaf0'))
        ua = rot * (1.6 - 41 / 80) + 0.9
        ux, uy = cx + 41 * zoom * math.cos(ua), yy + 41 * zoom * 0.55 * math.sin(ua)
        if int(ctx.t * 4) % 2 == 0: rect(img, ux - 1, uy - 1, ux + 2, uy + 2, c('ffd85a'))
        else: put(img, ux, uy, c('ffffff'))
        label(ctx, ctx.TX['s4u'], ux, uy - 9, GOLD)
        if v > 0.8:
            L = 78 * zoom
            line(img, cx - L, yy + 56, cx + L, yy + 56, c('ffd85a'))
            for s_ in (-1, 1):
                for k in range(4): put(img, cx + s_ * (L - k), yy + 56 - k, c('ffd85a')); put(img, cx + s_ * (L - k), yy + 56 + k, c('ffd85a'))
        ctx.text(ctx.TX['s4b'], pop_y(v, 40), GOLD, 2)
        if v > 0.8: ctx.text(ctx.TX['s4g'], 364, CYAN, 2); ctx.text(ctx.TX['s4d'], 404, (170, 175, 215))

# ---------- 5: 함정 — 시간 지연 ----------
def _big_rocket(img, cx, cy, flame, k=2):
    tmp = np.zeros((H, W, 3)); rocket(tmp, 30, 40, 1.0, flame)
    sub = tmp[24:62, 22:39]
    big = np.repeat(np.repeat(sub, k, 0), k, 1)
    m = big.sum(2) > 0
    y0, x0 = int(cy - big.shape[0] / 2), int(cx - big.shape[1] / 2)
    region = img[y0:y0 + big.shape[0], x0:x0 + big.shape[1]]
    region[m[:region.shape[0], :region.shape[1]]] = big[:region.shape[0], :region.shape[1]][m[:region.shape[0], :region.shape[1]]]

def _clock(img, cx, cy, frac, col):
    fill_circle(img, cx, cy, 19, col * 0.35); fill_circle(img, cx, cy, 17, c('0e1430')); circ(img, cx, cy, 18, col); circ(img, cx, cy, 17.4, col * 0.8)
    fill_circle(img, cx, cy - 21, 2.5, col); rect(img, cx - 1, cy - 20, cx + 2, cy - 17, col * 0.7)
    for k in range(12):
        a = k / 12 * 6.283; put(img, cx + 14 * math.cos(a), cy + 14 * math.sin(a), c('c0c8f0') if k % 3 == 0 else c('6a70a0'))
    a = frac * 6.283 - math.pi / 2
    thick(img, cx, cy, cx + 12 * math.cos(a), cy + 12 * math.sin(a), c('ffffff'), 2)
    b = frac / 12 * 6.283 - math.pi / 2
    thick(img, cx, cy, cx + 7 * math.cos(b), cy + 7 * math.sin(b), col, 2)
    fill_circle(img, cx + 0.5, cy + 0.5, 1.6, c('ff5a5a'))

def s5(ctx):
    img, u = ctx.img, ctx.u
    img[:] = c('03020c')
    r = np.random.default_rng(7)
    for i in range(90):
        x = r.random() * W; y0 = r.random() * H; sp = 60 + r.random() * 200
        y = (y0 + u * sp) % (H + 20) - 10; ln = int(2 + sp / 30)
        for k in range(ln): put(img, x, y - k, c('ffffff') if k < 2 else c('4a5aa8'))
    _big_rocket(img, W / 2, 172 + math.sin(ctx.t * 9) * 1.5, 0.6 + 0.4 * math.sin(ctx.t * 20), 3)
    p = max(0.0, min(1.0, (u - 1.6) / 3.6))
    _clock(img, 30, 180, PROX_LY * p * 3.0, c('7fe8ff'))
    _clock(img, 150, 180, SHIP_DAYS * p / 365.25 * 3.0, c('ffd85a'))
    label(ctx, ctx.TX['s5e'], 30, 154, CYAN); label(ctx, ctx.TX['s5u'], 150, 154, GOLD)
    label(ctx, ctx.tx('s5ey', v=f'{PROX_LY * p:.2f}'), 30, 208, WHITE, 2 if ctx.L == 'en' and False else 1)
    label(ctx, ctx.tx('s5ud', v=f'{SHIP_DAYS * p:.0f}'), 150, 208, WHITE)
    ctx.text(ctx.TX['s5a'], pop_y(u, 36), RED, 2)
    if u > 0.5: ctx.text(ctx.TX['s5s'], 76, WHITE)
    if u > 1.4: ctx.text(ctx.TX['s5c'], 384, (170, 175, 215)); ctx.text(ctx.TX['s5d'], 404, GOLD)

SCENES = [(4, 8, s1), (8, 12, s2), (12, 16, s3), (16, 22, s4), (22, 29, s5)]
SFX = [(4.0, 'zap', 1.0), (4.0, 'whoosh', 0.7), (7.8, 'ding', 0.8), (8.5, 'zap', 0.9), (8.5 + T_MOON, 'ding', 0.8), (8.5 + 2 * T_MOON, 'beep', 0.8),
       (12.0, 'whoosh', 0.8), (12.3, 'rise', 0.8), (16.0, 'whoosh', 0.7), (18.3, 'ding', 0.8), (18.5, 'boom', 0.5), (22.0, 'rumble', 0.7), (23.5, 'rise', 1.0)]

SRC_EN = ['Speed of light: 299,792.458 km/s (exact, SI definition)', 'NASA planetary fact sheets: Moon 384,400 km, 1 AU 149.6 million km, Jupiter 5.20 AU, Neptune 30.07 AU',
          'NASA: Proxima Centauri is about 4.25 light-years away (4.2465 ly); the Milky Way is about 100,000 light-years across',
          'Special relativity: time dilation factor 1/sqrt(1 - v²/c²) = 70.7 at 99.99% of c']
SRC_KO = ['빛의 속도: 초속 299,792.458km (SI 정의값)', 'NASA 행성 자료: 달 384,400km, 1AU 1억 4,960만km, 목성 5.20AU, 해왕성 30.07AU',
          'NASA: 프록시마 센타우리 약 4.25광년(4.2465광년), 우리 은하 지름 약 10만 광년', '특수상대성이론: 시간 지연 1/√(1-v²/c²) = 빛의 99.99%에서 약 70.7배']
META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'title': 'What if you traveled at light speed? 7.5 laps a second', 'series': 'What If', 'ep': 10,
        'hook': 'At light speed you would lap Earth 7.5 times every second and reach the Moon in 1.28 seconds.',
        'body': ['Sunlight takes 8 min 19 s to reach us, and about 4 h 10 min to reach Neptune.', 'The nearest star, Proxima Centauri, is about 4.25 light-years away. Crossing the Milky Way takes about 100,000 years.',
                 'The catch: nothing with mass can reach light speed. At 99.99%, your clock runs about 71x slower, so the trip to Proxima feels like 22 days.',
                 'Simplified visuals for education. All art and music are made with code.'],
        'next': 'What If #11: What if we built a space elevator?', 'bonus': 'Light from the Moon you see tonight is 1.3 seconds old.', 'question': 'Where would you go first?',
        'extra_tags': ['light speed', 'speed of light', 'time dilation'], 'sources': SRC_EN},
 'ko': {'channel': 'whatif_ko', 'title': '빛의 속도로 여행하면? 1초에 지구 7.5바퀴', 'series': '만약에', 'ep': 10,
        'hook': '빛의 속도면 1초에 지구를 7.5바퀴 돌고, 달까지 1.28초면 가요.',
        'body': ['햇빛이 지구까지 오는 데 8분 19초, 해왕성까지는 약 4시간 10분 걸려요.', '가장 가까운 별 프록시마 센타우리는 약 4.25광년, 우리 은하를 가로지르려면 약 10만 년이 걸려요.',
                 '함정: 질량이 있는 건 빛 속도에 닿을 수 없어요. 99.99%로 가면 내 시계가 약 71배 느려져서 프록시마까지 22일처럼 느껴져요.',
                 '이해를 돕기 위해 단순화한 그림입니다. 그림과 음악은 모두 코드로 만들었습니다.'],
        'next': '만약에 #11 우주 엘리베이터를 타면?', 'bonus': '오늘 밤 보는 달빛은 1.3초 전 빛이에요.', 'question': '빛의 속도면 어디부터 가 볼래요?',
        'extra_tags': ['빛의속도', '상대성이론'], 'sources': SRC_KO},
}
