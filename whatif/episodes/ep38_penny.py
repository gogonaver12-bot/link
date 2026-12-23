"""만약에 #38 — 엠파이어 스테이트 빌딩에서 동전을 떨어뜨리면? / What if you dropped a penny from the Empire State Building?  (STYLE v2)"""
import math, numpy as np
from whatif_core import *
from kit2430 import vgrad, smooth_cols, stars, ellipse, ell_mask, edge_of, outline_out, line, poly, mix, sparkle, OUT

N = 38
STYLE = 'v2'
# --- 사실 ---
G = 9.80665                      # m/s²
FT = 0.3048
H_ROOF_FT = 1250.0               # ESB 공식: 지붕(최고층) 1,250 ft (esbnyc.com facts & figures)
H_ROOF_M = H_ROOF_FT * FT        # 381.0 m
H_TIP_FT = 1454.0                # 안테나 끝
M_PENNY = 2.5e-3                 # kg, US Mint: 2.50 g
V_TERM_MPH = 25.0                # Bloomfield(UVA) 풍동·풍선 실험: 약 25 mph (Scientific American / Live Science)
V_TERM = V_TERM_MPH * 0.44704    # m/s
V_TERM_KMH = V_TERM * 3.6
D_TERM_FT = 50.0                 # 약 50 ft(15 m) 떨어지면 종단속도
D_TERM_M = 15.0
V_VAC = math.sqrt(2 * G * H_ROOF_M)            # 공기 없으면
V_VAC_MPH = V_VAC / 0.44704
V_VAC_KMH = V_VAC * 3.6
T_VAC = math.sqrt(2 * H_ROOF_M / G)
E_VAC = 0.5 * M_PENNY * V_VAC ** 2
E_REAL = 0.5 * M_PENNY * V_TERM ** 2
E_RATIO = E_VAC / E_REAL
T_REAL = (H_ROOF_M - D_TERM_M) / V_TERM + 2.5   # 처음 15 m 약 2.5초 + 나머지 등속
FACTS = {'roof_ft': H_ROOF_FT, 'roof_m': H_ROOF_M, 'penny_g': M_PENNY * 1e3, 'v_vacuum_ms': V_VAC, 'v_vacuum_mph': V_VAC_MPH,
         'v_vacuum_kmh': V_VAC_KMH, 't_vacuum_s': T_VAC, 'v_terminal_mph': V_TERM_MPH, 'v_terminal_kmh': V_TERM_KMH,
         'e_vacuum_J': E_VAC, 'e_real_J': E_REAL, 'energy_ratio': E_RATIO, 't_real_s_est': T_REAL, 'nyc_speed_limit_mph': 25}
CHECKS = [f'Roof 1,250 ft x 0.3048 = {H_ROOF_M:.1f} m',
          f'No air: v = sqrt(2*9.80665*{H_ROOF_M:.1f}) = {V_VAC:.1f} m/s = {V_VAC_MPH:.0f} mph = {V_VAC_KMH:.0f} km/h, time sqrt(2h/g) = {T_VAC:.1f} s',
          f'Measured terminal speed about 25 mph = {V_TERM:.2f} m/s = {V_TERM_KMH:.0f} km/h, reached after about 50 ft (15 m)',
          f'Energy, 2.5 g penny: 0.5*0.0025*{V_VAC:.1f}^2 = {E_VAC:.2f} J vs 0.5*0.0025*{V_TERM:.2f}^2 = {E_REAL:.3f} J -> {E_RATIO:.0f}x less',
          f'Real fall time estimate: ({H_ROOF_M:.0f}-15)/{V_TERM:.2f} + ~2.5 s = {T_REAL:.0f} s (about half a minute)']

