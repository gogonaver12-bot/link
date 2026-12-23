"""만약에 #27 — 화성 탐사차를 실시간으로 운전하면? / What if you drove a Mars rover live?"""
import math, numpy as np
from whatif_core import *
from kit2430 import *

N = 27
C_KMS = 299792.458
D_MIN = 54.6e6; D_MAX = 401e6                     # 지구-화성 거리 km (NASA 화성 자료: 이론상 최소 54.6 / 최대 401.4 백만 km; 2003년 실제 접근은 55.8 백만 km)
T_MIN = D_MIN / C_KMS / 60; T_MAX = D_MAX / C_KMS / 60   # 3.04분 / 22.3분
RT_MAX = 2 * T_MAX                                # 왕복 44.6분
V_MH = 152.0                                      # 퍼서비어런스 최고 속도 시속 152 m(약 0.1 mph, NASA)
V_MPH = V_MH / 1609.344
ROLL_M = V_MH * RT_MAX / 60                       # 왕복 기다리는 동안 굴러가는 거리 약 113 m
ROLL_FT = ROLL_M / 0.3048
FACTS = {'oneway_min_min': T_MIN, 'oneway_max_min': T_MAX, 'roundtrip_max_min': RT_MAX, 'rover_top_m_per_h': V_MH, 'rover_top_mph': V_MPH,
         'roll_during_roundtrip_m': ROLL_M, 'roll_ft': ROLL_FT}
CHECKS = [f'54.6 million km / 299,792 km/s = {D_MIN / C_KMS:.0f} s = {T_MIN:.2f} min one way',
          f'401 million km / 299,792 km/s = {D_MAX / C_KMS:.0f} s = {T_MAX:.1f} min one way; round trip {RT_MAX:.1f} min',
          f'Perseverance top speed 152 m/h = {V_MPH:.3f} mph; in {RT_MAX:.1f} min it rolls 152*{RT_MAX:.1f}/60 = {ROLL_M:.0f} m = {ROLL_FT:.0f} ft (a US football field is 100 yd = 91.4 m)']

TX = {
 'en': dict(h1='Drive a Mars', h2='rover live?', b1=f'Every command takes {T_MIN:.0f} to {T_MAX:.0f} min', b2='just to reach Mars', next='25-hour day?',
            s1a=f'{T_MIN:.0f} to {T_MAX:.0f} min', s1b='One way, at the speed of light', s1c='depends on where the planets are', s1d='{m} min',
            s2a='STOP!', s2b=f'Your STOP takes up to {T_MAX:.0f} min', s2c=f'and the video is {T_MAX:.0f} min old', s2l='YOUR SCREEN', s2r='MARS, RIGHT NOW', s2s='signal',
            s3a=f'Wait {RT_MAX:.0f} minutes', s3b='At top speed (0.1 mph) it rolls', s3c=f'{ROLL_FT:.0f} ft, over a football field', s3d='{v} ft',
            s4a='Self-driving', s4b='So NASA sends a plan once a day', s4c='and the rover steers itself'),
 'ko': dict(h1='화성 탐사차를', h2='실시간 운전?', b1=f'명령 하나가 화성까지 {T_MIN:.0f}~{T_MAX:.0f}분', b2='빛의 속도로 가도 그래요', next='하루가 25시간?',
            s1a=f'{T_MIN:.0f}분~{T_MAX:.0f}분', s1b='빛의 속도로 가는 편도 시간', s1c='두 행성의 위치에 따라 달라요', s1d='{m}분',
            s2a='멈춰!', s2b=f'정지 명령이 닿는 데 최대 {T_MAX:.0f}분', s2c=f'보이는 화면도 {T_MAX:.0f}분 전 모습', s2l='내 화면', s2r='지금 화성', s2s='신호',
            s3a=f'왕복 {RT_MAX:.0f}분', s3b='최고 속도 시속 152m로 가도', s3c=f'그동안 약 {ROLL_M:.0f}m를 굴러가요', s3d='{v}m',
            s4a='스스로 운전', s4b='하루치 계획만 보내면', s4c='탐사차가 알아서 피해 가요'),
}

