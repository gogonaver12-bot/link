"""자전거 변속기 편(2세대, 3D 도트). 단위 1 = 1mm. 뒷바퀴 축 = 원점, x = 앞, y = 위, z = 오른쪽(체인 쪽).
실제 비율 근거
  바퀴 700×25C 둘레 2,105mm (Garmin 바퀴 둘레표) → 바깥 반지름 335mm, 림(BSD 622) 반지름 311mm
  체인 피치 1/2인치 = 12.7mm (Wikipedia Bicycle chain) → 톱니 피치원 지름 = 12.7 / sin(180°/N)
  앞 체인링 50/34T(컴팩트), 뒤 카세트 11-32T 11단(11·12·13·14·16·18·20·22·25·28·32, Shimano CS-R7000), 톱니 간격 3.74mm
  체인스테이 410mm, BB 낮춤 70mm, 크랭크 172.5mm, 케이지 풀리 11T 중심 거리 72mm (그림용 예시)
  체인 길이는 50×32에서 케이지가 앞으로 40° 되게 정하고, 매 프레임 '체인 길이 = 그대로'가 되도록 케이지 각을 풀어서 그림(실제 원리).
노래: beats/s-bike 90bpm 15마디(40초, 원래 128bpm을 느리게). 한 사이클 = 크랭크 1바퀴 = 2박(케이던스 45rpm, 페달 한 발 = 1박)."""
import numpy as np, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import *
from PIL import Image, ImageDraw, ImageFont

ENGINE3 = True
SCENE_Y = 120
LOOP_MODE = 'cycle'
BPM = 90                                  # beats/s-bike
BEAT = 60 / BPM
BEAT_FLASH = 1.8   # 부드러운 움직임이라 박 번쩍임을 조금 세게(박자 강세 검사 2.5 이상)
CYCLE_BEATS = 2
REAL_PERIOD = CYCLE_BEATS * BEAT          # 1.333초 = 45rpm(예시 케이던스, 페달 한 발 = 1박)
CADENCE = round(60 / REAL_PERIOD)
NEXT_TEXT = '다음 원리: 에어백은 어떻게 0.03초 만에 터질까?'

TC = {'ring': (200, 110, 30), 'chain': (90, 100, 130), 'cas': (40, 120, 190), 'rd': (190, 60, 60), 'cable': (110, 80, 190),
      'cage': (40, 140, 110), 'low': (60, 150, 70), 'stop': (200, 40, 70)}
SEGMENTS = [
    dict(id='real', bars=1, slow=1, label='실제 속도', sub=f'케이던스 {CADENCE}rpm · 50×11T',
         caps=[(0, '페달 한 바퀴에', '9.6m 간다?', 'One pedal turn: 9.6 m?')]),
    dict(id='parts', bars=2, slow=2, sub='드라이브 쪽 · 체인 따라가기',
         caps=[(0, '앞 톱니 체인링이', '체인을 끌고', 'The chainring pulls the chain'),
               (4, '체인이 뒤 톱니', '카세트를 돌린다', 'The chain turns the cassette')],
         tags=[(0, 2, '체인링 50T|CHAINRING', TC['ring']), (2, 4, '체인 12.7mm 피치|CHAIN', TC['chain']),
               (4, 6, '카세트 11~32T|CASSETTE', TC['cas']), (6, 8, '뒷변속기|REAR DERAILLEUR', TC['rd'])]),
    dict(id='ratio', bars=2, slow=2, sub='50T × 11T · 700×25C 바퀴',
         caps=[(0, '기어비 =', '앞 톱니 ÷ 뒤 톱니', 'Ratio = front ÷ rear teeth'),
               (4, '50 ÷ 11 = 4.5', '페달 1번에 바퀴 4.5번', '1 pedal turn = 4.5 wheel turns')],
         tags=[(0, 8, '4.5 : 1|GEAR RATIO', TC['ring'])]),
    dict(id='cable', bars=2, slow=2, sub='뒷변속기 확대 · 바깥 케이지 절개',
         caps=[(0, '레버를 당기면', '케이블이 당겨지고', 'The lever pulls the cable'),
               (4, '평행사변형이', '풀리를 옆으로!', 'A parallelogram swings it sideways')],
         tags=[(0, 4, '변속 케이블|SHIFT CABLE', TC['cable']), (4, 8, '평행사변형 링크|PARALLELOGRAM', TC['rd'])]),
    dict(id='climb', bars=2, slow=4, sub='카세트 확대 · 바퀴는 숨김',
         caps=[(0, '페달을 밟는 동안', '체인이 옆 톱니로 척', 'While pedalling, it hops over'),
               (4, '반전! 페달 멈추면', '기어가 안 바뀐다', 'Twist: stop pedalling, no shift')],
         tags=[(0, 4, '가이드 풀리|GUIDE PULLEY', TC['cas']), (4, 6, '멈춤: 체인 그대로|STOPPED', TC['stop']),
               (6, 8, '밟자마자 척!|PEDAL = SHIFT', TC['low'])]),
    dict(id='slack', bars=2, slow=2, sub='케이지 옆모습 · 바퀴는 숨김',
         caps=[(0, '큰 톱니엔 체인이', '더 많이 필요하다', 'Big cogs need more chain'),
               (4, '스프링 케이지가', '남는 체인을 감는다', 'A sprung cage takes up slack')],
         tags=[(0, 4, '케이지 앞으로|CAGE SWINGS FORWARD', TC['cage']), (4, 8, '스프링 케이지|SPRUNG CAGE', TC['cage'])]),
    dict(id='light', bars=2, slow=1, sub='34T × 32T · 오르막 기어',
         caps=[(0, '오르막엔 34×32', '기어비 1.06', 'Climbing gear: 34/32 = 1.06'),
               (4, '페달 1바퀴에 2.2m', '대신 힘은 약 1/4.3', '2.2 m a turn, ~1/4.3 the force')],
         tags=[(0, 8, '1.06 : 1|CLIMBING GEAR', TC['low'])]),
    dict(id='work', bars=1, slow=1, label='일 = 힘 × 거리', sub='100m 갈 때 (힘은 34×32 = 1)',
         caps=[(0, '페달 횟수 × 힘', '일은 그대로!', 'Turns × force: the same work'),
               (2, '기어는 힘을', '나눠 쓰는 장치', 'Gears split the effort')]),
    dict(id='end', bars=1, slow=1, no_snap=True, label='자전거 변속기', sub='체인링 · 카세트 · 뒷변속기'),
]
SFX = {
    'real': [(0.0, 'whoosh', 0.55), (0.5, 'whoosh', 0.45), (0.25, 'tick', 0.3), (0.75, 'tick', 0.3)],
    'parts': [(0.0, 'clunk', 0.5), (0.25, 'tick', 0.6), (0.5, 'tick', 0.6), (0.75, 'tick', 0.6)],
    'ratio': [(0.0, 'hit', 0.6), (0.25, 'tick', 0.7), (0.5, 'hit', 0.5), (0.75, 'tick', 0.7)],
    'cable': [(0.0, 'whoosh', 0.4), (0.25, 'click', 0.9), (0.5, 'whoosh', 0.4), (0.75, 'click', 0.9)],
    'climb': [(0.0, 'whoosh', 0.5), (0.125, 'clunk', 0.8), (0.25, 'clunk', 0.8), (0.375, 'clunk', 0.8), (0.5, 'click', 1.0),
              (0.625, 'buzz', 0.35), (0.75, 'clunk', 1.0), (0.875, 'clunk', 0.8)],
    'slack': [(0.0, 'tick', 0.5), (0.25, 'clunk', 0.8), (0.5, 'hiss', 0.5), (0.75, 'tick', 0.5)],
    'light': [(0.0, 'hit', 0.5), (0.5, 'hit', 0.5), (0.25, 'tick', 0.3), (0.75, 'tick', 0.3)],
    'work': [(0.0, 'clunk', 0.8), (0.5, 'clunk', 0.8)],
    'end': [(0.0, 'whoosh', 0.4), (0.5, 'whoosh', 0.3)],
}

