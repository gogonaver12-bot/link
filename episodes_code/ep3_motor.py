"""모터 편(2세대, 3D 도트). 단위 1 = 1mm.  원리 #10 · 전기 속.
실제 비율: 130 크기 브러시 DC 모터(Mabuchi FA-130 계열, 몸통 25 x 20 x 15mm, 축 지름 2mm, 3V 무부하 12,300rpm).
  쇠 깡통(두께 0.6, 납작면 15mm) 안 위아래에 페라이트 자석 N·S(호 100°), 가운데 3극 회전자(얇은 규소강판 적층 지름 11.6, 길이 10),
  뒤 플라스틱 캡 안에 3조각 정류자(지름 4.6)와 브러시 2개(위 +, 아래 -), 앞에 2날 프로펠러.
박: 96bpm 16마디. 한 사이클(CYCLE_BEATS=6박) = 회전자 한 바퀴. 3극은 한 바퀴에 전류 전환 6번 → 전환 한 번 = 한 박.
  2극 원리 모형은 slow=1/3(한 바퀴 2박) → 반 바퀴마다 반전 = 한 박.  BLDC는 6스텝 = 6박에 한 바퀴.
실제 12,300rpm은 한 바퀴 60/12300 = 0.00488초 → 6박(3.75초)이면 1/769 속도."""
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
from PIL import Image, ImageDraw, ImageFont

ENGINE3 = True
SCENE_Y = 120
RPM = 12300
REAL_PERIOD = 60 / RPM        # 한 바퀴 0.00488초
CYCLE_BEATS = 6               # slow=1: 한 바퀴 = 6박(3극 전환 6번 = 박마다)
NEXT_TEXT = '다음 원리: 기어는 왜 바꿔야 할까?'
TAG_XY = (8, 364)

TC = {'mag': (200, 50, 60), 'rot': (196, 96, 30), 'com': (180, 130, 30), 'one': (90, 96, 140), 'em': (40, 110, 200),
      'flip': (220, 120, 20), 'no': (200, 40, 60), 'three': (60, 140, 90), 'hall': (40, 140, 150), 'esc': (110, 80, 190)}
SEGMENTS = [
    dict(id='real', bars=1, slow=1 / 6, label='실제 속도', sub='130 모터 · 3V · 12,300rpm',
         caps=[(0, '모터는 1초에', '205바퀴 돈다', '205 turns a second at 3 V')]),
    dict(id='parts', bars=3, slow=1, sub='12,300rpm을 느리게 · 반을 잘라 봄',
         caps=[(0, '겉은 쇠 깡통,', '안엔 자석 N과 S', 'Steel can + 2 magnets'),
               (4, '가운데 회전자는', '얇은 철판+구리선', 'Laminated core + copper coils'),
               (8, '뒤쪽 정류자에', '브러시가 닿는다', 'Commutator + brushes')],
         tags=[(0, 4, '영구자석 N·S|MAGNETS', TC['mag']), (4, 8, '회전자 코일|ARMATURE', TC['rot']),
               (8, 12, '정류자·브러시|COMMUTATOR', TC['com'])]),
    dict(id='flip', bars=4, slow=1 / 3, sub='원리 모형 · 코일 1개 · 반 바퀴 = 1박',
         caps=[(0, '원리부터 보자,', '코일 하나로 단순화', 'Simplified: one coil'),
               (4, '전류가 흐르면', '코일이 자석이 된다', 'Current makes an electromagnet'),
               (8, '끌려가 맞붙는 순간', '정류자가 전류 반전', 'At alignment the current flips'),
               (12, '반 바퀴마다 반전,', '힘은 늘 한 방향', 'Torque keeps one direction')],
         tags=[(0, 4, '원리 모형|ONE COIL', TC['one']), (4, 8, '전자석|ELECTROMAGNET', TC['em']),
               (8, 16, '반 바퀴마다 반전|FLIP EVERY HALF TURN', TC['flip'])]),
    dict(id='twist', bars=2, slow=1 / 3, label='정류자를 빼면?', sub='전류 방향 고정(슬립링)',
         caps=[(0, '반전! 정류자 없으면', '흔들리다 멈춘다', 'No commutator: it just rocks'),
               (4, '그래서 모터 뒤엔', '회전 스위치가 있다', 'The commutator is a rotary switch')],
         tags=[(0, 8, '정류자 없음|NO COMMUTATOR', TC['no'])]),
    dict(id='three', bars=3, slow=1, sub='실제 130 모터 · 3극 회전자',
         caps=[(0, '실제 130 모터는', '코일이 3개', 'Real motor: 3 poles'),
               (4, '한 바퀴에 6번', '전류 길이 바뀐다', '6 switches per turn'),
               (8, '1초에 1,230번', '딸깍 딸깍 전환', '1,230 switches a second')],
         tags=[(0, 4, '3극 회전자|3-POLE ROTOR', TC['three']), (4, 12, '1바퀴 6번 전환|6 SWITCHES / TURN', TC['flip'])]),
    dict(id='bldc', bars=2, slow=1, label='브러시 없는 모터', sub='BLDC · 원리 그림 · 6스텝 = 1박씩',
         caps=[(0, '브러시 없는 모터는', '센서+칩이 전환', 'BLDC: Hall sensors + a chip'),
               (4, '전류를 제때 뒤집기,', '그게 회전의 비밀', 'Timing the flip = rotation')],
         tags=[(0, 4, '홀 센서|HALL SENSORS', TC['hall']), (4, 8, '전자 정류|ELECTRONIC SWITCHING', TC['esc'])]),
    dict(id='loop', bars=1, slow=1 / 6, label='실제 속도', sub='130 모터 · 3V · 12,300rpm'),
]
SFX = {
    'real': [(0.0, 'buzz', 0.7)],
    'parts': [(k / 6, 'tick', 0.7) for k in range(6)] + [(0.0, 'whoosh', 0.35)],
    'flip': [(0.0, 'buzz', 0.6), (0.5, 'buzz', 0.6), (0.0, 'tick', 0.6), (0.5, 'tick', 0.6)],
    'twist': [(0.0, 'clunk', 0.45), (0.5, 'clunk', 0.45)],
    'three': [(k / 6, 'click', 0.65) for k in range(6)] + [(0.0, 'buzz', 0.45)],
    'bldc': [(k / 6, 'tick', 0.55) for k in range(6)] + [(k / 6, 'buzz', 0.25) for k in range(6)],
    'loop': [(0.0, 'buzz', 0.6)],
}

