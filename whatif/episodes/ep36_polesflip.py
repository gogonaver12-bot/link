"""만약에 #36 — 지구 자기장이 뒤집히면? / What if Earth's magnetic poles flipped?  (STYLE v2)"""
import math, numpy as np
from whatif_core import *
from kit2430 import vgrad, smooth_cols, ellipse, ell_mask, mix, poly, line, outline_out, edge_of, OUT
import render_whatif as rw

N = 36
STYLE = 'v2'
# --- 사실 (NASA Science 'Flip Flop' 2021, USGS FAQ, BGS reversals, Mukhopadhyay et al. 2025 Sci. Adv.) ---
LAST_FLIP_YR = 780000        # NASA: last reversal about 780,000 years ago (Brunhes-Matuyama)
FLIPS = 183                  # NASA: 183 reversals in the last 83 million years
FLIP_SPAN_MYR = 83
AVG_GAP_YR = FLIP_SPAN_MYR * 1e6 / FLIPS
FIELD_MIN_PCT = 10           # BGS: may be no more than a tenth; USGS: drop as much as 90%
LASCHAMP_YR = 41000          # Sci. Adv. 2025: auroral oval reached N. Africa, field ~10%
WEAKEN_200Y_PCT = 9          # NASA: weakened ~9% over the past 200 years
POLE_DRIFT_MI = 34           # NASA: north magnetic pole drift up to ~34 mi (55 km) per year
FACTS = {'last_flip_years': LAST_FLIP_YR, 'flips_83_myr': FLIPS, 'average_gap_years': AVG_GAP_YR,
         'field_min_percent': FIELD_MIN_PCT, 'laschamp_years_ago': LASCHAMP_YR, 'weakened_200y_percent': WEAKEN_200Y_PCT,
         'pole_drift_mi_per_yr': POLE_DRIFT_MI, 'pole_drift_km_per_yr': POLE_DRIFT_MI / MPH}
CHECKS = [f'Average gap: 83,000,000 years / 183 flips = {AVG_GAP_YR:,.0f} years',
          f'Last flip 780,000 years ago is longer than that average gap ({LAST_FLIP_YR / AVG_GAP_YR:.2f}x)',
          f'Field at about 10% means a drop of about 90% (matches USGS "as much as ninety percent")',
          f'Pole drift 34 mi/yr = {POLE_DRIFT_MI / MPH:.0f} km/yr',
          'A compass needle points to the magnetic pole in the north; after a full reversal that pole is in the south']

