"""자물쇠 편(2세대, 3D 도트). 핀 텀블러 실린더 절개도. 단위 1 = 1mm, 실제 치수:
플러그(실린더) 지름 12.7mm(0.5"), 핀 지름 2.92mm(0.115"), 핀 간격 3.96mm(0.156"), 첫 핀은 어깨에서 5.87mm(Schlage식),
홈 깊이 0.6mm 간격 6단계. 핀 5줄: 아랫핀(길이 다름) + 윗핀(같은 길이) + 스프링.
비트 72bpm 11마디(박 0.833초), 구간은 모두 1마디라 효과음이 박마다 정확히 들어감(CYCLE_BEATS=4: 한 사이클 = 한 마디)."""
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
BPM = 72              # 곡 빠르기(beats/s-lock)
REAL_PERIOD = 0.4      # 실제로 열쇠를 끝까지 꽂는 데 약 0.4초(가정). 느린 화면은 5박(4.17초) → 약 1/10
CYCLE_BEATS = 4        # 한 사이클 = 한 마디(4박). SFX 위상 0, .25, .5, .75 = 1~4박

TC = {'wrong': (200, 50, 60), 'right': (50, 150, 70), 'pin': (40, 120, 200), 'turn': (200, 130, 30), 'dig': (110, 80, 200), 'count': (150, 60, 170)}
SLOW = f'1/{round(5 * 60 / BPM / REAL_PERIOD)} 속도'   # 꽂기 5박 ÷ 실제 0.4초
SEGMENTS = [
    dict(id='real', bars=1, label='실제 속도', sub='현관 열쇠 · 핀 텀블러 자물쇠',
         caps=[(0, '열쇠가 맞으면', '왜 돌아갈까?', 'Why does only the right key turn?')]),
    dict(id='wrong1', bars=1, label=SLOW, sub='틀린 열쇠 · 절개도',
         caps=[(0, '틀린 열쇠를 넣으면', '핀 높이가 들쭉날쭉', 'Wrong key: pins at wrong heights')],
         tags=[(0, 4, '틀린 열쇠|WRONG KEY', TC['wrong'])]),
    dict(id='wrong2', bars=1, label=SLOW, sub='틀린 열쇠 · 돌려 보면',
         caps=[(0, '윗핀이 경계선에 걸려', '실린더가 안 돈다', 'Driver pins jam the shear line')],
         tags=[(0, 3, '걸림!|JAMMED', TC['wrong'])]),
    dict(id='right1', bars=1, label=SLOW, sub='맞는 열쇠',
         caps=[(0, '맞는 열쇠는 홈 깊이가', '핀 길이와 딱 맞다', 'Each cut matches its pin')],
         tags=[(0, 4, '맞는 열쇠|RIGHT KEY', TC['right'])]),
    dict(id='right2', bars=1, label=SLOW, sub='맞는 열쇠 · 핀 5줄',
         caps=[(0, '핀 사이 틈이', '경계선에 딱! 딱!', 'Each gap lands on the shear line')],
         tags=[(1, 2, '핀 1 맞음|PIN 1 SET', TC['right']), (2, 3, '핀 2 맞음|PIN 2 SET', TC['right']), (3, 4, '핀 3 맞음|PIN 3 SET', TC['right'])]),
    dict(id='right3', bars=1, label=SLOW, sub='맞는 열쇠 · 핀 5줄',
         caps=[(-1, '핀 사이 틈이', '경계선에 딱! 딱!', 'Each gap lands on the shear line'),
               (2, '5개 모두 맞으면', '경계선이 텅 빈다', 'All 5 set: the line is clear')],
         tags=[(0, 1, '핀 4 맞음|PIN 4 SET', TC['right']), (1, 2, '핀 5 맞음|PIN 5 SET', TC['right']), (2, 4, '경계선 통과|LINE CLEAR', TC['turn'])]),
    dict(id='turn1', bars=1, label='돌리면', sub='앞에서 자른 단면 · 3번 핀',
         caps=[(0, '그래서 실린더가', '빙글 돈다', 'So the plug can turn'), (2, '뒤쪽 캠이', '빗장을 당긴다', 'The cam pulls the bolt')],
         tags=[(0, 2, '실린더 회전|PLUG TURNS', TC['turn']), (2, 4, '캠 → 빗장|CAM PULLS BOLT', TC['turn'])]),
    dict(id='turn2', bars=1, label='돌리면', sub='반대로 돌리고 빼기',
         caps=[(0, '반대로 돌리고 빼면', '윗핀이 다시 막는다', 'Turn back, pull out: locked again')],
         tags=[(0, 2, '잠김|LOCKED', TC['wrong']), (2, 4, '열쇠 빼기|KEY OUT', TC['pin'])]),
    dict(id='twist', bars=1, label='반전', sub='경계선 = 두 부품 사이 틈',
         caps=[(0, '열쇠는 자물쇠를', '힘으로 밀지 않는다', 'The key does not force it'),
               (2, '틈 5개를 줄 세울 뿐', '돌리는 건 내 손', 'It only lines up 5 gaps')]),
    dict(id='digital', bars=1, label='디지털 도어락', sub='번호 → 제어 칩 → 모터',
         caps=[(0, '도어락도 원리는 같다', '맞을 때만 빗장을 당김', 'Digital lock: same idea'),
               (2, '번호가 맞으면', '모터가 빗장을 당긴다', 'Right code: a motor pulls the bolt')],
         tags=[(0, 1, '번호 입력|KEYPAD', TC['dig']), (1, 2, '제어 칩|CONTROLLER', TC['dig']), (2, 4, '모터|MOTOR', TC['dig'])]),
    dict(id='count', bars=1, label='경우의 수', sub='핀 5개 · 깊이 6단계로 가정',
         caps=[(0, '핀 5개, 깊이 6단계면', '7,776가지 열쇠', '6x6x6x6x6 = 7,776 keys'),
               (2, '그중 딱 하나만', '경계선을 비운다', 'Only one clears the line')]),
]
SFX = {
    'real': [(0.0, 'whoosh', 0.7)] + [(round(sec * BPM / 240, 4), 'tick', 0.6) for sec in (0.03, 0.065, 0.1, 0.135, 0.17)] + [   # 실제 초 → 한 마디 위상
             (0.25, 'tick', 0.5), (0.5, 'clunk', 0.9), (0.75, 'tick', 0.5)],
    'wrong1': [(0.0, 'click', 0.7), (0.25, 'click', 0.7), (0.5, 'click', 0.7), (0.75, 'click', 0.7)],
    'wrong2': [(0.0, 'clunk', 0.7), (0.25, 'buzz', 0.7), (0.5, 'buzz', 0.8), (0.75, 'whoosh', 0.6)],
    'right1': [(0.0, 'click', 0.7), (0.25, 'click', 0.7), (0.5, 'click', 0.7), (0.75, 'click', 0.7)],
    'right2': [(0.0, 'clunk', 0.7), (0.25, 'tick', 1.0), (0.5, 'tick', 1.0), (0.75, 'tick', 1.0)],
    'right3': [(0.0, 'tick', 1.0), (0.25, 'tick', 1.0), (0.5, 'whoosh', 0.6), (0.75, 'click', 0.8)],
    'turn1': [(0.0, 'hit', 0.8), (0.25, 'tick', 0.6), (0.5, 'click', 0.6), (0.75, 'tick', 0.6)],
    'turn2': [(0.0, 'hit', 0.7), (0.25, 'tick', 0.6), (0.5, 'whoosh', 0.6), (0.75, 'click', 0.8)],
    'twist': [(0.0, 'clunk', 0.6), (0.25, 'click', 0.6), (0.5, 'clunk', 0.6), (0.75, 'click', 0.6)],
    'digital': [(0.0, 'tick', 1.0), (0.25, 'buzz', 0.6), (0.5, 'hit', 0.7), (0.75, 'click', 0.6)],
    'count': [(0.0, 'click', 0.7), (0.25, 'click', 0.7), (0.5, 'click', 0.7), (0.75, 'clunk', 0.9)],
}
BASE = {'wrong1': 0, 'wrong2': 4, 'right1': 0, 'right2': 4, 'right3': 8, 'turn1': 0, 'turn2': 4}

