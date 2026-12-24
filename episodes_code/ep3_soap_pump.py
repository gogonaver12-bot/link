"""비누 펌프 편(2세대, 3D 도트). 로션·물비누 디스펜서 펌프 세로 절개도. 단위 1 = 1mm, 실제 비율(근사):
  28-410 펌프: 목 바깥지름 28mm, 하우징 바깥 14mm / 안 12mm, 행정 16mm → 한 번 π·6²·16 = 1,810mm³ ≈ 1.8mL
  아래 문 = 구슬 체크 밸브(구슬 지름 4mm), 위 문 = 줄기(스템) 밸브(피스톤과 스템 머리 사이 틈), 빨대 바깥 5.3mm
  (구슬 4mm·빨대 5.3mm: 시판 로션 펌프 도면, 토출 0.5~4mL: O.Berk)
비트: beats/s-soap-pump 72bpm 11마디(박 0.833초, 원래 96bpm을 느리게). CYCLE_BEATS=4(한 사이클 = 한 마디), 모든 구간 1마디."""
import numpy as np, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import *
from PIL import Image, ImageDraw, ImageFont

ENGINE3 = True
SCENE_Y = 90           # 장면을 위로: 보이는 원본 y 160~450(최종 570~1440)
REAL_PERIOD = 60 / 72  # 실제로 한 번 누르고 떼는 데 약 0.8초(1박에 한 번, 비트 싱크 유지). 느린 화면은 누름만 4박(3.33초) → 1/7
BEAT_FLASH = 1.8   # 부드러운 움직임이라 박 번쩍임을 조금 세게(박자 강세 검사 2.5 이상)
CYCLE_BEATS = 4
BPM = 72               # beats/s-soap-pump
BEAT = 60 / BPM
REAL_PRESS = 0.5       # 실제 누름 약 0.5초
SLOW_REAL = REAL_PERIOD / (CYCLE_BEATS * BEAT)   # 실제 속도 구간: 사이클 = 한 번 누르고 떼기 = 1초
NEXT_TEXT = '다음 원리: 재봉틀은 실을 어떻게 묶을까?'
SLOW = f'1/{round(CYCLE_BEATS * BEAT / REAL_PRESS)} 속도'   # 누름 0.5초를 4박으로

TC = {'head': (200, 90, 40), 'spring': (90, 100, 130), 'piston': (200, 50, 60), 'ball': (40, 110, 200),
      'press': (200, 60, 90), 'push': (180, 70, 150), 'ret': (60, 130, 90), 'suck': (30, 120, 200),
      'air': (110, 100, 140), 'calc': (200, 150, 30)}
SEGMENTS = [
    dict(id='real', bars=1, slow=SLOW_REAL, label='실제 속도', sub='로션 펌프 절개도 · 실제 비율',
         caps=[(0, '펌프 한 번에', '약 2mL 쭉!', 'One press = about 2 mL')]),
    dict(id='parts', bars=1, label='구조', sub='반으로 자른 펌프',
         caps=[(0, '속은 작은 주사기', '+ 문이 두 개', 'A tiny syringe + two valves')],
         tags=[(0, 1, '펌프 머리|ACTUATOR', TC['head']), (1, 2, '스프링|SPRING', TC['spring']),
               (2, 3, '피스톤|PISTON', TC['piston']), (3, 4, '구슬 밸브|BALL VALVE', TC['ball'])]),
    dict(id='press', bars=1, label=SLOW, sub='누를 때 · 행정 16mm',
         caps=[(0, '누르면 아래 구슬이', '쾅! 문을 닫고', 'Press: the ball seals the bottom'),
               (2, '방 속 비누가', '노즐로 밀려 나감', 'The chamber pushes soap out')],
         tags=[(0, 2, '1 누름|PRESS', TC['press']), (2, 4, '2 밀어냄|PUSH', TC['push'])]),
    dict(id='release', bars=1, label=SLOW, sub='손을 뗄 때',
         caps=[(0, '손을 떼면', '스프링이 탁!', 'Release: the spring pushes back'),
               (2, '빈 방이 비누를', '쭉 빨아올린다', 'The empty chamber sucks soap up')],
         tags=[(0, 2, '3 복귀|RETURN', TC['ret']), (2, 4, '4 빨아올림|SUCTION', TC['suck'])]),
    dict(id='valves', bars=1, label='확대', sub='문 두 개 · 박마다 번갈아',
         caps=[(0, '누를 땐 위 문만', '열린다', 'Press: only the top valve opens'),
               (2, '뗄 땐 아래 구슬만', '들린다', 'Release: only the ball lifts')]),
    dict(id='noball', bars=1, label='반전', sub='구슬을 빼 보면',
         caps=[(0, '반전! 구슬이 없으면', '비누가 도로 내려감', 'Twist: no ball, soap goes back down'),
               (2, '4mm 구슬 하나가', '길을 한쪽으로!', 'One 4 mm ball makes it one-way')],
         tags=[(0, 2, '구슬 없음|NO BALL', TC['air']), (2, 4, '구슬 있음|WITH BALL', TC['ball'])]),
    dict(id='prime', bars=1, label='새 펌프', sub='처음엔 방에 공기만',
         caps=[(0, '새 펌프는 처음에', '공기만 푹', 'A new pump spits air first'),
               (2, '두세 번 눌러야', '비누가 꽉 찬다', 'Pump again to prime it')],
         tags=[(0, 2, '공기 빼기|PRIMING', TC['air']), (2, 4, '꽉 참|PRIMED', TC['suck'])]),
    dict(id='volume', bars=1, label='양 계산', sub='피스톤 지름 12mm · 행정 16mm',
         caps=[(0, '원기둥 부피 =', '약 1.8mL', 'pi x 6^2 x 16 = 1.8 mL'),
               (2, '250mL 한 통이면', '약 138번 펌프', '250 mL = about 138 presses')],
         tags=[(0, 4, '계산|CALC', TC['calc'])]),
    dict(id='last', bars=1, label='끝물', sub='병 바닥 확대',
         caps=[(0, '비누가 빨대 끝보다', '낮아지면 쉭쉭!', 'Below the tube end: only air'),
               (2, '그래서 빨대는', '바닥까지 닿게', 'So the tube must reach the bottom')],
         tags=[(0, 2, '공기|AIR', TC['air']), (2, 4, '빨대 끝|DIP TUBE', TC['suck'])]),
    dict(id='recap', bars=1, label='정리', sub='한 번 = 밀기 + 빨기',
         caps=[(0, '누를 땐 밀어내고', '뗄 땐 빨아올린다', 'Push on press, suck on release'),
               (2, '구슬 하나로', '한 방향 길!', 'One ball, one-way road')]),
    dict(id='end', bars=1, label='원리 #20', sub='집 속 · 비트 머신'),
]
SFX = {
    # 펌프 소리 성격: 딸깍(머리 바닥 닿음) → 쉬익(비누 짜짐) → 똑(구슬 앉음) → 휙(빨아올림). 저음(clunk·hit)은 박 위에만.
    'real': [(0.0, 'clunk', 0.7), (0.04, 'click', 1.0), (0.12, 'hiss', 0.9), (0.5, 'tick', 0.9), (0.56, 'whoosh', 0.5)],   # 사이클 = 실제 1번(1초)
    'parts': [(0.0, 'tick', 0.8), (0.25, 'tick', 0.8), (0.5, 'tick', 0.8), (0.75, 'tick', 0.8)],
    'press': [(0.0, 'click', 1.0), (0.25, 'clunk', 0.7), (0.5, 'hiss', 0.9), (0.75, 'hiss', 0.8)],
    'release': [(0.0, 'click', 0.7), (0.25, 'tick', 1.0), (0.5, 'whoosh', 0.9), (0.75, 'whoosh', 0.7)],
    'valves': [(0.0, 'click', 0.9), (0.25, 'tick', 1.0), (0.5, 'click', 0.9), (0.75, 'tick', 1.0)],
    'noball': [(0.0, 'whoosh', 0.6), (0.25, 'buzz', 0.6), (0.5, 'clunk', 0.8), (0.52, 'tick', 1.0), (0.75, 'hiss', 0.9)],
    'prime': [(0.0, 'hiss', 0.5), (0.04, 'buzz', 0.5), (0.25, 'whoosh', 0.7), (0.5, 'click', 0.8), (0.54, 'hiss', 0.8), (0.75, 'whoosh', 0.8)],
    'volume': [(0.0, 'tick', 0.9), (0.25, 'tick', 0.9), (0.5, 'clunk', 0.6), (0.75, 'click', 0.8)],
    'last': [(0.0, 'buzz', 0.7), (0.12, 'hiss', 0.6), (0.25, 'buzz', 0.7), (0.37, 'hiss', 0.6), (0.5, 'tick', 0.9), (0.75, 'tick', 0.9)],
    'recap': [(0.0, 'click', 1.0), (0.04, 'hiss', 0.8), (0.25, 'hiss', 0.6), (0.5, 'tick', 1.0), (0.53, 'whoosh', 0.8), (0.75, 'whoosh', 0.6)],
    'end': [(0.0, 'click', 0.6), (0.25, 'click', 0.6), (0.5, 'click', 0.6), (0.75, 'whoosh', 0.4)],
}

