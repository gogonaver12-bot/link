"""만약에 #12 — 태양이 블랙홀로 바뀌면? / What if the Sun became a black hole?"""
import math, numpy as np
from whatif_core import *
from kit1016 import *

N = 12
G = 6.67430e-11
M_SUN = 1.98847e30                 # 태양 질량 kg (IAU)
C = 299792458.0
R_SUN_KM = 696340                  # 태양 반지름 km (NASA)
AU_KM = 149597870.7
RS_KM = 2 * G * M_SUN / C ** 2 / 1000          # 2.95 km
D_BH_KM = 2 * RS_KM                            # 5.9 km
D_SUN_KM = 2 * R_SUN_KM                        # 1,392,680 km
SHRINK = D_SUN_KM / D_BH_KM                    # 23.6만 배
T_LIGHT = AU_KM * 1000 / C                     # 499 s
V_ORB = 2 * math.pi * AU_KM / (365.256 * 86400)  # 29.78 km/s
T_YEAR = 2 * math.pi * math.sqrt((AU_KM * 1000) ** 3 / (G * M_SUN)) / 86400   # 케플러 3법칙: 365.25일
FACTS = {'schwarzschild_radius_km': RS_KM, 'horizon_diameter_km': D_BH_KM, 'horizon_diameter_mi': D_BH_KM * MPH,
         'sun_diameter_km': D_SUN_KM, 'sun_diameter_mi': D_SUN_KM * MPH, 'shrink_factor': SHRINK, 'light_delay_s': T_LIGHT,
         'earth_orbit_kms': V_ORB, 'earth_orbit_mi_s': V_ORB * MPH, 'year_days_kepler': T_YEAR}
CHECKS = [f'Rs = 2GM/c^2 = 2 x 6.6743e-11 x 1.98847e30 / (2.9979e8)^2 = {RS_KM * 1000:.0f} m -> horizon diameter {D_BH_KM:.2f} km ({D_BH_KM * MPH:.2f} mi)',
          f'Sun diameter 1,392,680 km / {D_BH_KM:.3f} km = {SHRINK:,.0f}x smaller',
          f'Light delay 149,597,870.7 km / c = {T_LIGHT:.0f} s = 8 min 19 s',
          f'Kepler: T = 2 pi sqrt(a^3/GM) with the same M gives {T_YEAR:.2f} days, so Earth keeps the same orbit and year',
          'The Sun has far too little mass to ever collapse into a black hole (it will end as a white dwarf)']

TX = {
 'en': dict(h1='What if the Sun', h2='collapsed?', b1='Into a black hole just', b2='3.7 miles wide', next='Dig to the core?',
            s1a='Squeeze!', s1o='{d}', s1c='Same mass, 236,000x smaller', s1l='SUN WAS THIS BIG', s1e='(enlarged)',
            s2a='Still sunny...', s2c='Its last light is on the way', s2d='Then: lights out', s2t='{m}:{s:02d}',
            s3a='Same orbit', s3c="Black holes don't suck you in", s3d='Same mass, same pull: 1 year', s3e='Earth', s3v='18.5 mi/s',
            s4a='Deep freeze', s4c='No sunlight: oceans ice over', s4d='Relax: our Sun is too light', s4e='to ever become one'),
 'ko': dict(h1='태양이 블랙홀로', h2='바뀌면?', b1='지름이 겨우', b2='약 5.9km로 줄어요', next='중심까지 파면?',
            s1a='꾹!', s1o='{d}', s1c='질량은 그대로, 23만 6천 배 작게', s1l='원래 태양 크기', s1e='(크게 그림)',
            s2a='아직은 밝아요', s2c='마지막 빛이 오는 중', s2d='그리고 깜깜', s2t='{m}:{s:02d}',
            s3a='궤도는 그대로', s3c='블랙홀은 빨아들이지 않아요', s3d='질량이 같으면 1년도 그대로', s3e='지구', s3v='초속 29.8km',
            s4a='꽁꽁 얼어요', s4c='햇빛이 없으면 바다가 얼어요', s4d='안심: 태양은 너무 가벼워서', s4e='블랙홀이 될 수 없어요'),
}

def _d_txt(ctx, km):
    if ctx.L == 'en':
        mi = km * MPH
        return f'{mi:,.1f} mi' if mi < 100 else f'{fmt(mi)} mi'
    return f'{km:,.1f} km' if km < 100 else f'{fmt(km)} km'

