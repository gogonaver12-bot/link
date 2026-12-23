"""만약에 #4 — 지구를 관통하는 터널에 떨어지면? / What if you fell through a tunnel through Earth?"""
import math, numpy as np
from whatif_core import *
from wk_lib import *

N = 4
# ---- physics: fall through a pole-to-pole tunnel, no air, real (PREM) density ----
R_E = 6371.0                       # km
G_N = 6.674e-11
def _prem_rho(r):                  # g/cm^3, Dziewonski & Anderson 1981 (PREM), x = r / 6371
    x = r / R_E
    if r < 1221.5: return 13.0885 - 8.8381 * x * x
    if r < 3480.0: return 12.5815 - 1.2638 * x - 3.6426 * x * x - 5.5281 * x ** 3
    if r < 5701.0: return 7.9565 - 6.4761 * x + 5.5283 * x * x - 3.0807 * x ** 3
    if r < 5771.0: return 5.3197 - 1.4836 * x
    if r < 5971.0: return 11.2494 - 8.0298 * x
    if r < 6151.0: return 7.1089 - 3.8045 * x
    if r < 6346.6: return 2.6910 + 0.6924 * x
    if r < 6356.0: return 2.900
    if r < 6368.0: return 2.600
    return 1.020
_NR = 6371
_dr = R_E / _NR
_M = np.zeros(_NR + 1)
for _i in range(_NR):
    _r = (_i + 0.5) * _dr
    _M[_i + 1] = _M[_i] + 4 * math.pi * (_r * 1e3) ** 2 * _prem_rho(_r) * 1e3 * _dr * 1e3
M_EARTH = float(_M[-1])                  # 5.97e24 kg (check against 5.972e24)
def _g(r_km):
    i = min(_NR, int(r_km / _dr)); return G_N * _M[i] / max(1.0, r_km * 1e3) ** 2
# integrate surface -> centre
_ts, _rs, _vs = [0.0], [R_E * 1e3], [0.0]
_r, _v, _t, _dt = R_E * 1e3, 0.0, 0.0, 0.25
while _r > 0:
    _v += _g(_r / 1e3) * _dt; _r -= _v * _dt; _t += _dt
    _ts.append(_t); _rs.append(max(0.0, _r)); _vs.append(_v)
T_CENTRE = _t                                  # s
T_HALF = 2 * T_CENTRE                          # surface -> far surface, 38.2 min
V_MAX_KMH = float(_vs[-1] * 3.6)                     # 35,700 km/h at the centre
G_SURF = _g(R_E)
T_HALF_UNIFORM = math.pi * math.sqrt(R_E * 1e3 / 9.81)   # 42.2 min (uniform density)
V_ISS_KMH = 7.66 * 3600                        # 27,576 km/h
V_JET_KMH = 900
_TS, _RS, _VS = np.array(_ts), np.array(_rs), np.array(_vs)
def state(ts):
    """signed position (km, + = start side) and speed (km/h) at sim time ts (periodic)."""
    P = 2 * T_HALF; ts = ts % P
    side = 1
    if ts > T_HALF: ts -= T_HALF; side = -1
    if ts <= T_CENTRE:
        r = np.interp(ts, _TS, _RS); v = np.interp(ts, _TS, _VS); s = 1
    else:
        tt = T_HALF - ts; r = np.interp(tt, _TS, _RS); v = np.interp(tt, _TS, _VS); s = -1
    return side * s * r / 1e3, v * 3.6

FACTS = {'earth_mass_from_PREM_kg': float(M_EARTH), 'g_surface': float(G_SURF), 'fall_time_real_min': T_HALF / 60,
         'fall_time_uniform_min': T_HALF_UNIFORM / 60, 'max_speed_kmh': float(V_MAX_KMH), 'max_speed_mph': float(V_MAX_KMH * MPH),
         'max_speed_kms': float(V_MAX_KMH / 3600), 'round_trip_min': 2 * T_HALF / 60, 'iss_kmh': V_ISS_KMH}
CHECKS = [f'PREM density integrated gives Earth mass {M_EARTH:.4e} kg (real 5.972e24) and surface g {G_SURF:.2f} m/s^2',
          f'Free fall through a pole-to-pole tunnel with PREM gravity, no air: surface to far surface = {T_HALF / 60:.2f} min (Klotz 2015: 38 min 11 s)',
          f'Uniform-density Earth: pi*sqrt(R/g) = pi*sqrt(6.371e6/9.81) = {T_HALF_UNIFORM / 60:.2f} min',
          f'Top speed at the centre = {V_MAX_KMH / 3600:.2f} km/s = {V_MAX_KMH:,.0f} km/h = {V_MAX_KMH * MPH:,.0f} mph (ISS 7.66 km/s = {V_ISS_KMH:,.0f} km/h)',
          f'Round trip = 2 x {T_HALF / 60:.2f} = {2 * T_HALF / 60:.1f} min']

