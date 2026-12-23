"""귀(듣기) 편(2세대, 3D 도트). 오른쪽 귀를 앞에서 본 관상면 절개도. 단위 1 = 1mm. 소리는 화면 왼쪽(바깥)에서 들어온다.
실제 치수(성인 근사):
  귀길(외이도) 길이 약 25mm, 지름 약 7mm (Wikipedia Ear canal)
  고막 지름 약 9mm, 원뿔처럼 안쪽으로 약 2mm 들어감(배꼽 = umbo), 귀길 바닥과 약 55° 기울어짐
  망치뼈 약 8mm, 모루뼈 약 7mm, 망치뼈 팔이 모루뼈보다 약 1.3배 김 (Wikipedia Middle ear)
  등자뼈 높이 3.28±0.21mm, 발판 2.81 x 1.27mm, 발판 넓이 3.03mm² (Sim et al. 2013 JARO, PMC3660917)
  고막 넓이 ≈ 등자뼈 발판의 약 20배 (Wikipedia Middle ear) → 같은 힘이 좁은 곳에 모여 압력 ↑
  달팽이관 약 30mm, 2.75바퀴 (Wikipedia Cochlea), 기저막 폭 바닥 0.08~0.16mm → 꼭대기 0.42~0.65mm (Wikipedia Basilar membrane)
  자리-소리 높이: Greenwood(1990) f = 165.4·(10^(2.1·x) − 0.88), x = 꼭대기부터 비율 → x=0: 약 20Hz, x=1: 약 20.7kHz
  사람이 듣는 범위 약 20Hz~20kHz (HyperPhysics)
움직임 크기는 수백만 배 크게 그렸다(실제 고막 떨림은 나노미터 수준).
비트: beats/f-ear 96bpm 11마디(박 0.625초, 마디 2.5초). CYCLE_BEATS=4(한 사이클 = 한 마디)."""
import numpy as np, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import *
from PIL import Image, ImageDraw, ImageFont

ENGINE3 = True
SCENE_Y = 120
REAL_PERIOD = 2.5          # 실제 속도 구간: 노크 4번(박마다 한 번) = 한 마디, 소리가 고막~달팽이관까지 가는 건 1ms도 안 걸림
CYCLE_BEATS = 4
NEXT_TEXT = '다음 원리: 엘리베이터는 왜 무겁지 않을까?'
LOOP_MODE = 'cycle'        # 첫 구간은 박마다 같은 노크가 반복되는 한 마디 → 끝 박이 같은 위상으로 이어짐
BEAT = 60 / 96.0; BAR = 4 * BEAT

TC = {'air': (30, 120, 200), 'drum': (90, 100, 140), 'bone': (176, 120, 70), 'coch': (40, 140, 160), 'p': (200, 70, 60),
      'hi': (200, 70, 60), 'lo': (40, 90, 190), 'hair': (180, 60, 120), 'nerve': (170, 130, 30), 'ok': (50, 150, 70)}
SEGMENTS = [
    dict(id='real', bars=1, label='실제 속도', sub='노크 소리 · 고막까지 0.07ms',
         caps=[(0, '소리는 어떻게', '귀에 들릴까?', 'Your eardrum shakes 20 to 20,000 times/s')]),
    dict(id='parts', bars=1, label='귀 단면', sub='오른쪽 귀 앞에서 자른 모습 · 실제 비율(mm)',
         caps=[(0, '귀길 끝에 고막', '그 뒤에 뼈 3개', 'Canal, eardrum, three tiny bones'),
               (2, '맨 안쪽은', '물이 찬 달팽이관', 'Then the fluid-filled cochlea')],
         tags=[(0, 1, '귀길 25mm|EAR CANAL', TC['air']), (1, 2, '고막|EARDRUM', TC['drum']),
               (2, 3, '귓속뼈 3개|OSSICLES', TC['bone']), (3, 4, '달팽이관|COCHLEA', TC['coch'])]),
    dict(id='bones', bars=2, label='1/100 속도', sub='160Hz 소리 · 움직임은 크게 그림',
         caps=[(0, '망치뼈가 고막에', '붙어 흔들린다', 'The hammer rides the eardrum'),
               (2, '모루뼈를 지나', '등자뼈로 전달', 'Anvil passes it to the stirrup'),
               (4, '등자뼈 높이', '약 3.3mm', 'Stirrup: about 3.3 mm tall'),
               (6, '몸에서 가장', '작은 뼈!', 'The smallest bone in your body')],
         tags=[(0, 1, '망치뼈|MALLEUS', TC['bone']), (1, 2, '모루뼈|INCUS', TC['bone']), (2, 4, '등자뼈|STAPES', TC['bone']),
               (4, 8, '가장 작은 뼈|SMALLEST BONE', TC['p'])]),
    dict(id='twist', bars=1, label='반전', sub='공기 → 물: 소리 대부분이 튕겨 나감',
         caps=[(0, '반전! 물에 바로', '닿으면 99.9% 튕김', 'Air to water: ~99.9% bounces off'),
               (2, '고막 넓이는', '발판의 약 20배', 'Eardrum is ~20x the footplate')],
         tags=[(0, 2, '튕겨 나감|REFLECTED', TC['p']), (2, 4, '넓이 20배|AREA 20x', TC['ok'])]),
    dict(id='coch', bars=1, label='1/100 속도', sub='등자뼈 피스톤 · 달팽이관 속 액체',
         caps=[(0, '등자뼈가 창을', '밀면 물이 출렁', 'The stirrup pumps the fluid'),
               (2, '둥근 창이 부풀어', '압력을 빼 준다', 'The round window bulges out')],
         tags=[(0, 2, '타원창|OVAL WINDOW', TC['coch']), (2, 4, '둥근창|ROUND WINDOW', TC['coch'])]),
    dict(id='uncoil', bars=2, slow=2, label='달팽이관 펴기', sub='2.75바퀴를 쭉 · 위 = 관 세로 단면',
         caps=[(0, '달팽이관을 펴면', '약 3cm 관', 'Uncoiled: about 3 cm long'),
               (2, '입구는 높은 소리', '20,000Hz', 'High pitch peaks near the base'),
               (4, '안쪽으로 갈수록', '낮은 소리', 'Lower pitches peak farther in'),
               (6, '끝은 20Hz', '음마다 자리가 있다', 'Apex: 20 Hz. Every pitch has a place')],
         tags=[(2, 4, '높은 음|HIGH PITCH', TC['hi']), (4, 7, '낮은 음|LOW PITCH', TC['lo']),
               (7, 8, '소리 지도|PITCH MAP', TC['coch'])]),
    dict(id='hair', bars=1, label='털세포 확대', sub='기저막 위 코르티 기관',
         caps=[(0, '막이 출렁이면', '털세포의 털이 휜다', 'Hair bundles bend with the membrane'),
               (2, '휠 때마다', '전기 신호 → 뇌', 'Each bend fires the nerve')],
         tags=[(0, 2, '털세포|HAIR CELLS', TC['hair']), (2, 4, '청신경|AUDITORY NERVE', TC['nerve'])]),
    dict(id='range', bars=1, label='들리는 범위', sub='사람 약 20Hz ~ 20,000Hz',
         caps=[(0, '사람이 듣는 범위', '20~20,000Hz', 'Humans hear ~20 Hz to 20 kHz'),
               (2, '공기 → 뼈 → 물', '→ 전기 신호!', 'Air, bone, water, electricity')],
         tags=[(0, 1, '공기|AIR', TC['air']), (1, 2, '뼈|BONE', TC['bone']), (2, 3, '물|FLUID', TC['coch']), (3, 4, '전기|NERVE', TC['nerve'])]),
    dict(id='end', bars=1, label='원리 #35', sub='몸 속 · 비트 머신'),
]
# 소리 성격: 노크 = 딸깍(click), 뼈 = 작은 탁(click) + 160Hz 웅(buzz), 물 = 쉭(hiss), 펴기 = 휙(whoosh),
#           소리 지도 = 높은 틱 → 낮은 쿵으로 내려감, 신경 = 짧은 틱 연타
SFX = {
    'real': [(0.0, 'click', 0.9), (0.0, 'tick', 0.6), (0.25, 'click', 0.7), (0.5, 'click', 0.9), (0.5, 'tick', 0.6), (0.75, 'click', 0.7)],
    'parts': [(0.0, 'tick', 0.7), (0.25, 'tick', 0.7), (0.5, 'tick', 0.7), (0.75, 'tick', 0.7)],
    'bones': [(0.0, 'buzz', 0.55), (0.0, 'click', 0.6), (0.25, 'click', 0.5), (0.5, 'buzz', 0.45), (0.5, 'click', 0.6), (0.75, 'click', 0.5)],
    'twist': [(0.0, 'hit', 0.8), (0.0, 'hiss', 0.5), (0.25, 'whoosh', 0.6), (0.5, 'click', 0.7), (0.75, 'clunk', 0.6)],
    'coch': [(0.0, 'clunk', 0.5), (0.0, 'hiss', 0.6), (0.25, 'tick', 0.5), (0.5, 'hiss', 0.6), (0.75, 'tick', 0.5)],
    'uncoil': [(0.0, 'whoosh', 0.7), (0.125, 'whoosh', 0.4), (0.25, 'tick', 0.9), (0.375, 'tick', 0.6), (0.5, 'click', 0.7),
               (0.625, 'click', 0.55), (0.75, 'buzz', 0.6), (0.875, 'clunk', 0.6)],
    'hair': [(k / 8, 'tick', 0.7 if k % 2 == 0 else 0.4) for k in range(8)] + [(0.0, 'click', 0.5), (0.5, 'click', 0.5)],
    'range': [(0.0, 'whoosh', 0.7), (0.25, 'click', 0.8), (0.5, 'hiss', 0.6), (0.75, 'buzz', 0.5)],
    'end': [(0.0, 'tick', 0.4), (0.25, 'click', 0.6), (0.5, 'click', 0.6), (0.75, 'click', 0.5)],
}

