"""볼펜 딸깍 편(2세대, 3D 도트). 노크식 볼펜의 회전 캠 장치 절개도. 단위 1 = 1mm, 실제 비율(근사):
  펜 길이 약 131mm, 몸통 바깥지름 10mm / 안지름 7.6mm (일반 노크식 볼펜 크기, 파커 조터 약 129mm급)
  펜심 바깥지름 3mm, 끝 공 지름 0.7mm(텅스텐 카바이드: Wikipedia Ballpoint pen / Bic Cristal)
  장치: 버튼 막대(플런저) 아래 톱니 8개, 회전 캠의 돌기 4개, 몸통 안 홈 기둥 4개(긴 홈 4 + 기둥 끝 짧은 홈 4)
  → 멈춤 자리 8칸(45°마다), 딸깍 한 번에 캠이 1/8바퀴(45°). 심 나오는 길이(행정) 3.5mm.
  (구조: pens.com 'parts of a pen' 캠의 홈·비탈·턱, US 3,051,132 깊은 홈과 얕은 턱이 번갈아 있는 회전 걸쇠)
비트: beats/s-pen 84bpm 14마디(박 0.714초). CYCLE_BEATS=4(한 사이클 = 한 마디), 모든 구간 1마디."""
import numpy as np, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import *
from PIL import Image, ImageDraw, ImageFont

ENGINE3 = True
SCENE_Y = 120
CYCLE_BEATS = 4
BPM = 84               # 노래 beats/s-pen
BEAT = 60 / BPM
REAL_PERIOD = CYCLE_BEATS * BEAT   # 실제 속도 구간: 한 마디(2.86초)에 4번 딸깍(딸깍 동작은 실제 0.12초)
PRESS_S = 0.1          # 실제 누름 약 0.1초(가정)
LOOP_MODE = 'cycle'
NEXT_TEXT = '다음 원리: 냉장고는 차가움을 어떻게 만들까?'
SLOW = f'1/{2 * BEAT / PRESS_S:.0f} 속도'     # 누름 0.1초를 2박(1.43초)으로 → 1/14

TC = {'plunger': (90, 110, 150), 'cam': (200, 100, 30), 'spline': (40, 100, 190), 'spring': (100, 110, 130),
      'out': (50, 150, 70), 'in': (200, 60, 60), 'ball': (60, 130, 190), 'ink': (40, 80, 170), 'latch': (150, 80, 170),
      'calc': (200, 150, 30)}
SEGMENTS = [
    dict(id='real', bars=1, label='실제 속도', sub='노크식 볼펜 절개도 · 실제 비율',
         caps=[(0, '딸깍 한 번에', '1/8바퀴 돈다', 'Each click turns a cam 1/8')]),
    dict(id='parts', bars=1, label='구조', sub='버튼 아래를 반으로 자르면',
         caps=[(0, '버튼 아래 숨은', '회전 캠', 'Hidden under the button: a cam')],
         tags=[(0, 1, '버튼 막대|PLUNGER', TC['plunger']), (1, 2, '회전 캠|ROTATING CAM', TC['cam']),
               (2, 3, '몸통 홈|BARREL SPLINES', TC['spline']), (3, 4, '펜심|REFILL', TC['spring'])]),
    dict(id='unroll', bars=1, label='펼친 그림', sub='원통 안쪽을 쭉 펼치면',
         caps=[(0, '원통을 펼치면', '홈이 길고 짧게', 'Unrolled: long and short slots'),
               (2, '캠 돌기가', '어디 걸리느냐!', 'It is all about where the lug rests')],
         tags=[(0, 1, '긴 홈|LONG SLOT', TC['in']), (1, 2, '짧은 홈|SHORT SLOT', TC['out']),
               (2, 3, '버튼 톱니|PLUNGER TEETH', TC['plunger']), (3, 4, '캠 돌기|CAM LUG', TC['cam'])]),
    dict(id='click1', bars=1, label=SLOW, sub='1번째 딸깍 · 펼친 그림',
         caps=[(0, '누르면 캠이 내려가', '비스듬히 밀린다', 'Press: the slanted teeth push it sideways'),
               (2, '놓으면 짧은 홈에', '턱! 심이 나옴', 'Release: it lands in a short slot')],
         tags=[(0, 2, '1 누름|PRESS', TC['plunger']), (2, 4, '2 걸림|LATCH', TC['out'])]),
    dict(id='click2', bars=1, label=SLOW, sub='2번째 딸깍 · 펼친 그림',
         caps=[(0, '한 번 더 누르면', '옆 칸으로 밀리고', 'Press again: pushed to the next slot'),
               (2, '긴 홈으로 쑥', '심이 들어감', 'Long slot: the tip goes back in')],
         tags=[(0, 2, '3 누름|PRESS', TC['plunger']), (2, 4, '4 풀림|RELEASE', TC['in'])]),
    dict(id='spring', bars=1, label='확대', sub='펜 앞쪽 · 스프링',
         caps=[(0, '스프링은 늘', '심을 위로 민다', 'The spring always pushes the refill up'),
               (2, '심이 나오는 길이', '약 3.5mm', 'Tip travel: about 3.5 mm')],
         tags=[(0, 2, '심 나옴|TIP OUT', TC['out']), (2, 4, '심 들어감|TIP IN', TC['in'])]),
    dict(id='twist', bars=1, label='반전', sub='캠만 꺼내 보면',
         caps=[(0, '반전! 캠은', '한쪽으로만 돈다', 'Twist: the cam only turns one way'),
               (2, '8번 딸깍하면', '딱 한 바퀴', '8 clicks = one full turn')]),
    dict(id='decide', bars=1, label='핵심', sub='누를 때 vs 뗄 때',
         caps=[(0, '누르는 순간엔', '더 깊이 나온다', 'While pressed it overshoots'),
               (2, '심이 걸리는 건', '손을 뗄 때', 'It only latches on release')],
         tags=[(0, 2, '누름|PRESSED', TC['plunger']), (2, 4, '뗌|RELEASED', TC['out'])]),
    dict(id='tip', bars=1, label='끝 확대', sub='펜 끝 · 약 60배',
         caps=[(0, '끝의 공은', '지름 0.7mm', 'The ball: 0.7 mm across'),
               (2, '텅스텐 카바이드', '아주 단단한 공', 'A very hard tungsten carbide ball')],
         tags=[(0, 4, '공|BALL 0.7mm', TC['ball'])]),
    dict(id='tip2', bars=1, label='끝 확대', sub='잉크가 나오는 길',
         caps=[(0, '공이 굴러가며', '잉크를 바른다', 'The rolling ball spreads the ink'),
               (2, '공이 구멍을 막아', '잉크가 안 마름', 'The ball also seals the ink')],
         tags=[(0, 2, '잉크|INK', TC['ink']), (2, 4, '마개 역할|SEAL', TC['ball'])]),
    dict(id='latch', bars=1, label='같은 원리', sub='누름 걸쇠(푸시-푸시)',
         caps=[(0, '서랍 누름 걸쇠도', '같은 원리', 'Push-push latches: same idea'),
               (2, '누르면 걸리고', '또 누르면 풀림', 'Push to lock, push to open')],
         tags=[(0, 2, '걸림|LOCK', TC['latch']), (2, 4, '풀림|OPEN', TC['latch'])]),
    dict(id='calc', bars=1, label='비교', sub='심 넣은 펜 vs 뺀 펜',
         caps=[(0, '심이 들어가면', '버튼이 더 높다', 'Tip in: the button sits higher'),
               (2, '차이 3.5mm =', '홈 길이 차이', 'Gap = long slot minus short slot')],
         tags=[(0, 4, '3.5mm|LONG - SHORT', TC['calc'])]),
    dict(id='recap', bars=1, label='정리', sub='딸깍 두 번 = 한 세트',
         caps=[(0, '누르고 돌고 턱', '누르고 돌고 쑥', 'Click: turn, latch. Click: turn, release'),
               (2, '작은 캠 하나가', '딸깍의 비밀!', 'One tiny cam is the secret')]),
    dict(id='end', bars=1, label='원리 #27', sub='집 속 · 비트 머신'),
]
_TW = [0.0, 0.25, 0.5, 0.625, 0.75, 0.8125, 0.875, 0.9375]   # 반전 구간 딸깍 위상(8번)
SFX = {
    # 이 편 소리 성격: '딸(click, 누름) - 깍(tick, 뗌)' 두 박자, 짧은 홈에 걸릴 땐 쿵(clunk), 들어갈 땐 휙(whoosh)
    'real': sum([[(b, 'click', 1.0), (b + 0.03, 'tick', 0.8)] for b in (0.0, 0.25, 0.5, 0.75)], []),
    'parts': [(0.0, 'tick', 0.8), (0.25, 'tick', 0.8), (0.5, 'tick', 0.8), (0.75, 'tick', 0.8)],
    'unroll': [(0.0, 'whoosh', 0.6), (0.25, 'tick', 0.9), (0.5, 'tick', 0.9), (0.75, 'tick', 0.9)],
    'click1': [(0.0, 'click', 0.9), (0.25, 'tick', 0.8), (0.5, 'whoosh', 0.4), (0.75, 'clunk', 0.9), (0.76, 'tick', 1.0)],
    'click2': [(0.0, 'click', 0.9), (0.25, 'tick', 0.8), (0.5, 'whoosh', 0.4), (0.75, 'whoosh', 0.8), (0.76, 'click', 0.8)],
    'spring': [(0.0, 'click', 1.0), (0.05, 'tick', 0.6), (0.25, 'tick', 0.7), (0.5, 'click', 1.0), (0.55, 'whoosh', 0.6), (0.75, 'tick', 0.7)],
    'twist': [(p, 'click', 0.9) for p in _TW],
    'decide': [(0.0, 'click', 0.9), (0.25, 'buzz', 0.4), (0.5, 'clunk', 0.9), (0.51, 'tick', 0.9), (0.75, 'tick', 0.7)],
    'tip': [(0.0, 'hiss', 0.5), (0.25, 'tick', 0.6), (0.5, 'hiss', 0.5), (0.75, 'tick', 0.6)],
    'tip2': [(0.0, 'hiss', 0.5), (0.25, 'tick', 0.6), (0.5, 'whoosh', 0.5), (0.75, 'click', 0.7)],
    'latch': [(0.0, 'clunk', 0.8), (0.25, 'click', 0.9), (0.5, 'clunk', 0.8), (0.75, 'whoosh', 0.7)],
    'calc': [(0.0, 'tick', 0.9), (0.25, 'tick', 0.9), (0.5, 'click', 0.8), (0.75, 'tick', 0.9)],
    'recap': [(0.0, 'click', 1.0), (0.25, 'clunk', 0.8), (0.5, 'click', 1.0), (0.75, 'whoosh', 0.7)],
    'end': [(0.0, 'click', 0.6), (0.25, 'click', 0.6), (0.5, 'click', 0.6), (0.75, 'click', 1.0), (0.78, 'tick', 0.8)],
}