HOOK_NUM = {'en': (LAST_FLIP_YR, 0), 'ko': (LAST_FLIP_YR / 1e4, 0)}
TX = {
 'en': dict(t1="What if Earth's poles flipped?", t2='{n} yrs ago', next='Live on Titan?',
            l_n='N', l_s='S', l_wind='SOLAR WIND', l_flips='FLIPS', l_field='FIELD', l_now='NOW',
            l_aur='AURORA', l_sat='SATELLITE', l_ok='NO MASS EXTINCTION', l_rad='RADIATION'),
 'ko': dict(t1='지구 자기장이 뒤집히면?', t2='{n}만 년 전', next='타이탄 생활?',
            l_n='N', l_s='S', l_wind='태양풍', l_flips='번 역전', l_field='자기장 세기', l_now='지금',
            l_aur='오로라', l_sat='인공위성', l_ok='대멸종 없음', l_rad='방사선'),
}
CAPS = {
 'en': [(0.2, 2.0, f'{LAST_FLIP_YR:,} years since the poles last flipped'), (2.0, 4.0, 'So what would a flip do to you?'),
        (4.0, 7.0, "Earth's magnetic field shields us from the solar wind"),
        (7.0, 10.0, f'It has flipped {FLIPS} times in {FLIP_SPAN_MYR} million years'),
        (10.0, 13.0, f'During a flip, it could weaken to about {FIELD_MIN_PCT}%'),
        (13.0, 16.0, 'The poles wander for hundreds to thousands of years'),
        (16.0, 19.0, 'Your compass would end up pointing south'),
        (19.0, 22.0, 'Auroras could glow far from the poles'),
        (22.0, 25.0, 'Satellites would take more radiation hits'),
        (25.0, 28.6, 'But life survived past flips, with no mass extinctions')],
 'ko': [(0.2, 2.0, f'마지막 역전은 {LAST_FLIP_YR // 10000}만 년 전이에요'), (2.0, 4.0, '뒤집히면 우리에게 무슨 일이?'),
        (4.0, 7.0, '지구 자기장은 태양풍을 막는 방패예요'),
        (7.0, 10.0, f'{FLIP_SPAN_MYR * 100:,}만 년 동안 {FLIPS}번 뒤집혔어요'),
        (10.0, 13.0, f'뒤집히는 동안 세기가 약 {FIELD_MIN_PCT}%까지 약해질 수 있어요'),
        (13.0, 16.0, '극이 수백~수천 년 동안 떠돌아요'),
        (16.0, 19.0, '나침반은 결국 남쪽을 가리켜요'),
        (19.0, 22.0, '오로라가 극지방 밖에서도 빛날 수 있어요'),
        (22.0, 25.0, '인공위성은 방사선을 더 많이 맞아요'),
        (25.0, 28.6, '하지만 지난 역전 때 대멸종은 없었어요')],
}
SFX = [(0.0, 'rise', 0.8), (0.8, 'zap', 0.6), (2.0, 'ding', 0.5), (4.0, 'whoosh', 0.8), (7.0, 'tick', 0.6), (7.5, 'tick', 0.6),
       (10.0, 'whoosh', 0.8), (11.0, 'zap', 0.5), (13.0, 'rumble', 0.5), (16.0, 'whoosh', 0.8), (17.5, 'beep', 0.5),
       (19.0, 'rise', 0.5), (22.0, 'whoosh', 0.8), (23.0, 'zap', 0.4), (25.5, 'ding', 0.6)]

# ---------- 그림 도구 (이 편 전용) ----------
NOISE = rw.vnoise(96, 96, 4, 36)
FIELDC = [c('1a3a7a'), c('2a6ac8'), c('5ab0ff'), c('b8ecff')]

def lbl(ctx, s, ax, ay, col=WHITE, scale=1):
    w = UNI.getlength(s) * scale
    x = min(max(4, ax * 1.5 - w / 2), 266 - w)
    ctx.text(s, max(120, min(262, ay * 1.5)), col, scale, center=False, x=x)

def space(img, t, seed=36, n=150, drift=2.0):
    vgrad(img, smooth_cols([c('03040e'), c('080a22'), c('10163a')], 12), 0, H)
    r = np.random.default_rng(seed)
    X = r.random(n) * W; Y = r.random(n) * H; B = r.random(n); PH = r.random(n) * 6.28; F = 4 + r.random(n) * 5
    xs = ((X - t * drift * (0.4 + B)) % W).astype(int); ys = Y.astype(int)
    v = np.clip(B * (0.5 + 0.5 * np.sin(t * F + PH)), 0, 1) * 0.9
    img[ys, xs] = img[ys, xs] * (1 - v[:, None]) + np.array([[230, 236, 255]]) * v[:, None]

def blend(img, x, y, col, a):
    xi, yi = int(x), int(y)
    if 0 <= xi < W and 0 <= yi < H: img[yi, xi] = img[yi, xi] * (1 - a) + np.array(col, float) * a