# =====================================================================
# 재료(Endesga 32 팔레트 색). 단면(cap)은 ramp[3] 색
# =====================================================================
M = dict(MATS)
M.update({
    'bone':  ramp('3e2731', '733e39', 'c28569', 'e8b796', 'ead4aa', 'ffffff'),
    'bonec': ramp('733e39', 'c28569', 'e4a672', 'ead4aa', 'ead4aa', 'ffffff'),
    'skin':  ramp('3e2731', '733e39', 'b86f50', 'c28569', 'e8b796', 'ead4aa'),
    'skinc': ramp('3e2731', '733e39', 'b86f50', 'e8b796', 'e8b796', 'ead4aa'),
    'cart':  ramp('3e2731', '733e39', 'b86f50', 'c28569', 'e8b796', 'ead4aa'),
    'cartc': ramp('3e2731', '68386c', 'b55088', 'f6757a', 'e8b796', 'ead4aa'),
    'lin':   ramp('181425', '3e2731', '733e39', 'b86f50', 'c28569', 'e8b796'),
    'linc':  ramp('181425', '3e2731', '733e39', 'be4a2f', 'c28569', 'e8b796'),
    'muc':   ramp('181425', '262b44', '3e2731', '68386c', '733e39', 'b55088'),
    'cav':   ramp('181425', '181425', '262b44', '3a4466', '5a6988', '8b9bb4'),
    'drum':  ramp('3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ead4aa', 'ffffff'),
    'drumc': ramp('3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'c0cbdc', 'ffffff'),
    'oss':   ramp('3e2731', '733e39', 'c28569', 'e8b796', 'ead4aa', 'ffffff'),
    'stap':  ramp('3e2731', '733e39', 'c28569', 'e8b796', 'fee761', 'ffffff'),
    'coch':  ramp('193c3e', '124e89', '2f6db8', '0099db', '86c8f0', 'ffffff'),
    'cochc': ramp('193c3e', '124e89', '2f6db8', '124e89', '86c8f0', 'ffffff'),
    'vest':  ramp('193c3e', '265c42', '3e8948', '63c74d', 'a8f0a0', 'ffffff'),
    'nerve': ramp('3e2731', '733e39', 'a8780e', 'feae34', 'fee761', 'fff4b0'),
    'stand': ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),
    'tube':  ramp('193c3e', '124e89', '2f6db8', '0099db', '86c8f0', 'ffffff'),
    'tubec': ramp('3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'c0cbdc', 'ffffff'),
})
M['_shiny'] = set(MATS['_shiny']) | {'oss', 'stap', 'drum', 'coch', 'tube'}

# =====================================================================
# 치수(mm). x = 안쪽(머리 가운데 쪽 +), y = 위, z = 화면 앞(z>0을 잘라냄)
# =====================================================================
CLIPZ = [((0, 0, 1), 0.0)]
C_DR = np.array([-0.3, 0.0, 0.0])                  # 고막 가운데
A_DR = np.array([0.57, -0.82, 0.0])                # 고막 면 안 '아래·안쪽' 방향(바닥과 약 55°)
B_DR = np.array([0.0, 0.0, 1.0])
N_DR = np.array([0.82, 0.57, 0.0])                 # 고막 면 법선(안쪽)
R_DR = 4.5                                         # 고막 반지름(지름 9mm)
UMBO = C_DR + A_DR * 0.6 + N_DR * 1.8             # 고막 배꼽(망치뼈 끝)
PIV = np.array([0.2, 6.9, 0.0])                    # 망치·모루가 함께 도는 축(앞뒤 방향 = z)
S0, S1, SY = 3.4, 6.7, 1.9                         # 등자뼈 머리 끝 x, 발판 안쪽 면 x, 높이 y → 높이 3.3mm
OVAL = np.array([6.6, SY, 0.0]); ROUND = np.array([6.55, -2.7, 0.0])
TH_MAX = 0.06                                      # 화면 최대 회전(rad, 크게 그림)

def drum_depth(rho): return 1.8 * (1 - rho / R_DR) ** 1.2

# ---------------------------------------------------------------------
# 메시 도구
# ---------------------------------------------------------------------
def orient(V, F):
    V = np.asarray(V, float); F = np.asarray(F, int)
    A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    vol = np.einsum('ij,ij->i', A, np.cross(B, C)).sum()
    return F[:, ::-1].copy() if vol < 0 else F

def grid_faces(nv, nu, off=0, wrapu=True, wrapv=False):
    F = []
    for i in range(nv if wrapv else nv - 1):
        i2 = (i + 1) % nv
        for j in range(nu if wrapu else nu - 1):
            j2 = (j + 1) % nu
            a, b, c_, d = off + i * nu + j, off + i * nu + j2, off + i2 * nu + j2, off + i2 * nu + j
            F += [(a, b, c_), (a, c_, d)]
    return F

def sweep(P, R, mat, n=10, loop=False, **kw):
    """경로 P(m,3)를 따라 반지름 R(m) 관. 평행 이동 틀(뒤틀림 없음). loop=True면 고리(도넛)."""
    P = np.asarray(P, float); m = len(P); R = np.broadcast_to(np.asarray(R, float), (m,))
    Tn = np.gradient(P, axis=0)
    if loop: Tn = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    Tn /= np.linalg.norm(Tn, axis=1, keepdims=True) + 1e-12
    ref = np.array([0.0, 1.0, 0.0]) if abs(Tn[0] @ [0, 1, 0]) < 0.9 else np.array([1.0, 0, 0])
    u = np.cross(Tn[0], ref); u /= np.linalg.norm(u)
    rings = []
    for i in range(m):
        if i:
            u = u - (u @ Tn[i]) * Tn[i]; u /= np.linalg.norm(u) + 1e-12
        v = np.cross(Tn[i], u)
        rings.append([P[i] + R[i] * (math.cos(a) * u + math.sin(a) * v) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)])
    V = list(np.array(rings).reshape(-1, 3)); F = grid_faces(m, n, wrapv=loop)
    if not loop:
        ci = len(V); V.append(P[0]); F += [(ci, (j + 1) % n, j) for j in range(n)]
        ci = len(V); V.append(P[-1]); o = (m - 1) * n; F += [(ci, o + j, o + (j + 1) % n) for j in range(n)]
    V = np.array(V); return Mesh(V, orient(V, np.array(F)), mat, **kw)

def ellipsoid(c, r, mat, n=16, **kw):
    return sphere(1.0, n, mat, **kw).xf(chain(T(*c), Sc(*r)))

def slab_poly(poly, z0, z1, mat, **kw):
    """xy 다각형을 z0..z1로 밀어냄(단면판)."""
    m = extrude(poly, z1 - z0, mat, **kw)
    return m.xf(T(0, 0, (z0 + z1) / 2))

def arcpts(c, r, a0, a1, n):
    return [(c[0] + r * math.cos(a), c[1] + r * math.sin(a)) for a in np.linspace(a0, a1, n)]

# ---------------------------------------------------------------------
# 단면판: 뼈(측두골), 연조직, 귓바퀴, 뒷벽
# ---------------------------------------------------------------------
DR_TOP = C_DR - A_DR * R_DR; DR_BOT = C_DR + A_DR * R_DR
CAVITY = [tuple(DR_TOP[:2]), (-3.1, 7.2), (-1.8, 9.8), (1.8, 10.6), (5.2, 9.8), (6.9, 7.4), (6.6, 2.75),
          (6.6, 1.05), (4.7, -0.3), (5.3, -1.9), (6.2, -2.2), (6.3, -3.2), (5.0, -4.6), (3.6, -6.6), tuple(DR_BOT[:2])]
def section(z0=-7.0):
    zf = 7.0
    up = [(-16, 3.5), tuple(DR_TOP[:2]), (-3.1, 7.2), (-1.8, 9.8), (1.8, 10.6), (5.2, 9.8), (6.9, 7.4), (7.6, 7.4), (7.6, 10.5),
          (19, 10.5), (19, 17), (-16, 17)]
    wall = [(6.9, 7.4), (6.6, 2.75), (7.6, 2.75), (7.6, 7.4)]
    lo = [(-16, -3.5), (-16, -21), (19, -21), (19, -10.5), (7.6, -10.5), (7.6, -2.0), (6.9, -2.0), (6.6, 1.05), (7.6, 1.05), (7.6, 1.05),
          (6.6, 1.05), (4.7, -0.3), (5.3, -1.9), (6.2, -2.2), (6.3, -3.2), (5.0, -4.6), (3.6, -6.6), tuple(DR_BOT[:2])]
    lo = [(-16, -3.5), tuple(DR_BOT[:2]), (3.6, -6.6), (5.0, -4.6), (6.3, -3.2), (6.9, -3.3), (7.6, -3.3), (7.6, -10.5),
          (19, -10.5), (19, -21), (-16, -21)]
    prom = [(6.6, 1.05), (7.6, 1.05), (7.6, -2.0), (6.2, -2.2), (5.3, -1.9), (4.7, -0.3)]
    ms = [slab_poly(p, z0, zf, 'bone', clip=CLIPZ, cap='bonec', oid=10) for p in (up, wall, lo, prom)]
    # 연조직(귀길 바깥 1/3 = 연골, 피부)
    su = [(-24.3, 3.8), (-16, 3.5), (-16, 17), (-22.5, 17), (-24.6, 10.5)]
    sl = [(-24.3, -3.8), (-24.6, -10.5), (-23, -21), (-16, -21), (-16, -3.5)]
    ms += [slab_poly(p, z0, zf, 'skin', clip=CLIPZ, cap='skinc', oid=20) for p in (su, sl)]
    # 귓바퀴(관상면으로 자른 귀 조개·귓불)
    pu = [(-24.3, 3.8), (-24.6, 10.5), (-27.5, 13.5), (-31.5, 16.2), (-34.2, 15.6), (-34.0, 13.6), (-31.0, 11.8), (-28.0, 8.6), (-26.2, 5.4)]
    pl = [(-24.3, -3.8), (-26.4, -5.6), (-29.4, -9.6), (-31.2, -14.6), (-30.0, -18.6), (-27.6, -18.0), (-26.4, -14.0), (-24.6, -10.5)]
    ms += [slab_poly(p, -6.0, 6.0, 'cart', clip=CLIPZ, cap='cartc', oid=21) for p in (pu, pl)]
    # 뒷벽: 가운데귀(점막)·속귀 자리(어두운 뼈 굴)
    ms.append(slab_poly(CAVITY, -7.5, -5.5, 'muc', oid=12, outline=False))
    ms.append(box(11.6, 21.2, 2.0, 'cav', oid=13, outline=False).xf(T(13.3, 0.0, -6.5)))
    return ms

