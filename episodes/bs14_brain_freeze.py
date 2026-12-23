"""#14 아이스크림 먹고 머리가 띵한 이유 — 장면 모듈.
과학(ICHD-3 4.5.2 한랭 자극 두통): 차가운 것이 입천장·인두 뒤벽에 닿으면 이마·관자놀이에 짧은 통증.
유력 설: 입천장 작은 혈관이 수축했다가 빠르게 확장 → 신호가 삼차신경(위턱신경 가지)으로 뇌에 전달 → 뇌가 이마에서 온 감각으로 착각(연관통).
2012 하버드(Serrador 등, 학회 초록): 성인 13명, 빨대로 얼음물을 입천장에 → 전대뇌동맥 급확장, 다시 좁아지면 통증 사라짐. 보통 1~2분 안에 사라짐, 무해.
"""
import math, numpy as np
from bsx import *
from bsx import _box
from _kitC import *

ICE = C('#8fe0ff'); FROST = C('#cfefff'); PAIN = C('#ff4a5a'); NRV = C('#ffd34a'); ART = C('#e8564f'); PAL = C('#f29aa0'); MUC = C('#f3a3a8')
MINT = C('#8ff0c8'); PINK = C('#ffb3cf'); CONE = C('#e2a45a')

def scene_glow(cv, rng, thr=0.78, k=0.55, vig=0.45):
    bloom(cv, thr, 10, k); finish(cv, rng, vig=vig)

# ------------------------------------------------------------ 머리 단면(오른쪽을 봄)
TONGUE = chaikin([(118, 80), (84, 74), (44, 72), (12, 82), (-4, 110), (14, 140), (60, 130), (100, 112), (124, 92)], 3, True)
PALATE = [(124, 54), (96, 50), (60, 48), (30, 50)]
SOFTP = [(30, 50), (14, 58), (4, 72)]

def head_sag(cv, cam, t, skin_a=0.9, brain_a=1.0, brain_dim=0.0, cold=0.0, brain=True, front_glow=0.0):
    """옆머리 단면: 피부 → 머리뼈 속 뇌 → 코안 → 입천장(단단·물렁) → 혀 → 목구멍 → 척추."""
    pts = head_side(cv, cam, SKIN * 0.95, a=skin_a, soft=14)
    # 안쪽 어두운 공간들
    nasal = chaikin([(140, 6), (100, -8), (40, -10), (14, 4), (16, 44), (60, 44), (120, 46), (150, 28)], 3, True)
    puff_poly(cv, [cam.p(*q) for q in nasal], C('#3a1a24'), soft=cam.s(8), spec=0.1, rim=0.1, a=0.85 * skin_a)
    for k in range(3):       # 코선반
        y0 = 2 + k * 14
        ellipse_puff(cv, *cam.p(70 - k * 4, y0 + 4), cam.s(42 - k * 4), cam.s(5), PAL * 0.85, ang=0.05, a=0.9 * skin_a, spec=0.5)
    oral = chaikin([(132, 62), (100, 54), (50, 52), (24, 60), (6, 80), (4, 110), (20, 84), (60, 76), (126, 80)], 2, True)
    puff_poly(cv, [cam.p(*q) for q in oral], C('#4a1a24'), soft=cam.s(5), spec=0.1, rim=0.1, a=0.9 * skin_a)
    phx = [cam.p(*q) for q in [(2, 10), (-4, 70), (-2, 130), (0, 200), (4, 250)]]
    vtube(cv, phx, cam.s(11), C('#3a1520'), a=0.9 * skin_a, spec=0.05, rim=0.0)
    for i in range(6):       # 목뼈
        y = 30 + i * 36
        puff_poly(cv, round_rect_pts(*cam.p(-62, y), *cam.p(-30, y + 28), cam.s(6)), C('#efe2cc'), soft=cam.s(5), spec=0.5, a=0.95 * skin_a)
    puff_poly(cv, [cam.p(*q) for q in TONGUE], C('#e8737e'), soft=cam.s(12), spec=0.6, rim=0.4, sss=0.4, a=skin_a)
    # 단단입천장(뼈+점막) · 물렁입천장
    pal = [cam.p(*q) for q in PALATE]
    vtube(cv, pal, cam.s(6.5), C('#f4e8d6'), a=skin_a, spec=0.6)
    vtube(cv, [cam.p(x, y + 6) for x, y in PALATE], cam.s(3.5), MUC, a=skin_a, spec=0.5)
    vtube(cv, [cam.p(*q) for q in SOFTP], [cam.s(6), cam.s(5), cam.s(4)], MUC, a=skin_a, spec=0.5)
    for (x, y) in ((126, 58), (126, 76)):    # 앞니
        puff_poly(cv, round_rect_pts(*cam.p(x - 4, y - 7), *cam.p(x + 4, y + 7), cam.s(3)), C('#ffffff'), soft=cam.s(2), spec=0.8, a=skin_a)
    if cold > 0:
        glow_line(cv, [cam.p(x, y + 6) for x, y in PALATE + SOFTP[1:]], ICE, w=max(2, cam.s(5)), k=0.9 * cold, blur_r=max(3, cam.s(10)), a=0.8 * cold)
    # 뇌
    if brain:
        brain_side(cv, cam, -12, -90, s=0.68, t=t, a=brain_a, dim=brain_dim, stem=True, front_glow=front_glow)
    return pts

