"""만약에 #31 — 지구에 토성 고리가 있다면? / What if Earth had Saturn's rings?  (STYLE v2 기준 예시 편)"""
import math, numpy as np
from whatif_core import *
from kit2430 import vgrad, smooth_cols, stars, ellipse, glow_disc, sparkle, mix, poly, line

N = 31
STYLE = 'v2'
# --- 사실(NASA Saturn fact sheet / ring dimensions) ---
R_SAT = 60268.0            # km, 토성 적도 반지름
C_IN = 74658.0             # km, C고리 안쪽 끝
A_OUT = 136775.0           # km, A고리 바깥 끝
CAS_IN, CAS_OUT = 117580.0, 122170.0   # 카시니 간극
B_IN, B_OUT = 92000.0, 117580.0        # B고리(가장 밝음)
R_E = 6378.137             # km, 지구 적도 반지름
K_IN, K_OUT = C_IN / R_SAT, A_OUT / R_SAT
RING_IN, RING_OUT = K_IN * R_E, K_OUT * R_E
SPAN_KM = 2 * RING_OUT
ALT_IN, ALT_OUT = RING_IN - R_E, RING_OUT - R_E
SAT_THICK_M = 10.0          # NASA: 주 고리 두께 보통 약 10 m(30 ft)
SAT_SPAN_KM = 282000.0      # NASA: 고리가 행성에서 최대 약 282,000 km까지
PAPER_MM = 0.1
PAPER_W_KM = SAT_SPAN_KM * 1e3 / SAT_THICK_M * PAPER_MM / 1e6
RHO_E, RHO_ICE = 5.514, 0.92
ROCHE_ICE = 1.26 * R_E * (RHO_E / RHO_ICE) ** (1 / 3)
FACTS = {'ring_inner_km_from_center': RING_IN, 'ring_outer_km_from_center': RING_OUT, 'ring_span_km': SPAN_KM,
         'ring_span_mi': SPAN_KM * MPH, 'alt_inner_mi': ALT_IN * MPH, 'alt_outer_mi': ALT_OUT * MPH,
         'span_vs_earth_diameter': SPAN_KM / (2 * R_E), 'paper_width_km': PAPER_W_KM, 'paper_width_mi': PAPER_W_KM * MPH,
         'roche_rigid_ice_km': ROCHE_ICE}
CHECKS = [f'Scale Saturn ring radii to Earth: 74,658/60,268*6,378 = {RING_IN:,.0f} km, 136,775/60,268*6,378 = {RING_OUT:,.0f} km from center',
          f'Span = 2*{RING_OUT:,.0f} = {SPAN_KM:,.0f} km = {SPAN_KM * MPH:,.0f} mi = {SPAN_KM / (2 * R_E):.2f}x Earth diameter',
          f'Altitude above surface: {ALT_IN * MPH:,.0f} to {ALT_OUT * MPH:,.0f} mi',
          f'Thin: 282,000 km / 10 m = {SAT_SPAN_KM * 1e3 / SAT_THICK_M:.3g}; paper 0.1 mm x that = {PAPER_W_KM:.2f} km = {PAPER_W_KM * MPH:.2f} mi',
          f'Rigid Roche limit for ice around Earth: 1.26*6,378*(5.514/0.92)^(1/3) = {ROCHE_ICE:,.0f} km > outer edge {RING_OUT:,.0f} km']