HOOK_NUM = {'en': (V_TERM_MPH, 0), 'ko': (V_TERM_KMH, 0)}
TX = {
 'en': dict(t1='Penny off the Empire State?', t2='just {n} mph', next='To Proxima?',
            l_h='1,250 ft', l_noair='NO AIR', l_air='AIR', l_leaf='LEAF', l_speed='SPEED', l_fall='FALL', l_vac='193', l_real='25',
            l_50='50 ft', l_mph='mph', l_e1='193 mph', l_e2='25 mph', l_x='60x', l_sting='STING!', l_unit='mph'),
 'ko': dict(t1='엠파이어에서 동전을?', t2='겨우 {n}km/h', next='프록시마로?',
            l_h='381 m', l_noair='공기 없음', l_air='공기', l_leaf='낙엽', l_speed='속도', l_fall='낙하', l_vac='311', l_real='40',
            l_50='15 m', l_mph='km/h', l_e1='311km/h', l_e2='40km/h', l_x='60배', l_sting='따끔!', l_unit='km/h'),
}
CAPS = {
 'en': [(0.2, 2.0, "That's New York's street speed limit"), (2.0, 4.0, "Here's why it can't kill you"),
        (4.0, 7.0, f'You drop a 2.5 gram penny from 1,250 feet'),
        (7.0, 10.0, f'With no air, it would hit {V_VAC_MPH:.0f} mph'),
        (10.0, 13.0, 'But air pushes hard on its flat face'),
        (13.0, 16.0, 'So it flips and flutters like a falling leaf'),
        (16.0, 19.0, 'After about 50 feet it stops speeding up'),
        (19.0, 22.0, 'Then it drifts down at about 25 mph'),
        (22.0, 25.0, f'That hits with {E_RATIO:.0f}x less energy than {V_VAC_MPH:.0f} mph'),
        (25.0, 28.6, 'So it stings like a flick, but it cannot kill')],
 'ko': [(0.2, 2.0, '뉴욕 시내 제한속도와 같아요'), (2.0, 4.0, '사람을 못 죽이는 이유는'),
        (4.0, 7.0, f'2.5g 동전을 381m 높이에서 놓아요'),
        (7.0, 10.0, f'공기가 없다면 {V_VAC_KMH:.0f}km/h까지 빨라져요'),
        (10.0, 13.0, '하지만 납작한 면을 공기가 세게 밀어요'),
        (13.0, 16.0, '그래서 낙엽처럼 뒤집히며 팔랑거려요'),
        (16.0, 19.0, '약 15m만 떨어지면 더 빨라지지 않아요'),
        (19.0, 22.0, f'그 뒤로는 약 {V_TERM_KMH:.0f}km/h로 내려와요'),
        (22.0, 25.0, f'부딪히는 에너지는 {E_RATIO:.0f}분의 1'),
        (25.0, 28.6, '그래서 꿀밤처럼 따끔할 뿐, 죽지 않아요')],
}
SFX = [(0.0, 'whoosh', 0.9), (1.6, 'ding', 0.5), (4.0, 'whoosh', 0.8), (7.0, 'rise', 0.7), (9.0, 'boom', 0.45),
       (10.0, 'whoosh', 0.8), (13.0, 'whoosh', 0.5), (16.0, 'whoosh', 0.8), (18.0, 'beep', 0.5), (19.5, 'tick', 0.6),
       (22.0, 'whoosh', 0.8), (23.5, 'zap', 0.5), (26.5, 'ding', 0.7), (27.0, 'tick', 0.6)]

# ---------- 그림 도구 (이 편 전용) ----------
COPPER = ramp('4a200c', '8a4418', 'c06a30', 'e89858', 'ffd0a0')
STONE_L = ramp('3a3650', '5a5878', '8a88a8', 'b8b6d0')
STONE_D = ramp('201e34', '302e4a', '45436a', '5a587e')

def sky(img, t, dusk=1.0):
    cols = smooth_cols([c('12123a'), c('2a2260'), c('6a3a7a'), c('c0607a'), c('f0a070')], 14)
    vgrad(img, cols, 0, 200)
    stars(img, t, 40, seed=38, ymax=90)

def skyline(img, base, t, seed=7, h0=6, h1=26, scroll=0.0):
    r = np.random.default_rng(seed); x = -20 - (scroll % 40)
    while x < W + 10:
        bw = 5 + int(r.random() * 9); bh = h0 + int(r.random() * (h1 - h0))
        rect(img, x, base - bh, x + bw - 1, base, c('161634'))
        rect(img, x, base - bh, x + 1, base, c('20204a'))
        for wy in range(int(base - bh + 2), int(base - 1), 3):
            for wx in range(int(x + 2), int(x + bw - 2), 2):
                if r.random() < 0.3 and math.sin(t * 2 + wx * 0.7 + wy) > -0.6: put(img, wx, wy, c('ffd27a'))
        x += bw + int(r.random() * 2)
    rect(img, 0, base, W, H, c('0c0c22'))

