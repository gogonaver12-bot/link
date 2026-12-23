"""만약에 #9 — 얼음이 다 녹으면? / What if all the ice melted?"""
import math, numpy as np
from whatif_core import *
from wk_lib import *

N = 9
SLE = {'antarctica': 57.9, 'greenland': 7.42, 'glaciers': 0.32}   # sea-level equivalent, m (BedMachine Antarctica 2020, BedMachine Greenland 2017, Farinotti 2019)
TOTAL_M = sum(SLE.values())                                      # 65.6 m
TOTAL_FT = TOTAL_M * 3.28084                                     # 215 ft
FLOOR_M = 3.0
FLOORS = TOTAL_M / FLOOR_M                                       # ~22 floors
ANT_SHARE = SLE['antarctica'] / TOTAL_M                          # ~88%
RHO_ICE, RHO_SEA = 0.917, 1.025
SUBMERGED = RHO_ICE / RHO_SEA                                    # floating ice sits ~89% under water
FT = 3.28084
FACTS = {'total_m': TOTAL_M, 'total_ft': TOTAL_FT, 'floors': FLOORS, 'antarctica_share': ANT_SHARE, 'submerged_fraction': SUBMERGED}
CHECKS = [f'Sea-level equivalent: Antarctica 57.9 m + Greenland 7.42 m + glaciers 0.32 m = {TOTAL_M:.1f} m = {TOTAL_FT:.0f} ft (NSIDC: >65 m; USGS older estimate ~70 m)',
          f'{TOTAL_M:.1f} m / 3 m per floor = {FLOORS:.0f} floors',
          f'Antarctica share = 57.9 / {TOTAL_M:.1f} = {ANT_SHARE * 100:.0f}%',
          f'Floating ice: density 0.917 / seawater 1.025 = {SUBMERGED:.2f} submerged; it already displaces its own weight, so melting sea ice barely changes sea level (Archimedes)',
          'National Geographic: melting all the ice would take more than 5,000 years at current rates']

H_EN = f'{TOTAL_FT:.0f} ft ({TOTAL_M:.0f} m)'
TX = {
 'en': dict(h1='What if all the', h2='ice melted?', b1='Seas would rise about', b2=H_EN, next='At light speed?',
            s1a='Melt it all', s1b='Antarctica + Greenland + glaciers', s1c='all flow into the ocean', s1d='Ice left: {p}%',
            s2b=f'A {FLOORS:.0f}-story building: gone', s2c='Coastal cities would flood', s2d=f'Estimates: {TOTAL_FT:.0f}-230 ft (66-70 m)', s2e='sea level today', s2f='22 floors',
            s3a='Where from?', s3b=f'Antarctica: ~{ANT_SHARE * 100:.0f}% of the rise', s3c=f'Total: about {TOTAL_FT:.0f} ft', s3l={'antarctica': 'Antarctica', 'greenland': 'Greenland', 'glaciers': 'Glaciers'},
            s4a='Sea ice: ~0', s4b='Floating ice already displaces', s4c='its own weight in water', s4d='Full melt: thousands of years', s4e='level'),
 'ko': dict(h1='지구의 얼음이', h2='다 녹으면?', b1='바닷물이 약', b2=f'{TOTAL_M:.0f}m 높아져요', next='빛의 속도로?',
            s1a='다 녹이면', s1b='남극 + 그린란드 + 산악 빙하', s1c='전부 바다로 흘러가요', s1d='남은 얼음: {p}%',
            s2b=f'{FLOORS:.0f}층 건물이 잠겨요', s2c='해안 도시는 물에 잠겨요', s2d='추정치 66~70m', s2e='지금 해수면', s2f='22층',
            s3a='어디서 올까?', s3b=f'남극이 약 {ANT_SHARE * 100:.0f}%', s3c=f'합계 약 {TOTAL_M:.0f}m', s3l={'antarctica': '남극', 'greenland': '그린란드', 'glaciers': '산악 빙하'},
            s4a='바다 얼음: 0', s4b='물에 뜬 얼음은 이미', s4c='자기 무게만큼 물을 밀어내요', s4d='다 녹는 데는 수천 년', s4e='수위'),
}

