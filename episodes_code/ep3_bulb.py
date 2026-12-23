"""전구 편(2세대, 3D 도트): 백열전구 vs LED 전구. 단위 1 = 1mm (렌더 때 U=0.01배).
실제 비율(근사):
  A60(A19) 백열전구: 유리구 지름 60mm, 전체 높이 약 106mm, E26/E27 베이스(나사 지름 약 27mm, 높이 약 24mm, 나사 간격 3.6mm)
  60W 필라멘트: 텅스텐 이중 코일, 펴면 약 580mm · 지름 0.046mm (120V 기준), 감긴 길이 약 2cm, 온도 약 2,780K(≈2,500℃)
  안쪽: 유리 스템(플레어·프레스), 도입선 2개, 유리 막대 + 몰리브덴 지지선 2개, 아르곤(+질소) 약 0.7기압
  A60 LED 전구: 같은 지름 60mm, 높이 약 110mm, 위 반은 젖빛 덮개, 아래는 방열 몸통, 둥근 알루미늄 기판(지름 약 50mm) 위 2835 칩 12개, 몸통 속 구동 회로
비트: beats/s-bulb 72bpm 10마디(박 0.833초, 원래 84bpm을 느리게), 킥 없는 잔잔한 곡. CYCLE_BEATS=2: 60Hz 교류 한 주기 = 2박(반 주기 = 1박, 박마다 전류 방향 반전).
느린 화면: 2박(1.6667초) / (1/60초) = 100배 → '1/100 속도'(dp_core가 자동 계산)."""
import numpy as np, math, sys, os, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import *
from PIL import Image, ImageDraw, ImageFont

ENGINE3 = True
SCENE_Y = 120
REAL_PERIOD = 1 / 60
CYCLE_BEATS = 2
LOOP_MODE = 'cycle'
NEXT_TEXT = '다음 원리: 볼펜 딸깍의 비밀'
FPS = 30

TC = {'glass': (70, 110, 170), 'gas': (104, 56, 108), 'fil': (200, 90, 40), 'base': (160, 120, 30),
      'heat': (200, 60, 40), 'glow': (200, 140, 20), 'coil': (190, 90, 30), 'led': (30, 100, 200),
      'pn': (40, 120, 190), 'phos': (190, 150, 20), 'cmp': (60, 140, 70)}
SEGMENTS = [
    dict(id='real', bars=1, label='실제 속도', sub='60W 백열전구 절개도 · 60Hz',
         caps=[(0, '전구 전기의', '95%가 열!', 'Under 5% of the power becomes light'),
               (2, '필라멘트는', '약 2,500℃', 'Filament ~2,780 K (~2,500 °C)')]),
    dict(id='parts', bars=1, label='구조', sub='A60 전구 · 지름 60mm · 실제 비율',
         caps=[(0, '유리구 속은', '아르곤 가스', 'Glass bulb filled with argon'),
               (2, '텅스텐 필라멘트를', '가는 철사가 잡음', 'Tungsten coil held by wires')],
         tags=[(0, 1, '유리구|GLASS BULB', TC['glass']), (1, 2, '아르곤 가스|ARGON FILL', TC['gas']),
               (2, 3, '필라멘트|FILAMENT', TC['fil']), (3, 4, '베이스|E26 BASE', TC['base'])]),
    dict(id='flow', bars=2, sub='60Hz 교류를 느리게 · 한 박 = 반 주기',
         caps=[(0, '전자가 텅스텐', '원자에 부딪힌다', 'Electrons crash into atoms'),
               (3, '원자가 떨린다', '그 떨림이 곧 열', 'Shaking atoms = heat'),
               (6, '빛은 작은 조각,', '대부분 적외선', 'Mostly infrared, a sliver of light')],
         tags=[(0, 3, '전기 저항|RESISTANCE', TC['heat']), (3, 6, '원자 진동 = 열|HEAT', TC['heat']),
               (6, 8, '열복사|THERMAL RADIATION', TC['glow'])]),
    dict(id='coil', bars=1, label='이중 코일', sub='60W(120V) 기준 · 철사 지름 0.046mm',
         caps=[(0, '펴면 58cm 철사', '약 2cm로 감김', '580 mm of wire in ~2 cm'),
               (2, '감아 두면 열이', '덜 새서 더 밝다', 'Coils lose less heat')],
         tags=[(0, 4, '이중 코일|COILED COIL', TC['coil'])]),
    dict(id='gas', bars=1, label='아르곤 가스', sub='약 0.7기압 · 텅스텐 원자 확대',
         caps=[(0, '텅스텐이 조금씩', '날아가 얇아진다', 'Tungsten slowly boils off'),
               (2, '아르곤이 되밀어', '수명을 늘린다', 'Argon pushes it back')],
         tags=[(0, 2, '증발|EVAPORATION', TC['heat']), (2, 4, '아르곤 충돌|ARGON', TC['gas'])]),
    dict(id='led', bars=2, label='반전! LED', sub='LED 전구 절개도 · 같은 A60 크기',
         caps=[(0, '반전! LED는', '달구지 않는다', 'Twist: LEDs heat nothing to glow'),
               (3, '전자가 구멍에', '빠지며 빛 한 알', 'Electron drops into hole: photon'),
               (6, '파란 빛 + 노란', '형광체 = 흰빛', 'Blue chip + yellow phosphor')],
         tags=[(0, 3, 'LED 칩|LED CHIPS', TC['led']), (3, 6, 'p-n 접합|P-N JUNCTION', TC['pn']),
               (6, 8, '형광체|PHOSPHOR', TC['phos'])]),
    dict(id='cmp', bars=1, label='같은 밝기', sub='800lm 기준 · 미국 에너지부',
         caps=[(0, '같은 밝기에', '전기 75% 덜', 'At least 75% less energy'),
               (2, '백열전구는 난로,', 'LED는 빛 공장', 'One is a heater, one makes light')],
),
    dict(id='end', bars=1, label='원리 #26', sub='전기 속 · 비트 머신'),
]
# 소리 성격: 교류 '웅'(buzz) + 유리 '팅'(tick) — 부품 분해 '딸깍', 코일 '휙', 아르곤 '쉭', LED '틱틱'
SFX = {
    'real': [(0.0, 'buzz', 0.7), (0.0, 'tick', 0.7), (0.5, 'buzz', 0.6), (0.5, 'tick', 0.55)],
    'parts': [(0.0, 'click', 0.9), (0.0, 'tick', 0.4), (0.5, 'click', 0.9), (0.5, 'tick', 0.4)],
    'flow': [(0.0, 'buzz', 0.85), (0.0, 'tick', 0.45), (0.5, 'buzz', 0.75), (0.5, 'tick', 0.45)],
    'coil': [(0.0, 'whoosh', 0.8), (0.0, 'click', 0.6), (0.5, 'whoosh', 0.8), (0.5, 'click', 0.6)],
    'gas': [(0.0, 'hiss', 0.55), (0.0, 'tick', 0.8), (0.5, 'hiss', 0.45), (0.5, 'tick', 0.8)],
    'led': [(0.0, 'tick', 1.0), (0.0, 'click', 0.5), (0.25, 'tick', 0.35), (0.5, 'tick', 1.0), (0.5, 'click', 0.5), (0.75, 'tick', 0.35)],
    'cmp': [(0.0, 'clunk', 0.5), (0.0, 'click', 0.6), (0.5, 'click', 0.7)],
    'end': [(0.0, 'click', 0.5), (0.5, 'click', 0.5), (0.0, 'buzz', 0.3)],
}