ESB_SEG = [(0.17, 0.0, 0.05), (0.12, 0.05, 0.24), (0.085, 0.24, 0.66), (0.075, 0.66, 0.85), (0.055, 0.85, 0.90),
           (0.04, 0.90, 0.94), (0.022, 0.94, 1.0)]

def esb(img, cx, base, h, t, glow=True):
    """엠파이어 스테이트 빌딩(아르데코 계단식). 왼쪽 밝은 면·오른쪽 그림자·창문 반짝·외곽선·안테나."""
    m = np.zeros((H, W), bool)
    for (hw, b0, b1) in ESB_SEG:
        x0, x1 = cx - max(1.5, hw * h), cx + max(1.5, hw * h)
        y0, y1 = base - b1 * h, base - b0 * h
        m |= (XX >= x0) & (XX < x1) & (YY >= y0) & (YY < y1)
    lit = m & (XX < cx - 0.5)
    img[m] = STONE_D[2]; img[lit] = STONE_L[2]
    img[m & (XX < cx - h * 0.05) & (XX >= cx - h * 0.075)] = STONE_L[3]
    # 세로 기둥(piers)과 창문
    r = np.random.default_rng(38)
    ys, xs = np.nonzero(m & ((XX.astype(int) % 2) == 0) & ((YY.astype(int) % 3) == 1))
    ph = r.random(len(xs)) * 6.28
    on = np.sin(t * 1.5 + ph) > 0.55
    img[ys[on], xs[on]] = c('ffd27a')
    img[ys[~on], xs[~on]] = np.where((xs[~on] < cx)[:, None], STONE_L[1], STONE_D[1])
    outline_out(img, m, OUT)
    # 안테나 + 빨간 불
    top = base - h
    line(img, cx, top, cx, top - h * 0.163, c('c8c8e0'))
    line(img, cx - 1, top - 2, cx - 1, top - h * 0.06, c('8a88a8'))
    if math.sin(t * 4) > 0: put(img, cx, top - h * 0.163 - 1, c('ff3030')); put(img, cx, top - h * 0.163 - 2, c('ff8080'))
    if glow:   # 꼭대기 조명
        for k in range(3):
            put(img, cx - 2 + k * 2, top + h * 0.06, c('fff0b0'))
    return m

def penny(img, cx, cy, r, phi, psi=0.0):
    """동전: phi = 뒤집힘 각도(납작하게 보이는 정도), psi = 기울기. 구리 4단 명암 + 테두리 + 옆면."""
    sy = math.cos(phi); ry = max(0.8, r * abs(sy))
    x0, x1 = int(cx - r - 3), int(cx + r + 4); y0, y1 = int(cy - r - 3), int(cy + r + 4)
    x0, y0 = max(0, x0), max(0, y0); x1, y1 = min(W, x1), min(H, y1)
    if x0 >= x1 or y0 >= y1: return
    X = XX[y0:y1, x0:x1] + 0.5 - cx; Y = YY[y0:y1, x0:x1] + 0.5 - cy
    cp, sp = math.cos(psi), math.sin(psi)
    u = (X * cp + Y * sp) / r; v = (-X * sp + Y * cp) / ry
    face = u * u + v * v <= 1
    # 옆면(두께): 아래쪽으로 1~2칸
    th = max(1, int(round(2 * abs(math.sin(phi)) * r / 10 + 0.6)))
    v2 = (-X * sp + (Y - th) * cp) / ry
    side = (u * u + v2 * v2 <= 1) & ~face
    sub = img[y0:y1, x0:x1]
    sub[side] = COPPER[0]
    front = sy >= 0
    base_k = 3 if front else 2
    kk = np.full(u.shape, base_k)
    kk[(u + v) < -0.55] = base_k + 1
    kk[(u + v) > 0.75] = base_k - 1
    kk = np.clip(kk, 0, 4)
    sub[face] = COPPER[kk[face]]
    rr = u * u + v * v
    rim = face & (rr > 0.6) & (rr < 0.78)
    sub[rim & ((u + v) < 0)] = COPPER[min(4, base_k + 1)]
    sub[rim & ((u + v) >= 0)] = COPPER[base_k - 2]
    if abs(sy) > 0.35 and r >= 6:   # 옆얼굴 무늬(작은 언덕) — 앞면일 때만
        prof = face & ((u - 0.05) ** 2 / 0.10 + (v + 0.02) ** 2 / 0.2 <= 1)
        sub[prof] = COPPER[base_k - 1]
        sub[prof & ((u + v) < -0.1)] = COPPER[min(4, base_k + 1)]
    m = face | side
    full = np.zeros((H, W), bool); full[y0:y1, x0:x1] = m
    outline_out(img, full, OUT)
    if abs(sy) > 0.5 and r >= 4: put(img, cx - r * 0.4, cy - ry * 0.45, c('fff4d8'))

