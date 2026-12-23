"""만약에 #30 — 얼음이 물에 가라앉으면? / What if ice sank instead of floating?"""
import math, numpy as np
from whatif_core import *
from kit2430 import *

N = 30
RHO_ICE = 0.9167                                  # g/cm³, 0°C 얼음
RHO_W0 = 0.99984                                  # g/cm³, 0°C 물
RHO_SEA = 1.025                                   # 바닷물
EXPAND = RHO_W0 / RHO_ICE - 1                     # 얼면 부피 약 9% 증가
SUB_FRESH = RHO_ICE / RHO_W0                      # 민물에서 잠기는 비율 91.7%
SUB_SEA = RHO_ICE / RHO_SEA                       # 바닷물에서 89.4%
T_MAXD = 3.98                                     # 물이 가장 무거운 온도 °C
FACTS = {'ice_density': RHO_ICE, 'water_density_0C': RHO_W0, 'expand_fraction': EXPAND, 'submerged_fresh': SUB_FRESH, 'submerged_sea': SUB_SEA,
         'max_density_C': T_MAXD, 'max_density_F': T_MAXD * 9 / 5 + 32}
CHECKS = [f'0.99984 / 0.9167 - 1 = {EXPAND * 100:.1f}% bigger when frozen',
          f'Floating: submerged fraction = rho_ice / rho_water = {SUB_FRESH * 100:.1f}% in fresh water, {SUB_SEA * 100:.1f}% in seawater (1.025) -> about 90%',
          f'Water is densest at 3.98 C = {T_MAXD * 9 / 5 + 32:.1f} F, so lake bottoms stay near 4 C under the ice']

TX = {
 'en': dict(h1='What if ice', h2='sank in water?', b1='Lakes could freeze solid', b2='from the bottom up', next='Earth had rings?',
            s1a='9% bigger', s1b='Freezing locks water molecules', s1c='into an open hexagon pattern', s1l='WATER', s1r='ICE',
            s2a='90% underwater', s2b='Ice: 0.917 g/cm³. Water: 1.0', s2c='so ice floats, mostly hidden',
            s3a='A frozen lid', s3b='Ice on top keeps the water below', s3c='near 4°C (39°F): fish survive',
            s4a='Frozen solid', s4b='Sunken ice would pile up below', s4c='and the lake could freeze solid', s4d='Winter {n}'),
 'ko': dict(h1='얼음이 물에', h2='가라앉으면?', b1='호수가 바닥부터', b2='꽁꽁 얼 수 있어요', next='지구에 고리가?',
            s1a='얼면 9% 커짐', s1b='얼면 물 분자가 육각형으로', s1c='틈을 두고 자리를 잡아요', s1l='물', s1r='얼음',
            s2a='90%는 물속', s2b='얼음 0.917, 물 1.0 g/cm³', s2c='그래서 떠요, 대부분은 물속에',
            s3a='얼음 뚜껑', s3b='위를 덮은 얼음 덕에 아래 물은', s3c='약 4°C, 물고기가 살아요',
            s4a='꽁꽁 언 호수', s4b='가라앉은 얼음이 바닥부터 쌓여', s4c='호수가 통째로 얼 수 있어요', s4d='겨울 {n}번째'),
}

WATR = [c('3a8ad8'), c('2a6ab8'), c('1a4a98'), c('0e3070')]
ICEC = c('dff4ff'); ICED = c('9ac8e8'); ICEL = c('ffffff')

def ice_cube(img, x, y, w, h, t=0.0, tilt=0.0):
    pts = [(x, y), (x + w, y + tilt), (x + w, y + h + tilt), (x, y + h)]
    m = poly(img, pts, ICEC)
    img[m & (XX > x + w * 0.65)] = ICED
    img[m & (YY < y + 3 + (XX - x) * tilt / max(1, w))] = ICEL
    line(img, x + 2, y + h - 3, x + 5, y + 3, ICEL)
    outline_out(img, m, c('3a6a9a'))
    return m

