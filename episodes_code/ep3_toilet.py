"""변기 편(2세대, 3D 도트). 사이펀식 양변기(투피스) 세로 절개도. 단위 1 = 1cm, 실제 비율(근사):
  변기 높이(테두리) 40cm, 벽에서 앞끝 71cm, 배수구 중심은 벽에서 30.5cm(12인치 rough-in)
  물탱크 안쪽 13 x 39.6cm, 물이 11.7cm 내려가면 6L (514.8cm2 x 11.66cm = 6,000cm3)
  플러시 밸브 구멍 지름 7.6cm(3인치, HowStuffWorks: 2~3인치), S자 배수로 안지름 5.4cm(약 2-1/8인치)
  물막이 = 고개(weir) 바닥 높이 - 입구 천장 높이 ≈ 7cm (배관 규정 5.1~10.2cm, IPC 1002.4)
비트: beats/s-toilet 72bpm 11마디(박 0.833초). CYCLE_BEATS=4(한 사이클 = 한 마디), 모든 구간 1마디."""
import numpy as np, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import *
from PIL import Image, ImageDraw, ImageFont

ENGINE3 = True
SCENE_Y = 120
REAL_PERIOD = 4.0      # 누름 → 꾸르륵까지 실제 약 4초(위키: 사이펀 4~7초). 느린 화면 16박(1박 = 실제 0.25초) = 13.3초 → 1/3.3
CYCLE_BEATS = 4
NEXT_TEXT = '다음 원리: 숨은 어떻게 들어올까?'
BPM = 72               # 노래 beats/s-toilet
BEAT = 60 / BPM
SLOW = f'1/{BEAT / 0.25:.1f} 속도'          # 느린 화면 1박 = 실제 0.25초
REFILL_S = 50           # 다시 채우기 약 50초를 4박으로
FAST = f'{REFILL_S / (4 * BEAT):.0f}배 빠르게'

TC = {'tank': (40, 110, 200), 'flap': (200, 50, 60), 'float': (200, 150, 30), 'trap': (60, 140, 90),
      'press': (200, 90, 40), 'rush': (30, 120, 200), 'siph': (20, 150, 190), 'air': (110, 100, 140),
      'fill': (40, 150, 120), 'seal': (60, 140, 90)}
SEGMENTS = [
    dict(id='real', bars=1, label='실제 속도', sub='양변기 절개도 · 사이펀식',
         caps=[(0, '변기 물 6L', '3초 만에 쑥!', 'A 6 L tank empties in ~3 s')]),
    dict(id='parts', bars=1, label='구조', sub='옆에서 자른 단면 · 실제 비율',
         caps=[(0, '핵심은 두 개', '물탱크 + S자 길', 'Tank + S-shaped trapway')],
         tags=[(0, 1, '물탱크|TANK', TC['tank']), (1, 2, '고무마개|FLAPPER', TC['flap']),
               (2, 3, '부레|FLOAT', TC['float']), (3, 4, 'S자 배수로|TRAPWAY', TC['trap'])]),
    dict(id='press', bars=1, label=SLOW, sub='누름 → 물이 쏟아짐',
         caps=[(0, '손잡이를 누르면', '고무마개가 번쩍', 'The handle lifts the flapper'),
               (2, '물이 테두리 구멍과', '분사구로 콸콸', 'Rim holes + siphon jet')],
         tags=[(0, 2, '1 누름|PRESS', TC['press']), (2, 4, '2 쏟아짐|RUSH', TC['rush'])]),
    dict(id='fill', bars=1, label=SLOW, sub='S자 배수로 확대',
         caps=[(0, '그릇 물이 차올라', '고개를 넘친다', 'Water spills over the weir'),
               (2, 'S자 길이 물로', '꽉 차는 순간!', 'The trapway fills up')],
         tags=[(0, 2, '3 넘침|SPILL', TC['rush']), (2, 4, '4 꽉 참|PRIMED', TC['trap'])]),
    dict(id='siphon', bars=1, label=SLOW, sub='사이펀 작동',
         caps=[(0, '떨어지는 물기둥이', '그릇 물을 당긴다', 'The falling column pulls'),
               (2, '반전! 물이 밀지 않는다', '사이펀이 비운다', 'Twist: the siphon empties it')],
         tags=[(0, 4, '5 사이펀|SIPHON', TC['siph'])]),
    dict(id='gurgle', bars=1, label=SLOW, sub='물이 줄면 공기가',
         caps=[(0, '물이 줄어 공기가', '입구로 쑥', 'Air reaches the inlet'),
               (2, '꾸르륵! 하고', '사이펀이 끊김', 'Gurgle: the siphon breaks')],
         tags=[(0, 2, '6 꾸르륵|GURGLE', TC['air']), (2, 4, '7 끊김|BREAK', TC['air'])]),
    dict(id='refill', bars=1, label=FAST, sub='부레식 급수 밸브 · 약 50초',
         caps=[(0, '부레가 내려가면', '물이 다시 찬다', 'Float down: the valve opens'),
               (2, '부레가 뜨면', '딱! 잠긴다', 'Float up: the valve shuts')],
         tags=[(0, 3, '8 채움|REFILL', TC['fill']), (3, 4, '9 잠김|SHUT', TC['float'])]),
    dict(id='seal', bars=1, label='물막이', sub='남은 물 = 냄새 마개',
         caps=[(0, '남는 물은 일부러!', '하수 냄새 마개', 'The leftover water is a seal'),
               (2, '물막이 깊이', '규정 5~10cm', 'Trap seal 2-4 in (51-102 mm)')],
         tags=[(0, 4, '물막이|WATER SEAL', TC['seal'])]),
    dict(id='pour', bars=1, label='실험', sub='바가지로 부어 보면',
         caps=[(0, '천천히 부으면?', '넘쳐 흐를 뿐', 'Pour slowly: no siphon'),
               (2, '한 번에 확 부어야', '사이펀이 걸린다', 'Dump it fast: siphon!')]),
    dict(id='water', bars=1, label='물의 양', sub='1L = 10cm 정육면체',
         caps=[(0, '옛 변기 13L,', '요즘은 6L 이하', 'Old 13 L, now 6 L or less'),
               (2, '집 물 약 30%가', '변기로 간다', '~30% of home indoor water')]),
    dict(id='end', bars=1, label='원리 #14', sub='집 속 · 비트 머신'),
]
SFX = {
    # 물 내림 소리 성격: 딸깍(레버) → 쉭(밸브) → 휙(물 몰림) → 꾸르륵(buzz + 잔 tick). 저음(clunk·hit)은 박 위에만.
    'real': [(0.0, 'click', 1.0), (0.04, 'tick', 0.6), (0.12, 'hiss', 0.8), (0.25, 'whoosh', 0.8), (0.5, 'whoosh', 1.0), (0.75, 'hiss', 0.7)],
    'parts': [(0.0, 'tick', 0.8), (0.25, 'tick', 0.8), (0.5, 'tick', 0.8), (0.75, 'tick', 0.8)],
    'press': [(0.0, 'click', 1.0), (0.25, 'clunk', 0.7), (0.5, 'whoosh', 0.9), (0.75, 'hiss', 0.8)],
    'fill': [(0.0, 'whoosh', 0.6), (0.25, 'hiss', 0.6), (0.5, 'whoosh', 0.8), (0.75, 'hit', 0.6)],
    'siphon': [(0.0, 'whoosh', 1.0), (0.25, 'whoosh', 0.7), (0.5, 'clunk', 0.6), (0.75, 'whoosh', 0.7)],
    'gurgle': [(0.0, 'clunk', 0.8), (0.06, 'tick', 0.8), (0.12, 'tick', 0.7), (0.25, 'buzz', 0.7), (0.31, 'tick', 0.8),
               (0.37, 'tick', 0.6), (0.5, 'buzz', 0.9), (0.56, 'tick', 0.7), (0.75, 'hiss', 0.4)],
    'refill': [(0.0, 'hiss', 0.8), (0.25, 'hiss', 0.6), (0.5, 'hiss', 0.6), (0.75, 'click', 1.0)],
    'seal': [(0.0, 'buzz', 0.4), (0.25, 'tick', 0.9), (0.5, 'buzz', 0.4), (0.75, 'tick', 0.9)],
    'pour': [(0.0, 'hiss', 0.5), (0.25, 'tick', 0.6), (0.5, 'whoosh', 1.0), (0.75, 'hit', 0.6)],
    'water': [(0.0, 'clunk', 0.6), (0.25, 'clunk', 0.6), (0.5, 'hit', 0.7), (0.75, 'click', 0.7)],
    'end': [(0.0, 'click', 0.6), (0.25, 'click', 0.6), (0.5, 'click', 0.6), (0.75, 'whoosh', 0.4)],
}

