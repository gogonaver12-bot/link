"""눈 초점(조절) 편(2세대, 3D 도트). 사람 눈알 해부 모형을 시신경이 지나는 면으로 자른 절개도. 단위 1 = 1mm.
실제 치수(성인 근사, 모형 눈 기준):
  눈알 앞뒤 지름 약 24mm (Wikipedia Human eye: 24mm, 22.0~24.8mm) → 모형: 각막 꼭대기 x=12 ~ 망막 x=-12.3
  각막 지름 약 11.5~12mm, 가운데 두께 0.55mm, 앞면 곡률반지름 7.8mm·뒷면 6.5mm (Wikipedia Cornea: 11.5mm, 0.5~0.6mm)
  수정체 지름 약 9.6mm, 두께 3.6mm(멀리) → 약 4.0mm(가까이), 앞면 곡률 10mm → 약 7mm
  섬모체 돌기 ~ 수정체 적도 틈 약 0.8mm, 섬모체근 수축 시 고리가 안·앞으로 약 0.45mm
  시신경 원판 1.76 x 1.92mm (Wikipedia Optic disc), 망막 오목(중심)에서 코 쪽 약 4mm
광학(실제 굴절 법칙으로 광선 계산): 공기 1.0 / 각막 1.376 / 방수 1.336 / 수정체(등가) 1.416 / 유리체 1.336.
  각막 약 43D, 눈 전체 약 60D (Wikipedia Cornea, Iowa EyeRounds) → 각막이 약 2/3.
  계산 결과: 멀리(평행광)·풀린 수정체 → 초점이 망막 위, 25cm 물체·풀린 수정체 → 망막 뒤 약 1.6mm, 둥근 수정체 → 다시 망막 위.
원리(헬름홀츠): 섬모체근 수축 → 고리가 작아져 섬모체소대 느슨 → 수정체가 제 탄성으로 둥글게(가까이).
     섬모체근 이완 → 소대가 팽팽 → 수정체 납작(멀리).
비트: beats/s-eye 72bpm 10마디(박 0.833초, 마디 3.333초). CYCLE_BEATS=4: 한 사이클(가까이→멀리) = 한 마디."""
import numpy as np, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import *
from PIL import Image, ImageDraw, ImageFont

ENGINE3 = True
SCENE_Y = 120
CYCLE_BEATS = 4
BPM = 72                   # 노래 beats/s-eye
BEAT = 60 / BPM
REAL_PERIOD = CYCLE_BEATS * BEAT   # 실제 속도 구간(한 마디 3.33초): 가까이 보기 ↔ 멀리 보기 한 번씩(바꾸는 데 각각 약 1초)
NEXT_TEXT = '매일 원리 하나씩!'
LOOP_MODE = 'cycle'        # 첫 구간 = 정확히 한 사이클(한 마디) → 끝 박이 같은 위상으로 이어짐
BAR = 4 * BEAT

TC = {'cor': (30, 120, 200), 'lens': (90, 100, 140), 'mus': (180, 40, 50), 'ret': (200, 90, 60), 'z': (150, 120, 40),
      'img': (50, 140, 70), 'blind': (110, 60, 120), 'cam': (60, 70, 100), 'eye': (180, 60, 70), 'brain': (150, 70, 140)}
SEGMENTS = [
    dict(id='real', bars=1, label='실제 속도', sub='가까이 ↔ 멀리 · 초점 바꾸기 약 1초',
         caps=[(0, '눈은 초점을', '어떻게 맞출까?', 'Refocusing can start in 0.22 s')]),
    dict(id='parts', bars=1, label='눈알 단면', sub='실제 비율(mm) · 지름 약 24mm',
         caps=[(0, '앞 유리창 각막', '속 렌즈 수정체', 'Cornea in front, lens inside'),
               (2, '렌즈를 잡은 근육', '섬모체근', 'The ciliary muscle holds it')],
         tags=[(0, 1, '각막|CORNEA', TC['cor']), (1, 2, '수정체|LENS', TC['lens']),
               (2, 3, '섬모체근|CILIARY MUSCLE', TC['mus']), (3, 4, '망막|RETINA', TC['ret'])]),
    dict(id='cornea', bars=1, label='반전', sub='각막 약 43D · 눈 전체 약 60D',
         caps=[(0, '반전! 굴절 2/3는', '각막이 한다', 'Twist: the cornea does 2/3'),
               (2, '수정체는', '미세 조정 담당', 'The lens only fine-tunes')],
         tags=[(0, 2, '각막 약 43D|CORNEA 43 D', TC['cor']), (2, 4, '수정체 약 20D|LENS ~20 D', TC['lens'])]),
    dict(id='focus', bars=2, label='초점 조절', sub='섬모체 확대 · 1마디 = 가까이 → 멀리',
         caps=[(0, '가까이 볼 땐', '근육이 조인다', 'Near: the ciliary muscle contracts'),
               (2, '멀리 볼 땐', '근육이 풀린다', 'Far: the muscle relaxes'),
               (4, '조이면 끈이 느슨', '수정체가 볼록!', 'Zonules slacken, the lens rounds up'),
               (6, '풀리면 끈이 당겨', '수정체가 납작', 'Zonules pull it flat')],
         tags=[(0, 2, '섬모체근 수축|CONTRACT', TC['mus']), (2, 4, '섬모체근 이완|RELAX', TC['mus']),
               (4, 6, '섬모체소대 느슨|ZONULES SLACK', TC['z']), (6, 8, '섬모체소대 팽팽|ZONULES TAUT', TC['z'])]),
    dict(id='image', bars=1, label='거꾸로 상', sub='광선이 가운데서 엇갈린다',
         caps=[(0, '망막엔 세상이', '거꾸로 맺힌다', 'The image lands upside down'),
               (2, '뇌가 알아서', '바로 선 세상으로', 'Your brain reads it upright')],
         tags=[(0, 2, '거꾸로 상|INVERTED IMAGE', TC['img']), (2, 4, '뇌가 해석|BRAIN READS IT', TC['brain'])]),
    dict(id='blind', bars=1, label='맹점', sub='시신경 원판 약 1.8mm',
         caps=[(0, '시신경이 나가는 곳', '광세포 0개', 'No rods or cones here'),
               (2, '그래서 맹점', '뇌가 메워 준다', 'Your brain fills the gap')],
         tags=[(0, 2, '시신경 원판|OPTIC DISC', TC['blind']), (2, 4, '맹점|BLIND SPOT', TC['blind'])]),
    dict(id='camera', bars=2, label='카메라 vs 눈', sub='자동 초점 비교 · 1마디 = 가까이 → 멀리',
         caps=[(0, '카메라는 렌즈를', '앞뒤로 민다', 'A camera slides its lens'),
               (4, '눈은 렌즈 모양을', '바꾼다!', 'Your eye reshapes its lens'),
               (6, '모터 없이', '근육 하나로!', 'No motor, just one muscle')],
         tags=[(0, 4, '렌즈 이동|MOVE THE LENS', TC['cam']), (4, 8, '렌즈 변형|RESHAPE THE LENS', TC['eye'])]),
    dict(id='end', bars=1, label='원리 #31', sub='몸 속 · 비트 머신'),
]
# 소리 성격: 빛 = 휙(whoosh), 초점 잡힘 = 삑(tick/click), 근육 조임 = 낮은 쿵(clunk), 풀림 = 쉭(hiss), 카메라 AF 모터 = 지잉(buzz)
SFX = {
    'real': [(0.0, 'whoosh', 0.8), (0.25, 'tick', 0.6), (0.345, 'click', 0.55), (0.5, 'whoosh', 0.5), (0.75, 'tick', 0.6)],
    'parts': [(0.0, 'tick', 0.7), (0.25, 'tick', 0.7), (0.5, 'tick', 0.7), (0.75, 'tick', 0.7)],
    'cornea': [(0.0, 'hit', 0.8), (0.0, 'whoosh', 0.6), (0.25, 'tick', 0.6), (0.5, 'whoosh', 0.5), (0.75, 'click', 0.7)],
    'focus': [(0.0, 'clunk', 0.65), (0.25, 'tick', 0.6), (0.5, 'hiss', 0.55), (0.75, 'tick', 0.6)],
    'image': [(0.0, 'whoosh', 0.7), (0.25, 'whoosh', 0.5), (0.5, 'click', 0.8), (0.75, 'tick', 0.6)],
    'blind': [(0.0, 'tick', 0.8), (0.25, 'tick', 0.5), (0.5, 'buzz', 0.5), (0.75, 'hit', 0.6)],
    'camera': [(0.0, 'buzz', 0.6), (0.06, 'click', 0.7), (0.25, 'tick', 0.5), (0.5, 'buzz', 0.6), (0.56, 'click', 0.7), (0.75, 'tick', 0.5)],
    'end': [(0.0, 'tick', 0.4), (0.25, 'click', 0.6), (0.5, 'click', 0.6), (0.75, 'whoosh', 0.45)],
}

