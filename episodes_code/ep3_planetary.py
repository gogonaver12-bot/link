"""자동변속기 유성기어 편(2세대, 3D 도트). 단위 1 = 1mm. 축 = z(앞 +z = 엔진 쪽), 정면에서 보면 기어 얼굴.
실제 비율 근거
  유성기어 한 벌: 태양 30T, 유성 18T x 4개, 링 66T, 모듈 1.75mm(그림 가정: 승용 자동변속기 유성기어 모듈은 대략 1.25~2)
    조립 조건 Zr = Zs + 2Zp → 66 = 30 + 36, 4개 등간격 조건 (Zs + Zr)/4 = 24 (정수) 둘 다 맞음
    피치 지름: 태양 52.5, 유성 31.5, 링 115.5mm, 캐리어 반지름 42mm
  윌리스 식: (ws - wc)/(wr - wc) = -Zr/Zs  (https://ingmec.ual.es/tmm/_sources/L08_02_planetary_gears.md)
    링 고정·태양 입력·캐리어 출력 = 1 + Zr/Zs = 3.2,  둘 묶음 = 1.0,  캐리어 고정 = -Zr/Zs = -2.2
  토크 컨버터 지름 약 260mm(그림), 밴드 브레이크·다판 클러치·밸브 보디는 단순화.
  ZF 8HP: 유성기어 4세트 + 클러치/브레이크 5개로 8단 + 후진(기어마다 3개 잠김).
노래: beats/f-planetary 120bpm 14마디(28초). 한 사이클 = 태양 0.8바퀴(1단에서 캐리어 1/4바퀴라 그림이 그대로 반복).
  slow=2 → 사이클 4박(2초) = 1/83 속도."""
import numpy as np, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import *
from PIL import Image, ImageDraw, ImageFont

ENGINE3 = True
SCENE_Y = 120
BEAT = 0.5
ZS, ZP, ZR, NPL = 30, 18, 66, 4
MOD = 1.75
IN_RPM = 2000
CYC_TURNS = 0.8                                  # 한 사이클 = 태양 0.8바퀴
REAL_PERIOD = CYC_TURNS * 60 / IN_RPM            # 0.024초
CYCLE_BEATS = 2
SLOW_REAL = REAL_PERIOD / (CYCLE_BEATS * BEAT)
LOOP_MODE = 'cycle'
NEXT_TEXT = '다음 원리: 증기기관차는 어떻게 바퀴를 굴릴까?'

TC = {'sun': (214, 140, 20), 'pl': (110, 110, 150), 'car': (50, 150, 70), 'ring': (90, 100, 140), 'held': (200, 50, 60),
      'cl': (150, 70, 190), 'oil': (30, 130, 190), 'tc': (40, 110, 200)}
SEGMENTS = [
    dict(id='real', bars=1, slow=SLOW_REAL, label='실제 속도', sub='2,000rpm · 자동변속기 유성기어',
         caps=[(0, '1초에 33바퀴!', '기어는 누가 바꿔?', 'Sun gear: 33 turns a second. Who shifts?')]),
    dict(id='parts', bars=2, slow=2, sub='2,000rpm을 느리게 · 앞판 떼어 냄',
         caps=[(0, '가운데 태양 기어,', '둘레엔 유성 기어 4개', 'A sun gear, four planets around it'),
               (4, '유성은 캐리어에 꽂혀', '링 기어 안을 돈다', 'Planets ride a carrier inside a ring')],
         tags=[(0, 2, '태양 기어 30T|SUN GEAR', TC['sun']), (2, 4, '유성 기어 18T x4|PLANET GEARS', TC['pl']),
               (4, 6, '캐리어|PLANET CARRIER', TC['car']), (6, 8, '링 기어 66T|RING GEAR', TC['ring'])]),
    dict(id='low', bars=2, slow=2, sub='1단 · 링 고정 · 태양 입력 · 캐리어 출력',
         caps=[(0, '밴드가 링을 꽉 잡으면', '캐리어가 느리게 돈다', 'Hold the ring: the carrier turns slowly'),
               (4, '1 + 66÷30 = 3.2', '느린 대신 힘 3.2배', '1 + R/S = 3.2: slower, 3.2x torque')],
         tags=[(0, 4, '밴드 브레이크|BAND BRAKE', TC['held']), (4, 8, '1단 3.2 : 1|LOW GEAR', TC['sun'])]),
    dict(id='direct', bars=2, slow=2, sub='단면 · 클러치가 태양과 캐리어를 묶음',
         caps=[(0, '클러치로 둘을 묶으면', '통째로 한 덩어리', 'Lock two members: it turns as one'),
               (4, '1바퀴 넣으면 1바퀴', '직결 1 : 1', 'Direct drive, 1 : 1')],
         tags=[(0, 4, '다판 클러치|MULTI-PLATE CLUTCH', TC['cl']), (4, 8, '직결 1 : 1|DIRECT DRIVE', TC['car'])]),
    dict(id='reverse', bars=2, slow=2, sub='캐리어 고정 · 태양 입력 · 링 출력',
         caps=[(0, '반전! 캐리어를 잡으면', '링이 거꾸로 돈다', 'Twist: hold the carrier, the ring reverses'),
               (4, '-66÷30 = -2.2', '이게 후진 기어', '-R/S = -2.2: that is reverse')],
         tags=[(0, 4, '캐리어 고정|CARRIER HELD', TC['held']), (4, 8, '후진 -2.2 : 1|REVERSE', TC['held'])]),
    dict(id='shift', bars=2, slow=2, sub='밸브 보디 · 기름 압력으로 변속',
         caps=[(0, 'TCU가 밸브를 열면', '기름이 피스톤을 민다', 'The TCU opens valves, oil pushes pistons'),
               (4, '하나 풀고 하나 잡고', '밟은 채로 변속!', 'Release one, apply one: no lifting')],
         tags=[(0, 4, '밸브 보디|VALVE BODY', TC['oil']), (4, 8, '변속: 밴드 풀고 클러치|SHIFT 1 → 2', TC['cl'])]),
    dict(id='tc', bars=1, slow=2, sub='단면 · 엔진과 변속기 사이',
         caps=[(0, '엔진과는 기름으로 연결', '토크 컨버터', 'Engine couples through oil'),
               (2, '그래서 신호 대기에도', '시동이 안 꺼진다', 'So it can idle at a red light')],
         tags=[(0, 4, '토크 컨버터|TORQUE CONVERTER', TC['tc'])]),
    dict(id='eight', bars=1, slow=2, label='ZF 8HP', sub='유성기어 4세트 · 클러치/브레이크 5개',
         caps=[(0, '유성 기어 4세트로', '8단 + 후진!', '4 gearsets: 8 speeds + reverse'),
               (2, '변속은 결국', '무엇을 잡느냐!', 'Shifting = choosing what to hold')]),
    dict(id='end', bars=1, slow=2, label='자동변속기 유성기어', sub='태양 · 유성 · 캐리어 · 링'),
]
SFX = {
    'real': [(0.0, 'tick', 0.4)],
    'parts': [(0.0, 'whoosh', 0.5), (0.25, 'click', 0.6), (0.5, 'click', 0.6), (0.75, 'click', 0.6)],
    'low': [(0.0, 'clunk', 1.0), (0.02, 'hiss', 0.7), (0.25, 'tick', 0.5), (0.5, 'tick', 0.6), (0.75, 'tick', 0.5)],
    'direct': [(0.0, 'hiss', 0.9), (0.02, 'clunk', 0.9), (0.25, 'buzz', 0.35), (0.5, 'tick', 0.6), (0.75, 'buzz', 0.35)],
    'reverse': [(0.0, 'whoosh', 0.7), (0.25, 'click', 0.6), (0.5, 'whoosh', 0.5), (0.75, 'click', 0.6)],
    'shift': [(0.0, 'click', 0.9), (0.25, 'hiss', 0.5), (0.5, 'click', 0.6), (0.75, 'hiss', 0.5)],
    'tc': [(0.0, 'whoosh', 0.8), (0.25, 'hiss', 0.6), (0.5, 'whoosh', 0.6), (0.75, 'hiss', 0.6)],
    'eight': [(k / 8, 'click', 0.6) for k in range(8)] + [(0.0, 'clunk', 0.7)],
    'end': [(0.0, 'whoosh', 0.4), (0.25, 'click', 0.6), (0.5, 'click', 0.6)],
}

