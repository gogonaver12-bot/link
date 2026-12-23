"""터보차저 편(2세대, 3D 도트). 승용차용 터보 절개도. 단위 1 = 1mm, 실제 비율(Garrett G25-550 기준):
압축기 휠 인듀서 48mm · 익스듀서 60mm(날개 6 + 보조 날개 6), 터빈 휠 인듀서 54mm · 익스듀서 49mm(날개 10),
최대 회전 185,000rpm, 웨이스트게이트 작동기 0.5bar. 축 지름 9mm, 저널 베어링 2개(오일 윤활).
축은 x(왼쪽 = 터빈·배기, 오른쪽 = 압축기·흡기), 축 중심 y=z=0. 절개는 z>0 반쪽을 잘라냄.
비트 beats/s-turbo 96bpm 16마디. CYCLE_BEATS=4 & slow=1: 축 한 바퀴 = 한 마디(180,000rpm의 1/7,500)."""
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
NEXT_TEXT = '다음 원리: 변기 물은 왜 한 번에 빠질까?'
RPM0 = 180000
REAL_PERIOD = 60 / RPM0          # 축 한 바퀴 = 1/3,000초
CYCLE_BEATS = 4                  # slow=1이면 한 바퀴가 한 마디 → 1/7,500 속도
BPM = 96.0
BEAT = 60 / BPM
BOOST_MAX = 0.5                  # 작동기 0.5bar(G25-550 기본)

TC = {'th': (190, 74, 47), 'tw': (215, 118, 67), 'shaft': (104, 56, 108), 'chra': (90, 105, 136), 'cw': (47, 109, 184),
      'ch': (58, 68, 102), 'wg': (228, 59, 68), 'oil': (200, 130, 30), 'hot': (210, 80, 40), 'cool': (18, 120, 170), 'ok': (62, 137, 72)}
SEGMENTS = [
    dict(id='real', bars=1, slow=0.25, label='실제 속도', sub='180,000rpm · 터보차저',
         caps=[(0, '터보는 1초에', '3,000바퀴!', '3,000 turns every second')]),
    dict(id='parts', bars=2, slow=1, sub='부품 · 분해도(실제 비율)',
         caps=[(0, '배기 쪽엔 터빈', '공기 쪽엔 압축기', 'Turbine: exhaust · Compressor: air'),
               (4, '두 바퀴가', '한 축에 붙어 돈다', 'Two wheels, one shaft')],
         tags=[(0, 1, '터빈 하우징|TURBINE HOUSING', TC['th']), (1, 2, '터빈 휠 + 축|TURBINE WHEEL', TC['tw']),
               (2, 3, '베어링 하우징|BEARINGS + OIL', TC['chra']), (3, 4, '압축기 휠|COMPRESSOR WHEEL', TC['cw']),
               (4, 5, '압축기 하우징|COMPRESSOR HOUSING', TC['ch']), (5, 6, '웨이스트게이트|WASTEGATE', TC['wg']),
               (6, 7, '압축기 휠 60mm|60 MM WHEEL', TC['cw']), (7, 8, '다시 조립|ASSEMBLED', TC['ok'])]),
    dict(id='turbine', bars=2, slow=1, sub='배기 쪽 · 터빈 절개',
         caps=[(0, '뜨거운 배기가', '터빈 날개를 민다', 'Hot exhaust pushes the blades'),
               (4, '버리던 열과 압력이', '바퀴를 돌린다', 'Wasted energy spins the wheel')],
         tags=[(0, 4, '배기 → 터빈|EXHAUST → TURBINE', TC['hot']), (4, 8, '축이 돈다|SHAFT SPINS', TC['shaft'])]),
    dict(id='comp', bars=2, slow=1, sub='공기 쪽 · 압축기 절개',
         caps=[(0, '같은 축 반대쪽', '압축기도 같이 돈다', 'Same shaft: compressor spins'),
               (4, '공기를 꾹 눌러', '엔진에 밀어 넣는다', 'Packs air into the engine')],
         tags=[(0, 4, '공기 빨아들임|AIR IN', TC['cool']), (4, 8, '눌린 공기 → 엔진|BOOST → ENGINE', TC['hot'])]),
    dict(id='wg', bars=3, slow=1, sub='부스트가 너무 세지면',
         caps=[(0, '계속 빨라지면?', '압력이 너무 세진다', 'Faster and faster: too much boost'),
               (4, '반전! 일부러', '배기를 버린다', 'Twist: dump exhaust on purpose'),
               (8, '0.5bar 넘으면', '문이 열려 비켜 간다', 'Over 0.5 bar the gate opens')],
         tags=[(0, 4, '부스트 ↑|BOOST RISING', TC['wg']), (4, 8, '문 열림|WASTEGATE OPEN', TC['wg']), (8, 12, '0.5bar 유지|HELD AT 0.5 BAR', TC['ok'])]),
    dict(id='ic', bars=2, slow=1, sub='인터쿨러 · 엔진까지',
         caps=[(0, '눌린 공기는', '약 76°C로 뜨겁다', 'Squeezed air: about 76°C'),
               (4, '식히면 같은 통에', '공기가 1.4배', 'Cooled: 1.4x the air per breath')],
         tags=[(0, 4, '뜨거운 공기|HOT AIR 76°C', TC['hot']), (4, 8, '식힌 공기|COOLED 40°C', TC['cool'])]),
    dict(id='lag', bars=2, slow=1, sub='밟는 순간 · 터보 랙',
         caps=[(0, '밟아도 바로는 아냐', '터빈이 빨라질 때까지', 'Turbo lag: it has to spool up'),
               (4, '다 돌면 그때', '힘이 확 몰려온다', 'Then the boost kicks in')],
         tags=[(0, 6, '터보 랙|TURBO LAG', TC['wg']), (6, 8, '부스트!|BOOST', TC['ok'])]),
    dict(id='loop', bars=2, slow=1, sub='터보 = 배기로 도는 풍차',
         caps=[(0, '버리던 배기로', '힘을 더 짜낸다', 'Wasted exhaust becomes power')]),
]
SFX = {
    'real': [(0.0, 'whoosh', 0.8), (0.5, 'hiss', 0.25)],                                  # 박마다 '휙'(1박 = 한 사이클)
    'parts': [(0.0, 'clunk', 0.7), (0.25, 'click', 0.65), (0.5, 'clunk', 0.6), (0.75, 'click', 0.65)],
    'turbine': [(0.0, 'hit', 0.55), (0.25, 'whoosh', 0.5), (0.5, 'hit', 0.45), (0.75, 'whoosh', 0.5)],
    'comp': [(0.0, 'whoosh', 0.6), (0.25, 'tick', 0.55), (0.5, 'whoosh', 0.5), (0.75, 'tick', 0.55)],
    'wg': [(0.0, 'hiss', 0.8), (0.25, 'click', 0.55), (0.5, 'buzz', 0.5), (0.75, 'click', 0.55)],
    'ic': [(0.0, 'tick', 0.55), (0.25, 'hiss', 0.35), (0.5, 'tick', 0.55), (0.75, 'hiss', 0.35)],
    'lag': [(0.0, 'clunk', 0.6), (0.25, 'buzz', 0.45), (0.5, 'hit', 0.6), (0.75, 'buzz', 0.5)],
    'loop': [(0.0, 'whoosh', 0.5), (0.25, 'tick', 0.4), (0.5, 'whoosh', 0.4), (0.75, 'tick', 0.4)],
}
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
    'thot':  ramp('181425', '3e2731', '5a3a3a', '733e39', 'b86f50', 'e4a672'),   # 터빈 하우징(주철, 열에 그을림)
    'tw':    ramp('262b44', '3e2731', '733e39', 'b86f50', 'e4a672', 'ead4aa'),   # 터빈 휠(내열 합금)
    'cw':    ramp('262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff'),   # 압축기 휠(알루미늄 가공면)
    'chs':   ramp('1e2230', '343a4e', '50586e', '737d96', '9ba6bc', 'd8e0ec'),   # 압축기 하우징(알루미늄 주물)
    'chra':  ramp('16181f', '262a34', '3c4250', '5c6474', '8a93a6', 'c0cbdc'),   # 베어링 하우징
    'shaft': ramp('262b44', '3a4466', '68386c', 'b55088', 'f6757a', 'ffffff'),   # 축(보라 강조)
    'brng':  ramp('2e1c06', '5a380c', '8a5a14', 'c08a24', 'e6ba48', 'fff0a0'),   # 저널 베어링(황동)
    'wg':    ramp('3a0a10', '6e1420', 'a22633', 'e43b44', 'f6757a', 'ffc0a8'),   # 웨이스트게이트(빨강 강조)
    'act':   ramp('3a2804', '6e4c08', 'a8780e', 'e0aa1c', 'ffd23c', 'fff4b0'),   # 작동기 통(노랑)
    'blur':  ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),   # 실제 속도 날개 잔상
    'blurt': ramp('181425', '3e2731', '5a3a3a', '733e39', 'b86f50', 'e4a672'),
    'pipe':  ramp('16181f', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),
    'hose':  ramp('08080c', '101016', '18181f', '262b44', '3a4466', '5a6988'),
    'icore': ramp('262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff'),
    'icw':   ramp('3e2731', '733e39', 'b86f50', 'd77643', 'e4a672', 'ead4aa'),
    'icc':   ramp('124e89', '2f6db8', '0099db', '86c8f0', 'c0cbdc', 'ffffff'),
    'filt':  ramp('3a0a10', '6e1420', 'a22633', 'e43b44', 'f6757a', 'ffc0a8'),
    'block': ramp('1e2230', '343a4e', '50586e', '737d96', '9ba6bc', 'd8e0ec'),
    'cutc':  ramp('1a2a4a', '24406a', '345c8e', '86c8f0', '6a9cd0', 'c8e0ff'),
    'cuth':  ramp('3e2731', '5a3a3a', '733e39', 'e4a672', 'b86f50', 'ead4aa'),
    'wall':  ramp('0a0d1e', '10152c', '161d3a', '1e2748', '28335a', '384676'),
    'mat':   ramp('080b18', '0e1326', '141b34', '1a2442', '222e54', '2e3c6a'),
})
M['_shiny'] = set(MATS['_shiny']) | {'cw', 'shaft', 'chs', 'brng', 'tw'}

