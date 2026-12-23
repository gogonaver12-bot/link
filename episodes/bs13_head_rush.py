"""#13 벌떡 일어나면 핑 도는 이유 — 장면 모듈.
과학: 일어서면 피 300~800mL가 중력으로 다리(횡격막 아래)로 쏠림 → 심장으로 돌아오는 피(정맥 귀환) 감소 → 혈압 일시 저하,
뇌 혈류 잠깐 부족(어지럼). 경동맥동·대동맥궁 압력 센서(압수용체)가 혈관벽이 덜 늘어난 걸 감지 → 심박↑·혈관 수축.
혈압은 약 10초에 가장 낮고 보통 30초 안에 회복. 건강한 10대도 흔함. 자주/실신 시 진료(대본 그대로, 그림 글자엔 조언 없음).
"""
import math, numpy as np
from bsx import *
from bsx import _box
from _kitC import *

BLOOD = C('#d92f3c'); ART = C('#e8564f'); VEIN = C('#5f7fe0'); CYAN = C('#6fd6ff'); SENS = C('#5ff0ff'); YEL = C('#ffd45a'); GRN = C('#45e08a')

def scene_glow(cv, rng, thr=0.78, k=0.55, vig=0.45):
    bloom(cv, thr, 10, k); finish(cv, rng, vig=vig)

# ------------------------------------------------------------ 방(침대) + 일어서기
def room(cv, cam, t, tone=('#1c2340', '#070910'), glow='#3a4a8a'):
    bg(cv, *tone, glow=glow, glow_xy=(0.6, 0.35), glow_r=0.8)
    H, W = cv.shape[:2]; fy = cam.p(0, 196)[1]
    poly(cv, [(0, fy), (W, fy), (W, H), (0, H)], C('#2a2f48'))
    cv[int(max(0, fy)):int(max(0, fy)) + 4] += C('#7f8fd0') * 0.2

def bed(cv, cam, x0=-260, x1=-40, top=80):
    pts = [cam.p(x0, top), cam.p(x1, top), cam.p(x1, 196), cam.p(x0, 196)]
    puff_poly(cv, pts, C('#4c5fa8'), soft=cam.s(10), spec=0.4, rim=0.4, col2=C('#2e3a70'))
    mat = round_rect_pts(*cam.p(x0 - 6, top - 34), *cam.p(x1 + 8, top + 6), cam.s(14))
    puff_poly(cv, mat, C('#eef2ff'), soft=cam.s(12), spec=0.5, rim=0.4, col2=C('#c7cfee'))
    ellipse_puff(cv, *cam.p(x0 + 40, top - 46), cam.s(42), cam.s(18), C('#ffffff'), spec=0.5)

def stand_pose(k, base_x=40, seat=(-70, 50)):
    """k 0=앉음 → 1=섬. 반환: hip, ankle, torso."""
    ankle = (base_x, 184)
    e = ease(k)
    hip = (lerp(seat[0], base_x - 6, e), lerp(seat[1], 0, e) - 14 * math.sin(e * math.pi) * 0)
    torso = 0.75 * math.sin(clamp(k * 1.15) * math.pi) * (1 - e * 0.3) + (0.12 * (1 - e))
    return hip, ankle, torso

def dizzy_fx(cv, cx, cy, r, t, k):
    """핑: 별이 빙글 + 소용돌이 선."""
    if k <= 0: return
    orbit_stars(cv, cx, cy, r, t, n=4, size=r * 0.2, k=k)
    for j in range(2):
        sp = [(cx + (r * 0.35 + 3 * q) * math.cos(q * 0.45 + t * 8 + j * 3.1), cy - r * 0.9 + (r * 0.15 + 1.2 * q) * math.sin(q * 0.45 + t * 8 + j * 3.1) * 0.5) for q in range(26)]
        tube(cv, sp, 2.2, C('#ffffff'), a=0.5 * k, spec=0.6)

def tunnel(cv, k, t):
    if k <= 0: return
    H, W = cv.shape[:2]; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.hypot((xx - W / 2) / (W * 0.55), (yy - H * 0.62) / (H * 0.55))
    v = np.clip((d - 0.55 + 0.1 * math.sin(t * 6)) * 1.6, 0, 1) * k
    cv *= (1 - 0.85 * v[..., None])
    R = np.random.default_rng(int(t * 8) % 5)
    for i in range(7):      # 반짝이는 점(눈앞 별)
        x, y = R.uniform(60, 660), R.uniform(190, 520); s = R.uniform(6, 14)
        sparkle(cv, x, y, s, C('#ffffff'), 0.6 * k * (0.5 + 0.5 * math.sin(t * 13 + i)))

def standup_dizzy_spin(c):
    """훅: 침대에서 벌떡 → 휘청, 눈앞 어둑해지며 별이 빙글(아래 2/3)."""
    k = sstep(0.02, 0.33, c.u); dz = sstep(0.3, 0.45, c.u)
    sway = dz * 0.09 * math.sin(c.t * 5.2)
    cam = cam_push(c.cv, c.u, 0.78, 0.86, cx=(-20, 10), cy=(-114, -114), rot=(0, 0))
    cam.rot = sway * 0.7 + dz * 0.03 * math.sin(c.t * 11)
    room(c.cv, cam, c.t)
    bed(c.cv, cam)
    hip, ank, torso = stand_pose(k)
    torso += sway * 1.2
    info = figure(c.cv, cam, hip, ank, torso, arm=(0.25 + 0.5 * dz * math.sin(c.t * 6), -0.2), head_tilt=-0.25 * dz + sway, mood=('dizzy' if dz > 0.3 else 'oh' if k > 0.2 else 'smile'), t=c.t)
    hx, hy = cam.p(*info['head'])
    dizzy_fx(c.cv, hx, hy - cam.s(30), cam.s(62), c.t, dz)
    tunnel(c.cv, dz * (0.55 + 0.25 * math.sin(c.t * 3)), c.t)
    c.cv *= 1.1; scene_glow(c.cv, c.rng, 0.75, 0.55, 0.3)

