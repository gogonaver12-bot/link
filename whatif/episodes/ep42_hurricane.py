"""만약에 #42 — 5등급 허리케인 속에 서 있으면? / What if you stood in a Category 5 hurricane?  (STYLE v2)"""
import math, numpy as np
from whatif_core import *
from kit2430 import vgrad, smooth_cols, stars, ellipse, sparkle, mix, line, edge_of, outline_out, mask_poly, cloud, ell_mask, OUT, glow_disc
from kit1016 import label

N = 42
STYLE = 'v2'
# ---------- 사실 (factcheck.json 참고) ----------
CATS_MPH = [74, 96, 111, 130, 157]      # 사피어-심프슨 각 등급 시작 풍속(1분 지속 풍속), NWS/NHC
CATS_KMH = [119, 154, 178, 209, 252]
CAT5_MPH, CAT5_KMH = 157, 252
V_MS = CAT5_MPH * 0.44704                # 70.2 m/s
RHO = 1.2                                # 공기 밀도 kg/m³ (해수면 근처)
CDA = 0.7                                # 서 있는 어른 항력계수 x 정면 넓이(약 1.0 x 0.7 m², 가정)
MASS = 70.0; G = 9.81
F_DRAG = 0.5 * RHO * V_MS ** 2 * CDA     # NASA 항력식 D = Cd * rho * V^2 * A / 2
F_LBF = F_DRAG / 4.44822
W_X = F_DRAG / (MASS * G)
W_X_LO = 0.5 * RHO * V_MS ** 2 * 0.5 / (MASS * G)
W_X_HI = 0.5 * RHO * V_MS ** 2 * 0.9 / (MASS * G)
HEAT_J_DAY = 5.2e19                      # NOAA AOML: 구름·비가 내는 열 하루 5.2x10^19 J (6.0x10^14 W)
HEAT_W = HEAT_J_DAY / 86400
HEAT_X = 200                             # = 세계 발전 용량의 약 200배 (AOML)
WIND_X = 0.5                             # 바람 운동 에너지 = 세계 발전 용량의 약 절반 (AOML)
EYE_MI = (20, 40)                        # 눈 지름 대부분 20~40 mi (30~60 km)
FACTS = {'cat5_ms': V_MS, 'drag_N': F_DRAG, 'drag_lbf': F_LBF, 'times_body_weight': W_X, 'times_weight_range': (W_X_LO, W_X_HI),
         'heat_W': HEAT_W, 'heat_vs_world_power': HEAT_X, 'wind_ke_vs_world_power': WIND_X}
CHECKS = [f'157 mph x 0.44704 = {V_MS:.1f} m/s; 252 km/h / 3.6 = {252 / 3.6:.1f} m/s',
          f'Drag D = Cd*A * rho * V^2 / 2 = 0.7 * 1.2 * {V_MS:.1f}^2 / 2 = {F_DRAG:,.0f} N = {F_LBF:.0f} lbf',
          f'Weight of 70 kg person = 70 * 9.81 = {MASS * G:.0f} N; ratio = {W_X:.1f} (Cd*A 0.5-0.9 m2 gives {W_X_LO:.1f}-{W_X_HI:.1f})',
          f'Heat release 5.2e19 J/day / 86,400 s = {HEAT_W:.2e} W (AOML: 6.0e14 W, about 200x world electric generating capacity)',
          'Category 1 = 74-95 mph (119-153 km/h); Category 5 = 157 mph or higher (252 km/h or higher)']

