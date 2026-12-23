"""터치스크린 편(2세대, 3D 도트). '장갑 끼면 폰이 왜 안 될까?' 단위 1 = 1mm.
정전식(투영 정전용량, 상호 정전용량 방식): 커버 유리(Gorilla Glass 7i 0.50~0.70mm → 0.55mm로 그림) 밑에 투명 전극(ITO)
가로줄(TX, 보내는 줄) × 세로줄(RX, 받는 줄) 격자, 전극 간격 약 5mm(Microchip 설계 지침).
칩이 가로줄에 차례로 펄스 → 교차점마다 세로줄이 받는 양(상호 정전용량)을 잼. 손가락(도체, 몸과 이어짐)이
전기장 일부를 가져가 그 교차점의 값이 줄어듦 → 위치 계산. 장갑(부도체, 두께만큼 손가락이 멀어짐)·플라스틱 펜은 거의 안 바뀜.
비교: 감압식(저항막) = 두 막을 눌러 붙임 → 장갑도 됨.
터치 검사 횟수: 갤럭시 S20 240Hz, 아이폰 X 120Hz.
노래: beats/s-touch 92bpm 13마디. CYCLE_BEATS=6 → slow=1이면 6줄 한 번 훑기 = 6박(1/939 속도, 240Hz 기준)."""
import numpy as np, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import *
from PIL import Image, ImageDraw, ImageFont

ENGINE3 = True
SCENE_Y = 120
LOOP_MODE = 'cycle'          # 첫 구간(맨손 탭 + 장갑 탭)이 2박 주기로 반복 → 끝 1박이 같은 위상으로 이어짐
NEXT_TEXT = '다음 원리: 자전거 기어는 왜 가볍게 해 줄까?'
REAL_PERIOD = 1 / 240        # 터치 화면 한 번 전체 검사(갤럭시 S20 240Hz)
CYCLE_BEATS = 6              # slow=1: 한 번 훑기(그림은 6줄) = 6박
BPM = 92                     # 노래 beats/s-touch
BEAT = 60 / BPM
SCAN_SLOW = f'1/{CYCLE_BEATS * BEAT / REAL_PERIOD:.0f} 속도'

TC = {'glass': (40, 120, 190), 'ito': (200, 120, 30), 'oled': (110, 80, 190), 'grid': (40, 140, 90),
      'tx': (220, 110, 30), 'rx': (40, 110, 200), 'finger': (200, 70, 60), 'glove': (150, 40, 60), 'pen': (90, 90, 120),
      'res': (60, 130, 140)}
SEGMENTS = [
    dict(id='real', bars=1, slow=1 / 3, label='실제 속도', sub='맨손 탭 vs 장갑 탭',
         caps=[(0, '장갑 끼면', '왜 안 될까?', 'Why do gloves fail on phones?'),
               (2, '1초에 240번', '손끝을 찾는다', 'It checks 240x a second (Galaxy S20)')]),
    dict(id='layers', bars=2, slow=1 / 6, label='화면 분해도', sub='유리 0.55mm · 전극 간격 약 5mm',
         caps=[(0, '화면 유리 바로 밑에', '투명 전선 격자', 'A clear wire grid under the glass'),
               (4, '가로줄·세로줄이', '약 5mm마다 교차', 'Rows x columns, about 5 mm apart')],
         tags=[(0, 2, '커버 유리 0.55mm|COVER GLASS', TC['glass']), (2, 4, '터치 센서 (ITO)|TOUCH SENSOR', TC['ito']),
               (4, 8, '가로줄 TX · 세로줄 RX|ROWS x COLUMNS', TC['grid'])]),
    dict(id='field', bars=2, slow=1 / 6, label='교차점 단면 확대', sub='유리 0.55mm · 전극 실제 폭 비율',
         caps=[(0, '칩이 가로줄에', '전기를 툭 보내면', 'A pulse goes into a row (TX)'),
               (2, '전기장이 건너가', '세로줄이 받는다', 'The column (RX) receives it'),
               (4, '손가락이 닿으면', '전기장을 뺏어 간다', 'A finger steals part of the field'),
               (6, '받는 양 줄어듦', '= 터치!', 'Less signal = touch!')],
         tags=[(0, 4, '전기장|ELECTRIC FIELD', TC['tx']), (4, 8, '손가락 = 도체|FINGER = CONDUCTOR', TC['finger'])]),
    dict(id='scan', bars=3, slow=1, label=SCAN_SLOW, sub='센서 격자 6×6칸 · 유리는 뺌',
         caps=[(0, '칩이 가로줄마다', '차례로 재 본다', 'Row by row, every crossing'),
               (4, '값이 줄어든 칸이', '손가락 자리!', 'The dip is your finger'),
               (8, '갤럭시 S20은', '1초에 240번!', '240 scans a second (S20)')],
         tags=[(0, 4, '가로줄 스캔|ROW SCAN', TC['tx']), (4, 8, '값 줄어든 칸|DIP = TOUCH', TC['finger']),
               (8, 12, '1초 240번|240 Hz', TC['grid'])]),
    dict(id='glove', bars=2, slow=1 / 6, label='교차점 단면 확대', sub='장갑 두께 1.5mm(예시)',
         caps=[(0, '반전! 장갑은', '전기가 안 통한다', 'Twist: a glove is an insulator'),
               (4, '손가락이 멀어져', '값이 거의 그대로', 'The signal barely changes'),
               (6, '플라스틱 펜도', '반응 없음', 'A plastic pen: no change')],
         tags=[(0, 4, '장갑 = 부도체|GLOVE = INSULATOR', TC['glove']), (4, 6, '무시됨|IGNORED', TC['glove']),
               (6, 8, '플라스틱 펜|PLASTIC PEN', TC['pen'])]),
    dict(id='resist', bars=1, slow=1 / 6, label='감압식 단면', sub='옛날 내비·ATM 화면 · 단순화',
         caps=[(0, '옛날 감압식은', '두 막을 꾹 붙인다', 'Resistive: press two films together'),
               (2, '그래서 장갑도 OK', '대신 꾹 눌러야', 'Gloves work, but press hard')],
         tags=[(0, 4, '감압식(저항막)|RESISTIVE', TC['res'])]),
    dict(id='end', bars=2, slow=1 / 3, label='실제 속도', sub='맨손 탭 vs 장갑 탭',
         caps=[(0, '폰은 힘이 아니라', '몸의 전기를 본다', 'It senses your body, not pressure')]),
]
SFX = {
    'real': [(0.0, 'click', 1.0), (0.5, 'clunk', 0.55)],
    'layers': [(0.0, 'whoosh', 0.7), (0.0, 'tick', 0.8)],
    'field': [(0.0, 'buzz', 0.9), (0.5, 'tick', 0.3)],
    'scan': [(k / 6, 'tick', 1.0) for k in range(6)] + [(k / 6 + 1 / 12, 'hiss', 0.22) for k in range(6)],
    'glove': [(0.0, 'clunk', 0.85), (0.5, 'tick', 0.25)],
    'resist': [(0.0, 'clunk', 1.0), (0.0, 'click', 0.55)],
    'end': [(0.0, 'click', 1.0), (0.5, 'clunk', 0.55)],
}