def side_face(cv, cam, t, mood='smile', a=1.0):
    """옆얼굴 눈·눈썹·볼·입(머리 오른쪽 봄)."""
    ex, ey = cam.p(98, -36)
    if mood == 'pain':
        for dy in (-1, 1): tube(cv, [(ex - cam.s(10), ey + dy * cam.s(6)), (ex + cam.s(8), ey)], cam.s(2.6), C('#2a1424'), a=a, spec=0.3)
        tube(cv, [cam.p(84, -60), cam.p(108, -52)], cam.s(3), HAIR, a=a, spec=0.3)
    elif mood == 'calm':
        tube(cv, bez((ex - cam.s(9), ey), (ex, ey + cam.s(7)), (ex + cam.s(9), ey), 10), cam.s(2.6), C('#2a1424'), a=a, spec=0.3)
        tube(cv, [cam.p(84, -58), cam.p(108, -60)], cam.s(3), HAIR, a=a, spec=0.3)
    else:
        sphere(cv, ex, ey, cam.s(11), C('#ffffff'), a, 0.6, 0.2, squash=1.15)
        sphere(cv, ex + cam.s(4), ey + cam.s(1), cam.s(7), C('#1c1020'), a, 0.9, 0.2, squash=1.15)
        glow_dot(cv, ex + cam.s(1), ey - cam.s(4), cam.s(2.5), C('#ffffff'), a)
        tube(cv, [cam.p(84, -58), cam.p(108, -62)], cam.s(3), HAIR, a=a, spec=0.3)
    glow_dot(cv, *cam.p(96, 4), cam.s(14), C('#ff4f7a'), 0.4 * a)

def cone(cv, x, y, s, t, ang=0.6, scoop=PINK, bite=0.0, face_mood=None, drip=True):
    """아이스크림 콘(와플 무늬) + 동그란 한 덩이. (x,y)=덩이 가운데, ang=콘 방향(아래쪽 기준 회전)."""
    ca, sa = math.cos(ang), math.sin(ang)
    R = lambda px, py: (x + (px * ca - py * sa) * s, y + (px * sa + py * ca) * s)
    cpts = [R(-34, 10), R(34, 10), R(0, 120)]
    puff_poly(cv, cpts, CONE, soft=8 * s, spec=0.5, rim=0.4, col2=CONE * 0.75)
    for k in range(1, 5):
        f = k / 5
        tube(cv, [R(-34 + 34 * f, 10 + 110 * f), R(34 * (1 - f) * 0 + 34 - 0, 10)][::-1], max(1, 1.6 * s), CONE * 0.6, a=0.6, spec=0.2, rim=0)
        tube(cv, [R(34 - 34 * f, 10 + 110 * f), R(-34, 10)], max(1, 1.6 * s), CONE * 0.6, a=0.6, spec=0.2, rim=0)
    bl = [(R(-38, 6)), (R(-20, -2)), (R(0, 4)), (R(20, -2)), (R(38, 6))]
    pts = [(*R(0, -24), 40 * s), (*R(-24, -6), 26 * s), (*R(24, -6), 26 * s), (*R(0, 4), 30 * s)]
    if bite > 0: pts = [(px, py, r * (1 - 0.25 * bite)) for px, py, r in pts]
    soft_blob(cv, pts, scoop, spec=0.7, rim=0.5, sss=0.4, col2=scoop * 0.8)
    if drip:
        dy = 10 + 8 * math.sin(t * 2)
        sphere(cv, *R(-26, 14 + dy), 7 * s, scoop * 0.95, 1, 0.8, 0.4, squash=1.3)
    for k in range(5):
        sphere(cv, *R(-20 + 10 * k, -40 + 6 * math.sin(k * 2)), 3 * s, (C('#ff6a9a'), C('#6ae0ff'), C('#ffe66a'))[k % 3], 1, 0.8, 0.3, squash=0.5)
    if face_mood: face(cv, *R(0, -14), 34 * s, t, face_mood)

def frost(cv, x, y, r, t, k=1.0, seed=0):
    R = np.random.default_rng(seed)
    for i in range(8):
        a_ = R.uniform(0, 6.28) + t * R.uniform(-1, 1); rr = r * R.uniform(0.3, 1.2)
        snowflake(cv, x + rr * math.cos(a_), y + rr * math.sin(a_), R.uniform(5, 10), FROST, a=k * (0.6 + 0.4 * math.sin(t * 5 + i)), rot=t + i)
    glow_dot(cv, x, y, r * 0.8, ICE, 0.35 * k)

# ------------------------------------------------------------ 장면
def icecream_bite_forehead(c):
    """훅: 아이스크림을 덥석 → 입에서 찬 기운, 이마에 '찌릿' 통증 별(아래 2/3)."""
    k = sstep(0.12, 0.35, c.u); sh = 2.0 * math.sin(c.t * 50) * k
    cam = cam_push(c.cv, c.u, 0.86, 0.98, cx=(30 + sh, 40 + sh), cy=(-60, -45))
    bg(c.cv, '#1a2448', '#06080f', glow='#4a6ad0', glow_xy=(0.7, 0.55), glow_r=0.8)
    particles(c.cv, 4, 16, c.t, FROST, area=(0, 160, 720, 550), r=(1, 2.4), speed=(-6, -14), a=0.4)
    head_side(c.cv, cam, SKIN, a=1.0, soft=16)
    ear_hair(c.cv, cam, c.t)
    side_face(c.cv, cam, c.t, 'pain' if k > 0.5 else 'smile')
    ellipse_puff(c.cv, *cam.p(130, 70), cam.s(9), cam.s(5 + 5 * (1 - k)), C('#5a1222'), spec=0.4)
    bx = lerp(250, 180, eout(sstep(0.0, 0.2, c.u)))
    cone(c.cv, *cam.p(bx, 70), cam.s(1.0), c.t, ang=0.5, bite=k)
    if k > 0:
        mx, my = cam.p(150, 66); frost(c.cv, mx, my, cam.s(50), c.t, k)
        fx, fy = cam.p(104, -120)
        pain_burst(c.cv, fx, fy, cam.s(30) * (0.8 + 0.2 * k), c.t, k=k)
        bolt(c.cv, fx - cam.s(50), fy - cam.s(40), cam.s(18), a=k, ang=-0.4); bolt(c.cv, fx + cam.s(52), fy - cam.s(30), cam.s(15), a=k, ang=0.5)
    c.cv *= 1.1; scene_glow(c.cv, c.rng, 0.75, 0.55, 0.3)

