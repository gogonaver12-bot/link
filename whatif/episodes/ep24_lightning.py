"""만약에 #24 — 번개를 병에 담으면? / What if you could bottle lightning?"""
import math, numpy as np
from whatif_core import *
from kit2430 import *

N = 24
# ---- 숫자(모두 계산) ----
T_AIR_F = 50000.0                              # NWS: 번개가 지나는 공기 약 50,000°F
T_AIR_C = (T_AIR_F - 32) * 5 / 9               # 27,760°C
SUN_K = 5772.0                                 # 태양 유효 표면 온도(IAU 2015 기준값)
SUN_C = SUN_K - 273.15; SUN_F = SUN_C * 9 / 5 + 32
HOTTER = T_AIR_F / SUN_F                       # °F 기준 약 5.0배 (켈빈 기준 4.9배)
E_J = 1.0e9                                    # 번개 한 번 약 10억 J (보통 1~5 GJ로 추정)
BULB_W = 100.0
BULB_DAYS = E_J / BULB_W / 86400               # 115.7일
GAS_J_PER_L = 34.2e6                           # 휘발유 에너지 밀도 약 34.2 MJ/L
GAS_L = E_J / GAS_J_PER_L                      # 29.2 L
GAS_GAL = GAS_L / 3.785411784                  # 7.7 US gal
# 미국 에너지부(AFDC) 휘발유/E10 112,114~124,340 Btu/gal(저위~고위발열량) -> 1e9 J 는 7.6~8.5 gal. 화면엔 '약 8 gal / 약 30L'로 반올림
GAL_RANGE = (E_J / (124340 * 1055.056), E_J / (112114 * 1055.056))
GAS_GAL_R = 8; GAS_L_R = 30
FLASH_PER_S = 44                               # NASA 위성(OTD/LIS): 지구 전체 약 44회/초
FLASH_PER_DAY = FLASH_PER_S * 86400            # 약 380만 번/일
FACTS = {'air_temp_F': T_AIR_F, 'air_temp_C': T_AIR_C, 'sun_surface_F': SUN_F, 'hotter_x': HOTTER,
         'bolt_energy_J': E_J, 'bulb_100W_days': BULB_DAYS, 'gasoline_L': GAS_L, 'gasoline_gal': GAS_GAL,
         'flashes_per_s': FLASH_PER_S, 'flashes_per_day': FLASH_PER_DAY}
CHECKS = [f'50,000 F = (50000-32)*5/9 = {T_AIR_C:,.0f} C',
          f'Sun surface 5,772 K = {SUN_C:,.0f} C = {SUN_F:,.0f} F; 50,000/{SUN_F:,.0f} = {HOTTER:.2f} -> about 5x',
          f'1e9 J / 100 W = 1e7 s = {BULB_DAYS:.1f} days (NWS: more than 3 months)',
          f'1e9 J / 34.2 MJ per liter = {GAS_L:.1f} L = {GAS_GAL:.2f} US gallons; DOE AFDC 112,114-124,340 Btu/gal -> {GAL_RANGE[0]:.1f}-{GAL_RANGE[1]:.1f} gal, shown as about 8 gal / about 30 L',
          f'44 flashes/s * 86,400 s = {FLASH_PER_DAY:,} per day']

TX = {
 'en': dict(h1='What if we could', h2='bottle a bolt?', b1='One bolt could light a 100 W bulb', b2=f'for about {BULB_DAYS:.0f} days', next='Moon 2x closer?',
            s1a='50,000°F', s1b="5x hotter than the Sun's surface", s1c=f'(Sun: about {SUN_F:,.0f}°F)', s1l='BOLT', s1r='SUN',
            s2a='1 billion joules', s2b='A 100 W bulb stays on for', s2c='{d} days',
            s3a=f'{GAS_GAL_R} gal of gas', s3b='That much energy fits in', s3c=f'about {GAS_GAL_R} gallons of gasoline', s3l='GAS',
            s4a='44 flashes/sec', s4b='Earth gets about 44 every second', s4c='Too fast and random to catch', s4d='{n} so far'),
 'ko': dict(h1='번개를 병에', h2='담으면?', b1='번개 한 번이면 100W 전구를', b2=f'약 {BULB_DAYS:.0f}일 켤 수 있어요', next='달이 가까우면?',
            s1a=f'{T_AIR_C / 100:.0f}00°C'.replace('27800', '27,800'), s1b='태양 표면보다 약 5배 뜨거워요', s1c=f'(태양 표면 약 {round(SUN_C, -2):,.0f}°C)', s1l='번개', s1r='태양',
            s2a='에너지 10억 J', s2b='100W 전구를 켜면', s2c='{d}일',
            s3a=f'휘발유 약 {GAS_L_R}L', s3b='번개 한 번 에너지 =', s3c=f'휘발유 약 {GAS_L_R}L 정도예요', s3l='휘발유',
            s4a='1초에 44번', s4b='지구엔 1초에 약 44번 번개', s4c='너무 빠르고 제멋대로라 못 담아요', s4d='지금까지 {n}번'),
}
TX['ko']['s1a'] = f'{round(T_AIR_C, -2):,.0f}°C'

