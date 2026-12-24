"""무선 청소기 편(2세대, 3D 도트, 원리 #45). 단위 1 = 1mm. 막대형(인라인) 사이클론 무선 청소기 절개도.
실제 숫자 근거(spec.facts에 출처)
  모터 최대 125,000rpm, 사이클론 14개, 먼지통 0.77L, 높이 1,260mm·폭 250mm (다이슨 V15 Detect 제품 페이지)
  사이클론 힘 79,000G, 0.3마이크로미터 99.97% (다이슨 'Only a Dyson works like a Dyson')
  날개가 공기를 앞으로 밀어 날개 뒤 기압이 바깥보다 낮아지고, 바깥 공기가 밀고 들어온다 (HowStuffWorks)
그림 치수(가정, 위 숫자에 맞춘 예시): 먼지통 지름 112mm·높이 175mm, 원뿔 14개(고리 반지름 38mm), 모터 하우징 지름 80mm,
  날개 지름 44mm·11장, 필터 지름 100mm, 봉 길이 760mm, 바닥 헤드 폭 250mm, 몸통 기울기 40°.
속도 사다리(곡 beats/n-vacuum 90bpm 14마디): 실제 → 8192배 느리게 → 4096 → 2048 → 1024 → 512 → 실제.
공기·먼지 알갱이 움직임은 방향을 보여 주는 연출(실제 속도와 비례하지 않음). 날개 회전과 rpm 계기는 실제 비율."""
import numpy as np, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import *
from PIL import Image, ImageDraw, ImageFont

ENGINE3 = True
SCENE_Y = 120
LOOP_MODE = 'cycle'
WATERMARK = True
TEXT_PLATE = True
NEXT_TEXT = '다음 원리: 드라이기는 어떻게 뜨거운 바람을 낼까?'

BPM = 90
BEAT = 60 / BPM
CYCLE_BEATS = 1                    # 한 사이클 = 1박(효과음·박 강세 기준). 날개 각도는 따로 실제 비율로 계산
RPM = 125000                       # 모터 최대 회전수
RPS = RPM / 60                     # 1초에 2,083.3바퀴
REAL_PERIOD = 1 / RPS              # 1바퀴 0.00048초
TURN_MS = 1000 / RPS               # 0.48ms
BLADES = 11

# 구간: 속도 사다리. slow 값은 '화면 시간 / 실제 시간'
SLOWF = {'a1': 1, 'a2': 8192, 'b': 4096, 'c': 2048, 'd': 1024, 'e': 512, 'f1': 1, 'f2': 1}
CHAP = {'a2': 1, 'b': 2, 'c': 3, 'd': 4, 'e': 5}
FLOW = {'a1': 1.0, 'a2': 0.10, 'b': 0.18, 'c': 0.32, 'd': 0.5, 'e': 0.7, 'f1': 1.0, 'f2': 1.0}   # 공기 화살표·먼지 연출 속도(상대)
def rpm_screen(sid): return RPM / SLOWF[sid]
def rpm_txt(v):
    return f'{v:,.0f}rpm' if v >= 1000 else (f'{v:.0f}rpm' if v >= 100 else f'{v:.1f}rpm')
def slow_txt(sid):
    return '실제 속도' if SLOWF[sid] == 1 else f'{SLOWF[sid]:,}배 느리게'
REV_PER_BEAT = {k: RPS * BEAT / v for k, v in SLOWF.items()}   # 8192배: 0.17바퀴/박

SEGMENTS = [
    dict(id='a1', bars=1, label='실제 속도', sub=f'모터 {RPM:,}rpm',
         caps=[(0, '청소기 날개', f'1초에 {RPS:,.0f}바퀴', f'Its fan spins {RPS:,.0f} times a second')]),
    dict(id='a2', bars=2, label='① 무엇이 돌리나?', sub=f'모터 날개 · 실제 1바퀴 {TURN_MS:.2f}ms',
         caps=[(0, f'{SLOWF["a2"]:,}배 느리게', '날개가 보인다', f'{SLOWF["a2"]:,}x slower'),
               (2, '모터가 날개를', '1분에 12만5천 번', f'{RPM:,} rpm'),
               (4, '날개가 공기를', '뒤로 확 던진다', 'The fan throws air out the back'),
               (6, '1바퀴에 겨우', f'{TURN_MS / 1000:.5f}초', f'One turn: {TURN_MS:.2f} ms')]),
    dict(id='b', bars=2, label='② 왜 빨려 들까?', sub='날개 뒤 = 공기가 모자란 곳',
         caps=[(0, '공기가 빠져나간', '안쪽은 기압이 낮다', 'Low pressure inside'),
               (2, '바깥 공기는', '1013hPa로 누른다', 'Outside air presses at 1013 hPa'),
               (4, '반전! 청소기는', '빨지 않는다', "Twist: it doesn't suck"),
               (6, '바깥 공기가', '먼지째 밀고 들어옴', 'Outside air pushes the dust in')]),
    dict(id='c', bars=2, label='③ 먼지는 어디로?', sub='먼지통 = 큰 회오리',
         caps=[(0, '공기가 통 안을', '빙글빙글 돈다', 'Air spins around the bin'),
               (2, '무거운 먼지는', '벽으로 튕겨 나가', 'Heavy dust flies to the wall'),
               (4, '벽을 타고', '아래로 툭', 'then slides down'),
               (6, '그래서 먼지통은', '아래부터 찬다', 'So the bin fills from the bottom')]),
    dict(id='d', bars=2, label='④ 고운 먼지는?', sub='작은 회오리 14개',
         caps=[(0, '작은 원뿔 14개가', '한 번 더 돌린다', '14 small cyclones'),
               (2, '원이 작을수록', '미는 힘이 세다', 'Smaller circle, stronger push'),
               (4, '그 힘이 최대', '79,000G!', 'Up to 79,000 g'),
               (6, '고운 먼지도', '원뿔 끝으로 툭', 'Fine dust drops out the tip')]),
    dict(id='e', bars=2, label='⑤ 마지막 관문은?', sub='모터 뒤 필터',
         caps=[(0, '남은 공기는', '필터를 지나', 'Then through the filter'),
               (2, '0.3마이크로미터도', '99.97% 걸러', '99.97% of 0.3 µm particles'),
               (4, '공기 길 전체', '바닥→통→모터', 'Floor, bin, motor'),
               (6, '깨끗한 바람만', '뒤로 나간다', 'Only clean air comes out')]),
    dict(id='f1', bars=2, label='실제 속도', sub=f'모터 {RPM:,}rpm',
         caps=[(0, '다시 실제 속도', f'1초에 {RPS:,.0f}바퀴', 'Back to real speed'),
               (4, '날개가 비운 자리로', '먼지가 밀려온다', 'Dust is pushed into the gap')]),
    dict(id='f2', bars=1, label='실제 속도', sub=f'모터 {RPM:,}rpm'),
]
SFX = {
    'a1': [(0.0, 'whoosh', 0.7), (0.5, 'tick', 0.3)],
    'a2': [(0.0, 'tick', 1.0), (0.5, 'whoosh', 0.25)],
    'b':  [(0.0, 'hiss', 0.8), (0.5, 'tick', 0.45)],
    'c':  [(0.0, 'click', 0.9), (0.5, 'whoosh', 0.4)],
    'd':  [(0.0, 'click', 0.8), (0.25, 'tick', 0.45), (0.5, 'click', 0.55), (0.75, 'tick', 0.45)],
    'e':  [(0.0, 'clunk', 0.6), (0.5, 'hiss', 0.4)],
    'f1': [(0.0, 'whoosh', 0.7), (0.5, 'tick', 0.3)],
    'f2': [(0.0, 'whoosh', 0.45)],
}
SEG_IDS = [s['id'] for s in SEGMENTS]