# =====================================================================
# 재료(Endesga 32 팔레트 색). 단면(cap)은 ramp[3] 색
# =====================================================================
M = dict(MATS)
M.update({
    'scl':   ramp('3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'e8b796', 'ffffff'),
    'sclc':  ramp('5a6988', '8b9bb4', 'c0cbdc', 'ffffff', 'ffffff', 'ffffff'),
    'cho':   ramp('181425', '3e2731', '68386c', '733e39', 'a22633', 'be4a2f'),
    'choc':  ramp('3e2731', '68386c', '733e39', '68386c', 'a22633', 'be4a2f'),
    'ret':   ramp('3e2731', '733e39', 'b86f50', 'e4a672', 'f6757a', 'ead4aa'),
    'retc':  ramp('733e39', 'b86f50', 'e4a672', 'f77622', 'feae34', 'ead4aa'),
    'cor':   ramp('124e89', '2f6db8', '0099db', '86c8f0', 'c0cbdc', 'ffffff'),
    'corc':  ramp('124e89', '2f6db8', '0099db', '86c8f0', 'c0cbdc', 'ffffff'),
    'lens':  ramp('3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ead4aa', 'ffffff'),
    'lensc': ramp('3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ead4aa', 'ffffff'),
    'nucc':  ramp('3a4466', '5a6988', '8b9bb4', 'ead4aa', 'ead4aa', 'ffffff'),
    'iris':  ramp('181425', '3e2731', '733e39', 'b86f50', 'c28569', 'e8b796'),
    'irisc': ramp('181425', '3e2731', '733e39', 'b86f50', 'c28569', 'e8b796'),
    'cil':   ramp('3e2731', '733e39', 'a22633', 'e43b44', 'f6757a', 'ead4aa'),
    'cilc':  ramp('3e2731', '733e39', 'a22633', 'e43b44', 'f6757a', 'ead4aa'),
    'cilc2': ramp('3e2731', '733e39', 'a22633', 'ff0044', 'f6757a', 'ead4aa'),
    'nerve': ramp('3e2731', '733e39', 'c28569', 'e8b796', 'ead4aa', 'ffffff'),
    'nervc': ramp('3e2731', '733e39', 'c28569', 'feae34', 'ead4aa', 'ffffff'),
    'dura':  ramp('262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff'),
    'durac': ramp('262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff'),
    'art':   ramp('3e2731', '733e39', 'a22633', 'e43b44', 'f6757a', 'ffffff'),
    'vein':  ramp('181425', '262b44', '124e89', '2f6db8', '0099db', '86c8f0'),
    'vit':   ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),
    'vitc':  ramp('181425', '262b44', '3a4466', '193c3e', '8b9bb4', 'c0cbdc'),
    'aq':    ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),
    'aqc':   ramp('181425', '262b44', '3a4466', '124e89', '8b9bb4', 'c0cbdc'),
    'stand': ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),
    'body':  ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),
    'bodyc': ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),
    'glass': ramp('124e89', '2f6db8', '0099db', '86c8f0', 'c0cbdc', 'ffffff'),
    'glassc': ramp('124e89', '2f6db8', '0099db', '2ce8f5', 'c0cbdc', 'ffffff'),
    'sens':  ramp('193c3e', '265c42', '3e8948', '63c74d', '86c8f0', 'ffffff'),
    'sensc': ramp('193c3e', '265c42', '3e8948', '3e8948', '86c8f0', 'ffffff'),
})
M['_shiny'] = set(MATS['_shiny']) | {'cor', 'lens', 'glass', 'scl'}

# =====================================================================
# 치수(mm). x = 눈 앞(빛이 오는 쪽 +), y = 위(시신경은 + 쪽, 코 쪽), z = 화면 앞(z>0을 잘라냄)
# =====================================================================
CX = -1.3                       # 눈알 공 중심
R_RET, R_RETO, R_CHO, R_SCL = 10.7, 11.0, 11.3, 12.0   # 망막 0.3 · 맥락막 0.3 · 공막 0.7mm
APEX = 12.0                     # 각막 꼭대기
RETINA_X = CX - R_RET           # -12.0 (앞뒤 길이 24mm)
NL = 1.42                      # 수정체 등가 굴절률
TH_DISC = math.radians(21.0)    # 시신경 원판: 망막 오목에서 공 중심 기준 21°(약 4mm)
UN = np.array([-math.cos(TH_DISC), math.sin(TH_DISC), 0.0])
NEAR_MM = 250.0                 # 가까운 물체 25cm

def _limbus():
    lo, hi = 3.0, 7.5
    f = lambda r: (4.2 + math.sqrt(60.84 - r * r)) - (CX + math.sqrt(R_SCL ** 2 - r * r))
    for _ in range(50):
        m = (lo + hi) / 2
        if f(m) > 0: lo = m
        else: hi = m
    return lo, 4.2 + math.sqrt(60.84 - lo * lo)
RL, AL = _limbus()              # 약 r 6.1, a 8.95 → 각막 지름 약 12.2mm
RLI = RL - 0.3; ALI = 4.95 + math.sqrt(42.25 - RLI ** 2)

def lensp(k):
    L = lambda a, b: a + (b - a) * k
    # 면 모양: a(h) = 두께절반 · √(1-u²) · (1 - c·u²)  (u = h/적도반지름) → 적도는 둥글고 꼭대기 곡률반지름 = req²/(2·af·(0.5+c))
    return dict(aeq=6.85, af=L(1.4, 1.68), ab=L(2.2, 2.3), req=L(4.8, 4.5), pf=L(0.323, 0.413), pb=L(0.373, 0.30))
def lens_front(h, k):
    p = lensp(k); u2 = min(1.0, (h / p['req']) ** 2); return p['aeq'] + p['af'] * math.sqrt(1 - u2) * (1 - p['pf'] * u2)
def lens_back(h, k):
    p = lensp(k); u2 = min(1.0, (h / p['req']) ** 2); return p['aeq'] - p['ab'] * math.sqrt(1 - u2) * (1 - p['pb'] * u2)
def lens_thick(k): p = lensp(k); return p['af'] + p['ab']
def cil_apex(k): return (5.75 - 0.45 * k, 6.85 + 0.25 * k)     # 섬모체 돌기 끝(r, a)
def pupil_r(k): return 1.75 - 0.3 * k                            # 가까이 볼 때 동공도 살짝 작아짐(근거리 반응)

# ---------------------------------------------------------------------
# 메시 도구
# ---------------------------------------------------------------------
def ccw(P):
    P = [tuple(map(float, p)) for p in P]
    A = sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P)))
    return P if A > 0 else P[::-1]
XF_OPT = Rz(-math.pi / 2)                                        # 돌림축 y → 눈 광축 x
XF_NRV = chain(T(CX, 0, 0), Rz(math.radians(69.0)))              # 돌림축 y → 시신경 방향(UN)
CLIPZ = [((0, 0, 1), 0.0)]
def ring_lathe(P, mat, cap, oid, n=40, xf=XF_OPT, clip=None, **kw):
    P = ccw(P); P = P + [P[0]]
    m = lathe(P, n, mat, close=False, clip=clip if clip is not None else CLIPZ, cap=cap, oid=oid, **kw)
    return m.xf(xf)

def arc(R, c, a0, a1, n):
    """(r, a) 원호: 각 a(광축에서 잰 각도, rad) a0→a1. 중심 (0, c)."""
    return [(R * math.sin(t), c + R * math.cos(t)) for t in np.linspace(a0, a1, n)]

# ---------- 각막 ----------
def cornea():
    outer = [(r, 4.2 + math.sqrt(60.84 - r * r)) for r in np.linspace(0, RL, 12)]
    inner = [(r, 4.95 + math.sqrt(42.25 - r * r)) for r in np.linspace(0, RLI, 12)]
    P = inner + outer[::-1]
    return ring_lathe(P, 'cor', 'corc', 10)

# ---------- 공막·맥락막·망막(시신경 축으로 돌림, 구멍 = 시신경 원판) ----------
def shell(Ri, Ro, hole, mat, cap, oid, xmax):
    p0 = hole / Ri
    outer = [(Ro * math.sin(t), Ro * math.cos(t)) for t in np.linspace(p0 * Ri / Ro, math.pi, 30)]
    inner = [(Ri * math.sin(t), Ri * math.cos(t)) for t in np.linspace(math.pi, p0, 30)]
    clip = CLIPZ + [((1, 0, 0), xmax)]
    return ring_lathe(outer + inner, mat, cap, oid, n=44, xf=XF_NRV, clip=clip)

def sclera_front():
    """앞쪽 공막 고리(x 7 ~ 각막 테두리): 광축으로 돌림, 같은 oid라 뒤쪽과 이음선 없음."""
    a0 = 7.0
    ro = lambda a: math.sqrt(R_SCL ** 2 - (a - CX) ** 2); ri = lambda a: math.sqrt(R_CHO ** 2 - (a - CX) ** 2)
    outer = [(ro(a), a) for a in np.linspace(a0, AL, 6)]
    P = [(ri(a0), a0)] + outer + [(RLI, ALI), (6.35, 7.55)]
    return ring_lathe(P, 'scl', 'sclc', 12)

