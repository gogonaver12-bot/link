"""클러치 편(2세대, 3D 도트). 수동 변속기 단판 건식 클러치 절개도. 단위 1 = 1mm, 실제 비율:
클러치 디스크 지름 240mm(마찰재 안지름 160mm, 두께 8.3mm, 비틀림 댐퍼 스프링 6개), 플라이휠 지름 290mm,
압력판 두께 15mm, 다이어프램 스프링(손가락 18개, 지렛대비 4:1: 베어링 8mm → 압력판 2mm),
릴리스 베어링, 포크(지렛대비 3:1), 유압 슬레이브 실린더, 변속기 입력축 지름 24mm.
축은 x(왼쪽 = 엔진, 오른쪽 = 변속기), 플라이휠 마찰면 x=0.
비트 beats/s-clutch 92bpm 14마디. CYCLE_BEATS=4 & slow=1: 플라이휠 한 바퀴 = 한 마디(2,000rpm의 1/87)."""
import numpy as np, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import *
from PIL import Image, ImageDraw, ImageFont

ENGINE3 = True
SCENE_Y = 120
NEXT_TEXT = '다음 원리: 모터는 어떻게 돌까?'
RPM0 = 2000
REAL_PERIOD = 60 / RPM0         # 플라이휠 한 바퀴(2,000rpm) = 0.03초
CYCLE_BEATS = 4                 # slow=1이면 한 바퀴가 한 마디(4박) → 92bpm에서 1/87 속도
BEAT = 60 / 92.0                # 노래 beats/s-clutch
REAL_SLOW = REAL_PERIOD / (CYCLE_BEATS * BEAT)   # 실제 속도 구간: 한 사이클 = 실제 한 바퀴

TC = {'fw': (150, 90, 60), 'disc': (196, 110, 40), 'pp': (90, 100, 130), 'dia': (40, 120, 200), 'brg': (40, 150, 120),
      'fork': (200, 60, 70), 'shaft': (110, 80, 190), 'hyd': (200, 130, 30), 'ok': (50, 150, 70), 'gap': (210, 60, 60)}
SEGMENTS = [
    dict(id='real', bars=1, slow=REAL_SLOW, label='실제 속도', sub='2,000rpm · 1초에 33바퀴',
         caps=[(0, '클러치 밟으면', '뭐가 떨어질까?', 'What lets go when you press it?')]),
    dict(id='parts', bars=2, slow=1, sub='부품 7개 · 분해도',
         caps=[(0, '엔진 쪽은 플라이휠', '바퀴 쪽은 디스크', 'Flywheel: engine · Disc: wheels'),
               (4, '디스크는 240mm', '양면에 마찰재', '240 mm disc, lined both sides')],
         tags=[(0, 1, '플라이휠|FLYWHEEL', TC['fw']), (1, 2, '클러치 디스크|CLUTCH DISC', TC['disc']),
               (2, 3, '압력판|PRESSURE PLATE', TC['pp']), (3, 4, '다이어프램 스프링|DIAPHRAGM SPRING', TC['dia']),
               (4, 5, '마찰재 2장|FRICTION LINING', TC['disc']), (5, 6, '댐퍼 스프링 6개|DAMPER SPRINGS', TC['dia']),
               (6, 7, '스플라인 허브|SPLINED HUB', TC['pp']), (7, 8, '변속기 입력축|INPUT SHAFT', TC['shaft'])]),
    dict(id='engaged', bars=2, slow=1, sub='발 뗀 상태 · 절개도',
         caps=[(0, '발을 떼면', '스프링이 꽉 문다', 'Pedal up: the spring clamps'),
               (4, '약 660kg 힘으로', '엔진과 바퀴가 한 몸', '~660 kg: engine and wheels lock')],
         tags=[(0, 4, '다이어프램 → 압력판|SPRING PUSHES PLATE', TC['dia']), (4, 8, '디스크 꽉 물림|DISC CLAMPED', TC['ok'])]),
    dict(id='press', bars=3, slow=1, sub='다이어프램 = 지렛대',
         caps=[(0, '페달을 밟으면', '기름이 포크를 민다', 'Pedal → fluid → fork'),
               (4, '베어링이 손가락을', '엔진 쪽으로 8mm', 'Bearing pushes the fingers 8 mm'),
               (8, '반전! 안으로 누르면', '판은 밖으로 빠진다', 'Twist: push in, plate pulls out')],
         tags=[(0, 4, '유압 → 포크|HYDRAULIC → FORK', TC['hyd']), (4, 8, '베어링 → 손가락|BEARING → FINGERS', TC['brg']),
               (8, 12, '지렛대 4:1|LEVER 4:1', TC['dia'])]),
    dict(id='gap', bars=2, slow=1, sub='확대 · 마찰면 틈',
         caps=[(0, '틈은 겨우 2mm', '디스크가 혼자 돈다', 'Only ~2 mm: the disc floats'),
               (4, '그 사이 기어 변속', '엔진은 계속 돈다', 'Shift now, the engine keeps spinning')],
         tags=[(0, 4, '끊김|DISENGAGED', TC['gap']), (4, 8, '디스크 속도 ↓|DISC SLOWS', TC['shaft'])]),
    dict(id='release', bars=2, slow=1, sub='페달 떼는 중 · 반클러치',
         caps=[(0, '천천히 떼면', '미끄러지며 맞춰짐', 'It slips until speeds match'),
               (4, '속도가 같아지면', '딱! 다시 한 몸', 'Same speed: locked again')],
         tags=[(0, 4, '미끄러짐|SLIP', TC['hyd']), (4, 8, '연결|ENGAGED', TC['ok'])]),
    dict(id='loop', bars=2, slow=1, sub='클러치 = 힘의 스위치',
         caps=[(0, '엔진은 안 멈춘다', '잠깐 끊을 뿐', 'The engine never stops, it lets go')]),
]
SFX = {
    'real': [(0.0, 'tick', 0.22)],                                                     # 1초에 33번: 엔진 웅
    'parts': [(0.0, 'clunk', 0.7), (0.25, 'click', 0.7), (0.5, 'clunk', 0.6), (0.75, 'click', 0.7)],
    'engaged': [(0.0, 'hit', 0.7), (0.25, 'tick', 0.5), (0.5, 'clunk', 0.6), (0.75, 'tick', 0.5)],
    'press': [(0.0, 'hiss', 0.7), (0.25, 'click', 0.8), (0.5, 'hiss', 0.5), (0.75, 'click', 0.8)],
    'gap': [(0.0, 'whoosh', 0.6), (0.25, 'tick', 0.4), (0.5, 'whoosh', 0.45), (0.75, 'tick', 0.4)],
    'release': [(0.0, 'buzz', 0.7), (0.25, 'buzz', 0.6), (0.5, 'buzz', 0.7), (0.75, 'clunk', 0.6)],
    'loop': [(0.0, 'clunk', 0.5), (0.25, 'tick', 0.4), (0.5, 'click', 0.4), (0.75, 'tick', 0.4)],
}
SEG_B0 = {}
_b = 0
for _s in SEGMENTS:
    SEG_B0[_s['id']] = _b; _b += 4 * _s['bars']
TOTAL_BEATS = _b

