"""만약에 #11 — 우주 엘리베이터를 타면? / What if we built a space elevator?"""
import math, numpy as np
from whatif_core import *
from kit1016 import *

N = 11
GM = 3.986004418e14                 # 지구 중력 상수 m^3/s^2
R_E = 6371.0                        # 지구 평균 반지름 km (적도 6378.137)
R_EQ = 6378.137
OMEGA = 2 * math.pi / 86164.0905    # 항성일 기준 자전 각속도 rad/s
GEO_KM = 35786                      # 정지궤도 고도 km
V_CLIMB = 200                       # 엘리베이터 속도 km/h (가정)
ISS_KM = 400
RIDE_H = GEO_KM / V_CLIMB           # 178.9 h
RIDE_D = RIDE_H / 24                # 7.46 일
def w_frac(h_km):
    """적도 엘리베이터 안에서 느끼는 몸무게 비율(중력 - 원심력, 지표 대비)."""
    r = (R_EQ + h_km) * 1000; r0 = R_EQ * 1000
    return (GM / r ** 2 - OMEGA ** 2 * r) / (GM / r0 ** 2 - OMEGA ** 2 * r0)
W_ISS = w_frac(ISS_KM)
V_ISS = math.sqrt(GM / ((R_EQ + ISS_KM) * 1000)) * 3.6            # 궤도 속도 km/h
V_CAB = OMEGA * (R_EQ + ISS_KM) * 3.6 * 1000 / 1000              # 엘리베이터가 400km에서 도는 속도 km/h
V_CAB = OMEGA * (R_EQ + ISS_KM) * 1000 * 3.6
R_GEO_CHECK = (GM / OMEGA ** 2) ** (1 / 3) / 1000 - R_EQ          # 정지궤도 고도 확인
FACTS = {'geo_km': GEO_KM, 'geo_mi': GEO_KM * MPH, 'ride_hours': RIDE_H, 'ride_days': RIDE_D, 'weight_at_iss_height': W_ISS,
         'iss_orbit_kmh': V_ISS, 'cabin_kmh_at_400km': V_CAB, 'geo_alt_from_kepler_km': R_GEO_CHECK,
         'plane_10km_min': 10 / V_CLIMB * 60, 'space_100km_min': 100 / V_CLIMB * 60, 'iss_400km_h': ISS_KM / V_CLIMB, 'climb_mph': V_CLIMB * MPH}
CHECKS = [f'GEO altitude from (GM/omega^2)^(1/3) - 6378 km = {R_GEO_CHECK:.0f} km (standard 35,786 km)',
          f'35,786 km / 200 km/h = {RIDE_H:.1f} h = {RIDE_D:.2f} days; 200 km/h = {V_CLIMB * MPH:.0f} mph',
          f'10 km at 200 km/h = {10 / V_CLIMB * 60:.0f} min; 100 km = {100 / V_CLIMB * 60:.0f} min; 400 km = {ISS_KM / V_CLIMB:.0f} h',
          f'Apparent weight at 400 km on an equatorial elevator = (GM/r^2 - w^2 r)/(g0 - w^2 R) = {W_ISS:.3f}',
          f'ISS orbital speed sqrt(GM/r) at 400 km = {V_ISS:,.0f} km/h ({V_ISS * MPH:,.0f} mph); elevator cabin there moves only {V_CAB:,.0f} km/h ({V_CAB * MPH:,.0f} mph)',
          'At GEO the apparent weight is 0 because gravity equals the centripetal need of a 1-sidereal-day circle', 'NASA quotes ~17,500 mph for the ISS (orbit ~400-420 km); sqrt(GM/r) at 400 km gives ~17,150 mph']