# =====================================================================
# 재료
# =====================================================================
M = dict(MATS)
M.update({
    'cog':   ramp('181425', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff'),
    'cogh':  ramp('3e2731', '733e39', 'be4a2f', 'feae34', 'fee761', 'ffffff'),   # 지금 체인이 걸린 톱니
    'cogl':  ramp('193c3e', '265c42', '3e8948', '63c74d', 'a8f0a0', 'ffffff'),   # 가벼운 기어 강조
    'ringm': ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'dfe6f0'),   # 체인링(검정 아노다이징)
    'frame': ramp('3e2731', '733e39', 'a22633', 'e43b44', 'f6757a', 'ffb49a'),   # 빨간 프레임
    'tire':  ramp('08080c', '101016', '181425', '262b44', '3a4466', '5a6988'),
    'rim':   ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),
    'rd':    ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),   # 변속기 몸통
    'rdl':   ramp('262b44', '5a6988', '8b9bb4', 'c0cbdc', 'dfe6f0', 'ffffff'),   # 링크(은색)
    'rdh':   ramp('3e2731', '733e39', 'be4a2f', 'f77622', 'feae34', 'ffffff'),   # 움직이는 링크 강조
    'cage':  ramp('193c3e', '265c42', '3e8948', '63c74d', 'a8f0a0', 'ffffff'),
    'pul':   ramp('08080c', '181425', '262b44', '3a4466', '5a6988', '8b9bb4'),
    'shoe':  ramp('181425', '262b44', '3a4466', 'ead4aa', 'ffffff', 'ffffff'),
    'mat':   ramp('080b18', '0e1326', '141b34', '1a2442', '222e54', '2e3c6a'),
    'cutg':  ramp('3e2731', '5a3a3a', '733e39', 'b86f50', 'e4a672', 'ead4aa'),
})
M['_shiny'] = set(MATS['_shiny']) | {'cog', 'cogh', 'cogl', 'rdl', 'rim'}

# =====================================================================
# 치수(mm)
# =====================================================================
PITCH = 12.7
def PR(n): return PITCH / (2 * math.sin(math.pi / n))     # 피치원 반지름
COGS = [11, 12, 13, 14, 16, 18, 20, 22, 25, 28, 32]
SPACING = 3.74
def cog_z(i): return 62.0 - i * SPACING                    # 11T가 가장 바깥
BB = np.array([404.0, -70.0])
Z_RING = {50: 46.0, 34: 41.4}
CRANK = 172.5
R_TIRE = 2105 / (2 * math.pi)                              # 335.0
FLOOR = -R_TIRE
R_PUL = PR(11)                                             # 22.5
CAGE_L = 72.0
B0 = np.array([-16.0, -40.0, 76.0])                        # B 너클(행어 아래)

def cogf_teeth(c):
    """카세트 위치(소수 가능) → 잇수(보간)."""
    c = min(10.0, max(0.0, c)); i = int(math.floor(c)); f = c - i
    if i >= 10: return float(COGS[10])
    return COGS[i] * (1 - f) + COGS[i + 1] * f
def cogf_z(c): return cog_z(min(10.0, max(0.0, c)))
def guide_xy(c):
    """가이드 풀리 중심(평행사변형이 비스듬히 움직여 톱니 크기를 따라감)."""
    R = PR(cogf_teeth(c))
    return np.array([-0.30 * R - 8.0, -(R + 8.0 + R_PUL)])

# ---------- 체인 길(원 4개를 감는 벨트) ----------
def belt(circles):
    """circles: [(cx, cy, r, d, z)] 체인이 가는 순서, d=+1 반시계, -1 시계. 반환: 조각 목록."""
    n = len(circles); tang = []
    for i in range(n):
        ax, ay, ra, da, za = circles[i]; bx, by, rb, db, zb = circles[(i + 1) % n]
        Dx, Dy = bx - ax, by - ay; L = math.hypot(Dx, Dy); k = db * rb - da * ra
        al = math.atan2(Dy, Dx); th = al - math.asin(max(-1.0, min(1.0, k / L)))
        nl = (-math.sin(th), math.cos(th))
        pa = (ax - da * ra * nl[0], ay - da * ra * nl[1]); pb = (bx - db * rb * nl[0], by - db * rb * nl[1])
        tang.append((pa, pb, za, zb))
    pieces = []
    for i in range(n):
        cxx, cyy, r, d, z = circles[i]
        pin = tang[i - 1][1]; pout = tang[i][0]
        a0 = math.atan2(pin[1] - cyy, pin[0] - cxx); a1 = math.atan2(pout[1] - cyy, pout[0] - cxx)
        sw = d * ((d * (a1 - a0)) % (2 * math.pi))
        pieces.append(('arc', (cxx, cyy), r, a0, sw, z))
        pa, pb, za, zb = tang[i]
        pieces.append(('line', pa, pb, za, zb))
    return pieces

def piece_len(p):
    if p[0] == 'arc': return abs(p[2] * p[4])
    return math.hypot(p[2][0] - p[1][0], p[2][1] - p[1][1])

def chain_circles(nf, cc, cg, phi, ztr=None):
    """nf 앞 잇수, cc 체인이 걸린 톱니 위치, cg 변속기(가이드) 위치, phi 케이지 각(앞으로 +)."""
    g = guide_xy(cg); lx = g[0] + CAGE_L * math.sin(phi); ly = g[1] - CAGE_L * math.cos(phi)
    zc = cogf_z(cc) if ztr is None else ztr
    return [(0.0, 0.0, PR(cogf_teeth(cc)), -1, zc), (BB[0], BB[1], PR(nf), -1, Z_RING[nf]),
            (lx, ly, R_PUL, -1, cogf_z(cg)), (g[0], g[1], R_PUL, +1, cogf_z(cg))]

def chain_len(nf, cc, cg, phi):
    return sum(piece_len(p) for p in belt(chain_circles(nf, cc, cg, phi)))

PHI_MAX = math.radians(40)
CHAIN_L = chain_len(50, 10, 10, PHI_MAX)
def solve_phi(nf, cc, cg):
    lo, hi = math.radians(-85), math.radians(70)       # lo: 길이 길고, hi: 짧음
    for _ in range(28):
        m = (lo + hi) / 2
        if chain_len(nf, cc, cg, m) > CHAIN_L: lo = m
        else: hi = m
    return (lo + hi) / 2

def sample_path(pieces, step):
    xs, ys, zs, ss, tx, ty = [], [], [], [], [], []; s0 = 0.0
    for p in pieces:
        L = piece_len(p); n = max(2, int(L / step) + 1); t = np.arange(n) / n
        if p[0] == 'arc':
            (cxx, cyy), r, a0, sw, z = p[1], p[2], p[3], p[4], p[5]
            a = a0 + sw * t
            xs.append(cxx + r * np.cos(a)); ys.append(cyy + r * np.sin(a)); zs.append(np.full(n, z))
            sg = 1 if sw >= 0 else -1
            tx.append(-np.sin(a) * sg); ty.append(np.cos(a) * sg)
        else:
            pa, pb, za, zb = p[1], p[2], p[3], p[4]
            xs.append(pa[0] + (pb[0] - pa[0]) * t); ys.append(pa[1] + (pb[1] - pa[1]) * t); zs.append(za + (zb - za) * t)
            dx, dy = (pb[0] - pa[0]) / max(L, 1e-6), (pb[1] - pa[1]) / max(L, 1e-6)
            tx.append(np.full(n, dx)); ty.append(np.full(n, dy))
        ss.append(s0 + L * t); s0 += L
    return (np.concatenate(xs), np.concatenate(ys), np.concatenate(zs), np.concatenate(ss), np.concatenate(tx), np.concatenate(ty), s0)

# =====================================================================
# 도형
# =====================================================================
def tooth_outline(z, r_root, r_tip, phase=0.0):
    p = 2 * math.pi / z; pts = []
    for k in range(z):
        a = phase + k * p
        for (r, f) in ((r_root, 0.0), (r_root, 0.18), (r_tip, 0.40), (r_tip, 0.60), (r_root, 0.82)):
            pts.append((r * math.cos(a + f * p), r * math.sin(a + f * p)))
    return np.array(pts)

def ring(outer, inner, z0, z1, mat, **kw):
    O = np.asarray(outer, float); I = np.asarray(inner, float); n = len(O)
    V = np.vstack([np.c_[O, np.full(n, z0)], np.c_[O, np.full(n, z1)], np.c_[I, np.full(n, z0)], np.c_[I, np.full(n, z1)]])
    ob, ot, ib, it = 0, n, 2 * n, 3 * n; F = []
    for i in range(n):
        j = (i + 1) % n
        F += [(ot + i, ot + j, it + j), (ot + i, it + j, it + i), (ob + j, ob + i, ib + i), (ob + j, ib + i, ib + j),
              (ob + i, ob + j, ot + j), (ob + i, ot + j, ot + i), (ib + j, ib + i, it + i), (ib + j, it + i, it + j)]
    return Mesh(V, F, mat, **kw)