# =====================================================================
# 재료
# =====================================================================
M = dict(MATS)
M.update({
    'fw':    ramp('181425', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff'),   # 플라이휠(주철 가공면)
    'ring':  ramp('3e2731', '733e39', 'b86f50', 'c28569', 'e4a672', 'ead4aa'),   # 링기어
    'lining': ramp('3e2731', '733e39', 'b86f50', 'd77643', 'e4a672', 'ead4aa'),  # 마찰재(갈색)
    'linhot': ramp('733e39', 'be4a2f', 'd77643', 'f77622', 'feae34', 'fee761'),  # 미끄러질 때 달아오름
    'dsteel': ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),  # 디스크 강판
    'dspring': ramp('124e89', '0099db', '2ce8f5', '86c8f0', 'ffffff', 'ffffff'), # 댐퍼 스프링(하늘색 강조)
    'pp':    ramp('16181f', '262a34', '3c4250', '5c6474', '8a93a6', 'e2e8f2'),   # 압력판
    'cover': ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),   # 커버(검정 도장 강판)
    'dia':   ramp('124e89', '2f6db8', '0099db', '86c8f0', 'c0cbdc', 'ffffff'),   # 다이어프램(푸른 강철)
    'brg':   ramp('193c3e', '265c42', '3e8948', '63c74d', 'a8f0a0', 'ffffff'),   # 릴리스 베어링(초록 강조)
    'fork':  ramp('3a0a10', '6e1420', 'a22633', 'e43b44', 'f6757a', 'ffc0a8'),   # 포크
    'shaft': ramp('262b44', '3a4466', '68386c', 'b55088', 'f6757a', 'ffffff'),   # 입력축(보라 강조)
    'bell':  ramp('1e2230', '343a4e', '50586e', '737d96', '9ba6bc', 'd8e0ec'),   # 벨하우징(알루미늄)
    'block': ramp('10121a', '1a1e2a', '262b3a', '343a4e', '4a5268', '6a748e'),   # 엔진 블록(주철)
    'slave': ramp('3a2804', '6e4c08', 'a8780e', 'e0aa1c', 'ffd23c', 'fff4b0'),   # 슬레이브 실린더(노랑)
    'ppc':   ramp('16181f', '262a34', '3c4250', 'a8b4c8', '8a93a6', 'e2e8f2'),
    'cutm':  ramp('3e2731', '5a3a3a', '733e39', '8b5a4a', 'b86f50', 'e4a672'),
    'wall':  ramp('0a0d1e', '10152c', '161d3a', '1e2748', '28335a', '384676'),
    'mat':   ramp('080b18', '0e1326', '141b34', '1a2442', '222e54', '2e3c6a'),
})
M['_shiny'] = set(MATS['_shiny']) | {'fw', 'pp', 'dia', 'shaft', 'brg'}

# =====================================================================
# 치수(mm)
# =====================================================================
R_FW = 145.0                      # 플라이휠 반지름(지름 290)
R_LO, R_LI = 120.0, 80.0          # 마찰재 바깥/안 반지름(240/160)
T_LIN, T_CUSH = 3.5, 1.3          # 마찰재 한 장 두께, 쿠션판 → 합 8.3
T_DISC = 2 * T_LIN + T_CUSH       # 8.3
PP_T = 15.0                       # 압력판 두께
R_RIM, R_PIV, R_TIP = 104.0, 87.6, 22.0   # 다이어프램: 압력판 닿는 곳, 받침(피벗), 손가락 끝 → (104-87.6):(87.6-22) = 1:4
X_RIM0 = T_DISC + PP_T + 2.0      # 25.3 다이어프램 바깥 끝(밑면) x
X_TIP0 = 40.0                     # 손가락 끝(밑면) x
DIA_T = 2.5
TRAVEL, LIFT = 8.0, 2.0           # 베어링 8mm → 압력판 2mm
X_BELL = 110.0                    # 벨하우징 끝(변속기 쪽)
R_SHAFT = 12.0
FORK_PIV = np.array([66.0, -75.0])   # 포크 받침(볼 스터드)
FORK_TOP = 225.0                  # 받침 → 위 끝 길이(받침 → 베어링 75: 지렛대 3:1)
N_FING = 18
N_DSPR = 6

def x_dia(r, p):
    """다이어프램 밑면 x(반지름 r, 페달 p). 피벗 둘레로 기울기만 바뀜."""
    xp = X_RIM0 + (R_RIM - R_PIV) / (R_RIM - R_TIP) * (X_TIP0 - X_RIM0)
    tip = X_TIP0 - TRAVEL * p
    return xp + (tip - xp) * (R_PIV - r) / (R_PIV - R_TIP)
X_PIV = x_dia(R_PIV, 0.0)

def lift_of(p): return LIFT * p
def gap_of(p): return lift_of(p) / 2       # 디스크는 가운데 떠서 양쪽 틈이 반씩

# =====================================================================
# 도형 도우미(축 = x)
# =====================================================================
AX = Rz(-math.pi / 2)            # lathe y축 → x축
def axm(m, x0=0.0, th=0.0):
    return m.xf(chain(T(x0, 0, 0), Rx(th), AX))

def ring_x(r_in, r_out, x0, x1, n, mat, th=0.0, **kw):
    return axm(lathe([(r_in, x0), (r_out, x0), (r_out, x1), (r_in, x1), (r_in, x0)], n, mat, close=False, **kw), 0.0, th)

def prof_x(prof, n, mat, th=0.0, **kw):
    return axm(lathe(prof + [prof[0]], n, mat, close=False, **kw), 0.0, th)

def ang_pat(nteeth, th, deep=-1):
    """축 둘레 각도 무늬(링기어 톱니, 마찰재 홈). 물체와 같이 돈다."""
    def f(Pw, n=nteeth, th=th):
        a = np.arctan2(Pw[:, 2], Pw[:, 1]) + th
        return np.where(((a * n / (2 * math.pi)) % 1) < 0.5, 0, deep)
    return f

_cache = {}
def cached(key, fn):
    if key not in _cache:
        if len(_cache) > 600: _cache.clear()
        _cache[key] = fn()
    return _cache[key]

# =====================================================================
# 부품
# =====================================================================
CLIP = ((0, 0, 1), 0.0)            # z>0 잘라냄(반 단면)

def flywheel(th, clip=CLIP, dx=0.0):
    cl = dict(clip=clip, cap='fw') if clip else {}
    ms = [prof_x([(32, -28), (R_FW - 6, -28), (R_FW, -22), (R_FW, -6), (R_FW - 4, 0), (R_LI - 6, 0), (R_LI - 6, -4), (32, -4)],
                 48, 'fw', th, oid=10, **cl)]
    ms.append(ring_x(R_FW - 1, R_FW + 4, -24, -12, 66, 'ring', th, oid=11, pattern=ang_pat(132, th), **cl))
    for k in range(6):   # 크랭크 볼트
        a = th + 2 * math.pi * k / 6 + 0.3
        ms.append(cyl(5.5, 6, 6, 'steel', y0=0, oid=12).xf(chain(T(-4, 40 * math.cos(a), 40 * math.sin(a)), AX)))
    if dx: ms = [m.xf(T(dx, 0, 0)) for m in ms]
    return ms

def crank_stub():
    return [axm(cyl(30, 140, 20, 'steel', y0=0, oid=21), -170), axm(cyl(46, 16, 24, 'steel', y0=0, oid=22), -44)]

def gearbox_stub():
    """변속기 앞부분(작게, 단면): 입력축이 들어가는 곳."""
    return [ring_x(26, 70, X_BELL, X_BELL + 14, 32, 'bell', 0.0, oid=104, clip=CLIP, cap='cutm'),
            ring_x(60, 70, X_BELL + 14, 300, 32, 'bell', 0.0, oid=104, clip=CLIP, cap='cutm')]

def disc(th, clip=CLIP, x0=0.0, hot=False):
    """클러치 디스크: 마찰재 2장 + 쿠션판 + 허브 플랜지 + 댐퍼 스프링 6개 + 스플라인 허브."""
    cl = dict(clip=clip, cap='dsteel') if clip else {}
    cll = dict(clip=clip, cap='lining') if clip else {}
    lin = 'linhot' if hot else 'lining'
    ms = []
    ms.append(ring_x(R_LI, R_LO, x0, x0 + T_LIN, 48, lin, th, oid=30, pattern=ang_pat(12, th, -1), **cll))
    ms.append(ring_x(R_LI, R_LO, x0 + T_LIN + T_CUSH, x0 + T_DISC, 48, lin, th, oid=30, pattern=ang_pat(12, th, -1), **cll))
    ms.append(ring_x(70, R_LO - 2, x0 + T_LIN, x0 + T_LIN + T_CUSH, 48, 'dsteel', th, oid=31, **cl))
    # 허브 플랜지(앞·뒤 판)
    ms.append(ring_x(26, 86, x0 + 1.2, x0 + 2.7, 40, 'dsteel', th, oid=32, **cl))
    ms.append(ring_x(26, 86, x0 + 5.6, x0 + 7.1, 40, 'dsteel', th, oid=32, **cl))
    # 허브(스플라인, 변속기 쪽으로 길게)
    ms.append(prof_x([(R_SHAFT + 0.5, x0 - 6), (26, x0 - 6), (26, x0 + 12), (20, x0 + 20), (R_SHAFT + 0.5, x0 + 20)], 24, 'dsteel', th, oid=33, **cl))
    # 댐퍼 스프링: 반지름 58mm에 접선 방향, 지름 14 길이 28
    xc = x0 + T_DISC / 2
    for k in range(N_DSPR):
        a = th + 2 * math.pi * k / N_DSPR + math.pi / N_DSPR
        sp = cyl(7.0, 28, 10, 'dspring', oid=34, pattern=lambda Pw: np.where((np.floor(np.linalg.norm(Pw, axis=1) * 0.5) % 2) == 0, 0, -1), **cl)
        # cyl 축 y → 접선 방향(축 x 둘레 각도 a에서 (0,-sin a, cos a))
        Mx = chain(T(xc, 58 * math.cos(a), 58 * math.sin(a)), Rx(a))
        ms.append(sp.xf(Mx))
    # 리벳
    for k in range(12):
        a = th + 2 * math.pi * k / 12
        for xr in (x0 - 0.6, x0 + T_DISC + 0.6):
            ms.append(cyl(2.2, 1.2, 6, 'steel', oid=35).xf(chain(T(xr, 100 * math.cos(a), 100 * math.sin(a)), AX, T(0, -0.6, 0))))
    return ms