HOOK_NUM = {'en': (157, 0), 'ko': (252, 0)}
TX = {
 'en': dict(t1='Standing in a Cat 5 hurricane?', t2='{n}+ mph wind', next='Feather drop?',
            l_c1='CAT 1', l_c5='CAT 5', l_74='74', l_157='157+', l_mph='mph', l_you='YOU', l_wind='WIND',
            l_wt='WEIGHT', l_push='PUSH ~3x', l_pow='WORLD POWER', l_heat='HURRICANE HEAT', l_x='x200', l_eye='EYE', l_wall='EYEWALL'),
 'ko': dict(t1='5등급 허리케인 속에 서면?', t2='시속 {n}km+', next='깃털과 망치?',
            l_c1='1등급', l_c5='5등급', l_74='119', l_157='252+', l_mph='km/h', l_you='나', l_wind='바람',
            l_wt='몸무게', l_push='미는 힘 약 3배', l_pow='세계 발전 용량', l_heat='허리케인 열', l_x='x200', l_eye='눈', l_wall='눈벽'),
}
CAPS = {
 'en': [(0.2, 2.0, 'Winds that can flatten framed homes'), (2.0, 4.0, 'Could you even stay standing?'),
        (4.0, 7.0, 'Cat 1 hurricanes start at 74 mph'),
        (7.0, 10.0, 'Cat 5 means sustained winds of 157 mph or more'),
        (10.0, 13.0, 'That wind shoves you with roughly 3 times your weight'),
        (13.0, 16.0, 'And flying debris turns into dangerous projectiles'),
        (16.0, 19.0, 'Zoom out: as rain forms, it releases heat'),
        (19.0, 22.0, "~200 times what all of Earth's power plants can make"),
        (22.0, 25.0, 'In the calm eye, you may even see blue sky'),
        (25.0, 28.6, "No, you couldn't stand, so evacuate before it hits")],
 'ko': [(0.2, 2.0, '목조 주택을 무너뜨릴 수 있는 바람'), (2.0, 4.0, '그 속에서 서 있을 수 있을까?'),
        (4.0, 7.0, '1등급 허리케인은 시속 119km부터 시작해요'),
        (7.0, 10.0, '5등급은 시속 252km 이상 바람이 계속 불어요'),
        (10.0, 13.0, '그 바람은 몸무게의 약 3배 힘으로 밀어요'),
        (13.0, 16.0, '날아다니는 파편은 위험한 발사체가 돼요'),
        (16.0, 19.0, '멀리서 보면 비가 될 때 엄청난 열을 내요'),
        (19.0, 22.0, '전 세계 발전 용량의 약 200배나 돼요'),
        (22.0, 25.0, '눈 안에선 바람이 잦아들고 파란 하늘도 보여요'),
        (25.0, 28.6, '서 있을 순 없어요, 오기 전에 대피가 답이에요')],
}
SFX = [(0.0, 'rise', 0.8), (0.4, 'whoosh', 0.9), (2.0, 'rumble', 0.5), (4.0, 'whoosh', 0.8), (5.0, 'tick', 0.5), (5.5, 'tick', 0.5),
       (6.0, 'tick', 0.5), (6.5, 'tick', 0.5), (7.5, 'zap', 0.6), (10.0, 'whoosh', 0.9), (11.5, 'boom', 0.4), (13.5, 'whoosh', 0.8),
       (14.5, 'boom', 0.4), (16.0, 'whoosh', 0.8), (19.5, 'ding', 0.6), (22.0, 'whoosh', 0.6), (25.5, 'rumble', 0.6)]

# ---------- 그림 도구 ----------
STORM = smooth_cols([c('14161e'), c('22262f'), c('343a46'), c('4a5260')], 14)
CLOUDD = ramp('1a1c26', '2c303c', '444a58', '646c7c')
OCEANR = ramp('0a2440', '123a60', '1c5480', '3474a0', '5a98c0')
GROUND = ramp('101410', '1e2a1a', '2e4024', '466030')
COAT = ramp('7a5a08', 'c8960c', 'f0c020', 'ffe070')

def rain(img, t, n=90, ang=0.55, speed=260, seed=3, y0=70, y1=200, col=None, ln=5):
    col = c('9ab0d0') if col is None else col
    r = np.random.default_rng(seed)
    dx, dy = math.sin(ang), math.cos(ang)
    for k in range(n):
        bx, by, sp = r.random(), r.random(), 0.7 + 0.6 * r.random()
        d = (t * speed * sp + by * 400)
        x = (bx * (W + 120) + d * dx) % (W + 120) - 60
        y = y0 + (d * dy) % (y1 - y0)
        for i in range(ln):
            put(img, x - dx * i, y - dy * i, col if i < ln - 1 else col * 0.6)

