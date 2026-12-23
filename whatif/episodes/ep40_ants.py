"""만약에 #40 — 지구의 개미를 다 저울에 올리면? / What if all the ants on Earth stood on a scale?  (STYLE v2)"""
import math, numpy as np
from whatif_core import *
from kit2430 import text_w, vgrad, smooth_cols, stars, ellipse, ell_mask, edge_of, outline_out, line, poly, mix, sparkle, OUT

N = 40
STYLE = 'v2'
# --- 사실 (Schultheiss et al. 2022 PNAS 119:e2201550119; Bar-On et al. 2018 PNAS) ---
N_ANTS = 20e15                 # 약 2경(20 quadrillion) 마리 — 보수적 추정 (Results 19.8e15 ± 5e15)
C_ANTS_MT = 12.0               # 건조 탄소 12 Mt C (Results 12.3 ± 3.1)
N_STUDIES = 489                # Abstract: 489 studies, all continents
C_WILD_MAMMALS = 7.0           # Mt C (Bar-On 2018: 0.007 Gt C)
C_WILD_BIRDS = 2.0             # Mt C (0.002 Gt C)
C_WILD = C_WILD_MAMMALS + C_WILD_BIRDS
C_HUMANS = 60.0                # Mt C (0.06 Gt C)
POP = 8.2e9                    # UN WPP 2024: 약 82억 명
PER_PERSON = N_ANTS / POP
ANT_VS_HUMAN = C_ANTS_MT / C_HUMANS
TROPIC_SHARE = 0.61            # 땅 위 개미 수의 61%가 열대 습윤림·열대 사바나 두 곳
C_PER_ANT_MG = C_ANTS_MT * 1e12 / N_ANTS * 1e3   # mg C / 마리 (Mt → g → mg)
FACTS = {'ants': N_ANTS, 'ant_carbon_Mt': C_ANTS_MT, 'wild_birds_mammals_Mt': C_WILD, 'humans_Mt': C_HUMANS,
         'ants_per_person': PER_PERSON, 'ants_vs_humans': ANT_VS_HUMAN, 'humans_vs_ants': C_HUMANS / C_ANTS_MT,
         'tropic_share': TROPIC_SHARE, 'carbon_per_ant_mg': C_PER_ANT_MG, 'studies': N_STUDIES, 'ants_trillion': N_ANTS / 1e12}
CHECKS = ['20 quadrillion = 20e15 = 20,000 trillion ants (Schultheiss et al. 2022)',
          f'Per person: 20e15 / 8.2e9 = {PER_PERSON / 1e6:.2f} million ants',
          f'Wild mammals 7 + wild birds 2 = {C_WILD:.0f} Mt C < ants 12 Mt C (Bar-On et al. 2018)',
          f'Humans 60 Mt C / ants 12 Mt C = {C_HUMANS / C_ANTS_MT:.0f}, so ants are {ANT_VS_HUMAN * 100:.0f}% of human biomass',
          f'Carbon per ant: 12e12 g / 20e15 = {C_PER_ANT_MG / 1e3:.4f} g = {C_PER_ANT_MG:.2f} mg']

