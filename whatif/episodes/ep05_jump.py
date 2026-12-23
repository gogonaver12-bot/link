"""만약에 #5 — 다른 행성에서 점프하면? / What if you jumped on other planets?"""
import math, numpy as np
from whatif_core import *
from wk_lib import *

N = 5
G0 = 9.81
H0 = 0.5                                   # m, ordinary standing jump on Earth
V0 = math.sqrt(2 * G0 * H0)                # same take-off speed everywhere: 3.13 m/s
WORLDS = {'earth': 9.81, 'moon': 1.62, 'mars': 3.71, 'jupiter': 24.79, 'pluto': 0.62}   # NASA planetary fact sheet
HT = {k: H0 * G0 / g for k, g in WORLDS.items()}           # height ~ 1/g
AIR = {k: 2 * V0 / g for k, g in WORLDS.items()}           # time in the air
FT = 3.28084
FACTS = {'takeoff_speed_ms': V0, **{f'height_m_{k}': v for k, v in HT.items()}, **{f'air_time_s_{k}': v for k, v in AIR.items()}}
CHECKS = [f'Same take-off speed v0 = sqrt(2*9.81*0.5) = {V0:.2f} m/s; height h = v0^2/(2g) = 0.5 m * 9.81/g',
          *[f'{k}: g = {g} m/s^2 -> height {HT[k]:.2f} m ({HT[k] * FT:.1f} ft), air time 2*v0/g = {AIR[k]:.2f} s' for k, g in WORLDS.items()],
          'Jupiter has no solid surface: 24.79 m/s^2 is the gravity at the 1-bar cloud level']

def hstr(L, m):
    if L == 'en':
        f = m * FT
        return f'{f * 12:.1f} in' if f < 1 else f'{f:.1f} ft'
    return f'{m * 100:.0f}cm' if m < 1 else f'{m:.1f}m'

TX = {
 'en': dict(h1='What if you jump', h2='on other worlds?', b1=f'Same jump: {HT["earth"] * FT:.1f} ft on Earth', b2=f'{HT["pluto"] * FT:.0f} ft on Pluto!', next='Star in a spoon?',
            earth='EARTH', moon='MOON', mars='MARS', jupiter='JUPITER', pluto='PLUTO', grav='Gravity: {p} of Earth', grav2='Gravity: {p} Earth', jump='Jump: {h}', air='Air time: {s} s',
            nos='No surface: cloud-top gravity', ff='2x speed', ghost='Earth jump', sumt='Best jump?', sumb='Same take-off speed everywhere',
            lbl={'earth': 'Earth', 'moon': 'Moon', 'mars': 'Mars', 'jupiter': 'Jupiter', 'pluto': 'Pluto'}),
 'ko': dict(h1='다른 행성에서', h2='점프하면?', b1='지구에서 50cm 점프가', b2=f'명왕성에선 {HT["pluto"]:.1f}m!', next='중성자별 한스푼?',
            earth='지구', moon='달', mars='화성', jupiter='목성', pluto='명왕성', grav='중력: 지구의 {p}', grav2='중력: 지구의 {p}', jump='높이: {h}', air='공중에 뜬 시간: {s}초',
            nos='땅이 없어요: 구름 꼭대기 중력', ff='2배속', ghost='지구 점프', sumt='누가 제일 높이?', sumb='어디서나 같은 힘으로 뛰었을 때',
            lbl={'earth': '지구', 'moon': '달', 'mars': '화성', 'jupiter': '목성', 'pluto': '명왕성'}),
}

GY = 236                 # ground line
KP = [0.0]
PXM = 14.0               # pixels per metre (same scale in every world)
ASTRO = ["..WWw..", ".WWWWw.", ".WGGgw.", ".WGGGw.", "..WWw..", "WWWWWWw", "W.WWw.w", "W.WRw.w", "..WWw..", "..W.w..", "..W.w..", ".KK.KK."]
ASTRO_UP = ["W.WWw.w", "W.WWw.w", ".WGGgw.", ".WGGGw.", "..WWw..", ".WWWWw.", "..WWw..", "..WRw..", "..WWw..", "..W.w..", ".W...w.", "KK...KK"]
CROUCH = ["..WWw..", ".WWWWw.", ".WGGgw.", ".WGGGw.", "..WWw..", "WWWWWWw", "W.WRw.w", "..WWw..", ".WW.ww.", ".KK.KK."]
APAL = {'W': c('eef2fa'), 'w': c('a8b0c4'), 'G': c('e0a020'), 'g': c('fff0a0'), 'R': c('e83a3a'), 'K': c('3a3a48')}

