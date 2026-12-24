"""드라이기 편(원리 #46, 2세대 3D 도트, 속도 사다리). 단위 1 = 1cm.
실제 구조(iFixit 'Hair dryer - How does it work', HowStuffWorks): 뒤 흡입망 → 축류 팬 → 작은 직류 모터(RS-365급, 지름 28mm·몸통 32mm,
12~17V 직류에서 약 20,000rpm, 다이오드 브리지로 교류→직류, 열선 일부가 전압을 나눠 모터에 줌) → 운모 십자판에 감은 니크롬 열선 →
바이메탈 온도 스위치(약 100°C에서 열림) → 앞 출구망. 통 지름 72mm·길이 약 22cm·손잡이 10.5cm는 보통 드라이기 크기(가정).
속도 사다리: 실제 20,000rpm 1마디 → 1024배 느리게(모터) → 256배(팬) → 64배(열선) → 16배(안전장치) → 4배(출구) → 실제 속도(첫 장면과 같음).
노래 beats/n-dryer 84bpm 13마디(37.1초). 한 사이클 = 8박(2마디)이라 효과음 위상 k/8 = k번째 박."""
import numpy as np, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import MATS, ease, lerp, hash01, arrow2
from PIL import Image, ImageDraw, ImageFont
import dp_core as _dpc, chip as _chip

ENGINE3 = True
WATERMARK = True
TEXT_PLATE = True
NEXT_TEXT = '다음 원리: 프린터는 어떻게 글자를 찍을까?'
SCENE_Y = 120
CYCLE_BEATS = 8
RPM = 20000.0                      # iFixit: 12~17V 직류에서 약 20,000rpm
RPS = RPM / 60.0                   # 1초에 333.3바퀴
REAL_PERIOD = 60.0 / RPM           # 한 바퀴 3ms
Q_LPS = 16.7                       # NIST NBSIR 76-1112 드라이어 바람양 약 16.7×10^-3 m³/s
R_IN = 3.4                         # 통 안 반지름(cm)
V_BARREL = Q_LPS * 1000 / (math.pi * R_IN ** 2)   # 통 안 바람 속도 cm/s (약 460 = 4.6m/s)
F = {'real': 1, 'motor': 1024, 'fan': 256, 'coil': 64, 'safe': 16, 'nozzle': 4, 'end': 1}
STEP = {'real': 6, 'motor': 1, 'fan': 2, 'coil': 3, 'safe': 4, 'nozzle': 5, 'end': 6}
def rpm_txt(f):
    r = RPM / f
    return f'{r:,.1f}' if r < 1000 else f'{r:,.0f}'

SEGMENTS = [
    dict(id='real', bars=1, label='실제 속도',
         caps=[(0, '드라이기 팬은', '1초에 333바퀴', '333 turns every second'),
               (2, '뜨거운 바람은', '어디서 나올까?', 'Where does the heat come from?')]),
    dict(id='motor', bars=2, label=f"{F['motor']}배 느리게",
         caps=[(0, '1024배 느리게', '속을 열어 보자', '1024x slower: look inside'),
               (2, '안쪽 코일에', '전기가 흐르면', 'Current flows in the coils'),
               (4, '자석을 밀어내며', '빙글 돈다', 'they push off the magnets'),
               (6, '12~17V 직류', '작은 모터', 'a tiny 12-17 V DC motor')]),
    dict(id='fan', bars=2, label=f"{F['fan']}배 느리게",
         caps=[(0, '모터 축 끝에', '날개가 달렸다', 'A fan sits on the shaft'),
               (2, '뒤에서 공기를', '빨아들여', 'It sucks air in at the back'),
               (4, '1초에 약 17L', '앞으로 민다', 'and pushes ~17 L a second'),
               (6, '우유 1L 팩', '17개 분량!', '17 milk cartons a second')]),
    dict(id='coil', bars=2, label=f"{F['coil']}배 느리게",
         caps=[(0, '바람이 지나는', '니크롬 열선', 'Air flows over nichrome'),
               (2, '전기가 잘 안 통해', '뜨겁게 달아오름', 'A poor conductor gets hot'),
               (4, '반전! 모터 전기도', '열선이 나눠 준다', 'Twist: the heater feeds the motor'),
               (6, '전압을 낮추고', '직류로 바꿔 씀', 'stepped down, turned into DC')]),
    dict(id='safe', bars=2, label=f"{F['safe']}배 느리게",
         caps=[(0, '흡입구를 막으면?', '바람이 줄어든다', 'Block the intake...'),
               (2, '온도가 치솟아', '약 100°C!', 'the heat shoots up'),
               (4, '바이메탈이 휘어', '딸깍! 전기 끊음', 'the bimetal bends: click, off'),
               (6, '식으면 다시', '딸깍 붙는다', 'cools down, clicks back on')]),
    dict(id='nozzle', bars=2, label=f"{F['nozzle']}배 느리게",
         caps=[(0, '나오는 바람은', '45~86°C', 'Air out: 45-86 °C'),
               (2, '두피는 60°C 넘으면', '화상 위험', 'Over 60 °C can burn skin'),
               (4, '그래서 머리와', '거리를 두고 써', 'so keep some distance'),
               (6, '5,000rpm도', '아직 4배 느림', '5,000 rpm: still 4x slow')]),
    dict(id='end', bars=2, label='실제 속도',
         caps=[(0, '모터가 돌리고', '열선이 데운다', 'The motor spins, the wire heats'),
               (2, '1초에 333바퀴', '= 뜨거운 바람', '333 turns a second = hot air')]),
]
BANNER = {'motor': ('1', '무엇이 돌리나?', '12~17V 직류 모터'),
          'fan': ('2', '바람은 어디서?', '뒤에서 빨아 앞으로'),
          'coil': ('3', '무엇이 데우나?', '니크롬 열선'),
          'safe': ('4', '왜 안 탈까?', '바이메탈 온도 스위치'),
          'nozzle': ('5', '얼마나 뜨겁나?', '바람 45~86°C')}
PAIN = {'motor': '축에 머리카락 = 모터 멈춤',
        'fan': '1초에 우유팩 17개 분량',
        'coil': '니크롬 = 구리보다 67배 안 통함',
        'safe': '흡입구 막힘 = 딸깍 꺼짐',
        'nozzle': '통 안 바람 초속 4.6m'}