# ---------- 섬모체(근육 + 돌기) ----------
def ciliary(k):
    ri = lambda a: math.sqrt(R_CHO ** 2 - (a - CX) ** 2)
    ar, aa = cil_apex(k)
    outer = [(6.35, 7.55), (ri(7.0), 7.0), (ri(6.0), 6.0), (ri(4.6), 4.6), (ri(3.4), 3.4)]
    inner = [(ri(3.4) - 0.25, 3.4), (ri(4.6) - 0.6 - 0.1 * k, 4.6), (ri(5.9) - 1.3 - 0.3 * k, 5.9),
             (ar + 0.35, aa - 0.55), (ar, aa), (ar + 0.15, aa + 0.4), (6.0 - 0.15 * k, 7.25)]
    return ring_lathe(outer + inner[::-1][::-1], 'cil', 'cilc2' if k > 0.5 else 'cilc', 20)

# ---------- 홍채 ----------
def iris(k):
    rp = pupil_r(k)
    def back(r):
        if r <= 3.2: return lens_front(r, k) + 0.07
        b32 = lens_front(3.2, k) + 0.07; f = (r - 3.2) / (6.2 - 3.2); return b32 + (7.35 - b32) * f
    rs = np.linspace(rp, 6.2, 9)
    B = [(r, back(r)) for r in rs]
    F = [(r, back(r) + 0.42 + 0.12 * math.sin(math.pi * (r - rp) / (6.2 - rp))) for r in rs[::-1]]
    return ring_lathe(B + F, 'iris', 'irisc', 25)

# ---------- 수정체(겉 + 핵) ----------
def lens(k):
    p = lensp(k); hs = p['req'] * np.sin(np.linspace(0, math.pi / 2, 18))
    back = [(h, lens_back(h, k)) for h in hs]
    front = [(h, lens_front(h, k)) for h in hs[::-1]]
    outer = ring_lathe(back + front, 'lens', 'lensc', 30)
    c = p['aeq'] - 0.15
    nb = [(h * 0.6, c - (c - lens_back(h, k)) * 0.58) for h in hs]
    nf = [(h * 0.6, c + (lens_front(h, k) - c) * 0.58) for h in hs[::-1]]
    nuc = ring_lathe(nb + nf, 'lens', 'nucc', 31)
    return [outer, nuc]


# ---------- 유리체(젤) · 방수(앞방) : 단면이 평평한 색으로 보이게 ----------
def vitreous(k):
    ar, aa = cil_apex(k); p = lensp(k)
    ri = lambda a: math.sqrt(R_CHO ** 2 - (a - CX) ** 2)
    rr = lambda a: math.sqrt(R_RET ** 2 - (a - CX) ** 2)
    Rv = R_RET - 0.03
    back = [(Rv * math.sin(t), CX - Rv * math.cos(t)) for t in np.linspace(0, math.acos((CX - 3.4) / Rv), 18)]
    front = [(ri(4.6) - 0.75 - 0.1 * k, 4.6), (ri(5.9) - 1.4 - 0.3 * k, 5.9), (ar + 0.3, aa - 0.75),
             (p['req'] - 0.35, lens_back(p['req'] - 0.35, k) - 0.06)]
    hs = np.linspace(p['req'] - 0.6, 0, 8)
    front += [(h, lens_back(h, k) - 0.06) for h in hs]
    return ring_lathe(back + front, 'vit', 'vitc', 15)
def aqueous(k):
    rp = pupil_r(k)
    P = [(0.0, lens_front(0, k) + 0.04)] + [(h, lens_front(h, k) + 0.04) for h in np.linspace(0.3, rp - 0.05, 4)]
    P += [(rp + 0.05, lens_front(rp, k) + 0.55), (3.5, lens_front(3.2, k) + 0.6), (6.0, 7.85), (RLI - 0.05, ALI - 0.05)]
    P += [(r, 4.95 + math.sqrt(42.25 - r * r) - 0.04) for r in np.linspace(RLI - 0.3, 0, 8)]
    return ring_lathe(P, 'aq', 'aqc', 16)

# ---------- 시신경 ----------
def nerve():
    P = [(0.0, 10.45), (0.55, 10.55), (0.88, 10.75), (0.9, 11.3), (1.45, 12.05), (1.5, 21.0), (0.0, 21.0)]
    nv = ring_lathe(P, 'nerve', 'nervc', 40, n=24, xf=XF_NRV)
    du = ring_lathe([(1.55, 11.95), (1.95, 12.2), (1.95, 21.0), (1.55, 21.0)], 'dura', 'durac', 41, n=24, xf=XF_NRV)
    ms = [nv, du]
    for (off, mat, oid) in ((0.3, 'art', 42), (-0.3, 'vein', 43)):
        r = cyl(0.17, 10.3, 8, mat, y0=10.6, clip=CLIPZ, cap=mat, oid=oid).xf(chain(XF_NRV, T(off, 0, 0)))
        ms.append(r)
    return ms

def backdrop():
    def wallp(Pw):
        gx = np.abs(((Pw[:, 0] / 16) + 0.5) % 1 - 0.5) < 0.02
        gy = np.abs(((Pw[:, 1] / 13) + 0.5) % 1 - 0.5) < 0.02
        return np.where(gx | gy, -2, 0)
    ms = [box(300, 220, 2, 'wall', pattern=wallp, outline=False, oid=901).xf(T(0, 20, -46))]
    ms.append(box(300, 2, 140, 'floor', pattern=floor_tiles, outline=False, oid=900).xf(T(0, -40, 10)))
    for i, x in enumerate((-60, -22, 16, 54)):
        ms.append(box(26, 34, 0.5, 'win', emit=True, pattern=lambda Pw: city(Pw / 10.0), oid=910 + i, outline=False).xf(T(x, 44, -44.8)))
        for ddx in (-13.5, 13.5):
            ms.append(box(1.2, 36, 1.6, 'trim', oid=930 + i).xf(T(x + ddx, 44, -44.5)))
        ms.append(box(28, 1.4, 2.4, 'trim', oid=950 + i).xf(T(x, 26.4, -44.3)))
    # 해부 모형 받침대(눈 아래 받침 접시 + 기둥)
    ms.append(cyl(1.3, 27.0, 10, 'stand', y0=-40, oid=960).xf(T(-1.0, 0, -4.5)))
    ms.append(cyl(8.0, 1.4, 20, 'stand', y0=-40, oid=961).xf(T(-1.0, 0, -4.5)))
    ms.append(shadow(-1.0, -4.5, 12, 8, floor_y=-39))
    return ms

_ST = {}
def cached(key, fn):
    if key not in _ST:
        if len(_ST) > 240: _ST.clear()
        _ST[key] = fn()
    return _ST[key]

def static_eye():
    return [shell(R_CHO, R_SCL, 1.45, 'scl', 'sclc', 12, 7.0),
            shell(R_RETO, R_CHO, 0.9, 'cho', 'choc', 13, 3.4),
            shell(R_RET, R_RETO, 0.9, 'ret', 'retc', 14, 3.4),
            sclera_front(), cornea()] + nerve()

def eye_meshes(k, bd=True):
    k = round(float(k) * 40) / 40
    ms = list(cached(('st',), static_eye)) + cached(('dyn', k), lambda: [ciliary(k), iris(k), vitreous(k), aqueous(k)] + lens(k))
    if bd: ms = list(cached(('bk',), backdrop)) + ms
    return ms

# =====================================================================
# 광선(2D, 단면 위): 실제 스넬 굴절
# =====================================================================
def surfaces(k):
    return [(lambda h: 4.2 + math.sqrt(max(0.0, 60.84 - h * h)), 1.376), (lambda h: 4.95 + math.sqrt(max(0.0, 42.25 - h * h)), 1.336),
            (lambda h: lens_front(h, k), NL), (lambda h: lens_back(h, k), 1.336)]
def trace(h0, k, src=None, start=30.0, n_surf=4):
    """광선 하나: 반환 (점들[(x,y)], 망막 닿는 점, 초점(광축과 만나는 점)). src=물체 거리(각막 꼭대기부터 mm) 없으면 평행광."""
    if src is None: p = np.array([start, h0]); d = np.array([-1.0, 0.0])
    else:
        sa = APEX + src; p = np.array([start, h0 * (sa - start) / (sa - APEX)]); d = np.array([APEX - sa, h0]); d /= np.linalg.norm(d)
    pts = [p.copy()]; n1 = 1.0
    for g, n2 in surfaces(k)[:n_surf]:
        F = lambda t: (p[0] + t * d[0]) - g(p[1] + t * d[1])
        lo, hi = 0.0, 60.0
        for _ in range(40):
            m = (lo + hi) / 2
            if F(m) > 0: lo = m
            else: hi = m
        p = p + lo * d; pts.append(p.copy())
        e = 1e-4; gp = (g(p[1] + e) - g(p[1] - e)) / (2 * e)
        nn = np.array([1.0, -gp]); nn /= np.linalg.norm(nn)
        eta = n1 / n2; ci = -nn @ d; kk = 1 - eta * eta * (1 - ci * ci)
        d = eta * d + (eta * ci - math.sqrt(max(kk, 0.0))) * nn; d /= np.linalg.norm(d); n1 = n2
    c = np.array([CX, 0.0]); oc = p - c; b = oc @ d; cc = oc @ oc - R_RET ** 2
    ret = p + (-b + math.sqrt(max(b * b - cc, 0.0))) * d
    foc = p + (-p[1] / d[1]) * d if abs(d[1]) > 1e-9 else p + 40 * d
    return pts, ret, foc
