"""원리 #42 자동차 발전기(얼터네이터) — 2세대 3D 도트, 속도 사다리(2h).
실제 비율(1단위 = 10mm): 클로폴 회전자 바깥지름 94.4mm·길이 47.2mm·폴 코어 47.1mm·슬립링 34.3mm(HC-Cargo F032135505),
고정자 바깥 129mm(HC-Cargo F032135952), 안지름 95mm(공극 0.3mm 가정), 적층 30mm 가정, 하우징 140mm, 풀리 52mm, 크랭크 풀리 156mm(3:1 가정, 출처 범위 2~3배).
회전자 12극(반쪽 6발톱, mvwautomotive), 3상 고정자 36슬롯, 다이오드 6개, 조절 13.2~14.6V.
엔진 2,000rpm × 3 = 발전기 6,000rpm = 1초에 100바퀴. 곡 84bpm(1박 0.714초) 13마디.
속도 사다리: 실제 → 857배 느리게(7rpm) → 429 → 214 → 107 → 54 → 실제. 매 장 2배 빨라지고 부품은 안→밖.
코어(dp3_core)는 안 고침: 이 모듈이 불러졌을 때만 compose 뒤에 위쪽 속도 계기판·장 제목을 덧그리고, 음악에 회전음을 더함."""
import numpy as np, math, sys, os
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE)
from pix3d import *
from lab3d import MATS as _LM, BG, hx, ease, lerp, hash01, arrow2, chevrons, magnifier
from PIL import Image, ImageDraw
import dp3_core, dp_core, chip

ENGINE3 = True
WATERMARK = True
TEXT_PLATE = True
HIDE_CORE_SPEED = True   # 위 계기판 칩이 속도 글을 대신함(겹침 방지)
NEXT_TEXT = '다음 원리: 세탁기는 어떻게 1분에 1400번 돌까?'
SCENE_Y = 120

# ---------------- 실제 숫자(모두 여기서 계산) ----------------
ENGINE_RPM = 2000
CRANK_D, ALT_D = 156.0, 52.0                 # mm
RATIO = CRANK_D / ALT_D                      # 3.0
ALT_RPM = ENGINE_RPM * RATIO                 # 6000
REV_S = ALT_RPM / 60                         # 100 바퀴/초
POLES = 12; PAIRS = POLES // 2
F_AC = REV_S * PAIRS                         # 600 Hz
FLIPS = 2 * F_AC                             # 1200 번/초
PULSES = 6 * F_AC                            # 3600 번/초(다이오드 바통 터치)
BPM = 84.0; BEAT = 60 / BPM
REAL_PERIOD = 1 / REV_S                      # 한 사이클 = 회전자 한 바퀴
CYCLE_BEATS = 1
LADDER = [12, 6, 3, 1.5, 0.75]               # 한 바퀴에 걸리는 박 수(매 장 2배 빨라짐)
RATIOS = [s * BEAT / REAL_PERIOD for s in LADDER]          # 857, 429, 214, 107, 54
SHOW_RPM = [ALT_RPM / r for r in RATIOS]                   # 7, 14, 28, 56, 112
def slowlab(r): return f'{r:,.0f}배 느리게'
POLE_MS = REAL_PERIOD / POLES * 1000                       # 0.83ms: 발톱 하나 지나가는 실제 시간

TAGC = (40, 120, 220)
SEGMENTS = [
    dict(id='real', bars=1, label='실제 속도', slow=REAL_PERIOD / BEAT,
         caps=[(0, '네 차 발전기', f'1초 {REV_S:.0f}바퀴', f'Your alternator: {REV_S:.0f} turns a second')]),
    dict(id='coil', bars=2, slow=LADDER[0], label=slowlab(RATIOS[0]), q='무엇이 자석이 될까?', a='구리 코일 + 전류 = 전자석',
         caps=[(0, '속을 열어 보면', '구리 코일', 'Inside: a copper coil'), (1, '전기를 흘리면', '전자석이 돼', 'Current makes a magnet'),
               (2, '발톱이 12개', 'N·S 번갈아', '12 claws, N and S'), (3, '한 박에', '발톱 하나씩', 'One claw per beat'),
               (4, '위 쇠 이빨엔', '자기장이 휙', 'The iron tooth feels it'), (5, 'N 다음엔 S', '방향이 뒤집혀', 'N, then S: it flips'),
               (6, '이 뒤집힘이', '전기의 씨앗', 'That flip seeds the power'), (7, '실제로는', f'{POLE_MS:.1f}ms마다 휙', f'Really: every {POLE_MS:.1f} ms')]),
    dict(id='stator', bars=2, slow=LADDER[1], label=slowlab(RATIOS[1]), q='전기는 어디서 나올까?', a='바깥 고정자 코일에서',
         caps=[(0, '밖을 감싼 건', '고정자 코일', 'Around it: the stator'), (1, '자기장이 뒤집히면', '전자가 떠밀려', 'The flip pushes electrons'),
               (2, '한 번은 이쪽', '한 번은 저쪽', 'This way, then that way'), (3, '한 박에', '물결 한 번', 'One wave per beat'),
               (4, '코일은 가만히', '자석만 돈다', 'Coils stay, magnet spins'), (5, '큰 전기는', '멈춘 코일에서', 'Big current: fixed coils'),
               (6, '이게 바로', '전자기 유도', 'Electromagnetic induction'), (7, '이제 2배', '더 빨리!', 'Now twice as fast')]),
    dict(id='three', bars=2, slow=LADDER[2], label=slowlab(RATIOS[2]), q='코일은 왜 3묶음?', a='물결 3개가 쉬지 않고 밀게',
         caps=[(0, '코일은 3묶음', '빨강 노랑 파랑', 'Three coil sets'), (1, '물결 3개가', '1/3씩 엇갈려', 'Three waves, offset'),
               (2, '하나가 쉴 때', '다른 게 밀어', 'One rests, one pushes'), (3, '반전!', '이건 교류야', 'Twist: this is AC'),
               (4, '실제로 1초에', f'{FLIPS:,.0f}번 뒤집혀', f'Flips {FLIPS:,.0f} times a second'), (5, '배터리는', '교류를 못 받아', "A battery can't take AC"),
               (6, '그대로 넣으면', '충전이 안 돼', "It won't charge"), (7, '그래서 다음 문', '다이오드', 'Next gate: diodes')]),
    dict(id='diode', bars=2, slow=LADDER[3], label=slowlab(RATIOS[3]), q='어떻게 한 방향이 될까?', a='다이오드 6개가 문지기',
         caps=[(0, '뒤쪽 말굽판에', '다이오드 6개', 'Six diodes at the back'), (1, '다이오드는', '한쪽만 열리는 문', 'One-way gates'),
               (2, '위로 튄 물결은', '+쪽 문으로', 'Highs go to plus'), (3, '아래로 튄 건', '-쪽 문으로', 'Lows go to minus'),
               (4, '6개가 차례로', '열리고 닫혀', 'Six take turns'), (5, '물결이 접혀', '한 방향 직류', 'Folded into DC'),
               (6, f'1초에 {PULSES:,.0f}번', '바통 터치', f'{PULSES:,.0f} hand-offs a second'), (7, 'B+ 단자 지나', '배터리까지', 'Out the B+ post')]),
    dict(id='reg', bars=2, slow=LADDER[4], label=slowlab(RATIOS[4]), q='왜 늘 14V 근처일까?', a='조절기가 자석 세기를 조절',
         caps=[(0, '엔진이 빨라지면', '전압도 오를까?', 'Faster engine, more volts?'), (1, '조절기가', '지켜보고 있어', 'The regulator watches'),
               (2, '14V를 넘으면', '자석 전기 줄여', 'Too high: weaker magnet'), (3, '모자라면', '다시 늘려', 'Too low: stronger'),
               (4, '브러시 2개가', '링에 전기 공급', 'Brushes feed the rings'), (5, '자석 전기는', '배터리에서 와', 'Magnet power: the battery'),
               (6, '전기를 만들려면', '전기가 필요해', 'It takes power to make power'), (7, '그래서 늘', '13.2~14.6V', 'Kept at 13.2-14.6 V')]),
    dict(id='end', bars=2, label='실제 속도', slow=REAL_PERIOD / BEAT, q='누가 돌릴까?', a='엔진 벨트, 3배 빨리',
         caps=[(0, '엔진 1바퀴에', f'발전기 {RATIO:.0f}바퀴', f'1 engine turn = {RATIO:.0f} turns'), (1, '돌리면 자석', '자석이면 전기', 'Spin, magnet, power'),
               (2, '전조등도 음악도', '이 회전에서', 'Lights and music: this spin'), (3, f'1초에 {REV_S:.0f}바퀴', '그게 발전기', f'{REV_S:.0f} turns a second. That is it.')]),
]
SFX = {'*': []}   # 효과음은 아래 extra_audio에서 박·회전 속도에 맞춰 직접 합성

