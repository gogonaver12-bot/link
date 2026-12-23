"""만약에 #37 — 타이탄에서 살면? / What if you lived on Titan?  (STYLE v2)"""
import math, numpy as np
from whatif_core import *
from kit2430 import vgrad, smooth_cols, ellipse, ell_mask, mix, poly, line, outline_out, edge_of, OUT, mask_poly
import render_whatif as rw

N = 37
STYLE = 'v2'
# --- 사실 (NASA Titan facts, ESA Facts about Titan, JPL SSD satellite parameters, Planetary Society, Cornell/Hayes 2014) ---
GM_TITAN = 8978.1371         # km^3/s^2, JPL SSD
R_TITAN = 2574.76            # km, JPL SSD mean radius
G_TITAN = GM_TITAN * 1e9 / (R_TITAN * 1e3) ** 2
G_EARTH = 9.80665
G_FRAC = G_TITAN / G_EARTH
JUMP_X = G_EARTH / G_TITAN
P_BAR = 1.5                  # ESA: 1500 mbar (1.5 x Earth); NASA: ~60% greater
T_C, T_F = -179, -290        # NASA
EARTH_MIN_C, EARTH_MIN_F = -89.2, -128.6   # WMO: Vostok, Antarctica, 21 July 1983
RHO_TITAN = P_BAR * 1e5 * 0.028 / (8.314 * (T_C + 273.15))
RHO_EARTH = 1.225
AIR_X = RHO_TITAN / RHO_EARTH                 # Planetary Society: ~4x denser
R_MERCURY = 2439.7           # km, NASA
RAIN_SLOW = 5                # Planetary Society: rain falls ~1/5 the speed
FACTS = {'gravity_m_s2': G_TITAN, 'gravity_fraction': G_FRAC, 'jump_x_higher': JUMP_X, 'pressure_bar': P_BAR,
         'temp_c': T_C, 'temp_f': T_F, 'air_density_kg_m3': RHO_TITAN, 'air_density_x_earth': AIR_X,
         'titan_radius_km': R_TITAN, 'mercury_radius_km': R_MERCURY, 'earth_record_low_c': EARTH_MIN_C}
CHECKS = [f'g = GM/r^2 = 8978.137e9 / (2574.76e3)^2 = {G_TITAN:.3f} m/s^2 = {G_FRAC * 100:.1f}% of 9.807',
          f'Same push: jump height scales as 1/g -> {JUMP_X:.2f}x higher (ignoring air drag)',
          f'Air density = P*M/(R*T) = 1.5e5*0.028/(8.314*94.15) = {RHO_TITAN:.2f} kg/m^3 = {AIR_X:.1f}x Earth sea level 1.225',
          f'-179 C = {-179 * 9 / 5 + 32:.0f} F; Earth record low -89.2 C = {-89.2 * 9 / 5 + 32:.1f} F',
          f'Titan radius 2,575 km > Mercury 2,440 km ({R_TITAN / R_MERCURY:.3f}x)']