# =====================================================================
# 재료
# =====================================================================
M = dict(MATS)
M.update({
    'cerc':  ramp('5a3a3a', 'a07860', 'e8d2b0', 'f2e4c8', 'fbf3e2', 'ffffff'),    # 잘린 플라스틱 단면(크림색)
    'cerin': ramp('0e1020', '161a30', '1e2440', '232a48', '2e3654', '3a4466'),    # 속 빈 곳(어두움)
    'hous':  ramp('3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'e8eef6', 'ffffff'),    # 반투명 PP(하우징·빨대)
    'bot':   ramp('0e1020', '193c3e', '265c42', '265c42', '3e8948', '9cf0d8'),    # 병(청록 PET)
    'botc':  ramp('146056', '1e8a78', '34b49a', '9cf0d8', 'd8fff4', 'ffffff'),    # 병 단면
    'soap':  ramp('3e2731', '68386c', 'b55088', 'f6757a', 'e8b796', 'ffffff'),    # 분홍 물비누
    'soapb': ramp('3e2731', '68386c', '68386c', 'b55088', 'f6757a', 'e8b796'),    # 병 속 비누(어둡게: 펌프 속이 돋보이게)
    'soapc': ramp('3e2731', '68386c', 'b55088', 'f6757a', 'e8b796', 'ffffff'),
    'rub':   ramp('2e0810', '5e101c', 'a22633', 'e43b44', 'f77622', 'ffb49a'),    # 피스톤 고무
    'chrome': ramp('16181f', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff'),   # 스테인리스 구슬
    'skin':  ramp('3e2731', '733e39', 'b86f50', 'c28569', 'e4a672', 'ead4aa'),
    'tile':  ramp('080b18', '0e1326', '151c36', '1b2444', '232e54', '2e3c6a'),
    'slab':  ramp('080b18', '0e1326', '161d3a', '1e2748', '28335a', '384676'),
    'cnt':   ramp('0e1326', '151c36', '1e2748', '28335a', '384676', '4b5c94'),     # 세면대 상판
    'vol':   ramp('3a2804', '6e4c08', 'a8780e', 'feae34', 'fee761', 'fff4b0'),     # 부피 원기둥(노랑)
})
M['_shiny'] = set(MATS['_shiny']) | {'chrome', 'white', 'soap'}

# =====================================================================
# 치수(mm)
# =====================================================================
U = 0.1                      # 렌더 단위 = 10mm
LV0 = 84.0                   # 평소 병 속 비누 높이
STROKE = 16.0                # 행정
BORE_R = 6.0                 # 하우징 안 반지름(피스톤 지름 12mm)
AREA = math.pi * BORE_R ** 2 # 113.1mm²
DOSE = AREA * STROKE / 1000  # 1.81mL
PB0 = 134.0                  # 피스톤 아랫면(쉴 때)
GAPMM = 1.2                  # 위 문(줄기 밸브) 열림 틈
ACT_B, ACT_T = 172.0, 190.3  # 펌프 머리 아래·위(쉴 때)
NOZ_Y, NOZ_X0, NOZ_X1 = 183.0, 9.0, 37.0
BALL_R = 2.0
BALL_Y0 = 101.25             # 구슬 앉은 중심(시트 원뿔 기울기 1.1에 닿음)
BALL_LIFT = 2.4
SEAT_Y = 106.5               # 스프링 받침 링(구슬 우리 천장)
TUBE_END = 3.0               # 빨대 끝(병 바닥 1.5mm 위)
PALM = (52.0, 132.0, 4.0)    # 손바닥 가운데
PALM_TOP = PALM[1] + 4.0
BLOB_R = (3 * DOSE * 1000 / (4 * math.pi)) ** (1 / 3)   # 1.81mL 방울 반지름 7.6mm

def eo(f, p=2.2):
    f = min(1.0, max(0.0, f)); return 1 - (1 - f) ** p
def sm(f):
    f = min(1.0, max(0.0, f)); return f * f * (3 - 2 * f)

def obj_r(y):
    """병 속 가운데 물체(빨대·소켓·하우징) 바깥 반지름."""
    if y < 92.0: return 2.65
    if y < 100.5: return 3.4
    if y < 104.5: return 3.4 + (7.0 - 3.4) * (y - 100.5) / 4.0
    return 7.0

# =====================================================================
# 상태
# =====================================================================
def rest():
    return dict(s=0.0, gap=0.0, ball=0.0, blob=0.0, drop=-1.0, LV=LV0, TL=None, Vl=None, stem_liq=True,
                flow_stem=0.0, flow_tube=0.0, flow_down=0.0, noball=False, puff=0.0, ball_y=None, small=0.0)

def press(f, st=None):
    st = st or rest(); f = min(1.0, max(0.0, f))
    st['s'] = f; st['gap'] = min(1.0, f / 0.04) if f < 0.999 else 1.0
    st['blob'] = f; st['flow_stem'] = 1.0 if 0.01 < f < 0.995 else 0.0
    return st

def release(f, st=None):
    st = st or rest(); f = min(1.0, max(0.0, f))
    st['s'] = 1 - f; st['gap'] = 0.0
    st['ball'] = sm(f / 0.08) * (1 - sm((f - 0.9) / 0.1))
    st['flow_tube'] = st['ball']; st['drop'] = f; st['blob'] = 0.0
    return st

def real_state(x):
    """x: 0~2 (한 칸 = 실제 0.5초). 한 번 = 2칸(1초): 0~0.5 누름, 0.5~1 누른 채, 1~1.7 뗌, 방울은 1~1.9 사이 떨어져 손바닥에 스밈."""
    if x < 0.5: st = press(eo(x / 0.5, 2.0))
    elif x < 1.0: st = press(1.0); st['flow_stem'] = 0.0
    else:
        st = release(eo((x - 1.0) / 0.7, 1.8)); st['drop'] = min(1.0, (x - 1.0) / 0.9)
        if x >= 1.7: st['ball'] = 0.0; st['flow_tube'] = 0.0
    return st

# =====================================================================
# 메쉬
# =====================================================================
CLIPZ = ((0, 0, 1), 0.0)
CLIPL = ((0, 0, 1), -0.03)          # 비누는 잘린 면보다 0.3mm 뒤(부품 단면이 앞에 오게)

def tiles_wall(Pw):
    g = (np.abs(((Pw[:, 0] / (30.0 * U)) + 0.5) % 1 - 0.5) < 0.04) | (np.abs(((Pw[:, 1] / (30.0 * U)) + 0.5) % 1 - 0.5) < 0.04)
    return np.where(g, -2, 0)
def counter_pat(Pw):
    g = np.abs(((Pw[:, 0] / (60.0 * U)) + 0.5) % 1 - 0.5) < 0.015
    return np.where(g, -1, 0)

BOTTLE = [(0.0, 0.0), (24.0, 0.0), (26.0, 2.0), (26.0, 119.0), (24.0, 127.0), (17.0, 133.5), (14.0, 137.5), (14.0, 151.0),
          (12.6, 151.0), (12.6, 138.5), (15.6, 135.0), (22.6, 128.5), (24.5, 120.5), (24.5, 3.4), (23.0, 1.5), (0.0, 1.5), (0.0, 0.0)]
HOUSING = [(2.65, 92.0), (3.4, 92.0), (3.4, 100.5), (7.0, 104.5), (7.0, 151.0), (13.0, 151.0), (13.0, 152.6), (6.0, 152.6),
           (6.0, 104.0), (1.6, 100.0), (1.6, 96.0), (2.65, 96.0), (2.65, 92.0)]
CLOSURE = [(14.3, 136.0), (15.9, 136.0), (16.3, 137.0), (16.3, 154.0), (15.6, 155.6), (3.3, 155.6), (3.3, 152.6), (14.3, 152.6), (14.3, 136.0)]

_ST = {}
def static_meshes():
    if 's' in _ST: return _ST['s']
    ms = []
    # 방: 세면대 상판(잘린 판), 뒤 타일 벽
    ms.append(box(600, 30, 220, 'cnt', pattern=counter_pat, outline=False, oid=900, clip=CLIPZ, cap='slab').xf(T(0, -15, -40)))
    ms.append(box(600, 500, 4, 'tile', pattern=tiles_wall, outline=False, oid=901).xf(T(0, 230, -150)))
    # 병, 하우징, 뚜껑(목 나사), 빨대, 스프링 받침
    ms.append(lathe(BOTTLE, 36, 'bot', clip=CLIPZ, cap='botc', oid=10, close=False))
    ms.append(lathe(HOUSING, 28, 'hous', clip=CLIPZ, cap='cerc', oid=30, close=False))
    ms.append(lathe(CLOSURE, 32, 'white', clip=CLIPZ, cap='cerc', oid=31, close=False))
    ms.append(tube(2.65, 1.95, 96.0 - TUBE_END, 14, 'hous', y0=TUBE_END, clip=CLIPZ, cap='cerc', oid=32))
    ms.append(tube(BORE_R, 4.0, 1.5, 24, 'hous', y0=SEAT_Y, clip=CLIPZ, cap='cerc', oid=34))
    _ST['s'] = ms
    return ms

def liq_lathe(prof, oid, n=24, mat='soap'):
    return lathe(prof, n, mat, clip=CLIPL, cap=mat if mat != 'soap' else 'soapc', oid=oid, close=False, outline=False)

def dyn_meshes(st, finger=True, palm=True):
    ms = []
    smm = STROKE * st['s']; gmm = GAPMM * st['gap']
    PB = PB0 - smm + gmm                 # 피스톤 아랫면(스템보다 틈만큼 늦게)
    ct = PB0 - smm                       # 스템 머리(위 문 마개) 윗면
    # --- 비누 ---
    LV = st['LV']
    prof = [(0.0, 1.6), (23.0, 1.6), (24.4, 3.4), (24.4, LV)]
    ys = [y for y in (104.5, 100.5, 92.0) if y < LV] + [TUBE_END]
    prof.append((obj_r(LV) + 0.02, LV))
    for y in ys: prof.append((obj_r(y) + 0.02, y))
    if LV <= TUBE_END + 0.2:
        prof = [(0.0, 1.6), (23.0, 1.6), (24.4, 3.4), (24.4, LV), (0.0, LV), (0.0, 1.6)]
    else:
        prof += [(0.0, TUBE_END), (0.0, 1.6)]
    ms.append(liq_lathe(prof, 20, 36, 'soapb'))
    TL = st['TL'] if st['TL'] is not None else 100.0
    if TL > TUBE_END + 0.5:
        top = min(TL, 96.0)
        p = [(0.0, TUBE_END), (1.95, TUBE_END), (1.95, top), (0.0, top), (0.0, TUBE_END)]
        ms.append(liq_lathe(p, 21, 12))
        if TL > 96.0:
            ms.append(liq_lathe([(0.0, 96.0), (1.6, 96.0), (1.6, min(TL, 100.0)), (0.0, min(TL, 100.0)), (0.0, 96.0)], 21, 12))
    # 방(피스톤 아래)
    ytop = PB if st['Vl'] is None else min(PB, 104.0 + st['Vl'] / AREA)
    if st['Vl'] is None or st['Vl'] > 1.0:
        if ytop > 104.2:
            ms.append(liq_lathe([(0.0, 100.0), (1.6, 100.0), (BORE_R, 104.0), (BORE_R, ytop), (0.0, ytop), (0.0, 100.0)], 22))
        elif st['Vl'] is None or st['Vl'] > 1.0:
            ms.append(liq_lathe([(0.0, 100.0), (1.6, 100.0), (1.6 + 1.1 * (ytop - 100.0), ytop), (0.0, ytop), (0.0, 100.0)], 22))
    # 스템 속·머리 물길
    if st['stem_liq']:
        ms.append(lathe([(0.0, ct), (1.2, ct), (1.2, NOZ_Y - smm), (0.0, NOZ_Y - smm), (0.0, ct)], 10, 'soap', clip=CLIPL, cap='soapc', oid=23, close=False, outline=False))
        ms.append(box(11.5, 2.6, 0.4, 'soap', oid=24, outline=False).xf(T(5.75, NOZ_Y - smm, 0.15)))
        ms.append(cyl(1.3, NOZ_X1 - 10.0, 10, 'soap', y0=0.0, clip=CLIPL, cap='soapc', oid=24, outline=False).xf(chain(T(10.0, NOZ_Y - smm, 0), Rz(-math.pi / 2))))
    else:
        ms.append(box(11.5, 2.6, 0.4, 'cerin', oid=24, outline=False).xf(T(5.75, NOZ_Y - smm, 0.15)))
    # --- 움직이는 부품 ---
    # 피스톤(고무 컵), 스템(속 빈 줄기), 스템 머리(위 문 마개)
    ms.append(tube(BORE_R - 0.02, 2.55, 5.0, 28, 'rub', y0=PB, clip=CLIPZ, cap='rub', oid=35))
    ms.append(tube(2.5, 1.2, (ACT_B + 6.0 - smm) - ct, 14, 'white', y0=ct, clip=CLIPZ, cap='cerc', oid=36))
    ms.append(cyl(4.6, 2.0, 20, 'white', y0=ct - 2.0, oid=37))
    # 펌프 머리(가운데 구멍) + 노즐
    act = [(2.5, ACT_B), (11.0, ACT_B), (11.0, ACT_B + 14.0), (9.6, ACT_B + 16.9), (6.0, ACT_B + 18.1), (0.0, ACT_B + 18.3),
           (0.0, NOZ_Y + 1.3), (1.3, NOZ_Y + 1.3), (1.3, ACT_B + 6.0), (2.5, ACT_B + 6.0), (2.5, ACT_B)]
    ms.append(lathe(act, 28, 'white', clip=CLIPZ, cap='cerc', oid=38, close=False).xf(T(0, -smm, 0)))
    noz = [(1.3, 0.0), (3.2, 0.0), (3.2, NOZ_X1 - 10.0 - 2.0), (2.6, NOZ_X1 - 10.0), (1.3, NOZ_X1 - 10.0), (1.3, 0.0)]
    ms.append(lathe(noz, 16, 'white', clip=CLIPZ, cap='cerc', oid=39, close=False).xf(chain(T(10.0, NOZ_Y - smm, 0), Rz(-math.pi / 2))))
    # 구슬(통째로, 반짝)
    if not st['noball'] or st['ball_y'] is not None:
        by = st['ball_y'] if st['ball_y'] is not None else BALL_Y0 + BALL_LIFT * st['ball']
        ms.append(sphere(BALL_R, 14, 'chrome', oid=33).xf(T(0, by, 0)))
    # 방울
    tipx, tipy = NOZ_X1, NOZ_Y - smm
    if st['blob'] > 0.01 or st['small'] > 0.01:
        v = st['blob'] if st['blob'] > 0.01 else st['small']
        r = max(1.0, BLOB_R * v ** (1 / 3))
        ms.append(sphere(r, 14, 'soap', oid=25).xf(chain(T(tipx + r * 0.55, tipy - 1.5 - r * 0.6, 0), Sc(1.0, 1.15, 1.0))))
    d = st['drop']
    if 0.0 <= d < 1.0 and palm:
        if d < 0.38:
            k = d / 0.38
            y = (tipy - 9.0) + (PALM_TOP + BLOB_R * 0.7 - (tipy - 9.0)) * k * k
            ms.append(sphere(BLOB_R, 14, 'soap', oid=26).xf(chain(T(tipx + 4.0, y, 0), Sc(1.0 - 0.15 * k, 1.0 + 0.3 * k, 1.0 - 0.15 * k))))
        else:
            k = (d - 0.38) / 0.62
            sq = 1.0 - 0.6 * eo(k / 0.15)
            rr = BLOB_R * (1.0 + 0.5 * eo(k / 0.2)) * (1.0 - 0.75 * sm((k - 0.35) / 0.65))
            ms.append(sphere(1.0, 14, 'soap', oid=26).xf(chain(T(tipx + 4.0, PALM_TOP + rr * sq * 0.5, 0), Sc(rr, rr * sq, rr))))
    # 손가락(머리 위를 누름), 손바닥
    if palm:
        ms.append(sphere(1.0, 20, 'skin', oid=51).xf(chain(T(*PALM), Sc(20.0, 5.0, 16.0))))
        for k in range(4):
            ms.append(cyl(3.6, 22.0, 10, 'skin', y0=0.0, oid=51).xf(chain(T(PALM[0] + 14.0, PALM[1] + 1.0, PALM[2] - 10.0 + k * 6.6), Rz(-math.pi / 2 + 0.12))))
    return ms

# =====================================================================
# 2D 도구(변기 편과 같은 모양)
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

HANDD = ["....######....", "....######....", "...########...", "..##########..", ".############.", ".############.",
         ".############.", "..##########..", "...########...", ".....###......", ".....###......", ".....###......",
         ".....###......", ".....###......", "......#......."]
SKIN = [hx('733e39'), hx('c28569'), hx('e4a672'), hx('ead4aa')]
SLEEVE = [hx('124e89'), hx('2f6db8')]
def draw_hand(img, x, y, sc=3):
    """검지로 누르는 손(도트 그림, 소매 포함). (x, y) = 손가락 끝."""
    H, W = img.shape[:2]; rows = HANDD; h = len(rows) * sc
    x0 = int(round(x - 6.5 * sc)); y0 = int(round(y - h))
    m = np.zeros((h + 4, 14 * sc + 4), bool)
    for j, r in enumerate(rows):
        for i, ch in enumerate(r):
            if ch == '#': m[2 + j * sc:2 + (j + 1) * sc, 2 + i * sc:2 + (i + 1) * sc] = True
    o = m | np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)
    yy, xx = np.nonzero(o)
    for (j, i) in zip(yy, xx):
        Y, X = y0 - 2 + j, x0 - 2 + i
        if not (0 <= Y < H and 0 <= X < W): continue
        if not m[j, i]: img[Y, X] = hx('c0cbdc') if (j + i) % 2 == 0 and j < 6 else INK; continue
        cj, ci = (j - 2) // sc, (i - 2) // sc
        if cj <= 1: c_ = SLEEVE[1] if ci < 8 else SLEEVE[0]
        elif cj >= 9:   # 검지
            c_ = SKIN[3] if ci == 5 else SKIN[2] if ci == 6 else SKIN[1]
            if cj >= 13: c_ = hx('ffffff') if ci == 5 else hx('e8b796')   # 손톱
        else:
            c_ = SKIN[3] if cj <= 3 and ci < 9 else SKIN[2] if ci < 10 else SKIN[1]
            if cj in (5, 7) and ci in (2, 3, 5, 6, 8, 9): c_ = SKIN[0]   # 접힌 손가락 금
        img[Y, X] = c_

PINK = hx('f6757a'); PINK_HI = hx('e8b796'); PINK_DK = hx('b55088')
DROP = ["..#..", ".###.", "#####", "#####", ".###."]
def droplet(img, x, y, col):
    H, W = img.shape[:2]
    for j, r in enumerate(DROP):
        for i, ch in enumerate(r):
            xx, yy = int(x) + i - 2, int(y) + j - 2
            if 0 <= xx < W and 0 <= yy < H and ch == '#': img[yy, xx] = col
    for (i, j) in ((1, 2), (1, 3)):
        xx, yy = int(x) + i - 2, int(y) + j - 2
        if 0 <= xx < W and 0 <= yy < H: img[yy, xx] = WHT

def pop(img, x, y, k, n=6, r0=3, r1=15, col=None):
    """이 편의 박 강세: 분홍 비누 방울이 '퐁' 하고 사방으로(k 0→1) + 고리."""
    col = PINK if col is None else col
    r = r0 + (r1 - r0) * k
    for i in range(n):
        a = -math.pi / 2 + i * 2 * math.pi / n + 0.3
        dx, dy = r * math.cos(a), r * math.sin(a) + 6 * k * k
        droplet(img, x + dx, y + dy, col if i % 2 else PINK_HI)
    if k < 0.45:
        rr = 2 + 9 * k
        for a in np.linspace(0, 2 * math.pi, 16, endpoint=False):
            xx, yy = int(round(x + rr * math.cos(a))), int(round(y + rr * math.sin(a)))
            if 0 <= xx < img.shape[1] and 0 <= yy < img.shape[0]: img[yy, xx] = WHT

def redx(img, x, y, s=4):
    for o in (-1, 0, 1):
        line2(img, x - s, y - s + o, x + s, y + s + o, INK); line2(img, x - s, y + s + o, x + s, y - s + o, INK)
    line2(img, x - s, y - s, x + s, y + s, hx('ff0044')); line2(img, x - s, y + s, x + s, y - s, hx('ff0044'))

def check(img, x, y, col=None):
    col = hx('63c74d') if col is None else col
    pts_ = [(x - 4, y), (x - 1, y + 3), (x + 5, y - 4)]
    for o in ((1, 1), (0, 1), (1, 0)):
        for i in range(2): line2(img, pts_[i][0] + o[0], pts_[i][1] + o[1], pts_[i + 1][0] + o[0], pts_[i + 1][1] + o[1], INK)
    for o in ((0, 0), (0, -1)):
        for i in range(2): line2(img, pts_[i][0] + o[0], pts_[i][1] + o[1], pts_[i + 1][0] + o[0], pts_[i + 1][1] + o[1], col)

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
    m = np.isin(fr.oid, oids)
    e = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
    img[e] = col

def flow(img, cam, pts3, anim, col=None, gap=8, size=3):
    """3D 경로(mm) 위를 움직이는 > 표시."""
    col = PINK_HI if col is None else col
    for a, b in zip(pts3[:-1], pts3[1:]):
        x0, y0 = P2(cam, a); x1, y1 = P2(cam, b)
        chevrons(img, x0, y0, x1, y1, anim, col, gap=gap, size=size)

# =====================================================================
# 카메라
# =====================================================================
def oshot(target, yaw, elev, ppu, lift=0):
    """ppu = 1mm당 칸 수. 렌더 단위 10mm."""
    half = 240.0 / (ppu * 10.0)
    y, e = math.radians(yaw), math.radians(elev)
    dv = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    fov = 2 * math.degrees(math.atan(half / 60.0))
    tg = np.asarray(target, float) * U
    if lift:
        f = -dv; r = np.cross(f, (0.0, 1.0, 0.0)); r /= np.linalg.norm(r); up = np.cross(r, f)
        tg = tg - up * (lift / (ppu * 10.0))
    return (tuple(tg + dv * 60.0), tuple(tg), fov)
EL = 14.4775
SHOT = {
    'iso':     oshot((12.0, 150.0, 0.0), 45, 30, 2.6, lift=-65),
    'side':    oshot((14.0, 140.0, 0.0), 0, EL, 2.3, lift=-65),
    'head':    oshot((10.0, 146.0, 0.0), 0, EL, 3.0, lift=-65),
    'chamber': oshot((2.0, 121.0, 0.0), 0, 0, 5.2, lift=-65),
    'twist':   oshot((12.0, 146.0, 0.0), 0, 0, 2.9, lift=-65),
    'wide':    oshot((14.0, 100.0, 0.0), 0, EL, 1.5, lift=-65),
    'tube':    oshot((4.0, 26.0, 0.0), 0, EL, 3.8, lift=-65),
}
def drift(sh, t, ax=0.5, ay=0.35):
    e, tg, fv = sh
    o = np.array([ax * math.sin(t * 0.8), ay * math.sin(t * 0.6 + 1.0), 0.0]) * U
    return (tuple(np.asarray(e) + o), tuple(np.asarray(tg) + o), fv)
def cam_lerp(a, b, k):
    return (tuple(lerp(a[0], b[0], k)), tuple(lerp(a[1], b[1], k)), float(lerp(a[2], b[2], k)))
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

def glide_cam(a, b, u, beat, nb=2):
    """glide_sh와 같은 시간표로 카메라를 만듦: 각도·배율도 연속으로(smooth_cam)."""
    return smooth_cam(a, b, u / (nb * beat)) if u < nb * beat else Cam(b[0], b[1], fov=b[2])

def glide_sh(a, b, u, beat, nb=2):
    """박(u=0)에서 시작해 nb박(기본 2박 = 1.7초) 동안 a → b로 부드럽게(ease-in-out), 그 뒤 b. 실제 시간 u 기준(박 몰림 없음)."""
    return cam_lerp(a, b, ease(u / (nb * beat))) if u < nb * beat else b
LIGHT2 = np.array([0.35, 0.75, 0.55]); LIGHT2 = LIGHT2 / np.linalg.norm(LIGHT2)
SCL = Sc(0.1)
def rend(ms, cam): return render([m.xf(SCL) for m in ms if m is not None], cam, M, bg=BG, light=LIGHT2)

# =====================================================================
# 공통 그림
# =====================================================================
def spring_pts(st):
    smm = STROKE * st['s']; gmm = GAPMM * st['gap']
    y0 = SEAT_Y + 1.5; y1 = PB0 - smm - 2.0
    n = 140; tt = np.linspace(0, 1, n); ang = tt * 2 * math.pi * 7.5
    P = np.stack([4.5 * np.cos(ang), y0 + (y1 - y0) * tt, 4.5 * np.sin(ang)], 1)
    return P, np.sin(ang) > 0

def draw_spring(fr, cam, st, col_hi=None):
    P, front = spring_pts(st)
    img = fr.col
    S = cam.proj(P * U)[0]
    hi = hx('e2e8f2') if col_hi is None else col_hi
    for i in range(len(P) - 1):
        c_ = hi if front[i] else hx('3c4250')
        if not front[i] and front[i + 1]: c_ = hx('8a93a6')
        line2(img, S[i][0], S[i][1], S[i + 1][0], S[i + 1][1], c_)

def scene(cam, st, t=0.0, finger=True, palm=True, extra=None):
    ms = list(static_meshes()) + dyn_meshes(st, False, palm)
    if extra: ms += extra
    fr = rend(ms, cam)
    bg_dots(fr, t)
    draw_spring(fr, cam, st)
    if finger:
        x, y = headp(cam, st); draw_hand(fr.col, x - 2, y - 1)
    return fr, fr.col

def flows(img, cam, st, anim):
    smm = STROKE * st['s']
    if st['flow_stem'] > 0.1:
        flow(img, cam, [(0, PB0 - smm + 1.0, 0), (0, NOZ_Y - smm, 0), (NOZ_X1 + 1, NOZ_Y - smm, 0)], anim)
    if st['flow_tube'] > 0.1:
        flow(img, cam, [(0, 12.0, 0), (0, min(PB0 - smm - 3, 124.0), 0)], anim)
    if st['flow_down'] > 0.1:
        flow(img, cam, [(0, 118.0 - smm * 0.6, 0), (0, 70.0, 0)], anim, col=hx('ff0044'))

def accent(cx): return math.exp(-cx.beat_since / 0.09)
def seg_db(cx): return 4 * (cx.cyc + cx.ph)
def seg_bi(cx): return min(3, int(round((cx.u - cx.beat_since) / cx.beat)))
def tip(cam, st):
    return P2(cam, (NOZ_X1 + 2.0, NOZ_Y - STROKE * st['s'], 0))
def ballp(cam, st):
    return P2(cam, (0, BALL_Y0 + BALL_LIFT * st['ball'], 0))
def gapp(cam, st):
    return P2(cam, (4.0, PB0 - STROKE * st['s'] + 0.5, 0))
def headp(cam, st):
    return P2(cam, (0, ACT_T - STROKE * st['s'], 0))

# =====================================================================
# 구간별
# =====================================================================
def draw_real(cx):
    u, t = cx.u, cx.t
    hq = u / (REAL_PERIOD / 2)          # 실제 시간: 한 번 누르고 떼기 = REAL_PERIOD(1초) = x 2칸
    x = hq % 2.0
    st = real_state(x)
    cam = Cam(*drift(SHOT['iso'], t, 0.5, 0.3)[:2], fov=SHOT['iso'][2])
    fr, img = scene(cam, st, t=t)
    flows(img, cam, st, u * 1.6)
    bi = int(hq + 1e-6) % 2; a = math.exp(-((hq % 1.0) * REAL_PERIOD / 2) / 0.09)   # 누름·뗌 순간마다 퐁
    if bi == 0:
        hx_, hy_ = headp(cam, st); pop(img, hx_ - 14, hy_ - 4, 1 - a)
    else:
        px, py = P2(cam, (NOZ_X1 + 5, PALM_TOP + 3, 0)); pop(img, px, py, 1 - a)
    # 계수기: 나온 양(mL)
    ml = DOSE * (st['blob'] if st['blob'] > 0 else (1.0 if 0 <= st['drop'] < 1 else 0.0))
    ptext(img, f'{ml:.1f}mL', 214, 182, PINK, 15, box_=True, center=True, border=PINK_DK)
    ptext(img, f'{int(hq / 2) % 2 + 1}번째', 52, 182, hx('fee761'), 12, box_=True, center=True, border=hx('a8780e'))
    cx.tag_xy = None
    return img

def draw_parts(cx):
    t = cx.t; db = seg_db(cx); bi = seg_bi(cx); a = accent(cx)
    st = rest()
    sh = glide_sh(SHOT['iso'], SHOT['side'], cx.u, cx.beat)
    cam = glide_cam(drift(SHOT['iso'], t, 0.3, 0.2), drift(SHOT['side'], t, 0.3, 0.2), cx.u, cx.beat)
    fr, img = scene(cam, st, t=t)
    sel = [(38, 39), None, (35, 37), (33,)][bi]
    if sel: outline_obj(img, fr, list(sel), hx('fee761'))
    if bi == 1: draw_spring(fr, cam, st, hx('fee761'))
    x, y = P2(cam, (-8.0, ACT_T - 2, 0)); callout(img, '머리', 40, 176, x, y, hx('fee761') if bi == 0 else hx('f77622'))
    x, y = P2(cam, (-4.5, 120.0, 0)); callout(img, '스프링', 38, 262, x, y, hx('fee761') if bi == 1 else hx('c0cbdc'))
    x, y = P2(cam, (5.5, PB0 + 2.5, 0)); callout(img, '피스톤', 232, 214, x, y, hx('fee761') if bi == 2 else hx('f6757a'))
    x, y = P2(cam, (1.6, BALL_Y0, 0)); callout(img, '구슬', 232, 318, x, y, hx('fee761') if bi == 3 else hx('86c8f0'))
    x, y = P2(cam, (-2.0, 50.0, 0)); callout(img, '빨대', 40, 372, x, y, hx('c0cbdc'))
    pos = [headp(cam, st), P2(cam, (0, 120.0, 0)), P2(cam, (0, PB0 + 2.5, 0)), ballp(cam, st)][bi]
    pop(img, pos[0], pos[1], 1 - a)
    cx.tag_xy = (8, 386)
    return img

def draw_press(cx):
    t = cx.t; db = seg_db(cx); bi = seg_bi(cx); a = accent(cx)
    st = press(db / 4.0)
    sh = glide_sh(SHOT['side'], SHOT['head'], cx.u, cx.beat)
    cam = glide_cam(drift(SHOT['side'], t, 0.15, 0.1), drift(SHOT['head'], t, 0.15, 0.1), cx.u, cx.beat)
    fr, img = scene(cam, st, t=t, palm=False)
    flows(img, cam, st, db * 0.9)
    bx, by = ballp(cam, st); gx, gy = gapp(cam, st)
    hx_, hy_ = headp(cam, st)
    thick_arrow(img, hx_ - 30, hy_ - 14, hx_ - 30, hy_ + 8, hx('ffffff'), 5)
    ptext(img, '닫힘', bx - 34, by - 6, hx('f6757a'), 11, box_=True, center=True)
    if db >= 0.1: ptext(img, '열림', gx + 36, gy - 6, hx('63c74d'), 11, box_=True, center=True)
    if db >= 2.0:
        x, y = tip(cam, st); ptext(img, f'{DOSE * st["blob"]:.1f}mL', x + 10, y + 18, PINK, 12, box_=True, center=True, border=PINK_DK)
    spots = [(hx_, hy_ - 4), (bx, by), (gx, gy), tip(cam, st)]
    x, y = spots[bi]; pop(img, x, y, 1 - a)
    if bi == 1: redx(img, bx, by - 9, 3 + int(2 * a))
    cx.tag_xy = (8, 386)
    return img

def draw_release(cx):
    t = cx.t; db = seg_db(cx); bi = seg_bi(cx); a = accent(cx)
    st = release(db / 4.0); st['drop'] = -1.0
    cam = Cam(*drift(SHOT['head'], t, 0.15, 0.1)[:2], fov=SHOT['head'][2])
    fr, img = scene(cam, st, t=t, finger=False, palm=False)
    flows(img, cam, st, db * 0.9)
    bx, by = ballp(cam, st); gx, gy = gapp(cam, st); hx_, hy_ = headp(cam, st)
    thick_arrow(img, hx_ - 30, hy_ + 8, hx_ - 30, hy_ - 14, hx('63c74d'), 5)
    ptext(img, '열림', bx - 34, by - 6, hx('63c74d'), 11, box_=True, center=True)
    ptext(img, '닫힘', gx + 36, gy - 6, hx('f6757a'), 11, box_=True, center=True)
    if db >= 2.0:
        x, y = P2(cam, (0, 98.0, 0)); ptext(img, '쭉!', x + 30, y + 4, PINK, 15, box_=True, center=True, border=PINK_DK)
    spots = [(hx_, hy_ - 4), (bx, by), P2(cam, (0, 99.0, 0)), P2(cam, (0, (PB0 - STROKE * st['s'] + 104) / 2, 0))]
    x, y = spots[bi]; pop(img, x, y, 1 - a)
    if bi == 1: star(img, bx, by, 3 + 6 * a)
    cx.tag_xy = (8, 386)
    return img

def draw_valves(cx):
    t = cx.t; db = seg_db(cx); bi = seg_bi(cx); a = accent(cx)
    x = db % 2.0
    st = press(x) if x < 1.0 else release(x - 1.0)
    st['drop'] = -1.0; st['blob'] = 0.0
    sh = glide_sh(SHOT['head'], SHOT['chamber'], cx.u, cx.beat)
    cam = glide_cam(drift(SHOT['head'], t, 0.08, 0.05), drift(SHOT['chamber'], t, 0.08, 0.05), cx.u, cx.beat)
    fr, img = scene(cam, st, t=t, finger=False, palm=False)
    flows(img, cam, st, db * 0.9)
    bx, by = ballp(cam, st); gx, gy = gapp(cam, st)
    pressing = x < 1.0
    callout(img, '위 문', 226, 200, gx + 4, gy, hx('63c74d') if pressing else hx('f6757a'))
    callout(img, '아래 문', 214, 372, bx + 6, by, hx('f6757a') if pressing else hx('63c74d'))
    ptext(img, '열림' if pressing else '닫힘', 226, 214, hx('63c74d') if pressing else hx('f6757a'), 11, box_=False, center=True)
    ptext(img, '닫힘' if pressing else '열림', 214, 386, hx('f6757a') if pressing else hx('63c74d'), 11, box_=False, center=True)
    x0, y0 = P2(cam, (-BORE_R - 2.5, BALL_Y0 - BALL_R, 0)); x1, y1 = P2(cam, (-BORE_R - 2.5, BALL_Y0 + BALL_R, 0))
    for yy in range(int(y1), int(y0) + 1): img[yy, int(x0)] = hx('fee761')
    img[int(y0), int(x0) - 2:int(x0) + 3] = hx('fee761'); img[int(y1), int(x0) - 2:int(x0) + 3] = hx('fee761')
    ptext(img, '4mm', x0 - 18, (y0 + y1) / 2 - 6, hx('fee761'), 11, box_=True, center=True)
    if pressing: pop(img, gx, gy, 1 - a); star(img, gx, gy, 2 + 5 * a)
    else: pop(img, bx, by, 1 - a); star(img, bx, by, 2 + 5 * a)
    cx.tag_xy = None
    return img

def draw_noball(cx):
    t = cx.t; db = seg_db(cx); bi = seg_bi(cx); a = accent(cx)
    if db < 2.0:
        st = press(db / 2.0); st['noball'] = True; st['flow_stem'] = 0.0; st['blob'] = 0.0; st['flow_down'] = 1.0 if 0.02 < db < 1.95 else 0.0
    else:
        f = db - 2.0
        st = press(min(1.0, max(0.0, (f - 0.15) / 1.85)))
        if f < 0.3: st['ball_y'] = 124.0 - (124.0 - BALL_Y0) * (f / 0.3) ** 2; st['noball'] = True; st['flow_stem'] = 0.0
    st['drop'] = -1.0
    sh = glide_sh(SHOT['chamber'], SHOT['twist'], cx.u, cx.beat)
    cam = glide_cam(drift(SHOT['chamber'], t, 0.1, 0.08), drift(SHOT['twist'], t, 0.1, 0.08), cx.u, cx.beat)
    fr, img = scene(cam, st, t=t, finger=db >= 0.0, palm=False)
    flows(img, cam, st, db * 0.9)
    bx, by = P2(cam, (0, BALL_Y0, 0)); x, y = tip(cam, st)
    if db < 2.0:
        callout(img, '구슬 없음', 60, 352, bx - 3, by, hx('f6757a'))
        redx(img, x + 10, y, 4 + int(2 * a))
        ptext(img, '안 나옴', x - 4, y + 16, hx('f6757a'), 12, box_=True, center=True)
        ptext(img, '도로 내려감', 196, 360, hx('ff0044'), 11, box_=True, center=True)
        spots = [P2(cam, (0, 96.0, 0)), P2(cam, (0, 88.0, 0))]
        px, py = spots[min(1, bi)]; pop(img, px, py, 1 - a, col=hx('ff0044'))
    else:
        check(img, x + 12, y - 2)
        if bi == 2: star(img, bx, by, 3 + 6 * a)
        ptext(img, '쭉!', x - 2, y + 18, PINK, 12, box_=True, center=True, border=PINK_DK)
        spots = {2: (bx, by), 3: tip(cam, st)}
        px, py = spots[bi]; pop(img, px, py, 1 - a)
    cx.tag_xy = (8, 386)
    return img

def prime_state(db):
    k = int(db // 2.0); x = db - 2.0 * k
    st = rest(); st['drop'] = -1.0
    if k == 0:
        if x < 1.0:
            st = press(x); st['Vl'] = 0.0; st['TL'] = LV0; st['stem_liq'] = False; st['blob'] = 0.0; st['flow_stem'] = 0.0
            st['puff'] = 1.0 if 0.05 < x < 0.98 else 0.0
        else:
            f = x - 1.0; st = release(f); st['TL'] = LV0 + (100.0 - LV0) * min(1.0, f / 0.3); st['Vl'] = 1450.0 * max(0.0, (f - 0.3) / 0.7)
            st['stem_liq'] = False; st['drop'] = -1.0; st['flow_tube'] = 1.0 if 0.02 < f < 0.95 else 0.0
    else:
        if x < 1.0:
            st = press(x); st['Vl'] = 1450.0; st['stem_liq'] = False; st['blob'] = 0.0; st['flow_stem'] = 0.0
            smm = STROKE * x; vc = AREA * (PB0 - smm - 2.0 - 104.0)
            over = 1450.0 - vc
            st['puff'] = 1.0 if over < 0 and x > 0.05 else 0.0
            if over > 0: st['small'] = min(1.0, over / (DOSE * 1000)); st['stem_liq'] = True; st['flow_stem'] = 1.0
        else:
            f = x - 1.0; st = release(f); st['Vl'] = 1357.0 + 1810.0 * eo(f / 0.9) if f < 0.9 else None
            st['drop'] = -1.0; st['small'] = 0.0
    return st

def draw_prime(cx):
    t = cx.t; db = seg_db(cx); bi = seg_bi(cx); a = accent(cx)
    st = prime_state(db)
    sh = glide_sh(SHOT['twist'], SHOT['head'], cx.u, cx.beat)
    cam = glide_cam(drift(SHOT['twist'], t, 0.12, 0.08), drift(SHOT['head'], t, 0.12, 0.08), cx.u, cx.beat)
    fr, img = scene(cam, st, t=t, palm=False)
    flows(img, cam, st, db * 0.9)
    x, y = tip(cam, st)
    if st['puff'] > 0.5:
        for i in range(3):
            ph = (db * 2.0 + i / 3) % 1.0
            star(img, x + 4 + 16 * ph, y - 2 + 6 * math.sin(i * 2.1), 1 + int(2 * (1 - ph)), WHT)
        ptext(img, '푹!', x + 4, y + 16, WHT, 15, box_=True, center=True, border=hx('5a6988'))
    # 방 속 공기 표시
    smm = STROKE * st['s']
    if st['Vl'] is not None:
        lvl = min(PB0 - smm - 2.0, 104.0 + st['Vl'] / AREA)
        if lvl < PB0 - smm - 3.0:
            cxp, cyp = P2(cam, (0, (lvl + PB0 - smm - 2.0) / 2, 0))
            ptext(img, '공기', cxp - 40, cyp - 6, hx('c0cbdc'), 11, box_=True, center=True)
    tl = st['TL'] if st['TL'] is not None else 100.0
    lx, ly = P2(cam, (-9.0, min(tl, 100.0), 0))
    spots = [tip(cam, st), P2(cam, (0, 99.0, 0)), tip(cam, st), P2(cam, (0, 112.0, 0))]
    px, py = spots[bi]; pop(img, px, py, 1 - a, col=WHT if bi == 0 else None)
    ptext(img, f'{db // 2 + 1:.0f}번째', 52, 182, hx('fee761'), 12, box_=True, center=True, border=hx('a8780e'))
    cx.tag_xy = (8, 386)
    return img

def vol_mesh(st):
    smm = STROKE * st['s']
    return [tube(BORE_R + 1.6, BORE_R + 1.0, STROKE, 28, 'vol', y0=PB0 - STROKE, oid=700, outline=True)]

def draw_volume(cx):
    t = cx.t; db = seg_db(cx); bi = seg_bi(cx); a = accent(cx)
    if db < 2.0:
        st = press(min(1.0, db / 1.6)); st['drop'] = -1.0
        sh = glide_sh(SHOT['head'], SHOT['chamber'], cx.u, cx.beat)
        cam = glide_cam(drift(SHOT['head'], t, 0.08, 0.05), drift(SHOT['chamber'], t, 0.08, 0.05), cx.u, cx.beat)
        fr, img = scene(cam, st, t=t, finger=False, palm=False)
        # 행정 16mm 원기둥(노랑 틀) + 치수
        x0, ya = P2(cam, (-BORE_R, PB0, 0)); x1, yb = P2(cam, (BORE_R, PB0 - STROKE, 0))
        k = min(1.0, db / 1.6)
        yk = ya + (yb - ya) * k
        for xx in range(int(x0), int(x1) + 1):
            for yy in (int(ya), int(yk)):
                img[yy, xx] = hx('fee761')
        for yy in range(int(ya), int(yk) + 1):
            img[yy, int(x0)] = hx('fee761'); img[yy, int(x1)] = hx('fee761')
            if (yy + int(db * 8)) % 4 == 0: img[yy, int(x0) + 1:int(x1)] = img[yy, int(x0) + 1:int(x1)] * 0.5 + hx('fee761') * 0.5
        xr = x1 + 30
        for yy in range(int(ya), int(yb) + 1): img[yy, int(xr)] = hx('fee761')
        img[int(ya), int(xr) - 3:int(xr) + 4] = hx('fee761'); img[int(yb), int(xr) - 3:int(xr) + 4] = hx('fee761')
        ptext(img, '16mm', xr + 22, (ya + yb) / 2 - 6, hx('fee761'), 12, box_=True, center=True)
        yd = yb + 22
        line2(img, x0, yd, x1, yd, hx('fee761')); img[int(yd) - 3:int(yd) + 4, int(x0)] = hx('fee761'); img[int(yd) - 3:int(yd) + 4, int(x1)] = hx('fee761')
        ptext(img, '지름 12mm', (x0 + x1) / 2, yd + 6, hx('fee761'), 12, box_=True, center=True)
        if db >= 1.0: ptext(img, f'= {DOSE:.1f}mL', 70, 214, PINK, 15, box_=True, center=True, border=PINK_DK)
        spots = [((x0 + x1) / 2, ya), ((x0 + x1) / 2, yk)]
        px, py = spots[min(1, bi)]; pop(img, px, py, 1 - a, col=hx('fee761'))
    else:
        f = db - 2.0
        st = rest(); st['LV'] = LV0 - 30.0 * eo(f / 1.8)
        sh = glide_sh(SHOT['chamber'], SHOT['wide'], cx.u - 2 * cx.beat, cx.beat)   # 2박째부터 2박 동안 물러남
        cam = glide_cam(drift(SHOT['chamber'], t, 0.3, 0.2), drift(SHOT['wide'], t, 0.3, 0.2), cx.u - 2 * cx.beat, cx.beat)
        fr, img = scene(cam, st, t=t, finger=False, palm=False)
        n = int(138 * eo(f / 1.8))
        ptext(img, f'{n}번', 214, 214, hx('fee761'), 15, box_=True, center=True, border=hx('a8780e'))
        ptext(img, '250mL ÷ 1.8mL', 214, 186, hx('c0cbdc'), 11, box_=True, center=True)
        xl, yl = P2(cam, (26.0, st['LV'], 0))
        if 0 <= yl < img.shape[0] and 0 <= xl < img.shape[1] - 12: img[int(yl), int(xl) + 2:int(xl) + 12] = PINK_HI   # 카메라가 물러나는 중엔 화면 밖일 수 있음
        spots = {2: P2(cam, (0, st['LV'], 0)), 3: (214, 222)}
        px, py = spots[min(3, max(2, bi))]; pop(img, px, py, 1 - a)   # 박 경계 부동소수 오차로 bi가 1로 읽혀도 안전하게
    cx.tag_xy = (8, 380)
    return img

def draw_last(cx):
    t = cx.t; db = seg_db(cx); bi = seg_bi(cx); a = accent(cx)
    st = rest(); st['drop'] = -1.0
    wob = 0.9 * math.sin(db * math.pi * 2.0)
    st['LV'] = 3.6 + (0.5 * wob if db < 2.0 else 0.0)
    st['TL'] = TUBE_END + 0.6
    sh = glide_sh(SHOT['wide'], SHOT['tube'], cx.u, cx.beat)
    cam = glide_cam(drift(SHOT['wide'], t, 0.1, 0.06), drift(SHOT['tube'], t, 0.1, 0.06), cx.u, cx.beat)
    fr, img = scene(cam, st, t=t, finger=False, palm=False)
    # 빨대 속: 비누 덩이와 공기가 번갈아 올라감(2D)
    if db < 2.0:
        for i in range(5):
            ph = (db * 0.9 + i / 5) % 1.0
            y0 = TUBE_END + 1.0 + ph * 70.0
            x0, ya = P2(cam, (-1.6, y0, 0)); x1, yb = P2(cam, (1.6, y0 + 4.0, 0))
            img[int(yb):int(ya), int(x0):int(x1) + 1] = PINK if i % 2 else hx('f2e4c8')
        x, y = P2(cam, (0, TUBE_END, 0))
        ptext(img, '쉭쉭!', 200, 214 - 3 * a, WHT, 15, box_=True, center=True, border=hx('5a6988'))
        for i in range(4):
            ph = (db * 1.5 + i * 0.25) % 1.0
            star(img, x + 10 + 6 * i, y - 6 - 30 * ph, 1 + int(2 * (1 - ph)), WHT)
        pop(img, x, y - 4, 1 - a, col=WHT)
    else:
        x, y = P2(cam, (0, TUBE_END, 0)); xb, yb = P2(cam, (0, 1.5, 0))
        check(img, x + 14, y - 8)
        for yy in range(int(y), int(yb) + 1): img[yy, int(x) + 22] = hx('fee761')
        ptext(img, '바닥 1.5mm 위', 196, 330, hx('fee761'), 11, box_=True, center=True)
        callout(img, '빨대 끝', 70, 330, x - 3, y, hx('86c8f0'))
        pop(img, x, y, 1 - a)
    cx.tag_xy = (8, 230)
    return img

def draw_recap(cx):
    t = cx.t; db = seg_db(cx); bi = seg_bi(cx); a = accent(cx)
    if db < 2.0: st = press(db / 2.0); st['drop'] = -1.0
    else: st = release((db - 2.0) / 2.0); st['drop'] = min(1.0, (db - 2.0) / 1.6)
    sh = glide_sh(SHOT['tube'], SHOT['side'], cx.u, cx.beat)
    cam = glide_cam(drift(SHOT['tube'], t, 0.3, 0.2), drift(SHOT['side'], t, 0.3, 0.2), cx.u, cx.beat)
    fr, img = scene(cam, st, t=t)
    flows(img, cam, st, db * 0.9)
    hx_, hy_ = headp(cam, st)
    if db < 2.0:
        x, y = tip(cam, st); ptext(img, '밀기', x + 10, y - 30, hx('f6757a'), 12, box_=True, center=True)
        thick_arrow(img, hx_ - 34, hy_ - 12, hx_ - 34, hy_ + 10, hx('f6757a'), 5)
    else:
        x, y = P2(cam, (0, 96.0, 0)); ptext(img, '빨기', x + 46, y, hx('86c8f0'), 12, box_=True, center=True)
        thick_arrow(img, x + 18, y + 14, x + 18, y - 14, hx('86c8f0'), 5)
    spots = [(hx_, hy_ - 4), tip(cam, st), ballp(cam, st), P2(cam, (NOZ_X1 + 5, PALM_TOP + 3, 0))]
    px, py = spots[bi]; pop(img, px, py, 1 - a)
    cx.tag_xy = None
    return img

def draw_end(cx):
    t = cx.t; db = seg_db(cx); a = accent(cx)
    st = rest()
    sh = glide_sh(SHOT['side'], SHOT['iso'], cx.u, cx.beat)
    cam = glide_cam(drift(SHOT['side'], t, 0.5, 0.3), drift(SHOT['iso'], t, 0.5, 0.3), cx.u, cx.beat)
    fr, img = scene(cam, st, t=t)
    hx_, hy_ = headp(cam, st)
    if a > 0.2: star(img, hx_ - 14, hy_ - 4, 2 + 4 * a)
    cx.tag_xy = None
    return img

def draw3(cx):
    sid = cx.seg['id']
    return {'real': draw_real, 'parts': draw_parts, 'press': draw_press, 'release': draw_release, 'valves': draw_valves,
            'noball': draw_noball, 'prime': draw_prime, 'volume': draw_volume, 'last': draw_last, 'recap': draw_recap}.get(sid, draw_end)(cx)
