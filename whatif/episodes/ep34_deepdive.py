"""만약에 #34 — 가장 깊은 바다에 내려가면? / What if you dove to the deepest point in the ocean?  (STYLE v2)"""
import math, numpy as np
from whatif_core import *
from kit2430 import text_w, vgrad, smooth_cols, ellipse, glow_disc, sparkle, mix, line, outline_out, ell_mask, mask_poly, OUT
from wlib1723 import thermometer, motes, fdisc, mountain

N = 34
STYLE = 'v2'
# --- 사실 ---
FT = 3.28084
DEPTH_M = 10935.0          # Greenaway et al. 2021 (NOAA repository): 10,935 m ± 6 m
DEPTH_FT = DEPTH_M * FT
DEPTH_MI = DEPTH_M / 1609.344
EVEREST_M = 8848.86        # 중국·네팔 2020 공동 발표
GAP_M = DEPTH_M - EVEREST_M
GAP_MI = GAP_M / 1609.344
P_BAR = 1086.0             # 바닥 압력 약 1,086 bar (UCL 해양 압력 사례 연구)
P_PSI = P_BAR * 14.5038
P_ATM = P_BAR / 1.01325
P_PSI_R = round(P_PSI, -1)  # 화면·제목은 약 15,750 psi
TONS_IN2 = P_PSI / 2000.0  # 1제곱인치당 (미국) 톤
KG_CM2 = P_BAR * 1e5 * 1e-4 / 9.80665   # 1 cm²당 kg
LIGHT_M = 1000.0           # NOAA: 1,000 m 아래로 햇빛이 들지 않음
LIGHT_FT = 3280.0
TRIESTE_DOWN_MIN = 4 * 60 + 47   # 미 해군 역사: 내려가는 데 4시간 47분
TRIESTE_BOTTOM_MIN = 20          # 바닥 약 20분
TRIESTE_WALL_IN = 5.0            # 구 벽 두께 5인치
TRIESTE_WALL_CM = TRIESTE_WALL_IN * 2.54
BOTTOM_C = 2.0                   # 단각류 서식 조건 2°C (Kobayashi et al. 2019)
BOTTOM_F = BOTTOM_C * 9 / 5 + 32
FACTS = {'depth_m': DEPTH_M, 'depth_ft': DEPTH_FT, 'depth_mi': DEPTH_MI, 'everest_gap_m': GAP_M, 'everest_gap_mi': GAP_MI,
         'pressure_bar': P_BAR, 'pressure_psi': P_PSI, 'pressure_atm': P_ATM, 'short_tons_per_in2': TONS_IN2, 'kg_per_cm2': KG_CM2,
         'trieste_descent_min': TRIESTE_DOWN_MIN, 'trieste_bottom_min': TRIESTE_BOTTOM_MIN, 'trieste_wall_cm': TRIESTE_WALL_CM,
         'bottom_C': BOTTOM_C, 'bottom_F': BOTTOM_F}
CHECKS = [f'Depth 10,935 m * 3.28084 = {DEPTH_FT:,.0f} ft = {DEPTH_MI:.2f} miles',
          f'Everest 8,848.86 m fits: 10,935 - 8,849 = {GAP_M:,.0f} m = {GAP_MI:.2f} miles of water above the summit',
          f'Pressure 1,086 bar * 14.5038 = {P_PSI:,.0f} psi = {P_ATM:,.0f} atm (over 1,000 times sea-level air pressure)',
          f'{P_PSI:,.0f} lb per square inch / 2,000 = {TONS_IN2:.1f} short tons per square inch (about 8 tons)',
          f'1,086 bar on 1 cm2 = 1.086e8 Pa * 1e-4 m2 = 10,860 N = {KG_CM2:,.0f} kg (about 1.1 tonnes)',
          f'No sunlight below 1,000 m = 3,281 ft (about 3,300 ft)',
          f'Trieste descent 4 h 47 min = {TRIESTE_DOWN_MIN} min (nearly 5 hours); about 20 min on the bottom',
          f'Trieste sphere walls 5 in = {TRIESTE_WALL_CM:.1f} cm; bottom water about 2 C = {BOTTOM_F:.1f} F']