_b = lambda k: k / 8
SFX = {
    'real': [(0.0, 'whoosh', 0.8), (_b(1), 'tick', 0.5), (_b(2), 'whoosh', 0.7), (_b(3), 'tick', 0.5)],
    'motor': [(0.0, 'clunk', 0.8)] + [(_b(k), 'tick', 0.7 if k % 2 == 0 else 0.45) for k in range(8)],
    'fan': [(_b(k), 'whoosh', 0.45) for k in range(0, 8, 2)] + [(_b(k), 'tick', 0.45) for k in range(1, 8, 2)],
    'coil': [(_b(k), 'hiss', 0.45) for k in range(8)] + [(_b(4), 'buzz', 0.8)],
    'safe': [(_b(k), 'tick', 0.5) for k in (0, 1, 2, 3, 5, 7)] + [(_b(4), 'click', 1.0), (_b(4), 'clunk', 0.6), (_b(6), 'click', 1.0)],
    'nozzle': [(_b(k), 'whoosh', 0.5) for k in range(8)],
    'end': [(_b(k), 'whoosh', 0.6) for k in range(0, 8, 2)] + [(_b(k), 'tick', 0.45) for k in range(1, 8, 2)],
}

# =====================================================================
# 모터 윙 소리: 회전수 따라 높이가 오름(한 칸 = 4배 = +6반음, 실제 속도에서 가장 높음). 이 편이 불러올 때만 덧붙임.
_orig_music = _dpc.Episode.music
def _music(self):
    out = _orig_music(self)
    if getattr(self.m, '__name__', '') != __name__: return out
    SR = _chip.SR; n = len(out); t = np.arange(n) / SR
    fq = np.zeros(n); amp = np.zeros(n); air = np.zeros(n)
    for s in self.segs:
        i0, i1 = int(s['t0'] * SR), min(n, int(s['t1'] * SR))
        st = STEP[s['id']]; fq[i0:i1] = 1150.0 * 2 ** (-(6 - st) * 0.5)
        amp[i0:i1] = 0.55 + 0.09 * st; air[i0:i1] = 0.25 + 0.75 * (st / 6) ** 2
    k = int(0.12 * SR); ker = np.ones(k) / k
    fq = np.convolve(fq, ker, 'same'); amp = np.convolve(amp, ker, 'same'); air = np.convolve(air, ker, 'same')
    fq[:k] = fq[k]; fq[-k:] = fq[-k - 1]; amp[:k] = amp[k]; air[:k] = air[k]
    ph = 2 * np.pi * np.cumsum(fq * (1 + 0.004 * np.sin(2 * np.pi * 5.5 * t))) / SR
    wh = (np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.15 * np.sin(3 * ph)) * amp
    rng = np.random.default_rng(46); nz = rng.standard_normal(n)
    nz = np.convolve(nz, np.ones(6) / 6, 'same') - np.convolve(nz, np.ones(60) / 60, 'same')
    wh = wh + nz * air * 2.2
    rm = np.sqrt(np.mean(out ** 2)) + 1e-9; rw = np.sqrt(np.mean(wh ** 2)) + 1e-9
    out = out + wh * (rm / rw) * 0.5            # 음악보다 약 6dB 작게
    out = out / max(1e-6, np.abs(out).max()) * 0.85
    return out.astype(np.float32)
_dpc.Episode.music = _music

# =====================================================================
# 시간: 누적 회전·바람 이동(박 강세로 휜 시간 그대로 써서 박마다 '탁' 빨라짐)
def seg_times(cx):
    return cx.ep.segs, cx.si
def u_warp(cx):
    s = cx.seg
    return min(cx.seg_len, max(0.0, cx.mt * CYCLE_BEATS * cx.beat - s['t0']))
def cover(cx, u):
    """안전장치 장: 흡입구 덮개 0~1 (1~2박 덮고 4.5~5.5박 걷음)."""
    if cx.seg['id'] != 'safe': return 0.0
    b = u / cx.beat
    return ease((b - 1.0) / 1.0) * (1 - ease((b - 4.5) / 1.0))
def flow(sid, b):
    if sid != 'safe': return 1.0
    return 1 - 0.75 * (ease((b - 1.0) / 1.0) * (1 - ease((b - 4.5) / 1.0)))
def cum(cx, kind):
    """kind 'rev' = 팬 누적 회전수, 'air' = 바람 누적 이동(cm)."""
    segs, i = seg_times(cx); tot = 0.0
    for j, s in enumerate(segs):
        f = F[s['id']]; rate = RPS / f if kind == 'rev' else V_BARREL / f
        if j < i:
            L = s['t1'] - s['t0']
            if kind == 'air' and s['id'] == 'safe':
                bb = np.linspace(0, L / cx.beat, 81); tot += rate * np.trapezoid([flow('safe', x) for x in bb], bb * cx.beat)
            else: tot += rate * L
        elif j == i:
            uw = u_warp(cx) if s.get('label') != '실제 속도' else cx.u
            if kind == 'air' and s['id'] == 'safe':
                bb = np.linspace(0, uw / cx.beat, 41); tot += rate * np.trapezoid([flow('safe', x) for x in bb], bb * cx.beat)
            else: tot += rate * uw
            break
    return tot

# =====================================================================
# 치수(cm). 통 축 = x축(뒤 -x, 앞 +x), 손잡이는 아래. 앞쪽 절반(z>0)을 잘라 단면을 보임.
CL = ((0, 0, 1), 0.0)
OUT = [(3.15, -11.0), (3.55, -10.6), (3.6, -10.0), (3.6, 7.0), (3.25, 9.6), (2.95, 10.6)]
INN = [(2.85, -10.9), (3.4, -10.45), (3.4, 7.0), (3.05, 9.6), (2.75, 10.6)]
X_GR, X_FAN, X_M0, X_M1 = -10.75, -9.25, -8.2, -5.0
X_C0, X_C1 = -3.4, 6.0
X_NOZ = 10.6
MC = (X_M0 + X_M1) / 2
RYX = Rz(-math.pi / 2)              # lathe(y축) → x축
EXX = Ry(math.pi / 2)               # extrude(z축) → x축 (다각형 (px,py) → (y=py, z=-px))
def hx3(h): return hx(h)