HOOK_NUM = {'en': (N_ANTS / 1e12, 0), 'ko': (2, 0)}
TX = {
 'en': dict(t1='All ants on Earth on a scale?', t2='{n} trillion', next='Climb Olympus?',
            l_each='2.4M each', l_ants='ANTS', l_12='12M tons C', l_9='9M tons C', l_wild='BIRDS+MAMMALS', l_win='HEAVIER!',
            l_hum='HUMANS 60', l_ant5='ANTS 12', l_x5='x5', l_trop='TROPICS', l_studies='489 studies'),
 'ko': dict(t1='지구 개미를 다 저울에 올리면?', t2='{n}경 마리', next='올림푸스산?',
            l_each='1명당 244만', l_ants='개미', l_12='탄소 1,200만t', l_9='900만t', l_wild='야생 새+포유류', l_win='더 무거움!',
            l_hum='사람', l_ant5='개미', l_x5='x5', l_trop='열대', l_studies='연구 489건'),
}
CAPS = {
 'en': [(0.2, 2.0, "That's 20 quadrillion ants on Earth"), (2.0, 4.0, "Let's put every single one on a scale"),
        (4.0, 7.0, 'Scientists pooled 489 ant studies from every continent'),
        (7.0, 10.0, f'That is about {PER_PERSON / 1e6:.1f} million ants for each of us'),
        (10.0, 13.0, 'Dried out, they hold 12 million tons of carbon'),
        (13.0, 16.0, 'All wild birds and mammals hold only about 9 million'),
        (16.0, 19.0, 'So the ants outweigh all of them combined'),
        (19.0, 22.0, 'We humans hold about 60 million, five times more'),
        (22.0, 25.0, 'Most ants live in warm tropical forests and savannas'),
        (25.0, 28.6, 'Answer: ants outweigh every wild bird and mammal together')],
 'ko': [(0.2, 2.0, '지구의 개미는 약 2경 마리'), (2.0, 4.0, '전부 저울에 올려 볼게요'),
        (4.0, 7.0, '과학자들이 모든 대륙의 연구 489건을 모았어요'),
        (7.0, 10.0, f'사람 1명당 약 {PER_PERSON / 1e4:.0f}만 마리예요'),
        (10.0, 13.0, '말리면 탄소만 약 1,200만 톤'),
        (13.0, 16.0, '야생 새와 포유류를 다 합쳐도 약 900만 톤'),
        (16.0, 19.0, '개미 쪽 접시가 쿵, 개미가 더 무거워요'),
        (19.0, 22.0, '사람은 약 6,000만 톤으로 개미의 5배'),
        (22.0, 25.0, '대부분 따뜻한 열대 숲과 초원에 살아요'),
        (25.0, 28.6, '답은, 개미가 야생 새와 포유류를 다 합친 것보다 무거워요')],
}
SFX = [(0.0, 'whoosh', 0.9), (1.6, 'ding', 0.5), (4.0, 'whoosh', 0.8), (5.0, 'tick', 0.5), (7.0, 'beep', 0.5),
       (10.0, 'whoosh', 0.8), (11.0, 'rumble', 0.4), (13.0, 'tick', 0.6), (14.5, 'tick', 0.6), (16.0, 'boom', 0.6), (17.0, 'ding', 0.6),
       (19.0, 'whoosh', 0.7), (20.5, 'tick', 0.5), (22.0, 'whoosh', 0.8), (25.0, 'boom', 0.5), (25.5, 'ding', 0.6)]

# ---------- 그림 도구 (이 편 전용) ----------
ANTR = ramp('140804', '3a1408', '6a2a12', 'a8502a')
BRASS = ramp('4a3208', '8a6418', 'c89a34', 'f0d070')

