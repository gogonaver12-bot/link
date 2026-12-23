"""시계 편(2세대, 3D 도트). 단위 1 = 1mm.
기계식: 지름 26.4mm 무브먼트(28,800진동/시 = 4Hz 밸런스 = 1초에 8번 똑딱), 스위스 레버 탈진기
  (탈진바퀴 15톱니 클럽 톱니, 팔레트 포크 + 루비 2개, 밸런스 지름 8.8mm 팔 3개, 헤어스프링 13바퀴, 진폭 250°),
  태엽통 → 센터 바퀴 → 3번 → 4번(1분에 1바퀴, 스몰 세컨드) → 탈진바퀴.
쿼츠: 수정 진동자(소리굽쇠, 2×6mm 통) 32,768Hz = 2^15 → 15단 나누기 → 1초에 한 번 펄스 → 라베 스테퍼 모터 반 바퀴 → 초침 6°.
노래: beats/s-watch 92bpm 14마디(36.5초). 실제 속도 구간(첫 장면·쿼츠·비교)은 slow를 박 길이로 계산해 진짜 1초 = 1초."""
import numpy as np, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import *
from PIL import Image, ImageDraw, ImageFont

ENGINE3 = True
SCENE_Y = 120              # 쇼츠 배치: 장면 위 끝(최종 px). 중요한 그림은 원본 y 160~400
REAL_PERIOD = 0.25          # 밸런스 한 번 왕복(4Hz) = 똑·딱 두 번
CYCLE_BEATS = 2             # slow=1이면 왕복 한 번이 2박(똑 = 1박) → 92bpm에서 약 1/5 속도
BPM = 92                    # 노래 beats/s-watch
BEAT = 60 / BPM
SLOW_REAL = REAL_PERIOD / (BEAT * CYCLE_BEATS)   # 왕복 한 번 = 0.25초(진짜 속도)
SLOW_1S = 1.0 / (BEAT * CYCLE_BEATS)             # 한 사이클 = 1초(쿼츠 펄스·비교 화면 효과음이 1초에 맞게)

TC = {'mech': (176, 120, 40), 'esc': (40, 120, 200), 'bal': (200, 70, 60), 'hs': (60, 90, 190),
      'q': (40, 150, 120), 'ic': (110, 80, 190), 'motor': (200, 90, 40)}
SEGMENTS = [
    dict(id='real', bars=1, slow=SLOW_REAL, label='실제 속도', sub='기계식 시계 · 28,800진동/시',
         caps=[(0, '시계는 1초를', '어떻게 알까?', 'How does a watch know a second?')]),
    dict(id='esc', bars=4, slow=1, no_snap=True, sub='탈진기 확대 · 똑 한 번 = 1박',
         caps=[(0, '태엽 힘만 있으면', '바퀴가 한 번에 풀린다', 'A spring alone would spin out'),
               (4, '앵커가 탈진바퀴를', '붙잡았다 놓았다', 'The pallet fork locks and lets go'),
               (8, '밸런스가 지날 때마다', '톱니 반 칸씩 똑!', 'Half a tooth per swing'),
               (12, '1초에 4번 왕복,', '8번 똑딱!', '4 swings = 8 ticks a second')],
         tags=[(0, 4, '탈진바퀴|ESCAPE WHEEL', TC['esc']), (4, 8, '앵커(팔레트 포크)|PALLET FORK', TC['esc']),
               (8, 12, '밸런스 휠|BALANCE WHEEL', TC['bal']), (12, 16, '헤어스프링|HAIRSPRING', TC['hs'])]),
    dict(id='train', bars=2, slow=1, no_snap=True, sub='태엽통에서 탈진기까지',
         caps=[(0, '태엽 → 바퀴 4개 →', '탈진기로 힘이 간다', 'Spring → 4 wheels → escapement'),
               (4, '4번 바퀴는 1분에 1바퀴,', '그 축이 바로 초침', '4th wheel: one turn a minute')],
         tags=[(0, 2, '1 태엽통|BARREL', TC['mech']), (2, 4, '2 센터 바퀴|CENTER WHEEL', TC['mech']),
               (4, 6, '3·4번 바퀴|3RD · 4TH WHEEL', TC['mech']), (6, 8, '탈진바퀴|ESCAPE WHEEL', TC['esc'])]),
    dict(id='quartz', bars=4, slow=SLOW_1S, label='실제 속도', sub='쿼츠 시계 · 수정 진동자',
         caps=[(0, '반전! 쿼츠 시계 속 수정은', '1초에 32,768번 떤다', 'Twist: quartz shakes 32,768×/s'),
               (4, '반으로, 또 반으로…', '15번 나누면 딱 1번', 'Halve it 15 times: 1 per second'),
               (8, '1초마다 전기 한 번,', '모터가 반 바퀴', 'One pulse a second: half a turn'),
               (12, '그래서 쿼츠 초침은', '1초에 한 칸 뚝', 'So the hand jumps once a second')],
         tags=[(0, 4, '수정 진동자|QUARTZ CRYSTAL', TC['q']), (4, 8, '나누기 회로 (반씩 15번)|DIVIDER IC', TC['ic']),
               (8, 12, '코일 + 스테퍼 모터|COIL + STEPPER', TC['motor']), (12, 16, '초침 6°|SECOND HAND', TC['motor'])]),
    dict(id='compare', bars=3, slow=SLOW_1S, label='실제 속도', sub='위 기계식 · 아래 쿼츠',
         caps=[(0, '스르륵 가면 기계식,', '뚝뚝 끊기면 쿼츠', 'Sweep = mechanical, jump = quartz'),
               (4, '기계식은 하루 몇 초,', '쿼츠는 한 달 ±15초', 'Secs a day vs ±15 s a month'),
               (8, '1초는 결국', '떨림을 세는 것', 'A second is counted vibrations')]),
]
SFX = {
    'real': [(0.0, 'tick', 0.7), (0.5, 'tick', 0.5)],
    'esc': [(0.0, 'tick', 1.0), (0.5, 'click', 0.7)],
    'train': [(0.0, 'tick', 0.8), (0.5, 'click', 0.6)],
    'quartz': [(0.0, 'click', 1.0), (0.5, 'tick', 0.25)],
    'compare': [(k / 8, 'tick', 0.3) for k in range(8)] + [(0.0, 'clunk', 0.5)],
}

# =====================================================================
# 재료
# =====================================================================
M = dict(MATS)
M.update({
    'plate': ramp('262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff'),   # 루테늄(짙은 회색) 도금 지판
    'psteel': ramp('262b44', '5a6988', 'c0cbdc', 'dfe6f0', 'ffffff', 'ffffff'),  # 광낸 강철(탈진바퀴)
    'fork':  ramp('181425', '3a4466', '8b9bb4', 'c0cbdc', 'ffffff', 'ffffff'),   # 팔레트 포크
    'gilt':  ramp('733e39', 'd77643', 'feae34', 'fee761', 'ead4aa', 'ffffff'),   # 금도금 바퀴
    'glu':   ramp('3e2731', '733e39', 'c28569', 'e4a672', 'ead4aa', 'ffffff'),   # 글루시듀어 밸런스
    'bsteel': ramp('060c22', '0c1a44', '163070', '2450a0', '4a7cd0', 'a8ccff'),  # 블루 스틸 헤어스프링·나사
    'ruby':  ramp('3a040e', '6e0a1c', 'a8142c', 'dc2a3c', 'ff5a64', 'ffc0c0'),
    'case':  ramp('1a1d26', '343a48', '5a6274', '8a93a6', 'c0c8d6', 'f4f8ff'),
    'strap': ramp('140a06', '24120a', '3a1e10', '552c18', '744026', 'a06040'),
    'pcb':   ramp('06201a', '0c3a2c', '145a40', '1e7a52', '34a06a', '8ce0a8'),
    'blackp': ramp('08080c', '101118', '1a1b24', '262833', '363946', '5a5e70'),
    'quartz': ramp('2a3448', '4e5e78', '7a8ca8', 'a8bcd6', 'd4e4f6', 'ffffff'),
    'coil':  ramp('2e1006', '5a220c', '8e3a14', 'c45a22', 'ec8a3e', 'ffd09a'),
    'coilhot': ramp('5a2a08', '9a4a10', 'd2701e', 'f6a040', 'ffd27a', 'fff6d8'),
    'nred':  ramp('3a0a10', '6e1420', 'a8202c', 'dc3a36', 'ff6a50', 'ffc0a8'),
    'sblue': ramp('0a1840', '12307a', '1c4eb4', '2e76e0', '58a4ff', 'c0e2ff'),
    'dial':  ramp('3a3a44', '6a6a74', '9c9ca4', 'ccccd0', 'ecebe6', 'ffffff'),
    'hand':  ramp('08080c', '14141c', '22222c', '34343e', '5a5a66', 'a0a0b0'),
    'hl':    ramp('124e89', '0099db', '2ce8f5', '86c8f0', 'ffffff', 'ffffff'),   # 강조(하늘색)
    'wall':  ramp('0a0d1e', '10152c', '161d3a', '1e2748', '28335a', '384676'),
    'mat':   ramp('080b18', '0e1326', '141b34', '1a2442', '222e54', '2e3c6a'),
})
M['_shiny'] = set(MATS['_shiny']) | {'case', 'gilt', 'glu', 'psteel', 'quartz', 'coil', 'coilhot', 'ruby'}

