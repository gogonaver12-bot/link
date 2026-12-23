"""전력량계(계량기) 편(2세대, 3D 도트). 모델 좌표 mm, 렌더는 1단위 = 10mm(US).  원리 #25 · 전기 속.
기계식(유도형, 페라리스) 단상 계량기: 실제 크기 예 미쓰비시 M1B(30A) 겉 155 x 137 x 113mm, 계기정수 200V 600 rev/kWh.
  알루미늄 원판(지름 90, 두께 1) 뒤쪽에 구동 소자: 위 E자 철심 + 전압 코일(가는 선 수천 번), 아래 U자 철심 + 전류 코일(굵은 선 몇 번).
  앞 오른쪽에 C자 영구자석(브레이크), 축 위 웜 → 톱니 → 숫자 바퀴(계량 숫자판).
박: 78bpm 12마디(박 0.769초, 노래 beats/s-meter). 한 사이클(CYCLE_BEATS=4박=3.08초) = 원판 한 바퀴.
  600 rev/kWh 계량기에서 2kW를 쓰면 한 바퀴 = 3600/(600x2) = 3.0초 → 첫 구간은 한 마디(3.08초)에 한 바퀴, 실제와 2.6% 차이('실제 속도').
  교류 60Hz 한 주기(1/60초)를 한 마디(3.08초)로 → 약 1/185 속도(구간 slow=60*REAL_PERIOD, 원판도 같은 배율).
전자식: 션트(전류) + 분압 저항(전압) → 계량 칩이 1초 약 4,000번 V x I를 곱해 더함 → 1Wh마다 LED 1번(1000 imp/kWh).
  4.8kW면 1Wh = 0.75초 ≈ 한 박(0.769초, 2.5% 차이) → LED가 박마다 깜빡(실제 속도)."""
import numpy as np, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import *
from PIL import Image, ImageDraw, ImageFont

ENGINE3 = True
SCENE_Y = 120
NEXT_TEXT = '다음 원리: 전구는 왜 뜨거울까?'
LOOP_MODE = 'cycle'           # 첫 구간(실제 속도)은 한 마디에 한 바퀴로 되풀이 → 끝 1박이 같은 위상으로 이어짐
BPM = 78.0
BEAT = 60 / BPM
K_REV = 600                   # rev/kWh
P_KW = 2.0
REAL_PERIOD = 3600 / (K_REV * P_KW)   # 3.0초 = 한 바퀴(한 마디 3.08초와 2.6% 차이)
AC_SLOW = 60 * REAL_PERIOD           # 교류 한 주기(1/60초)를 한 마디로 늘리는 구간의 slow(원판도 같은 배율)
P_LED = 4.8                          # kW: 1000 imp/kWh에서 1Wh = 0.75초 ≈ 한 박
T_LED = 3600 / (1000 * P_LED)        # 0.75초
def _n(x): return f'{x:g}'
T_COUNT = round(3600 * 10 / (K_REV * P_KW))   # 10바퀴 시간(초) = 30
CYCLE_BEATS = 4

TC = {'vc': (196, 96, 30), 'cc': (190, 74, 47), 'mag': (162, 38, 51), 'reg': (90, 105, 136), 'field': (18, 120, 170),
      'eddy': (200, 120, 20), 'tq': (60, 130, 80), 'nob': (180, 40, 60), 'brk': (40, 110, 200), 'k': (150, 110, 30),
      'shunt': (110, 80, 190), 'led': (200, 40, 60)}
SEGMENTS = [
    dict(id='real', bars=2, slow=1, label='실제 속도', sub=f'{_n(P_KW)}kW 사용 · 600 rev/kWh',
         caps=[(0, '원판 600바퀴', '= 전기 1kWh', '600 disc turns = 1 kWh'),
               (4, f'{_n(P_KW)}kW를 쓰면', f'{_n(REAL_PERIOD)}초에 한 바퀴', f'{_n(P_KW)} kW → one turn every {_n(REAL_PERIOD)} s')]),
    dict(id='parts', bars=1, slow=2, sub='기계식(유도형) 계량기 · 덮개를 벗김',
         caps=[(0, '덮개를 벗기면', '코일 2개와 원판', 'Voltage coil, current coil, disc'),
               (2, '앞엔 브레이크 자석', '위엔 숫자 바퀴', 'Brake magnet + register')],
         tags=[(0, 1, '전압 코일|VOLTAGE COIL', TC['vc']), (1, 2, '전류 코일|CURRENT COIL', TC['cc']),
               (2, 3, '브레이크 자석|BRAKE MAGNET', TC['mag']), (3, 4, '숫자 바퀴|REGISTER', TC['reg'])]),
    dict(id='eddy', bars=3, slow=AC_SLOW, no_snap=True, sub='60Hz를 느리게 · 교류 한 주기 = 1마디',
         caps=[(0, '전압·전류 자기장이', '90° 엇갈려 뛴다', 'Two fluxes out of step (90° at PF 1)'),
               (4, '옆으로 가는 자기장이', '원판에 맴돌이 전류', 'Moving field → eddy currents'),
               (8, '미는 힘이 V×I에 비례', '= 쓰는 전력을 잰다', 'Torque ∝ V·I·cosφ = power')],
         tags=[(0, 4, '자기장 이동|SHIFTING FIELD', TC['field']), (4, 8, '맴돌이 전류|EDDY CURRENTS', TC['eddy']),
               (8, 12, '힘이 전력에 비례|TORQUE ∝ POWER', TC['tq'])]),
    dict(id='brake', bars=2, slow=1, label='브레이크 자석을 빼면?', sub='원리 그림 · 빨라지는 속도는 과장',
         caps=[(0, '반전! 자석을 빼면', '원판이 계속 빨라짐', 'No brake magnet: it runs away'),
               (4, '빠를수록 세게 제동', '속도가 전력에 비례', 'Eddy brake ∝ speed → speed ∝ power')],
         tags=[(0, 4, '제동 없음|NO BRAKE', TC['nob']), (4, 8, '와전류 제동|EDDY BRAKE', TC['brk'])]),
    dict(id='count', bars=1, slow=1, label='전기기능사 공식', sub='계기정수 K = 600 rev/kWh',
         caps=[(0, 'P = 3600n / tK', f'{T_COUNT}초 10바퀴={_n(P_KW)}kW', 'P[kW] = 3600·n / (t·K)')],
         tags=[(0, 4, '계기정수|METER CONSTANT', TC['k'])]),
    dict(id='smart', bars=1, slow=AC_SLOW, sub='전자식 계량기 · 원리 그림 · 60Hz를 느리게',
         caps=[(0, '전자식은 원판 대신', '칩이 V×I를 곱한다', 'Smart meter: a chip multiplies V×I'),
               (2, '1초에 약 4,000번', '곱해서 쌓는다', '~4,000 samples/s, summed to kWh')],
         tags=[(0, 4, '션트+분압 저항|SHUNT + DIVIDER', TC['shunt'])]),
    dict(id='led', bars=1, slow=1, label=f'{_n(P_LED)}kW일 때 실제 속도', sub='1000 imp/kWh · 깜빡 1번 = 1Wh',
         caps=[(0, '1Wh마다 LED 깜빡', '깜빡임 수 = 요금', '1 blink = 1 Wh (1000 imp/kWh)')],
         tags=[(0, 4, 'LED 1번 = 1Wh|1000 imp/kWh', TC['led'])]),
    dict(id='end', bars=1, slow=1, label='실제 속도', sub=f'{_n(P_KW)}kW 사용 · 600 rev/kWh'),
]
_AC = AC_SLOW * 4    # slow=AC_SLOW 구간: 한 사이클 = 720박
SFX = {
    'real': [(0.0, 'click', 0.8), (0.0, 'buzz', 0.3)] + [(k / 4, 'tick', 0.55) for k in (1, 2, 3)],
    'end': [(0.0, 'click', 0.8), (0.0, 'buzz', 0.3)] + [(k / 4, 'tick', 0.55) for k in (1, 2, 3)],
    'parts': [(k / 8, 'tick', 0.65) for k in range(8)] + [(0.0, 'whoosh', 0.4)],
    'eddy': [(k / _AC, 'buzz', 0.55) for k in range(12)] + [(k / _AC, 'tick', 0.45) for k in range(12)],
    'brake': [(0.0, 'clunk', 0.5)] + [(k / 4, 'whoosh', 0.35) for k in (1, 2, 3)],
    'count': [(k / 4, 'click', 0.75) for k in range(4)],
    'smart': [(k / _AC, 'tick', 0.6) for k in range(4)] + [(0.0, 'buzz', 0.3)],
    'led': [(k / 4, 'click', 0.45) for k in range(4)] + [(k / 4, 'tick', 0.75) for k in range(4)],
}