def blood_volume_meter(c):
    """그 순간 피 300~800mL: 눈금 비커에 피가 300에서 800까지 차오르고 그 구간이 빛남."""
    cam = cam_push(c.cv, c.u, 1.0, 1.12, cx=(0, 0), cy=(0, -15), rot=(0.04, -0.02))
    bg(c.cv, '#1d0f1c', '#070308', glow='#6a1a30', glow_xy=(0.5, 0.5), glow_r=0.75)
    particles(c.cv, 3, 14, c.t, C('#ff8aa0'), r=(1, 2.2), speed=(-6, -14), a=0.35)
    lvl = lerp(0.12, 0.375, ease(sstep(0.0, 0.25, c.u))) + (1.0 - 0.375) * ease(sstep(0.25, 0.85, c.u))
    x, y = cam.p(-40, 215); w, h = cam.s(220), cam.s(430)
    beaker(c.cv, x, y, w, h, lvl, c.t, BLOOD, ticks=[(i / 8, ('300' if i == 3 else '800' if i == 8 else '')) for i in range(1, 9)])
    b0 = y - h * 0.94 * 0.375; b1 = y - h * 0.94 * 1.0
    band = sstep(0.3, 0.6, c.u) * (0.7 + 0.3 * math.sin(c.t * 8))
    for yy_ in (b0, b1): glow_line(c.cv, [(x - w / 2 - 20, yy_), (x + w / 2 + 6, yy_)], C('#ffd45a'), w=3, k=0.6 * band + 0.2, blur_r=4)
    arrow(c.cv, x + w / 2 + 90, b0 - 4, x + w / 2 + 90, b1 + 30, col=(1, 0.85, 0.3), w=7, a=band)
    if c.u > 0.5: puff_text(c.cv, 'mL', x + w / 2 + 100, y - 30, 48, C('#ffffff'), a=sstep(0.5, 0.65, c.u))
    scene_glow(c.cv, c.rng, 0.8, 0.5)

def body_front(cv, cam, t, fill=0.0, a=0.6, flow=1.0, heart_beat=0.0):
    """앞모습 반투명 몸 + 혈관(동맥 빨강·정맥 파랑). fill = 다리에 피가 고인 정도."""
    sk = C('#8fd6ff')
    sphere(cv, *cam.p(0, -330), cam.s(52), sk * 0.7, a * 0.55, 0.9, 0.9, CYAN, 0.2)
    torso = [(-92, -250), (92, -250), (110, -180), (84, -40), (90, 20), (-90, 20), (-84, -40), (-110, -180)]
    puff_poly(cv, [cam.p(*q) for q in chaikin(torso, 3, True)], sk * 0.6, soft=cam.s(26), spec=0.8, rim=0.9, a=a * 0.45)
    for sg in (-1, 1):
        vtube(cv, [cam.p(sg * 100, -236), cam.p(sg * 128, -110), cam.p(sg * 140, 10)], [cam.s(22), cam.s(19), cam.s(16)], sk * 0.6, a=a * 0.42, spec=0.8, rim=0.9)
        vtube(cv, [cam.p(sg * 48, 10), cam.p(sg * 56, 150), cam.p(sg * 58, 300)], [cam.s(38), cam.s(30), cam.s(24)], sk * 0.6, a=a * 0.45, spec=0.8, rim=0.9)
    # 혈관
    art = [(0, -150), (2, -60), (0, 0)]
    vtube(cv, [cam.p(*q) for q in art], cam.s(7), ART, a=0.9)
    vtube(cv, [cam.p(-14, -150), cam.p(-14, -60), cam.p(-12, 0)], cam.s(7), VEIN, a=0.9)
    vtube(cv, [cam.p(0, -150), cam.p(0, -290), cam.p(10, -345)], cam.s(5), ART, a=0.85)
    legs = {}
    for sg in (-1, 1):
        la = [cam.p(*q) for q in [(0, 0), (sg * 40, 40), (sg * 52, 160), (sg * 58, 300)]]
        lv = [cam.p(*q) for q in [(-12, 0), (sg * 30 - 10, 40), (sg * 42, 160), (sg * 46, 300)]]
        vtube(cv, la, cam.s(6), ART, a=0.9); vtube(cv, lv, cam.s(7), VEIN, a=0.9); legs[sg] = (la, lv)
        for yy, d in ((90, 1), (200, -1), (260, 1)):
            vtube(cv, [cam.p(sg * 54, yy), cam.p(sg * (54 + d * 22), yy + 30)], cam.s(3), ART, a=0.6)
    heart(cv, cam, -8, -165, s=0.42, beat=heart_beat, vessels=False)
    if fill > 0:
        for sg in (-1, 1):
            H = 300 - 270 * fill
            vtube(cv, [cam.p(sg * 56, H), cam.p(sg * 58, 300)], cam.s(28), BLOOD, a=0.55 * min(1, fill * 2), spec=0.7, rim=0.4)
            glow_dot(cv, *cam.p(sg * 57, 250), cam.s(60), BLOOD, 0.35 * fill)
    return legs

