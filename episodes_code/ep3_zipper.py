"""지퍼 편(2세대, 3D 도트). 단위 1 = 1mm. 세로로 매단 지퍼(y = 지퍼 길이 방향, 위가 +y, x = 폭, z = 앞).
실제 비율 근거
  #5 지퍼: 맞물린 이빨 줄(체인) 폭 5.5~7.0mm 등급(YKK 카탈로그, JIS 'Medium') → 6.0mm로 그림.
  이빨(금속, 황동): 한 줄 간격 3.0mm, 두 줄이 엇갈려 1.5mm마다 하나씩 맞물림(그림 가정).
  이빨마다 위(+y)에 혹(돌기), 아래(-y)에 오목한 홈. 혹이 반대쪽 '위 이빨' 홈에 들어가 물림(Sundback 1917 특허 1,219,881).
  슬라이더: Y자 통로(위 두 갈래 → 아래 한 줄), 가운데 쐐기(다이아몬드), 앞판·뒷판 사이 틈 2.8mm.
  위 멈춤쇠 2개, 아래 멈춤쇠 1개(Wikipedia Zipper).
속도: 슬라이더를 1초에 25cm 끈다고 가정 → 1.5mm마다 한 번 물림 = 0.006초.
노래: beats/s-zipper 78bpm 13마디(40초). 한 사이클 = 한 마디(4박) = 이빨 4번 물림 → 실제 0.024초 → 1/128 속도."""
import numpy as np, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import *
from PIL import Image, ImageDraw, ImageFont

ENGINE3 = True
SCENE_Y = 120
NEXT_TEXT = '다음 원리: 펌프 한 번에 비누가 나오는 원리'
BPM = 78.0                      # 노래 beats/s-zipper
BEAT = 60 / BPM
V_PULL = 250.0                  # mm/s (가정)
LOCK_MM = 1.5                   # 물림 한 번에 슬라이더가 가는 거리
REAL_PERIOD = 4 * LOCK_MM / V_PULL   # 한 사이클(물림 4번) 실제 0.024초
CYCLE_BEATS = 4

_LZ, _LS = 45.0, 15.0
TRAV = ((_LZ + 1.6 + 1.2 - _LS) - (-1.0)) / V_PULL     # 끝까지 올리는 실제 시간(약 0.135초)
NLK = int(round(TRAV * V_PULL / LOCK_MM))               # 그동안 물리는 횟수
PH_T = TRAV / (CYCLE_BEATS * BEAT)
def rasp(p0, g=0.3): return [(p0 + 0.004 + k * PH_T / NLK, 'tick', g) for k in range(NLK)]
TC = {'tooth': (200, 140, 30), 'slider': (60, 120, 200), 'nib': (200, 160, 20), 'wedge': (200, 60, 50),
      'stop': (110, 90, 200), 'jam': (200, 50, 60), 'hist': (60, 150, 90)}
RASP = [(0.0, 'whoosh', 0.5)] + rasp(0.0, 0.32)
SEGMENTS = [
    dict(id='real', bars=1, label='실제 속도', sub='#5 금속 지퍼 · 폭 6mm',
         caps=[(0, '지퍼는 어떻게', '맞물릴까?', 'How do zipper teeth lock?')]),
    dict(id='tooth', bars=2, label='확대 · 이빨 1개', sub='황동 이빨 · 3mm 간격',
         caps=[(0, '테이프 2줄에', '이빨이 엇갈려 박힘', 'Two tapes, staggered teeth'),
               (4, '이빨마다 위엔 혹', '아래엔 오목한 홈', 'Bump on top, hollow below')],
         tags=[(0, 4, '테이프 + 이빨|TAPE + TEETH', TC['tooth']), (4, 8, '혹 + 홈|BUMP + HOLLOW', TC['nib'])]),
    dict(id='slider', bars=2, slow=1, sub='슬라이더 앞판을 잘라낸 그림',
         caps=[(0, 'Y자 통로가', '두 줄을 비스듬히', 'The Y-channel angles both rows in'),
               (4, '박마다 하나씩', '딱! 딱! 맞물림', 'One tooth locks per beat')],
         tags=[(0, 4, 'Y자 통로|Y-CHANNEL', TC['slider']), (4, 8, '#5 = 폭 약 6mm|CHAIN 6 MM', TC['slider'])]),
    dict(id='nest', bars=2, slow=1, sub='맞물리는 곳 크게',
         caps=[(0, '혹이 윗 이빨의', '홈 속으로 쏙!', 'Each bump nests in the hollow above'),
               (4, '곧게 펴지면', '옆으로 안 빠진다', 'Straightened, it cannot slip out')],
         tags=[(0, 4, '혹 → 홈|BUMP INTO HOLLOW', TC['nib']), (4, 8, '잠김|LOCKED', TC['tooth'])]),
    dict(id='twist', bars=1, label='반전', sub='양옆으로 잡아당기면?',
         caps=[(0, '옆으로 당기면', '절대 안 열린다', 'Pulling sideways will not open it'),
               (2, '여는 건 딱 하나', '슬라이더 쐐기', 'Only the wedge opens it')],
         tags=[(0, 2, '버팀|HOLDS', TC['jam']), (2, 4, '쐐기|WEDGE', TC['wedge'])]),
    dict(id='open', bars=1, slow=1, sub='슬라이더를 내리면',
         caps=[(0, '내리면 쐐기가', '이빨을 쪼갠다', 'Pull down: the wedge pries them apart')],
         tags=[(0, 4, '쐐기(다이아몬드)|WEDGE', TC['wedge'])]),
    dict(id='stops', bars=1, label='실제 속도', sub='끝까지 올리고 내리면',
         caps=[(0, '위엔 멈춤쇠 2개', '아래엔 1개', '2 top stops, 1 bottom stop')],
         tags=[(0, 2, '위 멈춤쇠|TOP STOPS', TC['stop']), (2, 4, '아래 멈춤쇠|BOTTOM STOP', TC['stop'])]),
    dict(id='jam', bars=1, slow=1, sub='고장 원인 1위',
         caps=[(0, '슬라이더가 벌어지면', '덜 눌려서 쩍!', 'A worn slider cannot press them'),
               (2, '고장 원인 1위', '닳은 슬라이더', '#1 failure: a worn slider')],
         tags=[(0, 4, '벌어진 슬라이더|WORN SLIDER', TC['jam'])]),
    dict(id='hist', bars=1, label='1917 → 지금', sub='선드백 특허 1,219,881',
         caps=[(0, '1917년 선드백 특허', '지금도 같은 원리', "Sundback's 1917 patent, same idea"),
               (2, 'YKK는 1초에', '지퍼 약 222개', 'YKK: ~222 zippers a second')],
         tags=[(0, 4, 'YKK 7,000,000,000개/년|7 BILLION A YEAR', TC['hist'])]),
    dict(id='end', bars=1, label='지퍼', sub='혹 + 홈 + Y자 통로'),
]
SFX = {
    'real': RASP + [(0.25, 'click', 0.45), (0.5, 'whoosh', 0.45)] + rasp(0.5, 0.28) + [(0.75, 'click', 0.4)],
    'tooth': [(0.0, 'tick', 0.7), (0.25, 'tick', 0.6), (0.5, 'whoosh', 0.35), (0.75, 'tick', 0.6)],
    'slider': [(0.0, 'click', 0.8), (0.25, 'click', 0.7), (0.5, 'click', 0.8), (0.75, 'click', 0.7)],
    'nest': [(0.0, 'clunk', 0.45), (0.25, 'click', 0.8), (0.5, 'clunk', 0.45), (0.75, 'click', 0.8)],
    'twist': [(0.0, 'buzz', 0.5), (0.25, 'buzz', 0.4), (0.5, 'hit', 0.6), (0.75, 'click', 0.5)],
    'open': [(0.0, 'click', 0.6), (0.25, 'hiss', 0.5), (0.5, 'click', 0.6), (0.75, 'hiss', 0.5)],
    'stops': [(0.0, 'whoosh', 0.4)] + rasp(0.0) + [(PH_T + 0.002, 'clunk', 0.9), (0.5, 'whoosh', 0.4)] + rasp(0.5) + [(0.5 + PH_T + 0.002, 'clunk', 0.9)],
    'jam': [(0.0, 'click', 0.6), (0.25, 'buzz', 0.45), (0.5, 'click', 0.6), (0.75, 'hit', 0.55)],
    'hist': RASP + [(0.25, 'tick', 0.6), (0.5, 'whoosh', 0.45)] + rasp(0.5, 0.28) + [(0.75, 'tick', 0.6)],
    'end': [(0.0, 'tick', 0.4), (0.5, 'tick', 0.3)],
}

