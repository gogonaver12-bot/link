"""도트 원리 편 공통 엔진. 편마다 장면 모듈(episodes_code/ep_xxx.py)만 쓰면 박자·자막·속도표·효과음·영상이 나온다.
실행: SONG=.../song EP=ep_engine python3 dp_render.py out.mp4 [프레임,프레임,...]

장면 모듈이 정할 것
  REAL_PERIOD  실제 기계 한 사이클 시간(초). 속도표('1/42 속도')를 계산할 때 쓴다.
  CYCLE_BEATS  느리게 하기 전(slow=1) 한 사이클이 노래 몇 박인지. 사이클 시작(ph=0)은 늘 박 위에 온다.
  SEGMENTS     [dict(id, bars, slow, label?, sub?, caps=[(박, 한글1, 한글2, 영어)], tags=[(시작박, 끝박, 글, 색)])]
               bars 합 = 노래 마디 수. slow=8이면 한 사이클이 CYCLE_BEATS*8 박. label을 주면 속도표 대신 그 글.
  SFX          {구간id 또는 '*': [(사이클 위상 0~1, 종류, 세기)]}  종류: hit, click, tick, hiss, whoosh, clunk, buzz
  draw(img, cx)  img(240x135x3, 0~255 float)에 그림. 그림은 y 76~214 사이. cx 안의 값은 아래 Ctx 참고.
  THUMB_LABELS 선택: 썸네일용이 아니라 처음 나오는 이름표 [(글, x, y, (r,g,b))]
"""
import numpy as np, math, os, sys, json, wave, subprocess, importlib
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import chip
import heart_art as HA
import vessel_art as VA