TX = {
 'en': dict(h1='Take an elevator', h2='to space?', b1='GEO station: 22,236 miles up', b2='a week-long ride at 124 mph', next='Black hole Sun?',
            s1a='Going up!', m0='Lifting off', m1='Plane height: 3 min', m2='Space begins: 30 min', m3='ISS height: 2 hours',
            s2a='Still heavy', s2w='{w}% of your weight', s2c='The ISS floats because', s2d='it flies ~17,500 mph.', s2e='You only go 1,100 mph.', s2i='ISS',
            s3a='The long ride', s3d='Day {d}', s3c='Nonstop at 124 mph', s3g='GEO', s3w='{w}%',
            s4a='You float!', s4c='Up here your orbit matches', s4d="Earth's spin: weight 0%", s4e='The catch: it needs a cable', s4f='stronger than any made yet', s4h='~62,000 mi cable'),
 'ko': dict(h1='우주 엘리베이터', h2='타고 오르면?', b1='정지궤도 35,786km', b2='시속 200km로 약 7.5일', next='태양이 블랙홀?',
            s1a='출발!', m0='출발', m1='비행기 높이: 3분', m2='우주 시작: 30분', m3='ISS 높이: 2시간',
            s2a='아직 무거워요', s2w='몸무게 {w}%', s2c='ISS는 초속 7.7km로', s2d='날아서 둥둥 떠요.', s2e='나는 시속 약 1,780km뿐.', s2i='ISS',
            s3a='긴 여행', s3d='{d}일째', s3c='쉬지 않고 시속 200km', s3g='정지궤도', s3w='{w}%',
            s4a='둥둥 떠요!', s4c='여기선 공전 속도가', s4d='자전과 같아서 몸무게 0%', s4e='함정: 지금 어떤 재료보다', s4f='강한 줄이 필요해요', s4h='줄 길이 약 10만km'),
}

def _alt_txt(ctx, km):
    return f'{fmt(km * MPH)} mi' if ctx.L == 'en' else f'{fmt(km)} km'

# ---------- 공용 그림 ----------
def _pod(img, x, y, glow_on=True, s=1):
    if glow_on: glow(img, x, y, 9 * s, c('ffd85a'), 0.35, 3)
    rect(img, x - 4 * s, y - 5 * s, x + 5 * s, y + 5 * s, c('e8ecf4')); rect(img, x + 2 * s, y - 5 * s, x + 5 * s, y + 5 * s, c('a8b0c0'))
    rect(img, x - 4 * s, y - 6 * s, x + 5 * s, y - 5 * s, c('ff5a5a')); rect(img, x - 4 * s, y + 5 * s, x + 5 * s, y + 6 * s, c('ff5a5a'))
    rect(img, x - 2 * s, y - 2 * s, x + 2 * s, y + 1 * s, c('4ab0ff')); put(img, x - 2 * s, y - 2 * s, c('c8f0ff'))

def _cable(img, x, y0, y1, ph=0.0):
    for y in range(int(min(y0, y1)), int(max(y0, y1))):
        put(img, x, y, c('d8dce8') if (y + int(ph)) % 6 else c('ffffff')); put(img, x + 1, y, c('6a7080'))

def hook_art(ctx):
    img, th = ctx.img, ctx.th
    space_bg(img, th, 1.0)
    gx, gy, R = W / 2, 214, 36
    for k in range(0, 360, 4):
        a = math.radians(k + th * 20)
        if math.sin(a) < 0: put(img, gx + 70 * math.cos(a), gy + 14 * math.sin(a), c('2a3a6a'))
    globe(img, gx, gy, R * (1 + 0.025 * ctx.kp), 70 + th * 20, t=th)
    for k in range(0, 360, 4):
        a = math.radians(k + th * 20)
        if math.sin(a) >= 0: put(img, gx + 70 * math.cos(a), gy + 14 * math.sin(a), c('4a6aaa'))
    _cable(img, gx, 92, gy - R + 1, th * 30)
    rect(img, gx - 6, 88, gx + 8, 94, c('9aa2b4')); rect(img, gx - 6, 92, gx + 8, 94, c('5a6274'))
    for k in range(2):
        p = ((th * 0.25 + k / 2) % 1.0)
        y = gy - R - 6 - p * (gy - R - 104)
        _pod(img, gx, y, True, 1)

# 다음 편 맛보기: 블랙홀 태양
def _bh(img, cx, cy, Rs, t):
    r = np.random.default_rng(12)
    for i in range(220):
        a, d = r.random() * 6.283, Rs * (1.05 + r.random() * 3.5)
        d2 = d + Rs * Rs * 1.6 / d
        aa = a + t * 0.25 * (Rs / d) ** 1.5
        x, y = cx + d2 * math.cos(aa), cy + d2 * math.sin(aa)
        put(img, x, y, c('ffffff') if r.random() > 0.6 else c('8a8ad8'))
    circ(img, cx, cy, Rs * 1.5, c('ffe8b0')); circ(img, cx, cy, Rs * 1.5 + 1, c('ff9a40')); circ(img, cx, cy, Rs * 1.5 + 2, c('7a3010'))
    fill_circle(img, cx, cy, Rs * 1.45, c('000000'))

