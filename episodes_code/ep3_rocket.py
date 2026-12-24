"""원리 #54 로켓 엔진 터보펌프 — 2세대 3D 도트, 속도 사다리(2h). 하늘 기계 묶음.
기준 엔진: RS-25(우주왕복선 주엔진)의 고압 연료 터보펌프(HPFTP). 단위 1 = 100mm, 축은 세로(y), 터빈이 위·펌프가 아래(실제 엔진처럼 매달린 자세).
실제 숫자(위키백과 RS-25, 확인 2026-12-24): HPFTP 약 35,360rpm · 71,140마력(53.05MW) · 1.9→45MPa · 원심 펌프 3단 + 뜨거운 가스 터빈 2단 · 크기 약 550×1,100mm,
연소실 20.64MPa · 3,300°C, 노즐 목 지름 10.3in(0.26m) · 끝 지름 90.7in(2.30m) · 노즐 길이 3.1m, 엔진 길이 4.3m, 진공 비추력 452.3초(4.436km/s),
진공 추력 2,279kN, 추진제 514.49kg/s. 연료를 조금 먼저 태운 가스(예연소기)로 터빈을 돌리고 그 가스도 연소실로 보내는 다단 연소.
가정(그림용): 임펠러 지름 300mm, 터빈 원판 210mm·날개 끝 280mm, 날개 수(임펠러 8, 터빈 20), 축 지름 64mm, 연소실 안지름 450mm, 배관 위치. 산소 쪽 펌프·저압 펌프는 생략.
곡 beats/n-rocket 90bpm(1박 0.667초) 14마디 37.3초.
속도 사다리: 실제(1마디) → 3,143배 느리게(한 바퀴 8박) → 1,572 → 786 → 393 → 196 → 실제(3마디). 매 장 2배 빨라지고 부품은 안(날개 바퀴)→밖(노즐).
코어(dp3_core)는 안 고침: 이 모듈을 그릴 때만 compose 뒤에 속도 계기판·장 제목을 덧그리고, 음악에 펌프 소리를 더함."""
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
NEXT_TEXT = '다음 원리: 풍력발전기는 어떻게 전기를 만들까?'
SCENE_Y = 120
BEAT_FLASH = 1.5      # 박 번쩍임(코어 기본 1.0): 넘어가는 장면이 많아 박 강세를 조금 더 또렷하게

# ---------------- 실제 숫자(모두 여기서 계산) ----------------
PUMP_RPM = 35360                     # HPFTP
REV_S = PUMP_RPM / 60                # 589.3 바퀴/초
REV_MS = 1000 / REV_S                # 1.70 ms
POWER_HP = 71140; POWER_MW = 53.05
CAR_HP = 150                         # 비교용 가정
CARS = POWER_HP / CAR_HP             # 474대
ATM = 0.101325                       # MPa
P_IN, P_OUT, P_CH = 1.9, 45.0, 20.64 # MPa
P_IN_ATM, P_OUT_ATM, P_CH_ATM = P_IN / ATM, P_OUT / ATM, P_CH / ATM   # 19, 444, 204
P_RATIO = P_OUT / P_CH               # 2.2
SEA_M_PER_ATM = 10.33 / 1.025        # 바닷물 1기압 = 약 10.08m
DEPTH_KM = P_CH_ATM * SEA_M_PER_ATM / 1000   # 약 2.1km
T_CH = 3300                          # °C
THROAT_MM = 10.3 * 25.4              # 261.6
EXIT_MM = 90.7 * 25.4                # 2303.8
AREA_RATIO = (EXIT_MM / THROAT_MM) ** 2      # 77.5
ISP = 452.3; G0 = 9.80665
VE = ISP * G0                        # 4,436 m/s
THRUST_KN = 2279.0
THRUST_TF = THRUST_KN * 1000 / G0 / 1000     # 232톤
MDOT = 514.49                        # kg/s
PUMP_D_CM, PUMP_L_CM = 55, 110
BPM = 90.0; BEAT = 60 / BPM
REAL_PERIOD = 1 / REV_S              # 한 사이클 = 축 한 바퀴
CYCLE_BEATS = 1
LADDER = [8, 4, 2, 1, 0.5]           # 한 바퀴에 걸리는 박 수(매 장 2배 빨라짐)
RATIOS = [s * BEAT / REAL_PERIOD for s in LADDER]          # 3143, 1572, 786, 393, 196
SHOW_RPM = [PUMP_RPM / r for r in RATIOS]                  # 11.25, 22.5, 45, 90, 180
def r0(v): return int(math.floor(v + 0.5))
def slowlab(r): return f'{r0(r):,}배 느리게'
REAL_BARS = 1
MT0 = REAL_BARS * 4 * BEAT / REAL_PERIOD                   # 첫 장면에서 돈 바퀴 수(사다리 장은 0°에서 시작)

SEGMENTS = [
    dict(id='real', bars=REAL_BARS, label='실제 속도', slow=REAL_PERIOD / BEAT,
         caps=[(0, '로켓 펌프', f'1초 {REV_S:.0f}바퀴', f'A rocket fuel pump: {REV_S:.0f} turns a second')]),
    dict(id='imp', bars=2, slow=LADDER[0], label=slowlab(RATIOS[0]), q='무엇이 연료를 밀까?', a='날개 바퀴 3단이 휘둘러서',
         caps=[(0, '속을 열면', '날개 바퀴 3개', 'Inside: three impellers'), (1, '날개가 연료를', '밖으로 휘둘러', 'Vanes fling the fuel outward'),
               (2, '휘둘린 만큼', '압력이 올라', 'Flung harder, pressed harder'), (3, '들어올 땐', f'{P_IN_ATM:.0f}기압', f'In: {P_IN_ATM:.0f} atm'),
               (4, '한 단 또 한 단', '계속 세게', 'Stage after stage'), (5, '3단을 나오면', f'{P_OUT_ATM:.0f}기압', f'Out: {P_OUT_ATM:.0f} atm'),
               (6, '이게 바로', '원심 펌프', 'A centrifugal pump'), (7, '실제 한 바퀴는', f'{REV_MS:.1f}ms', f'Really: {REV_MS:.1f} ms a turn')]),
    dict(id='turb', bars=2, slow=LADDER[1], label=slowlab(RATIOS[1]), q='펌프는 누가 돌릴까?', a='같은 축 위쪽의 터빈',
         caps=[(0, '펌프는 누가', '돌릴까?', 'Who spins the pump?'), (1, '같은 축 위쪽', '터빈이야', 'A turbine on the same shaft'),
               (2, '뜨거운 가스가', '날개를 밀어', 'Hot gas pushes the blades'), (3, '터빈이 돌면', '펌프도 돌아', 'Turbine turns, pump turns'),
               (4, '이 터빈 힘이', f'{POWER_HP:,}마력', f'{POWER_HP:,} horsepower'), (5, f'{CAR_HP}마력 차', f'{CARS:.0f}대 힘', f'Like {CARS:.0f} cars of {CAR_HP} hp'),
               (6, '그런데 크기는', f'지름 {PUMP_D_CM}cm', f'Yet only {PUMP_D_CM} cm wide'), (7, '그 가스는', '어디서 올까?', 'Where does the gas come from?')]),
    dict(id='pre', bars=2, slow=LADDER[2], label=slowlab(RATIOS[2]), q='뜨거운 가스는 어디서?', a='연료를 조금 먼저 태워서',
         caps=[(0, '터빈 위에', '작은 방 하나', 'A small chamber on top'), (1, '이름은', '예연소기', 'The preburner'),
               (2, '반전!', '연료를 먼저 태워', 'Twist: it burns fuel first'), (3, '조금 태운 가스로', '터빈을 돌려', 'That gas spins the turbine'),
               (4, '연료로 펌프 돌려', '연료를 미는 셈', 'Fuel pumps the fuel'), (5, '쓰고 난 가스도', '안 버려', 'The used gas is not wasted'),
               (6, '그대로', '연소실로 보내', 'It goes on to the main chamber'), (7, '이게 바로', '다단 연소', 'Staged combustion')]),
    dict(id='cham', bars=2, slow=LADDER[3], label=slowlab(RATIOS[3]), q='왜 그렇게 세게 밀까?', a=f'연소실이 {P_CH_ATM:.0f}기압이라서',
         caps=[(0, '왜 그렇게', '세게 밀까?', 'Why push so hard?'), (1, '연소실 안은', f'{P_CH_ATM:.0f}기압', f'The chamber: {P_CH_ATM:.0f} atm'),
               (2, '더 약하게 밀면', '못 들어가', 'Push less and nothing gets in'), (3, '그래서 펌프는', f'{P_OUT_ATM:.0f}기압', f'So the pump makes {P_OUT_ATM:.0f} atm'),
               (4, '연소실의', f'{P_RATIO:.1f}배 압력', f'{P_RATIO:.1f} times the chamber'), (5, '연료는 먼저', '벽을 식히고', 'Fuel cools the wall first'),
               (6, '분사기로', '뿜어져 들어가', 'Then sprays in'), (7, '안은 무려', f'{T_CH:,}°C', f'Inside: {T_CH:,} C')]),
    dict(id='noz', bars=2, slow=LADDER[4], label=slowlab(RATIOS[4]), q='불은 어떻게 힘이 될까?', a='좁혔다 넓혀서 가스를 가속',
         caps=[(0, '불은 어떻게', '힘이 될까?', 'How does fire become push?'), (1, '좁은 목을', '지나면서', 'Through a narrow throat'),
               (2, '소리보다', '빨라지고', 'It goes supersonic'), (3, '넓어질수록', '더 빨라져', 'Wider means faster'),
               (4, '목 지름', f'{THROAT_MM / 10:.0f}cm', f'Throat: {THROAT_MM / 10:.0f} cm'), (5, '끝 지름', f'{EXIT_MM / 1000:.1f}m', f'Exit: {EXIT_MM / 1000:.1f} m'),
               (6, '뿜는 속도', f'초속 {VE / 1000:.1f}km', f'Exhaust: {VE / 1000:.1f} km a second'), (7, '그 반작용이', '추력', 'The kickback is thrust')]),
    dict(id='end', bars=3, label='실제 속도', slow=REAL_PERIOD / BEAT, q='그래서 로켓은?', a='밀어 넣는 힘 = 로켓의 힘',
         caps=[(0, f'1초에 {REV_S:.0f}바퀴', '펌프가 돌고', f'{REV_S:.0f} turns a second'), (1, f'{P_OUT_ATM:.0f}기압으로', '연료를 밀어', f'{P_OUT_ATM:.0f} atm of push'),
               (2, '조금 태워', '터빈을 돌리고', 'Burn a little: spin the turbine'), (3, '다 태워', '노즐로 뿜어', 'Burn it all: out the nozzle'),
               (4, '1초에 태우는 양', f'{MDOT:.0f}kg', f'{MDOT:.0f} kg burned each second'), (5, '추력은', f'{THRUST_TF:.0f}톤', f'Thrust: {THRUST_TF:.0f} tonnes'),
               (6, '세게 밀어 넣어야', '세게 날아가', 'Push hard in, fly hard out'), (7, f'1초 {REV_S:.0f}바퀴', '그게 터보펌프', f'{REV_S:.0f} turns a second: the turbopump')]),
]
SFX = {'*': []}   # 효과음은 아래 extra_audio에서 직접 합성