def canal():
    """귀길 안쪽 피부 관(반 자름). 고막 면에서 끊음."""
    d = float(N_DR @ C_DR)
    m = tube(3.85, 3.5, 25.0, 28, 'lin', y0=-25.0, clip=CLIPZ + [((N_DR[0], N_DR[1], 0.0), d)], cap='linc', oid=22)
    return m.xf(chain(T(DR_BOT[0] * 0.0 + 0.6, 0, 0), Rz(-math.pi / 2)))

# ---------------------------------------------------------------------
# 고막 (얇은 원뿔판, 반 자름)
# ---------------------------------------------------------------------
def drum_mesh(disp):
    rs = np.linspace(0.08, R_DR, 9); ph = np.linspace(0, 2 * math.pi, 28, endpoint=False)
    top, bot = [], []
    for r in rs:
        dd = drum_depth(r) + disp * (1 - (r / R_DR) ** 2)
        rt = []; rb = []
        for a in ph:
            p = C_DR + A_DR * r * math.cos(a) + B_DR * r * math.sin(a) + N_DR * dd
            rt.append(p); rb.append(p + N_DR * 0.22)
        top.append(rt); bot.append(rb)
    Pt, Pb = np.array(top), np.array(bot); nr, nu = Pt.shape[:2]
    V = np.vstack([Pt.reshape(-1, 3), Pb.reshape(-1, 3)]); n = nr * nu
    F = grid_faces(nr, nu) + grid_faces(nr, nu, off=n)
    for j in range(nu):
        j2 = (j + 1) % nu
        for r in (0, nr - 1):
            a, b = r * nu + j, r * nu + j2
            F += [(a, b, n + b), (a, n + b, n + a)]
    return Mesh(V, orient(V, np.array(F)), 'drum', clip=CLIPZ, cap='drumc', oid=30)

# ---------------------------------------------------------------------
# 귓속뼈(쉬는 자리에서 만든 뒤 회전·이동)
# ---------------------------------------------------------------------
def malleus():
    top_m = C_DR - A_DR * 3.6 + N_DR * (drum_depth(3.6) + 0.3)
    um = UMBO + N_DR * 0.3
    hand = [top_m + (um - top_m) * k for k in np.linspace(0, 1, 7)]
    ms = [sweep(hand, np.linspace(0.42, 0.3, 7), 'oss', n=8, oid=40)]
    neck = [np.array([-1.95, 3.9, 0.0]), np.array([-1.8, 5.0, 0.0]), np.array([-1.2, 6.2, 0.0]), np.array([-0.7, 6.8, 0.0])]
    ms.append(sweep(neck, [0.5, 0.42, 0.5, 0.7], 'oss', n=8, oid=40))
    ms.append(ellipsoid((-0.65, 7.25, 0.0), (1.15, 1.35, 1.1), 'oss', oid=40))
    ms.append(ellipsoid((-2.25, 3.95, 0.0), (0.38, 0.38, 0.38), 'oss', n=10, oid=40))      # 옆돌기(고막 위쪽에 붙음)
    ms.append(sweep([np.array([-1.3, 5.8, 0.0]), np.array([-1.0, 5.6, 2.2])], [0.22, 0.12], 'oss', n=6, oid=40))  # 앞돌기
    return ms

def incus():
    ms = [ellipsoid((0.85, 6.95, -0.25), (0.95, 1.35, 1.05), 'oss', oid=41)]
    ms.append(sweep([np.array([0.85, 7.3, -0.6]), np.array([0.7, 7.5, -2.0]), np.array([0.6, 7.4, -3.1])], [0.55, 0.42, 0.22], 'oss', n=8, oid=41))
    lp = [np.array([1.2, 6.0, -0.1]), np.array([1.75, 4.6, 0.0]), np.array([2.25, 3.2, 0.0]), np.array([2.55, 2.35, 0.0]), np.array([2.95, 1.95, 0.0])]
    ms.append(sweep(lp, [0.5, 0.38, 0.33, 0.3, 0.26], 'oss', n=8, oid=41))
    ms.append(ellipsoid((3.12, 1.92, 0.0), (0.22, 0.28, 0.28), 'oss', n=10, oid=41))       # 렌즈돌기
    return ms

def stapes():
    ms = [ellipsoid((S0 + 0.32, SY, 0.0), (0.32, 0.36, 0.36), 'stap', n=10, oid=42)]
    for s in (-1, 1):
        pts = []
        for k in np.linspace(0, 1, 9):
            x = S0 + 0.62 + (S1 - 0.3 - S0 - 0.62) * k
            z = s * (0.18 + 1.05 * math.sin(math.pi / 2 * k) ** 0.8)
            pts.append(np.array([x, SY + 0.05 * math.sin(math.pi * k), z]))
        ms.append(sweep(pts, np.linspace(0.16, 0.13, 9), 'stap', n=6, oid=42))
    ms.append(sweep([np.array([S0 + 0.5, SY, 0.0]), np.array([S0 + 0.75, SY, 0.0])], 0.2, 'stap', n=6, oid=42))
    fp = cyl(1.0, 0.3, 18, 'stap', y0=-0.15, oid=42).xf(chain(T(S1 - 0.15, SY, 0.0), Rz(-math.pi / 2), Sc(0.64, 1.0, 1.4)))
    ms.append(fp)
    return ms

def rotz_about(p, a):
    return chain(T(*p), Rz(a), T(*(-np.asarray(p))))
def chain_state(th):
    """th: 회전(+ = 고막 배꼽이 안쪽으로). 반환 (망치, 모루, 등자, 등자 이동량)."""
    R = rotz_about(PIV, th)
    tip = np.array([3.12, 1.92, 0.0]); tip2 = (R @ np.r_[tip, 1])[:3]
    dx = tip2[0] - tip[0]
    return R, dx

# ---------------------------------------------------------------------
# 속귀: 달팽이관(나선 관), 안뜰, 반고리관 3개, 청신경
# ---------------------------------------------------------------------
NT = 2.75
def spiral_local(s):
    """s: 0(바닥) ~ 1(꼭대기). 지역 좌표(나선 면 = xy, 높이 = z)."""
    th = 2 * math.pi * NT * s
    r = 0.7 + 2.45 * (1 - s) ** 1.15
    h = 4.0 * s ** 1.1
    return np.array([r * math.cos(th), r * math.sin(th), h]), 1.05 - 0.5 * s
_SP = None
def spiral_table(n=160):
    global _SP
    if _SP is None:
        S = np.linspace(0, 1, n); P = np.array([spiral_local(s)[0] for s in S]); R = np.array([spiral_local(s)[1] for s in S])
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        _SP = (S, P, R, L)
    return _SP
COCH_LEN = None
CO_C = np.array([12.4, -3.4, -1.4])
def coch_frame():
    w = np.array([-0.30, 0.18, 1.0]); w /= np.linalg.norm(w)
    u = np.cross([0, 1, 0], w); u /= np.linalg.norm(u); v = np.cross(w, u)
    rot = math.radians(150)    # 바닥 시작점이 위·왼쪽(타원창 쪽)
    u2 = math.cos(rot) * u + math.sin(rot) * v; v2 = np.cross(w, u2)
    return u2, v2, w
def coch_world(Pl):
    u, v, w = coch_frame(); Pl = np.asarray(Pl, float)
    return CO_C + Pl[..., 0:1] * u + Pl[..., 1:2] * v + Pl[..., 2:3] * w

def cochlea_mesh(glow=False):
    S, P, R, L = spiral_table()
    Pw = coch_world(P)
    lead = [coch_world(P[0]) + np.array([-1.8, 1.9, 1.2]) * k for k in (1.0, 0.5)]   # 안뜰로 이어지는 입구
    path = np.vstack([np.array(lead), Pw]); rr = np.r_[[0.95, 1.0], R]
    return sweep(path, rr, 'coch', n=10, oid=50)

def labyrinth():
    ms = [ellipsoid((9.0, 1.8, -1.2), (1.6, 1.9, 1.4), 'vest', oid=51)]
    # 반고리관 3개(지름 약 6.5mm, 서로 직각)
    def ring(c, a, b, r=2.9, rad=0.38):
        P = [np.asarray(c) + r * (math.cos(t) * np.asarray(a) + math.sin(t) * np.asarray(b)) for t in np.linspace(0, 2 * math.pi, 30, endpoint=False)]
        return sweep(P, rad, 'vest', n=6, loop=True, oid=52)
    ms.append(ring((10.4, 6.1, -1.4), (1, 0, 0), (0, 1, 0)))                       # 위(앞) 반고리관
    ms.append(ring((11.2, 4.4, -1.6), (0.8, 0, 0.6), (-0.6, 0, 0.8), 2.6))        # 가쪽(수평)
    ms.append(ring((12.6, 5.2, -3.4), (0, 1, 0), (0.6, 0, 0.8), 2.7))             # 뒤
    # 청신경: 달팽이관 가운데와 안뜰에서 안쪽(뇌)으로
    c0 = coch_world(np.array([0.0, 0.0, 1.2]))
    nv = [c0, c0 + np.array([2.5, 1.2, -0.6]), np.array([16.6, 0.4, -1.6]), np.array([19.5, 0.8, -1.6])]
    ms.append(sweep(nv, [0.8, 1.0, 1.15, 1.2], 'nerve', n=10, oid=53))
    ms.append(sweep([np.array([10.2, 2.6, -1.2]), np.array([13.5, 1.6, -1.6]), np.array([16.6, 0.9, -1.6])], [0.45, 0.55, 0.6], 'nerve', n=8, oid=53))
    return ms

