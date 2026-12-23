"""#19 배부르면 졸린 이유 — 장면 모듈.
과학: '피가 위로 몰려 뇌에 모자란다'는 예전 설명은 부정확. 칠면조·고기 한 끼 트립토판은 효과 낼 만큼 많지 않음.
몸엔 이른 오후 생체리듬 하강(post-lunch dip)이 있어 점심을 안 먹어도 졸릴 수 있고, 많이·고탄수화물 식사가 더 심하게 함.
장-뇌 신호·혈당 변화가 뇌 각성 회로에 영향을 준다는 설(유력). 쥐 뇌세포: 포도당이 각성 오렉신 신경을 억제(Burdakov 2006).
초파리: 단백질·소금을 먹은 뒤 잠이 늘어남(Murphy 2016). 정확한 원리는 아직 연구 중.
"""
import math, numpy as np
from bsx import *
from bsx import _box
from _kitE import *

GOLD = C('#ffc94a'); CYAN = C('#6fd6ff'); SLEEPB = C('#8aa8ff'); RED = C('#ff4a3d')
BODY = '#ffcf9a'


# ---------------------------------------------------------------- 사람 캐릭터(책상 앞)
def buddy(cv, x, y, s, t, nod=0.0, sleepy=0.0, col=BODY, mood='plain', yawn=0.0, arms=True):
    """귀여운 반짝 사람 캐릭터(상반신). (x,y)=머리 중심, s=머리 반지름."""
    capsules(cv, [(x, y + s * 1.2, x, y + s * 2.4, s * 0.95, s * 1.15)], C('#5a8ad8'), k=s * 0.2, spec=0.5, rim=0.45, sss=0.2)   # 몸(파란 옷)
    if arms:
        for sg in (-1, 1):
            capsules(cv, [(x + sg * s * 0.95, y + s * 1.5, x + sg * s * 1.25, y + s * 2.3, s * 0.32, s * 0.3)], C('#5a8ad8'), k=s * 0.1, spec=0.5, rim=0.4)
    hy = y + s * 0.25 * nod; hx = x + s * 0.08 * nod
    sphere(cv, hx, hy, s, C(col), 1, 0.55, 0.45, None, 0.4)
    # 머리카락(위 반달)
    B = _box(cv, hx - s, hy - s, hx + s, hy + s)
    if B:
        yy, xx = grid(B); d = np.hypot(xx - hx, yy - hy) / s
        hair = (d < 0.99) & (yy < hy - s * 0.35 + 0.18 * s * np.sin((xx - hx) / s * 5))
        dz = np.sqrt(np.clip(1 - d * d, 0, 1))
        hc = C('#3a2a2a') * (0.55 + 0.6 * dz[..., None] * (1 - (yy - hy + s)[..., None] / (2 * s)))
        m = (hair * np.clip((0.99 - d) * s, 0, 1))[..., None]
        cv[B[1]:B[3], B[0]:B[2]] = cv[B[1]:B[3], B[0]:B[2]] * (1 - m) + hc * m
    face(cv, hx, hy + s * 0.12, s * 0.36, t, mood=mood, blink=1 - sleepy * 0.85 if sleepy < 0.95 else 0.05, blush=0.6, mouth_open=yawn)


def desk(cv, y, t, a=1.0):
    panel(cv, -20, y, 740, 560, 10, '#c98b55', '#6a3e1e', a=a, bevel=0.3, gloss=0.25)


