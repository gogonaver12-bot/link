"""키보드 편(2세대, 3D 도트). '딸깍 소리의 정체'.
단위 1 = 1mm. 실제 비율: 키캡 밑 18mm(키 간격 19.05mm), 스위치 하우징 14mm(판 구멍), 판 1.5mm, PCB 1.6mm.
기계식(클릭형, 체리 MX 청축 기준): 전체 4.0mm 중 2.2mm에서 접점, 약 50cN. 움직이는 금속 잎(판스프링)을 스템 다리가
떼어 놓고 있다가 다리가 내려가면 잎이 고정 잎에 붙어 회로가 닫힘. 딸깍은 별도 부품(클릭 재킷)이 걸렸다 툭 떨어지는 소리.
멤브레인: 고무 돔이 찌그러지며 안쪽 돌기가 위 필름을 스페이서 구멍 속으로 눌러 아래 필름 접점에 닿게 함.
키 매트릭스: 가로줄 × 세로줄, 칩이 줄마다 차례로 검사.
노래: beats/s-keyboard (92bpm, 15마디, drive; 원래 128bpm을 느리게)."""
import numpy as np, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import *
from PIL import Image, ImageDraw, ImageFont

ENGINE3 = True
SCENE_Y = 120              # 쇼츠 배치: 장면 위 끝(최종 px). 중요한 그림은 원본 y 160~410
MAG_Y = 230                # 확대경 가운데 y(자막 아래)
SCREEN_Y = 414             # 아래 글자 화면 y(쇼츠 아래 가림 위)
REAL_PERIOD = 60 / (100 * 5)   # 1분 100단어(1단어=5타) 빠른 타이핑: 한 타 0.12초
CYCLE_BEATS = 1                # 한 타 = 1박 (slow=2면 누름 1박 + 뗌 1박)
BPM = 92                       # beats/s-keyboard
BEAT = 60 / BPM
SCAN_REAL = 0.001              # 실제 매트릭스 한 번 스캔 약 1ms(1000Hz)
SCAN_SLOW = round(BEAT / 2 / SCAN_REAL)   # 화면에선 한 번 스캔 = 반 박

TC = {'stem': (40, 110, 210), 'contact': (200, 140, 20), 'click': (210, 60, 70), 'spring': (40, 150, 120),
      'dome': (60, 130, 140), 'film': (50, 100, 190), 'spacer': (150, 120, 60), 'quiet': (90, 90, 120),
      'matrix': (40, 140, 80), 'scan': (220, 110, 30), 'send': (200, 50, 120)}
SEGMENTS = [
    dict(id='real', bars=1, slow=REAL_PERIOD / (BEAT * CYCLE_BEATS), label='실제 속도', sub='빠른 타이핑 · 1초에 약 8타',
         caps=[(0, '키보드 딸깍 소리,', '정체가 뭘까?', 'What makes the click?')]),
    dict(id='mech', bars=4, slow=2, sub='기계식 스위치 단면 · 클릭형(청축)',
         caps=[(0, '키캡을 누르면', '스템이 스프링을 누른다', 'The keycap pushes the stem'),
               (4, '2.2mm에서 금속 잎이', '붙으며 전기 연결!', 'Metal contacts close at 2.2 mm'),
               (8, '반전! 딸깍 소리는', '접점과 다른 부품', 'Twist: the click is a separate part'),
               (12, '손을 떼면 스프링이', '스템을 밀어 올린다', 'The spring pushes it back')],
         tags=[(0, 4, '스템·스프링|STEM + SPRING', TC['stem']), (4, 8, '금속 접점|METAL CONTACTS', TC['contact']),
               (8, 12, '클릭 부품|CLICK JACKET', TC['click']), (12, 16, '복귀|RETURN', TC['spring'])]),
    dict(id='memb', bars=4, slow=2, sub='멤브레인 키보드 단면',
         caps=[(0, '멤브레인 키보드는', '고무 돔이 찌그러진다', 'Membrane: a rubber dome'),
               (4, '위 필름이 구멍으로 눌려', '아래 필름에 닿는다', 'Top film touches bottom film'),
               (8, '가운데 구멍 뚫린 필름이', '평소엔 둘을 떼어 놓음', 'A spacer keeps them apart'),
               (12, '딸깍 부품이 없어서', '조용하다', 'No click part, so it is quiet')],
         tags=[(0, 4, '고무 돔|RUBBER DOME', TC['dome']), (4, 8, '필름 접점|MEMBRANE CONTACT', TC['film']),
               (8, 12, '스페이서|SPACER', TC['spacer']), (12, 16, '조용함|QUIET', TC['quiet'])]),
    dict(id='matrix', bars=4, label=f'스캔 1/{SCAN_SLOW:,} 속도', sub='키 아래 배선 · 4×4 매트릭스', no_snap=True,
         caps=[(0, '키마다 선을 따로 안 깔고', '가로줄 × 세로줄 격자', 'Rows x columns: a key matrix'),
               (4, '칩이 가로줄마다', '차례로 전기를 흘려 본다', 'The chip scans row by row'),
               (8, '반전! 이 검사를', '1초에 약 1,000번', 'About 1,000 scans a second'),
               (12, '눌린 칸이 잡히면', '글자가 컴퓨터로!', 'Found it: the letter is sent')],
         tags=[(0, 4, '키 매트릭스|KEY MATRIX', TC['matrix']), (4, 8, '스캔|SCAN', TC['scan']),
               (8, 12, '1초 1,000번|1,000 / s', TC['scan']), (12, 16, '신호 전송|SEND', TC['send'])]),
    dict(id='both', bars=2, slow=2, sub='기계식 vs 멤브레인',
         caps=[(0, '기계식은 금속 잎,', '멤브레인은 필름이 닿는다', 'Metal leaves vs. plastic films'),
               (4, '딸깍은 덤일 뿐,', '진짜 신호는 닿는 순간!', 'The click is extra. Contact is the signal')]),
]
SFX = {'real': [(0.0, 'click', 0.55)],
       'mech': [(0.0, 'click', 1.0), (0.5, 'tick', 0.55)],
       'memb': [(0.0, 'clunk', 0.22), (0.5, 'tick', 0.18)],
       'matrix': [(0.0, 'tick', 0.7)],
       'both': [(0.0, 'click', 0.9), (0.5, 'clunk', 0.25)]}

# =====================================================================
# 재료
# =====================================================================
M = dict(MATS)
M.update({
    'kcap':  ramp('3a3226', '6a5c48', 'a08c6c', 'cdb894', 'e8d8b4', 'fff6e0'),
    'kcapd': ramp('101218', '1c1f28', '2a2e3a', '3c4252', '566070', '8a94a8'),
    'kcapr': ramp('2e0810', '5e101c', '981c28', 'cc3030', 'ee5a44', 'ffb49a'),
    'hous':  ramp('141620', '22252f', '30343f', '424756', '5a6072', '8890a8'),
    'pcb':   ramp('06180e', '0c2a18', '143e24', '1e5a32', '2e7a44', '6ab878'),
    'rub':   ramp('193c3e', '193c3e', '265c42', '3e8948', '63c74d', 'c0f0a0'),
    'film':  ramp('124e89', '124e89', '2f6db8', '0099db', '86c8f0', 'ffffff'),
    'spcr':  ramp('733e39', '733e39', 'b86f50', 'd77643', 'feae34', 'ead4aa'),
    'wall2': ramp('070912', '0b0e1c', '101428', '161c36', '1e2644', '2a3458'),
    'wood':  ramp('1c0f08', '2e1a0e', '462814', '603820', '7e4c2c', 'a8704a'),
    'gold':  ramp('3a2804', '7a5410', 'b8861c', 'e6b432', 'ffd862', 'fff4c0'),
    'case':  ramp('0c0d14', '151722', '1f2232', '2c3046', '3e445e', '626a8a'),
})
M['_shiny'] = set(MATS['_shiny']) | {'gold', 'alu2'}
SQ2 = math.sqrt(2.0)
CLIP = ((0, 0, 1), 0.0)          # z > 0 잘라냄(앞에서 본 단면)
LEAF_Z, LEAF_W = -1.4, 2.0

