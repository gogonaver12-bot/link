"""잉크젯 프린터 편(원리 #47, 사무실 기계, 2세대 3D 도트, 속도 사다리 + 방울 세기 계기판(2i)).
실제 숫자(출처는 spec.facts):
  노즐 하나가 1초에 36,000번 쏨(TechRadar, HP 연구소 취재) → 한 번에 27.8µs
  히터: 약 5µs 만에 잉크를 약 300°C(570°F)까지(Cornell 연구), 히터 한 변 10~20µm, 끓는 층 0.01µm, 잉크의 약 1/1000만 끓음(IS&T)
  방울 1~5pL(IS&T), 4pL(위키백과 HP·Canon 열 방식), 노즐 지름 약 10µm, 노즐은 종이 위 약 1mm, 방울 초속 5~10m, 캐리지 초속 1m 넘게,
  600 또는 1200dpi(IS&T).
속도 사다리: 실제 1마디 → 약 11만 배 느리게(노즐 속, 4박에 한 번 발사) → 약 2.8만 배(방울 비행, 1박에 한 번) → 865배(점으로 글자)
  → 27배(벨트·모터로 캐리지 이동) → 실제 속도 3마디(첫 장면과 같은 상태에서 시작, 마지막 박은 첫 장면으로 되감김).
배율은 노래 템포(78bpm)와 36,000번/초로 계산: F1 = 4박/27.8µs, F2 = 1박/27.8µs, F3 = F2/32, F4 = F3/32.
단위: 노즐 속·방울·글자 장면은 µm, 프린터 전체 장면은 mm.
노래 beats/n-inkjet 78bpm 12마디(36.9초). 장면 6개(평균 6.15초)."""
import numpy as np, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import MATS, ease, lerp, hash01, arrow2
from PIL import Image, ImageDraw, ImageFont
import dp_core as _dpc, chip as _chip

ENGINE3 = True
WATERMARK = True
TEXT_PLATE = True
NEXT_TEXT = '다음 원리: 와이퍼는 어떻게 좌우로 움직일까?'
SCENE_Y = 120
CYCLE_BEATS = 8
BPM = 78.0; BEAT = 60.0 / BPM

# ---------- 실제 숫자 ----------
FIRE_HZ = 36000.0                    # TechRadar(HP): 노즐 하나 1초에 36,000번
PERIOD = 1.0 / FIRE_HZ               # 27.8µs
HEAT_US = 5.0                        # Cornell: 가열 약 5µs
T_BOIL = 300.0                       # Cornell: 약 570°F ≈ 300°C
DROP_PL = 4.0                        # 위키백과: HP·Canon 4pL 열 방식
R_DROP = (3 * DROP_PL * 1e3 / (4 * math.pi)) ** (1 / 3)    # 4pL 공 반지름(µm) 약 9.85
V_DROP = 10.0                        # IS&T: 초속 5~10m → 10µm/µs
GAP = 1000.0                         # IS&T: 노즐은 종이 위 약 1mm
DPI = 600.0                          # IS&T: 600 또는 1200dpi
PITCH = 25400.0 / DPI                # 노즐 간격 42.3µm
V_CARR = 1.0                         # IS&T: 캐리지 초속 1m 넘게 (글자 장면에선 1m/s로 계산)
DOT_X = V_CARR * 1e6 * PERIOD        # 가로 점 간격 27.8µm
FLIGHT_US = GAP / V_DROP             # 비행 100µs
F = {}
F['heat'] = 8 * BEAT / PERIOD        # 약 221,538배(한 번 쏘는 데 8박)
F['fly'] = F['heat'] / 8             # 약 27,692배(박마다 한 번)
F['dots'] = F['fly'] / 32            # 약 865배
F['carr'] = F['dots'] / 32           # 약 27배
F['real'] = F['end'] = 1.0
STEP = {'real': 5, 'heat': 1, 'fly': 2, 'dots': 3, 'carr': 4, 'end': 5}
PASS_S = BEAT / 2                    # 실제 속도: 한 박에 두 번 오감(한 번 0.385초)
X_L, X_R = -130.0, 130.0             # 캐리지 가운데가 오가는 범위(mm)
V_PEAK = (X_R - X_L) * math.pi / (2 * PASS_S) / 1000     # 코사인 움직임 최고 속도 m/s(약 1.06)
ROW = 6.0                            # 한 번 지나갈 때 종이가 나가는 거리(mm, 글줄 간격)

def fx(v):
    return f'{v:,.0f}'
def lab_slow(sid):
    f = F[sid]
    if f >= 100000: return f'약 {f / 10000:.0f}만 배 느리게'
    if f >= 10000: return f'약 {f / 10000:.1f}만 배 느리게'.replace('.0만', '만')
    return f'{f:,.0f}배 느리게'

# 글자 '가'를 노즐 줄(84개, 600dpi)과 가로 점 간격(27.8µm)에 맞춘 점 지도
_GL = {}
def glyph():
    if 'g' not in _GL:
        f = ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', 600, index=0)
        im = Image.new('L', (800, 800), 0); d = ImageDraw.Draw(im); d.text((50, 0), '가', font=f, fill=255)
        a = np.asarray(im) > 127; ys, xs = np.nonzero(a); a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        H = 84; W = int(round(H * PITCH / DOT_X * a.shape[1] / a.shape[0]))
        g = np.asarray(Image.fromarray(a.astype(np.uint8) * 255).resize((W, H), Image.BOX)) > 110
        _GL['g'] = g
    return _GL['g']
N_DROPS_LETTER = int(glyph().sum())          # 약 2,094방울
LETTER_MS = glyph().shape[1] * DOT_X / (V_CARR * 1e3)    # 글자 하나 지나가는 시간(ms) 약 3.6

def hook_caps():
    out = []
    n = 12
    for k in range(n + 1):
        b = 2.0 * k / n; e = 1 - (1 - k / n) ** 3
        out.append((round(b, 4), '노즐 하나가', f'1초 {fx(FIRE_HZ * e)}번', f'One nozzle: {fx(FIRE_HZ)} shots/s'))
    out.append((2.5, '글자는 어떻게', '찍힐까?', 'How does it print text?'))
    return out

SEGMENTS = [
    dict(id='real', bars=1, label='실제 속도', caps=hook_caps()),
    dict(id='heat', bars=2, label=lab_slow('heat'),
         caps=[(0, f'히터가 {HEAT_US:.0f}µs 만에', f'{T_BOIL:.0f}°C로!', f'Heater: {T_BOIL:.0f} °C in {HEAT_US:.0f} µs'),
               (1, '닿은 잉크가 끓어', '거품이 펑!', 'The ink boils into a bubble'),
               (2.5, '거품이 밀어서', '방울 발사!', 'The bubble fires a drop'),
               (4.5, '빈자리는 잉크가', '다시 채운다', 'Fresh ink refills the nozzle'),
               (6.5, '이걸 1초에', f'{fx(FIRE_HZ)}번!', f'{fx(FIRE_HZ)} times a second')]),
    dict(id='fly', bars=2, label=lab_slow('fly'),
         caps=[(0, '방울 하나가', f'{DROP_PL:.0f}피코리터', f'One drop: {DROP_PL:.0f} picolitres'),
               (2, f'{GAP / 1000:.0f}mm 아래 종이로', f'초속 {V_DROP:.0f}m', f'Falls {GAP / 1000:.0f} mm at {V_DROP:.0f} m/s'),
               (4, f'{FLIGHT_US / 1e6:.4f}초 만에', '종이에 착!', f'Lands in {FLIGHT_US / 1e6:.4f} s'),
               (6, '점이 하나씩 모여', 'ㄱ이 된다', 'Dots build a letter')]),
    dict(id='dots', bars=2, label=lab_slow('dots'),
         caps=[(0, '노즐 한 줄이', '옆으로 지나가며', 'A column of nozzles sweeps'),
               (2, f'1인치에 {DPI:.0f}줄', '점을 찍는다', f'{DPI:.0f} dots per inch'),
               (4, '반전! 글자 하나에', f'방울 {N_DROPS_LETTER:,}개', f'Twist: {N_DROPS_LETTER:,} drops per letter'),
               (6, '그래도 걸린 시간', f'{LETTER_MS / 1000:.4f}초', f'in just {LETTER_MS / 1000:.4f} s')]),
    dict(id='carr', bars=2, label=lab_slow('carr'),
         caps=[(0, '노즐 머리는', '벨트가 끌고', 'A belt pulls the print head'),
               (2, '모터가 돌면', '좌우로 쓩', 'The motor swings it'),
               (4, '눈금 띠를 읽어', '위치를 안다', 'An encoder strip tracks it'),
               (6, '최고 속도', f'초속 {V_PEAK:.0f}m 넘게', f'Over {V_PEAK:.0f} m/s')]),
    dict(id='end', bars=3, label='실제 속도',
         caps=[(0, '실제 속도로', '다시 보면', 'Back to real speed'),
               (2, '한 줄 찍고', '종이 한 칸', 'Print a row, feed a row'),
               (4, '끓이고 쏘고', '옮기고 반복', 'Boil, shoot, move, repeat'),
               (6, f'1초 {fx(FIRE_HZ)}방울이', '글자가 된다', f'{fx(FIRE_HZ)} drops a second = text')]),
]
BANNER = {'heat': ('1', '무엇이 쏘나?', '히터가 잉크를 끓여'),
          'fly': ('2', '얼마나 작나?', f'방울 하나 {DROP_PL:.0f}pL'),
          'dots': ('3', '글자는 어떻게?', '점 수천 개로'),
          'carr': ('4', '누가 옮기나?', '벨트+모터+눈금 띠')}