def bowl(cv, x, y, w, t, fill=1.0, kind='rice', steam=True):
    """그릇 + 음식(밥·면)."""
    ell(cv, x, y + w * 0.32, w * 0.55, w * 0.1, C('#000000'), 0.3, 0, 0, 0)
    if fill > 0:
        R = np.random.default_rng(3)
        n = int(150 * fill)
        for i in range(n):
            ang = R.uniform(0, math.pi); rr = R.uniform(0, 1) ** 0.6
            px = x + math.cos(ang) * w * 0.42 * rr * 1.05 * (1 if i % 2 else -1)
            py = y - w * 0.02 - math.sin(ang) * w * 0.25 * fill * (1 - rr * 0.6)
            if kind == 'rice': ell(cv, px, py, w * 0.035, w * 0.022, C('#fbf8ef'), 1, R.uniform(0, 3), 0.7, 0.4, 0.3)
            else: sphere(cv, px, py, w * 0.03, C('#f2d27a'), 1, 0.6, 0.3)
    # 그릇 몸통
    B = _box(cv, x - w * 0.5, y - 2, x + w * 0.5, y + w * 0.34)
    if B:
        yy, xx = grid(B); dx = (xx - x) / (w * 0.5); dy = (yy - y) / (w * 0.34)
        m = np.clip((np.sqrt(np.clip(1 - dx * dx, 0, None)) - dy) * w * 0.3, 0, 1) * (dy >= 0)
        nz = np.sqrt(np.clip(1 - dx * dx, 0, 1)); n = np.stack([dx, dy * 0.5 - 0.2, nz], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
        col = shade(n, C('#e8eef8'), 0.9, 40, 0.4, 0.5, C('#9fc0ff'), 0.1)
        col = col * (1 - 0.6 * (np.abs(dy - 0.45) < 0.08)[..., None]) + C('#3a6ad8') * (0.6 * (np.abs(dy - 0.45) < 0.08))[..., None]
        mm = m[..., None]; cv[B[1]:B[3], B[0]:B[2]] = cv[B[1]:B[3], B[0]:B[2]] * (1 - mm) + col * mm
    ring(cv, x, y, w * 0.5, w * 0.07, C('#ffffff'), 0.8, 2)
    if steam and fill > 0:
        ink = Ink(cv)
        for j in range(3):
            ph = (t * 0.5 + j / 3) % 1
            pts = [(x + (j - 1) * w * 0.18 + 8 * math.sin(k * 0.8 + t * 3 + j), y - w * 0.25 - k * 9 - ph * 40) for k in range(8)]
            ink.line(pts, (1, 1, 1), 5, 0.25 * (1 - ph))
        ink.add(4, 1.0)


def wall_clock(cv, x, y, r, t, hour, minute):
    res = dial(cv, x, y, r, t, ticks=12)
    hand(cv, x, y, r, (hour % 12 + minute / 60) / 12, col='#203448', w=0.07, L=0.5)
    hand(cv, x, y, r, minute / 60, col='#203448', w=0.045, L=0.75)
    sphere(cv, x, y, r * 0.08, C('#ff8a3d'), 1, 0.8, 0.4)


def glass_body(cv, cam, t, a=0.3, ox=0, oy=0):
    return mannequin(cv, cam, t, col='#9fd8ff', ox=ox, oy=oy, a=a, spec=0.9)


def stomach_icon(cv, cam, x, y, s, t, glow=0.0, a=1.0):
    pts = [(x + 18 * s, y - 25 * s, 20 * s), (x + 22 * s, y + 2 * s, 22 * s), (x + 5 * s, y + 20 * s, 18 * s), (x - 18 * s, y + 22 * s, 13 * s), (x - 32 * s, y + 14 * s, 9 * s)]
    soft_blob(cv, [(*cam.p(px, py), cam.s(r * (1 + 0.04 * math.sin(t * 4 + i)))) for i, (px, py, r) in enumerate(pts)], C('#f08a7c'), spec=0.6, rim=0.5, a=a)
    if glow > 0: glow_dot(cv, *cam.p(x, y), cam.s(40 * s), C('#ff7a6a'), 0.4 * glow)


def big_x(cv, x, y, s, k, a=1.0):
    for sg in (-1, 1):
        capsules(cv, [(x - s * k, y - sg * s * k, x + s * k, y + sg * s * k, s * 0.16 * k, s * 0.16 * k)], C('#ff3b30'), k=3, spec=0.7, rim=0.5, a=a)


# ---------------------------------------------------------------- 그래프(하루 각성 곡선)
def alert_curve(h):
    """하루 각성도(0..1). 아침 상승 → 이른 오후 하강(14~15시) → 저녁 높음 → 밤 하강."""
    h = np.asarray(h, float)
    base = 0.25 + 0.6 * np.clip((h - 6) / 4, 0, 1) - 0.65 * np.clip((h - 21) / 3, 0, 1)
    dip = 0.28 * np.exp(-((h - 14.5) / 1.4) ** 2)
    return np.clip(base - dip + 0.06 * np.clip((h - 16) / 3, 0, 1) * (h < 21), 0.02, 1)


def graph(cv, x0, y0, x1, y1, t, upto=24.0, curves=((alert_curve, '#7fd0ff', 1.0),), dip_glow=0.0, ticks=True):
    panel(cv, x0 - 20, y0 - 20, x1 + 20, y1 + 30, 18, '#14233a', '#0a1220', a=0.85)
    ink = Ink(cv)
    ink.line([(x0, y1), (x1, y1)], (0.45, 0.55, 0.7), 2.5)
    for hh in (6, 12, 18, 24):
        xx = x0 + (x1 - x0) * (hh - 6) / 18; ink.line([(xx, y1), (xx, y1 + 8)], (0.45, 0.55, 0.7), 2)
    ink.over()
    if ticks:
        for hh, tx in ((12, '12시'), (18, '18시')):
            gtext(cv, tx, x0 + (x1 - x0) * (hh - 6) / 18, y1 + 22, 22, col=(0.7, 0.8, 0.95), stroke=3)
    if dip_glow > 0:
        xd = x0 + (x1 - x0) * (14.5 - 6) / 18
        B = _box(cv, xd - 60, y0, xd + 60, y1)
        if B:
            yy, xx = grid(B); cv[B[1]:B[3], B[0]:B[2]] += C('#ffb050') * (np.exp(-((xx - xd) / 30) ** 2) * 0.16 * dip_glow)[..., None]
    out = []
    for fn, col, k in curves:
        hs = np.linspace(6, max(6.01, min(24, upto)), 160); vs = fn(hs)
        pts = [(x0 + (x1 - x0) * (h - 6) / 18, y1 - (y1 - y0) * v) for h, v in zip(hs, vs)]
        add_glow_line(cv, pts, C(col), w=10, k=0.6 * k, blur_r=6)
        ink = Ink(cv); ink.line(pts, C(col) * 0.5 + 0.5, 4.5, k); ink.over()
        glow_dot(cv, *pts[-1], 8, C(col), 1.2 * k)
        out.append(pts)
    return out


# ---------------------------------------------------------------- 장면
def lunch_drowsy_office(c):
    """훅: 점심 먹은 캐릭터가 책상 앞에서 꾸벅꾸벅, Z가 피어오름(아래 2/3)."""
    cv = c.cv; t = c.t; u = c.u
    bgx(cv, '#3a2a4a', '#120a18', glow='#ffb86a', glow_xy=(0.7, 0.35), glow_r=0.7)
    cam = cam_push(cv, u, 1.0, 1.12, cx=(0, 15), cy=(40, 50))
    panel(cv, *[int(v) for v in (*cam.p(110, -70), *cam.p(300, 70))], 12, '#28303c', '#10141a')
    B = _box(cv, *cam.p(125, -55), *cam.p(285, 55))
    if B: cv[B[1]:B[3], B[0]:B[2]] = cv[B[1]:B[3], B[0]:B[2]] * 0.2 + C('#6fb8ff') * 0.65 + 0.05 * math.sin(t * 5)
    wall_clock(cv, *cam.p(-230, -110), cam.s(60), t, 1, 30 + 10 * u)
    nod = ease((math.sin(t * 2.6) + 1) / 2) ** 2
    hx, hy = cam.p(-40, 40)
    buddy(cv, hx, hy, cam.s(82), t, nod=nod, sleepy=0.75 + 0.2 * nod, mood='plain', yawn=max(0, math.sin(t * 1.3 - 1)) * 0.8 * (u > 0.4))
    desk(cv, cam.p(0, 205)[1], t)
    bowl(cv, *cam.p(170, 185), cam.s(150), t, fill=0.25, steam=False)
    zzz(cv, hx + cam.s(70), hy - cam.s(70), t, s=1.2)
    bloom(cv, 0.82, 9, 0.4); fin(cv, c.rng, vig=0.35)


def _myth_scene(c, cross=0.0):
    cv = c.cv; t = c.t; u = c.u
    bgx(cv, '#0c1a2c', '#03070c', glow='#3a2030' if cross <= 0 else '#6a1a24', glow_xy=(0.5, 0.45), glow_r=0.8)
    sh = 0.0
    if cross > 0:   # 펀치 인(머리~위만 크게) + 쾅 흔들림
        sh = 9 * math.exp(-max(0, (u - 0.1)) * 9) * math.sin(t * 60) * (u > 0.1)
        cam = cam_push(cv, u, 1.62, 1.72, cx=(sh, sh), cy=(-138, -130))
    else:
        cam = cam_push(cv, u, 1.18, 1.0, cx=(0, 0), cy=(-90, -30))
    glass_body(cv, cam, t, a=0.28)
    # 뇌(머리 속)
    bc = Cam(cv, 0, 0, cam.z * 0.2); bc.cx = -((cam.p(0, -238)[0] - 360) / bc.z); bc.cy = -((cam.p(0, -238)[1] - 275) / bc.z)
    dimk = 0.5 * ease(u * 1.3) * (1 - cross)
    brain_side(cv, bc, t, dim=dimk)
    stomach_icon(cv, cam, 18, -60, 1.3, t, glow=1.0)
    # 피가 머리에서 위로 흘러내림(통념)
    path = [cam.p(x_, y_) for x_, y_ in bez((0, -200), (-35, -140), (10, -75), 20)]
    tube(cv, path, cam.s(9), C('#d23a3a'), a=0.6, spec=0.6)
    speed = 1.0 - 0.85 * cross * ease(u * 4)
    R = np.random.default_rng(4)
    for i in range(14):
        ph = (i / 14 + t * 0.6 * speed) % 1
        k = int(ph * (len(path) - 1)); x, y = path[k]
        ell(cv, x + R.uniform(-4, 4), y, cam.s(6), cam.s(3.5), C('#ff4a4a'), 1, 0.3, 0.6, 0.3)
    if cross <= 0:
        for j in range(2):
            glossy_text(cv, '?', *cam.p(-110 + 220 * j, -200 + 8 * math.sin(t * 3 + j)), cam.s(70), C('#ffd24a'), a=min(1, u * 3))
        label(cv, '피?', *cam.p(-85, -120), size=34, box=(0.75, 0.15, 0.15))
    else:
        k = min(1.0, u / 0.12); k = (0.6 + 0.4 * k) * (1 + 0.25 * math.sin(k * math.pi)) if k < 1 else 1.0
        big_x(cv, *cam.p(0, -130), cam.s(118), k)
        cv[:] = cv * 0.86
        cv += C('#ff3a3a') * (0.28 * math.exp(-u * 14))
    bloom(cv, 0.82, 9, 0.45); fin(cv, c.rng)


def blood_to_stomach_myth(c):
    """통념: 유리 몸 속에서 피가 머리 → 위로 흘러내리고 뇌가 흐려짐 + 물음표."""
    _myth_scene(c, 0.0)


def myth_cross(c):
    """같은 몸 위로 큰 빨간 X가 쾅 찍히고 화면이 흔들림, 피 흐름이 멈춤."""
    _myth_scene(c, 1.0)


# 트립토판(C11H12N2O2) 원자 좌표(2D 골격 + 약간의 z)
_TRP = {
    'C4': (-0.866, 0.5, 0), 'C5': (-0.866, -0.5, 0), 'C6': (0.0, -1.0, 0), 'C7': (0.866, -0.5, 0) if False else (0.0, 1.0, 0),
}
def _trp_atoms():
    v = [(0.866, 0.5), (0, 1), (-0.866, 0.5), (-0.866, -0.5), (0, -1), (0.866, -0.5)]
    A = {'C3a': (*v[0], 0), 'C4': (*v[1], 0), 'C5': (*v[2], 0), 'C6': (*v[3], 0), 'C7': (*v[4], 0), 'C7a': (*v[5], 0),
         'C3': (1.817, 0.809, 0), 'C2': (2.405, 0.0, 0), 'N1': (1.817, -0.809, 0),
         'CB': (2.35, 1.75, 0.35), 'CA': (3.35, 1.85, -0.1), 'NA': (3.85, 2.75, 0.5), 'CC': (4.05, 1.0, -0.3), 'O1': (5.0, 1.1, -0.2), 'O2': (3.7, 0.05, -0.6)}
    E = {'C': 'C', 'N': 'N', 'O': 'O'}
    bonds = [('C3a', 'C4'), ('C4', 'C5'), ('C5', 'C6'), ('C6', 'C7'), ('C7', 'C7a'), ('C7a', 'C3a'), ('C3a', 'C3'), ('C3', 'C2'), ('C2', 'N1'), ('N1', 'C7a'),
             ('C3', 'CB'), ('CB', 'CA'), ('CA', 'NA'), ('CA', 'CC'), ('CC', 'O1'), ('CC', 'O2')]
    H = []
    cx = np.array([0.0, 0.0])
    for nm in ('C4', 'C5', 'C6', 'C7'):
        p = np.array(A[nm][:2]); d = p - cx; d /= np.linalg.norm(d); H.append((nm, (*(p + d * 0.75), 0)))
    pc = np.array([1.554, 0.0])
    for nm in ('C2', 'N1'):
        p = np.array(A[nm][:2]); d = p - pc; d /= np.linalg.norm(d); H.append((nm, (*(p + d * 0.75), 0)))
    H += [('NA', (3.55, 3.45, 0.9)), ('NA', (4.6, 2.9, 0.2)), ('O2', (4.1, -0.55, -0.8)), ('CA', (3.3, 2.0, -0.85)), ('CB', (1.9, 2.25, 0.9)), ('CB', (2.5, 2.05, -0.45))]
    return A, bonds, H


TRP_A, TRP_B, TRP_H = _trp_atoms()
ACOL = {'C': '#4a4f5a', 'N': '#3a6ff0', 'O': '#ee3b33', 'H': '#f2f4f8'}


def molecule(cv, cx, cy, sc, yaw, pitch, t, a=1.0, glow=0.0):
    ctr = np.array([2.1, 0.9, 0.0])
    def tr(p):
        p = np.array(p, float) - ctr
        x, y, z = p[0], -p[1], p[2]
        x, z = x * math.cos(yaw) + z * math.sin(yaw), -x * math.sin(yaw) + z * math.cos(yaw)
        y, z = y * math.cos(pitch) - z * math.sin(pitch), y * math.sin(pitch) + z * math.cos(pitch)
        return cx + x * sc, cy + y * sc, z
    P = {k: tr(v) for k, v in TRP_A.items()}
    items = []
    for a_, b_ in TRP_B:
        pa, pb = P[a_], P[b_]; items.append(((pa[2] + pb[2]) / 2 - 0.01, 'b', (pa, pb)))
    for nm, p in P.items(): items.append((p[2], 'a', (nm, p)))
    for host, hp in TRP_H:
        ph_ = tr(hp); items.append(((ph_[2] + P[host][2]) / 2 - 0.01, 'b', (P[host], ph_))); items.append((ph_[2], 'h', ph_))
    items.sort(key=lambda it: -it[0])
    if glow > 0: glow_dot(cv, cx, cy, sc * 2.2, GOLD, 0.25 * glow)
    for z, kind, d in items:
        depth = 1 - 0.12 * z
        if kind == 'b':
            (x0, y0, _), (x1, y1, _) = d
            tube(cv, [(x0, y0), (x1, y1)], sc * 0.09, C('#c9ced8') * depth, a=a, spec=0.6, rim=0.3)
        elif kind == 'a':
            nm, (x, y, _) = d; el = 'N' if nm.startswith('N') else ('O' if nm.startswith('O') else 'C')
            sphere(cv, x, y, sc * (0.3 if el == 'C' else 0.32) * (1 + 0.04 * z), C(ACOL[el]) * depth, a, 0.75, 0.45, None, 0.2)
        else:
            x, y, _ = d; sphere(cv, x, y, sc * 0.19, C(ACOL['H']) * depth, a, 0.7, 0.4)


def tryptophan_molecule(c):
    """트립토판 분자(인돌 고리 + 아미노산 꼬리)가 3D로 빙글 돌고, 뒤에 고기 조각이 흐릿하게."""
    cv = c.cv; t = c.t; u = c.u
    bgx(cv, '#2a1410', '#080404', glow='#7a3a2a', glow_xy=(0.5, 0.45), glow_r=0.8)
    back = cv.copy()
    for i, (x, y, r) in enumerate(((150, 400, 110), (560, 150, 90))):
        soft_blob(back, [(x, y, r), (x + r * 0.6, y + r * 0.2, r * 0.8), (x - r * 0.5, y + r * 0.25, r * 0.7)], C('#b5523a'), spec=0.7, rim=0.4, sss=0.4)
        for j in range(3): tube(back, [(x - r * 0.8, y - r * 0.3 + j * r * 0.35), (x + r * 0.9, y - r * 0.1 + j * r * 0.35)], r * 0.06, C('#f2d0b8'), a=0.6)
    cv[:] = blur(back, 9) * 0.7
    cam = cam_push(cv, u, 0.95, 1.08, cx=(0, 0), cy=(0, -10))
    molecule(cv, *cam.p(0, 10), cam.s(62), 0.9 * math.sin(t * 0.9) + t * 0.6, 0.35 * math.sin(t * 0.7), t, glow=0.6)
    if u > 0.2: label(cv, '트립토판', *cam.p(0, -205), size=34, box=(0.6, 0.35, 0.1))
    bloom(cv, 0.8, 10, 0.5); fin(cv, c.rng)


def gauge(cv, x, y, r, val, t, zone=0.75, lab=None):
    """반원 계기판: 오른쪽 끝(zone 이후)이 '효과' 구간."""
    B = _box(cv, x - r * 1.1, y - r * 1.1, x + r * 1.1, y + r * 0.2)
    if B:
        yy, xx = grid(B); dx, dy = (xx - x) / r, (yy - y) / r; d = np.hypot(dx, dy); ang = np.arctan2(-dy, -dx) / math.pi   # 0(왼쪽)~1(오른쪽)
        band = (d > 0.72) & (d < 0.98) & (dy <= 0)
        col = np.where((ang >= zone)[..., None], C('#ff9a3d')[None, None], C('#3a5a7a')[None, None])
        m = (band * 0.9)[..., None]; reg = cv[B[1]:B[3], B[0]:B[2]]; reg[:] = reg * (1 - m) + col * m
        reg += C('#ffffff') * (np.exp(-((d - 0.985) / 0.01) ** 2) * (dy <= 0) * 0.3)[..., None]
    a = math.pi * (1 - val)
    tube(cv, [(x, y), (x + math.cos(a) * r * 0.82, y - math.sin(a) * r * 0.82)], r * 0.05, C('#ffffff'), spec=0.8, r1=r * 0.025)
    sphere(cv, x, y, r * 0.09, C('#e5483f'), 1, 0.8, 0.4)
    if lab: label(cv, lab, x + r * 0.78, y - r * 1.05, size=30, box=(0.85, 0.45, 0.1))


def tryptophan_tiny(c):
    """한 끼 고기 속 트립토판은 반짝이 몇 알뿐 → 계기판 바늘이 '효과' 구간에 한참 못 미쳐 파르르."""
    cv = c.cv; t = c.t; u = c.u
    bgx(cv, '#1e1410', '#060403', glow='#6a4a2a', glow_xy=(0.5, 0.6), glow_r=0.8)
    cam = cam_push(cv, u, 1.1, 0.98, cx=(0, 0), cy=(30, 10))
    px, py = cam.p(-140, 150)
    ell(cv, px, py + cam.s(10), cam.s(190), cam.s(52), C('#000000'), 0.35, 0, 0, 0)
    ell(cv, px, py, cam.s(180), cam.s(48), C('#f3f5fa'), 1, 0, 0.9, 0.5)
    ell(cv, px, py - cam.s(3), cam.s(130), cam.s(32), C('#e2e7f0'), 1, 0, 0.4, 0.2)
    soft_blob(cv, [(px - cam.s(30), py - cam.s(30), cam.s(48)), (px + cam.s(30), py - cam.s(26), cam.s(44)), (px, py - cam.s(55), cam.s(40))], C('#9a4a32'), spec=0.7, rim=0.4, sss=0.3)
    for j in range(3): tube(cv, [(px - cam.s(70), py - cam.s(60) + j * cam.s(16)), (px + cam.s(70), py - cam.s(50) + j * cam.s(16))], cam.s(3), C('#e8b8a0'), a=0.5)
    for j in range(4):
        sx = px + cam.s(-50 + 33 * j); sy = py - cam.s(70) - cam.s(20) * abs(math.sin(t * 2 + j))
        glow_dot(cv, sx, sy, cam.s(4), GOLD, 1.0); sparkle(cv, sx, sy, cam.s(8), C('#fff0b0'), 0.6)
    val = 0.18 + 0.03 * math.sin(t * 17) + 0.05 * ease(u)
    gauge(cv, *cam.p(150, 70), cam.s(150), val, t, zone=0.72, lab='효과')
    if u > 0.3: label(cv, '작아요', *cam.p(150, 120), size=32, box=(0.2, 0.35, 0.6))
    bloom(cv, 0.82, 9, 0.45); fin(cv, c.rng)


def body_clock_dip(c):
    """하루 각성 곡선이 그려지며 이른 오후(14~15시)에 쑥 꺼지는 골짜기 + 졸린 얼굴."""
    cv = c.cv; t = c.t; u = c.u
    bgx(cv, '#0c1828', '#03060c', glow='#2a4a7a', glow_xy=(0.5, 0.45), glow_r=0.8)
    cam = cam_push(cv, u, 0.96, 1.06, cx=(-10, 10), cy=(0, 0))
    x0, y0 = cam.p(-290, -170); x1, y1 = cam.p(290, 160)
    upto = 6 + 18 * eout(min(1, u * 1.15))
    graph(cv, x0, y0, x1, y1, t, upto=upto, dip_glow=ease((upto - 13) / 2))
    xd = x0 + (x1 - x0) * (14.5 - 6) / 18; yd = y1 - (y1 - y0) * alert_curve(14.5)
    if upto > 14.5:
        sphere(cv, xd, yd + cam.s(48), cam.s(26), C('#ffd27a'), 1, 0.6, 0.4)
        face(cv, xd, yd + cam.s(48), cam.s(9), t, sleepy=0.9, blink=0.1, mood='sleep')
        zzz(cv, xd + cam.s(20), yd + cam.s(20), t, s=0.6)
        label(cv, '오후', xd, yd - cam.s(150), size=32, box=(0.85, 0.5, 0.1))
    bloom(cv, 0.82, 9, 0.45); fin(cv, c.rng)


def empty_plate_clock(c):
    """빈 접시 앞인데도 벽시계가 오후 1시 → 2시로 가고 캐릭터는 스르르 졸음."""
    cv = c.cv; t = c.t; u = c.u
    bgx(cv, '#2a3048', '#0c0e18', glow='#7a8ac8', glow_xy=(0.3, 0.3), glow_r=0.7)
    cam = cam_push(cv, u, 1.08, 0.98, cx=(30, 0), cy=(0, 10), rot=(0.02, -0.01))
    mins = 60 * eout(min(1, u * 1.1))
    wall_clock(cv, *cam.p(-170, -110), cam.s(100), t, 1, mins)
    gtext(cv, '오후', *cam.p(-170, 15), cam.s(34), col=(0.95, 0.95, 1), stroke=4)
    hx, hy = cam.p(150, -40)
    sl = ease(u * 1.2)
    buddy(cv, hx, hy, cam.s(72), t, nod=sl * ease((math.sin(t * 2.2) + 1) / 2), sleepy=0.2 + 0.7 * sl, mood='plain')
    desk(cv, cam.p(0, 175)[1], t)
    ex, ey = cam.p(10, 175)
    ell(cv, ex, ey + cam.s(8), cam.s(140), cam.s(30), C('#000000'), 0.35, 0, 0, 0)
    ell(cv, ex, ey, cam.s(132), cam.s(30), C('#f3f5fa'), 1, 0, 0.9, 0.5)
    ell(cv, ex, ey - cam.s(2), cam.s(92), cam.s(19), C('#e2e7f0'), 1, 0, 0.4, 0.2)
    sparkle(cv, ex - cam.s(60), ey - cam.s(10), cam.s(12), C('#ffffff'), 0.5 + 0.5 * math.sin(t * 4))
    if sl > 0.5: zzz(cv, hx + cam.s(60), hy - cam.s(60), t, s=0.9, a=(sl - 0.5) * 2)
    bloom(cv, 0.82, 9, 0.4); fin(cv, c.rng)


def big_meal_carbs(c):
    """밥·빵·면이 산처럼 쌓일수록 졸음 막대가 쭉 올라가고 캐릭터 눈이 감김."""
    cv = c.cv; t = c.t; u = c.u
    bgx(cv, '#3a2414', '#0c0603', glow='#ffb060', glow_xy=(0.45, 0.45), glow_r=0.75)
    cam = cam_push(cv, u, 0.98, 1.08, cx=(-10, 10), cy=(20, 30))
    g = eout(min(1, u * 1.2))
    desk(cv, cam.p(0, 150)[1], t)
    bowl(cv, *cam.p(-170, 140), cam.s(190), t, fill=0.4 + 0.9 * g)
    # 빵 덩이들
    for i in range(int(1 + 3 * g)):
        bx, by = cam.p(30 + 55 * (i % 2), 120 - 40 * (i // 2))
        capsules(cv, [(bx - cam.s(32), by, bx + cam.s(32), by - cam.s(4), cam.s(24), cam.s(22))], C('#d99a4a'), k=3, spec=0.6, rim=0.4, sss=0.3)
        for j in range(3): tube(cv, [(bx - cam.s(16) + j * cam.s(16), by - cam.s(20)), (bx - cam.s(8) + j * cam.s(16), by - cam.s(8))], cam.s(2.5), C('#f2d29a'), a=0.7)
    # 졸음 막대
    mx, my = cam.p(235, 150)
    panel(cv, mx - cam.s(40), my - cam.s(290), mx + cam.s(40), my + cam.s(10), cam.s(20), '#1e2a44', '#0c1220', a=0.9)
    bar3d(cv, mx, my - cam.s(10), cam.s(46), cam.s(30 + 230 * g), '#8aa8ff')
    sphere(cv, mx, my - cam.s(30 + 230 * g) - cam.s(26), cam.s(20), C('#dfe6ff'), 1, 0.7, 0.4)
    sphere(cv, mx + cam.s(9), my - cam.s(30 + 230 * g) - cam.s(32), cam.s(16), C('#1e2a44'), 1, 0.1, 0.0)
    hx, hy = cam.p(80, -140)
    buddy(cv, hx, hy, cam.s(56), t, nod=g * ease((math.sin(t * 2.5) + 1) / 2), sleepy=0.2 + 0.75 * g, mood='plain', arms=False)
    if g > 0.6: zzz(cv, hx + cam.s(50), hy - cam.s(50), t, s=0.8)
    bloom(cv, 0.82, 9, 0.4); fin(cv, c.rng)


def gut_coils(cv, cam, x, y, s, t, glow=0.0):
    pts = []
    for k in range(4):
        yy = y - 40 * s + k * 26 * s
        xs = np.linspace(-60, 60, 12) if k % 2 == 0 else np.linspace(60, -60, 12)
        for xx in xs: pts.append(cam.p(x + xx * s, yy + 6 * s * math.sin(xx * 0.08 + k + t * 2)))
    tube(cv, pts, cam.s(12 * s), C('#f0a28f'), spec=0.55, rim=0.4, sss=0.3)
    if glow > 0:
        for j in range(3): pulse_along(cv, np.array(pts), (t * 0.4 + j / 3) % 1, C('#ffd27a'), r=cam.s(8 * s))


def gut_brain_signal(c):
    """유리 몸 속: 장에서 빛 신호가 미주신경을 타고 뇌로 올라가고, 혈관 속 포도당(육각형)이 늘어남."""
    cv = c.cv; t = c.t; u = c.u
    bgx(cv, '#0c1a2c', '#03070c', glow='#3a2a50', glow_xy=(0.5, 0.45), glow_r=0.8)
    cam = cam_push(cv, u, 1.5, 1.6, cx=(-20, 10), cy=(-95, -115))
    glass_body(cv, cam, t, a=0.25)
    bc = Cam(cv, 0, 0, cam.z * 0.2); bc.cx = -((cam.p(0, -238)[0] - 360) / bc.z); bc.cy = -((cam.p(0, -238)[1] - 275) / bc.z)
    brain_side(cv, bc, t)
    glow_dot(cv, *cam.p(0, -240), cam.s(40), C('#ffd27a'), 0.25 + 0.25 * math.sin(t * 6))
    gut_coils(cv, cam, 0, 10, 0.55, t, glow=1.0)
    nerve = [cam.p(x_, y_) for x_, y_ in bez((10, -10), (-25, -110), (0, -205), 24)]
    add_glow_line(cv, nerve, C('#ffd24a'), w=4, k=0.8)
    for j in range(3): pulse_along(cv, np.array(nerve), (t * 0.9 + j / 3) % 1, C('#fff0a0'), r=cam.s(6))
    vessel = [cam.p(x_, y_) for x_, y_ in bez((28, 20), (40, -90), (20, -200), 24)]
    tube(cv, vessel, cam.s(7), C('#d23a3a'), a=0.6, spec=0.6)
    n = int(4 + 8 * ease(u))
    ink = Ink(cv)
    for i in range(n):
        ph = (i / 12 + t * 0.35) % 1; k_ = int(ph * (len(vessel) - 1)); x, y = vessel[k_]
        r = cam.s(5)
        ink.polygon([(x + r * math.cos(a_ + t), y + r * math.sin(a_ + t)) for a_ in np.linspace(0, 2 * math.pi, 7)[:-1]], (1.0, 0.95, 0.75), 0.95)
    ink.add(2, 0.7); ink.over()
    if u > 0.2:
        label(cv, '신호', *cam.p(-70, -120), size=30, box=(0.75, 0.55, 0.1))
        label(cv, '혈당', *cam.p(80, -110), size=30, box=(0.7, 0.2, 0.2))
    bloom(cv, 0.8, 10, 0.5); fin(cv, c.rng)


AROUSE_C = (15, 30)


def arousal_circuit_dim(c):
    """뇌 깊은 곳(시상하부) 각성 회로에서 뇌 전체로 뻗은 금빛 줄기가 신호를 받자 스르르 꺼짐."""
    cv = c.cv; t = c.t; u = c.u
    bgx(cv, '#0e1420', '#04060a', glow='#4a3418', glow_xy=(0.5, 0.45), glow_r=0.8)
    cam = cam_push(cv, u, 1.05, 1.2, cx=(0, 10), cy=(-10, 0), rot=(0.03, -0.02))
    k = 1 - 0.85 * ease((u - 0.2) / 0.6)
    brain_side(cv, cam, t, dim=0.25 + 0.35 * (1 - k))
    ox, oy = cam.p(*AROUSE_C)
    targets = [(-150, -30), (-110, -100), (-30, -130), (60, -110), (130, -60), (150, 0), (-70, 60), (95, 60)]
    for i, (tx, ty) in enumerate(targets):
        p = cam.p(tx, ty); mid = ((ox + p[0]) / 2, (oy + p[1]) / 2 - cam.s(20))
        pts = bez((ox, oy), mid, p, 20)
        add_glow_line(cv, pts, GOLD, w=3, k=0.7 * k, blur_r=3)
        if k > 0.25: pulse_along(cv, pts, (t * 0.9 + i * 0.13) % 1, C('#fff0a0'), r=cam.s(5))
    node(cv, ox, oy, cam.s(16), GOLD * (0.4 + 0.6 * k) + SLEEPB * (1 - k) * 0.6, 0.5 + 0.5 * k, t)
    if u > 0.15: label(cv, '각성', ox, oy + cam.s(70), size=32, box=(0.75, 0.5, 0.1))
    bloom(cv, 0.8, 10, 0.5); fin(cv, c.rng)


def mouse(cv, x, y, s, t, look=0.0):
    """귀여운 반짝 실험 쥐(옆모습, 오른쪽을 봄)."""
    tail = [(x - 70 * s + k * -9 * s, y + 25 * s + 10 * s * math.sin(k * 0.7 + t * 3)) for k in range(10)]
    tube(cv, tail, 4 * s, C('#f2a6b0'), spec=0.5, r1=2 * s)
    ell(cv, x - 10 * s, y + 5 * s, 70 * s, 44 * s, C('#f2f2f6'), 1, 0.08, 0.6, 0.5, 0.35)
    ell(cv, x + 52 * s, y - 12 * s, 38 * s, 30 * s, C('#f6f6fa'), 1, 0.25, 0.6, 0.5, 0.35)
    sphere(cv, x + 25 * s, y - 50 * s, 24 * s, C('#f2f2f6'), 1, 0.5, 0.4); sphere(cv, x + 27 * s, y - 49 * s, 15 * s, C('#f7b6c2'), 1, 0.4, 0.2)
    sphere(cv, x + 88 * s, y - 5 * s, 7 * s, C('#ff7a90'), 1, 0.8, 0.3)
    bl = 1.0 if (t % 2.4) > 0.12 else 0.15
    sphere(cv, x + 62 * s, y - 20 * s, 7 * s, C('#1a1020'), 1, 0.9, 0.2, squash=bl)
    glow_dot(cv, x + 60 * s, y - 23 * s, 2 * s, C('#ffffff'), 0.9)
    ink = Ink(cv)
    for j in range(3): ink.line([(x + 82 * s, y - 2 * s), (x + 118 * s, y - 12 * s + j * 9 * s + 3 * s * math.sin(t * 6))], (0.4, 0.4, 0.45), 1.6 * s, 0.8)
    ink.over()
    for k_ in (-1, 1): ell(cv, x - 10 * s + k_ * 30 * s, y + 46 * s, 12 * s, 7 * s, C('#f7b6c2'), 1, 0, 0.5, 0.3)


def neuron(cv, cam, x, y, s, t, glow=1.0, col='#ffcf6a', firing=1.0, axon_dir=1):
    """반짝 신경세포: 세포체 + 가지돌기 + 축삭(빛 신호)."""
    R = np.random.default_rng(12)
    cbody = C(col) * (0.5 + 0.5 * glow) + C('#5a6a9a') * (1 - glow) * 0.5
    for i in range(7):
        ang = i / 7 * 2 * math.pi + 0.4 + R.uniform(-0.2, 0.2)
        if axon_dir > 0 and abs(((ang + math.pi) % (2 * math.pi)) - math.pi) < 0.5: continue
        L = R.uniform(90, 140)
        pts = [cam.p(x + s * L * k_ * math.cos(ang + 0.25 * math.sin(k_ * 3 + i)), y + s * L * k_ * math.sin(ang + 0.25 * math.sin(k_ * 3 + i))) for k_ in np.linspace(0, 1, 10)]
        tube(cv, pts, cam.s(9 * s), cbody * 0.9, spec=0.6, r1=cam.s(2.5 * s), sss=0.3)
        bp = pts[6]; ang2 = ang + 0.7
        tube(cv, [bp, (bp[0] + cam.s(40 * s) * math.cos(ang2), bp[1] + cam.s(40 * s) * math.sin(ang2))], cam.s(4 * s), cbody * 0.9, spec=0.6, r1=cam.s(1.5 * s))
    axon = [cam.p(x + s * k_, y + s * 18 * math.sin(k_ * 0.02)) for k_ in np.linspace(0, 330, 24)]
    tube(cv, axon, cam.s(6 * s), cbody * 0.85, spec=0.6, r1=cam.s(4.5 * s))
    for j in range(5):   # 말이집 마디
        p = axon[6 + j * 3]; ell(cv, *p, cam.s(14 * s), cam.s(8.5 * s), C('#f3ead8') * (0.6 + 0.4 * glow), 1, 0, 0.6, 0.4)
    soft_blob(cv, [(*cam.p(x, y), cam.s(34 * s)), (*cam.p(x + 12 * s, y - 8 * s), cam.s(26 * s))], cbody, spec=0.7, rim=0.5, sss=0.4)
    sphere(cv, *cam.p(x + 4 * s, y + 2 * s), cam.s(13 * s), C('#8a5ad8') * (0.6 + 0.4 * glow), 0.85, 0.5, 0.3)
    if glow > 0.05: glow_dot(cv, *cam.p(x, y), cam.s(60 * s), C(col), 0.35 * glow)
    if firing > 0.02:
        for j in range(3): pulse_along(cv, np.array(axon), (t * 1.4 * firing + j / 3) % 1, C('#fff4b0'), r=cam.s(7 * s))
    return axon


def glucose(cv, x, y, r, t, a=1.0, spin=0.0):
    """포도당(육각 고리 + 작은 OH 구슬)."""
    pts = [(x + r * math.cos(a_ + spin), y + r * math.sin(a_ + spin)) for a_ in np.linspace(0, 2 * math.pi, 7)[:-1]]
    for i in range(6):
        tube(cv, [pts[i], pts[(i + 1) % 6]], r * 0.18, C('#ffe7a0'), a=a, spec=0.7)
    for i in range(6): sphere(cv, *pts[i], r * 0.26, C('#ff5a4a') if i == 0 else C('#ffd24a'), a, 0.8, 0.4)


def mouse_neuron_glucose(c):
    """쥐 옆 접시 속 뇌세포를 확대: 포도당 분자들이 신경세포 쪽으로 다가감."""
    cv = c.cv; t = c.t; u = c.u
    bgx(cv, '#0f1a24', '#04070a', glow='#2a5a6a', glow_xy=(0.6, 0.45), glow_r=0.8)
    cam = cam_push(cv, u, 0.95, 1.12, cx=(-20, 40), cy=(0, 0))
    mouse(cv, *cam.p(-230, 140), cam.s(1.05), t)
    # 접시(유리) + 확대 원
    dx, dy = cam.p(90, -10); R = cam.s(200)
    ell(cv, dx, dy + R * 0.05, R * 1.02, R * 1.02, C('#000000'), 0.4, 0, 0, 0)
    ell(cv, dx, dy, R, R, C('#16303a'), 1, 0, 0.3, 0.6)
    nc = Cam(cv, 0, 0, cam.z * 0.9); nc.cx = -((dx - 360) / nc.z) + 60; nc.cy = -((dy - 275) / nc.z)
    sub = cv.copy()
    neuron(sub, nc, -40, 0, 1.0, t, glow=1.0, col='#ffc46a', firing=1.0)
    for i in range(9):
        ang = i / 9 * 2 * math.pi + 0.3; ph = ease(min(1, u * 1.1))
        rr = 210 - 120 * ph + 10 * math.sin(t * 2 + i)
        gx_, gy_ = nc.p(-40 + rr * math.cos(ang), rr * math.sin(ang) * 0.8)
        glucose(sub, gx_, gy_, nc.s(13), t, spin=t * 0.8 + i)
    B = _box(cv, dx - R, dy - R, dx + R, dy + R)
    if B:
        yy, xx = grid(B); m = np.clip((R - np.hypot(xx - dx, yy - dy)) * 0.8, 0, 1)[..., None]
        cv[B[1]:B[3], B[0]:B[2]] = cv[B[1]:B[3], B[0]:B[2]] * (1 - m) + sub[B[1]:B[3], B[0]:B[2]] * m
    ring(cv, dx, dy, R, R, C('#cfe8ff'), 0.85, cam.s(7))
    glow_dot(cv, dx - R * 0.55, dy - R * 0.6, R * 0.1, C('#ffffff'), 0.4)
    if u > 0.2: label(cv, '포도당', *cam.p(90, 225), size=32, box=(0.75, 0.55, 0.1))
    label(cv, '쥐', *cam.p(-230, 20), size=32, box=(0.4, 0.4, 0.5))
    bloom(cv, 0.8, 10, 0.5); fin(cv, c.rng)


def orexin_neuron_off(c):
    """오렉신 신경 확대: 포도당이 달라붙을수록 빛 신호가 뜸해지고 세포 빛이 꺼짐 + 아래 발화 기록이 잠잠해짐."""
    cv = c.cv; t = c.t; u = c.u
    bgx(cv, '#0c1420', '#03060a', glow='#3a3a18', glow_xy=(0.4, 0.4), glow_r=0.8)
    cam = cam_push(cv, u, 1.25, 1.38, cx=(-40, -10), cy=(-40, -35))
    off = ease((u - 0.1) / 0.7)
    neuron(cv, cam, -60, -20, 1.0, t, glow=1 - 0.85 * off, col='#ffbf5a', firing=1 - 0.9 * off)
    for i in range(10):
        ang = i / 10 * 2 * math.pi; land = ease(min(1, u * 1.6 - i * 0.05))
        rr = lerp(170, 44, land)
        glucose(cv, *cam.p(-60 + rr * math.cos(ang), -20 + rr * math.sin(ang)), cam.s(11), t, spin=t + i)
    # 발화 기록(점점 드문드문)
    x0, x1, y = 60, 660, 505
    panel(cv, x0 - 16, y - 40, x1 + 16, y + 18, 14, '#14202e', '#0a1018', a=0.9)
    xs = np.arange(x0, x1, 2); ys = np.full(len(xs), float(y))
    R = np.random.default_rng(2)
    for k in range(60):
        sx = x0 + (k * 11 + R.uniform(0, 8) - t * 120) % (x1 - x0)
        fr = (sx - x0) / (x1 - x0); p_on = 1 - off * (fr < 0.95) * 0 - off * fr * 0.0
        rate = 1 - off * np.clip((x1 - sx) / (x1 - x0) * -1 + 1, 0, 1)
        if R.uniform() < (1 - 0.92 * off): ys[np.abs(xs - sx) < 3] = y - 30
    pts = list(zip(xs.tolist(), ys.tolist()))
    add_glow_line(cv, pts, GOLD, w=5, k=0.6); ink = Ink(cv); ink.line(pts, (1, 0.95, 0.75), 2); ink.over()
    if u > 0.15: label(cv, '오렉신', *cam.p(-60, -160), size=32, box=(0.75, 0.5, 0.1))
    bloom(cv, 0.8, 10, 0.5); fin(cv, c.rng)


def fruit_fly(cv, x, y, s, t, asleep=0.0, eat=0.0):
    """귀여운 반짝 초파리(옆모습, 오른쪽을 봄): 빨간 눈, 줄무늬 배, 투명 날개."""
    tilt = asleep * 0.0
    # 다리
    for k in range(3):
        bx = x - 10 * s + k * 18 * s
        tube(cv, [(bx, y + 14 * s), (bx - 8 * s + k * 4 * s, y + 36 * s), (bx - 14 * s + k * 6 * s, y + 52 * s * (1 - 0.4 * asleep))], 2.4 * s, C('#6a4a2a'), spec=0.4)
    # 배(줄무늬)
    ell(cv, x - 42 * s, y + 6 * s, 36 * s, 24 * s, C('#c9a060'), 1, 0.15, 0.6, 0.45, 0.35)
    for k in range(3):
        B = _box(cv, x - 80 * s, y - 20 * s, x - 5 * s, y + 32 * s)
    B = _box(cv, x - 80 * s, y - 20 * s, x - 5 * s, y + 32 * s)
    if B:
        yy, xx = grid(B); du = (xx - (x - 42 * s)) / (36 * s); dv = (yy - (y + 6 * s)) / (24 * s)
        m = (du * du + dv * dv < 0.92) & (np.sin(du * 9.0) > 0.35)
        cv[B[1]:B[3], B[0]:B[2]] *= (1 - 0.4 * m)[..., None]
    ell(cv, x, y, 22 * s, 18 * s, C('#c98e3a'), 1, 0, 0.6, 0.45, 0.35)      # 가슴
    hx, hy = x + 26 * s, y - 4 * s
    sphere(cv, hx, hy, 15 * s, C('#c98e3a'), 1, 0.6, 0.4)
    sphere(cv, hx + 4 * s, hy - 4 * s, 12 * s, C('#e5281e'), 1, 0.9, 0.45, None, 0.2)          # 큰 빨간 눈
    B = _box(cv, hx - 8 * s, hy - 16 * s, hx + 16 * s, hy + 8 * s)
    if B:
        yy, xx = grid(B); dots = (np.sin((xx - hx) / s * 2.2) * np.sin((yy - hy) / s * 2.2) > 0.6) & (np.hypot(xx - hx - 4 * s, yy - hy + 4 * s) < 11 * s)
        cv[B[1]:B[3], B[0]:B[2]] *= (1 - 0.18 * dots)[..., None]
    if asleep > 0.5:   # 눈꺼풀 대신 감은 선
        tube(cv, bez((hx - 4 * s, hy - 4 * s), (hx + 4 * s, hy + 1 * s), (hx + 12 * s, hy - 4 * s), 8), 1.6 * s, C('#5a0a0a'), spec=0.2)
    pb = eat * (0.5 + 0.5 * math.sin(t * 10))
    tube(cv, [(hx + 10 * s, hy + 10 * s), (hx + 16 * s, hy + 20 * s + 6 * s * pb)], 2.6 * s, C('#8a5a3a'), spec=0.5)   # 주둥이
    # 날개(투명)
    flap = 0.05 * math.sin(t * 30) * (1 - asleep)
    for k_, off in ((0, -0.06), (1, 0.1)):
        wa = -0.35 + off + flap
        wx, wy = x - 4 * s, y - 14 * s
        pts = [(wx, wy), (wx - 70 * s * math.cos(wa) - 6 * s, wy - 70 * s * math.sin(-wa) - 18 * s), (wx - 92 * s * math.cos(wa), wy - 8 * s), (wx - 40 * s, wy + 6 * s)]
        poly(cv, pts, C('#d8ecff'), a=0.32, blur_r=1)
        ink = Ink(cv); ink.line(pts + [pts[0]], (0.85, 0.95, 1.0), 1.2 * s, 0.6); ink.over()
    for sg in (-1, 1): tube(cv, [(hx + 8 * s, hy - 12 * s), (hx + 14 * s + sg * 3 * s, hy - 22 * s)], 1.6 * s, C('#6a4a2a'), spec=0.3)


def fruitfly_nap(c):
    """초파리가 단백질·소금 방울을 쪽쪽 먹고 → 배가 불러 스르르 누워 Zzz."""
    cv = c.cv; t = c.t; u = c.u
    bgx(cv, '#1a2414', '#060804', glow='#7a9a4a', glow_xy=(0.5, 0.4), glow_r=0.75)
    bokeh(cv, 81, 8, c.T, C('#d0ffa0'), 0.06)
    cam = cam_push(cv, u, 1.0, 1.12, cx=(20, -10), cy=(-10, -30))
    ph = ease((u - 0.4) / 0.35)
    panel(cv, -20, int(cam.p(0, 120)[1]), 740, 560, 8, '#8a7a5a', '#3a3020')
    dx, dy = cam.p(140, 108)
    food = 1 - 0.6 * ph
    soft_blob(cv, [(dx, dy - cam.s(14) * food, cam.s(40) * food), (dx - cam.s(22), dy - cam.s(6), cam.s(22) * food), (dx + cam.s(24), dy - cam.s(5), cam.s(22) * food)], C('#f6e3b0'), spec=0.9, rim=0.6, sss=0.3)
    for j in range(5): sphere(cv, dx - cam.s(30) + j * cam.s(15), dy - cam.s(18) - cam.s(5) * (j % 2), cam.s(4), C('#ffffff'), 0.9 * food, 1.0, 0.4)
    fx, fy = cam.p(30 + 10 * ph, 40 + 18 * ph)
    fruit_fly(cv, fx, fy, cam.s(1.55), t, asleep=ph, eat=1 - ph)
    if ph > 0.3: zzz(cv, fx + cam.s(40), fy - cam.s(50), t, s=1.0, a=min(1, (ph - 0.3) * 3))
    label(cv, '초파리', *cam.p(-160, -180), size=32, box=(0.4, 0.5, 0.2))
    if u < 0.55: label(cv, '단백질+소금', *cam.p(150, 205), size=28, box=(0.6, 0.5, 0.3))
    bloom(cv, 0.82, 9, 0.45); fin(cv, c.rng)


def clock_meal_merge(c):
    """오후 리듬 골짜기(파랑)와 식사 신호(주황 물결)가 다가와 겹치며 더 깊은 졸음 골짜기(흰색)가 됨."""
    cv = c.cv; t = c.t; u = c.u
    bgx(cv, '#0c1828', '#03060c', glow='#3a3a6a', glow_xy=(0.5, 0.45), glow_r=0.8)
    cam = cam_push(cv, u, 1.02, 0.95, cx=(0, 0), cy=(0, 0))
    m = ease(min(1, u * 1.3))
    meal_c = lerp(19.5, 13.8, m)
    meal = lambda h: 0.22 * np.exp(-((np.asarray(h, float) - meal_c) / 1.2) ** 2)
    x0, y0 = cam.p(-290, -170); x1, y1 = cam.p(290, 160)
    curves = [(alert_curve, '#7fd0ff', 1.0 - 0.6 * m), (lambda h: 0.08 + meal(h), '#ffa64a', 1.0)]
    if m > 0.6: curves.append((lambda h: np.clip(alert_curve(h) - meal(h), 0.01, 1), '#ffffff', min(1, (m - 0.6) * 3)))
    graph(cv, x0, y0, x1, y1, t, upto=24, curves=curves, dip_glow=m)
    xd = x0 + (x1 - x0) * (14.3 - 6) / 18
    bx, by = cam.p(0, 0)
    bowl(cv, x0 + (x1 - x0) * (meal_c - 6) / 18, y1 - cam.s(90), cam.s(70), t, fill=0.8, steam=True)
    if m > 0.7:
        label(cv, '겹침', xd, y0 + cam.s(40), size=32, box=(0.8, 0.45, 0.15))
    bloom(cv, 0.82, 9, 0.45); fin(cv, c.rng)


def research_page(c):
    """연구 논문 두 장(결과가 다른 막대) 위를 돋보기가 오가며 '연구 중' + 물음표."""
    research_scene(c.cv, c, tint='#4a3a6a', bars=((0.9, 0.5), (0.55, 0.6)), cols=(('#ffa64a', '#7fd0ff'), ('#ffa64a', '#7fd0ff')))


def end(c):
    """끝: 귀여운 반짝 밥그릇 캐릭터가 꾸벅 졸다 번쩍 깨어 통통 튐(위 2/3)."""
    cv = c.cv; t = c.t
    bgx(cv, '#3a2414', '#0c0603', glow='#ffb060', glow_xy=(0.5, 0.3), glow_r=0.7)
    cyc = (t % 2.6) / 2.6
    awake = cyc > 0.55
    hop = abs(math.sin(t * 5)) if awake else 0.0
    nod = 0 if awake else ease((math.sin(t * 3) + 1) / 2)
    x = 360; y = 200 - 40 * hop + 10 * nod; w = 300
    ell(cv, x, 320, 120 * (1 + 0.2 * (1 - hop)), 16, C('#000000'), 0.35, 0, 0, 0)
    # 밥 봉우리
    soft_blob(cv, [(x, y - 18, 70), (x - 70, y + 2, 50), (x + 70, y + 2, 50)], C('#fbf8ef'), spec=0.6, rim=0.5, sss=0.4)
    R = np.random.default_rng(3)
    for i in range(40):
        ang = R.uniform(0.15, math.pi - 0.15); rr = R.uniform(0.5, 1.0)
        ell(cv, x + math.cos(ang) * 115 * rr, y + 4 - math.sin(ang) * 72 * rr, 9, 5.5, C('#ffffff'), 0.9, R.uniform(0, 3), 0.8, 0.4, 0.2)
    bowl(cv, x, y, w, t, fill=0, steam=False)
    face(cv, x, y + 20, 30, t, mood='happy' if awake else 'sleep', blink=1.0 if awake else 0.05, blush=0.9, mouth_open=0.6 if awake and hop > 0.6 else 0)
    if not awake: zzz(cv, x + 110, y - 140, t, s=1.1)
    else:
        for i in range(8):
            ang = i / 8 * 6.28 + t; rad = 170 + 15 * math.sin(t * 3 + i)
            k = (0.5 + 0.5 * math.sin(t * 6 + i * 1.7)) ** 2
            sparkle(cv, x + rad * math.cos(ang) * 1.25, 170 + rad * math.sin(ang) * 0.6, 16 + 8 * k, C('#fff0b0'), k)
    particles(cv, 77, 12, t, C('#ffe0a0'), area=(40, 20, 680, 330), r=(1.5, 3.5), speed=(-15, -35), a=0.45)
    bloom(cv, 0.8, 10, 0.5); fin(cv, c.rng, vig=0.35)


SHOTS = {'lunch_drowsy_office': lunch_drowsy_office, 'blood_to_stomach_myth': blood_to_stomach_myth, 'myth_cross': myth_cross,
         'tryptophan_molecule': tryptophan_molecule, 'tryptophan_tiny': tryptophan_tiny, 'body_clock_dip': body_clock_dip,
         'empty_plate_clock': empty_plate_clock, 'big_meal_carbs': big_meal_carbs, 'gut_brain_signal': gut_brain_signal,
         'arousal_circuit_dim': arousal_circuit_dim, 'mouse_neuron_glucose': mouse_neuron_glucose, 'orexin_neuron_off': orexin_neuron_off,
         'fruitfly_nap': fruitfly_nap, 'clock_meal_merge': clock_meal_merge, 'research_page': research_page, 'end': end}