HOOK_NUM = {'en': (T_F, 0), 'ko': (T_C, 0)}
TX = {
 'en': dict(t1='What if you lived on Titan?', t2="It's {n}°F", next='Penny drop?',
            l_saturn='SATURN', l_titan='TITAN', l_merc='MERCURY', l_haze='HAZE', l_o2='O2', l_suit='HEATED SUIT',
            l_earth='EARTH', l_lake='METHANE LAKE', l_kraken='KRAKEN MARE', l_bar='1.5x PRESSURE', l_jump='JUMP'),
 'ko': dict(t1='타이탄에서 살면?', t2='기온 {n}°C', next='동전 낙하?',
            l_saturn='토성', l_titan='타이탄', l_merc='수성', l_haze='안개', l_o2='O2', l_suit='방한복',
            l_earth='지구', l_lake='메탄 호수', l_kraken='크라켄 해', l_bar='기압 1.5배', l_jump='점프'),
}
CAPS = {
 'en': [(0.2, 2.0, f"{T_F}°F is far colder than Earth's record low"), (2.0, 4.0, "Here's what living there would be like"),
        (4.0, 7.0, "Titan is Saturn's biggest moon, larger than Mercury"),
        (7.0, 10.0, 'A thick orange haze hides its surface'),
        (10.0, 13.0, f"Air pressure is about {P_BAR}x Earth's, not crushing"),
        (13.0, 16.0, "But you'd need oxygen and a heavily insulated suit"),
        (16.0, 19.0, f'Gravity is just {G_FRAC * 100:.0f}% so you jump {JUMP_X:.0f}x higher'),
        (19.0, 22.0, f'With air {AIR_X:.0f}x denser, wings could in theory let you fly'),
        (22.0, 25.0, 'Up north, seas of liquid methane like Kraken Mare'),
        (25.0, 28.6, 'You could survive there with a heated suit and oxygen')],
 'ko': [(0.2, 2.0, f'영하 {-T_C}°C 지구 최저 기록보다 훨씬 추워요'), (2.0, 4.0, '타이탄에서 산다면?'),
        (4.0, 7.0, '토성의 가장 큰 위성이고 수성보다 커요'),
        (7.0, 10.0, '두꺼운 주황빛 안개가 땅을 가려요'),
        (10.0, 13.0, f'기압은 지구의 약 {P_BAR}배라 짓눌리진 않아요'),
        (13.0, 16.0, '하지만 산소와 두꺼운 방한복이 꼭 필요해요'),
        (16.0, 19.0, f'중력은 {G_FRAC * 100:.0f}%뿐이라 {JUMP_X:.0f}배 높이 뛰어요'),
        (19.0, 22.0, f'공기가 {AIR_X:.0f}배 진해서 이론상 날개로 날 수 있어요'),
        (22.0, 25.0, '북쪽엔 크라켄 해 같은 메탄 호수가 있어요'),
        (25.0, 28.6, '방한복과 산소만 있으면 살아남을 수 있어요')],
}
SFX = [(0.0, 'rise', 0.8), (1.6, 'ding', 0.5), (4.0, 'whoosh', 0.8), (7.0, 'whoosh', 0.5), (10.0, 'whoosh', 0.8),
       (11.0, 'beep', 0.4), (13.5, 'tick', 0.6), (16.0, 'whoosh', 0.8), (16.5, 'rise', 0.5), (19.0, 'whoosh', 0.6),
       (22.0, 'whoosh', 0.8), (22.5, 'splash', 0.5), (25.5, 'ding', 0.6)]

# ---------- 그림 도구 (이 편 전용) ----------
NOISE = rw.vnoise(96, 96, 4, 37)
SKY = [c('3a1c0a'), c('5a2c10'), c('7a4018'), c('9a5a22'), c('b8742e'), c('d08e3c'), c('e2a650')]
GRND = ramp('2a1608', '4a2a10', '6a4018', '8a5a28', 'b07a40')
LAKE = [c('120a06'), c('20140a'), c('2e1e10'), c('4a3018')]
TITANR = ramp('5a3010', '8a4a18', 'b86a24', 'd88a34', 'f0b058')
SATR = ramp('5a4a30', '8a7650', 'b8a070', 'dcc898', 'f4e8c0')

def lbl(ctx, s, ax, ay, col=WHITE, scale=1):
    w = UNI.getlength(s) * scale
    x = min(max(4, ax * 1.5 - w / 2), 266 - w)
    ctx.text(s, max(120, min(262, ay * 1.5)), col, scale, center=False, x=x)

def blend(img, x, y, col, a):
    xi, yi = int(x), int(y)
    if 0 <= xi < W and 0 <= yi < H: img[yi, xi] = img[yi, xi] * (1 - a) + np.array(col, float) * a

def titan_sky(img, t, y1=200):
    vgrad(img, smooth_cols(SKY, 14), 0, y1)
    # 흐르는 안개 띠(가로 줄무늬, 밝기 조금씩)
    for k in range(6):
        y = 70 + k * 18 + 3 * math.sin(t * 0.6 + k)
        for x in range(W):
            a = 0.10 + 0.08 * math.sin(x * 0.05 + t * (0.8 + 0.15 * k) + k * 1.7)
            for dy in range(3):
                yi = int(y + dy)
                if 0 <= yi < y1: img[yi, x] = img[yi, x] * (1 - a) + c('f0c080') * a
    # 뿌연 해(작고 흐린 원반)
    sx, sy = 132, 84
    for k, (r, a) in enumerate(((9, 0.12), (6, 0.18), (3, 0.3))):
        m = ell_mask(sx, sy, r, r); img[m] = img[m] * (1 - a) + c('fff0c0') * a

