"""만약에(What If) 공장 공통 엔진. 편 하나 = episodes/epNN_*.py 모듈 하나.
틀(32.6초, 120bpm 16마디): 0~4초 훅 · 4~29초 내용 장면 · 18~20.5초 가운데 구독 알약 · 29~31.4초 다음 편+구독 · 31.4초~끝 훅으로 돌아와 반복 이음새.
그림 180x320(x3) + 도트 글자층 270x480(x2) -> 540x960 -> 1080x1920. 언어: 'en'(Bit science), 'ko'(비트 머신).

편 모듈이 정하는 것:
  N (편 번호), TX = {'en': {...}, 'ko': {...}}  필수 키: h1, h2(훅 두 줄, 2배 크기 16칸/한글 8자 이내), b1, b2(훅 아래 숫자 두 줄), next(다음 편 제목, 2배 16칸 이내)
  선택 키: note(맨 아래 작은 회색 줄)
  hook_art(ctx)                 훅·반복 장면 그림 (ctx.th = 이어지는 시간)
  SCENES = [(시작, 끝, 함수)]   4~29초를 빈틈없이 채움. 함수(ctx): 그림은 ctx.img, 글자는 ctx.text(...)
  SFX = [(초, 종류, 세기)]      종류: boom whoosh beep ding splash zap rumble tick rise
  FACTS = {...}                 계산한 숫자(교차 점검용), CHECKS = ['계산 문장', ...]
  META = {'en': meta.py spec, 'ko': meta.py spec}
글자 폭: 1배 줄 = 영문 33자/한글 16자, 2배 = 영문 16자/한글 8자, 3배 = 영문 11자/한글 5자 안.
"""
import numpy as np, subprocess, sys, math, os, json, importlib, types
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import chip
import render_whatif as rw
from render_whatif import (W, H, FPS, TW, TH, BPM, BEAT, BAR, BARS, c, ramp, put, globe, space_bg, draw_person, draw_car, city,
                           OCEAN, LANDR, DES, ICER, SEABED, NIGHT, HOT, THR, XX, YY, UNI, kick_pulse, pop_y, fmt, ttext)
MPH = 1 / 1.609344
LANG = os.environ.get('WF_LANG', 'en')
T_HOOK, T_CTA, T_LOOP = 4.0, 29.0, 31.4
GREY, WHITE, GOLD, RED, CYAN, LIME, ORANGE = (150, 160, 230), (255, 255, 255), (255, 216, 90), (255, 90, 90), (127, 232, 255), (184, 255, 60), (255, 160, 80)

# ---------- 그림 도구 ----------
def disc(img, cx, cy, R, rmp, light=(-0.6, -0.5)):
    """명암 있는 공(달·행성·소행성)."""
    R = max(1.0, R)
    for yy in range(int(-R) - 1, int(R) + 2):
        for xx in range(int(-R) - 1, int(R) + 2):
            d = math.hypot(xx, yy)
            if d <= R:
                z = math.sqrt(max(0, 1 - (d / R) ** 2))
                sh = max(0, (xx / R) * light[0] + (yy / R) * light[1] + z * 0.6)
                k = min(len(rmp) - 1, int(sh * (len(rmp) - 0.2) + THR[int(cy + yy) % H, int(cx + xx) % W] * 0.9))
                put(img, cx + xx, cy + yy, rmp[k])

MOONR = ramp('2a2a30', '5a5860', '8a8890', 'b8b6bc', 'e8e6ea')
SUNR = ramp('7a1a00', 'd04a00', 'ff8a10', 'ffc840', 'fff4b0')
ROCKR = ramp('2a2018', '5a4430', '8a6a48', 'b89470', 'dcc0a0')
def moon(img, cx, cy, R, seed=1):
    disc(img, cx, cy, R, MOONR)
    r = np.random.default_rng(seed)
    for _ in range(int(R * 1.2)):
        a, d = r.random() * 6.28, r.random() * R * 0.75; cr = 1 + int(r.random() * R / 5)
        for yy in range(-cr, cr + 1):
            for xx in range(-cr, cr + 1):
                if xx * xx + yy * yy <= cr * cr:
                    x, y = int(cx + d * math.cos(a) + xx), int(cy + d * math.sin(a) + yy)
                    if 0 <= x < W and 0 <= y < H and math.hypot(x - cx, y - cy) < R: img[y, x] = img[y, x] * 0.8

