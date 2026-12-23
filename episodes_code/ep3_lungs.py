"""숨쉬기 편(2세대, 3D 도트). 사람 가슴 해부 모형을 앞(관상면)·옆(시상면)으로 자른 절개도. 단위 1 = 1cm.
실제 치수(성인 근사):
  가슴 안쪽 폭 약 27~29cm, 앞뒤 약 18cm, 폐 높이(꼭대기~바닥) 약 25cm
  기관 길이 약 11~12cm, 지름 약 2cm, 갈림(기관 분기부) 4~5번 등뼈 높이
  오른쪽 주기관지 짧고 가파름(약 2.5cm, 세로에서 약 25°), 왼쪽 길고 눕힘(약 5cm, 약 45°)
  오른쪽 횡격막 돔이 왼쪽보다 약간 높음(아래 간), 심장은 가운데에서 왼쪽으로
원리: 횡격막 수축 → 돔이 내려가 납작, 바깥갈비사이근 → 갈비뼈 위·앞으로 → 가슴 부피 ↑ → 폐 속 압력 ↓(보일) → 공기 유입.
      쉴 때 날숨은 폐 탄성으로 저절로(근육 안 씀). 폐에는 스스로 움직이는 근육이 없다.
비트: beats/s-lungs 72bpm 10마디(박 0.833초, 원래 84bpm을 느리게). CYCLE_BEATS=4(화면 숨 1번 = 1마디 3.33초), 실제 속도 구간은 숨 1번 4초(1분 15번)."""
import numpy as np, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import *
from PIL import Image, ImageDraw, ImageFont

ENGINE3 = True
SCENE_Y = 120
REAL_PERIOD = 4.0          # 쉴 때 숨 1번 약 4초(1분 15번)
CYCLE_BEATS = 4
BPM = 72                   # beats/s-lungs
BEAT = 60 / BPM
SCREEN_FAST = REAL_PERIOD / (BEAT * CYCLE_BEATS)   # 설명 구간(숨 1번 = 1마디)이 실제보다 빠른 배수 = 1.2
NEXT_TEXT = '다음 원리: 에스컬레이터 계단은 어디로 사라질까?'

TC = {'bone': (176, 120, 70), 'lung': (190, 70, 110), 'air': (30, 120, 200), 'mus': (180, 40, 50),
      'pl': (40, 150, 170), 'p': (200, 70, 60), 'ok': (50, 150, 70)}
SEGMENTS = [
    dict(id='real', bars=1, slow=SCREEN_FAST, label='실제 속도', sub='쉴 때 숨 1번 약 4초',
         caps=[(0, '숨은 어떻게', '들어올까?', 'You breathe ~20,000 times a day')]),
    dict(id='parts', bars=1, label='가슴 속 구조', sub='앞에서 자른 모습 · 실제 비율(cm)',
         caps=[(0, '갈비뼈 우리 안에', '폐 두 개', 'Two lungs inside the rib cage'),
               (2, '바닥엔 둥근 근육', '횡격막', 'The floor: the diaphragm')],
         tags=[(0, 1, '갈비뼈|RIBS', TC['bone']), (1, 2, '폐|LUNGS', TC['lung']),
               (2, 3, '기관|TRACHEA', TC['air']), (3, 4, '횡격막|DIAPHRAGM', TC['mus'])]),
    dict(id='inhale', bars=2, label='들숨', sub=f'오른쪽 폐 세로 단면 · 화면 {SCREEN_FAST:.1f}배 빠르게',
         caps=[(0, '횡격막이 수축해', '아래로 납작!', 'The diaphragm contracts and flattens'),
               (4, '갈비뼈는 위·앞으로', '가슴이 커진다', 'Ribs swing up and out')],
         tags=[(0, 4, '횡격막 ↓|DIAPHRAGM DOWN', TC['mus']), (4, 8, '갈비사이근|INTERCOSTALS', TC['mus'])]),
    dict(id='twist', bars=1, label='반전', sub='폐 스스로는 못 움직인다',
         caps=[(0, '반전! 폐에는', '부풀릴 근육이 없다', "Twist: lungs can't inflate themselves"),
               (2, '가슴벽에 붙어서', '끌려 커질 뿐', 'The chest wall pulls them open')],
         tags=[(0, 4, '가슴막(흉막)|PLEURA', TC['pl'])]),
    dict(id='boyle', bars=1, label='보일의 법칙', sub='부피 ↑ → 압력 ↓',
         caps=[(0, '가슴이 커지면', '폐 속 압력 ↓', 'More volume, less pressure'),
               (2, '바깥보다 낮아서', '공기가 밀려 들어옴', 'Outside air rushes in')],
         tags=[(0, 4, '압력 차|PRESSURE GAP', TC['p'])]),
    dict(id='airway', bars=2, label='확대', sub='기관 → 기관지 → 세기관지 → 허파꽈리',
         caps=[(0, '기관이 둘로, 또 둘로', '나뭇가지처럼 갈라져', 'Branching like a tree'),
               (4, '끝엔 허파꽈리', '약 4억 8천만 개!', '~480 million alveoli'),
               (6, '다 펼치면', '약 70m²', 'About 70 square metres')],
         tags=[(0, 4, '기관지 나무|BRONCHIAL TREE', TC['air']), (4, 8, '허파꽈리|ALVEOLI', TC['lung'])]),
    dict(id='exhale', bars=1, label='날숨', sub='쉴 때는 근육 힘 OFF',
         caps=[(0, '내쉴 땐 힘만 빼면', '폐가 알아서 오므라듦', 'Exhale: elastic recoil'),
               (2, '숨 쉬는 주인공은', '폐가 아니라 가슴!', 'The chest breathes for the lungs')],
         tags=[(1, 4, '탄성 반동|ELASTIC RECOIL', TC['ok'])]),
    dict(id='end', bars=1, label='원리 #15', sub='몸 속 · 비트 머신'),
]
# 소리 성격: 들숨 = 휙(whoosh), 날숨 = 쉭(hiss), 횡격막 = 낮은 쿵(clunk), 부품·가지 = 틱
SFX = {
    'real': [(0.0, 'whoosh', 0.9), (0.0, 'clunk', 0.5), (0.375, 'hiss', 0.7)],
    'parts': [(0.0, 'tick', 0.7), (0.25, 'tick', 0.7), (0.5, 'tick', 0.7), (0.75, 'tick', 0.7)],
    'inhale': [(0.0, 'whoosh', 0.7), (0.0, 'clunk', 0.55), (0.25, 'clunk', 0.4), (0.5, 'hiss', 0.6), (0.75, 'tick', 0.45)],
    'twist': [(0.0, 'hit', 0.8), (0.25, 'click', 0.5), (0.5, 'hiss', 0.5), (0.75, 'click', 0.5)],
    'boyle': [(0.0, 'whoosh', 0.8), (0.25, 'tick', 0.5), (0.5, 'hiss', 0.6), (0.75, 'tick', 0.5)],
    'airway': [(k / 8, 'tick', 0.55) for k in range(8)] + [(0.0, 'whoosh', 0.45), (0.5, 'hiss', 0.4)],
    'exhale': [(0.0, 'whoosh', 0.45), (0.25, 'hiss', 0.8), (0.5, 'tick', 0.4), (0.75, 'tick', 0.4)],
    'end': [(0.0, 'tick', 0.4), (0.25, 'click', 0.6), (0.5, 'click', 0.6), (0.75, 'whoosh', 0.45)],
}

