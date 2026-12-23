"""변압기 편(2세대, 3D 도트). 단위 1 = 1m.
한전 22.9kV-Y 배전선: 단상 주상변압기는 한 선과 중성선 사이(22,900/√3 ≈ 13,200V)에 걸려 2차 정격 230V(집 표준 220V)로 낮춘다.
그림: 콘크리트 전주(높이 약 12m 부분) + 완철·애자·컷아웃 + 회색 원통 변압기(지름 56cm, 높이 약 90cm) + 집으로 가는 인입선.
통 안은 원리 그림(내철형 철심 + 왼쪽 다리 1차, 오른쪽 다리 2차). 실제 주상변압기는 두 코일을 한 다리에 겹쳐 감는다(자막에 밝힘).
감은 수는 12:3으로 줄여 그림(실제 약 57:1).
박: 120bpm, 교류 반 주기 = 한 박(사인파라 박 몰아치기 no_snap: 0 지남·전압 최대가 정확히 박 위) → 한 주기 2박 = 1초. 실제 60Hz는 1/60초 → '1/60 속도'.
자속 Φ = sin(2π·위상) → 박마다 0을 지나며 방향이 뒤집힘, 2차 전압 ∝ dΦ/dt = cos → 박마다 최대(번쩍)."""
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
REAL_PERIOD = 1 / 60          # 60Hz 한 주기
CYCLE_BEATS = 2               # 한 주기 = 2박(반 주기 = 1박)
# 쇼츠 배치(원본 270x480 좌표): 자막 아래 ~160부터, 쇼츠 아래 가림 ~440 전까지
PANEL_Y, PANEL_H = 354, 48    # 아래 그래프·식 판
TAG_XY = (8, 406)             # 단계 이름표(판 아래 왼쪽)

TC = {'pole': (70, 110, 170), 'core': (90, 96, 120), 'coil': (196, 96, 30), 'flux': (20, 150, 190),
      'dc': (190, 50, 60), 'ratio': (200, 150, 20)}
SEGMENTS = [
    dict(id='real', bars=2, label='실제 속도', sub='60Hz 교류 · 전봇대 주상변압기',
         caps=[(0, '전봇대 위 회색 통이', '22,900V 선을 220V로', '22,900 V line → 220 V home'),
               (4, '1초에 60번 왕복,', '방향은 120번 바뀐다', '60 Hz: flips 120 times a second')]),
    dict(id='cut', no_snap=True, bars=3, sub='60Hz를 느리게 · 반 주기 = 한 박',
         caps=[(0, '통 안을 잘라 보면', '철심과 코일 두 개', 'Iron core + two coils'),
               (4, '철심은 얇은 규소강판을', '겹겹이 쌓은 것', 'Laminated silicon steel'),
               (8, '1차는 가늘게 많이,', '2차는 굵게 적게 감음', 'Primary: many turns · Secondary: few')],
         tags=[(0, 4, '주상변압기|POLE TRANSFORMER', TC['pole']), (4, 8, '철심|LAMINATED CORE', TC['core']),
               (8, 12, '1차·2차 코일|COILS', TC['coil'])]),
    dict(id='flux', no_snap=True, bars=4, sub='원리 그림 · 실제는 두 코일을 겹쳐 감음',
         caps=[(0, '1차에 교류가 흐르면', '철심에 자속이 생긴다', 'AC makes magnetic flux'),
               (4, '박마다 자속 방향 반전', '실제는 1초에 120번', 'Flux reverses every half-cycle'),
               (8, '변하는 자속이', '2차 코일에 전압을 만든다', 'Changing flux induces voltage'),
               (12, '자속이 0을 지날 때', '변화가 가장 빨라 전압 최대', 'Fastest change = peak voltage')],
         tags=[(0, 4, '자속|MAGNETIC FLUX', TC['flux']), (4, 8, '방향 반전|REVERSAL', TC['flux']),
               (8, 12, '전자기 유도|INDUCTION', TC['coil']), (12, 16, '전압 최대|PEAK', TC['coil'])]),
    dict(id='dc', no_snap=True, bars=2, label='직류를 넣으면?', sub='건전지처럼 한 방향 전류',
         caps=[(0, '반전! 직류를 넣으면', '2차 전압은 0V', 'DC in: 0 V out'),
               (4, '자기장이 변해야', '전기가 생긴다', 'Only changing flux induces')],
         tags=[(0, 8, '직류 DC|NO CHANGE = 0 V', TC['dc'])]),
    dict(id='ratio', no_snap=True, bars=3, sub='그림의 감은 수는 줄여 그림 · 실제 약 57:1',
         caps=[(0, '한 선과 중성선 사이', '13,200V가 1차로', 'Primary: 22,900 ÷ √3 ≈ 13,200 V'),
               (4, '감은 수가 약 57 : 1', '13,200V → 230V', 'Turns 57:1 → 230 V (220 V at home)'),
               (8, '감은 수의 비 =', '전압의 비', 'Vs / Vp = Ns / Np')],
         tags=[(0, 4, '1차 13,200V|PRIMARY', TC['ratio']), (4, 8, '2차 230V|SECONDARY', TC['ratio']),
               (8, 12, '권수비 = 전압비|TURNS RATIO', TC['ratio'])]),
]
SFX = {'real': [(0.0, 'buzz', 0.8), (0.5, 'buzz', 0.6)],
       'cut': [(0.0, 'click', 0.5), (0.5, 'click', 0.4)],
       'flux': [(0.0, 'buzz', 0.75), (0.5, 'buzz', 0.65)],
       'dc': [(0.0, 'tick', 0.6), (0.5, 'tick', 0.5)],
       'ratio': [(0.0, 'buzz', 0.75), (0.5, 'buzz', 0.65)]}

# =====================================================================
# 재료
# =====================================================================
M = dict(MATS)
M.update({
    'tank':  ramp('262b38', '444b5c', '687184', '8f98aa', 'b8c0ce', 'e6ecf4'),
    'tankin': ramp('14171f', '1e222c', '2a2f3b', '363c4a', '4a5162', '6a7284'),
    'conc':  ramp('22252c', '363a44', '4e535e', '6a707c', '8a909c', 'b4bac4'),
    'porc':  ramp('2a2e40', '4e5468', '7c8498', 'aab2c4', 'd4dae6', 'ffffff'),
    'lam':   ramp('14181f', '20252f', '30363f', '444b58', '5e6676', '8c95a6'),
    'lam2':  ramp('101318', '1a1e26', '282d36', '3a404c', '525a68', '7c8494'),
    'cophot': ramp('5a2a08', '9a4a10', 'd2701e', 'f6a040', 'ffd27a', 'fff6d8'),
    'copdk': ramp('2a1206', '48200c', '683212', '86461c', 'a85e2a', 'd08648'),
    'roof':  ramp('2a0c10', '4a1418', '6e2024', '92302c', 'b84838', 'e07858'),
    'housew': ramp('2a2834', '46424e', '66606c', '8a8290', 'aea6b2', 'd8d0d8'),
    'win':   ramp('0b0f22', '121a36', '1a2650', '24346a', 'd77643', 'feae34'),
    'gnd':   ramp('06080e', '0a0d16', '0e121e', '131828', '1a2034', '242c44'),
    'sky':   ramp('05070f', '080b16', '0b0f1e', '0e1428', '121a34', '1a2444'),
    'cityw': ramp('05070f', '262b44', '3a4466', '5a6988', 'b86f50', 'd77643'),
    'bat':   ramp('2e0810', '5e101c', '981c28', 'cc3030', 'ee5a44', 'ffb49a'),
})
M['_shiny'] = set(MATS['_shiny']) | {'cophot', 'tank', 'porc'}
BG = hx('05070f')