def sun(img, cx, cy, R, t=0.0):
    for yy in range(int(-R * 1.4), int(R * 1.4) + 1):
        for xx in range(int(-R * 1.4), int(R * 1.4) + 1):
            d = math.hypot(xx, yy); edge = R + 1.5 * math.sin(t * 6 + math.atan2(yy, xx) * 7)
            if d < edge:
                k = min(4, int((R - d) / max(1, R / 4.6) + THR[int(cy + yy) % H, int(cx + xx) % W]))
                put(img, cx + xx, cy + yy, SUNR[max(0, k)])
            elif d < edge + R * 0.25 and THR[int(cy + yy) % H, int(cx + xx) % W] > (d - edge) / (R * 0.25):
                put(img, cx + xx, cy + yy, SUNR[1] * 0.6 + img[int(cy + yy) % H, int(cx + xx) % W] * 0.4 if 0 <= cy + yy < H and 0 <= cx + xx < W else SUNR[1])

def asteroid(img, cx, cy, R, rot=0.0, seed=2):
    r = np.random.default_rng(seed); bumps = r.random(12) * 0.35 + 0.8
    for yy in range(int(-R * 1.3), int(R * 1.3) + 1):
        for xx in range(int(-R * 1.3), int(R * 1.3) + 1):
            a = (math.atan2(yy, xx) + rot) % (2 * math.pi); k = a / (2 * math.pi) * 12
            rr = R * (bumps[int(k) % 12] * (1 - k % 1) + bumps[(int(k) + 1) % 12] * (k % 1))
            d = math.hypot(xx, yy)
            if d <= rr:
                z = math.sqrt(max(0, 1 - (d / rr) ** 2)); sh = max(0, -xx / rr * 0.6 - yy / rr * 0.5 + z * 0.6)
                put(img, cx + xx, cy + yy, ROCKR[min(4, int(sh * 4.6 + THR[int(cy + yy) % H, int(cx + xx) % W] * 0.9))])

def rocket(img, cx, cy, s=1.0, flame=0.0, ang=0.0):
    body = [(0, -10), (1, -9), (-1, -9)] + [(dx, dy) for dy in range(-8, 4) for dx in range(-2, 3)]
    fins = [(-3, 2), (-3, 3), (3, 2), (3, 3), (-4, 3), (4, 3)]
    ca, sa = math.cos(ang), math.sin(ang)
    def P(dx, dy, col):
        put(img, cx + (dx * ca - dy * sa) * s, cy + (dx * sa + dy * ca) * s, col)
    for (dx, dy) in body: P(dx, dy, c('e8ecf4') if dx < 1 else c('a8b0c0'))
    P(0, -5, c('4ab0ff')); P(0, -4, c('2a70c0'))
    for (dx, dy) in fins: P(dx, dy, c('ff5a5a'))
    for k in range(int(4 + flame * 8)):
        for dx in (-1, 0, 1):
            P(dx, 4 + k, c('ffd040') if k < 3 else c('ff7a20'))

def arrow(img, x0, y0, x1, y1, col, head=3):
    n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    for i in range(n):
        u = i / max(1, n - 1); put(img, x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, col)
    a = math.atan2(y1 - y0, x1 - x0)
    for s in (-1, 1):
        for k in range(head + 1):
            put(img, x1 - k * math.cos(a + s * 0.6), y1 - k * math.sin(a + s * 0.6), col)

def rect(img, x0, y0, x1, y1, col):
    x0, x1 = int(max(0, x0)), int(min(W, x1)); y0, y1 = int(max(0, y0)), int(min(H, y1))
    if x0 < x1 and y0 < y1: img[y0:y1, x0:x1] = col