def hook_art(ctx):
    img, th = ctx.img, ctx.th
    sc = th * 14
    mars_ground(img, th, 200, scroll=sc)
    stars(img, th, 30, seed=1, ymax=120)
    # 낭떠러지(오른쪽) + 탐사차가 다가감(반복: 4초 주기)
    edge = 150
    for x in range(edge, W):
        rect(img, x, 200, x + 1, H, c('1a0804'))
    poly(img, [(edge, 200), (edge + 6, 210), (edge + 2, 236), (edge + 8, H), (edge, H)], MARSR[1])
    line(img, edge, 200, edge + 6, 210, MARSR[4])
    k = (th % 4) / 4
    rx = 60 + 40 * math.sin(k * math.pi)
    rover(img, rx, 236, 1, th, th)
    # 신호 점선(위로)
    for i in range(5):
        y = 190 - ((th * 40 + i * 14) % 70)
        rect(img, rx + 8, y, rx + 11, y + 3, c('7ae8ff') if i % 2 else c('ffffff'))

def cta_art(ctx):
    img, th = ctx.img, ctx.th
    space_bg(img, th, 0.0); stars(img, th, 40, seed=2)
    cx, cy, R = 90, 200, 50
    clock(img, cx, cy, R, 25, hand=th * 1.2, hand2=th * 0.1)

ORB_E, ORB_M = 44, 68
def s1(ctx):
    img, u = ctx.img, ctx.u
    space_bg(img, ctx.t, 0.3)
    cx, cy = 90, 178
    sun(img, cx, cy, 9, ctx.t)
    ring(img, cx, cy, ORB_E, c('2a4a8a'), 3); ring(img, cx, cy, ORB_M, c('6a3a2a'), 3)
    ae = 0.0 + ctx.t * 0.55; am = ae + math.pi * ease((u - 0.3) / 4.4)   # 가장 가까움 → 가장 멂
    ex, ey = cx + ORB_E * math.cos(ae), cy + ORB_E * math.sin(ae) * 0.9
    mx, my = cx + ORB_M * math.cos(am), cy + ORB_M * math.sin(am) * 0.9
    phi = (am - ae) % (2 * math.pi)
    D = D_MIN + (D_MAX - D_MIN) * (1 - math.cos(phi)) / 2
    tmin = D / C_KMS / 60
    # 빛 신호 점: 지구 → 화성 반복
    for k in range(5):
        f = ((ctx.t * 1.6) + k / 5) % 1
        x, y = ex + (mx - ex) * f, ey + (my - ey) * f
        if math.hypot(x - cx, y - cy) > 11: rect(img, x - 1, y - 1, x + 2, y + 2, c('7ae8ff'))
    globe(img, ex, ey, 7, ctx.t * 80, clouds=False, t=ctx.t)
    disc(img, mx, my, 5, MARSR)
    ctx.text(ctx.TX['s1a'], 40, GOLD, 2)
    ctx.text(ctx.tx('s1d', m=f'{tmin:.1f}'), 92, CYAN)
    ctx.text('Earth' if ctx.L == 'en' else '지구', ey * 1.5 + 12, (120, 200, 255), center=False, x=ex * 1.5 - 16)
    ctx.text('Mars' if ctx.L == 'en' else '화성', my * 1.5 + 10, ORANGE, center=False, x=mx * 1.5 - 14)
    ctx.text(ctx.TX['s1b'], 384); ctx.text(ctx.TX['s1c'], 404, CYAN)

def panel(img, x0, y0, x1, y1, t, rx, crash=0.0, scroll=0.0):
    sub = np.zeros((H, W, 3))
    mars_ground(sub, t, y0 + (y1 - y0) * 0.55, scroll=scroll, seed=7)
    # 바위
    bx = x0 + (x1 - x0) * 0.78
    by = y0 + (y1 - y0) * 0.86
    poly(sub, [(bx - 10, by), (bx - 7, by - 12), (bx + 2, by - 16), (bx + 10, by - 8), (bx + 11, by)], MARSR[2], outline=OUT)
    poly(sub, [(bx - 6, by - 11), (bx + 2, by - 15), (bx + 5, by - 10)], MARSR[4])
    rover(sub, rx, by + 1, 1, t, t)
    if crash > 0:
        for k in range(10):
            a = k * 0.63 + crash; d = crash * 14
            rect(sub, bx - 12 + d * math.cos(a), by - 10 + d * math.sin(a) * 0.6, bx - 10 + d * math.cos(a), by - 8 + d * math.sin(a) * 0.6, MARSR[4])
    img[y0:y1, x0:x1] = sub[y0:y1, x0:x1]
    m = (XX >= x0) & (XX < x1) & (YY >= y0) & (YY < y1)
    edge_of(img, m, c('8a9ac8')); outline_out(img, m, OUT)