def blood_pool_legs(c):
    """중력 때문에 다리로: 반투명 몸 속 피 알갱이가 아래로 쏟아져 다리가 붉게 참."""
    cam = cam_push(c.cv, c.u, 0.62, 0.7, cx=(0, 0), cy=(-10, 30))
    bg(c.cv, '#0c1428', '#03050b', glow='#1f3c70', glow_xy=(0.5, 0.45), glow_r=0.8)
    fill = ease(sstep(0.05, 0.9, c.u))
    legs = body_front(c.cv, cam, c.t, fill=fill, heart_beat=0.5 + 0.5 * math.sin(c.t * 7))
    R = np.random.default_rng(2)
    for i in range(40):
        sg = 1 if i % 2 else -1; ph = (R.uniform() + c.t * R.uniform(0.5, 0.9)) % 1
        y = -150 + 440 * ph ** 1.4; x = (sg * (12 + 46 * min(1, max(0, y) / 160)) if y > 0 else R.uniform(-10, 10)) + R.uniform(-6, 6)
        sphere(c.cv, *cam.p(x, y), cam.s(7), BLOOD * 1.15, 0.9 * min(1, (1 - ph) * 5), 0.8, 0.4)
    k = pop_k(c.u, 0.15)
    ax, ay = cam.p(210, -120)
    if k > 0:
        L = cam.s(220) * min(1, k)
        vtube(c.cv, [(ax, ay), (ax, ay + L - cam.s(40))], cam.s(16), C('#ffd45a'), spec=0.8)
        poly(c.cv, [(ax - cam.s(40), ay + L - cam.s(50)), (ax + cam.s(40), ay + L - cam.s(50)), (ax, ay + L + cam.s(10))], C('#ffc23a'))
        tag(c.cv, '중력', ax, ay - 30, (0.9, 0.6, 0.1), 32, pop=k)
    scene_glow(c.cv, c.rng, 0.8, 0.5)

def carton(cv, x, y, s, t, a=1.0, label='200mL', tilt=0.0):
    """작은 우유팩(삼각 지붕): (x,y)=바닥 가운데."""
    w, d, h, rf = 56 * s, 30 * s, 86 * s, 36 * s
    fx0, fx1 = x - w / 2 - d * 0.35, x + w / 2 - d * 0.35
    sx1 = fx1 + d * 0.7; dy = -d * 0.5
    front = [(fx0, y), (fx1, y), (fx1, y - h), (fx0, y - h)]
    side = [(fx1, y), (sx1, y + dy), (sx1, y + dy - h), (fx1, y - h)]
    roof_f = [(fx0, y - h), (fx1, y - h), ((fx0 + fx1) / 2 + d * 0.0, y - h - rf * 0.15), ]
    ridge0 = (fx0 + d * 0.0, y - h - rf); ridge1 = (fx1 + d * 0.7 - w * 0.0, y - h - rf + dy)
    roof = [(fx0, y - h), (fx1, y - h), (sx1, y + dy - h), (ridge1[0], ridge1[1]), (fx0 + d * 0.7 - 2, y - h - rf + dy * 0.2)]
    gable = [(fx1, y - h), (sx1, y + dy - h), (fx1 + d * 0.35, y - h - rf + dy * 0.5)]
    puff_poly(cv, front, C('#ffffff'), soft=3 * s, spec=0.5, rim=0.3, a=a, col2=C('#dfe8f5'))
    poly(cv, [(fx0, y - h * 0.62), (fx1, y - h * 0.62), (fx1, y - h), (fx0, y - h)], C('#3d8ff0'), a=a)
    poly(cv, side, C('#b8c6da'), a=a)
    poly(cv, [(fx1, y - h * 0.62), (sx1, y + dy - h * 0.62), (sx1, y + dy - h), (fx1, y - h)], C('#2a68b8'), a=a)
    top = [(fx0, y - h), (fx1, y - h), (fx1 + d * 0.35, y - h - rf + dy * 0.5), (fx0 + d * 0.35, y - h - rf + dy * 0.5)]
    poly(cv, top, C('#5aa4ff'), a=a)
    poly(cv, gable, C('#2f75c8'), a=a)
    tube(cv, [(fx0 + d * 0.35, y - h - rf + dy * 0.5), (fx1 + d * 0.35, y - h - rf + dy * 0.5)], max(1, 3 * s), C('#dce9ff'), a=a, spec=0.8)
    sphere(cv, (fx0 + fx1) / 2, y - h * 0.32, 12 * s, C('#ffffff') * 0.95, a, 0.4, 0.3)
    glow_dot(cv, (fx0 + fx1) / 2, y - h * 0.32, 9 * s, C('#ffe4a0'), 0.15 * a)
    text(cv, label, (fx0 + fx1) / 2, y - h * 0.8, max(10, 15 * s), (1, 1, 1), 2, a=a)
    tube(cv, [(fx0 + 5 * s, y - h + 6 * s), (fx0 + 5 * s, y - 6 * s)], max(1, 3 * s), C('#ffffff'), a=0.4 * a, spec=1.0)

def milk_carton_compare(c):
    """작은 우유팩(200mL) 최대 4개: 하나씩 통통 떨어져 나란히, 마지막에 ×4."""
    cam = cam_push(c.cv, c.u, 1.0, 1.08, cx=(0, 0), cy=(0, -10))
    bg(c.cv, '#14243f', '#050a14', glow='#3c6aa8', glow_xy=(0.5, 0.4), glow_r=0.8)
    fy = 395; poly(c.cv, [(0, fy), (720, fy), (720, 550), (0, 550)], C('#1b2a48'), a=0.9)
    glow_dot(c.cv, 360, fy, 300, C('#6fa8ff'), 0.12)
    for i in range(4):
        t0 = -0.09 + i * 0.14; p = sstep(t0, t0 + 0.12, c.u)
        if p <= 0: continue
        drop = (1 - eout(p)) * 260; bounce = abs(math.sin(min(1, (c.u - t0) / 0.2) * math.pi * 2)) * 18 * max(0, 1 - (c.u - t0) / 0.25)
        x = 360 + (i - 1.5) * 140; s = 1.35 * (1 + 0.04 * math.sin(c.t * 4 + i))
        poly(c.cv, [(x - 50, fy + 6), (x + 60, fy + 6), (x + 70, fy + 16), (x - 40, fy + 16)], C('#000000'), a=0.3, blur_r=6)
        carton(c.cv, x, fy - drop - bounce, s, c.t)
        if p > 0.9: puff_text(c.cv, str(i + 1), x - 8, fy + 50, 36, C('#ffe14a'), col2=C('#ff9a2a'))
    k = pop_k(c.u, 0.66)
    if k > 0: puff_text(c.cv, '= 800mL', 360, 70 + 8 * math.sin(c.t * 3), 54 * min(1.1, k), C('#ffffff'), col2=C('#c8dcff'))
    scene_glow(c.cv, c.rng, 0.82, 0.45)

