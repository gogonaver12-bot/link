"""만약에 #32 — 목성에 빠지면? / What if you fell into Jupiter?  (STYLE v2)"""
import math, numpy as np
from whatif_core import *
from kit2430 import vgrad, smooth_cols, stars, ellipse, glow_disc, sparkle, mix, poly, line, outline_out, ell_mask, OUT
from wlib1723 import sphere, gauge, thermometer, suit_person, motes, fdisc

N = 32
STYLE = 'v2'
# --- 사실 (NASA NSSDC Jupiter fact sheet, NASA Galileo probe page) ---
V_ESC_KMS = 59.5                     # 탈출 속도 = 멀리서 떨어질 때 닿는 속도(공기 저항 전)
V_ESC_KMH = V_ESC_KMS * 3600
V_ESC_MPH = V_ESC_KMH * MPH
V_ESC_MIS = V_ESC_KMS * MPH          # 1초에 몇 마일
G_EQ = 23.12; G_EARTH = 9.78         # 적도 1 bar 가속도, 지구 적도 (NSSDC 비율 2.364)
G_RATIO = G_EQ / G_EARTH
GAL_MPH = 106000.0                   # 갈릴레오 탐사선 진입 속도
GAL_KMH = GAL_MPH / MPH
GAL_KMS = GAL_KMH / 3600
GAL_G = 228                          # 최대 감속(본문). 같은 쪽 trivia엔 350 → 'over 200 g'로 씀
GAL_MIN = 58                         # 자료 보낸 시간(분)
GAL_DEPTH_KM = 180.0; GAL_DEPTH_MI = 112.0
GAL_ATM = 22.7; GAL_BAR = GAL_ATM * 1.01325
GAL_C = 152.0; GAL_F = 305.0            # NASA 요약: 305°F (152°C)
SHOCK_C = 15537.0; SUN_SURF_C = 5500.0   # 충격파 최대(trivia 28,000°F) vs 태양 표면 약 5,500°C
FACTS = {'v_infall_kms': V_ESC_KMS, 'v_infall_mph': V_ESC_MPH, 'v_infall_kmh': V_ESC_KMH, 'v_infall_mi_per_s': V_ESC_MIS,
         'gravity_ratio_eq': G_RATIO, 'galileo_entry_mph': GAL_MPH, 'galileo_entry_kmh': GAL_KMH, 'galileo_entry_kms': GAL_KMS,
         'galileo_peak_g': GAL_G, 'galileo_minutes': GAL_MIN, 'galileo_depth_km': GAL_DEPTH_KM, 'galileo_depth_mi': GAL_DEPTH_MI,
         'galileo_final_bar': GAL_BAR, 'galileo_final_C': GAL_C, 'galileo_final_F': GAL_F, 'shock_vs_sun_surface': SHOCK_C / SUN_SURF_C}
CHECKS = [f'Infall from far away = escape velocity 59.5 km/s; 59.5*3600 = {V_ESC_KMH:,.0f} km/h = {V_ESC_MPH:,.0f} mph; 59.5/1.609 = {V_ESC_MIS:.1f} miles per second',
          f'Gravity ratio at equator, 1 bar: 23.12/9.78 = {G_RATIO:.2f}',
          f'Galileo probe entry 106,000 mph = {GAL_KMH:,.0f} km/h = {GAL_KMS:.1f} km/s',
          f'Final pressure 22.7 atm * 1.01325 = {GAL_BAR:.1f} bar; 152 C = {GAL_F:.0f} F',
          f'Shock layer about 15,500 C vs Sun surface about 5,500 C: {SHOCK_C / SUN_SURF_C:.1f}x hotter']