M = dict(MATS)
M['shell'] = ramp('3a2804', '6e4c08', 'b8860e', 'e8b020', 'ffd23c', 'fff4b0')
M['inner'] = ramp('0c0c14', '15151f', '1e1f2c', '2a2c3c', '3a3d52', '565a72')
M['mica'] = ramp('1e1418', '2e2024', '3e2c2e', '553c38', '6e4c44', '8a6050')
M['magN'] = ramp('2e0810', '5e101c', '981c28', 'cc3030', 'ee5a44', 'ffb49a')
M['magS'] = ramp('0a1636', '122a62', '1a4496', '2a66c4', '4e92e6', 'b4dcff')
M['fan'] = ramp('0a1636', '163262', '22509a', '3474c8', '5aa0ea', 'c4e4ff')
M['grip'] = ramp('08080c', '101016', '1a1a22', '262630', '363644', '545466')
M['cloth'] = ramp('1e1a28', '322c40', '4a4260', '645a80', '8478a0', 'b0a4c8')
M['_shiny'] = {'steel', 'copper', 'brass', 'alu2'}

def section(prof_out, prof_in, mat='cut'):
    """통 벽 단면(z=0, 위·아래)."""
    up = [(x, r) for (r, x) in prof_out] + [(x, r) for (r, x) in prof_in][::-1]
    dn = [(x, -r) for (x, r) in up][::-1]
    return [extrude(up, 0.02, mat, oid=301).xf(T(0, 0, -0.012)), extrude(dn, 0.02, mat, oid=301).xf(T(0, 0, -0.012))]

def ring_x(r, w, x, mat, oid, clip=CL, n=28):
    return tube(r + w / 2, r - w / 2, 0.25, n, mat, clip=clip, oid=oid).xf(chain(T(x, 0, 0), RYX))

_ST = {}
XC = ((-1, 0, 0), 9.9)          # 팬 장: 뒤 뚜껑·흡입망을 잘라 팬을 정면으로
def static(rc=False):
    if rc in _ST: return _ST[rc]
    ms = []
    CS = [CL, XC] if rc else CL
    ms.append(lathe(OUT, 36, 'shell', close=False, clip=CS, oid=1).xf(RYX))
    ms.append(lathe(INN, 36, 'inner', close=False, clip=CS, oid=2).xf(RYX))
    for m_ in section(OUT, INN):
        if rc: m_.clip = XC
        ms.append(m_)
    # 뒤 흡입망 + 먼지망, 앞 출구망(고리 + 살)
    for r in (0.9, 1.75, 2.6):
        if not rc: ms.append(ring_x(r, 0.16, X_GR, 'grip', 10))
    for r in (0.85, 1.65, 2.4):
        ms.append(ring_x(r, 0.14, X_NOZ - 0.1, 'grip', 11))
    for k in range(6):
        a = k * math.pi / 3 + 0.3
        for (xx, rr, oid) in ((X_GR, 3.0, 10), (X_NOZ - 0.1, 2.75, 11)):
            if -math.sin(a) > 0.05: continue      # 잘린 쪽(z>0) 살은 생략
            if rc and xx == X_GR: continue
            ms.append(box(0.2, rr, 0.14, 'grip', oid=oid).xf(chain(T(xx, 0, 0), Rx(a), T(0, rr / 2, 0))))
    # 모터 받침 살(뒤쪽 하나)
    ms.append(box(0.5, 2.0, 0.3, 'grip', oid=12).xf(T(MC, 0, -2.4)))
    ms.append(box(0.5, 2.0, 0.3, 'grip', oid=12).xf(chain(T(MC, 0, 0), Rx(-math.pi * 0.62), T(0, 2.4, 0))))
    # 모터 통(RS-365: 지름 2.8, 길이 3.2) - 앞 절반 잘림
    ms.append(cyl(1.4, X_M1 - X_M0, 28, 'steel', clip=CL, cap='inner', oid=20).xf(chain(T(MC, 0, 0), RYX)))
    ms.append(cyl(1.25, 0.35, 24, 'white', clip=CL, cap='inner', oid=21).xf(chain(T(X_M1 + 0.15, 0, 0), RYX)))
    # 자석 두 개(위 N 빨강, 아래 S 파랑)
    for (c0, mat) in ((math.pi / 2, 'magN'), (-math.pi / 2, 'magS')):
        pts = [(1.33 * math.cos(c0 + a), 1.33 * math.sin(c0 + a)) for a in np.linspace(-1.0, 1.0, 9)]
        pts += [(1.1 * math.cos(c0 + a), 1.1 * math.sin(c0 + a)) for a in np.linspace(1.0, -1.0, 9)]
        ms.append(extrude(pts, 2.4, mat, clip=CL, cap='cut', oid=22 if mat == 'magN' else 23).xf(chain(T(MC - 0.2, 0, 0), EXX)))
    # 브러시(위·아래), 정류자 쪽
    for s in (1, -1):
        ms.append(box(0.35, 0.45, 0.3, 'dark', oid=24).xf(T(X_M1 - 0.42, s * 0.58, 0)))
    # 운모 십자판(45° 돌린 두 장) + 열선은 점으로
    for a in (math.pi / 4, -math.pi / 4):
        ms.append(box(X_C1 - X_C0 + 0.4, 6.5, 0.07, 'mica', clip=CL, cap='mica', oid=30).xf(chain(T((X_C0 + X_C1) / 2, 0, 0), Rx(a))))
    # 바이메탈 받침, 고정 접점
    ms.append(box(0.5, 0.35, 0.7, 'grip', oid=40).xf(T(BM_X0 - 0.2, BM_Y - 0.05, BM_Z)))
    ms.append(cyl(0.07, 0.5, 8, 'steel', oid=41).xf(T(BM_X0 + 1.78, BM_Y - 0.25, BM_Z)))
    ms.append(cyl(0.13, 0.06, 10, 'steel', oid=42).xf(T(BM_X0 + 1.78, BM_Y + 0.02, BM_Z)))
    # 손잡이(속 빈 상자, 앞 절반 잘림) + 고무 손잡이 + 스위치 + 다이오드 브리지 + 전선
    HM = chain(T(-2.3, -2.6, 0), Rz(-0.22))
    ms.append(box(3.0, 10.5, 2.8, 'shell', clip=CL, cap='inner', oid=50).xf(chain(HM, T(0, -5.25, 0))))
    ms.append(box(3.08, 4.6, 2.88, 'grip', clip=CL, cap='inner', oid=51).xf(chain(HM, T(0, -7.7, 0))))
    ms.append(box(0.35, 1.5, 1.0, 'grip', oid=52).xf(chain(HM, T(1.6, -2.6, -0.3))))
    ms.append(box(0.3, 0.5, 0.6, 'red', oid=53).xf(chain(HM, T(1.78, -2.3, -0.3))))
    ms.append(box(1.0, 1.0, 0.5, 'black', oid=54).xf(chain(HM, T(-0.2, -4.2, -0.6))))
    ms.append(cyl(0.42, 2.4, 12, 'grip', oid=55).xf(chain(HM, T(0, -11.4, 0))))
    _ST[rc] = ms
    return ms