def cta_art(ctx):
    img = ctx.img
    space_bg(img, ctx.th, 0.6)
    _bh(img, W / 2, 190, 22 * (1 + 0.04 * ctx.kp), ctx.th + 10)

# ---------- 1: 출발(고도 사다리) ----------
def _L(alt): return math.log10(1 + alt)
def s1(ctx):
    img, u = ctx.img, ctx.u
    p = max(0.0, min(1.0, (u - 0.2) / 5.4))
    alt = 401 ** p - 1
    S = 70.0; py = 176
    def wy(a): return py + (_L(alt) - _L(a)) * S
    sky = [c('4a8ae8'), c('3a6ad0'), c('2a4aa8'), c('1a2a70'), c('0c1438'), c('04030e')]
    for y in range(H):
        a_here = max(0, 10 ** (_L(alt) + (py - y) / S) - 1)
        k = min(5, int(_L(a_here) / _L(400) * 5.6))
        img[y] = sky[k]
    if alt > 40: stars(img, ctx.t, 70, 5, bright=min(1, (alt - 40) / 60))
    gy = wy(0)
    if gy < H:
        rect(img, 0, gy, W, H, OCEAN[2])
        for x in range(0, W, 3): put(img, x + (int(ctx.t * 6) % 3), gy + 3, OCEAN[4])
        rect(img, 60, gy - 6, 122, gy + 2, c('8a92a4')); rect(img, 60, gy - 1, 122, gy + 2, c('5a6274'))
        for k in range(64, 120, 8): rect(img, k, gy + 2, k + 3, gy + 14, c('4a5264'))
    cr = np.random.default_rng(3)
    for i in range(7):
        ca = 1.5 + cr.random() * 4; cx0 = cr.random() * W
        cyy = wy(ca)
        if -10 < cyy < H + 10:
            for k in range(5):
                fill_circle(img, (cx0 + k * 7 + ctx.t * 4) % (W + 40) - 20, cyy - (3 if k in (1, 2) else 0), 5 if k in (1, 2) else 4, c('ffffff') if k % 2 else c('dce8f8'))
    ply = wy(10)
    if -10 < ply < H + 10:
        pxp = (ctx.t * 60) % (W + 60) - 30
        rect(img, pxp - 10, ply - 1, pxp + 10, ply + 2, c('e8ecf4')); rect(img, pxp - 2, ply - 5, pxp + 2, ply + 6, c('c0c8d8'))
        rect(img, pxp + 8, ply - 4, pxp + 10, ply, c('ff5a5a'))
    ky = wy(100)
    if -2 < ky < H + 2:
        line(img, 0, ky, W, ky, c('7fe8ff'), dash=3, ph=int(ctx.t * 8))
        if 60 < ky < 236: label(ctx, 'SPACE' if ctx.L == 'en' else '우주', 4, ky - 6, CYAN, align='l')
    iy = wy(400)
    if -20 < iy < H + 20:
        ix = (ctx.t * 140) % (W + 80) - 40
        rect(img, ix - 14, iy - 1, ix + 14, iy + 1, c('c0c8d8'))
        for k in (-12, -8, 8, 12): rect(img, ix + k - 2, iy - 6, ix + k + 2, iy + 6, c('3a5aa8'))
        rect(img, ix - 3, iy - 3, ix + 3, iy + 3, c('e8ecf4'))
        if 78 < iy < 236 and 16 < ix < W - 16: label(ctx, 'ISS', ix, iy - 11, CYAN)
    _cable(img, W / 2, 0, max(0, min(H, gy - 6)) if gy < H else H, ctx.t * 60)
    _pod(img, W / 2, py, True, 2)
    for k in range(4):
        sy = (ctx.t * 220 + k * 70) % H
        line(img, W / 2 - 22, sy, W / 2 - 22, sy + 10, c('ffffff') * 0.7); line(img, W / 2 + 24, (sy + 35) % H, W / 2 + 24, (sy + 35) % H + 10, c('ffffff') * 0.7)
    ctx.text(ctx.TX['s1a'], pop_y(u, 36), GOLD, 2)
    ctx.text(_alt_txt(ctx, alt), 364, WHITE, 2)
    m = 'm0' if alt < 10 else ('m1' if alt < 100 else ('m2' if alt < 399 else 'm3'))
    ctx.text(ctx.TX[m], 404, CYAN if m != 'm0' else (170, 175, 215))

