"""스피커 편(2세대, 3D 도트). 단위 1 = 1mm. 원리 #38 · 전기 속.
기준 우퍼: Peerless SDS-P830657 6.5인치(데이터시트): 유효 콘 지름 13.4cm(Sd 141cm²), 보이스 코일 지름 25.73mm,
  자기 틈 높이 6mm, Xmax 3.5mm, 진동 질량 11.5g, BL 5.98T·m, Re 6.05Ω, 감도 88.5dB(1W/1m).
  감도→효율 η = 10^((88.5-112)/10) ≈ 0.45% (sengpielaudio) → 전기의 99% 넘게는 열.
  자석(페라이트 링 지름 100×50×15mm)·바스켓·통 크기는 흔한 6.5인치 값으로 그림(가정, 자막엔 안 씀).
트위터: 25mm 돔(가장 흔한 크기, 2,000~20,000Hz, Wikipedia Tweeter).
노래 = 신호: beats/s-speaker 91bpm 14마디(박 0.6593초). 실제 속도 구간은 노래 킥·박 시각(song.json)으로 콘이 떨림.
느린 구간: 54Hz 저음(이 노래 킥 저음, 킥 음색 FFT 약 54~58Hz) 한 번 떨림 = 1박 → 0.6593×54 ≈ 36 → '1/36 속도'.
좌표: 드라이버 축 = +z(앞), 단면은 x<0 반쪽을 잘라내고 -x 쪽에서 봄(화면 오른쪽 = +z)."""
import numpy as np, math, sys, os, wave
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
F_LOW = 54.0                   # 느린 구간 저음 주파수(Hz)
REAL_PERIOD = 1 / F_LOW        # 떨림 한 번
CYCLE_BEATS = 1                # slow=1: 떨림 한 번 = 1박 → 1/36 속도
NEXT_TEXT = '다음 원리: 장갑 끼면 폰이 왜 안 될까?'
LOOP_MODE = 'rewind'           # 첫 구간은 노래 킥으로 떨려 같은 위상 반복이 아님 → 끝 박은 첫 장면으로 되감기
BEAT = 60 / 91.0; BAR = 4 * BEAT

TC = {'cone': (60, 70, 100), 'sur': (40, 40, 60), 'spi': (180, 140, 30), 'coil': (196, 96, 30), 'mag': (70, 80, 110),
      'pole': (90, 100, 130), 'gap': (30, 120, 200), 'ac': (200, 130, 20), 'force': (200, 70, 60), 'air': (30, 120, 200),
      'mic': (110, 80, 190), 'woof': (60, 90, 160), 'tw': (40, 150, 120), 'heat': (200, 70, 40)}
SEGMENTS = [
    dict(id='real', bars=2, label='실제 속도', sub='2웨이 스피커 · 안을 반으로 자름',
         caps=[(0, '스피커는', '1초에 2만번?', 'A tweeter can shake 20,000 times a second'),
               (4, '이 노래 북소리에', '콘이 툭툭 밀린다', 'The cone pumps with this very beat')]),
    dict(id='parts', bars=2, label='우퍼 반 단면', sub='6.5인치 우퍼 · 실제 비율(mm)',
         caps=[(0, '반으로 잘라 보면', '자석과 코일', 'Cut in half: a magnet and a coil'),
               (4, '코일 지름 25.7mm', '자석 틈 속에 쏙', 'A 25.7 mm coil sits in the magnet gap')],
         tags=[(0, 1, '콘(진동판)|CONE', TC['cone']), (1, 2, '서라운드|SURROUND', TC['sur']), (2, 3, '스파이더|SPIDER', TC['spi']),
               (3, 4, '보이스 코일|VOICE COIL', TC['coil']), (4, 5, '링 자석|RING MAGNET', TC['mag']), (5, 6, '폴피스|POLE PIECE', TC['pole']),
               (6, 7, '상판|TOP PLATE', TC['pole']), (7, 8, '자기 틈 6mm|MAGNET GAP', TC['gap'])]),
    dict(id='force', bars=2, no_snap=True, sub='54Hz 저음 · 1번 떨림 = 1박',
         caps=[(0, '앰프가 교류를', '코일에 흘린다', 'The amp sends AC through the coil'),
               (3, '자기장 × 전류', '= 미는 힘', 'Field x current = force (Lorentz)'),
               (6, '1W를 넣으면', '힘 약 2.4N', '1 W into this woofer: about 2.4 N')],
         tags=[(0, 3, '교류 전류|AC CURRENT', TC['ac']), (3, 6, '로런츠 힘|LORENTZ FORCE', TC['force']),
               (6, 8, '힘 = BL × I|F = BL x I', TC['force'])]),
    dict(id='air', bars=2, no_snap=True, sub='움직임·물결 간격은 크게 그림',
         caps=[(0, '콘이 공기를 밀면', '빽빽·듬성 물결', 'The cone squeezes and stretches air'),
               (4, '54Hz 물결 하나', '길이 약 6.4m', 'One 54 Hz wave is about 6.4 m long')],
         tags=[(0, 2, '압축|COMPRESSION', TC['air']), (2, 4, '팽창|RAREFACTION', TC['air']), (4, 8, '파장 6.4m|WAVELENGTH', TC['air'])]),
    dict(id='mic', bars=2, no_snap=True, label='반전', sub='다이내믹 마이크 · 구조만 그림',
         caps=[(0, '반전! 마이크도', '똑같은 구조', 'Twist: a dynamic mic is built the same'),
               (4, '소리가 코일을 흔들면', '거꾸로 전기가 생긴다', 'Sound moves the coil: electricity out')],
         tags=[(0, 4, '다이내믹 마이크|DYNAMIC MIC', TC['mic']), (4, 8, '소리 → 전기|SOUND → SIGNAL', TC['mic'])]),
    dict(id='size', bars=2, no_snap=True, label='우퍼 vs 트위터', sub='움직임은 크게 그림',
         caps=[(0, '큰 우퍼는 저음', '작은 트위터는 고음', 'Big woofer: bass. Small tweeter: treble'),
               (4, '트위터는 약', '2,000~20,000Hz', 'Tweeters cover about 2,000-20,000 Hz')],
         tags=[(0, 4, '우퍼 콘 13.4cm|WOOFER', TC['woof']), (4, 8, '트위터 돔 25mm|TWEETER', TC['tw'])]),
    dict(id='heat', bars=1, label='진짜 반전', sub='이 우퍼 감도 88.5dB(1W/1m) 기준',
         caps=[(0, '소리가 되는 건', '전기의 약 0.5%', 'Only about 0.5% becomes sound'),
               (2, '99% 넘게는', '코일을 데우는 열', 'Over 99% just heats the coil')],
         tags=[(0, 4, '효율 약 0.5%|EFFICIENCY', TC['heat'])]),
    dict(id='end', bars=1, label='원리 #38', sub='전기 속 · 비트 머신'),
]
# 소리 성격: 콘 = 낮은 쿵(clunk), 교류 = 웅(buzz), 공기 = 휙(whoosh), 마이크 = 쉭(hiss) + 틱, 트위터 = 높은 틱 연타, 열 = 쉭
SFX = {
    'real': [(0.0, 'tick', 0.5)],
    'parts': [(0.0, 'click', 0.8)],
    'force': [(0.0, 'buzz', 0.55), (0.5, 'tick', 0.35)],
    'air': [(0.0, 'whoosh', 0.55), (0.0, 'clunk', 0.35)],
    'mic': [(0.0, 'hiss', 0.5), (0.0, 'tick', 0.6), (0.5, 'tick', 0.3)],
    'size': [(0.0, 'clunk', 0.5)] + [(k / 6, 'tick', 0.35) for k in range(1, 6)],
    'heat': [(0.0, 'hiss', 0.6), (0.0, 'click', 0.5)],
    'end': [(0.0, 'click', 0.5)],
}