def backdrop():
    def wallp(Pw):
        gx = np.abs(((Pw[:, 0] / 16) + 0.5) % 1 - 0.5) < 0.02
        gy = np.abs(((Pw[:, 1] / 13) + 0.5) % 1 - 0.5) < 0.02
        return np.where(gx | gy, -2, 0)
    ms = [box(320, 220, 2, 'wall', pattern=wallp, outline=False, oid=901).xf(T(0, 20, -52))]
    ms.append(box(320, 2, 150, 'floor', pattern=floor_tiles, outline=False, oid=900).xf(T(0, -44, 8)))
    for i, x in enumerate((-70, -30, 10, 50)):
        ms.append(box(26, 34, 0.5, 'win', emit=True, pattern=lambda Pw: city(Pw / 10.0), oid=910 + i, outline=False).xf(T(x, 34, -50.8)))
        for ddx in (-13.5, 13.5):
            ms.append(box(1.2, 36, 1.6, 'trim', oid=930 + i).xf(T(x + ddx, 34, -50.5)))
        ms.append(box(28, 1.4, 2.4, 'trim', oid=950 + i).xf(T(x, 16.4, -50.3)))
    ms.append(cyl(1.4, 23.0, 10, 'stand', y0=-44, oid=960).xf(T(0.0, 0, -3.0)))
    ms.append(cyl(9.0, 1.6, 20, 'stand', y0=-44, oid=961).xf(T(0.0, 0, -3.0)))
    ms.append(shadow(0.0, -3.0, 14, 9, floor_y=-43))
    return ms

_ST = {}
def cached(key, fn):
    if key not in _ST:
        if len(_ST) > 260: _ST.clear()
        _ST[key] = fn()
    return _ST[key]

def static_ear():
    return section() + [canal()] + labyrinth() + [cochlea_mesh()]

def ear_meshes(th, bd=True, oss=True):
    th = round(float(th) / TH_MAX * 30) / 30 * TH_MAX
    def dyn():
        R, dx = chain_state(th)
        ms = [drum_mesh(6.37 * th)]
        if oss:
            ms += [m.xf(R) for m in cached(('mal',), malleus)] + [m.xf(R) for m in cached(('inc',), incus)]
            ms += [m.xf(T(dx, 0, 0)) for m in cached(('stp',), stapes)]
        return ms
    ms = list(cached(('st',), static_ear)) + cached(('dyn', th, oss), dyn)
    if bd: ms = list(cached(('bk',), backdrop)) + ms
    return ms

# =====================================================================
# 카메라
# =====================================================================
def oshot(target, yaw, elev, ppu, dist=400.0, H=480):
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    half = (H / 2) / ppu
    fov = 2 * math.degrees(math.atan(half / dist))
    return (tuple(np.asarray(target, float) + d * dist), tuple(target), fov)
def place(sh, wp, sx, sy, W=270, H=480):
    """세계 점 wp가 화면 (sx, sy)에 오도록 카메라를 평행 이동."""
    cam = Cam(sh[0], sh[1], fov=sh[2], W=W, H=H)
    s, _ = cam.proj(np.asarray(wp, float)); ppu = (H / 2) / cam.ortho
    r = cam.R[0]; u = cam.R[1]
    off = r * (s[0] - sx) / ppu - u * (s[1] - sy) / ppu
    return (tuple(np.asarray(cam.eye) + off), tuple(np.asarray(sh[1]) + off), sh[2])
SHOT = {
    'iso':   place(oshot((0, 0, 0), 0, 14.4775, 5.0), (12.0, -2.0, 0.0), 222, 282),
    'front': place(oshot((0, 0, 0), 0, 0, 5.5), (12.0, -2.0, 0.0), 220, 286),
    'bones': place(oshot((0, 0, 0), 0, 14.4775, 18.0), (2.0, 4.2, 0.0), 128, 270),
    'bones2': place(oshot((0, 0, 0), 0, 14.4775, 22.0), (4.8, 2.6, 0.0), 118, 262),
    'twist': place(oshot((0, 0, 0), 0, 0, 9.0), (2.0, 2.0, 0.0), 135, 212),
    'coch':  place(oshot((0, 0, 0), 0, 0, 9.5), (8.6, 0.6, 0.0), 126, 270),
    'range': place(oshot((0, 0, 0), 0, 0, 5.5), (12.0, -2.0, 0.0), 220, 300),
}
def drift(sh, t, ax=0.35, ay=0.25):
    """한 마디 주기(반복 이음새 없음)."""
    w = 2 * math.pi * t / BAR
    e, tg, fv = sh
    o = np.array([ax * math.sin(w), ay * math.sin(2 * w), 0.0])
    return (tuple(np.asarray(e) + o), tuple(np.asarray(tg) + o), fv)
def camof(sh, W=270, H=480): return Cam(sh[0], sh[1], fov=sh[2], W=W, H=H)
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

def arcs(img, x, y, r, col, span=0.75, sy=1.0, right=True, thick=1):
    """소리 물결 한 줄(원호). right=True면 오른쪽으로 볼록."""
    A = np.linspace(-span, span, 22); sgn = 1 if right else -1
    pts = [(x + sgn * r * math.cos(a), y + r * math.sin(a) * sy) for a in A]
    for i in range(len(pts) - 1):
        line2(img, pts[i][0] + 1, pts[i][1] + 1, pts[i + 1][0] + 1, pts[i + 1][1] + 1, INK)
        for t_ in range(thick):
            line2(img, pts[i][0] - t_, pts[i][1], pts[i + 1][0] - t_, pts[i + 1][1], col)

BIG = {'0': ['111', '101', '101', '101', '111'], '1': ['010', '110', '010', '010', '111'], '2': ['111', '001', '111', '100', '111'],
       '3': ['111', '001', '111', '001', '111'], '4': ['101', '101', '111', '001', '001'], '5': ['111', '100', '111', '001', '111'],
       '6': ['111', '100', '111', '101', '111'], '7': ['111', '001', '010', '010', '010'], '8': ['111', '101', '111', '101', '111'],
       '9': ['111', '101', '111', '001', '111'], '.': ['000', '000', '000', '000', '010'], '%': ['101', '001', '010', '100', '101'],
       'x': ['000', '101', '010', '101', '000'], ',': ['000', '000', '000', '010', '100'], '~': ['000', '010', '101', '000', '000']}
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
        cx_ += 4 * sc if ch not in '.,' else 3 * sc
    return cx_ - x
def bigw(s, sc): return sum((3 if ch in '.,' else 4) * sc if ch in BIG else 2 * sc for ch in s)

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

def tint_oids(fr, oids, col, k):
    """물체 전체를 색으로 살짝 물들임(빛남)."""
    if k <= 0: return
    m = np.isin(fr.oid, oids)
    fr.col[m] = fr.col[m] * (1 - 0.55 * k) + np.asarray(col, float) * 0.55 * k