# =====================================================================
# 소리: 모터 '윙' 소리. 높이는 지금 회전수를 따라 2배마다 +6반음(실제 속도에서 가장 높음), 음악보다 약 6dB 작게
# =====================================================================
WHINE_HZ = {'a2': 196.0}
for _k, _sid in enumerate(['b', 'c', 'd', 'e']): WHINE_HZ[_sid] = 196.0 * 2 ** ((6 * (_k + 1)) / 12)
for _sid in ('a1', 'f1', 'f2'): WHINE_HZ[_sid] = 196.0 * 2 ** (36 / 12)    # 실제 속도: +36반음(1568Hz)
WHINE_GAIN = {'a2': 0.55, 'b': 0.6, 'c': 0.65, 'd': 0.7, 'e': 0.75, 'a1': 0.8, 'f1': 0.8, 'f2': 0.8}
try:
    import dp_core as _dpc, chip as _chip
    _orig_music = _dpc.Episode.music
    def _music_with_whine(self):
        a = _orig_music(self)
        if getattr(self.m, '__name__', '') != __name__: return a
        SR = _chip.SR; n = len(a); t = np.arange(n) / SR
        f = np.zeros(n); g = np.zeros(n); bp = np.zeros(n)
        for s in self.segs:
            i0, i1 = int(s['t0'] * SR), int(s['t1'] * SR)
            f[i0:i1] = WHINE_HZ[s['id']]; g[i0:i1] = WHINE_GAIN[s['id']]
            bp[i0:i1] = min(60.0, RPS / SLOWF[s['id']] * BLADES)      # 날개 지나가는 떨림(화면 속 회전수 × 11장)
        def smooth(v, tau=0.12):     # 바뀔 때 0.12초 미끄러지듯(구간마다 지수 접근)
            out = v.copy(); y0 = v[0]
            for s in self.segs:
                i0, i1 = int(s['t0'] * SR), min(n, int(s['t1'] * SR))
                if i1 <= i0: continue
                tgt = v[i0]; tt = np.arange(i1 - i0) / SR
                out[i0:i1] = tgt + (y0 - tgt) * np.exp(-tt / tau); y0 = out[i1 - 1]
            if int(self.segs[-1]['t1'] * SR) < n: out[int(self.segs[-1]['t1'] * SR):] = y0
            return out
        f = smooth(f); g = smooth(g)
        ph = np.cumsum(2 * np.pi * f / SR)
        w = 0.55 * np.sin(ph) + 0.25 * np.sin(2 * ph + 0.3) + 0.12 * np.sin(3 * ph + 1.1) + 0.06 * np.sign(np.sin(ph))
        trem = 1 + 0.25 * np.sin(np.cumsum(2 * np.pi * bp / SR))
        rng = np.random.default_rng(45); nz = rng.standard_normal(n)
        nz = np.r_[nz[:1], nz[1:] - 0.85 * nz[:-1]] * 0.25                     # 바람 '쉬' 소리(높은 쪽)
        sig = (w * trem + nz * (g / 0.8) ** 2) * g
        rms_m = float(np.sqrt(np.mean(a ** 2)) + 1e-9); rms_w = float(np.sqrt(np.mean(sig ** 2)) + 1e-9)
        out = a + sig * (rms_m / rms_w) * 0.5                            # 음악보다 약 6dB 작게
        out = out / max(1e-6, np.abs(out).max()) * 0.85
        return out.astype(np.float32)
    _dpc.Episode.music = _music_with_whine
except Exception:
    pass

# =====================================================================
# 재료
# =====================================================================
M = dict(MATS)
M.update({
    'body':  ramp('3a2804', '6e4c08', 'a8780e', 'e0aa1c', 'feae34', 'fee761'),   # 노란 몸체
    'body2': ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),   # 회색 끝 뚜껑
    'bin':   ramp('193c3e', '124e89', '2f6db8', '0099db', '86c8f0', 'dff6ff'),   # 투명 먼지통(푸른빛)
    'dust':  ramp('3e2731', '5a3a3a', '733e39', '8b6a5a', 'b8a08c', 'e4d4c0'),
    'blade': ramp('124e89', '2f6db8', '0099db', '2ce8f5', '86c8f0', 'ffffff'),   # 파란 금속 날개
    'bladeh': ramp('733e39', 'be4a2f', 'f77622', 'feae34', 'fee761', 'ffffff'),  # 세는 날개(주황)
    'blur':  ramp('1a2a4a', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff'),
    'mag':   ramp('3e2731', 'a22633', 'e43b44', 'f6757a', 'ffb49a', 'ffffff'),
    'magb':  ramp('181425', '124e89', '2f6db8', '0099db', '86c8f0', 'ffffff'),
    'pcb':   ramp('0a2010', '193c3e', '265c42', '3e8948', '63c74d', 'a8f0a0'),
    'filt':  ramp('3a4466', '8b9bb4', 'c0cbdc', 'e8e8f0', 'ffffff', 'ffffff'),
    'wood':  ramp('1c1018', '2a1820', '3e2731', '5a3a3a', '733e39', '8b5a4a'),
    'room':  ramp('0a0d1e', '10152c', '161d3a', '1e2748', '28335a', '384676'),
    'sleeve': ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),
    'skin':  ramp('5a3a3a', '8b5a4a', 'c28569', 'e4a672', 'e8b796', 'ead4aa'),
    'brush': ramp('3e2731', 'a22633', 'e43b44', 'f77622', 'feae34', 'fee761'),
    'head':  ramp('08080c', '101016', '181425', '262b44', '3a4466', '5a6988'),
})
M['_shiny'] = set(MATS['_shiny']) | {'blade', 'bladeh', 'bin'}

# =====================================================================
# 몸통 좌표 → 세상 좌표. 몸통 축(국소 y) = 봉 방향, 50° 기울어 왼쪽 위로. 국소 x(+) = 위오른쪽, 손잡이는 국소 -x(바닥 쪽)
# =====================================================================
TH = math.radians(40)
AX = np.array([-math.cos(TH), math.sin(TH), 0.0])
NX = np.array([math.sin(TH), math.cos(TH), 0.0])
WAND_X, WAND_Y0 = 40.0, -760.0
J = np.array([70.0, 62.0, 0.0])                 # 봉 아래 관절(바닥 헤드 위)
MB = np.eye(4); MB[:3, 0] = NX; MB[:3, 1] = AX; MB[:3, 2] = (0, 0, 1)
MB[:3, 3] = J - MB[:3, :3] @ np.array([WAND_X, WAND_Y0, 0.0])
def L2W(p): return (MB @ np.r_[np.asarray(p, float), 1.0])[:3]
def BW(m): return m.xf(MB)                       # 국소 메쉬 → 세상
CLIP = ((0, 0, 1), 0.0)                          # z > 0(카메라 쪽 반) 잘라냄

# 국소 치수(mm)
BIN_R, BIN_H = 56.0, 175.0
SHR_R = 30.0
CONE_RING, CONE_N = 38.0, 14
CONE_Y0, CONE_Y1 = 180.0, 244.0
MOT_Y0, MOT_Y1, MOT_R = 248.0, 346.0, 40.0
IMP_Y0, IMP_Y1, IMP_R = 254.0, 280.0, 22.0
FIL_Y0, FIL_Y1, FIL_R = 346.0, 394.0, 50.0
WAND_R = 15.0
def cone_xz(k):
    a = (k + 0.5) * 2 * math.pi / CONE_N + 0.11
    return CONE_RING * math.cos(a), CONE_RING * math.sin(a)

def Rax(v):
    v = np.asarray(v, float); v = v / np.linalg.norm(v); y = np.array([0, 1.0, 0])
    c = float(y @ v); ax = np.cross(y, v); s = np.linalg.norm(ax)
    Mx = np.eye(4)
    if s < 1e-9:
        if c < 0: Mx[1, 1] = -1; Mx[0, 0] = -1
        return Mx
    ax /= s; K_ = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    Mx[:3, :3] = np.eye(3) + s * K_ + (1 - c) * K_ @ K_
    return Mx
def beam(p0, p1, r, mat, oid=None, n=10, **kw):
    p0 = np.asarray(p0, float); p1 = np.asarray(p1, float); v = p1 - p0; L = np.linalg.norm(v)
    return cyl(r, L, n, mat, y0=0.0, oid=oid, **kw).xf(chain(T(*p0), Rax(v)))

_cache = {}
def cached(key, fn):
    if key not in _cache: _cache[key] = fn()
    return _cache[key]

