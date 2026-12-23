"""브레이크 편(2세대, 3D 도트). 유압 디스크 브레이크 + ABS.
실제 비율(1 = 0.1m): 타이어 225/45 R17(바깥 지름 634mm), 17인치 휠, 벤틸레이티드 디스크 지름 300mm·두께 28mm,
플로팅 캘리퍼(피스톤 지름 54mm, 슬라이드 핀 2개), 패드(마찰재 10mm + 철판 5mm), 허브 볼트 5개(PCD 114.3).
페달(지렛대 4:1) → 푸시로드 → 진공 부스터(지름 230mm) → 탠덤 마스터 실린더(보어 22mm) → 브레이크 관 → 캘리퍼.
패드·캘리퍼 움직임은 실제(0.1~0.3mm)보다 크게 보여 줌.
시간 구조·자막·효과음은 1세대 ep_brake와 같음(노래 s-brake, 92bpm 13마디)."""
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
LOOP_MODE = 'rewind'   # 첫 구간이 이야기(달리다 멈춤)라서 끝 1박은 첫 장면으로 되감기

# ---------- 쇼츠 화면 배치: 샷을 화면에서 px칸 위로(음수면 아래로) 평행 이동 ----------
def lift_shot(sh, px, H=480):
    """(eye, target, fov) 샷을 카메라 위쪽 방향으로 옮겨 그림이 화면에서 px칸 올라가게(정사영 도트 배율 기준)."""
    if not px: return sh
    e = np.asarray(sh[0], float); tg = np.asarray(sh[1], float); fv = sh[2]
    d = e - tg; dist = np.linalg.norm(d); f = -d / dist
    r = np.cross(f, (0.0, 1.0, 0.0)); r /= np.linalg.norm(r); up = np.cross(r, f)
    ortho = dist * math.tan(math.radians(fv) / 2); ppu = round((H / 2) / ortho * 2) / 2
    w = px / ppu
    return (tuple(e - up * w), tuple(tg - up * w), fv)
ABS_RATE = 15                        # 초당 최대 15번(위키백과 Anti-lock braking system)
REAL_PERIOD = 1 / ABS_RATE
STOP_S = 1.8                         # 첫 장면: 시속 60km에서 1.8초 만에 정지(약 0.95g)
CYCLE_BEATS = 1

def C(h): return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
SEGMENTS = [
    dict(id='real', bars=1, slow=4, label='실제 속도', sub='밟으면 바퀴가 멈춤',
         caps=[(0, '달리는 차를', '무엇이 멈출까?', 'What stops a car?')],
         tags=[(1, 4, '브레이크!|BRAKE', C('c83028'))]),
    dict(id='flow', bars=3, slow=4, label='압력 전달', sub='실제론 순식간',
         caps=[(0, '페달을 밟으면', '액체가 압력을 전달', 'Pedal pushes the fluid'),
               (4, '압력이 캘리퍼까지', '패드가 디스크를 꽉', 'Pressure clamps the pads'),
               (8, '발을 떼면 압력이', '빠지고 패드가 풀림', 'Release: pads let go')],
         tags=[t for k in range(3) for t in ((4 * k, 4 * k + 1, '1 밟기|PRESS', C('2a6ad0')),
                                              (4 * k + 1, 4 * k + 3, '2 패드가 꽉|CLAMP', C('c83028')),
                                              (4 * k + 3, 4 * k + 4, '3 놓기|RELEASE', C('6a7080')))]),
    dict(id='pascal', bars=2, slow=2, label='원리 확대', sub='파스칼의 원리',
         caps=[(0, '작게 밀어도', '면적 4배면 힘 4배', 'Area x4 = force x4'),
               (3, '압력은 액체 어디나', '똑같이 퍼지니까', "Pascal's law"),
               (6, '대신 큰 피스톤은', '조금만 움직인다', 'Big piston moves less')],
         tags=[(0, 8, '압력은 어디서나 같다|SAME PRESSURE', C('b0781c'))]),
    dict(id='clamp', bars=3, slow=4, label='확대 · 느리게', sub='패드와 디스크',
         caps=[(0, '패드가 디스크를 잡아', '움직임을 열로 바꿈', 'Friction: motion to heat'),
               (5, '디스크가 달아오르고', '날개·구멍으로 식힘', 'Vents cool the disc')],
         tags=[(0, 5, '마찰 → 열|FRICTION → HEAT', C('c8501c')), (5, 12, '바람이 열을 식힘|AIR COOLS IT', C('2a6ad0'))]),
    dict(id='lock', bars=1, slow=2, label='ABS 없으면', sub='바퀴가 잠김',
         caps=[(0, 'ABS 없으면 바퀴 잠김', '미끄러져 조향 불가', 'Locked wheel skids')],
         tags=[(0, 4, '잠김: 미끄러짐|LOCKED: SKID', C('c83028'))]),
    dict(id='abs', bars=3, slow=1, sub='ABS · 1박 = 1번',
         caps=[(0, 'ABS가 1초에 15번까지', '풀었다 잡았다', 'Up to 15 pulses a second'),
               (6, '바퀴가 계속 굴러서', '핸들로 피할 수 있다', 'Wheel grips, you steer')],
         tags=[(0, 12, 'ABS: 잡기·풀기 반복|GRIP · RELEASE', C('2a9a4a'))]),
]
SFX = {   # 세기는 음악 대비 낮게(트루 피크 -1dB 아래 유지)
    'real': [(0.0, 'whoosh', 0.42), (0.25, 'clunk', 0.38), (0.27, 'hiss', 0.38), (0.6, 'hiss', 0.21)],
    'flow': [(0.0, 'clunk', 0.38), (0.03, 'hiss', 0.25), (0.28, 'tick', 0.34), (0.75, 'hiss', 0.17)],
    'pascal': [(0.0, 'clunk', 0.29), (0.35, 'tick', 0.21)],
    'clamp': [(0.0, 'hit', 0.25), (0.25, 'hiss', 0.21), (0.5, 'hiss', 0.21), (0.75, 'hiss', 0.21)],
    'lock': [(0.0, 'hiss', 0.42), (0.5, 'hiss', 0.38)],
    'abs': [(0.0, 'tick', 0.34), (0.5, 'tick', 0.29)],
}

# ---------------- 재료 ----------------
M = dict(MATS)
M.update({
    'pad':   ramp('120c08', '21180f', '322619', '443424', '584632', '7a6650'),
    'fluid': ramp('2e1c04', '5a380a', '8a5810', 'b87818', 'd89a26', 'f0c050'),
    'fluidp': ramp('6a3404', 'a85a08', 'e08a10', 'ffb428', 'ffd858', 'fff6c0'),
    'asph':  ramp('14161e', '1e212b', '282c38', '323744', '3e4452', '565e70'),
    'glass': ramp('060a18', '0c1428', '14223e', '1e3458', '2e4e7c', '7aa4d8'),
    'plastic': ramp('2a2a26', '4a4a42', '6e6c60', '96927e', 'bcb8a0', 'ece8d4'),
    'rubber': ramp('060608', '0c0c10', '141418', '1c1c22', '26262e', '3a3a44'),
    'lens':  ramp('2a3040', '4a5468', '7a869e', 'aab6cc', 'd8e2f0', 'ffffff'),
    'amber': ramp('3a1a04', '6e3006', 'a8500a', 'e07a12', 'ffa630', 'ffe0a0'),
    'padc':  ramp('100a06', '3a2a1c', '4a3826', '5a4630', '6e5a40', '8a7458'),
    'flcap': ramp('2e1c04', 'a86c14', 'b87818', 'b07216', 'd89a26', 'f0c050'),
    'flcapp': ramp('6a3404', 'ffbe30', 'ffd858', 'ffc840', 'ffd858', 'fff6c0'),
    'plac':  ramp('2a2a26', '8e8a76', '9a9682', 'a6a28c', 'bcb8a0', 'ece8d4'),
    'rubc':  ramp('050507', '1a1a20', '202028', '23232b', '2c2c36', '40404c'),
    'cutr':  ramp('3a0e10', '6a2024', 'a04044', 'c86a6a', 'e89a96', 'ffd8d0'),
    'sens':  ramp('0a1a20', '103038', '18505c', '207888', '3aa8b8', '9ae8f0'),
})
M['_shiny'] = set(MATS['_shiny']) | {'lens', 'glass'}
GLOW = MATS['glow']; FIRE = MATS['fire']
FONT = ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', 14, index=1)
FONTS = ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', 13, index=1)

# ---------------- 치수(1 = 0.1 m) ----------------
RT = 3.17                     # 타이어 반지름(634mm/2)
RD, RDI = 1.50, 0.86          # 디스크 바깥·안 반지름
RPAD = 1.22                   # 패드 중심 반지름
G = 0.12                      # 패드 틈(보이게 키움)
HOLE_R = (1.06, 1.20, 1.34)   # 드릴 구멍 줄
YH_CUT = 2.1                  # 절개도에서 바퀴 중심 높이

# ---------------- 도구 ----------------
def align(d):
    """+y를 d 방향으로 돌리는 4x4."""
    d = np.asarray(d, float); d = d / np.linalg.norm(d); y = np.array([0, 1.0, 0])
    v = np.cross(y, d); c_ = float(y @ d); Mx = np.eye(4)
    if np.linalg.norm(v) < 1e-9:
        if c_ < 0: Mx[1, 1] = -1; Mx[0, 0] = -1
        return Mx
    vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    Mx[:3, :3] = np.eye(3) + vx + vx @ vx / (1 + c_)
    return Mx

def rod(a, b, r, mat, n=8, **kw):
    a = np.asarray(a, float); b = np.asarray(b, float); L = np.linalg.norm(b - a)
    return cyl(r, L, n, mat, y0=0.0, **kw).xf(chain(T(*a), align(b - a)))

def pipe(pts, r, mat, n=8, **kw):
    ms = []
    for i in range(len(pts) - 1): ms.append(rod(pts[i], pts[i + 1], r, mat, n, **kw))
    for p in pts[1:-1]: ms.append(sphere(r, n, mat, **kw).xf(T(*p)))
    return ms

def xclip(clip, Mx):
    if clip is None: return None
    R = Mx[:3, :3]; t = Mx[:3, 3]
    def one(c_):
        n = R @ np.asarray(c_[0], float); return (tuple(n), float(c_[1] + n @ t))
    return [one(c_) for c_ in clip] if isinstance(clip, list) else one(clip)

CAPOF = {'red': 'cutr', 'pad': 'padc', 'rubber': 'rubc', 'fluid': 'flcap', 'fluidp': 'flcapp', 'black': 'rubc', 'plastic': 'plac'}
def cut_all(ms, clip):
    out = []
    for m in ms:
        if m is None: continue
        if m.clip is None:
            m = m.copy(clip=clip, cap=CAPOF.get(m.mat, 'cut'))
        out.append(m)
    return out

def place(ms, Mx):
    out = []
    for m in ms:
        if m is None: continue
        m2 = m.xf(Mx); m2.clip = xclip(m.clip, Mx); out.append(m2)
    return out

def to_local(Mx):
    R = Mx[:3, :3]; t = Mx[:3, 3]
    return lambda Pw: (Pw - t) @ R

def shell_lathe(prof, th, n, mat, **kw):
    """두께 있는 회전체 껍데기(절개하면 벽만 단면)."""
    P = np.asarray(prof, float); N = []
    for i in range(len(P)):
        a = P[max(0, i - 1)]; b = P[min(len(P) - 1, i + 1)]; d = b - a; d /= np.linalg.norm(d) + 1e-9
        N.append((d[1], -d[0]))
    N = np.asarray(N); Q = P - N * th
    loop = list(map(tuple, P)) + list(map(tuple, Q[::-1])) + [tuple(P[0])]
    return lathe(loop, n, mat, close=False, **kw)

def ztube(r_out, r_in, z0, z1, n, mat, **kw):
    return tube(r_out, r_in, z1 - z0, n, mat, y0=z0, **kw).xf(Rx(math.pi / 2))
def zcyl(r, z0, z1, n, mat, **kw):
    return cyl(r, z1 - z0, n, mat, y0=z0, **kw).xf(Rx(math.pi / 2))
def zlathe(prof, n, mat, **kw):
    return lathe(prof, n, mat, **kw).xf(Rx(math.pi / 2))