# =====================================================================
# 치수
# =====================================================================
POLE_R0, POLE_R1, POLE_H = 0.24, 0.17, 12.0
ARM_Y = 11.3
C = np.array([0.0, 9.2, 0.50])            # 변압기 통 중심
TR, TH0, TH1 = 0.28, 8.76, 9.62           # 통 반지름, 아래·위(뚜껑 테)
CW, CHh, CD, CA = 0.42, 0.56, 0.10, 0.075  # 철심 바깥 폭·높이·두께, 다리 폭
XL, XR = -(CW - CA) / 2, (CW - CA) / 2    # 1차(왼쪽)·2차(오른쪽) 다리 중심 x
YT, YB = (CHh - CA) / 2, -(CHh - CA) / 2  # 위·아래 요크 중심 y
NP, NS = 12, 3                            # 그림의 감은 수(실제 약 57:1)
P_PITCH, P_H, P_RI, P_RO = 0.024, 0.016, 0.066, 0.080
S_PITCH, S_H, S_RI, S_RO = 0.095, 0.068, 0.066, 0.098
HV_TOP = np.array([-0.08, TH1 + 0.30, C[2] - 0.05])   # 1차 부싱 꼭대기
LV = [np.array([TR + 0.04, 9.42, C[2] + dz]) for dz in (-0.10, 0.0, 0.10)]  # 2차 부싱(오른쪽 옆)
HOUSE = np.array([2.2, 0.0, 3.0])

def P2(x, y, z=0.0):   # 철심 좌표 → 세계 좌표
    return C + np.array([x, y - 0.06, z])

# =====================================================================
# 고정 무대(바깥)
# =====================================================================
def stars_pat(Pw):
    return np.full(len(Pw), 0)

def city_far(Pw):
    x = Pw[:, 0]; y = Pw[:, 1]
    bh = 5.0 + 5.0 * np.abs(np.sin(np.floor(x * 0.4) * 1.7)) + 2.5 * np.abs(np.sin(np.floor(x * 0.9) * 2.3))
    bld = y < bh
    cx_, cy_ = np.floor(x * 1.4), np.floor(y * 1.2)
    inner = ((x * 1.4) % 1 > 0.25) & ((x * 1.4) % 1 < 0.75) & ((y * 1.2) % 1 > 0.35) & ((y * 1.2) % 1 < 0.75)
    lit = bld & inner & (np.sin(cx_ * 12.9898 + cy_ * 78.233) > 0.82)
    return np.where(lit, 0, np.where(bld, -3, -4))  # 창 불빛 / 건물 / 하늘

def house_win(Pw):
    return np.zeros(len(Pw), int)

def sag(P0, P1, s=0.25, n=24):
    t = np.linspace(0, 1, n)[:, None]
    P = np.asarray(P0)[None] * (1 - t) + np.asarray(P1)[None] * t
    P[:, 1] -= s * 4 * t[:, 0] * (1 - t[:, 0])
    return P

_ST = {}
def outdoor():
    if 'out' in _ST: return _ST['out']
    ms = []
    ms.append(box(60, 0.2, 40, 'gnd', outline=False, oid=900).xf(T(0, -0.1, 0)))
    ms.append(box(80, 30, 0.2, 'cityw', emit=True, pattern=city_far, outline=False, oid=901).xf(T(0, 15, -9)))
    # 전주(위로 가늘어지는 콘크리트) + 발판 볼트
    ms.append(lathe([(POLE_R0, 0.0), (POLE_R1, POLE_H), (0.0, POLE_H + 0.02)], 16, 'conc', oid=10))
    for k, y in enumerate(list(np.arange(2.6, 8.2, 0.45)) + [10.1, 10.55]):
        a = (k % 2) * math.pi / 2 + 0.6
        r = POLE_R0 + (POLE_R1 - POLE_R0) * y / POLE_H
        ms.append(box(0.32 + 2 * r, 0.03, 0.03, 'steel', oid=11).xf(chain(T(0, y, 0), Ry(a))))
    # 완철 + 애자 3개 + 중성선 애자
    ms.append(box(2.4, 0.09, 0.09, 'steel', oid=12).xf(T(0, ARM_Y, 0.22)))
    ms.append(box(0.06, 0.06, 0.6, 'steel', oid=12).xf(chain(T(0.55, ARM_Y - 0.35, 0.22), Rz(0.9))))
    ms.append(box(0.06, 0.06, 0.6, 'steel', oid=12).xf(chain(T(-0.55, ARM_Y - 0.35, 0.22), Rz(-0.9))))
    for x in (-1.05, 0.0, 1.05):
        for j in range(4):
            ms.append(cyl(0.07, 0.035, 10, 'porc', oid=13).xf(T(x, ARM_Y + 0.08 + j * 0.05, 0.22)))
        ms.append(cyl(0.025, 0.24, 6, 'porc', oid=13).xf(T(x, ARM_Y + 0.14, 0.22)))
    ms.append(box(0.5, 0.06, 0.06, 'steel', oid=14).xf(T(0.3, 10.35, 0.22)))
    for j in range(3):
        ms.append(cyl(0.06, 0.03, 8, 'porc', oid=15).xf(T(0.5, 10.4 + j * 0.045, 0.22)))
    # 컷아웃 스위치(COS, 퓨즈)
    ms.append(box(0.05, 0.05, 0.4, 'steel', oid=16).xf(T(-0.75, 10.75, 0.35)))
    ms.append(cyl(0.035, 0.42, 8, 'porc', oid=17).xf(chain(T(-0.75, 10.75, 0.55), Rz(0.25))))
    ms.append(cyl(0.025, 0.3, 6, 'dark', oid=18).xf(chain(T(-0.70, 10.75, 0.6), Rz(0.25))))
    # 변압기 받침 밴드(전주에 감김) + 걸이
    for y in (TH0 + 0.18, TH1 - 0.14):
        r = POLE_R0 + (POLE_R1 - POLE_R0) * y / POLE_H
        ms.append(tube(r + 0.025, r, 0.06, 16, 'steel', y0=y, oid=19))
        ms.append(box(0.06, 0.06, C[2] - TR - r + 0.04, 'steel', oid=19).xf(T(0, y + 0.03, (r + C[2] - TR) / 2)))
    # 집: 벽, 창(불 켜짐), 지붕
    hx_, hz_ = HOUSE[0], HOUSE[2]
    ms.append(box(3.0, 2.6, 2.6, 'housew', oid=40).xf(T(hx_, 1.3, hz_)))
    ms.append(extrude([(-1.7, 0.0), (1.7, 0.0), (0.0, 1.3)], 3.0, 'roof', oid=41).xf(T(hx_, 2.6, hz_)))
    for dx in (-0.7, 0.6):
        ms.append(box(0.7, 0.8, 0.04, 'win', emit=True, pattern=house_win, oid=42, outline=False).xf(T(hx_ + dx, 1.5, hz_ + 1.31)))
        ms.append(box(0.06, 0.86, 0.06, 'housew', oid=46).xf(T(hx_ + dx, 1.5, hz_ + 1.33)))
    for dz in (-0.5, 0.6):
        ms.append(box(0.04, 0.8, 0.7, 'win', emit=True, pattern=house_win, oid=43, outline=False).xf(T(hx_ - 1.51, 1.5, hz_ + dz)))
    ms.append(box(0.04, 1.6, 0.8, 'roof', oid=44).xf(T(hx_ + 1.51, 0.8, hz_ + 0.4)))   # 문
    ms.append(box(0.1, 0.4, 0.1, 'dark', oid=45).xf(T(hx_ - 1.55, 2.3, hz_ + 0.1)))     # 인입 애자 받침
    _ST['out'] = [m for m in ms if m is not None]
    return _ST['out']

