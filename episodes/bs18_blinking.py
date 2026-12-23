"""#18 눈 깜빡임은 하루 몇 번? — 장면 모듈.
과학: 어른 자발 깜빡임 약 15~20회/분(개인차 큼) → 깨어 있는 16시간 × 60분 = 14,400~19,200회.
한 번 깜빡이는 눈꺼풀 움직임 0.1~0.4초. 눈꺼풀이 눈물막을 각막 위에 고르게 펴 바름.
Nakano 외 2013(PNAS): 눈 적시는 데 필요한 것보다 더 자주 깜빡이고, 영상 속 장면이 끊기는 틈에 맞춰 깜빡이며,
그 순간 배측 주의 네트워크(집중 회로: 전두안구영역·두정엽 고랑)는 잠잠해지고 디폴트 모드 네트워크(멍때림 회로:
안쪽 전전두엽·뒤쪽 띠이랑/쐐기앞소엽·모이랑·옆 측두엽)가 잠깐 켜짐.
"""
import math, numpy as np
from bsx import *
from bsx import _box
from _kitE import *

IRIS = ('#86ccef', '#1f5d93')
GOLD = C('#ffc94a'); CYAN = C('#6fd6ff'); ORANGE = C('#ff9a3d'); DMN = C('#7fe0ff'); DAN = C('#ffb347')


# ---------------------------------------------------------------- 공통
def big_eye(cv, cam, t, close, w=520, look=(0, 0), wet=1.0, brows=True):
    x, y = cam.p(0, 0); ww = cam.s(w)
    eye_skin(cv, x, y, ww, brows=brows)
    eye_front(cv, x, y, ww, close=close, t=t, look=look, iris=IRIS, wet=wet)
    return x, y, ww


def hook_counter(cv, val, x, y, size, a=1.0, plus=False):
    txt = f'{int(val):,}' + ('+' if plus else '')
    gtext(cv, txt, x, y, size, col=(1.0, 0.9, 0.25), glow=(1.0, 0.65, 0.1), gk=0.9, stroke=6, a=a)


def head_profile(cv, cam, a=0.55, col='#9fdcff'):
    """오른쪽을 보는 반투명 유리 머리(옆모습)."""
    pts = [(-40, -50, 120), (40, -50, 115), (-70, 30, 105), (70, 20, 100), (125, 60, 45), (148, 92, 26), (118, 140, 40), (60, 165, 48), (0, 150, 60)]
    soft_blob(cv, [(*cam.p(x, y), cam.s(r * 0.62)) for x, y, r in pts], C(col), spec=0.9, rim=0.9, sss=0.0, a=a, soft=0.4)
    tube(cv, [cam.p(0, 170), cam.p(-15, 300)], cam.s(52), C(col), a=a * 0.8, spec=0.8, rim=0.8)
    # 눈(작게)
    ell(cv, *cam.p(110, 30), cam.s(14), cam.s(10), C('#ffffff'), a + 0.3, 0, 0.8, 0.3)
    sphere(cv, *cam.p(118, 30), cam.s(6), C('#245a90'), 1, 0.9, 0.3)


def screen(cv, x0, y0, x1, y1, t, cut_every=None, a=1.0, scene=None):
    """영상이 나오는 화면: 장면(하늘·언덕·움직이는 공)이 흘러감. cut_every면 장면이 바뀜."""
    panel(cv, x0 - 10, y0 - 10, x1 + 10, y1 + 10, 14, '#3a4250', '#14181f', a=a)
    B = _box(cv, x0, y0, x1, y1)
    if not B: return
    yy, xx = grid(B); u = (xx - x0) / max(1, (x1 - x0)); v = (yy - y0) / max(1, (y1 - y0))
    if scene is None: scene = int(t / cut_every) % 3 if cut_every else 0
    skies = [('#6fc3ff', '#d9f2ff', '#4caf50'), ('#ff9a5a', '#ffd9a0', '#8a5a3a'), ('#3a2a7a', '#9a7ad9', '#2a6a8a')][scene]
    col = C(skies[0])[None, None] * (1 - v[..., None]) + C(skies[1])[None, None] * v[..., None]
    hill = 0.68 + 0.08 * np.sin(u * 7 + t * 1.6) + 0.04 * np.sin(u * 17 - t * 2.3)
    hm = np.clip((v - hill) * 60, 0, 1)[..., None]
    col = col * (1 - hm) + C(skies[2])[None, None] * (0.8 + 0.2 * v[..., None]) * hm
    bx = x0 + (x1 - x0) * (0.5 + 0.35 * math.sin(t * 2.2)); by = y0 + (y1 - y0) * (0.45 - 0.25 * abs(math.sin(t * 4.4)))
    d = np.hypot(xx - bx, yy - by); r = (y1 - y0) * 0.1
    bm = np.clip((r - d) * 0.8, 0, 1)[..., None]
    col = col * (1 - bm) + C('#ffffff') * bm
    m = np.ones_like(u)[..., None] * a
    reg = cv[B[1]:B[3], B[0]:B[2]]; reg[:] = reg * (1 - m) + col * m
    reg += (np.exp(-((u - v * 0.4 - 0.25) / 0.05) ** 2) * 0.18 * a)[..., None]     # 유리 반사


