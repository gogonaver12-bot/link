"""만약에 #44 — 1859년 캐링턴 태양 폭풍이 오늘 오면? / What if the 1859 Carrington solar storm hit today?  (STYLE v2)"""
import math, numpy as np
from whatif_core import *
from kit2430 import vgrad, smooth_cols, stars, ellipse, glow_disc, sparkle, mix, poly, line, shade_ball, OUT
import render_whatif as rw

N = 44
STYLE = 'v2'
# --- 사실 ---
AU_KM = 149597870.7          # km, 1 AU (IAU)
TRANSIT_H = 17.6             # h, 플레어 시작 → 지자기 폭풍 시작 (Lloyd's 2013 / Cliver & Svalgaard 2004)
V_KMS = AU_KM / (TRANSIT_H * 3600)            # 평균 속도
V_MPH = V_KMS * 3600 * MPH
SLOW_DAYS = (2, 4)           # 느린 CME는 며칠 (NOAA SWPC: 'several days')
COST_LO, COST_HI = 0.6, 2.6  # 조 달러, 미국 (Lloyd's/AER 2013)
POP_LO, POP_HI = 20, 40      # 백만 명, 미국 장기 정전 위험 인구 (Lloyd's 2013)
OUT_DAYS_MIN = 16            # 정전 기간 16일 ~ 1-2년 (Lloyd's 2013)
DST_1859, DST_2024 = -900.0, -351.0          # nT (USGS geomagnetism, May 10 2024 page)
DST_RATIO = DST_1859 / DST_2024
CUBA_LAT = 22.0
FACTS = {'avg_speed_kms': V_KMS, 'avg_speed_mph': V_MPH, 'transit_h': TRANSIT_H, 'cost_trillion_usd': (COST_LO, COST_HI),
         'people_million': (POP_LO, POP_HI), 'outage_min_days': OUT_DAYS_MIN, 'dst_ratio_1859_vs_2024': DST_RATIO}
CHECKS = [f'Average CME speed = 149,597,871 km / (17.6 h * 3600 s) = {V_KMS:,.0f} km/s = {V_MPH / 1e6:.1f} million mph',
          f'Fastest CMEs reach Earth in 15-18 h (NOAA SWPC); 17.6 h is in that range; slower ones take several days',
          f'Storm strength by Dst: 1859 about -900 nT vs May 2024 -351 nT (USGS) -> {DST_RATIO:.2f}x, i.e. more than twice',
          f"Lloyd's 2013: US cost $0.6-2.6 trillion, 20-40 million people at risk, outages 16 days to 1-2 years",
          'Aurora reports in 1859 reached Cuba (~22 N), Jamaica (~18 N), Hawaii (~20 N): NASA 2008 / NOAA']

HOOK_NUM = {'en': (COST_HI, 1), 'ko': (COST_HI, 1)}
TX = {
 'en': dict(t1='What if the 1859 storm hit now?', t2='${n} trillion', next='Saturn in a tub?',
            l_sun='SUN', l_earth='EARTH', l_h='{h:.1f} h', l_cuba='CUBA', l_hawaii='HAWAII', l_key='TELEGRAPH',
            l_bat='BATTERY OFF', l_tr='TRANSFORMER', l_pop='20-40M PEOPLE'),
 'ko': dict(t1='1859년 태양 폭풍이 오늘 오면?', t2='{n}조 달러', next='토성을 물에?',
            l_sun='태양', l_earth='지구', l_h='{h:.1f}시간', l_cuba='쿠바', l_hawaii='하와이', l_key='전신기',
            l_bat='배터리 끔', l_tr='변압기', l_pop='2천만~4천만 명'),
}
CAPS = {
 'en': [(0.2, 2.0, 'Up to this much damage in the US alone'), (2.0, 4.0, "Here's what happened in 1859"),
        (4.0, 7.0, 'September 1, 1859: a blinding white flash on the Sun'),
        (7.0, 10.0, f'Its blast hit Earth in just {TRANSIT_H} hours, not days'),
        (10.0, 13.0, 'Auroras glowed over Cuba, Jamaica and Hawaii'),
        (13.0, 16.0, 'More than twice as strong as the May 2024 storm'),
        (16.0, 19.0, 'Telegraph lines threw sparks and shocked operators'),
        (19.0, 22.0, 'Some kept working with their batteries unplugged'),
        (22.0, 25.0, 'Today, surges could burn out big grid transformers'),
        (25.0, 28.6, f'Leaving {POP_LO}-{POP_HI} million Americans without power for weeks or longer')],
 'ko': [(0.2, 2.0, '최대 이만큼, 미국에서만 생길 피해'), (2.0, 4.0, '1859년에 무슨 일이 있었을까요'),
        (4.0, 7.0, '그해 가을, 태양에서 눈부신 하얀 섬광이 번쩍'),
        (7.0, 10.0, f'플라스마 구름이 겨우 {TRANSIT_H}시간 만에 지구 도착'),
        (10.0, 13.0, '쿠바, 자메이카, 하와이 하늘에도 오로라'),
        (13.0, 16.0, '2024년 5월 폭풍보다 2배 넘게 강했어요'),
        (16.0, 19.0, '전신선에 불꽃이 튀고 기사들이 감전됐어요'),
        (19.0, 22.0, '배터리를 빼도 전신이 오간 곳도 있었어요'),
        (22.0, 25.0, '오늘이라면 큰 변압기가 타 버릴 수 있어요'),
        (25.0, 28.6, '미국에서 2천만~4천만 명이 몇 주 이상 정전될 수 있어요')],
}
SFX = [(0.0, 'rise', 0.8), (1.6, 'zap', 0.5), (4.0, 'whoosh', 0.7), (4.5, 'boom', 0.7), (5.5, 'rise', 0.6), (9.0, 'zap', 0.7),
       (10.0, 'whoosh', 0.8), (11.0, 'ding', 0.5), (14.0, 'beep', 0.4), (16.0, 'whoosh', 0.8), (16.5, 'zap', 0.6), (17.5, 'zap', 0.5),
       (19.0, 'tick', 0.6), (19.5, 'tick', 0.6), (20.0, 'tick', 0.6), (22.0, 'whoosh', 0.8), (23.0, 'boom', 0.8), (25.0, 'rumble', 0.6)]

