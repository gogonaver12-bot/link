"""만약에 #43 — 달에서 망치와 깃털을 떨어뜨리면? / What if you dropped a hammer and a feather on the Moon?  (STYLE v2)"""
import math, numpy as np
from whatif_core import *
from kit2430 import vgrad, smooth_cols, stars, ellipse, sparkle, mix, line, edge_of, outline_out, ell_mask, OUT
from kit1016 import label

N = 43
STYLE = 'v2'
# ---------- 사실 (factcheck.json 참고) ----------
G_MOON = 1.62          # NASA Moon fact sheet, m/s²
G_EARTH = 9.81
H_DROP = 1.6           # NSSDC Apollo 15 hammer-feather drop: 약 1.6 m 높이
YEAR = 1971            # Apollo 15, 세 번째 달 표면 활동 끝(1971-08-02)
HAMMER_KG = 1.32       # 알루미늄 지질 망치 (NASA SP-289)
T_MOON = math.sqrt(2 * H_DROP / G_MOON)
T_EARTH = math.sqrt(2 * H_DROP / G_EARTH)       # 공기 없을 때
G_RATIO = G_MOON / G_EARTH
H_FT = H_DROP * 3.28084
V_MOON = math.sqrt(2 * G_MOON * H_DROP)
FACTS = {'t_moon_s': T_MOON, 't_earth_vacuum_s': T_EARTH, 'g_ratio': G_RATIO, 'one_over_ratio': 1 / G_RATIO,
         'drop_ft': H_FT, 'impact_speed_moon_ms': V_MOON, 'impact_speed_moon_mph': V_MOON * 2.23694, 'slowdown_x': T_MOON / T_EARTH}
CHECKS = [f'Moon fall time t = sqrt(2h/g) = sqrt(2*1.6/1.62) = {T_MOON:.2f} s',
          f'Earth (no air) t = sqrt(2*1.6/9.81) = {T_EARTH:.2f} s; ratio = {T_MOON / T_EARTH:.2f} = sqrt(9.81/1.62)',
          f'g ratio 1.62/9.81 = {G_RATIO:.3f} = 1/{1 / G_RATIO:.1f} (about one sixth)',
          f'1.6 m = {H_FT:.1f} ft (about 5 feet)',
          f'Impact speed on Moon v = sqrt(2*1.62*1.6) = {V_MOON:.2f} m/s = {V_MOON * 2.23694:.1f} mph']

HOOK_NUM = {'en': (T_MOON, 1), 'ko': (T_MOON, 1)}
TX = {
 'en': dict(t1='Hammer vs feather on the Moon', t2='{n} s, a tie', next='Solar storm?',
            l_earth='EARTH', l_air='AIR', l_moon='MOON', l_ap='APOLLO 15 · 1971', l_novac='EARTH, NO AIR', l_5ft='5 ft',
            l_g='1/6 g', l_same='SAME SPEED', l_ham='HAMMER', l_fea='FEATHER', l_vac='NO AIR'),
 'ko': dict(t1='달에서 망치 vs 깃털', t2='{n}초, 동시', next='태양 폭풍?',
            l_earth='지구', l_air='공기', l_moon='달', l_ap='아폴로 15호 · 1971', l_novac='지구(공기 없음)', l_5ft='1.6m',
            l_g='중력 1/6', l_same='같은 속도', l_ham='망치', l_fea='깃털', l_vac='공기 없음'),
}
CAPS = {
 'en': [(0.2, 2.0, 'Both hit the ground at the same moment'), (2.0, 4.0, 'So why not here on Earth?'),
        (4.0, 7.0, 'On Earth, the hammer drops straight down'),
        (7.0, 10.0, 'But air pushes up on the feather, so it drifts'),
        (10.0, 13.0, 'In 1971, astronaut David Scott tried it on the Moon'),
        (13.0, 16.0, 'From about 5 feet, both hit the dust together'),
        (16.0, 19.0, "Moon gravity is only about 1/6 of Earth's"),
        (19.0, 22.0, 'A 5-foot fall there takes 1.4 s, not 0.6'),
        (22.0, 25.0, 'Gravity speeds up every object at the same rate'),
        (25.0, 28.6, 'So with no air, a hammer and a feather land together')],
 'ko': [(0.2, 2.0, '망치와 깃털이 정확히 동시에 착지'), (2.0, 4.0, '왜 지구에선 안 될까?'),
        (4.0, 7.0, '지구에선 망치가 먼저 툭 떨어져요'),
        (7.0, 10.0, '공기가 깃털을 받쳐서 하늘하늘 내려와요'),
        (10.0, 13.0, '1971년 아폴로 15호 데이비드 스콧이 달에서 해 봤어요'),
        (13.0, 16.0, '약 1.6m 높이에서 둘이 동시에 먼지에 닿았어요'),
        (16.0, 19.0, '달 중력은 지구의 약 1/6이에요'),
        (19.0, 22.0, '1.6m 낙하에 0.6초가 아니라 약 1.4초 걸려요'),
        (22.0, 25.0, '중력은 모든 물체를 같은 비율로 빨라지게 해요'),
        (25.0, 28.6, '공기만 없으면 망치와 깃털은 늘 같이 떨어져요')],
}
SFX = [(0.0, 'rise', 0.6), (0.3, 'whoosh', 0.6), (1.7, 'boom', 0.35), (4.0, 'whoosh', 0.7), (4.9, 'tick', 0.9), (9.0, 'tick', 0.5),
       (10.0, 'whoosh', 0.7), (11.0, 'beep', 0.4), (13.0, 'whoosh', 0.5), (14.4, 'boom', 0.35), (16.0, 'whoosh', 0.7),
       (16.6, 'tick', 0.8), (17.4, 'tick', 0.8), (19.6, 'ding', 0.5), (22.0, 'whoosh', 0.7), (25.5, 'ding', 0.5)]