# =====================================================================
# 재료
# =====================================================================
M = dict(MATS)
M.update({
    'cone':   ramp('262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff'),     # 회색 종이 콘
    'conec':  ramp('262b44', '3a4466', '5a6988', 'c0cbdc', 'c0cbdc', 'ffffff'),
    'rub':    ramp('0c0c12', '16161e', '22232c', '30323e', '444756', '6c7080'),     # 고무 서라운드
    'rubc':   ramp('0c0c12', '16161e', '22232c', '5a6988', '444756', '6c7080'),
    'spi':    ramp('3a2804', '6e4c08', 'a8780e', 'e0aa1c', 'ffd23c', 'fff4b0'),     # 노란 천 스파이더
    'spic':   ramp('3a2804', '6e4c08', 'a8780e', 'feae34', 'ffd23c', 'fff4b0'),
    'former': ramp('2e1c06', '5a380c', '8a5a14', 'c08a24', 'e6ba48', 'fff0a0'),
    'coil':   ramp('2e1006', '5a220c', '8e3a14', 'c45a22', 'ec8a3e', 'ffd09a'),
    'coilc':  ramp('2e1006', '5a220c', '8e3a14', 'd77643', 'ec8a3e', 'ffd09a'),
    'hot':    ramp('5a1000', 'a02a00', 'e05a08', 'ff9420', 'ffd060', 'fffbe0'),
    'fe':     ramp('16181f', '262a34', '3c4250', '5c6474', '8a93a6', 'e2e8f2'),     # 강철 판
    'fec':    ramp('16181f', '262a34', '3c4250', '8b9bb4', '8a93a6', 'e2e8f2'),
    'ferr':   ramp('0c0c12', '181425', '262b44', '3a4466', '5a6988', '8b9bb4'),     # 페라이트 자석
    'ferrc':  ramp('0c0c12', '181425', '262b44', '68386c', '5a6988', '8b9bb4'),
    'frame':  ramp('0c0c12', '16161e', '22232c', '30323e', '444756', '6c7080'),
    'wood':   ramp('3e2731', '733e39', 'b86f50', 'c28569', 'e4a672', 'ead4aa'),
    'woodc':  ramp('3e2731', '733e39', 'b86f50', 'e4a672', 'e4a672', 'ead4aa'),
    'baffle': ramp('101016', '181425', '262b44', '3a4466', '5a6988', '8b9bb4'),
    'bafflec': ramp('101016', '181425', '262b44', 'c28569', '5a6988', '8b9bb4'),
    'dome':   ramp('262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff'),
    'domec':  ramp('262b44', '3a4466', '5a6988', 'c0cbdc', 'c0cbdc', 'ffffff'),
    'foam':   ramp('0a0d1e', '10152c', '161d3a', '1e2748', '28335a', '384676'),
    'desk':   ramp('1a120e', '2c1e18', '402c22', '5a3e2e', '7a5640', 'b08c6c'),
    'micb':   ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),
    'micbc':  ramp('181425', '262b44', '3a4466', '8b9bb4', '8b9bb4', 'c0cbdc'),
    'grille': ramp('262a34', '3c4250', '5c6474', '8a93a6', 'c0cbdc', 'ffffff'),
    'grillec': ramp('262a34', '3c4250', '5c6474', '8a93a6', '8a93a6', 'ffffff'),
    'cable':  ramp('08080c', '101016', '18181f', '22222a', '30303a', '50505c'),
})
M['_shiny'] = set(MATS['_shiny']) | {'dome', 'fe', 'grille', 'coil', 'micb'}
BG = hx('0a0d1e')

# =====================================================================
# 치수(mm)
# =====================================================================
XMAX = 3.5
R_CONE, R_NECK = 67.0, 13.05            # 유효 콘 지름 134mm, 코일 보빈 바깥
Z_CONE0, Z_NECK = -4.0, -38.0
R_VC_IN, R_VC_OUT = 12.865, 13.05       # 보빈(코일 안 지름 25.73mm)
R_W0, R_W1 = 13.05, 13.85               # 코일 권선
Z_W0, Z_W1 = -58.0, -46.0               # 권선 높이 12mm(자기 틈 6mm보다 김 = 오버행)
R_POLE, R_PLATE_IN = 12.1, 14.6
Z_PL0, Z_PL1 = -55.0, -49.0             # 상판(= 자기 틈) 6mm
R_MAG0, R_MAG1, Z_MAG0 = 25.0, 50.0, -70.0
Z_BACK = -76.0
R_DUST = 21.0
Z_SPI = -43.0
W_CAB, H_CAB, D_CAB, T_CAB = 200.0, 330.0, 240.0, 18.0
Y_WOOF, Y_TW = -62.0, 100.0             # 통 안 우퍼·트위터 높이(통 가운데 기준)
CLIPX = [((-1, 0, 0), 0.0)]             # x<0 반쪽을 잘라냄

def zcone(r): return Z_CONE0 + (r - R_CONE) * (Z_CONE0 - Z_NECK) / (R_CONE - R_NECK)

def L(prof, mat, n=36, **kw):
    """(r, z) 닫힌 단면을 z축 둘레로 돌림."""
    p = [(max(r, 0.0), z) for (r, z) in prof]
    m = lathe(p + [p[0]], n, mat, close=False, **kw)
    return m.xf(Rx(math.pi / 2))

def Ls(prof, mat, n, a0, a1, **kw):
    p = [(max(r, 0.0), z) for (r, z) in prof]
    return lathe(p + [p[0]], n, mat, a0=a0, a1=a1, close=False, **kw).xf(Rx(math.pi / 2))

def strip(pts, th):
    """중심선 (r,z) 점들에 두께를 줘 닫힌 단면으로."""
    P = np.asarray(pts, float); n = len(P)
    out, inn = [], []
    for i in range(n):
        a = P[max(i - 1, 0)]; b = P[min(i + 1, n - 1)]
        t = b - a; t /= np.linalg.norm(t) + 1e-9; nn = np.array([-t[1], t[0]])
        out.append(P[i] + nn * th / 2); inn.append(P[i] - nn * th / 2)
    return [tuple(p) for p in out] + [tuple(p) for p in inn[::-1]]

# =====================================================================
# 우퍼
# =====================================================================
_ST = {}
def cached(key, fn):
    if key not in _ST: _ST[key] = fn()
    return _ST[key]

def woofer_static(clip=True):
    def build():
        cl = dict(clip=CLIPX) if clip else {}
        ms = []
        # 자석 회로: 요크(뒤판 + 폴피스, 가운데 바람구멍), 링 자석, 상판
        ms.append(L([(3.5, Z_BACK), (R_MAG1, Z_BACK), (R_MAG1, Z_MAG0), (R_POLE, Z_MAG0), (R_POLE, Z_PL1), (3.5, Z_PL1)], 'fe', cap='fec', oid=39, **cl))
        ms.append(L([(R_MAG0, Z_MAG0), (R_MAG1, Z_MAG0), (R_MAG1, Z_PL0), (R_MAG0, Z_PL0)], 'ferr', cap='ferrc', oid=38, **cl))
        ms.append(L([(R_PLATE_IN, Z_PL0), (48.0, Z_PL0), (48.0, Z_PL1), (R_PLATE_IN, Z_PL1)], 'fe', cap='fec', oid=37, **cl))
        # 바스켓: 플랜지 고리 + 스파이더 자리 + 살 4개(부채꼴)
        ms.append(L([(76.0, -4.0), (82.5, -4.0), (82.5, -1.0), (76.0, -1.0)], 'frame', cap='rubc', oid=36, **cl))
        ms.append(L([(43.0, Z_SPI - 3), (47.5, Z_SPI - 3), (47.5, Z_SPI + 1.0), (43.0, Z_SPI + 1.0)], 'frame', cap='rubc', oid=36, **cl))
        ms.append(L([(44.0, Z_PL1), (48.0, Z_PL1), (48.0, Z_SPI - 3), (44.0, Z_SPI - 3)], 'frame', cap='rubc', oid=36, **cl))
        spoke = strip([(46.0, Z_SPI - 1.5), (62.0, -20.0), (79.0, -3.0)], 3.0)
        for k in range(4):
            a = math.radians(-45 + 90 * k)
            ms.append(Ls(spoke, 'frame', 4, a - 0.22, a + 0.22, oid=36, **({} if not clip else dict(clip=CLIPX, cap='rubc'))))
        # 단자
        ms.append(box(10, 6, 8, 'brass', oid=40).xf(T(0, -54, -26)))
        return ms
    return cached(('ws', clip), build)