# =====================================================================
# 재료
# =====================================================================
M = dict(MATS)
M.update({
    'can':   ramp('1a1d26', '343a48', '5a6274', '8a93a6', 'c0c8d6', 'f4f8ff'),
    'canin': ramp('0c0e14', '14171f', '1e222c', '2a2f3b', '3a404c', '525a68'),
    'nylon': ramp('2a2e40', '4e5468', '7c8498', 'aab2c4', 'd4dae6', 'ffffff'),
    'magN':  ramp('2e0810', '5e101c', '981c28', 'cc3030', 'ee5a44', 'ffb49a'),
    'magS':  ramp('0a1636', '122a62', '1a4496', '2a66c4', '4e92e6', 'b4dcff'),
    'lam':   ramp('14181f', '20252f', '30363f', '444b58', '5e6676', '8c95a6'),
    'pN':    ramp('3a0a10', '6e1420', 'a8202c', 'dc3a36', 'ff6a50', 'ffc0a8'),
    'pS':    ramp('0a1840', '12307a', '1c4eb4', '2e76e0', '58a4ff', 'c0e2ff'),
    'pN2':   ramp('5a2030', '8a3040', 'b84a58', 'f6757a', 'ffa0a0', 'ffd8d0'),
    'pS2':   ramp('124e89', '1e6aa8', '3a8cc8', '86c8f0', 'b0e0ff', 'e0f4ff'),
    'cophot': ramp('5a2a08', '9a4a10', 'd2701e', 'f6a040', 'ffd27a', 'fff6d8'),
    'copdk': ramp('2a1206', '48200c', '683212', '86461c', 'a85e2a', 'd08648'),
    'carbon': ramp('08080c', '101016', '1a1a22', '262630', '363642', '50505c'),
    'bronze': ramp('2e1c06', '5a380c', '8a5a14', 'c08a24', 'e6ba48', 'fff0a0'),
    'prop':  ramp('3a2804', '6e4c08', 'a8780e', 'e0aa1c', 'ffd23c', 'fff4b0'),
    'wireR': ramp('2e0810', '5e101c', '981c28', 'cc3030', 'ee5a44', 'ffb49a'),
    'wireK': ramp('08080c', '101016', '18181f', '22222a', '30303a', '50505c'),
    'pcb':   ramp('06201a', '0c3a2c', '145a40', '1e7a52', '34a06a', '8ce0a8'),
    'ic':    ramp('08080c', '101118', '1a1b24', '262833', '363946', '5a5e70'),
    'wallm': ramp('0a0d1e', '10152c', '161d3a', '1e2748', '28335a', '384676'),
    'mat':   ramp('080b18', '0e1326', '141b34', '1a2442', '222e54', '2e3c6a'),
})
M['_shiny'] = set(MATS['_shiny']) | {'can', 'cophot', 'bronze'}
BG = hx('070a16')
INK = hx('05060c'); YEL = hx('fee761'); WHT = hx('ffffff'); REDc = hx('ff5a3c'); BLUc = hx('4e92e6')

# =====================================================================
# 치수(mm) · 좌표: 축 = x(앞 -x 프로펠러, 뒤 +x 캡). 끝에서 본 각 α: 화면 오른쪽 = -z, 위 = +y.
# =====================================================================
CAN_R, CAN_FLAT, CAN_T = 10.0, 7.5, 0.6
X_FRONT, X_CAN, X_CAP = -12.5, 7.5, 12.5
MAG_RI, MAG_RO, MAG_SPAN, MAG_X0, MAG_X1 = 6.3, 9.4, math.radians(50), -7.0, 6.0
ROT_R, CORE_X0, CORE_X1 = 5.8, -5.0, 5.0
COM_R, COM_X0, COM_X1 = 2.3, 7.8, 10.8
BR_X = 9.3
SHAFT_R = 1.0
PROP_X = -19.0

def uv(r, a): return (r * math.cos(a), r * math.sin(a))

def ext_x(poly, x0, x1, mat, **kw):
    """끝에서 본 (u=오른쪽, v=위) 다각형을 x0..x1로 밀어냄."""
    return extrude(poly, x1 - x0, mat, **kw).xf(chain(T((x0 + x1) / 2, 0, 0), Ry(math.pi / 2)))

def lathe_x(profile, n, mat, a0=None, a1=None, **kw):
    """profile [(r, x)]를 x축 둘레로. a0~a1은 끝에서 본 각 α."""
    if a0 is None: m = lathe(profile, n, mat, **kw)
    else: m = lathe(profile, n, mat, a0=a0 + math.pi / 2, a1=a1 + math.pi / 2, **kw)
    return m.xf(Rz(-math.pi / 2))

def P3(x, r, a):
    """축 x, 반지름 r, 끝에서 본 각 a → 세계 좌표."""
    return np.array([x, r * math.sin(a), -r * math.cos(a)])

# =====================================================================
# 정류(브러시가 어느 조각에 닿는가) · 극성 · 토크
# =====================================================================
BRUSH_A = (math.pi / 2, 3 * math.pi / 2)    # 위 브러시(+), 아래 브러시(-)
GAP0 = math.pi / 2                          # 조각 사이 틈(회전자 기준): 틈이 브러시 밑을 지나는 순간 = 박

def seg_under(beta, theta, N):
    return int(math.floor(((beta - theta - GAP0) % (2 * math.pi)) / (2 * math.pi / N) + 1e-9)) % N

def seg_volts(theta, N, commutate=True, theta_fix=0.0):
    th = theta if commutate else theta_fix
    V = np.full(N, 0.5)
    V[seg_under(BRUSH_A[0], th, N)] = 1.0; V[seg_under(BRUSH_A[1], th, N)] = 0.0
    return V

def pole_q(theta, N, commutate=True, theta_fix=0.0):
    """극마다 자극 세기(+ = N, - = S). N=2: 코일 1개(두 극 반대), N=3: 삼각 결선."""
    V = seg_volts(theta, N, commutate, theta_fix)
    if N == 2:
        q = V[0] - V[1]; return np.array([q, -q])
    return np.array([V[j] - V[(j + 1) % N] for j in range(N)])

def torque(theta, N, poles, **kw):
    q = pole_q(theta, N, **kw)
    return sum(q[j] * math.sin(3 * math.pi / 2 - (poles[j] + theta)) for j in range(N))

def choose(N):
    """토크가 늘 같은 방향이 되는 극 배치(회전자 기준 각)와 회전 방향을 계산으로 고름."""
    best = None
    for dd in range(0, 360, 30):
        poles = [GAP0 + 2 * math.pi / N * (j + 0.5) + math.radians(dd) for j in range(N)]
        for d in (1, -1):
            ts = [d * torque(d * th, N, poles) for th in np.linspace(0.001, 2 * math.pi, 720)]
            sc = (min(ts), np.mean(ts))
            if best is None or sc > best[0]: best = (sc, poles, d)
    return best[1], best[2], best[0]
POLES3, DIR3, TQ3 = choose(3)
POLES2, DIR2, TQ2 = choose(2)

def theta_of(mt, N):
    return (DIR3 if N == 3 else DIR2) * 2 * math.pi * mt

# =====================================================================
# 고정 무대
# =====================================================================
_cache = {}
def cached(key, fn):
    if key not in _cache: _cache[key] = fn()
    return _cache[key]

def backdrop():
    def wallp(Pw):
        gx = np.abs(((Pw[:, 0] / 26) + 0.5) % 1 - 0.5) < 0.02
        gy = np.abs(((Pw[:, 1] / 22) + 0.5) % 1 - 0.5) < 0.02
        return np.where(gx | gy, -2, 0)
    def matp(Pw):
        gx = (np.abs(((Pw[:, 0] / 10) + 0.5) % 1 - 0.5) < 0.04) | (np.abs(((Pw[:, 2] / 10) + 0.5) % 1 - 0.5) < 0.04)
        return np.where(gx, -2, -1)
    ms = [box(500, 300, 4, 'wallm', pattern=wallp, outline=False, oid=901).xf(T(0, 80, -90))]
    ms.append(box(500, 4, 300, 'mat', pattern=matp, outline=False, oid=900).xf(T(0, -26, 40)))
    for i, x in enumerate((-80, 0, 80)):
        ms.append(box(48, 64, 1, 'win', emit=True, pattern=lambda Pw: city(Pw / 20.0), oid=910 + i, outline=False).xf(T(x, 60, -87.5)))
        for dx in (-25, 25):
            ms.append(box(2.4, 68, 3, 'trim', oid=930 + i).xf(T(x + dx, 60, -87)))
        ms.append(box(52, 3, 4, 'trim', oid=950 + i).xf(T(x, 27, -86.5)))
    # 끝에서 볼 때 뒤 벽(x=-95)
    def wallz(Pw):
        gx = np.abs(((Pw[:, 2] / 26) + 0.5) % 1 - 0.5) < 0.02
        gy = np.abs(((Pw[:, 1] / 22) + 0.5) % 1 - 0.5) < 0.02
        return np.where(gx | gy, -2, 0)
    ms.append(box(4, 300, 500, 'wallm', pattern=wallz, outline=False, oid=902).xf(T(-97, 80, 0)))
    # 모터 받침(요람 + 기둥 + 발)과 바닥 그림자
    ms.append(box(14, 3.0, 12, 'trim', oid=60).xf(T(-2, -11.6, 0)))
    ms.append(box(5, 9.0, 5, 'trim', oid=61).xf(T(-2, -17.6, 0)))
    ms.append(box(20, 2.0, 15, 'trim', oid=62).xf(T(-2, -23.0, 0)))
    ms.append(shadow(0, 0, 22, 12, floor_y=-24))
    return ms