def arcpoly(r0, r1, a0, a1, n=8):
    o = [(r1 * math.cos(a), r1 * math.sin(a)) for a in np.linspace(a0, a1, n)]
    i_ = [(r0 * math.cos(a), r0 * math.sin(a)) for a in np.linspace(a1, a0, n)]
    return o + i_

# ---------------- 바퀴 쪽(조립 좌표: 원점 허브 중심, 차축 z, 바깥 +z, 위 +y) ----------------
_cache = {}
def cached(key, fn):
    if key not in _cache: _cache[key] = fn()
    return _cache[key]

def tyre_mesh():
    prof = [(2.18, -0.98), (2.40, -1.08), (2.70, -1.15), (2.95, -1.13), (3.09, -1.03), (3.16, -0.86), (3.17, -0.4),
            (3.17, 0.4), (3.16, 0.86), (3.09, 1.03), (2.95, 1.13), (2.70, 1.15), (2.40, 1.08), (2.18, 0.98)]
    return zlathe(prof, 60, 'rubber', close=False, oid=10)

def tread_pat(loc, ang):
    def f(Pw):
        P = loc(Pw); r = np.hypot(P[:, 0], P[:, 1]); th = np.arctan2(P[:, 1], P[:, 0]) - ang; z = P[:, 2]
        tread = r > 3.13
        gro = tread & ((np.abs(np.abs(z) - 0.42) < 0.08) | (np.abs(z) < 0.05))
        sip = tread & (((th * 56 / (2 * math.pi)) % 1) < 0.16) & (np.abs(z) > 0.12) & (np.abs(z) < 0.78)
        side = (r > 2.55) & (r < 2.75) & (z > 1.0)
        let = side & (((th * 70 / (2 * math.pi)) % 1) < 0.45) & (((th / (2 * math.pi)) % 0.5) < 0.18)
        rimln = (r > 2.25) & (r < 2.32) & (z > 0.9)
        return np.where(gro | sip, -2, np.where(let, 1, np.where(rimln, -1, 0)))
    return f

def rim_static():
    prof = [(2.40, 1.08), (2.38, 1.16), (2.14, 1.15), (2.04, 1.02), (1.97, 0.80), (1.97, -1.02), (2.16, -1.10), (2.36, -1.12)]
    return zlathe(prof, 48, 'alu2', close=False, oid=11)

def spokes_mesh():
    ms = []
    arm = [(0.62, -0.085), (2.02, -0.075), (2.06, 0.0), (2.02, 0.075), (0.62, 0.085)]
    for k in range(5):
        for s in (-1, 1):
            a = k * 2 * math.pi / 5 + math.pi / 2 + s * 0.12
            m = extrude(arm, 0.16, 'alu2', oid=12).xf(chain(Rz(a), T(0, 0, 0.80), Ry(-0.19), Rz(s * -0.10)))
            ms.append(m)
    ms.append(zcyl(0.80, 0.55, 0.80, 20, 'alu2', oid=13))
    ms.append(zcyl(0.30, 0.80, 0.88, 14, 'dark', oid=14))
    for k in range(5):
        a = k * 2 * math.pi / 5 + math.pi / 2 + math.pi / 5
        ms.append(zcyl(0.095, 0.80, 0.98, 6, 'steel', oid=15).xf(T(0.57 * math.cos(a), 0.57 * math.sin(a), 0)))
    return ms

def disc_pat(loc, ang, face=True):
    def f(Pw):
        P = loc(Pw); r = np.hypot(P[:, 0], P[:, 1]); th = np.arctan2(P[:, 1], P[:, 0]) - ang
        out = np.zeros(len(P), int)
        out = np.where(r > 1.455, -1, out)                                   # 바깥 테(녹 낀 부분)
        out = np.where((r < 1.455) & (np.abs(((r * 9.0) % 1) - 0.5) < 0.06), -1, out)   # 가공 자국
        for j, rh in enumerate(HOLE_R):
            N = 12; ph = (th * N / (2 * math.pi) - (0.5 if j == 1 else 0.0) - 0.25 * j * 0) % 1.0
            ph = (th * N / (2 * math.pi) - 0.33 * j) % 1.0
            arc = np.minimum(ph, 1 - ph) * (2 * math.pi / N) * r
            hole = (np.hypot(arc, r - rh) < 0.05)
            out = np.where(hole, -4, out)
        return out
    return f

def disc_static():
    ms = []
    ms.append(ztube(RD, RDI, 0.05, 0.14, 48, 'steel', oid=20))
    ms.append(ztube(RD, RDI, -0.14, -0.05, 48, 'steel', oid=21))
    ms.append(ztube(RD - 0.03, RDI + 0.02, -0.05, 0.05, 36, 'rubber', oid=22, outline=False))
    for k in range(36):
        a = k * 2 * math.pi / 36
        ms.append(box(0.62, 0.05, 0.10, 'iron', oid=23).xf(chain(Rz(a), T(RDI + 0.33, 0, 0))))
    # 모자(허브에 붙는 가운데), 가운데 구멍
    ms.append(zlathe([(0.87, 0.08), (0.84, 0.46), (0.36, 0.46)], 32, 'dark', close=False, oid=24))
    return ms

def hub_static():
    ms = []
    for k in range(5):
        a = k * 2 * math.pi / 5 + math.pi / 2 + math.pi / 5
        ms.append(zcyl(0.06, 0.40, 1.0, 8, 'steel', oid=25).xf(T(0.57 * math.cos(a), 0.57 * math.sin(a), 0)))
    ms.append(zcyl(0.33, 0.30, 0.62, 16, 'steel', oid=26))
    return ms

def hat_pat(loc, ang):
    def f(Pw):
        P = loc(Pw); r = np.hypot(P[:, 0], P[:, 1]); th = np.arctan2(P[:, 1], P[:, 0]) - ang
        N = 5; ph = (th * N / (2 * math.pi) - 0.25 - 0.1) % 1.0
        arc = np.minimum(ph, 1 - ph) * (2 * math.pi / N) * r
        return np.where(np.hypot(arc, r - 0.57) < 0.1, -2, 0)
    return f

def knuckle_static(clip=None):
    ms = []
    kw = dict(clip=clip, cap='cut') if clip else {}
    # 너클(주철): 허브 베어링 통 + 위·아래 팔
    ms.append(zcyl(0.62, -1.15, -0.55, 20, 'iron', oid=30, **kw))
    up = [(-0.35, 0.3), (0.35, 0.3), (0.28, 2.3), (-0.28, 2.3)]
    ms.append(extrude(up, 0.3, 'iron', oid=31, **kw).xf(T(0.55, 0, -0.95)))
    lo = [(-0.38, -0.3), (0.38, -0.3), (0.3, -2.3), (-0.3, -2.3)]
    ms.append(extrude(lo, 0.3, 'iron', oid=31, **kw).xf(T(0.0, 0, -0.95)))
    # 먼지 가리개(디스크 뒤 얇은 판, 캘리퍼 자리 비움)
    a0 = math.pi / 2 + 0.75
    sh = lathe([(0.7, -0.33), (1.62, -0.33), (1.66, -0.24)], 40, 'dark', a0=a0, a1=a0 + 2 * math.pi - 1.5, close=False, oid=32, **kw)
    ms.append(sh.xf(Rx(math.pi / 2)))
    # 등속 조인트 부츠(주름 고무)와 구동축
    prof = [(0.58, -1.2), (0.6, -1.35)]
    for i in range(6):
        zz = -1.35 - i * 0.18; rr = 0.58 - i * 0.05
        prof += [(rr, zz - 0.09), (rr - 0.07, zz - 0.18)]
    ms.append(zlathe(prof, 18, 'rubber', close=False, oid=33, **kw))
    ms.append(zcyl(0.16, -4.0, -2.4, 10, 'steel', oid=34, **kw))
    # 톤 링(ABS 이빨 바퀴): 등속 조인트 바깥
    return ms

NTEETH = 40
def tone_ring():
    ms = [ztube(0.62, 0.40, -1.32, -1.18, 40, 'alu2', oid=35)]
    for k in range(NTEETH):
        a = k * 2 * math.pi / NTEETH
        ms.append(box(0.09, 0.045, 0.14, 'alu2', oid=35).xf(chain(Rz(a), T(0.655, 0, -1.25))))
    return ms

def sensor_static(clip=None):
    """바퀴 속도 센서: 너클에 볼트, 톤 링 이빨을 향함(아래 뒤쪽 45도)."""
    a = -math.pi / 4; ms = []
    d = np.array([math.cos(a), math.sin(a), 0])
    p0 = d * 0.73 + np.array([0, 0, -1.25]); p1 = d * 1.05 + np.array([0, 0, -1.25])
    ms.append(rod(p0, p1, 0.07, 'black', 10, oid=36))
    ms.append(rod(p0 + d * 0.12, p0 + d * 0.18, 0.08, 'sens', 10, oid=38))
    ms.append(box(0.24, 0.12, 0.22, 'black', oid=36).xf(chain(T(*(d * 1.05 + np.array([0, 0, -1.25]))), Rz(a))))
    ms += pipe([p1 + d * 0.06, p1 + d * 0.3 + np.array([0, -0.1, -0.2]), np.array([1.2, -1.9, -2.0])], 0.035, 'black', 6, oid=37)
    return ms

# ---------------- 캘리퍼(맨 위, 12시) ----------------
def caliper(k, clip=None, glow=0.0):
    """k: 0=풀림, 1=꽉. 몸통은 바깥으로 sb만큼, 패드는 각각 G*(1-k)만큼 떨어짐."""
    sb = G * (1 - k); si = -G * (1 - k); so = G * (1 - k)
    ms = []; kw = dict(clip=clip, cap='cutr') if clip else {}
    # 몸통(빨간 도장 주철): 디스크 둘레를 따라 휜 C자. 안쪽 다리(피스톤 통) + 다리 두 줄(가운데 창) + 바깥 손가락 두 개
    h = math.pi / 2
    def zx(poly, z0, z1, oid=40):
        return extrude(poly, z1 - z0, 'red', oid=oid, **kw).xf(T(0, 0, (z0 + z1) / 2 + sb))
    ms.append(zx(arcpoly(1.50, 1.90, h - 0.40, h + 0.40, 12), -1.12, -0.55))
    for sg in (-1, 1):
        a0, a1 = (h + 0.19, h + 0.40) if sg > 0 else (h - 0.40, h - 0.19)
        ms.append(zx(arcpoly(1.58, 1.90, a0, a1, 5), -0.55, 0.30))
        a0, a1 = (h + 0.055, h + 0.40) if sg > 0 else (h - 0.40, h - 0.055)
        ms.append(zx(arcpoly(0.98, 1.90, a0, a1, 7), 0.29, 0.46))
    ms.append(zx(arcpoly(1.50, 1.90, h - 0.06, h + 0.06, 3), 0.29, 0.46))
    ms.append(zx(arcpoly(1.86, 1.93, h - 0.36, h + 0.36, 10), 0.31, 0.44, oid=39))
    # 피스톤 통(실린더 하우징)
    ms.append(ztube(0.44, 0.28, -1.02 + sb, -0.55 + sb, 28, 'red', oid=42, **kw).xf(T(0, RPAD, 0)))
    ms.append(zcyl(0.44, -1.12 + sb, -1.02 + sb, 28, 'red', oid=42, **kw).xf(T(0, RPAD, 0)))
    # 슬라이드 핀 귀(몸통과 함께 움직임) + 핀
    for s in (-1, 1):
        ms.append(box(0.34, 0.26, 0.24, 'red', oid=43).xf(T(s * 0.62, 1.30, -0.92 + sb)))
        ms.append(zcyl(0.07, -0.98 + sb, -0.30 + sb, 10, 'steel', oid=44).xf(T(s * 0.72, 1.30, 0)))
        ms.append(zcyl(0.11, -0.80 + sb, -0.62, 10, 'rubber', oid=45).xf(T(s * 0.72, 1.30, 0)))
        ms.append(zcyl(0.10, -1.04 + sb, -0.98 + sb, 6, 'steel', oid=46).xf(T(s * 0.72, 1.30, 0)))
    # 블리더(공기 빼는 나사)와 반조 볼트(호스 이음)
    ms.append(rod((0.22, 1.86, -0.95 + sb), (0.22, 2.06, -0.95 + sb), 0.05, 'steel', 6, oid=47))
    ms.append(box(0.22, 0.16, 0.22, 'steel', oid=48).xf(T(-0.12, 1.96, -0.82 + sb)))
    # 피스톤(크롬, 컵 모양: 열린 쪽이 패드)
    zf = -0.29 + si; zb = zf - 0.45
    ms.append(zlathe([(0, 0), (0.27, 0), (0.27, 0.45), (0.21, 0.45), (0.21, 0.05), (0, 0.05)], 24, 'steel', close=False, oid=50).xf(T(0, RPAD, zb)))
    # 사각 실(피스톤 홈) + 먼지 부트
    ms.append(ztube(0.33, 0.27, -0.78 + sb, -0.70 + sb, 20, 'rubber', oid=51, clip=clip, cap='rubc').xf(T(0, RPAD, 0)))
    ms.append(ztube(0.36, 0.27, -0.55 + sb, min(zf, -0.50 + sb), 20, 'rubber', oid=52).xf(T(0, RPAD, 0)))
    # 패드 2장: 철판 + 마찰재
    bp = arcpoly(0.94, 1.52, math.pi / 2 - 0.50, math.pi / 2 + 0.50, 10)
    fp = arcpoly(0.98, 1.47, math.pi / 2 - 0.43, math.pi / 2 + 0.43, 10)
    ms.append(extrude(bp, 0.05, 'dark', oid=53).xf(T(0, 0, -0.265 + si)))
    ms.append(extrude(fp, 0.10, 'pad', oid=54).xf(T(0, 0, -0.19 + si)))
    ms.append(extrude(bp, 0.05, 'dark', oid=55).xf(T(0, 0, 0.265 + so)))
    ms.append(extrude(fp, 0.10, 'pad', oid=56).xf(T(0, 0, 0.19 + so)))
    return ms

