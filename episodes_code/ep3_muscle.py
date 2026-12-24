"""근육 편(원리 #51, 2세대 3D 도트, 속도 사다리 + 사건 계수기 변형). 몸속 원리 시리즈.
실제 구조(OpenStax A&P 2e 10.3, Cooper 'The Cell' NBK9961, Batters 2014):
  운동 신경 → 아세틸콜린 → 근섬유 활동 전위 → 근소포체 칼슘 방출(1e-7 → 1e-5 M) → 칼슘이 트로포닌에 붙어 트로포마이오신이 비킴
  → 마이오신 머리가 액틴을 잡고 약 10nm 당김(파워 스트로크) → ATP가 붙어야 머리가 떨어지고, ATP를 쪼개 다시 고개를 듦
  → ATP가 없으면 붙은 채 굳음(사후 경직). 근절(칸) 약 2.3µm, 굵은 필라멘트 하나에 마이오신 약 300분자(머리 600개).
장면 축척: 팔 장면 1단위=1cm, 머리·칼슘 장면 1단위=1nm, 칸 장면 1단위=1µm, 신경 장면 1단위=1µm.
속도 사다리(2배씩): 실제 속도(팔 굽히기 1마디) → 32배 느리게(머리) → 16배(ATP) → 8배(칼슘) → 4배(칸) → 2배(신경) → 실제 속도(첫 장면과 같음).
계수기 = 굵은 필라멘트 1개(머리 600개)가 머리당 1초에 0.70번(사람 IIA 섬유, Szentesi 2001) 당긴 누적 횟수.
노래 beats/n-muscle 76bpm 12마디(37.9초). 한 사이클 = 1박."""
import numpy as np, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import MATS, ease, lerp, hash01, arrow2, magnifier
from PIL import Image, ImageDraw, ImageFont
import dp_core as _dpc, chip as _chip

ENGINE3 = True
WATERMARK = True
TEXT_PLATE = True
NEXT_TEXT = '다음 원리: 다음 원리: 전동칫솔은 1분에 몇 번 떨릴까?'
SCENE_Y = 120
CYCLE_BEATS = 1
BPM = 76.0
BEAT = 60.0 / BPM
BAR = 4 * BEAT
SARC_UM = 2.3                          # Cooper NBK9961: 근절 약 2.3µm
UNITS_PER_CM = 10000 / SARC_UM         # 1cm에 칸 약 4,348개
STROKE_NM = 10                         # OpenStax: 한 번에 약 10nm
HEADS = 600                            # OpenStax: 굵은 필라멘트 하나 마이오신 약 300분자 × 머리 2개
RATE_HEAD = 0.70                       # Szentesi 2001: 사람 IIA 섬유 머리당 ATP 0.70/초(20°C, 등척성)
RATE = HEADS * RATE_HEAD               # 굵은 필라멘트 1개 1초에 420번
REAL_PERIOD = BEAT                     # 속도표는 label로 직접 씀
F = {'real': 1, 'head': 32, 'atp': 16, 'calc': 8, 'sarc': 4, 'nerve': 2, 'end': 1}
STEP = {'real': 6, 'head': 1, 'atp': 2, 'calc': 3, 'sarc': 4, 'nerve': 5, 'end': 6}
CH_REAL_S = 2 * BAR / F['head']        # 32배 장(2마디)이 담는 실제 시간 약 0.2초
UNITS_TXT = f'{int(round(UNITS_PER_CM, -2)):,}'   # '4,300'

SEGMENTS = [
    dict(id='real', bars=1, label='실제 속도',
         caps=[(0, '근육 1cm 속', f'칸 {UNITS_TXT}개', f'{UNITS_TXT} tiny units in 1 cm'),
               (2, '네 팔을 굽히면', '전부 줄어든다', 'Bend your arm: they all shrink')]),
    dict(id='head', bars=2, label=f"{F['head']}배 느리게",
         caps=[(0, f"{F['head']}배 느리게", '속을 열어 보자', f"{F['head']}x slower: look inside"),
               (2, '굵은 실의 머리가', '가는 실을 잡고', 'Myosin heads grab actin'),
               (4, '고개를 꺾어', f'{STROKE_NM}nm 당긴다', f'and pull it {STROKE_NM} nm'),
               (6, '굵은 실 하나에', f'머리 {HEADS}개', f'{HEADS} heads on one thick filament')]),
    dict(id='atp', bars=2, label=f"{F['atp']}배 느리게",
         caps=[(0, 'ATP가 붙으면', '머리가 떨어지고', 'ATP makes the head let go'),
               (2, 'ATP를 쪼개며', '다시 고개를 듦', 'Splitting it re-cocks the head'),
               (4, '반전! ATP는', '놓을 때 쓴다', 'Twist: ATP is for letting go'),
               (6, 'ATP가 없으면', '꽉 붙어 굳는다', 'No ATP: locked (rigor mortis)')]),
    dict(id='calc', bars=2, label=f"{F['calc']}배 느리게",
         caps=[(0, '평소엔 덮개가', '자리를 가린다', 'Tropomyosin covers the sites'),
               (2, '신호가 오면', '칼슘이 쏟아짐', 'A signal floods in calcium'),
               (4, '칼슘 100배!', '덮개가 비켜남', '100x calcium: the cover slides'),
               (6, '이제 머리가', '잡고 당긴다', 'Now the heads can pull')]),
    dict(id='sarc', bars=2, label=f"{F['sarc']}배 느리게",
         caps=[(0, '당기면 양쪽', 'Z선이 다가옴', 'Both Z lines move in'),
               (2, '실 길이는', '그대로!', 'Filaments keep their length'),
               (4, '겹치는 부분만', '늘어난다', 'only the overlap grows'),
               (6, '칸 하나', f'{SARC_UM}→2.0µm', f'one unit: {SARC_UM} to 2.0 µm')]),
    dict(id='nerve', bars=2, label=f"{F['nerve']}배 느리게",
         caps=[(0, '뇌의 명령이', '신경 끝에 도착', 'The nerve signal arrives'),
               (2, '아세틸콜린이', '근섬유를 깨움', 'Acetylcholine wakes the fiber'),
               (4, '칸 수천 개가', '한꺼번에 당겨', 'Thousands of units pull at once'),
               (6, '그래서 네 팔이', '굽는다', 'That is how your arm bends')]),
    dict(id='end', bars=1, label='실제 속도'),
]
BANNER = {'head': ('1', '무엇이 당기나?', '마이오신 머리'),
          'atp': ('2', '어떻게 놓을까?', 'ATP가 떼어 낸다'),
          'calc': ('3', '누가 켜나?', '칼슘이 덮개를 연다'),
          'sarc': ('4', '무엇이 줄어드나?', f'칸 하나 {SARC_UM}µm'),
          'nerve': ('5', '누가 시키나?', '운동 신경 신호')}
PAIN = {'head': '10nm = 머리카락의 1만분의 1',
        'atp': '사후 경직 = ATP가 바닥나서',
        'calc': '칼슘 0.0001 → 0.01mM',
        'sarc': f'1cm에 칸 {UNITS_TXT}개가 줄지어',
        'nerve': '신경 → 칼슘 → 머리가 당김'}