# =====================================================================
# 재료
# =====================================================================
M = dict(MATS)
M.update({
    'hsg':   ramp('3e2731', '733e39', 'c28569', 'e4a672', 'ead4aa', 'fff4dc'),   # 몸통(황동, 차분)
    'hsgdk': ramp('140c04', '22160a', '33220e', '463014', '5c401c', '7a5a2a'),   # 몸통 안쪽(구멍 속)
    'plug':  ramp('5a3a10', 'b86f50', 'f8ae3a', 'fee761', 'fff2a0', 'ffffff'),   # 플러그(밝은 황동)
    'plugdk': ramp('1e1406', '30200a', '463010', '5e4418', '7a5a24', '9a7a3a'),
    'kpin':  ramp('300c0a', '5e1a12', '96301c', 'c84e2a', 'ec7a44', 'ffc09a'),   # 아랫핀(붉은 황동)
    'dpin':  ramp('101a2c', '1e3050', '34507c', '5478a8', '86a8d2', 'd8ecff'),   # 윗핀(강철)
    'key':   ramp('1e222c', '3a404e', '5e6676', '8e97a8', 'c0c8d6', 'f4f8ff'),   # 열쇠(니켈)
    'keydk': ramp('16181e', '262a32', '383d48', '4c5260', '646b7a', '8a92a2'),
    'bolt':  ramp('2a2e3c', '4e5468', '8a93a6', 'b8c0cf', 'dfe5ee', 'ffffff'),
    'cap':   ramp('16181f', '262a34', '3c4250', '5c6474', '8a93a6', 'c8d0dc'),
    'jamb':  ramp('1c0f20', '341a3a', '68386c', '8a4a8e', 'b55088', 'e080b0'),
    'pcb':   ramp('04180c', '082a14', '10401e', '18582a', '24743a', '58b06a'),
    'chip':  ramp('08080c', '101016', '18181f', '22222a', '30303a', '585866'),
    'pad':   ramp('0c0e18', '161a28', '20263a', '2c344e', '3a4664', '5a6a8c'),
    'btn':   ramp('1a1e2c', '2e3448', '4a526c', '6e7894', 'a0aac0', 'e4e8f0'),
    'btnon': ramp('0a3a44', '106070', '1890a0', '30c0d0', '70e8f0', 'd0ffff'),
    'motor': ramp('1a1c22', '2e323c', '464c5a', '646c7c', '8c95a6', 'd0d8e4'),
    'led':   ramp('0a2010', '12401a', '1c702a', '2aa83a', '5ae070', 'c0ffc8'),
    'ledr':  ramp('2a0808', '501010', '801818', 'c02828', 'f05050', 'ffb0b0'),
})
M['_shiny'] = set(MATS['_shiny']) | {'plug', 'key', 'dpin', 'kpin', 'bolt'}

# =====================================================================
# 치수(mm)
# =====================================================================
R = 6.35                 # 플러그 반지름(지름 12.7)
YS = R                   # 경계선(shear line) 높이
RB = 8.7                 # 몸통 아랫부분 반지름
YT, YCT = 17.0, 16.2     # 몸통 탑 윗면, 핀 구멍 꼭대기(그 위는 마개)
TW = 3.6                 # 탑 반폭(z)
LP = 26.0                # 플러그 길이
XP = [5.87 + 3.96 * i for i in range(5)]
RP, RC = 1.46, 1.55      # 핀 반지름, 구멍 반지름
YKB, YKT, KW = -4.6, 3.9, 1.1   # 열쇠 구멍(keyway) 아래·위, 반폭
KYB, KYT, KT = -4.2, 3.4, 1.0   # 열쇠 날 아래·위(안 깎은 면), 반두께
TIPX, RAMPX = 24.2, 22.6
YR = -1.4                # 열쇠 없을 때 아랫핀 끝 높이
LD = 4.6                 # 윗핀 길이
XC = XP[2]               # 앞에서 본 단면 위치(3번 핀)
RIGHT = [2, 4, 1, 5, 3]
WRONG = [4, 1, 3, 0, 5]
def yc(n): return 2.6 - 0.6 * n
def LK(n): return YS - yc(n)
OFF_OUT = -(TIPX + 0.4)
OFFS = [OFF_OUT, -4 * 3.96, -3 * 3.96, -2 * 3.96, -1 * 3.96, 0.0]

def eo(f, p=2.2):
    f = min(1.0, max(0.0, f)); return 1 - (1 - f) ** p

# ---------- 열쇠 ----------
def keytop(xl, bits):
    """열쇠 좌표(어깨=0)에서 윗면 높이. 홈은 바닥 0.8mm 평평 + 100° V(옆면 기울기 tan50°)."""
    xl = np.asarray(xl, float)
    y = np.full(xl.shape, KYT)
    for i, n in enumerate(bits):
        y = np.minimum(y, yc(n) + np.maximum(0, np.abs(xl - XP[i]) - 0.4) * 1.19)
    y = np.where(xl > RAMPX, np.minimum(y, KYT - (xl - RAMPX) * (KYT + 2.2) / (TIPX - RAMPX)), y)
    return np.where((xl < -30) | (xl > TIPX), -99.0, y)

_KEY = {}
def key_meshes(bits):
    k = tuple(bits)
    if k not in _KEY:
        xs = np.arange(0.0, TIPX + 1e-6, 0.2)
        top = keytop(xs, bits)
        top[-1] = -2.2
        # 순서: 아래 가장자리 → 끝 → 윗면(끝에서 어깨 쪽) → 어깨
        bl = list(zip(xs, top))
        poly = [(-1.6, KYB - 0.4), (TIPX - 1.0, KYB), (TIPX, KYB + 2.0)] + bl[::-1][1:] + [(0.0, KYT + 1.1), (-1.6, KYT + 1.1)]
        blade = extrude(poly, 2 * KT, 'key', oid=200)
        # 손잡이(머리): 둥근 판 + 목
        bow = [(-1.6, -5.4)] + [(-13.5 + 9.6 * math.cos(a), 9.6 * math.sin(a)) for a in np.linspace(-0.25 * math.pi, -1.75 * math.pi, 25)] + [(-1.6, 5.6)]
        bowm = extrude(bow, 2.6, 'key', oid=201)
        hole = cyl(2.2, 2.9, 14, 'black', oid=202).xf(chain(T(-18.5, 0, 0), Rx(math.pi / 2)))
        ridge = box(1.0, 9.0, 3.0, 'keydk', oid=203).xf(T(-3.6, 0, 0))
        _KEY[k] = [blade, bowm, hole, ridge]
    return _KEY[k]

