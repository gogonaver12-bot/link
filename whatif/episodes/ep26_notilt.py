"""만약에 #26 — 지구 자전축이 똑바로 서면? / What if Earth had no tilt?"""
import math, numpy as np
from whatif_core import *
from kit2430 import *

N = 26
TILT = 23.44
CITY = {'en': ('New York', 40.71), 'ko': ('서울', 37.57)}
def noon_alt(lat, dec): return 90 - lat + dec
def day_len(lat, dec):
    x = -math.tan(math.radians(lat)) * math.tan(math.radians(dec))
    return 2 * math.degrees(math.acos(max(-1, min(1, x)))) / 15
ECC = 0.0167
SUN_VAR = ((1 + ECC) / (1 - ECC)) ** 2 - 1          # 근일점/원일점 햇빛 차 약 6.9%
FACTS = {'tilt_deg': TILT, 'sun_var_from_orbit': SUN_VAR}
CHECKS = []
for L, (nm, lat) in CITY.items():
    FACTS[f'{nm}_noon_summer'] = noon_alt(lat, TILT); FACTS[f'{nm}_noon_winter'] = noon_alt(lat, -TILT); FACTS[f'{nm}_noon_notilt'] = noon_alt(lat, 0)
    FACTS[f'{nm}_day_summer_h'] = day_len(lat, TILT); FACTS[f'{nm}_day_winter_h'] = day_len(lat, -TILT)
    CHECKS.append(f'{nm} lat {lat}: noon Sun 90-{lat}+-23.44 = {noon_alt(lat, -TILT):.1f} to {noon_alt(lat, TILT):.1f} deg; no tilt {noon_alt(lat, 0):.1f} deg')
    CHECKS.append(f'{nm} day length 2*acos(-tan(lat)tan(dec))/15 = {day_len(lat, -TILT):.2f} h to {day_len(lat, TILT):.2f} h (geometric, refraction adds ~0.1-0.2 h); dec 0 -> 12.00 h')
CHECKS.append(f'Orbit eccentricity 0.0167 -> sunlight ((1.0167/0.9833)^2 - 1) = {SUN_VAR * 100:.1f}% more in January than July')

NY = CITY['en'][1]; SE = CITY['ko'][1]
TX = {
 'en': dict(h1='What if Earth', h2='had no tilt?', b1='No summer, no winter', b2='The same season all year', next='Drive on Mars?',
            s1a='23.4° → 0°', s1b='Tilt gives us seasons today', s1c='At 0°, Sun sits over the equator',
            s2a='Noon Sun {d}°', s2b=f'Now: {noon_alt(NY, -TILT):.0f}° (Dec) to {noon_alt(NY, TILT):.0f}° (Jun)', s2c=f'No tilt: {noon_alt(NY, 0):.0f}° every single day', s2m='{m}', city='New York',
            s3a='{h} h daylight', s3b='Every day, almost everywhere:', s3c='about 12 h day, 12 h night', s3m='{m}',
            s4a='Endless sunset', s4b='At the poles the Sun would just', s4c='circle the horizon all year'),
 'ko': dict(h1='지구 자전축이', h2='똑바로 서면?', b1='여름도 겨울도 없이', b2='1년 내내 같은 계절', next='화성 원격 운전?',
            s1a='23.4° → 0°', s1b='지금 계절은 기울기 때문', s1c='0°면 태양이 늘 적도 위에',
            s2a='한낮 해 {d}°', s2b=f'지금: 겨울 {noon_alt(SE, -TILT):.0f}° ~ 여름 {noon_alt(SE, TILT):.0f}°', s2c=f'0°면 1년 내내 {noon_alt(SE, 0):.0f}°', s2m='{m}', city='서울',
            s3a='낮 {h}시간', s3b='극지방 빼고 어디서나, 날마다', s3c='낮 약 12시간, 밤 약 12시간', s3m='{m}',
            s4a='끝없는 해넘이', s4b='극지방에선 해가 1년 내내', s4c='지평선을 따라 빙빙 돌아요'),
}
MON_EN = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
MON_KO = [f'{i}월' for i in range(1, 13)]