# =====================================================================
# 도형 도우미(축 = x)
# =====================================================================
AX = Rz(-math.pi / 2)            # lathe y축 → x축 (프로필 (r, x))
def axm(m, x0=0.0, th=0.0):
    return m.xf(chain(T(x0, 0, 0), Rx(th), AX))
def ring_x(r_in, r_out, x0, x1, n, mat, th=0.0, **kw):
    return axm(lathe([(r_in, x0), (r_out, x0), (r_out, x1), (r_in, x1), (r_in, x0)], n, mat, close=False, **kw), 0.0, th)
def prof_x(prof, n, mat, th=0.0, **kw):
    return axm(lathe(list(prof) + [prof[0]], n, mat, close=False, **kw), 0.0, th)
def solid_x(prof, n, mat, th=0.0, **kw):
    return axm(lathe(prof, n, mat, close=True, **kw), 0.0, th)
def cyl_ax(r, x0, x1, n, mat, **kw):
    return axm(cyl(r, x1 - x0, n, mat, y0=0, **kw), x0)
def c_shell(xc, R, a_out, a_in, gap_deg, n=40, mat='chs', **kw):
    """볼류트(달팽이관) 단면 C자 껍데기: (r,x) 평면 원(중심 R, xc)을 바퀴 쪽(작은 r 쪽)만 틈을 두고 돌림."""
    g = math.radians(gap_deg)
    a0, a1 = math.pi + g, 3 * math.pi - g
    outer = [(R + a_out * math.cos(a), xc + a_out * math.sin(a)) for a in np.linspace(a0, a1, 14)]
    inner = [(R + a_in * math.cos(a), xc + a_in * math.sin(a)) for a in np.linspace(a1, a0, 14)]
    return prof_x(outer + inner, n, mat, **kw)
def tube_y(x, z, y0, y1, r_out, r_in, n, mat, **kw):
    return tube(r_out, r_in, y1 - y0, n, mat, y0=y0, **kw).xf(T(x, 0, z))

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
                a = th0 + wrap(t) + side * thick / (2 * max(r, 1.0))
                V.append((x, r * math.cos(a), r * math.sin(a)))
    def vid(side, i, j): return (0 if side < 0 else n * (n_span + 1)) + i * (n_span + 1) + j
    F = []
    for side in (-1, 1):
        for i in range(n - 1):
            for j in range(n_span):
                a, b, c_, d = vid(side, i, j), vid(side, i + 1, j), vid(side, i + 1, j + 1), vid(side, i, j + 1)
                F += [(a, b, c_), (a, c_, d)]
    for i in range(n - 1):   # 날개 끝(tip)
        a, b, c_, d = vid(-1, i, n_span), vid(-1, i + 1, n_span), vid(1, i + 1, n_span), vid(1, i, n_span)
        F += [(a, b, c_), (a, c_, d)]
    for i in (0, n - 1):     # 앞전·뒷전
        for j in range(n_span):
            a, b, c_, d = vid(-1, i, j), vid(-1, i, j + 1), vid(1, i, j + 1), vid(1, i, j)
            F += [(a, b, c_), (a, c_, d)]
    return Mesh(V, F, mat, oid=oid)

_cache = {}
def cached(key, fn):
    if key not in _cache:
        if len(_cache) > 400: _cache.clear()
        _cache[key] = fn()
    return _cache[key]

# =====================================================================
# 치수(mm) — Garrett G25-550 비율
# =====================================================================
R_SH = 4.5                        # 축 반지름(지름 9)
CW_IND, CW_EXD = 24.0, 30.0       # 압축기 인듀서·익스듀서 반지름(48/60mm)
TW_IND, TW_EXD = 27.0, 24.5       # 터빈 인듀서·익스듀서 반지름(54/49mm)
CW_HUB = [(57.5, 6.8), (53, 7.1), (48, 7.9), (43, 9.4), (39, 11.4), (35, 14.6), (31.5, 19.5), (27.2, 29.8)]
CW_TIP = [(57.5, 24.0), (53, 24.15), (48, 24.5), (43, 25.2), (39, 26.1), (35.6, 27.3), (33, 28.7), (31.0, 30.0)]
TW_HUB = [(-27.8, 26.5), (-29.5, 20), (-32, 15.5), (-36, 12.5), (-40, 11), (-44, 10), (-48, 9.4), (-51, 9.0)]
TW_TIP = [(-33, 27.0), (-34.5, 26.6), (-36.5, 26.0), (-39, 25.4), (-42, 25.0), (-45, 24.7), (-48, 24.5), (-51, 24.5)]
C_VX, C_VR, C_VA, C_VI = 29.0, 50.0, 17.0, 13.0     # 압축기 볼류트 중심 x, 반지름, 바깥·안 반지름
T_VX, T_VR, T_VA, T_VI = -33.0, 52.0, 18.0, 14.0    # 터빈 볼류트
WG_HINGE = np.array([-64.5, 29.0])                  # 웨이스트게이트 힌지(x, y), 축은 z 방향
WG_PORT = np.array([-63.6, 38.0, -8.0])             # 우회 구멍 중심
WG_LEVER = 42.0
ACT_X0, ACT_X1, ACT_Y, ACT_Z = -30.0, 2.0, 71.0, -55.0
CLIP = ((0, 0, 1), 0.0)            # z>0 잘라냄(반 단면)

# =====================================================================
# 부품
# =====================================================================
def comp_wheel(th, dx=0.0, blur=False, t=0.0):
    hubp = [(5, 25.5), (29.8, 25.5), (29.8, 27.2), (19.5, 31.5), (14.6, 35), (11.4, 39), (9.4, 43), (7.9, 48), (7.1, 53), (6.6, 57.0), (4.5, 57.8), (0.05, 58.0)]
    ms = [solid_x(hubp, 32, 'cw', th, oid=40)]
    ms.append(axm(cyl(4.6, 4.5, 6, 'steel', y0=0, oid=41), 58.0, th))      # 휠 너트
    if blur:
        env = [(5.5, 27.2), (30.0, 27.2)] + [(r, x) for (x, r) in CW_TIP[::-1]] + [(6.0, 57.5)]
        off = (t * 977.0) % 1.0
        pat = lambda Pw, o=off: np.where(((np.arctan2(Pw[:, 2], Pw[:, 1]) * 6 / math.pi + o * 3 + Pw[:, 0] * 0.08) % 1) < 0.45, 0, -1)
        ms.append(solid_x(env, 32, 'blur', 0.0, oid=42, pattern=pat))
    else:
        wrap = lambda u: 0.75 * (1 - u) ** 2 - 0.18 * u ** 2
        for k in range(6):
            a = th + 2 * math.pi * k / 6
            ms.append(blade_mesh(CW_HUB, CW_TIP, wrap, 1.1, a, 'cw', 43))
            # 보조 날개(뒤쪽 60%만)
            ms.append(blade_mesh(CW_HUB[3:], CW_TIP[3:], lambda u: 0.75 * (1 - (0.4 + 0.6 * u)) ** 2 - 0.18 * (0.4 + 0.6 * u) ** 2, 1.0,
                                 a + math.pi / 6, 'cw', 43))
    if dx: ms = [m.xf(T(dx, 0, 0)) for m in ms]
    return ms