# =====================================================================
# 도형 도우미
# =====================================================================
def sq_lathe(prof_hw, mat, sx=1.0, sz=1.0, **kw):
    """반너비(hw) 단면을 4면으로 돌림 → 축에 나란한 네모 각뿔대(빈 속도 가능)."""
    prof = [(hw * SQ2, y) for (hw, y) in prof_hw]
    m = lathe(prof, 4, mat, a0=math.pi / 4, a1=math.pi / 4 + 2 * math.pi, close=False, **kw)
    return m.xf(Sc(sx, 1, sz)) if (sx != 1 or sz != 1) else m

def strip(pts, t):
    """폴리라인을 두께 t 띠 다각형으로(시계 반대)."""
    P = np.asarray(pts, float); n = len(P)
    nrm = []
    for i in range(n):
        a = P[max(i - 1, 0)]; b = P[min(i + 1, n - 1)]
        d = b - a; d /= (np.linalg.norm(d) + 1e-9)
        nrm.append(np.array([-d[1], d[0]]))
    nrm = np.array(nrm)
    L = P + nrm * t / 2; R = P - nrm * t / 2
    poly = list(map(tuple, R)) + list(map(tuple, L[::-1]))
    return poly

def plate_with_hole(cx_, x0, x1, z0, z1, hw, y0, y1, mat, **kw):
    """네모 구멍(반너비 hw) 뚫린 판: 상자 4개."""
    ms = []; h = y1 - y0; yc = (y0 + y1) / 2
    if cx_ - hw > x0: ms.append(box(cx_ - hw - x0, h, z1 - z0, mat, **kw).xf(T((x0 + cx_ - hw) / 2, yc, (z0 + z1) / 2)))
    if x1 > cx_ + hw: ms.append(box(x1 - cx_ - hw, h, z1 - z0, mat, **kw).xf(T((x1 + cx_ + hw) / 2, yc, (z0 + z1) / 2)))
    ms.append(box(2 * hw, h, -hw - z0, mat, **kw).xf(T(cx_, yc, (z0 - hw) / 2)))
    ms.append(box(2 * hw, h, z1 - hw, mat, **kw).xf(T(cx_, yc, (z1 + hw) / 2)))
    return ms

def wall_grid(Pw):
    g = (np.abs(((Pw[:, 0] / 10) + 0.5) % 1 - 0.5) < 0.02) | (np.abs(((Pw[:, 1] / 10) + 0.5) % 1 - 0.5) < 0.02)
    return np.where(g, 1, 0)

def wood_planks(Pw):
    g = np.abs(((Pw[:, 2] / 24) + 0.5) % 1 - 0.5) < 0.012
    grain = np.sin(Pw[:, 0] * 0.35 + np.sin(Pw[:, 2] * 0.9) * 2.0) > 0.85
    return np.where(g, -2, np.where(grain, -1, 0))

# 글자 모양(키캡 글자, 화면 글자)
_GLY = {}
def glyph(ch, n=12):
    if (ch, n) not in _GLY:
        f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', int(n * 0.95))
        im = Image.new('L', (n, n), 0); d = ImageDraw.Draw(im)
        w = d.textlength(ch, font=f); bb = d.textbbox((0, 0), ch, font=f)
        d.text(((n - w) / 2, (n - (bb[3] - bb[1])) / 2 - bb[1]), ch, font=f, fill=255)
        _GLY[(ch, n)] = np.asarray(im) > 110
    return _GLY[(ch, n)]

def legend_pat(ch, kx, kz, ytop, hw=6.6):
    g = glyph(ch, 12) if ch else None
    def pat(Pw):
        out = np.zeros(len(Pw), int)
        if g is None: return out
        top = Pw[:, 1] > ytop - 0.08
        u = (Pw[:, 0] - kx) / (hw * 1.3) + 0.5; v = (Pw[:, 2] - kz) / (hw * 1.3) + 0.5
        ok = top & (u >= 0) & (u < 1) & (v >= 0) & (v < 1)
        iu = np.clip((u * 12).astype(int), 0, 11); iv = np.clip((v * 12).astype(int), 0, 11)
        hit = ok & g[iv, iu]
        out[hit] = -3
        return out
    return pat

# =====================================================================
# 2D 도우미 (270x480)
# =====================================================================
_FONTS = {}
def nfont(sz):
    if sz not in _FONTS: _FONTS[sz] = ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', sz, index=1)
    return _FONTS[sz]

def ntext(img, s, x, y, col, sz=10, center=False, ink=INK):
    f = nfont(sz)
    tmp = Image.new('L', (len(s) * sz + 8, sz + 8), 0); d = ImageDraw.Draw(tmp); d.text((2, 2), s, font=f, fill=255)
    a = np.asarray(tmp) > 120; ys, xs = np.nonzero(a)
    if len(xs) == 0: return 0
    w = xs.max() - xs.min() + 1
    x0 = int(x - w / 2) - xs.min() if center else int(x) - xs.min(); y0 = int(y) - ys.min()
    H, W = img.shape[:2]
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (1, 1)):
        Y = ys + y0 + dy; X = xs + x0 + dx; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W); img[Y[ok], X[ok]] = ink
    Y = ys + y0; X = xs + x0; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W); img[Y[ok], X[ok]] = col
    return w

def burst(img, sx, sy, k, col=None, big=1.0):
    """박마다 노란 별(8줄기). k: 0(막 시작)→1(끝)."""
    if k >= 1 or k < 0: return
    col = hx('fee761') if col is None else col
    r0 = (2 + 3 * k) * big; r1 = (6 + 10 * k) * big
    for j, a in enumerate(np.linspace(0, 2 * math.pi, 8, endpoint=False)):
        rr = r1 if j % 2 == 0 else r1 * 0.6
        for o in ((1, 1), (0, 0)):
            line2(img, sx + r0 * math.cos(a) + o[0], sy + r0 * math.sin(a) + o[1], sx + rr * math.cos(a) + o[0], sy + rr * math.sin(a) + o[1], INK if o[0] else col)
    if k < 0.4:
        s = int(3 * big)
        img[int(sy) - s:int(sy) + s + 1, int(sx) - 1:int(sx) + 2] = WHT
        img[int(sy) - 1:int(sy) + 2, int(sx) - s:int(sx) + s + 1] = WHT

