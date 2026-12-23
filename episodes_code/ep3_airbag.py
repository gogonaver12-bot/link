"""에어백 편(2세대, 3D 도트). 운전석 에어백 + 충돌 센서 + 인플레이터 + 안전띠 프리텐셔너.
단위: 차 장면 1 = 0.1 m(100mm). 실제 비율(근사):
  차 길이 4.5m, 휠베이스 2.7m, 타이어 지름 634mm, 핸들 지름 370mm(가정), H-포인트 높이 480mm.
  운전석 에어백 약 60L(SEAT: 풀사이즈 운전석 60~65L) → 지름 680mm(가정) 납작한 타원체, 두께 = 계산 248mm.
  인플레이터(원반형) 지름 60mm·높이 35mm(가정). 가스 발생기 속 화학은 다루지 않음(일반 '가스 발생기').
시간(예시 타임라인, 충돌 시작 = 0ms): 약 15ms 점화(NHTSA EDR 연구: 실제 사고 1단계 점화 중앙값 15ms),
  점화 후 약 30ms 동안 부풂(위키백과: 약 20~30ms) → 45ms 완전히 부풂(NHTSA: 1/20초 안), 60ms 몸이 닿음, 이후 구멍으로 빠짐.
느린 화면: 1박(0.625초) = 7.5ms → 1/83 속도. 비트 beats/s-airbag 96bpm 16마디. CYCLE_BEATS=4: 한 사이클 = 한 마디."""
import numpy as np, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import *
from PIL import Image, ImageDraw, ImageFont

ENGINE3 = True
SCENE_Y = 120
BPM = 96.0
BEAT = 60 / BPM
MS_BEAT = 7.5                 # 느린 화면 1박 = 7.5ms
REAL_PERIOD = 4 * MS_BEAT / 1000.0   # 한 마디(4박) = 30ms → 1/83 속도
CYCLE_BEATS = 4
NEXT_TEXT = '다음 원리: 매일 원리 하나씩!'
LOOP_MODE = 'rewind'          # 첫 구간은 이야기(달리다 쾅) → 끝 1박은 첫 장면(달리는 중)으로 되감기

def C(h): return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
TC = {'imp': C('c83028'), 'sense': C('2a6ad0'), 'fire': C('d0621c'), 'gas': C('2a8aa0'), 'full': C('2a9a4a'),
      'mems': C('7a50b8'), 'vent': C('2a8aa0'), 'belt': C('b07a1c'), 'phys': C('b0781c')}
SLOW = f'1/{BEAT / (MS_BEAT / 1000):.0f} 속도'   # 96bpm: 0.625초 / 7.5ms = 1/83
SEGMENTS = [
    dict(id='real', bars=1, label='실제 속도', sub='충돌 시험 · 운전석 절개도',
         caps=[(0, '에어백은 어떻게', '0.03초 만에?', 'How does it fill in 0.03 s?')],
         tags=[(2, 4, '쾅! 충돌|CRASH', TC['imp'])]),
    dict(id='sense', bars=1, label=SLOW, sub='1박 = 7.5ms · 같은 충돌 다시',
         caps=[(0, '0ms 충돌!', '센서가 급감속 감지', 'Sensors feel the jolt'),
               (2, '약 15ms 만에', '제어기가 점화!', '~15 ms: the control unit fires')],
         tags=[(0, 1, '0ms 충돌|IMPACT', TC['imp']), (1, 2, '7.5ms 감지|SENSE', TC['sense']),
               (2, 3, '15ms 점화|FIRE', TC['fire']), (3, 4, '22.5ms 가스|GAS', TC['gas'])]),
    dict(id='inflate', bars=1, label=SLOW, sub='1박 = 7.5ms · 핸들 확대',
         caps=[(0, '가스가 백을', '약 30ms 만에 꽉', 'Gas fills it in ~30 ms'),
               (2, '1/20초도 안 돼서', '완전히 부풂', 'Full in under 1/20 s')],
         tags=[(0, 1, '30ms|30 ms', TC['gas']), (1, 2, '37.5ms|37.5 ms', TC['gas']),
               (2, 3, '45ms 꽉!|FULL', TC['full']), (3, 4, '52.5ms|52.5 ms', TC['full'])]),
    dict(id='catch', bars=1, label=SLOW, sub='1박 = 7.5ms · 위에서 본 모습',
         caps=[(0, '60ms 몸이 닿고', '백이 받아낸다', 'The bag catches you'),
               (2, '운전석 에어백', '약 60L 쿠션', 'Driver bag: about 60 L')],
         tags=[(0, 1, '60ms 닿음|CONTACT', TC['imp']), (1, 4, '받아내기|CUSHION', TC['full'])]),
    dict(id='mems1', bars=1, label='센서 확대', sub='가속도 센서(MEMS) · 움직임 과장',
         caps=[(0, '센서 속 작은 추가', '쏠리면 신호', 'A tiny mass shifts'),
               (2, '급브레이크는', '기준 아래: 안 터짐', 'Hard braking: below the line')],
         tags=[(0, 4, '급브레이크|HARD BRAKING', TC['sense'])]),
    dict(id='mems2', bars=1, label='센서 확대', sub='가속도 센서(MEMS) · 움직임 과장',
         caps=[(0, '충돌은 순식간에', '기준선을 넘는다', 'A crash shoots past the line'),
               (2, '그때만', '점화 신호!', 'Only then: FIRE')],
         tags=[(0, 2, '충돌|CRASH', TC['imp']), (2, 4, '점화 신호|FIRE SIGNAL', TC['fire'])]),
    dict(id='inside1', bars=1, label='구조 확대', sub='인플레이터(가스 발생기) 반 절개',
         caps=[(0, '전기 신호가', '점화기를 켜면', 'Current sets off the igniter'),
               (2, '가스 발생기가', '가스를 확 뿜는다', 'The gas generator bursts out gas')],
         tags=[(0, 1, '1 전기|CURRENT', TC['sense']), (1, 2, '2 점화기|IGNITER', TC['fire']),
               (2, 3, '3 가스 발생|GAS', TC['fire']), (3, 4, '4 필터 → 구멍|FILTER → PORTS', TC['gas'])]),
    dict(id='inside2', bars=1, label='구조 확대', sub='접힌 나일론 백 · 핸들 커버',
         caps=[(0, '가스가 접힌', '나일론 백을 편다', 'Gas unfolds the nylon bag'),
               (2, '커버를 찢고', '핸들 밖으로', 'It tears the cover open')],
         tags=[(0, 2, '접힌 백|FOLDED BAG', TC['gas']), (2, 4, '커버 찢김|COVER OPENS', TC['fire'])]),
    dict(id='twist1', bars=1, label='반전', sub='시험대 · 핸들 쪽에서 본 백',
         caps=[(0, '반전! 닿는 순간', '이미 쪼그라드는 중', 'Twist: it is already deflating'),
               (2, '뒤쪽 구멍으로', '가스가 빠져나감', 'Gas escapes through the vents')],
         tags=[(0, 4, '배출 구멍|VENT HOLES', TC['vent'])]),
    dict(id='twist2', bars=1, label='반전', sub='구멍 없는 백(가정) vs 진짜 백',
         caps=[(0, '구멍이 없으면', '탱탱한 공처럼 튕김', 'No vents: you bounce back'),
               (2, '빠지면서 받아야', '푹신하게 멈춤', 'Venting = a soft stop')],
         tags=[(0, 4, '구멍 없음 vs 있음|NO VENT vs VENT', TC['vent'])]),
    dict(id='impulse1', bars=1, label='원리 확대', sub='충격량 = 힘 × 시간',
         caps=[(0, '멈추는 데 걸리는', '시간을 늘리면', 'Stretch the stopping time'),
               (2, '같은 충격량도', '힘은 작아진다', 'Same impulse, less force')],
         tags=[(0, 4, '넓이 = 충격량|AREA = IMPULSE', TC['phys'])]),
    dict(id='impulse2', bars=1, label='원리 확대', sub='힘을 넓은 면으로',
         caps=[(0, '시간 5배면', '힘은 1/5 (예시)', '5x the time = 1/5 the force'),
               (2, '넓은 면으로', '힘을 나눠 받음', 'Spread over a big area')],
         tags=[(0, 2, '시간 5배|5x TIME', TC['phys']), (2, 4, '면적 넓게|WIDE AREA', TC['full'])]),
    dict(id='belt1', bars=1, label='함께 작동', sub='안전띠 프리텐셔너 · 1박 = 7.5ms',
         caps=[(0, '같은 순간 안전띠도', '확 당겨 잡는다', 'The belt snaps tight too'),
               (2, '프리텐셔너가', '느슨함을 없앰', 'The pretensioner removes slack')],
         tags=[(0, 2, '감김 장치|RETRACTOR', TC['belt']), (2, 4, '당김!|PRETENSION', TC['belt'])]),
    dict(id='belt2', bars=1, label='함께 작동', sub='안전띠 + 에어백',
         caps=[(0, '안전띠가 몸을', '제자리에 잡고', 'The belt holds you in place'),
               (2, '에어백이', '얼굴·가슴을 받음', 'The bag cushions head and chest')],
         tags=[(0, 2, '안전띠|SEAT BELT', TC['belt']), (2, 4, '에어백|AIRBAG', TC['full'])]),
    dict(id='recap', bars=1, label='실제 속도', sub='전부 한 번에 · 뒤에서 본 모습',
         caps=[(0, '이 모든 게', '눈 깜짝할 새', 'All in a blink'),
               (2, '에어백은 안전띠와', '함께일 때 최강', 'Best together with a seat belt')]),
    dict(id='end', bars=1, label='원리 #41', sub='자동차 속 · 비트 머신'),
]
# 소리 성격: 충돌 '쾅'(hit+clunk) · 백 '펑'(hit+hiss) · 타임라인 '틱'(ms 시계) · 점화 '지직'(buzz) · 가스 '쉭'(hiss)
SFX = {
    'real': [(0.0, 'whoosh', 0.45), (0.25, 'whoosh', 0.3), (0.5, 'hit', 0.9), (0.5, 'clunk', 0.7), (0.505, 'hiss', 0.7), (0.75, 'tick', 0.3)],
    'sense': [(0.0, 'clunk', 0.8), (0.25, 'tick', 0.7), (0.5, 'buzz', 0.6), (0.5, 'tick', 0.6), (0.75, 'hiss', 0.6)],
    'inflate': [(0.0, 'hiss', 0.7), (0.25, 'whoosh', 0.5), (0.5, 'hit', 0.6), (0.75, 'tick', 0.5)],
    'catch': [(0.0, 'clunk', 0.8), (0.25, 'hiss', 0.5), (0.5, 'hiss', 0.45), (0.75, 'tick', 0.4)],
    'mems1': [(0.0, 'tick', 0.6), (0.25, 'tick', 0.5), (0.5, 'tick', 0.5), (0.75, 'tick', 0.5)],
    'mems2': [(0.0, 'clunk', 0.7), (0.25, 'tick', 0.6), (0.5, 'buzz', 0.7), (0.75, 'click', 0.6)],
    'inside1': [(0.0, 'buzz', 0.6), (0.25, 'click', 0.8), (0.5, 'hiss', 0.6), (0.75, 'whoosh', 0.5)],
    'inside2': [(0.0, 'whoosh', 0.5), (0.25, 'hiss', 0.5), (0.5, 'hit', 0.6), (0.75, 'whoosh', 0.45)],
    'twist1': [(0.0, 'clunk', 0.6), (0.25, 'hiss', 0.6), (0.5, 'hiss', 0.55), (0.75, 'hiss', 0.5)],
    'twist2': [(0.0, 'clunk', 0.6), (0.25, 'tick', 0.5), (0.5, 'hiss', 0.55), (0.75, 'tick', 0.5)],
    'impulse1': [(0.0, 'hit', 0.6), (0.25, 'tick', 0.5), (0.5, 'tick', 0.5), (0.75, 'tick', 0.5)],
    'impulse2': [(0.0, 'clunk', 0.6), (0.25, 'tick', 0.5), (0.5, 'whoosh', 0.45), (0.75, 'tick', 0.5)],
    'belt1': [(0.0, 'clunk', 0.7), (0.25, 'buzz', 0.5), (0.5, 'click', 0.8), (0.75, 'hit', 0.5)],
    'belt2': [(0.0, 'tick', 0.5), (0.25, 'tick', 0.5), (0.5, 'hiss', 0.5), (0.75, 'tick', 0.5)],
    'recap': [(0.0, 'whoosh', 0.45), (0.5, 'hit', 0.9), (0.5, 'clunk', 0.7), (0.505, 'hiss', 0.7)],
    'end': [(0.0, 'click', 0.6), (0.25, 'click', 0.5), (0.5, 'click', 0.5), (0.75, 'whoosh', 0.35)],
}