# ---------------------------------------------------------------- 장면
def eye_blink_counter(c):
    """훅: 아래 2/3에 큰 눈이 빠르게 연속 깜빡 + 노란 카운터가 1만 넘게 치솟음."""
    sh = 2.0 * math.sin(c.t * 37)
    cam = cam_push(c.cv, c.u, 0.86, 0.98, cx=(0 + sh, 0), cy=(-40, -48), rot=(-0.03, 0.02))
    close = blink_at(c.t, 0.42, 0.3)
    big_eye(c.cv, cam, c.t, close, look=(0.15 * math.sin(c.t * 3), 0))
    v = 10000 * eout(min(1, c.u * 1.25))
    hook_counter(c.cv, v, 360, 492, 78, plus=c.u > 0.8)
    if close > 0.5: glow_dot(c.cv, 360, 492, 90, GOLD, 0.15)
    bloom(c.cv, 0.82, 9, 0.4); fin(c.cv, c.rng, vig=0.35)


def minute_timer_blinks(c):
    """1분 스톱워치가 돌고, 오른쪽에 깜빡일 때마다 눈 아이콘이 하나씩 톡톡 쌓임(17개) → '15~20번'."""
    cv = c.cv; t = c.t; u = c.u
    bgx(cv, '#10223a', '#050a12', glow='#2a5a8a', glow_xy=(0.35, 0.4), glow_r=0.8)
    bokeh(cv, 11, 10, c.T, C('#7fc8ff'), 0.06)
    cam = cam_push(cv, u, 0.95, 1.06, cx=(-10, 10), cy=(0, -5))
    sx, sy = cam.p(-190, 10); r = cam.s(150)
    tube(cv, [(sx, sy - r * 1.08), (sx, sy - r * 1.28)], r * 0.1, C('#9fb6c8'), spec=0.8)       # 꼭지
    sphere(cv, sx, sy - r * 1.32, r * 0.11, C('#c9dbe8'), 1, 0.9, 0.5)
    res = dial(cv, sx, sy, r, t, ticks=12)
    frac = min(1.0, eout(u * 1.05))
    if res: B, ang, d = res; sector(cv, B, ang, d, 0.0, frac * 0.999, '#4fb8e8', 0.45)
    hand(cv, sx, sy, r, frac, col='#e5483f', w=0.035)
    sphere(cv, sx, sy, r * 0.07, C('#e5483f'), 1, 0.8, 0.4)
    label(cv, '1분', sx, sy + r * 0.42, size=34, box=(0.1, 0.3, 0.5))
    n = int(17 * frac + 1e-6)
    for i in range(17):
        col_, row = i % 5, i // 5
        x, y = cam.p(15 + col_ * 64, -150 + row * 80)
        if i < n:
            age = frac * 17 - i
            s = cam.s(54) * (1 + 0.35 * math.exp(-age * 3) * math.sin(age * 10))
            eye_icon(cv, x, y, s, blink_curve(age * 0.25), iris=IRIS)
        else:
            ring(cv, x, y, cam.s(22), cam.s(22), C('#3a5a7a'), 0.5, 2)
    if u > 0.7:
        gtext(cv, '15~20번', *cam.p(178, 205), 46, col=(1, 0.9, 0.3), glow=(1, 0.6, 0.1), a=min(1, (u - 0.7) * 5))
    bloom(cv, 0.82, 9, 0.4); fin(cv, c.rng)


def day_clock_16h(c):
    """24시간 판: 아침 7시부터 깨어 있는 16시간(금빛)이 채워지고, 남은 8시간은 잠(남색·달)."""
    cv = c.cv; t = c.t; u = c.u
    bgx(cv, '#1a1830', '#06050d', glow='#4a3a7a', glow_xy=(0.5, 0.45), glow_r=0.75)
    cam = cam_push(cv, u, 1.08, 0.98, cx=(0, 0), cy=(10, 0), rot=(0.05, -0.02))
    x, y = cam.p(0, 0); r = cam.s(195)
    res = dial(cv, x, y, r, t, face_col='#eef4ff', rim_col='#3b3a7a', ticks=24)
    f0 = 7 / 24; fill = eout(min(1, u * 1.15)) * 16 / 24
    if res:
        B, ang, d = res
        sector(cv, B, ang, d, (f0 + 16 / 24) % 1, (f0 + 16 / 24) % 1 + 8 / 24 - 1e-4 if False else 1.0, '#26306a', 0.0)
        # 잠(23시~7시)
        for a0, a1 in (((23 / 24), 1.0), (0.0, 7 / 24)):
            sector(cv, B, ang, d, a0, a1 - 1e-4, '#2a3474', 0.75, 0.0, 0.86)
        sector(cv, B, ang, d, f0, f0 + fill, '#ffc23a', 0.8, 0.0, 0.86)
    # 해·달
    sa = (f0 + fill) * 2 * math.pi; srad = r * 1.18
    sphere(cv, x + math.sin(sa) * srad, y - math.cos(sa) * srad, r * 0.11, C('#ffd23a'), 1, 0.9, 0.6)
    glow_dot(cv, x + math.sin(sa) * srad, y - math.cos(sa) * srad, r * 0.16, GOLD, 0.5)
    ma = (3 / 24) * 2 * math.pi; mx, my = x + math.sin(ma) * r * 0.55, y - math.cos(ma) * r * 0.55
    sphere(cv, mx, my, r * 0.09, C('#dfe6ff'), 1, 0.7, 0.4)
    sphere(cv, mx + r * 0.045, my - r * 0.03, r * 0.075, C('#2a3474'), 1, 0.1, 0.0)
    hand(cv, x, y, r, f0 + fill, col='#30304a', w=0.035, L=0.8)
    sphere(cv, x, y, r * 0.06, C('#ff8a3d'), 1, 0.8, 0.4)
    hrs = int(round(16 * fill / (16 / 24)))
    gtext(cv, f'{hrs}시간', x, y + r * 0.42, 44, col=(0.15, 0.15, 0.3), stroke=0, a=1)
    label(cv, '16시간', x, y - r * 1.36 + 8, size=34, box=(0.85, 0.55, 0.1)) if u > 0.75 else None
    bloom(cv, 0.85, 9, 0.35); fin(cv, c.rng)