HOOK_NUM = {'en': (133000, 0), 'ko': (214000, 0)}
TX = {
 'en': dict(t1='What if you fell into Jupiter?', t2='{n} mph', next='Supervolcano?',
            l_nosurf='NO SOLID SURFACE', l_g='2.4x GRAVITY', l_plasma='PLASMA', l_probe='GALILEO PROBE 1995', l_shield='HEAT SHIELD',
            l_chute='PARACHUTE', l_lost='SIGNAL LOST', l_gas='GAS', l_liq='LIQUID HYDROGEN', l_met='METALLIC HYDROGEN', l_you='YOU',
            l_amm='AMMONIA CLOUDS', l_wat='WATER CLOUDS'),
 'ko': dict(t1='목성에 빠지면?', t2='시속 {n}km', next='슈퍼화산?',
            l_nosurf='단단한 땅 없음', l_g='중력 2.4배', l_plasma='플라스마', l_probe='갈릴레오 탐사선 1995', l_shield='방열판',
            l_chute='낙하산', l_lost='신호 끊김', l_gas='기체', l_liq='액체 수소', l_met='금속 수소', l_you='나',
            l_amm='암모니아 구름', l_wat='물 구름'),
}
CAPS = {
 'en': [(0.2, 2.0, f"{V_ESC_MIS:.0f} miles every single second"), (2.0, 4.0, 'And no ground to stop you'),
        (4.0, 7.0, f'Jupiter is gas and liquid, with {G_RATIO:.1f}x our gravity'),
        (7.0, 10.0, "The air ahead heats beyond the Sun's surface"),
        (10.0, 13.0, f'In 1995 NASA dropped a probe in at {GAL_MPH:,.0f} mph'),
        (13.0, 16.0, 'It braked at 200+ g behind a glowing heat shield'),
        (16.0, 19.0, f'It sent data for {GAL_MIN} minutes, {GAL_DEPTH_MI:.0f} miles deep'),
        (19.0, 22.0, f'Then it went silent at {GAL_BAR:.0f} bar and {GAL_F:.0f}°F'),
        (22.0, 25.0, 'Deeper, the gas squeezes into liquid hydrogen'),
        (25.0, 28.6, 'Then metal. You would vaporize long before that')],
 'ko': [(0.2, 2.0, f'1초에 {V_ESC_KMS}km를 날아가는 속도'), (2.0, 4.0, '그런데 내릴 땅이 없어요'),
        (4.0, 7.0, f'목성은 기체와 액체뿐, 중력은 {G_RATIO:.1f}배'),
        (7.0, 10.0, '앞쪽 공기가 태양 표면보다 뜨겁게 달아올라요'),
        (10.0, 13.0, f'1995년 NASA 탐사선이 시속 약 {GAL_KMH / 1e4:.0f}만km로 진입'),
        (13.0, 16.0, '방열판 뒤에서 200G 넘게 감속했어요'),
        (16.0, 19.0, f'자료를 보낸 시간 {GAL_MIN}분, 내려간 깊이 {GAL_DEPTH_KM:.0f}km'),
        (19.0, 22.0, f'{GAL_ATM:.0f}기압, {GAL_C:.0f}°C에서 신호가 끊겼어요'),
        (22.0, 25.0, '더 깊이 가면 수소 기체가 눌려 액체가 돼요'),
        (25.0, 28.6, '그다음은 액체 금속. 그 전에 증발해 버려요')],
}
SFX = [(0.0, 'rise', 0.8), (2.5, 'whoosh', 0.7), (4.0, 'whoosh', 0.8), (7.0, 'boom', 0.6), (10.0, 'whoosh', 0.8), (11.0, 'zap', 0.5),
       (15.0, 'splash', 0.5), (16.0, 'whoosh', 0.6), (17.0, 'beep', 0.5), (18.0, 'beep', 0.5), (19.0, 'beep', 0.5), (20.5, 'zap', 0.6),
       (22.0, 'whoosh', 0.8), (26.5, 'rumble', 0.6), (27.0, 'boom', 0.5)]

# ---------- 목성 그림 ----------
POLE = ramp('22222e', '3e3e50', '5e5e72', '7e7e92', '9e9eb0')
ZONE = ramp('5a4632', '8a7050', 'bca07a', 'e2cca4', 'f6ead0')
BELT = ramp('3a1e12', '663620', '94562e', 'b87644', 'd49a66')
BELT2 = ramp('3e2c22', '6a5038', '947454', 'b89a74', 'd4bc98')
EZ = ramp('5a4430', '8e6c48', 'c49a68', 'e8c48e', 'f8e2b8')
GRSR = ramp('4a1a10', '8a3020', 'b84a30', 'd86a44', 'f09060')
BANDS = [(-90, -55, POLE), (-55, -40, BELT2), (-40, -33, ZONE), (-33, -27, BELT2), (-27, -18, ZONE), (-18, -7, BELT), (-7, 7, EZ),
         (7, 18, BELT), (18, 27, ZONE), (27, 34, BELT2), (34, 45, ZONE), (45, 55, BELT2), (55, 91, POLE)]
PALS = np.array([POLE, ZONE, BELT, BELT2, EZ, GRSR])
PI = {id(POLE): 0, id(ZONE): 1, id(BELT): 2, id(BELT2): 3, id(EZ): 4}

