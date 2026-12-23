"""비행기 날개 고양력 장치 편(2세대, 3D 도트). 단위 1 = 1mm. A320급 날개 기준.
실제 비율 근거
  평균 공력 시위(MAC) 4.29m, 날개 면적 122.4m², 1/4시위 후퇴각 25°, 최대 착륙 무게 64,500kg (Jenkinson 'Civil Jet Aircraft Design' 자료표 A320-200)
  착륙 접근 137노트, 순항 450노트(마하 0.79), 날개폭 35.8m (SKYbrary A320)
  플랩 레버: 1 = 슬랫 18°/플랩 0·10°, 2 = 22°/15°, 3 = 22°/20°, FULL = 27°/40° (A320 조종석 안내)
  한쪽 날개에 슬랫 5조각, 파울러 플랩 2조각, 스포일러 5장 (airvectors A320)
  구동: 동체 속 유압 동력장치(PCU) → 긴 전동축 → 플랩마다 볼스크루(나사) 액추에이터, 플랩은 트랙 위 캐리지를 타고 뒤·아래로.
        슬랫은 휜 트랙(톱니 랙)을 피니언 기어가 돌려 앞·아래로 원호를 그리며 나옴.
단면: NACA 2412식 두께 12%를 바탕으로 앞 15% 슬랫, 60~75% 윗면 스포일러, 70~100% 플랩으로 나눔(단순화).
절개: 날개 토막을 트랙이 지나는 갈비 위치(z = ZC)에서 잘라 단면과 트랙 기구를 보여 줌.
비트 beats/s-wing 91bpm 14마디. REAL_PERIOD = 시위 4.29m를 접근 속도 70.5m/s로 지나는 시간 0.061초.
이 편만의 것: 박마다 '설정 한 칸'(플랩 레버 딸깍)씩 날개가 변신, 기류선이 박마다 바뀐 날개 모양을 따라 다시 휨."""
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
LOOP_MODE = 'cycle'
NEXT_TEXT = '다음 원리: 눈은 초점을 어떻게 맞출까?'
BPM = 91.0
BEAT = 60 / BPM
C = 4290.0                       # 시위(mm)
V_APP = 137 * 0.514444           # 70.5 m/s
V_CRZ = 450 * 0.514444           # 231.5 m/s
REAL_PERIOD = C / 1000 / V_APP   # 0.0609초
OPEN_CLOCK = 1.12 * round(BEAT / REAL_PERIOD / 1.12)   # 실제 속도 장면: 1박에 지나는 시위 수(10.8개 → 11.2, 점선 칸이 박마다 정수 번)
CYCLE_BEATS = 4

TC = {'slat': (62, 137, 72), 'box': (90, 105, 136), 'spoil': (190, 40, 50), 'flap': (47, 109, 184), 'speed': (210, 120, 30),
      'lift': (104, 56, 108), 'gap': (18, 120, 170), 'stall': (190, 60, 40), 'jack': (180, 130, 20)}
SEGMENTS = [
    dict(id='real', bars=1, slow=0.25, label='실제 속도', sub='착륙 접근 137노트 · A320급 날개',
         caps=[(0, '속도 1/3이면', '양력은 1/10!', '1/3 the speed, 1/10 the lift')]),
    dict(id='clean', bars=2, slow=1, sub='날개 단면 · 시위 4.29m',
         caps=[(0, '높은 하늘 순항은', '시속 830km', 'Cruise: 450 knots'),
               (4, '착륙할 땐', '시속 254km', 'Approach: 137 knots')],
         tags=[(0, 1, '슬랫|SLAT', TC['slat']), (1, 2, '날개 상자(연료)|WING BOX', TC['box']),
               (2, 3, '스포일러|SPOILER', TC['spoil']), (3, 4, '플랩|FLAP', TC['flap']), (4, 8, '속도 1/3|SPEED ÷ 3.3', TC['speed'])]),
    dict(id='lift', bars=2, slow=1, sub='양력 공식',
         caps=[(0, '양력은 속도의', '제곱에 비례', 'Lift grows with speed squared'),
               (4, '모자란 3.3배는', '날개가 채운다', 'The wing must make up 3.3x')],
         tags=[(0, 8, '양력 공식|LIFT EQUATION', TC['lift'])]),
    dict(id='slat', bars=2, slow=2, sub='① 앞전 슬랫 · 최대 27°',
         caps=[(0, '앞 슬랫이', '휜 레일로 나온다', 'Slats roll out on curved tracks'),
               (4, '톱니가 레일을', '27°까지 민다', 'A pinion drives the rack to 27°')],
         tags=[(0, 8, '슬랫 트랙(랙)|SLAT TRACK', TC['slat'])]),
    dict(id='flap', bars=2, slow=2, sub='② 파울러 플랩 · 최대 40°',
         caps=[(0, '뒤 플랩은', '나사가 밀어낸다', 'A ball screw drives the flap'),
               (4, '뒤로 빠지며', '40°까지 꺾인다', 'Back for area, down for camber')],
         tags=[(0, 8, '볼스크루 + 트랙|BALL SCREW', TC['jack'])]),
    dict(id='gap', bars=2, slow=2, sub='③ 틈(슬롯)의 비밀',
         caps=[(0, '반전! 틈을 막으면', '바람이 떨어진다', 'Twist: seal the gaps and it stalls'),
               (4, '틈으로 센 바람이', '윗면을 붙잡는다', 'Slots blow fast air over the top')],
         tags=[(0, 4, '틈 막음 = 실속|SEALED = STALL', TC['stall']), (4, 8, '틈 열림|SLOTS OPEN', TC['gap'])]),
    dict(id='spoil', bars=2, slow=1, sub='④ 착지 · 스포일러 5장',
         caps=[(0, '바퀴가 닿으면', '양력을 버린다', 'Spoilers dump lift on touchdown'),
               (4, '펴서 날고,', '세워서 멈춘다', 'Spread to fly, stand up to stop')],
         tags=[(0, 5, '스포일러 5장|5 SPOILERS', TC['spoil']), (5, 8, '양력 버림|LIFT DUMP', TC['lift'])]),
    dict(id='loop', bars=1, slow=0.25, label='실제 속도', sub='다시 착륙 접근 · 137노트'),
]
SFX = {
    'real': [(0.0, 'whoosh', 0.9), (0.5, 'hiss', 0.3)],                                            # 1사이클 = 1박
    'clean': [(k / 4, 'clunk', 0.6) for k in range(4)] + [(k / 4 + 0.125, 'hiss', 0.25) for k in range(4)],
    'lift': [(k / 4, 'tick', 0.7) for k in range(4)] + [(k / 4 + 0.125, 'click', 0.35) for k in range(4)],
    'slat': [(k / 8, 'clunk' if k % 2 == 0 else 'click', 0.75 if k % 2 == 0 else 0.5) for k in range(8)] +
            [(k / 8 + 1 / 32, 'tick', 0.35) for k in range(8)] + [(k / 8 + 2 / 32, 'tick', 0.3) for k in range(8)],
    'flap': [(k / 8, 'buzz', 0.55) for k in range(8)] + [(k / 8 + 1 / 16, 'clunk', 0.6) for k in range(8)],
    'gap': [(k / 8, 'whoosh', 0.85 if k >= 4 else 0.45) for k in range(8)] + [(k / 8 + 1 / 16, 'hiss', 0.35 if k >= 4 else 0.15) for k in range(8)],
    'spoil': [(k / 4, 'hit', 0.8 if k == 0 else 0.55) for k in range(4)] + [(k / 4 + 0.125, 'clunk', 0.45) for k in range(4)],
    'loop': [(0.0, 'whoosh', 0.75), (0.5, 'hiss', 0.25)],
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
    'skin':  ramp('262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff'),   # 날개 도장(흰 회색)
    'skind': ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),   # 아랫면
    'slat':  ramp('193c3e', '265c42', '3e8948', '63c74d', 'a8f0a0', 'ffffff'),   # 슬랫(초록)
    'flap':  ramp('124e89', '2f6db8', '0099db', '86c8f0', 'c0cbdc', 'ffffff'),   # 플랩(파랑)
    'spoil': ramp('3e2731', '5a1a24', 'a22633', 'e43b44', 'f6757a', 'ffb49a'),   # 스포일러(빨강)
    'track': ramp('3a2804', '6e4c08', 'a8780e', 'e0aa1c', 'ffd23c', 'fff4b0'),   # 트랙·기구(노랑)
    'screw': ramp('16181f', '262a34', '3c4250', '8a93a6', 'c0cbdc', 'ffffff'),   # 볼스크루(강철)
    'gear':  ramp('2e1c06', '5a380c', '8a5a14', 'c08a24', 'e6ba48', 'fff0a0'),   # 피니언(황동)
    'fair':  ramp('262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff'),   # 트랙 덮개(카누)
    'body':  ramp('262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff'),
    'eng':   ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),
    'win2':  ramp('181425', '193c3e', '124e89', '0099db', '2ce8f5', 'ffffff'),
    'tarmac': ramp('0e1326', '141b34', '1a2442', '222e54', '2e3c6a', '3a4466'),
    # 단면(cap은 [3] 칸 색)
    'c_fix':  ramp('262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff'),
    'c_skin': ramp('181425', '262b44', '3a4466', 'c0cbdc', '8b9bb4', 'ffffff'),
    'c_fuel': ramp('181425', '262b44', '124e89', '124e89', '2f6db8', '0099db'),
    'c_spar': ramp('3a2804', '6e4c08', 'a8780e', 'ead4aa', 'ffd23c', 'fff4b0'),
    'c_slat': ramp('193c3e', '265c42', '3e8948', '3e8948', '63c74d', 'a8f0a0'),
    'c_flap': ramp('124e89', '2f6db8', '0099db', '2f6db8', '86c8f0', 'c0cbdc'),
    'c_spoil': ramp('3e2731', 'a22633', 'e43b44', 'a22633', 'f6757a', 'feae34'),
    'c_fair': ramp('262b44', '3a4466', '5a6988', '5a6988', 'c0cbdc', 'ffffff'),
    'wall':  ramp('0a0d1e', '10152c', '161d3a', '1e2748', '28335a', '384676'),
})
M['_shiny'] = set(MATS['_shiny']) | {'skin', 'screw', 'gear', 'body'}