# =====================================================================
# 재료
# =====================================================================
M = dict(MATS)
M.update({
    'bak':   ramp('101016', '1c1c26', '2a2a38', '3c3c50', '545470', '7a7a96'),     # 베이클라이트(검정)
    'cover': ramp('141824', '232a3a', '343e54', '4a5670', '66748e', '96a2bc'),
    'plate': ramp('5a6988', '8b9bb4', 'ead4aa', 'ead4aa', 'ffffff', 'ffffff'),     # 명판(크림)
    'disc':  ramp('3a4050', '5a6274', '7e889c', 'a4aec0', 'c8d0dc', 'f4f8ff'),
    'lam':   ramp('1e2230', '343a4e', '50586e', '737d96', '9ba6bc', 'c8d0dc'),
    'brick': ramp('2a1820', '3e2731', '5a3236', '733e39', '8a4c44', 'a8604e'),
    'lamhot': ramp('0a2a44', '124a72', '1e6aa0', '2e8cc8', '58b4e6', 'b4e6ff'),
    'cophot': ramp('5a2a08', '9a4a10', 'd2701e', 'f6a040', 'ffd27a', 'fff6d8'),
    'copdk': ramp('2a1206', '48200c', '683212', '86461c', 'a85e2a', 'd08648'),
    'enam':  ramp('2e1006', '4e1c08', '74300e', '9a4416', 'c06224', 'e89a5a'),
    'magN':  ramp('2e0810', '5e101c', '981c28', 'cc3030', 'ee5a44', 'ffb49a'),
    'magS':  ramp('0a1636', '122a62', '1a4496', '2a66c4', '4e92e6', 'b4dcff'),
    'hot':   ramp('5a4a08', '8a7010', 'c0a018', 'f0d030', 'fff070', 'ffffd0'),
    'pcb':   ramp('06201a', '0c3a2c', '145a40', '1e7a52', '34a06a', '8ce0a8'),
    'ic':    ramp('08080c', '101118', '1a1b24', '262833', '363946', '5a5e70'),
    'mang':  ramp('2a1a10', '4a3020', '6e4a30', '967048', 'be9a6a', 'e8d0a8'),     # 망가닌 션트
    'res':   ramp('0a1a3a', '12306a', '1e4ea0', '3a72c8', '6a9ce6', 'c0dcff'),
    'lcd':   ramp('3a4466', '5a6988', 'c0cbdc', 'c0cbdc', 'ffffff', 'ffffff'),
    'ledr':  ramp('3a0408', '6a0810', 'a01018', 'e01c24', 'ff5a50', 'ffd0c8'),
    'wallm': ramp('0a0d1e', '10152c', '161d3a', '1e2748', '28335a', '384676'),
})
M['_shiny'] = set(MATS['_shiny']) | {'disc', 'cophot', 'cover'}
BG = hx('0b0e1c')
INK = hx('05060c'); YEL = hx('fee761'); WHT = hx('ffffff'); RED = hx('e43b44'); CYA = hx('2ce8f5'); ORA = hx('f77622')
BLU = hx('4e92e6'); GRN = hx('63c74d')

# =====================================================================
# 치수(mm)  x 오른쪽, y 위, z 앞(보는 사람 쪽)
# =====================================================================
DR, DT = 50.0, 1.0            # 원판 반지름·두께(지름 100mm, 윗면 y=+0.5)
ZD = -30.0                    # 구동 소자(철심) 중심 z: 원판 뒤쪽 반지름 30 자리
LZ0, LZ1 = -38.0, -22.0       # 철심 적층 두께(z)
GAP = 1.0
CASE = dict(x=68.5, y0=-85.0, y1=70.0, z0=-56.5, z1=56.5)
BRK_A = math.radians(-45)     # 브레이크 자석 자리(앞 오른쪽): 위에서 본 각(+x에서 +z로)
REG_Y, REG_Z, REG_R = 49.0, 18.0, 5.0
DIGITS0 = [0, 4, 7, 2, 5]     # 숫자 바퀴 처음 값(04725.x kWh)
US = 0.1
_USM = Sc(US)

def eo(f, p=2.2):
    f = min(1.0, max(0.0, f)); return 1 - (1 - f) ** p