def box2(img, x0, y0, x1, y1, col, edge=INK):
    x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
    img[max(0, y0 - 1):y1 + 1, max(0, x0 - 1):x1 + 1] = edge
    img[max(0, y0):y1, max(0, x0):x1] = col

def screen_box(img, typed, t, y=SCREEN_Y, title=None):
    """아래 작은 화면: 접점이 닿을 때마다 글자가 찍힘."""
    x0, x1 = 64, 206
    box2(img, x0 - 2, y - 2, x1 + 2, y + 20, hx('3a4466'))
    img[y:y + 18, x0:x1] = hx('0a0f22')
    s = typed[-14:]
    w = 0
    if s: w = ntext(img, s, x0 + 5, y + 3, hx('63c74d'), 12, ink=hx('0a0f22'))
    if (t * 2.5) % 1 < 0.6:
        cx_ = x0 + 6 + w + 1
        img[y + 3:y + 15, cx_:cx_ + 5] = hx('63c74d')

def cam_of(sh):
    return sh                      # 샷(eye, target, fov) 그대로; 실제 Cam은 R()이 축척을 곱해 만듦

def oshot(target, yaw, elev, half):
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    fov = 2 * math.degrees(math.atan(half / 300.0))
    return (tuple(np.asarray(target, float) + d * 300.0), tuple(target), fov)

def drift(sh, t, ax=0.25, ay=0.18):
    e, tg, fv = sh
    o = np.array([ax * math.sin(t * 0.9), ay * math.sin(t * 0.67 + 1.0), 0.0])
    return (tuple(np.asarray(e) + o), tuple(np.asarray(tg) + o), fv)

def smooth_cam(sa, sb, k, W=270, H=480):
    """샷 sa → sb (eye, target, fov) 사이를 부드럽게(ease-in-out).
    끝점은 도트 각도(45° 계단)·0.5칸 배율로 맞춘 카메라 그대로, 그 사이는 각도·배율·위치를 연속으로 보간한
    정사영 카메라(스냅 없음)라 각도가 한 프레임에 툭 바뀌거나 배율이 계단처럼 튀지 않음."""
    k = ease(k)
    ca = Cam(sa[0], sa[1], fov=sa[2], W=W, H=H)
    if k <= 0: return ca
    cb = Cam(sb[0], sb[1], fov=sb[2], W=W, H=H)
    if k >= 1: return cb
    if not ca.ortho or not cb.ortho: return cam_blend(sa, sb, k)
    da = ca.eye - ca.target; db = cb.eye - cb.target
    ra = float(np.linalg.norm(da)); rb = float(np.linalg.norm(db))
    ya, ea = math.atan2(da[0], da[2]), math.asin(max(-1.0, min(1.0, da[1] / ra)))
    yb, eb = math.atan2(db[0], db[2]), math.asin(max(-1.0, min(1.0, db[1] / rb)))
    y = ya + ((yb - ya + math.pi) % (2 * math.pi) - math.pi) * k; el = ea + (eb - ea) * k
    d = np.array([math.sin(y) * math.cos(el), math.sin(el), math.cos(y) * math.cos(el)])
    o = ca.ortho * (cb.ortho / ca.ortho) ** k
    tg = ca.target * (1 - k) + cb.target * k; r = ra + (rb - ra) * k
    c = Cam(tg + d * r, tg, ortho=o, W=W, H=H)
    c.off = ca.off * (1 - k) + cb.off * k
    return c

def blend(a, b, k):
    k = ease(k)                    # 부드럽게 시작·끝(ease-in-out)
    return (tuple(lerp(a[0], b[0], k)), tuple(lerp(a[1], b[1], k)), float(lerp(a[2], b[2], k)))

# =====================================================================
# 기계식 스위치(클릭형)
# =====================================================================
ACT = 2.2          # 작동점(접점 닫힘) mm
CLICK_D = 1.7      # 클릭 재킷이 툭 떨어지는 지점
TRAVEL = 4.0
Y_T = 0.3          # 움직이는 잎 혀(tongue) 높이
PIV = (-5.4, -4.4) # 움직이는 잎 고정점

def press_curve(ph, travel):
    """slow=2 사이클: 0~0.5 누름(박 직후 쑥), 0.5~1 뗌. → 눌린 깊이."""
    if ph < 0.5:
        k = min(1.0, ph / 0.32); return travel * (1 - (1 - k) ** 2)
    k = min(1.0, (ph - 0.5) / 0.3); return travel * (1 - k) ** 2

def tongue_x(d):
    legtop = Y_T + ACT - d
    return -3.6 + 0.6 * min(1.0, max(0.0, (Y_T - (legtop - 0.4)) / 0.4))

def jacket_y(d, pressing):
    if pressing: return 1.9 if d < CLICK_D else 1.8 - d
    return 1.8 - d if d > 0.7 else 1.9

def keycap_hollow(ox, ybase, mat='kcap', clip=CLIP, oid=100):
    prof = [(7.8, 0), (9.0, 0), (6.6, 8.4), (0, 8.4), (0, 7.2), (5.74, 7.2), (7.8, 0)]
    prof = [(hw, y + ybase) for (hw, y) in prof]
    return sq_lathe(prof, mat, clip=clip, cap='kcap' if mat == 'kcap' else 'alu', oid=oid).xf(T(ox, 0, 0))

def mech_static(ox, w=30.0, neighbors=True):
    ms = []; cl = CLIP
    x0, x1 = ox - w, ox + w
    # 위 하우징(속 빈 각뿔대) + 아래 하우징
    top = [(6.8, 0), (7.8, 0), (5.5, 7.0), (3.0, 7.0), (3.0, 6.0), (4.6, 6.0), (6.8, 0)]
    bot = [(0, -5.0), (7.0, -5.0), (7.0, 0.0), (6.0, 0.0), (6.0, -4.4), (0, -4.4)]
    xs = [ox] + ([ox - 19.05, ox + 19.05] if neighbors else [])
    for k, x in enumerate(xs):
        ms.append(sq_lathe(top, 'hous', clip=cl, cap='alu', oid=200 + k).xf(T(x, 0, 0)))
        ms.append(sq_lathe(bot, 'hous', clip=cl, cap='alu', oid=210 + k).xf(T(x, 0, 0)))
    # 클릭 재킷이 걸리는 턱(하우징 오른쪽 안벽)
    ms.append(box(2.3, 0.4, 2.0, 'alu', oid=205).xf(T(ox + 5.05, 1.7, -1.2)))
    # 강판(구멍 14mm)
    holes = sorted(xs)
    edges = [x0] + sum([[h - 7.0, h + 7.0] for h in holes], []) + [x1]
    for a, b in zip(edges[0::2], edges[1::2]):
        if b > a: ms.append(box(b - a, 1.5, 14.0, 'steel', clip=cl, cap='steel', oid=220).xf(T((a + b) / 2, -0.75, 0)))
    ms.append(box(x1 - x0, 1.5, 14.0, 'steel', clip=cl, cap='steel', oid=220).xf(T(ox, -0.75, -14.0)))
    ms.append(box(x1 - x0, 1.5, 14.0, 'steel', clip=cl, cap='steel', oid=220).xf(T(ox, -0.75, 14.0)))
    # PCB + 구리선 + 핀 + 납땜
    ms.append(box(x1 - x0, 1.6, 40, 'pcb', clip=cl, cap='green', oid=230).xf(T(ox, -5.8, 0)))
    ms.append(box((ox - 4.0) - x0, 0.06, 0.8, 'copper', oid=231).xf(T((x0 + ox - 4.0) / 2, -4.97, LEAF_Z)))
    for px in (-4.0, -5.4):
        ms.append(cyl(0.5, 0.5, 8, 'alu2', oid=232).xf(T(ox + px, -6.85, LEAF_Z)))
    # 케이스 바닥
    ms.append(box(x1 - x0, 1.4, 40, 'case', clip=cl, cap='cut', oid=240).xf(T(ox, -10.3, 0)))
    for sx in (ox - w * 0.6, ox + w * 0.6):
        ms.append(cyl(1.2, 3.0, 10, 'alu', oid=241).xf(T(sx, -8.1, -6)))
    if neighbors:
        for k, x in enumerate(xs[1:]):
            ms.append(keycap_hollow(x, 4.5, oid=110 + k))
    return ms