# =====================================================================
# 재료(Endesga 32 팔레트 색)
# =====================================================================
M = dict(MATS)
M.update({
    'bone':  ramp('3e2731', '733e39', 'c28569', 'e8b796', 'ead4aa', 'ffffff'),
    'bonec': ramp('733e39', 'c28569', 'e8b796', 'ead4aa', 'ead4aa', 'ffffff'),
    'cart':  ramp('3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ead4aa', 'ffffff'),
    'skin':  ramp('3e2731', '733e39', 'b86f50', 'c28569', 'e8b796', 'ead4aa'),
    'tissue': ramp('181425', '3e2731', '68386c', '733e39', 'b86f50', 'e4a672'),
    'lung':  ramp('3e2731', '68386c', 'b55088', 'f6757a', 'e8b796', 'ffffff'),
    'lungc': np.array([hx('68386c'), hx('b55088'), hx('f6757a'), np.array([247.0, 119.0, 123.0]), hx('e8b796'), hx('ffffff')]),
    'diaph': ramp('3e2731', '733e39', 'a22633', 'e43b44', 'f6757a', 'ead4aa'),
    'diaphc': ramp('3e2731', '733e39', 'a22633', 'e43b44', 'f6757a', 'ffffff'),
    'tendon': ramp('262b44', '3a4466', '8b9bb4', 'c0cbdc', 'ead4aa', 'ffffff'),
    'heart': ramp('3e2731', '733e39', 'a22633', 'e43b44', 'f77622', 'feae34'),
    'heartc': ramp('3e2731', '733e39', 'a22633', '733e39', 'be4a2f', 'e4a672'),
    'liver': ramp('181425', '3e2731', '733e39', 'b86f50', 'c28569', 'e4a672'),
    'liverc': ramp('3e2731', '733e39', 'b86f50', 'b86f50', 'c28569', 'e4a672'),
    'stomc': ramp('3e2731', '68386c', 'b55088', 'b55088', 'f6757a', 'ead4aa'),
    'stom':  ramp('3e2731', '68386c', 'b55088', 'f6757a', 'e8b796', 'ead4aa'),
    'trach': ramp('262b44', '3a4466', '8b9bb4', 'c0cbdc', 'ead4aa', 'ffffff'),
    'airc':  ramp('124e89', '124e89', '2f6db8', '0099db', '86c8f0', 'ffffff'),
    'stand': ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),
    'alv':   ramp('3e2731', '68386c', 'b55088', 'f6757a', 'e8b796', 'ffffff'),
    'cap_r': ramp('3e2731', '733e39', 'a22633', 'e43b44', 'f6757a', 'ffffff'),
    'cap_b': ramp('181425', '262b44', '124e89', '2f6db8', '0099db', '86c8f0'),
})
M['_shiny'] = set(MATS['_shiny']) | {'lung', 'alv'}

# =====================================================================
# 치수(cm). x = 화면 오른쪽(환자 왼쪽 +), y = 위, z = 앞(배 쪽 +)
# =====================================================================
YK = [-6, -2, 2, 10, 18, 23, 26.5, 30]
def thor_a(y): return np.interp(y, YK, [13.2, 13.8, 14.2, 14.4, 13.3, 10.8, 6.9, 5.0])   # 가슴 안쪽 반폭
def thor_b(y): return np.interp(y, YK, [8.6, 9.0, 9.2, 9.0, 8.4, 7.2, 5.4, 4.6])        # 가슴 안쪽 반깊이
DESC = 2.0            # 들숨 때 돔 내려감(화면, 조용한 숨 1~2cm)
APEX_Y = 28.2
CARINA = (0.0, 19.5, -1.4)

def expand(e): return 1 + 0.025 * e, 1 + 0.045 * e   # 갈비뼈가 들리며 좌우·앞뒤로 커짐

def dome_y(x, z, e):
    """횡격막 윗면 높이: 오른쪽(x<0) 돔이 조금 높고 가운데(중심힘줄)는 살짝 낮음. 들숨이면 돔이 내려가 납작."""
    A, B = expand(e)
    a0, b0 = 14.3 * A, 9.25 * B
    x = np.asarray(x, float); z = np.asarray(z, float)
    rho2 = (x / a0) ** 2 + (z / b0) ** 2
    ye = -2.0 + 3.4 * np.clip(z / b0, -1, 1)            # 붙는 곳: 앞 높고 뒤 낮음
    top = 9.2 + 0.5 * np.tanh(-x / 4.0) - 0.9 * np.exp(-(x / 2.6) ** 2) - DESC * e
    s = np.clip(1 - rho2, 0, 1) ** (0.5 + 0.25 * e)
    return ye + (top - ye) * s

# ---------------------------------------------------------------------
# 메시 도구
# ---------------------------------------------------------------------
def orient(V, F):
    """닫힌 메시 겉면이 바깥을 보게(부피 부호로)."""
    V = np.asarray(V, float); F = np.asarray(F, int)
    A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    vol = np.einsum('ij,ij->i', A, np.cross(B, C)).sum()
    return F[:, ::-1].copy() if vol < 0 else F

def grid_faces(nv, nu, off=0, wrap=True):
    F = []
    for i in range(nv - 1):
        for j in range(nu if wrap else nu - 1):
            j2 = (j + 1) % nu
            a, b, c_, d = off + i * nu + j, off + i * nu + j2, off + (i + 1) * nu + j2, off + (i + 1) * nu + j
            F += [(a, b, c_), (a, c_, d)]
    return F

def closed_grid(P, bottom=None, top=None, mat='lung', **kw):
    """P: (nv, nu, 3) 고리들. bottom/top 점으로 뚜껑."""
    nv, nu = P.shape[:2]
    V = list(P.reshape(-1, 3)); F = grid_faces(nv, nu)
    if bottom is not None:
        ci = len(V); V.append(bottom); F += [(ci, (j + 1) % nu, j) for j in range(nu)]
    if top is not None:
        ci = len(V); V.append(top); o = (nv - 1) * nu; F += [(ci, o + j, o + (j + 1) % nu) for j in range(nu)]
    V = np.array(V); F = orient(V, np.array(F))
    return Mesh(V, F, mat, **kw)

def slab(Ptop, Pbot, mat, **kw):
    """두 겹 격자(윗면, 아랫면, (nr, nu, 3))를 이어 닫힌 판."""
    nr, nu = Ptop.shape[:2]
    V = np.vstack([Ptop.reshape(-1, 3), Pbot.reshape(-1, 3)]); n = nr * nu
    F = grid_faces(nr, nu) + grid_faces(nr, nu, off=n)
    for j in range(nu):
        j2 = (j + 1) % nu
        for r in (0, nr - 1):
            a, b = r * nu + j, r * nu + j2
            F += [(a, b, n + b), (a, n + b, n + a)]
    F = orient(V, np.array(F))
    return Mesh(V, F, mat, **kw)

def tube_path(P, r, mat, n=6, **kw):
    P = np.asarray(P, float); m = len(P)
    T_ = np.gradient(P, axis=0); T_ /= np.linalg.norm(T_, axis=1, keepdims=True) + 1e-9
    ref = np.array([0.0, 1.0, 0.0])
    rings = []
    for i in range(m):
        t = T_[i]; rr = ref if abs(t @ ref) < 0.9 else np.array([1.0, 0, 0])
        u = np.cross(t, rr); u /= np.linalg.norm(u); v = np.cross(t, u)
        rings.append([P[i] + r * (math.cos(a) * u + math.sin(a) * v) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)])
    return closed_grid(np.array(rings), bottom=P[0], top=P[-1], mat=mat, **kw)

def rod(p0, p1, r, mat, n=8, **kw):
    p0 = np.asarray(p0, float); p1 = np.asarray(p1, float)
    return tube_path(np.stack([p0, p1]), r, mat, n=n, **kw)

def ellipsoid(c, r, mat, n=20, **kw):
    m = sphere(1.0, n, mat, **kw)
    return m.xf(chain(T(*c), Sc(*r)))

# ---------------------------------------------------------------------
# 몸 부품
# ---------------------------------------------------------------------
def lung_outline(y, u, side, e):
    """높이 y에서 폐 가로 단면 점(x, z): 바깥은 갈비뼈 안쪽 타원, 안쪽(가운데)은 세로 벽 + 심장 자리."""
    A, B = expand(e)
    aw = thor_a(y) * A - 0.45; bw = thor_b(y) * B - 0.45
    heart = math.exp(-((y - 7.0) / 5.0) ** 2) * (4.6 if side > 0 else 1.6)
    c, s = math.cos(u), math.sin(u)
    zc = -0.5
    z = zc + bw * 0.98 * math.copysign(abs(s) ** 0.75, s)
    m = 2.0 + heart * min(1.0, max(0.0, (z + 2.0) / 6.0))
    m = min(m, aw - 1.0)
    xc = (aw + m) / 2; w = (aw - m) / 2
    x = xc + w * math.copysign(abs(c) ** 0.75, c)
    lim = bw * math.sqrt(max(0.0, 1 - (x / aw) ** 2))
    z = max(-lim, min(lim, z))
    return side * x, z