def field_lines(img, cx, cy, R, ang, t, strength=1.0, wobble=0.0, Ls=(1.45, 1.9, 2.6, 3.5), flow=1.0, seed=0):
    """쌍극자 자기력선 r = L·sin²θ (자축 방향 ang 라디안, 0 = 위가 북쪽 자극 방향).
    낮쪽(왼쪽)은 눌리고 밤쪽은 늘어남. 흐르는 점선으로 방향 표시."""
    ca, sa = math.cos(ang), math.sin(ang)
    for li, L in enumerate(Ls):
        for side in (-1, 1):
            n = int(120 * L)
            prev = None
            for i in range(n):
                th = 0.06 + (math.pi - 0.12) * i / (n - 1)
                r = L * R * math.sin(th) ** 2
                if r < R * 1.02: prev = None; continue
                lx, ly = side * r * math.sin(th), -r * math.cos(th)
                x = lx * ca - ly * sa; y = lx * sa + ly * ca
                sq = 0.82 if x < 0 else 1.25          # 태양풍에 눌린 모양
                x *= sq
                if wobble:
                    x += wobble * R * 0.25 * (NOISE[(i * 3 + li * 17 + seed) % 95, int(t * 6 + side * 30 + li * 9) % 95] - 0.5) * (r / R - 1)
                    y += wobble * R * 0.25 * (NOISE[(int(t * 5) + li * 23) % 95, (i * 3 + side * 40 + seed) % 95] - 0.5) * (r / R - 1)
                X, Y = cx + x, cy + y
                ph = (i / n * 10 * L - t * 1.6 * flow * (1 if side > 0 else 1)) % 1.0
                k = 3 if ph < 0.18 else (2 if ph < 0.55 else 1)
                a = strength * (0.95 if k == 3 else 0.7)
                if a > 0.02: blend(img, X, Y, FIELDC[k], min(1, a))

def solar_wind(img, cx, cy, R, t, n=40, bow=2.3, strength=1.0, seed=4, x0=-10):
    """왼쪽에서 오는 태양풍 입자. strength(자기장 세기)가 약하면 더 가까이 파고듦."""
    r = np.random.default_rng(seed)
    bR = R * (1.15 + (bow - 1.15) * strength)
    hits = []
    for k in range(n):
        y0 = cy + (r.random() - 0.5) * 108; sp = 50 + r.random() * 30; ph = r.random()
        x = x0 + ((t * sp + ph * 220) % 220)
        dy = y0 - cy
        # 활 모양 충격파: 앞쪽 타원에 닿으면 바깥으로 휘어 흐름
        ex = cx - bR * 0.95
        if x > ex and abs(dy) < bR * 1.6:
            push = bR * 1.15 * math.sqrt(max(0.0, 1 - (abs(dy) / (bR * 1.6)) ** 2))
            ds = (x - ex) / (bR * 1.2)
            yy = cy + math.copysign(abs(dy) + push * min(1.0, ds) * 0.9, dy if dy != 0 else 1)
            if strength < 0.5 and abs(dy) < R * 0.9 and x > cx - R * 1.1:
                hits.append((cx - R * 1.0, cy + dy)); continue
        else:
            yy = y0
        col = c('ffd27a') if k % 3 else c('fff2c0')
        blend(img, x, yy, c('ffffff'), 1.0); blend(img, x - 1, yy, col, 0.9); blend(img, x - 2, yy, col, 0.6)
        blend(img, x - 3, yy, col, 0.35); blend(img, x - 4, yy, col, 0.18)
    return hits

def polarity(img, cx, cy, R, ang, ctx, col=WHITE):
    """자극 표시(N/S): 북쪽 자극 방향 끝에 글자."""
    nx, ny = cx + (R + 7) * math.sin(ang), cy - (R + 7) * math.cos(ang)
    sx, sy = cx - (R + 7) * math.sin(ang), cy + (R + 7) * math.cos(ang)
    lbl(ctx, ctx.TX['l_n'], nx, ny - 5, (255, 120, 100))
    lbl(ctx, ctx.TX['l_s'], sx, sy - 5, (120, 190, 255))