# =====================================================================
# 도형 도우미(xy 평면, z가 보는 쪽)
# =====================================================================
def cylz(r, z0, z1, n, mat, **kw):
    """z축 원기둥 z0..z1."""
    return lathe([(r, z0), (r, z1)], n, mat, **kw).xf(Rx(math.pi / 2)) if False else _cylz(r, z0, z1, n, mat, **kw)

def _cylz(r, z0, z1, n, mat, **kw):
    m = lathe([(r, 0.0), (r, 1.0)], n, mat, **kw)
    V = m.V.copy()
    # lathe: y가 축, (x, -z)가 원. → (x, y_circle, z_axis)
    out = np.c_[V[:, 0], -V[:, 2], z0 + V[:, 1] * (z1 - z0)]
    m.V = out
    return m

def tubez(ro, ri, z0, z1, n, mat, **kw):
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    o = np.c_[ro * np.cos(a), ro * np.sin(a)]; i = np.c_[ri * np.cos(a), ri * np.sin(a)]
    return ring(o, i, z0, z1, mat, **kw)

def ring(outer, inner, z0, z1, mat, **kw):
    """같은 개수의 바깥(반시계)·안쪽 점 목록으로 구멍 뚫린 판."""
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

def ext(poly, z0, z1, mat, **kw):
    m = extrude(poly, 1.0, mat, **kw)
    m.V[:, 2] = z0 + (m.V[:, 2] + 0.5) * (z1 - z0)
    return m

def gear_outline(r_root, r_tip, z, phase=0.0, round_tip=True):
    """사이클로이드 비슷한 시계 톱니(둥근 끝)."""
    pts = []
    p = 2 * math.pi / z
    for k in range(z):
        a = phase + k * p
        pts += [(r_root, a), (r_root, a + 0.18 * p), (r_tip - (r_tip - r_root) * 0.35, a + 0.24 * p), (r_tip, a + 0.36 * p),
                (r_tip, a + 0.5 * p) if round_tip else (r_tip, a + 0.48 * p), (r_tip - (r_tip - r_root) * 0.35, a + 0.62 * p), (r_root, a + 0.68 * p)]
    return [(r * math.cos(a), r * math.sin(a)) for (r, a) in pts]

def inner_for(outer, r):
    O = np.asarray(outer); a = np.arctan2(O[:, 1], O[:, 0])
    return np.c_[r * np.cos(a), r * np.sin(a)]

def wheel(r_tip, z, z0, th, mat, spokes=4, r_in=None, hub=0.55, spoke_w=None, oid=None, phase=0.0):
    """톱니 테 + 살(스포크) + 허브. 시계 바퀴처럼 살 사이가 뚫림."""
    r_root = r_tip - max(0.12, 2.2 * r_tip / z)
    r_in = r_root - max(0.28, 0.12 * r_tip) if r_in is None else r_in
    out = gear_outline(r_root, r_tip, z, phase)
    ms = [ring(out, inner_for(out, r_in), z0, z0 + th, mat, oid=oid)]
    sw = spoke_w if spoke_w else max(0.22, 0.09 * r_tip)
    for k in range(spokes):
        a = 2 * math.pi * k / spokes + 0.4
        L = r_in - hub * 0.6 + 0.05
        b = box(L, sw, th * 0.9, mat, oid=oid).xf(chain(Rz(a), T(hub * 0.6 + L / 2, 0, z0 + th * 0.45)))
        ms.append(b)
    ms.append(_cylz(hub, z0 - 0.02, z0 + th + 0.04, 16, mat, oid=oid))
    return ms

def pinion(r, n, z0, z1, mat, oid=None):
    out = gear_outline(r * 0.62, r, n, round_tip=True)
    return ext(out, z0, z1, mat, oid=oid)

def arbor(r, z0, z1, oid=None):
    return _cylz(r, z0, z1, 8, 'steel', oid=oid)

def xfl(ms, M):
    return [m.xf(M) for m in ms]

# =====================================================================
# 기계식 무브먼트 배치
# =====================================================================
ROT = math.radians(49.3)
def _r(p):
    c, s = math.cos(ROT), math.sin(ROT); return np.array([c * p[0] - s * p[1], s * p[0] + c * p[1]])
R_PLATE = 13.2
POS = {'C': _r((0.0, 0.0)), 'T3': _r((3.98, 2.09)), 'F': _r((6.33, -0.76)), 'E': _r((5.06, -4.24)),
       'B': _r((0.0, -8.6)), 'BAR': _r((-4.24, 4.24))}
POS['P'] = POS['E'] + (POS['B'] - POS['E']) * (2.66 / np.linalg.norm(POS['B'] - POS['E']))
RAD = {'BAR': 5.4, 'C': 4.0, 'T3': 3.25, 'F': 3.25, 'E': 2.2, 'B': 4.4}
ZL = {'BAR': 0.25, 'C': 0.35, 'T3': 0.95, 'F': 1.55, 'E': 0.75, 'P': 0.78, 'B': 2.45}
LIFT = math.radians(28)       # 포크가 핀에 물리는 밸런스 각도(반)
PHI0 = math.radians(6.5)      # 포크 흔들림(반)
AMP = math.radians(250)       # 밸런스 진폭
ESC_STEP = 2 * math.pi / 30   # 똑 한 번에 탈진바퀴 12°
# 4번 = 탈진바퀴/16, 3번 = 4번/8, 센터 = 3번/7.5, 태엽통 = 센터/8 (실제 비율, 방향은 번갈아)
RATIO = {'E': 1.0, 'F': -1 / 16, 'T3': 1 / 128, 'C': -1 / 960, 'BAR': 1 / 7680}

_cache = {}
def cached(key, fn):
    if key not in _cache: _cache[key] = fn()
    return _cache[key]

def perlage(Pw):
    """지판 페를라주(동그란 결): 원마다 왼쪽 위는 밝고 오른쪽 아래는 어두운 초승달."""
    s = 1.15
    gx = Pw[:, 0] / s; gy = Pw[:, 1] / s
    row = np.floor(gy)
    cx_ = np.floor(gx - 0.5 * (row % 2)) + 0.5 + 0.5 * (row % 2); cy_ = row + 0.5
    dx = gx - cx_; dy = gy - cy_; d = np.hypot(dx, dy)
    v = (-dx + dy) / np.maximum(d, 1e-6)
    rim = (d > 0.45) & (d < 0.5)
    return np.where(rim & (v < -0.45), -1, 0)

def stripes(Pw):
    return np.where(np.abs(((Pw[:, 0] * 0.55 + Pw[:, 1] * 0.25) / 2.2) % 1 - 0.5) < 0.06, -1, 0)

