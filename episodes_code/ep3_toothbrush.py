"""원리 #52 전동칫솔(음파 칫솔) — 2세대 3D 도트, 속도 사다리(2h) + 사건 세기 변형(2i). 단위 1 = 1cm.
실제 구조(필립스 소닉케어 플렉스케어 플래티넘 분해, righto.com): 도는 모터가 없다. 코일 두 반쪽이 서로 반대 극을 만들고,
전기 방향을 뒤집을 때마다 자석이 몇 도씩 좌우로 돌려 한다. 비틀림 막대(용수철)가 되돌리고 그 떨림이 쇠 축 → 칫솔 머리로 간다.
구동: 스위치(MOSFET) 4개 H브리지가 +4V, -4V를 번갈아 코일에, 리튬이온 배터리 3.7V, 받침대에서 무선(유도) 충전.
숫자: 1분에 31,000번 쓸기(필립스), 손 칫솔질 1분 약 300번(필립스) → 1초에 517번 쓸기 = 왕복 258번(약 260Hz, explainthatstuff).
한 번 쓸기 = 60/31,000초 = 1.94ms. 2분 = 62,000번. 회전식(모터+크랭크)은 1분 1,300~8,800번.
그림 가정: 손잡이 지름 28mm·길이 175mm, 축 지름 3mm, 배터리 14×50mm, 솔 길이 10mm, 흔들림 각은 잘 보이게 ±8°로 과장(실제는 몇 도).
자석·코일·쇠막대 배치는 단순화(자석 판 하나, 쇠막대는 뒤쪽에 고정).
속도 사다리: 실제(2마디) → 한 번 쓸기를 4박에(1,348배 느리게) → 2박 → 1박 → 반 박 → 1/4박(84배) → 실제. 매 장 2배 빨라지고 부품은 안→밖.
사이클 = 한 번 쓸기(한쪽 방향). cx.mt = 지금까지 쓴 횟수(위 계기판 숫자).
코어(dp3_core)는 안 고침: 이 모듈이 불러졌을 때만 compose 뒤에 위쪽 계기판·장 제목을 덧그리고, 음악에 떨림 소리를 더함."""
import numpy as np, math, sys, os, json
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE)
from pix3d import *
from lab3d import MATS as _LM, BG, hx, ease, lerp, hash01, arrow2, chevrons
from PIL import Image, ImageDraw
import dp3_core, dp_core, chip

ENGINE3 = True
WATERMARK = True
TEXT_PLATE = True
HIDE_CORE_SPEED = True   # 위 계기판 칩이 속도 글을 대신함(겹침 방지)
NEXT_TEXT = '다음 원리: 시동 버튼을 누르면 엔진은 어떻게 깨어날까?'
SCENE_Y = 120
LOOP_MODE = 'cycle'

# ---------------- 실제 숫자(모두 여기서 계산) ----------------
STROKES_MIN = 31000                          # 필립스 소닉케어: 1분에 쓸기 31,000번
MANUAL_MIN = 300                             # 필립스: 손 칫솔질 1분 약 300번
OSC_MAX_MIN = 8800                           # 회전식(모터+크랭크) 1분 최대
STROKE_S = 60.0 / STROKES_MIN                # 한 번 쓸기 0.001935초
STROKE_MS = STROKE_S * 1000                  # 1.94ms
STROKES_S = STROKES_MIN / 60.0               # 1초에 516.7번
ROUND_HZ = STROKES_S / 2                     # 왕복 258.3Hz
TIMER_MIN = 2
TIMER_STROKES = STROKES_MIN * TIMER_MIN      # 62,000번
HAND_HOURS = TIMER_STROKES / MANUAL_MIN / 60 # 손으로 62,000번 = 3.4시간
TIMES_HAND = STROKES_MIN / MANUAL_MIN        # 103배
DRIVE_V = 4                                  # 코일 전압 ±4V(righto 측정)
BATT_V = 3.7
try: BPM = float(json.load(open(os.path.join(HERE, 'dot-principle', 'beats', 'n-toothbrush', 'beat.json')))['bpm'])
except Exception: BPM = 92.0
BEAT = 60 / BPM
REAL_PERIOD = STROKE_S                       # 한 사이클 = 한 번 쓸기
CYCLE_BEATS = 1
LADDER = [4, 2, 1, 0.5, 0.25]                # 한 번 쓸기에 걸리는 박 수(매 장 2배 빨라짐)
RATIOS = [s * BEAT / STROKE_S for s in LADDER]            # 1348, 674, 337, 168, 84
def slowlab(r): return f'{r:,.0f}배 느리게'
REAL_BARS, CH_BARS, END_BARS = 2, 2, 2
REAL_STROKES = REAL_BARS * 4 * BEAT / STROKE_S            # 실제 속도 2마디 동안 쓴 횟수
CH_STROKES = [CH_BARS * 4 / s for s in LADDER]            # 2, 4, 8, 16, 32
TOTAL_STROKES = REAL_STROKES + sum(CH_STROKES) + END_BARS * 4 * BEAT / STROKE_S

def hook_caps():
    out = []; n = 12
    for k in range(n + 1):
        e = 1 - (1 - k / n) ** 3
        out.append((round(2.0 * k / n, 4), '전동칫솔은', f'1분 {int(round(STROKES_MIN * e / 100) * 100):,}번', f'A sonic toothbrush: {STROKES_MIN:,} strokes a minute'))
    out += [(3, '손으로 닦으면', f'1분 {MANUAL_MIN}번', f'By hand: about {MANUAL_MIN} a minute'),
            (4, f'{TIMES_HAND:.0f}배나', '빠른 비밀은?', f'What makes it {TIMES_HAND:.0f}x faster?'),
            (5, '1초에', f'{STROKES_S:.0f}번 쓸기', f'{STROKES_S:.0f} strokes every second'),
            (6, '너무 빨라서', '안 보여', 'Too fast to see'),
            (7, '그래서', slowlab(RATIOS[0]), f'So: {RATIOS[0]:,.0f}x slower')]
    return out