# =====================================================================
# 재료
# =====================================================================
M = dict(MATS)
M.update({
    'case':  ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),
    'scr':   ramp('0c0f22', '101a3a', '15244e', '1c3264', '24447e', '3a5e9a'),
    'bezel': ramp('08080c', '0e0e14', '16161e', '1e1f28', '2a2c38', '4a4e60'),
    'ic1':   ramp('3a0a10', '981c28', 'cc3030', 'e43b44', 'f77622', 'ffb49a'),
    'ic2':   ramp('0a2010', '1c5a28', '2a823a', '3e8948', '63c74d', 'a8f0a0'),
    'ic3':   ramp('0a1636', '124e89', '2f6db8', '0099db', '2ce8f5', 'b4dcff'),
    'ic4':   ramp('3a2804', 'a8780e', 'e0aa1c', 'feae34', 'fee761', 'fff4b0'),
    'ic5':   ramp('2a0a2a', '68386c', 'b55088', 'f6757a', 'e8b796', 'ffffff'),
    'ichot': ramp('ffffff', 'ffffff', 'fee761', 'fffbe0', 'ffffff', 'ffffff'),
    'skin':  ramp('3e2731', '733e39', 'b86f50', 'c28569', 'e4a672', 'ead4aa'),
    'nail':  ramp('733e39', 'b86f50', 'e4a672', 'e8b796', 'ead4aa', 'ffffff'),
    'glove': ramp('1a0812', '5e1a2a', '7a2232', 'a22633', 'be4a2f', 'e43b44'),
    'glass': ramp('1a3a4a', '2a5a6e', '3e7e94', '6aa8c0', '9cd4e6', 'e0f6ff'),
    'ito':   ramp('121a34', '1e2a4c', '2f6db8', '86c8f0', 'feae34', 'ffffff'),   # 바닥 필름 / RX 파랑 / TX 하늘 / 켜진 TX 주황
    'oled':  ramp('0c0a18', '181425', '262044', '3a2c66', '68386c', 'b55088'),
    'frame': ramp('262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff'),
    'batt':  ramp('0a1a14', '12302a', '1e4a3e', '2a6656', '3e8a74', '7cc8b0'),
    'backg': ramp('101018', '181425', '262b44', '3a4466', '5a6988', '8b9bb4'),
    'wood':  ramp('1c0f08', '2e1a0e', '462814', '603820', '7e4c2c', 'a8704a'),
    'pet':   ramp('2a3448', '4e5e78', '7a8ca8', 'a8bcd6', 'd4e4f6', 'ffffff'),
    'dot':   ramp('3a2804', '6e4c08', 'a8780e', 'e0aa1c', 'ffd23c', 'fff4b0'),
    'pen':   ramp('3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'dfe6f0', 'ffffff'),
    'barok': ramp('06201e', '0c3a36', '146056', '1e8a78', '34b49a', '9cf0d8'),
    'bardip': ramp('3a0808', '7a1408', 'c03010', 'e43b44', 'ff6a50', 'ffc0a8'),
    'paper': ramp('101428', '161c36', '1e2644', '3a4466', '5a6988', '8b9bb4'),
    'wall2': ramp('070912', '0b0e1c', '101428', '161c36', '1e2644', '2a3458'),
})
M['_shiny'] = set(MATS['_shiny']) | {'glass', 'frame', 'pet'}
CYAN = hx('2ce8f5'); ORG = hx('feae34'); RED = hx('e43b44'); GRN = hx('63c74d'); BLU = hx('2f6db8'); SKY = hx('86c8f0')

# =====================================================================
# 공통 도우미
# =====================================================================
_cache = {}
def cached(key, fn):
    if key not in _cache: _cache[key] = fn()
    return _cache[key]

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

def blend(a, b, k):
    k = ease(min(1, max(0, k)))
    return (tuple(lerp(a[0], b[0], k)), tuple(lerp(a[1], b[1], k)), float(lerp(a[2], b[2], k)))

def mkcam(sh): return Cam(sh[0], sh[1], fov=sh[2])

PPU_T = 12.0
def _wrap(pat, k): return (lambda Pw: pat(Pw / k))
def rend(ms, cam):
    ppu = (cam.H / 2) / cam.ortho; k = ppu / PPU_T
    out = []
    for m in ms:
        if m is None: continue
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

def snapk(f, p=3.5): return 1 - (1 - min(1.0, max(0.0, f))) ** p
def bk(cx):
    """구간 안 박 번호, 박 안 위치(0~1)."""
    b = cx.u / cx.beat; k = int(math.floor(b + 1e-6)); return k, b - k

def align_y(d):
    """로컬 y축을 방향 d로 돌리는 행렬."""
    d = np.asarray(d, float); d = d / np.linalg.norm(d)
    a = np.array([0, 0, 1.0]) if abs(d[2]) < 0.9 else np.array([1.0, 0, 0])
    x = np.cross(d, a); x /= np.linalg.norm(x); z = np.cross(x, d)
    Mx = np.eye(4); Mx[:3, 0] = x; Mx[:3, 1] = d; Mx[:3, 2] = z
    return Mx

def finger(tip, d, r, mat, oid, length=70, pattern=None, nail=True):
    """손가락(캡슐): tip = 손끝 표면 점(아래), d = 손끝에서 손 쪽 방향."""
    d = np.asarray(d, float); d = d / np.linalg.norm(d)
    c0 = np.asarray(tip, float) + np.array([0, r, 0])            # 손끝 구 가운데(바닥이 tip에 닿게)
    A = chain(T(*c0), align_y(d))
    ms = [sphere(r, 16, mat, oid=oid, pattern=pattern).xf(T(*c0)),
          cyl(r, length, 16, mat, y0=0.0, oid=oid, pattern=pattern).xf(A)]
    if nail:
        ms.append(box(r * 1.1, r * 0.25, r * 1.3, 'nail', oid=oid + 1).xf(chain(A, T(0, r * 0.9, r * 0.78))))
    return ms