def can_poly():
    a0 = math.acos(CAN_FLAT / CAN_R)          # 납작면이 시작하는 각
    pts = []
    pts += [(CAN_FLAT, -CAN_R * math.sin(a0)), (CAN_FLAT, CAN_R * math.sin(a0))]
    pts += [uv(CAN_R, a) for a in np.linspace(a0, math.pi - a0, 14)[1:-1]]
    pts += [(-CAN_FLAT, CAN_R * math.sin(a0)), (-CAN_FLAT, -CAN_R * math.sin(a0))]
    pts += [uv(CAN_R, a) for a in np.linspace(math.pi + a0, 2 * math.pi - a0, 14)[1:-1]]
    return pts

def arc_poly(ri, ro, a0, a1, n=12):
    A = np.linspace(a0, a1, n)
    return [uv(ro, a) for a in A] + [uv(ri, a) for a in A[::-1]]

CLIPZ = ((0, 0, 1), 0.0)     # 앞 반(z>0) 잘라냄 → 옆에서 본 절개
CLIPX = ((1, 0, 0), 6.2)     # 캡 쪽(x>6.2) 잘라냄 → 끝에서 본 절개

def motor_static(clip):
    ms = []
    cp = can_poly()
    ms.append(ext_x(cp, X_FRONT, X_CAN, 'can', clip=clip, cap='canin', oid=1))
    # 캡(플라스틱) : 깡통보다 조금 작게
    cp2 = [(u * 0.96, v * 0.96) for (u, v) in cp]
    ms.append(ext_x(cp2, X_CAN, X_CAP, 'nylon', clip=clip, cap='canin', oid=2))
    # 앞 베어링 볼록, 뒤 베어링 볼록
    ms.append(lathe_x([(3.2, X_FRONT - 1.6), (3.2, X_FRONT + 0.1)], 18, 'can', clip=clip, cap='canin', oid=3))
    ms.append(lathe_x([(2.6, X_CAP - 0.1), (2.6, X_CAP + 1.0)], 16, 'nylon', clip=clip, cap='canin', oid=4))
    # 깡통 옆 환기 구멍 두 개(납작면 아님, 위아래 곡면)
    # 자석 N(위)·S(아래)
    ms.append(ext_x(arc_poly(MAG_RI, MAG_RO, math.pi / 2 - MAG_SPAN, math.pi / 2 + MAG_SPAN), MAG_X0, MAG_X1, 'magN', clip=clip, cap='magN', oid=10))
    ms.append(ext_x(arc_poly(MAG_RI, MAG_RO, 3 * math.pi / 2 - MAG_SPAN, 3 * math.pi / 2 + MAG_SPAN), MAG_X0, MAG_X1, 'magS', clip=clip, cap='magS', oid=11))
    # 단면(옆 절개일 때 깡통 벽 두께가 보이게 얇은 판)
    if clip is CLIPZ:
        for s in (1, -1):
            ms.append(box(X_CAN - X_FRONT, CAN_T, 0.05, 'cut', oid=12).xf(T((X_FRONT + X_CAN) / 2, s * (CAN_R - CAN_T / 2), -0.03)))
            ms.append(box(X_CAP - X_CAN, 1.2, 0.05, 'cutw', oid=13).xf(T((X_CAN + X_CAP) / 2, s * (CAN_R * 0.96 - 0.6), -0.03)))
    if clip is CLIPX:
        # 끝 절개: 깡통 벽 단면 고리(x=6.2) + 탄소 브러시만(판스프링·단자는 빼서 회전자가 보이게)
        cp_ = can_poly()
        top = sorted([p for p in cp_ if p[1] > 1e-6], key=lambda p: math.atan2(p[1], p[0]))
        top = [(CAN_FLAT, 0.0)] + top + [(-CAN_FLAT, 0.0)]
        for sg in (1, -1):
            outer = [(u, sg * v) for (u, v) in top]
            poly = outer + [(u * 0.94, v * 0.94) for (u, v) in outer[::-1]]
            ms.append(ext_x(poly, 6.12, 6.2, 'cut', oid=14))
        for k, a in enumerate(BRUSH_A):
            s = 1 if k == 0 else -1
            ms.append(box(2.4, 1.3, 1.6, 'carbon', oid=20 + k).xf(T(BR_X, s * (COM_R + 0.65), 0)))
        return ms
    # 브러시 2개: 탄소 덩어리 + 청동 판스프링 + 단자
    for k, a in enumerate(BRUSH_A):
        s = 1 if k == 0 else -1
        ms.append(box(2.4, 2.0, 2.6, 'carbon', oid=20 + k).xf(T(BR_X, s * (COM_R + 1.0), 0)))
        ms.append(box(4.6, 0.35, 2.4, 'bronze', oid=22 + k).xf(T(BR_X + 1.0, s * (COM_R + 2.15), 0)))
        ms.append(box(0.5, 3.4, 2.4, 'bronze', oid=24 + k).xf(T(BR_X + 3.1, s * (COM_R + 3.7), 0)))
        ms.append(box(4.6, 0.5, 2.2, 'bronze', oid=26 + k).xf(T(X_CAP + 1.6, s * (COM_R + 5.2), 0)))
    return ms

def rotor3(theta, poles=None, q=None, clip=None, blades=True):
    """3극 회전자(극성에 따라 극 끝 색), 코일, 정류자 3조각, 축."""
    poles = POLES3 if poles is None else poles
    ms = []
    R = Rx(theta)
    hub = [uv(2.3, a) for a in np.linspace(0, 2 * math.pi, 18, endpoint=False)]
    lamp = lambda Pw: np.where(((Pw[:, 0] + 50) / 0.6) % 1 < 0.28, -1, 0)
    ms.append(ext_x(hub, CORE_X0, CORE_X1, 'lam', pattern=lamp, oid=30).xf(R))
    span = math.radians(48)
    for j, p in enumerate(poles):
        qq = 0 if q is None else q[j]
        mat = 'lam' if abs(qq) < 0.1 else (('pN' if qq > 0 else 'pS') if abs(qq) > 0.75 else ('pN2' if qq > 0 else 'pS2'))
        # 목(넥) + 극 끝(슈)
        nk = 1.05
        neck = [(2.0, -nk), (4.5, -nk), (4.5, nk), (2.0, nk)]
        shoe = [(4.4, -1.4)] + [(ROT_R * math.cos(a), ROT_R * math.sin(a)) for a in np.linspace(-span, span, 9)] + [(4.4, 1.4)]
        # 슈 안쪽은 반지름 4.6 호
        shoe = [(4.6 * math.cos(-span), 4.6 * math.sin(-span))] + [(ROT_R * math.cos(a), ROT_R * math.sin(a)) for a in np.linspace(-span, span, 9)] + \
               [(4.6 * math.cos(a), 4.6 * math.sin(a)) for a in np.linspace(span, -span, 7)][:-1]
        rotp = lambda pts: [(x * math.cos(p) - y * math.sin(p), x * math.sin(p) + y * math.cos(p)) for (x, y) in pts]
        ms.append(ext_x(rotp(neck), CORE_X0, CORE_X1, 'lam', pattern=lamp, oid=31).xf(R))
        ms.append(ext_x(rotp(shoe), CORE_X0, CORE_X1, mat, pattern=lamp, oid=32 + j).xf(R))
        # 코일: 넥 둘레 감긴 구리(끝은 코어 밖으로 1.2mm 튀어나옴)
        hot = 'cophot' if abs(qq) > 0.75 else ('copper' if abs(qq) > 0.1 else 'copdk')
        coil = [(2.45, -1.9), (4.3, -2.55), (4.3, 2.55), (2.45, 1.9)]
        wpat = lambda Pw: np.where((np.hypot(Pw[:, 1], Pw[:, 2]) / 0.45) % 1 < 0.3, -1, 0)
        ms.append(ext_x(rotp(coil), CORE_X0 - 1.3, CORE_X1 + 1.3, hot, pattern=wpat, oid=36 + j).xf(R))
    ms += commutator(theta, 3, q is not None)
    ms.append(lathe_x([(SHAFT_R, -21.0), (SHAFT_R, X_CAP + 2.0)], 10, 'steel', oid=40).xf(R))
    ms += prop(theta, blades)
    return ms