def backdrop():
    def wallp(Pw):
        gx = np.abs(((Pw[:, 0] / 26) + 0.5) % 1 - 0.5) < 0.02
        gy = np.abs(((Pw[:, 1] / 22) + 0.5) % 1 - 0.5) < 0.02
        return np.where(gx | gy, -2, 0)
    def matp(Pw):
        gx = (np.abs(((Pw[:, 0] / 12) + 0.5) % 1 - 0.5) < 0.03) | (np.abs(((Pw[:, 2] / 12) + 0.5) % 1 - 0.5) < 0.03)
        return np.where(gx, -2, -1)
    ms = [box(400, 300, 4, 'wall', pattern=wallp, outline=False, oid=901).xf(T(0, 60, -70))]
    ms.append(box(400, 4, 200, 'mat', pattern=matp, outline=False, oid=900).xf(T(0, -48, 20)))
    for i, x in enumerate((-60, 0, 60)):
        ms.append(box(40, 56, 1, 'win', emit=True, pattern=lambda Pw: city(Pw / 18.0), oid=910 + i, outline=False).xf(T(x, 52, -67.5)))
        for dx in (-21, 21):
            ms.append(box(2, 60, 3, 'trim', oid=930 + i).xf(T(x + dx, 52, -67)))
        ms.append(box(44, 2.5, 4, 'trim', oid=950 + i).xf(T(x, 23, -66.5)))
    return ms

def case_parts(z_back=3.2, dial=False):
    """스틸 케이스(뒤에서 보면 시스루 백), 러그, 가죽 줄, 용두(뒤에서 보면 왼쪽)."""
    ms = []
    ms.append(tubez(16.6, 13.5, -3.6, z_back, 48, 'case', oid=100))
    ms.append(tubez(15.8, 13.9, z_back, z_back + 0.6, 48, 'case', oid=101))
    for k in range(6):
        a = 2 * math.pi * k / 6 + 0.26
        ms.append(_cylz(0.55, z_back + 0.5, z_back + 0.9, 8, 'dark', oid=102).xf(T(14.85 * math.cos(a), 14.85 * math.sin(a), 0)))
    for sx in (-1, 1):
        for sy in (-1, 1):
            ms.append(box(3.0, 8.0, 4.6, 'case', oid=103).xf(T(sx * 9.0, sy * 17.5, -0.8)))
    for sy in (-1, 1):
        ms.append(box(15.2, 34, 3.2, 'strap', oid=104).xf(T(0, sy * (21 + 17), -1.2)))
        ms.append(box(15.2, 0.8, 3.4, 'strap', oid=105, pattern=lambda Pw: np.full(len(Pw), -1)).xf(T(0, sy * 25, -1.2)))
    cx_ = 1 if dial else -1
    crown = lathe([(0.0, 0.0), (2.5, 0.0), (2.8, 0.4), (2.8, 2.9), (2.4, 3.3), (0.0, 3.3)], 14, 'case', oid=106)
    ms.append(crown.xf(chain(T(cx_ * 17.4, 0, -0.2), Rz(-cx_ * math.pi / 2))))
    ms.append(_cylz(1.0, 0, 1.3, 8, 'case', oid=107).xf(chain(T(cx_ * 16.6, 0, -0.2), Ry(math.pi / 2), T(0, 0, -0.65))))
    return ms

def mech_static():
    ms = []
    ms.append(_cylz(R_PLATE, -1.6, 0.0, 64, 'plate', pattern=perlage, oid=110))
    for key in ('BAR', 'C', 'T3', 'F', 'E', 'P', 'B'):
        x, y = POS[key]
        ms.append(_cylz({'BAR': 1.3, 'P': 0.3}.get(key, 0.45), 0.0, 0.14, 12, 'ruby' if key != 'BAR' else 'plate', oid=111).xf(T(x, y, 0)))
    # 밴킹 핀(포크 멈춤), 헤어스프링 스터드 기둥
    u = (POS['B'] - POS['P']); u = u / np.linalg.norm(u); v = np.array([-u[1], u[0]])
    for s in (-1, 1):
        p = POS['P'] + u * 1.55 + v * s * 0.78
        ms.append(_cylz(0.13, 0.0, 1.4, 8, 'steel', oid=112).xf(T(p[0], p[1], 0)))
    st = POS['B'] + np.array([math.cos(1.35), math.sin(1.35)]) * 3.05
    ms.append(_cylz(0.28, 0.0, 2.25, 8, 'steel', oid=113).xf(T(st[0], st[1], 0)))
    # 무브먼트 고정 나사(블루 스틸)
    for a in (0.6, 2.4, 3.6, 5.2):
        ms.append(_cylz(0.6, 0.0, 0.3, 10, 'bsteel', oid=114).xf(T(12.1 * math.cos(a), 12.1 * math.sin(a), 0)))
    return ms

# ---------- 탈진기 기하(국소 좌표: P가 원점, E가 +y, B가 -y) ----------
D_EP = 2.66; D_PB = float(np.linalg.norm(POS['B'] - POS['P']))
ESC_R, ESC_ROOT = 2.2, 1.42
ESC_PH0 = math.radians(-48.3)   # 바퀴 기준각(국소 E 중심 각도, 톱니 끝이 들어간 돌에 닿게)
BETA = math.atan2(*(POS['E'] - POS['B'])[::-1]) - math.pi / 2  # 국소 +y → 실제 E 방향

def esc_wheel_mesh():
    pts = []
    P = 2 * math.pi / 15
    for k in range(15):
        b = k * P
        # 클럽 톱니: 잠그는 면(진행 방향 = 시계 방향)이 앞, 끝이 넓적
        for (r, da) in ((ESC_ROOT, 0.0), (ESC_R - 0.03, -0.30), (ESC_R, -0.24), (ESC_R - 0.02, -0.06), (ESC_R - 0.16, 0.02),
                        (ESC_ROOT + 0.25, 0.30), (ESC_ROOT, 0.45)):
            pts.append((r * math.cos(b + da * P), r * math.sin(b + da * P)))
    ms = [ring(pts, inner_for(pts, 1.18), 0.0, 0.2, 'psteel', oid=150)]
    for k in range(5):
        a = 2 * math.pi * k / 5
        ms.append(box(0.95, 0.16, 0.18, 'psteel', oid=150).xf(chain(Rz(a), T(0.3 + 0.46, 0, 0.1))))
    ms.append(_cylz(0.32, -0.05, 0.25, 12, 'psteel', oid=150))
    return ms

def fork_mesh():
    """팔레트 포크(국소: 피벗 원점, 바퀴 +y, 밸런스 -y) + 루비 돌 2개."""
    body = [(-0.28, -0.35), (-0.17, -2.55), (-0.42, -2.75), (-0.40, -3.62), (-0.12, -3.62), (-0.10, -2.98), (0.10, -2.98), (0.12, -3.62),
            (0.40, -3.62), (0.42, -2.75), (0.17, -2.55), (0.28, -0.35), (0.55, -0.1), (1.72, 0.02), (1.64, 0.62), (0.95, 0.3), (0.0, 0.15),
            (-0.95, 0.3), (-1.64, 0.62), (-1.72, 0.02), (-0.55, -0.1)]
    ms = [ext(body, 0.26, 0.44, 'fork', oid=160)]
    ms.append(_cylz(0.36, -0.1, 0.52, 12, 'fork', oid=160))
    ms.append(_cylz(0.06, 0.0, 0.5, 6, 'fork', oid=160).xf(T(0, -2.62, 0)))   # 가드 핀
    stones = []
    for s in (-1, 1):
        ang = math.radians(-90 + s * 30)  # E 중심에서 본 돌 자리
        p = np.array([0, D_EP]) + ESC_R * np.array([math.cos(ang), math.sin(ang)])
        d = -np.array([math.cos(ang), math.sin(ang)])   # 바퀴 중심 쪽
        L = 0.6
        c = p - d * (L / 2)
        a = math.atan2(d[1], d[0])
        stones.append(box(L, 0.26, 0.5, 'ruby', oid=161 + (s > 0)).xf(chain(T(c[0], c[1], 0.2), Rz(a))))
    return ms + stones