# ---------------- 재료 ----------------
MATS = dict(_LM)
MATS['hsg'] = ramp('1a1e2c', '2c3246', '444c64', '626c88', '8a94ae', 'd0d8e8')       # 펌프 하우징(알루미늄·티타늄)
MATS['hot'] = ramp('1c1210', '34201a', '553024', '7a4630', 'a8623e', 'e8a878')       # 터빈 쪽 내열 합금
MATS['imp'] = ramp('14202c', '203448', '30506c', '467294', '6a9cc0', 'c8e8ff')       # 임펠러(티타늄, 차가운 푸른빛)
MATS['vane'] = ramp('1c3044', '2c4c68', '44749a', '68a2cc', '9ed0f0', 'e8f8ff')
MATS['mark'] = ramp('5a1c00', '8e3204', 'c44e0a', 'f77622', 'feae34', 'fff0b0')      # 표시 날개(주황)
MATS['disk'] = ramp('1e1612', '36261e', '54382a', '7c5238', 'ac7a52', 'f0c090')      # 터빈 원판
MATS['noz'] = ramp('18120e', '2a2018', '403024', '5c4634', '806650', 'c0a888')       # 노즐(냉각관 다발)
MATS['liner'] = ramp('2e1006', '5a220c', '8e3a14', 'c45a22', 'ec8a3e', 'ffd09a')     # 연소실 구리 합금 벽
MATS['plume'] = ramp('0a1636', '14306a', '2456a4', '3e86d8', '86c8f0', 'f0fbff')     # 수소 불꽃(옅은 파랑)
MATS['flame'] = ramp('a02a00', 'e05a08', 'ff9420', 'ffd060', 'fff4b0', 'ffffff')
MATS['fuelp'] = ramp('0a1636', '122a62', '1a4496', '2a66c4', '4e92e6', 'b4dcff')
MATS['oxp'] = ramp('0a2010', '12381a', '1c5a28', '2a823a', '44aa52', 'a8f0a0')
MATS['blurm'] = ramp('1c2c3c', '2c4860', '3e6688', '5a8cb4', '86b8dc', 'd8f0ff')
MATS['_shiny'] = set(_LM['_shiny']) | {'imp', 'hsg'}

C_FUEL = hx('2ce8f5'); C_OX = hx('63c74d'); C_GAS = hx('feae34'); C_HOTG = hx('f77622'); C_WHITE = hx('ffffff'); C_YEL = hx('fee761')

# ---------------- 치수(단위 100mm) ----------------
PX, PY = -7.0, 35.0                      # 터보펌프 축 위치(가운데 높이)
R_HSG = PUMP_D_CM / 20                   # 2.75
STG_Y = (-3.4, -1.8, -0.2)               # 임펠러 3단(축 좌표)
R_IMP = 1.5
TRB_Y = (3.8, 2.9)                       # 터빈 1단, 2단(가스는 위에서 아래로)
R_DISK, R_TIP = 1.05, 1.4
N_VANE, N_BLADE = 8, 20
YT = 30.7; RT = THROAT_MM / 200; RE = EXIT_MM / 200; R_CH = 2.25; Y_INJ = 36.2
def rw(y):
    """연소실·노즐 안쪽 반지름(높이 y)."""
    y = np.asarray(y, float)
    k = np.clip((y - YT) / 2.9, 0, 1); conv = RT + (R_CH - RT) * (k * k * (3 - 2 * k))
    s = np.clip((YT - y) / YT, 0, 1.6); bell = RT + (RE - RT) * (1.6 * s - 0.6 * s * s)
    return np.where(y >= YT, conv, bell)

def loop(prof, n, mat, **kw):
    """닫힌 단면(r, y)을 축 둘레로 돌린 고리. 방향을 시계 반대로 맞춰 단면이 바르게 칠해지게."""
    P = [tuple(p) for p in prof]
    a = sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P)))
    if a < 0: P = P[::-1]
    return lathe(P + [P[0]], n, mat, close=False, **kw)
def ring(r_in, r_out, y0, y1, n, mat, **kw): return loop([(r_in, y0), (r_out, y0), (r_out, y1), (r_in, y1)], n, mat, **kw)
def PM(th=0.0): return chain(T(PX, PY, 0), Ry(th))

def pipe(pts, r, mat, n=8, **kw):
    """꺾은선을 따라가는 둥근 관."""
    P = np.asarray(pts, float); V = []; F = []
    for i in range(len(P)):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]); d /= np.linalg.norm(d)
        a = np.cross(d, (0, 0, 1.0))
        if np.linalg.norm(a) < 1e-6: a = np.cross(d, (1.0, 0, 0))
        a /= np.linalg.norm(a); b = np.cross(d, a)
        for k in range(n):
            t = 2 * math.pi * k / n; V.append(P[i] + r * (math.cos(t) * a + math.sin(t) * b))
    for i in range(len(P) - 1):
        for k in range(n):
            k2 = (k + 1) % n; F += [(i * n + k, i * n + k2, (i + 1) * n + k2), (i * n + k, (i + 1) * n + k2, (i + 1) * n + k)]
    return Mesh(np.array(V), F, mat, **kw)