def pressure_plate(th, p, clip=CLIP, dx=0.0):
    cl = dict(clip=clip, cap='ppc') if clip else {}
    y0 = T_DISC + lift_of(p) + dx
    return [prof_x([(82, y0), (R_LO, y0), (R_LO, y0 + PP_T), (108, y0 + PP_T), (108, y0 + PP_T + 2), (100, y0 + PP_T + 2), (100, y0 + PP_T), (82, y0 + PP_T)],
                   48, 'pp', th, oid=40, **cl)]

def cover(th, clip=CLIP, dx=0.0):
    cl = dict(clip=clip, cap='cover') if clip else {}
    ms = [prof_x([(122, 0), (R_FW, 0), (R_FW, 3), (125, 3), (125, 33.5), (92, 33.5), (92, 30.6), (122, 30.6)], 48, 'cover', th, oid=50, **cl)]
    ms.append(ring_x(R_PIV - 2.2, R_PIV + 2.2, X_PIV - 3.2, X_PIV - 0.2, 40, 'steel', th, oid=51, **cl))     # 피벗 링(아래)
    ms.append(ring_x(R_PIV - 2.2, R_PIV + 2.2, X_PIV + DIA_T + 0.1, X_PIV + DIA_T + 3.1, 40, 'steel', th, oid=51, **cl))  # 위
    for k in range(6):
        a = th + 2 * math.pi * k / 6
        ms.append(cyl(6, 7, 6, 'steel', y0=0, oid=52).xf(chain(T(3, 135 * math.cos(a), 135 * math.sin(a)), AX)))
    if dx: ms = [m.xf(T(dx, 0, 0)) for m in ms]
    return ms

def diaphragm(th, p, clip=CLIP, dx=0.0):
    cl = dict(clip=clip, cap='dia') if clip else {}
    def pr(r0, r1):
        return [(r0, x_dia(r0, p) + dx), (r1, x_dia(r1, p) + dx), (r1, x_dia(r1, p) + DIA_T + dx), (r0, x_dia(r0, p) + DIA_T + dx)]
    ms = [axm(lathe(pr(60, 110) + [pr(60, 110)[0]], 54, 'dia', close=False, oid=60, **cl), 0, th)]
    pitch = 2 * math.pi / N_FING
    for k in range(N_FING):
        a0 = k * pitch + 0.16 * pitch
        prof = pr(R_TIP, 61)
        ms.append(axm(lathe(prof, 2, 'dia', a0=a0, a1=a0 + 0.68 * pitch, close=True, oid=61, **cl), 0, th))
    return ms

def bearing(p, clip=CLIP, dx=0.0):
    cl = dict(clip=clip, cap='brg') if clip else {}
    b = X_TIP0 + DIA_T - TRAVEL * p + dx
    return [prof_x([(24, b), (33, b), (33, b + 14), (45, b + 14), (45, b + 20), (27, b + 20), (27, b + 32), (24, b + 32)], 32, 'brg', 0.0, oid=70, **cl)]

def guide_tube(clip=CLIP):
    return [ring_x(R_SHAFT + 1.5, 23.8, X_TIP0 + 14, X_BELL, 24, 'steel', 0.0, oid=71, clip=clip, cap='cutm')]

def shaft(th, clip=CLIP, dx=0.0):
    cl = dict(clip=clip, cap='shaft') if clip else {}
    ms = [prof_x([(0.1, -22 + dx), (R_SHAFT - 3, -22 + dx), (R_SHAFT - 3, -6 + dx), (R_SHAFT, -6 + dx), (R_SHAFT, 300 + dx), (0.1, 300 + dx)],
                 20, 'shaft', th, oid=80, pattern=ang_pat(10, th, -1), **cl)]
    return ms

def fork_and_slave(p, z=-34.0, dx=0.0, full=False):
    """포크: 아래 볼 받침 둘레로 돈다. 위 끝을 슬레이브 실린더가 엔진 쪽(-x)으로 민다."""
    al = math.asin(min(0.99, TRAVEL * p / 75.0))
    Mf = chain(T(FORK_PIV[0] + dx, FORK_PIV[1], z), Rz(al))
    poly = [(-7, -8), (7, -8), (9, 60), (13, 75), (9, 90), (6, FORK_TOP), (-6, FORK_TOP), (-9, 90), (-13, 75), (-9, 60)]
    ms = [extrude(poly, 8, 'fork', oid=90).xf(Mf)]
    if full:
        ms.append(extrude(poly, 8, 'fork', oid=90).xf(chain(T(FORK_PIV[0] + dx, FORK_PIV[1], -z), Rz(al))))
        ms.append(box(10, 16, 2 * abs(z) + 8, 'fork', oid=90).xf(chain(T(FORK_PIV[0] + dx, FORK_PIV[1], 0), Rz(al), T(0, FORK_TOP - 10, 0))))
    else:
        ms.append(box(10, 16, abs(z) + 4, 'fork', oid=90).xf(chain(T(FORK_PIV[0] + dx, FORK_PIV[1], z / 2), Rz(al), T(0, FORK_TOP - 10, 0))))
    ms.append(sphere(9, 10, 'steel', oid=91).xf(T(FORK_PIV[0] + dx, FORK_PIV[1], z)))
    ms.append(box(10, 40, 10, 'steel', oid=91).xf(T(FORK_PIV[0] + dx, FORK_PIV[1] - 28, z)))
    top = np.array([FORK_PIV[0] + dx - FORK_TOP * math.sin(al), FORK_PIV[1] + FORK_TOP * math.cos(al) - 10])
    # 슬레이브 실린더(벨하우징 밖, 변속기 쪽에 고정) + 밀대
    ys = top[1]
    ms.append(axm(cyl(15, 60, 14, 'slave', y0=0, oid=92), 120 + dx).xf(T(0, ys, 0)))
    ms.append(axm(cyl(4, 120 + dx - top[0] - 6, 8, 'steel', y0=0, oid=93), top[0] + 6).xf(T(0, ys, 0)))
    ms.append(box(14, 24, 16, 'slave', oid=92).xf(T(150 + dx, ys + 18, 0)))
    return ms, top

def bell_gearbox(clip=CLIP):
    cl = dict(clip=clip, cap='cutm')
    ms = [prof_x([(178, -45), (196, -45), (196, -35), (190, -35), (128, X_BELL - 8), (128, X_BELL), (115, X_BELL), (115, X_BELL - 6), (183, -35), (178, -35)],
                 48, 'bell', 0.0, oid=100, **cl)]
    ms.append(ring_x(26, 115, X_BELL - 6, X_BELL, 40, 'bell', 0.0, oid=101, **cl))
    ms.append(ring_x(26, 100, X_BELL, 300, 40, 'bell', 0.0, oid=102, **cl))
    for x in (140, 190, 240):
        ms.append(ring_x(96, 106, x, x + 8, 40, 'bell', 0.0, oid=103, **cl))
    return ms

def backdrop():
    def wallp(Pw):
        gx = np.abs(((Pw[:, 0] / 160) + 0.5) % 1 - 0.5) < 0.02
        gy = np.abs(((Pw[:, 1] / 130) + 0.5) % 1 - 0.5) < 0.02
        return np.where(gx | gy, -2, 0)
    def matp(Pw):
        gx = (np.abs(((Pw[:, 0] / 70) + 0.5) % 1 - 0.5) < 0.03) | (np.abs(((Pw[:, 2] / 70) + 0.5) % 1 - 0.5) < 0.03)
        return np.where(gx, -2, -1)
    ms = [box(2400, 1800, 20, 'wall', pattern=wallp, outline=False, oid=901).xf(T(40, 500, -420))]
    ms.append(box(2400, 20, 1400, 'mat', pattern=matp, outline=False, oid=900).xf(T(40, -220, 250)))
    for i, x in enumerate((-480, -120, 240, 600)):
        ms.append(box(240, 330, 4, 'win', emit=True, pattern=lambda Pw: city(Pw / 110.0), oid=910 + i, outline=False).xf(T(x, 330, -408)))
        for ddx in (-124, 124):
            ms.append(box(10, 350, 14, 'trim', oid=930 + i).xf(T(x + ddx, 330, -404)))
        ms.append(box(262, 14, 22, 'trim', oid=950 + i).xf(T(x, 158, -400)))
    # 받침대
    for x in (-150, 210):
        ms.append(box(40, 40, 260, 'trim', oid=960).xf(T(x, -190, 0)))
    return ms