BM_X0, BM_Y, BM_Z = 6.45, 1.15, -1.1       # 바이메탈 띠 시작(운모판 앞 끝에 붙은 받침)
HMAT = chain(T(-2.3, -2.6, 0), Rz(-0.22))
def hpt(x, y, z=0.0):
    return (HMAT @ np.array([x, y, z, 1.0]))[:3]

def armature(th):
    """회전자: 극 3개(적층 철심 + 구리 감은 선) + 정류자 + 축. 축 x."""
    ms = []
    R = chain(T(MC - 0.25, 0, 0), Rx(th))
    for k in range(3):
        b = k * 2 * math.pi / 3
        shoe = [(1.02 * math.cos(b + a), 1.02 * math.sin(b + a)) for a in np.linspace(-0.72, 0.72, 7)]
        shoe += [(0.84 * math.cos(b + a), 0.84 * math.sin(b + a)) for a in np.linspace(0.72, -0.72, 7)]
        ms.append(extrude(shoe, 1.9, 'steel', oid=60).xf(chain(R, EXX)))
        ms.append(box(1.9, 0.62, 0.34, 'steel', oid=61).xf(chain(R, Rx(b - math.pi / 2), T(0, 0.55, 0))))
        ms.append(box(1.6, 0.42, 0.66, 'copper', oid=62).xf(chain(R, Rx(b - math.pi / 2), T(0, 0.58, 0))))
    ms.append(cyl(0.3, 1.95, 12, 'steel', oid=63).xf(chain(R, RYX)))
    C = chain(T(X_M1 - 0.42, 0, 0), Rx(th))
    ms.append(cyl(0.33, 0.5, 12, 'copper', oid=64).xf(chain(C, RYX)))
    for k in range(3):
        ms.append(box(0.52, 0.06, 0.08, 'dark', oid=65).xf(chain(C, Rx(k * 2 * math.pi / 3), T(0, 0.33, 0))))
    ms.append(cyl(0.1, X_M1 + 0.5 - (X_FAN - 0.4), 8, 'steel', oid=66).xf(chain(T((X_M1 + 0.5 + X_FAN - 0.4) / 2, 0, 0), Rx(th), RYX)))
    return ms

NBL = 7
# 날개 모양(가로 = 축 방향 폭, 세로 = 반지름): 뿌리 좁고 끝 넓게, 끝은 둥글게 + 살짝 휘어짐
BLADE = [(-0.26, 0.8), (0.22, 0.8), (0.34, 1.6), (0.44, 2.45)] + \
        [(0.46 * math.cos(a) - 0.0, 2.45 + 0.42 * math.sin(a)) for a in np.linspace(0.3, math.pi - 0.3, 6)] + [(-0.46, 2.45), (-0.36, 1.6)]
def fan(th, dpf, clip=None):
    """축류 팬(지름 5.8): 날개 7장. 한 프레임에 25°넘게 돌면 흐린 원판으로."""
    ms = [cyl(0.85, 1.1, 14, 'grip', oid=70, clip=clip, cap='inner').xf(chain(T(X_FAN, 0, 0), Rx(th), RYX))]
    if dpf < 25:
        for k in range(NBL):
            ms.append(extrude(BLADE, 0.09, 'fan', oid=71, clip=clip).xf(chain(T(X_FAN, 0, 0), Rx(th + k * 2 * math.pi / NBL), Ry(0.62))))
    else:
        def pat(Pw, th=th):
            a = np.arctan2(Pw[:, 2], Pw[:, 1]) - th
            r = np.hypot(Pw[:, 1], Pw[:, 2])
            s = np.sin(a * NBL + r * 1.3)
            return np.where(s > 0.55, 0, np.where(s > -0.2, -1, -2))
        ms.append(tube(2.9, 0.85, 0.75, 32, 'fan', oid=72, pattern=pat, clip=clip).xf(chain(T(X_FAN, 0, 0), RYX)))
    return ms

def bimetal(bend):
    """바이메탈 띠: 4토막(위 황동, 아래 강철). bend 0 = 곧음(접점 붙음), 1.3 = 위로 휨(떨어짐)."""
    ms = []; p = np.array([BM_X0, BM_Y + 0.12, BM_Z]); a = 0.0; L = 0.46
    for k in range(4):
        a += bend * 0.16
        d = np.array([math.cos(a), math.sin(a), 0.0])
        c = p + d * L / 2
        for (dy, mat) in ((0.035, 'copper'), (-0.035, 'steel')):
            ms.append(box(L + 0.02, 0.07, 0.5, mat, oid=80 + (k % 2)).xf(chain(T(c[0] - math.sin(a) * dy, c[1] + math.cos(a) * dy, c[2]), Rz(a))))
        p = p + d * L
    ms.append(cyl(0.12, 0.06, 10, 'steel', oid=84).xf(T(p[0] - 0.05, p[1] - 0.08, p[2])))
    return ms, p