def speed_lines(img, t, n=18, speed=160, seed=1, x0=0, x1=W, y0=80, y1=190, col=None):
    r = np.random.default_rng(seed); col = c('c8c8f0') if col is None else col
    for i in range(n):
        x = x0 + r.random() * (x1 - x0); L = 6 + r.random() * 12; ph = r.random() * (y1 - y0 + 30)
        y = y1 - ((t * speed * (0.7 + r.random() * 0.6) + ph) % (y1 - y0 + 30))
        line(img, x, y, x, y + L, col * (0.5 + 0.5 * r.random()))

def facade(img, x0, x1, scroll, t, night=1.0):
    """가까이 본 건물 벽: 석회암 기둥 + 창 줄, scroll 만큼 위로 흐름."""
    rect(img, x0, 0, x1, 200, STONE_L[1])
    for x in range(int(x0), int(x1)):
        k = (x - int(x0)) % 12
        if k in (0, 1): img[0:200, x] = STONE_L[3] if k == 0 else STONE_L[2]
        elif k == 11: img[0:200, x] = STONE_D[1]
    for y in range(0, 200):
        yy = (y + scroll) % 14
        if 2 <= yy < 10:
            for x in range(int(x0), int(x1)):
                k = (x - int(x0)) % 12
                if 3 <= k <= 9:
                    seed = int((y + scroll) // 14) * 31 + int((x - x0) // 12) * 7
                    lit = (seed * 2654435761 % 97) < 35
                    img[y, x] = c('ffd27a') if lit and k > 3 else (c('1a1a3a') if k > 3 else c('101028'))
        elif yy == 10:
            img[y, int(x0):int(x1)] = STONE_D[2]
    edge = int(x0)
    img[0:200, max(0, edge - 1)] = OUT

def leaf(img, cx, cy, s, ang):
    pts = []
    for k in range(10):
        a = k / 10 * 2 * math.pi
        rr = s * (1.0 if k in (0, 5) else 0.45 + 0.1 * math.cos(a * 2))
        px, py = math.cos(a) * rr, math.sin(a) * rr * 0.5
        pts.append((cx + px * math.cos(ang) - py * math.sin(ang), cy + px * math.sin(ang) + py * math.cos(ang)))
    m = poly(img, pts, c('d88a28'), outline=None)
    img[m & (YY > cy)] = c('a85a18')
    outline_out(img, m, OUT)
    line(img, cx - s * math.cos(ang), cy - s * math.sin(ang), cx + s * math.cos(ang), cy + s * math.sin(ang), c('7a3a10'))

def person(img, x, y, ph, rub=0.0, s=3):
    """큰 도트 사람(3배): 걷기, rub>0이면 머리 문지르기."""
    leg = int(round(math.sin(ph * 6.28) * 1.6))
    P = []
    hair, skin, shirt, pants, shoe = c('2a1a10'), c('e8b890'), c('3a7ae0'), c('2a3050'), c('101018')
    for dx in range(-1, 2): P += [(dx, -12, hair)]
    for dx in range(-1, 2):
        P += [(dx, -11, skin), (dx, -10, skin)]
    P += [(1, -11, OUT)]   # 눈
    for dy in range(-9, -4):
        for dx in range(-2, 3): P.append((dx, dy, shirt if dx > -2 else shirt * 0.75))
    for dy in range(-4, -1):
        P += [(-1 - (leg > 0), dy, pants), (1 + (leg < 0), dy, pants)]
    P += [(-1 - (leg > 0), -1, shoe), (1 + (leg < 0), -1, shoe)]
    if rub > 0:   # 팔 들어 머리 문지름
        P += [(2, -10, shirt), (2, -11, skin), (1 + int(round(math.sin(rub * 20))), -12, skin)]
    else:
        sw = int(round(math.sin(ph * 6.28)))
        P += [(-3, -8 + sw, skin), (3, -8 - sw, skin)]
    m = np.zeros((H, W), bool)
    for (dx, dy, col) in P:
        x0, y0 = int(x + dx * s), int(y + dy * s)
        rect(img, x0, y0, x0 + s, y0 + s, col)
        m[max(0, y0):max(0, min(H, y0 + s)), max(0, x0):max(0, min(W, x0 + s))] = True
    outline_out(img, m, OUT)

# ---------- 장면 ----------
def hook_scene(ctx, slow=1.0, cy=128, R=20):
    img, th = ctx.img, ctx.th
    sky(img, th)
    sc = th * 70 * slow
    skyline(img, 210, th, scroll=sc * 0.1)
    facade(img, 132, W, sc, th)
    speed_lines(img, th, 20, 150 * slow, seed=3, x0=6, x1=128)
    phi = th * 7.0 * slow + 0.4; psi = 0.5 * math.sin(th * 2.3)
    r = R * (1 + 0.03 * ctx.kp)
    penny(img, 68 + 6 * math.sin(th * 1.7), cy + 3 * math.sin(th * 3.1), r, phi, psi)
    if math.sin(th * 5) > 0.7: sparkle(img, 56, cy - 16, th * 9, c('fff4d8'))

def hook_art(ctx):
    hook_scene(ctx, 1.0)

def cta_art(ctx):
    hook_scene(ctx, 1.0, cy=108, R=15)

def s1(ctx):  # 4~10: 빌딩 전체, 높이 막대, 공기 없을 때 낙하
    img, u, t = ctx.img, ctx.u, ctx.t
    sky(img, t)
    z = 1 + 0.10 * ease(u / 6.0)
    base = 182; h = 86 * z; cx = 78
    skyline(img, base, t, seed=5, scroll=u * 3)
    for k in range(3):   # 구름
        x = (k * 70 + t * 9) % 240 - 30; y = 100 + k * 22
        ellipse(img, x, y, 14, 2.5, c('a06a8a')); ellipse(img, x + 4, y - 1, 8, 2, c('c8869a'))
    esb(img, cx, base, h, t)
    top = base - h
    # 높이 막대 (왼쪽)
    g = eob((u - 0.4) / 1.0)
    bx = 24
    if g > 0:
        yt = base - h * g
        line(img, bx, base, bx, yt, c('ff8a2a')); line(img, bx - 3, base, bx + 3, base, c('ff8a2a'))
        line(img, bx - 3, yt, bx + 3, yt, c('ff8a2a'))
        if g > 0.95: ctx.text(ctx.TX['l_h'], (top + h * 0.3) * 1.5 - 8, V2_YELLOW, center=False, x=4)
    # 동전: 지붕 위에서 반짝 → 공기 없는 낙하(3초부터 2.4초 주기)
    px = cx + h * 0.11
    if u < 3.0:
        penny(img, px, top + 2 + math.sin(u * 3) * 0.6, 3, u * 3, 0)
        if math.sin(u * 6) > 0.3: sparkle(img, px, top - 1, u * 9, c('fff4d8'))
    else:
        T = 2.4; q = (u - 3.0) % T; f = min(1.0, q / 1.6)
        y = top + 2 + (base - 4 - top) * f * f
        for k in range(1, 5):   # 잔상
            fk = max(0, f - k * 0.05); put(img, px, top + 2 + (base - 4 - top) * fk * fk, COPPER[2] * (1 - k * 0.2))
        penny(img, px, y, 3, 1.0, 0)
        vmph = V_VAC_MPH * f if ctx.L == 'en' else V_VAC_KMH * f
        ctx.text(ctx.TX['l_noair'], 140, (255, 138, 42), center=False, x=172)
        ctx.text(f'{vmph:,.0f} ' + ctx.TX['l_unit'], 160, WHITE, center=False, x=172)
        if f >= 1.0 and q < 2.0:
            a = 1 - (q - 1.6) / 0.4
            for k in range(8):
                ang = k / 8 * 2 * math.pi
                line(img, px, base - 4, px + math.cos(ang) * 7 * (1 - a + 0.3), base - 4 + math.sin(ang) * 4 * (1 - a + 0.3), c('ffd27a'))

def s2(ctx):  # 10~16: 공기가 납작한 면을 밀어 팔랑팔랑 + 낙엽
    img, u, t = ctx.img, ctx.u, ctx.t
    sky(img, t)
    sc = t * 18
    facade(img, 150, W, sc, t)
    # 올라오는 공기 흐름
    r = np.random.default_rng(11)
    for i in range(26):
        x = 8 + r.random() * 136; L = 5 + r.random() * 8; ph = r.random() * 130
        y = 190 - ((t * 60 * (0.8 + 0.4 * r.random()) + ph) % 120)
        line(img, x, y, x, y + L, c('7fe8ff') * (0.45 + 0.4 * r.random()))
    # 동전 지그재그 팔랑 (낙엽처럼)
    sw = math.sin(u * 2.4)
    px = 78 + 34 * sw; py = 122 + 6 * math.sin(u * 4.8)
    phi = 1.25 + 0.55 * math.cos(u * 2.4); psi = 0.7 * sw
    penny(img, px, py, 16, phi, psi)
    # 공기가 미는 화살표 (동전 아래)
    for k in range(-1, 2):
        ax = px + k * 9; L = 8 + 3 * math.sin(t * 8 + k)
        arrow(img, ax, py + 26, ax, py + 26 - L, c('7fe8ff'))
    if u > 0.5: ctx.text(ctx.TX['l_air'], (py + 30) * 1.5, (127, 232, 255), center=False, x=(px - 14) * 1.5)
    if u > 3.0:   # 낙엽 같이
        g = eob((u - 3.0) / 0.4)
        lx = 128 - 10 * math.sin(u * 2.4 + 0.8); ly = 86 + 70 * ((u - 3.0) / 3.0) * g
        leaf(img, lx, min(ly, 160), 10, 0.6 * math.sin(u * 2.4 + 0.8))
        ctx.text(ctx.TX['l_leaf'], (min(ly, 160) - 20) * 1.5, V2_YELLOW, center=False, x=min(230, (lx - 12) * 1.5))

def s3(ctx):  # 16~22: 속도 그래프 — 공기 없음 vs 실제, 50 ft 뒤 평평 + 같은 속도로 달리는 차
    img, u, t = ctx.img, ctx.u, ctx.t
    sky(img, t)
    # 빌딩 실루엣 배경(천천히 움직임)
    esb(img, 150 + 4 * math.sin(t * 0.5), 200, 120, t, glow=False)
    img[80:180, 10:170] = img[80:180, 10:170] * 0.35 + np.array(c('0a0c26')) * 0.65
    X0, X1, Y0, Y1 = 22, 162, 88, 166
    line(img, X0, Y1, X1, Y1, c('d8d8f0')); line(img, X0, Y0, X0, Y1, c('d8d8f0'))
    for k in range(1, 5):
        yy = Y1 - (Y1 - Y0) * k / 4
        for x in range(X0 + 1, X1, 3): put(img, x, yy, c('2a2c5a'))
    vmax = V_VAC * 1.08
    def px_of(d): return X0 + (X1 - X0) * d / H_ROOF_M
    def py_of(v): return Y1 - (Y1 - Y0) * v / vmax
    prog = ease(u / 3.2) * H_ROOF_M
    pv = pr = None
    for i in range(0, 400):
        d = H_ROOF_M * i / 399
        if d > prog: break
        vv = math.sqrt(2 * G * d); vr = V_TERM * math.sqrt(1 - math.exp(-2 * G * d / V_TERM ** 2 * 0.67))
        p1 = (px_of(d), py_of(vv)); p2 = (px_of(d), py_of(vr))
        if pv and i % 2 == 0: line(img, pv[0], pv[1], p1[0], p1[1], c('ff8a2a'))
        if pr: line(img, pr[0], pr[1], p2[0], p2[1], c('ffffff'), 2)
        pv, pr = p1, p2
    if pr:
        penny(img, pr[0], pr[1] - 6, 4, 0.3 + 0.4 * math.sin(t * 6), 0)
        sparkle(img, pv[0], pv[1], t * 9, c('ff8a2a'))
    # 50 ft 표시
    x50 = px_of(D_TERM_M)
    for y in range(Y0 + 30, Y1, 2): put(img, x50 + 1, y, V2_YELLOW)
    if u > 1.0: ctx.text(ctx.TX['l_50'], (Y0 + 18) * 1.5, V2_YELLOW, center=False, x=(x50 + 3) * 1.5)
    if u > 2.6:
        ctx.text(ctx.TX['l_vac'], (py_of(V_VAC) - 2) * 1.5, (255, 138, 42), center=False, x=(X1 - 20) * 1.5)
    ctx.text(ctx.TX['l_speed'], (Y0 - 4) * 1.5, (190, 196, 230), center=False, x=(X0 + 3) * 1.5)
    # 3초부터: 같은 속도로 달리는 차 (아래 줄)
    if u > 3.0:
        x = -20 + ((u - 3.0) * 34) % 220
        draw_car(img, x, Y1 - 2, 1, wheel=t * 10, px2=1)
        put(img, x + 12, Y1 - 6, c('ffffff'))
        # 제한속도 표지
    if u > 2.6:
        sx, sy0 = 100, 120
        rect(img, sx, sy0, sx + 17, sy0 + 19, OUT); rect(img, sx + 1, sy0 + 1, sx + 16, sy0 + 18, c('f4f4f4'))
        rect(img, sx + 2, sy0 + 2, sx + 15, sy0 + 3, c('c8c8d8'))
        line(img, sx + 8, sy0 + 19, sx + 8, py_of(V_TERM) - 2, c('9a9ab0'))
        ctx.text(ctx.TX['l_real'], (sy0 + 5) * 1.5, (230, 40, 40), center=False, x=(sx + 8) * 1.5 - 4 * len(ctx.TX['l_real']))

def s4(ctx):  # 22~29: 에너지 비교 → 거리에서 따끔
    img, u, t = ctx.img, ctx.u, ctx.t
    if u < 3.0:
        vgrad(img, smooth_cols([c('0c0c2a'), c('161a44')], 6), 0, 200)
        stars(img, t, 30, seed=9, ymax=200, drift=4)
        g1 = eob((u - 0.1) / 0.5); g2 = eob((u - 0.6) / 0.4)
        L1 = 140 * g1; L2 = max(2.0, 140 / E_RATIO * g2 * (1 + 0.6 * abs(math.sin(t * 6))))
        for (y, L, col) in ((104, L1, c('ff8a2a')), (148, L2, c('ffffff'))):
            rect(img, 20, y, 20 + L, y + 12, col); rect(img, 20, y + 9, 20 + L, y + 12, col * 0.6)
            outline_out(img, (XX >= 20) & (XX < 20 + L) & (YY >= y) & (YY < y + 12), OUT)
        penny(img, 20 + L1 + 8, 110, 5, t * 4, 0)
        penny(img, 20 + L2 + 8, 154, 5, t * 1.5, 0.4)
        ctx.text(ctx.TX['l_e1'], 135, (255, 138, 42), center=False, x=30)
        ctx.text(ctx.TX['l_e2'], 201, WHITE, center=False, x=30)
        if u > 1.2: ctx.text(ctx.TX['l_x'], 162, V2_YELLOW, 2, center=False, x=150)
        return
    # 거리 장면
    v = u - 3.0
    vgrad(img, smooth_cols([c('1a1a44'), c('3a2a60'), c('7a4a7a')], 8), 0, 200)
    sc = v * 14
    facade(img, 0, W, sc * 0.0 + 30, t)   # 빌딩 아래층 벽
    img[:168, :] = img[:168] * 0.45 + np.array(c('101030')) * 0.55
    rect(img, 70, 120, 122, 168, c('0a0a1c')); rect(img, 72, 122, 120, 168, c('2a2238'))
    rect(img, 95, 122, 97, 168, c('0a0a1c'))
    for x in (66, 124): rect(img, x, 110, x + 4, 168, STONE_L[2]); rect(img, x + 3, 110, x + 4, 168, STONE_D[1])
    rect(img, 62, 108, 132, 112, STONE_L[3])
    rect(img, 0, 168, W, 172, c('5a587e')); rect(img, 0, 172, W, 200, c('2a2a44'))
    for x in range(int(-sc) % 20 - 20, W, 20): rect(img, x, 172, x + 1, 200, c('1c1c34'))
    px = 96
    hit = 1.5
    person(img, px, 168, v * 1.2 if v < hit else 0.0, rub=(v - hit) if v > hit else 0.0, s=4)
    if v < hit:
        f = v / hit; y = 82 + (168 - 50 - 82) * f
        penny(img, px + 6 * math.sin(v * 9), y, 5, 1.2 + 0.6 * math.cos(v * 9), 0.6 * math.sin(v * 9))
    else:
        w = v - hit
        bx = px + 12 + w * 18; by = 120 + min(36, 20 * w * w * 4) - (8 * math.sin(min(1, w * 2) * math.pi) if w < 0.5 else 0)
        penny(img, bx, min(165, by), 4.5, w * 10, 0)
        if w < 1.2:
            for k in range(6):
                ang = k / 6 * 2 * math.pi + w * 3
                sparkle(img, px + 2 + math.cos(ang) * (8 + w * 6), 118 + math.sin(ang) * (4 + w * 4), w * 9 + k, V2_YELLOW)
            ctx.text(ctx.TX['l_sting'], 126, V2_YELLOW, 2)

SCENES = [(4.0, 10.0, s1), (10.0, 16.0, s2), (16.0, 22.0, s3), (22.0, 29.0, s4)]
THUMB_T = 2.0

SRC_EN = ['Empire State Building official facts & figures (esbnyc.com): roof 1,250 ft',
          'Scientific American / Live Science: physicist Louis Bloomfield (UVA), penny terminal speed about 25 mph',
          'U.S. Mint: penny specifications (2.50 g)', 'NYC DOT (2014): default speed limit 25 mph']
SRC_KO = ['엠파이어 스테이트 빌딩 공식 자료(esbnyc.com): 지붕 1,250 ft(381 m)',
          'Scientific American / Live Science: 물리학자 루이스 블룸필드(버지니아대), 동전 종단속도 약 25 mph(40 km/h)',
          '미국 조폐국: 1센트 동전 규격(2.50 g)', '뉴욕시 교통국(2014): 시내 기본 제한속도 25 mph']
META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'series': 'What If', 'ep': N,
        'title': 'Can a penny from the Empire State Building kill? 25 mph',
        'hook': f'A penny dropped from the Empire State Building tops out around 25 mph, not {V_VAC_MPH:.0f} mph.',
        'body': [f'[No air] From the 1,250 ft roof, a falling object would reach about {V_VAC_MPH:.0f} mph in {T_VAC:.1f} seconds.',
                 '[Real air] A 2.5 g penny is light and flat, so air drag stops its speed-up after about 50 feet. It flips and flutters like a leaf at about 25 mph (terminal velocity).',
                 f'[Impact] That is about {E_RATIO:.0f}x less energy. Physicist Louis Bloomfield says it would feel like a flick on the forehead: it stings, but it will not kill you.',
                 'Please do not throw things off buildings anyway. Simplified for a short video; visuals made with code for explanation.'],
        'extra_tags': ['penny empire state building', 'penny drop', 'terminal velocity', 'empire state building', 'can a penny kill you',
                       'air resistance', 'physics', 'myth busted', 'falling objects'],
        'sources': SRC_EN,
        'next': 'What If #39: You flew to the nearest star', 'bonus': f'Without air the drop would take only {T_VAC:.1f} seconds; with air it takes about half a minute.',
        'question': 'What myth should we test next?'},
 'ko': {'channel': 'whatif_ko', 'series': '만약에', 'ep': N,
        'title': '엠파이어에서 떨어진 동전, 사람을 죽일까? 40km/h',
        'hook': f'엠파이어 스테이트 빌딩에서 떨어뜨린 동전은 {V_VAC_KMH:.0f}km/h가 아니라 약 40km/h까지만 빨라져요.',
        'body': [f'[공기 없다면] 381m 지붕에서 떨어지면 {T_VAC:.1f}초 만에 약 {V_VAC_KMH:.0f}km/h가 돼요.',
                 '[실제 공기] 2.5g 동전은 가볍고 납작해서 약 15m만 떨어지면 공기 저항 때문에 더 빨라지지 않아요(종단속도). 낙엽처럼 팔랑이며 약 40km/h로 내려와요.',
                 f'[맞으면] 부딪히는 에너지는 약 {E_RATIO:.0f}분의 1. 물리학자 루이스 블룸필드는 이마를 손가락으로 튕기는 정도라고 해요.',
                 '그래도 높은 곳에서 물건을 던지면 안 돼요. 짧은 영상을 위해 단순화했어요. 그림은 설명용으로 코드로 만들었어요.'],
        'extra_tags': ['엠파이어스테이트빌딩', '동전 낙하', '종단속도', '공기저항', '물리', '과학상식'],
        'sources': SRC_KO,
        'next': '만약에 #39 가장 빠른 탐사선으로 가장 가까운 별에 가면?', 'bonus': f'공기가 없다면 {T_VAC:.1f}초, 실제로는 약 30초 넘게 걸려요.',
        'question': '다음엔 어떤 속설을 확인해 볼까요?'},
}