# ---------------- 재료 ----------------
MATS = dict(_LM)
MATS['clawN'] = ramp('1a1016', '2e1a22', '4a2830', '6e3a40', '9a5a58', 'e8b0a0')
MATS['clawS'] = ramp('10141e', '1a2234', '263450', '384c70', '5a74a0', 'b4ccec')
MATS['lam'] = ramp('14161e', '22262e', '343a46', '4c5464', '6c7688', 'c0c8d8')
MATS['ph_u'] = ramp('2e0810', '5e101c', '981c28', 'cc3030', 'ee5a44', 'ffb49a')
MATS['ph_v'] = ramp('3a2804', '6e4c08', 'a8780e', 'e0aa1c', 'ffd23c', 'fff4b0')
MATS['ph_w'] = ramp('0a1636', '122a62', '1a4496', '2a66c4', '4e92e6', 'b4dcff')
MATS['belt'] = ramp('08080c', '101016', '1a1a22', '262630', '363642', '5a5a68')
MATS['carbon'] = ramp('0e0e12', '18181e', '24242c', '34343e', '4a4a56', '7a7a88')
MATS['blk'] = ramp('0a0a10', '15151c', '202028', '2c2c36', '3e3e4a', '62627a')
MATS['bay'] = ramp('0c1020', '121a30', '1a2442', '222e54', '2e3c6a', '3a4a80')
MATS['_shiny'] = set(_LM['_shiny']) | {'copper'}
SHINY = MATS['_shiny']

def fixw(m):
    """면 방향을 바깥(무게중심 반대쪽)으로 맞춤 — 직접 만든 메쉬의 단면·외곽선이 바르게."""
    V, F = m.V, m.F.copy(); c0 = V.mean(0)
    A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    N = np.cross(B - A, C - A); cen = (A + B + C) / 3
    bad = (N * (cen - c0)).sum(1) < 0
    F[bad] = F[bad][:, ::-1]; m.F = F; return m

def AX(): return Rz(-math.pi / 2)     # lathe의 y축 → +x축(발전기 축)

# ---------------- 치수(단위 10mm) ----------------
R_ROT, L_ROT = 4.72, 4.72; R_CORE = 2.355; R_SHAFT = 0.85; R_RING = 1.715
ST_RI, ST_RO, ST_L = 4.75, 6.45, 3.0
H_R = 7.0
PUL_R, PUL_X0, PUL_X1 = ALT_D / 20, 7.7, 9.85
BELT_X = (PUL_X0 + PUL_X1) / 2
CRANK_R = CRANK_D / 20; CRANK_C = np.array([-15.5, 3.5])     # (y, z)
RING_X = (-5.75, -6.45)

def finger(side, ang):
    """클로폴 발톱 하나: 뿌리 x=side*2.36에서 반대쪽으로 가늘어짐(뿌리 반폭 18°, 끝 6°)."""
    ns, na = 6, 5; V = []
    for s in np.linspace(0, 1, ns):
        x = side * (L_ROT / 2 - s * (L_ROT - 0.42)); w = math.radians(18 - 12 * s)
        r_in = 3.92 + 0.42 * s
        for r in (R_ROT, r_in):
            for a in np.linspace(-w, w, na):
                V.append((x, r * math.cos(ang + a), r * math.sin(ang + a)))
    def vi(i, k, j): return (i * 2 + k) * na + j
    F = []
    for i in range(ns - 1):
        for j in range(na - 1):
            for k in (0, 1):
                F += [(vi(i, k, j), vi(i + 1, k, j), vi(i + 1, k, j + 1)), (vi(i, k, j), vi(i + 1, k, j + 1), vi(i, k, j + 1))]
        for j in (0, na - 1):
            F += [(vi(i, 0, j), vi(i + 1, 0, j), vi(i + 1, 1, j)), (vi(i, 0, j), vi(i + 1, 1, j), vi(i, 1, j))]
    i = ns - 1
    for j in range(na - 1):
        F += [(vi(i, 0, j), vi(i, 0, j + 1), vi(i, 1, j + 1)), (vi(i, 0, j), vi(i, 1, j + 1), vi(i, 1, j))]
    return np.array(V), F

_FING = {s: [finger(s, math.radians(60 * k + (0 if s > 0 else 30))) for k in range(6)] for s in (1, -1)}
def rotor(theta, clip=None, blur=False):
    """회전자(클로폴 + 계자 코일 + 팬 + 축 + 슬립링). theta: 축 둘레 회전각."""
    ms = []; R = Rx(theta)
    if blur:
        ms.append(cyl(R_ROT, L_ROT, 28, 'steel', clip=clip, cap='dark', oid=100, pattern=lambda P: np.where(np.abs(P[:, 0]) < 1.6, -1, 0)).xf(AX()))
    else:
        for side, mat in ((1, 'clawN'), (-1, 'clawS')):
            for (V, F) in _FING[side]:
                m = Mesh(V, F, mat, clip=clip, cap='red' if side > 0 else 'blue', oid=101 if side > 0 else 102)
                ms.append(fixw(m).xf(R))
            ms.append(tube(3.98, R_CORE, 0.76, 24, mat, y0=0, clip=clip, cap='dark', oid=103 + (side < 0)).xf(chain(R, AX(), T(0, L_ROT / 2 - 0.76 if side > 0 else -L_ROT / 2, 0))))
        ms.append(tube(3.75, R_CORE + 0.05, 3.1, 24, 'copper', clip=clip, cap='copper', oid=105).xf(chain(R, AX())))
        ms.append(fixw(cyl(R_CORE, L_ROT, 20, 'iron', clip=clip, cap='alu2', oid=106)).xf(chain(R, AX())))
    # 팬(앞뒤, 발톱 끝면에 붙은 날개)
    for side in (1, -1):
        for k in range(10):
            a = 2 * math.pi * k / 10
            ms.append(box(0.5, 1.9, 0.12, 'alu', clip=clip, oid=107).xf(chain(R, Rx(a), T(side * (L_ROT / 2 + 0.28), 3.4, 0), Rx(0.35))))
    ms.append(fixw(cyl(R_SHAFT, 17.0, 10, 'steel', y0=-7.2, clip=clip, cap='white', oid=108)).xf(chain(R, AX())))
    for xr in RING_X:
        ms.append(cyl(R_RING, 0.45, 18, 'copper', y0=xr - 0.22, clip=clip, cap='copper', oid=109).xf(chain(R, AX())))
    ms.append(cyl(R_RING - 0.15, 1.6, 14, 'blk', y0=-6.8, clip=clip, cap='dark', oid=110).xf(chain(R, AX())))
    return ms