# ---------- 2: 아직 무거워요 ----------
def _scale_person(img, x, y, frac, t):
    rect(img, x - 9, y, x + 10, y + 4, c('d8dce8')); rect(img, x - 9, y + 3, x + 10, y + 4, c('8a92a4'))
    rect(img, x - 4, y + 1, x + 5, y + 3, c('1a2a1a')); rect(img, x - 3, y + 1, x - 3 + int(8 * frac), y + 3, c('b8ff3c'))
    draw_person(img, x - 1, y, c('3a7ae0'), 0, 0, 1.0, 3)

def s2(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t, 0.5)
    globe(img, W / 2, 660, 368, 80 + ctx.t * 4, t=ctx.t)
    cx = 54
    _cable(img, cx, 0, 282, ctx.t * 10)
    bx0, by0, bx1, by1 = cx - 26, 120, cx + 28, 196
    rect(img, bx0 - 2, by0 - 2, bx1 + 2, by1 + 2, c('ff5a5a')); rect(img, bx0, by0, bx1, by1, c('1a2040'))
    rect(img, bx0, by0, bx1, by0 + 3, c('e8ecf4')); rect(img, bx0, by1 - 3, bx1, by1, c('e8ecf4'))
    rect(img, bx0 + 3, by0 + 8, bx0 + 7, by1 - 10, c('2a4a8a'))
    w = W_ISS * min(1, eob((u - 0.3) / 1.0)) + (1 - min(1, eob((u - 0.3) / 1.0)))
    _scale_person(img, cx + 2, by1 - 7, w, ctx.t)
    for k in range(3):
        a = (ctx.t * 0.9 + k / 3) % 1
        ix = -30 + a * (W + 60); iy = 92 + 34 * math.sin(a * 2.2)
        if k == 0:
            rect(img, ix - 12, iy - 1, ix + 12, iy + 1, c('c0c8d8'))
            for kk in (-11, -7, 7, 11): rect(img, ix + kk - 2, iy - 5, ix + kk + 2, iy + 5, c('3a5aa8'))
            rect(img, ix - 3, iy - 3, ix + 3, iy + 3, c('e8ecf4'))
            for j in range(1, 20): put(img, ix - 14 - j, iy - 34 * 2.2 / (W + 60) * j * math.cos(a * 2.2) * 0, c('7fe8ff') if j < 8 else c('2a5a8a'))
            if 10 < ix < W - 10: label(ctx, ctx.TX['s2i'], ix, iy - 12, CYAN)
    ctx.text(ctx.TX['s2a'], pop_y(u, 36), GOLD, 2)
    ctx.text(ctx.tx('s2w', w=f'{w * 100:.0f}'), 300, (184, 255, 60), 1)
    if u > 1.2:
        ctx.text(ctx.TX['s2c'], 370, (170, 175, 215)); ctx.text(ctx.TX['s2d'], 386, CYAN)
    if u > 2.4: ctx.text(ctx.TX['s2e'], 410, GOLD)