def lung_mesh(side, e, clip, oid):
    nv, nu = 18, 32
    ax_ = side * 6.0
    yb = float(dome_y(side * 7.5, -0.5, e))
    rings = []
    for iv in range(nv):
        v = iv / (nv - 1)
        yr = yb + v * (APEX_Y - yb)
        tf = 1.0 if v < 0.72 else math.sqrt(max(0.0, 1 - ((v - 0.72) / 0.28) ** 2))
        ring = []
        for j in range(nu):
            u = 2 * math.pi * j / nu
            x, z = lung_outline(min(yr, 26.0), u, side, e)
            x = ax_ + (x - ax_) * tf; z = -0.8 + (z + 0.8) * tf
            yd = float(dome_y(x, z, e)) + 0.25
            w = v ** 0.55
            y = yd * (1 - w) + yr * w
            if v >= 0.999: x, y, z = ax_, APEX_Y, -0.8
            ring.append((x, y, z))
        rings.append(ring)
    P = np.array(rings)
    bc = (side * 7.5, float(dome_y(side * 7.5, -0.5, e)) + 0.25, -0.5)
    return closed_grid(P, bottom=bc, top=None, mat='lung', clip=clip, cap='lungc', oid=oid)

def diaphragm(e, clip):
    A, B = expand(e)
    nu = 36
    def grid(r0, r1, nr, dy):
        rows = []
        for rho in np.linspace(r0, r1, nr):
            row = []
            for j in range(nu):
                ph = 2 * math.pi * j / nu
                x = rho * 14.3 * A * math.cos(ph); z = rho * 9.25 * B * math.sin(ph)
                row.append((x, float(dome_y(x, z, e)) + dy, z))
            rows.append(row)
        return np.array(rows)
    def fib(Pw):
        a = np.arctan2(Pw[:, 2] / 9.0, Pw[:, 0] / 13.5)
        return np.where(np.sin(a * 46) > 0.55, -1, 0)
    mus = slab(grid(0.40, 1.0, 9, 0.0), grid(0.40, 1.0, 9, -0.85), 'diaph', clip=clip, cap='diaphc', oid=20, pattern=fib)
    ten = slab(grid(0.0, 0.42, 5, 0.02), grid(0.0, 0.42, 5, -0.8), 'tendon', clip=clip, cap='tendon', oid=21)
    return [mus, ten]

def rib_path(k, side, e):
    """k번 갈비뼈(1~12) 한쪽 경로 점들 + 연골이 시작하는 번호."""
    yp = 25.6 - 2.25 * (k - 1)
    drop = [2.5, 4.0, 5.2, 6.0, 6.4, 6.6, 6.6, 6.0, 5.4, 5.0, 3.0, 2.0][k - 1]
    t1 = 90 if k <= 7 else (72 if k <= 10 else (25 if k == 11 else 0))
    A, B = expand(e)
    pts = []
    ts = np.linspace(-92, t1, 16)
    for t in ts:
        f = (t + 92) / 182.0
        y = yp - drop * f ** 1.35
        aR = (thor_a(yp) + 0.45) * A; bR = (thor_b(yp) + 0.45) * B
        c, s = math.cos(math.radians(t)), math.sin(math.radians(t))
        x = side * (1.6 + (aR - 1.6) * c)
        z = bR * s
        y += e * 0.85 * max(0.0, (z + bR) / (2 * bR)) * (1.0 if k <= 10 else 0.3)
        pts.append((x, y, z))
    ci = int(np.searchsorted(ts, 58)) if k <= 10 else len(ts)
    return np.array(pts), ci

def ribcage(e, clip):
    ms = []
    for k in range(1, 13):
        for side in (-1, 1):
            P, ci = rib_path(k, side, e)
            ms.append(tube_path(P[:min(ci + 1, len(P))], 0.45, 'bone', n=6, clip=clip, cap='bonec', oid=30))
            if ci < len(P) - 1:
                ms.append(tube_path(P[ci:], 0.38, 'cart', n=6, clip=clip, cap='cart', oid=31))
    # 복장뼈
    A, B = expand(e)
    zf = thor_b(18) * B + 0.6
    ms.append(box(2.8, 13.0, 1.1, 'bone', clip=clip, cap='bonec', oid=32).xf(chain(T(0, 18.5 + 0.85 * e, zf), Rx(-0.12))))
    return ms

def spine(clip):
    ms = []
    for y in np.arange(-14.0, 33.0, 2.2):
        z = -thor_b(y) - 0.2 if y < 27 else -thor_b(27) - 0.6
        ms.append(cyl(1.7, 1.7, 10, 'bone', clip=clip, cap='bonec', oid=33).xf(T(0, y, z + 0.6)))
        ms.append(box(1.2, 1.4, 2.6, 'bone', clip=clip, cap='bonec', oid=33).xf(T(0, y - 0.2, z - 1.6)))
    return ms

SY = [-16, -6, 2, 8, 16, 22, 26, 29, 31, 33, 37]
def body_shell(e, clip):
    sa = np.interp  # 겉 몸통(근육·지방 포함) 반폭·반깊이
    A, B = expand(e)
    nu = 36; rows = []
    for y in SY:
        a = np.interp(y, SY, [13.8, 15.6, 16.6, 17.0, 17.2, 17.8, 18.4, 15.0, 8.0, 6.0, 5.8]) * (A if 0 < y < 26 else 1)
        b = np.interp(y, SY, [11.0, 12.0, 12.0, 11.8, 11.4, 10.4, 9.2, 7.6, 6.4, 5.6, 5.4]) * (B if 0 < y < 26 else 1)
        bel = 1.1 * e * math.exp(-((y + 6) / 6.0) ** 2)
        zc = -0.8 if y < 30 else -1.2
        row = []
        for j in range(nu):
            u = 2 * math.pi * j / nu; c, s = math.cos(u), math.sin(u)
            xs = a * math.copysign(abs(c) ** 0.85, c); zs = b * math.copysign(abs(s) ** 0.85, s)
            if zs > 0: zs += bel * s
            row.append((xs, y, zc + zs))
        rows.append(row)
    P = np.array(rows)
    return closed_grid(P, bottom=(0, SY[0], -0.8), top=(0, SY[-1], -1.2), mat='skin', clip=clip, cap='tissue', oid=10)

def _heart_prof():
    out = []
    for t in np.linspace(0, 1, 16):
        y = 10.2 * t
        r = 4.0 * math.sin(math.pi * min(1.0, t * 0.62 + 0.0)) ** 0.8 if t < 0.81 else 4.0 * math.sqrt(max(0.0, 1 - ((t - 0.81) / 0.19) ** 2)) * math.sin(math.pi * 0.5) ** 0.8
        out.append((max(r, 0.0), y))
    out[0] = (0.0, 0.0); out[-1] = (0.0, 10.2)
    return out
HEART = _heart_prof()
def organs(e, clip, mode):
    ms = []
    dz = -0.5 * DESC * e
    if mode == 'z':
        # 심장: 끝(심첨)이 왼쪽 아래 앞을 보는 물방울 모양. 앞 절개 모형에선 통째로(해부 모형처럼)
        h = lathe(HEART, 36, 'heart', oid=40)
        ms.append(h.xf(chain(T(-0.4, 13.6 + dz, -1.4), Rz(math.radians(36)), Rx(-0.25), Sc(1.0, 1.0, 0.85), T(0, -10.2, 0))))
        ms.append(rod((0.2, 12.0 + dz, -1.2), (0.6, 16.4 + dz, -1.6), 1.15, 'heart', n=10, oid=41))       # 대동맥
        ms.append(rod((1.6, 11.6 + dz, 0.2), (2.8, 15.0 + dz, -0.4), 0.95, 'cap_b', n=10, oid=44))        # 폐동맥
    # 간·위: 윗면이 횡격막 아래에 딱 붙어 같이 내려감(잘린 면)
    for (c, r, mat, cap, oid) in (((-4.8, -2.8, 0.2), (9.4, 6.2, 7.0), 'liver', 'liverc', 42),
                                  ((7.6, -1.6, 0.8), (4.4, 3.8, 4.0), 'stom', 'stomc', 43)):
        if mode == 'x' and oid == 43: continue
        m = ellipsoid(c, r, mat, 28, clip=clip, cap=cap, oid=oid)
        V = m.V.copy(); V[:, 1] -= DESC * e * 0.9
        lim = dome_y(V[:, 0], V[:, 2], e) - 0.9
        V[:, 1] = np.minimum(V[:, 1], lim)
        m.V = V; ms.append(m)
    return ms