def woofer_moving(d, clip=True, hot=0.0):
    """d: 콘 변위(mm, +앞). 콘·더스트캡·보빈·코일은 통째로, 서라운드·스파이더는 안쪽 끝만 따라감."""
    cl = dict(clip=CLIPX) if clip else {}
    ms = []
    cone = strip([(R_NECK, Z_NECK + d), (R_CONE, Z_CONE0 + d)], 1.4)
    ms.append(L(cone, 'cone', cap='conec', oid=30, **cl))
    zb = zcone(R_DUST) + d
    dome_o = [(R_DUST * math.cos(a), zb + 8.0 * math.sin(a)) for a in np.linspace(0, math.pi / 2, 7)]
    dome_i = [(R_DUST * 0.96 * math.cos(a), zb - 0.6 + 7.2 * math.sin(a)) for a in np.linspace(math.pi / 2, 0, 7)]
    ms.append(L(dome_o + dome_i, 'cone', cap='conec', oid=31, **cl))
    ms.append(L([(R_VC_IN, -61.0 + d), (R_VC_OUT, -61.0 + d), (R_VC_OUT, Z_NECK + d), (R_VC_IN, Z_NECK + d)], 'former', cap='former', oid=34, **cl))
    ms.append(L([(R_W0, Z_W0 + d), (R_W1, Z_W0 + d), (R_W1, Z_W1 + d), (R_W0, Z_W1 + d)], 'hot' if hot > 0.5 else 'coil', cap='coilc' if hot <= 0.5 else 'hot', oid=35, **cl))
    # 서라운드(반원 고무), 안쪽 끝 = 콘 가장자리
    th = np.linspace(math.pi, 0, 11)
    sp = [(72.0 + 5.0 * math.cos(a), Z_CONE0 + 4.6 * math.sin(a) + d * (1 - (72.0 + 5.0 * math.cos(a) - 67.0) / 10.0)) for a in th]
    ms.append(L(strip(sp, 1.3), 'rub', cap='rubc', oid=32, **cl))
    # 스파이더(물결 천)
    rr = np.linspace(R_W1 + 0.4, 44.0, 26)
    spp = [(r, Z_SPI + 1.4 * math.sin((r - rr[0]) / (rr[-1] - rr[0]) * 5 * 2 * math.pi) + d * (1 - (r - rr[0]) / (rr[-1] - rr[0]))) for r in rr]
    ms.append(L(strip(spp, 0.9), 'spi', cap='spic', oid=33, **cl))
    return ms

def woofer(d, clip=True, hot=0.0, at=None):
    ms = list(woofer_static(clip)) + woofer_moving(d, clip, hot)
    if at is not None: ms = [m.xf(T(*at)) for m in ms]
    return ms

# =====================================================================
# 트위터(25mm 돔)
# =====================================================================
def tweeter(d=0.0, clip=True, at=(0, 0, 0)):
    cl = dict(clip=CLIPX) if clip else {}
    ms = []
    ms.append(L([(0.0, -4.0), (50.0, -4.0), (50.0, 0.0), (46.0, 3.0), (17.0, 1.5), (16.0, 0.0), (0.0, 0.0)], 'baffle', cap='bafflec', oid=50, **cl))
    ms.append(L([(12.5, 0.2), (16.0, 0.2), (15.5, 1.4), (13.0, 1.4)], 'rub', cap='rubc', oid=51, **cl))
    dome = [(12.5 * math.cos(a), 0.2 + d + 6.0 * math.sin(a)) for a in np.linspace(0, math.pi / 2, 7)]
    dome += [(12.0 * math.cos(a), d + 5.4 * math.sin(a)) for a in np.linspace(math.pi / 2, 0, 7)]
    ms.append(L(dome, 'dome', cap='domec', oid=52, **cl))
    ms.append(L([(4.0, -18.0), (30.0, -18.0), (30.0, -4.0), (4.0, -4.0)], 'ferr', cap='ferrc', oid=53, **cl))
    return [m.xf(T(*at)) for m in ms]

# =====================================================================
# 통(18mm MDF, 반쪽씩) + 무대
# =====================================================================
def baffle_poly(sign):
    hw, hh = W_CAB / 2, H_CAB / 2
    P = [(0.0, -hh), (hw, -hh), (hw, hh), (0.0, hh), (0.0, Y_WOOF + 72.0)]
    for a in np.linspace(math.pi / 2, -math.pi / 2, 15)[1:-1]:
        P.append((72.0 * math.cos(a), Y_WOOF + 72.0 * math.sin(a)))
    P.append((0.0, Y_WOOF - 72.0))
    P = [(sign * x, y) for (x, y) in P]
    return P if sign > 0 else P[::-1]

def cabinet(clip=True):
    def build():
        cl = dict(clip=CLIPX, cap='woodc') if clip else {}
        ms = []
        hw, hh, D, t = W_CAB / 2, H_CAB / 2, D_CAB, T_CAB
        zc = -D / 2   # 통 앞면 z=0
        for s in ((1,) if clip else (1, -1)):
            ms.append(extrude(baffle_poly(s), t, 'baffle', oid=10, **(dict(clip=CLIPX, cap='bafflec') if clip else {})).xf(T(0, 0, -t / 2)))
        ms.append(box(W_CAB, t, D - t, 'wood', oid=11, **cl).xf(T(0, hh - t / 2, zc - t / 2)))
        ms.append(box(W_CAB, t, D - t, 'wood', oid=12, **cl).xf(T(0, -hh + t / 2, zc - t / 2)))
        ms.append(box(t, H_CAB - 2 * t, D - t, 'wood', oid=13, **cl).xf(T(hw - t / 2, 0, zc - t / 2)))
        if not clip: ms.append(box(t, H_CAB - 2 * t, D - t, 'wood', oid=14).xf(T(-hw + t / 2, 0, zc - t / 2)))
        ms.append(box(W_CAB - 2 * t, H_CAB - 2 * t, t, 'wood', oid=15, **cl).xf(T(0, 0, -D + t / 2)))
        # 흡음재(뒤판 안쪽)
        ms.append(box(W_CAB - 2 * t - 4, H_CAB - 2 * t - 4, 30, 'foam', oid=16, pattern=foam_pat, **({} if not clip else dict(clip=CLIPX, cap='foam'))).xf(T(0, 0, -D + t + 15)))
        return ms
    return cached(('cab', clip), build)

def foam_pat(Pw):
    a = np.floor(Pw[:, 0] / 25.0) + np.floor(Pw[:, 1] / 25.0) + np.floor(Pw[:, 2] / 25.0)
    return np.where(a % 2 == 0, 1, -1)

def wall_foam(Pw, ax=(1, 2)):
    u = Pw[:, ax[0]] / 60.0; v = Pw[:, ax[1]] / 60.0
    cell = (np.floor(u) + np.floor(v)) % 2
    fu = u % 1.0; fv = v % 1.0
    wedge = np.where(cell == 0, fu, fv)
    return np.where(wedge < 0.5, 0, -1) + np.where((fu < 0.06) | (fv < 0.06), -1, 0)

def studio():
    def build():
        ms = []
        ms.append(box(1600, 20, 1400, 'desk', oid=900, outline=False).xf(T(0, -H_CAB / 2 - 10, -100)))
        ms.append(box(1600, 1400, 20, 'foam', oid=901, outline=False, pattern=lambda P: wall_foam(P, (0, 1))).xf(T(0, 500, -440)))
        ms.append(box(20, 1400, 1600, 'foam', oid=902, outline=False, pattern=lambda P: wall_foam(P, (2, 1))).xf(T(420, 500, 0)))
        return ms
    return cached('studio', build)

def side_wall():
    """옆에서 본 단면 화면 뒤 벽(x = +300)."""
    return cached('sidewall', lambda: [box(20, 1600, 2000, 'foam', oid=903, outline=False, pattern=lambda P: wall_foam(P, (2, 1))).xf(T(300, 0, 0))])

def speaker_meshes(d, dtw=0.0, clip=True):
    ms = list(studio()) + list(cabinet(clip))
    ms += woofer(d, clip, at=(0, Y_WOOF, 0))
    ms += tweeter(dtw, clip, at=(0, Y_TW, 0))
    return ms

