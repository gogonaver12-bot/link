"""하드디스크 vs SSD 편(2세대, 3D 도트). 단위: 드라이브 장면 1 = 1mm, 비트 장면 1 = 1nm.
3.5인치 하드: 101.6 x 147 x 26.1mm, 원판(플래터) 지름 95mm x 1.27mm 3장, 7,200rpm(1초에 120바퀴).
액추에이터: 피벗-스핀들 거리 58mm, 피벗-헤드 46mm, 뒤쪽 보이스코일 모터(코일 + 두 극 자석).
헤드(펨토 슬라이더 0.85 x 0.7 x 0.23mm)는 공기 쿠션 위 약 5nm에 떠서 난다.
비트: 1.5 Tbit/in², 비트 가로세로비 4 → 비트 길이 약 10.4nm, 트랙 간격 약 41.5nm(수직 자기 기록, 위/아래 = N/S).
SSD: M.2 2280(22 x 80mm), 낸드 셀은 플로팅 게이트에 전자를 가둬 저장. 움직이는 부품 0개.
노래: beats/s-hdd 92bpm 14마디. CYCLE_BEATS=4 → slow=1이면 원판 한 바퀴 = 한 마디(1/313 속도)."""
import numpy as np, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import *
from PIL import Image, ImageDraw, ImageFont

ENGINE3 = True
SCENE_Y = 120
LOOP_MODE = 'rewind'        # 첫 구간 끝 1박을 되감듯 첫 장면으로 → 이음새 없음
NEXT_TEXT = '다음 원리: 비행기 날개는 왜 접혔다 펴질까?'
REAL_PERIOD = 1 / 120       # 원판 한 바퀴(7,200rpm)
CYCLE_BEATS = 4

BEAT = 60 / 92.0
R_TRACK = 40.0              # 바깥쪽 데이터 트랙 반지름(mm)
BIT_NM = math.sqrt((25.4e6 ** 2) / 1.5e12 / 4)     # 약 10.37nm
SLOW_FLY = 320              # 1/100,174 속도(92bpm): 박마다 표면 0.196mm(박 길이와 무관)
SLOW_BITS = 2 * math.pi * R_TRACK * 1e6 / (4 * BIT_NM)   # 박마다 1비트 → 약 1/19.0억 속도(92bpm)
BITS_LABEL = f'1/{4 * BEAT * SLOW_BITS / REAL_PERIOD / 1e8:.1f}억 속도'

TC = {'pl': (40, 110, 190), 'sp': (110, 80, 190), 'arm': (176, 120, 40), 'vcm': (200, 70, 60), 'mag': (60, 90, 190),
      'air': (40, 150, 120), 'bit': (200, 90, 40), 'nand': (40, 140, 90), 'fg': (110, 80, 190)}
SEGMENTS = [
    dict(id='real', bars=2, slow=0.25, label='실제 속도', sub='7,200rpm · 3.5인치 하드디스크',
         caps=[(0, '1초에 120바퀴', '돌며 새긴다', '7,200 rpm = 120 turns a second'),
               (4, '사진은 어디에', '새겨질까?', 'Where does your photo live?')]),
    dict(id='parts', bars=1, slow=1, sub='뚜껑 연 3.5인치 · 원판 95mm',
         caps=[(0, '거울 원판 3장에', '팔 하나가 전부', '3 mirror platters, 1 arm')],
         tags=[(0, 1, '플래터 95mm|PLATTER', TC['pl']), (1, 2, '스핀들 모터|SPINDLE MOTOR', TC['sp']),
               (2, 3, '액추에이터 팔|ACTUATOR ARM', TC['arm']), (3, 4, '보이스코일 모터|VOICE COIL MOTOR', TC['vcm'])]),
    dict(id='vcm', bars=2, slow=2, sub='팔 뒤쪽 · 위 자석판을 잘라 봄',
         caps=[(0, '팔 뒤 코일에 전기,', '자석이 밀어 휙!', 'Current + magnet = swing'),
               (4, '전류를 뒤집으면', '반대로 휙!', 'Flip the current, swing back')],
         tags=[(0, 4, '보이스코일|VOICE COIL', TC['vcm']), (4, 8, '영구자석 N·S|MAGNET', TC['mag'])]),
    dict(id='fly', bars=2, slow=SLOW_FLY, sub='헤드 옆에서 · 틈 5nm = 미세먼지의 1/500',
         caps=[(0, '원판 바깥쪽은', '시속 108km', 'Outer edge: ~108 km/h'),
               (4, '반전! 헤드는 안 닿고', '5nm 떠서 난다', 'Twist: the head flies 5 nm up')],
         tags=[(0, 4, '슬라이더 0.85mm|SLIDER', TC['arm']), (4, 8, '공기 쿠션|AIR BEARING', TC['air'])]),
    dict(id='bits', bars=3, slow=SLOW_BITS, label=BITS_LABEL, sub='트랙 확대 · 1칸 = 1비트(약 10nm)',
         caps=[(0, '원판엔 아주 작은', '자석이 줄지어 있다', 'Rows of tiny magnets'),
               (4, '쓸 땐 헤드가', 'N·S를 뒤집고', 'Write: flip N or S'),
               (8, '읽을 땐 바뀐 곳을', '1로 읽는다', 'Read: a flip = 1')],
         tags=[(0, 4, '트랙|TRACK', TC['bit']), (4, 8, '쓰기 헤드|WRITE POLE', TC['vcm']), (8, 12, '읽기 헤드|READER', TC['mag'])]),
    dict(id='ssd', bars=2, slow=1, label='SSD · 도는 부품 0개', sub='M.2 2280 · 낸드 플래시 셀 확대',
         caps=[(0, 'SSD는 도는 게', '하나도 없다', 'SSD: zero moving parts'),
               (4, '전자를 칸에 가둬', '0·1을 저장', 'Trapped electrons = data')],
         tags=[(0, 4, '낸드 플래시|NAND FLASH', TC['nand']), (4, 8, '플로팅 게이트|FLOATING GATE', TC['fg'])]),
    dict(id='end', bars=2, slow=0.25, label='실제 속도', sub='하드 vs SSD',
         caps=[(0, '하드는 자석을 돌리고', 'SSD는 전자를 가둔다', 'HDD spins magnets, SSD traps electrons')]),
]
SFX = {
    'real': [(0.0, 'click', 1.0), (0.5, 'tick', 0.6)] + [(k / 8 + 1 / 16, 'hiss', 0.22) for k in range(8)],
    'parts': [(k / 4, 'click', 0.9) for k in range(4)] + [(k / 4 + 1 / 8, 'hiss', 0.25) for k in range(4)],
    'vcm': [(0.0, 'buzz', 1.0), (0.25, 'click', 0.8), (0.5, 'buzz', 1.0), (0.75, 'click', 0.8)],
    'fly': [(0.0, 'whoosh', 1.0), (0.25, 'hiss', 0.6), (0.5, 'whoosh', 0.8), (0.75, 'hiss', 0.6)],
    'bits': [(0.0, 'tick', 1.0)],
    'ssd': [(0.0, 'tick', 0.9), (0.25, 'tick', 0.6), (0.5, 'tick', 0.9), (0.75, 'tick', 0.6)],
    'end': [(0.0, 'click', 0.9), (0.5, 'tick', 0.5)] + [(k / 8 + 1 / 16, 'hiss', 0.2) for k in range(8)],
}