# =====================================================================
# 재료
# =====================================================================
M = dict(MATS)
M.update({
    'brassA': ramp('3e2731', '8a5a14', 'd08e3a', 'f0b450', 'fedc7a', 'fffbe0'),
    'brassB': ramp('2e1c10', '7a4a18', 'b87a30', 'e0a244', 'f6cc66', 'fff4c0'),
    'nib':   ramp('733e39', 'be4a2f', 'f77622', 'feae34', 'fee761', 'ffffff'),
    'glow':  ramp('8a5a14', 'c08a24', 'feae34', 'fee761', 'fff4b0', 'ffffff'),
    'tapeL': ramp('3e1020', '68242c', 'a22633', 'c83440', 'e8505a', 'f6757a'),
    'tapeR': ramp('3a1020', '602030', '962436', 'bc3040', 'de4a56', 'f06a74'),
    'sld':   ramp('262b44', '3a4466', '8b9bb4', 'a8b4c8', 'c0cbdc', 'ffffff'),
    'sldc':  ramp('181c2c', '2a3048', '4a5470', '5a6988', '6c7c9c', '8b9bb4'),
    'wedge': ramp('3e0a10', '7a1420', 'a22633', 'e43b44', 'f6757a', 'ffd0d0'),
    'worn':  ramp('2a0a10', '502028', '7a3a40', 'a05a5a', 'c88080', 'f0c0c0'),
    'stopm': ramp('16181f', '262a34', '3c4250', '5c6474', '8a93a6', 'e2e8f2'),
    'fab':   ramp('0e1226', '161c36', '222c50', '2a365e', '34426e', '3e4e7e'),
})
M['_shiny'] = set(MATS['_shiny']) | {'brassA', 'brassB', 'sld', 'glow', 'stopm'}

# =====================================================================
# 치수(mm)
# =====================================================================
PITCH = 3.0; HALF = 1.5
XB = -2.2                        # 왼쪽 이빨이 테이프 심(구슬)에 물린 x
LZ = 45.0                        # 지퍼 이빨 길이(그림, 파우치 지퍼)
TANA, BEND, SPMAX = 0.30, 2.0, 12.0
LS, YM = 15.0, 4.5               # 슬라이더 길이, 맞물림 점(아래 끝에서)
YTOP_STOP = LZ + 1.6             # 위 멈춤쇠
YS_TOP = YTOP_STOP + 1.2 - LS    # 다 올린 슬라이더 아래 끝
YS_BOT = -1.0                    # 다 내린 슬라이더 아래 끝(아래 멈춤쇠 위)

def spread(d):
    """맞물림 점에서 d만큼 위에서 한 줄이 벌어진 거리와 기울기."""
    if d <= 0: return 0.0, 0.0
    if d < BEND: sp = TANA * d * d / (2 * BEND); sl = TANA * d / BEND
    else: sp = TANA * (d - BEND / 2); sl = TANA
    th = math.tanh(sp / SPMAX)
    return SPMAX * th, sl * (1 - th * th)

def eo(f, p=2.2):
    f = min(1.0, max(0.0, f)); return 1 - (1 - f) ** p

# ---------- 이빨 ----------
def _tooth_poly():
    head = [(-1.3, -0.7), (-0.45, -0.7), (-0.45, -0.32), (0.45, -0.32), (0.45, -0.7), (0.95, -0.7), (1.13, -0.62), (1.24, -0.42),
            (1.27, -0.15), (1.27, 0.15), (1.24, 0.42), (1.13, 0.62), (0.95, 0.7), (-1.3, 0.7)]
    leg = [(-3.0, -1.3), (-1.2, -1.3), (-1.2, 1.3), (-3.0, 1.3)]
    return head, leg