SFX = {
    'real': [(0.0, 'whoosh', 0.55)],
    'head': [(0.0, 'click', 0.9), (0.5, 'tick', 0.35)],
    'atp': [(0.0, 'click', 0.8), (0.4, 'hiss', 0.5)],
    'calc': [(0.0, 'tick', 0.8), (0.0, 'click', 0.5)],
    'sarc': [(0.0, 'clunk', 0.55), (0.0, 'tick', 0.6)],
    'nerve': [(0.0, 'buzz', 0.7), (0.0, 'click', 0.5)],
    'end': [(0.0, 'whoosh', 0.55)],
}

# =====================================================================
# 소리: 근육 떨림 '웅' 소리(속도 2배마다 +6반음, 실제 속도에서 가장 높음) + 머리가 당길 때 고무줄 '팅'
_orig_music = _dpc.Episode.music
def _music(self):
    out = _orig_music(self)
    if getattr(self.m, '__name__', '') != __name__: return out
    SR = _chip.SR; n = len(out); t = np.arange(n) / SR
    fq = np.zeros(n); amp = np.zeros(n)
    for s in self.segs:
        i0, i1 = int(s['t0'] * SR), min(n, int(s['t1'] * SR))
        st = STEP[s['id']]; fq[i0:i1] = 220.0 * 2 ** (-(6 - st) * 0.5); amp[i0:i1] = 0.5 + 0.1 * st
    k = int(0.15 * SR); ker = np.ones(k) / k
    fq = np.convolve(fq, ker, 'same'); amp = np.convolve(amp, ker, 'same')
    fq[:k] = fq[k]; fq[-k:] = fq[-k - 1]; amp[:k] = amp[k]; amp[-k:] = amp[-k - 1]
    trem = 1 + 0.25 * np.sin(2 * np.pi * 9 * t)                      # 근육 떨림처럼 살짝 흔들림
    ph = 2 * np.pi * np.cumsum(fq) / SR
    hum = (np.sin(ph) + 0.5 * np.sign(np.sin(ph)) * 0.4 + 0.2 * np.sin(3 * ph)) * amp * trem
    # 고무줄 '팅': 장 안 박마다(실제 속도 장 제외), 높이는 단계마다 올라감
    tw = np.zeros(n)
    for s in self.segs:
        if s['id'] in ('real', 'end'): continue
        nb = int(round((s['t1'] - s['t0']) / self.beat))
        for kb in range(nb):
            if s['id'] == 'atp' and kb >= 6: continue                  # ATP 없을 땐 당김 없음
            i0 = int((s['t0'] + kb * self.beat) * SR); L = int(0.28 * SR)
            if i0 + L > n: continue
            tt = np.arange(L) / SR; f0 = 330 * 2 ** (STEP[s['id']] * 0.25)
            sig = np.sin(2 * np.pi * np.cumsum(f0 * (1 + 0.5 * np.exp(-tt * 40))) / SR) * np.exp(-tt / 0.07)
            tw[i0:i0 + L] += sig * (1.0 if kb % 2 == 0 else 0.7)
    rm = np.sqrt(np.mean(out ** 2)) + 1e-9
    out = out + hum * (rm / (np.sqrt(np.mean(hum ** 2)) + 1e-9)) * 0.45 + tw * (rm / (np.sqrt(np.mean(tw ** 2)) + 1e-9)) * 0.35
    out = out / max(1e-6, np.abs(out).max()) * 0.85
    return out.astype(np.float32)
_dpc.Episode.music = _music

# =====================================================================
# 시간
def u_warp(cx):
    """박 강세로 휜 장 안 시간(실제 속도 장은 그대로)."""
    if cx.seg.get('label') == '실제 속도': return cx.u
    return min(cx.seg_len, max(0.0, cx.mt * CYCLE_BEATS * cx.beat - cx.seg['t0']))
def counter(cx):
    """누적 당김 수(굵은 필라멘트 1개): 실제 시간 × 420/초. ATP 없는 '만약' 장면(ATP 장 6박~)에서는 멈춤."""
    tot = 0.0
    for j, s in enumerate(cx.ep.segs):
        L = s['t1'] - s['t0']; f = F[s['id']]
        if j < cx.si:
            if s['id'] == 'atp': L = 6 * cx.beat
            tot += RATE * L / f
        elif j == cx.si:
            uw = u_warp(cx)
            if s['id'] == 'atp': uw = min(uw, 6 * cx.beat)
            tot += RATE * uw / f; break
    return tot