STORM = smooth_cols([c('080a1a'), c('141a34'), c('283256')], 14)
GLASS = c('bfe6ff')

def storm_bg(img, t, lit=0.0):
    vgrad(img, STORM, 0, 236)
    if lit > 0: img[:236] = img[:236] * (1 - lit) + c('8a90c8') * lit
    r = np.random.default_rng(5)
    for i in range(70):  # 빗줄기(움직임)
        x = (r.random() * W + t * 40) % W; y = (r.random() * 236 + t * 260) % 236
        line(img, x, y, x - 1, y + 4, c('3a4a78') if i % 3 else c('5a6a9a'))

def hills(img, t, lit=0.0):
    for x in range(W):
        hy = 232 + 5 * math.sin(x * 0.045 + 1) + 2 * math.sin(x * 0.19)
        rect(img, x, hy, x + 1, H, mix(c('0e1a14'), c('2a4a30'), lit))
        rect(img, x, hy, x + 1, hy + 1, mix(c('1e3424'), c('5a8a4a'), lit))
        if x % 4 == 1: put(img, x, hy - 1 - (x * 7 % 3 == 0) * (1 + int(math.sin(t * 4 + x) > 0.4)), mix(c('1e3424'), c('5a8a4a'), lit))

def jar(img, cx, top, bot, hw, t, charge=1.0, seed=0, rod=True):
    """유리병 + 금속 뚜껑 + 피뢰침, 안에는 번쩍이는 플라즈마."""
    m = np.zeros((H, W), bool)
    body = ell_mask(cx, bot - 6, hw, 7) | ((XX >= cx - hw) & (XX <= cx + hw) & (YY >= top + 8) & (YY <= bot - 6))
    neck = (XX >= cx - hw * 0.7) & (XX <= cx + hw * 0.7) & (YY >= top) & (YY <= top + 10)
    shoulder = ell_mask(cx, top + 10, hw, 5)
    m = body | neck | shoulder
    inside = m.copy()
    # 유리 속(뒤 배경을 푸르게 물들임)
    img[inside] = img[inside] * 0.55 + c('1c3a5a') * 0.45
    if charge > 0:
        cy = (top + bot) / 2 + 4
        tmp = img.copy()
        glow_disc(tmp, cx, cy, hw * 1.1 * (0.85 + 0.15 * math.sin(t * 20)), c('7a9aff'), 0.45 * charge)
        k = (math.floor(t * 12) + seed) % 100000
        for j in range(3):
            a0 = (k * 1.7 + j * 2.1) % 6.28
            x1 = cx + math.cos(a0) * (hw - 4); y1 = cy + math.sin(a0) * (bot - top) * 0.35
            bolt(tmp, cx, top + 12, x1, min(bot - 6, y1 + 6), k * 5 + j, a=charge, branches=1, rough=2.5)
        ellipse(tmp, cx, cy, 3, 3, c('ffffff'))
        img[inside] = tmp[inside]
    # 유리 반사·테두리
    edge_of(img, m, c('dff4ff'))
    outline_out(img, m, OUT)
    for y in range(int(top + 14), int(bot - 8)):
        put(img, cx - hw + 3, y, c('ffffff') if (y // 3) % 3 else GLASS)
        if y % 2 == 0: put(img, cx - hw + 5, y, GLASS)
    for y in range(int(top + 18), int(top + 30)): put(img, cx + hw - 3, y, GLASS)
    # 뚜껑
    rect(img, cx - hw * 0.78, top - 6, cx + hw * 0.78 + 1, top + 1, c('8a929e'))
    rect(img, cx - hw * 0.78, top - 6, cx + hw * 0.78 + 1, top - 4, c('c8d0da'))
    rect(img, cx - hw * 0.78, top, cx + hw * 0.78 + 1, top + 1, c('4a525e'))
    for x in range(int(cx - hw * 0.78), int(cx + hw * 0.78) + 1, 3): put(img, x, top - 2, c('5a626e'))
    lm = (XX >= cx - hw * 0.78 - 1) & (XX <= cx + hw * 0.78 + 1) & (YY >= top - 7) & (YY <= top + 1)
    outline_out(img, lm, OUT)
    if rod:
        rect(img, cx - 1, top - 30, cx + 1, top - 6, c('c8a040')); rect(img, cx - 1, top - 30, cx, top - 6, c('ffe080'))
        ellipse(img, cx, top - 31, 2, 2, c('ffd040'), outline=OUT)
    return m

def hook_art(ctx):
    img, th = ctx.img, ctx.th
    fl = max(0.0, math.cos(th * math.pi) ** 16)  # 2초마다 번쩍(반복 이음새 맞춤)
    storm_bg(img, th, fl * 0.25)
    cloud(img, 44, 12, 80, th, seed=3, flash=fl); cloud(img, 140, 10, 90, th, seed=4, flash=fl * 0.6)
    hills(img, th, fl * 0.3)
    jar(img, 90, 136, 228, 26, th, 1.0, seed=0)
    rect(img, 58, 226, 123, 232, c('5a3a22')); rect(img, 58, 226, 123, 227, c('8a5a32')); outline_out(img, (XX >= 58) & (XX < 123) & (YY >= 226) & (YY < 232), OUT)
    if fl > 0.3: bolt(img, 128, 18, 90, 104, int(th * 2 + 50) % 7 + 30, a=fl, branches=2)

def cta_art(ctx):
    img, th = ctx.img, ctx.th
    stars(img, th, 90, seed=8)
    globe(img, 70, 210, 44 * (1 + 0.03 * ctx.kp), 40 + th * 30, t=th)
    moon(img, 138 + 4 * math.sin(th), 150, 22, seed=3)

def s1(ctx):
    img, u = ctx.img, ctx.u
    hit = 0.5
    fl = max(0.0, 1 - abs(u - hit) / 0.35) if u < 1.2 else 0.0
    storm_bg(img, ctx.t, fl * 0.5)
    cloud(img, 60, 12, 100, ctx.t, seed=3, flash=fl); cloud(img, 152, 10, 80, ctx.t, seed=6, flash=fl * 0.5)
    hills(img, ctx.t, fl * 0.5)
    ch = ease((u - hit) / 0.4)
    jar(img, 66, 150, 226, 22, ctx.t, ch, seed=3)
    rect(img, 38, 224, 95, 230, c('5a3a22')); rect(img, 38, 224, 95, 225, c('8a5a32'))
    if hit - 0.15 < u < hit + 0.5:
        bolt(img, 78, 18, 66, 118, 21, a=1.0, branches=3)
    # 온도계 + 태양 비교
    tf = ease((u - 1.0) / 2.6)
    thermo(img, 136, 104, 100, tf)
    lv = 104 + 100 - 96 * (1 / HOTTER)
    for x in range(128, 150, 2): put(img, x, lv, c('ffd040'))
    sun(img, 160, lv, 8, ctx.t)
    if u > 0.8:
        v = T_AIR_F * tf if ctx.L == 'en' else T_AIR_C * tf
        unit = '°F' if ctx.L == 'en' else '°C'
        ctx.text(f'{round(v, -2):,.0f}{unit}', 40, ORANGE, 2)
        ctx.text(ctx.TX['s1l'], 104 * 1.5 - 20, ORANGE, center=False, x=136 * 1.5 - 4 * len(ctx.TX['s1l']) * (1 if ctx.L == 'en' else 2))
        ctx.text(ctx.TX['s1r'], (lv + 10) * 1.5, GOLD, center=False, x=160 * 1.5 - 4 * len(ctx.TX['s1r']) * (1 if ctx.L == 'en' else 2))
    if u > 2.6:
        ctx.text(ctx.TX['s1b'], 384); ctx.text(ctx.TX['s1c'], 406, GOLD)

def bulb(img, cx, cy, on, t):
    if on > 0:
        glow_disc(img, cx, cy, 34 + 2 * math.sin(t * 8), c('ffe68a'), 0.55 * on)
    ellipse(img, cx, cy, 13, 14, mix(c('5a6070'), c('fff2b0'), on), outline=OUT)
    ellipse(img, cx - 4, cy - 5, 3, 4, mix(c('9aa0b0'), c('ffffff'), on))
    poly(img, [(cx - 6, cy + 10), (cx + 6, cy + 10), (cx + 5, cy + 17), (cx - 5, cy + 17)], mix(c('5a6070'), c('fff2b0'), on))
    # 필라멘트
    for k in range(-3, 4):
        put(img, cx + k, cy + 2 + (k % 2), mix(c('3a3a40'), c('ff8a20'), on))
    line(img, cx - 3, cy + 2, cx - 2, cy + 11, c('6a6a70')); line(img, cx + 3, cy + 2, cx + 2, cy + 11, c('6a6a70'))
    for k in range(4):
        rect(img, cx - 6, cy + 17 + k * 2, cx + 7, cy + 18 + k * 2, c('b8bcc4') if k % 2 == 0 else c('7a7e88'))
    rect(img, cx - 3, cy + 25, cx + 4, cy + 27, c('3a3a40'))
    outline_out(img, (XX >= cx - 6) & (XX <= cx + 6) & (YY >= cy + 17) & (YY <= cy + 26), OUT)

def s2(ctx):
    img, u = ctx.img, ctx.u
    vgrad(img, [c('0a0818'), c('0e0c22'), c('12102c')], 0, H)
    stars(img, ctx.t, 40, seed=2)
    on = ease(u / 0.3)
    bulb(img, 120, 140, on * (0.9 + 0.1 * math.sin(ctx.t * 30)), ctx.t)
    jar(img, 46, 150, 226, 20, ctx.t, 1.0 - 0.6 * ease((u - 0.5) / 5), seed=8, rod=False)
    # 전선 + 흐르는 전기 점
    wire = [(46, 144), (46, 120), (90, 120), (90, 190), (120, 190), (120, 168)]
    for p, q in zip(wire, wire[1:]): line(img, p[0], p[1], q[0], q[1], c('c87a30'), 2)
    L = sum(math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(wire, wire[1:]))
    for k in range(8):
        s = (ctx.t * 60 + k * L / 8) % L
        for p, q in zip(wire, wire[1:]):
            sl = math.hypot(q[0] - p[0], q[1] - p[1])
            if s <= sl:
                f = s / sl; x, y = p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f
                rect(img, x - 1, y - 1, x + 2, y + 2, c('fff0a0')); break
            s -= sl
    # 달력 넘기기
    d = int(round(BULB_DAYS * ease((u - 0.4) / 4.6)))
    cx, cy = 128, 222
    rect(img, cx - 18, cy - 14, cx + 19, cy + 18, c('f4f0e8')); rect(img, cx - 18, cy - 14, cx + 19, cy - 6, c('d83a3a'))
    outline_out(img, (XX >= cx - 18) & (XX < cx + 19) & (YY >= cy - 14) & (YY < cy + 18), OUT)
    for k in (-10, 10): rect(img, cx + k, cy - 17, cx + k + 2, cy - 11, c('3a3a44'))
    flip = (ctx.t * 4) % 1
    if u < 5.0:
        fh = int(30 * (1 - flip)); rect(img, cx - 18, cy - 6, cx + 19, cy - 6 + max(1, 32 - fh), c('dcd6cc'))
        line(img, cx - 18, cy - 6 + 32 - fh, cx + 18, cy - 6 + 32 - fh, c('9a948a'))
    ctx.text(ctx.TX['s2a'], 40, GOLD, 2)
    ttext(ctx.lay, str(d), cy * 1.5 - 4, (200, 40, 40), center=False, x=cx * 1.5 - len(str(d)) * 8 + 1, scale=2, outline=(244, 240, 232))
    ctx.text(ctx.TX['s2b'], 384); ctx.text(ctx.tx('s2c', d=d), 404, GOLD)

def gas_can(img, cx, cy, lvl, t):
    body = [(cx - 20, cy - 22), (cx + 12, cy - 22), (cx + 20, cy - 14), (cx + 20, cy + 26), (cx - 20, cy + 26)]
    m = poly(img, body, c('c82a2a'))
    img[m & (XX < cx - 12)] = c('e84a3a'); img[m & (XX > cx + 14)] = c('8a1a1a')
    # 안쪽 창(연료 높이)
    wm = (XX >= cx - 6) & (XX <= cx + 6) & (YY >= cy - 12) & (YY <= cy + 20)
    img[wm] = c('2a1a1a')
    fy = cy + 20 - 32 * lvl
    fm = wm & (YY >= fy + np.sin(t * 6 + XX * 0.7) * 0.8)
    img[fm] = c('ffc838'); img[fm & (YY < fy + 2)] = c('fff0a0')
    edge_of(img, wm, OUT)
    rect(img, cx - 14, cy - 30, cx + 2, cy - 22, c('c82a2a')); rect(img, cx - 10, cy - 28, cx - 2, cy - 22, c('1a0a0a'))
    rect(img, cx + 10, cy - 30, cx + 16, cy - 22, c('d8d8d8'))
    outline_out(img, m | ((XX >= cx - 14) & (XX < cx + 2) & (YY >= cy - 30) & (YY < cy - 22)), OUT)

def s3(ctx):
    img, u = ctx.img, ctx.u
    vgrad(img, [c('101028'), c('14143a'), c('1a1a48')], 0, H)
    stars(img, ctx.t, 40, seed=12)
    rect(img, 0, 236, W, H, c('1a1a2a')); rect(img, 0, 236, W, 237, c('3a3a5a'))
    lvl = ease((u - 0.3) / 4.5)
    jar(img, 46, 156, 234, 20, ctx.t, 1.0 - 0.8 * lvl, seed=2, rod=False)
    gas_can(img, 128, 198, lvl, ctx.t)
    # 에너지 입자가 병 → 통으로 날아감
    r = np.random.default_rng(1)
    for k in range(26):
        ph = (ctx.t * 0.9 + r.random()) % 1
        x = 46 + (122 - 46) * ph; y = 170 - math.sin(ph * math.pi) * 50 + r.normal(0, 3)
        if lvl < 0.99: rect(img, x, y, x + 2, y + 2, c('ffe680') if k % 2 else c('9ab8ff'))
    ctx.text(ctx.TX['s3a'], 40, GOLD, 2)
    ctx.text(ctx.TX['s3l'], 228 * 1.5, WHITE, center=False, x=128 * 1.5 - len(ctx.TX['s3l']) * (4 if ctx.L == 'en' else 8))
    ctx.text(ctx.TX['s3b'], 384); ctx.text(ctx.TX['s3c'], 404, CYAN)

FL = None
def s4(ctx):
    global FL
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t)
    R = 62 * (1 + 0.02 * ctx.kp); cx, cy = W / 2, 176
    rot = 30 + ctx.t * 20
    globe(img, cx, cy, R, rot, t=ctx.t)
    # 번쩍(44회/초 → 한 프레임에 약 1.5개, 남은 빛 2프레임)
    fi = int(ctx.t * 30)
    for back in range(3):
        r = np.random.default_rng(fi - back + 1000)
        for _ in range(2):
            lat = r.normal(0, 22); lon = r.random() * 160 - 80
            if abs(lat) > 60: continue
            x = cx + R * math.cos(math.radians(lat)) * math.sin(math.radians(lon)); y = cy - R * math.sin(math.radians(lat))
            col = c('ffffff') if back == 0 else (c('c8d0ff') if back == 1 else c('7a88d0'))
            s = 3 - back
            if back == 0: glow_disc(img, x, y, 7, c('b8c8ff'), 0.5)
            for k in range(-s - 1, s + 2):
                put(img, x + k, y, col); put(img, x, y + k, col)
            if back == 0:
                rect(img, x - 1, y - 1, x + 2, y + 2, c('ffffff'))
                for d in (-2, 2): put(img, x + d, y + d, col); put(img, x + d, y - d, col)
    n = int(FLASH_PER_S * u)
    ctx.text(ctx.TX['s4a'], 40, GOLD, 2)
    ctx.text(ctx.tx('s4d', n=f'{n:,}'), 92, CYAN)
    ctx.text(ctx.TX['s4b'], 384); ctx.text(ctx.TX['s4c'], 404, ORANGE)

SCENES = [(4, 10, s1), (10, 16, s2), (16, 22, s3), (22, 29, s4)]
SFX = [(0.0, 'zap', 0.6), (2.0, 'zap', 0.4), (4.5, 'zap', 1.0), (4.5, 'boom', 0.9), (5.0, 'rumble', 0.6), (10.0, 'ding', 0.8), (16.0, 'whoosh', 0.7),
       (20.5, 'ding', 0.6), (22.0, 'zap', 0.6), (23.0, 'zap', 0.4), (24.0, 'zap', 0.5), (26.0, 'zap', 0.4)]

SRC_EN = ['NOAA National Weather Service: lightning heats the air to about 50,000°F, about 5x the Sun’s surface; an average flash could light a 100-watt bulb for more than 3 months',
          'National Geographic: a typical lightning discharge is about 1,000-5,000 MJ (1-5 billion J; we use the low end, 1 billion J); US DOE AFDC: gasoline holds about 112,000-124,000 Btu per gallon',
          'NASA OTD/LIS satellites (Christian et al. 2003): about 44 lightning flashes per second worldwide']
SRC_KO = ['미국 국립기상청(NWS): 번개가 지나는 공기는 약 50,000°F(약 27,800°C)로 태양 표면의 약 5배, 평균 번개 한 번으로 100W 전구를 3개월 넘게 켤 수 있음',
          '내셔널 지오그래픽: 번개 한 번 에너지는 보통 약 1,000~5,000 MJ(10억~50억 J, 여기선 낮은 쪽 10억 J), 미국 에너지부(AFDC): 휘발유 1L 약 31~35 MJ',
          'NASA 위성 관측(Christian 외 2003): 전 세계 번개 약 44회/초']
META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'title': 'What if you could bottle lightning? 116 days of light', 'series': 'What If', 'ep': 24,
        'hook': 'One lightning bolt is hotter than the Sun’s surface and could keep a 100 W bulb on for about 116 days. So why don’t we catch it?',
        'body': ['Lightning heats the air to about 50,000°F, about 5x hotter than the Sun’s surface.', 'A bolt carries at least about 1 billion joules (estimates run 1-5 billion): a 100 W bulb for about 116 days, or the energy in about 8 gallons of gas.',
                 'Earth gets about 44 flashes every second, but each one is over in a blink and strikes at random.', 'Simplified visuals for education. All art and music are made with code.'],
        'next': 'What If #25: What if the Moon were twice as close?', 'bonus': f'Worldwide that adds up to about {FLASH_PER_DAY / 1e6:.1f} million flashes a day.', 'question': 'What would you power with one bolt?',
        'extra_tags': ['lightning', 'bottle lightning', 'lightning energy'], 'sources': SRC_EN},
 'ko': {'channel': 'whatif_ko', 'title': '번개를 병에 담으면? 전구 116일', 'series': '만약에', 'ep': 24,
        'hook': '번개 한 번은 태양 표면보다 뜨겁고, 100W 전구를 약 116일 켤 에너지가 있어요. 그런데 왜 못 담을까요?',
        'body': ['번개가 지나는 공기는 약 27,800°C, 태양 표면의 약 5배예요.', '번개 한 번 에너지는 적게 잡아도 약 10억 J(추정 10억~50억 J). 100W 전구 약 116일, 휘발유 약 30L 정도예요.',
                 '지구엔 1초에 약 44번 번개가 치지만, 눈 깜짝할 새 끝나고 어디 칠지 몰라요.', '이해를 돕기 위해 단순화한 그림입니다. 그림과 음악은 모두 코드로 만들었습니다.'],
        'next': '만약에 #25 달이 2배 가까우면?', 'bonus': f'전 세계로 치면 하루 약 {FLASH_PER_DAY / 1e4:,.0f}만 번이에요.', 'question': '번개 한 번으로 뭘 켜고 싶나요?',
        'extra_tags': ['번개', '번개에너지'], 'sources': SRC_KO},
}