def tank_meshes(clipz=None):
    """회색 원통 통 + 뚜껑 + 부싱. clipz: 이 z보다 앞(카메라 쪽)은 잘라냄."""
    clip = None if clipz is None else ((0, 0, 1), clipz)
    ms = []
    prof = [(0.0, TH0 - 0.02), (TR - 0.02, TH0 - 0.02), (TR, TH0), (TR, TH1 - 0.03), (TR + 0.02, TH1 - 0.02), (TR + 0.02, TH1 + 0.02),
            (TR - 0.06, TH1 + 0.07), (0.0, TH1 + 0.09)]
    ms.append(lathe(prof, 28, 'tank', clip=clip, cap='tankin', oid=60).xf(T(C[0], 0, C[2])))
    # 냉각용 테 띠 2개
    for y in (TH0 + 0.2, TH0 + 0.56):
        ms.append(tube(TR + 0.012, TR - 0.004, 0.025, 28, 'tank', y0=y, clip=clip, cap='tankin', oid=61).xf(T(C[0], 0, C[2])))
    # 걸이 고리(뚜껑 옆)
    for s in (-1, 1):
        ms.append(box(0.05, 0.08, 0.02, 'tank', oid=62, clip=clip).xf(T(C[0] + s * (TR + 0.02), TH1 - 0.06, C[2])))
    # 1차 부싱(뚜껑 위, 자기 갓 4단)
    bx, bz = HV_TOP[0], HV_TOP[2]
    ms.append(cyl(0.03, 0.06, 8, 'dark', oid=63).xf(T(bx, TH1 + 0.1, bz)))
    for j in range(4):
        ms.append(cyl(0.05 - 0.004 * j, 0.025, 10, 'porc', oid=64).xf(T(bx, TH1 + 0.14 + j * 0.04, bz)))
    ms.append(cyl(0.022, 0.18, 8, 'porc', oid=64).xf(T(bx, TH1 + 0.2, bz)))
    ms.append(cyl(0.012, 0.04, 6, 'brass', oid=65).xf(T(bx, HV_TOP[1] - 0.01, bz)))
    # 2차 부싱(옆면 위쪽, 검정 3개)
    for p in LV:
        ms.append(cyl(0.022, 0.07, 8, 'black', oid=66).xf(chain(T(p[0] - 0.03, p[1], p[2]), Rz(math.pi / 2))))
        ms.append(cyl(0.01, 0.03, 6, 'brass', oid=67).xf(chain(T(p[0] + 0.015, p[1], p[2]), Rz(math.pi / 2))))
    # 명판
    ms.append(box(0.12, 0.08, 0.01, 'white', oid=68, clip=clip).xf(chain(T(C[0] + TR * math.sin(-0.5), 9.05, C[2] + TR * math.cos(-0.5) + 0.004), Ry(-0.5))))
    return ms

def lam_pat(Pw):
    # 위·옆 면에 보이는 얇은 판 결(z 방향으로 쌓임)
    q = ((Pw[:, 2] - C[2]) / (CD / 7) + 50) % 1.0
    return np.where(q < 0.18, -1, 0)

def core_meshes():
    if 'core' in _ST: return _ST['core']
    ms = []
    nl = 7; th = CD / nl
    for k in range(nl):
        z = -CD / 2 + th * (k + 0.5)
        mat = 'lam' if k % 2 == 0 else 'lam2'
        oid = 100 + k
        for (sx, sy, x, y) in ((CA, CHh, XL, 0.0), (CA, CHh, XR, 0.0), (CW - 2 * CA, CA, 0.0, YT), (CW - 2 * CA, CA, 0.0, YB)):
            ms.append(box(sx, sy, th * 0.92, mat, oid=oid).xf(T(*P2(x, y, z))))
    # 철심 죔쇠(위·아래 앵글 + 볼트) — 실제 변압기처럼
    for y in (YT, YB):
        for zs in (-1, 1):
            ms.append(box(CW + 0.03, CA * 0.9, 0.012, 'steel', oid=120).xf(T(*P2(0, y, zs * (CD / 2 + 0.008)))))
        for x in (-0.09, 0.09):
            ms.append(cyl(0.007, CD + 0.05, 6, 'steel', oid=121).xf(chain(T(*P2(x, y, 0)), Rx(math.pi / 2))))
    # 받침 다리
    ms.append(box(CW + 0.06, 0.03, CD + 0.06, 'steel', oid=122).xf(T(*P2(0, -CHh / 2 - 0.015, 0))))
    _ST['core'] = ms
    return ms

