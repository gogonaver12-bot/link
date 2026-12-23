"""제트엔진(고바이패스 터보팬) 편(2세대, 3D 도트). 단위 1 = 1mm, 실제 비율(CFM LEAP-1A 기준):
팬 지름 1,980mm(78인치) · 팬 날개 18장 · 바이패스비 11:1 · 전체 압력비 40:1 · 저압 압축기 3단 · 고압 압축기 10단 ·
연소실(연료 노즐 19개) · 고압 터빈 2단 · 저압 터빈 7단 · 길이 3,328mm · 저압축 3,894rpm · 고압축 19,391rpm(약 5배).
축은 x(왼쪽 = 공기 들어옴, 오른쪽 = 배기), 축 중심 y=z=0. 절개는 z>0 반쪽을 잘라냄.
비트 beats/s-jet 96bpm 16마디. CYCLE_BEATS=4 & slow=1: 팬 한 바퀴 = 한 마디(3,894rpm의 1/162).
이 편만의 것: 박마다 '공기 한 덩이'가 한 칸씩 뛰며 눌리고(작아짐) 불붙고(커짐) 빠져나감, 부품 소개는 절개면이 박마다 뒤로 밀려나며 잘림."""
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
LOOP_MODE = 'cycle'              # 첫 구간(실제 속도)은 1박 주기로 되풀이 → 끝 1박이 같은 위상으로 이어짐
NEXT_TEXT = '다음 원리: 사진은 빛을 어떻게 붙잡을까?'
RPM_LP = 3894.0                  # 팬(저압축) 최대 rpm
RPM_HP = 19391.0                 # 고압축 최대 rpm
HP_RATIO = 5.0                   # 19,391/3,894 = 4.98
REAL_PERIOD = 60 / RPM_LP        # 팬 한 바퀴 = 0.0154초
CYCLE_BEATS = 4                  # slow=1이면 팬 한 바퀴가 한 마디 → 1/162 속도
BPM = 96.0
BEAT = 60 / BPM

TC = {'fan': (47, 109, 184), 'lpc': (58, 120, 160), 'hpc': (18, 120, 170), 'comb': (210, 80, 40), 'hpt': (190, 74, 47),
      'lpt': (162, 38, 51), 'noz': (90, 105, 136), 'nac': (90, 96, 120), 'lp': (104, 56, 108), 'hp': (30, 130, 110),
      'cool': (18, 120, 170), 'hot': (210, 80, 40), 'ok': (62, 137, 72), 'suck': (47, 109, 184), 'sq': (18, 120, 170),
      'bang': (210, 80, 40), 'blow': (162, 38, 51)}
SEGMENTS = [
    dict(id='real', bars=1, slow=0.25, label='실제 속도', sub='3,894rpm · CFM LEAP-1A',
         caps=[(0, '제트엔진 팬은', '1초에 65바퀴!', 'The fan spins 65 times a second')]),
    dict(id='parts', bars=2, slow=1, sub='반으로 자르면 · 길이 3.3m',
         caps=[(0, '반으로 잘라 보면', '팬·압축기·불·터빈', 'Fan, compressors, fire, turbines'),
               (4, '축 두 개가', '겹쳐서 돈다', 'Two shafts, one inside the other')],
         tags=[(0, 1, '나셀(덮개)|NACELLE', TC['nac']), (1, 2, '팬 날개 18장|FAN · 18 BLADES', TC['fan']),
               (2, 3, '저압 압축기 3단|BOOSTER · 3', TC['lpc']), (3, 4, '고압 압축기 10단|HP COMPRESSOR · 10', TC['hpc']),
               (4, 5, '연소실|COMBUSTOR', TC['comb']), (5, 6, '고압 터빈 2단|HP TURBINE · 2', TC['hpt']),
               (6, 7, '저압 터빈 7단|LP TURBINE · 7', TC['lpt']), (7, 8, '배기 노즐|NOZZLE', TC['noz'])]),
    dict(id='suck', bars=2, slow=2, sub='① 흡입 · 팬 지름 1.98m',
         caps=[(0, '팬이 공기를', '통째로 빨아들인다', 'The fan swallows the air'),
               (4, '12덩이 중 11개는', '엔진 바깥으로!', 'Bypass ratio 11 : 1')],
         tags=[(0, 4, '1 흡입|SUCK', TC['suck']), (4, 8, '바이패스 11 : 1|BYPASS 11 : 1', TC['cool'])]),
    dict(id='squeeze', bars=2, slow=4, sub='② 압축 · 날개 13줄',
         caps=[(0, '날개 13줄이', '공기를 꾹꾹 누른다', '13 rows of blades squeeze it'),
               (4, '처음보다', '40배로 압축!', 'Overall pressure ratio 40 : 1')],
         tags=[(0, 8, '2 압축|SQUEEZE', TC['sq'])]),
    dict(id='bang', bars=2, slow=4, sub='③ 연소 · 연료 노즐 19개',
         caps=[(0, '눌린 공기에', '연료를 뿌려 불!', 'Fuel sprayed in and burned'),
               (4, '불꽃은 쉬지 않고', '계속 탄다', 'The flame never goes out')],
         tags=[(0, 8, '3 연소|BANG', TC['bang'])]),
    dict(id='blow', bars=2, slow=2, sub='④ 배기 · 터빈 2단 + 7단',
         caps=[(0, '뜨거운 가스가', '터빈을 돌린다', 'Hot gas spins the turbines'),
               (4, '안쪽 축은 팬,', '바깥 축은 압축기', 'Inner shaft: fan · outer: compressor')],
         tags=[(0, 4, '4 배기|BLOW', TC['blow']), (4, 8, '축 2개 (겹침)|TWO SHAFTS', TC['lp'])]),
    dict(id='twist', bars=3, slow=1, sub='비행기를 미는 힘은 어디서?',
         caps=[(0, '반전! 미는 힘 대부분은', '바깥 바람', 'Twist: most thrust is bypass air'),
               (4, '불의 힘 대부분은', '팬을 돌리는 데', 'The fire mostly turns the fan'),
               (8, '팬 끝은 초속 404m', '소리보다 빠르다!', 'Fan tips: 404 m/s, faster than sound')],
         tags=[(0, 4, '추력 나눔|THRUST SPLIT', TC['ok']), (4, 8, '터빈 → 축 → 팬|TURBINE → SHAFT → FAN', TC['lp']),
               (8, 12, '날개 끝 속도|TIP SPEED', TC['fan'])]),
    dict(id='loop', bars=2, slow=0.25, label='다시 실제 속도', sub='흡입 → 압축 → 연소 → 배기',
         caps=[(0, '피스톤과 같은 4박자,', '멈추지 않을 뿐!', 'Same 4 strokes as a piston, nonstop')]),
]
def _sfx():
    S = {}
    S['real'] = [(0.0, 'whoosh', 0.9), (0.5, 'hiss', 0.3)]                                   # 1사이클 = 1박
    S['parts'] = [(k / 4, 'clunk', 0.75) for k in range(4)] + [(k / 4 + 0.125, 'tick', 0.35) for k in range(4)]
    S['suck'] = [(k / 8, 'whoosh', 0.85 if k % 4 == 0 else 0.55) for k in range(8)] + [(k / 8 + 1 / 16, 'hiss', 0.2) for k in range(8)]
    S['squeeze'] = [(k / 16, 'tick', 0.45 + 0.07 * (k % 8)) for k in range(16)] + [(k / 16 + 1 / 32, 'click', 0.3) for k in range(16)]
    S['bang'] = [(k / 16, 'hit' if k % 2 == 0 else 'buzz', 0.7 if k % 2 == 0 else 0.4) for k in range(16)] + [(k / 16 + 1 / 32, 'hiss', 0.3) for k in range(16)]
    S['blow'] = [(k / 8, 'whoosh' if k % 2 == 0 else 'clunk', 0.7 if k % 2 == 0 else 0.5) for k in range(8)]
    S['twist'] = [(0.0, 'hit', 0.8), (0.25, 'whoosh', 0.55), (0.5, 'clunk', 0.6), (0.75, 'whoosh', 0.55)]
    S['loop'] = [(0.0, 'whoosh', 0.75), (0.5, 'hiss', 0.25)]
    return S
SFX = _sfx()
SEG_B0 = {}
_b = 0
for _s in SEGMENTS:
    SEG_B0[_s['id']] = _b; _b += 4 * _s['bars']
TOTAL_BEATS = _b