def card(cv, cx, cy, w, h, flip, draw_front, draw_back, t):
    """카드 뒤집기: flip 0..1 (0.5에서 옆면)."""
    ang = flip * math.pi; sx = abs(math.cos(ang)); front = ang < math.pi / 2
    if sx < 0.02: sx = 0.02
    lay = np.zeros_like(cv); lay[:] = cv
    W2 = w / 2 * sx
    puff_poly(cv, round_rect_pts(cx - W2 + 10, cy - h / 2 + 14, cx + W2 + 10, cy + h / 2 + 14, min(22, W2)), C('#000000'), soft=12, spec=0, rim=0, a=0.35)
    col = C('#ffffff') if front else C('#e8f6ff')
    puff_poly(cv, round_rect_pts(cx - W2, cy - h / 2, cx + W2, cy + h / 2, min(22, W2)), col, soft=10, spec=0.6, rim=0.5, col2=col * 0.88)
    if sx > 0.25:
        sub = np.zeros_like(cv); sub[:] = cv
        (draw_front if front else draw_back)(sub, cx, cy, t)
        # 가로로 눌러 붙이기
        x0, x1 = int(cx - w / 2), int(cx + w / 2); y0, y1 = int(cy - h / 2), int(cy + h / 2)
        reg = sub[y0:y1, x0:x1]
        nw = max(2, int((x1 - x0) * sx)); from PIL import Image as _I
        im = u8(reg).resize((nw, y1 - y0), _I.BILINEAR); r2 = f32(im)
        xx0 = int(cx - nw / 2)
        cv[y0:y1, xx0:xx0 + nw] = r2
        cv[y0:y1, xx0:xx0 + nw] *= (0.75 + 0.25 * sx)

def icd_label_flip(c):
    """정식 이름: '별명' 카드(아이스크림)가 휙 뒤집혀 '정식 이름' 카드(눈송이+머리)로."""
    cam = cam_push(c.cv, c.u, 1.0, 1.06, cx=(0, 0), cy=(0, 0))
    bg(c.cv, '#1a2448', '#06080f', glow='#5a7ad8', glow_xy=(0.5, 0.45), glow_r=0.8)
    particles(c.cv, 8, 20, c.t, FROST, r=(1, 2.4), speed=(-5, -12), a=0.4)
    flip = ease(sstep(0.18, 0.55, c.u))
    def front(cv, x, y, t):
        cone(cv, x, y - 10, 1.0, t, ang=0.0, drip=False)
        tag(cv, '별명', x, y + 150, (0.95, 0.45, 0.6), 32)
    def back(cv, x, y, t):
        snowflake(cv, x, y - 40, 70, C('#5ab8ff'), rot=t * 0.8)
        glow_dot(cv, x, y - 40, 60, ICE, 0.3)
        tag(cv, '정식 이름', x, y + 150, (0.2, 0.5, 0.85), 32)
    wob = 0.03 * math.sin(c.t * 2)
    card(c.cv, 360, 275 + 8 * math.sin(c.t * 2.2), 300, 420, flip, front, back, c.t)
    if flip > 0.95: sparkles(c.cv, c.t, 360, 275, 210, 230, n=8)
    scene_glow(c.cv, c.rng, 0.82, 0.45)

def palate_cold_touch(c):
    """입천장에 닿으면: 입 단면 가까이, 아이스크림이 입천장에 닿고 차가운 빛이 입천장을 따라 번짐."""
    cam = cam_push(c.cv, c.u, 1.7, 1.95, cx=(70, 60), cy=(50, 50), rot=(0.03, 0.0))
    bg(c.cv, '#140c18', '#050308', glow='#3a2050', glow_xy=(0.5, 0.5), glow_r=0.8)
    cold = ease(sstep(0.15, 0.75, c.u))
    head_sag(c.cv, cam, c.t, brain=False, cold=cold)
    x = lerp(170, 100, eout(sstep(0.0, 0.3, c.u)))
    soft_blob(c.cv, [(*cam.p(x, 62), cam.s(16)), (*cam.p(x + 20, 64), cam.s(14)), (*cam.p(x + 46, 66), cam.s(12))], PINK, spec=0.8, rim=0.5, sss=0.4)
    frost(c.cv, *cam.p(x, 54), cam.s(30), c.t, cold, seed=2)
    for i in range(6):
        ph = (c.t * 0.7 + i / 6) % 1
        snowflake(c.cv, *cam.p(110 - 100 * ph * cold, 44 - 6 * math.sin(i)), cam.s(4), FROST, a=cold * (1 - ph), rot=c.t * 2 + i)
    if c.u > 0.3: tag(c.cv, '입천장', *cam.p(60, 18), (0.25, 0.55, 0.85), 32, pop=pop_k(c.u, 0.3))
    scene_glow(c.cv, c.rng, 0.78, 0.55)