def jup_tex(grs_lon=40.0):
    def f(lat, lon, v, X, Y):
        lr = np.radians(lon)
        lp = lat + 1.8 * np.sin(lr * 5 + lat * 0.25) + 0.9 * np.sin(lr * 11 - lat * 0.6)
        idx = np.zeros(lat.shape, int)
        for (a, b, rmp) in BANDS:
            idx[(lp >= a) & (lp < b)] = PI[id(rmp)]
        ed = (np.sin(lr * 9 + lp * 1.3) > 0.82) & (np.abs(lat) < 50)
        vv = np.clip(v + ed.astype(int) - (np.sin(lr * 6 - lp * 2.1) > 0.9), 0, 4)
        dl = (lat + 22) / 5.5; dn = ((lon - grs_lon + 540) % 360 - 180) / 12.0
        r2 = dl * dl + dn * dn
        g = r2 < 1
        idx[g] = 5; vv[g] = np.clip(v[g] + (r2[g] < 0.3) - (r2[g] > 0.75), 0, 4)
        rim = (r2 >= 1) & (r2 < 1.5); idx[rim] = 1
        for (ol, oo) in ((-40.5, grs_lon + 70), (-41, grs_lon + 95), (31, grs_lon - 60)):
            m = ((lat - ol) / 2.0) ** 2 + (((lon - oo + 540) % 360 - 180) / 4.0) ** 2 < 1
            idx[m] = 1; vv[m] = np.clip(v[m] + 1, 0, 4)
        return PALS[idx, vv]
    return f

def jsphere(img, cx, cy, R, rot, texfn, pitch=0.0, light=(-0.55, -0.3, 0.78), ambient=0.12):
    """정사영 구 + 앞으로 숙이기(pitch, 도): 위 가장자리에 적도 쪽이 보이게."""
    x0, x1 = max(0, int(cx - R - 2)), min(W, int(cx + R + 3)); y0, y1 = max(0, int(cy - R - 2)), min(H, int(cy + R + 3))
    if x0 >= x1 or y0 >= y1: return
    X = (XX[y0:y1, x0:x1] + 0.5 - cx) / R; Y = (YY[y0:y1, x0:x1] + 0.5 - cy) / R
    rr = X * X + Y * Y; m = rr <= 1
    Z = np.sqrt(np.clip(1 - rr, 0, 1))
    b = math.radians(pitch)
    Yp = Y * math.cos(b) - Z * math.sin(b); Zp = Y * math.sin(b) + Z * math.cos(b)
    lat = np.degrees(np.arcsin(np.clip(-Yp, -1, 1)))
    lon = (np.degrees(np.arctan2(X, Zp)) + rot + 540) % 360 - 180
    Lv = np.array(light, float); Lv = Lv / np.linalg.norm(Lv)
    shade = np.clip(X * Lv[0] + Y * Lv[1] + Z * Lv[2], 0, 1)
    v = np.clip((ambient + 0.9 * shade ** 0.8) * 4 + THR[y0:y1, x0:x1] - 0.5, 0, 4).astype(int)
    sub = img[y0:y1, x0:x1]
    sub[m] = texfn(lat[m], lon[m], v[m], X[m], Y[m])

def jupiter(img, cx, cy, R, rot, grs=40.0, pitch=0.0):
    jsphere(img, cx, cy, R, rot, jup_tex(grs), pitch=pitch)
    m = ell_mask(cx, cy, R, R)
    outline_out(img, m, OUT)

def space(img, t, seed=32):
    vgrad(img, smooth_cols([c('050714'), c('0a0d26'), c('10143a')], 10), 0, H)
    stars(img, t, 80, seed=seed)

def fire_trail(img, x, y, dx, dy, L, t, s=1.0):
    """머리 앞쪽 플라스마 + 뒤로 길게 끌리는 불꼬리. (dx,dy)=진행 방향 단위벡터."""
    px, py = -dy, dx
    cols = [c('fff8d0'), c('ffd860'), c('ff9a30'), c('e8501a'), c('8a2a14')]
    for i in range(int(L)):
        k = i / max(1, L)
        w = (1 + 3.5 * s * (1 - k) * (0.8 + 0.2 * math.sin(t * 30 + i)))
        for j in np.arange(-w, w + 0.1, 0.7):
            ci = min(4, int(k * 4 + abs(j) / max(1, w) * 1.5))
            put(img, x - dx * i + px * j, y - dy * i + py * j, cols[ci])
    glow_disc(img, x + dx * 2, y + dy * 2, 5 * s, c('ffe8a0'), 0.7)
    r = np.random.default_rng(int(t * 30) % 997)
    for k in range(10):   # 튀는 불똥
        a = r.random() * L; o = (r.random() - 0.5) * 12 * s
        put(img, x - dx * a + px * o, y - dy * a + py * o, cols[1 + int(r.random() * 3)])

def faller(img, x, y, ang, t, burn=1.0, s=1):
    dx, dy = math.cos(ang), math.sin(ang)
    if burn > 0.02: fire_trail(img, x, y, dx, dy, (10 + 26 * burn) * (1 + 0.4 * (s - 1)), t, (0.4 + 0.8 * burn) * (1 + 0.5 * (s - 1)))
    suit_person(img, x - dx * 3 * s, y - dy * 3 * s + 6 * s, rot=ang - math.pi / 2 + 0.3 * math.sin(t * 5), s=s, limbs=0.5 + 0.5 * math.sin(t * 7))