_cache = {}
def cached(key, fn):
    if key not in _cache:
        if len(_cache) > 400: _cache.clear()
        _cache[key] = fn()
    return _cache[key]

# =====================================================================
# 날개 단면(시위 비율 s, 높이도 시위 비율)
# =====================================================================
TK = 0.12; MC, PC = 0.02, 0.4
def yt(s): s = np.clip(s, 0, 1); return 5 * TK * (0.2969 * np.sqrt(s) - 0.1260 * s - 0.3516 * s ** 2 + 0.2843 * s ** 3 - 0.1036 * s ** 4)
def yc(s):
    s = np.asarray(s, float); return np.where(s < PC, MC / PC ** 2 * (2 * PC * s - s ** 2), MC / (1 - PC) ** 2 * ((1 - 2 * PC) + 2 * PC * s - s ** 2))
def U(s): return float(yc(s) + yt(s))
def L(s): return float(yc(s) - yt(s))
def ups(a, b, n): return [(s, U(s)) for s in np.linspace(a, b, n)]
def los(a, b, n): return [(s, L(s)) for s in np.linspace(a, b, n)]
def cosp(a, b, n): return a + (b - a) * (1 - np.cos(np.linspace(0, math.pi, n))) / 2

SPT = 0.013                     # 스포일러 두께
S_SP0, S_SP1 = 0.60, 0.75       # 스포일러 앞(경첩)·뒤
S_FS, S_RS = 0.18, 0.59         # 앞·뒤 스파
SKT = 0.011                     # 외피 두께(그림용, 실제보다 두껍게)
def cove_front(n=9):
    """슬랫 뒤 오목 / 주날개 앞 볼록(위 → 아래)."""
    top = (0.15, U(0.15)); bot = (0.07, L(0.07)); out = []
    for k in np.linspace(0, 1, n):
        y = top[1] + (bot[1] - top[1]) * k
        x = top[0] + (bot[0] - top[0]) * k - 0.04 * math.sin(math.pi * k)
        out.append((x, y))
    return out
def cove_rear(n=9, dx=0.0):
    """주날개 뒤 오목 / 플랩 코 볼록(위 → 아래)."""
    top = (0.645, U(0.645) - SPT - 0.002); bot = (0.70, L(0.70)); out = []
    for k in np.linspace(0, 1, n):
        y = top[1] + (bot[1] - top[1]) * (1 - math.cos(math.pi * k)) / 2
        x = top[0] + (bot[0] - top[0]) * k - 0.04 * math.sin(math.pi * k) + dx
        out.append((x, y))
    return out

def poly_slat():
    P = [(s, L(s)) for s in cosp(0.07, 0.0, 10)][:-1] + [(s, U(s)) for s in cosp(0.0, 0.15, 10)]
    P += cove_front()[1:-1]
    return P
def poly_lefix():
    cf = cove_front()
    return cf[::-1] + ups(0.15, S_FS, 3)[1:] + [(S_FS, L(S_FS))] + los(S_FS, 0.07, 4)[1:-1]
def poly_spar(s0, s1):
    return [(s0, L(s0) + SKT), (s1, L(s1) + SKT), (s1, U(s1) - SKT), (s0, U(s0) - SKT)]
def poly_skin(top=True):
    a, b = S_FS + 0.01, S_RS
    if top: return ups(a, b, 10) + [(s, U(s) - SKT) for s in np.linspace(b, a, 10)]
    return [(s, L(s) + SKT) for s in np.linspace(a, b, 10)] + los(b, a, 10)
def poly_fuel():
    a, b = S_FS + 0.01, S_RS
    return [(s, L(s) + SKT) for s in np.linspace(b, a, 10)] + [(s, U(s) - SKT) for s in np.linspace(a, b, 10)]
def poly_tefix():
    cr = cove_rear()
    return [(S_RS + 0.01, U(S_RS + 0.01) - SPT), cr[0]] + cr[1:] + los(0.70, S_RS + 0.01, 4)[1:]
def poly_spoiler():
    """경첩(앞) 기준 로컬이 아니라 날개 좌표 그대로(돌릴 땐 HINGE_SP 둘레로)."""
    return ups(S_SP0, S_SP1, 8) + [(s, U(s) - SPT) for s in np.linspace(S_SP1, S_SP0, 8)]
def poly_flap():
    cr = cove_rear(dx=0.006)
    top = cr[0]
    up = [top, (0.70, U(0.70) - SPT - 0.002), (S_SP1 + 0.005, U(S_SP1 + 0.005) - SPT * 0.8)] + ups(0.80, 1.0, 8)
    lo = los(1.0, 0.705, 8)
    return up + lo[1:] + cr[::-1][1:-1]
HINGE_SP = (S_SP0, U(S_SP0) - SPT / 2)
FLAP_PIV = (0.70, (U(0.70) + L(0.70)) / 2 - 0.01)

# 슬랫: 원호 트랙(중심 CS) 둘레로 반시계(코가 아래로)
CS = (0.225, -0.168)
RS = math.hypot(0.07 - CS[0], 0.01 - CS[1])      # 트랙 반지름(시위 비율)
PIN_A = math.radians(118); PIN_R = 0.022
PIN_C = (CS[0] + (RS - PIN_R - 0.012) * math.cos(PIN_A), CS[1] + (RS - PIN_R - 0.012) * math.sin(PIN_A))

def flap_kin(d):
    """플랩 각 d(도) → (뒤 이동, 아래 이동) 시위 비율. 앞 단계에선 주로 뒤로(면적), 뒤 단계에선 주로 꺾임(휨)."""
    e = min(d, 25.0) / 25.0
    return 0.235 * (1 - (1 - e) ** 2), -0.012 - 0.03 * (d / 40.0) if d > 0 else 0.0

def rot2(P, c, a):
    ca, sa = math.cos(a), math.sin(a); P = np.asarray(P, float)
    d = P - np.asarray(c, float)
    return np.stack([c[0] + d[:, 0] * ca - d[:, 1] * sa, c[1] + d[:, 0] * sa + d[:, 1] * ca], 1)

def xf_slat(P, th):
    return rot2(P, CS, math.radians(th))
def xf_flap(P, d):
    dx, dy = flap_kin(d)
    Q = rot2(P, FLAP_PIV, -math.radians(d)); Q[:, 0] += dx; Q[:, 1] += dy
    return Q
def xf_spoil(P, a):
    return rot2(P, HINGE_SP, math.radians(a))
SEAL_SL = (0.15, U(0.15)); SEAL_FL = (0.645, U(0.645) - SPT)
def xf_slat_s(P, th):
    """틈 없는 가짜 슬랫: 뒤끝을 붙인 채 코만 숙임(드룹)."""
    return rot2(P, SEAL_SL, math.radians(th))
def xf_flap_s(P, d):
    """틈 없는 가짜 플랩: 뒤로 안 빠지고 코 윗점 둘레로만 꺾임(단순 플랩)."""
    return rot2(P, SEAL_FL, -math.radians(d))

# =====================================================================
# 3D 토막(z = 날개폭 방향). 단면 좌표 s → x = s·C, y = h·C
# =====================================================================
ZC = -1500.0                     # 절개(트랙 갈비) 위치
ZA, ZB = -2900.0, 600.0          # 토막 끝
ZF_OPEN = -3500.0                # 여는 장면은 토막을 길게(날개처럼 보이게)
def earclip2(P):
    """튼튼한 귀자르기(오목한 초승달 모양도): 귀가 안 나오면 가장 납작한 꼭짓점을 버리고 계속."""
    P = np.asarray(P, float); idx = list(range(len(P))); out = []
    def cr(a, b, c_): return (P[b][0] - P[a][0]) * (P[c_][1] - P[a][1]) - (P[b][1] - P[a][1]) * (P[c_][0] - P[a][0])
    guard = 0
    while len(idx) > 3 and guard < 20000:
        guard += 1; found = False
        for k in range(len(idx)):
            a, b, c_ = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            if cr(a, b, c_) <= 1e-9: continue
            A, B, Cc = P[a], P[b], P[c_]; ok = True
            for o in idx:
                if o in (a, b, c_): continue
                q = P[o]
                d1 = (B[0] - A[0]) * (q[1] - A[1]) - (B[1] - A[1]) * (q[0] - A[0])
                d2 = (Cc[0] - B[0]) * (q[1] - B[1]) - (Cc[1] - B[1]) * (q[0] - B[0])
                d3 = (A[0] - Cc[0]) * (q[1] - Cc[1]) - (A[1] - Cc[1]) * (q[0] - Cc[0])
                if d1 >= -1e-9 and d2 >= -1e-9 and d3 >= -1e-9: ok = False; break
            if ok: out.append((a, b, c_)); idx.pop(k); found = True; break
        if not found:
            k = int(np.argmin([abs(cr(idx[k - 1], idx[k], idx[(k + 1) % len(idx)])) for k in range(len(idx))]))
            idx.pop(k)
    if len(idx) == 3: out.append(tuple(idx))
    return out
