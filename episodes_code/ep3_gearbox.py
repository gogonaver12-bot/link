"""수동 변속기 편(2세대, 3D 도트). 단위 1 = 1mm. 뒷바퀴굴림 5단 수동(3축식: 입력축 · 카운터축 · 출력축) 절개도.
실제 비율 근거
  축 사이 거리 75mm (Ford MT75/MTX-75의 '75' = 주축과 카운터축 사이 75mm)
  기어비는 Toyota W51 5단(1단 3.625, 2단 2.043, 3단 1.394, 4단 1.000 직결, 5단 0.802)에 맞춰 이 그림의 잇수를 골랐다:
    입력 25 / 카운터 37 (상시 물림), 1단 18/44 = 3.618, 2단 26/36 = 2.049, 3단 32/30 = 1.387, 4단 직결 1.000, 5단 40/22 = 0.814
    모든 쌍 잇수 합 62 → 모듈 2*75/62 ≈ 2.42mm (실제는 헬리컬, 그림은 읽기 쉽게 평기어)
  싱크로: 허브(축에 스플라인) + 슬리브(포크 홈) + 블로커 링(황동, 안쪽 원뿔) + 기어 쪽 원뿔 + 도그 이빨.
노래: beats/s-gearbox 84bpm 14마디(40초, 원래 116bpm을 느리게). 한 사이클 = 입력축 1바퀴. slow=2 → 1마디에 1바퀴 = 1/143 속도."""
import numpy as np, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import *
from PIL import Image, ImageDraw, ImageFont

ENGINE3 = True
BEAT_FLASH = 1.8   # 기어는 일정하게 돌아 박 강세가 약함 → 박마다 번쩍임 강하게
SCENE_Y = 120
REAL_PERIOD = 60 / 3000          # 3,000rpm 입력축 1바퀴 = 0.02초
CYCLE_BEATS = 2                  # slow=1이면 1바퀴 = 2박
BPM = 84                         # beats/s-gearbox
BEAT = 60 / BPM
SLOW_REAL = REAL_PERIOD / (CYCLE_BEATS * BEAT)   # 실제 속도 구간: 사이클 = 0.02초
NEXT_TEXT = "다음 원리: 손가락 '뚝' 소리의 정체"

TC = {'in': (210, 150, 30), 'cs': (30, 140, 170), 'out': (60, 150, 70), 'fork': (200, 80, 40), 'cone': (170, 110, 40),
      'dog': (110, 80, 190), 'g1': (200, 60, 60), 'g5': (40, 110, 200), 'free': (120, 110, 140)}
SEGMENTS = [
    dict(id='real', bars=1, slow=SLOW_REAL, label='실제 속도', sub='3,000rpm · 수동 5단 변속기',
         caps=[(0, '1초에 50바퀴!', '기어는 왜 바꿀까?', 'Engine: 50 turns a second. Why shift?')]),
    dict(id='layout', bars=2, slow=2, sub='3,000rpm을 느리게 · 절개도',
         caps=[(0, '엔진 힘은 입력축으로', '카운터축이 따라 돈다', 'Input shaft turns the countershaft'),
               (4, '카운터축 기어가', '출력축 기어를 돌린다', 'Its gears turn the output gears')],
         tags=[(0, 2, '입력축|INPUT SHAFT', TC['in']), (2, 4, '카운터축|COUNTERSHAFT', TC['cs']), (4, 8, '출력축|OUTPUT SHAFT', TC['out'])]),
    dict(id='free', bars=2, slow=2, sub='중립 · 기어 5쌍 상시 물림',
         caps=[(0, '기어 5쌍은 늘', '맞물려 돌지만', 'All 5 pairs are always in mesh'),
               (4, '중립에선 기어가', '축 위에서 헛돈다', 'In neutral the gears spin free')],
         tags=[(0, 4, '상시 물림|CONSTANT MESH', TC['free']), (4, 8, '헛도는 기어|FREE ON BEARINGS', TC['free'])]),
    dict(id='sync1', bars=1, slow=2, sub='1·2단 싱크로 확대 · 단면',
         caps=[(0, '1단을 넣으면', '포크가 슬리브를 민다', 'The fork slides the sleeve'),
               (2, '반전! 바로 안 물린다', '원뿔이 먼저 비벼서', 'Twist: a cone rubs first')],
         tags=[(0, 2, '시프트 포크|SHIFT FORK', TC['fork']), (2, 4, '싱크로 원뿔|SYNCHRO CONE', TC['cone'])]),
    dict(id='sync2', bars=1, slow=2, sub='1·2단 싱크로 확대 · 단면',
         caps=[(0, '속도가 같아지면', '도그 이빨이 철컥!', 'Speeds match, dog teeth lock')],
         tags=[(0, 4, '도그 이빨|DOG TEETH', TC['dog'])]),
    dict(id='sync3', bars=1, slow=2, sub='1·2단 싱크로 확대 · 단면',
         caps=[(0, '이제 1단 기어가', '출력축을 붙잡고 돈다', '1st gear now drives the shaft')],
         tags=[(0, 4, '1단 연결|1ST ENGAGED', TC['g1'])]),
    dict(id='first', bars=2, slow=2, sub='1단 · 힘이 지나는 길',
         caps=[(0, '엔진 3.6바퀴 돌 때', '출력축은 1바퀴', '1st: 3.6 turns in, 1 turn out'),
               (4, '느린 대신 힘은', '3.6배! 언덕 출발', 'Slower, but 3.6x the torque')],
         tags=[(0, 8, '1단 3.6 : 1|1ST GEAR', TC['g1'])]),
    dict(id='fifth', bars=2, slow=2, sub='5단 · 오버드라이브',
         caps=[(0, '5단은 거꾸로', '출력축이 더 빠르다', '5th: the output spins faster'),
               (4, '0.8 : 1, 엔진은 덜 돌고', '고속도로 연비 UP', 'Overdrive: fewer engine turns')],
         tags=[(0, 8, '5단 0.8 : 1|5TH GEAR', TC['g5'])]),
    dict(id='compare', bars=1, slow=2, label='기어비', sub='Toyota W51 실제 기어비',
         caps=[(0, '기어를 바꾸는 건', '맞물릴 톱니 고르기', 'Shifting = picking a gear pair')]),
    dict(id='end', bars=1, slow=2, label='수동 5단 변속기', sub='입력축 · 카운터축 · 출력축'),
]
SFX = {
    'real': [(0.0, 'tick', 0.45)],
    'layout': [(0.0, 'whoosh', 0.5), (0.25, 'click', 0.5), (0.5, 'click', 0.5), (0.75, 'click', 0.5)],
    'free': [(0.0, 'tick', 0.8), (0.25, 'tick', 0.5), (0.5, 'tick', 0.8), (0.75, 'tick', 0.5)],
    'sync1': [(0.0, 'whoosh', 0.8), (0.25, 'click', 0.7), (0.5, 'hiss', 1.0), (0.75, 'hiss', 0.8)],
    'sync2': [(0.0, 'clunk', 1.0), (0.25, 'tick', 0.5), (0.5, 'tick', 0.5), (0.75, 'whoosh', 0.4)],
    'sync3': [(0.0, 'buzz', 0.5), (0.25, 'tick', 0.5), (0.5, 'tick', 0.5), (0.75, 'tick', 0.5)],
    'first': [(0.0, 'clunk', 0.6), (0.25, 'tick', 0.5), (0.5, 'click', 0.6), (0.75, 'tick', 0.5)],
    'fifth': [(0.0, 'whoosh', 0.6), (0.25, 'tick', 0.4), (0.5, 'whoosh', 0.5), (0.75, 'tick', 0.4)],
    'compare': [(0.0, 'clunk', 0.8), (0.25, 'clunk', 0.8), (0.5, 'clunk', 0.8), (0.75, 'clunk', 0.9)],
    'end': [(0.0, 'whoosh', 0.4), (0.25, 'click', 0.6), (0.5, 'click', 0.6)],
}