CAP = ramp('9ab4d0', 'd0e4f4', 'f4faff')
def melting_globe(img, cx, cy, R, rot, melt, t):
    """Globe plus stylised ice caps (Antarctica at the bottom, Arctic + Greenland at the top) that shrink as they melt."""
    globe(img, cx, cy, R, rot, clouds=False, t=t)
    disc_m = ellipse_mask(cx, cy, R - 1.5, R - 1.5)
    k = 1 - melt
    caps = []
    if k > 0.02:
        caps.append(ellipse_mask(cx, cy + R * 0.98, R * 0.78 * k ** 0.6, R * 0.30 * k ** 0.8 + 1))      # Antarctica
        gx = cx - R * 0.30 + math.sin(math.radians(rot + 40)) * R * 0.2
        caps.append(ellipse_mask(gx, cy - R * 0.80, R * 0.16 * k ** 0.7 + 0.5, R * 0.12 * k ** 0.7 + 0.5))   # Greenland
        caps.append(ellipse_mask(cx, cy - R * 1.0, R * 0.55 * k ** 0.6, R * 0.12 * k + 0.5))              # Arctic sea ice
    for m in caps:
        m = m & disc_m
        if not m.any(): continue
        ys, xs = np.nonzero(m)
        lit = (-(xs - cx) * 0.6 - (ys - cy) * 0.5) / R
        kk = np.clip(((lit + 1) * 1.5).astype(int), 0, 2)
        img[ys, xs] = CAP[kk]
        e = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
        img[e] = c('7ac8ff')