# ---------- 그림 도구 ----------
SKYN = smooth_cols([c('03040e'), c('08102a'), c('0e1840')], 10)
AURC = [c('0c4a36'), c('1aa064'), c('4af094'), c('b8ffd0')]
AURTOP = c('c8407a')

def aurora_sky(img, t, y0, y1, k=1.0, seed=3, x_off=0.0):
    """하늘 오로라 커튼: 세로 줄 묶음, 3~4단계 밝기, 아래로 흐려짐. k = 세기 0~1."""
    if k <= 0: return
    r = np.random.default_rng(seed); ph = r.random(4) * 6.28
    for x in range(W):
        xs = x + x_off
        top = y0 + 6 * math.sin(xs * 0.06 + t * 0.9 + ph[0]) + 4 * math.sin(xs * 0.17 - t * 1.6 + ph[1])
        hgt = (y1 - y0) * (0.45 + 0.35 * math.sin(xs * 0.045 + t * 0.7 + ph[2]))
        br = 0.55 + 0.45 * math.sin(xs * 0.23 - t * 3.2 + ph[3])
        if (int(xs) + int(t * 12)) % 4 == 0: br = min(1, br + 0.35)
        a = k * br
        if a < 0.12: continue
        for y in range(int(top) - 3, int(top + hgt)):
            if not (0 <= y < H): continue
            if y < top:
                col, aa = AURTOP, 0.45 * a
            else:
                f = (y - top) / max(1, hgt)
                lev = 3 if f < 0.08 else (2 if f < 0.35 else (1 if f < 0.7 else 0))
                col, aa = AURC[lev], a * (0.95 - 0.6 * f)
            img[y, x] = img[y, x] * (1 - aa) + col * aa

def sun_disc(img, cx, cy, R, t, flare=0.0):
    sun(img, cx, cy, R, t)
    for (dx, dy, s) in ((0.45, -0.2, 3), (0.55, 0.05, 2), (0.38, 0.18, 2)):    # 흑점 무리
        x, y = cx + R * dx, cy + R * dy
        ellipse(img, x, y, s + 1, s, c('7a2a00')); ellipse(img, x, y, s - 0.5, s - 1, c('2a0a00'))
    if flare > 0:
        x, y = cx + R * 0.48, cy - R * 0.05
        glow_disc(img, x, y, 10 + 18 * flare, c('ffffff'), min(1, flare))
        for k in range(8):
            a = k / 8 * 6.28 + t
            line(img, x, y, x + math.cos(a) * 26 * flare, y + math.sin(a) * 26 * flare, c('fff8e0'))