def drizzle(img, t, n=60, y0=60, y1=200, speed=9.0, seed=5):
    """메탄 이슬비: 크고 느리게 떨어지는 방울(지구 비의 약 1/5 속도)."""
    r = np.random.default_rng(seed)
    for k in range(n):
        x0 = r.random() * W; ph = r.random(); sp = speed * (0.8 + 0.4 * r.random())
        y = y0 + ((t * sp + ph * (y1 - y0)) % (y1 - y0))
        x = x0 + 2 * math.sin(t * 0.8 + k)
        blend(img, x, y, c('ffe0b0'), 0.75); blend(img, x, y - 1, c('e0b080'), 0.45); blend(img, x + 1, y, c('c89060'), 0.3)

def ground(img, t, top=176, scroll=0.0):
    """오렌지빛 땅 + 둥근 얼음 자갈(호이겐스 사진 느낌)."""
    for x in range(W):
        xx = x + scroll
        h = 3 * math.sin(xx * 0.06) + 2 * math.sin(xx * 0.15 + 1)
        yt = int(top + h)
        for y in range(yt, H):
            k = 3 if y < yt + 2 else (2 if y < yt + 9 else 1)
            img[y, x] = GRND[k]
        img[yt, x] = GRND[4]
    r = np.random.default_rng(37)
    for k in range(26):
        px = (r.random() * 240 - scroll * (1.0 + 0.6 * r.random())) % 240 - 30
        py = top + 4 + r.random() * 24; s = 1.5 + r.random() * 2.5 * (py - top) / 24
        ellipse(img, px, py, s * 1.3, s * 0.8, GRND[3])
        ellipse(img, px - s * 0.3, py - s * 0.25, s * 0.6, s * 0.35, GRND[4])
        put(img, px - s * 0.2, py - s * 0.4, c('f4d8a0'))
        for xx in range(int(px - s * 1.3), int(px + s * 1.3) + 1): put(img, xx, py + s * 0.8, GRND[0])

def explorer(img, x, y, s=2, flip=False, arm=0.3, t=0.0, breath=True):
    """두꺼운 방한복 + 산소통 탐험가. (x, y) = 발 가운데. arm: 팔 각도(0 아래, 1 수평)."""
    rows = ["....OOOO....",
            "...OWWWWO...",
            "..OWVVVVWO..",
            "..OWVRVVWO..",
            "..OWVVVVWO..",
            "...OWWWWO...",
            "..OOAWWAOO..",
            ".OTOWWWWGO..",
            ".OTOWWWWGO..",
            ".OTOWAAWGO..",
            ".OO.OWWGO...",
            "....OWGGO...",
            "....OWOGO...",
            "...OWO.OGO..",
            "...OBO.OBO..",
            "...OOO.OOO.."]
    pal = {'O': OUT, 'W': c('f2ece4'), 'G': c('b8b0a8'), 'V': c('2a3450'), 'R': c('9ad0ff'), 'A': c('ff8a2a'), 'T': c('7a8494'), 'B': c('3a2a20')}
    wdt, hgt = 12, len(rows)
    for j, rr in enumerate(rows):
        for i, ch in enumerate(rr):
            if ch == '.': continue
            ii = (wdt - 1 - i) if flip else i
            rect(img, x + (ii - 6) * s, y - (hgt - j) * s, x + (ii - 5) * s, y - (hgt - j - 1) * s, pal[ch])
    # 팔 (어깨에서)
    for side in (-1, 1):
        sx = x + side * 3 * s + (0 if side < 0 else s); sy = y - 9.5 * s
        a = math.pi / 2 - arm * math.pi / 2 * 1.0
        for d in range(0, int(5 * s)):
            px = sx + side * d * math.cos(a); py = sy + d * math.sin(a)
            rect(img, px - 1, py - 1, px + 2, py + 2, OUT)
        for d in range(0, int(5 * s)):
            px = sx + side * d * math.cos(a); py = sy + d * math.sin(a)
            put(img, px, py, c('f2ece4')); put(img, px + 1, py, c('d8d0c8'))
    if breath:   # 숨 김(얼어붙는 수증기)
        for k in range(4):
            p = (t * 0.8 + k * 0.25) % 1.0
            bx = x + (-1 if flip else 1) * (4 * s + p * 10); by = y - 13 * s - p * 6
            blend(img, bx, by, c('fff8f0'), 0.6 * (1 - p)); blend(img, bx + 1, by, c('fff8f0'), 0.4 * (1 - p))

