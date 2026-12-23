"""#10 멍 색깔이 변하는 진짜 이유 — 장면 모듈(작업자 B). 친근한 그림: 피투성이·상처 없이 반투명 피부 아래 색 조각.
과학: 부딪히면 피부 속 모세혈관이 터져 피가 고임(붉음) → 혈관 밖 헤모글로빈이 산소를 잃어 검푸른 보라 → 대식세포(청소부 면역세포)가
모여 헴 산화효소로 헴을 쪼갬 → 초록 빌리베르딘 → 노란 빌리루빈 → 끝엔 철(헤모시데린) 갈색. 쥐 실험에서 효소(HO-1) 1~3일째 최고.
보통 2주면 사라지고, 색만으로 멍 나이를 맞히긴 어려움.
"""
import math, numpy as np
from bsx import *
from _kitB import *

SKIN = C('#f1c3a2'); SKIN_D = C('#d99a7c'); DERM = C('#f0a49a'); EPI = C('#f6d2bc')
RBC = C('#e0393c'); RBC_D = C('#a4202a'); MAC = C('#bfe6dc'); MAC_N = C('#7a8fd0')
RED = C('#d2423c'); PURP = C('#4c2f78'); GREEN = C('#79a94a'); YEL = C('#e2c24a'); BROWN = C('#8a5e34')
STAGES = [(0.0, RED), (0.22, C('#7a2f5e')), (0.36, PURP), (0.55, GREEN), (0.74, YEL), (0.88, C('#b8944e')), (1.0, SKIN)]


def bruise_col(s): return mixramp(STAGES, s)


# ====================================================================== 팔 피부(겉모습)
_ARM = None
def arm_poly(cam, ax=(-480, 190), bx=(480, 30), r0=112, r1=138, n=30):
    pts_l, pts_r = [], []
    ax, bx = np.array(ax, float), np.array(bx, float); d = bx - ax; L = np.hypot(*d); d /= L; nrm = np.array([-d[1], d[0]])
    for i in range(n + 1):
        f = i / n; c = ax + d * L * f; r = r0 + (r1 - r0) * f + 6 * math.sin(f * 7)
        pts_l.append(cam.p(*(c + nrm * r))); pts_r.append(cam.p(*(c - nrm * r)))
    return pts_l + pts_r[::-1]


def skin_arm(cv, cam, t, stage=0.0, strength=1.0, bx=40.0, by=110.0, rx=95.0, ry=70.0, ring=0.0, soft=None):
    """팔뚝 피부(부드러운 결 + 반투명 아래 멍 색). stage 0 빨강 → 1 사라짐."""
    nz = vnoise_cached(); smp = world_tex(cam, nz, 1.0)
    bc_c = bruise_col(stage) * 0.92; bc_e = bruise_col(min(1.0, stage + 0.18 * ring))
    def f(xx, yy):
        dx_ = (xx - cam.W / 2) / cam.z; dy_ = (yy - cam.H / 2) / cam.z
        if cam.rot:
            c_, s_ = math.cos(-cam.rot), math.sin(-cam.rot); dx_, dy_ = dx_ * c_ - dy_ * s_, dx_ * s_ + dy_ * c_
        wx = cam.cx + dx_; wy = cam.cy + dy_
        n1 = smp(xx, yy)
        # 원통 모양 음영(팔 가로 위치 sx: 위 -1 … 아래 +1) + 은은한 피부 광택 띠
        A0 = np.array([-480.0, 190.0]); D0 = np.array([960.0, -160.0]); L0 = float(np.hypot(*D0)); D0 = D0 / L0; N0 = np.array([-D0[1], D0[0]])
        rx_, ry_ = wx - A0[0], wy - A0[1]; fa = np.clip((rx_ * D0[0] + ry_ * D0[1]) / L0, 0, 1)
        rr = 112 + 26 * fa + 6 * np.sin(fa * 7)
        sx = np.clip((rx_ * N0[0] + ry_ * N0[1]) / rr, -1, 1)
        cyl = (0.58 + 0.38 * np.sqrt(np.clip(1 - sx * sx, 0, 1)) - 0.1 * sx)[..., None]
        sheen = (0.06 * np.exp(-((sx + 0.42) / 0.2) ** 2))[..., None]
        base = SKIN[None, None, :] * (0.95 + 0.05 * n1[..., None]) * cyl
        ang = np.arctan2(wy - by, wx - bx)
        wob = 1 + 0.12 * np.sin(ang * 3 + 1.0) + 0.07 * np.sin(ang * 5 + 2.3) + 0.2 * (n1 - 0.5)
        d = np.hypot((wx - bx) / rx, (wy - by) / ry) / wob
        a = np.clip(1.15 - d, 0, 1) ** 0.6 * strength
        e = np.clip(d * 1.1, 0, 1)[..., None]
        col = bc_c * (1 - e) + bc_e * e
        a3 = (np.clip(a, 0, 1) * 0.88)[..., None]
        return (base * (1 - a3) + col * cyl * a3) + sheen * np.array([1.0, 0.97, 0.95])
    gshape(cv, arm_poly(cam), None, soft=cam.s(105) if soft is None else soft, spec=0.22, rim=0.25, sss=0.5, shin=12, colfn=f, rimcol=C('#ffd8c0'))


_VN = {}
def vnoise_cached(N=512):
    if N not in _VN:
        _VN[N] = (vnoise((N + 64, N + 64), 40, 9)[:N, :N] * 0.6 + vnoise((N + 64, N + 64), 13, 10)[:N, :N] * 0.4)
    return _VN[N]


def arm_bg(cv, t, warm=True):
    bgx(cv, '#2a1f2e', '#0b080e', glow='#7a4a5a' if warm else '#3a4a6a', glow_xy=(0.5, 0.55), glow_r=0.75)
    bokeh(cv, 7, 10, t, ['#ffcfa0', '#ff9ab0'], r=(12, 34), a=0.1)


# ====================================================================== 피부 단면
SURF0 = -150.0


def rbc(cv, x, y, r, ang=0.0, col=None, a=1.0):
    """적혈구(가운데 오목한 반짝 원반). ang 기울기 → 납작."""
    col = RBC if col is None else col
    sq = 0.45 + 0.55 * abs(math.cos(ang))
    sphere(cv, x, y, r, col, a, 0.7, 0.5, C('#ff9a8a'), 0.4, squash=sq)
    sphere(cv, x + r * 0.05, y + r * 0.04 * sq, r * 0.48, col * 0.72, a * 0.55, 0.3, 0.1, squash=sq)


