"""증기기관차 편(2세대, 3D 도트). 단위 1 = 1mm(렌더 때 0.01배 = 100mm가 1칸). 실제 비율: LMS 스태니어 Class 5 4-6-0 '블랙 파이브'
  동륜 지름 1,829mm(6ft) · 앞 대차 바퀴 1,003mm · 바깥 실린더 2개 470 x 711mm(보어 x 행정) · 보일러 225psi = 15.5bar · 발샤르트 밸브 장치
  (en.wikipedia.org/wiki/LMS_Stanier_Class_5_4-6-0). 커넥팅로드 3,100mm, 보일러 지름 등은 사진 비율로 맞춘 근사.
좌표: x = 기관차 앞(+), y = 위(레일 윗면 0), z = 가까운 쪽(+, 오른쪽 옆). 동륜 굴대 높이 YA = 914.5.
크랭크각 a(시계 방향, 앞 0°·아래 90°): 크랭크핀 = (XM + r cos a, YA - r sin a). 반대쪽은 a - 90°(90° 어긋남).
밸브(안쪽 급기 피스톤 밸브): v = A sin(a + d), A = 80mm(행정 160), 랩 38mm, 리드 6mm → sin d = 44/80.
  v > 38: 앞쪽 실린더에 증기, 뒤쪽 배기 / v < -38: 뒤쪽 증기, 앞쪽 배기.
  배기(칙) = 한 실린더가 바퀴 한 바퀴에 2번, 양쪽 90° 어긋나 바퀴 한 바퀴에 4번 → 사이클 = 바퀴 한 바퀴 = 4박(박마다 칙).
비트 beats/s-steam 89bpm 12마디. 실제 속도 화면: 한 마디에 바퀴 13바퀴(시속 약 100km, 1초에 칙 19번)라 반복 재생 이음새가 맞음."""
import numpy as np, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import *

# ---------- 카메라 연속 이동(장면 안) ----------
def _grid_dir(d):
    """도트 카메라처럼 방향을 45° 방위·3단 고도에 맞춘 (방위, 고도)."""
    L = float(np.linalg.norm(d)); yaw = math.atan2(d[0], d[2]); el = math.asin(max(-1.0, min(1.0, d[1] / L)))
    yaw = float(YAWS[np.argmin(np.abs(((YAWS - yaw + math.pi) % (2 * math.pi)) - math.pi))]); el = float(ELEVS[np.argmin(np.abs(ELEVS - el))])
    return yaw, el, L
def _snap_ortho(sh, H=480):
    L = float(np.linalg.norm(np.asarray(sh[0], float) - np.asarray(sh[1], float)))
    o = L * math.tan(math.radians(sh[2]) / 2); ppu = max(0.5, round((H / 2) / o * 2) / 2)
    return (H / 2) / ppu
def glide_cam(a, b, k):
    """shot a→b를 smoothstep으로 천천히 시작·끝나게 이동. 끝점은 원래 도트 카메라(각도·칸 맞춤),
    중간은 방위·고도·확대를 연속으로(각도 맞춤 없이) 돌려서 화면이 한 번에 뛰지 않게."""
    e = ease(k)
    if e <= 1e-4: return Cam(a[0], a[1], fov=a[2])
    if e >= 1 - 1e-4: return Cam(b[0], b[1], fov=b[2])
    ta, tb = np.asarray(a[1], float), np.asarray(b[1], float)
    ya, ea, la = _grid_dir(np.asarray(a[0], float) - ta); yb, eb, lb = _grid_dir(np.asarray(b[0], float) - tb)
    yaw = ya + (((yb - ya + math.pi) % (2 * math.pi)) - math.pi) * e; el = ea + (eb - ea) * e
    d = np.array([math.sin(yaw) * math.cos(el), math.sin(el), math.cos(yaw) * math.cos(el)])
    tg = ta + (tb - ta) * e; L = la + (lb - la) * e
    oa, ob = _snap_ortho(a), _snap_ortho(b)
    return Cam(tg + d * L, tg, ortho=math.exp(math.log(oa) + (math.log(ob) - math.log(oa)) * e), snap=False)
def mv_beats(cx):
    """장면 안 카메라 이동 길이(박): 최소 0.8초, 박에서 박까지."""
    return max(1, math.ceil(0.8 / cx.beat - 1e-9))
def path_smooth(keys, x, w=2.0, n=21):
    """박마다 정한 카메라 자리(keys[i] = i박째)를 꺾은선으로 잇고 w박 폭으로 고르게 평균 → 끊김 없이 흐르는 이동."""
    K = np.asarray(keys, float); K = K.reshape(len(K), -1); xs = np.linspace(x - w / 2, x + w / 2, n); ii = np.arange(len(K))
    return np.array([np.interp(xs, ii, K[:, j]).mean() for j in range(K.shape[1])])
from PIL import Image, ImageDraw, ImageFont

ENGINE3 = True
SCENE_Y = 120
NEXT_TEXT = '다음 원리: 소리는 어떻게 귀에 들릴까?'
LOOP_MODE = 'cycle'
BPM = 89.0
BEAT = 60 / BPM
BAR = 4 * BEAT
WHEEL_D = 1829.0
CIRC = math.pi * WHEEL_D                    # 5,746mm
REAL_PERIOD = CIRC / (100000 / 3.6)          # 시속 100km에서 바퀴 한 바퀴 0.207초
CYCLE_BEATS = 4                              # slow=1: 바퀴 한 바퀴 = 한 마디 → 1/13 속도
REAL_REVS = round(BAR / REAL_PERIOD)          # 실제 속도 화면: 한 마디에 13바퀴(89bpm, 시속 99.7km)

TC = {'fire': (190, 74, 47), 'tube': (215, 118, 67), 'water': (18, 78, 137), 'steam': (90, 105, 136), 'reg': (162, 38, 51),
      'pipe': (58, 68, 102), 'front': (47, 109, 184), 'rear': (104, 56, 108), 'ex': (90, 105, 136), 'rod': (62, 137, 72),
      'vg': (200, 130, 30), 'two': (228, 59, 68), 'ok': (62, 137, 72)}
SEGMENTS = [
    dict(id='real', bars=1, label='실제 속도', sub='시속 100km · LMS 블랙 파이브',
         caps=[(0, '증기기관차는', '1초에 19번 칙!', '19 chuffs a second at 100 km/h')]),
    dict(id='boiler', bars=2, slow=1, sub='보일러 절개 · 석탄 → 물 → 증기',
         caps=[(0, '석탄 불의 열기가', '관 속을 달려간다', 'Fire gases run through the tubes'),
               (4, '관 둘레 물이 끓어', '증기 15.5bar!', 'Boiler pressure 15.5 bar (225 psi)')],
         tags=[(0, 2, '화실|FIREBOX', TC['fire']), (2, 4, '연관|FIRE TUBES', TC['tube']),
               (4, 6, '보일러 물|BOILER WATER', TC['water']), (6, 8, '증기 15.5bar|STEAM 15.5 BAR', TC['steam'])]),
    dict(id='path', bars=1, slow=1, sub='증기 가는 길',
         caps=[(0, '레귤레이터를 열면', '증기가 실린더로', 'Regulator open: steam to the cylinders')],
         tags=[(0, 2, '레귤레이터|REGULATOR', TC['reg']), (2, 4, '증기관|STEAM PIPE', TC['pipe'])]),
    dict(id='valve', bars=3, slow=2, sub='실린더 · 피스톤 밸브 단면',
         caps=[(0, '밸브가 앞쪽에', '증기를 넣으면', 'Valve feeds steam in front'),
               (4, '이번엔 뒤쪽으로!', '피스톤이 돌아온다', 'Then behind: double-acting'),
               (8, '반전! 버린 증기가', '불을 더 세게 한다', 'Twist: the exhaust blast draws the fire')],
         tags=[(0, 4, '앞쪽 증기|STEAM IN FRONT', TC['front']), (4, 8, '뒤쪽 증기|STEAM BEHIND', TC['rear']),
               (8, 12, '배기 → 굴뚝|EXHAUST BLAST', TC['ex'])]),
    dict(id='drive', bars=2, slow=1, sub='힘 전달 · 발샤르트 밸브 장치',
         caps=[(0, '밀고 당기는 힘이', '바퀴를 돌린다', 'Push and pull turn the wheel'),
               (4, '밸브도 바퀴를', '따라 움직인다', 'Walschaerts gear: valve timed by the wheels')],
         tags=[(0, 1, '피스톤 막대|PISTON ROD', TC['rod']), (1, 2, '크로스헤드|CROSSHEAD', TC['rod']),
               (2, 3, '커넥팅로드|CONNECTING ROD', TC['rod']), (3, 4, '크랭크핀|CRANK PIN', TC['rod']),
               (4, 5, '연결봉|COUPLING ROD', TC['vg']), (5, 6, '편심봉|ECCENTRIC ROD', TC['vg']),
               (6, 7, '링크|EXPANSION LINK', TC['vg']), (7, 8, '결합 레버|COMBINATION LEVER', TC['vg'])]),
    dict(id='two', bars=2, slow=1, sub='보일러를 들어 보면 · 실린더 2개',
         caps=[(0, '양쪽이 90° 어긋나', '어디서든 출발!', 'Sides 90° apart: it can always start'),
               (4, '석탄과 물만으로', '128톤이 달린다', 'Coal and water move 128 tonnes')],
         tags=[(0, 4, '크랭크 90°|CRANKS 90° APART', TC['two']), (4, 8, '1바퀴 = 칙 4번|4 CHUFFS A TURN', TC['ok'])]),
    dict(id='loop', bars=1, slow=1, sub='다시 처음으로'),
]
SFX = {
    'real': [(0.0, 'hiss', 1.0), (0.125, 'hiss', 0.45), (0.25, 'hiss', 0.8), (0.375, 'hiss', 0.45), (0.5, 'hiss', 1.0),
             (0.625, 'hiss', 0.45), (0.75, 'hiss', 0.8), (0.875, 'hiss', 0.45), (0.0, 'clunk', 0.5), (0.5, 'clunk', 0.4)],
    'boiler': [(0.0, 'clunk', 0.6), (0.25, 'whoosh', 0.45), (0.5, 'clunk', 0.5), (0.75, 'whoosh', 0.45)],
    'path': [(0.0, 'click', 0.8), (0.25, 'hiss', 0.4), (0.5, 'tick', 0.6), (0.75, 'hiss', 0.4)],
    'valve': [(0.0, 'hiss', 0.9), (0.125, 'tick', 0.5), (0.25, 'hiss', 0.6), (0.375, 'tick', 0.5),
              (0.5, 'hiss', 0.9), (0.625, 'tick', 0.5), (0.75, 'hiss', 0.6), (0.875, 'tick', 0.5)],
    'drive': [(0.0, 'clunk', 0.7), (0.25, 'click', 0.55), (0.5, 'clunk', 0.6), (0.75, 'click', 0.55),
              (0.0, 'hiss', 0.5), (0.5, 'hiss', 0.5)],
    'two': [(0.0, 'hiss', 0.85), (0.25, 'hiss', 0.65), (0.5, 'hiss', 0.85), (0.75, 'hiss', 0.65), (0.0, 'clunk', 0.5)],
    'loop': [(0.0, 'hiss', 0.6), (0.25, 'hiss', 0.4), (0.5, 'hiss', 0.6), (0.75, 'hiss', 0.4)],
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
    'paint': ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),
    'paintL': ramp('262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff'),     # LMS 검정(푸른 기 도는 검정)
    'paint2': ramp('101016', '181425', '262b44', '3a4466', '5a6988', '8b9bb4'),
    'line': ramp('3a0a10', '6e1420', 'a22633', 'e43b44', 'f6757a', 'ffc0a8'),      # 빨간 줄·완충 보
    'rod': ramp('262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff'),       # 닦은 쇠 막대
    'tire': ramp('16181f', '262a34', '3c4250', '5c6474', '8a93a6', 'e2e8f2'),
    'smk': ramp('0c0c12', '16161e', '22232c', '30323e', '444756', '6c7080'),       # 연기실(그을림)
    'water': ramp('0a1636', '124e89', '124e89', '2f6db8', '2f6db8', '0099db'),
    'steam': ramp('3a4466', '8b9bb4', 'c0cbdc', 'e4eaf4', 'ffffff', 'ffffff'),
    'live': ramp('124e89', '2f6db8', '0099db', '86c8f0', 'c8eeff', 'ffffff'),       # 새 증기(높은 압력)
    'expd': ramp('0a1636', '124e89', '124e89', '124e89', '2f6db8', '0099db'),        # 팽창 중
    'exh': ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),         # 쓴 증기
    'coal': ramp('08080c', '101016', '181425', '262b44', '3a4466', '5a6988'),
    'wood': ramp('1a120e', '2c1e18', '402c22', '5a3e2e', '7a5640', 'b08c6c'),
    'ballast': ramp('100e14', '181425', '262230', '322c3a', '3e3846', '5a5464'),
    'cutc': ramp('3e2731', '5a3a3a', '733e39', 'b86f50', 'b86f50', 'e4a672'),
    'cuts': ramp('1a2a4a', '24406a', '345c8e', '4a7cb0', '6a9cd0', 'c8e0ff'),
    'wall': ramp('0a0d1e', '10152c', '161d3a', '1e2748', '28335a', '384676'),
})
M['_shiny'] = set(MATS['_shiny']) | {'rod', 'tire', 'brass'}