def wings(img, x, y, s, flap):
    """팔에 붙인 날개 (flap -1~1)."""
    for side in (-1, 1):
        sx = x + side * 3 * s; sy = y - 9.5 * s
        tip = (sx + side * 26, sy - 14 * flap)
        back = (sx + side * 18, sy + 8 - 4 * flap)
        m = mask_poly([(sx, sy), tip, back, (sx, sy + 6)])
        img[m] = c('c8d8f0')
        for k in range(3):
            u = (k + 1) / 4
            line(img, sx, sy + 1, sx + (tip[0] - sx) * (1 - u * 0.3), sy + (tip[1] - sy) * (1 - u * 0.3) + u * 9, c('8aa0c8'))
        edge_of(img, m, OUT)

def titan_globe(img, cx, cy, R, t):
    """주황 안개에 싸인 타이탄: 띠 무늬 + 두꺼운 대기 테 + 위쪽 파란 고층 안개."""
    x0, x1 = max(0, int(cx - R - 4)), min(W, int(cx + R + 5)); y0, y1 = max(0, int(cy - R - 4)), min(H, int(cy + R + 5))
    if x0 >= x1 or y0 >= y1: return
    X = (XX[y0:y1, x0:x1] + 0.5 - cx) / R; Y = (YY[y0:y1, x0:x1] + 0.5 - cy) / R
    rr = X * X + Y * Y; m = rr <= 1
    Z = np.sqrt(np.clip(1 - rr, 0, 1))
    band = NOISE[((Y * 0.5 + 0.5) * 40).astype(int) % 95, ((X * 8 + t * 2) % 95).astype(int)]
    lv = np.clip((Z ** 0.7 * 0.9 - X * 0.25 - Y * 0.15 + (band - 0.5) * 0.35) * 4.6, 0, 4).astype(int)
    sub = img[y0:y1, x0:x1]
    sub[m] = np.asarray(TITANR)[lv][m]
    edge = m & (rr > (1 - 2.0 / R) ** 2)
    sub[edge] = sub[edge] * 0.5 + c('f0c070') * 0.5
    halo = (~m) & (rr < (1 + 3.0 / R) ** 2)
    sub[halo] = sub[halo] * 0.4 + c('6a8ac8') * 0.6 * (1 - np.clip((np.sqrt(rr[halo]) - 1) * R / 3.0, 0, 1))[:, None] + sub[halo] * 0.0

def saturn(img, cx, cy, R, t):
    """뒤 배경 토성 + 기울어진 고리."""
    sy = 0.3
    # 뒤쪽 고리
    for rr in np.arange(R * 1.3, R * 2.2, 0.5):
        col = SATR[3] if int(rr * 2) % 5 else SATR[1]
        for q in np.arange(math.pi, 2 * math.pi, 0.8 / rr):
            put(img, cx + rr * math.cos(q + 0.0), cy + rr * sy * math.sin(q) - rr * 0.12 * math.cos(q), col)
    m = ell_mask(cx, cy, R, R * 0.92)
    X = (XX + 0.5 - cx) / R; Y = (YY + 0.5 - cy) / R
    lv = np.clip((np.sqrt(np.clip(1 - X * X - Y * Y, 0, 1)) * 0.9 - X * 0.3 + 0.15 * np.sin(Y * 18 + t * 0.2)) * 4.6, 0, 4).astype(int)
    img[m] = np.asarray(SATR)[lv][m]
    outline_out(img, m, OUT)
    for rr in np.arange(R * 1.3, R * 2.2, 0.5):
        col = SATR[4] if int(rr * 2) % 5 else SATR[2]
        for q in np.arange(0, math.pi, 0.8 / rr):
            put(img, cx + rr * math.cos(q), cy + rr * sy * math.sin(q) - rr * 0.12 * math.cos(q), col)

def space(img, t, seed=37, n=140):
    vgrad(img, smooth_cols([c('03040e'), c('080a22'), c('10163a')], 12), 0, H)
    r = np.random.default_rng(seed)
    X = r.random(n) * W; Y = r.random(n) * H; B = r.random(n); PH = r.random(n) * 6.28; F = 4 + r.random(n) * 5
    xs = ((X - t * 2.0 * (0.4 + B)) % W).astype(int); ys = Y.astype(int)
    v = np.clip(B * (0.5 + 0.5 * np.sin(t * F + PH)), 0, 1) * 0.9
    img[ys, xs] = img[ys, xs] * (1 - v[:, None]) + np.array([[230, 236, 255]]) * v[:, None]