def section(cv, cam, t, dip=0.0, dipx=0.0, vessels=True, flow=1.0, burst=0.0, burst_x=0.0, cap_y=-40.0, bgc=('#2a1520', '#0b0508')):
    """피부 단면: 위 공기 / 표피 / 진피(콜라겐·모세혈관) / 지방. dip: 눌린 깊이."""
    bgx(cv, *bgc, glow='#5a2a3a', glow_xy=(0.5, 0.2), glow_r=0.8)
    H, W = cv.shape[:2]
    def surf_y(xs):
        wx = cam.cx + (xs - W / 2) / cam.z
        y = SURF0 + 3 * np.sin(wx * 0.05) + dip * np.exp(-((wx - dipx) / 120) ** 2)
        return H / 2 + (y - cam.cy) * cam.z
    layer(cv, lambda xs: surf_y(xs) + cam.s(46), '#f2a8a0', '#c86a70', a=1.0, spec=0.12)
    # 지방 방울(아래)
    R = np.random.default_rng(5)
    for i in range(18):
        wx = -520 + i * 62 + R.uniform(-10, 10); wy = 210 + R.uniform(-15, 25)
        x, y = cam.p(wx, wy)
        if -80 < x < W + 80: sphere(cv, x, y, cam.s(R.uniform(34, 44)), C('#f6d27a'), 0.95, 0.55, 0.4, None, 0.3)
    # 콜라겐 결
    for k in range(9):
        yy = -95 + k * 30
        pts = [cam.p(x, yy + 8 * math.sin(x * 0.02 + k * 1.7)) for x in range(-560, 561, 40)]
        tube(cv, pts, cam.s(3.2), C('#f8c0b4'), a=0.35, spec=0.3)
    layer(cv, surf_y, '#fbe2cf', '#eab79c', thick=cam.s(46), a=1.0, spec=0.35)
    # 표피 세포 결(작은 줄)
    if vessels:
        cap = lambda x: cap_y + 14 * math.sin(x * 0.012 + 0.5)
        for (yo, rr, k_) in ((cap_y, 13, 1.0), (cap_y + 120, 11, 0.8)):
            seg_l = [cam.p(x, yo + 14 * math.sin(x * 0.012 + 0.5 + yo)) for x in range(-560, int(burst_x - 22) if (burst and yo == cap_y) else 561, 20)]
            seg_r = [cam.p(x, yo + 14 * math.sin(x * 0.012 + 0.5 + yo)) for x in range(int(burst_x + 22), 561, 20)] if (burst and yo == cap_y) else []
            for sg in (seg_l, seg_r):
                if len(sg) > 1:
                    tube(cv, sg, cam.s(rr), C('#e2575a') * k_, a=0.9, spec=0.6, rim=0.45)
                    tube(cv, sg, cam.s(rr * 0.55), C('#ff8a80') * k_, a=0.25, spec=0.2)
            # 흐르는 적혈구
            if flow and not (burst and yo == cap_y):
                for j in range(12):
                    x = (-560 + ((j * 97 + t * 160 * flow) % 1120))
                    rbc(cv, *cam.p(x, yo + 14 * math.sin(x * 0.012 + 0.5 + yo)), cam.s(rr * 0.75), ang=0.6, a=0.95)
    return surf_y


def spill(cv, cam, t, k, cx=0.0, cy=-40.0, n=46, spread=1.0, col=None, darken=0.0, seed=3, eaten=0.0, eat_xy=None):
    """혈관 밖으로 새어 나와 고인 적혈구 무리(k 0..1 퍼짐)."""
    R = np.random.default_rng(seed)
    for i in range(n):
        ang = R.uniform(0, 6.28); dist = math.sqrt(R.uniform(0, 1)) * 130 * spread
        kk = clamp(k * 1.4 - R.uniform(0, 0.4))
        if kk <= 0: continue
        x = cx + math.cos(ang) * dist * eout(kk) + 4 * math.sin(t * 2 + i); y = cy + math.sin(ang) * dist * 0.55 * eout(kk) + 3 * math.cos(t * 1.7 + i)
        if eaten and eat_xy is not None and R.uniform() < eaten:
            continue
        c_ = mixc(RBC if col is None else col, C('#4a2a6a'), darken * R.uniform(0.8, 1.0))
        rbc(cv, *cam.p(x, y), cam.s(R.uniform(8, 11)), ang=R.uniform(0, 3) + t * R.uniform(-1, 1), col=c_, a=min(1, kk * 2))


def macrophage(cv, cam, x, y, r, t, seed=0, col=None, granules=None, face_k=0.0, reach=(0.0, 0.0), a=0.96, nuc=True):
    """대식세포(청소부 면역세포): 말랑한 덩어리 + 꿈틀대는 위족 + 콩팥 모양 핵 + 작은 알갱이."""
    col = MAC if col is None else col
    R = np.random.default_rng(seed); pts = [(*cam.p(x, y), cam.s(r))]
    for j in range(6):
        an = j / 6 * 6.28 + seed + 0.25 * math.sin(t * 1.3 + j)
        L = r * (0.8 + 0.35 * math.sin(t * 2.1 + j * 1.7 + seed))
        if j == 0 and reach[0]: L += r * 0.7 * reach[0]; an = math.atan2(reach[1], reach[0])
        pts.append((*cam.p(x + math.cos(an) * L, y + math.sin(an) * L * 0.8), cam.s(r * 0.36)))
    soft_blob(cv, pts, col, spec=0.75, rim=0.6, sss=0.5, a=a)
    if nuc: gshape(cv, [cam.p(*p) for p in ell_pts(x + r * 0.15, y + r * 0.05, r * 0.42, r * 0.3, 30, 0.4, lambda q: 1 - 0.25 * np.exp(-((q - 1.2) / 0.5) ** 2))], MAC_N, soft=cam.s(r * 0.12), spec=0.6, rim=0.3, a=0.85)
    gc, gn = granules if granules is not None else (C('#f0f6a0'), 7)
    for i in range(gn):
        an = R.uniform(0, 6.28); d = r * math.sqrt(R.uniform(0.15, 0.75))
        sphere(cv, *cam.p(x + math.cos(an + t * 0.3) * d, y + math.sin(an + t * 0.3) * d * 0.8), cam.s(r * R.uniform(0.06, 0.1)), gc, 0.95, 0.6, 0.3)
    if face_k > 0:
        face(cv, *cam.p(x - r * 0.25, y - r * 0.15), cam.s(r * 0.17), t, 'smile', look=(-1, 0), seed=seed)