CMEC = [c('5a1a10'), c('e0401a'), c('ff7a1a'), c('ffb43a'), c('fff4c0')]
def cme(img, sx, sy, front, t, a=1.0, seed=7, spread=0.75):
    """태양(sx,sy)에서 front(x)까지 퍼지는 플라스마 구름: 울퉁불퉁한 앞 껍질(4단계) + 안쪽 줄무늬 + 입자."""
    if a <= 0 or front <= sx + 4: return
    rf = front - sx
    dx = XX + 0.5 - sx; dy = (YY + 0.5 - sy) / 0.95
    d = np.hypot(dx, dy); q = np.arctan2(dy, dx)
    edge = rf + 3.0 * np.sin(q * 9 + t * 4) + 2.0 * np.sin(q * 17 - t * 6) - rf * 0.10 * (q / spread) ** 2
    cone = np.abs(q) < spread * (1 + 0.05 * np.sin(t * 3))
    thick = 4 + rf * 0.05
    f = (edge - d) / thick
    m = cone & (f >= 0)
    lev = np.where(f < 0.18, 4, np.where(f < 0.45, 3, np.where(f < 0.8, 2, np.where(f < 1.4, 1, -1))))
    streak = (np.sin(q * 40 + np.sin(d * 0.15 - t * 3) * 2) > 0.55) & (f >= 1.4) & (d > rf * 0.25)
    for k, al in ((4, 1.0), (3, 0.92), (2, 0.7), (1, 0.32)):
        mk = m & (lev == k); aa = al * a
        img[mk] = img[mk] * (1 - aa) + CMEC[k] * aa
    ms = m & streak; img[ms] = img[ms] * (1 - 0.28 * a) + CMEC[1] * 0.28 * a
    r = np.random.default_rng(seed)
    for i in range(50):
        qq = (r.random() - 0.5) * 2 * spread * 0.9; sp = 0.4 + 0.6 * r.random()
        rr = ((r.random() + t * sp * 0.5) % 1.0) * rf * 0.95
        put(img, sx + rr * math.cos(qq), sy + rr * math.sin(qq) * 0.95, CMEC[3] if i % 3 else CMEC[4])

def magnetosphere(img, ex, ey, R, squeeze=0.0, t=0.0):
    """지구 자기장 경계(태양 쪽 활 모양 점선)."""
    for k, rr in enumerate((R * 1.9, R * 2.5)):
        rr = rr * (1 - 0.35 * squeeze)
        for q in np.arange(-1.2, 1.21, 0.05):
            if (int(q * 40 + t * 8) + k) % 3 == 0: continue
            put(img, ex - rr * math.cos(q), ey + rr * math.sin(q) * 1.15, c('5a8ae0') if k == 0 else c('34508a'))

def earth_small(img, cx, cy, R, rot, t, glow=0.0):
    globe(img, cx, cy, R, rot, t=t)
    if glow > 0:  # 극지방 오로라 고리
        for q in np.arange(0, 6.28, 0.12):
            for s, yy in ((1, -0.78), (-1, 0.80)):
                x = cx + R * 0.55 * math.cos(q); y = cy + R * yy + R * 0.12 * math.sin(q)
                if math.sin(q) > -0.2 or s < 0:
                    put(img, x, y, mix(img[int(y) % H, int(x) % W], c('7affb0'), glow))

def space(img, t, seed=44):
    vgrad(img, smooth_cols([c('050616'), c('0a0e2c'), c('10143e')], 10), 0, H)
    stars(img, t, 70, seed=seed)

# ---------- 밤 지구(오로라 띠) ----------
LAND = rw.LAND
OCN = ramp('040a1c', '071430', '0c1e44', '12285a', '1a3470')
LNDN = ramp('0a1210', '121e18', '1a2a20', '24382a', '30483a')
def night_tex(L0, t):
    def f(lat, lon, v, X, Y):
        ty = np.clip(((90 - lat) * 2).astype(int), 0, rw.TXH - 1); tx = np.clip(((lon + 180) * 2).astype(int), 0, rw.TXW - 1)
        land = LAND[ty, tx]
        col = OCN[np.clip(v, 0, 4)].copy(); col[land] = LNDN[np.clip(v[land], 0, 4)]
        lights = land & (((ty * 7 + tx * 13) % 17) == 0) & (np.abs(lat) < 60)
        col[lights] = c('ffd27a')
        for sgn in (1, -1):
            d = sgn * lat - (L0 + 2.5 * np.sin(np.radians(lon * 5) + t * 2.2))
            for lo, hi, cc, a in ((-1.5, 0, AURTOP, 0.5), (0, 1.5, AURC[3], 0.9), (1.5, 3.5, AURC[2], 0.85), (3.5, 6.5, AURC[1], 0.75), (6.5, 8.5, AURC[0], 0.6)):
                m = (d >= lo) & (d < hi)
                col[m] = col[m] * (1 - a) + cc * a
        return col
    return f

def night_globe(img, cx, cy, R, rot, L0, t):
    from wlib1723 import sphere
    sphere(img, cx, cy, R, rot, night_tex(L0, t), light=(-0.3, -0.2, 0.9), rim=c('3a6ac8'), halo=c('1a3a7a'), ambient=0.35)

