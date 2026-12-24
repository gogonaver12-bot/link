"""원리 #53 시동 모터(스타터) — 2세대 3D 도트, 속도 사다리(2h).
실제 비율(1단위 = 10mm). 직결식(감속기 없는) 프리인게이지드 스타터로 가정:
피니언 이빨 9개 : 링 기어 162개 = 18배(교재 예 9:166 ≈ 18:1, 범위 15~20:1), 톱니 크기 12DP(모듈 2.117mm) 가정
→ 피니언 피치 지름 19.05mm, 링 기어 342.9mm, 축 사이 181mm. 모터 몸통 76mm·전기자 54mm·정류자 32mm·솔레노이드 50mm(가정).
엔진을 약 200rpm으로 돌림(교재) → 모터 3,600rpm = 1초에 60바퀴. 전류 약 200A(가정, 출처 범위 200A~).
피니언 전진 12mm·맞물림 약 25ms(가정). 곡 88bpm(1박 0.682초) 14마디.
속도 사다리: 실제 → 655배 느리게 → 327 → 164 → 82 → 41 → 실제. 매 장 2배 빨라지고 부품은 안(솔레노이드)→밖(엔진).
코어(dp3_core)는 안 고침: 이 모듈이 불러졌을 때만 compose 뒤에 위쪽 속도 계기판·장 제목을 덧그리고, 음악에 시동 소리를 더함."""
import numpy as np, math, sys, os
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE)
from pix3d import *
from lab3d import MATS as _LM, BG, hx, ease, lerp, hash01, arrow2, chevrons
from PIL import Image, ImageDraw
import dp3_core, dp_core, chip

ENGINE3 = True
WATERMARK = True
TEXT_PLATE = True
HIDE_CORE_SPEED = True   # 위 계기판 칩이 속도 글을 대신함(겹침 방지)
NEXT_TEXT = '다음 원리: 로켓 엔진은 어떻게 연료를 밀어 넣을까?'
SCENE_Y = 120
LOOP_MODE = 'cycle'

# ---------------- 실제 숫자(모두 여기서 계산) ----------------
ZP, ZR = 9, 162                              # 이빨 수
RATIO = ZR / ZP                              # 18
CRANK_RPM = 200                              # 시동 때 엔진 회전
MOTOR_RPM = CRANK_RPM * RATIO                # 3600
REV_S = MOTOR_RPM / 60                       # 60 바퀴/초
MESH = REV_S * ZP                            # 540 이빨/초
IDLE_RPM = 800                               # 깨어난 엔진 공회전(가정)
OVER_RPM = IDLE_RPM * RATIO                  # 14400: 계속 물려 있으면 모터가 끌려갈 속도
AMP = 200; VOLT = 12; LAMP_W = 55
BULBS = AMP * VOLT / LAMP_W                  # 43.6 → 전조등 약 44개
MOD_MM = 25.4 / 12                           # 12DP = 모듈 2.117mm
PIN_D = ZP * MOD_MM; RING_D = ZR * MOD_MM    # 19.05, 342.9
TRAVEL_MM = 12.0
BPM = 88.0; BEAT = 60 / BPM
REAL_PERIOD = 1 / REV_S                      # 한 사이클 = 모터 한 바퀴(16.7ms)
CYCLE_BEATS = 1
LADDER = [16, 8, 4, 2, 1]                    # 한 바퀴에 걸리는 박 수(매 장 2배 빨라짐)
RATIOS = [s * BEAT / REAL_PERIOD for s in LADDER]          # 655, 327, 164, 82, 41
SHOW_RPM = [0, 0] + [MOTOR_RPM / r for r in RATIOS[2:]]    # 화면 속 모터: 0, 0, 22, 44, 88
def slowlab(r): return f'{r:,.0f}배 느리게'
T1_MS = 8 * BEAT / RATIOS[0] * 1000          # 1장이 보여 주는 실제 시간 8.3ms
T2_MS = 8 * BEAT / RATIOS[1] * 1000          # 2장 16.7ms
ENG_MS = T1_MS + T2_MS                       # 25ms: 버튼 → 톱니 물림 → 큰 전류
N_ROLL = 5

SEGMENTS = [
    dict(id='real', bars=1, label='실제 속도', slow=REAL_PERIOD / BEAT, ch=6,
         caps=[(0, '시동 버튼 꾹', f'1초 {REV_S:.0f}바퀴', f'Push start: {REV_S:.0f} turns a second'),
               (2, '엔진은 어떻게', '깨어날까?', 'How does the engine wake up?')]),
    dict(id='sol', bars=2, slow=LADDER[0], label=slowlab(RATIOS[0]), ch=1, q='누가 먼저 움직일까?', a='모터가 아니라 전자석',
         caps=[(0, '버튼을 누르면', '작은 전기가 출발', 'A small current sets off'), (1, '도착한 곳은', '구리 코일', 'It reaches a copper coil'),
               (2, '코일이 순식간에', '전자석이 돼', 'The coil becomes a magnet'), (3, '쇠막대를', '안으로 끌어당겨', 'It pulls an iron plunger in'),
               (4, '이게 바로', '솔레노이드', 'This is the solenoid'), (5, '쇠막대 끝엔', '지렛대가 걸려', 'A lever hangs on the plunger'),
               (6, '위를 당기면', '아래는 밀려', 'Pull the top, the bottom pushes'), (7, '실제로는', f'{T1_MS:.0f}ms 사이 일', f'Really: within {T1_MS:.0f} ms')]),
    dict(id='pin', bars=2, slow=LADDER[1], label=slowlab(RATIOS[1]), ch=2, q='톱니는 어떻게 물릴까?', a='작은 톱니가 밀려 들어가',
         caps=[(0, '지렛대가 미는 건', '작은 톱니바퀴', 'The lever pushes a small gear'), (1, f'이빨 {ZP}개짜리', '피니언', f'The {ZP}-tooth pinion'),
               (2, '비틀린 홈을 타고', '돌면서 전진', 'It twists forward on a helix'), (3, '큰 톱니 사이로', '쏙 들어가', 'It slips between the big teeth'),
               (4, '먼저 물리고', '그다음에 돌아', 'Mesh first, spin second'), (5, '쇠막대 뒤쪽이', '구리판을 밀어', 'The plunger pushes a copper disc'),
               (6, '탁! 붙는 순간', '큰 전기가 흘러', 'Click: the big current flows'), (7, '이제 모터가', '돌기 시작해', 'Now the motor turns')]),
    dict(id='motor', bars=2, slow=LADDER[2], label=slowlab(RATIOS[2]), ch=3, q='무엇이 돌릴까?', a=f'전류 약 {AMP}A의 자석 힘',
         caps=[(0, '모터 속을', '잘라 보면', 'Slice the motor open'), (1, '바깥엔 자석 극 4개', 'N S N S', 'Four poles: N S N S'),
               (2, '가운데 구리선에', '전류가 흘러', 'Current runs in the copper'), (3, '자석 옆 전류는', '옆으로 밀려', 'Current near a magnet gets pushed'),
               (4, '극을 지날 때마다', '전류를 뒤집어', 'It flips at every pole'), (5, '뒤집는 건', '브러시와 정류자', 'Brushes and commutator do it'),
               (6, f'전류는 약 {AMP}A', f'전조등 {BULBS:.0f}개 몫', f'About {AMP} A: {BULBS:.0f} headlights'), (7, '그래서 이 전선이', '차에서 제일 굵어', 'So this cable is the thickest')]),
    dict(id='gear', bars=2, slow=LADDER[3], label=slowlab(RATIOS[3]), ch=4, q='작은 모터가 엔진을?', a=f'톱니 {ZP}:{ZR} = 힘 {RATIO:.0f}배',
         caps=[(0, '작은 모터가', '무거운 엔진을?', 'A small motor, a heavy engine?'), (1, f'작은 톱니 {ZP}개', f'큰 톱니 {ZR}개', f'{ZP} teeth against {ZR}'),
               (2, f'모터 {RATIO:.0f}바퀴에', '엔진 1바퀴', f'{RATIO:.0f} motor turns = 1 engine turn'), (3, '느려진 만큼', f'힘은 {RATIO:.0f}배', f'Slower, but {RATIO:.0f}x the twist'),
               (4, f'모터 {MOTOR_RPM:,.0f}rpm', f'엔진 {CRANK_RPM}rpm', f'{MOTOR_RPM:,.0f} rpm in, {CRANK_RPM} rpm out'), (5, '1초에 이빨', f'{MESH:.0f}개가 물려', f'{MESH:.0f} teeth mesh a second'),
               (6, '큰 바퀴가 돌면', '피스톤이 움직여', 'The big wheel moves the pistons'), (7, '불이 붙으면', '엔진이 깨어나', 'Ignition: the engine wakes')]),
    dict(id='clutch1', bars=2, slow=LADDER[4], label=slowlab(RATIOS[4]), ch=5, q='엔진이 깨어나면?', a='클러치가 헛돌아 모터를 지켜',
         caps=[(0, '톱니 뒤 통 속엔', f'롤러 {N_ROLL}개', f'Behind the gear: {N_ROLL} rollers'), (1, '모터가 밀 땐', '롤러가 꽉 껴', 'Driving: the rollers wedge'),
               (2, '반전!', '엔진이 깨어났어', 'Twist: the engine fires'), (3, f'엔진 {IDLE_RPM}rpm', '모터보다 빨라', f'{IDLE_RPM} rpm: faster than the motor'),
               (4, '그대로 물리면', f'모터 {OVER_RPM:,.0f}rpm', f'Still locked: {OVER_RPM:,.0f} rpm'), (5, '모터가', '망가져', 'The motor would be wrecked'),
               (6, '그래서 롤러가', '스르륵 풀려', 'So the rollers let go'), (7, '톱니만 헛돌고', '모터는 무사해', 'Only the pinion freewheels')]),
    dict(id='clutch2', bars=1, slow=LADDER[4], label=slowlab(RATIOS[4]), ch=5, q='엔진이 깨어나면?', a='클러치가 헛돌아 모터를 지켜', keep=True,
         caps=[(0, '버튼에서 손 떼면', '전자석이 꺼져', 'Let go: the magnet switches off'), (1, '스프링이', '쇠막대를 밀어', 'A spring pushes the plunger'),
               (2, '톱니가 쏙', '빠져나와', 'The pinion backs out'), (3, '시동 모터는', '다시 잠들어', 'The starter sleeps again')]),
    dict(id='end', bars=2, label='실제 속도', slow=REAL_PERIOD / BEAT, ch=6, q='시동 한 번에 일어난 일', a=f'약 {ENG_MS:.0f}ms 만에 물리고 돈다',
         caps=[(0, '버튼 한 번에', f'약 {ENG_MS:.0f}ms', f'One push: about {ENG_MS:.0f} ms'), (1, '전자석이 톱니 밀고', f'모터 1초 {REV_S:.0f}바퀴', f'Magnet shoves, motor spins {REV_S:.0f}/s'),
               (2, f'톱니가 힘 {RATIO:.0f}배로', '엔진을 돌려', f'Gears give {RATIO:.0f}x the twist'), (3, '엔진을 깨우는 건', '작은 시동 모터', 'A small starter wakes the engine')]),
]
SFX = {'*': []}   # 효과음은 아래 extra_audio에서 박·회전 속도에 맞춰 직접 합성

