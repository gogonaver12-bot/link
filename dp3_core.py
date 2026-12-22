"""도트 원리 2세대 엔진: 3D 모양을 270x480 도트로 찍고(pix3d), 글자는 540x960에서 굵은 테두리로.
장면 모듈은 dp_core와 같은 REAL_PERIOD, CYCLE_BEATS, SEGMENTS, SFX에 더해
  ENGINE3 = True
  draw3(cx) -> (480,270,3) 배열.  cx.tag_xy = (x, y) 를 정하면 단계 이름표를 그 자리(270 기준)에 그림.
  HOOK(선택) = 첫 화면 큰 질문 [줄1, 줄2]
출력 프레임 540x960, ffmpeg가 1080x1920로 2배.
"""
import numpy as np, math, os, sys, subprocess
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import dp_core, chip
from dp_core import Episode, Ctx, c

NW, NH = 270, 480          # 그림 해상도
OW, OH = 540, 960          # 글자 해상도(출력)
FPS = 30
SNAP_POW = 3.5   # 클수록 박 직후에 더 몰아서 움직임
TTF = '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'
def font(sz, sharp=False): return ImageFont.truetype(TTF, sz, index=1 if sharp else 0)
F_SPEED, F_CAP, F_EN, F_SUB, F_TAG, F_TAG2 = font(46), font(33), font(20), font(20), font(24), font(15)

# 사람 도트 화가들이 많이 쓰는 32색 팔레트(Endesga 32) + 파랑 2색. 장면 전체를 이 팔레트로 맞춰 색이 한 벌처럼 보이게.
PAL_HEX = ['be4a2f','d77643','ead4aa','e4a672','b86f50','733e39','3e2731','a22633','e43b44','f77622','feae34','fee761','63c74d','3e8948',
           '265c42','193c3e','124e89','0099db','2ce8f5','ffffff','c0cbdc','8b9bb4','5a6988','3a4466','262b44','181425','ff0044','68386c',
           'b55088','f6757a','e8b796','c28569','2f6db8','86c8f0']
PAL = np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in PAL_HEX], float)
def quantize(a):
    flat = a.reshape(-1, 3)
    key = (flat[:, 0].astype(np.int64) << 16) | (flat[:, 1].astype(np.int64) << 8) | flat[:, 2].astype(np.int64)
    u, inv = np.unique(key, return_inverse=True)
    uc = np.stack([(u >> 16) & 255, (u >> 8) & 255, u & 255], 1).astype(float)
    r = (uc[:, None, 0] + PAL[None, :, 0]) / 2
    d = (2 + r / 256) * (uc[:, None, 0] - PAL[None, :, 0]) ** 2 + 4 * (uc[:, None, 1] - PAL[None, :, 1]) ** 2 + (2 + (255 - r) / 256) * (uc[:, None, 2] - PAL[None, :, 2]) ** 2
    return PAL[d.argmin(1)][inv].reshape(a.shape)