def bracket_static(clip=None):
    """캐리어(너클에 볼트로 고정, 패드를 받침). 아연 도금 회색."""
    ms = []; kw = dict(clip=clip, cap='cut') if clip else {}
    h = math.pi / 2
    for s_ in (-1, 1):
        a0, a1 = (h + 0.45, h + 0.56) if s_ > 0 else (h - 0.56, h - 0.45)
        ms.append(extrude(arcpoly(0.92, 1.70, a0, a1, 4), 0.84, 'alu', oid=60, **kw).xf(T(0, 0, 0.0)))
        ms.append(zcyl(0.13, -0.62, -0.30, 12, 'alu', oid=61, **kw).xf(T(s_ * 0.72, 1.30, 0)))
        ms.append(box(0.3, 0.9, 0.2, 'alu', oid=62, **kw).xf(T(s_ * 0.75, 0.75, -0.52)))
    return ms

# ---------------- 마스터 실린더 쪽(절개도에서만, 조립 좌표) ----------------
YM = 3.95                 # 마스터 실린더 축 높이
ZMF, ZMR = -0.95, -2.95   # 마스터 실린더 앞끝, 뒤끝
ZBF, ZBR = -3.05, -4.05   # 부스터 앞·뒤
PIV = np.array([0.0, 5.85, -4.75])   # 페달 축
PED_L = 2.75; CLV = 0.62             # 축→발판, 축→클레비스(지렛대 4.4:1)

def pedal_geom(press):
    a = -0.18 - 0.30 * press           # 페달 각도(아래를 기준, +z 쪽으로 밀림)
    dirv = np.array([0, -math.cos(a), -math.sin(a)])
    pad = PIV + dirv * PED_L; clv = PIV + dirv * CLV
    return a, pad, clv

def mc_parts(press, pres_on, front, clip):
    ms = []; kw = dict(clip=clip, cap='cut')
    a, pad, clv = pedal_geom(press)
    push = (clv[2] - pedal_geom(0)[2][2]) * 1.0
    # 방화벽(차 실내와 엔진룸 사이 철판) + 받침
    # 페달 받침 기둥(뒤쪽, 페달 브래킷을 잡음)
    ms.append(box(0.22, PIV[1] + YH_CUT, 0.22, 'dark', oid=70).xf(T(0.45, (PIV[1] - YH_CUT) / 2 + 0.2, PIV[2] + 0.25)))
    ms.append(box(0.5, 0.12, 1.0, 'dark', oid=70).xf(T(0.3, PIV[1] + 0.35, PIV[2] + 0.25)))
    # 페달 브래킷(두 판)
    for s in (-1, 1):
        ms.append(box(0.06, 0.9, 0.8, 'dark', oid=71).xf(T(s * 0.16, PIV[1] - 0.05, PIV[2] + 0.25)))
    ms.append(rod(PIV + [-0.25, 0, 0], PIV + [0.25, 0, 0], 0.08, 'steel', 8, oid=72))
    # 페달 팔(휘어진 철판) + 고무 발판
    arm = [(0.10, 0.0), (0.12, -0.9), (0.02, -1.8), (0.10, -2.6), (-0.06, -2.66), (-0.12, -1.8), (-0.04, -0.9), (-0.10, 0.0)]
    ms.append(extrude(arm, 0.10, 'alu2', oid=73).xf(chain(T(*PIV), Ry(-math.pi / 2), Rz(-a))))
    ms.append(box(0.62, 0.48, 0.10, 'rubber', oid=74).xf(chain(T(*pad), Rx(-a))))
    # 신발: 뒤꿈치는 바닥에, 발 앞쪽이 발판을 밟음(뒤꿈치를 축으로 돎)
    _, pad0, _ = pedal_geom(0.0)
    heel = pad0 + np.array([0, -1.05, -1.55])
    v0 = pad0 - heel; v1 = pad - heel
    rot = math.atan2(v1[1], v1[2]) - math.atan2(v0[1], v0[2])
    shoe = [(0.10, 0.36), (0.04, -0.10), (-1.50, -1.02), (-1.70, -1.02), (-1.78, -0.90), (-1.76, -0.40), (-1.30, -0.05),
            (-0.85, 0.20), (-0.25, 0.44)]
    sole = [(0.12, 0.30), (0.08, -0.14), (-1.52, -1.10), (-1.72, -1.10), (-1.70, -0.98), (-1.50, -1.00), (0.03, -0.08), (0.06, 0.32)]
    Ms = chain(T(*heel), Rx(-rot), T(*(pad0 - heel)), Ry(-math.pi / 2))
    ms.append(extrude(shoe, 0.60, 'white', oid=75).xf(Ms))
    ms.append(extrude(sole, 0.64, 'rubber', oid=76).xf(Ms))
    ms.append(extrude([(-1.78, -0.55), (-1.12, -0.12), (-1.62, 1.05), (-2.42, 0.75)], 0.66, 'blue', oid=69).xf(Ms))
    # 푸시로드: 클레비스 → 부스터 뒤
    ms.append(rod(clv, (0, YM, ZBR + 0.1), 0.05, 'steel', 6, oid=77))
    # 부스터(검은 강판 두 장, 가운데 이음매)
    bprof = [(0.25, ZBR), (0.95, ZBR), (1.12, ZBR + 0.12), (1.16, ZBR + 0.38), (1.20, ZBR + 0.50), (1.16, ZBR + 0.62),
             (1.12, ZBF - 0.12), (0.95, ZBF), (0.30, ZBF)]
    ms.append(shell_lathe([(r, z) for (r, z) in bprof], 0.06, 32, 'alu', oid=78, **kw).xf(chain(T(0, YM, 0), Rx(math.pi / 2))))
    dz = ZBR + 0.5 + push * 0.9
    ms.append(zcyl(1.10, dz - 0.02, dz + 0.02, 28, 'rubber', oid=79).xf(T(0, YM, 0)))
    ms.append(zcyl(0.45, dz - 0.06, dz + 0.06, 18, 'steel', oid=80).xf(T(0, YM, 0)))
    ms.append(rod((0, YM, dz), (0, YM, ZMR + 0.15 + push), 0.05, 'steel', 6, oid=81))
    for s in (-1, 1):
        ms.append(rod((0.0, YM + s * 0.75, ZBR - 0.3), (0.0, YM + s * 0.75, ZBR), 0.04, 'steel', 6, oid=82))
    # 마스터 실린더(알루미늄 주조)
    ms.append(ztube(0.32, 0.12, ZMR, ZMF - 0.1, 28, 'alu', oid=83, **kw).xf(T(0, YM, 0)))
    ms.append(zcyl(0.32, ZMF - 0.1, ZMF, 28, 'alu', oid=83, **kw).xf(T(0, YM, 0)))
    ms.append(box(1.0, 0.8, 0.12, 'alu', oid=84, **kw).xf(T(0, YM, ZMR + 0.06)))
    # 탠덤 피스톤 2개(검은 컵 실)
    p1 = ZMR + 0.15 + push; p2 = ZMR + 1.05 + push * 0.85
    for (z0, L, oid) in ((p1, 0.50, 85), (p2, 0.42, 86)):
        ms.append(zcyl(0.112, z0, z0 + L, 14, 'steel', oid=oid).xf(T(0, YM, 0)))
        ms.append(zcyl(0.12, z0 + L - 0.06, z0 + L, 14, 'rubber', oid=oid + 10).xf(T(0, YM, 0)))
        ms.append(zcyl(0.12, z0, z0 + 0.05, 14, 'rubber', oid=oid + 10).xf(T(0, YM, 0)))
    # 브레이크액: 두 방(눌리면 압력 = 밝은 색)
    fm = 'fluidp' if pres_on else 'fluid'
    ms.append(zcyl(0.105, p1 + 0.5, p2, 12, fm, oid=88, outline=False).xf(T(0, YM, 0)))
    ms.append(zcyl(0.105, p2 + 0.42, ZMF - 0.1, 12, fm, oid=88, outline=False).xf(T(0, YM, 0)))
    # 액 통(반투명 플라스틱) + 액 + 뚜껑
    rz0, rz1 = ZMR + 0.35, ZMF - 0.25
    ms.append(box(0.62, 0.62, rz1 - rz0, 'plastic', oid=89, **kw).xf(T(0, YM + 0.66, (rz0 + rz1) / 2)))
    ms.append(box(0.50, 0.36, rz1 - rz0 - 0.12, 'fluid', oid=90, outline=False).xf(T(0, YM + 0.55, (rz0 + rz1) / 2)))
    ms.append(zcyl(0.2, -0.13, 0.13, 14, 'black', oid=91).xf(chain(T(0, YM + 1.05, (rz0 + rz1) / 2), Rx(-math.pi / 2))))
    for zz in (ZMR + 0.8, ZMF - 0.6):
        ms.append(rod((0, YM + 0.1, zz), (0, YM + 0.36, zz), 0.05, 'fluid', 6, oid=92, outline=False))
    # 출구 이음(앞끝 위)
    ms.append(rod((0, YM, ZMF), (0, YM, ZMF + 0.2), 0.1, 'steel', 6, oid=93))
    if clip is not None:
        keep = [m for m in ms if m.oid in (69, 72, 73, 74, 75, 76, 71)]
        rest = [m for m in ms if m.oid not in (69, 72, 73, 74, 75, 76, 71)]
        ms = keep + cut_all(rest, clip)
    return ms

def line_path():
    """마스터 실린더 앞 → 브레이크 관(강철) → 고무 호스 → 캘리퍼 반조."""
    return [np.array(p, float) for p in [(0, YM, ZMF + 0.2), (0, YM, -0.45), (0, YM - 0.35, -0.10), (0, 2.85, -0.10),
                                          (0, 2.45, -0.40), (0, 2.10, -0.82)]]

def line_meshes(front, pres_on, clip):
    """관 벽은 잘라 단면, 속의 액은 통째로. front(0~1)까지 압력 앞이 옴."""
    pts = line_path(); L = [np.linalg.norm(pts[i + 1] - pts[i]) for i in range(len(pts) - 1)]; S = np.concatenate([[0], np.cumsum(L)]) / sum(L)
    ms = []
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        mat = 'steel' if i < 3 else 'rubber'
        r = 0.17 if i < 3 else 0.2
        ms.append(tube(r, r - 0.05, L[i], 10, mat, y0=0.0, oid=95, clip=clip, cap='cut').xf(chain(T(*a), align(b - a))))
        s0, s1 = S[i], S[i + 1]
        cut = np.clip((front - s0) / max(1e-6, s1 - s0), 0, 1) if pres_on else 0.0
        if cut > 0.01: ms.append(rod(a, a + (b - a) * cut, r - 0.055, 'fluidp', 8, oid=96, outline=False))
        if cut < 0.99: ms.append(rod(a + (b - a) * cut, b, r - 0.055, 'fluid', 8, oid=96, outline=False))
    for p in pts[1:-1]:
        ms.append(sphere(0.17 if p[1] > 2.8 else 0.2, 10, 'steel', oid=95, clip=clip, cap='cut').xf(T(*p)))
    return cut_all(ms, clip), pts, S