# ====================================================================== 분자
def pyrrole(cv, x, y, s, ang, col, a=1.0):
    pts = [(x + s * math.cos(ang + k * 2 * math.pi / 5), y + s * math.sin(ang + k * 2 * math.pi / 5)) for k in range(6)]
    tube(cv, pts, s * 0.24, col, a=a, spec=0.8, rim=0.5)


def heme(cv, x, y, s, t, col=None, fe=1.0, glow=0.5, open_k=0.0, fe_off=(0, 0)):
    """헴(포르피린 고리 + 가운데 철). open_k: 고리가 잘려 펴짐(→ 빌리베르딘 사슬)."""
    col = C('#e04a4a') if col is None else col
    # 고리 → 사슬: 4개의 피롤 위치를 원 → 활 모양으로
    P = []
    for k in range(4):
        a_ring = -math.pi * 3 / 4 + k * math.pi / 2
        pr = (x + s * 1.25 * math.cos(a_ring), y + s * 1.25 * math.sin(a_ring))
        pl = (x + (k - 1.5) * s * 1.55, y + s * 0.5 * math.sin(k * 1.3 + 0.6) - s * 0.2)
        e = ease(open_k); P.append((pr[0] * (1 - e) + pl[0] * e, pr[1] * (1 - e) + pl[1] * e, a_ring * (1 - e) + (k * 1.1) * e))
    bridge = P + ([P[0]] if open_k < 0.15 else [])
    tube(cv, [(p[0], p[1]) for p in bridge], s * 0.16, col * 0.85, a=1.0, spec=0.6)
    for (px, py, pa) in P:
        pyrrole(cv, px, py, s * 0.5, pa, col)
        glow_dot(cv, px, py, s * 0.4, col, glow * 0.4)
    if fe > 0:
        fx, fy = x + fe_off[0], y + fe_off[1]
        sphere(cv, fx, fy, s * 0.42, C('#d98a3a'), fe, 0.85, 0.5, C('#ffd9a0'), 0.2)
        glow_dot(cv, fx, fy, s * 0.5, C('#ffb060'), 0.3 * fe)


def hemoglobin(cv, x, y, s, t, ox=1.0):
    """헤모글로빈(네 개 단백질 덩어리 + 각 헴). ox 1=산소 붙음(선홍) → 0=잃음(검붉은 보라)."""
    ca = mixc(C('#5a2a62'), C('#e2524e'), ox); cb = mixc(C('#3e2a6a'), C('#f07a62'), ox)
    sub = [(-0.55, -0.45, ca), (0.55, -0.4, cb), (-0.5, 0.5, cb), (0.58, 0.48, ca)]
    for k, (dx, dy, cc) in enumerate(sub):
        wob = 1 + 0.03 * math.sin(t * 3 + k)
        soft_blob(cv, [(x + dx * s, y + dy * s, s * 0.62 * wob), (x + dx * s * 1.25, y + dy * s * 0.9, s * 0.4), (x + dx * s * 0.7, y + dy * s * 1.25, s * 0.38)], cc, spec=0.7, rim=0.55, sss=0.5)
    for k, (dx, dy, cc) in enumerate(sub):
        hx, hy = x + dx * s * 1.05, y + dy * s * 1.05
        gshape(cv, ell_pts(hx, hy, s * 0.24, s * 0.12, 20, 0.6 * dx), mixc(C('#6a1a3a'), C('#ff5a4a'), ox), soft=3, spec=0.8, emis=0.4 * ox)
        sphere(cv, hx, hy, s * 0.07, C('#e09a4a'), 1, 0.8, 0.4)


def o2(cv, x, y, s, a=1.0):
    sphere(cv, x - s * 0.55, y, s, C('#ff6a6a'), a, 0.85, 0.5, C('#ffd0d0'), 0.2)
    sphere(cv, x + s * 0.55, y, s, C('#ff6a6a'), a, 0.85, 0.5, C('#ffd0d0'), 0.2)


def chain(cv, x, y, s, t, col, a=1.0, glow=0.8, wave=1.0):
    """열린 사슬 색소(빌리베르딘·빌리루빈): 피롤 4개가 굽이진 줄로."""
    pts = []
    for k in range(4):
        px = x + (k - 1.5) * s * 1.55; py = y + s * 0.45 * math.sin(k * 1.4 + 0.6 + t * 2 * wave) - s * 0.2
        pts.append((px, py))
    tube(cv, pts, s * 0.16, col * 0.85, a=a, spec=0.6)
    for k, (px, py) in enumerate(pts):
        pyrrole(cv, px, py, s * 0.5, k * 1.1 + 0.3 * math.sin(t * 2 + k), col, a)
        glow_dot(cv, px, py, s * 0.9, col, glow * 0.45 * a)


def enzyme(cv, x, y, s, t, bite=0.0, a=1.0):
    """헴 산화효소(보라 단백질, 가운데 빛나는 홈이 물었다 놓음)."""
    gape = 0.35 + 0.35 * bite
    pts = [(x, y)] + [(x + s * math.cos(an) * (1 + 0.04 * math.sin(an * 4 + t * 3)), y + s * math.sin(an) * 0.9) for an in np.linspace(gape, 2 * math.pi - gape, 40)]
    gshape(cv, pts, C('#9a6ae0'), soft=s * 0.3, spec=0.8, rim=0.6, sss=0.4, a=a)
    glow_dot(cv, x + s * 0.3, y, s * 0.35, C('#e0c0ff'), 0.6 * a)
    R = np.random.default_rng(2)
    for i in range(5):
        an = R.uniform(gape + 0.4, 2 * math.pi - gape - 0.4); sphere(cv, x + s * 0.8 * math.cos(an), y + s * 0.7 * math.sin(an), s * 0.18, C('#b48af0'), a, 0.6, 0.4)


