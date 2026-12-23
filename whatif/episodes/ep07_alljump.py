"""만약에 #7 — 모든 사람이 동시에 점프하면? / What if everyone on Earth jumped at once?"""
import math, numpy as np
from whatif_core import *
from wk_lib import *

N = 7
POP = 8.2e9                     # UN World Population Prospects 2024: nearly 8.2 billion by mid-2024
AVG_KG = 62.0                   # Walpole et al. 2012 (BMC Public Health): global average adult body mass
M_PEOPLE = POP * AVG_KG         # 5.0e11 kg
M_EARTH = 5.972e24
JUMP_M = 0.5
SHIFT_M = M_PEOPLE / (M_EARTH + M_PEOPLE) * JUMP_M     # 4.2e-14 m
ATOM_M = 1.06e-10               # hydrogen atom diameter (2 x Bohr radius)
PROTON_M = 1.68e-15             # proton diameter (2 x 0.84 fm charge radius)
X_ATOM = ATOM_M / SHIFT_M       # ~2,500
X_ATOM_R = round(X_ATOM, -2)
N_PROTONS = SHIFT_M / PROTON_M  # ~25
E_J = M_PEOPLE * 9.81 * JUMP_M  # 2.5e12 J
TNT_T = E_J / 4.184e9           # ~590 tons of TNT
LB = 2.20462
FACTS = {'people_mass_kg': M_PEOPLE, 'earth_shift_m': SHIFT_M, 'earth_shift_in': SHIFT_M * 39.3701, 'atom_over_shift': X_ATOM,
         'shift_in_protons': N_PROTONS, 'landing_energy_J': E_J, 'tnt_tons': TNT_T}
CHECKS = [f'8.2e9 people x 62 kg = {M_PEOPLE:.2e} kg (= {M_PEOPLE * LB:.2e} lb); counting everyone as an average adult is a generous upper estimate',
          f'Centre of mass stays put: Earth moves m/(M+m) x 0.5 m = {M_PEOPLE:.2e}/{M_EARTH:.3e} x 0.5 = {SHIFT_M:.2e} m',
          f'Hydrogen atom ~1.06e-10 m wide -> {X_ATOM:,.0f}x the shift; proton ~1.68e-15 m -> shift = {N_PROTONS:.0f} protons',
          f'Landing energy m g h = {E_J:.2e} J = {TNT_T:,.0f} tons of TNT (4.184e9 J per ton), spread over billions of landings worldwide',
          'When everyone lands, the momentum cancels and Earth moves back to where it was']

SHIFT_STR = '0.00000000000004 m'
TX = {
 'en': dict(h1='What if everyone', h2='jumped at once?', b1='Earth would move less than', b2='the width of one atom', next='Earth falls in?',
            s1a='Everyone', s1b='Average adult: ~137 lb (62 kg)', s1c=f'Total: ~{M_PEOPLE * LB / 1e12:.1f} trillion lb',
            s2c='3', s2d='2', s2e='1', s2a='JUMP!', s2b='Earth gets pushed down', s2f=f'(~{SHIFT_M * 39.3701 * 1e12:.1f} trillionths of an inch)',
            s3a='Zoom in...', s3b=f'An atom is ~{X_ATOM_R:,.0f}x wider', s3c="than Earth's tiny move", s3d=f"= about {N_PROTONS:.0f} protons in a row", s3e="Earth's move",
            s4a='Thud.', s4b='Earth springs right back', s4c=f'Landing: ~{round(TNT_T, -1):.0f} tons of TNT energy', s4d='spread over the whole planet', s4e='No quake. Earth shrugs.',
            sc=['1 m', '1 mm', '1 µm', '1 nm', 'atom', 'nucleus']),
 'ko': dict(h1='모든 사람이', h2='동시에 뛰면?', b1='지구는 원자 하나 폭도', b2='안 움직여요', next='지구가 태양으로?',
            s1a='전 인류', s1b='평균 몸무게 약 62kg', s1c=f'합계 약 {M_PEOPLE / 1e11:.0f}천억 kg',
            s2c='3', s2d='2', s2e='1', s2a='점프!', s2b='지구가 밀려 내려가는 거리', s2f=SHIFT_STR,
            s3a='확대...', s3b='지구가 움직인 거리보다', s3c=f'원자 하나가 약 {X_ATOM_R:,.0f}배 더 커요', s3d=f'= 양성자 약 {N_PROTONS:.0f}개 길이', s3e='지구 이동',
            s4a='쿵.', s4b='지구는 바로 제자리로', s4c=f'착지 에너지 TNT 약 {round(TNT_T, -1):.0f}톤', s4d='하지만 지구 전체로 흩어져요', s4e='지진도 없어요',
            sc=['1 m', '1 mm', '1 µm', '1 nm', '원자', '원자핵']),
}