# =====================================================================
# 재료
# =====================================================================
M = dict(MATS)
M.update({
    'gear':  ramp('181425', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff'),   # 기어 강철
    'gearw': ramp('262b44', '5a6988', '8b9bb4', 'c0cbdc', 'dfe6f0', 'ffffff'),   # 밝은 기어(헛도는 쪽)
    'hot':   ramp('733e39', 'be4a2f', 'f77622', 'feae34', 'fee761', 'ffffff'),   # 힘이 지나는 기어
    'hot5':  ramp('124e89', '2f6db8', '0099db', '2ce8f5', '86c8f0', 'ffffff'),   # 5단 강조
    'brassr': ramp('3e2731', '733e39', 'be8a3a', 'feae34', 'fee761', 'ffffff'),  # 블로커 링(황동)
    'sleeve': ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),  # 슬리브·허브(어두운 강철)
    'shaft': ramp('181425', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff'),
    'case':  ramp('262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'dfe6f0'),   # 알루미늄 케이스
    'fork':  ramp('3e2731', '733e39', 'b86f50', 'e4a672', 'ead4aa', 'ffffff'),   # 포크(청동)
    'knob':  ramp('08080c', '101016', '181425', '262b44', '3a4466', '8b9bb4'),
    'stand': ramp('3e2731', '733e39', 'a22633', 'e43b44', 'f6757a', 'ffb49a'),
    'cutg':  ramp('3e2731', '5a3a3a', '733e39', 'b86f50', 'e4a672', 'ead4aa'),   # 단면(따뜻한 색)
    'mat':   ramp('080b18', '0e1326', '141b34', '1a2442', '222e54', '2e3c6a'),
    # 단면 색(4번째 칸이 단면): 보통 기어 회청, 축 진회색, 슬리브 남색, 링 황동, 힘이 지나는 곳 주황, 5단 하늘
    'capg':  ramp('181425', '262b44', '3a4466', '8b9bb4', 'c0cbdc', 'ffffff'),
    'caps':  ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),
    'capc':  ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),
    'capk':  ramp('3e2731', '68386c', 'b55088', 'f6757a', 'e8b796', 'ffffff'),
    'capt':  ramp('193c3e', '265c42', '3e8948', '63c74d', 'a8f0a0', 'ffffff'),
    'capd':  ramp('181425', '262b44', '262b44', '3a4466', '5a6988', '8b9bb4'),
    'capr':  ramp('3e2731', '733e39', 'be4a2f', 'feae34', 'fee761', 'ffffff'),
    'caph':  ramp('3e2731', '733e39', 'be4a2f', 'f77622', 'feae34', 'ffffff'),
    'cap5':  ramp('124e89', '124e89', '2f6db8', '0099db', '86c8f0', 'ffffff'),
})
M['_shiny'] = set(MATS['_shiny']) | {'gear', 'gearw', 'hot', 'hot5', 'brassr', 'shaft', 'case'}

# =====================================================================
# 치수(mm). 주축(입력·출력) y=0, 카운터축 y=-75, 축은 x 방향. 앞(엔진 쪽) = -x
# =====================================================================
CD = 75.0
MOD = 2 * CD / 62
def rp(z): return MOD * z / 2
ZA, ZB = 25, 37
PAIRS = {   # 이름: (카운터 잇수, 출력축 기어 잇수, x0, 폭, 싱크로 쪽(+1이면 기어의 +x 면에 도그))
    '3': (32, 30, 56.5, 16.0, -1),
    '2': (26, 36, 80.0, 16.0, +1),
    '1': (18, 44, 135.0, 20.0, -1),
    '5': (40, 22, 165.0, 16.0, +1),
}
A_X0, A_W = -1.0, 18.5           # 입력 기어(도그는 +x 면)
SLEEVES = {   # 이름: (가운데 x, 반폭, 바깥 반지름, 앞쪽 기어, 뒤쪽 기어)
    '34': (37.0, 10.0, 38.0, '4', '3'),
    '12': (115.5, 10.0, 40.0, '2', '1'),
    '5':  (198.5, 8.0, 34.0, '5', None),
}
TRAVEL = 9.5
GEARS_OF = {'1': ('12', +1), '2': ('12', -1), '3': ('34', +1), '4': ('34', -1), '5': ('5', -1)}
RATIO = {g: (ZB / ZA) * (PAIRS[g][1] / PAIRS[g][0]) for g in ('1', '2', '3', '5')}
RATIO['4'] = 1.0
DOG_R0, DOG_R1 = 29.5, 31.8
CASE_X0, CASE_X1 = -8.0, 214.0
CASE_Y0, CASE_Y1, CASE_Z = -134.0, 62.0, 62.0
FLOOR = -205.0
RAIL_Y = 70.0

# =====================================================================
# 도형
# =====================================================================
def tooth_outline(z, r_root, r_tip, phase=0.0):
    p = 2 * math.pi / z; pts = []
    for k in range(z):
        a = phase + k * p
        for (r, f) in ((r_root, 0.0), (r_root, 0.12), (r_tip, 0.36), (r_tip, 0.64), (r_root, 0.88)):
            pts.append((r * math.cos(a + f * p), r * math.sin(a + f * p)))
    return np.array(pts)

def ring(outer, inner, z0, z1, mat, **kw):
    O = np.asarray(outer, float); I = np.asarray(inner, float); n = len(O)
    V = np.vstack([np.c_[O, np.full(n, z0)], np.c_[O, np.full(n, z1)], np.c_[I, np.full(n, z0)], np.c_[I, np.full(n, z1)]])
    ob, ot, ib, it = 0, n, 2 * n, 3 * n
    F = []
    for i in range(n):
        j = (i + 1) % n
        F += [(ot + i, ot + j, it + j), (ot + i, it + j, it + i)]
        F += [(ob + j, ob + i, ib + i), (ob + j, ib + i, ib + j)]
        F += [(ob + i, ob + j, ot + j), (ob + i, ot + j, ot + i)]
        F += [(ib + j, ib + i, it + i), (ib + j, it + i, it + j)]
    return Mesh(V, F, mat, **kw)

def circ_like(O, r):
    a = np.arctan2(O[:, 1], O[:, 0]); return np.c_[r * np.cos(a), r * np.sin(a)]

def circle_pts(r, n):
    a = np.linspace(0, 2 * math.pi, n, endpoint=False); return np.c_[r * np.cos(a), r * np.sin(a)]

_cache = {}
def cached(key, fn):
    if key not in _cache: _cache[key] = fn()
    return _cache[key]

def gear_local(z, w, r_bore, solid=False):
    """로컬: 축 = z(0..w), 바깥 톱니 테 + 얇은 판 + 허브. 톱니 하나는 각도 0.5p 가운데."""
    r = rp(z); r_tip = r + MOD; r_root = r - 1.25 * MOD
    O = tooth_outline(z, r_root, r_tip)
    rim_in = r_root - max(4.0, 0.12 * r)
    ms = [ring(O, circ_like(O, rim_in), 0.0, w, 'gear')]
    if solid:
        return [ring(O, circ_like(O, r_bore), 0.0, w, 'gear')]
    if rim_in > r_bore + 9:
        n = 48; web_w = w * 0.45; z0 = (w - web_w) / 2
        ms.append(ring(circle_pts(rim_in + 0.5, n), circle_pts(r_bore + 6, n), z0, z0 + web_w, 'gear'))
        ms.append(ring(circle_pts(r_bore + 6.5, 32), circle_pts(r_bore, 32), 0.0, w, 'gear'))
    else:
        ms[0] = ring(O, circ_like(O, r_bore), 0.0, w, 'gear')
    return ms

def dog_local(w=4.0):
    O = tooth_outline(34, DOG_R0, DOG_R1)
    return ring(O, circ_like(O, 23.0), 0.0, w, 'gear')

def lathe_x(profile, n, mat, **kw):
    """lathe(축 y)를 축 x로: 로컬 y → 월드 x."""
    return lathe(profile, n, mat, close=False, **kw).xf(Rz(-math.pi / 2))

def to_x(x0, y, theta):
    """gear_local 좌표(축 z) → 월드: 축 x, 회전 theta(로컬 각 0 = 월드 -z 방향, π/2 = 월드 +y)."""
    return chain(T(x0, y, 0), Ry(math.pi / 2), Rz(theta))

def mat_swap(ms, mat):
    out = []
    for m in ms:
        m2 = m.copy(); m2.mat = mat; out.append(m2)
    return out

def stripe_pattern(axis_y, theta, n=6, width=0.18):
    """축 둘레 각도 줄무늬(돌아가는 게 보이게). 월드 좌표 → 축 기준 각도."""
    def pat(Pw):
        a = np.arctan2(Pw[:, 1] - axis_y, -Pw[:, 2]) - theta
        f = (a * n / (2 * math.pi)) % 1.0
        return np.where(f < width, -2, 0)
    return pat