def compass(img, cx, cy, R, needle, t):
    """나침반: 금속 테 + 눈금 + 빨강/흰 바늘. needle: 0 = 위(북)."""
    ellipse(img, cx, cy + 2, R + 3, R + 3, c('0a0614'))
    ellipse(img, cx, cy, R + 3, R + 3, c('c8a040'), outline=OUT)
    ellipse(img, cx, cy, R + 1, R + 1, c('8a6a20'))
    ellipse(img, cx, cy, R, R, c('f4efe0'))
    ellipse(img, cx + R * 0.2, cy + R * 0.25, R * 0.8, R * 0.75, c('e6dfcc'))
    for k in range(16):
        a = k / 16 * 2 * math.pi
        L = 4 if k % 4 == 0 else 2
        for d in range(int(R - L), int(R)):
            put(img, cx + d * math.sin(a), cy - d * math.cos(a), c('3a3a4a'))
    # 바늘: 빨강 = 북쪽을 가리키는 끝
    ca, sa = math.cos(needle), math.sin(needle)
    for d in range(-int(R * 0.8), int(R * 0.8) + 1):
        w = max(0, int((R * 0.8 - abs(d)) / R * 4))
        for o in range(-w, w + 1):
            x = cx + d * sa + o * ca; y = cy - d * ca + o * sa
            put(img, x, y, c('e83a3a') if d > 0 else c('e8ecf4'))
            if abs(o) == w: put(img, x, y, c('8a1a1a') if d > 0 else c('9aa0b0'))
    ellipse(img, cx, cy, 2, 2, c('c8a040'), outline=OUT)
    # 유리 반짝
    for k in range(4): put(img, cx - R * 0.5 + k, cy - R * 0.55 + k * 0.4, c('ffffff'))

def aurora(img, t, y0, y1, amp=1.0, seed=2, cols=None):
    """오로라 커튼: 가는 세로 빛줄기가 물결치며 흔들림. 아래 초록 테 → 위로 갈수록 옅은 보라."""
    cols = cols or [c('3affa0'), c('8affd0'), c('a87aff')]
    if amp <= 0.01: return
    for x in range(W):
        base = y0 + 8 * math.sin(x * 0.04 + t * 0.8 + seed) + 4 * math.sin(x * 0.13 - t * 1.3)
        rays = 0.55 + 0.45 * math.sin(x * 0.8 + t * 3.0 + 2 * math.sin(x * 0.05 + t))
        env = 0.5 + 0.5 * math.sin(x * 0.03 - t * 0.6 + seed)
        br = rays * (0.35 + 0.65 * env) * amp
        if br < 0.12: continue
        h = (y1 - y0) * (0.5 + 0.5 * env)
        for j in range(int(h)):
            y = int(base + h - j)        # 아래(밝은 테)에서 위로
            if not (0 <= y < H): continue
            f = j / max(1, h)
            col = cols[0] if f < 0.12 else (cols[1] if f < 0.4 else cols[2])
            a = min(0.75, br * (1.0 if f < 0.12 else 0.75 * (1 - f) + 0.1))
            if a > 0.04: img[y, x] = img[y, x] * (1 - a) + np.array(col) * a

def satellite(img, x, y, t, hit=0.0):
    rect(img, x - 3, y - 2, x + 4, y + 3, OUT); rect(img, x - 2, y - 1, x + 3, y + 2, c('d8c070'))
    put(img, x + 2, y - 1, c('fff0a0'))
    for side in (-1, 1):
        x0 = x + (5 if side > 0 else -12)
        rect(img, x0 - 1, y - 2, x0 + 9, y + 3, OUT); rect(img, x0, y - 1, x0 + 8, y + 2, c('2a4ab8'))
        for k in range(0, 8, 2): put(img, x0 + k, y, c('6a9aff'))
    if hit > 0:
        for k in range(6):
            a = k / 6 * 6.28 + t * 9
            put(img, x + (3 + 3 * hit) * math.cos(a), y + (3 + 3 * hit) * math.sin(a), c('ffffff'))