TMIN = int(round(T_HALF / 60)); TUNI = int(round(T_HALF_UNIFORM / 60)); RT = 2 * T_HALF / 60
TX = {
 'en': dict(h1='What if you fell', h2='through Earth?', b1="You'd pop out the other side", b2=f'in just {TMIN} minutes', next='Jump on Pluto?',
            l1='crust', l2='mantle', l3='outer core', l4='inner core',
            s1a='Jump in!', s1b='Speed: {s}', s1c='Gravity pulls you to the center',
            s2a='Top speed', s2b='Right at the center of Earth', s2c='Faster than the ISS!', s2j='Airliner', s2i='ISS', s2y='You',
            s3a='Other side!', s3b='You stop right at the surface', s3c='Grab the edge, or fall back in',
            s4a='Forever!', s4b='Round trip: 1 h {m} min', s4c=f'Real Earth: {TMIN} min (dense core)', s4d=f'Uniform Earth: {TUNI} min', s4e='No air, no heat: a thought trip', s4f='Round trips: {n}'),
 'ko': dict(h1='지구 관통 터널에', h2='떨어지면?', b1='반대편까지 걸리는 시간', b2=f'딱 {TMIN}분', next='다른 행성 점프?',
            l1='지각', l2='맨틀', l3='외핵', l4='내핵',
            s1a='뛰어들기!', s1b='속도: {s}', s1c='중력이 중심으로 끌어당겨요',
            s2a='최고 속도', s2b='지구 한가운데에서', s2c='우주정거장보다 빨라요!', s2j='여객기', s2i='ISS', s2y='나',
            s3a='반대편 도착!', s3b='딱 지표면에서 멈춰요', s3c='못 잡으면 다시 떨어져요',
            s4a='무한 반복!', s4b='왕복 1시간 {m}분', s4c=f'실제 지구: {TMIN}분 (무거운 핵)', s4d=f'밀도가 고른 지구: {TUNI}분', s4e='공기·열은 무시한 사고실험', s4f='반복 {n}회'),
}

CX, CY, RD = 90, 180, 66
CRUST = ramp('3a6a2a', '5a8a3a', '7aa84a')
MANT_U = ramp('7a2a10', '9a3a14', 'b8501c')
MANT_L = ramp('8a3010', 'b0441a', 'd06024')
OCORE = ramp('c06a10', 'e08a1a', 'f8b030')
ICORE = ramp('f0c040', 'ffe070', 'fff8c8')
RR = np.hypot(XX + 0.5 - CX, YY + 0.5 - CY) / RD
ANG = np.arctan2(YY + 0.5 - CY, XX + 0.5 - CX)
LIT = np.clip(-(XX + 0.5 - CX) / RD * 0.6 - (YY + 0.5 - CY) / RD * 0.6, -1, 1)