def key_xf(bits, off, phi, clip=None, cap=None):
    ms = []
    for m in key_meshes(bits):
        mm = m.xf(chain(Rx(phi), T(off, 0, 0)))
        if clip is not None: mm.clip = clip; mm.cap = cap
        ms.append(mm)
    return ms

# ---------- 핀 ----------
def kpin_prof(L):
    return [(0, 0), (0.35, 0.02), (0.9, 0.35), (1.3, 0.75), (RP, 1.0), (RP, L - 0.15), (RP - 0.1, L), (0, L)]
DPIN_PROF = [(0, 0), (RP - 0.1, 0), (RP, 0.15), (RP, LD - 0.15), (RP - 0.1, LD), (0, LD)]
_PIN = {}
def kpin_mesh(n):
    if ('k', n) not in _PIN: _PIN[('k', n)] = lathe(kpin_prof(LK(n)), 14, 'kpin', oid=60)
    return _PIN[('k', n)]
def dpin_mesh():
    if 'd' not in _PIN: _PIN['d'] = lathe(DPIN_PROF, 14, 'dpin', oid=70)
    return _PIN['d']

def pin_tips(bits_key, off, lock=RIGHT):
    """각 줄 아랫핀 끝 높이(플러그 좌표). 열쇠 윗면을 핀 끝 폭(±0.35mm)에서 최대값으로 탐."""
    out = []
    for i in range(5):
        if bits_key is None: out.append(YR); continue
        xl = XP[i] - off
        h = keytop(np.array([xl - 0.35, xl, xl + 0.35]), bits_key).max()
        out.append(max(YR, float(h)))
    return out

def pins_meshes(tips, phi, which=range(5), lock=RIGHT, oid_base=0, flash=None):
    """아랫핀은 플러그와 같이 돌고(phi), 윗핀은 몸통에 남는다(돌면 경계선 위에 걸쳐 멈춤)."""
    ms = []; dtops = []
    for i in which:
        n = lock[i]; t = tips[i]
        km = kpin_mesh(n).xf(chain(Rx(phi), T(XP[i], t, 0)))
        km.oid = 60 + i
        if flash is not None and flash[i]: km.mat = 'led'
        ms.append(km)
        db = t + LK(n)
        if abs(phi) > 0.02: db = max(db, YS + 0.02)
        dm = dpin_mesh().xf(T(XP[i], db, 0)); dm.oid = 70 + i
        ms.append(dm); dtops.append((i, db + LD))
    return ms, dtops

def spring_lines(fr, i, ytop_driver, coils=7):
    a = np.array([XP[i], ytop_driver, 0.0]); b = np.array([XP[i], YCT, 0.0])
    n = 90; tt = np.linspace(0, 1, n); ang = tt * 2 * math.pi * coils
    P = a[None] * (1 - tt[:, None]) + b[None] * tt[:, None]
    P[:, 0] += 1.15 * np.cos(ang); P[:, 2] += 1.15 * np.sin(ang)
    front = np.sin(ang) > 0
    for j in range(n - 1):
        col = hx('c0cbdc') if front[j] else hx('5a6988')
        line3(fr, P[j], P[j + 1], col)

# ---------- 몸통·플러그(옆 절개: z>0 잘라냄) ----------
CLIPZ = ((0, 0, 1), 0.0)
def slab(poly, mat, oid, z=0.0, d=0.04):
    return extrude(poly, d, mat, oid=oid).xf(T(0, 0, z - d / 2))
def rect(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]

_ST = {}
def housing_side():
    if 'hs' not in _ST:
        ms = []
        ms.append(box(LP, YT, 2 * TW, 'hsg', clip=CLIPZ, cap='hsgdk', oid=10).xf(T(LP / 2, YT / 2, 0)))
        ms.append(cyl(RB, LP, 28, 'hsg', y0=0, clip=CLIPZ, cap='hsgdk', oid=10).xf(chain(T(0, 0, 0), Rz(-math.pi / 2))))
        # 단면(평평): 아래, 탑(핀 구멍 사이), 마개
        ms.append(slab(rect(0, -RB, LP, -R - 0.06), 'hsg', 11))
        edges = [0.0] + sum([[x - RC, x + RC] for x in XP], []) + [LP]
        for k in range(6):
            ms.append(slab(rect(edges[2 * k], R + 0.06, edges[2 * k + 1], YT), 'hsg', 11))
        for x in XP:
            ms.append(slab(rect(x - RC, YCT, x + RC, YT), 'cap', 12, z=0.02))
        _ST['hs'] = ms
    return _ST['hs']

def plug_side(phi=0.0):
    """플러그: 잘린 원통 + 단면 조각. phi만큼 x축으로 돈다(잘린 면도 같이 돈다 = 실제 절개 모형)."""
    key = round(phi, 4)
    if ('ps', key) in _ST: return _ST[('ps', key)]
    Mr = Rx(phi)
    nrm = (0, -math.sin(phi), math.cos(phi))
    clip = (nrm, 0.0)
    ms = [cyl(R, LP + 1.0, 28, 'plug', y0=0, clip=clip, cap='plugdk', oid=20).xf(chain(Mr, T(-1.0, 0, 0), Rz(-math.pi / 2)))]
    ms.append(lathe([(R, 0), (7.4, 0), (7.4, 1.0), (R, 1.0)], 28, 'plug', clip=clip, cap='plugdk', oid=21, close=False).xf(chain(Mr, T(-1.0, 0, 0), Rz(-math.pi / 2))))
    sl = [slab(rect(-1.0, -R, LP, YKB), 'plug', 22), slab(rect(-1.0, -7.4, 0, -R), 'plug', 22), slab(rect(-1.0, R, 0, 7.4), 'plug', 22),
          slab(rect(TIPX + 0.6, YKB, LP, YKT), 'plug', 22)]
    edges = [-1.0] + sum([[x - RC, x + RC] for x in XP], []) + [LP]
    for k in range(6):
        sl.append(slab(rect(edges[2 * k], YKT, edges[2 * k + 1], R), 'plug', 22))
    ms += [m.xf(Mr) for m in sl]
    # 꼬리(캠 축)
    ms.append(cyl(2.2, 2.0, 12, 'steel', y0=0, oid=23).xf(chain(Mr, T(LP, 0, 0), Rz(-math.pi / 2))))
    if len(_ST) < 400: _ST[('ps', key)] = ms
    return ms

# ---------- 캠·빗장 ----------
LEV = 18.0; BOLT_Y0, BOLT_Y1 = -20.0, -12.0; BOLT_X = 28.6; DOOR_Z = 11.0
def lever_ang(phi): return -math.pi / 4 + phi * (math.pi / 2) / (math.pi / 2)
def bolt_zs(phi):
    a = lever_ang(phi); return LEV * math.sin(-a) * 1.0