def strata(img, x0, y0, x1, y1, t, scroll):
    """해저 지각의 자기 줄무늬(정상/역전 띠) — 바코드처럼 흐름."""
    r = np.random.default_rng(83)
    widths = (r.random(120) ** 1.7 * 9 + 1).astype(int)
    edges = np.cumsum(widths)
    rect(img, x0 - 1, y0 - 1, x1 + 1, y1 + 1, OUT)
    for x in range(int(x0), int(x1)):
        p = int(x - x0 + scroll) % int(edges[-1])
        k = int(np.searchsorted(edges, p))
        col = c('e8ecf4') if k % 2 == 0 else c('2a3050')
        img[int(y0):int(y1), x] = col
        img[int(y0), x] = col * 1.1 if k % 2 else col * 0.85
    return int(edges[-1])

def poles_wander(img, cx, cy, R, t, u):
    """여러 작은 자극이 지구 위를 떠돌기."""
    r = np.random.default_rng(9)
    for k in range(5):
        a0 = r.random() * 6.28; sp = 0.4 + r.random() * 0.6
        lat = math.sin(t * sp + a0) * 1.2; lon = t * sp * 0.8 + a0 * 2
        x = cx + R * 0.82 * math.cos(lat) * math.sin(lon); y = cy - R * 0.82 * math.sin(lat)
        if math.cos(lon) > 0:
            col = c('ff6a5a') if k % 2 else c('6ab4ff')
            rect(img, x - 2, y - 2, x + 2, y + 2, OUT); rect(img, x - 1, y - 1, x + 1, y + 1, col)

def gauge_bar(img, x, y, w, frac, t):
    rect(img, x - 1, y - 1, x + w + 1, y + 7, OUT)
    rect(img, x, y, x + w, y + 6, c('1a1e3a'))
    fw = int(w * max(0, min(1, frac)))
    col = c('5ab0ff') if frac > 0.4 else (c('ffb04a') if frac > 0.2 else c('ff5a4a'))
    rect(img, x, y, x + fw, y + 6, col); rect(img, x, y + 4, x + fw, y + 6, col * 0.7)
    if fw > 1 and int(t * 8) % 2: rect(img, x + fw - 1, y, x + fw, y + 6, c('ffffff'))

def ang_at(th):
    """훅: 0.6~2.2초에 자축이 180° 돌아감 (반복 이음새 위해 th<0.6은 0)."""
    return math.pi * ease((th - 0.6) / 1.6)

# ---------- 장면 ----------
def hook_art(ctx):
    img, th = ctx.img, ctx.th
    space(img, th, drift=3.0)
    cx, cy, R = 92, 130, 22
    a = ang_at(th)
    solar_wind(img, cx, cy, R, th, n=34)
    field_lines(img, cx, cy, R, a, th, wobble=1.2 * math.sin(math.pi * min(1, max(0, (th - 0.6) / 1.6))), flow=1.4)
    globe(img, cx, cy, R, 30 + th * 25, t=th)
    polarity(img, cx, cy, R, a, ctx)
    if 0.6 < th < 2.2: flash(img, 0.06 * math.sin((th - 0.6) / 1.6 * math.pi), c('9ad0ff'))

def cta_art(ctx):
    img, th = ctx.img, ctx.th
    space(img, th, drift=3.0)
    cx, cy, R = 92, 130, 22
    solar_wind(img, cx, cy, R, th, n=34)
    field_lines(img, cx, cy, R, 0.0, th, flow=1.4)
    globe(img, cx, cy, R, 30 + th * 25, t=th)
    polarity(img, cx, cy, R, 0.0, ctx)

