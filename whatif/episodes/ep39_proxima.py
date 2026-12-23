"""만약에 #39 — 가장 빠른 탐사선으로 가장 가까운 별에 가면? / What if we flew to the nearest star with our fastest probe?  (STYLE v2)"""
import math, numpy as np
from whatif_core import *
from kit2430 import text_w, vgrad, smooth_cols, ellipse, ell_mask, edge_of, outline_out, line, poly, mix, sparkle, OUT

N = 39
STYLE = 'v2'
# --- 사실 ---
D_LY = 4.25                       # NASA Imagine the Universe: Proxima Centauri 4.25 광년
D_KM = 40.208e12                  # 같은 쪽: 약 40,208,000,000,000 km
MI = 1.609344
D_MI = D_KM / MI
YR = 365.25 * 86400
V_PARKER_MPH = 430000.0           # NASA: 2024-12-24 근일점 약 430,000 mph
V_PARKER = V_PARKER_MPH * MI / 3600   # km/s
V_PARKER_KMH = V_PARKER_MPH * MI
V_PARKER_KMH_SHOW = round(V_PARKER_KMH, -3)   # 692,000 (반올림한 mph에서 바꾼 값이라 천 단위로)
T_PARKER = D_KM / V_PARKER / YR
V_VOY = 17.3                      # km/s, NASA Imagine (약 38,000 mph)
V_VOY_MPH = V_VOY * 3600 / MI
T_VOY = D_KM / V_VOY / YR
PYRAMID_YR = 4500                 # National Geographic: 약 4,500년 전(기원전 2550년쯤)
T_LIGHT = D_LY
STARSHOT_C = 0.2                  # Breakthrough Starshot 목표 광속 20%
T_STARSHOT = D_LY / STARSHOT_C
T_SHOW = 6600                     # 화면 반올림
FACTS = {'distance_ly': D_LY, 'distance_km': D_KM, 'distance_mi': D_MI, 'parker_kms': V_PARKER, 'parker_kmh': V_PARKER_KMH,
         'parker_years': T_PARKER, 'voyager_kms': V_VOY, 'voyager_mph': V_VOY_MPH, 'voyager_years': T_VOY, 'light_years_trip': T_LIGHT,
         'pyramid_age_years': PYRAMID_YR, 'starshot_years': T_STARSHOT, 'parker_vs_pyramid': T_PARKER / PYRAMID_YR}
CHECKS = [f'Distance 4.25 ly = 40.208e12 km = {D_MI / 1e12:.1f} trillion miles',
          f'Parker 430,000 mph = {V_PARKER_KMH:,.0f} km/h = {V_PARKER:.1f} km/s',
          f'Time = 40.208e12 km / {V_PARKER:.1f} km/s / 31,557,600 s = {T_PARKER:,.0f} years (about 6,600)',
          f'Voyager 1 at 17.3 km/s ({V_VOY_MPH:,.0f} mph): 40.208e12/17.3/31,557,600 = {T_VOY:,.0f} years (NASA: over 73,000)',
          f'6,600 / 4,500 = {T_SHOW / PYRAMID_YR:.2f}: longer than the Great Pyramid has existed',
          f'Light: 4.25 years; Starshot at 0.2c: 4.25/0.2 = {T_STARSHOT:.0f} years']