# =====================================================================
# 재료
# =====================================================================
M = dict(MATS)
M.update({
    'nac':   ramp('262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff'),   # 나셀(흰 회색 도장)
    'nacin': ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),   # 덕트 안쪽(흡음판)
    'fanb':  ramp('181425', '1e2230', '262b44', '343a4e', '50586e', '8b9bb4'),   # 복합재 팬 날개(짙은 회색)
    'fanm':  ramp('3a2804', '6e4c08', 'a8780e', 'e0aa1c', 'ffd23c', 'fff4b0'),   # 표시 날개(돌아가는 게 보이게)
    'tita':  ramp('262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff'),   # 티타늄
    'spin':  ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'ffffff'),   # 스피너
    'lpc':   ramp('124e89', '2f6db8', '0099db', '86c8f0', 'c0cbdc', 'ffffff'),   # 저압 압축기 날개
    'hpc':   ramp('193c3e', '265c42', '3e8948', '63c74d', 'a8f0a0', 'ffffff'),   # 고압 압축기 날개(초록)
    'case':  ramp('16181f', '262a34', '3c4250', '5c6474', '8a93a6', 'c0cbdc'),   # 케이스
    'cowl':  ramp('1e2230', '343a4e', '50586e', '737d96', '9ba6bc', 'd8e0ec'),   # 코어 덮개
    'comb':  ramp('3e2731', '733e39', 'b86f50', 'd77643', 'e4a672', 'ead4aa'),   # 연소실 벽(그을린 니켈)
    'hpt':   ramp('3e2731', '733e39', 'be4a2f', 'd77643', 'f77622', 'feae34'),   # 고압 터빈(달아오름)
    'lpt':   ramp('3e2731', '5a3a3a', 'a22633', 'be4a2f', 'd77643', 'e4a672'),   # 저압 터빈
    'shaft': ramp('262b44', '3a4466', '68386c', 'b55088', 'f6757a', 'ffffff'),   # 저압축(보라)
    'hps':   ramp('193c3e', '265c42', '124e89', '0099db', '2ce8f5', 'ffffff'),   # 고압축(하늘)
    'disk':  ramp('16181f', '262a34', '3c4250', '5c6474', '8a93a6', 'c0cbdc'),
    'stand': ramp('3a2804', '6e4c08', 'a8780e', 'e0aa1c', 'ffd23c', 'fff4b0'),   # 운반대(노랑)
    'noz':   ramp('16181f', '262a34', '3c4250', '5c6474', '8a93a6', 'c0cbdc'),
    'plug':  ramp('3e2731', '5a3a3a', '733e39', '8b9bb4', 'b86f50', 'e4a672'),
    'flame': ramp('5a1000', 'a02a00', 'e05a08', 'ff9420', 'ffd060', 'fffbe0'),
    'blur':  ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),
    'cutn':  ramp('262b44', '3a4466', '5a6988', 'c0cbdc', '8b9bb4', 'ffffff'),  # 단면(나셀)
    'cutc':  ramp('1a2a4a', '24406a', '345c8e', '86c8f0', '6a9cd0', 'c8e0ff'),  # 단면(차가운 쪽)
    'cuth':  ramp('3e2731', '5a3a3a', '733e39', 'e4a672', 'b86f50', 'ead4aa'),  # 단면(뜨거운 쪽)
    'wall':  ramp('0a0d1e', '10152c', '161d3a', '1e2748', '28335a', '384676'),
    'mat':   ramp('080b18', '0e1326', '141b34', '1a2442', '222e54', '2e3c6a'),
})
M['_shiny'] = set(MATS['_shiny']) | {'nac', 'tita', 'spin', 'shaft', 'hps', 'stand'}

# =====================================================================
# 도형 도우미(축 = x)
# =====================================================================
AX = Rz(-math.pi / 2)
def axm(m, x0=0.0, th=0.0):
    return m.xf(chain(T(x0, 0, 0), Rx(th), AX))
def ring_x(r_in, r_out, x0, x1, n, mat, th=0.0, **kw):
    return axm(lathe([(r_in, x0), (r_out, x0), (r_out, x1), (r_in, x1), (r_in, x0)], n, mat, close=False, **kw), 0.0, th)
def prof_x(prof, n, mat, th=0.0, **kw):
    return axm(lathe(list(prof) + [prof[0]], n, mat, close=False, **kw), 0.0, th)
def solid_x(prof, n, mat, th=0.0, **kw):
    return axm(lathe(prof, n, mat, close=True, **kw), 0.0, th)
def shell_x(pts, thick, n, mat, **kw):
    """(r, x) 곡선을 따라 두께 thick 얇은 껍데기(바깥쪽으로 두께)."""
    outer = [(r + thick, x) for (r, x) in pts]; inner = [(r, x) for (r, x) in pts[::-1]]
    return prof_x(outer + inner, n, mat, **kw)

def merge_mesh(ms, mat=None, oid=None, clip=None, cap=None):
    ms = [m for m in ms if m is not None]
    if not ms: return None
    V = []; F = []; off = 0
    for m in ms:
        V.append(m.V); F.append(m.F + off); off += len(m.V)
    return Mesh(np.vstack(V), np.vstack(F), mat or ms[0].mat, clip=clip, cap=cap, oid=oid if oid is not None else ms[0].oid)

def blade_mesh(hub, tip, wrap, thick, th0, mat, oid, n_span=3):
    """날개 한 장: 자오선 곡선 hub/tip [(x, r)] (앞전 → 뒷전), wrap(t) 각도 휨. 두께는 둘레 방향."""
    hub = np.asarray(hub, float); tip = np.asarray(tip, float); n = len(hub)
    V = []
    for side in (-1, 1):
        for i in range(n):
            t = i / (n - 1)
            for j in range(n_span + 1):
                s = j / n_span
                x, r = hub[i] * (1 - s) + tip[i] * s
                a = th0 + wrap(t, s) + side * thick / (2 * max(r, 1.0))
                V.append((x, r * math.cos(a), r * math.sin(a)))
    def vid(side, i, j): return (0 if side < 0 else n * (n_span + 1)) + i * (n_span + 1) + j
    F = []
    for side in (-1, 1):
        for i in range(n - 1):
            for j in range(n_span):
                a, b, c_, d = vid(side, i, j), vid(side, i + 1, j), vid(side, i + 1, j + 1), vid(side, i, j + 1)
                F += [(a, b, c_), (a, c_, d)]
    for i in range(n - 1):
        a, b, c_, d = vid(-1, i, n_span), vid(-1, i + 1, n_span), vid(1, i + 1, n_span), vid(1, i, n_span)
        F += [(a, b, c_), (a, c_, d)]
    for i in (0, n - 1):
        for j in range(n_span):
            a, b, c_, d = vid(-1, i, j), vid(-1, i, j + 1), vid(1, i, j + 1), vid(1, i, j)
            F += [(a, b, c_), (a, c_, d)]
    return Mesh(V, F, mat, oid=oid)

_cache = {}
def cached(key, fn):
    if key not in _cache:
        if len(_cache) > 300: _cache.clear()
        _cache[key] = fn()
    return _cache[key]

# =====================================================================
# 치수(mm) — CFM LEAP-1A 비율(팬 지름 1,980 · 길이 3,328)
# =====================================================================
CLIP = ((0, 0, 1), 0.0)            # z>0 잘라냄(반 단면)
R_FAN = 985.0                      # 팬 날개 끝 반지름(지름 1,970 + 틈)
R_FHUB = 300.0
SPLIT = (250.0, 470.0)             # 코어 갈림목(x, r)
# 코어 유로(x, 안쪽 r, 바깥 r)
LPC_ROWS = [(320, 365), (395, 440), (465, 510)]          # 저압 압축기 회전 날개 x 구간(정익은 사이)
HPC_X0, HPC_X1, HPC_N = 790.0, 1340.0, 10
HPT_ROWS = [(1690, 1725), (1780, 1815)]
LPT_X0, LPT_X1, LPT_N = 1870.0, 2500.0, 7
def lpc_r(x):   # 저압 압축기 유로
    k = np.clip((x - 300) / 260, 0, 1); return 335 + 15 * k, 460 - 30 * k
def hpc_r(x):
    k = np.clip((x - HPC_X0) / (HPC_X1 - HPC_X0), 0, 1); return 205 + 23 * k, 300 - 50 * k
def lpt_r(x):
    k = np.clip((x - LPT_X0) / (LPT_X1 - LPT_X0), 0, 1); return 285 + 15 * k, 390 + 100 * k
def hpc_rows():
    p = (HPC_X1 - HPC_X0) / HPC_N; return [(HPC_X0 + i * p, HPC_X0 + i * p + p * 0.48) for i in range(HPC_N)]
def lpt_rows():
    p = (LPT_X1 - LPT_X0) / LPT_N; return [(LPT_X0 + i * p, LPT_X0 + i * p + p * 0.45) for i in range(LPT_N)]
COMB = dict(x0=1410, x1=1640, ri=245, ro=365)