# =====================================================================
# 재료
# =====================================================================
M = dict(MATS)
M.update({
    'base':  ramp('262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ead4aa'),    # 알루미늄 주물
    'plat':  ramp('181425', '262b44', '3a4466', '5a6988', 'a8b8d0', 'ffffff'),    # 거울 원판(어두운 하늘 반사)
    'platb': ramp('124e89', '2f6db8', '3a4466', '86c8f0', 'c0cbdc', 'ffffff'),
    'clamp': ramp('262b44', '5a6988', '8b9bb4', 'c0cbdc', 'dfe6f0', 'ffffff'),
    'arm':   ramp('262b44', '3a4466', '8b9bb4', 'c0cbdc', 'dfe6f0', 'ffffff'),
    'beam':  ramp('181425', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff'),
    'slider': ramp('08080c', '181425', '262b44', '3a4466', '5a6988', '8b9bb4'),
    'coil':  ramp('2e1006', '5a220c', '8e3a14', 'c45a22', 'ec8a3e', 'ffd09a'),
    'coilhot': ramp('5a2a08', '9a4a10', 'd2701e', 'f6a040', 'ffd27a', 'fff6d8'),
    'yoke':  ramp('1a1d26', '343a48', '5a6274', '8a93a6', 'c0c8d6', 'f4f8ff'),
    'nred':  ramp('3a0a10', '6e1420', 'a8202c', 'dc3a36', 'ff6a50', 'ffc0a8'),
    'sblue': ramp('0a1840', '12307a', '1c4eb4', '2e76e0', '58a4ff', 'c0e2ff'),
    'nredd': ramp('181425', '262b44', '3e2731', '5a2a3a', '733e39', 'b86f50'),
    'sblued': ramp('181425', '181425', '262b44', '262b44', '3a4466', '5a6988'),
    'flex':  ramp('3a1e04', '6e3a08', 'a85c10', 'e08a1c', 'feae34', 'fee761'),
    'pcb':   ramp('06201a', '0c3a2c', '145a40', '1e7a52', '34a06a', '8ce0a8'),
    'blackp': ramp('08080c', '101118', '1a1b24', '262833', '3a4466', '8b9bb4'),
    'gold':  ramp('733e39', 'd77643', 'feae34', 'fee761', 'ead4aa', 'ffffff'),
    'label': ramp('3a4466', '8b9bb4', 'c0cbdc', 'dfe6f0', 'ffffff', 'ffffff'),
    'hl':    ramp('124e89', '0099db', '2ce8f5', '86c8f0', 'ffffff', 'ffffff'),
    'cutc':  ramp('733e39', 'b86f50', 'e4a672', 'ead4aa', 'ffffff', 'ffffff'),
    'mat':   ramp('080b18', '0e1326', '141b34', '1a2442', '222e54', '2e3c6a'),
    'ink':   ramp('05060c', '0a0c18', '121528', '1a1e38', '262b44', '3a4466'),
})
M['_shiny'] = set(MATS['_shiny']) | {'plat', 'clamp', 'arm', 'yoke', 'coil', 'coilhot', 'gold'}

# =====================================================================
# 도형 도우미
# =====================================================================
def ring(outer, inner, y0, y1, mat, **kw):
    """xz 평면 점 목록(같은 개수, 반시계) 바깥·안쪽으로 구멍 뚫린 판(y0..y1)."""
    O = np.asarray(outer, float); I = np.asarray(inner, float); n = len(O)
    V = np.vstack([np.c_[O[:, 0], np.full(n, y0), O[:, 1]], np.c_[O[:, 0], np.full(n, y1), O[:, 1]],
                   np.c_[I[:, 0], np.full(n, y0), I[:, 1]], np.c_[I[:, 0], np.full(n, y1), I[:, 1]]])
    ob, ot, ib, it = 0, n, 2 * n, 3 * n
    F = []
    for i in range(n):
        j = (i + 1) % n
        F += [(ot + i, it + j, ot + j), (ot + i, it + i, it + j)]
        F += [(ob + j, ib + i, ob + i), (ob + j, ib + j, ib + i)]
        F += [(ob + i, ot + j, ob + j), (ob + i, ot + i, ot + j)]
        F += [(ib + j, it + i, ib + i), (ib + j, it + j, it + i)]
    return Mesh(V, F, mat, **kw)

def slab(poly, y0, y1, mat, **kw):
    """xz 다각형을 y0..y1 두께로(extrude는 xy→z라서 돌려 씀)."""
    P = np.asarray(poly, float)
    m = extrude(np.c_[P[:, 0], -P[:, 1]], 1.0, mat, **kw)
    V = m.V.copy()
    m.V = np.c_[V[:, 0], y0 + (V[:, 2] + 0.5) * (y1 - y0), -V[:, 1]]
    return m

def cylY(r, y0, y1, n, mat, **kw):
    return lathe([(r, y0), (r, y1)], n, mat, **kw)

def tubeY(ro, ri, y0, y1, n, mat, a0=0.0, a1=2 * math.pi, **kw):
    return lathe([(ri, y0), (ro, y0), (ro, y1), (ri, y1), (ri, y0)], n, mat, a0=a0, a1=a1, close=False, **kw)

_cache = {}
def cached(key, fn):
    if key not in _cache: _cache[key] = fn()
    return _cache[key]

# =====================================================================
# 하드디스크 배치(위에서 본 xz, +z가 앞, y가 위). 바닥 안쪽 면 y=0.
# =====================================================================
WX, LZ = 101.6, 147.0
SP = np.array([0.0, 18.0])          # 스핀들 중심 (x, z)
PIV = np.array([33.0, -30.0])       # 액추에이터 피벗
ARM_L = 46.0                        # 피벗 → 헤드
R_PL, T_PL = 47.5, 1.27
PL_Y = [6.0, 10.5, 15.0]            # 원판 아래면
TOP_Y = PL_Y[-1] + T_PL             # 맨 위 원판 윗면 16.27
ARM_Y = [PL_Y[0] - 1.6, 8.9, 13.4, TOP_Y + 1.15]   # 팔 4개(가운데 높이)
WALL_TOP = 22.1

def head_theta(r):
    """헤드가 반지름 r(mm) 트랙 위에 오는 팔 각도(xz 평면, atan2(z, x))."""
    d = SP - PIV; D = np.linalg.norm(d); phi = math.atan2(d[1], d[0])
    a = math.acos(np.clip((D * D + ARM_L * ARM_L - r * r) / (2 * D * ARM_L), -1, 1))
    return phi - a          # 원판 오른쪽을 쓸고 지나가는 쪽 → 코일은 뒤쪽(-z) 구석

def u2(a): return np.array([math.cos(a), math.sin(a)])

def platter_pat(rot, real=False, glow_r=None):
    def f(Pw):
        x = Pw[:, 0] - SP[0]; z = Pw[:, 2] - SP[1]
        r = np.hypot(x, z); a = np.arctan2(z, x) - rot
        bd = ((Pw[:, 0] * 0.55 + Pw[:, 2] * 1.0) / 26.0) % 1.0          # 거울에 비친 방 불빛 띠(돌지 않음)
        out = np.where(bd < 0.32, 0, np.where(bd < 0.55, -1, np.where(bd < 0.8, -2, -1))).astype(int)
        ringz = (r > 19) & (r < 46.5) & (np.abs((r / 2.4) % 1 - 0.5) < 0.09)
        out = np.where(ringz, out - 1, out)
        out = np.where(r > 46.6, -1, out)
        if not real:
            wedge = (r > 18) & (np.abs(((a * 16 / (2 * math.pi)) % 1) - 0.5) < 0.025)
            out = np.where(wedge, -3, out)
        if glow_r is not None:
            out = np.where(np.abs(r - glow_r) < 0.9, 2, out)
        return out
    return f

def base_parts(cover=True):
    ms = []
    # 바닥판 + 벽(두께 3mm), 아래 회로기판
    ms.append(box(WX, 3.0, LZ, 'base', oid=300).xf(T(0, -1.5, 0)))
    for (sx, sz, px, pz) in ((WX, 3.0, 0, LZ / 2 - 1.5), (WX, 3.0, 0, -LZ / 2 + 1.5), (3.0, LZ, WX / 2 - 1.5, 0), (3.0, LZ, -WX / 2 + 1.5, 0)):
        if not cover and pz < -60:      # 뚜껑 없는 절개: 뒷벽도 반 높이로 잘라 냄
            ms.append(box(sx, 6.0, sz, 'base', oid=301).xf(T(px, 3.0, pz))); ms.append(box(sx, 0.4, sz, 'cutc', oid=309).xf(T(px, 6.2, pz))); continue
        ms.append(box(sx, WALL_TOP, sz, 'base', oid=301).xf(T(px, WALL_TOP / 2, pz)))
    ms.append(box(WX - 6, 1.6, LZ - 30, 'pcb', oid=302).xf(T(0, -3.8, -10)))
    # 원판 둘레 슈라우드(주물 곡면 벽)
    ms.append(tubeY(R_PL + 2.6, R_PL + 1.2, 0.0, WALL_TOP - 1.0, 40, 'base', a0=math.radians(200), a1=math.radians(520), oid=303).xf(T(SP[0], 0, SP[1])))
    # 모서리 기둥(나사 자리)
    for (x, z) in ((-46, -69), (46, 69), (-46, 69), (46, -69), (-46, -20), (46, 20)):
        hp = 6.0 if (not cover and z < -60) else WALL_TOP
        ms.append(cylY(2.6, 0.0, hp, 10, 'base', oid=304).xf(T(x, 0, z)))
        ms.append(cylY(1.2, hp, hp + 0.1, 8, 'dark', oid=305).xf(T(x, 0, z)))
    # 덮개: 뒤 오른쪽 모서리만 남기고 잘라 냄(단면은 살구색)
    clip = ((-1 / math.sqrt(2), 0, 1 / math.sqrt(2)), -70 / math.sqrt(2))
    if cover: ms.append(box(WX, 1.0, LZ, 'base', clip=clip, cap='cutc', oid=306).xf(T(0, WALL_TOP + 0.5, 0)))
    if cover: ms.append(box(40, 0.1, 30, 'label', clip=clip, oid=307, pattern=lambda Pw: np.where(np.abs((Pw[:, 2] / 3.0) % 1 - 0.5) < 0.12, -2, 0)).xf(T(30, WALL_TOP + 1.05, -55)))
    # 필터·래치(작은 소품)
    ms.append(box(8, 10, 2.5, 'white', oid=308).xf(T(-38, 6, -46)))
    return ms

def spindle_parts():
    ms = [cylY(13.0, 0.0, PL_Y[0], 28, 'dark', oid=310).xf(T(SP[0], 0, SP[1]))]   # 모터 아래
    for k in range(2):                                  # 사이 링(스페이서)
        ms.append(cylY(15.5, PL_Y[k] + T_PL, PL_Y[k + 1], 24, 'clamp', oid=311).xf(T(SP[0], 0, SP[1])))
    return ms

def platter_meshes():
    return [tubeY(R_PL, 12.5, y, y + T_PL, 64, 'plat', oid=320 + k).xf(T(SP[0], 0, SP[1])) for k, y in enumerate(PL_Y)]

def clamp_meshes():
    ms = [tubeY(16.0, 5.5, TOP_Y, TOP_Y + 1.1, 24, 'clamp', oid=330), cylY(5.6, TOP_Y, TOP_Y + 1.6, 16, 'clamp', oid=331)]
    for k in range(6):
        a = 2 * math.pi * k / 6
        ms.append(cylY(1.1, TOP_Y + 1.1, TOP_Y + 1.35, 8, 'dark', oid=332).xf(T(10.5 * math.cos(a), 0, 10.5 * math.sin(a))))
    return ms

def arm_local():
    """팔 국소 좌표: 피벗 원점, +x가 헤드 쪽. y는 각 팔 높이 기준 0."""
    ms = []
    arm = [(0, -6.5), (8, -6.2), (30, -2.6), (32, -2.2), (32, 2.2), (30, 2.6), (8, 6.2), (0, 6.5), (-4, 5), (-4, -5)]
    hole = None
    for k, y in enumerate(ARM_Y):
        ms.append(slab(arm, y - 0.5, y + 0.5, 'arm', oid=340))
        # 서스펜션(로드빔, 스테인리스) + 슬라이더: 위 원판 면 쪽 / 아래 원판 면 쪽
        beam = [(31, -1.9), (44.6, -0.55), (45.4, 0.0), (44.6, 0.55), (31, 1.9)]
        for side in (-1, 1):
            if k == 0 and side == 1: pass
            surf = None
            if side == -1 and k > 0: surf = PL_Y[k - 1] + T_PL          # 아래 원판의 윗면
            if side == 1 and k < 3: surf = PL_Y[k]                       # 위 원판의 아랫면
            if surf is None: continue
            yb = (y + surf) / 2
            ms.append(slab(beam, yb - 0.06, yb + 0.06, 'beam', oid=341))
            ys = surf + (0.23 if side == -1 else -0.23)
            ms.append(box(0.85, 0.23, 0.7, 'slider', oid=342).xf(T(ARM_L, (surf + ys) / 2, 0)))
    ms.append(cylY(6.0, ARM_Y[0] - 1.0, ARM_Y[-1] + 1.0, 20, 'arm', oid=343))     # E블록
    ms.append(cylY(3.0, ARM_Y[-1] + 1.0, ARM_Y[-1] + 1.6, 12, 'clamp', oid=344))   # 피벗 너트
    # 보이스코일(반대쪽, 사다리꼴 고리) + 코일 받침
    co = [(-6, -4.5), (-21, -9.5), (-21, 9.5), (-6, 4.5)]
    ci = [(-9, -2.6), (-18.6, -5.8), (-18.6, 5.8), (-9, 2.6)]
    yc = (ARM_Y[1] + ARM_Y[2]) / 2
    ms.append(ring(co[::-1], ci[::-1], yc - 1.6, yc + 1.6, 'coil', oid=345, pattern=lambda Pw: np.where(((Pw[:, 1] * 3.0) % 1) < 0.3, -1, 0)))
    for s in (-1, 1):
        ms.append(slab([(-2, s * 4.0), (-7, s * 4.2), (-7, s * 5.4), (-2, s * 5.2)][::(1 if s > 0 else -1)], yc - 1.0, yc + 1.0, 'arm', oid=346))
    return ms

def coil_hot(ms):
    return [m.copy(mat='coilhot') if m.oid == 345 else m for m in ms]

def vcm_parts(cut=False):
    """보이스코일 자석: 피벗 둘레 부채꼴, 아래 자석(N 빨강 | S 파랑) + 위 요크판."""
    ms = []
    yc = (ARM_Y[1] + ARM_Y[2]) / 2
    th_mid = head_theta(31) + math.pi
    a0, a1 = th_mid - 0.55, th_mid + 0.55
    def sector(r0, r1, b0, b1, n=14):
        A = np.linspace(b0, b1, n)
        outer = [PIV + r1 * u2(a) for a in A] + [PIV + r0 * u2(a) for a in A[::-1]]
        return outer
    for (b0, b1, mat) in ((a0, th_mid, 'nred'), (th_mid, a1, 'sblue')):
        ms.append(slab(sector(4.5, 24.5, b0, b1), yc - 4.2, yc - 2.2, mat, oid=350 if mat == 'nred' else 351))
    ms.append(slab(sector(4.0, 25.5, a0 - 0.05, a1 + 0.05), yc - 6.0, yc - 4.2, 'yoke', oid=352))
    clip3 = ((0.0, 0.0, -1.0), -(PIV[1] - 9.0)) if cut else None     # 카메라(뒤) 쪽 반을 잘라 코일이 보이게
    ms.append(slab(sector(4.0, 25.5, a0 - 0.05, a1 + 0.05), yc + 4.2, yc + 6.0, 'yoke', clip=clip3, cap='cutc', oid=353))
    for (b0, b1, mat) in ((a0, th_mid, 'sblue'), (th_mid, a1, 'nred')):
        ms.append(slab(sector(4.5, 24.5, b0, b1), yc + 2.2, yc + 4.2, mat, clip=clip3, cap='cutc', oid=354))
    # 위·아래 판을 잇는 기둥
    for b in (a0 - 0.1, a1 + 0.1):
        p = PIV + 22 * u2(b)
        ms.append(cylY(1.6, yc - 6.0, yc + 6.0, 10, 'yoke', oid=355).xf(T(p[0], 0, p[1])))
    # 플렉스 케이블(호박색 띠): E블록 → 바닥 커넥터
    pts = [PIV + np.array([-6.5, 2.0]), np.array([14.0, -46.0]), np.array([8.0, -63.0])]
    for i in range(2):
        a, b = pts[i], pts[i + 1]; d = b - a; L = np.linalg.norm(d); ang = math.atan2(d[1], d[0])
        ms.append(box(L, 6.0, 0.3, 'flex', oid=356).xf(chain(T((a[0] + b[0]) / 2, 7.0, (a[1] + b[1]) / 2), Ry(-ang))))
    ms.append(box(16, 8, 4, 'blackp', oid=357).xf(T(8, 4, -66)))
    return ms

def backdrop_mm():
    def wallp(Pw):
        gx = np.abs(((Pw[:, 0] / 90) + 0.5) % 1 - 0.5) < 0.02
        gy = np.abs(((Pw[:, 1] / 80) + 0.5) % 1 - 0.5) < 0.02
        return np.where(gx | gy, -2, 0)
    def matp(Pw):
        g = (np.abs(((Pw[:, 0] / 25) + 0.5) % 1 - 0.5) < 0.03) | (np.abs(((Pw[:, 2] / 25) + 0.5) % 1 - 0.5) < 0.03)
        return np.where(g, -2, -1)
    ms = [box(1400, 900, 8, 'wall', pattern=wallp, outline=False, oid=901).xf(T(0, 200, -260))]
    ms.append(box(1400, 8, 900, 'mat', pattern=matp, outline=False, oid=900).xf(T(0, -9, 150)))
    for i, x in enumerate((-220, 0, 220)):
        ms.append(box(150, 200, 2, 'win', emit=True, pattern=lambda Pw: city(Pw / 60.0), oid=910 + i, outline=False).xf(T(x, 190, -255)))
        for dx in (-78, 78):
            ms.append(box(7, 215, 10, 'trim', oid=930 + i).xf(T(x + dx, 190, -254)))
        ms.append(box(165, 8, 14, 'trim', oid=950 + i).xf(T(x, 86, -252)))
    return ms

def arm_state(t, calm=False):
    """박마다 새 트랙으로 '탁' 탐색: 0.12초 안에 가고 살짝 넘쳤다 자리 잡음. 반환 (팔 각도, 지금 트랙 반지름, 박 지난 시간)."""
    k = int(math.floor(t / BEAT + 1e-6)); dt = t - k * BEAT
    def tgt(j):
        if j <= 0: return 33.0
        h = (math.sin(j * 12.9898) * 43758.5453) % 1.0
        return 21.0 + 24.0 * h if not calm else 30.0 + 6.0 * h
    r0, r1 = tgt(k - 1), tgt(k)
    x = min(1.0, dt / 0.12)
    e = 1 - (1 - x) ** 3
    over = 0.08 * math.sin(min(dt, 0.4) * 40) * math.exp(-dt / 0.06) if dt > 0.05 else 0.0
    r = r0 + (r1 - r0) * (e + over * (1 if r1 != r0 else 0))
    return head_theta(r), r, dt

def drive_scene(rot, th, real=False, hi=None, cut=False, hot=False, glow_r=None, back=True):
    ms = (list(cached('back', backdrop_mm)) if back else [m for m in cached('back', backdrop_mm) if m.oid == 900])
    ms += list(cached('base_nc' if cut else 'base', lambda: base_parts(not cut))) + list(cached('spin', spindle_parts))
    pat = platter_pat(rot, real, glow_r)
    for m in cached('plat', platter_meshes):
        ms.append(m.copy(pattern=pat, mat='hl' if hi == 'pl' and m.oid == 322 else m.mat))
    cl = cached('clamp', clamp_meshes)
    if real: cl = [m for m in cl if m.oid != 332]
    Rm = chain(T(SP[0], 0, SP[1]), Ry(-rot))
    ms += [(m.copy(mat='hl') if hi == 'sp' else m).xf(Rm) for m in cl]
    arm = cached('arm', arm_local)
    if hot: arm = coil_hot(arm)
    Ma = chain(T(PIV[0], 0, PIV[1]), Ry(-th))
    for m in arm:
        mm = m
        if hi == 'arm' and m.oid in (340, 341, 342, 343): mm = m.copy(mat='hl')
        if hi == 'vcm' and m.oid in (345, 346): mm = m.copy(mat='hl')
        ms.append(mm.xf(Ma))
    vc = cached('vcm_cut' if cut else 'vcm', lambda: vcm_parts(cut))
    if hi == 'vcm': vc = [m.copy(mat='hl') if m.oid in (350, 351, 352, 353, 354) else m for m in vc]
    ms += vc
    return ms

def head_pos(th, y=TOP_Y + 0.1):
    p = PIV + ARM_L * u2(th)
    return np.array([p[0], y, p[1]])

# =====================================================================
# 카메라
# =====================================================================
def oshot(target, yaw, elev, half, yc=240, dist=600.0):
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    up = np.array([-math.sin(y) * math.sin(e), math.cos(e), -math.cos(y) * math.sin(e)])
    ppu = 240.0 / half
    tg = np.asarray(target, float) + up * (yc - 240) / ppu
    fov = 2 * math.degrees(math.atan(half / dist))
    return (tuple(tg + d * dist), tuple(tg), fov)

def drift(sh, t, ax=0.06, ay=0.04):
    e, tg, fv = sh
    o = np.array([ax * math.sin(t * 0.7), ay * math.sin(t * 0.53 + 1.0), 0.0])
    return (tuple(np.asarray(e) + o), tuple(np.asarray(tg) + o), fv)

def mkcam(sh): return Cam(sh[0], sh[1], fov=sh[2])

DRIVE_C = (0.0, 8.0, -2.0)
SHOT = {
    'real': oshot((0.0, 8.0, 4.0), 0, 30, 96, yc=294),
    'parts': oshot((12.0, 10.0, -6.0), -45, 30, 118, yc=272),
    'vcm': oshot((PIV[0] - 3, 10.0, PIV[1] - 4), 180, 30, 36, yc=292),
}

PPU_T = 12.0    # 외곽선 깊이 문턱(0.12·0.45)이 맞는 축척: 1단위 = 6칸이 되게 키워 그림
def _wrap(pat, k): return (lambda Pw: pat(Pw / k))
def rend(ms, cam):
    ppu = (cam.H / 2) / cam.ortho; k = ppu / PPU_T
    out = []
    for m in ms:
        m2 = m.copy(); m2.V = m.V * k
        if m.pattern is not None: m2.pattern = _wrap(m.pattern, k)
        if m.clip is not None:
            cl = m.clip if isinstance(m.clip, list) else [m.clip]
            m2.clip = [(n, d * k) for (n, d) in cl]
        out.append(m2)
    c2 = Cam(cam.eye * k, cam.target * k, ortho=cam.ortho * k, snap=False)
    c2.off = cam.off.copy()
    fr = render(out, c2, M, bg=BG); fr.cam = cam
    return fr
def proj(cam, P):
    S, Z = cam.proj(np.asarray(P, float).reshape(-1, 3)); return S

# =====================================================================
# 2D 덧그림
# =====================================================================
_GM = {}; _FT = {}
def _glyphs(s, size, bold=True):
    key = (s, size, bold)
    if key in _GM: return _GM[key]
    f = _FT.get(size)
    if f is None: f = _FT[size] = ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', size, index=0)
    im = Image.new('L', (len(s) * size + 8, size + 8), 0); d = ImageDraw.Draw(im); d.text((1, 0), s, font=f, fill=255)
    a = np.asarray(im) > 70
    if bold: a = a | np.roll(a, 1, 1)
    ys, xs = np.nonzero(a)
    if len(xs): ys = ys - ys.min(); xs = xs - xs.min()
    _GM[key] = (ys, xs)
    return ys, xs

def ptext(img, s, x, y, col, size=15, box=True, center=False, border=None):
    ys, xs = _glyphs(s, size)
    if len(xs) == 0: return 0
    w = xs.max() + 1; h = ys.max() + 1
    x = int(round(x - (w / 2 if center else 0))); y = int(round(y))
    H, W = img.shape[:2]
    x = int(min(max(x, 6), W - w - 6)); y = int(min(max(y, 5), H - h - 5))
    col = np.asarray(col, float)
    if box:
        bc = col * 0.7 if border is None else np.asarray(border, float)
        img[y - 5:y + h + 5, x - 6:x + w + 6] = INK
        img[y - 4:y + h + 4, x - 5:x + w + 5] = bc
        img[y - 3:y + h + 3, x - 4:x + w + 4] = hx('0e1222')
    else:
        for (oy, ox) in ((1, 0), (0, 1), (1, 1), (-1, 0), (0, -1), (-1, -1), (1, -1), (-1, 1)):
            Y = ys + y + oy; X = xs + x + ox; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W); img[Y[ok], X[ok]] = INK
    Y = ys + y; X = xs + x; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W)
    img[Y[ok], X[ok]] = col
    return w