def extrude2(P, depth, mat, **kw):
    P = np.asarray(P, float)
    keep = [0]
    for i in range(1, len(P)):
        if np.hypot(*(P[i] - P[keep[-1]])) > 1e-6 * max(1.0, np.abs(P).max()): keep.append(i)
    if np.hypot(*(P[keep[-1]] - P[keep[0]])) < 1e-6 * max(1.0, np.abs(P).max()): keep.pop()
    P = P[keep]; n = len(P); d = depth / 2
    V = np.vstack([np.c_[P, -np.full(n, d)], np.c_[P, np.full(n, d)]])
    tri = earclip2(P)
    F = [(n + a, n + b, n + c_) for (a, b, c_) in tri] + [(c_, b, a) for (a, b, c_) in tri]
    for i in range(n):
        j = (i + 1) % n; F += [(i, j, n + j), (i, n + j, n + i)]
    return Mesh(V, F, mat, **kw)
def ccw(P):
    P = np.asarray(P, float)
    a = 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
    return P if a > 0 else P[::-1]
def ext(P2d, mat, oid, cap=None, z0=ZA, z1=ZB, clip=True, **kw):
    P = ccw(np.asarray(P2d, float) * C)
    m = extrude2(P, z1 - z0, mat, oid=oid, **kw).xf(T(0, 0, (z0 + z1) / 2))
    if clip and cap: m.clip = [((0, 0, 1), ZC)]; m.cap = cap
    return m

def wing_static(zf=ZA):
    ms = [ext(poly_lefix(), 'skin', 10, 'c_fix', z0=zf), ext(poly_spar(S_FS, S_FS + 0.01), 'track', 11, 'c_spar', z0=zf),
          ext(poly_spar(S_RS, S_RS + 0.01), 'track', 11, 'c_spar', z0=zf), ext(poly_skin(True), 'skin', 12, 'c_skin', z0=zf),
          ext(poly_skin(False), 'skind', 13, 'c_skin', z0=zf), ext(poly_fuel(), 'skin', 14, 'c_fuel', z0=zf), ext(poly_tefix(), 'skin', 15, 'c_fix', z0=zf)]
    # 고정 덮개 앞부분(트랙 카누)
    fr = [(0.50, L(0.50) + 0.004), (0.70, L(0.70) + 0.004), (0.73, L(0.72) - 0.072), (0.62, L(0.62) - 0.064), (0.54, L(0.54) - 0.035)]
    ms.append(ext(fr, 'fair', 16, 'c_fair', z0=ZC - 200, z1=ZC + 200))
    return ms

def moving(th, d, sp, sealed=False, zf=ZA):
    """슬랫 th°, 플랩 d°, 스포일러 sp° → 움직이는 조각들(메시)."""
    xs_, xf_ = (xf_slat_s, xf_flap_s) if sealed else (xf_slat, xf_flap)
    ms = [ext(xs_(poly_slat(), th), 'slat', 20, 'c_slat', z0=zf), ext(xf_(poly_flap(), d), 'flap', 21, 'c_flap', z0=zf),
          ext(xf_spoil(poly_spoiler(), sp), 'spoil', 22, 'c_spoil', z0=zf)]
    rear = [(0.715, L(0.715) + 0.004), (1.0, L(1.0) + 0.003), (1.17, L(1.0) - 0.02), (1.06, L(1.0) - 0.05), (0.92, L(0.92) - 0.07), (0.735, L(0.73) - 0.072)]
    ms.append(ext(xf_(rear, d), 'fair', 23, 'c_fair', z0=ZC - 200, z1=ZC + 200))
    return ms

def rodmesh(p0, p1, w, mat, oid, z=ZC, depth=70):
    """두 점(시위 비율) 사이 막대(두께 w mm)."""
    p0 = np.asarray(p0, float) * C; p1 = np.asarray(p1, float) * C
    d = p1 - p0; Lr = float(np.hypot(*d)); a = math.atan2(d[1], d[0])
    return box(Lr, w, depth, mat, oid=oid).xf(chain(T(*((p0 + p1) / 2), z), Rz(a)))

def gear_poly(r, n, tooth):
    P = []
    for k in range(n * 4):
        a = 2 * math.pi * k / (n * 4); rr = r + (tooth if (k % 4) in (1, 2) else 0)
        P.append((rr * math.cos(a), rr * math.sin(a)))
    return P

def slat_track(th):
    """휜 랙 트랙: 슬랫에 붙어 함께 돎. 안쪽 테두리에 톱니."""
    a0, a1 = math.radians(84), math.radians(133)
    outer = []; inner = []
    n = 26
    for k in range(n + 1):
        a = a1 + (a0 - a1) * k / n
        outer.append((CS[0] + (RS + 0.008) * math.cos(a), CS[1] + (RS + 0.008) * math.sin(a)))
        rr = RS - 0.010 - (0.006 if k % 2 == 0 else 0.0)
        inner.append((CS[0] + rr * math.cos(a), CS[1] + rr * math.sin(a)))
    P = outer + inner[::-1]
    return [ext(xf_slat(P, th), 'track', 30, None, z0=ZC - 30, z1=ZC + 30, clip=False)]

def pinion(th):
    ang = -math.radians(th) * RS / PIN_R          # 랙이 원호 따라 움직인 길이만큼 피니언이 돎
    g = np.asarray(gear_poly(PIN_R * C, 12, 0.008 * C))
    g = rot2(g, (0, 0), ang) + np.asarray(PIN_C) * C
    m = extrude(ccw(g), 80, 'gear', oid=31).xf(T(0, 0, ZC))
    hub = cyl(0.008 * C, 90, 10, 'screw', oid=32).xf(chain(T(PIN_C[0] * C, PIN_C[1] * C, ZC), Rx(math.pi / 2)))
    shaft = cyl(0.006 * C, 1400, 10, 'screw', oid=33, pattern=lambda Pw, a=ang: np.where(((Pw[:, 2] / 90.0 + a * 0.7) % 2) < 1, 0, -1)).xf(
        chain(T(PIN_C[0] * C, PIN_C[1] * C, ZC - 700), Rx(math.pi / 2)))
    return [m, hub, shaft]

TRK0 = (0.60, L(0.62) - 0.05); TRK1 = (1.10, L(0.62) - 0.05 - 0.035)
def trk_pt(u):
    return (TRK0[0] + (TRK1[0] - TRK0[0]) * u, TRK0[1] + (TRK1[1] - TRK0[1]) * u)
def flap_mech(d):
    dx, dy = flap_kin(d)
    ms = [rodmesh(TRK0, TRK1, 0.016 * C, 'track', 40, depth=60)]
    # 캐리지(트랙 위를 미끄러짐): 플랩 코 아래
    u = (0.70 - TRK0[0] + dx) / (TRK1[0] - TRK0[0])
    cp = np.array(trk_pt(u)); cp[1] += 0.016
    ms.append(rodmesh(cp - (0.03, 0), cp + (0.03, 0), 0.022 * C, 'screw', 41, depth=110))
    # 캐리지 → 플랩 코 받침대
    fp = xf_flap([FLAP_PIV], d)[0]
    ms.append(rodmesh(cp, fp, 0.012 * C, 'track', 42, depth=50))
    # 뒤 링크(트랙 끝 → 플랩 뒤쪽 아래)
    rp = xf_flap([(0.86, L(0.86) + 0.004)], d)[0]
    ms.append(rodmesh(trk_pt(0.92), rp, 0.010 * C, 'track', 43, depth=50))
    # 볼스크루(트랙 위 나란히, 회전): 나선 무늬가 돎
    s0 = np.array(trk_pt(0.0)) + (0.0, 0.03); s1 = np.array(trk_pt(0.62)) + (0.0, 0.03)
    rot = dx * C / 60.0          # 그림용 리드 60mm
    dd = (s1 - s0) * C; Lr = float(np.hypot(*dd)); a = math.atan2(dd[1], dd[0])
    def helix(Pw, r=rot, s0=s0, a=a):
        q = (Pw[:, 0] - s0[0] * C) * math.cos(a) + (Pw[:, 1] - s0[1] * C) * math.sin(a)
        ang = np.arctan2(Pw[:, 2] - ZC, (Pw[:, 1] - s0[1] * C) * math.cos(a) - (Pw[:, 0] - s0[0] * C) * math.sin(a))
        return np.where(((q / 60.0 + ang / (2 * math.pi) - r) % 1) < 0.5, 1, -1)
    sc = cyl(0.009 * C, Lr, 12, 'screw', oid=44, pattern=helix).xf(chain(T(*(s0 * C), ZC), Rz(a - math.pi / 2), T(0, Lr / 2, 0)))
    ms.append(sc)
    # 나사 너트(캐리지와 같이) + 앞 기어박스 + 전동축(날개폭 방향, 돎)
    nut = np.array([cp[0], s0[1] + (s1[1] - s0[1]) * (cp[0] - s0[0]) / (s1[0] - s0[0])])
    ms.append(rodmesh(nut - (0.02, 0), nut + (0.02, 0), 0.03 * C, 'gear', 45, depth=130))
    ms.append(box(0.05 * C, 0.05 * C, 200, 'gear', oid=46).xf(T(s0[0] * C - 0.02 * C, s0[1] * C, ZC)))
    ms.append(cyl(0.007 * C, 2600, 10, 'screw', oid=47, pattern=lambda Pw, r=rot: np.where(((Pw[:, 2] / 120.0 + r) % 2) < 1, 0, -1)).xf(
        chain(T(s0[0] * C - 0.02 * C, s0[1] * C, ZC - 1300), Rx(math.pi / 2))))
    return ms