# ---------- 그림 도구 ----------
MOONG = ramp('2a2a30', '4a4a52', '6e6e78', '96969e', 'c4c4ca')
ASTRO = ['.....hhhhh.....', '....hhhhhhH....', '.k..hGGGGGH..k.', '.a..hGgGGGH..a.', '..a..hhhhH..a..', '..aawwwwwwwaa..',
         '....wwwRwwW....', '....wwwwwwW....', '....wwwwwwW....', '....wwwwwwW....', '....www.wwW....', '....www.wwW....',
         '....www.wwW....', '...BBBB.BBBB...']
APAL = {'h': c('f0f4fa'), 'H': c('c0c8d4'), 'G': c('d8a030'), 'g': c('ffe080'), 'w': c('e8ecf2'), 'W': c('b8c0cc'),
        'a': c('d0d8e4'), 'k': c('8a94a8'), 'R': c('ff5a3a'), 'B': c('9aa0ae')}
EPAL = {'h': c('3a2214'), 'H': c('2a1a10'), 'G': c('f2c8a0'), 'g': c('2a1a10'), 'w': c('3a7ad8'), 'W': c('2a5aa8'),
        'a': c('f2c8a0'), 'k': c('e8b890'), 'R': c('3a7ad8'), 'B': c('2a2a34')}

def sprite(img, rows, pal, x, y, s=2, bob=0):
    """x,y = 발 가운데. 외곽선 포함. 손 위치(왼, 오) 돌려줌."""
    hgt, wid = len(rows), len(rows[0])
    m = np.zeros((H, W), bool)
    for r_, row in enumerate(rows):
        for k, ch in enumerate(row):
            if ch == '.': continue
            px = int(x + (k - wid / 2) * s); py = int(y + (r_ - hgt) * s + (bob if r_ < 10 else 0))
            for a in range(s):
                for b in range(s):
                    if 0 <= px + a < W and 0 <= py + b < H: img[py + b, px + a] = pal[ch]; m[py + b, px + a] = True
    outline_out(img, m, OUT)
    hy = y + (3 - hgt) * s + bob
    return (x + (1.5 - wid / 2) * s, hy), (x + (13.5 - wid / 2) * s, hy)

def hammer(img, x, y, ang=0.0):
    """x,y = 손잡이 끝(잡는 곳). 아래로 매달린 모양."""
    ca, sa = math.cos(ang), math.sin(ang)
    def P(dx, dy, col):
        put(img, x + dx * ca - dy * sa, y + dx * sa + dy * ca, col)
    for dy in range(0, 9):
        P(0, dy, c('8a5a2a')); P(1, dy, c('5a3a1a'))
    for dx in range(-3, 5):
        for dy in range(9, 12): P(dx, dy, c('b8bcc8') if dy == 9 else (c('8a8e9a') if dy == 10 else c('5a5e6a')))
    for dx in (-4, 5):
        for dy in range(9, 12): P(dx, dy, OUT)
    for dx in range(-3, 5): P(dx, 12, OUT); P(dx, 8, OUT) if abs(dx) > 1 else None