# ---------- 기관·기관지 나무(2D 평면 z≈-0.5에 펼친 3D 관) ----------
def inside2d(x, y, side):
    a = thor_a(y) - 0.9
    m = 2.4 + (math.exp(-((y - 7.0) / 5.0) ** 2) * (4.0 if side > 0 else 1.4))
    if y > 24.5:
        lim = 6.0 + (thor_a(24.5) - 6.0) * max(0.0, (27.6 - y) / 3.1)
        a = min(a, abs(lim) + 1.2)
    return (m < side * x < a) and (y > float(dome_y(x, 0.0, 0.0)) + 1.0) and (y < 27.4)

def build_tree():
    rng = np.random.default_rng(20)
    segs = []   # (p0, p1, r, gen, side)
    def grow(p, ang, L, r, gen, side, maxg):
        for _ in range(6):
            q = p + L * np.array([math.sin(ang), -math.cos(ang)])
            if inside2d(q[0], q[1], side) or gen <= 1: break
            L *= 0.72
        segs.append((p.copy(), q.copy(), r, gen, side))
        if gen >= maxg: return
        spread = math.radians(30 + 10 * rng.random())
        for sgn in (-1, 1):
            grow(q, ang + sgn * spread + rng.normal(0, 0.12), L * (0.80 + 0.06 * rng.random()), r * 0.74, gen + 1, side, maxg)
    car = np.array(CARINA[:2])
    # 오른쪽: 주기관지 짧고 가파름 → 위엽, 중간(→중엽·아래엽)
    rmain = car + 2.5 * np.array([-math.sin(math.radians(25)), -math.cos(math.radians(25))])
    segs.append((car, rmain, 0.75, 1, -1))
    grow(rmain, math.radians(-130), 2.4, 0.5, 2, -1, 6)      # 위엽(위 바깥)
    rint = rmain + np.array([-0.6, -2.4]); segs.append((rmain, rint, 0.6, 2, -1))
    grow(rint, math.radians(-55), 2.6, 0.45, 3, -1, 6)       # 중엽
    grow(rint, math.radians(-12), 3.2, 0.48, 3, -1, 6)       # 아래엽
    # 왼쪽: 주기관지 길고 눕힘 → 위엽, 아래엽
    lmain = car + 5.0 * np.array([math.sin(math.radians(48)), -math.cos(math.radians(48))])
    segs.append((car, lmain, 0.62, 1, 1))
    grow(lmain, math.radians(140), 2.6, 0.48, 2, 1, 6)
    grow(lmain, math.radians(22), 3.4, 0.48, 2, 1, 6)
    return segs
TREE = build_tree()
LEAVES = [s for s in TREE if s[3] >= 6]

def tree_xf(p, e):
    """폐가 커질 때 나무도 같이 늘어남(아래쪽이 더)."""
    A, _ = expand(e)
    x, y = p
    yb = 7.5; k = (APEX_Y - (yb - DESC * e)) / (APEX_Y - yb)
    return np.array([x * A, APEX_Y - (APEX_Y - y) * k if y < APEX_Y else y])

def airways(e, clip, zc=-0.35):
    ms = []
    # 기관: 목에서 갈림까지(연골 고리 무늬), 들숨 때 갈림이 살짝 내려감
    cy = tree_xf(CARINA[:2], e)[1]
    rings = lambda Pw: np.where(((Pw[:, 1] * 1.85) % 1.0) < 0.38, -1, 0)
    ms.append(tube(1.05, 0.82, 34.5 - cy, 16, 'trach', y0=cy, clip=clip, cap='airc', oid=50, pattern=rings).xf(T(0, 0, zc - 0.6)))
    for (p0, p1, r, g, side) in TREE:
        a = tree_xf(p0, e); b = tree_xf(p1, e)
        ms.append(rod((a[0], a[1], zc), (b[0], b[1], zc), max(r, 0.11), 'trach', n=8 if r > 0.3 else 6, clip=clip, cap='airc', oid=51 + min(g, 6)))
    return ms

# ---------- 무대 ----------
def backdrop():
    def wallp(Pw):
        gx = np.abs(((Pw[:, 0] / 16) + 0.5) % 1 - 0.5) < 0.02
        gy = np.abs(((Pw[:, 1] / 13) + 0.5) % 1 - 0.5) < 0.02
        return np.where(gx | gy, -2, 0)
    ms = [box(260, 200, 2, 'wall', pattern=wallp, outline=False, oid=901).xf(T(0, 20, -42))]
    ms.append(box(260, 2, 120, 'floor', pattern=floor_tiles, outline=False, oid=900).xf(T(0, -42, 10)))
    for i, x in enumerate((-56, -20, 20, 56)):
        ms.append(box(26, 34, 0.5, 'win', emit=True, pattern=lambda Pw: city(Pw / 10.0), oid=910 + i, outline=False).xf(T(x, 30, -40.8)))
        for ddx in (-13.5, 13.5):
            ms.append(box(1.2, 36, 1.6, 'trim', oid=930 + i).xf(T(x + ddx, 30, -40.5)))
        ms.append(box(28, 1.4, 2.4, 'trim', oid=950 + i).xf(T(x, 12.4, -40.3)))
    # 해부 모형 받침대
    ms.append(cyl(1.4, 26, 10, 'stand', y0=-42, oid=960).xf(T(0, 0, -1)))
    ms.append(cyl(9.0, 1.6, 20, 'stand', y0=-42, oid=961).xf(T(0, 0, -1)))
    ms.append(shadow(0, -1, 14, 9, floor_y=-41))
    return ms

_ST = {}
def cached(key, fn):
    if key not in _ST:
        if len(_ST) > 300: _ST.clear()
        _ST[key] = fn()
    return _ST[key]

CLIPZ = [((0, 0, 1), 0.0)]
CLIPX = [((-1, 0, 0), 6.0)]     # 오른쪽 폐 가운데(x=-6)에서 세로로 자름
def torso(e, mode):
    e = round(float(e), 3)
    clip = CLIPZ if mode == 'z' else CLIPX
    def build():
        ms = [body_shell(e, clip)] + ribcage(e, clip) + diaphragm(e, clip) + organs(e, clip, mode)
        ms += [lung_mesh(-1, e, clip, 60), lung_mesh(1, e, clip, 61)]
        if mode == 'z': ms += airways(e, clip)
        return ms
    return list(cached(('bk',), backdrop)) + list(cached(('sp', mode), lambda: spine(clip))) + cached(('t', mode, e), build)

# =====================================================================
# 카메라
# =====================================================================
def oshot(target, yaw, elev, half, dist=300.0):
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    fov = 2 * math.degrees(math.atan(half / dist))
    return (tuple(np.asarray(target, float) + d * dist), tuple(target), fov)

def lift_shot(sh, px, H=480):
    if not px: return sh
    e = np.asarray(sh[0], float); tg = np.asarray(sh[1], float); fv = sh[2]
    d = e - tg; dist = np.linalg.norm(d); f = -d / dist
    r = np.cross(f, (0.0, 1.0, 0.0)); r /= np.linalg.norm(r); up = np.cross(r, f)
    ortho = dist * math.tan(math.radians(fv) / 2); ppu = round((H / 2) / ortho * 2) / 2
    w = px / ppu
    return (tuple(e - up * w), tuple(tg - up * w), fv)

def half_for(ppu): return 240.0 / ppu
SHOT = {
    'iso':    oshot((0.0, 11.0, 0.0), 45, 30, half_for(7.0)),
    'front':  oshot((0.0, 12.5, 0.0), 0, 0, half_for(6.5)),
    'side':   oshot((0.0, 12.0, 0.0), -90, 0, half_for(7.0)),
    'twist':  oshot((0.0, 14.0, 0.0), 0, 0, half_for(7.5)),
    'boyle':  oshot((-1.5, 13.0, 0.0), 0, 0, half_for(6.5)),
    'airway': oshot((-5.5, 15.0, 0.0), 0, 0, half_for(11.0)),
    'exh':    oshot((0.0, 11.0, 0.0), -45, 14.4775, half_for(6.5)),
}
# 쇼츠 배치: 자막(원본 y 0~150)·아래 가림(440~) 피해 가슴을 원본 y 약 165~400 안에
SHOT_LIFT = {'iso': -46, 'front': -42, 'side': -40, 'twist': -38, 'boyle': -42, 'airway': -40, 'exh': -44}
SHOT = {k: lift_shot(v, SHOT_LIFT.get(k, 0)) for k, v in SHOT.items()}