def s1(ctx):  # 4~10: 자기장 방패 + 183번 역전 줄무늬
    img, u, t = ctx.img, ctx.u, ctx.t
    space(img, t, seed=11)
    z = 1 + 0.25 * ease(u / 3.0)
    cx, cy, R = 104, 124 - 12 * ease((u - 2.8) / 0.8), 18 * z
    sun(img, -8, 124, 20, t)
    solar_wind(img, cx, cy, R, t, n=46, x0=6)
    field_lines(img, cx, cy, R, 0.12, t, flow=1.3)
    globe(img, cx, cy, R, 40 + t * 25, t=t)
    polarity(img, cx, cy, R, 0.12, ctx)
    if u < 3.2: lbl(ctx, ctx.TX['l_wind'], 34, 86, (255, 216, 120))
    if u > 3.0:   # 역전 줄무늬(바코드) + 숫자 올라감
        g = eob((u - 3.0) / 0.4)
        y0 = 162; x1 = 10 + 160 * g
        strata(img, 10, y0, x1, y0 + 8, t, scroll=(u - 3.0) * 26)
        n = int(FLIPS * ease((u - 3.0) / 2.4))
        s = f'{n} {ctx.TX["l_flips"]}' if ctx.L == 'en' else f'{n}번'
        lbl(ctx, s, 90, 137, V2_ORANGE, 2 if g > 0.9 else 1)

def s2(ctx):  # 10~16: 약해지고 엉킴, 자극이 떠돔
    img, u, t = ctx.img, ctx.u, ctx.t
    space(img, t, seed=21)
    cx, cy, R = 96, 124, 24
    st = 1 - (1 - FIELD_MIN_PCT / 100) * ease(u / 2.6)
    wob = 1.6 * ease(u / 2.0)
    solar_wind(img, cx, cy, R, t, n=48, strength=st)
    field_lines(img, cx, cy, R, 0.12 + 0.9 * math.sin(t * 0.7) * ease((u - 1) / 2), t, strength=0.25 + 0.75 * st, wobble=wob, flow=1.2)
    if u > 1.2:   # 작은 고리들(여러 자극)
        for k in range(3):
            a = t * (0.5 + 0.2 * k) + k * 2.1
            field_lines(img, cx + R * 0.55 * math.cos(a), cy + R * 0.55 * math.sin(a) * 0.8, R * 0.5, a * 1.7, t,
                        strength=0.55 * ease((u - 1.2) / 1.0), Ls=(1.5, 2.2), wobble=0.6, seed=k * 31)
    globe(img, cx, cy, R, 60 + t * 25, t=t)
    if u > 2.6: poles_wander(img, cx, cy, R, t, u)
    # 세기 막대
    gauge_bar(img, 30, 164, 120, st, t)
    lbl(ctx, ctx.TX['l_field'], 52, 152, (190, 196, 230))
    lbl(ctx, f'{st * 100:.0f}%', 140, 152, V2_ORANGE if st < 0.5 else WHITE)