def section(img, t, cx=CX, cy=CY, rd=RD):
    """Earth cut in half: banded layers, slow convection specks, tunnel down the middle."""
    if (cx, cy, rd) == (CX, CY, RD): R_, A_, L_ = RR, ANG, LIT
    else:
        R_ = np.hypot(XX + 0.5 - cx, YY + 0.5 - cy) / rd; A_ = np.arctan2(YY + 0.5 - cy, XX + 0.5 - cx)
        L_ = np.clip(-(XX + 0.5 - cx) / rd * 0.6 - (YY + 0.5 - cy) / rd * 0.6, -1, 1)
    layers = [(0.0, 1221.5 / R_E, ICORE), (1221.5 / R_E, 3480 / R_E, OCORE), (3480 / R_E, 5701 / R_E, MANT_L), (5701 / R_E, 0.975, MANT_U), (0.975, 1.0, CRUST)]
    for (a, b, rmp) in layers:
        m = (R_ >= a) & (R_ < b)
        f = (R_ - a) / max(1e-3, b - a)
        k = ((L_ + 1) * 1.25 + (0.5 - f) * 0.9 + 0.2)
        if 0.15 < a < 0.97:      # slow convection streaks (mantle & outer core keep churning)
            sp = 1.6 if a < 0.6 else -0.9
            k = k + 0.55 * (np.sin(6 * A_ + 9 * R_ + t * sp * 3) > 0.35) - 0.35 * (np.sin(4 * A_ - 7 * R_ - t * sp * 2) > 0.7)
        k = np.clip(k.astype(int), 0, 2)
        img[m] = rmp[k[m]]
        # boundary line
        e = m & (R_ < a + 1.0 / rd) & (a > 0)
        img[e] = rmp[0] * 0.7
    # convection specks
    r = np.random.default_rng(14)
    for k in range(120):
        rr0 = 0.22 + r.random() * 0.74; a0 = r.random() * 6.28
        sp = (0.25 if rr0 < 0.546 else 0.08) * (1 if k % 2 else -1)
        a = a0 + t * sp
        x, y = cx + rr0 * rd * math.cos(a), cy + rr0 * rd * math.sin(a)
        col = OCORE[2] if rr0 < 0.546 else MANT_L[2]
        put(img, x, y, col * 1.1 if (k + int(t * 3)) % 4 else col * 0.8)
    ring = (R_ >= 0.975) & (R_ < 1.0)
    sea = ring & (np.sin(A_ * 7 + 1.3) + 0.5 * np.sin(A_ * 17) < 0.1)
    img[sea] = np.where((L_[sea] > 0)[:, None], c('3a8ad8'), c('1a5aa8'))
    outline(img, R_ < 1.0, c('05040a'))
    # tunnel
    rect(img, cx - 2, cy - rd, cx + 3, cy + rd + 1, c('0a0606'))
    rect(img, cx - 3, cy - rd, cx - 2, cy + rd + 1, c('d8c0a0')); rect(img, cx + 3, cy - rd, cx + 4, cy + rd + 1, c('8a7060'))

def faller(img, pos_km, v_kmh, cx=CX, cy=CY, rd=RD, upright=True):
    y = cy - pos_km / R_E * rd
    person(img, cx + 1, y + 6, 1)
    n = int(min(6, v_kmh / 5000))
    for k in range(n):
        put(img, cx - 1, y - 8 - k * 2 - (k * 3) % 2, c('ffffff')); put(img, cx + 2, y - 9 - k * 2, c('c8d8ff'))

S1G = (66, 182, 58)
def _labels(ctx, a):
    if a <= 0: return
    cx, cy, rd = S1G
    pts = [('l1', 0.99, -1.0), ('l2', 0.80, -0.45), ('l3', 0.40, 0.15), ('l4', 0.08, 0.7)]
    for i, (k, rr0, ang) in enumerate(pts):
        if a < i * 0.25: continue
        x0, y0 = cx + rr0 * rd * math.cos(ang), cy + rr0 * rd * math.sin(ang)
        x1 = 124; y1 = 136 + i * 22
        line(ctx.img, x0, y0, x1, y1 + 5, c('ffffff'))
        put(ctx.img, x0, y0, c('ffffff')); blk(ctx.img, x0 - 1, y0 - 1, 2, c('ffffff'))
        ctx.text(ctx.TX[k], LY(y1), WHITE, center=False, x=LX(x1) + 1)

def hook_art(ctx):
    img = ctx.img
    space_bg(img, ctx.t)
    rd = 62 * (1 + 0.05 * ctx.kp)
    section(img, ctx.th * 3.0 + 5.0, 90, 186, rd)
    pos, v = state((ctx.th + 3.0) * 700)
    faller(img, pos, v, 90, 186, rd)

def cta_art(ctx):
    img, th = ctx.img, ctx.th
    vgrad(img, 0, H, c('020208'), c('0a0a1e'))
    stars(img, ctx.t, seed=5, n=120)
    sun_x = 150; rect(img, sun_x, 120, sun_x + 2, 122, c('ffffff'))
    ball(img, 44, 140, 9, ramp('3a3434', '5a5250', '8a807a', 'b0a8a0'), outline_col=c('000000'))
    gm = ellipse_mask(90, 520, 300, 260)
    shade_fill(img, gm, ramp('5a4a3a', '9a8068', 'c8b090', 'eadcc4', 'fff4e4'), lx=-0.3, ly=-0.8, cx=90, cy=520, r=260)
    outline(img, gm, c('000000'))
    ph = (th * 0.35) % 1.0
    hgt = 4 * ph * (1 - ph) * 90
    person(img, 90, 262 - hgt, 1)
    for k in range(6):
        put(img, 70 + k * 8, 263, c('8a7058'))