# ---------- 2D ----------
FONTDIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts')
_PF = {}
def _pf(sz, bold):
    k = (sz, bold)
    if k not in _PF:
        fn = ('Galmuri11-Bold.ttf' if bold else 'Galmuri11.ttf') if sz % 11 == 0 else 'Galmuri9.ttf'
        _PF[k] = ImageFont.truetype(os.path.join(FONTDIR, fn), sz)
    return _PF[k]
_GM = {}
def _glyphs(s, sz, bold):
    key = (s, sz, bold)
    if key not in _GM:
        f = _pf(sz, bold)
        im = Image.new('L', (len(s) * sz + 8, sz + 8), 0); d = ImageDraw.Draw(im); d.fontmode = '1'
        d.text((2, 1), s, font=f, fill=255)
        a = np.asarray(im) > 127; ys, xs = np.nonzero(a)
        if len(xs): ys = ys - ys.min(); xs = xs - xs.min()
        _GM[key] = (ys, xs)
    return _GM[key]

def ptext(img, s, x, y, col, sz=11, box=False, center=True, border=None, bold=True):
    ys, xs = _glyphs(s, sz, bold)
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

def burst(img, sx, sy, k, col=None, big=1.0):
    """박마다 별(8줄기). k: 0(막 시작)→1(끝)."""
    if k >= 1 or k < 0: return
    col = hx('fee761') if col is None else col
    r0 = (2 + 3 * k) * big; r1 = (6 + 10 * k) * big
    for j, a in enumerate(np.linspace(0, 2 * math.pi, 8, endpoint=False)):
        rr = r1 if j % 2 == 0 else r1 * 0.6
        for o in ((1, 1), (0, 0)):
            line2(img, sx + r0 * math.cos(a) + o[0], sy + r0 * math.sin(a) + o[1], sx + rr * math.cos(a) + o[0], sy + rr * math.sin(a) + o[1], INK if o[0] else col)
    H, W = img.shape[:2]
    if k < 0.4 and 4 <= sx < W - 4 and 4 <= sy < H - 4:
        s = int(3 * big)
        img[int(sy) - s:int(sy) + s + 1, int(sx) - 1:int(sx) + 2] = WHT
        img[int(sy) - 1:int(sy) + 2, int(sx) - s:int(sx) + s + 1] = WHT

def redx(img, x, y, s=7, col=None):
    col = RED if col is None else col
    for o, cc in ((1, INK), (0, col)):
        for w in (-1, 0, 1):
            line2(img, x - s + w + o, y - s + o, x + s + w + o, y + s + o, cc)
            line2(img, x + s + w + o, y - s + o, x - s + w + o, y + s + o, cc)