# =====================================================================
# 재료
# =====================================================================
M = dict(MATS)
M.update({
    'cer':    ramp('3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'e8eef6', 'ffffff'),   # 유약 바른 도기(바깥)
    'cerc':   ramp('5a3a3a', 'a07860', 'e8d2b0', 'f2e4c8', 'fbf3e2', 'ffffff'),   # 도기 단면(잘린 면, 크림색)
    'cerb':   ramp('161a30', '1e2440', '262b44', '3a4466', '5a6988', '8b9bb4'),   # 그릇 안쪽 면(어둡게 → 물이 잘 보임)
    'cerin':  ramp('0e1020', '161a30', '1e2440', '232a48', '2e3654', '3a4466'),   # 속 빈 곳(어두움)
    'tankin': ramp('1e2440', '262b44', '3a4466', '4a5678', '5a6988', '8b9bb4'),   # 탱크 안쪽 벽
    'rub':    ramp('2e0810', '5e101c', 'a22633', 'e43b44', 'f77622', 'ffb49a'),   # 고무마개
    'plas':   ramp('101016', '181425', '262b44', '3a4466', '5a6988', '8b9bb4'),   # 검은 플라스틱
    'flt':    ramp('3a2804', '6e4c08', 'a8780e', 'feae34', 'fee761', 'fff4b0'),   # 부레
    'chrome': ramp('16181f', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff'),
    'tile':   ramp('080b18', '0e1326', '151c36', '1b2444', '232e54', '2e3c6a'),
    'flr':    ramp('080b18', '0d1224', '131a32', '19223f', '202b4e', '2a3860'),
    'cube':   ramp('0a1636', '124e89', '2f6db8', '0099db', '2ce8f5', 'b4dcff'),
    'cubeo':  ramp('1a1430', '3a2440', '68386c', '8a4a8e', 'b55088', 'f6757a'),
    'slab':   ramp('080b18', '0e1326', '161d3a', '1e2748', '28335a', '384676'),
    'bucket': ramp('06201e', '0c3a36', '146056', '1e8a78', '34b49a', '9cf0d8'),
})
M['_shiny'] = set(MATS['_shiny']) | {'cer', 'chrome', 'cube', 'flt'}

# =====================================================================
# 치수(cm)
# =====================================================================
WALLX = -33.0
TX0, TX1, TY0, TY1, TZ, TT = -32.0, -16.6, 40.0, 79.0, 21.0, 1.2
IX0, IX1, IY0, IZ = TX0 + TT, TX1 - TT, TY0 + TT, TZ - TT
T_AREA = (IX1 - IX0) * 2 * IZ                    # 514.8 cm2
LV_FULL = 69.0
LV_LOW = LV_FULL - 6000.0 / T_AREA               # 57.34
FVX, FVR = -24.3, 3.8                            # 플러시 밸브(3인치)
OFX, OFR = -28.7, 1.3                            # 넘침관
HINGE = np.array([-28.0, 44.0])
FL_C = np.array([FVX, 43.3]); FL_R = 4.3
FX, FZ = -27.0, -12.0                            # 급수 밸브(탑)
HAX = (74.5, -15.0)                              # 손잡이 축(y, z)
BX, BS = 13.0, 1.25                              # 변기 그릇 가운데 x, 앞뒤 늘림
BASIN = [(0, 15.4), (2.4, 15.9), (3.6, 17.3), (5.0, 19.4), (6.8, 21.9), (9.0, 25.0), (11.0, 28.0), (12.6, 31.0),
         (13.8, 34.0), (14.6, 37.0), (15.0, 39.5)]
BR_ = np.array([p[0] for p in BASIN]); BY_ = np.array([p[1] for p in BASIN])
def basin_r(y): return np.interp(y, BY_, BR_, left=0.0, right=15.0)
R_TRAP = 2.7
U = 0.1                                          # 렌더 단위 = 10cm
DRAIN_X = WALLX + 30.5                           # -2.5

def eo(f, p=2.2):
    f = min(1.0, max(0.0, f)); return 1 - (1 - f) ** p
def sm(f):
    f = min(1.0, max(0.0, f)); return f * f * (3 - 2 * f)

# ---------- S자 배수로 중심선 ----------
TRAP_CTRL = [(8.0, 18.2), (3.0, 18.5), (-1.0, 20.4), (-4.4, 23.8), (-6.9, 27.8), (-9.2, 30.7), (-11.6, 30.3), (-12.9, 27.0),
             (-13.2, 20.0), (-11.8, 12.0), (-8.3, 5.6), (-4.8, 2.2), (-2.8, 0.3), (-2.5, -3.0)]
def catmull(P, n=14):
    P = np.asarray(P, float); P = np.vstack([P[0] * 2 - P[1], P, P[-1] * 2 - P[-2]]); out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2]); return np.array(out)
TC_PTS = catmull(TRAP_CTRL)
_d = np.diff(TC_PTS, axis=0); TC_S = np.concatenate([[0], np.cumsum(np.hypot(_d[:, 0], _d[:, 1]))]); TC_L = TC_S[-1]
_tan = np.gradient(TC_PTS, axis=0); _tan /= np.linalg.norm(_tan, axis=1, keepdims=True)
TC_N = np.stack([-_tan[:, 1], _tan[:, 0]], 1)    # 왼쪽(진행 방향 기준) 법선
I_CREST = int(np.argmax(TC_PTS[:, 1])); S_CREST = TC_S[I_CREST]
W0 = float(TC_PTS[I_CREST, 1] - R_TRAP)          # 고개 바닥 = 평소 물 높이
DIP = float(np.interp(5.0, TC_PTS[::-1, 0], TC_PTS[::-1, 1]) + R_TRAP) if False else None
# 입구 천장(물막이 기준): 그릇 뒷벽과 만나는 곳(x≈5)에서 배수로 천장 높이
_k = np.argmin(np.abs(TC_PTS[:I_CREST, 0] - 5.0)); DIP = float(TC_PTS[_k, 1] + R_TRAP)
SEAL = W0 - DIP
W_AFTER = DIP + 1.4                              # 꾸르륵 뒤 남는 물 높이(물막이 일부 남음)

def offset_line(P, N, off): return P + N * off

# =====================================================================
# 단면 조각(띠)
# =====================================================================
def band(pts, w=1.0):
    P = np.asarray(pts, float)
    if len(P) < 2: return None
    tg = np.gradient(P, axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True) + 1e-9
    n = np.stack([-tg[:, 1], tg[:, 0]], 1)
    a = P + n * w / 2; b = P - n * w / 2
    return [tuple(p) for p in a] + [tuple(p) for p in b[::-1]]

def slab(poly, mat='cerc', oid=300, z=0.0, d=0.6, pattern=None):
    return extrude(poly, d, mat, oid=oid, pattern=pattern).xf(T(0, 0, z - d / 2 + 0.3))

def rect(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]

def basin_side(y0, y1, front=True, n=12, off=0.8):
    ys = np.linspace(y0, y1, n)
    return [((BX + BS * basin_r(y) + off) if front else (BX - BS * basin_r(y) - off), y) for y in ys]

def section_pieces():
    S = []
    W = 1.6
    # 받침 뒤 바깥 + 탱크 받침(데크)
    S.append(band([(-25.5, 0.5), (-25.5, 24), (-27.0, 29), (-30.0, 33.5), (-30.6, 35.0), (-30.6, 39.5), (-28.3, 39.5)], W))
    S.append(band([(-20.3, 39.5), (-9.8, 39.5)], W))
    # 데크 아래 물길(매니폴드) 바닥
    S.append(band([(-30.6, 35.2), (-12.0, 35.2), (-5.4, 35.0)], W))
    # 플러시 밸브 목(데크를 뚫고 내려감)
    S.append(band([(-28.3, 35.7), (-28.3, 40.0)], 0.8)); S.append(band([(-20.3, 35.7), (-20.3, 40.0)], 0.8))
    # 뒤 테두리 입술
    S.append(band([(-10.3, 39.5), (-5.4, 39.5), (-5.4, 37.5)], W))
    # 그릇 뒷벽 → 배수로 오른쪽(천장) 벽
    back = basin_side(35.0, 22.6, front=False, n=10)
    rw = offset_line(TC_PTS, TC_N, -(R_TRAP + 0.8))
    k0 = int(np.argmax(rw[:, 0] < back[-1][0] - 0.1))
    S.append(band(back + [tuple(p) for p in rw[k0:]], W))
    # 그릇 앞벽(테두리 입술 → 앞 바닥)
    S.append(band([(31.3, 39.5), (31.3, 37.6)], W))
    S.append(band(basin_side(36.2, 17.6, front=True, n=12), W))
    # 그릇 바닥 → 배수로 왼쪽(고개 쪽) 벽
    lw = offset_line(TC_PTS, TC_N, (R_TRAP + 0.8))
    k1 = int(np.argmax(lw[:, 0] < 7.5))
    S.append(band([(14.8, 14.9), (10.5, 14.85)] + [tuple(p) for p in lw[k1:]], W))
    # 분사(제트) 물길 바깥벽: 앞 테두리 방에서 앞벽 따라 내려와 그릇 바닥 밑으로
    jet = [(34.8, 37.0), (34.0, 33.2), (32.4, 29.6), (30.0, 26.4), (27.0, 23.4), (23.6, 20.4), (21.0, 17.2), (18.8, 13.6), (15.0, 12.3),
           (11.0, 12.5), (8.6, 13.6)]
    S.append(band(jet, W))
    # 앞 바깥 + 테두리 윗면
    S.append(band([(17.0, 0.5), (18.0, 6), (20.0, 12), (23.2, 18), (27.6, 24), (30.4, 27), (32.6, 30), (34.3, 33), (35.5, 36),
                   (36.0, 39.5), (31.3, 39.5)], W))
    # 탱크 벽 단면
    S.append(band([(TX1 - 0.6, TY0), (TX1 - 0.6, TY1)], TT)); S.append(band([(TX0 + 0.6, TY0), (TX0 + 0.6, TY1)], TT))
    S.append(band([(TX0, TY0 + 0.6), (FVX - FVR - 0.2, TY0 + 0.6)], TT)); S.append(band([(FVX + FVR + 0.2, TY0 + 0.6), (TX1, TY0 + 0.6)], TT))
    S.append(rect(TX0 - 0.6, TY1, TX1 + 0.6, TY1 + 2.4))
    out = []
    for k, poly in enumerate(S):
        if poly is None: continue
        out.append(slab(poly, 'cerc', oid=300))
    return out

# 물길 중심선(마스크용)
JET_C = [(33.1, 36.6), (32.1, 33.0), (30.4, 29.6), (28.0, 26.6), (25.0, 23.8), (22.0, 21.0), (19.6, 17.8), (17.6, 15.2), (15.0, 13.6), (11.0, 13.7)]

# =====================================================================
# 고정 메쉬
# =====================================================================
CLIPZ = ((0, 0, 1), 0.0)
def tiles_floor(Pw):
    g = (np.abs(((Pw[:, 0] / (30.0 * U)) + 0.5) % 1 - 0.5) < 0.03) | (np.abs(((Pw[:, 2] / (30.0 * U)) + 0.5) % 1 - 0.5) < 0.03)
    return np.where(g, -2, -1)