# =====================================================================
# 재료
# =====================================================================
M = dict(MATS)
M.update({
    'gear':  ramp('181425', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff'),
    'gearw': ramp('262b44', '5a6988', '8b9bb4', 'c0cbdc', 'dfe6f0', 'ffffff'),
    'hot':   ramp('733e39', 'be4a2f', 'f77622', 'feae34', 'fee761', 'ffffff'),    # 입력(주황)
    'outg':  ramp('193c3e', '265c42', '3e8948', '63c74d', 'a8f0a0', 'ffffff'),    # 출력(초록)
    'held':  ramp('3e2731', '733e39', 'a22633', 'e43b44', 'f6757a', 'ffb49a'),    # 고정(빨강)
    'band':  ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),
    'fric':  ramp('3e2731', '5a3a3a', '733e39', 'b86f50', 'e4a672', 'ead4aa'),    # 마찰판
    'clhot': ramp('3e2731', '68386c', 'b55088', 'f6757a', 'e8b796', 'ffffff'),    # 잠긴 클러치
    'shaft': ramp('181425', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff'),
    'case':  ramp('262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'dfe6f0'),
    'vb':    ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),    # 밸브 보디(주물)
    'tcs':   ramp('124e89', '2f6db8', '0099db', '2ce8f5', '86c8f0', 'ffffff'),    # 토크 컨버터 임펠러
    'tct':   ramp('193c3e', '265c42', '3e8948', '63c74d', 'a8f0a0', 'ffffff'),    # 터빈
    'mat':   ramp('080b18', '0e1326', '141b34', '1a2442', '222e54', '2e3c6a'),
    'stand': ramp('3e2731', '733e39', 'a22633', 'e43b44', 'f6757a', 'ffb49a'),
    # 단면 색(4번째 칸)
    'capg':  ramp('181425', '262b44', '3a4466', '8b9bb4', 'c0cbdc', 'ffffff'),
    'caph':  ramp('3e2731', '733e39', 'be4a2f', 'f77622', 'feae34', 'ffffff'),
    'capo':  ramp('193c3e', '265c42', '3e8948', '63c74d', 'a8f0a0', 'ffffff'),
    'capr':  ramp('3e2731', '733e39', 'a22633', 'e43b44', 'f6757a', 'ffffff'),
    'capk':  ramp('3e2731', '68386c', 'b55088', 'f6757a', 'e8b796', 'ffffff'),
    'capd':  ramp('181425', '262b44', '262b44', '3a4466', '5a6988', '8b9bb4'),
    'capf':  ramp('3e2731', '5a3a3a', '733e39', 'd77643', 'e4a672', 'ead4aa'),
    'capb':  ramp('124e89', '124e89', '2f6db8', '0099db', '86c8f0', 'ffffff'),
})
M['_shiny'] = set(MATS['_shiny']) | {'gear', 'gearw', 'hot', 'outg', 'held', 'shaft', 'case', 'tcs'}
CAP_OF = {'gear': 'capg', 'gearw': 'capg', 'hot': 'caph', 'outg': 'capo', 'held': 'capr', 'band': 'capd', 'fric': 'capf',
          'clhot': 'capk', 'shaft': 'capg', 'case': 'capd', 'vb': 'capd', 'tcs': 'capb', 'tct': 'capo', 'steel': 'capg', 'dark': 'capd'}

# =====================================================================
# 치수(mm)
# =====================================================================
def rp(z): return MOD * z / 2
A_PL = rp(ZS) + rp(ZP)            # 42.0
FW = 22.0                          # 기어 폭
R_RING_O = 68.0                    # 링(=밴드 드럼) 바깥 반지름
R_CAR = 50.0
CAR_Z = (-15.0, -12.0)
CL_Z0, CL_Z1 = -44.0, -18.0        # 클러치 판 구역
DRUM = (46.0, 50.0, -54.0, -13.0)  # 클러치 드럼: 안·바깥 반지름, z0, z1
VB_Y = -114.0                      # 밸브 보디 가운데 높이
FLOOR = -130.0
ZTC = 178.0                        # 토크 컨버터 가운데 z
PS, PP, PR = 2 * math.pi / ZS, 2 * math.pi / ZP, 2 * math.pi / ZR

# =====================================================================
# 운동: 윌리스 식 + 톱니 물림 위상
# =====================================================================
def kin(mode, tin):
    """입력(태양) tin 바퀴 → (태양각, 캐리어각) 라디안. 링은 물림에서 나옴."""
    s = 2 * math.pi * tin
    if mode == 'low': return s, s * ZS / (ZS + ZR)
    if mode == 'direct': return s, s
    if mode == 'rev': return s, 0.0
    if mode == 'ring_in':        # (8단 장면용) 태양 고정, 링 입력
        return 0.0, s * ZR / (ZS + ZR)
    return s, s * ZS / (ZS + ZR)

def mesh_angles(th_s, th_c):
    """태양·캐리어 각 → 유성 4개의 (중심각, 자전각)과 링 각. 모든 물림이 톱니-홈으로 맞음."""
    pl = []
    for k in range(NPL):
        phi = th_c + k * 2 * math.pi / NPL
        n_s = (phi - th_s) / PS
        th_p = phi + math.pi - PP * (0.5 - n_s)
        pl.append((phi, th_p))
    phi0, thp0 = pl[0]
    n2 = (phi0 - thp0) / PP
    th_r = phi0 - PR * n2
    return pl, th_r

TH_R0 = mesh_angles(0.0, 0.0)[1]

# =====================================================================
# 도형 도우미(축 z)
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

def tubez(ro, ri, z0, z1, n, mat, **kw):
    return ring(circle_pts(ro, n), circle_pts(ri, n), z0, z1, mat, **kw)

def cylz(r, z0, z1, n, mat, **kw):
    m = lathe([(r, 0.0), (r, 1.0)], n, mat, **kw)
    V = m.V.copy(); m.V = np.c_[V[:, 0], -V[:, 2], z0 + V[:, 1] * (z1 - z0)]
    return m

def lathe_z(profile, n, mat, **kw):
    """profile (r, z) 를 z축 둘레로."""
    m = lathe(profile, n, mat, close=False, **kw)
    V = m.V.copy(); m.V = np.c_[V[:, 0], -V[:, 2], V[:, 1]]
    return m

_cache = {}
def cached(key, fn):
    if key not in _cache: _cache[key] = fn()
    return _cache[key]

def gear_local(z, r_bore, z0, z1):
    r = rp(z); O = tooth_outline(z, r - 1.25 * MOD, r + MOD)
    return ring(O, circ_like(O, r_bore), z0, z1, 'gear')

def ring_local():
    r = rp(ZR); I = tooth_outline(ZR, r - MOD, r + 1.25 * MOD)
    ms = [ring(circ_like(I, R_RING_O), I, -FW / 2, FW / 2, 'gear')]
    return ms

def ang_pat(cx_, cy_, theta, n, width=0.16, rmin=0.0, val=-2):
    def pat(Pw):
        a = np.arctan2(Pw[:, 1] - cy_, Pw[:, 0] - cx_) - theta
        f = (a * n / (2 * math.pi)) % 1.0
        r = np.hypot(Pw[:, 1] - cy_, Pw[:, 0] - cx_)
        return np.where((f < width) & (r > rmin), val, 0)
    return pat

def place(m, M_, mat=None, oid=None, pattern=None, clip=None):
    m2 = m.xf(M_)
    if mat is not None: m2.mat = mat
    if oid is not None: m2.oid = oid
    if pattern is not None: m2.pattern = pattern
    if clip is not None:
        m2.clip = clip; m2.cap = CAP_OF.get(m2.mat, 'capg')
    return m2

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
    ms = [box(1600, 900, 8, 'wall', pattern=wallp, outline=False, oid=901).xf(T(0, 200, -300))]
    ms.append(box(1600, 8, 1100, 'mat', pattern=matp, outline=False, oid=900).xf(T(0, FLOOR - 4, 200)))
    for i, x in enumerate((-330, -110, 110, 330)):
        ms.append(box(150, 190, 2, 'win', emit=True, pattern=lambda Pw: city(Pw / 60.0), oid=910 + i, outline=False).xf(T(x, 170, -295)))
        for dx in (-78, 78):
            ms.append(box(7, 204, 6, 'trim', oid=930 + i).xf(T(x + dx, 170, -294)))
        ms.append(box(166, 8, 10, 'trim', oid=950 + i).xf(T(x, 72, -292)))
    m = cyl(1.0, 0.4, 28, 'mat', outline=False, oid=899, pattern=lambda Pw: np.full(len(Pw), -3))
    ms.append(m.xf(chain(T(0, FLOOR + 0.5, 0), Sc(130, 1, 70))))
    return ms

def valve_body():
    """밸브 보디(주물 덩어리) + 오일 팬. 앞면은 2D로 통로·스풀을 그림."""
    ms = [box(200, 26, 50, 'vb', oid=70).xf(T(0, VB_Y, -4))]
    ms.append(box(214, 8, 64, 'case', oid=71).xf(T(0, VB_Y - 13, -4)))
    for x in (-80, -40, 0, 40, 80):
        ms.append(cylz(3.2, 21, 24, 8, 'steel', oid=72).xf(T(x, VB_Y + 7, 0)))
    return ms

def band_meshes(apply_k, mat='band', clip=None):
    """밴드 브레이크: 링 드럼을 감는 강철 띠(아래 틈에 앵커·서보). apply_k 0 풀림 → 1 꽉."""
    ri = R_RING_O + 2.4 * (1 - apply_k) + 0.3
    ro = ri + 3.0
    a0, a1 = math.radians(-68), math.radians(248)
    A = np.linspace(a0, a1, 44)
    poly = [(ro * math.cos(a), ro * math.sin(a)) for a in A] + [(ri * math.cos(a), ri * math.sin(a)) for a in A[::-1]]
    m = extrude(poly, 18.0, mat, oid=80)
    if clip is not None: m.clip = clip; m.cap = CAP_OF.get(mat, 'capd')
    ms = [m]
    # 앵커(왼쪽 아래)·서보 피스톤(오른쪽 아래)
    ex, ey = ro * math.cos(a1), ro * math.sin(a1)
    ms.append(box(12, 22, 18, 'dark', oid=81).xf(T(ex - 2, ey - 14, 0)))
    sx, sy = ro * math.cos(a0), ro * math.sin(a0)
    ms.append(box(10, 8, 16, mat, oid=80).xf(T(sx + 3, sy - 2, 0)))
    ms.append(cylz(3.0, -8, 8, 8, 'steel', oid=82).xf(chain(T(sx + 6, sy - 10 + 3 * apply_k, 0), Rx(math.pi / 2))))
    ms.append(box(24, 22, 26, 'case', oid=83).xf(T(sx + 8, VB_Y + 24, 0)))
    for mm in ms[1:]:
        if clip is not None: mm.clip = clip; mm.cap = CAP_OF.get(mm.mat, 'capd')
    return ms

def clutch_meshes(apply_k, th_drum, th_hub, mat_f='fric', clip=None, drum_mat='case', hub_mat='shaft'):
    """다판 클러치(캐리어 뒤): 드럼(캐리어와 한 몸) 안에 마찰판(허브=태양 축)과 강철판이 번갈아. 피스톤이 앞으로 밀면 잠김."""
    ms = []
    gap = 1.4 * (1 - apply_k)
    di, do_, dz0, dz1 = DRUM
    ms.append(place(tubez(do_, di, dz0, dz1, 40, drum_mat), np.eye(4), drum_mat, 90, ang_pat(0, 0, th_drum, 8, 0.1), clip))
    ms.append(place(tubez(do_, 14.0, dz0, dz0 + 4, 40, drum_mat), np.eye(4), drum_mat, 90, None, clip))
    # 피스톤
    pz = dz0 + 4 + (1 - apply_k) * 0.0
    ms.append(place(tubez(di - 0.5, 22.0, pz, pz + 5, 32, 'dark'), np.eye(4), 'dark', 91, None, clip))
    # 판: 강철(드럼 스플라인, 바깥) / 마찰(허브 스플라인, 안)
    z = pz + 5 + gap
    for k in range(9):
        if k % 2 == 0:
            m = tubez(di - 0.3, 28.0, z, z + 2.0, 36, 'steel'); mt = 'steel'; o = 92
        else:
            m = tubez(di - 3.5, 22.5, z, z + 2.4, 36, mat_f); mt = mat_f; o = 93
        ms.append(place(m, np.eye(4), mt, o, None, clip))
        z += (2.0 if k % 2 == 0 else 2.4) + gap
    # 허브(태양 축)
    ms.append(place(tubez(22.5, 11.0, CL_Z0 + 2, CL_Z1 - 4, 24, hub_mat), np.eye(4), hub_mat, 94, ang_pat(0, 0, th_hub, 6, 0.15), clip))
    return ms

def planet_set(th_s, th_c, roles, clip=None, cl_apply=0.0, show_clutch=True, oid0=20, scale=1.0, zoff=0.0, shafts=True, front_z=FW / 2 + 7, xo=0.0, yo=0.0):
    """유성기어 한 벌. roles: {'sun','pl','car','ring'} → 재료 이름."""
    pl, th_r = mesh_angles(th_s, th_c)
    S = chain(T(xo, yo, zoff), Sc(scale))
    ms = []
    sun = cached(('g', ZS), lambda: gear_local(ZS, 11.0, -FW / 2, FW / 2))
    ms.append(place(sun, chain(S, Rz(th_s)), roles['sun'], oid0, ang_pat(xo, yo, th_s, 3, 0.1, 14 * scale, -1), clip))
    plm = cached(('g', ZP), lambda: gear_local(ZP, 5.5, -FW / 2 + 0.5, FW / 2 - 0.5))
    for k, (phi, thp) in enumerate(pl):
        cx_, cy_ = xo + A_PL * math.cos(phi) * scale, yo + A_PL * math.sin(phi) * scale
        ms.append(place(plm, chain(S, T(A_PL * math.cos(phi), A_PL * math.sin(phi), 0), Rz(thp)), roles['pl'], oid0 + 1 + k,
                        ang_pat(cx_, cy_, thp, 2, 0.12, 7 * scale, -1), clip))
        pin = cylz(5.2, CAR_Z[1], FW / 2 + 2.5, 10, roles['car'])
        ms.append(place(pin, chain(S, T(A_PL * math.cos(phi), A_PL * math.sin(phi), 0)), roles['car'], oid0 + 6, None, clip))
        cap = cylz(7.5, FW / 2 + 0.6, FW / 2 + 2.6, 12, roles['car'])
        ms.append(place(cap, chain(S, T(A_PL * math.cos(phi), A_PL * math.sin(phi), 0)), roles['car'], oid0 + 6, None, clip))
    rg = cached('ring', ring_local)
    for m in rg:
        ms.append(place(m, chain(S, Rz(th_r)), roles['ring'], oid0 + 7, ang_pat(xo, yo, th_r, 8, 0.05, 62 * scale, -1), clip))
    # 캐리어 뒤판(앞판은 잘라 냄) + 등
    cp = cached('carp', lambda: tubez(R_CAR, 13.0, CAR_Z[0], CAR_Z[1], 48, 'gear'))
    ms.append(place(cp, chain(S, Rz(th_c)), roles['car'], oid0 + 8, ang_pat(xo, yo, th_c, 4, 0.1, 18 * scale, -1), clip))
    if shafts:
        sh = cylz(10.8, CL_Z0 + 2, front_z, 16, 'shaft')
        ms.append(place(sh, chain(S, Rz(th_s)), roles['sun'] if roles['sun'] != 'gear' else 'shaft', oid0 + 9, ang_pat(0, 0, th_s, 6, 0.15, 0, -2), clip))
        osh = cylz(14.0, -110, DRUM[2], 16, 'shaft')
        ms.append(place(osh, chain(S, Rz(th_c)), roles['car'] if roles['car'] != 'gear' else 'shaft', oid0 + 10, ang_pat(0, 0, th_c, 6, 0.15, 0, -2), clip))
    if show_clutch:
        mf = 'clhot' if cl_apply > 0.5 else 'fric'
        ms += clutch_meshes(cl_apply, th_c, th_s, mf, clip, 'case' if roles['car'] == 'gear' else roles['car'], 'shaft' if roles['sun'] == 'gear' else roles['sun'])
    return ms, pl, th_r

def tc_meshes(th_imp, th_tur, clip):
    """토크 컨버터 단면: 뒤 반쪽 임펠러(엔진과 한 몸, 커버로 연결), 앞 반쪽 터빈(변속기 입력축), 안쪽 스테이터."""
    rc, R, t = 86.0, 36.0, 3.0
    def half(a0, a1, mat, oid, n=14):
        A = np.linspace(a0, a1, n)
        outer = [(rc + (R + t) * math.cos(a), ZTC + (R + t) * math.sin(a)) for a in A]
        inner = [(rc + R * math.cos(a), ZTC + R * math.sin(a)) for a in A[::-1]]
        prof = outer + inner + [outer[0]]
        return lathe_z(prof, 40, mat, oid=oid, clip=clip, cap=CAP_OF[mat])
    ms = [half(math.pi, 2 * math.pi, 'tcs', 100), half(0.0, math.pi, 'tct', 101)]
    # 커버(앞쪽 엔진 쪽 판 + 바깥 둘레) — 임펠러와 한 몸
    cov = [(16.0, ZTC + 56.0), (128.0, ZTC + 56.0), (132.0, ZTC + 52.0), (132.0, ZTC - 2.0), (rc + R + t, ZTC - 2.0),
           (rc + R + t, ZTC + 1.0), (129.0, ZTC + 1.0), (129.0, ZTC + 52.0), (126.0, ZTC + 53.0), (16.0, ZTC + 53.0), (16.0, ZTC + 56.0)]
    ms.append(lathe_z(cov, 40, 'tcs', oid=102, clip=clip, cap='capb'))
    # 터빈 허브 → 입력축
    hub = [(11.0, ZTC - 6.0), (rc - R, ZTC - 6.0), (rc - R, ZTC + 2.0), (11.0, ZTC + 2.0), (11.0, ZTC - 6.0)]
    ms.append(lathe_z(hub, 24, 'tct', oid=103, clip=clip, cap='capo'))
    # 스테이터(노랑, 원웨이 클러치 위)
    st = [(rc - R + 4, ZTC - 10.0), (rc - R + 13, ZTC - 10.0), (rc - R + 13, ZTC + 10.0), (rc - R + 4, ZTC + 10.0), (rc - R + 4, ZTC - 10.0)]
    ms.append(lathe_z(st, 24, 'yellow', oid=104, clip=clip, cap='caph'))
    # 플렉스 플레이트(엔진 크랭크)
    ms.append(cylz(134, ZTC + 58, ZTC + 61, 40, 'dark', oid=105, clip=clip, cap='capd'))
    ms.append(cylz(22, ZTC + 61, ZTC + 110, 16, 'steel', oid=106, clip=clip, cap='capg'))
    return ms

def case_shell(clip):
    """변속기 케이스(단면용): 유성기어 둘레 원통."""
    return [lathe_z([(80.0, -70.0), (84.0, -70.0), (84.0, 40.0), (80.0, 40.0), (80.0, -70.0)], 40, 'case', oid=110, clip=clip, cap='capd'),
            lathe_z([(84.0, 40.0), (138.0, 110.0), (142.0, 110.0), (88.0, 40.0), (84.0, 40.0)], 40, 'case', oid=111, clip=clip, cap='capd')]

# =====================================================================
# 카메라 (mm → 0.01 축소 렌더)
# =====================================================================
K = 0.01
class MCam:
    def __init__(self, eye, target, ortho):
        self.inner = Cam(np.asarray(eye, float) * K, np.asarray(target, float) * K, ortho=float(ortho) * K)
        self.W, self.H, self.ortho = 270, 480, float(ortho)
    def proj(self, P):
        return self.inner.proj(np.asarray(P, float) * K)

def _wrap_pat(f): return lambda Pw: f(Pw / K)
def rend(ms, cam):
    out = []
    for m in ms:
        if m is None: continue
        m2 = m.xf(Sc(K))
        if m.pattern is not None: m2.pattern = _wrap_pat(m.pattern)
        if m.clip is not None:
            cl = m.clip if isinstance(m.clip, list) else [m.clip]
            m2.clip = [(n, d * K) for (n, d) in cl]
        out.append(m2)
    fr = render(out, cam.inner, M, bg=BG)
    fr.cam = cam
    return fr

def pshot(target, yaw, elev, ppu, dist=1200.0):
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    return (tuple(np.asarray(target, float) + d * dist), tuple(target), 240.0 / ppu)
E1 = 14.4775
SHOT = {
    'iso':   pshot((6.0, 6.0, -10.0), -45, 30, 1.3),        # 입구·끝
    'face':  pshot((0.0, 20.0, 0.0), 0, E1, 1.42),            # 정면(구성품)
    'faceL': pshot((0.0, -24.0, 0.0), 0, E1, 1.5),
    'face0': pshot((0.0, 20.0, 0.0), 0, 0, 1.42),             # 후진: 똑바로 정면
    'faceZ': pshot((24.0, 16.0, 0.0), 0, 0, 2.25),           # 후진 펀치 줌(유성·링 물림)
    'side':  pshot((0.0, 20.0, -24.0), 90, E1, 1.6),
    'cut':   pshot((-6.0, 30.0, -18.0), 45, 30, 1.4),        # 단면(클러치)
    'wide':  pshot((0.0, 0.0, 0.0), 0, E1, 1.12),           # 밸브 보디까지
    'tc':    pshot((0.0, 40.0, 90.0), 90, E1, 0.85),         # 토크 컨버터 + 유성기어
    'eight': pshot((0.0, 40.0, 0.0), 90, E1, 0.9),
}
def camof(sh): return MCam(sh[0], sh[1], sh[2])
def cam_lerp(a, b, k):
    e = ease(k); return MCam(lerp(a[0], b[0], e), lerp(a[1], b[1], e), float(lerp(a[2], b[2], e)))
def P2(cam, p):
    s, _ = cam.proj(np.asarray(p, float)); return float(s[0]), float(s[1])

# =====================================================================
# 2D 덧그림
# =====================================================================
FONTDIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts')
_F11 = ImageFont.truetype(os.path.join(FONTDIR, 'Galmuri11-Bold.ttf'), 11)
_F9 = ImageFont.truetype(os.path.join(FONTDIR, 'Galmuri9.ttf'), 9)
_GL = {}
_F11R = ImageFont.truetype(os.path.join(FONTDIR, 'Galmuri11.ttf'), 11)
def glyphs(s, small=False):
    """굵은 11px 글꼴은 숫자 5가 6처럼 보여서, 숫자만 보통 글꼴을 가로로 한 칸 겹쳐 굵게(코어와 같은 방식)."""
    key = (s, small)
    if key not in _GL:
        import re as _re
        im = Image.new('L', (len(s) * 13 + 8, 16), 0); d = ImageDraw.Draw(im); d.fontmode = '1'
        if small: d.text((1, 1), s, font=_F9, fill=255)
        else:
            xx = 1
            for r in _re.findall(r'\d+|\D+', s):
                if r[0].isdigit():
                    for k in (0, 1): d.text((xx + k, 1), r, font=_F11R, fill=255)
                    xx += d.textlength(r, font=_F11R) + 1
                else:
                    d.text((xx, 1), r, font=_F11, fill=255); xx += d.textlength(r, font=_F11)
        a = np.asarray(im) > 127; ys, xs = np.nonzero(a)
        if len(xs): ys = ys - ys.min(); xs = xs - xs.min()
        _GL[key] = (ys, xs)
    return _GL[key]

def ntext(img, s, x, y, col, center=False, box=None, small=False):
    ys, xs = glyphs(s, small)
    if len(xs) == 0: return 0
    w = xs.max() + 1; h = ys.max() + 1
    x = int(round(x - (w / 2 if center else 0))); y = int(round(y))
    H, W = img.shape[:2]
    x = int(min(max(x, 6), W - w - 6)); y = int(min(max(y, 4), H - h - 4))
    if box is not None:
        img[y - 4:y + h + 4, x - 5:x + w + 5] = INK
        img[y - 3:y + h + 3, x - 4:x + w + 4] = np.asarray(box, float)
        img[y - 2:y + h + 2, x - 3:x + w + 3] = np.asarray(box, float) * 0.3
    else:
        for (oy, ox) in ((1, 0), (0, 1), (1, 1), (-1, 0), (0, -1), (-1, -1), (1, -1), (-1, 1)):
            Y = ys + y + oy; X = xs + x + ox; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W); img[Y[ok], X[ok]] = INK
    Y = ys + y; X = xs + x; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W)
    img[Y[ok], X[ok]] = np.asarray(col, float)
    return w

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

