"""카메라 편(2세대, 3D 도트). 기계식 포컬플레인 셔터 + 디지털 이미지 센서.
실제 치수(근사, mm):
  풀프레임 센서 36 x 24mm (Wikipedia Full-frame DSLR), 미러리스 E마운트: 플랜지 거리 18mm, 안지름 46.1mm (Wikipedia Sony E-mount)
  몸체 128 x 94(뷰파인더 포함) x 40mm + 그립, 50mm급 렌즈(지름 66, 길이 56)
  셔터 유닛 52 x 54mm, 열림 38 x 26mm, 날개 4장씩(앞막·뒷막) 40 x 8mm
  막 이동 시간 약 4ms로 가정(1/250초 동기 카메라: 동기 속도 = 두 막이 센서 전체를 여는 가장 짧은 노출)
  → 1/1000초 틈 = 24mm x 1ms / 4ms = 6mm
  센서 픽셀: 2,400만 화소(6000 x 4000) → 픽셀 간격 36/6000 = 6µm. 베이어 RGGB(초록 절반).
비트 beats/s-camera 72bpm 10마디(박 0.833초). CYCLE_BEATS=4: 한 사이클 = 한 마디, 구간은 모두 1마디."""
import numpy as np, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import *
from PIL import Image, ImageDraw, ImageFont

ENGINE3 = True
SCENE_Y = 120
REAL_PERIOD = 0.004          # 셔터 막이 센서(24mm)를 지나는 시간 약 4ms(가정)
CYCLE_BEATS = 4
BPM = 72                     # 노래 beats/s-camera
BEAT = 60 / BPM
MS1, MS2 = 4.0, 1.25         # 느린 구간 1박 = 몇 ms(그림이 박 단위라 고정, 속도 배율은 BEAT로 계산)
def slow_lab(ms): return f'1/{int(round(BEAT / (ms / 1000))):,} 속도'
NEXT_TEXT = '다음 원리: 체중계는 몸무게를 어떻게 잴까?'
LOOP_MODE = 'cycle'          # 첫 구간(박마다 찰칵)은 한 마디 주기로 반복 → 같은 위상으로 이어짐

TC = {'c1': (60, 66, 90), 'open': (200, 150, 20), 'c2': (90, 110, 150), 'cock': (110, 80, 190),
      'slit': (200, 90, 40), 'ml': (40, 130, 190), 'cf': (60, 140, 70), 'pd': (110, 80, 190), 'pe': (20, 150, 190),
      'bay': (60, 140, 70), 'gray': (90, 96, 120), 'dem': (200, 90, 40), 'roll': (200, 50, 60), 'glob': (50, 150, 70)}
SEGMENTS = [
    dict(id='real', bars=1, label='실제 속도', sub='미러리스 절개도 · 박마다 찰칵',
         caps=[(0, '찰칵 1/1000초', '빛을 어떻게 잡지?', 'How does a camera catch light?')]),
    dict(id='slow1', bars=1, label=slow_lab(MS1), sub='셔터 정면 · 1/125초 · 1박 = 4ms',
         caps=[(0, '센서 앞에 커튼 2장', '앞막이 내려가 열고', 'Two curtains guard the sensor'),
               (2, '뒷막이 따라 내려와', '닫으면 찰칵 끝', 'The 2nd curtain closes it')],
         tags=[(0, 1, '앞막|1ST CURTAIN', TC['c1']), (1, 2, '활짝 열림|FULLY OPEN', TC['open']),
               (2, 3, '뒷막|2ND CURTAIN', TC['c2']), (3, 4, '다시 장전|RECOCK', TC['cock'])]),
    dict(id='slow2', bars=1, label=slow_lab(MS2), sub='1/1000초 · 1박 = 1.25ms',
         caps=[(0, '1/1000초는 다르다', '뒷막이 바로 출발', 'At 1/1000 s the 2nd curtain chases'),
               (2, '6mm 틈이 4ms 만에', '센서를 훑는다', 'A 6 mm slit sweeps the sensor')],
         tags=[(0, 4, '틈 6mm|SLIT 6 mm', TC['slit'])]),
    dict(id='sensor1', bars=1, label='센서 확대', sub='픽셀 하나 6µm · 2,400만 화소',
         caps=[(0, '센서엔 빛 통이', '2,400만 개', '24 million light buckets'),
               (2, '렌즈 · 색 필터 ·', '포토다이오드', 'Microlens, filter, photodiode')],
         tags=[(0, 1, '마이크로렌즈|MICROLENS', TC['ml']), (1, 2, '색 필터|COLOR FILTER', TC['cf']),
               (2, 4, '포토다이오드|PHOTODIODE', TC['pd'])]),
    dict(id='sensor2', bars=1, label='센서 확대', sub='빛 알갱이(광자) → 전자',
         caps=[(0, '빛 알갱이가 닿으면', '전자가 생긴다', 'Photons knock out electrons'),
               (2, '전자가 많을수록', '밝은 픽셀', 'More electrons = brighter')],
         tags=[(0, 4, '광전 효과|PHOTOELECTRIC', TC['pe'])]),
    dict(id='bayer1', bars=1, label='반전', sub='색 필터 배열(베이어) · 24 x 24칸 확대',
         caps=[(0, '빨 초 초 파 필터', '초록이 절반', 'RGGB: half the filters are green'),
               (2, '반전! 픽셀은', '색을 못 본다', 'Twist: every pixel is colorblind')],
         tags=[(0, 2, 'RGGB 필터|BAYER FILTER', TC['bay']), (2, 3, '한 칸 = 한 색|ONE COLOR EACH', TC['bay']),
               (3, 4, '밝기만 기록|BRIGHTNESS ONLY', TC['gray'])]),
    dict(id='bayer2', bars=1, label='색 계산', sub='이웃 칸을 섞어 색 채우기',
         caps=[(0, '이웃 칸을 섞어', '색을 계산한다', 'Colors are computed (demosaicing)'),
               (2, '색의 2/3는', '계산으로 채운 것', '2 of 3 colors are filled in')],
         tags=[(0, 4, '디모자이킹|DEMOSAICING', TC['dem'])]),
    dict(id='read1', bars=1, label='롤링 셔터', sub='위에서부터 한 줄씩 읽기',
         caps=[(0, '4,000줄을', '위에서 한 줄씩 읽는다', 'Rows are read one by one'),
               (2, '빨리 도는 날개는', '휘어 찍힌다', 'Fast blades bend: rolling shutter')],
         tags=[(0, 4, '롤링 셔터|ROLLING SHUTTER', TC['roll'])]),
    dict(id='read2', bars=1, label='글로벌 셔터', sub='모든 줄을 한 번에',
         caps=[(0, '글로벌 셔터는', '모든 줄을 한 번에', 'Global shutter: all rows at once'),
               (2, '찰칵 한 번 =', '2,400만 번의 측정', 'One click = 24 million measurements')],
         tags=[(0, 4, '글로벌 셔터|GLOBAL SHUTTER', TC['glob'])]),
    dict(id='end', bars=1, label='원리 #23', sub='기계 속 · 비트 머신'),
]
# 소리 성격: 셔터 '찰칵'(click) + 날개 '틱' + 장전 '철컥'(clunk) + 광자 '톡톡'(tick) + 읽기 '지직'(buzz)
SFX = {
    'real': [(0.0, 'click', 1.0), (0.0, 'whoosh', 0.5), (0.25, 'click', 0.9), (0.5, 'click', 0.9), (0.75, 'click', 0.9)],
    'slow1': [(0.0, 'click', 1.0), (0.25, 'whoosh', 0.6), (0.5, 'click', 1.0), (0.75, 'clunk', 0.8)],
    'slow2': [(0.0, 'click', 1.0), (0.0, 'whoosh', 0.5), (0.25, 'tick', 0.9), (0.5, 'tick', 0.9), (0.75, 'tick', 0.9)],
    'sensor1': [(0.0, 'tick', 1.0), (0.25, 'tick', 0.9), (0.5, 'tick', 0.9), (0.75, 'tick', 0.9), (0.0, 'hiss', 0.3)],
    'sensor2': [(k / 8, 'tick', 1.0 if k % 2 == 0 else 0.45) for k in range(8)],
    'bayer1': [(0.0, 'clunk', 0.7), (0.25, 'click', 0.7), (0.5, 'click', 0.7), (0.75, 'buzz', 0.8)],
    'bayer2': [(0.0, 'tick', 0.9), (0.25, 'tick', 0.9), (0.5, 'whoosh', 0.5), (0.5, 'tick', 0.9), (0.75, 'tick', 0.9)],
    'read1': [(0.0, 'buzz', 0.7), (0.25, 'buzz', 0.7), (0.5, 'buzz', 0.7), (0.75, 'clunk', 0.7)],
    'read2': [(0.0, 'hit', 0.7), (0.25, 'tick', 0.7), (0.5, 'tick', 0.7), (0.75, 'click', 0.8)],
    'end': [(0.0, 'click', 0.7), (0.25, 'click', 0.6), (0.5, 'click', 0.6), (0.75, 'click', 0.6)],
}
BASE = {'sensor2': 4, 'bayer2': 4}