def thermo_big(img, x, ytop, h, frac):
    rect(img, x - 4, ytop - 1, x + 5, ytop + h + 1, OUT)
    rect(img, x - 3, ytop, x + 4, ytop + h, c('e8f0f8'))
    fh = int((h - 2) * max(0.0, min(1.0, frac)))
    rect(img, x - 1, ytop + h - fh, x + 2, ytop + h + 2, c('4ab0ff'))
    ellipse(img, x + 0.5, ytop + h + 5, 6, 6, c('4ab0ff'), outline=OUT)
    put(img, x - 2, ytop + h + 3, c('c8ecff'))
    for k in range(1, 7): rect(img, x + 5, ytop + k * h / 7, x + 7, ytop + k * h / 7 + 1, OUT)

def dial(img, cx, cy, R, frac, t):
    ellipse(img, cx, cy, R + 2, R + 2, c('8a8a9a'), outline=OUT)
    ellipse(img, cx, cy, R, R, c('f4f0e6'))
    for k in range(9):
        a = math.pi * (0.75 + 1.5 * k / 8)
        for d in (R - 3, R - 2): put(img, cx + d * math.cos(a), cy + d * math.sin(a), OUT)
    a = math.pi * (0.75 + 1.5 * frac) + 0.03 * math.sin(t * 11)
    line(img, cx, cy, cx + (R - 3) * math.cos(a), cy + (R - 3) * math.sin(a), c('e83a3a'))
    ellipse(img, cx, cy, 1.5, 1.5, OUT)

def lake(img, t, top, y1=200, x0=0, x1=W):
    """메탄 호수: 아주 어두운 액체 + 하늘 빛 반사 줄 + 퍼지는 물결."""
    for y in range(int(top), int(y1)):
        k = min(3, int((y - top) / max(1, (y1 - top)) * 4))
        img[y, int(x0):int(x1)] = LAKE[3 - k]
    for k in range(14):
        y = top + 2 + k * (y1 - top - 4) / 14
        for x in range(int(x0), int(x1)):
            v = math.sin(x * 0.21 + t * 1.6 + k * 1.3) + math.sin(x * 0.07 - t * 0.9 + k)
            if v > 1.3: img[int(y), x] = c('c8803a') if v > 1.7 else c('7a4a20')

def ripple(img, cx, cy, r, a):
    for q in np.arange(0, 2 * math.pi, 0.15):
        blend(img, cx + r * math.cos(q), cy + r * 0.3 * math.sin(q), c('d8a060'), a)

# ---------- 장면 ----------
def surface_view(img, t, push=0.0, lake_on=True):
    titan_sky(img, t)
    if lake_on:   # 먼 호수 + 산 실루엣
        for x in range(W):
            hh = 8 + 6 * math.sin(x * 0.04 + 1) + 3 * math.sin(x * 0.13)
            img[int(124 - hh):124, x] = mix(c('6a3a18'), SKY[3], 0.3)
        lake(img, t, 124, 138)
    ground(img, t, 138, scroll=t * 3)
    drizzle(img, t, n=70)

def hook_art(ctx):
    img, th = ctx.img, ctx.th
    surface_view(img, th)
    explorer(img, 62, 168, 3, arm=0.25 + 0.1 * math.sin(th * 3), t=th)
    frac = 1 - 0.9 * eob(th / 1.6) if th >= 0 else 1 - 0.9 * (1 - ease((th + 1.2) / 1.0))
    thermo_big(img, 136, 92, 56, frac)
    for k in range(12):   # 온도계 주위 서리 반짝
        a = k * 0.52 + th * 2
        if math.sin(th * 7 + k) > 0.2: put(img, 136 + 14 * math.cos(a), 122 + 34 * math.sin(a), c('ffffff'))

def cta_art(ctx):
    hook_art(ctx)