HOOK_NUM = {'en': (T_SHOW, 0), 'ko': (T_SHOW, 0)}
TX = {
 'en': dict(t1='Fly to the nearest star?', t2='{n} years', next='Weigh all ants?',
            l_sun='SUN', l_px='PROXIMA', l_ly='4.25 light-years', l_mi='trillion mi', l_parker='PARKER', l_go='KEEP GOING?',
            l_year='YEAR', l_pyr='PYRAMIDS', l_pyr2='4,500 yrs', l_light='LIGHT', l_voy='VOYAGER 1', l_unit='mph',
            l_b1='4.25 yrs', l_b2='6,600 yrs', l_b3='73,000+ yrs'),
 'ko': dict(t1='가장 가까운 별까지 가면?', t2='{n}년', next='개미 무게?',
            l_sun='태양', l_px='프록시마', l_ly='4.25광년', l_mi='조 km', l_parker='파커', l_go='계속 간다면?',
            l_year='', l_pyr='피라미드', l_pyr2='4,500년', l_light='빛', l_voy='보이저 1호', l_unit='km/h',
            l_b1='4.25년', l_b2='6,600년', l_b3='73,000년+'),
}
CAPS = {
 'en': [(0.2, 2.0, 'Longer than the pyramids have stood'), (2.0, 4.0, "Here's the trip to the nearest star"),
        (4.0, 7.0, 'Proxima Centauri is 4.25 light-years away'),
        (7.0, 10.0, f'That is about {D_MI / 1e12:.0f} trillion miles of empty space'),
        (10.0, 13.0, 'Our fastest probe, Parker, hit 430,000 mph'),
        (13.0, 16.0, 'Now imagine it kept that speed all the way'),
        (16.0, 19.0, 'The trip would still take about 6,600 years'),
        (19.0, 22.0, 'The Great Pyramid is only about 4,500 years old'),
        (22.0, 25.0, 'Even Voyager would need over 73,000 years'),
        (25.0, 28.6, "So with today's fastest probe: about 6,600 years")],
 'ko': [(0.2, 2.0, '피라미드가 서 있던 시간보다 길어요'), (2.0, 4.0, '가장 가까운 별까지 가 볼게요'),
        (4.0, 7.0, '프록시마 켄타우리까지 4.25광년'),
        (7.0, 10.0, f'약 {D_KM / 1e12:.0f}조 km의 텅 빈 우주예요'),
        (10.0, 13.0, f'가장 빠른 파커 탐사선은 시속 약 {V_PARKER_KMH_SHOW / 1e4:.0f}만 km'),
        (13.0, 16.0, '그 속도를 끝까지 유지한다고 쳐도'),
        (16.0, 19.0, '그래도 도착까지 약 6,600년 걸려요'),
        (19.0, 22.0, '대피라미드도 약 4,500년밖에 안 됐어요'),
        (22.0, 25.0, '보이저호라면 73,000년도 넘게 걸려요'),
        (25.0, 28.6, '지금 가장 빠른 탐사선으로 약 6,600년이에요')],
}
SFX = [(0.0, 'whoosh', 0.9), (1.6, 'ding', 0.5), (4.0, 'whoosh', 0.8), (6.0, 'beep', 0.5), (7.0, 'rise', 0.6),
       (10.0, 'whoosh', 0.9), (12.0, 'zap', 0.5), (13.0, 'whoosh', 0.6), (16.0, 'whoosh', 0.8), (17.5, 'tick', 0.5),
       (19.0, 'ding', 0.6), (22.0, 'whoosh', 0.8), (23.0, 'beep', 0.4), (24.0, 'beep', 0.4), (25.0, 'rumble', 0.4)]

# ---------- 그림 도구 (이 편 전용) ----------
SUNR2 = ramp('7a1a00', 'd04a00', 'ff8a10', 'ffc840', 'fff4b0')
REDR = ramp('3a0808', '8a1a10', 'd0401a', 'ff7a3a', 'ffc080')
GOLDF = ramp('5a3a08', '9a6a14', 'd8a030', 'f4d070')
SHIELD = ramp('4a4a5a', '8a8a9a', 'c8c8d4', 'f4f4f8')

def space(img, t, drift=0.0, n=110, seed=39):
    vgrad(img, smooth_cols([c('04050f'), c('0a0c24'), c('10123a')], 10), 0, 200)
    r = np.random.default_rng(seed)
    for _ in range(n):
        x, y, b, ph = r.random() * W, r.random() * 200, r.random(), r.random() * 6.28
        xx = (x - t * drift * (0.25 + b)) % W
        tw = (0.55 + 0.45 * math.sin(t * 3 + ph)) * b
        col = c('ffffff') if tw > 0.55 else (c('8a8ad0') if tw > 0.3 else c('34345e'))
        put(img, xx, y, col)
        if drift > 60 and b > 0.5:   # 빠를 때 별 줄
            line(img, xx, y, min(W - 1, xx + drift * 0.05 * b), y, col * 0.6)