PAIN = {'heat': '끓는 건 잉크의 1/1000뿐',
        'fly': '노즐 = 머리카락 1/3 굵기',
        'dots': '노즐 막힘 = 인쇄물 흰 줄',
        'carr': "'지잉 지잉' = 이 벨트 소리"}
_b = lambda k: k / 8
# 효과음: 박 위치(8박 = 한 사이클, k/8 = k번째 박)
SFX = {
    'real': [(_b(k), 'whoosh', 0.55) for k in range(0, 8)] + [(_b(k) + 1 / 16, 'tick', 0.4) for k in range(0, 8)],
    'heat': [(_b(0), 'buzz', 1.0), (_b(1), 'tick', 0.6), (_b(2), 'hiss', 1.0), (_b(3), 'tick', 0.6), (_b(4), 'click', 1.0), (_b(5), 'tick', 0.6), (_b(6), 'hiss', 0.5), (_b(7), 'tick', 0.6)],
    'fly': [(_b(k), 'tick', 0.8) for k in range(8)] + [(_b(k) + 3.6 / 8, 'click', 0.7) for k in range(4)],
    'dots': [(_b(k), 'tick', 0.7) for k in range(8)] + [(_b(k), 'hiss', 0.25) for k in range(0, 8, 2)] + [(_b(4), 'clunk', 0.6)],
    'carr': [(0.0, 'clunk', 0.8)] + [(_b(k), 'click', 0.6) for k in range(8)],
    'end': [(_b(k), 'whoosh', 0.55) for k in range(0, 8)] + [(_b(k) + 1 / 16, 'tick', 0.4) for k in range(0, 8)],
}

# =====================================================================
# 소리 덧붙임: 캐리지 모터 '지잉'(속도 칸마다 6반음 높아짐, 실제 속도에선 왕복마다 커졌다 작아짐) + 방울 '뽁'
_orig_music = _dpc.Episode.music
def _music(self):
    out = _orig_music(self)
    if getattr(self.m, '__name__', '') != __name__: return out
    SR = _chip.SR; n = len(out); t = np.arange(n) / SR
    fq = np.zeros(n); amp = np.zeros(n)
    for s in self.segs:
        i0, i1 = int(s['t0'] * SR), min(n, int(s['t1'] * SR))
        st = STEP[s['id']]; fq[i0:i1] = 880.0 * 2 ** (-(5 - st) * 0.5)
        tt = t[i0:i1] - s['t0']
        if s['id'] in ('real', 'end'):
            ph = (tt / PASS_S) % 1.0; amp[i0:i1] = 0.25 + 0.75 * np.sin(np.pi * ph) ** 2
            fq[i0:i1] *= 0.75 + 0.35 * np.sin(np.pi * ph)
        elif s['id'] == 'carr':
            amp[i0:i1] = 0.75
        else:
            amp[i0:i1] = 0.22
    k = int(0.03 * SR); ker = np.ones(k) / k
    fq = np.convolve(fq, ker, 'same'); amp = np.convolve(amp, ker, 'same'); fq[:k] = fq[k]; fq[-k:] = fq[-k - 1]
    ph = 2 * np.pi * np.cumsum(fq) / SR
    wh = (np.sign(np.sin(ph)) * 0.35 + np.sin(ph) * 0.65 + 0.2 * np.sin(2 * ph)) * amp
    # 방울 '뽁': 노즐 속(4박에 한 번)·비행(박마다) 장에서 발사 순간
    pl = np.zeros(n)
    for s in self.segs:
        if s['id'] not in ('heat', 'fly'): continue
        step = 8 if s['id'] == 'heat' else 1
        nb = int(round((s['t1'] - s['t0']) / self.beat))
        for b in range(0, nb, step):
            t0 = s['t0'] + (b + (4 if s['id'] == 'heat' else 0)) * self.beat
            i0 = int(t0 * SR); L = int(0.09 * SR)
            if i0 + L >= n: continue
            tt = np.arange(L) / SR
            sig = np.sin(2 * np.pi * np.cumsum(1800 * np.exp(-tt * 28) + 500) / SR) * np.exp(-tt * 40)
            pl[i0:i0 + L] += sig
    rm = np.sqrt(np.mean(out ** 2)) + 1e-9; rw = np.sqrt(np.mean(wh ** 2)) + 1e-9
    out = out + wh * (rm / rw) * 0.45 + pl * rm * 2.2
    out = out / max(1e-6, np.abs(out).max()) * 0.85
    return out.astype(np.float32)
_dpc.Episode.music = _music

# =====================================================================
def u_warp(cx):
    """박 강세로 휜 구간 안 시간(초). 실제 속도 구간은 휘지 않음."""
    s = cx.seg
    if s.get('label') == '실제 속도': return cx.u
    return min(cx.seg_len, max(0.0, cx.mt * CYCLE_BEATS * cx.beat - s['t0']))

def drops_total(cx):
    """계기판 방울 수: 노즐 하나가 쉬지 않고 36,000번/초로 쏠 때, 지금까지 쏜 누적 방울(장마다 배율로 나눔)."""
    segs = cx.ep.segs; tot = 0.0
    for j, s in enumerate(segs):
        rate = FIRE_HZ / F[s['id']]
        if j < cx.si: tot += rate * (s['t1'] - s['t0'])
        elif j == cx.si:
            tot += rate * u_warp(cx); break
    return int(tot)

# =====================================================================
# 재료
M = dict(MATS)
M['ink'] = ramp('06243a', '0a4a6e', '0e74a6', '0099db', '2ce8f5', 'c8faff')
M['si'] = ramp('141a2a', '222c44', '34405e', '4a5a7e', '6a7ca0', 'a8b8d8')
M['poly'] = ramp('22142a', '38203e', '523050', '6e4466', '8c5c80', 'b88aa8')
M['gold'] = ramp('2e1c06', '5a380c', '8a5a14', 'c08a24', 'e6ba48', 'fff0a0')
M['heater'] = ramp('2e0810', '5e101c', '981c28', 'cc3030', 'ee5a44', 'ffb49a')
M['hot'] = ramp('5a1000', 'a02a00', 'e05a08', 'ff9420', 'ffd060', 'fffbe0')
M['body'] = ramp('2a2e40', '4a5068', '737c94', '9aa4ba', 'c0cbdc', 'eef2f8')
M['paper'] = ramp('5a6988', '8b9bb4', 'b8c4d6', 'd8e0ec', 'f4f6fa', 'ffffff')
M['mag'] = ramp('2a0820', '5a1040', '8e1a62', 'c42a88', 'ea5ab0', 'ffb4e0')
M['strip'] = ramp('0a2030', '10344a', '184a66', '246a8a', '3a90b0', '9ad8f0')
M['rub'] = ramp('08080c', '101016', '18181f', '24242c', '34343e', '50505c')
M['_shiny'] = {'steel', 'gold', 'alu2'}
INKC = (8, 8, 16); WH = (255, 255, 255); YL = (254, 231, 97); OR = (247, 118, 34); RD = (228, 59, 68); NAV = (38, 43, 68)
CYAN = np.array((0, 153, 219.0)); CYAN_HI = np.array((44, 232, 245.0))