def drift(sh, t, ax=0.35, ay=0.25):
    e, tg, fv = sh
    o = np.array([ax * math.sin(t * 0.8), ay * math.sin(t * 0.61 + 1.0), 0.0])
    return (tuple(np.asarray(e) + o), tuple(np.asarray(tg) + o), fv)
def camof(sh): return Cam(sh[0], sh[1], fov=sh[2])
def blend(a, b, k): return cam_blend(a, b, k)
def rend(ms, cam, mats=None): return render([m for m in ms if m is not None], cam, mats or M, bg=BG)
def P2(cam, p):
    s, _ = cam.proj(np.asarray(p, float)); return float(s[0]), float(s[1])

# =====================================================================
# 2D 도구(도트 글꼴 Galmuri11)
# =====================================================================
FONTD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts')
_GF = {}
def _glyph(s, bold=True):
    key = (s, bold)
    if key not in _GF:
        f = ImageFont.truetype(os.path.join(FONTD, 'Galmuri11-Bold.ttf' if bold else 'Galmuri11.ttf'), 11)
        im = Image.new('L', (len(s) * 12 + 8, 16), 0); d = ImageDraw.Draw(im); d.fontmode = '1'; d.text((1, 1), s, font=f, fill=255)
        a = np.asarray(im) > 127; ys, xs = np.nonzero(a)
        if len(xs): ys = ys - ys.min(); xs = xs - xs.min()
        _GF[key] = (ys, xs)
    return _GF[key]

def ptext(img, s, x, y, col, box=True, center=False, border=None, bold=True):
    ys, xs = _glyph(s, bold)
    if len(xs) == 0: return 0
    w = xs.max() + 1; h = ys.max() + 1
    x = int(round(x - (w / 2 if center else 0))); y = int(round(y))
    H, W = img.shape[:2]
    x = int(min(max(x, 5), W - w - 5)); y = int(min(max(y, 4), H - h - 4))
    col = np.asarray(col, float)
    if box:
        bc = col * 0.65 if border is None else np.asarray(border, float)
        img[y - 4:y + h + 4, x - 4:x + w + 4] = INK
        img[y - 3:y + h + 3, x - 3:x + w + 3] = bc
        img[y - 2:y + h + 2, x - 2:x + w + 2] = hx('181425')
    else:
        for (oy, ox) in ((1, 0), (0, 1), (1, 1), (-1, 0), (0, -1), (-1, -1), (1, -1), (-1, 1)):
            Y = ys + y + oy; X = xs + x + ox; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W); img[Y[ok], X[ok]] = INK
    Y = ys + y; X = xs + x; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W)
    img[Y[ok], X[ok]] = col
    return w

def bigword(img, s, x, y, col, sc=2):
    ys, xs = _glyph(s, True)
    if len(xs) == 0: return
    w = (xs.max() + 1) * sc; x = int(round(x - w / 2)); y = int(round(y))
    H, W = img.shape[:2]
    for oy, ox, c_ in [(dy, dx_, INK) for dy in (-2, 0, 2, 3) for dx_ in (-2, 0, 2)] + [(0, 0, None)]:
        for a in range(sc):
            for b in range(sc):
                Y = ys * sc + y + oy + a; X = xs * sc + x + ox + b
                ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W)
                img[Y[ok], X[ok]] = INK if c_ is not None else col

def callout(img, s, tx, ty, px, py, col):
    n = int(max(abs(px - tx), abs(py - ty))) + 1
    for o, c_ in (((1, 1), INK), ((0, 0), np.asarray(col, float))):
        for i in range(n + 1):
            k = i / max(n, 1); x = int(round(tx + (px - tx) * k)) + o[0]; y = int(round(ty + (py - ty) * k)) + o[1]
            if 0 <= x < img.shape[1] and 0 <= y < img.shape[0]: img[y, x] = c_
    if 2 <= py < img.shape[0] - 3 and 2 <= px < img.shape[1] - 3:
        img[int(py) - 2:int(py) + 3, int(px) - 2:int(px) + 3] = INK
        img[int(py) - 1:int(py) + 2, int(px) - 1:int(px) + 2] = col
    ptext(img, s, tx, ty - 6, col, box=True, center=True)

def star(img, x, y, k, col=None, r0=2, r1=10):
    col = hx('fee761') if col is None else col
    H, W = img.shape[:2]
    if not (-20 < x < W + 20 and -20 < y < H + 20): return
    r = r0 + (r1 - r0) * k
    for j, a in enumerate(np.linspace(0, 2 * math.pi, 8, endpoint=False)):
        rr = r if j % 2 == 0 else r * 0.6
        line2(img, x + 2 * math.cos(a) + 1, y + 2 * math.sin(a) + 1, x + rr * math.cos(a) + 1, y + rr * math.sin(a) + 1, INK)
        line2(img, x + 2 * math.cos(a), y + 2 * math.sin(a), x + rr * math.cos(a), y + rr * math.sin(a), col if k < 0.8 else hx('feae34'))
    if k < 0.5 and 1 <= x < W - 2 and 1 <= y < H - 2:
        img[int(y) - 1:int(y) + 2, int(x) - 1:int(x) + 2] = WHT

def arrow_t(img, x0, y0, x1, y1, col, head=5):
    for (o, c_) in ((1, INK), (0, col)):
        for w in (0, 1):
            line2(img, x0 + o, y0 + o + w, x1 + o, y1 + o + w, c_)
        a = math.atan2(y1 - y0, x1 - x0)
        for s in (-1, 1):
            for w in (0, 1):
                line2(img, x1 + o, y1 + o + w, x1 - head * math.cos(a + s * 0.65) + o, y1 - head * math.sin(a + s * 0.65) + o + w, c_)

BIG = {'0': ['111', '101', '101', '101', '111'], '1': ['010', '110', '010', '010', '111'], '2': ['111', '001', '111', '100', '111'],
       '3': ['111', '001', '111', '001', '111'], '4': ['101', '101', '111', '001', '001'], '5': ['111', '100', '111', '001', '111'],
       '6': ['111', '100', '111', '101', '111'], '7': ['111', '001', '010', '010', '010'], '8': ['111', '101', '111', '101', '111'],
       '9': ['111', '101', '111', '001', '111'], ',': ['000', '000', '000', '010', '100'], '.': ['000', '000', '000', '000', '010']}
def bigdigits(img, s, x, y, col, sc=3):
    cx_ = x
    for ch in s:
        g = BIG.get(ch)
        if g is None: cx_ += 2 * sc; continue
        for pass_, c_ in ((1, INK), (0, col)):
            for j, row in enumerate(g):
                for i, b in enumerate(row):
                    if b == '1':
                        if pass_: img[y + j * sc - 1:y + (j + 1) * sc + 1, cx_ + i * sc - 1:cx_ + (i + 1) * sc + 1] = c_
                        else: img[y + j * sc:y + (j + 1) * sc, cx_ + i * sc:cx_ + (i + 1) * sc] = c_
        cx_ += 4 * sc if ch not in ',.' else 3 * sc
    return cx_ - x

def flash_oids(fr, oids, k, col=None):
    if k <= 0: return
    col = hx('fee761') if col is None else col
    m = np.isin(fr.oid, oids)
    e = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
    if k > 0.35:
        g = e | np.roll(e, 1, 0) | np.roll(e, 1, 1)
        fr.col[g & m] = col
    else:
        fr.col[e] = col

LCAP = np.array([247.0, 119.0, 123.0])
def lung_texture(fr):
    """폐 단면: 가장자리 어둡게(입체감) + 성긴 허파꽈리 점무늬(월드 좌표 고정)."""
    m = np.isin(fr.oid, [60, 61]) & np.all(np.abs(fr.col - LCAP) < 0.5, axis=-1)
    if not m.any(): return
    inner = m & np.roll(m, 2, 0) & np.roll(m, -2, 0) & np.roll(m, 2, 1) & np.roll(m, -2, 1)
    fr.col[m & ~inner] = hx('b55088')
    P = fr.P; x, y = P[..., 0] + P[..., 2], P[..., 1]
    S = 0.8
    q = (np.floor(x * S) * 7 + np.floor(y * S) * 13) % 5
    fx = (x * S + 0.5 * (np.floor(y * S) % 2)) % 1.0; fy = (y * S) % 1.0
    dot = (np.abs(fx - 0.3 - 0.08 * q) < 0.09) & (np.abs(fy - 0.5) < 0.09)
    fr.col[inner & dot] = hx('e8b796')
    fr.col[inner & ~dot] = hx('f6757a')