# ---------------- 도는 부분(축 + 임펠러 3 + 터빈 원판 2) ----------------
def rotor(th, blur=False, frame=0):
    ms = []; M = PM(th)
    ms.append(cyl(0.32, 8.55, 12, 'steel', y0=-4.6, oid=100).xf(M))
    ms.append(lathe([(0, -5.0), (0.3, -4.75), (0.34, -4.5), (0, -4.5)], 10, 'steel', close=False, oid=100).xf(M))
    for j, ys in enumerate(STG_Y):
        hub = [(0.33, -0.45), (0.5, -0.45), (0.62, -0.2), (0.9, 0.12), (R_IMP, 0.26), (R_IMP, 0.42), (0.33, 0.42)]
        ms.append(loop(hub, 20, 'imp', oid=101 + j).xf(chain(M, T(0, ys, 0))))
        if blur:
            pat = lambda P, f=frame, j=j: np.where(hash01(np.floor(P[:, 1] * 9) + f * 3.1 + j, 2) > 0.55, 1, -1)
            ms.append(ring(0.6, R_IMP - 0.03, -0.3, 0.24, 20, 'blurm', oid=110 + j, pattern=pat).xf(chain(M, T(0, ys, 0))))
        else:
            for k in range(N_VANE):
                mat = 'mark' if k == 0 else 'vane'
                v = box(0.86, 0.56, 0.1, mat, oid=(120 if k == 0 else 110 + j))
                ms.append(v.xf(chain(M, T(0, ys - 0.02, 0), Ry(2 * math.pi * k / N_VANE - math.pi / 2), T(1.05, 0, 0), Ry(0.5))))
    for j, ys in enumerate(TRB_Y):
        ms.append(loop([(0.33, -0.2), (0.7, -0.24), (R_DISK, -0.2), (R_DISK, 0.2), (0.7, 0.24), (0.33, 0.2)], 24, 'disk', oid=130 + j).xf(chain(M, T(0, ys, 0))))
        if blur:
            pat = lambda P, f=frame, j=j: np.where(hash01(np.floor(P[:, 1] * 11) + f * 2.3 + j, 5) > 0.5, 1, -1)
            ms.append(ring(R_DISK, R_TIP, -0.19, 0.19, 24, 'hot', oid=134 + j, pattern=pat).xf(chain(M, T(0, ys, 0))))
        else:
            for k in range(N_BLADE):
                mat = 'mark' if k == 0 else 'hot'
                b = box(R_TIP - R_DISK, 0.4, 0.07, mat, oid=(121 if k == 0 else 134 + j))
                ms.append(b.xf(chain(M, T(0, ys, 0), Ry(2 * math.pi * k / N_BLADE - math.pi / 2), T((R_TIP + R_DISK) / 2, 0, 0), Rx(0.55 if j == 0 else -0.55))))
    return ms

CLIPZ = ((0, 0, 1), 0.0)
def pump_housing(clip=CLIPZ):
    """터보펌프 통(고정): 펌프 쪽 3단 칸막이 + 가운데 베어링 집 + 터빈 통 + 예연소기."""
    ms = []; M = PM()
    k = dict(clip=clip, cap='cut2')
    # 아래 입구 목 + 바깥 통
    ms.append(loop([(0.95, -5.5), (1.2, -5.5), (R_HSG, -4.35), (R_HSG, 0.75), (2.45, 0.75), (2.45, -4.2), (0.95, -5.2)], 28, 'hsg', oid=200, **k).xf(M))
    for j, ys in enumerate(STG_Y):
        ms.append(ring(0.95, 2.47, ys - 0.72, ys - 0.56, 28, 'hsg', oid=201, **k).xf(M))            # 앞 덮개(눈 구멍)
        if j < 2: ms.append(ring(0.42, 2.0, ys + 0.56, ys + 0.72, 28, 'hsg', oid=202, **k).xf(M))   # 칸막이(바깥으로 돌아 들어감)
    # 가운데(베어링 집)
    ms.append(loop([(0.44, 0.4), (2.47, 0.4), (R_HSG, 0.75), (R_HSG, 1.55), (2.2, 1.7), (0.44, 1.7)], 28, 'hsg', oid=203, **k).xf(M))
    for yb in (0.75, 1.35):
        ms.append(ring(0.33, 0.6, yb - 0.14, yb + 0.14, 14, 'steel', oid=204, clip=clip, cap='white').xf(M))
    # 터빈 통: 배기 모음 칸(넓음) → 날개 둘레(좁음) → 위 깔때기 → 예연소기
    kh = dict(clip=clip, cap='cutw')
    ms.append(loop([(2.0, 1.7), (2.35, 1.7), (2.35, 2.5), (1.9, 2.75), (1.9, 4.45), (1.5, 5.05), (1.5, 7.6), (1.2, 7.6), (1.2, 5.0), (1.48, 4.45), (1.48, 2.6), (2.0, 2.4)],
                   28, 'hot', oid=210, **kh).xf(M))
    ms.append(ring(1.44, 1.5, 3.25, 3.45, 24, 'hot', oid=211, **kh).xf(M))                         # 고정 날개 고리(1·2단 사이)
    for kk in range(16):
        a = 2 * math.pi * kk / 16
        ms.append(box(0.36, 0.2, 0.06, 'dark', oid=212, clip=clip).xf(chain(M, T(0, 3.35, 0), Ry(a), T(1.26, 0, 0), Rx(-0.5))))
    ms.append(loop([(0, 4.95), (0.5, 4.75), (0.95, 4.3), (1.02, 4.08), (0, 4.08)], 20, 'dark', oid=213, clip=clip, cap='dark').xf(M))   # 가스를 날개 쪽으로 벌리는 코
    ms.append(loop([(0, 7.6), (1.5, 7.6), (1.5, 7.9), (0.9, 8.25), (0, 8.25)], 20, 'hot', oid=214, **kh).xf(M))                         # 예연소기 뚜껑(분사기)
    ms.append(ring(0, 1.2, 7.3, 7.45, 16, 'steel', oid=215, clip=clip, cap='white').xf(M))                                              # 분사판
    return ms

def chamber(clip=CLIPZ, far=False):
    """주 연소실(구리 합금 벽 + 냉각 재킷) + 분사기 + 머리(뜨거운 가스 모음통) + 노즐."""
    ms = []
    ys = np.linspace(Y_INJ, 30.0, 14); inner = [(float(rw(y)), float(y)) for y in ys]
    outer = [(float(rw(y)) + 0.34, float(y)) for y in ys[::-1]]
    ms.append(loop(inner + outer, 32, 'liner', oid=300, clip=clip, cap='cutw',
                   pattern=lambda P: np.where((P[:, 1] * 2.2) % 1 < 0.2, -1, 0)))
    ys = np.concatenate([np.linspace(30.0, 22.0, 9), np.linspace(21.0, 0.0, 12)])
    inner = [(float(rw(y)), float(y)) for y in ys]; outer = [(float(rw(y)) + (0.8 if far else 0.42), float(y)) for y in ys[::-1]]
    tubes = lambda P: np.where((np.arctan2(P[:, 2], P[:, 0]) * 30 / math.pi) % 1 < 0.3, -1, 0)
    ms.append(loop(inner + outer, 40, 'noz', oid=301, clip=clip, cap='cutw', pattern=tubes, outline=not far))
    for yb in (27.0, 23.5, 19.5, 15.0, 10.0, 5.0, 0.4):                       # 띠(후프)
        r = float(rw(yb)) + (0.76 if far else 0.38)
        ms.append(ring(r, r + 0.34, yb - 0.22, yb + 0.22, 40, 'steel', oid=302, clip=clip, cap='white'))
    ms.append(ring(0, R_CH + 0.3, Y_INJ, Y_INJ + 0.3, 28, 'steel', oid=303, clip=clip, cap='white',
                   pattern=lambda P: np.where((P[:, 0] * 2.5) % 1 < 0.35, -2, 0)))
    head = [(2.6, Y_INJ - 0.1), (3.1, Y_INJ - 0.1), (3.1, 38.3), (1.7, 39.6), (0.75, 39.6), (0.75, 39.25), (1.45, 39.25), (2.6, 38.0)]
    ms.append(loop(head, 28, 'hsg', oid=304, clip=clip, cap='cut2'))
    ms.append(ring(0.48, 0.75, 39.25, 41.0, 14, 'oxp', oid=305, clip=clip, cap='green'))       # 산소 들어오는 목
    # 짐벌(위 받침)
    ms.append(box(2.4, 0.7, 2.4, 'dark', oid=306, clip=clip, cap='dark').xf(T(0, 42.2, 0)))
    ms.append(lathe([(0, 41.0), (0.9, 41.0), (0.5, 41.85), (0, 41.85)], 10, 'steel', close=False, oid=307, clip=clip, cap='white'))
    return ms