# =====================================================================
# 카메라: 정사영, 각도는 도트 각(방위 0/-45°, 높이 14.48°/30°)에 맞추고 이동은 정수 칸
EL_LOW, EL_HIGH = 14.4775, 30.0
def ppu(cam): return 240.0 / cam.ortho * cam.k
class SCam(Cam):
    """크기 바꾼 카메라: 장면은 µm·mm로 만들고, 렌더러의 깊이 문턱(외곽선)에 맞게 k배로 줄여 찍음."""
    def __init__(self, eye, target, ortho, k):
        Cam.__init__(self, eye, target, ortho=ortho, snap=False); self.k = k
    def view(self, P): return Cam.view(self, np.asarray(P, float) * self.k)
def shot(target, half, ycen=292, yaw=-45.0, elev=EL_LOW, k=0.1):
    return (np.asarray(target, float), float(half), float(ycen), float(yaw), float(elev), float(k))
def mix(a, b, k):
    e = ease(k)
    return (lerp(a[0], b[0], e), a[1] * (b[1] / a[1]) ** e, lerp(a[2], b[2], e), a[3], a[4], a[5])
def cam_of(sh):
    tg, half, ycen, yaw, elev, k = sh
    tg = tg * k; half = half * k
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    dist = half * 8 + 50
    f = -d; r = np.cross(f, (0.0, 1.0, 0.0)); r /= np.linalg.norm(r); up = np.cross(r, f)
    w = (240 - ycen) * half / 240                      # 목표점이 화면 y=ycen에 오도록
    tg2 = tg - up * w
    cam = SCam(tg2 + d * dist, tg2, half, k)
    s0, _ = cam.proj(np.zeros(3)); cam.off = np.round(s0) - s0
    return cam

# =====================================================================
# (가) 프린터 전체(단위 mm). x = 캐리지 오가는 방향, y 위, z 앞(+). 앞판·뚜껑은 떼어 낸 절개 모습.
YP = 33.2                       # 종이 윗면
ZP = -20.0                      # 노즐 줄(인쇄선) z
Y_RAIL, Z_RAIL = 95.0, -85.0
Y_BELT, Z_BELT, R_PUL = 112.0, -102.0, 6.0
X_MOT, X_IDL = 172.0, -172.0
Y_ENC, Z_ENC = 128.0, -70.0
def carriage_x(tau):
    """실제 시간 tau(초)의 캐리지 가운데 x(mm): 0.385초에 한 번씩 왼쪽↔오른쪽(코사인)."""
    n = math.floor(tau / PASS_S); f = tau / PASS_S - n
    k = (1 - math.cos(math.pi * f)) / 2
    return (X_L + (X_R - X_L) * k) if n % 2 == 0 else (X_R - (X_R - X_L) * k)
def carriage_v(tau):
    n = math.floor(tau / PASS_S); f = tau / PASS_S - n
    v = (X_R - X_L) * math.pi / (2 * PASS_S) * math.sin(math.pi * f)
    return v if n % 2 == 0 else -v
def belt_travel(tau):
    """벨트(모터 도르래 둘레) 누적 이동(mm): 캐리지 이동량을 그대로 따라감 → 도르래 각 = 이동/반지름."""
    n = math.floor(tau / PASS_S); f = tau / PASS_S - n
    k = (1 - math.cos(math.pi * f)) / 2
    return (X_R - X_L) * (n + k) * (1 if n % 2 == 0 else 1)   # 방향 무관 이동 거리(회전 방향은 따로)
N0 = 7                          # 첫 화면에 이미 찍혀 있는 글줄 수
def page_state(tau):
    """(찍힌 완전한 줄 수, 지금 줄 진행 0~1, 지금 줄 방향, 종이 앞끝 z)."""
    n = math.floor(tau / PASS_S); f = tau / PASS_S - n
    feed = ease((f - 0.86) / 0.14)
    rows_done = N0 + n
    ztop = ZP + ROW * (N0 + n + feed) + 4.0
    return rows_done, f, (1 if n % 2 == 0 else -1), ztop

_MST = {}
def macro_static():
    if 'm' in _MST: return _MST['m']
    ms = []
    ms.append(box(430, 30, 300, 'body', oid=1).xf(T(0, 15, 0)))                       # 바닥 몸통
    ms.append(box(250, 3, 70, 'rub', oid=2).xf(T(0, 31.5, ZP + 5)))                     # 종이 받침
    for k in range(9):
        ms.append(box(4, 1.6, 70, 'dark', oid=3).xf(T(-112 + k * 28, 33.0 - 0.4, ZP + 5)))
    ms.append(box(430, 120, 20, 'body', oid=4).xf(T(0, 90, -140)))                      # 뒤 벽
    for sx in (-1, 1):
        ms.append(box(12, 78, 280, 'body', oid=5).xf(T(sx * 209, 69, -10)))             # 옆 판
    ms.append(box(230, 4, 110, 'body', oid=6).xf(T(0, 28, 205)))                       # 앞 받침대(종이 나오는 곳)
    ms.append(box(240, 170, 5, 'body', oid=7).xf(chain(T(0, 60, -170), Rx(-0.35), T(0, 80, 0))))   # 뒤 종이 넣는 판
    ms.append(cyl(4, 380, 12, 'steel', oid=8).xf(chain(T(0, Y_RAIL, Z_RAIL), Rz(math.pi / 2))))    # 레일 봉
    # 벨트 위·아래 줄
    for yy in (Y_BELT + R_PUL, Y_BELT - R_PUL):
        ms.append(box(X_MOT - X_IDL, 1.6, 7, 'rub', oid=9).xf(T((X_MOT + X_IDL) / 2, yy, Z_BELT)))
    # 엔코더 띠(투명 띠에 검은 눈금)
    def ticks(Pw):
        return np.where(((Pw[:, 0] * 0.7) % 2.0) < 1.0, -2, 0)
    ms.append(box(390, 9, 0.6, 'strip', oid=10, pattern=ticks).xf(T(0, Y_ENC, Z_ENC)))
    # 모터(뒤 벽에 붙음, 축은 z) + 받침
    ms.append(cyl(13, 32, 18, 'steel', oid=11).xf(chain(T(X_MOT, Y_BELT, Z_BELT - 26), Rx(math.pi / 2))))
    ms.append(cyl(10, 4, 16, 'dark', oid=12).xf(chain(T(X_MOT, Y_BELT, Z_BELT - 44), Rx(math.pi / 2))))
    ms.append(cyl(R_PUL, 9, 14, 'steel', oid=13).xf(chain(T(X_IDL, Y_BELT, Z_BELT), Rx(math.pi / 2))))
    # 조작판 + 초록 불
    ms.append(box(90, 5, 34, 'dark', oid=14).xf(T(140, 32, 128)))
    ms.append(box(8, 3, 8, 'green', oid=15, emit=True).xf(T(170, 35, 128)))
    ms.append(box(14, 3, 8, 'white', oid=16).xf(T(120, 35, 128)))
    _MST['m'] = ms
    return ms

def pulley(th):
    """모터 도르래(톱니 표시 4개)."""
    ms = [cyl(R_PUL, 9, 16, 'alu2', oid=20).xf(chain(T(X_MOT, Y_BELT, Z_BELT), Rx(math.pi / 2)))]
    for k in range(4):
        a = th + k * math.pi / 2
        ms.append(box(1.6, R_PUL * 1.6, 1.0, 'dark', oid=21).xf(chain(T(X_MOT, Y_BELT, Z_BELT + 4.8), Rz(a))))
    return ms