def palm(img, x, base, h, bend, t):
    """바람에 휘는 야자수. bend 0~1."""
    sway = bend * (1 + 0.15 * math.sin(t * 9))
    pts = []
    for i in range(int(h)):
        u = i / h
        px = x + sway * 26 * u ** 2; py = base - i
        pts.append((px, py))
        rect(img, px - 1, py, px + 2, py + 1, c('5a3a1a') if i % 4 else c('3a2410'))
        put(img, px + 2, py, c('2a1a0a'))
    tx, ty = pts[-1]
    for k in range(6):
        a = math.radians(-160 + k * 26) * (1 - 0.6 * sway) + 0.0
        a = -math.pi / 2 + (k - 2.5) * 0.5 * (1 - 0.7 * sway) + sway * 1.3 + 0.12 * math.sin(t * 11 + k)
        L = 14 - abs(k - 2.5) * 1.5
        for j in range(int(L)):
            fx = tx + math.cos(a) * j; fy = ty + math.sin(a) * j + 0.04 * j * j * (1 - sway)
            put(img, fx, fy, c('2e6a24') if j < L - 3 else c('4a9a34'))
            put(img, fx, fy + 1, c('1a3a14'))

PERSON = ['..hhhh..', '.hhhhhH.', '.hfefeH.', '.hffffH.', '..cccc..', '.ccccCC.', 'acccccCa', 'acccccCa', 'f.cccC.f',
          '..cccC..', '..pp.p..', '..pp.pp.', '.bbb.bb.']
PPAL = {'h': COAT[2], 'H': COAT[1], 'f': c('f2c8a0'), 'e': c('2a1a10'), 'c': COAT[2], 'C': COAT[1], 'a': COAT[3], 'p': c('2a3050'), 'b': c('101018')}

def person(img, x, y, s=2, lean=0.0, wob=0.0):
    """노란 우비 사람(외곽선). x,y = 발 가운데. lean > 0 이면 왼쪽(바람 오는 쪽)으로 기울어 버팀."""
    ca, sa = math.cos(-lean), math.sin(-lean)
    hgt = len(PERSON); R = hgt * s + 4
    x0, x1 = int(x - R), int(x + R); y0, y1 = int(y - R), int(y + 2)
    m = np.zeros((H, W), bool)
    for py in range(max(0, y0), min(H, y1)):
        for px in range(max(0, x0), min(W, x1)):
            dx, dy = px + 0.5 - x, py + 0.5 - y
            lx_ = dx * ca + dy * sa; ly_ = -dx * sa + dy * ca      # 되돌려 돌리기
            r_ = int(math.floor(ly_ / s + hgt))
            if not (0 <= r_ < hgt): continue
            k = int(math.floor(lx_ / s - (wob if r_ < 4 else 0) + 4))
            if not (0 <= k < 8): continue
            ch = PERSON[r_][k]
            if ch == '.': continue
            img[py, px] = PPAL[ch]; m[py, px] = True
    outline_out(img, m, OUT)

def storm_sky(img, t, y1=200, seed=1):
    vgrad(img, STORM, 0, y1)
    for k, (yy, w, sp) in enumerate(((86, 70, 40), (96, 90, 55), (108, 60, 70))):
        x = (k * 70 + t * sp) % (W + 120) - 60
        cloud(img, x, yy, w, t, CLOUDD, seed=k + seed)
        cloud(img, x - W - 120 + 60, yy, w, t, CLOUDD, seed=k + seed + 5)

def ground(img, y0, t):
    rect(img, 0, y0, W, 200, GROUND[1]); line(img, 0, y0, W, y0, GROUND[3])
    for k in range(20):
        x = (k * 23 - t * 90) % (W + 10) - 5
        put(img, x, y0 + 2 + (k % 4) * 3, GROUND[2]); put(img, x + 1, y0 + 2 + (k % 4) * 3, GROUND[0])