def stem_meshes(ox, d, oid=10):
    ms = []; kw = dict(clip=CLIP, cap='blue', oid=oid)
    def B(sx, sy, sz, x, y, z=0.0): return box(sx, sy, sz, 'blue', **kw).xf(T(ox + x, y - d, z))
    ms.append(B(5.2, 3.8, 5.0, 0.0, 3.5))            # 몸통
    ms.append(B(6.8, 0.6, 5.0, 0.0, 5.7))            # 윗 어깨(하우징 천장에 걸림)
    ms.append(B(0.8, 0.2, 5.0, 3.0, 1.7))            # 아래 턱(재킷 받침)
    leg = [(-3.6, -0.4), (-2.6, -0.4), (-2.6, Y_T + ACT), (-3.0, Y_T + ACT), (-3.6, Y_T + ACT - 0.4)]
    ms.append(extrude(leg, LEAF_W, 'blue', oid=oid).xf(T(ox, -d, LEAF_Z)))
    ms.append(cyl(0.9, 2.0, 12, 'blue', y0=-0.4, **kw).xf(T(ox, -d, 0)))   # 아래 기둥(스프링 속)
    ms.append(cyl(2.75, 2.0, 16, 'blue', y0=6.0, **kw).xf(T(ox, -d, 0)))   # 목
    ms.append(B(4.0, 3.8, 1.3, 0.0, 9.7)); ms.append(B(1.3, 3.8, 4.0, 0.0, 9.7))   # 십자
    return ms

def jacket_meshes(ox, yj):
    return [box(0.8, 1.8, 5.6, 'white', oid=12, clip=CLIP, cap='white').xf(T(ox + 3.0, yj + 0.9, 0)),
            box(0.9, 0.4, 2.0, 'white', oid=12).xf(T(ox + 3.85, yj + 0.2, -1.2))]

def leaf_meshes(ox, d):
    tx = tongue_x(d); th = (-3.0 - tx) / (Y_T - PIV[1])
    L1 = [(-4.0, -7.0), (-4.0, -0.4)]
    L2 = [(-5.4, -7.0), (-5.4, -4.4), (-5.4, -2.8), (-4.3, -1.3), (-4.3, -0.9), (-4.6, -0.15), (-4.2, Y_T), (-3.0, Y_T)]
    out = []
    for (x, y) in L2:
        if y > PIV[1] + 1e-6:
            dx, dy = x - PIV[0], y - PIV[1]
            x, y = PIV[0] + dx * math.cos(th) - dy * math.sin(th), PIV[1] + dx * math.sin(th) + dy * math.cos(th)
        out.append((x, y))
    ms = [extrude(strip(L1, 0.35), LEAF_W, 'gold', oid=20).xf(T(ox, 0, LEAF_Z)),
          extrude(strip(out, 0.35), LEAF_W * 0.9, 'gold', oid=21).xf(T(ox, 0, LEAF_Z))]
    return ms, out

def helix(fr, base, top, radius, turns, size=2, ca=None, cb=None, n=140):
    ca = hx('c0cbdc') if ca is None else ca; cb = hx('5a6988') if cb is None else cb
    tt = np.linspace(0, 1, n); ang = tt * 2 * math.pi * turns
    P = np.stack([base[0] + radius * np.cos(ang), base[1] + (top[1] - base[1]) * tt, base[2] + radius * np.sin(ang)], 1)
    front = np.sin(ang) > 0
    for sel, col in ((~front, cb), (front, ca)):
        Q = P[sel]
        # 촘촘히
        if len(Q): points(fr, Q, col, size)
    # 이음새 촘촘히: 선분 보간
    for i in range(n - 1):
        if front[i]: line3(fr, P[i], P[i + 1], ca)

def mech_state(ph):
    d = press_curve(ph, TRAVEL)
    pressing = ph < 0.5
    return d, pressing, jacket_y(d, pressing), d >= ACT - 1e-6

def mech_dyn(ox, ph):
    d, pressing, yj, closed = mech_state(ph)
    ms = stem_meshes(ox, d) + jacket_meshes(ox, yj)
    lm, l2 = leaf_meshes(ox, d)
    ms += lm
    ms.append(keycap_hollow(ox, 4.5 - d, oid=100))
    ms.append(tube(2.75, 2.0, 11.7 - 8.0, 16, 'kcap', y0=8.0 - d, clip=CLIP, cap='kcap', oid=101).xf(T(ox, 0, 0)))
    return ms, d, closed, yj

def mech_overlay(fr, img, ox, ph, cx, d, closed, yj, star=True, ruler=True, show_pulse=True, pulse_len=26.0):
    cam = fr.cam
    helix(fr, (ox, -4.4, 0), (ox, 1.6 - d, 0), 2.2, 6)
    S, _ = cam.proj(np.array([[ox - 4.2, -1.2, LEAF_Z + 1.0], [ox + 3.8, yj, 0.0], [ox, 12.9 - d, 0.0], [ox, 1.6 - d, 2.4], [ox - 4.0, -4.95, LEAF_Z]]))
    # 신호: 접점이 닫혀 있으면 PCB 구리선을 따라 빛 알갱이
    if closed and show_pulse:
        n = 7
        for j in range(n):
            u = ((cx.t * 1.6 + j / n) % 1.0)
            P = np.array([[ox - 4.0 - u * pulse_len, -4.93, LEAF_Z]])
            points(fr, P, hx('fee761'), 3)
    if star:
        b = cx.beat_since; k = b / 0.22
        if ph < 0.5:
            # 누름 박: 접점 번쩍 + 클릭 재킷 번쩍
            if closed: burst(img, S[0][0], S[0][1], k, big=1.0)
            if d >= CLICK_D: burst(img, S[1][0] + 4, S[1][1], k * 1.2, col=hx('ff5a3c'), big=0.7)
        else:
            burst(img, S[3][0], S[3][1], k, col=hx('2ce8f5'), big=0.8)
            if ph < 0.85:
                sx, sy = S[2]
                for o in ((1, 1), (0, 0)):
                    arrow2(img, sx + 22 + o[0], sy + 10 + o[1], sx + 22 + o[0], sy - 8 + o[1], INK if o[0] else WHT, 4, 3)
    if ruler:
        # 오른쪽 눈금자: 0~4mm, 2.2 작동점
        P0 = np.array([[ox + 11.0, 12.9, -9.0], [ox + 11.0, 12.9 - TRAVEL, -9.0], [ox + 11.0, 12.9 - ACT, -9.0], [ox + 11.0, 12.9 - d, -9.0]])
        Rr, _ = cam.proj(P0)
        x = min(262, int(Rr[0][0])); ya, yb = int(Rr[0][1]), int(Rr[1][1])
        img[ya - 1:yb + 2, x - 2:x + 3] = INK; img[ya:yb + 1, x - 1:x + 2] = hx('c0cbdc')
        for mm in range(5):
            yy = int(ya + (yb - ya) * mm / 4); img[yy - 1:yy + 2, x - 1:x + 5] = INK; img[yy, x:x + 4] = hx('c0cbdc')
        ya2 = int(Rr[2][1]); img[ya2 - 1:ya2 + 2, x - 5:x + 7] = INK; img[ya2, x - 4:x + 6] = hx('feae34')
        yd = int(Rr[3][1])
        col = hx('63c74d') if closed else WHT
        for k2 in range(5): img[yd - k2:yd + k2 + 1, x - 4 - k2:x - 3 - k2] = col
        ntext(img, f'{d:.1f}mm', x - 10, yd - 6, col, 12, center=False) if False else ntext(img, f'{d:.1f}', x - 30, yd - 6, col, 12)
        ntext(img, '작동점', x - 44, ya2 - 6, hx('feae34'), 11) if abs(yd - ya2) > 12 else None
    return S