def s1(ctx):  # 4~10: 우주에서 본 타이탄(수성 비교) → 안개 속으로 하강
    img, u, t = ctx.img, ctx.u, ctx.t
    if u < 3.0:
        space(img, t)
        sx = 150 + 3 * u
        saturn(img, sx, 90, 9, t)
        lbl(ctx, ctx.TX['l_saturn'], sx, 101, (220, 200, 150))
        g = eob(u / 0.6)
        Rt = 25; Rm = Rt * R_MERCURY / R_TITAN
        tx = 50 - 3 * u
        titan_globe(img, tx, 130, Rt * (0.7 + 0.3 * g), t)
        if u > 0.8:
            gm = eob((u - 0.8) / 0.5); mx = 118 - 2 * u
            disc(img, mx, 134, Rm * gm, MOONR)
            outline_out(img, ell_mask(mx, 134, Rm * gm, Rm * gm), OUT)
            lbl(ctx, ctx.TX['l_merc'], mx, 134 + Rm + 3, (200, 200, 210))
        lbl(ctx, ctx.TX['l_titan'], tx, 130 + Rt + 3, (255, 190, 110))
        return
    v = u - 3.0
    if v < 0.25: pass
    # 안개 속 하강: 띠가 위로 흐르고, 낙하산 캡슐이 내려감
    vgrad(img, smooth_cols(SKY, 14), 0, 200)
    for k in range(9):
        y = (k * 26 - v * 34) % 234 - 20
        for x in range(W):
            a = 0.22 + 0.12 * math.sin(x * 0.06 + k * 2 + t)
            for dy in range(6):
                yi = int(y + dy)
                if 0 <= yi < 200: img[yi, x] = img[yi, x] * (1 - a) + c('f4c888') * a
    cx = 90 + 6 * math.sin(t * 1.3); cy = 132 + 2 * math.sin(t * 2.1)
    # 낙하산
    for q in np.arange(math.pi, 2 * math.pi + 0.01, 0.04):
        for rr in np.arange(0, 22, 0.7):
            put(img, cx + rr * math.cos(q), cy - 32 + rr * 0.55 * math.sin(q), c('ff8a2a') if int(q * 7) % 2 else c('f4f0e0'))
    for q in np.arange(math.pi, 2 * math.pi + 0.01, 0.03): put(img, cx + 22 * math.cos(q), cy - 32 + 22 * 0.55 * math.sin(q), OUT)
    for dx in (-21, -8, 8, 21): line(img, cx + dx, cy - 32, cx, cy - 6, c('3a2a20'))
    ellipse(img, cx, cy, 9, 6, c('c8ccd8'), outline=OUT); rect(img, cx - 9, cy, cx + 10, cy + 3, c('8a90a0')); rect(img, cx - 9, cy + 3, cx + 10, cy + 4, OUT)
    put(img, cx - 3, cy - 3, c('ffffff')); put(img, cx - 2, cy - 3, c('ffffff'))
    if v < 0.25: img[:] = img * (0.4 + 0.6 * v / 0.25) + np.array(NAVY) * (0.6 * (1 - v / 0.25))
    lbl(ctx, ctx.TX['l_haze'], 40, 90, (255, 230, 190))

def s2(ctx):  # 10~16: 기압 1.5배(계기판) + 산소·방한복
    img, u, t = ctx.img, ctx.u, ctx.t
    surface_view(img, t)
    z = 1 + 0.1 * ease(u / 6)
    ex = 54 + 3 * u
    explorer(img, ex, 168, 3, arm=0.2 + 0.08 * math.sin(t * 2.5), t=t)
    dial(img, 136, 104, 15, ease(u / 1.5) * 0.75, t)
    lbl(ctx, ctx.TX['l_bar'], 136, 122, WHITE)
    if u > 3.0:
        g = eob((u - 3.0) / 0.4)
        lbl(ctx, ctx.TX['l_o2'], ex - 26, 128, V2_YELLOW)
        arrow(img, ex - 22, 136, ex - 14, 140, c('ffd85a'), 1)
        lbl(ctx, ctx.TX['l_suit'], ex + 50, 148, V2_YELLOW)
        arrow(img, ex + 30, 152, ex + 12, 150, c('ffd85a'), 1)