PH_OF_SLOT = ['ph_u', 'ph_w', 'ph_v'] * 12        # 36슬롯, 극당·상당 1슬롯(10°마다 U, -W, V, -U, W, -V…)
def stator(clip=None, hot=None):
    """고정자: 적층 철심(뒤 요크 + 이빨 36개) + 슬롯 구리(상마다 색) + 코일 끝 다발."""
    ms = []
    lam = lambda P: np.where((np.abs(P[:, 0]) * 2.4) % 1 < 0.18, -1, 0)
    ms.append(tube(ST_RO, 5.62, ST_L, 36, 'lam', clip=clip, cap='steel', oid=120, pattern=lam).xf(AX()))
    for j in range(36):
        a = 2 * math.pi * j / 36
        ms.append(box(ST_L, 0.9, 0.44, 'lam', clip=clip, cap='steel', oid=121).xf(chain(Rx(a), T(0, 5.2, 0))))
        ms.append(box(ST_L, 0.62, 0.36, 'lam', clip=clip, cap='steel', oid=121).xf(chain(Rx(a), T(0, ST_RI + 0.12, 0))) if False else None)
        mat = PH_OF_SLOT[j]
        b = math.radians(5)
        ms.append(box(ST_L + 0.06, 0.66, 0.34, mat, clip=clip, cap=mat, oid=122 + j % 3).xf(chain(Rx(a + b), T(0, 5.3, 0))))
        for side in (1, -1):
            prof = [(4.98, 0.0), (5.08, 0.7), (5.45, 1.1), (5.92, 0.85), (6.02, 0.0), (4.98, 0.0)]
            prof = [(r, side * (ST_L / 2 + y)) for (r, y) in prof]
            if side < 0: prof = prof[::-1]
            m = lathe(prof, 2, mat, a0=a + b - math.radians(6), a1=a + b + math.radians(6), close=False, clip=clip, cap=mat, oid=125 + j % 3)
            ms.append(m.xf(AX()))
    return [m for m in ms if m is not None]

def housing(clip=None, rear_open=False):
    ms = []
    vent = lambda P: np.where((np.arctan2(P[:, 2], P[:, 1]) * 6 / math.pi) % 1 < 0.42, -2, 0)
    front = [(2.6, 5.4), (3.0, 4.6), (6.2, 3.5), (6.95, 2.6), (H_R, ST_L / 2), (H_R - 0.45, ST_L / 2), (6.5, 2.4), (5.8, 3.1), (2.7, 4.1), (2.2, 4.6), (2.2, 5.4)]
    ms.append(lathe([(r, y) for (r, y) in front], 32, 'alu', close=False, clip=clip, cap='cut', oid=130, pattern=lambda P: np.where((P[:, 0] > 3.0) & (P[:, 0] < 3.9), vent(P), 0)).xf(AX()))
    rear = [(2.0, -5.3), (2.0, -4.5), (5.8, -3.2), (6.5, -2.4), (H_R - 0.45, -ST_L / 2), (H_R, -ST_L / 2), (6.95, -2.6), (6.2, -3.6), (3.1, -4.9), (2.6, -5.3)]
    ms.append(lathe(rear[::-1], 32, 'alu', close=False, clip=clip, cap='cut', oid=131, pattern=lambda P: np.where((P[:, 0] < -3.2) & (P[:, 0] > -4.4), vent(P), 0)).xf(AX()))
    ms.append(tube(H_R, ST_RO, ST_L, 32, 'alu2', clip=clip, cap='cut', oid=132).xf(AX()))
    # 베어링
    for xb, r0 in ((4.85, 2.2), (-4.9, 2.0)):
        ms.append(tube(r0, R_SHAFT + 0.02, 0.9, 16, 'steel', y0=xb - 0.45, clip=clip, cap='steel', oid=133).xf(AX()))
    # 마운팅 귀(위·아래)
    for yy, s in ((7.6, 1), (-7.6, -1)):
        ms.append(box(2.2, 1.6, 1.6, 'alu', clip=clip, cap='cut', oid=134).xf(T(2.9 if s > 0 else -2.9, yy, 0)))
        ms.append(cyl(0.45, 1.7, 10, 'steel', clip=clip, oid=135).xf(chain(T(2.9 if s > 0 else -2.9, yy, 0), AX())))
    return ms

def pulley(theta, blur=False):
    prof = [(1.0, PUL_X0 - 0.1), (PUL_R - 0.15, PUL_X0 - 0.1)]
    xs = np.linspace(PUL_X0, PUL_X1, 13)
    for i, x in enumerate(xs): prof.append((PUL_R if i % 2 == 0 else PUL_R - 0.24, x))
    prof += [(1.0, PUL_X1)]
    ms = [lathe(prof, 26, 'steel', oid=140, pattern=(lambda P: np.zeros(len(P), int)) if blur else (lambda P, th=theta: np.where(np.cos(np.arctan2(P[:, 2], P[:, 1]) - th) > 0.93, -2, 0))).xf(AX())]
    ms.append(cyl(0.85, 0.5, 6, 'steel', y0=PUL_X1, oid=141).xf(chain(Rx(theta), AX())))
    return ms