HOOK_NUM = {'en': (P_PSI_R, 0), 'ko': (P_BAR, 0)}
TX = {
 'en': dict(t1='Deepest point in the ocean:', t2='{n} psi', next='Betelgeuse boom?',
            l_sun='SUNLIGHT ENDS', l_ever='MT. EVEREST', l_gap=f'{GAP_MI:.1f} MI', l_sea='SEA LEVEL', l_cd='CHALLENGER DEEP',
            l_in='1 SQ IN', l_tons='~8 TONS', l_tri='TRIESTE 1960', l_down='DOWN', l_bot='ON BOTTOM', l_amph='AMPHIPODS',
            l_temp=f'{BOTTOM_F:.0f}°F', l_wall='5 IN STEEL', l_dark='NO LIGHT', l_float='GASOLINE FLOAT', l_crew='CREW SPHERE'),
 'ko': dict(t1='가장 깊은 바다 바닥', t2='{n}bar', next='베텔게우스?',
            l_sun='햇빛 끝', l_ever='에베레스트', l_gap=f'약 {GAP_M / 1000:.1f}km', l_sea='해수면', l_cd='챌린저 해연',
            l_in='1cm²', l_tons='약 1.1톤', l_tri='트리에스테 1960', l_down='하강', l_bot='바닥', l_amph='단각류',
            l_temp=f'{BOTTOM_C:.0f}°C', l_wall='강철 13cm', l_dark='빛 없음', l_float='휘발유 부력통', l_crew='승무원 구'),
}
CAPS = {
 'en': [(0.2, 2.0, '1,000+ times the air pressure on you now'), (2.0, 4.0, "That's the floor of the Challenger Deep"),
        (4.0, 7.0, 'Sunlight fades out about 3,300 feet down'),
        (7.0, 10.0, 'Mount Everest would fit with over a mile to spare'),
        (10.0, 13.0, 'At the bottom, water pushes about 8 tons per square inch'),
        (13.0, 16.0, 'Like a heavy truck balanced on one square inch'),
        (16.0, 19.0, 'In 1960, two men reached it in the Trieste'),
        (19.0, 22.0, 'Nearly 5 hours down, just 20 minutes on the floor'),
        (22.0, 25.0, 'Near freezing and pitch black, yet amphipods live there'),
        (25.0, 28.6, "Without a thick steel sub, you couldn't survive it")],
 'ko': [(0.2, 2.0, '지금 받는 공기 압력의 1,000배 넘게'), (2.0, 4.0, '챌린저 해연 바닥의 압력이에요'),
        (4.0, 7.0, '햇빛은 약 1,000m 아래로 못 내려와요'),
        (7.0, 10.0, '에베레스트를 넣어도 약 2.1km가 남아요'),
        (10.0, 13.0, '바닥 압력은 약 1,070기압'),
        (13.0, 16.0, '손톱만 한 1cm²에 약 1.1톤이 눌러요'),
        (16.0, 19.0, '1960년 두 사람이 트리에스테호로 도착'),
        (19.0, 22.0, '내려가는 데 거의 5시간, 바닥엔 20분'),
        (22.0, 25.0, '차갑고 캄캄해도 단각류가 살아요'),
        (25.0, 28.6, '두꺼운 강철 잠수정 없인 버틸 수 없어요')],
}
SFX = [(0.0, 'rise', 0.8), (0.5, 'splash', 0.6), (4.0, 'whoosh', 0.8), (6.5, 'ding', 0.5), (7.5, 'rumble', 0.5), (10.0, 'whoosh', 0.8),
       (12.5, 'boom', 0.6), (13.0, 'rumble', 0.4), (16.0, 'whoosh', 0.8), (19.8, 'boom', 0.5), (20.0, 'splash', 0.5),
       (22.0, 'whoosh', 0.8), (25.5, 'zap', 0.4), (27.0, 'beep', 0.5)]

# ---------- 공통 그림 ----------
HULLR = ramp('1a2230', '2e3c50', '4a5c74', '7088a0')
STEELR = ramp('2a2e38', '4a505e', '727a8a', 'a8b0c0')
SEAFL = ramp('1a1610', '2c261c', '443a2a', '5e5038')

def water(img, depth_m, t, rays=True):
    """깊이에 따라 색이 바뀌는 물 배경 + 햇빛 줄기(얕을 때만)."""
    k = min(1.0, depth_m / 1100.0)
    top = mix(c('2a8ac8'), c('03060e'), k ** 0.7); mid = mix(c('1a5a9a'), c('020409'), k ** 0.6); bot = mix(c('0c3466'), c('010206'), k ** 0.5)
    vgrad(img, smooth_cols([top, mid, bot], 10), 0, H)
    if rays and k < 0.95:
        a = 0.22 * (1 - k) ** 1.5
        for j in range(6):
            x0 = (j * 37 + t * 6) % 240 - 40
            wv = 4 * math.sin(t * 0.9 + j)
            m = (np.abs((XX - x0 - wv) - (YY - 60) * 0.35) < 4 + j % 3) & (YY < 210)
            img[m] = img[m] * (1 - a) + c('bfe8ff') * a

def snow(img, t, n=70, seed=3, col=None, sp=1.0):
    """마린 스노(떠다니는 하얀 알갱이) — 위로 흘러감(하강 중)."""
    col = c('c8d8e8') if col is None else col
    r = np.random.default_rng(seed)
    for k in range(n):
        x = (r.random() * W + 3 * math.sin(t * 0.8 + k)) % W
        y = (r.random() * 230 - t * (10 + 22 * r.random()) * sp) % 230
        a = 0.35 + 0.4 * r.random()
        xi, yi = int(x), int(y)
        if 0 <= xi < W and 0 <= yi < H: img[yi, xi] = img[yi, xi] * (1 - a) + col * a

def bubbles(img, x, y, t, n=10, seed=2):
    r = np.random.default_rng(seed)
    for k in range(n):
        ph = (t * (0.6 + 0.5 * r.random()) + r.random()) % 1
        bx = x + (r.random() - 0.5) * 16 + 2 * math.sin(t * 5 + k); by = y - ph * 60
        rr = 1 + int(r.random() * 2)
        if rr == 1: put(img, bx, by, c('bfe8ff'))
        else:
            for (dx, dy) in ((0, -1), (1, 0), (0, 1), (-1, 0)): put(img, bx + dx, by + dy, c('8ac8f0'))
            put(img, bx - 0.4, by - 0.4, c('ffffff'))