def s3(ctx):  # 16~22: 7배 점프 → 날개로 날기
    img, u, t = ctx.img, ctx.u, ctx.t
    titan_sky(img, t)
    for x in range(W):
        hh = 8 + 6 * math.sin(x * 0.04 + 1) + 3 * math.sin(x * 0.13)
        img[int(140 - hh):140, x] = mix(c('6a3a18'), SKY[3], 0.3)
    ground(img, t, 140, scroll=t * 6)
    drizzle(img, t, n=50)
    if u < 3.0:
        # 지구 점프 기준(작은 막대) vs 타이탄 점프
        hE = 6; hT = hE * JUMP_X
        p = (u % 1.5) / 1.5
        jy = 4 * p * (1 - p)
        ex = 70
        FY = 166
        explorer(img, ex, FY - hT * jy, 2, arm=0.2 + 0.8 * jy, t=t, breath=False)
        for k in range(4):   # 그림자
            sw = 6 * (1 - 0.6 * jy); rect(img, ex - sw, FY, ex + sw, FY + 1, GRND[0])
        # 기준 막대: 지구 점프 vs 타이탄 점프
        rect(img, 124, FY - hE, 130, FY, c('6ab4ff')); rect(img, 144, FY - hT, 150, FY, c('ff8a2a'))
        rect(img, 123, FY - hE - 1, 131, FY - hE, OUT); rect(img, 143, FY - hT - 1, 151, FY - hT, OUT)
        rect(img, 130, FY - hE, 131, FY, OUT); rect(img, 150, FY - hT, 151, FY, OUT)
        lbl(ctx, ctx.TX['l_earth'], 127, FY - hE - 13, (140, 200, 255))
        lbl(ctx, f'{JUMP_X:.0f}x' if ctx.L == 'en' else f'{JUMP_X:.0f}배', 147, FY - hT - 13, V2_ORANGE)
        for k in range(5):   # 착지 먼지
            if p < 0.15 or p > 0.9: put(img, ex - 8 + k * 4, FY - 1 - (k % 2), c('e0b070'))
        return
    v = u - 3.0
    flap = math.sin(t * 7)
    fx = 20 + v * 34; fy = 130 - 10 * math.sin(v * 1.4) + 3 * flap
    wings(img, fx, fy, 2, flap)
    explorer(img, fx, fy, 2, arm=0.9 + 0.1 * flap, t=t, breath=False)
    for k in range(6):   # 날개 바람 자국
        p = (t * 2 + k / 6) % 1.0
        put(img, fx - 20 - p * 30, fy - 16 + k * 3, c('fff0d0'))
    if v < 0.25: img[:] = img * (0.4 + 0.6 * v / 0.25) + np.array(NAVY) * (0.6 * (1 - v / 0.25))

def s4(ctx):  # 22~29: 크라켄 해 메탄 호수, 느린 큰 빗방울
    img, u, t = ctx.img, ctx.u, ctx.t
    titan_sky(img, t)
    pan = u * 3
    for x in range(W):   # 먼 산
        xx = x + pan * 0.4
        hh = 14 + 8 * math.sin(xx * 0.035 + 1) + 4 * math.sin(xx * 0.11)
        img[int(116 - hh):116, x] = mix(c('5a3014'), SKY[3], 0.35)
    lake(img, t, 116, 200)
    # 큰 빗방울 + 물결
    r = np.random.default_rng(12)
    for k in range(16):
        x0 = r.random() * W; y_hit = 122 + r.random() * 40; per = 2.4 + r.random(); ph = r.random() * per
        q = ((t + ph) % per) / per
        if q < 0.7:
            y = 70 + (y_hit - 70) * q / 0.7
            ellipse(img, x0, y, 1.6, 2.4, c('ffe0b0'), outline=c('8a5a2a')); put(img, x0 - 0.5, y - 1, c('ffffff'))
        else:
            w = (q - 0.7) / 0.3
            ripple(img, x0, y_hit, 1 + w * 9, 0.8 * (1 - w))
    # 가까운 물가 + 탐험가
    for x in range(W):
        yt = int(164 + 4 * math.sin((x + pan) * 0.05) + 2 * math.sin((x + pan) * 0.13))
        for y in range(yt, H): img[y, x] = GRND[2] if y > yt + 1 else GRND[4]
    ex = 140 - pan * 0.5
    explorer(img, ex, 170, 3, flip=True, arm=0.25, t=t)
    glow = 0.5 + 0.5 * math.sin(t * 4)
    for k, rr in enumerate((10, 7)):   # 방한복 난방 빛
        m = ell_mask(ex, 150, rr * 1.4, rr * 1.9); img[m] = img[m] * (1 - 0.08 * glow) + c('ff9a4a') * 0.08 * glow
    lbl(ctx, ctx.TX['l_kraken'], 66, 126, (255, 200, 140))
    if u > 1.2: lbl(ctx, ctx.TX['l_lake'], 66, 140, WHITE)