# ---------- 방(일상 장면) ----------
def room():
    def planks(Pw):
        row = np.floor(Pw[:, 2] / 110.0)
        seam_z = np.abs(((Pw[:, 2] / 110.0) + 0.5) % 1 - 0.5) < 0.04
        seam_x = np.abs((((Pw[:, 0] + row * 370) / 900.0) + 0.5) % 1 - 0.5) < 0.006
        grain = np.sin(Pw[:, 0] * 0.05 + row * 1.7) > 0.93
        return np.where(seam_z | seam_x, -2, np.where(grain, 0, -1)) + np.where((row % 2) == 0, 0, 0)
    def wallp(Pw):
        gy = np.abs(Pw[:, 1] - 760) < 6
        gx = np.abs(((Pw[:, 0] / 500) + 0.5) % 1 - 0.5) < 0.008
        return np.where(gy | (gx & (Pw[:, 1] < 760)), -2, -1)
    ms = [box(3000, 20, 2000, 'wood', pattern=planks, outline=False, oid=900).xf(T(-300, -10, -200))]
    ms.append(box(3000, 1800, 20, 'room', pattern=wallp, outline=False, oid=901).xf(T(-300, 900, -1200)))
    ms.append(box(3000, 70, 30, 'trim', oid=902).xf(T(-300, 35, -1185)))
    # 바닥 그림자
    sh = cyl(1.0, 0.4, 28, 'wood', outline=False, oid=899, pattern=lambda Pw: np.full(len(Pw), -2))
    ms.append(sh.xf(chain(T(-300, 0.5, 0), Sc(560, 1, 55))))      # 몸통 바로 아래 바닥 그림자(몸통 x≈-840 ~ 헤드 x≈250)
    return ms

# ---------- 몸통(국소에서 만들고 BW로 세상에) ----------
def body_static():
    ms = []
    def holes(Pw):   # 그물 구멍(슈라우드)
        return np.where((np.sin(Pw[:, 0] * 0.9) * np.sin(Pw[:, 1] * 0.9 + Pw[:, 2] * 0.9)) > 0.55, -2, 0)
    # 먼지통(투명) + 바닥
    ms.append(tube(BIN_R, BIN_R - 2.5, BIN_H, 40, 'bin', y0=0.0, clip=CLIP, cap='bin', oid=10))
    ms.append(cyl(BIN_R, 5.0, 40, 'bin', y0=0.0, clip=CLIP, cap='bin', oid=11))
    # 슈라우드(가운데 그물 기둥)
    ms.append(tube(SHR_R, SHR_R - 2.0, BIN_H - 40, 30, 'alu', y0=40.0, clip=CLIP, cap='cut', pattern=holes, oid=12))
    ms.append(lathe([(0, 32.0), (SHR_R, 40.0)], 30, 'alu', clip=CLIP, cap='cut', oid=13))
    # 쌓인 먼지(바깥 고리 바닥)
    def lumps(Pw): return np.where(np.sin(Pw[:, 0] * 0.7) * np.sin(Pw[:, 2] * 0.8 + Pw[:, 1] * 0.4) > 0.3, 1, 0)
    ms.append(lathe([(SHR_R + 1, 5.0), (BIN_R - 3, 5.0), (BIN_R - 3, 30.0), (SHR_R + 1, 22.0)], 36, 'dust', clip=CLIP, cap='dust', pattern=lumps, oid=14))
    # 원뿔 덩어리 하우징
    ms.append(tube(BIN_R, BIN_R - 2.5, MOT_Y0 - BIN_H, 40, 'body', y0=BIN_H, clip=CLIP, cap='cut', oid=15))
    ms.append(tube(BIN_R - 2.5, SHR_R - 2, 4.0, 36, 'alu', y0=CONE_Y0 - 6, clip=CLIP, cap='cut', oid=16))
    for k in range(CONE_N):
        x, z = cone_xz(k)
        prof = [(2.6, CONE_Y0), (8.0, CONE_Y1 - 6), (8.0, CONE_Y1), (6.8, CONE_Y1), (6.8, CONE_Y1 - 6), (1.6, CONE_Y0 + 2)]
        ms.append(lathe(prof, 14, 'alu2', close=False, clip=CLIP, cap='cut', oid=20 + k).xf(T(x, 0, z)))
        ms.append(tube(3.4, 2.4, 10, 10, 'steel', y0=CONE_Y1 - 2, clip=CLIP, cap='cut', oid=40).xf(T(x, 0, z)))   # 소용돌이 출구관
    ms.append(cyl(BIN_R - 2.5, 3.0, 40, 'alu', y0=CONE_Y1 + 1, clip=CLIP, cap='cut', oid=41))
    # 모터 하우징 + 고정자 + 기판
    ms.append(tube(MOT_R, MOT_R - 3, MOT_Y1 - MOT_Y0, 36, 'body', y0=MOT_Y0, clip=CLIP, cap='cut', oid=50))
    ms.append(lathe([(MOT_R - 3, MOT_Y0 + 2), (MOT_R - 3, MOT_Y0 + 6), (IMP_R + 3, IMP_Y0 + 4), (IMP_R + 3, IMP_Y1)], 36, 'alu', close=False, clip=CLIP, cap='cut', oid=51))   # 날개 덮개
    ms.append(tube(27.0, 20.0, 36.0, 28, 'dark', y0=286.0, clip=CLIP, cap='steel', oid=52))
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        ms.append(box(6.0, 30.0, 9.0, 'copper', clip=CLIP, cap='copper', oid=53).xf(chain(Ry(a), T(14.0, 304.0, 0))))
    ms.append(cyl(30.0, 3.0, 28, 'pcb', y0=328.0, clip=CLIP, cap='pcb', oid=54))
    for (x, z) in ((10, -12), (-14, -6), (4, -20)):
        ms.append(box(5, 4, 7, 'dark', oid=55).xf(T(x, 333, z)))
    ms.append(cyl(5.0, 6.0, 12, 'steel', y0=320.0, oid=56))    # 베어링
    ms.append(cyl(5.0, 4.0, 12, 'steel', y0=281.0, oid=56))
    # 필터(주름) + 끝 뚜껑
    def pleats(Pw):
        a = np.arctan2(Pw[:, 2], Pw[:, 0]); return np.where(((a * 40 / (2 * math.pi)) % 1.0) < 0.35, -2, 0)
    ms.append(tube(FIL_R, 30.0, FIL_Y1 - FIL_Y0, 48, 'filt', y0=FIL_Y0, clip=CLIP, cap='filt', pattern=pleats, oid=60))
    def grille(Pw):
        return np.where((np.sin(Pw[:, 0] * 0.6) * np.sin(Pw[:, 2] * 0.6)) > 0.5, -3, 0)
    ms.append(cyl(FIL_R + 1.5, 7.0, 48, 'body2', y0=FIL_Y1, clip=CLIP, cap='cut', pattern=grille, oid=61))
    ms.append(tube(FIL_R + 1.5, FIL_R - 1, 6.0, 48, 'body2', y0=FIL_Y0 - 3, clip=CLIP, cap='cut', oid=62))
    # 손잡이·배터리·방아쇠(국소 -x 쪽, 자르지 않음)
    a = math.atan2(-(-75.0), -65.0)
    ms.append(box(26, 118, 30, 'black', oid=70).xf(chain(T(-74, 294, 0), Rz(-0.716))))
    ms.append(box(38, 132, 56, 'dark', oid=71).xf(T(-118, 246, 0)))
    ms.append(box(30, 8, 50, 'body', oid=72).xf(T(-118, 316, 0)))
    ms.append(box(10, 22, 10, 'red', oid=73).xf(chain(T(-50, 300, 0), Rz(-0.716))))
    ms.append(box(30, 40, 26, 'black', oid=74).xf(T(-52, 330, 0)))
    # 봉 + 이음새 + 먼지통 입구
    ms.append(cyl(WAND_R, 740.0, 16, 'alu', y0=WAND_Y0 + 10, clip=CLIP, cap='cut', oid=80).xf(T(WAND_X, 0, 0)))
    ms.append(cyl(WAND_R + 3, 34.0, 16, 'red', y0=-34.0, clip=CLIP, cap='cut', oid=81).xf(T(WAND_X, 0, 0)))
    ms.append(box(16, 20, 22, 'bin', clip=CLIP, cap='bin', oid=82).xf(T(44, 16, -24)))
    return [BW(m) for m in ms]

