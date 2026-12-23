"""재봉틀(본봉, 수평 회전 고리) 편 — 2세대 3D 도트. 단위 1 = 1mm.
좌표: y 위, x = 천이 흘러가는 방향(천은 -x로 이송), z = 앞(카메라 쪽). 바늘 축 x=0, z=0. 침판 윗면 y=0.
실제 비율 근거
  바늘 #80: 몸통 지름 0.80mm (Wikipedia 'Sewing machine needle': 미터 번호 = 지름 1/100mm), 자루 2mm, 길이 약 38mm(그림).
  15종 밑실 북(보빈): 지름 20.3~20.6mm, 폭 11.1~11.7mm → 20.5 x 11.2mm로 그림.
  가정용 수평 회전 고리: 북집 바깥 22.8mm, 고리 바깥 26mm(그림 가정), 바늘 오르내림 25mm(그림 가정), 땀 길이 2.5mm(흔한 기본값).
  고리는 바늘 1번 오르내릴 때 2바퀴(회전 고리 구동, firgelliauto 회전 고리 해설).
  천 2겹(각 1mm), 윗실 빨강·밑실 하늘색.
속도: Brother NV180 최고 850땀/분 → 한 땀 0.0706초. 노래 beats/s-sewing 92bpm 15마디, 한 땀 = 4박(1/37 속도)."""
import numpy as np, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import *
from PIL import Image, ImageDraw, ImageFont

ENGINE3 = True
SCENE_Y = 120
NEXT_TEXT = '다음 원리: 제트엔진은 어떻게 비행기를 밀까?'
BPM = 92.0
BEAT = 60 / BPM
SPM = 850.0
REAL_PERIOD = 60 / SPM          # 한 땀 0.0706초
CYCLE_BEATS = 4                 # 느린 화면 slow=1: 한 땀 = 4박
REAL_PER_BAR = round(4 * BEAT / REAL_PERIOD)   # 실제 속도 화면: 한 마디(2.609초)에 37땀 = 851땀/분(850에 가장 가까운 정수, 반복 이음새용)