def ant(img, x, y, s=1.0, ph=0.0, flip=False, carry=None):
    """옆에서 본 개미: 배·가슴·머리 3마디, 다리 6개(세 다리씩 번갈아 걷기), 더듬이. (x,y) = 발 밑 가운데."""
    d = -1 if flip else 1
    if s < 0.7:
        put(img, x, y - 1, ANTR[1]); put(img, x + d, y - 1, ANTR[1]); put(img, x - d, y - 1, ANTR[2])
        return
    by = y - 2.4 * s
    for k, (lx, sgn) in enumerate(((-0.9, 1), (0.0, -1), (0.9, 1))):   # 다리
        sw = math.sin(ph * 6.28 + (0 if sgn > 0 else math.pi)) * 0.8 * s
        line(img, x + d * lx * s, by + 0.3 * s, x + d * (lx * s * 1.6 + sw), y, ANTR[0])
    parts = [(-3.2, 0.1, 2.1, 1.5), (-1.0, 0.25, 0.5, 0.5), (0.2, -0.2, 1.4, 0.9), (2.3, -0.7, 1.15, 1.05)]
    m = np.zeros((H, W), bool)
    for (px, py, rx, ry) in parts:
        mm = ell_mask(x + d * px * s, by + py * s, rx * s, ry * s); m |= mm
    img[m] = ANTR[1]
    img[m & (YY < by - 0.2 * s)] = ANTR[2]
    hl = ell_mask(x + d * (-3.6) * s, by - 0.6 * s, 0.7 * s, 0.45 * s); img[hl & m] = ANTR[3]
    outline_out(img, m, OUT if s >= 1.5 else ANTR[0])
    hx, hy = x + d * 3.0 * s, by - 1.4 * s     # 더듬이
    line(img, hx, hy, hx + d * 0.8 * s, hy - 1.6 * s, ANTR[0]); line(img, hx + d * 0.8 * s, hy - 1.6 * s, hx + d * 2.0 * s, hy - 1.2 * s, ANTR[0])
    if s >= 1.5: put(img, x + d * 2.7 * s, by - 0.9 * s, c('fff0d0'))
    if carry is not None:   # 잎 조각 들고 감
        cx, cy = x + d * 2.6 * s, by - 2.6 * s
        line(img, x + d * 3.2 * s, by - 0.6 * s, cx, cy + 1.0 * s, ANTR[0])
        poly(img, [(cx - 2.6 * s, cy + 1.2 * s), (cx - 0.4 * s, cy - 2.6 * s), (cx + 2.4 * s, cy + 0.2 * s)], carry, outline=c('1a4a12'))
        line(img, cx - 2.0 * s, cy + 0.9 * s, cx + 1.6 * s, cy - 0.1 * s, c('3a8a2a'))

def ant_pile(img, cx, base, w, h, t, seed=1):
    """말린 개미 더미: 반타원 언덕 + 꿈틀대는 작은 개미 무늬."""
    if h < 1: return
    m = ell_mask(cx, base, w, h) & (YY < base)
    img[m] = ANTR[1]
    img[m & ell_mask(cx - w * 0.25, base - h * 0.55, w * 0.55, h * 0.45)] = ANTR[2]
    r = np.random.default_rng(seed)
    for i in range(int(w * h * 0.35)):
        a, rr = r.random() * math.pi, math.sqrt(r.random())
        x = cx + math.cos(a) * w * rr * 0.95; y = base - math.sin(a) * h * rr * 0.9
        jig = math.sin(t * 7 + i) * 0.6
        put(img, x + jig, y, ANTR[3] if i % 3 == 0 else ANTR[0]); put(img, x + jig + 1, y, ANTR[0])
    outline_out(img, m, OUT)

BIRD = ['..KK...', '.KWWK..', 'KWWWWKO', '.KWWWK.', '..KK...']
ELE = ['....GGGG....', '..GGGGGGGG..', '.GGLGGGGGGGG', 'GGGGGGGGGGGG', 'G.GGGGGGGGG.', 'G.GG.GG.GG..', '..GG.GG.GG..']
DEER = ['.......K', '......BB', 'BBBBBBB.', 'BLBBBBB.', 'B.B..B..', 'B.B..B..']

def sprite(img, rows, pal, x, y, s=1, flip=False):
    h = len(rows); w = max(len(r) for r in rows); m = np.zeros((H, W), bool)
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch == '.': continue
            ii = (w - 1 - i) if flip else i
            x0, y0 = int(x + ii * s), int(y + j * s)
            rect(img, x0, y0, x0 + s, y0 + s, pal[ch])
            if 0 <= y0 < H and 0 <= x0 < W: m[max(0, y0):min(H, y0 + s), max(0, x0):min(W, x0 + s)] = True
    outline_out(img, m, OUT)

PAL = {'K': c('3a3a4a'), 'W': c('f0f0f8'), 'O': c('ff9a2a'), 'G': c('8a8aa0'), 'L': c('c8c8d8'), 'B': c('b07a40')}

