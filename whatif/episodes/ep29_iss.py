"""만약에 #29 — 우주정거장에서 살면? / What if you lived on the ISS?"""
import math, numpy as np
from whatif_core import *
from kit2430 import *
from ep28_25hours import iss

N = 29
GM = 3.986004e14; RE = 6371e3
ALT = 420e3                                       # ISS 고도 보통 약 400~420 km
RO = RE + ALT
V = math.sqrt(GM / RO)                            # 7.66 km/s
V_KMH = V * 3.6
T_MIN = 2 * math.pi * RO / V / 60                 # 92.8분
LAPS = 1440 / T_MIN                               # 하루 15.5바퀴
G_FRAC = (RE / RO) ** 2                           # 약 88% (400 km면 89%)
NY_LA_KM = 3936.0; SE_BS_KM = 325.0               # 직선 거리
NY_LA_MIN = NY_LA_KM / V_KMH * 60                 # 8.6분
SE_BS_S = SE_BS_KM / V_KMH * 3600                 # 42초
FACTS = {'alt_km': ALT / 1000, 'speed_km_s': V / 1000, 'speed_kmh': V_KMH, 'speed_mph': V_KMH * MPH, 'period_min': T_MIN, 'laps_per_day': LAPS,
         'gravity_fraction': G_FRAC, 'ny_la_min': NY_LA_MIN, 'seoul_busan_s': SE_BS_S}
CHECKS = [f'v = sqrt(GM/r) = sqrt(3.986e14 / 6.791e6 m) = {V:.0f} m/s = {V_KMH:,.0f} km/h = {V_KMH * MPH:,.0f} mph',
          f'Period = 2*pi*r/v = {T_MIN:.1f} min; 1440/{T_MIN:.1f} = {LAPS:.1f} laps per day (NASA: about 16 sunrises a day)',
          f'Gravity at 420 km = (6371/6791)^2 = {G_FRAC:.3f} (at 400 km: {(RE / (RE + 400e3)) ** 2:.3f}) -> about 90%',
          f'New York-Los Angeles 3,936 km / {V_KMH:,.0f} km/h = {NY_LA_MIN:.1f} min; Seoul-Busan 325 km -> {SE_BS_S:.0f} s']
SPD_R = round(V_KMH, -2)

TX = {
 'en': dict(h1='What if you', h2='lived in orbit?', b1='The Sun would rise 16 times', b2=f'a day, at {round(V_KMH * MPH, -2):,.0f} mph', next='Ice sinks?',
            s1a=f'{round(V_KMH * MPH, -2):,.0f} mph', s1b=f'New York to LA in about {NY_LA_MIN:.0f} min', s1c='about 260 miles up',
            s2a='16 sunrises/day', s2b=f'One lap around Earth: {T_MIN:.0f} min', s2c=f'1,440 min ÷ {T_MIN:.0f} min ≈ {LAPS:.1f} laps', s2d='Sunrise #{n}',
            s3a=f'{G_FRAC * 100:.0f}% gravity', s3b=f'Gravity up there is still ~{G_FRAC * 100:.0f}%', s3c="You float because you're falling", s3d='too slow', s3e='orbit!',
            s4a='Up to 3% taller', s4b='Your spine stretches, but bones', s4c='lose 1-1.5% a month: gym 2 h/day', s4d='+{p}%'),
 'ko': dict(h1='우주정거장에서', h2='살면?', b1='하루에 해가 16번 떠요', b2=f'시속 {SPD_R:,.0f}km로 돌아요', next='가라앉는 얼음?',
            s1a=f'{SPD_R:,.0f}km/h', s1b=f'서울에서 부산까지 약 {SE_BS_S:.0f}초', s1c='높이 약 420km',
            s2a='하루 해돋이 16번', s2b=f'지구 한 바퀴에 {T_MIN:.0f}분', s2c=f'1,440분 ÷ {T_MIN:.0f}분 ≈ {LAPS:.1f}바퀴', s2d='해돋이 {n}번째',
            s3a=f'중력 약 {G_FRAC * 100:.0f}%', s3b=f'거기도 중력은 약 {G_FRAC * 100:.0f}%', s3c='계속 떨어지는 중이라 둥둥 떠요', s3d='느리면 떨어짐', s3e='궤도!',
            s4a='키 최대 3%', s4b='척추는 늘어나지만 뼈는', s4c='한 달에 1~1.5% 줄어요: 운동 2시간', s4d='+{p}%'),
}