def rotor2(theta, q=None):
    """2극 원리 모형: I자 철심 + 코일(두 극 반대 극성) + 정류자 2조각."""
    ms = []
    R = Rx(theta)
    lamp = lambda Pw: np.where(((Pw[:, 0] + 50) / 0.6) % 1 < 0.28, -1, 0)
    hub = [uv(2.3, a) for a in np.linspace(0, 2 * math.pi, 18, endpoint=False)]
    ms.append(ext_x(hub, CORE_X0, CORE_X1, 'lam', pattern=lamp, oid=30).xf(R))
    span = math.radians(62)
    for j, p in enumerate(POLES2):
        qq = 0 if q is None else q[j]
        mat = 'lam' if abs(qq) < 0.1 else ('pN' if qq > 0 else 'pS')
        neck = [(2.0, -1.2), (4.5, -1.2), (4.5, 1.2), (2.0, 1.2)]
        shoe = [(4.6 * math.cos(-span), 4.6 * math.sin(-span))] + [(ROT_R * math.cos(a), ROT_R * math.sin(a)) for a in np.linspace(-span, span, 11)] + \
               [(4.6 * math.cos(a), 4.6 * math.sin(a)) for a in np.linspace(span, -span, 9)][:-1]
        rotp = lambda pts: [(x * math.cos(p) - y * math.sin(p), x * math.sin(p) + y * math.cos(p)) for (x, y) in pts]
        ms.append(ext_x(rotp(neck), CORE_X0, CORE_X1, 'lam', pattern=lamp, oid=31).xf(R))
        ms.append(ext_x(rotp(shoe), CORE_X0, CORE_X1, mat, pattern=lamp, oid=32 + j).xf(R))
        hot = 'cophot' if abs(qq) > 0.5 else 'copdk'
        coil = [(2.45, -2.2), (4.3, -2.9), (4.3, 2.9), (2.45, 2.2)]
        wpat = lambda Pw: np.where((np.hypot(Pw[:, 1], Pw[:, 2]) / 0.45) % 1 < 0.3, -1, 0)
        ms.append(ext_x(rotp(coil), CORE_X0 - 1.3, CORE_X1 + 1.3, hot, pattern=wpat, oid=36 + j).xf(R))
    ms += commutator(theta, 2, q is not None)
    ms.append(lathe_x([(SHAFT_R, -21.0), (SHAFT_R, X_CAP + 2.0)], 10, 'steel', oid=40).xf(R))
    ms += prop(theta)
    return ms

def commutator(theta, N, live):
    """정류자 N조각(구리) + 틈(검정 절연). 브러시가 닿은 조각은 밝게."""
    ms = []
    gap = math.radians(14 if N == 3 else 18)
    V = seg_volts(theta, N)
    for k in range(N):
        a0 = GAP0 + 2 * math.pi / N * k + gap / 2; a1 = GAP0 + 2 * math.pi / N * (k + 1) - gap / 2
        mat = 'cophot' if (live and V[k] != 0.5) else 'copper'
        ms.append(lathe_x([(COM_R, COM_X0), (COM_R, COM_X1)], 10, mat, a0=a0, a1=a1, oid=45 + k).xf(Rx(theta)))
    ms.append(lathe_x([(COM_R - 0.25, COM_X0 - 0.4), (COM_R - 0.25, COM_X1 - 0.25)], 18, 'carbon', oid=44).xf(Rx(theta)))
    return ms

def prop(theta, blades=True):
    ms = [lathe_x([(2.0, PROP_X - 1.4), (2.0, PROP_X + 1.4)], 14, 'prop', oid=50).xf(Rx(theta))]
    for s in ((0, math.pi) if blades else ()):
        bl = box(1.0, 8.0, 3.4, 'prop', oid=51).xf(chain(T(PROP_X, 5.4, 0), Ry(0.45)))
        ms.append(bl.xf(Rx(theta + s)))
    return ms

def wires(fr, clip_side=True):
    """단자에서 바닥으로 내려가 오른쪽(건전지 쪽)으로 가는 빨강·검정 선."""
    for k, (col, dk) in enumerate(((hx('ee5a44'), hx('981c28')), (hx('5a6988'), hx('181425')))):
        s = 1 if k == 0 else -1
        a = np.array([X_CAP + 3.8, s * (COM_R + 5.2), 0.0])
        b = np.array([X_CAP + 9.0, -23.3, 2.0 + 3 * k]); c = np.array([60.0, -23.3, 14.0 + 3 * k])
        t = np.linspace(0, 1, 16)[:, None]
        p1 = a * (1 - t) ** 2 + (a + [5, 0, 0]) * 2 * t * (1 - t) + b * t ** 2
        pts = np.vstack([p1, b + (c - b) * t])
        for i in range(len(pts) - 1):
            line3(fr, pts[i] + [0, -0.35, 0], pts[i + 1] + [0, -0.35, 0], dk)
            line3(fr, pts[i], pts[i + 1], col); line3(fr, pts[i] + [0, 0.3, 0], pts[i + 1] + [0, 0.3, 0], col)