# ====================================================================== 장면
def bruise_green_shift(c):
    """훅: 팔뚝 위 멍이 빨강 → 보라 → 초록으로 스르륵 변하고, 초록이 되는 순간 물음 파동(아래 2/3)."""
    cv = c.cv; u = c.u; t = c.t
    arm_bg(cv, t)
    sh = 1.2 * math.sin(t * 19)
    cam = cam_push(cv, u, 1.0, 1.22, cx=(-10 + sh, 40), cy=(0, 30), rot=(0.04, 0.0))
    hook_punch(cam, t)
    st = 0.02 + 0.56 * eout(sstep(0.0, 0.8, u))
    skin_arm(cv, cam, t, stage=st, strength=1.0, bx=40, by=110, rx=100, ry=72, ring=1.0)
    x, y = cam.p(40, 110)
    if st > 0.45:
        k = sstep(0.45, 0.58, st)
        rings(cv, x, y, t, C('#c8ff8a'), n=3, rate=1.2, r0=cam.s(95), maxr=cam.s(210), w=4, k=0.6 * k, sq=0.7)
        tag(cv, '?!', x + cam.s(150), y - cam.s(95), size=34, box=(0.35, 0.62, 0.22), pop=k)
    bloom(cv, 0.85, 10, 0.4); fin(cv, c.rng, vig=0.3)


def color_steps_row(c):
    """피를 치우는 순서: 빨강 → 보라 → 초록 → 노랑 → 갈색 멍 조각이 화살표 따라 하나씩 톡톡 튀어나옴(카메라 옆으로)."""
    cv = c.cv; u = c.u; t = c.t
    bgx(cv, '#241a26', '#09060b', glow='#5a3a50', glow_xy=(0.5, 0.5), glow_r=0.8)
    cam = cam_push(cv, u, 1.12, 0.92, cx=(-150, 0), cy=(10, 0))
    cam.cx = -150 + 150 * eout(sstep(0.0, 0.62, u))
    cols = [RED, PURP, GREEN, YEL, BROWN]
    for i, col in enumerate(cols):
        x = -280 + i * 140; y = 18 * math.sin(i * 1.3 + t * 2)
        k = sstep(-0.1 + i * 0.13, 0.04 + i * 0.13, u)
        if k <= 0: continue
        sc = back_out(k, 2.0)
        X, Y = cam.p(x, y); r = cam.s(52) * sc
        shadow(cv, X, Y + r * 1.2, r * 0.9, r * 0.2, 0.35)
        sphere(cv, X, Y, r * 1.08, SKIN, 1, 0.4, 0.4, None, 0.4, squash=0.92)
        gshape(cv, ell_pts(X, Y, r * 0.78, r * 0.68, 40, 0, lambda a: 1 + 0.12 * np.sin(a * 3 + i)), col, soft=r * 0.45, spec=0.5, rim=0.3, sss=0.5, a=0.85)
        glow_dot(cv, X - r * 0.35, Y - r * 0.4, r * 0.15, C('#ffffff'), 0.6)
        if i < 4 and k > 0.6:
            arrow(cv, X + r * 1.15, Y, X + cam.s(140) - r * 1.25, Y + cam.s(18 * (math.sin((i + 1) * 1.3 + t * 2) - math.sin(i * 1.3 + t * 2))), col=(1, 1, 1), w=5, a=0.7)
    tag(cv, '순서', cam.p(0, 0)[0], cam.p(0, 120)[1], size=32, box=(0.85, 0.35, 0.3), pop=sstep(0.7, 0.9, u))
    bloom(cv, 0.85, 10, 0.4); fin(cv, c.rng)


def capillary_burst_skin(c):
    """부딪히면 혈관이 터짐: 피부 단면 위로 말랑한 공이 톡 눌러 표면이 꺼지고, 모세혈관 벽이 벌어지며 적혈구가 새어 나옴."""
    cv = c.cv; u = c.u; t = c.t
    hit = math.exp(-((u - 0.25) / 0.12) ** 2)
    cam = cam_push(cv, u, 1.18, 1.38, cx=(0, 10), cy=(-60, -50))
    cam.cx += 4 * math.sin(t * 40) * hit
    bk = sstep(0.25, 0.45, u)
    section(cv, cam, t, dip=40 * hit, dipx=0, burst=bk, burst_x=0, cap_y=-40)
    # 누르는 공
    by = -150 - 40 - 200 * (1 - min(1, u / 0.25)) + 140 * max(0, u - 0.3)
    bx = 0
    if by < -60:
        sphere(cv, *cam.p(bx, by - 30 + 30 * hit), cam.s(70), C('#7ab8ff'), 1, 0.8, 0.5, C('#e0f4ff'), 0.3, squash=1 - 0.2 * hit)
    if hit > 0.3: rings(cv, *cam.p(0, -150), t, C('#fff0c0'), n=2, rate=2.0, r0=cam.s(40), maxr=cam.s(200), w=4, k=0.7 * hit, sq=0.35)
    # 터진 곳에서 새는 적혈구
    if bk > 0:
        spill(cv, cam, t, bk * 0.55, cx=0, cy=-40, n=26, spread=0.8)
        glow_dot(cv, *cam.p(0, -40), cam.s(40), C('#ff8a7a'), 0.4 * bk)
    tag(cv, '혈관', cam.p(-170, 0)[0], cam.p(0, -40)[1] - cam.s(46), size=30, box=(0.8, 0.25, 0.3), pop=sstep(0.1, 0.3, u))
    bloom(cv, 0.82, 10, 0.45); fin(cv, c.rng)


def blood_pool_red(c):
    """새어 나온 피가 고여 붉은 멍: 단면에서 적혈구 무리가 퍼져 고이고, 위 피부 표면이 빨갛게 비침(뒤로 빠지며)."""
    cv = c.cv; u = c.u; t = c.t
    cam = cam_push(cv, u, 1.45, 1.15, cx=(20, 0), cy=(-40, -70))
    section(cv, cam, t, burst=1.0, burst_x=0, cap_y=-40)
    k = 0.55 + 0.45 * eout(u)
    # 고인 곳 붉은 빛(퍼짐)
    glow_dot(cv, *cam.p(0, -50), cam.s(120 * k), C('#ff4a40'), 0.35)
    spill(cv, cam, t, k, cx=0, cy=-40, n=60, spread=1.1)
    # 표면 붉게 비침
    sx0, sy = cam.p(-140 * k, -150); sx1, _ = cam.p(140 * k, -150)
    s_ = Ink(cv); s_.ellipse((sx0 + sx1) / 2, sy + cam.s(4), (sx1 - sx0) / 2, cam.s(10), (0.85, 0.2, 0.25), 0.7 * k); s_.over(cam.s(6))
    tag(cv, '붉은 멍', cam.p(0, 0)[0], cam.p(0, -230)[1], size=32, box=(0.82, 0.2, 0.22), pop=sstep(0.3, 0.55, u))
    bloom(cv, 0.82, 10, 0.45); fin(cv, c.rng)