def coil_meshes(hot_p=False, hot_s=False, flash_p=-1, flash_s=-1):
    ms = []
    y0 = -NP * P_PITCH / 2
    for k in range(NP):
        mat = 'cophot' if (hot_p or k == flash_p) else 'copper'
        ms.append(tube(P_RO, P_RI, P_H, 20, mat, y0=y0 + k * P_PITCH, oid=130 + k).xf(T(*P2(XL, 0, 0))))
    y0 = -NS * S_PITCH / 2
    for k in range(NS):
        mat = 'cophot' if (hot_s or k == flash_s) else 'copdk'
        ms.append(tube(S_RO, S_RI, S_H, 20, mat, y0=y0 + k * S_PITCH + (S_PITCH - S_H) / 2, oid=150 + k).xf(T(*P2(XR, 0, 0))))
    # 코일 틀(절연 보빈, 검정 판)
    for (x, r, h) in ((XL, P_RO, NP * P_PITCH), (XR, S_RO, NS * S_PITCH)):
        for s in (-1, 1):
            ms.append(cyl(r + 0.012, 0.008, 20, 'black', oid=160).xf(T(*P2(x, s * (h / 2 + 0.006), 0))))
    return ms

# =====================================================================
# 글자·2D 도구(270 해상도)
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
    _GM[key] = (ys, xs)
    return ys, xs

def ptext(img, s, x, y, col, size=15, box=True, center=False, border=None, bold=True):
    ys, xs = _glyphs(s, size, bold)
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
        for (oy, ox) in ((1, 0), (0, 1), (1, 1), (-1, 0), (0, -1)):
            Y = ys + y + oy; X = xs + x + ox; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W); img[Y[ok], X[ok]] = INK
    Y = ys + y; X = xs + x; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W)
    img[Y[ok], X[ok]] = col
    return w

def _pil(img): return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
def _back(img, im): img[:] = np.asarray(im, float)
def _c(v): return tuple(int(round(t)) for t in np.asarray(v, float))
INKC = _c(INK)

def tline(d, pts, col, w=2, ink=True):
    if ink: d.line(pts, fill=INKC, width=w + 2)
    d.line(pts, fill=_c(col), width=w)

def tarrow(d, x0, y0, x1, y1, col, w=3, head=None, ink=True):
    head = head or (w * 2 + 3)
    a = math.atan2(y1 - y0, x1 - x0); ca, sa = math.cos(a), math.sin(a)
    bx, by = x1 - head * ca, y1 - head * sa
    hw = head * 0.8
    tri = [(x1, y1), (bx - hw * sa, by + hw * ca), (bx + hw * sa, by - hw * ca)]
    if ink:
        d.line([(x0, y0), (bx, by)], fill=INKC, width=w + 2)
        for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            d.polygon([(px + ox, py + oy) for px, py in tri], fill=INKC)
    d.line([(x0, y0), (bx + ca, by + sa)], fill=_c(col), width=w)
    d.polygon(tri, fill=_c(col))

def callout(img, s, tx, ty, px, py, col):
    im = _pil(img); d = ImageDraw.Draw(im)
    tline(d, [(tx, ty), (px, py)], np.asarray(col) * 0.85, w=1)
    d.rectangle([px - 2, py - 2, px + 2, py + 2], fill=INKC); d.rectangle([px - 1, py - 1, px + 1, py + 1], fill=_c(col))
    _back(img, im)
    ptext(img, s, tx, ty - 9, col, 15, box=True, center=True)

def star(img, x, y, k, col=None, r0=3, r1=10):
    """박 강세 별: k 0→1 동안 퍼짐."""
    col = hx('fee761') if col is None else col
    im = _pil(img); d = ImageDraw.Draw(im)
    r = r0 + (r1 - r0) * k; ri = r * 0.45
    for a in np.linspace(0, 2 * math.pi, 8, endpoint=False):
        L = r if int(round(a / (math.pi / 4))) % 2 == 0 else r * 0.65
        tline(d, [(x + ri * math.cos(a), y + ri * math.sin(a)), (x + L * math.cos(a), y + L * math.sin(a))], col, w=2)
    _back(img, im)