SEGMENTS = [
    dict(id='real', bars=REAL_BARS, label='실제 속도', slow=STROKE_S / BEAT, caps=hook_caps()),
    dict(id='coil', bars=CH_BARS, slow=LADDER[0], label=slowlab(RATIOS[0]), q='무엇이 흔들까?', a='코일이 자석을 밀고 당긴다',
         caps=[(0, '손잡이 속엔', '코일과 자석', 'Inside: a coil and a magnet'), (1, '코일에 전기', '전자석이 돼', 'Current makes an electromagnet'),
               (2, '한쪽은 당기고', '한쪽은 밀어', 'One side pulls, one pushes'), (3, '자석 판이', '옆으로 기울어', 'The magnet plate tilts'),
               (4, '전기를 뒤집으면', '극도 뒤집혀', 'Flip the current, flip the poles'), (5, '이번엔', '반대로 기울어', 'Now it tilts the other way'),
               (6, '이게 한 번', '쓸기', 'That is one stroke'), (7, '실제로는', f'{STROKE_MS:.1f}ms', f'Really: {STROKE_MS:.1f} ms')]),
    dict(id='spring', bars=CH_BARS, slow=LADDER[1], label=slowlab(RATIOS[1]), q='왜 이렇게 빠를까?', a='쇠막대 용수철의 공진',
         caps=[(0, '자석 판은', '쇠막대에 달려', 'The plate hangs on a steel bar'), (1, '비틀면', '되돌아와', 'Twist it and it springs back'),
               (2, '그네처럼', '제 박자가 있어', 'Like a swing, it has its own beat'), (3, '그 박자가', f'1초 {ROUND_HZ:.0f}번 왕복', f'Its beat: {ROUND_HZ:.0f} round trips a second'),
               (4, '코일이 딱', '그 박자로 밀어', 'The coil pushes right on that beat'), (5, '작은 힘으로', '크게 흔들려', 'Small push, big swing'),
               (6, '이걸', '공진이라고 해', 'This is resonance'), (7, '이제 2배', '더 빨리!', 'Now twice as fast')]),
    dict(id='shaft', bars=CH_BARS, slow=LADDER[2], label=slowlab(RATIOS[2]), q='모터는 어디 있을까?', a='없다! 도는 부품이 없다',
         caps=[(0, '반전!', '도는 모터가 없어', 'Twist: no spinning motor'), (1, '자석 판이', '축을 직접 비틀어', 'The plate twists the shaft itself'),
               (2, '기어도 없고', '크랭크도 없어', 'No gears, no crank'), (3, '한 박에', '한 번 쓸기', 'One stroke per beat'),
               (4, '축 끝에', '칫솔 머리', 'On the shaft: the brush head'), (5, '몇 도만', '좌우로 까딱', 'It rocks just a few degrees'),
               (6, '회전식 칫솔은', '모터+크랭크', 'Rotating brushes: motor and crank'), (7, '그건 1분에', f'최대 {OSC_MAX_MIN:,}번', f'Those: up to {OSC_MAX_MIN:,} a minute')]),
    dict(id='bristle', bars=CH_BARS, slow=LADDER[3], label=slowlab(RATIOS[3]), q='솔 끝에선 무슨 일이?', a=f'1초에 {STROKES_S:.0f}번 쓸어 낸다',
         caps=[(0, '솔 끝이', '이를 쓸어', 'The tips sweep the tooth'), (1, '한 번 쓸기에', f'{STROKE_MS:.1f}ms', f'Each sweep: {STROKE_MS:.1f} ms'),
               (2, '1초면', f'{STROKES_S:.0f}번', f'{STROKES_S:.0f} sweeps a second'), (3, f'{TIMER_MIN}분 닦으면', f'{TIMER_STROKES:,}번', f'Two minutes: {TIMER_STROKES:,}'),
               (4, '손으로 하려면', f'{HAND_HOURS:.1f}시간', f'By hand: {HAND_HOURS:.1f} hours'), (5, '세게 누르면', '떨림이 줄어', 'Press hard and it swings less'),
               (6, '그래서', '살살 대기만', 'So just rest it lightly'), (7, '윙 소리는', f'{ROUND_HZ:.0f}Hz', f'That hum: {ROUND_HZ:.0f} Hz')]),
    dict(id='power', bars=CH_BARS, slow=LADDER[4], label=slowlab(RATIOS[4]), q='전기는 어디서 올까?', a='배터리 + 스위치 4개',
         caps=[(0, '맨 아래엔', '충전 배터리', 'At the bottom: a battery'), (1, '배터리 전기는', '한 방향뿐', 'A battery pushes one way only'),
               (2, '스위치 4개가', '방향을 뒤집어', 'Four switches flip it'), (3, f'+{DRIVE_V}V, -{DRIVE_V}V', '번갈아 코일로', f'+{DRIVE_V} V, -{DRIVE_V} V, to the coil'),
               (4, '충전은', '선 없이', 'Charging needs no contacts'), (5, '받침대 코일이', '자기장으로 보내', 'The base coil sends a magnetic field'),
               (6, '작은 칩이', f'{TIMER_MIN}분을 재', 'A chip times two minutes'), (7, '다시', '실제 속도로!', 'Back to real speed')]),
    dict(id='end', bars=END_BARS, label='실제 속도', slow=STROKE_S / BEAT, q='정리하면?', a='코일 + 자석 + 용수철',
         caps=[(0, '코일이 밀고', '용수철이 받고', 'Coil pushes, spring returns'), (1, '모터 없이', '떨기만 해', 'No motor, only vibration'),
               (2, '그래서 1분에', f'{STROKES_MIN:,}번', f'That is {STROKES_MIN:,} strokes a minute'), (3, '그게 바로', '음파 칫솔', 'That is a sonic toothbrush')]),
]
PAIN = {'spring': '박자 맞춰 밀면 = 크게 흔들려', 'shaft': f'회전식 = 1분 최대 {OSC_MAX_MIN:,}번',
        'bristle': f'손 칫솔질 = 1분 약 {MANUAL_MIN}번', 'power': f'{TIMER_MIN}분 타이머 = {TIMER_STROKES:,}번'}
SFX = {'*': []}   # 효과음은 아래 extra_audio에서 박·쓸기에 맞춰 직접 합성