def counter_roll(c):
    """계산식 → 두 카운터가 굴러 올라가 14,400 ~ 19,200에 멈춤."""
    cv = c.cv; t = c.t; u = c.u
    bgx(cv, '#2a1408', '#070302', glow='#8a4a12', glow_xy=(0.5, 0.5), glow_r=0.8)
    bokeh(cv, 31, 12, c.T, C('#ffb860'), 0.07)
    cam = cam_push(cv, u, 0.92, 1.06, cx=(0, 0), cy=(0, 6))
    gtext(cv, '15~20 × 60분 × 16시간', *cam.p(0, -205), 40, col=(0.95, 0.92, 0.85), stroke=4, a=min(1, u * 5))
    e = eout(min(1, max(0, (u - 0.05) * 1.3)))
    for k, (tgt, yy) in enumerate(((14400, -70), (19200, 110))):
        x, y = cam.p(0, yy)
        panel(cv, x - cam.s(240), y - cam.s(68), x + cam.s(240), y + cam.s(68), cam.s(24), '#3a2414', '#140a04')
        v = tgt * e; jitter = (1 - e) * 6 * math.sin(t * 60 + k)
        gtext(cv, f'{int(v):,}', x - cam.s(20), y + jitter, cam.s(104), col=(1, 0.88, 0.3), glow=(1, 0.55, 0.1), gk=0.7, stroke=6)
        gtext(cv, '번', x + cam.s(185), y + cam.s(12), cam.s(46), col=(1, 1, 1), stroke=4)
        if e > 0.97:
            for j in range(3): sparkle(cv, x - cam.s(200) + j * cam.s(170), y - cam.s(60), cam.s(14), C('#fff0b0'), (0.5 + 0.5 * math.sin(t * 8 + j * 2)) ** 2)
    gtext(cv, '~', *cam.p(0, 20), cam.s(64), col=(1, 1, 1), stroke=4, a=e)
    bloom(cv, 0.8, 10, 0.5); fin(cv, c.rng)


def _buddy(cv, x, y, r, col, t, period, phase, mood='plain'):
    """눈 큰 반짝 캐릭터(사람마다 다른 깜빡임)."""
    hop = abs(math.sin(t * 3 + phase)) * r * 0.06
    sphere(cv, x, y - hop, r, C(col), 1, 0.6, 0.5, None, 0.35)
    cl = blink_at(t, period, phase)
    face(cv, x, y - hop - r * 0.08, r * 0.36, t, mood='plain', blink=1 - cl * 0.95, blush=0.6)


def people_compare(c):
    """사람마다: 세 캐릭터가 서로 다른 빠르기로 깜빡이고, 머리 위 막대가 깜빡일 때마다 쑥 올라감."""
    cv = c.cv; t = c.t; u = c.u
    bgx(cv, '#122a2a', '#040a0a', glow='#2a7a6a', glow_xy=(0.5, 0.35), glow_r=0.8)
    cam = cam_push(cv, u, 1.06, 0.97, cx=(-25, 25), cy=(10, 0))
    spec = [(-215, '#ffb38a', 1.6, 0.2), (0, '#9fd38a', 0.75, 0.5), (215, '#8ab8ff', 0.34, 0.1)]
    for x0, col, per, ph in spec:
        x, y = cam.p(x0, 125); r = cam.s(76)
        cnt = (t + ph) / per + 1
        h = cam.s(30 + 22 * min(cnt, 9))
        bx, by = cam.p(x0, 30)
        bar3d(cv, bx, by + cam.s(10), cam.s(40), h, '#ffd24a' if per < 0.5 else ('#ffe28a' if per < 1 else '#fff1c0'))
        _buddy(cv, x, y, r, col, t, per, ph)
        glow_dot(cv, x, y + r * 1.05, r * 0.9, C('#000000'), 0.0)
    if u > 0.3: label(cv, '차이', *cam.p(0, -210), size=34, box=(0.15, 0.45, 0.4))
    bloom(cv, 0.82, 9, 0.4); fin(cv, c.rng)