def turb_wheel(th, dx=0.0, blur=False, t=0.0, shaft=True):
    hubp = [(0.05, -53.5), (5, -53.2), (9.0, -51), (9.4, -48), (10, -44), (11, -40), (12.5, -36), (15.5, -32), (20, -29.5), (26.5, -27.8),
            (27, -27), (27, -25), (R_SH + 2.5, -25), (R_SH + 2.5, -22)]
    ms = [solid_x(hubp, 32, 'tw', th, oid=30)]
    if blur:
        env = [(9.5, -51)] + [(r, x) for (x, r) in TW_TIP[::-1]] + [(27.0, -28.0)]
        off = (t * 1013.0) % 1.0
        pat = lambda Pw, o=off: np.where(((np.arctan2(Pw[:, 2], Pw[:, 1]) * 5 / math.pi + o * 3 - Pw[:, 0] * 0.08) % 1) < 0.45, 0, -1)
        ms.append(solid_x(env, 32, 'blurt', 0.0, oid=32, pattern=pat))
    else:
        wrap = lambda u: -0.55 * u ** 2
        for k in range(10):
            ms.append(blade_mesh(TW_HUB, TW_TIP, wrap, 1.3, th + 2 * math.pi * k / 10, 'tw', 31))
    if shaft:
        ms.append(axm(cyl(R_SH, 82.0, 10, 'shaft', y0=0, oid=33, pattern=lambda Pw: np.where((np.floor(Pw[:, 0] / 3.0 + 50) % 2) == 0, 0, -1)), -22.0, th))
    if dx: ms = [m.xf(T(dx, 0, 0)) for m in ms]
    return ms

def chra(clip=CLIP, dx=0.0):
    cl = dict(clip=clip, cap='cut') if clip else {}
    ms = [prof_x([(7.5, -24), (31, -24), (31, -20), (26, -17), (26, 13), (31, 16), (31, 20), (7.5, 20)], 40, 'chra', oid=50, **cl)]
    for (x0, x1) in ((-16, -8), (5, 13)):
        ms.append(ring_x(R_SH + 0.15, 7.5, x0, x1, 20, 'brng', 0.0, oid=51, **(dict(clip=clip, cap='brng') if clip else {})))
    ms.append(ring_x(R_SH + 0.15, 12.0, 15.5, 18.5, 24, 'brng', 0.0, oid=52, **(dict(clip=clip, cap='brng') if clip else {})))   # 스러스트 베어링
    # 오일 들어가는 곳(위)·나가는 곳(아래)
    ms.append(tube_y(-2.0, 0.0, 25.0, 44.0, 7.0, 3.0, 12, 'steel', oid=53, **({'clip': clip, 'cap': 'cut'} if clip else {})))
    ms.append(cyl(9.0, 5.0, 6, 'steel', y0=44.0, oid=54).xf(T(-2.0, 0, 0)))
    ms.append(tube_y(-2.0, 0.0, -48.0, -25.0, 9.0, 5.0, 12, 'steel', oid=55, **({'clip': clip, 'cap': 'cut'} if clip else {})))
    # 열 차단판(터빈 쪽), 압축기 뒤판
    ms.append(ring_x(R_SH + 2.6, 36.0, -25.6, -24.6, 40, 'steel', 0.0, oid=56, **cl))
    ms.append(ring_x(7.5, 33.0, 20.0, 25.0, 40, 'chs', 0.0, oid=57, **(dict(clip=clip, cap='cutc') if clip else {})))
    if dx: ms = [m.xf(T(dx, 0, 0)) for m in ms]
    return ms

def oil_gallery():
    """단면에 보이는 오일 길(잘린 면 바로 앞 얇은 판)."""
    ms = [box(3.0, 18.0, 0.6, 'oil', oid=58).xf(T(-2.0, 16.5, 0.5))]
    ms.append(box(25.0, 2.6, 0.6, 'oil', oid=58).xf(T(-1.5, 9.0, 0.5)))
    return ms

def comp_housing(clip=CLIP, dx=0.0):
    cl = dict(clip=clip, cap='cutc') if clip else {}
    ms = [c_shell(C_VX, C_VR, C_VA, C_VI, 22, 48, 'chs', oid=60, **cl)]
    ms.append(prof_x([(31.2, 31), (29.3, 32.8), (28.0, 35), (26.9, 38), (25.9, 42), (25.1, 47), (24.6, 52), (24.5, 57.5), (25, 62), (25, 100),
                      (29, 100), (29, 64), (30, 56), (32, 46), (34, 38), (34, 31)], 48, 'chs', oid=61, **cl))
    ms.append(ring_x(30.8, 34.5, 23.6, 27.0, 40, 'chs', 0.0, oid=62, **cl))
    ms.append(ring_x(25, 32, 96, 100, 40, 'chs', 0.0, oid=63, **cl))          # 흡기 입구 턱
    # 출구: 볼류트 맨 뒤(z=-50)에서 접선 방향 위로
    ms.append(tube_y(C_VX, -C_VR, 6.0, 104.0, 15.0, 12.0, 16, 'chs', oid=64))
    ms.append(tube_y(C_VX, -C_VR, 98.0, 104.0, 17.5, 12.0, 16, 'chs', oid=65))
    if dx: ms = [m.xf(T(dx, 0, 0)) for m in ms]
    return ms

def turb_housing(clip=CLIP, dx=0.0):
    cl = dict(clip=clip, cap='cuth') if clip else {}
    ms = [c_shell(T_VX, T_VR, T_VA, T_VI, 22, 48, 'thot', oid=70, **cl)]
    ms.append(prof_x([(27.6, -33), (26.9, -36.5), (26.2, -39), (25.7, -42), (25.4, -45), (25.2, -48), (25.2, -51), (26, -56), (26, -62),
                      (30, -62), (30, -50), (33, -42), (35.5, -36), (35.5, -33)], 48, 'thot', oid=71, **cl))
    ms.append(ring_x(28.6, 35.0, -27.6, -24.2, 40, 'thot', 0.0, oid=72, **cl))
    ms.append(ring_x(26.0, 47.0, -63.0, -58.0, 48, 'thot', 0.0, oid=73, **cl))   # 출구 플랜지
    # 입구: 볼류트 맨 뒤에서 아래로(배기 다기관 쪽)
    ms.append(tube_y(T_VX, -T_VR, -100.0, -6.0, 16.0, 12.5, 16, 'thot', oid=74))
    ms.append(box(50, 6, 50, 'thot', oid=75).xf(T(T_VX, -103.0, -T_VR)))
    # 웨이스트게이트 구멍(검은 원)
    ms.append(axm(cyl(8.0, 0.8, 16, 'black', y0=0, oid=76), -63.8).xf(T(0, WG_PORT[1], WG_PORT[2])))
    if dx: ms = [m.xf(T(dx, 0, 0)) for m in ms]
    return ms

def wg_angle(d): return math.asin(min(0.95, d / WG_LEVER))
def wastegate(d, dx=0.0, dy=0.0):
    """d: 작동기 밀대가 터빈 쪽(-x)으로 나온 거리(mm). 플랩은 힌지(z축) 둘레로 열림."""
    ph = wg_angle(d)
    hx_, hy_ = WG_HINGE
    Mh = chain(T(hx_ + dx, hy_ + dy, 0), Rz(ph))
    ms = []
    flap = axm(cyl(9.5, 2.0, 18, 'wg', y0=0, oid=80), -1.0).xf(T(0, WG_PORT[1] - hy_, WG_PORT[2]))
    ms.append(flap.xf(Mh))
    ms.append(box(2.4, 12.0, 4.0, 'wg', oid=81).xf(chain(Mh, T(0.5, 4.5, WG_PORT[2]))))
    ms.append(cyl(2.4, 52.0, 8, 'steel', y0=-57.0, oid=82).xf(chain(T(hx_ + dx, hy_ + dy, 0), Rx(math.pi / 2), Ry(0))).xf(np.eye(4)))
    ms.append(box(4.0, WG_LEVER + 6, 5.0, 'wg', oid=83).xf(chain(Mh, T(0, WG_LEVER / 2, ACT_Z))))
    top = np.array([hx_ + dx - WG_LEVER * math.sin(ph), hy_ + dy + WG_LEVER * math.cos(ph)])
    # 밀대 + 작동기 통
    ms.append(axm(cyl(2.0, ACT_X0 - top[0], 8, 'steel', y0=0, oid=84), top[0]).xf(T(0, top[1], ACT_Z)))
    ms.append(axm(cyl(18.0, ACT_X1 - ACT_X0, 20, 'act', y0=0, oid=85), ACT_X0 + dx).xf(T(0, ACT_Y + dy, ACT_Z)))
    ms.append(axm(cyl(19.5, 3.0, 20, 'act', y0=0, oid=86), ACT_X0 + 12 + dx).xf(T(0, ACT_Y + dy, ACT_Z)))
    ms.append(box(8, 26, 6, 'steel', oid=87).xf(T(ACT_X0 + 16 + dx, ACT_Y - 22 + dy, ACT_Z + 4)))
    # 압력 호스(압축기 출구 → 작동기)
    ms.append(axm(cyl(3.2, 14.0, 8, 'hose', y0=0, oid=88), ACT_X1 + dx).xf(T(0, ACT_Y + dy, ACT_Z + 3)))
    return ms, top