def cam_bolt(phi, jamb=True):
    ms = []
    a = lever_ang(phi)
    Ml = chain(T(27.2, 0, 0), Rx(a))
    ms.append(cyl(3.0, 1.6, 16, 'bolt', y0=-0.8, oid=30).xf(chain(Ml, Rz(math.pi / 2))))
    ms.append(box(1.6, LEV, 3.4, 'bolt', oid=31).xf(chain(Ml, T(0, -LEV / 2, 0))))
    ms.append(cyl(1.2, 3.6, 10, 'steel', y0=0, oid=32).xf(chain(Ml, T(0, -LEV, 0), Rz(-math.pi / 2))))
    zs = -LEV * math.sin(a)
    # 빗장: 슬롯(세로 홈)에 레버 끝 핀이 들어가 같이 움직임(스카치 요크)
    w = 1.5
    for (z0, z1, y0, y1) in ((zs - 8, zs - w, BOLT_Y0, BOLT_Y1), (zs + w, zs + 14, BOLT_Y0, BOLT_Y1), (zs - w, zs + w, BOLT_Y0, BOLT_Y0 + 1.2)):
        ms.append(box(3.0, y1 - y0, z1 - z0, 'bolt', oid=33).xf(T(BOLT_X, (y0 + y1) / 2, (z0 + z1) / 2)))
    if jamb:
        # 문 옆면 판(구멍 있음)과 문틀(받이 구멍)
        ms.append(box(6.0, 21.0, 1.2, 'steel', oid=34).xf(T(BOLT_X, -0.5, DOOR_Z + 0.6)))
        ms.append(box(6.0, 14.0, 1.2, 'steel', oid=34).xf(T(BOLT_X, -28.0, DOOR_Z + 0.6)))
        ms.append(box(20.0, 36.0, 14.0, 'jamb', oid=35).xf(T(36.0, 7.0, DOOR_Z + 2.0 + 7.0)))
        ms.append(box(20.0, 20.0, 14.0, 'jamb', oid=35).xf(T(36.0, -31.0, DOOR_Z + 2.0 + 7.0)))
        ms.append(box(14.0, 9.0, 13.0, 'hsgdk', oid=36).xf(T(36.0, -16.0, DOOR_Z + 2.0 + 7.5)))
    return ms

# ---------- 앞 단면(x = XC, x<XC 잘라냄) ----------
CLIPX = ((-1, 0, 0), -XC)
def yz_slab(poly, mat, oid, phi=0.0, x=XC, d=0.04):
    """(z, y) 다각형을 x=XC 평면에 놓는다. 화면 오른쪽 = +z."""
    m = extrude([(z, y) for (z, y) in poly], d, mat, oid=oid)
    # extrude: (a,b,±d/2) → (x=XC, y=b, z=a)
    m = m.xf(np.array([[0, 0, 1, 0], [0, 1, 0, 0], [1, 0, 0, 0], [0, 0, 0, 1]], float))
    return m.xf(chain(T(x - d / 2, 0, 0), Rx(phi)))

def circ(r, a0, a1, n):
    return [(r * math.cos(a), r * math.sin(a)) for a in np.linspace(a0, a1, n)]   # (z, y)

def housing_end():
    if 'he' not in _ST:
        ms = [box(LP, YT, 2 * TW, 'hsg', clip=CLIPX, cap='hsgdk', oid=10).xf(T(LP / 2, YT / 2, 0)),
              cyl(RB, LP, 28, 'hsg', y0=0, clip=CLIPX, cap='hsgdk', oid=10).xf(Rz(-math.pi / 2))]
        r0 = R + 0.06
        for s in (-1, 1):
            ya = math.sqrt(RB ** 2 - TW ** 2); yi = math.sqrt(r0 ** 2 - RC ** 2)
            outer = [(0, YT), (s * TW, YT), (s * TW, ya)] + [(s * z, y) for (z, y) in circ(RB, math.atan2(ya, TW), -math.pi / 2, 18)[1:]]
            inner = [(s * z, y) for (z, y) in circ(r0, -math.pi / 2, math.atan2(yi, RC), 18)] + [(s * RC, YCT), (0, YCT)]
            poly = outer + inner
            if s > 0: poly = poly[::-1]
            ms.append(yz_slab(poly, 'hsg', 11))
        ms.append(yz_slab(rect(-RC, YCT, RC, YT), 'cap', 12, x=XC - 0.02))
        _ST['he'] = ms
    return _ST['he']

def plug_end(phi):
    yi = math.sqrt(R ** 2 - RC ** 2)
    poly = [(RC, yi)] + circ(R, math.atan2(yi, RC), math.atan2(yi, -RC) - 2 * math.pi, 40)[1:-1] + \
           [(-RC, yi), (-RC, YKT), (-KW, YKT), (-KW, -0.6), (-KW - 0.5, -1.4), (-KW, -2.2), (-KW, YKB), (KW, YKB), (KW, -3.0), (KW + 0.5, -2.2),
            (KW, -1.4), (KW, YKT), (RC, YKT)]
    ms = [yz_slab(poly, 'plug', 22, phi)]
    ms.append(cyl(R, LP + 1.0, 28, 'plug', y0=0, clip=CLIPX, cap='plugdk', oid=20).xf(chain(Rx(phi), T(-1.0, 0, 0), Rz(-math.pi / 2))))
    ms.append(cyl(2.2, 2.0, 12, 'steel', y0=0, oid=23).xf(chain(Rx(phi), T(LP, 0, 0), Rz(-math.pi / 2))))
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

def callout(img, s, tx, ty, px, py, col, size=12):
    n = int(max(abs(px - tx), abs(py - ty))) + 1
    for o in ((1, 0), (0, 1), (0, 0)):
        c_ = INK if o != (0, 0) else np.asarray(col, float)
        for i in range(n + 1):
            k = i / max(n, 1); x = int(round(tx + (px - tx) * k)) + o[0]; y = int(round(ty + (py - ty) * k)) + o[1]
            if 0 <= x < img.shape[1] and 0 <= y < img.shape[0]: img[y, x] = c_
    img[int(py) - 2:int(py) + 3, int(px) - 2:int(px) + 3] = INK
    img[int(py) - 1:int(py) + 2, int(px) - 1:int(px) + 2] = col
    ptext(img, s, tx, ty - 7, col, size, box=True, center=True)

def star(img, x, y, r, col=None, ink=True):
    """도트 별(+자 4갈래 + 짧은 대각선)."""
    col = hx('fee761') if col is None else col
    H, W = img.shape[:2]; x = int(round(x)); y = int(round(y)); r = int(round(r))
    def P(xx, yy, c_):
        if 0 <= xx < W and 0 <= yy < H: img[yy, xx] = c_
    for pass_ in ((INK, 1), (col, 0)) if ink else ((col, 0),):
        c_, g = pass_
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

def redx(img, x, y, s=4):
    for o in (-1, 0, 1):
        line2(img, x - s, y - s + o, x + s, y + s + o, INK); line2(img, x - s, y + s + o, x + s, y - s + o, INK)
    line2(img, x - s, y - s, x + s, y + s, hx('ff0044')); line2(img, x - s, y + s, x + s, y - s, hx('ff0044'))