def big_sun(img, cx, cy, R, t):
    dx = XX + 0.5 - cx; dy = YY + 0.5 - cy
    r = np.hypot(dx, dy); a = np.arctan2(dy, dx)
    edge = R + 1.6 * np.sin(a * 9 + t * 5) + 1.0 * np.sin(a * 17 - t * 7)
    m = r < edge
    k = np.clip(((1 - r / R) * 5.2).astype(int), 0, 4)
    col = SUNR2[k]
    gran = (np.sin(dx * 0.9 + t * 2) * np.sin(dy * 0.9 - t * 1.5) > 0.55) & (k < 4)
    col = np.where(gran[..., None], SUNR2[np.clip(k + 1, 0, 4)], col)
    img[m] = col[m]
    cor = (~m) & (r < edge + R * 0.14 + 1.5); img[cor] = img[cor] * 0.45 + SUNR2[1] * 0.55
    cor2 = (~m) & (r >= edge + R * 0.14 + 1.5) & (r < edge + R * 0.28 + 2.5); img[cor2] = img[cor2] * 0.72 + SUNR2[0] * 0.28

def red_dwarf(img, cx, cy, R, t):
    dx = XX + 0.5 - cx; dy = YY + 0.5 - cy; r = np.hypot(dx, dy)
    gl = (r < R * 2.6) & (r >= R); img[gl] = img[gl] * 0.75 + REDR[1] * 0.25
    gl2 = (r < R * 1.6) & (r >= R); img[gl2] = img[gl2] * 0.6 + REDR[2] * 0.4
    m = r < R
    X = dx / max(1, R); Y = dy / max(1, R); Z = np.sqrt(np.clip(1 - X * X - Y * Y, 0, 1))
    sh = np.clip(-X * 0.4 - Y * 0.4 + Z * 0.8, 0, 0.999)
    k = (sh * 5).astype(int)
    spots = (np.sin(dx * 1.3 + t) * np.sin(dy * 1.1 - t * 0.7) > 0.7)
    k = np.where(spots, np.maximum(k - 1, 0), k)
    img[m] = REDR[k[m]]
    if R >= 3:   # 플레어
        a0 = t * 0.8
        for q in range(3):
            aa = a0 + q * 2.1; L = R * (0.4 + 0.3 * math.sin(t * 3 + q))
            for s in range(int(L * 2)):
                put(img, cx + math.cos(aa) * (R + s * 0.5), cy + math.sin(aa) * (R + s * 0.5), REDR[3])

def parker(img, cx, cy, s=1.0, ang=0.0, glow=0.0):
    """파커 태양 탐사선: 앞쪽 흰 방열판(heat shield) + 금박 몸통 + 태양전지판 2장 + 안테나. ang = 진행 방향(라디안, 0=오른쪽)."""
    ca, sa = math.cos(ang), math.sin(ang)
    def T(dx, dy): return cx + (dx * ca - dy * sa) * s, cy + (dx * sa + dy * ca) * s
    m = np.zeros((H, W), bool)
    def P(pts, col):
        mm = poly(img, [T(*p) for p in pts], col); m[:] |= mm; return mm
    P([(-9, -3), (-1, -3), (-1, 3), (-9, 3)], GOLDF[2])                    # 몸통
    P([(-9, 1), (-1, 1), (-1, 3), (-9, 3)], GOLDF[1])
    P([(-7, -3), (-3, -3), (-4, -9), (-6, -9)], c('2a4a9a'))               # 위 패널
    P([(-7, 3), (-3, 3), (-4, 9), (-6, 9)], c('1a3a7a'))                   # 아래 패널
    for k in (-6, -4): pass
    P([(0, -8), (3, -6), (3, 6), (0, 8)], SHIELD[3])                       # 방열판(앞)
    P([(1.5, -7), (3, -6), (3, 6), (1.5, 7)], SHIELD[2])
    line(img, *T(-9, 0), *T(-13, 0), c('c8c8d4'))                          # 안테나
    outline_out(img, m, OUT)
    if glow > 0:
        x, y = T(5, 0)
        for k in range(3):
            put(img, x + k * ca, y + k * sa, mix(c('ffd27a'), c('ff8a2a'), k / 3))
        hx, hy = T(4, 0)
        ellipse(img, hx, hy, 1.5 * s, 4 * s, c('fff0c0'))