def hemoglobin_oxygen_leave(c):
    """헤모글로빈이 산소를 잃음: 네 덩어리 헤모글로빈에서 산소 분자(O₂)가 하나씩 떨어져 날아가고 색이 검붉게."""
    cv = c.cv; u = c.u; t = c.t
    bgx(cv, '#2a1020', '#0a0408', glow='#6a1a2a', glow_xy=(0.5, 0.5), glow_r=0.7)
    bokeh(cv, 15, 9, t, ['#ff6a6a', '#ff9a8a'], r=(12, 30), a=0.1)
    cam = cam_push(cv, u, 1.12, 1.3, cx=(0, 0), cy=(10, 0), rot=(0.0, 0.08))
    ox = 1 - eout(sstep(0.1, 0.85, u))
    cx, cy = cam.p(0, 10)
    hemoglobin(cv, cx, cy, cam.s(110), t, ox)
    for k, (dx, dy) in enumerate(((-0.95, -0.85), (0.95, -0.8), (-0.9, 0.95), (1.0, 0.9))):
        st = 0.12 + k * 0.17; q = sstep(st, st + 0.35, u)
        x = cx + cam.s(110) * dx * (1 + 1.8 * q); y = cy + cam.s(110) * dy * (1 + 1.4 * q) - cam.s(60) * q
        o2(cv, x, y, cam.s(15), a=1 - q * 0.8)
    tag(cv, '산소', cam.p(165, 0)[0], cam.p(0, -165)[1], size=32, box=(0.85, 0.25, 0.25), pop=sstep(0.15, 0.35, u))
    bloom(cv, 0.8, 10, 0.5); fin(cv, c.rng)


def bruise_dark_purple(c):
    """검푸른 보라색: 피부 겉 가까이 비스듬히, 멍이 짙은 보라로 깊어지며 빛이 표면을 쓸고 지나감."""
    cv = c.cv; u = c.u; t = c.t
    arm_bg(cv, t, warm=False)
    cam = cam_push(cv, u, 1.6, 1.85, cx=(70, 30), cy=(110, 110), rot=(-0.2, -0.12))
    st = 0.26 + 0.12 * eout(u)
    skin_arm(cv, cam, t, stage=st, strength=1.0, bx=40, by=110, rx=100, ry=72, ring=0.4)
    sx = lerp(-200, 300, u)
    glow_dot(cv, *cam.p(sx, 40), cam.s(70), C('#ffffff'), 0.1)
    tag(cv, '검푸른', cam.p(40, 110)[0], cam.p(40, 110)[1] + cam.s(105), size=30, box=(0.32, 0.22, 0.55), pop=sstep(0.2, 0.45, u))
    bloom(cv, 0.85, 10, 0.35); fin(cv, c.rng)


def immune_cells_arrive(c):
    """청소부 면역세포가 몰려옴: 단면 속 고인 적혈구 무리로 대식세포들이 꿈틀꿈틀 기어 들어감."""
    cv = c.cv; u = c.u; t = c.t
    cam = cam_push(cv, u, 1.5, 1.65, cx=(0, 20), cy=(-30, -30))
    section(cv, cam, t, burst=1.0, burst_x=0, cap_y=-40, flow=0.6)
    spill(cv, cam, t, 1.0, cx=0, cy=-40, n=50, spread=1.0, darken=0.85)
    for k, (sx, sy, ex, ey) in enumerate(((-420, 30, -150, -40), (420, 50, 150, -20), (-60, 160, -10, 40))):
        q = eout(sstep(0.0 + k * 0.1, 0.8 + k * 0.05, u))
        macrophage(cv, cam, lerp(sx, ex, q), lerp(sy, ey, q), 42, t, seed=k + 1, col=C('#8fdcc4'), reach=((ex - sx) * (1 - q) / 300, (ey - sy) * (1 - q) / 300))
    tag(cv, '면역세포', cam.p(0, 0)[0], cam.p(0, -140)[1], size=32, box=(0.15, 0.55, 0.5), pop=sstep(0.25, 0.5, u))
    bloom(cv, 0.82, 10, 0.45); fin(cv, c.rng)


def enzyme_break_heme(c):
    """효소로 헤모글로빈을 부숨: 대식세포 속, 보라 효소가 빨간 헴 고리를 '콱' 물어 고리를 끊음."""
    cv = c.cv; u = c.u; t = c.t
    bgx(cv, '#10262a', '#04090b', glow='#2a6a6a', glow_xy=(0.5, 0.5), glow_r=0.75)
    cam = cam_push(cv, u, 1.0, 1.15, cx=(0, -10), cy=(0, 10))
    # 큰 세포 안 느낌: 가장자리 막
    x, y = cam.p(0, 0)
    gshape(cv, ell_pts(x, y, cam.s(340), cam.s(240), 60, 0, lambda a: 1 + 0.04 * np.sin(a * 5 + t * 2)), C('#2a6a68'), soft=cam.s(40), spec=0.4, rim=0.8, a=0.45)
    bite = math.exp(-((u - 0.5) / 0.1) ** 2)
    ex = lerp(cam.p(260, 0)[0], cam.p(120, 0)[0], eout(sstep(0.0, 0.45, u)))
    opn = sstep(0.5, 0.85, u)
    heme(cv, cam.p(-40, 0)[0], cam.p(0, 0)[1], cam.s(70), t, col=mixc(C('#e04a4a'), C('#5a9a4a'), opn * 0.3), open_k=opn * 0.6)
    enzyme(cv, ex, cam.p(0, 0)[1], cam.s(80), t, bite=1 - bite)
    if bite > 0.3:
        sparkle(cv, *cam.p(60, -40), cam.s(40) * bite, C('#fff0c0'), 1.0)
    tag(cv, '효소', ex, cam.p(0, 130)[1], size=32, box=(0.55, 0.35, 0.85), pop=sstep(0.1, 0.3, u))
    tag(cv, '헴', cam.p(-40, 0)[0], cam.p(0, -130)[1], size=30, box=(0.8, 0.25, 0.25), pop=sstep(0.05, 0.25, u))
    bloom(cv, 0.8, 10, 0.5); fin(cv, c.rng)