def battery(img, x, y):
    """건전지(직류 전원) 아이콘: 가로 원통, + 단자, 띠."""
    w, h = 54, 26
    img[y - 2:y + h + 2, x - 2:x + w + 8] = INK
    img[y:y + h, x:x + w] = hx('262b44')
    img[y:y + h, x + 34:x + w] = hx('feae34')
    img[y + 3:y + 6, x:x + w] = hx('5a6988'); img[y + 3:y + 6, x + 34:x + w] = hx('fee761')
    img[y + h - 5:y + h - 2, x:x + w] = hx('181425'); img[y + h - 5:y + h - 2, x + 34:x + w] = hx('be4a2f')
    img[y + 8:y + h - 8, x + w:x + w + 6] = hx('c0cbdc')
    ptext(img, '+', x + 40, y + 5, hx('181425'), 15, box=False, bold=True) if False else None
    img[y + 12:y + 14, x + 40:x + 48] = hx('181425'); img[y + 9:y + 17, x + 43:x + 45] = hx('181425')
    img[y + 12:y + 14, x + 8:x + 16] = hx('c0cbdc')
    ptext(img, '건전지', x + w // 2 + 2, y + h + 8, hx('ffffff'), 15, box=True, center=True, border=hx('e43b44'))

def proj1(cam, P):
    S_, _ = cam.proj(np.asarray(P, float)[None]); return S_[0]

def wire(fr, P, col, size=1, tol=0.02, step=0.4):
    """깊이 비교하는 3D 폴리라인."""
    P = np.asarray(P, float)
    for i in range(len(P) - 1):
        S0, _ = fr.cam.proj(P[i]); S1, _ = fr.cam.proj(P[i + 1])
        n = int(max(abs(S1[0] - S0[0]), abs(S1[1] - S0[1])) / step) + 2
        t = np.linspace(0, 1, n)[:, None]
        Q = P[i][None] * (1 - t) + P[i + 1][None] * t
        Sx, Zz = fr.cam.proj(Q)
        H, W = fr.col.shape[:2]
        for oy in range(size):
            for ox in range(size):
                x = np.round(Sx[:, 0]).astype(int) + ox; y = np.round(Sx[:, 1]).astype(int) + oy
                ok = (x >= 0) & (x < W) & (y >= 0) & (y < H)
                ok[ok] &= Zz[ok] <= fr.z[y[ok], x[ok]] + tol
                fr.col[y[ok], x[ok]] = col

def visible(fr, P, tol=0.01):
    S_, Z_ = fr.cam.proj(np.asarray(P, float)[None]); x, y = int(round(S_[0][0])), int(round(S_[0][1]))
    H, W = fr.col.shape[:2]
    if not (0 <= x < W and 0 <= y < H): return False
    return Z_[0] <= fr.z[y, x] + tol

# =====================================================================
# 전선(바깥)
# =====================================================================
def line_wires(fr, wide=False):
    cw = hx('8b9bb4')
    if wide:     # 선로(앞뒤로 길게): 정면 화면에선 화면을 세로로 가로지르므로 넓은 화면에서만
        for x in (-1.05, 0.0, 1.05):
            y = ARM_Y + 0.27
            wire(fr, [(x, y, -30), (x, y, 30)], cw)
        wire(fr, [(0.5, 10.53, -30), (0.5, 10.53, 30)], hx('5a6988'))    # 중성선
    # 상(-1.05) → 컷아웃 → 1차 부싱
    wire(fr, sag((-1.05, ARM_Y + 0.27, 0.22), (-0.80, 10.97, 0.6), 0.08, 10), cw)
    wire(fr, sag((-0.64, 10.55, 0.62), HV_TOP, 0.12, 16), cw)
    # 2차 → 집(인입선 3가닥, 처짐)
    hp = HOUSE + np.array([-1.56, 2.45, 0.1])
    for j, p in enumerate(LV):
        q = hp + np.array([0, 0.05 * (j - 1), 0.06 * (j - 1)])
        wire(fr, sag(p + np.array([0.03, 0, 0]), q, 0.45, 30), hx('262b44') if j != 1 else hx('3a4466'))
    # 접지선(통 → 전주 따라 아래)
    wire(fr, [(C[0] - TR - 0.01, TH0 + 0.1, C[2]), (-0.05, TH0 - 0.2, POLE_R1 + 0.06), (-0.05, 2.0, POLE_R0 + 0.03)], hx('63c74d'))

# =====================================================================
# 카메라
# =====================================================================
def oshot(target, yaw, elev, half):
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    fov = 2 * math.degrees(math.atan(half / 20.0))
    return (tuple(np.asarray(target, float) + d * 20.0), tuple(target), fov)

SHOT = {
    'wide': oshot((1.0, 7.3, 1.0), -45, 30, 9.8),
    'wide2': oshot((0.7, 6.4, 0.7), -45, 30, 8.4),
    'mid': oshot((0.1, 9.3, 0.5), -45, 30, 1.6),
    'close': oshot((0.0, 9.36, C[2]), 0, 14.4775, 0.78),
    'core': oshot((0.0, 9.245, C[2]), 0, 14.4775, 0.80),
}
def drift(sh, t, ax=0.01, ay=0.008):
    e, tg, fv = sh
    o = np.array([ax * math.sin(t * 0.7), ay * math.sin(t * 0.53 + 1.0), 0.0])
    return (tuple(np.asarray(e) + o), tuple(np.asarray(tg) + o), fv)
def camof(sh): return Cam(sh[0], sh[1], fov=sh[2])
def blend(a, b, k):
    e = ease(k)
    return (tuple(lerp(a[0], b[0], e)), tuple(lerp(a[1], b[1], e)), float(lerp(a[2], b[2], e)))

def rend(ms, cam): return render(ms, cam, M, bg=BG)

def sky_stars(img, t):
    H, W = img.shape[:2]
    i = np.arange(70)
    xs = (hash01(i, 1) * W).astype(int); ys = (hash01(i, 2) * 300).astype(int)
    tw_ = hash01(i, 3 + math.floor(t * 4) * 0.37) > 0.25
    for x, y, on in zip(xs, ys, tw_):
        if on and (img[y, x] == BG).all(): img[y, x] = hx('c0cbdc') if (x + y) % 3 else hx('5a6988')

# =====================================================================
# 물리 상태
# =====================================================================
def ac_state(ph):
    """자속(=자화 전류) sin, 2차 전압 ∝ dΦ/dt = cos."""
    return math.sin(2 * math.pi * ph), math.cos(2 * math.pi * ph)

def dc_state(u, beat):
    """스위치를 박 0에서 켬: 자속은 금방 차오른 뒤 일정 → 2차 전압은 켜는 순간만 잠깐, 그 뒤 0."""
    tau = 0.06
    flux = 1 - math.exp(-u / tau)
    v2 = math.exp(-u / tau) if u < 0.4 else 0.0
    return flux, v2

# =====================================================================
# 통 안 원리 장면(공통)
# =====================================================================
def loop_pts():
    """철심 앞면 중앙선(자속 길): 왼쪽 다리 위로 → 위 요크 오른쪽 → 오른쪽 다리 아래 → 아래 요크 왼쪽(Φ>0)."""
    zf = CD / 2 + 0.004
    return [P2(XL, YB, zf), P2(XL, YT, zf), P2(XR, YT, zf), P2(XR, YB, zf), P2(XL, YB, zf)]

def flux_arrows(fr, img, flux, u, beat, strength=1.0, moving=True):
    pts = np.array(loop_pts())
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1); L = seg.sum()
    gap = L / 8
    sgn = 1 if flux >= 0 else -1
    mag = abs(flux)
    if mag < 0.06: return
    within = (u % beat) / beat if moving else 0.0
    off = (within * gap * 1.6) % gap
    im = _pil(img); d = ImageDraw.Draw(im)
    fl = math.exp(-(u % beat) / 0.10) if moving else 0
    col = hx('ffffff') if fl > 0.5 else hx('2ce8f5')
    hl = 5 + 6 * mag * strength
    for k in range(8):
        s = (k * gap + off * sgn) % L
        # s 위치 찾기
        acc = 0; j = 0
        while j < len(seg) - 1 and acc + seg[j] < s: acc += seg[j]; j += 1
        a = pts[j] + (pts[j + 1] - pts[j]) * ((s - acc) / seg[j])
        dirw = (pts[j + 1] - pts[j]) / seg[j] * sgn
        yl = a[1] - (C[1] - 0.06)
        if j in (0, 2) and abs(yl) < (NP * P_PITCH if j == 0 else NS * S_PITCH) / 2 + 0.015: continue   # 코일 속(안 보임)
        if not visible(fr, a, 0.012): continue
        p0 = proj1(fr.cam, a - dirw * 0.02); p1 = proj1(fr.cam, a + dirw * 0.02)
        dv = p1 - p0; n = np.linalg.norm(dv) + 1e-9; dv /= n
        c0 = (p0 + p1) / 2
        tarrow(d, c0[0] - dv[0] * hl, c0[1] - dv[1] * hl, c0[0] + dv[0] * hl, c0[1] + dv[1] * hl, col, w=3, head=int(4 + 3 * mag))
    _back(img, im)