# ---------------- 재료 ----------------
MATS = dict(_LM)
MATS['poleN'] = ramp('1a1016', '2e1a22', '4a2830', '6e3a40', '9a5a58', 'e8b0a0')
MATS['poleS'] = ramp('10141e', '1a2234', '263450', '384c70', '5a74a0', 'b4ccec')
MATS['lam'] = ramp('14161e', '22262e', '343a46', '4c5464', '6c7688', 'c0c8d8')
MATS['carbon'] = ramp('0e0e12', '18181e', '24242c', '34343e', '4a4a56', '7a7a88')
MATS['blk'] = ramp('0a0a10', '15151c', '202028', '2c2c36', '3e3e4a', '62627a')
MATS['bay'] = ramp('0c1020', '121a30', '1a2442', '222e54', '2e3c6a', '3a4a80')
MATS['paint'] = ramp('0c1414', '142424', '1e3a38', '2a5450', '3c746c', '8cc8b8')
MATS['_shiny'] = set(_LM['_shiny']) | {'copper'}

def AX(): return Rz(-math.pi / 2)     # lathe의 y축 → +x축(모터 축)

# ---------------- 치수(단위 10mm) ----------------
MOD = MOD_MM / 10
RP_PIT, RP_TIP, RP_ROOT = PIN_D / 20, PIN_D / 20 + MOD, PIN_D / 20 - 1.2 * MOD
RR_PIT, RR_TIP, RR_ROOT = RING_D / 20, RING_D / 20 + MOD, RING_D / 20 - 1.2 * MOD
CD = RP_PIT + RR_PIT                         # 축 사이 18.1
S_MAX = TRAVEL_MM / 10                       # 1.2
PIN_X0, PIN_L = 3.4, 1.6
RING_X0, RING_X1 = 5.25, 6.45
GAPX = RING_X0 - (PIN_X0 + PIN_L)            # 쉬는 틈 0.25(2.5mm)
YS = 6.2                                     # 솔레노이드 축 높이
R_ARM, ARM_X0, ARM_X1 = 2.7, -5.6, -0.2
R_COM, COM_X0, COM_X1 = 1.6, -8.0, -6.3
R_SH = 0.55
YOKE_RO, YOKE_RI, YOKE_X0, YOKE_X1 = 3.8, 3.42, -9.0, 0.6
SOL_X0, SOL_X1 = -4.6, 2.2
PL_X0, PL_L = 0.35, 3.1                      # 플런저(쉬는 자리 왼쪽 끝, 길이)
CORE_X1 = PL_X0 - S_MAX                      # 고정 철심 오른쪽 끝(틈 12mm)
STUD_X = -6.25                                # 단자 머리 앞면(구리판이 닿는 곳)
TWIST = math.radians(24)                     # 비틀린 홈을 타고 전진하며 도는 각(가정)

def s_of(rho):
    """맞물림 진행(실제 시간 비율 0~1) → 전진 거리. 자석 힘은 틈이 줄수록 세져서 점점 빨라짐."""
    k = min(1.0, max(0.0, (rho - 0.08) / 0.82))
    return S_MAX * k ** 1.5
RHO_C = 1 / 3 + 0.75 * 2 / 3                 # 2장 6박째에 접점이 붙음
G_C = s_of(RHO_C)                            # 접점 틈(그때까지 간 거리)

def prism(poly, x0, x1, mat, center=None, **kw):
    """(y,z) 다각형(+x에서 볼 때 시계 반대)을 x0~x1로 밀어낸 닫힌 물체. 뚜껑은 중심에서 부채꼴."""
    P = np.asarray(poly, float); n = len(P)
    c = P.mean(0) if center is None else np.asarray(center, float)
    V = [(x0, p[0], p[1]) for p in P] + [(x1, p[0], p[1]) for p in P] + [(x0, c[0], c[1]), (x1, c[0], c[1])]
    F = []
    for i in range(n):
        j = (i + 1) % n
        F += [(i, j, n + j), (i, n + j, n + i), (2 * n + 1, n + i, n + j), (2 * n, j, i)]
    return Mesh(np.array(V), F, mat, **kw)

def arc_pts(r0, r1, a0, a1, n=8):
    out = [(r1 * math.cos(a), r1 * math.sin(a)) for a in np.linspace(a0, a1, n)]
    inn = [(r0 * math.cos(a), r0 * math.sin(a)) for a in np.linspace(a1, a0, n)]
    return out + inn

def gear_poly(n, r_root, r_tip, phase):
    P = []; p = 2 * math.pi / n
    for k in range(n):
        c = phase + k * p
        for (da, r) in ((-0.27, r_root), (-0.15, r_tip), (0.15, r_tip), (0.27, r_root)):
            P.append((r * math.cos(c + da * p), r * math.sin(c + da * p)))
    return P
_PIN_POLY = gear_poly(ZP, RP_ROOT, RP_TIP, math.pi)                 # θ=0일 때 이빨 하나가 아래(-y, 링 기어 쪽)
_RING_POLY = gear_poly(ZR, RR_ROOT, RR_TIP, math.pi / ZR)           # 위(+y)에 이빨 사이 골

# ---------------- 부품 ----------------
POLE_A = [0, 90, 180, 270]          # 위부터 N S N S (각도: y=cos, z=sin)
def motor_static(clip=None, nose=True, strips=True):
    ms = []
    ms.append(tube(YOKE_RO, YOKE_RI, YOKE_X1 - YOKE_X0, 28, 'paint', y0=YOKE_X0, clip=clip, cap='cut', oid=10).xf(AX()))
    for k, a in enumerate(POLE_A):
        a = math.radians(a); mat = 'poleN' if k % 2 == 0 else 'poleS'
        ms.append(prism(arc_pts(R_ARM + 0.08, YOKE_RI, a - 0.5, a + 0.5), ARM_X0 + 0.1, ARM_X1 - 0.1, mat, clip=clip, cap='red' if k % 2 == 0 else 'blue', oid=11 + k % 2))
        for sg in ((-1, 1) if strips else ()):
            ms.append(prism(arc_pts(R_ARM + 0.42, YOKE_RI - 0.04, a + sg * 0.62 - 0.11, a + sg * 0.62 + 0.11, 4), ARM_X0 - 0.3, ARM_X1 + 0.3, 'copper', clip=clip, cap='copper', oid=13))
    # 뒤 뚜껑 + 브러시 4개
    ms.append(lathe([(0.9, -9.9), (3.2, -9.9), (YOKE_RO, -9.3), (YOKE_RO, YOKE_X0), (YOKE_RI, YOKE_X0), (YOKE_RI - 0.3, -9.45), (0.9, -9.45), (0.9, -9.9)], 24, 'alu', close=False, clip=clip, cap='cut', oid=14).xf(AX()))
    for a in POLE_A:
        ms.append(box(1.1, 1.0, 0.62, 'carbon', clip=clip, cap='dark', oid=15).xf(chain(Rx(math.radians(a + 45)), T(-7.15, R_COM + 0.5, 0))))
        ms.append(box(1.3, 0.5, 0.86, 'brass', clip=clip, cap='brass', oid=16).xf(chain(Rx(math.radians(a + 45)), T(-7.15, R_COM + 1.25, 0))))
    if nose:
        prof = [(YOKE_RO, YOKE_X1), (YOKE_RO, 1.5), (2.95, 2.5), (2.75, 6.7), (1.3, 7.1), (1.3, 7.8), (R_SH + 0.04, 7.8), (R_SH + 0.04, 6.95), (1.0, 6.8), (2.4, 6.4), (2.55, 2.6), (YOKE_RI, 1.3), (YOKE_RI, YOKE_X1), (YOKE_RO, YOKE_X1)]
        ms.append(lathe(prof, 24, 'alu', a0=math.radians(62), a1=math.radians(298), close=False, clip=clip, cap='cut', oid=17).xf(AX()))
        ms.append(tube(4.7, YOKE_RO, 0.5, 24, 'alu2', y0=YOKE_X1, clip=clip, cap='cut', oid=18).xf(AX()))            # 엔진에 붙는 턱
    # 솔레노이드: 통 + 코일 + 고정 철심 + 뒤 뚜껑 + 단자 2개
    ms.append(tube(2.5, 2.25, SOL_X1 - SOL_X0, 24, 'steel', y0=SOL_X0, clip=clip, cap='steel', oid=20).xf(chain(T(0, YS, 0), AX())))
    ms.append(tube(2.2, 1.3, 5.9, 24, 'copper', y0=SOL_X0 + 0.35, clip=clip, cap='copper', oid=21, pattern=lambda P: np.where((P[:, 0] * 4) % 1 < 0.3, -1, 0)).xf(chain(T(0, YS, 0), AX())))
    ms.append(tube(1.15, 0.32, CORE_X1 - SOL_X0, 16, 'iron', y0=SOL_X0, clip=clip, cap='iron', oid=22).xf(chain(T(0, YS, 0), AX())))
    ms.append(lathe([(0.5, -7.4), (2.3, -7.4), (2.5, -7.0), (2.5, SOL_X0), (2.25, SOL_X0), (2.2, -7.0), (0.5, -7.0), (0.5, -7.4)], 20, 'blk', close=False, clip=clip, cap='dark', oid=23).xf(chain(T(0, YS, 0), AX())))
    for sg in (1, -1):
        ms.append(cyl(0.36, 2.0, 8, 'brass', y0=-8.4, clip=clip, cap='brass', oid=24).xf(chain(T(0, YS + sg * 1.25, 0), AX())))
        ms.append(cyl(0.62, 0.22, 8, 'brass', y0=STUD_X - 0.22, clip=clip, cap='brass', oid=24).xf(chain(T(0, YS + sg * 1.25, 0), AX())))
        ms.append(cyl(0.6, 0.3, 6, 'steel', y0=-7.9, clip=clip, cap='steel', oid=25).xf(chain(T(0, YS + sg * 1.25, 0), AX())))
    return ms
