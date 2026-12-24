"""몸 상식 과학 쇼츠 공장 엔진. 참고 쇼츠(23.4초, 컷 18개, 평균 1.3초)에서 잰 화면 틀을 그대로 쓴다.
화면 1080x1920 30fps:
  - 위 제목 2줄 고정: 1줄 흰색 y=11.4%(219), 2줄 노랑 y=19%(365), 굵은 글꼴 + 검은 테두리
  - 그림 창: y 23%~66% (442~1267, 높이 825), 화면 꽉 차게, 계속 움직이는 장면만
  - 자막: 가운데 y≈72%(1382) 흰 굵은 글자 1~2줄, 강조 말은 빨강
  - 아래 25%는 검정(쇼츠 화면 가림 영역)
  - 첫 줄(훅): 그림 어둡게 + 회색 제목 막대(y 33%) '마침내 밝혀진 …'
  - 끝: 그림 위 흰 상자 '…친구에게 알려줘야겠네..' + 자막 질문, 그다음 첫 장면으로 이어짐
편 모듈(episodes/bsNN_*.py)은 SHOTS = {shot이름: 함수(ctx)} 를 가진다. 함수는 ctx.cv(720x550 RGB float 0..1)에 그린다.
ctx: u(0..1 장면 진행), t(장면 안 초), dur, T(영상 전체 초), k(줄 번호), rng.
"""
import os, sys, json, math, subprocess, importlib, types
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'episodes'))
W, H, FPS = 1080, 1920, 30
WIN_Y0, WIN_Y1 = 442, 1267            # 그림 창 (23%~66%)
CW, CH = 720, 550                      # 그림 창 렌더 해상도(→ 1080x825로 키움)
T1_Y, T2_Y, CAP_Y, BAR_Y = 219, 365, 1382, 634
FONT = os.path.join(HERE, 'fonts', 'BlackHanSans.ttf')
F_T1 = ImageFont.truetype(FONT, 100); F_T2 = ImageFont.truetype(FONT, 106)
F_CAP = ImageFont.truetype(FONT, 74); F_BAR = ImageFont.truetype(FONT, 40); F_BOX = ImageFont.truetype(FONT, 62)
WHITE, YELLOW, RED, BLACK = (255, 255, 255), (255, 224, 26), (255, 64, 56), (0, 0, 0)
GAP = 0.10            # 줄 사이 쉼(초)
CAP_MAXW = 880        # 자막 최대 폭(쇼츠 오른쪽 버튼 영역 피함)
# 워터마크(공장 기본): 최종 해상도 16px 도트 글자, 흐림 0.15, 그림 창 아래 왼쪽. 채널 이름은 channel/channel.json의 watermark
WM_FONT = ImageFont.truetype('/usr/share/fonts/opentype/unifont/unifont.otf', 16); WM_XY = (40, WIN_Y1 - 34); WM_ALPHA = 0.15
def wm_text():
    try: return json.load(open(os.path.join(HERE, 'channel', 'channel.json'))).get('watermark', '')
    except Exception: return ''
F_CTA = ImageFont.truetype(FONT, 46); F_MID = ImageFont.truetype(FONT, 34)
LOOP_FADE = 0.35      # 끝 이음매 페이드(초)
SR = 48000
VOICE_DIR = os.environ.get('BS_VOICE', os.path.join(HERE, 'voice'))

def S():
    return json.load(open(os.path.join(HERE, 'scripts.json')))

def ep_spec(epid):
    for e in S()['episodes']:
        if e['id'] == epid: return e
    raise KeyError(epid)

# ---------- 소리 ----------
def load_audio(p):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True)
    x = np.frombuffer(r.stdout, np.float32).copy()
    a = np.abs(x); idx = np.nonzero(a > 0.008)[0]
    return x[max(0, idx[0] - int(0.02 * SR)): idx[-1] + int(0.05 * SR)] if len(idx) else x

def timeline(epid, voice=None):
    """줄마다 (시작, 끝) 초. 끝에 share·ask. 소리 배열도 돌려줌."""
    e = ep_spec(epid); vd = os.path.join(voice or VOICE_DIR, epid)
    keys = [f'{k:02d}' for k in range(len(e['lines']))] + ['share', 'ask']
    clips = [load_audio(os.path.join(vd, k + '.mp3')) for k in keys]
    t = 0.12; spans = []
    for k, c in zip(keys, clips):
        d = len(c) / SR
        if k == 'share': t += 0.25
        spans.append((t, t + d)); t += d + GAP
    total = t + 0.55          # 끝 여유(질문 자막 보이고 첫 장면으로)
    voice_arr = np.zeros(int(total * SR) + SR, np.float32)
    for (a, b), c in zip(spans, clips):
        i = int(a * SR); voice_arr[i:i + len(c)] += c
    return keys, spans, total, voice_arr[:int(total * SR)]