def prop_blur(img, fr, cam, t):
    """실제 속도 프로펠러: 날개가 안 보이고 흐린 원판(디더 반투명)."""
    A = np.linspace(0, 2 * math.pi, 40)
    P = np.array([[PROP_X, 9.4 * math.sin(a), -9.4 * math.cos(a)] for a in A])
    S, Z = cam.proj(P); _, z0 = cam.proj(np.array([[PROP_X, 0, 0]]))
    H, W = img.shape[:2]
    mk = Image.new('L', (W, H), 0); ImageDraw.Draw(mk).polygon([tuple(p) for p in S], fill=255)
    m = np.asarray(mk) > 0
    yy, xx = np.mgrid[0:H, 0:W]
    m &= fr.z > z0[0] - 0.5
    img[m] = img[m] * 0.5 + hx('feae34') * 0.5
    rim = m & (((xx // 2 + yy // 2 + int(t * 90)) % 5) == 0)
    img[rim] = hx('fff4b0')

# =====================================================================
# BLDC (원리 그림): 6이빨 고정자 + 2극 자석 회전자 + 홀 센서 3개 + 구동 칩
# =====================================================================
B_RO, B_RI, B_TIP, B_MAG = 15.0, 12.6, 6.4, 5.6
B_X0, B_X1 = -5.0, 5.0
HALL_A = [math.pi / 2 + k * 2 * math.pi / 3 for k in range(3)]

def bldc_state(mt):
    th = 2 * math.pi * mt                        # 회전자 N 방향(α) = π/2 + th
    aN = math.pi / 2 + th
    step = int(math.floor((th + 1e-6) / (math.pi / 3))) % 6
    psi = math.pi / 2 + step * math.pi / 3 + math.pi / 2 + math.pi / 6   # 고정자 자기장(회전자보다 약 90° 앞)
    return aN, step, psi

def bldc_static():
    ms = []
    ring_pts = 40
    o = [uv(B_RO, a) for a in np.linspace(0, 2 * math.pi, ring_pts, endpoint=False)]
    ms.append(ext_x(o, B_X0 - 0.5, B_X0, 'can', oid=70))                       # 뒤판
    ms.append(lathe_x([(B_RO, B_X0), (B_RO, B_X1)], 40, 'can', close=False, oid=71))
    # PCB + 칩(아래)
    ms.append(box(1.2, 8.0, 26, 'pcb', oid=72).xf(T(2, -21.0, -7)))
    ms.append(box(1.4, 4.4, 4.4, 'ic', oid=73).xf(T(3.2, -21.0, -2.5)))
    for i in range(3):
        ms.append(box(1.4, 3.0, 2.4, 'ic', oid=74).xf(T(3.2, -21.0, -9 - i * 3.4)))
    return ms

def bldc_moving(mt):
    aN, step, psi = bldc_state(mt)
    ms = []
    lamp = lambda Pw: np.where(((Pw[:, 0] + 50) / 0.6) % 1 < 0.28, -1, 0)
    yoke = arc_poly(B_RI, B_RO - 0.7, 0, 2 * math.pi, 40)
    # 요크(고리)를 두 반쪽으로(오목 다각형 피하기)
    for h in range(2):
        ms.append(ext_x(arc_poly(B_RI, B_RO - 0.7, h * math.pi, (h + 1) * math.pi, 20), B_X0, B_X1, 'lam', pattern=lamp, oid=75))
    for k in range(6):
        a = k * math.pi / 3
        d = math.atan2(math.sin(a - psi), math.cos(a - psi))
        if abs(d) < math.pi / 2 - 0.05: mat = 'pS'          # 회전자 N을 끌어당김
        elif abs(d) > math.pi / 2 + 0.05: mat = 'pN'
        else: mat = 'lam'
        on = abs(abs(d) - math.pi / 2) > 0.3
        rot = lambda pts: [(x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)) for (x, y) in pts]
        tooth = [(B_TIP + 1.0, -1.4), (B_RI + 0.2, -1.4), (B_RI + 0.2, 1.4), (B_TIP + 1.0, 1.4)]
        sp = 0.42
        shoe = [(B_TIP + 1.0, -2.7)] + [(B_TIP * math.cos(t), B_TIP * math.sin(t)) for t in np.linspace(-sp, sp, 7)] + [(B_TIP + 1.0, 2.7)]
        ms.append(ext_x(rot(tooth), B_X0, B_X1, 'lam', pattern=lamp, oid=76))
        ms.append(ext_x(rot(shoe), B_X0, B_X1, mat if on else 'lam', pattern=lamp, oid=77 + k))
        coil = [(B_TIP + 1.5, -2.6), (B_RI - 0.3, -3.6), (B_RI - 0.3, 3.6), (B_TIP + 1.5, 2.6)]
        wpat = lambda Pw: np.where((np.hypot(Pw[:, 1], Pw[:, 2]) / 0.5) % 1 < 0.3, -1, 0)
        ms.append(ext_x(rot(coil), B_X0 - 1.0, B_X1 + 1.0, 'cophot' if on else 'copdk', pattern=wpat, oid=84 + k))
    # 회전자: 자석 반쪽 N(빨강)·S(파랑)
    ms.append(ext_x(arc_poly(1.2, B_MAG, aN - math.pi / 2, aN + math.pi / 2, 14), B_X0, B_X1, 'magN', oid=90))
    ms.append(ext_x(arc_poly(1.2, B_MAG, aN + math.pi / 2, aN + 3 * math.pi / 2, 14), B_X0, B_X1, 'magS', oid=91))
    ms.append(lathe_x([(1.2, B_X0 - 2), (1.2, B_X1 + 4)], 10, 'steel', oid=92))
    # 홀 센서(앞면, 이빨 사이)
    for k, a in enumerate(HALL_A):
        on = math.cos(a - aN) > 0
        p = P3(B_X1 + 0.9, B_TIP + 0.4, a)
        ms.append(box(1.6, 1.6, 1.6, 'yellow' if on else 'ic', oid=95 + k).xf(T(*p)))
    return ms

# =====================================================================
# 카메라
# =====================================================================
def oshot(target, yaw, elev, half, dist=400.0):
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    fov = 2 * math.degrees(math.atan(half / dist))
    return (tuple(np.asarray(target, float) + d * dist), tuple(target), fov)

def lift(sh, px, H=480):
    """그림을 화면에서 px칸 아래로(양수) 옮김: 목표점을 카메라 위 방향으로."""
    e = np.asarray(sh[0], float); tg = np.asarray(sh[1], float); fv = sh[2]
    d = e - tg; dist = np.linalg.norm(d); f = -d / dist
    r = np.cross(f, (0.0, 1.0, 0.0)); r /= np.linalg.norm(r); up = np.cross(r, f)
    ortho = dist * math.tan(math.radians(fv) / 2); ppu = round((H / 2) / ortho * 2) / 2
    w = px / ppu
    return (tuple(e + up * w), tuple(tg + up * w), fv)

def drift(sh, t, ax=0.3, ay=0.2):
    e, tg, fv = sh
    o = np.array([ax * math.sin(t * 0.7), ay * math.sin(t * 0.53 + 1.0), 0.0])
    return (tuple(np.asarray(e) + o), tuple(np.asarray(tg) + o), fv)

# 화면 중심(원본 y 240)에서 그림 중심을 원본 y 약 255로(자막 0~150, 가림 440~)
SHOT = {
    'real':  lift(oshot((-4.0, -2.0, 0.0), 45, 30, 30.0), 24),
    'mag':   lift(oshot((-1.0, 0.0, 0.0), 45, 14.4775, 25.0), 14),
    'rot':   lift(oshot((0.0, 0.0, 0.0), 45, 30.0, 17.0), 14),
    'com':   lift(oshot((8.0, 0.0, 0.0), 45, 30.0, 15.0), 14),
    'end':   lift(oshot((6.0, 0.0, 0.0), 90, 14.4775, 23.0), 16),
    'end0':  lift(oshot((6.0, 0.0, 0.0), 90, 0.0, 22.0), 16),
    'end3':  lift(oshot((6.0, 0.0, 0.0), 90, 0.0, 20.0), 16),
    'bldc':  lift(oshot((0.0, -3.0, 0.0), 90, 14.4775, 34.0), 14),
}
def camof(sh): return Cam(sh[0], sh[1], fov=sh[2])
def blend(a, b, k): return cam_blend(a, b, 1 - (1 - min(1, max(0, k))) ** 3)
def shb(a, b, k):
    """카메라 자리(shot) 사이를 smoothstep으로 천천히 시작·끝나게 섞음."""
    e = ease(k)
    return (tuple(lerp(a[0], b[0], e)), tuple(lerp(a[1], b[1], e)), float(lerp(a[2], b[2], e)))
LIGHT_END = np.array([0.62, 0.62, 0.48]); LIGHT_END = LIGHT_END / np.linalg.norm(LIGHT_END)
def rend(ms, cam, light=None): return render(ms, cam, M, bg=BG, light=LIGHT if light is None else light)

# =====================================================================
# 2D 덧그림
# =====================================================================
_GL = {}
GF = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts', 'Galmuri11-Bold.ttf')
def glyphs(s):
    if s in _GL: return _GL[s]
    f = ImageFont.truetype(GF, 11)
    im = Image.new('L', (len(s) * 12 + 8, 16), 0); d = ImageDraw.Draw(im); d.fontmode = '1'; d.text((1, 1), s, font=f, fill=255)
    a = np.asarray(im) > 127; ys, xs = np.nonzero(a)
    if len(xs): ys = ys - ys.min(); xs = xs - xs.min()
    _GL[s] = (ys, xs); return ys, xs

def ptext(img, s, x, y, col, box=None, center=True):
    ys, xs = glyphs(s)
    if len(xs) == 0: return
    w = xs.max() + 1; h = ys.max() + 1
    x = int(round(x - (w / 2 if center else 0))); y = int(round(y - h / 2))
    H, W = img.shape[:2]
    if box is not None:
        img[max(0, y - 3):y + h + 3, max(0, x - 4):x + w + 4] = INK
        img[max(0, y - 2):y + h + 2, max(0, x - 3):x + w + 3] = box
    else:
        for (oy, ox) in ((1, 0), (0, 1), (1, 1), (-1, 0), (0, -1)):
            Y = ys + y + oy; X = xs + x + ox; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W); img[Y[ok], X[ok]] = INK
    Y = ys + y; X = xs + x; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W); img[Y[ok], X[ok]] = col