def palate_slab(cv, cam, t, rad_k, cold=0.0, warm=0.0):
    """입천장 점막 가까이: 위 분홍 조직 + 작은 혈관 그물, 아래는 차가운 아이스크림 면."""
    bg(cv, '#2a0f18', '#0a0406', glow='#6a2238', glow_xy=(0.5, 0.35), glow_r=0.8)
    layer(cv, lambda xs: cam.p(0, -230)[1] + 8 * np.sin(xs * 0.02 + t), '#c76a76', '#8a3a48', a=1.0, spec=0.2)
    layer(cv, lambda xs: cam.p(0, -60)[1] + 6 * np.sin(xs * 0.025 + 1), '#f2a0a8', '#e08088', thick=cam.s(120), a=1.0, spec=0.35)
    R = np.random.default_rng(3)
    for i in range(9):       # 상피 세포 줄
        pass
    ys = [-150, -110, -70]
    for j, y in enumerate(ys):
        pts = [cam.p(x, y + 14 * math.sin(x * 0.012 + j * 2)) for x in np.linspace(-520, 520, 26)]
        vtube(cv, pts, cam.s(16 - 3 * j) * rad_k, ART * (0.9 + 0.1 * j), spec=0.7, rim=0.45)
        for b in range(5):
            bx = -400 + b * 200 + j * 60; by = y + 14 * math.sin(bx * 0.012 + j * 2)
            vtube(cv, [cam.p(bx, by), cam.p(bx + 50, by + 50), cam.p(bx + 70, by + 100)], [cam.s(8) * rad_k, cam.s(6) * rad_k, cam.s(5) * rad_k], ART, spec=0.6)
    for i in range(14):      # 피 알갱이
        ph = (R.uniform() + t * (0.4 + 0.8 * rad_k)) % 1; j = i % 3; y = ys[j]
        x = -520 + 1040 * ph
        sphere(cv, *cam.p(x, y + 14 * math.sin(x * 0.012 + j * 2)), cam.s(6) * min(1.3, rad_k), C('#ff8a8a'), 0.9, 0.8, 0.4, squash=0.7)
    H, W = cv.shape[:2]; iy = int(cam.p(0, 60)[1])
    if iy < H:
        hh = H - iy; g = np.linspace(0, 1, hh, dtype=np.float32)[:, None, None]
        ice = C('#eaf8ff') * (1 - g) + C('#9fd8f5') * g
        cv[iy:] = cv[iy:] * 0.08 + ice * 0.92
        cv[iy:iy + 4] += 0.3
        R2 = np.random.default_rng(8)
        for i in range(12):
            sparkle(cv, R2.uniform(20, W - 20), iy + R2.uniform(10, hh - 5), R2.uniform(6, 12), C('#ffffff'), 0.5 + 0.5 * math.sin(t * 4 + i))
    if cold > 0:
        g = np.clip(1 - (np.arange(H) - iy + 0.0) / -260.0, 0, 1)[:, None, None]
        cv += ICE * 0.35 * cold * np.clip((np.arange(H)[:, None, None] - (iy - 260)) / 260, 0, 1) * (np.arange(H)[:, None, None] < iy)
        particles(cv, 6, 14, t, FROST, area=(0, iy - 200, W, iy), r=(1, 2.5), speed=(-10, -25), a=0.6 * cold)
    if warm > 0:
        glow_dot(cv, W / 2, cam.p(0, -110)[1], 300, C('#ff5a4a'), 0.3 * warm)

def palate_vessel_constrict(c):
    """작은 혈관이 확 조임: 입천장 점막 속 혈관들이 차가움에 가늘어짐(피 흐름 느려짐)."""
    cam = cam_push(c.cv, c.u, 1.0, 1.1, cx=(-30, 20), cy=(-40, -50))
    k = ease(sstep(0.05, 0.5, c.u))
    palate_slab(c.cv, cam, c.t, 1 - 0.55 * k, cold=0.5 + 0.5 * k)
    for sg in (-1, 1):
        x = 360 + sg * 210; y = cam.p(0, -110)[1]
        arrow(c.cv, x, y - 80, x, y - 30, col=(0.6, 0.9, 1), w=6, a=k); arrow(c.cv, x, y + 80, x, y + 30, col=(0.6, 0.9, 1), w=6, a=k)
    if c.u > 0.3: tag(c.cv, '수축', 360, 60, (0.25, 0.55, 0.85), 34, pop=pop_k(c.u, 0.3))
    scene_glow(c.cv, c.rng, 0.8, 0.5)

def vessel_rebound_dilate(c):
    """다시 빠르게 넓어짐: 가늘어졌던 혈관이 확 부풀고 붉은 열 파동."""
    cam = cam_push(c.cv, c.u, 1.1, 1.22, cx=(20, -20), cy=(-50, -70), rot=(0.0, 0.03))
    k = overshoot(sstep(0.05, 0.4, c.u), 2.0)
    rad = lerp(0.45, 1.35, k) + 0.04 * math.sin(c.t * 9)
    palate_slab(c.cv, cam, c.t, rad, cold=0.4 * (1 - k), warm=min(1, k))
    rings(c.cv, 360, cam.p(0, -110)[1], c.t, C('#ff7a5a'), n=3, rate=1.3, r0=40, maxr=320, w=6, k=0.5 * min(1, k), sq=0.5)
    for sg in (-1, 1):
        x = 360 + sg * 210; y = cam.p(0, -110)[1]
        arrow(c.cv, x, y - 26, x, y - 76, col=(1, 0.6, 0.4), w=6, a=min(1, k)); arrow(c.cv, x, y + 26, x, y + 76, col=(1, 0.6, 0.4), w=6, a=min(1, k))
    if c.u > 0.3: tag(c.cv, '확장', 360, 60, (0.85, 0.3, 0.25), 34, pop=pop_k(c.u, 0.3))
    scene_glow(c.cv, c.rng, 0.8, 0.5)

TRI_G = (-2, -30)
V1 = chaikin([TRI_G, (40, -58), (80, -88), (110, -120)], 3)
V2 = chaikin([TRI_G, (40, -16), (78, 16), (96, 44)], 3)
V3 = chaikin([TRI_G, (24, 30), (60, 80), (104, 108)], 3)
ROOT = chaikin([TRI_G, (-22, -32), (-38, -36)], 2)