def web_pattern(axis_y, theta, n=6):
    def pat(Pw):
        a = np.arctan2(Pw[:, 1] - axis_y, -Pw[:, 2]) - theta
        r = np.hypot(Pw[:, 1] - axis_y, Pw[:, 2])
        f = (a * n / (2 * math.pi)) % 1.0
        return np.where((f < 0.16) & (r > 14), -1, 0)
    return pat

# =====================================================================
# 상태: 각도와 슬리브 위치
# =====================================================================
def angles(th_in, out_mode, th_out_free=0.0):
    """입력축 각(rad)에서 모든 축·기어 각도. 맞물림 위상 포함."""
    A = {}
    A['in'] = th_in
    p1 = 2 * math.pi / ZA; p2 = 2 * math.pi / ZB
    t0 = -math.pi / 2 - 0.5 * p1
    A['cs'] = math.pi / 2 - (th_in - t0) * ZA / ZB
    for g, (zc, zm, x0, w, sd) in PAIRS.items():
        pc = 2 * math.pi / zc; pm = 2 * math.pi / zm
        # 카운터 기어 각 = A['cs'](로컬 위상 같음), 출력축 기어는 카운터 기어에 물려 반대로
        tc0 = math.pi / 2 - 0.5 * pc            # 카운터 톱니가 위(+y)를 볼 때 기준
        A['c' + g] = A['cs']
        A['m' + g] = -math.pi / 2 - (A['c' + g] - tc0) * zc / zm
    if out_mode in ('1', '2', '3', '5'): A['out'] = A['m' + out_mode]
    elif out_mode == '4': A['out'] = th_in
    else: A['out'] = th_out_free
    return A

def lever_xz(gear):
    """H 패턴: (앞뒤, 좌우) mm. 1·3·5단은 앞, 2·4단은 뒤."""
    return {'N': (0, 0), '1': (-22, 20), '2': (22, 20), '3': (-22, 0), '4': (22, 0), '5': (-22, -20)}[gear]

# =====================================================================
# 메쉬
# =====================================================================
def backdrop():
    def wallp(Pw):
        gx = np.abs(((Pw[:, 0] / 90) + 0.5) % 1 - 0.5) < 0.02
        gy = np.abs(((Pw[:, 1] / 80) + 0.5) % 1 - 0.5) < 0.02
        return np.where(gx | gy, -2, 0)
    def matp(Pw):
        gx = (np.abs(((Pw[:, 0] / 60) + 0.5) % 1 - 0.5) < 0.03) | (np.abs(((Pw[:, 2] / 60) + 0.5) % 1 - 0.5) < 0.03)
        return np.where(gx, -2, -1)
    ms = [box(1400, 900, 8, 'wall', pattern=wallp, outline=False, oid=901).xf(T(100, 150, -260))]
    ms.append(box(1400, 8, 800, 'mat', pattern=matp, outline=False, oid=900).xf(T(100, FLOOR - 4, 100)))
    for i, x in enumerate((-160, 40, 240, 440)):
        ms.append(box(150, 200, 2, 'win', emit=True, pattern=lambda Pw: city(Pw / 60.0), oid=910 + i, outline=False).xf(T(x, 200, -255)))
        for dx in (-78, 78):
            ms.append(box(7, 214, 6, 'trim', oid=930 + i).xf(T(x + dx, 200, -254)))
        ms.append(box(166, 8, 10, 'trim', oid=950 + i).xf(T(x, 94, -252)))
    # 받침대
    for x in (20.0, 190.0):
        ms.append(box(14, (CASE_Y0 - FLOOR) - 6, 14, 'stand', oid=60).xf(T(x, (CASE_Y0 + FLOOR) / 2, 0)))
        ms.append(box(18, 10, 170, 'stand', oid=61).xf(T(x, FLOOR + 5, 0)))
    ms.append(box(190, 10, 14, 'stand', oid=60).xf(T(105, CASE_Y0 - 8, 0)))
    ms.append(shadow_mm(105, 0, 200, 90))
    return ms

def shadow_mm(cx_, cz_, rx, rz):
    m = cyl(1.0, 0.4, 28, 'mat', outline=False, oid=899, pattern=lambda Pw: np.full(len(Pw), -3))
    return m.xf(chain(T(cx_, FLOOR + 0.5, cz_), Sc(rx, 1, rz)))

CLIP_CASE = [((0, 0, 1), 0.0), ((0, 1, 0), 14.0)]
def case_meshes():
    ms = []
    cl = CLIP_CASE
    # 본체(두께 있는 상자를 잘라 속은 어둡게)
    ms.append(box(CASE_X1 - CASE_X0, CASE_Y1 - CASE_Y0, 2 * CASE_Z, 'case', clip=cl, cap='dark', oid=1)
              .xf(T((CASE_X0 + CASE_X1) / 2, (CASE_Y0 + CASE_Y1) / 2, 0)))
    # 갈비(리브)
    for x in np.linspace(CASE_X0 + 20, CASE_X1 - 20, 6):
        ms.append(box(5, CASE_Y1 - CASE_Y0 - 20, 4, 'case', clip=cl, oid=2).xf(T(x, (CASE_Y0 + CASE_Y1) / 2, -CASE_Z - 2)))
    # 벨하우징(클러치 덮개) 앞쪽
    bell = [(44, 0.0), (104, -46.0), (110, -50.0), (110, -58.0), (98, -58.0), (98, -52.0), (40, -6.0), (40, 0.0)]
    ms.append(lathe([(r, y) for (r, y) in bell], 40, 'case', close=False, clip=cl, cap='dark', oid=3)
              .xf(chain(T(CASE_X0, -10, 0), Rz(-math.pi / 2))))
    # 뒤 연장 하우징 + 시프트 타워
    ext = [(36, 0.0), (36, 4.0), (30, 10.0), (26, 46.0), (30, 50.0), (30, 54.0), (22, 54.0), (22, 0.0)]
    ms.append(lathe(ext, 32, 'case', close=False, clip=cl, cap='dark', oid=4).xf(chain(T(CASE_X1, 0, 0), Rz(-math.pi / 2))))
    # 바닥 볼트 플랜지
    ms.append(box(CASE_X1 - CASE_X0 + 8, 6, 2 * CASE_Z + 10, 'case', clip=[((0, 0, 1), 0.0)], cap='dark', oid=5).xf(T((CASE_X0 + CASE_X1) / 2, CASE_Y0 - 3, 0)))
    # 시프트 레일(뒤쪽 하나만, 어둡게: 포크가 미끄러지는 막대)
    ms.append(cyl(4.0, CASE_X1 - CASE_X0 - 6, 10, 'dark', oid=6).xf(chain(T(105, RAIL_Y - 4, -18.0), Rz(-math.pi / 2))))
    return ms

def bearing(x, y, r_in, r_out, w):
    return lathe_x([(r_in, -w / 2), (r_out, -w / 2), (r_out, w / 2), (r_in, w / 2), (r_in, -w / 2)], 24, 'steel', oid=7).xf(T(x, y, 0))

def statics():
    ms = list(backdrop()) + case_meshes()
    for (x, y, ri, ro, w) in ((-5, 0, 16, 31, 12), (CASE_X1 - 6, 0, 17, 32, 12), (-6, -CD, 14, 28, 12), (CASE_X1 - 22, -CD, 14, 28, 12)):
        ms.append(bearing(x, y, ri, ro, w))
    return ms

def shaft_mesh(x0, x1, y, r, theta, mat='shaft', oid=None, n=16, stripes=6):
    m = cyl(r, x1 - x0, n, mat, y0=0.0, oid=oid, pattern=stripe_pattern(y, theta, stripes))
    return m.xf(chain(T(x0, y, 0), Rz(-math.pi / 2)))

def place(ms, M_):
    return [m.xf(M_) for m in ms]

def gear_world(z, w, r_bore, x0, y, theta, mat, oid, faces_pattern=True, solid=False):
    loc = cached(('g', z, w, r_bore, solid), lambda: gear_local(z, w, r_bore, solid))
    out = []
    for m in place(loc, to_x(x0, y, theta)):
        m.mat = mat; m.oid = oid
        if faces_pattern: m.pattern = web_pattern(y, theta)
        out.append(m)
    return out

def dog_world(x0, theta, mat, oid):
    m = cached('dog', dog_local).xf(to_x(x0, 0.0, theta)); m.mat = mat; m.oid = oid; return m