def star(img, x, y, k, col=None, r0=2, r1=10):
    col = YEL if col is None else col
    H, W = img.shape[:2]
    r = r0 + (r1 - r0) * k
    for j, a in enumerate(np.linspace(0, 2 * math.pi, 8, endpoint=False)):
        rr = r if j % 2 == 0 else r * 0.6
        line2(img, x + 2 * math.cos(a), y + 2 * math.sin(a), x + rr * math.cos(a), y + rr * math.sin(a), INK if k > 0.75 else col)
    if k < 0.5 and 1 <= x < W - 2 and 1 <= y < H - 2:
        img[int(y) - 1:int(y) + 2, int(x) - 1:int(x) + 2] = WHT

def sparks(img, x, y, seed, n=5, r=6, col=None):
    col = hx('ffd060') if col is None else col
    for i in range(n):
        a = hash01(seed * 7 + i, 1) * 2 * math.pi; d = 2 + hash01(seed * 7 + i, 2) * r
        put(img, x + d * math.cos(a), y + d * math.sin(a), col)
        put(img, x + (d - 1) * math.cos(a), y + (d - 1) * math.sin(a), WHT)

def arc_arrow(img, cxp, cyp, r, a0, a1, col, sy=1.0):
    """화면 각(반시계 +) a0→a1 호 화살표."""
    n = 22; A = np.linspace(a0, a1, n)
    pts = [(cxp + r * math.cos(a), cyp - r * math.sin(a) * sy) for a in A]
    for (o, cc) in ((1, INK), (0, col)):
        for i in range(n - 1):
            for w in range(2):
                line2(img, pts[i][0] + o, pts[i][1] + o + w, pts[i + 1][0] + o, pts[i + 1][1] + o + w, cc)
    x1, y1 = pts[-1]; x0, y0 = pts[-3]; ang = math.atan2(y1 - y0, x1 - x0)
    for (o, cc) in ((1, INK), (0, col)):
        for s in (-1, 1):
            for w in range(2):
                line2(img, x1 + o, y1 + o + w, x1 - 7 * math.cos(ang + s * 0.6) + o, y1 - 7 * math.sin(ang + s * 0.6) + o + w, cc)

def proj(cam, P):
    S, Z = cam.proj(np.asarray(P, float).reshape(-1, 3)); return S

def comm_inset(img, cx0, cy0, R, theta, N, commutate=True, theta_fix=0.0, flash=0.0, title='정류자', src=None):
    """끝에서 본 정류자 확대 그림(2D): 조각 색 = 닿은 브러시(+ 빨강, - 파랑), 틈, 브러시."""
    H, W = img.shape[:2]
    if src is not None:   # 확대 출처까지 점선
        sx, sy = src; ang = math.atan2(sy - cy0, sx - cx0)
        for sg in (-1, 1):
            px = cx0 + R * math.cos(ang + sg * 1.25); py = cy0 + R * math.sin(ang + sg * 1.25)
            line2(img, px, py, sx, sy, WHT, dash=2)
        circle2(img, sx, sy, 5, INK, 2); circle2(img, sx, sy, 4, YEL, 1)
    yy, xx = np.mgrid[0:H, 0:W]; dx = xx - cx0; dy = cy0 - yy; d = np.hypot(dx, dy); a = np.arctan2(dy, dx)
    disk = d <= R
    img[disk] = hx('0e1222')
    V = seg_volts(theta, N, commutate, theta_fix)
    gap = math.radians(16)
    r0, r1 = 0.30 * R, 0.62 * R
    ring = disk & (d >= r0) & (d <= r1)
    rel = (a - theta - GAP0) % (2 * math.pi)
    k = np.floor(rel / (2 * math.pi / N)).astype(int) % N
    inner = (rel % (2 * math.pi / N))
    isgap = (inner < gap / 2) | (inner > 2 * math.pi / N - gap / 2)
    cols = {1.0: hx('e43b44'), 0.0: hx('2f6db8'), 0.5: hx('c28569')}
    for kk in range(N):
        m = ring & (k == kk) & ~isgap
        img[m] = cols[float(V[kk])]
        hi = m & (d > r1 - 2)
        img[hi] = np.minimum(255, cols[float(V[kk])] * 1.35 + 30)
    img[ring & isgap] = INK
    img[disk & (d < r0)] = hx('262b44')
    img[disk & (d < 3)] = hx('8b9bb4')
    # 브러시: 위(+) 아래(-)
    for s, col, sg in ((1, hx('e43b44'), '+'), (-1, hx('2f6db8'), '-')):
        y0 = cy0 - s * (r1 + 1); y1 = cy0 - s * (R - 3)
        ya, yb = (int(min(y0, y1)), int(max(y0, y1)))
        img[ya - 1:yb + 2, int(cx0) - 6:int(cx0) + 7] = INK
        img[ya:yb + 1, int(cx0) - 5:int(cx0) + 6] = hx('262630')
        img[ya:yb + 1, int(cx0) - 5:int(cx0) - 3] = hx('50505c')
        ptext(img, sg, cx0 + 13, (ya + yb) / 2, col, box=hx('0e1222'))
        if flash > 0:
            ff = 1 - flash
            star(img, cx0, cy0 - s * r1, ff, r1=9)
    # 테두리
    circle2(img, cx0, cy0, R + 2, INK, 2); circle2(img, cx0, cy0, R, YEL, 2)
    ptext(img, title, cx0, cy0 - R - 8, YEL, box=hx('181425'))
    if not commutate:
        for o in range(-1, 2):
            line2(img, cx0 - R * 0.6 + o, cy0 - R * 0.6, cx0 + R * 0.6 + o, cy0 + R * 0.6, REDc)
            line2(img, cx0 + R * 0.6 + o, cy0 - R * 0.6, cx0 - R * 0.6 + o, cy0 + R * 0.6, REDc)