def eyelid_slowmo(c):
    """느린 화면: 눈꺼풀이 천천히 감겼다 뜸 + 아래 시간 막대(0~0.4초, 0.1~0.4초 구간 빛남)."""
    cv = c.cv; t = c.t; u = c.u
    cam = cam_push(cv, u, 0.78, 0.9, cx=(0, 0), cy=(40, 30))
    ph = min(1, u * 1.1)
    close = math.sin(math.pi * min(1, ph / 0.85)) ** 0.8 if ph < 0.85 else 0.0
    big_eye(cv, cam, t, close)
    # 시간 막대
    x0, x1, y = 110, 610, 488
    panel(cv, x0 - 18, y - 34, x1 + 18, y + 34, 22, '#1e2a3a', '#0b1018', a=0.92)
    seg0 = x0 + (x1 - x0) * 0.25
    cv[y - 8:y + 8, int(seg0):x1] = cv[y - 8:y + 8, int(seg0):x1] * 0.3 + C('#ffb43a') * 0.7
    cv[y - 3:y + 3, x0:int(seg0)] = cv[y - 3:y + 3, x0:int(seg0)] * 0.5 + C('#6a7a8a') * 0.5
    px = x0 + (x1 - x0) * ph
    glow_dot(cv, px, y, 10, C('#ffffff'), 1.0); sphere(cv, px, y, 9, C('#ffffff'), 1, 0.9, 0.4)
    for f_, tx in ((0.0, '0'), (0.25, '0.1'), (1.0, '0.4초')):
        gtext(cv, tx, x0 + (x1 - x0) * f_, y - 52, 28, col=(1, 1, 1), stroke=4)
    gtext(cv, '느리게 ×10', 600, 60, 30, col=(1, 0.85, 0.3), stroke=4, a=0.9 * (0.6 + 0.4 * math.sin(t * 6)))
    bloom(cv, 0.85, 9, 0.35); fin(cv, c.rng, vig=0.35)


def _film_overlay(cv, x, y, w, close, opening, t, dry):
    """eye_front 위에 덧칠: 감기는 동안엔 마른 얼룩(탁한 점), 뜨는 동안엔 눈꺼풀 가장자리 바로 밑에 파란 눈물띠가 따라오고
    지나간 자리는 촉촉한 막(옅은 파랑 + 흐르는 반사)."""
    a = w / 2; b = w * 0.33
    B = _box(cv, x - a, y - b * 1.1, x + a, y + b * 0.7)
    if not B: return
    yy, xx = grid(B); dx = (xx - x) / a; base = np.clip(1 - dx * dx, 0, 1)
    up_open = y - b * base ** 0.72 * (1 + 0.1 * dx); lo = y + b * 0.52 * base ** 0.9 * (1 - 0.06 * dx)
    up = up_open * (1 - close) + (lo - 0.5) * close
    em = (np.clip(yy - up, 0, 1) * np.clip(lo - yy, 0, 1) * (np.abs(dx) < 1))
    v = cv[B[1]:B[3], B[0]:B[2]]
    if dry > 0:   # 마른 얼룩(각막 위 탁한 반점)
        n = vnoise(v.shape[:2], max(8, int(b * 0.35)), 11)
        sp = np.clip((n - 0.5) * 5, 0, 1) * em * dry
        v[:] = v * (1 - 0.55 * sp[..., None]) + C("#cfae86") * (0.5 * sp[..., None])
    if opening > 0:
        dist = np.clip(yy - up, 0, None)
        band = np.exp(-((dist - b * 0.06) / (b * 0.06)) ** 2) * em
        v += (C('#7fe0ff') * (0.55 * band * opening)[..., None])
        v += (C('#ffffff') * (0.5 * np.exp(-((dist - b * 0.03) / (b * 0.018)) ** 2) * em * opening)[..., None])
        film = em * np.clip(dist / (b * 0.12), 0, 1) * opening
        v[:] = v * (1 - 0.06 * film[..., None]) + C('#9fe4ff') * (0.06 * film[..., None])
        sx = x + a * (-1.1 + 2.2 * ((t * 0.9) % 1))
        streak = np.exp(-(((xx - sx) - (yy - y) * 0.6) / (a * 0.05)) ** 2) * film
        v += (C('#ffffff') * (0.35 * streak)[..., None])


def eyelid_wiper_tearfilm(c):
    """초근접 정면: 윗눈꺼풀이 와이퍼처럼 내려왔다 올라감. 감기 전엔 각막에 마른 얼룩, 눈꺼풀이 올라가면서
    가장자리 바로 밑으로 파란 눈물띠가 따라 올라가며 눈 전체에 반짝이는 눈물막이 고르게 발림."""
    cv = c.cv; t = c.t; u = c.u
    cam = cam_push(cv, u, 1.1, 1.26, cx=(-20, 10), cy=(-30, -10), rot=(0.05, -0.03))
    x, y = cam.p(0, 0); ww = cam.s(560)
    cl_end, op_end = 0.38, 0.78
    if u < cl_end: close = ease(u / cl_end)
    elif u < op_end: close = 1 - ease((u - cl_end) / (op_end - cl_end))
    else: close = 0.0
    opening = 0.0 if u < cl_end else min(1.0, (u - cl_end) / 0.08)
    dry = 1.0 if u < cl_end else 0.0
    eye_skin(cv, x, y, ww, brows=False)
    eye_front(cv, x, y, ww, close=close, t=t, look=(0.05, 0.0), iris=IRIS, wet=0.25 if dry else 1.15)
    _film_overlay(cv, x, y, ww, close, opening, t, dry)
    # 눈꺼풀 가장자리 반짝이(눈물 방울이 밀려 퍼짐)
    if opening > 0 and close > 0.02:
        a_ = ww / 2; b_ = ww * 0.33
        for j in range(7):
            q = -0.75 + 1.5 * j / 6; base = 1 - q * q
            yo = y - b_ * base ** 0.72 * (1 + 0.1 * q); yl = y + b_ * 0.52 * base ** 0.9
            yu = yo * (1 - close) + yl * close
            sparkle(cv, x + q * a_, yu + b_ * 0.05, cam.s(10), C('#d8f6ff'), 0.7 * (0.6 + 0.4 * math.sin(t * 11 + j)))
    if u < cl_end - 0.05: label(cv, '마름', 600, 470, size=30, box=(0.55, 0.38, 0.2))
    elif u > cl_end + 0.12: label(cv, '눈물막', 590, 470, size=32, box=(0.15, 0.45, 0.7))
    bloom(cv, 0.82, 10, 0.45); fin(cv, c.rng, vig=0.4)