def line_point(pts, S, u):
    u = float(np.clip(u, 0, 1)); i = int(np.searchsorted(S, u, side='right') - 1); i = min(max(i, 0), len(pts) - 2)
    k = (u - S[i]) / max(1e-9, S[i + 1] - S[i]); return pts[i] + (pts[i + 1] - pts[i]) * k

# ---------------- 차(앞 모서리, 흰색) ----------------
def body_pat(Pw):
    x, y, z = Pw[:, 0], Pw[:, 1], Pw[:, 2]
    seam = (np.abs(x - 6.3) < 0.05) & (y < 8.9) & (y > 1.8)
    crease = np.abs(y - (6.15 - 0.05 * x)) < 0.06
    hood = (np.abs(z - 0.55) < 0.05) & (y > 7.3)
    rock = y < 2.35
    return np.where(seam | hood, -3, np.where(crease, 1, np.where(rock, -1, 0)))

def car_static():
    ms = []
    YS = 6.95
    arch = [(3.62 * math.cos(a), RT + 3.62 * math.sin(a)) for a in np.linspace(math.pi + 0.42, -0.42, 24)]
    lower = [(-9.2, 1.75)] + [p for p in arch if p[1] >= 1.7] + [(9.0, 1.55), (9.0, YS), (-9.35, YS), (-9.55, 6.4), (-9.7, 4.6), (-9.6, 2.6)]
    upper = [(-9.35, YS), (9.0, YS), (9.0, 8.95), (6.0, 8.95), (-6.5, 7.95), (-8.0, 7.68), (-8.9, 7.4)]
    clipb = [((1, 0, 0), 8.6), ((0, 0, -1), 7.4)]
    ms.append(extrude(lower, 9.0, 'white', oid=100, pattern=body_pat, clip=clipb, cap='cut').xf(T(0, 0, 1.40 - 4.5)))
    sh = np.eye(4); sh[2, 1] = -0.13; sh[2, 3] = 0.13 * YS
    ms.append(extrude(upper, 9.0, 'white', oid=100, pattern=body_pat, clip=clipb, cap='cut').xf(chain(sh, T(0, 0, 1.40 - 4.5))))
    # 휠 아치 테(살짝 튀어나온 펜더 끝)
    ms.append(lathe([(3.60, 1.20), (3.62, 1.47), (3.86, 1.47), (3.90, 1.28)], 26, 'white', a0=-0.40, a1=math.pi + 0.40,
                    close=False, oid=99).xf(chain(T(0, RT, 0), Rx(math.pi / 2))))
    # 앞유리·옆유리(검은 유리) + A필러
    ws = [(6.0, 8.95), (9.0, 8.95), (9.0, 11.0), (7.9, 11.0)]
    ms.append(extrude(ws, 8.2, 'glass', oid=101, clip=clipb, cap='cut').xf(T(0, 0, 1.12 - 4.1)))
    ms.append(extrude([(5.95, 8.95), (6.55, 8.95), (8.35, 11.0), (7.8, 11.0)], 0.3, 'white', oid=98, clip=clipb).xf(T(0, 0, 1.02)))
    # 휠 아치 안쪽(검은 플라스틱 라이너)
    ms.append(lathe([(3.55, -1.3), (3.55, 1.3)], 30, 'rubber', a0=-0.35, a1=math.pi + 0.35, close=False, oid=102)
              .xf(chain(T(0, RT, 0), Rx(math.pi / 2))))
    # 앞 범퍼 아래 검은 부분, 그릴, 전조등, 방향 지시등, 사이드미러, 손잡이
    ms.append(box(0.5, 0.9, 8.6, 'rubber', oid=103, clip=clipb).xf(T(-9.42, 2.3, -2.9)))
    ms.append(box(0.3, 1.2, 5.6, 'rubber', oid=104, clip=clipb).xf(T(-9.72, 4.9, -4.6)))
    for k in range(4):
        ms.append(box(0.32, 0.08, 5.6, 'alu', oid=104, clip=clipb).xf(T(-9.74, 4.45 + k * 0.32, -4.6)))
    hl = [(-9.48, 6.55), (-8.4, 7.35), (-6.9, 7.6), (-6.9, 7.1), (-8.6, 6.6), (-9.55, 5.95)]
    ms.append(extrude(hl, 2.4, 'lens', oid=105).xf(T(0, 0, 0.27)))
    ms.append(extrude([(-9.4, 6.3), (-8.5, 6.95), (-7.2, 7.2), (-7.2, 7.02), (-8.6, 6.78), (-9.45, 6.12)], 2.5, 'white', emit=True, oid=106).xf(T(0, 0, 0.27)))
    ms.append(box(0.9, 0.35, 0.2, 'amber', oid=107).xf(T(-7.2, 6.95, 1.39)))
    ms.append(box(0.9, 0.5, 0.22, 'amber', oid=107).xf(T(-9.2, 3.0, 1.32)))
    ms.append(box(0.8, 0.7, 1.0, 'white', oid=108).xf(T(7.0, 9.5, 1.5)))
    ms.append(box(0.1, 0.55, 0.8, 'glass', oid=109).xf(T(7.45, 9.5, 1.5)))
    ms.append(box(0.9, 0.18, 0.12, 'alu2', oid=97).xf(T(7.9, 7.6, 1.44)))
    out = []
    for m in ms:
        if m.oid in (100, 101, 98):
            m = keep_faces(m, lambda N: (N[:, 2] > -0.5) & (N[:, 0] < 0.5) & (N[:, 1] > -0.5))
        if m.oid in (100, 101, 102, 103, 104): m = refine(m, 2.0)
        out.append(m)
    return out

def body_tilt(dip):
    return chain(T(9.0, 2.0, 0), Rz(dip), T(-9.0, -2.0, 0))

# ---------------- 도로(러닝머신) ----------------
def road_meshes(s, skid=None):
    rb = cached('roadbase', lambda: refine(keep_faces(box(60, 0.05, 13.0, 'asph', oid=110, outline=False).xf(T(0, 0.0, -2.2)), lambda N: N[:, 1] > 0.5), 2.0))
    ms = [rb.copy(pattern=lambda Pw, s=s: asph_pat(Pw, s))]
    for k in range(-6, 7):
        x = ((k * 7.0 + s) % 91.0) - 45.5
        ms.append(box(3.6, 0.02, 0.28, 'white', oid=111, outline=False).xf(T(x, 0.035, 3.6)))
    ms.append(cached('rail', lambda: refine(keep_faces(box(60, 0.3, 0.3, 'yellow', oid=112).xf(T(0, 0.1, 4.45)), lambda N: (N[:, 1] > 0.5) | (N[:, 2] > 0.5)), 1.5)))
    if skid is not None:
        x0, x1 = skid
        if x1 - x0 > 0.05:
            for zz in (-0.62, 0.0, 0.62):
                ms.append(box(x1 - x0, 0.02, 0.5, 'rubber', oid=113, outline=False).xf(T((x0 + x1) / 2, 0.04, zz)))
    return ms

def asph_pat(Pw, s):
    q0 = np.floor((Pw[:, 0] - s) * 3.0); q1 = np.floor(Pw[:, 2] * 3.0)
    h = np.sin(q0 * 12.9898 + q1 * 78.233) * 43758.5453 % 1.0
    return np.where(h > 0.93, 1, np.where(h < 0.08, -1, 0))

# ---------------- 바퀴 조립 ----------------
def wheel_group(ang, Mx, parts=('tyre', 'rim', 'disc', 'hub'), clip=None, heat=0.0):
    loc = to_local(Mx); ms = []
    R = Rz(ang)
    if 'disc' in parts:
        d = cached('disc', disc_static)
        for m in d:
            m2 = m.copy()
            if m2.oid in (20, 21): m2.pattern = disc_pat(loc, ang)
            if m2.oid == 24: m2.pattern = hat_pat(loc, ang)
            if clip is not None: m2.clip = clip; m2.cap = 'cut'
            ms.append(m2.xf(R))
    if 'hub' in parts:
        for m in cached('hub', hub_static): ms.append(m.xf(R) if clip is None else m.copy(clip=clip, cap='cut').xf(R))
    if 'rim' in parts:
        ms.append(cached('rim', rim_static).xf(R))
        for m in cached('spokes', spokes_mesh): ms.append(m.xf(R))
    if 'tyre' in parts:
        t = cached('tyre', tyre_mesh).copy(pattern=tread_pat(loc, ang)); ms.append(t.xf(R))
    return place(ms, Mx)

def corner_fixed(Mx, k, clip=None, abs_view=False, ang=0.0, kn=True):
    loc = to_local(Mx)
    ms = list(cached(('kn', clip is not None), lambda: knuckle_static(clip))) if kn else []
    if kn: ms += [m.xf(Rz(ang)) for m in cached('tone', tone_ring)]
    ms += cached(('br', clip is not None), lambda: bracket_static(clip))
    if kn: ms += cached('sens', sensor_static)
    ms += caliper(k, clip)
    if clip is not None: ms = cut_all(ms, clip)
    return place(ms, Mx)

# ---------------- 디스크 열(빛) 다시 칠하기 ----------------
DISC_OIDS = (20, 21, 23)
def heat_recolor(fr, Mx, ang, heat, cal_a=math.pi / 2):
    if heat <= 0.02: return
    sel = np.isin(fr.oid, DISC_OIDS)
    if not sel.any(): return
    loc = to_local(Mx)
    P = loc(fr.P[sel]); r = np.hypot(P[:, 0], P[:, 1]); th = np.arctan2(P[:, 1], P[:, 0])
    # 패드가 쓸고 지나간 고리(0.98~1.47)가 뜨겁고, 캘리퍼를 막 지난 쪽(회전 방향 뒤)이 더 뜨거움
    band = np.clip(1 - np.abs(r - RPAD) / 0.42, 0, 1)
    since = ((th - cal_a) % (2 * math.pi)) / (2 * math.pi)
    hv = heat * (0.45 + 0.55 * band) * (1.0 - 0.25 * since)
    col = fr.col[sel]; lum = col.mean(1)
    idx = np.clip(np.floor(hv * 5.0).astype(int) + (lum > 200).astype(int), 0, 5)
    idx = np.where(lum < 30, 0, idx)
    hot = hv > 0.24
    col[hot] = GLOW[idx[hot]]
    fr.col[sel] = col

# ---------------- 2D 글자 ----------------
def label(img, s, x, y, col=(235, 238, 248), font=None, box=True):
    font = font or FONT
    d = ImageDraw.Draw(Image.new('L', (1, 1))); w = int(d.textlength(s, font=font)) + 2; h = 13
    im = Image.new('L', (w + 4, h + 4), 0); dd = ImageDraw.Draw(im); dd.fontmode = '1'
    dd.text((2, 1), s, font=font, fill=255)
    a = np.asarray(im) > 0
    H, W = img.shape[:2]; x = int(min(max(1, x), W - w - 4)); y = int(y)
    if box:
        y0, y1, x0, x1 = max(0, y - 1), min(H, y + h + 3), max(0, x - 1), min(W, x + w + 4)
        img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * 0.25 + np.array([6, 8, 18]) * 0.75
    ol = np.zeros_like(a)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1): ol |= np.roll(np.roll(a, dy, 0), dx, 1)
    ys, xs = np.nonzero(ol); ys2, xs2 = ys + y, xs + x; ok = (ys2 >= 0) & (ys2 < H) & (xs2 >= 0) & (xs2 < W)
    img[ys2[ok], xs2[ok]] = INK
    ys, xs = np.nonzero(a); ys2, xs2 = ys + y, xs + x; ok = (ys2 >= 0) & (ys2 < H) & (xs2 >= 0) & (xs2 < W)
    img[ys2[ok], xs2[ok]] = np.asarray(col, float)
    return w