# =====================================================================
# 시간 → 상태
# =====================================================================
def eo(f, p=2.2):
    f = min(1.0, max(0.0, f)); return 1 - (1 - f) ** p

def gbeat(cx):
    """전체 박 시계(박마다 몰린 시간). 실제 속도 구간은 실제 시간."""
    sid = cx.seg['id']
    if sid == 'real': return cx.u / BEAT
    return SEG_B0[sid] + CYCLE_BEATS * cx.seg.get('slow', 1) * (cx.cyc + cx.ph)

def pedal(B, u_real=None, sid=None):
    """페달 0(뗌)~1(끝까지)."""
    if sid == 'real':
        u = u_real
        if u < 0.55: return 0.0
        if u < 0.78: return eo((u - 0.55) / 0.23, 2.0)
        if u < 1.2: return 1.0
        return 1 - eo((u - 1.2) / 0.45, 1.6)
    if B < 20: return 0.0
    if B < 24: return min(1.0, (B - 20) / 4) ** 1.0           # 박마다 1/4씩 딸깍
    if B < 28: return 1.0
    if B < 32: return 0.5 + 0.5 * math.cos(math.pi * (B - 28))    # 반전: 들어갔다 나왔다(지렛대 보여주기)
    if B < 40: return 1.0
    if B < 44: return max(0.0, 1 - (B - 40) / 4)
    return 0.0

def rpm_at(B):
    """(엔진 rpm, 디스크 rpm). 변속(시프트 업): 디스크는 끊긴 동안 1,200으로, 반클러치에서 1,500에 만남."""
    if B < 32: return 2000.0, 2000.0
    if B < 40: return 2000.0, 2000.0 - 800 * eo((B - 32) / 4, 1.6)
    if B < 42: return 2000.0, 1200.0
    if B < 44:
        k = eo((B - 42) / 2, 1.4); return 2000.0 - 500 * k, 1200.0 + 300 * k
    return 1500.0, 1500.0

_ANG = {}
def angles(B):
    """플라이휠·디스크 회전각(라디안). 2,000rpm = 한 마디(4박)에 한 바퀴. 디스크 밀림은 1/6바퀴 배수로 맞춰 끝이 이어지게."""
    key = round(B, 4)
    if key in _ANG: return _ANG[key]
    b0 = 4.0
    if B <= b0: v = (2 * math.pi * B / 4, 2 * math.pi * B / 4)
    else:
        n = max(2, int((B - b0) / 0.02))
        g = np.linspace(b0, B, n + 1)
        r = np.array([rpm_at(x) for x in g])
        ie = np.trapezoid(r[:, 0], g) / RPM0; idd = np.trapezoid(r[:, 1], g) / RPM0
        v = (2 * math.pi * (b0 + ie) / 4, 2 * math.pi * (b0 + idd) / 4)
    if len(_ANG) > 5000: _ANG.clear()
    _ANG[key] = v
    return v

# =====================================================================
# 장면 조립
# =====================================================================
def disc_xf(ex):
    """분해도에서 디스크: x 이동 + 위로 들어 올려 화면 쪽으로 돌림."""
    xc = T_DISC / 2
    return chain(T(ex.get('disc', 0.0) + xc, ex.get('disc_y', 0.0), 0), Ry(ex.get('disc_rot', 0.0)), T(-xc, 0, 0))

def assembly(p, th_e, th_d, clip=CLIP, hot=False, explode=None, with_house=True, back=True):
    """explode: 부품별 x 이동 dict(분해도)."""
    ex = explode or {}
    ms = []
    if back: ms += cached('back', backdrop)
    ms += cached(('crank',), crank_stub)
    if with_house == 'iso':
        ms += cached(('bell', clip is None), lambda: bell_gearbox(clip))
    elif with_house == 'stub':
        ms += cached(('gbs',), gearbox_stub)
    ms += flywheel(th_e, clip, ex.get('fw', 0.0))
    Md = disc_xf(ex)
    ms += [m.xf(Md) for m in disc(th_d, clip, gap_of(p), hot)]
    ms += pressure_plate(th_e, p, clip, ex.get('pp', 0.0))
    ms += cover(th_e, clip, ex.get('pp', 0.0))
    ms += diaphragm(th_e, p, clip, ex.get('dia', 0.0))
    ms += bearing(p, clip, ex.get('brg', 0.0))
    if with_house: ms += cached(('gt', clip is None), lambda: guide_tube(clip))
    ms += shaft(th_d, clip, ex.get('shaft', 0.0))
    fk, top = fork_and_slave(p, dx=ex.get('fork', 0.0), full=clip is None)
    ms += fk
    return ms, top

LIGHT_C = np.array([0.55, 0.75, 0.42]); LIGHT_C = LIGHT_C / np.linalg.norm(LIGHT_C)   # 오른쪽 위 앞에서(변속기 쪽에서 보는 화면이 밝게)
US = 0.1     # 렌더는 1단위 = 10mm(외곽선 깊이 문턱이 맞게). 모델·카메라 좌표는 mm로 쓰고 여기서만 줄임
S01 = Sc(US)
def _wrap(f): return lambda Pw: f(Pw / US)
_SC = {}
def rend(ms, cam):
    out = []
    for m in ms:
        if m is None: continue
        k = id(m)
        mm = _SC.get(k)
        if mm is None or mm[0] is not m:
            q = m.xf(S01)
            if m.pattern is not None: q.pattern = _wrap(m.pattern)
            if m.clip is not None:
                cl = m.clip if isinstance(m.clip, list) else [m.clip]
                q.clip = [(n, d * US) for (n, d) in cl]
            mm = (m, q)
            if len(_SC) > 3000: _SC.clear()
            _SC[k] = mm
        out.append(mm[1])
    return render(out, cam, M, bg=BG, light=LIGHT_C)

def Cm(eye, target, fov):
    return Cam(np.asarray(eye, float) * US, np.asarray(target, float) * US, fov=fov)

# =====================================================================
# 카메라
# =====================================================================
def oshot(target, yaw, elev, half, dist=3000.0):
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    fov = 2 * math.degrees(math.atan(half / dist))
    return (tuple(np.asarray(target, float) + d * dist), tuple(target), fov)

def lift_shot(sh, px, H=480):
    """샷을 화면에서 px칸 위로(음수 = 아래로)."""
    if not px: return sh
    e = np.asarray(sh[0], float); tg = np.asarray(sh[1], float); fv = sh[2]
    d = e - tg; dist = np.linalg.norm(d); f = -d / dist
    r = np.cross(f, (0.0, 1.0, 0.0)); r /= np.linalg.norm(r); up = np.cross(r, f)
    ortho = dist * math.tan(math.radians(fv) / 2); ppu = round((H / 2) / ortho * 2) / 2
    w = px / ppu
    return (tuple(e - up * w), tuple(tg - up * w), fv)

def drift(sh, t, ax=4.0, ay=3.0):
    e, tg, fv = sh
    o = np.array([ax * math.sin(t * 0.8), ay * math.sin(t * 0.61 + 1.0), 0.0])
    return (tuple(np.asarray(e) + o), tuple(np.asarray(tg) + o), fv)

def cam_lerp(a, b, k):
    return (tuple(lerp(a[0], b[0], k)), tuple(lerp(a[1], b[1], k)), float(lerp(a[2], b[2], k)))