HOT_Y = PY + 2.05      # 터빈 배기 → 머리로 가는 굵은 관 높이
FUEL_Y = PY - 0.15     # 3단 출구 → 냉각 재킷으로 가는 관 높이
def piping(clip=CLIPZ):
    ms = []
    ms.append(tube(0.78, 0.6, 2.2, 14, 'hot', oid=320, clip=clip, cap='cutw').xf(chain(T(PX + 3.3, HOT_Y, 0), Rz(-math.pi / 2))))
    ms.append(tube(0.5, 0.36, 2.1, 12, 'fuelp', oid=321, clip=clip, cap='blue').xf(chain(T(PX + 3.55, FUEL_Y, 0), Rz(-math.pi / 2))))
    ms.append(ring(R_HSG - 0.05, R_HSG + 0.45, -0.6, 0.3, 28, 'hsg', oid=322, clip=clip, cap='cut2').xf(PM()))    # 3단 볼류트(모음 고리)
    # 연료 가지(왼쪽 바깥으로 올라가 예연소기로), 산소 가는 관, 아래 입구 관
    ms.append(pipe([(PX - 3.1, FUEL_Y, -0.5), (PX - 3.7, FUEL_Y, -0.5), (PX - 3.7, PY + 7.95, -0.5), (PX - 1.4, PY + 7.95, -0.5)], 0.22, 'fuelp', oid=323))
    ms.append(pipe([(PX + 1.4, PY + 7.95, -0.5), (-3.0, PY + 7.95, -0.5), (-3.0, 41.0, -0.5), (-0.6, 41.0, -0.5)], 0.2, 'oxp', oid=324))
    ms.append(pipe([(0.6, 41.0, -0.5), (6.0, 41.0, -0.5), (6.0, 36.5, -0.5), (9.5, 36.5, -0.5)], 0.42, 'oxp', oid=325))
    ms.append(tube(1.2, 0.95, 1.6, 16, 'fuelp', oid=326, clip=clip, cap='blue').xf(T(PX, PY - 6.3, 0)))
    ms.append(pipe([(PX, PY - 7.0, -0.2), (PX, PY - 8.2, -0.2), (PX - 2.0, PY - 9.4, -0.2), (PX - 7.0, PY - 9.4, -0.2)], 1.05, 'fuelp', oid=327, n=12))
    return ms

def gases(t, clip=CLIPZ, pre=True, plume=True, slow=1.0):
    """빛나는 것: 예연소기 불꽃, 주 연소실 불꽃, 노즐 속 가스, 아래로 뻗는 불기둥."""
    ms = []; sp = 9.0 * slow
    if pre:
        fl = lambda P: np.where(np.abs(P[:, 0] - PX) < 0.4, 1, 0) + np.where(np.sin(P[:, 1] * 3.0 + t * sp * 1.7 + 2 * np.sin((P[:, 0] - PX) * 4 + t * sp)) > 0.5, -1, 0) - 1
        ms.append(lathe([(0, 5.05), (0.6, 5.3), (1.02, 5.9), (1.05, 7.25), (0, 7.25)], 12, 'flame', close=False, emit=True, oid=400, clip=clip, pattern=fl, outline=False).xf(PM()))
    ys = np.linspace(Y_INJ - 0.05, YT, 10)
    fl2 = lambda P: np.where(np.abs(P[:, 0]) < 0.5 * rw(P[:, 1]), 1, 0) + np.where(np.sin(P[:, 1] * 1.7 + t * sp * 1.6 + 1.5 * np.sin(P[:, 0] * 2.2 + t * sp * 0.7)) > 0.55, -1, 0) - 1
    ms.append(lathe([(0, YT)] + [(float(rw(y)) * 0.86, float(y)) for y in ys[::-1]] + [(0, Y_INJ - 0.05)], 20, 'flame', close=False, emit=True, oid=401, clip=clip, pattern=fl2, outline=False))
    ys = np.linspace(YT, -24.0 if plume else 0.2, 26)
    def band(P):
        d = (YT - P[:, 1]); v = np.sin(d * 0.9 - t * sp * 2.6) + 0.5 * np.sin(d * 2.3 - t * sp * 4.0)
        return np.where(P[:, 1] > 27, 1, 0) + np.where(v > 0.95, 0, np.where(v < -0.9, -2, -1)) + np.where(np.abs(P[:, 0]) < 0.45 * rw(np.maximum(P[:, 1], 0)), 0, -1)
    def rg(y): return float(rw(y)) * 0.8 if y >= 0 else RE * 0.8 * (1 + 0.012 * (-y))
    ms.append(lathe([(0, float(ys[-1]))] + [(rg(y), float(y)) for y in ys[::-1]] + [(0, YT)], 28, 'plume', close=False, emit=True, oid=402, clip=clip, pattern=band, outline=False))
    return ms

# ---------------- 카메라 ----------------
def mkcam(target, yaw, elev, half, sy=280):
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    tg = np.asarray(target, float); D = 300.0
    fov = 2 * math.degrees(math.atan(half / D))
    f = -d; r = np.cross(f, (0.0, 1.0, 0.0)); r /= np.linalg.norm(r); up = np.cross(r, f)
    ppu = max(0.5, round(240 / half * 2) / 2)
    tg = tg + up * ((sy - 240) / ppu)
    return Cam(tg + d * D, tg, fov=fov)
CAM_MIX = 0.5
def _uw(cx):
    """카메라·장면 진행용 시간: 박 직후에 조금 더 가고 사이엔 덜 감(끊김 없이 이어짐, 박 경계에서 원래 값)."""
    bs = cx.beat_since; B = cx.beat
    return cx.u + CAM_MIX * (B * ease(min(1.0, bs / (0.3 * B))) - bs)
def seg_p(cx): return min(1.0, max(0.0, _uw(cx) / cx.seg_len))
def bt(cx): return _uw(cx) / cx.beat
def theta_of(cx): return 2 * math.pi * (cx.mt - MT0)
def beat_k(cx, dur=0.16): return max(0.0, 1 - cx.beat_since / dur)
BEAT_MIX, BEAT_WIN = 0.75, 0.3
def beat_shift(cx):
    """박자에 맞춘 시간 밀림: 움직임의 대부분을 박 직후 30%에 몰아 줌(박마다 '탁' 하고 가고, 사이엔 천천히). 박 경계에서 이어짐."""
    bs = cx.beat_since; B = cx.beat
    return BEAT_MIX * (B * ease(min(1.0, bs / (BEAT_WIN * B))) - bs)
def tb(cx): return cx.t + beat_shift(cx)
def theta_b(cx):
    """느린 장의 축 각도: 한 박 몫의 회전을 박 직후에 몰아서(평균 속도는 그대로)."""
    return theta_of(cx) + 2 * math.pi * beat_shift(cx) / (cx.seg['slow'] * cx.beat)

# ---------------- 2D 도구 ----------------
import re as _re
def runs_of(s):
    """11px 굵은 글꼴은 숫자 5가 6처럼 보여서, 숫자만 보통 글꼴을 한 칸 겹쳐 굵게(코어와 같은 방식)."""
    FB, FR = dp3_core.pfont(11, True), dp3_core.pfont(11, False)
    return [(r, FR if r[0].isdigit() else FB, 1 if r[0].isdigit() else 0) for r in _re.findall(r'\d+|\D+', s)]
_MD = ImageDraw.Draw(Image.new('L', (1, 1)))
def rtl(s): return sum(_MD.textlength(r, font=f) + fb for (r, f, fb) in runs_of(s))
def rdraw(d, xy, s, fill):
    x, y = xy
    for (r, f, fb) in runs_of(s):
        for k in range(fb + 1): d.text((x + k, y), r, font=f, fill=fill)
        x += d.textlength(r, font=f) + fb
_TM = {}
def tmask(s, size=11, bold=True):
    key = (s, size, bold)
    if key not in _TM:
        w = int(rtl(s)) + 4
        im = Image.new('L', (w, size + 8), 0); d = ImageDraw.Draw(im); d.fontmode = '1'; rdraw(d, (1, 1), s, 255)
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
    rect(img, x - 1, y - 1, x + 2, y + 2, C_WHITE)
def callout(img, text, px, py, bx, by, col=(255, 255, 255)):
    """흰 상자 + 가는 지시선(장마다 최대 2개)."""
    m = tmask(text); h, w = m.shape
    x0 = int(min(266 - w - 6, max(4, bx))); y0 = int(by)
    cxp = x0 + (w + 6) / 2
    line2(img, px, py, cxp if abs(px - cxp) > (w + 6) / 2 else px, y0 + (14 if py > y0 + 7 else 0), C_WHITE)
    rect(img, px - 1, py - 1, px + 2, py + 2, C_YEL)
    rect(img, x0 - 1, y0 - 1, x0 + w + 7, y0 + 15, (8, 8, 14))
    rect(img, x0, y0, x0 + w + 6, y0 + 14, col)
    ntext(img, text, x0 + 3, y0 + 1, (24, 20, 37), shadow=False)
def chipbox(img, text, x0, y0, bg='68386c', fg=(255, 255, 255)):
    w = tmask(text).shape[1]
    rect(img, x0 - 1, y0 - 1, x0 + w + 9, y0 + 16, (8, 8, 14)); rect(img, x0, y0, x0 + w + 8, y0 + 15, hx(bg))
    ntext(img, text, x0 + 4, y0 + 2, fg)