def coil_current_dots(fr, img, which, cur, u, beat, col, moving=True):
    """코일 앞쪽 반원 위를 흐르는 전류 알갱이. cur 부호 = 방향, 크기 = 밝기."""
    if abs(cur) < 0.05: return
    if which == 'p': x, n, pitch, r, h = XL, NP, P_PITCH, P_RO + 0.003, P_H
    else: x, n, pitch, r, h = XR, NS, S_PITCH, S_RO + 0.003, S_H
    y0 = -n * pitch / 2
    sgn = 1 if cur > 0 else -1
    base = (u % beat) / beat if moving else (u * 0.6) % 1.0
    for k in range(n):
        yc = y0 + k * pitch + (pitch - h) / 2 + h / 2 if which == 's' else y0 + k * P_PITCH + P_H / 2
        nd = 3
        for j in range(nd):
            a = ((j / nd + sgn * base * 0.9 + k * 0.13) % 1.0) * math.pi       # 0..π: 앞쪽 반원(오른쪽 → 왼쪽)
            P = P2(x + r * math.cos(a), yc, r * math.sin(a))
            p = proj1(fr.cam, P)
            sz = 2
            xx, yy = int(round(p[0])), int(round(p[1]))
            if 0 <= xx < 268 and 0 <= yy < 478:
                img[yy - 1:yy - 1 + sz + 1, xx - 1:xx - 1 + sz + 1] = INK
                img[yy:yy + sz - 1 + (1 if sz == 3 else 0), xx:xx + sz - 1 + (1 if sz == 3 else 0)] = col

def inner_leads(fr, img, i_on=True):
    """코일 끝 → 부싱 리드선."""
    cp = hx('feae34'); cs = hx('d77643')
    ytop_p = NP * P_PITCH / 2; ybot_p = -ytop_p
    wire(fr, [P2(XL - P_RO * 0.7, ytop_p, 0.02), P2(XL - 0.05, YT + 0.08, 0.0), HV_TOP - np.array([0, 0.30, 0])], cp, size=2)
    wire(fr, [P2(XL - P_RO * 0.7, ybot_p, 0.02), P2(-CW / 2 - 0.03, ybot_p - 0.02, 0.0), np.array([C[0] - TR + 0.01, P2(0, ybot_p - 0.04)[1], C[2] - 0.03])], cp, size=2)
    ytop_s = NS * S_PITCH / 2; ybot_s = -ytop_s
    for j, (yy, p) in enumerate(((ytop_s, LV[0]), (0.0, LV[1]), (ybot_s, LV[2]))):
        wire(fr, [P2(XR + S_RO * 0.8, yy, 0.0), P2(CW / 2 + 0.04, yy, 0.0), np.array([TR - 0.01 + C[0], p[1], p[2]])], cs, size=2)

def inside_scene(cx, cam, clipz, hot_s=False, flash_p=-1, flash_s=-1, extra=None, full=False):
    out = outdoor() if full else [m for m in outdoor() if m.oid not in (900, 901, 40, 41, 42, 43, 44, 45, 46)]   # 가까이선 먼 배경 뺌
    ms = list(out) + tank_meshes(clipz) + core_meshes() + coil_meshes(False, hot_s, flash_p, flash_s)
    if extra: ms += extra
    fr = rend(ms, cam)
    return fr

def wave_panel(img, cx, mode, flux_fn, v2_fn, x0=14, y0=PANEL_Y, w=242, h=PANEL_H):
    """아래 작은 그래프: 자속 Φ(하늘색), 2차 전압(주황). 가운데 세로선 = 지금. 박마다 눈금."""
    img[y0 - 2:y0 + h + 2, x0 - 2:x0 + w + 2] = INK
    img[y0 - 1:y0 + h + 1, x0 - 1:x0 + w + 1] = hx('3a4466')
    img[y0:y0 + h, x0:x0 + w] = hx('0e1222')
    ym = y0 + h // 2 + 6
    amp = (h - 18) // 2
    img[ym, x0 + 2:x0 + w - 2] = hx('262b44')
    xc = x0 + w - 16
    span = 1.5          # 화면 폭에 담는 주기 수
    xs = np.arange(x0 + 2, x0 + w - 2)
    tt = (xs - xc) / (w - 4) * span        # 지금부터 몇 주기 떨어졌나
    # 박(반 주기) 눈금
    for xi, tv in zip(xs, tt):
        g = cx.mt + tv
        if mode == 'ac' and abs(((g * 2) % 1.0) - 0) < span / (w - 4) * 2 * 0.5:
            img[y0 + 14:y0 + h - 2:2, xi] = hx('3a4466')
    pts_f = []; pts_v = []
    for xi, tv in zip(xs, tt):
        if tv > 0: break
        f = flux_fn(tv); v = v2_fn(tv)
        pts_f.append((xi, ym - f * amp)); pts_v.append((xi, ym - v * amp))
    im = _pil(img); d = ImageDraw.Draw(im)
    if len(pts_v) > 1: d.line(pts_v, fill=_c(hx('f77622')), width=2)
    if len(pts_f) > 1: d.line(pts_f, fill=_c(hx('2ce8f5')), width=2)
    _back(img, im)
    img[y0 + 12:y0 + h - 1, xc] = hx('ffffff')
    f = flux_fn(0.0); v = v2_fn(0.0)
    for (val, col) in ((v, hx('f77622')), (f, hx('2ce8f5'))):
        yy = int(round(ym - val * amp)); img[yy - 2:yy + 3, xc - 2:xc + 3] = INK; img[yy - 1:yy + 2, xc - 1:xc + 2] = col
    ptext(img, '자속 Φ', x0 + 6, y0 + 3, hx('2ce8f5'), 12, box=False)
    ptext(img, '2차 전압', x0 + 70, y0 + 3, hx('f77622'), 12, box=False)

# =====================================================================
# 1. 실제 속도: 전봇대
# =====================================================================
def draw_real(cx):
    k = cx.u / cx.seg_len
    sh = blend(SHOT['wide'], SHOT['wide2'], k)
    cam = camof(drift(sh, cx.t, 0.05, 0.03))
    fr = rend(list(outdoor()) + tank_meshes(None), cam)
    img = fr.col
    sky_stars(img, cx.t)
    line_wires(fr, wide=True)
    # 60Hz 웅~ : 통 둘레 떨림 줄(매 프레임 바뀜 = 실제로는 눈에 안 보일 만큼 빠름)
    pc = proj1(cam, C + np.array([0, 0.1, 0]))
    rnd = hash01(np.arange(12), cx.fi * 0.731 + 1)
    im = _pil(img); d = ImageDraw.Draw(im)
    for s in (-1, 1):
        for j in range(3):
            xx = pc[0] + s * (16 + j * 6 + rnd[j] * 2)
            pts = [(xx + (2 if (i + cx.fi) % 2 else -2) * (1 - j * 0.25), pc[1] - 10 + i * 4) for i in range(6)]
            d.line(pts, fill=_c(hx('2ce8f5') if j == 0 else hx('124e89')), width=1)
    _back(img, im)
    # 인입선을 따라 반짝이는 전기(실제 속도: 매 프레임 자리가 뜀)
    hp = HOUSE + np.array([-1.56, 2.45, 0.1])
    P = sag(LV[1] + np.array([0.03, 0, 0]), hp, 0.45, 30)
    for j in range(5):
        q = P[int(rnd[j + 3] * 29)]
        p = proj1(cam, q); img[int(p[1]) - 1:int(p[1]) + 1, int(p[0]) - 1:int(p[0]) + 1] = hx('fee761')
    # 박 강세: 통에 노란 별
    if cx.beat_since < 0.14:
        star(img, pc[0] + 14, pc[1] - 16, cx.beat_since / 0.14)
    # 이름표
    pv = proj1(cam, HV_TOP); ph = proj1(cam, HOUSE + np.array([0, 3.6, 0]))
    if cx.u < 4 * cx.beat:
        pw = proj1(cam, (-0.6, ARM_Y + 0.27, 0.22 + 0.9))
        callout(img, '22,900V 선', max(48, pw[0] - 64), max(178, pw[1] + 12), *pw, hx('2ce8f5'))
        callout(img, '주상변압기', pc[0] - 58, pc[1] + 52, pc[0] - 10, pc[1] + 4, hx('e6ecf4'))
    else:
        callout(img, '집 220V', ph[0] + 10, ph[1] - 40, ph[0], ph[1], hx('feae34'))
        callout(img, '주상변압기', pc[0] - 58, pc[1] + 52, pc[0] - 10, pc[1] + 4, hx('e6ecf4'))
    cx.tag_xy = None
    return img