# ---------- 3: 긴 여행 ----------
def s3(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t, 0.4)
    gx, gy, R = W / 2, 217, 24
    top = gy - R; geo_y = top - GEO_KM / R_E * R
    globe(img, gx, gy, R, 90 + ctx.t * 30, t=ctx.t)
    for k in range(0, 40001, 5000):
        ty = top - k * MPH ** -1 / R_E * R * (1 if ctx.L == 'ko' else 1) if False else top - (k / MPH if ctx.L == 'en' else k) / R_E * R
        if ty < geo_y - 2: break
        line(img, 14, ty, 20 if k % 10000 == 0 else 18, ty, c('6a70a0'))
        if k % 10000 == 0 and k > 0: label(ctx, f'{k // 1000}k', 22, ty, (120, 125, 170), align='l')
    line(img, 14, top, 14, geo_y, c('3a4070'))
    _cable(img, gx, 4, top, ctx.t * 20)
    line(img, 30, geo_y, W - 8, geo_y, c('ffd85a'), dash=2)
    for sx in (44, 140):
        rect(img, sx - 1, geo_y - 1, sx + 2, geo_y + 2, c('e8ecf4'))
        rect(img, sx - 5, geo_y, sx - 1, geo_y + 1, c('3a5aa8')); rect(img, sx + 2, geo_y, sx + 6, geo_y + 1, c('3a5aa8'))
        if int(ctx.t * 2 + sx) % 2: put(img, sx, geo_y - 2, c('ff5a5a'))
    p = max(0.0, min(1.0, (u - 0.3) / 5.2))
    alt = GEO_KM * p
    y = top - alt / R_E * R
    _pod(img, gx, y, True, 1)
    for k in range(1, 6): put(img, gx + 3, y + 6 + k * 2, c('ffd85a') * (1 - k / 6))
    wf = max(0.0, w_frac(alt))
    if y - geo_y > 16: label(ctx, ctx.TX['s3g'], gx + 30, geo_y + 8, (255, 216, 90), align='l')
    label(ctx, ctx.tx('s3w', w=f'{wf * 100:.0f}'), gx - 9, y, (184, 255, 60), align='r')
    label(ctx, _alt_txt(ctx, alt), gx + 9, y + 1, WHITE, align='l')
    ctx.text(ctx.TX['s3a'], pop_y(u, 36), GOLD, 2)
    ctx.text(ctx.tx('s3d', d=f'{RIDE_D * p:.1f}'), 364, WHITE, 2)
    ctx.text(ctx.TX['s3c'], 404, (170, 175, 215))

# ---------- 4: 꼭대기 — 둥둥 ----------
def s4(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t, 0.3)
    x0, y0, x1, y1 = 26, 96, 154, 236
    _cable(img, W / 2, 0, y0, ctx.t * 4); _cable(img, W / 2, y1, H, ctx.t * 4)
    rect(img, x0 - 3, y0 - 3, x1 + 3, y1 + 3, c('ff5a5a')); rect(img, x0, y0, x1, y1, c('141a34'))
    rect(img, x0, y0, x1, y0 + 4, c('e8ecf4')); rect(img, x0, y1 - 4, x1, y1, c('e8ecf4'))
    for k in range(x0 + 6, x1 - 4, 10): rect(img, k, y0 + 8, k + 6, y0 + 10, c('2a3460'))
    rect(img, x0 + 4, y0 + 14, x0 + 6, y1 - 12, c('3a4a8a')); rect(img, x1 - 6, y0 + 14, x1 - 4, y1 - 12, c('3a4a8a'))
    if int(ctx.t * 2) % 2: put(img, x1 - 10, y0 + 18, c('b8ff3c'))
    put(img, x1 - 14, y0 + 18, c('ff5a5a'))
    wx, wy_, wr = 90, 196, 26
    fill_circle(img, wx, wy_, wr + 3, c('8a92a4'))
    tmp = np.zeros_like(img); space_bg(tmp, ctx.t, 0.2); globe(tmp, wx, wy_ + 8, 13, 100 + ctx.t * 10, t=ctx.t)
    m = (XX + 0.5 - wx) ** 2 + (YY + 0.5 - wy_) ** 2 <= wr * wr
    img[m] = tmp[m]
    circ(img, wx, wy_, wr + 1, c('c8ccd8'))
    rot = ctx.t * 0.8; fy = 136 + 6 * math.sin(ctx.t * 1.6)
    draw_person(img, 88 + 10 * math.sin(ctx.t * 0.7), fy + 8, c('3a7ae0'), ctx.t * 0.3, rot, 1.0, 4)
    for k, (ox, oy, col) in enumerate([(50, 120, c('7fe8ff')), (132, 150, c('ffd85a')), (60, 170, c('ff8a60'))]):
        xx = ox + 5 * math.sin(ctx.t * (0.9 + k * 0.3) + k); yy = oy + 4 * math.cos(ctx.t * (0.7 + k * 0.2) + k)
        rect(img, xx, yy, xx + 3, yy + 3, col); put(img, xx, yy, c('ffffff'))
    ctx.text(ctx.TX['s4a'], pop_y(u, 36), GOLD, 2)
    if u < 3.6:
        if u > 0.8: ctx.text(ctx.TX['s4c'], 372, (170, 175, 215)); ctx.text(ctx.TX['s4d'], 390, (184, 255, 60))
    else:
        ctx.text(ctx.TX['s4e'], 372, RED); ctx.text(ctx.TX['s4f'], 390, RED)
        ctx.text(ctx.TX['s4h'], 414, (150, 150, 190))