def hook_pose(th):
    p = ease((th + 1.2) / 5.2)
    x = -12 + 70 * p; y = 88 + 24 * p
    return x, y

def hook_art(ctx):
    img, th = ctx.img, ctx.th
    space(img, th)
    R = 50 * (1 + 0.02 * ctx.kp) * (1 + 0.04 * ease((th + 1.2) / 5.2))
    jupiter(img, 102, 134, R, 30 + th * 22, grs=60, pitch=-12)
    x, y = hook_pose(th)
    for k in range(6):  # 속도선
        o = (th * 140 + k * 37) % 120
        line(img, x - 30 - o * 0.9, y - 17 - o * 0.5 + k * 3 - 6, x - 22 - o * 0.9, y - 12 - o * 0.5 + k * 3 - 6, c('5a64a8'))
    faller(img, x, y, math.atan2(24, 70), th, burn=0.25 + 0.5 * ease((th + 1.2) / 5.2))

def cta_art(ctx):
    img, th = ctx.img, ctx.th
    space(img, th)
    jupiter(img, 102, 134, 50 * (1 + 0.02 * ctx.kp), 30 + th * 22, grs=60, pitch=-12)

# ---------- 장면 1: 구름 꼭대기로 확대, 땅 없음 + 플라스마 ----------
def s1(ctx):
    img, u, t = ctx.img, ctx.u, ctx.t
    space(img, t)
    z = ease(u / 2.6)
    R = 52 + 330 * z
    cy = 134 + (R - 52) * 0.97 + 24 * z      # 윗가장자리가 화면 아래쪽으로
    cx = 102 - 12 * z
    jupiter(img, cx, cy, R, 30 + t * 22, grs=60, pitch=-62 * z)
    if z > 0.6:   # 대기 테두리 빛
        D = np.hypot(XX + 0.5 - cx, YY + 0.5 - cy)
        for i, a in ((1, 0.45), (2, 0.28), (3, 0.14)):
            m = (D > R) & (D <= R + i * 2)
            img[m] = img[m] * (1 - a) + c('c8b48a') * a
    # 떨어지는 사람: 위에서 대기로
    p = ease((u - 0.2) / 5.6)
    x = 34 + 66 * p; y = 90 + 50 * p
    burn = ease((u - 2.4) / 1.6)
    if burn > 0.3:   # 충격파 호
        for k in range(3):
            rr = 9 + k * 4 + 2 * math.sin(t * 20 + k)
            for q in np.linspace(-1.2, 1.2, 40):
                a0 = math.atan2(50, 66) + q
                put(img, x + rr * math.cos(a0), y + rr * math.sin(a0), [c('fff4c0'), c('ffc060'), c('ff7a30')][k])
    faller(img, x, y, math.atan2(50, 66), t, burn=0.15 + 0.85 * burn, s=2)
    if 0.7 < u < 2.2: ctx.text(ctx.TX['l_nosurf'], 236, (255, 216, 90))
    if 2.2 < u < 3.7: ctx.text(ctx.TX['l_g'], 236, (255, 138, 42))
    if u > 3.6: ctx.text(ctx.TX['l_plasma'], (y - 18) * 1.5, (255, 216, 90), center=False, x=(x + 10) * 1.5)

# ---------- 대기 속 구름층 ----------
DECKS = [(c('d8c8a8'), c('a8946e')), (c('c8a070'), c('8a6640')), (c('8a6a50'), c('5a4434')), (c('5a6a80'), c('3a4658'))]
def cloud_layers(img, t, depth, wind=12.0, dark=0.0):
    """depth: 0..1 내려간 정도 → 배경색·구름 종류. 뭉게구름 3겹이 위로 흘러감(하강) + 옆바람."""
    sky = [mix(c('d0a878'), c('1a1420'), min(1, depth * 0.9 + dark)), mix(c('b08858'), c('120e1a'), min(1, depth * 0.9 + dark)),
           mix(c('987048'), c('0c0a14'), min(1, depth * 0.9 + dark))]
    vgrad(img, smooth_cols(sky, 9), 0, H)
    r = np.random.default_rng(7)
    for L in range(3):
        sp = 0.5 + 0.45 * L
        dk = min(3, int(depth * 3.2 + L * 0.35))
        lit, sh = DECKS[dk]
        fade = 0.45 - 0.2 * L
        lit = mix(mix(lit, sky[1], fade), c('0e0a14'), dark * 0.8); sh = mix(mix(sh, sky[1], fade), c('08060c'), dark * 0.8)
        for k in range(6):
            w = (22 + r.random() * 26) * (0.7 + 0.3 * L); y0, x0 = r.random() * 440, r.random() * 300
            y = (y0 - t * 52 * sp) % 440 - 70
            x = (x0 + t * wind * sp) % 300 - 60
            m = np.zeros((H, W), bool)
            for j in range(4):
                ex = x + (j - 1.5) * w * 0.32 + 3 * math.sin(k + j); ey = y - (3 + 3 * math.sin(j * 2.1 + k)) * (0.6 + 0.4 * L)
                m |= ell_mask(ex, ey, w * 0.3, w * 0.16)
            m |= ell_mask(x, y + w * 0.06, w * 0.62, w * 0.1)
            img[m] = sh
            hi = m & ~np.roll(m, -3, 0)
            hi2 = m & (YY < y - w * 0.02)
            img[hi2] = lit
            img[hi & ~hi2] = mix(lit, sh, 0.5)
            if L == 2: outline_out(img, m, mix(sh, c('000000'), 0.5))