# ---------- 훅 ----------
def hook_art(ctx):
    img, th = ctx.img, ctx.th
    space_bg(img, th, 0.5)
    cx, cy = W / 2, 182
    circ(img, cx, cy, 52, c('ffc840'), 1.0, dash=3, ph=int(th * 10))
    circ(img, cx, cy, 51, c('7a5a10'), 1.0, dash=3, ph=int(th * 10) + 3)
    black_hole(img, cx, cy, 9 * (1 + 0.06 * ctx.kp), th, nstars=300)
    a = th * 0.8
    globe(img, cx + 74 * math.cos(a), cy + 22 * math.sin(a), 5, th * 60, clouds=False, t=th)

def cta_art(ctx):
    img = ctx.img
    space_bg(img, ctx.th, 0.4)
    earth_cut(img, W / 2, 196, 46 * (1 + 0.03 * ctx.kp), 40 + ctx.th * 20, ctx.th, -90, 0)
    line(img, W / 2, 150, W / 2, 196, c('ffffff'), dash=2, ph=int(ctx.th * 8))

# ---------- 1: 꾹 눌러 블랙홀 ----------
def s1(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t, 0.5)
    cx, cy = W / 2, 176
    p = ease((u - 0.5) / 0.5)
    if u < 1.0:
        R = 46 * (1 - p) + 2 * p
        glow(img, cx, cy, R * 1.5, c('ff8a10'), 0.35)
        sun(img, cx, cy, max(1.5, R), ctx.t)
        if u > 0.5:
            for k in range(24):
                a = k / 24 * 6.283 + u
                r1 = R + 6 + (1 - p) * 20
                put(img, cx + r1 * math.cos(a), cy + r1 * math.sin(a), c('fff4b0'))
    else:
        v = u - 1.0
        circ(img, cx, cy, 46, c('ffc840'), 1.0, dash=3, ph=int(ctx.t * 8))
        black_hole(img, cx, cy, 8 + 0.6 * ctx.kp, ctx.t, nstars=280)
        if v < 0.5: flash(img, (0.5 - v) / 0.5 * 0.85)
        if v > 0.6:
            label(ctx, ctx.TX['s1l'], cx, cy - 54, (255, 200, 64))
            label(ctx, ctx.TX['s1e'], cx, cy + 20, (120, 125, 170))
    km = D_SUN_KM * (1 - p) + D_BH_KM * p if u < 1.0 else D_BH_KM
    if 0.5 < u < 1.0: km = math.exp(math.log(D_SUN_KM) * (1 - p) + math.log(D_BH_KM) * p)
    ctx.text(ctx.TX['s1a'], pop_y(u, 36), GOLD, 2)
    ctx.text(_d_txt(ctx, km), 364, WHITE if u < 1.0 else CYAN, 2)
    if u > 1.4: ctx.text(ctx.TX['s1c'], 404, (170, 175, 215))

# ---------- 2: 8분 19초 동안은 밝음 ----------
def s2(ctx):
    img, u = ctx.img, ctx.u
    left = max(0.0, T_LIGHT * (1 - (u - 0.3) / 3.6)) if u > 0.3 else T_LIGHT
    dark = ease((u - 4.0) / 0.5)
    day = [c('3a7ae0'), c('4a8ae8'), c('6aa4f0'), c('8ac0f8'), c('b8dcfc')]
    night = [c('02030c'), c('040614'), c('06091c'), c('0a0e26'), c('0e1430')]
    for i in range(12):
        f = i / 11 * 4; j = min(3, int(f)); q = f - j
        dcol = day[j] * (1 - q) + day[j + 1] * q; ncol = night[j] * (1 - q) + night[j + 1] * q
        rect(img, 0, i * 20, W, (i + 1) * 20, dcol * (1 - dark) + ncol * dark)
    if dark > 0.2: stars(img, ctx.t, 80, 8, 0, 232, 0.4, bright=dark)
    sx, sy = 132, 70
    if dark < 1:
        tmp = img.copy(); sun(tmp, sx, sy, 15, ctx.t); glow(tmp, sx, sy, 30, c('fff4b0'), 0.3)
        img[:] = img * dark + tmp * (1 - dark)
    if dark > 0.5:
        black_hole(img, sx, sy, 3, ctx.t, lens=False)
    gcol = [c('2e7228'), c('1c4a1c'), c('5c9a3a')]
    for x in range(W):
        hy = 232 + 6 * math.sin(x * 0.045) + 3 * math.sin(x * 0.13 + 1)
        g = gcol[0] * (1 - dark * 0.8)
        rect(img, x, hy, x + 1, H, g)
        rect(img, x, hy, x + 1, hy + 2, gcol[2] * (1 - dark * 0.8))
    for tx in (22, 150):
        rect(img, tx, 214, tx + 3, 236, c('5a3a1a') * (1 - dark * 0.7))
        for a in range(0, 360, 15):
            for r2 in range(0, 9):
                put(img, tx + 1 + r2 * math.cos(math.radians(a)), 210 + r2 * math.sin(math.radians(a)) * 0.9,
                    (c('3a9a3a') if r2 < 6 else c('1a5a1a')) * (1 - dark * 0.75))
    if dark > 0.3:
        r = np.random.default_rng(5)
        for k in range(45):
            x0, sp = r.random() * W, 14 + r.random() * 20
            yy = (r.random() * 240 + (u - 4.0) * sp * 3) % 250
            xx = x0 + 3 * math.sin(ctx.t * 2 + k)
            rect(img, xx, yy, xx + 2, yy + 2, c('e8f0ff') * min(1, dark))
        glow(img, sx, sy, 10 + 3 * math.sin(ctx.t * 8), c('ff9a40'), 0.3)
    jit = math.sin(ctx.t * 40) * 1.2 * dark
    draw_person(img, 86 + jit, 242, c('e04040'), ctx.t * 0.2, -0.25, 1.0, 4)
    m, s = divmod(int(math.ceil(left)), 60)
    ctx.text(ctx.TX['s2a'] if dark < 0.5 else ctx.TX['s2d'], pop_y(u, 36) if dark < 0.5 else pop_y(u - 4.0, 36), GOLD if dark < 0.5 else CYAN, 2)
    ctx.text(ctx.tx('s2t', m=m, s=s), 364, WHITE if left > 0 else (RED if int(ctx.t * 4) % 2 else (120, 40, 40)), 2)
    if dark < 0.5: ctx.text(ctx.TX['s2c'], 404, (170, 175, 215))