def coil_flow(img, cam, theta, poles, q, t, N):
    """전류가 흐르는 코일 끝면 둘레를 도는 노란 점(세기·방향 = 극성)."""
    w0, w1 = (2.0, 2.4) if N == 3 else (2.3, 2.75)
    rect = [(2.6, -w0), (4.15, -w1), (4.15, w1), (2.6, w0)]
    L = [math.hypot(rect[(i + 1) % 4][0] - rect[i][0], rect[(i + 1) % 4][1] - rect[i][1]) for i in range(4)]
    tot = sum(L)
    for j, p in enumerate(poles):
        qq = q[j]
        if abs(qq) < 0.1: continue
        nd = 5 if abs(qq) > 0.75 else 3
        for k in range(nd):
            sp = (k / nd + np.sign(qq) * t * (0.9 if abs(qq) > 0.75 else 0.45)) % 1.0
            dd = sp * tot; i = 0
            while dd > L[i]: dd -= L[i]; i += 1
            f = dd / L[i]; a0, b0 = rect[i], rect[(i + 1) % 4]
            r_, t_ = a0[0] + (b0[0] - a0[0]) * f, a0[1] + (b0[1] - a0[1]) * f
            ang = p + theta + math.atan2(t_, r_); rr = math.hypot(r_, t_)
            S = proj(cam, [P3(6.5, rr, ang)])[0]
            x, y = int(round(S[0])), int(round(S[1]))
            img[y - 2:y + 2, x - 2:x + 2] = INK
            img[y - 1:y + 1, x - 1:x + 1] = YEL

def ns_labels(img, cam, x=6.2):
    S = proj(cam, [P3(x, 7.85, math.pi / 2), P3(x, 7.85, 3 * math.pi / 2)])
    ptext(img, 'N', S[0][0], S[0][1], WHT, box=hx('a22633'))
    ptext(img, 'S', S[1][0], S[1][1], WHT, box=hx('124e89'))

def pole_labels(img, cam, theta, poles, q, x=6.6, r=5.0):
    for j, p in enumerate(poles):
        if abs(q[j]) < 0.1: continue
        S = proj(cam, [P3(x, r, p + theta)])[0]
        ptext(img, 'N' if q[j] > 0 else 'S', S[0], S[1], WHT, box=hx('be4a2f') if q[j] > 0 else hx('2f6db8'))