def tilted_globe(img, cx, cy, R, rot, tilt_deg, t, sun_x=None):
    globe(img, cx, cy, R, rot, t=t)
    a = math.radians(tilt_deg)
    for s in (-1, 1):
        for k in range(int(R * 0.98), int(R * 1.32)):
            col = c('ff5a5a') if k < R * 1.25 else c('ffd0d0')
            put(img, cx + s * k * math.sin(a), cy - s * k * math.cos(a), col)
            put(img, cx + s * k * math.sin(a) + 1, cy - s * k * math.cos(a), col)
    # 적도선(기울기와 함께)
    for k in range(-int(R), int(R) + 1, 2):
        x = cx + k * math.cos(a); y = cy + k * math.sin(a) + 0
        if (k + int(t * 8)) % 4 == 0: continue
        put(img, x, y, c('ffd85a'))

def hook_art(ctx):
    img, th = ctx.img, ctx.th
    space_bg(img, th, 0.0); stars(img, th, 40, seed=2)
    sun(img, 18, 196, 22, th)
    tilt = TILT * (0.5 + 0.5 * math.cos(th * math.pi / 2))   # 4초 주기로 서고 기움(이음새 맞춤)
    tilted_globe(img, 116, 196, 46 * (1 + 0.02 * ctx.kp), 20 + th * 30, tilt, th)
    ctx.text(f'{tilt:4.1f}°', 196, RED, center=False, x=150)

def cta_art(ctx):
    img, th = ctx.img, ctx.th
    stars(img, th, 50, seed=8)
    mars_ground(img, th, 236, scroll=th * 12)
    disc(img, 140, 150, 20, MARSR)
    rover(img, 80, 262, 1, th)

def s1(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t, 0.5)
    g = ease((u - 0.6) / 2.4)
    tilt = TILT * (1 - g)
    sun(img, 14, 190, 18, ctx.t)
    tilted_globe(img, 108, 190, 54 * (1 + 0.02 * ctx.kp), 20 + ctx.t * 30, tilt, ctx.t)
    # 태양 쪽 직사 광선이 닿는 위도 표시
    ctx.text(ctx.TX['s1a'], 40, GOLD, 2)
    ctx.text(f'{tilt:4.1f}°', 92, RED)
    ctx.text(ctx.TX['s1b'], 384);
    if u > 3.0: ctx.text(ctx.TX['s1c'], 404, CYAN)

def day_sky(img, t, top=232, warm=0.0):
    vgrad(img, smooth_cols([mix(c('2a5ab8'), c('3a2a60'), warm), mix(c('5a8ad8'), c('c86a40'), warm), mix(c('a8d0f0'), c('ffb060'), warm)], 14), 0, top)