def heart_return_low(c):
    """심장으로 돌아오는 피가 줄면: 아래(대정맥)에서 들어오는 파란 알갱이가 점점 드물어지고 심장이 덜 참."""
    cam = cam_push(c.cv, c.u, 1.35, 1.5, cx=(0, 0), cy=(-10, 10), rot=(0.05, -0.02))
    bg(c.cv, '#1a0c18', '#050308', glow='#5a1a3a', glow_xy=(0.5, 0.45), glow_r=0.8)
    k = 1 - 0.75 * ease(c.u)
    vtube(c.cv, [cam.p(-38, 320), cam.p(-40, 160), cam.p(-40, 70)], cam.s(18), VEIN, spec=0.6)
    R = np.random.default_rng(6)
    for i in range(30):
        if R.uniform() > k: continue
        ph = (R.uniform() + c.t * 0.9) % 1
        sphere(c.cv, *cam.p(-40 + R.uniform(-8, 8), 320 - 260 * ph), cam.s(6), C('#9fb4ff'), 0.9 * min(1, (1 - ph) * 4), 0.8, 0.4)
    beat = (0.5 + 0.5 * math.sin(c.t * 7.5)) ** 3
    heart(c.cv, cam, 0, 0, s=1.0, beat=beat * (0.6 + 0.4 * k), col=mixc(HEART_C, C('#a04a5a'), 1 - k))
    arrow(c.cv, *cam.p(-110, 300), *cam.p(-110, 150), col=(0.5, 0.65, 1), w=8, a=0.4 + 0.6 * k)
    if c.u > 0.3: tag(c.cv, '심장', *cam.p(150, -40), (0.8, 0.2, 0.3), 32, pop=pop_k(c.u, 0.3))
    scene_glow(c.cv, c.rng, 0.8, 0.5)

def bp_drop_brain_dim(c):
    """혈압이 뚝, 뇌로 가는 피 부족: 압력계 바늘이 떨어지고 뇌가 어둑해짐(올라가는 피 알갱이 줄어듦)."""
    cam = cam_push(c.cv, c.u, 1.0, 1.08, cx=(40, 30), cy=(-20, -25))
    bg(c.cv, '#141228', '#04030a', glow='#3a2a6a', glow_xy=(0.55, 0.4), glow_r=0.8)
    drop = ease(sstep(0.05, 0.45, c.u))
    vtube(c.cv, [cam.p(-30, 330), cam.p(-30, 160), cam.p(-24, 70)], cam.s(12), ART, spec=0.6)
    R = np.random.default_rng(7)
    for i in range(22):
        if R.uniform() > 1 - 0.75 * drop: continue
        ph = (R.uniform() + c.t * 1.1) % 1
        sphere(c.cv, *cam.p(-30 + R.uniform(-5, 5), 330 - 260 * ph), cam.s(5), C('#ff7a7a'), 0.9 * min(1, (1 - ph) * 4), 0.8, 0.4)
    brain_side(c.cv, cam, 30, -40, s=1.05, t=c.t, dim=0.7 * drop, glow=1 - drop)
    if drop > 0.3:
        for i in range(3):
            q = c.t * 2 + i * 2.1
            puff_text(c.cv, '?', *cam.p(30 + 140 * math.cos(q), -150 + 30 * math.sin(q)), cam.s(40), C('#c8b8ff'), a=0.6 * drop)
    gx, gy = 120, 450
    gauge(c.cv, gx, gy, 78, 0.85 - 0.65 * drop + 0.03 * math.sin(c.t * 12) * drop, c.t)
    tag(c.cv, '혈압', gx, gy + 62, (0.85, 0.25, 0.25), 30)
    scene_glow(c.cv, c.rng, 0.8, 0.5)

def neck_vessels(cv, cam, t, sens_k=1.0, ping=True):
    """심장 위 대동맥 활 → 좌우 온목동맥 → 갈림(경동맥동). 센서 자리 2곳 + 대동맥궁."""
    heart(cv, cam, 0, 120, s=0.85, beat=(0.5 + 0.5 * math.sin(t * 7)) ** 3, vessels=False)
    arch = [cam.p(*q) for q in bez((5, 90), (0, -10), (110, -20), 18, p3=(95, 100))]
    vtube(cv, arch, cam.s(17), ART, spec=0.65)
    vtube(cv, [cam.p(-38, 100), cam.p(-40, -40)], cam.s(14), VEIN, spec=0.5)
    carot = {}
    for sx, base in ((-1, (8, 30)), (1, (52, 16))):
        pts = [cam.p(*q) for q in bez(base, (sx * 60 + 10, -90), (sx * 74, -250), 16)]
        vtube(cv, pts, cam.s(10), ART, spec=0.65)
        bif = (sx * 74, -250)
        for d in (-1, 1):
            vtube(cv, [cam.p(*bif), cam.p(sx * 74 + d * 26, -340), cam.p(sx * 74 + d * 32, -420)], [cam.s(11), cam.s(8), cam.s(7)], ART, spec=0.65)
        carot[sx] = bif
    spots = [carot[-1], carot[1], (78, 26)]
    for i, (x, y) in enumerate(spots):
        px, py = cam.p(x, y)
        sphere(cv, px, py, cam.s(13), SENS, sens_k, 0.9, 0.6)
        glow_dot(cv, px, py, cam.s(22), SENS, 0.6 * sens_k * (0.7 + 0.3 * math.sin(t * 9 + i)))
        if ping: rings(cv, px, py, t + i * 0.3, SENS, n=3, rate=1.2, r0=cam.s(14), maxr=cam.s(80), w=3, k=0.8 * sens_k)
    return spots