# =====================================================================
# 재료
# =====================================================================
M = dict(MATS)
M.update({
    'body':  ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),   # 검은 몸체
    'grip':  ramp('101016', '181425', '262b44', '3a4466', '5a6988', '8b9bb4'),
    'capb':  ramp('3e2731', '5a3a3a', '733e39', '8b5a4a', 'b86f50', 'e4a672'),   # 몸체 단면
    'glass': ramp('124e89', '2f6db8', '0099db', '86c8f0', 'b4dcff', 'ffffff'),
    'glcap': ramp('124e89', '2f6db8', '0099db', '86c8f0', 'b4dcff', 'ffffff'),
    'barrel': ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),
    'frame': ramp('16181f', '262a34', '3c4250', '5c6474', '8a93a6', 'c8d0dc'),
    'blade': ramp('101016', '181425', '262b44', '3a4466', '5a6988', '8b9bb4'),
    'blade2': ramp('3e2731', '733e39', 'b86f50', 'c28569', 'e4a672', 'ead4aa'),
    'sensor': ramp('1a0a2a', '2c1448', '3e2268', '5a3a8e', '8a6ac0', 'd0c0ff'),
    'sensl': ramp('5a3a10', 'b86f50', 'f8ae3a', 'fee761', 'fff2a0', 'ffffff'),
    'ceram': ramp('3a2c20', '5a4632', '7a6248', 'a08a6a', 'c8b496', 'eee0c4'),
    'pcb':   ramp('04180c', '082a14', '10401e', '18582a', '24743a', '58b06a'),
    'si':    ramp('1a2030', '262e44', '34405c', '4a5a7a', '6a7c9c', '9cb0cc'),
    'sicap': ramp('2a3244', '3a4466', '4a5a7a', '5a6988', '8b9bb4', 'c0cbdc'),
    'well':  ramp('0a0a14', '121426', '1a1e38', '24284a', '30365e', '444c7a'),
    'elec':  ramp('0a3a44', '106070', '1890a0', '2ce8f5', '86f0ff', 'ffffff'),
    'fr':    ramp('2e0810', '5e101c', 'a22633', 'e43b44', 'f77622', 'ffb49a'),
    'fg':    ramp('0a2010', '193c3e', '265c42', '3e8948', '63c74d', 'a8f0a0'),
    'fb':    ramp('0a1636', '124e89', '2f6db8', '0099db', '86c8f0', 'b4dcff'),
    'mlens': ramp('3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'e8eef6', 'ffffff'),
    'coil':  ramp('2e1006', '5a220c', '8e3a14', 'c45a22', 'ec8a3e', 'ffd09a'),
    'lcd':   ramp('0a0e1a', '101830', '182448', '24346a', '3a66b0', '86c8f0'),
})
M['_shiny'] = set(MATS['_shiny']) | {'glass', 'mlens', 'frame', 'blade2'}
BG = hx('070a16')

def eo(f, p=2.2):
    f = min(1.0, max(0.0, f)); return 1 - (1 - f) ** p