def balance(img, cx, py, ang, t, left=None, right=None, L=52):
    """천칭: 기둥·받침 + 들보(ang>0이면 왼쪽이 내려감) + 사슬 + 접시. left/right(img, x, y) 가 접시 위 내용을 그림."""
    rect(img, cx - 2, py, cx + 2, 172, BRASS[1]); rect(img, cx - 2, py, cx, 172, BRASS[2])
    poly(img, [(cx - 18, 176), (cx - 10, 168), (cx + 10, 168), (cx + 18, 176)], BRASS[1], outline=OUT)
    rect(img, cx - 9, 168, cx, 170, BRASS[3])
    outline_out(img, (XX >= cx - 2) & (XX < cx + 2) & (YY >= py) & (YY < 168), OUT)
    ends = []
    for sgn in (-1, 1):
        ex = cx + sgn * L * math.cos(ang); ey = py - sgn * L * math.sin(ang)
        ends.append((ex, ey))
    line(img, ends[0][0], ends[0][1], ends[1][0], ends[1][1], BRASS[2], 3)
    line(img, ends[0][0], ends[0][1] - 1, ends[1][0], ends[1][1] - 1, BRASS[3])
    ellipse(img, cx, py, 3.5, 3.5, BRASS[3], outline=OUT); put(img, cx, py, BRASS[0])
    # 바늘
    line(img, cx, py, cx + 10 * math.sin(ang) * 0, py - 10, BRASS[3])
    for k, ((ex, ey), fn) in enumerate(zip(ends, (left, right))):
        pyy = ey + 24
        line(img, ex, ey, ex - 14, pyy, c('8a8aa0')); line(img, ex, ey, ex + 14, pyy, c('8a8aa0'))
        if fn: fn(img, ex, pyy)
        m = ell_mask(ex, pyy, 16, 5) & (YY >= pyy - 0.5)
        img[m] = BRASS[2]; img[m & (YY > pyy + 2)] = BRASS[1]
        rect(img, ex - 16, pyy - 1, ex + 16, pyy + 1, BRASS[3])
        outline_out(img, m | ((XX >= ex - 16) & (XX < ex + 16) & (YY >= pyy - 1) & (YY < pyy + 1)), OUT)
    return ends

def bg(img, t, seed=40):
    vgrad(img, smooth_cols([c('0c0e2c'), c('141a44'), c('1c2650')], 10), 0, 200)
    r = np.random.default_rng(seed)
    for i in range(30):   # 떠다니는 먼지 반짝
        x = (r.random() * W + t * (4 + r.random() * 6)) % W; y = 84 + r.random() * 96 + math.sin(t + i) * 3
        put(img, x, y, c('3a4a8a') if math.sin(t * 3 + i) < 0.6 else c('8a9ad8'))

def floor(img):
    rect(img, 0, 176, W, 200, c('1a1830')); rect(img, 0, 176, W, 177, c('2c2a4a'))

def marching(img, t, y, n=14, speed=22, x0=-10, x1=W + 10, s=1.6, flip=False, carry=None, seed=3):
    r = np.random.default_rng(seed)
    for i in range(n):
        ph = r.random(); span = x1 - x0
        x = x0 + ((i / n) * span + t * speed + ph * 6) % span
        if flip: x = x1 - (x - x0)
        ant(img, x, y + int(r.random() * 2), s, t * 2.2 + ph, flip, carry if (carry is not None and i % 2 == 0) else None)

# ---------- 장면 ----------
def scale_scene(ctx, th, tilt=0.12, cy=100, pour=True):
    img = ctx.img
    bg(img, th); floor(img)
    ang = tilt + 0.03 * math.sin(th * 2.2)
    def lf(im, x, y): ant_pile(im, x, y - 0.5, 14, 9, th, 5)
    def rf(im, x, y): pass
    ends = balance(img, 90, cy, ang, th, lf, rf)
    if pour:   # 개미 줄이 왼쪽 접시로 올라감
        ex, ey = ends[0]; pyy = ey + 24
        for i in range(16):
            q = ((th * 0.9 + i / 16) % 1)
            x = 2 + (ex - 12 - 2) * q; y = 176 - (176 - pyy + 2) * q
            ant(img, x, y, 1.2, th * 3 + i, False)