def biliverdin_green_glow(c):
    """초록 색소 빌리베르딘: 끊긴 고리가 사슬로 쭉 펴지며 초록으로 빛나고, 철 알갱이가 톡 빠져나감."""
    cv = c.cv; u = c.u; t = c.t
    bgx(cv, '#0f2414', '#040905', glow='#2a6a2a', glow_xy=(0.5, 0.5), glow_r=0.7)
    bokeh(cv, 25, 10, t, ['#9aff8a', '#4adf7a'], r=(10, 30), a=0.12)
    cam = cam_push(cv, u, 1.25, 1.1, cx=(0, 0), cy=(0, 0), rot=(0.06, -0.03))
    opn = 0.6 + 0.4 * eout(sstep(0.0, 0.5, u))
    col = mixc(C('#c0503a'), C('#4ccf5a'), eout(sstep(0.0, 0.55, u)))
    feo = (cam.s(30 + 220 * eout(sstep(0.2, 0.7, u))), cam.s(-120 * eout(sstep(0.2, 0.7, u))))
    x, y = cam.p(0, 20)
    heme(cv, x, y, cam.s(72), t, col=col, open_k=opn, glow=0.9, fe=1.0, fe_off=feo)
    tag(cv, '빌리베르딘', x, y + cam.s(140), size=32, box=(0.25, 0.6, 0.3), pop=sstep(0.35, 0.6, u))
    bloom(cv, 0.75, 12, 0.6); fin(cv, c.rng)


def bilirubin_yellow_glow(c):
    """노란 빌리루빈: 초록 사슬이 꿈틀하며 노랗게 바뀜(다른 각도·가까이), 노란 빛이 퍼짐."""
    cv = c.cv; u = c.u; t = c.t
    k = eout(sstep(0.1, 0.7, u))
    bg_mix(cv, ('#0f2414', '#040905', '#2a6a2a', (0.5, 0.5), 0.7), ('#2a220a', '#0a0803', '#7a5a1a', (0.5, 0.5), 0.7), k)
    cam = cam_push(cv, u, 1.45, 1.6, cx=(30, -10), cy=(10, 0), rot=(-0.15, -0.08))
    col = mixc(C('#4ccf5a'), C('#ffcf3a'), k)
    x, y = cam.p(0, 10)
    chain(cv, x, y, cam.s(70), t, col, glow=0.9)
    if k > 0.3: rings(cv, x, y, t, C('#ffe27a'), n=3, rate=0.9, r0=cam.s(80), maxr=cam.s(260), w=4, k=0.5 * k, sq=0.6)
    sparkles(cv, 26, 8, t, (x - cam.s(240), y - cam.s(120), x + cam.s(240), y + cam.s(120)), col=(1, 0.95, 0.6), size=(10, 18))
    tag(cv, '빌리루빈', x, y + cam.s(120), size=32, box=(0.85, 0.65, 0.1), pop=sstep(0.4, 0.65, u))
    bloom(cv, 0.75, 12, 0.6); fin(cv, c.rng)


def mouse_icon(cv, x, y, s, t):
    """귀여운 실험 쥐(반짝 회색)."""
    tube(cv, bez((x + s * 0.9, y + s * 0.3), (x + s * 1.6, y + s * 0.6), (x + s * 1.9, y - s * 0.1 + 0.1 * s * math.sin(t * 4))), s * 0.08, C('#f0a0a8'), spec=0.5, r1=s * 0.04)
    sphere(cv, x + s * 0.2, y + s * 0.15, s * 0.85, C('#d8dce6'), 1, 0.7, 0.5, None, 0.3, squash=0.75)
    for sg in (-1, 1): sphere(cv, x - s * 0.55 + sg * s * 0.3, y - s * 0.55, s * 0.3, C('#f2b8c0'), 1, 0.6, 0.4)
    sphere(cv, x - s * 0.6, y - s * 0.1, s * 0.55, C('#e2e6ee'), 1, 0.7, 0.5)
    sphere(cv, x - s * 1.12, y - s * 0.02, s * 0.1, C('#ff8a9a'), 1, 0.8, 0.3)
    face(cv, x - s * 0.62, y - s * 0.16, s * 0.15, t, 'smile', blush=True)


def rat_enzyme_graph(c):
    """쥐 실험: 효소량 그래프가 6시간부터 오르고 1~3일째 꼭대기(빛나는 구간), 그 뒤 내려감 + 귀여운 쥐."""
    cv = c.cv; u = c.u; t = c.t
    bgx(cv, '#1c1a2c', '#08070f', glow='#3a3a6a', glow_xy=(0.5, 0.4), glow_r=0.8)
    cam = cam_push(cv, u, 1.0, 1.06, cx=(0, 10), cy=(0, 6))
    ox, oy = cam.p(0, 0)
    x0, y0, x1, y1 = ox - 300, oy - 215, ox + 300, oy + 225
    panel(cv, x0, y0, x1, y1, rad=24)
    gx0, gx1, gy0, gy1 = x0 + 50, x1 - 40, y0 + 95, y1 - 75
    # x: 0, 6시간, 1일, 2일, 3일, 5일, 7일 (시간 축 그대로)
    days = [0, 0.25, 1, 2, 3, 5, 7]; X = lambda d: gx0 + (gx1 - gx0) * math.sqrt(max(0.0, d) / 7)
    def curve(d):
        return cr_interp([0, 0.25, 0.6, 1, 2, 3, 5, 7], [0.05, 0.07, 0.5, 0.86, 1.0, 0.9, 0.45, 0.25], d)
    # 1~3일 구간 띠
    bk = sstep(0.55, 0.75, u)
    band = Ink(cv); band.rrect(X(1), gy0 - 6, X(3), gy1, 10, (1, 0.8, 0.3), 0.22 * bk); band.over(2)
    ink = Ink(cv); ink.line([(gx0, gy1), (gx1, gy1)], (0.6, 0.7, 0.9), 2.5)
    for d in days[1:]: ink.line([(X(d), gy1), (X(d), gy1 + 8)], (0.6, 0.7, 0.9), 2)
    ink.over()
    text(cv, '6시간', X(0.25), gy1 + 28, 24, (0.8, 0.85, 1), stroke=3)
    for d, s_ in ((1, '1일'), (3, '3일'), (7, '7일')): text(cv, s_, X(d), gy1 + 28, 26, (0.85, 0.9, 1), stroke=3)
    pen = eout(sstep(0.02, 0.8, u)) * 7
    ds = (np.linspace(0, 1, 120) ** 2) * max(0.01, pen)
    pts = [(X(d), gy1 - (gy1 - gy0) * 0.92 * float(curve(d))) for d in ds]
    glow_line(cv, pts, (0.75, 0.55, 1.0), w=6, glow=10)
    glow_dot(cv, *pts[-1], 9, C('#e8d8ff'), 1.2)
    tag(cv, '1~3일', (X(1) + X(3)) / 2, gy0 - 30, size=30, box=(0.9, 0.6, 0.15), pop=bk)
    mouse_icon(cv, x1 - 70, y0 + 55, 30, t)
    tag(cv, '효소', x0 + 70, y0 + 45, size=28, box=(0.55, 0.35, 0.85), pop=sstep(0.05, 0.25, u))
    bloom(cv, 0.85, 10, 0.4); fin(cv, c.rng)