def faint_cta(img):
    """끝 구독 판을 첫 화면 배경에도 아주 흐리게(다시 볼 때도 보이게)."""
    x0, y0 = 14, 372
    rect(img, x0, y0, x0 + 44, y0 + 16, img[y0:y0 + 16, x0:x0 + 44].mean((0, 1)) * 0.6 + np.array([228, 59, 68]) * 0.2)
    ntext(img, '구독', x0 + 9, y0 + 2, tuple(int(v) for v in (img[y0 + 8, x0 + 2] * 0.5 + np.array([255, 255, 255]) * 0.3)), shadow=False)

def stars_bg(fr, t, speed):
    """배경 별(우주로 올라가는 중): 실제 속도에선 아래로 빠르게 흐르고, 느린 장에선 천천히."""
    img = fr.col; m = fr.oid == 0
    for k in range(46):
        x = int(hash01(k, 1) * 270); sp = (14 + 40 * hash01(k, 2)) * speed
        y = int((hash01(k, 3) * 480 + t * sp) % 480)
        L = int(min(9, 1 + sp * 0.05)); c = hx('8b9bb4') if k % 3 else hx('c0cbdc')
        for j in range(L):
            yy = y - j
            if 0 <= yy < 480 and m[yy, x]: img[yy, x] = c * (1 - 0.5 * j / max(1, L))

# ---------------- 흐름 점(길을 따라가는 점들) ----------------
def path_pts(path, s):
    """꺾은선 path 위에서 길이 비율 s(0~1 배열) 자리의 점."""
    P = np.asarray(path, float); d = np.linalg.norm(np.diff(P, axis=0), axis=1); c = np.concatenate([[0], np.cumsum(d)])
    x = np.clip(np.asarray(s, float), 0, 1) * c[-1]
    return np.stack([np.interp(x, c, P[:, k]) for k in range(P.shape[1])], 1)
def pump_path(side):
    """펌프 속 연료 길(축 좌표 r,y → 세계): 눈으로 들어가 → 날개 끝 → 바깥으로 돌아 → 다음 단 눈."""
    L = [(0.62, -6.4), (0.62, -4.3)]
    for j, ys in enumerate(STG_Y):
        L += [(0.72, ys - 0.5), (0.8, ys - 0.22), (R_IMP + 0.1, ys + 0.02), (2.22, ys + 0.02)]
        if j < 2: L += [(2.24, ys + 0.82), (0.72, ys + 0.82)]
    return [(PX + side * r, PY + y, 0.05) for (r, y) in L]
FUEL_R = pump_path(1) + [(PX + 3.2, FUEL_Y, 0.05), (-2.42, FUEL_Y, 0.05), (-2.42, Y_INJ + 0.15, 0.05), (-1.5, Y_INJ + 0.15, 0.05), (-1.3, Y_INJ - 0.9, 0.05)]
FUEL_L = pump_path(-1) + [(PX - 3.1, FUEL_Y, 0.05), (PX - 3.7, FUEL_Y, 0.05), (PX - 3.7, PY + 7.95, 0.05), (PX - 0.5, PY + 7.95, 0.05), (PX - 0.4, PY + 7.0, 0.05)]
OX_PRE = [(-0.6, 41.0, 0.05), (-3.0, 41.0, 0.05), (-3.0, PY + 7.95, 0.05), (PX + 0.5, PY + 7.95, 0.05), (PX + 0.4, PY + 7.0, 0.05)]
OX_MAIN = [(9.5, 36.5, 0.05), (6.0, 36.5, 0.05), (6.0, 41.0, 0.05), (0.0, 41.0, 0.05), (0.0, 39.0, 0.05), (0.9, 37.6, 0.05), (0.9, Y_INJ - 0.9, 0.05)]
def gas_path(side):
    L = [(0.4, 6.6), (0.6, 5.3), (1.28, 4.5), (1.28, 2.55), (1.75, 2.1)]
    P = [(PX + side * r, PY + y, 0.05) for (r, y) in L]
    if side > 0: P += [(PX + 2.4, HOT_Y, 0.05), (-2.9, HOT_Y, 0.05), (-1.9, HOT_Y + 0.3, 0.05), (-1.7, Y_INJ + 0.2, 0.05), (-1.6, Y_INJ - 1.0, 0.05)]
    else: P += [(PX - 2.1, PY + 2.0, 0.05)]
    return P
GAS_R, GAS_L = gas_path(1), gas_path(-1)
def ppu_of(fr): return 240.0 / fr.cam.ortho
def dots(fr, P, col):
    """흐름 점: 가까이선 3칸 + 어두운 테두리, 멀리선 2칸·1칸."""
    q = ppu_of(fr); P = np.asarray(P, float)
    if q >= 26:
        S_, _ = fr.cam.proj(P); P0 = P.copy()
        img = fr.col; H, W = img.shape[:2]
        xs = np.round(S_[:, 0]).astype(int); ys = np.round(S_[:, 1]).astype(int)
        for (x, y) in zip(xs, ys):
            if 2 <= x < W - 3 and 2 <= y < H - 3:
                img[y - 1:y + 3, x:x + 2] = (10, 12, 26); img[y:y + 2, x - 1:x + 3] = (10, 12, 26)
        points(fr, P, col, 2, depth=False)
    else:
        points(fr, P, col, 2 if q >= 7 else 1, depth=False)
def flow(fr, path, t, n, speed, col, size=2, lo=0.0, hi=1.0, phase=0.0):
    s = lo + ((np.arange(n) / n + t * speed + phase) % 1.0) * (hi - lo)
    dots(fr, path_pts(path, s), col)
def exhaust(fr, t, n=70, speed=1.0, y_end=-8.0):
    """연소실에서 노즐 끝까지: 목을 지나며 점점 빨라지는 가스 점(색: 흰노랑 → 옅은 파랑)."""
    k = np.arange(n); tau = (hash01(k, 7) + t * speed * (0.8 + 0.4 * hash01(k, 8))) % 1.0
    y = (Y_INJ - 0.4) - (Y_INJ - 0.4 - y_end) * tau ** 2.1
    u = (hash01(k, 9) * 2 - 1) * 0.8
    r = np.where(y >= 0, rw(y), RE * (1 + 0.012 * (-y))) * u
    P = np.stack([r, y, np.full(n, 0.06)], 1)
    hot = y > YT - 1
    col = np.where(hot[:, None], C_WHITE[None], hx('c8f0ff')[None])
    points(fr, P, col, 2 if ppu_of(fr) >= 7 else 1, depth=False)
    # 빠른 곳엔 꼬리(속도선)
    for j in np.nonzero(y < YT - 2)[0][::2]:
        L = min(3.0, 0.25 * (YT - y[j]) * 0.4 + 0.4)
        line3(fr, P[j], P[j] + np.array([0, L, 0]), hx('86c8f0'), depth=False)

# ---------------- 장면 ----------------
_static = {}
def S(key, fn):
    if key not in _static: _static[key] = fn()
    return _static[key]
def render3(ms, cam): return render(ms, cam, MATS, bg=BG)
def P2(cam, p):
    s, _ = cam.proj(np.asarray([p], float)); return float(s[0][0]), float(s[0][1])
def PW(r, y, side=1, z=0.05): return (PX + side * r, PY + y, z)