ZW = ZF_OPEN - 1500.0
def backdrop():
    def wallp(Pw):
        gx = np.abs(((Pw[:, 0] / 1300.0) + 0.5) % 1 - 0.5) < 0.02
        gy = np.abs(((Pw[:, 1] / 1100.0) + 0.5) % 1 - 0.5) < 0.02
        return np.where(gx | gy, -2, 0)
    ms = [box(30000, 16000, 100, 'wall', pattern=wallp, outline=False, oid=901).xf(T(3000, 0, ZW))]
    for i, x in enumerate((-4500, -800, 2900, 6600, 10300)):
        ms.append(box(2600, 3400, 30, 'win', emit=True, pattern=lambda Pw: city(Pw / 900.0), oid=910 + i, outline=False).xf(T(x, 2200, ZW + 60)))
        for ddx in (-1360, 1360):
            ms.append(box(120, 3600, 100, 'trim', oid=930 + i).xf(T(x + ddx, 2200, ZW + 80)))
        ms.append(box(2840, 140, 160, 'trim', oid=950 + i).xf(T(x, 420, ZW + 100)))
    return ms

def section_scene(th, d, sp, mech=True, back=True, sealed=False, zf=ZA):
    ms = []
    if back: ms += cached('back', backdrop)
    ms += cached(('wstat', zf), lambda: wing_static(zf))
    ms += cached(('mov', round(th, 2), round(d, 2), round(sp, 2), sealed, zf), lambda: moving(th, d, sp, sealed, zf))
    if mech:
        ms += cached(('strk', round(th, 2)), lambda: slat_track(th))
        ms += pinion(th)
        ms += flap_mech(d)
    return ms

# =====================================================================
# 날개 단면 윤곽(기류선용): 현재 설정의 위·아래 포락선
# =====================================================================
def pieces2d(th, d, sp, sealed=False):
    xs_, xf_ = (xf_slat_s, xf_flap_s) if sealed else (xf_slat, xf_flap)
    out = [xs_(poly_slat(), th), np.asarray(poly_lefix()), np.asarray(poly_skin(True)), np.asarray(poly_fuel()), np.asarray(poly_skin(False)),
           np.asarray(poly_tefix()), xf_(poly_flap(), d), xf_spoil(poly_spoiler(), sp)]
    return out
def envelope(polys, xs):
    top = np.full(len(xs), -np.inf); bot = np.full(len(xs), np.inf)
    for P in polys:
        P = np.asarray(P, float); Q = np.roll(P, -1, 0)
        for (a, b) in zip(P, Q):
            x0, x1 = a[0], b[0]
            if abs(x1 - x0) < 1e-9: continue
            lo, hi = min(x0, x1), max(x0, x1)
            m = (xs >= lo) & (xs <= hi)
            if not m.any(): continue
            y = a[1] + (b[1] - a[1]) * (xs[m] - x0) / (x1 - x0)
            top[m] = np.maximum(top[m], y); bot[m] = np.minimum(bot[m], y)
    return top, bot

XS = np.linspace(-0.9, 2.2, 200)
def streamlines(th, d, sp, sealed=False, sep=0.0):
    """기류선 [(xs, ys, 위?)]. sep>0이면 윗면 가까운 선이 중간에서 떨어져 나감(실속)."""
    key = ('sl', round(th, 2), round(d, 2), round(sp, 2), sealed, round(sep, 2))
    if key in _cache: return _cache[key]
    top, bot = envelope(pieces2d(th, d, sp, sealed), XS)
    has = np.isfinite(top)
    i0 = np.argmax(has); i1 = len(XS) - 1 - np.argmax(has[::-1])
    le, te = XS[i0], XS[i1]
    idx = np.nonzero(has)[0]
    mid = np.interp(np.arange(len(XS)), idx, (top[idx] + bot[idx]) / 2)
    half = np.where(has, (top - bot) / 2, 0.0)
    top = np.where(has, top, np.interp(np.arange(len(XS)), idx, top[idx])); bot = np.where(has, bot, np.interp(np.arange(len(XS)), idx, bot[idx]))
    has = (np.arange(len(XS)) >= i0) & (np.arange(len(XS)) <= i1)
    ymid_te = mid[i1]; slope = (mid[i1] - mid[max(i0, i1 - 12)]) / (XS[i1] - XS[max(i0, i1 - 12)])
    lift = max(0.15, -slope * 2.2 + 0.25 + 0.25 * (th / 27.0))
    if sp > 10: lift *= 0.35
    D = np.empty(len(XS))
    for j, x in enumerate(XS):
        if x < le: D[j] = mid[i0] + lift * 0.05 * math.exp((x - le) / 0.35)
        elif x > te:
            q = x - te; D[j] = ymid_te + slope * 0.45 * 0.6 * (1 - math.exp(-q / 0.45)) - lift * 0.02 * q
        else: D[j] = mid[j]
    k = np.ones(15) / 15; Dp = np.pad(D, 7, mode='edge'); D = np.convolve(Dp, k, 'valid')
    hp = np.pad(half, 7, mode='edge'); half = np.convolve(hp, k, 'valid')
    out = []
    for h in (0.42, 0.30, 0.20, 0.12, 0.06):
        w = math.exp(-h / 0.55)
        y = h + D * w + half * math.exp(-h / 0.12)
        y = np.where(has, np.maximum(y, top + 0.012), y)
        if sep > 0 and h <= 0.20:
            xs0 = 0.30 + (le if le < 0 else 0)
            j0 = np.searchsorted(XS, xs0)
            yy = y.copy(); y0 = y[j0]; s0 = (y[j0] - y[j0 - 3]) / (XS[j0] - XS[j0 - 3])
            lift_off = y0 + np.maximum(0, XS - XS[j0]) * max(s0, 0.02) + np.maximum(0, XS - XS[j0]) ** 1.3 * 0.05 * (0.2 - h) / 0.2 * 3
            yy[j0:] = y[j0:] * (1 - sep) + lift_off[j0:] * sep
            y = yy
        out.append((XS.copy(), y, True))
    for h in (-0.07, -0.14, -0.23, -0.34):
        w = math.exp(h / 0.55)
        y = h + D * w - half * math.exp(h / 0.12)
        y = np.where(has, np.minimum(y, bot - 0.012), y)
        out.append((XS.copy(), y, False))
    res = (out, le, te, top, bot)
    if len(_cache) > 400: _cache.clear()
    _cache[key] = res
    return res

# =====================================================================
# 카메라(jet와 같은 도구)
# =====================================================================
LIGHT_T = np.array([-0.35, 0.8, 0.5]); LIGHT_T = LIGHT_T / np.linalg.norm(LIGHT_T)
US = 0.003
S01 = Sc(US)
def _wrap(f): return lambda Pw: f(Pw / US)
_SC = {}
def rend(ms, cam, bg=BG):
    out = []
    for m in ms:
        if m is None: continue
        k = id(m); mm = _SC.get(k)
        if mm is None or mm[0] is not m:
            q = m.xf(S01)
            if m.pattern is not None: q.pattern = _wrap(m.pattern)
            if m.clip is not None:
                cl = m.clip if isinstance(m.clip, list) else [m.clip]
                q.clip = [(n, dd * US) for (n, dd) in cl]
            mm = (m, q)
            if len(_SC) > 4000: _SC.clear()
            _SC[k] = mm
        out.append(mm[1])
    return render(out, cam, M, bg=bg, light=LIGHT_T)

def oshot(target, yaw, elev, half, dist=60000.0):
    y, e = math.radians(yaw), math.radians(elev)
    dd = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    fov = 2 * math.degrees(math.atan(half / dist))
    return (tuple(np.asarray(target, float) + dd * dist), tuple(target), fov)
def lift_shot(sh, px, H=480):
    if not px: return sh
    e = np.asarray(sh[0], float); tg = np.asarray(sh[1], float); fv = sh[2]
    dd = e - tg; dist = np.linalg.norm(dd); f = -dd / dist
    r = np.cross(f, (0.0, 1.0, 0.0)); r /= np.linalg.norm(r); up = np.cross(r, f)
    ortho = dist * US * math.tan(math.radians(fv) / 2); ppu = round((H / 2) / ortho * 2) / 2
    w = px / ppu / US
    return (tuple(e - up * w), tuple(tg - up * w), fv)
def shot_move(sh, dv):
    dv = np.asarray(dv, float); return (tuple(np.asarray(sh[0]) + dv), tuple(np.asarray(sh[1]) + dv), sh[2])
def zoom_shot(sh, f):
    return (sh[0], sh[1], 2 * math.degrees(math.atan(math.tan(math.radians(sh[2]) / 2) * f)))
def camof(sh, W=270, H=480): return Cam(np.asarray(sh[0]) * US, np.asarray(sh[1]) * US, fov=sh[2], W=W, H=H)
def us(sh): return (tuple(np.asarray(sh[0], float) * US), tuple(np.asarray(sh[1], float) * US), sh[2])
def gcm(a, b, k):
    """camof 단위로 a→b 연속 이동(smoothstep, 끝점은 원래 도트 카메라)."""
    return glide_cam(us(a), us(b), k)
def sdb(cx): return cx.u / cx.beat   # 카메라용 매끈한 박(박 강세로 몰리지 않음)
def P2(cam, p):
    s, _ = cam.proj(np.asarray(p, float) * US); return float(s[0]), float(s[1])
def S2(cam, sxy, z=ZC + 40):
    return P2(cam, (sxy[0] * C, sxy[1] * C, z))

def center_shot(sh, pts_mm, cy=262.0, cxp=135.0):
    """투영한 점들의 상자 가운데가 (cxp, cy)에 오도록 카메라를 옆·위로 옮김."""
    for _ in range(2):
        cam = camof(sh); S, _z = cam.proj(np.asarray(pts_mm, float) * US)
        dx = (S[:, 0].min() + S[:, 0].max()) / 2 - cxp; dy = (S[:, 1].min() + S[:, 1].max()) / 2 - cy
        ppu = (cam.H / 2) / cam.ortho
        w = (dx * cam.R[0] - dy * cam.R[1]) / ppu / US
        sh = shot_move(sh, w)
    return sh