def arc_arrow(img, cxp, cyp, rx, ry, a0, a1, col):
    n = 18; A = np.linspace(a0, a1, n)
    pts = [(cxp + rx * math.cos(a), cyp + ry * math.sin(a)) for a in A]
    for (o, cc) in ((1, INK), (0, col)):
        for i in range(n - 1):
            line2(img, pts[i][0] + o, pts[i][1] + o, pts[i + 1][0] + o, pts[i + 1][1] + o, cc)
            if o == 0: line2(img, pts[i][0], pts[i][1] - 1, pts[i + 1][0], pts[i + 1][1] - 1, cc)
    x1, y1 = pts[-1]; x0, y0 = pts[-3]; ang = math.atan2(y1 - y0, x1 - x0)
    for (o, cc) in ((1, INK), (0, col)):
        for s in (-1, 1):
            for w in range(2):
                line2(img, x1 + o, y1 + o + w, x1 - 6 * math.cos(ang + s * 0.6) + o, y1 - 6 * math.sin(ang + s * 0.6) + o + w, cc)

def spin(img, cam, c3, r_mm, direction, col, a_mid=-0.9, span=0.9):
    """정면 회전 화살표: direction +1 = 반시계(화면에서 보기에)."""
    if direction == 0: return
    x, y = P2(cam, c3); ppu = cam.H / 2 / cam.ortho
    rr = r_mm * ppu
    ry = rr * (math.cos(math.radians(E1)) if abs(cam.inner.R[2][1]) > 0.1 else 1.0)
    if direction > 0: arc_arrow(img, x, y, rr, ry, a_mid + span, a_mid - span, col)
    else: arc_arrow(img, x, y, rr, ry, a_mid - span, a_mid + span, col)