def cone_world(xg, side, theta, oid, clip=None):
    """기어 면 xg에서 싱크로 쪽(side)으로 뻗는 원뿔(길이 10)."""
    L = 8.0
    prof = [(18.0, 0.0), (27.2, 0.0), (26.0, L), (18.0, L), (18.0, 0.0)]
    m = lathe_x(prof, 28, 'gear', oid=oid, clip=clip, cap='cutg')
    S = np.diag([side, 1, 1, 1.0])
    return m.xf(chain(T(xg, 0, 0), S))

def ring_world(xc, side, mat, oid, clip=None):
    """블로커 링: 가운데 xc, side는 기어 쪽 방향(+1이면 기어가 +x). 바깥 톱니는 슬리브 쪽 모서리 경사."""
    prof = [(26.0, -2.0), (30.0, -2.0), (31.6, -1.0), (31.6, 2.0), (26.6, 2.0), (26.0, -2.0)]
    m = lathe_x(prof, 30, mat, oid=oid, clip=clip, cap='cutg')
    S = np.diag([side, 1, 1, 1.0])
    return m.xf(chain(T(xc, 0, 0), S))

def sleeve_world(xc, hw, ro, theta, oid, clip=None):
    g = 3.5
    prof = [(30.2, -hw + 2.0), (31.6, -hw), (ro, -hw), (ro, -g), (ro - 4.5, -g), (ro - 4.5, g), (ro, g), (ro, hw), (31.6, hw), (30.2, hw - 2.0), (30.2, -hw + 2.0)]
    m = lathe_x(prof, 32, 'sleeve', oid=oid, clip=clip, cap='cutg', pattern=stripe_pattern(0.0, theta, 8, 0.12))
    return m.xf(T(xc, 0, 0))

def hub_world(xc, hw, theta, oid, clip=None):
    prof = [(14.5, -hw + 3), (30.0, -hw + 3), (30.0, hw - 3), (14.5, hw - 3), (14.5, -hw + 3)]
    return lathe_x(prof, 24, 'dark', oid=oid, clip=clip, cap='cutg').xf(T(xc, 0, 0))

def fork_world(xc, ro, rail_z, oid, mat='fork', clip=None):
    """포크: 슬리브 홈에 걸린 반달 + 레일까지 팔."""
    g = 3.0; r0, r1 = ro - 4.3, ro + 3.5
    a0, a1 = math.radians(25), math.radians(155)
    prof = [(r0, -g), (r1, -g), (r1, g), (r0, g), (r0, -g)]
    m = lathe(prof, 14, mat, a0=a0, a1=a1, close=True, oid=oid, clip=clip, cap='cutg')
    # lathe 각도는 (x, -z) 원 → 축 x로 돌리고 위쪽 반달이 되게
    m = m.xf(chain(T(xc, 0, 0), Rz(-math.pi / 2), Ry(math.pi / 2)))
    arm = box(6, RAIL_Y - r1 + 2, 8, mat, oid=oid, clip=clip, cap='cutg').xf(T(xc, (RAIL_Y + r1) / 2 - 2, rail_z * 0.5))
    pad = box(16, 10, 12, mat, oid=oid, clip=clip, cap='cutg').xf(T(xc, RAIL_Y - 4, rail_z))
    return [m, arm, pad]

def lever_meshes(gear_from, gear_to, k):
    a = np.array(lever_xz(gear_from), float); b = np.array(lever_xz(gear_to), float); d = a + (b - a) * k
    base = np.array([CASE_X1 + 30, 30.0, 0.0])
    top = base + np.array([d[0], 120.0, d[1]])
    ms = [box(30, 20, 30, 'case', oid=10).xf(T(*base))]
    v = top - base; L = np.linalg.norm(v)
    # 막대: y축 원기둥을 v 방향으로
    ax = math.atan2(v[2], v[1]); az = -math.atan2(v[0], math.hypot(v[1], v[2]))
    ms.append(cyl(4.0, L, 8, 'steel', y0=0.0, oid=11).xf(chain(T(*base), Rx(ax), Rz(az))))
    ms.append(lathe([(0.0, -6.0), (8.0, -6.0), (10.0, 0.0), (0.0, 0.0)], 10, 'black', oid=12).xf(chain(T(*base), Rx(ax), Rz(az), T(0, 10, 0))))
    ms.append(sphere(15.0, 14, 'knob', oid=13).xf(T(*top)))
    return ms

SEC = ((0, 0, 1), 0.0)     # 앞 절반 잘라내기(z>0)
SIDE_SEC = os.environ.get("GB_SEC", "0") == "1"
CAP_OF = {'fork': 'capr', 'gear': 'capc', 'gearw': 'capg', 'shaft': 'caps', 'steel': 'caps', 'sleeve': 'capt', 'dark': 'capd', 'brassr': 'capr', 'hot': 'caph', 'hot5': 'cap5'}
def sectionize(ms):
    for m in ms:
        if m.oid is not None and 20 <= m.oid <= 63:
            m.clip = SEC; m.cap = 'capk' if m.oid in (22, 51, 52, 53, 55) else CAP_OF.get(m.mat, 'capg')
    return ms

def moving(th_in, out_mode, sleeves, th_out_free=0.0, hot=None, clip_sync=None, mats=None, lever=None, fork_hi=None, sec=False):
    """sleeves: {'12': s, '34': s, '5': s} (−1..+1, 1이면 뒤쪽 기어 방향으로 끝까지)."""
    A = angles(th_in, out_mode, th_out_free)
    ms = []
    hot = hot or set()
    def gm(key, default):
        if key in hot: return 'hot5' if key.endswith('5') else 'hot'
        return default
    # 입력축 + 입력 기어(A) + 도그 + 원뿔
    ms.append(shaft_mesh(-112, A_X0 + 4, 0, 12.5, A['in'], gm('in', 'shaft'), oid=20))
    ms.append(shaft_mesh(-112, -80, 0, 13.5, A['in'], gm('in', 'shaft'), oid=20, stripes=14))  # 스플라인(클러치 원판 끼는 곳)
    ms += gear_world(ZA, A_W, 12.0, A_X0, 0, A['in'], gm('in', 'gear'), 21, solid=sec)
    ms.append(dog_world(A_X0 + A_W, A['in'], gm('in', 'gear'), 22))
    ms.append(cone_world(A_X0 + A_W + 4.0, +1, A['in'], 23, clip_sync))
    # 출력축(주축)
    ms.append(shaft_mesh(A_X0 + A_W, CASE_X1 + 52, 0, 14.0, A['out'], gm('out', 'shaft'), oid=24))
    # 출력 플랜지
    fl = lathe_x([(14, 0), (44, 0), (44, 7), (20, 7), (20, 20), (14, 20), (14, 0)], 28, gm('out', 'steel'), oid=25)
    ms.append(fl.xf(chain(T(CASE_X1 + 52, 0, 0), Rx(A['out']))).copy(pattern=stripe_pattern(0, A['out'], 4, 0.12)))
    # 카운터축(한 덩어리 클러스터)
    ms.append(shaft_mesh(-4, 186, -CD, 14.0, A['cs'], gm('cs', 'shaft'), oid=26))
    ms += gear_world(ZB, A_W, 13.0, A_X0, -CD, A['cs'], gm('cs', 'gear'), 27, solid=sec)
    for g, (zc, zm, x0, w, sd) in PAIRS.items():
        ms += gear_world(zc, w, 13.0, x0, -CD, A['c' + g], gm('c' + g, 'gear'), 30 + int(g), solid=sec)
        mat = (mats or {}).get(g, 'gearw')
        ms += gear_world(zm, w, 18.0, x0, 0, A['m' + g], gm('m' + g, mat), 40 + int(g), solid=sec)
        # 싱크로 쪽 도그 이빨 + 원뿔
        xd = x0 + w if sd > 0 else x0 - 4.0
        ms.append(dog_world(xd, A['m' + g], gm('m' + g, mat), 50 + int(g)))
        xg = (x0 + w + 4.0) if sd > 0 else (x0 - 4.0)
        ms.append(cone_world(xg, sd, A['m' + g], 55 + int(g), clip_sync))
    # 싱크로 허브·슬리브·블로커 링·포크
    rails = {'34': -18.0, '12': -18.0, '5': -18.0}
    for key, (xc, hw, ro, gf, gb) in SLEEVES.items():
        s = sleeves.get(key, 0.0)
        xs = xc + s * TRAVEL
        ms.append(hub_world(xc, hw, A['out'], 60, clip_sync))
        ms.append(sleeve_world(xs, hw, ro, A['out'], 61, clip_sync))
        for side, gname in ((-1, gf), (+1, gb)):
            if gname is None: continue
            # 링은 슬리브 끝 바깥 1mm. 슬리브가 그쪽으로 오면 링이 원뿔 쪽으로 1mm 밀림
            push = max(0.0, min(1.0, s * side * TRAVEL - 0.0)) if s * side > 0 else 0.0
            rc = xc + side * (hw + 3.0 + push)
            ms.append(ring_world(rc, side, 'brassr', 62, clip_sync))
        fmat = 'hot' if (fork_hi == key) else 'fork'
        ms += fork_world(xs, ro, rails[key], 63, fmat, None)
    if lever is not None:
        ms += lever_meshes(*lever)
    if sec: sectionize(ms)
    return ms, A