# =====================================================================
# 2. 잘라 보기
# =====================================================================
def draw_cut(cx):
    b = cx.beat; u = cx.u; nb = u / b
    if nb < 2:
        cam = glide_cam(drift(SHOT['wide2'], cx.t), drift(SHOT['mid'], cx.t), nb / 2)     # 0~2박(1초) 천천히
    else:
        cam = glide_cam(drift(SHOT['mid'], cx.t), drift(SHOT['close'], cx.t), (nb - 2) / 2)   # 2~4박(1초) 천천히 돌아 들어감
    # 잘라내는 면: 박 2~4 동안 앞에서 가운데로
    kc = ease((nb - 2.2) / 1.6)
    clipz = None if nb < 2.2 else C[2] + TR + 0.05 - (TR + 0.05) * kc
    phi, v2 = ac_state(cx.ph)
    on = nb >= 4
    hot = on and cx.beat_since < 0.13
    flash_p = -1
    if 8 <= nb < 10: flash_p = int(((nb - 8) / 2) * NP) % NP
    fr = inside_scene(cx, cam, clipz, hot_s=hot, flash_p=flash_p, full=nb < 2,   # 먼 배경은 박(2박째, 돌기 시작) 위에서 뺌
                     
                      flash_s=(int(((nb - 10) / 2) * NS) % NS) if nb >= 10 else -1)
    img = fr.col
    sky_stars(img, cx.t)
    line_wires(fr, wide=nb < 2)
    if nb >= 3:
        inner_leads(fr, img)
    if on:
        flux_arrows(fr, img, phi, u, b, strength=0.8)
        coil_current_dots(fr, img, 'p', phi, u, b, hx('fee761'))
        coil_current_dots(fr, img, 's', v2, u, b, hx('feae34'))
    # 박 강세
    if cx.beat_since < 0.14:
        k = cx.beat_since / 0.14
        if nb < 3: p = proj1(cam, C + np.array([0.15, 0.3, TR]))
        else: p = proj1(cam, P2(XR + S_RO, NS * S_PITCH / 2, 0.05))
        star(img, p[0], p[1], k)
    pc = proj1(cam, P2(0, YT, CD / 2))
    if 4 <= nb < 8:
        callout(img, '철심(규소강판)', 120, 180 if pc[1] > 230 else max(180, pc[1] - 50), pc[0], pc[1], hx('aab4ca'))
        # 확대경: 얇은 판이 쌓인 모습
        magnifier(img, lam_inset(), 214, 210, 38, src_xy=(int(proj1(cam, P2(XR, YT + CA / 2, 0))[0]), int(proj1(cam, P2(XR, YT + CA / 2, 0))[1])))
    elif nb >= 8:
        pp = proj1(cam, P2(XL - P_RO, 0.05, 0.03)); ps = proj1(cam, P2(XR + S_RO, -0.05, 0.03))
        callout(img, f'1차 {NP}번', 46, 176, pp[0], pp[1], hx('feae34'))
        if nb >= 10: callout(img, f'2차 {NS}번', 220, 176, ps[0], ps[1], hx('d77643'))
    cx.tag_xy = TAG_XY if nb >= 3 else None
    return img

def lam_inset():
    if 'lami' in _ST: return _ST['lami']
    cam = Cam((1.2, 1.0, 1.6), (0, 0, 0), fov=30, W=84, H=84)
    ms = []
    for k in range(7):
        ms.append(box(1.2, 0.9, 0.10, 'lam' if k % 2 == 0 else 'lam2', oid=10 + k).xf(T(0, 0, -0.42 + k * 0.14)))
    _ST['lami'] = render(ms, cam, M, bg=hx('0c1226')).col
    return _ST['lami']

# =====================================================================
# 3. 자속
# =====================================================================
def labels_pv(img, cam, vp, vs, show=True):
    pp = proj1(cam, P2(XL - P_RO, 0.0, 0.03)); ps = proj1(cam, P2(XR + S_RO, 0.0, 0.03))
    return pp, ps

def draw_flux(cx):
    b = cx.beat; u = cx.u; nb = u / b
    cam = glide_cam(drift(SHOT['close'], cx.t), drift(SHOT['core'], cx.t), nb / 2)   # 0~2박(1초) 천천히
    phi, v2 = ac_state(cx.ph)
    hot = cx.beat_since < 0.13
    fr = inside_scene(cx, cam, C[2], hot_s=hot)
    img = fr.col
    sky_stars(img, cx.t)
    line_wires(fr)
    inner_leads(fr, img)
    flux_arrows(fr, img, phi, u, b)
    coil_current_dots(fr, img, 'p', phi, u, b, hx('fee761'))
    coil_current_dots(fr, img, 's', v2, u, b, hx('feae34'))
    # 박마다 2차 코일에 별(전압 최대 순간) + 자속 방향 바뀜
    if cx.beat_since < 0.14:
        k = cx.beat_since / 0.14
        p = proj1(cam, P2(XR + S_RO, 0.0, 0.05)); star(img, p[0] + 6, p[1], k)
        p = proj1(cam, P2(0, YT, CD / 2)); star(img, p[0], p[1], k, hx('2ce8f5'), 3, 8)
    # 1차/2차 라벨
    pp = proj1(cam, P2(XL - P_RO, NP * P_PITCH / 2 - 0.01, 0.03)); ps = proj1(cam, P2(XR + S_RO, NS * S_PITCH / 2 - 0.02, 0.03))
    callout(img, '1차', 30, 170, pp[0], pp[1], hx('fee761'))
    callout(img, '2차', 240, 170, ps[0], ps[1], hx('f77622'))
    mt0 = cx.mt
    wave_panel(img, cx, 'ac', lambda tv: math.sin(2 * math.pi * (mt0 + tv)), lambda tv: math.cos(2 * math.pi * (mt0 + tv)))
    cx.tag_xy = TAG_XY
    return img