def gproj(lat, lon, rot, cx, cy, R):
    la, lo = math.radians(lat), math.radians(lon - rot)
    return cx + math.cos(la) * math.sin(lo) * R, cy - math.sin(la) * R, math.cos(la) * math.cos(lo) > 0

# ---------- 장면 ----------
def hook_like(ctx, cy=128, scale=1.0):
    img, th = ctx.img, ctx.th
    space(img, th)
    sx, R = -14, 46 * scale
    ph = (th % 2.0) / 2.0
    sun_disc(img, sx, cy, R, th, flare=max(0, 1 - ph * 6) * 0.9)
    ex, er = 150, 15 * scale
    front = sx + R + 4 + ph * (ex - er - sx - R - 2)
    hit = ease((ph - 0.82) / 0.12)
    magnetosphere(img, ex, cy, er, squeeze=hit * (1 - ease((ph - 0.95) / 0.05)), t=th)
    cme(img, sx, cy, front, th, a=1.0 - 0.6 * hit)
    earth_small(img, ex, cy, er * (1 + 0.04 * ctx.kp), 60 + th * 25, th, glow=hit)

def hook_art(ctx):
    hook_like(ctx)

def cta_art(ctx):
    hook_like(ctx)

def s1(ctx):  # 4~10: 플레어 → 17.6시간 만에 도착
    img, u, t = ctx.img, ctx.u, ctx.t
    space(img, t, 9)
    z = 1 + 0.08 * ease(u / 6)
    sx, cy, R = -18, 130, 50 * z
    fl = ease((u - 0.3) / 0.2) * (1 - ease((u - 0.9) / 1.0))
    sun_disc(img, sx, cy, R, t, flare=fl)
    ex, er = 156, 13
    p = ease((u - 1.0) / 4.4)
    front = sx + R + 2 + p * (ex - er - 4 - sx - R)
    arrive = ease((u - 5.3) / 0.3)
    magnetosphere(img, ex, cy, er, squeeze=arrive, t=t)
    if u > 0.9: cme(img, sx, cy, front, t, a=min(1, (u - 0.9) / 0.3) * (1 - 0.5 * arrive), spread=0.62)
    earth_small(img, ex, cy, er, 80 + t * 25, t, glow=arrive)
    # 시계 + 시간 표시
    hrs = TRANSIT_H * p
    ctx.text(ctx.tx('l_h', h=hrs), 124, V2_ORANGE if p >= 1 else WHITE, 2)
    ctx.text(ctx.TX['l_sun'], 238, V2_YELLOW, center=False, x=12)
    ew = len(ctx.TX['l_earth']) * (8 if ctx.L == 'en' else 16)
    ctx.text(ctx.TX['l_earth'], 238, (150, 200, 255), center=False, x=ex * 1.5 - ew / 2)

def s2(ctx):  # 10~16: 열대까지 내려온 오로라 + 2024년과 세기 비교
    img, u, t = ctx.img, ctx.u, ctx.t
    space(img, t, 13)
    rot = -100 + 5 * u
    cx, cy, R = 62, 128, 46 * (1 + 0.04 * ease(u / 3))
    L0 = 62 - (62 - CUBA_LAT) * ease((u - 0.2) / 2.4)
    night_globe(img, cx, cy, R, rot, L0, t)
    for (lat, lon, key) in ((22.0, -79.5, 'l_cuba'), (19.9, -155.6, 'l_hawaii')):
        x, y, vis = gproj(lat, lon, rot, cx, cy, R)
        if vis and u > 2.0:
            blink = int(t * 4) % 2 == 0
            rect(img, x - 1, y - 1, x + 2, y + 2, c('ff4a4a') if blink else c('ffffff'))
            s = ctx.TX[key]; w = len(s) * (8 if ctx.L == 'en' else 16)
            ctx.text(s, y * 1.5 - 22, WHITE, center=False, x=max(4, x * 1.5 - w / 2))
    if u > 2.6:  # 세기 비교 막대 (Dst 크기)
        g = eob((u - 2.6) / 0.6); g2 = eob((u - 3.2) / 0.9)
        base = 172; full = 74
        for (x0, val, col, lab, gg) in ((122, abs(DST_2024), c('6aa8ee'), '2024', g), (148, abs(DST_1859), c('ff8a2a'), '1859', g2)):
            h = int(full * val / abs(DST_1859) * gg)
            rect(img, x0 - 1, base - h - 1, x0 + 19, base + 1, OUT)
            rect(img, x0, base - h, x0 + 18, base, col); rect(img, x0 + 13, base - h, x0 + 18, base, col * 0.7)
            rect(img, x0, base - h, x0 + 18, base - h + 2, mix(col, c('ffffff'), 0.5))
            if gg > 0.2: ctx.text(lab, (base - h - 13) * 1.5, WHITE, center=False, x=x0 * 1.5 + 4)
        if g2 > 0.95:
            ctx.text('2x+', (base - int(full * abs(DST_2024) / abs(DST_1859)) - 30) * 1.5 + 2 * math.sin(t * 6), V2_ORANGE, 1, center=False, x=122 * 1.5 + 2)

