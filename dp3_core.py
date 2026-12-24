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
F_SPEED, F_CAP, F_EN, F_SUB, F_TAG, F_TAG2 = font(50), font(74), font(36), font(32), font(40), font(26)
FW, FH = 1080, 1920        # 최종 출력(쇼츠)
SC = 3                     # 장면 확대 배수(정수라 도트가 고르게)
SX = (FW - NW * SC) // 2   # 135
SCENE_Y = 120              # 장면 위 끝(모듈에서 SCENE_Y로 바꿀 수 있음)
TEXT_BOTTOM = 570          # 글자 아래 끝
SAFE_TOP, SAFE_BOTTOM, SAFE_RIGHT = 230, 1440, 950   # 쇼츠 가림: 위 12%, 아래 25%, 오른쪽 12%
TAG_Y = 392                # 이름표 기본 원본 y (최종 약 1296)
PAD = (24, 20, 37)
TX = 515                   # 글자 가운데(오른쪽 버튼 줄 피해 살짝 왼쪽)
SHORTS = os.environ.get('DP_SHORTS', '1') != '0'   # 쇼츠 구성: 첫 화면 큰 훅, 자막이 제일 크게, 끝이 처음으로 이어짐
HOOK_SZ = 58
_FC = {}
def fit(s, size, maxw=920):
    while size > 18:
        f = _FC.get(size) or _FC.setdefault(size, font(size))
        if tw(s, f) <= maxw: return f
        size -= 2
    return _FC.setdefault(size, font(size))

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

def textlayer(items, W=None, H=None):
    """items: [(글, x, y, 글자색, 테두리색, 폰트, 테두리굵기, 가운데)] -> (mask_fill(H,W,3), alpha) 이진."""
    im = Image.new('RGBA', (W or FW, H or FH), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for (s, x, y, fill, stroke, f, sw, center) in items:
        if center:
            w = d.textlength(s, font=f); x = x - w / 2
        if sw:
            d.text((x, y), s, font=f, fill=stroke + (255,), stroke_width=sw, stroke_fill=stroke + (255,))
        d.text((x, y), s, font=f, fill=fill + (255,), stroke_width=1, stroke_fill=fill + (255,))
    a = np.asarray(im).astype(float)
    return a[..., :3], a[..., 3] > 110

FONTDIR = os.path.join(HERE, 'fonts')
_PF = {}
def pfont(size, bold=True):
    """도트 글꼴(Galmuri, OFL). 11의 배수 크기에서 픽셀이 딱 맞음. Galmuri9는 9의 배수."""
    key = (size, bold)
    if key not in _PF:
        if size % 11 == 0: fn = 'Galmuri11-Bold.ttf' if bold else 'Galmuri11.ttf'
        else: fn = 'Galmuri9.ttf'
        _PF[key] = ImageFont.truetype(os.path.join(FONTDIR, fn), size)
    return _PF[key]
def pfit(s, maxw_native=280, big=False):
    for (sz, b) in ([(33, True), (22, True), (18, False)] if big else [(22, True), (18, False), (11, True)]):
        if ImageDraw.Draw(Image.new('L', (1, 1))).textlength(s, font=pfont(sz, b)) <= maxw_native: return (sz, b)
    return (11, True)
def ptextlayer(items, W=None, H=None):
    """도트 글자: 1/3 해상도에 안티앨리어스 없이 그리고 3배로 키움(장면 도트와 같은 칸).
    items: (글, x최종, y최종, 글자색, 테두리색, (크기, 굵게), 테두리 칸, 가운데)"""
    W = W or FW; H = H or FH; w3, h3 = W // SC, H // SC
    im = Image.new('RGBA', (w3, h3), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.fontmode = '1'
    for (st, x, y, fill, stroke, fs, sw, center) in items:
        f = pfont(*fs); x = x / SC; y = y / SC
        if center: x -= d.textlength(st, font=f) / 2
        x = int(round(x)); y = int(round(y))
        # 11px 굵은 글꼴은 숫자 5가 6처럼 보여서, 숫자만 보통 글꼴을 가로로 한 칸 겹쳐 굵게
        runs = [(st, f, 0)]
        if fs == (11, True):
            import re as _re
            runs = [(r, pfont(11, False) if r[0].isdigit() else f, 1 if r[0].isdigit() else 0) for r in _re.findall(r'\d+|\D+', st)]
        def draw_runs(ox, oy, col, strokew, strokec):
            xx = ox
            for (r, ff, fb) in runs:
                for k in range(fb + 1):
                    if strokew: d.text((xx + k, oy), r, font=ff, fill=col, stroke_width=strokew, stroke_fill=strokec)
                    else: d.text((xx + k, oy), r, font=ff, fill=col)
                xx += d.textlength(r, font=ff) + fb
        if sw:
            draw_runs(x + 1, y + 2, (0, 0, 0, 255), sw, (0, 0, 0, 255))   # 그림자
            draw_runs(x, y, stroke + (255,), sw, stroke + (255,))
        draw_runs(x, y, fill + (255,), 0, None)
    a = np.asarray(im).repeat(SC, 0).repeat(SC, 1).astype(float)
    return a[..., :3], a[..., 3] > 110


GLIDE_S = float(os.environ.get('DP_GLIDE', '0.8'))   # 장면 사이 확대 넘어가기 길이(초). 0이면 예전처럼 바로 컷
_BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], float) / 16 + 1 / 32
def _zoom(a, z, cy=0.5, cx=0.5):
    """원본 도트 그림을 가운데 기준 z배 확대(가장 가까운 칸, z>=1)."""
    if z <= 1.0001: return a
    H, W = a.shape[:2]; h, w = H / z, W / z
    y0 = (H - h) * cy; x0 = (W - w) * cx
    ys = np.clip((y0 + (np.arange(H) + 0.5) * h / H).astype(int), 0, H - 1)
    xs = np.clip((x0 + (np.arange(W) + 0.5) * w / W).astype(int), 0, W - 1)
    return a[ys][:, xs]