def trigeminal(cv, cam, t, k=1.0, glow_v1=0.0):
    for br, w in ((V1, 4.2), (V2, 4.6), (V3, 4.2), (ROOT, 6)):
        tube(cv, [cam.p(*p) for p in br], cam.s(w), NRV * 0.95, a=k, spec=0.8, rim=0.5)
    sphere(cv, *cam.p(*TRI_G), cam.s(12), NRV, k, 0.8, 0.5)
    if glow_v1 > 0: glow_line(cv, [cam.p(*p) for p in V1], PAIN, w=cam.s(4), k=glow_v1, blur_r=cam.s(8), a=0.0)

def trigeminal_path(c):
    """삼차신경을 타고 뇌로: 반투명 머리 속 노란 신경(세 가지), 입천장에서 난 신호가 가지를 타고 신경절 → 뇌줄기로."""
    cam = cam_push(c.cv, c.u, 1.12, 1.25, cx=(20, 10), cy=(-30, -20), rot=(0.0, -0.03))
    bg(c.cv, '#0e1426', '#03050a', glow='#2a3a70', glow_xy=(0.5, 0.45), glow_r=0.8)
    head_sag(c.cv, cam, c.t, skin_a=0.75, brain_a=0.55, cold=0.7)
    trigeminal(c.cv, cam, c.t)
    path = [cam.p(*p) for p in list(V2[::-1]) + list(ROOT[1:])]
    pulse_along(c.cv, path, (c.t * 0.9) % 1, ICE * 0.6 + C('#ffffff') * 0.4, r=cam.s(9), n=2, spacing=0.5)
    glow_dot(c.cv, *cam.p(-38, -36), cam.s(22), NRV, 0.4 + 0.3 * math.sin(c.t * 8))
    if c.u > 0.3: tag(c.cv, '삼차신경', *cam.p(70, -165), (0.85, 0.6, 0.1), 32, pop=pop_k(c.u, 0.3))
    scene_glow(c.cv, c.rng, 0.78, 0.55)

def brain_misread(c):
    """뇌의 착각: 아래에서 올라온 신호를 받은 뇌가 앞쪽(이마 쪽)을 빨갛게 켬, 물음표가 빙글."""
    cam = cam_push(c.cv, c.u, 1.45, 1.6, cx=(10, 30), cy=(-40, -50))
    bg(c.cv, '#160f2a', '#05030a', glow='#4a2a7a', glow_xy=(0.5, 0.4), glow_r=0.8)
    fg = ease(sstep(0.25, 0.7, c.u))
    brain_side(c.cv, cam, 0, -40, s=1.0, t=c.t, front_glow=fg * (1.2 + 0.3 * math.sin(c.t * 9)))
    sig = [cam.p(-40, 200), cam.p(-38, 140), cam.p(-30, 60), cam.p(0, 0), cam.p(60, -40), cam.p(95, -60)]
    pulse_along(c.cv, sig, clamp(c.u * 1.3), NRV, r=cam.s(10), n=1)
    if fg > 0:
        px, py = cam.p(95, -55); glow_dot(c.cv, px, py, cam.s(60), PAIN, 0.45 * fg)
        rings(c.cv, px, py, c.t, PAIN, n=2, rate=1.4, r0=cam.s(30), maxr=cam.s(110), w=4, k=0.6 * fg)
    for i in range(3):
        q = c.t * 1.8 + i * 2.1
        puff_text(c.cv, '?', *cam.p(0 + 160 * math.cos(q), -110 + 40 * math.sin(q)), cam.s(46), C('#d0c0ff'), a=sstep(0.1, 0.3, c.u), col2=C('#8a6ae0'))
    tag(c.cv, '착각', 360, 495, (0.55, 0.35, 0.85), 34, pop=pop_k(c.u, 0.45))
    scene_glow(c.cv, c.rng, 0.78, 0.55)

def referred_pain_map(c):
    """연관통: 진짜 자극은 입천장(파랑), 느끼는 아픔은 이마(빨강) — 둘을 잇는 점선."""
    cam = cam_push(c.cv, c.u, 1.0, 1.08, cx=(30, 40), cy=(-40, -30))
    bg(c.cv, '#121a30', '#04060c', glow='#2a3f7a', glow_xy=(0.5, 0.45), glow_r=0.8)
    head_sag(c.cv, cam, c.t, skin_a=0.85, brain_a=0.5, cold=0.9)
    ear_hair(c.cv, cam, c.t, a=0.5)
    side_face(c.cv, cam, c.t, 'pain')
    sx, sy = cam.p(80, 54); fx, fy = cam.p(108, -118)
    glow_dot(c.cv, sx, sy, cam.s(28), ICE, 0.8); sphere(c.cv, sx, sy, cam.s(9), ICE, 1, 0.9, 0.5)
    glow_dot(c.cv, fx, fy, cam.s(50), PAIN, 0.6 * (0.8 + 0.2 * math.sin(c.t * 9))); pain_burst(c.cv, fx, fy, cam.s(24), c.t, k=0.9)
    arc = [cam.p(*q) for q in bez((80, 54), (230, 20), (210, -170), 30, p3=(116, -128))]
    n = int(len(arc) * clamp(0.2 + c.u * 1.3));
    if n > 2: dash_line(c.cv, arc[:n], C('#ffffff'), w=4, phase=-c.t * 40, a=0.9)
    if n > 2: glow_dot(c.cv, *arc[n - 1], cam.s(8), C('#ffffff'), 1.0)
    tag(c.cv, '연관통', *cam.p(250, -40), (0.85, 0.3, 0.35), 32, pop=pop_k(c.u, 0.4))
    scene_glow(c.cv, c.rng, 0.78, 0.55)