def house(img, x, base, t, dmg=0.0):
    rect(img, x, base - 16, x + 26, base, c('c8b89a')); rect(img, x, base - 16, x + 2, base, c('a8987a'))
    rect(img, x + 4, base - 11, x + 10, base - 5, c('3a5a7a')); rect(img, x + 15, base - 10, x + 21, base, c('6a4a2a'))
    # 지붕: dmg 따라 판자가 날아감
    for k in range(14):
        if (k / 14) < dmg: continue
        rect(img, x - 2 + k * 2, base - 16 - min(k, 13 - k) * 0.8 - 3, x + k * 2, base - 16, c('8a2a1a') if k % 2 else c('aa3a22'))
    edge_of(img, (XX >= x) & (XX < x + 26) & (YY >= base - 16) & (YY < base), OUT)

def debris(img, t, n=8, seed=5, y0=90, y1=170, speed=110):
    r = np.random.default_rng(seed)
    for k in range(n):
        ph, yy, kind = r.random(), y0 + r.random() * (y1 - y0), k % 3
        x = (ph * (W + 80) + t * speed * (0.8 + 0.4 * r.random())) % (W + 80) - 40
        y = yy + 5 * math.sin(t * 3 + k)
        a = t * (6 + k)
        L = 5 if kind == 0 else 3
        for i in range(-L, L + 1):
            col = c('8a6a3a') if kind == 0 else (c('aa3a22') if kind == 1 else c('c8c8d0'))
            put(img, x + i * math.cos(a), y + i * math.sin(a), col)
            put(img, x + i * math.cos(a), y + i * math.sin(a) + 1, OUT)

def wind_lines(img, t, n=18, y0=84, y1=176, speed=150, seed=7, col=None):
    col = c('c8d4e8') if col is None else col
    r = np.random.default_rng(seed)
    for k in range(n):
        y = y0 + r.random() * (y1 - y0); L = 8 + r.random() * 14; sp = 0.8 + 0.5 * r.random()
        x = (r.random() * (W + 60) + t * speed * sp) % (W + 60) - 30
        for i in range(int(L)):
            if i % 5 == 4: continue
            put(img, x - i, y + 0.8 * math.sin((x - i) * 0.12 + t * 4), col * (0.4 + 0.6 * i / L))

def storm_scene(img, t, strength=1.0, gy=170):
    """훅·끝 공통: 폭풍 속 사람 + 야자수 + 집. gy = 땅 높이."""
    storm_sky(img, t)
    if int(t * 7) % 9 == 0 and strength > 0.6:
        flash(img, 0.18)
    ground(img, gy, t)
    palm(img, 30, gy, 44, 0.6 + 0.4 * strength, t)
    house(img, 138, gy, t, dmg=0.2 + 0.3 * strength)
    rain(img, t, n=int(60 + 50 * strength), speed=200 + 120 * strength)
    person(img, 92, gy, s=2, lean=0.35 * strength + 0.05 * math.sin(t * 10), wob=0.5 * math.sin(t * 13))
    wind_lines(img, t, n=12, speed=160)
    debris(img, t, 4, speed=140)

CTA_GY = 197      # 끝 장면: 구독 알약(그림 y 약 136~151) 아래로 땅을 내림

# ---------- 훅 / 끝 ----------
def hook_art(ctx):
    th = ctx.th
    k = eob(th / 1.6) if th >= 0 else 1.0 - ease((th + 1.2) / 1.2)
    gy = 170 if th >= 0 else CTA_GY + (170 - CTA_GY) * ease((th + 1.2) / 1.2)
    storm_scene(ctx.img, th, strength=0.4 + 0.6 * k, gy=gy)

def cta_art(ctx):
    storm_scene(ctx.img, ctx.u + 29, strength=1.0, gy=CTA_GY)

