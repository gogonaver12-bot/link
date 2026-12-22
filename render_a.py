"""8비트 밤거리: 칩튠에 맞춰 움직이는 도트 영상. 135x240에서 그리고 8배 확대(1080x1920)."""
import numpy as np, subprocess, sys, math
from PIL import Image, ImageDraw, ImageFont
import chip

W, H, S, FPS = 135, 240, 8, 30
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
FONT = ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', 12, index=1)
FONTS = ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', 10, index=1)

audio, EV, DUR = chip.build()
chip.save_wav('music_a.wav', audio)
BEAT = 0.5
NF = int(DUR * FPS)

# ---------- 소리 분석: 프레임별 8밴드 에너지 ----------
win = 2048
bands_edges = [40, 90, 160, 300, 550, 1000, 1800, 3200, 6000]
freqs = np.fft.rfftfreq(win, 1 / chip.SR)
BANDS = np.zeros((NF, 8))
for f in range(NF):
    c = int(f / FPS * chip.SR)
    seg = audio[max(0, c - win // 2):c + win // 2]
    if len(seg) < win: seg = np.pad(seg, (0, win - len(seg)))
    sp = np.abs(np.fft.rfft(seg * np.hanning(win)))
    for b in range(8):
        m = (freqs >= bands_edges[b]) & (freqs < bands_edges[b + 1])
        BANDS[f, b] = sp[m].mean()
BANDS = np.log1p(BANDS) / np.log1p(BANDS).max(0, keepdims=True).clip(1e-6)
# 부드럽게 떨어지게(올라갈 땐 바로, 내려갈 땐 천천히)
for f in range(1, NF):
    BANDS[f] = np.maximum(BANDS[f], BANDS[f - 1] * 0.86)

def since(times, t):
    p = [x for x in times if x <= t]
    return t - p[-1] if p else 99.0

# ---------- 팔레트 ----------
def c(h): return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)
SKY = [c('140c2a'), c('1f1240'), c('2e1a5c'), c('4a2373'), c('7a2f7f'), c('b04a7c')]
NEON = [c('ff4fa3'), c('38e8ff'), c('ffd84a'), c('8dff6a'), c('b46bff')]
CHORD_COL = [c('ff4fa3'), c('38e8ff'), c('ffd84a'), c('8dff6a')]  # Am F C G

rng = np.random.default_rng(3)

def dither_grad(h, cols, y0, y1):
    """y0~y1 세로 그라데이션을 4x4 디더링으로."""
    img = np.zeros((h, W, 3))
    ys = np.arange(h)[:, None]
    t = np.clip((ys - y0) / (y1 - y0), 0, 1) * (len(cols) - 1)
    t = np.repeat(t, W, 1)
    base = np.floor(t).astype(int); frac = t - base
    thr = np.tile(BAYER, (h // 4 + 1, W // 4 + 1))[:h, :W]
    idx = np.clip(base + (frac > thr), 0, len(cols) - 1)
    for i, col in enumerate(cols): img[idx == i] = col
    return img

SKYIMG = dither_grad(H, SKY, 0, 160)
STARS = [(rng.integers(0, W), rng.integers(0, 110), rng.random() * 6.28, rng.random()) for _ in range(46)]

def make_city(n, hmin, hmax, wmin, wmax, seed):
    r = np.random.default_rng(seed); out = []; x = 0
    while x < n:
        w = int(r.integers(wmin, wmax)); h = int(r.integers(hmin, hmax))
        wins = r.random((h // 4 + 1, w // 3 + 1)) < 0.45
        wc = r.integers(0, 3, size=wins.shape)
        out.append((x, w, h, wins, wc, int(r.integers(0, 5)), r.random() < 0.35)); x += w + int(r.integers(0, 3))
    return out, x
FAR, FARW = make_city(400, 22, 58, 9, 18, 1)
NEAR, NEARW = make_city(400, 38, 92, 14, 26, 2)

def draw_city(img, city, period, scroll, ground, body, edge, wincols, snare, chord_col, neon=False, t=0):
    for (x0, w, h, wins, wc, nc, sign) in city:
        for rep in (0, period):
            x = int(round(x0 + rep - scroll % period))
            if x > W or x + w < 0: continue
            xa, xb = max(0, x), min(W, x + w); top = ground - h
            img[top:ground, xa:xb] = body
            img[top:ground, xa:min(W, xa + 1)] = edge
            img[top:top + 1, xa:xb] = edge
            # 창문
            for j in range(wins.shape[0]):
                for i in range(wins.shape[1]):
                    wy = top + 3 + j * 4; wx = x + 2 + i * 3
                    if wy + 2 > ground - 2 or wx + 1 >= x + w - 1 or wx < 0 or wx + 1 >= W: continue
                    lit = wins[j, i]
                    # 스네어마다 몇 개 창문이 깜빡
                    if snare < 0.12 and (i * 7 + j * 3 + int(t * 2)) % 9 == 0: lit = not lit
                    if lit: img[wy:wy + 2, wx:wx + 1 + (1 if neon else 0)] = wincols[wc[j, i]]
            if neon and sign:
                sx = x + w - 4; sy = top + 4
                if 0 <= sx < W - 2:
                    on = 1.0 if (int(t / 0.25) + nc) % 4 else 0.25
                    col = NEON[nc]
                    img[sy:sy + 12, sx:sx + 3] = body * 0.4 + col * 0.25
                    img[sy + 1:sy + 11, sx + 1:sx + 2] = col * on + body * (1 - on)

# ---------- 캐릭터(직접 그린 18x24) ----------
UP = [
 ".....KKKKKKK......",
 "....KHHHHHHHK.....",
 "...KHHHHHHHHHK....",
 "..KHHHHHHHHHHHK...",
 ".MMKHHHHHSSSSSK...",
 "MMMKHHHSSSSSSSSK..",
 "MMMKHHSSSSESSSEK..",
 "MMMKHSSSSSESSSESK.",
 ".MMKSSSSSSSSSSSSK.",
 "...KSSSSSSSsssSK..",
 "....KKSSSSSSSKK...",
 "....KOOOKKOOOK....",
 "...KOOOOOOOOOOK...",
 "..KOOOOOOOOOOOOK..",
 "..KOoOOOOOOOOoOK..",
 ".KSKoOOOOOOOOoKSK.",
 ".KSKoOOOOOOOOoKSK.",
 "..K.KooooooooK.K..",
]
LEGA = [
 "....KPPPPPPPPK....",
 "....KPPPKPPPPK....",
 "....KPpPKPpPPK....",
 "....KPPPKPPPK.....",
 "...KWWWWKWWWWK....",
 "...KKKKKKKKKKK....",
]
LEGB = [
 "...KPPPPKPPPPK....",
 "..KPPpK...KPpPK...",
 ".KPPPK.....KPPPK..",
 "KPPPK.......KPPPK.",
 "KWWWWK.....KWWWWK.",
 "KKKKKK......KKKKKK",
]
SPC = {'K': c('180f24'), 'H': c('2a1f3d'), 'S': c('ffcfa0'), 's': c('dd9f78'), 'E': c('180f24'),
       'O': c('ff8a3c'), 'o': c('c85a28'), 'P': c('3c50a0'), 'p': c('283270'), 'W': c('f0f0f0'), 'M': c('f03ca0')}
def sprite(rows):
    rows = [r.ljust(18, '.')[:18] for r in rows]
    a = np.zeros((len(rows), 18, 3)); m = np.zeros((len(rows), 18), bool)
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch in SPC: a[y, x] = SPC[ch]; m[y, x] = True
    return a, m
SPR = [sprite(UP + LEGA), sprite(UP + LEGB)]

NOTE = ["..XX", "..XX", "..X.", "..X.", "XXX.", "XXX.", ".X.."]  # 작은 음표 4x7
NOTEM = np.array([[ch == 'X' for ch in r] for r in NOTE])

def blit(img, spr, m, x, y, tint=None):
    h, w = m.shape
    for yy in range(h):
        for xx in range(w):
            X, Y = x + xx, y + yy
            if m[yy, xx] and 0 <= X < W and 0 <= Y < H:
                img[Y, X] = spr[yy, xx] if tint is None else tint

def text(img, s, x, y, col, font=FONT, shadow=True):
    im = Image.new('1', (W, 16), 0); d = ImageDraw.Draw(im); d.text((0, 0), s, font=font, fill=1)
    a = np.array(im, bool)
    for (dx, dy, cc) in ([(1, 1, c('100820'))] if shadow else []) + [(0, 0, col)]:
        ys, xs = np.nonzero(a)
        ys = ys + y + dy; xs = xs + x + dx
        ok = (ys >= 0) & (ys < H) & (xs >= 0) & (xs < W)
        img[ys[ok], xs[ok]] = cc

def pitch_col(n):
    return NEON[(n * 7) % 5]

GROUND = 168
def frame(fi):
    t = fi / FPS
    kick = math.exp(-since(EV['kick'], t) / 0.10)
    snare = since(EV['snare'], t)
    ch = [cc for (tt, cc) in EV['chord'] if tt <= t]; ci = ch[-1] if ch else 0
    ccol = CHORD_COL[ci]
    img = SKYIMG.copy()
    # 별: 반짝 + 하이햇에 살짝
    hat = math.exp(-since(EV['hat'], t) / 0.06)
    for (x, y, ph, b) in STARS:
        v = 0.5 + 0.5 * math.sin(t * 3 + ph)
        if v > 0.45 or b > 0.8:
            img[y, x] = c('fff4d8') if v + hat * b > 1.1 else c('9a86d8')
    # 달 + 킥에 맞춰 번지는 빛
    mx, my, mr = 106, 42, 14
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.hypot(xx - mx, yy - my)
    # 달 둘레 원형 이퀄라이저(32줄기)
    bnow = BANDS[min(fi, NF - 1)]
    for k in range(32):
        a = k / 32 * 6.2832 - 1.5708
        b = k % 16; v = bnow[b if b < 8 else 15 - b]
        ln = 2 + v * 15 + kick * 2
        r = mr + 3
        while r < mr + 3 + ln:
            px = int(round(mx + math.cos(a) * r)); py = int(round(my + math.sin(a) * r))
            if 0 <= px < W and 0 <= py < H:
                tip = r > mr + 1 + ln
                img[py, px] = c('ffffff') if tip else ccol * (0.55 + 0.45 * (r - mr) / 18)
            r += 1
    moon = d < mr
    img[moon] = c('ffe9c4')
    img[moon & (xx - mx + (yy - my) * 0.3 > 6)] = c('e8c99a')
    for (cx, cy, cr) in [(96, 36, 3), (104, 45, 2), (93, 46, 2)]:
        img[(np.hypot(xx - cx, yy - cy) < cr) & moon] = c('d7b487')
    # 먼 건물
    draw_city(img, FAR, FARW, t * 8, 160, c('2a1d4e'), c('3d2a6a'), [c('5a4a9a'), c('7a5ab0'), c('4a3a80')], snare, ccol, t=t)
    # 가까운 건물
    draw_city(img, NEAR, NEARW, t * 26, GROUND, c('160f2c'), c('2c1f50'), [c('ffd36b'), c('ff9ad0'), c('7fe8ff')], snare, ccol, neon=True, t=t)
    # 인도
    img[GROUND:GROUND + 6] = c('3a2d5a'); img[GROUND:GROUND + 1] = c('6a5a96')
    for x in range(W):
        if (x + int(t * 60)) % 12 == 0: img[GROUND + 1:GROUND + 6, x] = c('2a1f44')
    # 도로 + 반사(위 장면을 뒤집어 물결치게)
    top = GROUND + 6
    img[top:] = c('120b22')
    for y in range(top, H):
        sy = GROUND - 1 - (y - top) * 1
        if sy < 0: break
        off = int(round(math.sin(y * 0.55 + t * 7) * (1 + (y - top) / 25)))
        row = np.roll(img[sy], off, 0)
        fade = max(0.0, 0.42 - (y - top) * 0.006)
        img[y] = img[y] * (1 - fade) + row * fade
    # 차선
    ly = 206
    for x in range(W):
        if (x + int(t * 90)) % 20 < 10: img[ly:ly + 2, x] = c('d8c86a') * 0.8
    # 캐릭터: 8분음표마다 한 걸음, 코드 바뀔 때 점프
    step = int(t / (BEAT / 2)) % 2
    tc = since([tt for (tt, _) in EV['chord']], t)
    jump = int(-14 * max(0.0, 1 - ((tc - 0.25) / 0.25) ** 2)) if tc < 0.5 and t > 1 else 0
    bob = -1 if step == 1 else 0
    cx, cy = 26, GROUND + 4 - 24 + bob + jump
    # 발밑 그림자
    sw = 12 - min(6, -jump // 2)
    img[GROUND + 4:GROUND + 5, cx + 9 - sw // 2:cx + 9 + sw // 2] = c('1a1230')
    spr, m = SPR[step if jump == 0 else 1]
    blit(img, spr, m, cx, cy)
    # 음표 파티클: 멜로디 음마다 머리 위에서 생겨 왼쪽 위로
    for (tt, n, ln) in EV['lead']:
        age = t - tt
        if 0 <= age < 1.4:
            px = int(cx + 14 - age * 34 + math.sin(age * 9 + n) * 3)
            py = int(cy - 4 - age * 40 - (n - 72) * 0.8)
            if age < 1.1 or int(t * 20) % 2: blit(img, None, NOTEM, px, py, tint=pitch_col(n))
    # 글자
    text(img, '8비트 밤거리', 6, 8, c('ffffff'))
    text(img, 'NIGHT RUN', 7, 22, ccol, font=FONTS)
    # 킥 플래시 + 흔들림
    img = img + kick * 22
    if kick > 0.6: img = np.roll(img, 1, 0)
    return np.clip(img, 0, 255).astype(np.uint8)

if __name__ == '__main__':
    out = sys.argv[1]
    only = int(sys.argv[2]) if len(sys.argv) > 2 else None
    if only is not None:
        Image.fromarray(frame(only)).resize((W * S, H * S), Image.NEAREST).save(out); sys.exit()
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-i', 'music_a.wav', '-vf', f'scale={W*S}:{H*S}:flags=neighbor', '-c:v', 'libx264', '-preset', 'medium', '-crf', '16',
                          '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for f in range(NF):
        p.stdin.write(frame(f).tobytes())
    p.stdin.close(); p.wait(); print('done', out, NF)