WOODR = ramp('3a2010', '5a3418', '7a4a22', '9a6230')
BRASS = ramp('5a3a08', '9a6a18', 'd0a030', 'ffe080')
def telegraph_key(img, cx, by, tilt, t, s=1.7):
    """전신 키: 나무 받침 + 놋쇠 막대 + 검은 손잡이. tilt>0 = 눌림. s = 크기."""
    def R(x0, y0, x1, y1, col): rect(img, cx + x0 * s, by + y0 * s, cx + x1 * s, by + y1 * s, col)
    R(-27, -9.5, 27, 1, OUT); R(-26, -8.5, 26, 0, WOODR[2]); R(-26, -8.5, 26, -6.5, WOODR[3]); R(-26, -2, 26, 0, WOODR[1])
    R(-20, -5, -16, -3, BRASS[1]); R(16, -5, 20, -3, BRASS[1])                      # 나사
    R(-1, -14, 5, -8.5, OUT); R(0, -13.5, 4, -8.5, BRASS[1]); R(0, -13.5, 2, -8.5, BRASS[2])
    px, py = cx + 2 * s, by - 13 * s
    a = -0.07 + 0.09 * tilt
    for q in np.arange(-24 * s, 22 * s, 0.5):
        x, y = px + q * math.cos(a), py + q * math.sin(a)
        put(img, x, y - 2, OUT); put(img, x, y - 1, BRASS[3]); put(img, x, y, BRASS[2]); put(img, x, y + 1, BRASS[2]); put(img, x, y + 2, BRASS[1]); put(img, x, y + 3, OUT)
    kx, ky = px + 22 * s * math.cos(a), py + 22 * s * math.sin(a)
    ellipse(img, kx, ky - 3, 7, 4, c('1a1a22'), outline=OUT); rect(img, kx - 4, ky - 6, kx - 1, ky - 5, c('6a6a7a'))
    cx0, cy0 = px - 22 * s * math.cos(a), py - 22 * s * math.sin(a)          # 접점(왼쪽)
    R(-24.5, -11, -20.5, -8.5, BRASS[0])
    return cx0, cy0 + 4, kx, ky - 3