def field_lines(img, cam, t, x=6.4):
    """자석 N→S 자기장(점선이 아래로 흐름) — 회전자 양옆으로."""
    for u0 in (-6.7, 6.7):
        P = [np.array([x, 4.2, -u0]), np.array([x, -4.2, -u0])]
        S = proj(cam, P)
        n = int(abs(S[1][1] - S[0][1]))
        for i in range(n):
            if ((i - t * 40) // 4) % 3 == 0:
                put(img, S[0][0] + (S[1][0] - S[0][0]) * i / max(n, 1), S[0][1] + (S[1][1] - S[0][1]) * i / max(n, 1), hx('86c8f0'))

# =====================================================================
# 장면
# =====================================================================
def scene_side(theta, q, N=3):
    ms = list(cached('back', backdrop)) + list(cached('side', lambda: motor_static(CLIPZ)))
    ms += rotor3(theta, q=q) if N == 3 else rotor2(theta, q=q)
    return ms

def backdrop_end():
    def wallz(Pw):
        gx = np.abs(((Pw[:, 2] / 26) + 0.5) % 1 - 0.5) < 0.02
        gy = np.abs(((Pw[:, 1] / 22) + 0.5) % 1 - 0.5) < 0.02
        return np.where(gx | gy, -2, -1)
    def matp(Pw):
        gx = (np.abs(((Pw[:, 0] / 10) + 0.5) % 1 - 0.5) < 0.04) | (np.abs(((Pw[:, 2] / 10) + 0.5) % 1 - 0.5) < 0.04)
        return np.where(gx, -2, -1)
    ms = [box(4, 300, 500, 'wallm', pattern=wallz, outline=False, oid=902).xf(T(-97, 80, 0))]
    ms.append(box(300, 4, 300, 'mat', pattern=matp, outline=False, oid=900).xf(T(-40, -26, 0)))
    ms.append(box(14, 3.0, 12, 'trim', oid=60).xf(T(-2, -11.6, 0)))
    ms.append(box(5, 9.0, 5, 'trim', oid=61).xf(T(-2, -17.6, 0)))
    ms.append(box(20, 2.0, 15, 'trim', oid=62).xf(T(-2, -23.0, 0)))
    return ms

def scene_end(theta, q, N, back=True):
    ms = (list(cached('backe', backdrop_end)) if back else []) + list(cached('end', lambda: motor_static(CLIPX)))
    ms += rotor3(theta, q=q) if N == 3 else rotor2(theta, q=q)
    return ms

def real_frame(cx, cam, blur=4):
    """실제 속도: 한 프레임(1/30초)에 6.8바퀴 → 여러 장을 겹쳐 흐릿하게."""
    acc = None
    for j in range(blur):
        th = DIR3 * 2 * math.pi * (RPM / 60) * (cx.t + j / (blur * 30.0) * 0.37)
        ms = list(cached('back', backdrop)) + list(cached('side', lambda: motor_static(CLIPZ))) + rotor3(th, q=pole_q(th, 3), blades=False)
        fr = rend(ms, cam)
        wires(fr)
        acc = fr.col.copy() if acc is None else acc + fr.col
    return acc / blur, fr

def brush_pts(cam, side=True):
    return proj(cam, [[BR_X, COM_R + 0.1, 0.0], [BR_X, -COM_R - 0.1, 0.0]])

def beat_k(cx, L=0.16):
    return cx.beat_since / L if cx.beat_since < L else None

def draw_real(cx):
    k = cx.u / cx.seg_len
    sh = drift(SHOT['real'], cx.t, 0.5, 0.35)
    cam = Cam(sh[0], sh[1], fov=sh[2] * (1 - 0.04 * k))
    img, fr = real_frame(cx, cam)
    prop_blur(img, fr, cam, cx.t)
    B = brush_pts(cam)
    for i, (x, y) in enumerate(B):
        sparks(img, x, y, int(cx.t * 30) + i * 13, n=4, r=5)
    kk = beat_k(cx)
    if kk is not None:
        for (x, y) in B: star(img, x, y, kk, r1=11)
    # 회전 방향 화살표(프로펠러 쪽)
    S = proj(cam, [[PROP_X, 0, 0]])[0]
    a = -cx.t * 9
    arc_arrow(img, S[0], S[1], 30, a, a + 1.6, YEL, sy=0.9)
    cx.tag_xy = None
    return img

PARTS_ORDER = ['mag', 'rot', 'com']
def draw_parts(cx):
    u, b = cx.u, cx.beat
    i = min(2, int(u / (4 * b)))
    nb = mv_beats(cx)
    prev = SHOT['real'] if i == 0 else SHOT[PARTS_ORDER[i - 1]]
    cam = glide_cam(drift(prev, cx.t, 0.2, 0.15), drift(SHOT[PARTS_ORDER[i]], cx.t, 0.2, 0.15), (u - 4 * b * i) / (nb * b))   # 마디 첫 박부터 nb박 동안 천천히
    th = theta_of(cx.mt, 3); q = pole_q(th, 3)
    fr = rend(scene_side(th, q), cam); img = fr.col
    wires(fr)
    if i == 0:
        S = proj(cam, [[0, 7.85, -2.0], [0, -7.85, -2.0]])
        ptext(img, 'N', S[0][0], S[0][1], WHT, box=hx('a22633'))
        ptext(img, 'S', S[1][0], S[1][1], WHT, box=hx('124e89'))
    if i == 1:
        S = proj(cam, [[0, 0, 0]])[0]
        arc_arrow(img, S[0], S[1], 46, -th * 0 + 2.2, 2.2 + 1.3, YEL, sy=0.55)
    kk = beat_k(cx)
    B = brush_pts(cam)
    if kk is not None:
        sb = 0 if (round(cx.mt * 6) % 2 == 0) else 1
        for j, (x, y) in enumerate(B): star(img, x, y, kk, r1=12 if i == 2 else 8)
        if i < 2:
            S = proj(cam, [[0, 0, 0]])[0]
            star(img, S[0] + (30 if i == 0 else 0), S[1] - 36, kk, col=hx('ffa040'), r1=7)
    cx.tag_xy = TAG_XY
    return img

def end_overlay(img, cx, cam, theta, q, N, poles, commutate=True, theta_fix=0.0, inset=True, arrow=True):
    ns_labels(img, cam)
    pole_labels(img, cam, theta, poles, q)
    field_lines(img, cam, cx.t)
    S = proj(cam, [[6.0, 0, 0]])[0]
    if arrow and commutate:
        a0 = 0.6 + (theta % (2 * math.pi)) * 0
        d = DIR3 if N == 3 else DIR2
        arc_arrow(img, S[0], S[1], 70, (2.5 if d > 0 else 0.64), (2.5 + 1.0 * d if d > 0 else 0.64 - 1.0), YEL)
    kk = beat_k(cx)
    if inset:
        comm_inset(img, 218, 360, 33, theta, N, commutate, theta_fix, flash=(1 - kk) if (kk is not None and commutate) else 0.0,
                   src=proj(cam, [[COM_X1, 0, 0]])[0])
    coil_flow(img, cam, theta, poles, q, cx.t, N)
    # 부품 이름(브러시)
    Bt = proj(cam, [[BR_X, COM_R + 1.2, 0.0]])[0]
    line2(img, Bt[0] + 4, Bt[1] - 2, Bt[0] + 26, Bt[1] - 14, WHT)
    ptext(img, '브러시', Bt[0] + 44, Bt[1] - 16, WHT, box=hx('262b44'))
    if kk is not None:
        B = proj(cam, [[COM_X1, COM_R + 0.6, 0.0], [COM_X1, -COM_R - 0.6, 0.0]])
        for (x, y) in B: star(img, x, y, kk, r1=9)
        if commutate:
            for j, p in enumerate(poles):
                if abs(q[j]) > 0.75:
                    P = proj(cam, [P3(6.6, ROT_R + 0.4, p + theta)])[0]
                    star(img, P[0], P[1], kk, col=hx('ffa040'), r1=8)

def draw_flip(cx):
    u, b = cx.u, cx.beat
    th = theta_of(cx.mt, 2); q = pole_q(th, 2)
    cam = glide_cam(drift(SHOT['com'], cx.t, 0.12, 0.08), drift(SHOT['end'], cx.t, 0.12, 0.08), u / (mv_beats(cx) * b))   # 끝까지 end 장면(다음 구간과는 core가 이어 줌)
    fr = rend(scene_end(th, q, 2), cam, LIGHT_END); img = fr.col
    end_overlay(img, cx, cam, th, q, 2, POLES2, inset=u >= 4 * b)
    cx.tag_xy = TAG_XY
    return img

def draw_twist(cx):
    # 전류 고정: 회전자는 평형점(극이 반대 자석을 봄) 둘레로 흔들림. 끝점이 박 위.
    q = np.array([1.0, -1.0])
    th_eq = 3 * math.pi / 2 - POLES2[0]
    th = th_eq + math.radians(70) * math.cos(2 * math.pi * cx.ph)
    sh = drift(SHOT['end0'], cx.t, 0.1, 0.06); cam = camof(sh)
    fr = rend(scene_end(th, q, 2), cam, LIGHT_END); img = fr.col
    end_overlay(img, cx, cam, th, q, 2, POLES2, commutate=False, theta_fix=0.0, inset=True, arrow=False)
    kk = beat_k(cx, 0.2)
    if kk is not None:
        S = proj(cam, [[6.0, 0, 0]])[0]
        side = 1 if math.cos(2 * math.pi * cx.ph) > 0 else -1
        x, y = S[0] - side * 62, S[1] - 40
        for o in range(-1, 2):
            line2(img, x - 8 + o, y - 8, x + 8 + o, y + 8, REDc); line2(img, x + 8 + o, y - 8, x - 8 + o, y + 8, REDc)
        star(img, x, y, kk, col=REDc, r1=13)
    cx.tag_xy = TAG_XY
    return img

def draw_three(cx):
    u, b = cx.u, cx.beat
    th = theta_of(cx.mt, 3); q = pole_q(th, 3)
    cam = glide_cam(drift(SHOT['end0'], cx.t, 0.1, 0.07), drift(SHOT['end3'], cx.t, 0.1, 0.07), u / (mv_beats(cx) * b))
    fr = rend(scene_end(th, q, 3), cam, LIGHT_END); img = fr.col
    end_overlay(img, cx, cam, th, q, 3, POLES3)
    # 전환 횟수 계(박마다 +1)
    n = int(round(cx.mt * 6 - 1e-6)) if u >= 0 else 0
    n = max(0, int(math.floor(u / b + 1e-6)))
    ptext(img, f'전환 {n}번', 46, 170, YEL, box=hx('181425'))
    ptext(img, f'{n / 6:.1f}바퀴', 46, 186, WHT, box=hx('181425'))
    cx.tag_xy = TAG_XY
    return img

def draw_bldc(cx):
    u, b = cx.u, cx.beat
    cam = glide_cam(drift(SHOT['end3'], cx.t, 0.15, 0.1), drift(SHOT['bldc'], cx.t, 0.15, 0.1), u / (mv_beats(cx) * b))
    ms = list(cached('backe', backdrop_end)) + list(cached('bldcs', bldc_static)) + bldc_moving(cx.mt)
    fr = rend(ms, cam, LIGHT_END); img = fr.col
    aN, step, psi = bldc_state(cx.mt)
    # 칩→코일 화살표, 홀 센서 이름
    S = proj(cam, [P3(B_X1 + 1, B_TIP + 0.4, a) for a in HALL_A] + [[4, -21.0, -2.5]] + [[B_X1, 0, 0]])
    kk = beat_k(cx)
    for k in range(3):
        on = math.cos(HALL_A[k] - aN) > 0
        ptext(img, 'H' + str(k + 1), S[k][0] + (10 if k != 0 else 0), S[k][1] - (10 if k == 0 else -8), YEL if on else hx('8b9bb4'), box=hx('181425'))
    # 이번 박에 바뀐 홀 센서
    if kk is not None:
        prev = bldc_state(cx.mt - 1 / 6 + 1e-4)[0]
        for k in range(3):
            if (math.cos(HALL_A[k] - aN) > 0) != (math.cos(HALL_A[k] - prev) > 0):
                star(img, S[k][0], S[k][1], kk, r1=11)
        star(img, S[3][0], S[3][1], kk, col=hx('63c74d'), r1=8)
    ptext(img, '구동 칩', S[3][0] - 40, S[3][1], hx('63c74d'), box=hx('181425'))
    c0 = S[4]
    arc_arrow(img, c0[0], c0[1], 44, 2.4, 3.6, YEL)
    cx.tag_xy = TAG_XY
    return img

def draw3(cx):
    sid = cx.seg['id']
    if sid in ('real', 'loop'): return draw_real(cx)
    if sid == 'parts': return draw_parts(cx)
    if sid == 'flip': return draw_flip(cx)
    if sid == 'twist': return draw_twist(cx)
    if sid == 'three': return draw_three(cx)
    return draw_bldc(cx)