# =====================================================================
# 재료
# =====================================================================
M = dict(MATS)
M.update({
    'body':  ramp('0e1c3a', '15305e', '1f4a8a', '2f6db8', '4e92e6', 'a8d4ff'),   # 차체(파랑)
    'bodyc': ramp('3e2731', '5a3a3a', '733e39', '8b5a4a', 'b86f50', 'e4a672'),   # 차체 단면
    'trim2': ramp('121320', '1c1e2e', '2a2d42', '3a3e58', '505672', '7a809e'),   # 실내 내장
    'seat':  ramp('0c0c12', '141420', '1e1e2e', '2a2a3e', '3a3a54', '5a5a78'),
    'glass': ramp('0a1a30', '12304e', '1e4a70', '2e6a94', '5a9cc4', 'cdeeff'),
    'dummy': ramp('3a2804', '6e4c08', 'a8780e', 'e0aa1c', 'ffd23c', 'fff4b0'),   # 더미 노랑
    'joint': ramp('08080c', '101016', '18181f', '22222a', '30303a', '50505c'),
    'bag':   ramp('3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'e8eef6', 'ffffff'),   # 나일론 흰색
    'bagc':  ramp('124e89', '2f6db8', '86c8f0', 'b4dcff', 'd6f0ff', 'ffffff'),   # 백 단면(속 가스)
    'cover': ramp('0c0c12', '16161e', '22232c', '30323e', '444756', '6c7080'),
    'conc':  ramp('2a2e40', '4a5068', '6a7088', '8b9bb4', 'aeb8cc', 'dfe6f0'),   # 콘크리트 벽
    'web':   ramp('262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'e4eaf4'),   # 안전띠(잘 보이게 밝은 회색)
    'gen':   ramp('2e1c06', '5a380c', '8a5a14', 'a8781e', 'c89a3a', 'e8c070'),   # 가스 발생기 칸(일반)
    'genc':  ramp('3a2410', '6a4418', '8a5a20', 'a87428', 'c89a3a', 'e8c070'),
    'mesh':  ramp('2a2e3a', '444a5a', '6a7284', '8a93a6', 'aab4ca', 'e4eaf4'),
    'si':    ramp('1a2030', '262e44', '34405c', '4a5a7a', '6a7c9c', '9cb0cc'),
    'sicap': ramp('2a3244', '3a4466', '4a5a7a', '5a6988', '8b9bb4', 'c0cbdc'),
    'pcb':   ramp('04180c', '082a14', '10401e', '18582a', '24743a', '58b06a'),
    'asph2': ramp('0e1020', '161a2c', '1e2338', '262c46', '323a58', '48507a'),
    'stripe': ramp('3a2804', '6e4c08', 'a8780e', 'e0aa1c', 'ffd23c', 'fff4b0'),
    'rubber': ramp('060608', '0c0c10', '141418', '1c1c22', '26262e', '3a3a44'),
    'lamp':  ramp('3a3a20', '7a7040', 'c0b070', 'f0e0a0', 'fff4c8', 'ffffff'),
})
M['_shiny'] = set(MATS['_shiny']) | {'glass', 'body'}
BG = hx('070a16')
GASC = hx('cdeeff'); RED = hx('ff0044'); ORA = hx('f77622'); CYA = hx('2ce8f5'); GRN = hx('63c74d')

# =====================================================================
# 2D 도구(도트 글꼴 Galmuri, 안티앨리어스 없음)
# =====================================================================
FONTDIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts')
_PF = {}
def gfont(size):
    if size not in _PF:
        fn = 'Galmuri11-Bold.ttf' if size % 11 == 0 else 'Galmuri9.ttf'
        _PF[size] = ImageFont.truetype(os.path.join(FONTDIR, fn), size)
    return _PF[size]
_GM = {}
def _glyphs(s, size):
    key = (s, size)
    if key in _GM: return _GM[key]
    f = gfont(size)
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
        bc = col * 0.6 if border is None else np.asarray(border, float)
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
    if 2 <= px < img.shape[1] - 3 and 2 <= py < img.shape[0] - 3:
        img[py - 2:py + 3, px - 2:px + 3] = INK; img[py - 1:py + 2, px - 1:px + 2] = col
    ptext(img, s, tx, ty - 6, col, size, box=True, center=True)

def star(img, x, y, r, col=None, ink=True):
    col = hx('fee761') if col is None else col
    H, W = img.shape[:2]; x = int(round(x)); y = int(round(y)); r = int(round(r))
    def P(xx, yy, c_):
        if 0 <= xx < W and 0 <= yy < H: img[yy, xx] = c_
    for (c_, g) in ((INK, 1), (col, 0)) if ink else ((col, 0),):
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

def chev(img, x, y, dx, dy, col, size=3):
    a = math.atan2(dy, dx)
    for s in (-1, 1):
        line2(img, x + 1, y + 1, x + 1 - size * math.cos(a + s * 0.8), y + 1 - size * math.sin(a + s * 0.8), INK)
    for s in (-1, 1):
        line2(img, x, y, x - size * math.cos(a + s * 0.8), y - size * math.sin(a + s * 0.8), col)

def redx(img, x, y, s=5):
    for o in (-1, 0, 1):
        line2(img, x - s, y - s + o, x + s, y + s + o, INK); line2(img, x - s, y + s + o, x + s, y - s + o, INK)
    for o in (0, 1):
        line2(img, x - s + o, y - s, x + s + o, y + s, RED); line2(img, x - s + o, y + s, x + s + o, y - s, RED)

def check(img, x, y, col=None):
    col = GRN if col is None else col
    pts = [(x - 5, y), (x - 1, y + 4), (x + 6, y - 5)]
    for o in ((1, 1), (0, 1), (1, 0)):
        for i in range(2): line2(img, pts[i][0] + o[0], pts[i][1] + o[1], pts[i + 1][0] + o[0], pts[i + 1][1] + o[1], INK)
    for o in ((0, 0), (0, -1)):
        for i in range(2): line2(img, pts[i][0] + o[0], pts[i][1] + o[1], pts[i + 1][0] + o[0], pts[i + 1][1] + o[1], col)

def puff(img, x, y, r, col=None):
    """도트 연기 덩어리(테두리 + 밝은 면)."""
    if r < 1.2: return
    col = GASC if col is None else col
    H, W = img.shape[:2]; x0, x1 = int(max(0, x - r - 2)), int(min(W, x + r + 3)); y0, y1 = int(max(0, y - r - 2)), int(min(H, y + r + 3))
    if x1 <= x0 or y1 <= y0: return
    yy, xx = np.mgrid[y0:y1, x0:x1]; d2 = (xx - x) ** 2 + (yy - y) ** 2
    sub = img[y0:y1, x0:x1]
    sub[d2 <= r * r] = INK
    sub[d2 <= (r - 1) ** 2] = np.asarray(col, float) * 0.72
    sub[((xx - x + r * 0.3) ** 2 + (yy - y + r * 0.3) ** 2) <= (r * 0.55) ** 2] = col

def P2(cam, p):
    s, _ = cam.proj(np.asarray(p, float)); return float(s[0]), float(s[1])

def oshot(target, yaw, elev, half):
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    fov = 2 * math.degrees(math.atan(half / 400.0))
    return (tuple(np.asarray(target, float) + d * 400.0), tuple(target), fov)
def sdrift(sh, t, ax=0.4, ay=0.25, per=3.0):
    e, tg, fv = sh; w = 2 * math.pi / per
    o = np.array([ax * math.sin(t * w), ay * math.sin(t * w + 1.3), 0.0])
    return (tuple(np.asarray(e) + o), tuple(np.asarray(tg) + o), fv)
def camof(sh): return Cam(sh[0], sh[1], fov=sh[2])
def shot_mix(a, b, k):
    k = ease(k)
    return (tuple(lerp(a[0], b[0], k)), tuple(lerp(a[1], b[1], k)), float(lerp(a[2], b[2], k)))

def clamp01(f): return min(1.0, max(0.0, f))
def eo(f, p=2.2): f = clamp01(f); return 1 - (1 - f) ** p
def acc(cx, tau=0.09): return math.exp(-cx.beat_since / tau)

def align(d):
    d = np.asarray(d, float); d = d / np.linalg.norm(d); y = np.array([0, 1.0, 0])
    v = np.cross(y, d); c_ = float(y @ d); Mx = np.eye(4)
    if np.linalg.norm(v) < 1e-9:
        if c_ < 0: Mx[1, 1] = -1; Mx[0, 0] = -1
        return Mx
    vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    Mx[:3, :3] = np.eye(3) + vx + vx @ vx / (1 + c_)
    return Mx

def rod(a, b, r, mat, n=8, **kw):
    a = np.asarray(a, float); b = np.asarray(b, float); L = max(1e-4, np.linalg.norm(b - a))
    return cyl(r, L, n, mat, y0=0.0, **kw).xf(chain(T(*a), align(b - a)))

def bx(x0, x1, y0, y1, z0, z1, mat, **kw):
    return box(x1 - x0, y1 - y0, z1 - z0, mat, **kw).xf(T((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))

def zext(poly, z0, z1, mat, **kw):
    return extrude(poly, z1 - z0, mat, **kw).xf(T(0, 0, (z0 + z1) / 2))

def refine(m, maxlen):
    V = [tuple(v) for v in m.V]; F = [tuple(f) for f in m.F]; out = []
    while F:
        a, b, c_ = F.pop()
        A, B, Cc = np.array(V[a]), np.array(V[b]), np.array(V[c_])
        l = [np.linalg.norm(B - A), np.linalg.norm(Cc - B), np.linalg.norm(A - Cc)]
        k = int(np.argmax(l))
        if l[k] <= maxlen: out.append((a, b, c_)); continue
        if k == 0: V.append(tuple((A + B) / 2)); n = len(V) - 1; F += [(a, n, c_), (n, b, c_)]
        elif k == 1: V.append(tuple((B + Cc) / 2)); n = len(V) - 1; F += [(a, b, n), (a, n, c_)]
        else: V.append(tuple((Cc + A) / 2)); n = len(V) - 1; F += [(a, b, n), (n, b, c_)]
    m2 = m.copy(); m2.V = np.array(V, float); m2.F = np.array(out, int); return m2

def keep_faces(m, test):
    A, B, Cc = m.V[m.F[:, 0]], m.V[m.F[:, 1]], m.V[m.F[:, 2]]
    N = np.cross(B - A, Cc - A); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
    m2 = m.copy(); m2.F = m.F[test(N)]; return m2

def merge_same(ms):
    groups = {}; order = []
    for m in ms:
        if m is None or len(m.F) == 0: continue
        key = (m.mat, m.oid, repr(m.clip), m.cap, id(m.pattern) if m.pattern is not None else 0, m.outline, m.emit, getattr(m, 'bold', False))
        if key not in groups: groups[key] = []; order.append(key)
        groups[key].append(m)
    out = []
    for key in order:
        g = groups[key]
        if len(g) == 1: out.append(g[0]); continue
        V = []; F = []; off = 0
        for m in g: V.append(m.V); F.append(m.F + off); off += len(m.V)
        m2 = g[0].copy(); m2.V = np.vstack(V); m2.F = np.vstack(F); out.append(m2)
    return out

HATCHED = ('bodyc', 'cut', 'sicap', 'genc')
def rehatch(img, step=5):
    H, W = img.shape[:2]; yy, xx = np.mgrid[0:H, 0:W]; line = ((xx + yy) % step) == 0
    for nm in HATCHED:
        c1, c3 = M[nm][1], M[nm][3]
        m = np.all(img == c1, -1) | np.all(img == c3, -1)
        if not m.any(): continue
        img[m] = c3; img[m & line] = c1
    return img

def R3(ms, cam, bg=BG, light=None):
    ms = merge_same([m for m in ms if m is not None])
    fr = render(ms, cam, M, bg=bg) if light is None else render(ms, cam, M, bg=bg, light=light)
    rehatch(fr.col); return fr

_cache = {}
def cached(key, fn):
    if key not in _cache: _cache[key] = fn()
    return _cache[key]

def bg_dots(img, oid, t):
    H, W = img.shape[:2]; yy, xx = np.mgrid[0:H, 0:W]; o = int(t * 15)
    m = (oid == 0) & (((xx + o) % 14) == 0) & (((yy + o // 2) % 14) == 0)
    img[m] = hx('1c2442')

# =====================================================================
# 충돌 타임라인(충돌 시작 = 0ms). 차 장면 1 = 0.1m
# =====================================================================
V0 = 0.156          # 시속 약 56km(15.6m/s) = 0.156 단위/ms (연출용 예시 속도)
TSTOP = 75.0        # 승객 칸이 멈추기까지(연출)
T_FIRE, T_FULL = 15.0, 45.0
def crush(t):
    if t <= 0: return 0.0
    t = min(t, TSTOP); return V0 * t - V0 * t * t / (2 * TSTOP)
def disp(t):
    return V0 * t if t < 0 else crush(t)
def bagk(t):
    if t < T_FIRE: return 0.0
    return eo((t - T_FIRE) / (T_FULL - T_FIRE), 1.6)
def vent(t): return clamp01((t - T_FULL) / 70.0)
def rel(t):
    """승객이 차 안에서 앞으로 쏠린 거리(가슴, 단위)."""
    if t < T_FIRE: return 0.0
    if t < 60: return 1.5 * ((t - T_FIRE) / 45.0) ** 2
    if t < 90: s = (t - 60) / 30.0; return 1.5 + 1.1 * (1 - (1 - s) ** 2)
    return 2.6 - 0.25 * ease(clamp01((t - 90) / 40.0))
def belt_k(t): return clamp01((t - 11.0) / 6.0)

# =====================================================================
# 차 실내 절개(운전자 중심선 z=0, 카메라 +z 쪽. 차 오른쪽 반은 z>2.6에서 잘라냄)
# =====================================================================
CLIPB = ((0.0, 0.0, 1.0), 2.6)
CLIPR = ((0.0, 0.0, 1.0), -2.9)      # 지붕·유리는 운전자 너머까지 잘라 머리가 보이게
FIREWALL = 7.4; BUMPER = 17.2
RT = 3.17; XF, XR = 8.0, -19.0          # 앞·뒤 바퀴 중심
HUB = np.array([4.2, 8.6, 0.0])          # 핸들 중심
TILT = math.radians(25)
NRM = np.array([-math.cos(TILT), math.sin(TILT), 0.0])    # 핸들 면이 운전자를 보는 방향
PUP = np.array([math.sin(TILT), math.cos(TILT), 0.0])     # 핸들 면 안의 '위'
WR = 1.85                                  # 핸들 반지름(370mm)
BAG_R, BAG_H = 3.4, 1.24                   # 백 반지름 340mm, 반두께 124mm(60L 계산)
ACU = np.array([5.2, 2.6, 3.4])            # 에어백 제어기(가운데 터널, 절개면 너머라 따로 보임)

def body_pat(Pw):
    x, y = Pw[:, 0], Pw[:, 1]
    crease = np.abs(y - 8.2) < 0.08
    seam = (np.abs(x + 3.6) < 0.06) & (y < 9.6)
    return np.where(seam, -3, np.where(crease, 1, 0))

def car_static():
    k = dict(clip=CLIPB, cap='bodyc')
    ms = []
    # 먼 쪽(운전석 문 쪽, z=-4.2) 차 옆면: 허리선 아래 판 + 기둥 + 지붕선
    lower = [(-28.0, 3.0), (-28.2, 8.6), (-24.0, 9.4), (-17.0, 9.6), (FIREWALL, 9.6), (13.0, 9.0), (16.8, 8.2), (17.2, 5.0), (16.6, 2.4),
             (11.5, 2.4), (11.4, 4.6), (10.2, 6.5), (8.0, 7.1), (5.8, 6.5), (4.6, 4.6), (4.4, 2.0),
             (-15.6, 2.0), (-15.4, 4.6), (-16.8, 6.5), (-19.0, 7.1), (-21.2, 6.5), (-22.4, 4.6), (-22.6, 2.4)]
    ms.append(zext(lower, -4.45, -4.2, 'body', oid=100, pattern=body_pat))
    for (x0, x1, y0, y1) in ((-3.9, -3.0, 9.6, 14.0), (-14.6, -12.6, 9.6, 13.6)):
        ms.append(bx(x0, x1, y0, y1, -4.4, -4.15, 'body', oid=100))
    ms.append(zext([(9.6, 9.6), (10.3, 9.6), (3.0, 14.3), (2.2, 14.3)], -4.4, -4.15, 'body', oid=100))      # A필러
    ms.append(zext([(-14.6, 9.6), (-12.6, 9.6), (-17.0, 12.0), (-21.0, 10.0), (-23.5, 9.6)], -4.4, -4.15, 'body', oid=100))   # C필러
    # 지붕·바닥·방화벽·후드·트렁크(잘린 면 = 단면)
    kr = dict(clip=CLIPR, cap='bodyc')
    ms.append(zext([(2.4, 14.0), (3.0, 14.4), (-13.2, 14.0), (-13.6, 13.6)], -4.4, 9.0, 'body', oid=101, **kr))
    ms.append(bx(-22.0, FIREWALL, 1.6, 1.9, -4.4, 9.0, 'trim2', oid=102, **k))
    ms.append(bx(FIREWALL - 0.3, FIREWALL, 1.9, 8.4, -4.4, 9.0, 'trim2', oid=103, **k))
    ms.append(zext([(-13.6, 13.6), (-17.2, 11.9), (-17.6, 11.6), (-13.8, 13.3)], -4.4, 9.0, 'glass', oid=104, **kr))   # 뒷유리
    ms.append(zext([(-17.4, 9.7), (-28.0, 9.0), (-28.0, 9.3), (-17.4, 10.0)], -4.4, 9.0, 'body', oid=105, **k))      # 트렁크
    ms.append(bx(-22.0, -21.7, 1.9, 9.6, -4.4, 9.0, 'trim2', oid=103, **k))
    # 대시보드, 앞유리, 뒷좌석
    dash = [(FIREWALL, 5.6), (FIREWALL, 9.9), (9.6, 10.3), (6.4, 10.4), (5.6, 9.5), (5.9, 7.6), (6.6, 5.6)]
    ms.append(zext(dash, -4.2, 9.0, 'trim2', oid=106, **k))
    ms.append(zext([(9.6, 10.3), (9.95, 10.3), (3.1, 14.1), (2.75, 14.1)], -4.4, 9.0, 'glass', oid=107, **kr))
    ms.append(bx(-17.0, -10.5, 2.0, 4.6, -3.8, 9.0, 'seat', oid=108, **k))
    ms.append(zext([(-17.4, 4.6), (-15.6, 4.6), (-15.0, 11.2), (-16.4, 11.4)], -3.8, 9.0, 'seat', oid=108, **k))
    # 먼 쪽 문 안쪽 판(팔걸이)
    ms.append(bx(-9.0, 6.0, 6.6, 7.0, -4.15, -3.5, 'trim2', oid=109))
    # 운전석: 방석, 등받이(뒤로 22도), 머리받침
    ms.append(zext([(-2.8, 3.4), (2.2, 3.6), (2.6, 4.5), (-2.4, 4.4)], -2.5, 2.5, 'seat', oid=110))
    back = [(-2.7, 3.6), (-1.6, 4.0), (-3.6, 11.6), (-4.8, 11.4)]
    ms.append(zext(back, -2.6, 2.6, 'seat', oid=111))
    ms.append(zext([(-4.9, 11.7), (-3.5, 11.9), (-3.8, 13.3), (-5.1, 13.1)], -1.4, 1.4, 'seat', oid=112))
    ms.append(bx(-1.2, 1.2, 1.9, 3.4, -2.0, 2.0, 'dark', oid=113))   # 좌석 레일
    # 페달
    ms.append(rod((6.8, 5.2, -0.6), (7.3, 2.6, -0.6), 0.12, 'steel', 6, oid=114))
    ms.append(bx(7.0, 7.5, 2.0, 2.9, -1.0, -0.2, 'rubber', oid=114))
    # 에어백 제어기(가운데 터널 위, 절개면 너머)
    ms.append(bx(ACU[0] - 0.7, ACU[0] + 0.7, ACU[1] - 0.35, ACU[1] + 0.35, ACU[2] - 0.6, ACU[2] + 0.6, 'alu', oid=115))
    return [refine(m, 4.0) if m.oid in (100, 101, 102, 106) else m for m in ms]

def front_static():
    """방화벽 앞(찌그러지는 부분): 후드, 엔진, 라디에이터, 범퍼, 앞 펜더 위."""
    k = dict(clip=CLIPB, cap='bodyc')
    ms = []
    ms.append(zext([(FIREWALL, 9.6), (13.0, 9.15), (16.8, 8.3), (16.8, 8.0), (13.0, 8.85), (FIREWALL, 9.3)], -4.4, 9.0, 'body', oid=120, **k))
    ms.append(bx(9.0, 13.6, 3.2, 7.8, -2.6, 2.6, 'dark', oid=121))
    ms.append(bx(9.6, 13.0, 7.8, 8.4, -2.0, 2.0, 'alu', oid=122))
    for j in range(3): ms.append(rod((10.0 + j * 1.1, 8.4, -1.0), (10.0 + j * 1.1, 8.4, 1.0), 0.14, 'steel', 6, oid=123))
    ms.append(bx(14.6, 15.2, 3.0, 8.0, -4.0, 2.6, 'alu2', oid=124))
    ms.append(bx(15.2, 16.0, 3.4, 4.0, -4.2, 9.0, 'steel', oid=125, **k))     # 범퍼 빔
    ms.append(zext([(16.0, 2.6), (17.2, 3.0), (17.3, 5.6), (16.8, 8.0), (16.2, 8.0), (16.2, 2.6)], -4.4, 9.0, 'body', oid=126, **k))
    ms.append(bx(16.9, 17.25, 6.0, 7.2, -4.0, -2.6, 'lamp', oid=127, emit=True))
    ms.append(bx(FIREWALL, 16.0, 1.6, 2.2, -4.0, 9.0, 'dark', oid=128, **k))
    return [refine(m, 3.0) for m in ms]

def crumple(ms, cr):
    """방화벽 앞부분을 cr(단위)만큼 납작하게 + 후드가 가운데서 솟음."""
    if cr <= 1e-3: return ms
    L = BUMPER - FIREWALL; s = 1 - cr / L
    out = []
    for m in ms:
        m2 = m.copy(); V = m2.V.copy(); x = V[:, 0]
        f = x > FIREWALL
        u = (x[f] - FIREWALL) / L
        V[f, 0] = FIREWALL + (x[f] - FIREWALL) * s
        V[f, 1] += 1.1 * (cr / L) * np.sin(np.pi * np.clip(u, 0, 1)) * (V[f, 1] > 7.5)
        V[f, 1] -= 0.5 * (cr / L) * np.sin(2 * np.pi * np.clip(u, 0, 1)) * (V[f, 1] < 4.5)
        m2.V = V; out.append(m2)
    return out

def wheels(ang, cr):
    ms = []
    for (xc, oid) in ((XF, 130), (XR, 131)):
        xx = xc if xc < FIREWALL else FIREWALL + (xc - FIREWALL) * (1 - 0.35 * cr / (BUMPER - FIREWALL))
        ms.append(cyl(RT, 2.0, 24, 'rubber', oid=oid).xf(chain(T(xx, RT, -3.2), Rx(math.pi / 2))))
        ms.append(cyl(2.0, 2.1, 20, 'alu2', oid=oid + 2).xf(chain(T(xx, RT, -3.2), Rx(math.pi / 2))))
        for j in range(5):
            a = ang + j * 2 * math.pi / 5
            ms.append(box(1.8, 0.35, 0.3, 'dark', oid=oid + 4).xf(chain(T(xx, RT, -2.1), Rz(a), T(0.9, 0, 0))))
    return ms

# ---------- 핸들 + 에어백 ----------
def wheel_frame():
    """핸들 지역 좌표 → 월드: x=PUP 방향 아님. 지역 y축 = NRM(운전자 쪽), 지역 x = PUP, z = z."""
    Mx = np.eye(4); Mx[:3, 0] = PUP; Mx[:3, 1] = NRM; Mx[:3, 2] = (0, 0, 1); Mx[:3, 3] = HUB
    return Mx

def steering_static():
    ms = []
    prof = [(WR + 0.17 * math.cos(a), 0.17 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9)]
    ms.append(lathe(prof, 28, 'joint', close=False, oid=140))
    for a in (math.pi / 2, -math.pi / 2, math.pi):
        ms.append(box(WR - 0.5, 0.18, 0.4, 'joint', oid=141).xf(chain(Ry(a), T((WR - 0.5) / 2 + 0.5, -0.15, 0))))
    ms.append(cyl(0.9, 0.5, 18, 'cover', y0=-0.45, oid=142))
    ms.append(cyl(0.25, 3.6, 8, 'dark', y0=-4.0, oid=143))
    Mx = wheel_frame()
    return [m.xf(Mx) for m in ms]

def cover_flaps(open_):
    """핸들 가운데 커버: 위·아래 두 쪽으로 갈라져 열림(open_ 0~1)."""
    Mx = wheel_frame(); ms = []
    a = open_ * math.radians(105)
    for s in (1, -1):
        fl = box(0.85, 0.12, 1.6, 'cover', oid=144).xf(T(s * 0.42, 0.0, 0))
        hinge = s * 0.85
        ms.append(fl.xf(chain(T(hinge, 0.06, 0), Rz(-s * a), T(-hinge, 0, 0))).xf(Mx))
    return ms

def bag_pat_fn(wr):
    def f(Pw):
        q = (Pw - HUB) @ NRM
        w = np.sin(Pw[:, 2] * 1.6 + Pw[:, 1] * 0.9) + 0.5 * np.sin(Pw[:, 1] * 2.2 - Pw[:, 0] * 0.7)
        return np.where((np.abs(w) < 0.03 + 0.12 * wr) & (q > 0.6), -1, 0)
    return f
_BAGPAT = {}
def bag_mesh(k, vt, press=0.0, clip=CLIPB, oid=150, hub=None, nrm=None):
    """k: 부푼 정도 0~1, vt: 빠진 정도 0~1, press: 앞면이 눌린 깊이(단위)."""
    if k <= 0.01: return []
    hub = HUB if hub is None else hub; nrm = NRM if nrm is None else nrm
    vol = 1 - 0.38 * vt
    rr = BAG_R * (0.25 + 0.75 * k ** 0.7) * (0.92 + 0.08 * vol)
    hh = BAG_H * min(1.0, 0.35 + 0.9 * k) * vol
    hh2 = max(0.35, hh - press * 0.5)
    ctr = hub + nrm * (hh2 + 0.1)
    key = round(vt * 4) / 4
    pat = _BAGPAT.get(key) or _BAGPAT.setdefault(key, bag_pat_fn(key))
    m = sphere(1.0, 22, 'bag', oid=oid, pattern=pat if vt > 0.3 else None, clip=clip, cap='bagc' if clip else None)
    m = m.xf(chain(T(*ctr), align(nrm), Sc(rr, hh2, rr)))
    return [m]

# ---------- 충돌 더미 ----------
def head_pat_fn(hc):
    def f(Pw):
        d = Pw - hc; side = d[:, 2] > 0.55
        q = (np.sign(d[:, 0]) * np.sign(d[:, 1])) > 0
        ring = np.abs(np.hypot(d[:, 0], d[:, 1]) - 0.5) < 0.07
        return np.where(side & (q | ring), -4, 0)
    return f

def ik2(s, h, l1, l2, bend):
    """2D 두 마디 IK(xy): 어깨 s, 손 h. bend=+1 팔꿈치 아래."""
    s = np.asarray(s, float); h = np.asarray(h, float); d = h - s; L = np.linalg.norm(d[:2])
    L = min(L, l1 + l2 - 1e-3); a = math.acos(np.clip((l1 * l1 + L * L - l2 * l2) / (2 * l1 * L), -1, 1))
    base = math.atan2(d[1], d[0]) - bend * a
    e = s.copy(); e[0] += l1 * math.cos(base); e[1] += l1 * math.sin(base); e[2] = (s[2] + h[2]) / 2
    return e

def dummy_pose(r):
    """r: 가슴이 앞으로 간 거리. 엉덩이는 안전띠에 잡혀 적게, 상체가 앞으로 숙음."""
    hip = np.array([0.0 + 0.35 * r, 4.8, 0.0])
    lean = math.radians(-20) + math.atan2(1.0 * r, 3.6)
    up = np.array([math.sin(lean), math.cos(lean), 0.0])
    sh = hip + up * 5.3
    nod = math.radians(8) * clamp01(r / 1.6) - math.radians(10) * clamp01((r - 1.8) / 0.8)
    hup = np.array([math.sin(lean + nod + math.radians(8)), math.cos(lean + nod + math.radians(8)), 0])
    head = sh + hup * 2.0
    return hip, up, sh, head, lean

def dummy(r, clip=None):
    hip, up, sh, head, lean = dummy_pose(r)
    ms = []
    kw = {}
    fw = np.array([math.cos(lean), -math.sin(lean), 0])
    # 골반·상체(둥근 상자 대신 상자 + 원통)
    ms.append(box(3.0, 1.8, 3.4, 'dummy', oid=160).xf(chain(T(*(hip + up * 0.3)), Rz(-lean))))
    ms.append(box(2.3, 4.2, 3.6, 'dummy', oid=161).xf(chain(T(*(hip + up * 3.1 + fw * 0.15)), Rz(-lean))))
    ms.append(box(2.0, 0.5, 3.7, 'joint', oid=162).xf(chain(T(*(hip + up * 1.0)), Rz(-lean))))
    ms.append(rod(sh - up * 0.2, sh + up * 0.9, 0.42, 'joint', 8, oid=163))
    hm = sphere(1.0, 16, 'dummy', oid=164, pattern=head_pat_fn(head)).xf(chain(T(*head), Sc(1.05, 1.2, 0.92)))
    ms.append(hm)
    # 다리: 엉덩이 → 무릎 → 발(페달)
    for zz in (-0.95, 0.95):
        hp = hip + np.array([0.4, -0.1, zz]); kn = np.array([4.6 + 0.25 * r, 6.0, zz]); ft = np.array([7.0, 2.6, zz * 0.9])
        ms.append(rod(hp, kn, 0.8, 'dummy', 10, oid=165)); ms.append(sphere(0.62, 10, 'joint', oid=166).xf(T(*kn)))
        ms.append(rod(kn, ft, 0.58, 'dummy', 10, oid=167))
        ms.append(box(1.3, 0.6, 0.9, 'joint', oid=168).xf(chain(T(*(ft + np.array([0.3, -0.1, 0]))), Rz(-0.5))))
    # 팔: 어깨 → 핸들 10시·2시
    for zz in (-1.75, 1.75):
        s_ = sh + np.array([0, -0.4, zz * 1.05])
        hand = HUB + WR * (0.1 * PUP) + np.array([0, 0, zz * 1.0])
        el = ik2(s_, hand, 3.0, 2.9, 1)
        ms.append(sphere(0.55, 10, 'joint', oid=169).xf(T(*s_)))
        ms.append(rod(s_, el, 0.5, 'dummy', 8, oid=170)); ms.append(sphere(0.45, 8, 'joint', oid=171).xf(T(*el)))
        ms.append(rod(el, hand, 0.42, 'dummy', 8, oid=172)); ms.append(sphere(0.42, 8, 'joint', oid=173).xf(T(*hand)))
    return ms

def belt_path(r, tight):
    hip, up, sh, head, lean = dummy_pose(r)
    fw = np.array([math.cos(lean), -math.sin(lean), 0])
    slack = 0.45 * (1 - tight)
    dring = np.array([-3.4, 12.3, -3.0])
    p1 = sh + np.array([0, 0.2, -1.4]) + fw * 0.7
    p2 = hip + up * 2.6 + fw * (1.35 + slack) + np.array([0, 0, -0.1])
    p3 = hip + up * 0.7 + fw * (1.6 + slack * 0.6) + np.array([0, 0, 1.6])
    buckle = np.array([-0.4 + 0.3 * r, 4.4, 2.2])
    lap0 = np.array([-1.6, 3.8, -2.4]); lap1 = hip + up * 0.6 + fw * (1.65 + slack * 0.6) + np.array([0, 0, 0])
    return [dring, p1, p2, p3, buckle], [lap0, lap1, buckle]

def belt_meshes(r, tight):
    a, b = belt_path(r, tight); ms = []
    for pts in (a, b):
        for i in range(len(pts) - 1): ms.append(rod(pts[i], pts[i + 1], 0.24, 'web', 6, oid=175))
    ms.append(bx(-3.7, -3.1, 12.0, 12.6, -3.3, -2.8, 'steel', oid=176))
    ms.append(bx(-0.8, 0.0, 3.9, 4.8, 1.9, 2.5, 'red', oid=177))
    return ms

# ---------- 바닥·벽(충돌 시험장) ----------
def floor_pat_fn(s):
    def f(Pw):
        x = Pw[:, 0] + s; z = Pw[:, 2]
        g = (np.abs(((x / 9.0) + 0.5) % 1 - 0.5) < 0.03) | (np.abs(((z / 9.0) + 0.5) % 1 - 0.5) < 0.03)
        lane = (np.abs(z - 8.5) < 0.5) & (((x / 6.0) % 1) < 0.55)
        return np.where(lane, 3, np.where(g, -2, -1))
    return f
def wall_pat_fn(s):
    def f(Pw):
        x = Pw[:, 0] + s; y = Pw[:, 1]
        gx = np.abs(((x / 16.0) + 0.5) % 1 - 0.5) < 0.012
        gy = (np.abs(y - 12.0) < 0.15) | (np.abs(y - 36.0) < 0.15)
        lamp = (np.abs(y - 26.0) < 1.2) & ((((x + 4) / 16.0) % 1) < 0.25)
        return np.where(lamp, 4, np.where(gx | gy, -2, 0))
    return f
def hall(s):
    fl = cached('fl', lambda: refine(keep_faces(box(300, 0.2, 260, 'asph2', oid=900, outline=False).xf(T(0, -0.1, 108)), lambda N: N[:, 1] > 0.5), 12.0))
    wl = cached('wl', lambda: refine(keep_faces(box(300, 60, 0.4, 'wall', oid=901, outline=False).xf(T(0, 30, -22)), lambda N: N[:, 2] > 0.5), 8.0))
    q = round(s * 2) / 2
    return [fl.copy(pattern=floor_pat_fn(q)), wl.copy(pattern=wall_pat_fn(q))]

def barrier_pat(Pw):
    x, y, z = Pw[:, 0], Pw[:, 1], Pw[:, 2]
    st = (((y + z) / 1.6) % 1) < 0.5
    face = np.abs(y - 6.2) < 1.2
    return np.where(face & st, 3, np.where(face, -3, 0))
def barrier(xb):
    return [cached('barr', lambda: refine(bx(0, 14, 0, 12, -10, 14, 'conc', oid=190, pattern=barrier_pat), 3.0)).xf(T(xb, 0, 0))]

def shadow_car():
    return cached('shc', lambda: refine(keep_faces(cyl(1.0, 0.004, 24, 'asph2', outline=False, oid=899, pattern=lambda Pw: np.full(len(Pw), -3)), lambda N: N[:, 1] > 0.5).xf(chain(T(-5.5, 0.01, 2.0), Sc(24, 1, 9))), 3.0))

def car_scene(t, belt_on=True, extra=None, bag_clip=None, wall=True):
    """t: 충돌 기준 ms(음수 = 충돌 전). 메시 목록과 상태."""
    cr = crush(t); s = disp(t)
    ang = -s / RT
    ms = hall(s) + [shadow_car()]
    ms += crumple(cached('car', car_static) + cached('front', front_static), cr)
    ms += wheels(ang, cr)
    ms += cached('steer', steering_static)
    k = bagk(t); vt = vent(t); r = rel(t)
    hip, up, sh, head, lean = dummy_pose(r)
    chest_front = hip + up * 3.4 + np.array([math.cos(lean), -math.sin(lean), 0]) * 1.35
    bag_front = HUB[0] - 0.906 * 2 * BAG_H * (1 - 0.38 * vt)
    press = max(0.0, chest_front[0] - bag_front) * 0.9 if k > 0.6 else 0.0
    ms += cover_flaps(clamp01(k * 3))
    ms += bag_mesh(k, vt, press, clip=bag_clip)
    ms += dummy(r)
    if belt_on: ms += belt_meshes(r, belt_k(t))
    xb = BUMPER + (0.0 if t >= 0 else -V0 * t) - cr
    if xb < 60 and wall: ms += barrier(xb)
    if extra: ms += extra
    return ms, dict(cr=cr, s=s, k=k, vt=vt, r=r, head=head, sh=sh, press=press, xb=xb)

LIGHTC = np.array([-0.35, 0.75, 0.6]); LIGHTC /= np.linalg.norm(LIGHTC)
SH_WIDE = oshot((6.5, 11.0, 0.0), 0, 14.4775, 240 / 11.0)
SH_SENSE = oshot((4.5, 9.0, 0.0), 0, 14.4775, 240 / 10.0)
SH_INFL = oshot((2.2, 8.4, 0.0), 0, 14.4775, 240 / 17.0)
SH_CATCH = oshot((1.8, 8.6, 0.0), 0, 30.0, 240 / 15.0)
SH_BELT = oshot((0.6, 8.2, 0.0), 45, 30.0, 240 / 12.0)
SH_RECAP = oshot((-3.0, 2.6, 2.0), 315, 30.0, 240 / 6.0)

def crash_fx(img, cam, t, st, big=1.0):
    """충돌 순간: 범퍼 앞 불꽃·파편, 유리 금."""
    if 0 <= t < 40:
        k = 1 - t / 40.0
        x, y = P2(cam, (st['xb'], 5.0, 2.6))
        burst(img, x, y, 1 - k, hx('fee761'), n=10, r0=4 * big, r1=18 * big)
        for j in range(10):
            a = hash01(j, 7) * math.pi - math.pi / 2; d = (8 + 26 * hash01(j, 3)) * (1 - k) * big
            put(img, x - abs(math.cos(a)) * d * 0.6, y + math.sin(a) * d, hx('fee761') if j % 2 else hx('f77622'))

# =====================================================================
# 장면들
# =====================================================================
def ms_of(cx, base):
    db = 4 * (cx.cyc + cx.ph)
    return base + db * MS_BEAT, db

def label_parts(img, cam, items):
    for (s_, p, tx, ty, col) in items:
        px, py = P2(cam, p); callout(img, s_, tx, ty, px, py, col)

def draw_real(cx, u=None, calm=False):
    u = cx.u if u is None else u; b = cx.beat
    t = (u - 2 * b) * 1000.0
    if calm: t = (u - 3 * b) * 1000.0 - b * 1000.0    # 끝 마디: 계속 달림, 마지막 박 직전 = 첫 장면 1박째와 같은 위치
    ms, st = car_scene(t)
    sh = sdrift(SH_WIDE, u, 0.5, 0.25, per=4 * b)
    if 0 <= t < 120:
        j = (1 - t / 120.0) * 0.6; sh = (tuple(np.asarray(sh[0]) + [j * math.sin(t), j * 0.5 * math.cos(t * 1.3), 0]),
                                         tuple(np.asarray(sh[1]) + [j * math.sin(t), j * 0.5 * math.cos(t * 1.3), 0]), sh[2])
    cam = camof(sh)
    fr = R3(ms, cam, light=LIGHTC); img = fr.col
    crash_fx(img, cam, t, st)
    if t < 0:
        # 속도선(달리는 중)
        for j in range(6):
            y = 230 + j * 22 + int(6 * math.sin(j * 2.1))
            x0 = (int(-u * 900 + j * 97) % 330) - 40
            line2(img, x0, y, x0 + 26, y, hx('3a4466'))
    if not calm:
        if t >= 0:
            hx_, hy = P2(cam, HUB + NRM * 2.0)
            if t < 200: star(img, hx_, hy, 3 + 8 * max(0, 1 - t / 120.0)); burst(img, hx_, hy, clamp01(t / 60), n=8, r0=5, r1=16)
            ptext(img, '펑!', hx_ + 22, hy - 40, hx('fee761'), 11)
    cx.tag_xy = (8, 380)
    return img

def ms_timeline(img, t, x0=26, y0=394, w=218, t1=90.0):
    """화면 아래 ms 타임라인: 0~90ms, 지금 위치 + 주요 사건 눈금."""
    img[y0 - 5:y0 + 10, x0 - 6:x0 + w + 6] = img[y0 - 5:y0 + 10, x0 - 6:x0 + w + 6] * 0.25 + hx('05060c') * 0.75
    img[y0:y0 + 3, x0:x0 + w] = hx('3a4466')
    k = clamp01(t / t1); img[y0:y0 + 3, x0:x0 + int(w * k)] = hx('feae34')
    for (tm, col) in ((0, RED), (15, ORA), (45, GRN), (60, CYA)):
        xx = x0 + int(w * tm / t1); img[y0 - 3:y0 + 6, xx:xx + 1] = col
    xx = x0 + int(w * k); img[y0 - 4:y0 + 7, xx - 1:xx + 2] = WHT
    ptext(img, f'{t:4.1f}ms', min(max(xx, 40), 230), y0 - 15, hx('fee761'), 11, box=True, center=True)

def draw_sense(cx):
    t, db = ms_of(cx, 0.0)
    ms, st = car_scene(t)
    cam = camof(sdrift(SH_SENSE, cx.u, 0.3, 0.2, per=4 * cx.beat))
    fr = R3(ms, cam, light=LIGHTC); img = fr.col
    crash_fx(img, cam, t, st, 1.3)
    bi = int(db + 1e-6); a = acc(cx)
    ax_, ay = P2(cam, ACU)
    # 제어기 → 핸들 전선(점화 신호)
    path = [ACU, ACU + np.array([0, 1.6, -1.0]), np.array([6.6, 6.4, 0.6]), HUB - NRM * 2.5, HUB]
    pts = [P2(cam, p) for p in path]
    for i in range(len(pts) - 1):
        line2(img, pts[i][0] + 1, pts[i][1] + 1, pts[i + 1][0] + 1, pts[i + 1][1] + 1, INK)
        line2(img, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], hx('feae34') if t >= 15 else hx('5a6988'))
    if 15 <= t < 30:
        f = clamp01((t - 15) / 6.0); L = len(pts) - 1; q = f * L; i = min(int(q), L - 1); kq = q - i
        x = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * kq; y = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * kq
        star(img, x, y, 3 + 3 * a, hx('fff4b0'))
    # 센서 감지 파동(7.5ms~)
    if t >= 6:
        for j in range(3):
            r_ = 4 + ((cx.t * 30 + j * 6) % 18)
            circle2(img, ax_, ay, r_, hx('2ce8f5') if j == 0 else hx('0099db'))
    star(img, ax_, ay, 2 + 6 * a * (1 if bi in (1, 2) else 0.4), hx('2ce8f5'))
    callout(img, '제어기(센서)', 70, 196, ax_, ay, hx('86c8f0'))
    hx_, hy = P2(cam, HUB)
    callout(img, '에어백', 214, 182, hx_, hy, hx('e8eef6'))
    # 확대경: 제어기 속 칩이 번쩍
    ins = acu_inset(t, cx.t)
    from lab3d import magnifier
    magnifier(img, ins, 62, 290, 34, src_xy=(ax_, ay))
    ptext(img, '판단!' if t >= 15 else '감지' if t >= 7.5 else '대기', 62, 330, hx('fee761') if t >= 15 else hx('86c8f0'), 11, center=True)
    ms_timeline(img, t)
    cx.tag_xy = (150, 330)
    return img

def acu_inset(t, tt):
    img = np.empty((76, 76, 3)); img[:] = hx('0c1226')
    img[18:58, 12:64] = hx('10401e'); img[18:20, 12:64] = hx('24743a')
    for j in range(6): img[24 + j * 5, 14:62:3] = hx('58b06a')
    img[30:46, 28:48] = hx('262e44'); img[30:31, 28:48] = hx('6a7c9c')
    on = t >= 7.5; fire = t >= 15
    img[34:42, 32:44] = hx('2ce8f5') if on else hx('34405c')
    if fire:
        img[34:42, 32:44] = hx('fee761')
        burst(img, 38, 38, clamp01((t - 15) / 10), hx('fee761'), n=8, r0=6, r1=22)
    for j in range(5):
        img[58:64, 18 + j * 10:20 + j * 10] = hx('d8e0ec')
    return img

def draw_inflate(cx):
    t, db = ms_of(cx, 30.0)
    ms, st = car_scene(t)
    cam = camof(sdrift(SH_INFL, cx.u, 0.12, 0.08, per=4 * cx.beat))
    fr = R3(ms, cam, light=LIGHTC); img = fr.col
    a = acc(cx); bi = int(db + 1e-6)
    hx_, hy = P2(cam, HUB)
    # 가스 흐름: 핸들 가운데에서 백 속으로 퍼지는 화살표
    for j in range(7):
        ang = -1.2 + j * 0.4
        d = NRM * math.cos(ang) + PUP * math.sin(ang)
        rr = (0.5 + ((cx.t * 2.2 + j * 0.37) % 1.0) * 2.6) * min(1, st['k'] * 1.1 + 0.2)
        p0 = HUB + d * rr; p1 = HUB + d * (rr + 0.35)
        x0, y0 = P2(cam, p0 + np.array([0, 0, 0.1])); x1, y1 = P2(cam, p1 + np.array([0, 0, 0.1]))
        chev(img, x1, y1, x1 - x0, y1 - y0, hx('2ce8f5'), 4)
    tip = HUB + NRM * (2 * BAG_H * min(1.0, 0.35 + 0.9 * st['k']) + 0.1)
    tx, ty = P2(cam, tip)
    star(img, tx, ty, 2 + 7 * a, hx('fee761') if bi != 2 else GRN)
    if t >= 45 - 1e-6:
        check(img, tx + 14, ty - 18)
    callout(img, '나일론 백', 214, 174, *P2(cam, HUB + NRM * 1.6 + PUP * 2.6), hx('e8eef6'))
    callout(img, '핸들', 226, 360, *P2(cam, HUB + PUP * -1.8), hx('c0cbdc'))
    ms_timeline(img, t)
    cx.tag_xy = (8, 352)
    return img

def draw_catch(cx):
    t, db = ms_of(cx, 60.0)
    ms, st = car_scene(t)
    cam = camof(sdrift(SH_CATCH, cx.u, 0.12, 0.08, per=4 * cx.beat))
    fr = R3(ms, cam, light=LIGHTC); img = fr.col
    a = acc(cx); bi = int(db + 1e-6)
    hx_, hy = P2(cam, st['head'] + np.array([1.0, 0, 0]))
    cx_, cy_ = P2(cam, st['sh'] + np.array([1.6, -1.2, 0]))
    # 닿는 곳 별 + 가슴·머리 쪽 화살표(앞으로 쏠림 → 백이 받음)
    star(img, (hx_ + cx_) / 2 + 8, (hy + cy_) / 2, 2 + 7 * a, hx('fee761'))
    for (x, y) in ((hx_ - 26, hy), (cx_ - 30, cy_)):
        o = 4 * (1 - eo(cx.beat_since / cx.beat))
        for j in range(2): chev(img, x + j * 6 + o, y, 1, 0, hx('feae34'), 5)
    # 배출 구멍 가스(45ms 지나면)
    vx, vy = P2(cam, HUB + NRM * 0.5 + PUP * 1.9)
    for j in range(5):
        age = (cx.t * 1.6 + j / 5) % 1.0
        puff(img, vx + 6 + age * 26, vy - 10 - age * 18 + 4 * math.sin(j * 2), 1.5 + age * 4.5)
    callout(img, '배출 구멍', 220, 200, vx, vy, hx('86c8f0'))
    ms_timeline(img, t)
    cx.tag_xy = (8, 352)
    return img

# ---------- 센서(MEMS) ----------
MEMS_HALF = 240 / 2.6
def mems_static():
    ms = []
    ms.append(bx(-48, 48, -3, 0, -36, 36, 'si', oid=200))                  # 바닥 실리콘
    for (x0, x1, z0, z1) in ((-48, 48, -36, -30), (-48, 48, 30, 36), (-48, -42, -30, 30), (42, 48, -30, 30)):
        ms.append(bx(x0, x1, 0, 6, z0, z1, 'si', oid=201))                 # 테두리
    for s in (-1, 1):                                                      # 고정 빗살(양옆)
        for j in range(6):
            z = -20 + j * 8 + 2
            ms.append(bx(s * 40 - (6 if s > 0 else 0), s * 40 + (0 if s > 0 else 6), 0, 5, z - 3, z - 1, 'alu', oid=202))
            ms.append(bx(s * 30 - 2, s * 30 + 2, 0, 5, z - 3, z - 1, 'alu', oid=202) if False else None)
    for s in (-1, 1):
        ms.append(bx(-6, 6, 0, 6, s * 30 - 6 * s, s * 30, 'si', oid=203) if False else None)
        ms.append(bx(-5, 5, 0, 6, (24 if s > 0 else -30), (30 if s > 0 else -24), 'alu2', oid=203))   # 스프링 고정점
    return [m for m in ms if m is not None]

def mems_mass(dx):
    ms = []
    ms.append(bx(-22 + dx, 22 + dx, 1, 5, -16, 16, 'alu2', oid=210))       # 추(질량)
    for j in range(6):
        z = -20 + j * 8 + 4
        for s in (-1, 1):
            ms.append(bx(s * 22 + dx - (0 if s > 0 else 12), s * 22 + dx + (12 if s > 0 else 0), 1.5, 4.5, z - 3, z - 1, 'alu2', oid=211))
    for s in (-1, 1):                                                       # 접힌 스프링(지그재그)
        zA = 16 * s; zB = 24 * s
        for j in range(5):
            xx = -4 + j * 2 + dx * (1 - j / 5.0)
            ms.append(bx(xx - 0.6, xx + 0.6, 1.5, 4.5, min(zA, zB), max(zA, zB), 'steel', oid=212))
    return ms

SH_MEMS = oshot((0.0, -7.5, 3.0), 0, 14.4775, 240 / 2.0)
MR = Rx(math.pi / 2)        # 칩을 세워서 정면 카메라가 위에서 본 것처럼
def QM(p): return (MR @ np.r_[np.asarray(p, float), 1.0])[:3]
LIGHTM = np.array([0.3, 0.6, 0.75]); LIGHTM /= np.linalg.norm(LIGHTM)
def gcurve(kind, x):
    """감속도(g, 그림용 상대값). kind 'brake': 1박마다 작은 언덕, 'crash': 2박째 큰 봉우리."""
    if kind == 'brake':
        ph = x % 1.0; return 0.22 * math.sin(math.pi * min(1, ph / 0.8)) ** 2
    if x < 0.6: return 0.05 * math.sin(x * 9) ** 2
    return 1.15 * math.exp(-((x - 1.6) / 0.55) ** 2) + 0.05

def draw_mems(cx):
    sid = cx.seg['id']; db = 4 * (cx.cyc + cx.ph); a = acc(cx); bi = int(db + 1e-6)
    kind = 'brake' if sid == 'mems1' else 'crash'
    g = gcurve(kind, db)
    dx = 9.0 * g
    cam = camof(sdrift(SH_MEMS, cx.u, 0.6, 0.4, per=4 * cx.beat))
    ms = [m.xf(MR) for m in cached('mems', mems_static) + mems_mass(dx)]
    fr = R3(ms, cam, light=LIGHTM); img = fr.col
    bg_dots(img, fr.oid, cx.t)
    # 추 위 화살표(관성: 차가 서도 추는 앞으로)
    mx, my = P2(cam, QM((dx + 36, 6, 0)))
    if g > 0.04:
        for j in range(1 + int(g * 4)): chev(img, mx + j * 5, my, 1, 0, hx('feae34'), 4 + int(g * 3))
    callout(img, '추(질량)', 66, 166, *P2(cam, QM((dx - 8, 5, -8))), hx('e4eaf4'))
    callout(img, '스프링', 214, 166, *P2(cam, QM((dx * 0.5, 4, 20))), hx('c0cbdc'))
    callout(img, '고정 빗살', 214, 296, *P2(cam, QM((40, 5, 6))), hx('86c8f0'))
    # 그래프(아래): 감속도 vs 기준선
    x0, y0, gw, gh = 22, 312, 226, 62
    img[y0 - 3:y0 + gh + 3, x0 - 3:x0 + gw + 3] = INK; img[y0 - 2:y0 + gh + 2, x0 - 2:x0 + gw + 2] = hx('3a4466')
    img[y0:y0 + gh, x0:x0 + gw] = hx('0a1024')
    ythr = y0 + gh - 4 - int(0.6 * (gh - 8))
    for xx in range(x0, x0 + gw, 4): img[ythr:ythr + 1, xx:xx + 2] = RED
    ptext(img, '기준', x0 + gw - 22, ythr - 12, hx('ff6070'), 9, box=False)
    n = int(gw * clamp01(db / 4.0))
    prev = None; fired = False
    for i in range(n):
        xv = 4.0 * i / gw; gv = gcurve(kind, xv)
        yy = y0 + gh - 4 - int(min(1.2, gv) / 1.2 * (gh - 8) * 1.0 / 0.84 * 0.84)
        yy = max(y0 + 1, yy)
        col = hx('fee761') if (kind == 'crash' and yy < ythr) else hx('2ce8f5')
        if prev is not None: line2(img, x0 + i - 1, prev, x0 + i, yy, col)
        img[yy:yy + 2, x0 + i] = col; prev = yy
        if kind == 'crash' and yy < ythr: fired = True
    if prev is not None: star(img, x0 + n, prev, 2 + 4 * a, hx('fee761') if fired else CYA)
    ptext(img, '감속도', x0 + 4, y0 + 3, hx('86c8f0'), 9, box=False)
    if kind == 'brake' and db >= 2: ptext(img, '안 터짐', 136, 270, hx('86c8f0'), 11, center=True); redx(img, 182, 276)
    if kind == 'crash' and db >= 2:
        ptext(img, '점화!', 136, 266, hx('fee761'), 11, center=True)
        burst(img, 136, 272, clamp01((db - 2)), hx('fee761'), n=10, r0=10, r1=30)
    cx.tag_xy = (8, 388)
    return img

# ---------- 인플레이터 절개(단위 1 = 1mm) ----------
CLIPI = ((0.0, 0.0, 1.0), 0.0)
SH_INF = oshot((0.0, 18.0, 0.0), 45, 30.0, 240 / 2.5)
LIGHTI = np.array([0.62, 0.45, 0.64]); LIGHTI /= np.linalg.norm(LIGHTI)
NPORT = 12
IA0, IA1 = 0.0, math.pi      # 반 절개: z>0(카메라 쪽) 반을 떼어냄. 45도에서 보면 단면과 바깥면이 같이 보임
def sec_pat(base=None, stripe=True):
    """단면(자른 면) 칸은 밝게 + 45도 빗금, 나머지는 base 무늬."""
    def f(Pw):
        on = np.abs(Pw[:, 2]) < 0.35
        t = np.zeros(len(Pw), int) if base is None else base(Pw)
        u = Pw[:, 1] + Pw[:, 0]
        hatch = (((u / 2.2).astype(int)) % 2 == 0) if stripe else np.zeros(len(Pw), bool)
        return np.where(on, np.where(hatch, 0, 1), t)
    return f
def sector(r0, r1, y0, y1, mat, n=20, a0=IA0, a1=IA1, **kw):
    """두께 있는 반 고리(단면 포함 닫힌 물체)."""
    ang = np.linspace(a0, a1, n + 1); V = []
    for a in ang:
        c_, s_ = math.cos(a), -math.sin(a)
        V += [(r0 * c_, y0, r0 * s_), (r1 * c_, y0, r1 * s_), (r1 * c_, y1, r1 * s_), (r0 * c_, y1, r0 * s_)]
    F = []
    for i in range(n):
        b0, b1 = 4 * i, 4 * (i + 1)
        for (p, q) in ((1, 2), (2, 3), (3, 0), (0, 1)):     # 바깥, 위, 안, 아래
            F += [(b0 + p, b1 + p, b1 + q), (b0 + p, b1 + q, b0 + q)]
    e = 4 * n
    F += [(0, 2, 1), (0, 3, 2), (e, e + 1, e + 2), (e, e + 2, e + 3)]
    return Mesh(V, F, mat, **kw)
def port_pat(Pw):
    th = np.arctan2(Pw[:, 2], Pw[:, 0]); y = Pw[:, 1]
    ph = (th * NPORT / (2 * math.pi)) % 1.0
    return np.where((np.abs(y - 26) < 2.2) & (np.abs(ph - 0.5) < 0.16), -4, 0)
def mesh_pat(Pw):
    return np.where((((Pw[:, 1] * 0.8).astype(int) + (np.arctan2(Pw[:, 2], Pw[:, 0]) * 24).astype(int)) % 2) == 0, -1, 0)
def grain_pat(Pw):
    return np.where(((Pw[:, 0] * 0.6).astype(int) + (Pw[:, 1] * 0.6).astype(int) + (Pw[:, 2] * 0.6).astype(int)) % 3 == 0, -1, 0)
_SP = {}
def SP(name, base=None, stripe=True):
    k = (name, stripe)
    if k not in _SP: _SP[k] = sec_pat(base, stripe)
    return _SP[k]
def inflator_static():
    ms = []
    ms.append(sector(27, 30, 0, 34, 'alu', 28, oid=220, pattern=SP('port', port_pat)))         # 바깥 통(구멍 12개)
    ms.append(sector(0.01, 30, 34, 36.5, 'alu', 28, oid=221, pattern=SP('lid')))               # 뚜껑
    ms.append(sector(0.01, 30, -2, 0, 'alu', 28, oid=221, pattern=SP('lid')))                  # 바닥
    ms.append(sector(30, 40, 10, 12.5, 'alu2', 28, oid=222, pattern=SP('fl')))                 # 장착 테
    ms.append(sector(22, 26.5, 2, 32, 'mesh', 24, oid=223, pattern=SP('mesh', mesh_pat, False)))   # 필터
    ms.append(sector(20.5, 21.5, 2, 32, 'alu2', 24, oid=224, pattern=SP('w')))                 # 가스 칸 벽
    ms.append(sector(7.0, 8.5, 2, 28, 'alu2', 16, oid=225, pattern=SP('w')))                   # 점화기 통
    ms.append(sector(0.01, 4.5, 4, 13, 'copper', 12, oid=226, pattern=SP('ig')))               # 점화기
    for xx in (-1.8, 1.8):
        ms.append(cyl(0.7, 9, 6, 'brass', y0=-8, oid=227).xf(T(xx, 0, -xx)))                  # 전기 핀
    ms.append(bx(-5, 5, -14, -8, -5, 5, 'black', oid=228))                                     # 커넥터
    return ms

def gen_fill(front, hot):
    """가스 발생기 칸(반지름 8.5~20.5): 점화 앞(front)까지 뜨거워짐(일반 표현)."""
    ms = []
    r0, r1 = 8.6, 20.4
    rf = r0 + (r1 - r0) * front
    if front < 0.99:
        ms.append(sector(max(r0, rf), r1, 3, 29, 'gen', 20, oid=230, pattern=SP('gen', grain_pat, False)))
    if front > 0.01:
        ms.append(sector(r0, rf, 3, 29, 'glow', 20, oid=231, emit=True))
    return ms

def folded_bag(h, open_):
    """인플레이터 위 접힌 백: h(0~1) 높이로 부풀어 오름. 커버는 open_으로 열림."""
    ms = []
    nf = 6; top = 36.5
    if h < 0.05:
        for j in range(nf):
            r = 36 - j * 3.0
            ms.append(sector(0.01, r, top + j * 2.8, top + j * 2.8 + 2.6, 'bag', 24, oid=240 + (j % 2), pattern=SP('bag', None, False)))
    else:
        hh = 10 + 40 * h; rr = 24 + 20 * h
        ms.append(sphere(1.0, 28, 'bag', oid=242).xf(chain(T(0, top + 12 + 0.55 * hh, 0), Sc(rr, hh, rr))))
    # 핸들 커버(두 쪽): 찢는 선에서 갈라져 열림
    a = open_ * math.radians(110)
    for s in (1, -1):
        hinge = s * 34
        fl = bx(0 if s > 0 else -34, 34 if s > 0 else 0, top + 18, top + 21, -34, 34, 'cover', oid=245, clip=CLIPI, cap='cut')
        ms.append(fl.xf(chain(T(hinge, top + 18, 0), Rz(-s * a), T(-hinge, -(top + 18), 0))))
    return ms

def draw_inside(cx):
    sid = cx.seg['id']; db = 4 * (cx.cyc + cx.ph); a = acc(cx); bi = int(db + 1e-6)
    if sid == 'inside1':
        cur = clamp01(db); ign = clamp01(db - 1); front = clamp01(db - 2); out = clamp01(db - 3)
        h = 0.0; op = 0.0
    else:
        cur = ign = front = out = 1.0
        h = clamp01(db / 2.0) * 0.55 + 0.45 * clamp01(db - 2.0) if db >= 0.8 else 0.0
        op = clamp01((db - 2.0) / 0.6)
    # inside1→inside2는 이어진 한 장면(코어 글라이드 없음): 카메라를 0→2박(약 1.3초) smoothstep으로 물러나게(한 번에 툭 바뀌지 않게)
    sh = SH_INF if sid == 'inside1' else shot_mix(SH_INF, oshot((0.0, 46.0, 0.0), 45, 30.0, 240 / 1.8), cx.u / (2 * cx.beat))
    sh = sdrift(sh, cx.u, 1.2, 0.8, per=4 * cx.beat)
    IS = 0.05                                  # mm 장면을 줄여 렌더(외곽선 깊이 문턱이 단위에 묶여 있어서)
    tg = np.asarray(sh[1]) * IS; dv = np.asarray(sh[0]) - np.asarray(sh[1]); dv = dv / np.linalg.norm(dv) * 400.0
    half = 400.0 * math.tan(math.radians(sh[2]) / 2) * IS
    cam0 = Cam(tg + dv, tg, fov=2 * math.degrees(math.atan(half / 400.0)))
    class _CS:
        def proj(self_, P): return cam0.proj(np.asarray(P, float) * IS)
    cam = _CS()
    ms = list(cached('infl', inflator_static)) + gen_fill(front, front > 0)
    if ign > 0: ms.append(sector(0.01, 4.6, 3.95, 13.05, 'fire', 12, oid=232, emit=True))
    ms += folded_bag(h, op)
    fr = R3([m.xf(Sc(IS)) for m in ms], cam0, light=LIGHTI); img = fr.col
    bg_dots(img, fr.oid, cx.t)
    # 전기 신호: 커넥터 → 핀 → 점화기
    if sid == 'inside1':
        w0 = P2(cam, (0, -30, -30)); w1 = P2(cam, (0, -14, 0)); w2 = P2(cam, (0, 6, 0))
        for (p, q) in ((w0, w1),):
            line2(img, p[0] + 1, p[1] + 1, q[0] + 1, q[1] + 1, INK); line2(img, p[0], p[1], q[0], q[1], hx('feae34'))
        if cur < 1 or bi == 0:
            k = clamp01(db); x = w0[0] + (w2[0] - w0[0]) * k; y = w0[1] + (w2[1] - w0[1]) * k
            star(img, x, y, 3 + 3 * a, hx('fff4b0'))
        if bi >= 1:
            ix, iy = P2(cam, (0, 10, 0)); star(img, ix, iy, 3 + 8 * a * (1 if bi == 1 else 0.5)); burst(img, ix, iy, clamp01(db - 1), n=8, r0=4, r1=14)
        if bi >= 3:
            for j in range(NPORT):
                th = j * 2 * math.pi / NPORT
                if math.sin(th) > 0.1: continue
                p0 = (31 * math.cos(th), 26, 31 * math.sin(th)); p1 = (31 * math.cos(th) * 1.5, 26, 31 * math.sin(th) * 1.5)
                x0, y0 = P2(cam, p0); x1, y1 = P2(cam, p1)
                d = clamp01(db - 3) * 1.0
                puff(img, x0 + (x1 - x0) * d, y0 + (y1 - y0) * d, 2 + 4 * d)
        callout(img, '점화기', 60, 400, *P2(cam, (0, 8, 0)), hx('ffd09a'))
        callout(img, '가스 발생기', 206, 392, *P2(cam, (14.5, 16, 0)), hx('e8c070'))
        callout(img, '필터', 230, 300, *P2(cam, (24.2, 22, 0)), hx('c0cbdc'))
        callout(img, '가스 구멍', 62, 186, *P2(cam, (-28.5, 26, 0)), hx('86c8f0'))
        ptext(img, '지름 60mm(가정)', 135, 330, hx('8b9bb4'), 9, box=False, center=True)
    else:
        for j in range(8):
            th = j * 2 * math.pi / 8 + 0.3
            r_ = 34 + ((cx.t * 60 + j * 17) % 40) * (0.4 + h)
            x0, y0 = P2(cam, (r_ * math.cos(th), 40 + 20 * h, r_ * math.sin(th)))
            chev(img, x0, y0 - 4, 0, -1, hx('2ce8f5'), 4)
        if op > 0:
            tx, ty = P2(cam, (0, 58, 0)); star(img, tx, ty, 3 + 8 * a); burst(img, tx, ty, op, n=10, r0=6, r1=24)
        callout(img, '나일론 백', 212, 188, *P2(cam, (-(24 + 20 * h) * 0.6, 48.5 + 0.55 * (10 + 40 * h), 10)), hx('e8eef6'))
        callout(img, '찢는 선' if op < 0.5 else '열림!', 62, 190, *P2(cam, (0, 56, 0)), hx('fee761'))
        callout(img, '인플레이터', 210, 392, *P2(cam, (28, 14, 0)), hx('c0cbdc'))
        sbx, sby = P2(cam, (0, 52 + 120 * h * 0.0, 0))
        st_ = clamp01(db - 0.6)
        star(img, *P2(cam, (0, 36 + 18 + 120 * h, 0)), 2 + 5 * a, CYA)
    cx.tag_xy = (8, 352)
    return img

# ---------- 시험대(핸들 + 백 + 머리·상체) ----------
RIG_HUB = np.array([0.0, 0.0, 0.0]); RIG_N = np.array([-1.0, 0.0, 0.0]); RIG_P = np.array([0, 1.0, 0])
def rig_static():
    ms = []
    Mx = np.eye(4); Mx[:3, 0] = RIG_P; Mx[:3, 1] = RIG_N; Mx[:3, 2] = (0, 0, 1)
    prof = [(WR + 0.17 * math.cos(a), 0.17 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9)]
    ms.append(lathe(prof, 28, 'joint', close=False, oid=140).xf(Mx))
    for a in (math.pi / 2, -math.pi / 2, math.pi):
        ms.append(box(WR - 0.5, 0.18, 0.4, 'joint', oid=141).xf(chain(Mx, Ry(a), T((WR - 0.5) / 2 + 0.5, -0.15, 0))))
    ms.append(cyl(0.9, 0.5, 18, 'cover', y0=-0.45, oid=142).xf(Mx))
    ms.append(rod((0.4, 0, 0), (4.5, -2.5, 0), 0.25, 'dark', 8, oid=143))
    ms.append(bx(4.0, 5.0, -8.0, -2.0, -0.6, 0.6, 'red', oid=250))
    ms.append(bx(1.0, 8.0, -8.4, -8.0, -3.0, 3.0, 'red', oid=251))
    return ms

def rig_vent_pat(Pw):
    return np.zeros(len(Pw), int)

def rig_meshes(k, vt, xh, vents=True):
    """xh: 머리 앞쪽 끝 x(핸들 기준). 머리가 -x에서 다가와 백을 누름."""
    ms = list(cached('rig', rig_static))
    hh_full = 2 * BAG_H * (1 - 0.38 * vt)
    press = max(0.0, xh + hh_full + 0.1)
    ms += bag_mesh(k, vt, press, clip=None, oid=150, hub=RIG_HUB, nrm=RIG_N)
    if vents:
        for s in (1, -1):
            ms.append(cyl(0.32, 0.08, 12, 'dark', oid=152).xf(chain(T(-0.35, 1.9 * s, 1.2), Rz(math.pi / 2 + 0.6 * s))))
    hc = np.array([xh - 1.05, 0.9, 0.0])
    ms.append(sphere(1.0, 16, 'dummy', oid=164, pattern=head_pat_fn(hc)).xf(chain(T(*hc), Sc(1.05, 1.2, 0.92))))
    ms.append(rod(hc + np.array([-0.3, -1.0, 0]), hc + np.array([-0.6, -2.2, 0]), 0.42, 'joint', 8, oid=163))
    ms.append(box(2.3, 4.2, 3.6, 'dummy', oid=161).xf(chain(T(*(hc + np.array([-0.9, -4.3, 0]))), Rz(-0.25))))
    return ms, hc

SH_RIG = oshot((-1.6, -0.6, 0.0), 315, 14.4775, 240 / 16.0)
def draw_twist(cx):
    sid = cx.seg['id']; db = 4 * (cx.cyc + cx.ph); a = acc(cx); bi = int(db + 1e-6)
    if sid == 'twist1':
        t = 45 + db * MS_BEAT * 1.25
        vt = vent(t); xh = -2 * BAG_H - 0.4 + rel(t) * 1.0
        ms, hc = rig_meshes(1.0, vt, xh)
        cam = camof(sdrift(SH_RIG, cx.u, 0.15, 0.1, per=4 * cx.beat))
        fr = R3(ms, cam, light=LIGHTC); img = fr.col
        bg_dots(img, fr.oid, cx.t)
        for s in (1, -1):
            vx, vy = P2(cam, (-0.35, 1.9 * s, 1.3))
            star(img, vx, vy, 2 + 5 * a, CYA)
            for j in range(5):
                age = ((cx.t * 1.4 + j / 5 + (0.5 if s < 0 else 0)) % 1.0)
                puff(img, vx + age * 34, vy - s * age * 10 - age * 12, 1.5 + age * 6)
        callout(img, '배출 구멍', 200, 176, *P2(cam, (-0.35, 1.9, 1.3)), hx('86c8f0'))
        # 백 속 압력 막대
        p = 1 - 0.85 * vt
        x0, y0 = 22, 214
        img[y0 - 2:y0 + 92, x0 - 2:x0 + 14] = INK; img[y0:y0 + 90, x0:x0 + 12] = hx('0a1024')
        hgt = int(88 * p); img[y0 + 90 - hgt:y0 + 90, x0 + 1:x0 + 11] = hx('2ce8f5') if p > 0.5 else hx('0099db')
        ptext(img, '백 속 압력', x0 + 2, y0 + 96, hx('86c8f0'), 9, box=False)
        cx.tag_xy = (100, 384)
        return img
    # twist2: 왼쪽 구멍 없는 백(튕김) / 오른쪽 진짜 백(푹)
    img = np.empty((480, 270, 3)); img[:] = BG
    bg_dots(img, np.zeros((480, 270), int), cx.t)
    f = clamp01(db / 4.0)
    t = 45 + db * MS_BEAT * 1.25
    for side in (0, 1):
        if side == 0:
            q = math.sin(math.pi * clamp01(db / 1.6))
            xh = -2 * BAG_H - 0.4 + 0.9 * q - (1.6 * clamp01((db - 1.6) / 1.6) if db > 1.6 else 0)
            ms, hc = rig_meshes(1.0, 0.0, xh, vents=False)
        else:
            vt = vent(t); xh = -2 * BAG_H - 0.4 + rel(t) * 1.0
            ms, hc = rig_meshes(1.0, vt, xh, vents=True)
        sh = oshot((-2.0, -0.9, 0.0), 315, 14.4775, 120 / 12.0)
        cam = Cam(sh[0], sh[1], fov=sh[2], W=134, H=240)
        fr = R3(ms, cam, light=LIGHTC); sub = fr.col
        ox = 1 + side * 135
        img[150:390, ox:ox + 134] = sub
        img[150:390, 134:136] = hx('3a4466')
        hx_, hy = P2(cam, hc)
        if side == 0:
            if db > 1.6:
                for j in range(2): chev(img, ox + hx_ - 18 - j * 6, 150 + hy, -1, 0, RED, 5)
            redx(img, ox + 112, 172)
            ptext(img, '구멍 없음', ox + 67, 362, hx('ff6070'), 11, center=True)
        else:
            vx, vy = P2(cam, (-0.35, 1.9, 1.3))
            for j in range(4):
                age = ((cx.t * 1.4 + j / 4) % 1.0); puff(img, ox + vx + age * 20, 150 + vy - age * 14, 1.2 + age * 4)
            check(img, ox + 112, 172)
            ptext(img, '진짜 백', ox + 67, 362, hx('86f0a0'), 11, center=True)
    star(img, 135, 160 + 6 * (bi % 2), 2 + 6 * a)
    cx.tag_xy = (60, 392)
    return img

# ---------- 충격량 그래프 ----------
def impulse_bg(t_u):
    if 'ibg' not in _cache:
        ms, hc = rig_meshes(1.0, 0.3, -2 * BAG_H + 0.3)
        sh = oshot((-1.6, -0.6, 0.0), 45, 14.4775, 240 / 11.0)
        fr = R3(ms, camof(sh), light=LIGHTC); _cache['ibg'] = fr.col * 0.32 + BG * 0.68
    img = _cache['ibg'].copy()
    bg_dots(img, np.zeros((480, 270), int), t_u)
    return img

def draw_impulse(cx):
    sid = cx.seg['id']; db = 4 * (cx.cyc + cx.ph); a = acc(cx); bi = int(db + 1e-6)
    img = impulse_bg(cx.t)
    if sid == 'impulse1' or db < 2:
        # 그래프: x = 시간(0~60ms), y = 힘
        x0, y0, gw, gh = 26, 176, 222, 168
        img[y0 - 3:y0 + gh + 3, x0 - 3:x0 + gw + 3] = INK; img[y0 - 2:y0 + gh + 2, x0 - 2:x0 + gw + 2] = hx('3a4466')
        img[y0:y0 + gh, x0:x0 + gw] = hx('0a1024')
        for gy in range(y0 + 30, y0 + gh, 30): img[gy, x0:x0 + gw:3] = hx('1c2848')
        Tw, Tb = 10.0, 50.0; Fb = 0.18; Fw = Fb * Tb / Tw
        prog = clamp01(db / 2.0) if sid == 'impulse1' else 1.0
        tsc = gw / 60.0; fsc = (gh - 10) / Fw
        for i in range(gw):
            tm = i / tsc
            fw_ = Fw * math.sin(math.pi * tm / Tw) if tm < Tw else 0.0
            fb_ = Fb * math.sin(math.pi * tm / Tb) if tm < Tb else 0.0
            X = x0 + i
            if i <= gw * prog:
                yb = y0 + gh - 2 - int(fb_ * fsc); img[yb:y0 + gh - 2, X] = hx('1e5a3a'); img[yb:yb + 2, X] = GRN
            if i <= gw * clamp01(db / 1.0):
                yw = y0 + gh - 2 - int(fw_ * fsc)
                if fw_ > 0:
                    img[yw:y0 + gh - 2, X] = hx('3a0c18'); img[yw:y0 + gh - 2:3, X] = hx('6a1424')
                    img[yw:yw + 2, X] = RED
        pk = (x0 + int(5 * tsc), y0 + gh - 2 - int(Fw * fsc))
        if db >= 0.3: star(img, pk[0], pk[1], 2 + 6 * a, hx('ff6070')); ptext(img, '핸들에 쿵', pk[0] + 46, pk[1] + 2, hx('ff6070'), 11)
        if db >= 1.0:
            bx_ = x0 + int(25 * tsc); by_ = y0 + gh - 2 - int(Fb * fsc)
            ptext(img, '에어백', bx_ + 10, by_ - 22, GRN, 11); star(img, bx_, by_, 2 + 4 * a, GRN)
        ptext(img, '힘', x0 + 4, y0 + 4, hx('c0cbdc'), 11, box=False)
        ptext(img, '시간 →', x0 + gw - 40, y0 + gh + 8, hx('c0cbdc'), 9, box=False)
        if sid == 'impulse1' and db >= 2:
            ptext(img, '넓이(충격량) 같음', 135, y0 + gh - 40, hx('fee761'), 11, center=True)
        if sid == 'impulse2' and db < 2:
            # 시간 5배 표시
            yy = y0 + gh + 18
            line2(img, x0, yy, x0 + int(10 * tsc), yy, RED); line2(img, x0, yy + 6, x0 + int(50 * tsc), yy + 6, GRN)
            ptext(img, '10ms', x0 + int(10 * tsc) + 16, yy - 6, hx('ff6070'), 9, box=False)
            ptext(img, '50ms (예시)', x0 + int(50 * tsc) - 10, yy + 2, GRN, 9, box=False)
            ptext(img, '× 5', 236, y0 + 20, hx('fee761'), 11)
            ptext(img, '1/5', 236, y0 + gh - 60, hx('fee761'), 11)
    else:
        # 면적: 좁은 핸들 테 vs 넓은 에어백 — 같은 힘을 몇 칸에 나눠 받나
        f = clamp01((db - 2.0) / 1.5)
        for side, (cxp, rad, col, n, txt) in enumerate(((70, 6, RED, 1, '핸들 테: 좁게'), (200, 40 * (0.3 + 0.7 * f) + 2, GRN, 0, '에어백: 넓게'))):
            cy0 = 270
            yy, xx = np.mgrid[0:480, 0:270]
            m = (xx - cxp) ** 2 + ((yy - cy0) * 1.0) ** 2 <= rad * rad
            img[m] = img[m] * 0.3 + np.asarray(col) * 0.7
            circle2(img, cxp, cy0, rad, col, 2)
            if side == 0:
                for j in range(5): chev(img, cxp, cy0 - 30 + j * 4 + int(3 * a), 0, 1, RED, 6)
                ptext(img, '힘이 한곳에', cxp, cy0 + 26, hx('ff6070'), 11, center=True)
            else:
                for gx in range(-2, 3):
                    for gy_ in range(-2, 3):
                        px, py = cxp + gx * 14 * (0.3 + 0.7 * f), cy0 + gy_ * 14 * (0.3 + 0.7 * f)
                        if (px - cxp) ** 2 + (py - cy0) ** 2 <= rad * rad: chev(img, px, py + int(2 * a), 0, 1, hx('a8f0a0'), 3)
                ptext(img, '골고루 나눠', cxp, cy0 + 50, GRN, 11, center=True)
            ptext(img, txt, cxp, 190, col, 11, center=True)
        star(img, 135, 270, 2 + 6 * a)
    cx.tag_xy = (8, 388)
    return img

# ---------- 안전띠 ----------
def retractor_inset(spin, tight, t):
    ms = []
    Mx = Rx(math.pi / 2)
    ms.append(cyl(1.0 + 0.18 * (1 - tight), 1.2, 20, 'web', y0=-0.6, oid=260).xf(chain(Mx, Rz(0))))
    for j in range(6):
        a = spin + j * math.pi / 3
        ms.append(box(0.9, 0.12, 1.3, 'alu2', oid=261).xf(chain(Rz(a), T(0.55, 0, 0))))
    ms.append(cyl(0.3, 1.4, 10, 'steel', y0=-0.7, oid=262).xf(Mx))
    ms.append(bx(-1.6, 1.6, -1.6, -1.3, -0.8, 0.8, 'dark', oid=263))
    ms.append(rod((1.1, 0.0, 0), (1.1, 3.0, 0), 0.12, 'web', 6, oid=264))
    cam = Cam((0.0, 0.8, 12.0), (0.0, 0.3, 0.0), fov=26, W=76, H=76)
    fr = R3(ms, cam, bg=hx('0c1226'))
    return fr.col

def draw_belt(cx):
    sid = cx.seg['id']
    t, db = ms_of(cx, 0.0 if sid == 'belt1' else 30.0)
    if sid == 'belt2': t = 30.0 + db * MS_BEAT * 2.0
    ms, st = car_scene(t, wall=False)
    cam = camof(sdrift(SH_BELT, cx.u, 0.12, 0.08, per=4 * cx.beat))
    fr = R3(ms, cam, light=LIGHTC); img = fr.col
    a = acc(cx); bi = int(db + 1e-6)
    tight = belt_k(t)
    a_, b_ = belt_path(st['r'], tight)
    cp = P2(cam, a_[2])
    if sid == 'belt1':
        if bi >= 2:
            star(img, cp[0], cp[1], 2 + 8 * a); burst(img, cp[0], cp[1], clamp01(db - 2), n=8, r0=5, r1=18)
            for j in range(3): chev(img, cp[0] - 10 - j * 6, cp[1] - 8 - j * 4, -1, -0.7, hx('feae34'), 5)
        spin = -tight * 5.0 + 0.2 * math.sin(cx.t * 3)
        ins = retractor_inset(spin, tight, t)
        from lab3d import magnifier
        rx, ry = P2(cam, np.array([-3.4, 12.3, -3.0]))
        magnifier(img, ins, 214, 294, 34, src_xy=(rx, ry))
        ptext(img, '감김 장치', 214, 334, hx('e8c070'), 11, center=True)
        if bi == 1 or (bi >= 1 and tight < 1):
            for j in range(3): chev(img, 214 + 18 * math.cos(cx.t * 8 + j * 2.1), 294 + 18 * math.sin(cx.t * 8 + j * 2.1), -math.sin(cx.t * 8 + j * 2.1), math.cos(cx.t * 8 + j * 2.1), hx('feae34'), 4)
    else:
        star(img, cp[0], cp[1], 2 + 5 * a, hx('feae34'))
        hx_, hy = P2(cam, st['head'] + np.array([1.2, 0, 0]))
        if bi >= 2: star(img, hx_, hy, 2 + 6 * a, GRN)
        callout(img, '안전띠', 206, 336, cp[0], cp[1], hx('e8c070'))
        callout(img, '에어백', 214, 184, *P2(cam, HUB + NRM * 1.6), hx('e8eef6'))
    ms_timeline(img, t)
    cx.tag_xy = (8, 326)
    return img

def draw_recap(cx):
    u = cx.u; b = cx.beat
    t = (u - 2 * b) * 1000.0
    ms, st = car_scene(t)
    cam = camof(sdrift(SH_RECAP, u, 0.4, 0.2, per=4 * b))
    fr = R3(ms, cam, light=LIGHTC); img = fr.col
    crash_fx(img, cam, t, st)
    if t >= 0:
        hx_, hy = P2(cam, HUB + NRM * 2.0)
        if t < 200: star(img, hx_, hy, 3 + 8 * max(0, 1 - t / 120.0))
        ptext(img, '0.1초 안', 200, 300, hx('fee761'), 11, center=True)
    cx.tag_xy = (8, 380)
    return img

def draw_end(cx):
    return draw_real(cx, u=cx.u, calm=True)

def _glide_in(cx, prev_cx, new_fn, p):
    """같은 장면 이름(끝 숫자만 다름) 안에서 그림이 통째로 바뀌는 곳: 코어처럼 확대·도트 디더로 넘어감."""
    from dp3_core import glide_mix
    prev = np.asarray(new_fn(prev_cx), float)
    new = np.asarray(new_fn(cx), float)
    return glide_mix(prev, new, p)
def _cx_at(cx, seg_id, db):
    import copy
    c2 = copy.copy(cx); c2.seg = next(sg for sg in cx.ep.segs if sg['id'] == seg_id); c2.cyc = 0; c2.ph = db / 4.0
    return c2
def _glide_len(cx): return max(0.8, cx.beat)

def draw3(cx):
    sid = cx.seg['id']
    G = _glide_len(cx)
    # 반전 1→2: 한 장면에서 두 칸 비교로 통째로 바뀜 → 시작 약 0.8초 확대·디더로 넘어감
    if sid == 'twist2' and cx.u < G: return _glide_in(cx, _cx_at(cx, 'twist1', 4 - 1e-3), draw_twist, cx.u / G)
    # 원리 확대 2: 2박째 그래프 → 면적 그림으로 통째로 바뀜 → 같은 방식으로 넘어감
    if sid == 'impulse2' and 2 * cx.beat <= cx.u < 2 * cx.beat + G and 4 * (cx.cyc + cx.ph) >= 2:
        return _glide_in(cx, _cx_at(cx, 'impulse2', 2 - 1e-3), draw_impulse, (cx.u - 2 * cx.beat) / G)
    if sid == 'real': return draw_real(cx)
    if sid == 'sense': return draw_sense(cx)
    if sid == 'inflate': return draw_inflate(cx)
    if sid == 'catch': return draw_catch(cx)
    if sid in ('mems1', 'mems2'): return draw_mems(cx)
    if sid in ('inside1', 'inside2'): return draw_inside(cx)
    if sid in ('twist1', 'twist2'): return draw_twist(cx)
    if sid in ('impulse1', 'impulse2'): return draw_impulse(cx)
    if sid in ('belt1', 'belt2'): return draw_belt(cx)
    if sid == 'recap': return draw_recap(cx)
    return draw_end(cx)