def s3(ctx):  # 16~22: 전신기 불꽃, 배터리 빼도 작동
    img, u, t = ctx.img, ctx.u, ctx.t
    z = 1 + 0.06 * ease(u / 6)
    # 창밖: 밤하늘 오로라 + 전신주
    vgrad(img, SKYN, 0, H)
    stars(img, t, 40, seed=5, ymax=112)
    aurora_sky(img, t, 82, 110, k=0.95, x_off=t * 6)
    rect(img, 0, 106, W, 114, c('0a0e1c'))
    for k, px in enumerate((30 - u * 3, 96 - u * 3, 162 - u * 3)):
        rect(img, px, 88, px + 2, 112, c('2a1a10')); rect(img, px - 8, 91, px + 10, 93, c('2a1a10'))
    for x in range(W):
        sag = 3 * math.sin(((x + u * 3) % 66) / 66 * math.pi)
        put(img, x, 92 + sag, c('6a6a7a'))
        if int(x - t * 50) % 23 == 0: rect(img, x - 1, 91 + sag, x + 1, 93 + sag, c('fff0a0'))
    # 창틀
    rect(img, 0, 78, W, 81, WOODR[1]); rect(img, 0, 112, W, 117, WOODR[1]); rect(img, 88, 78, 92, 114, WOODR[1])
    rect(img, 0, 112, W, 113, WOODR[3] * 0.8)
    # 벽 + 책상
    rect(img, 0, 117, W, 124, c('2a2238')); rect(img, 0, 124, W, H, WOODR[2]); rect(img, 0, 124, W, 126, WOODR[3])
    for k in range(6): rect(img, 0, 131 + k * 8, W, 132 + k * 8, WOODR[1])
    pat = [1, 0, 1, 1, 1, 0, 1, 0, 0, 1, 1, 1, 0, 1, 1, 1, 0, 0]
    press = pat[int(t * 6) % len(pat)]
    kx, ky, kx0, ky0 = telegraph_key(img, 88, 166, press, t)
    # 창에서 키로 내려오는 전선 + 흐르는 전류
    wpts = [(26, 113), (26, 150), (kx - 2, 150)]
    for (a0, a1) in zip(wpts, wpts[1:]): line(img, a0[0], a0[1], a1[0], a1[1], c('8a8a9a'), w=2)
    L1 = 37 + (kx - 28)
    for k in range(4):
        d = ((t * 1.4 + k / 4) % 1.0) * L1
        x, y = (26, 113 + d) if d < 37 else (26 + d - 37, 150)
        rect(img, x - 1, y - 1, x + 2, y + 2, c('fff0a0'))
    # 접점 불꽃
    if press or (u < 2.6 and int(t * 10) % 3 == 0):
        glow_disc(img, kx, ky, 9, c('fff4c8'), 0.55)
        for k in range(6):
            a = (t * 13 + k * 1.3) % 6.28; L = 4 + 7 * ((t * 7 + k) % 1)
            line(img, kx, ky, kx + math.cos(a) * L, ky - abs(math.sin(a)) * L, c('fff4b0') if k % 2 else c('9ad8ff'))
    # 손(기사)이 키를 누름: 불꽃 때 움찔
    jolt = (2 if press and int(t * 20) % 2 == 0 else 0)
    hx, hy = kx0 + 0, ky0 - 6 - jolt
    line(img, hx + 6, hy - 2, 186, 106 - jolt, OUT, w=9); line(img, hx + 6, hy - 2, 186, 106 - jolt, c('3a5a9a'), w=7)
    line(img, hx + 9, hy - 5, 186, 103 - jolt, c('5a7ac0'), w=2)
    ellipse(img, hx + 6, hy - 1, 5, 4, c('e8e8f0'), outline=OUT)
    ellipse(img, hx, hy + 1, 6, 4, c('f2c8a0'), outline=OUT); rect(img, hx - 5, hy + 1, hx + 2, hy + 3, c('d8a880'))
    if press:
        for k in range(2):
            zx = hx - 10 + k * 18; zy = hy - 6
            for j in range(4): line(img, zx + (j % 2) * 3, zy - j * 3, zx + ((j + 1) % 2) * 3, zy - (j + 1) * 3, c('ffe85a'))
    # 종이 테이프(모스 점선 흐름) + 불씨
    rect(img, 0, 162, 40, 171, OUT); rect(img, 0, 163, 40, 170, c('e8e0c8')); rect(img, 0, 169, 40, 170, c('b8ae90'))
    for k in range(10):
        x = 40 - ((t * 16 + k * 6) % 42); w = 4 if k % 3 == 0 else 1
        rect(img, x, 165, x + w, 168, c('2a2a3a'))
    if u > 1.2:
        for k in range(7):
            fx = 2 + k * 2; fh = 4 + 4 * abs(math.sin(t * 9 + k * 1.7))
            rect(img, fx, 163 - fh, fx + 2, 163, c('ff6a10')); rect(img, fx, 163 - fh * 0.55, fx + 2, 163, c('ffb030')); rect(img, fx, 163 - fh * 0.25, fx + 2, 163, c('fff0a0'))
    # 배터리 병 + 전선(3.2초 뒤 뽑힘)
    bx, bt = 148, 132
    rect(img, bx - 1, bt - 1, bx + 25, 165, OUT); rect(img, bx, bt, bx + 24, 164, c('6a9ab8'))
    rect(img, bx, bt + 10, bx + 24, 164, c('2a5a78')); rect(img, bx + 2, bt, bx + 5, 164, c('b8e0f4'))
    for k in range(4):   # 거품
        yy = 162 - ((t * 10 + k * 7) % 28); put(img, bx + 9 + k * 3, yy, c('a8d4ee'))
    rect(img, bx + 9, bt - 8, bx + 15, bt + 22, c('6a6a6a')); rect(img, bx + 9, bt - 8, bx + 11, bt + 22, c('c8c8c8'))
    off = ease((u - 3.2) / 0.4)
    ex, ey = 132, 160
    tipx, tipy = bx + 12 - off * 10, bt - 8 - off * 12
    line(img, ex, ey, ex + 6, ey, c('c04030'), w=2); line(img, ex + 6, ey, tipx - 6, tipy + 5, c('c04030'), w=2)
    rect(img, tipx - 8, tipy + 2, tipx - 3, tipy + 7, c('d05040'))
    if off > 0.5:
        bl = c('ff4a4a') if int(t * 3) % 2 == 0 else c('ff9a9a')
        line(img, bx - 2, bt - 2, bx + 26, 166, bl, w=2); line(img, bx + 26, bt - 2, bx - 2, 166, bl, w=2)
    if u < 3.2:
        ctx.text(ctx.TX['l_key'], 118 * 1.5, V2_YELLOW, center=False, x=40 * 1.5)
    else:
        s = ctx.TX['l_bat']; w = len(s) * (8 if ctx.L == 'en' else 16)
        ctx.text(s, 128 * 1.5 - 18, V2_ORANGE, center=False, x=min(266 - w, 160 * 1.5 - w / 2))