def voyager(img, cx, cy, s=1.0, t=0.0):
    """보이저: 큰 흰 접시 안테나 + 몸통 + 붐(막대) 2개."""
    m = np.zeros((H, W), bool)
    mm = ell_mask(cx, cy, 2.2 * s, 6.5 * s); img[mm] = SHIELD[3]; m |= mm
    mm2 = ell_mask(cx + 0.6 * s, cy, 1.2 * s, 5 * s); img[mm2] = SHIELD[2]
    rect(img, cx - 4 * s, cy - 1.5 * s, cx - 1 * s, cy + 1.5 * s, GOLDF[2]); m |= (XX >= cx - 4 * s) & (XX < cx - s) & (YY >= cy - 1.5 * s) & (YY < cy + 1.5 * s)
    outline_out(img, m, OUT)
    line(img, cx - 3 * s, cy, cx - 12 * s, cy - 5 * s, c('a8a8b8'))
    line(img, cx - 3 * s, cy, cx - 11 * s, cy + 6 * s, c('a8a8b8'))
    if math.sin(t * 5) > 0.5: put(img, cx - 12 * s, cy - 5 * s, c('ff5050'))

def pyramid(img, cx, base, w, h, glow=0.0):
    m1 = poly(img, [(cx - w, base), (cx, base - h), (cx + w * 0.15, base)], c('e8c070'))
    m2 = poly(img, [(cx + w * 0.15, base), (cx, base - h), (cx + w, base)], c('b08040'))
    for k in range(1, int(h / 3)):   # 돌 줄
        y = base - k * 3; f = k * 3 / h
        line(img, cx - w * (1 - f) + 1, y, cx + w * 0.15 * (1 - f), y, c('c8a050'))
        line(img, cx + w * 0.15 * (1 - f) + 1, y, cx + w * (1 - f) - 1, y, c('8a6030'))
    outline_out(img, m1 | m2, OUT)
    if glow > 0: sparkle(img, cx, base - h - 2, glow * 9, V2_YELLOW)

def dash(img, x0, y0, x1, y1, col, ph=0.0, on=3, off=3):
    n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    for i in range(n):
        if (i + int(ph)) % (on + off) < on:
            u = i / max(1, n - 1); put(img, x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, col)

# ---------- 장면 ----------
def fly(ctx, cy=128, sc=1.6):
    img, th = ctx.img, ctx.th
    space(img, th, drift=140)
    red_dwarf(img, 150 + 2 * math.sin(th), cy - 18, 5 + 0.5 * math.sin(th * 3), th)
    # 뒤로 흐르는 빛 꼬리
    r = np.random.default_rng(5)
    for i in range(14):
        y = cy + (r.random() - 0.5) * 12; L = 8 + r.random() * 20; x = 70 - ((th * 120 + r.random() * 90) % 90)
        line(img, x, y, x + L * 0.5, y, mix(c('ff8a2a'), c('10123a'), r.random() * 0.6))
    bob = 2 * math.sin(th * 2.6)
    parker(img, 78, cy + bob, sc * (1 + 0.03 * ctx.kp), -0.12, glow=1.0)

def hook_art(ctx):
    fly(ctx, 132, 1.8)

def cta_art(ctx):
    fly(ctx, 112, 1.4)

def s1(ctx):  # 4~10: 태양계에서 줌아웃 → 프록시마까지 4.25광년, 거리 카운터
    img, u, t = ctx.img, ctx.u, ctx.t
    space(img, t, drift=3)
    z = ease(u / 2.6)
    sx = 90 - 70 * z; sy = 130
    R = 26 * (1 - z) + 4
    for k, (orb, col) in enumerate(((0.39, 'b8b0a0'), (0.72, 'e8c890'), (1.0, '4a90e0'), (1.52, 'd06a3a'), (5.2, 'd8b890'), (9.5, 'e8d8a8'))):
        rr = (R + 6 + orb * 9) * (1 - z * 0.92) + orb * 1.2
        if rr > 2:
            for q in range(0, 360, 4):
                a0 = math.radians(q)
                put(img, sx + rr * math.cos(a0), sy + rr * 0.35 * math.sin(a0), c('2a2c5a'))
            a = t * (1.4 / (orb ** 0.6)) + k
            ellipse(img, sx + rr * math.cos(a), sy + rr * 0.35 * math.sin(a), 1.5 if orb > 4 else 1, 1.5 if orb > 4 else 1, c(col))
    big_sun(img, sx, sy, R, t)
    ctx.text(ctx.TX['l_sun'], (sy + R + 6) * 1.5, V2_YELLOW, center=False, x=max(4, sx * 1.5 - 12))
    if u > 2.0:
        g = eob((u - 2.0) / 1.0)
        px = 160
        dash(img, sx + 6, sy, sx + 6 + (px - 8 - sx - 6) * g, sy, c('ff8a2a'), ph=-t * 12)
        if g > 0.8:
            red_dwarf(img, px, sy, 4 + 0.3 * math.sin(t * 4), t)
            ctx.text(ctx.TX['l_px'], (sy + 10) * 1.5, (255, 138, 42), center=False, x=min(262 - text_w(ctx.TX['l_px']), px * 1.5 - text_w(ctx.TX['l_px']) / 2))
            ctx.text(ctx.TX['l_ly'], (sy - 18) * 1.5, WHITE)
    if u > 3.0:   # 빛 한 줄기가 지나감 + 거리 카운터
        q = ((u - 3.0) / 1.5) % 1
        lx = sx + 6 + (160 - 14 - sx) * q
        for k in range(6): put(img, lx - k, sy, mix(c('fff4b0'), c('10123a'), k / 6))
        v = (D_MI if ctx.L == 'en' else D_KM) / 1e12 * eob((u - 3.0) / 2.2)
        s = f'{v:,.1f} ' + ctx.TX['l_mi'] if ctx.L == 'en' else f'{v:,.1f}' + ctx.TX['l_mi']
        ctx.text(s, 222, V2_YELLOW, 2)