WCLOUD = ramp('9ab4d8', 'c8daf0', 'e8f0fa', 'ffffff')
def s2(ctx):
    img, u = ctx.img, ctx.u
    L = ctx.L; lat = CITY[L][1]
    day_sky(img, ctx.t)
    for k, (y, w, sp) in enumerate(((150, 44, 9), (196, 34, 14), (118, 30, 6))):
        x = (k * 70 + ctx.t * sp) % (W + 80) - 40
        cloud(img, x, y, w, ctx.t, WCLOUD, seed=10 + k)
    for k in range(3):   # 새
        bx = (ctx.t * 18 + k * 23) % (W + 20) - 10; by = 120 + k * 9 + 2 * math.sin(ctx.t * 3 + k)
        fl = int(ctx.t * 6 + k) % 2
        put(img, bx, by, OUT); put(img, bx - 1, by - fl, OUT); put(img, bx + 1, by - fl, OUT); put(img, bx - 2, by - 1 + fl, OUT); put(img, bx + 2, by - 1 + fl, OUT)
    # 땅·사람
    rect(img, 0, 232, W, H, c('3a6a2a')); rect(img, 0, 232, W, 234, c('6a9a3a'))
    r = np.random.default_rng(2)
    for k in range(50):
        x, y = r.random() * W, 236 + r.random() * 80
        put(img, x, y, c('2a5a20')); put(img, x + 1, y, c('5a8a30'))
    cx, cy, Rr = 90, 232, 92
    # 각도기 호(점선)
    for k in range(0, 181, 3):
        a = math.radians(k); put(img, cx - Rr * math.cos(a), cy - Rr * math.sin(a), c('ffffff') if k % 15 == 0 else c('d8ecff'))
    # 계절에 따라 오르내리는 한낮 해 → 0°면 고정
    lock = ease((u - 3.6) / 0.8)
    month = (ctx.t - 10) * 2.0                       # 1초에 2달
    dec = TILT * math.sin(2 * math.pi * (month - 2.7) / 12) * (1 - lock)
    alt = noon_alt(lat, dec)
    a = math.radians(alt)
    sx, sy = cx - Rr * math.cos(a), cy - Rr * math.sin(a)
    line(img, cx, cy, sx, sy, c('fff0a0'))
    sun(img, sx, sy, 9, ctx.t)
    # 고도 범위 눈금
    for d in (-TILT, TILT):
        aa = math.radians(noon_alt(lat, d))
        for k in range(6): put(img, cx - (Rr + 3 + k) * math.cos(aa), cy - (Rr + 3 + k) * math.sin(aa), c('ff5a5a'))
    # 사람 + 그림자(해 반대쪽)
    draw_person(img, cx - 1, cy, c('e04040'), 0, 0, 1.0)
    shl = int(18 / max(0.25, math.tan(a)))
    rect(img, cx + 2, cy, cx + 2 + min(80, shl), cy + 2, c('24461c'))
    ctx.text(ctx.tx('s2a', d=f'{alt:.0f}'), 40, GOLD, 2)
    mname = (MON_EN if L == 'en' else MON_KO)[int(month) % 12] if lock < 0.5 else ('every day' if L == 'en' else '날마다')
    ctx.text(f"{ctx.TX['city']} · {mname}", 92, CYAN)
    ctx.text(ctx.TX['s2b'], 384)
    if u > 3.6: ctx.text(ctx.TX['s2c'], 404, GOLD)

def s3(ctx):
    img, u = ctx.img, ctx.u
    vgrad(img, smooth_cols([c('0a0c24'), c('141838'), c('1c2246')], 10), 0, H)
    stars(img, ctx.t, 40, seed=4)
    L = ctx.L; lat = CITY[L][1]
    lock = ease((u - 3.0) / 0.8)
    month = (ctx.t - 16) * 2.0
    dec = TILT * math.sin(2 * math.pi * (month - 2.7) / 12) * (1 - lock)
    hrs = day_len(lat, dec)
    cx, cy, R = 90, 170, 56
    # 24시간 원판: 낮(노랑) / 밤(남색)
    X = XX + 0.5 - cx; Y = YY + 0.5 - cy
    rr = np.hypot(X, Y); ang = (np.degrees(np.arctan2(X, -Y)) + 360) % 360   # 0 = 위(정오)
    m = rr <= R
    dayw = hrs / 24 * 360
    dmask = m & ((ang <= dayw / 2) | (ang >= 360 - dayw / 2))
    img[m] = c('1a2a5a'); img[m & (rr > R - 4)] = c('12204a')
    img[dmask] = c('ffd040'); img[dmask & (rr > R - 4)] = c('e8a020')
    img[m & (rr < R * 0.55)] = c('0e1430')
    outline_out(img, m, OUT); edge_of(img, m & (rr < R * 0.55 + 1) & (rr > R * 0.55 - 1), c('3a4a7a'))
    for k in range(24):
        a = math.radians(k * 15)
        for d in (R - 1, R + 2): put(img, cx + d * math.sin(a), cy - d * math.cos(a), c('ffffff') if k % 6 == 0 else c('8a9ac8'))
    # 지금 시각 바늘(24시간을 몇 초에 한 바퀴)
    a = math.radians((ctx.t * 90) % 360)
    line(img, cx + R * 0.58 * math.sin(a), cy - R * 0.58 * math.cos(a), cx + (R + 3) * math.sin(a), cy - (R + 3) * math.cos(a), c('ff5a5a'), 2)
    sun(img, cx + (R + 9) * math.sin(a), cy - (R + 9) * math.cos(a), 4, ctx.t)
    hh = int(hrs); mm = int(round((hrs - hh) * 60))
    if mm == 60: hh, mm = hh + 1, 0
    s = f'{hrs:.1f}'
    ctx.text(ctx.tx('s3a', h=s), 40, GOLD, 2)
    mname = (MON_EN if L == 'en' else MON_KO)[int(month) % 12] if lock < 0.5 else ('every day' if L == 'en' else '날마다')
    ctx.text(f"{ctx.TX['city']} · {mname}", 92, CYAN)
    ctx.text(f'{hh}:{mm:02d}', cy * 1.5 - 16, WHITE)
    ctx.text('daylight' if L == 'en' else '낮 길이', cy * 1.5 + 2, (150, 160, 230))
    if u > 3.0: ctx.text(ctx.TX['s3b'], 384); ctx.text(ctx.TX['s3c'], 404, GOLD)