def check(img, x, y, col=None):
    col = hx('63c74d') if col is None else col
    pts = [(x - 4, y), (x - 1, y + 3), (x + 5, y - 4)]
    for o in ((1, 1), (0, 1), (1, 0)):
        for i in range(2): line2(img, pts[i][0] + o[0], pts[i][1] + o[1], pts[i + 1][0] + o[0], pts[i + 1][1] + o[1], INK)
    for o in ((0, 0), (0, -1)):
        for i in range(2): line2(img, pts[i][0] + o[0], pts[i][1] + o[1], pts[i + 1][0] + o[0], pts[i + 1][1] + o[1], col)

def dashed_h(img, x0, x1, y, col, t=0.0, dash=4):
    y = int(round(y)); H, W = img.shape[:2]
    if not (1 <= y < H - 1): return
    off = int(t * 12) % (2 * dash)
    for x in range(max(0, int(x0)), min(W, int(x1) + 1)):
        img[y + 1, x] = INK
        if ((x + off) // dash) % 2 == 0: img[y, x] = col

def bg_dots(fr, t):
    """빈 배경에 천천히 흐르는 점 격자(매 프레임 조금씩 움직임)."""
    H, W = fr.col.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    o = int(t * 15)
    m = (fr.oid == 0) & (((xx + o) % 14) == 0) & (((yy + o // 2) % 14) == 0)
    fr.col[m] = hx('1c2442')

def P2(cam, p):
    s, _ = cam.proj(np.asarray(p, float)); return float(s[0]), float(s[1])

# =====================================================================
# 카메라
# =====================================================================
def oshot(target, yaw, elev, half):
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    fov = 2 * math.degrees(math.atan(half / 200.0))
    return (tuple(np.asarray(target, float) + d * 200.0), tuple(target), fov)
SHOT = {
    'iso': oshot((12.0, 10.0, 2.0), -45, 30, 39.0),
    'side': oshot((12.5, 8.4, 0.0), 0, 0, 25.5),
    'sidec': oshot((13.0, 10.5, 0.0), 0, 0, 19.0),
    'end': oshot((XC, 6.0, 2.0), -90, 0, 33.0),
    'endw': oshot((XC, 5.0, 3.5), -90, 0, 40.0),
    'twist': oshot((13.0, 8.9, 0.0), 0, 14.4775, 25.0),
    'dig': oshot((8.0, 5.8, 0.0), 0, 14.4775, 66.0),
}
def drift(sh, t, ax=0.25, ay=0.18):
    e, tg, fv = sh
    o = np.array([ax * math.sin(t * 0.9), ay * math.sin(t * 0.67 + 1.0), 0.0])
    return (tuple(np.asarray(e) + o), tuple(np.asarray(tg) + o), fv)
def camof(sh): return Cam(sh[0], sh[1], fov=sh[2])
def rend(ms, cam): return render([m for m in ms if m is not None], cam, M, bg=BG)

# =====================================================================
# 장면: 옆 절개(핀 5줄)
# =====================================================================
def side_scene(cam, key_bits, off, phi=0.0, flash=None, show_key=True):
    tips = pin_tips(key_bits if show_key else None, off)
    ms = list(housing_side()) + list(plug_side(phi))
    pm, dtops = pins_meshes(tips, phi, flash=flash)
    ms += pm
    if show_key and key_bits is not None: ms += key_xf(key_bits, off, phi)
    fr = rend(ms, cam)
    for (i, top) in dtops: spring_lines(fr, i, top)
    return fr, tips

def gap_y(tips, i, lock=RIGHT): return tips[i] + LK(lock[i])

def shear_marks(img, cam, tips, t, mode='line', lock=RIGHT, alpha=1.0):
    """경계선(노란 점선)과 각 줄의 틈 표시."""
    xa, ya = P2(cam, (-1.0, YS, 0)); xb, yb = P2(cam, (LP, YS, 0))
    dashed_h(img, xa, xb, ya, YEL, t)

def end_scene(cam, phi, key_bits, off, tip3=None, dphi=0.0, jamb=True, show_key=True):
    tips = pin_tips(key_bits if show_key else None, off)
    if tip3 is not None: tips[2] = tip3
    ms = list(housing_end()) + plug_end(phi + dphi) + cam_bolt(phi, jamb)
    pm, dtops = pins_meshes(tips, phi + dphi, which=[2])
    ms += pm
    if show_key and key_bits is not None and off > OFF_OUT + 0.5: ms += key_xf(key_bits, off, phi + dphi, clip=CLIPX, cap='keydk')
    fr = rend(ms, cam)
    for (i, top) in dtops: spring_lines(fr, i, top)
    return fr

# =====================================================================
# 구간별 그림
# =====================================================================
def seg_beat(cx):
    """구간 묶음 안에서 (박자 시간: 박마다 몰린 시간, 박 번호: 실제 시간 기준)."""
    sid = cx.seg['id']; b0 = BASE.get(sid, 0)
    db = b0 + 4 * (cx.cyc + cx.ph)
    bi = b0 + int(round((cx.u - cx.beat_since) / cx.beat))
    return db, bi

def accent(cx): return math.exp(-cx.beat_since / 0.09)

def sbeat(cx):
    """카메라용 매끈한 박 시간(박 강세로 몰리지 않은 실제 시간 기준)."""
    return BASE.get(cx.seg['id'], 0) + cx.u / cx.beat
def cam_k(cx, b0, nb=1.0):
    """b0박에서 시작해 nb박(최소 0.8초) 동안 천천히 시작·끝나는 카메라 진행 0~1."""
    nb = max(nb, math.ceil(0.8 / cx.beat - 1e-9))
    return (sbeat(cx) - b0) / nb   # glide_cam이 smoothstep을 씌움

def draw_real(cx):
    u = cx.u; t = cx.t
    # 실제 속도: 0~0.4초 꽂기, 3박째부터 0.3초 돌리기(빗장 빠짐)
    off = OFF_OUT - 6.0 + (0 - (OFF_OUT - 6.0)) * eo(u / 0.4, 1.6)
    phi = (math.pi / 2) * eo((u - 2 * cx.beat) / 0.3, 2.0)
    sh = SHOT['iso']; k = min(1.0, u / cx.seg_len)
    cam = Cam(*drift(sh, t, 0.4, 0.3)[:2], fov=sh[2] * (1 - 0.08 * k))
    tips = pin_tips(RIGHT, off)
    ms = list(housing_side()) + list(plug_side(phi)) + cam_bolt(phi, jamb=False)
    pm, dtops = pins_meshes(tips, phi)
    ms += pm + key_xf(RIGHT, off, phi)
    fr = rend(ms, cam)
    for (i, top) in dtops: spring_lines(fr, i, top)
    bg_dots(fr, t)
    img = fr.col
    a = accent(cx)
    bi = int(round((u - cx.beat_since) / cx.beat))
    if bi == 0 and u < 0.45:
        x, y = P2(cam, (XP[0], YS, 3.0)); burst(img, x, y, min(1, u / 0.4))
    if bi == 2:
        x, y = P2(cam, (BOLT_X, (BOLT_Y0 + BOLT_Y1) / 2, bolt_zs(phi) + 14)); star(img, x, y, 3 + 6 * a)
        x, y = P2(cam, (0, YS, 0)); star(img, x, y, 2 + 5 * a)
    elif a > 0.2:
        x, y = P2(cam, (-12, 9, 0) if bi in (1, 3) else (0, 0, 0)); star(img, x, y, 2 + 4 * a)
    # 이름표
    if u > 0.5:
        x, y = P2(cam, (BOLT_X, BOLT_Y0, bolt_zs(phi) + 8))
        callout(img, '빗장', x - 30, min(420, y + 34), x, y, YEL)
    x, y = P2(cam, (XP[2], YS, 0.0))
    callout(img, '핀 5줄', 60, 184, x, y, WHT)
    cx.tag_xy = None
    return img

def draw_side(cx):
    sid = cx.seg['id']; t = cx.t
    db, bi = seg_beat(cx)
    a = accent(cx)
    wrong = sid.startswith('wrong')
    bits = WRONG if wrong else RIGHT
    # 열쇠 위치
    if db < 5:
        k = int(math.floor(db)); f = db - k
        off = OFFS[k] + (OFFS[k + 1] - OFFS[k]) * eo(f, 2.4)
    else:
        off = 0.0
    if wrong and db >= 7: off = OFF_OUT * eo(db - 7, 2.0)
    # 틀린 열쇠: 5,6박에 돌려 보기(살짝 돌다 막힘)
    dphi = 0.0
    if wrong and 5 <= db < 7:
        f = db - math.floor(db); s = 1 if db < 6 else -1
        dphi = s * math.radians(3.5) * math.sin(math.pi * min(1, f * 2.2)) * (1 if f < 0.45 else max(0, 1 - (f - 0.45) * 3))
    flash = None
    if not wrong:
        flash = [db >= 5 + i for i in range(5)]
    sh = SHOT['side']
    if sid == 'right3':
        cam = glide_cam(drift(SHOT['side'], t), drift(SHOT['sidec'], t), cam_k(cx, 10))
    else:
        cam = Cam(*drift(sh, t)[:2], fov=sh[2])
    fr, tips = side_scene(cam, bits, off, 0.0, flash=flash)
    bg_dots(fr, t)
    img = fr.col
    seated = off > -0.01
    # 경계선
    shear_marks(img, cam, tips, t)
    xl, yl = P2(cam, (LP, YS, 0))
    ptext(img, '경계선', 236, yl - 20, YEL, 12, box=False, center=True)
    # 막힘 표시(틀린 열쇠, 다 꽂힌 뒤)
    if wrong and seated:
        for i in range(5):
            gy = gap_y(tips, i, RIGHT)
            x, y = P2(cam, (XP[i], YS, RP + 0.2))
            xg, ygp = P2(cam, (XP[i], gy, RP + 0.2))
            # 틈 위치(빨간 짧은 선)와 경계선 사이 화살표
            for xx in range(int(x) - 12, int(x) + 13):
                if 0 <= int(ygp) < 480: img[int(ygp), xx] = hx('ff0044')
            if (bi >= 4 and a > 0.15) or (5 <= db < 7):
                redx(img, x, y - 1, 3 + int(2 * a))
    # 맞는 열쇠: 박마다 핀 하나씩 틈이 경계선에(별 + 체크)
    if not wrong and seated:
        for i in range(5):
            if db >= 5 + i:
                x, y = P2(cam, (XP[i], YS, RP + 0.2))
                if bi == 5 + i: star(img, x, y, 3 + 7 * a); burst(img, x, y, 1 - a, n=8, r0=6, r1=16)
                check(img, x, y - 30 if i % 2 == 0 else y - 30)
        if db >= 10:
            xa, ya = P2(cam, (-1.0, YS, 0)); xb, _ = P2(cam, (LP, YS, 0))
            kk = min(1.0, (db - 10) / 0.6)
            for xx in range(int(xa), int(xa + (xb - xa) * kk)):
                if 0 <= xx < 270: img[int(ya) - 1:int(ya) + 1, xx] = hx('fee761')
            if bi == 10: star(img, xa + (xb - xa) * kk, ya, 3 + 6 * a)
            if bi == 11:
                for i in range(5):
                    x, y = P2(cam, (XP[i], YS, RP + 0.2)); star(img, x, y, 2 + 6 * a)
    # 박 강세(꽂는 중): 열쇠 끝에 별
    if db < 5 and a > 0.1 and off > OFF_OUT + 0.5:
        x, y = P2(cam, (off + TIPX - 0.6, KYB + 2.4, KT + 0.5)); star(img, x, y, 2 + 5 * a)
    if wrong and db >= 7 and a > 0.1:
        x, y = P2(cam, (0, 0, 2)); star(img, x, y, 2 + 5 * a, hx('ff5a3c'))
    # 이름표: 처음 구간에 부품 이름
    if sid in ('wrong1',) or (sid == 'right1' and db < 2):
        x, y = P2(cam, (XP[0], tips[0] + LK(bits[0] if False else RIGHT[0]) + LD * 0.5, 0))
        callout(img, '윗핀', 34, 176, x - 6, y, hx('86c8f0'), 11)
        x, y = P2(cam, (XP[1], tips[1] + LK(RIGHT[1]) * 0.45, 0))
        callout(img, '아랫핀', 92, 176, x, y, hx('f6757a'), 11)
        x, y = P2(cam, (XP[3], (tips[3] + LK(RIGHT[3]) + LD + YCT) / 2, 0))
        callout(img, '스프링', 170, 176, x + 6, y, hx('c0cbdc'), 11)
        x, y = P2(cam, (XP[4] + 1.5, -R + 1.0, 0))
        callout(img, '실린더', 222, 414, x, y, hx('feae34'), 11)
    # 틀린 열쇠 돌려 보기: 앞 단면 확대경
    if wrong and 5 <= db < 7:
        tip3 = tips[2]
        ce = Cam(*SHOT['end'][:2], fov=SHOT['end'][2] * 0.78)
        fe = end_scene(ce, 0.0, bits, off, dphi=dphi, jamb=False)
        ins = fe.col
        ex, ey = P2(ce, (XC, YS, 0))
        ins = np.roll(np.roll(ins, int(240 - ey + 6), 0), int(135 - ex), 1)
        x3, y3 = P2(cam, (XP[2], YS, 0))
        magnifier(img, ins, 135, 332, 60, src_xy=(x3, y3), ring=hx('ff0044'))
        if a > 0.1 or abs(dphi) > 0.01: redx(img, 135, 332 - 4, 5)
        ptext(img, '안 돌아가요!', 135, 398, hx('ff5a5a'), 15, box=True, center=True)
    cx.tag_xy = (8, 404) if not (wrong and 5 <= db < 7) else (8, 290)
    return img

def cam_lerp(a, b, k):
    return (tuple(lerp(a[0], b[0], k)), tuple(lerp(a[1], b[1], k)), float(lerp(a[2], b[2], k)))

def draw_turn(cx):
    sid = cx.seg['id']; t = cx.t
    db, bi = seg_beat(cx); a = accent(cx)
    off = 0.0; phi = 0.0; show = True
    if db < 4:
        phi = (math.pi / 2) * eo(db, 2.6)
    else:
        phi = (math.pi / 2) * (1 - eo(db - 4, 2.6))
        if db >= 6: off = OFF_OUT * eo(db - 6, 2.2)
    cam = glide_cam(drift(SHOT['end'], t, 0.0, 0.2), drift(SHOT['endw'], t, 0.0, 0.2), cam_k(cx, 1))
    # 빗장 쾅 순간 화면 1칸 흔들림
    fr = end_scene(cam, phi, RIGHT, off)
    bg_dots(fr, t)
    img = fr.col
    # 경계선 원(플러그 둘레) 점선
    cxp, cyp = P2(cam, (XC, 0, 0)); r_px = abs(P2(cam, (XC, R, 0))[1] - cyp)
    nseg = 72
    for j in range(nseg):
        if (j + int(t * 6)) % 3 == 0: continue
        a0 = 2 * math.pi * j / nseg; a1 = 2 * math.pi * (j + 1) / nseg
        line2(img, cxp + r_px * math.cos(a0), cyp + r_px * math.sin(a0), cxp + r_px * math.cos(a1), cyp + r_px * math.sin(a1), YEL)
    # 회전 화살표
    if (db < 1.2) or (4 <= db < 5.2):
        sgn = 1 if db < 4 else -1
        rr = r_px + 9
        a_now = -math.pi / 2 - sgn * phi if False else None
        a_start = -math.pi / 2 + (-0.25 if sgn > 0 else 0.25)
        pts = [(cxp + rr * math.cos(a_start - sgn * s), cyp + rr * math.sin(a_start - sgn * s)) for s in np.linspace(0, 1.5, 16)]
        for i in range(len(pts) - 1):
            line2(img, pts[i][0] + 1, pts[i][1] + 1, pts[i + 1][0] + 1, pts[i + 1][1] + 1, INK)
            line2(img, *pts[i], *pts[i + 1], hx('feae34'))
        arrow2(img, *pts[-2], *pts[-1], hx('feae34'), 5, 1)
    # 박 강세
    zs = bolt_zs(phi)
    bx, by = P2(cam, (BOLT_X, (BOLT_Y0 + BOLT_Y1) / 2, zs + 14))
    sx, sy = P2(cam, (XC, YS, 0))
    if bi in (0, 4):
        star(img, bx, by, 3 + 8 * a); burst(img, bx, by, 1 - a, n=10, r0=8, r1=22)
        star(img, sx, sy, 2 + 5 * a)
    elif a > 0.1:
        if bi == 6 or bi == 7:
            star(img, sx, sy, 2 + 5 * a, hx('ff5a3c'))
        else:
            lx, ly = P2(cam, (27.2, -LEV * math.cos(lever_ang(phi)), -LEV * math.sin(lever_ang(phi))))
            star(img, lx, ly, 2 + 5 * a)
    # 이름표
    if db >= 1.5:
        callout(img, '빗장', bx + 4, by + 46, bx - 6, by + 4, YEL, 11)
        lx, ly = P2(cam, (27.2, -LEV * 0.55 * math.cos(lever_ang(phi)), -LEV * 0.55 * math.sin(lever_ang(phi))))
        callout(img, '캠', lx - 40, ly + 30, lx, ly, hx('c0cbdc'), 11)
        jx, jy = P2(cam, (36, 10, DOOR_Z + 9))
        ptext(img, '문틀', jx, jy, WHT, 11, box=True, center=True, border=hx('b55088'))
    if 0.0 <= db < 4:
        dx, dy = P2(cam, (XC, YS + LD * 0.5, 0))
        callout(img, '윗핀은 남고', dx + 52, dy - 26, dx + 10, dy, hx('86c8f0'), 11)
    if db >= 6.2:
        dx, dy = P2(cam, (XC, YS, 0))
        redx(img, dx, dy, 4)
    cx.tag_xy = (8, 372) if db >= 1.5 else (8, 400)
    return img

def draw_twist(cx):
    t = cx.t; db, bi = seg_beat(cx); a = accent(cx)
    # 박마다 경계선을 따라 두 부품이 벌어졌다 닫힘(경계선 = 틈)
    f = db - math.floor(db)
    sep = 1.6 * math.sin(math.pi * min(1.0, f * 1.6)) if int(db) % 2 == 0 else 0.0
    sh = SHOT['twist']; cam = Cam(*drift(sh, t)[:2], fov=sh[2])
    tips = pin_tips(RIGHT, 0.0)
    ms = [m.xf(T(0, sep, 0)) for m in housing_side()]
    pm, dtops = pins_meshes(tips, 0.0)
    pm2 = []
    for m in pm:
        if m.oid >= 70: pm2.append(m.xf(T(0, sep, 0)))
        else: pm2.append(m)
    ms += list(plug_side(0.0)) + pm2 + key_xf(RIGHT, 0.0, 0.0)
    fr = rend(ms, cam)
    for (i, top) in dtops:
        spring_lines_off(fr, i, top + sep, sep)
    bg_dots(fr, t)
    img = fr.col
    xa, ya = P2(cam, (-1.0, YS, 0)); xb, _ = P2(cam, (LP, YS, 0))
    dashed_h(img, xa, xb, ya + 0.0, YEL, t)
    if sep > 0.2:
        for x in (XP[0] - 3, XP[4] + 3):
            px, py = P2(cam, (x, YS + sep / 2, 3.6))
            arrow2(img, px, py - 2, px, py - 14, WHT, 4, 1); arrow2(img, px, py + 4, px, py + 14, WHT, 4, 1)
    if a > 0.1:
        for i in range(5):
            x, y = P2(cam, (XP[i], YS, RP)); star(img, x, y, 1 + 4 * a)
    hx_, hy_ = P2(cam, (XP[2], 12.5, 0)); kx, ky = P2(cam, (XP[2], -2.0, 0))
    ptext(img, '몸통', 40, hy_ - 20, hx('feae34'), 11, box=True, center=True)
    ptext(img, '실린더', 40, ky + 16, hx('fee761'), 11, box=True, center=True)
    cx.tag_xy = None
    return img

def spring_lines_off(fr, i, ytop_driver, sep, coils=7):
    a = np.array([XP[i], ytop_driver, 0.0]); b = np.array([XP[i], YCT + sep, 0.0])
    n = 90; tt = np.linspace(0, 1, n); ang = tt * 2 * math.pi * coils
    P = a[None] * (1 - tt[:, None]) + b[None] * tt[:, None]
    P[:, 0] += 1.15 * np.cos(ang); P[:, 2] += 1.15 * np.sin(ang)
    for j in range(n - 1):
        line3(fr, P[j], P[j + 1], hx('c0cbdc') if math.sin(ang[j]) > 0 else hx('5a6988'))

# ---------- 디지털 도어락 ----------
_DG = {}
def digital_static():
    if 'd' not in _DG:
        ms = []
        # 바깥 키패드(왼쪽): 앞판 + 버튼 12개
        ms.append(box(26, 64, 10, 'pad', oid=500).xf(T(-18, 0, -5)))
        ms.append(box(20, 8, 1.2, 'chip', oid=501).xf(T(-18, 23, 0.6)))
        # 안쪽 몸체(오른쪽): 앞을 잘라낸 상자
        ms.append(box(40, 64, 14, 'alu', clip=((0, 0, 1), 0.0), cap='dark', oid=510).xf(T(18, 0, -1)))
        ms.append(box(36, 44, 1.2, 'pcb', oid=511).xf(T(16, 8, -6.6)))
        ms.append(box(9, 9, 2.0, 'chip', oid=512).xf(T(10, 16, -5.2)))
        for i in range(4):
            ms.append(box(1.0, 1.0, 1.2, 'steel', oid=513).xf(T(5.0 + 2.6 * i, 21.5, -5.6)))
        _DG['d'] = ms
    return _DG['d']

def digital_scene(cam, pressed, ok, mot_ang, bolt_off):
    ms = list(digital_static())
    lay = [(0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (2, 1), (0, 2), (1, 2), (2, 2), (0, 3), (1, 3), (2, 3)]
    for k, (i, j) in enumerate(lay):
        on = k in pressed
        ms.append(box(5.0, 5.0, 1.6 if not on else 0.8, 'btnon' if on else 'btn', oid=520 + k).xf(T(-25 + 7 * i, 12 - 8 * j, 0.8 if not on else 0.4)))
    ms.append(box(4, 3, 1.4, 'led' if ok else 'ledr', oid=540, emit=True).xf(T(22, 16, -5.0)))
    # 모터 + 웜 + 기어
    ms.append(cyl(4.5, 12, 18, 'motor', y0=0, oid=550).xf(chain(T(6, -14, -2.5), Rz(-math.pi / 2))))
    ms.append(cyl(1.6, 7, 10, 'brass', y0=0, oid=551, pattern=lambda Pw, a=mot_ang: (np.floor((Pw[:, 0] * 3 + a * 2) % 2) - 1).astype(int)).xf(chain(T(18, -14, -2.5), Rz(-math.pi / 2))))
    gear = [(6.0 * math.cos(q) * (1 if (k % 2) else 0.86), 6.0 * math.sin(q) * (1 if (k % 2) else 0.86)) for k, q in enumerate(np.linspace(0, 2 * math.pi, 33)[:-1])]
    ms.append(extrude(gear, 2.0, 'brass', oid=552).xf(chain(T(21.5, -21.0, 1.5), Rz(mot_ang * 0.25))))
    ms.append(cyl(1.6, 2.6, 10, 'steel', y0=0, oid=553).xf(chain(T(21.5, -21.0, 1.2), Rx(math.pi / 2))))
    # 빗장(래치): 오른쪽으로 튀어나옴, 기어가 당김
    ms.append(box(22, 7, 6, 'bolt', oid=560).xf(T(33 - bolt_off, -24, -2.5)))
    ms.append(box(3, 70, 30, 'jamb', oid=561).xf(T(46, 0, -8)))
    return rend(ms, cam)

def draw_digital(cx):
    t = cx.t; db, bi = seg_beat(cx); a = accent(cx)
    code = [0, 4, 8, 6]
    pressed = set()
    if db < 1:
        n = int(db * 4) + 1
        pressed = {code[min(3, n - 1)]}
    ok = db >= 1.25
    mot = 0.0 if db < 2 else (db - 2) * 30.0
    bolt_off = 0.0 if db < 2 else 9.0 * eo((db - 2), 2.4)
    sh = SHOT['dig']; cam = Cam(*drift(sh, t, 0.4, 0.3)[:2], fov=sh[2])
    fr = digital_scene(cam, pressed, ok, mot, bolt_off)
    bg_dots(fr, t)
    img = fr.col
    # 전선: 키패드 → 칩 → 모터, 신호 점이 흐름
    kp = P2(cam, (-5, 4, 0)); ch = P2(cam, (10, 16, -4)); mo = P2(cam, (10, -14, 2))
    for (p0, p1, act) in ((kp, ch, 0.9 <= db < 2.0), (ch, mo, 1.5 <= db < 2.6)):
        line2(img, p0[0], p0[1] + 1, p1[0], p1[1] + 1, INK)
        line2(img, *p0, *p1, hx('3e8948') if not act else hx('63c74d'))
        if act: chevrons(img, p0[0], p0[1], p1[0], p1[1], t, hx('fee761'), gap=8, size=3)
    # 박 강세
    if bi == 0:
        bx, by = P2(cam, (-25 + 7 * 0, 12, 1.6)); star(img, bx, by, 2 + 5 * a)
    elif bi == 1:
        star(img, ch[0], ch[1], 3 + 6 * a)
    elif bi == 2:
        bx, by = P2(cam, (44 - bolt_off, -24, 1)); star(img, bx, by, 3 + 8 * a); burst(img, bx, by, 1 - a, n=10, r0=6, r1=18)
    elif a > 0.1:
        bx, by = P2(cam, (21.5, -21.5, 0)); star(img, bx, by, 2 + 5 * a)
    if db >= 2:
        bx, by = P2(cam, (44 - bolt_off, -24, 1))
        arrow2(img, bx + 18, by - 12, bx + 2, by - 12, WHT, 4, 1)
    # 이름표
    x, y = P2(cam, (-18, -16, 0)); ptext(img, '번호판', x, y + 34, hx('2ce8f5'), 11, box=True, center=True)
    callout(img, '제어 칩', ch[0] + 24, ch[1] - 30, ch[0], ch[1], hx('63c74d'), 11)
    callout(img, '모터', mo[0] - 6, mo[1] + 44, mo[0], mo[1], hx('c0cbdc'), 11)
    x, y = P2(cam, (36 - bolt_off, -24, 1))
    callout(img, '빗장', x + 10, y + 40, x, y, YEL, 11)
    cx.tag_xy = None
    return img

def draw_count(cx):
    t = cx.t; db, bi = seg_beat(cx); a = accent(cx)
    # 박마다 다른 열쇠(무작위 홈) → 핀이 뛰어오름. 마지막 박은 맞는 열쇠.
    combos = [[0, 3, 5, 1, 4], [5, 2, 0, 4, 1], [3, 5, 2, 0, 0], RIGHT]
    k = min(3, int(db))
    bits = combos[k]
    # 박 시작에 열쇠가 살짝 빠졌다 다시 꽂힘
    f = db - k
    off = -3.96 * (1 - eo(f * 3.0, 2.0)) if f < 0.34 else 0.0
    sh = SHOT['side']; cam = Cam(*drift(sh, t)[:2], fov=sh[2])
    flash = [k == 3 and f > 0.3] * 5
    fr, tips = side_scene(cam, bits, off, 0.0, flash=flash)
    bg_dots(fr, t)
    img = fr.col
    shear_marks(img, cam, tips, t)
    for i in range(5):
        x, y = P2(cam, (XP[i], YS, RP + 0.2))
        okp = abs(gap_y(tips, i) - YS) < 0.05
        if okp: check(img, x, y - 30)
        else: redx(img, x, y - 30, 3)
        if a > 0.15: star(img, x, y, 1 + 4 * a, hx('63c74d') if okp else hx('ff5a3c'))
    # 계수기
    n = int(1 + (7775) * min(1.0, cx.u / (cx.seg_len * 0.74)))
    s = f'{n:,} / 7,776' if k < 3 else '딱 1개!'
    ptext(img, s, 135, 410, hx('fee761') if k < 3 else hx('63c74d'), 15, box=True, center=True)
    cx.tag_xy = None
    return img

def draw3(cx):
    sid = cx.seg['id']
    if sid == 'real': return draw_real(cx)
    if sid.startswith('wrong') or sid.startswith('right'): return draw_side(cx)
    if sid.startswith('turn'): return draw_turn(cx)
    if sid == 'twist': return draw_twist(cx)
    if sid == 'digital': return draw_digital(cx)
    return draw_count(cx)