def star(img, x, y, k, col=None, r0=2, r1=9):
    col = hx('fee761') if col is None else col
    H, W = img.shape[:2]
    if not (-20 < x < W + 20 and -20 < y < H + 20): return
    r = r0 + (r1 - r0) * k
    for j, a in enumerate(np.linspace(0, 2 * math.pi, 8, endpoint=False)):
        rr = r if j % 2 == 0 else r * 0.6
        line2(img, x + 2 * math.cos(a), y + 2 * math.sin(a), x + rr * math.cos(a), y + rr * math.sin(a), INK if k > 0.75 else col)
    if k < 0.5 and 1 <= x < W - 2 and 1 <= y < H - 2:
        img[int(y) - 1:int(y) + 2, int(x) - 1:int(x) + 2] = WHT

def fat_arrow(img, x0, y0, x1, y1, col, head=6):
    for (o, cc) in ((1, INK), (0, col)):
        for w in (-1, 0, 1):
            if abs(x1 - x0) >= abs(y1 - y0): line2(img, x0 + o, y0 + w + o, x1 + o, y1 + w + o, cc)
            else: line2(img, x0 + w + o, y0 + o, x1 + w + o, y1 + o, cc)
        a = math.atan2(y1 - y0, x1 - x0)
        for s in (-1, 1):
            for w in range(2):
                line2(img, x1 + o, y1 + o + w, x1 - head * math.cos(a + s * 0.6) + o, y1 - head * math.sin(a + s * 0.6) + o + w, cc)