def floor_head():
    ms = []
    hx_, hy, hz = J[0] + 30, 30.0, 0.0
    ms.append(box(150, 50, 250, 'head', clip=CLIP, cap='cut', oid=90).xf(T(hx_, hy, hz)))
    ms.append(box(70, 30, 250, 'body', clip=CLIP, cap='cut', oid=91).xf(T(hx_ - 40, hy + 30, hz)))
    ms.append(beam(J + (0, -10, 0), J + (-20, 30, 0), 18, 'dark', oid=92))
    for z in (-110.0,):
        ms.append(cyl(16, 12, 12, 'black', oid=93).xf(chain(T(hx_ - 70, 16, z), Rx(math.pi / 2))))
    return ms

def brush_roll(ang):
    hx_ = J[0] + 30 + 20
    def bristle(Pw):
        a = np.arctan2(Pw[:, 1] - 26.0, Pw[:, 0] - hx_) + ang
        f = ((a * 2 / (2 * math.pi)) + Pw[:, 2] / 120.0) % 1.0
        return np.where(f < 0.22, 1, -1)
    return [cyl(22, 236, 16, 'brush', clip=CLIP, cap='brush', pattern=bristle, oid=95).xf(chain(T(hx_, 26, 0), Rx(math.pi / 2)))]

def arm():
    """어깨 너머 시점: 왼쪽 위 화면 밖에서 손잡이를 잡은 팔."""
    g = L2W((-80, 292, 0))
    sh = g + np.array([-700, 420, 260])
    el = g + np.array([-300, 60, 150])
    return [beam(sh, el, 45, 'sleeve', oid=96), beam(el, g + np.array([-20, 10, 30]), 34, 'sleeve', oid=97),
            box(60, 50, 56, 'skin', oid=98).xf(T(*(g + np.array([0, 6, 24]))))]

_pitch = chain(T(0, 0, 0), Rax((0, 1.0, 0)))
def impeller(ang, blur, hot=True):
    ms = [lathe([(0, IMP_Y0), (4.5, IMP_Y0), (9, IMP_Y0 + 10), (15, IMP_Y1 - 3), (16, IMP_Y1), (0, IMP_Y1)], 20, 'steel', oid=100)]
    if blur:
        def streak(Pw):
            a = np.arctan2(Pw[:, 2], Pw[:, 0]) + ang * 0.02
            return np.where(((a * 3 / (2 * math.pi)) % 1.0) < 0.3, 1, 0)
        ms.append(lathe([(6, IMP_Y0 + 2), (IMP_R, IMP_Y0 + 2), (IMP_R, IMP_Y1 - 2), (15, IMP_Y1 - 2)], 28, 'blur', pattern=streak, oid=101))
    else:
        prof = [(4.5, IMP_Y0 + 1), (IMP_R, IMP_Y0 + 3), (IMP_R, IMP_Y1 - 1), (16.0, IMP_Y1), (9.0, IMP_Y0 + 11)]
        bl = extrude(prof, 1.5, 'blade')
        for k in range(BLADES):
            a = ang + k * 2 * math.pi / BLADES
            m = bl.copy(mat='bladeh' if (k == 0 and hot) else 'blade', oid=102 + (k == 0))
            ms.append(m.xf(chain(Ry(a), Rx(0.0), Ry(0.0))).xf(np.eye(4)))
            ms[-1] = bl.copy(mat=m.mat, oid=m.oid).xf(chain(Ry(a), _pitch))
    ms.append(cyl(2.4, 80.0, 8, 'steel', y0=252.0, oid=104))
    # 회전자(자석 N빨강/S파랑), 날개와 같은 축
    ms.append(lathe([(8, 288), (8, 318)], 10, 'mag', a0=0, a1=math.pi, oid=105).xf(Ry(ang)))
    ms.append(lathe([(8, 288), (8, 318)], 10, 'magb', a0=math.pi, a1=2 * math.pi, oid=106).xf(Ry(ang)))
    return [BW(m) for m in ms]

K = 0.05
class MCam:
    def __init__(self, eye, target, ortho):
        self.inner = Cam(np.asarray(eye, float) * K, np.asarray(target, float) * K, ortho=float(ortho) * K)
        self.W, self.H, self.ortho = 270, 480, float(ortho)
    def proj(self, P): return self.inner.proj(np.asarray(P, float) * K)
def _wrap_pat(f): return lambda Pw: f(Pw / K)
BG = hx('070a16')
def rend(ms, cam):
    out = []; S_ = Sc(K)
    for m in ms:
        if m is None: continue
        m2 = m.xf(S_)
        if m.pattern is not None: m2.pattern = _wrap_pat(m.pattern)
        if m.clip is not None:
            cl = m.clip if isinstance(m.clip, list) else [m.clip]
            m2.clip = [(n, d * K) for (n, d) in cl]
        out.append(m2)
    fr = render(out, cam.inner, M, bg=BG); fr.cam = cam
    return fr

def pshot(subject, yaw, elev, ppu, yc=280, xc=135, dist=2600.0):
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    f = -d; r = np.cross(f, (0, 1.0, 0)); r /= np.linalg.norm(r); u = np.cross(r, f)
    tg = np.asarray(subject, float) + u * (yc - 240) / ppu - r * (xc - 135) / ppu
    return (tuple(tg + d * dist), tuple(tg), 240.0 / ppu)
def camof(sh): return MCam(sh[0], sh[1], sh[2])
def cam_lerp(a, b, k):
    e = ease(k); return MCam(lerp(a[0], b[0], e), lerp(a[1], b[1], e), float(1 / lerp(1 / a[2], 1 / b[2], e)))
def cam_zoom(a, b, k):
    """a→b 확대/축소: 도착 지점(b의 목표점)이 화면에서 곧게 움직이고 배율은 로그로 부드럽게(중간에 엉뚱한 곳을 지나지 않게)."""
    e = ease(k); TA, TB = np.asarray(a[1], float), np.asarray(b[1], float)
    pa, pb = 240.0 / a[2], 240.0 / b[2]; pp = math.exp(math.log(pa) * (1 - e) + math.log(pb) * e)
    tg = TB - (TB - TA) * (1 - e) * pa / pp
    da = np.asarray(a[0], float) - TA; db = np.asarray(b[0], float) - TB
    L = np.linalg.norm(db); ua, ub = da / np.linalg.norm(da), db / L
    om = math.acos(max(-1.0, min(1.0, float(ua @ ub))))
    if om < 1e-4: d = db                              # 같은 방향
    else: d = (math.sin((1 - e) * om) * ua + math.sin(e * om) * ub) / math.sin(om) * L   # 방향도 부드럽게 돌기(궤도 이동)
    return MCam(tg + d, tg, 240.0 / pp)
def P2(cam, p):
    s, _ = cam.proj(np.asarray(p, float)); return float(s[0]), float(s[1])

E30, E14 = 30.0, 14.4775
VAC_C = (L2W((0, 400, 0)) + J) / 2
SHOT = {
    'room':  pshot((-294.7, 317.9, 3.75), -45, E30, 0.29, yc=300),   # 어깨 너머 45° 비스듬히(긴 막대가 화면 폭을 꽉 채우게)
    'motor': pshot(L2W((-6, 300, 0)), 0, E30, 1.55, yc=292),
    'motor2': pshot(L2W((-6, 306, 0)), 0, E30, 1.68, yc=292),
    'press0': pshot(L2W((0, 250, 0)), 0, E14, 1.05, yc=292),
    'press1': pshot(L2W((-10, 150, 0)), 0, E14, 0.82, yc=292),
    'bin0':  pshot(L2W((0, 105, 0)), 0, E14, 1.20, yc=292),
    'bin1':  pshot(L2W((0, 90, 0)), 0, E14, 1.42, yc=292),
    'cone0': pshot(L2W((0, 214, 0)), 0, E14, 1.75, yc=292),
    'cone1': pshot(L2W((0, 208, 0)), 0, E14, 2.0, yc=292),
    'fil0':  pshot(L2W((0, 350, 0)), 0, E14, 1.0, yc=292),
    'whole': pshot((-332, 390, 0), 0, E14, 0.25, yc=296),
}