B_STUD = np.array([-8.4, YS + 1.25, 0.0]); M_STUD = np.array([-8.4, YS - 1.25, 0.0])

def armature(th, clip=None, slots=True, blur=False):
    R = Rx(th); ms = []
    if blur: pat = None
    elif slots: pat = lambda P, th=th: np.where(((np.arctan2(P[:, 2], P[:, 1]) - th) * 24 / (2 * math.pi)) % 1 < 0.3, -2, 0)
    else: pat = lambda P, th=th: np.where(np.isin(np.floor(((np.arctan2(P[:, 2], P[:, 1]) - th) * 24 / (2 * math.pi)) % 24), (0, 1, 7, 15)), -2, 0)
    ms.append(cyl(R_ARM, ARM_X1 - ARM_X0, 24, 'lam', y0=ARM_X0, clip=clip, cap='steel', oid=30, pattern=pat).xf(AX()))
    for (x0, L) in ((ARM_X0 - 0.75, 0.75), (ARM_X1, 0.7)):
        ms.append(cyl(2.3, L, 20, 'copper', y0=x0, clip=clip, cap='copper', oid=31).xf(AX()))
    cp = None if blur else (lambda P, th=th: np.where(((np.arctan2(P[:, 2], P[:, 1]) - th) * 12 / (2 * math.pi)) % 1 < 0.22, -2, 0))
    ms.append(cyl(R_COM, COM_X1 - COM_X0, 20, 'copper', y0=COM_X0, clip=clip, cap='copper', oid=32, pattern=cp).xf(AX()))
    hp = lambda P: np.where((P[:, 0] > 0.9) & (P[:, 0] < 3.3) & (((P[:, 0] * 2.2 + np.arctan2(P[:, 2], P[:, 1]) / (2 * math.pi) * 3) % 1) < 0.35), -2, 0)
    ms.append(cyl(R_SH, 17.4, 10, 'steel', y0=-9.7, clip=clip, cap='alu', oid=33, pattern=None if blur else (lambda P, th=th: hp(P @ Rx(th)[:3, :3]))).xf(AX()))
    ms.append(cyl(0.9, 0.3, 10, 'steel', y0=6.5, clip=clip, cap='alu', oid=34).xf(AX()))       # 피니언 멈춤 턱
    return ms

def drive(s, th_a, th_p, clip=None, blur=False):
    """미끄러지는 뭉치: 지렛대 홈 깃 + 한쪽 클러치 통(모터와 함께 돎) + 피니언(이빨 9개)."""
    ms = []
    ms.append(lathe([(R_SH + 0.02, 1.2), (1.45, 1.2), (1.45, 1.4), (0.95, 1.4), (0.95, 1.85), (1.45, 1.85), (1.45, 2.05), (R_SH + 0.02, 2.05), (R_SH + 0.02, 1.2)], 16, 'teal', close=False, clip=clip, cap='teal', oid=40).xf(chain(T(s, 0, 0), AX())))
    cpat = None if blur else (lambda P, th=th_a: np.where(((np.arctan2(P[:, 2], P[:, 1]) - th) * N_ROLL / (2 * math.pi)) % 1 < 0.16, -2, 0))
    ms.append(tube(1.8, R_SH + 0.02, 1.3, 20, 'teal', y0=2.05 + s, clip=clip, cap='teal', oid=41, pattern=cpat).xf(AX()))
    if blur:
        ms.append(tube(RP_PIT + 0.05, R_SH + 0.02, PIN_L, 18, 'yellow', y0=PIN_X0 + s, clip=clip, cap='yellow', oid=42).xf(AX()))
    else:
        ms.append(prism(_PIN_POLY, PIN_X0 + s, PIN_X0 + PIN_L + s, 'yellow', center=(0, 0), clip=clip, cap='yellow', oid=42).xf(Rx(th_p)))
    return ms

def sol_moving(s, clip=None):
    ms = []
    ms.append(cyl(1.15, PL_L, 16, 'steel', y0=PL_X0 - s, clip=clip, cap='white', oid=50).xf(chain(T(0, YS, 0), AX())))
    ms.append(cyl(0.5, 0.75, 8, 'steel', y0=PL_X0 + PL_L - s, clip=clip, cap='alu', oid=51).xf(chain(T(0, YS, 0), AX())))
    xr = STUD_X + S_MAX - s + 0.1                # 막대 왼쪽 끝(끝까지 가면 구리판보다 조금 더 감: 접점 스프링이 눌림)
    ms.append(cyl(0.26, PL_X0 - s - xr, 8, 'dark', y0=xr, clip=clip, cap='dark', oid=52).xf(chain(T(0, YS, 0), AX())))
    ms.append(cyl(1.75, 0.24, 18, 'copper', y0=disc_face(s), clip=clip, cap='copper', oid=53).xf(chain(T(0, YS, 0), AX())))
    return ms
def disc_face(s): return STUD_X + G_C - min(s, G_C)      # 구리판 왼쪽 면(접점 붙으면 STUD_X)
def lever_pts(s):
    top = np.array([PL_X0 + PL_L + 0.4 - s, YS, 0.0]); bot = np.array([1.62 + s, 0.0, 0.0])
    return top, bot, (top + bot) / 2
def lever(s, clip=None):
    top, bot, piv = lever_pts(s)
    d = top - bot; L = np.linalg.norm(d); ang = math.atan2(-d[0], d[1])
    ms = [box(0.42, L + 0.5, 0.5, 'steel', clip=clip, cap='white', oid=55).xf(chain(T(*piv), Rz(ang)))]
    ms.append(cyl(0.34, 1.0, 8, 'brass', clip=clip, cap='brass', oid=56).xf(chain(T(piv[0], piv[1], 0), Rx(math.pi / 2))))
    return ms

def fly_pattern(ang):
    def f(P):
        y = P[:, 1] + CD; z = P[:, 2]; r = np.hypot(y, z); a = (np.arctan2(z, y) - ang) % (2 * math.pi)
        out = np.zeros(len(P), int)
        for (a0, rr, rad) in ((0.0, 10.5, 2.3), (1.9, 10.5, 2.3), (4.1, 10.5, 2.3), (0.9, 13.6, 0.9), (3.0, 13.6, 0.9), (5.3, 13.6, 0.9)):
            dy = r * np.cos(a - a0) - rr; dz = r * np.sin(a - a0)
            out[(dy * dy + dz * dz) < rad * rad] = -2
        out[(r > 4.6) & (r < 5.0)] = -1
        out[(r > 15.6) & (r < 15.9)] = -1
        return out
    return f
def flywheel(ang, clip=None, blur=False):
    """링 기어(이빨 162개) + 플라이휠 원판 + 크랭크축 쪽 턱. 중심은 모터 축 아래 CD."""
    M = chain(T(0, -CD, 0), Rx(ang)); ms = []
    if blur: ms.append(cyl(RR_PIT + 0.06, RING_X1 - RING_X0, 72, 'steel', y0=RING_X0, clip=clip, cap='white', oid=60).xf(chain(T(0, -CD, 0), AX())))
    else: ms.append(prism(_RING_POLY, RING_X0, RING_X1, 'steel', center=(0, 0), clip=clip, cap='white', oid=60).xf(M))
    ms.append(cyl(RR_ROOT - 0.35, 1.5, 60, 'lam', y0=RING_X0 + 0.1, clip=clip, cap='steel', oid=61, pattern=fly_pattern(ang)).xf(chain(T(0, -CD, 0), AX())))
    ms.append(cyl(3.4, 3.2, 20, 'steel', y0=RING_X0 - 0.2, clip=clip, cap='white', oid=62).xf(chain(T(0, -CD, 0), AX())))
    return ms

def bay():
    """엔진룸 배경: 엔진 블록 옆면(리브·볼트) — 실제 속도 장면의 일상 무대."""
    ms = [box(60, 60, 1.0, 'bay', oid=90, outline=False, pattern=lambda P: np.where(((P[:, 0] + 20) % 5 < 0.25) | ((P[:, 1] + 40) % 6 < 0.25), -1, 0)).xf(T(0, -8, -9))]
    for (x, y) in ((-8, 11), (4, 11), (-13, 2), (-8, -7), (-14, -14)):
        ms.append(cyl(0.7, 0.6, 6, 'dark', oid=91).xf(chain(T(x, y, -8.4), Rx(math.pi / 2))))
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
def P2(cam, *pts):
    S, _ = cam.proj(np.array(pts, float)); return S

CLIPZ = ((0, 0, 1), 0.0)
XC = -3.0
CLIP3 = ((1, 0, 0), XC)
def seg_p(cx): return min(1.0, max(0.0, cx.u / cx.seg_len))
def beats_w(cx): return (cx.cyc + cx.ph) * cx.seg['slow'] * CYCLE_BEATS     # 구간 안에서 지난 박(코어가 박마다 '탁' 튀게 휜 시간)
def beats_u(cx): return cx.u / cx.beat

def hfire(x):
    if x <= 0: return 0.0
    return x * x / 2 if x < 1 else x - 0.5
K_IDLE = IDLE_RPM / CRANK_RPM            # 4배
FIRE_B = 2.0; REL_B = 8.0
def s_clutch(B): return S_MAX * (1 - ease((B - (REL_B + 0.5)) / 2.0))
def _find_out():
    lo, hi = REL_B, REL_B + 3
    for _ in range(40):
        mid = (lo + hi) / 2
        if s_clutch(mid) > GAPX + 0.05: lo = mid
        else: hi = mid
    return lo