def clamp01(f): return min(1.0, max(0.0, f))
def bx(x0, x1, y0, y1, z0, z1, mat, **kw):
    return box(x1 - x0, y1 - y0, z1 - z0, mat, **kw).xf(T((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))

# =====================================================================
# 사진 속 장면(사과): u 0~1 왼→오, v 0~1 위→아래. 어떤 해상도로도 샘플 가능
# =====================================================================
def scene_rgb(u, v):
    u = np.asarray(u, float); v = np.asarray(v, float)
    sky = np.stack([70 + 60 * v, 130 + 70 * v, 220 - 10 * v], -1)
    img = sky
    gr = v > 0.74
    img = np.where(gr[..., None], np.stack([60 + 0 * u, 150 - 40 * (v - 0.74) * 3, 70 + 0 * u], -1), img)
    sun = (u - 0.82) ** 2 + ((v - 0.18) * 0.66) ** 2 < 0.008
    img = np.where(sun[..., None], np.array([255, 230, 110.0]), img)
    ax, ay = (u - 0.5) * 1.5, (v - 0.56)
    apple = ax ** 2 + ay ** 2 < 0.052
    shade = np.clip(1.0 - 2.4 * np.sqrt(np.maximum(0, (ax + 0.09) ** 2 + (ay + 0.08) ** 2)), 0.35, 1.0)
    img = np.where(apple[..., None], np.stack([228 * shade + 20, 50 * shade + 10, 50 * shade + 14], -1), img)
    hl = (ax + 0.08) ** 2 + (ay + 0.1) ** 2 < 0.0035
    img = np.where((apple & hl)[..., None], np.array([255, 200, 190.0]), img)
    stem = (np.abs(u - 0.5) < 0.018) & (v > 0.27) & (v < 0.35)
    img = np.where(stem[..., None], np.array([110, 60, 40.0]), img)
    leaf = ((u - 0.57) * 1.0) ** 2 / 0.006 + ((v - 0.29) * 1.0) ** 2 / 0.0016 < 1
    img = np.where(leaf[..., None], np.array([80, 190, 70.0]), img)
    return img

# =====================================================================
# 2D 도구(자물쇠 편과 같은 모양)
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

def callout(img, s, tx, ty, px, py, col, size=11):
    n = int(max(abs(px - tx), abs(py - ty))) + 1
    for o in ((1, 0), (0, 1), (0, 0)):
        c_ = INK if o != (0, 0) else np.asarray(col, float)
        for i in range(n + 1):
            k = i / max(n, 1); x = int(round(tx + (px - tx) * k)) + o[0]; y = int(round(ty + (py - ty) * k)) + o[1]
            if 0 <= x < img.shape[1] and 0 <= y < img.shape[0]: img[y, x] = c_
    px, py = int(px), int(py)
    img[py - 2:py + 3, px - 2:px + 3] = INK
    img[py - 1:py + 2, px - 1:px + 2] = col
    ptext(img, s, tx, ty - 7, col, size, box=True, center=True)

def star(img, x, y, r, col=None, ink=True):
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

def bg_dots(img, oid, t):
    H, W = img.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    o = int(t * 15)
    m = (oid == 0) & (((xx + o) % 14) == 0) & (((yy + o // 2) % 14) == 0)
    img[m] = hx('1c2442')

def bg_plain(t):
    img = np.empty((480, 270, 3)); img[:] = BG
    bg_dots(img, np.zeros((480, 270), int), t)
    return img

def P2(cam, p):
    s, _ = cam.proj(np.asarray(p, float)); return float(s[0]), float(s[1])

def oshot(target, yaw, elev, half):
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    fov = 2 * math.degrees(math.atan(half / 400.0))
    return (tuple(np.asarray(target, float) + d * 400.0), tuple(target), fov)
def drift(sh, t, ax=0.5, ay=0.35, per=None):
    e, tg, fv = sh
    w = 2 * math.pi / per if per else 0.9
    o = np.array([ax * math.sin(t * w), ay * math.sin(t * w + 1.3), 0.0])
    return (tuple(np.asarray(e) + o), tuple(np.asarray(tg) + o), fv)
def camof(sh): return Cam(sh[0], sh[1], fov=sh[2])
MOVE_B = 2   # 장면 안 카메라 이동 = 2박(박에서 시작, 2박 뒤 박에서 멈춤, smoothstep)
def _dir(sh):
    d = np.asarray(sh[0], float) - np.asarray(sh[1], float); return d / np.linalg.norm(d), float(np.linalg.norm(d))
def _dmix(a, b, k):
    H, W = a.shape[:2]
    bay = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 + 1 / 32
    thr = np.tile(bay, (H // 4 + 1, W // 4 + 1))[:H, :W]
    out = a.copy(); m = thr < k; out[m] = b[m]; return out
def two_view(shA, shB, k, paint):
    """A샷 → B샷을 천천히: 위치·확대는 smoothstep으로 미끄러지고, 각도는 정해진 칸으로만 되므로
    두 각도 그림을 도트 디더로 서서히 섞는다(한 번에 휙 바뀌지 않게). paint(cam) -> img. 반환 (img, 주 카메라)."""
    e = ease(k)
    (dA, LA), (dB, LB) = _dir(shA), _dir(shB)
    tg = lerp(shA[1], shB[1], e); fv = float(lerp(shA[2], shB[2], e)); L = LA + (LB - LA) * e
    def mk(d): return camof((tuple(tg + d * L), tuple(tg), fv))
    if np.allclose(dA, dB) or e <= 0 or e >= 1:
        cam = mk(dB if e >= 0.5 else dA); return paint(cam), cam
    ca, cb = mk(dA), mk(dB)
    return _dmix(paint(ca), paint(cb), e), (cb if e >= 0.5 else ca)
def rend(ms, cam, light=None):
    if light is None: return render([m for m in ms if m is not None], cam, M, bg=BG)
    return render([m for m in ms if m is not None], cam, M, bg=BG, light=light)

def seg_beat(cx):
    b0 = BASE.get(cx.seg['id'], 0)
    db = b0 + 4 * (cx.cyc + cx.ph)
    bi = b0 + int(round((cx.u - cx.beat_since) / cx.beat))
    return db, bi
def accent(cx): return math.exp(-cx.beat_since / 0.09)

def photo(img, x, y, w=30, h=20, k=1.0):
    """작은 사진 한 장(흰 테두리 + 사과 장면)."""
    x, y = int(x), int(y); H, W = img.shape[:2]
    if x - 3 < 0 or y - 3 < 0 or x + w + 3 > W or y + h + 3 > H: return
    img[y - 3:y + h + 3, x - 3:x + w + 3] = INK
    img[y - 2:y + h + 2, x - 2:x + w + 2] = hx('ffffff')
    uu, vv = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h)
    img[y:y + h, x:x + w] = scene_rgb(uu, vv) * k

# =====================================================================
# A. 카메라 절개도(오른쪽 반을 잘라냄, 단면 x=0)
# =====================================================================
CLA = ((1.0, 0.0, 0.0), 0.0)
def lens_el(r, z0, z1, b0, b1, mat='glass', oid=None):
    prof = [(0, z0 - b0), (r * 0.5, z0 - b0 * 0.75), (r * 0.85, z0 - b0 * 0.28), (r, z0), (r, z1),
            (r * 0.85, z1 + b1 * 0.28), (r * 0.5, z1 + b1 * 0.75), (0, z1 + b1)]
    return lathe(prof, 28, mat, close=False, clip=CLA, cap='glcap', oid=oid).xf(Rx(math.pi / 2))
def ztube(r_out, r_in, z0, z1, mat, oid, cap='capb'):
    return tube(r_out, r_in, z1 - z0, 28, mat, y0=z0, clip=CLA, cap=cap, oid=oid).xf(Rx(math.pi / 2))

_A = {}
def cam_static():
    if 'a' in _A: return _A['a']
    k = dict(clip=CLA, cap='capb')
    ms = []
    # 몸체 껍데기(두께 2.5mm): x -64~64, y -38~36, z -24~16
    ms += [bx(-64, 64, -38, 36, -24, -21.5, 'body', oid=1, **k), bx(-64, 64, 33.5, 36, -24, 16, 'body', oid=1, **k),
           bx(-64, 64, -38, -35.5, -24, 16, 'body', oid=1, **k), bx(-64, -61.5, -38, 36, -24, 16, 'body', oid=1, **k),
           bx(61.5, 64, -38, 36, -24, 16, 'body', oid=1, **k)]
    ms += [bx(-64, -24, -38, 36, 13.5, 16, 'body', oid=2, **k), bx(24, 64, -38, 36, 13.5, 16, 'body', oid=2, **k),
           bx(-24, 24, 24, 36, 13.5, 16, 'body', oid=2, **k), bx(-24, 24, -38, -24, 13.5, 16, 'body', oid=2, **k)]
    ms.append(bx(-20, 20, 36, 56, -26, 6, 'body', oid=3, **k))                      # 뷰파인더 혹
    ms.append(bx(-17, 17, 40, 52, -27.5, -26, 'lcd', oid=4, **k))                   # 접안부
    ms.append(bx(-64, -40, -38, 30, 16, 38, 'grip', oid=5))                          # 그립(왼쪽 반이라 안 잘림)
    ms.append(cyl(9, 5, 18, 'alu', y0=36, oid=6).xf(T(-34, 0, -10)))                  # 다이얼
    ms.append(bx(-40, 40, -30, 24, -27, -24, 'lcd', oid=7, **k))                    # 뒷화면
    ms.append(ztube(30, 23.05, 14, 18, 'steel', 8, cap='frame'))                     # 마운트(안지름 46.1)
    ms.append(bx(-50, 50, -30, 28, -9, -7.5, 'pcb', oid=9, **k))                    # 기판
    ms.append(bx(-24, 24, -19, 19, -3.0, -0.6, 'ceram', oid=10, **k))               # 센서 패키지
    # 셔터 유닛(52 x 54, 열림 38 x 26) z 3~7
    ms += [bx(-26, 26, 13, 27, 3, 7, 'frame', oid=12, **k), bx(-26, 26, -27, -13, 3, 7, 'frame', oid=12, **k),
           bx(-26, -19, -13, 13, 3, 7, 'frame', oid=12, **k), bx(19, 26, -13, 13, 3, 7, 'frame', oid=12, **k)]
    # 렌즈: 경통 z 18~74, 초점 링, 렌즈 알 5장 + 조리개
    ms.append(ztube(33, 30, 18, 74, 'barrel', 20, cap='frame'))
    ms.append(ztube(34.5, 33, 44, 62, 'grip', 21, cap='frame'))
    ms.append(ztube(33, 26.5, 70, 74, 'barrel', 22, cap='frame'))
    ms.append(lens_el(26, 66, 69, 3.5, 1.2, oid=30))
    ms.append(lens_el(22, 57, 59, 2.0, 2.4, oid=31))
    ms.append(lens_el(20, 50, 51.5, -1.5, 1.5, oid=32))
    ms.append(ztube(29.5, 9.0, 46.6, 47.4, 'blade', 33, cap='blade'))                # 조리개
    ms.append(lens_el(18, 37, 40, 2.6, 1.8, oid=34))
    ms.append(lens_el(16, 25, 27, 1.2, 2.2, oid=35))
    _A['a'] = ms
    return ms

def cam_dyn(press, flash, open_=False):
    k = dict(clip=CLA, cap='capb')
    ms = [cyl(4.5, 3.0, 16, 'alu2', y0=30 - press, oid=40).xf(T(-52, 0, 28)),
          bx(-18, 18, -12, 12, -0.6, 0.0, 'sensl' if flash else 'sensor', oid=11, emit=bool(flash), **k)]
    if open_:   # 앞막 접힘(열림 아래)
        for j in range(4): ms.append(bx(-20, 20, -21 - 1.2 * j, -13 - 1.2 * j, 4.6 + 0.3 * j, 4.9 + 0.3 * j, 'blade', oid=41, **k))
    else:
        for j in range(4): ms.append(bx(-20, 20, 5 - 6 * j, 13 - 6 * j, 4.6 + 0.3 * j, 4.9 + 0.3 * j, 'blade', oid=41, **k))
    return ms

SHA_HALF = 106.0
SHA = oshot((-8.0, 30.0, 22.0), 45, 30, SHA_HALF)
UA = 0.1
LIGHTA = np.array([0.55, 0.75, 0.45]); LIGHTA = LIGHTA / np.linalg.norm(LIGHTA)
def draw_cam_scene(cx, u, calm=False):
    """실제 속도: 박마다 찰칵(노출 1/1000초는 눈에 안 보임 → 센서 번쩍 + 사진 한 장). 한 마디 주기."""
    beat = cx.beat; bar = 4 * beat
    u = u % bar
    k = int(u / beat + 1e-6); f = (u - k * beat) / beat
    flash = f < 0.07
    press = 1.5 if f < 0.16 else 0.0
    e_, tg_, fv_ = drift(SHA, u, 1.6, 1.1, per=bar)
    tg_ = np.asarray(tg_) * UA; e_ = tg_ + (np.asarray(e_) - np.asarray(SHA[1])) / np.linalg.norm(np.asarray(SHA[0]) - np.asarray(SHA[1])) * 400.0
    cam0 = Cam(e_, tg_, fov=2 * math.degrees(math.atan(SHA_HALF * UA / 400.0)))
    if 'as' not in _A: _A['as'] = [m.xf(Sc(UA)) for m in cam_static()]
    ms = list(_A['as']) + [m.xf(Sc(UA)) for m in cam_dyn(press, flash, open_=flash)]
    fr = rend(ms, cam0, LIGHTA)
    class _CS:
        def proj(self_, P): return cam0.proj(np.asarray(P, float) * UA)
    cam = _CS()
    img = fr.col; bg_dots(img, fr.oid, u)
    # 빛줄기: 앞에서 평행하게 들어와 렌즈를 지나 센서에 모임(단면 위에 그림)
    ys = (17.0, 0.0, -17.0)
    gl = 1.0 if flash else 0.0
    for yy in ys:
        pts = [(0.4, yy, 150.0), (0.4, yy, 69.0)]
        end = (0.4, -yy * 0.0, 0.0) if flash else (0.4, yy * 7 / 69 * 0 + yy * (7.0 / 69.0) * 1.0, 7.0)
        segs = [(pts[0], pts[1]), (pts[1], end)]
        for (p0, p1) in segs:
            a = P2(cam, p0); b = P2(cam, p1)
            line2(img, a[0] + 1, a[1] + 1, b[0] + 1, b[1] + 1, INK)
            line2(img, a[0], a[1], b[0], b[1], hx('fee761') if flash else hx('feae34'))
    sx, sy = P2(cam, (0.4, 0.0, 0.0))
    if flash and not calm:
        star(img, sx, sy, 4 + 8 * (1 - f / 0.07)); burst(img, sx, sy, f / 0.07, n=10, r0=6, r1=20)
    # 사진 한 장: 박마다 카메라 위로 튀어나와 날아감
    if not calm:
        rise = 50 * eo(f / 0.6, 2.0)
        if f < 0.85:
            photo(img, 214, 232 - rise, 34, 23)
        ptext(img, f'찰칵 x{k + 1}', 50, 166, hx('fee761'), 13, box=True, center=True)
        # 셔터 버튼
        bxp, byp = P2(cam, (-52, 33, 28))
        if f < 0.16: star(img, bxp, byp - 4, 3)
    callout(img, '셔터', 64, 392, *P2(cam, (0.4, -20, 5.5)), hx('c0cbdc'))
    callout(img, '센서 36x24mm', 200, 400, *P2(cam, (0.4, -8, -0.3)), hx('d0c0ff'))
    callout(img, '렌즈', 120, 186, *P2(cam, (0.4, 22, 62)), hx('86c8f0'))
    cx.tag_xy = None
    return img

def draw_real(cx): return draw_cam_scene(cx, cx.u)
def draw_end(cx): return draw_cam_scene(cx, cx.u, calm=True)

# =====================================================================
# B. 셔터 정면(앞막 · 뒷막 날개 4장씩)
# =====================================================================
GX, GY = 19.0, 13.0       # 셔터 열림 반폭·반높이(38 x 26)
SX0, SY0 = 18.0, 12.0     # 센서 36 x 24
BH = 8.0                  # 날개 높이
_B = {}
def sensor_grid(Pw):
    gx = (np.abs(((Pw[:, 0] / 1.5) + 0.5) % 1 - 0.5) < 0.06) | (np.abs(((Pw[:, 1] / 1.5) + 0.5) % 1 - 0.5) < 0.06)
    return np.where(gx, -1, 0)
def shutter_static():
    if 'b' in _B: return _B['b']
    ms = []
    ms.append(bx(-26, 26, -27, 27, -6.0, -4.5, 'pcb', oid=50))
    ms.append(bx(-24, 24, -20, 20, -4.5, -2.6, 'ceram', oid=51))
    ms.append(bx(-SX0, SX0, -SY0, SY0, -2.6, -2.0, 'sensor', oid=52, pattern=sensor_grid))
    # 뒤판(열림 있음) z 0~1, 앞판 z 3.4~4.6
    for (z0, z1, oid) in ((0.0, 1.0, 53), (3.4, 4.6, 54)):
        ms += [bx(-26, 26, GY, 27, z0, z1, 'frame', oid=oid), bx(-26, 26, -27, -GY, z0, z1, 'frame', oid=oid),
               bx(-26, -GX, -GY, GY, z0, z1, 'frame', oid=oid), bx(GX, 26, -GY, GY, z0, z1, 'frame', oid=oid)]
    # 나사 4개, 전자석(코일) 2개
    for (x, y) in ((-23, 24), (23, 24), (-23, -24), (23, -24)):
        ms.append(cyl(1.3, 0.8, 10, 'steel', y0=0, oid=55).xf(chain(T(x, y, 4.6), Rx(math.pi / 2))))
    for y in (18.5, -18.5):
        ms.append(bx(20.5, 25.0, y - 3.5, y + 3.5, 4.6, 7.0, 'coil', oid=56))
        ms.append(bx(21.5, 24.0, y - 4.5, y + 4.5, 4.6, 7.4, 'steel', oid=57))
    _B['b'] = ms
    return ms

def blades(p1, p2, recock=False):
    """p1: 앞막 열림 0~1(아래로 접힘), p2: 뒷막 닫힘 0~1(위에서 내려옴). 화면 위 = +y."""
    ms = []
    e1 = GY - 2 * GY * p1; g1 = 6.0 - 4.8 * p1          # 앞막 윗변, 날개 간격
    for j in range(4):
        top = e1 - j * g1
        ms.append(bx(-20, 20, top - BH, top, 1.3 + 0.35 * j, 1.6 + 0.35 * j, 'blade', oid=60 + j))
    e2 = GY - 2 * GY * p2; g2 = 1.2 + 4.8 * p2          # 뒷막 아랫변
    for j in range(4):
        bot = e2 + j * g2
        ms.append(bx(-20, 20, bot, bot + BH, 2.9 - 0.35 * j, 3.2 - 0.35 * j, 'blade2', oid=70 + j))
    return ms, e1, e2

def expose_img(fr, E, lit_band):
    """센서 칸에 노출된 만큼 사진(사과) 그리기 + 지금 빛이 닿는 띠는 밝게."""
    sel = fr.oid == 52
    if not sel.any(): return
    Pw = fr.P[sel]
    uu = (Pw[:, 0] + SX0) / (2 * SX0); vv = (SY0 - Pw[:, 1]) / (2 * SY0)
    e = E(Pw[:, 1])
    col = scene_rgb(uu, vv)
    base = fr.col[sel]
    out = base * (1 - e[:, None]) + col * e[:, None]
    lb = lit_band(Pw[:, 1])
    out = np.where(lb[:, None], np.minimum(255, out * 0.45 + np.array([255, 244, 200.0]) * 0.6), out)
    fr.col[sel] = out

SHB1 = oshot((0.0, 9.5, 2.0), 0, 14.4775, 60.0)
SHB2 = oshot((0.0, 7.6, 2.0), 0, 0, 48.0)
def draw_shutter1(cx):
    """1/125초: 1박 = 4ms. 0~1박 앞막 내려감, 1~2박 활짝, 2~3박 뒷막 내려옴, 3~4박 둘 다 올라가 장전."""
    db, bi = seg_beat(cx); a = accent(cx); t = cx.t
    if db < 3:
        p1 = clamp01(db); p2 = clamp01(db - 2)
    else:
        f = db - 3; p1 = 1 - eo(f / 0.85, 2.0); p2 = 1 - eo((f - 0.1) / 0.85, 2.0)
    cam = camof(drift(SHB1, t, 0.6, 0.4))
    bl, e1, e2 = blades(p1, p2)
    fr = rend(list(shutter_static()) + bl, cam)
    def E(y):
        t1 = (GY - y) / (2 * GY); t2 = 2 + t1
        if db < 3: return np.clip((np.minimum(db, t2) - t1) / (t2 - t1), 0, 1)
        return np.ones_like(y) * (1 - eo((db - 3) / 0.3, 2.0))    # 장전하면 다음 사진을 위해 지움(단순화)
    def lit(y): return (y < e2) & (y > e1) & (db < 3)
    expose_img(fr, E, lit)
    img = fr.col; bg_dots(img, fr.oid, t)
    # 박 강세
    if bi == 0:
        x, y = P2(cam, (0, e1, 3.0)); star(img, x, y, 3 + 7 * a)
    elif bi == 1:
        x, y = P2(cam, (0, 0, -2)); burst(img, x, y, 1 - a, n=12, r0=20, r1=60); star(img, x, y, 3 + 6 * a)
    elif bi == 2:
        x, y = P2(cam, (0, e2, 3.0)); star(img, x, y, 3 + 7 * a, hx('86c8f0'))
    elif bi == 3:
        x, y = P2(cam, (22, 18.5, 7)); star(img, x, y, 2 + 6 * a)
    # 시계(ms)
    ms_ = min(16.0, db * 4.0)
    ptext(img, f'{ms_:4.1f} ms', 44, 166, hx('fee761'), 13, box=True, center=True)
    # 이름표
    tgt = None
    if bi == 0: tgt = P2(cam, (-12, e1 - 2, 3))
    elif bi == 2: tgt = P2(cam, (-12, e2 + 2, 3))
    elif bi == 1: tgt = P2(cam, (-12, 0, -2))
    if tgt is not None:
        line2(img, 70, 386, tgt[0], tgt[1], INK); line2(img, 69, 385, tgt[0] - 1, tgt[1] - 1, WHT, dash=2)
        star(img, tgt[0], tgt[1], 2)
    if 1 <= db < 2.2:
        ptext(img, '센서 전체가 빛을 받음', 186, 392, hx('fee761'), 11, box=True, center=True)
    cx.tag_xy = (8, 372)
    return img

def draw_shutter2(cx):
    """1/1000초: 1박 = 1.25ms. 앞막 0~3.2박에 이동(4ms), 뒷막은 0.8박(1ms) 뒤 출발 → 틈 6mm."""
    db, bi = seg_beat(cx); a = accent(cx); t = cx.t
    p1 = clamp01(db / 3.2); p2 = clamp01((db - 0.8) / 3.2)
    bl, e1, e2 = blades(p1, p2)
    def E(y):
        t1 = 3.2 * (GY - y) / (2 * GY); t2 = t1 + 0.8
        return np.clip((np.minimum(db, t2) - t1) / 0.8, 0, 1)
    def lit(y): return (y < e2) & (y > e1)
    def paint(cm):
        fr = rend(list(shutter_static()) + bl, cm)
        expose_img(fr, E, lit); bg_dots(fr.col, fr.oid, t); return fr.col
    # slow1(위에서 비스듬히)과 한 장면으로 이어짐: 2박 동안 정면 눈높이로 천천히 내려옴(예전엔 경계에서 휙 바뀜)
    k = clamp01(cx.u / (MOVE_B * cx.beat)); e = ease(k)
    img, cam = two_view(drift(SHB1, t, 0.6 + (0.4 - 0.6) * e, 0.4 + (0.3 - 0.4) * e),
                        drift(SHB2, t, 0.6 + (0.4 - 0.6) * e, 0.4 + (0.3 - 0.4) * e), k, paint)
    # 틈 치수(오른쪽)
    xg = P2(cam, (GX + 0.5, 0, 4.6))[0] + 4
    y1 = P2(cam, (GX, min(e2, GY), 4.6))[1]; y2 = P2(cam, (GX, max(e1, -GY), 4.6))[1]
    if e2 - e1 > 0.5:
        col = hx('f77622')
        line2(img, xg + 1, y1, xg + 1, y2, INK); line2(img, xg, y1, xg, y2, col)
        for yy in (y1, y2): line2(img, xg - 3, yy, xg + 3, yy, col)
        w_mm = min(e2, GY) - max(e1, -GY)
        ptext(img, f'{w_mm:.0f}mm', xg + 4, (y1 + y2) / 2 - 6, col, 12, box=True, center=True)
    # 박 강세: 틈 가운데 별 + 빛 띠 번쩍
    ym = P2(cam, (0, (min(e2, GY) + max(e1, -GY)) / 2, -2))[1]
    if a > 0.08 and e2 - e1 > 0.5:
        star(img, 135, ym, 3 + 7 * a); burst(img, 135, ym, 1 - a, n=10, r0=8, r1=26)
    ms_ = min(5.0, db * 1.25)
    ptext(img, f'{ms_:4.2f} ms', 44, 166, hx('fee761'), 13, box=True, center=True)
    ptext(img, '줄마다 1ms씩', 222, 166, hx('ffffff'), 11, box=True, center=True)
    cx.tag_xy = (8, 372)
    return img

# =====================================================================
# C. 픽셀 확대(단위 µm): 4 x 4 픽셀, 간격 6µm, 앞줄을 잘라 단면
# =====================================================================
PIT = 6.0
CLC = ((0.0, 0.0, 1.0), 9.0)
def pcol(i, j):
    r = 3 - j
    if r % 2 == 0: return 'R' if i % 2 == 0 else 'G'
    return 'G' if i % 2 == 0 else 'B'
FMAT = {'R': 'fr', 'G': 'fg', 'B': 'fb'}
FCOL = {'R': hx('ff4050'), 'G': hx('63ff6a'), 'B': hx('3aa0ff')}
def pc(i, j): return (-9 + PIT * i, -9 + PIT * j)
_C = {}
def pixel_static():
    if 'c' in _C: return _C['c']
    k = dict(clip=CLC, cap='sicap')
    ms = [bx(-12, 12, -9, 0, -12, 12, 'si', oid=100, **k)]
    for i in range(4):
        for j in range(4):
            x, z = pc(i, j)
            ms.append(bx(x - 2.3, x + 2.3, -6.5, -0.7, z - 2.3, z + 2.3, 'well', oid=110, clip=CLC, cap='well'))
            ms.append(bx(x - 2.95, x + 2.95, 0.45, 1.25, z - 2.95, z + 2.95, FMAT[pcol(i, j)], oid=120 + 4 * j + i, clip=CLC, cap=FMAT[pcol(i, j)]))
            prof = [(2.95 * math.sin(q), 1.25 + 1.7 * math.cos(q)) for q in np.linspace(math.pi / 2, 0, 7)]
            ms.append(lathe(prof, 16, 'mlens', clip=CLC, cap='mlens', oid=140 + 4 * j + i).xf(T(x, 0, z)))
    # 픽셀 사이 금속 격자(빛 새는 것 막음)
    for v in (-6.0, 0.0, 6.0):
        ms.append(bx(v - 0.25, v + 0.25, 0.0, 0.45, -12, 12, 'alu', oid=160, **k))
        ms.append(bx(-12, 12, 0.0, 0.45, v - 0.25, v + 0.25, 'alu', oid=160, **k))
    _C['c'] = ms
    return ms

def photon_color(i, j, b):
    h = hash01(i * 7 + j * 13 + b * 31, 3)
    # 사과(빨강) 빛이 조금 더 많게
    return 'R' if h < 0.42 else ('G' if h < 0.78 else 'B')
def e_count(i, j, b):
    """b박까지(포함 안 함) 이 픽셀에 쌓인 전자 수."""
    return sum(1 for bb in range(b) if photon_color(i, j, bb) == pcol(i, j))

SHC = oshot((0.0, -1.0, 0.0), -45, 30, 33.0)
def draw_sensor(cx):
    db, bi = seg_beat(cx); a = accent(cx); t = cx.t
    b = int(math.floor(db + 1e-6)); f = db - b
    cam = camof(drift(SHC, t, 0.25, 0.18))
    ms = list(pixel_static())
    for i in range(4):
        x, z = pc(i, 3)
        n = e_count(i, 3, b) + (1 if (f > 0.85 and photon_color(i, 3, b) == pcol(i, 3)) else 0)
        h = min(5.6, 0.35 + 0.7 * n)
        ms.append(bx(x - 2.1, x + 2.1, -6.4, -6.4 + h, z - 2.1, z + 2.1, 'elec', oid=170 + i, emit=True, clip=CLC, cap='elec'))
    fr = rend(ms, cam)
    img = fr.col; bg_dots(img, fr.oid, t)
    # 광자: 박마다 픽셀마다 하나씩 떨어짐 → 맞는 색 필터면 통과해 전자, 아니면 필터에서 막힘
    for i in range(4):
        for j in range(4):
            x, z = pc(i, j); pcl = photon_color(i, j, b); ok = pcl == pcol(i, j)
            c_ = FCOL[pcl]
            if f < 0.5:
                y = 17 - (17 - 3.0) * eo(f / 0.5, 1.4)
                for tr in range(1, 4):
                    yt = y + tr * 1.3
                    xs_, ys_ = P2(cam, (x, yt, z)); img[int(ys_), int(xs_)] = c_ * (0.8 - 0.2 * tr)
                xs_, ys_ = P2(cam, (x, y, z))
                img[int(ys_) - 2:int(ys_) + 2, int(xs_) - 2:int(xs_) + 2] = INK
                img[int(ys_) - 1:int(ys_) + 1, int(xs_) - 1:int(xs_) + 1] = c_
            elif f < 0.62:
                xs_, ys_ = P2(cam, (x, 1.3, z))
                if ok: star(img, xs_, ys_, 2, c_)
                else: redx(img, xs_, ys_, 2)
            elif ok and f < 0.9 and j == 3:
                y = 0.4 - 5.5 * eo((f - 0.62) / 0.28, 1.6)
                xs_, ys_ = P2(cam, (x, y, z + 2.9))
                img[int(ys_) - 2:int(ys_) + 2, int(xs_) - 2:int(xs_) + 2] = INK
                img[int(ys_) - 1:int(ys_) + 1, int(xs_) - 1:int(xs_) + 1] = hx('2ce8f5')
            if f >= 0.62:
                # 다음 박 광자가 미리 내려오는 중(빛은 끊기지 않고 계속 들어옴)
                y = 30.0 - 13.0 * ((f - 0.62) / 0.38)
                xs_, ys_ = P2(cam, (x, y, z))
                if 2 <= ys_ < img.shape[0] - 2 and 2 <= xs_ < img.shape[1] - 2:
                    c2 = FCOL[photon_color(i, j, b + 1)]
                    img[int(ys_) - 1:int(ys_) + 1, int(xs_) - 1:int(xs_) + 1] = c2
    if a > 0.1:
        x0, y0 = P2(cam, (0, 3.2, 0)); star(img, x0, y0 - 2, 2 + 5 * a)
    sid = cx.seg['id']
    if sid == 'sensor1':
        # 이름표에서 부품까지 선
        tgt = (-9, 2.6, 9) if db < 1 else ((-3, 0.9, 9) if db < 2 else (-3, -4, 9))
        px_, py_ = P2(cam, tgt)
        line2(img, 80, 386, px_, py_, INK); line2(img, 79, 385, px_ - 1, py_ - 1, WHT, dash=2)
        img[int(py_) - 2:int(py_) + 3, int(px_) - 2:int(px_) + 3] = INK; img[int(py_) - 1:int(py_) + 2, int(px_) - 1:int(px_) + 2] = YEL
        ptext(img, '6µm', 46, 300, hx('fee761'), 12, box=True, center=True)
    else:
        for i in range(4):
            x, z = pc(i, 3)
            n = e_count(i, 3, b) + (1 if (f > 0.85 and photon_color(i, 3, b) == pcol(i, 3)) else 0)
            xs_, ys_ = P2(cam, (x, -9.0, 9))
            ptext(img, f'{n}', xs_, ys_ + 6, FCOL[pcol(i, 3)], 11, box=True, center=True)
        ptext(img, '전자 수 = 밝기', 204, 392, hx('2ce8f5'), 11, box=True, center=True)
    cx.tag_xy = (8, 372)
    return img

# =====================================================================
# D. 베이어 필터(16 x 16칸)
# =====================================================================
NB = 24; CELL = 7; BX0, BY0 = 135 - NB * CELL // 2, 180
_IMG = scene_rgb(*np.meshgrid((np.arange(NB) + 0.5) / NB, (np.arange(NB) + 0.5) / NB))
def bayer_ch(r, c):   # 0 R, 1 G, 2 B (위 왼쪽이 R)
    if r % 2 == 0: return 0 if c % 2 == 0 else 1
    return 1 if c % 2 == 0 else 2
CH = np.array([[bayer_ch(r, c) for c in range(NB)] for r in range(NB)])
MOS = np.zeros((NB, NB));
for _r in range(NB):
    for _c in range(NB): MOS[_r, _c] = _IMG[_r, _c, CH[_r, _c]]
def demosaic():
    out = np.zeros((NB, NB, 3))
    pad = lambda a: np.pad(a, 1, mode='reflect')
    for ch in range(3):
        m = (CH == ch).astype(float); v = MOS * m
        if ch == 1: K = np.array([[0, 1, 0], [1, 4, 1], [0, 1, 0]], float) / 4
        else: K = np.array([[1, 2, 1], [2, 4, 2], [1, 2, 1]], float) / 4
        pv, pm = pad(v), pad(m)
        num = sum(K[dy, dx] * pv[dy:dy + NB, dx:dx + NB] for dy in range(3) for dx in range(3))
        den = sum(K[dy, dx] * pm[dy:dy + NB, dx:dx + NB] for dy in range(3) for dx in range(3))
        out[..., ch] = num / np.maximum(den, 1e-6) * 1.0
        out[..., ch] = np.where(m > 0, MOS, out[..., ch])
    return np.clip(out, 0, 255)
DEM = demosaic()
FILT = np.array([[255, 60, 70], [80, 220, 90], [60, 140, 255]], float)

def chip_frame(img, t, glow=0.0):
    x0, y0, x1, y1 = BX0 - 12, BY0 - 12, BX0 + NB * CELL + 12, BY0 + NB * CELL + 12
    img[y0 - 2:y1 + 2, x0 - 2:x1 + 2] = INK
    img[y0:y1, x0:x1] = hx('7a6248'); img[y0:y0 + 2, x0:x1] = hx('c8b496'); img[y1 - 2:y1, x0:x1] = hx('3a2c20')
    img[y0 + 6:y1 - 6, x0 + 6:x1 - 6] = hx('3a2c20')
    for k in range(9):   # 금색 핀
        yy = y0 + 14 + k * 20
        for xx in (x0 - 7, x1 + 1):
            img[yy:yy + 6, xx:xx + 6] = INK; img[yy + 1:yy + 5, xx + 1:xx + 5] = hx('feae34')
    # 천천히 지나가는 반사광(움직임)
    sx = x0 + int((t * 40) % (x1 - x0 + 60)) - 30
    for d in range(6):
        xx = sx + d
        if x0 + 6 <= xx < x1 - 6: img[y0 + 6:y0 + 9, xx] = hx('eee0c4')

def cells(img, colors, mask=None):
    for r in range(NB):
        for c in range(NB):
            if mask is not None and not mask[r, c]: continue
            x = BX0 + c * CELL; y = BY0 + r * CELL
            img[y:y + CELL - 1, x:x + CELL - 1] = colors[r, c]

def draw_bayer(cx):
    db, bi = seg_beat(cx); a = accent(cx); t = cx.t
    img = bg_plain(t)
    chip_frame(img, t)
    img[BY0 - 1:BY0 + NB * CELL, BX0 - 1:BX0 + NB * CELL] = hx('181425')
    filt = FILT[CH]
    mos = np.zeros((NB, NB, 3))
    for ch in range(3): mos[..., ch] = np.where(CH == ch, MOS, 0) * 0.9 + np.where(CH == ch, 0, 18)
    gray = np.repeat(MOS[..., None], 3, -1)
    if db < 1:
        cells(img, _IMG)
        rows = int(NB * eo(db, 1.5))
        m = np.zeros((NB, NB), bool); m[:rows] = True
        cells(img, filt * 0.55 + _IMG * 0.45, m)
    elif db < 2:
        cells(img, filt * 0.7 + _IMG * 0.3)
    elif db < 3:
        cells(img, mos)
    elif db < 4:
        k = clamp01((db - 3) / 0.4)
        cells(img, mos * (1 - k) + gray * k)
    else:
        k = clamp01((db - 4) / 4 * 1.0)
        rows = NB * eo(k * 1.04, 1.0)
        cells(img, gray)
        m = np.zeros((NB, NB), bool); m[:int(rows)] = True
        cells(img, DEM, m)
        # 3x3 계산 창(지금 줄)
        r = min(NB - 1, int(rows)); c = int((t * 30) % NB)
        x = BX0 + (c - 1) * CELL; y = BY0 + (r - 1) * CELL
        for (xx0, yy0, xx1, yy1) in ((x - 1, y - 1, x + 3 * CELL, y), (x - 1, y + 3 * CELL - 1, x + 3 * CELL, y + 3 * CELL),
                                     (x - 1, y - 1, x, y + 3 * CELL), (x + 3 * CELL - 1, y - 1, x + 3 * CELL, y + 3 * CELL)):
            img[max(BY0 - 6, yy0):max(BY0 - 6, yy1), max(0, xx0):min(270, xx1)] = hx('fee761')
        if a > 0.08: star(img, x + 1.5 * CELL, y + 1.5 * CELL, 3 + 6 * a)
    # RGGB 2x2 확대 표시(1~3박)
    if 1 <= db < 3:
        x = BX0 + 10 * CELL; y = BY0 + 2 * CELL
        for (xx0, yy0, xx1, yy1) in ((x - 2, y - 2, x + 2 * CELL + 1, y), (x - 2, y + 2 * CELL - 1, x + 2 * CELL + 1, y + 2 * CELL + 1),
                                     (x - 2, y - 2, x, y + 2 * CELL + 1), (x + 2 * CELL - 1, y - 2, x + 2 * CELL + 1, y + 2 * CELL + 1)):
            img[yy0:yy1, xx0:xx1] = WHT
        lab = [('R', 0, 0), ('G', 1, 0), ('G', 0, 1), ('B', 1, 1)]
        bx0, by0, CZ = 238, 196, 14
        img[by0 - 3:by0 + 2 * CZ + 3, bx0 - 3:bx0 + 2 * CZ + 3] = INK
        for (s, ci, ri) in lab:
            xx = bx0 + ci * CZ; yy = by0 + ri * CZ
            img[yy:yy + CZ - 1, xx:xx + CZ - 1] = FILT[{'R': 0, 'G': 1, 'B': 2}[s]]
            ptext(img, s, xx + CZ / 2 - 1, yy + 2, WHT, 10, box=False, center=True)
        line2(img, x + 2 * CZ, y, bx0 - 3, by0 + CZ, WHT, dash=2)
    if 3 <= db < 4:
        ptext(img, '흑백 밝기만!', 135, BY0 + NB * CELL // 2 - 6, hx('ffffff'), 15, box=True, center=True)
    # 박 강세
    if db < 4 and a > 0.08:
        corners = [(BX0, BY0), (BX0 + NB * CELL, BY0), (BX0 + NB * CELL, BY0 + NB * CELL), (BX0, BY0 + NB * CELL)]
        x, y = corners[bi % 4]; star(img, x, y, 3 + 6 * a)
    # 픽셀 비율 막대(아래): 빨 25 · 초 50 · 파 25
    if db < 4:
        y = BY0 + NB * CELL + 20; x0 = BX0
        w = NB * CELL; parts = [(0.25, FILT[0]), (0.5, FILT[1]), (0.25, FILT[2])]
        img[y - 1:y + 7, x0 - 1:x0 + w + 1] = INK
        xx = x0
        for (fr_, col) in parts:
            ww = int(round(w * fr_)); img[y:y + 6, xx:xx + ww] = col; xx += ww
    cx.tag_xy = (8, 378)
    return img

# =====================================================================
# E. 롤링 셔터 vs 글로벌 셔터(빨리 도는 날개)
# =====================================================================
PX, PY, PR = 72, 254, 46            # 날개(피사체) 가운데, 반지름
GX0, GY0, GN, GS = 150, 206, 96, 1  # 찍힌 그림 왼쪽 위, 칸 수
def prop_mask(xx, yy, th, r=PR):
    """3날 프로펠러 모양: 각도 th. xx, yy는 가운데 기준 좌표."""
    rr = np.hypot(xx, yy); ang = np.arctan2(yy, xx)
    m = rr < 6
    for k in range(3):
        d = (ang - th - k * 2 * math.pi / 3 + math.pi) % (2 * math.pi) - math.pi
        wdt = 0.16 + 0.22 * np.clip(1 - rr / r, 0, 1)
        m |= (np.abs(d) < wdt) & (rr < r) & (rr > 3)
    return m
W_PROP = 2 * math.pi * 0.13      # 1박에 0.13바퀴
def theta(db): return 0.4 + W_PROP * db

def draw_prop(img, cx0, cy0, th, r=PR, col=None):
    yy, xx = np.mgrid[-r - 2:r + 3, -r - 2:r + 3]
    m = prop_mask(xx.astype(float), yy.astype(float), th, r)
    e = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
    sub = img[cy0 - r - 2:cy0 + r + 3, cx0 - r - 2:cx0 + r + 3]
    c_ = hx('e43b44') if col is None else col
    shade = np.where(yy + xx < 0, 1.0, 0.75)[..., None]
    sub[m] = (c_ * shade)[m]
    sub[e] = INK
    sub[(xx ** 2 + yy ** 2) < 16] = hx('c0cbdc')

def capture(th_of_row):
    yy, xx = np.mgrid[0:GN, 0:GN].astype(float)
    sc = (2 * PR + 4) / GN
    X = (xx - GN / 2) * sc; Y = (yy - GN / 2) * sc
    out = np.zeros((GN, GN), bool)
    for r in range(GN):
        out[r] = prop_mask(X[r], Y[r], th_of_row(r))
    return out

def draw_capture(img, m, rows_done, x0=GX0, y0=GY0, label=None):
    img[y0 - 4:y0 + GN + 4, x0 - 4:x0 + GN + 4] = INK
    img[y0 - 3:y0 + GN + 3, x0 - 3:x0 + GN + 3] = hx('5a6988')
    sub = img[y0:y0 + GN, x0:x0 + GN]
    sub[:] = hx('101016')
    done = np.zeros((GN, GN), bool); done[:rows_done] = True
    sub[done] = hx('86c8f0') * 0.55
    sub[done & m] = hx('e43b44')
    # 줄 무늬(센서 행)
    sub[::6][~done[::6]] = hx('181425')

def draw_read(cx):
    db, bi = seg_beat(cx); a = accent(cx); t = cx.t
    sid = cx.seg['id']
    img = bg_plain(t)
    th = theta(db)
    # 피사체 칸
    img[PY - PR - 8:PY + PR + 9, PX - PR - 8:PX + PR + 9] = hx('0e1326')
    draw_prop(img, PX, PY, th)
    # 날개 끝 궤적 점선
    for q in np.linspace(0, 2 * math.pi, 40, endpoint=False):
        x = int(PX + (PR + 4) * math.cos(q)); y = int(PY + (PR + 4) * math.sin(q))
        if int(q * 6 + t * 8) % 2 == 0: img[y, x] = hx('3a4466')
    ptext(img, '빨리 도는 날개', PX, PY - PR - 30, hx('ffffff'), 11, box=True, center=True)
    if sid == 'read1':
        T_READ = 3.0
        rows = int(GN * clamp01(db / T_READ))
        m = capture(lambda r: theta(T_READ * r / GN))
        draw_capture(img, m, rows)
        if rows < GN:
            y = GY0 + rows
            img[y:y + 2, GX0 - 8:GX0 + GN + 8] = hx('2ce8f5')
            ptext(img, '>', GX0 - 12, y - 6, hx('2ce8f5'), 11, box=False)
            n = int(4000 * rows / GN)
            ptext(img, f'{n:,} / 4,000줄', GX0 + GN / 2, GY0 + GN + 14, hx('2ce8f5'), 11, box=True, center=True)
            if a > 0.08: star(img, GX0 + GN + 6, y, 2 + 5 * a, hx('2ce8f5'))
        else:
            ptext(img, '휘었다!', GX0 + GN / 2, GY0 + GN + 14, hx('ff5a5a'), 14, box=True, center=True)
            if a > 0.05: star(img, GX0 + GN - 8, GY0 + 10, 3 + 7 * a, hx('ff5a5a'))
        ptext(img, '센서', GX0 + GN / 2, GY0 - 26, hx('c0cbdc'), 11, box=True, center=True)
        # 읽은 줄 막대: 줄마다 데이터가 오른쪽으로 흘러감
        bx0_, bx1_, by_ = 24, 246, 346
        img[by_ - 2:by_ + 9, bx0_ - 2:bx1_ + 2] = INK
        img[by_:by_ + 7, bx0_:bx1_] = hx('181425')
        fill = int((bx1_ - bx0_) * rows / GN)
        img[by_:by_ + 7, bx0_:bx0_ + fill] = hx('0099db')
        for q in range(bx0_ + int(t * 40) % 8, bx0_ + fill, 8): img[by_ + 2:by_ + 5, q:q + 3] = hx('2ce8f5')
        ptext(img, '읽은 줄', bx0_ + 20, by_ - 16, hx('2ce8f5'), 11, box=False, center=True)
    else:
        th0 = theta(4.0)                  # 0박에 한 번에 찍음
        m = capture(lambda r: th0)
        draw_capture(img, m, GN)
        if db < 0.5:
            k = 1 - db / 0.5
            sub = img[GY0:GY0 + GN, GX0:GX0 + GN]; sub[:] = np.minimum(255, sub + 160 * k)
        if bi == 0: star(img, GX0 + GN / 2, GY0 + GN / 2, 4 + 8 * a); burst(img, GX0 + GN / 2, GY0 + GN / 2, 1 - a, n=12, r0=20, r1=60)
        ptext(img, '똑바로!', GX0 + GN / 2, GY0 + GN + 14, hx('63c74d'), 14, box=True, center=True)
        ptext(img, '센서', GX0 + GN / 2, GY0 - 26, hx('c0cbdc'), 11, box=True, center=True)
        # 2박부터: 롤링 결과를 작게 옆에 비교
        if db >= 2:
            mr = capture(lambda r: theta(3.0 * r / GN))
            small = np.zeros((GN // 2, GN // 2), bool); small[:] = mr[::2, ::2]
            x0, y0 = 20, 330
            img[y0 - 3:y0 + GN // 2 + 3, x0 - 3:x0 + GN // 2 + 3] = INK
            sub = img[y0:y0 + GN // 2, x0:x0 + GN // 2]; sub[:] = hx('86c8f0') * 0.55; sub[small] = hx('e43b44')
            redx(img, x0 + GN // 2 + 10, y0 + 12, 4)
            ptext(img, '롤링', x0 + GN // 2 + 30, y0 + 26, hx('ff5a5a'), 11, box=True, center=True)
            if bi >= 2 and a > 0.08: star(img, GX0 + GN / 2, GY0 + GN + 20, 2 + 5 * a, hx('63c74d'))
        elif a > 0.08:
            star(img, PX, PY, 2 + 5 * a)
    # 화살표(피사체 → 센서)
    arrow2(img, PX + PR + 10, PY, GX0 - 10, PY, WHT, 4, 1)
    cx.tag_xy = (8, 386) if sid == 'read1' else (150, 386)
    return img

# =====================================================================
def draw3(cx):
    sid = cx.seg['id']
    if sid == 'real': return draw_real(cx)
    if sid == 'slow1': return draw_shutter1(cx)
    if sid == 'slow2': return draw_shutter2(cx)
    if sid.startswith('sensor'): return draw_sensor(cx)
    if sid.startswith('bayer'): return draw_bayer(cx)
    if sid.startswith('read'): return draw_read(cx)
    return draw_end(cx)