def draw_real(cx):
    """실제 속도: 날아가는 엔진 전체(앞 반쪽 뗌). 펌프는 흐려질 만큼 빠르고, 불기둥이 아래로."""
    T_ = tb(cx)
    end = cx.seg['id'] == 'end'
    TG0 = np.array((-2.6, 31.2, 0.0)); H0 = 26.0
    if end:
        k = ease(min(1.0, bt(cx) / 4.0))
        tg = lerp((PX + 1.2, PY + 0.8, 0), TG0, k); half = float(math.exp(lerp(math.log(11.0), math.log(H0), k)))
    else:
        tg = TG0; half = H0
    tg = np.asarray(tg, float) + np.array([0.12 * math.sin(T_ * 2.3), 0.1 * math.sin(T_ * 3.1), 0])    # 추력으로 떨리는 느낌
    cam = mkcam(tg, 0, 14.4775, half, sy=290)
    ms = list(S('stat', lambda: pump_housing() + chamber() + piping()))
    ms += rotor(0.0, blur=True, frame=int(T_ * 30)) + gases(T_, slow=1.0)
    fr = render3(ms, cam); img = fr.col
    stars_bg(fr, T_, 6.0)
    exhaust(fr, T_, n=80, speed=2.6, y_end=-14.0)
    flow(fr, FUEL_R, T_, 30, 1.9, C_FUEL)
    flow(fr, FUEL_L, T_, 26, 1.9, C_FUEL)
    flow(fr, GAS_R, T_, 16, 2.4, C_GAS)
    flow(fr, OX_MAIN, T_, 16, 1.9, C_OX)
    # 펌프 축 둘레 속도선
    ppu = ppu_of(fr)
    for j in range(3):
        for ys in STG_Y + TRB_Y:
            cxp, cyp = P2(cam, (PX, PY + ys, 0)); rr = (R_IMP if ys < 1 else R_TIP) * ppu
            a0 = T_ * 31 + j * 2.1 + ys
            xa = cxp + rr * math.cos(a0); xb = cxp + rr * math.cos(a0 + 0.7)
            if math.sin(a0) > -0.2: line2(img, xa, cyp + 1, xb, cyp + 1, C_WHITE if j == 0 else hx('c0cbdc'))
    k = beat_k(cx)
    if k > 0:
        xs, ys_ = P2(cam, (PX + R_HSG, FUEL_Y, 0.1)); star(img, xs, ys_, 4 + 8 * (1 - k), C_YEL)
        xs, ys_ = P2(cam, (0, YT, 0.1)); star(img, xs, ys_, 5 + 10 * (1 - k), C_YEL)
    if not end or bt(cx) > 4: faint_cta(img)
    if end and bt(cx) >= 8:      # 끝 판 위: 주황 '구독 + 댓글' 알약 + 보상 한 줄(2g)
        age = cx.u - 8 * cx.beat; dy = int(max(0, 1 - age / 0.15) * 8)
        w = tmask('구독 + 댓글').shape[1]
        rect(img, 22, 255 + dy, 22 + w + 12, 272 + dy, (8, 6, 14)); rect(img, 23, 256 + dy, 22 + w + 11, 271 + dy, hx('f77622'))
        ntext(img, '구독 + 댓글', 29, 258 + dy, (24, 20, 37), shadow=False)
        ntext(img, '댓글에 "다음" 남기면 출처 전체', 26, 276 + dy, C_WHITE)
    if end and 1.0 <= bt(cx) < 7.8:
        xs, ys_ = P2(cam, (PX - R_HSG, PY - 2.0, 0.1)); callout(img, '터보펌프', xs, ys_, 8, 204)
        xs, ys_ = P2(cam, (float(rw(26.0)) + 0.4, 26.0, 0.1)); callout(img, '노즐', xs, ys_, 206, 372)
    return img

def pressure_gauge(img, x0, y0, x1, y1, frac, hit):
    rect(img, x0 - 1, y0 - 1, x1 + 1, y1 + 1, hx('8b9bb4')); rect(img, x0, y0, x1, y1, (14, 16, 30))
    h = int((y1 - y0 - 2) * frac)
    rect(img, x0 + 1, y1 - 1 - h, x1 - 1, y1 - 1, C_YEL if hit > 0 else hx('f77622'))
    for k in range(1, 3):
        yy = y1 - 1 - int((y1 - y0 - 2) * k / 3); rect(img, x0 + 1, yy, x1 - 1, yy + 1, hx('3a4466'))

def draw_imp(cx):
    """① 날개 바퀴: 1단에 붙어 있다가 3단까지 천천히 올라가며 빠짐. 한 박에 날개 하나(45°)씩 '탁'."""
    T_ = tb(cx)
    th = theta_b(cx); b = bt(cx); p = ease(seg_p(cx))
    tg = lerp((PX, PY + STG_Y[0] - 0.1, 0), (PX + 0.5, PY - 1.9, 0), p); half = float(lerp(5.2, 9.6, p))
    cam = mkcam(tg, 0, 14.4775, half, sy=292)
    ms = list(S('stat', lambda: pump_housing() + chamber() + piping())) + rotor(th) + gases(T_, slow=0.3, plume=False)
    fr = render3(ms, cam); img = fr.col
    stars_bg(fr, T_, 0.3)
    # 연료 점: 길을 따라 흐르고, 박마다 한 걸음 더 밀려 감
    step = 0.16 * (math.floor(b) + ease(min(1.0, (b % 1) * 2.5)))
    for path in (FUEL_R, FUEL_L):
        flow(fr, path, T_, 38, 0.05, C_FUEL, lo=0.0, hi=0.74, phase=step)
    # 날개 끝에서 튀는 물방울(박 직후)
    k = beat_k(cx, 0.22)
    stage = 0 if b < 4 else 1 if b < 5 else 2
    if k > 0:
        for side in (-1, 1):
            xs, ys_ = P2(cam, PW(R_IMP + 0.15, STG_Y[stage] + 0.02, side)); star(img, xs, ys_, 4 + 8 * (1 - k), C_YEL)
    # 압력 막대(들어올 때 → 3단 뒤)
    frac = [0.04, 0.04, 0.04, 0.04, 0.36, 0.68, 1.0, 1.0, 1.0][min(8, int(b))]
    if b >= 3:
        pressure_gauge(img, 236, 300, 248, 388, frac, k)
        ntext(img, f'{P_OUT_ATM:.0f}', 228, 288, C_YEL if b >= 5 else hx('5a6988'), center=False)
        ntext(img, f'{P_IN_ATM:.0f}기압', 214, 390, hx('c0cbdc'))
    xs, ys_ = P2(cam, PW(1.2, STG_Y[0] - 0.05, 1)); callout(img, '날개 바퀴', xs, ys_, 176, 206)
    xs, ys_ = P2(cam, PW(0.62, STG_Y[0] - 0.9, -1)); callout(img, '연료', xs, ys_, 10, 330, col=(180, 240, 250))
    if b < 3 or b >= 7: chipbox(img, f'실제 시간: 한 바퀴 {REV_MS:.1f}ms', 10, 188)
    return img

def draw_turb(cx):
    """② 터빈: 축을 따라 위로 올라가 터빈 원판 2장. 뜨거운 가스가 위에서 내려와 날개를 밀고, 한 박에 90°."""
    T_ = tb(cx)
    th = theta_b(cx); b = bt(cx); p = ease(seg_p(cx))
    tg = lerp((PX, PY + 0.6, 0), (PX, PY + 3.4, 0), ease(min(1.0, b / 3.0))); half = float(lerp(8.4, 5.6, ease(min(1.0, b / 3.0))) + 1.6 * ease((b - 5) / 3.0))
    cam = mkcam(tg, 0, 30.0, half, sy=296)
    ms = list(S('stat', lambda: pump_housing() + chamber() + piping())) + rotor(th) + gases(T_, slow=0.4, plume=False)
    fr = render3(ms, cam); img = fr.col
    stars_bg(fr, T_, 0.3)
    for path in (GAS_R, GAS_L):
        flow(fr, path, T_, 22, 0.42, C_GAS, hi=1.0 if path is GAS_R else 0.99)
    flow(fr, FUEL_R, T_, 30, 0.1, C_FUEL, hi=0.74)
    k = beat_k(cx, 0.2)
    if k > 0:
        for side in (-1, 1):
            xs, ys_ = P2(cam, PW(1.28, TRB_Y[0], side)); star(img, xs, ys_, 4 + 8 * (1 - k), C_YEL)
    xs, ys_ = P2(cam, PW(1.25, TRB_Y[0] + 0.1, 1)); callout(img, '터빈', xs, ys_, 200, 204)
    xs, ys_ = P2(cam, PW(0.34, 1.9, 1)); callout(img, '같은 축', xs, ys_, 196, 372)
    if b >= 4: chipbox(img, f'{POWER_MW:.0f}MW = {POWER_HP:,}마력', 10, 372)
    return img