def music(total, seed=1):
    """잔잔한 신스 바탕(코드 4개 반복) + 장면 바뀔 때 약한 휙 소리 없이, 낮은 음량."""
    n = int(total * SR); t = np.arange(n) / SR; out = np.zeros(n, np.float32)
    chords = [[57, 60, 64], [53, 57, 60], [55, 59, 62], [52, 55, 59]]
    bar = 2.0
    for i, ch in enumerate(chords * int(total // (bar * 4) + 2)):
        a = int(i * bar * SR); b = min(n, int((i + 1) * bar * SR) + int(0.3 * SR))
        if a >= n: break
        tt = np.arange(b - a) / SR; env = np.minimum(1, tt / 0.4) * np.exp(-tt * 0.35)
        for m in ch:
            f = 440 * 2 ** ((m - 69) / 12)
            out[a:b] += (0.5 * np.sin(2 * np.pi * f * tt) + 0.18 * np.sin(4 * np.pi * f * tt)).astype(np.float32) * env * 0.06
    # 가벼운 박자(하이햇 느낌) — 0.5초마다
    rng = np.random.default_rng(seed)
    for k in range(int(total / 0.5)):
        i = int(k * 0.5 * SR); L = int(0.03 * SR)
        if i + L < n: out[i:i + L] += rng.normal(0, 1, L).astype(np.float32) * np.exp(-np.arange(L) / (0.006 * SR)) * 0.012
    return out

def mix(epid, wav_out, voice=None):
    keys, spans, total, v = timeline(epid, voice)
    m = music(total); m = m[:len(v)]
    rng = np.random.default_rng(7); L = int(0.18 * SR); tt = np.arange(L) / SR
    sw = (rng.normal(0, 1, L) * np.sin(np.pi * tt / 0.18) ** 2).astype(np.float32)
    sw = np.convolve(sw, np.ones(12, np.float32) / 12, 'same') * 0.05          # 부드러운 휙
    for a, b in spans[1:]:
        i = max(0, int((a - 0.08) * SR)); j = min(len(m), i + L); m[i:j] += sw[:j - i]
    L2 = int(0.22 * SR); t2 = np.arange(L2) / SR                                  # 훅 효과음(0초부터): 낮은 툭 + 휙
    hit = (np.sin(2 * np.pi * (95 - 40 * t2 / 0.22) * t2) * np.exp(-t2 / 0.06) * 0.22).astype(np.float32)
    hit[:L] += sw[:min(L, L2)] * 2.2
    m[:L2] += hit[:min(L2, len(m))]
    # 말할 때 음악 줄이기
    a = (np.abs(v) > 0.01).astype(np.float64); w = int(0.25 * SR); cs = np.concatenate([[0], np.cumsum(a)])
    lo = np.clip(np.arange(len(a)) - w // 2, 0, len(a)); hi = np.clip(np.arange(len(a)) - w // 2 + w, 0, len(a))
    env = ((cs[hi] - cs[lo]) / w).astype(np.float32)   # 빠른 이동 평균(np.convolve는 너무 느림)
    out = v * 1.0 + m * (1 - 0.55 * np.clip(env * 3, 0, 1))
    out = np.tanh(out * 1.2) * 0.9
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', wav_out], input=out.astype(np.float32).tobytes(), check=True)
    return keys, spans, total

# ---------- 글자 ----------
def stroke_text(d, xy, text, font, fill, sw, anchor='mm'):
    d.text(xy, text, font=font, fill=fill, stroke_width=sw, stroke_fill=BLACK, anchor=anchor)

def draw_title(d, title):
    stroke_text(d, (W // 2, T1_Y), title[0], F_T1 if F_T1.getlength(title[0]) < W - 80 else ImageFont.truetype(FONT, 84), WHITE, 9)
    f2 = F_T2 if F_T2.getlength(title[1]) < W - 60 else ImageFont.truetype(FONT, int(106 * (W - 60) / F_T2.getlength(title[1])))
    stroke_text(d, (W // 2, T2_Y), title[1], f2, YELLOW, 9)

def draw_caption(d, cap, hl, y=CAP_Y, font=None):
    """줄마다 가운데 정렬, hl 단어는 빨강."""
    font = font or F_CAP; lines = cap.split('\n'); lh = int(font.size * 1.18)
    y0 = y - (len(lines) - 1) * lh / 2
    for i, ln in enumerate(lines):
        f = font if font.getlength(ln) < CAP_MAXW else ImageFont.truetype(FONT, int(font.size * CAP_MAXW / font.getlength(ln)))
        # 조각으로 나눠 색칠
        segs = [(ln, WHITE)]
        for h in sorted(hl, key=len, reverse=True):
            ns = []
            for s, c in segs:
                if c != WHITE or h not in s: ns.append((s, c)); continue
                parts = s.split(h)
                for j, p in enumerate(parts):
                    if p: ns.append((p, WHITE))
                    if j < len(parts) - 1: ns.append((h, RED))
            segs = ns
        tw = sum(f.getlength(s) for s, _ in segs); x = (W - tw) / 2; yy = y0 + i * lh
        for s, c in segs:
            d.text((x, yy), s, font=f, fill=c, stroke_width=7, stroke_fill=BLACK, anchor='lm'); x += f.getlength(s)

# ---------- 프레임 ----------
class Ctx(types.SimpleNamespace):
    pass

EP = None; SPEC = None; TL = None

def _init(epid, tl):
    global EP, SPEC, TL
    EP = importlib.import_module(epid); SPEC = ep_spec(epid); TL = tl

def shot_at(T):
    keys, spans, total = TL
    n = len(SPEC['lines'])
    # 줄 경계: 이 줄 시작 ~ 다음 줄 시작
    starts = [s[0] for s in spans]
    k = 0
    for i, a in enumerate(starts):
        if T >= a - 0.06: k = i
    if T < starts[0]: k = 0
    a = 0.0 if k == 0 else starts[k] - 0.06
    b = (starts[k + 1] - 0.06) if k + 1 < len(starts) else total
    return k, a, b

def _frame(fi):
    T = fi / FPS; keys, spans, total = TL
    k, a, b = shot_at(T); n = len(SPEC['lines'])
    ctx = Ctx(T=T, t=T - a, dur=b - a, u=(T - a) / max(1e-6, b - a), k=k, rng=np.random.default_rng(k * 7 + 3), W=CW, H=CH)
    ctx.cv = np.zeros((CH, CW, 3), np.float32)
    if k < n: name = SPEC['lines'][k]['shot']
    else: name = SPEC.get('end_shot', 'end')            # share·ask 줄
    fn = EP.SHOTS.get(name) or EP.SHOTS.get('end') or (lambda c: None)
    ctx.name = name; ctx.end = k >= n
    fn(ctx)
    cvw = ctx.cv
    if T > total - LOOP_FADE:   # 끝 → 첫 장면으로 부드럽게 이어 붙이기(다시 재생 이음매)
        c0 = Ctx(T=0.0, t=0.0, dur=max(0.5, spans[0][1] - spans[0][0]), u=0.0, k=0, rng=np.random.default_rng(3), W=CW, H=CH, name=SPEC['lines'][0]['shot'], end=False)
        c0.cv = np.zeros((CH, CW, 3), np.float32); (EP.SHOTS.get(c0.name) or (lambda c: None))(c0)
        a_ = (T - (total - LOOP_FADE)) / LOOP_FADE; cvw = cvw * (1 - a_) + c0.cv * 0.55 * a_
    win = Image.fromarray((np.clip(cvw, 0, 1) * 255).astype(np.uint8)).resize((W, WIN_Y1 - WIN_Y0), Image.LANCZOS)
    if T < 0.7:   # 첫 프레임부터 움직임: 살짝 당겨지는 줌 펀치
        z = 1.0 + 0.12 * (1 - (T / 0.7)) ** 2; w2, h2 = int(W * z), int((WIN_Y1 - WIN_Y0) * z)
        win = win.resize((w2, h2), Image.BILINEAR).crop(((w2 - W) // 2, (h2 - (WIN_Y1 - WIN_Y0)) // 2, (w2 - W) // 2 + W, (h2 - (WIN_Y1 - WIN_Y0)) // 2 + (WIN_Y1 - WIN_Y0)))
    zl = 1.0
    if k < len(SPEC['lines']) and (b - a) > 3.0 and (T - a) > (b - a) / 2: zl = 1.32 if k == 0 else 1.18   # 3초 넘는 줄: 가운데서 당겨 찍은 컷(한 화면 3.5초 이하)
    elif SPEC.get('alt_zoom') and 0 < k < len(SPEC['lines']) and k % 2 == 1: zl = 1.15   # 같은 장소가 이어지는 편: 줄마다 화면 크기를 바꿔 컷처럼
    if zl > 1.0:
        w2, h2 = int(W * zl), int((WIN_Y1 - WIN_Y0) * zl); ox = int((w2 - W) * 0.35)
        win = win.resize((w2, h2), Image.BILINEAR).crop((ox, (h2 - (WIN_Y1 - WIN_Y0)) // 2, ox + W, (h2 - (WIN_Y1 - WIN_Y0)) // 2 + (WIN_Y1 - WIN_Y0)))
    if k == len(SPEC['lines']) + 1:   # 끝 질문 줄: 한 번 당겨 찍은 듯 확대(한 화면 3.5초 넘지 않게)
        z = 1.12; w2, h2 = int(W * z), int((WIN_Y1 - WIN_Y0) * z)
        win = win.resize((w2, h2), Image.BILINEAR).crop(((w2 - W) // 2, int((h2 - (WIN_Y1 - WIN_Y0)) * 0.25), (w2 - W) // 2 + W, int((h2 - (WIN_Y1 - WIN_Y0)) * 0.25) + (WIN_Y1 - WIN_Y0)))
    img = Image.new('RGB', (W, H), BLACK)
    if k == 0:   # 훅: 어둡게 + 회색 제목 막대
        win = Image.blend(Image.new('RGB', win.size, BLACK), win, 0.55)
    img.paste(win, (0, WIN_Y0))
    d = ImageDraw.Draw(img)
    draw_title(d, SPEC['title'])
    if k == 0:
        bw, bh = int(W * 0.9), 70; x0 = (W - bw) // 2
        d.rounded_rectangle([x0, BAR_Y - bh // 2, x0 + bw, BAR_Y + bh // 2], 10, fill=(222, 222, 222))
        d.text((W // 2, BAR_Y), SPEC['bar'], font=F_BAR, fill=(20, 20, 20), anchor='mm')
    if k < n:
        L = SPEC['lines'][k]; draw_caption(d, L['cap'], L.get('hl', []))
    else:
        # 끝: 그림 위 흰 상자 + 아래 질문 자막
        sh = SPEC['share']; tw = F_BOX.getlength(sh); bw = min(W - 40, tw + 60); x0 = (W - bw) / 2; yb = WIN_Y0 + 520
        f = F_BOX if tw + 60 <= W - 40 else ImageFont.truetype(FONT, int(62 * (W - 100) / tw))
        d.rectangle([x0, yb - 52, x0 + bw, yb + 52], fill=(255, 255, 255))
        d.text((W // 2, yb), sh, font=f, fill=(10, 10, 10), anchor='mm')
        if keys[k] == 'ask' or T >= spans[-1][0] - 0.05:
            draw_caption(d, SPEC['ask'], [], font=F_CAP)
        draw_cta(img, T - spans[n][0])
    mid = total * 0.5
    if mid - 0.1 <= T < mid + 2.4 and k < n:      # 가운데쯤 작은 구독 알약(오른쪽 위에서 스르륵)
        m2 = T - (mid - 0.1); sl = min(1, m2 / 0.25) * (1 if m2 < 2.2 else max(0, 1 - (m2 - 2.2) / 0.3))
        txt = '구독하고 다음 편 보기'; tw_ = F_MID.getlength(txt) + 44; x1 = W - 60; x0_ = x1 - tw_ * sl
        if sl > 0.02:
            d.rounded_rectangle([x0_, WIN_Y0 + 22, x1, WIN_Y0 + 80], 29, fill=(230, 33, 23))
            if sl > 0.9: d.text(((x0_ + x1) / 2, WIN_Y0 + 51), txt, font=F_MID, fill=(255, 255, 255), anchor='mm')
    wt = wm_text()
    if wt:
        lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
        dl.text((WM_XY[0] + 1, WM_XY[1] + 1), wt, font=WM_FONT, fill=(0, 0, 0, int(255 * WM_ALPHA * 0.6)))
        dl.text(WM_XY, wt, font=WM_FONT, fill=(255, 255, 255, int(255 * WM_ALPHA)))
        img = Image.alpha_composite(img.convert('RGBA'), lay).convert('RGB')
    return np.asarray(img)

LOOP_WHOLE = 0.5      # 끝 0.5초 동안 화면 전체가 첫 장면(훅)으로 넘어감
_F0 = {}
def frame(fi):
    img = _frame(fi); T = fi / FPS; total = TL[2]
    if T > total - LOOP_WHOLE:
        if 'f0' not in _F0: _F0['f0'] = _frame(0).astype(np.float32)
        u = (T - (total - LOOP_WHOLE)) / LOOP_WHOLE; e = u * u * (3 - 2 * u)
        img = (img.astype(np.float32) * (1 - e) + _F0['f0'] * e).clip(0, 255).astype(np.uint8)
    return img

def draw_cta(img, u):
    """끝(공유·질문) 동안: 그림 창 아래쪽에 빨간 '구독' + 흰 '좋아요' 버튼이 튀어나오고 손가락이 톡 누름."""
    d = ImageDraw.Draw(img); y = WIN_Y1 - 105
    pop = lambda a: max(0.0, min(1.0, (u - a) / 0.22))
    def bounce(p): return 0 if p <= 0 else 1 + 0.18 * math.sin(p * math.pi) * (1 - p)
    for i, (txt, bgc, fg) in enumerate((('구독', (230, 33, 23), (255, 255, 255)), ('좋아요', (245, 245, 245), (20, 20, 20)))):
        p = pop(0.15 + i * 0.18); sc = bounce(p)
        if sc <= 0: continue
        bw, bh = (230 if i == 0 else 250) * sc, 82 * sc; cx = W / 2 + (-140 if i == 0 else 140)
        d.rounded_rectangle([cx - bw / 2, y - bh / 2, cx + bw / 2, y + bh / 2], int(41 * sc), fill=bgc, outline=(0, 0, 0), width=3)
        if i == 1:   # 엄지 아이콘(간단한 도형)
            ix = cx - bw / 2 + 50 * sc; k_ = sc
            d.rounded_rectangle([ix - 20 * k_, y - 4 * k_, ix - 12 * k_, y + 22 * k_], int(3 * k_), fill=fg)            # 소매
            d.rounded_rectangle([ix - 9 * k_, y - 6 * k_, ix + 16 * k_, y + 22 * k_], int(7 * k_), fill=fg)             # 주먹
            d.rounded_rectangle([ix - 6 * k_, y - 26 * k_, ix + 5 * k_, y - 2 * k_], int(5 * k_), fill=fg)              # 엄지
            for j in range(3): d.line([ix + 2 * k_, y + (2 + j * 6) * k_, ix + 15 * k_, y + (2 + j * 6) * k_], fill=bgc, width=max(1, int(2 * k_)))
            d.text((cx + 22 * sc, y), txt, font=ImageFont.truetype(FONT, max(10, int(44 * sc))), fill=fg, anchor='mm')
        else:
            d.text((cx, y), txt, font=ImageFont.truetype(FONT, max(10, int(46 * sc))), fill=fg, anchor='mm')
    # 손가락 커서가 구독 → 좋아요 순서로 톡
    if u > 0.55:
        tx = W / 2 - 140 + 280 * max(0, min(1, (u - 1.0) / 0.4)) + 60; ty = y + 62 - 14 * abs(math.sin(u * 7))
        # 손가락(위를 가리킴): 버튼 아래 오른쪽에서 톡톡
        d.rounded_rectangle([tx - 11, ty - 30, tx + 11, ty + 8], 10, fill=(255, 255, 255), outline=(0, 0, 0), width=3)
        d.rounded_rectangle([tx - 22, ty, tx + 22, ty + 40], 14, fill=(255, 255, 255), outline=(0, 0, 0), width=3)

def render(epid, out_mp4, voice=None, frames=None):
    wav = out_mp4[:-4] + '.wav'
    keys, spans, total = mix(epid, wav, voice)
    tl = (keys, spans, total)
    NF = int(total * FPS)
    if frames is not None:   # 미리보기 PNG
        _init(epid, tl)
        for f in frames: Image.fromarray(frame(f)).save(out_mp4[:-4] + f'_{f:04d}.png')
        os.remove(wav); return
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-i', wav, '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-ar', '44100',
                          '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k',
                          '-shortest', '-movflags', '+faststart', out_mp4], stdin=subprocess.PIPE)
    with Pool(4, initializer=_init, initargs=(epid, tl)) as pool:
        for fr in pool.imap(frame, range(NF), chunksize=6): p.stdin.write(fr.tobytes())
    p.stdin.close(); p.wait(); os.remove(wav)
    json.dump({'keys': keys, 'spans': spans, 'total': total}, open(out_mp4[:-4] + '_timeline.json', 'w'))
    return total

if __name__ == '__main__':
    # python3 bs_core.py bs01_goosebumps out/bs01.mp4 [f1,f2,...]
    epid, out = sys.argv[1], sys.argv[2]
    fr = [int(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 else None
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    print(render(epid, out, frames=fr))