def carriage(cxp):
    ms = []
    ms.append(box(96, 40, 34, 'dark', oid=30).xf(T(cxp, 100, -82)))                   # 레일 위 몸통
    ms.append(box(96, 12, 70, 'dark', oid=31).xf(T(cxp, 46, -40)))                    # 카트리지 받침
    ms.append(box(8, 40, 70, 'dark', oid=31).xf(T(cxp - 44, 66, -40)))
    ms.append(box(8, 40, 70, 'dark', oid=31).xf(T(cxp + 44, 66, -40)))
    ms.append(box(22, 58, 46, 'black', oid=32).xf(T(cxp - 24, YP + 1 + 29, ZP)))     # 검정 카트리지(아래 끝 = 종이 위 1mm)
    ms.append(box(22, 10, 46.4, 'white', oid=33).xf(T(cxp - 24, YP + 1 + 46, ZP)))
    ms.append(box(42, 58, 46, 'black', oid=34).xf(T(cxp + 14, YP + 1 + 29, ZP)))     # 3색 카트리지
    for k, mat in enumerate(('ink', 'mag', 'yellow')):
        ms.append(box(12, 10, 46.4, mat, oid=35 + k).xf(T(cxp + 1 + k * 13, YP + 1 + 46, ZP)))
    ms.append(box(14, 16, 14, 'black', oid=38).xf(T(cxp, Y_ENC, Z_ENC)))              # 엔코더 읽개(띠를 감쌈)
    ms.append(box(10, 6, 12, 'rub', oid=39).xf(T(cxp, Y_BELT - R_PUL, Z_BELT + 4)))  # 벨트 집게
    return ms

def paper_mesh(ztop):
    z0 = max(ztop - 297.0, -150.0)
    L = ztop - z0
    return [box(210, 0.6, L, 'paper', oid=40).xf(T(0, YP - 0.3, (ztop + z0) / 2))]

def words(row):
    """글줄 하나의 낱말 [(x0, x1)] (mm, 종이 왼쪽 끝 = -105)."""
    out = []; x = -90.0 + (8 if row % 7 == 0 else 0)
    k = 0; end = 90.0 - 30 * hash01(np.array([row]), 7)[0] if row % 5 == 4 else 90.0
    while x < end:
        w = 6 + 16 * hash01(np.array([row * 31 + k]), 3)[0]
        out.append((x, min(end, x + w))); x += w + 4; k += 1
    return out

def draw_text(fr, tau):
    rows_done, f, direc, ztop = page_state(tau)
    head_x = carriage_x(tau) - 24
    for r in range(rows_done + 1):
        z = ztop - 4.0 - ROW * (r + 0.5)
        if z < -150 or z > 250: continue
        col = CYAN if r < 2 else np.array((24, 20, 37.0))
        for (a, b) in words(r):
            if r == rows_done:      # 지금 찍는 줄: 노즐이 지나간 곳까지만
                if direc > 0: b = min(b, head_x)
                else: a = max(a, head_x)
                if b <= a: continue
            line3(fr, (a, YP + 0.2, z), (b, YP + 0.2, z), col)
            if r < 2: line3(fr, (a, YP + 0.2, z - 1.2), (b, YP + 0.2, z - 1.2), col)

def draw_macro(cx, tau, cam, t_bg, spin_pulley=True):
    cxp = carriage_x(tau)
    rows_done, f, direc, ztop = page_state(tau)
    th = belt_travel(tau) / R_PUL * (1 if spin_pulley else 0)
    ms = list(macro_static()) + carriage(cxp) + pulley(th) + paper_mesh(ztop)
    bg = background(t_bg)
    fr = render(ms, cam, M, bg=bg)
    draw_text(fr, tau)
    # 벨트 톱니(벨트와 함께 움직임)
    off = (cxp - X_L) % 8.0
    xs = np.arange(X_IDL + off, X_MOT, 8.0)
    P = np.stack([xs, np.full_like(xs, Y_BELT - R_PUL - 0.9), np.full_like(xs, Z_BELT + 3.6)], 1)
    points(fr, P, (90, 96, 120))
    P2 = np.stack([xs[::-1] * 1 + 0 * xs, np.full_like(xs, Y_BELT + R_PUL + 0.9), np.full_like(xs, Z_BELT + 3.6)], 1)
    P2[:, 0] = X_IDL + ((-(cxp - X_L)) % 8.0) + np.arange(len(xs)) * 8.0
    points(fr, P2[P2[:, 0] < X_MOT], (90, 96, 120))
    return fr, cxp

# =====================================================================
# (나) 노즐 한 칸 단면(단위 µm, 노즐이 아래를 봄 = 실제 프린터처럼 방울이 아래로).
# 위에서부터: 실리콘 기판(히터가 아래면에 붙음) → 벽층(높이 15µm, 방 34x34µm, 왼쪽에 잉크 길) → 노즐판(두께 15µm, 구멍 위 20 아래 12µm)
Y_SUB = 30.0; Y_BAR = 15.0
CH = 17.0                       # 방 반폭
HT = 10.0                       # 히터 반폭(한 변 20µm, IS&T 10~20µm)
R_TOP, R_BOT = 10.0, 6.0        # 노즐 구멍 반지름(위·아래), 아래 지름 12µm(IS&T 약 10µm)
X_SLOT0, X_SLOT1 = -75.0, -45.0
CLZ = ((0, 0, 1), 0.0)
_NST = {}
def nozzle_static():
    if 'n' in _NST: return _NST['n']
    ms = []
    # 기판(잉크 구멍 자리 비움)
    ms.append(box(135 - X_SLOT1, 32, 260, 'si', clip=CLZ, cap='si', oid=50).xf(T((X_SLOT1 + 135) / 2, Y_SUB + 16, 0)))
    ms.append(box(60, 32, 260, 'si', clip=CLZ, cap='si', oid=50).xf(T(X_SLOT0 - 30, Y_SUB + 16, 0)))
    # 벽층: 오른쪽, 방 뒤, 잉크 길 양옆(앞쪽은 잘림), 구멍 왼쪽
    ms.append(box(135 - CH, Y_SUB - Y_BAR - 0.3, 260, 'poly', clip=CLZ, cap='poly', oid=51).xf(T((CH + 135) / 2, (Y_SUB + Y_BAR) / 2, 0)))
    ms.append(box(2 * CH, Y_SUB - Y_BAR - 0.3, 130 - CH, 'poly', oid=51).xf(T(0, (Y_SUB + Y_BAR) / 2, -(130 + CH) / 2)))
    ms.append(box(CH - X_SLOT1, Y_SUB - Y_BAR - 0.3, 122, 'poly', oid=51).xf(T((X_SLOT1 - CH) / 2, (Y_SUB + Y_BAR) / 2, -69)))
    ms.append(box(60, Y_SUB - Y_BAR - 0.3, 260, 'poly', clip=CLZ, cap='poly', oid=51).xf(T(X_SLOT0 - 30, (Y_SUB + Y_BAR) / 2, 0)))
    # 노즐판(금 도금): 원뿔 구멍이 있는 원판
    prof = [(R_BOT, 0.0), (135.0, 0.0), (135.0, Y_BAR), (R_TOP, Y_BAR), (R_BOT, 0.0)]
    ms.append(lathe(prof, 40, 'gold', close=False, clip=CLZ, cap='gold', oid=52))
    _NST['n'] = ms
    return ms

def heater_mesh(temp):
    hotk = np.clip((temp - 60) / 240, 0, 1)
    mat = 'hot' if hotk > 0.35 else 'heater'
    return [box(2 * HT, 1.6, 2 * HT, mat, clip=CLZ, cap=mat, oid=53, emit=hotk > 0.35).xf(T(0, Y_SUB - 0.8, 0))]

def fire_state(tau):
    """한 번 쏘는 동안(tau µs, 0~27.8)의 상태. 박 위치: 0 = 가열 시작, 6.9 = 거품 최대, 13.9 = 방울 끊김, 20.8 = 다시 참."""
    P = PERIOD * 1e6; q = P / 4
    temp = 25 + (T_BOIL - 25) * ease(tau / HEAT_US) if tau < HEAT_US + 1 else max(25, T_BOIL - (T_BOIL - 25) * ease((tau - HEAT_US - 1) / 6))
    bub = ease((tau - 2.5) / (q - 2.5)) if tau < q + 1.5 else 1 - ease((tau - q - 1.5) / (q - 1.5))
    # 잉크 기둥 머리(노즐 아래쪽, 음수 y)
    if tau < 3.0: head = 0.0
    elif tau < 2 * q: head = -V_DROP * (tau - 3.0) * ease((tau - 3.0) / 2.0)
    else: head = None
    pinch = 2 * q
    drop_y = (-V_DROP * (tau - 3.0)) if tau >= pinch else None
    # 끊긴 뒤 노즐 안 잉크 면(+이면 안으로 들어감) → 3박에 넘쳤다 4박에 평평
    if tau < pinch: men = 0.0
    elif tau < 3 * q: men = 9.0 * ease((tau - pinch) / 2.5) * (1 - ease((tau - pinch - 3.0) / (q - 3.0))) + (-2.5) * ease((tau - pinch - 3.0) / (q - 3.0))
    else: men = -2.5 * (1 - ease((tau - 3 * q) / 3.0))
    return dict(temp=temp, bub=bub, head=head, drop_y=drop_y, men=men, pinch=pinch)