SCENES = [(4.0, 10.0, s1), (10.0, 16.0, s2), (16.0, 22.0, s3), (22.0, 29.0, s4)]

META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'series': 'What If', 'ep': N,
        'title': f"What if you lived on Titan? It's {T_F}°F there",
        'hook': f"Saturn's moon Titan sits at about {T_F}°F ({T_C}°C), far colder than Earth's record low of {EARTH_MIN_F}°F.",
        'body': [f"[The moon] Titan is Saturn's biggest moon, larger than Mercury, wrapped in a thick orange haze.",
                 f"[Breathing] Air pressure is about {P_BAR}x Earth's, so no pressure suit, but you'd need oxygen and a heavily insulated, heated suit.",
                 f'[Moving] Gravity is about {G_FRAC * 100:.0f}% of Earth\'s, so the same jump goes about {JUMP_X:.0f}x higher. With air about {AIR_X:.0f}x denser, strapped-on wings could in theory let you fly.',
                 '[Lakes] Up north, seas of liquid methane and ethane like Kraken Mare, nearly the size of all five Great Lakes combined.',
                 'Simplified for a short video; visuals made with code for explanation.'],
        'extra_tags': ['what if you lived on titan', 'titan moon', "saturn's moon titan", 'kraken mare', 'methane lakes',
                       'living on titan', 'dragonfly nasa', 'astronomy', 'space facts'],
        'sources': ['NASA Science: Titan facts', 'ESA: Facts about Titan (Cassini-Huygens)', 'NASA JPL SSD: Planetary satellite physical parameters',
                    'The Planetary Society: What would it be like to stand on Titan? / Dragonfly', 'Cornell University (2021): Titan\'s largest sea, Kraken Mare',
                    'OpenStax Astronomy 2e (12.3): Titan surface air about 4x denser than Earth\'s', 'WMO: lowest recorded temperature, Vostok 1983'],
        'next': 'What If #38: A penny dropped from the Empire State Building', 'bonus': f'Rain on Titan falls at about 1/{RAIN_SLOW} the speed of rain on Earth.',
        'question': 'Would you try flying with wings there?'},
 'ko': {'channel': 'whatif_ko', 'series': '만약에', 'ep': N,
        'title': f'타이탄에서 살면? 영하 {-T_C}°C 메탄 호수 위성',
        'hook': f'토성의 위성 타이탄은 영하 약 {-T_C}°C로, 지구 최저 기록(영하 {-EARTH_MIN_C}°C)보다 훨씬 추워요.',
        'body': ['[위성] 타이탄은 토성의 가장 큰 위성으로 수성보다 크고, 두꺼운 주황빛 안개에 싸여 있어요.',
                 f'[숨쉬기] 기압은 지구의 약 {P_BAR}배라 여압복은 필요 없지만, 산소와 난방 되는 두꺼운 방한복이 필요해요.',
                 f'[움직임] 중력은 지구의 약 {G_FRAC * 100:.0f}%라 같은 힘으로 약 {JUMP_X:.0f}배 높이 뛰어요. 공기가 약 {AIR_X:.0f}배 진해 이론상 날개를 달면 날 수 있어요.',
                 '[호수] 북쪽엔 크라켄 해 같은 메탄·에탄 바다가 있어요. 크기는 오대호를 다 합친 것에 가까워요.',
                 '짧은 영상을 위해 단순화했어요. 그림은 설명용으로 코드로 만들었어요.'],
        'extra_tags': ['타이탄', '토성 위성', '타이탄 생활', '메탄 호수', '크라켄 해', '천문학', '우주'],
        'sources': ['NASA Science: Titan', 'ESA: Facts about Titan', 'NASA JPL SSD 위성 물리 상수', '행성협회(Planetary Society): 타이탄에 서 있다면', '코넬대 (2021) 크라켄 해', 'WMO 최저 기온 기록'],
        'next': '만약에 #38 엠파이어 스테이트 빌딩에서 동전을 떨어뜨리면?', 'bonus': f'타이탄의 비는 지구 비의 약 1/{RAIN_SLOW} 속도로 떨어져요.',
        'question': '타이탄에서 날개로 날아 보고 싶나요?'},
}