_TB = {}
def tooth_base(side, hl=False):
    """side -1 왼쪽, +1 오른쪽. (몸통 메쉬들, 혹 메쉬). 오른쪽은 좌우 거울 + 조금 얇게(외곽선 갈라짐)."""
    key = (side, hl)
    if key in _TB: return _TB[key]
    head, leg = _tooth_poly()
    th_h, th_l = (2.0, 2.6) if side < 0 else (1.72, 2.36)
    mat = 'brassA' if side < 0 else 'brassB'
    if hl: mat = 'glow'
    nib = [(-0.42, 0.7), (0.42, 0.7), (0.42, 1.02), (-0.42, 1.02)]
    crimp = [(-2.75, -1.3), (-2.35, -1.3), (-2.35, 1.3), (-2.75, 1.3)]
    if side > 0:
        mir = lambda P: [(-x, y) for (x, y) in P][::-1]
        head, leg, nib, crimp = mir(head), mir(leg), mir(nib), mir(crimp)
    lt = (th_l - 0.56) / 2       # 다리 = 두 갈래(가운데 틈에 테이프가 물림)
    ms = [extrude(head, th_h, mat),
          extrude(leg, lt, mat).xf(T(0, 0, 0.28 + lt / 2)), extrude(leg, lt, mat).xf(T(0, 0, -0.28 - lt / 2))]
    cm = extrude(crimp, lt + 0.06, 'brassB' if side < 0 else 'brassA').xf(T(0, 0, 0.28 + lt / 2 + 0.03))
    ms.append(cm)
    nm = extrude(nib, th_h * 0.7, 'nib' if hl else mat)
    _TB[key] = (ms, nm)
    return _TB[key]

def tooth_pose(side, y, ys, jam=0.0, pull=0.0):
    d = y - (ys + YM)
    sp, sl = spread(d)
    if jam > 0:
        d2 = (ys - 1.0) - y
        if d2 > 0:
            s2, l2 = spread(d2 * 1.4)
            sp += s2 * jam; sl = -l2 * jam
    a = math.atan(sl)
    sp += pull
    if side < 0: return XB - sp, a
    return -XB + sp, -a

def tooth_meshes(side, y, ys, oid, hl=False, nibhl=False, jam=0.0, pull=0.0, zoff=0.0):
    xb, a = tooth_pose(side, y, ys, jam, pull)
    bxs = XB if side < 0 else -XB
    Mx = chain(T(xb, y, zoff), Rz(a), T(-bxs, 0, 0))
    base, nib = tooth_base(side, hl)
    out = []
    for j, m in enumerate(base):
        mm = m.xf(Mx); mm.oid = oid; out.append(mm)
    nm = (tooth_base(side, True)[1] if nibhl else nib).xf(Mx); nm.oid = oid
    out.append(nm)
    return out

# ---------- 테이프(직접 만든 띠) ----------
def strip(xin, xout, ys_, z0, z1, mat, oid, pattern=None):
    n = len(ys_)
    V = []
    for i in range(n):
        V += [(xin[i], ys_[i], z1), (xout[i], ys_[i], z1), (xin[i], ys_[i], z0), (xout[i], ys_[i], z0)]
    F = []
    for i in range(n - 1):
        a = 4 * i; b = 4 * (i + 1)
        F += [(a, a + 1, b + 1), (a, b + 1, b)]                 # 앞
        F += [(a + 2, b + 3, a + 3), (a + 2, b + 2, b + 3)]     # 뒤
        F += [(a, b, b + 2), (a, b + 2, a + 2)]                 # 안쪽 가장자리
        F += [(a + 1, a + 3, b + 3), (a + 1, b + 3, b + 1)]     # 바깥 가장자리
    F += [(0, 2, 3), (0, 3, 1)]
    e = 4 * (n - 1); F += [(e, e + 1, e + 3), (e, e + 3, e + 2)]
    return Mesh(V, F, mat, oid=oid, pattern=pattern)

def tape_meshes(ys, y0, y1, jam=0.0, pull=0.0, weave=None, tw=12.0):
    out = []
    yy = np.linspace(y0, y1, max(12, int((y1 - y0) / 1.0)))
    for side, mat, oid in ((-1, 'tapeL', 300), (1, 'tapeR', 301)):
        xs = []
        for y in yy:
            xb, a = tooth_pose(side, min(y, LZ + 3.0), ys, jam, pull)
            xs.append(xb)
        xs = np.array(xs)
        xin = xs - side * 0.2; xout = xs - side * tw
        if side > 0: xin, xout = xout, xin
        pat = None
        if weave is not None:
            sh = weave
            pat = (lambda Pw, sh=sh: -((((Pw[:, 1] + sh) * 1.25) % 1.0) < 0.12).astype(int) + ((((Pw[:, 1] + sh) * 1.25) % 1.0) > 0.55).astype(int) * 0)
        out.append(strip(xin, xout, yy, -0.26, 0.26, mat, oid, pat))
    return out

# ---------- 슬라이더 ----------
def hw_slider(y, worn=0.0):
    sp, _ = spread(y - YM)
    return 4.3 + sp + 0.45 + worn + 0.25 * min(1.0, max(0.0, (y - YM) / 3))

_SL = {}
def slider_meshes(ys, clip_y=None, worn=0.0, tab=0.0, show_tab=True, wedge_hl=False, oid=400):
    key = (clip_y, round(worn, 2), round(tab, 2), show_tab, wedge_hl)
    if key not in _SL:
        yy = np.linspace(0.0, LS, 16)
        hw = np.array([hw_slider(y, worn) for y in yy])
        outline = [(-h, y) for h, y in zip(hw, yy)][::-1] + [(h, y) for h, y in zip(hw, yy)]
        outline = outline[::-1]
        # 둥근 위 모서리 대신 안쪽으로 살짝
        clip = ((0, 1, 0), clip_y) if clip_y is not None else None
        cap = 'sldc' if clip is not None else None
        gap = 1.42 + worn * 0.5
        ms = []
        front = extrude(outline, 1.0, 'worn' if worn > 0 else 'sld', clip=clip, cap=cap, oid=oid).xf(T(0, 0, gap + 0.5))
        back = extrude(outline, 1.0, 'sld', oid=oid + 1).xf(T(0, 0, -gap - 0.5))
        ms += [front, back]
        for s in (-1, 1):
            xo = s * hw; xi = s * (hw - 0.75)
            a, b = (xi, xo) if s < 0 else (xo, xi)
            a, b = (np.minimum(xi, xo), np.maximum(xi, xo))
            ms.append(strip(a, b, yy, 0.35, gap + (0 if clip is not None else 0.0), 'worn' if worn > 0 else 'sld', oid + 2 + (s > 0)))
            ms.append(strip(a, b, yy, -gap, -0.35, 'sld', oid + 4 + (s > 0)))
        dia = [(-1.5, LS), (-0.9, 13.0), (0.0, 10.0), (0.9, 13.0), (1.5, LS)]
        dia = dia[::-1]
        ms.append(extrude(dia, 2 * gap + 0.2, 'wedge' if wedge_hl else 'sld', oid=oid + 6))
        if show_tab and clip is None:
            ms.append(box(2.6, 5.0, 1.6, 'sld', oid=oid + 7).xf(T(0, 8.5, gap + 1.6)))
            tb = box(5.6, 15.0, 0.9, 'sld', oid=oid + 8).xf(T(0, -7.0, 0))
            hole = box(2.4, 4.0, 1.0, 'sldc', oid=oid + 9).xf(T(0, -10.5, 0.05))
            M_ = chain(T(0, 7.0, gap + 2.4), Rx(tab))
            ms += [tb.xf(M_), hole.xf(M_)]
        _SL[key] = ms
    return [m.xf(T(0, ys, 0)) for m in _SL[key]]