SHOT = {
    'open':  lift_shot(oshot((25.0, 10.0, 0.0), 45, 30, 235.0), -40),
    'parts': lift_shot(oshot((60.0, 0.0, 0.0), 45, 14.4775, 330.0), -36),
    'side':  lift_shot(oshot((40.0, 62.0, 0.0), 0, 0, 230.0), -37),
    'sidez': lift_shot(oshot((20.0, 90.0, 0.0), 0, 0, 120.0), -37),
    'brg':   lift_shot(oshot((45.0, 50.0, 0.0), 0, 0, 150.0), -37),
    'lever': lift_shot(oshot((45.0, 72.0, 0.0), 0, 0, 115.0), -37),
    'gap':   lift_shot(oshot((8.0, 110.0, 0.0), 0, 0, 48.0), -37),
    'rel':   lift_shot(oshot((40.0, 30.0, 0.0), 45, 14.4775, 220.0), -37),
    'wide':  lift_shot(oshot((40.0, 0.0, 0.0), 45, 30, 360.0), -36),
}
def camof(sh): return Cm(sh[0], sh[1], sh[2])
MOVE_B = 2   # 장면 안 카메라 이동 = 2박(박에서 시작, 2박 뒤 박에서 멈춤, smoothstep)
def mv(cx, b0, nb=MOVE_B):
    """b0박에 출발해 nb박 뒤 멈추는 이동 진행 0~1(직선; ease()로 넣음). 박 강세로 몰리지 않는 실제 시간 cx.u 기준."""
    return min(1.0, max(0.0, (cx.u / cx.beat - b0) / nb))
def _dir(sh):
    d = np.asarray(sh[0], float) - np.asarray(sh[1], float); return d / np.linalg.norm(d), float(np.linalg.norm(d))