# ---------- 3: 궤도는 그대로 ----------
def s3(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t, 0.3)
    cx, cy = W / 2, 170
    for (r, col) in ((22, c('1e2a50')), (38, c('1e2a50')), (62, c('2a4a8a'))):
        circ(img, cx, cy, r, col, 0.62, dash=2)
    circ(img, cx, cy, 14, c('7a5a10'), 0.62, dash=3, ph=int(ctx.t * 6))
    black_hole(img, cx, cy, 4, ctx.t, nstars=40)
    for (r, sp, col, rr) in ((22, 4.15, c('b0a8a0'), 1.2), (38, 1.62, c('e8c888'), 1.8)):
        a = ctx.t * sp * 0.5
        fill_circle(img, cx + r * math.cos(a), cy + r * 0.62 * math.sin(a), rr, col)
    a = 1.2 + ctx.t * 0.9
    for k in range(1, 40):
        b = a - k * 0.03
        put(img, cx + 62 * math.cos(b), cy + 62 * 0.62 * math.sin(b), c('7fe8ff') if k < 14 else c('2a6a9a'))
    ex, ey = cx + 62 * math.cos(a), cy + 62 * 0.62 * math.sin(a)
    globe(img, ex, ey, 6, ctx.t * 80, clouds=False, t=ctx.t)
    label(ctx, ctx.TX['s3e'], ex, ey + 12, CYAN)
    ctx.text(ctx.TX['s3a'], pop_y(u, 36), GOLD, 2)
    if u > 0.8: ctx.text(ctx.TX['s3c'], 372, WHITE)
    if u > 2.2: ctx.text(ctx.TX['s3d'], 394, CYAN)

# ---------- 4: 꽁꽁 ----------
def _ice_globe(img, cx, cy, R, rot, t, frz):
    globe(img, cx, cy, R, rot, t=t, clouds=False)
    y0, y1 = max(0, int(cy - R - 1)), min(H, int(cy + R + 2)); x0, x1 = max(0, int(cx - R - 1)), min(W, int(cx + R + 2))
    X = (XX[y0:y1, x0:x1] + 0.5 - cx) / R; Y = (YY[y0:y1, x0:x1] + 0.5 - cy) / R
    rr = X * X + Y * Y; m = rr <= 1; Z = np.sqrt(np.clip(1 - rr, 0, 1))
    lat = np.degrees(np.arcsin(np.clip(-Y, -1, 1))); lon = np.degrees(np.arctan2(X, Z)) + rot
    thr = 90 - frz * 75 + 6 * np.sin(np.radians(lon) * 3) + 4 * np.sin(np.radians(lon) * 7 + 1)
    ice = m & (np.abs(lat) > thr)
    sh = np.clip(-X * 0.5 - Y * 0.35 + Z * 0.7, 0, 1)
    k = np.clip((sh * 4 + THR[y0:y1, x0:x1] * 0.8).astype(int), 0, 4)
    sub = img[y0:y1, x0:x1]
    sub[ice] = ICER[k[ice]]
    edge = ice & (np.abs(np.abs(lat) - thr) < 2.5)
    sub[edge] = c('ffffff')
    dim = 1 - 0.55 * min(1.0, frz * 1.5)
    sub[m] = sub[m] * dim + c('0a1030') * (1 - dim) * 0.5

