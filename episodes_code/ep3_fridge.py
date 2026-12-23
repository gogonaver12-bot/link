"""냉장고 편(2세대, 3D 도트). 2도어(위 냉동실) 냉장고 절개도. 단위 1 = 1cm, 실제 비율(근사):
  몸통 60 x 170 x 58cm + 문 6cm, 벽 단열재(노란 우레탄 폼) 5cm, 냉동실 안쪽 50 x 45cm, 아래 뒤 기계실 60 x 22 x 20cm
  압축기: 검은 밀폐형 통 지름 15cm · 높이 17.6cm, 실린더 안지름 2.2cm · 행정 2.26cm(배기량 8.59cc, Embraco EM R600a급)
  응축기(뒷면): 관 15줄 x 48cm(8cm 간격) + 철사, 모세관 안지름 약 0.7mm, 증발기: 냉동실 뒤 핀 달린 관 5줄 + 팬
  냉매 R600a(이소부탄): 증발 -25°C에서 0.58bar(대기압의 절반 쯤) — Danfoss 응용 노트
비트: beats/s-fridge 72bpm 11마디(박 0.833초, 원래 92bpm을 느리게). CYCLE_BEATS=1: 피스톤 한 번 = 1박.
느린 화면: 1박(0.833초) / (60/3,500rpm = 0.0171초) = 약 49배 → '1/49 속도'(dp_core가 자동 계산)."""
import numpy as np, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import *
from PIL import Image, ImageDraw, ImageFont

ENGINE3 = True
SCENE_Y = 114
RPM = 3500                       # 60Hz 2극 유도 전동기(동기 3,600rpm, 미끄럼 약 3%)
REAL_PERIOD = 60 / RPM           # 피스톤 한 번 = 1/58초
CYCLE_BEATS = 1
BPM = 72                         # beats/s-fridge
BEAT = 60 / BPM
VIB_PER_BEAT = round(BEAT / REAL_PERIOD)   # 실제 속도 화면: 1박 동안 피스톤 49번(정수라 1박 고리가 이어짐)
LOOP_MODE = 'cycle'              # 첫 구간(실제 속도)은 1박 주기로 되풀이 → 끝 1박이 같은 위상으로 이어짐
NEXT_TEXT = '다음 원리: 하드디스크는 사진을 어디에 새길까?'
FPS = 30

TC = {'comp': (40, 44, 60), 'cond': (190, 60, 50), 'cap': (200, 130, 30), 'evap': (20, 120, 190),
      'hot': (200, 70, 40), 'cold': (18, 110, 180), 'gas': (104, 56, 108), 'ok': (62, 137, 72)}
SEGMENTS = [
    dict(id='real', bars=1, label='실제 속도', sub='압축기 3,500rpm · 냉장고 절개도',
         caps=[(0, '영하 25도에', '끓는 액체?', 'A liquid that boils at -25°C?'),
               (2, '냉장고 속', '차가움의 정체', 'Where does the cold come from?')]),
    dict(id='parts', bars=1, label='구조', sub='옆면을 잘라 본 모습 · 실제 비율',
         caps=[(0, '부품은 딱 넷', '한 바퀴 도는 관', 'Four parts, one closed loop')],
         tags=[(0, 1, '1 압축기|COMPRESSOR', TC['comp']), (1, 2, '2 응축기|CONDENSER', TC['cond']),
               (2, 3, '3 모세관|CAPILLARY TUBE', TC['cap']), (3, 4, '4 증발기|EVAPORATOR', TC['evap'])]),
    dict(id='comp', bars=1, sub='압축기 절개 · 1박 = 피스톤 1번',
         caps=[(0, '압축기가 꾹!', '기체를 짜낸다', 'The compressor squeezes the gas'),
               (2, '눌린 기체는', '뜨겁고 압력↑', 'Squeezed gas gets hot')],
         tags=[(0, 2, '흡입 → 압축|SUCTION → SQUEEZE', TC['gas']), (2, 4, '뜨거운 기체|HOT GAS OUT', TC['hot'])]),
    dict(id='cond', bars=2, label='응축기', sub='냉장고 뒷면 · 꼬불꼬불 관',
         caps=[(0, '뒷면 꼬불 관이', '열을 방에 버린다', 'The back coil dumps heat'),
               (4, '열을 잃은 기체는', '액체로 변한다', 'The gas condenses to liquid')],
         tags=[(0, 4, '열 방출|HEAT OUT', TC['hot']), (4, 8, '기체 → 액체|GAS → LIQUID', TC['cap'])]),
    dict(id='cap', bars=1, label='모세관', sub='안지름 약 0.7mm · 아주 가는 관',
         caps=[(0, '아주 가는 관에서', '압력이 뚝!', 'Pressure drops in a thin tube'),
               (2, '압력 0.58bar', '대기압의 절반쯤', 'About half of air pressure')],
         tags=[(0, 4, '팽창|EXPANSION', TC['cap'])]),
    dict(id='evap', bars=2, label='증발기', sub='냉동실 뒤 · 핀 달린 관 + 팬',
         caps=[(0, '압력이 낮으면', '영하 25도에 끓음', 'Low pressure: boils at -25°C'),
               (3, '끓으면서 음식의', '열을 빼앗는다', 'Boiling soaks up the heat'),
               (6, '냉매는 이소부탄', 'R600a 가스', 'Isobutane, R600a')],
         tags=[(0, 3, '증발|BOILING', TC['evap']), (3, 6, '열 흡수|HEAT IN', TC['cold']), (6, 8, 'R600a|ISOBUTANE', TC['gas'])]),
    dict(id='twist', bars=2, label='반전!', sub='열이 가는 길 · 뒤에서 본 모습',
         caps=[(0, '냉장고는 차가움을', '만들지 않는다', 'A fridge makes no cold'),
               (4, '열을 밖으로 옮길 뿐', '그래서 뒤가 따뜻', 'It moves heat out the back')],
         tags=[(0, 4, '음식의 열 →|FOOD HEAT →', TC['cold']), (4, 8, '→ 방으로|→ INTO THE ROOM', TC['hot'])]),
    dict(id='end', bars=1, label='원리 #28', sub='집 속 · 비트 머신'),
]
# 소리 성격: 압축기 '웅'(buzz) + 관 속 '쉭'(hiss) + 끓는 '톡톡'(tick) + 열 '휙'(whoosh). 사이클 1박: 위상 0 = 박
SFX = {
    'real': [(0.0, 'buzz', 1.0), (0.0, 'clunk', 0.45), (0.5, 'tick', 0.35)],
    'parts': [(0.0, 'click', 0.85), (0.0, 'buzz', 0.4)],
    'comp': [(0.0, 'clunk', 0.9), (0.0, 'buzz', 0.6), (0.55, 'hiss', 0.35)],
    'cond': [(0.0, 'whoosh', 0.8), (0.0, 'tick', 0.45)],
    'cap': [(0.0, 'hiss', 0.9), (0.0, 'click', 0.5)],
    'evap': [(0.0, 'tick', 1.0), (0.0, 'hiss', 0.3), (0.33, 'tick', 0.45), (0.66, 'tick', 0.45)],
    'twist': [(0.0, 'whoosh', 0.7), (0.0, 'clunk', 0.5)],
    'end': [(0.0, 'buzz', 0.5), (0.0, 'click', 0.5)],
}

