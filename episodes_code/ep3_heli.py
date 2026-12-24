"""헬리콥터 편(원리 #44, 하늘 기계). 로빈슨 R44 실제 비율(단위 1 = 1m).
주 로터 지름 33ft(10.06m) 2날, 시위 10.0~10.6in, 100% = 400rpm, 꼬리 로터 지름 4ft10in(1.47m) 2날 (R44 II POH 1장).
속도 사다리(growth rules 2h): 실제 속도 1마디 → 1/128(스와시플레이트) → 1/64 → 1/32 → 1/16(기울이기) → 1/8(날개판) → 1/4(꼬리) → 실제 속도.
노래 beats/n-heli 80bpm 12마디(36초). 장면 6개(2j: 평균 6초, 장면 사이는 코어가 확대 글라이드)."""
import numpy as np, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import *
from PIL import Image, ImageDraw, ImageFont

ENGINE3 = True
SCENE_Y = 120
WATERMARK = True
TEXT_PLATE = True
LOOP_MODE = 'cycle'
NEXT_TEXT = '다음 원리: 청소기는 어떻게 먼지를 빨아들일까?'

# ---------- 실제 숫자(출처: R44 II POH 1장, 위키백과) ----------
RPM_MAIN = 400.0                       # 100% 주 로터 rpm
D_MAIN_FT = 33.0; R_MAIN = D_MAIN_FT * 0.3048 / 2          # 5.03m
D_TAIL_IN = 58.0; R_TAIL = D_TAIL_IN * 0.0254 / 2          # 0.737m
TAIL_TIP_FPS_102 = 614.0; MAIN_TIP_FPS_102 = 705.0
RPM_TAIL = TAIL_TIP_FPS_102 / (math.pi * D_TAIL_IN / 12) * 60 / 1.02   # 100% 꼬리 rpm(약 2,378)
CHORD = 10.3 * 0.0254                  # 시위 10.0~10.6in 가운데
TIP_KMH = math.pi * D_MAIN_FT * 0.3048 * RPM_MAIN / 60 * 3.6           # 날개 끝 시속(약 758km)
REAL_PERIOD = 60.0 / RPM_MAIN          # 한 바퀴 0.15초
BPM = 80.0; BEAT = 60.0 / BPM
CYCLE_BEATS = REAL_PERIOD * 4 / BEAT   # slow=1이면 한 바퀴가 실제의 4배 → 느리게 비율 = 4*slow
def ratio_of(slow): return CYCLE_BEATS * BEAT * slow / REAL_PERIOD
LADDER = [128, 64, 32, 16, 8, 4, 1]
def slow_for(r): return r / ratio_of(1)
def lab_slow(r): return f'{r}배 느리게'
TIP_TXT = f'{TIP_KMH:.0f}'

HOOK_UP = 2.0   # 처음 2박(1.5초) 동안 0 → 758 세기(ease-out)
def hook_caps():
    out = []
    n = 16
    for k in range(n + 1):
        b = HOOK_UP * k / n; e = 1 - (1 - k / n) ** 3
        out.append((round(b, 4), '날개 끝이', f'시속 {TIP_KMH * e:.0f}km', f'Rotor tip: {TIP_TXT} km/h'))
    out.append((3.0, '헬기는 어떻게', '앞으로 갈까?', 'How does it fly forward?'))
    return out

SEGMENTS = [
    dict(id='real', bars=1, slow=1 / ratio_of(1), label='실제 속도', caps=hook_caps()),
    dict(id='mast', bars=2, slow=slow_for(128), label=lab_slow(128),
         caps=[(0, f'1/128로 늦추면', f'1바퀴 {REAL_PERIOD * 128:.1f}초', f'1/128: {REAL_PERIOD * 128:.1f} s a turn'),
               (2, '아래 원판이', '위로 올라가면', 'Swashplate rises'),
               (3, '막대가', '날개 뒤를 밀어', 'Pitch links push'),
               (4, '두 날개가', '똑같이 비틀림', 'Both blades twist'),
               (6, '많이 비틀수록', '바람을 더 세게', 'More pitch, more lift')]),
    dict(id='tilt1', bars=1, slow=slow_for(64), label=lab_slow(64),
         caps=[(0, '앞으로 가려면', '원판을 기울여', 'Tilt the swashplate'),
               (2, '한 바퀴 도는 동안', '날개 비틀림이', 'Pitch changes'),
               (3, '오르락', '내리락', 'every turn')]),
    dict(id='tilt2', bars=1, slow=slow_for(32), label=lab_slow(32),
         caps=[(0, '반전!', '앞이 아니라', 'Twist!'),
               (1, '오른쪽에서', '제일 덜 비틀어', 'Least pitch on the right'),
               (2, '그런데 날개는', '90° 늦게 반응', 'Blade reacts 90° later')]),
    dict(id='tilt3', bars=1, slow=slow_for(16), label=lab_slow(16),
         caps=[(0, '그래서 날개 끝이', '앞에서 제일 낮다', 'Lowest at the front'),
               (2, '도는 팽이처럼', '90° 뒤에 기운다', 'Like a spinning top')]),
    dict(id='disc', bars=2, slow=slow_for(8), label=lab_slow(8),
         caps=[(0, '날개판 전체가', '앞으로 기울면', 'The whole disc tilts'),
               (2, '미는 힘도', '앞으로 기운다', 'Thrust tilts too'),
               (4, '위로 = 뜨는 힘', '앞으로 = 가는 힘', 'Up lifts, forward moves'),
               (6, '몸통도 따라', '고개를 숙인다', 'Nose goes down')]),
    dict(id='tail', bars=2, slow=slow_for(4), label=lab_slow(4),
         caps=[(0, '그런데 날개가', '돌면 몸통은', 'But the body...'),
               (1, '반대로', '돌려고 한다', 'wants to spin back'),
               (4, '꼬리 날개가', '옆으로 밀어서', 'Tail rotor pushes'),
               (6, f'1분에 {RPM_TAIL:,.0f}번', '돌며 막는다', f'{RPM_TAIL:,.0f} rpm')]),
    dict(id='end', bars=2, slow=1 / ratio_of(1), label='실제 속도', no_snap=True,
         caps=[(0, '결국 앞으로 가는 건', '날개판 기울기!', 'Tilt the disc, go forward')]),
]
SEG_RATIO = {'real': 1, 'mast': 128, 'tilt1': 64, 'tilt2': 32, 'tilt3': 16, 'disc': 8, 'tail': 4, 'end': 1}
CHAPTER = {'mast': (1, '무엇이 날개를 비트나?', '아래 원판(스와시플레이트)'),
           'tilt1': (2, '어떻게 앞으로 기우나?', '원판을 한쪽으로 기울인다'),
           'tilt2': (2, '어떻게 앞으로 기우나?', '오른쪽에서 덜 비튼다'),
           'tilt3': (2, '어떻게 앞으로 기우나?', '90° 늦게 앞이 내려간다'),
           'disc': (3, '왜 앞으로 가나?', '미는 힘이 앞으로 기운다'),
           'tail': (4, '꼬리는 왜 도나?', '몸통이 도는 걸 막는다')}
SFX = {}   # 효과음은 아래 music 확장(박에 맞춘 딸깍 + rpm 따라 오르는 로터음)