def stop_meshes(ys):
    ms = []
    for side in (-1, 1):
        xb, a = tooth_pose(side, YTOP_STOP, ys)
        ms.append(box(1.6, 1.8, 2.8, 'stopm', oid=480 + (side > 0)).xf(T(xb + side * 0.1, YTOP_STOP, 0)))
    ms.append(box(7.4, 2.4, 2.9, 'stopm', oid=482).xf(T(0, -2.4, 0)))
    return ms

# =====================================================================
# 장면 조립
# =====================================================================
def teeth_list(ys, y0, y1, shift=0.0, endless=False, hl_rng=None, nib_rng=None, jam=0.0, pull=0.0, only=None):
    ms = []
    for side, off in ((-1, 0.0), (1, HALF)):
        if endless:
            k0 = int(math.floor((y0 + shift - off) / PITCH)) - 1; k1 = int(math.ceil((y1 + shift - off) / PITCH)) + 1
        else:
            k0, k1 = 0, int(LZ / PITCH) - 1
        for k in range(k0, k1 + 1):
            y = PITCH * k + off - shift
            if y < y0 - 2 or y > y1 + 2: continue
            if only is not None and (side, k) not in only: continue
            hl = hl_rng is not None and hl_rng[0] <= y < hl_rng[1]
            nb = nib_rng is not None and nib_rng[0] <= y < nib_rng[1]
            ms += tooth_meshes(side, y, ys, 100 + (k % 50) * 2 + (side > 0), hl=hl, nibhl=nb, jam=jam, pull=pull)
    return ms

def rend(ms, cam):
    fr = render([m for m in ms if m is not None], cam, M, bg=BG)
    bevel(fr)
    return fr

def bevel(fr):
    """도트 화가식 테두리 빛: 이빨·슬라이더 윗·왼 가장자리 1칸 밝게, 아래 1칸 어둡게."""
    ob = fr.oid; col = fr.col
    sel = (ob >= 100) & (ob < 500)
    up = np.roll(ob, 1, 0); lf = np.roll(ob, 1, 1); dn = np.roll(ob, -1, 0)
    hi = sel & ((up != ob) | (lf != ob)) & (col.sum(-1) > 90)
    lo = sel & (dn != ob) & ~hi & (col.sum(-1) > 90)
    col[hi] = np.minimum(255, col[hi] * 1.25 + 28)
    col[lo] = col[lo] * 0.62

def oshot(target, yaw, elev, half):
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    fov = 2 * math.degrees(math.atan(half / 200.0))
    return (tuple(np.asarray(target, float) + d * 200.0), tuple(target), fov)
def camat(target, yaw, elev, half): return Cam(*oshot(target, yaw, elev, half)[:2], fov=oshot(target, yaw, elev, half)[2])
def P2(cam, p):
    s, _ = cam.proj(np.asarray(p, float)); return float(s[0]), float(s[1])