def lead(img, x0, y0, x1, y1, col=WHT):
    line2(img, x0, y0, x1, y1, INK); line2(img, x0, y0 - 1, x1, y1 - 1, col)
    put(img, x1, y1, YEL); put(img, x1 + 1, y1, YEL); put(img, x1, y1 - 1, YEL); put(img, x1 + 1, y1 - 1, YEL)

def proj(cam, p):
    S, Z = cam.proj(np.asarray(p, float)); return float(S[0]), float(S[1])

HATCHED = ('cut', 'cutr', 'padc', 'plac')
FLAT = ('flcap', 'flcapp', 'rubc')
def rehatch(img, step=5):
    """단면(뚜껑) 칸을 화면 기준 45도 빗금으로 다시 칠함(손으로 그린 도면처럼 곧은 선)."""
    H, W = img.shape[:2]; yy, xx = np.mgrid[0:H, 0:W]; line = ((xx + yy) % step) == 0
    for nm in HATCHED + FLAT:
        c1, c3 = M[nm][1], M[nm][3]
        m = np.all(img == c1, -1) | np.all(img == c3, -1)
        if not m.any(): continue
        img[m] = c3
        if nm in HATCHED: img[m & line] = c1
        else: img[m & (((xx + 2 * yy) % 11) == 0)] = M[nm][4]
    return img

def merge_same(ms):
    """재료·번호·자르기·무늬가 같은 물체를 한 덩어리로(렌더 안 반복 횟수를 줄여 빠르게)."""
    groups = {}; order = []
    for m in ms:
        if m is None or len(m.F) == 0: continue
        key = (m.mat, m.oid, repr(m.clip), m.cap, id(m.pattern) if m.pattern is not None else 0, m.outline, m.emit)
        if key not in groups: groups[key] = []; order.append(key)
        groups[key].append(m)
    out = []
    for key in order:
        g = groups[key]
        if len(g) == 1: out.append(g[0]); continue
        V = []; F = []; off = 0
        for m in g: V.append(m.V); F.append(m.F + off); off += len(m.V)
        m2 = g[0].copy(); m2.V = np.vstack(V); m2.F = np.vstack(F); out.append(m2)
    return out

def R3(ms, cam, bg=BG):
    ms = [m.copy(bold=True) if (m is not None and m.mat == 'red') else m for m in ms]
    fr = render(merge_same(ms), cam, M, bg=bg); rehatch(fr.col); return fr

# ---------------- 움직임(상태 없이 시간에서 계산) ----------------
def real_kin(t, beat):
    """시속 60km(16.7m/s) → 1박째 밟고 약 1.8초 만에 정지(약 0.95g)."""
    w0 = 16.7 / 0.317
    tp = beat * 1 + 0.08; ts = min(tp + STOP_S, beat * 4 - 0.05)   # 92bpm: 0.73초에 밟고 1.8초 뒤 정지
    al = w0 / (ts - tp)
    if t < tp: return w0 * t, w0
    if t < ts: u = t - tp; return w0 * tp + w0 * u - 0.5 * al * u * u, w0 - al * u
    u = ts - tp; return w0 * tp + w0 * u - 0.5 * al * u * u, 0.0

def flow_state(ph):
    """밟기(0~0.08), 압력 앞이 관을 따라감(0.03~0.27), 꽉(0.27~0.75), 놓기(0.75~0.9)."""
    press = np.clip(ph / 0.08, 0, 1) if ph < 0.75 else np.clip(1 - (ph - 0.75) / 0.12, 0, 1)
    front = np.clip((ph - 0.03) / 0.24, 0, 1) if ph < 0.75 else 1.0
    pres = 1.0 if ph < 0.75 else float(np.clip(1 - (ph - 0.75) / 0.1, 0, 1))
    clamp = np.clip((ph - 0.25) / 0.03, 0, 1) if ph < 0.75 else np.clip(1 - (ph - 0.76) / 0.08, 0, 1)
    return float(press), float(front), float(pres), float(clamp)

def integ(fn, a, b, n=48):
    if b <= a: return 0.0
    xs = np.linspace(a, b, n + 1); ys = np.array([fn(x) for x in xs]); return float(np.trapezoid(ys, xs))

def flow_spin(cx):
    L = cx.beat * 4
    w = lambda p: 7.0 - 5.5 * flow_state(p)[3]
    full = integ(w, 0, 1) * L
    return full * cx.cyc + integ(w, 0, cx.ph) * L

def clamp_state(u, beat):
    """패드 바퀴: 각 마디 첫 박에 꽉(효과음 hit), 2박 동안 잡고 풀림. 회전은 점점 느려짐."""
    bar = beat * 4; k = (u % bar) / bar
    grip = float(np.clip(k / 0.03, 0, 1)) if k < 0.5 else float(np.clip(1 - (k - 0.5) / 0.06, 0, 1))
    return grip

def clamp_w(u, beat):
    return 6.5 * math.exp(-u / 3.2) + 0.6

def clamp_heat(u, beat):
    """열: 잡을 때 오르고(마찰), 안 잡으면 바람으로 식음. 0~1."""
    h = 0.0; dt = 0.02; t = 0.0
    while t < u:
        g = clamp_state(t, beat); w = clamp_w(t, beat)
        h += dt * (g * w * 0.07 * (1.2 if t < beat * 5 else 0.45) - h * (0.22 if t < beat * 5 else 0.45))
        t += dt
    return min(1.0, h)

def lock_car(cx):
    """잠김 구간 + ABS 구간: 차 속도(1=시속 60km 비율)와 길 이동."""
    ep = cx.ep
    sl = [s for s in ep.segs if s['id'] == 'lock'][0]
    t = cx.t - sl['t0']
    v0 = 16.0                                  # 1 = 0.1m → 초당 16 = 시속 5.8km(화면용으로 느리게)
    if cx.seg['id'] == 'lock':
        v = v0 * (1 - 0.05 * t); s = v0 * t - v0 * 0.025 * t * t
        return v, s
    v = v0 * (1 - 0.05 * t); s = v0 * t - v0 * 0.025 * t * t
    return v, s

def abs_slip(p):
    """ABS 한 박: 0에서 밸브가 압력을 잡고(바퀴가 느려지며 미끄러지기 시작), 0.5에서 풀어 다시 굴림."""
    if p < 0.5: pr = min(1.0, p / 0.12)
    else: pr = max(0.15, 1 - (p - 0.5) / 0.1)
    slip = 0.05 + 0.32 * (math.sin(math.pi * min(1, p / 0.62)) ** 2)
    return pr, slip

def abs_angle(cx):
    ep = cx.ep; sa = [s for s in ep.segs if s['id'] == 'abs'][0]
    sl = [s for s in ep.segs if s['id'] == 'lock'][0]
    t0 = sa['t0'] - sl['t0']
    def w(tt):
        v = 16.0 * (1 - 0.05 * tt); p = ((tt - t0) / ep.beat) % 1.0
        return v / RT * (1 - abs_slip(p)[1])
    tt = cx.t - sl['t0']
    return integ(w, t0, tt, 160)

# ---------------- 장면 ----------------
M_OUT = T(0, RT, 0)
M_CUT = chain(T(1.0, YH_CUT, 0), Ry(math.pi / 2))
CLIP_ASM = ((-1, 0, 0), 0.0)            # 조립 좌표 x<0(카메라 쪽) 잘라냄

def refine(m, maxlen):
    """긴 변을 반으로 계속 쪼갬(가늘고 긴 삼각형이 화면 칸 검사를 많이 먹는 걸 줄임). 모양은 그대로."""
    V = [tuple(v) for v in m.V]; F = [tuple(f) for f in m.F]; out = []
    while F:
        a, b, c_ = F.pop()
        A, B, Cc = np.array(V[a]), np.array(V[b]), np.array(V[c_])
        l = [np.linalg.norm(B - A), np.linalg.norm(Cc - B), np.linalg.norm(A - Cc)]
        k = int(np.argmax(l))
        if l[k] <= maxlen: out.append((a, b, c_)); continue
        if k == 0: V.append(tuple((A + B) / 2)); n = len(V) - 1; F += [(a, n, c_), (n, b, c_)]
        elif k == 1: V.append(tuple((B + Cc) / 2)); n = len(V) - 1; F += [(a, b, n), (a, n, c_)]
        else: V.append(tuple((Cc + A) / 2)); n = len(V) - 1; F += [(a, b, n), (n, b, c_)]
    m2 = m.copy(); m2.V = np.array(V, float); m2.F = np.array(out, int); return m2

def keep_faces(m, test):
    A, B, Cc = m.V[m.F[:, 0]], m.V[m.F[:, 1]], m.V[m.F[:, 2]]
    N = np.cross(B - A, Cc - A); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
    m2 = m.copy(); m2.F = m.F[test(N)]; return m2

def build_lab():
    ms = []
    for m in lab(width=44, depth=34, wall_z=-15.0):
        if m.oid == 900: m = keep_faces(m, lambda N: N[:, 1] > 0.5); m = refine(m, 2.5)
        elif m.oid == 901: m = keep_faces(m, lambda N: N[:, 2] > 0.5); m = refine(m, 4.0)
        else:
            m = keep_faces(m, lambda N: (N[:, 2] > -0.5) & (N[:, 1] > -0.5))
            if m.oid >= 910: m.oid = m.oid - (m.oid - 910) % 20
            m = refine(m, 3.0)
        ms.append(m)
    return merge_same(ms)

def shadow2(cx_, cz_, rx, rz, floor_y=0.03):
    key = ('shadow', cx_, cz_, rx, rz, floor_y)
    def mk():
        m = keep_faces(cyl(1.0, 0.004, 20, 'floor', outline=False, oid=899, pattern=lambda Pw: np.full(len(Pw), -3)), lambda N: N[:, 1] > 0.5)
        return refine(m.xf(chain(T(cx_, floor_y + 0.003, cz_), Sc(rx, 1, rz))), 2.0)
    return cached(key, mk)

def lab_ms():
    return cached('lab', build_lab)

def ease_io(k): k = min(1, max(0, k)); return k * k * (3 - 2 * k)

SHOT = {
    'real0': ((-13.0, 6.5, 25.0), (-1.8, 4.2, 0.0), 32),
    'real1': ((-9.0, 5.5, 21.0), (-0.6, 3.7, 0.0), 31),
    'flow':  ((2.2, 6.2, 15.5), (-0.6, 5.4, 0.0), 36),
    'clamp': ((-5.0, 6.6, 8.8), (0.5, 3.9, 0.0), 34),
    'clamp2': ((-6.0, 7.4, 10.5), (0.1, 3.3, 0.0), 34),
    'lock':  ((-7.0, 6.5, 29.0), (1.1, 3.3, 0.0), 34),
    'abs':   ((-8.0, 6.0, 21.0), (1.4, 3.6, 0.0), 34),
}
# 쇼츠 배치: 위 자막(원본 y 0~150)·아래 가림(원본 y 440~) 피해 주인공을 원본 y 약 160~420 안에
SHOT_LIFT = {'real0': -28, 'real1': -28, 'clamp': 0, 'clamp2': 0, 'lock': 0, 'abs': 0}
SHOT = {k: lift_shot(v, SHOT_LIFT.get(k, 0)) for k, v in SHOT.items()}

def cam_of(sh, drift=(0, 0, 0)):
    e = np.asarray(sh[0], float) + np.asarray(drift, float)
    return Cam(e, sh[1], fov=sh[2])

# ---------- 바퀴 회전 흐림(셔터 동안 돈 만큼 바퀴 면 위에서 돌려 평균) ----------
WHEEL_OIDS = (10, 11, 12, 13, 14, 15, 20, 21, 22, 23, 24, 25, 26)
def homog(a, b):
    A = []
    for (x, y), (u, v) in zip(a, b):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); A.append([0, 0, 0, x, y, 1, -v * x, -v * y])
    h = np.linalg.solve(np.array(A, float), np.array(b, float).reshape(-1))
    return np.append(h, 1).reshape(3, 3)

def happly(H, P):
    Q = np.c_[P, np.ones(len(P))] @ H.T; return Q[:, :2] / Q[:, 2:3]