def ease(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
def eob(u): u = max(0.0, min(1.0, u)); return 1 - (1 - u) ** 3
def flash(img, a, col=None):
    col = c('ffffff') if col is None else col; img[:] = img * (1 - a) + col * a

def bars(ctx, items, top=96, gap=44, maxv=None, step=0.8):
    """막대 비교: items=[(글자, 값, 색rgb)]. 값 비율로 막대가 박자마다 자람."""
    img, u = ctx.img, ctx.u
    maxv = maxv or max(v for _, v, _ in items)
    for i, (lb, v, col) in enumerate(items):
        ap = u - i * BEAT * step
        if ap < 0: continue
        g = eob(ap / 0.26); bw = int(150 * v / maxv * g); y = top + i * gap
        cc = np.array(col, float)
        rect(img, 14, y, 14 + max(1, bw), y + 12, cc); rect(img, 14, y + 10, 14 + max(1, bw), y + 12, cc * 0.6)
        if 0 < ap < 0.5: rect(img, 12 + bw, y - 2, 14 + bw, y + 14, c('ffffff'))
        ctx.text(lb, (y * 1.5) - 22, col, center=False, x=21)

# ---------- 장면 문맥 ----------
class Ctx(types.SimpleNamespace):
    def text(self, s, y, col=WHITE, scale=1, center=True, x=None):
        ttext(self.lay, s, y, col, center=center, x=x, scale=scale)
    def tx(self, k, **kw):
        s = self.TX[k]; return s.format(**kw) if kw else s
    def spd(self, kmh):
        return f'{fmt(kmh * MPH)} mph' if self.L == 'en' else f'{fmt(kmh)} km/h'
    def dist(self, km):
        return f'{fmt(km * MPH)} miles' if self.L == 'en' else f'{fmt(km)} km'

EP = None; AUDIO_EV = None; DUR = None

def _hook_texts(ctx, th):
    L = ctx.L
    top = f'BIT SCIENCE · WHAT IF #{EP.N}' if L == 'en' else f'만약에 #{EP.N}'
    ctx.text(top, 30, GREY)
    ctx.text(ctx.TX['h1'], 52, WHITE, 2); ctx.text(ctx.TX['h2'], 90, GOLD, 2)
    ctx.text(ctx.TX['b1'], 400); ctx.text(ctx.TX['b2'], 420, RED)
    if ctx.TX.get('note'): ctx.text(ctx.TX['note'], 456, (110, 110, 150))

WM_TEXT = {'en': 'Bit science', 'ko': '비트 머신'}
# 공장 기본 워터마크(12-23 민님 "엄청 작게 … 있는 듯 없는 듯"): 최종 1080x1920에 원래 크기 도트 글자(16px), 아주 흐리게.
WM_FX, WM_FY, WM_ALPHA = 40, 1418, 0.15   # 아래쪽 왼쪽(쇼츠 오른쪽 버튼·맨 아래 제목 줄 피함)
_WM = {}

def watermark(lay, lang):
    """예전 호출 자리(글자층). 이제 워터마크는 ffmpeg에서 최종 해상도로 얹으므로 여기선 아무것도 안 함."""
    return None

def wm_png(lang):
    """최종 해상도(1080x1920) 투명 PNG에 아주 작고 흐린 워터마크를 그려 경로를 돌려준다."""
    if lang not in _WM:
        t = WM_TEXT.get(lang, WM_TEXT['en'])
        f = ImageFont.truetype('/usr/share/fonts/opentype/unifont/unifont.otf', 16)
        im = Image.new('RGBA', (1080, 1920), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.text((WM_FX + 1, WM_FY + 1), t, font=f, fill=(10, 6, 24, int(255 * WM_ALPHA * 0.6)))
        d.text((WM_FX, WM_FY), t, font=f, fill=(255, 255, 255, int(255 * WM_ALPHA)))
        path = os.path.join('/tmp', f'whatif_wm_{lang}.png'); im.save(path); _WM[lang] = path
    return _WM[lang]

def ff_video(lang):
    """ffmpeg 입력/필터: 540x960 원본(0번)을 2배로 키운 뒤 워터마크 PNG(2번)를 얹는다. 오디오는 1번."""
    return (['-i', wm_png(lang)],
            ['-filter_complex', '[0:v]scale=1080:1920:flags=neighbor[v];[v][2:v]overlay=0:0:format=auto[o]', '-map', '[o]', '-map', '1:a'])


# ---------- STYLE v2 (12-23, growth/rules.json common.ref_reel_infocard) — #31부터 ----------
# 편 모듈에 STYLE = 'v2' 를 넣으면 frame_v2 가 쓰인다. 1~30편은 그대로.
# 모듈이 더 정하는 것:
#   TX[lang]: t1 (위 작은 제목 줄, 1배 33칸/한글 16자), t2 (큰 숫자 줄, 2배 16칸/한글 8자, '{n}' 자리에 카운트업 숫자),
#             next (다음 편 짧은 제목, 2배 16칸)
#   HOOK_NUM = {'en': (값, 소수자리), 'ko': (값, 소수자리)}   첫 1.6초 0 → 값 카운트업
#   CAPS = {'en': [(시작, 끝, '문장'), ...], 'ko': [...]}     0.2~28.6초. 엔진이 2~4단어 덩어리로 잘라 차례로 보여 줌.
#          숫자 낀 낱말은 주황 덩어리로 따로. 한국어판은 아래에 같은 시각의 영어 덩어리를 작게.
#   그림 핵심은 그림 y 80~179 (글자층 y 120~269). 그림 y 208 아래는 엔진이 어둡게 눌러 비워 둠(배경 움직임만 은은히).
#   장면 안 글자(ctx.text)는 글자층 y 120~262 안에만. 위 제목·자막 자리는 엔진이 씀.
NAVY = (14, 16, 44); V2_ORANGE = (255, 138, 42); V2_YELLOW = (255, 216, 90)
T_PILL = 28.6
CAP_Y = 266; SUB_Y = 302; TITLE_Y1 = 62; TITLE_Y2 = 80; BRAND_Y = 44
_CAPC = {}
UNITS = {'mi', 'miles', 'mile', 'ft', 'feet', 'foot', 'km', 'm', 'mph', 'km/h', 'x', '%', 'tons', 'tonnes', 'years', 'year', 'days', 'day', 'hours', 'hour',
         'minutes', 'minute', 'min', 'seconds', 'second', 's', '°f', '°c', 'billion', 'million', 'trillion', 'quadrillion', 'times', 'lbs', 'pounds', 'kg',
         'g', 'atm', 'bar', 'psi', 'inches', 'in', 'yards', 'light-years', 'ly', 'mb', 'kb', 'wide', 'tall', 'deep', 'thick', 'high', 'long', 'up', 'away', 'old'}

def _cap_w(s, scale=2):
    return UNI.getlength(s) * scale

def cap_chunks(lang):
    """CAPS[lang] → [(t0, t1, text, is_num)]. 2~4단어, 2배 글씨로 한 줄(약 256px) 안."""
    if lang in _CAPC: return _CAPC[lang]
    out = []
    for (a, b, line) in getattr(EP, 'CAPS', {}).get(lang, []):
        toks = line.split(); groups = []; cur = []
        i = 0
        while i < len(toks):
            tk = toks[i]
            if any(ch.isdigit() for ch in tk):
                num = [tk]
                if i + 1 < len(toks) and toks[i + 1].lower().strip('.,!?') in UNITS and _cap_w(' '.join(num + [toks[i + 1]])) <= 256:
                    num.append(toks[i + 1]); i += 1
                if len(cur) == 1 and len(cur[0]) <= 3 and _cap_w(' '.join(cur + num)) <= 256:
                    num = cur + num; cur = []
                if cur: groups.append((cur, False)); cur = []
                groups.append((num, True)); i += 1; continue
            if cur and (len(cur) >= (4 if lang == 'en' else 3) or _cap_w(' '.join(cur + [tk])) > 256):
                groups.append((cur, False)); cur = []
            cur.append(tk); i += 1
        if cur: groups.append((cur, False))
        # 짧은 꼬리 한 낱말은 앞에 붙이기
        if len(groups) > 1 and len(groups[-1][0]) == 1 and not groups[-1][1] and _cap_w(' '.join(groups[-2][0] + groups[-1][0])) <= 256:
            g = groups.pop(); groups[-1] = (groups[-1][0] + g[0], groups[-1][1])
        wts = [len(' '.join(g)) + 6 for g, _ in groups]; tot = sum(wts); t = a
        for (g, isn), w in zip(groups, wts):
            d = (b - a) * w / tot; out.append((t, t + d, ' '.join(g), isn)); t += d
    _CAPC[lang] = out
    return out

def cap_at(lang, t):
    for (a, b, s, isn) in cap_chunks(lang):
        if a <= t < b: return a, b, s, isn
    return None

def _v2_title(ctx, t, th):
    L = ctx.L; lay = ctx.lay
    ctx.text(f'BIT SCIENCE · WHAT IF #{EP.N}' if L == 'en' else f'만약에 #{EP.N}', BRAND_Y, (140, 146, 200))
    t1, t2 = ctx.TX['t1'], ctx.TX['t2']
    if '{n}' in t2:
        v, dec = EP.HOOK_NUM[L]
        if th is not None and 0 <= th < 1.6: k = eob(th / 1.6)
        elif th is not None and th < 0: k = 1 - ease((th + 1.2) / 1.0)      # 반복 이음새: 끝에서 0으로 감겨 처음 카운트업과 이어짐
        else: k = 1.0
        n = v * k
        t2 = t2.replace('{n}', f'{n:,.{dec}f}')
    d = ImageDraw.Draw(lay)
    d.rectangle([0, TITLE_Y1 - 6, TW, TITLE_Y2 + 38], fill=NAVY + (150,))
    ctx.text(t1, TITLE_Y1, WHITE)
    ctx.text(t2, TITLE_Y2, V2_ORANGE, 2)

def _v2_caption(ctx, t):
    c0 = cap_at(ctx.L, t)
    if not c0: return
    a, b, s, isn = c0
    sc = 2 if _cap_w(s) <= 256 else 1
    w = _cap_w(s, sc); pop = 2 if t - a < 0.07 else 0
    d = ImageDraw.Draw(ctx.lay); bh = 16 * sc + 6
    x0 = (TW - w) / 2 - 7; y0 = CAP_Y - 3 + (0 if sc == 2 else 8) - pop
    d.rounded_rectangle([x0, y0, x0 + w + 14, y0 + bh], radius=6, fill=(8, 8, 26, 200))
    ctx.text(s, y0 + 2, V2_ORANGE if isn else WHITE, sc)
    if ctx.L != 'en':
        e = cap_at('en', t)
        if e and UNI.getlength(e[2]) <= 262:
            ctx.text(e[2], SUB_Y, (190, 196, 230))

def _v2_end(ctx, t):
    L = ctx.L; u = t - T_PILL; d = ImageDraw.Draw(ctx.lay)
    a = min(1, u / 0.25); kp = ctx.kp
    s = 'Subscribe + Comment' if L == 'en' else '구독 + 댓글'
    w = UNI.getlength(s) * 1 + 34; bs = 1 + 0.06 * kp
    bw, bh = w * bs, 26 * bs; bx = (TW - bw) / 2; by = 214 - (bh - 26) / 2 + (1 - a) * 10
    d.rounded_rectangle([bx, by, bx + bw, by + bh], radius=13, fill=V2_ORANGE + (int(255 * a),), outline=(10, 6, 24, int(255 * a)), width=2)
    if a > 0.5: ctx.text(s, by + bh / 2 - 8, WHITE)
    if u > 0.3:
        ctx.text('Comment NEXT · sources pinned' if L == 'en' else "댓글에 '다음' · 출처는 고정 댓글", 246, V2_YELLOW)

def _zoom(arr, z, cx=None, cy=None):
    if z <= 1.0001: return arr
    h, w = arr.shape[:2]; cx = w / 2 if cx is None else cx; cy = h / 2 if cy is None else cy
    ys = np.clip(((np.arange(h) - cy) / z + cy).astype(int), 0, h - 1); xs = np.clip(((np.arange(w) - cx) / z + cx).astype(int), 0, w - 1)
    return arr[ys][:, xs]

def frame_v2(fi):
    t = fi / FPS
    kp = kick_pulse(t, AUDIO_EV['kick'])
    img = np.zeros((H, W, 3)); img[:] = NAVY
    lay = Image.new('RGBA', (TW, TH), (0, 0, 0, 0))
    ctx = Ctx(t=t, kp=kp, img=img, lay=lay, TX=EP.TX[LANG], L=LANG, u=0.0, dur=0.0, th=t)
    su = None; th = None
    if t < T_HOOK or t >= T_LOOP:
        th = t if t < T_HOOK else t - DUR; ctx.th = th; ctx.u = th; ctx.mode = 'hook'
        EP.hook_art(ctx)
        if t < T_HOOK: su = t + 9
        if t >= T_LOOP: su = t - T_LOOP
    elif t < T_CTA:
        for (a, b, fn) in EP.SCENES:
            if a <= t < b:
                ctx.u, ctx.dur = t - a, b - a; ctx.mode = 'scene'; fn(ctx); su = t - a; break
    else:
        u = t - T_CTA; ctx.u = u; ctx.mode = 'cta'; ctx.th = t - DUR; su = u
        (getattr(EP, 'cta_art', None) or EP.hook_art)(ctx)
    # 아래 35% 눌러 비우기(그림 y 208 아래), 위 제목 자리 살짝 어둡게
    ramp_rows = np.clip((np.arange(H) - 200) / 14.0, 0, 1)[:, None, None]
    img[:] = img * (1 - 0.72 * ramp_rows) + np.array(NAVY) * 0.72 * ramp_rows
    # 장면 바뀜: 0.28초 페이드 + 살짝 커지기
    z = 1.0
    if su is not None and su < 0.28:
        e = ease(su / 0.28); z = 1 + 0.06 * (1 - e)
        img[:] = img * (0.35 + 0.65 * e) + np.array(NAVY) * (0.65 * (1 - e))
    if t >= T_CTA:
        ctx.text(f'Next: WHAT IF #{EP.N + 1}' if LANG == 'en' else f'다음 만약에 #{EP.N + 1}', BRAND_Y, (140, 146, 200))
        d = ImageDraw.Draw(lay); d.rectangle([0, TITLE_Y1 - 6, TW, TITLE_Y2 + 38], fill=NAVY + (150,))
        ctx.text(ctx.TX['next'], TITLE_Y2 - 8, V2_ORANGE, 2)
    else:
        _v2_title(ctx, t, th if t < T_HOOK or t >= T_LOOP else None)
        if t < T_PILL: _v2_caption(ctx, t)
    if T_PILL <= t < T_LOOP: _v2_end(ctx, t)
    a = np.clip(img, 0, 255).astype(np.uint8)
    art = Image.fromarray(a).resize((540, 960), Image.NEAREST)
    if z > 1.0001: art = Image.fromarray(_zoom(np.array(art), z, 270, 300))
    art = art.convert('RGBA')
    art.alpha_composite(lay.resize((540, 960), Image.NEAREST))
    return np.array(art.convert('RGB'))

def timeline_v2(lang):
    cuts = [T_HOOK] + [a for (a, b, fn) in EP.SCENES[1:]] + [T_CTA]
    return {'spans': [[round(a, 3), round(b, 3), s] for (a, b, s, _) in cap_chunks(lang)], 'cuts': cuts}

def lint_v2(lang):
    """자막 덩어리가 너무 빠르거나(0.3초 미만) 길면(1.2초 초과) 알려 줌."""
    bad = []
    for (a, b, s, isn) in cap_chunks(lang):
        if b - a < 0.3 or b - a > 1.6: bad.append((round(a, 2), round(b - a, 2), s))
    tw = [k for k in ('t1',) if UNI.getlength(EP.TX[lang][k]) > 262] + [k for k in ('t2', 'next') if UNI.getlength(EP.TX[lang][k].replace('{n}', '0' * 6)) * 2 > 262]
    return {'chunks': len(cap_chunks(lang)), 'bad_chunks': bad, 'too_wide': tw}

def frame(fi):
    if getattr(EP, 'STYLE', '') == 'v2': return frame_v2(fi)
    t = fi / FPS
    kp = kick_pulse(t, AUDIO_EV['kick'])
    img = np.zeros((H, W, 3)); lay = Image.new('RGBA', (TW, TH), (0, 0, 0, 0))
    ctx = Ctx(t=t, kp=kp, img=img, lay=lay, TX=EP.TX[LANG], L=LANG, u=0.0, dur=0.0, th=t)
    if t < T_HOOK or t >= T_LOOP:
        ctx.th = t if t < T_HOOK else t - DUR; ctx.u = ctx.th; ctx.mode = 'hook'
        EP.hook_art(ctx); _hook_texts(ctx, ctx.th)
    elif t < T_CTA:
        for (a, b, fn) in EP.SCENES:
            if a <= t < b:
                ctx.u, ctx.dur = t - a, b - a; ctx.mode = 'scene'; fn(ctx); break
    else:
        u = t - T_CTA; ctx.u = u; ctx.mode = 'cta'; ctx.th = t - DUR
        (getattr(EP, 'cta_art', None) or EP.hook_art)(ctx)
        ctx.text(f'Next: WHAT IF #{EP.N + 1}' if LANG == 'en' else f'다음 만약에 #{EP.N + 1}', 30, GREY)
        ctx.text(ctx.TX['next'], 52, GOLD, 2)
        d = ImageDraw.Draw(lay); bs = 1 + 0.08 * kp
        bw, bh = 150 * bs, 30 * bs; bx, by = (TW - bw) / 2, 396 - (bh - 30) / 2
        d.rectangle([bx, by, bx + bw, by + bh], fill=(230, 30, 40, 255), outline=(10, 6, 24, 255), width=2)
        ctx.text(f'Subscribe for #{EP.N + 1}' if LANG == 'en' else '구독 = 다음 편 알림', by + bh / 2 - 8)
        hx = TW / 2 + 60 - min(1, u / 0.8) * 20; hy = 432 - min(1, u / 0.8) * 10
        d.polygon([(hx, hy), (hx + 10, hy + 22), (hx + 4, hy + 18), (hx + 2, hy + 26), (hx - 2, hy + 25), (hx, hy + 17), (hx - 6, hy + 20)], fill=(255, 255, 255, 255), outline=(10, 6, 24, 255))
    if 18.0 <= t < 20.5:
        m2 = t - 18.0; sl = min(1, m2 / 0.25) * (1 if m2 < 2.2 else max(0, 1 - (m2 - 2.2) / 0.3))
        d = ImageDraw.Draw(lay); bx = TW - 8 - 124 * sl
        d.rectangle([bx, 448, bx + 120, 470], fill=(230, 30, 40, 255), outline=(10, 6, 24, 255), width=2)
        ctx.text('Subscribe' if LANG == 'en' else f'구독 = #{EP.N + 1} 알림', 451, center=False, x=bx + (22 if LANG == 'en' else 6))
    watermark(lay, LANG)
    if kp > 0.6 and getattr(ctx, 'mode', '') != 'scene_noflash':
        img[:2] = img[:2] * 0.5 + c('ffffff') * 0.5
    a = np.clip(img, 0, 255).astype(np.uint8)
    art = Image.fromarray(a).resize((540, 960), Image.NEAREST).convert('RGBA')
    art.alpha_composite(lay.resize((540, 960), Image.NEAREST))
    return np.array(art.convert('RGB'))

def build_audio(path=None):
    global AUDIO_EV, DUR
    a, ev, dur = chip.build(bpm=BPM, bars=BARS); AUDIO_EV, DUR = ev, dur
    if path is None: return
    SR = chip.SR
    def add(sig, t0, g):
        i = int(t0 * SR); n = min(len(sig), len(a) - i)
        if n > 0 and i >= 0: a[i:i + n] += sig[:n] * g
    def sweep(f0, f1, d, sq=True):
        n = int(d * SR); tt = np.arange(n) / SR; f = f0 * (f1 / f0) ** (tt / d)
        w = np.sin(2 * np.pi * np.cumsum(f) / SR); return (np.sign(w) if sq else w) * np.exp(-tt * 2.0 / d)
    for (t0, kind, g) in getattr(EP, 'SFX', []):
        if kind == 'boom': add(chip.kick(0.7), t0, g); add(chip.noise(1.4, 0.45), t0, g * 0.55)
        elif kind == 'whoosh': add(chip.noise(0.8, 0.3) * np.sin(np.linspace(0, np.pi, int(0.8 * SR))), t0, g * 0.5)
        elif kind == 'beep': add(chip.pulse(chip.note_hz(84), 0.12, 0.5), t0, g * 0.18)
        elif kind == 'ding':
            for k, nn in enumerate([76, 79, 84, 88]): add(chip.pulse(chip.note_hz(nn), 0.12, 0.25), t0 + k * 0.1, g * 0.2)
        elif kind == 'splash': add(chip.noise(3.0, 1.2) * np.sin(np.linspace(0, np.pi, int(3.0 * SR))), t0, g * 0.18)
        elif kind == 'zap': add(sweep(2000, 200, 0.35), t0, g * 0.15)
        elif kind == 'rise': add(sweep(200, 1600, 1.2), t0, g * 0.12)
        elif kind == 'rumble': add(chip.noise(2.0, 1.0) * 0.6 + chip.kick(0.4)[:1] .sum() * 0, t0, g * 0.3)
        elif kind == 'tick': add(chip.noise(0.03, 0.01), t0, g * 0.4)
    a = np.tanh(a * 1.1); a = a / np.max(np.abs(a)) * 0.89
    chip.save_wav(path, a.astype(np.float32))

def _init(modname, lang):
    global EP, LANG
    LANG = lang; EP = importlib.import_module(modname); build_audio(None)

def render(modname, lang, out_mp4):
    global EP, LANG
    LANG = lang; EP = importlib.import_module(modname)
    wav = out_mp4[:-4] + '.wav'; build_audio(wav)
    NF = int(DUR * FPS)
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '540x960', '-r', str(FPS), '-i', '-',
                          '-i', wav] + ff_video(lang)[0] + ff_video(lang)[1] + ['-af', 'loudnorm=I=-14:TP=-1.5:LRA=11,alimiter=limit=0.84:level=false', '-ar', '44100',
                          '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k',
                          '-shortest', '-movflags', '+faststart', out_mp4], stdin=subprocess.PIPE)
    with Pool(4, initializer=_init, initargs=(modname, lang)) as pool:
        for fr in pool.imap(frame, range(NF), chunksize=8): p.stdin.write(fr.tobytes())
    p.stdin.close(); p.wait(); os.remove(wav)