# ---------- 장면 ----------
def s1(ctx):  # 4~10: 등급 막대(1 → 5) + 휘는 야자수
    img, u, t = ctx.img, ctx.u, ctx.t
    lvl = min(5.0, max(0.0, (u - 0.3) / 0.55))     # 0.55초마다 한 등급
    storm_sky(img, t, seed=3)
    ground(img, 170, t)
    palm(img, 28, 170, 46, min(1, lvl / 5), t)
    st = lvl / 5
    rain(img, t, n=int(30 + 80 * st), speed=150 + 170 * st)
    wind_lines(img, t, n=int(6 + 14 * st), speed=100 + 120 * st)
    # 막대 판
    x0 = 62
    rect(img, x0 - 4, 86, 176, 172, c('0a0c20') * 0.7 + img[120, 120] * 0.3)
    cols = [c('5ac8ff'), c('5affb0'), c('ffe05a'), c('ff9a3a'), c('ff3a3a')]
    for i in range(5):
        a = min(1, max(0, lvl - i))
        hpx = CATS_MPH[i] / 157 * 64 * eob(a)
        bx = x0 + i * 22
        if hpx > 0:
            rect(img, bx, 166 - hpx, bx + 16, 166, cols[i] * 0.75); rect(img, bx, 166 - hpx, bx + 16, 166 - hpx + 2, cols[i])
            rect(img, bx + 13, 166 - hpx, bx + 16, 166, cols[i] * 0.5)
            edge_of(img, (XX >= bx) & (XX < bx + 16) & (YY >= 166 - hpx) & (YY < 166), OUT)
        if i == 4 and a > 0.95:
            sparkle(img, bx + 8, 166 - hpx - 3, t * 9, c('fff4c8'))
        label(ctx, str(i + 1), bx + 8, 168 - 0, (200, 206, 240))
    if lvl > 0.9: label(ctx, ctx.TX['l_74'], x0 + 8, 166 - CATS_MPH[0] / 157 * 64 - 6, (150, 220, 255))
    if lvl > 4.9: label(ctx, ctx.TX['l_157'], x0 + 4 * 22 + 8, 166 - 64 - 6, V2_ORANGE)
    label(ctx, ctx.TX['l_mph'], 118, 96, (200, 206, 240))

def s2(ctx):  # 10~16: 미는 힘(몸무게의 약 3배) → 날아오는 파편
    img, u, t = ctx.img, ctx.u, ctx.t
    storm_sky(img, t, seed=6)
    ground(img, 172, t)
    rain(img, t, n=110, speed=330, ang=0.75)
    lean = 0.42 + 0.06 * math.sin(t * 9)
    slide = 6 * ease((u - 1.5) / 3) + 1.2 * math.sin(t * 17)
    person(img, 66 + slide, 172, s=3, lean=lean, wob=0.8 * math.sin(t * 15))
    wind_lines(img, t, n=16, speed=190)
    # 바람 화살표(큰): 왼쪽에서 사람으로
    for k in range(3):
        y = 120 + k * 14; ph = (t * 60 + k * 20) % 30
        arrow(img, 4 + ph * 0.3, y, 30 + ph * 0.3, y, c('8ad8ff'), head=3)
    label(ctx, ctx.TX['l_wind'], 18, 110, (150, 220, 255))
    # 힘 막대: 몸무게 1 vs 바람 약 3
    if u > 0.6:
        g = eob((u - 0.6) / 0.5)
        rect(img, 110, 102, 110 + 18 * g, 108, c('d8dce8')); edge_of(img, (XX >= 110) & (XX < 110 + 18 * g) & (YY >= 102) & (YY < 108), OUT)
        label(ctx, ctx.TX['l_wt'], 140 if ctx.L == 'en' else 140, 98, (220, 226, 255))
    if u > 1.2:
        g = eob((u - 1.2) / 0.7)
        L = 18 * W_X * g
        rect(img, 110, 118, 110 + L, 126, c('ff8a2a')); rect(img, 110, 118, 110 + L, 120, c('ffb870'))
        edge_of(img, (XX >= 110) & (XX < 110 + L) & (YY >= 118) & (YY < 126), OUT)
        label(ctx, ctx.TX['l_push'], 138, 134, V2_ORANGE)
    if u > 2.8:
        debris(img, t, 10, seed=9, y0=92, y1=168, speed=170)
        if 3.0 < u < 3.15 or 4.5 < u < 4.62: flash(img, 0.3)

