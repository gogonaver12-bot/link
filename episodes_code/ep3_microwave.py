"""전자레인지 편(2세대, 3D 도트). 가정용 전자레인지 절개도. 단위 1 = 1cm, 실제 비율(근사):
  바깥 48 x 28 x 36cm(23L급), 조리실 29 x 19 x 29cm (Vollmer 2004: 20대 조사 28~35 x 27~33 x 17~21cm, 예 29x29x19)
  도파관 WR-340 안쪽 8.6 x 4.3cm, 마그네트론(양극 지름 4.8cm, 냉각핀 9.6cm 사각), 회전 유리 접시 지름 25cm
  2.45GHz → 파장 12.2cm, 정지파 뜨거운 곳 간격 = 반 파장 6.1cm, 문 구멍 약 1mm, 물 침투 깊이 약 1.4cm
비트: beats/s-microwave 72bpm 12마디(박 0.833초). CYCLE_BEATS=2: 전기장 한 번 왕복 = 2박(반 주기 = 1박, 박마다 방향 반전).
느린 화면: 2박(1.667초) / (1/2.45GHz = 0.408ns) = 약 41억 배 → '1/41억 속도'."""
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
REAL_PERIOD = 1 / 2.45e9
CYCLE_BEATS = 2
NEXT_TEXT = '다음 원리: 지퍼는 어떻게 맞물릴까?'
BPM = 72
SLOW = f'1/{round(CYCLE_BEATS * 60 / BPM / REAL_PERIOD / 1e8)}억 속도'   # 2박 ÷ 0.408ns
FPS = 30

TC = {'mag': (200, 90, 40), 'wg': (90, 110, 150), 'box': (70, 110, 170), 'tt': (30, 120, 200),
      'wave': (20, 150, 190), 'mol': (200, 50, 60), 'stand': (200, 150, 20), 'door': (90, 96, 120), 'heat': (200, 70, 40)}
SEGMENTS = [
    dict(id='real', bars=1, label='실제 속도', sub='2.45GHz · 전자레인지 절개도',
         caps=[(0, '1초에 24.5억 번', '물을 흔든다', '2.45 billion wiggles a second'),
               (2, '그런데 가운데는', '왜 차가울까?', 'So why is the middle cold?')]),
    dict(id='parts', bars=1, label='구조', sub='모서리를 잘라 본 모습 · 실제 비율',
         caps=[(0, '핵심 부품 넷', '전파·길·상자·접시', 'Magnetron, guide, box, turntable')],
         tags=[(0, 1, '마그네트론|MAGNETRON', TC['mag']), (1, 2, '도파관|WAVEGUIDE', TC['wg']),
               (2, 3, '금속 상자|METAL CAVITY', TC['box']), (3, 4, '회전 접시|TURNTABLE', TC['tt'])]),
    dict(id='wave', bars=1, label=SLOW, sub='2.45GHz를 느리게 · 한 박 = 반 주기',
         caps=[(0, '마그네트론이', '2.45GHz 전파 발사', 'The magnetron makes 2.45 GHz'),
               (2, '도파관을 따라', '상자 안으로 쏙', 'The waveguide carries it in')],
         tags=[(0, 2, '1 발사|MAGNETRON', TC['mag']), (2, 4, '2 도파관|WAVEGUIDE', TC['wave'])]),
    dict(id='flip', bars=2, label=SLOW, sub='음식 속 물 분자 확대',
         caps=[(0, '물 분자는 한쪽 -,', '한쪽 + 인 막대', 'Water molecules are polar'),
               (3, '전기장이 뒤집히면', '분자도 휙 돈다', 'They flip with the field'),
               (6, '반전! 공명이 아니라', '흔들어 비비는 열', 'Twist: not resonance, friction')],
         tags=[(0, 3, '극성 분자|POLAR WATER', TC['mol']), (3, 6, '방향 반전|FLIP', TC['wave']),
               (6, 8, '유전 가열|DIELECTRIC HEATING', TC['heat'])]),
    dict(id='stand', bars=2, label='접시 멈추면?', sub='초콜릿 실험 · 벽에 튕긴 전파가 겹침',
         caps=[(0, '튕긴 전파가 겹쳐', '멈춘 물결이 된다', 'Reflections: a standing wave'),
               (4, '6cm마다 뜨겁고', '그 사이는 차갑다', 'Hot spots ~6.1 cm apart')],
         tags=[(0, 4, '정지파|STANDING WAVE', TC['stand']), (4, 8, '반 파장 6.1cm|HALF WAVELENGTH', TC['stand'])]),
    dict(id='turn', bars=1, label='회전 접시', sub='뜨거운 곳은 그대로, 음식이 돈다',
         caps=[(0, '그래서 접시가 돈다', '뜨거운 곳 골고루', 'The turntable evens it out')],
         tags=[(0, 4, '회전 접시|TURNTABLE', TC['tt'])]),
    dict(id='door', bars=1, label='문 그물망', sub='문을 옆에서 자른 모습',
         caps=[(0, '문 구멍은 약 1mm', '12cm 전파는 막힘', '1 mm holes block 12 cm waves'),
               (2, '빛은 아주 작아서', '통과! 안이 보인다', 'Light is tiny: it passes')],
         tags=[(0, 4, '금속 그물|METAL MESH', TC['door'])]),
    dict(id='core', bars=2, label='가운데는?', sub='밥 한 공기 단면 · 온도',
         caps=[(0, '전파는 겉', '약 1.4cm까지만', 'Penetrates ~1.4 cm (water)'),
               (3, '가운데는 열이', '번져 와야 데워짐', 'The middle waits for conduction'),
               (6, '그래서 저어 주고', '3분 기다리기!', 'Stir, then stand 3 min')],
         tags=[(0, 3, '침투 깊이|PENETRATION', TC['wave']), (3, 6, '열전도|CONDUCTION', TC['heat']),
               (6, 8, '저어 주기|STIR & STAND', TC['heat'])]),
    dict(id='end', bars=1, label='원리 #18', sub='집 속 · 비트 머신'),
]
# 소리 성격: 마그네트론 '웅'(buzz) + 분자 '틱' + 접시 '딸깍' + 문에 튕김 '퍽' + 지글(hiss). 저음은 박 위에만(사이클 2박: 위상 0, 0.5 = 박)
SFX = {
    'real': [(0.0, 'buzz', 1.0), (0.0, 'click', 0.7), (0.25, 'tick', 0.4), (0.5, 'buzz', 0.8), (0.75, 'tick', 0.4)],
    'parts': [(0.0, 'click', 0.8), (0.0, 'tick', 0.6), (0.5, 'click', 0.8), (0.5, 'tick', 0.6)],
    'wave': [(0.0, 'buzz', 0.9), (0.25, 'tick', 0.5), (0.5, 'buzz', 0.8), (0.75, 'tick', 0.5)],
    'flip': [(0.0, 'tick', 1.0), (0.0, 'buzz', 0.4), (0.12, 'tick', 0.5), (0.5, 'tick', 1.0), (0.5, 'buzz', 0.4), (0.62, 'tick', 0.5)],
    'stand': [(0.0, 'clunk', 0.5), (0.0, 'tick', 0.7), (0.5, 'tick', 0.9), (0.5, 'hiss', 0.4)],
    'turn': [(0.0, 'click', 1.0), (0.5, 'click', 1.0), (0.25, 'tick', 0.4), (0.75, 'tick', 0.4)],
    'door': [(0.0, 'hit', 0.55), (0.0, 'tick', 0.6), (0.5, 'hit', 0.45), (0.5, 'tick', 0.6)],
    'core': [(0.0, 'hiss', 0.7), (0.0, 'tick', 0.5), (0.5, 'hiss', 0.6), (0.5, 'tick', 0.5)],
    'end': [(0.0, 'click', 0.6), (0.5, 'click', 0.6), (0.75, 'tick', 0.5)],
}