def baroreceptor_ping(c):
    """목·가슴 혈관의 압력 센서: 카메라가 심장에서 목 쪽으로 올라가며 경동맥동·대동맥궁 센서가 '삐빅'."""
    cam = cam_push(c.cv, c.u, 0.78, 0.92, cx=(0, 0), cy=(-40, -150))
    bg(c.cv, '#0d1426', '#03050a', glow='#1f3a6a', glow_xy=(0.5, 0.4), glow_r=0.8)
    sil = c.cv.copy()
    puff_poly(sil, [cam.p(*q) for q in chaikin([(-90, -470), (90, -470), (110, -230), (300, -150), (320, 300), (-320, 300), (-300, -150), (-110, -230)], 3, True)], C('#3a6aa8'), soft=cam.s(30), spec=0.6, rim=0.9, a=0.25)
    c.cv[:] = sil
    neck_vessels(c.cv, cam, c.t)
    if c.u > 0.3: tag(c.cv, '압력 센서', 360, 500, (0.1, 0.55, 0.7), 32, pop=pop_k(c.u, 0.3))
    scene_glow(c.cv, c.rng, 0.8, 0.55)

def artery_stretch_less(c):
    """혈관이 덜 늘어남: 동맥 단면이 박동마다 부풀지만 점점 덜 늘어나고, 벽 속 센서 신호가 바뀜."""
    cam = cam_push(c.cv, c.u, 1.0, 1.12, cx=(0, 0), cy=(0, -10), rot=(0.0, 0.08))
    bg(c.cv, '#1a0c14', '#060306', glow='#5a1a2a', glow_xy=(0.5, 0.5), glow_r=0.8)
    amp = 1 - 0.8 * ease(sstep(0.1, 0.7, c.u))
    pulse = (0.5 + 0.5 * math.sin(c.t * 6.5)) ** 2
    rin = 92 + 34 * amp * pulse; rout = rin + 52
    cx, cy = cam.p(0, 20)
    ang = np.linspace(0, 2 * np.pi, 64, endpoint=False)
    outer = [(cx + cam.s(rout) * math.cos(q), cy + cam.s(rout) * math.sin(q)) for q in ang]
    inner = [(cx + cam.s(rin) * math.cos(q), cy + cam.s(rin) * math.sin(q)) for q in ang]
    puff_poly(c.cv, outer, C('#f08a8a'), soft=cam.s(22), spec=0.6, rim=0.5, sss=0.4, holes=[inner])
    lum = c.cv.copy(); ellipse_puff(lum, cx, cy, cam.s(rin), cam.s(rin), C('#7a1222'), spec=0.2, rim=0.1); c.cv[:] = lum
    R = np.random.default_rng(9)
    for i in range(16):
        a_ = R.uniform(0, 6.28) + c.t * 0.5; rr = math.sqrt(R.uniform(0, 1)) * rin * 0.75
        sphere(c.cv, cx + cam.s(rr * math.cos(a_)), cy + cam.s(rr * math.sin(a_)), cam.s(13), C('#e83a4a'), 1, 0.7, 0.4, squash=0.6)
    for k in range(5):      # 벽 속 센서(노란 코일) + 신경
        q = -math.pi / 2 + (k - 2) * 0.45; r_ = rin + 26
        px, py = cx + cam.s(r_ * math.cos(q)), cy + cam.s(r_ * math.sin(q))
        coil = [(px + cam.s(6 + 4 * amp * pulse) * math.cos(j * 0.9) * math.cos(q + 1.57) * 1.0 + cam.s(2 * j - 10) * math.cos(q + 1.57) * 0, py + cam.s(6) * math.sin(j * 0.9) + cam.s(2 * j - 10) * 0.4) for j in range(12)]
        tube(c.cv, coil, cam.s(2), YEL, spec=0.8)
    nv = [cam.p(*q) for q in chaikin([(0, 20 - (rin + 30)), (20, -230), (-10, -320)], 3)]
    tube(c.cv, nv, cam.s(4), YEL * 0.9, spec=0.7)
    pulse_along(c.cv, nv, (c.t * (0.4 + 1.4 * amp)) % 1, YEL, r=cam.s(8), n=2, spacing=0.5)
    for sg in (-1, 1):
        arrow(c.cv, cx + sg * cam.s(rout + 18), cy, cx + sg * cam.s(rout + 18 + 50 * amp * pulse + 8), cy, col=(1, 0.9, 0.5), w=6, a=0.4 + 0.6 * amp)
    if c.u > 0.35: tag(c.cv, '덜 늘어남', 360, 500, (0.8, 0.55, 0.1), 32, pop=pop_k(c.u, 0.35))
    scene_glow(c.cv, c.rng, 0.8, 0.55)