_TR = {}
def rays(k, src, hs=(1.45, 0.75, -0.75, -1.45)):
    key = (round(k, 3), src, hs)
    if key not in _TR:
        if len(_TR) > 400: _TR.clear()
        _TR[key] = [trace(h, k, src) for h in hs]
    return _TR[key]

# =====================================================================
# 카메라
# =====================================================================
def oshot(target, yaw, elev, half, dist=300.0):
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    fov = 2 * math.degrees(math.atan(half / dist))
    return (tuple(np.asarray(target, float) + d * dist), tuple(target), fov)
def half_for(ppu, H=480): return (H / 2) / ppu
def fshot(cxw, cyw, ppu, sy, yaw=0, elev=0, H=480):
    """정면(또는 각도) 샷: 세계 점 (cxw, cyw, 0)이 화면 원본 y=sy에 오게."""
    ty = cyw + (sy - H / 2) / ppu if yaw == 0 and elev == 0 else cyw
    return oshot((cxw, ty, 0.0), yaw, elev, half_for(ppu, H))
SHOT = {
    'iso':   oshot((1.0, 5.5, 0.0), 45, 14.4775, half_for(9.0)),
    'front': fshot(2.9, 0.0, 8.0, 272),
    'twist': fshot(2.9, 0.0, 8.0, 268),
    'zoom':  fshot(6.0, 5.0, 16.0, 270),
    'wide':  fshot(2.9, 0.0, 8.0, 268),
    'blind': fshot(-8.5, 3.0, 18.0, 284),
}
def drift(sh, t, ax=0.35, ay=0.25):
    """한 마디 주기로 도는 흔들림(t=0과 t=1마디가 같아 반복 이음새 없음)."""
    w = 2 * math.pi * t / BAR
    e, tg, fv = sh
    o = np.array([ax * math.sin(w), ay * math.sin(2 * w), 0.0])
    return (tuple(np.asarray(e) + o), tuple(np.asarray(tg) + o), fv)
def camof(sh, W=270, H=480): return Cam(sh[0], sh[1], fov=sh[2], W=W, H=H)
def blend(a, b, k): return cam_blend(a, b, k)
def rend(ms, cam, mats=None): return render([m for m in ms if m is not None], cam, mats or M, bg=BG)
def P2(cam, p):
    s, _ = cam.proj(np.asarray(p, float)); return float(s[0]), float(s[1])

# =====================================================================
# 2D 도구(도트 글꼴 Galmuri11)
# =====================================================================
FONTD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts')
_GF = {}
def _glyph(s, bold=True):
    key = (s, bold)
    if key not in _GF:
        f = ImageFont.truetype(os.path.join(FONTD, 'Galmuri11-Bold.ttf' if bold else 'Galmuri11.ttf'), 11)
        im = Image.new('L', (len(s) * 12 + 8, 16), 0); d = ImageDraw.Draw(im); d.fontmode = '1'; d.text((1, 1), s, font=f, fill=255)
        a = np.asarray(im) > 127; ys, xs = np.nonzero(a)
        if len(xs): ys = ys - ys.min(); xs = xs - xs.min()
        _GF[key] = (ys, xs)
    return _GF[key]

def ptext(img, s, x, y, col, box=True, center=False, border=None, bold=True):
    ys, xs = _glyph(s, bold)
    if len(xs) == 0: return 0
    w = xs.max() + 1; h = ys.max() + 1
    x = int(round(x - (w / 2 if center else 0))); y = int(round(y))
    H, W = img.shape[:2]
    x = int(min(max(x, 5), W - w - 5)); y = int(min(max(y, 4), H - h - 4))
    col = np.asarray(col, float)
    if box:
        bc = col * 0.65 if border is None else np.asarray(border, float)
        img[y - 4:y + h + 4, x - 4:x + w + 4] = INK
        img[y - 3:y + h + 3, x - 3:x + w + 3] = bc
        img[y - 2:y + h + 2, x - 2:x + w + 2] = hx('181425')
    else:
        for (oy, ox) in ((1, 0), (0, 1), (1, 1), (-1, 0), (0, -1), (-1, -1), (1, -1), (-1, 1)):
            Y = ys + y + oy; X = xs + x + ox; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W); img[Y[ok], X[ok]] = INK
    Y = ys + y; X = xs + x; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W)
    img[Y[ok], X[ok]] = col
    return w

def callout(img, s, tx, ty, px, py, col):
    n = int(max(abs(px - tx), abs(py - ty))) + 1
    for o, c_ in (((1, 1), INK), ((0, 0), np.asarray(col, float))):
        for i in range(n + 1):
            k = i / max(n, 1); x = int(round(tx + (px - tx) * k)) + o[0]; y = int(round(ty + (py - ty) * k)) + o[1]
            if 0 <= x < img.shape[1] and 0 <= y < img.shape[0]: img[y, x] = c_
    if 2 <= py < img.shape[0] - 3 and 2 <= px < img.shape[1] - 3:
        img[int(py) - 2:int(py) + 3, int(px) - 2:int(px) + 3] = INK
        img[int(py) - 1:int(py) + 2, int(px) - 1:int(px) + 2] = col
    ptext(img, s, tx, ty - 6, col, box=True, center=True)

def star(img, x, y, k, col=None, r0=2, r1=10):
    col = hx('fee761') if col is None else col
    H, W = img.shape[:2]
    if not (-20 < x < W + 20 and -20 < y < H + 20): return
    r = r0 + (r1 - r0) * k
    for j, a in enumerate(np.linspace(0, 2 * math.pi, 8, endpoint=False)):
        rr = r if j % 2 == 0 else r * 0.6
        line2(img, x + 2 * math.cos(a) + 1, y + 2 * math.sin(a) + 1, x + rr * math.cos(a) + 1, y + rr * math.sin(a) + 1, INK)
        line2(img, x + 2 * math.cos(a), y + 2 * math.sin(a), x + rr * math.cos(a), y + rr * math.sin(a), col if k < 0.8 else hx('feae34'))
    if k < 0.5 and 1 <= x < W - 2 and 1 <= y < H - 2:
        img[int(y) - 1:int(y) + 2, int(x) - 1:int(x) + 2] = WHT

def arrow_t(img, x0, y0, x1, y1, col, head=5):
    for (o, c_) in ((1, INK), (0, col)):
        for w in (0, 1):
            line2(img, x0 + o, y0 + o + w, x1 + o, y1 + o + w, c_)
        a = math.atan2(y1 - y0, x1 - x0)
        for s in (-1, 1):
            for w in (0, 1):
                line2(img, x1 + o, y1 + o + w, x1 - head * math.cos(a + s * 0.65) + o, y1 - head * math.sin(a + s * 0.65) + o + w, c_)

BIG = {'0': ['111', '101', '101', '101', '111'], '1': ['010', '110', '010', '010', '111'], '2': ['111', '001', '111', '100', '111'],
       '3': ['111', '001', '111', '001', '111'], '4': ['101', '101', '111', '001', '001'], '5': ['111', '100', '111', '001', '111'],
       '6': ['111', '100', '111', '101', '111'], '7': ['111', '001', '010', '010', '010'], '8': ['111', '101', '111', '101', '111'],
       '9': ['111', '101', '111', '001', '111'], '/': ['001', '001', '010', '100', '100'], '.': ['000', '000', '000', '000', '010']}
def bigdigits(img, s, x, y, col, sc=3):
    cx_ = x
    for ch in s:
        g = BIG.get(ch)
        if g is None: cx_ += 2 * sc; continue
        for pass_, c_ in ((1, INK), (0, col)):
            for j, row in enumerate(g):
                for i, b in enumerate(row):
                    if b == '1':
                        if pass_: img[y + j * sc - 1:y + (j + 1) * sc + 1, cx_ + i * sc - 1:cx_ + (i + 1) * sc + 1] = c_
                        else: img[y + j * sc:y + (j + 1) * sc, cx_ + i * sc:cx_ + (i + 1) * sc] = c_
        cx_ += 4 * sc if ch not in '.' else 3 * sc
    return cx_ - x

def flash_oids(fr, oids, k, col=None):
    if k <= 0: return
    col = hx('fee761') if col is None else col
    m = np.isin(fr.oid, oids)
    e = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
    if k > 0.35:
        g = e | np.roll(e, 1, 0) | np.roll(e, 1, 1)
        fr.col[g & m] = col
    else:
        fr.col[e] = col