def backdrop(s=1.0, cx=0.0):
    def wallp(Pw):
        gx = np.abs(((Pw[:, 0] / (110 * s)) + 0.5) % 1 - 0.5) < 0.02
        gy = np.abs(((Pw[:, 1] / (90 * s)) + 0.5) % 1 - 0.5) < 0.02
        return np.where(gx | gy, -2, 0)
    def matp(Pw):
        gx = (np.abs(((Pw[:, 0] / (50 * s)) + 0.5) % 1 - 0.5) < 0.03) | (np.abs(((Pw[:, 2] / (50 * s)) + 0.5) % 1 - 0.5) < 0.03)
        return np.where(gx, -2, -1)
    ms = [box(1700 * s, 1300 * s, 14 * s, 'wall', pattern=wallp, outline=False, oid=901).xf(T(cx, 380 * s, -260 * s))]
    ms.append(box(1700 * s, 14 * s, 1000 * s, 'mat', pattern=matp, outline=False, oid=900).xf(T(cx, -150 * s, 150 * s)))
    for i, x in enumerate((-330, -80, 170, 420)):
        ms.append(box(170 * s, 230 * s, 3 * s, 'win', emit=True, pattern=lambda Pw, ss=s: city(Pw / (80.0 * ss)), oid=910 + i, outline=False)
                  .xf(T(cx + x * s, 260 * s, -251 * s)))
        for ddx in (-88, 88):
            ms.append(box(8 * s, 246 * s, 10 * s, 'trim', oid=930 + i).xf(T(cx + (x + ddx) * s, 260 * s, -248 * s)))
        ms.append(box(186 * s, 10 * s, 16 * s, 'trim', oid=950 + i).xf(T(cx + x * s, 140 * s, -244 * s)))
    return ms

def stand():
    """작업대 받침(터보 플랜지를 받치는 받침대)."""
    ms = [box(60, 40, 70, 'trim', oid=960).xf(T(T_VX, -126, -T_VR)), box(36, 20, 36, 'trim', oid=961).xf(T(-2, -137, 0)),
          box(30, 75, 30, 'trim', oid=962).xf(T(60, -112, 0))]
    return ms

# =====================================================================
# 시간 → 상태
# =====================================================================
def eo(f, p=2.2):
    f = min(1.0, max(0.0, f)); return 1 - (1 - f) ** p

def gbeat(cx):
    sid = cx.seg['id']
    if sid == 'real': return cx.u / BEAT
    return SEG_B0[sid] + CYCLE_BEATS * cx.seg.get('slow', 1) * (cx.cyc + cx.ph)

def speed_f(B):
    """축 속도 / 180,000rpm."""
    w0 = SEG_B0['wg']; l0 = SEG_B0['lag']
    if w0 <= B < w0 + 12:
        b = B - w0
        if b < 4: return 1.0 + 0.12 * eo(b / 4, 1.5)
        if b < 6: return 1.12 - 0.12 * eo((b - 4) / 2, 1.6)
        return 1.0
    if l0 <= B < l0 + 8:
        b = B - l0
        if b < 0.6: return 0.22
        return 0.22 + 0.78 * min(1.0, ((b - 0.6) / 5.4) ** 1.7)
    return 1.0

def boost_at(B):
    w0 = SEG_B0['wg']; l0 = SEG_B0['lag']
    if w0 <= B < w0 + 12:
        b = B - w0
        if b < 4: return 0.5 + 0.28 * eo(b / 4, 1.4)
        if b < 6: return 0.78 - 0.28 * eo((b - 4) / 2, 1.6)
        return 0.5 + 0.02 * math.cos(math.pi * (b - 6))
    if l0 <= B < l0 + 8:
        return BOOST_MAX * max(0.0, (speed_f(B) - 0.22) / 0.78) ** 1.6
    return BOOST_MAX

def wg_open(B):
    """작동기 밀대 나온 거리 mm(0~14)."""
    w0 = SEG_B0['wg']
    if w0 <= B < w0 + 12:
        b = B - w0
        if b < 4: return 0.0
        if b < 6: return 14.0 * eo((b - 4) / 0.5, 2.5)
        return 9.0 + 3.0 * math.cos(math.pi * (b - 6))          # 박마다 조금씩 열고 닫으며 0.5bar 유지
    return 0.0

_ANG = {}
def shaft_angle(B):
    """축 회전각. 180,000rpm = 한 마디(4박)에 한 바퀴(1/7,500)."""
    key = round(B, 4)
    if key in _ANG: return _ANG[key]
    b0 = 4.0
    if B <= b0: v = 2 * math.pi * B / 4
    else:
        n = max(2, int((B - b0) / 0.02))
        g = np.linspace(b0, B, n + 1)
        f = np.array([speed_f(x) for x in g])
        v = 2 * math.pi * (b0 + np.trapezoid(f, g)) / 4
    if len(_ANG) > 5000: _ANG.clear()
    _ANG[key] = v
    return v

def flow_s(B):
    """기체 흐름 위상(박 단위 시계를 축 속도에 맞춰)."""
    return shaft_angle(B) / (2 * math.pi)

# =====================================================================
# 렌더
# =====================================================================
LIGHT_T = np.array([0.35, 0.8, 0.5]); LIGHT_T = LIGHT_T / np.linalg.norm(LIGHT_T)
US = 0.1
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

def oshot(target, yaw, elev, half, dist=3000.0):
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    fov = 2 * math.degrees(math.atan(half / dist))
    return (tuple(np.asarray(target, float) + d * dist), tuple(target), fov)

def lift_shot(sh, px, H=480):
    if not px: return sh
    e = np.asarray(sh[0], float); tg = np.asarray(sh[1], float); fv = sh[2]
    d = e - tg; dist = np.linalg.norm(d); f = -d / dist
    r = np.cross(f, (0.0, 1.0, 0.0)); r /= np.linalg.norm(r); up = np.cross(r, f)
    ortho = dist * math.tan(math.radians(fv) / 2); ppu = round((H / 2) / ortho * 2) / 2
    w = px / ppu
    return (tuple(e - up * w), tuple(tg - up * w), fv)

def drift(sh, t, ax=2.0, ay=1.5):
    e, tg, fv = sh
    o = np.array([ax * math.sin(t * 0.8), ay * math.sin(t * 0.61 + 1.0), 0.0])
    return (tuple(np.asarray(e) + o), tuple(np.asarray(tg) + o), fv)

def cam_lerp(a, b, k):
    return (tuple(lerp(a[0], b[0], k)), tuple(lerp(a[1], b[1], k)), float(lerp(a[2], b[2], k)))
def shot_move(sh, d):
    d = np.asarray(d, float); return (tuple(np.asarray(sh[0]) + d), tuple(np.asarray(sh[1]) + d), sh[2])

LIFT = -38
SHOT = {
    'open':  lift_shot(oshot((5.0, -5.0, 0.0), 45, 30, 170.0), LIFT - 6),
    'parts': lift_shot(oshot((0.0, 0.0, 0.0), 0, 14.4775, 150.0), LIFT),
    'turb':  lift_shot(oshot((-40.0, -10.0, -10.0), -45, 14.4775, 140.0), LIFT),
    'turbz': lift_shot(oshot((-44.0, 0.0, -8.0), -45, 14.4775, 96.0), LIFT),
    'comp':  lift_shot(oshot((45.0, -5.0, -10.0), 45, 14.4775, 140.0), LIFT),
    'compz': lift_shot(oshot((44.0, 2.0, -8.0), 45, 14.4775, 96.0), LIFT),
    'wg':    lift_shot(oshot((-30.0, 10.0, -20.0), -45, 30, 160.0), LIFT),
    'wgz':   lift_shot(oshot((-50.0, 35.0, -25.0), -45, 30, 100.0), LIFT),
    'lag':   lift_shot(oshot((0.0, 0.0, 0.0), -45, 30, 200.0), LIFT - 16),
    'wide':  lift_shot(oshot((10.0, -10.0, 0.0), 45, 30, 290.0), LIFT),
}
def camof(sh): return Cm(sh[0], sh[1], sh[2])
def us(sh): return (tuple(np.asarray(sh[0], float) * US), tuple(np.asarray(sh[1], float) * US), sh[2])
def gcm(a, b, k):
    """Cm 단위로 a→b 연속 이동(smoothstep, 끝점은 원래 도트 카메라)."""
    return glide_cam(us(a), us(b), k)