def textlayer(items):
    """items: [(글, x, y, 글자색, 테두리색, 폰트, 테두리굵기, 가운데)] -> (mask_fill(H,W,3), alpha) 이진."""
    im = Image.new('RGBA', (OW, OH), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for (s, x, y, fill, stroke, f, sw, center) in items:
        if center:
            w = d.textlength(s, font=f); x = x - w / 2
        if sw:
            d.text((x, y), s, font=f, fill=stroke + (255,), stroke_width=sw, stroke_fill=stroke + (255,))
        d.text((x, y), s, font=f, fill=fill + (255,), stroke_width=1, stroke_fill=fill + (255,))
    a = np.asarray(im).astype(float)
    return a[..., :3], a[..., 3] > 110

def tw(s, f):
    return ImageDraw.Draw(Image.new('L', (1, 1))).textlength(s, font=f)

class Episode3(Episode):
    def frame(self, fi, state):
        t = fi / FPS
        i, s, u, ph, cyc, mt = self.mech(t)
        # 박자 강세: 박마다 움직임이 '탁' 튀고 박 사이엔 천천히(박 경계 위치는 그대로라 효과음·위상은 안 바뀜)
        if s.get('label') != '실제 속도' and not s.get('no_snap'):
            nb = u / self.beat; k = math.floor(nb + 1e-9); f = nb - k
            wf = 1 - (1 - f) ** SNAP_POW
            t_w = min(s["t1"] - 1e-6, s["t0"] + (k + wf) * self.beat)
            i, s, _, ph, cyc, mt = self.mech(t_w)
        cx = Ctx(); cx.t = t; cx.seg = s; cx.si = i; cx.u = u; cx.ph = ph; cx.cyc = cyc; cx.mt = mt
        cx.beat = self.beat; cx.seg_len = s['t1'] - s['t0']; cx.dt_cyc = (1 / FPS) / self.cyc_len(s)
        cx.state = state; cx.beat_since = (t % self.beat); cx.beat_idx = int(t / self.beat + 1e-6)
        cx.ep = self; cx.tag_xy = None; cx.fi = fi
        nat = quantize(np.clip(np.asarray(self.m.draw3(cx), float), 0, 255).round())
        # 박 치는 순간 장면이 1칸 툭 내려앉았다 돌아옴
        bump = 1 if cx.beat_since < 2.5 / FPS else 0
        if bump: nat = np.vstack([nat[:1], nat[:-1]])
        img = nat.repeat(2, 0).repeat(2, 1)
        # 위쪽 글자 자리 어둡게(장면은 그대로 보이게 계단식)
        top = 300
        for k in range(0, top, 4):
            a = 0.78 * (1 - k / top) ** 0.8
            img[k:k + 4] *= (1 - a)
        items = []
        items.append((self.speed_label(s), OW // 2, 22, (255, 176, 64), (24, 10, 0), F_SPEED, 4, True))
        if s.get('sub'): items.append((s['sub'], OW // 2, 78, (150, 158, 190), (8, 10, 20), F_SUB, 3, True))
        caps = [cp for cp in s.get('caps', []) if cp[0] * self.beat <= u]
        if caps:
            cp = caps[-1]; age = u - cp[0] * self.beat
            pop = int(round(6 * math.exp(-age / 0.06) * math.cos(age * 40))) if age < 0.25 else 0
            items.append((cp[1], OW // 2, 112 - pop, (255, 255, 255), (6, 8, 16), F_CAP, 4, True))
            items.append((cp[2], OW // 2, 152 - pop, (255, 216, 74), (20, 10, 0), F_CAP, 4, True))
            items.append((cp[3], OW // 2, 196, (170, 178, 210), (6, 8, 16), F_EN, 3, True))
        fill, m = textlayer(items)
        img[m] = fill[m]
        # 단계 이름표(왼쪽 상자, 8비트 원리 형식)
        for (b0, b1, tg, col) in s.get('tags', []):
            if b0 * self.beat <= u < b1 * self.beat:
                age = u - b0 * self.beat
                tx, ty = cx.tag_xy if cx.tag_xy else (NW // 2, 430)
                tx, ty = int(tx * 2), int(ty * 2)
                kor = tg; en = None
                if '|' in tg: kor, en = tg.split('|')
                wdt = int(max(tw(kor, F_TAG), tw(en, F_TAG2) if en else 0)) + 20
                hgt = 34 if not en else 52
                x0 = tx - wdt // 2 if not cx.tag_xy or cx.tag_xy[0] > 60 else tx
                if cx.tag_xy is None: x0 = tx - wdt // 2
                slide = int(max(0, 1 - age / 0.12) * -40)
                x0 += slide
                colv = np.array(col, float)
                y0 = ty
                img[y0 - 3:y0 + hgt + 3, max(0, x0 - 3):x0 + wdt + 3] = (8, 8, 14)
                img[y0:y0 + hgt, max(0, x0):x0 + wdt] = colv
                img[y0:y0 + 3, max(0, x0):x0 + wdt] = np.minimum(255, colv * 1.35 + 30)
                img[y0 + hgt - 3:y0 + hgt, max(0, x0):x0 + wdt] = colv * 0.6
                its = [(kor, x0 + wdt / 2, y0 + 3, (255, 255, 255), (0, 0, 0), F_TAG, 0, True)]
                if en: its.append((en, x0 + wdt / 2, y0 + 31, (255, 255, 255), (0, 0, 0), F_TAG2, 0, True))
                f2, m2 = textlayer(its); img[m2] = f2[m2]
        # 진행 막대
        img[944:948, 40:500] = (30, 36, 64); img[944:948, 40:40 + int(460 * t / self.dur)] = (255, 176, 64)
        img = img * (1 + 0.10 * math.exp(-cx.beat_since / 0.07)) + math.exp(-cx.beat_since / 0.07) * 14
        return np.clip(img, 0, 255).astype(np.uint8)

def render(mod_name, song, out, frames=None, workers=4):
    ep = Episode3(mod_name, song); NF = int(ep.dur * FPS)
    if frames:
        state = {}
        for f in frames:
            im = ep.frame(f, state)
            Image.fromarray(im).save(out.replace('.png', f'_{f}.png'))
        return
    a = ep.music(); wav = out + '.wav'; chip.save_wav(wav, a)
    # 병렬: 프레임을 조각으로 나눠 미리 그려 raw로 저장
    import multiprocessing as mp
    import tempfile; tmpd = tempfile.mkdtemp(prefix='dp3_')
    chunks = [(mod_name, song, k, NF, workers, tmpd) for k in range(workers)]
    with mp.get_context('fork').Pool(workers) as pool: pool.map(_work, chunks)
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{OW}x{OH}', '-r', str(FPS), '-i', '-',
                          '-i', wav, '-vf', f'scale={OW*2}:{OH*2}:flags=neighbor', '-c:v', 'libx264', '-preset', 'medium', '-crf', '16',
                          '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for f in range(NF):
        fn = os.path.join(tmpd, f'{f:05d}.raw'); p.stdin.write(open(fn, 'rb').read()); os.remove(fn)
    p.stdin.close(); p.wait(); os.remove(wav); os.rmdir(tmpd)
    print('done', out, NF, 'events', len(ep.events()))

def _work(arg):
    mod_name, song, k, NF, workers, tmpd = arg
    ep = Episode3(mod_name, song); state = {}
    for f in range(k, NF, workers):
        open(os.path.join(tmpd, f'{f:05d}.raw'), 'wb').write(ep.frame(f, state).tobytes())