def s4(ctx):
    img, u = ctx.img, ctx.u
    hz = 176
    day_sky(img, ctx.t, hz, warm=0.8)
    # 해가 지평선을 따라 오른쪽으로 계속 감(반쯤 걸쳐서)
    sx = (ctx.t * 22) % (W + 60) - 30
    glow_disc(img, sx, hz - 3, 44, c('ffb060'), 0.35)
    sun(img, sx, hz - 3, 18, ctx.t)
    for x in range(0, W, 6):   # 해가 도는 길(점선)
        put(img, (x + ctx.t * 22) % W, hz - 3, c('fff0c0'))
    # 얼음 땅
    vgrad(img, smooth_cols([c('dce8f4'), c('b8cce0'), c('8aa4c4')], 10), hz, H)
    rect(img, 0, hz, W, hz + 1, c('ffffff'))
    for x in range(W):   # 빛 띠(해 쪽 반사)
        d = abs(x - sx)
        if d < 40: rect(img, x, hz + 1, x + 1, hz + 3, mix(c('ffd8a0'), c('dce8f4'), d / 40))
    r = np.random.default_rng(6)
    for k in range(18):   # 얼음 언덕
        x, w = r.random() * W, 10 + r.random() * 20; y = hz + 8 + r.random() * 130
        poly(img, [(x - w, y), (x, y - w * 0.3), (x + w, y)], c('eef6ff'))
        line(img, x, y - w * 0.3, x + w, y, c('a8bcd4'))
    # 연구 기지 + 사람 + 긴 그림자(해 반대)
    hx, hy = 62, 222
    poly(img, [(hx, hy), (hx + 30, hy), (hx + 30, hy - 14), (hx, hy - 14)], c('c83a2a'), outline=OUT)
    poly(img, [(hx - 2, hy - 14), (hx + 15, hy - 22), (hx + 32, hy - 14)], c('e8e8e8'), outline=OUT)
    rect(img, hx + 4, hy - 10, hx + 10, hy - 5, c('ffe8a0')); rect(img, hx + 18, hy - 10, hx + 24, hy, c('5a2018'))
    px, py = 118, 230
    dx = px - sx; dirn = 1 if dx >= 0 else -1
    L = min(70, 900 / max(10, abs(dx)) + 30)
    poly(img, [(px, py - 1), (px + 4, py - 1), (px + 4 + dirn * L, py + 3), (px + dirn * L, py + 3)], c('5a6a94'))
    draw_person(img, px, py, c('3a7ae0'), 0, 0, 1.0)
    # 극점 깃대
    rect(img, 150, 196, 152, 226, c('c8c8d0'))
    poly(img, [(152, 196), (164, 200), (152, 204)], c('ff5a5a'))
    ctx.text(ctx.TX['s4a'], 40, GOLD, 2)
    ctx.text(ctx.TX['s4b'], 384); ctx.text(ctx.TX['s4c'], 404, CYAN)