# =====================================================================
# 4. 직류
# =====================================================================
def draw_dc(cx):
    b = cx.beat; u = cx.u; nb = u / b
    cam = camof(drift(SHOT['core'], cx.t))
    phi, v2 = dc_state(u, b)
    fr = inside_scene(cx, cam, C[2], hot_s=abs(v2) > 0.6)
    img = fr.col
    sky_stars(img, cx.t)
    line_wires(fr)
    inner_leads(fr, img)
    flux_arrows(fr, img, phi, u, b, moving=False)
    coil_current_dots(fr, img, 'p', 1.0, u, b, hx('fee761'), moving=False)
    if abs(v2) > 0.05: coil_current_dots(fr, img, 's', v2, u, b, hx('feae34'))
    pp = proj1(cam, P2(XL - P_RO, NP * P_PITCH / 2 - 0.01, 0.03)); ps = proj1(cam, P2(XR + S_RO, NS * S_PITCH / 2 - 0.02, 0.03))
    # 건전지(직류) 아이콘
    battery(img, 14, 158)
    # 2차 전압 표시: 0V (박마다 빨간 고리)
    k = cx.beat_since / b
    ring = cx.beat_since < 0.16
    col0 = hx('ffffff') if ring else hx('e43b44')
    callout(img, '1차', 104, 172, pp[0], pp[1], hx('fee761'))
    ptext(img, '2차 0V', 222, 162 - (3 if ring else 0), col0, 15, center=True, border=hx('e43b44'))
    if ring:
        star(img, ps[0] + 8, ps[1], cx.beat_since / 0.16, hx('e43b44'), 3, 11)
    if nb < 0.6:
        p = proj1(cam, P2(XR + S_RO, 0, 0.05)); star(img, p[0] + 6, p[1], min(1, nb / 0.6), hx('fee761'), 4, 14)
    mt_u = u
    wave_panel(img, cx, 'dc', lambda tv: dc_state(max(0.0, u + tv * 1.0 * 1.0), b)[0] if u + tv >= 0 else 0.0,
               lambda tv: dc_state(u + tv, b)[1] if u + tv >= 0 else 0.0)
    ptext(img, '변화 없음 → 0V', 135, PANEL_Y - 20, hx('ffffff'), 12, center=True, border=hx('e43b44'))
    cx.tag_xy = TAG_XY
    return img

# =====================================================================
# 5. 권수비
# =====================================================================
def draw_ratio(cx):
    b = cx.beat; u = cx.u; nb = u / b
    cam = camof(drift(SHOT['core'], cx.t))
    phi, v2 = ac_state(cx.ph)
    hot = cx.beat_since < 0.13
    flash_p = int((nb % 4) / 4 * NP) if nb < 4 else -1
    flash_s = int(((nb - 4) % 4) / 4 * NS) if 4 <= nb < 8 else -1
    fr = inside_scene(cx, cam, C[2], hot_s=hot and nb >= 8, flash_p=flash_p, flash_s=flash_s)
    img = fr.col
    sky_stars(img, cx.t)
    line_wires(fr)
    inner_leads(fr, img)
    flux_arrows(fr, img, phi, u, b)
    coil_current_dots(fr, img, 'p', phi, u, b, hx('fee761'))
    coil_current_dots(fr, img, 's', v2, u, b, hx('feae34'))
    pp = proj1(cam, P2(XL - P_RO, NP * P_PITCH / 2 - 0.01, 0.03)); ps = proj1(cam, P2(XR + S_RO, NS * S_PITCH / 2 - 0.02, 0.03))
    pop = 3 if cx.beat_since < 0.1 else 0
    callout(img, '1차 13,200V', 62, 170 - (pop if nb < 4 else 0), pp[0], pp[1], hx('fee761'))
    callout(img, '2차 230V', 214, 170 - (pop if 4 <= nb < 8 else 0), ps[0], ps[1], hx('f77622'))
    if cx.beat_since < 0.14:
        k = cx.beat_since / 0.14
        if nb < 4: p = proj1(cam, P2(XL - P_RO, -NP * P_PITCH / 2 + (int(nb % 4) / 4) * NP * P_PITCH, 0.05))
        else: p = proj1(cam, P2(XR + S_RO, 0.0, 0.05))
        star(img, p[0], p[1], k)
    # 아래 식 판
    # 끝 마디(구독 판이 원본 y 292~400을 덮음)에는 식 판을 그 위로 올림
    x0, y0, w, h = (14, PANEL_Y, 242, PANEL_H) if nb < 8 else (14, 234, 242, 54)
    img[y0 - 2:y0 + h + 2, x0 - 2:x0 + w + 2] = INK
    img[y0 - 1:y0 + h + 1, x0 - 1:x0 + w + 1] = hx('feae34') if nb >= 8 else hx('3a4466')
    img[y0:y0 + h, x0:x0 + w] = hx('0e1222')
    if nb < 4:
        ptext(img, '1차 감은 수 Np', 135, y0 + 4, hx('fee761'), 15, box=False, center=True)
        ptext(img, '13,200V', 135, y0 + 22, hx('ffffff'), 22, box=False, center=True)
    elif nb < 8:
        ptext(img, 'Np : Ns ≈ 57 : 1', 135, y0 + 5, hx('feae34'), 15, box=False, center=True)
        ptext(img, '13,200 ÷ 57 ≈ 230V', 135, y0 + 27, hx('ffffff'), 15, box=False, center=True)
    else:
        sc = 20 + (2 if cx.beat_since < 0.1 else 0)
        for (xc, top, bot, col) in ((84, 'Vs', 'Vp', hx('f77622')), (186, 'Ns', 'Np', hx('fee761'))):
            ptext(img, top, xc, y0 + 3, col, sc, box=False, center=True)
            img[y0 + 26:y0 + 29, xc - 24:xc + 24] = hx('ffffff')
            ptext(img, bot, xc, y0 + 32, hx('ffffff'), sc, box=False, center=True)
        ptext(img, '=', 135, y0 + 16, hx('feae34'), 22, box=False, center=True)
    cx.tag_xy = TAG_XY
    return img

# =====================================================================
def draw3(cx):
    sid = cx.seg['id']
    return {'real': draw_real, 'cut': draw_cut, 'flux': draw_flux, 'dc': draw_dc, 'ratio': draw_ratio}[sid](cx)