def cloth(cv):
    if cv <= 0.001: return []
    return [box(0.5, 8.4, 8.4, 'cloth', oid=90).xf(T(X_GR - 0.75, 9.5 * (1 - cv), 0))]

# =====================================================================
# 카메라: 모든 샷이 같은 각(방위 -45°, 높이 14.48°)이라 샷 안에서 부드럽게 끌고 당김
YAW, ELEV = -45, 14.4775
def shot(target, half, ycen=292, yaw=YAW):
    y, e = math.radians(yaw), math.radians(ELEV)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    tg = np.asarray(target, float); fov = 2 * math.degrees(math.atan(half / 40.0))
    eye = tg + d * 40.0
    # 화면에서 ycen에 오도록 위로 옮김
    f = -d; r = np.cross(f, (0.0, 1.0, 0.0)); r /= np.linalg.norm(r); up = np.cross(r, f)
    ppu = round(240 / half * 2) / 2; w = (240 - ycen) / ppu
    return (eye - up * w, tg - up * w, fov)
def cam_of(sh): return Cam(sh[0], sh[1], fov=sh[2])
def mix(a, b, k):
    e = ease(k); return (lerp(a[0], b[0], e), lerp(a[1], b[1], e), float(lerp(a[2], b[2], e)))
FULL = ((-2.0, -4.6, 0.0), 19.5, 286)
def cam_for(cx):
    sid = cx.seg['id']; b = cx.u / cx.beat   # 카메라는 휘지 않은 시간으로(부드럽게)
    if sid in ('real', 'end'): return cam_of(shot(*FULL))
    if sid == 'motor':
        return cam_of(mix(shot((MC - 0.4, 0.0, 0.0), 5.6, 296), shot((MC + 0.2, 0.1, 0.0), 4.7, 296), b / 8))
    if sid == 'fan':
        return cam_of(mix(shot((X_FAN + 0.6, 0.0, 0.25), 6.4, 290, -90), shot((X_FAN + 0.6, 0.0, -0.25), 7.2, 290, -90), b / 8))
    if sid == 'coil':
        return cam_of(mix(shot((-0.2, 0.0, 0.0), 10.0, 298), shot((2.6, 0.2, 0.0), 9.2, 298), b / 8))
    if sid == 'safe':
        a = shot((-2.8, -0.4, 0.0), 14.0, 296); c = shot((BM_X0 + 0.9, BM_Y - 0.1, BM_Z), 3.9, 300)
        if b < 2: return cam_of(mix(shot((-3.4, -0.4, 0.0), 14.5, 296), a, b / 2))
        return cam_of(mix(a, c, (b - 2) / 1.6))
    if sid == 'nozzle':
        a = shot((10.2, 0.0, 0.0), 8.0, 296)
        if b < 4: return cam_of(mix(shot((9.4, 0.0, 0.0), 8.4, 296), a, b / 4))
        return cam_of(mix(a, shot(*FULL), (b - 4) / 3.6))
    return cam_of(shot(*FULL))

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
def blend(img, x0, y0, x1, y1, col, a):
    H, W = img.shape[:2]; x0, x1 = max(0, int(x0)), min(W, int(x1)); y0, y1 = max(0, int(y0)), min(H, int(y1))
    if x1 > x0 and y1 > y0: img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - a) + np.asarray(col, float) * a
INKC = (8, 8, 16); WH = (255, 255, 255); YL = (254, 231, 97); OR = (247, 118, 34); RD = (228, 59, 68); NAV = (38, 43, 68)

def chip_box(img, s, x, y, bg, fg, center=False, bold=None, pad=3):
    if bold is None: bold = not any(ch.isdigit() for ch in s)
    w = tw(s, bold) + 2 * pad
    if center: x = x - w // 2
    rect(img, x - 1, y - 1, x + w + 1, y + 14, INKC); rect(img, x, y, x + w, y + 13, bg)
    ntext(img, s, x + pad, y + 1, fg, bold, shadow=False)
    return x, w

def star(img, x, y, r, col=YL):
    for a in np.linspace(0, 2 * math.pi, 8, endpoint=False):
        line2(img, x + 2 * math.cos(a), y + 2 * math.sin(a), x + r * math.cos(a), y + r * math.sin(a), col)

def callout(img, s, ax, ay, bx, by):
    """흰 상자 + 가는 지시선 이름표."""
    w = tw(s) + 6
    cxb = bx + w / 2; cyb = by + 7
    ex = bx if ax < bx else (bx + w if ax > bx + w else cxb); ey = by + 13 if ay > by + 13 else (by if ay < by else cyb)
    line2(img, ex, ey, ax, ay, INKC); line2(img, ex + 1, ey, ax + 1, ay, WH)
    rect(img, ax - 1, ay - 1, ax + 2, ay + 2, YL)
    rect(img, bx - 1, by - 1, bx + w + 1, by + 15, INKC); rect(img, bx, by, bx + w, by + 14, WH)
    ntext(img, s, bx + 3, by + 1, INKC, True, shadow=False)