def s2(ctx):  # 10~16: 태양 곁을 스치는 파커 → 바깥으로 방향 틀기
    img, u, t = ctx.img, ctx.u, ctx.t
    space(img, t, drift=10 + 60 * ease((u - 3) / 2))
    big_sun(img, -30 + 10 * ease(u / 6), 132, 70, t)
    r = np.random.default_rng(3)   # 태양풍 입자
    for i in range(40):
        a = (r.random() - 0.5) * 1.6; sp = 40 + r.random() * 40; ph = r.random() * 3
        d = 72 + ((t * sp + ph * 40) % 140)
        put(img, -30 + d * math.cos(a), 132 + d * math.sin(a), c('ffd27a') * (0.4 + 0.5 * r.random()))
    if u < 3.0:   # 근일점을 휙 도는 호
        a = -1.1 + 2.0 * ease(u / 3.0)
        px, py = -30 + 92 * math.cos(a), 132 + 92 * math.sin(a) * 0.55
        for k in range(1, 16):
            ak = a - k * 0.05; put(img, -30 + 92 * math.cos(ak), 132 + 92 * math.sin(ak) * 0.55, mix(c('ff8a2a'), c('10123a'), k / 16))
        parker(img, px, py, 2.0, a + math.pi / 2 * 0.9, glow=1.0)
        v = (V_PARKER_MPH if ctx.L == 'en' else V_PARKER_KMH_SHOW) * eob(u / 2.4)
        ctx.text(f'{v:,.0f} ' + ctx.TX['l_unit'], 222, V2_YELLOW, 2)
        ctx.text(ctx.TX['l_parker'], (py - 36) * 1.5, WHITE, center=False, x=max(4, px * 1.5 - 20))
    else:
        w = u - 3.0
        px = 70 + 30 * ease(w / 1.5) + 4 * math.sin(t * 2); py = 130 - 6 * ease(w / 1.5)
        dash(img, px + 14, py, 176, py - 20, c('ff8a2a'), ph=-t * 14)
        red_dwarf(img, 170, py - 22, 3, t)
        parker(img, px, py, 2.0, -0.15, glow=1.0)
        ctx.text(ctx.TX['l_go'], 136, V2_YELLOW, center=False, x=150)
        v = V_PARKER_MPH if ctx.L == 'en' else V_PARKER_KMH_SHOW
        ctx.text(f'{v:,.0f} ' + ctx.TX['l_unit'], 222, V2_YELLOW, 2)