def s1(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t, 0.8)
    cx, cy, rd = S1G
    section(img, ctx.t, cx, cy, rd)
    ts = max(0.0, (u - 0.5) / 5.5) * T_CENTRE
    pos, v = state(ts)
    if u < 0.5:
        person(img, cx + 1, cy - rd - 1 - 3 * math.sin(u / 0.5 * math.pi), 1)
    else:
        faller(img, pos, v, cx, cy, rd)
    _labels(ctx, (u - 0.6) / 1.5)
    ctx.text(ctx.TX['s1a'], 40, GOLD, 2)
    ctx.text(tclock(ts), 84, WHITE, 2)
    ctx.text(ctx.tx('s1b', s=ctx.spd(v)), 376)
    if u > 1.5: ctx.text(ctx.TX['s1c'], 396, CYAN)

def s2(ctx):
    img, u = ctx.img, ctx.u
    vgrad(img, 0, H, c('1a0804'), c('3a1206'))
    # rushing tunnel walls: speed streaks
    r = np.random.default_rng(22)
    for k in range(70):
        x = r.random() * W; ln = 6 + r.random() * 18; sp = 280 + r.random() * 200
        y = (r.random() * H - ctx.t * sp) % (H + 30) - 15
        col = [c('5a2a10'), c('8a4a1a'), c('c87a2a')][k % 3]
        rect(img, x, y, x + 1, y + ln, col)
    rings_glow(img, 90, 70, 6, c('ffd060'), n=3, step=5, strength=0.12)
    items = [(ctx.TX['s2j'], V_JET_KMH, (150, 170, 220)), (ctx.TX['s2i'], V_ISS_KMH, (127, 232, 255)), (ctx.TX['s2y'], V_MAX_KMH, (255, 216, 90))]
    bars(ctx, items, top=140, gap=38, step=1.0)
    for i, (_, v, _) in enumerate(items):
        ap = u - i * BEAT * 1.0
        if ap > 0.3:
            ctx.text(ctx.spd(v), LY(140 + i * 38) + 20, WHITE, center=False, x=LX(14))
    py = 120 + math.sin(ctx.t * 17) * 1.5
    person(img, 90, py, 1)
    for k in range(5):
        line(img, 86 - k % 2 * 2, py - 14 - k * 3, 86 - k % 2 * 2, py - 18 - k * 3, c('ffffff'))
        line(img, 95 + k % 2 * 2, py - 15 - k * 3, 95 + k % 2 * 2, py - 19 - k * 3, c('c8d8ff'))
    ctx.text(ctx.TX['s2a'], 40, GOLD, 2)
    ctx.text(ctx.spd(V_MAX_KMH), 84, WHITE, 2)
    ctx.text(ctx.TX['s2b'], 376)
    if u > 2.5: ctx.text(ctx.TX['s2c'], 396, CYAN)

S3G = (90, 168, 58)
def s3(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t, 0.8)
    cx, cy, rd = S3G
    section(img, ctx.t, cx, cy, rd)
    ts = T_CENTRE + min(1.0, u / 5.0) * T_CENTRE
    pos, v = state(ts)
    if u >= 5.0:
        wob = math.sin((u - 5.0) * 9) * 1.2 * max(0, 1 - (u - 5.0))
        person(img, cx + 1, cy + rd + 6 + wob, 1)
        for k in range(10):
            a = k / 10 * 6.28 + u * 3
            put(img, cx + 1 + 11 * math.cos(a), cy + rd + 3 + 6 * math.sin(a), c('ffd85a'))
    else:
        faller(img, pos, v, cx, cy, rd)
    ctx.text(ctx.TX['s3a'], 40, GOLD, 2)
    ctx.text(tclock(ts), 84, WHITE if u < 5 else LIME, 2)
    ctx.text(ctx.tx('s1b', s=ctx.spd(v if u < 5 else 0)), 376)
    if u > 3.0: ctx.text(ctx.TX['s3b'], 396, CYAN)