def ice_glass(cv, x, y, w, h, t, straw=True, level=0.8):
    """얼음물 유리컵: (x,y)=바닥 가운데."""
    x0, x1 = x - w / 2, x + w / 2; yt = y - h
    cv[int(yt):int(y), int(x0):int(x1)] = cv[int(yt):int(y), int(x0):int(x1)] * 0.85 + C('#9fd4ff') * 0.04
    ly = y - h * level
    xs = np.linspace(x0 + 4, x1 - 4, 30); wv = ly + 3 * np.sin(xs * 0.06 + t * 3)
    puff_poly(cv, [(x0 + 4, y - 4)] + list(zip(xs, wv)) + [(x1 - 4, y - 4)], C('#9fe2ff'), soft=12, spec=0.8, rim=0.6, sss=0.4, a=0.55, col2=C('#4aa8e0'))
    R = np.random.default_rng(5)
    for i in range(4):     # 얼음
        cx = x0 + w * (0.25 + 0.17 * i) + 6 * math.sin(t * 1.3 + i); cy = ly + 10 + 6 * math.sin(t * 1.7 + i * 2)
        sz = 26 + 4 * (i % 2); rot = 0.3 * math.sin(t + i)
        q = [(cx + sz * math.cos(rot + k * 1.5708 + 0.785) * 0.75, cy + sz * math.sin(rot + k * 1.5708 + 0.785) * 0.75) for k in range(4)]
        puff_poly(cv, q, C('#e8f8ff'), soft=7, spec=0.95, rim=0.9, a=0.75)
    for i in range(8):
        ph = (R.uniform() + t * 0.4) % 1
        bubble(cv, R.uniform(x0 + 10, x1 - 10), y - 10 - (y - 10 - ly) * ph, R.uniform(2, 4), 0.5)
    if straw:
        sp = [(x + w * 0.18, y - 20), (x + w * 0.3, yt - 60), (x + w * 0.5, yt - 110)]
        vtube(cv, sp, 9, C('#ff5a7a'), spec=0.8, rim=0.5)
        for k in range(5):
            f = 0.15 + k * 0.17; px = sp[0][0] + (sp[1][0] - sp[0][0]) * f * 1.0; py = sp[0][1] + (sp[1][1] - sp[0][1]) * f
            tube(cv, [(px - 8, py - 3), (px + 8, py + 3)], 2.5, C('#ffffff'), a=0.8, spec=0.6)
    for xx_ in (x0, x1): tube(cv, [(xx_, yt), (xx_, y)], 3, C('#d8f0ff'), a=0.55, spec=0.95)
    tube(cv, [(x0, y), (x1, y)], 4, C('#d8f0ff'), a=0.55, spec=0.95)
    ellipse_puff(cv, x, yt, w / 2 + 2, 10, C('#d8f0ff'), a=0.3, spec=0.95, soft=4)
    tube(cv, [(x0 + w * 0.14, yt + 16), (x0 + w * 0.14, y - 16)], 6, C('#ffffff'), a=0.2, spec=1.0)
    for i in range(6):     # 물방울 맺힘
        sphere(cv, x0 + 6 + R.uniform(0, w - 12), yt + R.uniform(20, h - 20), R.uniform(2, 3.5), C('#e8f8ff'), 0.6, 0.95, 0.6)

def lab_ice_straw(c):
    """2012년 하버드 작은 실험: 실험실 탁자 위 빨대 꽂힌 얼음물, 뒤엔 흐린 플라스크."""
    cam = cam_push(c.cv, c.u, 1.0, 1.1, cx=(0, 0), cy=(0, -15), rot=(0.02, -0.01))
    bg(c.cv, '#0f1e30', '#04080d', glow='#2a5a8a', glow_xy=(0.5, 0.35), glow_r=0.8)
    back = c.cv.copy()
    for i, (x, col) in enumerate(((120, C('#5affb0')), (560, C('#ff8ad0')), (640, C('#ffd45a')))):
        beaker(back, x, 420, 90, 150, 0.5, c.t + i, col)
    c.cv[:] = blur(back, 6)
    poly(c.cv, [(0, 420), (720, 420), (720, 550), (0, 550)], C('#2a3a50'))
    c.cv[420:424] += 0.15
    x, y = cam.p(0, 150)
    poly(c.cv, [(x - 90, 422), (x + 100, 422), (x + 110, 434), (x - 80, 434)], C('#000000'), a=0.35, blur_r=6)
    ice_glass(c.cv, x, 422, cam.s(170), cam.s(240), c.t)
    k = pop_k(c.u, 0.25)
    if k > 0: puff_text(c.cv, '2012', 200, 72 + 6 * math.sin(c.t * 2), 64 * min(1.1, k), C('#ffffff'), col2=C('#b8d8ff'))
    scene_glow(c.cv, c.rng, 0.82, 0.5)