def _need_bars(c, surplus):
    cv = c.cv; t = c.t; u = c.u
    bgx(cv, '#0c1c2c', '#03070c', glow='#1f4f7a', glow_xy=(0.5, 0.55), glow_r=0.8)
    bokeh(cv, 51, 8, c.T, C('#80d0ff'), 0.06)
    if surplus: cam = cam_push(cv, u, 1.0, 0.92, cx=(30, 0), cy=(-30, -40))
    else: cam = cam_push(cv, u, 1.12, 1.02, cx=(-40, -10), cy=(10, -10))
    base = 215; line_h = 210
    gx0, gx1 = cam.p(-260, base)[0], cam.p(260, base)[0]
    tube(cv, [cam.p(-270, base + 14), cam.p(270, base + 14)], cam.s(4), C('#5a7a9a'), spec=0.3)
    # 필요한 만큼 선(점선)
    ly = cam.p(0, base - line_h)[1]
    for k in range(14):
        xa = gx0 + (gx1 - gx0) * k / 14; xb = xa + (gx1 - gx0) / 28
        tube(cv, [(xa, ly), (xb, ly)], cam.s(3.2), C('#9fe6ff'), spec=0.2)
    label(cv, '필요', cam.p(-250, base - line_h - 30)[0] + 30, ly - cam.s(30), size=30, box=(0.1, 0.45, 0.65))
    need_h = line_h * (eout(min(1, u * 1.4)) if not surplus else 1.0)
    real_h = (line_h * 0.92 * eout(min(1, u * 1.2))) if not surplus else line_h * (0.92 + 0.78 * eout(min(1, u * 1.3)))
    for x0, h, col, ir in ((-110, need_h, '#4fb8ff', ('#bfe6ff', '#3a7ab8')), (110, real_h, '#ffc23a', IRIS)):
        bx, by = cam.p(x0, base)
        bar3d(cv, bx, by, cam.s(96), cam.s(h), col)
        cl = blink_at(t, 0.5 if x0 > 0 else 1.1, 0.2)
        eye_icon(cv, bx, by - cam.s(h) - cam.s(52), cam.s(90), cl, iris=ir)
    if surplus and real_h > line_h:
        bx, by = cam.p(110, base)
        top = by - cam.s(real_h); y_line = ly
        B = _box(cv, bx - cam.s(52), top, bx + cam.s(52), y_line)
        if B:
            reg = cv[B[1]:B[3], B[0]:B[2]]; reg += C('#fff2a0') * (0.22 + 0.15 * math.sin(t * 9))
        for j in range(5):
            sparkle(cv, bx + cam.s(-40 + 20 * j), top + (y_line - top) * ((j * 0.37 + t * 0.8) % 1), cam.s(12), C('#fff6c0'), 0.8)
        if u > 0.35: label(cv, '더 자주', bx + cam.s(150), (top + y_line) / 2, size=32, box=(0.85, 0.45, 0.1))
    bloom(cv, 0.82, 9, 0.45); fin(cv, c.rng)


def tear_need_meter(c): _need_bars(c, False)
def blink_surplus(c): _need_bars(c, True)