def bg_dots(fr, t):
    H, W = fr.col.shape[:2]; yy, xx = np.mgrid[0:H, 0:W]; o = int(t * 10)
    m = (fr.oid == 0) & (((xx + o) % 14) == 0) & (((yy + o // 2) % 14) == 0)
    fr.col[m] = hx('262b44')

def finish(fr, t):
    lung_texture(fr); bg_dots(fr, t); return fr

# =====================================================================
# 숨 상태(e: 0 = 다 내쉰 상태, 1 = 다 들이쉰 상태)
# =====================================================================
def ease(k): k = min(1.0, max(0.0, k)); return k * k * (3 - 2 * k)
def eo(f, p=2.2): f = min(1.0, max(0.0, f)); return 1 - (1 - f) ** p
def e_real(ph):
    """실제 쉴 때: 들숨 약 1.5초, 날숨 약 2.5초(숨 1번 4초)."""
    if ph < 0.375: return ease(ph / 0.375)
    return 1 - ease((ph - 0.375) / 0.625)
def e_screen(ph):
    if ph < 0.45: return ease(ph / 0.45)
    if ph < 0.5: return 1.0
    return 1 - ease((ph - 0.5) / 0.5)
def accent(cx, tau=0.09): return math.exp(-cx.beat_since / tau)
def bidx(cx): return int(cx.u / cx.beat + 1e-6)

# ---------- 공기 알갱이: 기관 위 → 잎(허파꽈리) 길 ----------
def _paths():
    par = {}
    for i, s in enumerate(TREE):
        for j, s2 in enumerate(TREE):
            if j != i and np.allclose(s2[1], s[0]) and s2[3] < s[3]: par[i] = j
    out = []
    for i, s in enumerate(TREE):
        if s[3] < 5: continue
        chainp = [s[1], s[0]]; k = i
        while k in par: k = par[k]; chainp.append(TREE[k][0])
        chainp.append(np.array(CARINA[:2])); chainp.append(np.array([0.0, 34.0]))
        out.append(np.array(chainp[::-1]))
    return out
PATHS = _paths()

def along(path, s):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    return np.array([np.interp(s * d[-1], d, path[:, 0]), np.interp(s * d[-1], d, path[:, 1])])

def air_dots(img, cam, e, t, n=70, out=False, depth_fr=None, zc=0.0):
    if not PATHS: return
    for i in range(n):
        p = PATHS[i % len(PATHS)]
        off = (i * 0.618) % 1.0
        s = min(1.0, max(0.0, e * 1.25 - off * 0.35))
        if s <= 0.01: continue
        q = tree_xf(along(p, s), e)
        sx, sy = P2(cam, (q[0] + 0.25 * math.sin(i * 3.1 + t * 7), q[1], zc))
        x, y = int(round(sx)), int(round(sy))
        if 1 <= x < img.shape[1] - 3 and 1 <= y < img.shape[0] - 3:
            col = hx('86c8f0') if not out else hx('c0cbdc')
            img[y + 1:y + 3, x + 1:x + 3] = INK
            img[y:y + 2, x:x + 2] = col if (i % 3) else WHT

def arrows_ring(img, cam, side, e, k, inward=True, col=None, n=6):
    """폐 둘레 화살표: 들숨 = 바깥으로 끌림, 날숨 = 안으로 오므라듦."""
    col = hx('fee761') if col is None else col
    for j in range(n):
        u = math.pi * (0.25 + 1.5 * j / (n - 1)) if side > 0 else math.pi * (0.75 - 1.5 * j / (n - 1))
        y = 4 + 20 * (j / (n - 1))
        x, z = lung_outline(y, 0.0 if side > 0 else math.pi, side, e)
        x0, y0 = P2(cam, (x + side * 0.8, y, 0))
        x1, y1 = P2(cam, (x - side * 2.2, y, 0))
        L = 0.4 + 0.6 * k
        if inward: arrow_t(img, x0, y0, x0 + (x1 - x0) * L, y0 + (y1 - y0) * L, col, 4)
        else: arrow_t(img, x1, y1, x1 + (x0 - x1) * L, y1 + (y0 - y1) * L, col, 4)

# =====================================================================
# 구간별 그림
# =====================================================================
def cam_iso(t): return camof(drift(SHOT['iso'], t, 0.4, 0.25))
def smooth_cam(sa, sb, k, W=270, H=480):
    """샷 sa → sb (eye, target, fov) 사이를 부드럽게(ease-in-out).
    끝점은 도트 각도(45° 계단)·0.5칸 배율로 맞춘 카메라 그대로, 그 사이는 각도·배율·위치를 연속으로 보간한
    정사영 카메라(스냅 없음)라 각도가 한 프레임에 툭 바뀌거나 배율이 계단처럼 튀지 않음."""
    k = ease(k)
    ca = Cam(sa[0], sa[1], fov=sa[2], W=W, H=H)
    if k <= 0: return ca
    cb = Cam(sb[0], sb[1], fov=sb[2], W=W, H=H)
    if k >= 1: return cb
    if not ca.ortho or not cb.ortho: return cam_blend(sa, sb, k)
    da = ca.eye - ca.target; db = cb.eye - cb.target
    ra = float(np.linalg.norm(da)); rb = float(np.linalg.norm(db))
    ya, ea = math.atan2(da[0], da[2]), math.asin(max(-1.0, min(1.0, da[1] / ra)))
    yb, eb = math.atan2(db[0], db[2]), math.asin(max(-1.0, min(1.0, db[1] / rb)))
    y = ya + ((yb - ya + math.pi) % (2 * math.pi) - math.pi) * k; el = ea + (eb - ea) * k
    d = np.array([math.sin(y) * math.cos(el), math.sin(el), math.cos(y) * math.cos(el)])
    o = ca.ortho * (cb.ortho / ca.ortho) ** k
    tg = ca.target * (1 - k) + cb.target * k; r = ra + (rb - ra) * k
    c = Cam(tg + d * r, tg, ortho=o, W=W, H=H)
    c.off = ca.off * (1 - k) + cb.off * k
    return c

def glide_cam(sa, sb, u, b, nb=2):
    """구간 시작 박부터 nb박(기본 2박 = 1.7초) 동안 sa → sb로 부드럽게(ease-in-out) 이동, 그 뒤 sb."""
    return smooth_cam(sa, sb, u / (nb * b)) if u < nb * b else camof(sb)

def draw_torso(cx, cam, e, mode='z', decor=True, air=True):
    fr = finish(rend(torso(e, mode), cam), cx.t)
    if air and mode == 'z':
        air_dots(fr.col, cam, e, cx.t, n=60)
    return fr

def mouth_puff(img, cam, cx, e_dir):
    """박마다 목(기관 위)에서 숨 알갱이가 '훅'."""
    x, y = P2(cam, (0.0, 33.5, 0.0))
    k = min(1.0, cx.beat_since / 0.3)
    if k < 1: star(img, x, y + 4, k, col=hx('86c8f0') if e_dir > 0 else hx('c0cbdc'), r1=11)

def draw_real(cx):
    ph = cx.ph; e = e_real(ph)
    cam = cam_iso(cx.t)
    fr = draw_torso(cx, cam, e)
    img = fr.col
    # 들숨이면 횡격막 아래 화살표, 날숨이면 위 화살표
    dx_, dy_ = P2(cam, (-5.5, float(dome_y(-5.5, 0.0, e)), 0.0))
    if ph < 0.375: arrow_t(img, dx_, dy_ + 4, dx_, dy_ + 18, hx('fee761'))
    else: arrow_t(img, dx_, dy_ + 18, dx_, dy_ + 6, hx('c0cbdc'))
    mouth_puff(img, cam, cx, 1 if ph < 0.375 else -1)
    if cx.beat_since < 0.25: star(img, dx_, dy_, cx.beat_since / 0.25, r1=9)
    cx.tag_xy = None
    return img

def draw_parts(cx):
    u = cx.u; b = cx.beat; bi = min(3, bidx(cx))
    e = 0.43 * (1 - ease(u / b)) if u < b else 0.0
    cam = glide_cam(SHOT['iso'], drift(SHOT['front'], cx.t, 0.2, 0.15), u, b)
    fr = draw_torso(cx, cam, e, air=False)
    k = max(0.0, 1 - cx.beat_since / 0.3)
    groups = [[30, 31, 32], [60, 61], [50, 51, 52], [20, 21]]
    flash_oids(fr, groups[bi], k)
    img = fr.col
    if u >= 0.7 * b:
        L = [('갈비뼈', (-14.4, 13.5, 0), 44, 188), ('폐', (-8.0, 16.0, 0), 214, 172),
             ('기관', (0.0, 27.0, 0), 214, 214), ('횡격막', (-6.0, float(dome_y(-6, 0, 0)) - 0.2, 0), 52, 372)]
        for j in range(bi + 1):
            s, pw, tx, ty = L[j]
            px, py = P2(cam, pw); callout(img, s, tx, ty, px, py, WHT if j < bi else hx('fee761'))
        s, pw, tx, ty = L[bi]
        px, py = P2(cam, pw)
        if cx.beat_since < 0.3: star(img, px, py, cx.beat_since / 0.3, r1=10)
    cx.tag_xy = (8, 384)
    return img

def draw_inhale(cx):
    ph = cx.ph; e = e_screen(ph); bi = bidx(cx)
    cam = camof(drift(SHOT['side'], cx.t, 0.0, 0.2))
    fr = finish(rend(torso(e, 'x'), cam), cx.t)
    k = max(0.0, 1 - cx.beat_since / 0.3)
    if bi < 4: flash_oids(fr, [20, 21], k)
    else: flash_oids(fr, [30, 31, 32], k)
    img = fr.col
    # 돔 꼭대기 위치 표시(들숨 전 점선 vs 지금)
    z0 = -0.5
    xa, ya = P2(cam, (-6.0, float(dome_y(-6.0, z0, 0.0)), z0))
    xb, yb = P2(cam, (-6.0, float(dome_y(-6.0, z0, e)), z0))
    for xx in range(int(xa) - 34, int(xa) + 34, 3):
        if 0 <= xx < img.shape[1]: img[int(ya), xx] = hx('c0cbdc')
    inhaling = ph < 0.5
    if bi < 4:
        if inhaling: arrow_t(img, xb, yb - 22, xb, yb - 6, hx('fee761'))
        else: arrow_t(img, xb, yb - 4, xb, yb - 18, hx('c0cbdc'))
        if cx.beat_since < 0.3: star(img, xb, yb, cx.beat_since / 0.3, r1=12)
        ptext(img, '들숨 전', xa + 44, ya - 5, hx('c0cbdc'), box=False, center=True, bold=False)
    else:
        # 앞쪽 갈비뼈·복장뼈가 위·앞으로(펌프 손잡이)
        A, B = expand(e)
        fx, fy = P2(cam, (-2.0, 19.0 + 0.85 * e, thor_b(18) * B + 0.8))
        if inhaling: arrow_t(img, fx - 6, fy + 10, fx + 8, fy - 6, hx('fee761'))
        else: arrow_t(img, fx + 8, fy - 6, fx - 2, fy + 4, hx('c0cbdc'))
        if cx.beat_since < 0.3: star(img, fx + 8, fy - 6, cx.beat_since / 0.3, r1=11)
        bx_, by_ = P2(cam, (-6.0, 20.0, -thor_b(20) - 0.4))
        ptext(img, '등뼈 쪽 고정', bx_ + 6, by_ - 30, hx('c0cbdc'), box=False, center=True, bold=False)
    # 앞·뒤 표시
    ptext(img, '앞', 240, 392, hx('8b9bb4'), box=False, center=True, bold=False)
    ptext(img, '등', 30, 392, hx('8b9bb4'), box=False, center=True, bold=False)
    cx.tag_xy = (8, 160)
    return img

def lung_edge(fr, col, thick=1):
    """가슴막(흉막) 선: 폐 + 그 안 기관지를 한 덩어리로 보고 바깥 둘레만."""
    m = np.isin(fr.oid, [60, 61, 52, 53, 54, 55, 56, 57])
    e = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
    e &= np.isin(fr.oid, [60, 61]) | ~np.isin(np.roll(fr.oid, 1, 1), [50, 51])
    if thick > 1: e = e | (np.roll(e, 1, 0) & m) | (np.roll(e, 1, 1) & m)
    fr.col[e] = col

def draw_twist(cx):
    ph = cx.ph; e = e_screen(ph); bi = min(3, bidx(cx))
    cam = camof(drift(SHOT['twist'], cx.t, 0.15, 0.1))
    fr = finish(rend(torso(e, 'z'), cam), cx.t)
    k = max(0.0, 1 - cx.beat_since / 0.3)
    # 폐는 회색으로 빼고(근육 없음), 진짜 일꾼(횡격막·갈비뼈)은 번쩍
    m = np.isin(fr.oid, [60, 61])
    g = fr.col[m].mean(1, keepdims=True)
    fr.col[m] = np.clip(g * np.array([0.78, 0.8, 0.95]) + 18, 0, 255)
    flash_oids(fr, [20, 21, 30, 32], max(k, 0.2), col=hx('fee761') if bi % 2 == 0 else hx('f77622'))
    lung_edge(fr, hx('2ce8f5'), 2 if k > 0.3 else 1)
    img = fr.col
    for side in (-1, 1):
        px, py = P2(cam, (side * 9.0, 17.0, 0))
        if bi <= 1:
            w = ptext(img, '혼자선 못 커짐', px, py - 6, hx('ffffff'), box=True, center=True, border=hx('e43b44'))
            if bi == 0 and cx.beat_since < 0.3: star(img, px, py - 14, cx.beat_since / 0.3, col=hx('e43b44'), r1=12)
        else:
            arrows_ring(img, cam, side, e, k, inward=False, col=hx('2ce8f5'), n=4)
    if bi >= 2:
        jx, jy = P2(cam, (-13.6, 9.0, 0))
        callout(img, '가슴벽', 60, 190, jx, jy, hx('fee761'))
        if cx.beat_since < 0.3: star(img, jx, jy, cx.beat_since / 0.3, r1=10)
    cx.tag_xy = (8, 384)
    return img

def draw_boyle(cx):
    ph = cx.ph; e = e_screen(ph); bi = min(3, bidx(cx))
    u = cx.u; b = cx.beat
    cam = glide_cam(SHOT['twist'], drift(SHOT['boyle'], cx.t, 0.2, 0.15), u, b)
    fr = finish(rend(torso(e, 'z'), cam), cx.t)
    img = fr.col
    # 기류 방향: e의 변화
    de = e_screen(min(0.999, ph + 0.02)) - e
    inflow = de > 0.0005 or ph < 0.45
    air_dots(img, cam, e, cx.t, n=80, out=not inflow)
    # 압력 막대: 바깥(고정) vs 폐 속(들숨 ↓, 날숨 ↑)
    X, Y, Hh = 194, 196, 74
    img[Y - 22:Y + Hh + 26, X - 8:X + 74] = INK
    img[Y - 21:Y + Hh + 25, X - 7:X + 73] = hx('3a4466')
    img[Y - 19:Y + Hh + 23, X - 5:X + 71] = hx('181425')
    ptext(img, '압력', X + 33, Y - 17, WHT, box=False, center=True)
    slope = (e_screen(min(0.999, ph + 0.03)) - e_screen(max(0.0, ph - 0.03))) / 0.06
    dp = -max(-1.0, min(1.0, slope * 0.45))
    base = int(Hh * 0.62)
    hin = int(base + dp * 18)
    for (xx, hh, col, lab) in ((X + 4, base, hx('8b9bb4'), '바깥'), (X + 38, hin, hx('2ce8f5') if dp < 0 else hx('f77622'), '폐 속')):
        img[Y + Hh - hh:Y + Hh, xx:xx + 20] = col
        img[Y + Hh - hh:Y + Hh - hh + 2, xx:xx + 20] = np.minimum(255, col * 1.3 + 30)
        ptext(img, lab, xx + 10, Y + Hh + 5, WHT if lab == '바깥' else col, box=False, center=True, bold=False)
    img[Y + Hh - base, X:X + 66] = hx('fee761')
    if cx.beat_since < 0.3: star(img, X + 48, Y + Hh - hin, cx.beat_since / 0.3, r1=9)
    # 큰 기호: 부피 ↑ 압력 ↓
    ptext(img, '부피 ↑' if inflow else '부피 ↓', 52, 178, hx('fee761') if inflow else hx('c0cbdc'), box=True, center=True)
    # 목에서 공기 화살표
    tx_, ty_ = P2(cam, (0, 33.0, 0))
    if inflow: arrow_t(img, tx_, ty_ - 14, tx_, ty_ + 4, hx('86c8f0'))
    else: arrow_t(img, tx_, ty_ + 4, tx_, ty_ - 14, hx('c0cbdc'))
    mouth_puff(img, cam, cx, 1 if inflow else -1)
    cx.tag_xy = (8, 384)
    return img

# ---------- 허파꽈리 확대(포도송이 + 모세혈관) ----------
ALV = None
def alv_layout():
    rng = np.random.default_rng(7); pts = []
    for i in range(26):
        a = rng.uniform(0, 2 * math.pi); h = rng.uniform(-0.9, 0.9)
        r = 1.0 + 0.25 * rng.random()
        pts.append((r * math.sqrt(1 - h * h) * math.cos(a), r * h + 0.3, r * math.sqrt(1 - h * h) * math.sin(a)))
    return np.array(pts)
def alv_inset(e, size):
    key = ('alv', round(e, 2), size)
    if key not in _ST:
        global ALV
        if ALV is None: ALV = alv_layout()
        sh = oshot((0.0, 0.0, 0.0), 0, 14.4775, 2.4)
        cam = Cam(sh[0], sh[1], fov=sh[2], W=size, H=size)
        ms = [rod((0, -2.6, 0), (0, -0.2, 0), 0.32, 'trach', n=10, oid=70)]
        s = 0.42 * (1 + 0.16 * e)
        for i, p in enumerate(ALV):
            ms.append(sphere(1.0, 12, 'alv', oid=71 + (i % 5)).xf(chain(T(*(np.array(p) * (1 + 0.1 * e))), Sc(s))))
        fr = render(ms, cam, M, bg=hx('181425'))
        # 모세혈관 그물(빨강·파랑)
        rng = np.random.default_rng(3)
        for j in range(40):
            p0 = ALV[rng.integers(len(ALV))] * (1 + 0.1 * e); p1 = ALV[rng.integers(len(ALV))] * (1 + 0.1 * e)
            if np.linalg.norm(p0 - p1) > 1.0: continue
            mid = (p0 + p1) / 2 * 1.18
            col = hx('e43b44') if j % 2 else hx('2f6db8')
            line3(fr, p0 * 1.16, mid, col); line3(fr, mid, p1 * 1.16, col)
        _ST[key] = fr.col
    return _ST[key]

def magnifier2(img, inset, cx_, cy_, r, src):
    H, W = img.shape[:2]; h, w = inset.shape[:2]
    m = disc_mask(H, W, cx_, cy_, r); ys, xs = np.nonzero(m)
    img[ys, xs] = inset[np.clip(ys - cy_ + h // 2, 0, h - 1), np.clip(xs - cx_ + w // 2, 0, w - 1)]
    sx, sy = src
    a = math.atan2(sy - cy_, sx - cx_)
    for s in (-1, 1):
        line2(img, cx_ + r * math.cos(a + s * 1.2), cy_ + r * math.sin(a + s * 1.2), sx, sy, WHT, dash=2)
    circle2(img, sx, sy, 3, YEL, 1)
    circle2(img, cx_, cy_, r + 2, INK, 2); circle2(img, cx_, cy_, r, YEL, 3)

def draw_airway(cx):
    ph = cx.ph; e = e_screen(ph); u = cx.u; b = cx.beat; bi = min(7, bidx(cx))
    cam = glide_cam(SHOT['boyle'], drift(SHOT['airway'], cx.t, 0.1, 0.08), u, b)
    fr = finish(rend(torso(e, 'z'), cam), cx.t)
    # 박마다 한 세대씩 불이 켜짐(1~6세대), 그 뒤엔 잎
    gen_on = min(6, bi + 1)
    k = max(0.0, 1 - cx.beat_since / 0.35)
    if bi < 6: flash_oids(fr, [51 + min(gen_on, 6)] if bi > 0 else [50, 52], max(k, 0.25))
    img = fr.col
    inflow = ph < 0.5
    air_dots(img, cam, e, cx.t, n=90, out=not inflow)
    # 세대 수 표시
    if bi < 4:
        ptext(img, f'{gen_on}번째 갈림', 206, 178, hx('fee761'), box=True, center=True)
        leaf = [s for s in TREE if s[3] == min(gen_on, 6) and s[4] < 0]
        if leaf:
            q = tree_xf(leaf[(bi * 3) % len(leaf)][1], e); px, py = P2(cam, (q[0], q[1], 0))
            if cx.beat_since < 0.3: star(img, px, py, cx.beat_since / 0.3, r1=10)
    else:
        lf = [s for s in TREE if s[3] == 6 and s[4] < 0]
        q = tree_xf(lf[len(lf) // 3][1], e); px, py = P2(cam, (q[0], q[1], 0))
        ins = alv_inset(round(e * 20) / 20, 94)
        magnifier2(img, ins, 202, 262, 44, (px, py))
        ptext(img, '허파꽈리', 202, 312, WHT, box=False, center=True)
        if bi >= 6:
            w = bigdigits(img, '70', 172, 330, hx('fee761'), 4)
            ptext(img, 'm²', 172 + w + 4, 338, WHT, box=False)
        else:
            ptext(img, '4.8억 개', 202, 336, hx('fee761'), box=True, center=True)
        if cx.beat_since < 0.3: star(img, 202, 262 - 30, cx.beat_since / 0.3, r1=11)
    cx.tag_xy = (8, 384)
    return img

def draw_exhale(cx):
    ph = cx.ph; u = cx.u; b = cx.beat; bi = min(3, bidx(cx))
    e = ease(ph / 0.25) if ph < 0.25 else 1 - ease((ph - 0.25) / 0.75)
    cam = glide_cam(SHOT['airway'], drift(SHOT['exh'], cx.t, 0.3, 0.2), u, b)
    fr = finish(rend(torso(e, 'z'), cam), cx.t)
    k = max(0.0, 1 - cx.beat_since / 0.3)
    if bi >= 1: lung_edge(fr, hx('63c74d'), 2 if k > 0.3 else 1)
    img = fr.col
    if bi >= 1:
        for side in (-1, 1): arrows_ring(img, cam, side, e, k, inward=True, col=hx('63c74d'), n=4)
        air_dots(img, cam, e, cx.t, n=60, out=True)
        dx_, dy_ = P2(cam, (-5.5, float(dome_y(-5.5, 0.0, e)), 0.0))
        arrow_t(img, dx_, dy_ + 16, dx_, dy_ + 4, hx('c0cbdc'))
        ptext(img, '근육 OFF', 210, 178, hx('63c74d'), box=True, center=True)
        if cx.beat_since < 0.3: star(img, dx_, dy_, cx.beat_since / 0.3, r1=10)
    else:
        mouth_puff(img, cam, cx, 1)
    cx.tag_xy = (8, 384)
    return img

def draw_end(cx):
    """마지막 마디: 처음 장면으로 돌아가 천천히 들숨(끝 1박은 첫 장면 되감기로 이어짐)."""
    u = cx.u; b = cx.beat
    e = e_real((min(u, 3 * b) / (3 * b)) * (b / (REAL_PERIOD)))
    cam = glide_cam(SHOT['exh'], drift(SHOT['iso'], cx.t, 0.4, 0.25), u, b)
    fr = draw_torso(cx, cam, e)
    img = fr.col
    if cx.beat_since < 0.25:
        x, y = P2(cam, (0.0, 33.5, 0.0)); star(img, x, y + 4, cx.beat_since / 0.25, col=hx('86c8f0'), r1=8)
    cx.tag_xy = None
    return img

DRAW = {'real': draw_real, 'parts': draw_parts, 'inhale': draw_inhale, 'twist': draw_twist, 'boyle': draw_boyle,
        'airway': draw_airway, 'exhale': draw_exhale, 'end': draw_end}

def draw3(cx):
    return DRAW[cx.seg['id']](cx)