# ---------- 재료 ----------
M = dict(MATS)
M['glass'] = ramp('0a1636', '12305a', '1c4c80', '2a6aa6', '5a9ad0', 'cdeeff')
M['body'] = ramp('2e0810', '6e1018', 'a82028', 'd8382e', 'f06048', 'ffc0a0')
M['blade'] = ramp('262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff')
M['tipy'] = M['yellow']
M['_shiny'] = set(MATS['_shiny']) | {'glass'}

# ---------- 2D 글자(원본 해상도 도트 글꼴) ----------
FD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts')
_F = {}
def gf(bold=True):
    k = bold
    if k not in _F: _F[k] = ImageFont.truetype(os.path.join(FD, 'Galmuri11-Bold.ttf' if bold else 'Galmuri11.ttf'), 11)
    return _F[k]
def tw_(s, bold=True): return ImageDraw.Draw(Image.new('L', (1, 1))).textlength(s, font=gf(bold))
def ntext(img, s, x, y, col, bold=True, center=False, shadow=True, right=False):
    w = int(tw_(s, bold)) + 2
    if center: x = x - w // 2
    if right: x = x - w
    im = Image.new('L', (w + 2, 16), 0); d = ImageDraw.Draw(im); d.fontmode = '1'; d.text((0, 0), s, font=gf(bold), fill=255)
    a = np.asarray(im) > 127; ys, xs = np.nonzero(a)
    H, W = img.shape[:2]
    for (dx, dy, cc) in ([(1, 1, INK)] if shadow else []) + [(0, 0, np.asarray(col, float))]:
        Y = ys + int(y) + dy; X = xs + int(x) + dx; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W)
        img[Y[ok], X[ok]] = cc
    return w
def rect(img, x0, y0, x1, y1, col):
    H, W = img.shape[:2]; x0, x1 = max(0, int(x0)), min(W, int(x1)); y0, y1 = max(0, int(y0)), min(H, int(y1))
    if x1 > x0 and y1 > y0: img[y0:y1, x0:x1] = col

ORANGE = hx('f77622'); RED = hx('e43b44'); NAVY = hx('181425'); GREY = hx('8b9bb4'); CYAN = hx('2ce8f5'); GREEN = hx('63c74d')