def s3(ctx):  # 16~22: 6,600년 여정 막대 + 4,500년 피라미드
    img, u, t = ctx.img, ctx.u, ctx.t
    space(img, t, drift=6)
    # 사막 지평선
    vgrad(img, smooth_cols([c('3a2a40'), c('6a4a50'), c('a8785a')], 6), 140, 180)
    rect(img, 0, 172, W, 200, c('c89a5a'))
    for k in range(8):
        x = (k * 31 - t * 6) % 220 - 20
        line(img, x, 174 + k % 3 * 3, x + 10, 174 + k % 3 * 3, c('a87a42'))
    X0, X1, Y = 16, 164, 100
    yr = T_SHOW * ease(u / 5.6)
    rect(img, X0, Y - 2, X1, Y + 3, c('1a1c44')); outline_out(img, (XX >= X0) & (XX < X1) & (YY >= Y - 2) & (YY < Y + 3), OUT)
    xp = X0 + (X1 - X0) * yr / T_SHOW
    rect(img, X0, Y - 1, xp, Y + 2, c('ff8a2a')); rect(img, X0, Y + 1, xp, Y + 2, c('c0601a'))
    big_sun(img, X0 - 2, Y, 5, t)
    red_dwarf(img, X1 + 4, Y, 4, t)
    parker(img, xp, Y - 9 + 1.5 * math.sin(t * 3), 0.9, 0.0, glow=1.0)
    for k in range(5):   # 모래바람
        x = (k * 47 + t * 40) % 200 - 10; y = 150 + k * 4
        line(img, x, y, x + 6, y, c('d8b070'))
    xpy = X0 + (X1 - X0) * PYRAMID_YR / T_SHOW
    for y in range(Y + 4, 140, 2): put(img, xpy, y, V2_YELLOW)
    passed = yr >= PYRAMID_YR
    g = eob((u - 2.6) / 0.6)
    if g > 0:
        pyramid(img, xpy, 172, 22 * g + 1, 26 * g + 1, glow=t if passed else 0)
        pyramid(img, xpy - 34, 172, 12 * g + 1, 14 * g + 1)
        ctx.text(ctx.TX['l_pyr2'], 214, V2_YELLOW, center=False, x=max(4, xpy * 1.5 - 70))
    lbl = (ctx.TX['l_year'] + ' ' if ctx.L == 'en' else '') + f'{yr:,.0f}' + ('' if ctx.L == 'en' else '년')
    ctx.text(lbl, 160, WHITE, 2)

def s4(ctx):  # 22~29: 빛 / 파커 / 보이저 막대 비교
    img, u, t = ctx.img, ctx.u, ctx.t
    space(img, t, drift=36)
    items = [(ctx.TX['l_light'], ctx.TX['l_b1'], T_LIGHT, c('fff0a0')), (ctx.TX['l_parker'], ctx.TX['l_b2'], T_PARKER, c('ff8a2a')),
             (ctx.TX['l_voy'], ctx.TX['l_b3'], T_VOY, c('7fe8ff'))]
    vmax = T_VOY
    for i, (nm, val, v, col) in enumerate(items):
        y = 92 + i * 22
        g = eob((u - 0.2 - i * 0.7) / 0.6)
        if g <= 0: continue
        L = max(2, 150 * v / vmax * g)
        rect(img, 14, y, 14 + L, y + 8, col); rect(img, 14, y + 6, 14 + L, y + 8, col * 0.6)
        outline_out(img, (XX >= 14) & (XX < 14 + L) & (YY >= y) & (YY < y + 8), OUT)
        if L > 8:   # 막대 위를 지나가는 반짝 띠
            hx = 14 + ((t * 60 + i * 37) % (L + 20)) - 10
            for k in range(3):
                xx = int(hx + k)
                if 14 <= xx < 14 + L: img[y:y + 6, xx] = mix(img[y, xx], c('ffffff'), 0.6 - k * 0.15)
        ctx.text(nm + '  ' + val, (y - 12) * 1.5, tuple(int(q) for q in col), center=False, x=21)
        if i == 1: parker(img, 14 + L + 7, y + 4, 0.7, 0.0, glow=1.0)
        if i == 2: voyager(img, 14 + L - 4 + 2 * math.sin(t * 2), y + 4 + 1.5 * math.sin(t * 1.3), 0.9, t)
        if i == 0:
            for k in range(4): put(img, 14 + L + 3 + ((t * 30 + k * 6) % 20), y + 4, col)
    big_sun(img, 8, 170, 5, t); red_dwarf(img, 172, 170, 3.5, t)
    dash(img, 16, 170, 166, 170, c('3a3c7a'), ph=-t * 8)
    q = (u / 7.0) % 1; parker(img, 18 + 140 * q, 170, 0.6, 0.0, glow=1.0)
    if u > 3.0:   # 끝: 결론 숫자가 부드럽게 커짐
        sc = 2
        ctx.text(f'{T_SHOW:,.0f}' + (' years' if ctx.L == 'en' else '년'), 222, V2_YELLOW, sc)