# =====================================================================
# 부품
# =====================================================================
def fan_blades(th, blur=False, ph=0.0, clip=None):
    ms = []
    if blur:
        # 실제 속도: 날개 18장이 잔상 원판(줄무늬가 위상에 맞춰 돎)
        env = [(R_FHUB, -120), (R_FAN, -60), (R_FAN, 200), (R_FHUB, 160)]
        pat = lambda Pw, o=ph: np.where(((np.arctan2(Pw[:, 2], Pw[:, 1]) * 9 / math.pi + o * 3 + Pw[:, 0] * 0.004) % 1) < 0.5, 0, -1)
        ms.append(prof_x(env, 48, 'blur', 0.0, oid=20, pattern=pat))
        return ms
    hub = [(-110, R_FHUB), (-20, R_FHUB + 2), (70, R_FHUB + 6), (150, R_FHUB + 10)]
    tip = [(-50, R_FAN), (40, R_FAN), (130, R_FAN), (210, R_FAN)]
    wrap = lambda t, s: -0.55 * t * (0.55 + 0.45 * s) + 0.08 * s     # 끝으로 갈수록 더 눕고 앞전이 휨
    reg = []; mark = []
    for k in range(18):
        b = blade_mesh(hub, tip, wrap, 22.0, th + 2 * math.pi * k / 18, 'fanb', 21)
        (mark if k == 0 else reg).append(b)
    ms.append(merge_mesh(reg, 'fanb', 21, clip=clip)); ms.append(merge_mesh(mark, 'fanm', 22, clip=clip))
    return ms

def spinner(th):
    prof = [(0.05, -430), (90, -400), (170, -330), (240, -230), (290, -110), (R_FHUB, -100), (R_FHUB, 240), (0.05, 240)]
    ms = [solid_x(prof, 28, 'spin', th, oid=23, pattern=lambda Pw: np.where(np.abs(Pw[:, 0] + 300) < 12, -2, 0))]
    return ms

def row_mesh(x0, x1, rh0, rt0, rh1, rt1, n, mat, oid, stag, thick, mark_mat=None, mark_oid=None):
    """한 줄 날개(전부, 각도 0). stag = 앞전→뒷전 각도 휨(라디안)."""
    reg = []; mk = []
    hub = [(x0, rh0), (x1, rh1)]; tip = [(x0, rt0), (x1, rt1)]
    for k in range(n):
        b = blade_mesh(hub, tip, lambda t, s: stag * t, thick, 2 * math.pi * k / n, mat, oid, n_span=1)
        (mk if (k == 0 and mark_mat) else reg).append(b)
    return reg, mk

def spool_split(which):
    """재료별로 나눈 회전 날개(각도 0)."""
    out = []
    if which == 'lp':
        g1 = []; g2 = []; mk = []
        for (x0, x1) in LPC_ROWS:
            h0, t0 = lpc_r(x0); h1, t1 = lpc_r(x1)
            r, m = row_mesh(x0, x1, h0, t0, h1, t1, 30, 'lpc', 30, 0.18, 9.0, 'fanm'); g1 += r; mk += m
        for (x0, x1) in lpt_rows():
            h0, t0 = lpt_r(x0); h1, t1 = lpt_r(x1)
            r, m = row_mesh(x0, x1, h0, t0, h1, t1, 30, 'lpt', 31, -0.22, 9.0, 'fanm'); g2 += r; mk += m
        out = [merge_mesh(g1, 'lpc', 30, clip=CLIP), merge_mesh(g2, 'lpt', 31, clip=CLIP), merge_mesh(mk, 'fanm', 32, clip=CLIP)]
    else:
        g1 = []; g2 = []; mk = []
        for (x0, x1) in hpc_rows():
            h0, t0 = hpc_r(x0); h1, t1 = hpc_r(x1)
            r, m = row_mesh(x0, x1, h0, t0, h1, t1, 26, 'hpc', 40, 0.2, 7.0, 'fanm'); g1 += r; mk += m
        for (x0, x1) in HPT_ROWS:
            r, m = row_mesh(x0, x1, 275, 362, 278, 372, 26, 'hpt', 41, -0.25, 9.0, 'fanm'); g2 += r; mk += m
        out = [merge_mesh(g1, 'hpc', 40, clip=CLIP), merge_mesh(g2, 'hpt', 41, clip=CLIP), merge_mesh(mk, 'fanm', 42, clip=CLIP)]
    return out

def stators():
    """고정 날개(정익·노즐 안내 날개·OGV) — 안 돎."""
    g = {'case': [], 'comb': [], 'nacin': []}
    # 팬 뒤 OGV
    r, _ = row_mesh(470, 560, 600, 975, 610, 970, 40, 'nacin', 50, 0.0, 16.0); g['nacin'] += r
    for (x0, x1) in LPC_ROWS:
        xs0, xs1 = x1 + 6, x1 + 26; h0, t0 = lpc_r(xs0); h1, t1 = lpc_r(xs1)
        r, _ = row_mesh(xs0, xs1, h0, t0, h1, t1, 34, 'case', 51, -0.12, 7.0); g['case'] += r
    p = (HPC_X1 - HPC_X0) / HPC_N
    for i in range(HPC_N):
        xs0 = HPC_X0 + i * p + p * 0.55; xs1 = xs0 + p * 0.35; h0, t0 = hpc_r(xs0); h1, t1 = hpc_r(xs1)
        r, _ = row_mesh(xs0, xs1, h0, t0, h1, t1, 30, 'case', 51, -0.15, 6.0); g['case'] += r
    for (x0, x1) in ((1655, 1682), (1745, 1772)):
        r, _ = row_mesh(x0, x1, 272, 358, 276, 368, 24, 'comb', 52, 0.25, 10.0); g['comb'] += r
    p = (LPT_X1 - LPT_X0) / LPT_N
    for i in range(LPT_N):
        xs0 = LPT_X0 + i * p - p * 0.42; xs1 = xs0 + p * 0.32; h0, t0 = lpt_r(xs0); h1, t1 = lpt_r(xs1)
        r, _ = row_mesh(xs0, xs1, h0, t0, h1, t1, 30, 'comb', 52, 0.2, 8.0); g['comb'] += r
    # 배기 뒤틀 지지대
    r, _ = row_mesh(2540, 2600, 300, 488, 300, 486, 12, 'case', 53, 0.0, 14.0); g['case'] += r
    return [merge_mesh(v, k, {'case': 51, 'comb': 52, 'nacin': 50}[k], clip=CLIP) for k, v in g.items()]

NAC_IN = [(975, -760), (948, -690), (955, -520), (990, -150), (998, 250), (990, 600), (972, 1000), (955, 1450)]
NAC_OUT = [(990, 1450), (1085, 1000), (1140, 420), (1152, -100), (1125, -540), (1065, -745), (1012, -785)]
COWL = [(470, 250), (520, 400), (575, 700), (600, 1000), (602, 1300), (588, 1600), (562, 1900), (535, 2300), (505, 2700)]
def core_case_pts():
    """코어 유로 바깥벽(날개 끝 반지름을 따라감)."""
    pts = [(462, 255)]
    for x in np.linspace(300, 570, 6): pts.append((lpc_r(x)[1] + 3, x))
    pts += [(410, 640), (330, 730)]
    for x in np.linspace(HPC_X0, HPC_X1, 8): pts.append((hpc_r(x)[1] + 3, x))
    pts += [(300, 1375), (395, 1420), (395, 1640), (376, 1660), (378, 1840)]
    for x in np.linspace(LPT_X0, LPT_X1, 6): pts.append((lpt_r(x)[1] + 3, x))
    pts += [(492, 2600), (476, 2720)]
    return pts
def hub_pts():
    """코어 유로 안쪽벽(드럼)."""
    pts = [(448, 255), (330, 300)]
    for x in np.linspace(300, 570, 5): pts.append((lpc_r(x)[0] - 3, x))
    pts += [(310, 650), (205, 770)]
    for x in np.linspace(HPC_X0, HPC_X1, 6): pts.append((hpc_r(x)[0] - 3, x))
    pts += [(232, 1400), (240, 1640), (270, 1660), (274, 1840)]
    for x in np.linspace(LPT_X0, LPT_X1, 5): pts.append((lpt_r(x)[0] - 3, x))
    pts += [(300, 2560)]
    return pts

def statics(clip=CLIP):
    """안 도는 몸통. clip=None이면 통째(잘리지 않음)."""
    cn = dict(clip=clip, cap='cutn') if clip else {}
    cc = dict(clip=clip, cap='cutc') if clip else {}
    ch = dict(clip=clip, cap='cuth') if clip else {}
    ms = [prof_x(NAC_OUT[::-1] + NAC_IN[::-1], 64, 'nac', oid=60, **cn)]   # 바깥 면 앞→뒤, 안 면 뒤→앞(면 방향)
    # 덕트 안쪽 흡음판(나셀 안 얇은 판)
    ms.append(prof_x([(r - 1, x) for (r, x) in NAC_IN[2:]] + [(r - 6, x) for (r, x) in NAC_IN[2:][::-1]], 64, 'nacin', oid=61, **cn))
    # 코어 덮개(바깥 껍데기)
    ms.append(prof_x(COWL + [(r - 22, x) for (r, x) in COWL[::-1]], 56, 'cowl', oid=62, **cc))
    ms.append(shell_x(core_case_pts(), 14, 56, 'case', oid=63, **cc))
    ms.append(prof_x(hub_pts() + [(r - 12, x) for (r, x) in hub_pts()[::-1]], 48, 'disk', oid=64, **cc))
    # 연소실 라이너(바깥·안쪽 벽 + 앞 돔)
    c = COMB
    ms.append(prof_x([(c['ro'], c['x0'] + 30), (c['ro'], c['x1']), (c['ro'] + 8, c['x1']), (c['ro'] + 8, c['x0'] + 30)][::-1], 48, 'comb', oid=70, **ch))
    ms.append(prof_x([(c['ri'] - 8, c['x0'] + 30), (c['ri'] - 8, c['x1']), (c['ri'], c['x1']), (c['ri'], c['x0'] + 30)][::-1], 48, 'comb', oid=70, **ch))
    dome = [(c['ri'], c['x0'] + 30), (c['ri'] + 30, c['x0']), (c['ro'] - 30, c['x0']), (c['ro'], c['x0'] + 30),
            (c['ro'] - 8, c['x0'] + 34), (c['ro'] - 32, c['x0'] + 10), (c['ri'] + 32, c['x0'] + 10), (c['ri'] + 8, c['x0'] + 34)]
    ms.append(prof_x(dome, 48, 'comb', oid=70, **ch))
    # 배기 플러그(가운데 원뿔) + 코어 노즐
    ms.append(solid_x([(0.05, 3050), (90, 2950), (200, 2800), (280, 2650), (300, 2560), (0.05, 2560)][::-1], 32, 'plug', oid=72, **ch))
    ms.append(prof_x([(476, 2600), (468, 2760), (480, 2760), (505, 2600)][::-1], 48, 'noz', oid=73, **ch))
    return [m for m in ms]