# =====================================================================
# 재료
# =====================================================================
M = dict(MATS)
M.update({
    'glass':  ramp('0e1326', '141b34', '161d38', '1a2442', '1e2748', '262b44'),   # 맑은 유리(안쪽 면, 어둡게 비침)
    'glassd': ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),   # 유리 스템
    'base':   ramp('3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'e8eef6', 'ffffff'),   # 알루미늄 베이스
    'basec':  ramp('5a3a3a', '733e39', 'b86f50', 'e4a672', 'ead4aa', 'ffffff'),   # 베이스 단면
    'vitr':   ramp('08080c', '101016', '181425', '262b44', '3a4466', '5a6988'),   # 검은 유리 절연
    'porc':   ramp('2a2e40', '4e5468', '8b9bb4', 'c0cbdc', 'e8eef6', 'ffffff'),   # 사기 소켓
    'porcc':  ramp('3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'e8eef6', 'ffffff'),
    'dome':   ramp('5a6988', '8b9bb4', 'c0cbdc', 'c0cbdc', 'e8eef6', 'ffffff'),   # LED 젖빛 덮개(안쪽)
    'sink':   ramp('262b44', '5a6988', '8b9bb4', 'c0cbdc', 'e8eef6', 'ffffff'),   # 방열 몸통(흰 플라스틱)
    'sinkc':  ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),   # 몸통 단면/안쪽
    'pcb':    ramp('3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'e8eef6', 'ffffff'),   # 알루미늄 기판(흰 코팅)
    'chip':   ramp('8b9bb4', 'c0cbdc', 'e8eef6', 'f2e4c8', 'fff4b0', 'ffffff'),   # 2835 패키지
    'phos':   ramp('a8780e', 'e0aa1c', 'feae34', 'fee761', 'fff4b0', 'ffffff'),   # 노란 형광체
    'drv':    ramp('0a2010', '193c3e', '265c42', '3e8948', '63c74d', 'a8f0a0'),   # 구동 회로 기판
    'cap':    ramp('0a1636', '122a62', '1a4496', '2a66c4', '4e92e6', 'b4dcff'),
    'desk':   ramp('1a120e', '2c1e18', '3e2731', '5a3a3a', '733e39', '8b5a4a'),
    'wallb':  ramp('10152c', '161d3a', '1e2748', '28335a', '384676', '4b5c94'),
})
M['_shiny'] = set(MATS['_shiny']) | {'base', 'porc', 'sink'}
BG = hx('070a16')
U = 0.01
SCL = Sc(U)
LIGHTA = np.array([-0.5, 0.75, 0.6]); LIGHTA = LIGHTA / np.linalg.norm(LIGHTA)

# =====================================================================
# 치수(mm)
# =====================================================================
R_G, YC_G, H_TOT = 30.0, 76.0, 106.0       # 유리구 반지름·중심 높이, 전체 높이
BASE_TOP = 24.0
THREAD_P = 3.6
LEADS = [(-9.0, 74.0), (9.0, 74.0)]       # 도입선 끝(필라멘트 양 끝)
ROD_TOP = 66.0
SUPP = [(-4.5, 78.8), (4.5, 78.8)]        # 지지선 끝
FIL_TOP = 80.0
SOCK_Y0, SOCK_Y1 = -16.0, 9.0             # 사기 소켓

def gprof():
    """A60 유리구 옆모습(r, y). 목 → 어깨 → 지름 60mm 구."""
    p = [(13.6, BASE_TOP - 1), (13.9, 28), (14.6, 33), (16.2, 39), (18.8, 45), (22.2, 51), (25.4, 57), (27.8, 63)]
    for y in np.linspace(66, YC_G + R_G, 12):
        r = math.sqrt(max(0.0, R_G ** 2 - (y - YC_G) ** 2))
        p.append((max(r, 0.0), float(y)))
    p[-1] = (0.0, YC_G + R_G)
    return p

def filament_path(n=60):
    s = np.linspace(0, 1, n)
    x = -9 + 18 * s; y = 74 + 6 * np.sin(np.pi * s)
    return np.stack([x, y, np.zeros(n)], 1)

def bx(x0, x1, y0, y1, z0, z1, mat, **kw):
    return box(x1 - x0, y1 - y0, z1 - z0, mat, **kw).xf(T((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))

def thread_pat(Pw):
    y = Pw[:, 1] / U
    s = ((y - 2.0) / THREAD_P) % 1.0
    return np.where(s < 0.32, -2, np.where(s < 0.5, -1, 0))

def wall_pat(Pw):
    x = Pw[:, 0] / U; y = Pw[:, 1] / U
    g = (np.abs(((x / 40) + 0.5) % 1 - 0.5) < 0.03) | (np.abs(((y / 40) + 0.5) % 1 - 0.5) < 0.03)
    return np.where(g, -2, -1)

def desk_pat(Pw):
    z = Pw[:, 2] / U; x = Pw[:, 0] / U
    g = (np.abs(((z / 22) + 0.5) % 1 - 0.5) < 0.05) & (np.sin(x * 0.05 + np.floor(z / 22) * 2.7) > -0.2)
    return np.where(g, -2, -1)

def sink_pat(Pw):
    y = Pw[:, 1] / U
    return np.where(((y - 26) % 4.0) < 1.0, -1, 0)

# =====================================================================
# 정적 모양
# =====================================================================
_ST = {}
def base_meshes(psi, x0=0.0):
    """E26 베이스(나사산) + 검은 유리 + 꼭지 접점. 앞쪽 반을 잘라 단면."""
    n = (math.sin(psi), 0.0, math.cos(psi)); clip = [(n, x0 * U * n[0])]
    ms = []
    prof = [(0.0, 3.0), (10.5, 3.0), (12.2, 4.0), (13.5, 6.0), (13.5, BASE_TOP - 2), (14.0, BASE_TOP - 1), (14.0, BASE_TOP), (0.0, BASE_TOP)]
    ms.append(lathe(prof, 28, 'base', pattern=thread_pat, clip=clip, cap='basec', oid=20))
    ms.append(lathe([(0.0, 0.8), (6.0, 0.8), (9.5, 2.0), (10.6, 3.2), (0.0, 3.2)], 20, 'vitr', oid=22))
    ms.append(lathe([(0.0, -0.6), (2.6, -0.4), (3.2, 0.4), (3.0, 1.2), (0.0, 1.2)], 12, 'brass', oid=21))
    return ms

def inc_meshes(psi):
    """백열전구(유리 앞 반 없음): 유리구, 스템, 유리 막대, 베이스."""
    key = ('inc', round(psi, 3))
    if key in _ST: return _ST[key]
    ms = []
    ms.append(lathe(gprof(), 32, 'glass', a0=psi, a1=psi + math.pi, close=False, oid=10, outline=True))
    # 유리 스템: 플레어(아래가 벌어진 관) + 프레스(납작) + 배기관 + 막대 + 구슬
    ms.append(lathe([(7.5, BASE_TOP - 1), (6.0, 27), (4.2, 31), (3.6, 36), (0.0, 36.5)], 16, 'glassd', oid=30))
    ms.append(bx(-5.0, 5.0, 36.0, 46.0, -1.6, 1.6, 'glassd', oid=31))
    ms.append(cyl(1.1, ROD_TOP - 46.0, 8, 'glassd', y0=46.0, oid=32))
    ms.append(sphere(1.9, 10, 'glassd', oid=33).xf(T(0, ROD_TOP, 0)))
    ms += base_meshes(psi)
    _ST[key] = ms
    return ms

def led_meshes(psi):
    key = ('led', round(psi, 3))
    if key in _ST: return _ST[key]
    n = (math.sin(psi), 0.0, math.cos(psi)); clip = [(n, 0.0)]
    ms = []
    # 방열 몸통(흰 플라스틱, 홈 무늬) — 잘라서 속(구동 회로) 보이게
    sp = [(0.0, BASE_TOP - 1), (14.2, BASE_TOP - 1), (15.0, 28), (17.5, 34), (21.5, 41), (25.5, 48), (28.5, 54), (29.6, 57), (29.6, 59), (0.0, 59)]
    ms.append(lathe(sp, 32, 'sink', pattern=sink_pat, clip=clip, cap='sinkc', oid=120))
    # 젖빛 덮개(뒤 반): 위가 둥근 반타원
    dp = []
    for a in np.linspace(0, math.pi / 2, 12):
        dp.append((29.4 * math.cos(a), 58.0 + 52.0 * math.sin(a)))
    dp[-1] = (0.0, 110.0)
    ms.append(lathe(dp, 32, 'dome', a0=psi, a1=psi + math.pi, close=False, oid=110))
    # 알루미늄 기판(지름 50mm, 두께 1.6mm)
    ms.append(cyl(25.0, 1.6, 28, 'pcb', y0=59.0, oid=130))
    # 2835 LED 칩: 바깥 원 9개 + 안 원 3개 (2.8 x 3.5 x 0.8mm)
    for i, (r, k, off) in enumerate([(19.0, 9, 0.0), (8.5, 3, 0.5)]):
        for j in range(k):
            a = (j + off) * 2 * math.pi / k
            px, pz = r * math.cos(a), r * math.sin(a)
            ms.append(box(3.5, 0.8, 2.8, 'chip', oid=140).xf(chain(T(px, 61.0, pz), Ry(-a))))
            ms.append(box(2.6, 0.12, 2.0, 'phos', emit=True, outline=False, oid=141).xf(chain(T(px, 61.45, pz), Ry(-a))))
    # 구동 회로: 세로 기판 + 전해 콘덴서 + 코일
    ms.append(bx(-1.0, 1.0, 26.0, 56.0, -9.0, 9.0, 'drv', oid=150))
    ms.append(cyl(3.2, 12.0, 12, 'cap', y0=38.0, oid=151).xf(T(4.4, 0, -2.0)))
    ms.append(cyl(2.4, 4.0, 10, 'copper', oid=152).xf(chain(T(-4.0, 48.0, 2.0), Rz(math.pi / 2))))
    ms += base_meshes(psi)
    _ST[key] = ms
    return ms

def room_meshes():
    if 'room' in _ST: return _ST['room']
    ms = [bx(-700, 700, SOCK_Y0 - 30, SOCK_Y0, -130, 300, 'desk', pattern=desk_pat, outline=False, oid=900),
          bx(-700, 700, SOCK_Y0 - 30, 700, -150, -130, 'wallb', pattern=wall_pat, outline=False, oid=901)]
    _ST['room'] = ms
    return ms

def socket_meshes(x0=0.0):
    """사기 소켓(전구가 나사 반쯤 들어감) + 아래 받침."""
    key = ('sock', x0)
    if key in _ST: return _ST[key]
    ms = [lathe([(0.0, SOCK_Y0), (24.0, SOCK_Y0), (24.0, SOCK_Y0 + 6), (19.0, SOCK_Y0 + 9), (18.0, SOCK_Y1 - 2), (16.0, SOCK_Y1), (14.4, SOCK_Y1), (0.0, SOCK_Y1)],
                24, 'porc', oid=40).xf(T(x0, 0, 0))]
    ms.append(tube(18.6, 17.6, 2.0, 24, 'brass', y0=SOCK_Y1 - 9, oid=41).xf(T(x0, 0, 0)))
    _ST[key] = ms
    return ms

# =====================================================================
# 카메라
# =====================================================================
def oshot(target, yaw, elev, ppm, sx=135, sy=240):
    """target(mm)이 화면 (sx, sy)에 오도록. ppm = 1mm당 칸 수."""
    y, e = math.radians(yaw), math.radians(elev)
    dv = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    half = 240.0 / (ppm * 100.0)
    fov = 2 * math.degrees(math.atan(half / 40.0))
    f = -dv; r = np.cross(f, (0.0, 1.0, 0.0)); r /= np.linalg.norm(r); up = np.cross(r, f)
    ppu = ppm * 100.0
    tg = np.asarray(target, float) * U + up * (sy - 240) / ppu - r * (sx - 135) / ppu
    return (tuple(tg + dv * 40.0), tuple(tg), fov)
EL = 14.4775
def camof(sh): return Cam(sh[0], sh[1], fov=sh[2])
def rend(ms, cam, light=LIGHTA): return render([m.xf(SCL) for m in ms], cam, M, bg=BG, light=light)
def P2(cam, p):
    s, _ = cam.proj(np.asarray(p, float) * U); return float(s[0]), float(s[1])
def pts(fr, P, col, size=1, depth=True): points(fr, np.asarray(P, float) * U, col, size, depth)

# =====================================================================
# 2D 도구
# =====================================================================
FONTDIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts')
_PF = {}
def pf(size=11, bold=True):
    k = (size, bold)
    if k not in _PF:
        fn = ('Galmuri11-Bold.ttf' if bold else 'Galmuri11.ttf') if size % 11 == 0 else 'Galmuri9.ttf'
        _PF[k] = ImageFont.truetype(os.path.join(FONTDIR, fn), size)
    return _PF[k]
_GM = {}
def glyphs(s, size=11, bold=True):
    """도트 글자 픽셀. 11px 굵은 글꼴은 5가 6처럼 보여서 숫자만 보통 글꼴을 한 칸 겹쳐 굵게."""
    key = (s, size, bold)
    if key in _GM: return _GM[key]
    im = Image.new('L', (len(s) * (size + 2) + 12, size + 8), 0); d = ImageDraw.Draw(im); d.fontmode = '1'
    x = 2
    runs = re.findall(r'\d+|\D+', s) if (bold and size == 11) else [s]
    for r in runs:
        dig = bold and size == 11 and r[0].isdigit()
        f = pf(size, False) if dig else pf(size, bold)
        for k in range(2 if dig else 1): d.text((x + k, 1), r, font=f, fill=255)
        x += d.textlength(r, font=f) + (1 if dig else 0)
    a = np.asarray(im) > 127; ys, xs = np.nonzero(a)
    if len(xs): ys = ys - ys.min(); xs = xs - xs.min()
    _GM[key] = (ys, xs); return ys, xs

def ptext(img, s, x, y, col, box_=True, center=True, border=None, size=11, bold=True):
    ys, xs = glyphs(s, size, bold)
    if len(xs) == 0: return 0
    w = xs.max() + 1; h = ys.max() + 1
    x = int(round(x - (w / 2 if center else 0))); y = int(round(y))
    H, W = img.shape[:2]
    x = int(min(max(x, 6), W - w - 6)); y = int(min(max(y, 5), H - h - 5))
    col = np.asarray(col, float)
    if box_:
        bc = col * 0.6 if border is None else np.asarray(border, float)
        img[y - 4:y + h + 4, x - 5:x + w + 5] = INK
        img[y - 3:y + h + 3, x - 4:x + w + 4] = bc
        img[y - 2:y + h + 2, x - 3:x + w + 3] = hx('0e1222')
    else:
        for (oy, ox) in ((1, 0), (0, 1), (1, 1), (-1, 0), (0, -1)):
            Y = ys + y + oy; X = xs + x + ox; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W); img[Y[ok], X[ok]] = INK
    Y = ys + y; X = xs + x; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W)
    img[Y[ok], X[ok]] = col
    return w