def balance_mesh():
    ms = []
    z0 = ZL['B']
    ms.append(tubez(4.4, 3.98, z0, z0 + 0.5, 40, 'glu', oid=170))
    for k in range(3):
        a = math.radians(30 + 120 * k)
        ms.append(box(3.6, 0.42, 0.32, 'glu', oid=170).xf(chain(Rz(a), T(0.45 + 1.8, 0, z0 + 0.2))))
    ms.append(_cylz(0.6, z0 - 0.05, z0 + 0.45, 14, 'glu', oid=170))
    # 무게 나사(림 바깥 작은 나사 8개는 생략, 대신 림 위 작은 돌기)
    for k in range(6):
        a = math.radians(k * 60)
        ms.append(_cylz(0.22, z0 + 0.45, z0 + 0.62, 6, 'gilt', oid=171).xf(T(4.19 * math.cos(a), 4.19 * math.sin(a), 0)))
    ms.append(arbor(0.14, -0.1, z0 + 0.9, oid=172))
    # 롤러(포크 아래)와 임펄스 핀(루비, 포크 높이까지 솟음) — 핀 각도 = +y(포크 쪽)
    zr = ZL['P'] - 0.32
    ms.append(_cylz(0.95, zr, zr + 0.18, 16, 'steel', oid=173))
    ms.append(_cylz(0.13, zr, ZL['P'] + 0.55, 8, 'ruby', oid=174).xf(T(0, 0.74, 0)))
    ms.append(_cylz(0.34, ZL['P'] + 0.4, ZL['P'] + 1.3, 10, 'bsteel', oid=175))   # 헤어스프링 콜릿
    return ms

def barrel_mesh():
    ms = []
    out = gear_outline(5.15, 5.4, 84)
    ms.append(ring(out, inner_for(out, 4.85), ZL['BAR'], ZL['BAR'] + 1.9, 'gilt', oid=120))
    ms.append(_cylz(4.86, ZL['BAR'], ZL['BAR'] + 0.25, 40, 'gilt', oid=121))
    ms.append(_cylz(1.15, ZL['BAR'], ZL['BAR'] + 2.3, 16, 'steel', oid=122))
    ms.append(_cylz(0.5, ZL['BAR'] + 2.3, ZL['BAR'] + 2.6, 4, 'steel', oid=122))  # 사각 축
    return ms

def train_meshes():
    return {
        'BAR': barrel_mesh(),
        'C': wheel(RAD['C'], 80, ZL['C'], 0.24, 'gilt', spokes=4, oid=130) + [pinion(0.6, 10, ZL['C'], ZL['BAR'] + 2.0, 'steel', oid=131), arbor(0.16, -0.1, 3.0, oid=131)],
        'T3': wheel(RAD['T3'], 75, ZL['T3'], 0.22, 'gilt', spokes=4, oid=132) + [pinion(0.5, 10, ZL['C'] - 0.05, ZL['T3'], 'steel', oid=133), arbor(0.13, -0.1, 2.4, oid=133)],
        'F': wheel(RAD['F'], 80, ZL['F'], 0.22, 'gilt', spokes=4, oid=134) + [pinion(0.45, 10, ZL['T3'] - 0.05, ZL['F'], 'steel', oid=135), arbor(0.13, -0.1, 3.4, oid=135)],
        'Epin': [pinion(0.45, 7, ZL['E'], ZL['F'] + 0.25, 'steel', oid=151), arbor(0.11, -0.1, 2.0, oid=151)],
    }

def seconds_hand():
    pts = [(-0.18, -1.0), (0.18, -1.0), (0.09, 3.0), (0.0, 3.25), (-0.09, 3.0)]
    return [ext(pts, 0.0, 0.08, 'bsteel', oid=180), _cylz(0.35, -0.02, 0.12, 10, 'bsteel', oid=180)]

# ---------- 움직임 ----------
def esc_state(mt):
    """누적 사이클 mt → (밸런스 각, 포크 각, 탈진바퀴 누적 똑 수(소수), 마지막 똑 뒤 경과(반주기 단위))."""
    x = 2 * mt
    th = AMP * math.sin(math.pi * x)
    k = math.floor(x + 0.5); o = x - k
    p = min(1, max(0, (AMP * math.sin(math.pi * o) + LIFT) / (2 * LIFT)))
    pw = min(1.0, p * 1.15) ** 1.0
    ticks = k - 1 + pw
    sgn = (-1) ** k
    phi = PHI0 * max(-1, min(1, th / LIFT))
    return th, phi, ticks, o

def mech_moving(mt, hi=None, hand=True, mat_over=None):
    th, phi, ticks, o = esc_state(mt)
    ms = []
    tm = cached('train', train_meshes)
    psi_e = -ESC_STEP * ticks
    def mat(key, m):
        if hi is not None and key in hi: return m.copy(mat='hl')
        return m
    for key in ('BAR', 'C', 'T3', 'F'):
        x, y = POS[key]
        ang = psi_e * RATIO[key] + {'BAR': 0.3, 'C': 0.1, 'T3': 0.5, 'F': 0.2}[key]
        Mx = chain(T(x, y, 0), Rz(ang))
        ms += [mat(key, m).xf(Mx) for m in tm[key]]
    # 탈진바퀴(국소 E 기준각 + 회전)
    ex, ey = POS['E']
    Me = chain(T(ex, ey, ZL['E']), Rz(BETA + ESC_PH0 + psi_e))
    ms += [mat('E', m).xf(Me) for m in cached('esc', esc_wheel_mesh)]
    ms += [mat('E', m).xf(chain(T(ex, ey, 0), Rz(psi_e))) for m in tm['Epin']]
    # 포크: 국소 → 실제 (BETA 회전 후 P로)
    px, py = POS['P']
    Mf = chain(T(px, py, ZL['P']), Rz(BETA), Rz(phi))
    ms += [mat('P', m).xf(Mf) for m in cached('fork', fork_mesh)]
    # 밸런스: 핀이 θ=0일 때 포크 쪽(+y 국소)
    bx, by = POS['B']
    Mb = chain(T(bx, by, 0), Rz(BETA + th))
    ms += [mat('B', m).xf(Mb) for m in cached('bal', balance_mesh)]
    if hand:
        fx, fy = POS['F']
        ang = psi_e * RATIO['F'] + 2.0
        ms += [m.xf(chain(T(fx, fy, 3.5), Rz(ang))) for m in cached('sh', seconds_hand)]
    return ms, th

def hairspring_pts(th, n_turn=13, r0=0.42, r1=2.95):
    """헤어스프링: 안쪽 끝은 밸런스와 함께 돌고 바깥 끝은 스터드에 고정. 감기면 촘촘, 풀리면 넓게."""
    bx, by = POS['B']; z = ZL['P'] + 0.95
    N = 9000
    s = np.linspace(0, 1, N)
    a_out = 1.35
    a = a_out + 2 * math.pi * n_turn * (1 - s) + th * (1 - s)
    r = r1 - (r1 - r0) * (1 - s) + 0.0
    r = r0 + (r1 - r0) * s
    a = a_out - 2 * math.pi * n_turn * (1 - s) + th * (1 - s) * 1.0
    P = np.c_[bx + r * np.cos(a), by + r * np.sin(a), np.full(N, z)]
    return P, a

def mainspring_pts(mt):
    x, y = POS['BAR']; z = ZL['BAR'] + 1.1
    N = 1800; s = np.linspace(0, 1, N)
    rot = -ESC_STEP * 2 * mt * RATIO['BAR']
    r = 1.2 + 3.45 * s ** 0.85
    a = rot + 2 * math.pi * 9.0 * s
    return np.c_[x + r * np.cos(a), y + r * np.sin(a), np.full(N, z)], a

def draw_springs(fr, mt, th, bar=True):
    P, a = hairspring_pts(th)
    col = np.where((np.sin(a + 0.8) > 0.3)[:, None], hx('86c8f0'), hx('2f6db8'))
    points(fr, P, col, 1)
    if bar:
        P2, a2 = mainspring_pts(mt)
        col2 = np.where((np.sin(a2 + 0.8) > 0.2)[:, None], hx('c0cbdc'), hx('5a6988'))
        points(fr, P2, col2, 2)

# =====================================================================
# 카메라
# =====================================================================
def oshot(target, yaw, elev, half, dist=300.0):
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    fov = 2 * math.degrees(math.atan(half / dist))
    return (tuple(np.asarray(target, float) + d * dist), tuple(target), fov)

def drift(sh, t, ax=0.06, ay=0.04):
    e, tg, fv = sh
    o = np.array([ax * math.sin(t * 0.7), ay * math.sin(t * 0.53 + 1.0), 0.0])
    return (tuple(np.asarray(e) + o), tuple(np.asarray(tg) + o), fv)