def straw_palate(c):
    """성인 13명이 빨대로 얼음물: 입 단면에 빨대, 얼음물이 입천장에 쏴~ + 아래에 사람 13명이 차례로."""
    cam = cam_push(c.cv, c.u, 1.55, 1.7, cx=(80, 70), cy=(30, 30))
    bg(c.cv, '#0e1426', '#03050a', glow='#2a3a70', glow_xy=(0.5, 0.4), glow_r=0.8)
    cold = ease(sstep(0.1, 0.5, c.u))
    head_sag(c.cv, cam, c.t, brain=False, cold=cold)
    vtube(c.cv, [cam.p(300, 120), cam.p(140, 78), cam.p(110, 70)], cam.s(7), C('#ff5a7a'), spec=0.8)
    R = np.random.default_rng(1)
    for i in range(18):
        ph = (R.uniform() + c.t * 1.4) % 1
        x = 110 - 50 * ph; y = 70 - 16 * math.sin(ph * 2.6) + R.uniform(-3, 3)
        sphere(c.cv, *cam.p(x, y), cam.s(3.2), ICE, 0.8 * min(1, (1 - ph) * 4), 0.95, 0.7)
    frost(c.cv, *cam.p(70, 52), cam.s(26), c.t, cold, seed=4)
    n_on = int(clamp((c.u - 0.15) / 0.6) * 13 + 0.999)
    poly(c.cv, round_rect_pts(30, 438, 690, 500, 22), C('#060a16'), a=0.62, blur_r=6)
    for i in range(13):
        x = 70 + i * 48; y = 470 + 4 * math.sin(c.t * 4 + i)
        on = i < n_on
        person_icon(c.cv, x, y, 15, C('#7fd0ff') if on else C('#4a5a7a'), a=1.0 if on else 0.6)
    if n_on >= 13: puff_text(c.cv, '13명', 110, 60, 44, C('#ffe14a'), col2=C('#ff9a2a'))
    scene_glow(c.cv, c.rng, 0.8, 0.5)

ACA = chaikin([(-10, -12), (50, -28), (94, -72), (86, -124), (30, -150), (-50, -150), (-100, -124)], 3)

def brain_artery(cv, cam, t, rad, flow, pain=0.0, calm=0.0):
    brain_side(cv, cam, 0, -40, s=1.15, t=t, a=0.55)
    pp = [cam.p(*p) for p in ACA]
    vtube(cv, [cam.p(-60, 220), cam.p(-40, 120), cam.p(-20, -10)], cam.s(9), ART, spec=0.7)
    col = mixc(ART, C('#6fd6ff'), calm * 0.5)
    vtube(cv, pp, [cam.s(rad * (1 - 0.35 * i / len(pp))) for i in range(len(pp))], col, spec=0.8, rim=0.5)
    for k, i in enumerate(range(6, len(pp) - 2, 9)):
        d = np.array(pp[i + 1]) - np.array(pp[i]); n = np.array([-d[1], d[0]]) / (np.hypot(*d) + 1e-6)
        tube(cv, [pp[i], (pp[i][0] + n[0] * cam.s(40), pp[i][1] + n[1] * cam.s(40))], cam.s(rad * 0.35), col, spec=0.7)
    R = np.random.default_rng(3)
    for i in range(int(10 + 10 * flow)):
        ph = (R.uniform() + t * (0.4 + 0.9 * flow)) % 1; j = int(ph * (len(pp) - 1))
        sphere(cv, *pp[j], cam.s(rad * 0.45), C('#ffb0b0'), 0.85, 0.9, 0.4)
    if pain > 0:
        px, py = cam.p(95, -90); glow_dot(cv, px, py, cam.s(70), PAIN, 0.4 * pain)
        bolt(cv, px + cam.s(60), py - cam.s(50), cam.s(20), a=pain, ang=0.4 + 0.1 * math.sin(t * 9))
    if calm > 0:
        glow_dot(cv, *cam.p(40, -90), cam.s(110), C('#6fd6ff'), 0.25 * calm)

def anterior_artery_dilate(c):
    """뇌 앞쪽 동맥이 갑자기 넓어짐: 반투명 뇌 속 전대뇌동맥이 불쑥 굵어지고 피가 빨리 흐름."""
    k = overshoot(sstep(0.08, 0.45, c.u), 2.0)
    cam = cam_push(c.cv, c.u, 1.15, 1.3, cx=(0, 20), cy=(-60, -70), rot=(0.02, -0.02))
    bg(c.cv, '#1a0c1c', '#050308', glow='#5a1a40', glow_xy=(0.5, 0.4), glow_r=0.8)
    brain_artery(c.cv, cam, c.t, lerp(6, 13, k) + 0.4 * math.sin(c.t * 9), flow=min(1, k), pain=min(1, k))
    rings(c.cv, *cam.p(70, -100), c.t, C('#ff7a6a'), n=2, rate=1.3, r0=cam.s(30), maxr=cam.s(120), w=4, k=0.5 * min(1, k))
    tag(c.cv, '앞쪽 동맥', 360, 495, (0.85, 0.25, 0.3), 32, pop=pop_k(c.u, 0.3))
    scene_glow(c.cv, c.rng, 0.78, 0.55)

def artery_constrict_relief(c):
    """다시 좁아지자 통증 사라짐: 동맥이 원래 굵기로, 붉은 빛이 푸르게 가라앉고 반짝."""
    k = ease(sstep(0.05, 0.55, c.u))
    cam = cam_push(c.cv, c.u, 1.3, 1.18, cx=(20, 0), cy=(-70, -60), rot=(-0.02, 0.01))
    bg(c.cv, '#0f1424', '#030508', glow=('#3a2a5a' if k < 0.5 else '#1f4a6a'), glow_xy=(0.5, 0.4), glow_r=0.8)
    brain_artery(c.cv, cam, c.t, lerp(13, 6, k), flow=1 - 0.6 * k, pain=1 - k, calm=k)
    if k > 0.6: sparkles(c.cv, c.t, *cam.p(30, -90), cam.s(150), cam.s(90), n=7, col=C('#cff6ff'))
    tag(c.cv, '사라짐', 360, 495, (0.2, 0.6, 0.8), 34, pop=pop_k(c.u, 0.55))
    scene_glow(c.cv, c.rng, 0.8, 0.55)