SHR = ramp('1a100c', '3a2418', '5a3a26', '7a5236')
GOLDR = ramp('6a4a14', 'a87a24', 'd8a838', 'f4d070')
def probe(img, cx, cy, s, t, shield=True, glow=0.0):
    """갈릴레오 진입선(옆모습): 아래 = 뭉툭한 원뿔 방열판, 위 = 금박 뒷덮개. 진행 방향 = 아래."""
    if glow > 0:
        for k, (rr, col) in enumerate(((26, c('a83a1a')), (21, c('ff7a30')), (16, c('ffc060')), (11, c('fff4c0')))):
            for q in np.linspace(0.1, math.pi - 0.1, 90):
                fl = 1.6 * math.sin(t * 25 + q * 9 + k * 1.7) * glow
                put(img, cx + (rr + fl) * s * math.cos(q), cy + 2 * s + (rr * 0.62 + fl) * s * math.sin(q) * glow + 3 * s, col)
        glow_disc(img, cx, cy + 9 * s, 13 * s * glow, c('ffd080'), 0.6 * glow)
    # 뒷덮개(금박)
    back = [(cx - 11 * s, cy), (cx + 11 * s, cy), (cx + 5 * s, cy - 10 * s), (cx - 5 * s, cy - 10 * s)]
    m = mask_b = None
    from kit2430 import mask_poly, edge_of
    mb = mask_poly(back)
    xr = (XX + 0.5 - cx) / (11 * s)
    gi = np.clip(((-xr + 1) * 1.6).astype(int), 0, 3)
    img[mb] = np.array(GOLDR)[3 - gi[mb]]
    for yy in range(int(cy - 9 * s), int(cy), max(2, int(3 * s))):
        rect(img, cx - 9 * s + (cy - yy) * 0.55, yy, cx + 9 * s - (cy - yy) * 0.55, yy + 1, GOLDR[1])
    rect(img, cx - 5 * s, cy - 12 * s, cx + 5 * s + 1, cy - 10 * s, c('9a9aa8'))
    rect(img, cx - 2 * s, cy - 14 * s, cx + 2 * s + 1, cy - 12 * s, c('6a6a78'))
    if shield:
        pts = [(cx - 13 * s, cy), (cx + 13 * s, cy), (cx + 5 * s, cy + 6 * s), (cx - 5 * s, cy + 6 * s)]
        ms = mask_poly(pts) | (ell_mask(cx, cy + 6 * s, 5.2 * s, 2.2 * s) & (YY >= cy + 6 * s))
        si = np.clip(((-xr + 1) * 1.8).astype(int), 0, 3)
        col = np.array(SHR)[3 - si]
        if glow > 0.05: col = col * (1 - 0.6 * glow) + c('ff8a3a') * 0.6 * glow * (YY[..., None] > cy + 3 * s)
        img[ms] = col[ms]
        rect(img, cx - 13 * s, cy - 1, cx + 13 * s + 1, cy + 1, c('0e0806'))
        mb = mb | ms
    outline_out(img, mb, OUT)

def parachute(img, cx, cy, open_k, t, s=1.0):
    if open_k <= 0: return
    w = (4 + 18 * open_k) * s; top = cy - (30 + 14 * open_k) * s
    sway = 1.5 * math.sin(t * 2.2)
    m = ell_mask(cx + sway, top + 6, w, 7 + 3 * open_k) & (YY <= top + 6)
    img[m] = c('e8e8f0')
    stripe = m & ((((XX - cx - sway) / max(1, w) * 3).astype(int) % 2) == 0)
    img[stripe] = c('ff7a3a')
    outline_out(img, m, OUT)
    for k in (-1, -0.4, 0.4, 1):
        line(img, cx + sway + k * w, top + 6, cx + k * 3 * s, cy - 13 * s, c('b0b0c0'))