def astro(img, x, feet_y, mode):
    rows = {'stand': ASTRO, 'air': ASTRO_UP, 'crouch': CROUCH}[mode]
    sprite(img, rows, APAL, x - 7, feet_y - len(rows) * 2, 2)
    # dark outline for readability
    m = np.zeros((H, W), bool)
    for j, r in enumerate(rows):
        for i, ch in enumerate(r):
            if ch != '.':
                y0, x0 = int(feet_y - len(rows) * 2 + j * 2), int(x - 7 + i * 2)
                m[max(0, y0):max(0, y0 + 2), max(0, x0):max(0, x0 + 2)] = True
    outline(img, m, c('101018'))

def jump_state(u, starts, air, speed=1.0):
    """returns (height_m, mode, elapsed_air) for jumps starting at local times `starts` (seconds of video)."""
    for s0 in starts:
        a = (u - s0) * speed
        if -0.15 <= a < 0: return 0.0, 'crouch', 0.0
        if 0 <= a < air:
            tt = a; g = 2 * V0 / air
            return max(0.0, V0 * tt - 0.5 * g * tt * tt), 'air', tt
        if air <= a < air + 0.12: return 0.0, 'crouch', air
    return 0.0, 'stand', 0.0

def ruler(ctx, top_m):
    img = ctx.img; L = ctx.L
    step = 1 / FT if L == 'en' else 1.0
    major = 5 if L == 'en' else 1
    rect(img, 12, GY - top_m * PXM, 13, GY, c('c8c8d8'))
    k = 0
    while k * step <= top_m + 1e-6:
        y = GY - k * step * PXM
        big = (k % major == 0)
        rect(img, 12, y, 16 if big else 14, y + 1, c('ffffff') if big else c('8a8aa0'))
        if big and k > 0:
            ctx.text(f'{k} ft' if L == 'en' else f'{k}m', LY(y) - 8, (200, 200, 220), center=False, x=LX(18))
        k += 1

def peak_line(img, h, col, x0=24, x1=176):
    y = GY - h * PXM
    dline(img, x0, y, x1, y, col, 3, 3)

def dust(img, u, land_times, x, col):
    for lt in land_times:
        a = u - lt
        if 0 <= a < 0.5:
            for k in range(8):
                s = -1 if k % 2 else 1
                put(img, x + s * (4 + a * 30 * (0.5 + (k % 4) / 4)), GY - 1 - a * 10 * (k % 3) + a * a * 20, col)

# ---------- worlds ----------
def bg_earth(img, t):
    vgrad(img, 0, GY, c('3a78d8'), c('a8d4f8'), steps=6)
    for i, (cx0, cy0, s) in enumerate(((30, 60, 1.0), (120, 96, 0.8), (70, 150, 0.6))):
        x = (cx0 + t * 4 * s) % (W + 40) - 20
        for (dx, dy, r) in ((0, 0, 7), (8, -3, 9), (17, 0, 7), (8, 3, 6)):
            m = ellipse_mask(x + dx * s, cy0 + dy * s, r * s, r * s * 0.7); img[m] = c('ffffff')
        m2 = ellipse_mask(x + 8 * s, cy0 + 4 * s, 14 * s, 3 * s); img[m2] = c('d8e8f8')
    rect(img, 0, GY, W, H, c('5a3a1a'))
    rect(img, 0, GY, W, GY + 5, c('4aa83a')); rect(img, 0, GY, W, GY + 1, c('8ad85a'))
    for x in range(0, W, 5): put(img, x + (x * 7) % 3, GY - 1, c('3a8a2a'))
    for x in range(3, W, 11): rect(img, x, GY + 9 + (x % 4), x + 2, GY + 10 + (x % 4), c('3a2410'))

def bg_moon(img, t):
    vgrad(img, 0, GY, c('000000'), c('06060c'))
    stars(img, t, seed=41, n=90, y1=GY - 10)
    globe(img, 148, 112, 11, 60 + t * 20, light=(-0.7, -0.3, 0.6), t=t)
    gm = np.zeros((H, W), bool); gm[GY:] = True
    rect(img, 0, GY, W, H, c('8a8890'))
    rect(img, 0, GY, W, GY + 1, c('c8c6cc'))
    for (x, y, r) in ((30, GY + 14, 8), (110, GY + 24, 12), (160, GY + 10, 5), (70, GY + 40, 6)):
        m = ellipse_mask(x, y, r, r * 0.35); img[m] = c('6a6870')
        m2 = ellipse_mask(x + 1, y + 1, r * 0.8, r * 0.25); img[m2] = c('5a5860')
        rect(img, x - r, y - r * 0.35, x + r, y - r * 0.35 + 1, c('b0aeb4'))