def belt_path(n=90):
    """폴리-V 벨트 경로(발전기 풀리 ↔ 크랭크 풀리 바깥 접선) (y,z) 점과 바깥 방향."""
    c1 = np.array([0.0, 0.0]); r1 = PUL_R + 0.18; c2 = CRANK_C; r2 = CRANK_R + 0.18
    d = c2 - c1; L = np.linalg.norm(d); u = d / L; nv = np.array([-u[1], u[0]])
    al = math.asin((r1 - r2) / L)
    def tang(sgn):
        n_ = u * math.sin(al) * 1 + nv * math.cos(al) * sgn
        return n_
    pts = []
    na = math.atan2(*tang(1)[::-1]); nb = math.atan2(*tang(-1)[::-1])
    # 발전기 쪽 호(nb → na 바깥쪽), 크랭크 쪽 호
    def arc(c, r, a0, a1, k):
        if a1 < a0: a1 += 2 * math.pi
        return [(c + r * np.array([math.cos(a), math.sin(a)]), np.array([math.cos(a), math.sin(a)])) for a in np.linspace(a0, a1, k)]
    A1 = arc(c1, r1, na, nb + 2 * math.pi if nb < na else nb, n // 3)
    A2 = arc(c2, r2, nb, na, n // 2)
    return A1 + A2

_BP = belt_path()
def belt(clip=None):
    P = _BP; n = len(P); V = []
    for (p, nr) in P:
        for (xx, rr) in ((PUL_X0 + 0.05, 0.22), (PUL_X1 - 0.05, 0.22), (PUL_X1 - 0.05, -0.2), (PUL_X0 + 0.05, -0.2)):
            q = p + nr * rr; V.append((xx, q[0], q[1]))
    F = []
    for i in range(n):
        j = (i + 1) % n
        for k in range(4):
            k2 = (k + 1) % 4
            F += [(i * 4 + k, j * 4 + k, j * 4 + k2), (i * 4 + k, j * 4 + k2, i * 4 + k2)]
    m = Mesh(np.array(V), F, 'belt', oid=150, clip=clip)
    return [m]

def crank():
    prof = [(1.5, PUL_X0 - 0.6), (CRANK_R - 0.1, PUL_X0 - 0.6)]
    xs = np.linspace(PUL_X0, PUL_X1, 13)
    for i, x in enumerate(xs): prof.append((CRANK_R if i % 2 == 0 else CRANK_R - 0.24, x))
    prof += [(CRANK_R - 0.6, PUL_X1 + 0.2), (5.2, PUL_X1 + 0.2), (5.2, PUL_X1 + 0.9), (2.0, PUL_X1 + 0.9), (2.0, PUL_X1 + 1.3), (0.0, PUL_X1 + 1.3)]
    ms = [lathe(prof, 40, 'steel', oid=160).xf(chain(T(0, CRANK_C[0], CRANK_C[1]), AX()))]
    ms.append(tube(5.15, 4.2, 0.5, 30, 'blk', y0=PUL_X1 + 0.25, oid=161).xf(chain(T(0, CRANK_C[0], CRANK_C[1]), AX())))
    return ms

DANG = {0: (62, 118, 298), 1: (88, 262, 242)}
def rear_parts(clip=None):
    """뒤쪽: 정류기(말굽 방열판 2장 + 다이오드 6개), 조절기 + 브러시 홀더, B+ 단자."""
    ms = []
    def horseshoe(r0, r1, x, mat, oid):
        a0, a1 = math.radians(38), math.radians(322)
        out = [(r1 * math.cos(a), r1 * math.sin(a)) for a in np.linspace(a0, a1, 22)]
        inn = [(r0 * math.cos(a), r0 * math.sin(a)) for a in np.linspace(a1, a0, 22)]
        poly = out + inn   # (y, z) 평면
        m = extrude([(z, y) for (y, z) in poly], 0.35, mat, oid=oid, clip=clip, cap='cut')
        # extrude: (px=z, py=y) → Ry(π/2) 이후 (x=d, y, z=-px) → z 부호 맞춤
        return m.xf(chain(T(x, 0, 0), Ry(math.pi / 2), Sc(1, 1, 1))).xf(np.diag([1, 1, -1, 1.0]))
    ms.append(horseshoe(3.25, 4.35, -5.9, 'steel', 170))
    ms.append(horseshoe(4.55, 5.85, -6.55, 'brass', 171))
    for k in range(3):
        for plate, (rr, xx, mat) in enumerate(((5.2, -6.95, 'teal'), (3.8, -6.3, 'teal'))):
            a = math.radians(DANG[plate][k])
            ms.append(cyl(0.42, 0.55, 10, mat, y0=0, clip=clip, oid=172 + plate).xf(chain(T(xx, rr * math.cos(a), rr * math.sin(a)), AX())))
            ms.append(cyl(0.2, 0.22, 8, 'steel', y0=0.55, clip=clip, oid=174).xf(chain(T(xx, rr * math.cos(a), rr * math.sin(a)), AX())))
    # 조절기(위쪽) + 브러시 홀더
    ms.append(box(1.9, 1.9, 2.8, 'blk', clip=clip, cap='dark', oid=176).xf(T(-6.3, 4.15, 0)))
    for k in range(5):
        ms.append(box(1.9, 0.5, 0.14, 'alu', clip=clip, oid=177).xf(T(-6.3, 5.3, -1.1 + 0.55 * k)))
    ms.append(box(1.9, 1.35, 1.3, 'blk', clip=clip, cap='dark', oid=178).xf(T(-6.1, 2.65, 0)))
    # B+ 단자(아래 오른쪽)
    a = math.radians(222)
    ms.append(cyl(0.32, 1.4, 8, 'brass', y0=0, clip=clip, oid=179).xf(chain(T(-6.6, 5.2 * math.cos(a), 5.2 * math.sin(a)), Rz(math.pi / 2))))
    ms.append(cyl(0.6, 0.35, 6, 'brass', y0=0, clip=clip, oid=179).xf(chain(T(-7.6, 5.2 * math.cos(a), 5.2 * math.sin(a)), Rz(math.pi / 2))))
    return ms
B_PLUS = np.array([-8.0, 5.2 * math.cos(math.radians(222)), 5.2 * math.sin(math.radians(222))])
def diode_pos(k, plate):
    rr, xx = ((5.2, -6.95), (3.8, -6.3))[plate]; a = math.radians(DANG[plate][k])
    return np.array([xx - 0.6, rr * math.cos(a), rr * math.sin(a)])

def brushes(clip=None, wear=0.0):
    ms = []
    for xr in RING_X:
        h = 1.0 - wear
        ms.append(box(0.42, h, 0.6, 'carbon', clip=clip, cap='dark', oid=180).xf(T(xr, R_RING + h / 2, 0)))
    return ms

def bay():
    """엔진룸 배경: 엔진 블록 옆면(볼트·리브) — 실제 속도 장면의 일상 무대."""
    ms = [box(40, 40, 1.0, 'bay', oid=190, outline=False, pattern=lambda P: np.where(((P[:, 0] + 20) % 5 < 0.25) | ((P[:, 1] + 40) % 6 < 0.25), -1, 0)).xf(T(0, -10, -11))]
    for (x, y) in ((-6, 9), (6, 9), (-12, -4), (12, -4), (-6, -20), (6, -20)):
        ms.append(cyl(0.7, 0.6, 6, 'dark', oid=191).xf(chain(T(x, y, -10.4), Rx(math.pi / 2))))
    ms.append(box(2.0, 9.0, 1.2, 'dark', oid=192).xf(T(-2.9, -11.5, -1.0)))     # 아래 마운트 브래킷
    ms.append(box(2.0, 4.0, 9.5, 'dark', oid=193).xf(T(2.9, 7.6, -5.5)))       # 위 마운트(조정 암)
    return ms

# ---------------- 카메라 ----------------
def oshot(target, yaw, elev, half, sy=285):
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    tg = np.asarray(target, float)
    fov = 2 * math.degrees(math.atan(half / 60.0))
    f = -d; r = np.cross(f, (0.0, 1.0, 0.0)); r /= np.linalg.norm(r); up = np.cross(r, f)
    ppu = round(240 / half * 2) / 2
    tg = tg + up * ((sy - 240) / ppu)      # 화면에서 그림이 sy에 오게(아래로 내림)
    return (tg + d * 60.0, tg, fov)
def mkcam(target, yaw, elev, half, sy=285):
    e, t, f = oshot(target, yaw, elev, half, sy); return Cam(e, t, fov=f)

CLIPZ = ((0, 0, 1), 0.0)
CLIPX = ((1, 0, 0), 0.0)
def seg_p(cx): return min(1.0, max(0.0, cx.u / cx.seg_len))

def theta_of(cx):
    return -2 * math.pi * cx.mt          # 풀리 쪽에서 볼 때 시계 방향

def real_cam(cx):
    k = ease(seg_p(cx)) if cx.seg['id'] == 'end' else 0.0
    dr = 0.25 * math.sin(cx.t * 0.9)
    return mkcam((1.5 + dr, -1.0, 0.6), 45, 30, 21.0 - 0.6 * math.sin(cx.t * 0.5), sy=296)

# ---------------- 2D 도구 ----------------
_TM = {}
def tmask(s, size=11, bold=True):
    key = (s, size, bold)
    if key not in _TM:
        f = dp3_core.pfont(size, bold); w = int(ImageDraw.Draw(Image.new('L', (1, 1))).textlength(s, font=f)) + 4
        im = Image.new('L', (w, size + 8), 0); d = ImageDraw.Draw(im); d.fontmode = '1'; d.text((1, 1), s, font=f, fill=255)
        a = np.asarray(im) > 110; ys, xs = np.nonzero(a)
        _TM[key] = a[:, :xs.max() + 2] if len(xs) else a
    return _TM[key]
def ntext(img, s, x, y, col, size=11, bold=True, center=False, shadow=True):
    m = tmask(s, size, bold); h, w = m.shape
    x = int(round(x - w / 2)) if center else int(round(x)); y = int(round(y))
    H, W = img.shape[:2]
    for (dx, dy, cc) in (((1, 1, (5, 6, 12)),) if shadow else ()) + ((0, 0, col),):
        ys, xs = np.nonzero(m); Y = ys + y + dy; X = xs + x + dx
        ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W); img[Y[ok], X[ok]] = cc
    return w

def rect(img, x0, y0, x1, y1, col):
    H, W = img.shape[:2]; x0, y0, x1, y1 = int(max(0, x0)), int(max(0, y0)), int(min(W, x1)), int(min(H, y1))
    if x1 > x0 and y1 > y0: img[y0:y1, x0:x1] = col

def star(img, x, y, r, col, w=1):
    for a in np.linspace(0, 2 * math.pi, 8, endpoint=False):
        q = r if int(round(a / (math.pi / 4))) % 2 == 0 else r * 0.6
        line2(img, x + 2 * math.cos(a), y + 2 * math.sin(a), x + q * math.cos(a), y + q * math.sin(a), col)
    rect(img, x - 1, y - 1, x + 2, y + 2, hx('ffffff'))

def callout(img, text, px, py, bx, by, col=(255, 255, 255)):
    """흰 상자 + 가는 지시선(장마다 최대 2개)."""
    m = tmask(text); h, w = m.shape
    x0 = int(min(266 - w - 6, max(4, bx))); y0 = int(by)
    cxp = x0 + (w + 6) / 2; cyp = y0 + 7
    line2(img, px, py, cxp if abs(px - cxp) > (w + 6) / 2 else px, y0 + (14 if py > y0 + 7 else 0), hx('ffffff'))
    rect(img, px - 1, py - 1, px + 2, py + 2, hx('fee761'))
    rect(img, x0 - 1, y0 - 1, x0 + w + 7, y0 + 15, (8, 8, 14))
    rect(img, x0, y0, x0 + w + 6, y0 + 14, col)
    ntext(img, text, x0 + 3, y0 + 1, (24, 20, 37), shadow=False)

def panel(img, x0, y0, x1, y1):
    rect(img, x0 - 1, y0 - 1, x1 + 1, y1 + 1, hx('8b9bb4')); rect(img, x0, y0, x1, y1, (14, 16, 30))
    line2(img, x0 + 2, (y0 + y1) // 2, x1 - 2, (y0 + y1) // 2, hx('3a4466'), dash=2)

PHC = [hx('e43b44'), hx('feae34'), hx('0099db')]
def waves(img, x0, y0, x1, y1, phi_now, which=(0,), span=4 * math.pi, rect_env=False, beat_hit=0.0):
    """전기 물결 그래프: 오른쪽 끝이 지금(전기각 phi_now)."""
    panel(img, x0, y0, x1, y1)
    W = x1 - x0 - 6; cy = (y0 + y1) / 2; A = (y1 - y0) / 2 - 4
    xs = np.arange(W); ph = phi_now - span * (1 - xs / (W - 1))
    vals = [np.sin(ph - 2 * math.pi / 3 * k) for k in range(3)]
    for k in which:
        col = PHC[k] if not rect_env else PHC[k] * 0.45
        ys = cy - A * vals[k]
        for i in range(W - 1): line2(img, x0 + 3 + i, ys[i], x0 + 4 + i, ys[i + 1], col)
    if rect_env:
        top = np.max(vals, 0) - np.min(vals, 0)    # 선간 정류(1.5~1.73)
        ys = y1 - 4 - (top / 1.75) * (2 * A)
        for i in range(W - 1):
            line2(img, x0 + 3 + i, ys[i], x0 + 4 + i, ys[i + 1], hx('f77622'))
            line2(img, x0 + 3 + i, ys[i] - 1, x0 + 4 + i, ys[i + 1] - 1, hx('feae34'))
        ntext(img, '14V 직류', x0 + 4, y0 + 2, hx('feae34'))
    # 지금 점
    for k in which if not rect_env else []:
        yy = cy - A * vals[k][-1]; rect(img, x1 - 6, yy - 2, x1 - 1, yy + 3, hx('ffffff'))
    if beat_hit > 0:
        k0 = which[0]; yy = cy - A * vals[k0][-1] if not rect_env else ys[-1]
        star(img, x1 - 4, yy, 4 + 8 * (1 - beat_hit), hx('fee761'))

def faint_cta(img):
    """끝 구독 판을 첫 화면 배경에도 아주 흐리게(다시 볼 때도 보이게)."""
    x0, y0 = 196, 196
    rect(img, x0, y0, x0 + 44, y0 + 16, img[y0:y0 + 16, x0:x0 + 44].mean((0, 1)) * 0.5 + np.array([228, 59, 68]) * 0.22)
    ntext(img, '구독', x0 + 9, y0 + 2, tuple(int(v) for v in (img[y0 + 8, x0 + 2] * 0.4 + np.array([255, 255, 255]) * 0.35)), shadow=False)

def beat_k(cx, dur=0.16):
    return max(0.0, 1 - cx.beat_since / dur)

# ---------------- 장면 ----------------
_static = {}
def S(key, fn):
    if key not in _static: _static[key] = fn()
    return _static[key]

def render3(ms, cam):
    return render(ms, cam, MATS, bg=BG)

def draw_real(cx):
    th = theta_of(cx)
    cam = real_cam(cx)
    ms = list(S('real', lambda: bay() + crank() + housing(CLIPZ) + stator(CLIPZ) + rear_parts(None) + belt()))
    ms += rotor(th, clip=None, blur=True) + pulley(th, blur=True)
    fr = render3(ms, cam); img = fr.col
    # 회전 흐림선(풀리·크랭크), 벨트 흐름 점, B+ 전류 점
    S2, _ = cam.proj(np.array([[PUL_X1 + 0.3, 0, 0], [PUL_X1 + 1.0, CRANK_C[0], CRANK_C[1]], [0, 0, 0]]))
    t = cx.t
    for (c, r, sp) in ((S2[0], 24, 9.0), (S2[1], 58, 3.0)):
        for j in range(3):
            a0 = -t * sp * 2 * math.pi / 3 + j * 2.1
            pts = [(c[0] + r * math.cos(a0 - a), c[1] + r * 0.82 * math.sin(a0 - a)) for a in np.linspace(0, 0.9, 8)]
            for i in range(len(pts) - 1): line2(img, *pts[i], *pts[i + 1], hx('c0cbdc') if j else hx('ffffff'))
    n = len(_BP); off = (t * 23.0) % 1.0
    for i in range(0, n, 3):
        p, nr = _BP[(i + int(off * n)) % n]; q = p + nr * 0.26
        points(fr, [(PUL_X1 + 0.05, q[0], q[1])], hx('8b9bb4'), 1, depth=False)
    # 전기가 나가는 선(B+ → 배터리 쪽, 화면 오른쪽 위로)
    Sb, _ = cam.proj(np.array([B_PLUS]))
    bx, by = Sb[0]
    path = [(bx, by), (bx - 30, by + 8), (bx - 70, by + 8)]
    for i in range(len(path) - 1): line2(img, *path[i], *path[i + 1], hx('e43b44'))
    for j in range(6):
        u = (t * 1.6 + j / 6) % 1.0; L = len(path) - 1; seg = min(L - 1, int(u * L)); f = u * L - seg
        x = path[seg][0] + (path[seg + 1][0] - path[seg][0]) * f; y = path[seg][1] + (path[seg + 1][1] - path[seg][1]) * f
        rect(img, x - 1, y - 1, x + 2, y + 2, hx('feae34'))
    faint_cta(img)
    k = beat_k(cx)
    if k > 0:
        star(img, S2[0][0], S2[0][1], 5 + 10 * (1 - k), hx('fee761'))
        star(img, bx, by, 4 + 7 * (1 - k), hx('feae34'))
    if cx.seg['id'] == 'end' and cx.u < 4 * cx.beat:
        callout(img, f'풀리 {ALT_D:.0f}mm', S2[0][0], S2[0][1] - 18, 150, 200)
        callout(img, f'크랭크 {CRANK_D:.0f}mm', S2[1][0] + 20, S2[1][1] - 40, 150, 330)
    return img

def claw_under(theta, a_dir):
    """방향 a_dir(축 둘레 각, y=cos z=sin)에 가장 가까운 발톱 → (번호, N이면 True, 어긋난 각)."""
    best = None
    for k in range(12):
        a = theta + math.radians(30 * k)
        d = (a - a_dir + math.pi) % (2 * math.pi) - math.pi
        if best is None or abs(d) < abs(best[2]): best = (k, k % 2 == 0, d)
    return best

def draw_coil(cx):
    """① 축 단면(x=0에서 자름): 구리 계자 코일 → 발톱 N/S → 위 이빨의 자기장이 박마다 뒤집힘."""
    th = theta_of(cx); p = ease(seg_p(cx))
    half = 9.5 + 5.5 * p
    cam = mkcam((0, 0.6 * p, 0), 90, 14.4775, half, sy=292)
    ms = list(S('sec', lambda: stator(CLIPX) + housing(CLIPX))) + rotor(th, clip=CLIPX)
    fr = render3(ms, cam); img = fr.col
    # 코일 속 전류(단면에서 원을 따라 도는 주황 점)
    ang = np.linspace(0, 2 * math.pi, 20, endpoint=False) + cx.t * 1.3
    r = 3.05
    P = np.stack([np.full(20, 0.02), r * np.cos(ang + th), r * np.sin(ang + th)], 1)
    points(fr, P, hx('feae34'), 2, depth=False)
    # N/S 글자(단면 위 발톱마다)
    for k in range(12):
        a = th + math.radians(30 * k); Pk = np.array([[0.02, 4.35 * math.cos(a), 4.35 * math.sin(a)]])
        s2, _ = cam.proj(Pk); x, y = s2[0]
        if half < 7.5 or k % 2 == 0 or True:
            ntext(img, 'N' if k % 2 == 0 else 'S', x, y - 6, (255, 255, 255), center=True)
    # 위 이빨(a=0) 자기장 화살표 + 나침반
    kk, isN, d = claw_under(th, 0.0)
    st, _ = cam.proj(np.array([[0.02, 5.3, 0.0], [0.02, 6.2, 0.0]]))
    x0, y0 = st[0]; x1, y1 = st[1]
    col = hx('e43b44') if isN else hx('0099db')
    for o in (-1, 0, 1):
        if isN: arrow2(img, x0 + o, y0 + 6, x1 + o, y1 - 6, col, 5, 1)
        else: arrow2(img, x1 + o, y1 - 6, x0 + o, y0 + 6, col, 5, 1)
    gx, gy = x1 + 34, y1 - 4
    circle2(img, gx, gy, 10, hx('c0cbdc'), 1); rect(img, gx - 9, gy - 9, gx + 10, gy + 10, img[int(gy), int(gx)])
    circle2(img, gx, gy, 10, hx('c0cbdc'), 1)
    sgn = 1 if isN else -1
    line2(img, gx, gy, gx, gy - 8 * sgn, hx('e43b44')); line2(img, gx, gy, gx, gy + 8 * sgn, hx('ffffff'))
    k = beat_k(cx)
    if k > 0: star(img, x0, y0 - 2, 5 + 9 * (1 - k), hx('fee761'))
    sc, _ = cam.proj(np.array([[0.02, 3.05, 0.0]]))
    callout(img, '구리 코일', sc[0][0], sc[0][1], 12, 188)
    callout(img, '쇠 이빨', x0, y0, 180, 188)
    # 실제 시간 칩
    rect(img, 8, 372, 112, 388, (8, 8, 14)); rect(img, 9, 373, 111, 387, hx('3a4466'))
    ntext(img, f'실제 시간 {POLE_MS:.1f}ms', 13, 374, hx('fee761'))
    return img

def draw_stator(cx):
    """② 앞에서 본 세로 단면 위쪽 확대: 슬롯 구리 단면 속 전자가 박마다 이쪽저쪽, 아래로 발톱이 지나감. 그래프 1박 = 물결 1번."""
    th = theta_of(cx); p = ease(seg_p(cx))
    cam = mkcam((lerp(-1.2, 0.8, p), lerp(3.0, 2.0, p), 0.0), 0, 30, lerp(9.5, 12.5, p), sy=250)
    ms = list(S('stfront', lambda: stator(CLIPZ) + housing(CLIPZ))) + rotor(th, clip=None)
    fr = render3(ms, cam); img = fr.col
    phi = PAIRS * (-th)
    disp = -math.cos(phi) * 1.0
    for j, a_deg in ((0, 5.0), (35, -5.0), (34, -15.0)):
        a = math.radians(a_deg); sgn = 1 if j in (0, 34) else -1
        xs = ((np.linspace(-1.5, 1.5, 9) + disp * (1 if j != 35 else -1) + 1.5) % 3.0) - 1.5
        P = np.stack([xs, np.full(9, 5.3 * math.cos(a)), np.full(9, min(-0.05, 5.3 * math.sin(a)))], 1)
        points(fr, P, hx('2ce8f5'), 2, depth=False)
    # 지금 위를 지나는 발톱 N/S
    kk, isN, d = claw_under(th, 0.0)
    s2, _ = cam.proj(np.array([[0.0, 4.72, -0.3], [0.0, 5.3, 0.0], [-1.0, 5.3, -0.1]]))
    ntext(img, 'N' if isN else 'S', s2[0][0] + 24, s2[0][1] + 2, hx('e43b44') if isN else hx('0099db'), center=True)
    arrow2(img, s2[0][0] + 34, s2[0][1] + 8, s2[0][0] + 34, s2[0][1] - 6, hx('e43b44') if isN else hx('0099db'), 4, 1) if isN else arrow2(img, s2[0][0] + 34, s2[0][1] - 6, s2[0][0] + 34, s2[0][1] + 8, hx('0099db'), 4, 1)
    waves(img, 16, 338, 254, 394, phi, which=(0,), beat_hit=beat_k(cx))
    ntext(img, 'U상 전압', 20, 340, PHC[0])
    callout(img, '고정자 코일', s2[1][0], s2[1][1], 160, 188)
    callout(img, '전자', s2[2][0], s2[2][1], 14, 188, col=(180, 240, 250))
    k = beat_k(cx)
    if k > 0: star(img, s2[1][0], s2[1][1], 5 + 9 * (1 - k), hx('fee761'))
    return img

def draw_three(cx):
    """③ 세로 단면(옆에서, z=0에서 자름): 도면처럼 전체가 보이고 3상 물결 2개/박. 반전: 교류."""
    th = theta_of(cx); p = ease(seg_p(cx))
    cam = mkcam((lerp(-2.0, 2.4, p), 0.0, 0.0), 0, 14.4775, 17.0 - 2.0 * math.sin(math.pi * p), sy=262)
    ms = list(S('long', lambda: stator(CLIPZ) + housing(CLIPZ) + rear_parts(CLIPZ) + brushes(CLIPZ))) + rotor(th, clip=CLIPZ) + pulley(th)
    fr = render3(ms, cam); img = fr.col
    phi = PAIRS * (-th)
    # 위·아래 슬롯 단면을 지금 전류 세기로 반짝
    for k3 in range(3):
        v = math.sin(phi - 2 * math.pi / 3 * k3)
        if v > 0.85:
            for yy in (5.3, -5.3):
                s2, _ = cam.proj(np.array([[0.0, yy, 0.0]]))
                rect(img, s2[0][0] - 9 + 6 * k3, s2[0][1] - 2, s2[0][0] - 5 + 6 * k3, s2[0][1] + 2, PHC[k3])
    waves(img, 16, 338, 254, 394, phi, which=(0, 1, 2), beat_hit=beat_k(cx))
    ntext(img, 'U', 20, 340, PHC[0]); ntext(img, 'V', 30, 340, PHC[1]); ntext(img, 'W', 40, 340, PHC[2])
    st, _ = cam.proj(np.array([[ST_L / 2 + 0.6, 5.5, 0.0], [0.0, 3.0, 0.0]]))
    callout(img, '3상 코일', st[0][0], st[0][1], 180, 188)
    callout(img, '회전자', st[1][0], st[1][1], 14, 188)
    if 3 * cx.beat <= cx.u < 5 * cx.beat:    # 반전 순간: 0선 넘는 곳 빨간 표시
        rect(img, 130, 340, 254, 352, (14, 16, 30)); ntext(img, '+ - + - 교류!', 134, 341, hx('ff0044'))
    return img

def conducting(phi):
    v = [math.sin(phi - 2 * math.pi / 3 * k) for k in range(3)]
    return int(np.argmax(v)), int(np.argmin(v))

def draw_diode(cx):
    """④ 뒤에서(커버 뗌): 말굽판 다이오드 6개가 전기각 따라 둘씩 열림 → B+."""
    th = theta_of(cx); p = ease(seg_p(cx))
    cam = mkcam((-6.5, lerp(0.6, -1.0, p), lerp(-0.8, 0.6, p)), -90, 14.4775, 15.0 - 2.0 * p, sy=272)
    ms = list(S('rear', lambda: housing(None) + rear_parts(None) + brushes(None))) + rotor(th, clip=None) + stator(None)[:1]
    fr = render3(ms, cam); img = fr.col
    phi = PAIRS * (-th)
    hi, lo = conducting(phi)
    Pd = np.array([diode_pos(k, 0) for k in range(3)] + [diode_pos(k, 1) for k in range(3)] + [B_PLUS])
    s2, _ = cam.proj(Pd)
    for k in range(6):
        on = (k < 3 and k == hi) or (k >= 3 and k - 3 == lo)
        x, y = s2[k]
        if on:
            m = disc_mask(img.shape[0], img.shape[1], x, y, 5); img[m] = hx('fee761')
        circle2(img, x, y, 7, hx('fee761') if on else hx('8b9bb4'), 2 if on else 1)
        ntext(img, f'{"+" if k < 3 else "-"}', x + 7, y - 12, hx('fee761') if on else hx('8b9bb4'))
        if on:
            tx, ty = (s2[6] if k < 3 else (x - 30, y + 20))
            chevrons(img, x, y, tx, ty, cx.t, hx('feae34') if k < 3 else hx('0099db'))
    waves(img, 16, 338, 254, 394, phi, which=(0, 1, 2), rect_env=True)
    k = beat_k(cx)
    if k > 0:
        x, y = s2[hi]; star(img, x, y, 5 + 9 * (1 - k), hx('fee761'))
    callout(img, '다이오드', s2[hi][0], s2[hi][1], 14, 212)
    callout(img, 'B+ 단자', s2[6][0], s2[6][1], 14, 296)
    # 겪어 본 사실 칩
    rect(img, 74, 186, 266, 202, (8, 8, 14)); rect(img, 75, 187, 265, 201, hx('68386c'))
    ntext(img, '라디오 윙~ = 다이오드 고장', 79, 188, hx('ffffff'))
    return img

def draw_reg(cx):
    """⑤ 뒤 위쪽 3/4(조절기 반 뗌): 브러시 → 슬립링, 전압계 14V 고정, 자석 전기 켜고 끄기."""
    th = theta_of(cx); p = ease(seg_p(cx))
    cam = mkcam((lerp(-6.2, -4.0, p), lerp(2.6, 1.0, p), 0.0), -45, 30, 11.0 + 5.0 * p, sy=262)
    ms = list(S('regv', lambda: housing(CLIPZ) + rear_parts(CLIPZ) + brushes(CLIPZ) + stator(CLIPZ)[:1])) + rotor(th, clip=None)
    fr = render3(ms, cam); img = fr.col
    # 자석 전기(조절기가 빠르게 켜고 끔: 16분음표마다, 켜진 비율은 박마다 달라짐)
    q = int(cx.t / (cx.beat / 4)); duty = [0.75, 0.5, 0.75, 0.25][cx.beat_idx % 4]
    on = ((cx.t / (cx.beat / 4)) % 1.0) < duty
    s2, _ = cam.proj(np.array([[RING_X[0], R_RING + 1.0, 0.0], [RING_X[0], R_RING, 0.0], [-6.1, 3.3, 0.0]]))
    if on:
        chevrons(img, s2[2][0], s2[2][1], s2[0][0], s2[0][1], cx.t, hx('feae34'))
        chevrons(img, s2[0][0], s2[0][1], s2[1][0], s2[1][1], cx.t, hx('feae34'))
    # 전압계(바늘이 14.4V 근처에서 조금만 흔들림)
    gx, gy, R = 214, 372, 26
    rect(img, gx - R - 4, gy - R - 4, gx + R + 5, gy + 10, (8, 8, 14)); rect(img, gx - R - 3, gy - R - 3, gx + R + 4, gy + 9, (20, 22, 40))
    for v in range(10, 17):
        a = math.pi * (1 - (v - 10) / 6.0)
        line2(img, gx + (R - 4) * math.cos(a), gy - (R - 4) * math.sin(a), gx + R * math.cos(a), gy - R * math.sin(a), hx('e43b44') if v in (13, 14) else hx('c0cbdc'))
    vnow = 14.4 + 0.12 * math.sin(cx.t * 7.0) * (1 if on else -1)
    a = math.pi * (1 - (vnow - 10) / 6.0)
    line2(img, gx, gy, gx + (R - 6) * math.cos(a), gy - (R - 6) * math.sin(a), hx('ffffff'))
    ntext(img, f'{vnow:.1f}V', gx, gy - 12, hx('fee761'), center=True)
    # 자석 전기 막대
    rect(img, 14, 360, 150, 374, (8, 8, 14)); rect(img, 15, 361, 15 + int(134 * duty), 373, hx('feae34') if on else hx('733e39'))
    ntext(img, '자석 전기', 16, 376, hx('c0cbdc'))
    k = beat_k(cx)
    if k > 0: star(img, s2[1][0], s2[1][1], 5 + 9 * (1 - k), hx('fee761'))
    callout(img, '조절기', s2[2][0], s2[2][1], 190, 188)
    callout(img, '브러시', s2[0][0], s2[0][1], 14, 188)
    rect(img, 8, 300, 200, 316, (8, 8, 14)); rect(img, 9, 301, 199, 315, hx('68386c'))
    ntext(img, '배터리 경고등 = 충전 고장', 13, 302, hx('ffffff'))
    return img

def draw3(cx):
    sid = cx.seg['id']
    if sid in ('real', 'end'): return draw_real(cx)
    return {'coil': draw_coil, 'stator': draw_stator, 'three': draw_three, 'diode': draw_diode, 'reg': draw_reg}[sid](cx)

# ---------------- 위쪽 계기판·장 제목(최종 해상도, 코어 compose 뒤) ----------------
SEG_IDS = [s['id'] for s in SEGMENTS]
def rpm_shown(i): return ALT_RPM if SEGMENTS[i]['id'] in ('real', 'end') else SHOW_RPM[i - 1]
def notch(i): return 6 if SEGMENTS[i]['id'] in ('real', 'end') else i
def g(nx, ny): return 45 + nx, 40 + ny          # 장면 원본 칸 → 1/3 격자

def overlay(img, cx, s, i, u, loop):
    im = Image.new('RGBA', (360, 640), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.fontmode = '1'
    F = dp3_core.pfont(11, True); F2 = dp3_core.pfont(11, False)
    tl = lambda t, f=F: d.textlength(t, font=f)
    beat = cx.beat; age = u
    # 가운데 속도 칩(코어의 속도 글 위에 덮어 그림)
    chip_t = s['label']; pop = (0 < i < len(SEGMENTS) - 1) and age < 0.3 and not loop
    if pop: chip_t = '2배 빨리!' if i > 1 else s['label'] + '!'   # 실제 속도 → 첫 느린 장은 '느리게'
    if SEGMENTS[i]['id'] == 'end' and age < 0.3: chip_t = '실제 속도!'
    w = tl(chip_t); cxg = 515 / 3; y0, y1 = 76, 92
    grow = 2 if (age < 0.3 and i > 0) else 0
    x0, x1 = cxg - w / 2 - 6 - grow, cxg + w / 2 + 6 + grow
    d.rectangle([x0 - 1, y0 - 1 - grow, x1 + 1, y1 + 1 + grow], fill=(8, 6, 14, 255))
    d.rectangle([x0, y0 - grow, x1, y1 + grow], fill=(247, 118, 34, 255) if pop or age < 0.3 and i > 0 else (36, 20, 10, 255), outline=(247, 118, 34, 255))
    d.text((cxg - w / 2 + 1, y0 + 2), chip_t, font=F, fill=(5, 6, 12, 255))
    d.text((cxg - w / 2, y0 + 1), chip_t, font=F, fill=(24, 20, 37, 255) if (pop or (age < 0.3 and i > 0)) else (254, 174, 52, 255))
    # 왼쪽 막대 계기(한 단계에 한 칸)
    n_on = notch(i); bl = beat_k(cx, 0.2) > 0
    for k in range(6):
        nx0 = 50 + k * 13; on = k < n_on
        cur = (k == n_on - 1)
        col = (247, 118, 34, 255) if on else (40, 44, 70, 255)
        if cur and bl: col = (254, 231, 97, 255)
        d.rectangle([nx0 - 1, 79, nx0 + 10, 90], fill=(8, 6, 14, 255)); d.rectangle([nx0, 80, nx0 + 9, 89], fill=col)
    # 오른쪽 숫자(돌아가는 숫자: 바뀌면 위로 밀려 올라감)
    rx = x1 + 6
    if i == 0 and not loop:
        k = min(1.0, age / 1.5); val = int(round(ALT_RPM * (1 - (1 - k) ** 3) / 10) * 10)
        txt_new, txt_old, roll = f'{val:,}rpm', None, 1.0
    elif loop:
        txt_new, txt_old, roll = f'{ALT_RPM:,.0f}rpm', None, 1.0
    else:
        def fmt(v): return f'{v:,.0f}rpm'
        txt_new = fmt(rpm_shown(i)); txt_old = fmt(rpm_shown(i - 1)); roll = min(1.0, age / 0.25)
    box = Image.new('RGBA', (int(max(tl(txt_new), tl(txt_old) if txt_old else 0)) + 4, 14), (0, 0, 0, 0)); db = ImageDraw.Draw(box); db.fontmode = '1'
    e = roll * roll * (3 - 2 * roll)
    if txt_old and roll < 1: db.text((1, 1 - int(13 * e)), txt_old, font=F, fill=(255, 255, 255, 255))
    db.text((1, 1 + int(13 * (1 - e))), txt_new, font=F, fill=(255, 255, 255, 255))
    d.rectangle([rx - 2, y0 - 1, rx + box.width + 1, y1 + 1], fill=(8, 6, 14, 255))
    im.alpha_composite(box, (int(rx), y0 + 1))
    # 장 제목(동그라미 번호 + 질문 + 빨간 답)
    if s.get('q') and not (SEGMENTS[i]['id'] == 'end' and u >= 4 * beat) and not loop:
        num = i if SEGMENTS[i]['id'] != 'end' else 6
        by = 193; slide = int(max(0, 1 - age / 0.25) * -30)
        qw = tl(s['q']); aw = tl('→ ' + s['a'], F2)
        bw = int(max(qw, aw)) + 30
        d.rectangle([50 + slide - 1, by - 1, 50 + slide + bw + 1, by + 30], fill=(8, 6, 14, 230))
        d.rectangle([50 + slide, by, 50 + slide + 2, by + 29], fill=(247, 118, 34, 255))
        d.ellipse([55 + slide, by + 2, 69 + slide, by + 16], fill=(254, 231, 97, 255), outline=(8, 6, 14, 255))
        d.text((59 + slide, by + 3), str(num), font=F, fill=(24, 20, 37, 255))
        d.text((73 + slide, by + 3), s['q'], font=F, fill=(255, 255, 255, 255))
        if age >= 2 * beat or SEGMENTS[i]['id'] == 'end':
            d.text((57 + slide, by + 17), '→ ' + s['a'], font=F2, fill=(255, 64, 80, 255))
    a = np.asarray(im)
    ys, xs = np.nonzero(a[..., 3] > 110)
    if len(ys) == 0: return img
    gy0, gy1, gx0, gx1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    sub = a[gy0:gy1, gx0:gx1]; m = (sub[..., 3] > 110).repeat(3, 0).repeat(3, 1)
    col = sub[..., :3].repeat(3, 0).repeat(3, 1)
    al = (sub[..., 3:4] / 255.0).repeat(3, 0).repeat(3, 1)
    reg = img[gy0 * 3:gy1 * 3, gx0 * 3:gx1 * 3].astype(float)
    reg = np.where(m[..., None], reg * (1 - al) + col * al, reg)
    out = img.copy(); out[gy0 * 3:gy1 * 3, gx0 * 3:gx1 * 3] = np.clip(reg, 0, 255).astype(np.uint8)
    return out

# ---------------- 소리: 회전음(속도 따라 음높이) + 박마다 쇳소리 ----------------
def extra_audio(ep, a):
    SR = chip.SR; n = len(a); t = np.arange(n) / SR
    out = np.zeros(n)
    base = 185.0
    f = np.zeros(n); am = np.zeros(n)
    for k, s in enumerate(ep.segs):
        m = (t >= s['t0']) & (t < s['t1'] + (1 if k == len(ep.segs) - 1 else 0))
        if s['id'] in ('real', 'end'): fr = base * 2 ** ((6 * 5 + 12) / 12); rate = 0.0
        else:
            fr = base * 2 ** (6 * (k - 1) / 12); rate = min(24.0, POLES / (LADDER[k - 1] * ep.beat))
        f[m] = fr; am[m] = rate
    # 장 경계에서 0.15초 동안 음높이 미끄러짐
    kern = int(0.15 * SR); f = np.convolve(np.pad(f, (kern, kern), mode='edge'), np.ones(kern) / kern, 'same')[kern:kern + n]
    ph = 2 * np.pi * np.cumsum(f) / SR
    wh = 0.6 * np.sin(ph) + 0.25 * np.sign(np.sin(2 * ph)) * 0.5 + 0.15 * np.sin(3 * ph)
    trem = np.where(am > 0, 0.65 + 0.35 * np.cos(2 * np.pi * np.cumsum(am) / SR), 1.0)
    real = np.isin(np.array([ep.seg_at(x)[1]['id'] for x in t[::441]]).repeat(441)[:n], ['real', 'end'])
    hiss = np.random.default_rng(3).standard_normal(n) * 0.18 * real
    out += (wh * trem) * 0.11 + hiss * 0.12
    # 박마다 쇳소리(틱), 마디 첫 박은 금속 '탕'
    def add(sig, t0, gain):
        i0 = int(t0 * SR); seg = out[i0:i0 + len(sig)]; seg += sig[:len(seg)] * gain
    for b in np.arange(0, ep.dur - 1e-6, ep.beat):
        bi = int(round(b / ep.beat)); nn = int(0.09 * SR); tt = np.arange(nn) / SR
        tink = np.sin(2 * np.pi * 2650 * tt) * np.exp(-tt / 0.018) + 0.5 * np.sin(2 * np.pi * 3970 * tt) * np.exp(-tt / 0.01)
        add(tink, b, 0.22 if bi % 4 else 0.3)
        if bi % 4 == 0:
            nn2 = int(0.25 * SR); t2 = np.arange(nn2) / SR
            clang = (np.sin(2 * np.pi * 620 * t2) + 0.6 * np.sin(2 * np.pi * 1490 * t2) + 0.3 * np.sin(2 * np.pi * 2210 * t2)) * np.exp(-t2 / 0.07)
            add(clang, b, 0.2)
    # 장 바뀔 때 휙
    for s in ep.segs[1:]:
        nn = int(0.35 * SR); nz = np.random.default_rng(int(s['t0'] * 10)).standard_normal(nn) * np.sin(np.linspace(0, np.pi, nn)) ** 2
        add(nz * 0.5, max(0, s['t0'] - 0.2), 0.25)
    mix = a + out.astype(np.float32)
    mix = np.tanh(mix * 1.1); mix = mix / max(1e-6, np.abs(mix).max()) * 0.85
    return mix.astype(np.float32)

# ---------------- 코어에 붙이기(파일은 안 고침, 이 편을 그릴 때만 작동) ----------------
_THIS = sys.modules[__name__]
if not getattr(dp3_core.Episode3, '_alt_patched', False):
    _orig_compose = dp3_core.Episode3.compose
    def _compose(self, nat, cx, s, i, u, loop):
        img = _orig_compose(self, nat, cx, s, i, u, loop)
        hook = getattr(self.m, 'overlay', None)
        return hook(img, cx, s, i, u, loop) if hook else img
    dp3_core.Episode3.compose = _compose
    _orig_music = dp_core.Episode.music
    def _music(self):
        a = _orig_music(self); hook = getattr(self.m, 'extra_audio', None)
        return hook(self, a) if hook else a
    dp_core.Episode.music = _music
    dp3_core.Episode3._alt_patched = True