def hud(img, cx):
    """위쪽 고정 계기판(원본 y 154~168): 왼쪽 속도 눈금 6칸, 가운데 속도 칩(바뀔 때 '4배 빨리!' 튀어나옴), 오른쪽 회전수."""
    sid = cx.seg['id']; f = F[sid]; st = STEP[sid]; age = cx.u
    y = 158
    rect(img, 4, y - 3, 266, y + 16, (12, 12, 24)); rect(img, 4, y - 3, 266, y - 2, (58, 68, 102))
    # 눈금
    ntext(img, '속도', 8, y, (139, 155, 180), True, shadow=False)
    for k in range(6):
        x0 = 34 + k * 9; on = k < st
        col = (254, 174, 52) if k < 4 else (247, 118, 34) if k < 5 else (228, 59, 68)
        rect(img, x0, y + 1, x0 + 7, y + 12, col if on else (38, 43, 68))
        if on: rect(img, x0, y + 1, x0 + 7, y + 3, (254, 231, 97))
    # 가운데 칩
    prev = cx.ep.segs[cx.si - 1]['id'] if cx.si > 0 else None
    if prev and age < 0.75:
        if sid == 'motor': s = '1024배 느리게!'
        elif sid == 'end': s = '실제 속도!'
        else: s = f"{F[prev] // f}배 빨리!"
        pop = 2 if age < 0.12 else 1 if age < 0.3 else 0
        x, w = chip_box(img, s, 129, y - pop, YL, INKC, center=True)
        if age < 0.12: rect(img, x - 3, y - pop - 3, x + w + 3, y - pop - 2, WH)
    else:
        s = '실제 속도' if f == 1 else f'1/{f}'
        chip_box(img, s, 129, y, (58, 68, 102) if f > 1 else RD, WH, center=True)
    # 회전수(바뀔 때 숫자가 굴러감, 첫 1.5초는 0부터 세어 올라감)
    x1 = 264; rect(img, 176, y - 1, x1, y + 14, INKC); rect(img, 177, y, x1 - 1, y + 13, (18, 40, 36))
    if sid == 'real' and cx.t < 1.5:
        k = 1 - (1 - cx.t / 1.5) ** 3; val = f'{int(RPM * k):,}'
        old = None
    else:
        val = rpm_txt(f); old = rpm_txt(F[prev]) if (prev and age < 0.3) else None
    ntext(img, 'rpm', x1 - 3, y + 1, (99, 199, 77), False, shadow=False, right=True)
    if old is None or old == val:
        ntext(img, val, x1 - 24, y + 1, (190, 255, 160), False, shadow=False, right=True)
    else:
        k = ease(age / 0.3); off = int(round(14 * k))
        sub = np.zeros_like(img[y:y + 13]); sub[:] = (18, 40, 36)
        ntext(sub, old, x1 - 24, 1 - off, (190, 255, 160), False, shadow=False, right=True)
        ntext(sub, val, x1 - 24, 15 - off, (190, 255, 160), False, shadow=False, right=True)
        img[y:y + 13, 177:x1 - 22] = sub[:, 177:x1 - 22]