SCENES = [(4, 10, s1), (10, 16, s2), (16, 22, s3), (22, 29, s4)]
SFX = [(4.5, 'rise', 1.0), (7.0, 'ding', 0.6), (10.0, 'whoosh', 0.7), (13.5, 'ding', 0.7), (16.0, 'tick', 0.8), (19.0, 'ding', 0.7), (22.0, 'whoosh', 0.8)]

SRC_EN = ['US Naval Observatory / NASA Space Place: Earth’s axis is tilted about 23.4°, the tilt causes the seasons, and perihelion comes in early January',
          'Solar geometry: noon Sun altitude = 90° − latitude + declination; day length = 2·acos(−tan φ·tan δ)/15 h',
          'Earth orbit eccentricity 0.0167 (NASA Earth fact sheet): about 7% more sunlight at perihelion than aphelion']
SRC_KO = ['미국 해군천문대·NASA: 지구 자전축은 약 23.4° 기울어 있고 이 기울기가 계절을 만듦, 근일점은 1월 초',
          '태양 고도 공식: 한낮 고도 = 90° − 위도 + 적위, 낮 길이 = 2·acos(−tanφ·tanδ)/15 시간',
          '지구 궤도 이심률 0.0167(NASA): 근일점에서 원일점보다 햇빛 약 7% 많음']
META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'title': 'What if Earth had 0° tilt? No more seasons', 'series': 'What If', 'ep': 26,
        'hook': 'Stand Earth’s axis straight up and summer and winter disappear: the noon Sun sits at the same height every day.',
        'body': [f'Today Earth is tilted 23.4°. In New York the noon Sun swings from about {noon_alt(NY, -TILT):.0f}° to {noon_alt(NY, TILT):.0f}°.', f'With no tilt it would sit at about {noon_alt(NY, 0):.0f}° every day, and everywhere except the poles would get about 12 hours of daylight.',
                 'At the poles the Sun would just circle the horizon all year. Only Earth’s slightly oval orbit would change sunlight, by about 7%.', 'Simplified visuals for education. All art and music are made with code.'],
        'next': 'What If #27: What if you drove a Mars rover live?', 'bonus': 'Earth is actually closest to the Sun in early January.', 'question': 'Which season would you keep forever?',
        'extra_tags': ['earth tilt', 'no seasons', 'axial tilt'], 'sources': SRC_EN},
 'ko': {'channel': 'whatif_ko', 'title': '자전축 기울기가 0°면? 계절이 사라져요', 'series': '만약에', 'ep': 26,
        'hook': '지구 자전축을 똑바로 세우면 여름과 겨울이 사라져요. 한낮의 해가 날마다 같은 높이에 떠요.',
        'body': [f'지금 지구는 23.4° 기울어 있어요. 서울의 한낮 해는 약 {noon_alt(SE, -TILT):.0f}°에서 {noon_alt(SE, TILT):.0f}°까지 오르내려요.', f'기울기가 0°면 1년 내내 약 {noon_alt(SE, 0):.0f}°, 극지방 말고는 어디서나 낮이 약 12시간이에요.',
                 '극지방에선 해가 1년 내내 지평선을 따라 돌아요. 타원 궤도 때문에 햇빛이 약 7% 달라질 뿐이에요.', '이해를 돕기 위해 단순화한 그림입니다. 그림과 음악은 모두 코드로 만들었습니다.'],
        'next': '만약에 #27 화성 탐사차를 실시간으로 운전하면?', 'bonus': '지구는 사실 1월 초에 태양과 가장 가까워요.', 'question': '1년 내내 두고 싶은 계절은?',
        'extra_tags': ['자전축', '계절'], 'sources': SRC_KO},
}