def section_paint(fr, fn, bbox):
    """잘린 면(z=0) 위에 잉크·거품을 칠함. fn(x, y) → (색 배열, 마스크)."""
    cam = fr.cam; H, W = fr.col.shape[:2]
    xs_w = [bbox[0], bbox[1]]; ys_w = [bbox[2], bbox[3]]
    C = np.array([[x, y, 0.0] for x in xs_w for y in ys_w], float)
    S, _ = cam.proj(C)
    x0, x1 = int(max(0, S[:, 0].min() - 1)), int(min(W, S[:, 0].max() + 2))
    y0, y1 = int(max(0, S[:, 1].min() - 1)), int(min(H, S[:, 1].max() + 2))
    if x1 <= x0 or y1 <= y0: return
    gy, gx = np.mgrid[y0:y1, x0:x1].astype(float)
    s = (H / 2) / cam.ortho
    v0 = (gx + 0.5 - W / 2 - cam.off[0]) / s; v1 = -(gy + 0.5 - H / 2 - cam.off[1]) / s
    r, u, b = cam.R[0], cam.R[1], cam.R[2]
    vz = -(cam.eye[2] + v0 * r[2] + v1 * u[2]) / b[2]
    Px = cam.eye[0] + v0 * r[0] + v1 * u[0] + vz * b[0]
    Py = cam.eye[1] + v0 * r[1] + v1 * u[1] + vz * b[1]
    Zp = -vz
    col, m = fn(Px / cam.k, Py / cam.k)
    m &= Zp <= fr.z[y0:y1, x0:x1] + 0.05
    sub = fr.col[y0:y1, x0:x1]; sub[m] = col[m]

def ink_field(st):
    def fn(X, Y):
        m = np.zeros(X.shape, bool)
        m |= (X >= X_SLOT0) & (X <= X_SLOT1) & (Y >= Y_BAR) & (Y <= 70)          # 잉크 구멍
        m |= (X >= X_SLOT1) & (X <= CH) & (Y >= Y_BAR) & (Y <= Y_SUB)            # 잉크 길 + 방
        rr = R_BOT + (R_TOP - R_BOT) * np.clip(Y / Y_BAR, 0, 1)
        men = st['men']
        m |= (np.abs(X) <= rr) & (Y >= max(0.0, men + 0 * 1)) & (Y <= Y_BAR)     # 노즐 구멍(안으로 들어가면 비움)
        if men < 0:   # 넘침: 살짝 볼록
            m |= (X ** 2 / R_BOT ** 2 + (Y / men) ** 2 <= 1) & (Y <= 0)
        if st['head'] is not None and st['head'] < 0:
            hd = st['head']; rdrop = min(R_DROP, 3 + -hd * 0.35)
            m |= (np.abs(X) <= R_BOT * 0.75) & (Y <= 0) & (Y >= hd + rdrop * 0.5)
            m |= X ** 2 + (Y - (hd + rdrop)) ** 2 <= rdrop ** 2
        # 거품(히터 위 납작한 타원) 빼기
        b = st['bub']
        bm = np.zeros(X.shape, bool)
        if b > 0.01:
            a = (HT * 0.6 + (CH - 1 - HT * 0.6) * b); c = (Y_SUB - Y_BAR - 1.5) * b + 0.8
            bm = (X / a) ** 2 + ((Y - Y_SUB) / c) ** 2 <= 1
        col = np.zeros(X.shape + (3,)); col[:] = CYAN
        # 잉크 면 무늬: 위쪽은 어둡게, 가장자리 밝게(도트 띠)
        col[(Y > Y_SUB)] = (10, 74, 110)
        edge = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
        col[edge] = CYAN_HI
        col[bm] = (192, 203, 220)
        bedge = bm & ~(np.roll(bm, 1, 0) & np.roll(bm, -1, 0) & np.roll(bm, 1, 1) & np.roll(bm, -1, 1))
        col[bedge] = (255, 255, 255)
        hl = bm & (((X + 0.35 * (Y - Y_SUB)) % 6) < 1.2) & ~bedge
        col[hl] = (234, 240, 250)
        return col, m | bm
    return fn

# =====================================================================
# 2D 도구(원본 270x480)
_TXT = {}
def tmask(s, bold=True):
    key = (s, bold)
    if key not in _TXT:
        f = ImageFont.truetype(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts',
                                            'Galmuri11-Bold.ttf' if bold else 'Galmuri11.ttf'), 11)
        w = int(ImageDraw.Draw(Image.new('L', (1, 1))).textlength(s, font=f)) + 2
        im = Image.new('L', (w, 15), 0); d = ImageDraw.Draw(im); d.fontmode = '1'; d.text((0, 0), s, font=f, fill=255)
        _TXT[key] = np.asarray(im) > 127
    return _TXT[key]
def ntext(img, s, x, y, col, bold=True, center=False, shadow=True, right=False):
    m = tmask(s, bold); h, w = m.shape
    if center: x = x - w // 2
    if right: x = x - w
    x, y = int(x), int(y); H, W = img.shape[:2]
    for (ox, oy, c_) in ([(1, 1, (5, 6, 12))] if shadow else []) + [(0, 0, col)]:
        ys, xs = np.nonzero(m); ys = ys + y + oy; xs = xs + x + ox
        ok = (ys >= 0) & (ys < H) & (xs >= 0) & (xs < W); img[ys[ok], xs[ok]] = c_
    return w
def tw(s, bold=True): return tmask(s, bold).shape[1]
def rect(img, x0, y0, x1, y1, col):
    H, W = img.shape[:2]; x0, x1 = max(0, int(x0)), min(W, int(x1)); y0, y1 = max(0, int(y0)), min(H, int(y1))
    if x1 > x0 and y1 > y0: img[y0:y1, x0:x1] = col
def chip_box(img, s, x, y, bg, fg, center=False, bold=None, pad=3):
    if bold is None: bold = not any(ch.isdigit() for ch in s)
    w = tw(s, bold) + 2 * pad
    if center: x = x - w // 2
    x = int(min(266 - w, max(4, x)))
    rect(img, x - 1, y - 1, x + w + 1, y + 14, INKC); rect(img, x, y, x + w, y + 13, bg)
    ntext(img, s, x + pad, y + 1, fg, bold, shadow=False)
    return x, w
def star(img, x, y, r, col=YL):
    for a in np.linspace(0, 2 * math.pi, 8, endpoint=False):
        line2(img, x + 2 * math.cos(a), y + 2 * math.sin(a), x + r * math.cos(a), y + r * math.sin(a), col)
def callout(img, s, ax, ay, bx, by):
    """흰 상자 + 가는 지시선 이름표."""
    w = tw(s) + 6
    bx = int(min(264 - w, max(6, bx)))
    cxb = bx + w / 2; cyb = by + 7
    ex = bx if ax < bx else (bx + w if ax > bx + w else cxb); ey = by + 13 if ay > by + 13 else (by if ay < by else cyb)
    line2(img, ex, ey, ax, ay, INKC); line2(img, ex + 1, ey, ax + 1, ay, WH)
    rect(img, ax - 1, ay - 1, ax + 2, ay + 2, YL)
    rect(img, bx - 1, by - 1, bx + w + 1, by + 15, INKC); rect(img, bx, by, bx + w, by + 14, WH)
    ntext(img, s, bx + 3, by + 1, INKC, True, shadow=False)