ASTRO = ["....ooooo.....",
         "...owwwwwo....",
         "..owgggggwo...",
         "..owgbbbbwo...",
         "..owgbbbbwo...",
         "...owwwwwo....",
         "..oowwwwwoo...",
         ".owwwwwwwwwo..",
         "owwwrwwwwwwwo.",
         "owwowwbwwowwo.",
         "owwowwwwwowwo.",
         "oggo.wwww.ogo.",
         ".oo.owwwwo.o..",
         "....owwowwo...",
         "....owwowwo...",
         "....owwowwo...",
         "...oggo.oggo..",
         "...oooo.oooo.."]
ASTC = {'o': c('10121c'), 'w': c('eef0f6'), 'g': c('a8acb8'), 'b': c('2a4a8a'), 'r': c('e04040')}
def astronaut(img, x, y, s=2, stretch=1.0, tilt=0.0):
    rows = len(ASTRO)
    ct, st = math.cos(tilt), math.sin(tilt)
    for j, row in enumerate(ASTRO):
        jj = j * stretch if j > 6 else j
        for i, ch in enumerate(row):
            if ch == '.': continue
            col = ASTC[ch]
            if ch == 'b' and (i + j) % 3 == 0: col = c('6a8ad8')
            dx, dy = (i - 7) * s, (jj - 9) * s
            px, py = x + dx * ct - dy * st, y + dx * st + dy * ct
            rect(img, px, py, px + s + 0.6, py + s * (stretch if j > 6 else 1) + 0.6, col)

def earth_limb(img, t, cy=420, R=260, rot=0.0):
    globe(img, 90, cy, R, rot, t=t)

def hook_art(ctx):
    img, th = ctx.img, ctx.th
    space_bg(img, th, 0.0); stars(img, th, 40, seed=7)
    earth_limb(img, th, 430, 250, 40 + th * 6)
    # 해돋이: 지평선 끝이 2초마다 번쩍(16번/일을 빠르게)
    ph = (th % 2) / 2
    sx = 20 + 140 * ph
    glow_disc(img, sx, 186, 26, c('ffd890'), 0.5 * math.sin(ph * math.pi))
    for x in range(W):
        yy = 430 - math.sqrt(max(0, 250 ** 2 - (x - 90) ** 2))
        if abs(x - sx) < 40: put(img, x, yy - 1, mix(c('ffe0a0'), c('7ac8ff'), abs(x - sx) / 40))
    iss(img, 90 + 6 * math.sin(th * math.pi / 2), 140 + 3 * math.cos(th * math.pi / 2), th, 2)

def cta_art(ctx):
    from ep30_icesinks import glass, table
    img, th = ctx.img, ctx.th
    vgrad(img, smooth_cols([c('1a1e3a'), c('2a2e52'), c('3a3e68')], 12), 0, 254)
    table(img)
    ph = (max(0.0, th + 2.4) % 2.4) / 2.4
    glass(img, th, 124 + (250 - 24 - 124) * ease(ph / 0.7))

def s1(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t, 0.0)
    cx, cy, R = 90, 190, 62
    globe(img, cx, cy, R, 20 + ctx.t * 20, t=ctx.t)
    # 궤도 + 빠르게 도는 ISS(궤도 높이는 실제 비율보다 과장)
    ro = R * 1.22
    for k in range(0, 360, 6):
        a = math.radians(k); put(img, cx + ro * math.cos(a), cy + ro * 0.35 * math.sin(a), c('3a5a9a'))
    a = ctx.t * 2.2
    x, y = cx + ro * math.cos(a), cy + ro * 0.35 * math.sin(a)
    for k in range(1, 12):   # 꼬리
        aa = a - k * 0.06
        put(img, cx + ro * math.cos(aa), cy + ro * 0.35 * math.sin(aa), c('7ae8ff') if k < 6 else c('3a7aa8'))
    if math.sin(a) > -0.2 or math.hypot(x - cx, y - cy) > R:
        iss(img, x, y, ctx.t, 1)
    v = V_KMH * ease(u / 1.2)
    ctx.text(f'{round(v * MPH, -2):,.0f} mph' if ctx.L == 'en' else f'{round(v, -2):,.0f} km/h', 40, GOLD, 2)
    ctx.text(ctx.TX['s1c'], 92, CYAN)
    ctx.text(ctx.TX['s1b'], 384)