def circ_like(O, r):
    a = np.arctan2(O[:, 1], O[:, 0]); return np.c_[r * np.cos(a), r * np.sin(a)]
def circle_pts(r, n):
    a = np.linspace(0, 2 * math.pi, n, endpoint=False); return np.c_[r * np.cos(a), r * np.sin(a)]

_cache = {}
def cached(key, fn):
    if key not in _cache: _cache[key] = fn()
    return _cache[key]

def sprocket_local(n, thick, bore, window=False):
    r = PR(n); O = tooth_outline(n, r - 3.6, r + 3.0)
    if not window:
        return [ring(O, circ_like(O, bore), -thick / 2, thick / 2, 'cog')]
    rin = r - 9.0
    return [ring(O, circ_like(O, rin), -thick / 2, thick / 2, 'cog'),
            ring(circle_pts(rin + 0.5, 40), circle_pts(bore, 40), -thick / 2 + 0.4, thick / 2 - 0.4, 'cog')]

def Rax(v):
    """y축을 v 방향으로 돌리는 4x4."""
    v = np.asarray(v, float); v = v / np.linalg.norm(v); y = np.array([0, 1.0, 0])
    c = float(y @ v); ax = np.cross(y, v); s = np.linalg.norm(ax)
    Mx = np.eye(4)
    if s < 1e-9:
        if c < 0: Mx[1, 1] = -1; Mx[0, 0] = -1
        return Mx
    ax /= s; K_ = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    Mx[:3, :3] = np.eye(3) + s * K_ + (1 - c) * K_ @ K_
    return Mx
def beam(p0, p1, r, mat, oid=None, n=8, **kw):
    p0 = np.asarray(p0, float); p1 = np.asarray(p1, float); v = p1 - p0; L = np.linalg.norm(v)
    return cyl(r, L, n, mat, y0=0.0, oid=oid, **kw).xf(chain(T(*p0), Rax(v)))

def zcyl(r, h, n, mat, center, oid=None, **kw):
    return cyl(r, h, n, mat, oid=oid, **kw).xf(chain(T(*center), Rx(math.pi / 2)))

def backdrop():
    def wallp(Pw):
        gx = np.abs(((Pw[:, 0] / 160) + 0.5) % 1 - 0.5) < 0.02
        gy = np.abs(((Pw[:, 1] / 140) + 0.5) % 1 - 0.5) < 0.02
        return np.where(gx | gy, -2, 0)
    def wallp2(Pw):
        gx = np.abs(((Pw[:, 2] / 160) + 0.5) % 1 - 0.5) < 0.02
        gy = np.abs(((Pw[:, 1] / 140) + 0.5) % 1 - 0.5) < 0.02
        return np.where(gx | gy, -2, 0)
    def matp(Pw):
        g = (np.abs(((Pw[:, 0] / 120) + 0.5) % 1 - 0.5) < 0.03) | (np.abs(((Pw[:, 2] / 120) + 0.5) % 1 - 0.5) < 0.03)
        return np.where(g, -2, -1)
    ms = [box(3000, 1600, 10, 'wall', pattern=wallp, outline=False, oid=901).xf(T(200, 400, -520))]
    ms.append(box(3000, 10, 2400, 'mat', pattern=matp, outline=False, oid=900).xf(T(200, FLOOR - 5, 0)))
    for i, x in enumerate((-500, -150, 200, 550, 900)):
        ms.append(box(260, 380, 3, 'win', emit=True, pattern=lambda Pw: city(Pw / 110.0), oid=910 + i, outline=False).xf(T(x, 420, -514)))
        for dx in (-134, 134):
            ms.append(box(12, 400, 10, 'trim', oid=930 + i).xf(T(x + dx, 420, -512)))
        ms.append(box(284, 14, 18, 'trim', oid=950 + i).xf(T(x, 222, -508)))
    return ms

def xwall():
    """뒤에서 볼 때만 쓰는 앞쪽 벽(정사영은 카메라 뒤 물체도 그려서 다른 각도에선 빼야 함)."""
    def wallp2(Pw):
        gx = np.abs(((Pw[:, 2] / 160) + 0.5) % 1 - 0.5) < 0.02
        gy = np.abs(((Pw[:, 1] / 140) + 0.5) % 1 - 0.5) < 0.02
        return np.where(gx | gy, -2, 0)
    ms = [box(10, 1600, 3000, 'wall', pattern=wallp2, outline=False, oid=903).xf(T(1150, 400, 0))]
    for i, z in enumerate((-300, 60, 420)):
        ms.append(box(3, 380, 260, 'win', emit=True, pattern=lambda Pw: city(np.c_[Pw[:, 2], Pw[:, 1], Pw[:, 0]] / 110.0), oid=960 + i, outline=False).xf(T(1144, 420, z)))
    return ms

def frame_meshes():
    sh = cyl(1.0, 0.4, 28, 'mat', outline=False, oid=899, pattern=lambda Pw: np.full(len(Pw), -3))
    ms = [sh.xf(chain(T(150, FLOOR + 0.6, 10), Sc(520, 1, 60)))]
    dz = 60.0
    ms.append(beam((-4, -6, dz), (BB[0] - 30, BB[1] + 4, 30), 9.0, 'frame', oid=70))           # 체인스테이
    ms.append(beam((-4, 6, dz), (250, 470, 22), 8.0, 'frame', oid=71))                         # 시트스테이
    st_top = (BB[0] - 520 * math.cos(math.radians(73.5)), BB[1] + 520 * math.sin(math.radians(73.5)), 0)
    ms.append(beam((BB[0], BB[1], 0), st_top, 15.0, 'frame', oid=72, n=12))                     # 시트튜브
    ms.append(beam((BB[0], BB[1], 0), (BB[0] + 600, BB[1] + 560, 0), 19.0, 'frame', oid=73, n=12))   # 다운튜브
    ms.append(zcyl(21.0, 68.0, 16, 'frame', (BB[0], BB[1], 0), oid=74))                        # BB 쉘
    ms.append(box(34, 46, 6, 'frame', oid=75).xf(T(-6, -4, 64)))                               # 드롭아웃
    ms.append(box(14, 34, 5, 'rd', oid=76).xf(T(-14, -26, 70)))                                # 행어
    # 허브·축
    ms.append(zcyl(5.0, 140, 10, 'steel', (0, 0, 0), oid=77))
    ms.append(zcyl(17.0, 70, 16, 'alu', (0, 0, -8), oid=78))
    for z in (-34.0, 20.0):
        ms.append(zcyl(26.0, 3.0, 20, 'alu', (0, 0, z), oid=79))
    return ms

def wheel_meshes(th):
    def tread(Pw):
        a = np.arctan2(Pw[:, 1], Pw[:, 0]) - th
        f = (a * 18 / (2 * math.pi)) % 1.0
        return np.where(f < 0.12, 1, 0)
    def rimp(Pw):
        a = np.arctan2(Pw[:, 1], Pw[:, 0]) - th
        f = (a / (2 * math.pi)) % 1.0
        return np.where((f < 0.035), 2, 0)
    prof = [(311 + 12.0 + 12.0 * math.cos(a), 12.0 * math.sin(a)) for a in np.linspace(-math.pi / 2, math.pi / 2 * 3, 11)]
    prof = [(r, y) for (r, y) in prof]
    tire = cached('tire', lambda: lathe([(311.0, -11.0)] + [(311 + 12.0 + 12.0 * math.cos(a), 12.0 * math.sin(a)) for a in np.linspace(-1.9, 1.9, 9)] + [(311.0, 11.0)],
                                        56, 'tire', close=False, oid=80).xf(Rx(math.pi / 2)))
    rim = cached('rim', lambda: lathe([(283.0, -9.0), (311.0, -10.5), (311.0, 10.5), (283.0, 9.0), (283.0, -9.0)], 56, 'rim', close=False, oid=81).xf(Rx(math.pi / 2)))
    t2 = tire.copy(); t2.pattern = tread
    r2 = rim.copy(); r2.pattern = rimp
    return [t2, r2]