# =====================================================================
# 재료
# =====================================================================
M = dict(MATS)
M.update({
    'cerc':  ramp('5a3a3a', 'a07860', 'e8d2b0', 'f2e4c8', 'fbf3e2', 'ffffff'),    # 잘린 플라스틱 단면(크림색)
    'barrel': ramp('0a1636', '122a62', '1a4496', '2a66c4', '4e92e6', 'b4dcff'),   # 파란 몸통
    'barc':  ramp('124e89', '2f6db8', '4e92e6', '86c8f0', 'c8e8ff', 'ffffff'),    # 몸통 단면(밝은 파랑)
    'cam':   ramp('3a1404', '7a2e08', 'be4a2f', 'f77622', 'feae34', 'fee761'),    # 회전 캠(주황)
    'mark':  ramp('2e0810', '5e101c', 'a22633', 'e43b44', 'ff7a7a', 'ffd0d0'),    # 표시 돌기(빨강)
    'plng':  ramp('2a2e40', '4e5468', '7c8498', 'aab2c4', 'd4dae6', 'ffffff'),    # 버튼 막대(흰 플라스틱)
    'refill': ramp('3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'e8eef6', 'ffffff'),  # 반투명 펜심
    'ink':   ramp('0a1030', '10204a', '124e89', '2f6db8', '4e92e6', '86c8f0'),
    'chrome': ramp('16181f', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff'),
    'carb':  ramp('16181f', '262b44', '3a4466', '5a6988', '8b9bb4', 'e8eef6'),    # 텅스텐 카바이드(진한 회색)
    'paper': ramp('5a6988', '8b9bb4', 'c0cbdc', 'e8eef6', 'f4f6fa', 'ffffff'),
    'desk':  ramp('1a120e', '3e2731', '5a3a3a', '733e39', '8b5a4a', 'b86f50'),
    'skin':  ramp('3e2731', '733e39', 'b86f50', 'c28569', 'e4a672', 'ead4aa'),
    'wood':  ramp('3e2731', '5a3a3a', '733e39', 'b86f50', 'c28569', 'e4a672'),
    'latch': ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),
})
M['_shiny'] = set(MATS['_shiny']) | {'chrome', 'plng', 'carb'}

# =====================================================================
# 치수(mm)와 장치 운동
# =====================================================================
U = 0.1
R_SPL = 3.4                       # 펼친 그림 기준 반지름(홈 기둥 안쪽 면 근처)
PITCH = R_SPL * math.pi / 4       # 멈춤 자리 간격 45° = 2.67mm(호 길이)
WS, LW = 1.1, 0.9                 # 홈 폭, 캠 돌기 폭(호 길이)
SL = 0.9 / (PITCH - WS)           # 비탈 기울기(기둥 끝·버튼 톱니 같음) ≈ 0.57(약 30°)
YB = 100.0                        # 홈 기둥 끝 비탈의 낮은 끝
RISE = SL * (PITCH - WS)          # 0.9
YST = 103.0                       # 짧은 홈 천장(캠 돌기 꼭대기가 여기 걸리면 심 나옴)
YRT = 112.0                       # 홈 기둥 윗끝
LT_LONG = YST + 3.5               # 긴 홈에서 돌기 높이(버튼 멈춤으로 정해짐) → 심 들어감
XV0 = -0.5 * PITCH + LW / 2       # 버튼 톱니 수직면 위치(호 길이)
RISE_P = SL * PITCH               # 버튼 톱니 높이 1.53
PB_LOW = 99.1                     # 끝까지 눌렀을 때 톱니 아래 끝
TIP_OFF = 108.0                   # 공 중심 = 돌기 꼭대기 - 108
NOSE = -3.0                       # 앞쪽 구멍
BAR_TOP = 118.0
LUG_R0, LUG_R1 = 2.3, 3.65
SPL_R0, SPL_R1 = 3.0, 3.85
CRN_R0, CRN_R1 = 1.6, 2.95
STROKE = 3.5

def sm(f):
    f = min(1.0, max(0.0, f)); return f * f * (3 - 2 * f)
def eo(f, p=2.2):
    f = min(1.0, max(0.0, f)); return 1 - (1 - f) ** p

def ribbot(u):
    """홈 기둥 아래 끝 높이(펼친 호 길이 u). 긴 홈(채널)은 열려 있음."""
    w = u % (2 * PITCH)
    if w < WS / 2 or w > 2 * PITCH - WS / 2: return 1e9
    if w < PITCH - WS / 2: return YB + SL * (w - WS / 2)
    if w <= PITCH + WS / 2: return YST
    return YB + SL * (w - PITCH - WS / 2)

def crel(u):
    """버튼 톱니 아래면 높이 - PB (호 길이 u)."""
    return SL * ((u - XV0) % PITCH)

_US = np.linspace(-LW / 2, LW / 2, 9)
def lt_max(x, PB):
    """돌기 꼭대기(오른쪽 모서리) 최대 높이: 기둥과 톱니에 안 겹치게. 돌기 윗면은 왼쪽이 0.5mm 낮은 비탈."""
    best = 1e9
    for du in _US:
        off = 0.5 * (du - LW / 2) / LW        # 0(오른쪽) ~ -0.5(왼쪽)
        u = x + du
        best = min(best, ribbot(u) - off, PB + crel(u) - off)
    return best

def pb_contact(x, Lt):
    return max(Lt + 0.5 * (du - LW / 2) / LW - crel(x + du) for du in _US)

PB_REST = {0: pb_contact(0.0, LT_LONG), 1: pb_contact(PITCH, YST)}

def rest(n):
    x = n * PITCH; PB = PB_REST[n % 2]
    return dict(x=x, PB=PB, Lt=min(lt_max(x, PB), LT_LONG), n=n)

def click(n, ph):
    """n번째 자리에서 시작한 딸깍. ph 0~1 누름(0~.5 내려감, .5~1 옆으로 밀림), 1~2 뗌(1~1.5 버튼 올라감, 1.5~1.85 비탈 타고 다음 자리, 1.85~2 자리 잡음)."""
    x0 = n * PITCH; PB0 = PB_REST[n % 2]; PB1 = PB_REST[(n + 1) % 2]
    if ph <= 0: return rest(n)
    if ph >= 2: return rest(n + 1)
    if ph < 1:
        f = ph
        PB = PB0 + (PB_LOW - PB0) * sm(f / 0.5)
        x = x0 + (0.5 * PITCH - 0.03) * sm((f - 0.5) / 0.5)
    else:
        g = ph - 1
        if g < 0.5: PB = PB_LOW + 2.4 * sm(g / 0.5)
        else: PB = PB_LOW + 2.4 + (PB1 - PB_LOW - 2.4) * sm((g - 0.85) / 0.15)
        x = x0 + 0.5 * PITCH - 0.03 + (0.5 * PITCH + 0.03) * sm((g - 0.5) / 0.35)
    Lt = min(lt_max(x, PB), LT_LONG)
    return dict(x=x, PB=PB, Lt=Lt, n=n)

def ball_y(st): return st['Lt'] - TIP_OFF

# =====================================================================
# 메쉬 도구
# =====================================================================
def P3(r, th, y): return (r * math.sin(th), y, r * math.cos(th))

def band(pts, r0, r1, mat, **kw):
    """원통 띠 조각 고체. pts = [(각도, 아래y, 위y)] 각도 오름차순(같은 각도 두 번 = 수직 계단)."""
    V = []; F = []
    def quad(a, b, c_, d, out):
        i = len(V); V.extend([a, b, c_, d])
        for (p, q, r_) in ((i, i + 1, i + 2), (i, i + 2, i + 3)):
            A, B, C = np.array(V[p]), np.array(V[q]), np.array(V[r_])
            n = np.cross(B - A, C - A)
            F.append((p, q, r_) if np.dot(n, out) >= 0 else (p, r_, q))
    def tang(th): return np.array([math.cos(th), 0.0, -math.sin(th)])
    def rad(th): return np.array([math.sin(th), 0.0, math.cos(th)])
    for (ta, ba, ua), (tb, bb, ub) in zip(pts[:-1], pts[1:]):
        if tb - ta > 1e-9:
            tm = (ta + tb) / 2
            quad(P3(r1, ta, ba), P3(r1, tb, bb), P3(r1, tb, ub), P3(r1, ta, ua), rad(tm))
            quad(P3(r0, ta, ba), P3(r0, tb, bb), P3(r0, tb, ub), P3(r0, ta, ua), -rad(tm))
            quad(P3(r0, ta, ba), P3(r1, ta, ba), P3(r1, tb, bb), P3(r0, tb, bb), np.array([0, -1.0, 0]))
            quad(P3(r0, ta, ua), P3(r1, ta, ua), P3(r1, tb, ub), P3(r0, tb, ub), np.array([0, 1.0, 0]))
        else:
            if abs(bb - ba) > 1e-9:
                quad(P3(r0, ta, ba), P3(r1, ta, ba), P3(r1, ta, bb), P3(r0, ta, bb), tang(ta) * (1 if bb > ba else -1))
            if abs(ub - ua) > 1e-9:
                quad(P3(r0, ta, ua), P3(r1, ta, ua), P3(r1, ta, ub), P3(r0, ta, ub), tang(ta) * (1 if ub < ua else -1))
    for (th, b, u), s in ((pts[0], -1), (pts[-1], 1)):
        quad(P3(r0, th, b), P3(r1, th, b), P3(r1, th, u), P3(r0, th, u), tang(th) * s)
    return Mesh(np.array(V), np.array(F), mat, **kw)

CLIPZ = ((0, 0, 1), 0.0)
CLIPL = ((0, 0, 1), -0.02)
CLIPI = ((math.sqrt(0.5), 0, math.sqrt(0.5)), 0.0)    # 3/4 위 카메라용

def rib_pts(k):
    a = k * math.pi / 2; w = WS / R_SPL; p = math.pi / 4
    L = [(w / 2, YB), (p - w / 2, YB + RISE)]
    pts = [(a + w / 2, YB, YRT), (a + (w / 2 + p - w / 2) / 2, YB + RISE / 2, YRT), (a + p - w / 2, YB + RISE, YRT),
           (a + p - w / 2, YST, YRT), (a + p + w / 2, YST, YRT), (a + p + w / 2, YB, YRT),
           (a + (p + w / 2 + 2 * p - w / 2) / 2, YB + RISE / 2, YRT), (a + 2 * p - w / 2, YB + RISE, YRT)]
    return pts

def crown_pts(PB, top):
    pts = []
    for k in range(8):
        a0 = (XV0 + k * PITCH) / R_SPL; a1 = (XV0 + (k + 1) * PITCH) / R_SPL
        pts += [(a0, PB, top), ((a0 + a1) / 2, PB + RISE_P / 2, top), (a1 - 1e-6, PB + RISE_P, top)]
        if k < 7: pts.append((a1, PB, top))
    return pts

BARREL = [(1.3, NOSE), (2.0, NOSE), (2.4, NOSE + 1.5), (5.0, 18.0), (5.0, BAR_TOP), (3.85, BAR_TOP), (3.85, 24.0),
          (2.2, 10.0), (2.2, 8.0), (1.3, 8.0), (1.3, NOSE)]

_ST = {}
def static_meshes(clip=CLIPZ, key='z'):
    if key in _ST: return _ST[key]
    ms = [lathe(BARREL, 36, 'barrel', clip=clip, cap='barc', oid=10, close=False)]
    for k in range(4):
        ms.append(band(rib_pts(k), SPL_R0, SPL_R1, 'barrel', clip=clip, cap='barc', oid=11))
    # 클립(몸통 바깥 막대)
    ms.append(box(1.6, 40.0, 2.2, 'plng', oid=12).xf(T(0, 98.0, -6.0)))
    _ST[key] = ms
    return ms

def tip_profile(b):
    return [(0.31, b - 0.14), (0.42, b - 0.10), (0.80, b + 1.0), (1.05, b + 2.4), (1.2, b + 6.0), (1.5, b + 7.0),
            (1.15, b + 7.0), (0.55, b + 4.0), (0.55, b + 1.1), (0.18, b + 0.62), (0.18, b + 0.33), (0.30, b + 0.21),
            (0.365, b + 0.0), (0.31, b - 0.14)]

def dyn_meshes(st, clip=CLIPZ, cam_whole=True, plunger=True, refill=True, crown_top_extra=0.0, short_plunger=False):
    ms = []
    Lt = st['Lt']; PB = st['PB']; phi = st['x'] / R_SPL; b = Lt - TIP_OFF
    # 회전 캠: 몸통 + 돌기 4개(0번은 빨간 표시)
    cclip = None if cam_whole else clip
    ms.append(cyl(LUG_R0, 6.0, 20, 'cam', y0=Lt - 7.0, oid=30, clip=cclip, cap='cam' if cclip else None))
    hw = (LW / 2) / R_SPL
    for k in range(4):
        th = phi + k * math.pi / 2
        ms.append(band([(th - hw, Lt - 2.6, Lt - 0.5), (th + hw, Lt - 2.6, Lt)], LUG_R0 - 0.05, LUG_R1, 'mark' if k == 0 else 'cam',
                       oid=31 if k == 0 else 30, clip=cclip, cap='cam' if cclip else None))
    if plunger:
        topc = PB + RISE_P + 0.8
        ms.append(band(crown_pts(PB, topc), CRN_R0, CRN_R1, 'plng', clip=clip, cap='plng', oid=40))
        ms.append(tube(CRN_R1, CRN_R0, (PB + (5.0 if short_plunger else 18.0)) - topc, 24, 'plng', y0=topc, clip=clip, cap='plng', oid=40))
        for k in range(4 if not short_plunger else 0):
            th = k * math.pi / 2; w = (WS * 0.9 / 2) / R_SPL
            ms.append(band([(th - w, topc + 0.2, PB + 16.0), (th + w, topc + 0.2, PB + 16.0)], CRN_R1 - 0.05, SPL_R1 - 0.1, 'plng',
                           clip=clip, cap='plng', oid=40))
        btn = None if short_plunger else [(0.0, PB + 18.0), (3.4, PB + 18.0), (3.4, PB + 21.0), (2.9, PB + 22.0), (0.0, PB + 22.0)]
        if btn: ms.append(lathe(btn, 24, 'plng', clip=clip, cap='cerc', oid=41, close=False))
    if refill:
        ms.append(lathe(tip_profile(b), 18, 'brass', clip=clip, cap='cutw', oid=20, close=False))
        ms.append(tube(1.5, 1.15, (Lt - 7.0) - (b + 7.0), 16, 'refill', y0=b + 7.0, clip=clip, cap='cerc', oid=21))
        ms.append(cyl(1.14, 60.0, 12, 'ink', y0=b + 7.0, clip=clip, cap='ink', oid=22, outline=False))
        ms.append(tube(1.9, 1.5, 1.0, 16, 'refill', y0=b + 20.0, clip=clip, cap='cerc', oid=21))
        ms.append(sphere(0.35, 12, 'carb', oid=23).xf(T(0, b, 0)))
    return ms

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
    if 2 <= px < img.shape[1] - 2 and 2 <= py < img.shape[0] - 2:
        img[py - 2:py + 3, px - 2:px + 3] = INK; img[py - 1:py + 2, px - 1:px + 2] = col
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

ORANGE = hx('f77622'); GOLD = hx('feae34'); RED = hx('e43b44'); GREEN = hx('63c74d'); SKY = hx('86c8f0')
def burst(img, x, y, k, col=None, n=8, r0=4, r1=17):
    """이 편의 박 강세: 만화 '딸깍' 효과선(짧은 선이 바깥으로 튐) + 흰 고리."""
    if k >= 1.0: return
    col = ORANGE if col is None else col
    H, W = img.shape[:2]
    a0 = r0 + (r1 - r0) * eo(k, 2.0); a1 = a0 + 6 * (1 - k)
    for i in range(n):
        a = i * 2 * math.pi / n + 0.2
        c_, s_ = math.cos(a), math.sin(a)
        for o in ((1, 1), (0, 0)):
            line2(img, x + a0 * c_ + o[0], y + a0 * s_ + o[1], x + a1 * c_ + o[0], y + a1 * s_ + o[1], INK if o[0] else (col if i % 2 else WHT))
    if k < 0.4:
        rr = 2 + 10 * k
        for a in np.linspace(0, 2 * math.pi, 18, endpoint=False):
            xx, yy = int(round(x + rr * math.cos(a))), int(round(y + rr * math.sin(a)))
            if 0 <= xx < W and 0 <= yy < H: img[yy, xx] = WHT

def thick_arrow(img, x0, y0, x1, y1, col, head=5):
    for o in ((1, 1), (0, 0)):
        arrow2(img, x0 + o[0], y0 + o[1], x1 + o[0], y1 + o[1], INK if o[0] else col, head, 3)

def check(img, x, y, col=None):
    col = GREEN if col is None else col
    pts_ = [(x - 4, y), (x - 1, y + 3), (x + 5, y - 4)]
    for o in ((1, 1), (0, 1), (1, 0)):
        for i in range(2): line2(img, pts_[i][0] + o[0], pts_[i][1] + o[1], pts_[i + 1][0] + o[0], pts_[i + 1][1] + o[1], INK)
    for o in ((0, 0), (0, -1)):
        for i in range(2): line2(img, pts_[i][0] + o[0], pts_[i][1] + o[1], pts_[i + 1][0] + o[0], pts_[i + 1][1] + o[1], col)

def bg_dots(fr, t):
    H, W = fr.col.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    o = int(t * 10)
    m = (fr.oid == 0) & (((xx + o) % 14) == 0) & (((yy + o // 2) % 14) == 0)
    fr.col[m] = hx('1c2442')

def outline_obj(img, fr, oids, col):
    m = np.isin(fr.oid, oids)
    e = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
    img[e] = col

def vruler(img, x, y0, y1, col, label, lx=None, left=False):
    x = int(round(x)); a, b = int(round(min(y0, y1))), int(round(max(y0, y1)))
    img[a:b + 1, x] = col; img[a, x - 3:x + 4] = col; img[b, x - 3:x + 4] = col
    ptext(img, label, (x - 22 if left else x + 22) if lx is None else lx, (a + b) / 2 - 6, col, 11, box_=True, center=True)

# =====================================================================
# 카메라
# =====================================================================
def mkcam(target, yaw, elev, ppu, W=270, H=480, lift=0.0, dx=0.0):
    half = (H / 2) / (ppu * 10.0)
    y, e = math.radians(yaw), math.radians(elev)
    dv = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    fov = 2 * math.degrees(math.atan(half / 60.0))
    tg = np.asarray(target, float) * U
    f = -dv; r = np.cross(f, (0.0, 1.0, 0.0)); r /= np.linalg.norm(r); up = np.cross(r, f)
    tg = tg - up * (lift / (ppu * 10.0)) - r * (dx / (ppu * 10.0))
    return Cam(tuple(tg + dv * 60.0), tuple(tg), fov=fov, W=W, H=H)
EL = 14.4775
LIFT = -37.0                       # 목표점을 원본 y 약 277(보이는 칸 가운데)에
def drift(t, ax=0.6, ay=0.4, per=2.0):
    w = 2 * math.pi * t / per
    return ax * math.sin(w), ay * math.sin(w + 1.3)

LIGHT2 = np.array([0.35, 0.75, 0.55]); LIGHT2 = LIGHT2 / np.linalg.norm(LIGHT2)
SCL = Sc(0.1)
def rend(ms, cam): return render([m.xf(SCL) for m in ms if m is not None], cam, M, bg=BG, light=LIGHT2)
def P2(cam, p):
    s, _ = cam.proj(np.asarray(p, float) * U); return float(s[0]), float(s[1])

def draw_spring(fr, cam, st, col_hi=None, x_off=0.0):
    b = ball_y(st); y0 = 8.0; y1 = b + 20.0
    n = 160; tt = np.linspace(0, 1, n); ang = tt * 2 * math.pi * 9
    P = np.stack([x_off + 1.72 * np.sin(ang), y0 + (y1 - y0) * tt, 1.72 * np.cos(ang)], 1)
    S = cam.proj(P * U)[0]
    hi = hx('e2e8f2') if col_hi is None else col_hi
    front = np.cos(ang) > 0
    for i in range(n - 1):
        if front[i] and P[i, 2] > 0.0 and False: continue
        c_ = hi if front[i] else hx('3c4250')
        line2(fr.col, S[i][0], S[i][1], S[i + 1][0], S[i + 1][1], c_)

def scene(cam, st, t=0.0, clip=CLIPZ, key='z', spring=True, extra=None, **kw):
    ms = list(static_meshes(clip, key)) + dyn_meshes(st, clip=clip, **kw)
    if extra: ms += extra
    fr = rend(ms, cam)
    bg_dots(fr, t)
    if spring: draw_spring(fr, cam, st)
    return fr, fr.col

HANDD = ["....######....", "....######....", "...########...", "..##########..", ".############.", ".############.",
         ".############.", "..##########..", "...########...", ".....###......", ".....###......", ".....###......",
         ".....###......", ".....###......", "......#......."]
SKIN = [hx('733e39'), hx('c28569'), hx('e4a672'), hx('ead4aa')]
SLEEVE = [hx('124e89'), hx('2f6db8')]
def draw_hand(img, x, y, sc=2):
    """검지로 누르는 손(도트 그림). (x, y) = 손가락 끝."""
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
        if not m[j, i]: img[Y, X] = INK; continue
        cj, ci = (j - 2) // sc, (i - 2) // sc
        if cj <= 1: c_ = SLEEVE[1] if ci < 8 else SLEEVE[0]
        elif cj >= 9:
            c_ = SKIN[3] if ci == 5 else SKIN[2] if ci == 6 else SKIN[1]
            if cj >= 13: c_ = hx('ffffff') if ci == 5 else hx('e8b796')
        else:
            c_ = SKIN[3] if cj <= 3 and ci < 9 else SKIN[2] if ci < 10 else SKIN[1]
            if cj in (5, 7) and ci in (2, 3, 5, 6, 8, 9): c_ = SKIN[0]
        img[Y, X] = c_

def accent(cx): return math.exp(-cx.beat_since / 0.09)
def seg_db(cx): return 4 * (cx.cyc + cx.ph)
def seg_bi(cx): return min(3, int(round((cx.u - cx.beat_since) / cx.beat)))

# =====================================================================
# 펼친 그림(2D 도트): x = 원통 둘레 호 길이, y = 높이
# =====================================================================
UNS = 18.0              # 1mm당 칸
UN_Y0 = 276
def un_map(x0c, yc, X0=110, Y0=UN_Y0):
    return (lambda x: X0 + (x - x0c) * UNS), (lambda y: Y0 - (y - yc) * UNS)

def poly_fill(img, pts, face, hi=None, lo=None, dither=0, edge=None, clipx=None):
    H, W = img.shape[:2]
    im = Image.new('L', (W, H), 0); ImageDraw.Draw(im).polygon([(float(a), float(b)) for a, b in pts], fill=255)
    m = np.asarray(im) > 0
    if clipx is not None: m[:, clipx:] = False
    if not m.any(): return m
    if dither:
        yy, xx = np.mgrid[0:H, 0:W]; md = m & (((xx + 2 * yy) % dither) == 0)
        img[md] = img[md] * 0.3 + np.asarray(face) * 0.7
    else:
        img[m] = face
        if hi is not None:
            up = m & ~np.roll(m, 1, 0); img[up] = hi; img[np.roll(up, 1, 0) & m] = hi * 0.6 + np.asarray(face) * 0.4
            lf = m & ~np.roll(m, 1, 1); img[lf] = hi * 0.7 + np.asarray(face) * 0.3
        if lo is not None:
            dn = m & ~np.roll(m, -1, 0); img[dn] = lo
            rt = m & ~np.roll(m, -1, 1); img[rt] = lo
    e = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
    img[e] = INK if edge is None else edge
    return m

PANEL_X = 224
def draw_unrolled(img, st, x0c, yc=103.4, t=0.0, hl=None, a=0.0, show_crown=True, X0=110):
    """hl: 강조 'long' | 'short' | 'crown' | 'lug'."""
    X, Y = un_map(x0c, yc, X0)
    H, W = img.shape[:2]; CX = PANEL_X
    xa = x0c - (X0 + 20) / UNS; xb = x0c + (CX - X0 + 20) / UNS
    ytop, ybot = int(Y(110.6)), int(Y(96.6))
    img[ytop:ybot, 4:CX] = hx('0e1326')
    yy, xx = np.mgrid[0:H, 0:W]
    grid = (((xx + int(t * 6)) % 12 == 0) | ((yy) % 12 == 0)) & (yy > ytop) & (yy < ybot) & (xx > 4) & (xx < CX)
    img[grid] = hx('141b34')
    # 캠 몸통(안쪽, 홈 기둥 뒤): 어두운 주황 띠
    Lc = st['Lt']
    m = (yy > Y(Lc - 2.4)) & (yy < ybot) & (xx > 4) & (xx < CX)
    img[m] = hx('5a220c'); img[m & ((xx + yy) % 6 == 0)] = hx('7a2e08')
    img[int(Y(Lc - 2.4)), 4:CX] = hx('be4a2f')
    k0 = int(math.floor(xa / (2 * PITCH))) - 1; k1 = int(math.ceil(xb / (2 * PITCH))) + 1
    face = hx('2a66c4'); hi = hx('86c8f0'); lo = hx('124e89')
    for k in range(k0, k1 + 1):
        base = k * 2 * PITCH
        pts = [(base + WS / 2, 111.0), (base + 2 * PITCH - WS / 2, 111.0), (base + 2 * PITCH - WS / 2, YB + RISE),
               (base + PITCH + WS / 2, YB), (base + PITCH + WS / 2, YST), (base + PITCH - WS / 2, YST),
               (base + PITCH - WS / 2, YB + RISE), (base + WS / 2, YB)]
        poly_fill(img, [(X(p), Y(q)) for p, q in pts], face, hi, lo, clipx=CX)
        if hl == 'long':
            cx_ = X(base); m = (xx > cx_ - WS / 2 * UNS + 1) & (xx < cx_ + WS / 2 * UNS - 1) & (yy > ytop) & (yy < Y(YB - 0.2)) & (xx < CX)
            img[m & (((yy + int(t * 20)) % 4) < 2)] = hx('a22633')
        if hl == 'short':
            cx_ = X(base + PITCH); m = (xx > cx_ - WS / 2 * UNS + 1) & (xx < cx_ + WS / 2 * UNS - 1) & (yy > Y(YST)) & (yy < Y(YB - 0.2)) & (xx < CX)
            img[m & (((yy + int(t * 20)) % 4) < 2)] = hx('3e8948')
    Lt = st['Lt']; xl = st['x']
    for j in range(-6, 7):
        xc = xl + j * 2 * PITCH
        if X(xc) < -20 or X(xc) > CX + 20: continue
        pts = [(xc - LW / 2, Lt - 2.6), (xc + LW / 2, Lt - 2.6), (xc + LW / 2, Lt), (xc - LW / 2, Lt - 0.5)]
        mk = (j == 0)
        poly_fill(img, [(X(p), Y(q)) for p, q in pts], hx('e43b44') if mk else hx('f77622'), hx('ffd0d0') if mk else hx('fee761'),
                  hx('7a2e08'), clipx=CX)
        if hl == 'lug' and j == 0:
            star(img, X(xc), Y(Lt - 1.3), 2 + 5 * a)
    # 버튼 톱니(안쪽 고리라 반투명 + 흰 톱니 선)
    if show_crown:
        PB = st['PB']; topc = PB + RISE_P + 0.8
        kk0 = int(math.floor((xa - XV0) / PITCH)) - 1; kk1 = int(math.ceil((xb - XV0) / PITCH)) + 1
        pts = [(XV0 + kk0 * PITCH, topc)]
        for k in range(kk0, kk1):
            a0 = XV0 + k * PITCH; a1 = a0 + PITCH
            pts += [(a0, PB), (a1 - 1e-4, PB + RISE_P)]
        pts += [(XV0 + kk1 * PITCH, PB), (XV0 + kk1 * PITCH, topc)]
        P = [(X(p), Y(q)) for p, q in pts]
        col = hx('ffffff') if hl != 'crown' else hx('fee761')
        poly_fill(img, P, col, dither=5, edge=col, clipx=CX)
        for (p0, p1) in zip(P[1:-2], P[2:-1]):
            if p0[0] < CX and p1[0] < CX:
                line2(img, p0[0], p0[1] + 1, p1[0], p1[1] + 1, INK); line2(img, p0[0], p0[1], p1[0], p1[1], col)
        # 막대 쪽 키(긴 홈 속)
        for k in range(k0, k1 + 1):
            base = k * 2 * PITCH
            poly_fill(img, [(X(base - WS * 0.4), Y(topc + 0.2)), (X(base + WS * 0.4), Y(topc + 0.2)), (X(base + WS * 0.4), Y(111.0)),
                            (X(base - WS * 0.4), Y(111.0))], col, dither=5, edge=col, clipx=CX)
    img[ytop:ybot, CX - 1:CX + 1] = INK
    return X, Y

def mini_pen(img, st, x=247, ytop=160, ybot=398, a=0.0):
    """오른쪽 작은 펜 그림: 버튼 높이와 심(나옴/들어감) 상태."""
    L = (BAR_TOP + 4) - NOSE; s = (ybot - ytop - 30) / L
    def Yp(y): return ybot - 14 - (y - NOSE) * s
    b = ball_y(st); btop = st['PB'] + 22.0
    # 버튼
    img[int(Yp(btop)):int(Yp(BAR_TOP)), x - 3:x + 4] = hx('d4dae6'); img[int(Yp(btop)), x - 3:x + 4] = WHT
    # 몸통 + 앞 뿔
    img[int(Yp(BAR_TOP)):int(Yp(18)), x - 5:x + 6] = hx('2a66c4'); img[int(Yp(BAR_TOP)):int(Yp(18)), x - 5:x - 3] = hx('86c8f0')
    for yy in range(int(Yp(18)), int(Yp(NOSE)) + 1):
        k = (yy - Yp(18)) / max(1, Yp(NOSE) - Yp(18)); w = int(round(5 - 3 * k))
        img[yy, x - w:x + w + 1] = hx('2a66c4')
    # 심 끝
    out = b < NOSE
    if out:
        img[int(Yp(NOSE)):int(Yp(b)) + 1, x - 1:x + 1] = hx('feae34'); img[int(Yp(b)), x - 1:x + 1] = hx('c0cbdc')
    lab = '심 나옴' if out else '심 들어감'
    ptext(img, lab, x - 4, ybot - 2, GREEN if out else hx('f6757a'), 11, box_=True, center=True)
    return Yp

# =====================================================================
# 구간별
# =====================================================================
WHOLE_X = -22.0
def real_state(u, beat):
    """실제 속도: 박마다 딸깍(누름 0.05초, 뗌 0.07초)."""
    k = int(u / beat + 1e-6); tau = u - k * beat
    if tau < 0.05: ph = tau / 0.05
    elif tau < 0.12: ph = 1.0 + (tau - 0.05) / 0.07
    else: ph = 2.0
    return click(k, ph)

def whole_cam(u):
    dx, dy = drift(u, 0.6, 0.4)
    return mkcam((WHOLE_X + dx, 60.5 + dy, 0), 0, EL, 1.9, lift=LIFT + 4)

def mech_inset(st, r=50, ppu=8.0, yc=102.6, u=0.0, clip=CLIPZ, key='z', yaw=0, elev=EL):
    W = 2 * r + 4
    cam = mkcam((0.0, yc, 0.0), yaw, elev, ppu, W=W, H=W)
    fr = rend(list(static_meshes(clip, key)) + dyn_meshes(st, clip=clip, refill=False), cam)
    bg_dots(fr, u)
    return fr.col, cam

def draw_whole(cx, st, u, a, hand=True, mag=True):
    cam = whole_cam(u)
    fr, img = scene(cam, st, t=u, spring=False)
    hxp, hyp = P2(cam, (0, st['PB'] + 22.0, 0))
    if hand: draw_hand(img, hxp, hyp - 1)
    tx, ty = P2(cam, (0, ball_y(st), 0))
    if mag:
        ins, icam = mech_inset(st, r=68, u=u, ppu=9.5)
        mx, my = 84, 250
        sx, sy = P2(cam, (0, 102.6, 0))
        magnifier(img, ins, mx, my, 68, src_xy=(sx, sy))
    return cam, img, (hxp, hyp), (tx, ty)

def draw_real(cx):
    u = cx.u; a = accent(cx)
    st = real_state(u, cx.beat)
    cam, img, (hxp, hyp), (tx, ty) = draw_whole(cx, st, u, a)
    burst(img, hxp + 12, hyp - 8, 1 - a)
    out = ball_y(st) < NOSE
    if out: star(img, tx, ty + 3, 2 + 4 * a, GOLD)
    if cx.beat_since < 0.3: ptext(img, '+45°', 84, 334 - int(6 * a), hx('fee761'), 13, box_=True, center=True, border=hx('a8780e'))
    ptext(img, '심 나옴' if out else '심 들어감', 196, 392, GREEN if out else hx('f6757a'), 11, box_=True, center=True)
    cx.tag_xy = None
    return img

def mech_cam(db_or_u, ppu=8.0, yc=104.0, ax=0.25, ay=0.15):
    dx, dy = drift(db_or_u * 0.5, ax, ay)
    return mkcam((dx, yc + dy, 0.0), 0, EL, ppu, lift=LIFT)

def draw_parts(cx):
    t = cx.t; db = seg_db(cx); bi = seg_bi(cx); a = accent(cx)
    st = rest(0)
    # 펜 전체 → 노크 부분 확대: 0.7박에 휙 하던 것을 2박 동안 smoothstep(확대는 배율이 고르게 늘도록 로그로)
    kz = sm(cx.u / (2 * cx.beat))
    ppu = 1.75 * (7.0 / 1.75) ** kz
    yc = 62.0 + (98.0 - 62.0) * kz
    xo = WHOLE_X * (1 - kz)
    dx, dy = drift(db * 0.5, 0.2, 0.15)
    cam = mkcam((xo + dx, yc + dy, 0.0), 0, EL, ppu, lift=LIFT)
    fr, img = scene(cam, st, t=t, spring=True)
    sel = [(40, 41), (30, 31), (10, 11), (21, 22)][bi]
    outline_obj(img, fr, list(sel), hx('fee761'))
    if db >= 0.7:
        x, y = P2(cam, (-1.5, st['PB'] + 21.0, 0)); callout(img, '버튼', 46, 180, x, y, hx('fee761') if bi == 0 else hx('c0cbdc'))
        x, y = P2(cam, (-2.0, st['Lt'] - 4.0, 0)); callout(img, '회전 캠', 44, 268, x, y, hx('fee761') if bi == 1 else ORANGE)
        x, y = P2(cam, (3.4, 104.0, 0)); callout(img, '몸통 홈', 228, 226, x, y, hx('fee761') if bi == 2 else SKY)
        x, y = P2(cam, (1.5, 90.0, 0)); callout(img, '펜심(잉크)', 222, 330, x, y, hx('fee761') if bi == 3 else hx('c0cbdc'))
        pos = [P2(cam, (0, st['PB'] + 22.0, 0)), P2(cam, (2.5, st['Lt'] - 1.0, 0)), P2(cam, (-3.4, 106.0, 0)), P2(cam, (0, 90.0, 0))][bi]
        burst(img, pos[0], pos[1], 1 - a)
    cx.tag_xy = (8, 386)
    return img

def unrolled_frame(cx, st, x0c, hl=None, a=0.0, t=0.0, mini=True):
    img = np.empty((480, 270, 3), float); img[:] = BG
    yy, xx = np.mgrid[0:480, 0:270]
    img[((xx + int(t * 10)) % 14 == 0) & ((yy + int(t * 5)) % 14 == 0)] = hx('1c2442')
    X, Y = draw_unrolled(img, st, x0c, t=t, hl=hl, a=a)
    if mini: mini_pen(img, st, a=a)
    return img, X, Y

def draw_unroll(cx):
    t = cx.t; db = seg_db(cx); bi = seg_bi(cx); a = accent(cx)
    st = rest(0)
    hl = ['long', 'short', 'crown', 'lug'][bi]
    x0c = 0.6 * PITCH + 0.2 * math.sin(db * 0.8)
    img, X, Y = unrolled_frame(cx, st, x0c, hl=hl, a=a, t=t)
    spots = [(X(0), Y(108.0)), (X(PITCH), Y(YST - 0.6)), (X(XV0 + PITCH * 0.5), Y(st['PB'] + 0.8)), (X(0), Y(st['Lt'] - 1.3))]
    callout(img, '긴 홈', 40, 172, X(0), Y(109.0), hx('ff7a7a') if bi == 0 else hx('c0cbdc'))
    callout(img, '짧은 홈', 170, 172, X(PITCH), Y(YST - 0.4), hx('a8f0a0') if bi == 1 else hx('c0cbdc'))
    callout(img, '버튼 톱니', 170, 340, X(PITCH * 1.4), Y(st['PB'] + 0.9), hx('fee761') if bi == 2 else hx('c0cbdc'))
    callout(img, '캠 돌기', 60, 340, X(0), Y(st['Lt'] - 1.5), hx('fee761') if bi == 3 else ORANGE)
    burst(img, spots[bi][0], spots[bi][1], 1 - a, col=GOLD)
    cx.tag_xy = (8, 388)
    return img

def unroll_click(cx, n0, latch_col):
    t = cx.t; db = seg_db(cx); bi = seg_bi(cx); a = accent(cx)
    st = click(n0, db / 2.0)
    x0c = n0 * PITCH + 0.6 * PITCH
    img, X, Y = unrolled_frame(cx, st, x0c, a=a, t=t)
    xl = st['x']; Lt = st['Lt']
    lx, ly = X(xl), Y(Lt - 1.3)
    if db < 2.0:
        thick_arrow(img, X(xl) - 18, Y(st['PB'] + 5.5), X(xl) - 18, Y(st['PB'] + 2.5), hx('ffffff'), 5)
        if db >= 1.0: thick_arrow(img, lx + 10, ly + 26, lx + 30, ly + 26, GOLD, 5)
        ptext(img, '누름', X(xl) - 18, Y(st['PB'] + 7.6), WHT, 11, box_=True, center=True)
    else:
        thick_arrow(img, lx - 22, ly + 18, lx - 22, ly - 6, GREEN, 5)
        ptext(img, '스프링', lx - 22, ly + 22, GREEN, 11, box_=True, center=True)
        if db >= 3.6:
            ptext(img, '턱!' if (n0 + 1) % 2 == 1 else '쑥!', lx + 26, ly - 30, latch_col, 15, box_=True, center=True)
    spots = [(X(xl), Y(st['PB'] + 0.2)), (lx, ly), (X(xl), Y(st['PB'] + 1.0)), (lx, Y(Lt + 0.3))]
    burst(img, spots[bi][0], spots[bi][1], 1 - a, col=latch_col if bi == 3 else ORANGE)
    if bi == 3: star(img, lx, Y(Lt + 0.2), 2 + 5 * a)
    cx.tag_xy = (8, 388)
    return img

def draw_click1(cx): return unroll_click(cx, 0, GREEN)
def draw_click2(cx): return unroll_click(cx, 1, hx('f6757a'))

def nose_cam(db, ppu=7.0, yc=7.0):
    dx, dy = drift(db * 0.5, 0.1, 0.08)
    return mkcam((dx, yc + dy, 0.0), 0, EL, ppu, lift=LIFT)

def draw_spring_seg(cx):
    t = cx.t; db = seg_db(cx); bi = seg_bi(cx); a = accent(cx)
    st = click(0, db) if db < 2.0 else click(1, db - 2.0)
    cam = nose_cam(db)
    fr, img = scene(cam, st, t=t)
    b = ball_y(st); b0 = LT_LONG - TIP_OFF
    x0, yn = P2(cam, (4.2, b0, 0)); x1, yb_ = P2(cam, (4.2, b, 0))
    for xx in range(int(x0) - 40, int(x0) + 8, 3): img[int(yn), xx] = hx('5a6988')
    if b < b0 - 0.2: vruler(img, x0 + 10, yn, yb_, hx('fee761'), f'{b0 - b:.1f}mm')
    sx, sy = P2(cam, (0, 8.0 + (b + 20.0 - 8.0) / 2, 0))
    up = 1 if (db % 2.0) >= 1.0 else 0
    thick_arrow(img, sx - 34, sy + 12, sx - 34, sy - 12, GREEN, 5)
    ptext(img, '스프링 힘', sx - 34, sy + 18, GREEN, 11, box_=True, center=True)
    tx, ty = P2(cam, (0, b, 0))
    pos = [(tx, ty + 3), (sx, sy), (tx, ty + 3), (sx, sy)][bi]
    burst(img, pos[0], pos[1], 1 - a, col=GREEN if bi < 2 else hx('f6757a'))
    cx.tag_xy = (8, 386)
    return img

def twist_click_ph(db):
    """8번 딸깍(위상 _TW): (지금까지 끝난 딸깍 수, 진행 중 위상 0~2)"""
    times = [p * 4 for p in _TW]
    k = 0
    for i, tm in enumerate(times):
        if db >= tm: k = i
    nxt = times[k + 1] if k + 1 < len(times) else 4.0
    dur = min(0.5, nxt - times[k]) * 0.9
    ph = min(2.0, (db - times[k]) / dur * 2.0)
    return k, ph

def draw_twist(cx):
    t = cx.t; db = seg_db(cx); bi = seg_bi(cx); a = accent(cx)
    k, ph = twist_click_ph(db)
    st = click(k, ph)
    dx, dy = drift(db * 0.5, 0.1, 0.08)
    cam = mkcam((dx, 102.5 + dy, 0.0), 45, 30, 16.0, lift=LIFT + 30)
    ms = dyn_meshes(st, clip=CLIPI, refill=False, short_plunger=True)
    ms.append(cyl(1.5, 6.0, 16, 'refill', y0=st['Lt'] - 12.5, oid=21))
    fr = rend(ms, cam); img = fr.col; bg_dots(fr, t)
    done = k + (1 if ph >= 2.0 else 0)
    # 돌아간 각도 원판
    cxp, cyp, R = 62, 350, 26
    for aa in np.linspace(0, 2 * math.pi, 64, endpoint=False):
        img[int(cyp + R * math.sin(aa)), int(cxp + R * math.cos(aa))] = hx('5a6988')
    for j in range(8):
        aa = -math.pi / 2 + j * math.pi / 4
        c_ = GOLD if j < done or done == 8 else hx('3a4466')
        xx, yy = cxp + R * math.cos(aa), cyp + R * math.sin(aa)
        img[int(yy) - 2:int(yy) + 3, int(xx) - 2:int(xx) + 3] = INK; img[int(yy) - 1:int(yy) + 2, int(xx) - 1:int(xx) + 2] = c_
    ang = -math.pi / 2 + (st['x'] / R_SPL)
    line2(img, cxp, cyp, cxp + (R - 5) * math.cos(ang), cyp + (R - 5) * math.sin(ang), RED)
    line2(img, cxp + 1, cyp, cxp + 1 + (R - 5) * math.cos(ang), cyp + (R - 5) * math.sin(ang), RED)
    ptext(img, f'{done}번', cxp, cyp - 7, WHT, 12, box_=False, center=True)
    ptext(img, f'{done}/8 바퀴' if done < 8 else '한 바퀴!', 196, 350, GOLD, 13, box_=True, center=True, border=hx('a8780e'))
    # 한쪽으로만: 둥근 화살표
    mx, my = P2(cam, (0, st['Lt'] + 0.5, 0))
    for i in range(10):
        aa = 0.3 + i * 0.25
        line2(img, mx + 40 * math.cos(aa), my + 14 * math.sin(aa), mx + 40 * math.cos(aa + 0.25), my + 14 * math.sin(aa + 0.25), GOLD)
    lx, ly = P2(cam, P3(LUG_R1, st['x'] / R_SPL, st['Lt'] - 1.0))
    burst(img, lx, ly, 1 - a, col=RED)
    cx.tag_xy = None
    return img

def draw_decide(cx):
    t = cx.t; db = seg_db(cx); bi = seg_bi(cx); a = accent(cx)
    st = click(2, db / 2.0)
    dx, dy = drift(db * 0.5, 0.15, 0.1)
    cam = mkcam((12.0 + dx, 113.6 + dy, 0.0), 0, EL, 5.5, lift=LIFT)
    fr, img = scene(cam, st, t=t, spring=False, refill=False)
    # 펜 끝 확대경
    b = ball_y(st)
    W = 92
    tcam = mkcam((0.0, NOSE - 2.0, 0.0), 0, EL, 9.0, W=W, H=W)
    tfr = rend(list(static_meshes()) + dyn_meshes(st, plunger=False), tcam)
    bg_dots(tfr, t)
    xn, yn = P2(tcam, (3.0, NOSE, 0)); _, yb_ = P2(tcam, (3.0, b, 0))
    if b < NOSE - 0.2: vruler(tfr.col, xn + 6, yn, yb_, hx('fee761'), f'{NOSE - b:.1f}mm', lx=xn + 22)
    magnifier(img, tfr.col, 196, 330, 44)
    ptext(img, '펜 끝', 196, 276, hx('c0cbdc'), 11, box_=True, center=True)
    hxp, hyp = P2(cam, (0, st['PB'] + 22.0, 0))
    if db < 2.0:
        draw_hand(img, hxp, hyp - 1)
        ptext(img, '누른 채', 60, 186, WHT, 12, box_=True, center=True)
    else:
        ptext(img, '뗌', 60, 186, GREEN, 12, box_=True, center=True)
    lx, ly = P2(cam, P3(LUG_R1, st['x'] / R_SPL, st['Lt'] - 1.0))
    pos = [(hxp + 10, hyp - 6), (196, 330), (lx, ly), (196, 330)][bi]
    burst(img, pos[0], pos[1], 1 - a, col=GREEN if bi >= 2 else ORANGE)
    cx.tag_xy = (8, 386)
    return img

def ball_marks(img, cam, b, alpha, n_ink=True):
    pts = []
    for k in range(8):
        th = k * math.pi / 4 + alpha
        for zc in (0.12, 0.25):
            r = math.sqrt(max(0.0, 0.35 ** 2 - zc ** 2))
            p = (r * math.sin(th), b + r * math.cos(th), zc)
            x, y = P2(cam, p)
            col = hx('2f6db8') if (math.cos(th) < -0.2 and n_ink) else hx('3a4466')
            if 0 <= int(x) < img.shape[1] - 1 and 0 <= int(y) < img.shape[0] - 1:
                img[int(y):int(y) + 2, int(x):int(x) + 2] = col

def tip_scene(cx, db, ppu, yc, t, ink_flow=False, lift_pen=0.0):
    st = rest(1); b = ball_y(st)
    shift = (db * 0.6) % 0.5
    pat = lambda Pw: np.where(np.abs(((Pw[:, 0] / (0.25 * U)) + 0.5) % 1 - 0.5) < 0.06, -1, 0)
    paper = [box(30, 0.12, 6, 'paper', oid=901, pattern=pat, outline=False).xf(T(-shift, b - 0.35 - 0.06 - lift_pen, -1.0)),
             box(30, 0.6, 6, 'desk', oid=903, outline=False).xf(T(0, b - 0.35 - 0.12 - 0.3 - lift_pen, -1.0))]
    if lift_pen < 0.01:
        paper.append(box(6.0, 0.03, 0.5, 'ink', oid=902, outline=False).xf(T(-3.0, b - 0.35 + 0.015, 0.0)))
    st2 = dict(st)
    ink = [lathe([(0.0, b + 0.36), (0.17, b + 0.34), (0.17, b + 0.62), (0.54, b + 1.1), (0.54, b + 7.0), (0.0, b + 7.0)], 14, 'ink',
                 clip=CLIPL, cap='ink', oid=24, close=False, outline=False)]
    dx, dy = drift(db * 0.5, 0.004, 0.003)
    cam = mkcam((dx, b + yc + dy, 0.0), 0, EL, ppu, lift=LIFT)
    ms = [lathe(tip_profile(b), 32, 'brass', clip=CLIPZ, cap='cutw', oid=20, close=False),
          tube(1.5, 1.15, 10.0, 24, 'refill', y0=b + 7.0, clip=CLIPZ, cap='cerc', oid=21),
          cyl(1.14, 10.0, 16, 'ink', y0=b + 7.0, clip=CLIPZ, cap='ink', oid=22, outline=False),
          sphere(0.35, 24, 'carb', oid=23).xf(T(0, b, 0))] + ink + paper
    fr = rend(ms, cam)
    bg_dots(fr, t)
    return fr, fr.col, cam, b

def draw_tip(cx):
    t = cx.t; db = seg_db(cx); bi = seg_bi(cx); a = accent(cx)
    fr, img, cam, b = tip_scene(cx, db, 60.0, 0.75, t)
    alpha = -db * 0.6 / 0.35 * 1.0
    ball_marks(img, cam, b, alpha)
    x0, y0 = P2(cam, (-0.35, b, 0)); x1, _ = P2(cam, (0.35, b, 0))
    yd = y0 + 34
    line2(img, x0, yd, x1, yd, GOLD); img[int(yd) - 3:int(yd) + 4, int(x0)] = GOLD; img[int(yd) - 3:int(yd) + 4, int(x1)] = GOLD
    ptext(img, '0.7mm', (x0 + x1) / 2, yd + 6, GOLD, 13, box_=True, center=True, border=hx('a8780e'))
    if db >= 2.0: ptext(img, '텅스텐 카바이드', 196, 180, hx('c0cbdc'), 11, box_=True, center=True)
    # 공이 도는 방향
    cxp, cyp = P2(cam, (0, b, 0.36))
    for i in range(8):
        aa = -2.4 + i * 0.25
        line2(img, cxp + 30 * math.cos(aa), cyp + 30 * math.sin(aa), cxp + 30 * math.cos(aa + 0.25), cyp + 30 * math.sin(aa + 0.25), WHT)
    thick_arrow(img, 214, 370, 250, 370, WHT, 5); ptext(img, '펜 움직임', 230, 382, WHT, 11, box_=False, center=True)
    spots = [(cxp, cyp + 20), (x0, yd), (cxp, cyp - 20), (x1, yd)]
    burst(img, spots[bi][0], spots[bi][1], 1 - a, col=SKY)
    cx.tag_xy = (8, 160)
    return img

def draw_tip2(cx):
    t = cx.t; db = seg_db(cx); bi = seg_bi(cx); a = accent(cx)
    lift = 0.0 if db < 2.0 else 0.6 * eo((db - 2.0) / 0.5)
    # tip(60칸/cm)과 한 장면으로 이어짐: 경계에서 휙 빠지던 것을 2박 동안 천천히 빠짐
    kz = sm(cx.u / (2 * cx.beat))
    fr, img, cam, b = tip_scene(cx, db if db < 2.0 else 2.0, 60.0 * (26.0 / 60.0) ** kz, 0.75 + (2.6 - 0.75) * kz, t, lift_pen=lift)
    ball_marks(img, cam, b, -min(db, 2.0) * 1.7)
    # 잉크 흐름(중력)
    if db < 2.0:
        x0, y0 = P2(cam, (0, b + 6.5, 0)); x1, y1 = P2(cam, (0, b + 0.6, 0))
        chevrons(img, x0, y0, x1, y1, db * 0.9, SKY, gap=10, size=4)
        ptext(img, '중력', x0 + 36, y0 + 4, SKY, 11, box_=True, center=True)
        thick_arrow(img, x0 + 36, y0 + 18, x0 + 36, y0 + 40, SKY, 5)
    else:
        bx, by = P2(cam, (0, b + 0.3, 0))
        ptext(img, '공기 차단', bx + 54, by - 30, GREEN, 12, box_=True, center=True)
        check(img, bx + 54, by - 12)
        for i in range(3):
            ph = (db * 1.3 + i / 3) % 1.0
            star(img, bx - 60 + 26 * ph, by + 30 - 40 * ph, 1, WHT)
    tx, ty = P2(cam, (0, b, 0))
    spots = [(tx, ty - 40), (tx, ty + 6), (tx, ty), (tx + 54, ty - 40)]
    burst(img, spots[bi][0], spots[bi][1], 1 - a, col=SKY if bi < 2 else GREEN)
    cx.tag_xy = (8, 160)
    return img

# 누름 걸쇠(하트 캠): 걸쇠 면 좌표(mm) 경로 — 누름(아래)·걸림·누름·풀림
HEART = [(0.0, 0.0), (-6.5, -12.0), (-6.5, -22.0), (-2.0, -19.5), (0.0, -16.2), (5.5, -23.0), (7.0, -12.0), (0.0, 0.0)]
ISLAND = [(0.0, -15.0), (-2.4, -17.6), (-4.6, -15.5), (-4.4, -10.5), (0.0, -5.0), (4.4, -10.5), (4.6, -15.5), (2.4, -17.6)]
def heart_pos(db):
    """박 0: 누름(왼쪽 길 아래로), 박 1: 뗌 → 하트 홈에 걸림, 박 2: 누름(오른쪽 아래), 박 3: 뗌 → 위로 풀림."""
    k = min(3, int(db)); f = sm((db - k) / 0.55)
    segs = [[HEART[0], HEART[1], HEART[2]], [HEART[2], HEART[3], HEART[4]], [HEART[4], HEART[5]], [HEART[5], HEART[6], HEART[7]]]
    pts = segs[k]; L = [math.dist(p, q) for p, q in zip(pts[:-1], pts[1:])]; d = f * sum(L)
    for (p, q), l in zip(zip(pts[:-1], pts[1:]), L):
        if d <= l + 1e-9:
            w = d / max(l, 1e-9); return (p[0] + (q[0] - p[0]) * w, p[1] + (q[1] - p[1]) * w)
        d -= l
    return pts[-1]

def draw_latch(cx):
    t = cx.t; db = seg_db(cx); bi = seg_bi(cx); a = accent(cx)
    px_, py_ = heart_pos(db)
    door = py_ * 0.6                   # 문은 핀과 함께 위아래
    dx, dy = drift(db * 0.5, 0.3, 0.2)
    cam = mkcam((dx, -9.0 + dy, 0.0), 0, EL, 6.0, lift=LIFT)
    ms = [box(70, 5, 26, 'wood', oid=60).xf(T(0, 14.5 + door, 0)),                   # 문(아래로 눌림)
          box(36, 34, 12, 'latch', oid=62).xf(T(0, -16.0, -3.0)),                    # 걸쇠 통
          box(4, 12, 4, 'plng', oid=63).xf(T(0, 6.0 + door, -1.0))]                     # 미는 막대
    fr = rend(ms, cam); img = fr.col; bg_dots(fr, t)
    def F(p): return P2(cam, (p[0] * 1.2, p[1] * 1.0 - 2.0, 3.2))
    tr = [F(p) for p in HEART]
    for o in range(-3, 4):
        for (p0, p1) in zip(tr[:-1], tr[1:]):
            line2(img, p0[0] + o, p0[1], p1[0] + o, p1[1], hx('0e1326'))
            line2(img, p0[0], p0[1] + o, p1[0], p1[1] + o, hx('0e1326'))
    for (p0, p1) in zip(tr[:-1], tr[1:]):
        line2(img, p0[0], p0[1], p1[0], p1[1], hx('262b44'))
    poly_fill(img, [F(p) for p in ISLAND], hx('8b9bb4'), hx('c0cbdc'), hx('3a4466'))
    qx, qy = F((px_, py_))
    rx, ry = P2(cam, (0, 0.5 + door, 3.0))
    for o in (0, 1):
        line2(img, rx + o, ry, qx + o, qy, INK); line2(img, rx + o, ry - 1, qx + o, qy - 1, hx('e2e8f2'))
    img[int(qy) - 4:int(qy) + 5, int(qx) - 4:int(qx) + 5] = INK; img[int(qy) - 3:int(qy) + 4, int(qx) - 3:int(qx) + 4] = GOLD
    img[int(qy) - 3:int(qy) - 1, int(qx) - 3:int(qx) - 1] = hx('fff4b0')
    if db < 1.0 or 2.0 <= db < 3.0:
        tx_, ty_ = P2(cam, (8.0, 17.0 + door, 0)); draw_hand(img, tx_, ty_, sc=3)
    callout(img, '하트 홈', 214, 380, *F((4.6, -14.0)), hx('c0cbdc'))
    k = min(3, int(db))
    ptext(img, ['누름', '걸림!', '누름', '풀림!'][k], 214, 186, [WHT, GOLD, WHT, GREEN][k], 12, box_=True, center=True)
    burst(img, qx, qy, 1 - a, col=hx('b55088'))
    cx.tag_xy = (8, 386)
    return img

def draw_calc(cx):
    t = cx.t; db = seg_db(cx); bi = seg_bi(cx); a = accent(cx)
    sA = rest(0); sB = rest(1); XA, XB = -9.0, 9.0
    dx, dy = drift(db * 0.5, 0.4, 0.3)
    cam = mkcam((dx + 0.0, 58.0 + dy, 0.0), 0, EL, 1.75, lift=LIFT + 20)
    msA = [m.xf(T(XA, 0, 0)) for m in static_meshes() + dyn_meshes(sA)]
    msB = [m.xf(T(XB, 0, 0)) for m in static_meshes() + dyn_meshes(sB)]
    fr = rend(msA + msB, cam); img = fr.col; bg_dots(fr, t)
    # 버튼 확대경(두 펜 같이)
    R = 56; W = 2 * R + 4
    icam = mkcam((0.0, 123.0, 0.0), 0, EL, 4.0, W=W, H=W)
    ifr = rend(msA + msB, icam); bg_dots(ifr, t)
    yA = P2(icam, (XA, sA['PB'] + 22.0, 0))[1]; yB = P2(icam, (XB, sB['PB'] + 22.0, 0))[1]
    for xx in range(4, W - 4, 2): ifr.col[int(yA), xx] = GOLD
    for xx in range(4, W - 4, 2): ifr.col[int(yB), xx] = hx('ff7a7a')
    vruler(ifr.col, W // 2, yA, yB, GOLD, '3.5mm', lx=W // 2)
    bx, by = P2(cam, (0.0, 123.0, 0))
    magnifier(img, ifr.col, 135, 222, R, src_xy=(bx, by) if by > 290 else None)
    xa_ = P2(cam, (XA, 0, 0))[0]; xb_ = P2(cam, (XB, 0, 0))[0]
    tA = P2(cam, (XA, ball_y(sA), 0)); tB = P2(cam, (XB, ball_y(sB), 0))
    ptext(img, '심 들어감', xa_ - 40, tA[1] - 10, hx('f6757a'), 11, box_=True, center=True)
    ptext(img, '심 나옴', xb_ + 40, tB[1] - 10, GREEN, 11, box_=True, center=True)
    if db >= 2.0:
        ptext(img, '6.5 - 3.0 = 3.5mm', 135, 300, GOLD, 11, box_=True, center=True, border=hx('a8780e'))
    spots = [(135, 222), (tB[0], tB[1] + 3), (135, 222), (tB[0], tB[1] + 3)]
    burst(img, spots[bi][0], spots[bi][1], 1 - a, col=GOLD)
    cx.tag_xy = (8, 388)
    return img

def draw_recap(cx):
    t = cx.t; db = seg_db(cx); bi = seg_bi(cx); a = accent(cx)
    n0 = 0 if db < 2.0 else 1
    ph = db if db < 2.0 else db - 2.0
    st = click(n0, ph)
    # 빠른 한 번 딸깍: 2박 동안 누름(0~0.5박)+뗌(0.5~1.5박)
    ph2 = min(2.0, ph / 0.75)
    st = click(n0, ph2)
    x0c = 0.6 * PITCH + PITCH * sm(cx.u / (4 * cx.beat))   # 한 마디 동안 부드럽게 옆으로(박마다 몰리지 않게)
    img, X, Y = unrolled_frame(cx, st, x0c, a=a, t=t)
    lx, ly = X(st['x']), Y(st['Lt'] - 1.3)
    labs = ['누름', '돌기', '턱' if n0 == 0 else '쑥']
    k = min(2, int(ph2 / 0.7))
    ptext(img, ' → '.join(labs[:k + 1]), 108, 186, GOLD if n0 == 0 else hx('f6757a'), 12, box_=True, center=True)
    spots = [(lx, Y(st['PB'] + 0.3)), (lx, ly), (lx, Y(st['PB'] + 0.3)), (lx, ly)]
    burst(img, spots[bi][0], spots[bi][1], 1 - a, col=GREEN if n0 == 0 else hx('f6757a'))
    cx.tag_xy = None
    return img

def draw_end(cx):
    u = cx.u; a = accent(cx)
    st = rest(0)
    cam, img, (hxp, hyp), (tx, ty) = draw_whole(cx, st, u, a, hand=True)
    if a > 0.2: star(img, hxp + 12, hyp - 8, 2 + 3 * a)
    ptext(img, '심 들어감', 196, 392, hx('f6757a'), 11, box_=True, center=True)
    cx.tag_xy = None
    return img

def draw3(cx):
    sid = cx.seg['id']
    return {'real': draw_real, 'parts': draw_parts, 'unroll': draw_unroll, 'click1': draw_click1, 'click2': draw_click2,
            'spring': draw_spring_seg, 'twist': draw_twist, 'decide': draw_decide, 'tip': draw_tip, 'tip2': draw_tip2,
            'latch': draw_latch, 'calc': draw_calc, 'recap': draw_recap}.get(sid, draw_end)(cx)