def sec_pts(th, d, s_lo=-1.0, s_hi=9.0, y_lo=-9.0, z_far=ZA):
    """설정(th, d)의 단면 점들 + 토막 먼 끝(윗면) → 화면 상자 계산용."""
    P = np.vstack([xf_slat(poly_slat(), th), np.asarray(poly_lefix()), np.asarray(poly_tefix()), xf_flap(poly_flap(), d),
                   xf_flap([(1.17, L(1.0) - 0.02), (0.92, L(0.92) - 0.07)], d), np.asarray([(0.62, L(0.62) - 0.064)])])
    P = P[(P[:, 0] >= s_lo) & (P[:, 0] <= s_hi) & (P[:, 1] >= y_lo)]
    near = np.c_[P * C, np.full(len(P), ZC)]
    far = np.c_[P * C, np.full(len(P), z_far)]
    return np.vstack([near, far])

SHOT = {
    'open':  center_shot(oshot((2600.0, -250.0, ZC - 700.0), -45, 14.4775, 4900.0), sec_pts(27, 40, z_far=ZF_OPEN), cy=268),
    'side':  center_shot(oshot((2550.0, -150.0, ZC), 0, 14.4775, 4900.0), sec_pts(0, 0), cy=238),
    'lift':  center_shot(oshot((2300.0, -200.0, ZC - 500.0), -45, 14.4775, 5000.0), sec_pts(27, 40), cy=228),
    'le':    center_shot(oshot((420.0, -60.0, ZC), 0, 14.4775, 1550.0), sec_pts(27, 0, -0.12, 0.32), cy=272, cxp=128),
    'te':    center_shot(oshot((3650.0, -320.0, ZC), 0, 30.0, 2350.0), sec_pts(27, 40, 0.52, 2.0), cy=268, cxp=138),
    'flat':  center_shot(oshot((2700.0, -150.0, ZC), 0, 0.0, 5400.0), sec_pts(27, 40), cy=262, cxp=142),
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
    im = Image.new('L', (len(s) * size + 8, size + 8), 0); dr = ImageDraw.Draw(im); dr.fontmode = '1'
    if size == 11:
        import re as _re
        fr_ = _FT.get('r11') or _FT.setdefault('r11', ImageFont.truetype(os.path.join(FONTD, 'Galmuri11.ttf'), 11))
        xx = 1
        for run in _re.findall(r'\d+|\D+', s):
            if run[0].isdigit():
                dr.text((xx, 0), run, font=fr_, fill=255); dr.text((xx + 1, 0), run, font=fr_, fill=255); xx += dr.textlength(run, font=fr_) + 1
            else:
                dr.text((xx, 0), run, font=f, fill=255); xx += dr.textlength(run, font=f)
    else:
        dr.text((1, 0), s, font=f, fill=255)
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

def callout(img, s, tx, ty, px, py, col, size=11):
    tx = min(max(tx, 40), 230); ty = min(max(ty, 172), 395)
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

def panel(img, x0, y0, x1, y1):
    img[y0 - 1:y1 + 1, x0 - 1:x1 + 1] = INK; img[y0:y1, x0:x1] = hx('3a4466'); img[y0 + 1:y1 - 1, x0 + 1:x1 - 1] = hx('101528')

def bar(img, x0, y0, w, h, frac, col):
    img[y0:y0 + h, x0:x0 + w] = hx('181425')
    ww = int(round(w * max(0.0, min(1.0, frac))))
    if ww > 0:
        img[y0:y0 + h, x0:x0 + ww] = col
        img[y0:y0 + 1, x0:x0 + ww] = np.minimum(255, np.asarray(col, float) * 1.3 + 30)
        img[y0 + h - 1:y0 + h, x0:x0 + ww] = np.asarray(col, float) * 0.6

def accent(cx): return math.exp(-cx.beat_since / 0.09)
def tag_at(cx, y, x=8): cx.tag_xy = (x, int(max(165, min(385, y))))
def eo(f, p=2.2):
    f = min(1.0, max(0.0, f)); return 1 - (1 - f) ** p
def gbeat(cx):
    sid = cx.seg['id']
    if sid in ('real', 'loop'): return SEG_B0[sid] + cx.u / BEAT
    return SEG_B0[sid] + CYCLE_BEATS * cx.seg.get('slow', 1) * (cx.cyc + cx.ph)
def keyed(keys, db):
    """박마다 값 keys[k] → keys[k+1] (구간 안 박 위치 db, 박자 강세로 이미 휘어진 시간)."""
    k = int(math.floor(db)); f = db - k
    if k >= len(keys) - 1: return keys[-1]
    if k < 0: return keys[0]
    return keys[k] + (keys[k + 1] - keys[k]) * f

# ---------- 기류 ----------
AIR_HI = hx('2ce8f5'); AIR_LO = hx('86c8f0'); AIR_DIM = hx('124e89'); AIR_JET = hx('ffffff')
def draw_flow(img, cam, flow, clock=0.0, z=ZC + 60, speed_up=1.0, dash=0.16, gap=0.12, cols=None, streak=False, sel=None, fr=None):
    """기류선을 점선으로(점선이 흐름 방향으로 움직임). clock은 시위 단위 이동량(위 1.25배, 아래 0.85배)."""
    lines, le, te, top, bot = flow
    H, W = img.shape[:2]
    for li, (xs, ys, up) in enumerate(lines):
        if sel is not None and li not in sel: continue
        S, _ = cam.proj(np.stack([xs * C, ys * C, np.full(len(xs), z)], 1) * US)
        seg = np.hypot(np.diff(S[:, 0]), np.diff(S[:, 1])); arc = np.concatenate([[0], np.cumsum(seg)])
        wx = np.concatenate([[0], np.cumsum(np.hypot(np.diff(xs), np.diff(ys)))])   # 시위 단위 길이
        v = (1.25 if up else 0.75) * speed_up
        ph = (wx - clock * v) % (dash + gap)
        on = ph < dash
        col = cols[li] if cols is not None else (AIR_HI if up else AIR_LO)
        nn = int(arc[-1]) + 2
        t = np.linspace(0, arc[-1], nn)
        idx = np.clip(np.searchsorted(arc, t) - 1, 0, len(xs) - 2)
        k = (t - arc[idx]) / np.maximum(seg[idx], 1e-6)
        px = S[idx, 0] + (S[idx + 1, 0] - S[idx, 0]) * k; py = S[idx, 1] + (S[idx + 1, 1] - S[idx, 1]) * k
        onp = on[idx] | on[np.minimum(idx + 1, len(on) - 1)]
        xi = np.round(px).astype(int); yi = np.round(py).astype(int)
        ok = (xi >= 0) & (xi < W) & (yi >= 0) & (yi < H)
        if fr is not None:
            okk = ok.copy(); o = fr.oid[np.clip(yi, 0, H - 1), np.clip(xi, 0, W - 1)]
            ok = okk & ((o == 0) | (o >= 900))
        dimm = ok & ~onp
        img[yi[dimm], xi[dimm]] = AIR_DIM * 0.8
        m = ok & onp
        img[yi[m], xi[m]] = col
        if streak:
            m2 = m & (yi + 1 < H); img[yi[m2] + 1, xi[m2]] = col * 0.6

def swirls(img, cam, cx0, cy0, n, t, z=ZC + 60):
    """실속 소용돌이: 윗면 뒤쪽에 도는 고리들."""
    for i in range(n):
        h1 = hash01(i, 3); h2 = hash01(i, 7)
        sx = cx0 + 0.12 + i * 0.16 + 0.05 * ((t * 0.4 + h1) % 1)
        sy = cy0 + 0.03 + 0.05 * h2 + 0.025 * i
        x, y = S2(cam, (sx, sy), z)
        r = 3 + 2 * h2 + i * 0.6
        for q in range(10):
            a = 2 * math.pi * q / 10 + t * 3 * (1 if i % 2 else -1)
            xx = int(round(x + r * math.cos(a))); yy = int(round(y + r * 0.8 * math.sin(a)))
            if 0 <= xx < 270 and 0 <= yy < 480: img[yy, xx] = hx('f77622') if q < 7 else INK

def slot_jet(img, cam, pts, clock, col=AIR_JET, z=ZC + 70, n=6):
    """틈을 빠져나가는 센 바람: 경로 pts(시위 비율)를 따라 알갱이가 빠르게."""
    P = np.asarray(pts, float); seg = np.hypot(*np.diff(P, axis=0).T); cl = np.concatenate([[0], np.cumsum(seg)]) / seg.sum()
    for i in range(n):
        s = (clock * 1.6 + i / n) % 1.0
        j = min(len(seg) - 1, np.searchsorted(cl, s, side='right') - 1); k = (s - cl[j]) / max(cl[j + 1] - cl[j], 1e-6)
        q = P[j] + (P[j + 1] - P[j]) * k
        x, y = S2(cam, q, z)
        for (dx, dy, c_) in ((1, 1, INK), (0, 0, col)):
            xx, yy = int(round(x)) + dx, int(round(y)) + dy
            img[max(0, yy - 1):yy + 1, max(0, xx - 1):xx + 2] = c_
        q2 = P[j] + (P[j + 1] - P[j]) * max(0, k - 0.25)
        x2, y2 = S2(cam, q2, z); line2(img, x2, y2, x, y, col * 0.75)

# =====================================================================
# 설정(레버) 표
# =====================================================================
CONF = {'0': (0, 0, 0), '1': (18, 0, 0), '1F': (18, 10, 0), '2': (22, 15, 0), '3': (22, 20, 0), 'F': (27, 40, 0)}
FULL = CONF['F']

def lever_badge(img, x, y, name, col=hx('fee761')):
    ptext(img, name, x, y, col, 11, box=True, center=True)

# =====================================================================
# 구간 그림
# =====================================================================
def draw_open(cx, ph, B):
    """여는 장면(실제 속도, 1박 주기): 착륙 설정(FULL) 날개 토막, 공기가 실제 속도로 휙휙.
    1박(0.659초)에 공기는 46m = 시위 10.8개 → 점선이 박마다 정수 번 돌게(OPEN_CLOCK = 11.2)."""
    th, d, sp = FULL
    cam = camof(SHOT['open'])
    ms = section_scene(th, d, sp, zf=ZF_OPEN)
    fr = rend(ms, cam); bg_dots(fr, 0)
    img = fr.col
    flow = streamlines(th, d, sp)
    draw_flow(img, cam, flow, fr=fr, clock= ph * OPEN_CLOCK, streak=True)   # 위 1박에 14시위, 아래 8.4시위(평균 11.2 ≈ 실제 10.8시위), 점선 칸 정수 번
    a = accent(cx)
    x, y = S2(cam, (-0.05, -0.02))
    if a > 0.12: star(img, x, y, 3 + 7 * a); burst(img, x, y, 1 - a, n=8, r0=5, r1=14, col=AIR_HI)
    x1, y1 = S2(cam, (-0.03, 0.06)); callout(img, '슬랫 27°', 60, 196, x1, y1, hx('a8f0a0'))
    x2, y2 = S2(cam, xf_flap([(0.90, 0.0)], d)[0]); callout(img, '플랩 40°', 205, 360, x2, y2, hx('86c8f0'))
    tag_at(cx, 380)
    return img

def draw_real(cx):
    ph = (cx.u / cx.beat) % 1.0
    return draw_open(cx, ph, gbeat(cx))

def speed_gauge(img, x0, y0, kt, a):
    """둥근 속도계(노트): 0~500."""
    cxp, cyp, r = x0, y0, 26
    yy, xx = np.mgrid[cyp - r - 3:cyp + r + 4, cxp - r - 3:cxp + r + 4]
    dd = np.hypot(xx - cxp, yy - cyp)
    sub = img[cyp - r - 3:cyp + r + 4, cxp - r - 3:cxp + r + 4]
    sub[dd <= r + 3] = INK; sub[dd <= r + 1] = hx('3a4466'); sub[dd <= r - 1] = hx('101528')
    for v in range(0, 501, 50):
        an = math.radians(225 - 270 * v / 500)
        r0 = r - (6 if v % 100 == 0 else 3)
        line2(img, cxp + r0 * math.cos(an), cyp - r0 * math.sin(an), cxp + (r - 1) * math.cos(an), cyp - (r - 1) * math.sin(an), hx('c0cbdc'))
    an = math.radians(225 - 270 * kt / 500)
    for o in ((1, 0), (0, 1)):
        line2(img, cxp + o[0], cyp + o[1], cxp + o[0] + (r - 5) * math.cos(an), cyp + o[1] - (r - 5) * math.sin(an), INK)
    line2(img, cxp, cyp, cxp + (r - 5) * math.cos(an), cyp - (r - 5) * math.sin(an), hx('feae34') if a < 0.3 else WHT)
    img[cyp - 1:cyp + 2, cxp - 1:cxp + 2] = hx('feae34')
    ptext(img, f'{int(round(kt))}노트', cxp, cyp + r + 6, WHT, 11, box=True, center=True)

def draw_clean(cx):
    B = gbeat(cx); db = B - SEG_B0['clean']; k = min(7, int(db)); a = accent(cx)
    th, d, sp = CONF['0']
    sh = shot_move(SHOT['side'], ((min(7.0, max(0.0, sdb(cx) - 0.5)) - 3.5) * 40.0, 0, 0))   # 박마다 툭 대신 일정하게 천천히 옆으로
    cam = camof(sh)
    ms = section_scene(th, d, sp)
    fr = rend(ms, cam); bg_dots(fr, B)
    img = fr.col
    flow = streamlines(th, d, sp)
    kt = keyed([450, 450, 450, 450, 450, 380, 300, 220, 137], db)
    clock = db * 0.42 * (kt / 137.0)
    draw_flow(img, cam, flow, fr=fr, clock= clock)
    # 박마다 부품 하나 반짝(앞 4박) / 속도 한 칸 줄어듦(뒤 4박)
    pts = [(0.06, 0.03), (0.38, 0.0), (0.67, U(0.67) - 0.005), (0.88, 0.0)]
    if db < 4:
        x, y = S2(cam, pts[k])
        if a > 0.12: star(img, x, y, 3 + 7 * a); burst(img, x, y, 1 - a, n=8, r0=6, r1=16)
        if k == 1:
            xf, yf = S2(cam, (0.40, 0.02)); ptext(img, '연료', xf, yf - 5, hx('86c8f0'), 9, box=False, center=True)
    else:
        if a > 0.12:
            x, y = 200, 338; star(img, x, y - 30, 3 + 6 * a, hx('feae34'))
    speed_gauge(img, 200, 322, kt, a)
    # 시위 자(4.29m)
    xa, ya = S2(cam, (0.0, -0.16)); xb, yb = S2(cam, (1.0, -0.16))
    for o in (1, 0):
        c_ = INK if o else hx('fee761')
        line2(img, xa, ya + o, xb, yb + o, c_); line2(img, xa + o, ya - 4, xa + o, ya + 4, c_); line2(img, xb + o, yb - 4, xb + o, yb + 4, c_)
    ptext(img, '4.29m', (xa + xb) / 2, ya + 5, hx('fee761'), 11, box=True, center=True)
    if db >= 4: ptext(img, '순항 450 → 접근 137', 92, 300, WHT, 9, box=True, center=True)
    tag_at(cx, 168, 150)
    return img

def draw_lift(cx):
    B = gbeat(cx); db = B - SEG_B0['lift']; k = min(7, int(db)); f = db - k; a = accent(cx)
    # 뒤 4박: 박마다 레버 한 칸(0 → 1 → 2 → 3 → FULL)
    seq = ['0', '0', '0', '0', '0', '1F', '2', '3', 'F']
    c0 = CONF[seq[k]]; c1 = CONF[seq[min(8, k + 1)]]
    th = c0[0] + (c1[0] - c0[0]) * f; d = c0[1] + (c1[1] - c0[1]) * f
    cam = gcm(SHOT['lift'], zoom_shot(SHOT['lift'], 1.0 - 0.012 * 7), sdb(cx) / 7)   # 박마다 툭 대신 0~7박 동안 천천히 다가감
    ms = section_scene(th, d, 0)
    fr = rend(ms, cam); bg_dots(fr, B)
    img = fr.col
    flow = streamlines(round(th), round(d), 0)
    draw_flow(img, cam, flow, fr=fr, clock= db * 0.42)
    # 계산판: 같은 무게를 들려면 ½ρv²·S·C_L 이 같아야 함
    panel(img, 14, 300, 256, 398)
    ptext(img, '양력 = ½ ρ v² × S × CL', 135, 306, hx('fee761'), 9, box=False, center=True)
    rows = [('속도 v', '÷3.3', 'v² → 1/10.8', hx('feae34'), 1 / 10.8),
            ('공기 ρ', '×3.2', '낮은 하늘이 진함', hx('86c8f0'), 3.22 / 10.8),
            ('S × CL', '×3.3', '날개가 키운다', hx('63c74d'), 1.0)]
    # 양력 막대: 1.0(필요) 대비 지금
    vals = [1.0, 1 / 10.8, 3.22 / 10.8, 3.22 / 10.8, 3.22 / 10.8, 0.5, 0.68, 0.84, 1.0]
    g = keyed(vals, db)
    for q in range(min(3, k + 1) if k < 4 else 3):
        nm, op, note, col, _ = rows[q]
        yy = 322 + q * 16
        ptext(img, nm, 22, yy, col, 9, box=False)
        ptext(img, op, 92, yy, WHT, 11, box=False)
        ptext(img, note, 130, yy, hx('c0cbdc'), 9, box=False)
    ptext(img, '양력', 22, 375, WHT, 9, box=False)
    bar(img, 56, 377, 150, 10, g, hx('63c74d') if g > 0.97 else hx('e43b44') if g < 0.5 else hx('feae34'))
    img[374:390, 56 + 150:56 + 151] = WHT
    ptext(img, f'{int(round(g * 100))}%', 230, 376, WHT, 11, box=False, center=True)
    if a > 0.12:
        if k < 3: star(img, 120, 322 + k * 16 + 4, 2 + 5 * a)
        else: star(img, 56 + int(150 * g), 382, 3 + 6 * a, hx('63c74d'))
    if k >= 4:
        lever_badge(img, 210, 210, {'0': '레버 0', '1F': '레버 1', '2': '레버 2', '3': '레버 3', 'F': '레버 FULL'}[seq[min(8, k + 1)]])
    tag_at(cx, 168, 8)
    return img

def magnify_section(img, ms, center_s, half_mm, cx_, cy_, r, yaw=-45, el=30, src=None, extra=None):
    ish = oshot((center_s[0] * C, center_s[1] * C, ZC), yaw, el, half_mm)
    icam = Cam(np.asarray(ish[0]) * US, np.asarray(ish[1]) * US, fov=ish[2], W=2 * r + 8, H=2 * r + 8)
    ifr = rend(ms, icam)
    if extra: extra(ifr.col, icam)
    magnifier(img, ifr.col, cx_, cy_, r, src_xy=src)

def draw_slat(cx):
    B = gbeat(cx); db = B - SEG_B0['slat']; k = min(7, int(db)); a = accent(cx)
    keys = [0, 6, 12, 18, 20, 22, 24.5, 27, 27]
    th = keyed(keys, db)
    cam = gcm(SHOT['le'], zoom_shot(SHOT['le'], 1.0 - 0.015 * 6), sdb(cx) / 6)   # 박마다 툭 대신 0~6박 동안 천천히
    ms = section_scene(th, 0, 0)
    fr = rend(ms, cam); bg_dots(fr, B)
    img = fr.col
    flow = streamlines(round(th * 2) / 2, 0, 0)
    draw_flow(img, cam, flow, fr=fr, clock= db * 0.21, sel=[2, 3, 4, 5, 6])
    # 피니언 위치에 확대경
    px, py = S2(cam, PIN_C, ZC + 40)
    magnify_section(img, ms, PIN_C, 380.0, 212, 236, 36, yaw=0, el=14.4775, src=(px, py))
    ptext(img, '피니언 + 랙', 212, 276, hx('fee761'), 9, box=True, center=True)
    # 슬랫 각 표시
    ptext(img, f'{th:.0f}°', 60, 340, WHT, 11, box=True, center=True)
    names = {3: '레버 1 · 18°', 5: '레버 2·3 · 22°', 7: 'FULL · 27°'}
    best = max([q for q in names if q <= k], default=None)
    if best is not None: lever_badge(img, 80, 366, names[best])
    sx, sy = S2(cam, xf_slat([(0.0, 0.0)], th)[0])
    if a > 0.12:
        star(img, px, py, 3 + 6 * a); burst(img, sx, sy, 1 - a, n=8, r0=5, r1=14, col=hx('a8f0a0'))
    # 원호 화살표(슬랫이 가는 길)
    pts = [S2(cam, xf_slat([(-0.02, 0.0)], t)[0]) for t in np.linspace(0, 27, 7)]
    for (p0, p1) in zip(pts[:-1], pts[1:]): line2(img, p0[0], p0[1], p1[0], p1[1], hx('fee761'), dash=2)
    tag_at(cx, 168, 8)
    return img

def draw_flap(cx):
    B = gbeat(cx); db = B - SEG_B0['flap']; k = min(7, int(db)); a = accent(cx)
    keys = [0, 5, 10, 15, 20, 27, 34, 40, 40]
    d = keyed(keys, db)
    dx, _ = flap_kin(float(path_smooth(keys, sdb(cx))[0]))   # 카메라는 플랩을 박마다 툭 따라가지 않고 2박 폭으로 고르게
    sh = shot_move(SHOT['te'], (dx * C * 0.45, 0, 0))
    cam = camof(sh)
    ms = section_scene(27, d, 0)
    fr = rend(ms, cam); bg_dots(fr, B)
    img = fr.col
    flow = streamlines(27, round(d), 0)
    draw_flow(img, cam, flow, fr=fr, clock= db * 0.21, sel=[2, 3, 4, 5, 6])
    # 볼스크루 너트 위치
    s0 = np.array(trk_pt(0.0)) + (0.0, 0.03)
    u = (0.70 - TRK0[0] + dx) / (TRK1[0] - TRK0[0]); cp = np.array(trk_pt(u))
    nx, ny = S2(cam, (cp[0], s0[1] + 0.0), ZC + 40)
    magnify_section(img, ms, (cp[0], s0[1] - 0.005), 420.0, 56, 236, 36, yaw=0, el=30.0, src=(nx, ny))
    ptext(img, '나사가 돌면 너트가', 56, 276, hx('fee761'), 9, box=True, center=True)
    ptext(img, f'{d:.0f}°', 210, 340, WHT, 11, box=True, center=True)
    names = {2: '레버 1+F · 10°', 3: '레버 2 · 15°', 4: '레버 3 · 20°', 7: 'FULL · 40°'}
    best = max([q for q in names if q <= k], default=None)
    if best is not None: lever_badge(img, 190, 366, names[best])
    tx, ty = S2(cam, xf_flap([(1.0, L(1.0))], d)[0])
    if a > 0.12:
        star(img, nx, ny, 3 + 6 * a); burst(img, tx, ty, 1 - a, n=8, r0=5, r1=14, col=hx('86c8f0'))
    # 뒤로 간 거리 자(그림 기준)
    xa, ya = S2(cam, (1.0, -0.20)); xb, yb = S2(cam, (1.0 + dx, -0.20))
    if xb - xa > 4:
        for o in (1, 0):
            c_ = INK if o else hx('fee761')
            line2(img, xa, ya + o, xb, yb + o, c_); line2(img, xb + o, yb - 3, xb + o, yb + 3, c_)
        ptext(img, '뒤로', (xa + xb) / 2, ya + 4, hx('fee761'), 9, box=False, center=True)
    tag_at(cx, 168, 150)
    return img

def draw_gap(cx):
    B = gbeat(cx); db = B - SEG_B0['gap']; k = min(7, int(db)); a = accent(cx)
    th, d, sp = FULL
    sealed = db < 4
    cam = camof(SHOT['flat'])
    ms = section_scene(th, d, sp, mech=False, back=False, sealed=sealed)
    fr = rend(ms, cam); bg_dots(fr, B)
    img = fr.col
    sep = keyed([0.35, 0.65, 0.85, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0], db) if sealed else 0.0
    flow = streamlines(th, d, sp, sealed=sealed, sep=round(sep, 2))
    draw_flow(img, cam, flow, fr=fr, clock= db * 0.21)
    # 틈 위치
    ste = xf_slat([(0.15, U(0.15))], th)[0]; gap1 = (ste + np.array([0.09, U(0.09)])) / 2
    fn = xf_flap([cove_rear(dx=0.006)[0]], d)[0]; spte = (S_SP1, U(S_SP1)); gap2 = (np.array(spte) + fn) / 2 + (0.0, -0.01)
    g1 = S2(cam, gap1); g2 = S2(cam, gap2)
    if sealed:
        swirls(img, cam, 0.35, U(0.35), 5, db)
        g1 = S2(cam, SEAL_SL); g2 = S2(cam, SEAL_FL)
        for g in (g1, g2):
            x, y = g
            for o in range(-3, 4):
                img[int(y) + o:int(y) + o + 1, int(x) - 4 + o:int(x) - 1 + o] = hx('e43b44')
            img[int(y) - 3:int(y) + 4, int(x) - 1:int(x) + 2] = hx('e43b44')
            ptext(img, '막음', x, y + 9, hx('e43b44'), 9, box=True, center=True)
        if a > 0.12: x, y = S2(cam, (0.55, U(0.55) + 0.12)); star(img, x, y, 3 + 6 * a, hx('f77622'))
    else:
        lo1 = xf_slat([(0.10, L(0.10) - 0.01)], th)[0]
        slot_jet(img, cam, [lo1 + (-0.02, -0.04), lo1, gap1, (0.20, U(0.20) + 0.02), (0.45, U(0.45) + 0.03)], db * 0.5)
        slot_jet(img, cam, [(0.62, L(0.62) - 0.03), (0.70, L(0.70) - 0.005), gap2, xf_flap([(0.86, U(0.86) + 0.02)], d)[0],
                            xf_flap([(1.02, U(1.0) + 0.02)], d)[0]], db * 0.5 + 0.3)
        if a > 0.12:
            for g in ((g1, g2)[k % 2],): star(img, g[0], g[1], 3 + 6 * a, AIR_JET); burst(img, g[0], g[1], 1 - a, n=8, r0=4, r1=12, col=AIR_HI)
        ptext(img, '틈 1', g1[0], g1[1] - 18, AIR_HI, 9, box=True, center=True)
        ptext(img, '틈 2', g2[0], g2[1] - 18, AIR_HI, 9, box=True, center=True)
    lift = keyed([0.62, 0.55, 0.5, 0.46, 0.46, 0.7, 0.86, 1.0, 1.0], db)
    # 큰 양력 화살표(길이 = 양력)
    ax, ay = S2(cam, (0.45, U(0.45) + 0.05))
    Lh = int(10 + 28 * lift); colA = hx('e43b44') if sealed else hx('63c74d')
    for o in (-2, -1, 0, 1, 2):
        line2(img, ax + o + 1, ay + 1, ax + o + 1, ay - Lh + 1, INK); line2(img, ax + o, ay, ax + o, ay - Lh, colA)
    for q in range(7):
        line2(img, ax - 7 + q, ay - Lh + q, ax + 7 - q, ay - Lh + q, colA)
    ptext(img, '양력', ax + 18, ay - Lh + 2, colA, 9, box=True, center=True)
    # 양력 막대
    panel(img, 40, 350, 230, 392)
    ptext(img, '양력', 48, 357, WHT, 9, box=False)
    bar(img, 80, 358, 120, 10, lift, hx('e43b44') if sealed else hx('63c74d'))
    ptext(img, '실속!' if sealed else '붙었다', 135, 374, hx('e43b44') if sealed else hx('63c74d'), 9, box=False, center=True)
    tag_at(cx, 318, 8)
    return img

# ---------- 날개 전체(평면) ----------
Z_ROOT, Z_KINK, Z_TIP = 1950.0, 6300.0, 17900.0
def LEx(z): return (z - Z_ROOT) * math.tan(math.radians(27.0))
def TEx(z):
    if z <= Z_KINK: return 6000.0 + (z - Z_ROOT) * (LEx(Z_KINK) + 3900 - 6000) / (Z_KINK - Z_ROOT)
    return LEx(Z_KINK) + 3900 + (z - Z_KINK) * ((LEx(Z_TIP) + 1500) - (LEx(Z_KINK) + 3900)) / (Z_TIP - Z_KINK)
def chord(z): return TEx(z) - LEx(z)
def pxz(s, z): return (LEx(z) + s * chord(z), z)
SLATS = [(2500, 5300), (6300, 9100), (9200, 12000), (12100, 14800), (14900, 17200)]
FLAPS = [(Z_ROOT + 50, Z_KINK - 60), (Z_KINK + 60, 13300)]
SPOILS = [(2700, 5500), (6800, 8300), (8400, 9900), (10000, 11500), (11600, 13100)]
WT = 320.0
def slab(poly_xz, thick, mat, oid, y0=0.0, **kw):
    """평면 다각형(x, z) → 두께 thick 판(y0 = 윗면)."""
    m = extrude2(ccw([(x, z) for (x, z) in poly_xz]), thick, mat, oid=oid, **kw)
    return m.xf(chain(T(0, y0 - thick / 2, 0), Rx(math.pi / 2)))
def quad(s0, s1, z0, z1):
    return [pxz(s0, z0), pxz(s1, z0), pxz(s1, z1), pxz(s0, z1)]
def axis_rot(p0, p1, ang):
    """p0→p1 축 둘레 회전(4x4)."""
    p0 = np.asarray(p0, float); u = np.asarray(p1, float) - p0; u /= np.linalg.norm(u)
    c_, s_ = math.cos(ang), math.sin(ang); x, y, z = u
    R = np.array([[c_ + x * x * (1 - c_), x * y * (1 - c_) - z * s_, x * z * (1 - c_) + y * s_],
                  [y * x * (1 - c_) + z * s_, c_ + y * y * (1 - c_), y * z * (1 - c_) - x * s_],
                  [z * x * (1 - c_) - y * s_, z * y * (1 - c_) + x * s_, c_ + z * z * (1 - c_)]])
    Mx = np.eye(4); Mx[:3, :3] = R; Mx[:3, 3] = p0 - R @ p0
    return Mx
def wing_fixed():
    # 고정 판: 앞(슬랫 자리 12%)·뒤(플랩 72%, 에일러론 75%)를 뺀 모양
    zs = sorted(set([Z_ROOT, Z_KINK, Z_TIP, 13300, 16800] + [a for s in SLATS for a in s] + [a for f in FLAPS for a in f]))
    pts_f = []
    for z in zs:
        pre = 0.12 if any(a <= z - 2 and z - 2 < b for (a, b) in SLATS) else 0.0
        post = 0.12 if any(a <= z + 2 and z + 2 < b for (a, b) in SLATS) else 0.0
        pts_f.append(pxz(pre, z))
        if post != pre: pts_f.append(pxz(post, z))
    pts_r = []
    def rs(z):
        if any(a <= z < b for (a, b) in FLAPS): return 0.72
        if 13300 <= z < 16800: return 0.75
        return 1.0
    for z in zs[::-1]:
        pre = rs(z + 2); post = rs(z - 2)
        pts_r.append(pxz(pre, z))
        if post != pre: pts_r.append(pxz(post, z))
    P = pts_f + pts_r
    # 같은 점 지우기
    Q = [P[0]]
    for p in P[1:]:
        if abs(p[0] - Q[-1][0]) > 1 or abs(p[1] - Q[-1][1]) > 1: Q.append(p)
    ms = [slab(Q, WT, 'skin', 60)]
    ms.append(slab(quad(0.75, 1.0, 13330, 16770), WT * 0.6, 'skind', 61, y0=-30))      # 에일러론
    # 동체(반쪽만 보임) + 엔진
    ms.append(lathe([(0.05, -2900), (700, -2850), (1050, -2500), (1070, -800), (950, 900), (520, 1500), (0.05, 1600)], 20, 'eng', oid=63)
              .xf(chain(T(LEx(5750) - 400, -1300, 5750), Rz(-math.pi / 2))))
    ms.append(box(2600, 900, 280, 'eng', oid=64).xf(T(LEx(5750) + 200, -500, 5750)))
    ms.append(cyl(1975, 16000, 28, 'body', oid=62).xf(chain(T(3000, 1000, 0), Rz(math.pi / 2))))
    def rway(Pw):
        cl = (np.abs(Pw[:, 2] - (-1000)) < 160) & ((Pw[:, 0] % 6000) < 3000)        # 활주로 가운데 점선
        edge = np.abs(Pw[:, 2] - 21000) < 200
        tz = (np.abs(Pw[:, 2] - 4000) < 900) & ((Pw[:, 0] % 2400) < 700)             # 접지 구역 표시
        return np.where(cl | edge | tz, 3, -1)
    ms.append(box(90000, 40, 60000, 'tarmac', outline=False, oid=900, pattern=rway).xf(T(4000, -3400, 8000)))
    return ms
def wing_moving(th, d, sps):
    ms = []
    for i, (z0, z1) in enumerate(SLATS):
        m = slab(quad(0.0, 0.12, z0 + 40, z1 - 40), WT * 0.8, 'slat', 70)
        a0, a1 = pxz(0.12, z0), pxz(0.12, z1)
        R = axis_rot((a0[0], -WT * 0.6, a0[1]), (a1[0], -WT * 0.6, a1[1]), math.radians(th) * 1.0)
        ms.append(m.xf(chain(T(-0.07 * chord((z0 + z1) / 2) * th / 27, 0, 0), R)))
    for i, (z0, z1) in enumerate(FLAPS):
        m = slab(quad(0.72, 1.0, z0, z1), WT * 0.7, 'flap', 71, y0=-20)
        dx, dy = flap_kin(d)
        a0, a1 = pxz(0.72, z0), pxz(0.72, z1)
        R = axis_rot((a1[0], 0, a1[1]), (a0[0], 0, a0[1]), math.radians(d))
        ms.append(m.xf(chain(T(dx * chord((z0 + z1) / 2), dy * 4290, 0), R)))
    for i, (z0, z1) in enumerate(SPOILS):
        m = slab(quad(0.58, 0.72, z0, z1), 90, 'spoil', 72, y0=25)
        a0, a1 = pxz(0.58, z0), pxz(0.58, z1)
        R = axis_rot((a1[0], 0, a1[1]), (a0[0], 0, a0[1]), -math.radians(sps[i]))
        ms.append(m.xf(R))
    return ms
PLAN_PTS = [(LEx(z), 0, z) for z in (Z_ROOT, 14500)] + [(TEx(z) + 1200, -900, z) for z in (Z_ROOT, Z_KINK, 14500)] + [(LEx(5750) - 2900, -2400, 5750)]
SHOT_PLAN = center_shot(oshot((7000.0, 0.0, 9000.0), -90, 30, 11500.0), PLAN_PTS, cy=262, cxp=140)

def draw_spoil(cx):
    B = gbeat(cx); db = B - SEG_B0['spoil']; k = min(7, int(db)); f = db - k; a = accent(cx)
    sps = [50 * eo(min(1.0, max(0.0, db - i)), 3.0) if db >= i else 0.0 for i in range(5)]
    # 박 0 = 바퀴 닿음(쿵): 장면이 살짝 내려앉음
    bump = int(round(4 * math.exp(-cx.u / 0.12))) if k == 0 else 0
    # 5박부터 2박 동안 천천히 다가감(박마다 3%씩 툭 대신). 바퀴 닿는 쿵(bump)은 그대로
    cam = gcm(lift_shot(SHOT_PLAN, bump), lift_shot(zoom_shot(SHOT_PLAN, 0.91), bump), (sdb(cx) - 5) / mv_beats(cx))
    ms = cached('wfix', wing_fixed) + cached(('wmov', tuple(round(s, 1) for s in sps)), lambda: wing_moving(27, 40, sps))
    fr = rend(ms, cam); bg_dots(fr, B)
    img = fr.col
    if k < 5:
        z0, z1 = SPOILS[k]; p = pxz(0.68, (z0 + z1) / 2)
        x, y = P2(cam, (p[0], 400, p[1]))
        if a > 0.12: star(img, x, y, 3 + 7 * a, hx('feae34')); burst(img, x, y, 1 - a, n=8, r0=5, r1=15, col=hx('e43b44'))
        ptext(img, f'{k + 1}/5', x, y - 22, hx('e43b44'), 11, box=True, center=True)
    # 양력·바퀴 누름 막대
    panel(img, 18, 330, 252, 396)
    lift = keyed([1.0, 0.85, 0.7, 0.55, 0.42, 0.3, 0.22, 0.18, 0.18], db)
    ptext(img, '양력', 26, 338, hx('2ce8f5'), 9, box=False)
    bar(img, 76, 338, 150, 11, lift, hx('2ce8f5'))
    ptext(img, '바퀴 누름', 26, 364, hx('feae34'), 9, box=False)
    bar(img, 76, 364, 150, 11, 1.02 - lift, hx('feae34'))
    if k >= 5 and a > 0.12: star(img, 76 + int(150 * (1.02 - lift)), 369, 3 + 6 * a)
    if k >= 5:
        x, y = P2(cam, (pxz(0.65, 9000)[0], 300, 9000))
        for j in range(3):
            yy = y - 8 - j * 7 - int(6 * ((db * 2 + j / 3) % 1))
            thick_arrow(img, x - 20 + j * 20, yy, x - 20 + j * 20, yy - 8, hx('f6757a'), 3)
    tag_at(cx, 168, 150)
    return img

def draw_loop(cx):
    ph = (cx.u / cx.beat) % 1.0
    return draw_open(cx, ph, gbeat(cx))

DRAW = {'real': draw_real, 'clean': draw_clean, 'lift': draw_lift, 'slat': draw_slat, 'flap': draw_flap,
        'gap': draw_gap, 'spoil': draw_spoil, 'loop': draw_loop}

def draw3(cx):
    return DRAW[cx.seg['id']](cx)