def tiles_wall(Pw):
    g = (np.abs(((Pw[:, 0] / (20.0 * U)) + 0.5) % 1 - 0.5) < 0.04) | (np.abs(((Pw[:, 1] / (20.0 * U)) + 0.5) % 1 - 0.5) < 0.04)
    return np.where(g, -2, 0)

_ST = {}
def static_meshes():
    if 's' in _ST: return _ST['s']
    ms = []
    # 방: 바닥(잘린 판), 뒤 벽, 변기 뒤 벽
    ms.append(box(240, 40, 170, 'flr', pattern=tiles_floor, outline=False, oid=900, clip=CLIPZ, cap='slab').xf(T(20, -20, -45)))
    ms.append(box(240, 0.4, 60, 'flr', pattern=tiles_floor, outline=False, oid=905).xf(T(20, -0.2, 30)))
    ms.append(box(240, 160, 4, 'tile', pattern=tiles_wall, outline=False, oid=901).xf(T(20, 80, -82)))
    ms.append(box(4, 140, 170, 'tile', pattern=tiles_wall, outline=False, oid=902, clip=CLIPZ, cap='cerin').xf(T(WALLX - 2, 70, -45)))
    # 바닥 밑 배수관 + 플랜지
    ms.append(tube(5.0, 4.4, 30, 20, 'plas', y0=-36, clip=CLIPZ, cap='cerin', oid=903).xf(T(DRAIN_X, 0, 0)))
    ms.append(tube(8.0, 4.4, 1.2, 20, 'plas', y0=-0.2, clip=CLIPZ, cap='cerin', oid=904).xf(T(DRAIN_X, 0, 0)))
    # 받침(발) + 그릇 바깥(컵) + 데크
    foot = [(-25.5, 0), (17, 0), (18, 6), (20, 12), (23, 18), (27.4, 24), (12, 26), (-9, 34), (-31, 34), (-28, 31), (-25.5, 26)]
    ms.append(extrude(foot, 22, 'cer', clip=CLIPZ, cap='cerin', oid=10))
    cup = [(9.0, 21.0), (12.0, 24.0), (14.3, 27.0), (16.2, 30.0), (17.6, 33.0), (18.6, 36.0), (19.0, 38.0), (19.0, 40.0), (15.4, 40.0)]
    ms.append(lathe(cup, 28, 'cer', clip=CLIPZ, cap='cerin', oid=11, close=False).xf(chain(T(BX, 0, 0), Sc(1.2, 1, 1))))
    ms.append(box(22, 6, 38, 'cer', clip=CLIPZ, cap='cerin', oid=12).xf(T(-20.0, 37.0, 0)))
    # 그릇 안쪽 면(유약, 뒤 절반이 보임)
    ms.append(lathe(BASIN, 40, 'cerb', clip=CLIPZ, oid=13, close=False).xf(chain(T(BX, 0, 0), Sc(BS, 1, 1))))
    # 변기 시트(반쪽)
    seat = [(13.2, 40.0), (18.6, 40.0), (18.8, 41.2), (18.2, 42.4), (13.4, 42.4), (13.0, 41.2)]
    ms.append(lathe(seat, 28, 'white', clip=CLIPZ, cap='cerc', oid=14, close=False).xf(chain(T(BX, 0, 0), Sc(1.2, 1, 1))))
    # 물탱크(바깥 상자 + 뚜껑), 안쪽 벽 색
    ms.append(box(TX1 - TX0, TY1 - TY0, 2 * TZ, 'cer', clip=CLIPZ, cap='tankin', oid=20).xf(T((TX0 + TX1) / 2, (TY0 + TY1) / 2, 0)))
    ms.append(box(TX1 - TX0 + 1.2, 2.4, 2 * TZ + 1.2, 'cer', clip=CLIPZ, cap='cerc', oid=21).xf(T((TX0 + TX1) / 2, TY1 + 1.2, 0)))
    # 플러시 밸브 몸통(받침 링) + 넘침관(반쪽)
    ms.append(tube(FVR + 0.9, FVR, 1.6, 24, 'alu2', y0=IY0, clip=CLIPZ, cap='plas', oid=30).xf(T(FVX, 0, 0)))
    ms.append(tube(OFR, OFR - 0.25, 72.0 - 42.0, 14, 'alu2', y0=42.0, clip=CLIPZ, cap='plas', oid=31).xf(T(OFX, 0, 0)))
    ms.append(box(1.4, 1.6, 2.0, 'alu2', oid=32).xf(T(HINGE[0], HINGE[1], -1.2)))
    # 급수 밸브 탑 + 머리
    ms.append(cyl(1.4, 72.0 - IY0, 12, 'plas', y0=IY0, oid=40).xf(T(FX, 0, FZ)))
    ms.append(cyl(2.3, 2.6, 14, 'plas', y0=71.4, oid=41).xf(T(FX, 0, FZ)))
    # 급수관(벽 → 밸브 → 탱크 밑), 잠금 밸브
    ms.append(cyl(0.7, FX - WALLX, 8, 'chrome', oid=42).xf(chain(T(WALLX, 14.0, FZ), Rz(-math.pi / 2))))
    ms.append(cyl(0.7, TY0 - 14.0, 8, 'chrome', y0=14.0, oid=42).xf(T(FX, 0, FZ)))
    ms.append(cyl(1.6, 3.0, 12, 'chrome', oid=43).xf(chain(T(WALLX + 2.0, 14.0, FZ), Rz(-math.pi / 2))))
    ms.append(box(1.0, 3.6, 1.4, 'chrome', oid=44).xf(T(WALLX + 3.0, 16.2, FZ)))
    ms.append(cyl(1.5, 1.2, 12, 'chrome', y0=TY0 - 1.2, oid=45).xf(T(FX, 0, FZ)))
    ms += section_pieces()
    _ST['s'] = ms
    return ms

def dyn_meshes(st):
    ms = []
    # 고무마개: 경첩 둘레로 회전
    ang = math.radians(72) * st['flap']
    off = FL_C - HINGE
    ms.append(cyl(FL_R, 1.2, 20, 'rub', oid=33).xf(chain(T(HINGE[0], HINGE[1], 0), Rz(ang), T(off[0], off[1] + 0.6, 0))))
    ms.append(box(2.4, 1.0, 1.6, 'rub', oid=34).xf(chain(T(HINGE[0], HINGE[1], 0), Rz(ang), T(1.2, 0.2, -1.2))))
    # 손잡이(바깥 레버 + 안쪽 팔), 축 = x
    a = 0.38 * st['handle']
    ay, az = HAX
    Mh = chain(T(0, ay, az), Rx(-a))
    ms.append(cyl(1.2, 1.4, 12, 'chrome', oid=50).xf(chain(T(TX1 + 0.7, ay, az), Rz(-math.pi / 2))))
    ms.append(box(1.0, 1.4, 7.0, 'chrome', oid=51).xf(chain(Mh, T(TX1 + 1.4, 0, -3.3))))
    ms.append(box(0.8, 0.8, 14.0, 'plas', oid=52).xf(chain(Mh, T(-19.8, 0, 6.9))))
    # 부레(물 위에 뜸)
    fy = st['float_y']
    ms.append(tube(3.0, 1.7, 6.0, 16, 'flt', y0=fy, oid=46).xf(T(FX, 0, FZ)))
    ms.append(cyl(0.35, 74.0 - (fy + 6.0), 6, 'steel', y0=fy + 6.0, oid=47).xf(T(FX + 2.6, 0, FZ)))
    return ms

def lever_tip(st):
    a = 0.38 * st['handle']; ay, az = HAX
    return np.array([-19.8, ay + 13.8 * math.sin(a), az + 13.8 * math.cos(a)])
def flap_edge(st):
    ang = math.radians(72) * st['flap']; off = FL_C - HINGE + np.array([FL_R - 0.4, 0.6])
    c, s = math.cos(ang), math.sin(ang)
    return np.array([HINGE[0] + c * off[0] - s * off[1], HINGE[1] + s * off[0] + c * off[1], 0.0])

# =====================================================================
# 물 상태(시간 → 물 높이·흐름)
# =====================================================================
def flush_state(tau):
    """tau = 누름부터 박 수(느린 화면 기준, 1박 = 실제 0.25초)."""
    st = dict(handle=0.0, flap=0.0, LV=LV_FULL, W=W0, spill=0.0, prime=0.0, siphon=False, rim=0.0, jet=0.0,
              bubbles=0.0, drain=0.0, valve=False, refill=0.0, tau=tau)
    if tau < 0: return finish_state(st)
    st['handle'] = eo(tau / 0.3) if tau < 1.4 else 1 - eo((tau - 1.4) / 0.5)
    st['flap'] = eo((tau - 0.1) / 0.9) * (1 - eo((tau - 11.6) / 0.4))
    st['LV'] = LV_FULL - (LV_FULL - LV_LOW) * (1 - (1 - min(1, max(0, (tau - 0.6) / 11.4))) ** 1.6)
    st['rim'] = sm((tau - 1.4) / 0.6) * (1 - sm((tau - 11.8) / 0.8))
    st['jet'] = sm((tau - 1.8) / 0.6) * (1 - sm((tau - 11.8) / 0.8))
    if tau < 7:
        st['W'] = W0 + 3.0 * eo((tau - 2.0) / 4.0)
    else:
        st['W'] = W0 + 3.0 - (W0 + 3.0 - (DIP - 0.3)) * eo((tau - 7.0) / 5.0, 1.5)
    st['spill'] = sm((st['W'] - W0) / 2.0) if tau < 7 else 0.0
    st['prime'] = eo((tau - 4.8) / 1.6)
    st['siphon'] = 6.4 <= tau < 14.0
    st['bubbles'] = sm((tau - 11.8) / 0.5) * (1 - sm((tau - 13.8) / 0.4))
    if tau >= 12.0:
        st['W'] = (DIP - 0.3) + (W_AFTER - (DIP - 0.3)) * sm((tau - 14.0) / 1.0)
    if tau >= 14.0:
        st['drain'] = min(1.0, (tau - 14.0) / 1.4); st['prime'] = 0.0
    st['valve'] = st['LV'] < LV_FULL - 0.3
    return finish_state(st)