def s4(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t, 0.8)
    section(img, ctx.t, CX, 178, 60)
    ts = u * 1600
    pos, v = state(ts)
    # trace of recent positions
    for k in range(1, 26):
        p2, _ = state(max(0.0, ts - k * 22))
        y = 178 - p2 / R_E * 60
        put(img, CX - 6, y, c('ffd85a') if k < 10 else c('8a6a2a'))
        put(img, CX + 7, y, c('ffd85a') if k < 10 else c('8a6a2a'))
    faller(img, pos, v, CX, 178, 60)
    trips = ts / (2 * T_HALF)
    ctx.text(ctx.TX['s4a'], 40, GOLD, 2)
    ctx.text(ctx.tx('s4b', m=int(round(RT - 60))), 84, WHITE)
    ctx.text(ctx.tx('s4f', n=f'{trips:.1f}'), 104, LIME)
    ctx.text(ctx.TX['s4c'], 376)
    ctx.text(ctx.TX['s4d'], 396, CYAN)
    if u > 2.0: ctx.text(ctx.TX['s4e'], 416, (150, 150, 190))

SCENES = [(4, 10, s1), (10, 16, s2), (16, 22, s3), (22, 29, s4)]
SFX = [(4.5, 'whoosh', 1.0), (10.0, 'zap', 0.9), (10.5, 'beep', 0.6), (11.0, 'beep', 0.6), (11.5, 'ding', 0.6), (16.0, 'whoosh', 0.8), (21.0, 'ding', 0.8), (22.0, 'rise', 0.8)]

SRC_EN = ['Klotz, A. R. (2015), "The gravity tunnel in a non-uniform Earth", American Journal of Physics 83, 231: 38 min 11 s',
          'Dziewonski & Anderson (1981), Preliminary Reference Earth Model (PREM) density profile, integrated here',
          'Uniform-density textbook answer: pi*sqrt(R/g) = 42 min (peak ~8 km/s); PREM peak speed computed here: 9.9 km/s; ISS ~7.66 km/s (NASA: about 17,500 mph)']
SRC_KO = ['Klotz (2015), American Journal of Physics 83, 231 "불균일한 지구의 중력 터널": 38분 11초',
          'Dziewonski & Anderson (1981) 지구 표준 모델(PREM) 밀도 분포로 직접 계산',
          '밀도가 고른 지구 교과서 답: π√(R/g) = 42분, 국제우주정거장 초속 7.66km(NASA)']
META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'title': f'What if you fell through Earth? {TMIN} minutes to the other side', 'series': 'What If', 'ep': 4,
        'hook': f'Jump into a tunnel through Earth and you would reach the other side in about {TMIN} minutes, hitting about {fmt(round(V_MAX_KMH * MPH, -2))} mph at the center.',
        'body': [f'Gravity speeds you up until the center, then slows you down. Real Earth: about {TMIN} min. A uniform Earth would take {TUNI} min.',
                 f'Top speed at the center: about {fmt(V_MAX_KMH * MPH)} mph, faster than the ISS.',
                 'You stop right at the far surface, then fall back. Without air you would swing back and forth forever.',
                 'Thought experiment: pole-to-pole tunnel, no air, no heat. Simplified visuals; all art and music are made with code.'],
        'next': 'What If #5: What if you jumped on other planets?', 'bonus': 'Every straight tunnel between two points on Earth takes the same ~42 minutes in a uniform Earth.',
        'question': 'Would you take the trip?', 'extra_tags': ['gravity tunnel', 'hole through earth', 'physics'], 'sources': SRC_EN},
 'ko': {'channel': 'whatif_ko', 'title': f'지구 관통 터널에 떨어지면? {TMIN}분 뒤 반대편', 'series': '만약에', 'ep': 4,
        'hook': f'지구를 관통하는 터널에 뛰어들면 약 {TMIN}분 만에 반대편에 도착해요. 한가운데서는 시속 약 {fmt(V_MAX_KMH)}km!',
        'body': [f'중력이 중심까지는 빨라지게, 지나면 느려지게 해요. 실제 지구는 약 {TMIN}분, 밀도가 고른 지구라면 {TUNI}분.',
                 f'최고 속도는 지구 중심에서 시속 약 {fmt(V_MAX_KMH)}km, 우주정거장보다 빨라요.',
                 '반대편 지표면에서 딱 멈췄다가 다시 떨어지고, 공기가 없으면 영원히 왔다 갔다 해요.',
                 '북극-남극 터널, 공기·열은 무시한 사고실험입니다. 그림과 음악은 모두 코드로 만들었습니다.'],
        'next': '만약에 #5 다른 행성에서 점프하면?', 'bonus': '밀도가 고른 지구라면 어떤 두 지점을 잇는 직선 터널이든 똑같이 약 42분이 걸려요.',
        'question': '이 여행, 타 보실래요?', 'extra_tags': ['지구관통', '중력터널'], 'sources': SRC_KO},
}