def s3(ctx):  # 16~22: 나침반이 남쪽으로 → 낮은 위도 오로라
    img, u, t = ctx.img, ctx.u, ctx.t
    if u < 3.0:
        space(img, t, seed=31, n=120)
        # 지도 위 나침반: 바늘이 흔들리다 남쪽으로
        sw = ease((u - 0.6) / 1.8)
        needle = math.pi * sw + 0.25 * math.sin(t * 7) * (1 - sw) * (u > 0.2) + 0.1 * math.sin(t * 9) * (0.4 + 0.6 * sw)
        z = 1 + 0.07 * u
        compass(img, 90, 126, 30 * z, needle, t)
        lbl(ctx, ctx.TX['l_n'], 90, 126 - 30 * z - 13, (255, 120, 100))
        lbl(ctx, ctx.TX['l_s'], 90, 126 + 30 * z + 3, (120, 190, 255))
        return
    v = u - 3.0
    vgrad(img, smooth_cols([c('050818'), c('0a1430'), c('12204a')], 12), 0, 200)
    space_stars = np.random.default_rng(3)
    for k in range(60):
        x, y, ph = space_stars.random() * W, space_stars.random() * 120, space_stars.random() * 6
        if math.sin(t * 5 + ph) > -0.2: put(img, x, y, c('c8d0ff'))
    aurora(img, t, 96 - 6 * ease(v / 1.5), 140, amp=ease(v / 1.0))
    aurora(img, t + 3.1, 104, 138, amp=0.7 * ease((v - 0.4) / 1.0), seed=5, cols=[c('3aff8a'), c('9affd0'), c('ff6ac8')])
    # 사막 모래 언덕 + 야자수 실루엣 (낮은 위도)
    pan = v * 4
    for x in range(W):
        xx = x + pan
        h = 14 + 6 * math.sin(xx * 0.035) + 3 * math.sin(xx * 0.09 + 2)
        yt = int(192 - h)
        img[yt:H, x] = c('2a1e30'); img[yt, x] = c('5a4a5a'); img[yt + 1, x] = c('3a2e40')
    for k in range(3):
        px = (40 + k * 64 - pan * 1.3) % 220 - 20; py = 192 - 16 - 6 * math.sin((px + pan) * 0.035)
        for j in range(20): put(img, px + j * 0.18, py - j, c('140c1a')); put(img, px + 1 + j * 0.18, py - j, c('140c1a'))
        for q in range(6):
            a = -2.9 + q * 0.6 + 0.08 * math.sin(t * 2 + q)
            for d in range(1, 11):
                xx, yy = px + 3.6 + d * math.cos(a), py - 20 + d * math.sin(a) + d * d * 0.06
                put(img, xx, yy, c('140c1a')); put(img, xx, yy + 1, c('140c1a'))
    if v < 0.25: img[:] = img * (0.4 + 0.6 * v / 0.25) + np.array(NAVY) * (0.6 * (1 - v / 0.25))
    lbl(ctx, ctx.TX['l_aur'], 90, 84, (140, 255, 190))

def s4(ctx):  # 22~29: 위성에 방사선 → 그래도 생명은 무사
    img, u, t = ctx.img, ctx.u, ctx.t
    space(img, t, seed=41)
    cx, R = 96, 22
    cy = 128 - 10 * ease((u - 3.6) / 0.8)
    st = 0.25 + 0.75 * ease((u - 3.6) / 2.4)
    solar_wind(img, cx, cy, R, t, n=50, strength=st)
    field_lines(img, cx, cy, R, math.pi + 0.12, t, strength=0.3 + 0.7 * st, wobble=0.6 * (1 - st), flow=1.2)
    q = t * 1.3
    sx, sy = cx + 36 * math.cos(q), cy + 14 * math.sin(q)
    front = math.sin(q) > 0
    hit = 1.0 if (u < 3.6 and int(t * 6) % 3 == 0) else 0.0
    if not front: satellite(img, sx, sy, t, hit)
    globe(img, cx, cy, R, 80 + t * 25, t=t)
    if front: satellite(img, sx, sy, t, hit)
    polarity(img, cx, cy, R, math.pi + 0.12, ctx)
    if u < 3.6:
        for k in range(12):   # 위성으로 날아드는 방사선 입자
            p = ((t * 1.8 + k * 0.083) % 1.0)
            px = sx - 46 * (1 - p) + 5 * math.sin(k * 2.3); py = sy - 26 * (1 - p) * math.cos(k * 1.7)
            put(img, px, py, c('ffd0c8')); put(img, px - 1, py - 0.6, c('ff6a5a')); put(img, px - 2, py - 1.2, c('a83a3a'))
        lbl(ctx, ctx.TX['l_sat'], sx, sy - 16, WHITE)
        lbl(ctx, ctx.TX['l_rad'], 40, 88, (255, 130, 110))
    else:
        g = eob((u - 3.6) / 0.4)
        lw = UNI.getlength(ctx.TX['l_ok']) / 1.5
        x0, y0 = 90 - lw / 2 - 16, 158
        for k in range(int(5 * g) + 1): put(img, x0 + k, y0 + k, c('6aff8a')); put(img, x0 + k, y0 + k + 1, c('2a9a4a'))
        for k in range(int(10 * g) + 1): put(img, x0 + 5 + k, y0 + 5 - k, c('6aff8a')); put(img, x0 + 5 + k, y0 + 6 - k, c('2a9a4a'))
        lbl(ctx, ctx.TX['l_ok'], 90, 158, (130, 255, 150))

