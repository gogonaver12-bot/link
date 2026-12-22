"""도트 원리 공통 무대: 재료 색 띠, 실험실 바닥·벽·창문, 카메라 이동, 확대경, 화살표, 입자.
모든 편이 같은 무대를 써서 채널 느낌을 맞춘다."""
import numpy as np, math
from pix3d import *

MATS = {
    # 바닥·벽(남색 실험실)
    'floor': ramp('080b18', '0e1326', '141b34', '1a2442', '222e54', '2e3c6a'),
    'wall':  ramp('0a0d1e', '10152c', '161d3a', '1e2748', '28335a', '384676'),
    'trim':  ramp('121630', '1c2442', '28335a', '374574', '4b5c94', '6a7cb4'),
    'win':   ramp('0b0f22', '121a36', '1a2650', '24346a', 'f0a050', 'ffe0a0'),
    'winb':  ramp('0a1430', '10204a', '18306a', '24488c', '3a66b0', '6a96d8'),
    # 금속
    'alu':   ramp('1e2230', '343a4e', '50586e', '737d96', '9ba6bc', 'd8e0ec'),
    'alu2':  ramp('262a3a', '3e4458', '5c6580', '828ca8', 'aab4ca', 'e4eaf4'),
    'steel': ramp('16181f', '262a34', '3c4250', '5c6474', '8a93a6', 'e2e8f2'),
    'dark':  ramp('0c0c12', '16161e', '22232c', '30323e', '444756', '6c7080'),
    'iron':  ramp('1a120e', '2c1e18', '402c22', '5a3e2e', '7a5640', 'b08c6c'),
    'brass': ramp('2e1c06', '5a380c', '8a5a14', 'c08a24', 'e6ba48', 'fff0a0'),
    'copper': ramp('2e1006', '5a220c', '8e3a14', 'c45a22', 'ec8a3e', 'ffd09a'),
    # 색 칠한 것
    'red':   ramp('2e0810', '5e101c', '981c28', 'cc3030', 'ee5a44', 'ffb49a'),
    'blue':  ramp('0a1636', '122a62', '1a4496', '2a66c4', '4e92e6', 'b4dcff'),
    'teal':  ramp('06201e', '0c3a36', '146056', '1e8a78', '34b49a', '9cf0d8'),
    'white': ramp('2a2e40', '4e5468', '7c8498', 'aab2c4', 'd4dae6', 'ffffff'),
    'black': ramp('08080c', '101016', '18181f', '22222a', '30303a', '50505c'),
    'yellow': ramp('3a2804', '6e4c08', 'a8780e', 'e0aa1c', 'ffd23c', 'fff4b0'),
    'green': ramp('0a2010', '12381a', '1c5a28', '2a823a', '44aa52', 'a8f0a0'),
    'oil':   ramp('2a1404', '4a2406', '6e380a', '98520e', 'c47418', 'f0b048'),
    'cut':   ramp('3e2731', '5a3a3a', '733e39', '8b5a4a', 'b86f50', 'e4a672'),
    'cutw':  ramp('4a1e10', '7a361a', 'b05a2a', 'd88446', 'f0b070', 'fff0d6'),
    'cut2':  ramp('1a2a4a', '24406a', '345c8e', '4a7cb0', '6a9cd0', 'c8e0ff'),
    # 빛나는 것
    'fire':  ramp('5a1000', 'a02a00', 'e05a08', 'ff9420', 'ffd060', 'fffbe0'),
    'glow':  ramp('3a0808', '7a1408', 'c03010', 'f06a1c', 'ffa040', 'ffe8a0'),
    'gasb':  ramp('0c2a44', '144468', '1e6494', '3a8cc0', '70b8e6', 'cdeeff'),
    'smoke': ramp('1e1a18', '322c28', '4a423c', '645a52', '82766c', 'b0a498'),
    '_shiny': {'steel', 'alu2', 'brass', 'copper', 'white'},
}
BG = hx('070a16')
P = {k: v for k, v in MATS.items() if not k.startswith('_')}

def hatch(Pw):
    """단면 빗금(도면처럼): 45도 선, 밝은 면 위 어두운 선."""
    return np.full(len(Pw), 1)

def floor_tiles(Pw):
    t = 0.9
    gx = (np.abs(((Pw[:, 0] / t) + 0.5) % 1 - 0.5) < 0.035) | (np.abs(((Pw[:, 2] / t) + 0.5) % 1 - 0.5) < 0.035)
    return np.where(gx, -2, -1)

def wall_panels(Pw):
    gx = (np.abs(((Pw[:, 0] / 1.6) + 0.5) % 1 - 0.5) < 0.02)
    gy = (np.abs(Pw[:, 1] - 1.2) < 0.03) | (np.abs(Pw[:, 1] - 3.6) < 0.03)
    return np.where(gx | gy, -2, 0)

def city(Pw):
    """창문 안 도시 불빛: 아래가 밝고 건물 실루엣."""
    x = Pw[:, 0]; y = Pw[:, 1]
    bh = 1.4 + 1.2 * np.abs(np.sin(np.floor(x * 3.1) * 1.7)) + 0.5 * np.abs(np.sin(np.floor(x * 7.3) * 2.3))
    bld = y < bh
    cx_, cy_ = np.floor(x * 6), np.floor(y * 4)
    inner = ((x * 6) % 1 > 0.25) & ((x * 6) % 1 < 0.75) & ((y * 4) % 1 > 0.25) & ((y * 4) % 1 < 0.75)
    lit = bld & inner & (np.sin(cx_ * 12.9898 + cy_ * 78.233) > 0.55)
    return np.where(lit, 0, np.where(bld, -4, -3))