def heart_fast_vessel_squeeze(c):
    """심장은 빨리, 혈관은 꽉: 왼쪽 심장이 빠르게 뛰고 오른쪽 혈관의 근육 고리가 조여 좁아짐."""
    cam = cam_push(c.cv, c.u, 1.0, 1.08, cx=(-10, 10), cy=(-10, 0))
    bg(c.cv, '#1a0c18', '#050308', glow='#5a1a3a', glow_xy=(0.4, 0.45), glow_r=0.8)
    f = 2.2 + 1.2 * ease(c.u)
    beat = max(0, math.sin(c.t * f * 6.283)) ** 2
    sq = ease(sstep(0.15, 0.7, c.u))
    xs = np.linspace(-100, 460, 36); R0 = 58 * (1 - 0.38 * sq)
    rr = [cam.s(R0 * (1 + 0.04 * math.sin(c.t * f * 6.283))) for x in xs]
    vtube(c.cv, [cam.p(x, 30) for x in xs], rr, ART, spec=0.65, rim=0.4)
    for x in np.linspace(60, 440, 12):
        tube(c.cv, [cam.p(x - 8, 30 - R0 * 1.02), cam.p(x + 8, 30 + R0 * 1.02)], cam.s(7), C('#ffb04a'), spec=0.85, a=0.9)
    R = np.random.default_rng(11)
    for i in range(10):
        ph = (R.uniform() + c.t * 0.9) % 1
        sphere(c.cv, *cam.p(40 + 420 * ph, 30 + R.uniform(-0.5, 0.5) * R0), cam.s(7), C('#ff9a9a'), 0.8, 0.7, 0.3)
    for sg in (-1, 1): arrow(c.cv, *cam.p(190, 30 + sg * (R0 + 70)), *cam.p(190, 30 + sg * (R0 + 18)), col=(1, 0.75, 0.3), w=7, a=sq)
    glow_dot(c.cv, *cam.p(-170, 30), cam.s(150), C('#1a0c18'), 0.0)
    heart(c.cv, cam, -170, 20, s=0.95, beat=beat, vessels=True)
    rings(c.cv, *cam.p(-170, 30), c.t * f / 1.2, C('#ff8a8a'), n=2, rate=1.2, r0=cam.s(110), maxr=cam.s(190), w=4, k=0.5)
    tag(c.cv, '빨리', *cam.p(-170, -170), (0.85, 0.25, 0.3), 32, pop=pop_k(c.u, 0.1))
    tag(c.cv, '꽉', *cam.p(190, -150), (0.9, 0.55, 0.15), 32, pop=pop_k(c.u, 0.35))
    scene_glow(c.cv, c.rng, 0.8, 0.55)

# ------------------------------------------------------------ 혈압 그래프
def bp_val(ts):
    ts = np.asarray(ts, float); x = np.clip(ts, 0, None) / 10.0
    return 1.0 * ((x * np.exp(1 - x)) ** 3)

def bp_graph(cv, cam, upto, t, mark10=0.0, mark30=0.0):
    """혈압 그래프: 가로 0~40초, 세로 혈압. 일어선 순간(0초)부터 그림."""
    X = lambda s: -250 + s * 13.0; Y = lambda v: -70 + v * 190
    panel = round_rect_pts(*cam.p(-300, -200), *cam.p(300, 200), cam.s(22))
    puff_poly(cv, panel, C('#16223a'), soft=cam.s(14), spec=0.3, rim=0.4, a=0.92, col2=C('#0c1424'))
    for s in (10, 20, 30, 40):
        tube(cv, [cam.p(X(s), -170), cam.p(X(s), 150)], cam.s(1.2), C('#3a5070'), a=0.6, spec=0)
        text(cv, f'{s}', *cam.p(X(s), 172), max(14, cam.s(24)), (0.7, 0.8, 0.95), 2)
    tube(cv, [cam.p(X(0), 150), cam.p(X(40), 150)], cam.s(2.5), C('#8aa0c8'), spec=0.4)
    tube(cv, [cam.p(X(0), 150), cam.p(X(0), -170)], cam.s(2.5), C('#8aa0c8'), spec=0.4)
    dash_line(cv, [cam.p(X(0), Y(0)), cam.p(X(40), Y(0))], C('#7fa0d0'), w=2, a=0.6)
    text(cv, '초', *cam.p(X(40) + 26, 172), max(14, cam.s(24)), (0.7, 0.8, 0.95), 2)
    ts = np.linspace(0, upto, max(2, int(upto * 6)))
    pts = [cam.p(X(s), Y(v)) for s, v in zip(ts, bp_val(ts))]
    pts = [cam.p(X(-3), Y(0))] + pts
    glow_line(cv, pts, C('#ff5a6a'), w=max(2, cam.s(5)), k=0.9, blur_r=6)
    x, y = pts[-1]; glow_dot(cv, x, y, cam.s(9), C('#ffffff'), 1.0); sphere(cv, x, y, cam.s(7), C('#ff8a8a'), 1, 0.9, 0.4)
    if mark10 > 0:
        px, py = cam.p(X(10), Y(1.0))
        dash_line(cv, [(px, py), cam.p(X(10), 150)], C('#ffd45a'), w=3, a=mark10, phase=t * 30)
        tag(cv, '10초', px, py + cam.s(48), (0.85, 0.55, 0.1), 32, pop=mark10)
    if mark30 > 0:
        px, py = cam.p(X(30), Y(bp_val(30)))
        dash_line(cv, [(px, py), cam.p(X(30), 150)], GRN, w=3, a=mark30, phase=t * 30)
        tag(cv, '30초', px, py - cam.s(50), (0.15, 0.6, 0.35), 32, pop=mark30)
        rings(cv, px, py, t, GRN, n=2, rate=1.0, r0=cam.s(10), maxr=cam.s(60), w=3, k=0.6 * min(1, mark30))