K = 0.01   # 렌더는 0.1m 단위(엔진 편과 같은 외곽선 문턱)로 줄여서. 모델은 mm.
class MCam:
    """mm 좌표를 받는 카메라 포장: 렌더용 안쪽 Cam은 K배 줄인 공간."""
    def __init__(self, eye, target, ortho):
        self.inner = Cam(np.asarray(eye, float) * K, np.asarray(target, float) * K, ortho=float(ortho) * K)
        self.W, self.H, self.ortho = 270, 480, float(ortho)
    def proj(self, P):
        return self.inner.proj(np.asarray(P, float) * K)

def _wrap_pat(f): return lambda Pw: f(Pw / K)
def rend(ms, cam):
    out = []
    S_ = Sc(K)
    for m in ms:
        if m is None: continue
        m2 = m.xf(S_)
        if m.pattern is not None: m2.pattern = _wrap_pat(m.pattern)
        if m.clip is not None:
            cl = m.clip if isinstance(m.clip, list) else [m.clip]
            m2.clip = [(n, d * K) for (n, d) in cl]
        out.append(m2)
    fr = render(out, cam.inner, M, bg=BG)
    fr.cam = cam
    return fr

# =====================================================================
# 카메라
# =====================================================================
def oshot(target, yaw, elev, half, dist=900.0):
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

def drift(sh, t, ax=2.0, ay=1.5):
    e, tg, fv = sh
    o = np.array([ax * math.sin(t * 0.7), ay * math.sin(t * 0.53 + 1.0), 0.0])
    return (tuple(np.asarray(e) + o), tuple(np.asarray(tg) + o), fv)

def pshot(target, yaw, elev, ppu, dist=900.0):
    """도트용 정사영 샷(배율 직접): (eye, target, ortho). 각도는 45°·14.5°/30° 계단."""
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    return (tuple(np.asarray(target, float) + d * dist), tuple(target), 240.0 / ppu)
SHOT = {
    'iso':   pshot((100.0, 8.0, 0.0), -45, 30, 1.0),       # 입구·끝: 기어 뭉치 크게
    'isoW':  pshot((96.0, 26.0, 0.0), -45, 30, 0.75),      # 비교: 레버까지
    'sideA': pshot((40.0, 2.0, 0.0), 0, 14.4775, 1.25),
    'sideB': pshot((150.0, 2.0, 0.0), 0, 14.4775, 1.25),
    'side':  pshot((104.0, 2.0, 0.0), 0, 14.4775, 1.25),
    'sideC': pshot((118.0, 8.0, 0.0), 0, 14.4775, 1.5),
    'sync':  pshot((112.0, 58.0, 0.0), 0, 14.4775, 2.0),
    'g5':    pshot((168.0, 2.0, 0.0), 0, 14.4775, 1.25),
}
def camof(sh): return MCam(sh[0], sh[1], sh[2])
def cam_lerp(a, b, k):
    e = ease(k); return MCam(lerp(a[0], b[0], e), lerp(a[1], b[1], e), float(lerp(a[2], b[2], e)))
def drift(sh, t, ax=2.0, ay=1.5):
    e, tg, o_ = sh
    o = np.array([ax * math.sin(t * 0.7), ay * math.sin(t * 0.53 + 1.0), 0.0])
    return (tuple(np.asarray(e) + o), tuple(np.asarray(tg) + o), o_)

# =====================================================================
# 2D 덧그림
# =====================================================================
FONTDIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts')
_F11 = ImageFont.truetype(os.path.join(FONTDIR, 'Galmuri11-Bold.ttf'), 11)
_F9 = ImageFont.truetype(os.path.join(FONTDIR, 'Galmuri9.ttf'), 9)
_GL = {}
def glyphs(s, small=False):
    key = (s, small)
    if key not in _GL:
        f = _F9 if small else _F11
        im = Image.new('L', (len(s) * 12 + 8, 16), 0); d = ImageDraw.Draw(im); d.fontmode = '1'
        d.text((1, 1), s, font=f, fill=255)
        a = np.asarray(im) > 127; ys, xs = np.nonzero(a)
        if len(xs): ys = ys - ys.min(); xs = xs - xs.min()
        _GL[key] = (ys, xs)
    return _GL[key]

def ntext(img, s, x, y, col, center=False, box=None, small=False, border=None):
    ys, xs = glyphs(s, small)
    if len(xs) == 0: return 0
    w = xs.max() + 1; h = ys.max() + 1
    x = int(round(x - (w / 2 if center else 0))); y = int(round(y))
    H, W = img.shape[:2]
    x = int(min(max(x, 4), W - w - 4)); y = int(min(max(y, 4), H - h - 4))
    if box is not None:
        bc = np.asarray(border if border is not None else box, float)
        img[y - 4:y + h + 4, x - 5:x + w + 5] = INK
        img[y - 3:y + h + 3, x - 4:x + w + 4] = bc
        img[y - 2:y + h + 2, x - 3:x + w + 3] = np.asarray(box, float) * 0.35
    else:
        for (oy, ox) in ((1, 0), (0, 1), (1, 1), (-1, 0), (0, -1), (-1, -1), (1, -1), (-1, 1)):
            Y = ys + y + oy; X = xs + x + ox; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W); img[Y[ok], X[ok]] = INK
    Y = ys + y; X = xs + x; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W)
    img[Y[ok], X[ok]] = np.asarray(col, float)
    return w

def P2(cam, p):
    s, _ = cam.proj(np.asarray(p, float)); return float(s[0]), float(s[1])