def timer_fade_out(c):
    """보통 1~2분이면 사라짐: 2분짜리 초시계가 돌고, 옆 얼굴의 아픔 표시가 점점 옅어져 웃음."""
    cam = cam_push(c.cv, c.u, 1.0, 1.08, cx=(0, 0), cy=(-10, -20))
    bg(c.cv, '#101a30', '#04060c', glow='#2a4a7a', glow_xy=(0.5, 0.45), glow_r=0.8)
    frac = 0.04 + 0.96 * ease(c.u)
    sx, sy = cam.p(-150, 10); r = cam.s(135)
    stopwatch(c.cv, sx, sy, r, frac, c.t, ticks=12)
    text(c.cv, '1분', sx, sy + r * 0.55, 26, (0.2, 0.3, 0.45), 0)
    text(c.cv, '2분', sx, sy - r * 0.55, 26, (0.2, 0.3, 0.45), 0)
    pain = 1 - ease(sstep(0.2, 0.85, c.u))
    hx, hy = cam.p(170, 10)
    person_icon(c.cv, hx, hy - cam.s(40), cam.s(80), C('#ffcf9a'), mood=('pain' if pain > 0.5 else 'smile' if pain > 0.15 else 'happy'), t=c.t)
    if pain > 0.02:
        glow_dot(c.cv, hx, hy - cam.s(70), cam.s(70) * pain, PAIN, 0.6 * pain)
        pain_burst(c.cv, hx + cam.s(30), hy - cam.s(90), cam.s(22) * pain, c.t, k=pain)
    else:
        sparkles(c.cv, c.t, hx, hy - cam.s(30), cam.s(110), cam.s(80), n=6)
    tag(c.cv, '1~2분', 360, 500, (0.2, 0.45, 0.8), 34, pop=pop_k(c.u, 0.15))
    scene_glow(c.cv, c.rng, 0.82, 0.5)

def forehead_pain_fade(c):
    """정리: 입천장 신호(파랑)를 뇌가 이마(빨강)로 헷갈린 것 — 빛이 이어졌다가 아픔이 스르르 풀리며 미소."""
    cam = cam_push(c.cv, c.u, 0.92, 1.02, cx=(20, 30), cy=(-50, -50))
    bg(c.cv, '#121a30', '#04060c', glow='#2a3f7a', glow_xy=(0.55, 0.45), glow_r=0.8)
    head_sag(c.cv, cam, c.t, skin_a=0.85, brain_a=0.55, cold=0.8 * (1 - 0.6 * c.u))
    ear_hair(c.cv, cam, c.t, a=0.5)
    pain = 1 - ease(sstep(0.45, 0.95, c.u))
    side_face(c.cv, cam, c.t, 'pain' if pain > 0.5 else 'calm')
    trigeminal(c.cv, cam, c.t, k=0.8)
    path = [cam.p(*p) for p in list(V2[::-1]) + list(ROOT[1:])]
    pulse_along(c.cv, path, (c.t * 1.0) % 1, ICE, r=cam.s(8), n=1)
    fx, fy = cam.p(108, -118)
    if pain > 0.02:
        glow_dot(c.cv, fx, fy, cam.s(50), PAIN, 0.6 * pain); pain_burst(c.cv, fx, fy, cam.s(22) * pain, c.t, k=pain)
    else:
        sparkles(c.cv, c.t, fx, fy, cam.s(60), cam.s(40), n=5)
    puff_text(c.cv, '?', *cam.p(-20, -200 + 6 * math.sin(c.t * 3)), cam.s(60), C('#d0c0ff'), a=0.5 + 0.5 * pain, col2=C('#8a6ae0'))
    tag(c.cv, '헷갈림', *cam.p(220, -60), (0.55, 0.35, 0.85), 32, pop=pop_k(c.u, 0.2))
    scene_glow(c.cv, c.rng, 0.78, 0.55)

def end(c):
    """끝: 귀여운 아이스크림 콘 캐릭터가 '띵~' 부르르 떨다가 활짝 웃으며 통통(위 2/3)."""
    bg(c.cv, '#1a2a4a', '#060a14', glow='#5a7ad8', glow_xy=(0.5, 0.3), glow_r=0.7)
    shiver = clamp(1 - c.t / 1.3); hop = abs(math.sin(c.t * 4.0)) * (1 - shiver)
    sx = 3 * math.sin(c.t * 60) * shiver
    rings(c.cv, 360, 170, c.t, C('#bfe8ff'), n=3, rate=0.8, r0=110, maxr=200, w=3, k=0.35)
    cone(c.cv, 360 + sx, 140 - 30 * hop, 1.45, c.t, ang=0.08 * math.sin(c.t * 2.2), scoop=MINT, face_mood=('pain' if shiver > 0.3 else 'happy'))
    if shiver > 0:
        for i in range(5):
            snowflake(c.cv, 360 + 130 * math.cos(c.t * 2 + i * 1.26), 120 + 60 * math.sin(c.t * 2 + i * 1.26), 9, FROST, a=shiver, rot=c.t * 2)
    sparkles(c.cv, c.t, 360, 165, 270, 120, n=9, col=C('#e8f8ff'))
    particles(c.cv, 77, 16, c.t, FROST, area=(40, 20, 680, 340), r=(1.5, 3.5), speed=(-15, -35), a=0.5)
    bloom(c.cv, 0.8, 10, 0.5); finish(c.cv, c.rng, vig=0.35)

SHOTS = {'icecream_bite_forehead': icecream_bite_forehead, 'icd_label_flip': icd_label_flip, 'palate_cold_touch': palate_cold_touch,
         'palate_vessel_constrict': palate_vessel_constrict, 'vessel_rebound_dilate': vessel_rebound_dilate, 'trigeminal_path': trigeminal_path,
         'brain_misread': brain_misread, 'referred_pain_map': referred_pain_map, 'lab_ice_straw': lab_ice_straw, 'straw_palate': straw_palate,
         'anterior_artery_dilate': anterior_artery_dilate, 'artery_constrict_relief': artery_constrict_relief, 'timer_fade_out': timer_fade_out,
         'forehead_pain_fade': forehead_pain_fade, 'end': end}