def bp_curve_dip(c):
    """약 10초에 혈압이 바닥: 선이 뚝 떨어지며 그려지고 10초 지점에 표시."""
    cam = cam_push(c.cv, c.u, 1.0, 1.12, cx=(0, -70), cy=(10, 30))
    bg(c.cv, '#0b1222', '#03050a', glow='#1f3460', glow_xy=(0.5, 0.45), glow_r=0.8)
    upto = 13.5 * eout(c.u)
    bp_graph(c.cv, cam, upto, c.t, mark10=pop_k(c.u, 0.55))
    text(c.cv, '혈압', *cam.p(-262, -188), max(14, cam.s(26)), (0.85, 0.9, 1), 3)
    scene_glow(c.cv, c.rng, 0.8, 0.5)

def bp_curve_recover(c):
    """30초 안에 회복: 같은 그래프가 이어서 기준선으로 다시 올라오고 30초에 초록 표시."""
    cam = cam_push(c.cv, c.u, 1.1, 1.0, cx=(-60, 40), cy=(40, 10))
    bg(c.cv, '#0b1222', '#03050a', glow='#1f4a50', glow_xy=(0.55, 0.45), glow_r=0.8)
    upto = 13.5 + (36 - 13.5) * ease(c.u * 1.05)
    bp_graph(c.cv, cam, upto, c.t, mark10=1.0, mark30=pop_k(c.u, 0.6))
    text(c.cv, '혈압', *cam.p(-262, -188), max(14, cam.s(26)), (0.85, 0.9, 1), 3)
    scene_glow(c.cv, c.rng, 0.8, 0.5)

def teen_standup(c):
    """건강한 10대도 흔히: 모자 쓴 10대가 의자에서 일어나 잠깐 '핑' → 금방 괜찮아져 웃음."""
    k = sstep(0.0, 0.3, c.u); dz = sstep(0.28, 0.38, c.u) * (1 - sstep(0.62, 0.8, c.u))
    cam = cam_push(c.cv, c.u, 1.02, 1.1, cx=(-30, -20), cy=(-60, -70))
    room(c.cv, cam, c.t, tone=('#1f2a2a', '#070a0a'), glow='#2f6a6a')
    ch = [cam.p(-130, 92), cam.p(-30, 92), cam.p(-30, 196), cam.p(-130, 196)]
    puff_poly(c.cv, round_rect_pts(*cam.p(-150, -60), *cam.p(-120, 110), cam.s(10)), C('#e0a050'), soft=cam.s(8), spec=0.6)
    puff_poly(c.cv, round_rect_pts(*cam.p(-150, 80), *cam.p(-20, 108), cam.s(10)), C('#f0b060'), soft=cam.s(8), spec=0.6)
    for x in (-140, -32): vtube(c.cv, [cam.p(x, 108), cam.p(x, 196)], cam.s(6), C('#b07a3a'))
    hip, ank, torso = stand_pose(k, base_x=10, seat=(-80, 60))
    sway = dz * 0.06 * math.sin(c.t * 6)
    happy = sstep(0.7, 0.85, c.u)
    info = figure(c.cv, cam, hip, ank, torso + sway, arm=(0.2 + 2.5 * happy, -0.2 - 0.3 * happy), head_tilt=sway, mood=('dizzy' if dz > 0.4 else 'happy' if happy > 0.3 else 'smile'),
                  t=c.t, shirt=C('#ffcf3a'), pants=C('#2f5a8a'), cap=C('#e8453c'), s=0.95)
    hx, hy = cam.p(*info['head'])
    dizzy_fx(c.cv, hx, hy - cam.s(34), cam.s(55), c.t, dz)
    if happy > 0: sparkles(c.cv, c.t, hx, hy, 110, 70, n=6, size=14)
    tag(c.cv, '10대', 600, 480, (0.85, 0.55, 0.1), 34, pop=pop_k(c.u, 0.1))
    scene_glow(c.cv, c.rng, 0.8, 0.5)

def clinic_check_sign(c):
    """자주 그러거나 쓰러지면 병원 확인: 반짝이는 동네 병원 건물, 초록 십자 간판이 깜빡, 심박 화면."""
    cam = cam_push(c.cv, c.u, 0.82, 0.92, cx=(0, 0), cy=(-40, -55))
    bg(c.cv, '#122436', '#04080d', glow='#2a6a8a', glow_xy=(0.5, 0.35), glow_r=0.8)
    poly(c.cv, [(0, 430), (720, 430), (720, 550), (0, 550)], C('#1b3040'))
    poly(c.cv, [(210, 440), (510, 440), (530, 452), (190, 452)], C('#000000'), a=0.4, blur_r=8)
    puff_poly(c.cv, round_rect_pts(*cam.p(-170, -150), *cam.p(170, 160), cam.s(18)), C('#f4f7fb'), soft=cam.s(16), spec=0.6, rim=0.5, col2=C('#cfd9e6'))
    puff_poly(c.cv, round_rect_pts(*cam.p(-190, -185), *cam.p(190, -140), cam.s(14)), C('#3a9ad8'), soft=cam.s(10), spec=0.7, rim=0.5)
    for row in range(2):
        for col in range(3):
            if row == 1 and col == 1: continue
            x0 = -140 + col * 100; y0 = -110 + row * 110
            lit = 0.6 + 0.4 * math.sin(c.t * 2 + row * 2 + col)
            puff_poly(c.cv, round_rect_pts(*cam.p(x0, y0), *cam.p(x0 + 70, y0 + 70), cam.s(8)), mixc(C('#2a4a6a'), C('#ffe9a0'), lit * 0.7), soft=cam.s(6), spec=0.9, rim=0.4)
    puff_poly(c.cv, round_rect_pts(*cam.p(-35, 50), *cam.p(35, 160), cam.s(10)), C('#3a7ab8'), soft=cam.s(8), spec=0.7)
    k = 0.7 + 0.3 * math.sin(c.t * 5); cx, cy = cam.p(0, -250 + 6 * math.sin(c.t * 2))
    ellipse_puff(c.cv, cx, cy, cam.s(62), cam.s(62), C('#ffffff'), spec=0.7, rim=0.5)
    for (w, h) in ((22, 74), (74, 22)):
        puff_poly(c.cv, round_rect_pts(cx - cam.s(w / 2), cy - cam.s(h / 2), cx + cam.s(w / 2), cy + cam.s(h / 2), cam.s(5)), C('#2fd07a'), soft=cam.s(5), spec=0.8)
    glow_dot(c.cv, cx, cy, cam.s(70), C('#5fffa0'), 0.35 * k)
    ecg = []
    for i in range(80):
        xx = -150 + i * 3.75; ph = (i / 80 * 2 + c.t * 1.2) % 1
        v = 0
        if 0.40 < ph < 0.44: v = -40 * math.sin((ph - 0.40) / 0.04 * math.pi)
        elif 0.44 < ph < 0.47: v = 25 * math.sin((ph - 0.44) / 0.03 * math.pi)
        ecg.append(cam.p(xx * 1.9 + 0, 230 + v))
    glow_line(c.cv, ecg, GRN, w=3, k=0.6, blur_r=4)
    scene_glow(c.cv, c.rng, 0.82, 0.5)