# =====================================================================
# 재료
# =====================================================================
M = dict(MATS)
M.update({
    'case':  ramp('101016', '181425', '262b44', '3a4466', '5a6988', '8b9bb4'),   # 검은 몸체
    'trimc': ramp('262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff'),   # 은색 테
    'cav':   ramp('3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'e8eef6', 'ffffff'),   # 조리실 안쪽(밝은 회색 도장)
    'capm':  ramp('5a3a3a', 'a07860', 'e8d2b0', 'e8b796', 'fbf3e2', 'ffffff'),   # 금속판 단면(크림)
    'mesh':  ramp('08080c', '101016', '181425', '262b44', '3a4466', '5a6988'),   # 문 금속 그물
    'glass': ramp('124e89', '2f6db8', '0099db', '86c8f0', 'b4dcff', 'ffffff'),
    'bowl':  ramp('3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'e8eef6', 'ffffff'),
    'rice':  ramp('733e39', 'b86f50', 'e4a672', 'ead4aa', 'f2e4c8', 'ffffff'),
    'ricec': ramp('733e39', 'b86f50', 'e4a672', 'ead4aa', 'f2e4c8', 'ffffff'),
    'leaf':  ramp('0a2010', '193c3e', '265c42', '3e8948', '63c74d', 'a8f0a0'),
    'choc':  ramp('181425', '3e2731', '5a3a3a', '733e39', '8b5a4a', 'b86f50'),
    'mica':  ramp('3e2731', '733e39', 'b86f50', 'c28569', 'e4a672', 'ead4aa'),
    'ferr':  ramp('0c0c12', '16161e', '22232c', '30323e', '444756', '6c7080'),
    'lam':   ramp('14181f', '20252f', '30363f', '444b58', '5e6676', '8c95a6'),
    'disp':  ramp('0a2010', '12381a', '1c5a28', '2a823a', '63c74d', 'a8f0a0'),
    'wood':  ramp('100c10', '1a120e', '2c1e18', '3e2731', '4a3030', '5a3a3a'),
    'tilew': ramp('0e1326', '141b34', '1a2442', '222e54', '2a3860', '3a4466'),
    'cathode': ramp('5a1000', 'a02a00', 'e05a08', 'ff9420', 'ffd060', 'fffbe0'),
})
M['_shiny'] = set(MATS['_shiny']) | {'trimc', 'glass', 'bowl', 'cav'}
BG = hx('070a16')
INKC = INK

# =====================================================================
# 치수(cm)
# =====================================================================
CX0, CX1, CY0, CY1, CZ0, CZ1 = -22.0, 7.0, 4.0, 23.0, -15.0, 14.5    # 조리실 안쪽 29 x 19 x 29.5
WT = 0.6                                                              # 조리실 벽 두께
EX0, EX1, EY0, EY1, EZ0, EZ1 = -24.0, 24.0, 1.0, 28.0, -18.0, 18.0     # 바깥(발 1cm 위)
DOORZ0, DOORX1 = 14.5, 8.5
WIN = (-19.0, 3.0, 7.5, 20.5)                                         # 문 창 x0, x1, y0, y1
WGZ0, WGZ1 = -4.8, 3.8                                                # 도파관 안쪽 z(8.6cm)
WGX0, WGX1 = CX1 + WT, CX1 + WT + 4.3                                 # 도파관 안쪽 x(4.3cm)
WGY0, WGY1 = 7.0, 21.0
PORT = (15.5, 21.0)                                                   # 오른쪽 벽 구멍 y
MZ, MY = -0.5, 11.0                                                   # 마그네트론 축(z, y)
TCX, TCZ = -7.5, -0.5                                                 # 회전 접시 중심
GLY = 5.1                                                             # 유리 접시 윗면
HW = 6.1                                                              # 반 파장
LAM = 12.2
XS0 = TCX - 1.5 * HW                                                  # 뜨거운 곳 x 기준(-16.65)
ZS = -0.5                                                             # 세로 단면 z
U = 0.1
SCL = Sc(U)
LIGHT2 = np.array([0.35, 0.75, 0.55]); LIGHT2 = LIGHT2 / np.linalg.norm(LIGHT2)
LIGHTL = np.array([-0.55, 0.7, 0.45]); LIGHTL = LIGHTL / np.linalg.norm(LIGHTL)

def eo(f, p=2.2):
    f = min(1.0, max(0.0, f)); return 1 - (1 - f) ** p
def sm(f):
    f = min(1.0, max(0.0, f)); return f * f * (3 - 2 * f)

CLIPS = {'diag': [((0.70710678, 0.0, 0.70710678), 1.5 * U)],
         'zsec': [((0.0, 0.0, 1.0), ZS * U)],
         'front': [((0.0, 0.0, 1.0), 7.0 * U)],
         'xsec': [((-1.0, 0.0, 0.0), 7.5 * U)]}
CLIPG = {'diag': {'shell'}, 'zsec': {'shell', 'wg', 'mag', 'tt', 'food'}, 'front': {'shell'}, 'xsec': {'shell', 'wg'}}

def bx(x0, x1, y0, y1, z0, z1, mat, **kw):
    return box(x1 - x0, y1 - y0, z1 - z0, mat, **kw).xf(T((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))

# ---------- 무늬 ----------
def tiles_wall(Pw):
    x = Pw[:, 0] / U; y = Pw[:, 1] / U
    g = (np.abs(((x / 10) + 0.5) % 1 - 0.5) < 0.04) | (np.abs(((y / 10) + 0.5) % 1 - 0.5) < 0.04)
    return np.where(g, -2, -1)
def wood_pat(Pw):
    z = Pw[:, 2] / U; x = Pw[:, 0] / U
    g = (np.abs(((z / 6) + 0.5) % 1 - 0.5) < 0.05) | (np.sin(x * 0.9 + np.floor(z / 6) * 2.1) > 0.92)
    return np.where(g, -1, 0)
def mesh_pat(Pw):
    x = Pw[:, 0] / U; y = Pw[:, 1] / U
    d = (((x + 30) % 0.9) < 0.45) & (((y + 30) % 0.9) < 0.45)
    return np.where(d, 1, -1)
def vent_pat(Pw):
    x = Pw[:, 0] / U; z = Pw[:, 2] / U
    v = (x > 10) & (x < 21) & (z > -15) & (z < -3) & (((z + 30) % 1.4) < 0.55)
    return np.where(v, -2, 0)
def choc_pat(Pw):
    x = Pw[:, 0] / U
    g = np.abs(((x - XS0) / 3.05 + 0.5) % 1 - 0.5) < 0.06
    return np.where(g, -1, 0)

# =====================================================================
# 정적 모양
# =====================================================================
_ST = {}
def grp(meshes, g, cfg):
    if g in CLIPG[cfg]:
        for m in meshes:
            m.clip = CLIPS[cfg]
            if m.cap is None: m.cap = 'capm'
    return meshes

def shell_meshes():
    ms = []
    # 몸체 판(검정)
    t = 0.8
    ms += [bx(EX0, EX1, EY1 - t, EY1, EZ0, DOORZ0, 'case', oid=20, pattern=vent_pat),
           bx(EX0, EX0 + t, EY0, EY1, EZ0, DOORZ0, 'case', oid=21), bx(EX1 - t, EX1, EY0, EY1, EZ0, DOORZ0, 'case', oid=21),
           bx(EX0, EX1, EY0, EY1, EZ0, EZ0 + t, 'case', oid=22)]
    # 조리실 벽(밝은 회색)
    ms += [bx(CX0 - WT, CX1 + WT, CY0 - WT, CY0, CZ0 - WT, CZ1, 'cav', oid=60),           # 바닥
           bx(CX0 - WT, CX1 + WT, CY1, CY1 + WT, CZ0 - WT, CZ1, 'cav', oid=61),           # 천장
           bx(CX0 - WT, CX0, CY0, CY1, CZ0 - WT, CZ1, 'cav', oid=62),                     # 왼쪽
           bx(CX0, CX1, CY0, CY1, CZ0 - WT, CZ0, 'cav', oid=63)]                          # 뒤
    # 오른쪽 벽: 도파관 구멍
    ms += [bx(CX1, CX1 + WT, CY0, PORT[0], CZ0 - WT, CZ1, 'cav', oid=64), bx(CX1, CX1 + WT, PORT[1], CY1, CZ0 - WT, CZ1, 'cav', oid=64),
           bx(CX1, CX1 + WT, PORT[0], PORT[1], CZ0 - WT, WGZ0, 'cav', oid=64), bx(CX1, CX1 + WT, PORT[0], PORT[1], WGZ1, CZ1, 'cav', oid=64)]
    # 앞 테(조리실 입구 → 몸체)
    ms += [bx(EX0, DOORX1, CY1 + WT, EY1, DOORZ0 - 0.8, DOORZ0, 'case', oid=23), bx(EX0, DOORX1, EY0, CY0 - WT, DOORZ0 - 0.8, DOORZ0, 'case', oid=23)]
    # 문: 테 + 그물 창 + 안쪽 판
    x0, x1, y0, y1 = WIN
    ms += [bx(EX0, DOORX1, EY0, y0, DOORZ0, EZ1, 'case', oid=30), bx(EX0, DOORX1, y1, EY1, DOORZ0, EZ1, 'case', oid=30),
           bx(EX0, x0, y0, y1, DOORZ0, EZ1, 'case', oid=30), bx(x1, DOORX1, y0, y1, DOORZ0, EZ1, 'case', oid=30)]
    ms.append(bx(x0, x1, y0, y1, 15.9, 16.1, 'mesh', oid=31, pattern=mesh_pat, outline=False))
    ms.append(bx(x0, x1, y0, y1, 14.55, 14.8, 'glass', oid=32, outline=False))
    ms.append(bx(x0 - 0.6, x1 + 0.6, y0 - 0.6, y0, EZ1 - 0.25, EZ1 + 0.05, 'trimc', oid=33))
    ms.append(bx(x0 - 0.6, x1 + 0.6, y1, y1 + 0.6, EZ1 - 0.25, EZ1 + 0.05, 'trimc', oid=33))
    # 조작판
    ms.append(bx(DOORX1, EX1, EY0, EY1, 17.0, EZ1, 'case', oid=40))
    ms.append(bx(DOORX1 + 2.5, EX1 - 2.5, 22.0, 25.0, EZ1, EZ1 + 0.1, 'disp', emit=True, oid=41, outline=False))
    for i in range(3):
        for j in range(3):
            ms.append(bx(DOORX1 + 3 + i * 3.8, DOORX1 + 5.6 + i * 3.8, 15.5 - j * 3.2, 17.5 - j * 3.2, EZ1, EZ1 + 0.3, 'trimc', oid=42))
    ms.append(bx(DOORX1 + 3, EX1 - 3, 3.0, 5.5, EZ1, EZ1 + 0.4, 'trimc', oid=43))
    return ms

def wg_meshes():
    t = 0.25
    ms = [bx(WGX1, WGX1 + t, WGY0 - t, WGY1 + t, WGZ0 - t, WGZ1 + t, 'alu', oid=140),
          bx(WGX0, WGX1, WGY0 - t, WGY0, WGZ0 - t, WGZ1 + t, 'alu', oid=141),
          bx(WGX0, WGX1, WGY1, WGY1 + t, WGZ0 - t, WGZ1 + t, 'alu', oid=141),
          bx(WGX0, WGX1, WGY0, WGY1, WGZ0 - t, WGZ0, 'alu', oid=142),
          bx(WGX0, WGX1, WGY0, WGY1, WGZ1, WGZ1 + t, 'alu', oid=142)]
    # 운모(마이카) 덮개: 구멍 안쪽
    ms.append(bx(CX1 - 0.12, CX1, PORT[0], PORT[1], WGZ0, WGZ1, 'mica', oid=143))
    return ms

def mag_meshes():
    ms = []
    ax = lambda m, x0: m.xf(chain(T(x0, MY, MZ), Rz(-math.pi / 2)))   # y축 lathe → +x 축
    # 안테나(도파관 안으로, -x 방향): y축 lathe를 Rz(+π/2)로 눕힘
    ms.append(lathe([(0.0, 0.0), (0.45, 0.0), (0.45, 2.0), (0.9, 2.3), (0.9, 2.9), (0.0, 3.1)], 12, 'alu2', oid=100).xf(
        chain(T(WGX1 + 0.25, MY, MZ), Rz(math.pi / 2))))
    xa = WGX1 + 0.25
    ms.append(bx(xa, xa + 0.3, MY - 4.9, MY + 4.9, MZ - 4.9, MZ + 4.9, 'steel', oid=101))            # 부착판
    ms.append(ax(tube(3.6, 1.5, 1.3, 20, 'ferr', y0=0.0, oid=102), xa + 0.3))                         # 자석 1
    ms.append(ax(tube(2.4, 1.85, 3.6, 20, 'copper', y0=0.0, oid=103), xa + 1.6))                      # 양극
    ms.append(ax(cyl(0.32, 3.6, 8, 'cathode', y0=0.0, oid=104, emit=True, outline=False), xa + 1.6))  # 음극(필라멘트)
    for i in range(6):   # 냉각핀: 간격을 넓혀 도트에서 줄무늬로 보이게
        ms.append(bx(xa + 1.75 + i * 0.66, xa + 1.93 + i * 0.66, MY - 4.8, MY + 4.8, MZ - 4.8, MZ + 4.8, 'alu2', oid=105))
    ms.append(ax(tube(3.6, 1.5, 1.3, 20, 'ferr', y0=0.0, oid=106), xa + 5.2))                         # 자석 2
    ms.append(bx(xa + 0.3, xa + 6.8, MY + 4.9, MY + 5.2, MZ - 4.0, MZ + 4.0, 'steel', oid=107))        # 요크 위
    ms.append(bx(xa + 0.3, xa + 6.8, MY - 5.2, MY - 4.9, MZ - 4.0, MZ + 4.0, 'steel', oid=107))        # 요크 아래
    ms.append(bx(xa + 6.5, xa + 6.8, MY - 5.2, MY + 5.2, MZ - 4.0, MZ + 4.0, 'steel', oid=107))        # 요크 옆
    ms.append(bx(xa + 6.8, xa + 10.4, MY - 3.4, MY + 3.4, MZ - 3.0, MZ + 3.0, 'steel', oid=108))       # 필터 상자
    for dz in (-1.2, 1.2):
        ms.append(bx(xa + 10.4, xa + 11.0, MY + 0.8, MY + 1.6, MZ + dz - 0.4, MZ + dz + 0.4, 'brass', oid=109))
    return ms

def other_meshes():
    """마그네트론 말고 칸 안 부품(고압 변압기, 콘덴서, 팬), 조리대, 벽."""
    ms = []
    ms.append(bx(12.5, 21.5, EY0 + 0.8, 9.8, -16.2, -9.0, 'lam', oid=190))
    ms.append(bx(13.5, 20.5, EY0 + 1.6, 9.0, -9.0, -8.0, 'copper', oid=191))
    ms.append(bx(13.5, 20.5, EY0 + 1.6, 9.0, -17.2, -16.2, 'copper', oid=191))
    ms.append(cyl(2.0, 9.0, 14, 'alu', oid=192).xf(chain(T(18.0, 4.0, 8.5), Rx(math.pi / 2))))
    ms.append(cyl(4.5, 0.6, 16, 'black', oid=193).xf(chain(T(16.5, 20.0, -16.6), Rx(math.pi / 2))))
    ms.append(cyl(0.9, 1.0, 10, 'steel', oid=194).xf(chain(T(16.5, 20.0, -16.0), Rx(math.pi / 2))))
    ms.append(bx(EX0, EX1, EY0, EY0 + 0.8, EZ0, EZ1, 'case', oid=25))   # 바닥판(안 자름: 부품이 올라앉음)
    # 발
    for x in (EX0 + 3, EX1 - 3):
        for z in (EZ0 + 3, EZ1 - 3):
            ms.append(cyl(1.2, 1.0, 10, 'black', y0=0.0, oid=24).xf(T(x, 0, z)))
    # 조리대 + 타일 벽
    ms.append(bx(-60, 60, -4.0, 0.0, -30, 30, 'wood', oid=900, pattern=wood_pat, outline=False))
    ms.append(bx(-60, 60, -4.0, 70.0, -31, -30, 'tilew', oid=901, pattern=tiles_wall, outline=False))
    return ms

def tt_meshes():
    ms = [tube(8.0, 7.2, 0.5, 24, 'black', y0=CY0, oid=160).xf(T(TCX, 0, TCZ))]
    for k in range(3):
        a = k * 2 * math.pi / 3
        ms.append(cyl(0.6, 0.5, 8, 'black', oid=161).xf(chain(T(TCX + 7.6 * math.cos(a), CY0 + 0.45, TCZ + 7.6 * math.sin(a)), Rx(math.pi / 2))))
    ms.append(cyl(1.0, 0.8, 8, 'black', y0=CY0, oid=162).xf(T(TCX, 0, TCZ)))
    ms.append(lathe([(0.0, 4.6), (12.0, 4.6), (12.5, 4.9), (12.5, 5.4), (12.1, 5.4), (11.7, GLY), (0.0, GLY)], 32, 'glass', oid=163).xf(T(TCX, 0, TCZ)))
    return ms

BOWL = [(0.0, 0.0), (3.6, 0.0), (3.6, 0.6), (3.9, 0.8), (5.2, 2.5), (6.0, 4.6), (6.2, 6.5), (5.8, 6.6), (5.55, 4.6), (4.75, 2.5), (3.4, 1.2), (0.0, 1.0)]
RICE = [(0.0, 1.05), (3.38, 1.25), (4.7, 2.55), (5.5, 4.6), (5.66, 6.1), (4.6, 6.9), (2.6, 7.5), (0.0, 7.7)]
RICE_EDGES = np.array([(RICE[i], RICE[i + 1]) for i in range(len(RICE) - 1)], float)   # 축(r=0) 선은 경계 아님

def food_meshes(cfg, th, rice=True):
    """밥그릇(+밥+고명)을 접시 중심에서 th만큼 돌려서."""
    key = ('food', rice)
    if key not in _ST:
        bw = lathe(BOWL, 28, 'bowl', oid=170, pattern=None)
        rc = lathe(RICE, 28, 'rice', oid=171)
        lf = bx(2.4, 3.6, 7.0, 7.7, -0.6, 0.6, 'leaf', oid=172)
        lf2 = bx(-2.0, -1.2, 7.25, 7.75, 1.5, 2.3, 'red', oid=173)
        _ST[key] = [bw, rc, lf, lf2] if rice else [bw]
    out = []
    Mx = chain(T(TCX, GLY, TCZ), Ry(th))
    for m in _ST[key]:
        mm = m.xf(Mx)
        if m.oid == 170: mm.pattern = bowl_band
        if 'food' in CLIPG[cfg]:
            mm.clip = CLIPS[cfg]; mm.cap = 'ricec' if m.oid == 171 else 'capm'
        out.append(mm)
    return out

def bowl_band(Pw):
    y = Pw[:, 1] / U - GLY
    return np.where((y > 5.0) & (y < 5.6), -3, 0)

def static(cfg):
    if cfg in _ST: return _ST[cfg]
    ms = grp(shell_meshes(), 'shell', cfg) + grp(wg_meshes(), 'wg', cfg) + grp(mag_meshes(), 'mag', cfg) + other_meshes()
    ms += grp(tt_meshes(), 'tt', cfg)
    if cfg == 'xsec':
        ms = [m for m in ms if not (160 <= (m.oid or 0) < 170)]
    _ST[cfg] = [m.xf(SCL) for m in ms]
    return _ST[cfg]

def choc_meshes():
    return [bx(XS0 - 1.6, XS0 + 3 * HW + 1.6, GLY, GLY + 0.9, TCZ - 2.0, TCZ + 2.0, 'choc', oid=180, pattern=choc_pat)]

# =====================================================================
# 카메라·렌더
# =====================================================================
def oshot(target, yaw, elev, ppu, lift=0):
    half = 240.0 / (ppu * 10.0)
    y, e = math.radians(yaw), math.radians(elev)
    dv = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    fov = 2 * math.degrees(math.atan(half / 40.0))
    tg = np.asarray(target, float) * U
    if lift:
        f = -dv; r = np.cross(f, (0.0, 1.0, 0.0)); r /= np.linalg.norm(r); up = np.cross(r, f)
        tg = tg - up * (lift / (ppu * 10.0))
    return (tuple(tg + dv * 40.0), tuple(tg), fov)
EL = 14.4775
SHOT = {
    'iso':   oshot((0.0, 14.0, 0.0), 45, 30, 4.2, lift=-44),
    'isoc':  oshot((2.0, 13.0, 0.0), 45, 30, 4.5, lift=-40),
    'mag':   oshot((5.0, 14.0, ZS), 0, EL, 6.5, lift=-68),
    'flip':  oshot((-1.0, 14.0, ZS), 0, EL, 4.5, lift=-106),
    'stand': oshot((-4.0, 12.0, 0.0), 0, 30, 6.0, lift=-56),
    'turn':  oshot((-7.5, 8.0, -0.5), 45, 30, 7.0, lift=-48),
    'door':  oshot((-7.5, 14.0, 15.0), -90, EL, 9.0, lift=-58),
    'core':  oshot((TCX, GLY + 4.0, TCZ), 0, EL, 12.0, lift=-52),
}
PART_T = [(15.0, 11.0, -0.5), (9.8, 15.0, -0.5), (-7.5, 16.0, -4.0), (-7.5, 6.0, -0.5)]
def drift(sh, t, ax=0.5, ay=0.35):
    e, tg, fv = sh
    o = np.array([ax * math.sin(t * 0.8), ay * math.sin(t * 0.6 + 1.0), 0.0]) * U
    return (tuple(np.asarray(e) + o), tuple(np.asarray(tg) + o), fv)
def cam_lerp(a, b, k):
    return (tuple(lerp(a[0], b[0], k)), tuple(lerp(a[1], b[1], k)), float(lerp(a[2], b[2], k)))
def camof(sh): return Cam(sh[0], sh[1], fov=sh[2])
def rend(ms, cam, light=LIGHT2): return render(ms, cam, M, bg=BG, light=light)
def P2(cam, p):
    s, _ = cam.proj(np.asarray(p, float) * U); return float(s[0]), float(s[1])
def pts(fr, P, col, size=1, depth=True): points(fr, np.asarray(P, float) * U, col, size, depth)

def scene(cfg, cam, th=0.0, light=LIGHT2, food=True, choc=False):
    ms = list(static(cfg))
    if food: ms += [m.xf(SCL) for m in food_meshes(cfg, th)]
    if choc: ms += [m.xf(SCL) for m in choc_meshes()]
    return rend(ms, cam, light)

# =====================================================================
# 2D 도구(270 해상도)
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
    img[max(0, py - 2):py + 3, max(0, px - 2):px + 3] = INK
    img[max(0, py - 1):py + 2, max(0, px - 1):px + 2] = col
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

def ring(img, x, y, r, col, dash=0, a0=0.0, a1=2 * math.pi, mask=None, thick=1):
    """원호(박 강세 전파 고리)."""
    H, W = img.shape[:2]
    n = max(8, int(abs(a1 - a0) * r * 1.5))
    for i in range(n + 1):
        if dash and (i // dash) % 2: continue
        a = a0 + (a1 - a0) * i / n
        for tk in range(thick):
            xx = int(round(x + (r + tk) * math.cos(a))); yy = int(round(y + (r + tk) * math.sin(a)))
            if 0 <= xx < W and 0 <= yy < H and (mask is None or mask[yy, xx]): img[yy, xx] = col

def polyline(img, P, col, ink=True, w=1):
    P = [(float(a), float(b)) for a, b in P]
    for i in range(len(P) - 1):
        if ink:
            line2(img, P[i][0] + 1, P[i][1] + 1, P[i + 1][0] + 1, P[i + 1][1] + 1, INK)
        for o in range(w):
            line2(img, P[i][0], P[i][1] + o, P[i + 1][0], P[i + 1][1] + o, col)

def thick_arrow(img, x0, y0, x1, y1, col, head=5):
    for o in ((1, 1), (0, 0)):
        arrow2(img, x0 + o[0], y0 + o[1], x1 + o[0], y1 + o[1], INK if o[0] else col, head, 3)

def outline_obj(img, fr, oids, col):
    m = np.isin(fr.oid, oids)
    e = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
    img[e] = col
    e2 = np.roll(e, 1, 0) | np.roll(e, 1, 1)
    img[e2 & ~m] = INK

def bg_dots(fr, t):
    H, W = fr.col.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    o = int(t * 12)
    m = (fr.oid == 0) & (((xx + o) % 14) == 0) & (((yy + o // 2) % 14) == 0)
    fr.col[m] = hx('1c2442')

def accent(cx): return math.exp(-cx.beat_since / 0.09)
def seg_bi(cx): return int(round((cx.u - cx.beat_since) / cx.beat))
def is_loop(cx): return cx.fi / FPS >= cx.ep.dur - cx.beat - 1e-6

def theta(cx):
    """접시 각도: 영상 전체에서 정확히 3바퀴(40초에 약 4.5rpm, 실제 5~6rpm 근처) → 끝과 처음이 같은 각도."""
    T_ = cx.fi / FPS
    th = 2 * math.pi * 3 * T_ / cx.ep.dur
    if cx.seg['id'] == 'turn':
        nb = cx.u / cx.beat; k = math.floor(nb + 1e-9); f = nb - k
        th += 2 * math.pi * (k + eo(f / 0.35, 2.5)) / 4
    return th

HEAT = np.array([hx(h) for h in ('124e89', '0099db', '63c74d', 'fee761', 'feae34', 'f77622', 'e43b44')])
def heat_col(h):
    h = np.clip(np.asarray(h, float), 0, 0.999) * (len(HEAT) - 1)
    i = np.floor(h).astype(int); return HEAT[i]

def hotspot(x, z):
    return (np.cos(math.pi * (x - XS0) / HW) ** 2) * (np.cos(math.pi * (z - TCZ) / HW) ** 2)

WCOL_P, WCOL_N = hx('2ce8f5'), hx('b55088')

# =====================================================================
# 1. 실제 속도
# =====================================================================
def shimmer(fr, T_, n=260, amp=1.0, bs=0.0):
    """실제 속도의 전파: 너무 빨라 반짝이는 점으로만 보임(프레임마다 새로)."""
    seed = int(T_ * FPS * 7.3) + 11
    n = int(40 + n * math.exp(-bs / 0.16))      # 박 직후 몰렸다가 잦아듦
    i = np.arange(n)
    x = CX0 + 1 + hash01(i, seed) * (CX1 - CX0 - 2)
    y = CY0 + 1 + hash01(i, seed + 1) * (CY1 - CY0 - 2)
    z = CZ0 + 1 + hash01(i, seed + 2) * (CZ1 - CZ0 - 2)
    keep = (x + z) * 0.7071 > 1.6       # 잘라낸 모서리 안쪽(보이는 곳)만
    keep |= hash01(i, seed + 3) < 0.35 * amp
    P = np.stack([x, y, z], 1)[keep]
    cols = np.where((hash01(np.arange(len(P)), seed + 4) > 0.5)[:, None], WCOL_P[None], hx('86c8f0')[None])
    pts(fr, P, cols, 1)

def steam(img, cam, T_, k=1.0):
    for i in range(7):
        ph = (T_ * 0.7 + i / 7) % 1.0
        x0, y0 = P2(cam, (TCX + 3.5 * math.sin(i * 2.1), GLY + 7.6, TCZ + 3.5 * math.cos(i * 2.1)))
        x = x0 + 3 * math.sin(ph * 6 + i); y = y0 - ph * 34 * k
        col = WHT if ph < 0.5 else hx('8b9bb4')
        if ph < 0.85:
            img[int(y):int(y) + 2, int(x):int(x) + 2] = col

def port_xy(cam):
    return P2(cam, (CX1, (PORT[0] + PORT[1]) / 2, (WGZ0 + WGZ1) / 2))

def draw_real(cx):
    T_ = cx.fi / FPS; th = theta(cx); a = accent(cx)
    sh = SHOT['iso']
    cam = camof(drift(sh, T_, 0.6, 0.4))
    fr = scene('diag', cam, th)
    bg_dots(fr, T_)
    img = fr.col
    shimmer(fr, T_, bs=cx.beat_since)
    steam(img, cam, T_)
    # 박마다: 도파관 구멍에서 전파 고리가 퍼짐(이 편의 박 강세)
    px, py = port_xy(cam)
    k = min(1.0, cx.beat_since / (cx.beat * 0.7))
    for j, rr in enumerate((6 + 46 * eo(k, 1.6), 6 + 30 * eo(k, 1.6))):
        if k < 1: ring(img, px, py, rr, WCOL_P if j == 0 else hx('86c8f0'), dash=3, a0=math.pi * 0.55, a1=math.pi * 1.45)
    if a > 0.25: star(img, px, py, 2 + 5 * a, hx('2ce8f5'))
    # 실제 속도 계수기: 지금까지 흔든 횟수
    u = cx.u
    ptext(img, f'{u * 24.5:.1f}억 번', 62, 168, hx('2ce8f5'), 15, box_=True, center=True, border=hx('124e89'))
    ptext(img, f'{u:.2f}초', 214, 168, hx('fee761'), 15, box_=True, center=True, border=hx('a8780e'))
    cx.tag_xy = None
    return img

# =====================================================================
# 2. 구조
# =====================================================================
PARTS = [([100, 101, 102, 103, 104, 105, 106, 107, 108, 109], '마그네트론'), ([140, 141, 142, 143], '도파관'),
         ([60, 61, 62, 63, 64], '금속 상자'), ([160, 161, 162, 163], '회전 접시')]
def draw_parts(cx):
    T_ = cx.fi / FPS; th = theta(cx); a = accent(cx); bi = min(3, seg_bi(cx))
    f = (cx.u - bi * cx.beat) / cx.beat
    # 카메라는 박마다 툭 옮기지 않고 부품을 따라 계속 흐름: i박 가운데에 i번 부품, 한 구간 = 1박(0.83초)
    tg = path_smooth(PART_T, cx.u / cx.beat - 0.5, w=1.0)
    sh = oshot(tuple(tg), 45, 30, 4.5, lift=-40)
    cam = camof(drift(sh, T_, 0.4, 0.3))
    fr = scene('diag', cam, th)
    bg_dots(fr, T_)
    img = fr.col
    oids, name = PARTS[bi]
    outline_obj(img, fr, oids, WHT if a > 0.5 else hx('fee761'))
    ys, xs = np.nonzero(np.isin(fr.oid, oids))
    if len(xs):
        px, py = int(np.median(xs)), int(np.median(ys))
        tx = 70 if px > 135 else 200
        callout(img, name, tx, 186 - (3 if a > 0.6 else 0), px, py, hx('fee761'), 15)
        if a > 0.25: star(img, px, py, 2 + 5 * a)
    cx.tag_xy = (8, 384)
    return img

# =====================================================================
# 3. 마그네트론 → 도파관
# =====================================================================
def wave_path():
    """안테나 → 도파관 위로 → 구멍(왼쪽)으로. (점들, 누적 길이)"""
    P = [(WGX0 + 2.15, MY), (WGX0 + 2.15, PORT[0] + 2.7), (CX1, PORT[0] + 2.7)]
    return P

def magnetron_inset(cx, R=34):
    """마그네트론 가로 단면(축 방향에서): 8칸 양극 + 음극 + 도는 전자 바퀴살."""
    S = 2 * R + 6
    im = np.zeros((S, S, 3)); im[:] = hx('0e1222')
    c = S / 2; yy, xx = np.mgrid[0:S, 0:S]; d = np.hypot(xx - c, yy - c); an = np.arctan2(yy - c, xx - c)
    ra = R * 0.62
    anode = (d > ra) & (d < R * 0.98)
    vane = ((an * 8 / (2 * math.pi)) % 1.0 < 0.5)
    slot = (d > ra) & (d < R * 0.82) & vane
    hole = np.hypot(xx - c - (R * 0.82) * np.cos(np.floor(an * 8 / (2 * math.pi)) * 2 * math.pi / 8 + math.pi / 8),
                    yy - c - (R * 0.82) * np.sin(np.floor(an * 8 / (2 * math.pi)) * 2 * math.pi / 8 + math.pi / 8)) < R * 0.13
    im[anode] = hx('c45a22'); im[anode & (d > R * 0.9)] = hx('8e3a14')
    im[slot | (hole & anode)] = hx('0e1222')
    im[d < R * 0.16] = hx('ffd060'); im[d < R * 0.09] = hx('fffbe0')
    # 전자 바퀴살 4개: 박마다 1/8 바퀴 '툭' 돈다(실제는 1초에 수억 번)
    nb = cx.u / cx.beat; k = math.floor(nb + 1e-9); f = nb - k
    rot = (k + eo(f / 0.3, 2.0)) * (2 * math.pi / 8)
    for s in range(4):
        base = rot + s * math.pi / 2
        for j in range(16):
            rr = R * 0.18 + (ra - R * 0.2) * j / 15
            aa = base + 0.55 * j / 15
            for dd in (-1, 0, 1):
                x = int(round(c + rr * math.cos(aa + dd * 0.06))); y = int(round(c + rr * math.sin(aa + dd * 0.06)))
                if 0 <= x < S and 0 <= y < S: im[y, x] = hx('fee761') if dd == 0 else hx('f77622')
    return im

def draw_wave(cx):
    T_ = cx.fi / FPS; a = accent(cx); bi = min(3, seg_bi(cx))
    cam = camof(drift(SHOT['mag'], T_, 0.3, 0.2))
    fr = scene('zsec', cam, theta(cx))
    bg_dots(fr, T_)
    img = fr.col
    mt = cx.mt
    # 도파관 속 파동: 안테나에서 위로 → 구멍에서 왼쪽으로(가로 띠 = 전기장, 하늘색 +, 자주 -)
    lam_g = 17.3     # WR-340 관내 파장(계산: 12.24/sqrt(1-(12.24/17.27)^2))
    x0g, x1g = WGX0 + 0.3, WGX1 - 0.3
    for yv in np.arange(MY + 1.0, WGY1 - 0.2, 0.25):
        s = yv - MY
        v = math.cos(2 * math.pi * (s / lam_g - mt))
        if abs(v) < 0.45: continue
        A = P2(cam, (x0g, yv, ZS)); B = P2(cam, (x1g, yv, ZS))
        col = WCOL_P if v > 0 else WCOL_N
        line2(img, A[0], A[1], B[0], B[1], col if abs(v) > 0.8 else col * 0.7)
    # 구멍에서 상자 안으로 퍼지는 물결(파장 12.2cm)
    pcx, pcy = P2(cam, (CX1, (PORT[0] + PORT[1]) / 2, ZS))
    ppc = abs(P2(cam, (1.0, 0, 0))[0] - P2(cam, (0.0, 0, 0))[0])
    mask = np.zeros(img.shape[:2], bool)
    xl, yt = P2(cam, (CX0, CY1, ZS)); xr, yb = P2(cam, (CX1, CY0, ZS))
    mask[int(yt) + 1:int(yb), max(0, int(xl) + 1):int(xr)] = True
    for n in range(6):
        rcm = ((n + (mt * 2) % 1.0) * LAM / 2)
        sign = 1 if (n + int(mt * 2)) % 2 == 0 else -1
        r = rcm * ppc
        if 2 < r < 200:
            ring(img, pcx, pcy, r, WCOL_P if sign > 0 else WCOL_N, a0=math.pi * 0.6, a1=math.pi * 1.4, mask=mask, thick=2 if sign > 0 else 1)
    # 마그네트론 속 전자(세로 단면): 음극 둘레를 도는 점
    xa = WGX1 + 0.25
    for i in range(18):
        ph = (mt * 2 + i / 18) % 1.0
        xx = xa + 1.7 + 3.4 * ((i * 0.37) % 1.0)
        yy = MY + 1.2 * math.sin(2 * math.pi * ph)
        pts(fr, [(xx, yy, ZS - 0.05)], hx('fee761'), 1, depth=False)
    # 박 강세: 안테나 끝 번쩍 + 새 물결
    ax_, ay_ = P2(cam, (WGX0 + 1.2, MY, ZS))
    if a > 0.2: star(img, ax_, ay_, 2 + 5 * a, hx('2ce8f5'))
    if bi >= 2 and a > 0.2: star(img, pcx, pcy, 2 + 4 * a)
    # 이름표·확대경
    mx, my_ = P2(cam, (WGX1 + 3.5, MY + 4.0, ZS))
    magnifier(img, magnetron_inset(cx), 60, 196, 34, src_xy=(int(mx), int(my_)))
    ptext(img, '전자가 빙글', 60, 236, hx('fee761'), 11, box_=True, center=True)
    gx, gy = P2(cam, (WGX1, 18.0, ZS))
    callout(img, '도파관', 214, 180, gx, gy, hx('c0cbdc') if bi < 2 else hx('fee761'), 12)
    callout(img, '안테나', 150, 382, ax_, ay_ + 3, hx('fee761') if bi < 2 else hx('c0cbdc'), 12)
    cx.tag_xy = (8, 392)
    return img

# =====================================================================
# 4. 물 분자 뒤집기(확대경)
# =====================================================================
def field_sign(cx):
    """전기장 방향: 박마다 뒤집힘(+1 = 위)."""
    b = int(round((cx.t - cx.beat_since) / cx.beat))
    return 1 if b % 2 == 0 else -1

def mol(img, x, y, ang, s=1.0, charges=False):
    """물 분자: O(빨강) + H 둘(흰색), 104.5도. ang = 쌍극자(O→H 가운데) 방향."""
    H, W = img.shape[:2]
    L = 7 * s; ro, rh = 4.6 * s, 3.0 * s
    def disc(cx_, cy_, r, col, hl):
        x0, x1 = int(cx_ - r - 1), int(cx_ + r + 2); y0, y1 = int(cy_ - r - 1), int(cy_ + r + 2)
        for yy in range(max(0, y0), min(H, y1)):
            for xx in range(max(0, x0), min(W, x1)):
                d = math.hypot(xx - cx_, yy - cy_)
                if d <= r + 0.9: img[yy, xx] = INK
        for yy in range(max(0, y0), min(H, y1)):
            for xx in range(max(0, x0), min(W, x1)):
                d = math.hypot(xx - cx_, yy - cy_)
                if d <= r - 0.2:
                    img[yy, xx] = hl if math.hypot(xx - (cx_ - r * 0.35), yy - (cy_ - r * 0.35)) < r * 0.45 else col
    hs = []
    for sg in (-1, 1):
        aa = ang + sg * math.radians(104.5 / 2)
        hs.append((x + L * math.cos(aa), y + L * math.sin(aa)))
    for (hxp, hyp) in hs: line2(img, x, y, hxp, hyp, hx('c0cbdc'))
    for (hxp, hyp) in hs: disc(hxp, hyp, rh, hx('e8eef6'), WHT)
    disc(x, y, ro, hx('e43b44'), hx('f6757a'))
    if charges:
        ox, oy = x - (ro + 4) * math.cos(ang), y - (ro + 4) * math.sin(ang)
        line2(img, ox - 2, oy, ox + 2, oy, hx('2ce8f5'))
        hxm, hym = (hs[0][0] + hs[1][0]) / 2 + 6 * math.cos(ang), (hs[0][1] + hs[1][1]) / 2 + 6 * math.sin(ang)
        line2(img, hxm - 2, hym, hxm + 2, hym, hx('fee761')); line2(img, hxm, hym - 2, hxm, hym + 2, hx('fee761'))

def mol_inset(cx, R):
    S = 2 * R + 6
    im = np.zeros((S, S, 3)); im[:] = hx('141b34')
    sg = field_sign(cx); a = accent(cx)
    k = cx.beat_since
    # 배경 전기장 화살표(박마다 방향 반전)
    for xg in range(8, S, 16):
        y0, y1 = (S - 10, 10) if sg > 0 else (10, S - 10)
        col = hx('3a4466') if a < 0.5 else hx('5a6988')
        arrow2(im, xg, y0, xg, y1, col, head=4)
    # 분자: 전기장 따라 쌍극자가 돌아감(늦게 따라가며 이웃과 부딪힘)
    tgt = -math.pi / 2 if sg > 0 else math.pi / 2
    prev = -tgt
    nb = cx.u / cx.beat; db = math.floor(nb + 1e-9)
    for i in range(9):
        gx = (i % 3 - 1) * 30 + S / 2 + 4 * math.sin(i * 1.7)
        gy = (i // 3 - 1) * 30 + S / 2 + 4 * math.cos(i * 2.3)
        lag = 0.05 + 0.05 * hash01(i, 5)
        f = 1 - math.exp(-k / lag) if cx.seg['id'] == 'flip' else 1.0
        wob = 0.25 * math.sin(cx.t * 17 + i * 2.0) * math.exp(-k / 0.25)
        ang = prev + (tgt - prev) * f * (1 if i % 2 else 1) + wob + 0.15 * (hash01(i, 9) - 0.5)
        # 돌아가는 방향을 분자마다 다르게(시계/반시계)
        if i % 2: ang = prev - ((prev - tgt) % (2 * math.pi)) * f + wob
        jx = 1.5 * math.sin(cx.t * 23 + i) * math.exp(-k / 0.2)
        mol(im, gx + jx, gy, ang, 1.45, charges=(i == 4))
        # 비비는 열: 박 직후 분자 사이에 빨간 불티
        if k < 0.25 and db >= 2:
            for j in range(3):
                sx = gx + 11 * math.cos(i + j * 2.1 + k * 8); sy = gy + 11 * math.sin(i + j * 2.1 + k * 8)
                if 0 <= int(sx) < S and 0 <= int(sy) < S: im[int(sy), int(sx)] = hx('f77622') if j % 2 else hx('fee761')
    return im

def draw_flip(cx):
    T_ = cx.fi / FPS; a = accent(cx)
    cam = camof(drift(SHOT['flip'], T_, 0.3, 0.2))
    fr = scene('zsec', cam, theta(cx))
    bg_dots(fr, T_)
    img = fr.col
    sg = field_sign(cx)
    # 조리실 안 전기장 화살표(박마다 뒤집힘)
    for xv in np.arange(CX0 + 2.5, CX1 - 1, 4.0):
        if TCX - 7 < xv < TCX + 7: continue
        y0, y1 = (CY0 + 3, CY1 - 3) if sg > 0 else (CY1 - 3, CY0 + 3)
        A = P2(cam, (xv, y0, ZS)); B = P2(cam, (xv, y1, ZS))
        thick_arrow(img, A[0], A[1], B[0], B[1], WCOL_P if a < 0.5 else WHT, head=4)
    # 확대경(밥 단면 → 분자)
    sx, sy = P2(cam, (TCX + 2.0, GLY + 5.0, ZS))
    R = 62
    magnifier(img, mol_inset(cx, R), 135, 228, R, src_xy=(int(sx), int(sy)))
    lab = '전기장 ↑' if sg > 0 else '전기장 ↓'
    ptext(img, lab, 230, 166 - (3 if a > 0.6 else 0), WCOL_P, 12, box_=True, center=True, border=hx('124e89'))
    ptext(img, '물 분자', 40, 166, hx('f6757a'), 12, box_=True, center=True, border=hx('a22633'))
    if a > 0.25:
        star(img, 135 + 50, 228 - 50, 2 + 5 * a)
    cx.tag_xy = (8, 392)
    return img

# =====================================================================
# 5. 정지파(초콜릿 실험)
# =====================================================================
def draw_stand(cx):
    T_ = cx.fi / FPS; a = accent(cx); bi = seg_bi(cx)
    cam = camof(drift(SHOT['stand'], T_, 0.3, 0.2))
    fr = scene('front', cam, 0.0, food=False, choc=True)
    bg_dots(fr, T_)
    img = fr.col
    spots = [XS0 + k * HW for k in range(4)]
    nb = cx.u / cx.beat
    # 녹은 자국: 박마다 하나씩(1마디), 2마디는 박마다 반짝
    ys, xs = np.nonzero(fr.oid == 180)
    if len(xs):
        Pw = fr.P[ys, xs] / U
        top = Pw[:, 1] > GLY + 0.85
        for kk, xs_ in enumerate(spots):
            if nb < kk: continue
            grow = eo((nb - kk) / 0.4, 2.0)
            d = np.hypot(Pw[:, 0] - xs_, (Pw[:, 2] - TCZ) * 1.0)
            m = top & (d < 1.6 * grow)
            img[ys[m], xs[m]] = hx('b86f50')
            m2 = top & (d < 0.8 * grow)
            img[ys[m2], xs[m2]] = hx('e4a672')
    # 정지파: 마디(움직이지 않는 점) 사이에서 박마다 위아래 뒤집힘
    k = math.floor(nb + 1e-9); f = nb - k
    amp_t = math.cos(math.pi * nb)   # 박에서 최대, 사이엔 쉬지 않고 진동(실제 정지파)
    base = 14.0; A = 3.4
    P = []; Pe1 = []; Pe2 = []
    for xv in np.linspace(XS0 - HW / 2, XS0 + 3.5 * HW, 120):
        s = math.cos(math.pi * (xv - XS0) / HW)
        P.append(P2(cam, (xv, base + A * s * amp_t, TCZ))); Pe1.append(P2(cam, (xv, base + A * abs(s), TCZ))); Pe2.append(P2(cam, (xv, base - A * abs(s), TCZ)))
    for i in range(0, len(Pe1) - 1, 3):
        line2(img, Pe1[i][0], Pe1[i][1], Pe1[i + 1][0], Pe1[i + 1][1], hx('5a6988'))
        line2(img, Pe2[i][0], Pe2[i][1], Pe2[i + 1][0], Pe2[i + 1][1], hx('5a6988'))
    polyline(img, P, WCOL_P if a < 0.5 else WHT, w=2)
    for kk, xs_ in enumerate(spots):
        X, Yt = P2(cam, (xs_, base - A, TCZ)); _, Yb = P2(cam, (xs_, GLY + 1.0, TCZ))
        line2(img, X, Yt, X, Yb, hx('fee761') if nb >= kk else hx('3a4466'), dash=2)
        if bi == kk and a > 0.25 and nb < 4: star(img, X, Yb, 2 + 5 * a, hx('f77622'))
    # 마디(차가운 곳) 표시
    for kk in range(3):
        X, Y = P2(cam, (XS0 + (kk + 0.5) * HW, base, TCZ))
        img[int(Y) - 1:int(Y) + 2, int(X) - 1:int(X) + 2] = hx('124e89')
    if nb >= 4:
        # 자: 두 자국 사이 6.1cm
        X1, Y1 = P2(cam, (spots[1], GLY + 0.9, TCZ + 2.6)); X2, _ = P2(cam, (spots[2], GLY + 0.9, TCZ + 2.6))
        yy = int(Y1) + 10
        line2(img, X1, yy, X2, yy, WHT); line2(img, X1, yy - 3, X1, yy + 3, WHT); line2(img, X2, yy - 3, X2, yy + 3, WHT)
        ptext(img, '6.1cm', (X1 + X2) / 2, yy + 6, hx('fee761'), 12, box_=True, center=True)
        ptext(img, '12.2cm ÷ 2', 135, 176, WHT, 12, box_=True, center=True, border=hx('a8780e'))
        if a > 0.25:
            for xs_ in spots:
                X, Yb = P2(cam, (xs_, GLY + 1.0, TCZ)); star(img, X, Yb - 2, 1 + 3 * a, hx('f77622'))
    else:
        ptext(img, '초콜릿', 135, 176, hx('e4a672'), 12, box_=True, center=True, border=hx('733e39'))
    # 뜨거운/차가운 이름(첫 마디 끝)
    if 2 <= nb < 4:
        X, Y = P2(cam, (spots[0], base + A, TCZ)); ptext(img, '뜨거움', X, Y - 18, hx('f77622'), 11, box_=True, center=True)
        X, Y = P2(cam, (XS0 + 1.5 * HW, base + 0.5, TCZ)); ptext(img, '차가움', X, Y - 20, hx('0099db'), 11, box_=True, center=True)
    cx.tag_xy = (8, 392)
    return img

# =====================================================================
# 6. 회전 접시
# =====================================================================
def rice_heat_overlay(img, fr, cx, th_now, th0, scale=1.4):
    ys, xs = np.nonzero(fr.oid == 171)
    if len(xs) == 0: return
    keep = fr.col[ys, xs].sum(1) > 90          # 외곽선은 그대로
    ys, xs = ys[keep], xs[keep]
    Pw = fr.P[ys, xs] / U
    dx, dz = Pw[:, 0] - TCX, Pw[:, 2] - TCZ
    r = np.hypot(dx, dz); phi = np.arctan2(dz, dx)
    psi = phi + th_now                         # 그릇 기준 각도(Ry 회전: 세계각 = 기준각 - 회전각)
    acc = np.zeros(len(xs))
    n = 16
    for j in range(n):
        al = th0 + (th_now - th0) * (j + 0.5) / n
        acc += hotspot(TCX + r * np.cos(psi - al), TCZ + r * np.sin(psi - al))
    h = np.clip(acc / n * scale, 0, 1)
    sh = (fr.col[ys, xs].sum(1) / 3.0)
    c = heat_col(h) * (0.75 + 0.25 * np.clip(sh / 230.0, 0, 1))[:, None]
    img[ys, xs] = c

def draw_turn(cx):
    T_ = cx.fi / FPS; a = accent(cx)
    th = theta(cx)
    th0 = 2 * math.pi * 2 * (cx.seg['t0']) / cx.ep.dur
    cam = camof(drift(SHOT['turn'], T_, 0.3, 0.2))
    fr = scene('diag', cam, th)
    bg_dots(fr, T_)
    img = fr.col
    # 바닥(접시 면)의 뜨거운 곳: 오븐에 고정, 박마다 맥박
    for i in range(-3, 4):
        for j in range(-3, 4):
            x = XS0 + i * HW; z = TCZ + j * HW
            if not (CX0 + 1 < x < CX1 - 1 and CZ0 + 1 < z < CZ1 - 1): continue
            if (x - TCX) ** 2 + (z - TCZ) ** 2 > 12.3 ** 2: continue
            X, Y = P2(cam, (x, GLY + 0.05, z))
            r = 3 + 3 * a
            ring(img, X, Y, r, hx('f77622') if a > 0.3 else hx('be4a2f'), dash=0, mask=(fr.oid == 163) | (fr.oid == 160))
            img[int(Y) - 1:int(Y) + 1, int(X) - 1:int(X) + 2] = hx('feae34')
    rice_heat_overlay(img, fr, cx, th, th0)
    steam(img, cam, T_, 1.3)
    gx, gy = P2(cam, (TCX + 12.5, GLY, TCZ + 0.0))
    if a > 0.25: star(img, gx, gy, 2 + 5 * a)
    ptext(img, '빨강 = 뜨거운 곳', 70, 168, hx('f77622'), 11, box_=True, center=True)
    ptext(img, '한 박에 1/4바퀴', 205, 168, hx('c0cbdc'), 11, box_=True, center=True)
    cx.tag_xy = (8, 392)
    return img

# =====================================================================
# 7. 문 그물망
# =====================================================================
def mesh_inset(cx, R):
    S = 2 * R + 6
    im = np.zeros((S, S, 3)); im[:] = hx('3a4466')
    yy, xx = np.mgrid[0:S, 0:S]
    p = 9
    hole = (np.hypot((xx % p) - p / 2, (yy % p) - p / 2) < 3.0)
    im[hole] = hx('0e1222')
    im[(xx % p == 1) & ~hole] = hx('5a6988')
    # 빛 알갱이가 구멍을 통과(반짝)
    for i in range(10):
        ph = (cx.t * 1.5 + i / 10) % 1.0
        hxp = (int(hash01(i, 3) * (S // p)) * p + p // 2); hyp = (int(hash01(i, 4) * (S // p)) * p + p // 2)
        if ph < 0.4:
            im[hyp - 1:hyp + 1, hxp - 1:hxp + 1] = hx('fee761')
    return im

EYE = ["...#####...", ".##.....##.", "#...###...#", "#..#####..#", "#...###...#", ".##.....##.", "...#####..."]
def eye_icon(img, x, y):
    H, W = img.shape[:2]; x = int(x) - 11; y = int(y) - 7
    for j, r in enumerate(EYE):
        for i, ch in enumerate(r):
            for (dx, dy, c_) in ((1, 1, INK), (0, 0, None)):
                xx, yy = x + i * 2 + dx, y + j * 2 + dy
                if ch == '#' and 0 <= xx < W - 1 and 0 <= yy < H - 1:
                    col = c_ if c_ is not None else (hx('2f6db8') if 3 <= i <= 7 and 2 <= j <= 4 else WHT)
                    img[yy:yy + 2, xx:xx + 2] = col
    ptext(img, '밖', x + 11, y + 20, hx('c0cbdc'), 11, box_=False, center=True)

def draw_door(cx):
    T_ = cx.fi / FPS; a = accent(cx); bi = seg_bi(cx)
    cam = camof(drift(SHOT['door'], T_, 0.3, 0.2))
    fr = scene('xsec', cam, 0.0, light=LIGHTL, food=False)
    bg_dots(fr, T_)
    img = fr.col
    nb = cx.u / cx.beat; k = math.floor(nb + 1e-9); f = nb - k
    zm = 16.0
    # 정지파: 그물(금속)이 마디 → 바깥(오른쪽)은 0
    amp_t = math.cos(math.pi * nb)   # 박에서 최대, 사이엔 쉬지 않고 진동(실제 정지파)
    base = 14.0; A = 4.0
    P = []
    for zv in np.linspace(-6.0, zm, 140):
        P.append(P2(cam, (-7.5, base + A * math.sin(2 * math.pi * (zm - zv) / LAM) * amp_t, zv)))
    polyline(img, P, WCOL_P if a < 0.5 else WHT, w=2)
    Q = [P2(cam, (-7.5, base, zv)) for zv in (zm + 0.4, 30.0)]
    for i in range(0, 40, 4):
        x0 = Q[0][0] + (Q[1][0] - Q[0][0]) * i / 40; x1 = Q[0][0] + (Q[1][0] - Q[0][0]) * (i + 2) / 40
        line2(img, x0, Q[0][1], x1, Q[0][1], hx('3a4466'))
    mx, my_ = P2(cam, (-7.5, base, zm))
    if a > 0.2:
        star(img, mx, my_, 2 + 6 * a, hx('2ce8f5'))
        thick_arrow(img, mx - 6, my_ - 12, mx - 22, my_ - 12, WCOL_P, head=4)
    # X 표시(못 나감)
    xx_, yy_ = P2(cam, (-7.5, base, zm + 5.0))
    for o in (-1, 0, 1):
        line2(img, xx_ - 4, yy_ - 4 + o, xx_ + 4, yy_ + 4 + o, INK); line2(img, xx_ - 4, yy_ + 4 + o, xx_ + 4, yy_ - 4 + o, INK)
    line2(img, xx_ - 4, yy_ - 4, xx_ + 4, yy_ + 4, hx('ff0044')); line2(img, xx_ - 4, yy_ + 4, xx_ + 4, yy_ - 4, hx('ff0044'))
    # 빛 알갱이: 안 → 그물 → 눈(통과)
    for i in range(18):
        ph = (T_ * 0.8 + i / 18) % 1.0
        yv = 12.6 + 2.8 * ((i % 3) - 1) * (1 - ph)
        zv = 4.0 + ph * 23.0
        X, Y = P2(cam, (-7.5, yv + (14.0 - yv) * ph * 0, zv))
        if ph < 0.95: img[int(Y):int(Y) + 2, int(X):int(X) + 2] = hx('fee761') if i % 2 else WHT
    # 눈(밖에서 보는 사람)
    ex, ey = P2(cam, (-7.5, 14.0, 27.0))
    eye_icon(img, ex, ey)
    # 파장 자
    z1 = zm - LAM / 4 - LAM; z2 = zm - LAM / 4
    X1, Y1 = P2(cam, (-7.5, base + A + 2.0, z1)); X2, _ = P2(cam, (-7.5, base + A + 2.0, z2))
    line2(img, X1, Y1, X2, Y1, WHT); line2(img, X1, Y1 - 3, X1, Y1 + 3, WHT); line2(img, X2, Y1 - 3, X2, Y1 + 3, WHT)
    ptext(img, '전파 12.2cm', (X1 + X2) / 2, Y1 - 18, WCOL_P, 12, box_=True, center=True, border=hx('124e89'))
    # 확대경: 그물 구멍
    magnifier(img, mesh_inset(cx, 36), 214, 206, 36, src_xy=(int(mx), int(my_ + 20)))
    ptext(img, '구멍 약 1mm', 214, 250, hx('fee761'), 12, box_=True, center=True)
    if bi >= 2:
        ptext(img, '빛 0.0005mm', ex - 20, ey + 40, hx('fee761'), 11, box_=True, center=True)
    cx.tag_xy = (8, 392)
    return img

# =====================================================================
# 8. 가운데는? (밥 단면 온도)
# =====================================================================
def seg_dist(P, E):
    """점들 P(N,2)에서 선분들 E(M,2,2)까지 최소 거리."""
    A = E[:, 0][None]; B = E[:, 1][None]; Pp = P[:, None]
    AB = B - A; t = np.clip(((Pp - A) * AB).sum(-1) / np.maximum((AB * AB).sum(-1), 1e-9), 0, 1)
    Q = A + AB * t[..., None]
    return np.sqrt(((Pp - Q) ** 2).sum(-1)).min(1)

def core_heat(cx):
    nb = cx.u / cx.beat
    if nb < 3: return 1.4, 0.35 + 0.65 * eo(nb / 3), 0.0
    return 1.4 + 0.45 * eo((nb - 3) / 5, 1.5) * 2.2, 1.0, (nb - 3) / 5

def draw_core(cx):
    T_ = cx.fi / FPS; a = accent(cx); bi = seg_bi(cx)
    cam = camof(drift(SHOT['core'], T_, 0.2, 0.15))
    fr = scene('zsec', cam, 0.0)
    bg_dots(fr, T_)
    img = fr.col
    # 단면 픽셀: 시선이 z=ZS 면을 지나는 점이 밥 안이면 단면
    ys, xs = np.nonzero(fr.oid == 171)
    fwd = -cam.R[2]
    if len(xs):
        Pw = fr.P[ys, xs] / U
        t = (Pw[:, 2] - ZS) / fwd[2]
        Q = Pw - fwd[None] * t[:, None]
        r = np.hypot(Q[:, 0] - TCX, Q[:, 2] - TCZ); yl = Q[:, 1] - GLY
        d = seg_dist(np.stack([r, yl], 1), RICE_EDGES)
        # 안쪽 판정: 윗면 아래 & 그릇 안쪽 면 위
        prof = np.array(RICE, float)
        top_r = prof[4:, 0][::-1]; top_y = prof[4:, 1][::-1]
        ytop = np.interp(r, top_r, top_y)
        bot_r = prof[:5, 0]; bot_y = prof[:5, 1]
        ybot = np.interp(r, bot_r, bot_y)
        rin = np.interp(yl, prof[:5, 1], prof[:5, 0])
        ins = (yl < ytop + 0.05) & (yl > ybot - 0.05) & (r < np.maximum(rin, 5.66) + 0.05) & (t > 0.02)
        dpen, inten, cond = core_heat(cx)
        h = inten * np.exp(-d / dpen) * 1.05
        sel = ins
        img[ys[sel], xs[sel]] = heat_col(h[sel])
    # 전파: 위·옆에서 들어와 1~2cm 안에서 사라짐(박마다 한 줄기)
    k = min(1.0, cx.beat_since / (cx.beat * 0.6))
    for (x0, y0, dx, dy) in ((TCX - 1.0, GLY + 13.5, 0, -1), (TCX - 12.0, GLY + 4.5, 1, 0), (TCX + 12.0, GLY + 4.5, -1, 0), (TCX + 3.0, GLY + 13.5, 0, -1)):
        P = []
        for s in np.linspace(0, 8.4, 70):
            depth = s - 6.0                       # 6cm 지나면 음식 겉면 근처
            ampl = 0.9 * (math.exp(-max(0.0, depth) / 1.4) if depth > 0 else 1.0)
            if depth > 3.2: break
            w = ampl * math.sin(2 * math.pi * (s / 3.0 - cx.mt))
            P.append(P2(cam, (x0 + dx * s - dy * w, y0 + dy * s + dx * w, ZS + 0.1)))
        if len(P) > 1: polyline(img, P, WCOL_P if a < 0.5 else WHT, w=1)
    # 자: 겉에서 1.4cm
    yv = GLY + 4.0
    rin = float(np.interp(4.0, [p[1] for p in RICE[:5]], [p[0] for p in RICE[:5]]))
    X1, Y1 = P2(cam, (TCX + rin, yv, ZS)); X2, _ = P2(cam, (TCX + rin - 1.4, yv, ZS))
    line2(img, X1, Y1, X2, Y1, WHT); line2(img, X1, Y1 - 3, X1, Y1 + 3, WHT); line2(img, X2, Y1 - 3, X2, Y1 + 3, WHT)
    ptext(img, '1.4cm', (X1 + X2) / 2 + 22, Y1 + 10, WHT, 12, box_=True, center=True, border=hx('124e89'))
    cxp, cyp = P2(cam, (TCX, GLY + 3.8, ZS))
    hxp, hyp = P2(cam, (TCX - 4.6, GLY + 6.2, ZS))
    callout(img, '겉: 뜨거움', 62, 176, hxp, hyp, hx('f77622'), 12)
    callout(img, '속: 차가움', 205, 176, cxp, cyp, hx('0099db') if bi < 6 else hx('63c74d'), 12)
    if a > 0.25: star(img, hxp, hyp, 2 + 5 * a)
    # 숟가락 젓기(마지막 2박): 박마다 숟가락이 밥을 뒤집음
    if cx.u / cx.beat >= 6:
        f = (cx.u / cx.beat) % 1.0
        ang = -0.6 + 1.2 * eo(f / 0.4, 2.0) * (1 if bi % 2 == 0 else -1) + (0.0 if bi % 2 == 0 else 1.2)
        sx0, sy0 = P2(cam, (TCX + 1.5, GLY + 6.5, ZS + 0.2))
        L = 46
        ex, ey = sx0 + L * math.sin(ang), sy0 - L * math.cos(ang)
        for o in (2, 1, 0, -1):
            line2(img, sx0 + o, sy0, ex + o, ey, INK if o in (2, -1) else hx('c0cbdc'))
        img[int(sy0) - 3:int(sy0) + 3, int(sx0) - 4:int(sx0) + 5] = hx('c0cbdc')
    cx.tag_xy = (8, 392)
    return img

# =====================================================================
# 9. 끝
# =====================================================================
def draw_end(cx):
    T_ = cx.fi / FPS; th = theta(cx); a = accent(cx)
    cam = camof(drift(SHOT['iso'], T_, 0.6, 0.4))
    fr = scene('diag', cam, th)
    bg_dots(fr, T_)
    img = fr.col
    shimmer(fr, T_, n=140, amp=0.6, bs=cx.beat_since)
    steam(img, cam, T_)
    px, py = port_xy(cam)
    k = min(1.0, cx.beat_since / (cx.beat * 0.7))
    if k < 1: ring(img, px, py, 6 + 30 * eo(k, 1.6), hx('86c8f0'), dash=3, a0=math.pi * 0.55, a1=math.pi * 1.45)
    cx.tag_xy = None
    return img

def draw3(cx):
    sid = cx.seg['id']
    if sid == 'real' or is_loop(cx): return draw_real(cx)
    return {'parts': draw_parts, 'wave': draw_wave, 'flip': draw_flip, 'stand': draw_stand, 'turn': draw_turn,
            'door': draw_door, 'core': draw_core, 'end': draw_end}[sid](cx)