# =====================================================================
# 시간(박 몰림 포함)과 누적 시계
# =====================================================================
def is_real(seg): return SLOWF[seg['id']] == 1
def snap_beats(b):
    k = math.floor(b + 1e-9); f = b - k; return k + 1 - (1 - f) ** 3
def beats_in(cx):
    """구간 안 박 수. 느린 구간은 코어가 박마다 몰아준 위상, 실제 속도 구간은 여기서 같은 식으로 몰아줌(먼지 '쏙')."""
    if is_real(cx.seg): return snap_beats(cx.u / cx.beat)
    return cx.cyc + cx.ph
def acc(cx, table):
    tot = 0.0
    for s in cx.ep.segs[:cx.si]: tot += s['bars'] * 4 * table[s['id']]
    return tot + beats_in(cx) * table[cx.seg['id']]
def imp_angle(cx):
    sid = cx.seg['id']
    if is_real(cx.seg): return 2 * math.pi * ((cx.t * RPS) % 1.0)
    revs = 0.0
    for s in cx.ep.segs[:cx.si]:
        if not is_real(s): revs += s['bars'] * 4 * REV_PER_BEAT[s['id']]
    revs += (cx.cyc + cx.ph) * REV_PER_BEAT[sid]
    return -2 * math.pi * (revs % 1.0)
def accent(cx): return math.exp(-cx.beat_since / 0.09)
def bidx(cx): return int(round((cx.u - cx.beat_since) / cx.beat))

# =====================================================================
# 2D 덧그림
# =====================================================================
FONTDIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts')
_F11 = ImageFont.truetype(os.path.join(FONTDIR, 'Galmuri11-Bold.ttf'), 11)
_F9 = ImageFont.truetype(os.path.join(FONTDIR, 'Galmuri9.ttf'), 9)
_F11R = ImageFont.truetype(os.path.join(FONTDIR, 'Galmuri11.ttf'), 11)
_GL = {}
def glyphs(s, small=False):
    key = (s, small)
    if key not in _GL:
        f = _F9 if small else _F11
        im = Image.new('L', (len(s) * 13 + 8, 16), 0); d = ImageDraw.Draw(im); d.fontmode = '1'
        if small: d.text((1, 1), s, font=f, fill=255)
        else:   # 굵은 11px는 5가 6처럼 보여서 숫자만 보통 글꼴을 한 칸 겹쳐 굵게(코어와 같은 방식)
            import re as _re; x = 1
            for r in _re.findall(r'\d+|\D+', s):
                if r[0].isdigit():
                    d.text((x, 1), r, font=_F11R, fill=255); d.text((x + 1, 1), r, font=_F11R, fill=255); x += d.textlength(r, font=_F11R) + 1
                else:
                    d.text((x, 1), r, font=f, fill=255); x += d.textlength(r, font=f)
        a = np.array(im) > 127; _GL[key] = np.nonzero(a)
    return _GL[key]
def twidth(s, small=False):
    ys, xs = glyphs(s, small); return (xs.max() + 1) if len(xs) else 0
def ntext(img, s, x, y, col, center=False, small=False, outline=True, clipy=None):
    ys, xs = glyphs(s, small)
    if len(xs) == 0: return 0
    w = xs.max() + 1
    x = int(round(x - (w / 2 if center else 0))); y = int(round(y))
    H, W = img.shape[:2]
    y0c, y1c = (0, H) if clipy is None else clipy
    offs = ((1, 0), (0, 1), (1, 1), (-1, 0), (0, -1), (-1, -1), (1, -1), (-1, 1)) if outline else ()
    for (oy, ox) in offs:
        Y = ys + y + oy; X = xs + x + ox; ok = (Y >= y0c) & (Y < y1c) & (X >= 0) & (X < W); img[Y[ok], X[ok]] = INK
    Y = ys + y; X = xs + x; ok = (Y >= y0c) & (Y < y1c) & (X >= 0) & (X < W)
    img[Y[ok], X[ok]] = np.asarray(col, float)
    return w
def chipbox(img, x0, y0, x1, y1, fill, edge=None):
    x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
    img[y0 - 1:y1 + 1, x0 - 1:x1 + 1] = INK
    img[y0:y1, x0:x1] = fill
    img[y0:y0 + 1, x0:x1] = np.minimum(255, np.asarray(fill, float) * 1.25 + 30)
    img[y1 - 1:y1, x0:x1] = np.asarray(fill, float) * 0.6
    if edge is not None: img[y0:y1, x0:x0 + 2] = edge