def s2(ctx):
    img, u = ctx.img, ctx.u
    vgrad(img, smooth_cols([c('10142a'), c('181e3a'), c('20284a')], 10), 0, H)
    # 위: 내 화면(지난 모습, 아직 바위에서 멂) / 아래: 지금 화성(바위에 거의 닿음)
    p1x = 30 + 10 * math.sin(ctx.t * 1.5)
    real = 60 + min(1, u / 4.5) * 50
    panel(img, 10, 78, 170, 146, ctx.t, p1x, 0, ctx.t * 6)
    panel(img, 10, 176, 170, 244, ctx.t, real, max(0, (u - 4.5) * 3) if u > 4.5 else 0, ctx.t * 6)
    # REC 점멸
    if int(ctx.t * 2) % 2 == 0: ellipse(img, 163, 84, 2, 2, c('ff3030'))
    # 신호 진행 막대
    f = min(1, u / 4.5)
    rect(img, 20, 150, 160, 155, c('1a2040')); rect(img, 20, 150, 20 + 140 * f, 155, c('7ae8ff'))
    if f < 1: rect(img, 18 + 140 * f, 149, 22 + 140 * f, 156, c('ffffff'))
    outline_out(img, (XX >= 20) & (XX < 160) & (YY >= 150) & (YY < 155), OUT)
    # 빨간 STOP 버튼(눌림)
    press = 1 if (u % 1) < 0.15 else 0
    ellipse(img, 154, 46, 12, 7, c('8a1010')); ellipse(img, 154, 42 + press * 3, 12, 7, c('ff3030'), outline=OUT)
    ellipse(img, 150, 40 + press * 3, 4, 2, c('ff9a9a'))
    ctx.text(ctx.TX['s2a'], 34, RED, 2)
    ctx.text(ctx.TX['s2l'], 81 * 1.5, WHITE, center=False, x=16 * 1.5)
    ctx.text(ctx.TX['s2r'], 179 * 1.5, ORANGE, center=False, x=16 * 1.5)
    ctx.text(f"{ctx.TX['s2s']} {f * T_MAX:4.1f}/{T_MAX:.1f}" + (' min' if ctx.L == 'en' else '분'), 157 * 1.5, CYAN)
    ctx.text(ctx.TX['s2b'], 384); ctx.text(ctx.TX['s2c'], 404, GOLD)