B_OUT = _find_out()
def pin_revs_meshed(B): return B + (K_IDLE - 1) * hfire(B - FIRE_B)

def state(cx):
    """지금 장면의 기계 상태(모두 박·실제 숫자에서 계산)."""
    sid = cx.seg['id']; st = dict(s=S_MAX, th_a=0.0, th_p=0.0, ring=0.0, on=True, coil=1.0, free=False, fired=False, B=0.0, meshed=True)
    if sid in ('real', 'end'):
        th = -2 * math.pi * cx.mt; st.update(th_a=th, th_p=th, ring=-th / RATIO)
    elif sid == 'sol':
        B = beats_w(cx); rho = B / 8 / 3; s = s_of(rho)
        st.update(B=B, s=s, th_p=-TWIST * (1 - s / S_MAX), on=False, coil=ease(B - 1.0), meshed=False)
    elif sid == 'pin':
        B = beats_w(cx); rho = 1 / 3 + B / 8 * 2 / 3; s = s_of(rho)
        th = -2 * math.pi * 0.25 * (max(0.0, B - 6) / 2) ** 2
        st.update(B=B, s=s, th_a=th, th_p=th - TWIST * (1 - s / S_MAX), ring=-th / RATIO, on=B >= 6, meshed=s > GAPX)
    elif sid in ('motor', 'gear'):
        B = beats_w(cx); th = -2 * math.pi * B / cx.seg['slow']
        st.update(B=B, th_a=th, th_p=th, ring=-th / RATIO)
    else:
        B = beats_w(cx) + (8 if sid == 'clutch2' else 0)
        s = s_clutch(B)
        ra = B if B < REL_B else REL_B + 1.5 * (1 - math.exp(-(B - REL_B) / 1.5))
        rr = pin_revs_meshed(B) / RATIO
        if B <= B_OUT: rp = pin_revs_meshed(B)
        else: rp = pin_revs_meshed(B_OUT) + K_IDLE * 0.7 * (1 - math.exp(-(B - B_OUT) / 0.7))
        st.update(B=B, s=s, th_a=-2 * math.pi * ra, th_p=-2 * math.pi * rp, ring=2 * math.pi * rr, on=B < REL_B, coil=1.0 if B < REL_B else 0.0,
                  free=B > FIRE_B + 0.25, fired=B >= FIRE_B, meshed=B <= B_OUT)
    return st

# ---------------- 2D 도구 ----------------
import re as _re
def _runs(t): return _re.findall(r'\d+|\D+', t)
def dlen(d, t, bold=True, size=11):
    """11px 굵은 글꼴은 숫자 5가 6처럼 보여서, 숫자만 보통 글꼴을 가로로 한 칸 겹쳐 굵게(코어와 같은 방식)."""
    if not (bold and size == 11): return d.textlength(t, font=dp3_core.pfont(size, bold))
    return sum(d.textlength(r, font=dp3_core.pfont(11, not r[0].isdigit())) + (1 if r[0].isdigit() else 0) for r in _runs(t))
def dtext(d, xy, t, fill, bold=True, size=11):
    if not (bold and size == 11): d.text(xy, t, font=dp3_core.pfont(size, bold), fill=fill); return
    x, y = xy
    for r in _runs(t):
        dg = r[0].isdigit(); f = dp3_core.pfont(11, not dg)
        for k in range(2 if dg else 1): d.text((x + k, y), r, font=f, fill=fill)
        x += d.textlength(r, font=f) + (1 if dg else 0)
_TM = {}
def tmask(s, size=11, bold=True):
    key = (s, size, bold)
    if key not in _TM:
        d0 = ImageDraw.Draw(Image.new('L', (1, 1))); w = int(dlen(d0, s, bold, size)) + 4
        im = Image.new('L', (w, size + 8), 0); d = ImageDraw.Draw(im); d.fontmode = '1'; dtext(d, (1, 1), s, 255, bold, size)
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

def star(img, x, y, r, col):
    for a in np.linspace(0, 2 * math.pi, 8, endpoint=False):
        q = r if int(round(a / (math.pi / 4))) % 2 == 0 else r * 0.6
        line2(img, x + 2 * math.cos(a), y + 2 * math.sin(a), x + q * math.cos(a), y + q * math.sin(a), col)
    rect(img, x - 1, y - 1, x + 2, y + 2, hx('ffffff'))

def callout(img, text, px, py, bx, by, col=(255, 255, 255)):
    """흰 상자 + 가는 지시선(장마다 최대 2개)."""
    m = tmask(text); h, w = m.shape
    x0 = int(min(266 - w - 6, max(4, bx))); y0 = int(by)
    cxp = x0 + (w + 6) / 2
    line2(img, px, py, cxp if abs(px - cxp) > (w + 6) / 2 else px, y0 + (14 if py > y0 + 7 else 0), hx('ffffff'))
    rect(img, px - 1, py - 1, px + 2, py + 2, hx('fee761'))
    rect(img, x0 - 1, y0 - 1, x0 + w + 7, y0 + 15, (8, 8, 14))
    rect(img, x0, y0, x0 + w + 6, y0 + 14, col)
    ntext(img, text, x0 + 3, y0 + 1, (24, 20, 37), shadow=False)

def chipbox(img, text, x0, y0, bg='68386c', fg='ffffff'):
    w = tmask(text).shape[1]
    rect(img, x0 - 1, y0 - 1, x0 + w + 9, y0 + 15, (8, 8, 14)); rect(img, x0, y0, x0 + w + 8, y0 + 14, hx(bg))
    ntext(img, text, x0 + 4, y0 + 1, hx(fg))
    return w + 8