TC = {'need': (200, 60, 70), 'hook': (40, 120, 200), 'take': (200, 120, 30), 'feed': (60, 150, 90), 'lock': (150, 70, 190)}
def stitch_tags(nbeats, per=4):
    names = [('실채기 당김|TAKE-UP', TC['take']), ('바늘 관통|PIERCE', TC['need']), ('고리가 낚음|HOOK', TC['hook']), ('톱니 이송|FEED', TC['feed'])]
    out = []
    step = per // 4
    for b in range(0, nbeats, step):
        k = (b // step) % 4; out.append((b, b + step, names[k][0], names[k][1]))
    return out

SEGMENTS = [
    dict(id='real', bars=1, label='실제 속도', sub='가정용 재봉틀 · 1분 850땀',
         caps=[(0, '재봉틀은 1초에', '14번 꿰맨다', '14 stitches every second')]),
    dict(id='slow', bars=4, slow=1, sub='바늘 · 회전 고리 · 북 절개도',
         caps=[(0, '바늘이 윗실을', '천 아래로 데려감', 'The needle carries the top thread down'),
               (4, '바늘이 살짝 오르면', '실이 고리로 부푼다', 'Rising, it leaves a loop'),
               (8, '회전 고리 끝이', '그 고리를 낚아챔', 'The rotary hook grabs the loop'),
               (12, '실채기가 당기면', '두 실이 천 속에서 꽉', 'Take-up pulls: the threads lock')],
         tags=stitch_tags(16)),
    dict(id='hook', bars=2, slow=2, sub='침판을 걷어 낸 회전 고리',
         caps=[(0, '고리 끝이', '실 고리를 걸어서', 'The hook point takes the loop'),
               (4, '밑실 북 둘레를', '빙 돌려 감는다', 'and carries it around the bobbin')],
         tags=[(0, 4, '회전 고리|ROTARY HOOK', TC['hook']), (4, 8, '북 + 북집|BOBBIN + CASE', TC['hook'])]),
    dict(id='twist', bars=2, label='반전', slow=2, sub='매듭은 누가 묶을까?',
         caps=[(0, '바늘은 매듭을', '절대 안 묶는다', 'The needle never ties a knot'),
               (4, '고리가 실을', '북째로 한 바퀴!', 'The hook swings it around the whole bobbin')],
         tags=[(0, 4, '매듭 아님|NO KNOT', TC['need']), (4, 8, '북 한 바퀴|AROUND THE BOBBIN', TC['lock'])]),
    dict(id='lock', bars=2, slow=1, sub='천 단면 확대 · 천 2겹',
         caps=[(0, '윗실과 밑실이', '천 한가운데서 엇걸림', 'Top and bobbin threads lock mid-fabric'),
               (4, '그래서 이름이', '본봉(록스티치)', 'Hence the name: lockstitch')],
         tags=[(0, 8, '윗실 + 밑실|TOP + BOBBIN', TC['lock'])]),
    dict(id='feed', bars=2, slow=1, sub='톱니(피드 독) · 땀 길이 2.5mm',
         caps=[(0, '톱니가 올라와', '천을 2.5mm 민다', 'Feed dogs push the cloth 2.5 mm'),
               (4, '노루발이 위에서', '천을 꾹 누른다', 'The presser foot holds it down')],
         tags=[(0, 4, '톱니|FEED DOGS', TC['feed']), (4, 8, '노루발|PRESSER FOOT', TC['feed'])]),
    dict(id='spin', bars=1, slow=1, sub='고리 1바퀴 = 2박',
         caps=[(0, '바늘이 1번 오갈 때', '고리는 2바퀴', 'Hook: 2 turns per stitch')],
         tags=[(0, 4, '1땀 = 고리 2바퀴|2 TURNS PER STITCH', TC['hook'])]),
    dict(id='end', bars=1, slow=4, label='재봉틀', sub='윗실 + 밑실 = 1땀'),
]
_REAL_TICKS = [(k / REAL_PER_BAR, 'tick', 0.42 if k % 2 == 0 else 0.3) for k in range(REAL_PER_BAR)]
SFX = {
    'real': _REAL_TICKS + [(0.0, 'buzz', 0.55), (0.25, 'buzz', 0.4), (0.5, 'buzz', 0.55), (0.75, 'buzz', 0.4)],
    'slow': [(0.0, 'click', 0.8), (0.25, 'clunk', 0.6), (0.6, 'tick', 0.7), (0.75, 'whoosh', 0.45), (0.9, 'hiss', 0.35)],
    'hook': [(0.0, 'click', 0.6), (0.25, 'clunk', 0.5), (0.6, 'tick', 0.8), (0.65, 'whoosh', 0.5), (0.9, 'hiss', 0.4)],
    'twist': [(0.0, 'click', 0.6), (0.25, 'clunk', 0.45), (0.5, 'buzz', 0.35), (0.6, 'hit', 0.5), (0.75, 'whoosh', 0.5)],
    'lock': [(0.0, 'hit', 0.55), (0.25, 'clunk', 0.5), (0.6, 'tick', 0.6), (0.9, 'hiss', 0.4)],
    'feed': [(0.0, 'click', 0.6), (0.25, 'clunk', 0.5), (0.5, 'tick', 0.4), (0.82, 'whoosh', 0.45)],
    'spin': [(0.0, 'whoosh', 0.5), (0.25, 'clunk', 0.45), (0.5, 'whoosh', 0.5), (0.75, 'tick', 0.5)],
    'end': [(0.0, 'tick', 0.35), (0.5, 'tick', 0.25)],
}

# =====================================================================
# 재료
# =====================================================================
M = dict(MATS)
M.update({
    'fabT':  ramp('3e2731', '733e39', 'c28569', 'e4a672', 'ead4aa', 'fff4e0'),     # 위 천(크림 체크)
    'fabB':  ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),     # 아래 천(회청)
    'bed':   ramp('0c2a2c', '124e50', '1e7468', '2e9a84', '5cc4a8', 'b8f0dc'),     # 재봉틀 몸(민트)
    'bedc':  ramp('0c2a2c', '124e50', '1e7468', '265c42', '3e8948', '63c74d'),
    'bth':   ramp('0a2c44', '0e4a6e', '0099db', '2ce8f5', '86f0ff', 'ffffff'),     # 밑실 감긴 것
    'hookm': ramp('16181f', '262a34', '3c4250', '5c6474', '8a93a6', 'e2e8f2'),
    'hglow': ramp('8a5a14', 'c08a24', 'feae34', 'fee761', 'fff4b0', 'ffffff'),
    'casem': ramp('0c0c12', '16161e', '22232c', '30323e', '444756', '8a8fa4'),     # 북집(검은 플라스틱)
    'clr':   ramp('124e89', '2f6db8', '5a8ad0', '86c8f0', 'b8e4ff', 'ffffff'),     # 투명 북 테두리
    'feedm': ramp('0c0c12', '16161e', '262a34', '3a4050', '5a6272', '8a93a6'),
    'foot':  ramp('1e2230', '343a4e', '50586e', '8b9bb4', 'c0cbdc', 'ffffff'),
    'needl': ramp('202434', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff'),
    'ink':   ramp('05060c', '05060c', '0a0c14', '0a0c14', '10121c', '181a24'),
    'redm':  ramp('3e0a10', '7a1420', 'a22633', 'e43b44', 'f6757a', 'ffd0d0'),
})
M['_shiny'] = set(MATS['_shiny']) | {'hookm', 'foot', 'needl', 'casem', 'hglow'}
RED = hx('e43b44'); RED2 = hx('ff5a5a'); CYAN = hx('2ce8f5'); CYAN2 = hx('86f0ff')

# =====================================================================
# 치수(mm)
# =====================================================================
L = 2.5                      # 땀 길이
FAB = 2.0                    # 천 두께(2겹)
TIP_TOP, STROKE = 13.5, 25.0
HX, HZ = 13.0, 0.0           # 고리 중심(바늘 앞쪽 = 작업자 쪽, +x)
HC = np.array([HX, 0.0, HZ])
YL, RL = -5.0, 12.2          # 실 고리가 북집 둘레를 도는 높이·반지름
ALPHA_C = -math.pi / 2       # 고리 끝이 바늘을 지나는 각(-x 방향 = 바늘 쪽)
def ring_pt(a, r=RL, y=YL): return np.array([HX + r * math.sin(a), y, HZ + r * math.cos(a)])
EB = ring_pt(ALPHA_C + 0.5, 11.4, -6.2)   # 밑실이 북집(실 조절 스프링)에서 나오는 곳
PH_PIERCE, PH_CATCH, PH_WRAP, PH_LOCK = 0.25, 0.6, 0.9, 1.12

def sm(k): k = min(1.0, max(0.0, k)); return k * k * (3 - 2 * k)
def tip_y(mt): return TIP_TOP - STROKE / 2 * (1 - math.cos(2 * math.pi * mt))
def feed_F(mt):
    q = mt - 0.82; f = math.floor(q); r = q - f
    return f + sm(r / 0.36) if r < 0.36 else f + 1.0
def feed_dog(mt):
    """톱니 윗면 y와 x 위치."""
    q = (mt - 0.82) % 1.0
    if q < 0.36:
        k = q / 0.36; y = -1.0 + 2.0 * math.sin(math.pi * k) ** 0.7
        x = L / 2 - L * sm(k)
    else:
        k = (q - 0.36) / 0.64; y = -1.0 - 0.8 * math.sin(math.pi * k)
        x = -L / 2 + L * sm(k)
    return x, y
def hook_alpha(mt): return ALPHA_C + 4 * math.pi * (mt - PH_CATCH) - 0.30     # 고리 회전각: 한 땀에 2바퀴, 끝(+0.30)이 0.6에 바늘
def hole_x(j, mt): return L * (j - feed_F(mt))

# =====================================================================
# 부품
# =====================================================================
def ext_xz(poly, y0, y1, mat, **kw):
    m = extrude(poly, y1 - y0, mat, **kw)
    return m.xf(chain(T(0, (y0 + y1) / 2, 0), Rx(math.pi / 2)))

_C = {}
def cached(key, fn):
    if key not in _C: _C[key] = fn()
    return _C[key]

def hook_local(glow=False):
    def mk():
        a0, a1 = 0.55, 2 * math.pi - 0.05
        bas = lathe([(11.7, -18.5), (12.4, -18.5), (12.4, -7.4), (11.7, -7.4), (11.7, -18.5)], 30, 'hookm',
                    a0=a0 - math.pi / 2, a1=a1 - math.pi / 2, close=False, oid=210)
        bot = cyl(12.4, 0.9, 30, 'hookm', y0=-19.1, oid=210)
        hub = cyl(4.0, 4.0, 14, 'hookm', y0=-23.0, oid=211)
        outer = [((12.4 + 0.25 * ((a + 0.35) / 0.65)) * math.sin(a), (12.4 + 0.25 * ((a + 0.35) / 0.65)) * math.cos(a))
                 for a in np.linspace(-0.35, 0.30, 8)]
        inner = [((11.7 + 0.8 * ((a + 0.35) / 0.57)) * math.sin(a), (11.7 + 0.8 * ((a + 0.35) / 0.57)) * math.cos(a))
                 for a in np.linspace(0.22, -0.35, 6)]
        horn = ext_xz(outer + inner, -7.6, -5.6, 'hglow' if glow else 'hookm', oid=212)
        # 고리 몸에 빨간 표시(회전이 보이게)
        mk_ = box(1.4, 1.4, 1.2, 'redm', oid=213).xf(chain(Ry(math.pi), T(0, -10.5, 12.5)))
        return [bas, bot, hub, horn, mk_]
    return cached(('hook', glow), mk)

def case_local():
    def mk():
        cup = lathe([(0, -17.8), (11.4, -17.8), (11.4, -6.0), (10.7, -6.0), (10.7, -17.1), (0, -17.1)], 30, 'casem', close=False, oid=220)
        spr = box(3.2, 1.6, 0.9, 'steel', oid=221).xf(chain(Ry(0.5), T(0, -7.4, 11.75)))
        stop = box(2.0, 2.4, 2.4, 'casem', oid=222).xf(chain(Ry(math.pi), T(0, -7.0, 12.2)))
        return [cup, spr, stop]
    return cached('case', mk)

def bobbin_local():
    def mk():
        pat = lambda Pw: np.where((np.abs(Pw[:, 1]) * 1.7) % 1.0 < 0.35, -1, 0)
        thr = cyl(7.8, 9.8, 26, 'bth', y0=-16.5, oid=231, pattern=pat)
        f1 = cyl(10.25, 0.7, 30, 'clr', y0=-17.2, oid=230)
        f2 = tube(10.25, 8.3, 0.7, 30, 'clr', y0=-6.7, oid=232)
        hub = cyl(3.0, 11.2, 12, 'alu', y0=-17.2, oid=233)
        return [thr, f1, f2, hub]
    return cached('bob', mk)

def needle_local():
    def mk():
        nd = lathe([(0.0, 0.0), (0.4, 1.4), (0.4, 21.0), (0.55, 23.0), (1.0, 25.5), (1.0, 38.0)], 12, 'needl', close=True, oid=240)
        nd.bold = True
        eye = box(0.34, 1.3, 0.95, 'ink', oid=240, outline=False).xf(T(0, 2.7, 0))
        bar = cyl(3.5, 60.0, 16, 'steel', y0=29.0, oid=241)
        clamp = box(3.0, 6.0, 4.0, 'steel', oid=242).xf(T(3.6, 32.0, 0))
        screw = cyl(1.6, 1.6, 10, 'brass', oid=243).xf(chain(T(5.9, 32.0, 0), Rz(math.pi / 2)))
        guide = box(1.2, 1.2, 2.4, 'brass', oid=244).xf(T(0, 30.0, 4.4))
        return [nd, eye, bar, clamp, screw, guide]
    return cached('needle', mk)

def foot_parts(clip):
    def mk():
        sole = [(-9.0, 2.05), (9.0, 2.05), (11.6, 3.0), (12.6, 4.8), (11.2, 5.1), (9.2, 3.7), (-9.0, 3.7)]
        out = []
        for zc in (2.75, -2.75):
            out.append(extrude(sole, 3.5, 'foot', oid=250).xf(T(0, 0, zc)))
        out.append(box(5.0, 1.65, 9.0, 'foot', oid=250).xf(T(-6.5, 2.875, 0)))
        out.append(box(6.0, 5.0, 7.0, 'foot', oid=251).xf(T(-6.0, 6.2, 0)))
        out.append(cyl(3.0, 60.0, 14, 'steel', y0=8.7, oid=252).xf(T(-7.5, 0, -1.0)))
        out.append(cyl(1.4, 2.4, 10, 'brass', oid=253).xf(chain(T(-6.0, 6.6, 3.8), Rx(math.pi / 2))))
        return out
    ms = cached('foot', mk)
    if clip is None: return ms
    return [m.copy(clip=clip, cap='foot') for m in ms]

def feed_parts(mt, clip):
    fx, fy = feed_dog(mt)
    def mk():
        P = [(6.0, -4.0), (6.0, -0.6)]
        x = 6.0
        while x > -6.0 + 1e-6:
            P += [(x - 0.25, 0.0), (x - 1.2, -0.6)]
            x -= 1.2
        P += [(-6.0, -4.0)]
        out = []
        for zc in (3.2, -3.2):
            out.append(extrude(P[::-1], 1.8, 'feedm', oid=260 + (zc < 0)).xf(T(0, 0, zc)))
        out.append(box(12.0, 1.6, 8.2, 'feedm', oid=262).xf(T(0, -4.6, 0)))
        return out
    ms = [m.xf(T(fx, fy, 0)) for m in cached('feed', mk)]
    if clip is not None: ms = [m.copy(clip=clip, cap='feedm') for m in ms]
    return ms

def _cuts(clipz, step, z1=None, x0=None):
    """step 절개: 앞(z>clipz)과 고리 위(x>2)를 걷어 냄. 돌려줌: clip 목록들(각 목록 = 한 조각)."""
    base = [((0, 0, 1), clipz)] if clipz is not None else []
    if not step: return [base or None]
    return [base + [((1, 0, 0), 2.0)], [((0, 0, 1), -15.0), ((-1, 0, 0), -2.0)]]

def plate_parts(clipz, step):
    """침판(톱니 구멍·바늘 구멍). clipz: 앞을 잘라낼 z, step: 고리 위(x>2)를 걷어 냄(뒤 띠만 남김)."""
    rects = [(-30, 30, -34, -4.3), (-30, 30, 4.3, 12), (-30, -7, -4.3, -2.1), (8, 30, -4.3, -2.1), (-30, -7, 2.1, 4.3), (8, 30, 2.1, 4.3),
             (-30, -0.9, -2.1, 2.1), (0.9, 30, -2.1, 2.1), (-0.9, 0.9, -2.1, -1.0), (-0.9, 0.9, 1.0, 2.1)]
    out = []
    for cl in _cuts(clipz, step):
        for (x0, x1, z0, z1) in rects:
            out.append(box(x1 - x0, 2.0, z1 - z0, 'alu2', oid=270, clip=cl or None, cap='alu' if cl else None).xf(T((x0 + x1) / 2, -1.0, (z0 + z1) / 2)))
    return out

def fabric_parts(mt, clipz, step, xr=(-40, 40), zr=(-30, 14)):
    Xf = -L * feed_F(mt)
    def pt(Pw, Xf=Xf):
        u = (Pw[:, 0] - Xf) % 4.0; v = (Pw[:, 2] + 40) % 4.0
        return np.where((u < 0.5) | (v < 0.5), -1, np.where((u > 2.0) & (u < 2.5), 1, 0))
    def pb(Pw, Xf=Xf):
        u = (Pw[:, 0] - Xf) % 1.5
        return np.where(u < 0.3, -1, 0)
    out = []
    w = xr[1] - xr[0]; xc = (xr[0] + xr[1]) / 2
    for cl in _cuts(clipz, step):
        # 겹치는 면이 단면색을 가리지 않게 층 사이를 아주 조금 띄움
        out.append(box(w, 0.96, zr[1] - zr[0], 'fabT', oid=280, pattern=pt, clip=cl or None, cap='fabT' if cl else None).xf(T(xc, 1.52, (zr[0] + zr[1]) / 2)))
        out.append(box(w, 0.94, zr[1] - zr[0], 'fabB', oid=281, pattern=pb, clip=cl or None, cap='fabB' if cl else None).xf(T(xc, 0.5, (zr[0] + zr[1]) / 2)))
    return out

def backdrop():
    """뒤 벽(작업실): 판 줄눈 + 창문 2개(밤 도시 불빛)."""
    def mk():
        wp = lambda Pw: np.where((np.abs(((Pw[:, 0] / 22.0) + 0.5) % 1 - 0.5) < 0.03) | (np.abs(Pw[:, 1] - 20.0) < 0.6), -2, 0)
        out = [box(220, 140, 2, 'wall', pattern=wp, outline=False, oid=901).xf(T(5, 30, -50))]
        for i, x in enumerate((-40.0, 40.0)):
            out.append(box(34, 40, 1, 'win', emit=True, pattern=lambda Pw: city(Pw / 12.0), oid=910 + i, outline=False).xf(T(x, 50, -48.6)))
            out.append(box(38, 3, 3, 'trim', oid=930 + i).xf(T(x, 29, -48)))
        out.append(box(220, 3, 4, 'trim', oid=950).xf(T(5, -33, -48)))
        return out
    return cached('backdrop', mk)

def bed_parts(clipz):
    cl = [((0, 0, 1), clipz)] if clipz is not None else None
    cap = 'bedc' if cl else None
    return [box(52, 32, 60, 'bed', oid=290, clip=cl, cap=cap).xf(T(-34, -18, -10)),
            box(68, 5, 60, 'bed', oid=293, clip=cl, cap=cap).xf(T(26, -31.5, -10)),
            box(68, 30, 10, 'bed', oid=292).xf(T(26, -17, -35))]


def hook_parts(mt, clip_case=True, glow=False, real=False):
    a = hook_alpha(mt)
    Mh = chain(T(HX, 0, HZ), Ry(a))
    out = []
    cc = [((0, 0, 1), HZ + 0.5)] if clip_case else None
    for m in hook_local(glow):
        mm = m.xf(Mh)
        if clip_case and m.oid in (210,): mm.clip = cc; mm.cap = 'hookm'
        out.append(mm)
    for m in case_local():
        mm = m.xf(chain(T(HX, 0, HZ), Ry(ALPHA_C)))
        if clip_case and m.oid == 220: mm.clip = cc; mm.cap = 'casem'
        out.append(mm)
    rot = -0.25 * mt   # 북은 실이 풀리며 천천히 돎
    for m in bobbin_local(): out.append(m.xf(chain(T(HX, 0, HZ), Ry(rot))))
    return out

def needle_parts(mt):
    y = tip_y(mt)
    return [m.xf(T(0, y, 0)) for m in needle_local()]

# =====================================================================
# 카메라
# =====================================================================
def oshot(target, yaw, elev, half):
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    fov = 2 * math.degrees(math.atan(half / 300.0))
    return (tuple(np.asarray(target, float) + d * 300.0), tuple(target), fov)
def camat(target, yaw, elev, half, dy=38):
    e, t, f = oshot(target, yaw, elev, half)
    c_ = Cam(e, t, fov=f); c_.off = c_.off + np.array([0.0, float(dy)]); return c_
def P2(cam, p):
    s, _ = cam.proj(np.asarray(p, float)); return float(s[0]), float(s[1])

def rend(ms, cam):
    fr = render([m for m in ms if m is not None], cam, M, bg=BG)
    bevel(fr)
    return fr

def bevel(fr):
    ob = fr.oid; col = fr.col
    sel = (ob >= 200) & (ob < 260)
    up = np.roll(ob, 1, 0); lf = np.roll(ob, 1, 1); dn = np.roll(ob, -1, 0)
    hi = sel & ((up != ob) | (lf != ob)) & (col.sum(-1) > 90)
    lo = sel & (dn != ob) & ~hi & (col.sum(-1) > 90)
    col[hi] = np.minimum(255, col[hi] * 1.2 + 24)
    col[lo] = col[lo] * 0.65

def bg_dots(fr, tq):
    H, W = fr.col.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    o = int(tq * 6)
    m = (fr.oid == 0) & (((xx + o) % 14) == 0) & (((yy + o // 2) % 14) == 0)
    fr.col[m] = hx('1c2442')

# =====================================================================
# 실(윗실 빨강·밑실 하늘)
# =====================================================================
def thread(fr, pts, col, w=2, depth=True, tol=0.8, ink=True):
    pts = [np.asarray(p, float) for p in pts]
    if len(pts) < 2: return
    S, Z = fr.cam.proj(np.array(pts))
    XS, YS, ZS = [], [], []
    for i in range(len(pts) - 1):
        n = int(max(abs(S[i + 1, 0] - S[i, 0]), abs(S[i + 1, 1] - S[i, 1])) * 1.5) + 2
        k = np.linspace(0, 1, n)
        XS.append(S[i, 0] + (S[i + 1, 0] - S[i, 0]) * k); YS.append(S[i, 1] + (S[i + 1, 1] - S[i, 1]) * k); ZS.append(Z[i] + (Z[i + 1] - Z[i]) * k)
    xs = np.round(np.concatenate(XS)).astype(int); ys = np.round(np.concatenate(YS)).astype(int); zs = np.concatenate(ZS)
    H, W = fr.col.shape[:2]
    ok = (xs >= 1) & (xs < W - 3) & (ys >= 1) & (ys < H - 3)
    xs, ys, zs = xs[ok], ys[ok], zs[ok]
    if depth:
        vis = zs <= fr.z[ys, xs] + tol
        xs, ys = xs[vis], ys[vis]
    col = np.asarray(col, float)
    if ink:
        for oy in range(-1, w + 1):
            for ox in range(-1, w + 1):
                fr.col[np.clip(ys + oy, 0, H - 1), np.clip(xs + ox, 0, W - 1)] = INK
    for oy in range(w):
        for ox in range(w):
            fr.col[ys + oy, xs + ox] = col
    # 밝은 한 칸(실 윤기)
    fr.col[ys, xs] = np.minimum(255, col * 1.25 + 30)

def circle_pts(cen, r, a0, a1, n=None, ytilt=0.0):
    n = n or max(4, int(abs(a1 - a0) / 0.12) + 2)
    a = np.linspace(a0, a1, n)
    return [np.array([cen[0] + r * math.sin(t), cen[1] + ytilt * math.sin(0.5 * (t - a0)), cen[2] + r * math.cos(t)]) for t in a]

def stitch_lines(mt, jmax, xmin=-60):
    """완성된 땀: 윗실은 천 위, 밑실은 천 아래, 구멍마다 천 한가운데(y=1)에서 엇걸림."""
    xs = []; j = jmax
    while True:
        x = hole_x(j, mt)
        if x < xmin: break
        xs.append(x); j -= 1
    xs = sorted(xs)
    U, D = [], []
    for x in xs:
        U += [(x - 0.35, FAB + 0.06, 0.0), (x, 1.0, 0.0), (x + 0.35, FAB + 0.06, 0.0)]
        D += [(x - 0.35, -0.06, 0.0), (x, 1.0, 0.0), (x + 0.35, -0.06, 0.0)]
    return U, D, xs

def loop_state(mt):
    ja = math.floor(mt - 0.12); s = mt - ja
    if PH_CATCH <= s < PH_WRAP: return ('wrap', 2 * math.pi * sm((s - PH_CATCH) / (PH_WRAP - PH_CATCH)))
    if s >= PH_WRAP: return ('lock', sm((s - PH_WRAP) / (PH_LOCK - PH_WRAP)))
    return None

def threads(fr, mt, top_y=None, w=2, tol=0.8):
    """mt 시점의 윗실·밑실 전체를 그림. 돌려줌: 정보 dict(고리 상태 등)."""
    ja = math.floor(mt - 0.12)            # 지금 만드는 땀
    s = mt - ja                           # 0.12 ~ 1.12
    xh = hole_x(ja, mt); xp = hole_x(ja - 1, mt)
    yt = tip_y(mt); ye = yt + 2.7
    top = (0.0, 50.0 if top_y is None else top_y, 0.6)
    guide = (0.0, yt + 30.0, 4.6)
    eye_b = (0.45, ye, 0.0)
    lp = loop_state(mt)
    info = dict(ja=ja, s=s, xh=xh, xp=xp, loop=lp)
    U, D, xs = stitch_lines(mt, ja - 1)
    top_prev = (xp + 0.35, FAB + 0.06, 0.0)
    # ---- 밑실 ----
    if lp is None or lp[0] == 'wrap':
        bob = [tuple(EB), (0.7, -2.2, 0.0), (0.7, -0.06, 0.0), (xp + 0.35, -0.06, 0.0)]
        ring = None
    else:
        k = lp[1]
        c0 = np.array([HX, YL, HZ]); q = np.array(EB) * 0.45 + np.array([0.7, -2.2, 0.0]) * 0.55; c1 = np.array([xh + 0.2, 1.0, 0.0])
        cen = c0 + (q - c0) * sm(k / 0.55) if k < 0.55 else q + (c1 - q) * sm((k - 0.55) / 0.45)
        rr = RL * (1 - k) ** 1.3 + 0.2
        ring = (cen, rr, k)
        if k < 0.97:
            pk = np.array([0.7, -2.2, 0.0]) * (1 - k) + np.array([xh + 0.2, 1.0, 0.0]) * k
            bob = [tuple(EB), tuple(pk), (xp + 0.35, -0.06, 0.0)]
        else:
            bob = [tuple(EB), (xh + 0.4, -2.2, 0.0), (xh + 0.4, -0.06, 0.0), (xh, 1.0, 0.0), (xh - 0.35, -0.06, 0.0), (xp + 0.35, -0.06, 0.0)]
    thread(fr, D + bob[::-1], CYAN, w, tol=tol)
    # ---- 윗실 ----
    sup = [top, guide, (0.0, yt + 26.0, 0.9), (0.0, yt + 20.0, 0.2), (0.0, ye, 0.2)]
    thread(fr, sup, RED, w, tol=0.02)            # 바늘 앞 홈 속 실: 바늘에 가려 안 보이고 바늘귀로 들어감
    supply = [(0.0, ye, 0.2)]
    if s < PH_PIERCE:
        path = supply + [eye_b, top_prev]
    elif lp is None:
        path = supply + [eye_b, (0.45, min(ye + 0.3, FAB), 0.0), (0.45, FAB + 0.06, 0.0), top_prev]
    elif lp[0] == 'wrap':
        wv = lp[1]
        arc = circle_pts((HX, YL, HZ), RL, ALPHA_C, ALPHA_C + max(0.12, wv), ytilt=-1.2)
        down = (0.3, min(ye, -1.0), 0.0)
        # 돌아오는 가닥은 북집 윗면 위로 넘어감(굽은 선)
        back = [tuple(p) for p in circle_pts((HX, -5.7, HZ), 10.9, ALPHA_C + max(0.12, wv), ALPHA_C)] + [(0.4, -0.2, 0.0)]
        path = supply + [eye_b, down] + [tuple(p) for p in arc] + back + [(0.45, FAB + 0.06, 0.0), top_prev]
    else:
        cen, rr, k = ring
        hole_top = (xh + 0.35, FAB + 0.06, 0.0)
        if k < 0.97:
            arc = circle_pts(cen, rr, ALPHA_C, ALPHA_C + 2 * math.pi, n=30, ytilt=-1.2 * (1 - k))
            path = supply + [eye_b, (xh + 0.3, FAB, 0.0), (xh + 0.3, -0.1, 0.0)] + [tuple(p) for p in arc] + [(xh + 0.4, -0.1, 0.0), hole_top, top_prev]
        else:
            path = supply + [eye_b, hole_top, (xh, 1.0, 0.0), (xh - 0.35, FAB + 0.06, 0.0), top_prev]
    thread(fr, U + path[::-1], RED, w, tol=tol)
    return info


# =====================================================================
# 2D 도구
# =====================================================================
_FT = {}; _GM = {}
def _glyphs(s, size, bold=True):
    key = (s, size, bold)
    if key in _GM: return _GM[key]
    f = _FT.get(size)
    if f is None: f = _FT[size] = ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', size, index=0)
    im = Image.new('L', (len(s) * size + 8, size + 8), 0); d = ImageDraw.Draw(im); d.text((1, 0), s, font=f, fill=255)
    a = np.asarray(im) > 110
    if bold: a = a | np.roll(a, 1, 1)
    ys, xs = np.nonzero(a)
    if len(xs): ys = ys - ys.min(); xs = xs - xs.min()
    _GM[key] = (ys, xs); return ys, xs

def ptext(img, s, x, y, col, size=12, box=True, center=False, border=None):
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
    px, py = int(px), int(py)
    img[max(0, py - 2):py + 3, max(0, px - 2):px + 3] = INK
    img[max(0, py - 1):py + 2, max(0, px - 1):px + 2] = col
    ptext(img, s, tx, ty - 7, col, size, box=True, center=True)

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

def burst(img, x, y, k, col=None, n=8, r0=3, r1=11):
    col = hx('fee761') if col is None else col
    r = r0 + (r1 - r0) * k
    for a in np.linspace(0, 2 * math.pi, n, endpoint=False):
        line2(img, x + 0.45 * r * math.cos(a), y + 0.45 * r * math.sin(a), x + r * math.cos(a), y + r * math.sin(a), col)

def redx(img, x, y, s=5):
    for o in (-1, 0, 1):
        line2(img, x - s, y - s + o, x + s, y + s + o, INK); line2(img, x - s, y + s + o, x + s, y - s + o, INK)
    for o in (0, 1):
        line2(img, x - s + o, y - s, x + s + o, y + s, hx('ff0044')); line2(img, x - s + o, y + s, x + s + o, y - s, hx('ff0044'))

def dim_h(img, x0, x1, y, col, label):
    x0, x1, y = int(round(x0)), int(round(x1)), int(round(y))
    for o, c_ in ((1, INK), (0, col)):
        line2(img, x0, y + o, x1, y + o, c_)
        line2(img, x0, y - 4 + o, x0, y + 4 + o, c_); line2(img, x1, y - 4 + o, x1, y + 4 + o, c_)
    ptext(img, label, (x0 + x1) / 2, y + 9, col, 12, box=True, center=True)

def up_arrow(img, x, y0, y1, col, label=None):
    for o in (1, 0):
        c_ = INK if o else col
        for d in (-1, 0, 1):
            line2(img, x + d + o, y0 + o, x + d + o, y1 + o, c_)
        for k in range(6):
            line2(img, x - k + o, y1 + k + o, x + k + o, y1 + k + o, c_)
    if label: ptext(img, label, x, y0 + 6, col, 11, box=True, center=True)

def accent(cx): return math.exp(-cx.beat_since / 0.09)
def qtime(cx): return cx.beat_idx + min(1.0, cx.beat_since / 0.12)
def seg_mt(cx): return cx.cyc + cx.ph
def beat_in_seg(cx): return int(round((cx.u - cx.beat_since) / cx.beat))

def spot(img, cam, mt, bi4, a, scale=1.0):
    """박마다 한 땀의 핵심 장소에 별: 0 실채기(앞 땀 엇걸림), 1 관통, 2 고리 끝, 3 톱니."""
    if a < 0.08: return None
    ja = math.floor(mt - 0.12)
    if bi4 == 0: p = (hole_x(ja - 1, mt), 1.0, 0.0)
    elif bi4 == 1: p = (0.0, FAB, 0.0)
    elif bi4 == 2: p = (0.0, tip_y(mt) + 2.7, 0.0)
    else: p = (feed_dog(mt)[0] - 4.0, feed_dog(mt)[1], -3.2)
    x, y = P2(cam, p)
    star(img, x, y, (2 + 6 * a) * scale); burst(img, x, y, 1 - a, n=8, r0=6 * scale, r1=18 * scale)
    return x, y

def hook_tip(mt): 
    al = hook_alpha(mt) + 0.30
    return ring_pt(al, 12.6, -6.6)

def full_scene(mt, clipz=0.0, step=True, glow=False, feed_clip=None, foot=True, clip_case=False, fab_xr=(-40, 40)):
    ms = list(backdrop())
    ms += bed_parts(clipz)
    ms += plate_parts(clipz, step)
    ms += fabric_parts(mt, clipz, step, xr=fab_xr)
    if foot: ms += foot_parts(((0, 0, 1), clipz) if clipz is not None else None)
    fc = feed_clip if feed_clip is not None else ([((0, 0, 1), clipz)] if clipz is not None else [])
    if step and feed_clip is None: fc = fc + [((1, 0, 0), 2.0)]
    ms += feed_parts(mt, fc or None)
    ms += hook_parts(mt, clip_case=clip_case, glow=glow)
    ms += needle_parts(mt)
    return ms

def hook_glow(mt):
    s = (mt - 0.12) % 1.0 + 0.12
    return PH_CATCH - 0.08 <= s <= PH_CATCH + 0.15

# ---------- 1. 실제 속도(첫 화면) ----------
SH_REAL = ((7.0, -3.0, 0.0), 45, 30, 36.0)
def draw_real(cx):
    u = cx.u
    mt = u / (4 * BEAT) * REAL_PER_BAR
    cam = camat(*SH_REAL)
    fr = rend(full_scene(mt), cam)
    bg_dots(fr, qtime(cx))
    threads(fr, mt)
    img = fr.col
    a = accent(cx)
    # 바늘 잔상(실제 속도는 눈으로 못 따라감): 위·아래 끝 사이 점선 두 줄
    x0, y0 = P2(cam, (0, TIP_TOP, 0.0)); x1, y1 = P2(cam, (0, TIP_TOP - STROKE, 0.0))
    for k in range(0, int(abs(y1 - y0)), 3):
        yy = int(y0 + k * np.sign(y1 - y0))
        for d in (-4, 4): img[yy, int(x0) + d] = hx('c0cbdc')
    # 고리 회전 잔상(호 3개)
    for kk in range(3):
        aa = hook_alpha(mt) + 0.3 - kk * 0.6
        pts = circle_pts((HX, -7.0, HZ), 14.0, aa - 0.45, aa, n=6)
        for i in range(len(pts) - 1):
            p0 = P2(cam, pts[i]); p1 = P2(cam, pts[i + 1]); line2(img, *p0, *p1, hx('c0cbdc'))
    bi = beat_in_seg(cx) % 4
    hx_, hy_ = P2(cam, (0.0, FAB, 0.0))
    star(img, hx_, hy_, 2 + 6 * a); burst(img, hx_, hy_, 1 - a, n=10, r0=6, r1=20)
    if bi % 2 == 1 and a > 0.1:
        bx, by = P2(cam, ring_pt(ALPHA_C + math.pi, 14.0, -7.0)); star(img, bx, by, 2 + 4 * a, CYAN)
    ptext(img, '1초 = 14땀', 206, 384, hx('fee761'), 13, box=True, center=True)
    nx, ny = P2(cam, (0.0, 22.0, 0.0)); callout(img, '바늘', 212, 180, nx + 3, ny, hx('ff5a5a'))
    lx, ly = P2(cam, (-7.5, 16.0, -1.0)); callout(img, '노루발', 48, 180, lx - 2, ly, hx('c0cbdc'))
    kx, ky = P2(cam, ring_pt(ALPHA_C + math.pi * 0.85, 12.4, -15.0)); callout(img, '회전 고리', 64, 384, kx, ky, hx('86c8f0'))
    cx.tag_xy = None
    return img

# ---------- 2. 느린 절개도 ----------
SH_SLOW = ((7.0, -4.0, 0.0), 0, 30, 32.0)
def draw_slow(cx):
    mt = seg_mt(cx); a = accent(cx)
    cam = camat(*SH_SLOW, dy=14)
    fr = rend(full_scene(mt, glow=hook_glow(mt)), cam)
    bg_dots(fr, qtime(cx))
    info = threads(fr, mt)
    img = fr.col
    bi = beat_in_seg(cx); b4 = bi % 4
    spot(img, cam, mt, b4, a)
    bar = bi // 4
    if bar == 0:
        x, y = P2(cam, (0, tip_y(mt) + 2.7, 0.5)); callout(img, '바늘귀(실)', 58, 188, x - 3, y, hx('ff5a5a'))
        bx, by = P2(cam, (HX + 5.0, -12.0, 3.0)); callout(img, '밑실 북', 208, 388, bx, by, CYAN2)
    elif bar == 1:
        x, y = P2(cam, (0.3, -6.0, 0.0)); callout(img, '실 고리', 58, 388, x - 2, y, hx('ff5a5a'))
        tx_, ty_ = P2(cam, hook_tip(mt)); callout(img, '고리 끝', 208, 388, tx_, ty_, hx('fee761'))
        if hook_glow(mt):   # 잡는 순간: 노란 확대 고리 표시
            ex, ey = P2(cam, (0.0, -6.4, 0.0))
            circle2(img, ex, ey, 17, INK, 4); circle2(img, ex, ey, 16, hx('fee761'), 2)
    elif bar == 2:
        if info['loop'] and info['loop'][0] == 'wrap':
            q = ring_pt(ALPHA_C + info['loop'][1]); qx, qy = P2(cam, q); star(img, qx, qy, 2 + 3 * a, RED2)
        bx, by = P2(cam, (HX + 5.0, -12.0, 3.0)); callout(img, '북을 빙 돌기', 206, 388, bx, by, CYAN2)
    else:
        if info['loop'] and info['loop'][0] == 'lock' and info['loop'][1] < 0.97:
            up_arrow(img, 30, 300, 200, hx('feae34'), '실채기')
        lx, ly = P2(cam, (hole_x(info['ja'] - 1, mt), FAB, 0.0)); callout(img, '엇걸림', 206, 188, lx, ly, hx('fee761'))
    cx.tag_xy = (150, 160) if bar in (0, 3) else (6, 160)
    return img

# ---------- 3. 회전 고리 근접(침판 걷어냄) ----------
def hook_close(mt, cam, glow, tq):
    ms = hook_parts(mt, clip_case=False, glow=glow) + needle_parts(mt)
    ms += fabric_parts(mt, None, False, xr=(-10, 1.5), zr=(-4, 4))   # 천은 바늘 둘레 작은 조각만, 침판 없음
    fr = rend(ms, cam); bg_dots(fr, tq)
    for (p0, p1) in [((-10, -2, -15), (28, -2, -15)), ((28, -2, -15), (28, -2, 15)), ((28, -2, 15), (-10, -2, 15)), ((-10, -2, 15), (-10, -2, -15))]:
        a0 = P2(cam, p0); a1 = P2(cam, p1); line2(fr.col, *a0, *a1, hx('5a6988'), dash=3)
    return fr

SH_HOOK = ((10.0, -6.0, 0.0), -45, 30, 26.0)
def draw_hook(cx):
    mt = seg_mt(cx) + 0.5; a = accent(cx)
    cam = camat(*SH_HOOK)
    fr = hook_close(mt, cam, hook_glow(mt), qtime(cx))
    info = threads(fr, mt, top_y=24.0, w=3)
    img = fr.col
    tx_, ty_ = P2(cam, hook_tip(mt))
    star(img, tx_, ty_, 2 + 6 * a); burst(img, tx_, ty_, 1 - a, n=8, r0=6, r1=18)
    if info['loop'] and info['loop'][0] == 'wrap':
        qx, qy = P2(cam, ring_pt(ALPHA_C + info['loop'][1])); star(img, qx, qy, 3, RED2)
    bx, by = P2(cam, (HX, -15.0, 4.0)); callout(img, '북 지름 20.5mm', 196, 388, bx, by, CYAN2)
    nx, ny = P2(cam, (0.0, 9.0, 0.0)); callout(img, '바늘 0.8mm', 64, 182, nx - 2, ny, hx('ff5a5a'))
    cx.tag_xy = (150, 160)
    return img

# ---------- 4. 반전: 매듭이 아니라 북째로 한 바퀴 ----------
SH_TWIST = ((10.0, -6.0, 0.0), 45, 30, 25.0)
def draw_twist(cx):
    mt = seg_mt(cx) + 0.5; a = accent(cx)
    cam = camat(*SH_TWIST)
    fr = hook_close(mt, cam, True, qtime(cx))
    info = threads(fr, mt, top_y=24.0, w=3)
    img = fr.col
    bi = beat_in_seg(cx)
    lp = info['loop']
    wv = lp[1] if lp and lp[0] == 'wrap' else (2 * math.pi if lp else 0.0)
    deg = (int(math.degrees(wv) / 45.0 + 1e-6) * 45) if lp and lp[0] == 'wrap' else (360 if lp else 0)
    for k in range(24):
        t = ALPHA_C + 2 * math.pi * k / 24
        p = P2(cam, ring_pt(t, 15.5, YL))
        col = hx('fee761') if (2 * math.pi * k / 24) <= wv + 1e-6 and lp else hx('3a4466')
        img[int(p[1]) - 1:int(p[1]) + 2, int(p[0]) - 1:int(p[0]) + 2] = col
    nx, ny = P2(cam, (0.0, 0.0, 0.0))
    if bi < 4:
        redx(img, nx - 14, ny - 10, 5 + int(3 * a))
        ptext(img, '매듭 X', nx - 14, ny - 34, hx('ff5a5a'), 12, box=True, center=True)
    ptext(img, f'북 둘레 {deg}°', 196, 386, hx('fee761'), 14, box=True, center=True)
    if wv > 0:
        qx, qy = P2(cam, ring_pt(ALPHA_C + wv)) if lp[0] == 'wrap' else P2(cam, (info['xh'], 1.0, 0.0))
        star(img, qx, qy, 2 + 7 * a, RED2); burst(img, qx, qy, 1 - a, n=10, r0=6, r1=20, col=RED2)
    else:
        tx_, ty_ = P2(cam, hook_tip(mt)); star(img, tx_, ty_, 2 + 6 * a)
    bx, by = P2(cam, (HX, -16.0, -4.0)); callout(img, '밑실은 북 안에', 64, 388, bx, by, CYAN2)
    cx.tag_xy = (150, 160)
    return img

# ---------- 5. 천 단면 확대 ----------
SH_LOCK = ((-2.4, 0.6, 0.0), 0, 14.4775, 8.0)
def draw_lock(cx):
    mt = seg_mt(cx); a = accent(cx)
    cam = camat(*SH_LOCK, dy=40)
    ms = fabric_parts(mt, 0.0, False, xr=(-16, 10), zr=(-8, 4)) + plate_parts(0.0, False) + feed_parts(mt, ((0, 0, 1), 0.0)) + needle_parts(mt)
    fr = rend(ms, cam); bg_dots(fr, qtime(cx))
    info = threads(fr, mt, w=4)
    img = fr.col
    bi = beat_in_seg(cx)
    ja = info['ja']
    hs = [h for h in (hole_x(j, mt) for j in range(ja - 6, ja)) if -11 < h < 1]
    if hs:
        h = hs[::-1][bi % len(hs)]
        x, y = P2(cam, (h, 1.0, 0.0)); star(img, x, y, 2 + 6 * a); burst(img, x, y, 1 - a, n=8, r0=6, r1=18)
    xr_, yr_ = P2(cam, (3.6, 1.5, 0.0)); ptext(img, '천 1', xr_, yr_ - 6, hx('ead4aa'), 11, box=True, center=True)
    xr_, yr_ = P2(cam, (3.6, 0.5, 0.0)); ptext(img, '천 2', xr_, yr_ - 2, hx('8b9bb4'), 11, box=True, center=True)
    ux, uy = P2(cam, (hole_x(ja - 2, mt) + 1.2, FAB + 0.06, 0.0)); callout(img, '윗실', 60, 196, ux, uy, RED2)
    dx_, dy_ = P2(cam, (hole_x(ja - 3, mt) + 1.2, -0.06, 0.0)); callout(img, '밑실', 60, 384, dx_, dy_, CYAN2)
    if info['loop'] and info['loop'][0] == 'lock' and info['loop'][1] < 0.97:
        up_arrow(img, 214, 300, 196, hx('feae34'), '실채기')
    cx.tag_xy = (150, 330)
    return img

# ---------- 6. 톱니 이송 ----------
SH_FEED = ((1.0, -0.5, 0.0), 0, 0, 12.5)
def draw_feed(cx):
    mt = seg_mt(cx); a = accent(cx)
    cam = camat(*SH_FEED, dy=34)
    clip = ((0, 0, 1), -3.2)
    ms = fabric_parts(mt, -3.2, False, xr=(-30, 30), zr=(-8, 8)) + plate_parts(-3.2, False) + feed_parts(mt, clip) + needle_parts(mt)
    ms += foot_parts(clip)
    fr = rend(ms, cam); bg_dots(fr, qtime(cx))
    threads(fr, mt, w=2)
    img = fr.col
    bi = beat_in_seg(cx); b4 = bi % 4
    fx, fy = feed_dog(mt)
    px, py = P2(cam, (fx, fy, -3.2))
    if b4 in (3, 0):
        star(img, px, py - 4, 2 + 6 * a, hx('63c74d')); burst(img, px, py - 4, 1 - a, n=8, r0=6, r1=18, col=hx('63c74d'))
    else:
        if a > 0.08:
            x, y = P2(cam, (0.0, FAB, 0.0)); star(img, x, y, 2 + 6 * a); burst(img, x, y, 1 - a, n=8, r0=6, r1=18)
    ja = math.floor(mt - 0.12)
    x0, _ = P2(cam, (hole_x(ja - 1, mt), FAB, 0)); x1, _ = P2(cam, (hole_x(ja, mt), FAB, 0))
    if abs(x1 - x0) > 10: dim_h(img, x0, x1, 180, hx('fee761'), '2.5mm')
    q = (mt - 0.82) % 1.0
    if q < 0.36:
        arrow2(img, px + 24, py + 22, px - 16, py + 22, hx('63c74d'), 5, 3)
    lx, ly = P2(cam, (-6.5, 4.5, 3.0)); callout(img, '노루발', 60, 380, lx, ly + 2, hx('c0cbdc'))
    cx.tag_xy = (150, 330)
    return img

# ---------- 7. 고리 2바퀴 ----------
SH_SPIN = ((9.0, -6.0, 0.0), 90, 30, 25.0)
def draw_spin(cx):
    mt = seg_mt(cx); a = accent(cx)
    cam = camat(*SH_SPIN)
    fr = hook_close(mt, cam, False, qtime(cx))
    threads(fr, mt, top_y=26.0)
    img = fr.col
    turns = 2 * mt
    nt = min(2, int(math.floor(turns + 1e-6)))
    al = hook_alpha(mt) + math.pi
    mx, my = P2(cam, ring_pt(al, 12.5, -10.5))
    star(img, mx, my, 2 + 6 * a, RED2); burst(img, mx, my, 1 - a, n=8, r0=6, r1=18, col=RED2)
    ptext(img, f'바늘 {1 if mt >= PH_PIERCE else 0}번', 70, 384, hx('ff5a5a'), 13, box=True, center=True)
    ptext(img, f'고리 {nt}바퀴', 200, 384, hx('86c8f0'), 13, box=True, center=True)
    cx.tag_xy = (150, 160)
    return img

# ---------- 8. 끝(오프닝 구도, 천천히) ----------
def draw_end(cx):
    mt = seg_mt(cx)
    cam = camat(*SH_REAL)
    fr = rend(full_scene(mt), cam)
    bg_dots(fr, qtime(cx))
    threads(fr, mt)
    img = fr.col
    a = accent(cx)
    hx_, hy_ = P2(cam, (0.0, FAB, 0.0))
    if a > 0.1: star(img, hx_, hy_, 2 + 4 * a)
    cx.tag_xy = None
    return img

def draw3(cx):
    return {'real': draw_real, 'slow': draw_slow, 'hook': draw_hook, 'twist': draw_twist, 'lock': draw_lock,
            'feed': draw_feed, 'spin': draw_spin, 'end': draw_end}[cx.seg['id']](cx)