BLDS = [(4, 16, 22), (22, 14, 50), (38, 18, 80), (58, 22, 106), (82, 14, 36), (98, 18, 150), (118, 20, 64), (140, 16, 128), (158, 18, 44)]
def city_side(img, t, level_px, gy=244, mark=False):
    vgrad(img, 0, gy, c('3a78d8'), c('b8dcf8'), steps=6)
    clouds(img, t, ((20, 60, 0.9), (120, 92, 0.7)), speed=5)
    for i, (x, w, h) in enumerate(BLDS):
        top = gy - h
        tone = [c('6a7a98'), c('8a96b0'), c('5a6a88')][i % 3]
        if mark and i == 3: tone = c('c89a5a')
        rect(img, x, top, x + w, gy, tone)
        rect(img, x + w - 3, top, x + w, gy, tone * 0.75)
        for yy in range(int(top) + 3, gy - 2, 5):
            for xx in range(x + 2, x + w - 3, 4):
                lit = ((xx * 7 + yy * 3 + int(t * 2)) % 11) < 3
                rect(img, xx, yy, xx + 2, yy + 2, c('ffe08a') if lit else c('2a3450'))
        if i in (5, 7): rect(img, x + w // 2, top - 8, x + w // 2 + 1, top, c('c8c8d8'))
        outline(img, poly_mask([(x, top), (x + w, top), (x + w, gy), (x, gy)]), c('ffd85a') if (mark and i == 3) else c('1a2030'))
    rect(img, 0, gy, W, H, c('3a4a3a'))
    wl = gy - level_px
    for x in range(W):
        y = int(wl + 1.6 * math.sin(x * 0.35 + t * 6))
        if y < H:
            img[y:, x] = img[y:, x] * 0.42 + c('1a5aa8') * 0.58
            put(img, x, y, c('cfeaff'))
            if x % 7 < 3: put(img, x, y + 3, c('6aa8e8'))
    return wl

def hook_art(ctx):
    img, th = ctx.img, ctx.th
    k = ((th + 1.2) % 5.2) / 5.2
    lvl = 10 + 60 * ease(k)
    wl = city_side(img, ctx.t, lvl)
    for j in range(7):                              # gulls flying across
        bx = (j * 31 + th * 40) % (W + 20) - 10; by = 96 + (j * 17) % 50 + math.sin(th * 4 + j) * 3
        flap = 1 if math.sin(th * 18 + j) > 0 else -1
        put(img, bx, by, c('ffffff')); put(img, bx - 1, by - flap, c('ffffff')); put(img, bx + 1, by - flap, c('ffffff'))
        put(img, bx - 2, by - flap, c('e0e8f0')); put(img, bx + 2, by - flap, c('e0e8f0'))
    r = np.random.default_rng(int(th * 30) % 997)
    for j in range(40):                              # sun glints on the water
        put(img, r.random() * W, wl + 2 + r.random() * 40, c('ffffff'))
    # melting iceberg drifting in
    bx = 150 - 30 * k
    berg = poly_mask([(bx - 14, wl), (bx - 8, wl - 16 * (1 - 0.6 * k)), (bx + 4, wl - 20 * (1 - 0.6 * k)), (bx + 14, wl)])
    img[berg] = c('e8f6ff'); outline(img, berg, c('5a8ac0'))
    for j in range(4):
        dy = (th * 24 + j * 7) % 14
        put(img, bx - 6 + j * 4, wl - 6 + dy * 0.4, c('7ac8ff'))

def cta_art(ctx):
    img, th = ctx.img, ctx.th
    img[:] = c('02020a')
    r = np.random.default_rng(11)
    for k in range(160):
        a = r.random() * 6.28; d0 = r.random()
        d = ((d0 + th * 0.6) % 1.0) ** 2 * 200
        ln = 2 + d * 0.15
        x0, y0 = 90 + d * math.cos(a), 200 + d * math.sin(a)
        line(img, x0, y0, x0 + ln * math.cos(a), y0 + ln * math.sin(a), c('ffffff') if k % 3 else c('8ab4ff'))
    rings_glow(img, 90, 200, 6, c('fff4c0'), n=4, step=3, strength=0.4)
    ball(img, 90, 200, 5, ramp('ffe080', 'fff4c0', 'ffffff'))

def s1(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t, 0.6)
    melt = ease((u - 0.5) / 5.0)
    melting_globe(img, 90, 186, 62 * (1 + 0.02 * ctx.kp), -40 + ctx.t * 12, melt, ctx.t)
    r = np.random.default_rng(4)
    for k in range(30):                          # meltwater drips off the caps
        side = 1 if k % 2 else -1
        x = 90 + (r.random() - 0.5) * 70
        ph = (ctx.t * 0.8 + r.random()) % 1.0
        y = 186 - side * (60 - 30 * ph)
        if 0.05 < melt < 0.98: put(img, x, y, c('7ac8ff'))
    ctx.text(ctx.TX['s1a'], 40, GOLD, 2)
    ctx.text(ctx.tx('s1d', p=int(round(100 * (1 - melt)))), 84, WHITE)
    lv = TOTAL_M * melt
    ctx.text((f'+{lv * FT:.0f} ft' if ctx.L == 'en' else f'+{lv:.0f}m'), 104, CYAN, 2)
    if u > 1.5: ctx.text(ctx.TX['s1b'], 376)
    if u > 2.5: ctx.text(ctx.TX['s1c'], 396, CYAN)

PXM = 1.6
def s2(ctx):
    img, u = ctx.img, ctx.u
    lv = TOTAL_M * ease((u - 0.3) / 4.5)
    wl = city_side(img, ctx.t, lv * PXM, mark=True)
    if u > 4.8: label(ctx, ctx.TX['s2f'], 69, 244 - 106 - 14, (255, 200, 120))
    dline(img, 0, 244, W, 244, c('ffd85a'), 3, 3)
    ctx.text(ctx.TX['s2e'], LY(244) - 18, GOLD, center=False, x=6)
    # ruler on the right edge
    rect(img, 172, 244 - TOTAL_M * PXM - 6, 173, 245, c('ffffff'))
    step = 10
    for m in range(0, 71, step):
        y = 244 - m * PXM
        rect(img, 168, y, 173, y + 1, c('ffffff'))
    ctx.text((f'+{lv * FT:.0f} ft' if ctx.L == 'en' else f'+{lv:.0f}m'), 40, WHITE if lv < TOTAL_M - 0.5 else RED, 2)
    if u > 4.8: ctx.text(ctx.TX['s2b'], 84, GOLD)
    ctx.text(ctx.TX['s2c'], 376)
    if u > 2.0: ctx.text(ctx.TX['s2d'], 396, CYAN)

def s3(ctx):
    img, u = ctx.img, ctx.u
    vgrad(img, 0, H, c('08142e'), c('1a3a5a'))
    r = np.random.default_rng(5)
    for k in range(110):                         # drifting snow
        x = (r.random() * W + math.sin(ctx.t * 1.5 + k) * 6) % W; y = (r.random() * H + ctx.t * (14 + 16 * r.random())) % H
        put(img, x, y, c('c8e0ff') if k % 2 else c('6a8ab0'))
    L = ctx.TX['s3l']
    def hs(m): return f'{m * FT:.0f} ft' if ctx.L == 'en' and m >= 1 else (f'{m * FT * 12:.0f} in' if ctx.L == 'en' else f'{m:.1f}m')
    items = [(f"{L['antarctica']} {hs(SLE['antarctica'])}", SLE['antarctica'], (232, 244, 255)),
             (f"{L['greenland']} {hs(SLE['greenland'])}", SLE['greenland'], (127, 200, 255)),
             (f"{L['glaciers']} {hs(SLE['glaciers'])}", SLE['glaciers'], (90, 150, 220))]
    bars(ctx, items, top=124, gap=46, step=1.0)
    # little ice sheet icon next to the top bar
    ctx.text(ctx.TX['s3a'], 40, GOLD, 2)
    if u > 2.2: ctx.text(ctx.TX['s3b'], 376)
    if u > 2.2: ctx.text(ctx.TX['s3c'], 396, CYAN)

def s4(ctx):
    img, u = ctx.img, ctx.u
    vgrad(img, 0, H, c('10182e'), c('2a3450'))
    gx0, gx1, gy0, gy1 = 52, 128, 124, 248
    lvl = 162                                    # water level stays put while the ice melts
    rect(img, gx0 + 2, lvl, gx1 - 2, gy1 - 2, c('2a7ac8'))
    for x in range(gx0 + 2, gx1 - 2):
        put(img, x, lvl + round(0.6 * math.sin(x * 0.5 + ctx.t * 3)), c('9ad8ff'))
    melt = 0.92 * ease((u - 0.3) / 6.6)
    s = 32 * (1 - melt) ** 0.5
    if s > 0.8:
        sub = s * SUBMERGED
        top = lvl - (s - sub)
        bob = math.sin(ctx.t * 2.5) * 0.8
        cube = poly_mask([(90 - s / 2, top + bob), (90 + s / 2, top + bob), (90 + s / 2, top + s + bob), (90 - s / 2, top + s + bob)])
        above = cube & (YY < lvl); below = cube & (YY >= lvl)
        img[above] = c('eef8ff'); img[below] = c('9ad0f0')
        outline(img, cube, c('3a6a9a'))
        hi = poly_mask([(90 - s / 2 + 2, top + bob + 2), (90 - s / 2 + 5, top + bob + 2), (90 - s / 2 + 5, top + bob + 4), (90 - s / 2 + 2, top + bob + 4)])
        img[hi & cube] = c('ffffff')
    r = np.random.default_rng(8)
    for k in range(34):
        ph = (ctx.t * 0.9 + r.random()) % 1.0
        put(img, gx0 + 6 + r.random() * (gx1 - gx0 - 12), gy1 - 4 - ph * (gy1 - lvl - 6), c('cfeaff'))
    # glass
    glass = poly_mask([(gx0, gy0), (gx1, gy0), (gx1, gy1), (gx0, gy1)])
    inner = poly_mask([(gx0 + 2, gy0), (gx1 - 2, gy0), (gx1 - 2, gy1 - 2), (gx0 + 2, gy1 - 2)])
    wall = glass & ~inner
    img[wall] = img[wall] * 0.4 + c('d8ecff') * 0.6
    rect(img, gx0 + 4, gy0 + 6, gx0 + 6, gy1 - 10, c('d8ecff') * 0.5 + img[gy0 + 8, gx0 + 5] * 0.5)
    outline(img, glass, c('0a1020'))
    for j in range(3):                               # condensation drops sliding down the glass
        dy = (ctx.t * (14 + j * 5) + j * 40) % (gy1 - gy0 - 10)
        blk(img, gx1 - 1 if j % 2 else gx0, gy0 + 4 + dy, 2, c('cfeaff'))
    dline(img, gx0 - 22, lvl, gx0 - 3, lvl, c('ffd85a'), 2, 2)
    dline(img, gx1 + 3, lvl, gx1 + 22, lvl, c('ffd85a'), 2, 2)
    label(ctx, ctx.TX['s4e'], gx0 - 26, lvl - 13, GOLD)
    ctx.text(ctx.TX['s4a'], 40, GOLD, 2)
    if u > 1.5: ctx.text(ctx.TX['s4b'], 376); ctx.text(ctx.TX['s4c'], 396, CYAN)
    if u > 3.5: ctx.text(ctx.TX['s4d'], 416, (150, 150, 190))

SCENES = [(4, 10, s1), (10, 16, s2), (16, 22, s3), (22, 29, s4)]
SFX = [(4.0, 'splash', 0.8), (4.5, 'rise', 0.7), (10.0, 'splash', 1.0), (14.8, 'ding', 0.7), (16.0, 'whoosh', 0.7), (16.5, 'beep', 0.6), (17.0, 'beep', 0.6), (17.5, 'beep', 0.6),
       (22.0, 'tick', 0.7), (24.0, 'ding', 0.6)]

SRC_EN = ['NSIDC Ice Sheet Quick Facts: Greenland ice sheet ~7.4 m (24 ft), Antarctic ice sheet ~58 m (190 ft) of sea level; Farinotti et al. 2019 (Nature Geoscience): glaciers ~0.32 m',
          'USGS: melting all glaciers and ice caps would raise sea level ~70 m (230 ft); National Geographic: ~216 ft, taking 5,000+ years',
          'Archimedes: floating ice (0.917 g/cm3 in 1.025 g/cm3 seawater) already displaces its own weight, so melting sea ice barely changes sea level']
SRC_KO = ['NSIDC: 그린란드 빙상 약 7.4m, 남극 빙상 약 58m 해수면 상승분, Farinotti 외 2019(Nature Geoscience): 산악 빙하 0.32m',
          'USGS: 모든 빙하·만년설이 녹으면 해수면 약 70m 상승, 내셔널지오그래픽: 약 66m, 5천 년 이상 걸림',
          '아르키메데스 원리: 물에 뜬 얼음(0.917 g/cm³, 바닷물 1.025)은 이미 자기 무게만큼 물을 밀어내 녹아도 수위가 거의 그대로']
META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'title': f'What if all the ice melted? Seas rise {TOTAL_FT:.0f} ft', 'series': 'What If', 'ep': 9,
        'hook': f'If all the ice on land melted, sea level would rise about {TOTAL_FT:.0f} feet ({TOTAL_M:.0f} m), enough to swallow a {FLOORS:.0f}-story building.',
        'body': [f'Antarctica alone holds about {SLE["antarctica"]:.0f} m of sea level, Greenland about {SLE["greenland"]:.1f} m, mountain glaciers about 0.3 m.',
                 f'Coastal cities around the world would flood. Estimates range from about {TOTAL_FT:.0f} to 230 ft (66-70 m).',
                 'Floating sea ice barely matters: it already displaces its own weight in water. A full melt would take thousands of years.',
                 'Simplified visuals for education. All art and music are made with code.'],
        'next': 'What If #10: What if you traveled at light speed?', 'bonus': 'At its thickest, Antarctica\'s ice is nearly 3 miles (4.9 km) deep.',
        'question': f'Is your town above {TOTAL_FT:.0f} ft?', 'extra_tags': ['all ice melted', 'sea level rise', 'antarctica'], 'sources': SRC_EN},
 'ko': {'channel': 'whatif_ko', 'title': f'얼음이 다 녹으면? 바다가 {TOTAL_M:.0f}m 상승', 'series': '만약에', 'ep': 9,
        'hook': f'땅 위의 얼음이 전부 녹으면 해수면이 약 {TOTAL_M:.0f}m 올라가요. {FLOORS:.0f}층 건물이 잠기는 높이예요.',
        'body': [f'남극 얼음만 약 {SLE["antarctica"]:.0f}m, 그린란드 약 {SLE["greenland"]:.1f}m, 산악 빙하 약 0.3m.',
                 '전 세계 해안 도시가 물에 잠겨요. 추정치는 약 66~70m예요.',
                 '물에 뜬 바다 얼음은 이미 자기 무게만큼 물을 밀어내서 거의 영향이 없어요. 다 녹는 데는 수천 년이 걸려요.',
                 '이해를 돕기 위해 단순화한 그림입니다. 그림과 음악은 모두 코드로 만들었습니다.'],
        'next': '만약에 #10 빛의 속도로 여행하면?', 'bonus': '남극 얼음은 가장 두꺼운 곳이 약 4.9km나 돼요.',
        'question': '우리 동네는 해발 몇 m일까요?', 'extra_tags': ['얼음이다녹으면', '해수면상승'], 'sources': SRC_KO},
}