SHIRTS = [c('e83a3a'), c('3a7ae0'), c('f0c030'), c('40b060'), c('e070c0'), c('f08a30'), c('e8e8f0')]
SKIN = [c('f2c8a0'), c('d8a070'), c('a06a40'), c('6a4024')]
MINI = [".H.", ".S.", "RRR", ".R.", "B.B", "B.B"]
def mini(img, x, y, k):
    pal = {'H': c('2a1a10'), 'S': SKIN[k % 4], 'R': SHIRTS[k % 7], 'B': c('2a3a6a')}
    sprite(img, MINI, pal, x, y, 1)

def ring_people(img, cx, cy, R, th, n=13, span=1.9, hop_amp=5):
    ph = (th % BEAT) / BEAT
    hop = 4 * ph * (1 - ph) * hop_amp
    for k in range(n):
        a = -math.pi / 2 + (k - (n - 1) / 2) * span / (n - 1)
        x = cx + (R + 1 + hop) * math.cos(a); y = cy + (R + 1 + hop) * math.sin(a)
        person(img, x, y + 1, 1, shirt=SHIRTS[k % 7])

def hook_art(ctx):
    img, th = ctx.img, ctx.th
    space_bg(img, ctx.t)
    globe(img, 90, 196, 54, 40 + th * 30, t=ctx.t)
    ring_people(img, 90, 196, 54, th, n=15, span=2.2)

def cta_art(ctx):
    img, th = ctx.img, ctx.th
    space_bg(img, ctx.t)
    sun(img, 150, 140, 40, ctx.t)
    k = (th * 0.25) % 1.0
    ex, ey = 30 + 50 * k, 260 - 60 * k
    for j in range(1, 8): put(img, ex - j * 5, ey + j * 6, c('6a8ad0'))
    globe(img, ex, ey, 14, 40 + th * 40, light=(0.8, -0.5, 0.4), clouds=False, t=ctx.t)

def s1(ctx):
    img, u = ctx.img, ctx.u
    vgrad(img, 0, H, c('0a1030'), c('1a2a50'))
    stars(img, ctx.t, seed=7, n=50, y1=100)
    rows_total = 22
    shown = int(min(rows_total, u / 4.6 * rows_total + 1))
    for row in range(shown):
        y = 246 - row * 6
        off = (row % 2) * 2
        for i in range(44):
            x = 2 + i * 4 + off
            k = (row * 31 + i * 7) % 97
            bob = 1 if ((ctx.t * 4 + k * 0.37) % 1.0) < 0.2 else 0
            mini(img, x, y - bob, k)
    pop = POP * ease(u / 4.6)
    ctx.text(ctx.TX['s1a'], 40, GOLD, 2)
    ctx.text(counter_str(round(pop, -6)), 84, WHITE, 2)
    if u > 1.5: ctx.text(ctx.TX['s1b'], 376)
    if u > 3.0: ctx.text(ctx.TX['s1c'], 396, CYAN)

def s2(ctx):
    img, u = ctx.img, ctx.u
    vgrad(img, 0, 220, c('3a78d8'), c('a8d4f8'), steps=6)
    clouds(img, ctx.t, ((20, 70, 0.9), (110, 110, 0.7), (60, 160, 0.55)), speed=10)
    # curved ground of the planet
    D = np.hypot(XX + 0.5 - 90, YY + 0.5 - 900)
    gm = D < 690
    img[gm] = c('4aa83a')
    img[gm & (D > 686)] = c('8ad85a')
    img[gm & (D < 678)] = c('5a3a1a')
    for x in range(0, W, 9): rect(img, x, 224 + (x * 7) % 30, x + 2, 225 + (x * 7) % 30, c('3a2410'))
    jump_at = [1.5, 2.5, 3.5, 4.5, 5.5]
    h = 0.0
    for j0 in jump_at:
        a = u - j0
        if 0 <= a < 0.64: h = 4 * (a / 0.64) * (1 - a / 0.64) * 12
    for i in range(9):
        x = 14 + i * 19
        gy = 900 - math.sqrt(690 ** 2 - (x - 90) ** 2)
        bob = (1 if math.sin(ctx.t * 12 + i) > 0 else 0) if u < 1.5 else 0
        person(img, x, gy - h + bob, 2, shirt=SHIRTS[i % 7])
    if u >= 1.5:
        a = ease((u - 1.5) / 0.4)
        arrow(img, 90, 216, 90, 216 + 16 * a, c('ff5a5a'), 4)
        arrow(img, 91, 216, 91, 216 + 16 * a, c('ff5a5a'), 4)
    if u < 1.5:
        k = int(u / 0.5)
        ctx.text(ctx.TX[['s2c', 's2d', 's2e'][min(2, k)]], 60, WHITE, 3)
    else:
        ctx.text(ctx.TX['s2a'], pop_y(u - 1.5, 40), RED, 3)
    if u > 2.0:
        ctx.text(ctx.TX['s2b'], 376)
        ctx.text(SHIFT_STR, 396, RED)
        if ctx.L == 'en': ctx.text(ctx.TX['s2f'], 416, (150, 150, 190))