def cassette_meshes(th, hot=None, hotmat='cogh'):
    out = []
    for i, n in enumerate(COGS):
        loc = cached(('cog', n), lambda n=n: sprocket_local(n, 1.6, 17.0, window=n >= 20))
        for m in loc:
            m2 = m.xf(chain(T(0, 0, cog_z(i)), Rz(th)))
            m2.oid = 100 + i
            if hot is not None and i == hot: m2.mat = hotmat
            out.append(m2)
    # 잠금링
    out.append(zcyl(17.5, 4.0, 18, 'steel', (0, 0, cog_z(0) + 2.6), oid=112))
    return out

def crank_meshes(thc, hot=None, shoes=True):
    out = []
    for n, z in Z_RING.items():
        loc = cached(('ring', n), lambda n=n: sprocket_local(n, 2.2, PR(n) - 11.0))
        for m in loc:
            m2 = m.xf(chain(T(BB[0], BB[1], z), Rz(thc)))
            m2.oid = 120 + (0 if n == 50 else 1); m2.mat = 'ringm' if hot != n else 'cogh'; out.append(m2)
    # 스파이더 팔 4개 + 크랭크
    for k in range(4):
        a = thc + math.pi / 4 + k * math.pi / 2
        p1 = (BB[0] + 52 * math.cos(a), BB[1] + 52 * math.sin(a), 50.5)
        out.append(beam((BB[0], BB[1], 50.5), p1, 6.0, 'ringm', oid=122, n=6))
    for side, z, aoff in ((+1, 58.0, 0.0), (-1, -58.0, math.pi)):
        a = thc + aoff
        pe = np.array([BB[0] + CRANK * math.cos(a), BB[1] + CRANK * math.sin(a)])
        arm = box(CRANK + 24, 22, 11, 'alu2', oid=123 if side > 0 else 124).xf(chain(T(BB[0], BB[1], z), Rz(a), T(CRANK / 2, 0, 0)))
        out.append(arm)
        zp = z + side * 34
        out.append(box(78, 16, 60, 'dark', oid=125 if side > 0 else 126).xf(T(pe[0], pe[1], zp)))
        if shoes:
            out.append(box(250, 72, 92, 'shoe', oid=127 if side > 0 else 128).xf(T(pe[0] + 18, pe[1] + 46, zp)))
            out.append(box(250, 10, 96, 'black', oid=127 if side > 0 else 128).xf(T(pe[0] + 18, pe[1] + 12, zp)))
    out.append(zcyl(12.0, 150, 12, 'steel', (BB[0], BB[1], 0), oid=129))
    return out

def stadium(r, L, n=10):
    pts = []
    for a in np.linspace(0, math.pi, n): pts.append((r * math.cos(a), r * math.sin(a)))
    for a in np.linspace(math.pi, 2 * math.pi, n): pts.append((r * math.cos(a), -L + r * math.sin(a)))
    return pts

def derailleur_meshes(cg, phi, rot_g, rot_l, hot=None, cut=False):
    """cg 변속기 위치, phi 케이지 각. hot: 'link'면 평행사변형 강조."""
    g = guide_xy(cg); zg = cogf_z(cg)
    P = np.array([g[0] + 4.0, g[1] + 16.0, zg + 15.0])
    out = []
    out.append(zcyl(9.0, 16.0, 12, 'rd', tuple(B0), oid=140))
    out.append(box(18, 20, 14, 'rd', oid=140).xf(T(B0[0] - 4, B0[1] + 10, B0[2])))
    out.append(zcyl(8.0, 14.0, 12, 'rd', tuple(P), oid=141))
    lm = 'rdh' if hot == 'link' else 'rdl'
    for (dy, dz, r) in ((8.0, 4.0, 4.2), (-7.0, -3.0, 4.2)):
        out.append(beam(B0 + (0, dy, dz), P + (0, dy, dz), r, lm, oid=142 if dy > 0 else 143, n=6))
    # 바깥 큰 판(링크 덮개)
    out.append(beam(B0 + (2, 1, 9), P + (2, 1, 9), 6.0, lm, oid=144, n=6))
    # 케이지
    loc = cached('cagep', lambda: stadium(15.0, CAGE_L))
    def plate(z, oid, clip=None):
        m = extrude(loc, 1.6, 'cage', oid=oid, clip=clip, cap='cutg')
        return m.xf(chain(T(g[0], g[1], z), Rz(phi)))
    clipo = [((1, 0, 0), g[0] + 2.0)] if cut else None
    out.append(plate(zg + 6.5, 145, clipo))
    out.append(plate(zg - 6.5, 146))
    lx, ly = g[0] + CAGE_L * math.sin(phi), g[1] - CAGE_L * math.cos(phi)
    for (cxp, cyp, rot, oid) in ((g[0], g[1], rot_g, 147), (lx, ly, rot_l, 148)):
        for m in cached('pul', lambda: [ring(tooth_outline(11, R_PUL - 3.2, R_PUL + 2.6), circle_pts(4.0, 55), -1.6, 1.6, 'pul')]):
            m2 = m.xf(chain(T(cxp, cyp, zg), Rz(rot))); m2.oid = oid; out.append(m2)
        out.append(zcyl(6.5, 15.0, 10, 'steel', (cxp, cyp, zg), oid=149))
    return out, P, (lx, ly)

K = 0.05
class MCam:
    def __init__(self, eye, target, ortho):
        self.inner = Cam(np.asarray(eye, float) * K, np.asarray(target, float) * K, ortho=float(ortho) * K)
        self.W, self.H, self.ortho = 270, 480, float(ortho)
    def proj(self, P): return self.inner.proj(np.asarray(P, float) * K)

def _wrap_pat(f): return lambda Pw: f(Pw / K)
def rend(ms, cam):
    out = []; S_ = Sc(K)
    for m in ms:
        if m is None: continue
        m2 = m.xf(S_)
        if m.pattern is not None: m2.pattern = _wrap_pat(m.pattern)
        if m.clip is not None:
            cl = m.clip if isinstance(m.clip, list) else [m.clip]
            m2.clip = [(n, d * K) for (n, d) in cl]
        out.append(m2)
    fr = render(out, cam.inner, M, bg=BG); fr.cam = cam
    return fr

# =====================================================================
# 카메라: (eye, target, ortho). 보는 물체가 화면 원본 y ≈ yc에 오게
# =====================================================================
def pshot(subject, yaw, elev, ppu, yc=272, xc=135, dist=950.0):
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    f = -d; r = np.cross(f, (0, 1.0, 0)); r /= np.linalg.norm(r); u = np.cross(r, f)
    tg = np.asarray(subject, float) + u * (yc - 240) / ppu - r * (xc - 135) / ppu
    return (tuple(tg + d * dist), tuple(tg), 240.0 / ppu)
SHOT = {
    'hero':   pshot((175, -45, 25), -45, 30, 0.43, yc=270),
    'ringC':  pshot((BB[0] - 10, BB[1], 45), 0, 14.4775, 1.0, yc=270),
    'chainC': pshot((200, -50, 45), 0, 14.4775, 1.0, yc=270),
    'casC':   pshot((0, -10, 45), 0, 14.4775, 1.0, yc=262),
    'rdC':    pshot((-12, -95, 50), 0, 14.4775, 1.0, yc=268),
    'ratio':  pshot((200, -45, 30), 45, 14.4775, 0.42, yc=300),
    'cable':  pshot((-10, -78, 55), -45, 30, 1.9, yc=282),
    'rear':   pshot((-10, -40, 50), -45, 14.4775, 1.7, yc=300),
    'slack':  pshot((70, -120, 45), 0, 14.4775, 0.95, yc=305),
    'light':  pshot((170, -45, 20), 45, 30, 0.36, yc=292),
    'work':   pshot((170, -45, 20), -45, 30, 0.30, yc=318),
}
def camof(sh): return MCam(sh[0], sh[1], sh[2])
def cam_lerp(a, b, k):
    e = ease(k); return MCam(lerp(a[0], b[0], e), lerp(a[1], b[1], e), float(lerp(a[2], b[2], e)))
def P2(cam, p):
    s, _ = cam.proj(np.asarray(p, float)); return float(s[0]), float(s[1])
def ppu_of(cam): return cam.H / 2 / cam.ortho