def sdb(cx): return cx.u / cx.beat   # 카메라용 매끈한 박(박 강세로 몰리지 않음)
def P2(cam, p):
    s, _ = cam.proj(np.asarray(p, float) * US); return float(s[0]), float(s[1])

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
        # 11px 굵은 글꼴은 5가 6처럼 보여서 숫자만 보통 글꼴을 한 칸 겹쳐 굵게(dp3_core와 같은 방식)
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

def bg_dots(fr, t):
    H, W = fr.col.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]; o = int(t * 15)
    m = (fr.oid == 0) & (((xx + o) % 14) == 0) & (((yy + o // 2) % 14) == 0)
    fr.col[m] = hx('1c2442')

def accent(cx): return math.exp(-cx.beat_since / 0.09)
def tag_at(cx, y, x=8): cx.tag_xy = (x, int(max(165, min(385, y))))

def gauge(img, x, y, r, val, mx, label, col, fmt, red=None):
    img[y - r - 6:y + 16, x - r - 6:x + r + 7] = INK
    img[y - r - 5:y + 15, x - r - 5:x + r + 6] = hx('181425')
    for k in range(11):
        a = math.pi + math.pi * k / 10
        c_ = hx('e43b44') if (red is not None and k / 10 >= red) else hx('8b9bb4')
        line2(img, x + (r - 4) * math.cos(a), y + (r - 4) * math.sin(a), x + r * math.cos(a), y + r * math.sin(a), c_)
    a = math.pi + math.pi * min(1.0, max(0.0, val / mx))
    for o in ((1, 0), (0, 1)):
        line2(img, x + o[0], y + o[1], x + (r - 6) * math.cos(a) + o[0], y + (r - 6) * math.sin(a) + o[1], INK)
    line2(img, x, y, x + (r - 6) * math.cos(a), y + (r - 6) * math.sin(a), col)
    line2(img, x, y - 1, x + (r - 6) * math.cos(a), y - 1 + (r - 6) * math.sin(a), col)
    img[y - 2:y + 3, x - 2:x + 3] = WHT
    ptext(img, label, x, y - r - 2 - 13, col, 11, box=False, center=True)
    ptext(img, fmt(val), x, y + 3, WHT, 9, box=False, center=True)

def gauge_panel(img, B, y=382, pedal=None):
    img[y - 46:y + 20, 14:256] = INK; img[y - 45:y + 19, 15:255] = hx('3a4466'); img[y - 44:y + 18, 16:254] = hx('101528')
    f = speed_f(B); bst = boost_at(B)
    gauge(img, 66, y, 24, RPM0 * f, 220000, '터보 rpm', hx('feae34'), lambda v: f'{int(round(v / 1000)):,}천', red=0.84)
    gauge(img, 204, y, 24, bst, 1.0, '부스트', hx('86c8f0'), lambda v: f'{v:.2f}bar', red=0.5)
    if pedal is not None:
        img[y - 30:y + 12, 126:144] = INK; img[y - 29:y + 11, 127:143] = hx('181425')
        hgt = int(38 * pedal); img[y + 10 - hgt:y + 11, 128:142] = hx('63c74d')
        ptext(img, '페달', 135, y - 42, hx('a8f0a0'), 9, box=False, center=True)

# =====================================================================
# 기체 알갱이(상태 없이 시간의 함수)
# =====================================================================
N_EX, N_AIR = 120, 120
def _h(i, k): return hash01(np.asarray(i, float), k)

def exhaust_pts(sclock, n=N_EX, bypass=0.0):
    """배기: 아래 입구관 → 볼류트를 돌며 → 터빈 날개 사이로 → 축 방향으로 빠짐. 반환 (P(n,3), 단계 0~2)."""
    i = np.arange(n); u1, u2, u3 = _h(i, 1), _h(i, 2), _h(i, 3)
    s = (sclock * 0.9 + _h(i, 4)) % 1.0
    P = np.zeros((n, 3)); st = np.zeros(n, int)
    a = s < 0.16
    k = s[a] / 0.16
    P[a] = np.stack([T_VX + (u1[a] - 0.5) * 18, -100 + k * 100, -T_VR + (u2[a] - 0.5) * 18], 1)
    b = (s >= 0.16) & (s < 0.48)
    k = (s[b] - 0.16) / 0.32
    al = -math.pi / 2 + k * 2 * math.pi * 0.95
    R = T_VR - 4 * k + (u1[b] - 0.5) * 16 * (1 - 0.6 * k)
    P[b] = np.stack([T_VX + (u2[b] - 0.5) * 16 * (1 - 0.5 * k), R * np.cos(al), R * np.sin(al)], 1); st[b] = 0
    c_ = (s >= 0.48) & (s < 0.62)
    k = (s[c_] - 0.48) / 0.14
    al = -math.pi / 2 + 2 * math.pi * 0.95 + k * 1.8 + u3[c_] * 0.6
    R = 33 - 20 * k + (u1[c_] - 0.5) * 6
    P[c_] = np.stack([-31 - 17 * k, R * np.cos(al), R * np.sin(al)], 1); st[c_] = 1
    d = s >= 0.62
    k = (s[d] - 0.62) / 0.38
    al = u3[d] * 2 * math.pi + k * 1.2
    R = 4 + 19 * np.sqrt(u1[d])
    P[d] = np.stack([-50 - k * 75, R * np.cos(al), R * np.sin(al)], 1); st[d] = 2
    if bypass > 0:
        # 우회: 일부가 웨이스트게이트 구멍으로 바로 빠짐
        sel = u2 < 0.45 * bypass
        k = (sclock * 1.6 + u3[sel]) % 1.0
        P[sel] = np.stack([WG_PORT[0] - 2 - k * 70, WG_PORT[1] + (u1[sel] - 0.5) * 10 + k * 14, WG_PORT[2] + (_h(i[sel], 7) - 0.5) * 10], 1)
        st[sel] = 3
    return P, st

def air_pts(sclock, n=N_AIR):
    """공기: 오른쪽 입구 → 압축기 날개 → 볼류트 → 위로(출구). 반환 (P, 단계 0 차가움 / 1 눌림)."""
    i = np.arange(n); u1, u2, u3 = _h(i, 11), _h(i, 12), _h(i, 13)
    s = (sclock * 0.9 + _h(i, 14)) % 1.0
    P = np.zeros((n, 3)); st = np.zeros(n, int)
    a = s < 0.3
    k = s[a] / 0.3
    al = u3[a] * 2 * math.pi; R = 3 + 19 * np.sqrt(u1[a])
    P[a] = np.stack([150 - 92 * k, R * np.cos(al), R * np.sin(al)], 1)
    b = (s >= 0.3) & (s < 0.45)
    k = (s[b] - 0.3) / 0.15
    al = u3[b] * 2 * math.pi + k * 2.0; R = 8 + 23 * k + (u1[b] - 0.5) * 5
    P[b] = np.stack([57 - 28 * k, R * np.cos(al), R * np.sin(al)], 1)
    c_ = (s >= 0.45) & (s < 0.8)
    k = (s[c_] - 0.45) / 0.35
    a0 = u3[c_] * 2 * math.pi + 2.0
    a1 = -math.pi / 2 + 2 * math.pi * np.ceil((a0 + math.pi / 2) / (2 * math.pi) + 0.5)
    al = a0 + (a1 - a0) * k
    R = 36 + 14 * k + (u1[c_] - 0.5) * 10 * k
    P[c_] = np.stack([C_VX + (u2[c_] - 0.5) * 12 * k, R * np.cos(al), R * np.sin(al)], 1); st[c_] = 1
    d = s >= 0.8
    k = (s[d] - 0.8) / 0.2
    P[d] = np.stack([C_VX + (u1[d] - 0.5) * 16, 4 + k * 120, -C_VR + (u2[d] - 0.5) * 16], 1); st[d] = 1
    return P, st

EXC = np.array([hx('fee761'), hx('f77622'), hx('be4a2f'), hx('feae34')])
def draw_gas(fr, P, st, cols, size=2, streak=None, depth=True):
    keep = P[:, 2] <= 0.5          # 잘라낸 앞쪽(z>0)은 그리지 않음
    P = P[keep]; st = st[keep]
    if len(P) == 0: return
    C = cols[np.clip(st, 0, len(cols) - 1)]
    if streak is not None:
        sv = streak[keep].copy(); sv[np.linalg.norm(sv, axis=1) > 30] = 0
        P2_ = P - sv
        for k in (0.33, 0.66):
            points(fr, (P * (1 - k) + P2_ * k) * US, C * 0.7, 1, depth)
    points(fr, P * US, C, size, depth)

# =====================================================================
# 장면 조립
# =====================================================================
def turbo(th, wg_d=0.0, clip=CLIP, explode=None, blur=False, t=0.0, back=True, standv=True, scale_bd=1.0):
    ex = explode or {}
    ms = []
    if back: ms += cached(('back', scale_bd), lambda: backdrop(scale_bd))
    if standv and not ex: ms += cached('stand', stand)
    ms += cached(('th', ex.get('th', 0.0), clip is None), lambda: turb_housing(clip, ex.get('th', 0.0)))
    ms += turb_wheel(th, ex.get('tw', 0.0), blur, t)
    ms += cached(('chra', ex.get('chra', 0.0), clip is None), lambda: chra(clip, ex.get('chra', 0.0)))
    if clip is not None and not ex: ms += cached('oilg', oil_gallery)
    ms += comp_wheel(th, ex.get('cw', 0.0), blur, t)
    ms += cached(('ch', ex.get('ch', 0.0), clip is None), lambda: comp_housing(clip, ex.get('ch', 0.0)))
    wgm, top = wastegate(wg_d, ex.get('wgx', 0.0), ex.get('wgy', 0.0))
    ms += wgm
    return ms, top

# =====================================================================
# 구간 그림
# =====================================================================
def draw_real(cx):
    u, t = cx.u, cx.t
    sh = SHOT['open']
    k = u / cx.seg_len
    cam = Cm(*drift(sh, t * 0.3, 1.2, 0.9)[:2], fov=sh[2] * (1 - 0.05 * eo(k)))
    ms, _ = turbo(0.0, blur=True, t=t)
    fr = rend(ms, cam); bg_dots(fr, t)
    # 실제 흐름: 1초에 수백 번 지나가서 줄무늬로
    sc = t * 210.0
    Pe, se = exhaust_pts(sc); Pe0, _ = exhaust_pts(sc - 0.012)
    draw_gas(fr, Pe, se, EXC, 2, streak=Pe - Pe0)
    Pa, sa = air_pts(sc); Pa0, _ = air_pts(sc - 0.012)
    draw_gas(fr, Pa, sa, np.array([hx('86c8f0'), hx('feae34')]), 2, streak=Pa - Pa0)
    img = fr.col
    a = accent(cx)
    # 박마다 별: 터빈 → 축 → 압축기 → 출구(흐름 순서)
    bi = int(round((u - cx.beat_since) / cx.beat)) % 4
    key = [(-40, 22, -6), (0, R_SH + 1, 0), (44, 25, -4), (C_VX, 104, -C_VR)][bi]
    if a > 0.12: star(img, *P2(cam, key), 3 + 7 * a)
    x, y = P2(cam, (-75, 0, 0)); ptext(img, '배기', x - 8, y + 10, hx('f77622'), 11, box=True, center=True)
    x, y = P2(cam, (130, 0, 0)); ptext(img, '공기', x + 6, y + 10, hx('86c8f0'), 11, box=True, center=True)
    tag_at(cx, 380)
    return img

def explode_offsets(db):
    order = [('th', -95), ('tw', -48), ('chra', 0), ('cw', 50), ('ch', 105)]
    ex = {}
    for i, (k, d) in enumerate(order):
        f = eo(db - i, 2.6) if db < 7 else 1 - eo(db - 7, 2.0)
        ex[k] = d * max(0.0, f) if db >= i else 0.0
    f = eo(db - 5, 2.6) if db < 7 else 1 - eo(db - 7, 2.0)
    ex['wgy'] = 55 * max(0.0, f) if db >= 5 else 0.0
    ex['wgx'] = ex['th'] * 0.0
    if not any(abs(v) > 1e-6 for v in ex.values()): ex['_'] = 1e-9
    return ex

def draw_parts(cx):
    t = cx.t; B = gbeat(cx); db = B - SEG_B0['parts']
    th = shaft_angle(B)
    ex = explode_offsets(db)
    i = min(7, int(db)); f = db - int(db)
    order_x = [-110, -60, -2, 52, 120, 60, 50, 0]
    # 카메라는 박마다 툭 옮기지 않고 부품 순서를 따라 계속 흐름(2박 폭 평균, i박 가운데에 i번 부품)
    tx, ty = path_smooth([(x_, 30.0 if j == 5 else 0.0) for j, x_ in enumerate(order_x)], sdb(cx) - 0.5)
    sh = shot_move(SHOT['parts'], (tx, ty, 0))
    cam = Cm(*drift(sh, t, 1.5, 1.0)[:2], fov=sh[2])
    ms, top = turbo(th, clip=None, explode=ex, standv=False)
    fr = rend(ms, cam); bg_dots(fr, t)
    img = fr.col
    a = accent(cx)
    pts = [(-63 + ex['th'], 40, -20), (-40 + ex['tw'], 24, 8), (-2 + ex['chra'], 44, 0), (45 + ex['cw'], 25, 6), (100 + ex['ch'], 29, 0),
           (ACT_X1, ACT_Y + ex['wgy'], ACT_Z), (31 + ex['cw'], 30, 0), (0, 30, 0)]
    x, y = P2(cam, pts[i])
    if a > 0.12: star(img, x, y, 3 + 7 * a); burst(img, x, y, 1 - a, n=8, r0=6, r1=16)
    if 6 <= db < 7.2:
        # 압축기 휠 지름 60mm 자
        xa, ya = P2(cam, (27.5 + ex['cw'], 30, 0)); xb, yb = P2(cam, (27.5 + ex['cw'], -30, 0))
        xa = xb = min(xa, xb) - 10
        for o in (1, 0):
            c_ = INK if o else hx('fee761')
            line2(img, xa + o, ya, xb + o, yb, c_); line2(img, xa - 4, ya + o, xa + 4, ya + o, c_); line2(img, xb - 4, yb + o, xb + 4, yb + o, c_)
        ptext(img, '60mm', xa - 4, (ya + yb) / 2 - 6, hx('fee761'), 11, box=True, center=True)
    tag_at(cx, 386 if i not in (5,) else 386)
    return img

def section_cam(cx, which, B):
    """박마다 반 칸씩 다가가는 단면 카메라."""
    a, b = (SHOT['turb'], SHOT['turbz']) if which == 'turb' else (SHOT['comp'], SHOT['compz'])
    # 둘째 마디 첫 박(4박)부터 2박 동안 천천히 다가감
    return gcm(drift(a, cx.t, 0.8, 0.6), drift(b, cx.t, 0.8, 0.6), (sdb(cx) - 4) / mv_beats(cx))

def draw_turbine(cx):
    t = cx.t; B = gbeat(cx); db = B - SEG_B0['turbine']
    th = shaft_angle(B); a = accent(cx)
    cam = section_cam(cx, 'turb', B)
    ms, _ = turbo(th)
    fr = rend(ms, cam); bg_dots(fr, t)
    P, st = exhaust_pts(flow_s(B))
    draw_gas(fr, P, st, EXC, 2)
    Pa, sa = air_pts(flow_s(B))
    draw_gas(fr, Pa, sa, np.array([hx('86c8f0'), hx('feae34')]), 1)
    img = fr.col
    # 박마다 지나가는 날개 끝에 별 + 배기가 치는 자리
    ang = -math.pi / 2 + th
    bx, by = P2(cam, (-30.5, 26.6 * math.cos(-2.2), 26.6 * math.sin(-2.2)))
    if a > 0.12:
        star(img, bx, by, 3 + 7 * a, hx('fee761')); burst(img, bx, by, 1 - a, n=10, r0=5, r1=15, col=hx('f77622'))
    if db < 4:
        x, y = P2(cam, (T_VX, -70, -T_VR)); callout(img, '배기 들어옴', x + 46, y + 6, x, y, hx('f77622'))
        x, y = P2(cam, (-40, 18, -10)); callout(img, '터빈 휠 54mm', x - 4, y - 46, x, y, hx('e4a672'))
    else:
        x, y = P2(cam, (0, R_SH, 0)); callout(img, '축', x + 20, y - 40, x, y, hx('f6757a'))
        x, y = P2(cam, (-90, 0, 0)); callout(img, '빠져나감', x + 10, y + 46, x, y, hx('c0cbdc'))
        # 회전 화살표
        cxp, cyp = P2(cam, (-40, 0, 0)); rr = 40
        a0 = -th
        pts = [(cxp + rr * 0.45 * math.cos(a0 + q), cyp + rr * math.sin(a0 + q)) for q in np.linspace(0, 1.6, 14)]
        for k in range(len(pts) - 1): line2(img, *pts[k], *pts[k + 1], hx('ffd23c'))
        arrow2(img, *pts[-2], *pts[-1], hx('ffd23c'), 5, 1)
    tag_at(cx, 386)
    return img

def draw_comp(cx):
    t = cx.t; B = gbeat(cx); db = B - SEG_B0['comp']
    th = shaft_angle(B); a = accent(cx)
    cam = section_cam(cx, 'comp', B)
    ms, _ = turbo(th)
    fr = rend(ms, cam); bg_dots(fr, t)
    Pa, sa = air_pts(flow_s(B))
    draw_gas(fr, Pa, sa, np.array([hx('86c8f0'), hx('feae34')]), 2)
    P, st = exhaust_pts(flow_s(B))
    draw_gas(fr, P, st, EXC, 1)
    img = fr.col
    bx, by = P2(cam, (31.0, 30 * math.cos(-2.0), 30 * math.sin(-2.0)))
    if a > 0.12:
        star(img, bx, by, 3 + 7 * a, hx('86c8f0')); burst(img, bx, by, 1 - a, n=10, r0=5, r1=15, col=hx('ffffff'))
    if db < 4:
        x, y = P2(cam, (120, 0, 0)); callout(img, '바깥 공기', x - 10, y + 44, x, y, hx('86c8f0'))
        x, y = P2(cam, (45, 22, -8)); callout(img, '압축기 휠 48mm', x + 10, y - 46, x, y, hx('c0cbdc'))
    else:
        x, y = P2(cam, (C_VX, 45, -C_VR)); callout(img, '엔진으로', x + 40, y + 30, x, y, hx('feae34'))
        # 부스트 숫자: 박마다 한 칸
        kk = min(1.0, (db - 4 + 1) / 4)
        ptext(img, f'+{BOOST_MAX * kk:.2f}bar', 200, 360, hx('feae34'), 11, box=True, center=True)
    tag_at(cx, 386)
    return img

def draw_wg(cx):
    t = cx.t; B = gbeat(cx); db = B - SEG_B0['wg']
    th = shaft_angle(B); a = accent(cx)
    d = wg_open(B); bp = min(1.0, d / 10.0)
    shake = 0.0
    if db < 4: shake = 0.6 * (db / 4) * math.sin(t * 90)   # 부스트 넘쳐 떨림
    sb = sdb(cx); nb = mv_beats(cx)
    k = (sb - 4) / nb if sb < 8 else 1 - (sb - 8) / nb      # 4박부터 다가갔다가 8박부터 물러남(각 2박)
    mvs = lambda sh: drift(shot_move(sh, (shake, 0, 0)), t, 0.8, 0.6)
    cam = gcm(mvs(SHOT['wg']), mvs(SHOT['wgz']), k)
    ms, top = turbo(th, wg_d=d)
    fr = rend(ms, cam); bg_dots(fr, t)
    P, st = exhaust_pts(flow_s(B), bypass=bp)
    draw_gas(fr, P, st, EXC, 2)
    if bp > 0:
        sel = st == 3; draw_gas(fr, P[sel], st[sel], EXC, 3)
    img = fr.col
    fx, fy = P2(cam, (WG_PORT[0] - 4 * bp, WG_PORT[1] + 3, WG_PORT[2]))
    rx, ry = P2(cam, (top[0], top[1], ACT_Z))
    if db < 4:
        if a > 0.12:
            gx, gy = P2(cam, (C_VX, 104, -C_VR)); star(img, gx, gy, 3 + 7 * a, hx('ff5a5a'))
        callout(img, '웨이스트게이트', fx - 20, fy - 54, fx, fy, hx('f6757a'))
    elif db < 8:
        thick_arrow(img, rx + 22, ry - 8, rx + 2, ry - 8, hx('fee761'), 5)
        if a > 0.12:
            star(img, fx, fy, 3 + 7 * a); burst(img, fx, fy, 1 - a, n=10, r0=6, r1=18, col=hx('f77622'))
        ax_, ay_ = P2(cam, ((ACT_X0 + ACT_X1) / 2, ACT_Y + 18, ACT_Z)); callout(img, '작동기', ax_ + 30, ay_ - 26, ax_, ay_, hx('ffd23c'))
        x, y = P2(cam, (WG_PORT[0] - 40, WG_PORT[1] + 8, WG_PORT[2])); ptext(img, '우회!', x, y - 16, hx('f77622'), 11, box=True, center=True)
    else:
        if a > 0.12: star(img, fx, fy, 3 + 6 * a)
        callout(img, '열었다 닫았다', fx + 10, fy - 54, fx, fy, hx('f6757a'))
    if 4 <= db < 8:
        callout(img, '플랩', fx + 44, fy + 30, fx, fy, hx('fee761'))
    gauge_panel(img, B)
    tag_at(cx, 176, 150)
    return img

# ---------- 인터쿨러(터보 → 인터쿨러 → 엔진 흡기) ----------
IC = dict(x0=180, x1=480, y0=-160, y1=100, z0=-82, z1=-18)       # 소형 앞쪽 인터쿨러 코어 300x260x64mm
P_EXH = [(-300, -150, -T_VR), (T_VX, -150, -T_VR), (T_VX, -106, -T_VR)]
P_HOT = [(C_VX, 104, -C_VR), (C_VX, 190, -C_VR), (158, 190, -C_VR), (158, 112, -C_VR)]
P_COOL = [(502, -40, -C_VR), (720, -40, -C_VR)]
def pipe_run(pts, r, mat, oid):
    ms = []
    for (p0, p1) in zip(pts[:-1], pts[1:]):
        p0 = np.asarray(p0, float); p1 = np.asarray(p1, float); dv = p1 - p0; L = np.linalg.norm(dv)
        if L < 1e-6: continue
        ax = int(np.argmax(np.abs(dv)))
        m = cyl(r, L + r * 0.8, 14, mat, y0=-r * 0.4, oid=oid)
        if ax == 0: M_ = chain(T(*p0), Rz(-math.pi / 2 if dv[0] > 0 else math.pi / 2))
        elif ax == 1: M_ = chain(T(*p0), (np.eye(4) if dv[1] > 0 else Rx(math.pi)))
        else: M_ = chain(T(*p0), Rx(math.pi / 2 if dv[2] > 0 else -math.pi / 2))
        ms.append(m.xf(M_))
    for p in pts[1:-1]:
        ms.append(sphere(r * 1.05, 12, mat, oid=oid).xf(T(*p)))
    return ms

def system_static():
    def wallp(Pw):
        gx = np.abs(((Pw[:, 0] / 200) + 0.5) % 1 - 0.5) < 0.012
        gy = np.abs(((Pw[:, 1] / 160) + 0.5) % 1 - 0.5) < 0.012
        return np.where(gx | gy, -2, 0)
    def matp(Pw):
        gx = (np.abs(((Pw[:, 0] / 90) + 0.5) % 1 - 0.5) < 0.03) | (np.abs(((Pw[:, 2] / 90) + 0.5) % 1 - 0.5) < 0.03)
        return np.where(gx, -2, -1)
    ms = [box(3000, 2400, 20, 'wall', pattern=wallp, outline=False, oid=901).xf(T(200, 500, -420)),
          box(3000, 20, 1600, 'mat', pattern=matp, outline=False, oid=900).xf(T(200, -320, 300))]
    c = IC
    def fins(Pw):
        return np.where((np.floor(Pw[:, 1] / 7.0) % 2) == 0, 0, -2)
    w3 = (c['x1'] - c['x0']) / 3
    for k, mt in enumerate(('icw', 'icore', 'icc')):    # 왼쪽(뜨거움) → 오른쪽(식음)
        ms.append(box(w3, c['y1'] - c['y0'], c['z1'] - c['z0'], mt, pattern=fins, oid=510, outline=False)
                  .xf(T(c['x0'] + w3 * (k + 0.5), (c['y0'] + c['y1']) / 2, (c['z0'] + c['z1']) / 2)))
    for xx in (c['x0'] - 22, c['x1'] + 22):
        ms.append(box(44, c['y1'] - c['y0'] + 24, 70, 'chs', oid=511).xf(T(xx, (c['y0'] + c['y1']) / 2, (c['z0'] + c['z1']) / 2)))
    for yy in (c['y0'] - 40, c['y1'] + 40):
        ms.append(box(16, 30, 16, 'trim', oid=512).xf(T(c['x0'] + 20, yy, -50)))
    ms += pipe_run(P_EXH, 22, 'iron', 520)
    ms += pipe_run(P_HOT, 17, 'pipe', 521)
    ms += pipe_run(P_COOL, 17, 'pipe', 522)
    ms += stand()
    return ms

def path_pts(pts, s):
    """폴리라인 위 위치(s 0~1)."""
    pts = np.asarray(pts, float); seg = np.linalg.norm(np.diff(pts, axis=0), axis=1); L = seg.sum()
    d = np.clip(s, 0, 1) * L; cum = np.concatenate([[0], np.cumsum(seg)])
    k = np.clip(np.searchsorted(cum, d, side='right') - 1, 0, len(seg) - 1)
    f = (d - cum[k]) / np.maximum(seg[k], 1e-9)
    return pts[k] + (pts[k + 1] - pts[k]) * f[:, None]

def draw_ic(cx):
    t = cx.t; B = gbeat(cx); db = B - SEG_B0['ic']
    th = shaft_angle(B); a = accent(cx)
    # 카메라: 박마다 한 칸씩 흐름을 따라감(뜨거운 관 → 인터쿨러 → 돌아오는 관 → 엔진)
    keys = [(95, -10), (105, -10), (115, -10), (125, -10), (285, -30), (295, -30), (305, -30), (315, -30), (325, -30)]
    i = min(7, int(db)); f = db - i
    p = path_smooth(keys, sdb(cx))   # 박마다 툭 옮기지 않고 흐름을 따라 계속(2박 폭 평균)
    sh = lift_shot(oshot((p[0], p[1], -40.0), 0, 14.4775, 330.0), LIFT - 34)
    cam = Cm(*drift(sh, t, 2.0, 1.5)[:2], fov=sh[2])
    ms = cached('sys', system_static) + turbo(th, back=False, standv=False)[0]
    fr = rend(ms, cam); bg_dots(fr, t)
    sc = flow_s(B)
    n = 70; ii = np.arange(n)
    s = (sc * 0.5 + _h(ii, 21)) % 1.0
    off = (np.stack([_h(ii, 22), _h(ii, 23), _h(ii, 24)], 1) - 0.5) * 18
    Ph = path_pts(P_HOT, s) + off; Pc = path_pts(P_COOL, s) + off
    points(fr, Ph * US, hx('feae34'), 2); points(fr, Pc * US, hx('2ce8f5'), 3)
    # 인터쿨러 안: 왼쪽 → 오른쪽으로 식으며
    m = 90; jj = np.arange(m); s2 = (sc * 0.5 + _h(jj, 25)) % 1.0
    Pi = np.stack([IC['x0'] - 20 + (IC['x1'] - IC['x0'] + 40) * s2, IC['y0'] + 10 + (IC['y1'] - IC['y0'] - 20) * _h(jj, 26), np.full(m, IC['z1'] + 1.5)], 1)
    ci = np.where(s2[:, None] < 0.5, hx('feae34') * (1 - s2[:, None] * 2) + hx('2ce8f5') * s2[:, None] * 2, hx('2ce8f5'))
    points(fr, Pi * US, ci, 3)
    Pe = path_pts(P_EXH, s) + off; points(fr, Pe * US, hx('f77622'), 2)
    img = fr.col
    # 바람(인터쿨러 앞): 박마다 찬 바람 줄
    for k in range(6):
        yy = IC['y0'] + 30 + k * 45
        x0_, y0_ = P2(cam, (IC['x0'] + 40 + ((t * 120 + k * 60) % 300), yy, IC['z1'] + 60))
        line2(img, x0_, y0_, x0_ + 12, y0_, hx('86c8f0'), dash=2)
    hx_, hy_ = P2(cam, (90, 190, -C_VR)); ptext_on(img, '76°C', hx_, hy_ - 22, hx('feae34'))
    cx_, cy_ = P2(cam, (560, -40, -C_VR)); ptext_on(img, '40°C', cx_, cy_ - 34, hx('2ce8f5'))
    ix_, iy_ = P2(cam, ((IC['x0'] + IC['x1']) / 2, IC['y1'], IC['z1']))
    ptext_on(img, '인터쿨러', ix_, iy_ - 22, hx('c0cbdc'))
    ex_, ey_ = P2(cam, (-200, -150, -T_VR)); ptext_on(img, '엔진 배기', ex_, ey_ + 14, hx('f77622'))
    ox_, oy_ = P2(cam, (620, -40, -C_VR)); ptext_on(img, '엔진으로', min(ox_, 226), oy_ + 16, hx('2ce8f5'))
    if db >= 4:
        ptext_on(img, '공기 1.4배', 150, 335, hx('63c74d'))
    tgt = [(C_VX, 150, -C_VR), (100, 190, -C_VR), (158, 140, -C_VR), (IC['x0'] + 40, 40, IC['z1']),
           ((IC['x0'] + IC['x1']) / 2, -20, IC['z1']), (IC['x1'] - 30, -100, IC['z1']), (510, -40, -C_VR), (580, -40, -C_VR)][i]
    if a > 0.12:
        x, y = P2(cam, tgt); star(img, x, y, 3 + 7 * a, hx('feae34') if i < 4 else hx('2ce8f5'))
    tag_at(cx, 386)
    return img

def draw_lag(cx):
    t = cx.t; B = gbeat(cx); db = B - SEG_B0['lag']
    th = shaft_angle(B); a = accent(cx)
    f = speed_f(B)
    sh = cam_lerp(SHOT['lag'], shot_move(SHOT['lag'], (6, 0, 0)), ease(sdb(cx) / 8))
    if db >= 6: sh = shot_move(sh, (0.8 * math.sin(t * 70) * max(0, 1 - (db - 6) / 1.0), 0, 0))
    cam = Cm(*drift(sh, t, 0.8, 0.6)[:2], fov=sh[2] * (1 - (0.03 if db >= 6 else 0.0)))
    ms, _ = turbo(th)
    fr = rend(ms, cam); bg_dots(fr, t)
    n = int(30 + 90 * f)
    P, st = exhaust_pts(flow_s(B), n=n); draw_gas(fr, P, st, EXC, 2)
    Pa, sa = air_pts(flow_s(B), n=n); draw_gas(fr, Pa, sa, np.array([hx('86c8f0'), hx('feae34')]), 2)
    img = fr.col
    pedal = 1.0 if db >= 0.15 else 0.2
    gauge_panel(img, B, pedal=pedal)
    if a > 0.12:
        if db < 1: star(img, 135, 350, 3 + 7 * a, hx('63c74d'))
        elif db < 6: star(img, 66, 362, 3 + 6 * a, hx('feae34'))
        else:
            star(img, 204, 362, 3 + 8 * a, hx('86c8f0')); burst(img, 204, 362, 1 - a, n=12, r0=8, r1=24)
    if 6 <= db < 6.6:
        x, y = P2(cam, (44, 25, -4)); burst(img, x, y, (db - 6) / 0.6, n=12, r0=8, r1=30)
    tag_at(cx, 176)
    return img

def draw_loop(cx):
    t = cx.t; B = gbeat(cx); db = B - SEG_B0['loop']
    th = shaft_angle(B); a = accent(cx)
    sb = sdb(cx); dd = lambda sh: drift(sh, t * 0.3, 1.2, 0.9)
    if sb < 4: cam = gcm(dd(SHOT['lag']), dd(SHOT['wide']), sb / 3)                     # 0~3박 천천히 돌아 넓게
    else: cam = gcm(dd(SHOT['wide']), dd(SHOT['open']), (sb - 4) / mv_beats(cx))     # 4~6박: 첫 장면 자리로(반복 이음)
    ms, _ = turbo(th)
    fr = rend(ms, cam); bg_dots(fr, t)
    P, st = exhaust_pts(flow_s(B)); draw_gas(fr, P, st, EXC, 2)
    Pa, sa = air_pts(flow_s(B)); draw_gas(fr, Pa, sa, np.array([hx('86c8f0'), hx('feae34')]), 2)
    img = fr.col
    if a > 0.12:
        key = (-40, 22, -6) if (int(db) % 2 == 0) else (44, 25, -4)
        x, y = P2(cam, key); star(img, x, y, 2 + 6 * a)
    tag_at(cx, 380)
    return img

DRAW = {'real': draw_real, 'parts': draw_parts, 'turbine': draw_turbine, 'comp': draw_comp, 'wg': draw_wg,
        'ic': draw_ic, 'lag': draw_lag, 'loop': draw_loop}

def draw3(cx):
    return DRAW[cx.seg['id']](cx)