def hud(img, cx):
    """위쪽 고정 계기판(원본 y 155~172): 왼쪽 속도 눈금 5칸, 가운데 속도 칩(바뀔 때 'N배 빨리!'), 오른쪽 누적 방울 수(굴러감)."""
    sid = cx.seg['id']; f = F[sid]; st = STEP[sid]; age = cx.u
    y = 158
    rect(img, 4, y - 3, 266, y + 16, (12, 12, 24)); rect(img, 4, y - 3, 266, y - 2, (58, 68, 102))
    ntext(img, '속도', 8, y, (139, 155, 180), True, shadow=False)
    for k in range(5):
        x0 = 34 + k * 9; on = k < st
        col = (254, 174, 52) if k < 3 else (247, 118, 34) if k < 4 else (228, 59, 68)
        rect(img, x0, y + 1, x0 + 7, y + 12, col if on else (38, 43, 68))
        if on: rect(img, x0, y + 1, x0 + 7, y + 3, (254, 231, 97))
    prev = cx.ep.segs[cx.si - 1]['id'] if cx.si > 0 else None
    if prev and age < 0.75:
        if sid == 'heat': s = f'{F["heat"] / 10000:.0f}만 배 느리게!'
        elif sid == 'end': s = '실제 속도!'
        else: s = f"{F[prev] / f:.0f}배 빨리!"
        pop = 2 if age < 0.12 else 1 if age < 0.3 else 0
        x, w = chip_box(img, s, 126, y - pop, YL, INKC, center=True)
        if age < 0.12: rect(img, x - 3, y - pop - 3, x + w + 3, y - pop - 2, WH)
    else:
        s = '실제 속도' if f == 1 else f'1/{f:,.0f}'
        chip_box(img, s, 126, y, (58, 68, 102) if f > 1 else RD, WH, center=True)
    # 누적 방울(노즐 하나): 바뀌면 숫자가 아래에서 굴러 올라옴
    x1 = 264; rect(img, 172, y - 1, x1, y + 14, INKC); rect(img, 173, y, x1 - 1, y + 13, (18, 40, 36))
    val = drops_total(cx)
    ntext(img, '방울', x1 - 3, y + 1, (99, 199, 77), True, shadow=False, right=True)
    s_new = f'{val:,}'
    fr_ = cx.u * 30
    if F[sid] >= 1000 and val >= 1:
        # 느린 장: 방울 하나 늘 때 숫자가 굴러 올라옴
        rate = FIRE_HZ / F[sid]; uw = u_warp(cx); since = (uw * rate) % 1.0 / rate if rate > 0 else 9
        k = ease(since / 0.25) if since < 0.25 else 1.0
        if k < 1.0 and val > 0:
            off = int(round(14 * k)); sub = np.zeros_like(img[y:y + 13]); sub[:] = (18, 40, 36)
            ntext(sub, f'{val - 1:,}', x1 - 28, 1 - off, (190, 255, 160), False, shadow=False, right=True)
            ntext(sub, s_new, x1 - 28, 15 - off, (190, 255, 160), False, shadow=False, right=True)
            img[y:y + 13, 174:x1 - 26] = sub[:, 174:x1 - 26]; return
    ntext(img, s_new, x1 - 28, y + 1, (190, 255, 160), False, shadow=False, right=True)