# =====================================================================
# 멤브레인
# =====================================================================
M_NUB = 3.0        # 돌기 바닥이 위 필름에서 떨어진 거리
M_DIP = 0.29       # 위 필름이 구멍 속으로 내려가는 거리(접점끼리 닿음)
M_TRAVEL = M_NUB + M_DIP

def dome_prof(D):
    """고무 돔 단면(반지름, 높이). 위가 D만큼 내려가며 치마 벽이 바깥으로 접힘(툭 무너짐)."""
    c = min(1.0, D / M_TRAVEL)
    b = 1 / (1 + math.exp(-(c - 0.45) * 12))
    top = 5.0 - D; sh = top - 1.2                      # 윗덩어리 아래면(어깨)
    my = 0.5 + (sh - 0.5) * 0.5
    bo = 0.45 * b
    return [(3.5, 0.0), (5.2, 0.0), (5.2, 0.5), (4.5, 0.5), (3.7 + bo, my), (2.8, sh), (2.8, top), (0.0, top),
            (0.0, top - 2.0), (1.0, top - 2.0), (1.0, sh), (1.8, sh), (2.8 + bo, my - 0.15), (3.5, 0.0)]

def film_disc(dip):
    rs = np.linspace(0, 3.4, 10)
    f = lambda r: dip * (1 - min(1, r / 2.6) ** 2) ** 2
    bot = [(r, -0.35 - f(r)) for r in rs]; top = [(r, -f(r)) for r in rs[::-1]]
    return bot + top

def memb_static(ox, w=30.0, neighbors=True):
    ms = []; cl = CLIP; x0, x1 = ox - w, ox + w
    ms.append(box(x1 - x0, 0.8, 12, 'steel', clip=cl, cap='steel', oid=300).xf(T(ox, -1.55, 0)))
    ms.append(box(x1 - x0, 0.35, 12, 'film', clip=cl, cap='film', oid=301).xf(T(ox, -0.975, 0)))
    xs = [ox] + ([ox - 19.05, ox + 19.05] if neighbors else [])
    sp = []; tf = []
    holes = sorted(xs); edges = [x0] + sum([[h - 2.4, h + 2.4] for h in holes], []) + [x1]
    for a, b in zip(edges[0::2], edges[1::2]):
        sp.append(box(b - a, 0.45, 12, 'spcr', clip=cl, cap='spcr', oid=302).xf(T((a + b) / 2, -0.575, 0)))
        tf.append(box(b - a, 0.35, 12, 'film', clip=cl, cap='film', oid=303).xf(T((a + b) / 2, -0.175, 0)))
    for h in holes:
        for zz in (-4.2, 4.2):
            sp.append(box(4.8, 0.45, 3.6, 'spcr', clip=cl, cap='spcr', oid=302).xf(T(h, -0.575, zz)))
            tf.append(box(4.8, 0.35, 3.6, 'film', clip=cl, cap='film', oid=303).xf(T(h, -0.175, zz)))
    ms += sp + tf
    ms.append(cyl(1.8, 0.08, 16, 'alu2', y0=-0.80, clip=cl, cap='alu2', oid=304).xf(T(ox, 0, 0)))
    # 위 틀(가이드 판 + 슬리브)
    edges = [x0] + sum([[h - 2.5, h + 2.5] for h in holes], []) + [x1]
    for a, b in zip(edges[0::2], edges[1::2]):
        ms.append(box(b - a, 1.0, 14.0, 'case', clip=cl, cap='alu', oid=310).xf(T((a + b) / 2, 5.9, 0)))
    
    for k, h in enumerate(holes):
        ms.append(tube(3.3, 2.4, 2.2, 16, 'case', y0=6.4, clip=cl, cap='alu', oid=311).xf(T(h, 0, 0)))
    ms.append(box(x1 - x0, 1.4, 12, 'case', clip=cl, cap='alu', oid=312).xf(T(ox, -4.2, 0)))
    if neighbors:
        for k, x in enumerate([ox - 19.05, ox + 19.05]):
            ms.append(lathe(dome_prof(0.0), 20, 'rub', close=False, clip=cl, cap='rub', oid=320 + k).xf(T(x, 0, 0)))
            ms.append(keycap_hollow(x, 10.0, mat='kcap', oid=330 + k))
            ms.append(cyl(2.2, 17.2 - 5.0, 14, 'kcap', y0=5.0, clip=cl, cap='kcap', oid=330 + k).xf(T(x, 0, 0)))
    return ms

def memb_state(ph):
    D = press_curve(ph, M_TRAVEL)
    return D, max(0.0, D - M_NUB), D >= M_TRAVEL - 1e-6

def memb_dyn(ox, ph, oy=0.0):
    D, dip, closed = memb_state(ph)
    ms = [lathe(film_disc(dip), 16, 'film', close=False, clip=CLIP, cap='film', oid=303).xf(T(ox, 0, 0)),
          cyl(1.8, 0.08, 16, 'alu2', y0=-0.43 - dip, clip=CLIP, cap='alu2', oid=305).xf(T(ox, 0, 0)),
          lathe(dome_prof(D), 24, 'rub', close=False, clip=CLIP, cap='rub', oid=350).xf(T(ox, 0, 0)),
          keycap_hollow(ox, 10.0 - D, mat='kcap', oid=360),
          cyl(2.2, 17.2 - 5.0, 14, 'kcap', y0=5.0 - D, clip=CLIP, cap='kcap', oid=360).xf(T(ox, 0, 0))]
    if oy: ms = [m.xf(T(0, oy, 0)) for m in ms]
    return ms, D, closed