W, H, S, FPS = 135, 240, 8, 30
YY, XX = np.mgrid[0:H, 0:W].astype(float)
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
THR = np.tile(BAYER, (H // 4 + 1, W // 4 + 1))[:H, :W]
TTF = '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'
F10, F12, F16 = (ImageFont.truetype(TTF, s, index=1) for s in (10, 12, 16))
def c(h): return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)
BG = c('0a1024')

# 재사용 그림 도구(심장·혈관에서 쓰던 것)
tube, chaikin_open, poly_mask, seg_dist, ell, shade_ramp = HA.tube, HA.chaikin_open, HA.poly_mask, HA.seg_dist, HA.ell, HA.shade_ramp
chevron, path_arrows = VA.chevron, VA.path_arrows
METAL = np.array([c('1e2430'), c('3a4454'), c('5e6a7c'), c('8c98aa'), c('c4ccd8'), c('eef2f8')])
STEEL_DARK = np.array([c('14161c'), c('262a34'), c('3c424e'), c('5a6270')])
OIL = np.array([c('2a1a08'), c('4a300e'), c('6e4a18'), c('9a6a24')])
COOL = np.array([c('0a2a4a'), c('124a7a'), c('1e6eaa'), c('46a0dc')])
FIRE = np.array([c('7a1a00'), c('d04a00'), c('ff8a10'), c('ffc840'), c('fff4b0')])

def text(img, s, x, y, col, font=F10, center=False, shadow=True, box=None):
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

def label(img, s, x, y, col):
    return text(img, s, x, y, col, F10, box=c('0a1024'))

def zoom(img, fx, fy, z):
    ys = np.clip((fy + (np.arange(H) - fy) / z).astype(int), 0, H - 1)
    xs = np.clip((fx + (np.arange(W) - fx) / z).astype(int), 0, W - 1)
    return img[ys][:, xs].copy()

def dissolve(a, b, k):
    """k 0→1 동안 a에서 b로 디더 녹아듦."""
    out = a.copy(); m = THR < k; out[m] = b[m]; return out

def cyl_shade(img, m, d_from_axis, radius, ramp, light_side=-1):
    """원통 명암: 축에서의 부호 거리(왼쪽 음수)로 밝기."""
    k = np.clip(d_from_axis / max(radius, 1e-6), -1, 1)
    nz = np.sqrt(np.clip(1 - k * k, 0, 1))
    v = np.clip(0.2 + 0.7 * nz + 0.25 * (-k * light_side) * 0.6 + (THR - 0.5) * 0.25, 0, 0.999)
    img[m] = ramp[(v * len(ramp)).astype(int)][m]

def box_shade(img, x0, y0, x1, y1, ramp, bevel=1):
    """빛이 왼쪽 위에서 오는 금속 판(테두리 밝고 어두움)."""
    x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
    if x1 <= x0 or y1 <= y0: return
    n = len(ramp)
    sub = img[max(0, y0):min(H, y1), max(0, x0):min(W, x1)]
    if sub.size == 0: return
    hh, ww = sub.shape[:2]
    v = 0.55 + (THR[max(0, y0):max(0, y0) + hh, max(0, x0):max(0, x0) + ww] - 0.5) * 0.2
    sub[:] = ramp[np.clip((v * n).astype(int), 0, n - 1)]
    sub[:bevel, :] = ramp[min(n - 1, int(n * 0.85))]; sub[:, :bevel] = ramp[min(n - 1, int(n * 0.8))]
    sub[-bevel:, :] = ramp[1]; sub[:, -bevel:] = ramp[1]

def outline(img, m, col=None):
    col = c('08060c') if col is None else col
    e = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
    img[e] = col

class Ctx: pass

class Episode:
    def __init__(self, mod_name, song):
        self.m = importlib.import_module(mod_name)
        self.song = song; self.bm = json.load(open(song + '.json'))
        self.bpm = self.bm['bpm']; self.beat = 60 / self.bpm
        segs = self.m.SEGMENTS; t = 0.0
        self.segs = []
        for s in segs:
            d = dict(s); d['t0'] = t; d['t1'] = t + s['bars'] * 4 * self.beat; t = d['t1']; self.segs.append(d)
        self.dur = t
        total_bars = sum(s['bars'] for s in segs)
        nb = self.bm['bars'] if isinstance(self.bm.get('bars'), int) else len(self.bm.get('bars', [])) or total_bars
        assert total_bars <= nb, ('구간 마디 수가 노래보다 많음', total_bars, nb)
        self.mt_cache = {}

    def seg_at(self, t):
        for i, s in enumerate(self.segs):
            if s['t0'] <= t < s['t1']: return i, s
        return len(self.segs) - 1, self.segs[-1]

    def cyc_len(self, s): return self.beat * self.m.CYCLE_BEATS * s.get('slow', 1)

    def mech(self, t):
        """시각 t에서의 (구간 번호, 구간, 구간 안 시간, 위상 0~1, 구간 안 사이클 번호, 누적 사이클)."""
        i, s = self.seg_at(t); u = t - s['t0']; L = self.cyc_len(s)
        cyc = u / L
        acc = sum((p['t1'] - p['t0']) / self.cyc_len(p) for p in self.segs[:i])
        return i, s, u, cyc % 1.0, int(cyc), acc + cyc

    def speed_label(self, s):
        if s.get('label'): return s['label']
        ratio = self.cyc_len(s) / self.m.REAL_PERIOD
        if abs(ratio - 1) < 0.08: return '실제 속도'
        if ratio > 1: return f'1/{int(round(ratio)):,} 속도'
        return f'{1 / ratio:.0f}배 빠르게'

    def events(self):
        """효과음 시각 목록 [(t, 종류, 세기)]: 사이클 위상이 지정값을 지나는 순간(1ms 단위로 찾음)."""
        out = []; prev = None
        for t in np.arange(0, self.dur, 0.001):
            i, s, u, ph, _, mt = self.mech(t)
            if prev is not None and prev[0] == i:
                for (p, kind, g) in self.m.SFX.get(s['id'], self.m.SFX.get('*', [])):
                    a, b = prev[1], ph
                    crossed = (a < p <= b) if b >= a else (a < p or p <= b)
                    if crossed: out.append((round(t, 4), kind, g))
            elif prev is None or prev[0] != i:
                for (p, kind, g) in self.m.SFX.get(s['id'], self.m.SFX.get('*', [])):
                    if p == 0: out.append((round(t, 4), kind, g))
            prev = (i, ph)
        return out

    # ---------- 소리 ----------
    def music(self):
        SR = chip.SR; out = np.zeros(int((self.dur + 1) * SR))
        with wave.open(self.song + '.wav') as w:
            x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, w.getnchannels())[:, 0].astype(np.float32) / 32768
        n = min(len(x), len(out)); out[:n] += x[:n] * 0.55
        def add(sig, t, g):
            i = int(t * SR); seg = out[i:i + len(sig)]; seg += sig[:len(seg)] * g
        def env(n, dec): return np.exp(-np.arange(n) / SR / dec)
        for (t, kind, g) in self.events():
            if kind == 'hit':
                n = int(0.35 * SR); tt = np.arange(n) / SR
                ph = np.cumsum(70 * (1 + 2 * np.exp(-tt * 30))) / SR
                add(np.sin(2 * np.pi * ph) * env(n, 0.09) + chip.noise(0.35, 0.05)[:n] * 0.5, t, 0.9 * g)
            elif kind == 'click':
                cl = chip.noise(0.03, 0.004); pu = chip.pulse(2200, 0.012, 0.5); cl[:len(pu)] += pu * 0.4; add(cl, t, 0.6 * g)
            elif kind == 'tick':
                add(chip.pulse(3200, 0.01, 0.5) * env(int(0.01 * SR), 0.003)[:int(0.01 * SR)], t, 0.5 * g)
            elif kind == 'hiss':
                add(chip.noise(0.3, 0.12), t, 0.25 * g)
            elif kind == 'whoosh':
                n = int(0.4 * SR); nz = chip.noise(0.4, 1.0)[:n]
                add(nz * np.sin(np.linspace(0, np.pi, n)) ** 2, t, 0.22 * g)
            elif kind == 'clunk':
                add(chip.kick(0.2), t, 0.7 * g)
            elif kind == 'buzz':
                n = int(0.25 * SR); tt = np.arange(n) / SR
                add(np.sign(np.sin(2 * np.pi * 120 * tt)) * env(n, 0.12) * 0.5, t, 0.25 * g)
        out = out[:int(self.dur * SR)]
        out = np.tanh(out * 1.2); out = out / max(1e-6, np.abs(out).max()) * 0.85
        return out.astype(np.float32)

    # ---------- 그림 ----------
    def frame(self, fi, state):
        t = fi / FPS
        i, s, u, ph, cyc, mt = self.mech(t)
        cx = Ctx(); cx.t = t; cx.seg = s; cx.si = i; cx.u = u; cx.ph = ph; cx.cyc = cyc; cx.mt = mt
        cx.beat = self.beat; cx.seg_len = s['t1'] - s['t0']; cx.dt_cyc = (1 / FPS) / self.cyc_len(s)
        cx.state = state; cx.beat_since = (t % self.beat); cx.beat_idx = int(t / self.beat + 1e-6)
        cx.ep = self
        img = np.zeros((H, W, 3)); img[:] = BG
        gx = (XX + int(t * 3)) % 12 == 0; gy = (YY + int(t * 2)) % 12 == 0
        img[(gx | gy) & (YY > 74) & (YY < 216)] = c('111a36')
        self.m.draw(img, cx)
        # 위 글자: 속도표, 부제, 자막 2줄 + 영어
        text(img, self.speed_label(s), W // 2, 4, c('ffb040'), F16, center=True)
        if s.get('sub'): text(img, s['sub'], W // 2, 21, c('7a80a0'), F10, center=True)
        caps = [cp for cp in s.get('caps', []) if cp[0] * self.beat <= u]
        if caps:
            cp = caps[-1]; pop = 2 if u - cp[0] * self.beat < 0.08 else 0
            text(img, cp[1], W // 2, 34 - pop, c('ffffff'), F12, center=True)
            text(img, cp[2], W // 2, 48 - pop, c('ffd84a'), F12, center=True)
            text(img, cp[3], W // 2, 62, c('8a90b0'), F10, center=True)
        for (b0, b1, tg, col) in s.get('tags', []):
            if b0 * self.beat <= u < b1 * self.beat:
                text(img, tg, W // 2, 220, c('ffffff'), F12, center=True, box=col)
        img[234:235, 20:115] = c('202848'); img[234:235, 20:20 + int(95 * t / self.dur)] = c('ffb040')
        # 박마다 아주 살짝 번쩍(장면이 박에 맞춰 숨 쉬게)
        img = img + math.exp(-cx.beat_since / 0.07) * 8
        return np.clip(img, 0, 255).astype(np.uint8)

def render(mod_name, song, out, frames=None):
    ep = Episode(mod_name, song); NF = int(ep.dur * FPS); state = {}
    if frames:
        for f in range(max(frames) + 1):
            im = ep.frame(f, state)
            if f in frames: Image.fromarray(im).resize((W * S, H * S), Image.NEAREST).save(out.replace('.png', f'_{f}.png'))
        return
    a = ep.music(); wav = out + '.wav'; chip.save_wav(wav, a)
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-i', wav, '-vf', f'scale={W*S}:{H*S}:flags=neighbor', '-c:v', 'libx264', '-preset', 'medium', '-crf', '16',
                          '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for f in range(NF): p.stdin.write(ep.frame(f, state).tobytes())
    p.stdin.close(); p.wait(); os.remove(wav)
    print('done', out, NF, 'events', len(ep.events()))