SCENES = [(4, 10, s1), (10, 16, s2), (16, 22, s3), (22, 29, s4)]
_p10 = _L(10) / _L(400); _p100 = _L(100) / _L(400)
SFX = [(4.0, 'rise', 1.0), (4.0, 'whoosh', 0.6), (4.2 + 5.4 * _p10, 'beep', 0.9), (4.2 + 5.4 * _p100, 'ding', 0.9), (9.6, 'ding', 0.9),
       (10.0, 'whoosh', 0.7), (12.0, 'tick', 1.0), (16.0, 'rise', 0.8), (21.5, 'ding', 1.0), (22.0, 'zap', 0.6), (25.6, 'boom', 0.5)]

SRC_EN = ['Geostationary orbit altitude: 35,786 km (22,236 miles), from Kepler’s third law with one sidereal day', 'NASA: the ISS orbits about 400-420 km up at about 17,500 mph (28,000 km/h)',
          'Apparent weight on an equatorial tether = gravity minus centrifugal term (GM/r² − ω²r), computed in code', 'Space elevator studies (e.g., ISEC, LiftPort): ~100,000 km (62,000 mi) tether; no material available today is strong and light enough']
SRC_KO = ['정지궤도 고도 35,786km — 항성일과 케플러 제3법칙으로 계산', 'NASA: ISS 고도 약 400~420km, 시속 약 28,000km(초속 약 7.7km)', '적도 엘리베이터 안 몸무게 = 중력 − 원심력(GM/r² − ω²r), 코드로 계산',
          '우주 엘리베이터 연구(ISEC 등): 줄 길이 약 10만km, 지금 있는 재료로는 강도가 모자람']
META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'title': 'What if you rode a space elevator? 7.5 days up', 'series': 'What If', 'ep': 11,
        'hook': 'A space elevator’s geostationary station is 22,236 miles up. At 124 mph, the ride takes about 7.5 days.',
        'body': ['You pass airplane height in 3 minutes and reach space in 30 minutes.', 'At the ISS height you still weigh about 88%. The ISS floats only because it flies about 17,500 mph.',
                 'At geostationary height your orbit matches Earth’s spin, so you float. The catch: no cable strong enough exists yet.', 'Simplified visuals for education. All art and music are made with code.'],
        'next': 'What If #12: What if the Sun became a black hole?', 'bonus': 'The cable would have to be about 62,000 miles long with a counterweight at the end.', 'question': 'Would you take the 7-day ride?',
        'extra_tags': ['space elevator', 'geostationary orbit', 'carbon nanotubes'], 'sources': SRC_EN},
 'ko': {'channel': 'whatif_ko', 'title': '우주 엘리베이터를 타면? 정지궤도까지 7.5일', 'series': '만약에', 'ep': 11,
        'hook': '우주 엘리베이터 정지궤도 정거장은 35,786km 위. 시속 200km로 가면 약 7.5일 걸려요.',
        'body': ['3분이면 비행기 높이, 30분이면 우주에 닿아요.', 'ISS 높이에서도 몸무게는 약 88%. ISS가 뜨는 건 초속 7.7km로 날기 때문이에요.',
                 '정지궤도에선 공전 속도가 자전과 같아서 둥둥 떠요. 함정: 그만큼 강한 줄은 아직 없어요.', '이해를 돕기 위해 단순화한 그림입니다. 그림과 음악은 모두 코드로 만들었습니다.'],
        'next': '만약에 #12 태양이 블랙홀로 바뀌면?', 'bonus': '줄 길이는 끝에 평형추를 단 약 10만km가 필요해요.', 'question': '7일 걸려도 타 볼래요?',
        'extra_tags': ['우주엘리베이터', '정지궤도'], 'sources': SRC_KO},
}