def s4(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t, 0.3)
    frz = ease(u / 4.5)
    _ice_globe(img, W / 2, 174, 52 * (1 + 0.02 * ctx.kp), 30 + ctx.t * 12, ctx.t, frz)
    r = np.random.default_rng(int(ctx.t * 6))
    for k in range(18):
        x = r.random() * W; y = (r.random() * 260 + ctx.t * 30 * (1 + k % 3)) % 260
        put(img, x, y, c('e8f6ff'))
    ctx.text(ctx.TX['s4a'], pop_y(u, 36), CYAN, 2)
    if u < 3.8:
        if u > 0.6: ctx.text(ctx.TX['s4c'], 380, WHITE)
    else:
        ctx.text(ctx.TX['s4d'], 372, GOLD); ctx.text(ctx.TX['s4e'], 390, GOLD)

SCENES = [(4, 10, s1), (10, 16, s2), (16, 22, s3), (22, 29, s4)]
SFX = [(4.0, 'rumble', 0.8), (4.5, 'rise', 0.8), (5.0, 'boom', 1.0), (5.0, 'zap', 0.8), (10.0, 'whoosh', 0.6)] + \
      [(10.5 + k * 0.5, 'tick', 0.8) for k in range(7)] + [(14.0, 'zap', 1.0), (16.0, 'whoosh', 0.7), (22.0, 'rumble', 0.7), (25.8, 'ding', 0.9)]

SRC_EN = ['Schwarzschild radius 2GM/c² for one solar mass ≈ 2.95 km (diameter ≈ 5.9 km), computed from IAU solar mass', 'NASA: Sun radius about 696,000 km; 1 AU / speed of light = 499 s (8 min 19 s)', 'NASA Imagine the Universe: a same-mass black hole Sun would not change the gravity Earth feels',
          'Kepler’s third law: orbit period depends only on the central mass and orbit size, so Earth’s year stays 365.25 days', 'NASA: the Sun would need about 20 times more mass to become a black hole; it will end as a white dwarf']
SRC_KO = ['태양 질량의 슈바르츠실트 반지름 2GM/c² ≈ 2.95km(지름 약 5.9km), IAU 태양 질량으로 계산', 'NASA: 태양 반지름 696,340km, 햇빛이 지구까지 약 8분 19초',
          '케플러 제3법칙: 공전 주기는 중심 질량과 궤도 크기로만 정해짐 → 1년 365.25일 그대로', 'NASA: 태양은 블랙홀이 되려면 약 20배 더 무거워야 함 → 백색왜성이 됨']
META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'title': 'What if the Sun became a black hole? 3.7 miles wide', 'series': 'What If', 'ep': 12,
        'hook': 'Squeeze the Sun into a black hole and it would be only about 3.7 miles wide, with exactly the same mass.',
        'body': ['For 8 min 19 s nothing changes: the last sunlight is still on its way. Then everything goes dark.', 'Earth would NOT be sucked in. Same mass means the same pull, the same orbit and the same 365-day year.',
                 'Without sunlight, Earth slowly freezes. Good news: our Sun is far too light to ever become a black hole.', 'Simplified visuals for education. All art and music are made with code.'],
        'next': 'What If #13: What if you dug to Earth’s core?', 'bonus': 'Squeezed that small, the Sun would be about 236,000 times narrower.', 'question': 'What would you do in the last 8 minutes?',
        'extra_tags': ['black hole', 'sun black hole', 'event horizon'], 'sources': SRC_EN},
 'ko': {'channel': 'whatif_ko', 'title': '태양이 블랙홀로 바뀌면? 지름 5.9km', 'series': '만약에', 'ep': 12,
        'hook': '태양을 블랙홀로 누르면 질량은 그대로인데 지름은 약 5.9km밖에 안 돼요.',
        'body': ['8분 19초 동안은 아무 일도 없어요. 마지막 햇빛이 아직 오는 중이니까요. 그다음 깜깜해져요.', '지구는 빨려 들어가지 않아요. 질량이 같으면 당기는 힘도, 궤도도, 1년 365일도 그대로예요.',
                 '햇빛이 없으면 지구는 서서히 얼어요. 다행히 태양은 너무 가벼워서 블랙홀이 될 수 없어요.', '이해를 돕기 위해 단순화한 그림입니다. 그림과 음악은 모두 코드로 만들었습니다.'],
        'next': '만약에 #13 지구 중심까지 땅을 파면?', 'bonus': '그만큼 누르면 태양 지름이 약 23만 6천 배 줄어요.', 'question': '마지막 8분 동안 뭐 할래요?',
        'extra_tags': ['블랙홀', '태양'], 'sources': SRC_KO},
}