def pylon(img, x, base, h, col=c('5a6078')):
    top = base - h
    for k in range(int(h)):
        y = base - k; half = 6 * (1 - k / h) + 1
        put(img, x - half, y, col); put(img, x + half, y, col)
        if k % 6 == 0:
            line(img, x - half, y, x + half, y - 5, col * 0.8)
    rect(img, x - 9, top + 4, x + 10, top + 5, col); rect(img, x - 6, top + 10, x + 7, top + 11, col)
    return top

def transformer(img, x, y, heat, t):
    """변전소 변압기: 몸통 + 냉각 핀 + 애자 3개. heat 0~1 = 달아오름."""
    body = mix(c('6a7088'), c('ff6a20'), heat * 0.7)
    rect(img, x - 1, y - 1, x + 31, y + 25, OUT); rect(img, x, y, x + 30, y + 24, body)
    rect(img, x, y, x + 30, y + 3, mix(body, c('ffffff'), 0.3)); rect(img, x + 24, y, x + 30, y + 24, body * 0.75)
    for k in range(5): rect(img, x + 3 + k * 5, y + 6, x + 5 + k * 5, y + 22, body * 0.6)
    for k in range(3):
        bx = x + 5 + k * 10
        for j in range(4): rect(img, bx - 1 - (j % 2), y - 3 - j * 3, bx + 2 + (j % 2), y - 1 - j * 3, c('d8d0c0'))
    if heat > 0.05:
        glow_disc(img, x + 15, y + 12, 14 + 6 * heat, c('ff8a2a'), 0.35 * heat)

def s4(ctx):  # 22~29: 오늘 — 변압기가 타고 도시가 꺼짐
    img, u, t = ctx.img, ctx.u, ctx.t
    ox = -5 * u
    vgrad(img, SKYN, 0, H)
    stars(img, t, 50, seed=8, ymax=150)
    aurora_sky(img, t, 82, 140, k=0.8, seed=11, x_off=t * 8 + u * 5)
    rect(img, 0, 162, W, H, c('0a0c18'))
    # 도시: 불이 오른쪽(변압기)에서 왼쪽으로 꺼짐
    r = np.random.default_rng(4); x = -10 + ox * 0.6
    dark = ease((u - 2.6) / 3.0)
    while x < 200:
        bw = 7 + int(r.random() * 9); bh = 10 + int(r.random() * 22)
        rect(img, x, 164 - bh, x + bw - 1, 164, c('161a30')); rect(img, x, 164 - bh, x + 1, 164, c('20263e'))
        for wy in range(164 - bh + 2, 162, 3):
            for wx in range(int(x) + 2, int(x) + bw - 2, 2):
                on = r.random() < 0.55
                if on and (wx / W) < 1.15 - dark * 1.4:
                    fl = (wx * 3 + wy + int(t * 3)) % 37 != 0
                    put(img, wx, wy, c('ffd27a') if fl else c('c8a050'))
        x += bw
    # 송전탑 + 전선
    tops = []
    for k, px in enumerate((24, 78, 132)):
        tops.append((px + ox * 0.9, pylon(img, px + ox * 0.9, 164, 52)))
    for (a, b) in zip(tops, tops[1:]):
        for dy in (4, 10):
            for xx in range(int(a[0]), int(b[0]) + 1):
                f = (xx - a[0]) / max(1, b[0] - a[0]); y = a[1] + dy + 6 * math.sin(f * math.pi)
                put(img, xx, y, c('8a90a8'))
                if u < 3.0 and int(xx + t * 40) % 11 == 0: put(img, xx, y - 1, c('fff0a0'))
    # 변압기
    tx0, ty0 = 142 + ox * 0.9, 140
    heat = ease((u - 0.8) / 1.2)
    transformer(img, tx0, ty0, heat, t)
    if 0.8 < u < 3.5:
        for k in range(3):
            bx = tx0 + 5 + k * 10
            if (int(t * 12) + k) % 3 == 0:
                line(img, bx, ty0 - 14, bx + (k - 1) * 6 + 3 * math.sin(t * 20), ty0 - 22, c('b8e0ff')); sparkle(img, bx, ty0 - 14, t * 20 + k, c('ffffff'))
    if u > 1.6:   # 연기
        for k in range(10):
            f = ((t * 0.45 + k / 10) % 1.0)
            sx = tx0 + 15 + 6 * math.sin(k * 2.1 + t) + f * 10; sy = ty0 - 10 - f * 50
            ellipse(img, sx, sy, 3 + f * 6, 2 + f * 4, mix(c('4a4658'), c('1a1828'), f))
    ctx.text(ctx.TX['l_tr'], 136 * 1.5 - 22, V2_ORANGE if heat > 0.5 else WHITE, center=False,
             x=max(4, min(266 - len(ctx.TX['l_tr']) * (8 if ctx.L == 'en' else 16), (tx0 + 15) * 1.5 - len(ctx.TX['l_tr']) * (4 if ctx.L == 'en' else 8))))
    if u > 3.4:
        g = eob((u - 3.4) / 0.4)
        ctx.text(ctx.TX['l_pop'], 124 + (1 - g) * 10, V2_YELLOW, 2 if ctx.L == 'en' else 1)