def bg_mars(img, t):
    vgrad(img, 0, GY, c('b08058'), c('e8c8a0'), steps=6)
    ball(img, 32, 116, 4, ramp('e8e0c8', 'fffbe8'))
    for x in range(W):
        hy = GY - 22 + 8 * math.sin(x * 0.03 + 0.5) + 3 * math.sin(x * 0.11)
        rect(img, x, hy, x + 1, GY, c('a86a44'))
        put(img, x, hy, c('c88a5a'))
    rect(img, 0, GY, W, H, c('8a3a1a')); rect(img, 0, GY, W, GY + 1, c('c8643a'))
    for (x, y, r) in ((26, GY + 6, 4), (140, GY + 12, 6), (90, GY + 26, 3), (160, GY + 30, 4)):
        m = ellipse_mask(x, y, r, r * 0.6); img[m] = c('5a2410'); m2 = ellipse_mask(x - 1, y - 1, r * 0.6, r * 0.3); img[m2] = c('a8502a')
    r = np.random.default_rng(3)
    for k in range(30):
        x = (r.random() * W + t * 18 * (0.5 + r.random())) % W; y = GY - 30 + r.random() * 30
        put(img, x, y, c('d8a070'))

BANDS = [c('e8dcc8'), c('c8945a'), c('f0e4cc'), c('a8643a'), c('e0c8a0'), c('8a4a2a'), c('f4ecd8')]
def bg_jupiter(img, t):
    vgrad(img, 0, GY, c('0a0c1e'), c('2a2440'))
    stars(img, t, seed=52, n=60, y1=GY - 40)
    ball(img, 150, 118, 5, ramp('8a6a20', 'd0b040', 'fff0a0'), outline_col=c('000000'))
    for y in range(GY - 6, H):
        k = ((y - GY + 6) // 8) % len(BANDS)
        img[y] = BANDS[k]
    for i in range(14):
        k = i % len(BANDS); yy = GY - 2 + i * 6 + 3
        sp = (10 if i % 2 else -7) * (1 + i * 0.1)
        xx = (i * 37 + t * sp) % (W + 40) - 20
        m = ellipse_mask(xx, yy, 9 + i % 3 * 3, 2.2)
        img[m] = BANDS[(k + 2) % len(BANDS)]
        m2 = ellipse_mask(xx - 2, yy, 4, 1.2); img[m2] = BANDS[(k + 3) % len(BANDS)]
    # little platform to stand on
    rect(img, 62, GY, 118, GY + 3, c('5a6a8a')); rect(img, 62, GY, 118, GY + 1, c('a8b8d8'))
    for x in (66, 114): rect(img, x, GY + 3, x + 2, GY + 8, c('3a4a6a'))

def bg_pluto(img, t):
    global KP
    vgrad(img, 0, GY, c('000004'), c('0a0814'))
    stars(img, t, seed=63, n=120, y1=GY - 30)
    ball(img, 146, 132, 15 * (1 + 0.06 * KP[0]), ramp('3a3638', '5a5654', '7a7470', 'a09a94'), light=(-0.8, -0.3), outline_col=c('000000'))
    rect(img, 30, 52, 32, 54, c('ffffff')); put(img, 31, 51, c('fff0c0')); put(img, 31, 54, c('fff0c0')); put(img, 29, 53, c('fff0c0')); put(img, 32, 53, c('fff0c0'))
    for x in range(W):
        hy = GY - 30 + 14 * abs(math.sin(x * 0.05 + 1)) + 4 * math.sin(x * 0.2)
        rect(img, x, hy, x + 1, GY, c('6a4a40'))
        put(img, x, hy, c('a87a68'))
    rect(img, 0, GY, W, H, c('e8dccc')); rect(img, 0, GY, W, GY + 1, c('fff8ee'))
    for (x, y, rx) in ((40, GY + 16, 20), (130, GY + 30, 26), (100, GY + 9, 10)):
        m = ellipse_mask(x, y, rx, 3); img[m] = c('d8b8a0')
    for x in range(0, W, 13): put(img, x + (x * 3) % 5, GY + 4 + (x * 7) % 20, c('c8a890'))

BG = {'earth': bg_earth, 'moon': bg_moon, 'mars': bg_mars, 'jupiter': bg_jupiter, 'pluto': bg_pluto}

def world_scene(ctx, key, starts, speed=1.0, ruler_m=3.5, ff=False):
    img, u, L = ctx.img, ctx.u, ctx.L
    KP[0] = ctx.kp
    BG[key](img, ctx.t)
    ruler(ctx, ruler_m)
    air = AIR[key]
    h, mode, ta = jump_state(u, starts, air, speed)
    if key != 'earth':
        peak_line(img, HT['earth'], c('8a8aa0'), 110, 176)
        ctx.text(ctx.TX['ghost'], LY(GY - HT['earth'] * PXM) - 18, (170, 170, 200), center=False, x=LX(122))
    reached = any(u >= s0 + (air / 2) / speed for s0 in starts)
    if reached: peak_line(img, HT[key], c('ffd85a'), 24, 100)
    x = 90
    astro(img, x, GY - h * PXM, mode)
    if h > 0.05:
        sh = max(2, 6 - h); rect(img, x - sh, GY, x + sh, GY + 1, img[GY, int(x)] * 0.6)
    dust(img, u, [s0 + air / speed for s0 in starts], x, c('d8d0c0') if key != 'mars' else c('c87a4a'))
    band = np.zeros((H, W), bool); band[247:283, 30:150] = True
    darken(img, 0.55, band)
    pct = WORLDS[key] / G0 * 100
    ps = (f'{pct / 100:.1f}x' if L == 'en' else f'{pct / 100:.1f}배') if pct > 100 else f'{pct:.0f}%'
    if key == 'earth': ps = '100%'
    ctx.text(ctx.TX[key], 40, GOLD, 2)
    ctx.text(ctx.tx('grav2' if pct > 100 else 'grav', p=ps), 84, WHITE)
    if key == 'jupiter': ctx.text(ctx.TX['nos'], 104, ORANGE)
    if ff: ctx.text(('>> ' if L == 'en' else '▶▶ ') + ctx.TX['ff'], 104, LIME)
    best = HT[key] if reached else h
    ctx.text(ctx.tx('jump', h=hstr(L, best)), 376)
    ctx.text(ctx.tx('air', s=f'{(ta if mode == "air" else (air if reached else 0)):.1f}'), 396, CYAN)

def s_earth(ctx): world_scene(ctx, 'earth', [0.5, 1.5, 2.5, 3.5], ruler_m=3.0)
def s_moon(ctx): world_scene(ctx, 'moon', [0.08], ruler_m=4.0)
def s_mars(ctx): world_scene(ctx, 'mars', [0.15, 2.1], ruler_m=3.0)
def s_jup(ctx): world_scene(ctx, 'jupiter', [0.5 * k + 0.25 for k in range(8)], ruler_m=3.0)
def s_pluto(ctx): world_scene(ctx, 'pluto', [0.4], speed=2.0, ruler_m=8.5, ff=True)

def s_sum(ctx):
    img, u, L = ctx.img, ctx.u, ctx.L
    space_bg(img, ctx.t, 1.0)
    order = ['pluto', 'moon', 'mars', 'earth', 'jupiter']
    cols = {'pluto': (232, 220, 204), 'moon': (200, 200, 210), 'mars': (232, 120, 70), 'earth': (90, 170, 255), 'jupiter': (230, 190, 120)}
    items = [(f"{ctx.TX['lbl'][k]} {hstr(L, HT[k])}", HT[k], cols[k]) for k in order]
    bars(ctx, items, top=104, gap=34, step=0.5)
    ph = (ctx.t * 0.8) % 1.0
    ctx.text(ctx.TX['sumt'], 40, GOLD, 2)
    ctx.text(ctx.TX['sumb'], 376, CYAN)
    astro(img, 160, 300 - 4 * ph * (1 - ph) * 40, 'air' if 0.05 < ph < 0.95 else 'stand')
    rect(img, 140, 300, 180, 302, c('e8dccc'))

def hook_art(ctx):
    img = ctx.img
    KP[0] = ctx.kp
    bg_pluto(img, ctx.t)
    ph = ((ctx.th + 0.6) / 5.05) % 1.0          # Pluto jump at 2x speed, loops seamlessly
    h = 4 * ph * (1 - ph) * HT['pluto']
    peak_line(img, HT['pluto'], c('ffd85a'), 60, 120)
    astro(img, 90, GY - h * PXM, 'air' if h > 0.05 else 'stand')
    band = np.zeros((H, W), bool); band[263:292, 20:160] = True
    darken(img, 0.55, band)

def cta_art(ctx):
    img, th = ctx.img, ctx.th
    space_bg(img, ctx.t)
    # spoon
    bowl = ellipse_mask(80, 200, 30, 16)
    handle = poly_mask([(104, 194), (170, 168), (172, 174), (106, 204)])
    shade_fill(img, handle | bowl, ramp('6a7080', '9aa0b0', 'c8ccd8', 'eef0f6'), lx=-0.5, ly=-0.8)
    outline(img, handle | bowl, c('000000'))
    inner = ellipse_mask(80, 198, 25, 11); img[inner] = c('8a90a0')
    p = 1 + 0.15 * math.sin(th * 8)
    rings_glow(img, 80, 194, 7 * p, c('7fd0ff'), n=4, step=3, strength=0.3)
    ball(img, 80, 194, 7 * p, ramp('3a8ae8', '8ad0ff', 'e8f8ff', 'ffffff'))

SCENES = [(4, 8, s_earth), (8, 12, s_moon), (12, 16, s_mars), (16, 20, s_jup), (20, 26, s_pluto), (26, 29, s_sum)]
SFX = [(4.5, 'tick', 0.8), (5.5, 'tick', 0.8), (8.0, 'whoosh', 0.8), (8.08, 'rise', 0.6), (12.0, 'whoosh', 0.7), (16.0, 'zap', 0.6),
       (20.0, 'whoosh', 0.8), (20.4, 'rise', 0.8), (25.45, 'tick', 0.8), (26.0, 'ding', 0.8)]

SRC_EN = ['NASA fact sheets: surface gravity Earth 9.81, Moon 1.62, Mars 3.71, Pluto 0.62 m/s^2; Jupiter 24.79 (classic 1-bar value; NSSDC now lists 23.1 at the equator to 27.0 at the poles)',
          'Same take-off speed (from a 0.5 m Earth jump): height = 0.5 m x 9.81 / g, air time = 2 v0 / g',
          'NASA: Jupiter is a gas giant with no solid surface']
SRC_KO = ['NASA 행성 자료: 표면 중력 지구 9.81, 달 1.62, 화성 3.71, 명왕성 0.62 m/s², 목성 24.79(1기압 구름층 대표값, NSSDC 최신: 적도 23.1~극 27.0)',
          '같은 속도로 뛰었을 때(지구 50cm 점프 기준): 높이 = 0.5m × 9.81 ÷ g, 공중 시간 = 2v₀ ÷ g',
          'NASA: 목성은 단단한 땅이 없는 가스 행성']
META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'title': f'What if you jumped on Pluto? {HT["pluto"] * FT:.0f} ft high', 'series': 'What If', 'ep': 5,
        'hook': f'The same jump that lifts you {HT["earth"] * FT:.1f} ft on Earth would send you {HT["pluto"] * FT:.0f} ft up on Pluto and keep you in the air for {AIR["pluto"]:.0f} seconds.',
        'body': [f'Moon: {HT["moon"] * FT:.1f} ft, {AIR["moon"]:.1f} s in the air. Mars: {HT["mars"] * FT:.1f} ft.',
                 f'Jupiter: only {HT["jupiter"] * FT * 12:.0f} inches, and it has no surface to land on.',
                 f'Pluto wins: {HT["pluto"] * FT:.0f} ft and {AIR["pluto"]:.0f} seconds of hang time.',
                 'Assumes the same take-off speed everywhere. Simplified visuals; all art and music are made with code.'],
        'next': 'What If #6: What if you had a teaspoon of neutron star?', 'bonus': 'On the Moon, Apollo astronauts often hopped instead of walking.',
        'question': 'Which world would you jump on first?', 'extra_tags': ['jump on other planets', 'gravity', 'pluto'], 'sources': SRC_EN},
 'ko': {'channel': 'whatif_ko', 'title': f'명왕성에서 점프하면? {HT["pluto"]:.1f}m 높이', 'series': '만약에', 'ep': 5,
        'hook': f'지구에서 50cm 뛰는 힘이면 명왕성에선 {HT["pluto"]:.1f}m까지 올라가 {AIR["pluto"]:.0f}초 동안 떠 있어요.',
        'body': [f'달: {HT["moon"]:.1f}m, 공중 {AIR["moon"]:.1f}초. 화성: {HT["mars"]:.1f}m.',
                 f'목성: 겨우 {HT["jupiter"] * 100:.0f}cm, 게다가 설 땅이 없어요.',
                 f'1등은 명왕성: {HT["pluto"]:.1f}m, 공중 {AIR["pluto"]:.0f}초.',
                 '어디서나 같은 속도로 뛴다고 가정했어요. 그림과 음악은 모두 코드로 만들었습니다.'],
        'next': '만약에 #6 중성자별을 한 스푼 뜨면?', 'bonus': '아폴로 우주인들은 달에서 걷기보다 깡충깡충 뛰어다니곤 했어요.',
        'question': '어느 행성에서 제일 먼저 뛰어 보고 싶나요?', 'extra_tags': ['행성점프', '중력'], 'sources': SRC_KO},
}