SCENES = [(4.0, 10.0, s1), (10.0, 16.0, s2), (16.0, 22.0, s3), (22.0, 29.0, s4)]
THUMB_T = 2.0

SRC_EN = ['NASA Imagine the Universe: the nearest star (Proxima Centauri 4.25 ly, Voyager 1 at 17.3 km/s needs over 73,000 years)',
          'NASA Science (Dec 2024): Parker Solar Probe closest pass, about 430,000 mph',
          'NASA JPL Photojournal: Voyager 1 heading toward Gliese 445 (about 40,000 years)',
          'National Geographic: Great Pyramid built about 4,500 years ago',
          'Scientific American: Breakthrough Starshot (20% light speed, about 20 years)']
SRC_KO = ['NASA Imagine the Universe: 가장 가까운 별(프록시마 4.25광년, 보이저 1호 초속 17.3 km면 73,000년 이상)',
          'NASA Science(2024년 12월): 파커 태양 탐사선 최근접 통과, 약 430,000 mph(약 시속 692,000 km)',
          'NASA JPL: 보이저 1호는 글리제 445 쪽으로(약 4만 년)',
          '내셔널 지오그래픽: 대피라미드 약 4,500년 전',
          'Scientific American: 브레이크스루 스타샷(광속 20%, 약 20년)']
META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'series': 'What If', 'ep': N,
        'title': 'How long to fly to the nearest star? 6,600 years',
        'hook': f'Even at Parker Solar Probe\'s record 430,000 mph, reaching Proxima Centauri would take about {T_SHOW:,} years.',
        'body': [f'[Distance] Proxima Centauri, the nearest star to the Sun, is 4.25 light-years away: about {D_MI / 1e12:.0f} trillion miles.',
                 f'[Fastest probe] Parker Solar Probe hit about 430,000 mph near the Sun in Dec 2024. It can\'t actually leave the solar system; this assumes it kept that speed the whole way: about {T_SHOW:,} years.',
                 '[For scale] The Great Pyramid is about 4,500 years old. Voyager 1 (about 38,700 mph) would need over 73,000 years, and it is not even headed there.',
                 '[Future] Laser light sails like Breakthrough Starshot aim for 20% of light speed: about 20 years. Simplified for a short video; visuals made with code for explanation.'],
        'extra_tags': ['nearest star', 'proxima centauri', 'how long to get to the nearest star', 'parker solar probe', 'voyager 1',
                       'light year', 'interstellar travel', 'space', 'astronomy'],
        'sources': SRC_EN,
        'next': 'What If #40: All the ants on Earth on a scale', 'bonus': 'Light makes the same trip in 4.25 years.',
        'question': 'Would you board a 6,600-year ship?'},
 'ko': {'channel': 'whatif_ko', 'series': '만약에', 'ep': N,
        'title': '가장 가까운 별까지 얼마나 걸릴까? 6,600년',
        'hook': f'가장 빠른 파커 태양 탐사선 속도로도 프록시마 켄타우리까지 약 {T_SHOW:,}년이 걸려요.',
        'body': [f'[거리] 태양에서 가장 가까운 별 프록시마 켄타우리는 4.25광년, 약 {D_KM / 1e12:.0f}조 km 떨어져 있어요.',
                 f'[가장 빠른 탐사선] 파커 탐사선은 2024년 12월 태양 곁에서 시속 약 {V_PARKER_KMH_SHOW:,.0f}km를 냈어요. 실제로는 태양계를 못 떠나지만 그 속도를 끝까지 유지한다고 치면 약 {T_SHOW:,}년.',
                 '[비교] 대피라미드는 약 4,500년 전. 보이저 1호(초속 약 17km)라면 73,000년 넘게 걸리고, 그쪽으로 가고 있지도 않아요.',
                 '[미래] 브레이크스루 스타샷 같은 빛 돛은 광속 20%, 약 20년을 목표로 해요. 짧은 영상을 위해 단순화했어요. 그림은 설명용으로 코드로 만들었어요.'],
        'extra_tags': ['프록시마 켄타우리', '가장 가까운 별', '파커 탐사선', '보이저 1호', '광년', '성간 여행', '우주 과학', '우주', '천문학'],
        'sources': SRC_KO,
        'next': '만약에 #40 지구의 개미를 다 저울에 올리면?', 'bonus': '빛은 같은 길을 4.25년 만에 가요.',
        'question': '6,600년짜리 우주선, 타 볼래요?'},
}