# =====================================================================
# 재료
# =====================================================================
M = dict(MATS)
M.update({
    'body':  ramp('3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'e8eef6', 'ffffff'),    # 흰 몸통
    'liner': ramp('5a6988', '8b9bb4', 'c0cbdc', 'dfe6f0', 'f2f6fa', 'ffffff'),    # 안쪽 흰 플라스틱
    'foam':  ramp('733e39', 'b86f50', 'e4a672', 'feae34', 'fee761', 'fff4b0'),    # 우레탄 단열재(노랑) 단면
    'back':  ramp('101016', '181425', '262b44', '3a4466', '5a6988', '8b9bb4'),    # 뒷판·기계실(진회색)
    'comp':  ramp('08080c', '101016', '181425', '262b44', '3a4466', '5a6988'),    # 압축기 통(검정)
    'coil':  ramp('08080c', '101016', '181425', '262b44', '3a4466', '5a6988'),
    'gask':  ramp('08080c', '101016', '181425', '22222a', '30303a', '50505c'),
    'glass': ramp('124e89', '2f6db8', '0099db', '86c8f0', 'b4dcff', 'ffffff'),
    'fin':   ramp('3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'e8eef6', 'ffffff'),
    'frost': ramp('5a6988', '8b9bb4', 'c0cbdc', 'e8eef6', 'f6fbff', 'ffffff'),
    'milk':  ramp('5a6988', '8b9bb4', 'c0cbdc', 'e8eef6', 'f6fbff', 'ffffff'),
    'apple': ramp('3e2731', '68182a', 'a22633', 'e43b44', 'f6757a', 'ffb49a'),
    'leaf':  ramp('0a2010', '193c3e', '265c42', '3e8948', '63c74d', 'a8f0a0'),
    'bottle': ramp('0a2010', '193c3e', '265c42', '3e8948', '63c74d', 'a8f0a0'),
    'ice':   ramp('124e89', '2f6db8', '0099db', '86c8f0', 'b4dcff', 'ffffff'),
    'pink':  ramp('3e2731', '68386c', 'b55088', 'f6757a', 'e8b796', 'fff0e8'),
    'kim':   ramp('3e2731', '733e39', 'be4a2f', 'd77643', 'e4a672', 'ead4aa'),
    'lam':   ramp('14181f', '20252f', '30363f', '444b58', '5e6676', '8c95a6'),
    'capm':  ramp('5a3a3a', 'a07860', 'e8d2b0', 'e8b796', 'fbf3e2', 'ffffff'),
    'tilew': ramp('141b34', '1a2442', '222e54', '2a3860', '3a4466', '5a6988'),
    'tilef': ramp('100c10', '1a120e', '2c1e18', '3e2731', '4a3030', '5a3a3a'),
    'gasp':  ramp('262b44', '3a4466', '68386c', 'b55088', 'e8b796', 'fff0e8'),
})
M['_shiny'] = set(MATS['_shiny']) | {'glass', 'body', 'comp'}
BG = hx('070a16')

# =====================================================================
# 치수(cm)
# =====================================================================
X0, X1, Y0, Y1, Z0, ZF = -30.0, 30.0, 3.0, 170.0, -31.0, 27.0
ZD = 33.0                                          # 문 바깥면
TI = 5.0                                           # 단열 두께
IX0, IX1, IZB = X0 + TI, X1 - TI, Z0 + TI          # 안쪽 벽(x ±25), 뒤 안벽 z=-26
FY0, FY1 = 120.0, 165.0                            # 냉동실 안쪽 y
MY0, MY1 = 110.0, 120.0                            # 칸막이
RY0 = 10.0                                         # 냉장실 바닥(앞쪽)
MC_Y1, MC_Z1 = 25.0, -11.0                         # 기계실: y 3~25, z -31~-11
CPX, CPY, CPZ = 6.0, 4.5, -21.0                    # 압축기 바닥 중심
CR = 7.5                                           # 압축기 통 반지름
CUT = 18.0                                         # 옆 절개 x
CDZ = -33.6                                        # 응축기 관 z
EVZ = -20.6                                        # 증발기 관(앞면 표시) z
U = 0.01
SCL = Sc(U)
LIGHT2 = np.array([0.35, 0.75, 0.55]); LIGHT2 = LIGHT2 / np.linalg.norm(LIGHT2)
LIGHTB = np.array([0.45, 0.75, -0.5]); LIGHTB = LIGHTB / np.linalg.norm(LIGHTB)

def eo(f, p=2.2):
    f = min(1.0, max(0.0, f)); return 1 - (1 - f) ** p
def sm(f):
    f = min(1.0, max(0.0, f)); return f * f * (3 - 2 * f)
def bx(x0, x1, y0, y1, z0, z1, mat, **kw):
    return box(x1 - x0, y1 - y0, z1 - z0, mat, **kw).xf(T((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
def cylx(r, x0, x1, y, z, mat, n=8, **kw):
    return cyl(r, x1 - x0, n, mat, y0=0.0, **kw).xf(chain(T(x0, y, z), Rz(-math.pi / 2)))
def cylz(r, z0, z1, x, y, mat, n=10, **kw):
    return cyl(r, z1 - z0, n, mat, y0=0.0, **kw).xf(chain(T(x, y, z0), Rx(math.pi / 2)))

CLIPS = {'side': [((1.0, 0.0, 0.0), CUT * U)], 'front': [((0.0, 0.0, 1.0), 19.0 * U)],
         'comp': [((1.0, 0.0, 0.0), CPX * U)]}

# ---------- 무늬 ----------
def fin_pat(Pw):
    x = Pw[:, 0] / U
    return np.where(((x + 40) % 1.4) < 0.5, -2, 0)
def tiles_wall(Pw):
    x = Pw[:, 0] / U; y = Pw[:, 1] / U
    g = (np.abs(((x / 15) + 0.5) % 1 - 0.5) < 0.035) | (np.abs(((y / 15) + 0.5) % 1 - 0.5) < 0.035)
    return np.where(g, -2, -1)
def tiles_floor(Pw):
    x = Pw[:, 0] / U; z = Pw[:, 2] / U
    g = (np.abs(((x / 30) + 0.5) % 1 - 0.5) < 0.03) | (np.abs(((z / 30) + 0.5) % 1 - 0.5) < 0.03)
    return np.where(g, -1, 0)
def door_pat(Pw):
    y = Pw[:, 1] / U
    return np.where(np.abs(y - 113.0) < 0.6, -3, 0)
def milk_pat(Pw):
    y = Pw[:, 1] / U
    return np.where(((y % 30) > 6) & ((y % 30) < 11), -3, 0)

# =====================================================================
# 냉매 길(관): (이름, 점들) — 압축기 → 응축기 → 건조기 → 모세관 → 증발기 → 흡입관 → 압축기
# =====================================================================
COND_Y = [150.0 - 8.0 * i for i in range(15)]
EVAP_Y = [147.0, 142.0, 137.0, 132.0, 127.0]
def build_path():
    dis = [(CPX, 18.0, CPZ - CR), (CPX, 18.0, CDZ), (27.0, 18.0, CDZ), (27.0, 150.0, CDZ), (24.0, 150.0, CDZ)]
    cond = [(24.0, 150.0, CDZ)]
    for i, y in enumerate(COND_Y):
        xa, xb = (24.0, -24.0) if i % 2 == 0 else (-24.0, 24.0)
        if i > 0: cond.append((xa, y, CDZ))
        cond.append((xb, y, CDZ))
    liq = [(-24.0, 38.0, CDZ), (-24.0, 26.0, CDZ)]
    cap = [(-24.0, 26.0, CDZ), (-25.6, 28.0, -32.6), (-25.6, 136.0, -32.6), (-25.6, 147.0, -27.0), (-20.0, 147.0, EVZ)]
    ev = [(-20.0, 147.0, EVZ)]
    for i, y in enumerate(EVAP_Y):
        xa, xb = (-20.0, 20.0) if i % 2 == 0 else (20.0, -20.0)
        if i > 0: ev.append((xa, y, EVZ))
        ev.append((xb, y, EVZ))
    suc = [(20.0, 127.0, EVZ), (20.0, 124.0, -32.6), (-27.2, 124.0, -32.6), (-27.2, 20.0, -32.6), (-27.2, 12.0, -24.0), (CPX - CR, 12.0, CPZ)]
    return [('dis', dis), ('cond', cond), ('liq', liq), ('cap', cap), ('evap', ev), ('suc', suc)]
PIECES = build_path()

def _resample(pieces, step):
    out = []
    for name, P in pieces:
        P = np.asarray(P, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        out.append((name, P, L))
    return out
RS = _resample(PIECES, 1.0)
TOTAL = sum(L[-1] for _, _, L in RS)

def path_at(s):
    """s(cm, 0~TOTAL) → (점, 조각 이름, 조각 안 비율)."""
    s = s % TOTAL
    for name, P, L in RS:
        if s <= L[-1]:
            i = min(len(L) - 2, int(np.searchsorted(L, s, side='right') - 1)); i = max(0, i)
            k = (s - L[i]) / max(1e-9, L[i + 1] - L[i])
            return P[i] * (1 - k) + P[i + 1] * k, name, s / max(1e-9, L[-1])
        s -= L[-1]
    name, P, L = RS[-1]; return P[-1], name, 1.0

RED, ORA, YLW, CYA, BLU, LBL = hx('e43b44'), hx('f77622'), hx('feae34'), hx('2ce8f5'), hx('0099db'), hx('86c8f0')
def state_col(name, f):
    """(색, 액체?) — 뜨거운 기체 빨강, 식은 액체 노랑, 차가운 액체+거품 하늘, 차가운 기체 연파랑."""
    if name == 'dis': return RED, False
    if name == 'cond':
        if f < 0.3: return RED, False
        if f < 0.6: return ORA, f > 0.45
        return YLW, True
    if name == 'liq': return YLW, True
    if name == 'cap': return (YLW, True) if f < 0.45 else (CYA, True)
    if name == 'evap': return (CYA, True) if f < 0.55 else (BLU, False)
    return LBL, False
PIPE_DARK = {'dis': hx('a22633'), 'cond': hx('3a4466'), 'liq': hx('be4a2f'), 'cap': hx('d77643'), 'evap': hx('124e89'), 'suc': hx('2f6db8')}

# =====================================================================
# 정적 모양
# =====================================================================
_ST = {}
def cabinet():
    ms = []
    # 바깥 벽(흰 몸통): 단열재 포함 두께 5cm. 단면은 노란 폼
    ms += [bx(X0, IX0, Y0, Y1, Z0, ZF, 'body', oid=10), bx(IX1, X1, Y0, Y1, Z0, ZF, 'body', oid=11),
           bx(IX0, IX1, FY1, Y1, Z0, ZF, 'body', oid=12),
           bx(IX0, IX1, 30.0, FY1, Z0, IZB, 'back', oid=13),                    # 뒷벽(바깥 진회색 철판 + 폼)
           bx(IX0, IX1, MY0, MY1, IZB, ZF, 'liner', oid=14),                    # 칸막이
           bx(IX0, IX1, Y0, RY0, -6.0, ZF, 'body', oid=15),                     # 앞 바닥
           bx(IX0, IX1, MC_Y1, 30.0, Z0, -6.0, 'liner', oid=16),                # 기계실 위 계단
           bx(IX0, IX1, Y0, 30.0, MC_Z1, -6.0, 'liner', oid=17)]                # 기계실 앞 칸
    # 안쪽 흰 라이너(얇은 판, 단면 띠가 흰색으로 보이게)
    ms += [bx(IX0, IX0 + 0.4, RY0, FY1, IZB, ZF, 'liner', oid=18, outline=False),
           bx(IX0, IX1, 30.0, FY1, IZB, IZB + 0.4, 'liner', oid=19, outline=False)]
    # 문 두 짝(앞 6cm) + 손잡이 + 고무 패킹
    ms += [bx(X0, X1, MY0 + 3.5, Y1, ZF + 0.4, ZD, 'body', oid=20), bx(X0, X1, Y0, MY0 + 2.5, ZF + 0.4, ZD, 'body', oid=21)]
    ms += [bx(X0 + 2.5, X0 + 4.5, 128.0, 160.0, ZD, ZD + 2.5, 'alu2', oid=22), bx(X0 + 2.5, X0 + 4.5, 70.0, 108.0, ZD, ZD + 2.5, 'alu2', oid=22)]
    ms += [bx(IX0 - 1, IX1 + 1, MY0 + 3.5, Y1 - 1, ZF, ZF + 0.4, 'gask', oid=23, outline=False),
           bx(IX0 - 1, IX1 + 1, Y0 + 1, MY0 + 2.5, ZF, ZF + 0.4, 'gask', oid=23, outline=False)]
    # 문 안쪽 칸(냉장실 문 3칸, 냉동실 1칸)
    for i, y in enumerate((24.0, 52.0, 80.0, 124.0)):
        ms += [bx(IX0 + 1, IX1 - 1, y, y + 1.0, 20.5, ZF, 'liner', oid=30), bx(IX0 + 1, IX1 - 1, y, y + 7.0, 20.0, 20.8, 'glass', oid=31, outline=False)]
    # 선반(유리) + 야채칸
    for y in (40.0, 63.0, 86.0):
        ms.append(bx(IX0, IX1, y, y + 0.7, IZB, 19.5, 'glass', oid=40))
    ms += [bx(IX0 + 1, IX1 - 1, 29.0, 29.6, -6.0, 19.0, 'glass', oid=42), bx(IX0 + 1, IX1 - 1, RY0, 29.0, 18.4, 19.0, 'glass', oid=43, outline=False)]
    return ms

def food():
    ms = []
    # 냉장실: 김치통, 사과 둘, 케이크 상자, 우유·병(문), 양배추(야채칸)
    ms += [bx(-21.0, -5.0, 40.7, 53.0, -22.0, -2.0, 'kim', oid=50), bx(-21.5, -4.5, 53.0, 55.0, -22.5, -1.5, 'leaf', oid=51)]
    ms += [sphere(4.0, 10, 'apple', oid=52).xf(T(8.0, 44.7, 2.0)), sphere(4.0, 10, 'apple', oid=52).xf(T(15.0, 44.7, -4.0))]
    ms += [bx(-12.0, 10.0, 63.7, 74.0, -18.0, 6.0, 'pink', oid=53)]
    ms += [bx(-20.0, -12.0, 81.0, 100.0, 21.5, 26.0, 'milk', oid=54, pattern=milk_pat)]
    ms += [cyl(3.0, 22.0, 10, 'bottle', y0=81.0, oid=55).xf(T(4.0, 0, 23.5)), cyl(3.0, 22.0, 10, 'bottle', y0=81.0, oid=55).xf(T(12.0, 0, 23.5))]
    ms += [cyl(2.2, 3.0, 8, 'gask', y0=103.0, oid=56).xf(T(4.0, 0, 23.5)), cyl(2.2, 3.0, 8, 'gask', y0=103.0, oid=56).xf(T(12.0, 0, 23.5))]
    ms += [sphere(7.5, 12, 'leaf', oid=57).xf(T(-8.0, 17.5, 6.0))]
    ms += [bx(-20.0, -6.0, 53.0, 61.0, 21.0, 26.0, 'yellow', oid=58)]
    # 냉동실: 아이스크림 통, 얼음 판, 냉동 상자
    ms += [cyl(6.0, 10.0, 12, 'pink', y0=FY0, oid=60).xf(T(10.0, 0, 6.0)), bx(-21.0, -4.0, FY0, FY0 + 3.0, -10.0, 12.0, 'ice', oid=61)]
    ms += [bx(6.0, 18.0, FY0, FY0 + 6.0, -14.0, -4.0, 'yellow', oid=62)]
    return ms

def evaporator():
    ms = [bx(-21.0, 21.0, 123.5, 150.5, IZB + 0.4, -21.0, 'fin', oid=70, pattern=fin_pat)]
    ms.append(bx(-6.0, 6.0, 152.0, 162.0, IZB + 0.4, -23.5, 'back', oid=71))            # 팬 덮개
    return ms

def condenser():
    ms = []
    for i, y in enumerate(COND_Y):
        ms.append(cylx(0.5, -24.0, 24.0, y, CDZ, 'coil', n=6, oid=80))
        if i < len(COND_Y) - 1:
            xb = -24.0 if i % 2 == 0 else 24.0
            ms.append(cyl(0.5, 8.0, 6, 'coil', y0=y - 8.0, oid=80).xf(T(xb, 0, CDZ)))
    for x in np.arange(-22.0, 22.1, 4.0):
        ms.append(bx(x - 0.15, x + 0.15, 34.0, 154.0, CDZ - 0.8, CDZ - 0.5, 'coil', oid=81, outline=False))
    ms.append(cyl(1.2, 7.0, 8, 'copper', y0=26.0, oid=82).xf(T(-24.0, 0, CDZ)))       # 건조기
    return ms

def compressor_shell():
    prof = [(0.0, 0.0), (6.5, 0.0), (CR, 1.0), (CR, 12.0), (6.8, 15.0), (4.5, 17.0), (0.0, 17.6)]
    ms = [lathe(prof, 18, 'comp', oid=90).xf(T(CPX, CPY, CPZ))]
    for dx, dz in ((-5, -5), (5, -5), (-5, 5), (5, 5)):
        ms.append(cyl(1.0, 1.5, 6, 'gask', y0=Y0 + 0.2, oid=91).xf(T(CPX + dx, 0, CPZ + dz)))
    ms.append(bx(CPX + 4.5, CPX + 8.5, CPY + 4.0, CPY + 9.0, CPZ - 2.0, CPZ + 2.0, 'back', oid=92))   # 시동 릴레이 상자
    return ms

def room(walls=True):
    ms = [bx(-140, 140, -4.0, 0.0, -80, 90, 'tilef', oid=900, pattern=tiles_floor, outline=False)]
    if walls: ms.append(bx(-140, 140, -4.0, 260.0, -46, -45, 'tilew', oid=901, pattern=tiles_wall, outline=False))
    ms.append(bx(X0, X1, 0.0, Y0, -28.0, 24.0, 'gask', oid=94))
    return ms

def static(cfg):
    if cfg in _ST: return _ST[cfg]
    cab = cabinet() + food() + evaporator()
    clip = CLIPS['side'] if cfg in ('side', 'side135', 'comp') else CLIPS['front'] if cfg == 'front' else None
    if clip is not None:
        for m in cab:
            if cfg == 'front' and m.oid in (40, 41, 42, 43, 70, 71, 50, 51, 52, 53, 57, 60, 61, 62, 14, 15, 16, 17, 19):
                continue                         # 앞 절개: 안쪽 물건은 그대로
            m.clip = clip
            if m.cap is None: m.cap = 'foam' if m.mat in ('body', 'back') else 'capm'
    ms = cab + condenser() + room(walls=cfg in ('side', 'front', 'comp'))
    if cfg != 'comp': ms += compressor_shell()
    _ST[cfg] = [m.xf(SCL) for m in ms]
    return _ST[cfg]

def fan_meshes(ang):
    ms = []
    for k in range(3):
        a = ang + k * 2 * math.pi / 3
        ms.append(bx(-0.6, 0.6, 0.0, 4.2, -0.3, 0.3, 'alu', oid=72).xf(chain(T(0.0, 157.0, -23.2), Rz(a))))
    return [m.xf(SCL) for m in ms]

# ---------- 압축기 속(절개 확대용) ----------
CRK = 1.13                       # 크랭크 반지름(행정 2.26cm)
ROD = 3.2
CYL_Y = CPY + 12.6               # 실린더 축 높이
BORE = 1.1
def piston_z(th):
    """크랭크 각 th(0 = 윗사점) → 피스톤 머리 z(실린더는 +z 쪽, 앞으로)."""
    pin = CRK * math.cos(th) + math.sqrt(ROD ** 2 - (CRK * math.sin(th)) ** 2)
    return CPZ + pin + 0.9
HEAD_Z = CPZ + CRK + ROD + 0.9 + 0.15             # 밸브판(윗사점 틈 0.15cm)
def comp_inner(th):
    cl = CLIPS['comp']
    ms = []
    def C(m, cap='capm'):
        m.clip = cl; m.cap = cap; return m
    prof = [(0.0, 0.0), (6.5, 0.0), (CR, 1.0), (CR, 12.0), (6.8, 15.0), (4.5, 17.0), (0.0, 17.6),
            (0.0, 17.25), (4.3, 16.65), (6.5, 14.8), (CR - 0.35, 12.0), (CR - 0.35, 1.2), (6.3, 0.35), (0.0, 0.35)]
    ms.append(C(lathe(prof, 20, 'comp', close=False, oid=90).xf(T(CPX, CPY, CPZ)), 'steel'))
    ms.append(C(tube(6.0, 3.3, 5.5, 18, 'lam', y0=CPY + 2.0, oid=100).xf(T(CPX, 0, CPZ)), 'lam'))                   # 고정자
    ms.append(C(tube(5.4, 3.4, 1.4, 18, 'copper', y0=CPY + 7.5, oid=101).xf(T(CPX, 0, CPZ)), 'copper'))      # 코일
    ms.append(C(tube(5.4, 3.4, 1.2, 18, 'copper', y0=CPY + 0.8, oid=101).xf(T(CPX, 0, CPZ)), 'copper'))
    ms.append(C(cyl(3.0, 5.5, 14, 'steel', y0=CPY + 2.0, oid=102).xf(T(CPX, 0, CPZ)), 'steel'))                       # 회전자
    ms.append(C(bx(CPX - 4.5, CPX + 4.5, CPY + 9.5, CPY + 11.0, CPZ - 4.5, CPZ + 4.5, 'iron', oid=103), 'iron'))      # 몸체 판
    ms.append(C(cyl(0.7, 3.5, 8, 'steel', y0=CPY + 9.0, oid=104).xf(T(CPX, 0, CPZ)), 'steel'))                        # 축
    # 실린더(+z 방향, 위 몸체에 붙음)
    ms.append(C(tube(1.8, BORE, HEAD_Z - CPZ - 1.2, 14, 'iron', y0=0.0, oid=105).xf(chain(T(CPX, CYL_Y, CPZ + 1.2), Rx(math.pi / 2))), 'iron'))
    ms.append(C(bx(CPX - 2.0, CPX + 2.0, CYL_Y - 2.0, CYL_Y + 2.0, HEAD_Z, HEAD_Z + 0.4, 'steel', oid=106), 'steel'))   # 밸브판
    ms.append(C(bx(CPX - 2.0, CPX + 2.0, CYL_Y - 2.0, CYL_Y + 2.0, HEAD_Z + 0.4, HEAD_Z + 1.4, 'iron', oid=107), 'iron'))   # 머리 덮개
    ms.append(C(bx(CPX - 1.6, CPX + 1.6, CPY + 14.6, CPY + 16.0, CPZ - 3.0, HEAD_Z + 1.0, 'iron', oid=108), 'iron'))   # 토출 소음기
    # 피스톤 + 연결봉 + 크랭크핀
    zp = piston_z(th)
    ms.append(C(cyl(BORE - 0.04, 1.8, 12, 'alu2', y0=0.0, oid=110).xf(chain(T(CPX, CYL_Y, zp - 1.8), Rx(math.pi / 2))), 'alu2'))
    cz, cy = CPZ + CRK * math.cos(th), CYL_Y + CRK * math.sin(th)
    pz = zp - 0.9
    L = math.hypot(pz - cz, CYL_Y - cy); a = math.atan2(CYL_Y - cy, pz - cz)
    ms.append(C(bx(0.0, 0.7, -0.35, 0.35, 0.0, L, 'steel', oid=111).xf(chain(T(CPX - 0.35, cy, cz), Rx(-a))), 'steel'))
    ms.append(C(cyl(0.45, 1.2, 8, 'brass', y0=0.0, oid=112).xf(chain(T(CPX - 0.6, cy, cz), Rz(-math.pi / 2))), 'brass'))
    return [m.xf(SCL) for m in ms]

# =====================================================================
# 카메라·렌더
# =====================================================================
def oshot(target, yaw, elev, ppu, lift=0):
    half = 240.0 * U / ppu
    y, e = math.radians(yaw), math.radians(elev)
    dv = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    fov = 2 * math.degrees(math.atan(half / 40.0))
    tg = np.asarray(target, float) * U
    if lift:
        f = -dv; r = np.cross(f, (0.0, 1.0, 0.0)); r /= np.linalg.norm(r); up = np.cross(r, f)
        tg = tg - up * (lift * U / ppu)
    return (tuple(tg + dv * 40.0), tuple(tg), fov)
EL = 14.4775
SHOT = {
    'hero':  oshot((0.0, 86.0, 0.0), 45, 30, 1.5, lift=-58),
    'h135':  oshot((0.0, 86.0, -4.0), 135, 30, 1.5, lift=-58),
    'comp':  oshot((CPX, CPY + 10.0, CPZ + 0.5), 90, EL, 12.0, lift=-50),
    'cond':  oshot((0.0, 94.0, CDZ), 180, EL, 2.2, lift=-55),
    'cap':   oshot((-14.0, 88.0, CDZ), 180, EL, 1.75, lift=-40),
    'evap':  oshot((0.0, 141.0, 0.0), 0, EL, 4.4, lift=-30),
}
PART_T = [((CPX, 30.0, CPZ), 1.9), ((0.0, 92.0, CDZ), 1.15), ((-25.6, 85.0, -32.6), 1.3), ((0.0, 128.0, -23.0), 1.7)]
def dr_ph(sh, ph, ax=0.35, ay=0.25):
    """1박 주기로 되풀이되는 아주 작은 흔들림(반복 재생 이음새 없게)."""
    e, tg, fv = sh
    o = np.array([ax * math.sin(2 * math.pi * ph), ay * math.sin(2 * math.pi * ph + 1.0), 0.0]) * U
    return (tuple(np.asarray(e) + o), tuple(np.asarray(tg) + o), fv)
def camof(sh): return Cam(sh[0], sh[1], fov=sh[2])
def rend(ms, cam, light=LIGHT2): return render(ms, cam, M, bg=BG, light=light)
def P2(cam, p):
    s, _ = cam.proj(np.asarray(p, float) * U); return float(s[0]), float(s[1])
def pts(fr, P, col, size=1, depth=True): points(fr, np.asarray(P, float) * U, col, size, depth)
def toward(cam, p, d=1.0):
    """점을 카메라 쪽으로 d cm 당김(관 겉면 위에 그리기)."""
    return np.asarray(p, float) + cam.R[2] * d

def comp_extra():
    if 'cx' in _ST: return _ST['cx']
    ms = [bx(-14, 16, -2.0, Y0 + 0.2, -48, 14, 'tilef', oid=900, outline=False, pattern=tiles_floor)]
    for dx, dz in ((-5, -5), (5, -5), (-5, 5), (5, 5)):
        ms.append(cyl(1.0, 1.5, 6, 'gask', y0=Y0 + 0.2, oid=91).xf(T(CPX + dx, 0, CPZ + dz)))
    ms.append(cylz(0.45, CPZ - CR - 9.0, CPZ - CR + 0.3, CPX, CPY + 7.5, 'copper', oid=95))          # 흡입관
    ms.append(cylz(0.4, CPZ - CR - 9.0, CPZ - CR + 0.3, CPX, CPY + 13.6, 'copper', oid=96))           # 토출관
    _ST['cx'] = [m.xf(SCL) for m in ms]; return _ST['cx']

def scene(cfg, cam, fan=0.0, light=LIGHT2, th=None):
    ms = list(static(cfg)) + fan_meshes(fan)
    if cfg == 'comp': ms = comp_extra() + fan_meshes(fan)[:0] + comp_inner(th or 0.0)
    return rend(ms, cam, light)

# =====================================================================
# 2D 도구(270 해상도)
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

def ring(img, x, y, r, col, dash=0, a0=0.0, a1=2 * math.pi, thick=1):
    H, W = img.shape[:2]
    n = max(8, int(abs(a1 - a0) * r * 1.5))
    for i in range(n + 1):
        if dash and (i // dash) % 2: continue
        a = a0 + (a1 - a0) * i / n
        for tk in range(thick):
            xx = int(round(x + (r + tk) * math.cos(a))); yy = int(round(y + (r + tk) * math.sin(a)))
            if 0 <= xx < W and 0 <= yy < H: img[yy, xx] = col

def thick_arrow(img, x0, y0, x1, y1, col, head=5):
    for o in ((1, 1), (0, 0)):
        arrow2(img, x0 + o[0], y0 + o[1], x1 + o[0], y1 + o[1], INK if o[0] else col, head, 3)

def outline_obj(img, fr, oids, col):
    m = np.isin(fr.oid, oids)
    e = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
    img[e] = col
    e2 = np.roll(e, 1, 0) | np.roll(e, 1, 1)
    img[e2 & ~m] = INK

def bg_dots(fr, ph):
    H, W = fr.col.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    o = int(ph * 14)
    m = (fr.oid == 0) & (((xx + o) % 14) == 0) & (((yy + o // 2) % 14) == 0)
    fr.col[m] = hx('1c2442')

def dot(img, x, y, col, s=2, ink=True):
    H, W = img.shape[:2]; x = int(round(x)); y = int(round(y))
    if ink and 0 <= x - 1 and x + s < W and 0 <= y - 1 and y + s < H:
        img[y - 1:y + s + 1, x - 1:x + s + 1] = INK
    if 0 <= x and x + s <= W and 0 <= y and y + s <= H: img[y:y + s, x:x + s] = col

def accent(cx): return math.exp(-cx.beat_since / 0.09)
def seg_bi(cx): return int(round((cx.u - cx.beat_since) / cx.beat))

def visible(fr, cam, p, tol=0.9):
    """점 p(cm)가 다른 물체에 안 가려졌나."""
    s, z = cam.proj(np.asarray(p, float) * U); x, y = int(round(s[0])), int(round(s[1]))
    H, W = fr.z.shape
    if not (0 <= x < W and 0 <= y < H): return False, x, y
    return bool(z <= fr.z[y, x] + tol * U), x, y

# ---------- 냉매 길 그리기 ----------
def draw_pipes(img, fr, cam, names=None, bright=False):
    """관(가려진 곳은 안 그림)을 상태 색으로."""
    for name, P, L in RS:
        if names and name not in names: continue
        if name == 'cond': continue                       # 응축기는 실제 관 모양(메시)
        n = max(2, int(L[-1] / 0.6))
        for s in np.linspace(0, L[-1], n):
            i = min(len(L) - 2, max(0, int(np.searchsorted(L, s, side='right') - 1)))
            k = (s - L[i]) / max(1e-9, L[i + 1] - L[i]); p = P[i] * (1 - k) + P[i + 1] * k
            ok, x, y = visible(fr, cam, toward(cam, p, 1.2))
            if ok:
                col, _ = state_col(name, s / L[-1])
                img[y, x] = col if bright else PIPE_DARK[name]
                if name in ('dis', 'suc') and y + 1 < img.shape[0]: img[y + 1, x] = PIPE_DARK[name]

def draw_flow(img, fr, cam, off, sp=6.0, names=None, flash=0.0, big=False):
    """냉매 알갱이: 길을 따라 off(cm)만큼 밀려 감. 기체=점 1개, 액체=굵은 점."""
    n = int(TOTAL / sp)
    for j in range(n):
        s = j * sp + off
        p, name, f = path_at(s)
        if names and name not in names: continue
        ok, x, y = visible(fr, cam, toward(cam, p, 1.4))
        if not ok: continue
        col, liq = state_col(name, f)
        if flash > 0.5: col = WHT
        sz = (3 if liq else 2) if big else (2 if liq else 1)
        dot(img, x, y, col, sz, ink=True)

def heat_wiggle(img, x, y, k, col=None, h=16):
    """위로 올라가는 열기(물결 줄)."""
    col = hx('f77622') if col is None else col
    for i in range(h):
        yy = int(y - i - k * 10); xx = int(x + 1.6 * math.sin((i + k * 12) * 0.7))
        if 0 <= yy < img.shape[0] and 0 <= xx < img.shape[1]:
            img[yy, xx] = col if i % 4 != 3 else hx('feae34')

def snowflake(img, x, y, r, col=None):
    col = hx('ffffff') if col is None else col
    for a in range(3):
        an = a * math.pi / 3
        line2(img, x - r * math.cos(an), y - r * math.sin(an), x + r * math.cos(an), y + r * math.sin(an), col)

# =====================================================================
# 1. 실제 속도 (앞오른쪽 3/4, 옆 절개) — 1박 주기
# =====================================================================
def hero(cx, shot='hero', flow_mult=3.0):
    ph = cx.ph if cx.seg['id'] in ('real', 'end') else (cx.mt % 1.0)
    cam = camof(dr_ph(SHOT[shot], ph))
    fr = scene('side' if shot == 'hero' else 'side135', cam, fan=2 * math.pi * 3 * ph, light=LIGHT2 if shot == 'hero' else LIGHTB)
    bg_dots(fr, ph)
    return fr, cam, ph

def draw_real(cx, end=False):
    a = accent(cx)
    fr, cam, ph = hero(cx)
    img = fr.col
    draw_pipes(img, fr, cam, bright=True)
    draw_flow(img, fr, cam, ph * 6.0 * 3, big=True)
    # 압축기: 1초 58번 피스톤 → 통이 부르르(1박 주기 안에서 VIB_PER_BEAT번)
    vib = math.sin(2 * math.pi * VIB_PER_BEAT * ph)
    ys, xs = np.nonzero(fr.oid == 90)
    if len(xs):
        sub = img[ys.min():ys.max() + 1, xs.min():xs.max() + 1].copy()
        sh = 1 if vib > 0.3 else 0
        if sh: img[ys.min():ys.max() + 1, xs.min() + 1:xs.max() + 2] = sub
        cxp, cyp = int(np.median(xs)), int(ys.min())
        for i in range(3):
            ring(img, cxp, cyp + 10, 12 + i * 5 + 6 * (1 - a), hx('5a6988') if a < 0.5 else hx('c0cbdc'), dash=2, a0=-math.pi * 0.9, a1=-math.pi * 0.1)
        if a > 0.25: star(img, cxp, cyp + 2, 2 + 5 * a, hx('e43b44'))
    # 뒤 위로 올라가는 열기(1박 주기), 냉동실 반짝 서리
    for i in range(6):
        x, y = P2(cam, (-22.0 + i * 8.0, Y1 + 2.0, Z0 - 3.0))
        k = (ph + i / 6.0) % 1.0
        heat_wiggle(img, x, y, k)
    ex, ey = P2(cam, (0.0, 137.0, -21.0))
    if a > 0.25: star(img, ex + 8, ey - 6, 2 + 4 * a, CYA)
    for i in range(4):
        k = (ph + i / 4.0) % 1.0
        snowflake(img, ex - 18 + i * 12, ey + 14 + k * 8, 2, hx('86c8f0') if i % 2 else WHT)
    if not end:
        ptext(img, '1초 58번 압축', 72, 170, hx('f77622'), 13, box_=True, center=True, border=hx('a22633'))
        ptext(img, '냉매 -25°C', 206, 170, CYA, 13, box_=True, center=True, border=hx('124e89'))
    cx.tag_xy = None
    return img

# =====================================================================
# 2. 구조 (뒤오른쪽 3/4) — 박마다 부품으로 미끄러짐
# =====================================================================
PARTS = [([90, 91, 92], '압축기'), ([80, 81, 82], '응축기'), (None, '모세관'), ([70, 71], '증발기')]
def draw_parts(cx):
    a = accent(cx); bi = min(3, seg_bi(cx))
    f = (cx.u - bi * cx.beat) / cx.beat
    ph = cx.mt % 1.0
    base = SHOT['h135']
    def sh_of(k):
        if k < 0: return base
        tg, z = PART_T[k]; return oshot(tg, 135, 30, 1.5 * z, lift=-58)
    # 박에서 출발해 다음 박에 도착하도록 한 박(0.83초) 내내 부드럽게(ease-in-out) 미끄러짐 — 0.3초 휙 이동 대신
    A, B = sh_of(bi - 1), sh_of(bi); e = ease(f)
    sh = (tuple(lerp(A[0], B[0], e)), tuple(lerp(A[1], B[1], e)), float(lerp(A[2], B[2], e)))
    cam = camof(sh)
    fr = scene('side135', cam, fan=2 * math.pi * cx.mt, light=LIGHTB)
    bg_dots(fr, ph)
    img = fr.col
    names = {0: ('dis', 'suc'), 1: ('cond',), 2: ('cap', 'liq'), 3: ('evap',)}[bi]
    draw_pipes(img, fr, cam)
    draw_pipes(img, fr, cam, names=names, bright=True)
    draw_flow(img, fr, cam, cx.mt * 6.0, big=True)
    oids, name = PARTS[bi]
    if oids:
        outline_obj(img, fr, oids, WHT if a > 0.5 else hx('fee761'))
        ys, xs = np.nonzero(np.isin(fr.oid, oids))
        px, py = (int(np.median(xs)), int(np.median(ys))) if len(xs) else (135, 300)
    else:
        px, py = P2(cam, toward(cam, (-25.6, 80.0, -32.6), 1.2))
    tx = 70 if px > 135 else 200
    callout(img, name, tx, 186 - (3 if a > 0.6 else 0), px, py, hx('fee761'), 15)
    if a > 0.25: star(img, px, py, 2 + 5 * a)
    cx.tag_xy = (8, 392)
    return img

# =====================================================================
# 3. 압축기 절개 — 1박 = 피스톤 1번(윗사점이 박 위)
# =====================================================================
def gas_inset(cx, R, th):
    """실린더 속 기체 분자: 피스톤이 밀면 좁아지고 빨개짐."""
    S = 2 * R + 6
    im = np.zeros((S, S, 3)); im[:] = hx('141b34')
    zp = piston_z(th); room = HEAD_Z - zp                     # 0.15~2.41cm
    k = (room - 0.15) / 2.26                                  # 1 = 아래사점, 0 = 윗사점
    xl, xr = 10, S - 10
    xh = xr - 10                                              # 밸브판 화면 x
    xpz = xh - int(8 + k * (S - 46))                          # 피스톤 머리 화면 x
    im[14:S - 14, xl:xr] = hx('3a4466'); im[18:S - 18, xl:xh] = hx('141b34')
    im[18:S - 18, xl:xpz] = hx('8b9bb4'); im[18:S - 18, xpz - 2:xpz] = hx('e8eef6')      # 피스톤
    im[14:S - 14, xh:xh + 4] = hx('c0cbdc')
    heat = 1 - k
    col = heat_col_(heat)
    n = 22
    for i in range(n):
        u = hash01(i, 3); v = hash01(i, 7)
        jit = 1.5 * math.sin(cx.t * 31 + i * 2.3) * (0.4 + heat)
        x = xpz + 3 + u * max(2, (xh - xpz - 6)) + jit; y = 22 + v * (S - 44) + 1.5 * math.cos(cx.t * 27 + i)
        dot(im, x, y, col, 3)
    # 밸브: 윗사점 근처에 토출 밸브가 열림(뜨거운 기체가 빠져나감)
    open_ = k < 0.12
    if open_:
        for j in range(4):
            dot(im, xh + 6 + j * 3, S / 2 - 6 + 4 * math.sin(j + cx.t * 20), RED, 2)
    else:
        im[int(S / 2) - 6:int(S / 2) + 6, xh + 4:xh + 6] = hx('feae34')
    return im[:, ::-1].copy()                 # 3D 화면과 같은 방향(밸브 왼쪽)

HEAT = np.array([hx(h) for h in ('86c8f0', '0099db', '63c74d', 'fee761', 'feae34', 'f77622', 'e43b44')])
def heat_col_(h):
    h = min(0.999, max(0.0, h)) * (len(HEAT) - 1); return HEAT[int(h)]

def draw_comp(cx):
    a = accent(cx); bi = seg_bi(cx)
    ph = cx.ph                                   # 박 위 = 윗사점
    th = 2 * math.pi * ph
    cam = camof(SHOT['comp'])
    fr = scene('comp', cam, th=th, light=LIGHT2)
    bg_dots(fr, ph)
    img = fr.col
    zp = piston_z(th); room = HEAD_Z - zp; kk = (room - 0.15) / 2.26        # 1 = 아래사점, 0 = 윗사점
    outline_obj(img, fr, [110], WHT if a > 0.5 else hx('fee761'))
    outline_obj(img, fr, [105, 106, 107], hx('8b9bb4'))
    # 실린더 속 기체: 눌릴수록 빨갛게(단면 위에 칠함)
    xa, ya = P2(cam, (CPX, CYL_Y + BORE - 0.1, zp + 0.05)); xb, yb = P2(cam, (CPX, CYL_Y - BORE + 0.1, HEAD_Z - 0.02))
    x0_, x1_ = int(min(xa, xb)), int(max(xa, xb)); y0_, y1_ = int(min(ya, yb)), int(max(ya, yb))
    if x1_ > x0_:
        img[y0_:y1_ + 1, x0_:x1_ + 1] = heat_col_(1 - kk) * 0.85
        for i in range(10):
            x = x0_ + hash01(i, 3) * max(1, x1_ - x0_ - 1); y = y0_ + hash01(i, 8) * max(1, y1_ - y0_ - 1)
            img[int(y), int(x)] = WHT
    # 흡입관(차가운 기체 들어옴)·토출관(뜨거운 기체 나감): 관 위 알갱이
    for j in range(6):
        q = (j / 6 + ph) % 1.0
        x, y = P2(cam, (CPX, CPY + 7.5, CPZ - CR - 9.0 + 9.0 * q)); dot(img, x, y - 1, LBL, 2)
        x, y = P2(cam, (CPX, CPY + 13.6, CPZ - CR - 9.0 * q)); dot(img, x, y - 1, RED, 2)
    sx, sy = P2(cam, (CPX, CPY + 7.5, CPZ - CR - 6.0)); dx_, dy_ = P2(cam, (CPX, CPY + 13.6, CPZ - CR - 6.0))
    ptext(img, '흡입 (차가움)', sx, sy + 9, LBL, 11, box_=True, center=True, border=hx('2f6db8'))
    ptext(img, '토출 (뜨거움)', dx_, dy_ - 24, RED, 11, box_=True, center=True, border=hx('a22633'))
    # 박 강세: 윗사점에서 밸브 번쩍 + 압력 고리
    hz, hy = P2(cam, (CPX, CYL_Y, HEAD_Z))
    if a > 0.25: star(img, hz, hy, 2 + 5 * a, hx('fee761'))
    if a > 0.15:
        for i in range(3):
            ring(img, hz, hy, 5 + i * 4 + 10 * (1 - a), ORA, dash=2, a0=math.pi * 0.55, a1=math.pi * 1.45)
    # 확대경: 실린더 속 기체 분자
    R = 34
    magnifier(img, gas_inset(cx, R, th), 58, 194, R, src_xy=(int((x0_ + x1_) / 2), int((y0_ + y1_) / 2)))
    vol = 0.15 + 2.26 * kk
    ptext(img, f'부피 {math.pi / 4 * 2.2 ** 2 * vol:.1f}cc', 132, 168, hx('fee761') if kk < 0.3 else WHT, 11, box_=True, center=True)
    cxp, cyp = P2(cam, (CPX, CPY + 4.8, CPZ - 4.6))
    callout(img, '모터', 214, 392, cxp, cyp, hx('c0cbdc'), 11)
    px_, py_ = P2(cam, (CPX, CYL_Y, zp - 0.9))
    callout(img, '피스톤', 150, 214, px_, py_, hx('fee761'), 11)
    cx.tag_xy = (8, 398)
    return img

# =====================================================================
# 4. 응축기(뒷면) — 박마다 열기 한 줄씩 방으로
# =====================================================================
def draw_cond(cx):
    a = accent(cx); bi = seg_bi(cx)
    ph = cx.mt % 1.0
    cam = camof(SHOT['cond'])
    fr = scene('rear', cam, fan=2 * math.pi * cx.mt, light=LIGHTB)
    bg_dots(fr, ph)
    img = fr.col
    # 관 색: 위(뜨거운 기체 빨강) → 아래(식은 액체 노랑)
    for i, y in enumerate(COND_Y):
        f = i / (len(COND_Y) - 1)
        col, _ = state_col('cond', f)
        for x in np.arange(-24.0, 24.01, 0.7):
            ok, X, Y = visible(fr, cam, toward(cam, (x, y, CDZ), 0.7))
            if ok: img[Y, X] = col * (0.55 if a < 0.5 else 0.8)
    draw_pipes(img, fr, cam, bright=True)
    draw_flow(img, fr, cam, cx.mt * 6.0, names=('dis', 'cond', 'liq'), big=True)
    # 박마다 열기 다발: 관에서 방으로(위·옆으로 휘며)
    k = min(1.0, cx.beat_since / (cx.beat * 0.9))
    for i, y in enumerate(COND_Y[:9]):
        x0, y0 = P2(cam, ((-16 + (i * 13) % 32), y, CDZ))
        if (i + bi) % 2 == 0:
            heat_wiggle(img, x0, y0 - 2, k, h=10)
    # 기체 → 액체: 아래 관에서 방울
    if bi >= 4:
        for j in range(5):
            x, y = P2(cam, (-20 + j * 9, COND_Y[-2 - (j % 3)], CDZ))
            q = (ph + j * 0.2) % 1.0
            dot(img, x, y + 3 * q, YLW, 2)
    top_x, top_y = P2(cam, (0.0, COND_Y[0], CDZ)); bot_x, bot_y = P2(cam, (0.0, COND_Y[-1], CDZ))
    ptext(img, '뜨거운 기체 55°C', 135, top_y - 18, RED, 11, box_=True, center=True, border=hx('a22633'))
    ptext(img, '식은 액체', 135, bot_y - 26, YLW, 11, box_=True, center=True, border=hx('a8780e'))
    if a > 0.25:
        sx, sy = P2(cam, (24.0 if bi % 2 == 0 else -24.0, COND_Y[min(14, bi * 2)], CDZ)); star(img, sx, sy, 2 + 5 * a, ORA)
    cx.tag_xy = (8, 404)
    return img

# =====================================================================
# 5. 모세관 — 압력계 바늘이 박마다 뚝
# =====================================================================
def cap_inset(cx, R):
    S = 2 * R + 6
    im = np.zeros((S, S, 3)); im[:] = hx('141b34')
    c = S // 2
    # 굵은 관(왼쪽) → 아주 가는 관(가운데) → 증발기 관(오른쪽)
    im[c - 9:c + 9, 0:22] = hx('8e3a14'); im[c - 6:c + 6, 0:22] = hx('733e39')
    im[c - 3:c + 3, 22:S - 22] = hx('8e3a14'); im[c - 1:c + 1, 22:S - 22] = hx('733e39')
    im[c - 9:c + 9, S - 22:] = hx('2f6db8'); im[c - 6:c + 6, S - 22:] = hx('124e89')
    nb = cx.u / cx.beat; k = math.floor(nb + 1e-9); f = nb - k
    for j in range(8):                                     # 가는 관 속 액체(박마다 한 칸씩 밀림)
        x = 22 + ((j + k + eo(f / 0.35, 2.0)) * 9) % (S - 44)
        im[c - 1:c + 1, int(x):int(x) + 5] = YLW if x < S * 0.6 else CYA
    for j in range(6):                                     # 왼쪽 큰 관 속 액체
        x = ((j * 4 + (k + eo(f / 0.35)) * 4) % 22)
        im[c - 4:c + 4, int(x):int(x) + 2] = YLW
    for j in range(14):                                    # 나가자마자 거품(끓기 시작)
        q = (f + j / 14) % 1.0
        x = S - 22 + q * 20; y = c + (hash01(j, 4) - 0.5) * 10 * q
        dot(im, x, y, WHT if j % 3 == 0 else CYA, 2, ink=False)
    return im

def gauge(img, x, y, r, val, vmax, label, col):
    """압력계: 0~vmax bar 바늘."""
    H, W = img.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]; d = np.hypot(xx - x, yy - y)
    img[d <= r + 2] = INK; img[d <= r] = hx('e8eef6'); img[d <= r - 2] = hx('f6fbff')
    for i in range(6):
        an = math.pi * (0.75 + 1.5 * i / 5)
        line2(img, x + (r - 2) * math.cos(an), y + (r - 2) * math.sin(an), x + (r - 5) * math.cos(an), y + (r - 5) * math.sin(an), INK)
    an = math.pi * (0.75 + 1.5 * min(1.0, val / vmax))
    for o in (0, 1):
        line2(img, x + o, y, x + o + (r - 4) * math.cos(an), y + (r - 4) * math.sin(an), hx('e43b44'))
    img[int(y) - 1:int(y) + 2, int(x) - 1:int(x) + 2] = INK
    ptext(img, label, x, y + r + 6, col, 11, box_=True, center=True)

def draw_cap(cx):
    a = accent(cx); bi = seg_bi(cx)
    ph = cx.mt % 1.0
    cam = camof(SHOT['cap'])
    fr = scene('rear', cam, fan=2 * math.pi * cx.mt, light=LIGHTB)
    bg_dots(fr, ph)
    img = fr.col
    draw_pipes(img, fr, cam)
    draw_pipes(img, fr, cam, names=('cap', 'liq'), bright=True)
    draw_flow(img, fr, cam, cx.mt * 6.0, names=('liq', 'cap', 'suc'), big=True)
    px, py = P2(cam, toward(cam, (-25.6, 60.0, -32.6), 1.2))
    R = 44
    magnifier(img, cap_inset(cx, R), 150, 214, R, src_xy=(int(px), int(py)))
    # 압력계 두 개: 들어가기 전(높음) / 나온 뒤(0.58bar). 박마다 바늘이 한 번 '뚝' 떨어졌다 돌아옴
    f = cx.beat_since / cx.beat
    drop = 1 - eo(f / 0.3, 2.0) if bi < 4 else 0
    gauge(img, 52, 300, 18, 0.58 + 0.25 * (1 - f) * (1 if bi % 2 else 0), 2.0, '0.58bar', CYA)
    gauge(img, 52, 228, 18, 1.9 - 0.25 * (1 - drop), 2.0, '고압', ORA)
    line2(img, 52, 252, 52, 276, WHT, dash=2)
    arrow2(img, 52, 262, 52, 278, WHT, head=3)
    if a > 0.25:
        star(img, 150 + R - 10, 214, 2 + 5 * a, CYA)
    cx.tag_xy = (8, 404)
    return img

# =====================================================================
# 6. 증발기(앞 절개, 냉동실) — 박마다 거품 톡 + 음식 열이 빨려 감
# =====================================================================
def draw_evap(cx):
    a = accent(cx); bi = seg_bi(cx)
    ph = cx.mt % 1.0
    cam = camof(SHOT['evap'])
    fr = scene('front', cam, fan=2 * math.pi * 3 * cx.mt, light=LIGHT2)
    bg_dots(fr, ph)
    img = fr.col
    # 서리(박이 갈수록 늘어남)
    ys, xs = np.nonzero(fr.oid == 70)
    if len(xs):
        fro = min(1.0, (cx.u / cx.beat) / 8.0)
        m = hash01(ys * 271 + xs, 5) < 0.04 + 0.16 * fro
        img[ys[m], xs[m]] = hx('e8eef6')
    draw_pipes(img, fr, cam, names=('evap',), bright=True)
    draw_flow(img, fr, cam, cx.mt * 6.0, names=('cap', 'evap'), big=True, flash=1.0 if a > 0.85 else 0.0)
    # 끓는 거품: 관 위에서 박마다 터짐
    for j in range(14):
        s = 20 + j * 19
        p, name, f_ = path_at(sum(L[-1] for _, _, L in RS[:4]) + s)
        x, y = P2(cam, toward(cam, p, 1.5))
        q = (cx.beat_since / cx.beat + hash01(j, 2) * 0.3)
        if q < 0.6:
            r = 1 + int(3 * q / 0.6)
            ring(img, x, y - 3 - 6 * q, r, WHT if q < 0.3 else CYA)
    # 음식 열 → 증발기(주황 화살표가 박마다 한 번 빨려 감)
    k = min(1.0, cx.beat_since / (cx.beat * 0.7))
    if bi >= 3:
        for (fx, fy, fz) in ((10.0, 126.0, 6.0), (-12.0, 146.0, 0.0), (-12.0, 122.0, 2.0)):
            x0, y0 = P2(cam, (fx, fy, fz)); x1, y1 = P2(cam, (fx * 0.6, 137.0, -21.0))
            xm, ym = x0 + (x1 - x0) * eo(k, 1.6), y0 + (y1 - y0) * eo(k, 1.6)
            thick_arrow(img, x0, y0, xm, ym, ORA, head=4)
    # 찬바람이 팬에서 아래로
    for j in range(4):
        q = (ph + j / 4) % 1.0
        x, y = P2(cam, (-14.0 + j * 9.0, 160.0 - q * 30, 10.0))
        arrow2(img, x, y, x, y + 5, LBL, head=2)
    lx, ly = P2(cam, (0.0, 124.0, -20.0))
    ptext(img, '-25°C에 끓음', 74, 176, CYA, 12, box_=True, center=True, border=hx('124e89'))
    ptext(img, '팬 → 찬바람', 200, 176, LBL, 12, box_=True, center=True, border=hx('2f6db8'))
    if a > 0.25:
        x, y = P2(cam, (20.0 if bi % 2 == 0 else -20.0, EVAP_Y[bi % 5], EVZ)); star(img, x, y, 2 + 5 * a, CYA)
    cx.tag_xy = (8, 404)
    return img

# =====================================================================
# 7. 반전: 열이 가는 길(뒤오른쪽 3/4)
# =====================================================================
def draw_twist(cx):
    a = accent(cx); bi = seg_bi(cx)
    fr, cam, ph = hero(cx, 'h135')
    img = fr.col
    draw_pipes(img, fr, cam, bright=True)
    draw_flow(img, fr, cam, cx.mt * 6.0, big=False)
    # 열 꾸러미: 음식 → 증발기 → (흡입관) → 압축기 → 응축기 → 방. 박마다 한 구간씩 이동
    stops = [(5.0, 68.0, -6.0), (0.0, 137.0, -21.0), (-27.2, 70.0, -32.6), (CPX, 18.0, CPZ), (0.0, 120.0, CDZ), (0.0, 165.0, CDZ - 18.0)]
    P = [P2(cam, s) for s in stops]
    f = cx.beat_since / cx.beat
    seg = bi % 5
    A, B = P[seg], P[seg + 1]; e = eo(f / 0.45, 2.0)
    hxp, hyp = A[0] + (B[0] - A[0]) * e, A[1] + (B[1] - A[1]) * e
    for i in range(len(P) - 1):
        for o in (0, 1):
            line2(img, P[i][0] + o, P[i][1], P[i + 1][0] + o, P[i + 1][1], hx('f77622') if i < seg + 1 else hx('5a6988'), dash=3)
    size = 3 + (1 if seg >= 3 else 0) + (1 if seg >= 4 else 0)            # 압축기 일이 더해져 커짐
    img[int(hyp) - size - 1:int(hyp) + size + 2, int(hxp) - size - 1:int(hxp) + size + 2] = INK
    img[int(hyp) - size:int(hyp) + size + 1, int(hxp) - size:int(hxp) + size + 1] = ORA if seg < 3 else RED
    if a > 0.25: star(img, hxp, hyp - size - 3, 2 + 4 * a)
    # 뒤 위로 열기 + 앞 안은 차가움
    for i in range(7):
        x, y = P2(cam, (-24.0 + i * 8.0, Y1 + 2.0, CDZ - 4.0))
        heat_wiggle(img, x, y, (ph + i / 7.0) % 1.0, h=18)
    if bi >= 4:
        ptext(img, '음식 열 + 모터 일', 135, 168, hx('f77622'), 12, box_=True, center=True, border=hx('a22633'))
    else:
        ptext(img, '찬 기운 = 열이 빠진 것', 135, 168, CYA, 12, box_=True, center=True, border=hx('124e89'))
    cx.tag_xy = (8, 404)
    return img

def draw_end(cx):
    return draw_real(cx, end=True)

def draw3(cx):
    sid = cx.seg['id']
    return {'real': draw_real, 'parts': draw_parts, 'comp': draw_comp, 'cond': draw_cond, 'cap': draw_cap,
            'evap': draw_evap, 'twist': draw_twist, 'end': draw_end}[sid](cx)