def panel(img, x0, y0, x1, y1, edge=None):
    img[y0 - 2:y1 + 2, x0 - 2:x1 + 2] = INK
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * 0.22 + np.array([14, 16, 32]) * 0.78
    if edge is not None: img[y0:y0 + 2, x0:x1] = edge

def bar(img, x0, y0, w, h, frac, col):
    img[y0 - 1:y0 + h + 1, x0 - 1:x0 + w + 1] = INK
    img[y0:y0 + h, x0:x0 + w] = hx('262b44')
    fw = int(round(w * max(0.0, min(1.0, frac))))
    if fw > 0:
        img[y0:y0 + h, x0:x0 + fw] = col
        img[y0:y0 + 1, x0:x0 + fw] = np.minimum(255, np.asarray(col) * 1.3 + 30)

def callout(img, cam, p3, txt, col, dx, dy):
    x, y = P2(cam, p3); tx, ty = x + dx, y + dy
    line2(img, x, y, tx, ty, INK); line2(img, x + 1, y, tx + 1, ty, col)
    img[int(y) - 1:int(y) + 2, int(x) - 1:int(x) + 2] = col
    ntext(img, txt, tx, ty - 6, col, center=True, box=col)

def path_chev(img, cam, pts3, t, col, gap=9):
    S = [P2(cam, p) for p in pts3]
    for i in range(len(S) - 1):
        chevrons(img, S[i][0], S[i][1], S[i + 1][0], S[i + 1][1], t, col, gap=gap, size=4)