def star(img, x, y, r, col=None):
    col = hx('fee761') if col is None else col
    H, W = img.shape[:2]; x = int(round(x)); y = int(round(y)); r = int(round(r))
    def P(xx, yy, c_):
        if 0 <= xx < W and 0 <= yy < H: img[yy, xx] = c_
    for c_, g in ((INK, 1), (col, 0)):
        for k in range(-r - g, r + g + 1):
            for t in range(-g, g + 1):
                P(x + k, y + t, c_); P(x + t, y + k, c_)
        rd = max(1, r // 2)
        for k in range(-rd - g, rd + g + 1):
            P(x + k, y + k, c_); P(x + k, y - k, c_)
    P(x, y, WHT)

def sparks(img, x, y, k, seed, col=None):
    """원뿔 마찰 불꽃: 짧은 선 몇 개가 튐."""
    col = hx('feae34') if col is None else col
    for i in range(7):
        a = -math.pi * (0.15 + 0.7 * hash01(i, seed)); L = 4 + 10 * k * (0.5 + hash01(i, seed + 3))
        x0 = x + 2 * math.cos(a); y0 = y + 2 * math.sin(a)
        line2(img, x0 + 1, y0 + 1, x0 + L * math.cos(a) + 1, y0 + L * math.sin(a) + 1, INK)
        line2(img, x0, y0, x0 + L * math.cos(a), y0 + L * math.sin(a), col if i % 2 else hx('fff4b0'))

def arc_arrow(img, cxp, cyp, rx, ry, a0, a1, col):
    n = 16; A = np.linspace(a0, a1, n)
    pts = [(cxp + rx * math.cos(a), cyp + ry * math.sin(a)) for a in A]
    for (o, cc) in ((1, INK), (0, col)):
        for i in range(n - 1):
            line2(img, pts[i][0] + o, pts[i][1] + o, pts[i + 1][0] + o, pts[i + 1][1] + o, cc)
            if o == 0: line2(img, pts[i][0], pts[i][1] - 1, pts[i + 1][0], pts[i + 1][1] - 1, cc)
    x1, y1 = pts[-1]; x0, y0 = pts[-3]; ang = math.atan2(y1 - y0, x1 - x0)
    for (o, cc) in ((1, INK), (0, col)):
        for s in (-1, 1):
            line2(img, x1 + o, y1 + o, x1 - 5 * math.cos(ang + s * 0.6) + o, y1 - 5 * math.sin(ang + s * 0.6) + o, cc)

def spin_mark(img, cam, x, y, r, direction, col, t):
    """축 둘레 회전 화살표(옆에서 본 원: 납작한 타원)."""
    cxp, cyp = P2(cam, (x, y, 0))
    ppu = cam.H / 2 / cam.ortho
    rx = 5; ry = r * ppu
    if direction == 0: return
    a = (t * 2.0) % 1.0
    if direction > 0: arc_arrow(img, cxp, cyp, rx + 3, ry + 3, -1.3, 1.3, col)
    else: arc_arrow(img, cxp, cyp, rx + 3, ry + 3, 1.3, -1.3, col)

def path_chev(img, cam, pts3, t, col, gap=9):
    S = [P2(cam, p) for p in pts3]
    for i in range(len(S) - 1):
        chevrons(img, S[i][0], S[i][1], S[i + 1][0], S[i + 1][1], t, col, gap=gap, size=4)

def panel(img, x0, y0, x1, y1, edge=None):
    img[y0 - 2:y1 + 2, x0 - 2:x1 + 2] = INK
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * 0.25 + np.array([14, 16, 32]) * 0.75
    if edge is not None:
        img[y0:y0 + 2, x0:x1] = edge

def bar(img, x0, y0, w, h, frac, col):
    img[y0 - 1:y0 + h + 1, x0 - 1:x0 + w + 1] = INK
    img[y0:y0 + h, x0:x0 + w] = hx('262b44')
    fw = int(round(w * max(0.0, min(1.0, frac))))
    if fw > 0:
        img[y0:y0 + h, x0:x0 + fw] = col
        img[y0:y0 + 1, x0:x0 + fw] = np.minimum(255, np.asarray(col) * 1.3 + 30)

# =====================================================================
# 구간 공통
# =====================================================================
def db_of(cx):
    """구간 안 박(박자에 몰린 시간)."""
    return (cx.cyc + cx.ph) * CYCLE_BEATS * cx.seg.get('slow', 1)

def accent(cx): return math.exp(-cx.beat_since / 0.09)
def bidx(cx): return int(round((cx.u - cx.beat_since) / cx.beat))

def th_in_of(cx): return 2 * math.pi * cx.mt

def side_scene(cam, th_in, out_mode, sleeves, sec=SIDE_SEC, **kw):
    ms = list(cached('stat', statics))
    mv, A = moving(th_in, out_mode, sleeves, sec=sec, **kw)
    fr = rend(ms + mv, cam)
    return fr, A

def gear_name_tag(img, cam, g, txt, col, dy=-62):
    zc, zm, x0, w, sd = PAIRS[g]
    x, y = P2(cam, (x0 + w / 2, rp(zm) + 6, 0))
    ntext(img, txt, x, y + dy if False else y - 16, col, center=True, box=col)

# ---------- 실제 속도(입구) ----------
def iso_frame(cx, th_in, gear='3', blur=1, lever=None, extra_hot=None, cam=None):
    cam = cam or camof(SHOT['iso'])
    acc = None
    for j in range(blur):
        th = th_in + 2 * math.pi * cx.dt_cyc * j / blur
        fr, A = side_scene(cam, th, gear, sleeve_state(gear), sec=False, lever=lever or (gear, gear, 1.0), hot=extra_hot)
        acc = fr.col.copy() if acc is None else acc + fr.col
    return acc / blur, cam, fr

def sleeve_state(gear):
    st = {'12': 0.0, '34': 0.0, '5': 0.0}
    if gear in GEARS_OF:
        k, s = GEARS_OF[gear]; st[k] = float(s)
    return st

def draw_real(cx):
    k = min(1.0, cx.u / cx.seg_len)
    sh = SHOT['iso']
    cam = MCam(sh[0], sh[1], sh[2] * (1 - 0.04 * k))
    img, cam, fr = iso_frame(cx, th_in_of(cx), '3', blur=4, cam=cam)
    a = accent(cx)
    # 박마다: 입력축 끝(엔진 쪽)과 출력 플랜지에 번쩍
    if a > 0.15:
        bi = bidx(cx)
        p = (-100, 0, 0) if bi % 2 == 0 else (CASE_X1 + 58, 0, 0)
        x, y = P2(cam, p); star(img, x, y, 2 + 6 * a)
    x, y = P2(cam, (-100, 16, 0)); ntext(img, '엔진 →', x - 4, y - 22, hx('feae34'), center=True)
    x, y = P2(cam, (CASE_X1 + 58, 40, 0)); ntext(img, '→ 바퀴', x + 6, y - 20, hx('63c74d'), center=True)
    cx.tag_xy = None
    return img

# ---------- 구조(입력 → 카운터 → 출력 기어) ----------
def draw_layout(cx):
    db = db_of(cx); u = cx.u; t = cx.t
    # 카메라: 입력축 쪽에서 출력축 쪽으로 옆걸음(트럭)
    k = min(1.0, u / cx.seg_len)
    a_ = SHOT['sideA']; b_ = SHOT['sideB']
    # 카메라는 실제 시간으로 부드럽게: 0~2박 위에서 옆으로 내려오고, 2~8박 입력축 → 출력축 옆걸음
    B = cx.beat
    if u < 2 * B:
        cam = cam_lerp(SHOT['iso'], a_, u / (2 * B))
    else:
        cam = cam_lerp(a_, b_, (u - 2 * B) / (6 * B))
    stage = 0 if db < 2 else (1 if db < 4 else 2)
    hot = {'in'} if stage == 0 else ({'in', 'cs'} | {'c' + g for g in PAIRS}) if stage == 1 else ({'cs'} | {'c' + g for g in PAIRS} | {'m' + g for g in PAIRS})
    fr, A = side_scene(cam, th_in_of(cx), 'N', sleeve_state('N'), hot=hot)
    img = fr.col
    # 힘의 길(움직이는 >)
    path_chev(img, cam, [(-110, 22, 40), (A_X0 + A_W / 2, 22, 40)], t, hx('feae34'))
    if stage >= 1:
        path_chev(img, cam, [(A_X0 + A_W / 2, -8, 40), (A_X0 + A_W / 2, -CD + 10, 40)], t, hx('feae34'))
        path_chev(img, cam, [(0, -CD - 26, 50), (180, -CD - 26, 50)], t, hx('2ce8f5'))
    if stage >= 2:   # 박마다 한 쌍씩: 카운터 기어 → 출력축 기어
        g = ('3', '2', '1', '5')[bidx(cx) % 4]
        zc, zm, x0, w, sd = PAIRS[g]
        path_chev(img, cam, [(x0 + w / 2, -CD + rp(zc) - 10, 56), (x0 + w / 2, -8, 56)], t, hx('2ce8f5'), gap=7)
    # 회전 방향
    spin_mark(img, cam, -60, 0, 14, +1, hx('feae34'), t)
    if stage >= 1: spin_mark(img, cam, 120, -CD, 16, -1, hx('2ce8f5'), t)
    # 박마다: 지금 일하는 물림점
    a = accent(cx)
    if a > 0.15:
        pts = [(A_X0 + A_W / 2, -rp(ZA), 45)]
        if stage >= 2: pts = [(PAIRS[g][2] + PAIRS[g][3] / 2, -CD + rp(PAIRS[g][0]), 50) for g in ('3', '2', '1', '5')][bidx(cx) % 4:bidx(cx) % 4 + 1]
        for p in pts:
            x, y = P2(cam, p); star(img, x, y, 2 + 6 * a)
    cx.tag_xy = (8, 384)
    return img

# ---------- 중립: 기어는 돌지만 출력축은 정지 ----------
def draw_free(cx):
    db = db_of(cx); u = cx.u; t = cx.t
    bi = bidx(cx)
    # 박마다 한 칸씩 당겨 들어가는 펀치 줌(박 위에서만 배율이 바뀜)
    # 4박째에 시작해 2박 동안 부드럽게 당겨 들어감(순간 펀치 줌 대신)
    cam = cam_lerp(SHOT['side'], SHOT['sideC'], (u - 4 * cx.beat) / (2 * cx.beat)) if u >= 4 * cx.beat else camof(SHOT['side'])
    fr, A = side_scene(cam, th_in_of(cx), 'N', sleeve_state('N'), hot={'m1', 'm2', 'm3', 'm5'} if db >= 4 else None)
    img = fr.col
    t2 = t
    for g in ('3', '2', '1', '5'):
        zc, zm, x0, w, sd = PAIRS[g]
        spin_mark(img, cam, x0 + w / 2, 0, rp(zm) * 0.55, +1, hx('fee761') if db >= 4 else hx('c0cbdc'), t2)
    # 출력축은 정지: 빨간 표시
    if db >= 4:
        x, y = P2(cam, (CASE_X1 + 40, 0, 20))
        ntext(img, '출력축 정지', x - 10, y - 46, hx('ff0044'), center=True, box=hx('ff0044'))
        x2, y2 = P2(cam, (CASE_X1 + 40, 0, 0))
        for o in (-1, 0, 1):
            line2(img, x2 - 6, y2 - 6 + o, x2 + 6, y2 + 6 + o, INK); line2(img, x2 - 6, y2 + 6 + o, x2 + 6, y2 - 6 + o, INK)
        line2(img, x2 - 6, y2 - 6, x2 + 6, y2 + 6, hx('ff0044')); line2(img, x2 - 6, y2 + 6, x2 + 6, y2 - 6, hx('ff0044'))
        # 확대경: 1단 기어 안쪽 바늘 베어링(기어와 축 사이 틈)
    a = accent(cx)
    if a > 0.15:
        g = ('3', '2', '1', '5')[bi % 4]
        zc, zm, x0, w, sd = PAIRS[g]
        x, y = P2(cam, (x0 + w / 2, -CD + rp(zc), 60)); star(img, x, y, 2 + 6 * a)
    cx.tag_xy = (8, 384)
    return img

# ---------- 싱크로 확대(단면) ----------
CLIP_SYNC = ((0, 0, 1), 0.0)
def sync_state(sid, db):
    """(슬리브 위치 0~1, 1단 기어 속도 비(축 대비), 출력축 회전?)."""
    if sid == 'sync1':
        if db < 1: s = 0.0
        else: s = min(1.0, (db - 1)) * (1.4 / TRAVEL)     # 링까지 다가감
        w = 1.0 if db < 2 else max(0.0, 1.0 - (db - 2) / 2.0)
        return s, w
    if sid == 'sync2':
        s = (1.4 + (TRAVEL - 1.4) * min(1.0, db / 0.6)) / TRAVEL
        return s, 0.0
    return 1.0, 0.0

W0 = 1.0 / (CYCLE_BEATS * 2)   # 입력축 바퀴/박 (slow=2)
def sync_th_in(sid, db, mt0):
    """싱크로 구간 입력축 각: 원뿔이 기어(와 입력축)를 멈춰 세움(정지한 차에 1단 넣기)."""
    if sid == 'sync1':
        if db < 2: rev = W0 * db
        else:
            x = min(db - 2, 2.0); rev = W0 * 2 + W0 * (x - x * x / 4.0)
        return 2 * math.pi * rev
    if sid == 'sync2':
        return 2 * math.pi * (W0 * 3)
    # sync3: 클러치를 떼면 다 같이 다시 돈다
    x = db
    rev = W0 * 3 + (W0 * x * x / 2 if x < 1 else W0 * (0.5 + (x - 1)))
    return 2 * math.pi * rev

def sync_cam(cx, sh):
    if cx.seg['id'] == 'sync1' and cx.u < 2 * cx.beat:     # 2박 동안 싱크로 쪽으로 미끄러져 들어감
        k = ease(cx.u / (2 * cx.beat)); nud = 1.0 * accent(cx)
        e0 = lerp(SHOT['sideC'][0], sh[0], k); t0 = lerp(SHOT['sideC'][1], sh[1], k)
        return MCam(e0 + (0, nud, 0), t0 + (0, nud, 0), float(lerp(SHOT['sideC'][2], sh[2], k)))
    nud = 1.0 * accent(cx)
    return MCam(np.asarray(sh[0]) + (0, nud, 0), np.asarray(sh[1]) + (0, nud, 0), sh[2])

MAG = (200, 222, 44)          # 확대경 원(원본 좌표 x, y, 반지름)
MAG_T = (127.5, 31.5)         # 확대경이 보는 곳: 링·도그 이빨
def draw_sync(cx):
    sid = cx.seg['id']; db = db_of(cx); t = cx.t; bi = bidx(cx)
    s, wfrac = sync_state(sid, db)
    th = sync_th_in(sid, db, cx.mt)
    cam = sync_cam(cx, SHOT['sync'])
    out_mode = 'N' if (sid == 'sync1' or (sid == 'sync2' and db < 0.6)) else '1'
    hot = set()
    if sid == 'sync3': hot = {'m1', 'c1'}
    if sid == 'sync2' and db >= 0.6: hot = {'m1'}
    sl = {'12': s, '34': 0.0, '5': 0.0}
    ms = list(cached('stat', statics))
    mv, A = moving(th, out_mode, sl, th_out_free=0.0, hot=hot, fork_hi='12' if sid == 'sync1' else None, sec=True)
    fr = rend(ms + mv, cam); img = fr.col
    zc, zm, x0, w, sd = PAIRS['1']
    xc, hw, ro, gf, gb = SLEEVES['12']
    xs = xc + s * TRAVEL
    # 확대경: 같은 장면을 6배로(링·원뿔·도그 단면)
    mcam = MCam(np.array([MAG_T[0], MAG_T[1], 0.0]) + np.array([0, math.sin(math.radians(14.4775)), math.cos(math.radians(14.4775))]) * 900,
                (MAG_T[0], MAG_T[1], 0.0), 240.0 / 4.0)
    ins = rend(ms + mv, mcam).col
    def MP(p): return P2(mcam, p)
    # 확대경 안 덧그림(그 좌표계에서 그린 뒤 원으로 오림)
    if sid == 'sync1' and db >= 2:
        x, y = MP((xc + hw + 3.0, 27.6, 0))
        sparks(ins, x, y - 4, min(1.0, cx.beat_since / 0.25), bi * 7 + int(t * 20) % 3)
    if sid == 'sync2' and bi == 0 and cx.beat_since < 0.4:
        x, y = MP((x0 - 4, DOG_R1, 0)); star(ins, x, y, 4 + 10 * accent(cx))
    for (p, txt, col, dx, dy) in (((xc + hw + 3.0, 31.6, 0), '링', hx('feae34'), -24, -22), ((x0 - 2, DOG_R1, 0), '도그', hx('f6757a'), 14, 22),
                                  ((xc + hw + 5.0, 25.0, 0), '원뿔', hx('c0cbdc'), -26, 10)):
        x, y = MP(p); tx, ty = x + dx, y + dy
        line2(ins, x, y, tx, ty, INK); line2(ins, x + 1, y, tx + 1, ty, col)
        ntext(ins, txt, tx, ty - 6, col, center=True, box=col)
    src = P2(cam, (MAG_T[0], MAG_T[1], 0))
    magnifier(img, ins, MAG[0], MAG[1], MAG[2], src_xy=src)
    # 포크 미는 화살표(sync1 앞 2박)
    if sid == 'sync1' and db < 2.2:
        x, y = P2(cam, (xs, RAIL_Y + 6, 0))
        for o, c_ in ((1, INK), (0, hx('fee761'))):
            arrow2(img, x - 16 + o, y + o, x + 14 + o, y + o, c_, 5, 3)
    if sid == 'sync2' and cx.beat_since < 0.4 and bi == 0:
        ntext(img, '철컥!', MAG[0], MAG[1] + MAG[2] + 8 - int(5 * accent(cx)), hx('fee761'), center=True)
    # 속도 막대: 1단 기어 vs 출력축(차가 서 있어 0)
    gear_speed = wfrac if sid == 'sync1' else (0.0 if sid == 'sync2' else min(1.0, db))
    shaft_speed = 0.0 if sid != 'sync3' else min(1.0, db)
    px0, py0 = 14, 162
    panel(img, px0 - 4, py0 - 4, px0 + 132, py0 + 32, edge=hx('feae34'))
    ntext(img, '1단 기어', px0, py0, hx('fee761'))
    bar(img, px0 + 50, py0 + 2, 50, 7, gear_speed, hx('f77622'))
    ntext(img, '출력축', px0, py0 + 16, hx('63c74d'))
    bar(img, px0 + 50, py0 + 18, 50, 7, shaft_speed, hx('63c74d'))
    for (v, yy) in ((gear_speed, py0), (shaft_speed, py0 + 16)):
        if v < 0.02: ntext(img, '정지', px0 + 104, yy, hx('ff6a50'))
    # 이름표(본 화면)
    lbls = [((xs - 4, ro, 0), '슬리브', hx('63c74d'), -30, -34), ((x0 + w * 0.8, rp(zm) * 0.6, 0), '1단 기어', hx('f6757a'), 22, 40)]
    if sid == 'sync1': lbls.append(((xs + 2, RAIL_Y - 10, 0), '포크', hx('e4a672'), -30, -4))
    for (p, txt, col, dx, dy) in lbls:
        x, y = P2(cam, p); tx, ty = x + dx, y + dy
        line2(img, x, y, tx, ty + 6, INK); line2(img, x + 1, y, tx + 1, ty + 6, col)
        ntext(img, txt, tx, ty - 2, col, center=True, box=col)
    a = accent(cx)
    if a > 0.15 and not (sid == 'sync2' and bi == 0):
        if sid == 'sync1': p = [(xs, RAIL_Y + 4, 0), (xc + hw + 3, 31.0, 0), (xc + hw + 3, 27.0, 0), (xc + hw + 3, 27.0, 0)][bi % 4]
        else: p = (x0 + w / 2, rp(zm) + MOD, 0)
        x, y = P2(cam, p); star(img, x, y, 2 + 5 * a)
    cx.tag_xy = (8, 384)
    return img

# ---------- 1단 / 5단: 힘의 길 + 바퀴 수 세기 ----------
def counter_panel(img, n_in, n_out, col):
    px0, py0 = 12, 160
    panel(img, px0 - 4, py0 - 4, px0 + 132, py0 + 34, edge=col)
    ntext(img, '입력축', px0, py0, hx('feae34'))
    ntext(img, f'{n_in:4.1f} 바퀴', px0 + 52, py0, hx('ffffff'))
    ntext(img, '출력축', px0, py0 + 16, hx('63c74d'))
    ntext(img, f'{n_out:4.1f} 바퀴', px0 + 52, py0 + 16, hx('ffffff'))

def draw_drive(cx):
    sid = cx.seg['id']; db = db_of(cx); t = cx.t; bi = bidx(cx)
    g = '1' if sid == 'first' else '5'
    # 카메라: 1단은 입력 → 1단 기어 → 출력으로 힘을 따라감, 5단은 뒤쪽에서 위로 살짝(매치 컷 후 고정)
    if sid == 'first':
        cam = cam_lerp(SHOT['sideA'], SHOT['sideB'], cx.u / (8 * cx.beat))   # 실제 시간으로 8박 내내 부드럽게 옆걸음
    else:
        cam = camof(SHOT['g5'])
    hot = {'in', 'cs', 'c' + g, 'm' + g, 'out'}
    th = th_in_of(cx)
    if sid == 'fifth' and db < 0.5:
        # 첫 박: 1단 → 5단 슬리브가 툭 옮겨감
        kk = db / 0.5
        sl = {'12': 1.0 - kk, '34': 0.0, '5': -kk}
    else:
        sl = sleeve_state(g)
    fr, A = side_scene(cam, th, g, sl, hot=hot)
    img = fr.col
    zc, zm, x0, w, sd = PAIRS[g]
    colp = hx('feae34') if g == '1' else hx('2ce8f5')
    path_chev(img, cam, [(-110, 20, 45), (A_X0 + A_W / 2, 20, 45), (A_X0 + A_W / 2, -CD + 8, 45), (x0 + w / 2, -CD + 8, 60),
                         (x0 + w / 2, -12, 60), (x0 + w / 2, -12, 60), (CASE_X1 + 50, -12, 60)], t, colp)
    # 바퀴 수
    n_in = max(0.0, (cx.cyc + cx.ph))          # 한 사이클 = 입력축 1바퀴
    counter_panel(img, n_in, n_in / RATIO[g], colp)
    a = accent(cx)
    if a > 0.15:
        p = [(A_X0 + A_W / 2, -rp(ZA), 45), (x0 + w / 2, -CD + rp(zc), 60), (x0 + w / 2, -CD + rp(zc), 60), (CASE_X1 + 52, 30, 0)][bi % 4]
        x, y = P2(cam, p); star(img, x, y, 2 + 6 * a, colp if bi % 4 == 3 else None)
    # 기어 이름표
    x, y = P2(cam, (x0 + w / 2, rp(zm) + 4, 0))
    ntext(img, f'{zm}T', x, y - 14, colp, center=True, box=colp)
    x, y = P2(cam, (x0 + w / 2, -CD - rp(zc) - 4, 0))
    ntext(img, f'{zc}T', x, min(390, y + 4), colp, center=True, box=colp)
    cx.tag_xy = (8, 384) if sid == 'first' else (150, 384)
    return img

# ---------- 기어비 비교(아이소, 박마다 한 단씩 철컥) ----------
W51 = [('1', 3.625), ('2', 2.043), ('3', 1.394), ('4', 1.000), ('5', 0.802)]
def draw_compare(cx):
    db = db_of(cx); bi = min(3, bidx(cx))
    seq = ['2', '3', '4', '5']
    prev = ['1', '2', '3', '4'][bi]; cur = seq[bi]
    k = min(1.0, (db - math.floor(db + 1e-9)) / 0.35) if db >= 0 else 1.0
    k = 1.0 if db - bi > 0.35 else max(0.0, (db - bi) / 0.35)
    cam = camof(SHOT['isoW'])
    g_eff = cur if k >= 0.6 else 'N'
    sl = {kk: (sleeve_state(prev)[kk] * (1 - min(1, k * 2)) + sleeve_state(cur)[kk] * max(0, k * 2 - 1)) for kk in ('12', '34', '5')}
    ms = list(cached('stat', statics))
    hot = {'m' + cur} if cur != '4' else {'in', 'out'}
    mv, A = moving(th_in_of(cx), g_eff, sl, hot=hot, lever=(prev, cur, ease(k)), fork_hi=GEARS_OF[cur][0])
    fr = rend(ms + mv, cam); img = fr.col
    # 막대 그래프: 기어비(높을수록 힘, 낮을수록 속도)
    x0, y0, x1, y1 = 22, 300, 248, 396
    panel(img, x0, y0, x1, y1, edge=hx('feae34'))
    base = y1 - 16; hmax = 62
    for j, (gname, r) in enumerate(W51):
        bx = x0 + 14 + j * 44; h = int(round(hmax * r / 3.625))
        on = (gname == cur and k >= 0.6) or (j == 0 and False)
        col = hx('f77622') if gname == '1' else (hx('0099db') if gname == '5' else hx('8b9bb4'))
        if on: col = hx('fee761')
        img[base - h - 1:base + 1, bx - 1:bx + 23] = INK
        img[base - h:base, bx:bx + 22] = col
        img[base - h:base - h + 2, bx:bx + 22] = np.minimum(255, col * 1.25 + 30)
        ntext(img, {'1': '3.63', '2': '2.04', '3': '1.39', '4': '1.00', '5': '0.80'}[gname], bx + 11, base - h - 12, hx('ffffff'), center=True)
        ntext(img, gname + '단', bx + 11, base + 3, hx('c0cbdc') if not on else hx('fee761'), center=True)
    a = accent(cx)
    if a > 0.15:
        j = int(cur) - 1; bx = x0 + 14 + j * 44 + 11
        star(img, bx, base - int(hmax * W51[j][1] / 3.625) - 18, 2 + 5 * a)
    x, y = P2(cam, (CASE_X1 + 30, 190, 0)); ntext(img, cur + '단', x + 18, y - 6, hx('fee761'), box=hx('feae34'))
    cx.tag_xy = None
    return img

def draw_end(cx):
    cam = camof(SHOT['iso'])
    fr, A = side_scene(cam, th_in_of(cx), '3', sleeve_state('3'), sec=False, lever=('3', '3', 1.0))
    img = fr.col
    x, y = P2(cam, (-100, 16, 0)); ntext(img, '엔진 →', x - 4, y - 22, hx('feae34'), center=True)
    x, y = P2(cam, (CASE_X1 + 58, 40, 0)); ntext(img, '→ 바퀴', x + 6, y - 20, hx('63c74d'), center=True)
    a = accent(cx)
    if a > 0.15 and bidx(cx) == 0:
        x, y = P2(cam, (-100, 0, 0)); star(img, x, y, 2 + 6 * a)
    cx.tag_xy = None
    return img

DRAW = {'real': draw_real, 'layout': draw_layout, 'free': draw_free, 'sync1': draw_sync, 'sync2': draw_sync, 'sync3': draw_sync,
        'first': draw_drive, 'fifth': draw_drive, 'compare': draw_compare, 'end': draw_end}

def draw3(cx):
    return DRAW[cx.seg['id']](cx)