# --- 위에서 본 허리케인 ---
_RR = None
def hurricane_top(img, cx, cy, R, t, spin=1.0):
    dx = XX + 0.5 - cx; dy = YY + 0.5 - cy
    r = np.hypot(dx, dy) / R; th = np.arctan2(dy, dx)
    # 바다
    img[:] = OCEANR[1]
    wv = (np.sin(XX * 0.7 + YY * 0.2 + t * 2) > 0.93) & ((YY.astype(int) % 6) == 0)
    img[wv] = OCEANR[3]
    land = (XX - 0.35 * YY) < -40 + 6 * np.sin(YY * 0.07)
    img[land] = c('2e6230')
    shore = land & ~((XX - 2 - 0.35 * YY) < -40 + 6 * np.sin(YY * 0.07))
    img[shore] = c('c8b878')                       # 모래 해안선
    inland = (XX - 0.35 * YY) < -52 + 6 * np.sin(YY * 0.07 + 1)
    img[inland] = c('24502a')
    # 나선 팔: 반시계(북반구) 회전
    arm = np.cos(3 * (th + 2.2 * np.log(r + 0.05)) + t * 1.8 * spin)
    dens = np.clip(1.25 - r, 0, 1) * (0.55 + 0.45 * arm) + np.clip(0.5 - np.abs(r - 0.16) * 4, 0, 1)
    dens = np.where(r < 0.08, 0, dens)
    k = np.clip((dens * 5).astype(int), 0, 4)
    cl = np.array([c('2a4a6a'), c('7a8aa0'), c('b8c4d4'), c('e0e8f0'), c('ffffff')])
    m = dens > 0.18
    img[m] = cl[k][m]
    # 눈 테두리 어둡게
    e = (r >= 0.08) & (r < 0.11)
    img[e] = img[e] * 0.6
    return r

def s3(ctx):  # 16~22: 우주에서 본 허리케인 + 열 에너지 200배
    img, u, t = ctx.img, ctx.u, ctx.t
    z = 1 - 0.35 * eob(u / 1.4)                     # 확 줌아웃
    sh = eob((u - 2.4) / 0.8)                       # 막대 자리 만들려고 위로 작게
    R = 70 * z * (1 - 0.3 * sh); cy = 124 - 14 * sh
    hurricane_top(img, 90 + 4 * math.sin(u * 0.4), cy, R, t)
    if u > 0.8:   # 열(위로 피어오르는 점)
        r_ = np.random.default_rng(4)
        for k in range(14):
            a = r_.random() * 6.28; d = (0.3 + r_.random() * 0.5) * R
            x = 90 + d * math.cos(a); yb = cy + d * math.sin(a)
            y = yb - ((t * 20 + k * 7) % 14)
            put(img, x, y, c('ffb04a')); put(img, x, y - 1, c('ffe0a0'))
    if u > 2.6:   # 막대: 세계 발전 용량(1칸) vs 허리케인 열(200배)
        g = eob((u - 2.6) / 1.0)
        rect(img, 8, 140, 172, 172, c('0a0c20')); edge_of(img, (XX >= 8) & (XX < 172) & (YY >= 140) & (YY < 172), c('3a3e70'))
        rect(img, 12, 146, 13, 152, c('8ad8ff'))
        label(ctx, ctx.TX['l_pow'], 18, 149, (150, 220, 255), align='l')
        L = 156 * g
        rect(img, 12, 158, 12 + L, 168, c('e8701a')); rect(img, 12, 158, 12 + L, 160, c('ffb870'))
        if g > 0.5: label(ctx, ctx.TX['l_heat'], 16, 163.5, WHITE, align='l')
        if u > 3.7: label(ctx, ctx.TX['l_x'], 148, 128, V2_ORANGE, scale=2)