def refill_state(rf):
    st = dict(handle=0.0, flap=0.0, spill=0.0, prime=0.0, siphon=False, rim=0.0, jet=0.0, bubbles=0.0, drain=1.0, tau=99)
    k = eo((rf - 0.15) / 2.85, 1.4)
    st['LV'] = LV_LOW + (LV_FULL - LV_LOW) * k
    st['W'] = W_AFTER + (W0 - W_AFTER) * eo((rf - 0.2) / 2.8, 1.6)
    st['valve'] = rf < 3.0
    st['refill'] = 1.0 if rf < 3.0 else max(0.0, 1 - (rf - 3.0) * 3)
    st['spill'] = 0.25 * max(0.0, 1 - abs(rf - 3.1) * 1.5) if rf > 2.6 else 0.0
    return finish_state(st)

def rest_state():
    return finish_state(dict(handle=0.0, flap=0.0, LV=LV_FULL, W=W0, spill=0.0, prime=0.0, siphon=False, rim=0.0, jet=0.0,
                             bubbles=0.0, drain=0.0, valve=False, refill=0.0, tau=-1))

def finish_state(st):
    st['float_y'] = max(47.0, min(LV_FULL - 4.0, st['LV'] - 4.0))
    st.setdefault('pour', 0.0); st.setdefault('pour_x', 12.0); st.setdefault('gas', 0.0)
    return st

# =====================================================================
# 물 마스크(단면 평면 x, y 격자)
# =====================================================================
GX0, GY0, GRES = -40.0, -10.0, 0.2
NGX, NGY = 650, 500
_G = {}
def grid():
    if 'g' in _G: return _G['g']
    xs = GX0 + (np.arange(NGX) + 0.5) * GRES; ys = GY0 + (np.arange(NGY) + 0.5) * GRES
    XX, YY = np.meshgrid(xs, ys)
    # 배수로: 가장 가까운 중심선 점(호 길이 s, 왼쪽 거리 v)
    S = np.full(XX.shape, -1.0); V = np.full(XX.shape, 99.0)
    box_ = (XX > -18) & (XX < 12) & (YY > -6) & (YY < 36)
    px, py = XX[box_], YY[box_]
    best = np.full(px.shape, 1e9); bi = np.zeros(px.shape, int)
    for i in range(len(TC_PTS)):
        d2 = (px - TC_PTS[i, 0]) ** 2 + (py - TC_PTS[i, 1]) ** 2
        m = d2 < best; best[m] = d2[m]; bi[m] = i
    v = (px - TC_PTS[bi, 0]) * TC_N[bi, 0] + (py - TC_PTS[bi, 1]) * TC_N[bi, 1]
    S[box_] = TC_S[bi]; V[box_] = v
    # 끝점 너머는 제외
    endcut = (S <= 0.01) & (XX > TC_PTS[0, 0])
    V[endcut] = 99.0
    # 제트 물길
    JP = catmull(JET_C, 8); jd = np.full(XX.shape, 99.0); js = np.zeros(XX.shape)
    jl = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(JP, axis=0).T))])
    jb = (XX > 9) & (XX < 36) & (YY > 11) & (YY < 38)
    qx, qy = XX[jb], YY[jb]; bb = np.full(qx.shape, 1e9); bj = np.zeros(qx.shape, int)
    for i in range(len(JP)):
        d2 = (qx - JP[i, 0]) ** 2 + (qy - JP[i, 1]) ** 2; m = d2 < bb; bb[m] = d2[m]; bj[m] = i
    jd[jb] = np.sqrt(bb); js[jb] = jl[bj]
    # 그릇 단면(z=0): 물높이 아래 그릇 안
    inb = (np.abs(XX - BX) <= BS * basin_r(YY)) & (YY >= BASIN[0][1])
    _G['g'] = dict(X=XX, Y=YY, S=S, V=V, JD=jd, JS=js, INB=inb)
    return _G['g']

def mask2d(st, anim):
    """단면 평면에서 물인 칸(배수로·제트·물길·물줄기). 반환 (wet, flow_s, kind)  kind 1=고인 물 2=흐름."""
    g = grid(); X, Y, S, V = g['X'], g['Y'], g['S'], g['V']
    intrap = np.abs(V) <= R_TRAP
    up = intrap & (S <= S_CREST + 0.4); down = intrap & (S > S_CREST - 0.4)
    wet = np.zeros(X.shape, bool); flow = np.zeros(X.shape, bool)
    W = st['W']
    pool = up & (Y <= W)
    wet |= pool
    # 고개 넘쳐 흐르는 물(안쪽 벽을 타고)
    if st['spill'] > 0.01:
        wdt = 2 * R_TRAP * (0.12 + 0.38 * st['spill'])
        sp = down & (V >= R_TRAP - wdt) & (S > S_CREST - 0.6)
        wet |= sp; flow |= sp
        crest = intrap & (np.abs(S - S_CREST) < 2.5) & (Y <= W)
        wet |= crest; flow |= crest
    # 아래부터 꽉 참
    if st['prime'] > 0.01:
        pr = down & (S >= TC_L - st['prime'] * (TC_L - S_CREST + 0.5))
        wet |= pr; flow |= pr
    if st['siphon']:
        full = intrap.copy()
        # 사이펀 중 입구 쪽은 그릇 물(낮아져도 배수로는 꽉 참)
        wet |= full; flow |= full
    # 꾸르륵: 공기 방울이 흐름 따라 이동
    if st['bubbles'] > 0.01:
        n = 5
        for i in range(n):
            s0 = ((anim * 0.9 + i / n) % 1.0) * (TC_L - 2) + 1
            r = (1.2 + 0.9 * hash01(i, 3)) * st['bubbles']
            k = int(np.searchsorted(TC_S, s0)); k = min(k, len(TC_PTS) - 1)
            c = TC_PTS[k] + TC_N[k] * (0.9 * (hash01(i, 5) - 0.5) * 2) * 1.2
            hole = (X - c[0]) ** 2 + (Y - c[1]) ** 2 <= r * r
            wet &= ~(hole & intrap)
    # 끊긴 뒤 아래로 떨어지는 물덩이
    if 0.0 < st['drain'] < 1.0:
        for i in range(3):
            s0 = S_CREST + (TC_L - S_CREST) * min(1.0, st['drain'] * 1.6 - i * 0.25)
            if s0 <= S_CREST: continue
            lump = down & (np.abs(S - s0) < 1.6 * (1 - st['drain']) + 0.4)
            wet |= lump; flow |= lump
    # 제트 물길, 매니폴드, 테두리 방, 밸브 목
    if st['jet'] > 0.01:
        jw = g['JD'] <= 1.05
        wet |= jw; flow |= jw
    if st['rim'] > 0.01:
        mf = (X > -29.8) & (X < -5.8) & (Y > 35.8) & (Y < 39.0)
        rf = (X > -9.6) & (X < -5.9) & (Y > 36.0) & (Y < 39.0)
        fr_ = (X > 31.9) & (X < 35.3) & (Y > 36.3) & (Y < 39.0)
        wet |= mf | rf | fr_; flow |= mf | rf | fr_
    if st['flap'] > 0.15 and st['LV'] > IY0 + 1.5:
        nk = (X > -27.8) & (X < -20.8) & (Y > 35.8) & (Y < 41.5)
        wet |= nk; flow |= nk
    if st.get('refill', 0) > 0.01:
        ot = (np.abs(X - OFX) < 0.55) & (Y > 36.0) & (Y < 72.0)
        wet |= ot; flow |= ot
    # 바가지 물줄기
    if st['pour'] > 0.01:
        w = st['pour_w']
        ps = (np.abs(X - st['pour_x']) <= w / 2) & (Y > st['W'] - 0.5) & (Y < st['pour_top'])
        wet |= ps; flow |= ps
    return wet, flow

def in_tank(P, LV):
    return (P[..., 0] > IX0) & (P[..., 0] < IX1) & (P[..., 1] > IY0) & (P[..., 1] < LV) & (np.abs(P[..., 2]) < IZ)
def in_bowl(P, W):
    y = P[..., 1]
    return (((P[..., 0] - BX) / BS) ** 2 + P[..., 2] ** 2 <= basin_r(y) ** 2) & (y >= BASIN[0][1] - 0.2) & (y <= W)

WATER_LO = hx('124e89'); WATER_MID = hx('2f6db8'); WATER_HI = hx('0099db'); WATER_HL = hx('2ce8f5'); FOAM = hx('86c8f0')