def star(img, x, y, r, col=None):
    col = hx('fee761') if col is None else col
    H, W = img.shape[:2]; x = int(round(x)); y = int(round(y)); r = int(round(r))
    def Pp(xx, yy, c_):
        if 0 <= xx < W and 0 <= yy < H: img[yy, xx] = c_
    for c_, g in ((INK, 1), (col, 0)):
        for k in range(-r - g, r + g + 1):
            for t in range(-g, g + 1): Pp(x + k, y + t, c_); Pp(x + t, y + k, c_)
        rd = max(1, r // 2)
        for k in range(-rd - g, rd + g + 1): Pp(x + k, y + k, c_); Pp(x + k, y - k, c_)
    Pp(x, y, WHT)
def thick_arrow(img, x0, y0, x1, y1, col, head=5):
    for o, c_ in ((1, INK), (0, col)):
        arrow2(img, x0 + o, y0 + o, x1 + o, y1 + o, c_, head, 3)
def callout(img, px, py, tx, ty, txt, small=False):
    """흰 상자 이름표 + 가는 지시선(한 장에 2개까지)."""
    w = twidth(txt, small); h = 9 if small else 11
    bx0 = int(tx - w / 2 - 4); bx1 = bx0 + w + 8; by0 = int(ty - 3); by1 = by0 + h + 6
    bx0 = max(3, min(267 - (bx1 - bx0), bx0)); bx1 = bx0 + w + 8
    ex = min(max(px, bx0), bx1); ey = by1 if py > by1 else (by0 if py < by0 else py)
    line2(img, px + 1, py + 1, ex + 1, ey + 1, INK); line2(img, px, py, ex, ey, WHT)
    img[int(py) - 1:int(py) + 2, int(px) - 1:int(px) + 2] = WHT
    img[by0 - 1:by1 + 1, bx0 - 1:bx1 + 1] = INK
    img[by0:by1, bx0:bx1] = WHT
    ntext(img, txt, bx0 + 4, by0 + 2, hx('181425'), small=small, outline=False)

# ---------- 위쪽 계기판(속도 칩 · 눈금 · rpm 계기) + 장 칩 ----------
HUD_Y = 157
def hud(img, cx, count_up=None):
    sid = cx.seg['id']; age = cx.u
    fill = 6 if is_real(cx.seg) else CHAP[sid]
    prev = SEG_IDS[SEG_IDS.index(sid) - 1] if SEG_IDS.index(sid) > 0 else None
    pop = age < 0.45 and sid in ('a2', 'b', 'c', 'd', 'e', 'f1')
    # 왼쪽 속도 칩
    if pop:
        txt = '2배 빨리!' if sid in ('b', 'c', 'd', 'e') else ('실제 속도!' if sid == 'f1' else f'{SLOWF[sid]:,}배 느리게')
        colf = hx('fee761') if sid != 'a2' else hx('ff0044')
        w = twidth(txt); grow = 2 if age < 0.15 else 1
        chipbox(img, 6 - grow, HUD_Y - 1 - grow, 6 + w + 10 + grow, HUD_Y + 14 + grow, colf)
        ntext(img, txt, 11, HUD_Y + 1, hx('181425') if sid != 'a2' else WHT, outline=False)
    else:
        txt = slow_txt(sid); w = twidth(txt)
        chipbox(img, 6, HUD_Y - 1, 6 + w + 10, HUD_Y + 14, hx('f77622') if is_real(cx.seg) else hx('3a4466'), edge=hx('feae34'))
        ntext(img, txt, 11, HUD_Y + 1, WHT, outline=False)
    # 가운데 눈금(6칸, 빨라질수록 한 칸씩)
    mx = 104
    for k in range(6):
        x0 = mx + k * 10
        on = k < fill
        img[HUD_Y + 1:HUD_Y + 13, x0 - 1:x0 + 8] = INK
        img[HUD_Y + 2:HUD_Y + 12, x0:x0 + 7] = (hx('f77622') if k == 5 else hx('feae34')) if on else hx('262b44')
        if on and k == fill - 1 and age < 0.3: img[HUD_Y + 2:HUD_Y + 12, x0:x0 + 7] = WHT
    # 오른쪽 rpm 계기(바뀔 때 숫자가 돌아감)
    bx0, bx1 = 170, 264
    chipbox(img, bx0, HUD_Y - 1, bx1, HUD_Y + 14, hx('181425'), edge=hx('2ce8f5'))
    val = rpm_screen(sid) if count_up is None else count_up
    new = rpm_txt(val) if count_up is None else f'{val:,.0f}rpm'
    roll = (age < 0.3 and prev is not None and count_up is None)
    clip = (HUD_Y, HUD_Y + 13)
    if roll:
        k = ease(age / 0.3); old = rpm_txt(rpm_screen(prev))
        ntext(img, old, bx1 - 5 - twidth(old), HUD_Y + 1 - int(14 * k), hx('2ce8f5'), outline=False, clipy=clip)
        ntext(img, new, bx1 - 5 - twidth(new), HUD_Y + 1 + int(14 * (1 - k)), hx('2ce8f5'), outline=False, clipy=clip)
    else:
        ntext(img, new, bx1 - 5 - twidth(new), HUD_Y + 1, hx('2ce8f5'), outline=False)
    lab_ = '화면 속' if not is_real(cx.seg) else '모터'
    if bx0 + 5 + twidth(lab_, True) + 4 < bx1 - 5 - twidth(new): ntext(img, lab_, bx0 + 5, HUD_Y + 3, hx('8b9bb4'), small=True, outline=False)

def chip2(img, txt, col=None, y=HUD_Y + 19, x=None):
    """계기판 아래 작은 칩(실제 시간·겪어 본 사실)."""
    col = hx('fee761') if col is None else col
    w = twidth(txt, small=True); x0 = int(135 - w / 2 - 5) if x is None else x
    chipbox(img, x0, y, x0 + w + 10, y + 12, hx('181425'), edge=col)
    ntext(img, txt, x0 + 6, y + 2, col, small=True, outline=False)

def wall_sub_sign(img, cam):
    """끝 화면(구독) 판을 첫 장면 벽에 흐리게 미리(반복 재생 때도 보이게)."""
    x, y = P2(cam, (40, 110, -1190))
    x, y = int(x), int(y)
    if 190 <= y < 380 and 10 <= x < 240:
        a = 0.45
        reg = img[y:y + 11, x:x + 30]
        reg[:] = reg * (1 - a) + np.array([228, 59, 68]) * a
        tri = img[y + 3:y + 8, x + 4:x + 8]; tri[:] = tri * 0.5 + 255 * 0.5
        ntext(img, '구독', x + 10, y + 1, hx('ffd0d0'), small=True, outline=False)

# =====================================================================
# 먼지 알갱이(상태 없음: 누적 시계만으로 위치)
# =====================================================================
NDUST = 34
def hash01(i, k=0): return (math.sin(i * 12.9898 + k * 78.233) * 43758.5453) % 1.0
MOUTH = np.array([J[0] + 30 + 70, 6.0, 0.0])
INLET = L2W((WAND_X, 8, 0))
def dust_pos(k, clk):
    """한 알갱이: 바닥에서 기다림 → 헤드로 미끄러짐 → 봉을 타고 → 먼지통에서 빙글 돌다 벽 → 바닥 더미."""
    s = clk * 0.5 + hash01(k, 1)
    cyc = math.floor(s); f = s - cyc
    zk = -100 + 200 * hash01(k, 3 + cyc); xk = 30 + 260 * hash01(k, 5 + cyc)
    p0 = np.array([MOUTH[0] + xk, 2.0, zk])
    if f < 0.30: return p0, 'floor'
    if f < 0.42:
        q = ease((f - 0.30) / 0.12); return lerp(p0, MOUTH + (0, 0, zk * 0.3), q), 'fly'
    if f < 0.48:
        q = (f - 0.42) / 0.06; return lerp(MOUTH + (0, 0, zk * 0.3), J + (0, -5, 0), q), 'fly'
    if f < 0.68:
        q = (f - 0.48) / 0.20; return lerp(J, INLET, q), 'wand'
    q = (f - 0.68) / 0.32
    a = 2 * math.pi * (q * 3.2) + hash01(k, 7) * 6.28
    r = 40 + 12 * min(1, q * 2.5)
    y = 20 + 110 * math.sin(math.pi * min(1, q * 1.6)) * (1 - q) + (0 if q < 0.75 else -(q - 0.75) * 40)
    y = max(24.0, y)
    return L2W((r * math.cos(a), y, r * math.sin(a))), 'bin'
def draw_dust(fr, cx, big=1, clk=None):
    clk = acc(cx, FLOW) if clk is None else clk
    for k in range(NDUST):
        p, st = dust_pos(k, clk)
        col = hx('b8a08c') if k % 3 else hx('e4d4c0')
        if st == 'bin' and p[2] > 0.5: continue   # 잘린 앞쪽
        points(fr, p, col, size=big, depth=(st != 'wand' and st != 'bin'))

# =====================================================================
# 공통 장면
# =====================================================================
def vac_meshes(cx, blur=None, hot=True):
    ang = imp_angle(cx)
    if blur is None: blur = SLOWF[cx.seg['id']] <= 2048
    ms = list(cached('room', room)) + list(cached('body', body_static)) + list(cached('head', floor_head))
    ms += impeller(ang, blur, hot)
    ms += brush_roll(acc(cx, FLOW) * 2.6)
    return ms

def flow_line(img, cam, pts, t, col, gap=10, size=3):
    S = [P2(cam, p) for p in pts]
    for i in range(len(S) - 1):
        chevrons(img, S[i][0], S[i][1], S[i + 1][0], S[i + 1][1], t, col, gap=gap, size=size)

AIR_PATH = [MOUTH + (0, 10, 0), J, INLET, L2W((44, 60, 0)), L2W((15, 160, 0)), L2W((10, 230, 0)), L2W((0, 270, 0)), L2W((0, 330, 0)), L2W((0, 405, 0)), L2W((0, 440, 0))]

# ---------- a1 / f: 일상(어깨 너머) 실제 속도 ----------
def draw_real(cx, cam=None, seg_age=None):
    cam = cam or camof(SHOT['room'])
    fr = rend(vac_meshes(cx) + arm(), cam)
    img = fr.col
    draw_dust(fr, cx, big=2)
    a = accent(cx)
    mx, my = P2(cam, MOUTH)
    if a > 0.12:
        star(img, mx + 10, my - 2, 2 + 6 * a)
        k = 1 - a
        for j in range(5):      # 박마다 바닥 먼지가 '쏙' 빨려드는 선
            xx = mx + 18 + j * 9 + 24 * k; yy = my + 2 + (j % 2) * 3
            line2(img, xx, yy, xx - 8 - 10 * a, yy, hx('e4d4c0'))
    wall_sub_sign(img, cam)
    # 실제 속도 바람(봉 속 화살표)
    flow_line(img, cam, AIR_PATH[1:4], cx.t * 3.0, hx('86c8f0'), gap=12, size=3)
    flow_line(img, cam, AIR_PATH[7:], cx.t * 3.0, hx('ffffff'), gap=12, size=3)
    return img, fr

def draw_a1(cx):
    k = min(1.0, cx.u / 1.8)
    img, fr = draw_real(cx)
    hud(img, cx, count_up=RPM * (1 - (1 - k) ** 3))
    cam = fr.cam
    x, y = P2(cam, L2W((0, 270, 0)))
    callout(img, x, y, x + 70, y - 34, '모터 날개')
    return img

def draw_f(cx):
    img, fr = draw_real(cx)
    hud(img, cx)
    if cx.seg['id'] == 'f1':
        cam = fr.cam
        x, y = P2(cam, L2W((0, 270, 0)))
        callout(img, x, y, x + 70, y - 34, f'{RPM:,}rpm')
        if cx.u >= 4 * cx.beat:
            x2, y2 = P2(cam, MOUTH)
            callout(img, x2 + 8, y2 - 2, x2 + 70, y2 - 44, '바깥 공기가 밀어 넣음', small=True)
    return img

# ---------- a2: ① 모터 날개(8192배 느리게), 방에서 모터로 이어서 확대 ----------
def draw_a2(cx):
    kz = min(1.0, cx.u / (2 * cx.beat))                 # 첫 2박(1.33초) 동안 부드럽게 확대(박마다 끊지 않음)
    if kz < 1: cam = cam_zoom(SHOT['room'], SHOT['motor'], kz)
    else: cam = cam_zoom(SHOT['motor'], SHOT['motor2'], (cx.u - 2 * cx.beat) / (6 * cx.beat))
    fr = rend(vac_meshes(cx, blur=False) + (arm() if kz < 0.4 else []), cam)   # 팔은 확대 초반(아직 작을 때) 뺌: 모터를 가리지 않게
    img = fr.col
    draw_dust(fr, cx, big=2)
    hud(img, cx)
    chip2(img, f'실제로는 1바퀴 {TURN_MS:.2f}ms')
    ang = imp_angle(cx)
    a = accent(cx)
    # 세는 날개 끝(주황)에 박마다 별
    tip = L2W((IMP_R * math.cos(-ang) * 0.95, 268, IMP_R * math.sin(-ang) * 0.95))
    tip = L2W((20 * math.cos(ang), 268, -20 * math.sin(ang)))
    if kz > 0.6:
        x, y = P2(cam, tip)
        if a > 0.12: star(img, x, y, 2 + 6 * a)
        # 회전 화살표(날개 둘레)
        c0 = L2W((0, 262, 0)); rr = 30
        pts = [P2(cam, L2W((rr * math.cos(t_), 262, -rr * math.sin(t_)))) for t_ in np.linspace(0.3, 2.2, 16)]
        for i in range(len(pts) - 1): line2(img, *pts[i], *pts[i + 1], hx('fee761'))
        arrow2(img, *pts[-2], *pts[-1], hx('fee761'), 4, 1)
        # 날개가 공기를 모터 쪽으로 던짐(4박부터)
        if cx.u >= 4 * cx.beat:
            flow_line(img, cam, [L2W((0, 236, 0)), L2W((0, 300, 0)), L2W((0, 360, 0)), L2W((0, 420, 0))], acc(cx, FLOW) * 6, hx('ffffff'), gap=11, size=4)
        xm, ym = P2(cam, L2W((-20, 300, -20)))
        xi, yi = P2(cam, L2W((15, 266, 0)))
        callout(img, xi, yi, xi + 60, yi + 52, f'날개 {BLADES}장')
        callout(img, xm, ym, xm - 40, ym - 60, '모터(자석·코일)')
    return img

# ---------- b: ② 기압 차(4096배) ----------
def pressure_panel(img, x0, y0, cx):
    a = accent(cx)
    chipbox(img, x0, y0, x0 + 104, y0 + 40, hx('181425'), edge=hx('feae34'))
    ntext(img, '바깥', x0 + 6, y0 + 4, hx('c0cbdc'), small=True, outline=False)
    ntext(img, '안쪽', x0 + 6, y0 + 22, hx('c0cbdc'), small=True, outline=False)
    wob = int(2 * a)
    img[y0 + 5:y0 + 13, x0 + 30:x0 + 98] = hx('f77622')
    lo = 44 - wob * 3
    img[y0 + 23:y0 + 31, x0 + 30:x0 + 30 + lo] = hx('2f6db8')
    img[y0 + 23:y0 + 31, x0 + 30 + lo:x0 + 98] = hx('262b44')
    ntext(img, '1013hPa', x0 + 50, y0 + 4, WHT, small=True)
    ntext(img, '더 낮음', x0 + 52, y0 + 22, WHT, small=True)

def draw_b(cx):
    k = cx.u / cx.seg_len
    cam = cam_lerp(SHOT['press0'], SHOT['press1'], k)          # 모터에서 먼지통 입구 쪽으로 2마디 내내 천천히
    fr = rend(vac_meshes(cx, blur=False), cam)
    img = fr.col
    hud(img, cx)
    chip2(img, '바깥 공기 1013hPa가 누른다', hx('f77622'))
    clk = acc(cx, FLOW)
    # 안쪽: 공기 알갱이 드문드문(파랑) / 바깥: 빽빽(주황 점)
    H, W = img.shape[:2]
    inside = []
    for j in range(16):
        yy = 40 + 280 * hash01(j, 11); rr = 44 * hash01(j, 12)
        aa = 6.28 * hash01(j, 13) + clk * 0.8
        inside.append(L2W((rr * math.cos(aa), yy, -abs(rr * math.sin(aa)))))
    points(fr, inside, hx('2ce8f5'), size=2, depth=False)
    bi = bidx(cx); a = accent(cx)
    push = 6 * (1 - a)
    for j in range(90):                                          # 바깥 공기 알갱이: 빽빽하게, 박마다 몸통 쪽으로 툭
        x = 6 + 258 * hash01(j, 21); y = 196 + 200 * hash01(j, 22)
        jx = math.sin(clk * 9 + j) * 1.5
        xx, yy = int(x + jx), int(y)
        if fr.oid[yy, xx] >= 899 or fr.oid[yy, xx] == 0:
            img[yy - 1:yy + 2, xx - 1:xx + 2] = INK; img[yy:yy + 1, xx:xx + 1] = hx('feae34')
    xi, yi = P2(cam, INLET)
    for (sgn, yl) in ((1, 70), (1, 150), (1, 230), (-1, 120), (-1, 200), (-1, 290)):   # 몸통 둘레에서 안쪽으로 누르는 화살표
        r0 = (MOT_R if yl > MOT_Y0 else BIN_R) + 34 + 10 * (1 - a); r1 = (MOT_R if yl > MOT_Y0 else BIN_R) + 6
        x0_, y0_ = P2(cam, L2W((sgn * r0, yl, 0))); x1_, y1_ = P2(cam, L2W((sgn * r1, yl, 0)))
        if 190 < y0_ < 400 and 190 < y1_ < 400: thick_arrow(img, x0_, y0_, x1_, y1_, hx('f77622'), 4)
    if a > 0.12: star(img, xi, yi, 2 + 6 * a, hx('f77622'))
    flow_line(img, cam, [INLET, L2W((44, 60, 0)), L2W((15, 160, 0)), L2W((10, 236, 0)), L2W((0, 300, 0)), L2W((0, 380, 0))], clk * 6, hx('86c8f0'), gap=11, size=4)
    pressure_panel(img, 158, 330 if cx.u < 4 * cx.beat else 330, cx)
    xm, ym = P2(cam, L2W((0, 262, -10)))
    callout(img, xm, ym, xm + 64, ym - 40, '날개 뒤: 공기 모자람', small=True)
    return img

# ---------- c: ③ 큰 회오리(2048배) ----------
def draw_c(cx):
    k = cx.u / cx.seg_len
    cam = cam_zoom(SHOT['bin0'], SHOT['bin1'], k)
    fr = rend(vac_meshes(cx), cam)
    img = fr.col
    hud(img, cx)
    chip2(img, '그래서 먼지통은 아래부터 찬다', hx('f6757a'))
    clk = acc(cx, FLOW)
    # 나선 공기길(뒤쪽 반) 점선이 돌며 내려감
    for ring_r, col in ((48, hx('86c8f0')), (38, hx('2ce8f5'))):
        P = []; C = []
        for i in range(160):
            q = i / 160; aa = q * 2 * math.pi * 3 + clk * 2.2; yy = 160 - 140 * q
            if math.sin(aa) > 0: continue
            if ((i + int(clk * 30)) % 6) < 3: P.append(L2W((ring_r * math.cos(aa), yy, ring_r * math.sin(aa))))
        points(fr, P, col, size=2, depth=False)
    # 먼지 덩어리: 박마다 하나가 벽에 '탁' 부딪혀 미끄러져 내려감
    bi = bidx(cx); a = accent(cx); bf = beats_in(cx) % 1.0
    for j in range(6):
        b0 = bi - j
        if b0 < 0: continue
        age = j + bf
        aa = math.pi * (1.05 + 0.13 * (b0 % 7))
        if age < 1.0: r = 30 + 22 * ease(age); yy = 120 - 10 * age
        else: r = 52.5; yy = max(30.0, 110 - 34 * (age - 1))
        p = L2W((r * math.cos(aa), yy, r * math.sin(aa)))
        x, y = P2(cam, p)
        xi_, yi_ = int(x), int(y)
        if 3 <= yi_ < 476 and 3 <= xi_ < 266:
            img[yi_ - 2:yi_ + 3, xi_ - 2:xi_ + 3] = INK; img[yi_ - 1:yi_ + 2, xi_ - 1:xi_ + 2] = hx('b8a08c'); img[yi_ - 1, xi_ - 1] = hx('e4d4c0')
        if j == 0 and a > 0.1:
            star(img, x, y, 2 + 6 * a)
    # 가벼운 공기는 가운데 그물로(위로)
    flow_line(img, cam, [L2W((0, 60, -10)), L2W((0, 120, -10)), L2W((0, 180, -10))], clk * 5, hx('ffffff'), gap=10, size=3)
    xw, yw = P2(cam, L2W((-53, 110, -10)))
    callout(img, xw, yw, xw - 10, yw - 56, '벽으로 휙!', small=False)
    xs, ys = P2(cam, L2W((0, 150, -SHR_R)))
    callout(img, xs, ys, xs + 70, ys + 40, '그물: 공기만 통과', small=True)
    return img

# ---------- d: ④ 작은 회오리 14개(1024배) ----------
def draw_d(cx):
    k = cx.u / cx.seg_len
    cam = cam_zoom(SHOT['cone0'], SHOT['cone1'], k)
    fr = rend(vac_meshes(cx), cam)
    img = fr.col
    hud(img, cx)
    clk = acc(cx, FLOW)
    bi = bidx(cx); a = accent(cx)
    hotk = [k_ for k_ in range(CONE_N) if cone_xz(k_)[1] <= 3]       # 보이는(뒤쪽) 원뿔
    for kk in hotk:
        x0, z0 = cone_xz(kk)
        P = []
        for i in range(60):
            q = i / 60; rr = 7.0 - 4.2 * q; aa = q * 2 * math.pi * 4 + clk * 4 + kk
            if math.sin(aa) > 0.1: continue
            if ((i + int(clk * 25)) % 5) < 3: P.append(L2W((x0 + rr * math.cos(aa), CONE_Y1 - 6 - (CONE_Y1 - 6 - CONE_Y0) * q, z0 + rr * math.sin(aa))))
        points(fr, P, hx('e4d4c0') if kk % 2 else hx('fee761'), size=2, depth=False)
    kk = hotk[bi % len(hotk)]
    x0, z0 = cone_xz(kk)
    tx, ty = P2(cam, L2W((x0, CONE_Y0 - 2, z0)))
    if a > 0.1:
        star(img, tx, ty, 2 + 6 * a)
    bf = beats_in(cx) % 1.0
    for j in range(4):                                           # 원뿔 끝에서 고운 먼지가 톡 떨어짐
        yy = ty + 4 + bf * 22 + j * 4
        if yy < 400: img[int(yy), int(tx) + (j % 2)] = hx('e4d4c0')
    # 큰 원 vs 작은 원 비교 미니 그림(아래 오른쪽)
    px0, py0 = 186, 318
    chipbox(img, px0, py0, px0 + 78, py0 + 62, hx('181425'), edge=hx('feae34'))
    circle2(img, px0 + 22, py0 + 30, 15, hx('5a6988'))
    circle2(img, px0 + 58, py0 + 30, 6, hx('feae34'))
    a1_ = clk * 3; a2_ = clk * 3 * (15 / 6)
    img[int(py0 + 30 + 15 * math.sin(a1_)) - 1:int(py0 + 30 + 15 * math.sin(a1_)) + 2, int(px0 + 22 + 15 * math.cos(a1_)) - 1:int(px0 + 22 + 15 * math.cos(a1_)) + 2] = WHT
    img[int(py0 + 30 + 6 * math.sin(a2_)) - 1:int(py0 + 30 + 6 * math.sin(a2_)) + 2, int(px0 + 58 + 6 * math.cos(a2_)) - 1:int(px0 + 58 + 6 * math.cos(a2_)) + 2] = WHT
    ntext(img, '큰 원', px0 + 10, py0 + 49, hx('8b9bb4'), small=True, outline=False)
    ntext(img, '작은 원', px0 + 44, py0 + 49, hx('feae34'), small=True, outline=False)
    ntext(img, '힘 ↑', px0 + 46, py0 + 4, hx('feae34'), small=True, outline=False)
    if cx.u >= 4 * cx.beat:
        g = '79,000G'; w = twidth(g)
        chipbox(img, 10, 330, 10 + w + 12, 346, hx('be4a2f'))
        ntext(img, g, 16, 332, WHT, outline=False)
    xc, yc = P2(cam, L2W((x0, CONE_Y1 - 20, z0)))
    callout(img, xc, yc, xc - 60, yc - 34, f'원뿔 {CONE_N}개')
    return img

# ---------- e: ⑤ 필터와 공기 길 전체(512배), 필터에서 전체로 빠지며 ----------
def draw_e(cx):
    kz = min(1.0, cx.u / (3 * cx.beat))
    cam = cam_zoom(SHOT['fil0'], SHOT['whole'], kz)
    fr = rend(vac_meshes(cx), cam)
    img = fr.col
    draw_dust(fr, cx, big=2)
    hud(img, cx)
    clk = acc(cx, FLOW)
    bi = bidx(cx); a = accent(cx)
    # 공기 꾸러미가 박마다 한 구간씩 전진(바닥→봉→통→원뿔→모터→필터→밖)
    S = [P2(cam, p) for p in AIR_PATH]
    seg_k = bi % (len(S) - 1)
    for i in range(len(S) - 1):
        col = hx('fee761') if i == seg_k else (hx('86c8f0') if i < 6 else hx('ffffff'))
        chevrons(img, S[i][0], S[i][1], S[i + 1][0], S[i + 1][1], clk * 6, col, gap=9 if kz > 0.5 else 12, size=3)
    if a > 0.1:
        x, y = S[seg_k + 1]; star(img, x, y, 2 + 5 * a)
    # 필터에 걸린 아주 작은 알갱이(필터 안쪽 면, 점점 쌓임)
    P = []
    for j in range(40):
        aa = math.pi + math.pi * hash01(j, 31); yy = FIL_Y0 + 4 + (FIL_Y1 - FIL_Y0 - 8) * hash01(j, 32)
        if hash01(j, 33) < 0.35 + 0.08 * bi: P.append(L2W((31 * math.cos(aa), yy, 31 * math.sin(aa) * 0.9)))
    points(fr, P, hx('733e39'), size=1, depth=False)
    if kz < 0.7:
        xf, yf = P2(cam, L2W((-30, 370, -20)))
        callout(img, xf, yf, xf + 60, yf - 50, '필터 99.97%')
    else:
        xf, yf = P2(cam, L2W((0, 370, 0)))
        callout(img, xf, yf, xf + 40, yf - 26, '필터', small=True)
        xh, yh = P2(cam, MOUTH)
        callout(img, xh, yh, xh + 10, yh - 70, '바닥에서 시작', small=True)
    return img

DRAW = {'a1': draw_a1, 'a2': draw_a2, 'b': draw_b, 'c': draw_c, 'd': draw_d, 'e': draw_e, 'f1': draw_f, 'f2': draw_f}
def draw3(cx):
    return DRAW[cx.seg['id']](cx)