def _dmix(a, b, k):
    H, W = a.shape[:2]
    bay = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 + 1 / 32
    thr = np.tile(bay, (H // 4 + 1, W // 4 + 1))[:H, :W]
    out = a.copy(); m = thr < k; out[m] = b[m]; return out
def two_view(shA, shB, k, paint, post=lambda sh: sh):
    """A샷 → B샷을 천천히: 위치·확대는 smoothstep으로 미끄러지고, 각도는 정해진 칸으로만 되므로
    두 각도 그림을 도트 디더로 서서히 섞는다. paint(cam) -> img. 반환 (img, 주 카메라)."""
    e = ease(k)
    (dA, LA), (dB, LB) = _dir(shA), _dir(shB)
    tg = lerp(shA[1], shB[1], e); fv = float(lerp(shA[2], shB[2], e)); L = LA + (LB - LA) * e
    def mk(d): return camof(post((tuple(tg + d * L), tuple(tg), fv)))
    if np.allclose(dA, dB) or e <= 0 or e >= 1:
        cam = mk(dB if e >= 0.5 else dA); return paint(cam), cam
    ca, cb = mk(dA), mk(dB)
    return _dmix(paint(ca), paint(cb), e), (cb if e >= 0.5 else ca)
def P2(cam, p):
    s, _ = cam.proj(np.asarray(p, float) * US); return float(s[0]), float(s[1])

# =====================================================================
# 2D 도구
# =====================================================================
_FT = {}; _GM = {}
def _glyphs(s, size, bold=True):
    key = (s, size, bold)
    if key in _GM: return _GM[key]
    f = _FT.get(size)
    if f is None:
        fn = 'Galmuri11-Bold.ttf' if size % 11 == 0 else 'Galmuri9.ttf'
        f = _FT[size] = ImageFont.truetype(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts', fn), size)
    im = Image.new('L', (len(s) * size + 8, size + 8), 0); d = ImageDraw.Draw(im); d.fontmode = '1'; d.text((1, 0), s, font=f, fill=255)
    a = np.asarray(im) > 110
    ys, xs = np.nonzero(a)
    if len(xs): ys = ys - ys.min(); xs = xs - xs.min()
    _GM[key] = (ys, xs); return ys, xs

def ptext(img, s, x, y, col, size=11, box=True, center=False, border=None):
    ys, xs = _glyphs(s, size)
    if len(xs) == 0: return 0
    w = xs.max() + 1; h = ys.max() + 1
    x = int(round(x - (w / 2 if center else 0))); y = int(round(y))
    H, W = img.shape[:2]
    x = int(min(max(x, 6), W - w - 6)); y = int(min(max(y, 5), H - h - 5))
    col = np.asarray(col, float)
    if box:
        bc = col * 0.7 if border is None else np.asarray(border, float)
        img[y - 4:y + h + 4, x - 5:x + w + 5] = INK
        img[y - 3:y + h + 3, x - 4:x + w + 4] = bc
        img[y - 2:y + h + 2, x - 3:x + w + 3] = hx('0e1222')
    else:
        for (oy, ox) in ((1, 0), (0, 1), (1, 1), (-1, 0), (0, -1)):
            Y = ys + y + oy; X = xs + x + ox; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W); img[Y[ok], X[ok]] = INK
    Y = ys + y; X = xs + x; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W)
    img[Y[ok], X[ok]] = col
    return w

def callout(img, s, tx, ty, px, py, col, size=11):
    n = int(max(abs(px - tx), abs(py - ty))) + 1
    for o in ((1, 0), (0, 1), (0, 0)):
        c_ = INK if o != (0, 0) else np.asarray(col, float)
        for i in range(n + 1):
            k = i / max(n, 1); x = int(round(tx + (px - tx) * k)) + o[0]; y = int(round(ty + (py - ty) * k)) + o[1]
            if 0 <= x < img.shape[1] and 0 <= y < img.shape[0]: img[y, x] = c_
    if 2 <= px < img.shape[1] - 2 and 2 <= py < img.shape[0] - 2:
        img[int(py) - 2:int(py) + 3, int(px) - 2:int(px) + 3] = INK
        img[int(py) - 1:int(py) + 2, int(px) - 1:int(px) + 2] = col
    ptext(img, s, tx, ty - 7, col, size, box=True, center=True)

def star(img, x, y, r, col=None, ink=True):
    col = hx('fee761') if col is None else col
    H, W = img.shape[:2]; x = int(round(x)); y = int(round(y)); r = int(round(r))
    def P(xx, yy, c_):
        if 0 <= xx < W and 0 <= yy < H: img[yy, xx] = c_
    for c_, g in (((INK, 1), (col, 0)) if ink else ((col, 0),)):
        for k in range(-r - g, r + g + 1):
            for t in range(-g, g + 1):
                P(x + k, y + t, c_); P(x + t, y + k, c_)
        rd = max(1, r // 2)
        for k in range(-rd - g, rd + g + 1):
            P(x + k, y + k, c_); P(x + k, y - k, c_)
    P(x, y, WHT)

def burst(img, x, y, k, col=None, n=8, r0=3, r1=11):
    col = hx('fee761') if col is None else col
    r = r0 + (r1 - r0) * k
    for a in np.linspace(0, 2 * math.pi, n, endpoint=False):
        line2(img, x + 0.45 * r * math.cos(a), y + 0.45 * r * math.sin(a), x + r * math.cos(a), y + r * math.sin(a), col)

def thick_arrow(img, x0, y0, x1, y1, col, head=5):
    for o in ((1, 1), (1, 0), (0, 1)):
        arrow2(img, x0 + o[0], y0 + o[1], x1 + o[0], y1 + o[1], INK, head, 1)
    arrow2(img, x0, y0, x1, y1, col, head, 1)
    if abs(y1 - y0) >= abs(x1 - x0): arrow2(img, x0 - 1, y0, x1 - 1, y1, col, head, 1)
    else: arrow2(img, x0, y0 - 1, x1, y1 - 1, col, head, 1)

def bg_dots(fr, t):
    H, W = fr.col.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]; o = int(t * 15)
    m = (fr.oid == 0) & (((xx + o) % 14) == 0) & (((yy + o // 2) % 14) == 0)
    fr.col[m] = hx('1c2442')

def accent(cx): return math.exp(-cx.beat_since / 0.09)

def gauge_panel(img, e, d, y=384):
    img[y - 44:y + 20, 14:256] = INK; img[y - 43:y + 19, 15:255] = hx('3a4466'); img[y - 42:y + 18, 16:254] = hx('101528')
    gauge(img, 60, y, 24, e, '엔진', hx('feae34')); gauge(img, 210, y, 24, d, '디스크', hx('f6757a'))
    ptext(img, 'rpm', 135, y - 8, hx('8b9bb4'), 11, box=False, center=True)

def gauge(img, x, y, r, rpm, label, col, mx=2500):
    """반원 rpm 바늘 계기판(도트)."""
    H, W = img.shape[:2]
    img[y - r - 6:y + 16, x - r - 6:x + r + 7] = INK
    img[y - r - 5:y + 15, x - r - 5:x + r + 6] = hx('181425')
    for k in range(11):
        a = math.pi + math.pi * k / 10
        c_ = hx('8b9bb4') if k < 8 else hx('e43b44')
        line2(img, x + (r - 4) * math.cos(a), y + (r - 4) * math.sin(a), x + r * math.cos(a), y + r * math.sin(a), c_)
    a = math.pi + math.pi * min(1.0, rpm / mx)
    for o in ((1, 0), (0, 1)):
        line2(img, x + o[0], y + o[1], x + (r - 6) * math.cos(a) + o[0], y + (r - 6) * math.sin(a) + o[1], INK)
    line2(img, x, y, x + (r - 6) * math.cos(a), y + (r - 6) * math.sin(a), col)
    line2(img, x, y - 1, x + (r - 6) * math.cos(a), y - 1 + (r - 6) * math.sin(a), col)
    img[y - 2:y + 3, x - 2:x + 3] = WHT
    ptext(img, label, x, y - r - 2 - 13, col, 11, box=False, center=True)
    ptext(img, f'{int(round(rpm / 10) * 10):,}', x, y + 3, WHT, 9, box=False, center=True)

def pedal_inset(img, x0, y0, p, t, hot=False):
    """페달 + 마스터 실린더(옆 모습, 도트). 실제로는 차 안에 있어 화면 왼쪽 위 창으로."""
    w, h = 78, 74
    img[y0 - 2:y0 + h + 2, x0 - 2:x0 + w + 2] = INK
    img[y0 - 1:y0 + h + 1, x0 - 1:x0 + w + 1] = hx('ffd23c') if hot else hx('5a6988')
    img[y0:y0 + h, x0:x0 + w] = hx('101528')
    for yy in range(y0 + 3, y0 + h, 8): img[yy, x0:x0 + w] = hx('161d3a')
    px, py = x0 + 52, y0 + 12                     # 페달 축
    ang = math.radians(8 + 34 * p)                # 밟으면 앞(왼쪽)으로
    L = 52
    ex, ey = px - L * math.sin(ang), py + L * math.cos(ang)
    for o in (-1, 0, 1):
        line2(img, px + o, py, ex + o, ey, hx('3a4466') if o else hx('8b9bb4'))
    # 패드
    pdx, pdy = int(ex), int(ey)
    img[pdy - 3:pdy + 4, pdx - 9:pdx + 6] = INK; img[pdy - 2:pdy + 3, pdx - 8:pdx + 5] = hx('262b44'); img[pdy - 2, pdx - 8:pdx + 5] = hx('5a6988')
    img[py - 3:py + 4, px - 3:px + 4] = INK; img[py - 2:py + 3, px - 2:px + 3] = hx('c0cbdc')
    # 마스터 실린더(왼쪽 위로 누르는 밀대)
    mx_, my_ = x0 + 10, y0 + 22
    img[my_ - 5:my_ + 6, mx_ - 2:mx_ + 20] = INK; img[my_ - 4:my_ + 5, mx_ - 1:mx_ + 19] = hx('e0aa1c'); img[my_ - 4, mx_:mx_ + 18] = hx('fff4b0')
    rx, ry = px - 22 * math.sin(ang), py + 22 * math.cos(ang)
    line2(img, mx_ + 19, my_, rx, ry, hx('c0cbdc')); line2(img, mx_ + 19, my_ + 1, rx, ry + 1, hx('5a6988'))
    # 페달을 밟는 신발(위에서 내려옴)
    sx_, sy_ = pdx + 2, pdy - 5
    img[sy_ - 7:sy_ + 1, sx_ - 4:sx_ + 12] = INK; img[sy_ - 6:sy_, sx_ - 3:sx_ + 11] = hx('5a3a3a'); img[sy_ - 6, sx_ - 3:sx_ + 11] = hx('8b5a4a')
    ptext(img, '페달', x0 + 6, y0 + h - 14, hx('ffffff'), 9, box=False)
    return (mx_ - 2, my_)

def hyd_line(img, pts, t, active, col=None):
    """유압관(점선 길) + 기름 흐름 >."""
    col = hx('feae34') if col is None else col
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        line2(img, x0 + 1, y0 + 1, x1 + 1, y1 + 1, INK); line2(img, x0, y0, x1, y1, hx('733e39'))
        if active: chevrons(img, x0, y0, x1, y1, t, col, gap=8, size=3)

# =====================================================================
# 구간 그림
# =====================================================================
def tag_at(cx, y): cx.tag_xy = (8, int(max(165, min(385, y))))

def dia_points(cam, p, th=0.0):
    """단면(z=0, 위쪽 y>0)에서 다이어프램 손가락 끝·피벗·바깥 끝, 베어링 면 화면 좌표."""
    tip = P2(cam, (x_dia(R_TIP, p) + DIA_T, R_TIP + 2, 0)); piv = P2(cam, (X_PIV + 1, R_PIV, 0)); rim = P2(cam, (x_dia(R_RIM, p), R_RIM, 0))
    return tip, piv, rim

def draw_real(cx):
    u, t = cx.u, cx.t
    p = pedal(0, u, 'real')
    sh = SHOT['open']
    k = 0.0 if u < BEAT else (u - BEAT) / (cx.seg_len - BEAT)
    cam = Cm(*drift(sh, t * 0.3, 2.0, 1.5)[:2], fov=sh[2] * (1 - 0.05 * eo(k)))
    acc = None
    w = 2 * math.pi * RPM0 / 60
    for j in range(4):   # 1초에 33바퀴: 한 프레임에 1바퀴 넘게 돈다 → 4장 겹쳐 흐림
        th = w * (t + j / 120.0)
        ms, top = assembly(p, th, th, with_house='iso')
        fr = rend(ms, cam)
        acc = fr.col.copy() if acc is None else acc + fr.col
    img = acc / 4
    a = accent(cx)
    S = {k_: P2(cam, v) for k_, v in {'fw': (-12, R_FW, 0), 'brg': (X_TIP0 + 10 - TRAVEL * p, 40, 0), 'disc': (4, R_LO - 6, 0)}.items()}
    # 박마다 별: 0 플라이휠, 1~2 베어링(밟음), 3 디스크(다시 붙음)
    bi = int(round((u - cx.beat_since) / cx.beat))
    key = ['fw', 'brg', 'brg', 'disc'][min(3, bi)]
    if a > 0.15: star(img, *S[key], 2 + 6 * a)
    pedal_inset(img, 8, 170, p, t, hot=p > 0.05)
    tag_at(cx, 380)
    return img

def explode_offsets(db):
    """첫 마디: 박마다 부품 하나씩 튀어나옴(플라이휠 → 디스크 → 압력판 → 다이어프램).
    둘째 마디: 디스크가 위로 들려 화면 쪽으로 돌아섬(마찰재·댐퍼 스프링·허브·입력축), 끝에 다시 모임."""
    order = [('fw', -150), ('disc', -60), ('pp', 40), ('dia', 115)]
    ex = {}
    for i, (k, d) in enumerate(order):
        f = eo(db - i, 2.6) if db < 7 else 1 - eo(db - 7, 2.0)
        ex[k] = d * f
    ex['brg'] = ex['fork'] = ex['dia'] * 1.5
    up = eo(db - 4, 2.4) if db < 7 else 1 - eo(db - 7, 2.0)
    up = max(0.0, up) if db >= 4 else 0.0
    ex['disc_y'] = 235 * up; ex['disc_rot'] = -math.pi / 4 * up
    ex['up'] = up
    return ex

def draw_parts(cx):
    t = cx.t; B = gbeat(cx); db = B - SEG_B0['parts']
    th_e, th_d = angles(B)
    ex = explode_offsets(db)
    i = min(7, int(db)); f = db - int(db)
    # 따라가는 카메라: 첫 마디는 튀어나온 부품 쪽으로 옆걸음, 둘째 마디는 들린 디스크를 따라 위로
    # (박마다 1박씩 휙 따라가던 것을) 1박→4박 한 번에 천천히 옆걸음, 4박→6박 천천히 위로. 끝에서 되돌아가지 않음(장면 사이는 공통 넘어가기)
    cu = ease(mv(cx, 4))
    tx = -60 + (110 - -60) * ease(mv(cx, 1, 3)) + (0 - 110) * cu
    ty = 150 * cu
    base = SHOT['parts']
    off = np.array([tx - 60, ty, 0])
    sh = (tuple(np.asarray(base[0]) + off), tuple(np.asarray(base[1]) + off), base[2])
    cam = Cm(*drift(sh, t, 3, 2)[:2], fov=sh[2])
    ms, top = assembly(0.0, th_e, th_d, clip=None, explode=ex, with_house=False)
    fr = rend(ms, cam); bg_dots(fr, t)
    img = fr.col
    a = accent(cx)
    Md = disc_xf(ex)
    def dp(q): return P2(cam, (Md @ np.array([q[0], q[1], q[2], 1.0]))[:3])
    a6 = th_d + 2 * math.pi * 0 / N_DSPR + math.pi / N_DSPR
    pts = [P2(cam, (-12 + ex['fw'], R_FW * 0.7, R_FW * 0.7)), dp((T_DISC, 70, 70)), P2(cam, (34 + ex['pp'], 110 * 0.7, 110 * 0.7)),
           P2(cam, (40 + ex['dia'], 30, 30)), dp((T_DISC, 100 * math.cos(1.0), 100 * math.sin(1.0))),
           dp((T_DISC / 2, 58 * math.cos(a6), 58 * math.sin(a6))), dp((T_DISC + 12, 20, 0)), P2(cam, (150, R_SHAFT, 0))]
    x, y = pts[i]
    if a > 0.12: star(img, x, y, 3 + 7 * a); burst(img, x, y, 1 - a, n=8, r0=6, r1=16)
    if ex['up'] > 0.6:
        # 지름 240mm 자(돌아선 디스크 옆)
        xa, ya = dp((T_DISC, R_LO, 0)); xb, yb = dp((T_DISC, -R_LO, 0))
        rim = [dp((T_DISC, R_LO * math.cos(q), R_LO * math.sin(q)))[0] for q in np.linspace(0, 2 * math.pi, 24)]
        xa = xb = min(rim) - 8
        for o in (1, 0):
            c_ = INK if o else hx('fee761')
            line2(img, xa + o, ya, xb + o, yb, c_); line2(img, xa - 4, ya + o, xa + 4, ya + o, c_); line2(img, xb - 4, yb + o, xb + 4, yb + o, c_)
        ptext(img, '240mm', xa, (ya + yb) / 2 - 6, hx('fee761'), 11, box=True, center=True)
    tag_at(cx, 168 if ex['up'] < 0.5 else 386)
    return img

def section_frame(cx, cam, p, B, hot=False, back=False):
    th_e, th_d = angles(B)
    ms, top = assembly(p, th_e, th_d, hot=hot, back=back)
    fr = rend(ms, cam); bg_dots(fr, cx.t)
    return fr, top, th_e, th_d

def clamp_arrows(img, cam, p, a, k=1.0):
    """다이어프램 바깥 끝이 압력판을 미는 화살표(위·아래)."""
    for s in (1, -1):
        x0, y0 = P2(cam, (x_dia(R_RIM, p) + 14, s * (R_RIM + 6), 0)); x1, y1 = P2(cam, (x_dia(R_RIM, p) + 1, s * (R_RIM + 6), 0))
        if s < 0: continue
        thick_arrow(img, x0 + 10 * (1 - k), y0 - 10, x1, y1 - 10, hx('fee761') if a < 0.3 else WHT, 5)

def inset(ms, target, half, W=120, H=120):
    sh = oshot(target, 0, 0, half)
    cam2 = Cam(np.asarray(sh[0]) * US, np.asarray(sh[1]) * US, fov=sh[2], W=W, H=H)
    return rend(ms, cam2), cam2

def draw_engaged(cx):
    t = cx.t; B = gbeat(cx); db = B - SEG_B0['engaged']
    a = accent(cx)
    # 넓은 옆 단면(고정, 아주 느린 흔들림). 둘째 마디는 마찰면 확대경
    sh = SHOT['side']
    cam = Cm(*drift(sh, t, 2, 2)[:2], fov=sh[2])
    th_e, th_d = angles(B)
    ms, top = assembly(0.0, th_e, th_d, back=False)
    fr = rend(ms, cam); bg_dots(fr, t)
    img = fr.col
    xray(img, cam, 0.0)
    clamp_arrows(img, cam, 0.0, a)
    for xs_ in (0.0, T_DISC):
        x, y = P2(cam, (xs_, 100, 0))
        if a > 0.15: star(img, x, y, 2 + 5 * a)
    if db < 4:
        for txt, pt, lp, col in (('플라이휠', (-14, 40, 0), (40, 262), hx('c0cbdc')), ('디스크', (4, 112, 0), (56, 196), hx('f77622')),
                                 ('압력판', (T_DISC + 8, 92, 0), (178, 222), hx('ffffff')), ('다이어프램', (x_dia(70, 0.0), 70, 0), (204, 268), hx('86c8f0'))):
            x, y = P2(cam, pt); callout(img, txt, lp[0], lp[1], x, y, col, 11)
    else:
        # 확대경: 마찰면 두 곳이 꽉 물림 + 힘 숫자
        fr2, cam2 = inset(ms, (5.0, 101.0, 0.0), 15.0)
        ins = fr2.col
        sx, sy = P2(cam, (5.0, 101.0, 0.0))
        mx, my, mr = 205, 318, 50
        big = np.zeros((480, 270, 3)); big[:] = BG
        big[240 - 60:240 + 60, 135 - 60:135 + 60] = ins
        magnifier(img, big, mx, my, mr, src_xy=(sx, sy))
        kk = min(1.0, (db - 4 + 0.001) / 3)
        if a > 0.15:
            for q in (0.0, T_DISC):
                qx, qy = cam2.proj(np.array([q, 101.0, 0.0]) * US)[0]
                star(img, mx + qx - 60, my + qy - 60, 2 + 5 * a)
        ptext(img, f'{int(660 * kk):,}kg', mx, my + mr + 8, hx('fee761'), 11, box=True, center=True)
    x, y = P2(cam, (230, R_SHAFT + 8, 0))
    chevrons(img, x - 40, y - 8, x + 20, y - 8, t, hx('b55088'), gap=9, size=3)
    tag_at(cx, 388)
    return img

def xray(img, cam, p, which=('dia', 'pp', 'disc'), y_sign=1):
    """설명 중인 부품 단면을 굵은 선으로 덧그림(실제 두께는 그대로, 눈에 띄게만)."""
    def poly(pts, col, w=1):
        S = [P2(cam, (x, y_sign * y, 0)) for (x, y) in pts]
        for i in range(len(S) - 1):
            for o in range(-w, w + 1):
                line2(img, S[i][0] + o + 1, S[i][1] + 1, S[i + 1][0] + o + 1, S[i + 1][1] + 1, INK)
        for i in range(len(S) - 1):
            for o in range(-w + 1, w):
                line2(img, S[i][0] + o, S[i][1], S[i + 1][0] + o, S[i + 1][1], col)
    g = gap_of(p); L = lift_of(p)
    if 'disc' in which:
        poly([(g, R_LI), (g, R_LO), (g + T_DISC, R_LO), (g + T_DISC, R_LI), (g, R_LI)], hx('f77622'), 1)
    if 'pp' in which:
        x0 = T_DISC + L
        poly([(x0, 82), (x0, R_LO), (x0 + PP_T, R_LO), (x0 + PP_T, 82), (x0, 82)], hx('ffffff'), 1)
    if 'dia' in which:
        poly([(x_dia(110, p) + DIA_T / 2, 110), (x_dia(R_TIP, p) + DIA_T / 2, R_TIP)], hx('2ce8f5'), 2)

def lever_overlay(img, cam, p, a, t):
    tip, piv, rim = dia_points(cam, p)
    # 받침 삼각형
    x, y = piv
    for k in range(6):
        line2(img, x - k, y - 6 + k, x + k, y - 6 + k, hx('fee761'))
    # 손가락 끝: ← 8mm, 바깥 끝: → 2mm
    thick_arrow(img, tip[0] + 16, tip[1] + 14, tip[0] - 4, tip[1] + 14, hx('63c74d'), 5)
    ptext(img, '8mm', tip[0] + 8, tip[1] + 22, hx('a8f0a0'), 11, box=True, center=True)
    thick_arrow(img, rim[0] - 2, rim[1] - 14, rim[0] + 12, rim[1] - 14, hx('fee761'), 5)
    ptext(img, '2mm', rim[0] + 8, rim[1] - 34, hx('fee761'), 11, box=True, center=True)
    ptext(img, '받침', x - 4, y + 4, WHT, 9, box=False, center=True)

def draw_press(cx):
    t = cx.t; B = gbeat(cx); db = B - SEG_B0['press']
    p = pedal(B)
    a = accent(cx)
    # 마디마다 한 단계씩 확대: 전체 → 베어링·손가락 → 다이어프램 지렛대(마디 첫 박에서 2박 동안 천천히 들어감)
    if db < 4: sh = SHOT['side']
    elif db < 8: sh = cam_lerp(SHOT['side'], SHOT['brg'], ease(mv(cx, 4)))
    else: sh = cam_lerp(SHOT['brg'], SHOT['lever'], ease(mv(cx, 8)))
    cam = Cm(*drift(sh, t, 1.0, 1.0)[:2], fov=sh[2])
    fr, top, th_e, th_d = section_frame(cx, cam, p, B)
    img = fr.col
    xray(img, cam, p, ('dia', 'pp') if db >= 4 else ('dia',))
    bi = int(db)
    if db < 4:
        # 유압: 페달 창 → 슬레이브 실린더
        m = pedal_inset(img, 8, 168, p, t, hot=True)
        sx, sy = P2(cam, (180, top[1], 0))
        hyd_line(img, [(m[0] + 80, m[1] - 10), (sx, m[1] - 10), (sx, sy)], t, a > 0.05 or True)
        x, y = P2(cam, (top[0], top[1], 0))
        if a > 0.12: star(img, x, y, 2 + 6 * a, hx('feae34'))
        x2, y2 = P2(cam, (X_TIP0 + 10 - TRAVEL * p, 36, 0))
        if a > 0.12: star(img, x2, y2, 2 + 5 * a, hx('63c74d'))
        x, y = P2(cam, (150, top[1] + 18, 0)); callout(img, '슬레이브 실린더', x - 20, y - 36, x, y, hx('ffd23c'), 11)
        x, y = P2(cam, (FORK_PIV[0] - 4, 20, 0)); callout(img, '포크', x - 44, y + 34, x, y, hx('f6757a'), 11)
    elif db < 8:
        tip, piv, rim = dia_points(cam, p)
        bx, by = P2(cam, (X_TIP0 + 20 - TRAVEL * p, 34, 0))
        thick_arrow(img, bx + 16, by, bx - 4, by, hx('63c74d'), 5)
        if a > 0.12: star(img, tip[0], tip[1], 2 + 6 * a, hx('a8f0a0'))
        callout(img, '릴리스 베어링', bx + 30, by + 34, bx, by + 4, hx('a8f0a0'), 11)
        callout(img, '손가락 18개', tip[0] - 30, tip[1] - 40, tip[0], tip[1] - 3, hx('86c8f0'), 11)
    else:
        lever_overlay(img, cam, p, a, t)
        tip, piv, rim = dia_points(cam, p)
        if a > 0.12: star(img, rim[0] + 4, rim[1], 2 + 6 * a)
        # 압력판·디스크 틈 표시
        g = gap_of(p)
        x0, y0 = P2(cam, (T_DISC + 2 * g, 118, 0))
        if g > 0.3:
            xg, yg = P2(cam, (T_DISC + g, 70, 0)); ptext(img, '틈!', xg + 18, yg, hx('ff5a5a'), 11, box=True, center=True)
    tag_at(cx, 388 if (db < 4 or db >= 8) else 172)
    return img

def draw_gap(cx):
    t = cx.t; B = gbeat(cx); db = B - SEG_B0['gap']
    p = pedal(B); a = accent(cx)
    sh = SHOT['gap']
    # 박마다 1칸씩 왼쪽→오른쪽으로 천천히 훑음
    sh = (tuple(np.asarray(sh[0]) + [db * 0.9 - 3, 0, 0]), tuple(np.asarray(sh[1]) + [db * 0.9 - 3, 0, 0]), sh[2])
    cam = camof(sh)
    fr, top, th_e, th_d = section_frame(cx, cam, p, B)
    img = fr.col
    g = gap_of(p)
    xray(img, cam, p, ('disc', 'pp'))
    # 틈(빨간 칸): 마찰면 ↔ 디스크, 디스크 ↔ 압력판
    for (xa_, xb_) in ((0.0, g), (g + T_DISC, 2 * g + T_DISC)):
        if g < 0.05: continue
        xa, ya = P2(cam, (xa_, 118, 0)); xb, yb = P2(cam, (xb_, 84, 0))
        x0, x1 = int(round(xa)), max(int(round(xa)) + 1, int(round(xb)))
        on = (int(t * 8) % 2 == 0) or a > 0.2
        img[int(ya):int(yb), x0:x1] = hx('ff0044') if on else hx('a22633')
        if a > 0.12: star(img, (xa + xb) / 2, (ya + yb) / 2, 2 + 6 * a, hx('ff5a5a'))
    xa, ya = P2(cam, (0.0, 86, 0)); xb, _ = P2(cam, (2 * g + T_DISC, 86, 0))
    ptext(img, f'틈 합 {2 * g:.1f}mm', (xa + xb) / 2, ya + 6, hx('ff5a5a'), 11, box=True, center=True)
    for txt, pt, col, dy in (('플라이휠', (-12, 124, 0), hx('c0cbdc'), 0), ('디스크', (g + T_DISC / 2, 124, 0), hx('f77622'), -14), ('압력판', (2 * g + T_DISC + PP_T / 2, 124, 0), hx('ffffff'), 0)):
        x, y = P2(cam, pt); ptext(img, txt, x, y + dy, col, 11, box=True, center=True)
    e, d = rpm_at(B)
    gauge_panel(img, e, d)
    tag_at(cx, 172)
    return img

def draw_release(cx):
    t = cx.t; B = gbeat(cx); db = B - SEG_B0['release']
    p = pedal(B); a = accent(cx)
    e, d = rpm_at(B)
    slipping = (e - d) > 5 and p < 0.55
    sh = SHOT['rel']
    sh = cam_lerp(sh, lift_shot(oshot((30.0, 50.0, 0.0), 45, 14.4775, 160.0), -37), ease(cx.u / cx.beat / 8))
    cam = Cm(*drift(sh, t, 2, 2)[:2], fov=sh[2])
    fr, top, th_e, th_d = section_frame(cx, cam, p, B, hot=slipping)
    img = fr.col
    # 미끄러지는 동안 마찰면 불꽃
    if slipping:
        for k in range(10):
            hh = hash01(k + int(t * 30) * 7, 3)
            x, y = P2(cam, (T_DISC * hh, 120 + 6 * hash01(k, 5), -8 * hash01(k, 9)))
            img[int(y):int(y) + 2, int(x) + int(10 * hash01(k + int(t * 30), 1)):int(x) + int(10 * hash01(k + int(t * 30), 1)) + 2] = hx('fee761')
    if a > 0.12:
        x, y = P2(cam, (T_DISC / 2, R_LO, 0))
        star(img, x, y, 2 + 6 * a, hx('fee761') if not slipping else hx('f77622'))
    if db >= 4 and db < 4.6:
        x, y = P2(cam, (T_DISC / 2, R_LO, 0)); burst(img, x, y, (db - 4) / 0.6, n=12, r0=8, r1=26)
    gauge_panel(img, e, d)
    if abs(e - d) < 5: ptext(img, '같다!', 135, 366, hx('63c74d'), 11, box=True, center=True)
    pedal_inset(img, 8, 168, p, t, hot=p > 0.02)
    tag_at(cx, 290)
    return img

def draw_loop(cx):
    t = cx.t; B = gbeat(cx); db = B - SEG_B0['loop']
    a = accent(cx)
    # 넓게 빠졌다가(첫 마디) 마지막 마디는 첫 장면 구도로 돌아옴
    th_e, th_d = angles(B)
    ms, top = assembly(0.0, th_e, th_d, with_house='iso')
    def paint(cm):
        fr = rend(ms, cm); bg_dots(fr, t); return fr.col
    dr = lambda sh: drift(sh, t * 0.3, 2.0, 1.5)
    # 2박 동안 천천히 넓게 빠지고(각도가 달라 디더로 섞음), 둘째 마디 첫 박부터 2박 동안 첫 장면 구도로 돌아옴
    if db < 4: img, cam = two_view(SHOT['rel'], SHOT['wide'], mv(cx, 0), paint, dr)
    else: img, cam = two_view(SHOT['wide'], SHOT['open'], mv(cx, 4), paint, dr)
    if a > 0.12 and db < 4:
        x, y = P2(cam, (4, R_LO, 0)); star(img, x, y, 2 + 5 * a)
    elif a > 0.12:
        x, y = P2(cam, (-12, R_FW, 0)); star(img, x, y, 2 + 4 * a)
    pedal_inset(img, 8, 170, 0.0, t)
    tag_at(cx, 380)
    return img

DRAW = {'real': draw_real, 'parts': draw_parts, 'engaged': draw_engaged, 'press': draw_press, 'gap': draw_gap,
        'release': draw_release, 'loop': draw_loop}

def draw3(cx):
    return DRAW[cx.seg['id']](cx)