def feather(img, x, y, ang=0.0):
    """x,y = 깃 뿌리. 길이 약 11칸, 하얀 깃털 + 회색 깃대."""
    ca, sa = math.cos(ang), math.sin(ang)
    def P(dx, dy, col):
        put(img, x + dx * ca - dy * sa, y + dx * sa + dy * ca, col)
    for dy in range(0, 12):
        w = 0 if dy < 2 else (2 if dy < 4 or dy > 10 else 3)
        for dx in range(-w, w + 1):
            col = c('f4f4f0') if dx < 0 else c('c8c8c0')
            if abs(dx) == w and w > 0: col = c('8a8a84')
            P(dx, dy, col)
        P(0, dy, c('6a6a64'))
    P(0, 12, c('6a6a64'))

def moon_ground(img, y0, t, pan=0.0, seed=5):
    vgrad(img, smooth_cols([c('000000'), c('04040a'), c('0a0a14')], 8), 0, y0)
    stars(img, t, 40, seed=seed, ymax=y0 - 4)
    for x in range(W):
        hy = y0 - 8 - 4 * math.sin((x + pan * 0.3) * 0.035) - 2 * math.sin((x + pan * 0.3) * 0.11)
        rect(img, x, hy, x + 1, y0, MOONG[1]); put(img, x, hy, MOONG[2])
    rect(img, 0, y0, W, 200, MOONG[2])
    for y in range(int(y0), 200, 6): rect(img, 0, y + 3, W, y + 4, MOONG[1] if (y // 6) % 2 else MOONG[2])
    r = np.random.default_rng(seed)
    for k in range(10):
        cx = (r.random() * (W + 60) - pan) % (W + 60) - 30; cy = y0 + 6 + r.random() * 24; rx = 4 + r.random() * 9
        m = ell_mask(cx, cy, rx, rx * 0.3)
        img[m] = MOONG[1]
        top = m & (YY < cy); img[top] = MOONG[0]
        edge_of(img, m & (YY >= cy), MOONG[4])
    line(img, 0, y0, W, y0, MOONG[3])

def earth_small(img, x, y, R, t):
    globe(img, x, y, R, 200 + t * 40)

def lander(img, x, base):
    """아폴로 달 착륙선(멀리, 작게): 금박 하단 + 회색 상단 + 다리."""
    rect(img, x - 7, base - 11, x + 7, base - 5, c('d8a030')); rect(img, x - 7, base - 11, x + 7, base - 10, c('ffe080'))
    rect(img, x - 5, base - 19, x + 6, base - 11, c('9aa0ae')); rect(img, x - 5, base - 19, x + 6, base - 18, c('c8ccd8'))
    rect(img, x - 2, base - 17, x + 1, base - 14, c('2a2a34'))
    for s_ in (-1, 1):
        line(img, x + s_ * 6, base - 6, x + s_ * 11, base, c('c8ccd8')); rect(img, x + s_ * 11 - 1, base, x + s_ * 11 + 2, base + 1, c('c8ccd8'))
    edge_of(img, (XX >= x - 7) & (XX < x + 7) & (YY >= base - 19) & (YY < base - 5), OUT)

def dust(img, x, y, age, n=10, seed=1):
    if age < 0 or age > 1.2: return
    r = np.random.default_rng(seed)
    for k in range(n):
        vx = (r.random() - 0.5) * 30; vy = -8 - r.random() * 12
        px = x + vx * age; py = y + vy * age + 0.5 * 16 * age * age       # 공기 없음: 포물선, 퍼지지 않음
        if py <= y: put(img, px, py, MOONG[4])

def drop_pos(t0, t, h_px, T):
    """t0에 놓아 T초에 h_px 떨어짐(등가속)."""
    if t < t0: return 0.0, False
    u = min(1.0, (t - t0) / T)
    return h_px * u * u, (t - t0) >= T

def moon_drop(img, t, x, base, tdrop, pan=0.0, s=2, t_global=0.0, lander_x=None):
    moon_ground(img, base, t_global, pan)
    earth_small(img, 150 - pan * 0.05, 98, 9, t_global)
    if lander_x is not None: lander(img, lander_x - pan * 0.6, base)
    bob = int(round(1.2 * math.sin(t_global * 2.6)))          # 숨 쉬듯 살짝 들썩(정지 방지)
    (lhx, lhy), (rhx, rhy) = sprite(img, ASTRO, APAL, x, base, s=s, bob=bob)
    h_px = base - (lhy - bob) - 12
    d, landed = drop_pos(tdrop, t, h_px, T_MOON)
    if not landed:
        feather(img, lhx, lhy + d, 0.12)
        hammer(img, rhx, rhy + d, 0.0)
    else:
        feather(img, lhx - 6, base - 2, 1.5)
        hammer(img, rhx - 5, base - 2, -1.5)
    if landed:
        age = t - tdrop - T_MOON
        dust(img, lhx, base, age, 8, seed=2); dust(img, rhx, base, age, 10, seed=3)
    return landed

# ---------- 훅 / 끝 ----------
CTA_BASE = 194      # 끝 장면: 구독 알약(그림 y 약 136~151) 아래로 우주인을 내림

def hook_art(ctx):
    img, th = ctx.img, ctx.th
    tt = th if th >= 0 else -5.0                       # 반복 이음새: 끝에선 손에 든 상태
    base = 172 if th >= 0 else CTA_BASE + (172 - CTA_BASE) * ease((th + 1.2) / 1.2)
    moon_drop(img, tt, 80, base, 0.3, pan=th * 10, s=3, t_global=th, lander_x=150)
    land = 0.3 + T_MOON
    if land <= th < land + 0.2: flash(img, 0.15 * (1 - (th - land) / 0.2))      # 착지 순간 번쩍(첫 프레임은 반복 이음새 위해 비움)

def cta_art(ctx):
    u = ctx.u
    moon_drop(ctx.img, -5.0, 80, CTA_BASE, 0.3, pan=(u - 3.6) * 10, s=3, t_global=u - 3.6, lander_x=150)

# ---------- 장면 ----------
def s1(ctx):  # 4~10: 지구 — 망치는 툭, 깃털은 하늘하늘
    img, u, t = ctx.img, ctx.u, ctx.t
    vgrad(img, smooth_cols([c('3a7ad8'), c('6aa8ee'), c('a8d4f8')], 10), 0, 172)
    for k in range(4):   # 구름
        x = (k * 60 + t * 10) % 240 - 30; y = 92 + k * 9
        ellipse(img, x, y, 14, 3, c('f4f8ff')); ellipse(img, x + 6, y - 2, 8, 3, c('ffffff'))
    rect(img, 0, 172, W, 200, c('3a8a34')); line(img, 0, 172, W, 172, c('6ac04a'))
    for k in range(24):
        gx = (k * 9 + int(2 * math.sin(t * 3 + k))) % W
        put(img, gx, 171, c('4aa03a')); put(img, gx + 1, 170, c('6ac04a'))
    base = 172; x = 80
    (lhx, lhy), (rhx, rhy) = sprite(img, ASTRO, EPAL, x, base, s=2)
    h_px = base - lhy - 12
    t0 = 0.6
    d, landed = drop_pos(t0, u, h_px, T_EARTH * 1.03)
    if not landed: hammer(img, rhx, rhy + d, 0.0)
    else: hammer(img, rhx - 5, base - 2, -1.5)
    if landed and u - t0 - T_EARTH < 0.25: flash(img, 0.12)
    # 깃털: 공기 저항으로 천천히, 좌우로 흔들림 (그림용 느린 낙하)
    fu = max(0.0, u - t0)
    fd = min(h_px, fu * 4.2)
    sw = 9 * math.sin(fu * 2.6) * (fd < h_px)
    if fd < h_px: feather(img, lhx + sw, lhy + fd, 0.15 + 0.5 * math.sin(fu * 2.6 + 0.6))
    else: feather(img, lhx - 6, base - 2, 1.5)
    if u > 2.8:   # 공기 알갱이가 깃털을 위로 밂
        for k in range(10):
            ph = (t * 1.6 + k / 10) % 1
            ax = lhx + sw - 8 + (k % 5) * 4; ay = lhy + fd + 22 - ph * 18
            put(img, ax, ay, c('ffffff')); put(img, ax, ay - 1, c('d8ecff'))
        label(ctx, ctx.TX['l_air'], lhx + sw - 16, lhy + fd + 8, WHITE)
    label(ctx, ctx.TX['l_earth'], 150, 120, WHITE)

def s2(ctx):  # 10~16: 아폴로 15호 데이비드 스콧, 동시에 착지
    img, u, t = ctx.img, ctx.u, ctx.t
    moon_drop(img, u, 90, 172, 2.95, pan=u * 6, s=3, t_global=t, lander_x=36)
    label(ctx, ctx.TX['l_ap'], 90, 120, V2_YELLOW)
    if 0.6 < u < 2.9:   # 높이 표시
        for y in range(136, 172, 3): put(img, 122, y, c('ffd85a'))
        label(ctx, ctx.TX['l_5ft'], 126, 152, V2_YELLOW, align='l')

def drop_column(img, ctx, x, label_txt, g, t, period, top=126, base=170, col=c('c4c4ca'), sky=c('0a0a14')):
    """한 칸: 공(망치) + 깃털을 함께 떨어뜨리고 초시계."""
    rect(img, x - 30, 84, x + 30, base + 1, sky)
    edge_of(img, (XX >= x - 30) & (XX < x + 30) & (YY >= 84) & (YY < base + 1), c('3a3e70'))
    rect(img, x - 30, base, x + 30, base + 4, col)
    T = math.sqrt(2 * H_DROP / g)
    ph = t % period
    u = min(ph, T)
    d = (base - top - 12) * (u / T) ** 2
    if ph < T:
        hammer(img, x + 10, top + d, 0.0); feather(img, x - 10, top + d, 0.12)
    else:
        hammer(img, x + 5, base - 2, -1.5); feather(img, x - 16, base - 2, 1.5)
    for y in range(top, base, 4): put(img, x + 24, y, c('5a5e90'))
    return u, ph >= T

def s3(ctx):  # 16~22: 시간 비교 — 달 1.4초 vs 지구(공기 없음) 0.6초
    img, u, t = ctx.img, ctx.u, ctx.t
    vgrad(img, smooth_cols([c('080a20'), c('0e1236'), c('161a48')], 10), 0, H)
    stars(img, t, 40, seed=13, drift=14)
    um, lm = drop_column(img, ctx, 50, 'MOON', G_MOON, u + 0.0, 1.9, col=MOONG[3])          # 칸마다 자기 주기로 되풀이
    ue, le = drop_column(img, ctx, 130, 'EARTH', G_EARTH, u + 0.0, 0.95, col=c('3a8a34'), sky=c('1a3a6a'))
    label(ctx, ctx.TX['l_moon'], 50, 92, WHITE)
    label(ctx, ctx.TX['l_novac'], 130, 92, (190, 220, 255))
    label(ctx, f'{um:.2f} s' if ctx.L == 'en' else f'{um:.2f}초', 50, 104, V2_ORANGE if lm else WHITE, scale=1)
    label(ctx, f'{ue:.2f} s' if ctx.L == 'en' else f'{ue:.2f}초', 130, 104, V2_ORANGE if le else WHITE, scale=1)
    if u > 0.8: label(ctx, ctx.TX['l_g'], 50, 117, V2_YELLOW)

def s4(ctx):  # 22~29: 같은 비율로 빨라짐 — 진공 관 안에서 나란히
    img, u, t = ctx.img, ctx.u, ctx.t
    vgrad(img, smooth_cols([c('080a20'), c('0e1236'), c('161a48')], 10), 0, H)
    stars(img, t, 30, seed=21, drift=14)
    x0, x1, y0, y1 = 36, 126, 86, 172          # 진공 유리관
    rect(img, x0, y0, x1, y1, c('0c1430'))
    for y in range(y0, y1):
        put(img, x0, y, c('8ad8ff')); put(img, x1, y, c('5a9ac8')); put(img, x0 + 3, y, c('2a4a7a'))
        if (y + int(t * 20)) % 23 < 2: put(img, x0 + 5, y, c('d8f4ff'))
    rect(img, x0 - 3, y0 - 3, x1 + 4, y0, c('9aa0ae')); rect(img, x0 - 3, y1, x1 + 4, y1 + 3, c('9aa0ae'))
    fx, hx = 56, 106
    per = 1.45; ph = u % per; T = 1.2
    k = min(1, ph / T)
    top = y0 + 20; span = y1 - top - 16
    d = span * k * k
    for j in range(1, 6):   # 잔상: 같은 높이 → 같은 가속
        kk = max(0, k - j * 0.1); dd = span * kk * kk
        for xx in (fx, hx): put(img, xx, top + dd + 6, c('3a4a7a')); put(img, xx + 1, top + dd + 6, c('3a4a7a'))
    feather(img, fx, top + d, 0.15)
    hammer(img, hx, top + d, 0.0)
    label(ctx, ctx.TX['l_fea'], fx, y0 + 8, WHITE)
    label(ctx, ctx.TX['l_ham'], hx, y0 + 8, WHITE)
    v = k                                         # 속도 막대 두 개가 같이 자람
    for bx in (138, 152):
        rect(img, bx, 170 - 62 * v, bx + 10, 170, c('ff8a2a')); rect(img, bx, 170 - 62 * v, bx + 10, 172 - 62 * v, c('ffd0a0'))
        edge_of(img, (XX >= bx) & (XX < bx + 10) & (YY >= 170 - 62 * v) & (YY < 170), OUT)
    label(ctx, ctx.TX['l_same'], 178, 100, V2_ORANGE, align='r')
    label(ctx, ctx.TX['l_vac'], (fx + hx) / 2, 132, (150, 220, 255))

SCENES = [(4.0, 10.0, s1), (10.0, 16.0, s2), (16.0, 22.0, s3), (22.0, 29.0, s4)]

META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'series': 'What If', 'ep': N,
        'title': 'Apollo 15 hammer and feather drop: which landed first?',
        'hook': f'With no air on the Moon, a hammer and a feather dropped from about 5 feet land together after about {T_MOON:.1f} seconds.',
        'body': [f'[On Earth] Air resistance slows the feather, so the hammer wins.',
                 f'[Apollo 15, 1971] Commander David Scott dropped a {HAMMER_KG} kg aluminum geology hammer and a falcon feather from about 1.6 m; both hit the surface at the same time.',
                 f'[Why] Moon gravity is 1.62 m/s², about 1/6 of Earth\'s, so a 1.6 m fall takes about {T_MOON:.1f} s there (about {T_EARTH:.1f} s on an airless Earth). Gravity accelerates every object at the same rate.',
                 'Simplified for a short video; visuals made with code for explanation.'],
        'extra_tags': ['hammer and feather drop', 'apollo 15', 'feather and hammer on the moon', 'moon gravity', 'galileo experiment',
                       'free fall', 'david scott', 'physics shorts', 'space facts'],
        'sources': ['NASA NSSDC: The Apollo 15 Hammer-Feather Drop (nssdc.gsfc.nasa.gov)', 'NASA Science: The Apollo 15 Hammer-Feather Drop (science.nasa.gov)',
                    'NASA Moon Fact Sheet (nssdc.gsfc.nasa.gov)', 'NASA APOD 2011-11-01: Apollo 15 hammer and feather'],
        'next': 'What If #44: The 1859 solar storm hit today',
        'bonus': '"Which proves that Mr. Galileo was correct in his findings," Scott said after the drop.', 'question': 'Did you guess they would tie?'},
 'ko': {'channel': 'whatif_ko', 'series': '만약에', 'ep': N,
        'title': '달에서 망치와 깃털을 떨어뜨리면? 1.4초 동시 착지',
        'hook': f'공기가 없는 달에선 약 1.6m 높이에서 떨어뜨린 망치와 깃털이 약 {T_MOON:.1f}초 뒤 동시에 땅에 닿아요.',
        'body': ['[지구에선] 공기 저항이 깃털을 늦춰서 망치가 먼저 떨어져요.',
                 f'[아폴로 15호, 1971년] 데이비드 스콧 선장이 {HAMMER_KG}kg 알루미늄 망치와 매 깃털을 약 1.6m에서 떨어뜨렸고, 둘은 동시에 닿았어요.',
                 f'[이유] 달 중력은 1.62m/s², 지구의 약 6분의 1이라 1.6m 낙하에 약 {T_MOON:.1f}초 걸려요(공기 없는 지구라면 약 {T_EARTH:.1f}초). 중력은 모든 물체를 같은 비율로 빨라지게 해요.',
                 '짧은 영상을 위해 단순화했어요. 그림은 설명용으로 코드로 만들었어요.'],
        'extra_tags': ['망치와 깃털', '아폴로 15호', '달 중력', '갈릴레이', '자유 낙하', '물리 실험', '과학 쇼츠', '만약에'],
        'sources': ['NASA NSSDC: Apollo 15 Hammer-Feather Drop', 'NASA Science: The Apollo 15 Hammer-Feather Drop', 'NASA Moon Fact Sheet'],
        'next': '만약에 #44 1859년 태양 폭풍이 오늘 오면?',
        'bonus': '스콧은 "갈릴레이가 옳았다"고 말했어요.', 'question': '동시에 떨어질 줄 알았나요?'},
}