def wheel_blur(img, fr, cam, Mx, span, n=7, zp=0.85):
    if span < 0.05: return img
    src = [(-2.5, -2.5), (2.5, -2.5), (2.5, 2.5), (-2.5, 2.5)]
    S, _ = cam.proj(np.array([(Mx @ np.r_[u, v, zp, 1])[:3] for (u, v) in src]))
    H = homog(src, S); Hi = np.linalg.inv(H)
    mask = np.isin(fr.oid, WHEEL_OIDS)
    ys, xs = np.nonzero(mask)
    if len(ys) == 0: return img
    uv = happly(Hi, np.c_[xs + 0.5, ys + 0.5])
    base = img[ys, xs].copy(); acc = np.zeros_like(base); Hh, Ww = mask.shape
    for j in range(n):
        d = span * (j / (n - 1) - 0.5); c_, s_ = math.cos(d), math.sin(d)
        r = np.c_[uv[:, 0] * c_ - uv[:, 1] * s_, uv[:, 0] * s_ + uv[:, 1] * c_]
        sp = happly(H, r); sx = np.floor(sp[:, 0]).astype(int); sy = np.floor(sp[:, 1]).astype(int)
        ok = (sx >= 0) & (sx < Ww) & (sy >= 0) & (sy < Hh)
        ok[ok] &= mask[sy[ok], sx[ok]]
        smp = base.copy(); smp[ok] = img[sy[ok], sx[ok]]
        acc += smp
    img[ys, xs] = acc / n
    return img

# ---------- real ----------
def draw_real(cx):
    u = cx.u; b = cx.beat
    ang, w = real_kin(u, b)
    tp, ts = b + 0.08, b * 4 - 0.18
    if u < tp: dip = 0.0
    elif u < ts: dip = 0.022 * (1 - math.exp(-(u - tp) / 0.12))
    else: dip = 0.022 * math.exp(-(u - ts) / 0.35) * math.cos(2 * math.pi * (u - ts) / 0.45)
    cam = glide_cam(SHOT['real0'], SHOT['real1'], u / cx.seg_len)   # 구간 내내 천천히(smoothstep)
    s = ang * RT
    base = lab_ms() + road_meshes(s) + place(cached('car', car_static), body_tilt(dip)) + [shadow2(-0.5, -2.5, 11, 5.5)]
    grip = 1.0 if u > tp else 0.0
    fixed = corner_fixed(M_OUT, grip)
    fr = R3(base + fixed + wheel_group(ang, M_OUT), cam)
    heat = 0.0 if u < tp else min(0.3, (u - tp) / (ts - tp) * 0.3)
    heat_recolor(fr, M_OUT, ang, heat)
    img = wheel_blur(fr.col, fr, cam, M_OUT, w / 60.0)
    # 확대경: 운전석 발이 페달을 밟는 모습
    if u > b * 0.55:
        press = float(np.clip((u - b) / 0.1, 0, 1))
        ins = pedal_inset(press, cx.t)
        sx, sy = proj(cam, (7.6, 7.4, -0.5))
        magnifier(img, ins, 58, 214, 40, src_xy=(sx, sy))
        if press > 0.4: label(img, '페달', 42, 256, font=FONTS)
    return img

def pedal_inset(press, t):
    ms = mc_parts(press, press > 0.3, 0.0, None)
    ms = [m for m in ms if m.oid in (69, 70, 71, 72, 73, 74, 75, 76, 77, 78)]
    Mx = T(0, 0, 0)
    a, pad, clv = pedal_geom(press)
    tg = np.array([0.0, 4.4, -5.6])
    cam = Cam(tg + np.array([-7.5, 1.6, -2.2]), tg, fov=36, W=84, H=84)
    fr = R3(ms, cam, bg=hx('0c1226'))
    return fr.col

# ---------- flow ----------
FLOW_WIDE = lift_shot(((-9.0, 8.8, 17.0), (-1.9, 5.3, 0.0), 34), 6)
FLOW_CLOSE = lift_shot(((0.95, 4.5, 10.6), (0.65, 4.0, 0.0), 30), 36)

def flow_cam(cx):
    u = cx.u; b = cx.beat
    k = (u - b * 3) / (mv_beats(cx) * b)          # 3박째부터 2박 동안 천천히 다가감
    dr = np.array([0.35 * math.sin(u * 0.5), 0.15 * math.sin(u * 0.37), 0])   # 흔들림은 평행 이동(각도는 그대로)
    mv = lambda sh: (tuple(np.asarray(sh[0]) + dr), tuple(np.asarray(sh[1]) + dr), sh[2])
    return glide_cam(mv(FLOW_WIDE), mv(FLOW_CLOSE), k)

def draw_flow(cx):
    ph = cx.ph; u = cx.u; b = cx.beat
    press, front, pres, clamp = flow_state(ph)
    ang = flow_spin(cx)
    cam = flow_cam(cx); close = u > b * 4
    clip = CLIP_ASM
    pres_on = pres > 0.05
    ms = list(lab_ms()) + [shadow(-1.2, 0, 4.8, 1.8)]
    ms += cached('stands', stands_cut)
    ms += wheel_group(ang, M_CUT, parts=('disc', 'hub'), clip=clip)
    ms += corner_fixed(M_CUT, clamp, clip=clip, kn=False)
    ms += place(mc_parts(press, pres_on and press > 0.05, front, clip), M_CUT)
    lm, pts, S = line_meshes(front, pres_on, clip)
    ms += place(lm, M_CUT)
    # 캘리퍼 안 액(피스톤 뒤 방) + 반조에서 내려오는 구멍
    sb = G * (1 - clamp); zb = -0.29 - G * (1 - clamp) - 0.45
    fm = 'fluidp' if (pres_on and front >= 0.999) else 'fluid'
    ms += place(cut_all([zcyl(0.272, -1.02 + sb, zb, 20, fm, oid=97, outline=False).xf(T(0, RPAD, 0)),
                 rod((0, 2.02, -0.82 + sb), (0, RPAD + 0.2, -0.82 + sb), 0.06, fm, 6, oid=97, outline=False)], clip), M_CUT)
    fr = R3(ms, cam)
    heat_recolor(fr, M_CUT, ang, 0.18 * clamp)
    img = fr.col
    p1 = ZMR + 0.15 + (pedal_geom(press)[2][2] - pedal_geom(0)[2][2])
    push = p1 - (ZMR + 0.15)
    for (z0, z1) in ((p1 + 0.5, ZMR + 1.05 + push * 0.85), (ZMR + 1.47 + push * 0.85, ZMF - 0.12)):
        helix(fr, M_CUT, (0, YM, z0), (0, YM, z1), 0.08, 6)
    def P2(p): return proj(cam, (M_CUT @ np.r_[p, 1.0])[:3])
    big = 5 if close else 4
    # 압력 앞: 관을 따라 흐르는 노란 화살표 + 번쩍
    if ph < 0.75 and 0 < front < 1:
        for kk in range(4):
            uu = front - kk * 0.08
            if 0 < uu < 1:
                p = line_point(pts, S, uu); q = line_point(pts, S, min(1, uu + 0.02))
                a2, b2 = P2(p), P2(q); dx, dy = b2[0] - a2[0], b2[1] - a2[1]; n = math.hypot(dx, dy) or 1
                chev(img, a2[0] - dy / n * 8, a2[1] + dx / n * 8, dx / n, dy / n, YEL, big)
        fx, fy = P2(line_point(pts, S, front))
        for a in np.linspace(0, 2 * math.pi, 8, endpoint=False):
            put(img, fx + 5 * math.cos(a), fy + 5 * math.sin(a), hx('fff6c0'))
    if press > 0.3 and ph < 0.75 and not close:
        a_, pad, clv = pedal_geom(press)
        px, py = P2(pad + np.array([0, 0.9, -1.0]))
        o = (cx.t * 16) % 4
        chev(img, px + o, py, 1, 0.35, YEL, 5); chev(img, px + 5 + o, py + 2, 1, 0.35, YEL, 5)
    if ph < 0.75 and clamp > 0.5:
        # 플로팅 캘리퍼: 피스톤이 안쪽 패드를 밀고(→), 반작용으로 몸통이 미끄러져 바깥 패드를 당김(←)
        x1, y1 = P2((0, RPAD, -0.62)); x2, y2 = P2((0, RPAD - 0.05, 0.56 + G * (1 - clamp)))
        o = (cx.t * 14) % 4
        for j in range(2):
            chev(img, x1 - 10 + j * 5 + o, y1, 1, 0, YEL, big); chev(img, x2 + 10 - j * 5 - o, y2, -1, 0, YEL, big)
    elif ph >= 0.75:
        for kk in range(3):
            uu = 1 - ((ph - 0.75) / 0.2 + kk * 0.15)
            if 0 < uu < 1:
                p = line_point(pts, S, uu); q = line_point(pts, S, max(0, uu - 0.02))
                a2, b2 = P2(p), P2(q); dx, dy = b2[0] - a2[0], b2[1] - a2[1]; n = math.hypot(dx, dy) or 1
                chev(img, a2[0] - dy / n * 8, a2[1] + dx / n * 8, dx / n, dy / n, hx('9aa2c0'), 4)
        if close and ph < 0.9:
            x1, y1 = P2((0, RPAD, -0.62)); x2, y2 = P2((0, RPAD - 0.05, 0.56 + G * (1 - clamp)))
            chev(img, x1 - 4, y1, -1, 0, hx('9aa2c0'), 4); chev(img, x2 + 4, y2, 1, 0, hx('9aa2c0'), 4)
    if not close:
        lbls = [('페달', (0, 2.6, -5.4), 10, 26), ('부스터', (0, YM - 1.0, ZBR + 0.5), -14, 22),
                ('마스터 실린더', (0, YM + 0.25, -2.1), -36, -34), ('브레이크액', (0, 2.75, -0.1), -14, -22),
                ('캘리퍼', (0, 1.7, -0.3), 18, 10)]
    elif cx.cyc >= 1 and u < b * 8:
        lbls = [('피스톤', (0, RPAD + 0.1, -0.55 - G * (1 - clamp)), -54, -34), ('실', (0, RPAD + 0.3, -0.74 + sb), -40, -40),
                ('패드', (0, 0.80, 0.24 + G * (1 - clamp)), 16, 30), ('디스크', (0, -0.6, 0.0), 18, -14),
                ('캘리퍼', (0, 1.75, 0.0), 24, -26)]
        lbls = [lb for lb in lbls if lb[0] != '실']
    else: lbls = []
    for (s_, p, dx, dy) in lbls:
        x, y = P2(p); lx, ly = x + dx, y + dy
        d = ImageDraw.Draw(Image.new('L', (1, 1))); w = int(d.textlength(s_, font=FONTS)) + 2
        bx = lx if dx >= 0 else lx - w
        label(img, s_, bx, ly - 6, font=FONTS)
        lead(img, bx + (0 if dx >= 0 else w + 2), ly, x, y)
    if close and cx.cyc >= 1:
        ins = pedal_inset(press, cx.t)
        magnifier(img, ins, 44, 320, 32, src_xy=None)
    cx.tag_xy = (8, 384)
    return img

def stands_cut():
    ms = []
    # 바퀴 쪽 받침(너클 아래)
    ms.append(box(0.3, YH_CUT - 0.6, 0.3, 'red', oid=120).xf(T(1.0 + 0.3, (YH_CUT - 0.6) / 2, -1.3)))
    ms.append(box(1.6, 0.16, 1.6, 'red', oid=121).xf(T(1.0 + 0.3, 0.08, -1.3)))
    # 페달 기둥 발 + 부스터 받침
    ms.append(box(1.4, 0.16, 1.4, 'red', oid=123).xf(T(1.0 + PIV[2] + 0.25, 0.08, -0.45)))
    ms.append(box(0.25, YH_CUT + YM - 1.15, 0.25, 'red', oid=122).xf(T(1.0 + ZBR + 0.5, (YH_CUT + YM - 1.15) / 2, -0.7)))
    ms.append(box(1.2, 0.16, 1.2, 'red', oid=123).xf(T(1.0 + ZBR + 0.5, 0.08, -0.7)))
    return ms

def helix(fr, Mx, a, b, r, turns, col=(hx('34b49a'), hx('146056'))):
    a = np.asarray(a, float); b = np.asarray(b, float)
    n = 48; tt = np.linspace(0, 1, n); ang = tt * 2 * math.pi * turns
    P = a[None] * (1 - tt[:, None]) + b[None] * tt[:, None]
    P = P + r * (np.cos(ang)[:, None] * np.array([1, 0, 0]) + np.sin(ang)[:, None] * np.array([0, 1, 0]))
    P = (np.c_[P, np.ones(n)] @ Mx.T)[:, :3]
    for i in range(n - 1):
        line3(fr, P[i], P[i + 1], col[0] if math.cos(ang[i]) < 0 else col[1])