def iron_brown_dust(c):
    """끝엔 철 성분이 갈색으로: 대식세포 속에 갈색 철 알갱이가 차곡차곡 모이고, 주변에 갈색 먼지가 가라앉음."""
    cv = c.cv; u = c.u; t = c.t
    bgx(cv, '#241a10', '#090604', glow='#6a4a2a', glow_xy=(0.5, 0.45), glow_r=0.75)
    cam = cam_push(cv, u, 1.2, 1.35, cx=(-20, 10), cy=(0, 10), rot=(0.05, 0.0))
    R = np.random.default_rng(31)
    for i in range(30):
        ph = (R.uniform() + t * R.uniform(0.08, 0.16)) % 1
        x = R.uniform(-330, 330); y = -260 + 520 * ph
        sphere(cv, *cam.p(x, y), cam.s(R.uniform(3, 6)), BROWN * 1.2, 0.7, 0.6, 0.3)
    n = int(6 + 30 * eout(u))
    macrophage(cv, cam, 0, 0, 120, t, seed=4, col=C('#d8e8dc'), granules=(C('#9a6a34'), n))
    for i in range(6):
        q = (t * 0.6 + i / 6) % 1; a = i * 1.05
        x = math.cos(a) * 260 * (1 - q); y = math.sin(a) * 180 * (1 - q)
        sphere(cv, *cam.p(x, y), cam.s(7), C('#b07a3a'), min(1, q * 4) * (1 - q), 0.8, 0.4)
    tag(cv, '철', cam.p(170, 0)[0], cam.p(0, -140)[1], size=32, box=(0.55, 0.35, 0.15), pop=sstep(0.2, 0.4, u))
    bloom(cv, 0.82, 10, 0.45); fin(cv, c.rng)


def bruise_fade_skin(c):
    """보통 2주쯤이면 사라짐: 팔 피부의 멍이 노랑 → 옅어져 사라지고, 아래 14칸 날짜 점이 차오름."""
    cv = c.cv; u = c.u; t = c.t
    arm_bg(cv, t)
    cam = cam_push(cv, u, 1.05, 1.15, cx=(0, 30), cy=(40, 60))
    k = sstep(0.0, 0.9, u)
    st = 0.6 + 0.35 * k
    skin_arm(cv, cam, t, stage=st, strength=1.0 - 0.95 * k, bx=40, by=110, rx=100 * (1 + 0.15 * k), ry=72 * (1 + 0.15 * k), ring=0.6)
    x, y = cam.p(40, 110)
    sparkles(cv, 33, 6, t, (x - 140, y - 90, x + 140, y + 90), col=(1, 0.97, 0.85), size=(10, 18), k=k)
    n = 14; yy = 60; xs = np.linspace(150, 570, n); fill = 1 + int(13 * k)
    p = Ink(cv); p.rrect(130, yy - 22, 590, yy + 22, 22, (0, 0, 0), 0.45); p.over(3)
    for i, x in enumerate(xs):
        on = i < fill
        sphere(cv, x, yy, 10 if on else 7, C('#ffd27a') if on else C('#5a5a6a'), 1, 0.7, 0.4)
    tag(cv, '2주', 360, yy + 52, size=32, box=(0.9, 0.55, 0.15), pop=sstep(0.6, 0.85, u))
    bloom(cv, 0.85, 10, 0.4); fin(cv, c.rng, vig=0.35)