def draw_pre(cx):
    """③ 예연소기(반전): 위 작은 방에서 연료 + 산소가 조금 타고, 그 가스가 내려가 터빈을 돌린 뒤 옆 굵은 관으로."""
    T_ = tb(cx)
    th = theta_b(cx); b = bt(cx)
    k1 = ease(min(1.0, b / 2.5)); k2 = ease((b - 4.5) / 3.0)
    tg = lerp(lerp((PX, PY + 4.6, 0), (PX - 0.7, PY + 6.2, 0), k1), (PX + 2.2, PY + 3.4, 0), k2); half = float(lerp(lerp(7.4, 6.4, k1), 8.8, k2))
    cam = mkcam(tg, 0, 14.4775, half, sy=292)
    ms = list(S('stat', lambda: pump_housing() + chamber() + piping())) + rotor(th) + gases(T_, slow=0.5, plume=False)
    fr = render3(ms, cam); img = fr.col
    stars_bg(fr, T_, 0.3)
    flow(fr, FUEL_L, T_, 40, 0.16, C_FUEL)
    flow(fr, OX_PRE, T_, 12, 0.5, C_OX)
    flow(fr, GAS_R, T_, 26, 0.5, C_GAS); flow(fr, GAS_L, T_, 12, 0.5, C_GAS, hi=0.6)
    k = beat_k(cx, 0.22)
    xf, yf = P2(cam, PW(0, 6.6, 1))
    if k > 0: star(img, xf, yf, 5 + 10 * (1 - k), C_YEL)
    callout(img, '예연소기', xf + 6, yf, 190, 204)
    if b < 4.5:
        xs, ys_ = P2(cam, (PX - 3.7, PY + 5.2, 0)); callout(img, '연료 조금', xs, ys_, 8, 300, col=(180, 240, 250))
    else:
        xs, ys_ = P2(cam, (PX + 3.6, HOT_Y, 0.1)); callout(img, '쓴 가스 → 연소실', xs, ys_, 120, 372)
    if 2 <= b < 4.5: chipbox(img, '연료로 연료 펌프를 돌린다', 10, 372)
    return img

def bar_h(img, x0, y0, w, frac, col, label, val, hit=False):
    rect(img, x0 - 1, y0 - 1, x0 + w + 1, y0 + 11, hx('8b9bb4')); rect(img, x0, y0, x0 + w, y0 + 10, (14, 16, 30))
    rect(img, x0 + 1, y0 + 1, x0 + 1 + int((w - 2) * frac), y0 + 9, C_YEL if hit else col)
    ntext(img, label, x0, y0 - 14, hx('c0cbdc')); ntext(img, val, x0 + w - tmask(val).shape[1], y0 - 14, C_YEL)

def draw_cham(cx):
    """④ 연소실: 3단 출구에서 관을 따라 오른쪽으로 → 벽 재킷을 타고 올라 분사기 → 불. 압력 막대 2개(펌프 > 연소실)."""
    T_ = tb(cx)
    th = theta_b(cx); b = bt(cx)
    k1 = ease(min(1.0, b / 3.0)); k2 = ease((b - 5.0) / 3.0)
    tg = lerp(lerp((PX + 2.6, PY, 0), (-2.2, 34.8, 0), k1), (-1.0, 33.8, 0), k2); half = float(lerp(lerp(6.0, 7.6, k1), 10.0, k2))
    cam = mkcam(tg, 0, 14.4775, half, sy=286)
    ms = list(S('stat', lambda: pump_housing() + chamber() + piping())) + rotor(th) + gases(T_, slow=0.6, plume=False)
    fr = render3(ms, cam); img = fr.col
    stars_bg(fr, T_, 0.3)
    flow(fr, FUEL_R, T_, 54, 0.22, C_FUEL)
    flow(fr, GAS_R, T_, 24, 0.5, C_GAS)
    flow(fr, OX_MAIN, T_, 22, 0.4, C_OX)
    exhaust(fr, T_, n=50, speed=0.9, y_end=24.0)
    k = beat_k(cx, 0.2); hit = k > 0
    xi, yi = P2(cam, (-1.4, Y_INJ - 0.3, 0.1))
    if hit: star(img, xi, yi, 5 + 9 * (1 - k), C_YEL)
    if b >= 1:
        bar_h(img, 12, 352, 150, P_CH_ATM / 480, hx('e43b44'), '연소실', f'{P_CH_ATM:.0f}기압', hit and int(b) == 1)
    if b >= 3:
        bar_h(img, 12, 384, 150, P_OUT_ATM / 480, hx('0099db'), '펌프 출구', f'{P_OUT_ATM:.0f}기압', hit and int(b) == 3)
    xs, ys_ = P2(cam, (0.8, 34.6, 0.1)); callout(img, '연소실', xs, ys_, 196, 204)
    if b >= 5:
        xs, ys_ = P2(cam, (-2.42, 35.4, 0.1)); callout(img, '냉각 재킷', xs, ys_, 8, 204, col=(180, 240, 250))
    if 1 <= b < 5: chipbox(img, f'바다 {DEPTH_KM:.1f}km 깊이 수압', 10, 300)
    return img

def draw_noz(cx):
    """⑤ 노즐: 목에 붙어 있다가 종 모양을 따라 내려가며 크게 빠짐. 가스 점이 목을 지나며 빨라지고 속도 막대가 차오름."""
    T_ = tb(cx)
    th = theta_b(cx); b = bt(cx); p = ease(min(1.0, b / 6.5))
    tg = lerp((-0.6, 32.6, 0), (0.0, 22.0, 0), p); half = float(math.exp(lerp(math.log(8.0), math.log(43.0), p)))
    cam = mkcam(tg, 0, 14.4775, half, sy=float(lerp(284, 300, p)))
    far = half > 24
    ms = list(S('stat_far', lambda: pump_housing() + chamber(far=True) + piping()) if far else S('stat', lambda: pump_housing() + chamber() + piping()))
    ms += rotor(th, blur=far, frame=int(T_ * 30)) + gases(T_, slow=0.8)
    fr = render3(ms, cam); img = fr.col
    stars_bg(fr, T_, 0.6)
    exhaust(fr, T_, n=80, speed=1.6, y_end=-10.0)
    flow(fr, FUEL_R, T_, 30, 0.4, C_FUEL)
    k = beat_k(cx, 0.2)
    xt, yt = P2(cam, (RT, YT, 0.1)); xe, ye = P2(cam, (RE, 0.3, 0.1)); xl, _ = P2(cam, (-RT, YT, 0.1)); xel, _ = P2(cam, (-RE, 0.3, 0.1))
    if k > 0: star(img, (xt + xl) / 2, yt, 5 + 10 * (1 - k), C_YEL)
    if b < 4.6:
        callout(img, '목', xt, yt, 200, 206)
    if 4 <= b < 6:   # 목 지름 자
        line2(img, xl, yt, xt, yt, C_YEL); rect(img, xl - 1, yt - 3, xl + 1, yt + 4, C_YEL); rect(img, xt - 1, yt - 3, xt + 1, yt + 4, C_YEL)
        ntext(img, f'{THROAT_MM / 10:.0f}cm', xt + 6, yt - 6, C_YEL)
    if 5 <= b and ye < 400:
        yy = min(ye, 392)
        line2(img, xel, yy, xe, yy, C_YEL); rect(img, xel - 1, yy - 3, xel + 1, yy + 4, C_YEL); rect(img, xe - 1, yy - 3, xe + 1, yy + 4, C_YEL)
        ntext(img, f'{EXIT_MM / 1000:.1f}m', (xel + xe) / 2, yy - 15, C_YEL, center=True)
    if b >= 6:
        v = VE * min(1.0, 1 - (1 - min(1.0, (b - 6) / 1.2)) ** 3)
        chipbox(img, f'뿜는 속도 {v:,.0f}m/s', 10, 206, bg='124e89')
    elif b >= 2:
        chipbox(img, f'넓이 {AREA_RATIO:.0f}배로 넓어짐', 10, 206, bg='124e89') if b >= 3 else chipbox(img, '목에서 소리 속도', 10, 206, bg='124e89')
    return img

def draw3(cx):
    sid = cx.seg['id']
    if sid in ('real', 'end'): return draw_real(cx)
    return {'imp': draw_imp, 'turb': draw_turb, 'pre': draw_pre, 'cham': draw_cham, 'noz': draw_noz}[sid](cx)

# ---------------- 위쪽 계기판·장 제목(최종 해상도, 코어 compose 뒤) ----------------
def rpm_shown(i): return PUMP_RPM if SEGMENTS[i]['id'] in ('real', 'end') else SHOW_RPM[i - 1]
def notch(i): return 6 if SEGMENTS[i]['id'] in ('real', 'end') else i