BEAT_DROP = int(os.environ.get('DP_BEAT_DROP', '2'))   # 박 첫 프레임 장면이 내려앉는 칸 수(2면 박자 강세 더 또렷)
DUST = os.environ.get('DP_DUST', '1') != '0'          # 양옆 여백에 천천히 떠다니는 도트 먼지(느린 곡에서 화면이 멈춰 보이지 않게)
def margin_dust(img, t):
    """장면 양옆 여백(최종 x<135, x>945)에 도트 먼지 40개가 천천히 위로 떠오름. 위치는 시간만으로 정해져 프레임마다 독립."""
    H = img.shape[0]
    for k in range(40):
        side = k % 2; r = (k * 7919) % 1000 / 1000; r2 = (k * 104729) % 1000 / 1000
        x = int(10 + r * 100) if side == 0 else int(FW - 122 + r * 100)
        sp = 50 + 60 * r2                                   # 초당 위로 50~110px
        y = int((H - (t * sp + r2 * H)) % H)
        sz = 9 if k % 3 else 12
        a = 0.45 + 0.35 * (0.5 + 0.5 * math.sin(t * (1.3 + r) + k))
        col = np.array([255, 214, 140], float) if k % 4 == 0 else np.array([140, 170, 255], float)
        y0, y1 = max(0, y), min(H, y + sz)
        img[y0:y1, x:x + sz] = img[y0:y1, x:x + sz] * (1 - a) + col * a