def shadow(cx_, cz_, rx, rz, floor_y=0.0, n=24):
    """바닥 그림자(납작한 타원판)."""
    m = cyl(1.0, 0.004, n, 'floor', outline=False, oid=899, pattern=lambda Pw: np.full(len(Pw), -3))
    return m.xf(chain(T(cx_, floor_y + 0.003, cz_), Sc(rx, 1, rz)))

def lab(width=14, depth=10, wall_z=-4.0, windows=True, floor_y=0.0):
    ms = [box(width, 0.2, depth, 'floor', pattern=floor_tiles, outline=False, oid=900).xf(T(0, floor_y - 0.1, wall_z + depth / 2))]
    ms.append(box(width, 6, 0.3, 'wall', pattern=wall_panels, outline=False, oid=901).xf(T(0, floor_y + 3, wall_z - 0.15)))
    ms.append(box(width, 0.25, 0.4, 'trim', oid=902).xf(T(0, floor_y + 0.12, wall_z + 0.1)))
    if windows:
        for i, x in enumerate(np.arange(-width / 2 + 1.2, width / 2 - 0.8, 2.0)):
            ms.append(box(1.5, 2.2, 0.05, 'win', emit=True, pattern=city, oid=910 + i, outline=False).xf(T(x, floor_y + 2.6, wall_z + 0.02)))
            for dx in (-0.78, 0.78):
                ms.append(box(0.08, 2.4, 0.2, 'trim', oid=930 + i).xf(T(x + dx, floor_y + 2.6, wall_z + 0.08)))
            ms.append(box(1.66, 0.1, 0.25, 'trim', oid=950 + i).xf(T(x, floor_y + 1.45, wall_z + 0.1)))
            ms.append(box(0.06, 2.2, 0.12, 'trim', oid=970 + i).xf(T(x, floor_y + 2.6, wall_z + 0.06)))
    return ms

# ---------- 카메라 이동 ----------
def ease(k): k = min(1, max(0, k)); return k * k * (3 - 2 * k)
def lerp(a, b, k): return np.asarray(a, float) * (1 - k) + np.asarray(b, float) * k
def cam_blend(shotA, shotB, k):
    """shot = (eye, target, fov)"""
    e = ease(k)
    return Cam(lerp(shotA[0], shotB[0], e), lerp(shotA[1], shotB[1], e), fov=float(lerp(shotA[2], shotB[2], e)))

# ---------- 2D 도구(270x480 위) ----------
YEL = hx('ffd23c'); WHT = hx('ffffff'); INK = hx('05060c')

def arrow2(img, x0, y0, x1, y1, col, head=4, thick=1):
    for o in range(-(thick // 2), thick // 2 + 1):
        line2(img, x0 + (o if abs(y1 - y0) > abs(x1 - x0) else 0), y0 + (o if abs(y1 - y0) <= abs(x1 - x0) else 0),
              x1 + (o if abs(y1 - y0) > abs(x1 - x0) else 0), y1 + (o if abs(y1 - y0) <= abs(x1 - x0) else 0), col)
    a = math.atan2(y1 - y0, x1 - x0)
    for s in (-1, 1):
        line2(img, x1, y1, x1 - head * math.cos(a + s * 0.6), y1 - head * math.sin(a + s * 0.6), col)

def chevrons(img, x0, y0, x1, y1, t, col, gap=9, size=3):
    """흐름 방향으로 움직이는 > 표시들."""
    L = math.hypot(x1 - x0, y1 - y0); a = math.atan2(y1 - y0, x1 - x0)
    if L < 1: return
    off = (t * 30) % gap
    d = off
    while d < L:
        x = x0 + (x1 - x0) * d / L; y = y0 + (y1 - y0) * d / L
        for s in (-1, 1):
            line2(img, x, y, x - size * math.cos(a + s * 0.8), y - size * math.sin(a + s * 0.8), INK)
        for s in (-1, 1):
            line2(img, x, y - 1, x - size * math.cos(a + s * 0.8), y - 1 - size * math.sin(a + s * 0.8), col)
        d += gap

def magnifier(img, inset, cx, cy, r, src_xy=None, ring=YEL, label=None):
    """inset(=확대 렌더 결과 이미지)를 원 안에 넣고 노란 테두리와 점선."""
    H, W = img.shape[:2]; h, w = inset.shape[:2]
    m = disc_mask(H, W, cx, cy, r)
    ys, xs = np.nonzero(m)
    iy = np.clip(ys - cy + h // 2, 0, h - 1).astype(int); ix = np.clip(xs - cx + w // 2, 0, w - 1).astype(int)
    img[ys, xs] = inset[iy, ix]
    if src_xy is not None:
        sx, sy = src_xy
        a = math.atan2(sy - cy, sx - cx)
        for s in (-1, 1):
            px = cx + r * math.cos(a + s * 1.2); py = cy + r * math.sin(a + s * 1.2)
            line2(img, px, py, sx, sy, WHT, dash=2)
        circle2(img, sx, sy, 3, YEL, 1)
    circle2(img, cx, cy, r + 2, INK, 2)
    circle2(img, cx, cy, r, ring, 3)

def hash01(i, k=0):
    return (np.sin(np.asarray(i, float) * 12.9898 + k * 78.233) * 43758.5453) % 1.0