def overlay(img, cx, s, i, u, loop):
    im = Image.new('RGBA', (360, 640), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.fontmode = '1'
    F = dp3_core.pfont(11, True); F2 = dp3_core.pfont(11, False)
    tl = lambda t, f=F: rtl(t) if f is F else d.textlength(t, font=f)
    beat = cx.beat; age = u
    is_end = SEGMENTS[i]['id'] == 'end'
    chip_t = s['label']; pop = (0 < i < len(SEGMENTS) - 1) and age < 0.3 and not loop
    if pop: chip_t = '2배 빨리!' if i > 1 else f'{r0(RATIOS[0]):,}배 느리게!'
    if is_end and age < 0.3: chip_t = '실제 속도!'
    w = tl(chip_t); cxg = 515 / 3; y0, y1 = 76, 92
    hot = age < 0.3 and i > 0 and not loop
    grow = 2 if hot else 0
    x0, x1 = cxg - w / 2 - 6 - grow, cxg + w / 2 + 6 + grow
    d.rectangle([x0 - 1, y0 - 1 - grow, x1 + 1, y1 + 1 + grow], fill=(8, 6, 14, 255))
    d.rectangle([x0, y0 - grow, x1, y1 + grow], fill=(247, 118, 34, 255) if hot else (36, 20, 10, 255), outline=(247, 118, 34, 255))
    rdraw(d, (int(cxg - w / 2) + 1, y0 + 2), chip_t, (5, 6, 12, 255))
    rdraw(d, (int(cxg - w / 2), y0 + 1), chip_t, (24, 20, 37, 255) if hot else (254, 174, 52, 255))
    # 왼쪽 막대 계기(한 단계에 한 칸)
    n_on = notch(i); bl = beat_k(cx, 0.2) > 0
    for k in range(6):
        nx0 = 50 + k * 11; on = k < n_on; cur = (k == n_on - 1)
        col = (247, 118, 34, 255) if on else (40, 44, 70, 255)
        if cur and bl: col = (254, 231, 97, 255)
        d.rectangle([nx0 - 1, 79, nx0 + 8, 90], fill=(8, 6, 14, 255)); d.rectangle([nx0, 80, nx0 + 7, 89], fill=col)
    # 오른쪽 숫자(바뀌면 위로 밀려 올라감)
    rx = x1 + 6
    fmt = lambda v: f'{r0(v):,}rpm'
    if i == 0 and not loop:
        k = min(1.0, age / 1.6); val = int(round(PUMP_RPM * (1 - (1 - k) ** 3) / 10) * 10)
        txt_new, txt_old, roll = f'{val:,}rpm', None, 1.0
    elif loop:
        txt_new, txt_old, roll = fmt(PUMP_RPM), None, 1.0
    else:
        txt_new = fmt(rpm_shown(i)); txt_old = fmt(rpm_shown(i - 1)); roll = min(1.0, age / 0.25)
    box_ = Image.new('RGBA', (int(max(tl(txt_new), tl(txt_old) if txt_old else 0)) + 4, 14), (0, 0, 0, 0)); db = ImageDraw.Draw(box_); db.fontmode = '1'
    e = roll * roll * (3 - 2 * roll)
    if txt_old and roll < 1: rdraw(db, (1, 1 - int(13 * e)), txt_old, (255, 255, 255, 255))
    rdraw(db, (1, 1 + int(13 * (1 - e))), txt_new, (255, 255, 255, 255))
    d.rectangle([rx - 2, y0 - 1, rx + box_.width + 1, y1 + 1], fill=(8, 6, 14, 255))
    im.alpha_composite(box_, (int(rx), y0 + 1))
    # 장 제목(동그라미 번호 + 질문 + 빨간 답)
    if s.get('q') and not (is_end and u >= 8 * beat) and not loop:
        num = i
        by = 193; slide = int(max(0, 1 - age / 0.25) * -30)
        qw = tl(s['q']); aw = tl('→ ' + s['a'], F2)
        bw = int(max(qw + 16, aw)) + 14
        d.rectangle([50 + slide - 1, by - 1, 50 + slide + bw + 1, by + 30], fill=(8, 6, 14, 235))
        d.rectangle([50 + slide, by, 50 + slide + 2, by + 29], fill=(247, 118, 34, 255))
        d.ellipse([55 + slide, by + 2, 69 + slide, by + 16], fill=(254, 231, 97, 255), outline=(8, 6, 14, 255))
        d.text((59 + slide, by + 3), str(num), font=F, fill=(24, 20, 37, 255))
        rdraw(d, (73 + slide, by + 3), s['q'], (255, 255, 255, 255))
        if age >= 2 * beat or is_end:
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

# ---------------- 소리: 터보펌프 울음(속도 따라 음높이) + 로켓 굉음 + 박마다 가스 '칙' ----------------
def extra_audio(ep, a):
    SR = chip.SR; n = len(a); t = np.arange(n) / SR
    out = np.zeros(n); rng = np.random.default_rng(54)
    base = 196.0
    f = np.zeros(n); am = np.zeros(n); real = np.zeros(n)
    for k, s in enumerate(ep.segs):
        m = (t >= s['t0']) & (t < s['t1'] + (1 if k == len(ep.segs) - 1 else 0))
        if s['id'] in ('real', 'end'): f[m] = base * 2 ** ((6 * 5 + 10) / 12); real[m] = 1.0
        else:
            f[m] = base * 2 ** (6 * (k - 1) / 12); am[m] = min(22.0, N_VANE / (LADDER[k - 1] * ep.beat))   # 날개 지나가는 박동
    kern = int(0.18 * SR); sm = lambda x: np.convolve(np.pad(x, (kern, kern), mode='edge'), np.ones(kern) / kern, 'same')[kern:kern + n]
    f = sm(f); real = sm(real)
    ph = 2 * np.pi * np.cumsum(f) / SR
    wh = 0.55 * np.sin(ph) + 0.25 * np.sin(2 * ph + 0.6 * np.sin(ph * 0.5)) + 0.2 * np.sin(3.01 * ph)
    trem = np.where(am > 0, 0.6 + 0.4 * np.cos(2 * np.pi * np.cumsum(am) / SR), 1.0)
    out += wh * trem * 0.085 * (1 - 0.35 * real)
    # 로켓 굉음(실제 속도 장면): 낮게 거른 잡음 + 지글거림
    nz = rng.standard_normal(n)
    low = np.cumsum(nz); low -= sm(low); low /= (np.abs(low).max() + 1e-9)
    k2 = 24; mid = np.convolve(nz, np.ones(k2) / k2, 'same'); mid /= (np.abs(mid).max() + 1e-9)
    crack = (0.7 + 0.3 * np.sin(2 * np.pi * 11 * t + 3 * np.sin(2 * np.pi * 1.7 * t)))
    out += (low * 0.5 + mid * 0.5 * crack) * (0.07 + 0.3 * real)
    def add(sig, t0, gain):
        i0 = int(t0 * SR)
        if i0 < 0 or i0 >= n: return
        seg = out[i0:i0 + len(sig)]; seg += sig[:len(seg)] * gain
    for b in np.arange(0, ep.dur - 1e-6, ep.beat):
        bi = int(round(b / ep.beat)); nn = int(0.11 * SR); tt = np.arange(nn) / SR
        hs = rng.standard_normal(nn); hs = hs - np.convolve(hs, np.ones(6) / 6, 'same')            # 높은 '칙'
        add(hs * np.exp(-tt / 0.03), b, 0.2 if bi % 4 else 0.26)
        tk = np.sin(2 * np.pi * 1850 * tt) * np.exp(-tt / 0.012)                                    # 날개 '틱'
        add(tk, b, 0.14)
        if bi % 4 == 0:
            nn2 = int(0.32 * SR); t2 = np.arange(nn2) / SR
            th = np.sin(2 * np.pi * (58 + 40 * np.exp(-t2 * 22)) * t2) * np.exp(-t2 / 0.11)          # 마디 첫 박 낮은 '쿵'
            add(th, b, 0.32)
    for s in ep.segs[1:]:
        nn = int(0.4 * SR); tt = np.arange(nn) / SR
        sw = rng.standard_normal(nn) * np.sin(np.linspace(0, np.pi, nn)) ** 2
        up = np.sin(2 * np.pi * np.cumsum(300 + 1500 * (tt / 0.4) ** 2) / SR) * np.sin(np.linspace(0, np.pi, nn)) ** 2
        add(sw * 0.35 + up * 0.3, max(0, s['t0'] - 0.25), 0.28)
    mix = a + out.astype(np.float32)
    mix = np.tanh(mix * 1.1); mix = mix / max(1e-6, np.abs(mix).max()) * 0.85
    return mix.astype(np.float32)

# ---------------- 코어에 붙이기(파일은 안 고침, 이 편을 그릴 때만 작동) ----------------
_THIS = sys.modules[__name__]
if not getattr(dp3_core.Episode3, '_rocket_patched', False):
    _orig_compose = dp3_core.Episode3.compose
    def _compose(self, nat, cx, s, i, u, loop):
        img = _orig_compose(self, nat, cx, s, i, u, loop)
        return overlay(img, cx, s, i, u, loop) if self.m is _THIS else img
    dp3_core.Episode3.compose = _compose
    _orig_music = dp_core.Episode.music
    def _music(self):
        a = _orig_music(self)
        return extra_audio(self, a) if self.m is _THIS else a
    dp_core.Episode.music = _music
    dp3_core.Episode3._rocket_patched = True