def brain_scan_video(c):
    """2013년 연구: 스캐너 고리 속 뇌가 빛나며 오른쪽 화면의 영상을 봄(화면 속 장면이 흐름, 스캔 빛이 훑음)."""
    cv = c.cv; t = c.t; u = c.u
    bgx(cv, '#0b1426', '#03060c', glow='#2a3a7a', glow_xy=(0.35, 0.45), glow_r=0.8)
    bokeh(cv, 61, 8, c.T, C('#80b0ff'), 0.06)
    cam = cam_push(cv, u, 0.94, 1.04, cx=(10, 30), cy=(-5, -15))
    screen(cv, *[int(v) for v in (*cam.p(110, -110), *cam.p(335, 50))], t, cut_every=0.9)
    sx, sy = cam.p(110, -30); bx_, by_ = cam.p(-140, 0)
    poly(cv, [(sx, sy - cam.s(80)), (sx, sy + cam.s(80)), (bx_ + cam.s(60), by_ + cam.s(40)), (bx_ + cam.s(60), by_ - cam.s(40))], C('#9fd8ff'), a=0.07)
    # 스캐너 고리(뒤쪽 반)
    rx, ry = cam.s(190), cam.s(205)
    ring(cv, bx_, by_, rx, ry, C('#5a7aa8'), 0.5, cam.s(16))
    bc = Cam(cv, 0, 0, cam.z * 0.62); bc.cx = -((bx_ - 360) / bc.z); bc.cy = -((by_ - 275) / bc.z) + 0
    brain_side(cv, bc, t)
    for j, p in enumerate([(-60, -60), (30, -80), (100, -30), (-20, 40)]):
        node(cv, *bc.p(*p), bc.s(15), CYAN, 0.5 + 0.5 * math.sin(t * 5 + j * 2), t)
    ring(cv, bx_, by_, rx, ry, C('#cfe4ff'), 0.85, cam.s(6))
    ang = t * 2.2
    glow_dot(cv, bx_ + rx * math.cos(ang), by_ + ry * math.sin(ang), cam.s(12), CYAN, 1.0)
    yscan = by_ - ry * 0.9 + 2 * ry * 0.9 * ((t * 0.7) % 1)
    B = _box(cv, bx_ - rx, yscan - 10, bx_ + rx, yscan + 10)
    if B:
        yy, xx = grid(B); cv[B[1]:B[3], B[0]:B[2]] += CYAN * (np.exp(-((yy - yscan) / 3) ** 2) * 0.3 * (np.abs(xx - bx_) < rx * 0.95))[..., None]
    label(cv, '2013', *cam.p(222, -150), size=34, box=(0.2, 0.35, 0.7))
    bloom(cv, 0.8, 10, 0.5); fin(cv, c.rng)


def scene_break_blink(c):
    """필름이 흘러가다 장면 사이 끊긴 틈이 가운데 선을 지날 때 눈이 딱 감김."""
    cv = c.cv; t = c.t; u = c.u
    bgx(cv, '#1a1220', '#050307', glow='#5a2a6a', glow_xy=(0.5, 0.6), glow_r=0.8)
    cam = cam_push(cv, u, 1.0, 1.08, cx=(0, 0), cy=(0, 10))
    fw = 220; gap = 40; speed = 240
    off = -speed * c.t + 300
    ys = cam.p(0, 115)[1]; h = cam.s(150)
    panel(cv, -20, ys - h * 0.72, 740, ys + h * 0.72, 8, '#1c1c22', '#0c0c10')
    for k in range(-1, 6):
        xw = off + k * (fw + gap)
        x0, x1 = cam.p(xw - 400, 0)[0], cam.p(xw - 400 + fw, 0)[0]
        if x1 < 0 or x0 > 720: continue
        screen(cv, int(x0), int(ys - h / 2), int(x1), int(ys + h / 2), t * 0.7 + k * 3.1, scene=k % 3)
    for k in range(40):      # 구멍
        hx = (k * 34 + off) % 760 - 20
        for sg in (-1, 1):
            yy = ys + sg * h * 0.6; cv[int(yy - 5):int(yy + 5), int(max(0, hx)):int(max(0, min(720, hx + 16)))] = C('#e8e0d0') * 0.8
    # 가운데 선
    cv[int(ys - h * 0.75):int(ys + h * 0.75), 357:363] = cv[int(ys - h * 0.75):int(ys + h * 0.75), 357:363] * 0.3 + C('#ff5a5a') * 0.7
    # 틈이 선 근처인지
    near = 1e9
    for k in range(-1, 6):
        gx = cam.p(off + k * (fw + gap) - 400 + fw + gap / 2, 0)[0]; near = min(near, abs(gx - 360))
    cl = float(np.clip(1 - (near - cam.s(8)) / cam.s(30), 0, 1))
    ex, ey = cam.p(0, -120)
    ell(cv, ex, ey + cam.s(10), cam.s(200), cam.s(105), C('#efbfa5'), 1, 0, 0.25, 0.3, 0.4)
    eye_front(cv, ex, ey, cam.s(270), close=cl, iris=IRIS, lashes=True)
    if cl > 0.4: label(cv, '틈', *cam.p(0, 20), size=32, box=(0.85, 0.3, 0.3))
    bloom(cv, 0.82, 9, 0.4); fin(cv, c.rng)


DAN_N = [(-55, -80), (20, -88), (75, -70)]
DMN_N = [(-135, 5), (60, -25), (110, 5), (-20, 50)]


def attention_network_dim(c):
    """집중 회로(위쪽 앞·뒤 주황 점과 연결)가 깜빡임 순간 스르르 어두워짐."""
    cv = c.cv; t = c.t; u = c.u
    bgx(cv, '#0e1420', '#04060a', glow='#4a3418', glow_xy=(0.5, 0.35), glow_r=0.8)
    cam = cam_push(cv, u, 1.12, 1.25, cx=(-20, 0), cy=(-30, -40), rot=(-0.04, 0.0))
    brain_side(cv, cam, t, dim=0.15 + 0.3 * ease(u))
    k = 1.0 - 0.85 * ease((u - 0.25) / 0.55)
    P = [cam.p(*p) for p in DAN_N]
    for i in range(len(P) - 1): arc_link(cv, P[i], P[i + 1], DAN, k, lift=cam.s(30), t=t)
    for p in P: node(cv, *p, cam.s(14), DAN, k, t)
    if u > 0.15: label(cv, '집중', *cam.p(-10, -175), size=34, box=(0.75, 0.42, 0.1))
    ex, ey = 620, 470
    eye_icon(cv, ex, ey, 86, blink_curve((u - 0.25) * 1.2), iris=IRIS)
    bloom(cv, 0.8, 10, 0.5); fin(cv, c.rng)