def banner(img, cx):
    sid = cx.seg['id']
    if sid not in BANNER: return
    n, q, a = BANNER[sid]; age = cx.u
    y = 176; x0, x1 = 6, 264
    slide = int(max(0.0, 1 - age / 0.25) * 30)
    rect(img, x0 - 1 - slide, y - 1, x1 + 1 - slide, y + 18, INKC)
    for xx in range(x0 - slide, x1 - slide):                       # 노란 사선 테두리
        on = ((xx // 3) % 2) == 0
        rect(img, xx, y, xx + 1, y + 2, YL if on else INKC); rect(img, xx, y + 15, xx + 1, y + 17, YL if on else INKC)
    rect(img, x0 - slide, y + 2, x1 - slide, y + 15, (24, 20, 37))
    circle2(img, x0 + 10 - slide, y + 8, 6, YL, 3); disc = disc_mask(img.shape[0], img.shape[1], x0 + 10 - slide, y + 8, 5)
    img[disc] = YL
    ntext(img, n, x0 + 8 - slide, y + 2, INKC, False, shadow=False)
    ntext(img, q, x0 + 22 - slide, y + 2, WH, True)
    aw = tw(a) + 8
    rect(img, 135 - aw // 2 - 1, y + 19, 135 + aw // 2 + 1, y + 33, INKC); rect(img, 135 - aw // 2, y + 20, 135 + aw // 2, y + 32, (60, 18, 24))
    ntext(img, a, 135, y + 20, (255, 96, 96), not any(ch.isdigit() for ch in a), center=True, shadow=False)

def end_sign(img, a):
    """끝 화면 요소(구독+댓글)를 배경에 흐리게(반복 재생 때도 보이게)."""
    s = '구독 + 댓글'; w = tw(s) + 12; x = 135 - w // 2; y = 404
    sub = img.copy()
    rect(sub, x, y, x + w, y + 14, OR); rect(sub, x + 2, y - 1, x + w - 2, y + 15, OR)
    ntext(sub, s, x + 6, y + 1, WH, True, shadow=False)
    img[:] = img * (1 - a) + sub * a

# =====================================================================
def background(t):
    bg = np.zeros((480, 270, 3)); bg[:] = (24, 20, 37)
    yy, xx = np.mgrid[0:480, 0:270]
    g = (((xx + int(t * 4)) % 18 == 0) | ((yy + int(t * 3)) % 18 == 0))
    bg[g] = (38, 43, 68)
    return bg

def air(fr, cx, glow, cv):
    """공기 알갱이: 뒤(파랑, 찬 공기) → 열선 지나며 주황 → 출구 밖으로. 빠르면 꼬리(줄)."""
    d = cum(cx, 'air'); f = F[cx.seg['id']]
    N = 150; i = np.arange(N)
    u = hash01(i, 1); a = hash01(i, 2) * 2 * math.pi; x0 = hash01(i, 3)
    Lp = 30.0; xs = -15.0 + ((x0 * Lp + d) % Lp)
    v = V_BARREL / f * flow(cx.seg['id'], cx.u / cx.beat)
    tail = min(3.5, v / 30.0)
    rr = 0.4 + 2.6 * np.sqrt(u)
    spread = np.where(xs < X_GR, 1 + (X_GR - xs) * 0.18, np.where(xs > X_NOZ, 0.85 + (xs - X_NOZ) * 0.06, np.where(xs > 7, 0.85, 1.0)))
    r = rr * spread
    y = r * np.cos(a); z = -np.abs(r * np.sin(a)) * 0.9 - 0.15
    heat = np.clip((xs - X_C0) / (X_C1 - X_C0), 0, 1) * glow
    cold = np.array([134, 200, 240.0]); warm = np.array([247, 118, 34.0]); hot = np.array([254, 231, 97.0])
    C = cold[None] * (1 - heat[:, None]) + warm[None] * heat[:, None]
    C = np.where((heat > 0.55)[:, None] & (hash01(i, 4) > 0.6)[:, None], hot[None], C)
    keep = (xs < 15.0) & ((cv < 0.5) | (xs > X_GR))
    P = np.stack([xs, y, z], 1)[keep]; C = C[keep]
    big = fr.cam.ortho and (240 / fr.cam.ortho) > 20
    if tail > 0.3:
        for k in np.linspace(0, 1, 6):
            Q = P.copy(); Q[:, 0] -= tail * k
            points(fr, Q, C * (1 - 0.5 * k), 2 if big else 1)
    points(fr, P, C, 2 if big else 1)

def coils(fr, glow):
    """니크롬 열선: 운모판 사이 세 줄(위·아래·뒤) 나선. 뜨거우면 주황, 꺼지면 회색. 촘촘한 점으로 이어 그림."""
    pitch = 0.26; rad = 0.46
    xs = np.linspace(X_C0, X_C1, int((X_C1 - X_C0) / pitch * 40))
    al = 2 * math.pi * xs / pitch
    ppu = 240 / fr.cam.ortho; sz = 2 if ppu > 18 else 1
    hotA = np.array([255, 244, 190.0]); hotB = np.array([247, 118, 34.0]); offA = np.array([139, 155, 180.0]); offB = np.array([70, 80, 110.0])
    A = offA + (hotA - offA) * glow; B = offB + (hotB - offB) * glow
    for psi in (0.0, math.pi, -math.pi / 2):
        cy, cz = 1.75 * math.cos(psi), 1.75 * math.sin(psi)
        y = cy + rad * np.cos(al); z = cz + rad * np.sin(al)
        P = np.stack([xs, y, z], 1)
        front = (np.sin(al) > -0.2)
        C = np.where(front[:, None], A[None], B[None])
        points(fr, P, C, sz)

def draw3(cx):
    sid = cx.seg['id']; b = cx.u / cx.beat; f = F[sid]
    cam = cam_for(cx)
    rev = cum(cx, 'rev'); th = 2 * math.pi * rev
    dpf = RPS / f * 360 / 30
    cv = cover(cx, cx.u)
    # 안전장치: 온도·바이메탈·열선 켜짐
    glow = 1.0; bend = 0.0; temp = None
    if sid == 'safe':
        if b < 4: temp = 78 + 22 * ease((b - 1.4) / 2.6)
        elif b < 6: temp = 100 - 16 * ease((b - 4.2) / 1.8)
        else: temp = 84 - 4 * ease((b - 6) / 2)
        if b < 4: bend = 0.85 * (temp - 78) / 22
        elif b < 6: bend = 1.35 - 0.1 * ease((b - 4) / 2)
        else: bend = 0.3 * (1 - ease((b - 6) / 2))
        on = not (4 <= b < 6)
        glow = 1.0 if on else max(0.0, 1 - (b - 4) / 0.35)
        if b >= 6: glow = min(1.0, (b - 6) / 0.3)
    flick = 0.92 + 0.08 * math.sin(cx.t * 40)
    ms = list(static(sid == 'fan')) + armature(th) + fan(th, dpf, CL if sid == 'motor' else None) + cloth(cv)
    bms, tip = bimetal(bend); ms += bms
    bg = background(cx.t)
    fr = render(ms, cam, M, bg=bg)
    img = fr.col
    if sid != 'fan': coils(fr, glow * flick)      # 팬 장(뒤에서 정면)은 열선이 끝에서 보여 점 기둥처럼 번져서 뺌
    air(fr, cx, glow, cv)
    proj = lambda P: cam.proj(np.asarray(P, float))[0]
    big = (240 / cam.ortho)
    # 전선: 열선 끝 → 손잡이 속 다이오드 브리지 → 모터, (반전 때) 전류 알갱이가 흐름
    if sid in ('coil', 'real', 'end'):
        wpath = [(X_C0, 1.6, -1.6), (X_C0 - 0.6, 1.2, -2.6), (-2.0, -3.1, -0.6), tuple(hpt(-0.2, -4.2, -0.6)),
                 tuple(hpt(0.3, -3.0, -0.6)), (-3.6, -2.9, -1.2), (X_M1 + 0.2, -0.9, -1.0)]
        W2 = [proj(p) for p in wpath]
        for k in range(len(W2) - 1):
            line2(img, *W2[k], *W2[k + 1], (90, 30, 40)); line2(img, W2[k][0], W2[k][1] - 1, W2[k + 1][0], W2[k + 1][1] - 1, (228, 59, 68))
        if sid == 'coil' and b >= 4:
            segl = [math.hypot(W2[k + 1][0] - W2[k][0], W2[k + 1][1] - W2[k][1]) for k in range(len(W2) - 1)]
            Lt = sum(segl)
            for j in range(10):
                dd = ((j / 10) + (cx.u - 4 * cx.beat) * 0.35) % 1.0 * Lt
                for k in range(len(segl)):
                    if dd <= segl[k]:
                        q = dd / max(segl[k], 1e-6); px = W2[k][0] + (W2[k + 1][0] - W2[k][0]) * q; py = W2[k][1] + (W2[k + 1][1] - W2[k][1]) * q
                        rect(img, px - 1, py - 1, px + 2, py + 2, YL); break
                    dd -= segl[k]
            bp = proj(hpt(-0.2, -4.2, -0.6))
            chip_box(img, '직류로 바꿈', int(bp[0]) + 8, int(bp[1]) - 4, YL, INKC)
    # 박마다 '탁': 지금 일하는 곳에 노란 별(박 위에 정확히)
    bs = cx.beat_since; kb = int(cx.u / cx.beat + 1e-6)
    if bs < 0.12:
        r = 3 + 50 * bs
        if sid == 'motor':
            for sgn in (1, -1):
                p = proj((X_M1 - 0.42, sgn * 0.42, 0.0)); star(img, p[0], p[1], r)
        elif sid == 'fan':
            a = th + (kb % NBL) * 2 * math.pi / NBL
            p = proj((X_FAN, 2.8 * math.cos(a), -abs(2.8 * math.sin(a)))); star(img, p[0], p[1], r)
        elif sid == 'coil':
            xx = X_C0 + (kb % 8 + 0.5) * (X_C1 - X_C0) / 8
            p = proj((xx, 1.75, 0.0)); star(img, p[0], p[1], r, (255, 240, 200))
        elif sid == 'safe':
            p = proj(tuple(tip)); star(img, p[0], p[1], r)
        else:
            p = proj((X_NOZ + 0.4, 0.0, 0.0)); star(img, p[0], p[1], r + 2, (255, 220, 150))
    # 출구 바람 고리(박마다 퍼져 나감)
    if sid in ('real', 'end', 'nozzle'):
        p = proj((X_NOZ + 0.3, 0, 0)); rr = 4 + bs / cx.beat * (16 if big < 15 else 30)
        col = np.array((254, 174, 52.0)) * (1 - bs / cx.beat) + np.array((24, 20, 37.0)) * (bs / cx.beat)
        for a in np.linspace(-1.0, 1.0, 15):
            x = p[0] + rr * math.cos(a); y = p[1] + rr * 1.2 * math.sin(a)
            if 0 <= int(y) < 480 and 0 <= int(x) < 270: img[int(y), int(x)] = col
    # 장별 2D 설명
    if sid == 'motor':
        p = proj((MC - 0.2, 1.25, -0.6)); callout(img, '자석 N', p[0], p[1], 14, 226)
        a = th; p2 = proj((MC - 0.25, 0.6 * math.cos(a + 0.3), -abs(0.6 * math.sin(a + 0.3)) - 0.2))
        if b >= 2: callout(img, '코일(구리선)', p2[0], p2[1], 160, 356)
        chip_box(img, '실제 시간: 1바퀴 3ms', 8, 212, (58, 68, 102), WH)
        # 회전 화살표
        c0 = proj((X_M1 + 0.5, 0, 0)); R0 = 0.3 * big * 4
        pts = [(c0[0] + R0 * 0.55 * math.cos(-th + q), c0[1] + R0 * math.sin(-th + q)) for q in np.linspace(0, 1.8, 14)]
        for k in range(len(pts) - 1): line2(img, *pts[k], *pts[k + 1], YL)
        arrow2(img, *pts[-2], *pts[-1], YL, 4)
    if sid == 'fan':
        p = proj((X_GR, 2.6, -0.4)); callout(img, '흡입구', p[0], p[1], 196, 222)
        a = th + 0.4; p2 = proj((X_FAN, 2.0 * math.cos(a), -abs(2.0 * math.sin(a))))
        if b >= 2: callout(img, '날개 7장', p2[0], p2[1], 12, 352)
        if b >= 4:
            q = 17 if b >= 4.5 else int(17 * ease((b - 4) / 0.5))
            chip_box(img, f'{q}L / 초', 214, 330, OR, WH)
    if sid == 'coil':
        p = proj((X_C0 + 2.0, 1.75 + 0.42, 0.0)); callout(img, '니크롬선', p[0], p[1], 150, 214)
        p2 = proj((X_C0 + 6.6, -2.4, -2.4))
        if b < 4: callout(img, '운모판(전기 안 통함)', p2[0], p2[1], 80, 362)
    if sid == 'safe':
        p = proj((BM_X0 + 0.9, BM_Y + 0.2, BM_Z))
        if b >= 3: callout(img, '바이메탈(두 금속)', p[0], p[1], 12, 224)
        if 4.4 <= b < 6: callout(img, '접점 떨어짐', *proj((BM_X0 + 1.78, BM_Y + 0.02, BM_Z)), 150, 350)
        elif b >= 6.2: callout(img, '다시 붙음', *proj((BM_X0 + 1.78, BM_Y + 0.02, BM_Z)), 150, 350)
        # 온도계(살아 있는 계기)
        gx, gy0, gy1 = 236, 232, 336
        rect(img, gx - 9, gy0 - 14, gx + 25, gy1 + 30, INKC); rect(img, gx - 8, gy0 - 13, gx + 24, gy1 + 29, (24, 20, 37))
        rect(img, gx - 2, gy0, gx + 5, gy1, (58, 68, 102))
        k = np.clip((temp - 60) / 50, 0, 1); yt = int(gy1 - k * (gy1 - gy0))
        col = (228, 59, 68) if temp > 95 else (247, 118, 34)
        rect(img, gx - 1, yt, gx + 4, gy1, col)
        y100 = int(gy1 - (100 - 60) / 50 * (gy1 - gy0)); rect(img, gx - 5, y100, gx + 9, y100 + 1, YL)
        ntext(img, '100', gx + 7, y100 - 6, YL, False, shadow=False)
        circle2(img, gx + 1.5, gy1 + 6, 5, col, 4)
        ntext(img, f'{int(round(temp))}°C', gx + 2, gy1 + 13, WH, False, center=True)
        if 4 <= b < 4.6: chip_box(img, '딸깍!', 120, 214, YL, INKC)
        if 6 <= b < 6.6: chip_box(img, '딸깍!', 120, 214, YL, INKC)
        if not (4 <= b < 6) and b < 4: pass
    if sid == 'nozzle':
        # 출구 2.5cm 앞 온도 재기(NIST 측정 방식)
        p = proj((X_NOZ + 2.5, 0.0, 0.0)); q = proj((X_NOZ + 2.5, 3.0, 0.0))
        line2(img, q[0], q[1], p[0], p[1], (192, 203, 220)); rect(img, p[0] - 2, p[1] - 2, p[0] + 3, p[1] + 3, RD)
        if b < 4: callout(img, '2.5cm 앞에서 잼', p[0], p[1], 120, 218)
        lo, hi = 45, 86; v = lo + (hi - lo) * (0.5 + 0.5 * math.sin(cx.t * 2.2))
        # 온도 칩은 재는 점 바로 옆에 붙어 다님(카메라가 빠져도 떨어져 보이지 않게)
        tx = int(min(262 - tw(f'{int(v)}°C', False) - 6, max(8, p[0] + 6))); ty = int(min(372, max(214, p[1] + 6)))
        line2(img, p[0], p[1], tx, ty + 6, (192, 203, 220))
        chip_box(img, f'{int(v)}°C', tx, ty, OR, WH)
    # 아래 덤 칩(겪어 본 문제와 잇는 사실)
    if sid in PAIN and b >= 1:
        chip_box(img, PAIN[sid], 135, 386, (60, 18, 24), (255, 200, 200), center=True)
    img[:150] = bg[:150]; img[404:] = bg[404:]
    img[150:151] = (58, 68, 102); img[403:404] = (58, 68, 102)
    hud(img, cx); banner(img, cx)
    if sid in ('real', 'end'): end_sign(img, 0.35)
    return img