WALLR = ramp('3a404e', '5a6272', '8a92a2', 'b8c0cc', 'e8ecf2')

def eye_scene(img, u, t):
    """옆 단면: 양쪽 눈벽 구름 탑(뭉게 가장자리 + 명암 4단계), 가운데 맑은 눈."""
    vgrad(img, smooth_cols([c('2a64b8'), c('4a8ad8'), c('7ab4ee')], 10), 0, 172)
    sx, sy = 90 + 6 * math.sin(u * 0.5), 94
    glow_disc(img, sx, sy, 14 + 1.5 * math.sin(t * 3), c('fff4c0'), a=0.35)   # 낮 해: 둥근 빛 + 테두리 2단
    for k in range(8):   # 짧은 햇살(천천히 돎)
        aa = t * 0.8 + k * math.pi / 4
        for d in (9, 10, 11): put(img, sx + d * math.cos(aa), sy + d * math.sin(aa), c('fff0a0'))
    m = ell_mask(sx, sy, 6, 6); img[m] = c('ffe270'); m2 = ell_mask(sx - 1, sy - 1, 4, 4); img[m2] = c('fff8d0')
    edge_of(img, m, c('f0b030'))
    close = ease((u - 3.6) / 2.6)                   # 반대편 눈벽이 다가옴
    for side in (-1, 1):
        base_x = 90 + side * (60 - (34 * close if side == 1 else 0))
        m = np.zeros((H, W), bool)
        for y in range(78, 172):
            hw = 4 + (172 - y) * 0.16
            bump = 4 * abs(math.sin(y * 0.11 + t * 1.5 * side)) + 2 * math.sin(y * 0.37 - t * 3 * side)
            xe = base_x - side * (hw + bump)
            if side == -1: m[y, :max(0, int(xe))] = True
            else: m[y, max(0, int(xe)):] = True
        dist = np.abs(XX - base_x)
        shade = np.clip(((np.sin(YY * 0.21 + XX * 0.05 * side - t * 3) * 0.5 + 0.5) * 1.6 + (YY < 120) * 1.4 + 0.6 - (YY > 150) * 0.8), 0, 4).astype(int)
        img[m] = np.array(WALLR)[shade][m]
        edge_of(img, m & (YY > 78), WALLR[4])
        outline_out(img, m, c('1a2a4a'))
        for k in range(18):   # 눈벽 속 비 줄
            ry = 90 + (k * 13 + t * 140) % 80
            rx = base_x + side * (8 + (k * 7) % 40)
            line(img, rx, ry, rx - side * 2, ry + 5, WALLR[0])
    ground(img, 172, t * 0.1)
    house(img, 120, 172, t, dmg=0.9)

def s4(ctx):  # 22~29: 고요한 눈 → 반대편 눈벽이 옴
    img, u, t = ctx.img, ctx.u, ctx.t
    eye_scene(img, u, t)
    person(img, 82, 172, s=2, lean=0.0, wob=0.4 * math.sin(t * 2))
    # 맴도는 새 몇 마리(눈 안에 갇힌 새)
    for k in range(4):
        a = t * (1.2 + 0.2 * k) + k * 1.6
        x = 90 + 22 * math.cos(a); y = 112 + 8 * math.sin(a)
        fl = int(t * 8 + k) % 2
        put(img, x - 1, y - fl, c('1a1a24')); put(img, x, y, c('1a1a24')); put(img, x + 1, y - fl, c('1a1a24'))
    label(ctx, ctx.TX['l_eye'], 90, 126, WHITE)
    label(ctx, ctx.TX['l_wall'], 20, 150, (220, 226, 255))
    if u > 3.6:
        wind_lines(img, t, n=int(20 * ease((u - 3.6) / 1.5)), y0=120, y1=170, speed=-160, col=c('e0e6f0'))
        rain(img, t, n=int(70 * ease((u - 4.0) / 1.5)), ang=-0.6, speed=260)