def _dmix(a, b, k):
    """도트 디더로 a→b 섞기(k 0~1)."""
    H, W = a.shape[:2]
    bay = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 + 1 / 32
    thr = np.tile(bay, (H // 4 + 1, W // 4 + 1))[:H, :W]
    out = a.copy(); m = thr < k; out[m] = b[m]; return out
def ub(cx):
    """구간 안 박 수(박 강세로 몰리지 않는 실제 시간) — 카메라 이동용."""
    return cx.u / cx.beat

def backdrop(ms, cx_, cy_, w, h, z=-3.2):
    """뒤 천(재킷 안감 느낌) 판."""
    ms.append(box(w, h, 0.4, 'fab', oid=950, outline=False,
                  pattern=lambda Pw: np.where((((Pw[:, 0] + Pw[:, 1]) % 1.6) < 0.35) | (((Pw[:, 0] - Pw[:, 1]) % 1.6) < 0.35), 0, -1)).xf(T(cx_, cy_, z)))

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
    px, py = int(px), int(py)
    img[max(0, py - 2):py + 3, max(0, px - 2):px + 3] = INK
    img[max(0, py - 1):py + 2, max(0, px - 1):px + 2] = col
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

def tick_mark(img, x, y, col=None):
    col = hx('63c74d') if col is None else col
    pts = [(x - 4, y), (x - 1, y + 3), (x + 5, y - 4)]
    for o in ((1, 1), (0, 1), (1, 0)):
        for i in range(2): line2(img, pts[i][0] + o[0], pts[i][1] + o[1], pts[i + 1][0] + o[0], pts[i + 1][1] + o[1], INK)
    for o in ((0, 0), (0, -1)):
        for i in range(2): line2(img, pts[i][0] + o[0], pts[i][1] + o[1], pts[i + 1][0] + o[0], pts[i + 1][1] + o[1], col)

def bg_dots(fr, tq):
    H, W = fr.col.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    o = int(tq * 6)
    m = (fr.oid == 0) & (((xx + o) % 14) == 0) & (((yy + o // 2) % 14) == 0)
    fr.col[m] = hx('1c2442')

def dim_h(img, x0, x1, y, col, label):
    """치수선(양끝 꺾쇠) + 글."""
    x0, x1, y = int(round(x0)), int(round(x1)), int(round(y))
    for o, c_ in ((1, INK), (0, col)):
        line2(img, x0, y + o, x1, y + o, c_)
        line2(img, x0, y - 4 + o, x0, y + 4 + o, c_); line2(img, x1, y - 4 + o, x1, y + 4 + o, c_)
        line2(img, x0, y + o, x0 + 3, y - 3 + o, c_); line2(img, x0, y + o, x0 + 3, y + 3 + o, c_)
        line2(img, x1, y + o, x1 - 3, y - 3 + o, c_); line2(img, x1, y + o, x1 - 3, y + 3 + o, c_)
    ptext(img, label, (x0 + x1) / 2, y + 9, col, 12, box=True, center=True)

def outline_poly(img, cam, P, col):
    pts = [P2(cam, p) for p in P]
    for i in range(len(pts) - 1):
        line2(img, pts[i][0] + 1, pts[i][1] + 1, pts[i + 1][0] + 1, pts[i + 1][1] + 1, INK)
    for i in range(len(pts) - 1):
        line2(img, *pts[i], *pts[i + 1], col)

def accent(cx): return math.exp(-cx.beat_since / 0.09)
def seg_db(cx):
    db = 4 * (cx.cyc + cx.ph)
    bi = int(round((cx.u - cx.beat_since) / cx.beat))
    return db, bi
def qtime(cx):
    """박마다 한 칸씩만 움직이는 시간(배경 점용)."""
    return cx.beat_idx + min(1.0, cx.beat_since / 0.12)

# =====================================================================
# 전체 지퍼(실제 속도·멈춤쇠·역사·끝)
# =====================================================================
def whole_zip(cam, ys, tab=0.0, hl_rng=None, tq=0.0):
    ms = []
    backdrop(ms, 0, LZ / 2, 46, LZ + 40)
    ms += tape_meshes(ys, -8.0, LZ + 8.0)
    ms += teeth_list(ys, -2, LZ + 2, hl_rng=hl_rng)
    ms += stop_meshes(ys)
    ms += slider_meshes(ys, tab=tab)
    fr = rend(ms, cam)
    bg_dots(fr, tq)
    return fr

def ys_real(u):
    """실제 속도: 0박 올림(0.186초), 2박 내림, 나머지 멈춤. 끝 = 처음(반복 이음)."""
    trav = (YS_TOP - YS_BOT) / V_PULL
    if u < trav: return YS_BOT + (YS_TOP - YS_BOT) * (u / trav)
    if u < 2 * BEAT: return YS_TOP
    if u < 2 * BEAT + trav: return YS_TOP - (YS_TOP - YS_BOT) * ((u - 2 * BEAT) / trav)
    return YS_BOT

def tab_swing(u, t_hit):
    """멈춘 뒤 손잡이가 흔들림."""
    if u < t_hit: return 0.25
    k = u - t_hit
    return 0.25 + 0.5 * math.exp(-k / 0.25) * math.sin(k * 18)

SH_REAL = ((0.0, 29.7, 0.0), 45, 14.4775, 50.0)
def cam_real(u, C):
    tg, yw, el, hf = SH_REAL
    return camat(tg, yw, el, hf * (1 - 0.05 * math.sin(math.pi * min(1.0, u / C))))

def draw_real(cx):
    u = cx.u; a = accent(cx)
    ys = ys_real(u)
    trav = (YS_TOP - YS_BOT) / V_PULL
    tab = tab_swing(u, trav) if u < 2 * BEAT else tab_swing(u, 2 * BEAT + trav)
    cam = cam_real(u, cx.seg_len)
    fr = whole_zip(cam, ys, tab=tab, tq=qtime(cx))
    img = fr.col
    bi = int(round((u - cx.beat_since) / cx.beat)) % 4
    sx, sy = P2(cam, (0, ys + YM, 2.0))
    if bi == 0 or bi == 2:
        if u - bi * BEAT < trav + 0.05:
            burst(img, sx, sy, min(1.0, (u - bi * BEAT) / trav), n=10, r0=6, r1=18)
        star(img, sx, sy, 3 + 6 * a)
    else:
        tx, ty = P2(cam, (0, (YTOP_STOP if bi == 1 else -2.4), 2.0))
        star(img, tx, ty, 2 + 5 * a)
    lx, ly = P2(cam, (-9.0, LZ * 0.62, 0))
    callout(img, '이빨', 46, 200, lx + 22, ly, hx('feae34'), 11)
    mx, my = P2(cam, (0, ys + LS * 0.6, 2.4))
    callout(img, '슬라이더', 214, min(392, my + 40), mx + 10, my, hx('c0cbdc'), 11)
    cx.tag_xy = None
    return img

# =====================================================================
# 이빨 하나
# =====================================================================
def draw_tooth(cx):
    t = cx.t; db, bi = seg_db(cx); a = accent(cx)
    tq = qtime(cx)
    if db < 4:
        # 벌어진 두 줄(테이프 + 이빨) → 2~3박에 왼쪽 이빨 하나로 확대
        ys = 1000.0; PL = 2.6   # 슬라이더 없이 두 줄을 2.6mm씩 벌려 놓음(엇갈림이 보이게)
        # 2박→4박: smoothstep으로 천천히 확대. 위에서 보던 각도(14.5°)→눈높이(0°)는 칸으로만 되므로 중간에 휙 꺾지 않고 디더로 섞음
        zk = ease((ub(cx) - 2) / 2)
        tx_ = -0.875 - PL
        tgt = lerp((0.0, 30.5, 0.0), (tx_, 30.2 + 1.3, 0.0), zk)
        half = 13.0 * (1 - zk) + 6.0 * zk
        ms = []
        backdrop(ms, 0, 30, 70, 70)
        ms += tape_meshes(ys, 10.0, 52.0, pull=PL, weave=0.0)
        ms += teeth_list(ys, 14.0, 47.0, pull=PL, hl_rng=(29.9, 30.1) if db < 2 else None, nib_rng=(29.9, 30.1))
        def paint(el):
            c_ = camat(tuple(tgt), 0, el, half); fr = rend(ms, c_); bg_dots(fr, tq); return fr.col, c_
        if zk <= 0: img, cam = paint(14.4775)
        elif zk >= 1: img, cam = paint(0)
        else:
            (ia, ca), (ib, cb) = paint(14.4775), paint(0)
            img = _dmix(ia, ib, zk); cam = cb if zk >= 0.5 else ca
        if db < 2:
            side = -1 if bi % 2 == 0 else 1
            for k in range(3):
                y = 24.0 + PITCH * k * 2 + (0 if side < 0 else HALF)
                xb, aa = tooth_pose(side, y, ys, pull=PL)
                x, yv = P2(cam, (xb - side * 1.0, y, 1.3)); star(img, x, yv, 1 + 4 * a)
            xl, yl = P2(cam, (-9.0, 25.0, 0.3)); callout(img, '테이프', 44, 360, xl, yl, hx('f6757a'), 11)
            xb, aa = tooth_pose(1, 31.5, ys, pull=PL)
            xr, yr = P2(cam, (xb - 2.5, 31.5, 1.0)); callout(img, '이빨(황동)', 212, 196, xr, yr, hx('feae34'), 11)
            if bi == 1:
                xs_, ys_ = P2(cam, (0.0, 28.5, 1.0))
                ptext(img, '엇갈림', xs_, ys_ - 5, WHT, 11, box=True, center=True)
        else:
            x, y = P2(cam, (-PL, 30.85, 1.1))
            if a > 0.1: star(img, x, y, 2 + 6 * a)
        cx.tag_xy = (8, 300)
        return img
    # 4~8박: 이빨 하나를 45°씩 돌려 보기(박마다 '탁' 돌아감)
    k = int(math.floor(db)) - 4
    # 카메라를 박마다 휙 바꾸던 것을: 카메라는 눈높이에 두고 이빨 자체가 1박 동안 부드럽게 돌아(smoothstep)
    # 다음 자세에 박 맞춰 멈춤. 자세 = 예전 카메라 각도(정면 → 45°/30° → 90°/14.5° → -45°/30°)
    POSE = [(0.0, 0.0), (45.0, 30.0), (90.0, 14.4775), (-45.0, 30.0)]
    q = min(3.0, max(0.0, ub(cx) - 4)); j = min(2, int(math.floor(q))); w = ease(q - j) if q < 3 else 1.0
    if q >= 3: j = 2
    yaw = POSE[j][0] + (POSE[j + 1][0] - POSE[j][0]) * w; el = POSE[j][1] + (POSE[j + 1][1] - POSE[j][1]) * w
    piv = np.array([-0.9, 1.3, 0.0])
    MW = chain(T(*piv), Rx(math.radians(el)), Ry(-math.radians(yaw)), T(*(-piv)))
    def tp(p): return tuple((MW @ np.array([p[0], p[1], p[2], 1.0]))[:3])
    cam = camat(tuple(piv), 0, 0, 6.0)
    ms = []
    base, nib = tooth_base(-1, False)
    ms += [m.copy(oid=110) for m in base]
    nm = tooth_base(-1, True)[1].copy(oid=110); ms.append(nm)
    # 테이프 조각(이빨 다리에 물림)
    ms.append(box(3.6, 5.6, 0.52, 'tapeL', oid=301).xf(T(-3.9, 0.0, 0.0)))
    ms = [m.xf(MW) for m in ms]
    fr = rend(ms, cam); bg_dots(fr, tq); img = fr.col
    # 혹(노랑) · 홈(하늘) 표시
    nx, ny = P2(cam, tp((0.0, 1.02, 0.0))); hx_, hy_ = P2(cam, tp((0.0, -0.32, 0.0)))
    callout(img, '혹 (돌기)', 200, 182, nx, ny, hx('fee761'), 12)
    callout(img, '홈 (오목)', 200, 374, hx_, hy_ - 1, hx('2ce8f5'), 12)
    if k in (0, 2):
        outline_poly(img, cam, [tp(p_) for p_ in [(-0.45, -0.7, 1.05), (-0.45, -0.32, 1.05), (0.45, -0.32, 1.05), (0.45, -0.7, 1.05)]], hx('2ce8f5'))
    if a > 0.1:
        star(img, nx, ny, 2 + 6 * a); burst(img, nx, ny, 1 - a, n=8, r0=6, r1=16)
    if k == 0:
        x0, _ = P2(cam, tp((-3.0, 0, 0))); x1, _ = P2(cam, tp((1.25, 0, 0))); _, yb = P2(cam, tp((0, -1.3, 0)))
        dim_h(img, x0, x1, yb + 12, WHT, '4.25mm')
    cx.tag_xy = (8, 160)
    return img

# =====================================================================
# 슬라이더 속(앞판 잘라냄) — 박마다 한 번 물림
# =====================================================================
def slider_scene(cam, shift, tq, clip_y=1.0, worn=0.0, jam=0.0, wedge_hl=False, hl_rng=None, nib_rng=None, y0=-14, y1=30, weave=True):
    ms = []
    backdrop(ms, 0, 8, 60, 70, z=-3.6)
    ms += tape_meshes(0.0, y0, y1, jam=jam, weave=(shift if weave else None))
    ms += teeth_list(0.0, y0, y1, shift=shift, endless=True, hl_rng=hl_rng, nib_rng=nib_rng, jam=jam)
    ms += slider_meshes(0.0, clip_y=clip_y, worn=worn, show_tab=False, wedge_hl=wedge_hl)
    fr = rend(ms, cam); bg_dots(fr, tq)
    return fr

def ghost_plate(img, cam, worn=0.0, col=None):
    """잘라낸 앞판 윤곽(점선)."""
    col = hx('8b9bb4') if col is None else col
    yy = np.linspace(1.0, LS, 12)
    for s in (-1, 1):
        pts = [P2(cam, (s * hw_slider(y, worn), y, 2.4)) for y in yy]
        for i in range(len(pts) - 1):
            if i % 2 == 0: line2(img, *pts[i], *pts[i + 1], col)
    p0 = P2(cam, (-hw_slider(LS, worn), LS, 2.4)); p1 = P2(cam, (hw_slider(LS, worn), LS, 2.4))
    line2(img, *p0, *p1, col, dash=2)

def draw_slider(cx):
    db, bi = seg_db(cx); a = accent(cx); tq = qtime(cx)
    shift = LOCK_MM * db
    cam = camat((0.0, 7.2, 0.0), 0, 14.4775, 22.0)
    # 막 맞물린 이빨(맞물림 점 바로 아래 1.5mm)
    hl = (YM - LOCK_MM, YM)
    fr = slider_scene(cam, shift, tq, hl_rng=hl if a > 0.25 else None, nib_rng=hl)
    img = fr.col
    ghost_plate(img, cam)
    mx, my = P2(cam, (0, YM - 0.6, 1.2))
    star(img, mx, my, 3 + 6 * a); burst(img, mx, my, 1 - a, n=10, r0=8, r1=22)
    # 들어오는 두 줄 화살표
    for s in (-1, 1):
        p0 = P2(cam, (s * 7.5, 20.0, 1.5)); p1 = P2(cam, (s * 2.6, 9.5, 1.5))
        arrow2(img, p0[0] + 1, p0[1] + 1, p1[0] + 1, p1[1] + 1, INK, 5, 1); arrow2(img, *p0, *p1, WHT, 5, 1)
    if db < 4:
        wx, wy = P2(cam, (0, 12.6, 1.6)); callout(img, '쐐기', 214, 176, wx, wy, hx('f6757a'), 11)
        sx_, sy_ = P2(cam, (-hw_slider(9.0) + 0.3, 9.0, 1.6)); callout(img, '통로 벽', 50, 176, sx_, sy_, hx('c0cbdc'), 11)
    else:
        x0, y0 = P2(cam, (-3.0, -7.0, 1.4)); x1, _ = P2(cam, (3.0, -7.0, 1.4))
        dim_h(img, x0, x1, y0, hx('fee761'), '약 6mm')
    ptext(img, f'물림 {int(db) + 1}', 222, 352, hx('fee761'), 12, box=True, center=True)
    cx.tag_xy = (8, 386)
    return img

# =====================================================================
# 맞물리는 곳 크게 — 혹이 홈으로
# =====================================================================
def draw_nest(cx):
    db, bi = seg_db(cx); a = accent(cx); tq = qtime(cx)
    shift = LOCK_MM * db
    f = db - math.floor(db)
    # 카메라: (박마다 내려갔다 휙 올라가던 것을) 한 마디에 한 번 천천히 내려갔다 올라오는 흔들림으로
    follow = -0.45 * (1 - math.cos(2 * math.pi * ub(cx) / 4))
    cam = camat((0.0, YM + 0.6 + follow, 0.0), 0, 0, 8.6)
    hl = (YM - LOCK_MM, YM)
    ms = []
    backdrop(ms, 0, 4, 40, 40, z=-3.6)
    ms += tape_meshes(0.0, -8, 18, weave=shift)
    ms += teeth_list(0.0, -6, 16, shift=shift, endless=True, hl_rng=hl if a > 0.2 else None, nib_rng=(YM - LOCK_MM, YM + 0.01))
    ms += slider_meshes(0.0, clip_y=-50.0, show_tab=False)
    fr = rend(ms, cam); bg_dots(fr, tq); img = fr.col
    # 방금 물린 이빨: 그 혹, 위 이빨 홈 표시
    for side, off in ((-1, 0.0), (1, HALF)):
        for k in range(-4, 12):
            y = PITCH * k + off - shift
            if YM - LOCK_MM <= y < YM:
                xb, an = tooth_pose(side, y, 0.0)
                nx, ny = P2(cam, (0.0, y + 0.95, 1.2))
                star(img, nx, ny, 2 + 6 * a); burst(img, nx, ny, 1 - a, n=8, r0=6, r1=18)
                ox = -1 if side < 0 else 1
                yh = y + HALF
                outline_poly(img, cam, [(-0.45, yh - 0.7, 1.1), (-0.45, yh - 0.32, 1.1), (0.45, yh - 0.32, 1.1), (0.45, yh - 0.7, 1.1)], hx('2ce8f5'))
                if db < 4:
                    callout(img, '혹', 60 if side < 0 else 210, 214, nx, ny + 2, hx('fee761'), 12)
                    hx_, hy_ = P2(cam, (0.45 * (1 if side < 0 else -1), yh - 0.5, 1.1))
                    callout(img, '윗 이빨 홈', 206 if side < 0 else 64, 176, hx_, hy_, hx('2ce8f5'), 11)
    # 들어오는 이빨의 기울기(각도) 표시
    if db >= 4:
        for k in range(1, 3):
            pass
        yv = YM + 3.0
        x0, y0 = P2(cam, (-6.0, yv, 1.2)); x1, y1 = P2(cam, (6.0, yv, 1.2))
        ptext(img, '비스듬히 → 곧게', 135, 380, hx('fee761'), 12, box=True, center=True)
        for s in (-1, 1):
            xb, an = tooth_pose(s, YM + 1.6, 0.0)
            px, py = P2(cam, (s * 5.0, YM + 2.4, 1.2))
            arrow2(img, px, py, px, py + 16, WHT, 4, 1)
    n = int(db) + 1
    ptext(img, f'물림 {n}', 222, 352 if db < 4 else 330, hx('fee761'), 12, box=True, center=True)
    cx.tag_xy = (8, 386)
    return img

# =====================================================================
# 반전: 옆으로 당겨도 안 열림
# =====================================================================
def draw_twist(cx):
    db, bi = seg_db(cx); a = accent(cx); tq = qtime(cx)
    f = db - math.floor(db)
    pull = 0.12 * math.sin(math.pi * min(1.0, f * 2.2)) if f < 0.45 else 0.0
    ys = 30.0 + (0 if db < 2 else -12.0 * eo((db - 2) / 1.5, 2.0))   # 2박부터 슬라이더가 위에서 내려옴
    cam = camat((0.0, 13.0, 0.0), -45, 30, 16.0)
    ms = []
    backdrop(ms, 0, 12, 60, 60, z=-3.6)
    ms += tape_meshes(ys, -10, 34, pull=pull, weave=0.0, tw=10.0)
    ms += teeth_list(ys, -10, 34, shift=0.0, endless=True, pull=pull)
    ms += slider_meshes(ys, show_tab=False, wedge_hl=db >= 2)
    fr = rend(ms, cam); bg_dots(fr, tq); img = fr.col
    for s in (-1, 1):
        for yv in (4.0, 12.0):
            px, py = P2(cam, (s * 5.5, yv, 0.4))
            k = 26 + int(14 * pull / 0.12)
            arrow2(img, px + 1, py + 2, px + s * k + 1, py + 2, INK, 7, 3); arrow2(img, px, py, px + s * k, py, WHT, 7, 3)
    cxp, cyp = P2(cam, (0, 8.0, 1.4))
    if db < 2:
        redx(img, cxp, cyp, 5 + int(2 * a))
        ptext(img, '안 열림!', cxp, cyp + 18, hx('ff5a5a'), 13, box=True, center=True)
        if a > 0.1:
            for yv in (2.0, 8.0, 14.0):
                x, y = P2(cam, (0, yv, 1.2)); star(img, x, y, 1 + 4 * a)
    else:
        wx, wy = P2(cam, (0, ys + 12.5, 1.6))
        star(img, wx, wy, 3 + 7 * a); burst(img, wx, wy, 1 - a, n=10, r0=8, r1=22)
        callout(img, '쐐기', 214, max(176, wy - 30), wx, wy, hx('f6757a'), 12)
    cx.tag_xy = (8, 386)
    return img

# =====================================================================
# 열기: 쐐기가 쪼갬(슬라이더 내림 = 체인이 위로)
# =====================================================================
def draw_open(cx):
    db, bi = seg_db(cx); a = accent(cx); tq = qtime(cx)
    shift = -LOCK_MM * db
    cam = camat((0.0, 8.4, 0.0), 0, 30, 21.0)
    split = (YM, YM + LOCK_MM)
    fr = slider_scene(cam, shift, tq, wedge_hl=True, hl_rng=split if a > 0.25 else None)
    img = fr.col
    ghost_plate(img, cam)
    wx, wy = P2(cam, (0, 10.4, 1.6))
    star(img, wx, wy, 3 + 6 * a); burst(img, wx, wy, 1 - a, n=10, r0=8, r1=22, col=hx('f6757a'))
    for s in (-1, 1):
        p0 = P2(cam, (s * 2.6, 9.5, 1.5)); p1 = P2(cam, (s * 7.5, 20.0, 1.5))
        arrow2(img, p0[0] + 1, p0[1] + 1, p1[0] + 1, p1[1] + 1, INK, 5, 1); arrow2(img, *p0, *p1, hx('f6757a'), 5, 1)
    px, py = P2(cam, (hw_slider(1.0) + 1.5, 1.0, 1.5))
    arrow2(img, px + 1, py - 18, px + 1, py + 10, INK, 5, 1); arrow2(img, px, py - 18, px, py + 10, WHT, 5, 1)
    ptext(img, '내림', px + 4, py + 16, WHT, 11, box=True, center=True)
    callout(img, '쐐기', 60, 176, wx - 4, wy, hx('f6757a'), 12)
    cx.tag_xy = (8, 386)
    return img

# =====================================================================
# 멈춤쇠
# =====================================================================
SH_STOP = ((0.0, 29.7, 0.0), 0, 0, 50.0)
def draw_stops(cx):
    u = cx.u; a = accent(cx)
    ys = ys_real(u)
    trav = (YS_TOP - YS_BOT) / V_PULL
    tab = tab_swing(u, trav) if u < 2 * BEAT else tab_swing(u, 2 * BEAT + trav)
    cam = camat(*SH_STOP)
    fr = whole_zip(cam, ys, tab=tab, tq=qtime(cx))
    img = fr.col
    tl = P2(cam, (-3.0, YTOP_STOP, 1.6)); tr = P2(cam, (3.0, YTOP_STOP, 1.6)); bb = P2(cam, (0, -2.4, 1.6))
    hit_top = trav <= u < trav + 0.35; hit_bot = 2 * BEAT + trav <= u < 2 * BEAT + trav + 0.35
    if hit_top:
        k = (u - trav) / 0.35
        for p in (tl, tr): star(img, p[0], p[1], 3 + 6 * (1 - k)); burst(img, p[0], p[1], k, n=8, r0=6, r1=18)
    if hit_bot:
        k = (u - 2 * BEAT - trav) / 0.35
        star(img, bb[0], bb[1], 3 + 6 * (1 - k)); burst(img, bb[0], bb[1], k, n=8, r0=6, r1=18)
    bi = int(round((u - cx.beat_since) / cx.beat)) % 4
    if bi in (1, 3) and a > 0.1:
        p = tl if bi == 1 else bb; star(img, p[0] + (10 if bi == 1 else 0), p[1], 2 + 4 * a)
    callout(img, '위 멈춤쇠 ×2', 74, 178, tl[0] - 2, tl[1], hx('c0cbdc'), 11)
    callout(img, '아래 멈춤쇠', 196, 388, bb[0] + 8, bb[1], hx('c0cbdc'), 11)
    cx.tag_xy = (8, 330)
    return img

# =====================================================================
# 고장: 벌어진 슬라이더
# =====================================================================
def draw_jam(cx):
    db, bi = seg_db(cx); a = accent(cx); tq = qtime(cx)
    shift = LOCK_MM * db
    jam = min(1.0, 0.35 + 0.22 * db)
    cam = camat((0.0, 5.0, 0.0), 45, 14.4775, 22.0)
    fr = slider_scene(cam, shift, tq, worn=0.9, jam=jam)
    img = fr.col
    ghost_plate(img, cam, worn=0.9, col=hx('f6757a'))
    jx, jy = P2(cam, (0, -5.0, 1.4))
    redx(img, jx, jy, 4 + int(3 * a))
    if a > 0.1:
        star(img, jx, jy - 14, 2 + 5 * a, hx('ff5a3c'))
    for s in (-1, 1):
        px, py = P2(cam, (s * (hw_slider(6.0, 0.9) + 0.6), 6.0, 1.6))
        arrow2(img, px - s * 10, py, px + s * 2, py, hx('ff5a5a'), 4, 1)
    ptext(img, '쩍!', jx + 30, jy + 6, hx('ff5a5a'), 15, box=True, center=True)
    wx, wy = P2(cam, (hw_slider(10.0, 0.9), 10.0, 2.4))
    callout(img, '벌어진 틈', 206, 176, wx, wy, hx('f6757a'), 11)
    cx.tag_xy = (8, 386)
    return img

# =====================================================================
# 역사 + YKK
# =====================================================================
SH_HIST = ((0.0, 29.0, 0.0), -45, 30, 48.0)
def draw_hist(cx):
    u = cx.u; a = accent(cx)
    ys = ys_real(u)
    trav = (YS_TOP - YS_BOT) / V_PULL
    tab = tab_swing(u, trav) if u < 2 * BEAT else tab_swing(u, 2 * BEAT + trav)
    cam = camat(*SH_HIST)
    fr = whole_zip(cam, ys, tab=tab, tq=qtime(cx))
    img = fr.col
    bi = int(round((u - cx.beat_since) / cx.beat)) % 4
    sx, sy = P2(cam, (0, ys + YM, 2.0))
    star(img, sx, sy, 2 + 6 * a)
    if bi < 2:
        ptext(img, '1917 · 특허 1,219,881', 135, 388, hx('fee761'), 13, box=True, center=True)
    else:
        n = int(222 * (u - 2 * BEAT) / BEAT * 0.5) + 1
        n = min(222, int(222 * min(1.0, (u - 2 * BEAT) / (2 * BEAT))) + 1)
        ptext(img, f'YKK 1초 = {n}개', 135, 388, hx('63c74d'), 14, box=True, center=True)
    cx.tag_xy = (8, 330)
    return img

def draw_end(cx):
    u = cx.u
    tab = 0.25 + 0.12 * math.sin(u * 3.0)
    cam = cam_real(0.0, 1.0)
    fr = whole_zip(cam, YS_BOT, tab=tab, tq=qtime(cx))
    img = fr.col
    a = accent(cx)
    sx, sy = P2(cam, (0, YS_BOT + YM, 2.0))
    if a > 0.1: star(img, sx, sy, 2 + 4 * a)
    cx.tag_xy = None
    return img

def draw3(cx):
    sid = cx.seg['id']
    return {'real': draw_real, 'tooth': draw_tooth, 'slider': draw_slider, 'nest': draw_nest, 'twist': draw_twist,
            'open': draw_open, 'stops': draw_stops, 'jam': draw_jam, 'hist': draw_hist, 'end': draw_end}[sid](cx)