def chev(img, x, y, dx, dy, col, size=3):
    a = math.atan2(dy, dx)
    for s in (-1, 1):
        line2(img, x + 1, y + 1, x + 1 - size * math.cos(a + s * 0.8), y + 1 - size * math.sin(a + s * 0.8), INK)
    for s in (-1, 1):
        line2(img, x, y, x - size * math.cos(a + s * 0.8), y - size * math.sin(a + s * 0.8), col)

# ---------- pascal ----------
RS, RB = 0.55, 1.10            # 작은·큰 피스톤 반지름(넓이 1:4)
XS_, XB_ = -2.4, 1.9
YB0 = 2.2                      # 바닥 관 높이
def pascal_static():
    ms = []; clip = ((0, 0, 1), 0.0); kw = dict(clip=clip, cap='cut')
    # 작업대
    ms.append(box(8.6, 0.3, 4.0, 'alu', oid=130).xf(T(-0.2, 1.65, -1.2)))
    for x in (-4.2, 3.8):
        for z in (-2.9, 0.5):
            ms.append(box(0.22, 1.5, 0.22, 'dark', oid=131).xf(T(x, 0.75, z)))
    # 실린더 두 개(강철 통, 반으로 잘라 속을 보임) + 바닥
    ms.append(ytube(RS + 0.09, RS, YB0 - 0.1, 6.6, 'steel', 24, **kw).xf(T(XS_, 0, 0)))
    ms.append(ytube(RB + 0.11, RB, YB0 - 0.1, 5.0, 'steel', 32, **kw).xf(T(XB_, 0, 0)))
    for (x, r) in ((XS_, RS + 0.09), (XB_, RB + 0.11)):
        ms.append(cyl(r + 0.08, 0.3, 32, 'steel', y0=YB0 - 0.4, oid=137, **kw).xf(T(x, 0, 0)))
    # 바닥 연결관(가는 관)
    ms.append(rod((XS_ + RS, YB0 + 0.15, 0), (XB_ - RB, YB0 + 0.15, 0), 0.26, 'steel', 16, oid=132, **kw))
    # 압력계 두 개(관 위)
    for x in (-1.2, 0.6):
        ms.append(rod((x, YB0 + 0.35, 0.0), (x, YB0 + 0.95, 0.0), 0.08, 'brass', 8, oid=133))
        ms.append(cyl(0.44, 0.2, 24, 'brass', oid=134).xf(chain(T(x, YB0 + 1.40, -0.05), Rx(math.pi / 2))))
        ms.append(cyl(0.37, 0.05, 24, 'white', oid=135).xf(chain(T(x, YB0 + 1.40, 0.06), Rx(math.pi / 2))))
    return ms

def ytube(ro, ri, y0, y1, mat, n, **kw):
    return tube(ro, ri, y1 - y0, n, mat, y0=y0, oid=136, **kw)

def half_cyl(r, y0, y1, mat, n=20, **kw):
    return lathe([(r, y0), (r, y1)], n, mat, a0=0.0, a1=math.pi, close=True, **kw)

def draw_pascal(cx):
    ph = cx.ph; u = cx.u
    push = np.clip(ph / 0.3, 0, 1) if ph < 0.7 else np.clip(1 - (ph - 0.7) / 0.25, 0, 1)
    push = 0.5 - 0.5 * math.cos(math.pi * push)
    ds = 1.6 * push; db = ds * (RS / RB) ** 2
    ys = 5.5 - ds; yb = 3.8 + db                 # 피스톤 아랫면 높이
    dr = 0.4 * math.sin(u * 0.5)
    cam = Cam(*lift_shot(((-1.5 + dr * 0.5, 8.0, 21.0), (-0.2, 6.0, 0.0), 35), 36)[:2], fov=35)
    ms = list(lab_ms()) + [shadow(-0.2, 0, 5, 2.3)] + cached('pascal', pascal_static)
    fm = 'fluid'
    ms.append(half_cyl(RS - 0.01, YB0 - 0.1, ys, fm, oid=140).xf(T(XS_, 0, 0)))
    ms.append(half_cyl(RB - 0.01, YB0 - 0.1, yb, fm, n=28, oid=140).xf(T(XB_, 0, 0)))
    ms.append(half_cyl(0.18, 0, XB_ - XS_, fm, n=12, oid=140).xf(chain(T(XS_, YB0 + 0.15, 0), Rz(-math.pi / 2))))
    # 피스톤 + 막대 + 손잡이, 큰 피스톤 위 무게추
    ms.append(cyl(RS - 0.01, 0.35, 20, 'alu2', y0=ys, oid=141).xf(T(XS_, 0, 0)))
    ms.append(cyl(0.09, 2.2, 8, 'steel', y0=ys + 0.35, oid=142).xf(T(XS_, 0, 0)))
    ms.append(box(1.3, 0.22, 0.3, 'red', oid=143).xf(T(XS_, ys + 2.6, 0)))
    ms.append(cyl(RB - 0.01, 0.45, 28, 'alu2', y0=yb, oid=144).xf(T(XB_, 0, 0)))
    ms.append(box(1.9, 1.1, 1.6, 'iron', oid=145).xf(T(XB_, yb + 1.0, -0.3)))
    fr = R3(ms, cam)
    img = fr.col
    # 액 속 압력 알갱이(어디나 같은 밀도)
    rng = np.random.default_rng(5)
    n = 70
    px = rng.uniform(XS_ - RB, XB_ + RB, n); py = rng.uniform(YB0 - 0.05, max(ys, yb), n)
    keep = ((np.abs(px - XS_) < RS - 0.08) & (py < ys)) | ((np.abs(px - XB_) < RB - 0.1) & (py < yb)) | ((np.abs(py - YB0 - 0.15) < 0.12) & (px > XS_) & (px < XB_))
    jx = 0.05 * np.sin(cx.t * 9 + np.arange(n)); jy = 0.05 * np.cos(cx.t * 8 + np.arange(n) * 1.3)
    P = np.stack([px + jx, py + jy, np.full(n, 0.01)], 1)[keep]
    points(fr, P, hx('fff6c0') if push > 0.3 else hx('ffd23c'), 1)
    # 압력계 바늘(둘이 같은 값)
    if push > 0.3:
        # 벽을 똑같이 미는 압력(작은 흰 화살표)
        for (x, y, dx, dy) in ((XS_ - RS + 0.12, 3.2, -1, 0), (XS_ + RS - 0.12, 3.6, 1, 0), (XB_ - RB + 0.15, 3.0, -1, 0),
                               (XB_ + RB - 0.15, 3.4, 1, 0), (XB_, 3.6, 0, -1), (XS_, YB0 + 0.1, 0, 1), (XB_, YB0 + 0.1, 0, 1)):
            x2, y2 = proj(cam, (x, y, 0.02)); chev(img, x2, y2, dx, dy, hx('fff4d0'), 3)
    for x in (-1.2, 0.6):
        gx, gy = proj(cam, (x, YB0 + 1.40, 0.1))
        a = math.pi * (1.25 - 1.0 * push)
        line2(img, gx, gy, gx + 9 * math.cos(a), gy - 9 * math.sin(a), hx('c83028'))
        put(img, gx, gy, INK)
    # 힘 화살표와 이름
    hx_, hy = proj(cam, (XS_, ys + 2.8, 0))
    for kk in range(3): chev(img, hx_, hy - 18 + kk * 5 + (cx.t * 16) % 5 * (push > 0.05 and ph < 0.3), 0, 1, YEL, 5)
    label(img, '10N', hx_ + 12, max(hy - 22, 172), YEL)
    if push > 0.2:
        bx, by = proj(cam, (XB_, yb + 1.7, 0.5))
        for kk in range(3): chev(img, bx, by - kk * 6, 0, -1, hx('ff9c60'), 7)
        label(img, '40N', bx + 14, by - 22, hx('ff9c60'))
    # 움직인 거리 눈금(4 : 1)
    s0x, s0y = proj(cam, (XS_ - RS - 0.35, 5.5 + 0.35, 0.3)); s1x, s1y = proj(cam, (XS_ - RS - 0.35, 5.5 - 1.6 + 0.35, 0.3))
    for j in range(5):
        y = s0y + (s1y - s0y) * j / 4; line2(img, s0x - 3, y, s0x, y, hx('8a93a6'))
    line2(img, s0x, s0y, s1x, s1y, hx('8a93a6'))
    cy_ = proj(cam, (XS_ - RS - 0.35, ys + 0.35, 0.3))[1]
    line2(img, s0x - 5, cy_, s0x + 1, cy_, YEL)
    b0x, b0y = proj(cam, (XB_ + RB + 0.4, 3.8 + 0.45, 0.3)); b1x, b1y = proj(cam, (XB_ + RB + 0.4, 3.8 + 0.45 + 0.4, 0.3))
    line2(img, b0x, b0y, b1x, b1y, hx('8a93a6'))
    for j in range(2):
        y = b0y + (b1y - b0y) * j; line2(img, b0x, y, b0x + 3, y, hx('8a93a6'))
    cyb = proj(cam, (XB_ + RB + 0.4, yb + 0.45, 0.3))[1]
    line2(img, b0x - 1, cyb, b0x + 5, cyb, hx('ff9c60'))
    if u > cx.beat * 6 - 0.01:
        label(img, '4칸', s0x - 30, (s0y + s1y) / 2 - 6, hx('c8d0e0'), FONTS)
        label(img, '1칸', b0x + 7, (b0y + b1y) / 2 - 6, hx('c8d0e0'), FONTS)
    lx, ly = proj(cam, (XS_, 1.5, 0.4)); label(img, '면적 1', lx - 18, ly + 4, hx('c8d0e0'), FONTS)
    lx, ly = proj(cam, (XB_, 1.5, 0.4)); label(img, '면적 4', lx - 18, ly + 4, hx('c8d0e0'), FONTS)
    if u >= cx.beat * 3 - 0.01:
        gx, gy = proj(cam, (-0.3, YB0 + 1.95, 0.0)); label(img, '압력 같음', gx - 24, gy - 16, hx('fff6c0'), FONTS)
    cx.tag_xy = (135, 390)
    return img

# ---------- clamp ----------
def draw_clamp(cx):
    u = cx.u; b = cx.beat
    grip = clamp_state(u, b)
    ang = integ(lambda x: clamp_w(x, b), 0, u, 64)
    heat = clamp_heat(u, b)
    drift = np.array([0.4 * math.sin(u * 0.5), 0.2 * math.sin(u * 0.33), 0])
    mv = lambda sh: (tuple(np.asarray(sh[0]) + drift), tuple(np.asarray(sh[1]) + drift), sh[2])
    cam = glide_cam(mv(SHOT['clamp']), mv(SHOT['clamp2']), (u - b * 4) / (mv_beats(cx) * b))   # 4박째부터 2박 동안
    ms = list(lab_ms()) + cached('rig', rig_static) + [shadow2(0.0, -0.8, 3.2, 2.2, floor_y=0.0)]
    ms += wheel_group(ang, M_OUT, parts=('disc', 'hub'))
    ms += corner_fixed(M_OUT, grip)
    fr = R3(ms, cam)
    heat_recolor(fr, M_OUT, ang, heat)
    img = fr.col
    # 냉각 바람: 가운데로 들어간 공기가 날개 사이를 지나 테두리 밖으로(디스크가 원심 펌프처럼)
    if u > b * 4.5:
        fade = min(1.0, (u - b * 4.5) / b)
        for j in range(14):
            a = j * 2 * math.pi / 14 + 0.11
            if abs(((a - math.pi / 2) + math.pi) % (2 * math.pi) - math.pi) < 0.62: continue
            ph_ = (cx.t * 1.3 + hash01(j, 3)) % 1.0
            r0 = RD + 0.05 + ph_ * 1.1; r1 = r0 + 0.32
            sw = 0.18 * ph_
            p0 = (M_OUT @ np.r_[r0 * math.cos(a - sw), r0 * math.sin(a - sw), 0.0, 1])[:3]
            p1 = (M_OUT @ np.r_[r1 * math.cos(a - sw - 0.06), r1 * math.sin(a - sw - 0.06), 0.0, 1])[:3]
            x0, y0 = proj(cam, p0); x1, y1 = proj(cam, p1)
            if fade * (1 - ph_) < 0.15: continue
            col = hx('c8ecff') if ph_ < 0.6 else hx('6a9ad0')
            line2(img, x0 + 1, y0 + 1, x1 + 1, y1 + 1, INK); line2(img, x0, y0, x1, y1, col)
            chev(img, x1, y1, x1 - x0, y1 - y0, col, 4)
    # 열 아지랑이 알갱이
    for kk in range(18):
        age = (cx.t * 0.8 + kk / 18) % 1.0
        a = kk * 2.4
        p = (M_OUT @ np.r_[1.3 * math.cos(a), 1.3 * math.sin(a) + age * 1.2, 0.3, 1])[:3]
        x, y = proj(cam, p)
        if hash01(kk, math.floor(cx.t * 8)) < heat * (1 - age) * 0.9: put(img, x + 2 * math.sin(cx.t * 6 + kk), y, GLOW[3 + (kk % 2)])
    # 확대경: 패드가 디스크를 무는 단면
    if u < b * 4.5:
        ins = clamp_inset(grip, ang, heat, cx.t)
        sx, sy = proj(cam, (M_OUT @ np.r_[0, RPAD, 0.3, 1])[:3])
        magnifier(img, ins, 205, 216, 54, src_xy=(sx, sy))
        if u > b * 0.3:
            label(img, '패드', 160, 256, hx('d8c8a8'), FONTS); label(img, '디스크', 222, 256, hx('c4ccd8'), FONTS)
    cx.tag_xy = (8, 384)
    return img