# =====================================================================
# 2D 덧그림
# =====================================================================
FONTDIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts')
_F11 = ImageFont.truetype(os.path.join(FONTDIR, 'Galmuri11-Bold.ttf'), 11)
_F9 = ImageFont.truetype(os.path.join(FONTDIR, 'Galmuri9.ttf'), 9)
_GL = {}
def glyphs(s, small=False):
    key = (s, small)
    if key not in _GL:
        f = _F9 if small else _F11
        im = Image.new('L', (len(s) * 12 + 8, 16), 0); d = ImageDraw.Draw(im); d.fontmode = '1'
        d.text((1, 1), s, font=f, fill=255)
        a = np.asarray(im) > 127; ys, xs = np.nonzero(a)
        if len(xs): ys = ys - ys.min(); xs = xs - xs.min()
        _GL[key] = (ys, xs)
    return _GL[key]
def ntext(img, s, x, y, col, center=False, box=None, small=False):
    ys, xs = glyphs(s, small)
    if len(xs) == 0: return 0
    w = xs.max() + 1; h = ys.max() + 1
    x = int(round(x - (w / 2 if center else 0))); y = int(round(y))
    H, W = img.shape[:2]; x = int(min(max(x, 4), W - w - 4)); y = int(min(max(y, 4), H - h - 4))
    if box is not None:
        img[y - 4:y + h + 4, x - 5:x + w + 5] = INK
        img[y - 3:y + h + 3, x - 4:x + w + 4] = np.asarray(box, float)
        img[y - 2:y + h + 2, x - 3:x + w + 3] = np.asarray(box, float) * 0.35
    else:
        for (oy, ox) in ((1, 0), (0, 1), (1, 1), (-1, 0), (0, -1), (-1, -1), (1, -1), (-1, 1)):
            Y = ys + y + oy; X = xs + x + ox; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W); img[Y[ok], X[ok]] = INK
    Y = ys + y; X = xs + x; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W)
    img[Y[ok], X[ok]] = np.asarray(col, float)
    return w