HOOK_NUM = {'en': (SPAN_KM * MPH, 0), 'ko': (SPAN_KM, 0)}
TX = {
 'en': dict(t1='What if Earth had rings?', t2='{n} mi wide', next='Into Jupiter?',
            l_roche='ROCHE LIMIT', l_ring='RINGS', l_paper='PAPER', l_us='USA', l_shadow='RING SHADOW', l_win='WINTER', l_sum='SUMMER'),
 'ko': dict(t1='지구에 토성 고리가 있다면?', t2='폭 {n}km', next='목성에 빠지면?',
            l_roche='로슈 한계', l_ring='고리', l_paper='종이', l_us='한반도', l_shadow='고리 그림자', l_win='겨울', l_sum='여름'),
}
CAPS = {
 'en': [(0.2, 2.0, f'{SPAN_KM / (2 * R_E):.1f}x wider than Earth'), (2.0, 4.0, "Here's what you'd see"),
        (4.0, 7.0, f'Orbiting {ALT_IN * MPH:,.0f} to {ALT_OUT * MPH:,.0f} miles above the equator'),
        (7.0, 10.0, 'Inside the Roche limit, where a moon would be torn apart'),
        (10.0, 13.0, "And they'd be shockingly thin, often about 30 feet"),
        (13.0, 16.0, f'Like a sheet of paper {PAPER_W_KM * MPH:.1f} miles wide'),
        (16.0, 19.0, 'From the US, a huge arch across the southern sky'),
        (19.0, 22.0, "Glowing at night, sliced by Earth's shadow"),
        (22.0, 25.0, 'Their shadow would fall on the winter half'),
        (25.0, 28.6, 'So winters could get darker and colder')],
 'ko': [(0.2, 2.0, f'지구 지름의 {SPAN_KM / (2 * R_E):.1f}배'), (2.0, 4.0, '실제로 보이는 모습은'),
        (4.0, 7.0, f'적도 위 {ALT_IN:,.0f}~{ALT_OUT:,.0f}km 높이를 돌아요'),
        (7.0, 10.0, '달도 찢기는 로슈 한계 안쪽이라 고리로 남아요'),
        (10.0, 13.0, '그런데 두께는 보통 약 10m뿐'),
        (13.0, 16.0, f'폭 {PAPER_W_KM:.1f}km짜리 종이 한 장 같아요'),
        (16.0, 19.0, '한국에선 남쪽 하늘을 가로지르는 거대한 아치'),
        (19.0, 22.0, '밤에도 빛나고 지구 그림자가 잘라요'),
        (22.0, 25.0, '고리 그림자는 겨울 쪽 반구에 드리워요'),
        (25.0, 28.6, '그래서 겨울이 더 어둡고 추워질 수 있어요')],
}
SFX = [(0.0, 'rise', 0.8), (4.0, 'whoosh', 0.8), (7.5, 'zap', 0.6), (10.0, 'whoosh', 0.8), (12.0, 'ding', 0.6),
       (16.0, 'whoosh', 0.8), (19.5, 'beep', 0.5), (22.0, 'whoosh', 0.8), (25.0, 'rumble', 0.5)]

# ---------- 그림 ----------
RINGC = [c('6a5e4a'), c('9a8a6a'), c('d8c8a0'), c('f0e4c0')]

def ring_color(k):
    """k = 행성 반지름 단위 거리(토성 비율). 밝기·색 띠."""
    r = k * R_SAT
    if r < C_IN or r > A_OUT: return None
    if CAS_IN <= r < CAS_OUT: return None
    if r < B_IN: col, a = RINGC[1], 0.45
    elif r < B_OUT: col, a = RINGC[3] if int(r / 2500) % 3 else RINGC[2], 0.95
    else: col, a = RINGC[2] if int(r / 3000) % 2 else RINGC[1], 0.8
    return col, a