def memb_overlay(fr, img, ox, ph, cx, D, closed, star=True, oy=0.0):
    cam = fr.cam
    S, _ = cam.proj(np.array([[ox, -0.6 + oy, 0.0], [ox, 18.0 - D + oy, 0.0], [ox + 4.4, 1.2 + oy, 0.0]]))
    if closed:
        n = 7
        for j in range(n):
            u = ((cx.t * 1.6 + j / n) % 1.0)
            points(fr, np.array([[ox - 1.8 - u * 9.0, -0.76 + oy, 0.0]]), hx('fee761'), 3, depth=False)
    if star:
        k = cx.beat_since / 0.22
        if ph < 0.5:
            if closed: burst(img, S[0][0], S[0][1], k)
            else: burst(img, S[2][0], S[2][1], k, col=hx('2ce8f5'), big=0.6)
        else:
            burst(img, S[2][0], S[2][1], k, col=hx('2ce8f5'), big=0.7)
            if ph < 0.85:
                sx, sy = S[1]
                for o in ((1, 1), (0, 0)):
                    arrow2(img, sx + 22 + o[0], sy + 12 + o[1], sx + 22 + o[0], sy - 6 + o[1], INK if o[0] else WHT, 4, 3)
    return S

# =====================================================================
# 배경
# =====================================================================
def backdrop(ox=0.0):
    return [box(400, 200, 1.0, 'wall2', pattern=wall_grid, outline=False, oid=990).xf(T(ox, 10, -40)),
            box(400, 1.0, 120, 'wood', pattern=wood_planks, outline=False, oid=991).xf(T(ox, -11.5, 10))]

BOTH_OY = -4.6
_static = {}
def static(key):
    if key not in _static:
        if key == 'mech': _static[key] = backdrop() + mech_static(0.0)
        elif key == 'memb': _static[key] = backdrop() + memb_static(0.0)
        elif key == 'both': _static[key] = backdrop() + mech_static(-11.2, 10.4, False) + [m.xf(T(0, BOTH_OY, 0)) for m in memb_static(11.2, 10.4, False)]
        elif key == 'kbd': _static[key] = kbd_static()
        elif key == 'matrix': _static[key] = matrix_static()
    return _static[key]

WS = 0.25   # 렌더 축척: pix3d 외곽선 깊이 기준(0.12/0.45)이 mm에선 너무 촘촘해 1/4로 줄여 그림

class ScaledCam:
    """mm 좌표를 받아 축척된 카메라로 투영(덧그림용)."""
    def __init__(self, cam, f): self.c = cam; self.f = f; self.W = cam.W; self.H = cam.H
    def proj(self, P): return self.c.proj(np.asarray(P, float) * self.f)

def _scale(m, f):
    m2 = m.xf(Sc(f))
    if m.pattern is not None:
        p = m.pattern; m2.pattern = lambda Pw, p=p: p(Pw / f)
    return m2

def R(ms, shot):
    f = WS
    if shot[0] == 'smooth':        # ('smooth', 샷A, 샷B, k): 두 샷 사이 연속 이동
        sc = lambda sh: (np.asarray(sh[0], float) * f, np.asarray(sh[1], float) * f, sh[2])
        cam = smooth_cam(sc(shot[1]), sc(shot[2]), shot[3])
    else:
        cam = Cam(np.asarray(shot[0], float) * f, np.asarray(shot[1], float) * f, fov=shot[2])
    fr = render([_scale(m, f) for m in ms if m is not None], cam, M, bg=BG)
    fr.cam = ScaledCam(cam, f)
    return fr

# =====================================================================
# 실제 속도: 키보드 일부(QWERTY)
# =====================================================================
PITCH = 19.05
KROWS = ['QWERTYU', 'ASDFGHJ', 'ZXCVBNM']
KEYS = [(ch, (c - 3 + 0.25 * r) * PITCH, (r - 1.5) * PITCH) for r, row in enumerate(KROWS) for c, ch in enumerate(row)]
KEYS.append((' ', 0.5 * PITCH, 1.5 * PITCH))   # 스페이스바(넓게)

def kbd_static():
    ms = [box(400, 1.0, 400, 'wood', pattern=wood_planks, outline=False, oid=991).xf(T(0, -12.5, 0))]
    ms.append(box(170, 8, 100, 'case', oid=400).xf(T(10, -8, 5)))
    ms.append(box(166, 1.5, 96, 'steel', oid=401).xf(T(10, -0.75, 5)))
    for (ch, x, z) in KEYS:
        wdt = 6 if ch == ' ' else 1
        ms.append(box(14 if ch != ' ' else 14, 6.5, 14, 'hous', oid=402).xf(T(x, 3.2, z)))
    return ms

def kbd_keys(active):
    """active: {key index: depth}"""
    ms = []
    for i, (ch, x, z) in enumerate(KEYS):
        d = active.get(i, 0.0)
        yb = 6.6 - d
        if ch == ' ':
            prof = [(0, 0), (9.0, 0), (7.0, 7.0), (0, 7.0)]
            m = sq_lathe([(hw, y + yb) for hw, y in prof], 'kcap', oid=500 + i).xf(chain(T(x, 0, z), Sc(6.2, 1, 1)))
            ms.append(m); continue
        mat = 'kcap'
        prof = [(0, 0), (9.0, 0), (6.6, 8.0), (0, 8.0)]
        m = sq_lathe([(hw, y + yb) for hw, y in prof], mat, oid=500 + i, pattern=legend_pat(ch, x, z, yb + 8.0)).xf(T(x, 0, z))
        ms.append(m)
    return ms

_VIS = []
def visible_keys():
    """실제 속도 화면에 다 보이는 키 번호(카메라 기준으로 한 번 계산)."""
    if not _VIS:
        sh = SHOT['kbd']
        cam = Cam(np.asarray(sh[0]) * WS, np.asarray(sh[1]) * WS, fov=sh[2])
        for i, (ch, x, z) in enumerate(KEYS):
            if ch == ' ': continue
            S, _ = cam.proj(np.array([[x * WS, 14.6 * WS, z * WS]]))
            if 24 < S[0][0] < 246 and 178 < S[0][1] < 390: _VIS.append(i)
    return _VIS

def real_active(cx):
    """빠른 타이핑: 한 사이클(=실제 한 타 0.12초)마다 키 하나."""
    act = {}; n = int(math.floor(cx.mt)); ph = cx.ph; vis = visible_keys()
    for back, phk in ((0, ph), (1, ph + 1.0)):
        idx = vis[int(hash01(n - back, 7) * len(vis)) % len(vis)]
        if phk < 0.3: d = 4.0 * math.sin(math.pi / 2 * phk / 0.3)
        elif phk < 1.1: d = 4.0 * (1 - (phk - 0.3) / 0.8) ** 1.5
        else: d = 0.0
        act[idx] = max(act.get(idx, 0.0), d)
    return act, n

# =====================================================================
# 키 매트릭스
# =====================================================================
MGRID = ['TYPE', 'OHBA', 'SDFG', 'ZXC_']
MP = 19.05
def mpos(r, c): return ((c - 1.5) * MP, (r - 1.5) * MP)
CHIP = (0.0, 52.0)
TYPED_M = 'TYPE TO THE BEAT'