ESC_MID = (POS['E'] + POS['B']) / 2
SHOT = {
    'real': oshot((0.0, 5.0, 0.0), -45, 14.4775, 33.0),
    'esc': oshot((ESC_MID[0], ESC_MID[1] + 1.7, 0.0), 0, 14.4775, 11.6),
    'train': oshot((0.0, 7.5, 0.0), 0, 14.4775, 26.0),
}

def rend(ms, cam):
    return render(ms, cam, M, bg=BG)

def scene_mech(mt, hi=None, hand=True):
    ms = list(cached('back', backdrop)) + list(cached('case', case_parts)) + list(cached('mstat', mech_static))
    mv, th = mech_moving(mt, hi, hand)
    return ms + mv, th

# =====================================================================
# 쿼츠 무브먼트
# =====================================================================
QP = {'BAT': np.array([-5.6, -4.6]), 'XT': np.array([2.5, 7.3]), 'IC': np.array([-3.6, 6.0]), 'COIL': np.array([-0.2, 1.4]),
      'ROT': np.array([5.61, 1.26]), 'I': np.array([5.14, -1.4]), 'S': np.array([1.5, -3.5]), 'MW': np.array([-2.6, -8.6])}
XT_Z = 1.15

def coil_pat(Pw):
    return np.where(((Pw[:, 0] * 9.0) % 1) < 0.35, -1, 0)

def quartz_static():
    ms = []
    ms.append(_cylz(12.2, -1.6, 0.0, 64, 'blackp', oid=200))
    ms.append(tubez(13.5, 12.2, -1.6, -0.2, 48, 'dark', oid=201))
    pcb = [(-9.6, 2.4), (-4.0, 2.9), (-1.0, 4.2), (6.6, 5.0), (7.2, 9.2), (0.0, 10.4), (-6.5, 9.4), (-9.6, 6.0)]
    ms.append(ext(pcb, 0.0, 0.14, 'pcb', oid=202))
    # 배터리(은 전지 SR626: 지름 6.8mm, 두께 2.6mm)와 누름 띠
    bx, by = QP['BAT']
    ms.append(_cylz(3.4, 0.0, 2.6, 32, 'case', oid=203).xf(T(bx, by, 0)))
    ms.append(_cylz(3.1, 2.6, 2.7, 32, 'alu2', oid=204).xf(T(bx, by, 0)))
    ms.append(box(1.4, 8.4, 0.25, 'steel', oid=205).xf(chain(T(bx, by, 2.85), Rz(0.6))))
    # 수정 진동자: 2×6mm 원통 캔을 앞쪽 반 잘라 안의 소리굽쇠가 보이게
    xx, xy = QP['XT']
    clip = ((0, 0, 1), XT_Z)
    ms.append(_cylz(1.0, -3.0, 3.0, 24, 'case', clip=clip, cap='dark', oid=206).xf(chain(T(xx, xy, XT_Z), Ry(math.pi / 2))))
    ms.append(_cylz(1.05, 2.4, 3.2, 24, 'dark', clip=clip, oid=207).xf(chain(T(xx, xy, XT_Z), Ry(math.pi / 2))))
    for dy in (-0.35, 0.35):
        ms.append(box(1.6, 0.14, 0.14, 'steel', oid=208).xf(T(xx + 3.9, xy + dy, 0.5)))
    # 소리굽쇠 밑동(움직이지 않음)
    ms.append(box(1.5, 1.05, 0.3, 'quartz', oid=209).xf(T(xx + 1.6, xy, 0.98)))
    # IC(검은 에폭시 덮개)와 패드
    ix, iy = QP['IC']
    ms.append(lathe([(0.0, 0.0), (1.9, 0.0), (1.8, 0.35), (1.3, 0.75), (0.0, 0.9)], 20, 'blackp', oid=210).xf(chain(T(ix, iy, 0.14), Rx(math.pi / 2))))
    for k in range(6):
        a = 2 * math.pi * k / 6 + 0.3
        ms.append(box(0.5, 0.5, 0.06, 'brass', oid=211).xf(T(ix + 2.4 * math.cos(a), iy + 2.4 * math.sin(a), 0.16)))
    # 코일: 감긴 구리선, 양 끝 보빈, 철심(스테이터까지)
    cx_, cy_ = QP['COIL']
    ms.append(_cylz(1.25, -3.2, 3.2, 20, 'coil', pattern=coil_pat, oid=212).xf(chain(T(cx_, cy_, 1.45), Ry(math.pi / 2))))
    for dx in (-3.35, 3.35):
        ms.append(_cylz(1.6, -0.15, 0.15, 20, 'blackp', oid=213).xf(chain(T(cx_ + dx, cy_, 1.45), Ry(math.pi / 2))))
    ms.append(box(9.6, 0.9, 0.4, 'alu', oid=214).xf(T(cx_ + 0.9, cy_, 1.45)))
    rx, ry = QP['ROT']
    ms.append(tubez(1.75, 0.88, 1.25, 1.65, 28, 'alu', oid=215).xf(T(rx, ry, 0)))
    ms.append(box(1.0, 1.4, 0.4, 'alu', oid=215).xf(T(rx - 1.7, ry, 1.45)))
    for sy in (-1, 1):   # 포화 홈(스테이터 양쪽 잘록한 곳)
        ms.append(box(0.5, 0.3, 0.42, 'blackp', oid=218, outline=False).xf(T(rx, ry + sy * 1.62, 1.45)))
    # 분 바퀴(흰 플라스틱), 받침 기둥
    mx, my = QP['MW']
    ms += [m.xf(T(mx, my, 0)) for m in wheel(2.4, 36, 0.5, 0.22, 'white', spokes=0, hub=0.5, oid=216)]
    for p in ((-9.0, -2.0), (8.5, -5.5), (9.5, 3.0)):
        ms.append(_cylz(0.7, 0.0, 1.0, 10, 'brass', oid=217).xf(T(p[0], p[1], 0)))
    return ms

def quartz_state(t):
    sec = math.floor(t + 1e-6); dt = t - sec
    e = 1 - (1 - min(1, dt / 0.1)) ** 3
    bounce = 0.22 * math.sin(dt * 55) * math.exp(-dt / 0.05) if dt < 0.3 else 0.0
    return sec, dt, e, bounce

def quartz_moving(t, fi):
    sec, dt, e, bounce = quartz_state(t)
    ms = []
    rx, ry = QP['ROT']
    rot = math.pi * (sec + e) + 0.4
    rotor = [_cylz(0.78, 1.18, 1.62, 20, 'nred', a0=0, a1=math.pi, oid=220), _cylz(0.78, 1.18, 1.62, 20, 'sblue', a0=math.pi, a1=2 * math.pi, oid=221),
             pinion(0.42, 6, 1.62, 2.3, 'white', oid=222), arbor(0.1, 0.0, 2.6, oid=222)]
    ms += [m.xf(chain(T(rx, ry, 0), Rz(rot))) for m in rotor]
    ix, iy = QP['I']
    ai = -rot / 5 + 0.2
    iw = wheel(2.25, 30, 2.05, 0.2, 'white', spokes=0, hub=0.55, oid=223) + [pinion(0.6, 8, 0.8, 2.05, 'white', oid=224), arbor(0.11, 0.0, 2.6, oid=224)]
    ms += [m.xf(chain(T(ix, iy, 0), Rz(ai))) for m in iw]
    sx, sy = QP['S']
    sa = -2 * math.pi / 60 * (sec + e + bounce)
    sw = cached('qsw', lambda: wheel(3.6, 48, 0.9, 0.22, 'gilt', spokes=4, hub=0.6, oid=225) + [arbor(0.16, 0.0, 4.0, oid=226)])
    ms += [m.xf(chain(T(sx, sy, 0), Rz(sa))) for m in sw]
    hand = cached('qhand', lambda: [ext([(-0.16, -2.4), (0.16, -2.4), (0.07, 8.6), (0.0, 8.9), (-0.07, 8.6)], 0.0, 0.12, 'red', oid=227),
                                    _cylz(0.45, -0.03, 0.16, 12, 'red', oid=227), _cylz(0.55, -0.03, 0.16, 12, 'red', oid=227).xf(T(0, -2.2, 0))])
    ms += [m.xf(chain(T(sx, sy, 4.0), Rz(sa))) for m in hand]
    # 소리굽쇠 다리 두 개: 32,768Hz로 서로 벌어졌다 오므라듦(화면엔 떨림으로)
    xx, xy = QP['XT']
    sgn = 1 if fi % 2 == 0 else -1
    for k, dy in enumerate((-0.29, 0.29)):
        d = sgn * 0.05 * (1 if dy > 0 else -1)
        tine = box(3.4, 0.32, 0.22, 'quartz', oid=230 + k).xf(T(-1.7, 0, 0))
        ms.append(tine.xf(chain(T(xx + 0.9, xy + dy, 0.98), Rz(d))))
        for z0 in (1.095,):
            ms.append(box(2.8, 0.12, 0.02, 'brass', oid=232, outline=False).xf(chain(T(xx + 0.9, xy + dy, z0), Rz(d), T(-1.5, 0, 0))))
    return ms