def s3(ctx):
    img, u = ctx.img, ctx.u
    img[:] = c('04030e')
    sc = ctx.TX['sc']
    if u < 2.0:
        # zoom tunnel: nested squares rushing outward, one scale step per half second
        z = u / 2.0 * 4
        for k in range(14):
            s = 6 * 1.6 ** (k - (z * 4) % 1)
            col = [c('2a3a7a'), c('3a5aa8'), c('5a8ad8')][k % 3]
            if s < 200: circle(img, 90, 180, s, col) if k % 2 else (rect(img, 90 - s, 180 - s, 90 + s, 180 - s + 1, col), rect(img, 90 - s, 180 + s, 90 + s, 180 + s + 1, col), rect(img, 90 - s, 180 - s, 90 - s + 1, 180 + s, col), rect(img, 90 + s, 180 - s, 90 + s + 1, 180 + s, col))
        lab = sc[min(4, int(z) + 0)]
        ctx.text(lab, 84, CYAN, 2)
    elif u < 3.6:
        a = u - 2.0
        # hydrogen-ish atom: fuzzy electron cloud + orbit paths
        for k in range(3):
            ang = k * math.pi / 3
            for i in range(120):
                q = i / 120 * 6.28
                x, y = 46 * math.cos(q), 16 * math.sin(q)
                put(img, 90 + x * math.cos(ang) - y * math.sin(ang), 180 + x * math.sin(ang) + y * math.cos(ang), c('2a4a9a'))
            q = ctx.t * (3 + k) + k
            x, y = 46 * math.cos(q), 16 * math.sin(q)
            ball(img, 90 + x * math.cos(ang) - y * math.sin(ang), 180 + x * math.sin(ang) + y * math.cos(ang), 2.5, ramp('2a6ad0', '7ab8ff', 'e0f0ff'))
        rings_glow(img, 90, 180, 3, c('ffb060'), n=3, step=2, strength=0.4)
        ball(img, 90, 180, 3, ramp('a83a1a', 'f07a3a', 'ffd0a0'))
        ctx.text(sc[4], 84, CYAN, 2)
        ctx.text(ctx.TX['s3b'], 376); ctx.text(ctx.TX['s3c'], 396, CYAN)
    else:
        a = u - 3.6
        # inside the nucleus scale: a red ruler = Earth's move, filled with ~25 protons
        n = int(round(N_PROTONS))
        L = 150; x0 = 15
        rect(img, x0, 200, x0 + L, 202, c('ff5a5a'))
        rect(img, x0, 194, x0 + 1, 208, c('ff5a5a')); rect(img, x0 + L - 1, 194, x0 + L, 208, c('ff5a5a'))
        show = int(min(n, a / 1.6 * n + 1))
        d = L / n
        for i in range(show):
            ball(img, x0 + d * (i + 0.5), 186 + math.sin(ctx.t * 6 + i) * 0.8, d * 0.48, ramp('8a1a1a', 'd04040', 'ff9090', 'ffe0e0'))
        label(ctx, ctx.TX['s3e'], 90, 210, RED)
        ctx.text(sc[5], 84, CYAN, 2)
        ctx.text(ctx.TX['s3d'], 376, WHITE)
    ctx.text(ctx.TX['s3a'], 40, GOLD, 2)

def s4(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t, 0.6)
    land = 0.5
    sq = 0.0
    if u >= land: sq = math.exp(-(u - land) * 6) * math.sin((u - land) * 30)
    cx, cy, R = 90, 184, 58
    globe(img, cx, cy + sq * 2, R, 40 + ctx.t * 25, t=ctx.t)
    r = np.random.default_rng(77)
    if u >= land:
        for k in range(90):
            t0 = land + r.random() * 4.5
            a = u - t0
            if 0 <= a < 0.6:
                lat, lon = r.uniform(-1.2, 1.2), r.uniform(-1.4, 1.4)
                x = cx + R * math.cos(lat) * math.sin(lon); y = cy + sq * 2 - R * math.sin(lat)
                rr = 1 + a * 8
                circle(img, x, y, rr, c('ffffff') if a < 0.3 else c('8ab4ff'))
    ring_people(img, cx, cy + sq * 2, R, ctx.t if u < land else 0.0, n=13, span=2.0, hop_amp=5 if u < land else 0)
    ctx.text(ctx.TX['s4a'], pop_y(u - land, 40), GOLD, 3 if ctx.L == 'ko' else 2)
    if u > 1.0: ctx.text(ctx.TX['s4b'], 108, WHITE)
    if u > 2.0: ctx.text(ctx.TX['s4c'], 376); ctx.text(ctx.TX['s4d'], 396, CYAN)
    if u > 3.5: ctx.text(ctx.TX['s4e'], 416, (150, 150, 190))