def matrix_static():
    ms = [box(400, 1.0, 400, 'wood', pattern=wood_planks, outline=False, oid=991).xf(T(0, -12, 0))]
    ms.append(box(104, 1.6, 120, 'pcb', oid=600).xf(T(0, -0.8, 12)))
    for r in range(4):
        x, z = mpos(r, 0)
        ms.append(box(4 * MP + 8, 0.08, 0.9, 'copper', oid=601).xf(T(-4, 0.04, z + 8.0)))
        ms.append(box(0.9, 0.08, CHIP[1] - (z + 8.0), 'copper', oid=601).xf(T(-44.0 - r * 2.2, 0.04, (z + 8.0 + CHIP[1]) / 2)))
        ms.append(box(44.0 + r * 2.2 - 8.5, 0.08, 0.9, 'copper', oid=601).xf(T((-44.0 - r * 2.2 - 8.5) / 2, 0.04, CHIP[1] - 4 + r * 2.2)))
    for c in range(4):
        x, z = mpos(0, c)
        ms.append(box(0.9, 0.08, CHIP[1] - 8 - (z - 4), 'copper', oid=601).xf(T(x + 8.0, 0.04, (z - 4 + CHIP[1] - 8) / 2)))
    for r in range(4):
        for c in range(4):
            x, z = mpos(r, c)
            ms.append(box(14, 5.0, 14, 'hous', oid=610).xf(T(x, 2.5, z)))
            ms.append(box(1.2, 0.8, 3.0, 'black', oid=611).xf(T(x + 5.5, 0.4, z + 8.0)))   # 다이오드
            ms.append(box(1.25, 0.82, 0.6, 'alu2', oid=612).xf(T(x + 5.5, 0.41, z + 9.1)))
    ms.append(box(14, 1.6, 14, 'black', oid=620).xf(T(CHIP[0], 0.8, CHIP[1])))
    for k in range(6):
        for s in (-1, 1):
            ms.append(box(1.6, 0.4, 0.5, 'alu2', oid=621).xf(T(CHIP[0] + s * 7.6, 0.2, CHIP[1] - 5 + k * 2)))
            ms.append(box(0.5, 0.4, 1.6, 'alu2', oid=621).xf(T(CHIP[0] - 5 + k * 2, 0.2, CHIP[1] + s * 7.6)))
    return ms

def matrix_state(cx):
    b = cx.beat; u = cx.u
    k = int(u / b); f = u / b - k
    ch = TYPED_M[min(k, len(TYPED_M) - 1)]
    key = '_' if ch == ' ' else ch
    rr = cc = 0
    for r, row in enumerate(MGRID):
        if key in row: rr, cc = r, row.index(key)
    if f < 0.08: d = 3.0 * f / 0.08
    elif f < 0.75: d = 3.0
    else: d = 3.0 * max(0.0, 1 - (f - 0.75) / 0.15)
    scan = (f * 2) % 1.0; row_on = int(scan * 4)
    return k, f, rr, cc, d, row_on, ch

# =====================================================================
# 카메라
# =====================================================================
SHOT = {
    'kbd': oshot((8.37, 5.8, 5.63), -45, 30, 80),
    'mech': oshot((0.0, 9.2, 0.0), 0, 14.4775, 20.9),
    'mech_ct': oshot((-4.0, -0.9, 0.0), 0, 14.4775, 10.5),
    'mech_ck': oshot((4.0, 1.1, 0.0), 0, 14.4775, 13.0),
    'memb': oshot((0.0, 9.1, 0.0), 0, 14.4775, 17.0),
    'memb_ct': oshot((-1.6, -0.45, 0.0), 0, 0, 4.2),
    'matrix': oshot((-6.0, 3.9, -4.25), 0, 30, 78),
    'both': oshot((0.0, 9.0, 0.0), 0, 14.4775, 36.0),
}

def cam_for(cx):
    sid = cx.seg['id']; u = cx.u; b = cx.beat; t = cx.t
    if sid == 'real':
        return cam_of(drift(SHOT['kbd'], t, 1.2, 0.8))
    if sid == 'mech':
        if u < 2 * b: return ('smooth', drift(SHOT['kbd'], t, 1.2, 0.8), drift(SHOT['mech'], t), u / (2 * b))   # 2박(1.3초) 동안 미끄러지듯(각도도 연속으로)
        return cam_of(drift(SHOT['mech'], t))
    if sid == 'memb':
        return cam_of(drift(SHOT['memb'], t))
    if sid == 'matrix':
        return cam_of(drift(SHOT['matrix'], t, 1.0, 0.6))
    return cam_of(drift(SHOT['both'], t, 0.3, 0.2))

def mag_window(cx, b0, b1):
    """확대경이 열려 있는 정도 0~1(구간 시작에서 0.25박 동안 커지고 끝에서 줄어듦)."""
    u = cx.u / cx.beat
    if not (b0 <= u < b1): return 0.0
    return min(1.0, (u - b0) / 0.25, (b1 - u) / 0.2)

# =====================================================================
# 그리기
# =====================================================================
def typed_text(word, n):
    return word[:max(0, min(len(word), n))]