def s3(ctx):
    img, u = ctx.img, ctx.u
    f = ease(u / 5.6)
    dist_m = ROLL_M * f
    scr = dist_m * 1.6 + u * 5
    mars_ground(img, ctx.t, 190, scroll=scr)
    stars(img, ctx.t, 30, seed=3, ymax=110)
    # 자(눈금) — 10 m마다
    y = 236
    rect(img, 0, y, W, y + 4, c('f4f0e0')); rect(img, 0, y + 3, W, y + 4, c('a8a090'))
    off = scr % 16
    for k in range(-1, W // 16 + 2):
        x = k * 16 - off
        rect(img, x, y - 3, x + 1, y + 4, OUT)
    rover(img, 70, 230, 1, ctx.t, ctx.t)
    # 바퀴 자국
    for x in range(0, 50, 3): put(img, x, 231, MARSR[1])
    # 시계(기다리는 시간)
    clock(img, 150, 120, 16, 12, hand=2 * math.pi * f * RT_MAX / 60 * 0 + ctx.t * 2, hand2=2 * math.pi * f * RT_MAX / 60)
    v = dist_m / 0.3048 if ctx.L == 'en' else dist_m
    ctx.text(ctx.TX['s3a'], 40, GOLD, 2)
    ctx.text(ctx.tx('s3d', v=f'{v:,.0f}'), 92, CYAN)
    ctx.text(f'{f * RT_MAX:.0f}' + (' min' if ctx.L == 'en' else '분'), 146 * 1.5, WHITE, center=False, x=150 * 1.5 - 18)
    ctx.text(ctx.TX['s3b'], 384); ctx.text(ctx.TX['s3c'], 404, GOLD)

ROCKS = [(40, 186), (92, 200), (60, 136), (132, 162), (116, 110), (150, 212), (24, 102), (122, 80), (80, 222)]
def s4(ctx):
    img, u = ctx.img, ctx.u
    vgrad(img, smooth_cols([MARSR[2], MARSR[3], MARSR[2]], 12), 0, H)
    r = np.random.default_rng(9)
    for k in range(160):
        x, y = r.random() * W, r.random() * H; sz = 1 + int(r.random() * 2)
        rect(img, x, y, x + sz, y + sz, MARSR[1] if k % 3 else MARSR[4])
    # 위에서 본 길: 바위 피해 가는 점선 경로
    for (x, y) in ROCKS:
        ellipse(img, x + 3, y + 3, 8, 5, MARSR[0])
        ellipse(img, x, y, 8, 6, MARSR[2], outline=OUT); ellipse(img, x - 2, y - 2, 4, 3, MARSR[3]); ellipse(img, x - 3, y - 3, 1.5, 1, MARSR[4])
    path = [(20, 236), (30, 212), (62, 192), (66, 168), (96, 152), (100, 126), (136, 122), (166, 78)]
    tot = sum(math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(path, path[1:]))
    pr = ((u / 6.0) % 1) * tot
    s = 0; pos = path[0]
    for p, q in zip(path, path[1:]):
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        for i in range(0, int(L), 4):
            if s + i <= pr: put(img, p[0] + (q[0] - p[0]) * i / L, p[1] + (q[1] - p[1]) * i / L, c('7ae8ff'))
            else: put(img, p[0] + (q[0] - p[0]) * i / L, p[1] + (q[1] - p[1]) * i / L, c('8a4a2a'))
        if s <= pr <= s + L: pos = (p[0] + (q[0] - p[0]) * (pr - s) / L, p[1] + (q[1] - p[1]) * (pr - s) / L)
        s += L
    # 스캔 부채꼴 + 작은 탐사차 아이콘(위에서 본 모습)
    px, py = pos
    for k in range(-8, 9):
        a = -math.pi / 2.6 + k * 0.06 + 0.25 * math.sin(ctx.t * 4)
        for d in range(22, 50, 3): put(img, px + d * math.cos(a), py + d * math.sin(a), c('b8f0ff') if d % 6 else c('7ae8ff'))
    # 진행 방향으로 돌린 위에서 본 탐사차(2배)
    nxt = path[min(len(path) - 1, 1)]
    ang = math.atan2(-1, 0.4)
    for (p, q) in zip(path, path[1:]):
        pass
    k = 2.0
    def TP(dx, dy, w, h, col):
        rect(img, px + dx * k, py + dy * k, px + (dx + w) * k, py + (dy + h) * k, col)
    for (wx, wy) in ((-7, -6), (-7, -1), (-7, 4), (5, -6), (5, -1), (5, 4)):
        TP(wx, wy, 2, 3, c('1a1a20'))
    TP(-5, -7, 10, 13, c('e8e8ec')); TP(-5, 4, 10, 2, c('a8a8b4')); TP(-5, -7, 10, 1, c('ffffff'))
    TP(-3, -3, 6, 4, c('d8a030')); TP(-2, -3, 4, 1, c('ffd060'))
    TP(-4, 6, 8, 3, c('5a5a64')); TP(1, -10, 3, 3, c('2a3a5a')); TP(-3, -6, 2, 2, c('c8c8d0'))
    outline_out(img, (XX >= px - 5 * k) & (XX < px + 5 * k) & (YY >= py - 7 * k) & (YY < py + 6 * k), OUT)
    ctx.text(ctx.TX['s4a'], 40, GOLD, 2)
    ctx.text(ctx.TX['s4b'], 384); ctx.text(ctx.TX['s4c'], 404, CYAN)

SCENES = [(4, 10, s1), (10, 16, s2), (16, 22, s3), (22, 29, s4)]
SFX = [(4.0, 'beep', 1.0), (5.0, 'beep', 0.8), (6.0, 'beep', 0.8), (10.0, 'beep', 1.0), (11.0, 'beep', 1.0), (14.5, 'boom', 0.7), (16.0, 'whoosh', 0.7),
       (20.0, 'ding', 0.6), (22.0, 'rise', 0.8), (24.0, 'beep', 0.6), (26.0, 'beep', 0.6)]

SRC_EN = ['NASA Mars fact sheet: Earth-Mars distance ranges from about 54.6 million km (closest possible) to about 401 million km (farthest); light time = distance / 299,792 km/s',
          'NASA Mars 2020 rover components: Perseverance top speed just under 0.1 mph (152 m per hour) on flat hard ground',
          'NASA/JPL: Perseverance uses AutoNav and hazard cameras to choose its own path between daily command uplinks']
SRC_KO = ['NASA 화성 자료: 지구-화성 거리는 이론상 가장 가까울 때 약 5,460만 km ~ 가장 멀 때 약 4억 100만 km, 빛 시간 = 거리 ÷ 초속 299,792km',
          'NASA 퍼서비어런스 부품 소개: 평평하고 단단한 땅에서 최고 속도 시속 약 152m(약 0.1마일)',
          'NASA/JPL: 퍼서비어런스는 AutoNav와 위험 회피 카메라로 스스로 길을 고름']
META = {
 'en': {'channel': 'beatscience', 'lang': 'en', 'title': 'What if you drove a Mars rover live? 22-min lag', 'series': 'What If', 'ep': 27,
        'hook': 'Steering a rover on Mars with a joystick sounds fun, until every button press takes 3 to 22 minutes to arrive.',
        'body': [f'Radio travels at light speed, but Mars is 54.6 to 401 million km away: {T_MIN:.0f} to {T_MAX:.0f} minutes one way.', f'Round trip can hit about {RT_MAX:.0f} minutes. Even at its top speed (0.1 mph), Perseverance could roll about {ROLL_FT:.0f} ft in that time.',
                 'So NASA sends a plan once a day, and the rover picks its own safe path with its hazard cameras.', 'Simplified visuals for education. All art and music are made with code.'],
        'next': 'What If #28: What if a day were 25 hours?', 'bonus': 'In Oct 2026 Perseverance broke Opportunity’s off-world driving record of 28.06 miles.', 'question': 'Could you handle a 45-minute lag?',
        'extra_tags': ['mars rover', 'perseverance', 'signal delay'], 'sources': SRC_EN},
 'ko': {'channel': 'whatif_ko', 'title': '화성 탐사차 실시간 운전? 지연 22분', 'series': '만약에', 'ep': 27,
        'hook': '화성 탐사차를 조이스틱으로 몰면 재밌을 것 같지만, 버튼 한 번이 도착하는 데 3~22분이 걸려요.',
        'body': [f'전파는 빛의 속도지만 화성은 5,460만~4억 100만 km 떨어져 있어 편도 {T_MIN:.0f}~{T_MAX:.0f}분이에요.', f'왕복이면 최대 약 {RT_MAX:.0f}분. 최고 속도(시속 152m)로도 그동안 약 {ROLL_M:.0f}m를 가요.',
                 '그래서 NASA는 하루치 계획만 보내고, 탐사차가 카메라로 안전한 길을 스스로 골라요.', '이해를 돕기 위해 단순화한 그림입니다. 그림과 음악은 모두 코드로 만들었습니다.'],
        'next': '만약에 #28 하루가 25시간이면?', 'bonus': '2026년 10월 퍼서비어런스가 오퍼튜니티의 기록 45.16km를 넘어, 다른 천체에서 가장 멀리 달린 탐사차가 됐어요.', 'question': '45분 지연, 버틸 수 있을까요?',
        'extra_tags': ['화성탐사차', '퍼서비어런스'], 'sources': SRC_KO},
}