# =====================================================================
# 치수(mm)
# =====================================================================
YA = 914.5
R_W = WHEEL_D / 2
XR, XM, XF = 0.0, 2438.0, 4572.0           # 뒤·가운데(주동륜)·앞 동륜 굴대
XB1, XB2, R_B = 6450.0, 8355.0, 501.5      # 앞 대차 바퀴
ZW = 717.0                                 # 바퀴 가운데 면(궤간 1,435의 절반)
ZC = 1000.0                                # 실린더 축(바깥 실린더)
R_CR = 355.5                               # 크랭크 반지름 = 행정 711 / 2
L_CR = 3100.0                              # 커넥팅로드
PR = 1300.0                                # 크로스헤드 → 피스톤 가운데
XC = XM + L_CR + PR                        # 실린더 가운데 x (6,838)
BORE_R = 235.0                             # 보어 470
CYL_IN = 480.0                             # 실린더 안 길이 절반
YV = YA + 530.0                            # 피스톤 밸브 축 높이
VR = 127.0                                 # 밸브 지름 254
V_A, V_LAP, V_LEAD = 80.0, 38.0, 6.0
V_D = math.asin((V_LAP + V_LEAD) / V_A)
A0 = math.radians(-5.0)                    # 위상 0 = 가까운 쪽 앞쪽 배기 시작(칙)
YB = 2720.0                                # 보일러 중심 높이
BX0, BX1 = 1000.0, 4900.0                  # 보일러 통
RB0, RB1 = 870.0, 780.0                    # 보일러 반지름(뒤, 앞)
SX0, SX1 = 4900.0, 6900.0                  # 연기실
XCH = 6100.0                               # 굴뚝
YWL = 3400.0                               # 물 높이
FB = dict(x0=-1700.0, x1=1000.0, y0=1300.0, y1=3650.0)   # 화실 바깥
FI = dict(x0=-1550.0, x1=880.0, y0=1480.0, y1=3300.0)    # 화실 안(불통)
XDOME = 3000.0
XL, YL = XM + 1900.0, 1378.0               # 링크 받침점
RHO_T, RHO_D = 320.0, 170.0                # 링크 꼬리, 다이 거리
E_RC = 140.0                               # 리턴 크랭크
Q_CL = (V_LAP + V_LEAD) / R_CR             # 결합 레버 비 0.124
Y_CLB = YA - 200.0                         # 결합 레버 아래 핀
Y_CLT = YV + Q_CL / (1 - Q_CL) * (YV - Y_CLB)   # 결합 레버 위 핀(반경봉)
X_VS = XC - 900.0                          # 밸브 크로스헤드(가운데) x
U_LEN = X_VS - (XM + L_CR)                 # 유니언 링크 길이
SLEEPER = REAL_REVS * CIRC / round(83 * REAL_REVS / 11)   # 침목 간격 약 0.76m(한 마디 이동 거리에 98개)
WIN_SP = 0.25 * REAL_REVS * CIRC / round(6 * REAL_REVS / 11)   # 벽 창문 간격 약 2.7m(벽은 0.25배로 흘러감)

def valve_v(a): return V_A * math.sin(a + V_D)
def crosshead_x(a): return XM + R_CR * math.cos(a) + math.sqrt(L_CR ** 2 - (R_CR * math.sin(a)) ** 2)
def piston_x(a): return crosshead_x(a) + PR
def pin_xy(a, xa=XM, r=R_CR): return (xa + r * math.cos(a), YA - r * math.sin(a))

# =====================================================================
# 렌더(1mm → 0.01칸)
# =====================================================================
US = 0.01
S01 = Sc(US)
def _wrap(f): return lambda Pw: f(Pw / US)
_SC = {}
LIGHT_S = np.array([-0.35, 0.62, 0.75]); LIGHT_S = LIGHT_S / np.linalg.norm(LIGHT_S)
def rend(ms, cam):
    out = []
    for m in ms:
        if m is None: continue
        k = id(m); mm = _SC.get(k)
        if mm is None or mm[0] is not m:
            q = m.xf(S01)
            if m.pattern is not None: q.pattern = _wrap(m.pattern)
            if m.clip is not None:
                cl = m.clip if isinstance(m.clip, list) else [m.clip]
                q.clip = [(n, d * US) for (n, d) in cl]
            mm = (m, q)
            if len(_SC) > 4000: _SC.clear()
            _SC[k] = mm
        out.append(mm[1])
    return render(out, cam, M, bg=BG, light=LIGHT_S)

_cache = {}
def cached(key, fn):
    if key not in _cache:
        if len(_cache) > 300: _cache.clear()
        _cache[key] = fn()
    return _cache[key]

def combine(ms, mat, **kw):
    """같은 재료 여러 조각을 한 메시로(렌더 빠르게)."""
    V = []; F = []; off = 0
    for m in ms:
        V.append(m.V); F.append(m.F + off); off += len(m.V)
    return Mesh(np.vstack(V), np.vstack(F), mat, **kw)

ZAX = Rx(math.pi / 2)          # lathe y축 → z축
XAX = Rz(-math.pi / 2)         # lathe y축 → x축
def cyl_z(r, z0, z1, n, mat, **kw): return cyl(r, z1 - z0, n, mat, y0=z0, **kw).xf(ZAX)
def cyl_x(r, x0, x1, n, mat, **kw): return cyl(r, x1 - x0, n, mat, y0=x0, **kw).xf(XAX)
def ring_z(ri, ro, z0, z1, n, mat, **kw):
    return lathe([(ri, z0), (ro, z0), (ro, z1), (ri, z1), (ri, z0)], n, mat, close=False, **kw).xf(ZAX)