def beam(img, x, y, ang, L, spread, a, t):
    """헤드라이트 빛 원뿔."""
    dx = XX + 0.5 - x; dy = YY + 0.5 - y
    d = np.hypot(dx, dy) + 1e-6
    th = np.arctan2(dy, dx) - ang
    th = (th + math.pi) % (2 * math.pi) - math.pi
    m = (np.abs(th) < spread) & (d < L)
    w = (1 - d / L) * (1 - np.abs(th) / spread) * a * (0.9 + 0.1 * math.sin(t * 7))
    w = np.where(m, w, 0)[..., None]
    img[:] = img * (1 - w) + c('d8ecff') * w

def bathyscaphe(img, cx, cy, s, t, lamp=True, crack=0.0):
    """트리에스테 같은 잠수정(옆모습): 위 = 긴 부력통(휘발유), 아래 = 둥근 승무원 구."""
    # 부력통
    rx, ry = 30 * s, 8 * s
    m = ell_mask(cx, cy, rx, ry)
    yy = (YY + 0.5 - cy) / ry
    k = np.clip((2.2 - (yy + 1) * 1.3).astype(int), 0, 3)
    img[m] = np.array(HULLR)[k[m]]
    # 띠 무늬 + 리벳
    for xo in (-18, -6, 6, 18):
        x = cx + xo * s
        rect(img, x, cy - ry * 0.92, x + 1, cy + ry * 0.92, HULLR[0])
    for xo in range(-26, 27, 4):
        put(img, cx + xo * s, cy - ry * 0.45, HULLR[3])
    # 전망탑
    tw = mask_poly([(cx - 6 * s, cy - ry + 1), (cx + 4 * s, cy - ry + 1), (cx + 3 * s, cy - ry - 6 * s), (cx - 4 * s, cy - ry - 6 * s)])
    img[tw] = HULLR[2]; img[tw & (XX < cx - 2 * s)] = HULLR[3]
    m2 = m | tw
    # 승무원 구 + 연결대
    rect(img, cx - 2 * s, cy + ry - 1, cx + 2 * s + 1, cy + ry + 3 * s, STEELR[1])
    gr = 6.5 * s; gy = cy + ry + 3 * s + gr
    g = ell_mask(cx, gy, gr, gr)
    D = np.hypot(XX + 0.5 - cx + gr * 0.35, YY + 0.5 - gy + gr * 0.35) / (gr * 1.5)
    gk = np.clip((3.6 - D * 3.6).astype(int), 0, 3)
    img[g] = np.array(STEELR)[gk[g]]
    m2 |= g
    outline_out(img, m2, OUT)
    # 창(노랑 불빛)
    fdisc(img, cx + gr * 0.45, gy - gr * 0.1, 1.6 * s, c('ffd860'))
    put(img, cx + gr * 0.45 - 0.6 * s, gy - gr * 0.1 - 0.6 * s, c('fff8d0'))
    if crack > 0:
        px, py = cx + gr * 0.45, gy - gr * 0.1
        for (ax, ay) in ((1.2, -0.8), (1.6, 0.6), (-0.4, 1.4)):
            line(img, px, py, px + ax * 2.2 * s * crack, py + ay * 2.2 * s * crack, c('ffffff'))
    # 프로펠러 깜빡
    if int(t * 12) % 2: rect(img, cx - rx - 2, cy - 2 * s, cx - rx, cy + 2 * s, HULLR[3])
    else: rect(img, cx - rx - 2, cy - 0.5 * s, cx - rx, cy + 0.5 * s, HULLR[3])
    if lamp: glow_disc(img, cx + gr * 0.9, gy + gr * 0.3, 3 * s, c('fff4c0'), 0.7)
    return gy, gr

def depth_bar(ctx, img, depth_m, x=168):
    """오른쪽 깊이 막대(0 ~ 바닥)."""
    y0, y1 = 86, 176
    rect(img, x, y0, x + 3, y1, c('0a1020'))
    f = min(1, depth_m / DEPTH_M)
    rect(img, x, y0, x + 3, y0 + (y1 - y0) * f, c('ff8a2a'))
    ly = y0 + (y1 - y0) * (LIGHT_M / DEPTH_M)
    rect(img, x - 2, ly, x + 5, ly + 1, c('ffd85a'))

def dstr(ctx, m):
    return f'{m * FT:,.0f} ft' if ctx.L == 'en' else f'{m:,.0f} m'

# ---------- 훅 / 끝 ----------
def hook_scene(ctx, th, s=1.7):
    img = ctx.img
    water(img, 3200 + 600 * math.sin(th * 0.4), th, rays=False)
    snow(img, th, 80, seed=7, sp=2.2)
    cy = 112 + 4 * math.sin(th * 1.6)
    cx = 90 + 3 * math.sin(th * 0.7)
    gy, gr = bathyscaphe(img, cx, cy, s * (1 + 0.015 * ctx.kp), th)
    beam(img, cx + gr * 0.9, gy + gr * 0.3, 1.25, 120, 0.42, 0.42, th)
    bubbles(img, cx - 10, cy - 10, th, 14)
    # 압력 화살표가 사방에서 조여 옴
    for q in range(8):
        a = q / 8 * 2 * math.pi + 0.2
        ph = (th * 1.4 + q * 0.13) % 1
        R0 = 56 - 14 * ph
        x0, y0 = cx + R0 * math.cos(a), cy + 12 + R0 * 0.85 * math.sin(a)
        if 82 < y0 < 200:
            arrow(img, x0, y0, x0 - 7 * math.cos(a), y0 - 7 * math.sin(a) * 0.85, mix(c('ff8a2a'), c('0a1020'), ph * 0.8), head=2)