def default_mode_glow(c):
    """멍때림 회로(앞 안쪽·뒤 안쪽·옆 아래 파란 점)가 하나씩 켜지며 서로 이어짐."""
    cv = c.cv; t = c.t; u = c.u
    bgx(cv, '#0a1626', '#03060c', glow='#1a4a7a', glow_xy=(0.5, 0.5), glow_r=0.8)
    cam = cam_push(cv, u, 1.05, 1.18, cx=(20, -10), cy=(10, 0), rot=(0.05, 0.02))
    brain_side(cv, cam, t, dim=0.35)
    P = [cam.p(*p) for p in DMN_N]
    on = [ease((u * 1.4 - i * 0.18) * 3) for i in range(len(P))]
    for i in range(len(P)):
        for j in range(i + 1, len(P)):
            k = min(on[i], on[j])
            if k > 0.05: arc_link(cv, P[i], P[j], DMN, k * 0.8, lift=cam.s(25 + 10 * (i + j)), t=t + i)
    for p, k in zip(P, on):
        if k > 0.01:
            node(cv, *p, cam.s(15), DMN, k, t)
            rings(cv, *p, t, DMN, n=2, rate=0.9, r0=cam.s(16), maxr=cam.s(70), w=3, k=0.45 * k)
    for p in DAN_N: node(cv, *cam.p(*p), cam.s(9), DAN * 0.5, 0.25, t)
    if u > 0.3: label(cv, '멍때림', *cam.p(-60, 135), size=32, box=(0.1, 0.4, 0.7))
    bloom(cv, 0.78, 10, 0.55); fin(cv, c.rng)


def blink_montage(c):
    """수많은 눈이 제각각 깜빡이고 카메라가 뒤로 빠지며 더 많은 눈 + '10,000+'."""
    cv = c.cv; t = c.t; u = c.u
    bgx(cv, '#2a1a12', '#080403', glow='#6a3a1a', glow_xy=(0.5, 0.5), glow_r=0.9)
    z = lerp(1.6, 0.75, ease(u)); cam = Cam(cv, 0, 0, z, rot=0.03 * math.sin(t))
    R = np.random.default_rng(5); sp = 92
    nx, ny = int(720 / (sp * z) / 2) + 2, int(550 / (sp * z) / 2) + 2
    for j in range(-ny, ny + 1):
        for i in range(-nx, nx + 1):
            x, y = cam.p(i * sp + (j % 2) * sp / 2, j * sp * 0.85)
            if x < -50 or x > 770 or y < -50 or y > 600: continue
            h = (i * 73856093 ^ j * 19349663) & 1023
            per = 0.6 + (h % 7) * 0.12; ph = (h % 97) / 97 * per
            irs = [IRIS, ('#a8d88a', '#3a7a2a'), ('#c79a6a', '#5a3a1a'), ('#9aa8c8', '#3a4a6a')][h % 4]
            eye_icon(cv, x, y, cam.s(70), blink_at(t, per, ph), iris=irs, skin=['#efbfa5', '#d9a07f', '#f3cdb6', '#b8835f'][h % 4])
    cv[:] = cv * 0.75
    hook_counter(cv, 10000 * eout(min(1, u * 1.3)), 360, 275, 96, plus=u > 0.75)
    bloom(cv, 0.85, 9, 0.45); fin(cv, c.rng)


def eye_brain_glow(c):
    """닦인 눈(촉촉한 반짝)과 그 위 쉬어 가는 뇌(잔잔한 파란 물결)가 빛줄기로 이어짐."""
    cv = c.cv; t = c.t; u = c.u
    cam = cam_push(cv, u, 0.7, 0.78, cx=(0, 0), cy=(-240, -230))
    close = blink_at(t, 1.6, 1.2, open_t=0.3)
    x, y, ww = big_eye(cv, cam, t, close, brows=False)
    cv[:150] = cv[:150] * np.linspace(0.25, 1, 150)[:, None, None]
    bc = Cam(cv, 0, 0, 0.42 + 0.03 * math.sin(t * 2)); bc.cy = 330 / 0.42
    bc = Cam(cv, 0, (275 - 110) / bc.z, bc.z)
    glow_dot(cv, 360, 110, 120, DMN, 0.07)
    brain_side(cv, bc, t)
    for p in DMN_N: node(cv, *bc.p(*p), bc.s(14), DMN, 0.7 + 0.3 * math.sin(t * 3), t)
    rings(cv, 360, 110, t, DMN, n=3, rate=0.6, r0=60, maxr=230, w=3, k=0.3)
    add_glow_line(cv, bez((360, 175), (330, 210), (360, y - ww * 0.3), 16), DMN, w=5, k=0.6)
    for j in range(4):
        sparkle(cv, x - ww * 0.3 + j * ww * 0.2, y - ww * 0.05 + 10 * math.sin(t * 2 + j), 14, C('#e8f8ff'), (0.5 + 0.5 * math.sin(t * 5 + j * 1.7)) ** 2)
    bloom(cv, 0.8, 10, 0.5); fin(cv, c.rng, vig=0.35)