def bx(x0, x1, y0, y1, z0, z1, mat, **kw):
    return box(x1 - x0, y1 - y0, z1 - z0, mat, **kw).xf(T((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
def bar(p0, p1, w, z0, z1, mat, **kw):
    """xy 평면 두 점 사이 막대(끝 둥글지 않은 납작 막대)."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]; L = math.hypot(dx, dy)
    return box(L + w * 0.6, w, z1 - z0, mat, **kw).xf(chain(T((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, (z0 + z1) / 2), Rz(math.atan2(dy, dx))))
def mirror(ms): return [m.xf(Sc(1, 1, -1)) for m in ms]

# =====================================================================
# 바퀴
# =====================================================================
def wheel_parts(R, nsp, tire_w=140.0, cw=True, crank=None):
    """바퀴 한 개(가운데 원점, 바깥면 +z). 반환 [메시...]."""
    zt0, zt1 = -tire_w / 2, tire_w / 2
    tire = lathe([(R - 70, zt0), (R + 28, zt0), (R + 28, zt0 + 26), (R, zt0 + 34), (R, zt1), (R - 70, zt1), (R - 70, zt0)], 40, 'tire', close=False, oid=None).xf(ZAX)
    parts = [cyl_z(R * 0.22, -60, 75, 14, 'paint')]
    for k in range(nsp):
        a = 2 * math.pi * k / nsp
        parts.append(box(R - 70 - R * 0.18, R * 0.065, 60, 'paint').xf(chain(Rz(a), T((R - 70 + R * 0.18) / 2, 0, 0))))
    hub = combine(parts, 'paint')
    out = [tire, hub, cyl_z(R * 0.1, 75, 105, 10, 'rod')]
    if cw:
        arc = [((R - 72) * math.cos(a), (R - 72) * math.sin(a)) for a in np.linspace(math.radians(140), math.radians(220), 9)]
        arc2 = [(R * 0.36 * math.cos(a), R * 0.36 * math.sin(a)) for a in np.linspace(math.radians(215), math.radians(145), 7)]
        out.append(extrude(arc + arc2, 70, 'paint2').xf(T(0, 0, 0)))
    if crank is not None:
        out.append(cyl_z(95, 40, 110, 12, 'paint').xf(T(crank, 0, 0)))
    return out

def wheel_set(x, R, a, oidb, nsp=16, cw=True, crank=None, far=True):
    """양쪽 바퀴 + 굴대. a = 가까운 쪽 크랭크각(시계 방향)."""
    base = cached(('wh', R, nsp, cw, crank), lambda: wheel_parts(R, nsp, cw=cw, crank=crank))
    ms = []
    for j, m in enumerate(base):
        mm = m.xf(chain(T(x, R if R < 600 else YA, ZW), Rz(-a)))
        mm.oid = oidb + j; ms.append(mm)
    if far:
        for j, m in enumerate(base):
            mm = m.xf(chain(T(x, R if R < 600 else YA, -ZW), Rz(-(a - math.pi / 2)), Sc(1, 1, -1)))
            mm.oid = oidb + 10 + j; ms.append(mm)
    return ms

# =====================================================================
# 고정 몸체
# =====================================================================
def track_static():
    ms = []
    for zs in (1, -1):
        ms.append(bx(-14000, 16000, -150, 0, zs * ZW - 36, zs * ZW + 36, 'steel', oid=600 + (zs > 0)))
    ms.append(bx(-14000, 16000, -460, -400, -6000, 6000, 'ballast', outline=False, oid=610,
                 pattern=lambda Pw: np.where(np.sin(Pw[:, 0] * 0.031) * np.sin(Pw[:, 2] * 0.027) > 0.6, -1, 0)))
    return ms

def sleepers(off):
    ms = []
    o = off % SLEEPER
    for k in range(-18, 22):
        x = k * SLEEPER - o
        ms.append(box(250, 250, 2700, 'wood').xf(T(x, -275, 0)))
    m = combine(ms, 'wood', oid=611); return [m]

def backdrop(off):
    """밤 기관고 벽(창문 = 도시 불빛). off만큼 0.25배로 흘러감."""
    def wallp(Pw):
        gx = np.abs(((Pw[:, 0] / 1300) + 0.5) % 1 - 0.5) < 0.012
        gy = np.abs(Pw[:, 1] - 1400) < 25
        return np.where(gx | gy, -2, 0)
    o = (0.25 * off) % WIN_SP
    ms = [bx(-16000, 18000, -460, 9000, -6400, -6200, 'wall', pattern=lambda Pw: wallp(Pw + np.array([o, 0, 0])), outline=False, oid=901)]
    for i, k in enumerate(range(-6, 9)):
        x = k * WIN_SP - o
        ms.append(bx(x - 800, x + 800, 2300, 5200, -6200, -6190, 'win', emit=True, pattern=lambda Pw, xx=x: city((Pw - np.array([xx, 0, 0])) / 900.0), oid=910 + i, outline=False))
        ms.append(bx(x - 870, x + 870, 2200, 2300, -6200, -6100, 'trim', oid=950 + i))
    return ms

def body_static(cut):
    """cut: None | 'boiler'(보일러·화실·연기실 가까운 쪽 절반 잘라냄) | 'cyl'(가까운 실린더만)."""
    CB = ((0, 0, 1), 0.0) if cut == 'boiler' else None
    CC = ((0, 0, 1), ZC) if cut in ('cyl', 'boiler') else None
    ms = []
    # 프레임·발판
    for zs in (1, -1):
        ms.append(bx(-2600, 9050, 520, 1300, zs * 545, zs * 585, 'paint2', oid=100))
    ms.append(bx(-2000, 8900, 1930, 1965, -1370, 1370, 'paint', oid=101))
    ms.append(bx(-2000, 8900, 1880, 1930, 1340, 1380, 'line', oid=102))
    ms.append(bx(-2000, 8900, 1880, 1930, -1380, -1340, 'line', oid=102))
    # 완충 보·완충기
    ms.append(bx(8900, 9050, 850, 1450, -1350, 1350, 'line', oid=103))
    for zs in (1, -1):
        ms.append(cyl_x(140, 9050, 9500, 12, 'paint', oid=104).xf(T(0, 1100, zs * 870)))
        ms.append(cyl_x(230, 9500, 9560, 14, 'rod', oid=105).xf(T(0, 1100, zs * 870)))
    # 보일러 통(테이퍼)
    sh = lathe([(RB0 - 15, BX0), (RB0, BX0), (RB1, BX1), (RB1 - 15, BX1), (RB0 - 15, BX0)], 36, 'paintL', close=False, clip=CB, cap='cutc', oid=110)
    ms.append(sh.xf(chain(T(0, YB, 0), XAX)))
    for xb in ((1600, 2600, 3600, 4500) if cut != 'boiler' else ()):   # 보일러 띠
        r = RB0 + (RB1 - RB0) * (xb - BX0) / (BX1 - BX0)
        ms.append(cyl_x(r + 12, xb, xb + 60, 36, 'brass' if False else 'paint2', clip=CB, oid=111).xf(T(0, YB, 0)))
    # 연기실, 앞 문
    ms.append(lathe([(RB1 + 70, SX0), (RB1 + 90, SX0), (RB1 + 90, SX1), (RB1 + 70, SX1), (RB1 + 70, SX0)], 36, 'smk', close=False, clip=CB, cap='cutc', oid=112).xf(chain(T(0, YB, 0), XAX)))
    ms.append(cyl_x(RB1 + 40, SX1, SX1 + 90, 36, 'smk', clip=CB, oid=113).xf(T(0, YB, 0)))
    ms.append(cyl_x(120, SX1 + 90, SX1 + 160, 10, 'rod', clip=CB, oid=114).xf(T(0, YB, 0)))
    ms.append(bx(5500, 6800, 1300, YB - 500, -560, 560, 'paint2', clip=CB, cap='cutc', oid=115))    # 받침(새들)
    # 굴뚝(지붕 높이 4,026mm)
    ms.append(lathe([(330, 4026), (290, 3990), (270, 3700), (330, YB + RB1 + 60), (300, YB + RB1 - 40)][::-1], 18, 'smk', close=False, clip=CB, cap='cutc', oid=116).xf(T(XCH, 0, 0)))
    # 돔
    ms.append(lathe([(420, YB + RB0 - 120), (420, 3720), (380, 3820), (240, 3880), (0, 3895)], 18, 'paintL', close=False, clip=CB, cap='cutc', oid=117).xf(T(XDOME, 0, 0)))
    # 화실(벨페어, 네모 지붕)
    ms.append(bx(FB['x0'], FB['x1'], 2000, FB['y1'], -1000, 1000, 'paintL', clip=CB, cap='cutc', oid=120))
    ms.append(bx(FB['x0'], FB['x1'], FB['y0'], 2000, -620, 620, 'paintL', clip=CB, cap='cutc', oid=121))
    for k in range(2):   # 안전 밸브(황동)
        ms.append(cyl(70, 220, 10, 'brass', y0=FB['y1'], oid=122).xf(T(300 + 260 * k, 0, 0)))
    # 운전실
    ms.append(bx(-2800, -1700, 1965, 3600, 1200, 1300, 'paintL', oid=130))
    ms.append(bx(-2800, -1700, 1965, 3600, -1300, -1200, 'paint', oid=131))
    ms.append(bx(-2900, -1650, 3600, 3960, -1350, 1350, 'paint2', oid=132))
    ms.append(bx(-1700, -1650, 2900, 3600, -1250, 1250, 'paint', oid=133))
    ms.append(bx(-2500, -1950, 2700, 3250, 1300, 1310, 'win', emit=True, oid=134, outline=False, pattern=lambda Pw: np.full(len(Pw), -2)))
    # 텐더(뒤쪽, 일부)
    ms.append(bx(-9600, -2950, 1250, 3300, -1350, 1350, 'paintL', oid=140))
    ms.append(bx(-9400, -3200, 3300, 3600, -1150, 1150, 'coal', oid=141, pattern=lambda Pw: np.where(np.sin(Pw[:, 0] * 0.05) * np.sin(Pw[:, 2] * 0.06) > 0.3, 1, 0)))
    ms.append(bx(-9600, -2950, 2150, 2210, 1350, 1360, 'line', oid=142))
    # 실린더(양쪽)·밸브 상자·미끄럼 막대
    for zs in (1, -1):
        cc = CC if zs > 0 else None
        z = zs * ZC
        ms.append(cyl_x(300, XC - 540, XC + 540, 20, 'paintL', clip=cc, cap='cutc', oid=150 + (zs > 0)).xf(T(0, YA, z)))
        ms.append(cyl_x(318, XC + 540, XC + 590, 20, 'paint2', clip=cc, cap='cutc', oid=152).xf(T(0, YA, z)))
        ms.append(cyl_x(318, XC - 590, XC - 540, 20, 'paint2', clip=cc, cap='cutc', oid=152).xf(T(0, YA, z)))
        ms.append(cyl_x(200, XC - 600, XC + 600, 16, 'paintL', clip=cc, cap='cutc', oid=153 + (zs > 0)).xf(T(0, YV, z)))
        ms.append(bx(XC - 500, XC + 500, YA + 200, YV, z - 170, z + 170, 'paintL', clip=cc, cap='cutc', oid=155))
        for yy in (YA + 135, YA - 135):
            ms.append(bx(4850, XC - 590, yy - 28, yy + 28, z - 32, z + 32, 'rod', oid=156))
        ms.append(bx(4700, 4850, 600, 1900, zs * 600 if zs > 0 else -1080, zs * 1080 if zs > 0 else -600, 'paint2', oid=157))   # 모션 받침
        # 바깥 증기관: 연기실 옆 → 밸브 상자 위
        ms.append(bar((XC - 250, YB - 100), (XC - 50, YV + 190), 150, z * 0.82 - 75, z * 0.82 + 75, 'paint', oid=158))
    # 앞 대차 틀
    ms.append(bx(XB1 - 300, XB2 + 300, 700, 900, -500, 500, 'paint2', oid=160))
    return ms

def boiler_inside():
    """보일러 절개 속: 화실(불통), 연관, 물·증기 공간 벽, 연기실 블라스트관, 증기관·레귤레이터."""
    ms = []
    CLIPZ = ((0, 0, 1), 0.0)
    # 보일러 안쪽 벽: 물(아래) / 증기(위)
    inner = lathe([(RB0 - 16, BX0), (RB1 - 16, BX1)], 36, 'water', close=False, oid=200, clip=[CLIPZ, ((0, 1, 0), YWL)], outline=False,
                  pattern=lambda Pw: np.where(np.sin(Pw[:, 0] * 0.012 + Pw[:, 1] * 0.02) > 0.7, 1, 0)).xf(chain(T(0, YB, 0), XAX))
    ms.append(inner)
    ms.append(lathe([(RB0 - 16, BX0), (RB1 - 16, BX1)], 36, 'steam', close=False, oid=201, clip=[CLIPZ, ((0, -1, 0), -YWL)], outline=False).xf(chain(T(0, YB, 0), XAX)))
    # 연관(큰 연관 지름 130 위쪽, 작은 연관 아래)
    tubes = []
    for (yy, r) in ((3150, 65), (2950, 65), (2700, 32), (2520, 32), (2340, 32), (2160, 32)):
        for zz in (-180, -420, -640):
            if (yy - YB) ** 2 + zz ** 2 > (RB1 - 90) ** 2: continue
            tubes.append(cyl_x(r, BX0, BX1, 8, 'tire').xf(T(0, yy, zz)))
    ms.append(combine(tubes, 'tire', oid=202))
    # 관판(양 끝)
    ms.append(cyl_x(RB0 - 16, BX0 - 20, BX0, 30, 'steel', oid=203, clip=CLIPZ).xf(T(0, YB, 0)))
    ms.append(cyl_x(RB1 - 16, BX1, BX1 + 20, 30, 'steel', oid=204, clip=CLIPZ).xf(T(0, YB, 0)))
    # 화실 바깥 안쪽 면 = 물(불통을 물이 감쌈)
    ms.append(bx(FB['x0'] + 30, FB['x1'], FB['y0'] + 30, FB['y1'] - 30, -970, -940, 'water', oid=205, outline=False))
    # 불통(구리)
    ms.append(bx(FI['x0'], FI['x1'], FI['y0'], FI['y1'], -820, -790, 'copper', oid=206))
    ms.append(bx(FI['x0'], FI['x0'] + 30, FI['y0'], FI['y1'], -820, 0, 'copper', oid=207, clip=CLIPZ))
    ms.append(bx(FI['x1'] - 30, FI['x1'], FI['y0'], FI['y1'], -820, 0, 'copper', oid=207, clip=CLIPZ))
    ms.append(bx(FI['x0'], FI['x1'], FI['y1'] - 30, FI['y1'], -820, 0, 'copper', oid=208, clip=CLIPZ))
    # 벽돌 아치
    ms.append(bar((-300, 2250), (FI['x1'] - 30, 2700), 110, -800, 0, 'red', oid=209))
    # 화격자 위 석탄
    ms.append(bx(FI['x0'] + 30, FI['x1'] - 30, FI['y0'], FI['y0'] + 140, -790, 0, 'coal', oid=210,
                 pattern=lambda Pw: np.where(np.sin(Pw[:, 0] * 0.07) * np.sin(Pw[:, 2] * 0.05) > 0.2, 1, 0)))
    # 연기실 속: 블라스트관, 굴뚝 안쪽(페티코트)
    ms.append(lathe([(110, 1950), (110, 2500), (80, 2650), (70, 2700)], 12, 'steel', close=True, oid=211).xf(T(XCH, 0, 0)))
    ms.append(lathe([(380, 3150), (300, 3400), (290, 4026)], 14, 'smk', close=False, oid=212, clip=CLIPZ).xf(T(XCH, 0, 0)))
    ms.append(bx(SX0, SX1, YB - RB1, YB - RB1 + 40, -RB1, 0, 'smk', oid=213))
    # 증기관: 돔 → 위쪽 → 연기실 → 아래로
    ms.append(cyl(90, 380, 10, 'brass', y0=3300, oid=214).xf(T(XDOME, 0, -60)))        # 레귤레이터 관
    ms.append(bx(XDOME - 150, XDOME + 150, 3600, 3700, -200, 0, 'brass', oid=215))       # 레귤레이터 밸브
    ms.append(cyl_x(85, XDOME, BX1 + 300, 10, 'steel', oid=216).xf(T(0, 3330, -60)))
    ms.append(bar((BX1 + 300, 3330), (BX1 + 700, YB - 300), 170, -260, -60, 'steel', oid=217))
    return ms

def section_slab_boiler():
    """z=0 단면 판: 보일러 통 테두리, 화실 물 공간(파랑), 연기실 테두리."""
    ms = []; d = 16.0
    def slab(poly, mat, oid):
        return extrude(poly, d, mat, oid=oid).xf(T(0, 0, -d / 2 + 1))
    def rr(x): return RB0 + (RB1 - RB0) * (x - BX0) / (BX1 - BX0)
    ms.append(slab([(BX0, YB + rr(BX0) - 16), (BX1, YB + rr(BX1) - 16), (BX1, YB + rr(BX1)), (BX0, YB + rr(BX0))], 'cutc', 300))
    ms.append(slab([(BX0, YB - rr(BX0)), (BX1, YB - rr(BX1)), (BX1, YB - rr(BX1) + 16), (BX0, YB - rr(BX0) + 16)], 'cutc', 300))
    # 화실 바깥벽
    for poly in ([(FB['x0'], FB['y0']), (FB['x0'] + 30, FB['y0']), (FB['x0'] + 30, FB['y1']), (FB['x0'], FB['y1'])],
                 [(FB['x0'], FB['y1'] - 30), (FB['x1'], FB['y1'] - 30), (FB['x1'], FB['y1']), (FB['x0'], FB['y1'])],
                 [(FB['x0'], FB['y0']), (FI['x1'], FB['y0']), (FI['x1'], FB['y0'] + 30), (FB['x0'], FB['y0'] + 30)]):
        ms.append(slab(poly, 'cutc', 301))
    # 물 공간: 뒤 다리, 앞 다리, 지붕 위(물 높이까지)
    for poly in ([(FB['x0'] + 30, FB['y0'] + 30), (FI['x0'], FB['y0'] + 30), (FI['x0'], YWL), (FB['x0'] + 30, YWL)],
                 [(FI['x1'], FB['y0'] + 30), (FB['x1'], FB['y0'] + 30), (FB['x1'], YB - rr(BX0) + 16), (FI['x1'], YB - rr(BX0) + 16)],
                 [(FI['x0'], FI['y1']), (FB['x1'], FI['y1']), (FB['x1'], YWL), (FI['x0'], YWL)]):
        ms.append(slab(poly, 'water', 302))
    ms.append(slab([(FB['x0'] + 30, YWL), (FB['x1'], YWL), (FB['x1'], FB['y1'] - 30), (FB['x0'] + 30, FB['y1'] - 30)], 'steam', 303))
    # 연기실 테두리
    ms.append(slab([(SX0, YB + RB1 + 70), (SX1, YB + RB1 + 70), (SX1, YB + RB1 + 90), (SX0, YB + RB1 + 90)], 'cutc', 304))
    ms.append(slab([(SX0, YB - RB1 - 90), (SX1, YB - RB1 - 90), (SX1, YB - RB1 - 70), (SX0, YB - RB1 - 70)], 'cutc', 304))
    ms.append(slab([(SX1, YB - RB1 - 40), (SX1 + 90, YB - RB1 - 40), (SX1 + 90, YB + RB1 + 40), (SX1, YB + RB1 + 40)], 'cutc', 304))
    return ms

# =====================================================================
# 움직이는 부품
# =====================================================================
def gear_points(a):
    """발샤르트 장치 핀 위치(xy). a = 그쪽 크랭크각."""
    v = valve_v(a); xc = crosshead_x(a)
    pin = pin_xy(a)
    rc = (XM + E_RC * math.cos(a + math.pi / 2), YA - E_RC * math.sin(a + math.pi / 2))   # 리턴 크랭크 끝
    xb = xc + U_LEN                          # 결합 레버 아래
    xv = X_VS + v                            # 밸브 막대 핀
    xt = (xv - Q_CL * xb) / (1 - Q_CL)       # 결합 레버 위(반경봉 핀)
    xt0 = X_VS                               # 가운데 기준
    sb = max(-0.95, min(0.95, (xt - xt0) / (RHO_D * 3.2)))
    beta = math.asin(sb)                     # 링크 기울기
    die = (XL + RHO_D * math.sin(beta), YL + RHO_D * math.cos(beta))
    tail = (XL - RHO_T * math.sin(beta), YL - RHO_T * math.cos(beta))
    return dict(v=v, xc=xc, pin=pin, rc=rc, xb=xb, xv=xv, xt=xt, die=die, tail=tail, beta=beta)

def side_moving(a, zs, cut_cyl=False, hl=None):
    """한쪽(zs=+1 가까운 쪽, -1 먼 쪽)의 막대·크로스헤드·피스톤·밸브 장치."""
    hl = hl or {}
    g = gear_points(a); ms = []
    z = zs * ZC
    def zz(z0, z1): return (min(zs * z0, zs * z1), max(zs * z0, zs * z1))
    def M_(name, default): return 'line' if hl.get(name) else default
    pin = g['pin']; xc = g['xc']
    # 연결봉(뒤-가운데-앞 크랭크핀)
    pr, pm, pf = pin_xy(a, XR), pin, pin_xy(a, XF)
    ms.append(bar(pr, pm, 110, *zz(800, 870), M_('coup', 'rod'), oid=400 + (zs > 0) * 50))
    ms.append(bar(pm, pf, 110, *zz(800, 870), M_('coup', 'rod'), oid=401 + (zs > 0) * 50))
    for p in (pr, pm, pf):
        ms.append(cyl_z(70, *zz(795, 880), 10, 'rod', oid=402 + (zs > 0) * 50).xf(T(p[0], p[1], 0)))
    # 커넥팅로드(크랭크핀 → 크로스헤드), 굵기 120
    ms.append(bar((xc, YA), pin, 125, *zz(ZC - 40, ZC + 40), M_('conrod', 'rod'), oid=403 + (zs > 0) * 50))
    ms.append(cyl_z(80, *zz(ZC - 45, ZC + 50), 10, 'rod', oid=404 + (zs > 0) * 50).xf(T(pin[0], pin[1], 0)))
    # 크로스헤드
    ms.append(bx(xc - 210, xc + 210, YA - 105, YA + 105, *zz(ZC - 60, ZC + 60), M_('xhead', 'paint'), oid=405 + (zs > 0) * 50))
    ms.append(bar((xc, YA - 60), (xc + 60, Y_CLB), 60, *zz(ZC + 60, ZC + 90), 'rod', oid=406 + (zs > 0) * 50))   # 크로스헤드 팔
    # 피스톤 막대(크로스헤드 → 실린더 속 피스톤)
    xp = xc + PR
    ms.append(cyl_x(45, xc, xp, 8, M_('prod', 'rod'), oid=407 + (zs > 0) * 50).xf(T(0, YA, z)))
    if cut_cyl and zs > 0:
        ms.append(cyl_x(BORE_R - 3, xp - 70, xp + 70, 20, 'rod', clip=((0, 0, 1), ZC), cap='cuts', oid=408 + 50).xf(T(0, YA, z)))
    # 리턴 크랭크, 편심봉, 링크, 반경봉, 결합 레버, 유니언 링크, 밸브 막대
    zo = 880 if zs > 0 else -880
    ms.append(bar(pin, g['rc'], 70, *zz(ZC + 50, ZC + 90), 'paint', oid=409 + (zs > 0) * 50))
    ms.append(bar(g['rc'], g['tail'], 60, *zz(ZC + 90, ZC + 120), M_('ecc', 'rod'), oid=410 + (zs > 0) * 50))
    lk_top = (XL + 260 * math.sin(g['beta']), YL + 260 * math.cos(g['beta']))
    ms.append(bar(g['tail'], lk_top, 90, *zz(ZC + 70, ZC + 140), M_('link', 'paint'), oid=411 + (zs > 0) * 50))
    ms.append(cyl_z(55, *zz(ZC + 60, ZC + 150), 10, 'rod', oid=412 + (zs > 0) * 50).xf(T(XL, YL, 0)))
    ms.append(bar(g['die'], (g['xt'], Y_CLT), 55, *zz(ZC + 100, ZC + 130), M_('radius', 'rod'), oid=413 + (zs > 0) * 50))
    ms.append(bar((g['xt'], Y_CLT), (g['xb'], Y_CLB), 70, *zz(ZC + 90, ZC + 125), M_('comb', 'rod'), oid=414 + (zs > 0) * 50))
    ms.append(bar((g['xb'], Y_CLB), (xc + 60, Y_CLB), 50, *zz(ZC + 90, ZC + 120), M_('comb', 'rod'), oid=415 + (zs > 0) * 50))
    ms.append(cyl_x(30, g['xv'], XC - 600, 8, 'rod', oid=416 + (zs > 0) * 50).xf(T(0, YV, z)))
    ms.append(bar((g['xv'], YV + 70), (g['xv'], YV - 70), 60, *zz(ZC - 30, ZC + 90), 'rod', oid=417 + (zs > 0) * 50))
    if cut_cyl and zs > 0:
        ms += spool(g['v'], clip=((0, 0, 1), ZC))
    return ms

def spool(v, clip=None):
    """피스톤 밸브 몸(머리 2개 + 막대). 머리: 안쪽 끝 ±352, 바깥 끝 ±488(랩 38 양쪽)."""
    ms = []
    for s in (1, -1):
        x0, x1 = sorted((XC + v + s * 352, XC + v + s * 488))
        ms.append(cyl_x(VR - 3, x0, x1, 18, 'brass', clip=clip, cap='cuts', oid=480).xf(T(0, YV, ZC)))
    ms.append(cyl_x(32, XC + v - 352, XC + v + 352, 10, 'rod', clip=clip, cap='cuts', oid=481).xf(T(0, YV, ZC)))
    ms.append(cyl_x(30, XC - 700, XC + v - 488, 8, 'rod', oid=482).xf(T(0, YV, ZC)))
    return ms

def wheels(a, far=True, bogie=True):
    ms = []
    for k, x in enumerate((XR, XM, XF)):
        ms += wheel_set(x, R_W, a, 500 + 20 * k, nsp=16, cw=True, crank=R_CR, far=far)
    if bogie:
        ab = a * R_W / R_B
        for k, x in enumerate((XB1, XB2)):
            ms += wheel_set(x, R_B, ab, 580 + 20 * k, nsp=10, cw=False, far=far)
    # 텐더 바퀴
    at = a * R_W / 640
    for k, x in enumerate((-4100, -6000, -7900)):
        ms += wheel_set(x, 640, at, 640 + 20 * k, nsp=10, cw=False, far=False)
    return ms

def loco(a, cut=None, far_side=True, hl=None, lift=0.0, show_body=True):
    """전체 기관차 메시. lift: 보일러·운전실을 위로 들어 올림(mm)."""
    ms = []
    if show_body:
        bc = 'cyl' if cut == 'sect' else cut
        body = cached(('body', bc), lambda: body_static(bc))
        if lift > 0:
            keep = [m for m in body if (m.oid or 0) in (100, 103, 104, 105, 150, 151, 152, 153, 154, 155, 156, 157, 160)]
            up = [m for m in body if m not in keep]
            ms += keep + [m.xf(T(0, lift, 0)) for m in up]
        else:
            ms += body
        if cut == 'boiler':
            ms += cached('binside', boiler_inside) + cached('bslab', section_slab_boiler)
    ms += wheels(a, far=far_side)
    ms += side_moving(a, 1, cut_cyl=cut in ('cyl', 'boiler'), hl=hl)   # 'sect'(밸브 단면)은 납작한 단면 조각을 fills()에서 그림
    if far_side: ms += side_moving(a - math.pi / 2, -1)
    return ms

# =====================================================================
# 시간 → 상태
# =====================================================================
def eo(f, p=2.2):
    f = min(1.0, max(0.0, f)); return 1 - (1 - f) ** p

def crank_a(cx):
    if cx.seg['id'] == 'real':
        return 2 * math.pi * REAL_REVS * cx.u / BAR + A0
    return 2 * math.pi * cx.mt + A0

def travel(cx):
    """선로 위 이동 거리(mm). 실제 속도 화면 끝 = 11바퀴 = 다음 구간 시작."""
    if cx.seg['id'] == 'real': return REAL_REVS * CIRC * cx.u / BAR
    return (cx.mt + REAL_REVS - 1) * CIRC

def gbeat(cx):
    sid = cx.seg['id']
    if sid == 'real': return cx.u / BEAT
    return SEG_B0[sid] + CYCLE_BEATS * cx.seg.get('slow', 1) * (cx.cyc + cx.ph)

def chamber_state(a):
    """가까운 실린더 앞·뒤 방 상태: 'live' 증기 들어옴 / 'expd' 팽창(닫힘) / 'exh' 배기 / 'comp' 압축."""
    v = valve_v(a); aa = a % (2 * math.pi)
    if v > V_LAP: f, r = 'live', 'exh'
    elif v < -V_LAP: f, r = 'exh', 'live'
    else:
        f = 'expd' if aa < math.pi else 'comp'
        r = 'comp' if aa < math.pi else 'expd'
    return f, r, v

# =====================================================================
# 카메라
# =====================================================================
def Cm(eye, target, fov):
    return Cam(np.asarray(eye, float) * US, np.asarray(target, float) * US, fov=fov)
def oshot(target, yaw, elev, half, dist=40000.0):
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    fov = 2 * math.degrees(math.atan(half / dist))
    return (tuple(np.asarray(target, float) + d * dist), tuple(target), fov)
def drift(sh, t, ax=30.0, ay=20.0):
    e, tg, fv = sh
    o = np.array([ax * math.sin(t * 0.8), ay * math.sin(t * 0.61 + 1.0), 0.0])
    return (tuple(np.asarray(e) + o), tuple(np.asarray(tg) + o), fv)
def cam_lerp(a, b, k):
    return (tuple(lerp(a[0], b[0], k)), tuple(lerp(a[1], b[1], k)), float(lerp(a[2], b[2], k)))
def camof(sh): return Cm(sh[0], sh[1], sh[2])
def us(sh): return (tuple(np.asarray(sh[0], float) * US), tuple(np.asarray(sh[1], float) * US), sh[2])
def gcm(a, b, k):
    """Cm 단위로 a→b 연속 이동(smoothstep, 끝점은 원래 도트 카메라)."""
    return glide_cam(us(a), us(b), k)
def zoom_shot(sh, f):
    return (sh[0], sh[1], 2 * math.degrees(math.atan(math.tan(math.radians(sh[2]) / 2) * f)))
def sdb(cx): return cx.u / cx.beat   # 카메라용 매끈한 박(박 강세로 몰리지 않음)
def P2(cam, p):
    s, _ = cam.proj(np.asarray(p, float) * US); return float(s[0]), float(s[1])

def place(center, yaw, elev, half, at=272):
    """center(mm)가 화면 원본 y=at 칸에 오도록 맞춘 정사영 샷(자막 아래 안전 영역 안)."""
    sh = oshot(center, yaw, elev, half)
    e = np.asarray(sh[0], float); tg = np.asarray(sh[1], float)
    d = e - tg; f = -d / np.linalg.norm(d)
    r = np.cross(f, (0.0, 1.0, 0.0)); r /= np.linalg.norm(r); up = np.cross(r, f)
    w = (at - 240) * half / 240.0
    return (tuple(e + up * w), tuple(tg + up * w), sh[2])

SHOT = {
    'open':   place((5000.0, 2000.0, 0.0), 45, 14.4775, 5200.0, 288),
    'boilA':  place((300.0, 2550.0, 0.0), 0, 14.4775, 2400.0, 270),
    'boilB':  place((4300.0, 2650.0, 0.0), 0, 14.4775, 2400.0, 270),
    'pathA':  place((3400.0, 3000.0, 0.0), 0, 14.4775, 2500.0, 272),
    'pathB':  place((5900.0, 2200.0, 0.0), 0, 14.4775, 2500.0, 272),
    'valve':  place((XC, 1120.0, ZC), 0, 0.0, 1300.0, 262),
    'blast':  place((5700.0, 3050.0, 0.0), 0, 14.4775, 2300.0, 268),
    'two':    place((3700.0, 1350.0, 0.0), 45, 30.0, 4000.0, 285),
}
def drive_shot(xk): return place((xk, 1150.0, 0.0), 0, 14.4775, 2150.0, 268)

# =====================================================================
# 2D 도구(도트 글자 등)
# =====================================================================
_FT = {}; _GM = {}
FONTD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts')
def _glyphs(s, size):
    key = (s, size)
    if key in _GM: return _GM[key]
    f = _FT.get(size)
    if f is None:
        fn = 'Galmuri11-Bold.ttf' if size % 11 == 0 else 'Galmuri9.ttf'
        f = _FT[size] = ImageFont.truetype(os.path.join(FONTD, fn), size)
    im = Image.new('L', (len(s) * size + 8, size + 8), 0); d = ImageDraw.Draw(im); d.fontmode = '1'
    if size == 11:
        import re as _re
        fr_ = _FT.get('r11') or _FT.setdefault('r11', ImageFont.truetype(os.path.join(FONTD, 'Galmuri11.ttf'), 11))
        xx = 1
        for run in _re.findall(r'\d+|\D+', s):
            if run[0].isdigit():
                d.text((xx, 0), run, font=fr_, fill=255); d.text((xx + 1, 0), run, font=fr_, fill=255); xx += d.textlength(run, font=fr_) + 1
            else:
                d.text((xx, 0), run, font=f, fill=255); xx += d.textlength(run, font=f)
    else:
        d.text((1, 0), s, font=f, fill=255)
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
    tx = min(max(tx, 40), 230); ty = min(max(ty, 168), 392)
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
def bidx(cx): return int(round((cx.u - cx.beat_since) / cx.beat))
def tag_at(cx, y, x=8): cx.tag_xy = (x, int(max(165, min(385, y))))

def gauge(img, x, y, r, val, mx, label, col, fmt, red=None):
    img[y - r - 6:y + 16, x - r - 6:x + r + 7] = INK
    img[y - r - 5:y + 15, x - r - 5:x + r + 6] = hx('181425')
    for k in range(11):
        a = math.pi + math.pi * k / 10
        c_ = hx('e43b44') if (red is not None and k / 10 >= red) else hx('8b9bb4')
        line2(img, x + (r - 4) * math.cos(a), y + (r - 4) * math.sin(a), x + r * math.cos(a), y + r * math.sin(a), c_)
    a = math.pi + math.pi * min(1.0, max(0.0, val / mx))
    for o in ((1, 0), (0, 1)):
        line2(img, x + o[0], y + o[1], x + (r - 6) * math.cos(a) + o[0], y + (r - 6) * math.sin(a) + o[1], INK)
    line2(img, x, y, x + (r - 6) * math.cos(a), y + (r - 6) * math.sin(a), col)
    line2(img, x, y - 1, x + (r - 6) * math.cos(a), y - 1 + (r - 6) * math.sin(a), col)
    img[y - 2:y + 3, x - 2:x + 3] = WHT
    ptext(img, label, x, y - r - 2 - 13, col, 11, box=False, center=True)
    ptext(img, fmt(val), x, y + 3, WHT, 9, box=False, center=True)

def _h(i, k): return hash01(np.asarray(i, float), k)

def path_pts(pts, s):
    pts = np.asarray(pts, float); seg = np.linalg.norm(np.diff(pts, axis=0), axis=1); L = seg.sum()
    d = np.clip(s, 0, 1) * L; cum = np.concatenate([[0], np.cumsum(seg)])
    k = np.clip(np.searchsorted(cum, d, side='right') - 1, 0, len(seg) - 1)
    f = (d - cum[k]) / np.maximum(seg[k], 1e-9)
    return pts[k] + (pts[k + 1] - pts[k]) * f[:, None]

# =====================================================================
# 연기·증기 알갱이(상태 없이 시간의 함수)
# =====================================================================
SMOKE = np.array([hx('ffffff'), hx('e4eaf4'), hx('c0cbdc'), hx('8b9bb4'), hx('5a6988')])
def puffs(fr, births, now, speed, lift=0.0, n_each=26, life=1.1, scale=1.0, dx_lift=0.0):
    """굴뚝 칙 한 번 = 연기 덩어리 하나. births: 태어난 시각들, speed: 기관차 속도(mm/s, 연기는 뒤로 흘러감)."""
    P_all = []; C_all = []; S_all = []
    for j, tb in enumerate(births):
        age = now - tb
        if age < 0 or age > life: continue
        k = age / life
        i = np.arange(n_each) + int(round(tb * 997)) % 1000 * n_each
        u1, u2, u3 = _h(i, 31), _h(i, 32), _h(i, 33)
        rise = (2600 * (1 - math.exp(-age * 3.2)) + 600 * age) * scale
        back = speed * age * 0.22
        spread = (150 + 900 * k) * scale
        x = XCH + dx_lift - back + (u1 - 0.5) * spread * 1.4
        y = 4050 + lift + rise + (u2 - 0.5) * spread * 0.8
        z = (u3 - 0.5) * spread
        P_all.append(np.stack([x, y, z], 1))
        ci = np.clip((k * 3.5 + u1 * 1.5).astype(int), 0, len(SMOKE) - 1)
        C_all.append(SMOKE[ci]); S_all.append(np.where(u2 > 0.4, 4, 3) if k < 0.5 else np.where(u2 > 0.5, 3, 2))
    if not P_all: return
    P = np.vstack(P_all); C = np.vstack(C_all); S = np.concatenate(S_all)
    for sz in (4, 3, 2):
        sel = S == sz
        if sel.any(): points(fr, P[sel] * US, C[sel], sz, depth=True)

def chuff_births_slow(cx, n=6):
    """느린 화면: 칙 = 사이클 위상 0, .25, .5, .75(박 위). 반환(태어난 '박 시계' 값들, 지금 값)."""
    q = 4 * cx.mt
    k0 = math.floor(q)
    spb = cx.beat * cx.seg.get('slow', 1)          # 칙 하나 = 몇 초(느린 화면 기준)
    now = q * spb
    return [(k0 - j) * spb for j in range(n)], now

# =====================================================================
# 구간 그림
# =====================================================================
def base_frame(cx, cam, a, cut=None, far=True, hl=None, lift=0.0, scroll=True):
    off = travel(cx) if scroll else 0.0
    ms = cached('track', track_static) + sleepers(off) + backdrop(off) + loco(a, cut, far_side=far, hl=hl, lift=lift)
    fr = rend(ms, cam); bg_dots(fr, cx.t)
    return fr

def draw_real(cx, calm=False):
    u = cx.u
    sh = SHOT['open']
    cam = Cm(*drift(sh, cx.t * 0.3, 25, 18)[:2], fov=sh[2])
    acc = None; NS = 3
    for j in range(NS):
        uj = u + (j / NS) * (1 / 30.0) * 0.9
        a = 2 * math.pi * REAL_REVS * uj / BAR + A0
        off = REAL_REVS * CIRC * uj / BAR
        ms = cached('track', track_static) + sleepers(off) + backdrop(off) + loco(a, 'boiler')
        fr = rend(ms, cam)
        acc = fr.col if acc is None else acc + fr.col
        if j == 0: fr0 = fr
    fr0.col = acc / NS
    bg_dots(fr0, cx.t)
    # 칙: 한 마디에 52번(1초에 19번) → 연기 줄기
    dt = BAR / (4 * REAL_REVS)
    k1 = math.floor(u / dt)
    births = [(k1 - j) * dt for j in range(0, 22)]
    puffs(fr0, births, u, REAL_REVS * CIRC / BAR, n_each=16, life=0.75, scale=0.9)
    # 불·뜨거운 기체(관 속)
    hot_gas(fr0, cx.t * 2.5, n=70)
    img = fr0.col
    a_ = accent(cx)
    bi = bidx(cx) % 4
    keys = [(XCH, 4100, 0), (XC, YA, ZC), (XM, YA, ZW + 120), (-300, 1800, -200)]
    if a_ > 0.12:
        x, y = P2(cam, keys[bi]); star(img, x, y, 3 + 7 * a_); burst(img, x, y, 1 - a_, n=8, r0=5, r1=14)
    x, y = P2(cam, (XCH, 4026, 0)); ptext(img, '칙!', x + 24, y - 22, hx('ffffff'), 11, box=True, center=True)
    tag_at(cx, 380)
    return img

def hot_gas(fr, clock, n=90, strong=1.0):
    """화실 불 → 아치 아래로 돌아 → 연관 → 연기실 → 굴뚝. 반환 없음."""
    i = np.arange(n)
    s = (clock * 0.22 * strong + _h(i, 41)) % 1.0
    pts = [(-1200, 1750, -300), (300, 2150, -300), (-700, 2900, -300), (BX0, 2900, -300), (BX1, 2900, -300), (5500, 2600, -250), (XCH, 2900, -150), (XCH, 4000, -100)]
    P = path_pts(pts, s)
    P[:, 1] += (_h(i, 42) - 0.5) * 700 * ((P[:, 0] > BX0) & (P[:, 0] < BX1))
    P[:, 2] += (_h(i, 43) - 0.5) * 300
    col = np.where((s < 0.35)[:, None], hx('feae34'), np.where((s < 0.7)[:, None], hx('f77622'), hx('8b9bb4')))
    points(fr, P * US, col, 2)

def flames(img, cam, t, k_flare):
    """불통 속 불꽃(2D, 장면 위)."""
    for j in range(14):
        x0 = FI['x0'] + 150 + j * (FI['x1'] - FI['x0'] - 300) / 13
        hgt = 280 + 260 * abs(math.sin(t * 7.3 + j * 1.9)) + 500 * k_flare
        xa, ya = P2(cam, (x0, FI['y0'] + 140, -500)); xb, yb = P2(cam, (x0 + 60 * math.sin(t * 5 + j), FI['y0'] + 140 + hgt, -500))
        for o, c_ in ((0, hx('f77622')), (1, hx('feae34'))):
            line2(img, xa + o, ya, xb + o, yb, c_)
        put(img, xb, yb, hx('fee761'))

def draw_boiler(cx):
    t = cx.t; B = gbeat(cx); db = B - SEG_B0['boiler']; a_ = accent(cx); bi = bidx(cx)
    # 카메라: 화실에서 연관을 따라 연기실 쪽으로 박마다 한 걸음(돌리)
    i = min(7, int(db)); f = db - i
    sh = cam_lerp(SHOT['boilA'], SHOT['boilB'], ease(sdb(cx) / 7))   # 박마다 한 걸음씩 툭 대신 0~7박 동안 계속 미끄러짐
    cam = Cm(*drift(sh, t, 12, 8)[:2], fov=sh[2])
    a = crank_a(cx)
    fr = base_frame(cx, cam, a, cut='boiler')
    hot_gas(fr, t * 0.8 + db * 0.1, n=120, strong=1.0 + 0.6 * a_)
    # 물 속 거품: 관 둘레에서 위로
    nb = 90; ii = np.arange(nb)
    sb = (t * 0.6 + _h(ii, 51)) % 1.0
    x = BX0 + 150 + (BX1 - BX0 - 300) * _h(ii, 52)
    y = 2100 + (YWL - 2100) * sb
    z = -150 - 600 * _h(ii, 53)
    pres = min(1.0, max(0.0, (db - 3) / 4))
    keep = _h(ii, 54) < 0.3 + 0.7 * pres
    points(fr, np.stack([x, y, z], 1)[keep] * US, hx('c8eeff'), 2)
    # 증기 공간 알갱이(돔으로 모임)
    ns = 40; jj = np.arange(ns); ss = (t * 0.4 + _h(jj, 55)) % 1.0
    xs = BX0 + (XDOME - BX0) * _h(jj, 56) * (1 - ss) + XDOME * ss * 0 + (XDOME - (XDOME - BX0) * _h(jj, 56)) * ss
    ys = YWL + 60 + (3600 - YWL) * ss * pres
    points(fr, np.stack([xs, ys, np.full(ns, -300)], 1) * US, hx('ffffff'), 1)
    img = fr.col
    flames(img, cam, t, a_ if db < 4 else 0.3 * a_)
    # 박 강세: 첫 마디 = 불꽃 확 + 석탄 한 삽, 둘째 마디 = 압력계 한 칸
    pts = [(-200, FI['y0'] + 200, -400), (400, FI['y0'] + 400, -400), (BX0 + 100, 2900, -300), (BX0 + 900, 2700, -300),
           (2200, 2500, -400), (2800, 2900, -400), (XDOME, 3550, -200), (XDOME, 3750, 0)]
    x, y = P2(cam, pts[min(7, bi)])
    if a_ > 0.12: star(img, x, y, 3 + 7 * a_, hx('fee761') if bi < 4 else hx('86c8f0')); burst(img, x, y, 1 - a_, n=10, r0=5, r1=16, col=hx('f77622') if bi < 4 else hx('ffffff'))
    if db < 4:
        xa, ya = P2(cam, (BX0 + 300, 2950, -300)); xb, yb = P2(cam, (BX0 + 1600, 2950, -300))
        thick_arrow(img, xa, ya - 14, xb, yb - 14, hx('feae34'), 5)
        x, y = P2(cam, (-300, FI['y0'] + 300, -600)); callout(img, '석탄 불', x + 40, y + 46, x, y, hx('feae34'))
    else:
        bar_ = min(15.5, 15.5 * (min(bi, 7) - 3) / 4) if bi >= 4 else 0.0
        bar_ = max(0.0, bar_)
        gauge(img, 204, 352, 26, bar_, 20.0, '압력', hx('86c8f0'), lambda v: f'{v:.1f}bar', red=0.8)
        x, y = P2(cam, (2600, 2400, -500)); callout(img, '물 끓음', x - 30, y + 50, x, y, hx('86c8f0'))
    tag_at(cx, 386)
    return img

STEAM_PATH = [(XDOME, 3820, -60), (XDOME, 3330, -60), (BX1 + 300, 3330, -60), (BX1 + 700, YB - 300, -160),
              (XC - 250, YB - 100, 820), (XC - 50, YV + 190, ZC), (XC, YV, ZC)]
def draw_path(cx):
    t = cx.t; B = gbeat(cx); db = B - SEG_B0['path']; a_ = accent(cx); bi = bidx(cx)
    sh = cam_lerp(SHOT['pathA'], SHOT['pathB'], ease(sdb(cx) / 3))   # 0~3박 동안 천천히
    cam = Cm(*drift(sh, t, 12, 8)[:2], fov=sh[2])
    a = crank_a(cx)
    fr = base_frame(cx, cam, a, cut='boiler')
    open_k = eo(db / 0.4, 2.0)
    n = 80; ii = np.arange(n)
    s = (t * 0.5 + _h(ii, 61)) % 1.0
    front = min(1.0, db / 3.0)
    sel = s < front * open_k + 0.02
    P = path_pts(STEAM_PATH, s[sel]) + (np.stack([_h(ii[sel], 62), _h(ii[sel], 63), _h(ii[sel], 64)], 1) - 0.5) * 120
    points(fr, P * US, hx('ffffff'), 2)
    births, now = chuff_births_slow(cx)
    puffs(fr, births, now, 0.0, n_each=22, life=1.6, scale=0.8)
    img = fr.col
    reach = min(1.0, (db + 0.3) / 3.2) * open_k
    S = path_pts(STEAM_PATH, np.linspace(0, reach, 40))
    Q = [P2(cam, p) for p in S]
    for k in range(len(Q) - 1):
        for o in ((1, 1), (0, 0)):
            line2(img, Q[k][0] + o[0], Q[k][1] + o[1], Q[k + 1][0] + o[0], Q[k + 1][1] + o[1], INK if o[0] else hx('86c8f0'))
    for k in range(0, len(Q) - 3, 3):
        chevrons(img, Q[k][0], Q[k][1], Q[k + 3][0], Q[k + 3][1], t, hx('ffffff'), gap=8, size=3)
    # 레귤레이터 손잡이(운전실 쪽에서 돔 밸브를 연다) — 첫 박 '딸깍'
    x, y = P2(cam, (XDOME, 3650, -100))
    if db < 2: callout(img, '레귤레이터 열림', x + 30, y - 40, x, y, hx('e43b44'))
    else:
        x2, y2 = P2(cam, (XC - 150, YB - 500, 850)); callout(img, '실린더로', x2 + 34, y2 + 40, x2, y2, hx('86c8f0'))
    hd = path_pts(STEAM_PATH, np.array([min(1.0, (bi + 0.6) / 4.0)]))[0]
    x, y = P2(cam, hd)
    if a_ > 0.12: star(img, x, y, 3 + 7 * a_, hx('ffffff')); burst(img, x, y, 1 - a_, n=8, r0=5, r1=14, col=hx('86c8f0'))
    tag_at(cx, 386)
    return img

# ---------- 실린더 단면 ----------
def cyl_section(a):
    """z=ZC 단면 판(자른 쇠 면) + 단면 뒤 증기 채움. 단면 판은 사각형 조각들로 구멍(보어·밸브 통·포트)을 남김."""
    ms = []; d = 14.0
    def R_(x0, x1, y0, y1, mat='cutc', oid=320):
        if x1 - x0 < 1 or y1 - y0 < 1: return
        ms.append(bx(XC + x0, XC + x1, YA + y0, YA + y1, ZC - d, ZC, mat, oid=oid))
    # 실린더 벽 아래·위, 앞 덮개, 뒤 덮개(피스톤 막대 구멍)
    R_(-540, 540, -300, -BORE_R)
    R_(-600, -450, BORE_R, 403); R_(-390, 390, BORE_R, 403); R_(450, 600, BORE_R, 403)
    R_(CYL_IN, 590, -318, BORE_R); R_(-590, -CYL_IN, 50, BORE_R); R_(-590, -CYL_IN, -318, -50)
    # 밸브 통 벽
    yv = YV - YA
    R_(-600, -560, yv - VR, yv + VR); R_(560, 600, yv - VR, yv + VR)
    R_(-600, -550, yv + VR, yv + 200); R_(-500, -40, yv + VR, yv + 200); R_(40, 500, yv + VR, yv + 200); R_(550, 600, yv + VR, yv + 200)
    R_(-600, -560, 403, yv - VR); R_(560, 600, 403, yv - VR)
    return ms

def fills(a):
    """단면 뒤(z 조금 안쪽)에 증기 상태 색 판."""
    f, r, v = chamber_state(a); xp = piston_x(a) - XC
    ms = []
    def F(x0, x1, y0, y1, st, oid):
        if x1 - x0 < 2: return
        mat = {'live': 'live', 'expd': 'expd', 'exh': 'exh', 'comp': 'exh'}[st]
        pat = (lambda Pw: np.where(np.sin(Pw[:, 0] * 0.05 + Pw[:, 1] * 0.08) > 0.4, 0, -1)) if st != 'live' else (lambda Pw: np.where(np.sin(Pw[:, 0] * 0.09 - Pw[:, 1] * 0.06) > 0.6, 1, 0))
        zb = ZC - 20
        ms.append(bx(XC + x0, XC + x1, YA + y0, YA + y1, zb - 4, zb, mat, emit=True, pattern=pat, outline=False, oid=oid))
    F(xp + 70, CYL_IN, -BORE_R, BORE_R, f, 340)
    F(-CYL_IN, xp - 70, -BORE_R, BORE_R, r, 341)
    F(390, 450, BORE_R, 403, f, 342); F(-450, -390, BORE_R, 403, r, 343)
    yv = YV - YA
    F(-352 + v, 352 + v, yv - VR, yv + VR, 'live', 344)                 # 밸브 사이 = 새 증기
    F(488 + v, 560, yv - VR, yv + VR, 'exh', 345); F(-560, -488 + v, yv - VR, yv + VR, 'exh', 346)
    F(-40, 40, yv + VR, yv + 260, 'live', 347)                            # 들어오는 관
    # 피스톤·밸브 머리·밸브 막대: 자른 면 그대로 납작한 조각(단면 앞)
    ms.append(bx(XC + xp - 70, XC + xp + 70, YA - BORE_R + 3, YA + BORE_R - 3, ZC - 12, ZC - 1, 'rod', oid=350))
    ms.append(bx(XC + xp - 70, XC + xp - 55, YA - BORE_R + 3, YA + BORE_R - 3, ZC - 11, ZC, 'tire', oid=351))
    ms.append(bx(XC + xp + 55, XC + xp + 70, YA - BORE_R + 3, YA + BORE_R - 3, ZC - 11, ZC, 'tire', oid=351))
    ms.append(bx(XC - 620, XC + xp - 70, YA - 45, YA + 45, ZC - 12, ZC - 1, 'rod', oid=352))
    for sg in (1, -1):
        x0, x1 = sorted((v + sg * 352, v + sg * 488))
        ms.append(bx(XC + x0, XC + x1, YV - VR + 3, YV + VR - 3, ZC - 12, ZC - 1, 'brass', oid=353))
    ms.append(bx(XC + v - 352, XC + v + 352, YV - 32, YV + 32, ZC - 12, ZC - 1, 'rod', oid=354))
    ms.append(bx(XC - 700, XC + v - 488, YV - 30, YV + 30, ZC - 12, ZC - 1, 'rod', oid=355))
    return ms, (f, r, v)

def draw_valve(cx):
    t = cx.t; B = gbeat(cx); db = B - SEG_B0['valve']; a_ = accent(cx); bi = bidx(cx)
    a = crank_a(cx)
    if db >= 8:
        img = draw_blast(cx, a, db, a_, bi)
        # 같은 구간 안에서 단면 → 블라스트관 장면으로 바뀜: 컷 대신 장면 사이와 같은 확대 넘어가기(0.8초)
        p = (sdb(cx) - 8) * cx.beat / 0.8
        if p < 1 and not cx.state.get('_in_glide'):
            import dp3_core
            cx.state['_in_glide'] = True
            try: prev = cx.ep._scene(cx.seg['t0'] + 8 * cx.beat - 1e-3, cx.fi, cx.state)[0]
            finally: cx.state['_in_glide'] = False
            tg = cx.tag_xy; img = dp3_core.glide_mix(prev, np.asarray(img, float), max(0.0, p)); cx.tag_xy = tg
        return img
    # 카메라: 단면을 정면으로, 박마다 조금씩 다가감(밀어 넣기)
    cam = gcm(drift(SHOT['valve'], t, 6, 4), drift(zoom_shot(SHOT['valve'], 1 - 0.012 * 8), t, 6, 4), sdb(cx) / 8)   # 박마다 툭 대신 0~8박 동안 천천히 밀어 넣기
    sec = cached('csec', lambda: cyl_section(0))
    fl, (f, r, v) = fills(a)
    ms = cached('track', track_static) + sleepers(travel(cx)) + backdrop(travel(cx)) + loco(a, 'sect', far_side=False) + sec + fl
    fr = rend(ms, cam); bg_dots(fr, t)
    img = fr.col
    xp = piston_x(a)
    # 흐름 표시: 들어오는 증기(하늘), 나가는 쓴 증기(회색)
    def port_arrow(xs, live):
        xa, ya = P2(cam, (XC + xs, YV - VR, ZC)); xb, yb = P2(cam, (XC + xs, YA + BORE_R - 10, ZC))
        if live: chevrons(img, xa, ya + 2, xb, yb, t, hx('ffffff'), gap=7, size=3)
        else: chevrons(img, xb, yb, xa, ya + 2, t, hx('8b9bb4'), gap=7, size=3)
    if f == 'live': port_arrow(420, True)
    if r == 'live': port_arrow(-420, True)
    if f == 'exh': port_arrow(420, False)
    if r == 'exh': port_arrow(-420, False)
    for s in (1, -1):   # 배기 출구(위로)
        st = f if s > 0 else r
        if st == 'exh':
            xa, ya = P2(cam, (XC + s * 525, YV + VR, ZC)); xb, yb = P2(cam, (XC + s * 525, YV + 420, ZC))
            chevrons(img, xa, ya, xb, yb, t, hx('c0cbdc'), gap=7, size=3)
    xa, ya = P2(cam, (XC, YV + 420, ZC)); xb, yb = P2(cam, (XC, YV + VR, ZC))
    chevrons(img, xa, ya, xb, yb, t, hx('ffffff'), gap=7, size=3)
    # 피스톤 미는 방향 화살표
    pushing = 'f' if f in ('live', 'expd') else ('r' if r in ('live', 'expd') else None)
    px_, py_ = P2(cam, (xp, YA, ZC))
    if pushing == 'f': thick_arrow(img, px_ + 4, py_ + 50, px_ - 26, py_ + 50, hx('86c8f0'), 6)
    elif pushing == 'r': thick_arrow(img, px_ - 4, py_ + 50, px_ + 26, py_ + 50, hx('b55088'), 6)
    # 이름표
    x, y = P2(cam, (XC + valve_v(a), YV, ZC)); callout(img, '피스톤 밸브', x + 50, y - 34, x, y, hx('e6ba48'))
    x, y = P2(cam, (xp, YA - 120, ZC)); callout(img, '피스톤', x, y + 60, x, y, hx('c0cbdc'))
    # 박 강세: 열리는 포트에 별, 칙 박(짝수)엔 배기 출구에 터짐
    if a_ > 0.12:
        if bi % 2 == 0:
            s = 1 if f == 'exh' else -1
            x, y = P2(cam, (XC + s * 525, YV + 300, ZC)); star(img, x, y, 3 + 7 * a_, hx('ffffff')); burst(img, x, y, 1 - a_, n=10, r0=5, r1=16, col=hx('c0cbdc'))
        else:
            s = 1 if f == 'live' else -1
            x, y = P2(cam, (XC + s * 420, YA + 320, ZC)); star(img, x, y, 3 + 6 * a_, hx('86c8f0'))
    # 아래: 앞·뒤 방 상태 막대
    nm = {'live': ('증기', hx('86c8f0')), 'expd': ('팽창', hx('2f6db8')), 'exh': ('배기', hx('8b9bb4')), 'comp': ('압축', hx('5a6988'))}
    xr_, yr_ = P2(cam, ((XC - CYL_IN + xp - 70) / 2, YA - 150, ZC)); xf_, _ = P2(cam, ((XC + CYL_IN + xp + 70) / 2, YA, ZC))
    ptext(img, '뒤:' + nm[r][0], xr_, yr_, nm[r][1], 11, box=True, center=True)
    ptext(img, '앞:' + nm[f][0], xf_, yr_, nm[f][1], 11, box=True, center=True)
    tag_at(cx, 388)
    return img

def draw_blast(cx, a, db, a_, bi):
    """반전: 칙마다 블라스트관이 쏘는 증기가 연기실 공기를 빨아내 불까지 끌어당김."""
    t = cx.t
    cam = gcm(drift(SHOT['blast'], t, 10, 6), drift(zoom_shot(SHOT['blast'], 0.96), t, 10, 6), (sdb(cx) - 8) / 4)   # 8~12박 천천히
    fr = base_frame(cx, cam, a, cut='boiler')
    q = 4 * cx.mt; frac = q - math.floor(q)
    jet = math.exp(-frac * 3.0)                       # 칙 직후 강함
    # 블라스트 증기 기둥
    n = 160; ii = np.arange(n)
    s = (frac * 1.5 + _h(ii, 71)) % 1.0
    y = 2700 + s * (4500 - 2700); w = 60 + 420 * s
    P = np.stack([XCH + (_h(ii, 72) - 0.5) * w, y, -60 + (_h(ii, 73) - 0.5) * w * 0.5], 1)
    keep = _h(ii, 74) < 0.2 + 0.8 * jet
    cj = np.where((_h(ii, 75) > 0.5)[:, None], hx('ffffff'), hx('c8eeff'))
    points(fr, P[keep] * US, cj[keep], 3, depth=False)
    # 관에서 끌려 나오는 뜨거운 기체: 칙 직후 빨라짐
    hot_gas(fr, t * 0.9 + 1.4 * (math.floor(q) + (1 - math.exp(-frac * 4))) * 0.25, n=110, strong=1.0)
    births, now = chuff_births_slow(cx)
    puffs(fr, births, now, 0.0, n_each=26, life=2.0, scale=0.9)
    img = fr.col
    # 확대경: 화실 불이 칙마다 확 살아남
    icam = Cm(*place((-330.0, 2350.0, 0.0), 0, 14.4775, 4600.0, 240)[:2], fov=place((-330.0, 2350.0, 0.0), 0, 14.4775, 4600.0, 240)[2])
    ifr = rend(cached('track', track_static) + loco(a, 'boiler', far_side=False), icam)
    hot_gas(ifr, t * 0.9 + 1.4 * (math.floor(q) + (1 - math.exp(-frac * 4))) * 0.25, n=60)
    flames(ifr.col, icam, t, 0.25 + 0.95 * jet)
    magnifier(img, ifr.col, 68, 330, 44, None)
    ptext(img, '화실 불', 68, 380, hx('feae34'), 11, box=True, center=True)
    xb_, yb_ = P2(cam, (XCH, 2600, 0)); callout(img, '블라스트관', xb_ + 60, yb_ + 30, xb_, yb_, hx('c0cbdc'))
    xt, yt = P2(cam, (BX1 - 400, 2900, -300)); thick_arrow(img, xt - 36, yt, xt + 6, yt, hx('f77622'), 6)
    ptext(img, '불을 빨아들임', xt - 20, yt + 14, hx('feae34'), 11, box=True, center=True)
    if a_ > 0.12:
        x, y = P2(cam, (XCH, 4100, 0)); star(img, x, y, 3 + 8 * a_, hx('ffffff')); burst(img, x, y, 1 - a_, n=12, r0=6, r1=20, col=hx('c0cbdc'))
    tag_at(cx, 386)
    return img

def draw_drive(cx):
    t = cx.t; B = gbeat(cx); db = B - SEG_B0['drive']; a_ = accent(cx); bi = bidx(cx)
    # 카메라: 실린더에서 바퀴 쪽으로 힘을 따라 박마다 한 칸(첫 마디), 둘째 마디는 밸브 장치를 따라 되돌아감
    i = min(7, int(db)); f = db - i
    keys = [5700, 5200, 4400, 3500, 2900, 3300, 3900, 4500, 5000]
    xk = float(path_smooth(keys, sdb(cx))[0])   # 박마다 툭 대신 힘을 따라 계속 흐름(2박 폭 평균)
    sh = drive_shot(xk)
    cam = Cm(*drift(sh, t, 10, 6)[:2], fov=sh[2])
    a = crank_a(cx)
    names = ['prod', 'xhead', 'conrod', 'pin', 'coup', 'ecc', 'link', 'comb']
    hl = {names[min(7, bi)]: True}
    if bi == 7: hl['radius'] = True
    fr = base_frame(cx, cam, a, cut=None, far=False, hl=hl)
    births, now = chuff_births_slow(cx)
    img = fr.col
    g = gear_points(a)
    pts = [(g['xc'] + PR * 0.5, YA, ZC + 60), (g['xc'], YA, ZC + 80), ((g['xc'] + g['pin'][0]) / 2, (YA + g['pin'][1]) / 2, ZC + 60),
           (g['pin'][0], g['pin'][1], ZC + 60), ((XR + XM) / 2 + R_CR * math.cos(a), YA - R_CR * math.sin(a), 880),
           ((g['rc'][0] + g['tail'][0]) / 2, (g['rc'][1] + g['tail'][1]) / 2, ZC + 130), (XL, YL, ZC + 150), (g['xt'], (Y_CLT + Y_CLB) / 2, ZC + 130)]
    x, y = P2(cam, pts[min(7, bi)])
    if a_ > 0.12: star(img, x, y, 3 + 7 * a_); burst(img, x, y, 1 - a_, n=10, r0=5, r1=16, col=hx('63c74d') if bi < 4 else hx('feae34'))
    # 회전 화살표(주동륜)
    cxp, cyp = P2(cam, (XM, YA, ZW + 200)); rr = R_W * US * cam.H / 2 / (cam.ortho if cam.ortho else 1) * 0 + 0
    sc_ = (cam.H / 2) / cam.ortho * US
    rr = R_W * sc_ * 1.08
    pts2 = [(cxp + rr * math.cos(-a + q), cyp - rr * math.sin(-a + q) * 0.97) for q in np.linspace(0, -1.3, 14)]
    for k in range(len(pts2) - 1): line2(img, *pts2[k], *pts2[k + 1], hx('ffd23c'))
    arrow2(img, *pts2[-2], *pts2[-1], hx('ffd23c'), 5, 1)
    if db < 4:
        xp_, yp_ = P2(cam, (g['xc'] + 300, YA, ZC + 60))
        d = -math.sin(a)
        thick_arrow(img, xp_, yp_ - 30, xp_ + (-22 if d < 0 else 22), yp_ - 30, hx('ffffff'), 5)
    tag_at(cx, 386)
    return img

def dial(img, x, y, ang, col, label, hot):
    r = 16
    img[y - r - 3:y + r + 4, x - r - 3:x + r + 4] = INK
    img[y - r - 2:y + r + 3, x - r - 2:x + r + 3] = hx('181425')
    circle2(img, x, y, r, hx('3a4466'), 2)
    px_, py_ = x + r * 0.8 * math.cos(ang), y + r * 0.8 * math.sin(ang)
    line2(img, x, y, px_, py_, col); line2(img, x + 1, y, px_ + 1, py_, col)
    img[int(py_) - 2:int(py_) + 3, int(px_) - 2:int(px_) + 3] = hx('fee761') if hot else col
    img[y - 1:y + 2, x - 1:x + 2] = WHT
    ptext(img, label, x, y + r + 6, col, 11, box=False, center=True)

def draw_two(cx):
    t = cx.t; B = gbeat(cx); db = B - SEG_B0['two']; a_ = accent(cx); bi = bidx(cx)
    # 첫 박에 보일러·운전실을 '쿵' 들어 올려 양쪽 실린더를 보여 줌, 끝 2박 동안 다시 내려놓음
    if db < 1: lift = 4200 * eo(db / 0.35, 2.5)
    elif db < 6: lift = 4200
    else: lift = 4200 * (1 - eo((db - 6) / 1.6, 2.0))
    sh = SHOT['two']
    cam = Cm(*drift(sh, t, 15, 10)[:2], fov=sh[2] * (1 - 0.03 * eo(min(1, db / 4))))
    a = crank_a(cx)
    fr = base_frame(cx, cam, a, cut=None, far=True, lift=lift)
    births, now = chuff_births_slow(cx)
    puffs(fr, births, now, 0.0, lift=lift, n_each=24, life=1.6, scale=0.9)
    img = fr.col
    # 양쪽 크랭크 위치 다이얼(시계 방향 그림: 화면 각도 = 크랭크각)
    q = 4 * cx.mt; which = int(math.floor(q + 1e-6)) % 4
    near_hot = which in (0, 2)
    dial(img, 70, 352, a, hx('86c8f0'), '오른쪽', near_hot and a_ > 0.12)
    dial(img, 200, 352, a - math.pi / 2, hx('f6757a'), '왼쪽', (not near_hot) and a_ > 0.12)
    ptext(img, '90°', 135, 345, hx('fee761'), 11, box=True, center=True)
    # 칙 할 때 그쪽 실린더에 별
    pz = ZC if near_hot else -ZC
    x, y = P2(cam, (XC, YA + 200, pz))
    if a_ > 0.12: star(img, x, y, 3 + 7 * a_, hx('ffffff')); burst(img, x, y, 1 - a_, n=10, r0=5, r1=15, col=hx('c0cbdc'))
    if 1 <= db < 6:
        x, y = P2(cam, (XC, YA + 300, ZC)); callout(img, '오른쪽 실린더', x + 30, y + 40 if y < 330 else y - 30, x, y, hx('86c8f0'))
        x, y = P2(cam, (XC, YA + 300, -ZC)); callout(img, '왼쪽 실린더', x - 10, y - 34, x, y, hx('f6757a'))
    # 칙 카운터: 1바퀴에 4번
    nchuff = (which + 1)
    for k in range(4):
        cx0 = 104 + k * 16
        img[395 - 8:395 + 8, cx0 - 6:cx0 + 7] = INK
        img[395 - 7:395 + 7, cx0 - 5:cx0 + 6] = hx('ffffff') if k < nchuff else hx('262b44')
    tag_at(cx, 176, 135)
    return img

def draw_loop(cx):
    """끝 마디: 첫 장면과 같은 구도, 느리게(구독 판 뒤에서 차분히)."""
    t = cx.t; a_ = accent(cx)
    sh = SHOT['open']
    cam = Cm(*drift(sh, t * 0.3, 25, 18)[:2], fov=sh[2])
    a = crank_a(cx)
    fr = base_frame(cx, cam, a, cut='boiler')
    births, now = chuff_births_slow(cx)
    puffs(fr, births, now, 0.0, n_each=24, life=1.8, scale=1.0)
    hot_gas(fr, t * 0.8, n=70)
    img = fr.col
    if a_ > 0.12:
        x, y = P2(cam, (XCH, 4100, 0)); star(img, x, y, 2 + 6 * a_, hx('ffffff'))
    tag_at(cx, 380)
    return img

DRAW = {'real': draw_real, 'boiler': draw_boiler, 'path': draw_path, 'valve': draw_valve, 'drive': draw_drive, 'two': draw_two, 'loop': draw_loop}

def draw3(cx):
    return DRAW[cx.seg['id']](cx)