def hook_art(ctx):
    hook_scene(ctx, ctx.th)

def cta_art(ctx):
    hook_scene(ctx, ctx.th, 1.5)

# ---------- 장면 1: 내려가기 → 에베레스트 비교 ----------
def s1(ctx):
    img, u, t = ctx.img, ctx.u, ctx.t
    if u < 3.2:
        dep = 1400 * ease(u / 3.1) ** 1.2
        water(img, dep, t)
        snow(img, t, int(20 + 50 * min(1, dep / 1000)), seed=11, sp=2.5)
        # 지나가는 물고기 떼(얕은 곳) / 발광 해파리(깊은 곳)
        r = np.random.default_rng(4)
        for k in range(14):
            fx = (r.random() * 220 + t * (14 + 8 * r.random())) % 220 - 20
            fy = (r.random() * 300 - u * 90) % 300 - 60
            if dep < 700:
                col = mix(c('9ad0f0'), c('0a1a30'), dep / 700)
                rect(img, fx, fy, fx + 4, fy + 2, col); put(img, fx - 1, fy + 0.5, col); put(img, fx + 4, fy - 0.5, col)
        if dep > 600:
            gk = min(1, (dep - 600) / 500)
            for k in range(3):
                jx = 30 + k * 55 + 6 * math.sin(t * 0.8 + k); jy = (150 + k * 40 - u * 50) % 200 + 70
                glow_disc(img, jx, jy, 7, c('6af0ff'), 0.35 * gk)
                m = ell_mask(jx, jy, 5, 3.5) & (YY < jy)
                img[m] = mix(c('8af4ff'), c('2a6a8a'), 0.3) * gk + img[m] * (1 - gk)
                for j in range(4):
                    for yy in range(0, 8):
                        put(img, jx - 3 + j * 2 + math.sin(t * 3 + yy * 0.6 + j), jy + 1 + yy, mix(c('6af0ff'), img[min(H - 1, int(jy)), min(W - 1, max(0, int(jx)))], 1 - gk * 0.8))
        cy = 132 + 3 * math.sin(t * 1.4)
        gy, gr = bathyscaphe(img, 80, cy, 0.95, t)
        if dep > 500: beam(img, 80 + gr * 0.9, gy + gr * 0.3, 1.2, 90, 0.4, 0.35 * min(1, (dep - 500) / 400), t)
        bubbles(img, 72, cy - 8, t, 10)
        depth_bar(ctx, img, dep)
        ctx.text(dstr(ctx, dep), 124, WHITE)
        if dep > LIGHT_M * 0.9: ctx.text(ctx.TX['l_sun'], 140, (255, 216, 90))
        if u > 2.9: flash(img, (u - 2.9) / 0.3 * 0.5, c('020409'))
    else:
        uu = u - 3.2
        if uu < 0.25: flash(img, 0.5 * (1 - uu / 0.25), c('020409'))
        # 해구 단면: 해수면 y 88, 바닥 y 176 (10,935 m = 88 px), 천천히 다가가는 카메라
        z = 1 + 0.10 * ease(uu / 2.8)
        sy0, sy1 = 94, 170
        def Y(m): return 132 + ((sy0 + (sy1 - sy0) * m / DEPTH_M) - 132) * z
        def X(x): return 90 + (x - 90) * z
        vgrad(img, smooth_cols([c('0a1630'), c('0e1c3c'), c('14244a')], 8), 0, H)
        # 하늘·파도
        for x in range(W):
            wy = Y(0) - 1 + 1.2 * math.sin(x * 0.25 + t * 4)
            rect(img, x, 0, x + 1, wy, c('1a2e5a'))
        # 바닷물(깊을수록 어두움)
        for y in range(int(Y(0)), H):
            f = min(1, max(0, (y - Y(0)) / (Y(DEPTH_M) - Y(0))))
            rect(img, 0, y, W, y + 1, mix(c('1e5a9a'), c('050c1e'), f ** 0.7))
        # 해구 벽(V 모양)
        wall_l = [(X(-10), Y(5800)), (X(52), Y(6000)), (X(70), Y(9000)), (X(84), Y(DEPTH_M)), (X(96), Y(DEPTH_M)), (X(112), Y(9300)), (X(128), Y(6200)), (X(190), Y(5900)), (X(190), 330), (X(-10), 330)]
        mw = mask_poly(wall_l)
        k = np.clip(((YY - Y(6000)) / 18).astype(int), 0, 3)
        img[mw] = np.array(SEAFL)[3 - k[mw]]
        outline_out(img, mw, OUT)
        # 에베레스트가 바닥에서 솟아오름
        g = eob((uu - 0.2) / 1.0)
        base = Y(DEPTH_M)
        h = (Y(DEPTH_M) - Y(GAP_M)) * g
        if h > 1: mountain(img, X(90), base, h, 16 * z, snow=True)
        # 빛 경계선(1,000 m)
        ly = Y(LIGHT_M)
        for x in range(0, W, 3):
            if (x // 3 + int(t * 4)) % 2 == 0: put(img, x, ly, c('ffd85a'))
        # 틈(남는 물) 표시: 깜빡이는 화살표
        if uu > 1.4:
            top = Y(GAP_M); x = X(118)
            line(img, x, Y(0) + 1, x, top - 1, c('ff8a2a'))
            for d in (-1, 0, 1):
                put(img, x + d, Y(0) + 2, c('ff8a2a')); put(img, x + d, top - 2, c('ff8a2a'))
            ph = (t * 1.5) % 1
            put(img, x, Y(0) + (top - Y(0)) * ph, c('fff4c0'))
            ctx.text(ctx.TX['l_gap'], (Y(0) + top) / 2 * 1.5 - 8, (255, 138, 42), center=False, x=(x + 4) * 1.5)
        snow(img, t, 30, seed=19, sp=0.4)
        ctx.text(ctx.TX['l_sea'], Y(0) * 1.5 + 5, (190, 210, 255), center=False, x=8)
        if g > 0.6: ctx.text(ctx.TX['l_ever'], (base - h + 6) * 1.5, WHITE, center=False, x=max(4, X(90) * 1.5 - text_w(ctx.TX['l_ever']) - 16))
        if uu > 2.0: ctx.text(ctx.TX['l_cd'], Y(7200) * 1.5, (255, 216, 90), center=False, x=262 - text_w(ctx.TX['l_cd']))

# ---------- 장면 2: 압력 ----------
def big_gauge(img, cx, cy, r, frac, t):
    fdisc(img, cx, cy, r + 2, OUT); fdisc(img, cx, cy, r + 1, STEELR[2]); fdisc(img, cx, cy, r - 1, c('e8ecf4'))
    fdisc(img, cx - r * 0.2, cy - r * 0.25, r * 0.55, c('f6f8fc'))
    for k in range(21):
        a = math.pi * 0.8 + k / 20 * math.pi * 1.4
        r0 = r * (0.74 if k % 5 == 0 else 0.84)
        for d in np.arange(r0, r * 0.93, 0.5): put(img, cx + d * math.cos(a), cy + d * math.sin(a), c('ff5a3a') if k >= 17 else c('2a2a40'))
    a = math.pi * 0.8 + max(0, min(1, frac)) * math.pi * 1.4 + 0.03 * math.sin(t * 30) * (frac > 0.95)
    for d in np.arange(0, r * 0.8, 0.5):
        put(img, cx + d * math.cos(a), cy + d * math.sin(a), c('e83a2a')); put(img, cx + d * math.cos(a) + 0.6, cy + d * math.sin(a), c('e83a2a'))
    fdisc(img, cx, cy, 2.5, c('2a2a40'))

def truck(img, x, y, s, t, squash=0.0):
    """덤프트럭(옆모습). (x, y) = 바닥 가운데."""
    sq = 1 - 0.12 * squash
    def R(x0, y0, x1, y1, col): rect(img, x + x0 * s, y - y1 * s * sq, x + x1 * s, y - y0 * s * sq, col)
    R(-16, 3, 16, 6, c('2a2a34'))                      # 차대
    R(-16, 6, 4, 15, c('e8a020')); R(-16, 13, 4, 15, c('ffc84a')); R(-16, 6, 4, 7, c('a86a10'))   # 짐칸
    R(-14, 15, 2, 17, c('8a6a4a')); R(-12, 17, -2, 18, c('6a5038'))                              # 실은 흙
    R(5, 6, 15, 14, c('d83a2a')); R(5, 12, 15, 14, c('ff6a4a')); R(10, 9, 14, 13, c('9ad8ff')); R(10, 12, 14, 13, c('e0f4ff'))  # 운전석
    m = np.zeros((H, W), bool)
    m[max(0, int(y - 18 * s * sq)):int(y - 3 * s * sq), max(0, int(x - 16 * s)):int(x + 15 * s)] = True
    outline_out(img, m, OUT)
    for wx in (-11, -5, 10):
        fdisc(img, x + wx * s, y - 3 * s * sq, 3 * s, OUT); fdisc(img, x + wx * s, y - 3 * s * sq, 2.2 * s, c('3a3a44'))
        a = t * 0.0
        put(img, x + wx * s, y - 3 * s * sq, c('a8a8b8'))

def small_car(img, x, y, s, t, squash=0.0):
    sq = 1 - 0.12 * squash
    def R(x0, y0, x1, y1, col): rect(img, x + x0 * s, y - y1 * s * sq, x + x1 * s, y - y0 * s * sq, col)
    R(-12, 3, 12, 9, c('3a8ae8')); R(-12, 7, 12, 9, c('6ab0ff')); R(-12, 3, 12, 4, c('1a4a9a'))
    R(-7, 9, 6, 15, c('3a8ae8')); R(-5, 10, -1, 14, c('bfe8ff')); R(0, 10, 4, 14, c('bfe8ff'))
    m = np.zeros((H, W), bool)
    m[max(0, int(y - 15 * s * sq)):int(y - 3 * s * sq), max(0, int(x - 12 * s)):int(x + 12 * s)] = True
    outline_out(img, m, OUT)
    for wx in (-7, 7):
        fdisc(img, x + wx * s, y - 3 * s * sq, 2.6 * s, OUT); fdisc(img, x + wx * s, y - 3 * s * sq, 1.8 * s, c('3a3a44'))

def s2(ctx):
    img, u, t = ctx.img, ctx.u, ctx.t
    water(img, 9000, t, rays=False)
    snow(img, t, 70, seed=23, sp=0.8)
    # 바닥 금속판
    rect(img, 0, 176, W, 210, STEELR[1]); rect(img, 0, 176, W, 178, STEELR[3]); rect(img, 0, 178, W, 179, STEELR[2])
    for x in range(6, W, 16): put(img, x + (t * 2) % 16 - 8, 186, STEELR[3])
    # 왼쪽: 큰 압력계
    k = ease(u / 3.0)
    big_gauge(img, 46, 128, 26, k, t)
    v = (P_PSI_R if ctx.L == 'en' else P_BAR) * k
    ctx.text(f'{v:,.0f} psi' if ctx.L == 'en' else f'{v:,.0f} bar', (128 + 33) * 1.5, (255, 138, 42), center=False, x=46 * 1.5 - 36)
    # 오른쪽: 받침대 위 1제곱인치(1cm²) 칸에 트럭(차)이 내려앉음
    px = 128
    rect(img, px - 2, 152, px + 3, 176, STEELR[2]); rect(img, px - 2, 152, px - 1, 176, STEELR[3])
    m = np.zeros((H, W), bool); m[152:176, px - 2:px + 3] = True; outline_out(img, m, OUT)
    land = eob((u - 0.6) / 1.2)
    sq = max(0.0, math.sin(min(1, max(0, (u - 1.7) / 0.5)) * math.pi)) + 0.25 * (u > 2.2) * (0.5 + 0.5 * math.sin(t * 6))
    ty = 152 - (1 - land) * 70
    if ctx.L == 'en': truck(img, px, ty, 1.8, t, sq)
    else: small_car(img, px, ty, 1.9, t, sq)
    # 케이블(내려오는 동안)
    if land < 1:
        line(img, px, 82, px, ty - 34, c('6a7a90'))
    # 칸 반짝
    if u > 1.8 and int(t * 6) % 2: rect(img, px - 3, 151, px + 4, 152, c('ffd85a'))
    # 압력 화살표가 칸을 누름
    if u > 2.0:
        for j in range(3):
            ph = (t * 2 + j / 3) % 1
            arrow(img, px - 20 + j * 20, 92 + ph * 10, px - 20 + j * 20, 100 + ph * 10, mix(c('ff8a2a'), c('0a1020'), ph), head=2)
    if u > 1.9:
        ctx.text(ctx.TX['l_in'], 236, (255, 216, 90), center=False, x=(px + 6) * 1.5)
        ctx.text(ctx.TX['l_tons'], 122, WHITE, center=False, x=(px - 4) * 1.5 - text_w(ctx.TX['l_tons']) / 2 + 6)

# ---------- 장면 3: 트리에스테 1960 ----------
def s3(ctx):
    img, u, t = ctx.img, ctx.u, ctx.t
    land_u = 3.6
    desc = min(1.0, u / land_u)
    water(img, 5000 + 6000 * desc, t, rays=False)
    sp = 2.6 * (1 - ease((u - land_u + 0.4) / 0.6))
    snow(img, t, 80, seed=31, sp=max(0.2, sp))
    # 바닥이 아래에서 올라옴
    fy = 236 - 68 * ease((u - 2.0) / (land_u - 2.0))
    if fy < 210:
        for x in range(W):
            hy = fy + 2 * math.sin(x * 0.15) + 1.5 * math.sin(x * 0.47 + 1)
            rect(img, x, hy, x + 1, H, SEAFL[1])
            put(img, x, hy, SEAFL[3]); put(img, x, hy + 1, SEAFL[2])
        r = np.random.default_rng(6)
        for k in range(24):
            sx = r.random() * W; syy = fy + 4 + r.random() * 24
            put(img, sx, syy, SEAFL[2 + k % 2])
    bob = 2 * math.sin(t * 1.3)
    cy = 104 + 30 * ease(u / land_u) + bob * (u < land_u)
    gy, gr = bathyscaphe(img, 90, cy, 1.35, t, crack=ease((u - 1.6) / 0.4) * (u > 1.6))
    beam(img, 90 + gr * 0.9, gy + gr * 0.3, 1.3, 90, 0.38, 0.38, t)
    bubbles(img, 84, cy - 12, t, 8, seed=5)
    # 착지 흙먼지
    if u > land_u:
        q = u - land_u
        r = np.random.default_rng(9)
        for k in range(70):
            a = r.random() * math.pi; v = 14 + r.random() * 40
            dx = math.cos(a) * v * min(1.5, q) * (1 if k % 2 else -1); dy = -math.sin(a) * v * 0.35 * min(1.5, q)
            col = mix(SEAFL[3], c('0a0806'), min(1, q / 2.4))
            put(img, 90 + dx, fy + 2 + dy + 4 * q, col)
            if k % 3 == 0: put(img, 90 + dx + 1, fy + 2 + dy + 4 * q, col)
    # 시간 표시
    if u < land_u:
        mins = TRIESTE_DOWN_MIN * ease(u / land_u)
        ctx.text(f'{int(mins // 60)}:{int(mins % 60):02d}', 124, WHITE)
        ctx.text(ctx.TX['l_down'], 140, (190, 210, 255))
    else:
        mins = TRIESTE_BOTTOM_MIN * ease((u - land_u) / (6 - land_u - 0.2))
        ctx.text(f'{mins:02.0f} min' if ctx.L == 'en' else f'{mins:02.0f}분', 124, (255, 138, 42))
        ctx.text(ctx.TX['l_bot'], 140, (255, 216, 90))
    ctx.text(ctx.TX['l_tri'], 236, (255, 216, 90), center=u < 2.6, x=None if u < 2.6 else 264 - text_w(ctx.TX['l_tri']))

# ---------- 장면 4: 바닥의 생명 → 강철 구 ----------
def amphipod(img, x, y, s, flip, t, ph):
    """단각류(작은 새우 모양): 굽은 몸 + 다리."""
    d = -1 if flip else 1
    body = [c('f0d8c8'), c('e0b8a0'), c('c89078')]
    for i in range(6):
        bx = x + d * (i - 2.5) * s; by = y - math.sin((i / 5) * math.pi) * 1.6 * s
        for a in range(s):
            for b in range(s + 1): put(img, bx + a, by + b, body[0 if b == 0 else (1 if i % 2 else 2)])
    put(img, x + d * 3.5 * s, y - 0.4 * s, c('1a1010'))
    k = int(t * 10 + ph) % 2
    for i in (0, 2, 4):
        put(img, x + d * (i - 2.5) * s, y + (s + 1) + k, body[2])
    line(img, x + d * 3.5 * s, y - s, x + d * 6 * s, y - 3 * s - k, body[1])

def s4(ctx):
    img, u, t = ctx.img, ctx.u, ctx.t
    if u < 3.4:
        vgrad(img, smooth_cols([c('020409'), c('03060d'), c('040810')], 6), 0, H)
        fy = 168
        for x in range(W):
            hy = fy + 2 * math.sin(x * 0.12 + 0.5) + math.sin(x * 0.41)
            rect(img, x, hy, x + 1, H, SEAFL[0]); put(img, x, hy, SEAFL[2])
        # 빛(잠수정 불빛이 왼쪽 위에서 비춤, 천천히 훑음)
        sw = 0.95 + 0.25 * math.sin(t * 0.7)
        beam(img, 22, 88, sw, 160, 0.33, 0.55, t)
        snow(img, t, 60, seed=41, sp=0.3)
        r = np.random.default_rng(12)
        n = 16
        for k in range(n):
            bx, by, ph = r.random() * 150 + 15, 110 + r.random() * 55, r.random() * 6.28
            hop = (t * 0.9 + ph) % 1
            x = bx + 18 * math.sin(t * 0.5 + ph) + (6 * eob(hop / 0.2) if hop < 0.2 else 6)
            y = by - 5 * math.sin(min(1, hop / 0.3) * math.pi) + 3 * math.sin(t * 0.8 + ph)
            # 빛 안에 있을 때만 밝게 보임
            a = math.atan2(y - 88, x - 22) - sw
            lit = abs((a + math.pi) % (2 * math.pi) - math.pi) < 0.38
            if lit: amphipod(img, x, y, 1 if k % 3 else 2, math.cos(t * 0.5 + ph) < 0, t, ph)
            else: put(img, x, y, c('1a1a22'))
        thermometer(img, 160, 96, 46, 0.12, c('4ab0ff'), t)
        ctx.text(ctx.TX['l_temp'], 244, (127, 200, 255), center=False, x=160 * 1.5 - text_w(ctx.TX['l_temp']) / 2)
        if u > 0.5: ctx.text(ctx.TX['l_amph'], 124, (240, 220, 200))
        if u > 3.1: flash(img, (u - 3.1) / 0.3 * 0.5, c('020409'))
    else:
        uu = u - 3.4
        if uu < 0.25: flash(img, 0.5 * (1 - uu / 0.25), c('020409'))
        water(img, 9000, t, rays=False)
        snow(img, t, 60, seed=43, sp=0.5)
        cx, cy = 90, 120
        z = 1 + 0.08 * ease(uu / 3.0)
        Ro, Ri = 34 * z, 25 * z
        D = np.hypot(XX + 0.5 - cx, YY + 0.5 - cy)
        A = np.arctan2(YY + 0.5 - cy, XX + 0.5 - cx)
        shell = (D <= Ro) & (D > Ri)
        lv = np.clip(((-np.cos(A + 0.8) + 1) * 1.6 + (D - Ri) / (Ro - Ri) * 0.8).astype(int), 0, 3)
        img[shell] = np.array(STEELR)[3 - lv[shell]]
        inside = D <= Ri
        img[inside] = c('1a2a3e')
        img[inside & (YY > cy + Ri * 0.55)] = c('2a3a50')
        img[(np.abs(D - Ro) < 0.7) | (np.abs(D - Ri) < 0.7)] = OUT
        # 두께 표시(오른쪽 벽)
        g = eob((uu - 0.5) / 0.5)
        if g > 0:
            yb = cy - 2
            rect(img, cx + Ri, yb, cx + Ri + (Ro - Ri) * g, yb + 2, c('ff8a2a'))
        # 안의 사람 두 명(작게, 숨쉬듯 움직임)
        for (ox, col) in ((-8, c('e8c8a0')), (7, c('d8b890'))):
            px = cx + ox * z; py = cy + 8 * z + 0.8 * math.sin(t * 2 + ox)
            fdisc(img, px, py - 12 * z, 3.2 * z, col)
            rect(img, px - 3 * z, py - 8 * z, px + 3 * z, py + 2 * z, c('3a6ab8'))
        # 사방에서 조이는 압력 화살표
        for q in range(12):
            a = q / 12 * 2 * math.pi
            ph = (t * 1.2 + q * 0.083) % 1
            R0 = Ro + 22 - 14 * ph
            x0, y0 = cx + R0 * math.cos(a), cy + R0 * math.sin(a)
            if y0 > 84: arrow(img, x0, y0, cx + (Ro + 3) * math.cos(a), cy + (Ro + 3) * math.sin(a), mix(c('ff8a2a'), c('0a1020'), 1 - ph), head=2)
        if uu > 0.7: ctx.text(ctx.TX['l_wall'], (cy + 3) * 1.5, (255, 138, 42), center=False, x=min(264 - text_w(ctx.TX['l_wall']), (cx + Ro + 4) * 1.5))
        ctx.text(ctx.TX['l_crew'], (cy + Ro + 5) * 1.5, (220, 226, 240))

SCENES = [(4.0, 10.0, s1), (10.0, 16.0, s2), (16.0, 22.0, s3), (22.0, 29.0, s4)]

META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'series': 'What If', 'ep': N,
        'title': f'What if you dove into the Mariana Trench? {P_PSI_R:,.0f} psi',
        'hook': f'At the bottom of the Challenger Deep, about {round(DEPTH_FT, -2):,.0f} ft ({DEPTH_M:,.0f} m) down, water presses about {P_PSI_R:,.0f} psi: over 1,000 times sea-level air pressure.',
        'body': [f'[Dark] Sunlight does not reach below about 3,300 ft (1,000 m). Mount Everest would fit in the trench with about {GAP_MI:.1f} miles of water above its peak.',
                 f'[Pressure] About 8 tons on every square inch, like a heavy truck balanced on one square inch.',
                 f'[First dive] In 1960 Don Walsh and Jacques Piccard reached it in the Trieste: 4 h 47 min down, about 20 minutes on the bottom, inside a steel sphere with 5-inch walls.',
                 f'[Life] The water is about {BOTTOM_F:.0f}°F ({BOTTOM_C:.0f}°C), yet small shrimp-like amphipods live there.',
                 'Simplified for a short video; visuals made with code for explanation.'],
        'extra_tags': ['mariana trench', 'challenger deep', 'deepest point in the ocean', 'what if you dove to the bottom of the ocean',
                       'deep sea pressure', 'trieste bathyscaphe', 'deep sea', 'ocean facts', 'what if'],
        'sources': ['Greenaway et al. 2021, Revised depth of the Challenger Deep from submersible transects (NOAA Institutional Repository, repository.library.noaa.gov/view/noaa/33477)',
                    'NOAA Ocean Exploration: How far does light travel in the ocean? (oceanexplorer.noaa.gov/facts/light-distributed.html)',
                    'Naval History and Heritage Command, H-Gram 041-6: Trieste and the first dive to the deepest part of the oceans (history.navy.mil)',
                    'UCL Culture Online: How much pressure builds at the deepest point in the ocean? (ucl.ac.uk)',
                    'Kobayashi et al. 2019, PLoS ONE: amphipod Hirondellea gigas from the Challenger Deep (pmc.ncbi.nlm.nih.gov/articles/PMC6449124)'],
        'next': 'What If #35: Betelgeuse exploded', 'bonus': f'The Trieste was so buoyant because its big hull held about 22,000 gallons of gasoline, which is lighter than water and hard to squeeze.', 'question': 'Would you go down in a sub?'},
 'ko': {'channel': 'whatif_ko', 'series': '만약에', 'ep': N,
        'title': f'마리아나 해구 바닥까지 내려가면? 수압 약 {P_BAR:,.0f}bar',
        'hook': f'챌린저 해연 바닥(약 {DEPTH_M:,.0f}m)의 압력은 약 {P_BAR:,.0f}bar, 해수면 공기 압력의 1,000배가 넘어요.',
        'body': [f'[어둠] 햇빛은 약 1,000m 아래로 들어오지 않아요. 에베레스트를 넣어도 꼭대기 위로 약 {GAP_M / 1000:.1f}km 물이 남아요.',
                 f'[압력] 손톱만 한 1cm²에 약 1.1톤이 누르는 셈이에요.',
                 '[첫 도착] 1960년 돈 월시와 자크 피카르가 트리에스테호로 도착: 하강 4시간 47분, 바닥 약 20분, 벽 두께 약 13cm(5인치) 강철 구 안에서.',
                 f'[생명] 물 온도는 약 {BOTTOM_C:.0f}°C지만 작은 새우 닮은 단각류가 살아요.',
                 '짧은 영상을 위해 단순화했어요. 그림은 설명용으로 코드로 만들었어요.'],
        'extra_tags': ['마리아나 해구', '챌린저 해연', '심해', '수압', '트리에스테', '바다 상식', '해양 과학', '만약에'],
        'sources': ['Greenaway et al. 2021 (NOAA 저장소): 챌린저 해연 깊이', 'NOAA Ocean Exploration: 바닷속 빛', '미 해군 역사 H-Gram 041-6: 트리에스테 1960', 'UCL: 가장 깊은 바다의 압력'],
        'next': '만약에 #35 베텔게우스가 폭발하면?', 'bonus': '트리에스테호의 큰 몸통엔 약 22,000갤런(약 8만 3천 L)의 휘발유가 들어 있었어요. 물보다 가볍고 잘 눌리지 않아 부력을 줬어요.', 'question': '잠수정 타고 내려가 볼래요?'},
}