# ---------- 장면 2: 갈릴레오 탐사선 진입 ----------
def s2(ctx):
    img, u, t = ctx.img, ctx.u, ctx.t
    chute = ease((u - 4.4) / 0.8)
    speed = 1 - 0.85 * ease((u - 1.0) / 3.6)
    cloud_layers(img, t * (0.4 + 1.6 * speed), 0.05 + 0.08 * u / 6, wind=10)
    # 지나가는 속도 줄
    r = np.random.default_rng(3)
    for k in range(int(30 * speed)):
        x = r.random() * W; y = (r.random() * 260 - t * 400 * (0.6 + r.random())) % 260
        line(img, x, y, x, y + 6 + 10 * speed, mix(c('fff0c0'), c('c8a070'), 0.5))
    glow = max(0.0, 1 - ease((u - 2.6) / 1.8))
    sh_drop = ease((u - 5.0) / 0.9)
    cx = 90 + 2 * math.sin(t * 9) * glow; cy = 140 + 8 * chute
    parachute(img, cx, cy, chute, t, 1.25)
    probe(img, cx, cy, 1.6, t, shield=sh_drop < 0.02, glow=glow)
    if sh_drop > 0.02:   # 방열판 떨어져 나감
        from kit2430 import mask_poly
        sy = cy + 4 + 90 * sh_drop * sh_drop; sx = cx + 14 * sh_drop
        m = mask_poly([(sx - 20, sy), (sx + 20, sy), (sx + 8, sy + 9), (sx - 8, sy + 9)]); img[m] = SHR[2]
        img[m & (XX < sx - 4)] = SHR[3]; outline_out(img, m, OUT)
    if glow > 0.2:   # 불똥이 위로
        r2 = np.random.default_rng(int(t * 30))
        for k in range(24):
            a = r2.random(); x = cx + (r2.random() - 0.5) * 34
            put(img, x, cy + 10 - a * 60, [c('fff4c0'), c('ffc060'), c('ff7a30')][k % 3])
    # 숫자 판
    v = (GAL_MPH if ctx.L == 'en' else GAL_KMH) * (0.04 + 0.96 * (1 - ease((u - 1.0) / 3.2)))
    if u < 4.6: ctx.text(ctx.TX['l_probe'], 124, (255, 216, 90))
    if u < 4.6:
        ctx.text((f'{v:,.0f} mph' if ctx.L == 'en' else f'{v:,.0f} km/h'), 142, WHITE)
    gg = GAL_G * math.sin(math.pi * min(1, max(0, (u - 1.0) / 3.0)))
    if 1.0 < u < 4.6:
        ctx.text(f'{gg:,.0f} g', 160, (255, 138, 42))
    if 1.4 < u < 4.4: ctx.text(ctx.TX['l_shield'], (cy + 22) * 1.5, (255, 216, 90))
    if u > 4.8: ctx.text(ctx.TX['l_chute'], (cy - 46) * 1.5, (255, 216, 90), center=False, x=(cx + 26) * 1.5)

# ---------- 장면 3: 낙하산 하강, 압력·온도, 신호 끊김 ----------
def s3(ctx):
    img, u, t = ctx.img, ctx.u, ctx.t
    k = min(1.0, u / 5.0)
    cloud_layers(img, t * 0.9, 0.2 + 0.75 * k, wind=16, dark=0.1 * k)
    cx = 90 + 6 * math.sin(t * 1.4); cy = 158 + 2 * math.sin(t * 2.6)
    lost = u > 4.4
    parachute(img, cx, cy, 1.0, t, 0.72)
    probe(img, cx, cy, 0.85, t, shield=False)
    if not lost:
        for j in range(3):
            ph = (t * 1.5 + j / 3) % 1
            rr = 6 + ph * 26
            for q in np.linspace(-2.4, -0.7, 22):
                put(img, cx + rr * math.cos(q), cy - 6 + rr * math.sin(q), mix(c('7ae8ff'), c('1a1420'), ph))
    # 계기: 왼쪽 압력, 오른쪽 온도
    bar = 0.4 + (GAL_BAR - 0.4) * ease(u / 4.4)
    gauge(img, 30, 152, 15, bar / 25.0, c('ff5a3a'))
    tc = -110 + (GAL_C + 110) * ease(u / 4.4)
    thermometer(img, 152, 120, 34, (tc + 120) / 290.0, c('ff5a3a'), t)
    ctx.text(f'{bar:.0f} bar' if ctx.L == 'en' else f'{bar * 0.987:.0f}기압', 244, WHITE, center=False, x=18)
    tl = (f'{-166 + (GAL_F + 166) * ease(u / 4.4):.0f}°F' if ctx.L == 'en' else f'{tc:.0f}°C')
    ctx.text(tl, 244, WHITE, center=False, x=212)
    mins = GAL_MIN * ease(u / 4.4)
    ctx.text(f'T+ {mins:02.0f} min' if ctx.L == 'en' else f'{mins:02.0f}분', 121, (255, 216, 90))
    dep = (GAL_DEPTH_MI if ctx.L == 'en' else GAL_DEPTH_KM) * ease(u / 4.4)
    ctx.text(f'-{dep:.0f} mi' if ctx.L == 'en' else f'-{dep:.0f} km', 137, (190, 196, 230))
    lab = ctx.TX['l_amm'] if u < 2.4 else ctx.TX['l_wat']
    if u < 4.4: ctx.text(lab, 153, (220, 210, 190))
    if lost and int(t * 4) % 2 == 0: ctx.text(ctx.TX['l_lost'], 153, (255, 90, 90))