# =====================================================================
M = dict(MATS)
M['skin'] = ramp('3e2731', '733e39', 'b86f50', 'd8946a', 'e8b796', 'f6d8c0')
M['skinc'] = ramp('5a2a2a', '8a3a3a', 'b0504a', 'c86a5a', 'e08a74', 'f0b0a0')
M['meat'] = ramp('2e0810', '5e101c', '981c28', 'c42c34', 'e43b44', 'f6757a')
M['meat2'] = ramp('26060c', '4a0c16', '7a1620', 'a0222c', 'be3a3a', 'e0706a')
M['tendon'] = ramp('3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'e4eaf4', 'ffffff')
M['bone'] = ramp('5a4a3a', '8a7258', 'b8a080', 'e4d4b0', 'f4ead0', 'fffbea')
M['dumb'] = ramp('0c0c12', '181820', '262a34', '3a4050', '5a6474', 'a0aabc')
M['act'] = ramp('3a1020', '68203a', 'a0305a', 'd04a78', 'f07a9a', 'ffc0d0')
M['myo'] = ramp('062420', '0c4038', '146a5a', '1e9478', '3cc49a', 'a0f0d0')
M['myo2'] = ramp('041814', '082a24', '0e463a', '166650', '24886a', '70c8a8')
M['tpm'] = ramp('0a1636', '122a62', '1a4496', '2a66c4', '4e92e6', 'b4dcff')
M['tnn'] = ramp('3a2804', '6e4c08', 'a8780e', 'e0aa1c', 'ffd23c', 'fff4b0')
M['zdisc'] = ramp('2a2e40', '4e5468', '7c8498', 'aab2c4', 'd4dae6', 'ffffff')
M['srd'] = ramp('0a0d1e', '10152c', '141a34', '181f3c', '1e2748', '28335a')
M['sr'] = ramp('0a1a30', '10284a', '183a66', '22508a', '3a70b0', '7aa8e0')
M['fiber'] = ramp('2e0810', '5e101c', '8a1a26', 'b02a32', 'd8484a', 'f4807a')
M['axon'] = ramp('2a1a04', '4a300a', '7a5212', 'b07a1c', 'e0a830', 'fff0a0')
M['_shiny'] = {'dumb', 'tendon'}

# =====================================================================
# 카메라: 모든 장이 같은 높이각(14.48°), 장 안에서 부드럽게 밀고 당김
ELEV = 14.4775
def shot(target, half, ycen=300, yaw=0, elev=ELEV):
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    tg = np.asarray(target, float); dist = 400.0 * half / 20
    fov = 2 * math.degrees(math.atan(half / dist))
    eye = tg + d * dist
    f = -d; r = np.cross(f, (0.0, 1.0, 0.0)); r /= np.linalg.norm(r); up = np.cross(r, f)
    ppu = round(240 / half * 2) / 2; w = (240 - ycen) / ppu
    return (eye - up * w, tg - up * w, fov)
def cam_of(sh): return Cam(sh[0], sh[1], fov=sh[2])
def mix(a, b, k):
    e = ease(k); return (lerp(a[0], b[0], e), lerp(a[1], b[1], e), float(lerp(a[2], b[2], e)))
def zoomshot(ta, ha, tb, hb, k, ycen=300):
    """두 샷 사이: 위치는 부드럽게, 확대는 로그로(밀고 들어가는 느낌)."""
    e = ease(k); h = math.exp(math.log(ha) * (1 - e) + math.log(hb) * e)
    return cam_of(shot(lerp(ta, tb, e), h, ycen))

# =====================================================================
# 2D 도구(원본 270x480) — 드라이기 편과 같은 HUD 규칙
FONTD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts')
_TXT = {}
def tmask(s, bold=True):
    key = (s, bold)
    if key not in _TXT:
        f = ImageFont.truetype(os.path.join(FONTD, 'Galmuri11-Bold.ttf' if bold else 'Galmuri11.ttf'), 11)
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
CYAN = (44, 232, 245); GRN = (99, 199, 77)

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
    bx = int(min(264 - w, max(6, bx)))
    cxb = bx + w / 2; cyb = by + 7
    ex = bx if ax < bx else (bx + w if ax > bx + w else cxb); ey = by + 13 if ay > by + 13 else (by if ay < by else cyb)
    line2(img, ex, ey, ax, ay, INKC); line2(img, ex + 1, ey, ax + 1, ay, WH)
    rect(img, ax - 1, ay - 1, ax + 2, ay + 2, YL)
    rect(img, bx - 1, by - 1, bx + w + 1, by + 15, INKC); rect(img, bx, by, bx + w, by + 14, WH)
    ntext(img, s, bx + 3, by + 1, INKC, True, shadow=False)

def cnt_txt(v): return f'{int(v):,}'
def hud(img, cx):
    """위쪽 고정 계기판(원본 y 155~171): 왼쪽 속도 눈금 6칸, 가운데 속도 칩('2배 빨리!'), 오른쪽 누적 당김 수."""
    sid = cx.seg['id']; f = F[sid]; st = STEP[sid]; age = cx.u
    y = 158
    rect(img, 4, y - 3, 266, y + 16, (12, 12, 24)); rect(img, 4, y - 3, 266, y - 2, (58, 68, 102))
    ntext(img, '속도', 8, y, (139, 155, 180), True, shadow=False)
    for k in range(6):
        x0 = 34 + k * 9; on = k < st
        col = (254, 174, 52) if k < 4 else (247, 118, 34) if k < 5 else (228, 59, 68)
        rect(img, x0, y + 1, x0 + 7, y + 12, col if on else (38, 43, 68))
        if on: rect(img, x0, y + 1, x0 + 7, y + 3, (254, 231, 97))
    prev = cx.ep.segs[cx.si - 1]['id'] if cx.si > 0 else None
    if prev and age < 0.75:
        if sid == 'head': s = f"{F['head']}배 느리게!"
        elif sid == 'end': s = '실제 속도!'
        else: s = f"{F[prev] // f}배 빨리!"
        pop = 2 if age < 0.12 else 1 if age < 0.3 else 0
        x, w = chip_box(img, s, 126, y - pop, YL, INKC, center=True)
        if age < 0.12: rect(img, x - 3, y - pop - 3, x + w + 3, y - pop - 2, WH)
    else:
        s = '실제 속도' if f == 1 else f'1/{f}'
        chip_box(img, s, 126, y, (58, 68, 102) if f > 1 else RD, WH, center=True)
    # 누적 당김 수(굵은 필라멘트 1개). 장이 바뀌는 순간 숫자 굴러감
    x0, x1 = 168, 264; rect(img, x0, y - 1, x1, y + 14, INKC); rect(img, x0 + 1, y, x1 - 1, y + 13, (40, 18, 36))
    ntext(img, '당김', x0 + 4, y + 1, (246, 117, 122), True, shadow=False)
    val = cnt_txt(counter(cx))
    ntext(img, val, x1 - 4, y + 1, (255, 200, 210), False, shadow=False, right=True)

def banner(img, cx):
    sid = cx.seg['id']
    if sid not in BANNER: return
    n, q, a = BANNER[sid]; age = cx.u
    y = 176; x0, x1 = 6, 264
    slide = int(max(0.0, 1 - age / 0.25) * 30)
    rect(img, x0 - 1 - slide, y - 1, x1 + 1 - slide, y + 18, INKC)
    for xx in range(x0 - slide, x1 - slide):
        on = ((xx // 3) % 2) == 0
        rect(img, xx, y, xx + 1, y + 2, YL if on else INKC); rect(img, xx, y + 15, xx + 1, y + 17, YL if on else INKC)
    rect(img, x0 - slide, y + 2, x1 - slide, y + 15, (24, 20, 37))
    disc = disc_mask(img.shape[0], img.shape[1], x0 + 10 - slide, y + 8, 6); img[disc] = YL
    ntext(img, n, x0 + 8 - slide, y + 2, INKC, False, shadow=False)
    ntext(img, q, x0 + 22 - slide, y + 2, WH, True)
    aw = tw(a, not any(ch.isdigit() for ch in a)) + 8
    rect(img, 135 - aw // 2 - 1, y + 19, 135 + aw // 2 + 1, y + 33, INKC); rect(img, 135 - aw // 2, y + 20, 135 + aw // 2, y + 32, (60, 18, 24))
    ntext(img, a, 135, y + 20, (255, 96, 96), not any(ch.isdigit() for ch in a), center=True, shadow=False)

def end_sign(img, a):
    s = '구독 + 댓글'; w = tw(s) + 12; x = 135 - w // 2; y = 386
    sub = img.copy()
    rect(sub, x, y, x + w, y + 14, OR); rect(sub, x + 2, y - 1, x + w - 2, y + 15, OR)
    ntext(sub, s, x + 6, y + 1, WH, True, shadow=False)
    img[:] = img * (1 - a) + sub * a

def background(t):
    bg = np.zeros((480, 270, 3)); bg[:] = (24, 20, 37)
    yy, xx = np.mgrid[0:480, 0:270]
    g = (((xx + int(t * 4)) % 18 == 0) | ((yy + int(t * 3)) % 18 == 0))
    bg[g] = (38, 43, 68)
    return bg

def gauge_v(img, x, y0, y1, k, col, label, val):
    """작은 세로 계기(부품 옆에서 같이 움직임)."""
    rect(img, x - 9, y0 - 14, x + 27, y1 + 16, INKC); rect(img, x - 8, y0 - 13, x + 26, y1 + 15, (24, 20, 37))
    ntext(img, label, x + 9, y0 - 13, (192, 203, 220), True, center=True, shadow=False)
    rect(img, x + 6, y0, x + 13, y1, (58, 68, 102))
    yt = int(y1 - np.clip(k, 0, 1) * (y1 - y0)); rect(img, x + 7, yt, x + 12, y1, col)
    ntext(img, val, x + 9, y1 + 2, WH, False, center=True, shadow=False)

# =====================================================================
# 장면 1: 팔(단위 cm). 팔꿈치 = 원점, 위팔은 위로(+y), 아래팔은 x-y 평면에서 돎. 앞 절반(z>0)을 잘라 근육이 보임.
CLZ = ((0, 0, 1), 0.0)
UPPER, FORE = 30.0, 26.0                     # 위팔(어깨~팔꿈치) 30cm, 아래팔 26cm(보통 성인 가정)
INS = 4.0                                    # 이두근 힘줄이 붙는 곳: 팔꿈치에서 약 4cm
def curl_angle(t):
    """실제 속도 팔 굽히기: 한 마디(3.16초)에 올렸다 내림. 아래팔 각도(수평에서 위로) 5° ↔ 58°."""
    p = (t / BAR) % 1.0
    k = ease(p / 0.5) if p < 0.5 else 1 - ease((p - 0.5) / 0.5)
    return math.radians(5 + 53 * k), k
def arm_meshes(th, flex, tremor=0.0):
    ms = []
    # 위팔 피부(약간 기울어 어깨가 왼쪽 위)
    UA = Rz(math.radians(6))
    prof = [(4.2, 0.0), (4.6, 4.0), (5.2, 12.0), (5.4, 20.0), (5.8, 27.0), (5.2, 31.0), (3.0, 33.0)]
    ms.append(lathe(prof, 26, 'skin', close=True, clip=CLZ, cap='skinc', oid=1).xf(UA))
    ms.append(cyl(1.25, UPPER - 1, 12, 'bone', oid=2, clip=CLZ, cap='bone').xf(chain(UA, T(-0.6, UPPER / 2, 0))))
    # 이두근(앞, +x): 굽히면 짧고 두꺼워짐
    L0 = 21.0 - 3.0 * flex; R0 = 2.1 + 0.9 * flex + tremor
    bprof = [(0.3, 0), (1.2, 1.5)] + [(R0 * math.sin(math.pi * (0.12 + 0.76 * q)) ** 0.8, 1.5 + q * (L0 - 3)) for q in np.linspace(0, 1, 7)] + [(1.0, L0 - 1.0), (0.4, L0)]
    ms.append(lathe(bprof, 18, 'meat', close=True, clip=CLZ, cap='meat', oid=3).xf(chain(UA, T(2.0 + 0.3 * flex, 5.0 + 3.0 * flex, 0))))
    # 삼두근(뒤)
    tprof = [(0.4, 0), (1.6, 2)] + [(2.0 * math.sin(math.pi * (0.12 + 0.76 * q)) ** 0.8, 2 + q * 18) for q in np.linspace(0, 1, 6)] + [(0.6, 22)]
    ms.append(lathe(tprof, 16, 'meat2', close=True, clip=CLZ, cap='meat2', oid=4).xf(chain(UA, T(-2.6, 4.5, 0))))
    # 아래팔(팔꿈치에서 th 각도로)
    FA = chain(Rz(th - math.pi / 2))          # lathe y축 → 방향 (cos th, sin th)
    fprof = [(3.0, -2.5), (4.0, 0.0), (4.1, 6.0), (3.6, 14.0), (3.0, 22.0), (2.7, FORE)]
    ms.append(lathe(fprof, 24, 'skin', close=True, clip=CLZ, cap='skinc', oid=5).xf(FA))
    for dz in (-0.8, 0.8):
        ms.append(cyl(0.7, FORE - 2, 10, 'bone', oid=6, clip=CLZ, cap='bone').xf(chain(FA, T(0.3 * dz, FORE / 2, dz))))
    # 손(주먹) + 아령(손잡이는 z축)
    d = np.array([math.cos(th), math.sin(th)]); wr = d * (FORE + 3.5)
    ms.append(box(7.0, 8.5, 6.5, 'skin', oid=7).xf(chain(T(wr[0], wr[1], 0), Rz(th))))
    ms.append(cyl(1.0, 15, 12, 'dumb', oid=8).xf(chain(T(wr[0], wr[1], 0), Rx(math.pi / 2))))
    for zz in (-6.5, 6.5):
        ms.append(cyl(3.9, 2.2, 20, 'steel', oid=9).xf(chain(T(wr[0], wr[1], zz), Rx(math.pi / 2))))
    return ms
def arm_points(th, flex):
    """2D 덧그림용 점: 이두근 위·아래, 힘줄 붙는 곳."""
    UA = Rz(math.radians(6)); L0 = 21.0 - 3.0 * flex
    top = (UA @ np.array([2.0 + 0.3 * flex, 5.0 + 3.0 * flex + L0 - 0.6, 0, 1]))[:3]
    bot = (UA @ np.array([2.0 + 0.3 * flex, 5.0 + 3.0 * flex + 0.4, 0, 1]))[:3]
    ins = np.array([INS * math.cos(th) + 1.6 * math.sin(th), INS * math.sin(th) - 1.6 * math.cos(th) + 1.2, 0.0])
    mid = (top + bot) / 2
    return top, bot, ins, mid

def stripe_inset(flex, t, r=26):
    """확대경 속: 근섬유 줄무늬(칸). 굽힐수록 칸 간격이 좁아짐."""
    S = 2 * r + 4; a = np.zeros((S, S, 3)); a[:] = (122, 22, 32)
    yy, xx = np.mgrid[0:S, 0:S]
    sp = 9.0 * (1 - 0.13 * flex); cxr = S / 2
    ph = ((xx - cxr) / sp) % 1.0
    a[(ph > 0.42) & (ph < 0.58)] = (240, 160, 160)       # Z선 쪽 밝은 띠
    a[(ph > 0.05) & (ph < 0.3)] = (176, 42, 50)
    a[(ph > 0.7) & (ph < 0.95)] = (176, 42, 50)
    a[(np.abs(ph - 0.0) < 0.04) | (np.abs(ph - 1.0) < 0.04)] = (60, 8, 16)   # 가운데 진한 띠
    for k in range(5):                                    # 섬유 경계(가로선)
        a[int(S * (0.1 + 0.2 * k))] = (46, 6, 14)
    return a

def draw_arm(cx, bg, ending=False):
    t = cx.t
    tt = t - (cx.ep.dur - cx.beat) if ending else t     # 끝 장은 반복 재생 때 첫 장면과 같은 자세로 이어지게
    th, flex = curl_angle(tt)
    trem = 0.05 * math.sin(t * 2 * math.pi * 9) * flex
    cam = cam_of(shot((12.0, 13.0, 0.0), 46.0, 300))
    fr = render(arm_meshes(th, flex, trem), cam, M, bg=bg); img = fr.col
    proj = lambda P: cam.proj(np.asarray(P, float))[0]
    top, bot, ins, mid = arm_points(th, flex)
    # 힘줄(이두근 아래 → 아래팔), 근섬유 줄(단면 위)
    a, b = proj(bot), proj(ins)
    line2(img, a[0], a[1], b[0], b[1], (228, 234, 244)); line2(img, a[0] + 1, a[1], b[0] + 1, b[1], (192, 203, 220))
    pt, pb = proj(top), proj(bot)
    for k in range(-2, 3):
        o = k * 2.2
        line2(img, pt[0] + o * 0.6, pt[1] + 3, pb[0] + o, pb[1] - 3, (246, 117, 122))
    # 박마다 이두근에 '탁' 별 + 굽힘 화살표
    bs = cx.beat_since
    if bs < 0.12:
        p = proj(mid); star(img, p[0] + 6, p[1], 3 + 50 * bs)
    e0 = proj((0, 0, 0)); R0 = 30
    a0 = th; pts = [(e0[0] + R0 * math.cos(-q), e0[1] + R0 * math.sin(-q)) for q in np.linspace(a0 + 0.15, a0 + 0.75, 10)]
    for k in range(len(pts) - 1): line2(img, *pts[k], *pts[k + 1], YL)
    arrow2(img, *pts[-2], *pts[-1], YL, 4)
    # 확대경: 이두근 속 칸이 줄어드는 모습
    pm = proj(mid)
    magnifier(img, stripe_inset(flex, t), 228, 240, 22, src_xy=(int(pm[0]) + 4, int(pm[1])))
    ntext(img, '칸(근절)', 228, 266, WH, True, center=True)
    # 첫 1.5초: 머리기사 숫자 0 → 4,300 세어 올라감(감속)
    if not ending:
        k = 1 - (1 - min(1.0, t / 1.5)) ** 3
        v = int(round(UNITS_PER_CM, -2) * k)
        chip_box(img, f'1cm = 칸 {v:,}개', 12, 222, OR, WH)
    else:
        chip_box(img, f'1cm = 칸 {UNITS_TXT}개', 12, 222, OR, WH)
    return img

# =====================================================================
# 장면 2~4: 분자(단위 nm). 굵은 필라멘트(마이오신, 지름 15nm)는 y=0, 가는 필라멘트(액틴, 지름 7nm)는 y=±24.
R_THICK = 7.5; Y_ACT = 24.0; CROWN = 14.3          # 머리 묶음 간격 14.3nm(굵은 필라멘트 표준값)
RISE, TWIST = 2.75, math.radians(-166.15)          # 액틴 한 알 2.75nm 오를 때 -166° 돎(반 바퀴 약 36nm)
def actin(offset, x0, x1, yc, sites=0.0, oidb=100):
    """액틴 알(지름 5.5nm) 두 줄 나선. offset = 미끄러진 거리(nm)."""
    ms = []; base = sphere(2.75, 12, 'act', oid=oidb)
    i0 = int(math.floor((x0 - offset) / RISE)) - 1; i1 = int(math.ceil((x1 - offset) / RISE)) + 1
    for i in range(i0, i1):
        a = i * TWIST; x = i * RISE + offset
        y = yc + 2.4 * math.cos(a); z = 2.4 * math.sin(a)
        ms.append(base.xf(T(x, y, z)))
    return ms
def thick(x0, x1):
    return [cyl(R_THICK, x1 - x0, 20, 'myo2', oid=50).xf(chain(T((x0 + x1) / 2, 0, 0), Rz(math.pi / 2)))]
def head_mesh(px, py, tipx, tipy, sgn, oid, z=0.0, mat='myo'):
    """마이오신 머리: 목(지렛대) + 머리(타원). (px,py) 붙은 곳, (tipx,tipy) 머리 끝."""
    L = math.hypot(tipx - px, tipy - py); a = math.atan2(tipy - py, tipx - px)
    lever = box(L * 0.6, 2.0, 2.0, mat, oid=oid).xf(chain(T(px, py, z), Rz(a), T(L * 0.3, 0, 0)))
    hd = sphere(1.0, 12, mat, oid=oid).xf(chain(T(px, py, z), Rz(a), T(L * 0.7, 0, 0), Rz(-0.35 * sgn), Sc(4.6, 3.0, 3.0)))
    return [lever, hd]
TIP_REACH = Y_ACT - 3.2 - R_THICK               # 머리 끝이 닿는 높이(굵은 필라멘트 표면 위)
def head_pose(state, k):
    """state 'cock'(들림: 끝 -5nm, 아래로 3nm), 'bound'(붙음, k=당김 진행 0→1: 끝 -5→+5nm), 'release'(k: 떨어지며 되돌아감)."""
    if state == 'cock': return -5.0, TIP_REACH - 3.0
    if state == 'bound': return -5.0 + STROKE_NM * k, TIP_REACH
    if state == 'release':
        lift = min(1.0, k / 0.3); back = ease((k - 0.25) / 0.55)
        return 5.0 - STROKE_NM * back, TIP_REACH - 3.0 * lift
    return -5.0, TIP_REACH - 3.0

def mol_scene(cx, bg, mode):
    """mode 'head' | 'atp' | 'calc'."""
    sid = cx.seg['id']; uw = u_warp(cx); bw = uw / cx.beat; kb = int(math.floor(bw + 1e-9)); fb = bw - kb
    b = cx.u / cx.beat; t = cx.t
    # 분자 장면은 1nm당 칸 수가 작아 확대하면 0.5칸 단위로 툭툭 튀므로 옆으로만 부드럽게 끎
    if mode == 'head': cam = cam_of(shot(lerp((-8.0, 11.0, 0.0), (9.0, 11.0, 0.0), ease(b / 8)), 53.0, 300))
    elif mode == 'atp': cam = cam_of(shot(lerp((-3.0, 14.0, 0.0), (4.0, 14.0, 0.0), ease(b / 8)), 40.0, 300))
    else: cam = cam_of(shot(lerp((12.0, 0.0, 0.0), (-10.0, 0.0, 0.0), ease(b / 8)), 100.0, 300))
    xr = cam.ortho * 270 / 480 + 30; xc = cam.target[0]; X0, X1 = xc - xr, xc + xr
    # 액틴 미끄러짐: 당김 1번 = 10nm(박마다)
    if mode == 'head': nstroke = kb + ease(min(1.0, fb / 0.85))
    elif mode == 'atp': nstroke = sum(ease(min(1.0, max(0.0, (min(bw, 6.0) - m) / 0.4))) for m in (1, 3, 5))   # 1·3·5박에 당김, 6박부터 멈춤
    else: nstroke = 0.0 if bw < 4.0 else (kb - 4) + ease(min(1.0, fb / 0.85))
    off = STROKE_NM * nstroke
    ms = thick(X0 - 10, X1 + 10)
    ms += actin(off, X0, X1, Y_ACT)
    if mode == 'calc': ms += actin(off, X0, X1, -Y_ACT, oidb=101)
    # 머리들(위쪽 줄은 위 액틴, 아래쪽 줄은 아래 액틴)
    heads = []
    kc0 = int(math.floor(X0 / CROWN)) - 1; kc1 = int(math.ceil(X1 / CROWN)) + 1
    active = []
    for kc in range(kc0, kc1):
        for side in (1, -1):
            if mode != 'calc' and side == -1: continue
            px = kc * CROWN + (0 if side == 1 else CROWN / 2); py = side * (R_THICK - 0.5)
            hid = (kc * 7 + (3 if side == 1 else 0)) % 11
            wig = 0.5 * math.sin(t * 7 + kc * 1.7 + side)            # 떨어진 머리는 살짝 흔들림(열 운동)
            if mode == 'head':
                CYC = [0, 1, -1, 2]                                   # 화면 안 머리가 박마다 차례로 당김
                if kc == CYC[kb % 4]: st, kk = 'bound', ease(min(1.0, fb / 0.85))
                elif kc == CYC[(kb - 1) % 4]: st, kk = 'release', fb
                else: st, kk = 'cock', 0.0
            elif mode == 'atp':
                if kc == 0 and side == 1:
                    st, kk = atp_head_state(bw)
                else: st, kk = 'cock', 0.0
            else:
                if bw < 4.0: st, kk = 'cock', 0.0
                elif hid in (kb % 11, (kb + 5) % 11): st, kk = 'bound', ease(min(1.0, fb / 0.85))
                elif hid in ((kb - 1) % 11, (kb + 4) % 11): st, kk = 'release', fb
                else: st, kk = 'cock', 0.0
            dx, dy = head_pose(st, kk)
            if st == 'cock': dy += wig
            # 칼슘 장 앞부분: 머리가 닿으려다 덮개에 막혀 튕김
            if mode == 'calc' and bw < 4.0 and hid == kb % 11:
                dy = TIP_REACH - 3.0 + 2.2 * math.sin(math.pi * min(1.0, fb / 0.5))
            tipx = px + dx; tipy = side * (R_THICK - 0.5 + dy)
            heads += head_mesh(px, py, tipx, tipy, side, 60 + (kc % 2), z=1.5 if side == 1 else 1.5)
            if st == 'bound': active.append((tipx, side * (Y_ACT - 2.75), kk, side))
    ms += heads
    # 칼슘 장: 트로포마이오신(파란 줄) + 트로포닌(노란 알, 38.5nm마다)
    shift = 0.0; ca_bound = []
    if mode == 'calc':
        shift = ease((bw - 3.0) / 1.0)
        for yc in (Y_ACT, -Y_ACT):
            sg = 1 if yc > 0 else -1
            # 덮개: 머리 쪽 면(가림, shift=0) → 홈 쪽으로 비킴(shift=1)
            zz = 2.6 - 3.4 * shift; yy = yc - sg * (2.6 * (1 - shift) + 0.8)
            ms.append(cyl(0.9, X1 - X0 + 20, 8, 'tpm', oid=70).xf(chain(T(xc, yy, zz), Rz(math.pi / 2))))
            k0 = int(math.floor((X0 - off) / 38.5)) - 1
            for k in range(k0, k0 + int((X1 - X0) / 38.5) + 3):
                tx = k * 38.5 + off + 6
                ms.append(sphere(2.0, 8, 'tnn', oid=71).xf(chain(T(tx, yy, zz + 0.6), Sc(1.3, 1.0, 1.0))))
                ca_bound.append((tx, yy, zz + 0.6, k))
    fr = render(ms, cam, M, bg=bg); img = fr.col
    proj = lambda P: cam.proj(np.asarray(P, float))[0]
    return fr, img, proj, cam, active, off, bw, kb, fb, ca_bound, shift

def atp_head_state(bw):
    """ATP 장의 주인공 머리: 2박에 한 바퀴. 0박 ATP 붙음→떨어짐, 0.4~1박 쪼개며 고개 듦, 1박 붙고 당김. 6박부터 ATP 없음 → 붙은 채."""
    if bw >= 6.0: return 'bound', 1.0
    q = bw % 2.0
    if q < 1.0: return 'release', q
    return 'bound', ease(min(1.0, (q - 1.0) / 0.4))

def draw_head(cx, bg):
    fr, img, proj, cam, active, off, bw, kb, fb, _, _ = mol_scene(cx, bg, 'head')
    b = cx.u / cx.beat
    for (x, y, kk, side) in active:
        p = proj((x, y, 1.5))
        if cx.beat_since < 0.12: star(img, p[0], p[1], 3 + 50 * cx.beat_since)
        rect(img, p[0] - 1, p[1] - 1, p[0] + 2, p[1] + 2, OR)
        if side == 1 and b >= 4 and kk < 1.0:
            arrow2(img, p[0] - 8, p[1] - 9, p[0] + 10, p[1] - 9, YL, 4)
    if active:
        x, y, kk, side = active[0]
        q = proj((x, y + 6, 1.5)); line2(img, q[0] - 1, q[1], q[0] - 1, q[1], YL)
    p = proj((cam.target[0] - 18, Y_ACT - 2.0, 3.0)); callout(img, '액틴(가는 실)', p[0], p[1], 10, 214)
    if b >= 2:
        p2 = proj((CROWN * round(cam.target[0] / CROWN) + 2.0, R_THICK + 4.0, 2.0)); callout(img, '마이오신 머리', p2[0], p2[1], 150, 362)
    chip_box(img, f'실제 시간: {CH_REAL_S:.1f}초', 154, 214, (58, 68, 102), WH)
    if b >= 4:
        chip_box(img, f'+{STROKE_NM}nm', 212, 300, OR, WH)
    return img

def draw_atp(cx, bg):
    fr, img, proj, cam, active, off, bw, kb, fb, _, _ = mol_scene(cx, bg, 'atp')
    b = cx.u / cx.beat; t = cx.t
    px, py = 0.0, R_THICK - 0.5
    st, kk = atp_head_state(bw); dx, dy = head_pose(st, kk)
    hx_, hy_ = px + dx * 0.74, py + dy * 0.74
    hp = proj((hx_, hy_ + 1.0, 3.0))
    ppu = 240 / cam.ortho
    # ATP 알갱이: 0박(짝수 박)에 날아와 머리에 붙음 → 0.4박부터 ADP+P(주황) → 1박에 P가 떨어져 나감
    if bw < 6.0:
        q = bw % 2.0
        if q < 0.08:
            k = q / 0.08; sx, sy = hp[0] - 40 * (1 - k), hp[1] - 30 * (1 - k)
        else: sx, sy = hp[0], hp[1]
        r = max(2, int(0.9 * ppu))
        if q < 1.0:
            col = YL if q < 0.4 else (254, 174, 52)
            img[disc_mask(480, 270, sx, sy, r)] = col
            ntext(img, 'ATP' if q < 0.4 else 'ADP+P', sx + r + 2, sy - 6, col, False)
        else:
            k = min(1.0, (q - 1.0) / 0.5)
            img[disc_mask(480, 270, hp[0] + 30 * k, hp[1] - 24 * k, max(1, r - 1))] = (254, 174, 52)
            if k < 1: ntext(img, 'P', hp[0] + 30 * k + r, hp[1] - 24 * k - 6, (254, 174, 52), False)
    # ATP 통(살아 있는 계기): 6박 전에 바닥
    lvl = 1.0 if b < 5.0 else max(0.0, 1 - (b - 5.0) / 1.0)
    gauge_v(img, 232, 236, 330, lvl, YL if lvl > 0.3 else RD, 'ATP', f'{int(lvl * 100)}%')
    if bw >= 6.0:
        for (x, y, kk2, side) in active:
            p = proj((x, y, 1.5)); rect(img, p[0] - 2, p[1] - 2, p[0] + 3, p[1] + 3, RD)
            if cx.beat_since < 0.15:
                star(img, p[0], p[1], 3 + 40 * cx.beat_since, RD)
        chip_box(img, '꽉 붙음 = 굳음', 30, 330, RD, WH)
    else:
        if cx.beat_since < 0.12: star(img, hp[0], hp[1], 3 + 50 * cx.beat_since)
    p = proj((-9.0, Y_ACT + 2.0, 0)); callout(img, '액틴', p[0], p[1], 14, 222)
    if 1.0 <= b < 6.0:
        callout(img, '머리 다시 들림' if (bw % 2) < 1 else '붙어서 당김', hp[0], hp[1] + 8, 120, 356)
    return img

def draw_calc(cx, bg):
    fr, img, proj, cam, active, off, bw, kb, fb, ca_list, shift = mol_scene(cx, bg, 'calc')
    b = cx.u / cx.beat; t = cx.t
    # 칼슘 이온(하늘색): 2박부터 위에서 쏟아짐, 박마다 트로포닌 하나씩 켜짐
    if b >= 2.0:
        rng = np.arange(60)
        for i in rng:
            x = 20 + hash01(i, 1) * 230; sp = 60 + 40 * hash01(i, 2)
            y = 214 + ((t - 2 * cx.beat) * sp + hash01(i, 3) * 190) % 190
            col = CYAN if hash01(i, 4) > 0.3 else WH
            rect(img, x, y, x + 2, y + 2, col)
    lit = 0 if bw < 2.0 else kb - 1
    for j, (tx, yy, zz, k) in enumerate(ca_list):
        if bw >= 2.0 and (k % 6) < lit:
            p = proj((tx, yy, zz + 2.0)); rect(img, p[0] - 2, p[1] - 2, p[0] + 2, p[1] + 2, CYAN)
    if bw >= 2.0 and cx.beat_since < 0.12 and ca_list:
        p = proj(ca_list[(kb + 2) % len(ca_list)][:3]); star(img, p[0], p[1], 3 + 50 * cx.beat_since, CYAN)
    # 막힘(0~4박): 머리가 닿으려다 튕김 → 빨간 X
    if bw < 4.0:
        if fb < 0.5 and bw >= 0:
            p = proj((0.0, Y_ACT - 6.0, 2.0))
            for o in range(-3, 4): rect(img, p[0] + o, p[1] + o, p[0] + o + 1, p[1] + o + 1, RD); rect(img, p[0] + o, p[1] - o, p[0] + o + 1, p[1] - o + 1, RD)
        if cx.beat_since < 0.12 and bw < 2.0:
            p = proj((0.0, Y_ACT - 6.0, 2.0)); star(img, p[0], p[1], 3 + 40 * cx.beat_since, RD)
    else:
        for (x, y, kk, side) in active:
            p = proj((x, y, 1.5)); rect(img, p[0] - 1, p[1] - 1, p[0] + 2, p[1] + 2, OR)
            if cx.beat_since < 0.12: star(img, p[0], p[1], 3 + 50 * cx.beat_since)
    # 칼슘 계기(로그 눈금): 0.0001mM(1e-7M) → 0.01mM(1e-5M) = 100배
    lv = 0.0 if b < 2.0 else ease((b - 2.0) / 2.0)
    val = 10 ** (-4 + 2 * lv)
    gauge_v(img, 232, 236, 330, lv, CYAN, '칼슘', f'×{int(round(val / 1e-4))}')
    p = proj((-20.0, Y_ACT - 3.4, 2.6)); callout(img, '덮개(트로포마이오신)' if b < 4 else '비켜난 덮개', p[0], p[1], 10, 222)
    if 2 <= b:
        q = ca_list[len(ca_list) // 2] if ca_list else (0, 0, 0)
        p2 = proj(q[:3]); callout(img, '트로포닌', p2[0], p2[1], 120, 356)
    return img

# =====================================================================
# 장면 5: 칸(근절, 단위 µm). 가운데 칸 + 양옆 이웃 칸 일부. 근원섬유 겉껍질(근소포체)은 앞 절반을 잘라 속이 보임.
THICK_L = 1.6; THIN_L = 1.0                     # 굵은 실 약 1.6µm, 가는 실 약 1.0µm(교과서 값)
def sarc_len(bw):
    """박마다 한 칸씩 줄어듦: 0~6박 동안 2.30 → 2.00µm, 그 뒤 유지."""
    k = min(6.0, bw) / 6.0
    return SARC_UM - (SARC_UM - 2.0) * k
def sarc_meshes(L, t):
    ms = []; FX = 6.0   # 실 굵기는 4배 과장(실제 지름 15nm·7nm는 1칸도 안 됨)
    rows_thick = [-0.36, 0.0, 0.36]; rows_thin = [-0.54, -0.18, 0.18, 0.54]
    for j in (-1, 0, 1):
        c = j * L
        for zz, dim in ((0.0, 0), (-0.3, 1)):
            for y in rows_thick:
                ms.append(cyl(0.0075 * FX * 1.2, THICK_L, 10, 'myo' if dim == 0 else 'myo2', oid=10 + dim).xf(chain(T(c, y + 0.09 * dim, zz), Rz(math.pi / 2))))
            for y in rows_thin:
                for sgn in (-1, 1):
                    zx = c + sgn * L / 2
                    ms.append(cyl(0.0035 * FX * 1.4, THIN_L, 8, 'act', oid=20 + dim).xf(chain(T(zx - sgn * THIN_L / 2, y + 0.09 * dim, zz), Rz(math.pi / 2))))
        # Z선(양 끝 판, 지그재그 대신 얇은 판)
        for sgn in (-1, 1):
            ms.append(box(0.05, 1.35, 0.45, 'zdisc', oid=30).xf(T(c + sgn * L / 2, 0, -0.15)))
        ms.append(box(0.03, 1.1, 0.4, 'tpm', oid=31).xf(T(c, 0, -0.15)))       # M선
    # 근원섬유 껍질(근소포체 그물): 앞 절반 잘림
    ms.append(tube(0.84, 0.78, 3 * 2.4, 28, 'srd', oid=40, clip=CLZ, cap='sr').xf(Rz(math.pi / 2)))
    return ms
def draw_sarc(cx, bg):
    uw = u_warp(cx); bw = uw / cx.beat; kb = int(bw); b = cx.u / cx.beat; t = cx.t
    L = sarc_len(bw)
    cam = zoomshot((0.0, 0.0, 0.0), 2.4, (0.12, 0.0, 0.0), 2.2, b / 8, 300)
    fr = render(sarc_meshes(L, t), cam, M, bg=bg); img = fr.col
    proj = lambda P: cam.proj(np.asarray(P, float))[0]
    # 머리 깜빡임(박마다 다른 머리들이 당김): 굵은 실 위 작은 점
    rng = np.arange(90)
    for i in rng:
        xx = (hash01(i, 1) - 0.5) * (THICK_L - 0.2); yy = [-0.36, 0.0, 0.36][i % 3] + (0.03 if i % 2 else -0.03)
        on = hash01(i + kb * 13, 5) > 0.6
        p = proj((xx, yy, 0.02)); img[int(p[1]), int(p[0])] = (160, 240, 208) if on else (30, 148, 120)
    # 박마다 Z선에 '탁' 별 + 안쪽 화살표
    zl, zr = proj((-L / 2, 0.75, 0)), proj((L / 2, 0.75, 0))
    if cx.beat_since < 0.12 and bw < 6.2:
        star(img, zl[0], zl[1], 3 + 50 * cx.beat_since); star(img, zr[0], zr[1], 3 + 50 * cx.beat_since)
    arrow2(img, zl[0] - 16, zl[1] - 6, zl[0] - 2, zl[1] - 6, YL, 3); arrow2(img, zr[0] + 16, zr[1] - 6, zr[0] + 2, zr[1] - 6, YL, 3)
    # 칸 길이 자(살아 있는 계기): 아래 Z선 사이
    yl = proj((0, -0.74, 0))[1]
    a, c = proj((-L / 2, -0.74, 0))[0], proj((L / 2, -0.74, 0))[0]
    line2(img, a, yl, c, yl, YL); line2(img, a, yl - 3, a, yl + 3, YL); line2(img, c, yl - 3, c, yl + 3, YL)
    chip_box(img, f'칸 길이 {L:.2f}µm', (a + c) / 2, yl + 3, OR, WH, center=True)
    # A띠(굵은 실 길이) 표시: 그대로
    if b >= 2:
        ya = proj((0, 0.62, 0))[1] - 2; a1, a2 = proj((-THICK_L / 2, 0.62, 0))[0], proj((THICK_L / 2, 0.62, 0))[0]
        line2(img, a1, ya, a2, ya, (160, 240, 208), dash=2)
        ntext(img, '실 길이 그대로', (a1 + a2) / 2, ya - 13, (160, 240, 208), True, center=True)
    if b < 4: callout(img, 'Z선', zr[0], zr[1] + 4, 200, 356)
    else: callout(img, '겹침 늘어남', *proj((-L / 2 + THIN_L - 0.05, 0.18, 0)), 150, 356)
    return img

# =====================================================================
# 장면 6: 신경 + 근섬유(단위 µm). 섬유 지름 60µm(보통 성인 골격근 범위), 줄무늬 2.3µm. 신경 끝은 위에서 내려옴.
FR = 30.0
NU = 0.1   # 신경 장면은 10µm를 1단위로 그림(외곽선 깊이 문턱이 작은 축척에서 면 전체를 선으로 칠하지 않게)
def fiber_pattern(scale, x0):
    def pat(Pw):
        ph = ((Pw[:, 0] / NU - x0) / (SARC_UM * scale)) % 1.0
        return np.where(ph < 0.4, -1, 0)
    return pat
def draw_nerve(cx, bg):
    uw = u_warp(cx); bw = uw / cx.beat; kb = int(bw); fb = bw - kb; b = cx.u / cx.beat; t = cx.t
    sc = 1 - 0.13 * min(6.0, bw) / 6.0                 # 섬유가 박마다 짧아짐(칸 2.3→2.0µm와 같은 비율)
    cam = cam_of(shot(lerp((-10.0 * NU, 14.0 * NU, 0.0), (10.0 * NU, 14.0 * NU, 0.0), ease(b / 8)), 110.0 * NU, 300, yaw=-45))
    ms = []
    XCUT = -55.0 * sc; CLX = ((-1, 0, 0), -XCUT)
    ms.append(cyl(FR, 300 * sc, 32, 'fiber', oid=1, pattern=fiber_pattern(sc, 0.0), clip=CLX, cap='meat').xf(chain(T(0, 0, 0), Rz(math.pi / 2))))
    ms.append(cyl(FR * 0.9, 340 * sc, 22, 'meat2', oid=2, pattern=fiber_pattern(sc, 1.0)).xf(chain(T(-10, -20, -70), Rz(math.pi / 2))))
    ms.append(cyl(FR * 0.85, 340 * sc, 22, 'meat2', oid=3, pattern=fiber_pattern(sc, 0.5)).xf(chain(T(10, 48, -80), Rz(math.pi / 2))))
    # 운동 신경: 위에서 내려와 섬유 위 끝판(신경근 접합부)
    ms.append(cyl(3.0, 110, 10, 'axon', oid=5).xf(T(-6, FR + 62, 4)))
    ms.append(sphere(1.0, 14, 'axon', oid=6).xf(chain(T(-6, FR + 3, 6), Sc(16, 5, 10))))
    for dxb, dzb in ((-9, 3), (5, 6), (-2, -2)):
        ms.append(sphere(2.6, 10, 'axon', oid=7).xf(T(-6 + dxb, FR + 5.5, 6 + dzb)))
    ms = [m.xf(Sc(NU)) for m in ms]
    for m in ms:
        if m.clip is not None: m.clip = ((-1, 0, 0), -XCUT * NU)
    fr = render(ms, cam, M, bg=bg); img = fr.col
    proj = lambda P: cam.proj(np.asarray(P, float) * NU)[0]
    # 잘린 끝면: 근원섬유(지름 약 1~2µm) 단면 점들
    for i in range(170):
        r = FR * 0.93 * math.sqrt(hash01(i, 11)); a = hash01(i, 12) * 2 * math.pi
        p = proj((XCUT - 0.3, r * math.cos(a), r * math.sin(a)))
        if 0 <= int(p[1]) < 479 and 0 <= int(p[0]) < 269: img[int(p[1]):int(p[1]) + 2, int(p[0]):int(p[0]) + 2] = (246, 160, 160) if i % 3 else (255, 210, 200)
    # 신경 신호 불꽃: 박마다 위에서 끝판까지(0~0.3박)
    if fb < 0.35:
        k = fb / 0.35; p = proj((-6, FR + 110 - 100 * k, 6))
        img[disc_mask(480, 270, p[0], p[1], 3)] = YL; star(img, p[0], p[1], 5)
    # 아세틸콜린 알갱이 + 섬유를 따라 퍼지는 신호 고리
    if 0.3 <= fb < 0.8:
        k = (fb - 0.3) / 0.5
        for i in range(10):
            a = hash01(i, 7) * math.pi; r = 6 + 14 * k
            p = proj((-6 + r * math.cos(a), FR + 2 - 3 * k, 6 + r * 0.3 * math.sin(a)))
            rect(img, p[0], p[1], p[0] + 2, p[1] + 2, (160, 240, 208))
    if fb >= 0.3:
        k = min(1.0, (fb - 0.3) / 0.7)
        for sg in (-1, 1):
            xw = -6 + sg * 150 * k
            if xw < XCUT: continue
            for a in np.linspace(-1.4, 1.4, 12):
                p = proj((xw, FR * math.sin(a) * 0.98, FR * math.cos(a)))
                if 0 <= int(p[1]) < 480 and 0 <= int(p[0]) < 270: img[int(p[1]), int(p[0])] = YL
    if cx.beat_since < 0.12:
        p = proj((-6, FR + 3, 6)); star(img, p[0], p[1], 3 + 50 * cx.beat_since)
    p = proj((-6, FR + 70, 4)); callout(img, '운동 신경', p[0], p[1], 150, 222)
    if b >= 2:
        p2 = proj((-6, FR + 3, 14)); callout(img, '아세틸콜린', p2[0], p2[1], 150, 352)
    return img

# =====================================================================
def draw3(cx):
    sid = cx.seg['id']; b = cx.u / cx.beat
    bg = background(cx.t)
    if sid in ('real', 'end'): img = draw_arm(cx, bg, ending=(sid == 'end'))
    elif sid == 'head': img = draw_head(cx, bg)
    elif sid == 'atp': img = draw_atp(cx, bg)
    elif sid == 'calc': img = draw_calc(cx, bg)
    elif sid == 'sarc': img = draw_sarc(cx, bg)
    else: img = draw_nerve(cx, bg)
    if sid in PAIN and b >= 1 and sid != 'sarc':
        chip_box(img, PAIN[sid], 135, 386, (60, 18, 24), (255, 200, 200), center=True)
    img[:150] = bg[:150]; img[404:] = bg[404:]
    img[150:151] = (58, 68, 102); img[403:404] = (58, 68, 102)
    hud(img, cx); banner(img, cx)
    if sid in ('real', 'end'): end_sign(img, 0.35)
    return img