def rig_static():
    """시험대: 너클 아래팔을 받치는 빨간 기둥 + 바닥판, 뒤로 구동축 받침."""
    ms = []
    ms.append(box(0.5, RT - 2.25, 0.5, 'red', oid=125).xf(T(0.0, (RT - 2.25) / 2, -0.95)))
    ms.append(box(2.6, 0.18, 2.2, 'red', oid=126).xf(T(0.0, 0.09, -1.2)))
    ms.append(box(0.4, RT - 0.2, 0.4, 'red', oid=125).xf(T(0.0, (RT - 0.2) / 2, -3.6)))
    ms.append(box(1.6, 0.18, 1.6, 'red', oid=126).xf(T(0.0, 0.09, -3.6)))
    return ms

def clamp_inset(grip, ang, heat, t):
    Mx = M_CUT
    ms = wheel_group(ang, Mx, parts=('disc',), clip=CLIP_ASM) + corner_fixed(Mx, grip, clip=CLIP_ASM)
    c0 = (Mx @ np.r_[0, RPAD + 0.02, -0.02, 1])[:3]
    cam = Cam(c0 + np.array([0.25, 0.35, 2.9]), c0, fov=24, W=110, H=110)
    fr = R3(ms, cam, bg=hx('0c1226'))
    heat_recolor(fr, Mx, ang, heat)
    img = fr.col
    if grip > 0.5:
        # 마찰면 불티
        for kk in range(10):
            x = 55 + (hash01(kk, math.floor(t * 20)) - 0.5) * 30
            y = 55 + (hash01(kk + 9, math.floor(t * 20)) - 0.5) * 60
            put(img, x, y, FIRE[4])
    return img

# ---------- lock / abs ----------
def draw_lock_abs(cx):
    sid = cx.seg['id']; u = cx.u
    v, s = lock_car(cx)
    ep = cx.ep; sl = [s_ for s_ in ep.segs if s_['id'] == 'lock'][0]
    tl = cx.t - sl['t0']
    if sid == 'lock':
        ang = 0.6; pr = 1.0; slip = 1.0
        skid = (0.0, max(0.0, s))
        cam = cam_of(SHOT['lock'], (0.5 * math.sin(u * 0.6), 0, 0))
    else:
        ang = 0.6 + abs_angle(cx); pr, slip = abs_slip(cx.ph)
        s_end = 16.0 * (sl['t1'] - sl['t0']) - 16.0 * 0.025 * (sl['t1'] - sl['t0']) ** 2
        skid = (s - s_end, s)
        dr = np.array([0.4 * math.sin(u * 0.5), 0, 0])
        mv = lambda sh: (tuple(np.asarray(sh[0]) + dr), tuple(np.asarray(sh[1]) + dr), sh[2])
        cam = glide_cam(mv(SHOT['lock']), mv(SHOT['abs']), u / (mv_beats(cx) * cx.beat))   # 구간 첫 박부터 2박 동안
    ms = list(lab_ms()) + road_meshes(s) + place(cached('car', car_static), body_tilt(0.012)) + [shadow2(-0.5, -2.5, 11, 5.5)]
    ms += corner_fixed(M_OUT, pr)
    ms += wheel_group(ang, M_OUT)
    fr = R3(ms, cam)
    img = fr.col
    # 스키드 마크(잠긴 타이어가 길에 남긴 검은 줄 세 개)
    sel = np.isin(fr.oid, (110, 899))
    P = fr.P[sel]; az = np.abs(P[:, 2])
    on = (P[:, 0] > skid[0]) & (P[:, 0] < skid[1]) & ((az < 0.22) | ((az > 0.4) & (az < 0.88)))
    fresh = np.clip(1 - (P[:, 0] - skid[0]) / 40.0, 0.35, 1)
    col = img[sel]; col[on] = col[on] * (1 - 0.62 * fresh[on, None]); img[sel] = col
    # 타이어 연기(잠김): 도트 덩어리(테두리 + 밝은 면)
    fade = 1.0 if sid == 'lock' else max(0.0, 1 - u / 0.6)
    if fade > 0:
        puffs = []
        for kk in range(14):
            age = (cx.t * 0.9 + kk / 14) % 1.0
            p = (0.6 + age * 8.0, 0.2 + age * 2.6 + 0.4 * math.sin(kk * 1.7), 1.3 + 0.9 * math.sin(kk * 2.1))
            x, y = proj(cam, p); rr = (4.0 + age * 16.0) * fade * (1 - 0.7 * max(0, age - 0.65) / 0.35)
            puffs.append((x, y, rr, age))
        yy, xx = np.ogrid[0:480, 0:270]
        outer = np.zeros((480, 270), bool); inner = np.zeros_like(outer); hl = np.zeros_like(outer); old = np.zeros_like(outer)
        for (x, y, rr, age) in puffs:
            if rr < 1.5: continue
            d2 = (xx - x) ** 2 + (yy - y) ** 2
            outer |= d2 <= rr * rr; inner |= d2 <= (rr - 1.3) ** 2
            hl |= (xx - (x - rr * 0.28)) ** 2 + (yy - (y - rr * 0.32)) ** 2 <= (rr * 0.55) ** 2
            if age > 0.55: old |= d2 <= (rr - 1.3) ** 2
        img[outer] = hx('4e525e'); img[inner] = hx('8a8e9a'); img[inner & hl] = hx('b4b8c2')
        img[old & ~hl] = hx('6e727e')
    if sid == 'abs':
        abs_overlay(img, cx, cam, ang, pr, slip)
    cx.tag_xy = (8, 390)
    return img

def abs_overlay(img, cx, cam, ang, pr, slip):
    ep = cx.ep; sl = [s_ for s_ in ep.segs if s_['id'] == 'lock'][0]; sa = [s_ for s_ in ep.segs if s_['id'] == 'abs'][0]
    tl = cx.t - sl['t0']; t0 = sa['t0'] - sl['t0']
    v = 16.0 * (1 - 0.05 * tl); w = v / RT * (1 - slip)
    # 확대경: 톤 링 + 바퀴 속도 센서(이빨이 지날 때마다 신호)
    ins = abs_inset(ang, cx.t, w)
    sx, sy = proj(cam, (M_OUT @ np.r_[0.75, -0.75, -1.25, 1])[:3])
    magnifier(img, ins, 214, 226, 46, src_xy=(sx, sy))
    label(img, '바퀴 속도 센서', 172, 274, hx('6ad8e8'), FONTS)
    # 그래프: 차 속도(흰 점선), 바퀴 속도(초록), 브레이크 압력(주황)
    x0, y0, gw, gh = 10, 336, 250, 46      # 쇼츠: 자막 아래가 아니라 바퀴 밑 빈 바닥 쪽에
    img[y0 - 2:y0 + gh + 2, x0 - 2:x0 + gw + 2] = INK
    img[y0 - 3:y0 + gh + 3, x0 - 3:x0 + gw + 3] = hx('05060c'); img[y0 - 2:y0 + gh + 2, x0 - 2:x0 + gw + 2] = hx('3a4466')
    img[y0:y0 + gh, x0:x0 + gw] = hx('0a1024')
    for gy in (y0 + 15, y0 + 31): img[gy, x0:x0 + gw:3] = hx('1c2848')
    for xx in range(gw):
        tt = tl - (gw - 1 - xx) * 0.012
        if tt < 0: continue
        vc = 1 - 0.05 * tt
        if tt < t0: vw, pp = 0.0, 1.0
        else:
            pp, sl_ = abs_slip(((tt - t0) / ep.beat) % 1.0); vw = vc * (1 - sl_)
        yc = int(y0 + 3 + (1 - vc) * 26); yw = int(y0 + 3 + (1 - vw) * 26); yp = int(y0 + gh - 3 - pp * 12)
        X = x0 + xx
        if xx % 4 < 2: img[yc:yc + 2, X] = hx('e8ecf4')
        img[yw:yw + 2, X] = hx('40e070'); img[min(yw + 2, y0 + gh - 1), X] = hx('1c7a3a')
        img[max(y0, yp - 1):yp + 1, X] = hx('ffb040')
    img[y0:y0 + gh, x0 + gw - 1] = YEL
    label(img, '차', x0 + 2, y0 + 1, hx('e8ecf4'), FONTS, box=False)
    label(img, '바퀴', x0 + 16, y0 + 1, hx('40e070'), FONTS, box=False)
    label(img, '압력', x0 + 2, y0 + gh - 14, hx('ffb040'), FONTS, box=False)
    on = pr > 0.5
    label(img, '잡기' if on else '풀기', x0 + gw - 34, y0 + gh - 15, hx('ff9060') if on else hx('60e090'))

def tooth_on(ang):
    """센서(-45도) 앞에 이빨이 있나."""
    return ((-math.pi / 4 - ang) * NTEETH / (2 * math.pi)) % 1 < 0.5

def abs_inset(ang, t, w=0.0):
    Mx = M_OUT
    ms = [m.xf(Rz(ang)) for m in cached('tone', tone_ring)] + cached('sens', sensor_static)
    ms = place(ms, Mx)
    ms += place([zcyl(0.40, -1.5, -1.0, 20, 'dark', oid=34)], Mx)
    c0 = (Mx @ np.r_[0.50, -0.50, -1.25, 1])[:3]
    cam = Cam(c0 + np.array([1.0, -0.5, -3.0]), c0, fov=24, W=96, H=96)
    fr = R3(ms, cam, bg=hx('0c1226'))
    img = fr.col
    on = tooth_on(ang)
    x, y = proj(cam, (Mx @ np.r_[0.74 * 0.7071, -0.74 * 0.7071, -1.25, 1])[:3])
    if on: circle2(img, x, y, 4, hx('ffe060'))
    # 센서 신호(이빨이 지날 때마다 켜짐·꺼짐)
    y0 = 74; img[y0 - 2:y0 + 14, 4:92] = img[y0 - 2:y0 + 14, 4:92] * 0.3 + hx('060a18') * 0.7
    f = NTEETH * w / (2 * math.pi)            # 초당 이빨 수
    ph0 = (-math.pi / 4 - ang) * NTEETH / (2 * math.pi)
    for xx in range(6, 90):
        dtt = (89 - xx) * 0.0025
        st = ((ph0 + f * dtt) % 1) < 0.5
        yy = y0 + (1 if st else 10)
        img[yy, xx] = hx('6ae8f0')
        if xx > 6:
            stp = ((ph0 + f * (dtt + 0.0025)) % 1) < 0.5
            if stp != st: img[y0 + 1:y0 + 11, xx] = hx('6ae8f0')
    return img

# ---------------- 진입 ----------------
def draw3(cx):
    sid = cx.seg['id']
    if sid == 'real': return draw_real(cx)
    if sid == 'flow': return draw_flow(cx)
    if sid == 'pascal': return draw_pascal(cx)
    if sid == 'clamp': return draw_clamp(cx)
    return draw_lock_abs(cx)