def scene_quartz(t, fi):
    return list(cached('back', backdrop)) + list(cached('case', case_parts)) + list(cached('qstat', quartz_static)) + quartz_moving(t, fi)

# =====================================================================
# 비교: 다이얼 쪽에서 본 시계 두 개
# =====================================================================
WY = {'mech': 22.0, 'q': -22.0}
def dial_watch():
    ms = [m for m in case_parts(dial=True) if m.oid not in (104, 105)]
    ms = [m.xf(Ry(math.pi)) if False else m for m in ms]
    ms.append(_cylz(13.6, -2.0, 2.6, 48, 'dial', oid=240))
    ms.append(tubez(15.4, 13.4, 2.6, 3.6, 48, 'case', oid=241))
    for k in range(60):
        a = math.pi / 2 - 2 * math.pi * k / 60
        L, w = (2.0, 0.7) if k % 5 == 0 else (0.7, 0.22)
        ms.append(box(L, w, 0.12, 'hand', oid=242).xf(chain(T(0, 0, 2.66), Rz(a), T(12.4 - L / 2, 0, 0))))
    return ms

def dial_hands(sec_ang, hm=(10, 8, 0)):
    h, m, sidx = hm
    am = math.pi / 2 - 2 * math.pi * m / 60; ah = math.pi / 2 - 2 * math.pi * (h + m / 60) / 12
    ms = []
    ms.append(ext([(0, -0.7), (6.8, -0.5), (7.6, 0), (6.8, 0.5), (0, 0.7), (-1.6, 0.4), (-1.6, -0.4)], 2.75, 2.95, 'hand', oid=243).xf(Rz(ah)))
    ms.append(ext([(0, -0.55), (10.6, -0.35), (11.4, 0), (10.6, 0.35), (0, 0.55), (-1.8, 0.3), (-1.8, -0.3)], 3.0, 3.2, 'hand', oid=244).xf(Rz(am)))
    ms.append(ext([(-3.0, -0.18), (11.6, -0.1), (12.0, 0), (11.6, 0.1), (-3.0, 0.18)], 3.25, 3.37, 'red', oid=245).xf(Rz(sec_ang)))
    ms.append(_cylz(0.7, 3.2, 3.45, 12, 'red', oid=245))
    return ms

def mech_sec(t):
    """기계식 초침: 1초에 8칸(28,800진동/시)."""
    n = math.floor(t * 8 + 1e-6); dt = t * 8 - n
    e = 1 - (1 - min(1, dt / 0.95)) ** 2
    return math.pi / 2 - 2 * math.pi * (n + e) / 8 / 60

def quartz_sec(t):
    sec, dt, e, b = quartz_state(t)
    return math.pi / 2 - 2 * math.pi * (sec + e + b) / 60

def scene_compare(t):
    ms = list(cached('back', backdrop))
    dw = cached('dial', dial_watch)
    for key, f in (('mech', mech_sec), ('q', quartz_sec)):
        Mw = T(0, WY[key], 0)
        ms += [m.xf(Mw) for m in dw]
        ms += [m.xf(Mw) for m in dial_hands(f(t) - math.pi / 2 + math.pi / 2 - math.radians(0) + (-2 * math.pi * 17 / 60))]
        if key == 'mech':
            # 오픈 하트: 6시 창으로 보이는 밸런스(실제 속도 4Hz로 왕복)
            th = AMP * math.sin(2 * math.pi * 4 * t)
            Mb = chain(T(0, WY[key] - 6.6, 2.64), Rz(th), Sc(0.9, 0.9, 0.45), T(0, 0, -ZL['B']))
            ms += [m.xf(Mb) for m in cached('bal', balance_mesh) if m.oid in (170, 171, 172)]
            ms.append(_cylz(4.4, 2.6, 2.63, 32, 'blackp', oid=246).xf(T(0, WY[key] - 6.6, 0)))
            ms.append(tubez(4.75, 4.3, 2.6, 2.78, 32, 'case', oid=247).xf(T(0, WY[key] - 6.6, 0)))
    return ms

# =====================================================================
# 2D 덧그림 도구(270x480)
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
    """박마다 반짝: k 0→1(사라짐)."""
    col = hx('fee761') if col is None else col
    H, W = img.shape[:2]
    if not (-20 < x < W + 20 and -20 < y < H + 20): return
    r = r0 + (r1 - r0) * k
    for j, a in enumerate(np.linspace(0, 2 * math.pi, 8, endpoint=False)):
        rr = r if j % 2 == 0 else r * 0.6
        line2(img, x + 2 * math.cos(a), y + 2 * math.sin(a), x + rr * math.cos(a), y + rr * math.sin(a), INK if k > 0.75 else col)
    if k < 0.5 and 1 <= x < W - 2 and 1 <= y < H - 2:
        img[int(y) - 1:int(y) + 2, int(x) - 1:int(x) + 2] = WHT

def thick_line(img, pts, col, w=2):
    for i in range(len(pts) - 1):
        for o in range(w):
            line2(img, pts[i][0] + o * 0, pts[i][1] + o, pts[i + 1][0], pts[i + 1][1] + o, col)

def arc_arrow(img, cxp, cyp, r, a0, a1, col, sy=1.0):
    n = 18; A = np.linspace(a0, a1, n)
    pts = [(cxp + r * math.cos(a), cyp + r * math.sin(a) * sy) for a in A]
    for (o, cc) in ((1, INK), (0, col)):
        for i in range(n - 1):
            line2(img, pts[i][0] + o, pts[i][1] + o, pts[i + 1][0] + o, pts[i + 1][1] + o, cc)
            line2(img, pts[i][0], pts[i][1] + 1 - o * 0, pts[i + 1][0], pts[i + 1][1] + 1, cc) if o == 0 else None
    x1, y1 = pts[-1]; x0, y0 = pts[-3]
    ang = math.atan2(y1 - y0, x1 - x0)
    for (o, cc) in ((1, INK), (0, col)):
        for s in (-1, 1):
            for w in range(2):
                line2(img, x1 + o, y1 + o + w, x1 - 6 * math.cos(ang + s * 0.6) + o, y1 - 6 * math.sin(ang + s * 0.6) + o + w, cc)

def proj(cam, P):
    S, Z = cam.proj(np.asarray(P, float).reshape(-1, 3)); return S