SCENES = [(4, 10, s1), (10, 16, s2), (16, 22, s3), (22, 29, s4)]
SFX = [(4.0, 'rise', 0.8), (10.0, 'beep', 0.8), (10.5, 'beep', 0.8), (11.0, 'beep', 0.8), (11.5, 'whoosh', 1.0), (12.14, 'boom', 0.5),
       (16.0, 'zap', 0.8), (18.0, 'ding', 0.6), (19.6, 'tick', 0.7), (22.5, 'boom', 0.9), (22.5, 'rumble', 0.5)]

SRC_EN = ['UN World Population Prospects 2024: nearly 8.2 billion people by mid-2024',
          'Walpole et al. 2012, BMC Public Health: average adult body mass about 62 kg; Earth mass 5.972e24 kg (NASA)',
          'Centre of mass: Earth shift = m/(M+m) x 0.5 m = 4e-14 m; hydrogen atom ~1.06e-10 m (2 Bohr radii), proton ~1.68e-15 m (CODATA charge radius 0.84 fm)']
SRC_KO = ['유엔 세계 인구 전망 2024: 2024년 중반 세계 인구 약 82억 명',
          'Walpole 외 2012, BMC Public Health: 성인 평균 몸무게 약 62kg, 지구 질량 5.972×10²⁴kg(NASA)',
          '질량중심: 지구 이동 = m/(M+m) × 0.5m = 4×10⁻¹⁴m, 수소 원자 약 10⁻¹⁰m, 양성자 약 1.7×10⁻¹⁵m']
META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'title': 'What if all 8 billion people jumped at once?', 'series': 'What If', 'ep': 7,
        'hook': 'If all 8 billion people jumped at the same moment, Earth would move about 0.00000000000004 m, thousands of times smaller than an atom.',
        'body': [f'All of us together weigh at most about {M_PEOPLE * LB / 1e12:.1f} trillion pounds (counting everyone as an average adult). Earth is about 12 trillion times heavier.',
                 f'So Earth gets pushed down by about 4e-14 m: an atom is ~{X_ATOM_R:,.0f}x wider. That is about {N_PROTONS:.0f} protons in a row.',
                 f'When we land, Earth springs right back. The landing energy (~{round(TNT_T, -1):.0f} tons of TNT) is spread across the whole planet.',
                 'Simplified visuals for education. All art and music are made with code.'],
        'next': 'What If #8: What if Earth stopped orbiting the Sun?', 'bonus': 'Earth is about 12 trillion times heavier than all humans combined.',
        'question': 'Would you join the jump?', 'extra_tags': ['everyone jumps at once', 'physics', 'earth'], 'sources': SRC_EN},
 'ko': {'channel': 'whatif_ko', 'title': '80억 명이 동시에 점프하면? 지구는...', 'series': '만약에', 'ep': 7,
        'hook': '80억 명이 한꺼번에 뛰어도 지구는 약 0.00000000000004m, 원자보다 수천 배 작은 거리만 움직여요.',
        'body': ['인류를 다 합쳐도 많아야 약 5천억 kg(모두 성인 평균으로 쳐서), 지구는 그보다 약 12조 배 무거워요.',
                 f'그래서 지구는 4×10⁻¹⁴m쯤 밀려요. 원자 하나가 약 {X_ATOM_R:,.0f}배 더 크고, 양성자 약 {N_PROTONS:.0f}개 길이예요.',
                 f'착지하면 지구는 바로 제자리로 돌아와요. 착지 에너지(TNT 약 {round(TNT_T, -1):.0f}톤)도 지구 전체로 흩어져요.',
                 '이해를 돕기 위해 단순화한 그림입니다. 그림과 음악은 모두 코드로 만들었습니다.'],
        'next': '만약에 #8 지구가 공전을 멈추면?', 'bonus': '지구는 인류 전체보다 약 12조 배 무거워요.',
        'question': '같이 뛰실 분?', 'extra_tags': ['동시에점프', '물리'], 'sources': SRC_KO},
}