def s2(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t, 0.0)
    cx, cy, R = 100, 186, 50
    sun(img, 10, 186, 16, ctx.t)
    globe(img, cx, cy, R, 20 + ctx.t * 10, day_mode=None, t=ctx.t, light=(-1.0, 0.0, 0.25))
    # 밤쪽 어둡게
    X = XX + 0.5 - cx; Y = YY + 0.5 - cy; m = (X * X + Y * Y <= R * R) & (X > R * 0.15)
    img[m] = img[m] * 0.35
    ro = R + 16
    period = 5.6 / 16
    a = math.pi + (u / period) * 2 * math.pi       # 왼쪽(낮)부터 시작
    for k in range(0, 360, 8):
        aa = math.radians(k); put(img, cx + ro * math.cos(aa), cy + ro * math.sin(aa), c('3a5a9a'))
    x, y = cx + ro * math.cos(a), cy + ro * math.sin(a)
    # 밤→낮으로 넘어갈 때(위쪽 끝, a = 3π/2) 번쩍
    n = min(16, int((u / period) + 0.25))
    ph = ((a - 1.5 * math.pi) / (2 * math.pi)) % 1
    if ph < 0.12: glow_disc(img, cx, cy - ro, 14, c('ffe0a0'), 0.6 * (1 - ph / 0.12))
    iss(img, x, y, ctx.t, 1)
    ctx.text(ctx.TX['s2a'], 40, GOLD, 2)
    ctx.text(ctx.tx('s2d', n=max(1, n)), 92, CYAN)
    ctx.text(ctx.TX['s2b'], 384); ctx.text(ctx.TX['s2c'], 404, GOLD)

PATHS = {}
def s3(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t, 0.0)
    cx, cy, R = 84, 204, 40
    globe(img, cx, cy, R, 20 + ctx.t * 10, t=ctx.t)
    # 뉴턴의 대포: 산 꼭대기에서 쏜 공 3개(느림 → 떨어짐, 빠름 → 궤도)
    r0 = R + 16; px, py = cx, cy - r0
    poly(img, [(cx - 14, cy - R + 3), (cx, cy - r0 + 1), (cx + 14, cy - R + 3)], c('7a6a5a'), outline=OUT)
    poly(img, [(cx - 4, cy - r0 + 6), (cx, cy - r0 + 1), (cx + 4, cy - r0 + 6)], c('f0f0f0'))
    rect(img, cx - 2, cy - r0 - 2, cx + 5, cy - r0 + 1, c('3a3a44'))
    cyc = (u % 3.0) / 3.0
    cols = [c('ff5a5a'), c('ffa040'), c('7ae8ff')]
    for k, vv in enumerate((0.62, 0.86, 1.0)):
        pts = PATHS.get((k, R))
        if pts is None:
            pts = []; x, y = float(px), float(py); vx, vy = vv * 1.0, 0.0; GMp = r0 * 1.0
            for st in range(3000):
                dx, dy = x - cx, y - cy; r = math.hypot(dx, dy)
                if r < R + 0.5: break
                ax_, ay_ = -GMp * dx / r ** 3, -GMp * dy / r ** 3
                vx += ax_ * 0.5; vy += ay_ * 0.5; x += vx * 0.5; y += vy * 0.5; pts.append((x, y))
                if k == 2 and st > 50 and math.hypot(x - px, y - py) < 1.0: break
            PATHS[(k, R)] = pts
        L = 2 * math.pi * r0 * 2
        nshow = min(len(pts), int(L * cyc))
        for i in range(0, nshow, 3): rect(img, pts[i][0], pts[i][1], pts[i][0] + 1, pts[i][1] + 1, cols[k])
        if 0 < nshow:
            bx, by = pts[nshow - 1]
            ellipse(img, bx, by, 2.2, 2.2, cols[k], outline=OUT)
            if nshow >= len(pts) and k < 2:
                ellipse(img, bx, by, 3 + 2 * math.sin(ctx.t * 20), 3, c('ffffff'))
    # 둥둥 뜬 우주인(오른쪽 위)
    astronaut(img, 146, 112 + 3 * math.sin(ctx.t * 2), 1.4, 1.0, 0.3 * math.sin(ctx.t))
    ctx.text(ctx.TX['s3a'], 40, GOLD, 2)
    ctx.text(ctx.TX['s3b'], 384); ctx.text(ctx.TX['s3c'], 404, CYAN)