SCENES = [(4.0, 10.0, s1), (10.0, 16.0, s2), (16.0, 22.0, s3), (22.0, 29.0, s4)]

META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'series': 'What If', 'ep': N,
        'title': 'What if the Carrington Event hit today? Up to $2.6 trillion',
        'hook': f"Lloyd's estimates a Carrington-level solar storm today could cost the US ${COST_LO}-{COST_HI} trillion.",
        'body': [f'[1859] On September 1, 1859, Richard Carrington saw a white-light flare. The blast reached Earth in about {TRANSIT_H} hours, one of the fastest on record.',
                 '[Auroras] They were seen over Cuba, Jamaica and Hawaii. Telegraph lines sparked, shocked operators and some kept working with batteries unplugged.',
                 f'[Today] Induced currents could damage large grid transformers, leaving {POP_LO}-{POP_HI} million Americans without power for 16 days to 1-2 years (Lloyd\'s 2013 scenario).',
                 'Simplified for a short video; visuals made with code for explanation.'],
        'extra_tags': ['carrington event', 'solar storm', 'what if the carrington event happened today', 'geomagnetic storm',
                       'solar flare', 'coronal mass ejection', 'aurora', 'power grid', 'space weather', 'science'],
        'sources': ["Lloyd's / AER (2013): Solar storm risk to the North American electric grid",
                    'NOAA NESDIS: What was the Carrington Event? (nesdis.noaa.gov)',
                    'NOAA SWPC: Coronal mass ejections (swpc.noaa.gov)',
                    'USGS Geomagnetism: Space weather events of May 10, 2024 (usgs.gov)',
                    'NASA Science (2008): A Super Solar Flare'],
        'next': 'What If #45: You dropped Saturn in a bathtub', 'bonus': f'The 1859 blast averaged about {V_MPH / 1e6:.1f} million mph.',
        'question': 'Would you be ready for a week without power?'},
 'ko': {'channel': 'whatif_ko', 'series': '만약에', 'ep': N,
        'title': f'1859년 태양 폭풍이 오늘 온다면? 피해 최대 {COST_HI}조 달러',
        'hook': f'로이즈(2013) 추정: 캐링턴급 태양 폭풍이 오늘 오면 미국 피해만 {COST_LO}~{COST_HI}조 달러.',
        'body': [f'[1859년] 9월 1일 캐링턴이 태양의 하얀 섬광(플레어)을 봤고, 플라스마 구름이 약 {TRANSIT_H}시간 만에 지구에 왔어요(기록상 가장 빠른 편).',
                 '[오로라] 쿠바, 자메이카, 하와이에서도 보였고, 전신선에 불꽃이 튀어 기사들이 감전됐어요. 배터리를 빼고도 통신한 곳이 있었어요.',
                 f'[오늘] 유도 전류로 큰 변압기가 망가지면 미국 {POP_LO}00만~{POP_HI}00만 명이 16일~1~2년 정전될 수 있어요(로이즈 2013 시나리오).',
                 '짧은 영상을 위해 단순화했어요. 그림은 설명용으로 코드로 만들었어요.'],
        'extra_tags': ['캐링턴 사건', '태양 폭풍', '태양 플레어', '지자기 폭풍', '오로라', '정전', '우주 날씨', '과학'],
        'sources': ["Lloyd's / AER (2013) 북미 전력망 태양 폭풍 위험 보고서", 'NOAA NESDIS: 캐링턴 사건', 'NOAA SWPC: 코로나 질량 방출',
                    'USGS: 2024년 5월 10일 우주 날씨', 'NASA Science (2008): A Super Solar Flare'],
        'next': '만약에 #45 토성을 욕조에 넣으면?', 'bonus': f'1859년 플라스마 구름은 평균 초속 약 {V_KMS:,.0f}km로 날아왔어요.',
        'question': '정전 일주일, 버틸 수 있나요?'},
}