_WMA = {}
def watermark_layer():
    """아주 작고 흐린 '비트 머신' 워터마크(최종 해상도, 아래 왼쪽 x40 y1418, 16px, 불투명도 0.15). 비트 사이언스 공장과 같은 기본값."""
    if 'a' not in _WMA:
        f = ImageFont.truetype('/usr/share/fonts/opentype/unifont/unifont.otf', 16)
        im = Image.new('RGBA', (FW, FH), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.text((41, 1419), '비트 머신', font=f, fill=(10, 6, 24, int(255 * 0.15 * 0.6)))
        d.text((40, 1418), '비트 머신', font=f, fill=(255, 255, 255, int(255 * 0.15)))
        a = np.asarray(im).astype(float); _WMA['a'] = (a[..., :3], a[..., 3:] / 255.0)
    return _WMA['a']
import re as _re0
def new_shot(a, b):
    """구간 a→b가 다른 장면인가: id 끝 숫자만 다르거나 b에 cont=True면 같은 장면."""
    if b.get('cont'): return False
    return _re0.sub(r'\d+$', '', str(a.get('id', ''))) != _re0.sub(r'\d+$', '', str(b.get('id', '')))
def glide_mix(prev, new, p):
    """이전 장면은 점점 확대되며 사라지고, 새 장면은 살짝 확대된 상태에서 제자리로(도트 디더로 섞음)."""
    p = min(1.0, max(0.0, p)); e = p * p * (3 - 2 * p)
    a = _zoom(prev, 1 + 0.9 * e); b = _zoom(new, 1.3 - 0.3 * e)
    H, W = new.shape[:2]
    th = np.tile(_BAYER, (H // 4 + 1, W // 4 + 1))[:H, :W]
    return np.where((th < e)[..., None], b, a)

def tw(s, f):
    return ImageDraw.Draw(Image.new('L', (1, 1))).textlength(s, font=f)

class Episode3(Episode):
    def _scene(self, t, fi, state):
        """시각 t의 장면(원본 270x480)과 문맥. 끝 한 박은 첫 장면으로 이어짐."""
        i, s, u, ph, cyc, mt = self.mech(t)
        loop = False; t_scene = t
        if SHORTS:
            # 끝 한 박은 첫 장면(같은 위상)으로 돌아가 다시 재생될 때 이음새 없이 이어지게
            s0 = self.segs[0]; C = self.cyc_len(s0); L0 = s0['t1'] - s0['t0']
            k = max(1, math.ceil(self.beat / C - 1e-9))
            if t >= self.dur - self.beat:
                if k * C <= L0 and getattr(self.m, 'LOOP_MODE', 'cycle') == 'cycle': tl = s0['t0'] + k * C - (self.dur - t)   # 같은 위상으로 이어짐
                else: tl = s0['t0'] + (self.dur - t)                      # 되감기처럼 첫 장면으로 돌아감
                if tl >= 0:
                    i, s, u, ph, cyc, mt = self.mech(tl); t_scene = tl; loop = True
        # 박자 강세: 박마다 움직임이 '탁' 튀고 박 사이엔 천천히(박 경계 위치는 그대로라 효과음·위상은 안 바뀜)
        if s.get('label') != '실제 속도' and not s.get('no_snap'):
            nb = u / self.beat; k = math.floor(nb + 1e-9); f = nb - k
            wf = 1 - (1 - f) ** SNAP_POW
            t_w = min(s["t1"] - 1e-6, s["t0"] + (k + wf) * self.beat)
            i, s, _, ph, cyc, mt = self.mech(t_w)
        cx = Ctx(); cx.t = t_scene; cx.seg = s; cx.si = i; cx.u = u; cx.ph = ph; cx.cyc = cyc; cx.mt = mt
        cx.beat = self.beat; cx.seg_len = s['t1'] - s['t0']; cx.dt_cyc = (1 / FPS) / self.cyc_len(s)
        cx.state = state; cx.beat_since = (t % self.beat); cx.beat_idx = int(t / self.beat + 1e-6)
        cx.ep = self; cx.tag_xy = None; cx.fi = fi
        nat = quantize(np.clip(np.asarray(self.m.draw3(cx), float), 0, 255).round())
        return nat, cx, s, i, u, loop

    def _glide(self, t):
        """장면이 바뀐 직후면 (이전 장면 시각, 진행 0~1). 참고 릴스처럼 컷 대신 확대하며 넘어가기."""
        G = float(getattr(self.m, 'GLIDE_S', GLIDE_S))
        if G <= 0: return None
        t_loop = self.dur - self.beat
        if SHORTS and t_loop <= t < t_loop + min(G, self.beat * 0.75):
            return (t_loop - 1e-3, (t - t_loop) / min(G, self.beat * 0.75))
        for j in range(1, len(self.segs)):
            if not new_shot(self.segs[j - 1], self.segs[j]): continue   # 같은 장면을 둘로 나눈 구간(sync1→sync2)은 그대로 이어짐
            b = self.segs[j]['t0']; g = min(G, 0.35 * (self.segs[j]['t1'] - b))
            if b <= t < b + g: return (b - 1e-3, (t - b) / g)
        return None

    def frame(self, fi, state):
        t = fi / FPS
        nat, cx, s, i, u, loop = self._scene(t, fi, state)
        gl = self._glide(t)
        if gl:
            nat_prev = self._scene(gl[0], fi, state)[0]
            nat = glide_mix(nat_prev, nat, gl[1])
        # 박 치는 순간 장면이 1칸 툭 내려앉았다 돌아옴(넘어가는 중엔 생략)
        elif cx.beat_since < 1.5 / FPS and BEAT_DROP > 1: nat = np.vstack([nat[:2], nat[:-2]])
        elif cx.beat_since < 2.5 / FPS: nat = np.vstack([nat[:1], nat[:-1]])
        return self.compose(nat, cx, s, i, u, loop)

    def cta_state(self, t):
        """끝 구독·좋아요: 마지막 마디의 앞 3박(끝 1박은 첫 장면으로 이어지는 반복용). (박 번호 0~2, 박 지난 시간)"""
        if not (SHORTS and CTA): return None
        t0 = self.dur - 4 * self.beat; t1 = self.dur - self.beat
        if not (t0 <= t < t1): return None
        k = int((t - t0) / self.beat + 1e-6); return (min(k, 2), (t - t0) - k * self.beat)

    def compose(self, nat, cx, s, i, u, loop):
        """쇼츠 안전 영역 배치(1080x1920). 쇼츠 화면은 위 약 12%, 아래 약 25%, 오른쪽 약 12%를 버튼·제목이 가림.
        장면은 3배 확대(810x1440)로 가운데, 글자는 위 12% 아래부터, 중요한 그림은 원본 y 약 140~400 안."""
        sy = getattr(self.m, 'SCENE_Y', SCENE_Y)
        img = np.empty((FH, FW, 3), float); img[:] = PAD
        cta = self.cta_state(cx.t if not loop else self.dur)
        if cta: nat = cta_draw(nat.copy(), *cta)
        if DUST: margin_dust(img, cx.t)
        img[sy:sy + NH * SC, SX:SX + NW * SC] = nat.repeat(SC, 0).repeat(SC, 1)
        # 위쪽 글자 자리 어둡게(계단식)
        top = TEXT_BOTTOM + 40
        for k in range(0, top, 8):
            a = 0.82 * (1 - k / top) ** 0.8
            img[k:k + 8] *= (1 - a)
        items = []
        caps = [cp for cp in s.get('caps', []) if cp[0] * self.beat <= u]
        SPD = (11, True)
        if SHORTS and i == 0 and caps:
            cp = caps[-1]; age = u - cp[0] * self.beat if not loop else 1.0
            pop = SC * (2 if age < 0.05 else 1 if age < 0.12 else 0)
            if not getattr(self.m, 'HIDE_CORE_SPEED', False): items.append((self.speed_label(s), TX, 236, (255, 176, 64), (24, 10, 0), SPD, 1, True))
            items.append((cp[1], TX, 300 - pop, (255, 255, 255), (6, 8, 16), pfit(cp[1], 290, True), 2, True))
            items.append((cp[2], TX, 420 - pop, (255, 216, 74), (40, 16, 0), pfit(cp[2], 290, True), 2, True))
            items.append((cp[3], TX, 546, (190, 198, 226), (6, 8, 16), (11, False), 1, True))
        else:
            if not getattr(self.m, 'HIDE_CORE_SPEED', False): items.append((self.speed_label(s), TX, 236, (255, 176, 64), (24, 10, 0), SPD, 1, True))
            if s.get('sub'): items.append((s["sub"], TX, 282, (160, 168, 200), (8, 10, 20), (11, False), 1, True))
            if caps:
                cp = caps[-1]; age = u - cp[0] * self.beat
                pop = SC * (2 if age < 0.05 else 1 if age < 0.12 else 0)
                items.append((cp[1], TX, 336 - pop, (255, 255, 255), (6, 8, 16), pfit(cp[1], 285), 2, True))
                items.append((cp[2], TX, 420 - pop, (255, 216, 74), (40, 16, 0), pfit(cp[2], 285), 2, True))
                items.append((cp[3], TX, 510, (190, 198, 226), (6, 8, 16), (11, False), 1, True))
        if cta: items += cta_text(sy, *cta, nxt=getattr(self.m, 'NEXT_TEXT', None))
        fill, m = ptextlayer(items)
        if getattr(self.m, 'TEXT_PLATE', False):   # 제목 뒤 그림이 비치면 글자 둘레를 어둡게 받쳐 읽히게
            hb = TEXT_BOTTOM + 40; mm = m[:hb].copy(); r = 14
            for ax in (0, 1):
                acc = mm.copy()
                for k in range(1, r + 1, 2):
                    acc |= np.roll(mm, k, ax) | np.roll(mm, -k, ax)
                mm = acc
            img[:hb][mm] *= 0.22
        img[m] = fill[m]
        # 단계 이름표(원본 좌표 tag_xy → 3배)
        for (b0, b1, tg, col) in s.get('tags', []):
            if b0 * self.beat <= u < b1 * self.beat:
                age = u - b0 * self.beat
                nx, ny = cx.tag_xy if cx.tag_xy else (NW // 2, TAG_Y)
                tx, ty = SX + int(nx * SC), sy + int(ny * SC)
                kor = tg; en = None
                if '|' in tg: kor, en = tg.split('|')
                wdt = int(max(tw(kor, pfont(11, True)), tw(en, pfont(11, False)) if en else 0)) * SC + 36
                hgt = 56 if not en else 86
                x0 = tx - wdt // 2 if (cx.tag_xy is None or cx.tag_xy[0] > 60) else tx
                x0 += int(max(0, 1 - age / 0.12) * -60)
                x0 = max(SX + 6, min(SX + NW * SC - wdt - 6, x0)); y0 = max(TEXT_BOTTOM + 16, min(ty, SAFE_BOTTOM - hgt - 8))
                colv = np.array(col, float)
                img[y0 - 5:y0 + hgt + 5, x0 - 5:x0 + wdt + 5] = (8, 8, 14)
                img[y0:y0 + hgt, x0:x0 + wdt] = colv
                img[y0:y0 + 5, x0:x0 + wdt] = np.minimum(255, colv * 1.35 + 30)
                img[y0 + hgt - 5:y0 + hgt, x0:x0 + wdt] = colv * 0.6
                its = [(kor, x0 + wdt / 2, y0 + 9, (255, 255, 255), (0, 0, 0), (11, True), 0, True)]
                if en: its.append((en, x0 + wdt / 2, y0 + 48, (255, 255, 255), (0, 0, 0), (11, False), 0, True))
                f2, m2 = ptextlayer(its); img[m2] = f2[m2]
        if cx.fi > 0:
            fg = float(getattr(self.m, 'BEAT_FLASH', 1.0)); ex = math.exp(-cx.beat_since / 0.07)   # 박 번쩍임(모듈에서 세기 조절)
            img = img * (1 + 0.10 * fg * ex) + ex * 14 * fg
        if getattr(self.m, 'WATERMARK', False):
            wc, wa = watermark_layer(); img = img * (1 - wa) + wc * wa
        return np.clip(img, 0, 255).astype(np.uint8)

def render(mod_name, song, out, frames=None, workers=4):
    ep = Episode3(mod_name, song); NF = int(ep.dur * FPS)
    if frames:
        state = {}
        for f in frames:
            im = ep.frame(f, state)
            Image.fromarray(im).save(out.replace('.png', f'_{f}.png'))
            if os.environ.get('DP_MASK'): shorts_mask(im).save(out.replace('.png', f'_{f}_mask.png'))
        return
    a = ep.music(); wav = out + '.wav'; chip.save_wav(wav, a)
    # 병렬: 프레임을 조각으로 나눠 미리 그려 raw로 저장
    import multiprocessing as mp
    import tempfile; tmpd = tempfile.mkdtemp(prefix='dp3_')
    chunks = [(mod_name, song, k, NF, workers, tmpd) for k in range(workers)]
    with mp.get_context('fork').Pool(workers) as pool: pool.map(_work, chunks)
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{FW}x{FH}', '-r', str(FPS), '-i', '-',
                          '-i', wav, '-c:v', 'libx264', '-preset', 'medium', '-crf', '16',
                          '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for f in range(NF):
        fn = os.path.join(tmpd, f'{f:05d}.png'); p.stdin.write(np.asarray(Image.open(fn).convert('RGB')).tobytes()); os.remove(fn)
    p.stdin.close(); p.wait(); os.remove(wav); os.rmdir(tmpd)
    print('done', out, NF, 'events', len(ep.events()))

def _work(arg):
    mod_name, song, k, NF, workers, tmpd = arg
    ep = Episode3(mod_name, song); state = {}
    for f in range(k, NF, workers):
        Image.fromarray(ep.frame(f, state)).save(os.path.join(tmpd, f'{f:05d}.png'), compress_level=1)


def shorts_mask(im):
    """확인용: 쇼츠 화면에서 가려지는 곳(위 12%, 아래 25%, 오른쪽 12%)을 빨갛게 겹침."""
    a = np.asarray(im).astype(float).copy(); H, W = a.shape[:2]
    for (y0, y1, x0, x1) in [(0, int(H * .12), 0, W), (int(H * .75), H, 0, W), (int(H * .12), int(H * .75), int(W * .88), W)]:
        a[y0:y1, x0:x1] = a[y0:y1, x0:x1] * 0.45 + np.array([200, 30, 40]) * 0.55
    return Image.fromarray(a.astype(np.uint8))


# ---------- 끝 구독·좋아요(비트 머신) ----------
CTA = os.environ.get('DP_CTA', '1') != '0'
CTA_NAME = '비트 머신'
THUMB = ["....##...", "...###...", "...##....", "######...", "#######..", "#######..", "######...", "#####...."]
BELL = ["....#....", "...###...", "..#####..", "..#####..", "..#####..", ".#######.", "#########", "....#...."]
HAND = ["..#.....", "..#.....", "..#####.", "#.######", "########", ".#######", "..#####.", "...###.."]
CP = dict(x0=22, x1=248, y0=292, y1=400)   # 원본 좌표 판(최종 y 약 996~1320)
B_LIKE = (30, 136, 350, 388); B_SUB = (142, 244, 350, 388)
def _bmp(a, rows, x, y, col, sc=1):
    for j, r in enumerate(rows):
        for i, ch in enumerate(r):
            if ch == '#': a[y + j * sc:y + (j + 1) * sc, x + i * sc:x + (i + 1) * sc] = col
def _btn(a, b, face, rim, press):
    x0, x1, y0, y1 = b; d = 2 if press else 0
    a[y0 + 3:y1 + 3, x0 + 3:x1 + 3] = (8, 6, 14)              # 그림자
    a[y0 + d - 1:y1 + d + 1, x0 - 1:x1 + 1] = (8, 6, 14)      # 테두리
    a[y0 + d:y1 + d, x0:x1] = face
    a[y0 + d:y0 + d + 2, x0:x1] = np.minimum(255, np.array(face) * 1.3 + 30)
    a[y1 + d - 3:y1 + d, x0:x1] = np.array(face) * 0.6
def cta_draw(a, k, age):
    rise = int(max(0, 1 - age / 0.12) * 10) if k == 0 else 0
    x0, x1, y0, y1 = CP['x0'], CP['x1'], CP['y0'] + rise, CP['y1'] + rise
    a[y0 - 2:y1 + 2, x0 - 2:x1 + 2] = (8, 6, 14); a[y0:y1, x0:x1] = (30, 24, 52); a[y0:y0 + 2, x0:x1] = (90, 80, 140)
    liked = k >= 1; subbed = k >= 2
    pl = (k == 1 and age < 0.12); ps = (k == 2 and age < 0.12)
    _btn(a, (B_LIKE[0], B_LIKE[1], B_LIKE[2] + rise, B_LIKE[3] + rise), (255, 216, 74) if liked else (220, 226, 240), None, pl)
    _btn(a, (B_SUB[0], B_SUB[1], B_SUB[2] + rise, B_SUB[3] + rise), (90, 96, 120) if subbed else (228, 59, 68), None, ps)
    _bmp(a, THUMB, B_LIKE[0] + 6, B_LIKE[2] + rise + 11 + (2 if pl else 0), (24, 20, 37) if not liked else (60, 30, 0), 2)
    bell_dx = int(round(2 * math.sin(age * 40))) if subbed and age < 0.4 else 0
    _bmp(a, BELL, B_SUB[0] + 6 + bell_dx, B_SUB[2] + rise + 11 + (2 if ps else 0), (255, 255, 255), 2)
    # 손가락 커서: 박마다 버튼을 '딸깍'
    if k >= 1:
        bx = B_LIKE if k == 1 else B_SUB
        tx, ty = (bx[0] + bx[1]) // 2 + 14, bx[3] + rise - 6
        lift = 0 if age < 0.12 else int(min(8, (age - 0.12) * 40))
        _bmp(a, HAND, tx, ty + lift, (255, 255, 255), 2)
        if age < 0.2:   # 노란 별
            r = int(4 + age * 60); cxs, cys = (bx[0] + bx[1]) // 2, (bx[2] + bx[3]) // 2 + rise
            for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)]:
                q = r if dx == 0 or dy == 0 else int(r * 0.7)
                yy, xx = cys + dy * q, cxs + dx * q
                if 0 <= yy < a.shape[0] - 2 and 0 <= xx < a.shape[1] - 2: a[yy:yy + 2, xx:xx + 2] = (254, 231, 97)
    return a
def _fit_next(nxt, maxw=212):
    """끝 판 둘째 줄: 판 너비(원본 약 212칸)를 넘으면 '다음 원리:'를 떼고, 그래도 넘으면 기본 문구."""
    if not nxt: return '매일 원리 하나씩!'
    m = lambda t: ImageDraw.Draw(Image.new('L', (1, 1))).textlength(t, font=pfont(11, True))
    if m(nxt) <= maxw: return nxt
    short = nxt.split(':', 1)[-1].strip()
    if m(short) <= maxw: return short
    return '매일 원리 하나씩!'
def cta_text(sy, k, age, nxt=None):
    rise = int(max(0, 1 - age / 0.12) * 10) if k == 0 else 0
    Y = lambda ny: sy + (ny + rise) * SC
    out = [(CTA_NAME + ' 구독하고', SX + (CP['x0'] + CP['x1']) * SC // 2, Y(CP['y0'] + 6), (255, 216, 74), (40, 16, 0), (22, True), 1, True),
           (_fit_next(nxt), SX + (CP['x0'] + CP['x1']) * SC // 2, Y(CP['y0'] + 32), (255, 255, 255), (6, 8, 16), (11, True), 1, True)]
    lx = SX + (B_LIKE[0] + 29) * SC; sx_ = SX + (B_SUB[0] + 29) * SC
    out.append(('좋아요', lx, Y(B_LIKE[2] + 10) + (6 if k == 1 and age < .12 else 0), (24, 20, 37) if k < 1 else (60, 30, 0), (0, 0, 0), (22, True), 0, False))
    out.append(('구독중' if k >= 2 else '구독', sx_, Y(B_SUB[2] + 10) + (6 if k == 2 and age < .12 else 0), (255, 255, 255), (0, 0, 0), (22, True), 0, False))
    return out