def fuel_nozzles():
    """연료 노즐 19개(돔 앞, 바깥 케이스에서 들어옴) — 뒤쪽 반만."""
    ms = []
    for k in range(19):
        a = 2 * math.pi * k / 19
        if math.sin(a) > 0.1: continue
        r0, r1 = 300, 420
        ca, sa = math.cos(a), math.sin(a)
        stem = box(18, r1 - r0, 18, 'tita', oid=71).xf(chain(T(COMB['x0'] - 25, 0, 0), Rx(a), T(0, (r0 + r1) / 2, 0)))
        tipm = box(36, 22, 22, 'tita', oid=71).xf(chain(T(COMB['x0'] - 10, 0, 0), Rx(a), T(0, r0, 0)))
        ms += [stem, tipm]
    return merge_mesh(ms, 'tita', 71)

def shafts(thL, thH):
    """저압축(안쪽·보라) = 팬+저압 압축기+저압 터빈, 고압축(바깥·하늘) = 고압 압축기+고압 터빈."""
    stripe = lambda Pw: np.where((np.floor(Pw[:, 0] / 40.0 + 100) % 4) == 0, -1, 0)
    lp = [ring_x(30, 62, -40, 2600, 20, 'shaft', thL, oid=80, clip=CLIP, cap='shaft', pattern=stripe)]
    lp.append(prof_x([(62, 140), (300, 140), (300, 175), (62, 300)], 32, 'disk', thL, oid=81, clip=CLIP, cap='cutc'))     # 팬 디스크 원뿔
    lp.append(prof_x([(62, 2280), (285, 2140), (285, 2170), (62, 2330)], 32, 'disk', thL, oid=81, clip=CLIP, cap='cuth'))  # 저압 터빈 원뿔
    lp.append(prof_x([(62, 300), (330, 330), (330, 345), (62, 330)], 32, 'disk', thL, oid=81, clip=CLIP, cap='cutc'))      # 저압 압축기 드럼
    hp = [ring_x(95, 128, 740, 1850, 24, 'hps', thH, oid=82, clip=CLIP, cap='hps', pattern=stripe)]
    hp.append(prof_x([(128, 760), (205, 790), (205, 805), (128, 790)], 32, 'disk', thH, oid=83, clip=CLIP, cap='cutc'))
    hp.append(prof_x([(128, 1660), (270, 1690), (270, 1710), (128, 1700)], 32, 'disk', thH, oid=83, clip=CLIP, cap='cuth'))
    # 압축기 원판(날개 밑 디스크) — 단면에서 '드럼 + 원판'이 보임
    for (x0, x1) in hpc_rows()[::2]:
        h0, _ = hpc_r(x0); hp.append(ring_x(128, h0 - 4, x0 + 4, x1 - 4, 24, 'disk', thH, oid=83, clip=CLIP, cap='cutc'))
    return lp, hp

def backdrop(s=13.0):
    def wallp(Pw):
        gx = np.abs(((Pw[:, 0] / (110 * s)) + 0.5) % 1 - 0.5) < 0.02
        gy = np.abs(((Pw[:, 1] / (90 * s)) + 0.5) % 1 - 0.5) < 0.02
        return np.where(gx | gy, -2, 0)
    def matp(Pw):
        gx = (np.abs(((Pw[:, 0] / (50 * s)) + 0.5) % 1 - 0.5) < 0.03) | (np.abs(((Pw[:, 2] / (50 * s)) + 0.5) % 1 - 0.5) < 0.03)
        return np.where(gx, -2, -1)
    cx = 1200.0
    ms = [box(1700 * s, 1300 * s, 14 * s, 'wall', pattern=wallp, outline=False, oid=901).xf(T(cx, 380 * s, -260 * s))]
    ms.append(box(1700 * s, 14 * s, 1000 * s, 'mat', pattern=matp, outline=False, oid=900).xf(T(cx, -1650 - 7 * s, 150 * s)))
    for i, x in enumerate((-330, -80, 170, 420)):
        ms.append(box(170 * s, 230 * s, 3 * s, 'win', emit=True, pattern=lambda Pw, ss=s: city(Pw / (80.0 * ss)), oid=910 + i, outline=False)
                  .xf(T(cx + x * s, 230 * s, -251 * s)))
        for ddx in (-88, 88):
            ms.append(box(8 * s, 246 * s, 10 * s, 'trim', oid=930 + i).xf(T(cx + (x + ddx) * s, 230 * s, -248 * s)))
        ms.append(box(186 * s, 10 * s, 16 * s, 'trim', oid=950 + i).xf(T(cx + x * s, 110 * s, -244 * s)))
    return ms

def stand():
    """엔진 운반대(노랑): 앞은 나셀 밑, 뒤는 코어 밑을 받침."""
    fy = -1650.0
    ms = [box(2900, 90, 220, 'stand', oid=960).xf(T(1000, fy + 45, -600)), box(2900, 90, 220, 'stand', oid=960).xf(T(1000, fy + 45, 600))]
    for (x, ytop) in ((0, -1152), (1900, -566)):
        for z in (-600, 600):
            ms.append(box(120, ytop - fy - 90, 120, 'stand', oid=961).xf(T(x, (ytop + fy + 90) / 2, z)))
        ms.append(box(160, 80, 1340, 'stand', oid=962).xf(T(x, ytop - 40, 0)))
    for x in (-300, 2300):
        for z in (-600, 600):
            ms.append(cyl(70, 60, 10, 'dark', oid=963).xf(chain(T(x, fy + 60, z), Rx(math.pi / 2))))
    return ms

# =====================================================================
# 시간 → 상태
# =====================================================================
def eo(f, p=2.2):
    f = min(1.0, max(0.0, f)); return 1 - (1 - f) ** p

def gbeat(cx):
    sid = cx.seg['id']
    if sid in ('real', 'loop'): return SEG_B0[sid] + cx.u / BEAT
    return SEG_B0[sid] + CYCLE_BEATS * cx.seg.get('slow', 1) * (cx.cyc + cx.ph)

def fan_angle(cx):
    """팬(저압축) 회전각. 구간 시작마다 0으로 맞추지 않고 누적 사이클(mt)로 이어지게."""
    return -2 * math.pi * cx.mt

# =====================================================================
# 렌더
# =====================================================================
LIGHT_T = np.array([-0.35, 0.8, 0.5]); LIGHT_T = LIGHT_T / np.linalg.norm(LIGHT_T)
US = 0.01
S01 = Sc(US)
def _wrap(f): return lambda Pw: f(Pw / US)
_SC = {}
def rend(ms, cam):
    out = []
    for m in ms:
        if m is None: continue
        k = id(m); mm = _SC.get(k)
        if mm is None or mm[0] is not m:
            q = m.xf(S01)
            if m.pattern is not None: q.pattern = _wrap(m.pattern)
            if m.clip is not None:
                cl = m.clip if isinstance(m.clip, list) else [m.clip]
                q.clip = [(n, d * US) for (n, d) in cl]
            mm = (m, q)
            if len(_SC) > 3000: _SC.clear()
            _SC[k] = mm
        out.append(mm[1])
    return render(out, cam, M, bg=BG, light=LIGHT_T)

def Cm(eye, target, fov):
    return Cam(np.asarray(eye, float) * US, np.asarray(target, float) * US, fov=fov)
def oshot(target, yaw, elev, half, dist=40000.0):
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    fov = 2 * math.degrees(math.atan(half / dist))
    return (tuple(np.asarray(target, float) + d * dist), tuple(target), fov)