# =====================================================================
# 다이내믹 마이크(구조만, 크기는 흔한 손 마이크 정도)
# =====================================================================
def mic_meshes(d):
    cl = dict(clip=CLIPX)
    ms = []
    ms.append(L([(12.0, -150.0), (14.0, -150.0), (15.0, -145.0), (21.0, -30.0), (23.0, -26.0), (23.0, -18.0), (21.0, -18.0), (21.0, -26.0),
                 (19.0, -30.0), (13.0, -145.0), (12.0, -145.0)], 'micb', cap='micbc', oid=60, **cl))
    ms.append(L([(0.0, -150.0), (2.5, -150.0), (2.5, -16.0), (0.0, -16.0)], 'cable', cap='cable', oid=69, **cl))
    # 공 모양 그릴(얇은 껍질)
    go = [(25.0 * math.sin(a), -16.0 + 25.0 * (1 - math.cos(a)) * 0.0 + 25.0 * -math.cos(a) + 25.0) for a in np.linspace(0.35, math.pi / 2 + 0.9, 9)]
    sh = [(25.0 * math.sin(a), -16.0 + 25.0 - 25.0 * math.cos(a)) for a in np.linspace(math.pi - 0.15, 0.55, 12)]
    shell = [(r, z) for (r, z) in sh]
    ms.append(L(strip(shell, 1.2), 'grille', cap='grillec', oid=61, pattern=grille_pat, **cl))
    # 캡슐: 진동판(돔) + 서라운드, 보빈 + 코일, 자석·폴
    zf = 2.0
    dome = [(9.0 * math.cos(a), zf + d + 3.0 * math.sin(a)) for a in np.linspace(0, math.pi / 2, 6)]
    dome += [(8.6 * math.cos(a), zf + d - 0.5 + 2.6 * math.sin(a)) for a in np.linspace(math.pi / 2, 0, 6)]
    ms.append(L(dome, 'dome', cap='domec', oid=62, **cl))
    ms.append(L([(9.0, zf - 0.4 + d * 0.5), (12.0, zf - 0.4), (12.0, zf + 0.4), (9.0, zf + 0.4 + d * 0.5)], 'rub', cap='rubc', oid=63, **cl))
    ms.append(L([(4.3, zf - 7.0 + d), (5.4, zf - 7.0 + d), (5.4, zf + d), (4.3, zf + d)], 'coil', cap='coilc', oid=64, **cl))
    ms.append(L([(0.0, -16.0), (12.0, -16.0), (12.0, -6.0), (11.0, -6.0), (11.0, -12.0), (3.9, -12.0), (3.9, -2.0), (0.0, -2.0)], 'fe', cap='fec', oid=65, **cl))
    ms.append(L([(6.0, -12.0), (10.6, -12.0), (10.6, -7.0), (6.0, -7.0)], 'ferr', cap='ferrc', oid=66, **cl))
    ms.append(L([(5.8, -7.0), (12.0, -7.0), (12.0, -5.0), (5.8, -5.0)], 'fe', cap='fec', oid=67, **cl))
    ms.append(L([(12.0, -16.0), (14.0, -16.0), (14.0, zf + 0.4), (12.0, zf + 0.4)], 'micb', cap='micbc', oid=68, **cl))
    return ms

def grille_pat(Pw):
    a = np.arctan2(Pw[:, 1], Pw[:, 0]) * 8; z = Pw[:, 2] / 2.5
    return np.where(((np.floor(a) + np.floor(z)) % 2) == 0, 0, -2)

# =====================================================================
# 카메라
# =====================================================================
US = 0.1
def oshot(target, yaw, elev, ppu, dist=1500.0, H=480):
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    half = (H / 2) / ppu
    fov = 2 * math.degrees(math.atan(half / dist))
    return (tuple(np.asarray(target, float) + d * dist), tuple(target), fov)
def place(sh, wp, sx, sy, W=270, H=480):
    cam = Cam(np.asarray(sh[0]) * US, np.asarray(sh[1]) * US, fov=sh[2], W=W, H=H)
    s, _ = cam.proj(np.asarray(wp, float) * US); ppu = (H / 2) / cam.ortho * US     # 칸/mm
    r = cam.R[0]; u = cam.R[1]
    off = r * (s[0] - sx) / ppu - u * (s[1] - sy) / ppu
    return (tuple(np.asarray(cam.eye) / US + off), tuple(np.asarray(sh[1]) + off), sh[2])
E1 = 14.4775
SHOT = {
    'iso':   place(oshot((0, 0, 0), -45, 30, 1.05), (0.0, Y_WOOF, 0.0), 150, 318),
    'iso2':  place(oshot((0, 0, 0), -45, 30, 1.05), (0.0, Y_WOOF, -40.0), 132, 262),
    'parts': place(oshot((0, 0, 0), -90, E1, 1.4), (0.0, 0.0, -36.0), 132, 270),
    'gap':   place(oshot((0, 0, 0), -90, 0.0, 9.0), (0.0, 13.4, -52.0), 140, 232),
    'air':   place(oshot((0, 0, 0), -90, E1, 0.95), (0.0, 0.0, -36.0), 58, 262),
    'mic':   place(oshot((0, 0, 0), -90, E1, 1.6), (0.0, 0.0, 0.0), 128, 228),
    'size':  place(oshot((0, 0, 0), -45, 30, 0.95), (0.0, 20.0, 0.0), 140, 262),
    'heat':  place(oshot((0, 0, 0), -90, E1, 2.4), (0.0, 18.0, -44.0), 128, 262),
}
def drift(sh, t, ax=1.2, ay=0.8):
    """한 마디 주기로 아주 살짝 숨쉬는 카메라."""
    w = 2 * math.pi * t / BAR
    e, tg, fv = sh
    o = np.array([0.0, ay * math.sin(2 * w), ax * math.sin(w)])
    return (tuple(np.asarray(e) + o), tuple(np.asarray(tg) + o), fv)
US = 0.1   # 그릴 때 단위: cm(외곽선 깊이 문턱이 mm에선 너무 작아 단면 속이 까맣게 됨)
SCL = Sc(US)
def camof(sh, W=270, H=480): return Cam(np.asarray(sh[0]) * US, np.asarray(sh[1]) * US, fov=sh[2], W=W, H=H)
def us(sh): return (tuple(np.asarray(sh[0], float) * US), tuple(np.asarray(sh[1], float) * US), sh[2])
def gcm(a, b, k):
    """camof 단위로 a→b 연속 이동(smoothstep, 끝점은 원래 도트 카메라). 방위가 바뀌어도 한 번에 뛰지 않고 돌아감."""
    return glide_cam(us(a), us(b), k)
def blend(a, b, k):
    e = ease(k)
    return (tuple(lerp(a[0], b[0], e)), tuple(lerp(a[1], b[1], e)), float(lerp(a[2], b[2], e)))
def rend(ms, cam, bg=None):
    return render([m.xf(SCL) for m in ms if m is not None], cam, M, bg=BG if bg is None else bg)
def P2(cam, p):
    s, _ = cam.proj(np.asarray(p, float) * US); return float(s[0]), float(s[1])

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

def arrow_t(img, x0, y0, x1, y1, col, head=5, w=2):
    for (o, c_) in ((1, INK), (0, col)):
        for ww in range(w):
            line2(img, x0 + o, y0 + o + ww, x1 + o, y1 + o + ww, c_)
        a = math.atan2(y1 - y0, x1 - x0)
        for s in (-1, 1):
            for ww in range(w):
                line2(img, x1 + o, y1 + o + ww, x1 - head * math.cos(a + s * 0.65) + o, y1 - head * math.sin(a + s * 0.65) + o + ww, c_)