def draw3(cx):
    sid = cx.seg['id']; cam = cam_for(cx); ph = cx.ph
    if sid == 'real':
        act, n = real_active(cx)
        fr = R(static('kbd') + kbd_keys(act), cam); img = fr.col
        # 눌린 키 위 별
        vis = visible_keys(); idx = vis[int(hash01(n, 7) * len(vis)) % len(vis)]
        ch, x, z = KEYS[idx]
        S, _ = fr.cam.proj(np.array([[x, 14.6 - act.get(idx, 0.0), z]]))
        burst(img, S[0][0], S[0][1], cx.ph / 0.7, big=0.9)
        word = 'HELLO WORLD TYPING FAST '
        screen_box(img, ''.join(word[j % len(word)] for j in range(n + 1)), cx.t)
        return img
    if sid == 'mech':
        ms, d, closed, yj = mech_dyn(0.0, ph)
        allm = static('mech') + ms
        fr = R(allm, cam); img = fr.col
        S = mech_overlay(fr, img, 0.0, ph, cx, d, closed, yj, ruler=not (8 <= cx.u / cx.beat < 12))
        cx.tag_xy = (8, 165)
        for (b0, b1, key, src, side, lab_) in ((4, 8, 'mech_ct', 0, 'L', '금속 접점'), (8, 12, 'mech_ck', 1, 'R', '클릭 재킷')):
            k = mag_window(cx, b0, b1)
            if k <= 0: continue
            cam2 = cam_of(SHOT[key]); fr2 = R(allm, cam2)
            S2 = mech_overlay(fr2, fr2.col, 0.0, ph, cx, d, closed, yj, ruler=False)
            if key == 'mech_ck':
                Q, _ = fr2.cam.proj(np.array([[5.0, 2.2, -1.2], [4.9, yj + 2.4, 0.0], [4.9, yj + 0.7, 0.0]]))
                ntext(fr2.col, '걸림 턱', Q[0][0] + 6, Q[0][1] + 8, hx('ffffff'), 11, center=True)
                if ph < 0.5 and d >= CLICK_D and cx.beat_since < 0.3:
                    for o in ((1, 1), (0, 0)):
                        arrow2(fr2.col, Q[1][0] + o[0], Q[1][1] + o[1], Q[2][0] + o[0], Q[2][1] + o[1], INK if o[0] else hx('ff5a3c'), 5, 3)
            if key == 'mech_ct': lab_ = '접점: 닿음!' if closed else '접점: 떨어짐'
            elif ph < 0.5 and d >= CLICK_D: lab_ = '딸깍!'
            mcx = 70 if side == 'L' else 200; r = int(56 * k)
            if r > 4:
                magnifier(img, fr2.col, mcx, MAG_Y, r, src_xy=S[src] if k >= 1 else None)
                if k >= 1: ntext(img, lab_, mcx, MAG_Y + r + 6, hx('fee761'), 12, center=True)
            cx.tag_xy = (200, 380) if side == 'L' else (8, 380)
        n = cx.cyc + (1 if (ph >= 0.5 or closed) else 0)
        screen_box(img, typed_text('MECHANICAL', n), cx.t)
        return img
    if sid == 'memb':
        ms, D, closed = memb_dyn(0.0, ph)
        allm = static('memb') + ms
        fr = R(allm, cam); img = fr.col
        S = memb_overlay(fr, img, 0.0, ph, cx, D, closed)
        cx.tag_xy = (8, 165)
        k = mag_window(cx, 4, 12)
        if k > 0:
            cam2 = cam_of(SHOT['memb_ct']); fr2 = R(allm, cam2)
            memb_overlay(fr2, fr2.col, 0.0, ph, cx, D, closed)
            r = int(58 * k)
            if r > 4:
                magnifier(img, fr2.col, 200, MAG_Y, r, src_xy=S[0] if k >= 1 else None)
            if k >= 1:
                ntext(img, '접점: 닿음!' if closed else '접점: 떨어짐', 200, MAG_Y + 64, hx('fee761') if closed else hx('c0cbdc'), 12, center=True)
                for j, (nm, col) in enumerate((('위 필름', hx('86c8f0')), ('스페이서', hx('e4a672')), ('아래 필름', hx('86c8f0')))):
                    ntext(img, nm, 92, MAG_Y - 20 + j * 16, col, 11)
            cx.tag_xy = (8, 380)
        n = cx.cyc + (1 if (ph >= 0.5 or closed) else 0)
        screen_box(img, typed_text('MEMBRANE', n), cx.t)
        return img
    if sid == 'matrix':
        return draw_matrix(cx, cam)
    # both: 기계식은 짝수 박, 멤브레인은 홀수 박
    phm = ph; phb = (ph + 0.5) % 1.0
    ms1, d, closed1, yj = mech_dyn(-11.2, phm)
    ms2, D, closed2 = memb_dyn(11.2, phb, BOTH_OY)
    fr = R(static('both') + ms1 + ms2, cam); img = fr.col
    mech_overlay(fr, img, -11.2, phm, cx, d, closed1, yj, star=phm < 0.5, ruler=False, pulse_len=6.0)
    memb_overlay(fr, img, 11.2, phb, cx, D, closed2, star=phb < 0.5, oy=BOTH_OY)
    ntext(img, '기계식', 72, 388, hx('86c8f0'), 13, center=True); ntext(img, '멤브레인', 200, 388, hx('63c74d'), 13, center=True)
    nb = 2 * cx.cyc + (1 if (phm >= 0.5 or closed1) else 0) + (1 if (phm >= 0.5 and closed2) else 0)
    screen_box(img, typed_text('CLICK OR NOT?', 6 + nb), cx.t)
    cx.tag_xy = None
    return img

def draw_matrix(cx, cam):
    k, f, rr, cc, d, row_on, ch = matrix_state(cx)
    ms = list(static('matrix'))
    for r in range(4):
        for c in range(4):
            x, z = mpos(r, c); dd = d if (r == rr and c == cc) else 0.0
            ms.append(box(4.0, 3.4, 1.3, 'blue', oid=630).xf(T(x, 6.7 - dd, z)))
            ms.append(box(1.3, 3.4, 4.0, 'blue', oid=630).xf(T(x, 6.7 - dd, z)))
    fr = R(ms, cam); img = fr.col
    def P(x, z, y=0.1): return fr.cam.proj(np.array([[x, y, z]]))[0][0]
    # 가로줄(행) 스캔: 켜진 줄은 주황
    for r in range(4):
        x, z = mpos(r, 0); on = r == row_on
        a = P(-44.0 - r * 2.2, z + 8.0); b2 = P(4 * MP / 2 + 4 - 4, z + 8.0)
        if on:
            for o in (-1, 0, 1):
                line2(img, a[0], a[1] + o, b2[0], b2[1] + o, hx('f77622') if o else hx('feae34'))
            c0 = P(-44.0 - r * 2.2, CHIP[1] - 4 + r * 2.2)
            for o in (-1, 0, 1): line2(img, a[0] + o, a[1], c0[0] + o, c0[1], hx('f77622') if o else hx('feae34'))
            # 흐르는 알갱이
            for j in range(4):
                uu = (f * 8 + j / 4) % 1.0
                q = a + (b2 - a) * uu; img[int(q[1]) - 1:int(q[1]) + 2, int(q[0]) - 1:int(q[0]) + 2] = WHT
    pressed = d > 2.0
    hit = pressed and row_on == rr
    for c in range(4):
        x, z = mpos(0, c)
        if hit and c == cc:
            a = P(x + 8.0, z - 4); b2 = P(x + 8.0, CHIP[1] - 8)
            for o in (-1, 0, 1): line2(img, a[0] + o, a[1], b2[0] + o, b2[1], hx('63c74d') if o else hx('fee761'))
            for j in range(3):
                uu = (f * 10 + j / 3) % 1.0; q = a + (b2 - a) * uu
                img[int(q[1]) - 1:int(q[1]) + 2, int(q[0]) - 1:int(q[0]) + 2] = WHT
    # 칩 위 글자
    cxp = P(CHIP[0], CHIP[1], 1.7)
    ntext(img, '칩', cxp[0] - 5, cxp[1] - 7, hx('c0cbdc'), 10)
    # 키 이름표
    for r in range(4):
        for c in range(4):
            x, z = mpos(r, c); q = P(x, z + 5.5, 5.0)
            lab_ = MGRID[r][c]; lab_ = '␣' if lab_ == '_' else lab_
            on = (r == rr and c == cc and pressed)
            ntext(img, 'SP' if lab_ == '␣' else lab_, q[0], q[1] - 6, hx('fee761') if on else hx('ffffff'), 12, center=True)
    # 박: 눌린 키 별, 잡힌 순간 초록 별
    xk, zk = mpos(rr, cc); qk = P(xk, zk, 8.0)
    burst(img, qk[0], qk[1], cx.beat_since / 0.22)
    if hit:
        burst(img, qk[0], qk[1], ((f * 2) % 1.0 * 4 - rr) * 1.5, col=hx('63c74d'), big=1.3)
    # 줄 번호
    for r in range(4):
        x, z = mpos(r, 0); a = P(-48.0 - r * 2.2, z + 8.0)
        ntext(img, f'{r + 1}', max(2, a[0] - 10), a[1] - 6, hx('feae34') if r == row_on else hx('8b9bb4'), 11)
    # 화면: 잡힌 글자까지
    typed = TYPED_M[:k] + (ch if (pressed and row_on >= rr) or f > 0.5 else '')
    screen_box(img, typed, cx.t)
    cx.tag_xy = (8, 380)
    return img