def ringed_earth(img, cx, cy, R, tilt, rot, t, sparkles=True, shadow=None, roche=False):
    """고리 달린 지구(뒤 고리 → 지구 → 앞 고리). tilt: 고리 납작한 정도(0=옆, 1=정면)."""
    sy = max(0.04, tilt)
    dx = XX - cx; dy = (YY - cy) / sy
    k = np.hypot(dx, dy) / R
    back = dy < 0
    ring_map = np.zeros((H, W, 4))
    for kk in np.linspace(K_IN, K_OUT, 160):
        rc = ring_color(kk)
        if rc is None: continue
        m = (k >= kk) & (k < kk + (K_OUT - K_IN) / 160 + 0.004)
        ring_map[m, :3] = rc[0]; ring_map[m, 3] = rc[1]
    def paint(sel):
        a = ring_map[..., 3:4] * sel[..., None]
        img[:] = img * (1 - a) + ring_map[..., :3] * a
    if roche:
        rr = ROCHE_ICE / R_E * R
        for q in range(0, 360, 6):
            a0 = math.radians(q + t * 20)
            put(img, cx + rr * math.cos(a0), cy + rr * sy * math.sin(a0), c('ff8a2a'))
    paint(back)
    globe(img, cx, cy, R, rot, t=t)
    if shadow is not None:   # 고리 그림자: 지구 위 띠
        m = ((XX - cx) ** 2 + (YY - cy) ** 2 < R * R) & (np.abs(YY - (cy + shadow)) < R * 0.16)
        img[m] = img[m] * 0.38
    # 지구가 가린 앞 고리만 그림(지구 원 안이면서 뒤쪽은 제외)
    paint(~back)
    if sparkles:
        r = np.random.default_rng(5)
        for i in range(14):
            a0 = r.random() * 6.28 + t * (0.6 + r.random() * 0.3); kk = K_IN + r.random() * (K_OUT - K_IN)
            x = cx + kk * R * math.cos(a0); y = cy + kk * R * sy * math.sin(a0)
            if (math.sin(t * 7 + i * 2.1) > 0.75): sparkle(img, x, y, t * 8 + i, c('fff4c8'))

def space(img, t, seed=31):
    vgrad(img, smooth_cols([c('060818'), c('0c1030'), c('121644')], 10), 0, H)
    stars(img, t, 70, seed=seed)

def hook_art(ctx):
    img, th = ctx.img, ctx.th
    space(img, th)
    tilt = 0.30 + 0.05 * math.sin(th * 0.8)
    ringed_earth(img, 90, 132, 26 * (1 + 0.025 * ctx.kp), tilt, 40 + th * 30, th)

def cta_art(ctx):
    img, th = ctx.img, ctx.th
    space(img, th, 7)
    ringed_earth(img, 90, 112, 22, 0.32, 40 + th * 30, th, sparkles=True)

def s1(ctx):  # 4~10: 우주에서 본 고리, 높이 + 로슈 한계
    img, u, t = ctx.img, ctx.u, ctx.t
    space(img, t)
    z = 1 + 0.5 * ease((u - 0.2) / 2.5)
    R = 20 * z; tilt = 0.42 - 0.12 * ease(u / 3)
    ringed_earth(img, 90, 132, R, tilt, 60 + t * 30, t, roche=u > 3.0)
    if u > 3.2: ctx.text(ctx.TX['l_roche'], 128, (255, 138, 42))

def s2(ctx):  # 10~16: 얼마나 얇은지 (옆에서) + 종이 비교
    img, u, t = ctx.img, ctx.u, ctx.t
    space(img, t, 12)
    tilt = max(0.03, 0.30 * (1 - ease(u / 1.6)))
    R = 24 + 50 * ease((u - 1.2) / 1.8)
    cx = 90 - 70 * ease((u - 1.2) / 1.8)
    ringed_earth(img, cx, 140, R, tilt, 90 + t * 30, t, sparkles=False)
    if u > 3.0:   # 확대 창: 10 m 두께 막대 + 사람(1.8 m) 비교
        g = eob((u - 3.0) / 0.4)
        x0, y0, w, h = 96, 92, 76, int(78 * g)
        rect(img, x0 - 1, y0 - 1, x0 + w + 1, y0 + h + 1, c('ffd85a')); rect(img, x0, y0, x0 + w, y0 + h, c('0a0c26'))
        if h > 40:
            band_y = y0 + h // 2
            for x in range(x0 + 2, x0 + w - 2):
                ph = math.sin(x * 0.9 + t * 3) * 1.2
                for yy in range(-6, 7):
                    if abs(yy + ph) < 6 and THR[(band_y + yy) % H, x % W] < 0.75:
                        put(img, x, band_y + yy, RINGC[2] if (x + yy) % 3 else RINGC[3])
            # 크기 기준: 사람 한 명(약 1.8 m) = 두께 10 m의 18%
            line(img, x0 + 4, band_y - 6, x0 + 4, band_y + 6, c('ff8a2a'))
            ctx.text('~10 m' if ctx.L == 'ko' else '~30 ft', (band_y - 26) * 1.5, (255, 138, 42), center=False, x=(x0 + 7) * 1.5)
    if u > 4.6:   # 종이 비교 띠
        g = eob((u - 4.6) / 0.5)
        L = int(150 * g)
        rect(img, 15, 186, 15 + L, 188, c('f4f4f0')); rect(img, 15, 188, 15 + L, 189, c('b8b8b0'))
        ctx.text(ctx.TX['l_paper'], 250, WHITE, center=False, x=24)