def water_pass(fr, st, anim):
    """물 칠하기: 각 칸에서 카메라 쪽 광선이 지나는 물 두께만큼 파랗게(물 속 부품도 비침)."""
    img = fr.col; P = fr.P / U; oid = fr.oid; cam = fr.cam
    H, W = oid.shape
    d = cam.R[2]
    has = oid > 0
    ys, xs = np.nonzero(has)
    Pp = P[ys, xs]
    dz = d[2] if abs(d[2]) > 1e-3 else 1e-3
    smax = np.clip(-Pp[:, 2] / dz, 0, 80)
    Q = Pp + d[None] * smax[:, None]
    wet2, flow2 = mask2d(st, anim)
    gx = ((Q[:, 0] - GX0) / GRES).astype(int); gy = ((Q[:, 1] - GY0) / GRES).astype(int)
    ok = (gx >= 0) & (gx < NGX) & (gy >= 0) & (gy < NGY) & (Pp[:, 2] < 0.25)
    gxc, gyc = np.clip(gx, 0, NGX - 1), np.clip(gy, 0, NGY - 1)
    ch = ok & wet2[gyc, gxc]; fl = ok & flow2[gyc, gxc]
    # 3D 물(탱크, 그릇): 광선 위 표본
    NS = 6; thick = np.zeros(len(Pp))
    span = np.minimum(smax, 26.0 / dz)
    for k in range(NS + 1):
        Pk = Pp + d[None] * (span * k / NS)[:, None]
        inside = in_tank(Pk, st['LV']) | in_bowl(Pk, st['W'])
        thick += inside * (span * dz / NS)
    tw = ok & (thick > 0.05)
    anyw = ch | tw
    if not anyw.any(): return np.zeros((H, W), bool)
    depth = thick + ch * 6.0
    a = np.clip(0.5 + depth * 0.02, 0.5, 0.86)
    base = np.where((depth > 14)[:, None], WATER_LO[None], np.where((depth > 5)[:, None], WATER_MID[None], WATER_HI[None]))
    # 흐름 줄무늬(배수로 s 좌표 따라 이동), 고인 물은 잔물결
    g = grid(); Sg = g['S'][gyc, gxc]; Jg = g['JS'][gyc, gxc]
    phase = np.where(Sg > 0, Sg, Jg + Q[:, 1] * 0.3) * 1.1 - anim * 9.0
    streak = fl & (np.sin(phase) > 0.72)
    rip = (~fl) & anyw & (np.sin(Q[:, 1] * 1.6 - anim * 1.5) > 0.96) & (np.sin(Q[:, 0] * 0.7 + Q[:, 1] * 3.0) > 0.2)
    col = img[ys, xs]
    out = col * (1 - a[:, None]) + base * a[:, None]
    out[streak] = WATER_HL; out[rip] = WATER_HI
    sel = anyw
    img[ys[sel], xs[sel]] = out[sel]
    wm = np.zeros((H, W), bool); wm[ys[sel], xs[sel]] = True
    # 물 윗면 1칸 밝게
    top = wm & ~np.roll(wm, 1, 0); top[0] = False
    img[top] = FOAM
    return wm

# =====================================================================
# 2D 도구
# =====================================================================
_FT = {}; _GM = {}
def _glyphs(s, size, bold=True):
    key = (s, size, bold)
    if key in _GM: return _GM[key]
    f = _FT.get(size)
    if f is None: f = _FT[size] = ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', size, index=0)
    im = Image.new('L', (len(s) * size + 8, size + 8), 0); dd = ImageDraw.Draw(im); dd.text((1, 0), s, font=f, fill=255)
    a = np.asarray(im) > 110
    if bold: a = a | np.roll(a, 1, 1)
    ys, xs = np.nonzero(a)
    if len(xs): ys = ys - ys.min(); xs = xs - xs.min()
    _GM[key] = (ys, xs); return ys, xs

def ptext(img, s, x, y, col, size=12, box_=True, center=False, border=None):
    ys, xs = _glyphs(s, size)
    if len(xs) == 0: return 0
    w = xs.max() + 1; h = ys.max() + 1
    x = int(round(x - (w / 2 if center else 0))); y = int(round(y))
    H, W = img.shape[:2]
    x = int(min(max(x, 6), W - w - 6)); y = int(min(max(y, 5), H - h - 5))
    col = np.asarray(col, float)
    if box_:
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
    px, py = int(px), int(py)
    img[max(0, py - 2):py + 3, max(0, px - 2):px + 3] = INK
    img[max(0, py - 1):py + 2, max(0, px - 1):px + 2] = col
    ptext(img, s, tx, ty - 7, col, size, box_=True, center=True)