def check(img, x, y, s=6, col=None):
    col = GRN if col is None else col
    for o, cc in ((1, INK), (0, col)):
        for w in (-1, 0, 1):
            line2(img, x - s + o, y + w + o, x - s // 3 + o, y + s * 2 // 3 + w + o, cc)
            line2(img, x - s // 3 + o, y + s * 2 // 3 + w + o, x + s + o, y - s + w + o, cc)

def panel(img, x0, y0, x1, y1, border=None):
    img[y0 - 2:y1 + 2, x0 - 2:x1 + 2] = INK
    img[y0 - 1:y1 + 1, x0 - 1:x1 + 1] = hx('3a4466') if border is None else border
    img[y0:y1, x0:x1] = hx('181425')

def ellipse3(cam, c, r, y, n=32):
    a = np.linspace(0, 2 * math.pi, n + 1)
    return proj(cam, np.c_[c[0] + r * np.cos(a), np.full(n + 1, y), c[1] + r * np.sin(a)])

def polyline(img, S, col, thick=1):
    for i in range(len(S) - 1):
        for o in range(thick):
            line2(img, S[i][0], S[i][1] + o, S[i + 1][0], S[i + 1][1] + o, col)

def dither(img, mask, col, k=0.5):
    H, W = img.shape[:2]
    bay = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
    thr = np.tile(bay, (H // 4 + 1, W // 4 + 1))[:H, :W]
    img[mask & (thr < k)] = col

def backdrop(y0=0.0, wall_z=-260):
    def wood(Pw):
        g = np.abs(((Pw[:, 2] / 40) + 0.5) % 1 - 0.5) < 0.012
        grain = np.sin(Pw[:, 0] * 0.12 + np.sin(Pw[:, 2] * 0.3) * 2.0) > 0.88
        return np.where(g, -2, np.where(grain, -1, 0))
    return [box(900, 2.0, 900, 'wood', pattern=wood, outline=False, oid=991).xf(T(0, y0 - 1.0, 0))]

# =====================================================================
# 1) 폰 + 손가락(실제 속도 · 끝)
# =====================================================================
PW, PL, PT = 71.0, 147.0, 7.8        # 폰 예시 크기(너비·길이·두께 mm)
ICON = 11.0; ICON_P = 16.0
def icon_pos(c, r): return ((c - 1.5) * ICON_P, (r - 2.5) * ICON_P - 6)
ICOLS = ['ic1', 'ic2', 'ic3', 'ic4', 'ic5', 'ic3', 'ic2', 'ic4', 'ic5', 'ic1', 'ic4', 'ic2', 'ic3', 'ic1', 'ic5', 'ic2', 'ic3', 'ic4', 'ic1', 'ic5']
TAP_BARE = (1, 2); TAP_GLOVE = (2, 3)
FDIR = (0.14, 0.8, -0.56)

def scr_pat(Pw):
    # 배경 화면: 위쪽 밝은 띠 + 아래 독(dock) 띠
    z = Pw[:, 2]
    return np.where(z > PL / 2 - 22, -1, np.where(z < -PL / 2 + 14, -3, -2 + (np.sin(Pw[:, 0] * 0.08 + z * 0.05) > 0.6)))

def phone_static():
    ms = backdrop(0.0)
    ms.append(box(PW, PT - 0.6, PL, 'case', oid=10).xf(T(0, (PT - 0.6) / 2, 0)))
    ms.append(box(PW - 1.0, 0.6, PL - 1.0, 'bezel', oid=11).xf(T(0, PT - 0.3, 0)))
    ms.append(box(PW - 5.0, 0.06, PL - 8.0, 'scr', emit=True, pattern=scr_pat, outline=False, oid=12).xf(T(0, PT + 0.03, 0)))
    ms.append(box(14, 0.08, 1.6, 'bezel', oid=13).xf(T(0, PT + 0.05, -PL / 2 + 2.6)))      # 수화부
    for s in (-1, 1):
        ms.append(box(1.0, 1.2, 14.0, 'frame', oid=14).xf(T(PW / 2 + 0.3, 4.0, 18 * s)))   # 옆 버튼
    return ms

def phone_dyn(hot=None):
    ms = []
    k = 0
    for r in range(5):
        for c in range(4):
            x, z = icon_pos(c, r)
            mat = 'ichot' if hot == (c, r) else ICOLS[k % len(ICOLS)]
            ms.append(box(ICON, 0.3, ICON, mat, emit=True, oid=40 + k).xf(T(x, PT + 0.2, z))); k += 1
    for c in range(4):     # 독 아이콘
        x, _ = icon_pos(c, 0)
        ms.append(box(ICON, 0.3, ICON, ICOLS[(c * 3 + 1) % len(ICOLS)], emit=True, oid=70 + c).xf(T(x, PT + 0.2, -PL / 2 + 13)))
    return ms

def knit(tip, d):
    tip = np.asarray(tip, float); d = np.asarray(d, float) / np.linalg.norm(d)
    def pat(Pw):
        s = (Pw - tip) @ d
        rib = (np.floor(s / 2.2) % 2 == 0)
        return np.where(s > 40, -1, np.where(rib, 0, -1))
    return pat

def tap_lift(f):
    """한 탭(1박): 박에서 닿고(0), 떠올랐다가 다음 박에 다시 내려옴(mm)."""
    if f < 0.22: return 0.0
    if f < 0.6: return 26.0 * ease((f - 0.22) / 0.38)
    return 26.0 * (1 - ease((f - 0.6) / 0.4))

SHOT_PH = oshot((0.0, 8.0, 2.0), 45, 30, 84, yc=300)

def phone_scene(cx, calm=False):
    """cx.ph: 2박 주기 0~0.5 맨손, 0.5~1 장갑."""
    ph = cx.ph
    glove = ph >= 0.5; f = (ph * 2) % 1.0
    if calm: f = 0.45 + 0.1 * math.sin(cx.t * 2.0)   # 끝 판 뒤: 손가락이 살짝 떠서 천천히
    lift = tap_lift(f) if not calm else 22.0 + 3 * math.sin(cx.t * 2.0)
    cam = mkcam(drift(SHOT_PH, cx.t, 1.5, 1.0))
    c, r = TAP_GLOVE if glove else TAP_BARE
    x, z = icon_pos(c, r)
    touching = lift < 0.5 and not calm
    hot = (c, r) if (touching and not glove) else None
    d = np.asarray(FDIR, float); d /= np.linalg.norm(d)
    tip = np.array([x, PT + 0.35, z]) + d * lift
    if glove:
        fm = finger(tip, d, 9.5, 'glove', 80, pattern=knit(tip, d), nail=False)
    else:
        fm = finger(tip, d, 8.0, 'skin', 80)
    ms = cached('phone', phone_static) + phone_dyn(hot) + fm
    fr = rend(ms, cam); img = fr.col
    S = proj(cam, [[x, PT + 0.4, z]])[0]
    if touching or (not calm and f < 0.3):
        k = f / 0.3
        if not glove:
            for j, rr in enumerate((4 + 22 * k, 2 + 12 * k)):
                E = ellipse3(cam, (x, z), rr, PT + 0.45)
                polyline(img, E, WHT if j else CYAN)
            burst(img, S[0], S[1] - 4, k * 0.8, big=1.1)
            check(img, int(S[0]) - 26, int(S[1]) - 30)
            ptext(img, '반응!', S[0] - 26, S[1] - 54, GRN)
        else:
            redx(img, int(S[0]) - 26, int(S[1]) - 30)
            ptext(img, '반응 없음', S[0] - 26, S[1] - 54, RED)
            burst(img, S[0], S[1] - 4, k * 0.8, col=hx('8b9bb4'), big=0.7)
    # 아래 작은 패널: 맨손 O / 장갑 X 기록
    return img

def draw_real(cx): return phone_scene(cx)
def draw_end(cx):
    k, f = bk(cx)
    return phone_scene(cx, calm=(k >= 4))

# =====================================================================
# 2) 화면 층 분해도
# =====================================================================
PITCH = 5.0
def ito_pat(active=None, x0=0.0, z0=0.0):
    """다이아몬드 무늬 ITO: 가로줄(TX, 하늘) · 세로줄(RX, 파랑) · 빈 곳(필름). active: 켜진 가로줄 번호(v 정수)."""
    def pat(Pw):
        u = (Pw[:, 0] - x0) / PITCH + 0.5; v = (Pw[:, 2] - z0) / PITCH + 0.5
        du = (u - 0.5) - np.round(u - 0.5); dv = v - np.round(v)
        row = np.abs(du) + np.abs(dv) < 0.44
        du2 = u - np.round(u); dv2 = (v - 0.5) - np.round(v - 0.5)
        col = np.abs(du2) + np.abs(dv2) < 0.44
        bridge = (np.abs(du2) < 0.16) & (np.abs(dv) < 0.06)
        row = row | bridge
        out = np.full(len(Pw), -4)
        out[col] = -2; out[row] = -1
        if active is not None: out[row & (np.round(v) == active)] = 0
        return out
    return pat

LAYERS = [('backg', 0.6), ('batt', 4.0), ('frame', 0.8), ('oled', 0.6), ('ito', 0.1), ('glass', 0.55)]   # 아래→위
PATCH = 40.0
def stack_meshes(e, lift_glass=0.0, active=None, hi=None):
    ms = []; y = 0.0
    for i, (mat, th) in enumerate(LAYERS):
        dx = -5.0 * i * e; dy = 3.2 * i * e
        if mat == 'glass': dy += lift_glass
        kw = dict(oid=200 + i)
        if mat == 'ito': kw['pattern'] = ito_pat(active, dx, dx)
        if mat == 'oled':
            kw['pattern'] = (lambda Pw: np.where((np.floor(Pw[:, 0] / 1.2) % 3 == 0), -1, -2))
        m = box(PATCH, th, PATCH, mat, **kw).xf(T(dx, y + dy + th / 2, dx))
        ms.append(m); y += th
    return ms

def layer_y(i, e, lift_glass=0.0):
    y = sum(th for (_, th) in LAYERS[:i])
    dy = 3.2 * i * e + (lift_glass if LAYERS[i][0] == 'glass' else 0)
    return y + dy + LAYERS[i][1], -5.0 * i * e

SHOT_L0 = oshot((0.0, 3.3, 0.0), 45, 30, 30, yc=296)
SHOT_L1 = oshot((-10.0, 9.0, -10.0), 45, 30, 44, yc=290)
SHOT_L2 = oshot((-20.0, 16.0, -20.0), 45, 30, 24, yc=292)

def draw_layers(cx):
    k, f = bk(cx)
    if k < 1: e = 0.0
    else: e = min(1.0, (k - 1) + snapk(f)) if k < 2 else 1.0
    lift = 0.0
    if k >= 4: lift = 60.0 * snapk((k - 4) + f, 2.5) if k == 4 else 60.0
    act = None
    if k >= 4: act = (k - 4) % 4 - 1
    # 카메라는 층이 갈라지는 박(1박)에 출발해 2박 동안 smoothstep으로 따라 빠지고, 5번째 박(4)부터 2박 동안 위로 따라감
    ub = cx.u / cx.beat
    if k < 4: sh = drift(blend(SHOT_L0, SHOT_L1, (ub - 1) / 2), cx.t, 0.3, 0.2)
    else:
        q = ease(min(1.0, max(0.0, (ub - 4) / 2)))
        sh = drift(blend(SHOT_L1, SHOT_L2, (ub - 4) / 2), cx.t, 0.3 * (1 - q), 0.2 * (1 - q))
    cam = mkcam(sh)
    ms = cached('desk', lambda: backdrop(-0.01)) + stack_meshes(e, lift, act)
    fr = rend(ms, cam); img = fr.col
    acc = cx.beat_since / 0.25
    if k < 4:
        # 박마다: 0 닫힌 단면(두께 자), 1 분해, 2 유리, 3 센서
        yg, xg = layer_y(5, e); ys_, xs_ = layer_y(4, e)
        Pg = proj(cam, [[xg + PATCH / 2, yg, xg + PATCH / 2]])[0]
        Ps = proj(cam, [[xs_ + PATCH / 2, ys_, xs_ + PATCH / 2]])[0]
        if k == 0:
            top = proj(cam, [[PATCH / 2, 6.65, PATCH / 2]])[0]; bot = proj(cam, [[PATCH / 2, 0, PATCH / 2]])[0]
            x = int(top[0]) + 8
            img[int(top[1]):int(bot[1]) + 1, x:x + 2] = WHT
            for yy in (int(top[1]), int(bot[1])): img[yy:yy + 2, x - 3:x + 5] = WHT
            ptext(img, '실제 두께 비율', x + 4, (top[1] + bot[1]) / 2 - 22, WHT, center=False)
            burst(img, Pg[0], Pg[1], acc)
        elif k == 1:
            burst(img, Ps[0], Ps[1], acc, col=CYAN)
        elif k == 2:
            burst(img, Pg[0], Pg[1], acc)
            ptext(img, '0.55mm', Pg[0] + 4, Pg[1] - 16, hx('9cd4e6'), box=True, border=hx('3e7e94'))
        else:
            burst(img, Ps[0], Ps[1], acc, col=ORG)
            ptext(img, '0.1mm 필름', Ps[0] + 4, Ps[1] - 4, ORG, box=True, border=hx('a8780e'))
        if k >= 1:
            names = ['뒷유리', '배터리', '프레임', '디스플레이', '터치 센서', '커버 유리']
            for i in (5, 4, 3, 1):
                yy, xx = layer_y(i, e)
                P = proj(cam, [[xx - PATCH / 2, yy - LAYERS[i][1] / 2, xx + PATCH / 2]])[0]
                ptext(img, names[i], P[0] - 6, P[1] - 6, ORG if i == 4 else WHT, center=False if False else True)
        cx.tag_xy = (140, 168)
    else:
        # 센서 위: 가로줄이 박마다 차례로 켜짐 + 교차점 표시
        ys_, xs_ = layer_y(4, e)
        r = act
        zrow = xs_ + (r - 0.5) * PITCH
        Pa = proj(cam, [[xs_ - PATCH / 2, ys_, zrow], [xs_ + PATCH / 2, ys_, zrow]])
        mid = proj(cam, [[xs_ - 2.5, ys_, zrow]])[0]
        burst(img, mid[0], mid[1], acc, col=ORG, big=1.1)
        ptext(img, 'TX 가로줄', Pa[0][0] + 26, Pa[0][1] - 16, ORG, box=True, border=hx('a8780e'))
        Pc = proj(cam, [[xs_ - 2.5 + 2 * PITCH, ys_, xs_ + PATCH / 2 - 6]])[0]
        ptext(img, 'RX 세로줄', Pc[0], Pc[1] + 8, SKY, box=True, border=BLU)
        cx.tag_xy = (140, 372)
    return img

# =====================================================================
# 3) 교차점 단면: 전기장 · 손가락 · 장갑 · 펜
# =====================================================================
G_T = 0.55                    # 커버 유리 두께
TX_X = (-2.6, -0.4); RX_X = (0.4, 2.6)
CLIPZ = ((0, 0, 1), 0.0)
F_R = 7.0                     # 손가락 반지름(약 14mm 폭)
GLOVE_T = 1.5                 # 장갑 두께(예시)
ARCS = [0.15 + 0.38 * j for j in range(6)]      # 전기장 선 높이(mm)

def graph_wall():
    """방안지 벽(1mm 칸): 단면 크기를 눈으로 잴 수 있게."""
    def pat(Pw):
        g = (np.abs(((Pw[:, 0]) + 0.5) % 1 - 0.5) < 0.03) | (np.abs(((Pw[:, 1]) + 0.5) % 1 - 0.5) < 0.03)
        return np.where(g, 1, 0)
    return [box(40, 40, 1.0, 'paper', outline=False, oid=990, pattern=pat).xf(T(0, 0, -14))]

def ridges(Pw):
    """손끝 지문 골(0.5mm 간격)."""
    return np.where(np.floor((Pw[:, 0] + 0.3 * np.sin(Pw[:, 1] * 2.0)) / 0.5) % 2 == 0, 0, -1)

def xs_static():
    ms = graph_wall()
    ms.append(box(16, 2.0, 8, 'batt', clip=CLIPZ, cap='batt', oid=304).xf(T(0, -2.5, -2)))
    ms.append(box(16, G_T, 8, 'glass', clip=CLIPZ, cap='glass', oid=300).xf(T(0, G_T / 2, -2)))
    ms.append(box(16, 0.1, 8, 'pet', clip=CLIPZ, cap='pet', oid=301).xf(T(0, -0.05, -2)))
    ms.append(box(16, 0.6, 8, 'oled', clip=CLIPZ, cap='oled', oid=302,
                  pattern=lambda Pw: np.where(np.floor(Pw[:, 0] / 0.6) % 3 == 0, -1, -3)).xf(T(0, -0.4, -2)))
    ms.append(box(16, 0.8, 8, 'frame', clip=CLIPZ, cap='frame', oid=303).xf(T(0, -1.1, -2)))
    return ms

def xs_electrodes(tx_hot):
    """ITO 전극: 실제 두께는 약 0.0001mm라 보이게 0.05mm로 그림."""
    return [box(TX_X[1] - TX_X[0], 0.05, 8, 'ito', clip=CLIPZ, cap='ito', oid=310,
                pattern=lambda Pw: np.full(len(Pw), 0 if tx_hot else -1)).xf(T(sum(TX_X) / 2, 0.025, -2)),
            box(RX_X[1] - RX_X[0], 0.05, 8, 'ito', clip=CLIPZ, cap='ito', oid=311,
                pattern=lambda Pw: np.full(len(Pw), -2)).xf(T(sum(RX_X) / 2, 0.025, -2))]

def xs_finger(yb, glove=False):
    """손가락 단면 방향으로 누운 원통(z축). yb = 피부 아래 끝 높이."""
    ms = [cyl(F_R, 18, 48, 'skin', oid=320).xf(chain(T(0, yb + F_R, -8), Rx(math.pi / 2)))]
    if glove:
        ms.append(tube(F_R + GLOVE_T, F_R, 16, 24, 'glove', y0=-8, oid=321, clip=CLIPZ, cap='glove',
                       pattern=lambda Pw: np.where(np.floor(Pw[:, 0] / 0.35) % 2 == 0, 0, -1) + np.where(np.floor(Pw[:, 1] / 0.5) % 2 == 0, 0, -1)).xf(chain(T(0, yb + F_R, -8), Rx(math.pi / 2))))
    return ms

def xs_pen(yb):
    return [cyl(0.9, 14, 12, 'pen', y0=0.0, oid=330).xf(T(0, yb, -1.0)),
            lathe([(0.0, 0.0), (0.9, 0.9)], 12, 'pen', oid=331).xf(T(0, yb - 0.0, -1.0))]

SHOT_X = oshot((0.0, 0.3, 0.0), 0, 0, 5.5, yc=280)

def arc_pts(j, n=24):
    a = (RX_X[0] + 0.35 * j - (TX_X[1] - 0.35 * j)) / 2
    mid = 0.0; h = ARCS[j]
    th = np.linspace(math.pi, 0, n)
    return np.c_[mid + (0.4 + 0.35 * j) * np.cos(th), 0.05 + h * np.sin(th), np.full(n, 0.02)]

def field_draw(img, cam, skin_y, tsec, pulse_k, stolen_glove=False):
    """전기장 선. 피부(도체)가 선 꼭대기보다 낮으면 그 선은 손가락으로 빨려 감."""
    n_st = 0
    for j in range(6):
        P = arc_pts(j)
        stolen = skin_y is not None and ARCS[j] + 0.05 > skin_y - 0.1
        if not stolen:
            S = proj(cam, P)
            col = CYAN if j % 2 == 0 else hx('86c8f0')
            for i in range(len(S) - 1):
                if (i + int(tsec * 20)) % 4 == 3: continue
                line2(img, S[i][0], S[i][1], S[i + 1][0], S[i + 1][1], col)
            q = int(min(len(S) - 1, pulse_k * (len(S) - 1)))
            if pulse_k < 1: img[int(S[q][1]) - 1:int(S[q][1]) + 2, int(S[q][0]) - 1:int(S[q][0]) + 2] = WHT
        else:
            n_st += 1
            x0 = -0.4 - 0.35 * j
            Q = np.array([[x0, 0.05, 0.02], [x0 - 0.15, (skin_y + 0.05) / 2, 0.02], [x0 * 0.6, skin_y, 0.02]])
            tt = np.linspace(0, 1, 16)[:, None]
            B = (1 - tt) ** 2 * Q[0] + 2 * (1 - tt) * tt * Q[1] + tt ** 2 * Q[2]
            S = proj(cam, B)
            for i in range(len(S) - 1):
                line2(img, S[i][0], S[i][1], S[i + 1][0], S[i + 1][1], ORG)
            q = int(min(len(S) - 1, pulse_k * (len(S) - 1)))
            if pulse_k < 1: img[int(S[q][1]) - 1:int(S[q][1]) + 2, int(S[q][0]) - 1:int(S[q][0]) + 2] = WHT
    return n_st

def meter(img, level, thr, x0=30, x1=196, y=404, ok=None):
    """RX가 받은 양 막대. 판정선 아래로 내려가면 터치."""
    panel(img, x0, y - 12, x1, y + 12)
    w = int((x1 - x0 - 8) * level)
    col = GRN if level < thr else hx('2f6db8')
    img[y - 6:y + 6, x0 + 4:x0 + 4 + w] = col
    img[y - 6:y - 4, x0 + 4:x0 + 4 + w] = np.minimum(255, col * 1.3 + 30)
    xt = x0 + 4 + int((x1 - x0 - 8) * thr)
    img[y - 11:y + 11, xt:xt + 2] = ORG
    ptext(img, 'RX가 받는 양', x0 + 2, y - 30, SKY, center=False)
    ptext(img, '판정선', xt, y + 14, ORG)

def level_of(n_st): return 1.0 - 0.075 * n_st
THR = 0.85

def finger_y_field(k, f):
    """field 구간: 1마디째 손가락이 내려오고, 2마디째 유리에 닿음(박마다 살짝 눌렀다 뗌)."""
    if k < 4:
        start = [3.2, 2.6, 2.0, 1.4][k]; end = [2.6, 2.0, 1.4, 0.9][k]
        return start + (end - start) * snapk(f)
    return G_T + (0.0 if f < 0.55 else 0.25 * math.sin(math.pi * (f - 0.55) / 0.45))

def draw_xs(cx, mode):
    k, f = bk(cx)
    cam = mkcam(drift(SHOT_X, cx.t, 0.03, 0.02))
    tx_hot = f < 0.3
    ms = cached('xs', xs_static) + xs_electrodes(tx_hot)
    skin = None; pen_tip = None
    if mode == 'field':
        skin = finger_y_field(k, f); ms += xs_finger(skin)
    elif mode == 'glove':
        if k < 6:
            press = 0.0 if f < 0.55 else 0.6 * math.sin(math.pi * (f - 0.55) / 0.45)
            skin = G_T + GLOVE_T + press; ms += xs_finger(skin, glove=True)
        else:
            pen_tip = G_T + (0.0 if f < 0.55 else 0.5 * math.sin(math.pi * (f - 0.55) / 0.45))
            ms += xs_pen(pen_tip)
    fr = rend(ms, cam); img = fr.col
    pk = snapk(f / 0.5, 1.5) if f < 0.5 else 1.0
    n_st = field_draw(img, cam, skin, cx.t, pk)
    # TX 펄스 별(박마다)
    St = proj(cam, [[sum(TX_X) / 2, 0.05, 0.02], [sum(RX_X) / 2, 0.05, 0.02], [0.0, G_T, 0.02]])
    burst(img, St[0][0], St[0][1] + 3, cx.beat_since / 0.25, col=ORG)
    ptext(img, 'TX', St[0][0], St[0][1] + 10, ORG, box=True, border=hx('a8780e'))
    ptext(img, 'RX', St[1][0], St[1][1] + 10, SKY, box=True, border=BLU)
    Sg = proj(cam, [[-5.2, G_T / 2, 0.02], [-5.2, -0.4, 0.02]])
    ptext(img, '유리', Sg[0][0], Sg[0][1] - 6, hx('e0f6ff'))
    ptext(img, '화면', Sg[1][0], Sg[1][1] - 6, hx('b55088'))
    lv = level_of(n_st)
    touch = lv < THR
    if skin is not None:
        Sk = proj(cam, [[0.0, skin + (GLOVE_T if mode == 'glove' else 0) + 0.9, 0.02]])[0]
        ptext(img, '장갑 낀 손가락' if mode == 'glove' else '손가락 끝 (폭 약 14mm)', 135, max(206, Sk[1] - 8), hx('ead4aa'))
    if pen_tip is not None:
        Sp = proj(cam, [[0.0, pen_tip + 1.6, 0.02]])[0]
        ptext(img, '플라스틱 펜', 135 + 50, max(206, Sp[1]), hx('c0cbdc'))
    meter(img, lv, THR)
    if mode == 'field':
        if k >= 4:
            if touch:
                check(img, 230, 404)
                ptext(img, '터치!', 230, 368, GRN, box=True, border=hx('3e8948'))
                if cx.beat_since < 0.25: burst(img, 230, 404, cx.beat_since / 0.25, col=GRN, big=1.2)
        cx.tag_xy = (140, 168) if k >= 4 else (140, 168)
    else:
        S = (230, 404)
        redx(img, 230, 404)
        ptext(img, '무시', 230, 368, RED, box=True, border=hx('a22633'))
        if k < 6:
            Sb = proj(cam, [[3.6, G_T, 0.02], [3.6, G_T + GLOVE_T, 0.02]])
            x = int(Sb[0][0])
            img[int(Sb[1][1]):int(Sb[0][1]) + 1, x:x + 2] = WHT
            for yy in (int(Sb[1][1]), int(Sb[0][1])): img[yy:yy + 2, x - 3:x + 5] = WHT
            ptext(img, '1.5mm', x + 4, (Sb[0][1] + Sb[1][1]) / 2 - 5, WHT, center=False)
        if cx.beat_since < 0.25: burst(img, 230, 404, cx.beat_since / 0.25, col=RED, big=1.0)
        cx.tag_xy = (140, 168)
    return img

def draw_field(cx): return draw_xs(cx, 'field')
def draw_glove(cx): return draw_xs(cx, 'glove')

# =====================================================================
# 4) 스캔: 6×6 격자 + 측정값 막대
# =====================================================================
NR = 6
def xc(c): return (c - 2.5) * PITCH
def zc(r): return (r - 2.5) * PITCH
CONTACTS = [(2, 3), (3, 2)]    # (줄, 칸): 첫 번째 훑기, 두 번째 훑기(손가락이 옮겨 감)

def value(r, c, contact):
    d = math.hypot(xc(c) - xc(contact[1]), zc(r) - zc(contact[0]))
    return 1.0 - 0.6 * math.exp(-d * d / (2 * 3.2 ** 2))

def scan_meshes(active, bars, finger_on=None, frame=0):
    ms = cached('desk2', lambda: backdrop(-0.2))
    ms = list(ms)
    ms.append(box(34, 0.2, 34, 'ito', oid=400, pattern=ito_pat(active - 2 if active is not None else None, -2.5 + 2.5, -2.5 + 2.5)).xf(T(0, -0.1, 0)))
    for (r, c, h, dip) in bars:
        if h <= 0.05: continue
        ms.append(box(1.6, h, 1.6, 'bardip' if dip else 'barok', oid=410).xf(T(xc(c), h / 2, zc(r))))
    return ms

SHOT_S = oshot((0.0, 2.0, 0.0), 45, 30, 26, yc=296)
BAR_H = 6.0

def draw_scan(cx):
    k, f = bk(cx)
    frame = k // NR; row = k % NR
    contact = CONTACTS[min(frame, 1)]
    prev = CONTACTS[0] if frame >= 1 else None
    bars = []
    for r in range(NR):
        for c in range(NR):
            if r < row or (r == row):
                g = 1.0 if r < row else snapk(f / 0.25, 2.0)
                v = value(r, c, contact)
            elif prev is not None:
                g = 1.0; v = value(r, c, prev)
            else:
                continue
            bars.append((r, c, BAR_H * v * g, v < 0.75))
    cam = mkcam(drift(SHOT_S, cx.t, 0.15, 0.1))
    ms = scan_meshes(row, bars)
    fr = rend(ms, cam); img = fr.col
    # 유령 손가락(속이 비치게): 따로 그려서 외곽선과 반투명 점무늬만
    d = np.array([-0.55, 0.62, -0.55]); d /= np.linalg.norm(d)
    tip = np.array([xc(contact[1]), 0.0, zc(contact[0])])
    fr2 = rend(list(cached('desk2', lambda: backdrop(-0.2))) + finger(tip, d, 8.0, 'skin', 450, length=60, nail=False), cam)
    m = (fr2.oid == 450) | (fr2.oid == 451)
    er = m & np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1)
    dither(img, m & ~er, hx('e4a672'), 1.0)
    dither(img, er, hx('c28569'), 0.25)
    # 켜진 줄 / 박 별
    Pr = proj(cam, [[xc(0) - 4, 0.1, zc(row)], [xc(5) + 3, 0.1, zc(row)]])
    burst(img, Pr[0][0], Pr[0][1], cx.beat_since / 0.25, col=ORG)
    ptext(img, f'{row + 1}번 줄', Pr[0][0] - 14, Pr[0][1] - 18, ORG, box=True, border=hx('a8780e'))
    if row == contact[0]:
        S = proj(cam, [[xc(contact[1]), BAR_H * 0.45, zc(contact[0])]])[0]
        burst(img, S[0], S[1] - 6, cx.beat_since / 0.3, col=hx('ff5a3c'), big=1.3)
        ptext(img, f'터치! {contact[1] + 1}칸·{contact[0] + 1}줄', 135, 352, GRN, box=True, border=hx('3e8948'))
    # 프레임 카운터(아래 왼쪽)
    panel(img, 14, 378, 120, 398)
    ptext(img, f'훑기 {frame + 1}번째', 67, 382, WHT)
    panel(img, 150, 378, 256, 398, border=hx('a8780e'))
    ptext(img, '실제 1초 240번', 203, 382, ORG)
    cx.tag_xy = (140, 168)
    return img

# =====================================================================
# 5) 감압식(저항막) 단면
# =====================================================================
GAP = 0.25; FILM_T = 0.2
SPACERS = [-6.0, -3.6, 3.6, 6.0]
def film_poly(D):
    xs = np.linspace(-8, 8, 65)
    defl = np.array([D * math.exp(-(x / 1.5) ** 2) if abs(x) < 3.6 else 0.0 for x in xs])
    yc = GAP + FILM_T / 2 - defl
    top = [(x, y + FILM_T / 2) for x, y in zip(xs, yc)]; bot = [(x, y - FILM_T / 2) for x, y in zip(xs, yc)]
    return bot + top[::-1]

def res_meshes(D, press):
    ms = cached('res', lambda: graph_wall() + [box(16, 2.0, 8, 'batt', clip=CLIPZ, cap='batt', oid=304).xf(T(0, -2.1, -2)),
                                box(18, 1.1, 8, 'glass', clip=CLIPZ, cap='glass', oid=500).xf(T(0, -0.55, -2)),
                                box(18, 0.03, 8, 'ito', clip=CLIPZ, cap='ito', oid=501, pattern=lambda Pw: np.full(len(Pw), -2)).xf(T(0, 0.015, -2))]
                    + [cyl(0.12, GAP, 10, 'dot', y0=0.0, oid=502).xf(T(x, 0, z)) for x in SPACERS for z in (0.0, -2.0, -4.0)])
    ms = list(ms)
    P = film_poly(D)
    ms.append(extrude(P, 8, 'pet', clip=CLIPZ, cap='pet', oid=510).xf(T(0, 0, -2)))
    yb = GAP + FILM_T - D + press
    ms += xs_finger(yb + GLOVE_T, glove=True)
    return ms

SHOT_R = oshot((0.0, 0.3, 0.0), 0, 0, 5.5, yc=280)
def draw_resist(cx):
    k, f = bk(cx)
    if f < 0.45: D = GAP
    elif f < 0.75: D = GAP * (1 - ease((f - 0.45) / 0.3))
    else: D = GAP * ease((f - 0.75) / 0.25)
    cam = mkcam(drift(SHOT_R, cx.t, 0.03, 0.02))
    fr = rend(res_meshes(D, 0.0), cam); img = fr.col
    contact = D >= GAP - 1e-3
    # 막 아래 ITO(위 막) 선
    xs = np.linspace(-8, 8, 65)
    P = [(x, GAP - (D * math.exp(-(x / 1.5) ** 2) if abs(x) < 3.6 else 0.0), 0.02) for x in xs]
    S = proj(cam, P)
    polyline(img, S, ORG if contact else hx('c28569'))
    Sb = proj(cam, [[-8, 0.03, 0.02], [8, 0.03, 0.02]])
    line2(img, Sb[0][0], Sb[0][1], Sb[1][0], Sb[1][1], SKY)
    C = proj(cam, [[0.0, 0.04, 0.02]])[0]
    if contact:
        burst(img, C[0], C[1], cx.beat_since / 0.3, big=1.2)
        for j in range(5):
            u = (cx.t * 1.4 + j / 5) % 1.0
            for sgn in (-1, 1):
                Q = proj(cam, [[sgn * (0.3 + u * 6.5), 0.03, 0.02]])[0]
                img[int(Q[1]) - 1:int(Q[1]) + 2, int(Q[0]) - 1:int(Q[0]) + 2] = hx('fee761')
        ptext(img, '붙음 = 전기 통함', C[0], C[1] + 26, hx('fee761'), box=True, border=hx('a8780e'))
    St = proj(cam, [[-6.0, GAP + 0.1, 0.02], [-6.0, -0.55, 0.02], [5.0, GAP / 2, 0.02]])
    ptext(img, '위 막', St[0][0] + 10, St[0][1] - 20, hx('d4e4f6'))
    ptext(img, '아래 유리', St[1][0] + 16, St[1][1] - 6, hx('9cd4e6'))
    ptext(img, '틈', St[2][0] + 10, St[2][1] - 6, hx('ffd23c'))
    panel(img, 70, 378, 200, 398, border=hx('3e8948'))
    check(img, 90, 388, 5)
    ptext(img, '장갑도 OK', 145, 382, GRN)
    cx.tag_xy = (140, 168)
    return img

# =====================================================================
DRAW = {'real': draw_real, 'layers': draw_layers, 'field': draw_field, 'scan': draw_scan,
        'glove': draw_glove, 'resist': draw_resist, 'end': draw_end}
def draw3(cx):
    return DRAW[cx.seg['id']](cx)