# ---------------- 재료 ----------------
MATS = dict(_LM)
MATS['ivory'] = ramp('2a2e40', '6a7086', 'a4aabc', 'd0d6e2', 'eef0f6', 'ffffff')
MATS['gum'] = ramp('3a0c18', '6e1c2c', 'a8344a', 'd45a6a', 'f6757a', 'ffc0c4')
MATS['shell'] = ramp('1c2238', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff')
MATS['pcb'] = ramp('061a10', '0c2e1a', '14482a', '1e663a', '2e8a4c', '7ad890')
MATS['chipk'] = ramp('060608', '0c0c12', '14141c', '1e1e28', '2c2c38', '50506a')
MATS['batt'] = ramp('06201e', '0c3a36', '146056', '1e8a78', '34b49a', '9cf0d8')
MATS['magN'] = ramp('2e0810', '5e101c', '981c28', 'cc3030', 'e43b44', 'ffb49a')
MATS['magS'] = ramp('0a1636', '122a62', '1a4496', '124e89', '0099db', 'b4dcff')
MATS['tuftb'] = ramp('0a1636', '124e89', '0099db', '2ce8f5', '86c8f0', 'ffffff')
MATS['_shiny'] = set(_LM['_shiny']) | {'shell', 'copper'}

def AX(): return Rz(-math.pi / 2)     # lathe의 y축 → +x축(칫솔 축)
A_DRAW = math.radians(8.0)            # 그림 속 흔들림 각(과장, 실제는 몇 도)

# ---------------- 치수(cm): x = 축(손잡이 바닥 -17.5 → 머리 +7.6), 솔은 -y 쪽 ----------------
H_BOT = -17.5
CLIPZ = ((0, 0, 1), 0.0)              # 앞 반쪽(z>0)을 떼어 냄
CORE_X = -5.0                         # 코일·자석 가운데
CLIPX = ((1, 0, 0), CORE_X)           # 코일 가운데를 가로로 자름(머리 쪽을 떼어 냄)
BAR_X0, BAR_X1 = -7.7, -6.1           # 비틀림 쇠막대
BAT_X0, BAT_X1 = -16.0, -11.0
PCB_Z = -0.95
FET = [(-8.95, 0.45), (-8.45, 0.45), (-8.95, -0.05), (-8.45, -0.05)]   # 스위치 4개 (x, y)
TEETH_X = [3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0]
TOOTH_TOP = -1.38
TUFT_X = np.linspace(5.6, 7.4, 9); TUFT_Z = (-0.36, 0.0, 0.36)

def _sub(prof, step=1.6):
    out = [prof[0]]
    for (r, x) in prof[1:]:
        r0, x0 = out[-1]; n = max(1, int(math.ceil(abs(x - x0) / step)))
        for k in range(1, n + 1): out.append((r0 + (r - r0) * k / n, x0 + (x - x0) * k / n))
    return out

def shell(clip):
    prof = [(0.02, H_BOT + 0.15), (0.02, H_BOT), (1.2, H_BOT), (1.4, H_BOT + 0.4), (1.4, -4.5), (1.3, -2.0), (1.0, -0.4), (0.72, 0.0),
            (0.3, 0.0), (0.3, -0.25), (0.85, -0.5), (1.15, -2.0), (1.25, -4.5), (1.25, H_BOT + 0.5), (1.1, H_BOT + 0.15), (0.02, H_BOT + 0.15)]
    grip = lambda P: np.where((P[:, 0] > -13.0) & (P[:, 0] < -6.0) & (((P[:, 0] + 20) * 2.2) % 1 < 0.22) & (np.hypot(P[:, 1], P[:, 2]) > 1.33), -1, 0)
    return [lathe(_sub(prof), 36, 'shell', close=False, clip=clip, cap='cut2', oid=1, pattern=grip).xf(AX())]

def inner(clip=None):
    """손잡이 속 고정 부품: 코일 2개 + 쇠 심, 틀, 쇠막대 고정 블록, 기판(칩·스위치), 배터리, 충전 코일."""
    ms = []
    ms.append(box(2.0, 0.25, 1.3, 'iron', clip=clip, cap='alu2', oid=30).xf(T(CORE_X, -0.95, 0)))
    for s in (1, -1):
        ms.append(box(2.0, 0.42, 0.34, 'iron', clip=clip, cap='alu2', oid=31).xf(T(CORE_X, -0.65, s * 0.42)))
        ms.append(box(2.2, 0.28, 0.6, 'copper', clip=clip, cap='copper', oid=32 + (s < 0),
                      pattern=lambda P: np.where(((P[:, 0] + 20) * 9) % 1 < 0.3, -1, 0)).xf(T(CORE_X, -0.68, s * 0.42)))
    ms.append(box(4.8, 0.1, 1.5, 'dark', clip=clip, cap='dark', oid=34).xf(T(-5.9, -1.13, 0)))
    ms.append(box(0.4, 1.05, 1.0, 'dark', clip=clip, cap='dark', oid=35).xf(T(BAR_X0 - 0.2, -0.55, 0)))
    ms.append(tube(0.5, 0.16, 0.4, 14, 'brass', y0=-3.9, clip=clip, cap='brass', oid=36).xf(AX()))
    ms.append(box(7.0, 1.9, 0.1, 'pcb', clip=clip, cap='pcb', oid=40).xf(T(-7.2, 0.05, PCB_Z)))
    ms.append(box(0.75, 0.75, 0.1, 'chipk', clip=clip, oid=41).xf(T(-10.0, 0.2, PCB_Z + 0.1)))
    for (fx, fy) in FET: ms.append(box(0.3, 0.3, 0.1, 'chipk', clip=clip, oid=42).xf(T(fx, fy, PCB_Z + 0.1)))
    stripe = lambda P: np.where((P[:, 0] > BAT_X1 - 0.9) & (P[:, 0] < BAT_X1 - 0.5), 2, 0)
    ms.append(cyl(0.7, BAT_X1 - BAT_X0, 20, 'green', y0=BAT_X0, clip=clip, cap='green', oid=45, pattern=stripe).xf(AX()))
    ms.append(cyl(0.26, 0.16, 10, 'steel', y0=BAT_X1, clip=clip, oid=46).xf(AX()))
    ms.append(tube(1.08, 0.78, 0.7, 24, 'copper', y0=H_BOT + 0.45, clip=clip, cap='copper', oid=47,
                   pattern=lambda P: np.where(((P[:, 0] + 20) * 12) % 1 < 0.35, -1, 0)).xf(AX()))
    return ms

def stand():
    """충전 받침대(안에 구리 코일) — 손잡이 바닥 아래."""
    prof = [(0.02, H_BOT - 1.7), (2.3, H_BOT - 1.7), (2.3, H_BOT - 0.9), (1.7, H_BOT - 0.12), (0.02, H_BOT - 0.12)]
    ms = [lathe(prof, 28, 'shell', clip=CLIPZ, cap='cut2', oid=60).xf(AX())]
    ms.append(tube(1.5, 1.0, 0.5, 24, 'copper', y0=H_BOT - 0.95, oid=61, pattern=lambda P: np.where(((P[:, 0] + 30) * 12) % 1 < 0.35, -1, 0)).xf(AX()))
    return ms

def teeth():
    ms = [box(8.6, 0.9, 1.45, 'gum', oid=70).xf(T(6.0, TOOTH_TOP - 1.35, 0))]
    for k, x in enumerate(TEETH_X):
        ms.append(box(0.9, 1.0, 1.05, 'ivory', oid=71 + k).xf(T(x, TOOTH_TOP - 0.5, 0)))
        for s in (1, -1): ms.append(box(0.9, 0.12, 0.3, 'ivory', oid=71 + k).xf(T(x, TOOTH_TOP + 0.02, s * 0.36)))
    return ms

def shear_z(k):
    M = np.eye(4); M[2, 1] = k; return M

def rot_group(th, clip=None, head=True, stem_clip=None, lag=0.0):
    """같이 흔들리는 부품: 자석 판(위 N 빨강, 아래 S 파랑) + 허브 + 쇠 축 + 칫솔 머리. 쇠막대는 고정 블록(0)에서 허브(th)까지 비틀림."""
    ms = []; R = Rx(th)
    ms.append(cyl(0.15, 6.7, 10, 'steel', y0=-4.0, clip=clip, cap='white', oid=10).xf(chain(R, AX())))
    ms.append(cyl(0.26, 2.2, 12, 'steel', y0=BAR_X1, clip=clip, cap='white', oid=11).xf(chain(R, AX())))
    ms.append(box(2.0, 0.16, 0.3, 'steel', clip=clip, cap='white', oid=11).xf(chain(R, T(CORE_X, -0.1, 0))))
    ms.append(box(2.0, 0.08, 1.5, 'alu2', clip=clip, cap='white', oid=12).xf(chain(R, T(CORE_X, -0.17, 0))))
    ms.append(box(1.8, 0.07, 1.4, 'magN', clip=clip, cap='magN', oid=13).xf(chain(R, T(CORE_X, -0.245, 0))))
    ms.append(box(1.8, 0.07, 1.4, 'magS', clip=clip, cap='magS', oid=14).xf(chain(R, T(CORE_X, -0.315, 0))))
    if clip is None or clip is CLIPZ:
        n = 6; L = (BAR_X1 - BAR_X0) / n
        for j in range(n):
            s = (j + 0.5) / n
            ms.append(box(L + 0.03, 0.44, 0.08, 'steel', oid=15, pattern=lambda P, j=j: np.full(len(P), 2 if j % 2 else 0)).xf(chain(Rx(th * s), T(BAR_X0 + L * (j + 0.5), 0, 0))))
    if head:
        prof = [(0.2, 0.12), (0.72, 0.12), (0.72, 0.5), (0.5, 1.6), (0.42, 3.4), (0.4, 5.5), (0.2, 5.5), (0.2, 0.12)]
        ms.append(lathe(prof, 20, 'shell', close=False, clip=stem_clip, cap='cut2', oid=20).xf(chain(R, AX())))
        ms.append(tube(0.76, 0.2, 0.22, 20, 'blue', y0=0.1, clip=stem_clip, cap='blue', oid=21).xf(chain(R, AX())))
        ms.append(box(2.45, 0.4, 1.15, 'shell', oid=22).xf(chain(R, T(6.45, -0.1, 0))))
        for i, x in enumerate(TUFT_X):
            for j, z in enumerate(TUFT_Z):
                mat = 'tuftb' if (j == 1 and 2 <= i <= 6) else 'white'
                ms.append(box(0.15, 1.04, 0.24, mat, oid=23 + (mat == 'tuftb')).xf(chain(R, T(x, -0.3, z), shear_z(lag), T(0, -0.52, 0))))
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
def seg_p(cx): return min(1.0, max(0.0, cx.u / cx.seg_len))
def P2(cam, pts):
    s, _ = cam.proj(np.asarray(pts, float).reshape(-1, 3)); return s

def theta_of(cx):
    if cx.seg['id'] in ('real', 'end'): return A_DRAW * 0.75 * (1 if cx.fi % 2 == 0 else -1)   # 실제 속도: 너무 빨라 프레임마다 양 끝이 번갈아 보임
    return A_DRAW * math.cos(math.pi * cx.mt)
def stroke_no(cx): return int(math.floor(cx.mt + 1e-9))
_MT0 = {}
def seg_strokes(cx):
    """이 장에서 지금까지 쓴 횟수(소수)."""
    key = cx.seg['id']
    if key not in _MT0: _MT0[key] = cx.ep.mech(cx.seg['t0'] + 1e-9)[5]
    return max(0.0, cx.mt - _MT0[key])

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
    x0 = int(min(266 - w - 8, max(4, x0)))
    rect(img, x0 - 1, y0 - 1, x0 + w + 9, y0 + 15, (8, 8, 14)); rect(img, x0, y0, x0 + w + 8, y0 + 14, hx(bg))
    ntext(img, text, x0 + 4, y0 + 1, hx(fg))
def panel(img, x0, y0, x1, y1, mid=True):
    rect(img, x0 - 1, y0 - 1, x1 + 1, y1 + 1, hx('8b9bb4')); rect(img, x0, y0, x1, y1, (14, 16, 30))
    if mid: line2(img, x0 + 2, (y0 + y1) // 2, x1 - 2, (y0 + y1) // 2, hx('3a4466'), dash=2)
def beat_k(cx, dur=0.16): return max(0.0, 1 - cx.beat_since / dur)

def sqwave(img, x0, y0, x1, y1, mt, span=3.0, hit=0.0):
    """코일 전압 네모 물결(+4V ↔ -4V): 오른쪽 끝이 지금. 짝수 번째 쓸기 = +, 홀수 = -."""
    panel(img, x0, y0, x1, y1)
    W = x1 - x0 - 34; cy = (y0 + y1) / 2; A = (y1 - y0) / 2 - 6; xl = x0 + 30
    prev = None
    for i in range(W):
        m = mt - span * (1 - i / (W - 1)); v = 1 if int(math.floor(m)) % 2 == 0 else -1
        if m < 0: v = 1 if int(math.floor(m)) % 2 == 0 else -1
        y = cy - A * v
        col = hx('f77622') if v > 0 else hx('0099db')
        rect(img, xl + i, y, xl + i + 1, y + 2, col)
        if prev is not None and prev != v: rect(img, xl + i, cy - A, xl + i + 1, cy + A + 2, hx('c0cbdc'))
        prev = v
    ntext(img, f'+{DRIVE_V}V', x0 + 3, y0 + 2, hx('f77622')); ntext(img, f'-{DRIVE_V}V', x0 + 3, y1 - 15, hx('0099db'))
    yy = cy - A * prev; rect(img, x1 - 6, yy - 2, x1 - 1, yy + 4, hx('ffffff'))
    if hit > 0: star(img, x1 - 4, yy, 4 + 8 * (1 - hit), hx('fee761'))

def faint_cta(img):
    """끝 구독 판을 첫 화면 배경에도 아주 흐리게(다시 볼 때도 보이게)."""
    x0, y0 = 14, 376
    rect(img, x0, y0, x0 + 74, y0 + 16, img[y0:y0 + 16, x0:x0 + 74].mean((0, 1)) * 0.5 + np.array([247, 118, 34]) * 0.22)
    ntext(img, '구독 + 댓글', x0 + 6, y0 + 2, tuple(int(v) for v in (img[y0 + 8, x0 + 2] * 0.4 + np.array([255, 255, 255]) * 0.35)), shadow=False)

# ---------------- 장면 ----------------
_static = {}
def S(key, fn):
    if key not in _static: _static[key] = fn()
    return _static[key]
def _bgimg():
    a = np.empty((480, 270, 3)); a[:] = BG
    g = hx('262b44'); a[::16, 1::4] = g; a[1::4, 7::16] = g
    return a
BGIMG = _bgimg()
LIGHT_FRONT = np.array([0.55, 0.7, 0.45]); LIGHT_FRONT = LIGHT_FRONT / np.linalg.norm(LIGHT_FRONT)
def render3(ms, cam, light=None):
    return render(ms, cam, MATS, bg=BGIMG) if light is None else render(ms, cam, MATS, bg=BGIMG, light=light)

def draw_real(cx):
    """실제 속도: 어금니를 닦는 중(앞 반쪽 뗀 손잡이 속 코일·자석이 같이 떨림). 첫 장면 = 끝 장면."""
    th = theta_of(cx); t = cx.t
    cam = mkcam((2.2 + 0.25 * math.sin(t * 0.9), -0.6, 0.0), 45, 30, 11.0 - 0.4 * math.sin(t * 0.5), sy=286)
    ms = list(S('real', lambda: shell(CLIPZ) + inner() + teeth())) + rot_group(th, stem_clip=None)
    fr = render3(ms, cam); img = fr.col
    # 떨림 잔상: 솔 끝·자석 판 양옆에 짧은 선
    tips = P2(cam, [[x, TOOTH_TOP + 0.05, s * 0.62] for x in TUFT_X[::2] for s in (1, -1)])
    for k, (x, y) in enumerate(tips):
        dx = 3 if k % 2 == 0 else -3
        if (cx.fi + k) % 3: line2(img, x + dx, y - 1, x + dx * 2, y - 1, hx('c0cbdc'))
    mg = P2(cam, [[CORE_X, -0.25, 0.85], [CORE_X, -0.25, -0.85]])
    for k, (x, y) in enumerate(mg):
        if (cx.fi + k) % 2: line2(img, x, y - 3, x, y + 3, hx('fee761'))
    # 거품 방울(이 위로 천천히 떠오르며 깜박)
    for k in range(16):
        r1, r2, r3 = hash01(k, 1), hash01(k, 2), hash01(k, 3)
        life = (t * (0.5 + 0.5 * r3) + r1) % 1.0
        p = P2(cam, [[5.2 + 3.2 * r1, TOOTH_TOP + 0.1 + 1.1 * life, (r2 - 0.5) * 1.6]])[0]
        rr = 1 + int(2.5 * r3 * (1 - life))
        circle2(img, p[0], p[1], rr, hx('ffffff') if k % 3 else hx('86c8f0'), 1)
    faint_cta(img)
    k = beat_k(cx)
    hd = P2(cam, [[6.45, 0.2, 0.0], [CORE_X, -0.2, 0.0]])
    if k > 0:
        star(img, hd[0][0], hd[0][1] - 6, 5 + 10 * (1 - k), hx('fee761'))
        star(img, hd[1][0], hd[1][1], 4 + 7 * (1 - k), hx('feae34'))
    if cx.seg['id'] == 'end' and cx.u < 4 * cx.beat:
        callout(img, '코일 + 자석', hd[1][0], hd[1][1], 14, 196)
        callout(img, f'1분 {STROKES_MIN:,}번', hd[0][0], hd[0][1], 150, 376)
    return img

def draw_coil(cx):
    """① 코일 가운데를 가로로 자른 단면(축 방향에서 봄): 코일 극 N·S가 자석 판을 한쪽은 당기고 한쪽은 밀어 기울임. 4박에 한 번 쓸기."""
    th = theta_of(cx); p = ease(seg_p(cx)); n = stroke_no(cx)
    half = lerp(2.5, 3.7, p)
    cam = mkcam((CORE_X, lerp(-0.5, -0.1, p), 0.0), 90, 14.4775, half, sy=286)
    ms = list(S('sec', lambda: shell(CLIPX) + inner(CLIPX))) + rot_group(th, clip=CLIPX, head=False)
    fr = render3(ms, cam); img = fr.col
    even = n % 2 == 0          # 짝수 번째 쓸기: +z 쪽이 올라감 → -z 다리가 N(자석 아래 S를 당김), +z 다리가 S(밀어냄)
    pull = -1 if even else 1
    legs = P2(cam, [[CORE_X, -0.62, 0.42], [CORE_X, -0.62, -0.42], [CORE_X, -0.33, 0.55], [CORE_X, -0.33, -0.55], [CORE_X, -0.7, 0.75], [CORE_X, -0.245, 0.0]])
    for s, (x, y) in ((1, legs[0]), (-1, legs[1])):
        isN = (s == pull)
        ntext(img, 'N' if isN else 'S', x, y - 6, hx('ff0044') if isN else hx('2ce8f5'), center=True)
    # 당기는 쪽: 아래 화살표, 미는 쪽: 위 화살표
    for s, (x, y) in ((1, legs[2]), (-1, legs[3])):
        ox = 14 if x > 135 else -14
        if s == pull: arrow2(img, x + ox, y - 12, x + ox, y + 4, hx('fee761'), 4, 1)
        else: arrow2(img, x + ox, y + 4, x + ox, y - 12, hx('fee761'), 4, 1)
    sqwave(img, 14, 338, 256, 394, cx.mt - _mt0(cx), span=1.5, hit=beat_k(cx) if cx.beat_idx % 4 == 0 else 0.0)
    k = beat_k(cx)
    if k > 0: star(img, legs[2 if pull == 1 else 3][0], legs[2][1] + 2, 4 + 8 * (1 - k), hx('fee761'))
    callout(img, '코일', legs[4][0], legs[4][1], 14, 192)
    callout(img, '자석 판', legs[5][0], legs[5][1], 196, 192)
    chipbox(img, f'실제 시간 {STROKE_MS:.1f}ms', 14, 318, bg='3a4466', fg='fee761')
    return img

def _mt0(cx):
    seg_strokes(cx); return _MT0[cx.seg['id']]

def draw_spring(cx):
    """② 뒤쪽 3/4: 자석 판이 달린 비틀림 쇠막대(용수철). 2박에 한 번 쓸기, 그네 계기."""
    th = theta_of(cx); p = ease(seg_p(cx))
    cam = mkcam((lerp(-6.9, -6.0, p), -0.3, 0.0), -45, 30, lerp(3.9, 5.2, p), sy=286)
    ms = list(S('z', lambda: shell(CLIPZ) + inner())) + rot_group(th, head=False)
    fr = render3(ms, cam); img = fr.col
    pts = P2(cam, [[(BAR_X0 + BAR_X1) / 2, 0.2, 0.0], [CORE_X - 0.6, -0.17, 0.7], [BAR_X1, 0.0, 0.0]])
    # 그네 계기: 흔들림 각을 4배로 보여 줌, 쓸기 시작마다 코일이 '밀기'
    x0, y0, x1, y1 = 176, 322, 256, 394
    panel(img, x0, y0, x1, y1, mid=False)
    px, py = (x0 + x1) // 2, y0 + 8; L = 44; a = th * 4
    bx, by = px + L * math.sin(a), py + L * math.cos(a)
    for q in (-1, 1): line2(img, px, py, px + L * math.sin(q * A_DRAW * 4), py + L * math.cos(q * A_DRAW * 4), hx('3a4466'), dash=2)
    line2(img, px, py, bx, by, hx('c0cbdc')); rect(img, bx - 4, by - 3, bx + 5, by + 4, hx('f77622')); rect(img, px - 2, py - 2, px + 3, py + 3, hx('ffffff'))
    f = cx.mt - math.floor(cx.mt); dirn = -1 if stroke_no(cx) % 2 == 0 else 1
    if f < 0.3:
        arrow2(img, bx - dirn * 16, by, bx - dirn * 6, by, hx('fee761'), 4, 1)
        ntext(img, '밀기', px, y1 - 14, hx('fee761'), center=True)
    ntext(img, '그네', x0 + 3, y0 + 2, hx('8b9bb4'))
    k = beat_k(cx)
    if k > 0: star(img, pts[2][0], pts[2][1], 5 + 9 * (1 - k), hx('fee761'))
    callout(img, '쇠막대(용수철)', pts[0][0], pts[0][1], 14, 192)
    callout(img, '자석 판', pts[1][0], pts[1][1], 196, 214)
    chipbox(img, PAIN['spring'], 10, 376)
    return img

def draw_shaft(cx):
    """③ 앞 3/4: 자석 판에서 쇠 축을 따라 칫솔 머리까지 미끄러짐. 1박에 한 번 쓸기."""
    th = theta_of(cx); p = ease(seg_p(cx))
    cam = mkcam((lerp(-4.2, 4.6, p), -0.3, 0.0), 45, 30, lerp(5.0, 6.4, p), sy=286)
    ms = list(S('zt', lambda: shell(CLIPZ) + inner() + teeth())) + rot_group(th, stem_clip=CLIPZ)
    fr = render3(ms, cam); img = fr.col
    pts = P2(cam, [[lerp(-2.6, 1.4, p), 0.0, 0.0], [6.45, 0.12, 0.0], [CORE_X, -0.17, 0.0]])
    # 각도 계기(좌우 몇 도): 바늘이 축과 같이 까딱
    gx, gy, R = 222, 372, 24
    panel(img, gx - R - 6, gy - R - 6, gx + R + 7, gy + 14, mid=False)
    for q in np.linspace(-1, 1, 9):
        a = math.pi / 2 + q * 0.7
        line2(img, gx + (R - 4) * math.cos(a), gy - (R - 4) * math.sin(a), gx + R * math.cos(a), gy - R * math.sin(a), hx('e43b44') if abs(q) > 0.9 else hx('c0cbdc'))
    a = math.pi / 2 + (th / A_DRAW) * 0.6
    line2(img, gx, gy, gx + (R - 6) * math.cos(a), gy - (R - 6) * math.sin(a), hx('ffffff')); rect(img, gx - 1, gy - 1, gx + 2, gy + 2, hx('f77622'))
    ntext(img, '몇 도', gx, gy + 1, hx('fee761'), center=True)
    k = beat_k(cx)
    if k > 0: star(img, pts[1][0] if p > 0.5 else pts[2][0], (pts[1][1] if p > 0.5 else pts[2][1]) - 2, 5 + 9 * (1 - k), hx('fee761'))
    callout(img, '쇠 축', pts[0][0], pts[0][1], 14, 192)
    if p > 0.45: callout(img, '칫솔 머리', pts[1][0], pts[1][1], 190, 214)
    else: callout(img, '자석 판', pts[2][0], pts[2][1], 190, 214)
    chipbox(img, PAIN['shaft'], 10, 376)
    return img

NPLAQ = 13
def draw_bristle(cx):
    """④ 머리 끝에서 축 방향으로 봄: 솔 끝이 어금니 위를 좌우로 쓸어 플라크 점을 털어 냄. 반 박에 한 번 쓸기."""
    th = theta_of(cx); p = ease(seg_p(cx)); ns = seg_strokes(cx)
    lag = 0.16 * math.sin(math.pi * cx.mt)
    cam = mkcam((6.5, -1.2, 0.0), 90, 14.4775, lerp(2.9, 3.5, p), sy=292)
    ms = list(S('br', lambda: teeth())) + rot_group(th, lag=lag)
    fr = render3(ms, cam, LIGHT_FRONT); img = fr.col
    # 플라크(노란 점): 쓸 때마다 하나씩 사라지고, 사라지는 순간 튀어 나감
    zs = np.linspace(-0.46, 0.46, NPLAQ)
    order = [int(v) for v in np.argsort(hash01(np.arange(NPLAQ), 5))]
    for rank, i in enumerate(order):
        t_gone = 1.5 + rank * 1.05
        pp = np.array([8.5, TOOTH_TOP + 0.03, zs[i]])
        if ns < t_gone:
            s = P2(cam, [pp])[0]; rect(img, s[0] - 1, s[1] - 2, s[0] + 2, s[1] + 1, hx('fee761')); rect(img, s[0], s[1] - 1, s[0] + 1, s[1], hx('63c74d'))
        elif ns < t_gone + 1.2:
            a = (ns - t_gone) / 1.2; s = P2(cam, [pp])[0]
            dx = (1 if zs[i] < 0 else -1) * 22 * a * (0.6 + hash01(i, 7)); dy = -26 * a + 30 * a * a
            rect(img, s[0] + dx - 1, s[1] + dy - 1, s[0] + dx + 1, s[1] + dy + 1, hx('fee761'))
    tip = P2(cam, [[7.4, TOOTH_TOP + 0.02, 0.36], [8.5, TOOTH_TOP - 0.5, -0.3], [7.4, TOOTH_TOP + 0.02, -0.36]])
    # 실제 시간 계기(이 장에서 흐른 실제 시간)
    x0, y0, x1, y1 = 172, 338, 264, 394
    panel(img, x0, y0, x1, y1, mid=False)
    ntext(img, '실제 시간', x0 + 4, y0 + 3, hx('8b9bb4'))
    ntext(img, f'{math.floor(ns) * STROKE_MS:.1f}ms', x0 + 4, y0 + 17, hx('ffffff'), size=22)
    frac = min(1.0, ns / CH_STROKES[3]); rect(img, x0 + 4, y1 - 9, x1 - 4, y1 - 4, hx('262b44')); rect(img, x0 + 4, y1 - 9, x0 + 4 + int((x1 - x0 - 8) * frac), y1 - 4, hx('f77622'))
    k = beat_k(cx)
    if k > 0:
        star(img, tip[0][0], tip[0][1], 4 + 8 * (1 - k), hx('fee761')); star(img, tip[2][0], tip[2][1], 4 + 8 * (1 - k), hx('fee761'))
    callout(img, '솔 끝', tip[0][0], tip[0][1], 14, 214)
    callout(img, '어금니', tip[1][0], tip[1][1], 14, 340)
    chipbox(img, PAIN['bristle'], 10, 378)
    return img

def draw_power(cx):
    """⑤ 옆에서 본 세로 단면: 충전 받침대 → 배터리 → 기판 스위치 4개(H브리지) → 코일. 1/4박에 한 번 쓸기."""
    th = theta_of(cx); p = ease(seg_p(cx)); n = stroke_no(cx)
    cam = mkcam((lerp(-15.2, -7.6, p), -0.2, 0.0), 0, 14.4775, lerp(6.6, 5.2, p), sy=276)
    ms = list(S('pw', lambda: shell(CLIPZ) + inner() + stand())) + rot_group(th, head=False)
    fr = render3(ms, cam); img = fr.col
    even = n % 2 == 0
    pf = P2(cam, [[fx, fy, PCB_Z + 0.16] for (fx, fy) in FET] + [[BAT_X1 + 0.16, 0.0, 0.0], [-9.4, 0.2, PCB_Z + 0.16], [-7.9, 0.2, PCB_Z + 0.16], [CORE_X, -0.68, 0.0],
                 [(BAT_X0 + BAT_X1) / 2, 0.7, 0.0], [H_BOT - 0.7, 0.0, 0.0], [H_BOT + 0.8, 0.0, 0.0]])
    on = (0, 3) if even else (1, 2)       # H브리지: 대각선 두 개씩 번갈아 켜짐
    for k4 in range(4):
        x, y = pf[k4]; lit = k4 in on
        rect(img, x - 4, y - 4, x + 5, y + 5, hx('fee761') if lit else hx('3a4466'))
        rect(img, x - 2, y - 2, x + 3, y + 3, hx('f77622') if lit else hx('181425'))
    # 전기 길: 배터리 → 스위치 → 코일(방향이 쓸 때마다 뒤집힘)
    col = hx('f77622') if even else hx('0099db')
    line2(img, pf[4][0], pf[4][1], pf[5][0], pf[5][1], hx('e43b44'))
    chevrons(img, pf[4][0], pf[4][1], pf[5][0], pf[5][1], cx.t, hx('feae34'))
    a, b = (pf[6], pf[7]) if even else (pf[7], pf[6])
    chevrons(img, a[0], a[1] - 12, b[0], b[1] - 12, cx.t, col)
    # 무선 충전: 받침대 코일에서 손잡이 코일로 자기장 고리(박마다 퍼짐)
    k = beat_k(cx, 0.5)
    for j in range(3):
        rr = 5 + 6 * j + 8 * (1 - k)
        circle2(img, (pf[9][0] + pf[10][0]) / 2, pf[9][1], rr, hx('2ce8f5') if j % 2 == 0 else hx('0099db'), 1)
    sqwave(img, 14, 346, 170, 394, cx.mt - _mt0(cx), span=6.0, hit=beat_k(cx))
    kk = beat_k(cx)
    if kk > 0: star(img, pf[on[0]][0], pf[on[0]][1], 4 + 8 * (1 - kk), hx('fee761'))
    if p < 0.5: callout(img, f'배터리 {BATT_V}V', pf[8][0], pf[8][1], 14, 192)
    else: callout(img, '기판', pf[5][0] - 14, pf[5][1] + 16, 14, 192)
    callout(img, '스위치 4개', pf[1][0], pf[1][1] - 4, 180, 214)
    chipbox(img, PAIN['power'], 106, 322)
    return img

def draw3(cx):
    sid = cx.seg['id']
    if sid in ('real', 'end'): return draw_real(cx)
    return {'coil': draw_coil, 'spring': draw_spring, 'shaft': draw_shaft, 'bristle': draw_bristle, 'power': draw_power}[sid](cx)

# ---------------- 위쪽 계기판·장 제목(최종 해상도, 코어 compose 뒤) ----------------
NCH = len(LADDER)
def notch(i): return NCH + 1 if SEGMENTS[i]['id'] in ('real', 'end') else i

def overlay(img, cx, s, i, u, loop):
    im = Image.new('RGBA', (360, 640), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.fontmode = '1'
    F = dp3_core.pfont(11, True); F2 = dp3_core.pfont(11, False)
    tl = lambda t, f=F: d.textlength(t, font=f)
    beat = cx.beat; age = u
    # 가운데 속도 칩(코어의 속도 글 위에 덮어 그림)
    chip_t = s['label']; pop = (1 < i < len(SEGMENTS) - 1) and age < 0.3 and not loop
    if pop: chip_t = '2배 빨리!'
    if SEGMENTS[i]['id'] == 'end' and age < 0.3: chip_t = '실제 속도!'
    w = tl(chip_t); cxg = 515 / 3; y0, y1 = 76, 92
    hot = age < 0.3 and i > 0 and not loop
    grow = 2 if hot else 0
    x0, x1 = cxg - w / 2 - 6 - grow, cxg + w / 2 + 6 + grow
    d.rectangle([x0 - 34, y0 - 4, x1 + 34, y1 + 4], fill=(8, 6, 14, 255))
    d.rectangle([x0 - 1, y0 - 1 - grow, x1 + 1, y1 + 1 + grow], fill=(8, 6, 14, 255))
    d.rectangle([x0, y0 - grow, x1, y1 + grow], fill=(247, 118, 34, 255) if hot else (36, 20, 10, 255), outline=(247, 118, 34, 255))
    d.text((cxg - w / 2, y0 + 1), chip_t, font=F, fill=(24, 20, 37, 255) if hot else (254, 174, 52, 255))
    # 왼쪽 막대 계기(한 단계에 한 칸)
    n_on = notch(i); bl = beat_k(cx, 0.2) > 0
    for k in range(NCH + 1):
        nx0 = 46 + k * 11; on = k < n_on; cur = (k == n_on - 1)
        col = (247, 118, 34, 255) if on else (40, 44, 70, 255)
        if cur and bl: col = (254, 231, 97, 255)
        d.rectangle([nx0 - 1, 79, nx0 + 8, 90], fill=(8, 6, 14, 255)); d.rectangle([nx0, 80, nx0 + 7, 89], fill=col)
    # 오른쪽 숫자: 지금까지 쓴 횟수(영상 처음부터 누적)
    cnt = int(TOTAL_STROKES) if loop else int(math.floor(cx.mt + 1e-9))
    txt = f'{cnt:,}번'; rx = 304 - tl(txt)
    d.rectangle([rx - 4, y0 - 1, 306, y1 + 1], fill=(8, 6, 14, 255))
    d.text((rx, y0 + 1), txt, font=F, fill=(254, 231, 97, 255) if (cx.beat_since < 0.12) else (255, 255, 255, 255))
    # 장 제목(동그라미 번호 + 질문 + 빨간 답)
    if s.get('q') and not (SEGMENTS[i]['id'] == 'end' and u >= 4 * beat) and not loop:
        num = i if SEGMENTS[i]['id'] != 'end' else NCH + 1
        by = 193; slide = int(max(0, 1 - age / 0.25) * -30)
        qw = tl(s['q']); aw = tl('→ ' + s['a'], F2)
        bw = int(max(qw + 20, aw + 6)) + 10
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

# ---------------- 소리: 윙 떨림음(속도 따라 음높이, 실제 속도에선 진짜 258Hz) + 쓸 때마다 '쓱' + 박마다 물방울 '뽁' ----------------
def extra_audio(ep, a):
    SR = chip.SR; n = len(a); t = np.arange(n) / SR
    out = np.zeros(n); rng = np.random.default_rng(52)
    f = np.zeros(n); real = np.zeros(n)
    for k, s in enumerate(ep.segs):
        m = (t >= s['t0']) & (t < s['t1'] + (1 if k == len(ep.segs) - 1 else 0))
        if s['id'] in ('real', 'end'): f[m] = ROUND_HZ; real[m] = 1.0
        else: f[m] = ROUND_HZ * 2 ** (-6 * (NCH + 1 - k) / 12)        # 장마다 6반음씩 올라가 실제 음높이로
    kern = int(0.15 * SR); f = np.convolve(np.pad(f, (kern, kern), mode='edge'), np.ones(kern) / kern, 'same')[kern:kern + n]
    real = np.convolve(np.pad(real, (kern, kern), mode='edge'), np.ones(kern) / kern, 'same')[kern:kern + n]
    ph = 2 * np.pi * np.cumsum(f) / SR
    hum = 0.5 * np.sin(ph) + 0.3 * np.sign(np.sin(ph)) * 0.6 + 0.25 * np.sin(2 * ph) + 0.15 * np.sin(3 * ph) + 0.1 * np.sin(5 * ph)
    wob = 0.8 + 0.2 * np.sin(2 * np.pi * 7.0 * t)
    hiss = rng.standard_normal(n); hiss = np.convolve(hiss, np.ones(6) / 6, 'same')
    out += hum * (0.075 + 0.05 * real) * wob + hiss * 0.05 * real * (0.6 + 0.4 * np.sin(2 * np.pi * 3.1 * t) ** 2)
    def add(sig, t0, gain):
        i0 = int(t0 * SR)
        if i0 >= n or i0 < 0: return
        seg = out[i0:i0 + len(sig)]; seg += sig[:len(seg)] * gain
    # 느린 장: 쓸 때마다 '쓱'(솔이 스치는 소리) — 쓸기 시작은 박에 맞음
    for k, s in enumerate(ep.segs):
        if s['id'] in ('real', 'end'): continue
        dur = LADDER[k - 1] * ep.beat; ns = int(round((s['t1'] - s['t0']) / dur))
        L = min(0.22, dur * 0.8); nn = int(L * SR)
        for j in range(ns):
            nz = np.random.default_rng(100 + k * 50 + j).standard_normal(nn)
            nz = np.diff(nz, prepend=0.0) * np.sin(np.linspace(0, np.pi, nn)) ** 1.5       # 높은 쪽 잡음
            add(nz, s['t0'] + j * dur, 0.10 if j % 2 else 0.13)
    # 박마다 물방울 '뽁', 마디 첫 박은 코일 '딱'
    for b in np.arange(0, ep.dur - 1e-6, ep.beat):
        bi = int(round(b / ep.beat)); nn = int(0.07 * SR); tt = np.arange(nn) / SR
        fz = 700 + 900 * (tt / tt[-1]) ** 0.6 + 60 * (bi % 3)
        pop = np.sin(2 * np.pi * np.cumsum(fz) / SR) * np.exp(-tt / 0.022)
        add(pop, b, 0.26 if bi % 4 else 0.2)
        if bi % 4 == 0:
            nn2 = int(0.12 * SR); t2 = np.arange(nn2) / SR
            clk = (np.sin(2 * np.pi * 1850 * t2) + 0.6 * np.sin(2 * np.pi * 3100 * t2)) * np.exp(-t2 / 0.012) + 0.5 * np.sin(2 * np.pi * 240 * t2) * np.exp(-t2 / 0.04)
            add(clk, b, 0.3)
    # 장 바뀔 때 휙
    for s in ep.segs[1:]:
        nn = int(0.35 * SR); nz = np.random.default_rng(int(s['t0'] * 10)).standard_normal(nn) * np.sin(np.linspace(0, np.pi, nn)) ** 2
        add(nz * 0.5, max(0, s['t0'] - 0.2), 0.22)
    mix = a + out.astype(np.float32)
    mix = np.tanh(mix * 1.1); mix = mix / max(1e-6, np.abs(mix).max()) * 0.85
    return mix.astype(np.float32)

# ---------------- 코어에 붙이기(파일은 안 고침, 이 편을 그릴 때만 작동) ----------------
if not getattr(dp3_core.Episode3, '_tb_patched', False):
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
    dp3_core.Episode3._tb_patched = True