def hook_art(ctx):
    scale_scene(ctx, ctx.th, 0.14, 100)
    if ctx.th < 2.5 and ctx.th >= 0:   # 처음 빠른 움직임: 개미 떼가 화면을 가로질러 쏟아짐
        marching(ctx.img, ctx.th * 2, 175, 6, 46, s=3.2, seed=9)

def cta_art(ctx):
    scale_scene(ctx, ctx.th, 0.14, 96, pour=False)
    marching(ctx.img, ctx.th, 175, 6, 20, s=2.4, seed=9)

def s1(ctx):  # 4~10: 개미 점이 퍼지는 지구 → 사람마다 개미 떼
    img, u, t = ctx.img, ctx.u, ctx.t
    bg(img, t)
    if u < 3.0:
        R = 32 + 3 * ease(u / 3); cx, cy = 90, 116
        globe(img, cx, cy, R, 30 + t * 25, t=t)
        r = np.random.default_rng(8)
        nd = int(260 * ease(u / 2.4))
        for i in range(nd):
            lat = (r.random() - 0.5) * 2; lat = lat * abs(lat) * 0.8 if r.random() < 0.6 else lat * 0.9   # 열대에 더 많이
            lon = r.random() * 6.28
            a = lon + math.radians(30 + t * 25)
            if math.cos(a) < 0.05: continue
            x = cx + R * math.sin(a) * math.cos(math.asin(max(-1, min(1, lat)))) ; y = cy - R * lat
            if (x - cx) ** 2 + (y - cy) ** 2 < (R - 1) ** 2 and math.sin(t * 6 + i) > -0.7:
                col = c('ff8a2a') if i % 4 else c('ffd27a'); put(img, x, y, col); put(img, x + 1, y, col * 0.7)
        if u > 0.6: ctx.text(ctx.TX['l_studies'], 222, V2_YELLOW, 2)
    else:
        w = u - 3.0
        floor(img)
        n = 5
        for k in range(n):
            px = 18 + k * 36 + 2 * math.sin(t * 1.5 + k)
            draw_person(img, px, 170, [c('e04040'), c('3a7ae0'), c('f0c030'), c('40b060'), c('c050d0')][k], t * 1.4 + k * 0.3, px2=3)
            r = np.random.default_rng(k + 20)
            for i in range(int(16 * eob(w / 1.0))):   # 발밑 개미 떼
                a = r.random() * 6.28; rr = 5 + r.random() * 11; sp = 0.6 + r.random()
                x = px + 3 + math.cos(a + t * sp) * rr; y = 174 - abs(math.sin(a + t * sp)) * 3
                ant(img, x, y, 0.9, t * 3 + i, math.sin(a + t * sp) > 0)
        ant(img, 30 + ((w * 30) % 140), 160, 2.2, t * 3)
        g = eob((w - 0.2) / 0.5)
        if g > 0: ctx.text(ctx.TX['l_each'], 150 - 6 * (1 - g), V2_YELLOW, 2)