SCENES = [(4.0, 10.0, s1), (10.0, 16.0, s2), (16.0, 22.0, s3), (22.0, 29.0, s4)]

META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'series': 'What If', 'ep': N,
        'title': 'What if you stood in a Category 5 hurricane?',
        'hook': f'Category 5 means sustained winds of 157 mph or more: enough to push on you with roughly {W_X:.0f}x your body weight.',
        'body': ['[The scale] Category 1 starts at 74 mph; Category 5 (157+ mph) destroys a high percentage of framed homes (NOAA).',
                 f'[On your body] By the drag equation, 157 mph air pushes a standing adult with about {F_LBF:.0f} lbf, roughly {W_X_LO:.0f} to {W_X_HI:.0f}x body weight; flying debris is the bigger killer.',
                 '[Energy] Cloud and rain formation release about 200x the world\'s electric generating capacity (NOAA AOML).',
                 '[The eye] Most eyes are 20-40 miles wide, with little rain and sometimes blue sky, then the other eyewall hits.',
                 'Simplified for a short video; visuals made with code for explanation.'],
        'extra_tags': ['category 5 hurricane', 'what if you stood in a hurricane', 'hurricane', 'saffir simpson scale',
                       'eye of the hurricane', 'hurricane wind speed', 'weather science', 'science shorts', 'what if'],
        'sources': ['NOAA NWS: Saffir-Simpson Hurricane Wind Scale (weather.gov/mfl/saffirsimpson)', 'NOAA AOML Hurricane FAQ D7: How much energy does a hurricane release?',
                    'NOAA AOML Hurricane FAQ A11: What is the eye?', 'NASA Glenn: The Drag Equation (grc.nasa.gov)'],
        'next': 'What If #43: You dropped a hammer and a feather on the Moon',
        'bonus': 'A hurricane\'s winds alone carry about half the world\'s electric generating capacity.', 'question': 'Have you ever been through a hurricane?'},
 'ko': {'channel': 'whatif_ko', 'series': '만약에', 'ep': N,
        'title': '5등급 허리케인 속에 서 있으면? 시속 252km',
        'hook': f'5등급 허리케인은 시속 252km 이상 바람이 계속 불어요. 몸무게의 약 {W_X:.0f}배 힘으로 밀어요.',
        'body': ['[등급] 1등급은 시속 119km부터, 5등급(252km 이상)은 목조 주택 대부분을 부숴요(미국 해양대기청).',
                 f'[몸에 걸리는 힘] 항력 공식으로 계산하면 서 있는 어른을 약 {F_DRAG:,.0f}N, 몸무게의 약 {W_X_LO:.0f}~{W_X_HI:.0f}배로 밀어요. 더 위험한 건 날아오는 파편이에요.',
                 '[에너지] 구름과 비가 만들어질 때 내는 열은 전 세계 발전 용량의 약 200배예요.',
                 '[눈] 대부분 지름 30~60km, 비가 거의 없고 파란 하늘이 보이기도 해요. 그 뒤엔 반대편 눈벽이 와요.',
                 '짧은 영상을 위해 단순화했어요. 그림은 설명용으로 코드로 만들었어요.'],
        'extra_tags': ['허리케인', '5등급 허리케인', '태풍', '사피어 심프슨', '태풍의 눈', '날씨 과학', '과학 쇼츠', '만약에'],
        'sources': ['NOAA NWS: Saffir-Simpson Hurricane Wind Scale', 'NOAA AOML 허리케인 FAQ D7·A11', 'NASA Glenn: 항력 공식'],
        'next': '만약에 #43 달에서 망치와 깃털을 떨어뜨리면?',
        'bonus': '허리케인 바람의 운동 에너지만 해도 세계 발전 용량의 약 절반이에요.', 'question': '태풍 속에 있어 본 적 있나요?'},
}
