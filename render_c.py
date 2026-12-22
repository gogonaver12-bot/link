"""심장이 뛰는 원리: 도트 단면도 + 느린 화면 + 단계 이름표 + 한영 자막 + 코드 칩튠.
135x240에서 그리고 8배(1080x1920). 실행: python3 render_c.py out.mp4 [프레임번호]"""
import numpy as np, subprocess, sys, math, os
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chip
import heart_art as A
import vessel_art as VA
OY = 12  # 심장 전체를 아래로 내림(자막과 겹치지 않게)

W, H, S, FPS = 135, 240, 8, 30
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
THR = np.tile(BAYER, (H // 4 + 1, W // 4 + 1))[:H, :W]
TTF = '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'
F10, F12, F16 = (ImageFont.truetype(TTF, s, index=1) for s in (10, 12, 16))
def c(h): return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)

import json
SONG = os.environ.get('SONG', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dot-principle', 'episodes', 'ep001-heart', 'song'))
BEATMAP = json.load(open(SONG + '.json'))
BPM = BEATMAP['bpm']; BEAT = 60 / BPM; BAR = 4 * BEAT; PER = BEAT  # 실제 심장 한 번 = 음악 한 박
SLOW = 8
# 구간: A 실제 속도 1마디, B 1/8 속도 4마디(심장 2번), D 실제 속도 3마디
TA, TB, TD = BAR, BAR + 4 * BAR, 8 * BAR
DUR = TD
TZ = BAR + 4 * BAR + BAR  # 대동맥 확대 시작(마디 시작 = 노래 박)

def heart_time(t):
    """영상 시각 -> (심장 시간 누적, 이 프레임의 심장 시간 증가 속도)"""
    if t < TA: return t + 0.1, 1.0
    if t < TB: return TA + 0.1 + (t - TA) / SLOW, 1 / SLOW
    return TA + 0.1 + (TB - TA) / SLOW + (t - TB), 1.0

def phase(h):
    hc = h % PER
    a = math.sin(math.pi * hc / 0.1) if hc < 0.1 else 0.0               # 심방 수축
    v = math.sin(math.pi * (hc - 0.1) / 0.3) ** 0.7 if 0.1 <= hc < 0.4 else 0.0  # 심실 수축
    av_open = hc < 0.1 or hc >= 0.45
    sl_open = 0.12 <= hc < 0.4
    return hc, a, v, av_open, sl_open

# 쿵(방실판막 닫힘, hc=0.1)·쾅(반월판 닫힘, hc=0.4) 시각을 프레임 단위로 찾기
def find_sounds():
    lub, dub = [], []
    ts = np.arange(0, DUR, 1 / 2000)
    prev = None
    for t in ts:
        hc = heart_time(t)[0] % PER
        if prev is not None:
            if prev < 0.1 <= hc: lub.append(t)
            if prev < 0.4 <= hc: dub.append(t)
        prev = hc
    return [0.0] + lub, dub  # 시작 순간이 hc=0.1(쿵)
LUB, DUB = find_sounds()

# ---------- 음악: 따로 만든 노래 + 심장 효과음 ----------
def load_wav(path):
    import wave
    with wave.open(path) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, w.getnchannels())[:, 0]
    return x.astype(np.float32) / 32768
def music():
    SR = chip.SR; out = np.zeros(int((DUR + 1) * SR))
    song = load_wav(SONG + '.wav'); out[:len(song)] += song[:len(out)] * 0.55
    def add(sig, t, g):
        i = int(t * SR); seg = out[i:i + len(sig)]; seg += sig[:len(seg)] * g
    # 심장 소리: 쿵(낮고 굵게) 쾅(짧고 높게). 느린 구간은 늘어난 소리
    def thump(f0, dur, dec):
        n = int(dur * SR); tt = np.arange(n) / SR
        ph = np.cumsum(f0 * (1 + 1.5 * np.exp(-tt * 25))) / SR
        return np.sin(2 * np.pi * ph) * np.exp(-tt / dec)
    for t in LUB:
        sl = TA <= t < TB
        add(thump(48 if sl else 60, 0.9 if sl else 0.25, 0.28 if sl else 0.07), t, 0.95)
        if sl: add(chip.noise(0.6, 0.18), t, 0.10)
    for t in DUB:
        sl = TA <= t < TB
        add(thump(80 if sl else 95, 0.6 if sl else 0.18, 0.16 if sl else 0.05), t, 0.75)
    out = out[:int(DUR * SR)]
    out = np.tanh(out * 1.2); out = out / np.abs(out).max() * 0.85
    return out.astype(np.float32)

# ---------- 그림 ----------
BG = c('0a1024'); WALL = c('8c2438'); WALL_HI = c('c04a5a'); WALL_LO = c('5a1426'); OUT = c('2a0812')
BLUE = [c('1a2a70'), c('2a48b0'), c('4a78e8')]; RED = [c('701018'), c('b02028'), c('f04848')]
VALVE = c('f4e4c0')
YY, XX = np.mgrid[0:H, 0:W]

def rect(m, x0, y0, x1, y1):
    m[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = True

def heart_masks(a, v):
    ia = int(round(4 * a)); iv = int(round(7 * v)); ib = int(round(11 * v)); ow = int(round(4 * v))
    wall = np.zeros((H, W), bool)
    # 바깥 근육: 위(심방) 둥근 사각 + 아래(심실) 끝이 뾰족한 U
    rect(wall, 22, 86, 114, 122)
    for y in range(118, 186):
        hw = 46 - ow
        if y > 148: hw = int((46 - ow) * math.sqrt(max(0.0, 1 - ((y - 148) / (37 - ib * 0.6)) ** 2)))
        if hw > 0: wall[y, 67 - hw:68 + hw] = True
    # 모서리 둥글게
    for (x, y) in [(22, 86), (113, 86), (23, 86), (112, 86), (22, 87), (113, 87)]: wall[y, x] = False
    ra = np.zeros((H, W), bool); la = np.zeros_like(ra); rv = np.zeros_like(ra); lv = np.zeros_like(ra)
    rect(ra, 28 + ia, 92 + ia, 55 - ia, 116 - ia // 2)
    rect(la, 80 + ia, 92 + ia, 107 - ia, 116 - ia // 2)
    for y in range(124, 176):
        bot = 172 - ib
        if y > bot: continue
        sh = int(max(0, (y - 150)) * 0.45) if y > 150 else 0
        rv[y, 28 + iv + sh:64 - iv // 2] = True
        lv[y, 72 + iv // 2:108 - iv - sh] = True
    return wall, ra, la, rv, lv

# 관(안쪽 통로) 마스크: 대정맥(왼쪽 들어옴), 폐정맥(오른쪽 들어옴), 폐동맥(위로 나가 왼쪽), 대동맥(위로 나가 오른쪽)
PIPE_B = np.zeros((H, W), bool); PIPE_R = np.zeros((H, W), bool)
rect(PIPE_B, 0, 100, 30, 107)      # 대정맥 -> 우심방
rect(PIPE_B, 57, 76, 63, 124)      # 폐동맥 세로
rect(PIPE_B, 0, 76, 63, 82)        # 폐동맥 -> 왼쪽(폐로)
rect(PIPE_R, 105, 100, 135, 107)   # 폐정맥 -> 좌심방
rect(PIPE_R, 72, 70, 78, 124)      # 대동맥 세로
rect(PIPE_R, 72, 70, 135, 76)      # 대동맥 -> 오른쪽(온몸으로)
PIPE_WALL_B = np.zeros((H, W), bool); PIPE_WALL_R = np.zeros((H, W), bool)
for src, dst in ((PIPE_B, PIPE_WALL_B), (PIPE_R, PIPE_WALL_R)):
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            dst |= np.roll(np.roll(src, dy, 0), dx, 1)
    dst &= ~src

# 피 알갱이 경로(점 목록)와 관문(판막) 구간
def poly(pts, step=1.0):
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
        for i in range(n): out.append((x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n))
    return np.array(out)
PATH_B = [(-3, 103.5), (30, 103.5), (41, 104), (41, 112)], [(41, 112), (41, 126)], [(41, 126), (46, 150), (56, 140), (60, 126)], [(60, 126), (60, 118)], [(60, 118), (60, 79), (-3, 79)]
PATH_R = [(138, 103.5), (105, 103.5), (94, 104), (94, 112)], [(94, 112), (94, 126)], [(94, 126), (90, 150), (80, 140), (75, 126)], [(75, 126), (75, 118)], [(75, 118), (75, 73), (138, 73)]
# 관문 0=늘 흐름, 1=방실판막, 2=심실 안(방실판막 열릴 때 들어옴/수축 때 나감), 3=반월판
def build_path(segs):
    pts = []; gate = []
    for gi, s in enumerate(segs):
        p = poly(s); pts.append(p); gate += [gi] * len(p)
    return np.concatenate(pts), np.array(gate)
PB, GB = build_path([[(x, y + OY) for x, y in sg] for sg in A.PATH_B]); PR, GR = build_path([[(x, y + OY) for x, y in sg] for sg in A.PATH_R])

class Flow:
    def __init__(self, P, G, n, seed):
        self.P, self.G = P, G; r = np.random.default_rng(seed)
        self.s = np.sort(r.random(n)) * (len(P) - 1); self.j = r.integers(-2, 3, size=(n, 2))
    def step(self, dh, av, sl, v):
        L = len(self.P) - 1
        for i in np.argsort(-self.s):
            g = self.G[int(self.s[i])]
            sp = 70.0
            if g == 0: sp = 45.0
            if g == 1 and not av: sp = 0.0
            if g == 2: sp = 90.0 * v if sl else (55.0 if av else 0.0)
            if g == 3 and not sl: sp = 0.0
            if g == 4: sp = 60.0 + 120 * v
            ns = self.s[i] + sp * dh
            # 앞 구간 관문이 닫혀 있으면 문 앞에서 멈춤
            ng = self.G[min(L, int(ns))]
            if ng == 1 and not av and g != 1: ns = min(ns, self.first(1) - 1 - (i % 4))
            if ng == 3 and not sl and g != 3: ns = min(ns, self.first(3) - 1 - (i % 4))
            self.s[i] = ns if ns < L else ns - L
    def first(self, g): return int(np.argmax(self.G == g))
    def draw(self, img, cols, mask):
        for i, s in enumerate(self.s):
            x, y = self.P[int(s)]; g = self.G[int(s)]
            jx, jy = (self.j[i] if g in (0, 2) else (0, 0)) if g != 4 else (0, self.j[i][1] // 2)
            X, Y = int(round(x + jx)), int(round(y + jy))
            if 0 <= X < W and 0 <= Y < H and mask[Y, X]:
                img[Y, X] = cols[2]
                if X + 1 < W and mask[Y, X + 1]: img[Y, X + 1] = cols[1]

FB = Flow(PB, GB, 70, 1); FR = Flow(PR, GR, 70, 2)

def text(img, s, x, y, col, font, center=False, shadow=True, box=None):
    tmp = Image.new('1', (W * 2, 24), 0); d = ImageDraw.Draw(tmp); d.text((0, 0), s, font=font, fill=1)
    a = np.array(tmp, bool); ys, xs = np.nonzero(a)
    if len(xs) == 0: return 0
    wdt = xs.max() + 1
    if center: x = x - wdt // 2
    if box is not None:
        hgt = ys.max() + 1
        img[max(0, y - 2):y + hgt + 2, max(0, x - 3):min(W, x + wdt + 3)] = box
        shadow = False
    for (dx, dy, cc) in ([(1, 1, c('03050c'))] if shadow else []) + [(0, 0, col)]:
        Y = ys + y + dy; X = xs + x + dx; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W)
        img[Y[ok], X[ok]] = cc
    return wdt

# 자막 일정: (시작, 끝, 속도표, 이름표, 이름표색, 흰줄, 노랑줄, 영어줄)
CAPS = [
    (0, TA, '실제 속도', None, None, '심장은 1분에 72번', '쉬지 않고 뛴다', '72 beats a minute'),
    (TA, TA + 2.4, '1/8 속도', '1 심실 수축', c('e03a4a'), '아래 방이 꽉 쥐어', '피를 밖으로 쏜다', 'Ventricles squeeze'),
    (TA + 2.4, TA + 5.07, '1/8 속도', '2 이완', c('3a78e0'), '출구 문이 탁 닫히고', '방이 다시 커진다', 'Exit valves snap shut'),
    (TA + 5.07, TA + 6.67, '1/8 속도', '3 심방 수축', c('e0a030'), '위 방이 짜서', '아래 방을 채운다', 'Atria top up'),
    (TA + 6.67, TA + 10.0, '1/8 속도', None, None, '파란 피는 폐로,', '빨간 피는 온몸으로', 'Blue: lungs / Red: body'),
    (TA + 10.0, TB, '1/8 속도', None, None, '쿵, 쾅 소리는', '문(판막) 닫히는 소리', 'Lub-dub = valves closing'),
    (TB, TB + BAR, '실제 속도', None, None, '하루에 약', '10만 번 뛴다', 'About 100,000 a day'),
    (TB + BAR, TB + 2 * BAR, '실제 속도', None, None, '대동맥을 확대하면', '뛸 때마다 부푼다', 'Aorta swells each beat'),
    (TB + 2 * BAR, TB + 2.5 * BAR, '실제 속도', None, None, '늘어난 벽이 돌아가며', '피를 한 번 더 민다', 'Elastic recoil pushes'),
    (TB + 2.5 * BAR, DUR + 1, '실제 속도', None, None, '한 번에 약 70mL,', '1분에 약 5L', '70 mL a beat, 5 L a min'),
]

def since(times, t):
    p = [x for x in times if x <= t]; return t - p[-1] if p else 99

def frame(fi, state):
    t = fi / FPS
    h, rate = heart_time(t)
    hc, a, v, av, sl = phase(h)
    if state is not None: FB.step(rate / FPS, av, sl, v); FR.step(rate / FPS, av, sl, v)
    img = np.zeros((H, W, 3)); img[:] = BG
    # 배경 격자(도면 느낌, 천천히 흐름)
    gx = (XX + int(t * 3)) % 12 == 0; gy = (YY + int(t * 2)) % 12 == 0
    img[(gx | gy) & (YY > 66)] = c('111a36')
    # 해부도 심장(따로 그린 층을 OY만큼 내려 붙임)
    layer = np.zeros((H, W, 3)); layer[:] = -1
    M = A.draw(layer, a, v, av, sl, t)
    layer = np.roll(layer, OY, 0); keep = (layer >= 0).all(2)
    img[keep] = layer[keep]
    cav = np.roll(M['ra'] | M['rv'] | M['la'] | M['lv'], OY, 0)
    vessel = np.roll(M['vessels'], OY, 0)
    blue_ok = (cav | vessel) & (img[:, :, 2] > img[:, :, 0])
    red_ok = (cav | vessel) & (img[:, :, 0] >= img[:, :, 2])
    FB.draw(img, A.VEIN[[1, 2, 4]], blue_ok)
    FR.draw(img, A.ART[[1, 3, 4]], red_ok)
    # 피 흐름 화살표: 그 구간 문이 열려 피가 움직일 때만, 흐르는 방향으로 움직임
    moving = {0: True, 1: av, 2: (sl or av), 3: sl, 4: True}
    off = h * 30
    VA.path_arrows(img, PB, GB, moving, off, c('d8e6ff'))
    VA.path_arrows(img, PR, GR, moving, off + 10, c('ffe0d8'))
    # 대동맥 확대: 심장 화면에서 대동맥으로 들어가 확대(0.5초) → 혈관 단면으로 녹아듦(0.35초)
    vessel_mode = t >= TZ
    if vessel_mode:
        u = t - TZ
        if u < 0.5:
            z = 1 + 5 * (u / 0.5) ** 2; fx, fy = 90.0, 92.0
            ys = np.clip((fy + (np.arange(H) - fy) / z).astype(int), 0, H - 1)
            xs = np.clip((fx + (np.arange(W) - fx) / z).astype(int), 0, W - 1)
            img = img[ys][:, xs].copy()
        else:
            vimg = np.zeros((H, W, 3)); vimg[:] = BG
            VA.draw(vimg, t, 1 / FPS, LUB, t > TZ + 0.9, text, F10)
            if u < 0.85:
                mix = THR < (u - 0.5) / 0.35
                img[mix] = vimg[mix]
            else:
                img = vimg
            if u > 0.6: text(img, '대동맥 확대', 4, 76, c('ffd84a'), F10, box=c('0a1024'))
    # 이름표(처음과 '피 흐름' 자막 때)
    if (t < TA or (TA + 6.67 <= t < TA + 10.0)) and not vessel_mode:
        for (s_, x_, y_, col_) in (('대정맥', 2, 72, c('9ab8ff')), ('폐동맥', 2, 112, c('9ab8ff')), ('대동맥', 99, 74, c('ffa0a0')), ('폐정맥', 105, 146, c('ffa0a0'))):
            text(img, s_, x_, y_, col_, F10, box=c('0a1024'))
    # 쿵/쾅 글자
    sl_lub = since(LUB, t); sl_dub = since(DUB, t)
    win = 0.7 if TA <= t < TB else 0.22
    if sl_lub < win and not vessel_mode: text(img, '쿵!', 20 + (1 if int(t * 30) % 2 else -1), 196, c('ffffff'), F16, center=True)
    if sl_dub < win and not vessel_mode: text(img, '쾅!', 112, 196, c('ffe060'), F16, center=True)
    # 위 자막
    cap = [cc for cc in CAPS if cc[0] <= t < cc[1]][0]
    spd, tag, tagc, l1, l2, en = cap[2:]
    text(img, spd, W // 2, 4, c('ffb040'), F16, center=True)
    text(img, ('대동맥 · 맥박' if vessel_mode else '심장 · 1분 72번') if spd == '실제 속도' else '심장 · 한 번에 6.7초', W // 2, 21, c('7a80a0'), F10, center=True)
    u = t - cap[0]; pop = 2 if u < 0.08 else 0
    text(img, l1, W // 2, 34 - pop, c('ffffff'), F12, center=True)
    text(img, l2, W // 2, 48 - pop, c('ffd84a'), F12, center=True)
    text(img, en, W // 2, 62, c('8a90b0'), F10, center=True)
    # 단계 이름표(아래)
    if tag:
        text(img, tag, W // 2, 220, c('ffffff'), F12, center=True, box=tagc)
    # 진행 막대 + 상표
    img[234:235, 20:115] = c('202848'); img[234:235, 20:20 + int(95 * t / DUR)] = c('ffb040')
    # 쿵 때 살짝 번쩍
    img = img + math.exp(-sl_lub / (0.25 if TA <= t < TB else 0.08)) * 14
    return np.clip(img, 0, 255).astype(np.uint8)

if __name__ == '__main__':
    out = sys.argv[1]; NF = int(DUR * FPS)
    if len(sys.argv) > 2:
        targets = [int(x) for x in sys.argv[2].split(',')]
        for f in range(max(targets) + 1):
            im = frame(f, 1)
            if f in targets: Image.fromarray(im).resize((W * S, H * S), Image.NEAREST).save(out.replace('.png', f'_{f}.png'))
        sys.exit()
    a = music(); wav = out + '.wav'; chip.save_wav(wav, a)
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-i', wav, '-vf', f'scale={W*S}:{H*S}:flags=neighbor', '-c:v', 'libx264', '-preset', 'medium', '-crf', '16',
                          '-pix_fmt', 'yuv420p', '-af', 'volume=-3dB,alimiter=limit=0.82:level=false', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for f in range(NF): p.stdin.write(frame(f, 1).tobytes())
    p.stdin.close(); p.wait(); os.remove(wav); print('done', out, NF, 'lub', len(LUB), 'dub', len(DUB))