def still(modname, lang, t, out_png):
    global EP, LANG
    LANG = lang; EP = importlib.import_module(modname); build_audio(None)
    Image.fromarray(frame(int(t * FPS))).save(out_png)

def package(modname, outdir):
    """두 언어 영상·업로드 글·썸네일·검사 결과를 outdir(= beatscience-media/whatifNN)에 만든다."""
    os.makedirs(outdir, exist_ok=True)
    G = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'growth')
    sys.path.insert(0, G); import meta, check_growth
    res = {}
    for lang, vid, txt in (('en', 'video_en.mp4', 'upload_en.txt'), ('ko', 'video.mp4', 'upload.txt')):
        render(modname, lang, os.path.join(outdir, vid))
        if getattr(EP, 'STYLE', '') == 'v2':
            json.dump(timeline_v2(lang), open(os.path.join(outdir, vid[:-4] + '_timeline.json'), 'w'), ensure_ascii=False)
        o = meta.build(EP.META[lang])
        with open(os.path.join(outdir, txt), 'w', encoding='utf-8') as f:
            f.write(o['title'] + '\n\n' + o['description'] + '\n\n태그: ' + ', '.join(o['tags']) + '\n고정 댓글: ' + o['pinned_comment']
                    + '\n관련 동영상: ' + o['related_video'] + '\n올릴 시간(KST): ' + ' 또는 '.join(o['post_time_kst']) + ' · 아동용 아님\n')
        json.dump(o['settings'], open(os.path.join(outdir, 'upload_settings_en.json' if lang == 'en' else 'upload_settings.json'), 'w'), ensure_ascii=False, indent=1)
        res[lang] = {'growth': check_growth.check(os.path.join(outdir, vid), 'beatscience'), 'title_score': o['title_score']['score']}
        if lang == 'en': still(modname, 'en', getattr(EP, 'THUMB_T', 0.6) if getattr(EP, 'STYLE', '') != 'v2' else getattr(EP, 'THUMB_T', 2.0), os.path.join(outdir, 'thumb.png'))
        if getattr(EP, 'STYLE', '') == 'v2': res[lang]['lint_v2'] = lint_v2(lang)
    res['facts'] = {k: (round(v, 4) if isinstance(v, float) else v) for k, v in getattr(EP, 'FACTS', {}).items()}
    res['checks'] = getattr(EP, 'CHECKS', [])
    json.dump(res, open(os.path.join(outdir, 'check.json'), 'w'), ensure_ascii=False, indent=1)
    return res

if __name__ == '__main__':
    # python3 whatif_core.py episodes.ep02_moon package OUTDIR | still LANG SEC OUT.png | render LANG OUT.mp4
    sys.path.insert(0, os.path.join(HERE, 'episodes'))
    mod, cmd = sys.argv[1], sys.argv[2]
    if cmd == 'package': print(json.dumps(package(mod, sys.argv[3]), ensure_ascii=False))
    elif cmd == 'still': still(mod, sys.argv[3], float(sys.argv[4]), sys.argv[5])
    elif cmd == 'render': render(mod, sys.argv[3], sys.argv[4])