def banner(img, cx):
    sid = cx.seg['id']
    if sid not in BANNER: return
    n, q, a = BANNER[sid]; age = cx.u
    y = 176; x0, x1 = 6, 264
    slide = int(max(0.0, 1 - age / 0.25) * 30)
    rect(img, x0 - 1 - slide, y - 1, x1 + 1 - slide, y + 18, INKC)
    for xx in range(x0 - slide, x1 - slide):
        on = ((xx // 3) % 2) == 0
        rect(img, xx, y, xx + 1, y + 2, YL if on else INKC); rect(img, xx, y + 15, xx + 1, y + 17, YL if on else INKC)
    rect(img, x0 - slide, y + 2, x1 - slide, y + 15, (24, 20, 37))
    disc = disc_mask(img.shape[0], img.shape[1], x0 + 10 - slide, y + 8, 6); img[disc] = YL
    ntext(img, n, x0 + 8 - slide, y + 2, INKC, False, shadow=False)
    ntext(img, q, x0 + 22 - slide, y + 2, WH, True)
    aw = tw(a, not any(ch.isdigit() for ch in a)) + 8
    rect(img, 135 - aw // 2 - 1, y + 19, 135 + aw // 2 + 1, y + 33, INKC); rect(img, 135 - aw // 2, y + 20, 135 + aw // 2, y + 32, (60, 18, 24))
    ntext(img, a, 135, y + 20, (255, 96, 96), not any(ch.isdigit() for ch in a), center=True, shadow=False)

def end_sign(img, a):
    """끝 화면 요소(구독+댓글)를 배경에 흐리게(반복 재생 때도 보이게)."""
    s = '구독 + 댓글'; w = tw(s) + 12; x = 135 - w // 2; y = 404
    sub = img.copy()
    rect(sub, x, y, x + w, y + 14, OR); rect(sub, x + 2, y - 1, x + w - 2, y + 15, OR)
    ntext(sub, s, x + 6, y + 1, WH, True, shadow=False)
    img[:] = img * (1 - a) + sub * a

def background(t):
    bg = np.zeros((480, 270, 3)); bg[:] = (24, 20, 37)
    yy, xx = np.mgrid[0:480, 0:270]
    g = (((xx + int(t * 4)) % 18 == 0) | ((yy + int(t * 3)) % 18 == 0))
    bg[g] = (38, 43, 68)
    return bg

def thermo(img, temp, gx=238, gy0=236, gy1=330):
    """히터 옆 살아 있는 온도계(25~300°C)."""
    rect(img, gx - 9, gy0 - 14, gx + 25, gy1 + 30, INKC); rect(img, gx - 8, gy0 - 13, gx + 24, gy1 + 29, (24, 20, 37))
    rect(img, gx - 2, gy0, gx + 5, gy1, (58, 68, 102))
    k = np.clip((temp - 20) / 300, 0, 1); yt = int(gy1 - k * (gy1 - gy0))
    col = (228, 59, 68) if temp > 250 else (247, 118, 34) if temp > 90 else (0, 153, 219)
    rect(img, gx - 1, yt, gx + 4, gy1, col)
    y300 = int(gy1 - (300 - 20) / 300 * (gy1 - gy0)); rect(img, gx - 5, y300, gx + 9, y300 + 1, YL)
    ntext(img, '300', gx + 7, y300 - 6, YL, False, shadow=False)
    circle2(img, gx + 1.5, gy1 + 6, 5, col, 4)
    ntext(img, f'{int(round(temp))}°C', gx + 2, gy1 + 13, WH, False, center=True)

# =====================================================================
# 장별 카메라(모두 같은 장 안에서는 한 번도 끊지 않고 부드럽게 이어짐)
FULL = shot((0.0, 62.0, 0.0), 480.0, 294, -45.0, EL_HIGH, 0.05)
def cam_macro(cx, sid, b, cxp):
    if sid in ('real', 'end'): return cam_of(FULL)
    # 캐리지 장: 모터 도르래에서 시작 → 벨트를 따라 캐리지로 끌려가며 확대
    a = shot((X_MOT - 60, Y_BELT - 25, Z_BELT + 40), 140.0, 300, -45.0, EL_LOW, 0.05)
    c = shot((cxp + 20, 80.0, -50.0), 170.0, 300, -45.0, EL_LOW, 0.05)
    if b < 1.0: return cam_of(a)
    k = ease((b - 1.0) / 2.5)
    if k < 1: return cam_of(mix(a, c, k))
    return cam_of(c)

def cam_heat(b):
    near = shot((0.0, 8.0, 0.0), 95.0, 300, 0.0, EL_LOW, 0.1)
    near2 = shot((2.0, 6.0, 0.0), 105.0, 300, 0.0, EL_LOW, 0.1)
    far = shot((0.0, -44.0, 0.0), 260.0, 308, 0.0, EL_LOW, 0.1)
    if b < 2.6: return cam_of(mix(near, near2, b / 2.6))          # 가열·거품: 천천히 밀고 들어감
    if b < 4.4: return cam_of(mix(near2, far, (b - 2.6) / 1.8))  # 방울이 나갈 때 뒤로 빠지며 아래로
    return cam_of(mix(far, shot((0.0, 6.0, 0.0), 115.0, 300, 0.0, EL_LOW, 0.1), (b - 4.6) / 2.6))

def cam_fly(b):
    a = shot((0.0, 912.0, 0.0), 300.0, 305, -45.0, EL_LOW, 0.02)
    m_ = shot((60.0, 87.0, 0.0), 300.0, 290, -45.0, EL_LOW, 0.02)
    c = shot((100.0, 450.0, 0.0), 1500.0, 305, -45.0, EL_LOW, 0.02)
    if b < 0.5: return cam_of(a)
    if b < 3.6: return cam_of(mix(a, m_, (b - 0.5) / 3.1))
    if b < 4.6: return cam_of(m_)
    return cam_of(mix(m_, c, (b - 4.6) / 2.8))

def cam_dots(b, xh):
    a = shot((300.0, 0.0, 1780.0), 2600.0, 300, 0.0, EL_HIGH, 0.005)
    c = shot((1800.0, 0.0, 1780.0), 4200.0, 300, 0.0, EL_HIGH, 0.005)
    return cam_of(mix(a, c, b / 8.0))

# =====================================================================
def draw_heat(cx, b, uw):
    tau = min(uw / F['heat'] * 1e6, PERIOD * 1e6 - 1e-6)   # 이 장에서 흐른 실제 시간(µs): 8박 = 한 번 쏘기
    st = fire_state(tau)
    cam = cam_heat(b)
    ms = list(nozzle_static()) + heater_mesh(st['temp'])
    # 떨어져 나간 방울(공) + 꼬리
    if st['drop_y'] is not None:
        ms.append(sphere(R_DROP, 14, 'ink', oid=54).xf(T(0, st['drop_y'] + R_DROP, 0)))
    bg = background(cx.t)
    fr = render(ms, cam, M, bg=bg)
    section_paint(fr, ink_field(st), (-80, 80, -300, 72))
    img = fr.col
    proj = lambda P: cam.proj(np.asarray(P, float))[0]
    if st['drop_y'] is not None:
        tail = min(40.0, (tau - st['pinch']) * 4 + 6)
        yy = np.linspace(st['drop_y'] + 2 * R_DROP, st['drop_y'] + 2 * R_DROP + tail, 18)
        points(fr, np.stack([np.zeros_like(yy), yy, np.full_like(yy, 1.0)], 1), CYAN_HI, 1, depth=False)
    # 히터 빛(뜨거울 때 위아래로 번쩍)
    if st['temp'] > 120:
        p = proj((0, Y_SUB - 1, 0)); k = (st['temp'] - 120) / 180
        for dx in range(-int(HT * ppu(cam) / 2 * 2), int(HT * ppu(cam) / 2 * 2) + 1, 3):
            put(img, p[0] + dx, p[1] + 2 + int(2 * k), (255, 208, 96))
    # 박 강세: 박마다 지금 일하는 곳에 별
    bs = cx.beat_since; kb = int(b + 1e-6) // 2
    if bs < 0.12:
        r = 3 + 50 * bs
        spots = {0: (0, Y_SUB - 1), 1: (0, Y_SUB - 7), 2: (0, st['drop_y'] + 2 * R_DROP if st['drop_y'] is not None else -40), 3: (0, 0)}
        p = proj((spots[kb][0], spots[kb][1], 0)); star(img, p[0], p[1], r, (255, 240, 200) if kb == 0 else YL)
    # 이름표(최대 2개)
    if b < 2:
        p = proj((HT * 0.6, Y_SUB - 0.8, 0)); callout(img, f'히터({2 * HT:.0f}µm)', p[0], p[1], 150, 236)
        p2 = proj((-(R_BOT + R_TOP) / 2 - 2, Y_BAR / 2, 0)); callout(img, f'노즐({2 * R_BOT:.0f}µm)', p2[0], p2[1], 18, 350)
    elif b < 4:
        p = proj((-6, Y_SUB - 4, 0)); callout(img, '수증기 거품', p[0], p[1], 14, 236)
        p2 = proj((-30, 22, 0)); callout(img, '잉크 길', p2[0], p2[1], 18, 350)
    else:
        if st['drop_y'] is not None and st['drop_y'] > -125:
            p2 = proj((R_DROP, st['drop_y'] + R_DROP, 0)); callout(img, f'방울 {DROP_PL:.0f}pL', p2[0], p2[1], 150, 350)
        if b >= 5.5:
            p = proj((-30, 22, 0)); callout(img, '잉크가 다시 참', p[0], p[1], 14, 236)
    thermo(img, st['temp'])
    chip_box(img, f'실제 시간: 한 번 {PERIOD * 1e6:.1f}µs', 8, 212, (58, 68, 102), WH)
    return img, fr

def nozzle_z(k): return (k - 3.5) * PITCH
GK = ["########", "########", "......##", ".....##.", "....##..", "...##...", ".##.....", "##......"]   # 'ㄱ' 8x8(노즐 8개 x 박 8번)
def draw_fly(cx, b, uw):
    tau = uw / F['fly'] * 1e6                       # µs
    xh = V_CARR * tau                                # 캐리지 이동(µm), 1m/s = 1µm/µs
    cam = cam_fly(b)
    ms = []
    ms.append(box(360, 18, 420, 'gold', oid=60).xf(T(xh, GAP + 9, 0)))
    ms.append(box(360, 90, 420, 'si', oid=61).xf(T(xh, GAP + 18 + 45, 0)))
    ms.append(box(1400, 20, 1000, 'paper', oid=62).xf(T(300, -10, 0)))
    bg = background(cx.t)
    fr = render(ms, cam, M, bg=bg)
    img = fr.col
    proj = lambda P: cam.proj(np.asarray(P, float))[0]
    # 노즐 구멍(판 아랫면은 안 보여 앞 모서리에 점으로)
    for k in range(8):
        p = proj((xh, GAP, nozzle_z(k))); rect(img, p[0] - 1, p[1] - 1, p[0] + 2, p[1] + 1, (40, 28, 8))
    nb = int(b + 1e-6)
    for j in range(0, nb + 1):
        tf = j * PERIOD * 1e6
        if tf > tau + 1e-9: continue
        dt = tau - tf
        for k in range(8):
            if GK[k][j] != '#': continue
            x = V_CARR * tf + V_CARR * dt                # 방울은 캐리지 속도도 같이 가짐(옆으로 밀려 떨어짐)
            z = nozzle_z(k)
            y = GAP - V_DROP * dt
            if y > 0:
                P = np.array([[x, y - R_DROP, z]]); rad = max(1, int(round(R_DROP * ppu(cam))))
                pp = proj(P[0])
                for yy in range(1, 5):
                    q = proj((x - V_CARR * yy * 1.5, y + yy * 9, z)); put(img, q[0], q[1], (14, 116, 166))
                dm = disc_mask(480, 270, pp[0], pp[1], rad); img[dm] = CYAN
                img[disc_mask(480, 270, pp[0] - rad * 0.3, pp[1] - rad * 0.3, max(0.6, rad * 0.35))] = CYAN_HI
            else:
                xl = V_CARR * tf + V_CARR * FLIGHT_US
                age = dt - FLIGHT_US
                rr = 14 + 3 * ease(age / 8)
                pp = proj((xl, 0.5, z)); rx = max(1.5, rr * ppu(cam)); ry = max(1.0, rx * math.sin(math.radians(EL_LOW)) * 1.4)
                yy_, xx_ = np.mgrid[0:480, 0:270]
                el_ = ((xx_ - pp[0]) / rx) ** 2 + ((yy_ - pp[1]) / ry) ** 2
                img[el_ <= 1] = (0, 120, 190); img[el_ <= 0.55] = CYAN
                if age < 3.0:
                    pp = proj((xl, 1, z)); star(img, pp[0], pp[1], 3 + age * 3, YL)
    bs = cx.beat_since
    if bs < 0.12 and nb < 8:
        for k in range(8):
            if GK[k][nb] == '#':
                p = proj((xh, GAP - 4, nozzle_z(k))); star(img, p[0], p[1], 3 + 40 * bs)
    # 이름표
    p = proj((xh - 120, GAP + 9, -210)); callout(img, '노즐판(금 도금)', p[0], p[1], 14, 222)
    if b >= 3.6:
        p2 = proj((300 + 500, 0, 500)); callout(img, '종이', p2[0], p2[1], 190, 350)
    # 1mm 자(높이 표시)
    if b >= 2:
        a1 = proj((xh + 260, GAP, -210)); a2 = proj((xh + 260, 0, -210))
        line2(img, a1[0], a1[1], a2[0], a2[1], YL); rect(img, a1[0] - 3, a1[1], a1[0] + 4, a1[1] + 1, YL); rect(img, a2[0] - 3, a2[1], a2[0] + 4, a2[1] + 1, YL)
        chip_box(img, f'{GAP / 1000:.0f}mm', int(a1[0]) + 6, int((a1[1] + a2[1]) / 2) - 6, YL, INKC)
    return img, fr

X_LET = 0.0; Z_LET = 0.0          # 글자 왼쪽 위 칸(µm)
def draw_dots(cx, b, uw):
    tau = uw / F['dots'] * 1e6                       # µs
    g = glyph(); Hn, Wn = g.shape
    xh = -1500.0 + V_CARR * tau                      # 노즐 줄 x(µm)
    cam = cam_dots(b, xh)
    zc = Z_LET + (Hn - 1) * PITCH / 2
    ms = [box(9000, 20, 6000, 'paper', oid=70).xf(T(1800, -10, zc))]
    ms.append(box(300, 700, Hn * PITCH + 900, 'si', oid=71).xf(T(xh - 60, GAP + 20 + 350, zc)))
    ms.append(box(300, 20, Hn * PITCH + 900, 'gold', oid=72).xf(T(xh - 60, GAP + 10, zc)))
    ms.append(box(2600, 2200, Hn * PITCH + 2400, 'black', oid=73).xf(T(xh - 60, GAP + 720 + 1100, zc - 300)))   # 카트리지 몸통(일부)
    bg = background(cx.t)
    fr = render(ms, cam, M, bg=bg)
    img = fr.col
    proj = lambda P: cam.proj(np.asarray(P, float))[0]
    # 내려앉은 점: 칸 x + 비행 중 옆 밀림(캐리지 1m/s x 100µs = 100µm)
    jj, ii = np.nonzero(g)
    xcell = X_LET + ii * DOT_X
    t_fire = (xcell + 1500.0) / V_CARR               # 그 칸 위를 노즐이 지날 때(µs)
    land = t_fire + FLIGHT_US <= tau
    if land.any():
        P = np.stack([xcell[land] + V_CARR * FLIGHT_US, np.full(land.sum(), 1.0), Z_LET + jj[land] * PITCH], 1)
        sz = 2 if ppu(cam) * DOT_X > 0.12 else 1
        par = ((ii[land] + jj[land]) % 2) == 0          # 점 하나하나가 보이게 한 칸씩 밝기 번갈아
        points(fr, P[par], CYAN, 2, depth=False); points(fr, P[~par], (14, 116, 166), 2, depth=False)
        fresh = land & (tau - t_fire - FLIGHT_US < 600)
        if fresh.any():
            P2 = np.stack([xcell[fresh] + V_CARR * FLIGHT_US, np.full(fresh.sum(), 1.2), Z_LET + jj[fresh] * PITCH], 1)
            points(fr, P2, CYAN_HI, 1, depth=True)
    fly = (t_fire <= tau) & ~land
    if fly.any():
        dt = tau - t_fire[fly]
        for q in np.linspace(0, 1, 6):
            yy = GAP - V_DROP * dt - q * 60
            P = np.stack([xcell[fly] + V_CARR * dt, np.maximum(yy, 1), Z_LET + jj[fly] * PITCH], 1)
            points(fr, P, CYAN_HI if q < 0.3 else CYAN, 1, depth=False)
    # 박 강세: 노즐 줄 끝에 별 + 방금 찍힌 열 반짝
    bs = cx.beat_since
    if bs < 0.12:
        p = proj((xh, GAP, Z_LET + Hn * PITCH + 200)); star(img, p[0], p[1], 3 + 50 * bs)
        p = proj((xh + V_CARR * FLIGHT_US, 0, Z_LET + Hn * PITCH + 120)); star(img, p[0], p[1], 2 + 40 * bs, (255, 255, 255))
    p = proj((xh - 60, GAP + 10, Z_LET + Hn * PITCH + 450)); callout(img, f'노즐 {Hn}개 한 줄', p[0], p[1], 150, 222)
    if b >= 2:
        q = proj((X_LET + 20 * DOT_X, 0, Z_LET + 40 * PITCH))
        callout(img, f'점 간격 {PITCH:.0f}µm', q[0], q[1], 14, 350)
    if b >= 4:
        n_now = int(land.sum())
        chip_box(img, f'{n_now:,}방울', 200, 330, OR, WH)
    return img, fr

def draw3(cx):
    sid = cx.seg['id']; b = cx.u / cx.beat
    uw = u_warp(cx)
    proj = None
    if sid in ('real', 'end'):
        tau = cx.u
        cam = cam_macro(cx, sid, b, 0.0)
        fr, cxp = draw_macro(cx, tau, cam, cx.t)
        img = fr.col; proj = lambda P: cam.proj(np.asarray(P, float))[0]
        # 노즐 아래 잉크 안개(빠르게 지나가는 줄)
        v = carriage_v(tau)
        hx_ = cxp - 24; streak = np.clip(abs(v) / 1000, 0, 1)
        for kk in range(8):
            xx = hx_ - np.sign(v) * kk * 6 * streak
            p = proj((xx, YP + 0.5, ZP)); put(img, p[0], p[1], CYAN if kk < 3 else (14, 90, 130))
        # 박 강세: 종이가 한 칸 나가는 순간 앞끝에 별, 캐리지 돌아서는 끝에 별
        bs = cx.beat_since
        if bs < 0.12:
            r = 3 + 50 * bs
            p = proj((cxp, 60, ZP)); star(img, p[0], p[1], r)
            rows_done, f_, d_, ztop = page_state(tau)
            p2 = proj((0, YP, ztop)); star(img, p2[0], p2[1], r - 1, (255, 255, 255))
        if sid == 'end' and 2 <= b < 6:
            p = proj((cxp - 24, YP + 60, ZP)); callout(img, '노즐 머리(카트리지)', p[0], p[1], 14, 222)
    elif sid == 'carr':
        tau = uw / F['carr']
        cxp = carriage_x(tau)
        cam = cam_macro(cx, sid, b, cxp)
        fr, cxp = draw_macro(cx, tau, cam, cx.t)
        img = fr.col; proj = lambda P: cam.proj(np.asarray(P, float))[0]
        # 도르래 회전 화살표(살아 있는 계기: 회전수)
        c0 = proj((X_MOT, Y_BELT, Z_BELT + 6)); R0 = R_PUL * ppu(cam) * 1.6
        th = belt_travel(tau) / R_PUL
        pts = [(c0[0] + R0 * math.cos(-th + q), c0[1] + R0 * math.sin(-th + q)) for q in np.linspace(0, 1.8, 14)]
        for k in range(len(pts) - 1): line2(img, *pts[k], *pts[k + 1], YL)
        arrow2(img, *pts[-2], *pts[-1], YL, 4)
        v_now = abs(carriage_v(tau)) / 1000                      # 실제 속도(m/s)
        rpm = abs(carriage_v(tau)) / (2 * math.pi * R_PUL) * 60
        chip_box(img, f'도르래 {rpm:,.0f}rpm', 168, 330, (18, 40, 36), (190, 255, 160))
        # 엔코더: 박마다 읽개에서 빛
        pe = proj((cxp, Y_ENC, Z_ENC + 8))
        bs = cx.beat_since
        if bs < 0.12:
            star(img, pe[0], pe[1], 3 + 50 * bs, (44, 232, 245))
            pb = proj((cxp, Y_BELT - R_PUL, Z_BELT + 8)); star(img, pb[0], pb[1], 2 + 40 * bs)
        if b < 4.5:
            pm = proj((X_MOT, Y_BELT + 13, Z_BELT - 26)); callout(img, 'DC 모터', pm[0], pm[1], 170, 222)
            pbelt = proj((X_MOT - 60, Y_BELT + R_PUL, Z_BELT)); callout(img, '타이밍 벨트', pbelt[0], pbelt[1], 14, 350)
        else:
            callout(img, '눈금 띠(엔코더)', pe[0], pe[1], 14, 222)
            chip_box(img, f'지금 초속 {v_now:.2f}m', 160, 350, OR, WH)
    elif sid == 'heat':
        img, fr = draw_heat(cx, b, uw)
    elif sid == 'fly':
        img, fr = draw_fly(cx, b, uw)
    else:
        img, fr = draw_dots(cx, b, uw)
    if sid in PAIN and b >= 1:
        chip_box(img, PAIN[sid], 135, 386, (60, 18, 24), (255, 200, 200), center=True)
    bg = background(cx.t)
    img[:150] = bg[:150]; img[404:] = bg[404:]
    img[150:151] = (58, 68, 102); img[403:404] = (58, 68, 102)
    hud(img, cx); banner(img, cx)
    if sid in ('real', 'end'): end_sign(img, 0.35)
    return img