def s2(ctx):  # 10~16: 저울 왼쪽 개미 12, 오른쪽 야생 새+포유류 9
    img, u, t = ctx.img, ctx.u, ctx.t
    bg(img, t); floor(img)
    gh = eob(u / 2.2)
    fill_r = eob((u - 3.0) / 2.0)
    ang = 0.30 * gh * (1 - 0.25 * fill_r) * (1 if u < 3 else 1) + 0.02 * math.sin(t * 3)
    def lf(im, x, y): ant_pile(im, x, y - 0.5, 14, 2 + 9 * gh, t, 5)
    def rf(im, x, y):
        if fill_r <= 0: return
        k = int(fill_r * 5 + 0.999)
        items = [(ELE, -12, -8, 1), (DEER, 2, -7, 1), (BIRD, -4, -13, 1), (BIRD, 6, -14, 1), (DEER, -9, -15, 1)]
        for (rows, dx, dy, s) in items[:k]:
            sprite(im, rows, PAL, x + dx, y + dy + math.sin(t * 4 + dx) * 0.5, s)
    ends = balance(img, 90, 108, ang, t, lf, rf)
    # 위에서 쏟아지는 개미
    if u < 2.6:
        ex, ey = ends[0]
        for i in range(14):
            q = ((t * 1.6 + i / 14) % 1)
            put(img, ex - 8 + (i * 5) % 16, 84 + q * (ey + 18 - 84), ANTR[3]); put(img, ex - 7 + (i * 5) % 16, 84 + q * (ey + 18 - 84), ANTR[1])
    ctx.text(ctx.TX['l_12'], (ends[0][1] + 34) * 1.5, (255, 138, 42), center=False, x=max(2, ends[0][0] * 1.5 - text_w(ctx.TX['l_12']) / 2))
    if u > 3.2:
        ctx.text(ctx.TX['l_9'], (ends[1][1] + 34) * 1.5, WHITE, center=False, x=min(266 - text_w(ctx.TX['l_9']), ends[1][0] * 1.5 - text_w(ctx.TX['l_9']) / 2))
        ctx.text(ctx.TX['l_wild'], max(122, (ends[1][1] - 14) * 1.5), (190, 196, 230), center=False, x=min(266 - text_w(ctx.TX['l_wild']), ends[1][0] * 1.5 - text_w(ctx.TX['l_wild']) / 2))

def s3(ctx):  # 16~22: 개미 쪽이 확 기움 → 사람 60 = 개미 더미 5개
    img, u, t = ctx.img, ctx.u, ctx.t
    bg(img, t); floor(img)
    if u < 3.0:
        ang = 0.22 + 0.12 * eob(u / 0.5) - 0.05 * math.sin(min(1, u / 0.8) * math.pi) * math.exp(-u)
        ang += 0.015 * math.sin(t * 3)
        def lf(im, x, y): ant_pile(im, x, y - 0.5, 14, 11, t, 5)
        def rf(im, x, y):
            for (rows, dx, dy) in [(ELE, -12, -8), (DEER, 2, -7), (BIRD, -4, -13), (BIRD, 6, -14), (DEER, -9, -15)]:
                sprite(im, rows, PAL, x + dx, y + dy, 1)
        ends = balance(img, 90, 108, ang, t, lf, rf)
        if u < 0.8:   # 쿵 먼지
            for k in range(10):
                a = k / 10 * math.pi
                put(img, ends[0][0] + math.cos(a) * (6 + u * 30), ends[0][1] + 30 - math.sin(a) * u * 10, c('c8b8a0'))
        if u > 0.4:
            ctx.text(ctx.TX['l_win'], (ends[0][1] - 30) * 1.5 + 4 * math.sin(t * 8), V2_YELLOW, center=False, x=max(2, ends[0][0] * 1.5 - text_w(ctx.TX['l_win']) / 2))
    else:
        w = u - 3.0
        base = 174
        # 사람 기둥(60)
        hh = 70 * eob(w / 0.5)
        rect(img, 112, base - hh, 148, base, c('3a7ae0')); rect(img, 112, base - hh, 118, base, c('6aa0ff'))
        rect(img, 144, base - hh, 148, base, c('2a5ab0'))
        outline_out(img, (XX >= 112) & (XX < 148) & (YY >= base - hh) & (YY < base), OUT)
        for k in range(4):
            if hh > 20: draw_person(img, 118 + k * 8, base - hh - 0, [c('e04040'), c('f0c030'), c('40b060'), c('c050d0')][k], t * 1.5 + k, px2=1)
        # 개미 블록 5개 쌓기 (각 16)
        nb = min(5, int(w / 0.45) + 1)
        for k in range(nb):
            g = eob((w - k * 0.45) / 0.3)
            y1 = base - k * 14; y0 = y1 - 14 * g + 1
            yo = (1 - g) * -30
            rect(img, 40, y0 + yo, 76, y1 + yo, ANTR[2]); rect(img, 40, y0 + yo, 46, y1 + yo, ANTR[3])
            outline_out(img, (XX >= 40) & (XX < 76) & (YY >= y0 + yo) & (YY < y1 + yo), OUT)
            for i in range(5):
                put(img, 48 + i * 6 + math.sin(t * 5 + i + k) * 1.2, (y0 + y1) / 2 + yo, ANTR[0])
        ctx.text(ctx.TX['l_hum'], (base - hh - 13) * 1.5, (127, 200, 255), center=False, x=130 * 1.5 - text_w(ctx.TX['l_hum']) / 2)
        ctx.text(ctx.TX['l_ant5'], (base - 14 * nb - 13) * 1.5, (255, 138, 42), center=False, x=max(2, 58 * 1.5 - text_w(ctx.TX['l_ant5']) / 2))
        if nb >= 5: ctx.text(ctx.TX['l_x5'], 200 + 3 * math.sin(t * 6), V2_YELLOW, 2, center=False, x=125)
        marching(img, t, 177, 8, 30, s=1.8, seed=13)
        for i in range(8):   # 블록을 기어오르는 개미
            q = ((t * 0.5 + i / 8) % 1); yy = base - q * 14 * nb
            ant(img, 78 + (i % 2) * 2, yy, 1.0, t * 3 + i)