SCENES = [(4.0, 10.0, s1), (10.0, 16.0, s2), (16.0, 22.0, s3), (22.0, 29.0, s4)]

META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'series': 'What If', 'ep': N,
        'title': f"What if Earth's magnetic poles flipped? 1st in {LAST_FLIP_YR:,} yrs",
        'hook': f"Earth's magnetic poles last flipped about {LAST_FLIP_YR:,} years ago, and they have flipped {FLIPS} times in {FLIP_SPAN_MYR} million years.",
        'body': [f"[The shield] Earth's magnetic field deflects the solar wind. During a reversal it weakens, possibly to about {FIELD_MIN_PCT}% of today's strength, and the poles wander for hundreds to thousands of years.",
                 '[What you would notice] Compasses would eventually point south, and auroras could reach low latitudes. In a weak-field event 41,000 years ago, auroras likely reached North Africa.',
                 '[Tech] Satellites in low orbit would take more radiation hits.',
                 '[Life] Fossil and rock records show no mass extinctions tied to past flips.',
                 'Simplified for a short video; visuals made with code for explanation.'],
        'extra_tags': ['magnetic pole reversal', "earth's magnetic field", 'what if earth magnetic poles flipped', 'geomagnetic reversal',
                       'pole shift', 'magnetic north', 'aurora', 'earth science', 'space weather'],
        'sources': ["NASA Science: Flip Flop, why variations in Earth's magnetic field aren't causing climate change",
                    'USGS FAQ: Are we about to have a magnetic reversal?', 'British Geological Survey: Reversals of the Earth\'s magnetic field',
                    'Mukhopadhyay et al. 2025, Science Advances: Wandering of the auroral oval 41,000 years ago'],
        'next': 'What If #37: You lived on Titan', 'bonus': f"The north magnetic pole has been drifting up to about {POLE_DRIFT_MI} miles a year.",
        'question': 'Would you want to see auroras in your city?'},
 'ko': {'channel': 'whatif_ko', 'series': '만약에', 'ep': N,
        'title': f'지구 자기장이 뒤집히면? 마지막은 {LAST_FLIP_YR // 10000}만 년 전',
        'hook': f'지구 자기장은 약 78만 년 전에 마지막으로 뒤집혔고, 8,300만 년 동안 {FLIPS}번 뒤집혔어요.',
        'body': [f'[방패] 자기장은 태양풍을 막아 줘요. 역전 중엔 지금의 약 {FIELD_MIN_PCT}%까지 약해질 수 있고, 극이 수백~수천 년 동안 떠돌아요.',
                 '[달라지는 것] 나침반이 결국 남쪽을 가리키고, 오로라가 낮은 위도까지 내려올 수 있어요. 4만 1천 년 전 자기장이 약했을 땐 북아프리카까지 내려온 것으로 보여요.',
                 '[기술] 낮은 궤도 인공위성은 방사선을 더 많이 맞아요.',
                 '[생명] 화석·암석 기록엔 역전과 연결된 대멸종이 없어요.',
                 '짧은 영상을 위해 단순화했어요. 그림은 설명용으로 코드로 만들었어요.'],
        'extra_tags': ['지구 자기장', '자기장 역전', '지자기 역전', '나침반', '오로라', '지구과학', '우주 날씨'],
        'sources': ['NASA Science: Flip Flop (지구 자기장 역전)', 'USGS FAQ: 자기장 역전', '영국 지질조사소(BGS): 자기장 역전', 'Science Advances 2025: 4만 1천 년 전 오로라'],
        'next': '만약에 #37 타이탄에서 살면?', 'bonus': f'북쪽 자극은 요즘 1년에 최대 약 {POLE_DRIFT_MI / MPH:.0f}km씩 움직였어요.',
        'question': '우리 동네에서 오로라 보고 싶나요?'},
}