# ---------- 장면 4: 속 구조, 액체 수소 → 금속 수소 ----------
LIQ = ramp('101a34', '18284a', '223a62', '2e4c7a')
MET = ramp('4a5a80', '6a7ea8', '9ab0d8', 'c8d8f4', 'eef4ff')
def s4(ctx):
    img, u, t = ctx.img, ctx.u, ctx.t
    space(img, t, 9)
    cy0 = 372 - 34 * ease(u / 6.5); cx0 = 90
    D = np.hypot(XX + 0.5 - cx0, YY + 0.5 - cy0)
    A = np.arctan2(YY + 0.5 - cy0, XX + 0.5 - cx0)
    Ro, Rg, Rl = 292, 278, 236
    # 기체층: 띠 색
    gm = (D <= Ro) & (D > Rg)
    band = ((D - Rg) / (Ro - Rg) * 4 + 0.6 * np.sin(A * 40 + t * 2)).astype(int) % 3
    pal = np.array([ZONE[3], BELT[3], ZONE[2]])
    img[gm] = pal[band[gm]]
    # 액체 수소: 물결
    lm = (D <= Rg) & (D > Rl)
    wv = np.sin(D * 0.5 - t * 3 + np.sin(A * 30 + t) * 2)
    li = np.clip(((D - Rl) / (Rg - Rl) * 2.2 + (wv > 0.6)).astype(int), 0, 3)
    img[lm] = np.array(LIQ)[li[lm]]
    # 금속 수소: 반짝이는 흐름
    mm = D <= Rl
    sh = np.sin(A * 26 + D * 0.18 - t * 2.4) + 0.6 * np.sin(A * 61 - D * 0.33 + t * 3.1)
    mi = np.clip(((D - Rl + 70) / 70 * 2.0 + (np.abs(sh) > 1.25) + (np.abs(np.sin(A * 90 - t * 4 + D * 0.05)) > 0.985)).astype(int), 0, 4)
    img[mm] = np.array(MET)[mi[mm]]
    for rr in (Ro, Rg, Rl):
        e = (np.abs(D - rr) < 0.6)
        img[e] = OUT
    # 위 대기 빛
    for i, a in ((2, 0.4), (4, 0.22), (6, 0.1)):
        m = (D > Ro) & (D <= Ro + i)
        img[m] = img[m] * (1 - a) + c('c8b48a') * a
    # 사람 점: 내려감 → 증발
    d_k = ease((u - 0.3) / 4.2)
    rdot = Ro - 6 - d_k * (Ro - Rl + 4)
    cx0d = cx0; cx0 = 44
    py = cy0 - math.sqrt(rdot ** 2 - (cx0 - cx0d) ** 2)
    yb = cy0 - math.sqrt(Ro ** 2 - (cx0 - cx0d) ** 2)
    gone = ease((u - 4.3) / 0.5)
    if gone < 1:
        hot = ease((u - 2.0) / 2.4)
        fdisc(img, cx0, py, 3.5 + 3 * hot, mix(c('ffd060'), c('ff5a2a'), hot))
        fdisc(img, cx0, py, 2, c('fff8e0'))
        line(img, cx0, py - 6, cx0, yb - 4, c('ffd85a'))
        ctx.text(ctx.TX['l_you'], (py - 8) * 1.5, (255, 255, 255), center=False, x=(cx0 + 9) * 1.5)
    if u > 4.3:
        r = np.random.default_rng(4)
        q = (u - 4.3)
        for k in range(40):
            a = r.random() * 6.28; s = 10 + r.random() * 40
            put(img, cx0 + math.cos(a) * s * q, py + math.sin(a) * s * q - 8 * q, [c('fff4c0'), c('ffc060'), c('ff7a30')][k % 3])
        if q < 0.25: flash(img, 0.5 * (1 - q / 0.25), c('fff0c0'))
    # 이름표(층 가운데)
    def lab(key, r0, r1, col):
        y = cy0 - (r0 + r1) / 2
        if 96 < y < 172: ctx.text(ctx.TX[key], y * 1.5 - 8, col, center=False, x=112)
    cx0 = cx0d
    lab('l_gas', Ro, Rg, (255, 240, 200))
    if u > 0.8: lab('l_liq', Rg, Rl, (190, 210, 255))
    if u > 2.6: lab('l_met', Rl, Rl - 34, (255, 216, 90))