def forest(img, t, scroll):
    vgrad(img, smooth_cols([c('0c1a14'), c('12301e'), c('1c4428')], 10), 0, 200)
    r = np.random.default_rng(12)
    for layer, (col, sp, yb) in enumerate(((c('163a22'), 0.3, 150), (c('1e5030'), 0.6, 168))):
        for i in range(9):
            x = (i * 26 + r.random() * 10 - scroll * sp) % 240 - 30
            rect(img, x + 8, yb - 60, x + 12, yb + 10, c('2a1c12') if layer else c('1c140e'))
            ellipse(img, x + 10, yb - 62, 18, 10, col); ellipse(img, x + 4, yb - 56, 10, 7, col * 1.15)
    for i in range(10):   # 햇빛 반점
        x = (i * 23 + t * 5) % W; y = 120 + (i * 37) % 40
        if math.sin(t * 2 + i) > 0.3: put(img, x, y, c('b8e070'))
    rect(img, 0, 172, W, 200, c('3a2414')); rect(img, 0, 172, W, 173, c('5a3a1c'))
    for i in range(14):
        x = (i * 17 - scroll) % W; put(img, x, 176 + i % 3 * 2, c('6a4422'))

def s4(ctx):  # 22~29: 열대 숲의 잎꾼개미 행렬 → 마지막 저울
    img, u, t = ctx.img, ctx.u, ctx.t
    if u < 3.0:
        forest(img, t, t * 10)
        # 땅과 나뭇가지 위 개미 행렬(잎 조각)
        marching(img, t, 176, 7, 20, s=3.0, carry=c('6ad040'), seed=4)
        # 가지 위 줄
        line(img, 0, 128, W, 120, c('3a2414'), 3)
        r = np.random.default_rng(6)
        for i in range(10):
            q = ((t * 0.12 + i / 10) % 1); x = W - q * W; y = 128 - (8 * (1 - q))
            ant(img, x, y - 1, 1.2, t * 3 + i, True)
        ctx.text(ctx.TX['l_trop'], 140, (184, 255, 60), center=False, x=14)
        ctx.text('61%', 156, (184, 255, 60), 2, center=False, x=14)
    else:
        w = u - 3.0
        scale_scene(ctx, t, 0.30 + 0.02 * math.sin(t * 2), 108, pour=True)
        def rf(im, x, y): pass
        ends_x = 90 + 52 * math.cos(0.3)
        ends_y = 108 - 52 * math.sin(0.3)
        for (rows, dx, dy) in [(ELE, -12, -8), (DEER, 2, -7), (BIRD, -4, -13), (BIRD, 6, -14), (DEER, -9, -15)]:
            sprite(img, rows, PAL, ends_x + dx, ends_y + 24 + dy, 1)
        marching(img, t, 176, 10, 26, s=1.4, seed=11)
        ctx.text(ctx.TX['l_ants'], (108 + 52 * math.sin(0.3) + 33) * 1.5, (255, 138, 42), center=False, x=(90 - 52 * math.cos(0.3)) * 1.5 - text_w(ctx.TX['l_ants']) / 2)