def reflex_catchup_timer(c):
    """몇 초의 틈: 초시계가 째깍 도는 동안 압력계 바늘이 다시 정상으로 따라 올라옴."""
    cam = cam_push(c.cv, c.u, 1.0, 1.1, cx=(0, 0), cy=(-10, -20), rot=(-0.03, 0.02))
    bg(c.cv, '#101a30', '#04060c', glow='#2a4a7a', glow_xy=(0.5, 0.45), glow_r=0.8)
    frac = 0.02 + 0.18 * ease(c.u) + 0.004 * math.sin(c.t * 30)
    sx, sy = cam.p(-150, 20)
    stopwatch(c.cv, sx, sy, cam.s(130), frac, c.t)
    rec = ease(sstep(0.15, 0.85, c.u))
    gx, gy = cam.p(170, 60)
    gauge(c.cv, gx, gy, cam.s(120), 0.25 + 0.6 * rec + 0.03 * math.sin(c.t * 10) * (1 - rec), c.t)
    dash_line(c.cv, [cam.p(-10, 20 + 40 * math.sin(q)) for q in np.linspace(-1, 1, 2)], C('#ffffff'), w=0, a=0)
    arrow(c.cv, *cam.p(0, -20), *cam.p(60, -20), col=(1, 0.85, 0.3), w=7, a=0.8)
    if rec > 0.8: rings(c.cv, gx, gy, c.t, GRN, n=2, rate=1, r0=cam.s(120), maxr=cam.s(170), w=3, k=0.5)
    tag(c.cv, '몇 초', 360, 500, (0.2, 0.45, 0.8), 34, pop=pop_k(c.u, 0.2))
    scene_glow(c.cv, c.rng, 0.82, 0.5)

def end(c):
    """끝: 귀여운 심장 캐릭터가 잠깐 핑(별) → 금세 웃으며 통통(위 2/3)."""
    bg(c.cv, '#2a1030', '#0a0512', glow='#7a3a6a', glow_xy=(0.5, 0.3), glow_r=0.7)
    hop = abs(math.sin(c.t * 4.0)); dz = clamp(1 - c.t / 1.2)
    cam = Cam(c.cv, 0, 0, 1.0, rot=0.08 * math.sin(c.t * 2.1) * (1 - dz) + 0.12 * dz * math.sin(c.t * 7))
    cy = 30 - 34 * hop * (1 - dz)
    rings(c.cv, 360, 170, c.t, C('#ffd27a'), n=3, rate=0.8, r0=110, maxr=200, w=3, k=0.35)
    beat = (0.5 + 0.5 * math.sin(c.t * 6)) ** 3
    heart(c.cv, Cam(c.cv, 0, 0, 1.0, cam.rot), 0, cy - 120 + 0, s=1.0, beat=beat, vessels=False, face_mood=('dizzy' if dz > 0.3 else 'happy'), t=c.t)
    for sg in (-1, 1):
        x0, y0 = 360 + sg * 92, 165 + cy - 10
        vtube(c.cv, [(x0, y0), (x0 + sg * 40, y0 - 40 - 12 * hop), (x0 + sg * 36, y0 - 72 - 12 * hop)], [9, 8, 7], C('#e5484d'), spec=0.6)
        sphere(c.cv, x0 + sg * 36, y0 - 76 - 12 * hop, 11, C('#f06a72'), 1, 0.7, 0.4)
    if dz > 0: orbit_stars(c.cv, 360, 60 + cy, 90, c.t, n=4, size=16, k=dz)
    sparkles(c.cv, c.t, 360, 165, 270, 120, n=9)
    particles(c.cv, 77, 14, c.t, C('#ffc0e0'), area=(40, 20, 680, 340), r=(1.5, 3.5), speed=(-15, -35), a=0.5)
    bloom(c.cv, 0.8, 10, 0.5); finish(c.cv, c.rng, vig=0.35)

SHOTS = {'standup_dizzy_spin': standup_dizzy_spin, 'blood_volume_meter': blood_volume_meter, 'blood_pool_legs': blood_pool_legs,
         'milk_carton_compare': milk_carton_compare, 'heart_return_low': heart_return_low, 'bp_drop_brain_dim': bp_drop_brain_dim,
         'baroreceptor_ping': baroreceptor_ping, 'artery_stretch_less': artery_stretch_less, 'heart_fast_vessel_squeeze': heart_fast_vessel_squeeze,
         'bp_curve_dip': bp_curve_dip, 'bp_curve_recover': bp_curve_recover, 'teen_standup': teen_standup, 'clinic_check_sign': clinic_check_sign,
         'reflex_catchup_timer': reflex_catchup_timer, 'end': end}