SCENES = [(4.0, 10.0, s1), (10.0, 16.0, s2), (16.0, 22.0, s3), (22.0, 29.0, s4)]

META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'series': 'What If', 'ep': N,
        'title': 'What if you fell into Jupiter? 133,000 mph and no ground',
        'hook': f'Falling in from far away, you would hit Jupiter at about {V_ESC_MPH:,.0f} mph ({V_ESC_KMS} km/s), and there is no surface to land on.',
        'body': [f'[No ground] Jupiter is mostly hydrogen and helium gas and liquid, with about {G_RATIO:.1f}x Earth\'s gravity at the cloud tops.',
                 f'[The real test] NASA\'s Galileo probe hit the atmosphere in 1995 at {GAL_MPH:,.0f} mph, braked at over 200 g, and sent data for {GAL_MIN} minutes.',
                 f'It went silent about {GAL_DEPTH_MI:.0f} miles down, at about {GAL_BAR:.0f} bar and {GAL_F:.0f}°F ({GAL_C:.0f}°C).',
                 '[Deeper] Pressure squeezes hydrogen into a liquid, then into an electrically conducting liquid metal.',
                 'Simplified for a short video; visuals made with code for explanation.'],
        'extra_tags': ['what if you fell into jupiter', 'jupiter', 'falling into jupiter', 'galileo probe', 'metallic hydrogen',
                       'gas giant', 'jupiter atmosphere', 'space facts', 'astronomy', 'what if'],
        'sources': ['NASA NSSDC Jupiter Fact Sheet (nssdc.gsfc.nasa.gov/planetary/factsheet/jupiterfact.html)',
                    'NASA Science: Galileo Jupiter Atmospheric Probe (science.nasa.gov/mission/galileo-jupiter-atmospheric-probe)',
                    'NASA Science: Jupiter Facts (science.nasa.gov/jupiter/jupiter-facts)',
                    'NASA Ames: Galileo Probe quick-look science summary (1996)'],
        'next': 'What If #33: Yellowstone erupted', 'bonus': f'The probe was likely crushed, melted and vaporized within hours after its signal ended.', 'question': 'Would you send a camera in next?'},
 'ko': {'channel': 'whatif_ko', 'series': '만약에', 'ep': N,
        'title': f'목성에 빠지면? 시속 약 21만km, 땅은 없다',
        'hook': f'멀리서 목성으로 떨어지면 약 초속 {V_ESC_KMS}km(시속 약 21만km)로 들어가고, 내릴 땅이 없어요.',
        'body': [f'[땅이 없다] 목성은 대부분 수소·헬륨 기체와 액체예요. 구름 꼭대기 중력은 지구의 약 {G_RATIO:.1f}배.',
                 f'[실제 실험] 1995년 NASA 갈릴레오 탐사선이 시속 약 17만km로 진입해 200G 넘게 감속하고 {GAL_MIN}분 동안 자료를 보냈어요.',
                 f'약 {GAL_DEPTH_KM:.0f}km 아래, 약 {GAL_ATM:.0f}기압·{GAL_C:.0f}°C에서 신호가 끊겼어요.',
                 '[더 깊이] 압력이 수소를 액체로, 더 깊이선 전기가 통하는 액체 금속으로 만들어요.',
                 '짧은 영상을 위해 단순화했어요. 그림은 설명용으로 코드로 만들었어요.'],
        'extra_tags': ['목성', '목성에 빠지면', '갈릴레오 탐사선', '금속 수소', '가스 행성', '우주 상식', '천문학', '만약에'],
        'sources': ['NASA NSSDC Jupiter Fact Sheet', 'NASA Science: Galileo Jupiter Atmospheric Probe', 'NASA Science: Jupiter Facts'],
        'next': '만약에 #33 옐로스톤이 터지면?', 'bonus': '탐사선은 신호가 끊긴 뒤 몇 시간 안에 녹고 증발했을 거예요.', 'question': '다음엔 카메라를 보내 볼까요?'},
}