SCENES = [(4.0, 10.0, s1), (10.0, 16.0, s2), (16.0, 22.0, s3), (22.0, 29.0, s4)]
THUMB_T = 2.0

SRC_EN = ['Schultheiss et al. 2022, PNAS: The abundance, biomass, and distribution of ants on Earth (20 quadrillion, 12 Mt dry carbon)',
          'Bar-On, Phillips & Milo 2018, PNAS: The biomass distribution on Earth (wild mammals 0.007, wild birds 0.002, humans 0.06 Gt C)',
          'UN World Population Prospects 2024: about 8.2 billion people']
SRC_KO = ['Schultheiss 외 2022, PNAS: 지구 개미의 수·생물량·분포 (약 2경 마리, 건조 탄소 1,200만 톤)',
          'Bar-On 외 2018, PNAS: 지구 생물량 분포 (야생 포유류 700만, 야생 조류 200만, 사람 6,000만 톤 탄소)',
          'UN 세계인구전망 2024: 약 82억 명']
META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'series': 'What If', 'ep': N,
        'title': 'How many ants are on Earth? 20 quadrillion on a scale',
        'hook': 'All 20 quadrillion ants on Earth hold about 12 million metric tons of carbon, more than all wild birds and wild mammals combined.',
        'body': [f'[Count] A 2022 PNAS study pooled 489 studies from every continent: at least 20 quadrillion ants, about {PER_PERSON / 1e6:.1f} million per person.',
                 '[Weight] Biomass is measured as dry carbon: ants hold about 12 million metric tons. Wild mammals (7) and wild birds (2) total about 9 million tons.',
                 '[Humans] People hold about 60 million tons, so ants equal about one fifth of human biomass. Most ants live in tropical forests and savannas.',
                 'Simplified for a short video; visuals made with code for explanation.'],
        'extra_tags': ['how many ants are on earth', 'ant biomass', 'ants', '20 quadrillion ants', 'ants vs humans',
                       'ant facts', 'insects', 'biomass', 'biology'],
        'sources': SRC_EN,
        'next': 'What If #41: You climbed Olympus Mons on Mars', 'bonus': 'The count is conservative: tree-dwelling and underground ants are hard to sample.',
        'question': 'How many ants do you think live near you?'},
 'ko': {'channel': 'whatif_ko', 'series': '만약에', 'ep': N,
        'title': '지구의 개미를 다 저울에 올리면? 탄소 1,200만 톤',
        'hook': '지구의 개미 약 2경 마리는 탄소만 약 1,200만 톤, 야생 새와 야생 포유류를 다 합친 것보다 무거워요.',
        'body': [f'[수] 2022년 PNAS 연구는 모든 대륙의 연구 489건을 모아 최소 2경 마리로 계산했어요. 사람 1명당 약 {PER_PERSON / 1e4:.0f}만 마리.',
                 '[무게] 생물량은 말린 탄소 무게로 재요. 개미는 약 1,200만 톤, 야생 포유류(700만)와 야생 조류(200만)는 합쳐 약 900만 톤.',
                 '[사람] 사람은 약 6,000만 톤이라 개미는 사람의 약 5분의 1. 개미는 대부분 열대 숲과 사바나에 살아요.',
                 '짧은 영상을 위해 단순화했어요. 그림은 설명용으로 코드로 만들었어요.'],
        'extra_tags': ['개미', '지구 개미 수', '개미 무게', '생물량', '곤충', '과학상식', '생물', '자연 다큐'],
        'sources': SRC_KO,
        'next': '만약에 #41 화성 올림푸스산에 오르면?', 'bonus': '나무 위·땅속 개미는 세기 어려워서 실제로는 더 많을 수 있어요.',
        'question': '우리 집 근처엔 개미가 몇 마리나 살까요?'},
}