def bg_dots(fr, t):
    H, W = fr.col.shape[:2]; yy, xx = np.mgrid[0:H, 0:W]; o = int((t % BAR) / BAR * 14)
    m = (fr.oid == 0) & (((xx + o) % 14) == 0) & (((yy + o // 2) % 14) == 0)
    fr.col[m] = hx('262b44')

RETC = hx('f77622')
def retina_texture(fr):
    """망막 단면 위 광세포 줄무늬(월드 좌표 고정): 원판(시신경 구멍)엔 없음."""
    m = (fr.oid == 14) & np.all(np.abs(fr.col - RETC) < 0.5, axis=-1)
    if not m.any(): return
    P = fr.P; ang = np.arctan2(P[..., 1], P[..., 0] - CX)
    stripe = ((ang * 11.0 * 6) % 1.0) < 0.45
    fr.col[m & stripe] = hx('feae34')

def finish(fr, t):
    retina_texture(fr); bg_dots(fr, t); return fr

# ---------- 작은 도트 그림(물체) ----------
TREE = ["...ggg...", "..ggGgg..", ".gggggGg.", "ggGgggggg", ".ggggGgg.", "gggGggggg", ".ggggggg.", "..ggggg..", "....b....", "....b....", "...bbb..."]
PENC = ["..k..", ".kyk.", ".yyy.", ".yYy.", ".yyy.", ".yYy.", ".yyy.", ".yYy.", ".yyy.", ".ppp.", ".ppp."]
SPR_C = {'g': hx('3e8948'), 'G': hx('63c74d'), 'b': hx('733e39'), 'k': hx('262b44'), 'y': hx('feae34'), 'Y': hx('fee761'), 'p': hx('b55088')}
def sprite(img, rows, x, y, sc=2, flip=False, sy=1.0):
    """x, y = 아래 가운데. sy: 세로 배율(-1이면 거꾸로)."""
    H, W = img.shape[:2]; h = len(rows); w = len(rows[0])
    for j, r in enumerate(rows):
        for i, ch in enumerate(r):
            if ch == '.': continue
            yy0 = (j - h) * sc * sy; yy1 = (j - h + 1) * sc * sy
            ya, yb = sorted((y + yy0, y + yy1))
            ya, yb = int(round(ya)), int(round(yb))
            if yb <= ya: yb = ya + 1
            xa = int(x - w * sc / 2 + i * sc)
            for (ox, oy, c_) in ((1, 1, INK), (0, 0, SPR_C[ch])):
                Y0, Y1, X0, X1 = max(0, ya + oy), min(H, yb + oy), max(0, xa + ox), min(W, xa + sc + ox)
                if Y1 > Y0 and X1 > X0: img[Y0:Y1, X0:X1] = c_

RAYC = hx('fee761'); RAYN = hx('2ce8f5')
_T = [0.0]
def pulses(img, cam, P, n=3, speed=0.8, col=None):
    """빛 알갱이: 광선 경로 위를 실제로 흘러가는 점(빛이 들어오는 방향 표시, 멈춤 없는 움직임)."""
    col = hx('fff6c8') if col is None else col
    P = [np.asarray(p, float) for p in P]
    L = [float(np.linalg.norm(P[i + 1] - P[i])) for i in range(len(P) - 1)]; tot = sum(L)
    if tot <= 0: return
    for j in range(n):
        d = ((_T[0] * speed + j / n) % 1.0) * tot
        for i, l in enumerate(L):
            if d <= l or i == len(L) - 1:
                q = P[i] + (P[i + 1] - P[i]) * (min(d, l) / max(l, 1e-9))
                x, y = P2(cam, (q[0], q[1], 0)); x, y = int(round(x)), int(round(y))
                if 1 <= x < img.shape[1] - 2 and 1 <= y < img.shape[0] - 2: img[y - 1:y + 2, x - 1:x + 2] = col
                break
            d -= l

def draw_rays(img, cam, k, src, col=None, frac=1.0, show_focus=True, dotted_after=False, hs=(1.45, 0.75, -0.75, -1.45), start_xy=None):
    """광선 그리기(화면에 단면 z=0 위). frac: 앞에서부터 얼마나 그릴지(빛이 들어오는 애니메이션)."""
    col = RAYC if col is None else col
    R = rays(k, src, hs)
    behind = False
    for (pts, ret, foc) in R:
        P = [np.array(p) for p in pts] + [ret]
        if start_xy is not None: P[0] = np.array(start_xy) if src is not None else np.array([start_xy[0], P[0][1]])
        L = [np.linalg.norm(P[i + 1] - P[i]) for i in range(len(P) - 1)]; tot = sum(L); lim = tot * frac; acc = 0
        for i in range(len(P) - 1):
            if acc >= lim: break
            a = P[i]; b = P[i + 1]; seg = L[i]
            if acc + seg > lim: b = a + (b - a) * (lim - acc) / seg
            acc += seg
            x0, y0 = P2(cam, (a[0], a[1], 0)); x1, y1 = P2(cam, (b[0], b[1], 0))
            line2(img, x0 + 1, y0 + 1, x1 + 1, y1 + 1, INK); line2(img, x0, y0, x1, y1, col)
        if frac >= 0.999: pulses(img, cam, P)
        if frac >= 0.999 and show_focus and foc[0] < ret[0] - 0.25:
            behind = True
            x0, y0 = P2(cam, (ret[0], ret[1], 0)); x1, y1 = P2(cam, (foc[0], foc[1], 0))
            line2(img, x0, y0, x1, y1, hx('c0cbdc'), dash=2)
    if frac >= 0.999 and show_focus:
        f = np.mean([r[2] for r in R], axis=0); rr = np.mean([abs(r[1][1]) for r in R])
        fx, fy = P2(cam, (f[0], 0.0, 0))
        if behind:
            img[int(fy) - 1:int(fy) + 2, int(fx) - 1:int(fx) + 2] = hx('e43b44')
        else:
            rx, ry = P2(cam, (RETINA_X, 0.0, 0)); img[int(ry) - 1:int(ry) + 2, int(rx) - 1:int(rx) + 2] = WHT
    return behind

def wx_at(cam, sx):
    """화면 x에 오는 광축 위 세계 x(이분법)."""
    lo, hi = -60.0, 120.0
    for _ in range(40):
        m = (lo + hi) / 2
        if P2(cam, (m, 0.0, 0.0))[0] < sx: lo = m
        else: hi = m
    return lo
def obj_far(img, cam, sx=252, sc=2):
    xw = wx_at(cam, sx); x, y = P2(cam, (xw, 0.0, 0)); sprite(img, TREE, x, y + len(TREE) * sc // 2, sc)
    return x, y
def obj_near(img, cam, sx=238, sc=2, slide=0.0):
    """눕힌 연필(심이 왼쪽 = 눈 쪽). 반환: 심 끝의 세계 좌표."""
    w = len(PENC[0]); rows = [''.join(PENC[j][w - 1 - i] for j in range(len(PENC))) for i in range(w)]
    xw = wx_at(cam, sx + slide); x, y = P2(cam, (xw, 0.0, 0))
    sprite(img, rows, x, y + len(rows) * sc // 2, sc)
    tip = wx_at(cam, x - len(rows[0]) * sc / 2)
    return (tip, 0.0)
def break_mark(img, x, y):
    for dx in (0, 4):
        line2(img, x + dx - 2, y + 3, x + dx + 2, y - 3, INK); line2(img, x + dx - 3, y + 3, x + dx + 1, y - 3, hx('c0cbdc'))

# =====================================================================
# 초점 상태 k(0 = 멀리/근육 풀림, 1 = 가까이/근육 수축)
# =====================================================================
def ease(k): k = min(1.0, max(0.0, k)); return k * k * (3 - 2 * k)
def eo(f, p=2.2): f = min(1.0, max(0.0, f)); return 1 - (1 - f) ** p
def k_real(ph):
    """실제: 0박에 연필이 들어옴 → 0.22초 지연 → 약 0.7초 동안 둥글게, 2박에 연필 빠짐 → 같은 식으로 납작."""
    lat = 0.22 / REAL_PERIOD; dur = 0.7 / REAL_PERIOD
    if ph < 0.5: return ease((ph - lat) / dur)
    return 1 - ease((ph - 0.5 - lat) / dur)
def near_on_real(ph): return ph < 0.5
def k_screen(ph):
    if ph < 0.25: return ease(ph / 0.25)
    if ph < 0.5: return 1.0
    if ph < 0.75: return 1 - ease((ph - 0.5) / 0.25)
    return 0.0
def bidx(cx): return int(cx.u / cx.beat + 1e-6)
def acc_k(cx, tau=0.3): return max(0.0, 1 - cx.beat_since / tau)

# =====================================================================
# 구간별 그림
# =====================================================================
def cam_iso(t): return camof(drift(SHOT['iso'], t, 0.5, 0.3))

def scene_eye(cx, cam, k, near, slide=0.0, ray_frac=1.0, labels=False):
    fr = finish(rend(eye_meshes(k), cam), cx.t)
    img = fr.col
    if near:
        tip = obj_near(img, cam, slide=slide)
        draw_rays(img, cam, k, NEAR_MM, frac=ray_frac, start_xy=tip)
    else:
        fx_, _ = obj_far(img, cam)
        draw_rays(img, cam, k, None, frac=ray_frac, start_xy=(wx_at(cam, fx_ - 12), 0))
    return fr

def draw_real(cx):
    ph = cx.ph; k = k_real(ph); near = near_on_real(ph)
    cam = cam_iso(cx.t)
    slide = int(30 * (1 - eo(ph / 0.06, 3))) if near else 0
    fr = scene_eye(cx, cam, k, near, slide=slide)
    img = fr.col
    lx, ly = P2(cam, (lens_front(0, k), 0.0, 0))
    if cx.beat_since < 0.25: star(img, lx, ly - 30, cx.beat_since / 0.25, r1=9)
    # 렌즈 두께 표시(작게)
    ptext(img, f'{lens_thick(k):.1f}mm', 236, 170, hx('fee761') if k > 0.5 else hx('c0cbdc'), box=True, center=True)
    ptext(img, '가까이' if near else '멀리', 236, 188, WHT, box=False, center=True, bold=False)
    cx.tag_xy = None
    return img

def draw_parts(cx):
    u = cx.u; b = cx.beat; bi = min(3, bidx(cx))
    cam = camof(SHOT['front'])   # 각도가 달라(45°→정면) 구간 안에서 휙 돌지 않게 처음부터 정면(이음은 공통 넘어가기)
    fr = finish(rend(eye_meshes(0.0), cam), cx.t)
    k = acc_k(cx)
    groups = [[10], [30, 31], [20], [14]]
    flash_oids(fr, groups[bi], k)
    img = fr.col
    fx_, _ = obj_far(img, cam); draw_rays(img, cam, 0.0, None, start_xy=(wx_at(cam, fx_ - 12), 0))
    if u >= 0.7 * b:
        L = [('각막', (11.6, 3.8, 0), 236, 196), ('수정체', (6.6, -2.8, 0), 180, 380),
             ('섬모체근', (5.3, 6.6, 0), 110, 182), ('망막', (CX - 10.2, -4.5, 0), 40, 362)]
        for j in range(bi + 1):
            s, pw, tx, ty = L[j]
            px, py = P2(cam, pw); callout(img, s, tx, ty, px, py, WHT if j < bi else hx('fee761'))
        s, pw, tx, ty = L[bi]
        px, py = P2(cam, pw)
        if cx.beat_since < 0.3: star(img, px, py, cx.beat_since / 0.3, r1=10)
    cx.tag_xy = (8, 160) if bi != 2 else (150, 160)
    return img

def power_bar(img, x, y, w, bi, k):
    """눈 전체 약 60D 막대: 각막 43D + 나머지."""
    img[y - 3:y + 13, x - 3:x + w + 3] = INK
    img[y - 2:y + 12, x - 2:x + w + 2] = hx('3a4466')
    img[y:y + 10, x:x + w] = hx('181425')
    wc = int(w * 43 / 60)
    if bi >= 0: img[y:y + 10, x:x + wc] = hx('0099db'); img[y:y + 2, x:x + wc] = hx('86c8f0')
    if bi >= 2: img[y:y + 10, x + wc:x + w] = hx('8b9bb4'); img[y:y + 2, x + wc:x + w] = hx('c0cbdc')
    img[y - 3:y + 13, x + wc] = INK

def draw_cornea(cx):
    u = cx.u; b = cx.beat; bi = min(3, bidx(cx))
    cam = blend(SHOT['front'], SHOT['twist'], u / (2 * b))   # 2박 동안 smoothstep(cam_blend 안에서 ease)
    fr = finish(rend(eye_meshes(0.0), cam), cx.t)
    k = acc_k(cx)
    if bi < 2: flash_oids(fr, [10], max(k, 0.3), col=hx('2ce8f5'))
    else: flash_oids(fr, [30, 31], max(k, 0.3))
    img = fr.col
    fx_, _ = obj_far(img, cam); x_st = wx_at(cam, fx_ - 12)
    fb = min(1.0, (cx.beat_since / 0.25)) if bi == 0 else 1.0
    if bi < 2:
        # 수정체 없다면: 각막만 지난 광선 → 초점이 눈 밖(망막 뒤 약 7mm)으로
        for (pts, ret, foc) in rays(0.0, None):
            pass
        for h in (1.45, 0.75, -0.75, -1.45):
            pts, ret, foc = trace(h, 0.0, None, n_surf=2)
            P = [np.array(p) for p in pts]
            p, q = P[-2], P[-1]
            d = q - P[-2] if len(P) > 2 else q - p
            # 각막 뒤 방향으로 연장해 광축과 만나는 곳까지
            dd = (q - P[-2]); dd /= np.linalg.norm(dd)
            tf = -q[1] / dd[1]; f = q + tf * dd
            seq = [np.array([x_st, P[0][1]]), P[1], q, f]
            Ls = [np.linalg.norm(seq[i + 1] - seq[i]) for i in range(3)]; tot = sum(Ls); lim = tot * fb; acc = 0
            for i in range(3):
                if acc >= lim: break
                a_, b_ = seq[i], seq[i + 1]
                if acc + Ls[i] > lim: b_ = a_ + (b_ - a_) * (lim - acc) / Ls[i]
                acc += Ls[i]
                x0, y0 = P2(cam, (a_[0], a_[1], 0)); x1, y1 = P2(cam, (b_[0], b_[1], 0))
                if i < 2: line2(img, x0 + 1, y0 + 1, x1 + 1, y1 + 1, INK); line2(img, x0, y0, x1, y1, RAYC)
                else: line2(img, x0, y0, x1, y1, hx('2ce8f5'), dash=2)
            if fb >= 1: pulses(img, cam, seq[:3])
        if fb >= 1:
            fx, fy = P2(cam, (f[0], 0.0, 0)); star(img, fx, fy, 0.4 if bi == 1 else 0.2, col=hx('2ce8f5'), r1=6)
            ptext(img, '각막만이면 여기', fx + 34, fy + 14, hx('2ce8f5'), box=True, center=True)
    else:
        draw_rays(img, cam, 0.0, None, start_xy=(x_st, 0))
        rx, ry = P2(cam, (RETINA_X, 0.0, 0))
        if cx.beat_since < 0.3: star(img, rx, ry, cx.beat_since / 0.3, r1=10)
    # 43D 숫자, 2/3
    cxp, cyp = P2(cam, (APEX, 6.5, 0))
    if bi >= 1:
        w = bigdigits(img, '43', 196, 168, hx('2ce8f5'), 4); ptext(img, 'D', 196 + w + 3, 178, WHT, box=False)
    if bi >= 3:
        bigdigits(img, '2/3', 18, 168, hx('fee761'), 4)
        if cx.beat_since < 0.3: star(img, 40, 178, cx.beat_since / 0.3, r1=12)
    power_bar(img, 46, 362, 178, bi, k)
    ptext(img, '각막', 46 + int(178 * 43 / 60) // 2, 348, hx('2ce8f5'), box=False, center=True, bold=False)
    if bi >= 2: ptext(img, '수정체', 46 + int(178 * 51.5 / 60), 348, hx('c0cbdc'), box=False, center=True, bold=False)
    cx.tag_xy = (8, 384)
    return img

# ---------- 섬모체소대(끈) ----------
def zonule_anchors(k):
    """(섬모체 쪽 점, 수정체 쪽 점) 목록, 위쪽 단면(r, a). 앞쪽 끈은 수정체 앞면, 뒤쪽 끈은 뒷면에 붙음."""
    ar, aa = cil_apex(k); p = lensp(k)
    ri = lambda a: math.sqrt(R_CHO ** 2 - (a - CX) ** 2)
    rq = p['req']
    lens_pts = [(rq - 0.9, lens_front(rq - 0.9, k)), (rq - 0.45, lens_front(rq - 0.45, k)), (rq - 0.12, lens_front(rq - 0.12, k)),
                (rq, p['aeq']), (rq - 0.12, lens_back(rq - 0.12, k)), (rq - 0.5, lens_back(rq - 0.5, k)), (rq - 1.0, lens_back(rq - 1.0, k))]
    cil_pts = [(ar + 0.35, aa + 0.25), (ar + 0.1, aa + 0.1), (ar + 0.02, aa - 0.1), (ar + 0.2, aa - 0.4),
               (ar + 0.4, aa - 0.65), (ri(5.9) - 1.4 - 0.3 * k, 5.9), (ri(4.8) - 0.8, 4.8)]
    return list(zip(cil_pts, lens_pts))

def draw_zonules(img, cam, k, col, sign=1):
    for (c, l) in zonule_anchors(k):
        P0 = np.array([c[1], sign * c[0]]); P1 = np.array([l[1], sign * l[0]])
        L = np.linalg.norm(P1 - P0)
        sag = 0.45 * k * max(0.35, L / 2.0)
        mid = (P0 + P1) / 2 + np.array([0.0, -sign * sag])
        pts = [(1 - t) ** 2 * P0 + 2 * (1 - t) * t * mid + t * t * P1 for t in np.linspace(0, 1, 16)]
        S = []
        for i, q in enumerate(pts):
            wig = 0.10 * k * math.sin(i * 1.9) * (1 if 0 < i < len(pts) - 1 else 0)
            S.append(P2(cam, (q[0], q[1] + wig, -0.02)))
        for (o, cc) in ((1, INK), (0, col)):
            for i in range(len(S) - 1):
                line2(img, S[i][0] + o, S[i][1] + o, S[i + 1][0] + o, S[i + 1][1] + o, cc)

def draw_focus(cx):
    ph = cx.ph; k = k_screen(ph); u = cx.u; b = cx.beat; bi = bidx(cx); bb = bi % 4
    bar2 = bi >= 4
    if not bar2: cam = camof(drift(SHOT['zoom'], cx.t, 0.0, 0.15))
    else:
        uu = u - 4 * b
        cam = blend(drift(SHOT['zoom'], cx.t, 0.0, 0.15 * (1 - ease(uu / (2 * b)))), SHOT['wide'], uu / (2 * b))   # 둘째 마디 첫 박부터 2박 동안 천천히 빠짐
    fr = finish(rend(eye_meshes(k), cam), cx.t)
    a = acc_k(cx)
    if bb in (0, 2): flash_oids(fr, [20], max(a, 0.25), col=hx('fee761') if bb == 0 else hx('c0cbdc'))
    if bb == 1: flash_oids(fr, [30], a)
    img = fr.col
    zc = hx('fee761') if (bb == 3 and a > 0.3) else (hx('feae34') if k > 0.5 else hx('ead4aa'))
    draw_zonules(img, cam, k, zc, 1); draw_zonules(img, cam, k, zc, -1)
    ar, aa = cil_apex(k)
    cxp, cyp = P2(cam, (aa, ar + 0.9, 0))
    if not bar2:
        # 근육: 수축이면 안쪽(아래)·앞으로 화살표, 이완이면 바깥으로
        contracting = ph < 0.5
        if contracting: arrow_t(img, cxp - 6, cyp - 20, cxp + 2, cyp - 4, hx('fee761'))
        else: arrow_t(img, cxp + 2, cyp - 4, cxp - 6, cyp - 20, hx('c0cbdc'))
        ptext(img, '조임' if contracting else '풀림', cxp - 44, cyp - 24, hx('fee761') if contracting else hx('c0cbdc'), box=True, center=True)
        if bb in (0, 2) and cx.beat_since < 0.3: star(img, cxp, cyp, cx.beat_since / 0.3, r1=11)
        # 수정체 두께 눈금
        lf = lens_front(0, k); lb = lens_back(0, k)
        x0, y0 = P2(cam, (lb, -0.2, 0)); x1, y1 = P2(cam, (lf, -0.2, 0))
        yy = int(y0) + 4
        if 0 <= yy < img.shape[0] - 2:
            img[yy:yy + 2, int(x0):int(x1) + 1] = INK; img[yy - 1:yy + 1, int(x0):int(x1) + 1] = hx('fee761')
            img[yy - 5:yy + 4, int(x0)] = hx('fee761'); img[yy - 5:yy + 4, int(x1)] = hx('fee761')
        ptext(img, f'두께 {lens_thick(k):.1f}mm', (x0 + x1) / 2, yy + 8, hx('fee761') if k > 0.5 else WHT, box=True, center=True)
        if bb == 1 and cx.beat_since < 0.3: star(img, x1, yy, cx.beat_since / 0.3, r1=10)
        if bb == 3 and cx.beat_since < 0.3:
            c, l = zonule_anchors(k)[2]; zx, zy = P2(cam, ((c[1] + l[1]) / 2, (c[0] + l[0]) / 2, 0)); star(img, zx, zy, cx.beat_since / 0.3, r1=10)
        cx.tag_xy = (8, 382)
    else:
        near = ph < 0.5
        if near: tip = obj_near(img, cam)
        else: fx_, _ = obj_far(img, cam); tip = (wx_at(cam, fx_ - 12), 0)
        behind = draw_rays(img, cam, k, NEAR_MM if near else None, start_xy=tip)
        ptext(img, '25cm' if near else '멀리', 236, 228, hx('fee761') if near else WHT, box=True, center=True)
        by = P2(cam, (0.0, 0.0, 0))[1]; break_mark(img, 222, by)
        rx, ry = P2(cam, (RETINA_X, 0.0, 0))
        if cx.beat_since < 0.3: star(img, rx, ry, cx.beat_since / 0.3, r1=10)
        ptext(img, f'수정체 {lens_thick(k):.1f}mm', 196, 364, hx('fee761') if k > 0.5 else WHT, box=True, center=True)
        cx.tag_xy = (8, 160)
    return img

def draw_image(cx):
    u = cx.u; b = cx.beat; bi = min(3, bidx(cx))
    cam = camof(drift(SHOT['front'], cx.t, 0.0, 0.12))
    fr = finish(rend(eye_meshes(0.0), cam), cx.t)
    img = fr.col
    a = acc_k(cx)
    # 나무: 꼭대기·밑동에서 나온 광선이 마디점(각막 뒤 약 7mm)에서 엇갈림
    NODE = (APEX - 7.2, 0.0)
    twx = wx_at(cam, 246); tx, ty = P2(cam, (twx, 0.0, 0))
    sprite(img, TREE, tx, ty + 16, 3)
    top = np.array([twx, 2.0]); bot = np.array([twx, -1.9])
    hit = []
    for j, (src, col) in enumerate(((top, hx('fee761')), (bot, hx('2ce8f5')))):
        d = np.array(NODE) - src; d /= np.linalg.norm(d)
        oc = src - np.array([CX, 0.0]); bq = oc @ d; cc = oc @ oc - R_RET ** 2
        tr = -bq + math.sqrt(bq * bq - cc); r_ = src + tr * d; hit.append(r_)
        frac = 1.0 if bi > j else (min(1.0, cx.beat_since / 0.3) if bi == j else 0.0)
        if frac <= 0: continue
        e_ = src + (r_ - src) * frac
        x0, y0 = P2(cam, (src[0], src[1], 0)); x1, y1 = P2(cam, (e_[0], e_[1], 0))
        line2(img, x0 + 1, y0 + 1, x1 + 1, y1 + 1, INK); line2(img, x0, y0, x1, y1, col)
        if frac >= 1: img[int(y1) - 1:int(y1) + 2, int(x1) - 1:int(x1) + 2] = col
    # 망막 위 상(확대경): 거꾸로 → 3박에 뇌가 뒤집음
    if bi >= 1:
        mx, my, R = 64, 218, 38
        hy0 = P2(cam, (hit[0][0], hit[0][1], 0)); hy1 = P2(cam, (hit[1][0], hit[1][1], 0))
        src_xy = ((hy0[0] + hy1[0]) / 2, (hy0[1] + hy1[1]) / 2)
        ins = np.zeros((2 * R + 4, 2 * R + 4, 3)); ins[:] = hx('e4a672')
        yy, xx = np.mgrid[0:2 * R + 4, 0:2 * R + 4]; ins[((xx + yy) % 6) == 0] = hx('feae34')
        flip = 0.0
        if bi >= 2: flip = ease(cx.u / b - 2) if bi == 2 else 1.0
        sy = -1 + 2 * flip
        sprite(ins, TREE, R + 2, R + 2 + int(11 * 3 * sy / 2), 3, sy=sy)
        H, W = img.shape[:2]; m = disc_mask(H, W, mx, my, R); ys, xs = np.nonzero(m)
        img[ys, xs] = ins[np.clip(ys - my + R + 2, 0, 2 * R + 3), np.clip(xs - mx + R + 2, 0, 2 * R + 3)]
        sx, sy_ = src_xy; ang = math.atan2(sy_ - my, sx - mx)
        for s in (-1, 1):
            line2(img, mx + R * math.cos(ang + s * 1.2), my + R * math.sin(ang + s * 1.2), sx, sy_, WHT, dash=2)
        circle2(img, mx, my, R + 2, INK, 2); circle2(img, mx, my, R, hx('fee761') if bi < 2 else hx('b55088'), 3)
        ptext(img, '망막 위 상' if bi < 2 else '뇌가 읽은 세상', mx, my + R + 8, WHT, box=True, center=True)
        if bi == 1 and cx.beat_since < 0.3: star(img, mx, my - R, cx.beat_since / 0.3, r1=11)
        if bi >= 2:
            arrow_t(img, mx + R + 8, my + 12, mx + R + 8, my - 12, hx('b55088'))
            if bi == 2 and cx.beat_since < 0.3: star(img, mx, my, cx.beat_since / 0.3, col=hx('b55088'), r1=13)
    if bi == 3:
        nx_, ny_ = P2(cam, NODE + (0,)); star(img, nx_, ny_, min(1, cx.beat_since / 0.3), r1=9)
        ptext(img, '여기서 엇갈림', nx_ + 6, ny_ + 26, hx('fee761'), box=True, center=True)
    cx.tag_xy = (150, 160)
    return img

def retina_pt(alpha_deg, R=R_RET):
    a = math.radians(alpha_deg); return (CX + R * math.cos(a), R * math.sin(a), 0.0)

def draw_blind(cx):
    u = cx.u; b = cx.beat; bi = min(3, bidx(cx))
    cam = blend(SHOT['front'], drift(SHOT['blind'], cx.t, 0.2, 0.15), u / (2 * b))   # 맹점 쪽으로 2박 동안 천천히
    fr = finish(rend(eye_meshes(0.0), cam), cx.t)
    a = acc_k(cx)
    if bi == 0: flash_oids(fr, [40], max(a, 0.3))
    if bi == 3: flash_oids(fr, [40, 14], max(a, 0.3), col=hx('b55088'))
    img = fr.col
    disc_a = 180 - math.degrees(TH_DISC)
    dx_, dy_ = P2(cam, retina_pt(disc_a, R_RET - 0.1))
    # 광세포(막대·원뿔) 줄: 원판 위엔 없음
    if bi >= 1 and u >= 0.6 * b:
        for al in np.arange(disc_a - 32, disc_a + 32, 1.6):
            if abs(al - disc_a) < 4.6: continue
            x0, y0 = P2(cam, retina_pt(al, R_RET + 0.05)); x1, y1 = P2(cam, retina_pt(al, R_RET - 0.45))
            line2(img, x0, y0, x1, y1, hx('fee761') if int(al * 10) % 3 else hx('63c74d'))
        if bi == 1 and cx.beat_since < 0.3: star(img, dx_, dy_, cx.beat_since / 0.3, r1=10)
    # 신호 알갱이: 시신경으로 빠져나감(박마다)
    for j in range(5):
        s = ((cx.u / b) + j * 0.2) % 1.0
        q = np.array([CX, 0.0, 0.0]) + UN * (11.2 + 14.0 * s)
        x, y = P2(cam, q)
        if 1 <= x < img.shape[1] - 3 and 1 <= y < img.shape[0] - 3:
            img[int(y) + 1:int(y) + 3, int(x) + 1:int(x) + 3] = INK; img[int(y):int(y) + 2, int(x):int(x) + 2] = hx('fee761')
    if bi >= 2 and u >= 0.6 * b:
        # 빛 한 줄기가 원판에 떨어짐 → 신호 없음
        sx, sy = P2(cam, retina_pt(disc_a, R_RET - 5.5))
        arrow_t(img, sx, sy, dx_ + (sx - dx_) * 0.15, dy_ + (sy - dy_) * 0.15, hx('fee761'))
        for s in (-1, 1):
            line2(img, dx_ - 4, dy_ - 4 * s, dx_ + 4, dy_ + 4 * s, hx('e43b44')); line2(img, dx_ - 4, dy_ - 4 * s + 1, dx_ + 4, dy_ + 4 * s + 1, hx('e43b44'))
        if bi == 2 and cx.beat_since < 0.3: star(img, dx_, dy_, cx.beat_since / 0.3, col=hx('e43b44'), r1=12)
    if u >= 0.6 * b:
        callout(img, '원판 1.8mm', 196, 196, dx_, dy_, hx('fee761') if bi == 0 else WHT)
        if bi == 0 and cx.beat_since < 0.3: star(img, dx_, dy_, cx.beat_since / 0.3, r1=10)
        nx_, ny_ = P2(cam, np.array([CX, 0, 0]) + UN * 15.5)
        ptext(img, '시신경 → 뇌', nx_ + 8, ny_ - 34, hx('ead4aa'), box=True, center=True)
    if bi == 3:
        ptext(img, '맹점: 안 보임', 200, 352, hx('b55088'), box=True, center=True, border=hx('b55088'))
        if cx.beat_since < 0.3: star(img, 200, 340, cx.beat_since / 0.3, col=hx('b55088'), r1=11)
    cx.tag_xy = (8, 382)
    return img

# ---------- 카메라 렌즈 비교 ----------
def cam_lens(k):
    """카메라 렌즈 절개(mm, 축 x): 센서 x=-20, 경통, 앞 렌즈 고정, 초점 렌즈군이 앞뒤로(가까이 = 앞으로 7mm)."""
    ms = []
    ms.append(ring_lathe([(13.2, -18), (15.0, -18), (15.0, 30), (13.2, 30)], 'body', 'bodyc', 80, n=32))
    ms.append(ring_lathe([(13.2, -23), (16.5, -23), (16.5, -18), (13.2, -18)], 'body', 'bodyc', 81, n=32))
    def biconvex(r, t, c):
        hs = r * np.sin(np.linspace(0, math.pi / 2, 10))
        back = [(h, c - t / 2 * math.sqrt(1 - (h / r) ** 2) - 0.5) for h in hs]
        front = [(h, c + t / 2 * math.sqrt(1 - (h / r) ** 2) + 0.5) for h in hs[::-1]]
        return back + front
    ms.append(ring_lathe(biconvex(12.5, 6, 25), 'glass', 'glassc', 82, n=32))
    fx = 1 + 7 * k
    ms.append(ring_lathe(biconvex(9.5, 5, fx), 'glass', 'glassc', 83, n=32))
    ms.append(ring_lathe([(9.8, fx - 3.2), (13.1, fx - 3.2), (13.1, fx + 3.2), (9.8, fx + 3.2)], 'dark', 'dark', 84, n=32))
    ms.append(box(1.4, 24, 20, 'sens', clip=CLIPZ, cap='sensc', oid=85).xf(T(-20.3, 0, 0)))
    return ms, fx

def draw_camera(cx):
    ph = cx.ph; k = k_screen(ph); u = cx.u; b = cx.beat; bi = bidx(cx); bb = bi % 4
    a = acc_k(cx); near = ph < 0.5
    img = np.zeros((480, 270, 3)); img[:] = BG
    # 위 판: 카메라
    H1 = 106; y1 = 158
    kk = round(k * 20) / 20
    ms, fx = cached(('cam', kk), lambda: cam_lens(kk))
    sh = oshot((5.0, 0.0, 0.0), 0, 0, half_for(3.0, H1))
    c1 = camof(drift(sh, cx.t, 0.0, 0.1), H=H1)
    f1 = rend(ms, c1)
    if bb in (0, 2): flash_oids(f1, [83, 84], max(a, 0.25))
    p1 = f1.col
    # 광선 2줄(초점이 센서 위 한 점에 모이도록 초점 렌즈 위치가 바뀜)
    for h in (7.5, -7.5):
        P = [(46, h * (1.0 if not near else 0.9)), (25, h), (fx, h * 0.72), (-19.6, 0)]
        S = [P2(c1, (x, y, 0)) for (x, y) in P]
        for i in range(3):
            line2(p1, S[i][0] + 1, S[i][1] + 1, S[i + 1][0] + 1, S[i + 1][1] + 1, INK); line2(p1, S[i][0], S[i][1], S[i + 1][0], S[i + 1][1], RAYC)
    gx, gy = P2(c1, (fx, 0.0, 0))
    arrow_t(p1, gx - 9 if near else gx + 9, gy + 40, gx + 9 if near else gx - 9, gy + 40, hx('fee761'))
    sx_, sy_ = P2(c1, (-20.3, -9, 0)); ptext(p1, '센서', sx_, sy_ + 8, hx('63c74d'), box=False, center=True, bold=False)
    ptext(p1, '모터가 렌즈를 이동', 70, 6, WHT, box=False, center=True, bold=False)
    ptext(p1, '카메라', 240, 6, hx('8b9bb4'), box=True, center=True)
    if bb in (0, 2) and cx.beat_since < 0.3: star(p1, gx, gy - 34, cx.beat_since / 0.3, r1=9)
    img[y1:y1 + H1] = p1
    # 아래 판: 눈
    H2 = 108; y2 = y1 + H1 + 6
    sh2 = oshot((3.0, 0.0, 0.0), 0, 0, half_for(4.0, H2))
    c2 = camof(drift(sh2, cx.t, 0.0, 0.1), H=H2)
    f2 = finish(rend(eye_meshes(k, bd=False), c2), cx.t)
    if bb in (0, 2): flash_oids(f2, [30, 20], max(a, 0.25))
    p2 = f2.col
    tip = obj_near(p2, c2, sx=226) if near else (wx_at(c2, obj_far(p2, c2, sx=240)[0] - 12), 0)
    draw_rays(p2, c2, k, NEAR_MM if near else None, start_xy=tip)
    lx, ly = P2(c2, (lens_front(0, k), 0, 0))
    ptext(p2, '근육이 렌즈 모양을', 70, 6, WHT, box=False, center=True, bold=False)
    ptext(p2, '눈', 246, 6, hx('e43b44'), box=True, center=True)
    if bb in (1, 3) and cx.beat_since < 0.3: star(p2, lx, ly - 22, cx.beat_since / 0.3, r1=9)
    img[y2:y2 + H2] = p2
    for yy in (y1 - 2, y1 + H1, y2 - 2, y2 + H2):
        img[yy:yy + 2] = hx('3a4466')
    if bi >= 6:
        ptext(img, '모터 0개', 226, y2 + 88, hx('fee761'), box=True, center=True)
        if bi == 6 and cx.beat_since < 0.3: star(img, 226, y2 + 80, cx.beat_since / 0.3, r1=11)
    cx.tag_xy = (8, 384)
    return img

def draw_end(cx):
    """마지막 마디: 처음 장면(3/4 모형)으로 돌아가 멀리 보기(끝 1박은 첫 장면과 같은 위상으로 이어짐)."""
    u = cx.u; b = cx.beat
    cam = cam_iso(cx.t)   # 각도가 달라 처음부터 첫 장면 구도(이음은 공통 넘어가기)
    fr = scene_eye(cx, cam, 0.0, False)
    img = fr.col
    if cx.beat_since < 0.25:
        lx, ly = P2(cam, (lens_front(0, 0), 0.0, 0)); star(img, lx, ly - 30, cx.beat_since / 0.25, r1=8)
    cx.tag_xy = None
    return img

DRAW = {'real': draw_real, 'parts': draw_parts, 'cornea': draw_cornea, 'focus': draw_focus, 'image': draw_image,
        'blind': draw_blind, 'camera': draw_camera, 'end': draw_end}

def draw3(cx):
    _T[0] = cx.t
    return DRAW[cx.seg['id']](cx)