def glass(img, t, cube_y, bubbles=True):
    """유리컵 옆모습 + 물 + 얼음."""
    x0, x1, top, bot = 50, 130, 110, 250
    rect(img, x0, top + 18, x1, bot, WATR[1])
    rect(img, x0, top + 18, x1, top + 20, c('9ad8ff'))
    for x in range(x0, x1): put(img, x, top + 18 + math.sin(x * 0.4 + t * 5) * 0.8, c('cdeeff'))
    for k, y in enumerate(range(top + 26, bot, 4)):
        rect(img, x0, y, x1, y + 4, WATR[min(3, 1 + (y - top) // 50)])
    ice_cube(img, 76, cube_y, 26, 22, t, 2 * math.sin(t * 2))
    if bubbles:
        r = np.random.default_rng(3)
        for k in range(26):
            bx = x0 + 6 + r.random() * (x1 - x0 - 12); sp = 30 + r.random() * 30
            by = bot - 4 - ((t * sp + r.random() * 200) % (bot - top - 26))
            ring(img, bx + math.sin(t * 3 + k) * 1.5, by, 1.5, c('cdeeff'))
    # 유리
    m = (XX >= x0 - 3) & (XX < x1 + 3) & (YY >= top) & (YY < bot + 4) & ~((XX >= x0) & (XX < x1) & (YY < bot))
    img[m] = img[m] * 0.4 + c('cfefff') * 0.6
    outline_out(img, m | ((XX >= x0) & (XX < x1) & (YY >= top) & (YY < bot)), c('0a1424'))
    for y in range(top + 6, bot - 6):
        if (y // 4) % 3: put(img, x0 + 3, y, c('ffffff'))
    rect(img, x1 - 6, top + 10, x1 - 4, top + 40, c('ffffff'))

def table(img):
    rect(img, 0, 254, W, H, c('5a3a22')); rect(img, 0, 254, W, 256, c('8a5a32'))
    for x in range(0, W, 24): rect(img, x, 258, x + 1, H, c('4a2e1a'))

def hook_art(ctx):
    img, th = ctx.img, ctx.th
    vgrad(img, smooth_cols([c('1a1e3a'), c('2a2e52'), c('3a3e68')], 12), 0, 254)
    table(img)
    ph = (th % 4) / 4                                 # 4초마다 얼음이 가라앉음(반복 이음새)
    cube_y = 124 + (250 - 24 - 124) * ease(ph / 0.6)
    glass(img, th, cube_y)
    if ph < 0.15: glow_disc(img, 89, 128, 22, c('ffffff'), 0.4 * (1 - ph / 0.15))
    # 큰 물음표 반짝
    for k in range(5):   # 차가운 김
        mx = 70 + k * 10 + 4 * math.sin(th * 3 + k); my = 104 - ((th * 16 + k * 7) % 30)
        ellipse(img, mx, my, 3, 2, c('9aa8d0'))
    sparkle(img, 146, 132, th * 6, c('ffd85a')); sparkle(img, 36, 170, th * 6 + 2, c('cdeeff'))

def cta_art(ctx):
    img, th = ctx.img, ctx.th
    stars(img, th, 90, seed=8)
    cx, cy, R = 90, 196, 40
    def rings(front):
        for k in range(900):
            a = k / 900 * 2 * math.pi
            for rr, col in ((R * 1.5, c('c8b890')), (R * 1.62, c('e8d8b0')), (R * 1.75, c('a89870')), (R * 1.9, c('d8c8a0'))):
                x, y = cx + rr * math.cos(a + th * 0.2), cy + rr * 0.22 * math.sin(a + th * 0.2)
                if (y > cy) == front: put(img, x, y, col)
    rings(False)
    globe(img, cx, cy, R * (1 + 0.03 * ctx.kp), 20 + th * 30, t=th)
    rings(True)

def h2o(img, x, y, ang, s=1.0):
    ellipse(img, x, y, 2.6 * s, 2.6 * s, c('ff4a4a'), outline=c('5a0a0a'))
    for d in (-0.95, 0.95):
        a = ang + d
        hx, hy = x + 4 * s * math.cos(a), y + 4 * s * math.sin(a)
        ellipse(img, hx, hy, 1.6 * s, 1.6 * s, c('f4f4f8'), outline=c('6a6a7a'))

LIQ = None
def s1(ctx):
    global LIQ
    img, u = ctx.img, ctx.u
    vgrad(img, smooth_cols([c('0e1430'), c('162046'), c('1e2a58')], 10), 0, H)
    g = ease((u - 1.0) / 1.0)
    # 왼쪽: 물(빽빽, 흔들림) / 오른쪽: 얼음(육각 격자, 틈) — 상자 높이 9% 더 큼
    bw = 70; bh = 100; top = 130
    lx0 = 12; rx0 = 98
    rect(img, lx0, top, lx0 + bw, top + bh, c('12306a'))
    rh = bh * (1 + EXPAND * g)
    rect(img, rx0, top + bh - rh, rx0 + bw, top + bh, mix(c('12306a'), c('1a3a6a'), g))
    for (x0, hh) in ((lx0, bh), (rx0, rh)):
        outline_out(img, (XX >= x0) & (XX < x0 + bw) & (YY >= top + bh - hh) & (YY < top + bh), c('9ad8ff'))
    if LIQ is None:
        r = np.random.default_rng(4); LIQ = [(r.random(), r.random(), r.random() * 6.28) for _ in range(30)]
    for i, (a, b, ph) in enumerate(LIQ):
        x = lx0 + 6 + a * (bw - 12) + 2 * math.sin(ctx.t * 6 + ph); y = top + 6 + b * (bh - 12) + 2 * math.cos(ctx.t * 5 + ph * 1.3)
        h2o(img, x, y, ctx.t * 3 + ph)
    # 얼음 격자: 벌집(육각형) — 분자마다 이웃 3개, 사이를 수소결합 점선으로
    st = 1 + EXPAND * g
    aa = 13.0; pts = []
    for j in range(-1, 9):
        for i in range(-1, 6):
            bx = rx0 + 12 + i * math.sqrt(3) * aa + (j % 2) * math.sqrt(3) * aa / 2
            by = j * 1.5 * aa
            for (ox, oy) in ((0, 0), (0, aa)):
                x = bx + ox; y = top + bh - 7 - (by + oy) * st
                if rx0 + 4 <= x <= rx0 + bw - 4 and top + bh - rh + 5 <= y <= top + bh - 5: pts.append((x, y, (by + oy)))
    for k, (x, y, _) in enumerate(pts):
        for (x2, y2, _) in pts[k + 1:]:
            d = math.hypot(x2 - x, (y2 - y) / st)
            if d < aa * 1.15 and g > 0.4:
                for q in range(1, 6, 2): put(img, x + (x2 - x) * q / 6, y + (y2 - y) * q / 6, c('7ae8ff'))
    for k, (x, y, _) in enumerate(pts):
        jig = (1 - g) * 3
        h2o(img, x + jig * math.sin(ctx.t * 6 + k), y + jig * math.cos(ctx.t * 5 + k), math.pi / 2 + 0.25 * math.sin(ctx.t * 2 + k) * (1 - g * 0.8), 0.85)
    ctx.text(ctx.TX['s1a'], 40, GOLD, 2)
    ctx.text(ctx.TX['s1l'], (top + bh + 6) * 1.5, CYAN, center=False, x=(lx0 + bw / 2) * 1.5 - 4 * len(ctx.TX['s1l']) * (1 if ctx.L == 'en' else 2))
    ctx.text(ctx.TX['s1r'], (top + bh + 6) * 1.5, WHITE, center=False, x=(rx0 + bw / 2) * 1.5 - 4 * len(ctx.TX['s1r']) * (1 if ctx.L == 'en' else 2))
    if g > 0.02: ctx.text(f'+{EXPAND * 100 * g:.1f}%', (top + bh - rh - 18) * 1.5, GOLD, center=False, x=(rx0 + 18) * 1.5)
    if u > 2.2: ctx.text(ctx.TX['s1b'], 384); ctx.text(ctx.TX['s1c'], 404, CYAN)

def s2(ctx):
    img, u = ctx.img, ctx.u
    wl = 124
    vgrad(img, smooth_cols([c('3a5a8a'), c('8ab0d0'), c('d8e8f4')], 10), 0, wl)
    vgrad(img, smooth_cols([c('2a6ab8'), c('124a90'), c('06204a')], 14), wl, H)
    bob = 2 * math.sin(ctx.t * 1.6)
    # 빙산: 위 10%, 아래 90%(넓이 비율로 그림)
    top_h = 20; sub_h = 112
    above = [(70, wl + bob), (80, wl - top_h + 8 + bob), (88, wl - top_h + bob), (100, wl - top_h + 6 + bob), (112, wl + bob)]
    below = [(112, wl + bob), (138, wl + 30 + bob), (130, wl + 74 + bob), (106, wl + sub_h + bob), (72, wl + sub_h - 16 + bob), (42, wl + 60 + bob), (52, wl + 22 + bob), (70, wl + bob)]
    mb = poly(img, below, c('7ab8e0'))
    img[mb & (XX > 110)] = c('5a98c8'); img[mb & (XX < 62)] = c('9ad0f0')
    outline_out(img, mb, c('0a2a50'))
    ma = poly(img, above, ICEC)
    img[ma & (XX > 98)] = ICED
    outline_out(img, ma, c('3a6a9a'))
    # 수면
    for x in range(W): put(img, x, wl + math.sin(x * 0.3 + ctx.t * 4) * 0.8, c('e8f6ff'))
    # 물고기 몇 마리
    for k in range(3):
        fx = (ctx.t * (14 + k * 6) + k * 70) % (W + 30) - 15; fy = 170 + k * 22 + 3 * math.sin(ctx.t * 2 + k)
        fish(img, fx, fy, 1, k)
    # 비율 표시
    for y in range(int(wl - top_h + bob), int(wl + sub_h + bob), 3): put(img, 156, y, c('ffd85a'))
    ctx.text('10%', (wl - 16) * 1.5 - 4, WHITE, center=False, x=160 * 1.5 - 8)
    ctx.text('90%', (wl + 50) * 1.5, GOLD, center=False, x=160 * 1.5 - 8)
    ctx.text(ctx.TX['s2a'], 40, GOLD, 2)
    ctx.text(ctx.TX['s2b'], 384); ctx.text(ctx.TX['s2c'], 404, CYAN)

FISHC = [ramp('a84a10', 'f08a20', 'ffd060'), ramp('5a5a10', 'b0b030', 'f0f080'), ramp('7a2040', 'd04a70', 'ff9ab0')]
def fish(img, x, y, d, k):
    R3 = FISHC[k % 3]
    ellipse(img, x, y, 6, 3.4, R3[1], outline=c('1a0a04'))
    ellipse(img, x + 1, y - 1, 3, 1.4, R3[2])
    poly(img, [(x - 5 * d, y), (x - 10 * d, y - 4), (x - 10 * d, y + 4)], R3[0])
    put(img, x + 3 * d, y - 1, c('101010'))

def lake(img, t, ice_top=0.0, ice_bottom=0.0, fish_ok=True, snow=True, u=0.0):
    """호수 단면: 위 얼음(ice_top 두께 px), 바닥 얼음(ice_bottom 두께 px)."""
    sky = smooth_cols([c('5a6a90'), c('a8b8d0'), c('dce4ee')], 10)
    vgrad(img, sky, 0, 120)
    if snow:
        r = np.random.default_rng(2)
        for k in range(60):
            x = (r.random() * W + math.sin(t + k) * 6) % W; y = (r.random() * 120 + t * 20) % 120
            put(img, x, y, c('ffffff'))
    # 땅(양옆 둑)
    rect(img, 0, 120, W, H, c('3a2a1a'))
    basin = mask_poly([(14, 120), (166, 120), (150, 200), (120, 240), (60, 240), (30, 200)])
    img[basin] = WATR[2]
    for y in range(120, 241, 6):
        rr = basin & (YY >= y) & (YY < y + 6)
        img[rr] = WATR[min(3, 1 + (y - 120) // 40)]
    edge_of(img, basin, c('1a1208'))
    rect(img, 0, 116, 16, 121, c('f4f8ff')); rect(img, 164, 116, W, 121, c('f4f8ff'))
    if ice_bottom > 0:
        bm = basin & (YY >= 240 - ice_bottom)
        img[bm] = ICED
        for y in range(int(240 - ice_bottom), 240, 5): img[bm & (YY == y)] = ICEC
    if ice_top > 0:
        tm = basin & (YY < 120 + ice_top)
        img[tm] = ICEC; img[tm & (YY < 122)] = ICEL
        edge_of(img, tm, c('6a9ac0'))
        rect(img, 14, 114, 166, 120, c('f4f8ff'))
    # 수초
    for k, x in enumerate((44, 70, 112, 136)):
        for j in range(10):
            yy = 236 - j * 3
            if yy < 120 + ice_top + 2 or yy > 240 - ice_bottom: continue
            put(img, x + math.sin(t * 2 + j * 0.5 + k) * 2, yy, c('3a8a3a'))
    return basin

def s3(ctx):
    img, u = ctx.img, ctx.u
    lake(img, ctx.t, ice_top=10)
    # 물고기
    for k in range(4):
        fx = 40 + ((ctx.t * (10 + k * 5) + k * 40) % 100); fy = 160 + k * 16 + 2 * math.sin(ctx.t * 2 + k)
        if fy > 236: fy = 230
        fish(img, fx, fy, 1, k)
    # 온도 눈금(오른쪽)
    for (y, lb) in ((128, '0°C'), (232, '4°C')):
        line(img, 150, y, 158, y, c('ffd85a'))
    # 스케이트 타는 사람
    sx = 30 + (ctx.t * 20) % 110
    draw_person(img, sx, 114, c('e04040'), ctx.t * 2, 0.15, 1.0)
    ctx.text(ctx.TX['s3a'], 40, GOLD, 2)
    ctx.text('0°C / 32°F' if ctx.L == 'en' else '0°C', 128 * 1.5 - 6, WHITE, center=False, x=162 * 1.5 - (40 if ctx.L == 'en' else 0) - 18)
    ctx.text('4°C / 39°F' if ctx.L == 'en' else '4°C', 232 * 1.5 - 22, GOLD, center=False, x=162 * 1.5 - (40 if ctx.L == 'en' else 0) - 18)
    ctx.text(ctx.TX['s3b'], 384); ctx.text(ctx.TX['s3c'], 404, CYAN)

def s4(ctx):
    img, u = ctx.img, ctx.u
    winters = u / 1.4                               # 6.4초에 약 4~5번의 겨울
    n = int(winters) + 1
    pile = min(118, 26 * winters)
    lake(img, ctx.t, ice_top=0, ice_bottom=pile)
    # 수면에서 생긴 얼음판이 계속 가라앉음
    ph = winters % 1
    for k in range(3):
        y = 122 + (240 - pile - 122 - 6) * ease((ph + k * 0.33) % 1)
        x = 50 + k * 28
        if y < 238 - pile: ice_cube(img, x, y, 22, 6, ctx.t, 1.5 * math.sin(ctx.t * 3 + k))
    # 남은 물에서 몰려 있는 물고기
    room = 240 - pile - 124
    for k in range(3):
        if room > 12:
            fx = 50 + ((ctx.t * (12 + k * 4) + k * 30) % 80); fy = 128 + (k + 0.5) * room / 3.5
            fish(img, fx, fy, 1, k)
    if pile >= 116:
        for k in range(3): fish(img, 60 + k * 24, 140 + k * 10, 1, k)   # 얼음에 갇힘
    ctx.text(ctx.TX['s4a'], 40, GOLD, 2)
    ctx.text(ctx.tx('s4d', n=n), 92, CYAN)
    ctx.text(ctx.TX['s4b'], 384); ctx.text(ctx.TX['s4c'], 404, ORANGE)

SCENES = [(4, 10, s1), (10, 16, s2), (16, 22, s3), (22, 29, s4)]
SFX = [(0.0, 'splash', 0.5), (4.0, 'whoosh', 0.7), (5.0, 'ding', 0.8), (10.0, 'splash', 1.0), (16.0, 'whoosh', 0.6), (22.0, 'rumble', 0.6), (23.5, 'tick', 0.8), (25.0, 'tick', 0.8), (26.5, 'tick', 0.8)]

SRC_EN = ['USGS Water Science School: when water freezes its density drops by about 9%, so ice floats (pure ice is about 0.917 g/cm³ at 0°C)',
          'USGS: about 90% of an iceberg is below the waterline (ice 0.917 / seawater 1.025 g/cm³ = 89%)',
          'USGS: fresh water is densest at about 4°C (39°F), so deep lake bottoms stay near 4°C while ice covers the top']
SRC_KO = ['미국 지질조사국(USGS): 물이 얼면 밀도가 약 9% 줄어 얼음이 뜸(순수한 얼음 0°C 약 0.917 g/cm³)',
          'USGS: 빙산은 약 90%가 물속에 있음(얼음 0.917 ÷ 바닷물 1.025 = 89%)',
          'USGS: 민물은 약 4°C에서 밀도가 가장 커서, 얼음이 위를 덮어도 깊은 호수 바닥은 약 4°C로 유지됨']
META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'title': 'What if ice sank? The 9% that saves lakes', 'series': 'What If', 'ep': 30,
        'hook': 'Water is weird: it gets about 9% bigger when it freezes, so ice floats. If ice sank instead, lakes could freeze solid from the bottom up.',
        'body': ['Freezing locks water molecules into an open hexagon pattern, so ice (0.917 g/cm³) is lighter than water.', 'That is why about 90% of an iceberg hides underwater, and why ice forms a lid on lakes while the bottom stays near 4°C (39°F).',
                 'If ice sank, each winter’s ice would pile up on the bottom, and lakes could freeze solid, a big problem for fish.', 'Simplified visuals for education. All art and music are made with code.'],
        'next': 'What If #31: What if Earth had rings?', 'bonus': 'That 9% expansion is why frozen pipes can burst.', 'question': 'Know any other liquid that floats when frozen?',
        'extra_tags': ['ice', 'why ice floats', 'water'], 'sources': SRC_EN},
 'ko': {'channel': 'whatif_ko', 'title': '얼음이 가라앉으면? 호수를 지키는 9%', 'series': '만약에', 'ep': 30,
        'hook': '물은 이상해요. 얼면 부피가 약 9% 커져서 얼음이 떠요. 얼음이 가라앉는다면 호수가 바닥부터 꽁꽁 얼 수 있어요.',
        'body': ['얼면 물 분자가 틈 있는 육각형으로 자리 잡아 얼음(0.917 g/cm³)이 물보다 가벼워요.', '그래서 빙산은 약 90%가 물속에 있고, 호수는 얼음이 뚜껑처럼 덮여 바닥이 약 4°C로 유지돼요.',
                 '얼음이 가라앉으면 겨울마다 바닥에 쌓여 호수가 통째로 얼 수 있어요. 물고기에겐 큰일이죠.', '이해를 돕기 위해 단순화한 그림입니다. 그림과 음악은 모두 코드로 만들었습니다.'],
        'next': '만약에 #31 지구에 고리가 있다면?', 'bonus': '겨울에 수도관이 터질 수 있는 것도 이 9% 때문이에요.', 'question': '얼면 뜨는 다른 물질, 아는 거 있나요?',
        'extra_tags': ['얼음', '물의비밀'], 'sources': SRC_KO},
}