def star(img, x, y, r, col=None):
    col = hx('fee761') if col is None else col
    H, W = img.shape[:2]; x = int(round(x)); y = int(round(y)); r = int(round(r))
    def Pp(xx, yy, c_):
        if 0 <= xx < W and 0 <= yy < H: img[yy, xx] = c_
    for c_, g in ((INK, 1), (col, 0)):
        for k in range(-r - g, r + g + 1):
            for t in range(-g, g + 1): Pp(x + k, y + t, c_); Pp(x + t, y + k, c_)
        rd = max(1, r // 2)
        for k in range(-rd - g, rd + g + 1): Pp(x + k, y + k, c_); Pp(x + k, y - k, c_)
    Pp(x, y, WHT)

def panel(img, x0, y0, x1, y1, edge=None):
    img[y0 - 2:y1 + 2, x0 - 2:x1 + 2] = INK
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * 0.25 + np.array([14, 16, 32]) * 0.75
    if edge is not None: img[y0:y0 + 2, x0:x1] = edge

def bar(img, x0, y0, w, h, frac, col):
    img[y0 - 1:y0 + h + 1, x0 - 1:x0 + w + 1] = INK
    img[y0:y0 + h, x0:x0 + w] = hx('262b44')
    fw = int(round(w * max(0.0, min(1.0, frac))))
    if fw > 0:
        img[y0:y0 + h, x0:x0 + fw] = col
        img[y0:y0 + 1, x0:x0 + fw] = np.minimum(255, np.asarray(col) * 1.3 + 30)

def thick_arrow(img, x0, y0, x1, y1, col, head=5):
    for o, c_ in ((1, INK), (0, col)):
        arrow2(img, x0 + o, y0 + o, x1 + o, y1 + o, c_, head, 3)

def pointer(img, x, y, tx, ty, txt, col):
    line2(img, x, y, tx, ty, INK); line2(img, x + 1, y, tx + 1, ty, col)
    ntext(img, txt, tx, ty - 6, col, center=True, box=col)

# =====================================================================
# 체인 그리기(도트: 바깥판 밝게, 안판 어둡게, 핀 진하게)
# =====================================================================
C_OUT, C_OUT2 = hx('c0cbdc'), hx('8b9bb4')
C_IN, C_IN2 = hx('5a6988'), hx('3a4466')
C_PIN, C_HI = hx('262b44'), hx('ffffff')
def draw_chain(fr, pieces, s0, hot=None):
    cam = fr.cam; ppu = ppu_of(cam)
    x, y, z, s, tx, ty, Ltot = sample_path(pieces, max(0.25, 0.6 / ppu))
    nx, ny = -ty, tx
    hh = 3.6; rows = max(2, int(math.ceil(7.2 * ppu)) + 1)
    q = ((s - s0) / PITCH); par = np.floor(q).astype(int) % 2; fq = q % 1.0
    pts, cols = [], []
    for zo in (-2.6, 2.6):
        for j in range(rows):
            o = -hh + 2 * hh * j / (rows - 1)
            P = np.c_[x + nx * o, y + ny * o, z + zo]
            edge = abs(o) > hh * 0.7
            c = np.where(par[:, None] == 0, (C_OUT2 if edge else C_OUT)[None], (C_IN2 if edge else C_IN)[None])
            pin = ((fq < 0.13) | (fq > 0.87)) & (abs(o) < hh * 0.55)
            c = np.where(pin[:, None], C_PIN[None], c)
            if j == rows - 1 and ppu >= 1.2: c = np.where((par == 0)[:, None], C_HI[None], c)
            if hot is not None: c = np.where(hot(s, s0)[:, None], c * 0.45 + np.array([254, 174, 52]) * 0.55, c)
            pts.append(P); cols.append(c)
    P = np.vstack(pts); C = np.vstack(cols)
    S, Z = cam.proj(P); H, W = fr.col.shape[:2]
    xs = np.round(S[:, 0]).astype(int); ys = np.round(S[:, 1]).astype(int)
    ok = (xs >= 0) & (xs < W) & (ys >= 0) & (ys < H)
    ok[ok] &= Z[ok] <= fr.z[ys[ok], xs[ok]] + 0.06
    # 겹치면 가까운 점이 이기게: 먼 것부터 칠함
    idx = np.nonzero(ok)[0]; idx = idx[np.argsort(-Z[idx])]
    fr.col[ys[idx], xs[idx]] = C[idx]
    if ppu < 1.2:   # 작은 화면: 체인 위·아래 1칸 검은 테
        pass
    return Ltot

def spokes(fr, th):
    cam = fr.cam
    for k in range(24):
        a = th + k * 2 * math.pi / 24
        zf = 20.0 if k % 2 == 0 else -34.0
        a0 = a + (0.25 if k % 4 < 2 else -0.25)
        p0 = (26 * math.cos(a0), 26 * math.sin(a0), zf); p1 = (284 * math.cos(a), 284 * math.sin(a), zf * 0.15)
        line3(fr, p0, p1, hx('8b9bb4') if k % 2 == 0 else hx('5a6988'))

# =====================================================================
# 상태(구간마다 프로그램): 크랭크 바퀴 수, 앞 톱니, 변속기 위치, 체인 위치
# =====================================================================
def accent(cx): return math.exp(-cx.beat_since / 0.09)
def bidx(cx): return int(round((cx.u - cx.beat_since) / cx.beat))
def db_of(cx): return (cx.cyc + cx.ph) * CYCLE_BEATS * cx.seg.get('slow', 1)

SHIFTS = {   # 구간: (시작 톱니, [(박, 목표 톱니)])
    'real': (0, []), 'parts': (0, []), 'ratio': (0, []), 'end': (0, []),
    'cable': (0, [(1, 1), (3, 2), (5, 3), (7, 4)]),
    'climb': (4, [(1, 5), (2, 6), (3, 7), (4, 8), (7, 9)]),
    'slack': (9, [(1, 10), (4, 9), (5, 8), (6, 7), (7, 6)]),
    'light': (10, []), 'work': (10, []),
}
FRONT = {'light': 34, 'work': 34}
def crank_rev(sid, db, slow):
    r = 1.0 / (CYCLE_BEATS * slow)       # 크랭크 바퀴/박
    if sid == 'climb':                    # 반전: 4박~6박 페달 멈춤
        if db < 4: return r * db
        if db < 6: return r * 4
        return r * (4 + (db - 6))
    return r * db

def gear_state(sid, db, slow):
    """(앞 톱니, 변속기 위치 cg, 체인 위치 cc, 이번 박 변속 진행 0~1 또는 None)."""
    c0, ev = SHIFTS.get(sid, (0, [])); nf = FRONT.get(sid, 50)
    if sid == 'work':
        nf, c0 = (34, 10) if int(db + 1e-6) % 2 == 0 else (50, 0)
        return nf, float(c0), float(c0), None
    cg = float(c0); cc = float(c0); prog = None; prev = c0
    for (b, tgt) in ev:
        if db < b: break
        k = min(1.0, (db - b) / 0.22)
        cg = prev + (tgt - prev) * ease(k)
        # 체인은 변속기가 옮겨 간 뒤, 톱니가 돌아야 올라탐(크랭크가 돌아야 함)
        cr0 = crank_rev(sid, b + 0.22, slow); cr = crank_rev(sid, db, slow)
        turn = (cr - cr0) * nf / cogf_teeth(prev)      # 뒤 톱니 바퀴 수
        p = max(0.0, min(1.0, turn / 0.30)) if db > b + 0.22 else 0.0
        cc = prev + (tgt - prev) * ease(p)
        prog = p; prev = tgt
    return nf, cg, cc, prog

def wheel_rev(sid, db, slow, n=36):
    if db <= 0: return 0.0
    ts = np.linspace(0, db, n + 1); tot = 0.0
    for i in range(n):
        a, b = ts[i], ts[i + 1]; m = (a + b) / 2
        nf, cg, cc, _ = gear_state(sid, m, slow)
        tot += (crank_rev(sid, b, slow) - crank_rev(sid, a, slow)) * nf / cogf_teeth(cc)
    return tot

# =====================================================================
# 장면 조립
# =====================================================================
TH0 = math.pi / 2    # 박 시작에 오른쪽 크랭크가 맨 위 → 한 박 = 한 발 내려밟기
def scene(cx, cam, sid=None, hot_cog=None, hot_ring=None, rd_hot=None, cut=False, shoes=False, chain_hot=None, rev_override=None, hide=()):
    sid = sid or cx.seg['id']; slow = cx.seg.get('slow', 1); db = db_of(cx)
    nf, cg, cc, prog = gear_state(sid, db, slow)
    if rev_override is not None: cr, wr = rev_override
    else:
        cr = crank_rev(sid, db, slow); wr = wheel_rev(sid, db, slow)
    thc = TH0 - 2 * math.pi * cr; thw = -2 * math.pi * wr
    phi = solve_phi(nf, cc, cg)
    s0 = cr * nf * PITCH                       # 체인이 지나간 길이
    ms = list(cached('back', backdrop))
    if 'frame' not in hide: ms += cached('frame', frame_meshes)
    else: ms += [m for m in cached('frame', frame_meshes) if m.oid in (77, 78, 79, 76)]
    if 'xwall' in hide: ms += cached('xwall', xwall)
    if 'wheel' not in hide: ms += wheel_meshes(thw)
    hc = int(round(cc)) if hot_cog == 'cur' else hot_cog
    ms += cassette_meshes(thw, hc, 'cogl' if nf == 34 else 'cogh')
    if 'crank' not in hide: ms += crank_meshes(thc, hot_ring, shoes)
    rot = s0 / R_PUL
    rdm, P, Lp = derailleur_meshes(cg, phi, -rot, rot, rd_hot, cut)
    ms += rdm
    fr = rend(ms, cam)
    if 'wheel' not in hide: spokes(fr, thw)
    pieces = belt(chain_circles(nf, cc, cg, phi))
    draw_chain(fr, pieces, s0, chain_hot)
    st = dict(nf=nf, cg=cg, cc=cc, prog=prog, phi=phi, thc=thc, thw=thw, cr=cr, wr=wr, P=P, L=Lp, s0=s0, db=db)
    return fr, st

def pedal_xy(st, side=+1):
    a = st['thc'] + (0 if side > 0 else math.pi)
    return (BB[0] + CRANK * math.cos(a), BB[1] + CRANK * math.sin(a), 92.0 if side > 0 else -92.0)

def foot_push(img, cam, st, cx, col=None):
    """박마다 내려밟는 발에 아래 화살표."""
    a = accent(cx); bi = bidx(cx)
    side = +1 if bi % 2 == 0 else -1
    x, y = P2(cam, pedal_xy(st, side))
    if a > 0.12:
        L = int(6 + 12 * a)
        thick_arrow(img, x + 4, y - 40 - L, x + 4, y - 30, col if col is not None else hx('fee761'), 5)
    return side

def cog_center_2d(cam, i): return P2(cam, (0, 0, cog_z(i)))

# ---------- 1. 실제 속도(첫 화면 훅) ----------
def draw_real(cx):
    cam = camof(SHOT['hero'])
    fr, st = scene(cx, cam, hot_cog=0, hot_ring=50)
    img = fr.col
    foot_push(img, cam, st, cx)
    a = accent(cx)
    if a > 0.15:
        x, y = P2(cam, (0, PR(11) + 2, cog_z(0))); star(img, x, y, 2 + 5 * a)
    x, y = P2(cam, (BB[0], BB[1] + PR(50) + 10, 46)); ntext(img, '50T', x + 6, y - 14, hx('feae34'), center=True, box=hx('be4a2f'))
    x, y = P2(cam, (0, PR(11), 62)); ntext(img, '11T', x - 18, y - 30, hx('2ce8f5'), center=True, box=hx('124e89'))
    cx.tag_xy = None
    return img

# ---------- 2. 부품: 체인 따라 옆걸음 ----------
def draw_parts(cx):
    db = db_of(cx); bi = bidx(cx)
    seq = [SHOT['ringC'], SHOT['chainC'], SHOT['casC'], SHOT['rdC']]
    stg = min(3, int(db // 2)); k = db - 2 * stg
    # 체인 따라가기: 단계 첫 박에서 출발해 2박(1.3초) 내내 부드럽게 그 단계 부품으로 미끄러짐(실제 시간 기준, 끝 무렵 휙 당기기 없음)
    kc = min(1.0, max(0.0, (cx.u / cx.beat - 2 * stg) / 2.0))
    cam = cam_lerp(SHOT['hero'] if stg == 0 else seq[stg - 1], seq[stg], kc)
    hot_ring = 50 if stg == 0 else None
    hot_cog = 0 if stg == 2 else None
    fr, st = scene(cx, cam, hot_cog=hot_cog, hot_ring=hot_ring, rd_hot='link' if stg == 3 else None,
                   chain_hot=(lambda s, s0: ((s + s0) % 254) < 26) if stg == 1 else None)
    img = fr.col
    a = accent(cx)
    if stg == 0:
        x, y = P2(cam, (BB[0], BB[1] + PR(50), 46))
        if a > 0.15: star(img, x, y - 4, 2 + 6 * a)
        cxp, cyp = P2(cam, (BB[0], BB[1], 46))
        ntext(img, '톱니 50개', cxp, cyp + 70, hx('feae34'), center=True)
    elif stg == 1:
        xa, ya = P2(cam, (300, PR(50) * 0.2 - 30, 46)); xb, yb = P2(cam, (120, -10, 50))
        chevrons(img, xa, ya - 14, xb, yb - 20, cx.t * 0.0 + db * 0.25, hx('fee761'), gap=12, size=4)
        x, y = P2(cam, (200, -25, 48)); ntext(img, '핀 사이 12.7mm', x, y + 26, hx('c0cbdc'), center=True)
        if a > 0.15: star(img, x, y - 8, 2 + 5 * a)
    elif stg == 2:
        x, y = P2(cam, (0, PR(11), cog_z(0)))
        if a > 0.15: star(img, x, y - 4, 2 + 6 * a)
        for i, n in ((0, 11), (10, 32)):
            xx, yy = P2(cam, (0, -PR(n), cog_z(i)))
            ntext(img, f'{n}T', xx + (-18 if i == 10 else 14), yy + 4, hx('2ce8f5'), center=True, box=hx('124e89'))
    else:
        g = guide_xy(st['cg']); x, y = P2(cam, (g[0], g[1], cogf_z(st['cg'])))
        if a > 0.15: star(img, x, y, 2 + 6 * a)
        xl, yl = P2(cam, (st['L'][0], st['L'][1], cogf_z(st['cg'])))
        pointer(img, x, y, x + 50, y - 26, '가이드 풀리', hx('2ce8f5'))
        pointer(img, xl, yl, xl + 50, yl + 6, '텐션 풀리', hx('63c74d'))
    cx.tag_xy = (8, 374)
    return img

# ---------- 3. 기어비: 바퀴 수 세기 ----------
def draw_ratio(cx):
    db = db_of(cx); bi = bidx(cx)
    sh = SHOT['ratio']
    cam = MCam(sh[0], sh[1], sh[2] * (1 - 0.03 * min(1.0, cx.u / (8 * cx.beat))))   # 실제 시간으로 천천히 당김
    fr, st = scene(cx, cam, hot_cog=0, hot_ring=50)
    img = fr.col
    foot_push(img, cam, st, cx)
    cr, wr = st['cr'], st['wr']
    px0, py0 = 14, 162
    panel(img, px0 - 4, py0 - 4, px0 + 148, py0 + 34, edge=hx('feae34'))
    ntext(img, '페달', px0, py0, hx('feae34')); ntext(img, f'{cr:4.2f} 바퀴', px0 + 44, py0, hx('ffffff'))
    ntext(img, '뒷바퀴', px0, py0 + 16, hx('2ce8f5')); ntext(img, f'{wr:4.2f} 바퀴', px0 + 44, py0 + 16, hx('ffffff'))
    if db >= 4: ntext(img, '× 4.5', px0 + 112, py0 + 8, hx('fee761'), box=hx('be4a2f'))
    x, y = P2(cam, (BB[0], BB[1] + PR(50) + 10, 46)); ntext(img, '50T', x, y - 16, hx('feae34'), center=True, box=hx('be4a2f'))
    x, y = P2(cam, (0, PR(11) + 6, 62)); ntext(img, '11T', x + 4, y - 22, hx('fee761'), center=True, box=hx('be4a2f'))
    a = accent(cx)
    if a > 0.15:
        p = [(BB[0], BB[1] + PR(50), 46), (0, PR(11), 62)][bi % 2]
        x, y = P2(cam, p); star(img, x, y, 2 + 6 * a)
        # 바퀴 밸브 자리에도
        x, y = P2(cam, (335 * math.cos(st['thw']), 335 * math.sin(st['thw']), 0)); star(img, x, y, 2 + 4 * a, hx('2ce8f5'))
    cx.tag_xy = (150, 384)
    return img

# ---------- 4. 케이블 · 평행사변형(아이소 확대, 바깥 케이지 절개) ----------
def cable_path(st):
    """하우징(체인스테이 → B 너클 배럴) + 속선(배럴 → 링크 고정 볼트)."""
    barrel = B0 + np.array([10.0, 14.0, 6.0])
    housing = [np.array([150.0, -30.0, 58.0]), np.array([60.0, -10.0, 76.0]), np.array([22.0, 10.0, 86.0]), barrel]
    P = st['P']; anchor = (B0 + P) / 2 + np.array([0, -7.0, -3.0]) * 1.0 + (P - B0) * 0.18
    return housing, barrel, anchor
def draw_cable_lines(fr, st, pulled):
    housing, barrel, anchor = cable_path(st)
    cam = fr.cam
    for i in range(len(housing) - 1):
        for o in (-1.5, 0.0, 1.5):
            line3(fr, housing[i] + (0, o, 0), housing[i + 1] + (0, o, 0), hx('181425'), depth=False)
        line3(fr, housing[i] + (0, 2.2, 0), housing[i + 1] + (0, 2.2, 0), hx('3a4466'), depth=False)
    col = hx('fee761') if pulled else hx('dfe6f0')
    for o in (0.0, 0.6):
        line3(fr, barrel + (0, o, 0), anchor + (0, o, 0), col, depth=False)
    return barrel, anchor

def draw_cable(cx):
    db = db_of(cx); bi = bidx(cx)
    sh = SHOT['cable']
    if cx.u < 2 * cx.beat: cam = cam_lerp(SHOT['rdC'], sh, cx.u / (2 * cx.beat))   # 2박 동안 부드럽게
    else:
        nud = 1.2 * accent(cx) if bi % 2 == 1 else 0.0
        cam = MCam(np.asarray(sh[0]) + (0, nud, 0), np.asarray(sh[1]) + (0, nud, 0), sh[2])
    shift_beat = bi % 2 == 1
    fr, st = scene(cx, cam, hot_cog='cur', rd_hot='link' if db >= 4 else None, cut=True, shoes=False)
    img = fr.col
    pulled = shift_beat and cx.beat_since < 0.3
    barrel, anchor = draw_cable_lines(fr, st, pulled)
    a = accent(cx)
    xb, yb = P2(cam, barrel); xa, ya = P2(cam, anchor)
    if pulled:   # 속선이 배럴 쪽으로 당겨짐: 화살표 + 딸깍
        thick_arrow(img, xa + 6, ya - 8, xb + 6, yb - 8, hx('fee761'), 5)
        ntext(img, '딸깍', xb + 10, yb - 30 - int(4 * a), hx('fee761'), center=True)
    # 평행사변형 네 꼭짓점(B 너클·P 너클 위아래) 표시
    if db >= 4:
        P = st['P']
        pts = [P2(cam, B0 + (0, 8, 4)), P2(cam, P + (0, 8, 4)), P2(cam, P + (0, -7, -3)), P2(cam, B0 + (0, -7, -3))]
        for i in range(4):
            line2(img, pts[i][0], pts[i][1], pts[(i + 1) % 4][0], pts[(i + 1) % 4][1], hx('fee761'), dash=2)
        for (x, y) in pts:
            img[int(y) - 1:int(y) + 2, int(x) - 1:int(x) + 2] = hx('fee761')
        # 안쪽으로 미는 방향
        g = guide_xy(st['cg']); x0, y0 = P2(cam, (g[0], g[1] - 40, cogf_z(st['cg']) + 14)); x1, y1 = P2(cam, (g[0], g[1] - 40, cogf_z(st['cg']) - 16))
        thick_arrow(img, x0, y0, x1, y1, hx('f77622'), 5)
    if a > 0.15:
        if shift_beat: x, y = P2(cam, (0, PR(cogf_teeth(st['cc'])), cogf_z(st['cc']))); star(img, x, y, 2 + 6 * a)
        else: x, y = P2(cam, st['P']); star(img, x, y - 6, 2 + 5 * a)
    # 지금 톱니
    n = int(round(cogf_teeth(st['cg']))); ntext(img, f'뒤 {n}T', 200, 168, hx('fee761'), box=hx('be4a2f'))
    cx.tag_xy = (8, 380)
    return img

# ---------- 5. 뒤에서: 체인이 옆 톱니로 올라탐 + 반전(페달 멈춤) ----------
def draw_climb(cx):
    db = db_of(cx); bi = bidx(cx)
    sh = SHOT['rear']
    if cx.u < 2 * cx.beat: cam = cam_lerp(SHOT['cable'], sh, cx.u / (2 * cx.beat))   # 2박 동안 부드럽게
    else:
        jig = 1.0 if (4 <= db < 6 and (cx.fi // 3) % 2) else 0.0
        cam = MCam(np.asarray(sh[0]) + (0, 0, jig), np.asarray(sh[1]) + (0, 0, jig), sh[2])
    stopped = 4 <= db < 6
    fr, st = scene(cx, cam, hot_cog='cur', hide=('wheel', 'frame', 'crank'), rd_hot='link' if bi == 4 and cx.beat_since < 0.4 else None,
                   chain_hot=(lambda s, s0: np.ones(len(s), bool)) if (stopped and (cx.fi // 4) % 2 == 0) else None)
    img = fr.col
    a = accent(cx)
    # 톱니 이름(카세트 피라미드 위)
    for i in (0, 10):
        x, y = P2(cam, (0, PR(COGS[i]) + 4, cog_z(i)))
        ntext(img, f'{COGS[i]}T', x + (10 if i == 0 else -10), y - 16, hx('c0cbdc'), center=True)
    # 페달 상태
    lbl, colp = ('페달 멈춤', hx('ff0044')) if stopped else ('페달 돌림', hx('63c74d'))
    ntext(img, lbl, 200, 168, colp, box=colp)
    g = guide_xy(st['cg']); xg, yg = P2(cam, (g[0], g[1], cogf_z(st['cg'])))
    if stopped:
        # 풀리는 옮겨갔는데 체인은 그대로: 비뚤어진 체인 강조
        xc_, yc_ = P2(cam, (0, -PR(cogf_teeth(st['cc'])), cogf_z(st['cc'])))
        ntext(img, '?!', (xg + xc_) / 2 + 16, (yg + yc_) / 2 - 8, hx('ff0044'))
    if a > 0.15:
        if bi in (1, 2, 3, 6, 7):
            x, y = P2(cam, (0, -PR(cogf_teeth(st['cc'])), cogf_z(st['cc']))); star(img, x, y, 2 + 7 * a)
        else: star(img, xg, yg, 2 + 5 * a, hx('2ce8f5'))
    if bi == 6 and cx.beat_since < 0.4:
        ntext(img, '척!', xg - 30, yg - 50 - int(5 * a), hx('fee761'), center=True)
    cx.tag_xy = (8, 384)
    return img

# ---------- 6. 케이지가 남는 체인을 감음(옆모습) ----------
def draw_slack(cx):
    db = db_of(cx); bi = bidx(cx)
    sh = SHOT['slack']
    if cx.u < 2 * cx.beat: cam = cam_lerp(SHOT['rear'], sh, cx.u / (2 * cx.beat))   # 2박 동안 부드럽게
    else: cam = camof(sh)
    fr, st = scene(cx, cam, hot_cog='cur', hide=('wheel',))
    img = fr.col
    g = guide_xy(st['cg']); zg = cogf_z(st['cg'])
    xg, yg = P2(cam, (g[0], g[1], zg)); xl, yl = P2(cam, (st['L'][0], st['L'][1], zg))
    # 케이지 각 호
    ppu = ppu_of(cam); R = CAGE_L * ppu
    for k in range(24):
        aa = -math.pi / 2 + math.radians(-60 + 110 * k / 23)
        x = xg + R * math.cos(aa) * 1.0; y = yg - R * math.sin(aa) * 0.97
        if k % 2 == 0 and 0 <= y < img.shape[0] and 0 <= x < img.shape[1]: img[int(y), int(x)] = hx('5a6988')   # 카메라 이동 중 화면 밖 점은 건너뜀
    deg = math.degrees(st['phi'])
    ntext(img, f'케이지 {deg:+.0f}°', xl, yl + 26, hx('63c74d'), center=True, box=hx('265c42'))
    # 스프링(케이지 축의 코일)
    t = cx.t
    for k in range(10):
        aa = st['phi'] * 1.0 + k * 0.7 + math.pi
        r = 5 + k * 0.5
        py_, px_ = int(yg + r * math.sin(aa)), int(xg + r * math.cos(aa))
        if 0 <= py_ < img.shape[0] and 0 <= px_ < img.shape[1]: img[py_, px_] = hx('feae34')
    # 체인 길이 막대: 늘 같음
    px0, py0 = 14, 162
    panel(img, px0 - 4, py0 - 4, px0 + 150, py0 + 34, edge=hx('63c74d'))
    n = int(round(cogf_teeth(st['cc'])))
    ntext(img, f'뒤 톱니 {n}T', px0, py0, hx('fee761'))
    bar(img, px0 + 76, py0 + 2, 66, 7, (n - 11) / 21, hx('f77622'))
    ntext(img, '체인 길이', px0, py0 + 16, hx('c0cbdc'))
    bar(img, px0 + 76, py0 + 18, 66, 7, 1.0, hx('63c74d'))
    a = accent(cx)
    if a > 0.15:
        if bi in (1, 4, 5, 6, 7):
            x, y = P2(cam, (0, -PR(cogf_teeth(st['cc'])), cogf_z(st['cc']))); star(img, x, y, 2 + 6 * a)
        else: star(img, xl, yl, 2 + 5 * a, hx('63c74d'))
    # 스프링이 당기는 방향(뒤로)
    if db >= 4:
        thick_arrow(img, xl + 4, yl + 4, xl - 22, yl + 2, hx('63c74d'), 5)
    cx.tag_xy = (150, 384)
    return img

# ---------- 7. 오르막 기어 34×32 ----------
def draw_light(cx):
    db = db_of(cx); bi = bidx(cx)
    sh = SHOT['light']
    k = min(1.0, cx.u / (8 * cx.beat))      # 실제 시간으로 천천히 당김(박 몰림 없음)
    cam = MCam(sh[0], sh[1], sh[2] * (1 - 0.05 * k))
    fr, st = scene(cx, cam, hot_cog=10, hot_ring=34)
    img = fr.col
    foot_push(img, cam, st, cx, hx('63c74d'))
    cr, wr = st['cr'], st['wr']
    px0, py0 = 14, 162
    panel(img, px0 - 4, py0 - 4, px0 + 160, py0 + 34, edge=hx('63c74d'))
    ntext(img, '페달', px0, py0, hx('63c74d')); ntext(img, f'{cr:4.2f} 바퀴', px0 + 40, py0, hx('ffffff'))
    ntext(img, '간 거리', px0, py0 + 16, hx('2ce8f5')); ntext(img, f'{wr * 2.105:4.1f} m', px0 + 50, py0 + 16, hx('ffffff'))
    ntext(img, '1바퀴=2.2m', px0 + 96, py0 + 16, hx('a8f0a0'), small=True)
    x, y = P2(cam, (BB[0], BB[1] + PR(34), 41)); ntext(img, '34T', x, y - 18, hx('a8f0a0'), center=True, box=hx('3e8948'))
    x, y = P2(cam, (0, PR(32), cog_z(10))); ntext(img, '32T', x - 10, y - 18, hx('a8f0a0'), center=True, box=hx('3e8948'))
    a = accent(cx)
    if a > 0.15:
        x, y = P2(cam, pedal_xy(st, +1 if bi % 2 == 0 else -1)); star(img, x, y + 4, 2 + 5 * a, hx('a8f0a0'))
    cx.tag_xy = (150, 384)
    return img

# ---------- 8. 일 = 힘 × 거리 (박마다 기어가 바뀌며 비교) ----------
def draw_work(cx):
    db = db_of(cx); bi = bidx(cx)
    cam = camof(SHOT['work'])
    low = (bi % 2 == 0)
    fr, st = scene(cx, cam, hot_cog=10 if low else 0, hot_ring=34 if low else 50)
    img = fr.col
    foot_push(img, cam, st, cx, hx('63c74d') if low else hx('f77622'))
    px0, py0 = 12, 162
    panel(img, px0 - 4, py0 - 4, px0 + 250, py0 + 50, edge=hx('fee761'))
    rows = [('34×32', 44.7, 1.0, hx('63c74d'), low), ('50×11', 10.5, 4.3, hx('f77622'), not low)]
    for j, (nm, turns, force, col, on) in enumerate(rows):
        yy = py0 + 2 + j * 22
        ntext(img, nm, px0, yy, col if on else hx('8b9bb4'))
        bar(img, px0 + 44, yy + 2, 56, 7, turns / 45.0, col if on else hx('5a6988'))
        ntext(img, f'{turns:g}바퀴', px0 + 104, yy, hx('ffffff') if on else hx('8b9bb4'), small=True)
        bar(img, px0 + 150, yy + 2, 40, 7, force / 4.3, col if on else hx('5a6988'))
        ntext(img, f'힘{force:g}', px0 + 194, yy, hx('ffffff') if on else hx('8b9bb4'), small=True)
        ntext(img, '=45', px0 + 222, yy, hx('fee761') if on else hx('8b9bb4'), small=True)
    ntext(img, '바퀴 수', px0 + 52, py0 + 40, hx('8b9bb4'), small=True)
    ntext(img, '힘', px0 + 164, py0 + 40, hx('8b9bb4'), small=True)
    a = accent(cx)
    if a > 0.15: star(img, px0 + 236, py0 + 6 + (0 if low else 22), 2 + 5 * a)
    cx.tag_xy = None
    return img

def draw_end(cx):
    cam = camof(SHOT['hero'])
    fr, st = scene(cx, cam, sid='end', hot_cog=0, hot_ring=50)
    img = fr.col
    x, y = P2(cam, (BB[0], BB[1] + PR(50) + 10, 46)); ntext(img, '50T', x + 6, y - 14, hx('feae34'), center=True, box=hx('be4a2f'))
    x, y = P2(cam, (0, PR(11), 62)); ntext(img, '11T', x - 18, y - 30, hx('2ce8f5'), center=True, box=hx('124e89'))
    cx.tag_xy = None
    return img

DRAW = {'real': draw_real, 'parts': draw_parts, 'ratio': draw_ratio, 'cable': draw_cable, 'climb': draw_climb,
        'slack': draw_slack, 'light': draw_light, 'work': draw_work, 'end': draw_end}

def draw3(cx):
    return DRAW[cx.seg['id']](cx)