def calendar_blur_guess(c):
    """색만 보고 며칠인지 맞히긴 어려움: 흐릿한 달력 칸 위로 멍 색 조각들이 이리저리 옮겨 다니고 물음표가 통통."""
    cv = c.cv; u = c.u; t = c.t
    bgx(cv, '#1e1e2a', '#08080e', glow='#3a3a5a', glow_xy=(0.5, 0.45), glow_r=0.8)
    cam = cam_push(cv, u, 1.0, 1.1, cx=(0, -10), cy=(10, 0), rot=(0.03, -0.03))
    ox, oy = cam.p(0, 0)
    x0, y0, x1, y1 = ox - 270, oy - 200, ox + 270, oy + 210
    panel(cv, x0, y0, x1, y1, rad=22, ctop='#f2f0f6', cbot='#d8d4e2', a=0.95)
    p = Ink(cv); p.rrect(x0, y0, x1, y0 + 56, 22, (0.85, 0.3, 0.3)); p.rrect(x0, y0 + 30, x1, y0 + 56, 0, (0.85, 0.3, 0.3)); p.over()
    cw = (x1 - x0 - 30) / 7; ch = (y1 - y0 - 80) / 4
    cells = [(x0 + 15 + cw * (i % 7) + cw / 2, y0 + 70 + ch * (i // 7) + ch / 2) for i in range(28)]
    g = Ink(cv)
    for (x, y) in cells: g.rrect(x - cw * 0.42, y - ch * 0.4, x + cw * 0.42, y + ch * 0.4, 8, (0.75, 0.74, 0.82), 0.6)
    g.over(1.5 + 2 * math.sin(t * 3) ** 2)
    cols = [RED, PURP, GREEN, YEL]
    R = np.random.default_rng(8)
    for k, col in enumerate(cols):
        seq = R.choice(28, 4, replace=False); ph = (t * 1.3 + k * 0.37) % 4; i0 = int(ph); f = ease(ph - i0)
        a_ = cells[seq[i0]]; b_ = cells[seq[(i0 + 1) % 4]]
        x = lerp(a_[0], b_[0], f); y = lerp(a_[1], b_[1], f) - 30 * math.sin(f * math.pi)
        gshape(cv, ell_pts(x, y, cw * 0.38, ch * 0.34, 30, 0, lambda a: 1 + 0.12 * np.sin(a * 3 + k)), col, soft=8, spec=0.6, rim=0.3, sss=0.4, a=0.92)
    hop = abs(math.sin(t * 5))
    text(cv, '?', ox + 200, oy - 230 - 20 * hop, 34, (1, 0.85, 0.3), stroke=4)
    text(cv, '?', ox - 215, oy - 225 - 20 * abs(math.sin(t * 5 + 1.5)), 32, (1, 0.85, 0.3), stroke=4)
    tag(cv, '어려워요', ox, y1 + 34, size=32, box=(0.85, 0.35, 0.3), pop=sstep(0.4, 0.65, u))
    bloom(cv, 0.9, 10, 0.3); fin(cv, c.rng)


def breakdown_chain_flow(c):
    """고인 피를 차례로 분해: 적혈구 → 헤모글로빈 → 초록 → 노랑 → 갈색 철, 구슬 길을 따라 빛 신호가 흐르고 카메라가 따라감."""
    cv = c.cv; u = c.u; t = c.t
    bgx(cv, '#1c1420', '#07050a', glow='#4a3050', glow_xy=(0.5, 0.5), glow_r=0.85)
    cam = cam_push(cv, u, 1.12, 1.2, cx=(-170, 170), cy=(0, 0))
    nodes = [(-420, 40), (-210, -50), (0, 30), (210, -40), (420, 40)]
    path = np.concatenate([bez(nodes[i], ((nodes[i][0] + nodes[i + 1][0]) / 2, (nodes[i][1] + nodes[i + 1][1]) / 2 - 70 * (-1) ** i), nodes[i + 1], 16)[:-1] for i in range(4)] + [np.array([nodes[-1]])])
    pp = np.array([cam.p(*p) for p in path])
    glow_line(cv, [tuple(p) for p in pp], (0.75, 0.6, 0.85), w=4, glow=8, k=0.6, core_k=0.3)
    pulse_along(cv, pp, (t * 0.5) % 1, C('#ffe0b0'), r=cam.s(9), n=3, spacing=0.33)
    for i, (x, y) in enumerate(nodes):
        X, Y = cam.p(x, y + 8 * math.sin(t * 2.2 + i)); r = cam.s(80)
        k = sstep(i * 0.12, i * 0.12 + 0.15, u + 0.05)
        sc = back_out(k, 2)
        if sc <= 0: continue
        if i == 0: rbc(cv, X, Y, r * 0.9 * sc, ang=0.5 + 0.2 * math.sin(t))
        elif i == 1: hemoglobin(cv, X, Y, r * 0.55 * sc, t, ox=0.1)
        elif i == 2: chain(cv, X, Y, r * 0.32 * sc, t, C('#4ccf5a'), glow=0.7)
        elif i == 3: chain(cv, X, Y, r * 0.32 * sc, t + 1, C('#ffcf3a'), glow=0.7)
        else:
            for j in range(7):
                a = j * 0.9 + t; sphere(cv, X + r * 0.35 * math.cos(a) * sc, Y + r * 0.3 * math.sin(a) * sc, r * 0.2 * sc, C('#9a6a34'), 1, 0.7, 0.4)
    tag(cv, '분해', cam.p(0, 0)[0], cam.p(0, 170)[1], size=32, box=(0.85, 0.35, 0.3), pop=sstep(0.5, 0.75, u))
    bloom(cv, 0.8, 10, 0.5); fin(cv, c.rng)


def end(c):
    """끝: 귀여운 청소부 대식세포가 작은 빗자루로 색 알갱이를 쓱쓱 쓸며 통통 웃음(위 2/3), 반짝이."""
    cv = c.cv; t = c.T if c.end else c.t
    bgx(cv, '#3a2a5a', '#120a22', glow='#b08ad0', glow_xy=(0.5, 0.32), glow_r=0.6)
    bokeh(cv, 71, 14, t, ['#ffffff', '#c8ffda', '#ffe6a0'], r=(8, 26), a=0.22, drift=(4, -10))
    hop = abs(math.sin(t * 3.4)); sw = math.sin(t * 6)
    cx, cy = 330, 205 - 26 * hop
    shadow(cv, cx, 330, 110 * (1 - 0.3 * hop), 13, 0.35)
    # 빗자루
    hx0, hy0 = cx + 95, cy - 40; hx1, hy1 = cx + 150 + 30 * sw, cy + 105
    tube(cv, [(hx0, hy0), (hx1, hy1)], 6, C('#c88a4a'), spec=0.6)
    bp = [(hx1 - 26, hy1 - 6), (hx1 + 26, hy1 - 6), (hx1 + 40, hy1 + 40), (hx1 - 40, hy1 + 40)]
    gshape(cv, bp, C('#f2d27a'), soft=8, spec=0.5, rim=0.3)
    cam = Cam(cv, 0, 0, 1.0)
    macrophage(cv, cam, cx - 360, cy - 275, 92, t, seed=2, col=C('#9fe6cc'), granules=(C('#f0f6a0'), 0), nuc=False)
    face(cv, cx - 4, cy - 10, 20, t, 'happy' if hop > 0.6 else 'smile', mouth_open=hop)
    for i, col in enumerate((GREEN, YEL, BROWN, PURP)):
        q = (t * 0.8 + i / 4) % 1
        x = hx1 + 40 + 220 * q; y = hy1 + 30 - 60 * math.sin(q * math.pi)
        sphere(cv, x, y, 9, col, 1 - q, 0.7, 0.4)
    for j in range(7):
        q = (t * 0.8 + j / 7) % 1; an = j * 0.9 + 0.3
        sparkle(cv, cx + (170 + 40 * q) * math.cos(an), cy + (110 + 30 * q) * math.sin(an) * 0.8, 18 * math.sin(q * math.pi) + 2, C('#fff3b0'), 1.0)
    bloom(cv, 0.85, 10, 0.45); fin(cv, c.rng, vig=0.3, grain=0.01)


SHOTS = {'bruise_green_shift': bruise_green_shift, 'color_steps_row': color_steps_row, 'capillary_burst_skin': capillary_burst_skin,
         'blood_pool_red': blood_pool_red, 'hemoglobin_oxygen_leave': hemoglobin_oxygen_leave, 'bruise_dark_purple': bruise_dark_purple,
         'immune_cells_arrive': immune_cells_arrive, 'enzyme_break_heme': enzyme_break_heme, 'biliverdin_green_glow': biliverdin_green_glow,
         'bilirubin_yellow_glow': bilirubin_yellow_glow, 'rat_enzyme_graph': rat_enzyme_graph, 'iron_brown_dust': iron_brown_dust,
         'bruise_fade_skin': bruise_fade_skin, 'calendar_blur_guess': calendar_blur_guess, 'breakdown_chain_flow': breakdown_chain_flow, 'end': end}