def dither_mix(a, b, k):
    H, W = a.shape[:2]
    bay = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
    thr = np.tile(bay, (H // 4 + 1, W // 4 + 1))[:H, :W]
    out = a.copy(); m = thr < k; out[m] = b[m]; return out

def stone_tips(phi):
    """두 루비 돌 끝의 실제 좌표(바퀴 쪽 끝)."""
    out = []
    for s in (-1, 1):
        ang = math.radians(-90 + s * 30)
        p = np.array([0, D_EP]) + ESC_R * np.array([math.cos(ang), math.sin(ang)])
        c, sn = math.cos(BETA + phi), math.sin(BETA + phi)
        q = np.array([c * p[0] - sn * p[1], sn * p[0] + c * p[1]]) + POS['P']
        out.append(np.array([q[0], q[1], ZL['P'] + 0.4]))
    return out

# =====================================================================
# 화면별 그림
# =====================================================================
def mech_frame(cx, cam, mt, hi=None, hand=True, blur=1):
    acc = None
    for j in range(blur):
        m_ = mt + cx.dt_cyc * j / blur
        ms, th = scene_mech(m_, hi, hand)
        fr = rend(ms, cam)
        draw_springs(fr, m_, th)
        acc = fr.col.copy() if acc is None else acc + fr.col
    return acc / blur, th, fr

def esc_overlay(img, cx, cam, mt, th, big=True):
    """똑 순간: 잠긴 돌·임펄스 핀에 반짝, '똑/딱' 글자, 밸런스 도는 방향 화살표."""
    x = 2 * mt; k = math.floor(x + 1e-6); since = (x - k) * cx.cyc_len_s / 2
    _, phi, _, _ = esc_state(mt)
    tips = stone_tips(phi)
    E3 = np.array([POS['E'][0], POS['E'][1], ZL['E']])
    d = [np.linalg.norm(tp[:2] - E3[:2]) for tp in tips]
    lock = tips[int(np.argmin(d))]
    u = (POS['P'] - POS['B']); u = u / np.linalg.norm(u)
    pin = np.array([*(POS['B'] + u * 0.74), ZL['P'] + 0.5])
    S = proj(cam, [lock, pin, [POS['B'][0], POS['B'][1], ZL['B']], E3])
    if since < 0.22:
        kk = since / 0.22
        star(img, S[0][0], S[0][1], kk, r1=11 if big else 7)
        if big: star(img, S[1][0], S[1][1], min(1, kk * 1.3), col=hx('ff5a64'), r1=8)
        if big and since < 0.3:
            word = '똑' if k % 2 == 0 else '딱'
            ptext(img, word, S[3][0] + (34 if k % 2 == 0 else 30), S[3][1] - 22 - int(6 * (1 - kk)), hx('fee761') if k % 2 == 0 else hx('ffffff'), 22, box=False)
    if big:
        # 밸런스 도는 방향(속도 부호)
        v = math.cos(math.pi * x)
        bxp, byp = S[2]; r = 4.4 * cam.H / 2 / cam.ortho + 9
        a_mid = -math.pi * 0.25
        if abs(v) > 0.08:
            if v > 0: arc_arrow(img, bxp, byp, r, a_mid + 0.6, a_mid - 0.6, hx('fee761'))
            else: arc_arrow(img, bxp, byp, r, a_mid - 0.6, a_mid + 0.6, hx('fee761'))

def train_overlay(img, cx, cam, mt):
    """힘의 길: 태엽통 → 센터 → 3번 → 4번 → 탈진바퀴(움직이는 >)."""
    path = ['BAR', 'C', 'T3', 'F', 'E']
    beat = cx.u / cx.beat
    upto = min(4, int(beat // 2) + 1)
    for i in range(upto):
        a, b = path[i], path[i + 1]
        za, zb = ZL[a] + 2.5, ZL[b] + 2.5
        S = proj(cam, [[*POS[a], za], [*POS[b], zb]])
        chevrons(img, S[0][0], S[0][1], S[1][0], S[1][1], cx.t, hx('2ce8f5'), gap=8, size=4)

def draw_real(cx):
    k = cx.u / cx.seg_len
    sh = SHOT['real']
    e, tg, fv = drift(sh, cx.t, 0.4, 0.3)
    cam = Cam(e, tg, fov=fv * (1 - 0.05 * k))
    img, th, fr = mech_frame(cx, cam, cx.mt, blur=4)
    if cx.beat_since < 0.18:
        S = proj(cam, [[*POS['B'], ZL['B'] + 0.5], [*POS['E'], 1.0]])
        star(img, S[1][0], S[1][1], cx.beat_since / 0.18, r1=10)
    return img

ESHOT = {
    'esc': SHOT['esc'],
    'fork': oshot((POS['P'][0], POS['P'][1] + 2.8, 0.0), 0, 14.4775, 6.5),
    'hs': oshot((POS['B'][0], POS['B'][1] + 1.15, 0.0), 0, 14.4775, 9.0),
}
def smix(A, B, k):
    """두 샷 사이를 smoothstep(천천히 시작·천천히 멈춤)으로. k는 0~1 직선."""
    e = ease(k)
    return (tuple(lerp(A[0], B[0], e)), tuple(lerp(A[1], B[1], e)), float(lerp(A[2], B[2], e)))
MOVE_B = 2   # 장면 안 카메라 이동 = 2박(박에서 시작해 2박 뒤 박에서 멈춤)

def cam_esc(cx):
    u, b = cx.u, cx.beat
    order = ['esc', 'fork', 'esc', 'hs']
    i = min(3, int(u / (4 * b)))
    if i == 0: sh = smix(SHOT['real'], ESHOT['esc'], u / (MOVE_B * b))      # 전체 시계에서 탈진기로 미끄러져 들어감
    else: sh = smix(ESHOT[order[i - 1]], ESHOT[order[i]], (u - 4 * b * i) / (MOVE_B * b))
    sh = drift(sh, cx.t, 0.1, 0.07); return Cam(*sh[:2], fov=sh[2])

def draw_esc(cx):
    cam = cam_esc(cx)
    img, th, fr = mech_frame(cx, cam, cx.mt, hand=False)
    if cx.u >= cx.beat * 0.6:
        esc_overlay(img, cx, cam, cx.mt, th)
    cx.tag_xy = (8, 160)
    # 부품 이름 작은 표(지금 설명하는 부품)
    return img

def draw_train(cx):
    u, b = cx.u, cx.beat
    sh = drift(SHOT['train'], cx.t, 0.25, 0.15); cam = Cam(*sh[:2], fov=sh[2])
    blk = int(u / b // 2)
    hi = [{'BAR'}, {'C'}, {'T3', 'F'}, {'E', 'P'}][min(3, blk)]
    flash = (u / b) % 2 < 0.25
    img, th, fr = mech_frame(cx, cam, cx.mt, hi=hi if (not flash or True) else None)
    train_overlay(img, cx, cam, cx.mt)
    esc_overlay(img, cx, cam, cx.mt, th, big=False)
    if blk >= 2:
        S = proj(cam, [[*POS['F'], 3.6]])
        ptext(img, '초침 축', S[0][0] + 14, S[0][1] - 30, hx('ffffff'), 15)
    cx.tag_xy = (8, 160)
    return img

QSHOT = {
    'q1': oshot((QP['XT'][0] + 0.35, QP['XT'][1] + 1.25, 0.0), 0, 14.4775, 4.6),
    'q2': oshot((-0.6, 6.7, 0.0), 0, 14.4775, 11.0),
    'q3': oshot((3.0, 0.4, 0.0), 0, 14.4775, 13.0),
    'q4': oshot((0.0, 4.0, 0.0), 0, 14.4775, 25.0),
}
def cam_quartz(cx):
    u, b = cx.u, cx.beat
    order = ['q1', 'q2', 'q3', 'q4']
    i = min(3, int(u / (4 * b)))
    sh = QSHOT[order[i]] if i == 0 else smix(QSHOT[order[i - 1]], QSHOT[order[i]], (u - 4 * b * i) / (3 * b))   # 쿼츠 칸 이동은 길어서 3박
    sh = drift(sh, cx.t, 0.1, 0.08); return Cam(*sh[:2], fov=sh[2])

def divider_strip(img, t, y=404):
    """15단 나누기: 왼쪽 32,768Hz → 오른쪽 1Hz. 칸마다 반으로."""
    n = int(math.floor(t * 32768 + 1e-6))
    x0 = 18; w = 14
    img[y - 18:y + 22, x0 - 8:x0 + 15 * w + 8] = INK
    img[y - 17:y + 21, x0 - 7:x0 + 15 * w + 7] = hx('181425')
    for k in range(15):
        bit = (n >> k) & 1
        xx = x0 + k * w
        on = hx('63c74d') if k < 14 else hx('fee761')
        img[y:y + 12, xx:xx + w - 3] = INK
        img[y + 1:y + 11, xx + 1:xx + w - 4] = on if bit else hx('262b44')
        if k < 14: img[y + 5:y + 7, xx + w - 3:xx + w] = hx('5a6988')
    ptext(img, '32,768Hz', x0 - 2, y - 15, hx('8b9bb4'), 12, box=False)
    # 이번 1초 동안 센 떨림 수(32,768이 되면 1초)
    cnt = int((t % 1.0) * 32768)
    ptext(img, f'{cnt:,}', x0 + 15 * w // 2 - 8, y - 16, hx('2ce8f5'), 12, box=False)
    since = t % 0.5
    if since < 0.2:
        star(img, x0 + 14 * w + 5, y + 6, since / 0.2, r1=10)
    ptext(img, '1Hz', x0 + 15 * w - 24, y - 15, hx('fee761'), 12, box=False)
    ptext(img, '반씩 × 15번', x0 + 15 * w // 2 - 30, y + 14, hx('c0cbdc'), 12, box=False)

def draw_quartz(cx):
    t = cx.t; u, b = cx.u, cx.beat
    cam = cam_quartz(cx)
    sec, dt, e, bounce = quartz_state(t)
    ms = scene_quartz(t, cx.fi)
    hot = dt < 0.16
    if hot:
        ms = [m.copy(mat='coilhot') if m.oid == 212 else m for m in ms]
    fr = rend(ms, cam); img = fr.col
    # 펄스 길: 수정 → IC → 코일 (박마다 노란 점이 달림)
    since = t % b
    S = proj(cam, [[*QP['XT'], XT_Z + 0.3], [*QP['IC'], 1.2], [QP['COIL'][0] - 3.2, QP['COIL'][1], 2.8], [*QP['ROT'], 2.4], [*QP['S'], 4.3]])
    if since < 0.25 or (t % 1.0) < 0.25:
        kk = since / 0.25 if since < 0.25 else 1.0
        if u >= 4 * b and (t % 1.0) < 0.25 + 1e-6:   # 1초 펄스(박과 따로, 실제 1초마다)
            kk1 = (t % 1.0) / 0.25
            a, c = S[1], S[2]
            px, py = a[0] + (c[0] - a[0]) * kk1, a[1] + (c[1] - a[1]) * kk1
            if 3 <= px < 266 and 3 <= py < 476:
                img[int(py) - 2:int(py) + 3, int(px) - 2:int(px) + 3] = INK; img[int(py) - 1:int(py) + 2, int(px) - 1:int(px) + 2] = hx('fee761')
        if since < 0.25: star(img, S[1][0], S[1][1], kk, col=hx('b55088'), r1=8)
    # 수정 떨림 표시(양옆 작은 물결) + 박마다 소리굽쇠 끝 반짝
    xs, ys = S[0]
    if u < 4 * b and since < 0.2:
        tip = proj(cam, [[QP['XT'][0] - 2.4, QP['XT'][1], 1.1]])[0]
        star(img, tip[0], tip[1], since / 0.2, col=hx('2ce8f5'), r1=12)
    for j in range(3):
        ph = (cx.fi + j) % 3
        line2(img, xs - 30 - 3 * j, ys - 4 + ph, xs - 30 - 3 * j, ys + 4 - ph, hx('2ce8f5'))
    # 코일 전류 방향(1초마다 바뀜) + N/S
    if hot:
        c0, c1 = S[2], S[3]
        if sec % 2 == 0: chevrons(img, c0[0], c0[1] - 26, c1[0] - 20, c0[1] - 26, t, hx('feae34'), gap=8, size=4)
        else: chevrons(img, c1[0] - 20, c0[1] - 26, c0[0], c0[1] - 26, t, hx('feae34'), gap=8, size=4)
    rxp, ryp = S[3]
    pol = sec % 2 == 0
    ptext(img, 'N' if pol else 'S', rxp - 34, ryp - 6, hx('ff6a50') if pol else hx('58a4ff'), 12)
    ptext(img, 'S' if pol else 'N', rxp + 22, ryp - 6, hx('58a4ff') if pol else hx('ff6a50'), 12)
    if dt < 0.22:
        star(img, S[4][0], S[4][1] - 0, dt / 0.22, r1=10)
    divider_strip(img, t)
    cx.tag_xy = (8, 160)
    return img

def draw_compare(cx):
    t = cx.t
    sh = oshot((0.0, 8.0, 0.0), 0, 14.4775, 80.0)
    e, tg, fv = drift(sh, t * 1.6, 1.6, 1.2)
    cam = Cam(e, tg, fov=fv)
    fr = rend(scene_compare(t), cam); img = fr.col
    # 지난 1초 동안 초침이 멈춘 자리(점) — 기계식은 8개, 쿼츠는 1개
    for key, f, n, col in (('mech', mech_sec, 8, hx('fee761')), ('q', quartz_sec, 1, hx('ff5a64'))):
        cy3 = WY[key]
        pts = []
        if key == 'mech':
            base = math.floor(t * 8)
            for j in range(9):
                a = math.pi / 2 - 2 * math.pi * ((base - j) / 8) / 60 - 2 * math.pi * 17 / 60
                pts.append((a, 1 - j / 9))
        else:
            for j in range(2):
                a = math.pi / 2 - 2 * math.pi * (math.floor(t) - j) / 60 - 2 * math.pi * 17 / 60
                pts.append((a, 1 - j / 2))
        for a, w in pts:
            P = [11.0 * math.cos(a), cy3 + 11.0 * math.sin(a), 3.5]
            S = proj(cam, [P])[0]
            img[int(S[1]) - 1:int(S[1]) + 2, int(S[0]) - 1:int(S[0]) + 2] = col * (0.5 + 0.5 * w)
    S = proj(cam, [[-17, WY['mech'] + 10, 3], [-17, WY['q'] + 10, 3], [0, WY['mech'], 3.4], [0, WY['q'], 3.4]])
    for key, txt, col in (('mech', '기계식 · 1초에 8칸', hx('fee761')), ('q', '쿼츠 · 1초에 1칸', hx('ff6a50'))):
        Sd = proj(cam, [[0, WY[key] - 15.0, 3.0]])[0]
        ptext(img, txt, 135, Sd[1] + 2, col, 15, center=True)
    since = t % cx.beat
    if since < 0.2:
        a = mech_sec(t) - 2 * math.pi * 17 / 60
        P = proj(cam, [[12.0 * math.cos(a), WY['mech'] + 12.0 * math.sin(a), 3.4]])[0]
        star(img, P[0], P[1], since / 0.2, r1=8)
    if (t % 1.0) < 0.22:
        a = quartz_sec(t) - 2 * math.pi * 17 / 60
        P = proj(cam, [[12.0 * math.cos(a), WY['q'] + 12.0 * math.sin(a), 3.4]])[0]
        star(img, P[0], P[1], (t % 1.0) / 0.22, col=hx('ff6a50'), r1=11)
    return img

DRAW = {'real': draw_real, 'esc': draw_esc, 'train': draw_train, 'quartz': draw_quartz, 'compare': draw_compare}

class _C: pass
def _prev_ctx(cx, prev):
    ep = cx.ep
    s = [sg for sg in ep.segs if sg['id'] == prev][0]
    t = s['t1'] - 1e-3
    _, _, u, ph, cyc, mt = ep.mech(t)
    pc = _C()
    pc.t = t; pc.seg = s; pc.u = u; pc.ph = ph; pc.cyc = cyc; pc.mt = mt; pc.beat = cx.beat
    pc.seg_len = s['t1'] - s['t0']; pc.beat_since = t % cx.beat; pc.beat_idx = int(t / cx.beat); pc.tag_xy = None
    pc.dt_cyc = (1 / 30) / ep.cyc_len(s); pc.cyc_len_s = ep.cyc_len(s); pc.ep = ep; pc.state = {}; pc.fi = cx.fi
    return pc

def draw3(cx):
    sid = cx.seg['id']
    cx.cyc_len_s = cx.ep.cyc_len(cx.seg)
    img = DRAW[sid](cx)
    if sid in ('quartz', 'compare') and cx.u < 0.25:
        prev = {'quartz': 'train', 'compare': 'quartz'}[sid]
        tag = cx.tag_xy
        a = DRAW[prev](_prev_ctx(cx, prev))
        cx.tag_xy = tag
        img = dither_mix(a, img, ease(cx.u / 0.25))
    return img