def dither_mix(a, b, k):
    H, W = a.shape[:2]
    bay = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
    thr = np.tile(bay, (H // 4 + 1, W // 4 + 1))[:H, :W]
    out = a.copy(); m = thr < k; out[m] = b[m]; return out

def seg_mt0(cx):
    key = ('mt0', cx.seg['id'])
    if key not in _cache: _cache[key] = cx.ep.mech(cx.seg['t0'] + 1e-7)[5]
    return _cache[key]

def panel(img, x0, y0, x1, y1, border=None):
    img[y0 - 2:y1 + 2, x0 - 2:x1 + 2] = INK
    img[y0 - 1:y1 + 1, x0 - 1:x1 + 1] = hx('3a4466') if border is None else border
    img[y0:y1, x0:x1] = hx('181425')

# =====================================================================
# 장면: 실제 속도(처음·끝)
# =====================================================================
def real_blur(img, cam, t):
    """1초에 120바퀴: 원판 위 트랙을 따라 번진 빛 조각(잔상)이 매 프레임 바뀜."""
    rng = np.random.default_rng(int(t * 30 + 0.5))
    for j in range(26):
        r = 20 + 26 * rng.random(); a0 = rng.random() * 2 * math.pi; L = 0.5 + 0.9 * rng.random()
        A = np.linspace(a0, a0 + L, 14)
        P = np.c_[SP[0] + r * np.cos(A), np.full(14, TOP_Y + 0.02), SP[1] + r * np.sin(A)]
        S = proj(cam, P)
        col = hx('86c8f0') if j % 3 else hx('ffffff')
        for i in range(13):
            line2(img, S[i][0], S[i][1], S[i + 1][0], S[i + 1][1], col)

def draw_real(cx, calm=False):
    t = cx.t
    sh = drift(SHOT['real'], t, 0.5, 0.35); cam = mkcam(sh)
    th, r, dt = arm_state(t, calm)
    ms = drive_scene(2 * math.pi * 120 * t, th, real=True, glow_r=r if dt > 0.12 else None)
    fr = rend(ms, cam); img = fr.col
    # 원판이 덮개 아래로 숨은 곳 빼고 잔상
    real_blur(img, cam, t)
    hp = proj(cam, [head_pos(th)])[0]
    if dt < 0.22: star(img, hp[0], hp[1], dt / 0.22, r1=11)
    if not (calm and cx.u >= 6 * cx.beat):
        lx, ly = hp[0] - 34, hp[1] + 40
        line2(img, lx + 14, ly - 4, hp[0] - 2, hp[1] + 3, WHT, dash=2)
        ptext(img, '헤드', lx, ly, hx('fee761'), 13, center=True)
    # 바퀴 수 계산판: 지금까지 돈 바퀴(1초에 120)
    n = int(t * 120) if cx.si == 0 else int(t * 120)
    panel(img, 10, 404, 124, 430, hx('feae34'))
    ptext(img, f'{n:,}바퀴', 18, 409, hx('fee761'), 15, box=False)
    panel(img, 150, 404, 262, 430)
    ptext(img, f'{t:4.1f}초', 160, 409, hx('c0cbdc'), 15, box=False)
    return img

# =====================================================================
# 부품 소개
# =====================================================================
def draw_parts(cx):
    t, u, b = cx.t, cx.u, cx.beat
    k = min(1.0, u / (b * 2.0))   # 장 안 카메라 이동: 0→2박(약 1.3초) smoothstep
    kk = ease(k)
    sh = drift(oshot((12.0 * kk, 9.0 + kk, -6.0 * kk), -45, 30, 150 - 32 * kk, yc=276 - 4 * kk), t, 0.3, 0.2)
    cam = mkcam(sh)
    rot = 2 * math.pi * cx.mt
    th, r, dt = arm_state(t)
    bi = min(3, int(u / b))
    hi = ['pl', 'sp', 'arm', 'vcm'][bi]
    fr = rend(drive_scene(rot, th, hi=hi, cut=(bi == 3)), cam); img = fr.col
    since = u - bi * b
    anchors = {'pl': (SP[0] - 30, TOP_Y, SP[1] + 20), 'sp': (SP[0], TOP_Y + 1.6, SP[1]), 'arm': tuple(head_pos(th)),
               'vcm': (PIV[0] + 2, 22, PIV[1] - 16)}
    S = proj(cam, [anchors[hi]])[0]
    if since < 0.25: star(img, S[0], S[1], since / 0.25, r1=13)
    # 이름표 쪽으로 점선
    line2(img, 70, 180, S[0], S[1], WHT, dash=2)
    if hi == 'pl':
        # 지름 자: 95mm
        A = proj(cam, [(SP[0] - R_PL, TOP_Y, SP[1]), (SP[0] + R_PL, TOP_Y, SP[1])])
        line2(img, A[0][0], A[0][1] + 1, A[1][0], A[1][1] + 1, INK); line2(img, A[0][0], A[0][1], A[1][0], A[1][1], hx('fee761'))
        ptext(img, '95mm', (A[0][0] + A[1][0]) / 2, (A[0][1] + A[1][1]) / 2 - 22, hx('fee761'), 13, center=True)
    cx.tag_xy = (8, 165)
    return img

# =====================================================================
# 보이스코일 모터
# =====================================================================
def draw_vcm(cx):
    t, u, b = cx.t, cx.u, cx.beat
    k = cx.beat_idx; dt = cx.beat_since
    side = 1 if (int(u / b + 1e-6) % 2 == 0) else -1
    r_from, r_to = (22.0, 43.0) if side > 0 else (43.0, 22.0)
    x = min(1.0, dt / 0.14); e = 1 - (1 - x) ** 3
    over = 0.06 * math.sin(min(dt, 0.4) * 38) * math.exp(-dt / 0.07) if dt > 0.06 else 0
    r = r_from + (r_to - r_from) * (e + over)
    th = head_theta(r)
    sh = drift(SHOT['vcm'], t, 0.12, 0.08); cam = mkcam(sh)
    hot = dt < 0.3
    fr = rend(drive_scene(2 * math.pi * cx.mt, th, cut=True, hot=hot, back=False), cam); img = fr.col
    yc = (ARM_Y[1] + ARM_Y[2]) / 2 + 1.7
    # 코일 고리 위 전류 화살표(박마다 방향 바뀜)
    loop = [(-7.5, -3.6), (-19.8, -7.6), (-19.8, 7.6), (-7.5, 3.6)]
    Ma = lambda p: PIV + np.array([p[0] * math.cos(th) - p[1] * math.sin(th), p[0] * math.sin(th) + p[1] * math.cos(th)])
    W3 = [np.array([Ma(p)[0], yc, Ma(p)[1]]) for p in loop]
    S = proj(cam, W3)
    order = [0, 1, 2, 3, 0] if side > 0 else [0, 3, 2, 1, 0]
    col = hx('feae34') if hot else hx('d77643')
    for i in range(4):
        a, c_ = S[order[i]], S[order[i + 1]]
        chevrons(img, a[0], a[1], c_[0], c_[1], t * (2.0 if hot else 0.6), col, gap=9, size=4)
    # 힘 화살표(코일이 밀리는 쪽 = 팔이 도는 반대쪽)
    cc = np.mean(S, 0)
    ang = th + math.pi + (math.pi / 2) * (-side)
    if dt < 0.35:
        d3 = np.array([math.cos(ang), 0, math.sin(ang)])
        cw = np.mean(W3, 0)
        E = proj(cam, [cw, cw + d3 * 9])
        fat_arrow(img, E[0][0], E[0][1], E[1][0], E[1][1], hx('ffffff'))
        star(img, cc[0], cc[1], dt / 0.35, col=hx('feae34'), r1=14)
    # N/S 글자(아래 자석)
    th_mid = head_theta(31) + math.pi
    for (dd, txt, cl) in ((-0.3, 'N', hx('ff6a50')), (0.3, 'S', hx('58a4ff'))):
        p = PIV + 25.5 * u2(th_mid + dd)
        P = proj(cam, [(p[0], yc - 5.5, p[1])])[0]
        ptext(img, txt, P[0] - 4, P[1] - 4, cl, 13)
    # 헤드 쪽 끝 표시
    hp = proj(cam, [head_pos(th)])[0]
    if dt < 0.2: star(img, hp[0], hp[1], dt / 0.2, r1=8)
    panel(img, 150, 404, 262, 430, hx('feae34') if hot else None)
    ptext(img, '전류 → ' if side > 0 else '← 전류', 160, 409, hx('fee761'), 15, box=False)
    cx.tag_xy = (8, 165)
    return img

# =====================================================================
# 헤드 비행(옆에서) — 단위 mm, 슬라이더가 원점, 공기는 +x로 흐름
# =====================================================================
def fly_static():
    ms = []
    # 슬라이더(펨토: 길이 0.85 x 폭 0.7 x 높이 0.23mm, 알틱 세라믹). 뒤끝(+x)에 읽기·쓰기 소자와 금 패드
    ms.append(box(0.85, 0.23, 0.7, 'slider', oid=400).xf(T(0, 0.115 + 0.002, 0)))
    ms.append(box(0.03, 0.10, 0.12, 'coil', oid=401).xf(T(0.437, 0.055, 0.0)))
    for k in range(4):
        ms.append(box(0.02, 0.05, 0.09, 'gold', oid=405).xf(T(0.432, 0.16, -0.26 + k * 0.17)))
    # 짐벌 혀 + 로드빔(스테인리스 0.06mm) + 구리 배선 2줄: 슬라이더 위에서 뒤(-z)로 비스듬히 올라감
    ms.append(box(0.62, 0.025, 0.8, 'beam', oid=402).xf(T(0, 0.245, -0.05)))
    ms.append(cylY(0.05, 0.23, 0.26, 8, 'clamp', oid=404))   # 딤플(누르는 점)
    beam = [(-0.3, 0.3), (0.3, 0.3), (0.55, -7.0), (-0.55, -7.0)]
    ms.append(slab(beam, 0.0, 0.06, 'clamp', oid=403, pattern=lambda Pw: np.where(np.abs((Pw[:, 2] / 0.5) % 1 - 0.5) < 0.05, -1, 0)).xf(chain(T(0, 0.27, 0.0), Rx(-0.12))))
    for dx in (-0.2, 0.2):
        tr = [(dx - 0.025, 0.35), (dx + 0.025, 0.35), (dx * 1.5 + 0.025, -7.0), (dx * 1.5 - 0.025, -7.0)]
        ms.append(slab(tr, 0.0, 0.02, 'copper', oid=406, outline=False).xf(chain(T(0, 0.335, 0.0), Rx(-0.12))))
    # 원판 단면(앞쪽을 잘라 냄): 알루미늄 기판 1.27mm
    hatch = lambda Pw: np.where(np.abs(((Pw[:, 0] + Pw[:, 1]) / 0.12) % 1 - 0.5) < 0.12, -2, np.where(Pw[:, 1] > -0.03, 1, 0))
    ms.append(box(14.0, T_PL, 0.02, 'cutc', oid=411, pattern=hatch).xf(T(0, -T_PL / 2, 1.2)))
    return ms

def fly_surface(s_mm):
    def pat(Pw):
        x = Pw[:, 0] - s_mm
        tick = np.abs((x / 0.196) % 1 - 0.5) > 0.47
        trk = np.abs((Pw[:, 2] / 0.09) % 1 - 0.5) < 0.07
        bd = ((Pw[:, 0] * 0.35 - Pw[:, 2] * 1.0) / 2.6) % 1.0
        base = np.where(bd < 0.35, 0, np.where(bd < 0.6, -1, -2))
        return np.where(tick, -3, np.where(trk, base - 1, base))
    return [box(14.0, T_PL, 10.0, 'plat', pattern=pat, oid=410).xf(T(0, -T_PL / 2, 1.2 - 5.0))]

FSHOT = oshot((0.0, 0.12, 0.0), 0, 14.4775, 1.0, yc=280)

def fly_inset(t, s_nm, beat_since):
    """확대 3만 배: 슬라이더 뒤끝과 원판 사이 5nm 틈. 1.2칸 = 1nm."""
    h = w = 104; a = np.zeros((h, w, 3)); a[:] = hx('0e1222')
    ppn = 1.2
    ys = 62                                         # 원판 표면 y
    # 원판: 윤활·보호막(얇은 회색) + 자기층 비트(빨강/파랑)
    a[ys:ys + 3] = hx('8b9bb4'); a[ys + 3:ys + 6] = hx('3a4466')
    L = BIT_NM * ppn
    for j in range(-2, 14):
        x0 = j * L - (s_nm * ppn) % L - ((s_nm * ppn) // L % 2) * 0
        idx = j + int((s_nm * ppn) // L)
        up = math.sin(idx * 7.1) > 0
        xa, xb = int(x0), int(x0 + L) - 1
        if xb < 0 or xa >= w: continue
        a[ys + 6:ys + 22, max(0, xa):min(w, xb)] = hx('a22633') if up else hx('124e89')
        mx = (xa + xb) // 2
        if 2 <= mx < w - 2:
            yy = ys + 9 if up else ys + 18
            a[ys + 9:ys + 19, mx:mx + 1] = hx('ffffff') if up else hx('c0cbdc')
            if up: a[ys + 8, mx - 1:mx + 2] = hx('ffffff')
            else: a[ys + 19, mx - 1:mx + 2] = hx('c0cbdc')
    a[ys + 22:] = hx('262b44')
    # 슬라이더 뒤끝(왼쪽 위 덩어리) — 표면에서 5nm 위
    gap = int(round(5 * ppn))
    yb = ys - gap
    a[8:yb, 0:70] = hx('262b44'); a[8:yb, 0:70][::4] = hx('3a4466')
    a[yb - 2:yb, 0:70] = hx('5a6988')
    a[yb - 16:yb - 2, 54:62] = hx('c45a22')          # 쓰기 소자
    a[yb - 16:yb - 2, 44:47] = hx('2ce8f5')          # 읽기 소자
    # 틈 표시
    line2(a, 80, yb - 12, 80, yb - 1, hx('fee761')); line2(a, 80, ys + 12, 80, ys, hx('fee761'))
    line2(a, 77, yb - 3, 80, yb, hx('fee761')); line2(a, 83, yb - 3, 80, yb, hx('fee761'))
    line2(a, 77, ys + 3, 80, ys, hx('fee761')); line2(a, 83, ys + 3, 80, ys, hx('fee761'))
    # 공기 흐름(틈 사이로 흐르는 점)
    for j in range(6):
        xx = int((t * 60 + j * 17) % 72)
        a[ys - gap // 2 - 1: ys - gap // 2 + 1, xx:xx + 3] = hx('86c8f0')
    return a

def draw_fly(cx):
    t, u, b = cx.t, cx.u, cx.beat
    mt0 = seg_mt0(cx)
    s_mm = (cx.mt - mt0) * 2 * math.pi * R_TRACK
    k = min(1.0, u / (b * 2.0)); kk = ease(k)   # 0→2박 smoothstep
    e, tg, fv = FSHOT
    sh = drift((e, tg, fv * (1.25 - 0.25 * kk)), t, 0.004, 0.003)
    cam = mkcam(sh)
    ms = fly_surface(s_mm) + list(cached('flys', fly_static))
    fr = rend(ms, cam); img = fr.col
    since = cx.beat_since
    # 공기: 앞끝 밑으로 빨려 들어가 뒤끝으로(틈은 너무 얇아 선 하나로 보임)
    A = proj(cam, [(-1.6, 0.0, 0.36), (-0.43, 0.0, 0.36), (0.43, 0.0, 0.36), (1.6, 0.0, 0.36)])
    fast = 3.0 if since < 0.2 else 1.0
    chevrons(img, A[0][0], A[0][1] + 4, A[1][0] - 2, A[1][1] + 4, t * fast, hx('2ce8f5'), gap=10, size=4)
    chevrons(img, A[2][0] + 4, A[2][1] + 4, A[3][0], A[3][1] + 4, t * fast, hx('2ce8f5'), gap=10, size=4)
    line2(img, A[1][0], A[1][1] + 1, A[2][0], A[2][1] + 1, hx('86c8f0'))
    if since < 0.25:
        star(img, A[2][0], A[2][1], since / 0.25, col=hx('2ce8f5'), r1=13)
        star(img, A[1][0], A[1][1] + 2, min(1, since / 0.18), col=hx('86c8f0'), r1=8)
    ptext(img, '공기', A[0][0] + 22, A[0][1] + 12, hx('2ce8f5'), 12, box=False, center=True)
    Cf = proj(cam, [(0.0, -0.06, 1.2)])[0]
    ptext(img, '원판 단면(알루미늄)', 200, min(Cf[1], 380), hx('ffffff'), 12, center=True)
    panel(img, 10, 404, 128, 430, hx('feae34'))
    ptext(img, '시속 108km', 18, 409, hx('fee761'), 15, box=False)
    # 확대경: 뒤끝 틈(3만 배)
    S = proj(cam, [(0.43, 0.0, 0.36)])[0]
    s_nm = s_mm * 1e6 / 4e5
    ins = fly_inset(t, s_nm, since)
    big = u >= 4 * b
    r = 52 if big else 42
    cxm, cym = 198, (210 if big else 204)
    magnifier(img, ins, cxm, cym, r, src_xy=(S[0], S[1]))
    ptext(img, '틈 5nm' if big else '3만 배 확대', cxm, cym + r + 8, hx('fee761') if big else hx('c0cbdc'), 13, center=True)
    cx.tag_xy = (8, 165)
    return img

# =====================================================================
# 비트(트랙 확대) — 단위 nm. 트랙은 -x로 흐름(박마다 1비트)
# =====================================================================
TRK_P = 41.5; TRK_W = 34.0; MED_T = 9.0
X_W = 2 * BIT_NM                    # 쓰기 헤드 x(비트 경계에 맞춤)
X_R = X_W - 4 * BIT_NM              # 읽기 헤드 x(쓰고 4박 뒤 읽음)
J_W0 = 6                            # 4박째 쓰기 헤드 밑에 오는 비트 번호(= 4 + X_W/BIT)
def old_bit(j, tr): return math.sin(j * 4.13 + tr * 9.7 + 1.3) > 0
DATA = [1, 0, 0, 1]
def bits_info(cx):
    mt0 = seg_mt0(cx)
    return (cx.mt - mt0) * 2 * math.pi * R_TRACK * 1e6

def bit_value(j, tr, s_now):
    """가운데 트랙의 비트 6~9는 4~7박에 쓰기 헤드를 지나며 새 데이터로 바뀜."""
    if tr == 0 and J_W0 <= j < J_W0 + 4 and s_now >= (j - 2) * BIT_NM - 0.05:
        return bool(DATA[j - J_W0]), True
    return old_bit(j, tr), False

def read_bits(n):
    out = []
    for i in range(n):
        a_ = DATA[i]; p_ = DATA[i - 1] if i > 0 else int(old_bit(J_W0 - 1, 0))
        out.append('1' if a_ != p_ else '0')
    return out

def bits_scene(s, cx):
    ms = []
    j0 = int(math.floor((s - 110) / BIT_NM)); j1 = int(math.ceil((s + 110) / BIT_NM))
    u_b = cx.u / cx.beat
    vals = {}
    for tr in (-2, -1, 0, 1, 2):
        for j in range(j0, j1 + 1):
            x = j * BIT_NM - s
            v, new = bit_value(j, tr, s)
            vals[(j, tr)] = (v, new, x)
            mat = ('nred' if v else 'sblue') if (tr == 0 and (new or u_b < 4)) else ('nredd' if v else 'sblued')
            ms.append(box(BIT_NM - 0.9, MED_T, TRK_W, mat, oid=500 + (j % 7) + 10 * (tr + 2)).xf(T(x, -MED_T / 2, tr * TRK_P)))
    # 기판(유리/알루미늄)과 트랙 사이 홈
    ms.append(box(200, 6, 160, 'ink', oid=520, outline=False).xf(T(0, -MED_T - 3, 0)))
    # 쓰기 헤드(극 + 코일), 읽기 헤드(실드 두 장 사이 소자) — 5nm 위
    wpole = 'hl' if (4 <= u_b < 8 and cx.beat_since < 0.2) else 'yoke'
    ms.append(box(6.0, 30, TRK_W * 0.9, wpole, oid=530).xf(T(X_W, 5 + 15, 0)))
    ms.append(box(16, 6, TRK_W * 1.3, 'yoke', oid=531).xf(T(X_W + 10, 5 + 30 + 3, 0)))
    ms.append(box(6.0, 26, TRK_W * 1.3, 'yoke', oid=535).xf(T(X_W + 16, 5 + 20, 0)))
    for dy in (10, 18):
        ms.append(box(9, 3, TRK_W * 1.1, 'coil', oid=532).xf(T(X_W + 1.5, 5 + dy, 0)))
    rd = 'hl' if (u_b >= 8 and cx.beat_since < 0.2) else 'arm'
    for dx in (-4.0, 4.0):
        ms.append(box(3.0, 34, TRK_W * 1.3, 'yoke', oid=533).xf(T(X_R + dx, 5 + 17, 0)))
    ms.append(box(1.8, 26, TRK_W * 0.9, rd, oid=534).xf(T(X_R, 5 + 13, 0)))
    return ms, vals

BSHOT = oshot((0.0, 0.0, 0.0), 0, 30, 88, yc=292)
def draw_bits(cx):
    t, u, b = cx.t, cx.u, cx.beat
    s = bits_info(cx)
    k = min(1.0, u / (b * 2.0))   # 0→2박 smoothstep
    e, tg, fv = BSHOT
    sh = drift((e, tg, fv * (1.25 - 0.25 * ease(k))), t, 0.25, 0.18)
    cam = mkcam(sh)
    ms, vals = bits_scene(s, cx)
    fr = rend(ms, cam); img = fr.col
    since = cx.beat_since
    u_b = u / b
    # 비트마다 N/S 글자(가운데 트랙)
    for (j, tr), (v, new, x) in vals.items():
        if tr != 0 or not (-110 < x < 110): continue
        P = proj(cam, [(x, 0.2, 0.0)])[0]
        if 10 < P[0] < 260:
            ptext(img, 'N' if v else 'S', P[0], P[1] - 6, hx('ffffff') if new or u_b < 4 else hx('8b9bb4'), 11, box=False, center=True)
    Wp = proj(cam, [(X_W, 0.5, 0.0), (X_R, 0.5, 0.0), (X_W, 40, 0.0), (X_W, 42, 0.0), (X_R, 42, 0.0)])
    ptext(img, '쓰기', Wp[3][0], Wp[3][1] - 18, hx('ff6a50') if 4 <= u_b < 8 else hx('c0cbdc'), 13, center=True)
    ptext(img, '읽기', Wp[4][0], Wp[4][1] - 18, hx('2ce8f5') if u_b >= 8 else hx('c0cbdc'), 13, center=True)
    if 4 <= u_b < 8:
        if since < 0.25:
            star(img, Wp[0][0], Wp[0][1], since / 0.25, r1=13)
            fat_arrow(img, Wp[2][0] + 22, Wp[2][1] - 4, Wp[0][0] + 14, Wp[0][1] - 18, hx('feae34'))
    if u_b >= 8 and since < 0.25:
        star(img, Wp[1][0], Wp[1][1], since / 0.25, col=hx('2ce8f5'), r1=13)
    # 아래 띠: 쓴 값 / 읽은 1·0
    panel(img, 10, 404, 262, 432)
    if u_b < 4:
        ptext(img, '헌 데이터가 지나감', 136, 411, hx('8b9bb4'), 13, box=False, center=True)
    elif u_b < 8:
        n = min(4, int(u_b - 4 + 1e-6) + 1)
        sym = ' '.join('N' if DATA[i] else 'S' for i in range(n))
        ptext(img, '쓰기: ' + sym, 22, 411, hx('fee761'), 15, box=False)
    else:
        n = min(4, int(u_b - 8 + 1e-6) + 1)
        out = read_bits(n)
        ptext(img, '읽기: ' + ' '.join(out), 22, 411, hx('2ce8f5'), 15, box=False)
    ppu = (cam.H / 2) / cam.ortho; Lw = BIT_NM * ppu
    img[384:390, 150:150 + int(Lw)] = INK; img[385:389, 151:150 + int(Lw) - 1] = hx('fee761')
    ptext(img, f'= {BIT_NM:.1f}nm', 154 + Lw, 378, hx('fee761'), 12, box=False)
    cx.tag_xy = (70, 352)
    return img

# =====================================================================
# SSD — 단위 mm. M.2 2280
# =====================================================================
def chip_pat(Pw):
    return np.where((np.abs((Pw[:, 2] / 1.6) % 1 - 0.5) < 0.12) & (np.abs(Pw[:, 0] % 18 - 9) < 5), 1, 0)

def ssd_static():
    ms = list(cached('back', backdrop_mm))
    ms.append(box(120, 1.0, 70, 'base', oid=609, pattern=lambda Pw: np.where(np.abs((Pw[:, 0] / 10) % 1 - 0.5) < 0.03, -1, 0)).xf(T(-4, -0.5, 0)))
    ms.append(box(80, 0.8, 22, 'pcb', oid=600).xf(T(0, 0.4, 0)))
    ms.append(box(4.0, 0.82, 20, 'gold', oid=601, pattern=lambda Pw: np.where(np.abs((Pw[:, 2] / 0.5) % 1 - 0.5) < 0.2, -2, 0)).xf(T(38, 0.41, 0)))
    ms.append(box(12, 1.2, 12, 'blackp', oid=602, pattern=chip_pat).xf(T(24, 1.4, 0)))                 # 컨트롤러
    ms.append(box(8, 1.0, 10, 'blackp', oid=603).xf(T(10, 1.3, 2)))                  # DRAM
    for k, x in enumerate((-8.0, -28.0)):                                            # 낸드 2개(12x18)
        ms.append(box(18, 1.3, 12, 'blackp', oid=604 + k, pattern=chip_pat).xf(T(x, 1.45, 0)))
        ms.append(cylY(0.8, 2.1, 2.15, 8, 'white', oid=606).xf(T(x - 7.5, 0, -4.5)))
    ms.append(cylY(1.8, 0.0, 0.85, 12, 'gold', oid=607).xf(T(-38.5, 0, 0)))          # 나사 홈
    for k in range(10):
        ms.append(box(1.0, 0.5, 0.6, 'yoke', oid=608).xf(T(14 - k * 0.0 - (k % 5) * 1.6, 1.05, -8.5 + (k // 5) * 1.0)))
    return ms

SSHOT = oshot((-6.0, 0.0, 0.0), -45, 30, 44, yc=318)

def cell_inset(u, b, beat_since):
    """낸드 셀 단면(플로팅 게이트형): 위 컨트롤 게이트, 산화막, 플로팅 게이트, 얇은 터널 산화막, 채널."""
    h = w = 112; a = np.zeros((h, w, 3)); a[:] = hx('0e1222')
    ub = u / b
    # 기판(실리콘) + 소스·드레인
    a[78:, :] = hx('5a6988'); a[78:88, 6:30] = hx('124e89'); a[78:88, 82:106] = hx('124e89')
    # 터널 산화막
    a[72:78, 26:86] = hx('c0cbdc')
    # 플로팅 게이트
    a[52:72, 26:86] = hx('68386c'); a[52:54, 26:86] = hx('b55088')
    # 위 산화막 + 컨트롤 게이트
    a[44:52, 26:86] = hx('c0cbdc'); a[22:44, 26:86] = hx('733e39'); a[22:24, 26:86] = hx('d77643')
    # 갇힌 전자 수(박마다 3개씩, 4박에 가득)
    n_in = min(12, 3 * (int(ub) + 1)) if ub < 4 else 12
    rng = np.random.default_rng(7)
    pos = [(30 + int(52 * rng.random()), 56 + int(12 * rng.random())) for _ in range(12)]
    for i in range(n_in):
        x, y = pos[i]
        jig = 1 if (int(u * 12) + i) % 2 else 0
        a[y + jig:y + jig + 3, x:x + 3] = hx('2ce8f5'); a[y + jig + 1, x + 1] = hx('ffffff')
    # 박마다 채널에서 터널 산화막을 뚫고 올라가는 전자
    if ub < 4 and beat_since < 0.25:
        kk = beat_since / 0.25
        for i in range(3):
            x = 38 + i * 16; y = int(88 - kk * 26)
            a[y:y + 3, x:x + 3] = hx('fee761')
    # 채널 전자(움직임)
    for i in range(7):
        x = int((u * 40 + i * 15) % 76) + 18
        a[90:93, x:x + 3] = hx('86c8f0')
    return a, n_in

def draw_ssd(cx):
    t, u, b = cx.t, cx.u, cx.beat
    k = min(1.0, u / (b * 2.0))   # 0→2박 smoothstep
    e, tg, fv = SSHOT
    sh = drift((e, tg, fv * (1.2 - 0.2 * ease(k))), t, 0.25, 0.18)
    cam = mkcam(sh)
    ms = list(cached('ssd', ssd_static))
    ub = u / b
    if ub < 4 and cx.beat_since < 0.2:
        ms = [m.copy(mat='hl') if m.oid == 604 else m for m in ms]
    fr = rend(ms, cam); img = fr.col
    S = proj(cam, [(-8.0, 2.1, 0.0)])[0]
    ins, n_in = cell_inset(u, b, cx.beat_since)
    r = 46 if ub < 4 else 54
    cxm, cym = 186, 196 if ub < 4 else 204
    magnifier(img, ins, cxm, cym, r, src_xy=(S[0], S[1]))
    if cx.beat_since < 0.25:
        star(img, cxm - 1, cym + 6, cx.beat_since / 0.25, col=hx('2ce8f5'), r1=12)
    # 저장 값: 전자가 가득하면 0(SLC 기준), 비면 1
    panel(img, 10, 404, 262, 432)
    if ub < 4:
        ptext(img, f'갇힌 전자 {n_in}개', 22, 411, hx('2ce8f5'), 15, box=False)
    else:
        ptext(img, '가득 = 0 · 비면 = 1', 22, 411, hx('fee761'), 15, box=False)
    cx.tag_xy = (8, 165)
    return img

def draw_end(cx):
    return draw_real(cx, calm=(cx.u >= 4 * cx.beat))

DRAW = {'real': draw_real, 'parts': draw_parts, 'vcm': draw_vcm, 'fly': draw_fly, 'bits': draw_bits, 'ssd': draw_ssd, 'end': draw_end}

def draw3(cx):
    return DRAW[cx.seg['id']](cx)