def clamp01(f): return min(1.0, max(0.0, f))
def rect_box(x0, x1, y0, y1, z0, z1, mat, **kw):
    return box(x1 - x0, y1 - y0, z1 - z0, mat, **kw).xf(T((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))

def lam_pat(Pw):
    q = ((Pw[:, 2] * 10 - LZ0) / 1.6) % 1.0      # 렌더 좌표(1=10mm) → mm
    return np.where(q < 0.2, -1, 0)
def wind_pat(Pw):
    q = (Pw[:, 1] * 10 / 0.9) % 1.0
    return np.where(q < 0.3, -1, 0)

_C = {}
def cached(key, fn):
    if key not in _C: _C[key] = fn()
    return _C[key]

# ---------------- 기계식 계량기 ----------------
def e_core(hot=False):
    mat = 'lamhot' if hot else 'lam'
    ms = [rect_box(-25, 25, 28, 36, LZ0, LZ1, mat, pattern=lam_pat, oid=20),
          rect_box(-25, -17, 6, 28, LZ0, LZ1, mat, pattern=lam_pat, oid=20),
          rect_box(17, 25, 6, 28, LZ0, LZ1, mat, pattern=lam_pat, oid=20),
          rect_box(-5, 5, DT / 2 + GAP, 28, LZ0, LZ1, mat, pattern=lam_pat, oid=21)]
    return ms

def v_coil(hot=False):
    mat = 'cophot' if hot else 'enam'
    ms = [rect_box(-12, 12, 8.5, 25.0, ZD - 12, ZD + 12, mat, pattern=wind_pat, oid=22)]
    for y in (7.5, 25.5):
        ms.append(rect_box(-13.5, 13.5, y - 1.0, y + 1.0, ZD - 13.5, ZD + 13.5, 'bak', oid=23))
    return ms

def u_core(hot=False):
    mat = 'lamhot' if hot else 'lam'
    return [rect_box(-16, -8, -21.5, -(DT / 2 + GAP), LZ0, LZ1, mat, pattern=lam_pat, oid=24),
            rect_box(8, 16, -21.5, -(DT / 2 + GAP), LZ0, LZ1, mat, pattern=lam_pat, oid=24),
            rect_box(-16, 16, -29.5, -21.5, LZ0, LZ1, mat, pattern=lam_pat, oid=24)]

def c_coil(hot=False):
    """U 철심 두 다리에 굵은 구리 띠 3번씩(전류 코일)."""
    mat = 'cophot' if hot else 'copper'
    ms = []
    for x in (-12.0, 12.0):
        for k in range(3):
            y = -18.5 + k * 4.4
            ring = lathe([(0.70, y), (1.0, y), (1.0, y + 3.0), (0.70, y + 3.0), (0.70, y)], 16, mat, close=False, oid=26)
            ms.append(ring.xf(chain(T(x, 0, ZD), Sc(7.6, 1, 12.4))))
    return ms

def disc_meshes(theta):
    """원판: 테두리 눈금 100칸 + 검은 표시(5%). theta = 위에서 본 회전각(라디안, +는 시계 반대)."""
    def pat(Pw):
        x = Pw[:, 0] * 10; z = Pw[:, 2] * 10; y = Pw[:, 1] * 10
        a = (np.arctan2(-z, x) - theta) % (2 * math.pi)
        r = np.hypot(x, z)
        tick = ((a / (2 * math.pi) * 100) % 1.0) < 0.32
        rim = r > DR - 0.3
        top = y > 0.3
        mark = (a > 2 * math.pi * 0.95) & (r > DR - 9)
        out = np.zeros(len(Pw), int)
        out = np.where(rim & tick, -2, out)
        out = np.where(top & (r > DR - 2.2) & (r < DR - 1.2) & tick, -1, out)
        out = np.where(mark & (top | rim), -9, out)
        return out
    mk = lathe([(DR - 8, DT / 2), (DR, DT / 2), (DR, DT / 2 + 0.25), (DR - 8, DT / 2 + 0.25), (DR - 8, DT / 2)], 4, 'red', close=False, oid=36,
               a0=theta + 2 * math.pi * 0.95, a1=theta + 2 * math.pi)
    return [cyl(DR, DT, 64, 'disc', pattern=pat, oid=30), mk,
            lathe([(1.6, -26.0), (1.6, 44.0)], 10, 'steel', oid=31),
            lathe([(3.2, -1.5), (3.2, 1.5)], 12, 'brass', oid=32)]          # 원판 허브

def disc_clipped(theta, zmax):
    ms = disc_meshes(theta)
    ms[0] = ms[0].copy(clip=((0, 0, 1), zmax * US), cap='cut')
    return ms

def worm_meshes(theta):
    def pat(Pw):
        return np.where(((Pw[:, 1] * 10 + np.arctan2(Pw[:, 2], Pw[:, 0]) / (2 * math.pi) * 1.2) / 1.2) % 1 < 0.4, -2, 0)
    ms = [lathe([(2.6, 30.0), (2.6, 38.0)], 12, 'brass', pattern=pat, oid=33)]
    # 웜 휠(축 z) + 앞으로 가는 축 + 작은 톱니
    wh = cyl(6.0, 2.0, 18, 'brass', oid=34, pattern=lambda Pw: np.where((np.arctan2(Pw[:, 1] * 10 - 34, Pw[:, 0] * 10 - 8.6) * 9 + theta * 0.02) % (2 * math.pi) < 2.0, -1, 0))
    ms.append(wh.xf(chain(T(8.6, 34.0, 0.0), Rx(math.pi / 2))))
    ms.append(lathe([(0.9, -2.0), (0.9, REG_Z - 1.0)], 6, 'steel', oid=35).xf(chain(T(8.6, 34.0, 0), Rx(math.pi / 2))).xf(T(0, 0, 0)))
    return ms

def register(d_off=0.0):
    """숫자 바퀴 5개 + 빨간 소수 바퀴(축 x). 글자는 2D로."""
    ms = [rect_box(-30, 30, REG_Y - 7, REG_Y + 7, REG_Z - 7, REG_Z - 5, 'bak', oid=40)]
    for k in range(6):
        x = -22.5 + k * 9.0
        mat = 'white' if k < 5 else 'red'
        ms.append(cyl(REG_R, 7.6, 14, mat, oid=41 + k).xf(chain(T(x, REG_Y, REG_Z), Rz(math.pi / 2))))
    for x in (-27.0, 27.0):
        ms.append(rect_box(x - 1.5, x + 1.5, REG_Y - 7, REG_Y + 7, REG_Z - 6, REG_Z + 4, 'bak', oid=47))
    ms.append(lathe([(0.8, -27.0), (0.8, 27.0)], 6, 'steel', oid=48).xf(chain(T(0, REG_Y, REG_Z), Rz(math.pi / 2))))
    return ms

def brake_magnet(out=0.0, hot=False):
    """C자 영구자석: 원판 가장자리를 위아래로 물고 있음. out = 바깥으로 뺀 거리(mm)."""
    r0 = 38.0 + out
    up = rect_box(r0, r0 + 15, DT / 2 + 0.8, DT / 2 + 8.8, -7, 7, 'magN', oid=50)
    dn = rect_box(r0, r0 + 15, -DT / 2 - 8.8, -DT / 2 - 0.8, -7, 7, 'magS', oid=51)
    br = rect_box(r0 + 15, r0 + 22, -DT / 2 - 8.8, DT / 2 + 8.8, -7, 7, 'steel', oid=52)
    sc = cyl(2.0, 4, 8, 'brass', oid=53).xf(T(r0 + 18.5, 11.0, 0))
    R = Ry(BRK_A)      # +x 방향을 BRK_A 쪽(앞 오른쪽)으로
    return [m.xf(R) for m in (up, dn, br, sc)]

def frame_meshes():
    ms = [rect_box(-44, 44, -34, 46, -47, -41, 'dark', oid=60),
          rect_box(-6, 6, 44, 48, -41, 3, 'dark', oid=61),                 # 위 베어링 팔
          rect_box(-6, 6, -30, -26, -41, 3, 'dark', oid=62),               # 아래 베어링 팔
          rect_box(-10, 10, 8, 30, -41, LZ0, 'dark', oid=63),              # 철심 받침
          rect_box(-10, 10, -30, -12, -41, LZ0, 'dark', oid=63)]
    # 브레이크 자석 받침 기둥(앞 오른쪽 아래로)
    bx, bz = 57 * math.cos(BRK_A), -57 * math.sin(BRK_A)
    ms.append(rect_box(bx - 3, bx + 3, -62, -9.5, bz - 3, bz + 3, 'dark', oid=64))
    return ms

def base_meshes():
    c = CASE
    ms = [rect_box(-c['x'], c['x'], c['y0'], c['y1'], c['z0'], c['z0'] + 6, 'trim', oid=70)]
    ms.append(rect_box(-52, 52, -82, -62, -50.5, 14, 'bak', oid=71))     # 단자대
    for i, x in enumerate((-36, -12, 12, 36)):
        ms.append(cyl(3.2, 3.0, 10, 'brass', oid=72).xf(chain(T(x, -72, 15.0), Rx(math.pi / 2))))
        ms.append(rect_box(x - 0.6, x + 0.6, -74.5, -69.5, 16.4, 16.9, 'dark', oid=73))
    return ms

def cover_meshes():
    c = CASE; z1 = c['z1']; ms = []
    ms.append(rect_box(-c['x'], -c['x'] + 3, c['y0'], c['y1'], c['z0'] + 6, z1, 'cover', oid=80))
    ms.append(rect_box(c['x'] - 3, c['x'], c['y0'], c['y1'], c['z0'] + 6, z1, 'cover', oid=80))
    ms.append(rect_box(-c['x'], c['x'], c['y1'] - 3, c['y1'], c['z0'] + 6, z1, 'cover', oid=80))
    ms.append(rect_box(-c['x'], c['x'], c['y0'], c['y0'] + 3, c['z0'] + 6, z1, 'cover', oid=80))
    # 앞판: 창(x -55..55, y -40..62) 둘레
    ms.append(rect_box(-c['x'], c['x'], 62, c['y1'], z1 - 3, z1, 'cover', oid=81))
    ms.append(rect_box(-c['x'], c['x'], c['y0'], -40, z1 - 3, z1, 'cover', oid=81))
    ms.append(rect_box(-c['x'], -55, -40, 62, z1 - 3, z1, 'cover', oid=81))
    ms.append(rect_box(55, c['x'], -40, 62, z1 - 3, z1, 'cover', oid=81))
    # 단자 덮개 봉인 나사 2개
    for x in (-40, 40):
        ms.append(cyl(3.0, 1.6, 10, 'steel', oid=82).xf(chain(T(x, -70, z1 + 0.6), Rx(math.pi / 2))))
    return ms

def nameplate():
    """명판(크림): 창 안쪽 z=24, 가운데 숫자창(x -27..27, y 43..55) 뚫림. 원판은 명판 아래로 보임."""
    z0, z1 = 24.0, 25.0
    ms = [rect_box(-50, 50, 55, 62, z0, z1, 'plate', oid=85), rect_box(-50, 50, 26, 43, z0, z1, 'plate', oid=85),
          rect_box(-50, -27, 43, 55, z0, z1, 'plate', oid=85), rect_box(27, 50, 43, 55, z0, z1, 'plate', oid=85)]
    return ms

def backdrop():
    """집 바깥벽(벽돌) + 계량기 위아래 전선관 + 옆 창문 불빛."""
    def brick(Pw):
        x = Pw[:, 0] * 10; y = Pw[:, 1] * 10
        row = np.floor(y / 19.0); xo = x + (row % 2) * 29.0
        mort = ((y % 19.0) < 2.2) | ((xo % 58.0) < 2.4)
        shade = (np.sin(np.floor(xo / 58.0) * 12.9898 + row * 78.233) > 0.6)
        return np.where(mort, -1, np.where(shade, 1, 0)) - 1
    ms = [box(900, 900, 4, 'brick', pattern=brick, outline=False, oid=901).xf(T(0, 0, -62))]
    for (y0, y1) in ((CASE['y1'], 400.0), (-400.0, CASE['y0'])):
        ms.append(lathe([(11.0, y0), (11.0, y1)], 12, 'alu', oid=905).xf(T(0, 0, -47)))
        for yy in np.arange(y0 + 40, y1, 120):
            ms.append(rect_box(-15, 15, yy, yy + 6, -60, -40, 'steel', oid=906))
    ms.append(box(80, 110, 2, 'win', emit=True, pattern=lambda Pw: city(Pw * 10 / 25.0), outline=False, oid=907).xf(T(-175, 40, -59)))
    for dx in (-42, 42):
        ms.append(box(6, 120, 6, 'trim', oid=908).xf(T(-175 + dx, 40, -57)))
    ms.append(box(92, 6, 10, 'trim', oid=908).xf(T(-175, -18, -55)))
    return ms

def meter(theta, cover=True, plate=True, hot=(), brake_out=0.0, clipz=None, reg=True, frame=True):
    ms = list(cached('back', backdrop)) + list(cached('base', base_meshes))
    if frame: ms += cached('frame', frame_meshes) if clipz is None else [m for m in cached('frame', frame_meshes) if m.oid in (60, 63)]
    ms += e_core('e' in hot) + v_coil('v' in hot) + u_core('u' in hot) + c_coil('c' in hot)
    if clipz is None:
        ms += disc_meshes(theta) + worm_meshes(theta)
    else:
        ms += disc_clipped(theta, clipz)[:1]
    if reg: ms += cached('reg', register)
    if brake_out < 200: ms += brake_magnet(brake_out, 'b' in hot)
    if plate: ms += cached('plate', nameplate)
    if cover: ms += cached('cover', cover_meshes)
    return ms

# ---------------- 전자식 계량기 ----------------
EC = dict(x=64.0, y0=-90.0, y1=80.0, z0=-35.0, z1=35.0)
ZB = -29.4                    # 기판 윗면
def smart_meshes(led=False, hl=None):
    """전자식 계량기 속(덮개 벗김, 정면): 기판 위 LCD·계량 칩·마이컴, 아래 버스바+망가닌 션트, 오른쪽 분압 저항 4개."""
    c = EC; ms = list(cached('back', backdrop))
    ms.append(rect_box(-c['x'], c['x'], c['y0'], c['y1'], c['z0'], c['z0'] + 4, 'trim', oid=100))
    for (x0, x1) in ((-c['x'], -c['x'] + 3), (c['x'] - 3, c['x'])):
        ms.append(rect_box(x0, x1, c['y0'], c['y1'], c['z0'] + 4, -20, 'bak', oid=101))
    ms.append(rect_box(-c['x'], c['x'], c['y1'] - 3, c['y1'], c['z0'] + 4, -20, 'bak', oid=101))
    ms.append(rect_box(-56, 56, -58, 72, c['z0'] + 4, ZB, 'pcb', oid=102))
    # 단자대(L 들어옴·L 나감·N 들어옴·N 나감)
    ms.append(rect_box(-60, 60, -88, -60, c['z0'] + 4, -16, 'bak', oid=103))
    for x in (-42, -14, 14, 42):
        ms.append(cyl(3.6, 3, 10, 'brass', oid=104).xf(chain(T(x, -74, -14.5), Rx(math.pi / 2))))
    hs = hl == 'shunt'; cu = 'cophot' if hs else 'copper'
    ms.append(rect_box(-46, -38, -66, -40, ZB, ZB + 3, cu, oid=105))
    ms.append(rect_box(-46, -22, -46, -40, ZB, ZB + 3, cu, oid=105))
    ms.append(rect_box(-22, -6, -46, -40, ZB, ZB + 3, 'hot' if hs else 'mang', oid=106))        # 망가닌 션트
    ms.append(rect_box(-6, 18, -46, -40, ZB, ZB + 3, cu, oid=105))
    ms.append(rect_box(10, 18, -66, -40, ZB, ZB + 3, cu, oid=105))
    # 분압 저항 4개(L → N), 가로로 누움
    hd = hl == 'div'
    for k in range(4):
        ms.append(lathe([(1.5, 0), (1.8, 0.6), (1.8, 5.4), (1.5, 6)], 8, 'hot' if hd else 'res', oid=110 + k)
                  .xf(chain(T(26 + k * 7.5, -20, ZB + 1.8), Rz(-math.pi / 2))))
    # 계량 칩(가운데) + 마이컴 + 메모리
    hc = hl == 'chip'
    ms.append(rect_box(-11, 9, -12, 8, ZB, ZB + 2.5, 'hot' if hc else 'ic', oid=115))
    for k in range(7):     # 칩 다리
        for (x0, x1, y0, y1) in ((-13, -11, -10.5 + k * 2.6, -9.5 + k * 2.6), (9, 11, -10.5 + k * 2.6, -9.5 + k * 2.6)):
            ms.append(rect_box(x0, x1, y0, y1, ZB, ZB + 0.8, 'steel', oid=114))
    ms.append(rect_box(18, 40, 0, 20, ZB, ZB + 2.2, 'ic', oid=116))
    ms.append(rect_box(-38, -24, -4, 6, ZB, ZB + 1.8, 'ic', oid=117))
    # LCD + LED
    hl_ = hl == 'lcd'
    ms.append(rect_box(-42, 32, 34, 62, ZB, ZB + 5, 'bak', oid=118))
    ms.append(rect_box(-39, 29, 37, 59, ZB + 5, ZB + 5.6, 'hot' if hl_ else 'lcd', oid=119))
    ms.append(cyl(2.6, 3.2, 10, 'ledr', emit=led, oid=121).xf(chain(T(44, 50, ZB + 1.6), Rx(math.pi / 2))))
    return ms

# =====================================================================
# 카메라
# =====================================================================
def oshot(target, yaw, elev, half, dist=900.0):
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    fov = 2 * math.degrees(math.atan(half / dist))
    return (tuple(np.asarray(target, float) + d * dist), tuple(target), fov)

def frame_shot(p, ppu, yaw=0, elev=0, sy=270):
    """3D 점 p가 화면 원본 y=sy에 오게(1mm = ppu칸)."""
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    up = np.array([-math.sin(y) * math.sin(e), math.cos(e), -math.cos(y) * math.sin(e)])
    tg = np.asarray(p, float) + up * (sy - 240) / ppu
    return oshot(tg, yaw, elev, 240.0 / ppu)

def drift(sh, t, ax=0.0, ay=0.0):
    """한 마디 주기로 아주 살짝(반복 이음새 없음)."""
    e, tg, fv = sh; ph = 2 * math.pi * (t % (4 * BEAT)) / (4 * BEAT)
    o = np.array([ax * math.sin(ph), ay * math.sin(2 * ph), 0.0])
    return (tuple(np.asarray(e) + o), tuple(np.asarray(tg) + o), fv)
def cam_lerp(a, b, k):
    return (tuple(lerp(a[0], b[0], k)), tuple(lerp(a[1], b[1], k)), float(lerp(a[2], b[2], k)))
def camof(sh): return Cam(np.asarray(sh[0], float) * US, np.asarray(sh[1], float) * US, fov=sh[2])
MOVE_B = 2   # 장면 안 카메라 이동 = 2박(박에서 시작, 2박 뒤 박에서 멈춤, smoothstep)
def _dir(sh):
    d = np.asarray(sh[0], float) - np.asarray(sh[1], float); return d / np.linalg.norm(d), float(np.linalg.norm(d))
def _dmix(a, b, k):
    H, W = a.shape[:2]
    bay = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 + 1 / 32
    thr = np.tile(bay, (H // 4 + 1, W // 4 + 1))[:H, :W]
    out = a.copy(); m = thr < k; out[m] = b[m]; return out
def two_view(shA, shB, k, paint):
    """A샷 → B샷을 천천히: 위치·확대는 smoothstep으로 미끄러지고, 각도는 45° 칸으로만 되므로
    두 각도 그림을 도트 디더로 서서히 섞는다(한 번에 휙 돌지 않게). paint(cam) -> img. 반환 (img, 주 카메라)."""
    e = ease(k)
    (dA, LA), (dB, LB) = _dir(shA), _dir(shB)
    tg = lerp(shA[1], shB[1], e); fv = float(lerp(shA[2], shB[2], e)); L = LA + (LB - LA) * e
    def mk(d): return camof((tuple(tg + d * L), tuple(tg), fv))
    if np.allclose(dA, dB) or e <= 0 or e >= 1:
        cam = mk(dB if e >= 0.5 else dA); return paint(cam), cam
    ca, cb = mk(dA), mk(dB)
    return _dmix(paint(ca), paint(cb), e), (cb if e >= 0.5 else ca)
def rend(ms, cam, light=None): return render([m.xf(_USM) for m in ms if m is not None], cam, M, bg=BG, light=LIGHT if light is None else light)
def P2(cam, p):
    s, _ = cam.proj(np.asarray(p, float) * US); return float(s[0]), float(s[1])

SHOT = {
    'front': frame_shot((0, 8, 0), 2.5, 0, 14.4775, sy=268),
    'parts': frame_shot((0, 8, -4), 2.2, -45, 14.4775, sy=272),
    'eddy':  frame_shot((22, 2, ZD), 2.5, 0, 14.4775, sy=262),
    'brake': frame_shot((6, 0, 6), 2.5, 0, 30, sy=282),
    'count': frame_shot((0, 22, 20), 2.5, 0, 14.4775, sy=262),
    'smart': frame_shot((0, -2, ZB), 1.5, 0, 14.4775, sy=262),
    'led':   frame_shot((6, 46, ZB), 2.5, 0, 14.4775, sy=240),
}

# =====================================================================
# 2D 도구(270 해상도, Galmuri 도트 글꼴)
# =====================================================================
_FT = {}; _GM = {}
FONTD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts')
def _glyphs(s, size, bold=True):
    key = (s, size, bold)
    if key in _GM: return _GM[key]
    fk = (size, bold)
    f = _FT.get(fk)
    if f is None:
        fn = ('Galmuri11-Bold.ttf' if bold else 'Galmuri11.ttf') if size % 11 == 0 else 'Galmuri9.ttf'
        f = _FT[fk] = ImageFont.truetype(os.path.join(FONTD, fn), size)
    im = Image.new('L', (len(s) * size + 8, size + 8), 0); d = ImageDraw.Draw(im); d.fontmode = '1'
    if size == 11 and bold:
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

def tsize(s, size=11, bold=True):
    ys, xs = _glyphs(s, size, bold)
    return (xs.max() + 1, ys.max() + 1) if len(xs) else (0, 0)

def ptext(img, s, x, y, col, size=11, box=True, center=False, border=None, bg=None, outline=True, bold=True):
    ys, xs = _glyphs(s, size, bold)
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
        img[y - 2:y + h + 2, x - 3:x + w + 3] = hx('0e1222') if bg is None else bg
    elif outline:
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
    if 2 <= px < img.shape[1] - 2 and 2 <= py < img.shape[0] - 2:
        img[int(py) - 2:int(py) + 3, int(px) - 2:int(px) + 3] = INK
        img[int(py) - 1:int(py) + 2, int(px) - 1:int(px) + 2] = col
    ptext(img, s, tx, ty - 7, col, size, box=True, center=True)

def burst(img, x, y, k, col=None, n=8, r0=3, r1=11):
    """박 강세 별: k 0→1 동안 퍼짐."""
    col = YEL if col is None else col
    r = r0 + (r1 - r0) * k
    for j, a in enumerate(np.linspace(0, 2 * math.pi, n, endpoint=False)):
        rr = r if j % 2 == 0 else r * 0.62
        for (o, cc) in ((1, INK), (0, col)):
            line2(img, x + 0.4 * rr * math.cos(a) + o, y + 0.4 * rr * math.sin(a) + o, x + rr * math.cos(a) + o, y + rr * math.sin(a) + o, cc)
    if k < 0.5 and 1 <= x < img.shape[1] - 2 and 1 <= y < img.shape[0] - 2:
        img[int(y) - 1:int(y) + 2, int(x) - 1:int(x) + 2] = WHT

def thick_arrow(img, x0, y0, x1, y1, col, head=5):
    for o in ((1, 1), (1, 0), (0, 1)):
        arrow2(img, x0 + o[0], y0 + o[1], x1 + o[0], y1 + o[1], INK, head, 1)
    arrow2(img, x0, y0, x1, y1, col, head, 1)
    if abs(y1 - y0) >= abs(x1 - x0): arrow2(img, x0 - 1, y0, x1 - 1, y1, col, head, 1)
    else: arrow2(img, x0, y0 - 1, x1, y1 - 1, col, head, 1)

def panel(img, x0, y0, w, h, border=None):
    img[y0 - 2:y0 + h + 2, x0 - 2:x0 + w + 2] = INK
    img[y0 - 1:y0 + h + 1, x0 - 1:x0 + w + 1] = hx('3a4466') if border is None else border
    img[y0:y0 + h, x0:x0 + w] = hx('0e1222')

def bk(cx, L=0.16):
    return cx.beat_since / L if cx.beat_since < L else None

def uw(cx):
    """박 몰아치기가 적용된 구간 안 시간."""
    return (cx.cyc + cx.ph) * cx.ep.cyc_len(cx.seg)

def disc_theta(mt):
    # 원판 뒤쪽(구동 소자 자리)이 +x로 밀림 → 위에서 보면 시계 방향(theta 감소)
    return -2 * math.pi * mt

def bg_dots(fr, t):
    H, W = fr.col.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]; o = int(14 * (t % (4 * BEAT)) / (4 * BEAT))
    m = (fr.oid == 901) & (((xx + o) % 14) == 0) & (((yy + o // 2) % 14) == 0)
    fr.col[m] = hx('2a3660')

def glass(img, cam, t):
    """덮개 창 유리: 빗살 반사 2줄(한 마디 주기로 천천히 미끄러짐)."""
    c = [P2(cam, (x, y, CASE['z1'] - 1.5)) for (x, y) in ((-55, -40), (55, -40), (55, 62), (-55, 62))]
    x0, x1 = int(c[0][0]), int(c[1][0]); y0, y1 = int(c[2][1]), int(c[0][1])
    sh = (t % (4 * BEAT)) / (4 * BEAT) * 0
    H, W = img.shape[:2]
    for k, (off, wd) in enumerate(((0.04, 5), (0.13, 2))):
        for y in range(max(0, y0), min(H, y0 + (y1 - y0) * 2 // 5)):
            xs = x0 + int((x1 - x0) * off) + (y1 - y) // 2
            a, b = max(x0, xs), min(x1, xs + wd)
            if a < b: img[y, a:b] = img[y, a:b] * 0.55 + 255 * 0.45 * 0.6

def reg_digits(img, cam, value, roll=0.0, hl=False):
    """숫자 바퀴 글자: value(실수, kWh)를 5자리 + 소수 1자리로. 마지막 자리는 roll(0~1)만큼 굴러감."""
    v10 = int(math.floor(value * 10 + 1e-6))
    ds = [int(c_) for c_ in f'{v10:06d}'[-6:]]
    for k in range(6):
        x = -22.5 + k * 9.0
        px, py = P2(cam, (x, REG_Y, REG_Z + REG_R))
        col = INK if k < 5 else WHT
        r = roll if k == 5 else 0.0
        dy = int(round(-r * 9))
        for j, dd in enumerate((ds[k], (ds[k] + 1) % 10)):
            if j == 1 and r <= 0: continue
            yy = py - 4 + dy + j * 9
            if yy < py - 9 or yy > py + 5: continue
            ptext(img, str(dd), px, yy, col if not (hl and k == 5) else YEL, 11, box=False, center=True)

# =====================================================================
# 1. 실제 속도(겉모습)
# =====================================================================
def plate_text(img, cam):
    a = P2(cam, (-24, 35, 25)); c = P2(cam, (22, 35, 25)); k = P2(cam, (39, 49, 25))
    ptext(img, 'kWh', k[0], k[1] - 5, hx('181425'), 11, box=False, center=True, outline=False)
    ptext(img, '600 rev/kWh', c[0], c[1] - 5, hx('a22633'), 11, box=False, center=True, outline=False)
    ptext(img, '단상 2선식', a[0], a[1] - 5, hx('3a4466'), 11, box=False, center=True, outline=False)

def front_scene(cx, sh):
    th = disc_theta(cx.mt)
    cam = camof(sh)
    fr = rend(meter(th), cam)
    img = fr.col
    bg_dots(fr, cx.t)
    glass(img, cam, cx.t)
    plate_text(img, cam)
    reg_digits(img, cam, 4725.3)
    return img, cam, th

def spin_arrow(img, cam, ph, col=None, r=34.0, span=1.9):
    """원판 위 회전 방향 화살표(위에서 보면 시계 방향, 앞 가장자리는 오른쪽 → 왼쪽)."""
    col = YEL if col is None else col
    a0 = math.radians(330); a1 = a0 - span
    A = np.linspace(a0, a1, 26)
    S = [P2(cam, (r * math.cos(a), 0.7, -r * math.sin(a))) for a in A]
    off = int(ph * 8) % 2
    for (o, cc) in ((1, INK), (0, col)):
        for i in range(len(S) - 1):
            if (i // 3 + off) % 2 and i < len(S) - 4: continue
            for w in range(2):
                line2(img, S[i][0] + o, S[i][1] + o + w, S[i + 1][0] + o, S[i + 1][1] + o + w, cc)
    x1, y1 = S[-1]; x0, y0 = S[-3]; ang = math.atan2(y1 - y0, x1 - x0)
    for (o, cc) in ((1, INK), (0, col)):
        for sg in (-1, 1):
            for w in range(2):
                line2(img, x1 + o, y1 + o + w, x1 - 7 * math.cos(ang + sg * 0.6) + o, y1 - 7 * math.sin(ang + sg * 0.6) + o + w, cc)

def mark_xy(cam, th, r=DR - 4):
    a = th + 2 * math.pi * 0.975
    return P2(cam, (r * math.cos(a), 0.6, -r * math.sin(a)))

def draw_real(cx):
    sh = drift(SHOT['front'], cx.t, 0.0, 0.0)
    img, cam, th = front_scene(cx, sh)
    spin_arrow(img, cam, cx.ph)
    # 검은 표시가 앞(창 가운데)을 지날 때 = 마디 첫 박. 박마다 원판 1/4바퀴 위치에 별
    k = bk(cx)
    if k is not None:
        q = round(cx.ph * 4) % 4
        if q == 0:
            mx, my = mark_xy(cam, th); burst(img, mx, my, k, YEL, r1=13)
        else:
            a = th + 2 * math.pi * 0.975 - 0  # 표시 자리 그대로
            mx, my = mark_xy(cam, th); burst(img, mx, my, k, WHT, r1=8)
    # 바퀴 수 계(한 바퀴 = 1/600 kWh)
    n = cx.ph * 4
    x0, y0 = 22, 374
    panel(img, x0, y0, 226, 24)
    ptext(img, '한 바퀴', x0 + 8, y0 + 7, hx('8b9bb4'), 11, box=False)
    w = 120
    img[y0 + 9:y0 + 15, x0 + 62:x0 + 62 + w] = hx('262b44')
    img[y0 + 9:y0 + 15, x0 + 62:x0 + 62 + int(w * cx.ph)] = YEL
    for q in range(1, 4): img[y0 + 7:y0 + 17, x0 + 62 + w * q // 4] = hx('5a6988')
    ptext(img, '1/600 kWh', x0 + 190, y0 + 6, WHT, 11, box=False)
    # 원판 이름
    pd = P2(cam, (-36, 0.5, 26))
    callout(img, '알루미늄 원판', 70, 196, pd[0], pd[1], hx('c0cbdc')) if False else None
    cx.tag_xy = None
    return img

# =====================================================================
# 2. 부품(덮개 벗김)
# =====================================================================
PART_HOT = ['v', 'c', 'b', 'r']
def draw_parts(cx):
    u = cx.u; b = cx.beat; nb = u / b
    th = disc_theta(cx.mt)
    q = min(3, int(nb + 1e-6))
    hot = {0: ('v', 'e'), 1: ('c', 'u'), 2: ('b',), 3: ()}[q]
    def paint(cm):
        fr = rend(meter(th, cover=nb < 0.35, plate=nb < 0.35, hot=hot), cm)
        bg_dots(fr, cx.t); reg_digits(fr.col, cm, 4725.3, hl=q == 3); return fr.col
    # 정면 → 비스듬히(-45°): 2박 동안 천천히 돌아 들어감
    img, cam = two_view(SHOT['front'], SHOT['parts'], nb / MOVE_B, paint)
    pts = {'v': (0, 20, ZD + 12), 'c': (-12, -15, ZD + 12.4), 'b': (45 * math.cos(BRK_A), 6, -45 * math.sin(BRK_A)), 'r': (20, REG_Y + 6, REG_Z)}
    lab = {'v': ('전압 코일', (214, 236)), 'c': ('전류 코일', (52, 356)), 'b': ('브레이크 자석', (214, 356)), 'r': ('숫자 바퀴', (62, 172))}
    for j, key in enumerate(PART_HOT):
        if j > q: break
        px, py = P2(cam, pts[key])
        s, (tx, ty) = lab[key]
        callout(img, s, min(tx, 228), ty, px, py, YEL if j == q else hx('8b9bb4'))
    kk = bk(cx)
    if kk is not None:
        px, py = P2(cam, pts[PART_HOT[q]]); burst(img, px, py, kk, YEL, r1=14)
    cx.tag_xy = (135, 390)
    return img

# =====================================================================
# 3. 맴돌이 전류(정면 단면, 교류 약 1/185 속도)
# =====================================================================
def ac_phase(cx): return (cx.u / (4 * cx.beat)) % 1.0
def fluxes(ph):
    """전류 자속 Φi = cos(2πph) (전류와 같은 위상), 전압 자속 Φv = sin(2πph) (전압보다 90° 늦음 = 전류보다 90° 늦음)."""
    return math.cos(2 * math.pi * ph), math.sin(2 * math.pi * ph)

def flux_arrow(img, cam, x, sign, mag, col, top=True, y0=None):
    if abs(mag) < 0.12: return
    L = 6 + 12 * abs(mag)
    if top:   # 전압 철심 가운데 다리: 위에서 원판으로(+) / 원판에서 위로(-)
        ya, yb = 6.0, 2.0
    else:
        ya, yb = -6.0, -2.0
    pa = P2(cam, (x, ya, LZ1 + 0.5)); pb = P2(cam, (x, yb, LZ1 + 0.5))
    cxp = pa[0]; ym = (pa[1] + pb[1]) / 2
    d = 1 if sign * (1 if top else -1) > 0 else -1     # 화면 아래(+) 방향
    thick_arrow(img, cxp, ym - d * L / 2, cxp, ym + d * L / 2, col, head=4 + int(2 * abs(mag)))

def disc_inset(img, cx0, cy0, R, ph, th, k_beat, show_force):
    """원판을 위에서 본 2D 확대: 극 3곳 아래 맴돌이 전류 고리 + 미는 힘 화살표 + 원판 회전."""
    H, W = img.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]; dx = xx - cx0; dy = yy - cy0; d = np.hypot(dx, dy)
    disk = d <= R
    img[disk] = hx('0e1222')
    # 원판 조각(위에서 본 뒤쪽 가장자리): 화면 위 = 원판 뒤(z-), 아래쪽에 축
    sc = R / 24.0          # 칸/mm
    ox, oy = cx0, cy0 + 30.0 * sc      # 원판 중심(창 밖 아래)
    rr = np.hypot(xx - ox, yy - oy)
    alu = disk & (rr <= DR * sc)
    img[alu] = hx('8b9bb4')
    img[alu & (rr > (DR - 1.2) * sc)] = hx('c0cbdc')
    ang = (np.arctan2(-(yy - oy), xx - ox) - th) % (2 * math.pi)
    tick = alu & (rr > (DR - 3) * sc) & (((ang / (2 * math.pi) * 100) % 1.0) < 0.3)
    img[tick] = hx('5a6988')
    Fi, Fv = fluxes(ph)
    poles = [(-12.0, Fi, ORA), (0.0, Fv, CYA), (12.0, -Fi, ORA)]
    for (x, f, col) in poles:
        px, py = cx0 + x * sc, cy0
        # 극 자리(네모)
        img[int(py - 4 * sc):int(py + 4 * sc), int(px - 2.5 * sc):int(px + 2.5 * sc)] = hx('3a4466') if abs(f) < 0.3 else (hx('be4a2f') if col is ORA else hx('124e89'))
        if abs(f) > 0.25:   # 맴돌이 고리: 자속 부호로 도는 방향
            r = (3.5 + 2.5 * abs(f)) * sc
            sg = 1 if f > 0 else -1
            n = 12; rot = sg * cx_t_spin(ph)
            for j in range(0, n, 2):
                a0 = 2 * math.pi * j / n + rot; a1 = a0 + 2 * math.pi / n * 1.2
                for (o, cc) in ((1, INK), (0, YEL)):
                    line2(img, px + r * math.cos(a0) + o, py + r * math.sin(a0) + o, px + r * math.cos(a1) + o, py + r * math.sin(a1) + o, cc)
            # 도는 방향 화살촉 1개
            ah = rot + math.pi / 2
            hx_, hy_ = px + r * math.cos(ah), py + r * math.sin(ah)
            tang = ah + sg * math.pi / 2
            for s_ in (-1, 1):
                line2(img, hx_, hy_, hx_ - 4 * math.cos(tang + s_ * 0.6), hy_ - 4 * math.sin(tang + s_ * 0.6), YEL)
    if show_force:
        thick_arrow(img, cx0 - 16 * sc, cy0 + 7 * sc, cx0 + 16 * sc, cy0 + 7 * sc, GRN, head=6)
    circle2(img, cx0, cy0, R + 2, INK, 2); circle2(img, cx0, cy0, R, YEL, 2)
    if show_force: ptext(img, '힘 ∝ V·I·cosθ', cx0, cy0 + R + 6, GRN, 11, box=True, center=True, border=hx('3e8948'), bold=False)
    else: ptext(img, '위에서 본 원판', cx0, cy0 + R + 6, YEL, 11, box=True, center=True, border=hx('3a4466'))

def cx_t_spin(ph): return 2 * math.pi * ph * 2

def wave_panel(img, ph, x0, y0, w, h, kmode='flux'):
    panel(img, x0, y0, w, h)
    ym = y0 + h // 2 + 5; amp = (h - 16) // 2
    img[ym, x0 + 2:x0 + w - 2] = hx('262b44')
    xs = np.arange(x0 + 3, x0 + w - 3)
    xc = x0 + w - 14
    span = 1.25
    pts_i, pts_v, pts_p = [], [], []
    for xi in xs:
        tv = (xi - xc) / (w - 20) * span
        if tv > 0: break
        p = ph + tv
        Fi, Fv = fluxes(p)
        pts_i.append((xi, ym - Fi * amp)); pts_v.append((xi, ym - Fv * amp))
        g = p * 4
        if abs(g - round(g)) < 0.5 * 4 * span / (w - 20):
            img[y0 + 12:y0 + h - 2:2, xi] = hx('3a4466')
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    d.line(pts_v, fill=tuple(int(v) for v in CYA), width=2)
    d.line(pts_i, fill=tuple(int(v) for v in ORA), width=2)
    img[:] = np.asarray(im, float)
    img[y0 + 11:y0 + h - 1, xc] = WHT
    Fi, Fv = fluxes(ph)
    for (val, col) in ((Fi, ORA), (Fv, CYA)):
        yy = int(round(ym - val * amp)); img[yy - 2:yy + 3, xc - 2:xc + 3] = INK; img[yy - 1:yy + 2, xc - 1:xc + 2] = col
    ptext(img, '전류 자속', x0 + 6, y0 + 3, ORA, 11, box=False)
    ptext(img, '전압 자속', x0 + 70, y0 + 3, CYA, 11, box=False)

def draw_eddy(cx):
    u = cx.u; b = cx.beat; nb = u / b
    ph = ac_phase(cx)
    Fi, Fv = fluxes(ph)
    th = disc_theta(cx.mt)
    hot = []
    if abs(Fv) > 0.7: hot += ['v', 'e']
    if abs(Fi) > 0.7: hot += ['c', 'u']
    def paint(cm):
        fr = rend(meter(th, cover=False, plate=False, hot=hot, clipz=-17.0, brake_out=999, reg=nb < 0.9), cm)
        bg_dots(fr, cx.t); return fr.col
    # 비스듬히 → 정면 단면: 2박 동안 천천히
    img, cam = two_view(SHOT['parts'], SHOT['eddy'], nb / MOVE_B, paint)
    if nb >= 0.9:
        flux_arrow(img, cam, 0.0, Fv, Fv, CYA, top=True)
        for x, s in ((-12.0, 1), (12.0, -1)):
            flux_arrow(img, cam, x, s * Fi, Fi, ORA, top=False)
        # 이름
        pv = P2(cam, (12, 19, ZD + 12)); pc = P2(cam, (19, -12, ZD + 12))
        callout(img, '전압 코일', 212, 194, pv[0], pv[1], CYA)
        pd = P2(cam, (40, 0, -17))
        callout(img, '알루미늄 원판', 206, 228, pd[0], pd[1], hx('c0cbdc'))
        callout(img, '전류 코일', 212, 262, pc[0], pc[1], ORA)
    kk = bk(cx)
    if kk is not None and nb >= 0.9:
        q = round(ph * 4) % 4
        if q in (0, 2):
            for x in (-12.0, 12.0):
                px, py = P2(cam, (x, -1.5, LZ1)); burst(img, px, py, kk, ORA, r1=11)
        else:
            px, py = P2(cam, (0, 1.5, LZ1)); burst(img, px, py, kk, CYA, r1=12)
    if nb >= 4:
        disc_inset(img, 216, 316, 38, ph, th, kk, show_force=nb >= 8)
    wave_panel(img, ph, 14, 346, 150 if nb >= 4 else 242, 36)
    cx.tag_xy = (135, 390)
    return img

# =====================================================================
# 4. 반전: 브레이크 자석을 빼면
# =====================================================================
W0 = 2 * math.pi / REAL_PERIOD       # P_KW 정상 속도(rad/s)
ACC = W0 * 1.1                       # 제동 없을 때 각가속(그림용, 과장)
TAU = 0.35
def brake_state(uu, beat):
    """(회전각, 속도 배수, 자석 뺀 거리). 0~4박: 자석 빠짐 → 일정한 힘에 계속 빨라짐. 4박: 자석 들어옴 → 속도가 정상으로."""
    t4 = 4 * beat
    out = 26.0 * eo(uu / (0.4 * beat)) if uu < t4 else 26.0 * (1 - eo((uu - t4) / (0.35 * beat)))
    if uu < t4:
        ang = W0 * uu + 0.5 * ACC * uu * uu; w = W0 + ACC * uu
    else:
        w4 = W0 + ACC * t4; a4 = W0 * t4 + 0.5 * ACC * t4 * t4; s = uu - t4
        ang = a4 + W0 * s + (w4 - W0) * TAU * (1 - math.exp(-s / TAU)); w = W0 + (w4 - W0) * math.exp(-s / TAU)
    return ang, w / W0, out

def gauge(img, x0, y0, ratio, k):
    panel(img, x0, y0, 64, 50)
    cxp, cyp, R = x0 + 32, y0 + 40, 26
    for a in np.linspace(math.pi, 0, 9):
        line2(img, cxp + (R - 4) * math.cos(a), cyp - (R - 4) * math.sin(a), cxp + R * math.cos(a), cyp - R * math.sin(a), hx('5a6988'))
    v = min(1.0, (ratio - 1) / 5.0)
    a = math.pi - (0.15 + 0.85 * v) * math.pi * 0.9
    col = RED if ratio > 1.3 else GRN
    for o in ((1, 0), (0, 1)):
        line2(img, cxp + o[0], cyp + o[1], cxp + (R - 3) * math.cos(a) + o[0], cyp - (R - 3) * math.sin(a) + o[1], INK)
    line2(img, cxp, cyp, cxp + (R - 3) * math.cos(a), cyp - (R - 3) * math.sin(a), col)
    line2(img, cxp + 1, cyp, cxp + 1 + (R - 3) * math.cos(a), cyp - (R - 3) * math.sin(a), col)
    img[cyp - 2:cyp + 2, cxp - 2:cxp + 2] = WHT
    ptext(img, f'x{ratio:.1f}', cxp, y0 + 3, col, 11, box=False, center=True)

def draw_brake(cx):
    b = cx.beat; uu = uw(cx); nb = cx.u / b
    ang, ratio, out = brake_state(uu, b)
    th = -ang
    sh = drift(SHOT['brake'], cx.t, 0.0, 0.0)
    cam = camof(sh)
    hot = ('b',) if nb >= 4 else ()
    fr = rend(meter(th, cover=False, plate=False, hot=hot, brake_out=out, reg=False), cam)
    img = fr.col
    bg_dots(fr, cx.t)
    # 속도 줄무늬(빨라질 때 원판 테두리에 흔들림 줄)
    if ratio > 1.4:
        n = int(min(12, 2 + ratio * 2))
        for j in range(n):
            a = th + j * 2 * math.pi / n
            if math.sin(a) > -0.2: continue          # 앞쪽(보이는) 테두리만
            L = min(0.9, 0.12 * ratio)
            pts = [P2(cam, ((DR - 5) * math.cos(a + L * i / 6), 0.6, -(DR - 5) * math.sin(a + L * i / 6))) for i in range(7)]
            for i in range(6):
                line2(img, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], hx('3a4466'))
    spin_arrow(img, cam, (ang / (2 * math.pi)) % 1.0, RED if nb < 4 else GRN, r=36.0)
    gauge(img, 18, 330, ratio, bk(cx))
    pm = P2(cam, ((45 + out) * math.cos(BRK_A), 9, -(45 + out) * math.sin(BRK_A)))
    if nb < 4:
        ptext(img, '자석 없음', 200, 186, RED, 11, box=True, center=True, border=hx('a22633'))
        # 박마다: 원판에 빨간 별(더 빨라짐) + 가속 화살표
        kk = bk(cx)
        if kk is not None:
            mx, my = mark_xy(cam, th); burst(img, mx, my, kk, RED, r1=12)
    else:
        callout(img, '브레이크 자석', 200, 186, pm[0], pm[1], BLU)
        kk = bk(cx)
        if kk is not None:
            burst(img, pm[0], pm[1], kk, BLU, r1=12)
        ptext(img, '제동력 ∝ 속도', 204, 346, BLU, 11, box=True, center=True, border=hx('124e89'), bold=False)
        ptext(img, '→ 속도 ∝ 전력', 204, 368, WHT, 11, box=True, center=True, border=hx('124e89'), bold=False)
    cx.tag_xy = (135, 390)
    return img

# =====================================================================
# 5. 공식(겉모습, 숫자 바퀴 가까이)
# =====================================================================
def draw_count(cx):
    u = cx.u; b = cx.beat; nb = u / b
    sh = drift(SHOT['count'], cx.t, 0.0, 0.0)
    th = disc_theta(cx.mt)
    cam = camof(sh)
    fr = rend(meter(th), cam)
    img = fr.col
    bg_dots(fr, cx.t)
    glass(img, cam, cx.t)
    plate_text(img, cam)
    spin_arrow(img, cam, cx.ph)
    q = min(3, int(nb + 1e-6))
    kk = bk(cx)
    roll = 0.0
    reg_digits(img, cam, 4725.3 + 0.1 * q, roll=eo(cx.beat_since / 0.25) if cx.beat_since < 0.25 and q > 0 else 0.0, hl=True)
    # 식 판
    x0, y0, w, h = 14, 326, 242, 66
    panel(img, x0, y0, w, h, YEL if q == 3 else None)
    ptext(img, 'P[kW] = 3600 × n', 135, y0 + 6, WHT, 11, box=False, center=True)
    img[y0 + 22:y0 + 24, x0 + 70:x0 + 172] = WHT
    ptext(img, 't[초] × K', 135, y0 + 28, WHT, 11, box=False, center=True)
    vals = [('n=10바퀴', YEL), (f't={T_COUNT}초', CYA), ('K=600', ORA), (f'= {_n(P_KW)}kW', GRN)]
    xs = [44, 106, 166, 222]
    for j in range(q + 1):
        s, col = vals[j]
        ptext(img, s, xs[j], y0 + 50 - (2 if (j == q and kk is not None) else 0), col, 11, box=False, center=True)
    if kk is not None:
        burst(img, xs[q], y0 + 54, kk, vals[q][1], r1=12)
        mx, my = mark_xy(cam, th); burst(img, mx, my, kk, WHT, r1=7)
    cx.tag_xy = (135, 160)
    return img

# =====================================================================
# 6. 전자식(속 보기) · 7. LED
# =====================================================================
def smart_panel(img, ph, x0, y0, w, h):
    """전압(노랑)·전류(하늘) 사인파 + 순간 전력 v×i(주황 면적, 저항 부하라 늘 +) + 측정 점(흰 눈금)."""
    panel(img, x0, y0, w, h)
    ym = y0 + h - 8; amp = (h - 20) // 2; yc = ym - amp
    img[ym, x0 + 2:x0 + w - 2] = hx('262b44')
    xc = x0 + w - 14; span = 1.25
    pv, pi_ = [], []
    for xi in range(x0 + 3, x0 + w - 3):
        tv = (xi - xc) / (w - 20) * span
        if tv > 0: break
        p = ph + tv
        v = math.sin(2 * math.pi * p)
        pw = v * v
        yy = int(round(ym - pw * 2 * amp))
        img[yy:ym, xi] = hx('733e39'); img[yy, xi] = ORA
        pv.append((xi, yc - v * amp * 0.95)); pi_.append((xi, yc - v * amp * 0.7))
        if (xc - xi) % 3 == 0: img[ym + 2:ym + 5, xi] = WHT       # 측정 점(실제는 교류 한 주기에 약 67번)
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    d.line(pi_, fill=tuple(int(v) for v in CYA), width=1)
    d.line(pv, fill=tuple(int(v) for v in YEL), width=1)
    img[:] = np.asarray(im, float)
    img[y0 + 11:y0 + h - 1, xc] = WHT
    ptext(img, '전압 v', x0 + 6, y0 + 3, YEL, 11, box=False)
    ptext(img, '전류 i', x0 + 58, y0 + 3, CYA, 11, box=False)
    ptext(img, 'v×i 면적 = 에너지', x0 + 110, y0 + 3, ORA, 11, box=False)

def bus_dots(img, cam, ph, amt=1.0):
    """버스바 위 전류 알갱이: 교류라 앞뒤로 흔들림(변위 = -cos)."""
    path = np.array([(-42, -64), (-42, -43), (14, -43), (14, -64)], float)
    seg = np.linalg.norm(np.diff(path, axis=0), axis=1); cum = np.r_[0, np.cumsum(seg)]; L = cum[-1]
    disp = -math.cos(2 * math.pi * ph) * 6.0
    for k in range(12):
        sd = (k * L / 12 + disp) % L
        j = min(len(seg) - 1, np.searchsorted(cum, sd, side='right') - 1)
        q = path[j] + (path[j + 1] - path[j]) * (sd - cum[j]) / seg[j]
        x, y = P2(cam, (q[0], q[1], ZB + 3.2))
        xi, yi = int(round(x)), int(round(y))
        img[yi - 1:yi + 2, xi - 1:xi + 2] = INK; img[yi:yi + 2, xi:xi + 2] = YEL

def wire2(img, cam, pts, col):
    S = [P2(cam, (x, y, ZB + 3.4)) for (x, y) in pts]
    for i in range(len(S) - 1):
        line2(img, S[i][0] + 1, S[i][1] + 1, S[i + 1][0] + 1, S[i + 1][1] + 1, INK)
        line2(img, S[i][0], S[i][1], S[i + 1][0], S[i + 1][1], col)

def draw_smart(cx):
    u = cx.u; b = cx.beat; nb = u / b
    q = min(3, int(nb + 1e-6))
    hl = ['shunt', 'div', 'chip', 'lcd'][q]
    cam = camof(SHOT['smart'])
    fr = rend(smart_meshes(hl=hl), cam)
    img = fr.col
    bg_dots(fr, cx.t)
    ph = (u / (4 * b)) % 1.0
    wire2(img, cam, [(-21, -40), (-21, -22), (-13, -9)], hx('b55088'))         # 션트 양끝 → 칩(전압 강하 = 전류)
    wire2(img, cam, [(-7, -40), (-7, -26), (-13, -4)], hx('b55088'))
    wire2(img, cam, [(40.5, -20), (40.5, -6), (11, -4)], hx('86c8f0'))          # 분압 탭 → 칩(전압)
    wire2(img, cam, [(9, 4), (18, 8)], hx('8b9bb4'))
    wire2(img, cam, [(29, 20), (29, 34)], hx('8b9bb4'))
    bus_dots(img, cam, ph)
    pts = {'shunt': (-14, -43, ZB + 3), 'div': (37, -20, ZB + 3), 'chip': (-1, -2, ZB + 2.5), 'lcd': (-5, 48, ZB + 5.6)}
    lab = {'shunt': ('션트(전류)', (54, 300)), 'div': ('분압 저항(전압)', (214, 322)), 'chip': ('계량 칩 V×I', (214, 236)), 'lcd': ('LCD kWh', (58, 168))}
    for j, key in enumerate(['shunt', 'div', 'chip', 'lcd']):
        if j > q: break
        px, py = P2(cam, pts[key]); st, (tx, ty) = lab[key]
        callout(img, st, tx, ty, px, py, YEL if j == q else hx('8b9bb4'))
    kk = bk(cx)
    if kk is not None:
        px, py = P2(cam, pts[hl]); burst(img, px, py, kk, YEL, r1=13)
    pc = P2(cam, (-1, -2, ZB + 2.5))
    ptext(img, '×', pc[0], pc[1] - 6, YEL if kk is not None else ORA, 11, box=False, center=True)
    pl = P2(cam, (-5, 48, ZB + 5.6))
    ptext(img, '04725.3', pl[0], pl[1] - 6, hx('181425'), 11, box=False, center=True, outline=False)
    smart_panel(img, ph, 14, 346, 242, 40)
    cx.tag_xy = (135, 390)
    return img

def draw_led(cx):
    u = cx.u; b = cx.beat; nb = u / b
    cam = camof(SHOT['led'])
    on = cx.beat_since < 0.12
    fr = rend(smart_meshes(led=on), cam)
    img = fr.col
    bg_dots(fr, cx.t)
    # LCD 숫자: 깜빡일 때마다 1Wh(=0.001kWh)씩
    n = int(cx.mt * 4 + 1e-6)
    wh = 4725300 // 10 * 0 + 4725105 + n
    st = f'{wh // 1000:05d}.{wh % 1000:03d}'
    pl = P2(cam, (-6, 48, ZB + 5.6))
    ptext(img, st, pl[0], pl[1] - 10, hx('181425'), 22, box=False, center=True, outline=False)
    pk = P2(cam, (22, 41, ZB + 5.6))
    ptext(img, 'kWh', pk[0], pk[1] - 5, hx('181425'), 11, box=False, center=True, outline=False)
    if on:
        pd = P2(cam, (-6 + 31, 48, ZB + 5.6))
    pled = P2(cam, (44, 50, ZB + 3.2))
    if on:
        k = cx.beat_since / 0.12
        for r in (5, 9):
            circle2(img, pled[0], pled[1], r + int(4 * k), hx('ff5a50'), 1)
        burst(img, pled[0], pled[1], k, hx('ff5a50'), r1=18)
    ptext(img, '펄스 LED', pled[0] - 6, pled[1] - 34, WHT, 11, box=True, center=True, border=hx('a22633'))
    # 에너지 막대: 한 박(≈0.75초) 동안 4.8kW → 3,600J = 1Wh가 차오름
    x0, y0, w = 22, 330, 226
    panel(img, x0, y0, w, 44)
    f = (cx.ph * 4) % 1.0
    ptext(img, f'{_n(P_LED)}kW × {_n(T_LED)}초', x0 + 6, y0 + 4, hx('8b9bb4'), 11, box=False)
    ptext(img, f'{int(round(f * 3600)):d} / 3600 J', x0 + w - 8 - tsize('3600 / 3600 J')[0], y0 + 4, WHT, 11, box=False)
    img[y0 + 20:y0 + 28, x0 + 6:x0 + w - 6] = hx('262b44')
    img[y0 + 20:y0 + 28, x0 + 6:x0 + 6 + int((w - 12) * f)] = ORA
    ptext(img, '= 1Wh → 깜빡', x0 + w // 2, y0 + 31, YEL, 11, box=False, center=True)
    cx.tag_xy = (135, 390)
    return img

# =====================================================================
def draw3(cx):
    sid = cx.seg['id']
    if sid in ('real', 'end'): return draw_real(cx)
    return {'parts': draw_parts, 'eddy': draw_eddy, 'brake': draw_brake, 'count': draw_count,
            'smart': draw_smart, 'led': draw_led}[sid](cx)