# =====================================================================
# 구간 공통
# =====================================================================
def db_of(cx): return (cx.cyc + cx.ph) * CYCLE_BEATS * cx.seg.get('slow', 1)
def tin_of(cx): return CYC_TURNS * (cx.cyc + cx.ph)
def accent(cx): return math.exp(-cx.beat_since / 0.09)
def bidx(cx): return int(round((cx.u - cx.beat_since) / cx.beat))

ROLES = {
    'idle':  {'sun': 'gear', 'pl': 'gearw', 'car': 'gear', 'ring': 'gear'},
    'low':   {'sun': 'hot', 'pl': 'gearw', 'car': 'outg', 'ring': 'held'},
    'direct': {'sun': 'hot', 'pl': 'gearw', 'car': 'outg', 'ring': 'gear'},
    'rev':   {'sun': 'hot', 'pl': 'gearw', 'car': 'held', 'ring': 'outg'},
}

def statics(valve=True):
    ms = list(cached('back', backdrop))
    if valve: ms += cached('vb', valve_body)
    return ms

def scene(cam, mode, tin, roles, band_k=0.0, band_mat='band', clip=None, cl_apply=0.0, extra=None, tc=False, valve=True):
    th_s, th_c = kin(mode, tin)
    ms = list(statics(valve))
    ps, pl, th_r = planet_set(th_s, th_c, roles, clip=clip, cl_apply=cl_apply, front_z=(ZTC - 4) if tc else (FW / 2 + 7))
    ms += ps
    ms += band_meshes(band_k, band_mat, clip)
    if tc: ms += tc_meshes(2 * math.pi * tin, 2 * math.pi * tin, clip)
    if extra: ms += extra
    fr = rend(ms, cam)
    return fr, (th_s, th_c, th_r, pl)

def mesh_pt(pl, k, which, z=FW / 2 + 1):
    """유성 k의 물림점(정면 좌표): which 'sun' 안쪽, 'ring' 바깥쪽."""
    phi = pl[k][0]
    r = rp(ZS) if which == 'sun' else rp(ZR)
    return (r * math.cos(phi), r * math.sin(phi), z)

# ---------- 실제 속도(입구, 끝 박 반복) ----------
def draw_iso(cx, tin, blur=1, calm=False):
    cam = camof(SHOT['iso'])
    acc = None
    for j in range(blur):
        tt = tin + CYC_TURNS * cx.dt_cyc * j / blur
        fr, (th_s, th_c, th_r, pl) = scene(cam, 'low', tt, ROLES['low'], band_k=1.0, band_mat='held')
        acc = fr.col.copy() if acc is None else acc + fr.col
    img = acc / blur
    x, y = P2(cam, (0, -12, FW / 2 + 7)); ntext(img, '엔진에서 →', x - 40, y + 14, hx('feae34'), center=True)
    x, y = P2(cam, (0, 0, -110)); ntext(img, '→ 바퀴로', x + 22, y - 18, hx('63c74d'), center=True)
    return img, cam, pl

def draw_real(cx):
    img, cam, pl = draw_iso(cx, tin_of(cx), blur=4)
    a = accent(cx)
    if a > 0.15:
        bi = bidx(cx)
        p = (0, 0, FW / 2 + 2) if bi % 2 == 0 else (0, 0, -110)
        x, y = P2(cam, p); star(img, x, y, 2 + 7 * a)
    cx.tag_xy = None
    return img