def callout(img, s, tx, ty, px, py, col):
    n = int(max(abs(px - tx), abs(py - ty))) + 1
    for o in ((1, 0), (0, 1), (0, 0)):
        c_ = INK if o != (0, 0) else np.asarray(col, float)
        for i in range(n + 1):
            k = i / max(n, 1); x = int(round(tx + (px - tx) * k)) + o[0]; y = int(round(ty + (py - ty) * k)) + o[1]
            if 0 <= x < img.shape[1] and 0 <= y < img.shape[0]: img[y, x] = c_
    px, py = int(px), int(py)
    img[max(0, py - 2):py + 3, max(0, px - 2):px + 3] = INK
    img[max(0, py - 1):py + 2, max(0, px - 1):px + 2] = col
    ptext(img, s, tx, ty - 7, col)

def star(img, x, y, r, col=None):
    col = hx('fee761') if col is None else col
    H, W = img.shape[:2]; x = int(round(x)); y = int(round(y)); r = int(round(r))
    def Pp(xx, yy, c_):
        if 0 <= xx < W and 0 <= yy < H: img[yy, xx] = c_
    for c_, g in ((INK, 1), (col, 0)):
        for k in range(-r - g, r + g + 1):
            for t in range(-g, g + 1):
                Pp(x + k, y + t, c_); Pp(x + t, y + k, c_)
        rd = max(1, r // 2)
        for k in range(-rd - g, rd + g + 1):
            Pp(x + k, y + k, c_); Pp(x + k, y - k, c_)
    Pp(x, y, WHT)

def ring(img, x, y, r, col, dash=0, a0=0.0, a1=2 * math.pi, thick=1, mask=None):
    H, W = img.shape[:2]
    n = max(8, int(abs(a1 - a0) * r * 1.5))
    for i in range(n + 1):
        if dash and (i // dash) % 2: continue
        a = a0 + (a1 - a0) * i / n
        for tk in range(thick):
            xx = int(round(x + (r + tk) * math.cos(a))); yy = int(round(y + (r + tk) * math.sin(a)))
            if 0 <= xx < W and 0 <= yy < H and (mask is None or mask[yy, xx]): img[yy, xx] = col

def disc(img, x, y, r, col, rim=None, hl=None):
    H, W = img.shape[:2]
    x0, x1 = int(x - r - 2), int(x + r + 3); y0, y1 = int(y - r - 2), int(y + r + 3)
    x0, y0 = max(0, x0), max(0, y0); x1, y1 = min(W, x1), min(H, y1)
    if x1 <= x0 or y1 <= y0: return
    yy, xx = np.mgrid[y0:y1, x0:x1]; d = np.hypot(xx - x, yy - y)
    sub = img[y0:y1, x0:x1]
    sub[d <= r + 0.9] = INK if rim is None else rim
    sub[d <= r - 0.2] = col
    if hl is not None: sub[(np.hypot(xx - (x - r * 0.35), yy - (y - r * 0.35)) < r * 0.42) & (d <= r - 0.2)] = hl

def panel(img, x0, y0, x1, y1, border=None):
    border = hx('3a4466') if border is None else border
    img[y0 - 2:y1 + 2, x0 - 2:x1 + 2] = INK
    img[y0 - 1:y1 + 1, x0 - 1:x1 + 1] = border
    img[y0:y1, x0:x1] = hx('0e1222')

def wavy(img, x0, y0, x1, y1, ph, col, amp=2.0, waves=3):
    n = int(max(abs(x1 - x0), abs(y1 - y0))) + 2
    L = math.hypot(x1 - x0, y1 - y0) + 1e-6; nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    for i in range(n):
        k = i / (n - 1); w = amp * math.sin(2 * math.pi * (waves * k - ph))
        x = x0 + (x1 - x0) * k + nx * w; y = y0 + (y1 - y0) * k + ny * w
        for (dx, dy, c_) in ((1, 1, INK), (0, 0, col)):
            xx, yy = int(round(x)) + dx, int(round(y)) + dy
            if 0 <= xx < img.shape[1] and 0 <= yy < img.shape[0]: img[yy, xx] = c_

def outline_obj(img, fr, oids, col):
    m = np.isin(fr.oid, oids)
    e = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
    img[e] = col
    e2 = np.roll(e, 1, 0) | np.roll(e, 1, 1)
    img[e2 & ~m] = INK

def accent(cx): return math.exp(-cx.beat_since / 0.09)
def wb(cx): return (cx.cyc + cx.ph) * CYCLE_BEATS          # 구간 안 박(박 몰아치기 반영)
def seg_bi(cx): return int(round((cx.u - cx.beat_since) / cx.beat))
def is_loop(cx): return cx.fi / FPS >= cx.ep.dur - cx.beat - 1e-6
def eo(f, p=2.2):
    f = min(1.0, max(0.0, f)); return 1 - (1 - f) ** p

YEL, ORG, RED, CYA, PUR = hx('fee761'), hx('f77622'), hx('e43b44'), hx('2ce8f5'), hx('b55088')
HOT = [hx('fffbe0'), hx('fff4b0'), hx('fee761'), hx('feae34'), hx('f77622'), hx('be4a2f')]

# =====================================================================
# 필라멘트·전선·빛
# =====================================================================
def wires(fr, dy=0.0, lit=True):
    """도입선(구리 빛 니켈), 지지선(몰리브덴), 필라멘트(빛남). dy = 분해 때 위아래 이동."""
    cam = fr.cam
    for s, (x, y) in zip((-1, 1), LEADS):
        P = [(s * 3.0, 44.0 + dy, 0.0), (s * 5.0, 58.0 + dy, 0.0), (x, y + dy, 0.0)]
        for a, b in zip(P[:-1], P[1:]):
            line3(fr, np.asarray(a) * U, np.asarray(b) * U, hx('8b5a4a'))
            line3(fr, (np.asarray(a) + (0.5, 0, 0)) * U, (np.asarray(b) + (0.5, 0, 0)) * U, hx('c28569'))
    for (x, y) in SUPP:
        line3(fr, np.array([0, ROD_TOP + dy, 0]) * U, np.array([x, y + dy, 0]) * U, hx('8b9bb4'))
    F = filament_path(90) + np.array([0, dy, 0])
    if lit:
        for o, c_ in ((1.0, ORG), (0.0, hx('fff4b0'))):
            pts(fr, F + np.array([0, o * 0.6, 0]), c_, 1, depth=False)
            pts(fr, F + np.array([0, -o * 0.6, 0]), c_, 1, depth=False)
        pts(fr, F, WHT, 1, depth=False)
    else:
        pts(fr, F, hx('5a6988'), 2, depth=False)

def glow(img, fr, cx_, cy_, r, k=1.0, mask=None):
    """필라멘트 둘레 빛 번짐: 계단식 동심 띠(도트 느낌)."""
    H, W = img.shape[:2]
    R = int(r * 2.4) + 2
    x0, x1, y0, y1 = max(0, int(cx_ - R)), min(W, int(cx_ + R)), max(0, int(cy_ - R)), min(H, int(cy_ + R))
    yy, xx = np.mgrid[y0:y1, x0:x1]
    d = np.hypot((xx - cx_) * 0.8, yy - cy_) / max(r, 1)
    sub = img[y0:y1, x0:x1]
    m = np.ones_like(d, bool) if mask is None else mask[y0:y1, x0:x1]
    for th, a, c_ in ((2.2, 0.16, hx('f77622')), (1.6, 0.26, hx('feae34')), (1.05, 0.38, hx('fee761')), (0.6, 0.5, hx('fff4b0'))):
        sel = m & (d < th)
        sub[sel] = np.minimum(255, sub[sel] * (1 - 0.25 * a * k) + c_ * (0.85 * a * k))

def heat_waves(img, x, y, ph, n=5, spread=36, rise=44, col=None):
    col = RED if col is None else col
    for i in range(n):
        q = (ph + i / n) % 1.0
        xx = x + (i - (n - 1) / 2) * spread / max(n - 1, 1)
        y0 = y - q * rise
        if q < 0.9:
            wavy(img, xx, y0, xx, y0 - 10, q * 3 + i * 0.3, col if q < 0.6 else hx('be4a2f'), amp=1.6, waves=1.5)

# =====================================================================
# 장면 조립
# =====================================================================
def inc_scene(cam, psi=0.0, sock=True, explode=None, lit=True, light=LIGHTA):
    ex = explode or {}
    ms = list(room_meshes())
    if sock: ms += socket_meshes()
    for m in inc_meshes(psi):
        o = m.oid
        dy = ex.get('glass', 0.0) if o == 10 else ex.get('base', 0.0) if o in (20, 21, 22) else ex.get('stem', 0.0)
        ms.append(m.xf(T(0, dy, 0)) if dy else m)
    fr = rend(ms, cam, light)
    glass_fx(fr, [10])
    wires(fr, ex.get('stem', 0.0), lit)
    return fr

def glass_fx(fr, oids, rim=None):
    """유리: 바깥 테두리를 밝은 하늘색 1칸 + 왼쪽 위 세로 반사 줄."""
    m = np.isin(fr.oid, oids)
    if not m.any(): return
    e = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
    fr.col[e] = hx('86c8f0') if rim is None else rim
    ys, xs = np.nonzero(m)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    w = x1 - x0; h = y1 - y0
    yy, xx = np.mgrid[0:fr.col.shape[0], 0:fr.col.shape[1]]
    # 반사 줄: 구의 왼쪽 위 1/4 지점에서 살짝 휜 띠
    cxh = x0 + w * 0.26; cyh = y0 + h * 0.30
    band = m & (np.abs((xx - cxh) - 0.18 * (yy - cyh)) < max(1.5, w * 0.025)) & (np.abs(yy - cyh) < h * 0.17)
    fr.col[band] = hx('c0cbdc')
    dot = m & (np.hypot(xx - (cxh + w * 0.07), yy - (cyh - h * 0.2)) < max(1.2, w * 0.02))
    fr.col[dot] = WHT

def bg_specks(fr, T_):
    H, W = fr.col.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    o = int(T_ * 10)
    m = (fr.oid == 901) & (((xx + o) % 16) == 0) & (((yy + o // 2) % 16) == 0)
    fr.col[m] = hx('222e54')

def glass_mask(fr): return fr.oid == 10

def photons(img, fx, fy, k, n=10, seed=0, rmax=70, col=None, a0=-math.pi, a1=0.0):
    """박마다 필라멘트에서 튀어나가는 빛 알갱이(노랑) — k 0→1 이 한 박."""
    for i in range(n):
        a = a0 + (a1 - a0) * ((i + 0.5) / n) + 0.25 * (hash01(i, seed) - 0.5)
        d = 8 + rmax * eo(k, 2.6) * (0.75 + 0.35 * hash01(i, seed + 1))
        x = fx + d * math.cos(a); y = fy + d * math.sin(a)
        if k < 0.85:
            img_put(img, x, y, (col if col is not None else (YEL if i % 3 else WHT)), 2)

def img_put(img, x, y, col, s=2):
    H, W = img.shape[:2]; x = int(round(x)); y = int(round(y))
    if 0 <= x < W - s and 0 <= y < H - s:
        img[y - 1:y + s + 1, x - 1:x + s + 1] = INK
        img[y:y + s, x:x + s] = col

# =====================================================================
# 1. 실제 속도 (첫 장면 = 반복 장면)
# =====================================================================
SHOT = {
    'open':  oshot((0, 50, 0), 0, EL, 1.65, sy=290),
    'parts': oshot((0, 50, 0), 45, 30, 1.6, sy=286),
    'flowb': oshot((0, 52, 0), 0, EL, 1.0, sx=58, sy=300),
    'gas':   oshot((0, 80, 0), 0, 0.0, 3.6, sy=272),
    'led':   oshot((0, 52, 0), 0, 30, 1.5, sy=292),
    'ledb':  oshot((0, 55, 0), 0, 30, 1.0, sx=58, sy=304),
    'cmp':   oshot((0, 45, 0), 0, EL, 1.32, sy=262),
}

def fil_xy(cam, dy=0.0): return P2(cam, (0, 77 + dy, 0))

def draw_real(cx, bar=True):
    # 2박 주기로만 움직임 → 끝 박이 첫 장면과 이음새 없이 이어짐
    u = cx.u % (2 * cx.beat); bs = cx.beat_since; a = accent(cx); k = min(1.0, bs / (cx.beat * 0.8))
    ph = u / (2 * cx.beat)
    cam = camof(SHOT['open'])
    fr = inc_scene(cam)
    bg_specks(fr, 0.0)
    img = fr.col
    fx, fy = fil_xy(cam)
    glow(img, fr, fx, fy, 15 + 4 * a, 1.0)
    # 박마다: 빛 알갱이(노랑, 조금) + 열 물결(빨강, 많이)
    photons(img, fx, fy, k, n=4, seed=int(round(u / cx.beat)) + 3, rmax=78, a0=-math.pi * 0.9, a1=-math.pi * 0.1)
    for i in range(9):
        aa = -math.pi * 0.95 + math.pi * 0.9 * (i + 0.5) / 9
        d0 = 16 + 64 * eo(k, 2.4)
        x0, y0 = fx + d0 * math.cos(aa), fy + d0 * math.sin(aa)
        if k < 0.9: wavy(img, x0, y0, x0 + 9 * math.cos(aa), y0 + 9 * math.sin(aa), k * 2, RED if i % 2 else ORG, amp=1.5, waves=1.0)
    heat_waves(img, fx, fy - 70, ph, n=4, spread=40, rise=26)
    if a > 0.25: star(img, fx, fy - 3, 2 + 5 * a, WHT)
    # 에너지 막대: 빛 <5% / 열 >95% (박마다 '탁' 채워짐)
    x0, x1, y0 = 40, 230, 382
    if bar: panel(img, x0 - 4, y0 - 4, x1 + 4, y0 + 14)
    fill = eo(min(1.0, bs / 0.12), 2)
    if bar:
      img[y0:y0 + 10, x0:x0 + int((x1 - x0) * 0.95)] = RED * (0.75 + 0.25 * fill)
      img[y0:y0 + 10, x0 + int((x1 - x0) * 0.95):x1] = YEL
      img[y0:y0 + 2, x0:x1] = np.minimum(255, img[y0:y0 + 2, x0:x1] * 1.3 + 20)
      ptext(img, '열 95%+', 70, 364, ORG, border=hx('a22633'))
      ptext(img, '빛 5%-', 214, 364, YEL, border=hx('a8780e'))
    callout(img, '2,500℃', 214, 182 - (2 if a > 0.6 else 0), fx + 10, fy - 2, YEL)
    cx.tag_xy = None
    return img

# =====================================================================
# 2. 구조(박마다 부품 분해)
# =====================================================================
def draw_parts(cx):
    a = accent(cx); b = wb(cx); bi = min(3, seg_bi(cx))
    def step(k, amt):   # k번째 박에 '탁' 튀어나감
        return amt * eo((b - k) / 0.5, 2.5) if b > k else 0.0
    ex = {'glass': step(0, 34.0), 'base': -step(3, 18.0), 'stem': 0.0}
    cam = camof(oshot((0, 46, 0), 45, 30, 1.4, sy=298))
    fr = inc_scene(cam, psi=math.radians(45), explode=ex, sock=False)
    bg_specks(fr, 0.0)
    img = fr.col
    fx, fy = fil_xy(cam)
    glow(img, fr, fx, fy, 12, 0.8)
    # 아르곤 원자(분해된 유리 자리에 둥둥) — 박1부터
    if b >= 1:
        n = 14
        for i in range(n):
            ang = 2 * math.pi * hash01(i, 7); rr = 22 * math.sqrt(hash01(i, 8))
            yv = YC_G + ex['glass'] + 4 + 30 * (hash01(i, 9) - 0.5)
            rr = 24 * math.sqrt(hash01(i, 8))
            jig = 1.5 * math.sin(b * 2.0 + i)
            X, Y = P2(cam, (rr * math.cos(ang) + jig, yv, rr * math.sin(ang)))
            pop = eo((b - 1) / 0.4, 2) if b < 1.5 else 1.0
            if hash01(i, 10) < pop: disc(img, X, Y, 2.6, PUR if bi == 1 and a > 0.4 else hx('68386c'), hl=hx('f6757a'))
    oids = [[10], [], [30, 31, 32, 33], [20, 21, 22]][bi]
    names = ['유리구 60mm', '아르곤 0.7기압', '텅스텐 필라멘트', 'E26 나사 베이스']
    if oids: outline_obj(img, fr, oids, WHT if a > 0.5 else YEL)
    if bi == 2:
        poly = [P2(cam, p) for p in filament_path(20)]
        for (x, y) in poly[::4]:
            if a > 0.3: img_put(img, x, y - 1, WHT, 1)
    tgt = [P2(cam, (0, YC_G + 26 + ex['glass'], 0)), P2(cam, (14, YC_G + 8, 0)), (fx, fy), P2(cam, (0, 12 + ex['base'], 14))][bi]
    tx = 70 if tgt[0] > 135 else 200
    callout(img, names[bi], tx, [178, 200, 186, 372][bi] - (3 if a > 0.6 else 0), tgt[0], tgt[1], YEL)
    if a > 0.25: star(img, tgt[0], tgt[1], 2 + 5 * a)
    cx.tag_xy = (8, 392)
    return img

# =====================================================================
# 3. 전자 충돌 → 열 → 빛 (확대경, 72bpm에서 1/100 속도)
# =====================================================================
def lattice_inset(cx, R):
    S = 2 * R + 6; c = S / 2
    im = np.zeros((S, S, 3)); im[:] = hx('181425')
    b = wb(cx); nb = cx.u / cx.beat; a = accent(cx)
    sg = 1 if int(math.floor(b + 1e-9)) % 2 == 0 else -1          # 박마다 전류 방향 반전(교류)
    heat = min(1.0, max(0.0, (nb - 2.0) / 4.0))                   # 3박째부터 달궈짐
    sp = 18
    # 원자(텅스텐, 체심입방을 옆에서 본 격자)
    for j in range(-4, 5):
        for i in range(-4, 5):
            ox = (sp / 2) if j % 2 else 0
            x0, y0 = c + i * sp + ox, c + j * sp * 0.8
            if math.hypot(x0 - c, y0 - c) > R + 6: continue
            amp = (0.6 + 2.6 * heat) * math.exp(-cx.beat_since / 0.35) + 0.5 * heat
            x = x0 + amp * math.sin(b * 7.0 + i * 1.7 + j); y = y0 + amp * math.cos(b * 6.0 + j * 2.1 + i)
            col = [hx('5a6988'), hx('8b5a4a'), hx('be4a2f'), hx('f77622'), hx('feae34'), hx('fff4b0')][min(5, int(heat * 5.99))]
            disc(im, x, y, 5.0, col, hl=np.minimum(255, col * 1.25 + 40))
    # 전자(청록): 박마다 방향 바꿔 흐름, 원자에 부딪히면 꺾임
    for e in range(14):
        row = (e % 7) - 3
        yb = c + (row + 0.5) * sp * 0.8
        q = (hash01(e, 3) + sg * (b % 1.0) * 0.6 + 0.6 * math.floor(b)) % 1.0
        x = (q * (S + 20)) - 10
        y = yb + 3 * math.sin(q * 40 + e)
        disc(im, x, y, 2.2, CYA, hl=WHT)
        tail = -sg * 5
        for t in range(1, 4):
            xx = int(x + tail * t / 3); yy = int(y)
            if 0 <= xx < S and 0 <= yy < S: im[yy, xx] = hx('0099db')
    # 박 강세: 충돌 번쩍
    if a > 0.3:
        for e in range(5):
            xx = c + (hash01(e, int(b) + 11) - 0.5) * R * 1.4; yy = c + (hash01(e, int(b) + 12) - 0.5) * R * 1.4
            star(im, xx, yy, 1 + 3 * a, YEL)
    # 방향 화살표
    ax = c + sg * 26
    for o in (1, 0):
        arrow2(im, c - sg * 26 + o, S - 14 + o, ax + o, S - 14 + o, INK if o else CYA, head=4, thick=3)
    return im

def spectrum_panel(img, x0, y0, x1, y1, k, a):
    """2,780K 열복사 곡선: 보이는 빛(무지개 띠)은 왼쪽 작은 조각, 대부분 적외선(빨강)."""
    panel(img, x0, y0, x1, y1, border=hx('a8780e'))
    lam = np.linspace(0.2, 3.0, x1 - x0 - 8)
    Tk = 2780.0
    B = lam ** -5 / (np.exp(14388.0 / (lam * Tk)) - 1)
    B = B / B.max()
    hgt = (y1 - y0) - 16
    nshow = int(len(lam) * eo(k, 1.8))
    rainbow = [hx('68386c'), hx('124e89'), hx('0099db'), hx('63c74d'), hx('fee761'), hx('f77622'), hx('e43b44')]
    for i in range(nshow):
        x = x0 + 4 + i; h = int(B[i] * hgt)
        L = lam[i]
        if 0.38 <= L <= 0.75: col = rainbow[min(6, int((L - 0.38) / 0.37 * 7))]
        elif L > 0.75: col = hx('a22633') if i % 2 else hx('be4a2f')
        else: col = hx('3a4466')
        img[y1 - 6 - h:y1 - 6, x] = col
        img[y1 - 7 - h, x] = WHT if 0.38 <= L <= 0.75 else hx('f6757a')
    vx0 = x0 + 4 + int((0.38 - 0.2) / 2.8 * len(lam)); vx1 = x0 + 4 + int((0.75 - 0.2) / 2.8 * len(lam))
    if nshow > 10:
        ptext(img, '빛', (vx0 + vx1) / 2, y0 - 12, YEL, border=hx('a8780e'))
    if nshow > len(lam) * 0.6:
        ptext(img, '적외선 = 열', x0 + (x1 - x0) * 0.66, y0 - 12 - (2 if a > 0.6 else 0), ORG, border=hx('a22633'))

def draw_flow(cx):
    a = accent(cx); b = wb(cx); nb = cx.u / cx.beat
    cam = camof(SHOT['flowb'])
    fr = inc_scene(cam)
    bg_specks(fr, 0.0)
    img = fr.col
    fx, fy = fil_xy(cam)
    glow(img, fr, fx, fy, 9 + 3 * a, 0.5 + 0.5 * min(1.0, nb / 6))
    if nb < 6:
        R = 70
        magnifier(img, lattice_inset(cx, R), 186, 262, R, src_xy=(int(fx + 3), int(fy)))
        heat = min(1.0, max(0.0, (nb - 2.0) / 4.0))
        T_ = int(20 + 2480 * eo(heat, 1.3))
        ptext(img, f'{T_:,}℃', 186, 346, YEL if heat > 0.5 else ORG, border=hx('a22633'))
        ptext(img, '텅스텐 원자', 186, 176, hx('c0cbdc'))
        ptext(img, '전자', 40, 176, CYA, border=hx('124e89'))
    else:
        # 빛 알갱이·열 물결 + 스펙트럼
        k = min(1.0, cx.beat_since / (cx.beat * 0.8))
        photons(img, fx, fy, k, n=3, seed=int(nb) + 5, rmax=60)
        for i in range(6):
            aa = -math.pi * 0.9 + math.pi * 0.8 * (i + 0.5) / 6
            d0 = 12 + 50 * eo(k, 2.4)
            x0, y0 = fx + d0 * math.cos(aa), fy + d0 * math.sin(aa)
            if k < 0.9: wavy(img, x0, y0, x0 + 8 * math.cos(aa), y0 + 8 * math.sin(aa), k * 2, RED, amp=1.4, waves=1.0)
        spectrum_panel(img, 112, 214, 262, 330, (nb - 6) / 1.2, a)
        ptext(img, '2,780K 빛 분포', 187, 340, hx('c0cbdc'))
        ptext(img, '← 짧은 파장 · 긴 파장 →', 187, 358, hx('8b9bb4'), box_=False)
        if a > 0.25: star(img, fx, fy, 2 + 5 * a, WHT)
    cx.tag_xy = (8, 392)
    return img

# =====================================================================
# 4. 이중 코일(박마다 풀렸다 감김)
# =====================================================================
def coil_points(stage, n=14000):
    """stage 0 = 이중 코일, 1 = 한 번 감은 코일, 2 = 곧은 철사. 판 가운데 기준 칸 좌표(x, y, z). 감은 수는 줄여 그림."""
    t = np.linspace(0, 1, n)
    def sh0():
        r2, N2, L2, r1, N1 = 21.0, 6, 196.0, 5.0, 150
        th2 = 2 * np.pi * N2 * t; th1 = 2 * np.pi * N1 * t
        c2 = np.stack([-L2 / 2 + L2 * t, r2 * np.cos(th2), r2 * np.sin(th2)], 1)
        nrm = np.stack([np.zeros(n), np.cos(th2), np.sin(th2)], 1)
        return c2 + nrm * (r1 * np.cos(th1))[:, None] + np.stack([r1 * np.sin(th1), np.zeros(n), np.zeros(n)], 1)
    def sh1():
        r1, N1, L = 6.0, 46, 226.0
        th1 = 2 * np.pi * N1 * t
        return np.stack([-L / 2 + L * t, r1 * np.cos(th1), r1 * np.sin(th1)], 1)
    def sh2():
        return np.stack([-420 + 840 * t, np.zeros(n), np.zeros(n)], 1)
    if stage <= 1: A, B, k = sh0(), sh1(), stage
    else: A, B, k = sh1(), sh2(), stage - 1
    return A * (1 - k) + B * k

def coil_inset(img, cx, x0, y0, x1, y1):
    b = wb(cx); a = accent(cx)
    # 박 0: 이중 코일 → 박 1: 단일 → 박 2: 곧게(58cm로 쭉) → 박 3: 다시 감김
    if b < 1: st = 0.0
    elif b < 2: st = eo((b - 1) / 0.5, 2.5)
    elif b < 3: st = 1 + eo((b - 2) / 0.5, 2.5)
    else: st = 2 - 2 * eo((b - 3) / 0.5, 2.5)
    panel(img, x0, y0, x1, y1, border=hx('be4a2f'))
    P = coil_points(st)
    el = math.radians(24)
    xs = (x0 + x1) / 2 + P[:, 0]
    ys = (y0 + y1) / 2 - (P[:, 1] * math.cos(el) - P[:, 2] * math.sin(el))
    zs = P[:, 1] * math.sin(el) + P[:, 2] * math.cos(el)
    order = np.argsort(zs)
    sub = img[y0:y1, x0:x1]
    H, W = sub.shape[:2]
    zn = (zs - zs.min()) / max(1e-6, zs.max() - zs.min())
    X = np.round(xs - x0).astype(int)[order]; Y = np.round(ys - y0).astype(int)[order]; Z = zn[order]
    ok = (X >= 2) & (X < W - 3) & (Y >= 2) & (Y < H - 3)
    X, Y, Z = X[ok], Y[ok], Z[ok]
    for dy in range(-2, 3):           # 검은 테두리(굵게)
        for dx in range(-2, 3):
            if abs(dx) + abs(dy) <= 3: sub[Y + dy, X + dx] = INK
    HOTA = np.array(HOT)
    ci = np.clip(((1 - Z) * 4.6).astype(int), 0, 5)
    for dy in (0, 1):                 # 뜨거운 철사(앞 = 흰빛, 뒤 = 주황)
        for dx in (0, 1):
            sub[Y + dy, X + dx] = HOTA[ci]
    front = Z > 0.7
    sub[Y[front], X[front]] = WHT
    # 자·글
    ys_ = y1 - 18
    if st < 0.5:
        w = 112; xm = (x0 + x1) / 2
        line2(img, xm - w, ys_, xm + w, ys_, WHT); line2(img, xm - w, ys_ - 3, xm - w, ys_ + 3, WHT); line2(img, xm + w, ys_ - 3, xm + w, ys_ + 3, WHT)
        ptext(img, '약 2cm', xm, ys_ + 6, YEL)
    if st > 1.4:
        cm = int(round(58 * eo((st - 1.4) / 0.6, 1.5)))
        ptext(img, f'펴면 {cm}cm', (x0 + x1) / 2, y0 + 12 - (2 if a > 0.6 else 0), YEL, border=hx('a8780e'))
        thick = (x1 - 14, (y0 + y1) / 2)
        arrow2(img, x1 - 40, (y0 + y1) / 2 - 16, x1 - 10, (y0 + y1) / 2 - 16, YEL, head=4, thick=1)
        arrow2(img, x0 + 40, (y0 + y1) / 2 - 16, x0 + 10, (y0 + y1) / 2 - 16, YEL, head=4, thick=1)
    lab = ['이중 코일', '한 번 감은 코일', '곧은 철사', '다시 감기'][min(3, int(b))]
    ptext(img, lab, x0 + 46, y1 - 44 if st > 1.4 else y0 + 12, hx('c0cbdc'))
    if a > 0.25: star(img, (x0 + x1) / 2 + (40 if int(b) % 2 else -40), (y0 + y1) / 2, 2 + 5 * a)

def draw_coil(cx):
    a = accent(cx)
    cam = camof(oshot((0, 76, 0), 0, EL, 3.0, sy=370))
    fr = inc_scene(cam)
    img = fr.col
    fx, fy = fil_xy(cam)
    glow(img, fr, fx, fy, 22, 0.9)
    coil_inset(img, cx, 14, 168, 256, 312)
    # 원본 필라멘트에서 판으로 점선
    line2(img, fx, fy - 6, 135, 312, WHT, dash=2)
    cx.tag_xy = (8, 392)
    return img

# =====================================================================
# 5. 아르곤 가스(증발 억제)
# =====================================================================
def draw_gas(cx):
    a = accent(cx); b = wb(cx); bi = min(3, seg_bi(cx))
    cam = camof(SHOT['gas'])
    fr = inc_scene(cam)
    img = fr.col
    fx, fy = fil_xy(cam)
    glow(img, fr, fx, fy, 30, 0.8)
    # 유리 안쪽 윗면에 쌓이는 텅스텐 막(회색 점) — 박 0~1에 점점, 아르곤이 오면 그대로 멈춤
    gy_top = P2(cam, (0, YC_G + R_G, 0))[1]
    dark = min(1.0, b / 2.0)
    nd = int(26 * dark)
    for i in range(nd):
        an = math.radians(50 + 80 * hash01(i, 41))
        X, Y = P2(cam, ((R_G - 1.6) * math.cos(an), YC_G + (R_G - 1.6) * math.sin(an), 0))
        img_put(img, X, Y, hx('8b9bb4') if i % 3 else hx('c0cbdc'), 2)
    # 텅스텐 원자: 박마다 필라멘트에서 하나씩 튀어 나감
    arg = b >= 2
    for i in range(4):
        q = b - i                       # i번째 박에 출발
        if q < 0 or q > 1.0: continue
        tq = eo(q / 0.7, 1.6)
        ang = -math.pi / 2 + (i - 1.5) * 0.45
        if not arg:
            d = 6 + (gy_top and (fy - gy_top - 4)) * tq
            x = fx + d * math.cos(ang); y = fy + d * math.sin(ang)
        else:
            # 아르곤에 부딪혀 되돌아옴
            dmax = 26
            d = 6 + dmax * (math.sin(math.pi * min(1.0, tq)))
            x = fx + d * math.cos(ang); y = fy + d * math.sin(ang)
            if 0.4 < tq < 0.6: star(img, x, y, 3, PUR)
        disc(img, x, y, 4.0, hx('c0cbdc'), hl=WHT)
        if i == bi: ptext(img, 'W', x + 10, y - 6, WHT, box_=False)
    # 아르곤 원자: 박 2부터 화면 가득(박마다 '툭' 출렁)
    if arg:
        pop = eo((b - 2) / 0.4, 2)
        for i in range(28):
            if hash01(i, 21) > pop: continue
            x0 = 30 + 210 * hash01(i, 22); y0 = 176 + 200 * hash01(i, 23)
            if math.hypot(x0 - fx, (y0 - fy)) < 18: continue
            jig = 2.0 * math.sin(b * 3.0 + i * 1.3)
            disc(img, x0 + jig, y0 - jig, 3.4, hx('b55088'), hl=hx('f6757a'))
        ptext(img, '아르곤 Ar', 210, 360, PUR, border=hx('68386c'))
    else:
        ptext(img, '진공이라면?', 210, 352, hx('c0cbdc'))
        ptext(img, '유리가 까매짐', 210, 374, hx('8b9bb4'))
    ptext(img, '텅스텐 W', fx, fy + 30, hx('c0cbdc'))
    if a > 0.25: star(img, fx, fy - 4, 2 + 5 * a, WHT)
    cx.tag_xy = (8, 392)
    return img

# =====================================================================
# 6. LED(반전): 칩 → p-n 접합 → 형광체
# =====================================================================
def led_scene(cam, psi=0.0, lit=1.0, x0=0.0, sock=True):
    ms = list(room_meshes())
    if sock: ms += socket_meshes()
    ms += led_meshes(psi)
    fr = rend(ms, cam)
    return fr

def led_glow(img, fr, lit):
    m = fr.oid == 141
    if lit > 0:
        img[m] = img[m] * (1 - 0.5 * lit) + WHT * 0.5 * lit
        g = m.copy()
        for _ in range(2): g = g | np.roll(g, 1, 0) | np.roll(g, -1, 0) | np.roll(g, 1, 1) | np.roll(g, -1, 1)
        e = g & ~m & (fr.oid != 141) & (fr.oid != 140)
        img[e] = img[e] * (1 - 0.45 * lit) + hx('86c8f0') * 0.45 * lit

def pn_inset(cx, R):
    S = 2 * R + 6; c = S / 2
    im = np.zeros((S, S, 3)); im[:] = hx('0e1222')
    b = wb(cx) - 3; a = accent(cx); k = b % 1.0
    # n형(왼쪽, 전자 많음) | p형(오른쪽, 구멍 많음)
    im[:, :int(c) - 2] = hx('122a62'); im[:, int(c) + 2:] = hx('3e2731')
    im[:, int(c) - 2:int(c) + 2] = hx('5a6988')
    ptext(im, 'n', 20, 14, CYA, box_=False); ptext(im, 'p', S - 20, 14, hx('f6757a'), box_=False)
    for i in range(10):
        x = 12 + (c - 26) * hash01(i, 31); y = 30 + (S - 60) * hash01(i, 32)
        disc(im, x + 1.5 * math.sin(b * 4 + i), y, 3.0, CYA, hl=WHT)
    for i in range(10):
        x = c + 14 + (c - 26) * hash01(i, 33); y = 30 + (S - 60) * hash01(i, 34)
        disc(im, x, y, 3.4, hx('3e2731'), rim=hx('f6757a'))
    # 박마다 전자 하나가 경계를 넘어 구멍에 '쏙' → 파란 빛 알갱이 발사 (크게, 가운데)
    hxp, ey = c + 16, c + 8
    ex = c - 22 + 38 * eo(k / 0.25, 2.0)
    ring(im, hxp, ey, 8, YEL, dash=2)
    disc(im, hxp, ey, 5.5, hx('3e2731'), rim=hx('f6757a'))
    if k < 0.3:
        disc(im, ex, ey, 5.0, CYA, hl=WHT)
        arrow2(im, ex + 8, ey - 10, hxp - 2, ey - 10, CYA, head=3)
    else:
        disc(im, hxp, ey, 5.0, CYA, hl=WHT)            # 구멍이 전자로 채워짐
        q = min(1.0, (k - 0.3) / 0.4)
        x0 = hxp; y0 = ey - 12 - 26 * eo(q, 1.6)
        wavy(im, x0, y0 + 10, x0, y0 - 6, q * 4, hx('86c8f0'), amp=3.0, waves=2)
        disc(im, x0, y0 - 9, 4.0, hx('86c8f0'), hl=WHT)
        ptext(im, '광자', x0 + 24, y0 - 14, hx('86c8f0'), box_=False)
    if a > 0.3: star(im, hxp, ey, 3 + 6 * a, hx('86c8f0'))
    return im

def phos_inset(cx, R):
    """2835 패키지 단면: 파란 칩 + 노란 형광체 → 흰빛."""
    S = 2 * R + 6; c = S / 2
    im = np.zeros((S, S, 3)); im[:] = hx('0e1222')
    b = wb(cx) - 6; a = accent(cx); k = b % 1.0
    # 컵(흰 수지) + 형광체(노랑) + 칩(파랑)
    cy = c + 22
    for yy in range(int(cy - 34), int(cy + 12)):
        hw = 22 + (cy - yy) * 0.55 if yy < cy else 22
        im[yy, int(c - hw - 6):int(c - hw)] = hx('c0cbdc'); im[yy, int(c + hw):int(c + hw + 6)] = hx('c0cbdc')
        if yy < cy: im[yy, int(c - hw):int(c + hw)] = hx('e0aa1c') if (yy + int(c)) % 5 else hx('feae34')
    im[int(cy):int(cy + 12), int(c - 28):int(c + 28)] = hx('c0cbdc')
    im[int(cy - 6):int(cy), int(c - 9):int(c + 9)] = hx('2f6db8'); im[int(cy - 6), int(c - 9):int(c + 9)] = hx('86c8f0')
    ptext(im, '파란 칩', c, cy + 14, hx('86c8f0'), box_=False)
    # 박마다: 파란 알갱이들이 위로 — 일부는 형광체에 맞아 노랑으로 바뀜
    for i in range(6):
        ang = -math.pi / 2 + (i - 2.5) * 0.28
        d = 6 + 46 * eo(k / 0.5, 1.7)
        x = c + d * math.cos(ang); y = cy - 8 + d * math.sin(ang)
        col = hx('86c8f0') if (i % 2 == 0 or d < 28) else YEL
        disc(im, x, y, 2.8, col, hl=WHT)
    if k > 0.35: ptext(im, '흰빛!', c, c - 52, WHT, box_=True)
    if a > 0.3: star(im, c, cy - 6, 2 + 5 * a, WHT)
    return im

def draw_led(cx):
    a = accent(cx); b = wb(cx); nb = cx.u / cx.beat
    # 3박째부터 2박 동안 칩 쪽으로 천천히 미끄러져 다가감(컷 대신 이어지는 이동)
    cam = camof(SHOT['led']) if nb < 3 else cam_blend(SHOT['led'], SHOT['ledb'], (nb - 3) / 2.0)
    if nb < 3:
        fr = led_scene(cam)
        img = fr.col
        # 박마다 칩이 하나씩 켜짐 → 3박째 다 켜짐
        lit = 0.5 + 0.5 * a
        led_glow(img, fr, lit)
        ys, xs = np.nonzero(fr.oid == 141)
        if len(xs) and a > 0.25: star(img, np.median(xs), np.median(ys) - 6, 2 + 6 * a, hx('86c8f0'))
        cxp, cyp = P2(cam, (19, 61.5, 0)); callout(img, 'LED 칩 12개', 210, 182 - (2 if a > 0.6 else 0), cxp, cyp, hx('86c8f0'))
        dx, dy = P2(cam, (0, 40, 0)); callout(img, '구동 회로', 64, 372, dx, dy, hx('63c74d'))
        sx, sy = P2(cam, (-27, 52, 0)); callout(img, '방열 몸통', 56, 198, sx, sy, hx('c0cbdc'))
    else:
        fr = led_scene(cam)
        img = fr.col
        led_glow(img, fr, 0.7 + 0.3 * a)
        lx, ly = P2(cam, (19, 61.5, 0))
        R = 72
        inset = pn_inset(cx, R) if nb < 6 else phos_inset(cx, R)
        magnifier(img, inset, 186, 262, R, src_xy=(int(lx), int(ly)), ring=hx('86c8f0'))
        if nb < 6:
            ptext(img, '전자 → 구멍', 186, 348, CYA, border=hx('124e89'))
            ptext(img, '열 없이 빛', 186, 176, hx('86c8f0'), border=hx('124e89'))
        else:
            ptext(img, '노란 형광체', 186, 348, YEL, border=hx('a8780e'))
    cx.tag_xy = (8, 392)
    return img

# =====================================================================
# 7. 비교: 같은 800lm, 60W vs 15W
# =====================================================================
def draw_cmp(cx):
    a = accent(cx); b = wb(cx); bi = min(3, seg_bi(cx))
    cam = camof(SHOT['cmp'])
    ms = list(room_meshes())
    ms += [m.xf(T(-38, 0, 0)) for m in socket_meshes()] + [m.xf(T(38, 0, 0)) for m in socket_meshes()]
    ms += [m.xf(T(-38, 0, 0)) for m in inc_meshes(0.0)]
    ms += [m.xf(T(38, 0, 0)) for m in led_meshes(0.0)]
    fr = rend(ms, cam)
    # 백열 쪽 필라멘트·전선(옮겨서)
    sh = np.array([-38, 0, 0])
    for s, (x, y) in zip((-1, 1), LEADS):
        line3(fr, (np.array([s * 3.0, 44, 0]) + sh) * U, (np.array([x, y, 0]) + sh) * U, hx('c28569'))
    F = filament_path(60) + sh
    pts(fr, F, WHT, 1, depth=False); pts(fr, F + (0, 0.7, 0), YEL, 1, depth=False)
    img = fr.col
    fx, fy = P2(cam, (-38, 77, 0))
    glow(img, fr, fx, fy, 11 + 3 * a, 1.0)
    led_glow(img, fr, 0.8 + 0.2 * a)
    heat_waves(img, fx, fy - 46, (b / 2.0) % 1.0, n=4, spread=30, rise=22)
    # 전력 막대(박마다 한 칸씩 '탁')
    lx, _ = P2(cam, (38, 0, 0))
    fillk = min(1.0, (math.floor(b + 1e-9) + eo((b % 1.0) / 0.3, 2)) / 3.0)
    for (x, wv, col, lab) in ((fx, 60, RED, '백열 60W'), (lx, 15, hx('63c74d'), 'LED 15W')):
        y0, y1 = 350, 364
        panel(img, int(x - 48), y0, int(x + 48), y1)
        w = int(94 * wv / 60 * fillk)
        img[y0 + 2:y1 - 2, int(x - 47):int(x - 47) + w] = col
        if wv == 60: img[y0 + 2:y1 - 2, int(x - 47) + max(0, w - 4):int(x - 47) + w] = YEL
        ptext(img, lab, x, y1 + 8 - (2 if a > 0.6 and bi < 3 else 0), ORG if wv == 60 else col, border=hx('3a4466'))
    ptext(img, '둘 다 800lm', 135, 170, YEL, border=hx('a8780e'))
    if bi >= 2:
        ptext(img, '75% 절약', 135, 392 - (3 if a > 0.6 else 0), hx('63c74d'), border=hx('265c42'))
    if a > 0.25: star(img, lx + 30, 357, 2 + 5 * a, hx('63c74d'))
    cx.tag_xy = None
    return img

# =====================================================================
# 8. 끝(처음 장면, 차분히 · 구독 판 뒤)
# =====================================================================
def draw_end(cx):
    return draw_real(cx, bar=False)

def draw3(cx):
    sid = cx.seg['id']
    if sid == 'real' or is_loop(cx): return draw_real(cx)
    return {'parts': draw_parts, 'flow': draw_flow, 'coil': draw_coil, 'gas': draw_gas, 'led': draw_led,
            'cmp': draw_cmp, 'end': draw_end}[sid](cx)