def s3(ctx):  # 16~22: 땅에서 본 하늘의 아치, 낮→밤
    img, u, t = ctx.img, ctx.u, ctx.t
    night = ease((u - 1.8) / 2.0)
    day = smooth_cols([c('3a7ad8'), c('6aa8ee'), c('a8d4f8')], 10)
    ngt = smooth_cols([c('060818'), c('0e1440'), c('1a1e58')], 10)
    vgrad(img, [mix(a, b, night) for a, b in zip(day, ngt)], 0, 180)
    if night > 0.2: stars(img, t, int(60 * night), seed=4, ymax=176)
    # 아치: 남쪽 하늘(아래 중심) 거대한 띠 — 안쪽 C(흐림)·B(밝음)·간극·A
    cx, cy = 90, 340 - 14 * ease(u / 6.0)
    shadow_a = -0.5 + 1.2 * ease((u - 3.4) / 2.4)        # 밤에 지구 그림자가 고리를 자름(각도)
    for rr in np.arange(140, 236, 0.5):
        kk = K_IN + (rr - 140) / 96 * (K_OUT - K_IN)
        rc = ring_color(kk)
        if rc is None: continue
        col, a = rc
        col = mix(col, c('fff0c8'), 0.25 * (1 - night)) * (0.7 + 0.3 * night)
        for q in np.arange(-1.05, 1.05, 0.9 / rr):
            x = cx + rr * math.sin(q); y = cy - rr * math.cos(q)
            if not (0 <= x < W and 0 <= y < 178): continue
            if night > 0.3 and abs(q - shadow_a) < 0.16: continue
            aa = a * (0.55 + 0.45 * night)
            img[int(y), int(x)] = img[int(y), int(x)] * (1 - aa) + col * aa
    # 구름
    for k in range(4):
        x = (k * 60 + t * 14) % 230 - 30; y = 150 + k * 6
        ellipse(img, x, y, 16, 3, mix(c('f0f4ff'), c('2a2e58'), night))
    # 땅·도시 실루엣 + 창 불빛
    rect(img, 0, 178, W, H, c('0a0c1e'))
    r = np.random.default_rng(9)
    x = 0
    while x < W:
        bw = 6 + int(r.random() * 10); bh = 6 + int(r.random() * 22)
        rect(img, x, 178 - bh, x + bw - 1, 178, c('141830'))
        if night > 0.4:
            for wy in range(178 - bh + 2, 177, 3):
                for wx in range(x + 1, x + bw - 2, 2):
                    if r.random() < 0.35: put(img, wx, wy, c('ffd85a'))
        x += bw
    ctx.text(ctx.TX['l_us'], 248, (190, 196, 230), center=False, x=14)