def lift_shot(sh, px, H=480):
    if not px: return sh
    e = np.asarray(sh[0], float); tg = np.asarray(sh[1], float); fv = sh[2]
    d = e - tg; dist = np.linalg.norm(d); f = -d / dist
    r = np.cross(f, (0.0, 1.0, 0.0)); r /= np.linalg.norm(r); up = np.cross(r, f)
    ortho = dist * US * math.tan(math.radians(fv) / 2); ppu = round((H / 2) / ortho * 2) / 2   # 카메라와 같은 칸 수(월드 단위)
    w = px / ppu / US
    return (tuple(e - up * w), tuple(tg - up * w), fv)
def shot_move(sh, d):
    d = np.asarray(d, float); return (tuple(np.asarray(sh[0]) + d), tuple(np.asarray(sh[1]) + d), sh[2])
def zoom_shot(sh, f):
    return (sh[0], sh[1], 2 * math.degrees(math.atan(math.tan(math.radians(sh[2]) / 2) * f)))
def camof(sh): return Cm(sh[0], sh[1], sh[2])
def us(sh): return (tuple(np.asarray(sh[0], float) * US), tuple(np.asarray(sh[1], float) * US), sh[2])
def gcm(a, b, k):
    """Cm 단위로 a→b 연속 이동(smoothstep, 끝점은 원래 도트 카메라)."""
    return glide_cam(us(a), us(b), k)
def sdb(cx): return cx.u / cx.beat   # 카메라용 매끈한 박(박 강세로 몰리지 않음)
def P2(cam, p):
    s, _ = cam.proj(np.asarray(p, float) * US); return float(s[0]), float(s[1])

LIFT = -40
SHOT = {
    'open':    lift_shot(oshot((950.0, 0.0, 0.0), -45, 30, 2850.0), LIFT),
    'side':    lift_shot(oshot((1150.0, 0.0, 0.0), 0, 14.4775, 3500.0), LIFT),
    'fan':     lift_shot(oshot((380.0, 420.0, 0.0), -45, 30, 1850.0), LIFT),
    'hpc':     lift_shot(oshot((1060.0, 230.0, -60.0), 0, 14.4775, 620.0), LIFT - 10),
    'comb':    lift_shot(oshot((1520.0, 330.0, 0.0), 45, 30, 470.0), LIFT + 10),
    'turb':    lift_shot(oshot((2120.0, 250.0, 0.0), 45, 30, 1250.0), LIFT),
    'shafts':  lift_shot(oshot((1300.0, 0.0, 0.0), 45, 30, 2700.0), LIFT),
    'wide':    lift_shot(oshot((1200.0, -60.0, 0.0), -45, 14.4775, 2850.0), LIFT - 14),
    'tip':     lift_shot(oshot((150.0, 150.0, 0.0), -45, 14.4775, 1900.0), LIFT),
}

# =====================================================================
# 2D 도구
# =====================================================================
_FT = {}; _GM = {}
FONTD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts')
def _glyphs(s, size):
    key = (s, size)
    if key in _GM: return _GM[key]
    f = _FT.get(size)
    if f is None:
        fn = 'Galmuri11-Bold.ttf' if size % 11 == 0 else 'Galmuri9.ttf'
        f = _FT[size] = ImageFont.truetype(os.path.join(FONTD, fn), size)
    im = Image.new('L', (len(s) * size + 8, size + 8), 0); d = ImageDraw.Draw(im); d.fontmode = '1'
    if size == 11:
        import re as _re
        fr_ = _FT.get('r11') or _FT.setdefault('r11', ImageFont.truetype(os.path.join(FONTD, 'Galmuri11.ttf'), 11))
        xx = 1
        for run in _re.findall(r'\d+|\D+', s):
            if run[0].isdigit():
                d.text((xx, 0), run, font=fr_, fill=255); d.text((xx + 1, 0), run, font=fr_, fill=255); xx += d.textlength(run, font=fr_) + 1
            else:
                d.text((xx, 0), run, font=f, fill=255); xx += d.textlength(run, font=f)
    else:
        d.text((1, 0), s, font=f, fill=255)
    a = np.asarray(im) > 110
    ys, xs = np.nonzero(a)
    if len(xs): ys = ys - ys.min(); xs = xs - xs.min()
    _GM[key] = (ys, xs); return ys, xs

def ptext(img, s, x, y, col, size=11, box=True, center=False, border=None):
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

def ptext_on(img, s, x, y, col, size=11, center=True):
    if 8 < x < 262 and 150 < y < 405: ptext(img, s, x, y, col, size, box=True, center=center)

def callout(img, s, tx, ty, px, py, col, size=11):
    tx = min(max(tx, 40), 230); ty = min(max(ty, 205), 395)
    n = int(max(abs(px - tx), abs(py - ty))) + 1
    for o in ((1, 0), (0, 1), (0, 0)):
        c_ = INK if o != (0, 0) else np.asarray(col, float)
        for i in range(n + 1):
            k = i / max(n, 1); x = int(round(tx + (px - tx) * k)) + o[0]; y = int(round(ty + (py - ty) * k)) + o[1]
            if 0 <= x < img.shape[1] and 0 <= y < img.shape[0]: img[y, x] = c_
    if 2 <= px < img.shape[1] - 2 and 2 <= py < img.shape[0] - 2:
        img[int(py) - 2:int(py) + 3, int(px) - 2:int(px) + 3] = INK
        img[int(py) - 1:int(py) + 2, int(px) - 1:int(px) + 2] = col
    ptext(img, s, tx, ty - 7, col, size, box=True, center=True)

def star(img, x, y, r, col=None, ink=True):
    col = hx('fee761') if col is None else col
    H, W = img.shape[:2]; x = int(round(x)); y = int(round(y)); r = int(round(r))
    def P(xx, yy, c_):
        if 0 <= xx < W and 0 <= yy < H: img[yy, xx] = c_
    for c_, g in (((INK, 1), (col, 0)) if ink else ((col, 0),)):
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

def thick_arrow(img, x0, y0, x1, y1, col, head=5):
    for o in ((1, 1), (1, 0), (0, 1)):
        arrow2(img, x0 + o[0], y0 + o[1], x1 + o[0], y1 + o[1], INK, head, 1)
    arrow2(img, x0, y0, x1, y1, col, head, 1)
    if abs(y1 - y0) >= abs(x1 - x0): arrow2(img, x0 - 1, y0, x1 - 1, y1, col, head, 1)
    else: arrow2(img, x0, y0 - 1, x1, y1 - 1, col, head, 1)