# ---------- 구성품(정면) ----------
def draw_parts(cx):
    db = db_of(cx); u = cx.u; t = cx.t; bi = bidx(cx)
    if u < 0.35 * cx.beat: cam = cam_lerp(SHOT['iso'], SHOT['face'], u / (0.35 * cx.beat))
    else:
        k = min(1.0, db / 8.0)
        sh = SHOT['face']; cam = MCam(sh[0], sh[1], sh[2] * (1 - 0.06 * ease(k)))   # 박에 몰려 천천히 밀어 들어감
    stage = min(3, int(db // 2))
    roles = dict(ROLES['idle'])
    key = ['sun', 'pl', 'car', 'ring'][stage]
    roles[key] = {'sun': 'hot', 'pl': 'hot', 'car': 'outg', 'ring': 'held'}[key] if key != 'ring' else 'gearw'
    if key == 'ring': roles['ring'] = 'hot'
    fr, (th_s, th_c, th_r, pl) = scene(cam, 'low', tin_of(cx), roles, band_k=0.0)
    img = fr.col
    a = accent(cx)
    # 잇수 표
    if stage == 0: callout(img, cam, (0, rp(ZS) * 0.4, FW / 2), '30T', hx('feae34'), 52, -70)
    if stage == 1:
        for k in range(NPL):
            phi = pl[k][0]; p = (A_PL * math.cos(phi), A_PL * math.sin(phi), FW / 2)
            x, y = P2(cam, p)
            if a > 0.15 and k == bi % 4: star(img, x, y, 2 + 6 * a)
        phi = pl[0][0]; callout(img, cam, (A_PL * math.cos(phi), A_PL * math.sin(phi), FW / 2), '18T', hx('c0cbdc'), 40, -60)
    if stage == 2:
        for k in range(NPL):
            phi = pl[k][0]; x, y = P2(cam, (A_PL * math.cos(phi), A_PL * math.sin(phi), FW / 2 + 3))
            img[int(y) - 1:int(y) + 2, int(x) - 1:int(x) + 2] = hx('a8f0a0')
        spin(img, cam, (0, 0, 0), A_PL + 4, +1, hx('63c74d'))
    if stage == 3: callout(img, cam, (-R_RING_O * 0.7, R_RING_O * 0.7, FW / 2), '66T', hx('feae34'), -10, -40)
    if a > 0.15 and stage != 1:
        p = [(0, 0, FW / 2 + 1), None, (A_PL * math.cos(pl[0][0]), A_PL * math.sin(pl[0][0]), FW / 2 + 3), (0, rp(ZR), FW / 2)][stage]
        if p: x, y = P2(cam, p); star(img, x, y, 2 + 6 * a)
    cx.tag_xy = (8, 384)
    return img

# ---------- 1단(링 고정) ----------
def counter_panel(img, n_in, n_out, out_name, out_col, ratio_txt=None):
    px0, py0 = 10, 162
    panel(img, px0 - 4, py0 - 4, px0 + 104, py0 + 32, edge=hx('feae34'))
    ntext(img, '태양', px0, py0, hx('feae34'))
    ntext(img, f'{n_in:4.2f}바퀴', px0 + 40, py0, hx('ffffff'))
    ntext(img, out_name, px0, py0 + 16, out_col)
    ntext(img, f'{n_out:+5.2f}바퀴' if n_out < 0 else f'{n_out:4.2f}바퀴', px0 + 40, py0 + 16, hx('ffffff'))

def draw_low(cx):
    db = db_of(cx); t = cx.t; bi = bidx(cx); u = cx.u
    sh = SHOT['face']
    zoom = 1.0 if db < 4 else 1.0 + 0.06 * ease(min(1.0, (db - 4) / 4))
    cam = MCam(sh[0], sh[1], sh[2] / zoom)
    band_k = min(1.0, u / (0.12 * cx.beat)) if bi == 0 else 1.0
    tin = tin_of(cx)
    fr, (th_s, th_c, th_r, pl) = scene(cam, 'low', tin, ROLES['low'], band_k=band_k, band_mat='held')
    img = fr.col
    a = accent(cx)
    spin(img, cam, (0, 0, 0), rp(ZS) * 0.75, +1, hx('fee761'))
    spin(img, cam, (0, 0, 0), A_PL + 2, +1, hx('63c74d'), a_mid=0.9)
    if bi == 0 and u < 0.45:
        x, y = P2(cam, (R_RING_O + 4, -36, 0)); ntext(img, '꽉!', x + 14, y - int(6 * a), hx('ff6a50'), center=True, box=hx('e43b44'))
    counter_panel(img, tin, tin * ZS / (ZS + ZR), '캐리어', hx('63c74d'))
    if db >= 4:
        x0, y0 = 150, 162
        panel(img, x0 - 4, y0 - 4, x0 + 112, y0 + 32, edge=hx('63c74d'))
        ntext(img, '1 + 66 ÷ 30', x0 + 54, y0, hx('ffffff'), center=True)
        ntext(img, '= 3.2', x0 + 54, y0 + 16, hx('fee761'), center=True)
    if a > 0.15:
        k = bi % 4
        p = mesh_pt(pl, k, 'sun') if bi % 2 == 0 else mesh_pt(pl, k, 'ring')
        if bi == 0: p = (R_RING_O + 2, -30, FW / 2)
        x, y = P2(cam, p); star(img, x, y, 2 + 6 * a, hx('f6757a') if bi == 0 else None)
    x, y = P2(cam, (-R_RING_O - 4, -R_RING_O + 6, 0)); ntext(img, '고정', x, y + 4, hx('ff6a50'), center=True, box=hx('e43b44'))
    if db >= 4:
        # 확대경: 태양 30T와 유성 18T가 맞물리는 곳(3.5배)
        k0 = 3
        mp = mesh_pt(pl, k0, 'sun', 0.0)
        ish = pshot((mp[0], mp[1], 0.0), 0, E1, 1.42 * 2.5)
        mcam = MCam(ish[0], ish[1], ish[2])
        ins = scene(mcam, 'low', tin, ROLES['low'], band_k=1.0, band_mat='held', valve=False)[0].col
        phi = pl[k0][0]
        def MP(p): return P2(mcam, p)
        xs_, ys_ = MP(((rp(ZS) - 4.5) * math.cos(phi), (rp(ZS) - 4.5) * math.sin(phi), FW / 2))
        ntext(ins, '30T', xs_, ys_ - 5, hx('feae34'), center=True, box=hx('f77622'))
        xp_, yp_ = MP(((rp(ZS) + 5.5) * math.cos(phi), (rp(ZS) + 5.5) * math.sin(phi), FW / 2))
        ntext(ins, '18T', xp_, yp_ - 5, hx('ffffff'), center=True, box=hx('8b9bb4'))
        src = P2(cam, mesh_pt(pl, k0, 'sun'))
        magnifier(img, ins, 214, 330, 40, src_xy=src)
    cx.tag_xy = (8, 384)
    return img

# ---------- 직결(단면, 클러치) ----------
CLIP_SIDE = [((1.0, 0.0, 0.0), 0.0)]
def draw_direct(cx):
    db = db_of(cx); t = cx.t; bi = bidx(cx); u = cx.u
    if u < 0.4 * cx.beat: cam = cam_lerp(SHOT['face'], SHOT['cut'], u / (0.4 * cx.beat))
    else:
        sh = SHOT['cut']; k = ease(min(1.0, db / 8.0))
        cam = MCam(np.asarray(sh[0]) + (0, 0, -10 * k), np.asarray(sh[1]) + (0, 0, -10 * k), sh[2])   # 클러치 쪽으로 옆걸음
    cl = min(1.0, max(0.0, (db - 0.05) / 0.3))
    roles = ROLES['direct']
    tin = tin_of(cx)
    fr, (th_s, th_c, th_r, pl) = scene(cam, 'direct', tin, roles, band_k=0.0, clip=CLIP_SIDE, cl_apply=cl)
    img = fr.col
    a = accent(cx)
    # 피스톤 미는 기름(분홍 화살표) 첫 박
    x, y = P2(cam, (0, 34, DRUM[2] + 2)); x2, y2 = P2(cam, (0, 34, DRUM[2] + 14))
    if db < 1.0:
        for o, c_ in ((1, INK), (0, hx('2ce8f5'))):
            arrow2(img, x + o, y + o, x2 + o, y2 + o, c_, 5, 3)
        ntext(img, '기름 압력', x, y + 12, hx('2ce8f5'), center=True)
    callout(img, cam, (0, 33, (CL_Z0 + CL_Z1) / 2), '클러치판', hx('f6757a'), 46, 96)
    callout(img, cam, (0, rp(ZS) - 4, 0), '태양', hx('feae34'), 26, 112)
    callout(img, cam, (0, R_CAR - 6, CAR_Z[0]), '캐리어', hx('63c74d'), 52, -30)
    if db >= 4:
        x0, y0 = 10, 162
        panel(img, x0 - 4, y0 - 4, x0 + 112, y0 + 32, edge=hx('feae34'))
        ntext(img, f'입력 {tin:4.2f}바퀴', x0, y0, hx('feae34'))
        ntext(img, f'출력 {tin:4.2f}바퀴', x0, y0 + 16, hx('63c74d'))
    if a > 0.15:
        if bi == 0: p = (0, 30, (CL_Z0 + CL_Z1) / 2)
        else: p = [(0, 0, 60), (0, A_PL, 0), (0, rp(ZR), 0), (0, 0, -100)][bi % 4]
        x, y = P2(cam, p); star(img, x, y, 2 + (8 if bi == 0 else 6) * a, hx('f6757a') if bi == 0 else None)
    cx.tag_xy = (8, 384)
    return img

# ---------- 후진(캐리어 고정) ----------
def draw_reverse(cx):
    db = db_of(cx); t = cx.t; bi = bidx(cx); u = cx.u
    if db < 4: cam = camof(SHOT['face0'])
    else:
        k = min(1.0, (db - 4) / 0.3); cam = cam_lerp(SHOT['face0'], SHOT['faceZ'], k)     # 4박째 펀치 줌(박 위)
    tin = tin_of(cx)
    fr, (th_s, th_c, th_r, pl) = scene(cam, 'rev', tin, ROLES['rev'], band_k=0.0)
    img = fr.col
    a = accent(cx)
    spin(img, cam, (0, 0, 0), rp(ZS) * 0.75, +1, hx('fee761'))
    spin(img, cam, (0, 0, 0), R_RING_O + 5, -1, hx('63c74d'), a_mid=-2.2, span=0.7)
    if db < 4:
        for k in range(NPL):
            phi = pl[k][0]; x, y = P2(cam, (A_PL * math.cos(phi), A_PL * math.sin(phi), FW / 2 + 3))
            for o in (-1, 0, 1):
                line2(img, x - 4, y - 4 + o, x + 4, y + 4 + o, INK); line2(img, x - 4, y + 4 + o, x + 4, y - 4 + o, INK)
            line2(img, x - 4, y - 4, x + 4, y + 4, hx('ff0044')); line2(img, x - 4, y + 4, x + 4, y - 4, hx('ff0044'))
        x, y = P2(cam, (0, -R_RING_O - 10, 0)); ntext(img, '캐리어 정지', x, y + 2, hx('ff6a50'), center=True, box=hx('e43b44'))
        counter_panel(img, tin, -tin * ZS / ZR, '링', hx('63c74d'))
    else:
        x0, y0 = 10, 162
        panel(img, x0 - 4, y0 - 4, x0 + 104, y0 + 32, edge=hx('e43b44'))
        ntext(img, '태양 →', x0, y0, hx('feae34')); ntext(img, '링 ←', x0, y0 + 16, hx('63c74d'))
        ntext(img, '-66÷30', x0 + 50, y0, hx('ffffff')); ntext(img, '= -2.2', x0 + 50, y0 + 16, hx('fee761'))
    if a > 0.15:
        k = bi % 4
        p = mesh_pt(pl, 0 if db >= 4 else k, 'ring' if bi % 2 else 'sun')
        x, y = P2(cam, p); star(img, x, y, 2 + 6 * a)
    cx.tag_xy = (150, 384) if db >= 4 else (8, 384)
    return img

# ---------- 변속(밸브 보디) ----------
VB_BORES = [(-88.0, -40.0), (-24.0, 24.0), (40.0, 88.0)]   # x 범위
def valve_overlay(img, cam, state, t, k_shift, a, bi):
    """밸브 보디 앞면(z=+21) 단면: 통로(어두움), 스풀(밝음). state 0 = 1단(밴드 밸브 열림), 1 = 2단(클러치 밸브 열림)."""
    z = 21.2
    for j, (xa, xb) in enumerate(VB_BORES):
        x0, y0 = P2(cam, (xa, VB_Y + 5, z)); x1, y1 = P2(cam, (xb, VB_Y - 5, z))
        X0, X1 = int(min(x0, x1)), int(max(x0, x1)); Y0, Y1 = int(min(y0, y1)), int(max(y0, y1))
        img[Y0 - 1:Y1 + 2, X0 - 1:X1 + 2] = INK
        img[Y0:Y1 + 1, X0:X1 + 1] = hx('0a1430')
        if j == 0: sh = 1 - k_shift       # 밴드 밸브
        elif j == 1: sh = k_shift         # 클러치 밸브
        else: sh = 0.5                    # 압력 조절(가운데 고정)
        L = xb - xa; open_ = (j == 0 and sh > 0.5) or (j == 1 and sh > 0.5) or j == 2
        if open_:
            img[Y0 + 1:Y1, X0:X1 + 1] = hx('124e89')
            dots = int((t * 40) % 6)
            img[Y0 + 2:Y1 - 1, X0 + dots:X1:6] = hx('2ce8f5')
        for (c, w) in ((0.18, 0.16), (0.62, 0.16)):
            xc = xa + L * (c + 0.2 * (sh - 0.5) * 2 * 0.5)
            p0, _ = P2(cam, (xc, VB_Y, z)), None
            px0 = int(p0[0]); pw = max(2, int(w * L * cam.H / 2 / cam.ortho))
            img[Y0:Y1 + 1, px0:px0 + pw] = hx('c0cbdc')
            img[Y0:Y0 + 1, px0:px0 + pw] = hx('ffffff'); img[Y1:Y1 + 1, px0:px0 + pw] = hx('5a6988')
        xs0, _ = P2(cam, (xa + L * 0.18, VB_Y, z)); xs1, _ = P2(cam, (xa + L * 0.78, VB_Y, z))
        img[(Y0 + Y1) // 2:(Y0 + Y1) // 2 + 1, int(xs0):int(xs1)] = hx('8b9bb4')
    # TCU(전자 제어): 왼쪽 아래 작은 상자, 박마다 LED
    tx, ty = 12, 386
    panel(img, tx, ty, tx + 46, ty + 22, edge=hx('63c74d'))
    ntext(img, 'TCU', tx + 6, ty + 5, hx('a8f0a0'))
    led = hx('ff0044') if a > 0.3 else hx('3e2731')
    img[ty + 7:ty + 13, tx + 34:tx + 40] = led
    x, y = P2(cam, (-88.0, VB_Y, 21.2))
    for xx in range(tx + 46, int(x)):
        if (xx // 2) % 2 == 0: img[ty + 10, xx] = hx('63c74d')

def draw_shift(cx):
    db = db_of(cx); t = cx.t; bi = bidx(cx); u = cx.u
    sh = SHOT['wide']
    k = ease(min(1.0, db / 8.0))
    cam = MCam(np.asarray(sh[0]) + (0, 12 * k, 0), np.asarray(sh[1]) + (0, 12 * k, 0), sh[2])   # 밸브 보디 → 위로 기울여 올라감
    k_shift = 0.0 if db < 4 else min(1.0, (db - 4) / 0.35)
    band_k = 1.0 - k_shift; cl = k_shift
    tin_in = tin_of(cx)
    if k_shift < 1:
        mode, roles = 'low', ROLES['low']
        tin = tin_in
    else:
        mode, roles = 'direct', ROLES['direct']
        tin = tin_in
    fr, (th_s, th_c, th_r, pl) = scene(cam, mode, tin, roles, band_k=band_k, band_mat='held' if band_k > 0.5 else 'band', cl_apply=cl)
    img = fr.col
    a = accent(cx)
    valve_overlay(img, cam, 1 if k_shift > 0.5 else 0, t, k_shift, a, bi)
    # 기름 길: 밴드 밸브 → 서보(오른쪽 아래), 클러치 밸브 → 축 가운데(뒤 클러치)
    if k_shift < 0.5:
        path_chev(img, cam, [(-64, VB_Y + 6, 22), (-64, VB_Y + 22, 22), (34, VB_Y + 22, 22), (34, -76, 22)], t, hx('2ce8f5'))
    else:
        path_chev(img, cam, [(0, VB_Y + 6, 22), (0, -18, 22)], t, hx('f6757a'))
    callout(img, cam, (34, -78, 12), '밴드 서보', hx('e43b44'), 48, 18)
    # 회전수 막대: 엔진 rpm은 변속 때 뚝 떨어짐, 바퀴 쪽은 그대로 이어짐
    x0, y0 = 150, 162
    panel(img, x0 - 4, y0 - 4, x0 + 112, y0 + 32, edge=hx('feae34'))
    rpm = 2000 + 1500 * min(1.0, db / 4.0) if db < 4 else 3500 / 3.2 + 1400 * min(1.0, (db - 4) / 4.0)
    gear = '1단' if k_shift < 0.5 else '2단'
    ntext(img, f'{gear} 엔진', x0, y0, hx('feae34'))
    bar(img, x0 + 52, y0 + 2, 52, 7, rpm / 4000.0, hx('f77622'))
    ntext(img, '밟은 채로', x0, y0 + 16, hx('63c74d'))
    bar(img, x0 + 52, y0 + 18, 52, 7, 1.0, hx('63c74d'))
    if a > 0.15:
        p = [(-64, VB_Y, 22), (34, -76, 12), (-64, VB_Y, 22), (0, R_RING_O, 0), (0, VB_Y, 22), (0, 0, 20), (0, VB_Y, 22), (0, A_PL, 12)][bi % 8]
        x, y = P2(cam, p); star(img, x, y, 2 + 6 * a)
    cx.tag_xy = (8, 160)
    return img

# ---------- 토크 컨버터 ----------
def draw_tc(cx):
    db = db_of(cx); t = cx.t; bi = bidx(cx); u = cx.u
    sh = SHOT['tc']
    if u < 0.35 * cx.beat: cam = cam_lerp(SHOT['cut'], sh, u / (0.35 * cx.beat))
    else: cam = MCam(np.asarray(sh[0]) + (0, 0, 6 * ease(db / 4)), np.asarray(sh[1]) + (0, 0, 6 * ease(db / 4)), sh[2])
    tin = tin_of(cx)
    fr, (th_s, th_c, th_r, pl) = scene(cam, 'direct', tin, ROLES['direct'], band_k=0.0, clip=CLIP_SIDE, tc=True)
    img = fr.col
    # 기름 순환: 단면 원 둘레를 도는 점들(임펠러 바깥으로 → 터빈 → 스테이터 → 임펠러)
    rc, rho = 86.0, 24.0
    ph = t * 1.3
    for sgn in (1, -1):
        for i in range(14):
            psi = 2 * math.pi * (i / 14 + ph * 0.5)
            for j, rr in enumerate((rho, rho * 0.6)):
                ps_ = psi + j * 0.3
                r = rc + rr * math.cos(ps_); zz = ZTC + rr * math.sin(ps_) * (-1)
                # 화면: +z가 왼쪽. 임펠러(뒤, -z)에서 바깥으로 가야 하므로 각 부호를 맞춤
                x, y = P2(cam, (0, sgn * r, zz))
                col = hx('2ce8f5') if (i + j) % 3 else hx('ffffff')
                if 0 <= int(y) < 479 and 0 <= int(x) < 269:
                    img[int(y):int(y) + 2, int(x):int(x) + 2] = col
    callout(img, cam, (0, 86, ZTC - 30), '임펠러', hx('86c8f0'), 48, -40)
    callout(img, cam, (0, 86, ZTC + 30), '터빈', hx('a8f0a0'), -40, -44)
    callout(img, cam, (0, -58, ZTC), '스테이터', hx('fee761'), -28, 52)
    callout(img, cam, (0, A_PL, 0), '유성기어', hx('feae34'), 6, -60)
    x, y = P2(cam, (0, 0, ZTC + 100)); ntext(img, '엔진', x, y - 22, hx('feae34'), center=True, box=hx('f77622'))
    a = accent(cx)
    if a > 0.15:
        p = [(0, 120, ZTC), (0, 86, ZTC - 30), (0, 86, ZTC + 30), (0, -58, ZTC)][bi % 4]
        x, y = P2(cam, p); star(img, x, y, 2 + 6 * a)
    cx.tag_xy = (150, 384)
    return img

# ---------- ZF 8HP: 4세트 + 시프트 요소 5개(잠김 조합은 실제 표) ----------
HP8 = {1: 'ABC', 2: 'ABE', 3: 'BCE', 4: 'BDE', 5: 'BCD', 6: 'CDE', 7: 'ACD', 8: 'ADE'}
SET_XY = [(-50.0, 44.0), (50.0, 44.0), (-50.0, -40.0), (50.0, -40.0)]
SHOT['eight'] = pshot((0.0, 14.0, 0.0), 0, E1, 1.4)
def draw_eight(cx):
    db = db_of(cx); t = cx.t; bi = bidx(cx); u = cx.u
    gear = min(8, 1 + int(db * 2 + 1e-6))
    on = HP8[gear]
    if u < 0.3 * cx.beat: cam = cam_lerp(SHOT['tc'], SHOT['eight'], u / (0.3 * cx.beat))
    else: cam = camof(SHOT['eight'])
    ms = list(statics(False))
    tin = tin_of(cx)
    sc = 0.6
    speeds = (1.0, -0.7, 1.4, 0.55)
    for i, (xo, yo) in enumerate(SET_XY):
        th_s, th_c = kin('low', tin * speeds[i] * (1 + 0.2 * ((gear + i) % 3)))
        ps, pl, th_r = planet_set(th_s, th_c, ROLES['idle'], show_clutch=False, oid0=20 + i * 12, scale=sc, shafts=False, xo=xo, yo=yo)
        ms += ps
    fr = rend(ms, cam); img = fr.col
    for i, (xo, yo) in enumerate(SET_XY):
        x, y = P2(cam, (xo - 30, yo + 34, 10)); ntext(img, f'{i + 1}', x, y, hx('c0cbdc'), center=True, box=hx('5a6988'))
    # 시프트 요소 5개: 브레이크 A·B, 클러치 C·D·E — 박마다 두 단씩
    x0, y0 = 22, 352
    panel(img, x0 - 4, y0 - 4, x0 + 230, y0 + 52, edge=hx('feae34'))
    ntext(img, f'{gear}단', x0 + 2, y0 + 9, hx('fee761'))
    for j, e in enumerate('ABCDE'):
        bx = x0 + 44 + j * 37; lit = e in on
        col = hx('e43b44') if lit else hx('3a4466')
        img[y0 - 1:y0 + 27, bx - 1:bx + 31] = INK
        img[y0:y0 + 26, bx:bx + 30] = col
        img[y0:y0 + 2, bx:bx + 30] = np.minimum(255, col * 1.3 + 30)
        ntext(img, e, bx + 15, y0 + 8, hx('ffffff') if lit else hx('8b9bb4'), center=True)
    ntext(img, 'AB 브레이크 · CDE 클러치', x0 + 113, y0 + 36, hx('c0cbdc'), center=True)
    a = accent(cx)
    if a > 0.15:
        j = 'ABCDE'.index(on[bi % 3]); star(img, x0 + 44 + j * 37 + 15, y0 - 2, 2 + 6 * a)
    cx.tag_xy = None
    return img

def draw_end(cx):
    img, cam, pl = draw_iso(cx, tin_of(cx), blur=1)
    a = accent(cx)
    if a > 0.15 and bidx(cx) == 0:
        x, y = P2(cam, (0, 0, FW / 2 + 2)); star(img, x, y, 2 + 6 * a)
    cx.tag_xy = None
    return img

DRAW = {'real': draw_real, 'parts': draw_parts, 'low': draw_low, 'direct': draw_direct, 'reverse': draw_reverse,
        'shift': draw_shift, 'tc': draw_tc, 'eight': draw_eight, 'end': draw_end}

def draw3(cx):
    return DRAW[cx.seg['id']](cx)