def module(img, t):
    """정거장 안: 원통 벽·손잡이·전선·창."""
    vgrad(img, smooth_cols([c('c8ccd4'), c('e8eaee'), c('c8ccd4')], 9), 0, H)
    for x in range(0, W, 30):
        rect(img, x, 70, x + 28, 240, c('d8dce4')); outline_out(img, (XX >= x) & (XX < x + 28) & (YY >= 70) & (YY < 240), c('9aa0ac'))
        rect(img, x + 4, 80, x + 24, 92, c('5a6a7a') if (x // 30) % 2 else c('e8c040'))
        for k in range(3):
            on = (int(t * 3) + k + x) % 4 != 0
            put(img, x + 6 + k * 4, 100, c('40ff80') if on else c('205030'))
    rect(img, 0, 60, W, 70, c('a8acb8'))
    rect(img, 0, 0, W, 60, c('2a2e3c'))
    for x in range(8, W, 34):
        rect(img, x, 56, x + 20, 59, c('fff4d0') if int(t * 2 + x) % 7 else c('c8c0a0'))
    rect(img, 0, 246, W, H, c('22263a')); rect(img, 0, 246, W, 248, c('8a90a0'))
    for x in range(0, W, 8): rect(img, x, 252, x + 1, H, c('2e3248'))
    for x in range(10, W, 40):
        rect(img, x, 249, x + 16, 251, c('e8a020'))
    # 동그란 창 + 밖에 지나가는 지구
    ellipse(img, 140, 150, 20, 20, c('5a6070'), outline=OUT)
    tmp = np.zeros_like(img); space_bg(tmp, t, 0.0)
    globe(tmp, 140 + 40 - ((t * 25) % 80), 190, 40, t * 40, t=t)
    m = ell_mask(140, 150, 16, 16); img[m] = tmp[m]
    ring(img, 140, 150, 16, c('dfe4ec'))
    # 늘어진 전선
    for x in range(0, W):
        put(img, x, 74 + 4 * math.sin(x * 0.08 + t), c('2a2a30'))

def s4(ctx):
    img, u = ctx.img, ctx.u
    module(img, ctx.t)
    g = ease((u - 0.5) / 3.0)
    st = 1 + 0.03 * g * 4                     # 그림에선 4배 과장
    ax, ay = 62, 172 + 4 * math.sin(ctx.t * 1.6)
    astronaut(img, ax, ay, 3, st, 0.08 * math.sin(ctx.t))
    # 키 자
    top = 110; bot = 238
    rect(img, 18, top, 24, bot, c('f4e8b0'))
    for k in range(0, bot - top, 6): rect(img, 18, top + k, 21 if k % 12 else 24, top + k + 1, OUT)
    outline_out(img, (XX >= 18) & (XX < 24) & (YY >= top) & (YY < bot), OUT)
    hy = ay - 9 * 3 - 2
    line(img, 16, hy, 50, hy, c('ff3030'))
    # 뼈 아이콘(조금씩 흐려짐)
    bx, by = 140, 220
    fade = 0.15 * ease((u - 1.5) / 3.0)
    bc = mix(c('f4f0e0'), c('a8a08a'), fade * 4)
    rect(img, bx - 14, by - 2, bx + 14, by + 3, bc)
    for sx in (-14, 14):
        ellipse(img, bx + sx, by - 3, 3.5, 3.5, bc); ellipse(img, bx + sx, by + 4, 3.5, 3.5, bc)
    outline_out(img, ((XX >= bx - 14) & (XX < bx + 14) & (YY >= by - 2) & (YY < by + 3)) | ell_mask(bx - 14, by - 3, 3.5, 3.5) | ell_mask(bx + 14, by - 3, 3.5, 3.5) | ell_mask(bx - 14, by + 4, 3.5, 3.5) | ell_mask(bx + 14, by + 4, 3.5, 3.5), OUT)
    ctx.text(ctx.TX['s4a'], 40, GOLD, 2)
    ctx.text(ctx.tx('s4d', p=f'{3 * g:.1f}'), (hy - 14) * 1.5, RED, center=False, x=54 * 1.5)
    if u > 1.5: ctx.text(f'-{1.5 * ease((u - 1.5) / 3.0):.1f}%/' + ('mo' if ctx.L == 'en' else '월'), (by + 12) * 1.5, (90, 80, 70), center=False, x=(bx - 22) * 1.5)
    ctx.text(ctx.TX['s4b'], 384); ctx.text(ctx.TX['s4c'], 404, GOLD)

SCENES = [(4, 10, s1), (10, 16, s2), (16, 22, s3), (22, 29, s4)]
SFX = [(4.0, 'whoosh', 1.0), (6.0, 'whoosh', 0.6), (10.0, 'ding', 0.6), (12.0, 'ding', 0.5), (14.0, 'ding', 0.5), (16.0, 'boom', 0.6), (19.0, 'boom', 0.5), (22.0, 'rise', 0.8), (25.0, 'beep', 0.5)]

SRC_EN = ['NASA ISS facts and figures: circles Earth about every 90 minutes, about 16 orbits and 16 sunrises a day (circular-orbit math at 420 km: 7.66 km/s = about 17,100 mph, 92.8 min)',
          'NASA: gravity at the station’s altitude is still about 90% of surface gravity; astronauts float because they are in free fall',
          'NASA: crew stature can increase by up to 3% (NASA HRP spinal elongation study); bones lose 1-1.5% of density per month (NASA HRP bone risk); crews average about 2 hours of exercise a day; water recovery reached 98% in 2023']
SRC_KO = ['NASA ISS 자료: 약 90분마다 지구 한 바퀴, 하루 약 16바퀴·해돋이 16번(고도 420km 원궤도 계산: 초속 7.66km, 92.8분)',
          'NASA: 정거장 높이에서도 중력은 지표의 약 90%, 우주인이 뜨는 건 계속 떨어지는(자유 낙하) 중이기 때문',
          'NASA 인체 연구: 키가 최대 3% 커지고, 뼈 밀도가 한 달에 1~1.5% 줄며, 하루 평균 약 2시간 운동, 물 재활용률 98%(2023)']
META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'title': 'What if you lived on the ISS? 16 sunrises a day', 'series': 'What If', 'ep': 29,
        'hook': 'Live on the International Space Station and the Sun rises 16 times a day, you grow taller, and you are falling the whole time.',
        'body': [f'The ISS circles about 260 miles up at about {round(V_KMH * MPH, -2):,.0f} mph: New York to LA in about {NY_LA_MIN:.0f} minutes.', f'One lap takes about {T_MIN:.0f} minutes, so you see about 16 sunrises every day.',
                 'Gravity there is still almost 90% (about 88%). You float because you are falling around Earth. Your spine stretches up to 3%, but bones lose 1-1.5% a month, so crews exercise about 2 hours a day.', 'Simplified visuals for education. All art and music are made with code.'],
        'next': 'What If #30: What if ice sank instead of floating?', 'bonus': 'The station recycles about 98% of its water, including sweat and urine.', 'question': 'Could you sleep with 16 sunrises a day?',
        'extra_tags': ['ISS', 'space station', 'astronaut life'], 'sources': SRC_EN},
 'ko': {'channel': 'whatif_ko', 'title': '우주정거장에서 살면? 해가 하루 16번', 'series': '만약에', 'ep': 29,
        'hook': '국제우주정거장에서 살면 해가 하루에 16번 뜨고, 키가 크고, 사실은 내내 떨어지는 중이에요.',
        'body': [f'ISS는 약 420km 높이에서 시속 약 {SPD_R:,.0f}km로 돌아요. 서울에서 부산까지 약 {SE_BS_S:.0f}초.', f'한 바퀴에 약 {T_MIN:.0f}분이라 하루에 해돋이를 약 16번 봐요.',
                 '거기도 중력은 약 90%(계산하면 88%). 지구 둘레로 계속 떨어지는 중이라 떠요. 척추가 늘어나 키가 최대 3% 크지만 뼈는 한 달에 1~1.5% 줄어 하루 약 2시간 운동해요.', '이해를 돕기 위해 단순화한 그림입니다. 그림과 음악은 모두 코드로 만들었습니다.'],
        'next': '만약에 #30 얼음이 물에 가라앉으면?', 'bonus': '정거장은 땀과 소변까지 물의 약 98%를 재활용해요.', 'question': '해가 16번 뜨면 잠을 잘 수 있을까요?',
        'extra_tags': ['우주정거장', 'ISS'], 'sources': SRC_KO},
}