def flow(img, pts, t, col, speed=1.0, n=5, size=2):
    """꺾인 선을 따라 흐르는 점(전류)."""
    pts = [np.asarray(p, float) for p in pts]
    Ls = [np.linalg.norm(pts[i + 1] - pts[i]) for i in range(len(pts) - 1)]; tot = sum(Ls)
    if tot < 1: return
    for j in range(n):
        d = ((t * speed + j / n) % 1.0) * tot
        for i, L in enumerate(Ls):
            if d <= L or i == len(Ls) - 1:
                p = pts[i] + (pts[i + 1] - pts[i]) * min(1.0, d / max(L, 1e-6)); break
            d -= L
        rect(img, p[0] - size // 2, p[1] - size // 2, p[0] - size // 2 + size, p[1] - size // 2 + size, col)
def wire(img, pts, col, thick=1):
    for i in range(len(pts) - 1):
        for o in range(thick):
            line2(img, pts[i][0], pts[i][1] + o, pts[i + 1][0], pts[i + 1][1] + o, col)

def spin_arcs(img, c, r, ph, n=3, squash=1.0, col='c0cbdc', sweep=0.9):
    for j in range(n):
        a0 = ph + j * 2 * math.pi / n
        pts = [(c[0] + r * math.cos(a0 - a), c[1] + r * squash * math.sin(a0 - a)) for a in np.linspace(0, sweep, 7)]
        for i in range(len(pts) - 1): line2(img, *pts[i], *pts[i + 1], hx(col) if j else hx('ffffff'))

def faint_cta(img):
    """끝 구독 판을 첫 화면 배경에도 아주 흐리게(다시 볼 때도 보이게)."""
    x0, y0 = 214, 372
    rect(img, x0, y0, x0 + 44, y0 + 16, img[y0:y0 + 16, x0:x0 + 44].mean((0, 1)) * 0.5 + np.array([228, 59, 68]) * 0.22)
    ntext(img, '구독', x0 + 9, y0 + 2, tuple(int(v) for v in (img[y0 + 8, x0 + 2] * 0.4 + np.array([255, 255, 255]) * 0.35)), shadow=False)

def beat_k(cx, dur=0.16):
    return max(0.0, 1 - cx.beat_since / dur)

def start_button(img, x, y, lit, press):
    """시동 버튼(일상 무대): 눌리면 주황 불."""
    rect(img, x - 19, y - 19, x + 20, y + 26, (8, 8, 14)); rect(img, x - 18, y - 18, x + 19, y + 25, (20, 24, 44))
    m = disc_mask(img.shape[0], img.shape[1], x, y, 13); img[m] = hx('3a4466')
    m = disc_mask(img.shape[0], img.shape[1], x, y + (1 if press else 0), 10); img[m] = hx('f77622') if lit else hx('5a6988')
    circle2(img, x, y, 13, hx('feae34') if lit else hx('8b9bb4'), 1)
    ntext(img, '시동', x, y - 6 + (1 if press else 0), (24, 20, 37) if lit else (200, 206, 224), center=True, shadow=False)
    ntext(img, 'START', x, y + 14, hx('feae34') if lit else hx('8b9bb4'), size=9, bold=False, center=True)

# ---------------- 장면 ----------------
_static = {}
def S(key, fn):
    if key not in _static: _static[key] = fn()
    return _static[key]
def render3(ms, cam, light=None): return render(ms, cam, MATS, bg=BG) if light is None else render(ms, cam, MATS, bg=BG, light=light)
LIGHT_X = np.array([0.6, 0.7, 0.4]) / np.linalg.norm([0.6, 0.7, 0.4])     # 축 방향(+x)에서 볼 때 앞면이 밝게
LIGHT_Q = np.array([0.3, 0.75, 0.6]) / np.linalg.norm([0.3, 0.75, 0.6])   # 비스듬히(45°) 볼 때 플라이휠 앞면도 보이게

def spring3(fr, a, b, n=7, r=0.55, col='c0cbdc'):
    """스프링(지그재그 선) — z=0 단면 위."""
    a = np.asarray(a, float); b = np.asarray(b, float); pts = []
    for i in range(2 * n + 1):
        p = a + (b - a) * i / (2 * n); pts.append(p + np.array([0, r if i % 2 else -r, 0.0]) * (0 if i in (0, 2 * n) else 1))
    for i in range(len(pts) - 1): line3(fr, pts[i] + (0, 0, 0.03), pts[i + 1] + (0, 0, 0.03), hx(col), depth=False)

def long_scene(st, cam, key='long', fly_ang=None, blur=False, arm_slots=True):
    """세로 단면(z=0에서 자름) 전체: 모터 + 솔레노이드 + 지렛대 + 피니언 + 링 기어."""
    ms = list(S(key, lambda: motor_static(CLIPZ, strips=False)))
    ms += armature(st['th_a'], CLIPZ, slots=arm_slots, blur=blur)
    ms += drive(st['s'], st['th_a'], st['th_p'], CLIPZ, blur=blur) + sol_moving(st['s'], CLIPZ) + lever(st['s'], CLIPZ)
    ms += flywheel(st['ring'] if fly_ang is None else fly_ang, CLIPZ, blur=blur)
    return render3(ms, cam)

def draw_real(cx):
    st = state(cx); t = cx.t
    dr = 0.3 * math.sin(t * 0.9)
    cam = mkcam((2.2 + dr, 0.0, 0), 45, 30, 15.5 - 0.5 * math.sin(t * 0.5), sy=292)
    ms = list(S('real', lambda: bay() + motor_static(CLIPZ) + sol_moving(S_MAX, CLIPZ) + lever(S_MAX, CLIPZ)))
    ms += armature(st['th_a'], CLIPZ, blur=True) + drive(S_MAX, st['th_a'], st['th_p'], CLIPZ, blur=True) + flywheel(st['ring'], None, blur=True)
    fr = render3(ms, cam, LIGHT_Q); img = fr.col
    q = P2(cam, (PIN_X0 + S_MAX + PIN_L, 0, 0.02), (-2.9, 0, 0.02), (RING_X1 + 0.02, -CD, 0), (RING_X1, -CD + RR_PIT, 0.6), B_STUD, (-12.5, YS + 3.2, 0), (-7.0, 3.6, 0.02), M_STUD)
    # 회전 흐림선: 피니언·전기자(빠름), 플라이휠 테(느림)
    spin_arcs(img, q[0], 9, -t * 21.0, squash=0.9)
    spin_arcs(img, q[1], 20, -t * 17.0, squash=0.95, n=4)
    # 링 기어 이빨이 지나가는 반짝임(맞물리는 곳 둘레)
    for j in range(10):
        a = math.pi / 2 - 0.5 + ((j / 10 + t * 3.1) % 1.0) * 1.0
        p = P2(cam, (RING_X1 + 0.02, -CD + RR_PIT * math.sin(a), RR_PIT * math.cos(a)))[0]
        rect(img, p[0], p[1], p[0] + 2, p[1] + 1, hx('ffffff') if j % 2 else hx('8b9bb4'))
    # 큰 전류: 배터리 선 → B 단자 → 구리판 → M 단자 → 모터
    pth = [q[5], q[4]]; wire(img, pth, hx('a22633'), 2); flow(img, pth, t, hx('feae34'), 2.4, 5, 3)
    pth2 = [q[7], q[6]]; wire(img, pth2, hx('be4a2f'), 2); flow(img, pth2, t, hx('feae34'), 3.0, 3, 3)
    start_button(img, 36, 362, True, cx.beat_since < 0.12)
    faint_cta(img)
    k = beat_k(cx)
    if k > 0:
        star(img, q[3][0], q[3][1] - 2, 5 + 10 * (1 - k), hx('fee761'))
        star(img, q[4][0], q[4][1], 4 + 7 * (1 - k), hx('feae34'))
    if cx.seg['id'] == 'end' and cx.u < 4 * cx.beat:
        callout(img, f'모터 {MOTOR_RPM:,.0f}rpm', q[1][0], q[1][1] - 6, 14, 190)
        callout(img, f'엔진 {CRANK_RPM}rpm', q[3][0] + 6, q[3][1] + 16, 168, 344)
    return img

def field_loops(img, cam, k, t):
    """코일 둘레 자기장 고리(점선이 흐름)."""
    if k <= 0.02: return
    for sg in (1, -1):
        for (h, w) in ((2.95, 3.3), (3.45, 3.9)):
            pts = []
            for a in np.linspace(0, 2 * math.pi, 120, endpoint=False):
                x = -1.2 + w * math.cos(a); y = YS + sg * (h / 2 + h / 2 * math.sin(a)) * 0.98
                pts.append((x, y, 0.03))
            S2 = P2(cam, *pts); off = int(t * 24)
            for i, p in enumerate(S2):
                if ((i - off * sg) % 10) < (2 + int(4 * k)):
                    rect(img, p[0], p[1], p[0] + 1, p[1] + 1, hx('2ce8f5'))

def draw_sol(cx):
    """① 솔레노이드 단면: 작은 전기 → 코일이 전자석 → 쇠막대를 당김 → 지렛대."""
    st = state(cx); B = st['B']; s = st['s']; p = ease((seg_p(cx) - 0.45) / 0.45)
    cam = mkcam(lerp((-1.3, YS - 1.6, 0), (0.6, 3.6, 0), p), 0, 0, lerp(10.0, 11.6, p), sy=292)
    fr = long_scene(st, cam); img = fr.col
    spring3(fr, (CORE_X1 + 0.02, YS, 0), (PL_X0 - s - 0.02, YS, 0), n=4, r=0.7)
    # 버튼에서 오는 작은 전기(S 단자 선)
    w3 = [(-13, YS + 2.8, 0.03), (-5.2, YS + 2.8, 0.03), (-4.3, YS + 2.0, 0.03)]
    W2 = P2(cam, *w3); wire(img, [W2[0], W2[1], W2[2]], hx('feae34'))
    if B < 1.0:
        kk = B; d = [W2[0], W2[1], W2[2]]
        Ls = [np.linalg.norm(d[1] - d[0]), np.linalg.norm(d[2] - d[1])]; dd = kk * sum(Ls)
        pp = d[0] + (d[1] - d[0]) * min(1, dd / Ls[0]) if dd < Ls[0] else d[1] + (d[2] - d[1]) * min(1, (dd - Ls[0]) / Ls[1])
        star(img, pp[0], pp[1], 5, hx('fee761'))
    else: flow(img, [W2[0], W2[1], W2[2]], cx.t, hx('ffffff'), 1.2, 4, 2)
    field_loops(img, cam, st['coil'], cx.t)
    q = P2(cam, (-1.2, YS + 1.75, 0), (PL_X0 - s + 1.6, YS, 0), (PL_X0 - s, YS, 0), lever_pts(s)[2], (PL_X0 - s + PL_L, YS + 1.2, 0), (CORE_X1, YS, 0))
    if st['coil'] > 0.5 and s < S_MAX - 0.01:
        for o in (-1, 0, 1): arrow2(img, q[1][0] + 14, q[1][1] + o, q[1][0] - 12, q[1][1] + o, hx('ff0044'), 5, 1)
    # 틈 자(살아 있는 눈금)
    gy = q[2][1] + 30
    line2(img, q[5][0], gy - 3, q[5][0], gy + 3, hx('fee761')); line2(img, q[2][0], gy - 3, q[2][0], gy + 3, hx('fee761')); line2(img, q[5][0], gy, q[2][0], gy, hx('fee761'))
    ntext(img, f'틈 {(S_MAX - s) * 10:.1f}mm', (q[5][0] + q[2][0]) / 2, gy + 4, hx('fee761'), center=True)
    k = beat_k(cx)
    if k > 0: star(img, q[2][0], q[2][1], 5 + 9 * (1 - k), hx('fee761'))
    if beats_u(cx) < 5:
        callout(img, '구리 코일', q[0][0], q[0][1], 14, 188); callout(img, '쇠막대', q[1][0], q[1][1] - 4, 196, 188)
    else:
        callout(img, '쇠막대', q[1][0], q[1][1] - 4, 14, 188); callout(img, '지렛대', q[3][0], q[3][1], 200, 356)
    chipbox(img, f'실제 시간 {T1_MS:.1f}ms', 8, 374, bg='3a4466', fg='fee761')
    return img

def draw_pin(cx):
    """② 피니언이 비틀린 홈을 타고 링 기어 사이로 → 끝에서 구리판이 붙어 큰 전류."""
    st = state(cx); B = st['B']; s = st['s']; Bu = beats_u(cx); p = ease((Bu - 3.4) / 2.2)
    cam = mkcam(lerp((4.0, 1.6, 0), (-0.9, 3.0, 0), p), 0, 0, lerp(8.6, 13.0, p), sy=292)
    fr = long_scene(st, cam); img = fr.col
    spring3(fr, (CORE_X1 + 0.02, YS, 0), (PL_X0 - s - 0.02, YS, 0), n=4, r=0.7)
    field_loops(img, cam, 0.6 if p > 0.5 else 0.0, cx.t)
    xf = PIN_X0 + PIN_L + s
    q = P2(cam, (xf, 0, 0.02), (PIN_X0 + s + 0.8, RP_TIP, 0.02), (RING_X0 + 0.6, -RP_PIT - 0.9, 0.02), (disc_face(s), YS, 0.02), B_STUD, M_STUD,
           (-13, YS + 1.25, 0.02), (-7.6, 3.9, 0.02), (STUD_X, YS + 1.25, 0.02), (RING_X0, 0, 0.02), (lever_pts(s)[1]))
    if Bu < 5:
        # 전진 화살표 + 눈금
        if s < S_MAX - 0.02:
            for o in (-1, 0, 1): arrow2(img, q[10][0] - 4, q[10][1] - 16 + o, q[10][0] + 16, q[10][1] - 16 + o, hx('ff0044'), 5, 1)
        ntext(img, f'전진 {s * 10:.1f}mm', q[10][0] + 24, q[10][1] - 40, hx('fee761'))
        callout(img, f'피니언 {ZP}개', q[1][0], q[1][1], 14, 188)
        callout(img, '링 기어', q[2][0], q[2][1], 196, 372)
    else:
        callout(img, '구리 접점', q[3][0], q[3][1] - 8, 14, 188)
        if st['on']: chipbox(img, f'큰 전류 약 {AMP}A', 10, 374, bg='f77622', fg='181425')
    wire(img, [q[6], q[4]], hx('a22633'), 2); wire(img, [q[5], q[7]], hx('be4a2f'), 2)
    if st['on']:
        flow(img, [q[6], q[4], q[8]], cx.t, hx('feae34'), 1.6, 5, 3); flow(img, [q[5], q[7]], cx.t, hx('feae34'), 2.0, 3, 3)
        age = B - 6
        if age < 0.5:
            star(img, q[3][0], q[3][1] - 10, 6 + 22 * age, hx('ffffff')); star(img, q[3][0], q[3][1] + 10, 5 + 18 * age, hx('fee761'))
    k = beat_k(cx)
    if k > 0:
        if Bu < 5: star(img, q[9][0], q[9][1] + 8, 5 + 9 * (1 - k), hx('fee761'))
        else: star(img, q[3][0], q[3][1], 4 + 7 * (1 - k), hx('fee761'))
    chipbox(img, f'실제 시간 {T2_MS:.1f}ms', 8, 374, bg='3a4466', fg='fee761') if Bu < 5 else chipbox(img, '먼저 물리고 → 전류', 138, 356, bg='68386c')
    return img

N_SL = 24
def sec_caps():
    """가로 단면(x=XC)의 잘린 면을 밝은 평면으로 채움(빛과 상관없이 같은 색)."""
    x0, x1 = XC - 0.04, XC; ms = []
    def disc(r, mat, oid, r_in=None, yc=0.0):
        m = tube(r, r_in, x1 - x0, 28, mat, y0=x0, emit=True, oid=oid) if r_in else cyl(r, x1 - x0, 28, mat, y0=x0, emit=True, oid=oid)
        return m.xf(chain(T(0, yc, 0), AX()))
    ms.append(disc(YOKE_RO, 'cut', 70, YOKE_RI))
    for k, a in enumerate(POLE_A):
        a = math.radians(a)
        ms.append(prism(arc_pts(R_ARM + 0.08, YOKE_RI, a - 0.5, a + 0.5), x0, x1, 'red' if k % 2 == 0 else 'blue', emit=True, oid=71 + k % 2))
        for sg in (-1, 1):
            ms.append(prism(arc_pts(R_ARM + 0.42, YOKE_RI - 0.04, a + sg * 0.62 - 0.11, a + sg * 0.62 + 0.11, 4), x0, x1, 'copper', emit=True, oid=73))
    ms.append(disc(R_ARM, 'lam', 74, R_SH)); ms.append(disc(R_SH, 'white', 75))
    ms.append(disc(2.5, 'steel', 76, 2.25, YS)); ms.append(disc(2.2, 'copper', 77, 1.3, YS)); ms.append(disc(1.15, 'iron', 78, 0.32, YS)); ms.append(disc(0.26, 'dark', 79, None, YS))
    return ms
def draw_motor(cx):
    """③ 모터 가로 단면: 자석 극 N S N S 사이에서 전류가 흐르는 구리선이 옆으로 밀림. 1박에 1/4바퀴."""
    st = state(cx); th = st['th_a']; p = ease(seg_p(cx)); Bu = beats_u(cx)
    cam = mkcam((XC, lerp(0.0, 1.0, p), 0), 90, 14.4775, lerp(5.2, 7.8, p), sy=lerp(286, 296, p))
    ms = list(S('sec', lambda: motor_static(CLIP3, nose=False) + sec_caps())) + armature(th, CLIP3, slots=True)
    fr = render3(ms, cam); img = fr.col
    ppu = np.linalg.norm(P2(cam, (XC, 1, 0))[0] - P2(cam, (XC, 0, 0))[0])
    # 구리선 단면: 극 밑에서만 전류(N 밑 ⊙ 나옴, S 밑 ⊗ 들어감), 극 사이에서 뒤집힘
    for j in range(N_SL):
        a = th + 2 * math.pi * j / N_SL; a_abs = a % (2 * math.pi)
        kpole = int(round(a_abs / (math.pi / 2))) % 4; off = abs(((a_abs - kpole * math.pi / 2 + math.pi) % (2 * math.pi)) - math.pi)
        c = P2(cam, (XC + 0.02, 2.28 * math.cos(a), 2.28 * math.sin(a)))[0]
        r = max(2, int(ppu * 0.2)); live = off < 0.52
        rect(img, c[0] - r, c[1] - r, c[0] + r + 1, c[1] + r + 1, (8, 8, 14))
        rect(img, c[0] - r + 1, c[1] - r + 1, c[0] + r, c[1] + r, hx('f77622') if (j == 0) else (hx('e4a672') if live else hx('733e39')))
        if live and r >= 3:
            if kpole % 2 == 0: rect(img, c[0] - 1, c[1] - 1, c[0] + 1, c[1] + 1, (255, 255, 255))            # ⊙
            else:
                line2(img, c[0] - r + 2, c[1] - r + 2, c[0] + r - 2, c[1] + r - 2, (20, 20, 40)); line2(img, c[0] - r + 2, c[1] + r - 2, c[0] + r - 2, c[1] - r + 2, (20, 20, 40))   # ⊗
    for k, a in enumerate(POLE_A):
        a = math.radians(a); c = P2(cam, (XC + 0.02, 3.08 * math.cos(a), 3.08 * math.sin(a)))[0]
        ntext(img, 'N' if k % 2 == 0 else 'S', c[0], c[1] - 6, (255, 255, 255), center=True)
    if Bu >= 3:
        for k, a in enumerate(POLE_A):      # 극마다 밀리는 힘 화살표(화면에서 시계 방향)
            a = math.radians(a); tx, ty = -math.sin(a), math.cos(a)
            c1 = P2(cam, (XC + 0.02, 1.62 * math.cos(a) + 0.5 * tx, 1.62 * math.sin(a) + 0.5 * ty))[0]; c2 = P2(cam, (XC + 0.02, 1.62 * math.cos(a) - 0.6 * tx, 1.62 * math.sin(a) - 0.6 * ty))[0]
            arrow2(img, c1[0], c1[1], c2[0], c2[1], hx('ff0044'), 4, 3)
    q = P2(cam, (XC, R_ARM + 0.05, 0), (XC, 3.1 * math.cos(math.pi / 2), 3.1 * math.sin(math.pi / 2)), (XC, 2.28 * math.cos(2.2), 2.28 * math.sin(2.2)), (XC, 0, 0))
    k = beat_k(cx)
    if k > 0: star(img, q[0][0], q[0][1], 5 + 9 * (1 - k), hx('fee761'))
    callout(img, '자석 극', q[1][0], q[1][1], 14 if q[1][0] < 135 else 206, 188)
    callout(img, '구리선(전기자)', q[2][0], q[2][1], 150 if q[1][0] < 135 else 14, 188 if Bu < 2 else 372)
    if Bu >= 6: chipbox(img, f'{AMP}A × {VOLT}V ÷ {LAMP_W}W = 전조등 {BULBS:.0f}개', 10, 354, bg='68386c')
    elif Bu >= 4: chipbox(img, '1박 = 1/4바퀴 = 극 하나', 10, 354, bg='3a4466', fg='fee761')
    return img

def piston_gauge(img, x, y, ang):
    """작은 살아 있는 눈금: 크랭크 각 → 피스톤 높이."""
    rect(img, x - 22, y - 46, x + 23, y + 24, (8, 8, 14)); rect(img, x - 21, y - 45, x + 22, y + 23, (20, 24, 44))
    r, l = 9, 24; cxk, cyk = x, y + 8
    px = cxk + r * math.sin(ang); py = cyk - r * math.cos(ang)
    ph = cyk - (r * math.cos(ang) + math.sqrt(l * l - (r * math.sin(ang)) ** 2))
    circle2(img, cxk, cyk, r, hx('5a6988'), 1)
    rect(img, x - 9, y - 44, x - 8, y - 6, hx('8b9bb4')); rect(img, x + 8, y - 44, x + 9, y - 6, hx('8b9bb4'))
    line2(img, px, py, x, ph + 4, hx('c0cbdc')); line2(img, cxk, cyk, px, py, hx('feae34'))
    rect(img, x - 7, ph, x + 8, ph + 7, hx('c0cbdc')); rect(img, x - 7, ph + 2, x + 8, ph + 3, hx('5a6988'))
    rect(img, px - 1, py - 1, px + 2, py + 2, hx('f77622'))

def draw_gear(cx):
    """④ 축 방향에서 본 맞물림: 작은 피니언 9개 이빨이 큰 링 기어 162개를 밀어 돌림."""
    st = state(cx); th = st['th_p']; p = ease(seg_p(cx)); Bu = beats_u(cx)
    cam = mkcam((RING_X1, lerp(-0.9, -3.4, p), 0), 90, 14.4775, lerp(4.6, 12.0, p), sy=lerp(282, 286, p))
    ms = list(S('gearbg', lambda: [cyl(YOKE_RO, 1.2, 28, 'bay', y0=YOKE_X1 - 0.4, oid=10).xf(AX()), cyl(2.5, 1.2, 24, 'bay', y0=YOKE_X1 - 0.4, oid=20).xf(chain(T(0, YS, 0), AX()))]))
    ms += [cyl(R_SH, 5.8, 10, 'steel', y0=0.7, oid=33).xf(AX())] + drive(S_MAX, th, th, None) + flywheel(st['ring'], None)
    fr = render3(ms, cam, LIGHT_X); img = fr.col
    ppu = np.linalg.norm(P2(cam, (RING_X1, 1, 0))[0] - P2(cam, (RING_X1, 0, 0))[0])
    xf = PIN_X0 + PIN_L + S_MAX + 0.02
    a0 = math.pi + th
    q = P2(cam, (xf, 0, 0), (xf, 0.62 * math.cos(a0), 0.62 * math.sin(a0)), (RING_X1 + 0.02, -RP_PIT, 0), (RING_X1 + 0.02, -CD + 16.2 * math.cos(st['ring']), 16.2 * math.sin(st['ring'])),
           (RING_X1 + 0.02, -CD + RR_PIT * math.cos(0.32), RR_PIT * math.sin(0.32)), (xf, RP_TIP * 0.7, -RP_TIP * 0.7))
    # 피니언 표시 이빨(주황) + 링 기어 표시(주황): 18배 차이가 눈에 보이게
    r = max(2, int(ppu * 0.16)); m = disc_mask(img.shape[0], img.shape[1], q[1][0], q[1][1], r); img[m] = hx('f77622')
    m = disc_mask(img.shape[0], img.shape[1], q[3][0], q[3][1], max(2, int(ppu * 0.3))); img[m] = hx('f77622')
    spin_arcs(img, q[0], ppu * (RP_TIP + 0.35), cx.t * 2.4, n=2, col='feae34', sweep=1.0)
    k = beat_k(cx)
    if k > 0: star(img, q[2][0], q[2][1], 5 + 10 * (1 - k), hx('fee761'))
    callout(img, f'피니언 {ZP}개', q[5][0], q[5][1], 172, 188)
    callout(img, f'링 기어 {ZR}개', q[4][0], q[4][1], 14, 188)
    revs = st['B'] / cx.seg['slow']
    rect(img, 150, 352, 266, 392, (8, 8, 14)); rect(img, 151, 353, 265, 391, (20, 24, 44))
    ntext(img, f'모터 {revs:4.1f}바퀴', 156, 356, hx('feae34')); ntext(img, f'엔진 {revs / RATIO:4.2f}바퀴', 156, 372, hx('ffffff'))
    if Bu >= 5.5:
        piston_gauge(img, 120, 352, -st['ring'] * 1.0 + 0.6); ntext(img, '피스톤', 120, 378, hx('c0cbdc'), center=True)
    return img

def clutch_inset(img, x, y, R, st, t):
    """한쪽 클러치 단면(2D 확대 원): 바깥 통(모터) + 롤러 5개 + 안쪽(피니언). 잠김 ↔ 헛돎."""
    if R < 6: return
    H, W = img.shape[:2]; yy, xx = np.mgrid[0:H, 0:W]; dx = xx - x; dy = yy - y; d = np.hypot(dx, dy); inside = d <= R
    ang = np.arctan2(dy, dx)
    tha = -st['th_a']; thp = -st['th_p']                 # 화면에선 시계 방향(+)
    img[inside] = (14, 16, 30)
    ro, rpk, ri = R * 0.9, R * 0.68, R * 0.5
    img[inside & (d <= ro) & (d > rpk)] = hx('c08a24') * 0.0 + np.array([192, 138, 36])
    # 통 안쪽 쐐기 홈(롤러 자리): 각도에 따라 깊이가 달라짐
    loc = ((ang - tha) % (2 * math.pi / N_ROLL)) / (2 * math.pi / N_ROLL)
    pocket = (d <= rpk + R * 0.02) & (d > ri) | ((d > rpk) & (d <= rpk + R * 0.13 * np.clip(1 - loc * 1.6, 0, 1)) & (loc < 0.62))
    img[inside & pocket & (d > ri)] = (30, 24, 52)
    img[inside & (d <= ri)] = hx('8a93a6')
    m = inside & (d <= ri) & ((((ang - thp) % (2 * math.pi / 3)) < 0.22))
    img[m] = hx('3c4250')
    img[inside & (d <= R * 0.2)] = hx('e2e8f2')
    circle2(img, x, y, ri, (8, 8, 14), 1); circle2(img, x, y, ro, (8, 8, 14), 1)
    free = st['free']
    for j in range(N_ROLL):
        base = tha + 2 * math.pi * j / N_ROLL
        f = 0.14 if free else 0.36                       # 헛돌 땐 넓은 쪽, 밀 땐 좁은 쪽에 낌
        a = base + f * (2 * math.pi / N_ROLL); rr = (ri + rpk) / 2 + R * 0.035
        cxr, cyr = x + rr * math.cos(a), y + rr * math.sin(a); rad = max(2, R * 0.085)
        mm = disc_mask(H, W, cxr, cyr, rad); img[mm & inside] = hx('2ce8f5') if free else hx('ff0044')
        circle2(img, cxr, cyr, rad, (8, 8, 14), 1)
    circle2(img, x, y, R + 1, (8, 8, 14), 2); circle2(img, x, y, R, hx('fee761'), 2)
    ntext(img, '헛돎' if free else '꽉 낌', x, y + R + 4, hx('2ce8f5') if free else hx('ff0044'), center=True)

def draw_clutch(cx):
    """⑤ 엔진이 깨어나 더 빨라지면 한쪽 클러치가 풀려 피니언만 헛돎 → 손을 떼면 스프링이 되돌림."""
    st = state(cx); B = st['B']; s = st['s']; Bu = beats_u(cx) + (8 if cx.seg['id'] == 'clutch2' else 0)
    p = ease((Bu - 7.2) / 2.4)
    cam = mkcam(lerp((5.0, -0.6, 0), (1.4, 3.1, 0), p), 45, 30, lerp(8.6, 14.2, p), sy=lerp(276, 290, p))
    fast = st['fired'] and B > FIRE_B + 0.5
    ms = list(S('long', lambda: motor_static(CLIPZ)))
    ms += armature(st['th_a'], CLIPZ, slots=False) + drive(s, st['th_a'], st['th_p'], CLIPZ, blur=fast) + sol_moving(s, CLIPZ) + lever(s, CLIPZ)
    ms += flywheel(st['ring'], None, blur=fast)
    fr = render3(ms, cam, LIGHT_Q); img = fr.col
    spring3(fr, (CORE_X1 + 0.02, YS, 0), (PL_X0 - s - 0.02, YS, 0), n=4, r=0.7)
    xf = PIN_X0 + PIN_L + s
    q = P2(cam, (xf, 0, 0.02), (2.7 + s, 1.8, 0.02), (RING_X1, -RP_PIT - 0.2, 0.4), (RING_X1 + 0.02, -CD + 14.5 * math.cos(1.1), 14.5 * math.sin(1.1)), (PL_X0 - s + 1.2, YS, 0.02), (PIN_X0 + s + 0.8, 0, 0.02))
    if fast and st['meshed']:
        spin_arcs(img, q[0], 11, -cx.t * 19.0, squash=0.9)
        for j in range(8):
            a = 0.25 + ((j / 8 + cx.t * 2.2) % 1.0) * 0.9
            pp = P2(cam, (RING_X1 + 0.02, -CD + RR_PIT * math.cos(a), RR_PIT * math.sin(a)))[0]
            rect(img, pp[0], pp[1], pp[0] + 2, pp[1] + 1, hx('ffffff') if j % 2 else hx('feae34'))
    if FIRE_B <= B < FIRE_B + 2.0:
        kf = (B - FIRE_B) / 2.0
        for j in range(6):
            a = j * 1.05 + 0.3; star(img, q[3][0] + (20 + 26 * kf) * math.cos(a) * 0.9, q[3][1] + (14 + 20 * kf) * math.sin(a), 4 + 6 * (1 - kf), hx('f77622') if j % 2 else hx('fee761'))
        chipbox(img, '점화! 엔진이 스스로 돈다', 104, 374, bg='a22633')
    elif B >= FIRE_B + 2.0 and Bu < 8:
        chipbox(img, f'엔진 {IDLE_RPM} > 시동 {CRANK_RPM}rpm', 104, 374, bg='68386c')
    Rin = 40 * (1 - ease((Bu - 8.0) / 0.8))
    clutch_inset(img, 56, 334, Rin, st, cx.t)
    if Rin > 30: line2(img, 56 + 30, 334 - 30, q[1][0], q[1][1], hx('ffffff'), dash=2)
    k = beat_k(cx)
    if k > 0: star(img, q[2][0], q[2][1], 5 + 9 * (1 - k), hx('fee761'))
    if Bu < 8:
        callout(img, '한쪽 클러치', q[1][0], q[1][1], 14, 188); callout(img, '피니언', q[5][0], q[5][1] - 4, 204, 188)
    else:
        callout(img, '쇠막대', q[4][0], q[4][1] - 4, 14, 188)
        if Bu >= 9: callout(img, '피니언 후퇴', q[5][0], q[5][1] - 4, 178, 372)
        if s > 0.02 and Bu > 8.5:
            for o in (-1, 0, 1): arrow2(img, q[4][0] - 10, q[4][1] + 16 + o, q[4][0] + 14, q[4][1] + 16 + o, hx('2ce8f5'), 5, 1)
    return img

def draw3(cx):
    sid = cx.seg['id']
    if sid in ('real', 'end'): return draw_real(cx)
    return {'sol': draw_sol, 'pin': draw_pin, 'motor': draw_motor, 'gear': draw_gear, 'clutch1': draw_clutch, 'clutch2': draw_clutch}[sid](cx)

# ---------------- 위쪽 계기판·장 제목(최종 해상도, 코어 compose 뒤) ----------------
def rpm_shown(i):
    s = SEGMENTS[i]
    return MOTOR_RPM if s['id'] in ('real', 'end') else SHOW_RPM[s['ch'] - 1]

def overlay(img, cx, s, i, u, loop):
    im = Image.new('RGBA', (360, 640), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.fontmode = '1'
    F = dp3_core.pfont(11, True); F2 = dp3_core.pfont(11, False)
    tl = lambda t, f=F: dlen(d, t, f is F)
    beat = cx.beat; age = u
    keep = bool(s.get('keep'))
    step = (0 < i) and not keep                       # 속도가 바뀐 장의 시작
    chip_t = s['label']; pop = step and i >= 2 and s['id'] != 'end' and age < 0.3 and not loop
    if pop: chip_t = '2배 빨리!'
    if s['id'] == 'end' and age < 0.3: chip_t = '실제 속도!'
    hot = step and age < 0.3
    w = tl(chip_t); cxg = 515 / 3; y0, y1 = 76, 92
    grow = 2 if hot else 0
    x0, x1 = cxg - w / 2 - 6 - grow, cxg + w / 2 + 6 + grow
    d.rectangle([x0 - 1, y0 - 1 - grow, x1 + 1, y1 + 1 + grow], fill=(8, 6, 14, 255))
    d.rectangle([x0, y0 - grow, x1, y1 + grow], fill=(247, 118, 34, 255) if hot else (36, 20, 10, 255), outline=(247, 118, 34, 255))
    dtext(d, (cxg - w / 2 + 1, y0 + 2), chip_t, (5, 6, 12, 255))
    dtext(d, (cxg - w / 2, y0 + 1), chip_t, (24, 20, 37, 255) if hot else (254, 174, 52, 255))
    # 왼쪽 막대 계기(한 단계에 한 칸)
    n_on = s['ch']; bl = beat_k(cx, 0.2) > 0
    for k in range(6):
        nx0 = 50 + k * 13; on = k < n_on
        cur = (k == n_on - 1)
        col = (247, 118, 34, 255) if on else (40, 44, 70, 255)
        if cur and bl: col = (254, 231, 97, 255)
        d.rectangle([nx0 - 1, 79, nx0 + 10, 90], fill=(8, 6, 14, 255)); d.rectangle([nx0, 80, nx0 + 9, 89], fill=col)
    # 오른쪽 숫자(바뀌면 위로 밀려 올라감)
    rx = x1 + 6
    def fmt(v): return f'{v:,.0f}rpm'
    if i == 0 and not loop:
        k = min(1.0, age / 1.5); val = int(round(MOTOR_RPM * (1 - (1 - k) ** 3) / 10) * 10)
        txt_new, txt_old, roll = f'{val:,}rpm', None, 1.0
    elif loop:
        txt_new, txt_old, roll = fmt(MOTOR_RPM), None, 1.0
    else:
        txt_new = fmt(rpm_shown(i)); txt_old = fmt(rpm_shown(i - 1)); roll = min(1.0, age / 0.25)
        if txt_old == txt_new or keep: txt_old = None; roll = 1.0
    box_ = Image.new('RGBA', (int(max(tl(txt_new), tl(txt_old) if txt_old else 0)) + 4, 14), (0, 0, 0, 0)); db = ImageDraw.Draw(box_); db.fontmode = '1'
    e = roll * roll * (3 - 2 * roll)
    if txt_old and roll < 1: dtext(db, (1, 1 - int(13 * e)), txt_old, (255, 255, 255, 255))
    dtext(db, (1, 1 + int(13 * (1 - e))), txt_new, (255, 255, 255, 255))
    d.rectangle([rx - 2, y0 - 1, rx + box_.width + 1, y1 + 1], fill=(8, 6, 14, 255))
    im.alpha_composite(box_, (int(rx), y0 + 1))
    # 장 제목(동그라미 번호 + 질문 + 빨간 답)
    if s.get('q') and not (s['id'] == 'end' and u >= 4 * beat) and not loop:
        num = s['ch']
        by = 193; slide = 0 if keep else int(max(0, 1 - age / 0.25) * -30)
        qw = tl(s['q']); aw = tl('→ ' + s['a'], F2)
        bw = int(max(qw, aw)) + 30
        d.rectangle([50 + slide - 1, by - 1, 50 + slide + bw + 1, by + 30], fill=(8, 6, 14, 230))
        d.rectangle([50 + slide, by, 50 + slide + 2, by + 29], fill=(247, 118, 34, 255))
        d.ellipse([55 + slide, by + 2, 69 + slide, by + 16], fill=(254, 231, 97, 255), outline=(8, 6, 14, 255))
        dtext(d, (59 + slide, by + 3), str(num), (24, 20, 37, 255))
        dtext(d, (73 + slide, by + 3), s['q'], (255, 255, 255, 255))
        if age >= 2 * beat or s['id'] == 'end' or keep:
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

# ---------------- 소리: 시동 모터 울음(속도 따라 음높이) + 박마다 쇳소리 + 접점 '탁' + 점화 ----------------
def extra_audio(ep, a):
    SR = chip.SR; n = len(a); t = np.arange(n) / SR
    out = np.zeros(n)
    f = np.zeros(n); am = np.zeros(n); lvl = np.zeros(n)
    f_real = MESH                                  # 실제 속도: 이빨 물리는 소리 540Hz
    comp = CRANK_RPM / 60 * 2                      # 4기통 가정: 크랭크 1바퀴에 압축 2번 → 6.7Hz로 '르르르'
    for k, s in enumerate(ep.segs):
        m = (t >= s['t0']) & (t < s['t1'] + (1 if k == len(ep.segs) - 1 else 0))
        if s['id'] in ('real', 'end'): fr = f_real; rate = comp; lv = 1.0
        else:
            step = 6 - s['ch']                      # 실제에서 몇 단계 아래인지(한 단계 6반음)
            fr = f_real * 2 ** (-6 * step / 12); rate = min(24.0, ZP / (s['slow'] * ep.beat)); lv = 0.45 if s['id'] == 'sol' else 0.8
        f[m] = fr; am[m] = rate; lvl[m] = lv
    # 2장: 접점이 붙기 전(6박 전)은 코일 웅 소리만 작게, 붙으면 커짐
    for s in ep.segs:
        if s['id'] == 'pin':
            m = (t >= s['t0']) & (t < s['t0'] + 6 * ep.beat); lvl[m] = 0.45
        if s['id'] == 'clutch2':
            m = (t >= s['t0']) & (t < s['t1']); lvl[m] = 0.8 * np.exp(-(t[m] - s['t0']) / (1.5 * ep.beat))
    kern = int(0.15 * SR); f = np.convolve(np.pad(f, (kern, kern), mode='edge'), np.ones(kern) / kern, 'same')[kern:kern + n]
    lvl = np.convolve(np.pad(lvl, (kern, kern), mode='edge'), np.ones(kern) / kern, 'same')[kern:kern + n]
    ph = 2 * np.pi * np.cumsum(f) / SR
    wh = 0.55 * np.sin(ph) + 0.25 * np.sign(np.sin(2 * ph)) * 0.5 + 0.2 * np.sin(3 * ph) + 0.12 * np.sin(0.5 * ph)
    trem = 0.6 + 0.4 * np.cos(2 * np.pi * np.cumsum(am) / SR)
    real = np.isin(np.array([ep.seg_at(x)[1]['id'] for x in t[::441]]).repeat(441)[:n], ['real', 'end'])
    hiss = np.random.default_rng(3).standard_normal(n) * 0.2 * real * trem
    out += (wh * trem * lvl) * 0.12 + hiss * 0.1
    def add(sig, t0, gain):
        i0 = int(t0 * SR)
        if i0 < 0 or i0 >= n: return
        seg = out[i0:i0 + len(sig)]; seg += sig[:len(seg)] * gain
    # 박마다 쇳소리(틱), 마디 첫 박은 금속 '탕'
    for b in np.arange(0, ep.dur - 1e-6, ep.beat):
        bi = int(round(b / ep.beat)); nn = int(0.09 * SR); tt = np.arange(nn) / SR
        tink = np.sin(2 * np.pi * 2350 * tt) * np.exp(-tt / 0.02) + 0.5 * np.sin(2 * np.pi * 3520 * tt) * np.exp(-tt / 0.012)
        add(tink, b, 0.2 if bi % 4 else 0.28)
        if bi % 4 == 0:
            nn2 = int(0.25 * SR); t2 = np.arange(nn2) / SR
            clang = (np.sin(2 * np.pi * 540 * t2) + 0.6 * np.sin(2 * np.pi * 1310 * t2) + 0.3 * np.sin(2 * np.pi * 2030 * t2)) * np.exp(-t2 / 0.07)
            add(clang, b, 0.18)
    rng = np.random.default_rng(53)
    def clack(g=1.0):
        nn = int(0.3 * SR); tt = np.arange(nn) / SR
        return g * ((np.sin(2 * np.pi * 180 * tt) * np.exp(-tt / 0.05) * 1.2) + rng.standard_normal(nn) * np.exp(-tt / 0.012) * 0.9 + np.sin(2 * np.pi * 880 * tt) * np.exp(-tt / 0.03) * 0.5)
    def boom():
        nn = int(0.45 * SR); tt = np.arange(nn) / SR
        return np.sin(2 * np.pi * (70 + 60 * np.exp(-tt / 0.04)) * tt) * np.exp(-tt / 0.12) + rng.standard_normal(nn) * np.exp(-tt / 0.03) * 0.35
    for s in ep.segs:
        if s['id'] == 'sol':
            add(clack(0.5), s['t0'], 0.3)                               # 버튼 '딸깍'
            nn = int(2 * ep.beat * SR); tt = np.arange(nn) / SR         # 코일이 자석이 되는 '우웅'
            add(np.sin(2 * np.pi * 60 * tt * (1 + 0.2 * tt / tt[-1])) * np.sin(np.pi * tt / tt[-1]) ** 2, s['t0'] + ep.beat, 0.25)
        if s['id'] == 'pin':
            add(clack(0.7), s['t0'] + 3 * ep.beat, 0.3)                 # 톱니가 들어가는 '철컥'
            add(clack(1.0), s['t0'] + 6 * ep.beat, 0.5)                 # 구리판이 붙는 '탁' + 불꽃
            nn = int(0.25 * SR); add(rng.standard_normal(nn) * np.exp(-np.arange(nn) / SR / 0.05), s['t0'] + 6 * ep.beat, 0.3)
        if s['id'] == 'clutch1':
            for bb in np.arange(FIRE_B, 8, 0.5): add(boom(), s['t0'] + bb * ep.beat, 0.34 if bb % 1 == 0 else 0.2)     # 엔진 점화 '부릉'
        if s['id'] == 'clutch2':
            for bb in np.arange(0, 4, 0.5): add(boom(), s['t0'] + bb * ep.beat, 0.26 if bb % 1 == 0 else 0.16)
            add(clack(0.8), s['t0'] + 2.4 * ep.beat, 0.35)              # 피니언이 빠지는 '철컥'
    # 장 바뀔 때 휙
    for s in ep.segs[1:]:
        if s.get('keep'): continue
        nn = int(0.35 * SR); nz = np.random.default_rng(int(s['t0'] * 10)).standard_normal(nn) * np.sin(np.linspace(0, np.pi, nn)) ** 2
        add(nz * 0.5, max(0, s['t0'] - 0.2), 0.25)
    mix = a + out.astype(np.float32)
    mix = np.tanh(mix * 1.1); mix = mix / max(1e-6, np.abs(mix).max()) * 0.85
    return mix.astype(np.float32)

# ---------------- 코어에 붙이기(파일은 안 고침, 이 편을 그릴 때만 작동) ----------------
if not getattr(dp3_core.Episode3, '_starter_patched', False):
    _orig_compose = dp3_core.Episode3.compose
    def _compose(self, nat, cx, s, i, u, loop):
        img = _orig_compose(self, nat, cx, s, i, u, loop)
        hook = getattr(self.m, 'overlay', None) if getattr(self.m, '__name__', '') == __name__ else None
        return hook(img, cx, s, i, u, loop) if hook else img
    dp3_core.Episode3.compose = _compose
    _orig_music = dp_core.Episode.music
    def _music(self):
        a = _orig_music(self); hook = getattr(self.m, 'extra_audio', None) if getattr(self.m, '__name__', '') == __name__ else None
        return hook(self, a) if hook else a
    dp_core.Episode.music = _music
    dp3_core.Episode3._starter_patched = True