def bg_dots(fr, B):
    H, W = fr.col.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]; o = int(B * 3)
    m = (fr.oid == 0) & (((xx + o) % 14) == 0) & (((yy + o // 2) % 14) == 0)
    fr.col[m] = hx('1c2442')

def accent(cx): return math.exp(-cx.beat_since / 0.09)
def tag_at(cx, y, x=8): cx.tag_xy = (x, int(max(165, min(385, y))))
def beat_k(cx): return int(math.floor(cx.u / cx.beat + 1e-6))     # 구간 안 박 번호(실제 시간)

def panel(img, x0, y0, x1, y1):
    img[y0 - 1:y1 + 1, x0 - 1:x1 + 1] = INK; img[y0:y1, x0:x1] = hx('3a4466'); img[y0 + 1:y1 - 1, x0 + 1:x1 - 1] = hx('101528')

def bar(img, x0, y0, w, h, frac, col):
    img[y0:y0 + h, x0:x0 + w] = hx('181425')
    ww = int(round(w * max(0.0, min(1.0, frac))))
    if ww > 0:
        img[y0:y0 + h, x0:x0 + ww] = col
        img[y0:y0 + 1, x0:x0 + ww] = np.minimum(255, np.asarray(col, float) * 1.3 + 30)
        img[y0 + h - 1:y0 + h, x0:x0 + ww] = np.asarray(col, float) * 0.6

def parcel(img, x, y, sz, col, a):
    """공기 한 덩이(이 편의 표시): 테두리 있는 네모, 박마다 '툭'."""
    s = max(2, int(round(sz * (1 + 0.35 * a))))
    x = int(round(x)); y = int(round(y))
    img[y - s - 2:y + s + 3, x - s - 2:x + s + 3] = INK
    img[y - s - 1:y + s + 2, x - s - 1:x + s + 2] = WHT
    img[y - s:y + s + 1, x - s:x + s + 1] = col
    img[y - s:y - s + 1, x - s:x + s + 1] = np.minimum(255, np.asarray(col, float) * 1.3 + 40)

# =====================================================================
# 기체 알갱이(상태 없이 위상의 함수)
# =====================================================================
def _h(i, k): return hash01(np.asarray(i, float), k)
# 코어 길(x, 안 r, 바깥 r, 색 단계): 0 찬 공기 1 저압 2 고압 3 불 4 터빈 5 배기
CORE_ST = [(-1300, 0, 430, 0), (-460, 0, 430, 0), (0, 300, 455, 0), (300, 342, 455, 1), (570, 350, 428, 1), (760, 215, 298, 2),
           (1340, 230, 250, 2), (1430, 255, 355, 3), (1640, 272, 358, 3), (1840, 280, 372, 4), (2500, 302, 488, 4),
           (2760, 120, 466, 5), (3300, 0, 470, 5)]
CORE_W = [1.2, 0.8, 0.5, 0.6, 0.5, 1.5, 0.4, 0.9, 0.5, 1.3, 0.5, 1.4]       # 칸마다 걸리는 시간(압축기에서 느려짐)
BYP_ST = [(-1300, 450, 930), (-300, 460, 940), (0, 470, 975), (300, 505, 970), (600, 590, 960), (1450, 605, 945), (2300, 580, 950)]
BYP_W = [1.0, 0.5, 0.45, 0.45, 1.0, 0.7]
def _path(st, w, s, u):
    w = np.asarray(w, float); cw = np.concatenate([[0], np.cumsum(w)]) / w.sum()
    i = np.clip(np.searchsorted(cw, s, side='right') - 1, 0, len(w) - 1)
    k = (s - cw[i]) / (cw[i + 1] - cw[i])
    a = np.asarray(st, float)
    x = a[i, 0] + (a[i + 1, 0] - a[i, 0]) * k
    ri = a[i, 1] + (a[i + 1, 1] - a[i, 1]) * k; ro = a[i, 2] + (a[i + 1, 2] - a[i, 2]) * k
    r = ri + (ro - ri) * (0.12 + 0.76 * u)
    stg = a[i, 3].astype(int) if a.shape[1] > 3 else np.zeros(len(s), int)
    return x, r, stg

def gas_core(clock, n=150):
    i = np.arange(n); s = (clock + _h(i, 1)) % 1.0
    x, r, stg = _path(CORE_ST, CORE_W, s, _h(i, 2))
    al = math.pi + _h(i, 3) * math.pi + s * 1.5        # 뒤쪽 반(z<0)에서 살짝 소용돌이
    P = np.stack([x, r * np.cos(al), r * np.sin(al)], 1)
    return P, stg, s

def gas_byp(clock, n=220):
    i = np.arange(n); s = (clock * 1.15 + _h(i, 11)) % 1.0
    x, r, _ = _path(BYP_ST, BYP_W, s, _h(i, 12))
    al = math.pi + _h(i, 13) * math.pi
    return np.stack([x, r * np.cos(al), r * np.sin(al)], 1), s

CORE_COL = np.array([hx('86c8f0'), hx('c0cbdc'), hx('ffffff'), hx('fee761'), hx('f77622'), hx('e4a672')])
BYP_COL = hx('2ce8f5')
def draw_gas(fr, P, cols, size=2, depth=True):
    keep = P[:, 2] <= 0.5
    if not keep.any(): return
    c_ = np.asarray(cols, float)
    if c_.ndim == 2: c_ = c_[keep]
    points(fr, P[keep] * US, c_, size, depth)

def flames(fr, B, k=1.0, n=220, size=3):
    """연소실 안 불꽃: 노즐마다 꼬리(위상으로 흔들림)."""
    i = np.arange(n); s = (B * 0.35 + _h(i, 31)) % 1.0
    a = math.pi + _h(i, 32) * math.pi
    r = 305 + (_h(i, 33) - 0.5) * 90 * (0.4 + s)
    x = COMB['x0'] + 15 + s * (COMB['x1'] - COMB['x0'] - 15)
    P = np.stack([x, r * np.cos(a), r * np.sin(a)], 1)
    C = np.where((s < 0.35)[:, None], hx('fffbe0'), np.where((s < 0.7)[:, None], hx('feae34'), hx('f77622')))
    sel = _h(i, 34) < k
    draw_gas(fr, P[sel], C[sel], size)

# =====================================================================
# 장면 조립
# =====================================================================
def engine(cx, thL, blur=False, ph=0.0, clip=CLIP, xs=None, back=True, standv=True, fan_on=True):
    """xs: 부품 소개 때 절개면 끝(x). x<xs 쪽만 반 단면, 그 뒤는 통째."""
    thH = thL * HP_RATIO
    ms = []
    if back: ms += cached('back', backdrop)
    if standv: ms += cached('stand', stand)
    if xs is None:
        ms += cached(('st', clip is None), lambda: statics(clip))
    else:
        A = cached(('st', False), lambda: statics(CLIP)); Bw = cached(('st', True), lambda: statics(None))
        for a, b in zip(A, Bw):
            ms.append(a.copy(clip=[((0, 0, 1), 0.0), ((1, 0, 0), xs)]))
            ms.append(b.copy(clip=[((-1, 0, 0), -xs)], cap=a.cap))
    ms += cached('stators', stators)
    ms.append(cached('fuel', fuel_nozzles))
    ms += [m.xf(Rx(thL)) for m in cached('lprows', lambda: spool_split('lp'))]
    ms += [m.xf(Rx(thH)) for m in cached('hprows', lambda: spool_split('hp'))]
    lp, hp = shafts(thL, thH); ms += lp + hp
    ms += spinner(thL)
    if fan_on: ms += fan_blades(thL, blur, ph, clip=None if (blur or (xs is not None and xs < 200)) else CLIP)
    return ms

# =====================================================================
# 구간 그림
# =====================================================================
def draw_open(cx, ph, B):
    """여는 장면(실제 속도, 1박 주기). ph: 박 안 위상 0~1 → 끝 1박과 이음새 없이 반복."""
    cam = camof(SHOT['open'])
    ms = engine(cx, -2 * math.pi * ph * 0.25, blur=True, ph=ph)
    fr = rend(ms, cam); bg_dots(fr, 0)
    # 실제 흐름: 1박에 여러 번 지나가 줄무늬처럼
    for kk in (0.0, 0.02, 0.04):
        P, stg, _ = gas_core(ph * 3 - kk, 150); draw_gas(fr, P, CORE_COL[stg] * (1 - kk * 8), 2 if kk == 0 else 1)
        Pb, _ = gas_byp(ph * 3 - kk, 220); draw_gas(fr, Pb, BYP_COL * (1 - kk * 8), 2 if kk == 0 else 1)
    flames(fr, ph * 8)
    img = fr.col
    a = accent(cx)
    if a > 0.12:
        x, y = P2(cam, (60, -700, -400)); star(img, x, y, 3 + 7 * a)
    x, y = P2(cam, (-760, 0, 0)); ptext(img, '공기', x - 4, y - 30, hx('86c8f0'), 11, box=True, center=True)
    x, y = P2(cam, (3000, 0, 0)); ptext(img, '배기', x, y + 18, hx('f77622'), 11, box=True, center=True)
    tag_at(cx, 380)
    return img

def draw_real(cx):
    ph = (cx.u / cx.beat) % 1.0
    return draw_open(cx, ph, gbeat(cx))

PARTS_XS = [-900, 240, 600, 1360, 1655, 1845, 2560, 3200]          # 박마다 절개면 끝
PARTS_PT = [(0, 1150, 0), (60, 700, -300), (420, 400, -150), (1060, 260, -120), (1520, 300, -150), (1750, 320, -150),
            (2200, 420, -150), (2900, 150, -80)]
def draw_parts(cx):
    B = gbeat(cx); db = B - SEG_B0['parts']; k = min(7, int(db)); f = db - k
    xs = PARTS_XS[k] if k == 0 else PARTS_XS[k - 1] + (PARTS_XS[k] - PARTS_XS[k - 1]) * eo(f, 3.0)
    thL = fan_angle(cx)
    sh = shot_move(SHOT['side'], ((min(7.0, max(0.0, sdb(cx) - 0.5)) - 3.5) * 60.0, 0, 0))   # 박마다 툭 대신 일정하게 천천히 옆으로
    cam = camof(sh)
    ms = engine(cx, thL, xs=xs)
    fr = rend(ms, cam); bg_dots(fr, B)
    if k >= 2:
        P, stg, s = gas_core(B / 8.0, 110); sel = P[:, 0] < xs; draw_gas(fr, P[sel], CORE_COL[stg[sel]], 1)
    img = fr.col
    a = accent(cx)
    x, y = P2(cam, PARTS_PT[k])
    if a > 0.12: star(img, x, y, 3 + 7 * a); burst(img, x, y, 1 - a, n=8, r0=6, r1=16)
    # 자르는 선(노란 점선) — 박마다 뒤로
    x0, y0 = P2(cam, (xs, 1250, 0)); x1, y1 = P2(cam, (xs, -1250, 0))
    if 4 < x0 < 266: line2(img, x0, y0, x1, y1, hx('fee761'), dash=3)
    if k == 1:
        xa, ya = P2(cam, (-150, R_FAN, 0)); xb, yb = P2(cam, (-150, -R_FAN, 0))
        xa = xb = min(xa, xb) - 6
        for o in (1, 0):
            c_ = INK if o else hx('fee761')
            line2(img, xa + o, ya, xb + o, yb, c_); line2(img, xa - 4, ya + o, xa + 4, ya + o, c_); line2(img, xb - 4, yb + o, xb + 4, yb + o, c_)
        ptext(img, '1.98m', xa + 2, (ya + yb) / 2 - 6, hx('fee761'), 11, box=True, center=True)
    if k == 7:
        xa, ya = P2(cam, (-785, -1250, 0)); xb, yb = P2(cam, (3050, -1250, 0))
        for o in (1, 0):
            c_ = INK if o else hx('fee761'); line2(img, xa, ya + o, xb, yb + o, c_)
        ptext(img, '약 3.8m (덮개 포함)', (xa + xb) / 2, ya + 4, hx('fee761'), 11, box=True, center=True)
    tag_at(cx, 168, 150 if k < 4 else 8)
    return img

def draw_suck(cx):
    B = gbeat(cx); db = B - SEG_B0['suck']; k = min(7, int(db)); a = accent(cx)
    thL = fan_angle(cx)
    cam = gcm(SHOT['fan'], zoom_shot(SHOT['fan'], 0.84), sdb(cx) / 4)   # 박마다 4%씩 툭 대신 0~4박 동안 천천히 다가감
    ms = engine(cx, thL)
    fr = rend(ms, cam); bg_dots(fr, B)
    clock = B / 10.0
    P, stg, s = gas_core(clock, 120); sel = P[:, 0] < 900; draw_gas(fr, P[sel], CORE_COL[stg[sel]], 2)
    Pb, sb = gas_byp(clock, 260); draw_gas(fr, Pb, BYP_COL, 2)
    img = fr.col
    # 박마다 공기 덩이: 앞 4박은 팬으로 빨려 들어옴, 뒤 4박은 갈림목에서 갈라짐(11:1 계산판)
    if db < 4:
        xs_ = [-1100, -800, -450, -150, 120][k:k + 2]; f = eo(db - k, 3.0)
        px = xs_[0] + (xs_[1] - xs_[0]) * f
        x, y = P2(cam, (px, 620, -200)); parcel(img, x, y, 4, hx('86c8f0'), a)
        if a > 0.12: star(img, x + 10, y - 8, 2 + 5 * a)
        x, y = P2(cam, (-700, 900, -200)); callout(img, '빨려 들어옴', x + 10, y - 26, x, y, hx('86c8f0'))
    else:
        j = k - 4
        x, y = P2(cam, SPLIT + (0,)); x2, y2 = P2(cam, (SPLIT[0], SPLIT[1], 0))
        x, y = P2(cam, (SPLIT[0], SPLIT[1], 0)); callout(img, '갈림목', x - 40, y + 34, x, y, hx('fee761'))
        if a > 0.12: star(img, x, y, 3 + 6 * a)
        # 계산판: 12칸 중 11칸 파랑(바깥), 1칸 노랑(엔진 속). 박마다 3칸씩 참
        panel(img, 22, 336, 248, 394)
        ptext(img, '바깥 11 : 속 1', 135, 341, hx('fee761'), 11, box=False, center=True)
        nfill = min(12, 3 * (j + 1))
        for q in range(12):
            bx = 30 + q * 18; by = 360
            col = hx('2ce8f5') if q < 11 else hx('feae34')
            img[by:by + 12, bx:bx + 14] = hx('181425')
            if q < nfill:
                img[by:by + 12, bx:bx + 14] = col; img[by:by + 1, bx:bx + 14] = np.minimum(255, col * 1.3 + 30)
        ptext(img, '92% 바깥', 70, 377, hx('2ce8f5'), 9, box=False, center=True)
        ptext(img, '8% 속', 222, 377, hx('feae34'), 9, box=False, center=True)
    tag_at(cx, 168, 150)
    return img

HPC_PTS = [(x0 + x1) / 2 for (x0, x1) in hpc_rows()]
def draw_squeeze(cx):
    B = gbeat(cx); db = B - SEG_B0['squeeze']; k = min(7, int(db)); f = db - k; a = accent(cx)
    thL = fan_angle(cx)
    # 덩이 위치(저압 압축기 끝 → 고압 압축기 10단을 8박에): 카메라도 박마다 한 칸 따라감
    st = [560, 700] + [HPC_PTS[i] for i in (1, 3, 4, 5, 6, 7, 9)]
    px = st[k] + (st[k + 1] - st[k]) * eo(f, 3.0)
    pc = float(path_smooth(st, sdb(cx))[0])   # 카메라는 덩이를 박마다 툭 따라가지 않고 2박 폭으로 고르게 따라감
    sh = shot_move(SHOT['hpc'], ((pc - 1000) * 0.35, 0, 0))
    cam = camof(sh)
    ms = engine(cx, thL)
    fr = rend(ms, cam); bg_dots(fr, B)
    P, stg, s = gas_core(B / 16.0, 170); sel = (P[:, 0] > 300) & (P[:, 0] < 1500); draw_gas(fr, P[sel], CORE_COL[stg[sel]], 2)
    img = fr.col
    hr, tr = hpc_r(px) if px > 760 else lpc_r(px)
    x, y = P2(cam, (px, (hr + tr) / 2, -40))
    pr = 40 ** ((min(db, 8.0)) / 8.0)
    sz = max(2.0, 7.0 / pr ** 0.25)
    parcel(img, x, y, sz, hx('c0cbdc') if k < 4 else hx('fee761'), a)
    if a > 0.12: star(img, x, y - 14, 2 + 6 * a, hx('a8f0a0'))
    # 압력 계기: 박마다 한 칸(40^(k/8))
    panel(img, 30, 338, 240, 394)
    prk = 40 ** ((k + 1) / 8.0)
    ptext(img, '압력', 62, 346, hx('86c8f0'), 11, box=False, center=True)
    ptext(img, f'x{prk:.0f}' if prk >= 10 else f'x{prk:.1f}', 62, 366, WHT, 11, box=False, center=True)
    for q in range(8):
        bx = 100 + q * 17; hgt = int(6 + 34 * (q + 1) / 8)
        img[386 - hgt:386, bx:bx + 12] = hx('181425')
        if q <= k:
            col = hx('63c74d') if q < 7 else hx('fee761')
            img[386 - hgt:386, bx:bx + 12] = col; img[386 - hgt:385 - hgt + 2, bx:bx + 12] = np.minimum(255, col * 1.3 + 30)
    # 확대경: 덩이가 있는 날개 줄을 약 3배로(돌이 날개 + 고정 날개 + 눌리는 알갱이)
    ish = oshot((px, (hr + tr) / 2, -40), 0, 14.4775, 95.0)
    icam = Cam(np.asarray(ish[0]) * US, np.asarray(ish[1]) * US, fov=ish[2], W=84, H=84)
    ifr = rend(ms, icam)
    Pi, sgi, _ = gas_core(B / 16.0, 400); seli = np.abs(Pi[:, 0] - px) < 80; draw_gas(ifr, Pi[seli], CORE_COL[sgi[seli]], 2)
    magnifier(img, ifr.col, 208, 232, 34, src_xy=(x, y))
    ptext(img, '확대', 208, 270, hx('fee761'), 9, box=True, center=True)
    x2, y2 = P2(cam, (HPC_X0 + 30, 300, -30))
    if db < 4: callout(img, '도는 날개 + 고정 날개', 80, 215, x2, y2, hx('a8f0a0'))
    else:
        x3, y3 = P2(cam, (1200, 128, 0)); callout(img, '고압축 19,391rpm', 80, 215, x3, y3, hx('2ce8f5'))
    tag_at(cx, 168, 8)
    return img

def draw_bang(cx):
    B = gbeat(cx); db = B - SEG_B0['bang']; k = min(7, int(db)); f = db - k; a = accent(cx)
    thL = fan_angle(cx)
    cam = gcm(SHOT['comb'], zoom_shot(SHOT['comb'], 0.85), sdb(cx) / 5)   # 박마다 3%씩 툭 대신 0~5박 동안 천천히
    ms = engine(cx, thL)
    fr = rend(ms, cam); bg_dots(fr, B)
    P, stg, s = gas_core(B / 16.0, 200); sel = (P[:, 0] > 1100) & (P[:, 0] < 2000); draw_gas(fr, P[sel], CORE_COL[stg[sel]], 2)
    flames(fr, B * 2.0, 1.0 if db >= 1 else 0.35 + 0.65 * eo(db, 2), n=700, size=4)
    img = fr.col
    # 박마다 노즐 하나가 '펑'(뒤쪽 반 노즐을 차례로)
    nz = [kk for kk in range(19) if math.sin(2 * math.pi * kk / 19) <= 0.1]
    q = nz[(k * 3) % len(nz)]; al = 2 * math.pi * q / 19
    x, y = P2(cam, (COMB['x0'] - 10, 300 * math.cos(al), 300 * math.sin(al)))
    if a > 0.12: star(img, x, y, 3 + 7 * a, hx('fffbe0')); burst(img, x, y, 1 - a, n=10, r0=5, r1=16, col=hx('f77622'))
    # 덩이: 불붙어 커짐
    px = COMB['x0'] + 20 + (COMB['x1'] - COMB['x0'] - 40) * min(1.0, (db + eo(f, 3) * 0.0) / 8)
    x2, y2 = P2(cam, (px, 305, -60)); parcel(img, x2, y2, 3 + 3 * min(1, db / 3), hx('f77622') if db >= 1 else hx('fee761'), a)
    xn, yn = P2(cam, (COMB['x0'] - 25, 0, -380)); callout(img, '연료 노즐 19개', 70, 186, xn, yn, hx('c0cbdc'))
    if db >= 4:
        xt, yt = P2(cam, (1580, 300, -60)); callout(img, '약 1,500°C 이상', 190, 382, xt, yt, hx('feae34'))
    tag_at(cx, 168, 150)
    return img

def draw_blow(cx):
    B = gbeat(cx); db = B - SEG_B0['blow']; k = min(7, int(db)); f = db - k; a = accent(cx)
    thL = fan_angle(cx)
    cam = gcm(SHOT['turb'], SHOT['shafts'], (sdb(cx) - 4) / mv_beats(cx))   # 4박부터 2박 동안 천천히 물러남
    ms = engine(cx, thL)
    fr = rend(ms, cam); bg_dots(fr, B)
    P, stg, s = gas_core(B / 8.0, 200); sel = P[:, 0] > 1300; draw_gas(fr, P[sel], CORE_COL[stg[sel]], 2)
    flames(fr, B * 2.0)
    img = fr.col
    if db < 4:
        # 박마다 덩이가 터빈 한 줄씩 밀고 지나감 → 그 줄에 별
        rows = [(1700, 330), (1795, 340), (1990, 380), (2190, 420)]
        x, y = P2(cam, (rows[k][0], rows[k][1], -120)); parcel(img, x - 6, y, 3, hx('f77622'), a)
        if a > 0.12: star(img, x, y, 3 + 7 * a, hx('feae34')); burst(img, x, y, 1 - a, n=10, r0=5, r1=15, col=hx('f77622'))
        x1, y1 = P2(cam, (1740, 360, -40)); callout(img, '고압 터빈 2단', 70, 186, x1, y1, hx('f77622'))
        x2, y2 = P2(cam, (2250, 470, -40)); callout(img, '저압 터빈 7단', 200, 186, x2, y2, hx('e43b44'))
        xe, ye = P2(cam, (2950, 300, -100)); callout(img, '배기', 220, 380, xe, ye, hx('e4a672'))
    else:
        # 축 두 개를 박마다 번갈아 빛냄: 보라(팬↔저압 터빈) / 하늘(압축기↔고압 터빈)
        which = k % 2
        if which == 0:
            pts = [(2300, 0, -60), (1200, 0, -60), (100, 0, -60)]; col = hx('f6757a'); lab = '안쪽 축: 저압 터빈 → 팬'
        else:
            pts = [(1750, 0, -115), (1300, 0, -115), (850, 0, -115)]; col = hx('2ce8f5'); lab = '바깥 축: 고압 터빈 → 압축기'
        qq = [P2(cam, p) for p in pts]
        for (u0, u1) in zip(qq[:-1], qq[1:]): thick_arrow(img, u0[0], u0[1] - 10, u1[0], u1[1] - 10, col, 5)
        if a > 0.12: star(img, qq[-1][0], qq[-1][1] - 10, 3 + 7 * a, col)
        ptext(img, lab, 135, 372, col, 11, box=True, center=True)
        ptext(img, '고압축은 5배 빨리 돈다', 135, 348, WHT, 9, box=False, center=True)
    tag_at(cx, 168, 150)
    return img

def draw_twist(cx):
    B = gbeat(cx); db = B - SEG_B0['twist']; k = min(11, int(db)); f = db - k; a = accent(cx)
    thL = fan_angle(cx)
    cam = gcm(SHOT['wide'], SHOT['tip'], (sdb(cx) - 8) / mv_beats(cx))   # 8박부터 2박 동안 천천히 날개 끝으로
    ms = engine(cx, thL)
    fr = rend(ms, cam); bg_dots(fr, B)
    clock = B / 4.0
    P, stg, s = gas_core(clock, 150); draw_gas(fr, P, CORE_COL[stg], 2)
    Pb, sb = gas_byp(clock, 260); draw_gas(fr, Pb, BYP_COL, 2)
    flames(fr, B * 2.0)
    img = fr.col
    if db < 4:
        # 추력 막대: 박마다 자람(바깥 80 / 속 20)
        g = min(1.0, (k + eo(f, 3.0)) / 3.0)
        panel(img, 16, 330, 254, 396)
        ptext(img, '바깥 바람(팬)', 22, 337, hx('2ce8f5'), 9, box=False)
        bar(img, 22, 350, int(226 * 0.8), 12, g, hx('2ce8f5'))
        ptext(img, f'{int(round(80 * g))}%', 22 + int(226 * 0.8 * g) + 4, 351, WHT, 11, box=False)
        ptext(img, '엔진 속 불(배기)', 22, 367, hx('f77622'), 9, box=False)
        bar(img, 22, 380, int(226 * 0.8), 10, 0.25 * g, hx('f77622'))
        ptext(img, f'{int(round(20 * g))}%', 22 + int(226 * 0.2 * g) + 4, 380, WHT, 11, box=False)
        x, y = P2(cam, (1300, 780, -300))
        if a > 0.12: star(img, x, y, 3 + 7 * a, hx('2ce8f5'))
    elif db < 8:
        # 에너지 길: 불 → 저압 터빈 → 안쪽 축 → 팬 (박마다 한 칸)
        stops = [(1530, 300, -100), (2200, 400, -100), (1100, 0, -60), (100, 700, -300)]
        j = k - 4; qq = [P2(cam, p) for p in stops]
        for q in range(j):
            thick_arrow(img, qq[q][0], qq[q][1], qq[q + 1][0], qq[q + 1][1], hx('fee761'), 6)
        if a > 0.12: star(img, qq[j][0], qq[j][1], 3 + 7 * a, hx('fee761')); burst(img, qq[j][0], qq[j][1], 1 - a, n=8, r0=5, r1=14, col=hx('fee761'))
        for q in range(j + 1): ptext_on(img, ['1 불', '2 저압 터빈', '3 안쪽 축', '4 팬!'][q], qq[q][0], qq[q][1] + 12, hx('fee761') if q == j else hx('c0cbdc'))
    else:
        # 날개 끝 속도: 계산 막대(404m/s vs 소리 340m/s), 박마다 자람
        g = min(1.0, (k - 8 + eo(f, 3.0)) / 2.0)
        panel(img, 16, 330, 254, 396)
        ptext(img, '팬 끝', 22, 338, hx('fee761'), 11, box=False)
        bar(img, 66, 338, 150, 12, g * 404 / 420, hx('fee761'))
        ptext(img, f'{int(round(404 * g))}m/s', 220, 339, WHT, 9, box=False, center=True)
        ptext(img, '소리', 22, 366, hx('c0cbdc'), 11, box=False)
        bar(img, 66, 366, 150, 12, g * 340 / 420, hx('8b9bb4'))
        ptext(img, f'{int(round(340 * g))}m/s', 220, 367, WHT, 9, box=False, center=True)
        al = 1.5 * math.pi + 0.3
        x, y = P2(cam, (60, R_FAN * math.cos(al), R_FAN * math.sin(al)))
        if a > 0.12: star(img, x, y, 3 + 7 * a); burst(img, x, y, 1 - a, n=10, r0=6, r1=18)
        callout(img, '날개 끝', x + 50, y - 30, x, y, hx('fee761'))
    tag_at(cx, 168, 150)
    return img

LOOP_PTS = [((-300, 600, -300), '흡입', hx('86c8f0')), ((1060, 260, -100), '압축', hx('a8f0a0')),
            ((1530, 300, -100), '연소', hx('feae34')), ((2300, 420, -100), '배기', hx('f77622'))]
def draw_loop(cx):
    B = gbeat(cx); db = B - SEG_B0['loop']; k = min(7, int(db)); a = accent(cx)
    ph = (cx.u / cx.beat) % 1.0
    if db >= 4:
        return draw_open(cx, ph, B)          # 마지막 마디 = 여는 장면(같은 구도·같은 1박 주기) → 끝 1박 반복과 이어짐
    cam = camof(SHOT['open'])
    ms = engine(cx, -2 * math.pi * ph * 0.25, blur=True, ph=ph)
    fr = rend(ms, cam); bg_dots(fr, 0)
    P, stg, _ = gas_core(ph * 3, 150); draw_gas(fr, P, CORE_COL[stg], 2)
    Pb, _ = gas_byp(ph * 3, 220); draw_gas(fr, Pb, BYP_COL, 2)
    flames(fr, ph * 8)
    img = fr.col
    for q in range(k + 1):
        p, lab, col = LOOP_PTS[q]
        x, y = P2(cam, p)
        ptext_on(img, f'{q + 1} {lab}', x, y - 8, col)
        if q == k and a > 0.12: star(img, x, y + 10, 3 + 7 * a, col)
    tag_at(cx, 380)
    return img

DRAW = {'real': draw_real, 'parts': draw_parts, 'suck': draw_suck, 'squeeze': draw_squeeze, 'bang': draw_bang,
        'blow': draw_blow, 'twist': draw_twist, 'loop': draw_loop}

def draw3(cx):
    return DRAW[cx.seg['id']](cx)