def star(img, x, y, r, col=None):
    col = hx('fee761') if col is None else col
    H, W = img.shape[:2]; x = int(round(x)); y = int(round(y)); r = int(round(r))
    def Pp(xx, yy, c_):
        if 0 <= xx < W and 0 <= yy < H: img[yy, xx] = c_
    for c_, g in ((INK, 1), (col, 0)):
        for k in range(-r - g, r + g + 1):
            for t in range(-g, g + 1):
                Pp(x + k, y + t, c_); Pp(x + t, y + k, c_)
        rd = max(1, r // 2)
        for k in range(-rd - g, rd + g + 1):
            Pp(x + k, y + k, c_); Pp(x + k, y - k, c_)
    Pp(x, y, WHT)

DROP = ["..#..", ".###.", "##.##", "#####", ".###."]
def droplet(img, x, y, col):
    H, W = img.shape[:2]
    for j, r in enumerate(DROP):
        for i, ch in enumerate(r):
            xx, yy = int(x) + i - 2, int(y) + j - 2
            if 0 <= xx < W and 0 <= yy < H:
                if ch == '#': img[yy, xx] = col
                elif ch == '.' and (i, j) == (2, 2): img[yy, xx] = WHT
    for (i, j) in ((1, 2), (1, 3)):
        xx, yy = int(x) + i - 2, int(y) + j - 2
        if 0 <= xx < W and 0 <= yy < H: img[yy, xx] = WHT

def splash(img, x, y, k, n=7, r0=4, r1=16, col=None):
    """이 편의 박 강세: 물방울이 사방으로 튐(k 0→1)."""
    col = hx('2ce8f5') if col is None else col
    r = r0 + (r1 - r0) * k
    for i in range(n):
        a = -math.pi / 2 + (i - (n - 1) / 2) * (math.pi * 1.4 / n)
        dx, dy = r * math.cos(a), r * math.sin(a) + 10 * k * k
        droplet(img, x + dx, y + dy, col)
    if k < 0.35:
        for a in np.linspace(0, 2 * math.pi, 8, endpoint=False):
            line2(img, x + 2 * math.cos(a), y + 2 * math.sin(a), x + (3 + 8 * k) * math.cos(a), y + (3 + 8 * k) * math.sin(a), WHT)

def redx(img, x, y, s=4):
    for o in (-1, 0, 1):
        line2(img, x - s, y - s + o, x + s, y + s + o, INK); line2(img, x - s, y + s + o, x + s, y - s + o, INK)
    line2(img, x - s, y - s, x + s, y + s, hx('ff0044')); line2(img, x - s, y + s, x + s, y - s, hx('ff0044'))

def check(img, x, y, col=None):
    col = hx('63c74d') if col is None else col
    pts = [(x - 4, y), (x - 1, y + 3), (x + 5, y - 4)]
    for o in ((1, 1), (0, 1), (1, 0)):
        for i in range(2): line2(img, pts[i][0] + o[0], pts[i][1] + o[1], pts[i + 1][0] + o[0], pts[i + 1][1] + o[1], INK)
    for o in ((0, 0), (0, -1)):
        for i in range(2): line2(img, pts[i][0] + o[0], pts[i][1] + o[1], pts[i + 1][0] + o[0], pts[i + 1][1] + o[1], col)

def thick_arrow(img, x0, y0, x1, y1, col, head=5):
    for o in ((1, 1), (0, 0)):
        arrow2(img, x0 + o[0], y0 + o[1], x1 + o[0], y1 + o[1], INK if o[0] else col, head, 3)

def bg_dots(fr, t):
    H, W = fr.col.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    o = int(t * 12)
    m = (fr.oid == 0) & (((xx + o) % 14) == 0) & (((yy + o // 2) % 14) == 0)
    fr.col[m] = hx('1c2442')

def P2(cam, p):
    s, _ = cam.proj(np.asarray(p, float) * U); return float(s[0]), float(s[1])

def outline_obj(img, fr, oids, col):
    """선택한 부품 테두리를 노랗게(부품 소개 박)."""
    m = np.isin(fr.oid, oids)
    e = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
    img[e] = col

# =====================================================================
# 카메라
# =====================================================================
def oshot(target, yaw, elev, ppu, lift=0):
    """ppu = 1cm당 칸 수. 렌더 단위는 10cm(엔진 외곽선 문턱과 맞춤)."""
    half = 240.0 / (ppu * 10.0)
    y, e = math.radians(yaw), math.radians(elev)
    dv = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    fov = 2 * math.degrees(math.atan(half / 40.0))
    tg = np.asarray(target, float) * U
    if lift:   # 화면에서 lift칸 위로(음수면 아래로)
        f = -dv; r = np.cross(f, (0.0, 1.0, 0.0)); r /= np.linalg.norm(r); up = np.cross(r, f)
        tg = tg - up * (lift / (ppu * 10.0))
    return (tuple(tg + dv * 40.0), tuple(tg), fov)
EL = 14.4775
SHOT = {
    'iso':   oshot((3.0, 40.0, 0.0), 45, 30, 2.5, lift=-38),
    'side':  oshot((3.0, 41.0, 0.0), 0, EL, 3.0, lift=-37),
    'tank':  oshot((-20.0, 58.0, 0.0), 0, EL, 4.0, lift=-37),
    'trap':  oshot((2.0, 18.5, 0.0), 0, 0, 5.0, lift=-37),
    'trapw': oshot((3.0, 24.0, 0.0), 0, EL, 4.0, lift=-37),
    'refill': oshot((-10.0, 48.5, 0.0), 0, EL, 3.5, lift=-37),
    'seal':  oshot((-4.0, 8.5, 0.0), 0, 0, 5.0, lift=-37),
    'pour':  oshot((6.0, 33.0, 0.0), 0, EL, 3.0, lift=-37),
    'cubes': oshot((16.0, 34.0, 0.0), 45, 30, 2.0, lift=-44),
}
def drift(sh, t, ax=0.5, ay=0.35):
    e, tg, fv = sh
    o = np.array([ax * math.sin(t * 0.8), ay * math.sin(t * 0.6 + 1.0), 0.0]) * U
    return (tuple(np.asarray(e) + o), tuple(np.asarray(tg) + o), fv)
def cam_lerp(a, b, k):
    return (tuple(lerp(a[0], b[0], k)), tuple(lerp(a[1], b[1], k)), float(lerp(a[2], b[2], k)))
def camof(sh): return Cam(sh[0], sh[1], fov=sh[2])
MOVE_B = 2   # 장면 안 카메라 이동 = 2박(박에서 시작, 2박 뒤 박에서 멈춤, smoothstep)
def cmv(cx, b0, nb=MOVE_B):
    """b0박에 출발해 nb박 뒤 멈추는 smoothstep 진행(박 강세로 몰리지 않는 실제 시간 cx.u 기준)."""
    return sm((cx.u / cx.beat - b0) / nb)
LIGHT2 = np.array([0.35, 0.75, 0.55]); LIGHT2 = LIGHT2 / np.linalg.norm(LIGHT2)   # 앞(+x)·자른 면(+z)이 밝게
SCL = Sc(0.1)
def rend(ms, cam): return render([m.xf(SCL) for m in ms if m is not None], cam, M, bg=BG, light=LIGHT2)
def pts(fr, P, col, size=1, depth=True): points(fr, np.asarray(P, float) * U, col, size, depth)
def ln3(fr, a, b, col): line3(fr, np.asarray(a, float) * U, np.asarray(b, float) * U, col)

# =====================================================================
# 공통 그림
# =====================================================================
def scene(cam, st, extra=None, t=0.0, anim=0.0):
    ms = list(static_meshes()) + dyn_meshes(st)
    if extra: ms += extra
    fr = rend(ms, cam)
    bg_dots(fr, t)
    wm = water_pass(fr, st, anim)
    img = fr.col
    # 사슬
    a, b = flap_edge(st), lever_tip(st)
    n = 26
    for i in range(n):
        p = a + (b - a) * (i + 0.5) / n
        sag = 0.0 if st['flap'] > 0.05 else math.sin(math.pi * (i + 0.5) / n) * 1.2
        pts(fr, [p + np.array([sag, 0, 0])], hx('c0cbdc') if i % 2 else hx('5a6988'), 1)
    # 보충관(급수 밸브 → 넘침관)
    P = [np.array([FX + 1.8, 73.0, FZ]), np.array([FX + 1.0, 76.0, FZ * 0.6]), np.array([OFX + 0.4, 75.0, -2.0]), np.array([OFX, 72.2, -0.3])]
    for i in range(len(P) - 1): ln3(fr, P[i], P[i + 1], hx('181425'))
    # 급수 밸브 물(부레가 내려가 열렸을 때): 탑 바닥에서 뿜는 물방울
    if st['valve']:
        for i in range(10):
            ph = (anim * 1.7 + i / 10) % 1.0
            p = np.array([FX + 2.2 * math.cos(i * 2.3), IY0 + 1.0 + 5 * ph, FZ + 2.2 * math.sin(i * 2.3)])
            pts(fr, [p], hx('86c8f0') if i % 2 else WHT, 1, depth=False)
    # 테두리 구멍 물줄기: 그릇 안쪽 뒷면을 따라 소용돌이치며 내려감
    if st['rim'] > 0.02:
        for j in range(9):
            th = math.pi * (0.08 + 0.84 * j / 8)
            pts_ = []
            for k in range(10):
                y = 38.0 - (38.0 - max(st['W'], 18.0)) * k / 9
                r = basin_r(y) - 0.25; th2 = th + 0.35 * k / 9
                pts_.append(np.array([BX + BS * r * math.cos(th2), y, -r * math.sin(th2)]))
            for k in range(len(pts_) - 1):
                if (k + int(anim * 10)) % 3 == 0: continue
                ln3(fr, pts_[k], pts_[k + 1], FOAM if k % 2 else WATER_HL)
    return fr, img, wm

def proj_trap(cam, s):
    k = min(int(np.searchsorted(TC_S, s)), len(TC_PTS) - 1)
    return P2(cam, (TC_PTS[k, 0], TC_PTS[k, 1], 0.0))

def trap_chevrons(img, cam, anim, s0=0.0, s1=None, col=None):
    s1 = TC_L if s1 is None else s1
    col = WATER_HL if col is None else col
    step = 4.0; off = (anim * 9.0) % step
    s = s0 + off
    while s < s1 - 0.5:
        x0, y0 = proj_trap(cam, s); x1, y1 = proj_trap(cam, s + 1.2)
        a = math.atan2(y1 - y0, x1 - x0)
        for o, cc in ((1, INK), (0, col)):
            for sg in (-1, 1):
                line2(img, x1 + o, y1 + o, x1 - 4 * math.cos(a + sg * 0.75) + o, y1 - 4 * math.sin(a + sg * 0.75) + o, cc)
        s += step

def accent(cx): return math.exp(-cx.beat_since / 0.09)
def seg_db(cx): return 4 * (cx.cyc + cx.ph)
def seg_bi(cx): return int(round((cx.u - cx.beat_since) / cx.beat))

# =====================================================================
# 구간별
# =====================================================================
def draw_real(cx):
    u, t = cx.u, cx.t
    loop_replay = cx.fi > 200      # 마지막 박(반복 이음새): 쉬는 처음 장면으로
    if loop_replay:
        st = rest_state(); anim = u
    else:
        st = flush_state(4.0 * u); anim = u * 1.6
    sh = SHOT['iso']; k = min(1.0, u / cx.seg_len)
    cam = Cam(*drift(sh, t, 0.6, 0.4)[:2], fov=sh[2])
    fr, img, wm = scene(cam, st, t=t, anim=anim)
    a = accent(cx); bi = seg_bi(cx)
    hx_, hy_ = P2(cam, (TX1 + 1.6, HAX[0], HAX[1] - 6.5))
    if loop_replay:
        # 손가락이 레버 위로 다가감(다음 프레임 = 첫 장면 누름)
        f = (u - (cx.seg_len - cx.beat)) / cx.beat
        _hand(img, hx_ + 4, hy_ - 18 + 12 * eo(f, 2))
        return img
    if u < 0.4: _hand(img, hx_ + 4, hy_ - 6 + 8 * eo(u / 0.12))
    if bi == 0: splash(img, hx_, hy_, 1 - a)
    elif bi == 1:
        x, y = P2(cam, (BX, st['W'], -6)); splash(img, x, y, 1 - a)
    elif bi == 2:
        x, y = proj_trap(cam, TC_L * 0.8); splash(img, x, y, 1 - a)
    else:
        x, y = P2(cam, (BX, st['W'], -6)); splash(img, x, y, 1 - a)
    # 6L 계량(탱크 옆 눈금)
    lx, ly0 = P2(cam, (TX0, LV_FULL, -TZ)); _, ly1 = P2(cam, (TX0, LV_LOW, -TZ))
    _, lyn = P2(cam, (TX0, st['LV'], -TZ))
    gone = (LV_FULL - st['LV']) * T_AREA / 1000.0
    ptext(img, f'{gone:.1f}L', 40, 182, hx('2ce8f5'), 15, box_=True, center=True, border=hx('124e89'))
    ptext(img, f'{u:.1f}초', 230, 182, hx('fee761'), 15, box_=True, center=True, border=hx('a8780e'))
    cx.tag_xy = None
    return img

HAND = ["..##....", "..##....", "..#####.", "####.##.", "#######.", ".######.", "..#####.", "...###.."]
def _hand(img, x, y):
    H, W = img.shape[:2]
    for j, r in enumerate(HAND):
        for i, ch in enumerate(r):
            for (dx, dy, c_) in ((1, 1, INK), (0, 0, WHT)):
                xx, yy = int(x) + i * 2 + dx, int(y) + j * 2 + dy
                if ch == '#' and 0 <= xx < W - 1 and 0 <= yy < H - 1: img[yy:yy + 2, xx:xx + 2] = c_

def draw_parts(cx):
    t = cx.t; db = seg_db(cx); bi = seg_bi(cx); a = accent(cx)
    st = rest_state()
    sh = SHOT['side']   # 각도가 달라(45°→정면) 구간 안에서 휙 돌지 않게, 처음부터 이 장면(이음은 공통 넘어가기)
    cam = Cam(*drift(sh, t, 0.4, 0.3)[:2], fov=sh[2])
    fr, img, wm = scene(cam, st, t=t, anim=t)
    sel = [(20, 21), (33, 34), (46, 47), (300,)][min(3, bi)]
    if bi < 3: outline_obj(img, fr, list(sel), hx('fee761'))
    # 이름표
    x, y = P2(cam, ((TX0 + TX1) / 2, 60, 0)); callout(img, '물탱크', 40, 176, x, y, hx('86c8f0') if bi != 0 else hx('fee761'))
    x, y = P2(cam, (FVX, 44.0, 0)); callout(img, '고무마개', 120, 176, x, y, hx('f6757a') if bi != 1 else hx('fee761'))
    x, y = P2(cam, (FX, st['float_y'] + 3, FZ)); callout(img, '부레', 30, 236, x, y, hx('feae34') if bi != 2 else hx('fee761'))
    x, y = proj_trap(cam, S_CREST + 6)
    callout(img, 'S자 배수로', 70, 404, x, y, hx('63c74d') if bi != 3 else hx('fee761'))
    if bi == 3:
        # 배수로 길을 따라 반짝이 점이 달림
        k = min(1.0, (cx.u - 3 * cx.beat) / (cx.beat * 0.8))
        x, y = proj_trap(cam, TC_L * k); star(img, x, y, 2 + 4 * a)
    # 박 강세
    pos = [P2(cam, ((TX0 + TX1) / 2, TY1, 0)), P2(cam, (FVX, 45.0, 0)), P2(cam, (FX, st['float_y'] + 6, FZ)), proj_trap(cam, S_CREST)][min(3, bi)]
    splash(img, pos[0], pos[1], 1 - a)
    cx.tag_xy = (8, 352)
    return img

def draw_flush(cx):
    """press / fill / siphon / gurgle: 같은 물내림을 1/2.5 속도로(누름부터 16박)."""
    sid = cx.seg['id']; t = cx.t
    base = {'press': 0, 'fill': 4, 'siphon': 8, 'gurgle': 12}[sid]
    db = seg_db(cx); tau = base + db; bi = seg_bi(cx); a = accent(cx)
    st = flush_state(tau)
    anim = tau * 0.25 * 2.0
    # 카메라: 탱크 → (아래로 따라감) → 배수로 확대
    if sid == 'press':
        # 0→2박 탱크로 천천히 다가가고, 2→4박 물 따라 배수로 쪽으로 천천히 내려감
        if db < 2.0: sh = cam_lerp(SHOT['side'], SHOT['tank'], cmv(cx, 0))
        else: sh = cam_lerp(SHOT['tank'], SHOT['trapw'], cmv(cx, 2))
    elif sid == 'fill':
        sh = SHOT['trap']   # 눈높이(0°) 장면: 각도가 달라 처음부터 이 장면
    elif sid == 'siphon':
        sh = SHOT['trap']
    else:
        sh = SHOT['trap']
    cam = Cam(*drift(sh, t, 0.15, 0.1)[:2], fov=sh[2])
    fr, img, wm = scene(cam, st, t=t, anim=anim)
    if sid == 'press':
        hx_, hy_ = P2(cam, (TX1 + 1.6, HAX[0], HAX[1] - 6.5))
        if db < 1.2: _hand(img, hx_ + 4, hy_ - 6 + 8 * eo(db / 0.3))
        if st['flap'] > 0.2:
            x0, y0 = P2(cam, (FVX, 50, 0)); x1, y1 = P2(cam, (FVX, 37, 0))
            chevrons(img, x0, y0, x1, y1, anim, WATER_HL, gap=8, size=3)
            x0, y0 = P2(cam, (-26, 37.5, 0)); x1, y1 = P2(cam, (-7, 37.5, 0))
            chevrons(img, x0, y0, x1, y1, anim, WATER_HL, gap=8, size=3)
        if bi == 0: splash(img, hx_, hy_, 1 - a)
        elif bi == 1:
            x, y = P2(cam, tuple(flap_edge(st))); splash(img, x, y, 1 - a); star(img, x, y, 2 + 5 * a)
        elif bi == 2:
            x, y = P2(cam, (-5.6, 36.5, 0)); splash(img, x, y, 1 - a)
        else:
            x, y = P2(cam, (15.0, 15.0, 0)); splash(img, x, y, 1 - a)
        if db >= 2.0:
            x, y = P2(cam, (-5.4, 36.6, 0)); callout(img, '테두리 구멍', 70, 188, x, y, hx('86c8f0'))
        if db >= 2.6:
            x, y = P2(cam, (16.5, 15.0, 0)); callout(img, '분사구', 214, 396, x, y, hx('2ce8f5'))
        cx.tag_xy = (8, 352)
    else:
        # 배수로 확대 화면 설명
        xj, yj = P2(cam, (16.0, 15.3, 0)); xi, yi = proj_trap(cam, 1.0)
        if st['jet'] > 0.2: chevrons(img, xj, yj, xi, yi, anim, WATER_HL, gap=7, size=3)
        if sid == 'fill':
            if st['spill'] > 0.05 and st['prime'] < 0.95: trap_chevrons(img, cam, anim, S_CREST - 2, TC_L, FOAM)
            x, y = proj_trap(cam, S_CREST); callout(img, '고개', x - 40, y - 26, x, y - 6, hx('fee761'))
            if bi == 0 or bi == 1:
                splash(img, x, y - 4, 1 - a)
            elif bi == 2:
                x2, y2 = proj_trap(cam, TC_L - 3); splash(img, x2, y2, 1 - a)
            else:
                x2, y2 = proj_trap(cam, S_CREST + 3); splash(img, x2, y2, 1 - a); star(img, x2, y2, 3 + 6 * a)
                xr, yr = proj_trap(cam, (S_CREST + TC_L) / 2); ptext(img, '꽉!', xr + 30, yr - 10, hx('fee761'), 15, box_=True, center=True)
        elif sid == 'siphon':
            trap_chevrons(img, cam, anim, 0, TC_L)
            # 떨어지는 물기둥(아래 화살표) + 그릇 물을 당기는 화살표
            xa, ya = proj_trap(cam, S_CREST + 8); xb, yb = proj_trap(cam, TC_L - 6)
            for o in (-2, -1, 0, 1, 2):
                arrow2(img, xa + o + 1, ya + 1, xa + o + 1, yb + 1, INK, 7, 1)
            for o in (-1, 0, 1):
                arrow2(img, xa + o, ya, xa + o, yb, WHT, 7, 1)
            ptext(img, '물기둥 무게', xa + 30, (ya + yb) / 2 + 30, WHT, 11, box_=True, center=True)
            xw, yw = P2(cam, (BX + 6, st['W'] - 1.5, 0)); xi2, yi2 = proj_trap(cam, 3.0)
            thick_arrow(img, xw, yw, xi2 + 8, yi2 - 4, hx('fee761'), 6)
            ptext(img, '당김!', xw, yw - 18, hx('fee761'), 12, box_=True, center=True)
            # 그릇 물 높이 눈금
            _level_meter(img, cam, st['W'])
            if db >= 2.0 and bi == 2:
                x, y = P2(cam, (-24.3, 40.0, 0))
            spots = [proj_trap(cam, TC_L - 4), P2(cam, (BX, st['W'], 0)), proj_trap(cam, S_CREST), P2(cam, (BX + 4, st['W'], 0))]
            x, y = spots[min(3, bi)]; splash(img, x, y, 1 - a)
        else:   # gurgle
            if st['siphon']: trap_chevrons(img, cam, anim, 0, TC_L, FOAM)
            xi2, yi2 = proj_trap(cam, 0.5)
            if st['bubbles'] > 0.1:
                ptext(img, '꾸르륵!', 196, 208 - 3 * a, WHT, 15, box_=True, center=True, border=hx('5a6988'))
                for i in range(3):
                    ph = (cx.u / cx.beat + i * 0.33) % 1.0
                    star(img, xi2 + 16 + 10 * i, yi2 - 18 - 20 * ph, 1 + 2 * (1 - ph), WHT)
                xa, ya = P2(cam, (BX + 4, st['W'] + 6, 0)); thick_arrow(img, xa, ya, xi2 + 6, yi2 - 4, WHT, 5)
                ptext(img, '공기', xa + 14, ya - 4, WHT, 11, box_=True, center=True)
            if db >= 2.0:
                xr, yr = proj_trap(cam, (S_CREST + TC_L) / 2)
                ptext(img, '사이펀 끊김', xr + 46, yr, hx('f6757a'), 11, box_=True, center=True)
            _level_meter(img, cam, st['W'])
            spots = [proj_trap(cam, 1.0), proj_trap(cam, 6.0), proj_trap(cam, S_CREST), P2(cam, (BX, st['W'], 0))]
            x, y = spots[min(3, bi)]; splash(img, x, y, 1 - a, col=FOAM)
        cx.tag_xy = (8, 362)
    return img

def _level_meter(img, cam, W):
    """그릇 오른쪽 물 높이 눈금: 평소 높이(W0)와 입구 천장(DIP)."""
    xr, y0 = P2(cam, (BX + BS * basin_r(W0) + 2.0, W0, 0)); _, yd = P2(cam, (0, DIP, 0)); _, yw = P2(cam, (0, W, 0))
    x = min(250, xr + 4)
    for y in range(int(min(y0, yw)) - 2, int(yd) + 3):
        img[y, int(x)] = hx('5a6988')
    for (yy, col) in ((y0, hx('c0cbdc')), (yd, hx('f6757a'))):
        img[int(yy), int(x) - 3:int(x) + 4] = col
    img[int(yw) - 1:int(yw) + 2, int(x) - 4:int(x) + 5] = WATER_HL

def draw_refill(cx):
    t = cx.t; db = seg_db(cx); bi = seg_bi(cx); a = accent(cx)
    st = refill_state(db)
    sh = SHOT['refill']   # 각도가 달라 처음부터 이 장면(이음은 공통 넘어가기)
    cam = Cam(*drift(sh, t, 0.3, 0.2)[:2], fov=sh[2])
    fr, img, wm = scene(cam, st, t=t, anim=db * 0.8)
    xf, yf = P2(cam, (FX, st['float_y'] + 3.0, FZ))
    # 부레 오르내림 화살표, 밸브 열림/잠김
    if st['valve']:
        thick_arrow(img, xf - 22, yf + 8, xf - 22, yf - 8, hx('feae34'), 5)
        ptext(img, '열림', xf - 22, yf + 14, hx('63c74d'), 11, box_=True, center=True)
    else:
        ptext(img, '잠김', xf - 22, yf - 4, hx('f6757a'), 12, box_=True, center=True)
        check(img, xf, yf - 22)
    # 보충관 → 그릇
    x0, y0 = P2(cam, (OFX, 70, 0)); x1, y1 = P2(cam, (OFX, 38, 0))
    if st['refill'] > 0.3: chevrons(img, x0, y0, x1, y1, db * 0.8, WATER_HL, gap=9, size=3)
    x, y = P2(cam, (OFX, 72.5, 0)); callout(img, '보충관', 210, 182, x, y, hx('86c8f0'))
    # 탱크 수위계(L)
    vol = (st['LV'] - LV_LOW) * T_AREA / 1000.0
    ptext(img, f'+{vol:.1f}L', 46, 182, hx('2ce8f5'), 15, box_=True, center=True, border=hx('124e89'))
    sec = REFILL_S * min(1.0, db / 4.0)
    ptext(img, f'{sec:.0f}초', 46, 210, hx('fee761'), 11, box_=True, center=True)
    spots = [(xf, yf + 10), P2(cam, (FX, LV_LOW + 4, FZ)), P2(cam, (OFX, 50, 0)), (xf, yf - 6)]
    x, y = spots[min(3, bi)]
    splash(img, x, y, 1 - a);
    if bi == 3: star(img, xf, yf - 8, 3 + 7 * a)
    cx.tag_xy = (8, 362)
    return img

def gas_points(fr, cam, anim, blocked_y):
    """하수 냄새(초록 점): 배수관에서 올라와 물막이 앞에서 멈춤."""
    img = fr.col
    for i in range(22):
        ph = (anim * 0.35 + hash01(i, 7)) % 1.0
        s = TC_L - ph * (TC_L - S_CREST + 3.0)
        k = min(int(np.searchsorted(TC_S, s)), len(TC_PTS) - 1)
        v = (hash01(i, 9) - 0.5) * 2 * (R_TRAP - 0.6)
        p = TC_PTS[k] + TC_N[k] * v
        if s < S_CREST + 1.5:
            p = np.array([p[0], max(p[1], blocked_y + 0.6)])
        wob = 0.4 * math.sin(anim * 6 + i)
        x, y = P2(cam, (p[0] + wob, p[1], 0.0))
        c_ = hx('63c74d') if i % 3 else hx('3e8948')
        img[int(y):int(y) + 2, int(x):int(x) + 2] = c_
    # 배수관 아래에서 올라오는 것
    for i in range(10):
        ph = (anim * 0.5 + hash01(i, 11)) % 1.0
        x, y = P2(cam, (DRAIN_X + (hash01(i, 12) - 0.5) * 6, -12 + 12 * ph, 0))
        img[int(y):int(y) + 2, int(x):int(x) + 2] = hx('63c74d')

def draw_seal(cx):
    t = cx.t; db = seg_db(cx); bi = seg_bi(cx); a = accent(cx)
    st = rest_state()
    sh = SHOT['seal']   # 각도가 달라 처음부터 이 장면(이음은 공통 넘어가기)
    cam = Cam(*drift(sh, t, 0.12, 0.1)[:2], fov=sh[2])
    fr, img, wm = scene(cam, st, t=t, anim=db * 0.3)
    gas_points(fr, cam, db, W0)
    # 막힘 표시: 고개 쪽 물 위에서 냄새가 멈춤
    xc, yc = proj_trap(cam, S_CREST + 1.0)
    if a > 0.15 or bi in (1, 3):
        redx(img, xc + 2, yc - 12, 3 + int(2 * a))
    # 물막이 깊이 자: 물 높이(W0) ↔ 입구 천장(DIP)
    xl, yw = P2(cam, (-2.0, W0, 0)); _, yd = P2(cam, (-2.0, DIP, 0))
    xm = xl + 2
    for y in range(int(yw), int(yd) + 1): img[y, int(xm)] = hx('fee761'); img[y, int(xm) + 1] = INK
    img[int(yw), int(xm) - 4:int(xm) + 5] = hx('fee761'); img[int(yd), int(xm) - 4:int(xm) + 5] = hx('fee761')
    ptext(img, f'약 {SEAL:.0f}cm', xm + 26, (yw + yd) / 2 - 6, hx('fee761'), 12, box_=True, center=True)
    x, y = P2(cam, (DRAIN_X, -3.0, 0)); callout(img, '하수 냄새', 214, 396, x + 6, y, hx('63c74d'))
    xi, yi = proj_trap(cam, 11.0)
    callout(img, '물막이', xi + 60, yi + 40, xi, yi, hx('2ce8f5'))
    spots = [proj_trap(cam, 3.0), (xc, yc - 10), (xm, (yw + yd) / 2), (xc, yc - 10)]
    x, y = spots[min(3, bi)]; splash(img, x, y, 1 - a)
    cx.tag_xy = (8, 380)
    return img

def bucket_meshes(tilt, x, y):
    ms = []
    Mb = chain(T(x, y, 0), Rz(tilt))
    bowl_ = [(0.0, -4.5), (5.5, -4.5), (7.5, -2.5), (8.5, 1.0), (8.8, 4.5), (8.2, 4.5), (7.9, 1.2), (7.0, -1.8), (5.2, -3.8), (0.0, -3.8)]
    ms.append(lathe(bowl_, 20, 'bucket', oid=600, close=False).xf(Mb))
    ms.append(box(16.0, 1.6, 2.2, 'bucket', oid=601).xf(chain(Mb, T(15.0, 2.5, 0), Rz(0.25))))
    return ms

def draw_pour(cx):
    t = cx.t; db = seg_db(cx); bi = seg_bi(cx); a = accent(cx)
    sh = SHOT['pour']; cam = Cam(*drift(sh, t, 0.3, 0.2)[:2], fov=sh[2])
    if db < 2.0:
        # 천천히: 가는 물줄기, 물 높이 거의 그대로, 고개 넘쳐 졸졸
        st = rest_state(); st['W'] = W0 + 0.35 * eo(db / 0.4); st['spill'] = 0.12 * eo(db / 0.4)
        st['pour'] = 1.0; st['pour_w'] = 0.6; tilt = 0.75
    else:
        f = db - 2.0
        tau = 4.4 + f * 2.2          # 한 번에 부으면 넘침→꽉 참→사이펀
        st = flush_state(tau); st['rim'] = 0.0; st['jet'] = 0.0; st['LV'] = LV_FULL; st['flap'] = 0.0; st['handle'] = 0.0
        st['valve'] = False; st['float_y'] = LV_FULL - 4.0
        st['pour'] = 1.0 if f < 0.9 else 0.0; st['pour_w'] = 4.2; tilt = 0.75 + 0.9 * eo(f / 0.3)
    bx_, by_ = 20.0, 58.0
    lx = -8.8 * math.cos(tilt) - 4.5 * math.sin(tilt); ly = -8.8 * math.sin(tilt) + 4.5 * math.cos(tilt)
    st['pour_x'] = bx_ + lx + st['pour_w'] * 0.3; st['pour_top'] = by_ + ly
    fr, img, wm = scene(cam, st, extra=bucket_meshes(tilt, bx_, by_), t=t, anim=db * 0.6)
    _level_meter(img, cam, st['W'])
    if db < 2.0:
        x, y = proj_trap(cam, S_CREST + 5); ptext(img, '졸졸…', x + 34, y + 10, FOAM, 11, box_=True, center=True)
        if db > 0.8:
            xw, yw = P2(cam, (BX + 8, W0 + 4, 0)); redx(img, xw, yw, 4 + int(2 * a))
            ptext(img, '안 빠짐', xw + 34, yw - 6, hx('f6757a'), 12, box_=True, center=True)
    else:
        if st['siphon']: trap_chevrons(img, cam, db, 0, TC_L)
        if db > 3.0:
            xw, yw = P2(cam, (BX + 8, W0 + 4, 0)); check(img, xw, yw)
            ptext(img, '사이펀!', xw + 34, yw - 6, hx('63c74d'), 12, box_=True, center=True)
    spots = [P2(cam, (st['pour_x'], st['W'], 0)), proj_trap(cam, S_CREST + 2), P2(cam, (st['pour_x'], st['W'], 0)), proj_trap(cam, TC_L - 4)]
    x, y = spots[min(3, bi)]; splash(img, x, y, 1 - a)
    cx.tag_xy = None
    return img

CUBE = 10.0
def cube_meshes(db):
    ms = []
    old = [(i % 2, (i // 2) % 2, i // 4) for i in range(13)]
    new = [(i % 2, (i // 2) % 2, i // 4) for i in range(6)]
    for k, (ix, iz, iy) in enumerate(old):
        appear = 0.0 + k * 0.05
        f = eo((db - appear) / 0.25, 2.0)
        if f <= 0: continue
        yy = iy * CUBE + CUBE / 2 + (1 - f) * 30
        ms.append(box(CUBE - 0.6, CUBE - 0.6, CUBE - 0.6, 'cubeo', oid=700 + k).xf(T(46 + ix * CUBE, yy, -30 + iz * CUBE)))
    for k, (ix, iz, iy) in enumerate(new):
        appear = 1.0 + k * 0.06
        f = eo((db - appear) / 0.25, 2.0)
        if f <= 0: continue
        yy = iy * CUBE + CUBE / 2 + (1 - f) * 30
        ms.append(box(CUBE - 0.6, CUBE - 0.6, CUBE - 0.6, 'cube', oid=720 + k).xf(T(52 + ix * CUBE, yy, 4 + iz * CUBE)))
    return ms

def draw_water(cx):
    t = cx.t; db = seg_db(cx); bi = seg_bi(cx); a = accent(cx)
    st = rest_state()
    sh = SHOT['cubes']   # 각도가 달라 처음부터 이 장면(이음은 공통 넘어가기)
    cam = Cam(*drift(sh, t, 0.5, 0.3)[:2], fov=sh[2])
    fr, img, wm = scene(cam, st, extra=cube_meshes(db), t=t, anim=t)
    xo, yo = P2(cam, (56, 50, -20)); xn, yn = P2(cam, (62, 30, 14))
    if db > 0.3: ptext(img, '옛날 13L', xo, yo - 14, hx('f6757a'), 12, box_=True, center=True)
    if db > 1.3: ptext(img, '요즘 6L', xn + 8, yn - 22, hx('2ce8f5'), 12, box_=True, center=True)
    if db > 2.0:
        ptext(img, '-54%', 214, 188, hx('63c74d'), 15, box_=True, center=True)
    if db > 3.0:
        ptext(img, '집 물의 약 30%', 70, 188, hx('fee761'), 12, box_=True, center=True)
    spots = [(xo, yo), (xn, yn), (214, 196), (70, 196)]
    x, y = spots[min(3, bi)]; splash(img, x, y, 1 - a)
    cx.tag_xy = None
    return img

def draw_end(cx):
    t = cx.t; db = seg_db(cx); bi = seg_bi(cx); a = accent(cx)
    st = rest_state()
    sh = cam_lerp(SHOT['cubes'], SHOT['iso'], cmv(cx, 0))   # 2박 동안 천천히 첫 장면 구도로 빠짐
    cam = Cam(*drift(sh, t, 0.6, 0.4)[:2], fov=sh[2])
    fr, img, wm = scene(cam, st, t=t, anim=t * 0.5)
    hx_, hy_ = P2(cam, (TX1 + 1.6, HAX[0], HAX[1] - 6.5))
    if a > 0.2: star(img, hx_, hy_, 2 + 4 * a)
    cx.tag_xy = None
    return img

def draw3(cx):
    sid = cx.seg['id']
    if sid == 'real': return draw_real(cx)
    if sid == 'parts': return draw_parts(cx)
    if sid in ('press', 'fill', 'siphon', 'gurgle'): return draw_flush(cx)
    if sid == 'refill': return draw_refill(cx)
    if sid == 'seal': return draw_seal(cx)
    if sid == 'pour': return draw_pour(cx)
    if sid == 'water': return draw_water(cx)
    return draw_end(cx)