def s4(ctx):  # 22~29: 계절 그림자
    img, u, t = ctx.img, ctx.u, ctx.t
    space(img, t, 21)
    sun(img, 18, 130, 13, t)
    for k in range(5):   # 햇빛 줄
        y = 112 + k * 9; x0 = 36 + ((t * 40 + k * 13) % 30)
        line(img, x0, y, x0 + 8, y, c('ffd040'))
    season = math.sin(u / 7.0 * 2 * math.pi * 0.75 - 0.6)       # 겨울(북) → 겨울(남)으로 옮겨감
    sh = -14 * season
    tilt = 0.18
    ringed_earth(img, 118, 136, 28, tilt, 120 + t * 30, t, sparkles=False, shadow=sh)
    ctx.text(ctx.TX['l_shadow'], 128, (255, 138, 42), center=False, x=118 * 1.5 - 4 * len(ctx.TX['l_shadow']) * (1 if ctx.L == 'en' else 2))
    lbl = ctx.TX['l_win'] if True else ''
    ctx.text(lbl, (136 + sh) * 1.5 - 8, WHITE, center=False, x=118 * 1.5 - 4 * len(lbl) * (1 if ctx.L == 'en' else 2))

SCENES = [(4.0, 10.0, s1), (10.0, 16.0, s2), (16.0, 22.0, s3), (22.0, 29.0, s4)]

META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'series': 'What If', 'ep': N,
        'title': f"What if Earth had rings like Saturn? {SPAN_KM * MPH:,.0f} miles wide",
        'hook': f"Saturn's rings, scaled to Earth, would span about {SPAN_KM * MPH:,.0f} miles, {SPAN_KM / (2 * R_E):.1f}x Earth's width.",
        'body': [f'They would orbit above the equator, roughly {ALT_IN * MPH:,.0f} to {ALT_OUT * MPH:,.0f} miles up, inside the zone where tides tear moons apart (the Roche limit).',
                 f"Saturn's main rings are typically only about 30 feet (10 m) thick: like a sheet of paper {PAPER_W_KM * MPH:.1f} miles wide.",
                 'From mid-northern latitudes you would see a giant arch in the southern sky, glowing at night.',
                 'Their shadow would fall on the winter hemisphere, so winters could get darker.',
                 'Simplified for a short video; Saturn ring sizes scaled by planet radius.'],
        'extra_tags': ['earth rings', 'saturn rings', 'what if earth had rings', 'roche limit', 'astronomy'],
        'sources': ['NASA Saturn Fact Sheet (nssdc.gsfc.nasa.gov)', 'NASA Science: Saturn rings (science.nasa.gov/saturn)', 'Roche limit, rigid body formula (Encyclopaedia Britannica)'],
        'next': 'What If #32: You fell into Jupiter', 'bonus': f'The rings would sit {ALT_IN * MPH:,.0f}+ miles up, higher than the ISS (250 mi).', 'question': 'Would you want rings in our sky?'},
 'ko': {'channel': 'whatif_ko', 'series': '만약에', 'ep': N,
        'title': f'지구에 토성 고리가 있다면? 폭 {SPAN_KM:,.0f}km',
        'hook': f'토성 고리를 지구 크기에 맞추면 폭 약 {SPAN_KM:,.0f}km, 지구 지름의 {SPAN_KM / (2 * R_E):.1f}배예요.',
        'body': [f'고리는 적도 위 약 {ALT_IN:,.0f}~{ALT_OUT:,.0f}km 높이, 달도 찢기는 로슈 한계 안쪽을 돌아요.',
                 f'토성 주 고리 두께는 보통 약 10m: 폭 {PAPER_W_KM:.1f}km짜리 종이 한 장과 같은 비율이에요.',
                 '한국에선 남쪽 하늘을 가로지르는 거대한 아치가 밤에도 빛나요.',
                 '고리 그림자가 겨울 쪽 반구에 드리워 겨울이 더 어두워질 수 있어요.',
                 '짧은 영상을 위해 단순화했어요(토성 고리 크기를 행성 반지름 비율로 맞춤).'],
        'extra_tags': ['지구 고리', '토성 고리', '로슈 한계', '천문학'],
        'sources': ['NASA Saturn Fact Sheet', 'NASA Science: Saturn', '브리태니커: 로슈 한계'],
        'next': '만약에 #32 목성에 빠지면?', 'bonus': f'고리는 국제우주정거장(약 400km)보다 훨씬 높은 {ALT_IN:,.0f}km 위부터 시작해요.', 'question': '하늘에 고리, 있었으면 좋겠어요?'},
}