def fat_arrow(img, x0, y, x1, col, h=7):
    """가로 굵은 화살표(힘)."""
    x0, x1 = int(round(x0)), int(round(x1)); y = int(round(y))
    if abs(x1 - x0) < 4: return
    s = 1 if x1 > x0 else -1
    hl = min(10, abs(x1 - x0) // 2)
    xa, xb = sorted((x0, x1 - s * hl))
    img[y - h // 2 - 1:y + h // 2 + 2, xa - 1:xb + 2] = INK
    img[y - h // 2:y + h // 2 + 1, xa:xb + 1] = col
    for i in range(hl + 1):
        xx = x1 - s * i; hh = int(round((h + 4) * i / hl))
        img[y - hh - 1:y + hh + 2, xx - 1:xx + 2] = INK
    for i in range(hl):
        xx = x1 - s * i; hh = int(round((h + 4) * i / hl))
        img[y - hh:y + hh + 1, xx] = col

BIG = {'0': ['111', '101', '101', '101', '111'], '1': ['010', '110', '010', '010', '111'], '2': ['111', '001', '111', '100', '111'],
       '3': ['111', '001', '111', '001', '111'], '4': ['101', '101', '111', '001', '001'], '5': ['111', '100', '111', '001', '111'],
       '6': ['111', '100', '111', '101', '111'], '7': ['111', '001', '010', '010', '010'], '8': ['111', '101', '111', '101', '111'],
       '9': ['111', '101', '111', '001', '111'], '.': ['000', '000', '000', '000', '010'], '%': ['101', '001', '010', '100', '101'],
       ',': ['000', '000', '000', '010', '100']}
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
        cx_ += 4 * sc if ch not in '.,' else 3 * sc
    return cx_ - x
def bigw(s, sc): return sum((3 if ch in '.,' else 4) * sc if ch in BIG else 2 * sc for ch in s)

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

def tint_oids(fr, oids, col, k):
    if k <= 0: return
    m = np.isin(fr.oid, oids)
    fr.col[m] = fr.col[m] * (1 - 0.55 * k) + np.asarray(col, float) * 0.55 * k

def panel(img, x0, y0, w, h, rim=None):
    img[y0 - 2:y0 + h + 2, x0 - 2:x0 + w + 2] = INK
    img[y0 - 1:y0 + h + 1, x0 - 1:x0 + w + 1] = hx('3a4466') if rim is None else rim
    img[y0:y0 + h, x0:x0 + w] = hx('0e1222')

def trace(img, pts, col, thick=2):
    for i in range(len(pts) - 1):
        for o in range(thick):
            line2(img, pts[i][0], pts[i][1] + o, pts[i + 1][0], pts[i + 1][1] + o, col)

# =====================================================================
# 시간·신호 도구
# =====================================================================
def ease(k): k = min(1.0, max(0.0, k)); return k * k * (3 - 2 * k)
def eo(f, p=2.2): f = min(1.0, max(0.0, f)); return 1 - (1 - f) ** p
def bidx(cx): return int(cx.u / cx.beat + 1e-6)
def bph(cx): return (cx.u % cx.beat) / cx.beat
def acc_k(cx, tau=0.25): return max(0.0, 1 - cx.beat_since / tau)
def knock(bp): return math.exp(-bp / 0.09)

_SONG = {}
def song_events(cx):
    if 'k' not in _SONG:
        bm = cx.ep.bm
        _SONG['k'] = np.asarray(bm.get('kick', []), float); _SONG['b'] = np.asarray(bm.get('beats', []), float)
        _SONG['s'] = np.asarray(bm.get('snare', []), float)
    return _SONG['k'], _SONG['b'], _SONG['s']

def song_env(cx, t):
    """노래 = 앰프 신호: 킥에서 크게, 박마다 조금 콘이 밀림(0~1)."""
    k, b, s = song_events(cx)
    e = 0.0
    for tk in k[(k <= t) & (k > t - 0.6)]: e = max(e, math.exp(-(t - tk) / 0.11))
    for tb in b[(b <= t) & (b > t - 0.5)]: e = max(e, 0.5 * math.exp(-(t - tb) / 0.08))
    for ts in s[(s <= t) & (s > t - 0.4)]: e = max(e, 0.35 * math.exp(-(t - ts) / 0.06))
    return e

def song_level(cx):
    """beat.wav 저음 띠(40~160Hz) 크기, 1/120초 칸."""
    if 'lv' not in _SONG:
        p = cx.ep.song + '.wav'
        with wave.open(p) as w:
            sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, w.getnchannels())[:, 0].astype(float) / 32768
        hop = sr // 120; n = len(x) // hop
        fr = x[:n * hop].reshape(n, hop)
        lv = np.sqrt((fr ** 2).mean(1)); lv = lv / (lv.max() + 1e-9)
        _SONG['lv'] = lv; _SONG['raw'] = x; _SONG['sr'] = sr
    return _SONG['lv']

def song_wave(cx, t, span=0.06, n=120):
    """t 직전 span초의 실제 노래 파형(그림용 샘플 n개)."""
    song_level(cx); x = _SONG['raw']; sr = _SONG['sr']
    i1 = int(t * sr); i0 = max(0, i1 - int(span * sr))
    seg = x[i0:i1] if i1 > i0 else np.zeros(n)
    if len(seg) < 2: return np.zeros(n)
    idx = np.linspace(0, len(seg) - 1, n).astype(int)
    v = seg[idx]; return v / max(0.25, np.abs(x).max())

# =====================================================================
# 공통 그림
# =====================================================================
def bg_dots(fr, t):
    H, W = fr.col.shape[:2]; yy, xx = np.mgrid[0:H, 0:W]; o = int((t % BAR) / BAR * 14)
    m = (fr.oid == 0) & (((xx + o) % 14) == 0) & (((yy + o // 2) % 14) == 0)
    fr.col[m] = hx('262b44')

def coil_hatch(fr):
    """코일 단면에 감은 선(가로 줄) 무늬: 구리선이 겹겹이."""
    m = (fr.oid == 35)
    if not m.any(): return
    P = fr.P / US
    q = (P[..., 2] / 0.8) % 1.0
    cap = m & (np.abs(P[..., 0]) < 0.3)
    fr.col[cap & (q < 0.3)] = hx('8e3a14')

def signal_panel(img, cx, t, x0=24, y0=362, w=222, h=34, label='앰프 신호 = 이 노래', col=None):
    """실제 노래 파형(저음 띠 크기) 흐름: 오른쪽 끝 = 지금."""
    col = hx('feae34') if col is None else col
    panel(img, x0, y0, w, h)
    lv = song_level(cx); i1 = int(t * 120)
    n = w - 6; ym = y0 + h // 2 + 4
    pts = []
    for j in range(n):
        i = i1 - (n - 1 - j)
        v = lv[i] if 0 <= i < len(lv) else 0.0
        a = v * (h // 2 - 4)
        img[int(ym - a):int(ym + a) + 1, x0 + 3 + j] = col * (0.55 + 0.45 * (j / n))
    img[y0 + 2:y0 + h - 1, x0 + w - 4] = WHT
    ptext(img, label, x0 + 4, y0 + 2, hx('ffffff'), box=False)

def sine_panel(img, cx, x0, y0, w, h, items, mt, span=2.0):
    """items: [(이름, 함수(위상)->-1..1, 색)]. 오른쪽 끝 = 지금, 박마다 눈금."""
    panel(img, x0, y0, w, h)
    ym = y0 + h // 2 + 5; amp = (h - 18) // 2
    xs = np.arange(x0 + 3, x0 + w - 6)
    xc = x0 + w - 7
    for xi in xs:
        g = mt - (xc - xi) / (w - 10) * span
        if abs(g - round(g)) < span / (w - 10) * 0.5: img[y0 + 13:y0 + h - 2:2, xi] = hx('3a4466')
    img[ym, x0 + 3:x0 + w - 3] = hx('262b44')
    lx = x0 + 5
    for (nm, fn, col) in items:
        pts = [(xi, ym - fn(mt - (xc - xi) / (w - 10) * span) * amp) for xi in xs]
        trace(img, pts, col, 2)
        yy = int(round(ym - fn(mt) * amp)); img[yy - 2:yy + 3, xc - 2:xc + 3] = INK; img[yy - 1:yy + 2, xc - 1:xc + 2] = col
        lx += ptext(img, nm, lx, y0 + 2, col, box=False) + 10
    img[y0 + 12:y0 + h - 1, xc] = WHT

def dot_sym(img, x, y, out, col):
    """전류 기호: out=True ⊙(나옴), False ⊗(들어감)."""
    x, y = int(round(x)), int(round(y))
    H, W = img.shape[:2]
    if not (4 <= x < W - 5 and 4 <= y < H - 5): return
    circle2(img, x, y, 4, INK, 2); circle2(img, x, y, 3, col, 1)
    img[y - 2:y + 3, x - 2:x + 3] = hx('181425')
    if out: img[y - 1:y + 2, x - 1:x + 2] = col
    else:
        for i in range(-2, 3):
            if 0 <= y + i < img.shape[0]:
                img[y + i, x + i] = col; img[y + i, x - i] = col

def air_dots(img, cam, z0, z1, ylim, ph, amp, lam, seed=0, col=None, dirn=1, step=4.5):
    """세로 단면 위 공기 알갱이(격자 + 흔들림). 종파: z 방향 변위 ξ = amp·cos(2π(ph − 거리/λ)).
    압축된 곳은 밝은 띠 + 흰 알갱이, 팽창된 곳은 어두운 파랑."""
    col = hx('86c8f0') if col is None else col
    H, W = img.shape[:2]
    # 띠 그림자(압축 = 밝음)
    xa, ya = P2(cam, (0.0, ylim, z0)); xb, yb = P2(cam, (0.0, -ylim, z1))
    for x in range(max(0, int(min(xa, xb))), min(W, int(max(xa, xb)) + 1)):
        zz = z0 + (x - xa) / (xb - xa + 1e-9) * (z1 - z0)
        dist = (zz - z0) if dirn > 0 else (z1 - zz)
        dn = math.sin(2 * math.pi * (ph - dist / lam))
        if dn > 0.55:
            y0_, y1_ = int(min(ya, yb)), int(max(ya, yb))
            sl = img[y0_:y1_, x]; bgm = np.all(sl < 60, axis=-1)
            sl[bgm] = sl[bgm] * 0.4 + hx('124e89') * 0.6 * (dn - 0.55) / 0.45 + sl[bgm] * 0.0
    zs = np.arange(z0, z1, step); ys = np.arange(-ylim, ylim, step * 1.15)
    Z, Y = np.meshgrid(zs, ys)
    jz = (hash01(np.arange(Z.size), seed + 1).reshape(Z.shape) - 0.5) * step * 0.6
    jy = (hash01(np.arange(Z.size), seed + 2).reshape(Z.shape) - 0.5) * step * 0.6
    Z = Z + jz; Y = Y + jy
    dist = (Z - z0) if dirn > 0 else (z1 - Z)
    xi = amp * np.cos(2 * math.pi * (ph - dist / lam)) * dirn
    dens = np.sin(2 * math.pi * (ph - dist / lam))
    Zw = Z + xi
    for zz, yy, dd in zip(Zw.ravel(), Y.ravel(), dens.ravel()):
        sx, sy = P2(cam, (0.0, yy, zz))
        x, y = int(round(sx)), int(round(sy))
        if 1 <= x < W - 2 and 1 <= y < H - 2:
            c_ = hx('ffffff') if dd > 0.7 else (col if dd > -0.3 else hx('2f6db8'))
            img[y, x] = c_
            if dd > 0.3: img[y, x + 1] = c_

def heat_px(img, x, y, w, t, k, col=None):
    """올라가는 열 아지랑이 칸."""
    col = hx('f77622') if col is None else col
    for j in range(int(10 * k) + 2):
        hy = (hash01(j, 7) * 40 + t * 60) % 40
        hxp = x + (hash01(j, 9) - 0.5) * w + math.sin(t * 6 + j) * 3
        yy = int(y - hy); xx = int(hxp)
        if 0 <= yy < img.shape[0] - 2 and 0 <= xx < img.shape[1] - 2:
            img[yy:yy + 2, xx:xx + 1] = col if j % 3 else hx('feae34')

# =====================================================================
# 1. 실제 속도(+ 끝 장면): 노래가 곧 신호
# =====================================================================
def iso_cam(t, sh=None): return camof(drift(sh or SHOT['iso'], t, 1.5, 1.0))

def draw_real(cx, calm=False):
    t = cx.t
    e = song_env(cx, t) * (0.6 if calm else 1.0)
    sgn = 1 if (cx.fi % 2 == 0) else -1           # 54Hz는 30fps보다 빨라 칸마다 앞뒤로 튀는 흐림
    d = XMAX * e * (0.35 + 0.65 * (sgn > 0)) * (1 if sgn > 0 else -0.6)
    dtw = 0.25 * sgn * (0.4 + e)
    cam = iso_cam(t)
    fr = rend(speaker_meshes(d, dtw), cam)
    bg_dots(fr, t)
    k = acc_k(cx, 0.22)
    if k > 0: flash_oids(fr, [30, 31], k)
    img = fr.col
    # 콘 앞 공기 떨림(원호)
    cx0, cy0 = P2(cam, (0.0, Y_WOOF, 6.0))
    if e > 0.15:
        for j in range(3):
            rr = 18 + j * 11 + (cx.fi % 3) * 2
            for a in np.linspace(-0.9, 0.9, 16):
                x = int(cx0 + rr * math.cos(a) * 0.7 - rr * 0.1); y = int(cy0 + rr * math.sin(a))
                if 0 <= x < 269 and 0 <= y < 479 and (j == 0 or e > 0.5): img[y, x] = hx('86c8f0') if j else WHT
    tx, ty = P2(cam, (0.0, Y_TW, 8.0))
    for j in range(2):
        rr = 7 + j * 5 + (cx.fi % 2) * 2
        for a in np.linspace(-0.9, 0.9, 10):
            x = int(tx + rr * math.cos(a) * 0.7); y = int(ty + rr * math.sin(a))
            if 0 <= x < 269 and 0 <= y < 479: img[y, x] = hx('2ce8f5')
    if cx.beat_since < 0.2: star(img, cx0 + 6, cy0 - 8, cx.beat_since / 0.2, r1=11 if not calm else 7)
    if not calm:
        mx, my = P2(cam, (0.0, Y_WOOF - 20.0, -66.0))
        callout(img, '자석', 40, 300, mx, my, hx('c0cbdc')) if cx.u >= 4 * cx.beat else None
        if cx.u < 4 * cx.beat:
            callout(img, '우퍼', 40, 300, cx0 - 30, cy0 - 4, hx('feae34'))
            callout(img, '트위터', 214, 172, tx + 2, ty - 4, hx('2ce8f5'))
        signal_panel(img, cx, t, x0=8, y0=360, w=112, h=36, label='앰프 신호')
    cx.tag_xy = None
    return img

# =====================================================================
# 2. 부품: 우퍼 반 단면
# =====================================================================
PARTS = [(30, (0.0, 44.0, -16.0)), (32, (0.0, 72.0, 0.5)), (33, (0.0, 30.0, Z_SPI)), (35, (0.0, 13.5, -52.0)),
         (38, (0.0, 37.5, -62.0)), (39, (0.0, 6.0, -60.0)), (37, (0.0, 30.0, -52.0)), (37, (0.0, 13.3, -52.0))]
def draw_parts(cx):
    u = cx.u; b = cx.beat; bi = min(7, bidx(cx))
    # 통 안 우퍼로 파고들어 옆 단면으로: 첫 박부터 2박 동안 천천히 돌아 들어감
    cam = gcm(drift(SHOT['iso2'], cx.t), drift(SHOT['parts'], cx.t, 1.0, 0.6), u / (mv_beats(cx) * b))
    d = 2.6 * knock(bph(cx))
    ms = (list(cabinet(True)) + woofer(d, at=(0, Y_WOOF, 0)) if u < 0.6 * b else woofer(d)) + list(side_wall())
    if u < 0.6 * b: ms = [m.xf(T(0, -Y_WOOF * eo(u / (0.6 * b)), 0)) for m in ms]
    fr = rend(ms, cam)
    bg_dots(fr, cx.t); coil_hatch(fr)
    oid, wp = PARTS[bi]
    k = acc_k(cx, 0.3)
    flash_oids(fr, [oid] if bi < 7 else [37, 39], max(k, 0.4))
    if bi == 3: tint_oids(fr, [35], hx('feae34'), 0.4 + 0.5 * k)
    img = fr.col
    px, py = P2(cam, wp)
    if bi == 7:   # 자기 틈: 위아래 틈에 파란 띠
        for s in (1, -1):
            gx0, gy0 = P2(cam, (0.0, s * R_POLE, Z_PL1)); gx1, gy1 = P2(cam, (0.0, s * R_PLATE_IN, Z_PL0))
            for xx in range(int(min(gx0, gx1)), int(max(gx0, gx1)) + 1, 2):
                for yy in range(int(min(gy0, gy1)), int(max(gy0, gy1)) + 1):
                    if 0 <= xx < 270 and 0 <= yy < 480 and (fr.oid[yy, xx] in (0, 903, 35, 34)): img[yy, xx] = hx('2ce8f5')
    if u >= 0.6 * b: star(img, px, py, min(1.0, (u % b) / (0.25 * b)), r1=9) if (u % b) < 0.25 * b else None
    # 치수: 콘 지름 13.4cm(세로 자)
    if u >= b:
        x_, ya = P2(cam, (0.0, R_CONE, 2.0)); _, yb = P2(cam, (0.0, -R_CONE, 2.0))
        xr = int(x_ + 20)
        for yy in range(int(ya), int(yb) + 1): img[yy, xr] = hx('5a6988')
        for yy in (int(ya), int(yb)): img[yy, xr - 3:xr + 4] = hx('c0cbdc')
        ptext(img, '13.4cm', xr - 14, (ya + yb) / 2 - 4, hx('c0cbdc'), box=True, center=True)
    cx.tag_xy = (12, 374)
    return img

# =====================================================================
# 3. 힘: 자기 틈 확대(위쪽 반)
# =====================================================================
def force_state(ph):
    """콘 변위·힘 = cos(박에서 앞으로 최대), 코일 전류 I = −cos(+φ 방향이 양수일 때 힘은 뒤로)."""
    f = math.cos(2 * math.pi * ph); return f, -f

def draw_force(cx):
    u = cx.u; b = cx.beat; nb = u / b
    cam = gcm(drift(SHOT['parts'], cx.t, 1.0, 0.6), drift(SHOT['gap'], cx.t, 0.25, 0.15), nb / 3)   # 0~3박 천천히 틈으로(확대 폭이 커서 3박)
    f, I = force_state(cx.ph)
    d = 3.0 * f
    fr = rend(woofer(d) + list(side_wall()), cam)
    bg_dots(fr, cx.t); coil_hatch(fr)
    img = fr.col
    zoom = nb >= 2   # 틈 설명은 카메라가 거의 다가간 2박째 박 위에서
    if zoom:
        # 자기장 B: 폴피스 → 상판(틈을 가로지르는 화살표), 자석 길 점선
        # 자기 틈 공기(폴피스와 상판 사이)를 짙은 파랑으로 칠해 '틈'이 보이게
        gx0, gy0 = P2(cam, (0.0, R_PLATE_IN, Z_PL0)); gx1, gy1 = P2(cam, (0.0, R_POLE, Z_PL1))
        ya_, yb_ = int(min(gy0, gy1)), int(max(gy0, gy1)); xa_, xb_ = int(min(gx0, gx1)), int(max(gx0, gx1))
        sub = img[ya_:yb_, xa_:xb_]; om = fr.oid[ya_:yb_, xa_:xb_]
        sub[(om == 0) | (om == 903)] = hx('124e89')
        for zz in np.linspace(Z_PL0 + 0.8, Z_PL1 - 0.8, 4):
            x0, y0 = P2(cam, (0.0, R_POLE + 0.1, zz)); x1, y1 = P2(cam, (0.0, R_PLATE_IN - 0.1, zz))
            arrow_t(img, x0, y0, x1, y1, hx('2ce8f5'), head=4, w=1)
        xc_, yc_ = (gx0 + gx1) / 2, (gy0 + gy1) / 2
        callout(img, '자기 틈', xc_ - 60, yc_ + 34, xc_ - 4, yc_ + 6, hx('2ce8f5'))
        ptext(img, 'B', x1 + 4, y1 - 3, hx('2ce8f5'), box=False)
        lp = [(R_PLATE_IN + 2, Z_PL0 + 3), (46.0, Z_PL0 + 3), (46.0, Z_BACK + 3), (R_POLE - 3, Z_BACK + 3), (R_POLE - 3, Z_PL1 - 1)]
        sp = [P2(cam, (0.0, r, z)) for (r, z) in lp]
        off = int((cx.u / b) * 8) % 4
        for i in range(len(sp) - 1):
            n = int(max(abs(sp[i + 1][0] - sp[i][0]), abs(sp[i + 1][1] - sp[i][1])))
            for j in range(n):
                if (j + off) % 4 < 2:
                    x = int(sp[i][0] + (sp[i + 1][0] - sp[i][0]) * j / max(n, 1)); y = int(sp[i][1] + (sp[i + 1][1] - sp[i][1]) * j / max(n, 1))
                    if 0 <= x < 270 and 0 <= y < 480: img[y, x] = hx('124e89')
        # 코일 단면: 감은 선 기호(⊙/⊗), 전류 방향이 박 반 사이마다 뒤집힘
        out = I > 0
        hot = abs(I) > 0.25
        for j in range(4):
            zz = Z_W0 + 1.5 + j * 3.0 + d
            x, y = P2(cam, (0.0, (R_W0 + R_W1) / 2, zz))
            if hot: dot_sym(img, x, y, out, hx('fee761') if abs(I) > 0.8 else hx('feae34'))
        # 힘 F(가로 굵은 화살표, 보빈 위)
        fx, fy = P2(cam, (0.0, 7.5, -50.0 + d))
        L_ = 44 * f
        if abs(L_) > 4: fat_arrow(img, fx, fy, fx + L_, hx('e43b44') if abs(f) < 0.8 else hx('ff0044'))
        ptext(img, 'F', fx + (L_ if abs(L_) > 4 else 0) + (6 if L_ >= 0 else -14), fy - 6, hx('ff0044'), box=False)
        cxp, cyp = P2(cam, (0.0, R_W1, Z_W0 + d))
        callout(img, '코일', cxp - 40, cyp - 26, cxp + 2, cyp, hx('feae34'))
        if cx.beat_since < 0.2: star(img, fx + L_, fy, cx.beat_since / 0.2, r1=10)
        # 그래프: 전류 I(주황)와 콘 위치(흰)
        mt = cx.mt
        sine_panel(img, cx, 16, 344, 238, 50, [('전류 I', lambda g: -math.cos(2 * math.pi * g), hx('feae34')),
                                            ('콘 위치', lambda g: math.cos(2 * math.pi * g), hx('ffffff'))], mt)
        if nb >= 6:
            ptext(img, '2.4N ≈ 사과 2개 무게', 135, 172, hx('ffffff'), box=True, center=True, border=hx('e43b44')) if False else None
        lab = [('폴피스', (0.0, 3.0, -66.0)), ('상판', (0.0, 20.0, -52.0)), ('스파이더', (0.0, 22.0, -43.0))]
        for (s, wp) in lab:
            x, y = P2(cam, wp)
            if 8 < x < 262 and 160 < y < 340: ptext(img, s, x, y - 5, hx('c0cbdc'), box=True, center=True)
    else:
        if cx.beat_since < 0.2:
            x, y = P2(cam, (0.0, 13.4, -52.0)); star(img, x, y, cx.beat_since / 0.2)
    cx.tag_xy = (12, 312)
    return img

# =====================================================================
# 4. 공기: 압축·팽창
# =====================================================================
def draw_air(cx):
    u = cx.u; b = cx.beat; nb = u / b
    cam = gcm(drift(SHOT['gap'], cx.t, 0.25, 0.15), drift(SHOT['air'], cx.t, 1.5, 0.8), nb / 3)   # 0~3박 천천히 물러남(확대 폭이 커서 3박)
    f, I = force_state(cx.ph)
    d = 6.0 * f         # 크게 그림(실제 Xmax 3.5mm)
    fr = rend(woofer(d) + list(side_wall()), cam)
    bg_dots(fr, cx.t)
    tint_oids(fr, [30, 31], hx('fee761'), 0.6 * max(0.0, f) ** 6)
    img = fr.col
    if nb >= 0.5:
        lam = 70.0       # 그림 파장(mm, 실제 6.4m)
        air_dots(img, cam, 10.0, 205.0, 84.0, cx.ph, 5.0, lam, seed=3, step=4.0)
        # 압축 띠 위치 표시(박마다 새 띠가 콘에서 출발)
        for j in range(3):
            zc = 8.0 + lam * ((cx.ph) % 1.0 + j)
            if zc < 200:
                x, y = P2(cam, (0.0, 86.0, zc))
                if 0 < x < 268: img[max(0, int(y) - 3):int(y) + 1, int(x) - 1:int(x) + 2] = WHT
        bi = bidx(cx)
        if 2 <= bi < 4:
            for j in range(2):
                zc = 8.0 + lam * ((cx.ph + 0.5) % 1.0 + j)
                x, y = P2(cam, (0.0, -86.0, zc))
                if 0 < x < 268 and zc < 200: img[int(y):int(y) + 4, int(x) - 1:int(x) + 2] = hx('2f6db8')
        if bi >= 4:   # 파장 자
            x0, y0 = P2(cam, (0.0, -96.0, 8.0 + lam * ((cx.ph) % 1.0))); x1, _ = P2(cam, (0.0, -96.0, 8.0 + lam * ((cx.ph) % 1.0 + 1)))
            if x1 < 266:
                yy = int(y0)
                img[yy, int(x0):int(x1)] = hx('feae34'); img[yy - 3:yy + 4, int(x0)] = hx('feae34'); img[yy - 3:yy + 4, int(x1)] = hx('feae34')
                ptext(img, '6.4m', (x0 + x1) / 2, yy - 14, hx('feae34'), box=True, center=True)
        if cx.beat_since < 0.2:
            x, y = P2(cam, (0.0, 30.0, 10.0 + d)); star(img, x + 4, y, cx.beat_since / 0.2, r1=11)
    cx.tag_xy = (140, 376)
    return img

# =====================================================================
# 5. 반전: 다이내믹 마이크
# =====================================================================
def mic_inset(cx, d, I, size=92):
    sh = place(oshot((0, 0, 0), -90, E1, 7.0, H=size), (0.0, 6.0, -5.0), size // 2, size // 2, W=size, H=size)
    cam = camof(sh, W=size, H=size)
    fr = rend(mic_meshes(d), cam, bg=hx('0c1226'))
    img = fr.col
    for zz in (-6.6, -4.6):
        x0, y0 = P2(cam, (0.0, 3.95, zz)); x1, y1 = P2(cam, (0.0, 5.8, zz))
        arrow_t(img, x0, y0 + 2, x1, y1 + 2, hx('2ce8f5'), head=3, w=1)
    if abs(I) > 0.25:
        for j in range(2):
            x, y = P2(cam, (0.0, 4.85, 2.0 - 2.0 - 2.4 * j + d))
            dot_sym(img, x, y, I > 0, hx('fee761'))
    return img

def draw_mic(cx):
    u = cx.u; b = cx.beat; nb = u / b
    cam = camof(drift(SHOT['mic'], cx.t, 1.2, 0.8))
    # 소리는 오른쪽에서 와서 진동판을 민다(박에 진동판이 가장 안쪽 = 압축 도착)
    ph = cx.ph
    p = math.cos(2 * math.pi * ph)
    d = -1.6 * p
    I = p                       # 코일이 움직여 생긴 전압(그림)
    fr = rend(mic_meshes(d) + list(side_wall()), cam)
    bg_dots(fr, cx.t)
    if cx.beat_since < 0.2: flash_oids(fr, [62, 64], acc_k(cx, 0.2))
    img = fr.col
    air_dots(img, cam, 38.0, 100.0, 46.0, ph, 3.0, 40.0, seed=5, dirn=-1, step=4.0)
    # 소리 내는 입(도트 아이콘) 대신 작은 스피커: 오른쪽 끝 → 이 노래가 다시 들어온다
    sx, sy = P2(cam, (0.0, 0.0, 150.0))
    ptext(img, '♪', min(258, sx), sy - 40, hx('fee761'), box=False) if False else None
    ptext(img, '노래 소리', 230, 170, hx('86c8f0'), box=True, center=True)
    # 케이블 → 출력 그래프
    cx0, cy0 = P2(cam, (0.0, -24.0, -70.0))
    mag = mic_inset(cx, d * 1.0, I)
    gx, gy = P2(cam, (0.0, 4.8, -2.0))
    magnifier(img, mag, 64, 330, 44, src_xy=(gx, gy))
    ptext(img, '코일 + 자석', 64, 376, WHT, box=False, center=True)
    mt = cx.mt
    sine_panel(img, cx, 122, 300, 136, 50, [('출력 전압', lambda g: math.cos(2 * math.pi * g), hx('fee761'))], mt, span=2.0)
    line_pts = [(cx0 + 2, cy0), (cx0 + 2, 290), (122, 290), (122, 300)]
    for i in range(len(line_pts) - 1):
        line2(img, *line_pts[i], *line_pts[i + 1], hx('262b44'))
    if abs(I) > 0.3:
        k = (u / b * 2) % 1.0
        for j in range(3):
            q = (k + j / 3) % 1.0
            x = int(cx0 + 2 + (122 - cx0) * q); y = 290
            if 0 <= x < 268: img[y - 1:y + 2, x - 1:x + 2] = hx('fee761')
    if cx.beat_since < 0.2:
        x, y = P2(cam, (0.0, 0.0, 5.0)); star(img, x + 4, y - 8, cx.beat_since / 0.2, r1=10)
    if nb >= 4:
        ptext(img, '스피커 ⇄ 마이크', 196, 186, hx('ffffff'), box=True, center=True, border=hx('b55088')) if False else None
        ptext(img, '전기 ← 소리', 62, 172, hx('ffffff'), box=True, center=True, border=hx('b55088'))
    else:
        ptext(img, '소리 → 전기?', 62, 172, hx('ffffff'), box=True, center=True, border=hx('b55088'))
    cx.tag_xy = (12, 392)
    return img

# =====================================================================
# 6. 우퍼 vs 트위터
# =====================================================================
def draw_size(cx):
    u = cx.u; b = cx.beat; nb = u / b
    cam = camof(drift(SHOT['size'], cx.t, 1.5, 1.0))
    f = math.cos(2 * math.pi * cx.ph)
    d = 7.0 * f if nb < 4 else 2.0 * f
    dtw = 1.6 * (1 if (cx.fi % 2 == 0) else -1) * (1.0 if nb >= 4 else 0.4)
    ms = list(studio()) + list(cabinet(False)) + woofer(d, clip=False, at=(0, Y_WOOF, 0)) + tweeter(dtw, clip=False, at=(0, Y_TW, 0))
    fr = rend(ms, cam)
    bg_dots(fr, cx.t)
    hl = acc_k(cx, 0.25)
    if nb < 4: flash_oids(fr, [30, 31], max(hl, 0.35), hx('feae34'))
    else: flash_oids(fr, [52], max(hl, 0.45), hx('2ce8f5'))
    img = fr.col
    wx, wy = P2(cam, (0.0, Y_WOOF, 10.0)); tx, ty = P2(cam, (0.0, Y_TW, 10.0))
    # 소리 물결: 우퍼는 박마다 큰 고리 하나, 트위터는 촘촘한 작은 고리 여러 개
    for j in range(3):
        rr = 30 + 40 * ((cx.ph + j) / 3.0)
        a_ = 1 - (rr - 30) / 40
        for a in np.linspace(-1.1, 1.1, 28):
            x = int(wx + rr * math.cos(a) * 0.75 - 6); y = int(wy + rr * math.sin(a) * 0.9)
            if 0 <= x < 269 and 155 <= y < 400 and fr.oid[y, x] in (0, 900, 901, 902): img[y, x] = hx('feae34') if a_ > 0.4 else hx('be4a2f')
    for j in range(6):
        rr = 8 + ((cx.t * 120 + j * 6) % 34)
        for a in np.linspace(-1.0, 1.0, 14):
            x = int(tx + rr * math.cos(a) * 0.75 - 3); y = int(ty + rr * math.sin(a) * 0.9)
            if 0 <= x < 269 and 155 <= y < 400 and fr.oid[y, x] in (0, 900, 901, 902): img[y, x] = hx('2ce8f5')
    ptext(img, '저음', wx + 62, wy - 4, hx('feae34'), box=True, center=True)
    ptext(img, '고음', tx + 46, ty - 4, hx('2ce8f5'), box=True, center=True)
    if cx.beat_since < 0.2:
        if nb < 4: star(img, wx, wy, cx.beat_since / 0.2, r1=11)
        else: star(img, tx, ty, cx.beat_since / 0.2, hx('2ce8f5'), r1=9)
    cx.tag_xy = (12, 384)
    return img

# =====================================================================
# 7. 열: 효율 약 0.5%
# =====================================================================
def draw_heat(cx):
    u = cx.u; b = cx.beat; nb = u / b
    cam = camof(drift(SHOT['heat'], cx.t, 0.8, 0.5))
    d = 2.4 * knock(bph(cx))
    hot = min(1.0, 0.35 + nb / 3.0)
    fr = rend(woofer(d, hot=1.0 if nb >= 1 else 0.0) + list(side_wall()), cam)
    bg_dots(fr, cx.t); coil_hatch(fr)
    tint_oids(fr, [35, 34], hx('ff0044'), hot * (0.5 + 0.5 * acc_k(cx, 0.3)))
    tint_oids(fr, [39, 37], hx('be4a2f'), 0.25 * hot)
    img = fr.col
    for s in (1, -1):
        x, y = P2(cam, (0.0, s * 13.5, -46.0 + d))
        heat_px(img, x, y - 2, 18, cx.t, hot)
    # 막대: 전기 100 → 소리 0.5 + 열 99.5
    x0, y0, w = 26, 336, 218
    panel(img, x0, y0, w, 58, rim=hx('f77622'))
    ptext(img, '전기 100', x0 + 6, y0 + 4, WHT, box=False)
    img[y0 + 18:y0 + 26, x0 + 6:x0 + w - 6] = hx('fee761')
    fillk = ease(nb / 1.5)
    ww = int((w - 12) * fillk)
    img[y0 + 36:y0 + 44, x0 + 6:x0 + 6 + ww] = hx('e43b44')
    img[y0 + 36:y0 + 44, x0 + 6:x0 + 8] = hx('2ce8f5')
    ptext(img, '열 99.5', x0 + w - 60, y0 + 46, hx('f77622'), box=False)
    ptext(img, '소리 0.5', x0 + 6, y0 + 46, hx('2ce8f5'), box=False)
    s = '0.5%'; sc = 4
    bx = 200 - bigw(s, sc) // 2; by = 176 - (3 if cx.beat_since < 0.1 else 0)
    bigdigits(img, s, bx, by, hx('2ce8f5'), sc)
    if cx.beat_since < 0.2: star(img, bx + bigw(s, sc), by, cx.beat_since / 0.2, r1=10)
    cx.tag_xy = (12, 304)
    return img

def draw_end(cx):
    return draw_real(cx, calm=True)

def draw3(cx):
    return {'real': draw_real, 'parts': draw_parts, 'force': draw_force, 'air': draw_air, 'mic': draw_mic,
            'size': draw_size, 'heat': draw_heat, 'end': draw_end}[cx.seg['id']](cx)