def end(c):
    """끝: 귀여운 반짝 눈알 캐릭터가 통통 튀며 윙크(위 2/3)."""
    cv = c.cv; t = c.t
    bgx(cv, '#13284a', '#050a14', glow='#3a6aa8', glow_xy=(0.5, 0.3), glow_r=0.7)
    hop = abs(math.sin(t * 4.0)); land = (1 - hop) ** 4
    x = 360 + 6 * math.sin(t * 1.7); y = 190 - 34 * hop; r = 105
    glow_dot(cv, x, 312, 80, C('#000000'), 0.0)
    ell(cv, x, 318, r * 0.8 * (1 + 0.2 * land), r * 0.12, C('#000000'), 0.35, 0, 0, 0)
    sq = 1 - 0.1 * land
    sphere(cv, x, y + r * 0.1 * land, r, C('#fbf7f2'), 1, 0.8, 0.5, C('#9fd0ff'), 0.25, squash=sq)
    look = (0.25 * math.sin(t * 1.3), 0.15 * math.sin(t * 0.9))
    ix, iy = x + look[0] * r * 0.4, y + look[1] * r * 0.3
    sphere(cv, ix, iy, r * 0.52, C('#4aa8e0'), 1, 0.7, 0.3)
    B = _box(cv, ix - r * 0.52, iy - r * 0.52, ix + r * 0.52, iy + r * 0.52)
    if B:
        yy, xx = grid(B); d = np.hypot(xx - ix, yy - iy) / (r * 0.52); th = np.arctan2(yy - iy, xx - ix)
        fib = (0.5 + 0.5 * np.sin(th * 36)) * (d < 0.95) * (d > 0.4)
        cv[B[1]:B[3], B[0]:B[2]] *= (1 - 0.15 * fib)[..., None]
    sphere(cv, ix, iy, r * 0.24, C('#0a0e16'), 1, 0.9, 0.2)
    glow_dot(cv, ix - r * 0.18, iy - r * 0.2, r * 0.09, C('#ffffff'), 1.2)
    glow_dot(cv, ix + r * 0.14, iy + r * 0.12, r * 0.04, C('#ffffff'), 0.8)
    wink = blink_at(t, 2.4, 0.4, close_t=0.1, hold=0.12, open_t=0.18)
    if wink > 0.01:   # 위에서 덮는 눈꺼풀(살구색)
        B = _box(cv, x - r, y - r, x + r, y + r)
        yy, xx = grid(B); dd = np.hypot(xx - x, (yy - y) / sq) / r
        edge = y - r + 2 * r * wink
        m = np.clip((r - dd * r) * 0.9, 0, 1) * np.clip(edge - yy, 0, 1)
        cv[B[1]:B[3], B[0]:B[2]] = cv[B[1]:B[3], B[0]:B[2]] * (1 - m[..., None]) + C('#f3b9a0') * (0.75 + 0.25 * (1 - dd))[..., None] * m[..., None]
    for sg in (-1, 1):   # 작은 손
        hx, hy = x + sg * r * 1.12, y + r * 0.25
        sphere(cv, hx, hy - 10 * math.sin(t * 6 + sg) * (sg > 0), r * 0.16, C('#f3b9a0'), 1, 0.6, 0.4)
    glow_dot(cv, x - r * 0.62, y + r * 0.5, r * 0.15, C('#ff6a8a'), 0.5); glow_dot(cv, x + r * 0.62, y + r * 0.5, r * 0.15, C('#ff6a8a'), 0.5)
    m = bez((x - r * 0.16, y + r * 0.66), (x, y + r * 0.8), (x + r * 0.16, y + r * 0.66), 10)
    tube(cv, m, r * 0.03, C('#5a1222'), spec=0.3, rim=0)
    for i in range(9):
        ang = i / 9 * 6.28 + t * 0.6; rad = 205 + 20 * math.sin(t * 2 + i)
        k = (0.5 + 0.5 * math.sin(t * 5 + i * 1.7)) ** 2
        sparkle(cv, 360 + rad * math.cos(ang) * 1.3, 175 + rad * math.sin(ang) * 0.55, 16 + 8 * k, C('#d8f0ff'), k)
    particles(cv, 77, 14, t, C('#bfe0ff'), area=(40, 20, 680, 330), r=(1.5, 3.5), speed=(-15, -35), a=0.5)
    bloom(cv, 0.8, 10, 0.5); fin(cv, c.rng, vig=0.35)


SHOTS = {'eye_blink_counter': eye_blink_counter, 'minute_timer_blinks': minute_timer_blinks, 'day_clock_16h': day_clock_16h,
         'counter_roll': counter_roll, 'people_compare': people_compare, 'eyelid_slowmo': eyelid_slowmo,
         'eyelid_wiper_tearfilm': eyelid_wiper_tearfilm, 'tear_need_meter': tear_need_meter, 'blink_surplus': blink_surplus,
         'brain_scan_video': brain_scan_video, 'scene_break_blink': scene_break_blink, 'attention_network_dim': attention_network_dim,
         'default_mode_glow': default_mode_glow, 'blink_montage': blink_montage, 'eye_brain_glow': eye_brain_glow, 'end': end}