# ---------- 배경: 밤하늘 + 구름 + 도시(가로로 반복, 실제 속도 구간 0.75초 주기로 이어짐) ----------
H_, W_ = 480, 270
_BG = {}
def sky_base():
    if 'sky' not in _BG:
        yy = np.arange(H_)[:, None] / H_
        thr = np.tile(np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16, (H_ // 4, W_ // 4 + 1))[:H_, :W_]
        a, b, c3 = hx('181425'), hx('262b44'), hx('3a4466')
        k = np.clip((yy - 0.1) / 0.85, 0, 1) * 2
        sky = np.where((k % 1 > thr)[..., None], np.where((k >= 1)[..., None], c3, b), np.where((k >= 1)[..., None], b, a))
        sky = np.broadcast_to(sky, (H_, W_, 3)).copy()
        rng = np.random.RandomState(7)
        for _ in range(70):
            x, y = rng.randint(0, W_), rng.randint(0, 330)
            sky[y, x] = hx('c0cbdc') if rng.rand() < 0.7 else hx('fee761')
        _BG['sky'] = sky
    return _BG['sky']
CLOUD_P = 144; CITY_P = 72          # 반복 주기(px)
CLOUD_V = CLOUD_P / 0.75; CITY_V = CITY_P / 0.75   # 실제 속도에서 0.75초(1박)에 정확히 한 주기
def cloud_tile():
    if 'cl' not in _BG:
        m = np.zeros((40, CLOUD_P), int)
        for (cx_, cy_, rx, ry, lv) in [(30, 18, 24, 7, 1), (44, 14, 14, 6, 2), (100, 26, 30, 6, 1), (112, 22, 14, 5, 2), (70, 8, 12, 4, 1)]:
            yy, xx = np.mgrid[0:40, 0:CLOUD_P]
            for sh in (-CLOUD_P, 0, CLOUD_P):
                d = ((xx - cx_ - sh) / rx) ** 2 + ((yy - cy_) / ry) ** 2
                m = np.maximum(m, (d <= 1) * lv)
        _BG['cl'] = m
    return _BG['cl']
def city_tile():
    if 'ci' not in _BG:
        h = 120; t = np.zeros((h, CITY_P, 3)); t[:] = hx('181425')
        lit = np.zeros((h, CITY_P), bool)
        x = 0; k = 0
        rng = np.random.RandomState(3)
        while x < CITY_P:
            w = [10, 14, 8, 12, 16, 12][k % 6]; w = min(w, CITY_P - x); bh = [60, 88, 44, 72, 96, 52][k % 6]
            col = hx('262b44') if k % 2 else hx('3a4466')
            t[h - bh:, x:x + w] = col
            for yy in range(h - bh + 4, h - 2, 6):
                for xx in range(x + 2, x + w - 2, 4):
                    if rng.rand() < 0.45: t[yy:yy + 2, xx:xx + 2] = hx('feae34') if rng.rand() < 0.8 else hx('86c8f0'); lit[yy:yy + 2, xx:xx + 2] = True
            x += w + 1; k += 1
        _BG['ci'] = t
    return _BG['ci']
def background(scroll, sign_alpha=0.0):
    """scroll: 실제 시간 기준 진행(초). 구름·도시가 왼쪽으로 흘러감."""
    img = sky_base().copy()
    # 먼 구름(느림), 가까운 구름(빠름)
    cl = cloud_tile(); off = int(round(scroll * CLOUD_V)) % CLOUD_P
    for (y0, sp, cols) in [(120, 0.5, (hx('262b44'), hx('3a4466'))), (300, 1.0, (hx('3a4466'), hx('5a6988')))]:
        o = int(round(scroll * CLOUD_V * sp)) % CLOUD_P
        xs = (np.arange(W_) + o) % CLOUD_P
        sub = cl[:, xs]
        reg = img[y0:y0 + 40]
        reg[sub == 1] = cols[0]; reg[sub == 2] = cols[1]
    ci = city_tile(); o = int(round(scroll * CITY_V)) % CITY_P
    xs = (np.arange(W_) + o) % CITY_P
    img[480 - 120:, :] = ci[:, xs]
    # 지난 화면 끝 구독 판이 다시 볼 때도 보이게: 도시 옥상의 흐린 '구독+댓글' 네온(프레임 0에도 있음)
    if sign_alpha > 0:
        ntext_alpha(img, '구독+댓글', 186, 404, ORANGE, sign_alpha)
    return img
def ntext_alpha(img, s, x, y, col, a):
    tmp = img.copy(); ntext(tmp, s, x, y, col, shadow=False)
    m = np.any(tmp != img, axis=-1)
    img[m] = img[m] * (1 - a) + tmp[m] * a

# ---------- 헬기 모양(R44 비율) ----------
HUB_Y = 3.0; Y_CAB = 1.15
XT = -5.95; YT = 1.62; ZT = -0.25      # 꼬리 로터 중심(왼쪽)
def rod(p0, p1, r, mat, n=8, **kw):
    p0 = np.asarray(p0, float)[:3]; p1 = np.asarray(p1, float)[:3]; d = p1 - p0; L = np.linalg.norm(d)
    m = cyl(r, L, n, mat, y0=0.0, **kw)
    y = d / L; a = np.cross([0, 1.0, 0], y); s = np.linalg.norm(a); c_ = y[1]
    if s < 1e-9: R = np.eye(4) if c_ > 0 else Rx(math.pi)
    else: R = rot_axis(a / s, math.atan2(s, c_))
    return m.xf(chain(T(*p0), R))
def rot_axis(k, ang):
    k = np.asarray(k, float); k = k / np.linalg.norm(k); K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    Rm = np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * K @ K; M4 = np.eye(4); M4[:3, :3] = Rm; return M4
AXX = Rz(-math.pi / 2)   # lathe 축(y)을 x축(앞)으로
_BODY = {}
def body_meshes():
    """몸통 좌표: x 앞, y 위, z 오른쪽. 주 로터 축 x=0."""
    if 'b' in _BODY: return _BODY['b']
    ms = []
    prof = [(0.0, -1.45), (0.32, -1.40), (0.62, -1.0), (0.78, -0.4), (0.80, 0.4), (0.74, 1.2), (0.60, 1.8), (0.40, 2.2), (0.16, 2.42), (0.0, 2.48)]
    cab = lathe(prof, 22, 'body', close=False, oid=101).xf(chain(T(0, Y_CAB, 0), Sc(1, 1, 0.8), AXX))
    ms.append(cab)
    gp = [(r * 1.02, y) for (r, y) in prof if y >= 0.2]
    gl = lathe(gp, 22, 'glass', a0=math.pi - 1.35, a1=math.pi + 1.35, close=False, oid=102).xf(chain(T(0, Y_CAB, 0), Sc(1, 1, 0.8), AXX))
    ms.append(gl)
    ms.append(box(1.4, 0.6, 0.9, 'alu', oid=103).xf(T(-0.85, 1.85, 0)))                 # 엔진·변속기 덮개
    ms.append(lathe([(0.0, -0.05), (0.16, 0.0), (0.12, 0.45), (0.0, 0.5)], 12, 'white', close=False, oid=104).xf(T(0, 2.05, 0)))
    ms.append(lathe([(0.2, -6.0), (0.21, -5.9), (0.26, -1.3), (0.0, -1.2)], 14, 'body', close=False, oid=105).xf(chain(T(0, 1.55, 0), AXX)))
    ms.append(extrude([(-6.25, 1.55), (-5.75, 1.6), (-5.95, 2.4), (-6.3, 2.42)], 0.05, 'white', oid=106))
    ms.append(extrude([(-6.2, 1.55), (-5.8, 1.5), (-6.05, 0.95), (-6.3, 0.95)], 0.05, 'white', oid=107))
    ms.append(cyl(0.07, 0.2, 10, 'steel', oid=108).xf(chain(T(XT, YT, -0.1), Rx(math.pi / 2))))
    for z in (-1.09, 1.09):
        ms.append(rod((-1.0, 0.06, z), (1.65, 0.06, z), 0.04, 'steel', oid=110))
        ms.append(rod((1.65, 0.06, z), (1.85, 0.16, z), 0.04, 'steel', oid=110))
        for x in (-0.55, 0.95):
            ms.append(rod((x, 0.06, z), (x, 0.55, z * 0.42), 0.04, 'steel', oid=111))
    ms.append(cyl(0.06, 0.95, 10, 'steel', oid=112, y0=2.05))   # 주 로터 축(마스트)
    _BODY['b'] = ms
    return ms

AIRF = [(-0.5, 0.0), (-0.42, 0.045), (-0.2, 0.06), (0.15, 0.04), (0.5, 0.004), (0.5, -0.004), (0.15, -0.035), (-0.2, -0.05), (-0.42, -0.04)]
HORN = 0.15; HORN_R = 0.17; LINK_L = 0.36
def horn_lead(): return math.atan2(HORN, HORN_R)
def swash_y(theta0):
    """집단(콜렉티브) 비틀림 θ0이 되도록 하는 스와시플레이트 높이."""
    return HUB_Y + HORN * math.sin(theta0) - LINK_L
def pitch_at(psi, th0, A):
    """날개 방위각 psi(0=꼬리, 90=오른쪽, 180=앞, 반시계)에서 비틀림. 오른쪽(90°)에서 최소."""
    return th0 - A * math.sin(psi)
def flap_at(psi, A):
    """비틀림보다 90° 늦게 반응: 앞(180°)에서 가장 낮고 꼬리 쪽(0°)에서 가장 높음."""
    return A * math.cos(psi)
def blade_dir(psi): return np.array([-math.cos(psi), 0.0, math.sin(psi)])
def rotor_meshes(psi0, th0, A, beta_scale=1.0, blades=True, hi=None):
    """주 로터 머리: 스와시플레이트(아래 고정판 + 위 회전판), 피치 링크, 날개 손잡이, 날개 2장."""
    ms = []
    ys = swash_y(th0)
    lead = horn_lead(); rs = math.hypot(HORN, HORN_R)
    # 스와시플레이트 기울기: 비틀림이 가장 작은 오른쪽(90°)보다 horn_lead만큼 앞선 방위가 가장 낮음
    phl = math.pi / 2 + lead
    dlow = blade_dir(phl); tilt = math.atan2(HORN * math.sin(A), rs)
    Rt = rot_axis(np.cross([0, 1.0, 0], dlow), tilt) if A > 1e-6 else np.eye(4)
    ms.append(tube(0.24, 0.07, 0.045, 24, 'dark', y0=-0.065, oid=120).xf(chain(T(0, ys, 0), Rt)))
    ms.append(tube(0.215, 0.07, 0.04, 24, 'brass', y0=-0.02, oid=121).xf(chain(T(0, ys, 0), Rt, Ry(psi0))))
    for k in range(2):
        psi = psi0 + k * math.pi
        th = pitch_at(psi, th0, A); be = flap_at(psi, A) * beta_scale
        Mb = chain(T(0, HUB_Y, 0), Ry(math.pi + psi), Rz(be))
        ms.append(cyl(0.055, 0.40, 10, 'steel', y0=0.05, oid=130).xf(chain(Mb, Rx(th), Rz(-math.pi / 2))))
        horn_tip = chain(Mb, Rx(th)) @ np.array([HORN_R, 0, -HORN, 1.0])
        ms.append(rod(chain(Mb, Rx(th)) @ np.array([HORN_R, 0, 0, 1.0]), horn_tip, 0.022, 'steel', oid=131))
        # 피치 링크 아래 끝 = 회전판 위 같은 방위
        ph = psi + lead; d = blade_dir(ph)
        bot = (chain(T(0, ys, 0), Rt) @ np.array([d[0] * rs, 0.02, d[2] * rs, 1.0]))[:3]
        ms.append(rod(bot, horn_tip[:3], 0.018, 'alu2', oid=132))
        if blades:
            mat = 'blade'
            bl = extrude([(u * CHORD, v * CHORD) for (u, v) in AIRF], R_MAIN - 0.45, mat, oid=140 + k).xf(chain(Mb, Rx(th), T(0.45 + (R_MAIN - 0.45) / 2, 0, 0), Ry(-math.pi / 2)))
            ms.append(bl)
            if hi is not None and k == hi:
                ms.append(extrude([(u * CHORD * 1.04, v * CHORD * 1.3) for (u, v) in AIRF], 0.5, 'tipy', oid=150).xf(chain(Mb, Rx(th), T(R_MAIN - 0.25, 0, 0), Ry(-math.pi / 2))))
    ms.append(box(0.22, 0.12, 0.16, 'steel', oid=133).xf(chain(T(0, HUB_Y, 0), Ry(psi0))))
    ms.append(cyl(0.05, 0.08, 10, 'steel', oid=134, y0=HUB_Y + 0.06))
    return ms

def body_xf(pitch=0.0, yaw=0.0, pos=(0, 0, 0)):
    """몸통 자세: 고개 숙임(pitch>0 = 코가 아래), yaw(위에서 봐서 시계 방향 +)."""
    return chain(T(*pos), Ry(-yaw), T(0, HUB_Y, 0), Rz(-pitch), T(0, -HUB_Y, 0))

# ---------- 화면 투영 도구 ----------
def disc_hits(fr, cam, C, n, R):
    """정사영 카메라 광선이 원판(중심 C, 법선 n, 반지름 R)에 닿는 칸, 깊이 검사 통과한 마스크와 닿은 점."""
    H, W = fr.col.shape[:2]
    s = (H / 2) / cam.ortho
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    v0 = (xx + 0.5 - W / 2 - cam.off[0]) / s; v1 = (H / 2 + cam.off[1] - yy - 0.5) / s
    r, u, mf = cam.R[0], cam.R[1], cam.R[2]; f = -mf
    P = cam.eye[None, None] + v0[..., None] * r + v1[..., None] * u
    n = np.asarray(n, float); C = np.asarray(C, float)
    den = n @ f
    if abs(den) < 1e-6: return np.zeros((H, W), bool), None
    t = ((C[None, None] - P) @ n) / den
    X = P + t[..., None] * f
    d = np.linalg.norm(X - C, axis=-1)
    m = (d <= R) & (t <= fr.z + 0.02)
    return m, (X, d)

def blur_disc(fr, cam, C, n, R, t_real, rpm, nbl=2, tone=(hx('c0cbdc'), hx('ffffff')), dens=0.28):
    m, hit = disc_hits(fr, cam, C, n, R)
    if hit is None: return
    X, d = hit
    H, W = fr.col.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    thr = np.tile(np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16, (H // 4 + 1, W // 4 + 1))[:H, :W]
    k = dens * (0.55 + 0.45 * d / R)
    dm = m & (thr < k)
    fr.col[dm] = fr.col[dm] * 0.35 + tone[0] * 0.65
    rim = m & (d > R * 0.96)
    fr.col[rim & (thr < 0.6)] = tone[1]
    # 지나가는 날개 자국 2줄(빠른 회전): 실제 시간의 각도
    n = np.asarray(n, float); a1 = np.cross(n, [0, 0, 1.0]);
    if np.linalg.norm(a1) < 1e-3: a1 = np.cross(n, [1.0, 0, 0])
    a1 /= np.linalg.norm(a1); a2 = np.cross(n, a1)
    ang0 = 2 * math.pi * rpm / 60 * t_real
    for j in range(nbl):
        for lag, col in ((0.0, tone[1]), (0.35, tone[0])):
            a = ang0 + j * 2 * math.pi / nbl - lag
            for rr in np.linspace(0.08, 1.0, 40) * R:
                Pp = C + rr * (math.cos(a) * a1 + math.sin(a) * a2)
                points(fr, [Pp], col, 1)

def proj(cam, P):
    S, _ = cam.proj(np.asarray(P, float)); return S

def star(img, x, y, k, col=None):
    """박 강세 별: k 0→1 커지며 사라짐."""
    col = hx('fee761') if col is None else col
    r = int(3 + 8 * k)
    for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)]:
        q = r if dx == 0 or dy == 0 else int(r * 0.7)
        for s_ in range(q - 2, q + 1):
            X, Y = int(x + dx * s_), int(y + dy * s_)
            if 0 <= X < 270 and 0 <= Y < 480: img[Y, X] = col
    if k < 0.4:
        rect(img, x - 1, y - 1, x + 2, y + 2, WHT)

def callout(img, text, ax, ay, bx, by, col=None):
    """흰 상자 이름표 + 얇은 지시선(장마다 최대 2개)."""
    w = int(tw_(text)) + 6
    line2(img, ax, ay, bx, by, WHT, dash=0)
    rect(img, ax - 1, ay - 1, ax + 2, ay + 2, hx('fee761'))
    x0 = int(bx - w // 2); x0 = max(3, min(267 - w, x0)); y0 = int(by)
    rect(img, x0 - 1, y0 - 1, x0 + w + 1, y0 + 15, INK)
    rect(img, x0, y0, x0 + w, y0 + 14, WHT if col is None else col)
    ntext(img, text, x0 + 3, y0 + 1, INK, shadow=False)

def gauge(img, x, y, val, vmin, vmax, label, col=None):
    """작은 반원 계기(날개 비틀림): 바늘이 값 따라 움직임."""
    col = hx('fee761') if col is None else col
    r = 13
    rect(img, x - r - 3, y - r - 3, x + r + 4, y + 14, INK)
    rect(img, x - r - 2, y - r - 2, x + r + 3, y + 13, hx('262b44'))
    for a in np.linspace(math.pi, 2 * math.pi, 40):
        img[int(y + r * math.sin(a)), int(x + r * math.cos(a))] = hx('8b9bb4')
    k = min(1, max(0, (val - vmin) / (vmax - vmin)))
    a = math.pi + k * math.pi
    line2(img, x, y, x + (r - 2) * math.cos(a), y + (r - 2) * math.sin(a), col)
    rect(img, x - 1, y - 1, x + 2, y + 2, WHT)
    ntext(img, label, x, y + 1, WHT, bold=False, center=True)

def airfoil_lens(img, x, y, theta, label='날개 단면', r=33):
    """확대경: 날개 단면이 지금 비틀림만큼 기울고, 아래로 미는 바람 화살표 길이가 비틀림에 비례."""
    H, W = img.shape[:2]; m = disc_mask(H, W, x, y, r)
    img[m] = hx('262b44')
    yy, xx = np.mgrid[0:H, 0:W]
    # 앞(운동 방향)이 왼쪽: 앞전이 왼쪽 위로 들림
    c_, s_ = math.cos(theta), math.sin(theta); sc = 54
    P = np.array([(u * sc, -v * sc) for (u, v) in AIRF])
    Q = np.c_[P[:, 0] * c_ - P[:, 1] * s_, P[:, 0] * s_ + P[:, 1] * c_]   # 화면 y는 아래가 +: 앞전(왼쪽)이 위로
    pim = Image.new('L', (W, H), 0); ImageDraw.Draw(pim).polygon([(float(a + x), float(b + y)) for (a, b) in Q], fill=255)
    inside = (np.asarray(pim) > 127) & m
    img[inside] = hx('c0cbdc')
    edge = inside & ~(np.roll(inside, 1, 0) & np.roll(inside, -1, 0) & np.roll(inside, 1, 1) & np.roll(inside, -1, 1))
    img[edge] = hx('ffffff')
    top = inside & ~np.roll(inside, -1, 0); img[np.roll(top, 1, 0) & inside] = hx('8b9bb4')
    # 시위선(기준 수평선)과 각도 호
    line2(img, x - r + 6, y, x + r - 6, y, hx('5a6988'), dash=2)
    # 바람: 비틀림이 클수록 길게 아래로
    L = int(4 + 2.2 * math.degrees(max(0, theta)))
    for dx in (-12, 0, 12):
        arrow2(img, x + dx, y + 8, x + dx, min(y + r - 3, y + 8 + L), CYAN, 3, 1)
    circle2(img, x, y, r + 2, INK, 2); circle2(img, x, y, r, hx('fee761'), 2)
    ntext(img, label, x, y + r + 3, WHT, bold=False, center=True)
    ntext(img, f'{math.degrees(theta):.0f}°', x - 6, y - r + 7, hx('fee761'), bold=False)

# ---------- HUD(위 속도 계기) + 장 배너 ----------
def snap_k(f): return 1 - (1 - f) ** 3.5
def hud(img, cx, sid, loop=False):
    r = SEG_RATIO[sid]
    lvl = LADDER.index(r)
    # 왼쪽: 7칸 막대(한 단계 빨라질 때마다 한 칸)
    x0, y0 = 6, 40
    rect(img, x0 - 2, y0 - 2, x0 + 7 * 11 + 1, y0 + 12, INK)
    pop = (cx.u < 0.3 and sid not in ('real', 'mast'))
    for k in range(7):
        on = k <= lvl
        col = ORANGE if on else hx('3a4466')
        if on and k == lvl and pop: col = hx('fee761')
        rect(img, x0 + k * 11, y0, x0 + k * 11 + 9, y0 + 10, col)
        if on: rect(img, x0 + k * 11, y0, x0 + k * 11 + 9, y0 + 2, np.minimum(255, col * 1.3 + 30))
    # 박마다 막대 끝 칸이 번쩍(박 강세)
    if cx.beat_since < 0.12:
        rect(img, x0 + lvl * 11 - 1, y0 - 1, x0 + lvl * 11 + 10, y0 + 11, WHT)
    # 오른쪽: 지금 보이는 회전수(실제 400rpm ÷ 느리게 비율), 바뀔 때 굴러 올라감
    prev = {'mast': 1, 'tilt1': 128, 'tilt2': 64, 'tilt3': 32, 'disc': 16, 'tail': 8, 'end': 4, 'real': 1}[sid]
    if sid == 'mast': prev = 1
    k = min(1, cx.u / 0.4)
    val_new = RPM_MAIN / r; val_old = RPM_MAIN / prev
    v = val_old + (val_new - val_old) * (1 - (1 - k) ** 3)
    s = f'{v:.1f}rpm' if v < 10 else f'{v:.0f}rpm'
    roll = int(3 * (1 - k)) if (k < 1 and prev != r) else 0   # 상자(y 38~54) 안에서만 굴러감
    rect(img, 186, 37, 266, 55, INK); rect(img, 187, 38, 265, 54, hx('262b44'))
    ntext(img, s, 262, 40 + roll, hx('fee761') if roll else WHT, right=True, shadow=False)
    ntext(img, '로터', 190, 40, GREY, bold=False, shadow=False)
    # 빨라지는 순간 '2배 빨리!' 칩(0.3초)
    if pop and sid != 'real':
        fac = prev // r if prev > r else 1
        txt = '실제 속도!' if r == 1 else f'{fac}배 빨리!'
        w = int(tw_(txt)) + 8; bx = 42 - w // 2; by = 38   # 막대 계기 위에 겹쳐 0.3초(자막 칸 침범 없음)
        rect(img, bx - 1, by - 1, bx + w + 1, by + 15, INK); rect(img, bx, by, bx + w, by + 14, RED)
        ntext(img, txt, bx + 4, by + 1, WHT, shadow=False)

def banner(img, sid, u):
    if sid not in CHAPTER: return
    n, q, a = CHAPTER[sid]
    y = 150
    rect(img, 0, y - 2, 270, y + 28, hx('181425'))
    rect(img, 0, y + 28, 270, y + 29, hx('3a4466'))
    # 동그라미 번호
    cxp, cyp = 14, y + 8
    for yy in range(-7, 8):
        for xx in range(-7, 8):
            if xx * xx + yy * yy <= 49: img[cyp + yy, cxp + xx] = ORANGE
    ntext(img, str(n), cxp - 2, cyp - 6, WHT, shadow=False)
    ntext(img, q, 26, y + 1, WHT)
    k = min(1, u / 0.25)
    ntext(img, a, 26, y + 15, RED if k >= 1 else hx('a22633'), bold=False)

# ---------- 카메라 ----------
def oshot(target, yaw, elev, half):
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    fov = 2 * math.degrees(math.atan(half / 30.0))
    return (tuple(np.asarray(target, float) + d * 30.0), tuple(target), fov)
def cam_of(sh): return Cam(sh[0], sh[1], fov=sh[2])
def blend(a, b, k): return cam_blend(a, b, k)
def warped_u(cx):
    """박 강세용: 박 직후 몰아서 진행하는 구간 안 시간."""
    nb = cx.u / cx.beat; k = math.floor(nb + 1e-9); f = nb - k
    return (k + snap_k(f)) * cx.beat

def place(sh, P, xn, yn):
    """샷을 평행 이동해 월드 점 P가 원본 화면 (xn, yn)에 오게."""
    cam = cam_of(sh); S = proj(cam, P); ppu = (240) / cam.ortho
    dx, dy = (S[0] - xn) / ppu, (S[1] - yn) / ppu
    r, u = cam.R[0], cam.R[1]
    sh_ = (tuple(np.asarray(sh[0]) + r * dx - u * dy), tuple(np.asarray(sh[1]) + r * dx - u * dy), sh[2])
    return sh_

SH = {
    'wide': place(oshot((0, 0, 0), 45, 14.4775, 6.4), (-1.2, 1.4, 0), 128, 300),    # 앞오른쪽 3/4, 몸통 전체 + 로터판
    'hub': place(oshot((0, 0, 0), 45, 14.4775, 1.0), (0, 3.0, 0), 135, 222),        # 로터 머리 확대
    'hub2': place(oshot((0, 0, 0), 45, 30.0, 1.25), (0, 3.0, 0), 135, 226),
    'rotor': place(oshot((0, 0, 0), 45, 30.0, 9.5), (0, 3.0, 0), 135, 270),         # 로터판 전체(날개 끝 자취)
    'side': place(oshot((0, 0, 0), 0, 0.0, 9.0), (-0.6, 1.5, 0), 135, 300),         # 정옆(힘 화살표)
    'top': place(oshot((0, 0, 0), -45, 30.0, 9.5), (-1.9, 1.5, 0), 140, 300),       # 뒤오른쪽 위(꼬리)
}

CLIP_Y = 148   # 장 배너(원본 y 148~178) 위는 자막 자리
# ---------- 장면 ----------
def real_scene(cx, t_real, img_bg):
    """실제 속도: 앞으로 날아가는 R44(코 5° 숙임, 로터판 앞으로 기욺). 로터는 흐린 원판."""
    pitch = math.radians(5.0); A = math.radians(5.0)
    Mb = body_xf(pitch)
    ms = [m.xf(Mb) for m in body_meshes()]
    ms += [m.xf(Mb) for m in rotor_meshes(0.0, math.radians(8), A, blades=False)]
    sh = SH['wide']
    cam = cam_of(sh)
    fr = render(ms, cam, M, bg=img_bg)
    hub = (Mb @ np.array([0, HUB_Y, 0, 1.0]))[:3]
    nrm = (Mb[:3, :3] @ np.array([math.sin(A), math.cos(A), 0.0]))   # 앞(+x)으로 기운 판
    blur_disc(fr, cam, hub, nrm, R_MAIN, t_real, RPM_MAIN)
    tc = (Mb @ np.array([XT, YT, ZT, 1.0]))[:3]
    blur_disc(fr, cam, tc, (Mb[:3, :3] @ np.array([0, 0, 1.0])), R_TAIL, t_real, RPM_TAIL, dens=0.4)
    beacon(fr, cam, Mb, cx)
    return fr, cam, Mb

def beacon(fr, cam, Mb, cx):
    """꼬리 위 빨간 충돌 방지등: 박마다 번쩍(이 편의 박 신호)."""
    p = (Mb @ np.array([-6.1, 2.45, 0, 1.0]))[:3]
    S = proj(cam, p); k = cx.beat_since / 0.2
    if k < 1:
        r = int(2 + 6 * k)
        for a in np.linspace(0, 2 * math.pi, 12, endpoint=False):
            line2(fr.col, S[0], S[1], S[0] + r * math.cos(a), S[1] + r * math.sin(a), hx('ff0044') if k < 0.5 else hx('e43b44'))
        rect(fr.col, S[0] - 1, S[1] - 1, S[0] + 2, S[1] + 2, WHT)
    else:
        rect(fr.col, S[0], S[1], S[0] + 1, S[1] + 1, hx('a22633'))

def scroll_of(cx):
    """배경 진행(실제 초). 느린 구간은 실제 경과 = 누적 바퀴 × 0.15초(박 강세로 몰아감)."""
    sid = cx.seg['id']
    if sid in ('real', 'end'): return cx.t
    return cx.mt * REAL_PERIOD

def draw3(cx):
    sid = cx.seg['id']
    u = cx.u; b = cx.beat
    bk = cx.beat_since / b
    if sid in ('real', 'end'):
        bg = background(cx.t, sign_alpha=0.22)
        fr, cam, Mb = real_scene(cx, cx.t, bg)
        img = fr.col
        # 속도선(앞으로 빠르게): 박에 맞춰 길어짐
        for j in range(6):
            yy = 210 + j * 24 + (j % 2) * 7; L = 18 + int(22 * math.exp(-cx.beat_since / 0.15))
            xx = int((300 - (cx.t * 520 + j * 97)) % 330) - 30
            line2(img, xx, yy, xx + L, yy, hx('c0cbdc'), dash=3 if j % 2 else 0)
        if sid == 'end' and u < 4 * b:
            S = proj(cam, (Mb @ np.array([0, HUB_Y, 0, 1.0]))[:3])
            nrm = Mb[:3, :3] @ np.array([math.sin(math.radians(5)), math.cos(math.radians(5)), 0])
            E = proj(cam, (Mb @ np.array([0, HUB_Y, 0, 1.0]))[:3] + nrm * 2.4)
            arrow2(img, S[0], S[1], E[0], E[1], ORANGE, 5, 3)
        hud(img, cx, sid)
        return img
    if sid == 'mast':
        return draw_mast(cx)
    if sid.startswith('tilt'):
        return draw_tilt(cx)
    if sid == 'disc':
        return draw_disc(cx)
    if sid == 'tail':
        return draw_tail(cx)
    return np.zeros((480, 270, 3))

def th0_mast(uw, b):
    """콜렉티브: 박마다 한 칸씩 올라가 2°→14°, 뒤 4박은 8°까지 내려와 유지."""
    nb = uw / b
    lo, hi, mid = math.radians(2), math.radians(14), math.radians(8)
    if nb < 4: return lo + (hi - lo) * min(1, nb / 4)
    return hi + (mid - hi) * min(1, (nb - 4) / 3)

def draw_mast(cx):
    b = cx.beat; uw = warped_u(cx)
    psi0 = 2 * math.pi * cx.mt + 0.6
    th0 = th0_mast(uw, b)
    ms = [m for m in body_meshes()]
    ms += rotor_meshes(psi0, th0, 0.0, hi=0)
    k = cx.u / cx.seg_len
    sh = blend(SH['hub'], SH['hub2'], (k - 0.55) / 0.45) if k > 0.55 else cam_of(SH['hub'])
    cam = sh
    bg = background(scroll_of(cx))
    fr = render(ms, cam, M, bg=bg)
    img = fr.col
    img[:CLIP_Y] = bg[:CLIP_Y]   # 가까이 본 날개가 자막 칸(원본 y<148)으로 뻗지 않게: 배너 아래 창으로만 보임
    # 박 강세: 지금 미는 피치 링크 위 끝에 별
    ys = swash_y(th0)
    lead = horn_lead(); rs = math.hypot(HORN, HORN_R)
    for kk in range(2):
        psi = psi0 + kk * math.pi
        Mb = chain(T(0, HUB_Y, 0), Ry(math.pi + psi), Rx(th0))
        ht = (Mb @ np.array([HORN_R, 0, -HORN, 1.0]))[:3]
        S = proj(cam, ht)
        if cx.beat_since < 0.2 and cx.u < 7 * b: star(img, S[0], S[1], cx.beat_since / 0.2)
        # 위로 미는 화살표(오르는 동안)
        if (uw / b) < 4 and 0 < (uw / b) % 1 < 0.6:
            arrow2(img, S[0] + 9, S[1] + 18, S[0] + 9, S[1] + 4, hx('fee761'), 3, 1)
    # 스와시플레이트 오르내림 화살표
    Ssw = proj(cam, (0.0, ys, 0.0)); Sw2 = proj(cam, (0.0, ys - 0.0, 0.24))
    nb = uw / b
    if nb < 4: arrow2(img, Sw2[0] + 26, Ssw[1] + 14, Sw2[0] + 26, Ssw[1] - 6, ORANGE, 4, 3)
    elif nb < 7: arrow2(img, Sw2[0] + 26, Ssw[1] - 6, Sw2[0] + 26, Ssw[1] + 12, hx('8b9bb4'), 4, 1)
    # 날개 비틀림 계기(노란 끝 날개 쪽)
    airfoil_lens(img, 228, 228, th0)
    callout(img, '스와시플레이트', Ssw[0] - 30, Ssw[1] + 4, 70, 372)
    Spl = proj(cam, (0, ys + 0.18, 0.0))
    if cx.u > 3 * b:
        psi = psi0; d = blade_dir(psi + lead)
        Sl = proj(cam, (d[0] * rs, ys + 0.2, d[2] * rs))
        callout(img, '피치 링크', Sl[0], Sl[1], 200, 338)
    banner(img, 'mast', cx.u)
    hud(img, cx, 'mast')
    return img

def tilt_A(cx):
    """사이클릭: tilt1 4박 동안 박마다 한 칸씩 0→6°, 이후 유지."""
    sid = cx.seg['id']
    if sid == 'tilt1':
        nb = warped_u(cx) / cx.beat; return math.radians(6) * min(1, nb / 4)
    return math.radians(6)

def tilt_u(cx):
    """세 구간(tilt1~3)을 하나의 장면 시간으로."""
    off = {'tilt1': 0, 'tilt2': 1, 'tilt3': 2}[cx.seg['id']] * 4 * cx.beat
    return off + cx.u

def draw_tilt(cx):
    b = cx.beat; U = tilt_u(cx); L = 12 * b
    psi0 = 2 * math.pi * cx.mt + 0.6
    th0 = math.radians(8); A = tilt_A(cx)
    sid = cx.seg['id']
    # 카메라: 로터 머리(위에서 30°)에서 4박 머물고 → 8박에 걸쳐 로터판 전체로 부드럽게 물러남(끊김 없음)
    k = (U - 3.5 * b) / (5.5 * b)
    cam = blend(SH['hub2'], SH['rotor'], k)
    ms = [m for m in body_meshes()]
    ms += rotor_meshes(psi0, th0, A, beta_scale=1.0, hi=0)
    bg = background(scroll_of(cx))
    fr = render(ms, cam, M, bg=bg)
    # 날개 끝 자취(지난 3/4바퀴): 높이에 따라 색
    zoom_k = min(1, max(0, k))
    if zoom_k > 0.25:
        pts = []
        for j in range(97):
            psi = 2 * math.pi * j / 96; be = flap_at(psi, A)
            pts.append(np.array([0, HUB_Y, 0]) + R_MAIN * math.cos(be) * blade_dir(psi) + np.array([0, R_MAIN * math.sin(be), 0]))
        for j in range(96):
            be = flap_at(2 * math.pi * (j + 0.5) / 96, A)
            hcol = hx('fee761') if be > 0.03 else (hx('e43b44') if be < -0.03 else hx('c0cbdc'))
            line3(fr, pts[j], pts[j + 1], hcol, depth=False)
            line3(fr, pts[j] + np.array([0, -0.06, 0]), pts[j + 1] + np.array([0, -0.06, 0]), hcol, depth=False)
    img = fr.col
    img[:CLIP_Y] = bg[:CLIP_Y]
    # 오른쪽(비틀림 최소)과 앞(가장 낮음) 표시
    S_r = proj(cam, (0, HUB_Y, R_MAIN)); S_f = proj(cam, (R_MAIN, HUB_Y - R_MAIN * math.sin(A), 0))
    if zoom_k > 0.6 and sid in ('tilt2', 'tilt3'):
        callout(img, '덜 비틂', S_r[0], S_r[1], S_r[0] - 10, S_r[1] + 22, hx('86c8f0'))
        if sid == 'tilt3' or cx.u > 2 * b:
            callout(img, '가장 낮음', S_f[0], S_f[1], S_f[0] - 6, S_f[1] - 30, hx('f6757a'))
    elif sid == 'tilt1':
        ys = swash_y(th0); Ssw = proj(cam, (0, ys, 0.2))
        callout(img, '기울어진 원판', Ssw[0], Ssw[1], 72, 368)
    # 노란 날개의 비틀림 계기(지금 값)
    th = pitch_at(psi0, th0, A)
    airfoil_lens(img, 228, 228, th, '노란 날개 단면')
    # 박 강세: 노란 날개 끝/피치 링크 위에 별
    if cx.beat_since < 0.2:
        be = flap_at(psi0, A)
        P = np.array([0, HUB_Y, 0]) + R_MAIN * math.cos(be) * blade_dir(psi0) + np.array([0, R_MAIN * math.sin(be), 0])
        if zoom_k < 0.3:
            lead = horn_lead(); P = (chain(T(0, HUB_Y, 0), Ry(math.pi + psi0), Rz(be), Rx(th)) @ np.array([HORN_R, 0, -HORN, 1.0]))[:3]
        S = proj(cam, P)
        if 0 <= S[1] < 480: star(img, S[0], S[1], cx.beat_since / 0.2)
    banner(img, sid, cx.u if sid == 'tilt1' else 1.0)
    hud(img, cx, sid)
    return img

def draw_disc(cx):
    b = cx.beat; uw = warped_u(cx); nb = uw / b
    psi0 = 2 * math.pi * cx.mt + 0.6
    # 박마다 한 칸씩: 0~3박 판이 기욺(0→6°), 4~7박 몸통이 따라 숙임(0→5°)
    A = math.radians(6) * min(1, nb / 4)
    pitch = math.radians(5) * min(1, max(0, (nb - 4) / 3))
    Mb = body_xf(pitch)
    th0 = math.radians(8)
    ms = [m.xf(Mb) for m in body_meshes()] + [m.xf(Mb) for m in rotor_meshes(psi0, th0, A, hi=0)]
    k = cx.u / cx.seg_len
    sh = SH['side']
    e, tg, fv = sh
    pan = np.array([0.35 * k, 0, 0])
    cam = Cam(np.asarray(e) + pan, np.asarray(tg) + pan, fov=fv * (1 - 0.06 * k))
    bg = background(scroll_of(cx), sign_alpha=0.0)
    fr = render(ms, cam, M, bg=bg)
    img = fr.col
    # 힘 화살표: 판에 수직(주황), 위(흰 점선)·앞(노랑)으로 나눔
    hub = (Mb @ np.array([0, HUB_Y, 0, 1.0]))[:3]
    tot = A + pitch
    nrm = np.array([math.sin(tot), math.cos(tot), 0.0])
    F = 2.6
    S0 = proj(cam, hub); S1 = proj(cam, hub + nrm * F)
    dv = np.array([math.cos(tot), -math.sin(tot), 0.0])
    Dl = proj(cam, hub - dv * R_MAIN); Dr = proj(cam, hub + dv * R_MAIN)
    for o in (-1, 0, 1):
        line2(img, Dl[0], Dl[1] + o, Dr[0], Dr[1] + o, hx('86c8f0') if o else WHT, dash=0)
    Sv = proj(cam, hub + np.array([0, nrm[1] * F, 0])); Sh = proj(cam, hub + np.array([nrm[0] * F * 4, 0, 0]))
    pulse = 1 if cx.beat_since < 0.12 else 0
    if nb >= 2:
        line2(img, S0[0], S0[1], Sv[0], Sv[1], WHT, dash=2)
        ntext(img, '뜨는 힘', Sv[0] - 50, Sv[1] - 2, WHT, bold=False)
    arrow2(img, S0[0], S0[1], S1[0], S1[1], ORANGE, 5 + pulse, 3)
    if nb >= 2 and tot > 0.01:
        arrow2(img, S0[0], S0[1] - 0, Sh[0], Sh[1], hx('fee761'), 5 + pulse, 3)
        ntext(img, '가는 힘', Sh[0] - 8, Sh[1] - 16, hx('fee761'))
    Dm = proj(cam, hub - dv * R_MAIN * 0.7)
    callout(img, '날개판(로터판)', Dm[0], Dm[1], 70, 372)
    if cx.beat_since < 0.2: star(img, S1[0], S1[1], cx.beat_since / 0.2)
    banner(img, 'disc', cx.u)
    hud(img, cx, 'disc')
    return img

def tail_yaw(cx):
    """꼬리 날개가 없다고 치면(첫 4박) 몸통이 반대로 돌기 시작 → 꼬리 날개가 밀어 다시 0으로(뒤 4박)."""
    nb = warped_u(cx) / cx.beat
    if nb < 4: return math.radians(28) * (nb / 4) ** 2
    return math.radians(28) * max(0, 1 - (nb - 4) / 2.5) ** 2

def draw_tail(cx):
    b = cx.beat; nb = warped_u(cx) / b
    psi0 = 2 * math.pi * cx.mt + 0.6
    yaw = tail_yaw(cx)
    Mb = body_xf(0.0, yaw)
    ms = [m.xf(Mb) for m in body_meshes()] + [m.xf(Mb) for m in rotor_meshes(psi0, math.radians(8), 0.0, hi=0)]
    k = cx.u / cx.seg_len
    e, tg, fv = SH['top']
    cam = Cam(e, tg, fov=fv * (1 - 0.08 * k))
    bg = background(scroll_of(cx))
    fr = render(ms, cam, M, bg=bg)
    t_vis = cx.mt * REAL_PERIOD * 1.0
    tail_on = nb >= 4
    tc = (Mb @ np.array([XT, YT, ZT, 1.0]))[:3]
    if tail_on:
        # 꼬리 로터: 보이는 속도(1/4) = 실제 꼬리 rpm ÷ 4 → 흐린 원판
        blur_disc(fr, cam, tc, Mb[:3, :3] @ np.array([0, 0, 1.0]), R_TAIL, cx.mt * REAL_PERIOD, RPM_TAIL, dens=0.45, tone=(hx('fee761'), hx('ffffff')))
    img = fr.col
    # 몸통이 돌려는 방향(빨강 굽은 화살표, 위에서 봐서 시계 방향 = 코가 오른쪽)
    c0 = (Mb @ np.array([0, 2.1, 0, 1.0]))[:3]
    pts = []
    for a in np.linspace(-0.2, 1.2, 16):
        P = c0 + 2.0 * np.array([math.cos(a), 0, math.sin(a)])
        pts.append(proj(cam, P))
    colr = RED if not tail_on else hx('733e39')
    for i in range(len(pts) - 1): line2(img, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], colr)
    for i in range(len(pts) - 1): line2(img, pts[i][0], pts[i][1] + 1, pts[i + 1][0], pts[i + 1][1] + 1, colr)
    arrow2(img, pts[-2][0], pts[-2][1], pts[-1][0], pts[-1][1], colr, 5, 3)
    # 주 로터 회전 방향(위에서 봐서 반시계)
    pr = []
    for a in np.linspace(2.2, 3.6, 14):
        P = np.array([0, HUB_Y + 0.3, 0]) + 3.6 * np.array([math.cos(a), 0, -math.sin(a)])
        pr.append(proj(cam, (Mb @ np.r_[P, 1.0])[:3]))
    for i in range(len(pr) - 1): line2(img, pr[i][0], pr[i][1], pr[i + 1][0], pr[i + 1][1], CYAN)
    arrow2(img, pr[-2][0], pr[-2][1], pr[-1][0], pr[-1][1], CYAN, 4, 1)
    St = proj(cam, tc)
    if tail_on:
        Sp = proj(cam, tc + Mb[:3, :3] @ np.array([0, 0, 1.6]))
        arrow2(img, St[0], St[1], Sp[0], Sp[1], hx('fee761'), 5 + (1 if cx.beat_since < 0.12 else 0), 3)
        callout(img, f'꼬리 {RPM_TAIL:,.0f}rpm', St[0], St[1], St[0] + 30, St[1] + 34)
        if cx.beat_since < 0.2: star(img, Sp[0], Sp[1], cx.beat_since / 0.2)
    else:
        # 꼬리 날개가 없다면: 빨간 X
        for o in range(-1, 2):
            line2(img, St[0] - 7, St[1] - 7 + o, St[0] + 7, St[1] + 7 + o, RED); line2(img, St[0] - 7, St[1] + 7 + o, St[0] + 7, St[1] - 7 + o, RED)
        ntext(img, '꼬리가 없다면?', max(4, St[0] - 34), St[1] + 14, WHT)
        if cx.beat_since < 0.2: star(img, pts[-1][0], pts[-1][1], cx.beat_since / 0.2, RED)
    banner(img, 'tail', cx.u)
    hud(img, cx, 'tail')
    return img

# ---------- 소리: 박에 맞춘 딸깍 + rpm 따라 오르는 로터음(로터 칼날 '훅' 소리) ----------
import dp_core as _dpc, chip as _chip
_orig_music = _dpc.Episode.music
def _music(self):
    a = _orig_music(self)
    if getattr(self.m, '__name__', '') != __name__: return a
    SR = _chip.SR; n = len(a); t = np.arange(n) / SR
    sfx = np.zeros(n)
    # 지금 구간의 느리게 비율
    rat = np.ones(n)
    for s in self.segs:
        i0, i1 = int(s['t0'] * SR), int(s['t1'] * SR); rat[i0:i1] = SEG_RATIO[s['id']]
    rpm = RPM_MAIN / rat
    # 엔진·변속기 윙: 음높이 = 기본 + x2마다 +6반음(실제 속도에서 가장 높음)
    steps = np.log2(rat)                       # 0(실제)~7(1/128)
    f0 = 330.0 * 2 ** (-6 * steps / 12)
    ph = np.cumsum(2 * np.pi * f0 / SR)
    whine = (np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.2 * np.sign(np.sin(3 * ph))) * 0.1
    # 칼날 지나가는 '훅': 날개 2장 → 1바퀴에 2번. 보이는 rpm 기준
    bp = np.cumsum(2 * rpm / 60 / SR)
    fracb = bp % 1
    nz = _chip.noise(n / SR + 0.1, 1.0)[:n]
    # 저음 쿵쿵이 킥 검사(40~160Hz)에 섞이지 않게 고역만
    nz = nz - np.convolve(nz, np.ones(12) / 12, mode='same')
    whup = nz * np.exp(-fracb * 6) * 0.5
    sfx += whine + whup
    # 꼬리 구간: 꼬리 로터 버즈(실제 rpm ÷ 4)
    for s in self.segs:
        if s['id'] in ('tail', 'real', 'end'):
            i0, i1 = int(s['t0'] * SR), int(s['t1'] * SR)
            fr_ = RPM_TAIL / SEG_RATIO[s['id']] / 60 * 2
            tt = t[i0:i1]
            if s['id'] == 'tail': tt = tt[(tt - s['t0']) >= 4 * self.beat] if False else tt
            buzz = np.sign(np.sin(2 * np.pi * fr_ * tt)) * 0.04
            if s['id'] == 'tail': buzz[(tt - s['t0']) < 4 * self.beat] = 0
            sfx[i0:i1] += buzz
    # 박마다 금속 딸깍(서보·링크) — 강세가 박 위에 오게
    for kb in range(int(self.dur / self.beat)):
        tb = kb * self.beat; i = int(tb * SR)
        cl = _chip.noise(0.03, 0.004); pu = _chip.pulse(2600 if kb % 4 else 1800, 0.014, 0.5); cl[:len(pu)] += pu * 0.5
        seg = sfx[i:i + len(cl)]; seg += cl[:len(seg)] * (0.55 if kb % 4 == 0 else 0.35)
    # 구간이 빨라지는 순간 휙
    for s in self.segs[1:]:
        i = int(s['t0'] * SR); m_ = int(0.4 * SR)
        w = _chip.noise(0.4, 1.0)[:m_] * np.sin(np.linspace(0, np.pi, m_)) ** 2
        seg = sfx[i:i + m_]; seg += w[:len(seg)] * 0.3
    # 음악보다 약 6dB 작게
    ma = np.sqrt(np.mean(a ** 2)) + 1e-9; ms_ = np.sqrt(np.mean(sfx ** 2)) + 1e-9
    out = a + sfx * (ma / ms_) * 0.5
    out = np.tanh(out * 1.1); out = out / max(1e-6, np.abs(out).max()) * 0.85
    return out.astype(np.float32)
_dpc.Episode.music = _music