def bg_dots(fr, t):
    H, W = fr.col.shape[:2]; yy, xx = np.mgrid[0:H, 0:W]; o = int((t % BAR) / BAR * 14)
    m = (fr.oid == 0) & (((xx + o) % 14) == 0) & (((yy + o // 2) % 14) == 0)
    fr.col[m] = hx('262b44')

BONEC = hx('ead4aa')
def bone_texture(fr):
    """뼈 단면: 꼭지돌기 공기방(작은 구멍)과 해면뼈 점. 월드 좌표 고정."""
    m = (fr.oid == 10) & np.all(np.abs(fr.col - BONEC) < 0.5, axis=-1)
    if not m.any(): return
    P = fr.P; gx = np.floor(P[..., 0] / 1.3); gy = np.floor(P[..., 1] / 1.3)
    h = (np.sin(gx * 12.9898 + gy * 78.233) * 43758.5453) % 1.0
    fx = (P[..., 0] / 1.3) % 1.0; fy = (P[..., 1] / 1.3) % 1.0
    cell = (h > 0.72) & (np.abs(fx - 0.5) < 0.3) & (np.abs(fy - 0.5) < 0.26) & (P[..., 1] > 5.5) & (P[..., 0] < 4)
    fr.col[m & cell] = hx('c28569')
    dots = (h > 0.5) & (np.abs(fx - 0.3) < 0.1) & (np.abs(fy - 0.6) < 0.1)
    fr.col[m & dots & ~cell] = hx('e4a672')

def cortex_rim(fr):
    """뼈 단면 가장자리(겉질뼈) 2칸을 조금 진하게: 굴·관 둘레가 또렷하게."""
    m = (fr.oid == 10) & np.all(np.abs(fr.col - BONEC) < 0.5, axis=-1)
    if not m.any(): return
    inner = m.copy()
    for _ in range(2):
        inner = inner & np.roll(inner, 1, 0) & np.roll(inner, -1, 0) & np.roll(inner, 1, 1) & np.roll(inner, -1, 1)
    rim = m & ~inner & ~(fr.oid == 0)
    fr.col[rim] = hx('e4a672')

def finish(fr, t):
    cortex_rim(fr); bone_texture(fr); bg_dots(fr, t); return fr

def oss_inset(cx, th, size=84):
    """확대경 안: 귓속뼈(고막~등자뼈)를 크게."""
    sh = place(oshot((0, 0, 0), 0, 14.4775, 9.0, H=size), (2.0, 3.4, 0.0), size // 2, size // 2, W=size, H=size)
    cam = Cam(sh[0], sh[1], fov=sh[2], W=size, H=size)
    fr = finish(render(ear_meshes(th, bd=False), cam, M, bg=BG), cx.t)
    return fr

# =====================================================================
# 시간 도구
# =====================================================================
def ease(k): k = min(1.0, max(0.0, k)); return k * k * (3 - 2 * k)
def eo(f, p=2.2): f = min(1.0, max(0.0, f)); return 1 - (1 - f) ** p
def bidx(cx): return int(cx.u / cx.beat + 1e-6)
def bph(cx): return (cx.u % cx.beat) / cx.beat
def acc_k(cx, tau=0.3): return max(0.0, 1 - cx.beat_since / tau)
def knock(bp): return math.exp(-bp / 0.07)                       # 노크: 박 순간 눌렸다 바로 돌아옴
def vib(bp): return math.sin(2 * math.pi * bp)                   # 160Hz 한 번 떨림 = 1박(1/100 속도)

# =====================================================================
# 공통 장면
# =====================================================================
def canal_waves(img, cam, k, n=3, col=None, x0=-27.0, x1=-1.5, phase=0.0):
    """귀길 안 소리 물결(빽빽한 원호), phase 0~1이 한 칸."""
    col = hx('86c8f0') if col is None else col
    sx0, sy0 = P2(cam, (x0, 0.0, 0.0)); sx1, _ = P2(cam, (x1, 0.0, 0.0))
    ry = abs(P2(cam, (x0, 3.2, 0.0))[1] - sy0)
    gap = (sx1 - sx0) / n
    for j in range(n + 1):
        x = sx0 + gap * ((j + phase) % (n + 1))
        if x > sx1: continue
        arcs(img, x - ry, sy0, ry, col, span=0.95, thick=2 if k > 0.5 else 1)

def nerve_spark(img, cam, k, col=None, n=4):
    """청신경을 따라 안쪽으로 가는 신호 알갱이. k: 0~1 진행."""
    col = hx('fee761') if col is None else col
    c0 = coch_world(np.array([0.0, 0.0, 1.2]))
    path = [c0, c0 + np.array([2.5, 1.2, -0.6]), np.array([16.6, 0.4, -1.6]), np.array([19.5, 0.8, -1.6])]
    L = [np.linalg.norm(path[i + 1] - path[i]) for i in range(3)]; tot = sum(L)
    for j in range(n):
        s = (k + j / n) % 1.0 * tot; acc = 0
        for i in range(3):
            if s <= acc + L[i]:
                p = path[i] + (path[i + 1] - path[i]) * (s - acc) / L[i]; break
            acc += L[i]
        x, y = P2(cam, p)
        if 2 <= x < img.shape[1] - 4 and 2 <= y < img.shape[0] - 4:
            img[int(y):int(y) + 3, int(x):int(x) + 3] = INK; img[int(y) - 1:int(y) + 2, int(x) - 1:int(x) + 2] = col

def round_window(img, cam, bulge, col=None):
    """둥근창 막: 바깥(가운데귀 쪽)으로 부풂(+)."""
    col = hx('86c8f0') if col is None else col
    a = np.array([6.25, -2.25, 0.0]); b = np.array([6.35, -3.2, 0.0])
    pts = []
    for k in np.linspace(0, 1, 9):
        p = a + (b - a) * k + np.array([-1.0, 0, 0]) * bulge * math.sin(math.pi * k)
        pts.append(P2(cam, p))
    for i in range(len(pts) - 1):
        line2(img, pts[i][0] + 1, pts[i][1], pts[i + 1][0] + 1, pts[i + 1][1], INK)
        line2(img, *pts[i], *pts[i + 1], col)

def scene(cx, cam, th, bd=True):
    return finish(rend(ear_meshes(th, bd), cam), cx.t)

# =====================================================================
# 구간별 그림
# =====================================================================
def cam_iso(t): return camof(drift(SHOT['iso'], t, 0.6, 0.35))

def draw_real(cx, cam=None, calm=False):
    """실제 속도: 박마다 노크. 소리는 0.07ms 만에 고막, 1ms 안에 달팽이관 → 눈엔 박 순간 한꺼번에 번쩍."""
    bp = bph(cx); kk = knock(bp) * (0.55 if calm else 1.0)
    cam = cam or cam_iso(cx.t)
    th = TH_MAX * kk
    fr = scene(cx, cam, th)
    tint_oids(fr, [30], hx('ffffff'), kk)
    tint_oids(fr, [40, 41, 42], hx('fee761'), kk * 0.9)
    tint_oids(fr, [50], hx('2ce8f5'), kk * 0.8)
    img = fr.col
    # 소리 물결: 박 순간 귀길을 가득 채우고 사라짐(실제로는 0.07ms 만에 통과)
    if bp < 0.4:
        canal_waves(img, cam, kk, n=4, col=hx('ffffff') if bp < 0.12 else hx('86c8f0'), phase=bp * 2.5)
    if bp < 0.3:
        nerve_spark(img, cam, bp / 0.3)
    px, py = P2(cam, (-33.0, 8.0, 0.0))
    if bp < 0.22 and not calm:
        bigword(img, '똑!', max(px + 4, 34), py - 34 - int(6 * (1 - bp / 0.22)), hx('fee761'), 2)
    ex, ey = P2(cam, C_DR)
    if True:
        ifr = oss_inset(cx, th)
        tint_oids(ifr, [40, 41, 42], hx('fee761'), kk * 0.9); tint_oids(ifr, [30], hx('ffffff'), kk)
        magnifier(img, ifr.col, 200, 362, 40, src_xy=P2(cam, (1.5, 4.0, 0.0)))
        ptext(img, '뼈 3개', 200, 408, WHT, box=False, center=True)
        if bp < 0.25 and not calm: star(img, 214, 350, min(1.0, bp / 0.25), r1=10)
    if cx.beat_since < 0.25: star(img, ex, ey, cx.beat_since / 0.25, r1=9 if not calm else 6)
    cx.tag_xy = None
    return img

def draw_parts(cx):
    u = cx.u; b = cx.beat; bi = min(3, bidx(cx))
    cam = blend(drift(SHOT['iso'], cx.t, 0.6, 0.35), SHOT['front'], eo(u / (0.7 * b), 3)) if u < 0.7 * b else camof(SHOT['front'])
    th = TH_MAX * 0.5 * knock(bph(cx))
    fr = scene(cx, cam, th)
    groups = [[22, 20], [30], [40, 41, 42], [50, 51, 52]]
    k = acc_k(cx)
    flash_oids(fr, groups[bi], max(k, 0.3))
    img = fr.col
    canal_waves(img, cam, 0.0, n=4, phase=(cx.u / b) % 1.0)
    if u >= 0.7 * b:
        L = [('귀길', (-12.0, 2.4, 0), 70, 178), ('고막', tuple(DR_TOP + np.array([0.6, -1.2, 0])), 118, 190),
             ('뼈 3개', (0.4, 6.6, 0), 176, 182), ('달팽이관', tuple(coch_world(np.array([2.5, 0.0, 1.0]))), 206, 376)]
        for j in range(bi + 1):
            s, pw, tx, ty = L[j]
            px, py = P2(cam, pw); callout(img, s, tx, ty, px, py, WHT if j < bi else hx('fee761'))
        s, pw, tx, ty = L[bi]
        px, py = P2(cam, pw)
        if cx.beat_since < 0.3: star(img, px, py, cx.beat_since / 0.3, r1=10)
    cx.tag_xy = (8, 362) if bi != 3 else (8, 362)
    return img

def ruler_v(img, x, y0, y1, col):
    for (o, c_) in ((1, INK), (0, col)):
        line2(img, x + o, y0 + o, x + o, y1 + o, c_)
        line2(img, x - 3 + o, y0 + o, x + 3 + o, y0 + o, c_); line2(img, x - 3 + o, y1 + o, x + 3 + o, y1 + o, c_)
def ruler_h(img, x0, x1, y, col):
    for (o, c_) in ((1, INK), (0, col)):
        line2(img, x0 + o, y + o, x1 + o, y + o, c_)
        line2(img, x0 + o, y - 3 + o, x0 + o, y + 3 + o, c_); line2(img, x1 + o, y - 3 + o, x1 + o, y + 3 + o, c_)

def draw_bones(cx):
    u = cx.u; b = cx.beat; bi = bidx(cx); bb = bi % 4; bp = bph(cx)
    bar2 = bi >= 4
    if not bar2:
        cam = blend(SHOT['front'], SHOT['bones'], eo(u / (0.6 * b), 3)) if u < 0.6 * b else camof(drift(SHOT['bones'], cx.t, 0.0, 0.12))
    else:
        uu = u - 4 * b
        cam = blend(SHOT['bones'], SHOT['bones2'], eo(uu / (0.6 * b), 3)) if uu < 0.6 * b else camof(drift(SHOT['bones2'], cx.t, 0.0, 0.08))
    v = vib(bp); th = TH_MAX * v
    fr = scene(cx, cam, th, bd=True)
    a = acc_k(cx)
    if not bar2:
        grp = [[40, 30], [41], [42], [40, 41, 42]][bb]
        flash_oids(fr, grp, max(a, 0.3))
    else:
        flash_oids(fr, [42], max(a, 0.35))
        tint_oids(fr, [42], hx('fee761'), 0.5 * a)
    img = fr.col
    # 귀길에서 들어오는 160Hz 물결(1박에 한 칸)
    canal_waves(img, cam, 0.0, n=2, x0=-14.0, x1=-2.4, phase=bp, col=hx('86c8f0'))
    # 회전축 표시
    pxv, pyv = P2(cam, PIV)
    if 3 <= pxv < 266 and 3 <= pyv < 476:
        img[int(pyv) - 2:int(pyv) + 3, int(pxv) - 2:int(pxv) + 3] = INK; img[int(pyv) - 1:int(pyv) + 2, int(pxv) - 1:int(pxv) + 2] = WHT
    R, dx = chain_state(th)
    if not bar2:
        # 박마다 이름표 + 힘이 지나가는 화살표
        names = [('망치뼈', (-0.7, 7.6, 0.0), 58, 176), ('모루뼈', (1.0, 7.4, 0.0), 210, 176), ('등자뼈', (S0 + 1.6, SY + 0.4, 1.0), 214, 330), ('고막', tuple(C_DR + A_DR * 2.6), 56, 352)]
        for j in range(min(bb, 2) + 1):
            s, pw, tx, ty = names[j]
            pw2 = (R @ np.r_[pw, 1])[:3] if j < 2 else np.asarray(pw) + np.array([dx, 0, 0])
            px, py = P2(cam, pw2); callout(img, s, tx, ty, px, py, hx('fee761') if j == min(bb, 2) else WHT)
        if bb == 3:
            px, py = P2(cam, UMBO); callout(img, '고막', 56, 352, px, py, hx('fee761'))
        # 레버: 망치 팔(배꼽까지) : 모루 팔(끝까지) ≈ 1.3
        ux, uy = P2(cam, (R @ np.r_[UMBO, 1])[:3]); tx_, ty_ = P2(cam, (R @ np.r_[np.array([3.12, 1.92, 0]), 1])[:3])
        if bb == 3:
            line2(img, pxv, pyv, ux, uy, hx('2ce8f5'), dash=2); line2(img, pxv, pyv, tx_, ty_, hx('fee761'), dash=2)
            ptext(img, '지렛대 1.3배', 214, 214, hx('2ce8f5'), box=True, center=True)
        if cx.beat_since < 0.3:
            s, pw, _, _ = names[min(bb, 2)] if bb < 3 else names[3]
            px, py = P2(cam, (R @ np.r_[pw, 1])[:3] if bb < 2 else np.asarray(pw) + np.array([dx, 0, 0]))
            star(img, px, py, cx.beat_since / 0.3, r1=10)
        # 안쪽으로 미는 화살표(등자뼈)
        fx, fy = P2(cam, (S1 + 0.3 + dx, SY, 0.0))
        if v > 0.2: arrow_t(img, fx + 2, fy - 16, fx + 12 + 6 * v, fy - 16, hx('fee761'))
        cx.tag_xy = (8, 382) if bb != 3 else (150, 382)
    else:
        # 등자뼈 높이 3.3mm 눈금 + 큰 숫자
        hx0, hy0 = P2(cam, (S0 + dx, SY - 1.25, 0.0)); hx1, _ = P2(cam, (S1 + dx, SY - 1.25, 0.0))
        ruler_h(img, hx0, hx1, hy0 + 6, hx('fee761'))
        w = bigdigits(img, '3.3', int((hx0 + hx1) / 2) - 26, int(hy0) + 16, hx('fee761'), 4)
        ptext(img, 'mm', int((hx0 + hx1) / 2) - 26 + w + 4, int(hy0) + 28, WHT, box=False)
        if bb in (0, 2) and cx.beat_since < 0.3: star(img, hx1, hy0 + 6, cx.beat_since / 0.3, r1=11)
        if bi >= 6:
            ptext(img, '몸에서 가장 작은 뼈', 135, 370, hx('fee761'), box=True, center=True, border=hx('e43b44'))
            if bi == 6 and cx.beat_since < 0.3: star(img, 60, 372, cx.beat_since / 0.3, r1=12)
        fx, fy = P2(cam, (S1 + 0.3 + dx, SY, 0.0))
        if v > 0.2: arrow_t(img, fx + 2, fy, fx + 12 + 6 * v, fy, hx('fee761'))
        # 확대경: 등자뼈를 위에서 본 모양(등자 모양 아치)
        ins = stapes_inset(round(dx, 2), 92, a)
        sx_, sy_ = P2(cam, (S0 + 1.6 + dx, SY, 0.0))
        magnifier(img, ins, 210, 206, 44, src_xy=(sx_, sy_))
        ptext(img, '위에서 본 등자뼈', 210, 256, WHT, box=False, center=True, bold=False)
        cx.tag_xy = (8, 160)
    return img

def stapes_inset(dx, size, a):
    key = ('sti', size, round(a > 0.5))
    def mk():
        ms = [m.xf(chain(T(0, SY, 0), Rx(-math.pi / 2), T(-(S0 + S1) / 2, -SY, 0))) for m in cached(('stp',), stapes)]
        sh = place(oshot((0, 0, 0), 0, 0, 24.0, H=size), (0.0, SY, 0.0), size // 2, size // 2 + 4, W=size, H=size)
        cam = Cam(sh[0], sh[1], fov=sh[2], W=size, H=size)
        bgc = np.zeros((size, size, 3)); bgc[:] = hx('262b44')
        fr = render(ms, cam, M, bg=bgc)
        if a > 0.5: flash_oids(fr, [42], 0.6)
        return fr.col
    return cached(key, mk).copy()

def area_panel(img, x, y, k_in, a, label=True):
    """고막(원) vs 등자뼈 발판(타원) 넓이 실제 비율 약 20:1. k_in: 힘 화살표 진행."""
    H, W = img.shape[:2]
    R = 30; cxd, cyd = x, y
    yy, xx = np.mgrid[0:H, 0:W]
    d = (xx - cxd) ** 2 + (yy - cyd) ** 2
    img[d <= (R + 2) ** 2] = INK
    img[d <= R * R] = hx('8b9bb4')
    img[(d <= R * R) & (((xx + yy) % 5) == 0)] = hx('c0cbdc')
    img[(d <= (R - 9) ** 2) & (d > (R - 11) ** 2)] = hx('5a6988')
    # 발판: 넓이 = π·R²/20, 가로:세로 = 2.81:1.27
    area = math.pi * R * R / 20; ra = math.sqrt(area / math.pi * 2.81 / 1.27); rb = area / (math.pi * ra)
    fxp, fyp = x + 92, y
    e = ((xx - fxp) / ra) ** 2 + ((yy - fyp) / rb) ** 2
    img[((xx - fxp) / (ra + 2)) ** 2 + ((yy - fyp) / (rb + 2)) ** 2 <= 1] = INK
    img[e <= 1] = hx('fee761') if a > 0.3 else hx('feae34')
    # 힘 화살표: 원 전체 → 발판 한 점
    for j, ang in enumerate(np.linspace(-1.1, 1.1, 5)):
        sx0 = cxd + R * 0.7 * math.cos(ang); sy0 = cyd + R * 0.7 * math.sin(ang)
        ex, ey = fxp - ra - 4, fyp + (sy0 - cyd) * 0.12
        kx = sx0 + (ex - sx0) * k_in; ky = sy0 + (ey - sy0) * k_in
        arrow_t(img, sx0, sy0, kx, ky, hx('63c74d'), head=4)
    if label:
        ptext(img, '고막 약 60mm²', x, y + R + 8, WHT, box=False, center=True, bold=False)
        ptext(img, '발판 3mm²', fxp, y + R + 8, hx('fee761'), box=False, center=True, bold=False)

def draw_twist(cx):
    u = cx.u; b = cx.beat; bi = min(3, bidx(cx)); bp = bph(cx)
    cam = blend(SHOT['bones2'], SHOT['twist'], eo(u / (0.5 * b), 3)) if u < 0.5 * b else camof(drift(SHOT['twist'], cx.t, 0.0, 0.1))
    th = TH_MAX * vib(bp) * 0.7
    fr = scene(cx, cam, th)
    a = acc_k(cx)
    if bi >= 2: flash_oids(fr, [30, 42], max(a, 0.3), col=hx('63c74d'))
    img = fr.col
    # 아래 판: 공기 → 물 (반사) 또는 넓이 비교
    py0 = 292; py1 = 398
    img[py0 - 2:py1 + 2, 14:256] = INK; img[py0:py1, 16:254] = hx('181425'); img[py0:py0 + 2, 16:254] = hx('3a4466')
    if bi < 2:
        # 물 면(오른쪽 반)
        wx = 150
        yy, xx = np.mgrid[py0:py1, wx:254]
        wav = (np.sin(xx * 0.0 + (yy - py0) * 0.5 - cx.t * 6) > 0.6)
        img[py0:py1, wx:254] = hx('124e89'); img[py0:py1, wx:254][wav] = hx('2f6db8')
        img[py0:py1, wx:wx + 2] = hx('86c8f0')
        ptext(img, '공기', 40, py0 + 6, WHT, box=False, bold=False)
        ptext(img, '물(달팽이관 속)', 202, py0 + 6, hx('86c8f0'), box=False, center=True, bold=False)
        # 들어오는 물결 → 대부분 튕김
        k_in = eo(bp / 0.45, 2) if bi == 0 else 1.0
        for j, yv in enumerate((py0 + 40, py0 + 62, py0 + 84)):
            xs = 26 + (wx - 30) * k_in
            arrow_t(img, 26, yv - 10, xs, yv, hx('86c8f0'))
            if k_in >= 1 or bi == 1:
                kb = eo(bp / 0.5, 2) if bi == 1 else (eo((bp - 0.45) / 0.5, 2) if bp > 0.45 else 0)
                if bi == 1 or kb > 0:
                    arrow_t(img, wx - 4, yv, wx - 4 - 90 * kb, yv + 12 * kb, hx('e43b44'))
            if bi == 1: arrow_t(img, wx + 4, yv, wx + 12, yv, hx('2ce8f5'), head=3)
        if bi == 1:
            w = bigw('99.9%', 3)
            bigdigits(img, '99.9%', 84 - w // 2, py0 + 20, hx('e43b44'), 3)
            ptext(img, '튕겨 나감', 84, py0 + 40, hx('e43b44'), box=True, center=True)
            ptext(img, '0.1%', 214, py0 + 76, hx('2ce8f5'), box=True, center=True)
            if cx.beat_since < 0.3: star(img, wx, py0 + 52, cx.beat_since / 0.3, col=hx('e43b44'), r1=12)
        elif cx.beat_since < 0.3: star(img, wx, py0 + 52, cx.beat_since / 0.3, col=hx('86c8f0'), r1=12)
        cx.tag_xy = (8, 162)
    else:
        k_in = eo(bp / 0.5, 2) if bi == 2 else 1.0
        area_panel(img, 72, py0 + 46, k_in, a)
        if bi == 3:
            w = bigw('20x', 4); bigdigits(img, '20x', 132 - w // 2 + 4, py0 + 6, hx('63c74d'), 4)
            ptext(img, '압력 ↑', 220, py0 + 12, hx('fee761'), box=True, center=True)
            if cx.beat_since < 0.3: star(img, 164, py0 + 46, cx.beat_since / 0.3, r1=13)
        elif cx.beat_since < 0.3: star(img, 72, py0 + 46, cx.beat_since / 0.3, col=hx('63c74d'), r1=12)
        cx.tag_xy = (8, 162)
    return img

def coch_wave_dots(img, cam, k, amp, col=None, n=22):
    """달팽이관 나선 중심선을 따라 바닥→꼭대기로 가는 액체 물결 알갱이."""
    col = hx('2ce8f5') if col is None else col
    S, P, R, L = spiral_table()
    Pw = coch_world(P)
    for j in range(n):
        s = (j / n + k) % 1.0; i = int(s * (len(S) - 1))
        x, y = P2(cam, Pw[i])
        br = 0.5 + 0.5 * math.sin(2 * math.pi * (s * 4 - k * 4))
        if br * amp < 0.25: continue
        if 2 <= x < img.shape[1] - 3 and 2 <= y < img.shape[0] - 3:
            c_ = col if br * amp > 0.6 else hx('86c8f0')
            img[int(y) - 1:int(y) + 3, int(x) - 1:int(x) + 3] = INK; img[int(y) - 1:int(y) + 2, int(x) - 1:int(x) + 2] = c_

def draw_coch(cx):
    u = cx.u; b = cx.beat; bi = min(3, bidx(cx)); bp = bph(cx)
    cam = blend(SHOT['twist'], SHOT['coch'], eo(u / (0.5 * b), 3)) if u < 0.5 * b else camof(drift(SHOT['coch'], cx.t, 0.0, 0.1))
    v = vib(bp); th = TH_MAX * v
    fr = scene(cx, cam, th)
    a = acc_k(cx)
    flash_oids(fr, [42] if bi < 2 else [50], max(a, 0.3), col=hx('fee761') if bi < 2 else hx('2ce8f5'))
    tint_oids(fr, [50], hx('2ce8f5'), 0.35 * max(0.0, v))
    img = fr.col
    coch_wave_dots(img, cam, (u / b) * 0.25, 1.0)
    _, dx = chain_state(th)
    ox, oy = P2(cam, (S1 + dx + 0.4, SY, 0.0))
    if v > 0:
        for r in (4, 9, 14):
            rr = r + 10 * bp
            arcs(img, ox + 2, oy, rr, hx('2ce8f5') if rr < 14 else hx('86c8f0'), span=0.9)
    round_window(img, cam, 0.9 * v, hx('fee761') if (bi >= 2 and v > 0.3) else hx('86c8f0'))
    rx, ry = P2(cam, ROUND)
    if bi < 2:
        callout(img, '타원창', 214, 186, ox - 2, oy, hx('fee761') if bi == 0 else WHT)
        if cx.beat_since < 0.3: star(img, ox, oy, cx.beat_since / 0.3, r1=10)
        cx.tag_xy = (8, 382)
    else:
        callout(img, '둥근창', 60, 372, rx - 6, ry, hx('fee761'))
        callout(img, '타원창', 214, 186, ox - 2, oy, WHT)
        if cx.beat_since < 0.3: star(img, rx - 6, ry, cx.beat_since / 0.3, r1=10)
        arrow_t(img, rx - 10, ry, rx - 10 - 10 * max(0.0, v), ry, hx('fee761'))
        cx.tag_xy = (150, 382)
    return img

# ---------- 달팽이관 펴기 ----------
UNC_X0 = -16.0                                     # 펴진 관 시작 x(지역)
def uncoil_path(k):
    """카펫 펴듯: 바닥부터 s* = k·L 까지는 일직선(지역 x축), 나머지는 나선 모양 그대로 끝에 붙어 굴러감."""
    S, P, R, L = spiral_table(); Ltot = L[-1]; ss = k * Ltot
    T0 = P[1] - P[0]; T0 /= np.linalg.norm(T0)
    a0 = math.atan2(T0[1], T0[0])
    out = np.zeros_like(P)
    j = int(np.searchsorted(L, ss)); j = min(max(j, 1), len(L) - 1)
    for i in range(len(P)):
        if L[i] <= ss:
            out[i] = np.array([UNC_X0 + L[i], 0.0, 0.0])
        else:
            Tj = P[j] - P[j - 1]; aj = math.atan2(Tj[1], Tj[0]); rot = -aj
            c, s_ = math.cos(rot), math.sin(rot)
            d = P[i] - P[j - 1]
            out[i] = np.array([UNC_X0 + L[j - 1] + c * d[0] - s_ * d[1], s_ * d[0] + c * d[1], (P[i][2] - P[j - 1][2])])
    return out, R, L

def uncoil_mesh(k, cut=False):
    P, R, L = uncoil_path(k)
    clip = CLIPZ if cut else None
    m = sweep(P, R * 1.0, 'tube', n=12, oid=60, clip=clip, cap='tubec' if cut else None)
    return m

def greenwood(xa): return 165.4 * (10 ** (2.1 * xa) - 0.88)        # xa: 꼭대기부터 비율
def place_of(f):                                                     # 바닥부터 비율
    return 1 - math.log10(f / 165.4 + 0.88) / 2.1
def unc_backdrop():
    return list(cached(('bk',), backdrop))
def cam_unc(k):
    S, P, R, L = spiral_table(); Ltot = L[-1]
    sh_c = place(oshot((0, 0, 0), 0, 0, 13.0), (UNC_X0, P[0][0], 0.0), 135, 262)
    sh_s = place(oshot((0, 0, 0), 0, 0, 7.5), (UNC_X0 + Ltot / 2, 0.0, 0.0), 135, 236)
    return blend(sh_c, sh_s, ease(k))

def freq_strip(img, x0, x1, y, a, fsel=None):
    """기저막 폭 지도: 바닥(왼쪽) 좁음 → 꼭대기(오른쪽) 넓음, 색 = 소리 높이."""
    cols = [hx('e43b44'), hx('f77622'), hx('feae34'), hx('63c74d'), hx('0099db'), hx('124e89')]
    for xx in range(int(x0), int(x1) + 1):
        f = (xx - x0) / (x1 - x0)
        w = int(round(2 + 10 * f))
        c_ = cols[min(5, int(f * 6))]
        img[y - w - 1:y + w + 2, xx] = INK
        img[y - w:y + w + 1, xx] = c_
    for (fz, lab) in ((20000, '20k'), (5000, '5k'), (1000, '1k'), (200, '200'), (20, '20Hz')):
        xx = x0 + (x1 - x0) * place_of(fz)
        img[y + 14:y + 18, int(xx)] = WHT
        ptext(img, lab, xx, y + 21, WHT if fsel != fz else hx('fee761'), box=False, center=True, bold=False)
    ptext(img, '바닥', x0 + 4, y - 26, hx('e43b44'), box=False, center=True, bold=False)
    ptext(img, '꼭대기', x1 - 6, y - 26, hx('0099db'), box=False, center=True, bold=False)

def wave_graph(img, x0, x1, yc, f, t, amp, col=None, draw_env=True):
    """기저막 떨림 그래프(크게): 관과 같은 x에 맞춤. 점선 = 떨림이 가장 클 수 있는 폭(봉투)."""
    col = hx('fee761') if col is None else col
    xp = place_of(f); n = int(x1 - x0)
    prev = None; pe = None
    for i in range(n + 1):
        q = i / n
        if q <= xp: env = (q / max(xp, 1e-3)) ** 2.2 * 0.85 + 0.15 * (1 - q)
        else: env = math.exp(-((q - xp) / 0.035) ** 2)
        y = yc - amp * env * math.sin(2 * math.pi * (t * 1.6 - q * 9.0))
        x = x0 + i
        if draw_env and i % 3 == 0:
            for sg in (-1, 1):
                yy = int(round(yc + sg * amp * env))
                if 0 <= yy < img.shape[0]: img[yy, int(x)] = hx('5a6988')
        if prev is not None:
            line2(img, prev[0], prev[1] + 1, x, y + 1, INK); line2(img, prev[0], prev[1], x, y, col)
        prev = (x, y)
    return x0 + (x1 - x0) * xp, yc

def membrane_wave(img, cam, f, t, amp, col=None):
    """펴진 관 속 기저막(가로선) 위 여행파: 바닥에서 출발해 자기 자리에서 가장 크게, 그 뒤 급히 사라짐."""
    col = hx('fee761') if col is None else col
    S, P, R, L = spiral_table(); Ltot = L[-1]
    xp = place_of(f)
    pts = []
    for q in np.linspace(0, 1, 120):
        if q <= xp: env = (q / max(xp, 1e-3)) ** 2.2 * 0.85 + 0.15 * (1 - q)
        else: env = math.exp(-((q - xp) / 0.035) ** 2)
        y = amp * env * math.sin(2 * math.pi * (t * 1.6 - q * 9.0))
        pts.append(P2(cam, (UNC_X0 + q * Ltot, y, -0.05)))
    for i in range(len(pts) - 1):
        line2(img, pts[i][0], pts[i][1] + 1, pts[i + 1][0], pts[i + 1][1] + 1, INK)
        line2(img, *pts[i], *pts[i + 1], col)
    return P2(cam, (UNC_X0 + xp * Ltot, 0.0, 0.0))

FREQ_AT = {2: 20000, 3: 5000, 4: 1000, 5: 200, 6: 20}
def draw_uncoil(cx):
    u = cx.u; b = cx.beat; bi = bidx(cx); bp = bph(cx)
    k = eo(min(1.0, u / (1.7 * b)), 1.6)
    kq = round(k * 32) / 32
    cut = kq >= 1.0
    cam = cam_unc(kq)
    ms = unc_backdrop() + [cached(('unc', kq, cut), lambda: uncoil_mesh(kq, cut))]
    fr = rend(ms, cam); bg_dots(fr, cx.t)
    a = acc_k(cx)
    if bi < 2 and cx.beat_since < 0.3: flash_oids(fr, [60], max(a, 0.3))
    img = fr.col
    S, P, R, L = spiral_table(); Ltot = L[-1]
    if not cut:
        # 펴지는 동안: 길이 눈금이 따라 늘어남
        x0, y0 = P2(cam, (UNC_X0, -2.0, 0)); x1, _ = P2(cam, (UNC_X0 + k * Ltot, -2.0, 0))
        if x1 - x0 > 6: ruler_h(img, x0, x1, y0 + 6, hx('fee761'))
        ptext(img, f'{k * Ltot:.0f}mm', (x0 + x1) / 2, y0 + 14, hx('fee761'), box=True, center=True)
        if cx.beat_since < 0.3: star(img, x1, y0 + 6, cx.beat_since / 0.3, r1=10)
        cx.tag_xy = None
        return img
    # 다 펴짐: 관 세로 단면(가운데 가로선 = 기저막) + 아래 소리 지도
    xs0, ys0 = P2(cam, (UNC_X0, 0, 0)); xs1, _ = P2(cam, (UNC_X0 + Ltot, 0, 0))
    line2(img, xs0, ys0, xs1, ys0, hx('c0cbdc'))
    if bi < 2: ptext(img, f'{Ltot:.0f}mm', 135, ys0 - 40, WHT, box=True, center=True)
    gy = int(ys0 + 46); sy_strip = int(ys0 + 102)
    img[gy - 26:gy + 27, int(xs0) - 6:int(xs1) + 7] = INK; img[gy - 25:gy + 26, int(xs0) - 5:int(xs1) + 6] = hx('181425')
    line2(img, xs0, gy, xs1, gy, hx('3a4466'))
    ptext(img, '기저막 떨림(크게)', xs0 + 44, gy - 22, hx('8b9bb4'), box=False, center=True, bold=False)
    for xx in (xs0, xs1): line2(img, xx, ys0 + 6, xx, gy - 26, hx('3a4466'), dash=2)
    if bi in FREQ_AT:
        f = FREQ_AT[bi]
        membrane_wave(img, cam, f, cx.u, 0.9)
        px, py = wave_graph(img, xs0, xs1, gy, f, cx.u, 20)
        freq_strip(img, xs0, xs1, sy_strip, a, f)
        lab = f'{f:,}Hz'
        ptext(img, lab, min(max(px, 40), 230), ys0 - 22, hx('fee761'), box=True, center=True)
        arrow_t(img, px, gy + 24, px, sy_strip - 14, hx('fee761'), head=4)
        if cx.beat_since < 0.3: star(img, px, py, cx.beat_since / 0.3, r1=12)
    else:
        # 마지막 박: 세 음이 한꺼번에(각자 자리에서)
        for j, (f, c_) in enumerate(((20000, hx('e43b44')), (1000, hx('feae34')), (20, hx('0099db')))):
            membrane_wave(img, cam, f, cx.u + j * 0.13, 0.7, c_)
            wave_graph(img, xs0, xs1, gy, f, cx.u + j * 0.13, 18, c_, draw_env=False)
        freq_strip(img, xs0, xs1, sy_strip, a)
        if cx.beat_since < 0.3: star(img, 135, gy, cx.beat_since / 0.3, r1=12)
        ptext(img, '소리 높이 = 자리', 135, ys0 - 22, hx('fee761'), box=True, center=True)
    cx.tag_xy = (8, 382) if bi < 7 else (150, 382)
    return img

# ---------- 털세포 ----------
def hair_inset(bend, fire, size, t):
    """코르티 기관(옆에서 본 단면, 도트 그림): 기저막 위 안쪽 털세포 1 + 바깥 털세포 3, 위 덮개막."""
    a = np.zeros((size, size, 3)); a[:] = hx('124e89')
    yy, xx = np.mgrid[0:size, 0:size]
    a[((xx + yy + int(t * 8)) % 9) == 0] = hx('2f6db8')
    lift = int(round(3 * bend))
    by = size - 22 - lift
    a[by:by + 5, 4:size - 4] = hx('c0cbdc'); a[by:by + 1, 4:size - 4] = WHT; a[by + 5:by + 6, 4:size - 4] = INK   # 기저막
    tm_y = 16
    a[tm_y:tm_y + 5, 10:size - 6] = hx('b55088'); a[tm_y + 5:tm_y + 6, 10:size - 6] = INK; a[tm_y:tm_y + 1, 10:size - 6] = hx('f6757a')  # 덮개막
    xs = [22, 44, 56, 68]
    for j, x in enumerate(xs):
        top = tm_y + 16 - lift; bot = by - 1
        col = hx('f6757a') if j else hx('e43b44')
        a[top:bot, x - 4:x + 5] = INK; a[top + 1:bot, x - 3:x + 4] = col; a[top + 1:top + 3, x - 3:x + 4] = hx('ead4aa')
        a[top + 6:top + 10, x - 1:x + 2] = hx('3e2731')    # 세포핵
        # 털(섬모) 3가닥: 휘어짐
        for c in (-2, 0, 2):
            h = 7 + (c + 2)
            for s in range(h):
                xx_ = int(round(x + c + bend * 3.2 * (s / h) ** 1.5)); yy_ = top - 1 - s
                if 0 <= yy_ < size and 0 <= xx_ < size: a[yy_, xx_] = hx('fee761') if fire > 0.3 else WHT
        # 신경 섬유: 세포 아래 → 아래로
        a[bot:by, x - 1:x + 1] = hx('feae34')
    if fire > 0:
        for j, x in enumerate(xs):
            yy_ = int(by + 6 + (size - by - 8) * (1 - fire))
            if 0 <= yy_ < size - 2: a[yy_:yy_ + 3, x - 2:x + 2] = hx('fff4b0')
    return a

def draw_hair(cx):
    u = cx.u; b = cx.beat; bi = min(3, bidx(cx)); bp = bph(cx)
    S, P, R, L = spiral_table(); Ltot = L[-1]
    sh = place(oshot((0, 0, 0), 0, 0, 7.5), (UNC_X0 + Ltot / 2, 0.0, 0.0), 135, 196)
    cam = camof(drift(sh, cx.t, 0.0, 0.08))
    ms = unc_backdrop() + [cached(('unc', 1.0, True), lambda: uncoil_mesh(1.0, True))]
    fr = rend(ms, cam); bg_dots(fr, cx.t)
    img = fr.col
    f = 1000
    membrane_wave(img, cam, f, cx.u, 0.9)
    xs0_, ys0_ = P2(cam, (UNC_X0, 0, 0)); xs1_, _ = P2(cam, (UNC_X0 + Ltot, 0, 0))
    px, py = wave_graph(img, xs0_, xs1_, int(ys0_ + 34), f, cx.u, 14)
    xs0, ys0 = P2(cam, (UNC_X0, 0, 0))
    bend = math.sin(2 * math.pi * bp)              # 박마다 한 번 휨(1/100 속도 이상으로 늦춤)
    fire = max(0.0, 1 - bp / 0.45) if bp < 0.45 else 0.0
    ins = hair_inset(bend, fire, 120, cx.t)
    magnifier(img, ins, 135, 318, 58, src_xy=(px, py + 2))
    if cx.beat_since < 0.3: star(img, 135 - 36, 318 - 20, cx.beat_since / 0.3, r1=11)
    if bi >= 2:
        ptext(img, '찌릿!', 220, 300, hx('fee761'), box=True, center=True)
        if cx.beat_since < 0.3: star(img, 216, 330, cx.beat_since / 0.3, r1=12)
        ptext(img, '→ 뇌', 220, 340, hx('feae34'), box=False, center=True)
    else:
        ptext(img, '안쪽 털세포', 222, 300, WHT, box=False, center=True, bold=False)
        ptext(img, '약 3,500개', 222, 314, hx('fee761'), box=True, center=True)
    cx.tag_xy = (8, 162)
    return img

# ---------- 들리는 범위 ----------
def draw_range(cx):
    u = cx.u; b = cx.beat; bi = min(3, bidx(cx)); bp = bph(cx)
    cam = camof(drift(SHOT['range'], cx.t, 0.0, 0.12))
    v = vib(bp)
    th = TH_MAX * (v if bi >= 1 else 0.3 * v)
    fr = scene(cx, cam, th)
    a = acc_k(cx)
    grp = [[22], [30, 40, 41, 42], [50], [53]][bi]
    col = [hx('86c8f0'), hx('fee761'), hx('2ce8f5'), hx('feae34')][bi]
    flash_oids(fr, grp, max(a, 0.35), col)
    tint_oids(fr, grp, col, 0.45 * a)
    img = fr.col
    canal_waves(img, cam, 1.0 if bi == 0 else 0.0, n=4, phase=(u / b) % 1.0, col=hx('ffffff') if bi == 0 else hx('86c8f0'))
    if bi >= 2: coch_wave_dots(img, cam, (u / b) * 0.25, 1.0)
    if bi >= 3: nerve_spark(img, cam, bp)
    # 큰 숫자: 20 ~ 20000 Hz
    w1 = bigw('20', 4); bigdigits(img, '20', 20, 170, hx('0099db'), 4)
    ptext(img, 'Hz', 20 + w1 + 2, 184, WHT, box=False)
    ptext(img, '~', 20 + w1 + 30, 176, WHT, box=False)
    w2 = bigw('20,000', 3); x2 = 250 - w2 - 20
    bigdigits(img, '20,000', x2, 172, hx('e43b44'), 3)
    ptext(img, 'Hz', x2 + w2 + 2, 182, WHT, box=False)
    labs = [('공기', (-14.0, 4.6, 0)), ('뼈', (0.5, 9.4, 0)), ('물', tuple(coch_world(np.array([0, 0, 4.5])))), ('전기', (17.5, 2.6, 0))]
    s, pw = labs[bi]; px, py = P2(cam, pw)
    ptext(img, s, px, py - 10, col, box=True, center=True)
    if cx.beat_since < 0.3: star(img, px, py + 4, cx.beat_since / 0.3, col=col, r1=11)
    cx.tag_xy = (8, 382)
    return img

def draw_end(cx):
    """마지막 마디: 처음 장면(3/4 모형)으로 돌아가 잔잔한 노크(끝 1박은 첫 구간 같은 위상으로 이어짐)."""
    u = cx.u; b = cx.beat
    if u < 0.7 * b: cam = blend(SHOT['range'], drift(SHOT['iso'], cx.t, 0.6, 0.35), eo(u / (0.7 * b), 3))
    else: cam = cam_iso(cx.t)
    return draw_real(cx, cam=cam, calm=True)

DRAW = {'real': draw_real, 'parts': draw_parts, 'bones': draw_bones, 'twist': draw_twist, 'coch': draw_coch,
        'uncoil': draw_uncoil, 'hair': draw_hair, 'range': draw_range, 'end': draw_end}

def draw3(cx):
    return DRAW[cx.seg['id']](cx)
