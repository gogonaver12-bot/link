"""체중계 편(2세대, 3D 도트). '체중계는 몸무게를 어떻게 잴까?'
단위 1 = 1mm(렌더는 1단위 = 10mm로 줄여 찍음), 실제 비율.
디지털(유리) 체중계: 유리판 300 x 300 x 6mm, 네 귀퉁이 받침 속 하프브리지 로드셀 34 x 34mm(50kg, 1.0mV/V, 1,000Ω),
  로드셀 4개를 한 휘트스톤 브리지로 묶어 증폭·24비트 ADC(HX711형: 이득 128, 1초 10번).
기계식 체중계: 바닥 300 x 300, 높이 55mm. 레버 4개(긴 레버 2개 207mm는 뒤 귀퉁이 받침에서 앞 가운데로, 짧은 레버 2개 157mm는
  앞 귀퉁이에서 긴 레버 위로). 발판 하중점은 받침에서 17mm → 끝에서는 힘 1/12(HowStuffWorks 1:12).
  레버 끝이 스프링 판을 누르면 스프링이 늘어남(훅의 법칙, 세기 k=10N/mm로 가정) → 꺾인 지렛대(벨 크랭크)가 아래 움직임을 옆으로 →
  톱니 막대(랙)가 작은 톱니(피니언, 반지름 3mm)를 돌려 눈금판이 돔(150kg = 한 바퀴).
쇳덩이: 철 60kg 정육면체 한 변 197mm(밀도 7.87).
비트 beats/s-scale 72bpm 10마디. CYCLE_BEATS=4(한 사이클 = 한 마디)."""
import numpy as np, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pix3d import *
from lab3d import *
from PIL import Image, ImageDraw, ImageFont

ENGINE3 = True
SCENE_Y = 120
NEXT_TEXT = '다음 원리: 전기 요금은 어떻게 셀까?'
BPM = 72.0
BEAT = 60 / BPM
REAL_PERIOD = 0.5          # 올라선 뒤 바늘·숫자가 자리 잡는 데 약 0.5초(가정). 느린 화면 1마디(3.33초) → 1/7
CYCLE_BEATS = 4

TC = {'dig': (40, 110, 200), 'lev': (200, 130, 30), 'spr': (40, 150, 120), 'rack': (160, 90, 40), 'cell': (104, 56, 108),
      'red': (200, 50, 60), 'blue': (40, 100, 200), 'ok': (62, 137, 72), 'chip': (30, 120, 110)}
SEGMENTS = [
    dict(id='real', bars=1, label='실제 속도', sub='유리 체중계 · 쇳덩이 60kg',
         caps=[(0, '0.6옴 차이로', '몸무게를 잰다?', 'A 0.6 ohm change = your weight?')]),
    dict(id='lever', bars=1, sub='바늘 체중계 · 덮개를 열면',
         caps=[(0, '바늘 체중계는', '레버 4개가 힘을 모은다', 'Needle scale: 4 levers gather the load'),
               (2, '끝은 받침에서', '12배 먼 곳', 'The tip is 12x farther from the pivot')],
         tags=[(0, 1, '긴 레버 1|LONG LEVER', TC['lev']), (1, 2, '긴 레버 2|LONG LEVER', TC['lev']),
               (2, 3, '짧은 레버 2개|SHORT LEVERS', TC['lev']), (3, 4, '스프링으로|TO THE SPRING', TC['spr'])]),
    dict(id='spring', bars=1, label='훅의 법칙', sub='스프링 · 15kg씩 올리면 (세기는 가정)',
         caps=[(0, '스프링은 무게만큼', '똑같이 늘어난다', 'Stretch is proportional to weight'),
               (2, '2배 무거우면', '2배 늘어난다', "Hooke's law: F = kx")],
         tags=[(0, 4, '스프링|MAIN SPRING', TC['spr'])]),
    dict(id='dial', bars=1, sub='꺾인 지렛대 · 톱니 막대 · 작은 톱니',
         caps=[(0, '늘어난 만큼', '톱니 막대가 밀리고', 'The stretch slides a rack'),
               (2, '작은 톱니가', '눈금판을 돌린다', 'A pinion turns the dial')],
         tags=[(0, 1, '꺾인 지렛대|BELL CRANK', TC['lev']), (1, 3, '톱니 막대|RACK', TC['rack']), (3, 4, '눈금판|DIAL', TC['ok'])]),
    dict(id='twist', bars=1, label='반전', sub='레버 하나를 옆에서 · 지렛대 원리',
         caps=[(0, '반전! 60kg인데', '스프링은 5kg만', 'Twist: the spring feels only 5 kg'),
               (2, '나머지 55kg은', '받침이 바닥으로', 'The pivots carry the other 55 kg')]),
    dict(id='digital', bars=1, label='디지털 체중계', sub='네 귀퉁이 · 로드셀 34mm',
         caps=[(0, '디지털은 스프링 대신', '귀퉁이 금속 4개', 'Digital: 4 metal load cells'),
               (2, '올라서면 금속이', '아주 살짝 휜다', 'The metal bends a tiny bit')],
         tags=[(0, 4, '로드셀 4개|4 LOAD CELLS', TC['cell'])]),
    dict(id='cell', bars=1, label='로드셀 단면', sub='휨은 200배 과장해서 그림',
         caps=[(0, '휘는 곳에 붙은', '지그재그 전선', 'A zigzag strain gauge'),
               (2, '늘어나면 길고 가늘어져', '저항이 커진다', 'Stretched wire = more resistance')],
         tags=[(0, 2, '스트레인 게이지|STRAIN GAUGE', TC['red']), (2, 3, '늘어남 +|TENSION', TC['red']), (3, 4, '줄어듦 -|COMPRESSION', TC['blue'])]),
    dict(id='bridge', bars=1, label='휘트스톤 브리지', sub='저항 4개 다리 회로 · 3.3V',
         caps=[(0, '60kg이면 1,000옴 중', '고작 0.6옴 변화', '60 kg: just 0.6 ohm of 1,000'),
               (2, '다리 회로가 그 차이를', '약 1mV로 바꾼다', 'The bridge turns it into ~1 mV')],
         tags=[(0, 2, '저항 변화|R +0.06%', TC['red']), (2, 4, '전압 차이|ABOUT 1 mV', TC['chip'])]),
    dict(id='adc', bars=1, label='1초에 10번', sub='증폭 128배 → 24비트 숫자',
         caps=[(0, '1mV를 128배 키워', '숫자로 바꾸고', 'Amplified 128x, then digitized'),
               (2, '1초에 10번 재서', '60.0kg!', '10 readings a second: 60.0 kg')],
         tags=[(0, 2, '증폭+ADC|AMP + 24-BIT ADC', TC['chip']), (2, 4, '표시|DISPLAY', TC['ok'])]),
    dict(id='end', bars=1, label='체중계', sub='바늘은 스프링 · 디지털은 휘는 금속'),
]
SFX = {
    'real': [(0.045, 'clunk', 1.0), (0.05, 'tick', 0.6), (0.09, 'tick', 0.5), (0.13, 'tick', 0.5), (0.25, 'click', 0.6),
             (0.5, 'whoosh', 0.6), (0.75, 'tick', 0.4)],
    'lever': [(0.0, 'clunk', 0.8), (0.25, 'clunk', 0.6), (0.5, 'clunk', 0.6), (0.75, 'tick', 0.7), (0.8, 'tick', 0.5), (0.85, 'tick', 0.5)],
    'spring': [(0.0, 'clunk', 0.7), (0.02, 'tick', 0.6), (0.25, 'clunk', 0.75), (0.27, 'tick', 0.6), (0.5, 'clunk', 0.8), (0.52, 'tick', 0.6),
               (0.75, 'clunk', 0.9), (0.77, 'tick', 0.6)],
    'dial': [(0.0, 'clunk', 0.7), (0.25, 'click', 0.7), (0.5, 'tick', 0.6), (0.5625, 'tick', 0.5), (0.625, 'tick', 0.5), (0.6875, 'tick', 0.5),
             (0.75, 'click', 0.9)],
    'twist': [(0.0, 'hit', 0.9), (0.25, 'tick', 0.7), (0.5, 'clunk', 0.9), (0.75, 'click', 0.7)],
    'digital': [(0.0, 'clunk', 0.9), (0.25, 'buzz', 0.4), (0.5, 'buzz', 0.4), (0.75, 'buzz', 0.5)],
    'cell': [(0.0, 'clunk', 0.7), (0.25, 'hiss', 0.5), (0.5, 'click', 0.6), (0.75, 'click', 0.6)],
    'bridge': [(0.0, 'buzz', 0.6), (0.25, 'tick', 0.6), (0.5, 'buzz', 0.7), (0.75, 'tick', 0.8)],
    'adc': [(k / 15, 'tick', 0.5) for k in range(15)] + [(0.5, 'click', 0.8), (0.75, 'click', 0.9)],
    'end': [(0.045, 'clunk', 0.8), (0.5, 'whoosh', 0.5), (0.75, 'tick', 0.4)],
}

# =====================================================================
# 재료
# =====================================================================
M = dict(MATS)
M.update({
    'cover': ramp('3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'e4e8f0', 'ffffff'),     # 기계식 덮개(흰 도장)
    'pan':   ramp('16181f', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),     # 바닥 판(아연 도금)
    'lever': ramp('2e1c06', '733e39', 'b86f50', 'd77643', 'feae34', 'fee761'),     # 레버(눈에 띄게 주황)
    'leverh': ramp('733e39', 'be4a2f', 'f77622', 'feae34', 'fee761', 'ffffff'),
    'spr':   ramp('193c3e', '265c42', '3e8948', '63c74d', 'a8f0a0', 'e8ffe0'),
    'rack':  ramp('3e2731', '733e39', 'b86f50', 'e4a672', 'ead4aa', 'fff4dc'),
    'dialm': ramp('3a4466', '8b9bb4', 'c0cbdc', 'e4e8f0', 'ffffff', 'ffffff'),
    'iron':  ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),     # 쇳덩이(주철)
    'pod':   ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'e4e8f0'),     # 귀퉁이 받침(검은 수지)
    'podon': ramp('124e89', '2f6db8', '0099db', '2ce8f5', '86c8f0', 'ffffff'),
    'cellm': ramp('16181f', '3a4466', '5a6988', '8b9bb4', 'c0cbdc', 'ffffff'),     # 로드셀(합금강)
    'gaugeR': ramp('3e2731', 'a22633', 'e43b44', 'f77622', 'feae34', 'fee761'),
    'gaugeB': ramp('0a1636', '124e89', '2f6db8', '0099db', '2ce8f5', '86c8f0'),
    'pcb':   ramp('04180c', '082a14', '10401e', '18582a', '24743a', '58b06a'),
    'chip':  ramp('08080c', '101016', '18181f', '22222a', '30303a', '585866'),
    'lcd':   ramp('0b1a14', '10261c', '173826', '1e4a30', '2a6040', '3e8048'),
    'housing': ramp('181425', '262b44', '3a4466', '5a6988', '8b9bb4', 'c0cbdc'),
    'rubber': ramp('08080c', '101016', '18181f', '22222a', '30303a', '50505c'),
    'floorw': ramp('1c0f08', '2e1a0e', '3e2731', '5a3a3a', '733e39', '8b5a4a'),
    'gold':  ramp('3a2804', '7a5410', 'b8861c', 'e6b432', 'ffd862', 'fff4c0'),
})
M['_shiny'] = set(MATS['_shiny']) | {'iron', 'cellm', 'cover', 'gold'}
BG = hx('0b0e1c')

def eo(f, p=2.2):
    f = min(1.0, max(0.0, f)); return 1 - (1 - f) ** p
def clamp01(f): return min(1.0, max(0.0, f))
def sm(f): f = clamp01(f); return f * f * (3 - 2 * f)

# =====================================================================
# 치수·물리(mm, kg)
# =====================================================================
G = 9.80665
K_SPR = 10.0                 # 스프링 세기 N/mm (가정)
RATIO = 207.0 / 17.0         # 레버 비 약 1:12
CUBE = 197.0                 # 철 60kg 정육면체 한 변
def stretch(W): return W * G / RATIO / K_SPR          # 스프링 늘어남(mm): 60kg → 4.83mm
def rack_tr(s): return s * 18.4 / 12.0                 # 벨 크랭크 12mm : 18.4mm
def dial_ang(s): return rack_tr(s) / 3.0               # 피니언 반지름 3mm(라디안)
# 기계식
LP_L = [(-125.0, -125.0), (125.0, -125.0)]             # 긴 레버 받침(뒤 귀퉁이)
NOSE = (0.0, 40.0)
LP_S = [(-125.0, 125.0), (125.0, 125.0)]               # 짧은 레버 받침(앞 귀퉁이)
Y_LEV = 12.0; Y_SLEV = 18.0
DIAL_C = (0.0, 95.0); DIAL_R = 45.0; DIAL_Y = 47.0
# 디지털
GLASS_Y0, GLASS_Y1 = 20.0, 26.0
PODS = [(-118.0, -118.0), (118.0, -118.0), (-118.0, 118.0), (118.0, 118.0)]
LCD_Z = 108.0

# =====================================================================
# 카메라(breaker와 같은 방식: mm로 쓰고 렌더 때 1/10)
# =====================================================================
US = 0.1
def oshot(target, yaw, elev, half, dist=3000.0):
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y) * math.cos(e), math.sin(e), math.cos(y) * math.cos(e)])
    fov = 2 * math.degrees(math.atan(half / dist))
    return (tuple(np.asarray(target, float) + d * dist), tuple(target), fov)
def frame_shot(cx_, cy_, cz_, ppu, yaw=0, elev=0, sy=280):
    """(cx_, cy_, cz_) 지점이 화면 원본 y=sy에 오게(1mm = ppu칸)."""
    dy = (sy - 240) / ppu / max(0.3, math.cos(math.radians(elev)))
    return oshot((cx_, cy_ + dy, cz_), yaw, elev, 240.0 / ppu)
def tmod(t): return t % (4 * BEAT)
def drift(sh, t, ax=1.2, ay=0.8):
    e, tg, fv = sh; ph = 2 * math.pi * tmod(t) / (4 * BEAT)
    o = np.array([ax * math.sin(ph), ay * math.sin(2 * ph + 1.0), 0.0])
    return (tuple(np.asarray(e) + o), tuple(np.asarray(tg) + o), fv)
def cam_lerp(a, b, k):
    return (tuple(lerp(a[0], b[0], k)), tuple(lerp(a[1], b[1], k)), float(lerp(a[2], b[2], k)))
def camof(sh): return Cam(np.asarray(sh[0], float) * US, np.asarray(sh[1], float) * US, fov=sh[2])
_USM = Sc(US)
def rend(ms, cam): return render([m.xf(_USM) for m in ms if m is not None], cam, M, bg=BG)
def P2(cam, p):
    s, _ = cam.proj(np.asarray(p, float) * US); return float(s[0]), float(s[1])

# =====================================================================
# 2D 도구(270 해상도, Galmuri 도트 글꼴) — breaker와 같은 모양
# =====================================================================
_FT = {}; _GM = {}
FONTD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts')
def _glyphs(s, size):
    key = (s, size)
    if key in _GM: return _GM[key]
    f = _FT.get(size)
    if f is None:
        fn = 'Galmuri11-Bold.ttf' if size % 11 == 0 else 'Galmuri9.ttf'
        f = _FT[size] = ImageFont.truetype(os.path.join(FONTD, fn), size)
    im = Image.new('L', (len(s) * size + 8, size + 8), 0); d = ImageDraw.Draw(im); d.fontmode = '1'
    if size == 11:
        import re as _re
        fr_ = _FT.get('r11') or _FT.setdefault('r11', ImageFont.truetype(os.path.join(FONTD, 'Galmuri11.ttf'), 11))
        xx = 1
        for run in _re.findall(r'\d+|\D+', s):
            if run[0].isdigit():
                d.text((xx, 0), run, font=fr_, fill=255); d.text((xx + 1, 0), run, font=fr_, fill=255); xx += d.textlength(run, font=fr_) + 1
            else:
                d.text((xx, 0), run, font=f, fill=255); xx += d.textlength(run, font=f)
    else:
        d.text((1, 0), s, font=f, fill=255)
    a = np.asarray(im) > 110
    ys, xs = np.nonzero(a)
    if len(xs): ys = ys - ys.min(); xs = xs - xs.min()
    _GM[key] = (ys, xs); return ys, xs

def ptext(img, s, x, y, col, size=11, box=True, center=False, border=None):
    ys, xs = _glyphs(s, size)
    if len(xs) == 0: return 0
    w = xs.max() + 1; h = ys.max() + 1
    x = int(round(x - (w / 2 if center else 0))); y = int(round(y))
    H, W = img.shape[:2]
    x = int(min(max(x, 6), W - w - 6)); y = int(min(max(y, 5), H - h - 5))
    col = np.asarray(col, float)
    if box:
        bc = col * 0.7 if border is None else np.asarray(border, float)
        img[y - 4:y + h + 4, x - 5:x + w + 5] = INK
        img[y - 3:y + h + 3, x - 4:x + w + 4] = bc
        img[y - 2:y + h + 2, x - 3:x + w + 3] = hx('0e1222')
    else:
        for (oy, ox) in ((1, 0), (0, 1), (1, 1), (-1, 0), (0, -1)):
            Y = ys + y + oy; X = xs + x + ox; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W); img[Y[ok], X[ok]] = INK
    Y = ys + y; X = xs + x; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W)
    img[Y[ok], X[ok]] = col
    return w

def callout(img, s, tx, ty, px, py, col, size=11):
    n = int(max(abs(px - tx), abs(py - ty))) + 1
    for o in ((1, 0), (0, 1), (0, 0)):
        c_ = INK if o != (0, 0) else np.asarray(col, float)
        for i in range(n + 1):
            k = i / max(n, 1); x = int(round(tx + (px - tx) * k)) + o[0]; y = int(round(ty + (py - ty) * k)) + o[1]
            if 0 <= x < img.shape[1] and 0 <= y < img.shape[0]: img[y, x] = c_
    if 2 <= px < img.shape[1] - 2 and 2 <= py < img.shape[0] - 2:
        img[int(py) - 2:int(py) + 3, int(px) - 2:int(px) + 3] = INK
        img[int(py) - 1:int(py) + 2, int(px) - 1:int(px) + 2] = col
    ptext(img, s, tx, ty - 7, col, size, box=True, center=True)

def star(img, x, y, r, col=None, ink=True):
    col = hx('fee761') if col is None else col
    H, W = img.shape[:2]; x = int(round(x)); y = int(round(y)); r = int(round(r))
    def P(xx, yy, c_):
        if 0 <= xx < W and 0 <= yy < H: img[yy, xx] = c_
    for c_, g in (((INK, 1), (col, 0)) if ink else ((col, 0),)):
        for k in range(-r - g, r + g + 1):
            for t in range(-g, g + 1):
                P(x + k, y + t, c_); P(x + t, y + k, c_)
        rd = max(1, r // 2)
        for k in range(-rd - g, rd + g + 1):
            P(x + k, y + k, c_); P(x + k, y - k, c_)
    P(x, y, WHT)

def burst(img, x, y, k, col=None, n=8, r0=3, r1=11):
    col = hx('fee761') if col is None else col
    r = r0 + (r1 - r0) * k
    for a in np.linspace(0, 2 * math.pi, n, endpoint=False):
        line2(img, x + 0.45 * r * math.cos(a), y + 0.45 * r * math.sin(a), x + r * math.cos(a), y + r * math.sin(a), col)

def thick_arrow(img, x0, y0, x1, y1, col, head=5):
    for o in ((1, 1), (1, 0), (0, 1)):
        arrow2(img, x0 + o[0], y0 + o[1], x1 + o[0], y1 + o[1], INK, head, 1)
    arrow2(img, x0, y0, x1, y1, col, head, 1)
    if abs(y1 - y0) >= abs(x1 - x0): arrow2(img, x0 - 1, y0, x1 - 1, y1, col, head, 1)
    else: arrow2(img, x0, y0 - 1, x1, y1 - 1, col, head, 1)

def fat_arrow(img, x, y0, y1, w, col):
    """세로 굵은 화살표(힘 크기). y0 → y1 방향."""
    x = int(round(x)); y0 = int(round(y0)); y1 = int(round(y1)); s = 1 if y1 >= y0 else -1
    L = abs(y1 - y0)
    if L < 3: return
    hw = max(1, w // 2); hd = min(L, max(4, w + 2))
    ys = sorted([y0, y1 - s * hd])
    img[ys[0] - 1:ys[1] + 2, x - hw - 1:x + hw + 2] = INK
    for k in range(hd + 1):
        yy = y1 - s * k; r = int(round((hd - k) * (hw + 3) / hd)) if hd else 0
        r = max(r, 0)
        img[yy - 1:yy + 2, x - (hw + 3 - r) - 1:x + (hw + 3 - r) + 2] = INK
    img[ys[0]:ys[1] + 1, x - hw:x + hw + 1] = col
    for k in range(hd + 1):
        yy = y1 - s * k; ww = int(round((hw + 3) * k / hd)) if hd else 0
        img[yy, x - ww:x + ww + 1] = col
    img[ys[0]:ys[1] + 1, x - hw:x - hw + 1] = np.minimum(255, np.asarray(col, float) * 1.25 + 30)

def bg_dots(fr, t):
    H, W = fr.col.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]; o = int(14 * tmod(t) / (4 * BEAT))
    m = (fr.oid == 0) & (((xx + o) % 14) == 0) & (((yy + o // 2) % 14) == 0)
    fr.col[m] = hx('1c2442')

def accent(cx): return math.exp(-cx.beat_since / 0.09)

def panel(img, x0, y0, w, h, border=None, fill=None):
    x0, y0, w, h = int(x0), int(y0), int(w), int(h)
    img[y0 - 2:y0 + h + 2, x0 - 2:x0 + w + 2] = INK
    img[y0 - 1:y0 + h + 1, x0 - 1:x0 + w + 1] = hx('3a4466') if border is None else border
    img[y0:y0 + h, x0:x0 + w] = hx('0e1222') if fill is None else fill

SEG7 = {'0': 'abcdef', '1': 'bc', '2': 'abged', '3': 'abgcd', '4': 'fgbc', '5': 'afgcd', '6': 'afgedc', '7': 'abc', '8': 'abcdefg', '9': 'abfgcd', '-': 'g', ' ': ''}
def seg7(img, x, y, s, u=2, col=None, off=None):
    """7세그먼트 숫자(LCD). u = 획 두께 칸. 글자 크기 4u x 7u."""
    col = hx('fee761') if col is None else np.asarray(col, float)
    off = hx('17301f') if off is None else off
    W_, H_ = 4 * u, 7 * u; xx = int(x)
    for ch in s:
        if ch == '.':
            img[int(y) + H_ - u:int(y) + H_, xx:xx + u] = col; xx += 2 * u; continue
        on = SEG7.get(ch, '')
        segs = {'a': (xx + u, y, 2 * u, u), 'g': (xx + u, y + 3 * u, 2 * u, u), 'd': (xx + u, y + 6 * u, 2 * u, u),
                'f': (xx, y + u, u, 2 * u), 'b': (xx + 3 * u, y + u, u, 2 * u), 'e': (xx, y + 4 * u, u, 2 * u), 'c': (xx + 3 * u, y + 4 * u, u, 2 * u)}
        for k, (sx, sy, sw, sh) in segs.items():
            img[int(sy):int(sy) + sh, int(sx):int(sx) + sw] = col if k in on else off
        xx += W_ + u
    return xx

def dashed_poly(img, pts, col, t=0.0, dash=3):
    o = int(t * 10)
    for i in range(len(pts)):
        a = pts[i]; b = pts[(i + 1) % len(pts)]
        n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1]))) + 1
        for k in range(n + 1):
            if ((k + o) // dash) % 2: continue
            f = k / max(n, 1); x = int(round(a[0] + (b[0] - a[0]) * f)); y = int(round(a[1] + (b[1] - a[1]) * f))
            if 0 <= x < img.shape[1] and 0 <= y < img.shape[0]: img[y, x] = col

def helix(fr, base, top, radius, turns, ca=None, cb=None, n=160, thick=1):
    """스프링(3D 나선) 선. base, top = mm 좌표."""
    ca = hx('a8f0a0') if ca is None else ca; cb = hx('265c42') if cb is None else cb
    a = np.asarray(base, float); b = np.asarray(top, float)
    tt = np.linspace(0, 1, n); ang = tt * 2 * math.pi * turns
    P = a[None] * (1 - tt[:, None]) + b[None] * tt[:, None]
    P[:, 0] += radius * np.cos(ang); P[:, 2] += radius * np.sin(ang)
    front = np.sin(ang) > 0
    for back in (True, False):
        for j in range(n - 1):
            if front[j] == back: continue
            p0 = P[j] * US; p1 = P[j + 1] * US
            col = ca if front[j] else cb
            line3(fr, p0, p1, INK if False else col, depth=not front[j])
            if thick > 1 and front[j]:
                q0 = p0.copy(); q1 = p1.copy(); q0[1] -= 0.06; q1[1] -= 0.06
                line3(fr, q0, q1, col, depth=False)

# =====================================================================
# 모양: 공통
# =====================================================================
def bar_between(p0, p1, w, h, mat, oid, **kw):
    """p0→p1(3D) 방향으로 놓인 각재(폭 w = 수평, 높이 h)."""
    p0 = np.asarray(p0, float); p1 = np.asarray(p1, float); v = p1 - p0; L = np.linalg.norm(v)
    yaw = math.atan2(-v[2], v[0]); pitch = math.atan2(v[1], math.hypot(v[0], v[2]))
    m = box(L, h, w, mat, oid=oid, **kw)
    return m.xf(chain(T(*((p0 + p1) / 2)), Ry(yaw), Rz(pitch)))

def iron_pat(Pw):
    q = np.floor(Pw / (US * 6.0))
    h = np.sin(q[:, 0] * 12.9898 + q[:, 1] * 78.233 + q[:, 2] * 37.719) * 43758.5453 % 1.0
    return np.where(h > 0.86, -1, 0)
def tile_pat(Pw):
    t = 100.0 * US; w = 1.6 * US
    gx = (np.abs(((Pw[:, 0] / t) + 0.5) % 1 - 0.5) * t < w) | (np.abs(((Pw[:, 2] / t) + 0.5) % 1 - 0.5) * t < w)
    q = np.floor(Pw[:, 0] / t) + np.floor(Pw[:, 2] / t)
    return np.where(gx, -2, np.where(q % 2 == 0, 0, -1))
def floor_mesh():
    return box(1400, 2, 1400, 'floor', oid=900, outline=False, pattern=tile_pat).xf(T(0, -1, 0))
def iron_cube(y0, x=0.0, z=0.0, oid=300):
    ms = [box(CUBE, CUBE, CUBE, 'iron', oid=oid, pattern=iron_pat).xf(T(x, y0 + CUBE / 2, z))]
    ms.append(box(CUBE * 0.36, 10, 22, 'iron', oid=oid + 1).xf(T(x, y0 + CUBE + 5, z)))       # 손잡이 받침
    ms.append(box(CUBE * 0.22, 14, 12, 'iron', oid=oid + 2).xf(T(x, y0 + CUBE + 17, z)))
    return ms

def gear_poly(r, n, depth=0.6):
    pts = []
    for k in range(n * 4):
        a = 2 * math.pi * k / (n * 4); rr = r if (k % 4) in (1, 2) else r - depth
        pts.append((rr * math.cos(a), rr * math.sin(a)))
    return pts

# =====================================================================
# 기계식 체중계
# =====================================================================
_ST = {}
def mech_static(cover=False):
    key = ('ms', cover)
    if key in _ST: return _ST[key]
    ms = []
    for (x, z) in ((-132, -132), (132, -132), (-132, 132), (132, 132)):
        ms.append(cyl(9, 4, 12, 'rubber', y0=0, oid=101).xf(T(x, 0, z)))
    ms.append(box(296, 2, 296, 'pan', oid=100).xf(T(0, 5, 0)))
    # 바닥 판 테두리(턱)
    for (sx, sz, x, z) in ((296, 2, 0, -147), (296, 2, 0, 147), (2, 296, -147, 0), (2, 296, 147, 0)):
        ms.append(box(sx, 14, sz, 'pan', oid=103).xf(T(x, 12, z)))
    for (x, z) in LP_L + LP_S:
        ms.append(box(16, 5, 16, 'dark', oid=102).xf(T(x, 8.5, z)))
    # 스프링 받침(아치): 기둥 2 + 윗보
    for sx in (-17, 17):
        ms.append(box(4, 44, 10, 'steel', oid=110).xf(T(sx, 28, NOSE[1])))
    ms.append(box(38, 4, 10, 'steel', oid=110).xf(T(0, 50, NOSE[1])))
    # 벨 크랭크 받침, 피니언 받침
    ms.append(box(5, 10, 6, 'steel', oid=111).xf(T(-20, 11, 50)))
    ms.append(box(5, 10, 6, 'steel', oid=111).xf(T(-20, 11, 84)))
    ms.append(box(6, 28, 6, 'steel', oid=112).xf(T(14, 20, 95)))
    ms.append(box(18, 3, 6, 'steel', oid=112).xf(T(6, 34 + 4, 95)))
    _ST[key] = ms
    return ms

def lever_pts(s):
    """레버 4개 (받침, 끝) 3D 좌표. s = 스프링 늘어남(mm)."""
    out = []
    for (x, z) in LP_L:
        out.append(((x, Y_LEV + 1, z), (NOSE[0] - 4 * np.sign(x), Y_LEV - s, NOSE[1] - 4)))
    for i, (x, z) in enumerate(LP_S):
        tx, tz = (-30.3 if x < 0 else 30.3), 0.0
        out.append(((x, Y_SLEV + 1, z), (tx, Y_SLEV - s * 156.8 / 207.0, tz)))
    return out

def load_points(s):
    pts = []
    for (p0, p1) in lever_pts(s):
        p0 = np.asarray(p0); p1 = np.asarray(p1); v = p1 - p0; v = v / np.linalg.norm(v)
        pts.append(p0 + v * 17.0)
    return pts

def mech_dyn(s, hl=(), cover=False, clip_dial=False, show_hangers=True, parts=('lev', 'nose', 'crank', 'rack', 'dial')):
    ms = []
    for k, (p0, p1) in enumerate(lever_pts(s)):
        if 'lev' not in parts: break
        mat = 'leverh' if k in hl else 'lever'
        ms.append(bar_between(p0, p1, 12, 6, mat, 120 + k))
    # 하중점 받침(발판 다리)
    if show_hangers:
        for k, p in enumerate(load_points(s)):
            top = 53.0 - s / RATIO
            ms.append(box(5, top - (p[1] + 3), 5, 'alu', oid=130 + k).xf(T(p[0], (top + p[1] + 3) / 2, p[2])))
    # 코 판(스프링 판)
    ms.append(box(30, 3, 14, 'steel', oid=140).xf(T(0, Y_LEV - s - 1.0, NOSE[1])))
    if 'crank' not in parts: return ms
    # 벨 크랭크: 축(z방향) + 팔 A(z=46, 코 판 위로) + 팔 B(z=90.8, 위로)
    a = s / 12.0
    piv = np.array([-20.0, 16.0])
    Rm = Rz(-a)
    ms.append(cyl(1.5, 50, 10, 'steel', y0=0, oid=150).xf(chain(T(piv[0], piv[1], 44.0), Rx(math.pi / 2))))
    ms.append(box(14, 2.4, 3, 'steel', oid=151).xf(chain(T(piv[0], piv[1], 46.0), Rm, T(6.5, 0, 0))))
    ms.append(box(2.4, 19, 3, 'steel', oid=152).xf(chain(T(piv[0], piv[1], 90.8), Rm, T(0, 9.2, 0))))
    # 톱니 막대
    tr = rack_tr(s)
    def rpat(Pw, tr=tr):
        return np.where(((Pw[:, 0] / US - tr) % 2.0) < 1.0, -1, 0)
    ms.append(box(36, 3, 2.4, 'rack', oid=160, pattern=rpat).xf(T(-2 + tr, 34.0, 90.8)))
    # 피니언 + 축 + 눈금판
    th = dial_ang(s)
    ms.append(extrude(gear_poly(3.0, 10), 4, 'brass', oid=161).xf(chain(T(DIAL_C[0], 34.0, DIAL_C[1]), Ry(th), Rx(-math.pi / 2))))
    ms.append(cyl(0.8, 12, 8, 'steel', y0=0, oid=162).xf(T(DIAL_C[0], 35.0, DIAL_C[1])))
    def dpat(Pw, th=th):
        x = Pw[:, 0] / US - DIAL_C[0]; z = Pw[:, 2] / US - DIAL_C[1]
        r = np.hypot(x, z); ang = (np.degrees(np.arctan2(z, x) + th)) % 360
        tick = (r > DIAL_R - 7) & ((ang % 12) < 2.2)
        big = (r > DIAL_R - 13) & ((ang % 60) < 3.0)
        red = (r > DIAL_R - 4) & (ang > 336)
        return np.where(big | tick, -3, np.where(red, -2, 0))
    if 'needle' in parts:
        ms.append(box(26, 1.2, 2.0, 'red', oid=164).xf(chain(T(DIAL_C[0], 47.5, DIAL_C[1]), Ry(-th + math.pi / 2), T(9, 0, 0))))
        ms.append(cyl(2.2, 2.0, 10, 'steel', y0=0, oid=165).xf(T(DIAL_C[0], 46.5, DIAL_C[1])))
        return ms
    dial = cyl(DIAL_R, 1.0, 40, 'dialm', y0=0, oid=163, pattern=dpat)
    if clip_dial: dial.clip = ((0, 0, -1), -(DIAL_C[1] + 4.0) * US); dial.cap = 'pan'
    ms.append(dial.xf(T(DIAL_C[0], DIAL_Y, DIAL_C[1])))
    if cover: ms += cover_meshes(-s / RATIO)
    return ms

def cover_meshes(dy=0.0, cut=True):
    ms = []
    y = 54.0 + dy
    if cut:   # 앞 왼쪽(x<0, z>0) 사분면을 잘라냄
        ms.append(box(300, 2, 150, 'cover', oid=170).xf(T(0, y, -75)))
        ms.append(box(150, 2, 150, 'cover', oid=170).xf(T(75, y, 75)))
        ms.append(box(300, 33, 1.5, 'cover', oid=171).xf(T(0, y - 16.5, -149.25)))
        ms.append(box(1.5, 33, 300, 'cover', oid=171).xf(T(149.25, y - 16.5, 0)))
        ms.append(box(150, 33, 1.5, 'cover', oid=172).xf(T(75, y - 16.5, 149.25)))
        ms.append(box(1.5, 33, 150, 'cover', oid=172).xf(T(-149.25, y - 16.5, -75)))
        ms.append(box(42, 0.6, 30, 'black', oid=173).xf(T(21, y + 1.3, 112)))
    return ms

# =====================================================================
# 디지털(유리) 체중계
# =====================================================================
def digi_static(lit=(), cut_pod=None):
    key = ('ds', tuple(lit), cut_pod)
    if key in _ST: return _ST[key]
    ms = []
    for k, (x, z) in enumerate(PODS):
        ms.append(cyl(17, 6, 16, 'rubber', y0=0, oid=200 + k).xf(T(x, 0, z)))
        mat = 'podon' if k in lit else 'pod'
        pod = cyl(24, 13, 20, mat, y0=6, oid=210 + k)
        if cut_pod == k: pod.clip = ((1, 0, 0), x * US); pod.cap = 'chip'
        ms.append(pod.xf(T(x, 0, z)))
        if cut_pod == k:
            ms.append(box(34, 7, 34, 'cellm', oid=220 + k).xf(T(x + 2, 12.5, z)))
    # 전자 상자 + LCD(앞 가운데)
    ms.append(box(76, 11, 34, 'housing', oid=230).xf(T(0, 13.5, LCD_Z)))
    ms.append(box(52, 0.8, 20, 'lcd', oid=231).xf(T(0, 19.4, LCD_Z)))
    _ST[key] = ms
    return ms

def glass_overlay(img, cam, dy=0.0, cut=True, t=0.0):
    """유리판: 투명하게(테두리선 + 옅은 푸른 기운 + 반사 줄)."""
    y1 = GLASS_Y1 + dy; y0 = GLASS_Y0 + dy
    C = [(-150, -150), (150, -150), (150, 150), (-150, 150)]
    top = [P2(cam, (x, y1, z)) for (x, z) in C]
    bot = [P2(cam, (x, y0, z)) for (x, z) in C]
    H, W = img.shape[:2]
    from PIL import Image as _I, ImageDraw as _D
    mk = _I.new('L', (W, H), 0); dd = _D.Draw(mk); dd.polygon([tuple(p) for p in top], fill=255)
    m = np.asarray(mk) > 0
    if cut:   # 잘라낸 앞 왼쪽 사분면은 유리 없음
        q = [P2(cam, (x, y1, z)) for (x, z) in ((-150, 0), (0, 0), (0, 150), (-150, 150))]
        mk2 = _I.new('L', (W, H), 0); _D.Draw(mk2).polygon([tuple(p) for p in q], fill=255)
        m &= ~(np.asarray(mk2) > 0)
    img[m] = img[m] * 0.82 + np.array([60, 130, 190]) * 0.18
    # 반사 줄(대각선 두 줄, 천천히 흐름)
    yy, xx = np.mgrid[0:H, 0:W]
    o = (tmod(t) / (4 * BEAT)) * 40
    band = (((xx + yy * 0.5 + o) % 70) < 3) & m
    img[band] = img[band] * 0.6 + np.array([200, 235, 255]) * 0.4
    # 테두리(유리 두께)
    edge = hx('86c8f0')
    if cut:
        segs = [((-150, -150), (150, -150)), ((150, -150), (150, 150)), ((150, 150), (0, 150)), ((0, 150), (0, 0)), ((0, 0), (-150, 0)), ((-150, 0), (-150, -150))]
    else:
        segs = [((-150, -150), (150, -150)), ((150, -150), (150, 150)), ((150, 150), (-150, 150)), ((-150, 150), (-150, -150))]
    for (a, b) in segs:
        for yy_ in (y1, y0):
            pa = P2(cam, (a[0], yy_, a[1])); pb = P2(cam, (b[0], yy_, b[1]))
            line2(img, pa[0], pa[1], pb[0], pb[1], edge if yy_ == y1 else hx('2f6db8'))
    for (x, z) in ([(150, 150), (0, 150), (0, 0), (-150, 0)] if cut else [(150, 150), (-150, 150)]):
        pa = P2(cam, (x, y1, z)); pb = P2(cam, (x, y0, z)); line2(img, pa[0], pa[1], pb[0], pb[1], edge)
    return m

def wires(img, cam, glow=0.0, t=0.0, which=(0, 1, 2, 3)):
    """로드셀 → 전자 상자 전선(유리 밑에 붙어 있음)."""
    cols = [hx('e43b44'), hx('c0cbdc'), hx('262b44')]
    for k in which:
        x, z = PODS[k]
        path = [(x, 17.5, z), (x * 0.45, 17.5, z * 0.45 + 20), (0.0, 17.5, LCD_Z - 17)]
        for j, c_ in enumerate(cols):
            off = (j - 1) * 1.6
            pts = [P2(cam, (p[0] + off, p[1], p[2])) for p in path]
            for i in range(len(pts) - 1):
                line2(img, *pts[i], *pts[i + 1], c_)
        if glow > 0.05:
            pts = [P2(cam, p) for p in path]
            L = [math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1)]
            tot = sum(L); o = (tmod(t) * 60) % 10
            d = o
            while d < tot:
                acc = 0
                for i in range(len(L)):
                    if d <= acc + L[i]:
                        f = (d - acc) / L[i]; x_ = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f; y_ = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f
                        xi, yi = int(round(x_)), int(round(y_))
                        if 1 <= xi < 268 and 1 <= yi < 478:
                            img[yi - 1:yi + 2, xi - 1:xi + 2] = INK; img[yi:yi + 2, xi:xi + 2] = hx('fee761')
                        break
                    acc += L[i]
                d += 10

def lcd_digits(img, cam, txt, dy=0.0, col=None):
    x, y = P2(cam, (0, 19.8 + dy, LCD_Z))
    w = len(txt.replace('.', '')) * 5 * 1 + 2
    seg7(img, x - w / 2, y - 3, txt, 1, col if col is not None else hx('a8f0a0'), off=hx('1e4a30'))

def reading_text(W):
    return f'{W:4.1f}' if W >= 0.05 else ' 0.0'

# =====================================================================
# 장면: 실제 속도(유리 체중계 + 쇳덩이)
# =====================================================================
SH_REAL = frame_shot(0, 70, 0, 0.62, yaw=-45, elev=30, sy=300)
HOVER = 70.0
def real_state(u):
    """(쇳덩이 높이 mm, 표시 kg, 눌린 정도 0~1). 한 마디(3.333초) 주기, 끝 = 처음."""
    L = 4 * BEAT
    u = u % L
    t_land = 0.12
    if u < t_land:
        h = HOVER * (1 - (u / t_land) ** 2); load = 0.0; W = 0.0
    elif u < 2 * BEAT:
        h = 0.0; tt = u - t_land
        load = 1.0
        W = 60.0 * (1 - math.exp(-tt / 0.07)) if tt < 0.4 else 60.0
    else:
        tt = u - 2 * BEAT
        h = HOVER * eo(tt / 0.3, 2.0); load = 0.0 if tt > 0.05 else 1 - tt / 0.05
        W = max(0.0, 60.0 * (1 - tt / 0.18)) if tt < 0.18 else 0.0
    bob = 0.0
    if u >= 2 * BEAT + 0.3: bob = 3.0 * math.sin(2 * math.pi * (u - 2 * BEAT - 0.3) / (4 * BEAT - 2 * BEAT - 0.3 + 0.12) * 0.5)
    return h + bob * 0, W, load

def lcd_number(W, tt):
    """숫자 표시: 오르는 중엔 끝자리가 흔들림."""
    if W < 0.05: return ' 0.0'
    if W < 59.95:
        return f'{W:4.1f}'
    return '60.0'

def draw_real(cx, u=None):
    t = cx.t; u = cx.u if u is None else u
    h, W, load = real_state(u)
    cam = camof(drift(SH_REAL, t, 1.5, 1.0))
    lit = (0, 1, 2, 3) if (load > 0.5 and (u % (4 * BEAT)) < 2 * BEAT) else ()
    ms = list(digi_static(lit)) + iron_cube(GLASS_Y1 + h, 0, -30) + [floor_mesh()]
    fr = rend(ms, cam); bg_dots(fr, t); img = fr.col
    wires(img, cam, glow=1.0 if lit else 0.0, t=t)
    glass_overlay(img, cam, 0.0, True, t)
    lcd_digits(img, cam, reading_text(W))
    # 박 강세
    a = accent(cx); bi = int(round((u - cx.beat_since) / cx.beat)) % 4
    uu = u % (4 * BEAT)
    if 0.12 <= uu < 0.5:
        k = (uu - 0.12) / 0.38
        for (x, z) in PODS:
            px, py = P2(cam, (x, 20, z)); burst(img, px, py, k, n=8, r0=4, r1=12)
        gx, gy = P2(cam, (0, GLASS_Y1, -30 + CUBE / 2)); star(img, gx, gy, 3 + 6 * (1 - k))
    elif bi == 1 and a > 0.1:
        lx, ly = P2(cam, (0, 20, LCD_Z)); star(img, lx, ly - 6, 2 + 5 * a)
    elif bi == 2 and a > 0.1:
        cx_, cy_ = P2(cam, (0, GLASS_Y1 + h + CUBE + 20, -30)); star(img, cx_, cy_, 2 + 5 * a)
    elif bi == 3 and a > 0.1:
        for (x, z) in PODS[2:3]:
            px, py = P2(cam, (x, 20, z)); star(img, px, py, 2 + 4 * a, hx('2ce8f5'))
    # 큰 숫자 판(오른쪽 아래)
    panel(img, 180, 338, 78, 36, border=hx('3e8948'), fill=hx('10261c'))
    seg7(img, 186, 343, reading_text(W), 3, hx('a8f0a0'), off=hx('173826'))
    ptext(img, 'kg', 247, 362, hx('a8f0a0'), 9, box=False)
    # 이름표
    cx2, cy2 = P2(cam, (0, GLASS_Y1 + h + CUBE * 0.55, -30 + CUBE / 2))
    ptext(img, '쇳덩이 60kg', cx2, cy2 - 6, WHT, 11, box=True, center=True, border=hx('8b9bb4'))
    px, py = P2(cam, (PODS[2][0], 20, PODS[2][1]))
    callout(img, '로드셀', 40, 388, px, py, hx('2ce8f5'))
    cx.tag_xy = None
    return img

# =====================================================================
# 장면: 바늘 체중계 레버(덮개 없음)
# =====================================================================
SH_LEV = frame_shot(0, 20, 0, 0.82, yaw=-45, elev=30, sy=290)
def slow_W(cx, wmax=60.0):
    """느린 속도로 올라서기: 한 마디 동안 0 → 60kg(살짝 넘쳤다 자리 잡음)."""
    f = cx.u / cx.seg_len
    tt = f * REAL_PERIOD   # 실제 시간(한 마디 = 실제 0.5초)
    return wmax * (1 - math.exp(-tt / 0.10) * math.cos(2 * math.pi * tt / 0.32)) if tt < 0.5 else wmax

def seg_db(cx):
    return 4 * (cx.cyc + cx.ph) if cx.ep.m.CYCLE_BEATS == 4 else cx.u / cx.beat

def draw_lever(cx):
    t = cx.t; db = cx.u / cx.beat; a = accent(cx)
    bi = int(round((cx.u - cx.beat_since) / cx.beat))
    W = 60.0 * eo(min(1.0, db / 3.2), 1.6)
    s = stretch(W)
    hl = {0: (0,), 1: (1,), 2: (2, 3), 3: (0, 1, 2, 3)}.get(min(3, bi), ())
    cam = camof(drift(SH_LEV, t, 1.5, 1.0))
    ms = [m for m in mech_static() if m.oid not in (111, 112)] + mech_dyn(s, hl=hl, parts=('lev', 'nose')) + [floor_mesh()]
    fr = rend(ms, cam); bg_dots(fr, t); img = fr.col
    # 덮개 윤곽(점선) — 덮개는 떼어 둠
    dyc = -s / RATIO
    top = [P2(cam, (x, 55 + dyc, z)) for (x, z) in ((-150, -150), (150, -150), (150, 150), (-150, 150))]
    dashed_poly(img, top, hx('8b9bb4'), t)
    helix(fr, (0, Y_LEV - s + 0.5, NOSE[1]), (0, 48, NOSE[1]), 6.0, 9)
    # 힘 흐름: 하중점(노랑 화살표 아래로) → 레버 따라 가운데로(움직이는 >)
    lps = load_points(s); lv = lever_pts(s)
    for k in range(4):
        on = (k in hl)
        p = lps[k]; x, y = P2(cam, (p[0], 53 + dyc, p[2])); x2, y2 = P2(cam, p)
        if on or bi >= 3:
            thick_arrow(img, x, y - 16, x, y - 2, hx('fee761'), 4)
            x0, y0 = P2(cam, lv[k][0]); x1, y1 = P2(cam, lv[k][1])
            # 가운데로 흐르는 표시
            chev = 0.0 + (tmod(t) * 1.2) % 1.0
            for j in range(4):
                f = (j / 4 + chev / 4) % 1.0
                f = 0.12 + 0.85 * f
                xx = x0 + (x1 - x0) * f; yy = y0 + (y1 - y0) * f
                img[int(yy) - 1:int(yy) + 2, int(xx) - 1:int(xx) + 2] = INK
                img[int(yy):int(yy) + 1, int(xx) - 1:int(xx) + 2] = hx('fee761')
        if bi == k or (bi == 2 and k == 3):
            star(img, x2, y2, 2 + 6 * a); burst(img, x2, y2, 1 - a, n=8, r0=4, r1=12)
    if bi >= 3:
        nx, ny = P2(cam, (0, Y_LEV - s, NOSE[1]))
        star(img, nx, ny, 3 + 6 * a, hx('a8f0a0'))
    # 이름표
    px, py = P2(cam, LP_L[0][0:1] + (Y_LEV, LP_L[0][1]))
    callout(img, '받침', px - 2, py - 22, px, py, WHT)
    p = lps[0]; x, y = P2(cam, p)
    nx, ny = P2(cam, (0, Y_LEV, NOSE[1]))
    callout(img, '스프링', nx + 50, ny - 34, nx + 4, ny - 8, hx('a8f0a0'))
    # 비율 판
    panel(img, 10, 340, 108, 30, border=hx('d77643'))
    ptext(img, '하중점 17mm', 64, 345, hx('feae34'), 9, box=False, center=True)
    ptext(img, '레버 207mm → 1:12', 64, 357, WHT, 9, box=False, center=True)
    cx.tag_xy = (148, 386)
    return img

# =====================================================================
# 장면: 스프링(훅의 법칙) — 앞에서 본 단면
# =====================================================================
SH_SPR = frame_shot(12, 30, NOSE[1], 4.0, yaw=0, elev=0, sy=282)
def draw_spring(cx):
    t = cx.t; db = cx.u / cx.beat; a = accent(cx)
    bi = min(3, int(round((cx.u - cx.beat_since) / cx.beat)))
    n = min(4, int(math.floor(db + 1e-6)) + 1)       # 박마다 15kg씩
    W = 15.0 * n
    f = db - math.floor(db + 1e-6)
    wob = math.exp(-f * 6) * math.cos(f * 18) * 0.6
    s = stretch(W) + wob * 0.8
    cam = camof(drift(SH_SPR, t, 0.4, 0.3))
    clip = ((0, 0, 1), (NOSE[1] + 5) * US)
    ms = []
    for m in mech_static():
        if m.oid in (110, 100, 102):
            mm = m.copy(); mm.clip = clip; mm.cap = 'chip'; ms.append(mm)
    for m in mech_dyn(s, show_hangers=False, parts=('lev', 'nose')):
        if m.oid in (120, 121, 140):
            mm = m.copy(); mm.clip = clip; mm.cap = 'chip'; ms.append(mm)
    fr = rend(ms, cam); bg_dots(fr, t); img = fr.col
    helix(fr, (0, Y_LEV - s + 0.5, NOSE[1]), (0, 48, NOSE[1]), 6.0, 9, thick=2)
    # 자(mm): 스프링 판 높이 옆
    rx = int(P2(cam, (21, 0, NOSE[1] + 5))[0]) + 2
    y0 = P2(cam, (0, Y_LEV - 1.0, NOSE[1] + 5))[1]
    for mm_ in range(0, 9):
        yy = int(P2(cam, (0, Y_LEV - 1.0 - mm_, NOSE[1] + 5))[1])
        L = 7 if mm_ % 5 == 0 else 4
        img[yy, rx:rx + L] = WHT
        if mm_ % 5 == 0: ptext(img, f'{mm_}', rx + 12, yy - 4, WHT, 9, box=False, center=True)
    y8 = int(P2(cam, (0, Y_LEV - 9.0, 0))[1]); img[int(y0):y8 + 1, rx] = WHT
    ptext(img, 'mm', rx + 8, y8 + 4, WHT, 9, box=False, center=True)
    yp = int(P2(cam, (0, Y_LEV - 1.0 - s, NOSE[1] + 5))[1])
    img[yp - 1:yp + 2, rx - 9:rx - 1] = INK; img[yp, rx - 9:rx - 1] = hx('fee761')
    # 그래프(오른쪽 위): 무게 → 늘어남, 점이 한 줄
    gx, gy, gw, gh = 206, 252, 54, 64
    panel(img, gx - 6, gy - gh - 12, gw + 14, gh + 26)
    img[gy, gx:gx + gw] = WHT; img[gy - gh:gy + 1, gx] = WHT
    ptext(img, 'kg', gx + gw - 6, gy + 2, WHT, 9, box=False)
    ptext(img, 'mm', gx + 3, gy - gh - 9, WHT, 9, box=False)
    for k in range(1, n + 1):
        px = gx + k * 12; py = gy - int(stretch(15 * k) * 11.5)
        if k == n and bi >= 2: line2(img, gx, gy, px, py, hx('63c74d'))
        img[py - 2:py + 3, px - 2:px + 3] = INK; img[py - 1:py + 2, px - 1:px + 2] = hx('fee761')
        if k == n and a > 0.1: star(img, px, py, 2 + 4 * a)
    # 추 쌓기(오른쪽 아래, 박마다 한 장)
    for k in range(n):
        y = 372 - k * 12; x = 232
        drop = int((1 - f / 0.15) * 14) if (k == n - 1 and f < 0.15) else 0
        panel(img, x - 24, y - drop, 48, 8, border=hx('8b9bb4'), fill=hx('3a4466'))
        ptext(img, '15kg', x, y - drop - 1, WHT, 9, box=False, center=True)
    ptext(img, f'{int(W)}kg', 232, 372 - n * 12 - 14, hx('fee761'), 11, box=True, center=True)
    # 박 강세: 스프링 판에 별
    px, py = P2(cam, (0, Y_LEV - s - 1, NOSE[1] + 8))
    star(img, px, py + 4, 2 + 6 * a, hx('a8f0a0')); burst(img, px, py + 4, 1 - a, n=8, r0=5, r1=14)
    ptext(img, f'+{stretch(W):.1f}mm', 96, 392, hx('a8f0a0'), 11, box=True, center=True)
    tx, ty = P2(cam, (-30, Y_LEV - s * 0.85, NOSE[1] + 5))
    callout(img, '레버 끝', 34, 352, tx, ty, hx('feae34'))
    cx.tag_xy = (8, 160)
    return img

# =====================================================================
# 장면: 톱니 막대·피니언·눈금판
# =====================================================================
SH_DIAL = frame_shot(-8, 26, 70, 3.0, yaw=-45, elev=30, sy=250)
def dial_inset(img, x, y, r, ang, W):
    """눈금판 크게(2D): 0~150kg 한 바퀴, 빨간 기준선은 위."""
    H_, W_ = img.shape[:2]
    yy, xx = np.mgrid[0:H_, 0:W_]; d = np.hypot(xx - x, yy - y)
    img[d <= r + 2] = INK; img[d <= r] = hx('e4e8f0'); img[d <= r * 0.42] = hx('c0cbdc')
    for kg in range(0, 150, 5):
        q = math.radians(-90 + (kg - W) * 2.4)
        L = 7 if kg % 10 == 0 else 3
        for k in range(L):
            px = x + (r - 2 - k) * math.cos(q); py = y + (r - 2 - k) * math.sin(q)
            if 0 <= int(py) < H_ and 0 <= int(px) < W_: img[int(py), int(px)] = INK
        if kg % 20 == 0:
            px = x + (r - 15) * math.cos(q); py = y + (r - 15) * math.sin(q)
            if abs(math.degrees(q) + 90) < 70: ptext(img, str(kg), px, py - 4, hx('181425'), 9, box=False, center=True) if False else _num(img, str(kg), px, py)
    for k in range(r - 1):
        img[int(y - k), int(x)] = hx('e43b44')
    img[int(y - r) - 3:int(y - r) + 1, int(x) - 2:int(x) + 3] = hx('e43b44')

def _num(img, s, x, y):
    ys, xs = _glyphs(s, 9)
    if len(xs) == 0: return
    w = xs.max() + 1; h = ys.max() + 1
    X = xs + int(x - w / 2); Y = ys + int(y - h / 2); ok = (X >= 0) & (X < img.shape[1]) & (Y >= 0) & (Y < img.shape[0])
    img[Y[ok], X[ok]] = hx('181425')

def draw_dial(cx):
    t = cx.t; db = cx.u / cx.beat; a = accent(cx)
    bi = min(3, int(round((cx.u - cx.beat_since) / cx.beat)))
    W = 60.0 * eo(min(1.0, db / 3.0), 1.4)
    s = stretch(W)
    cam = camof(drift(SH_DIAL, t, 0.8, 0.5))
    ms = [m for m in mech_static() if m.oid in (110, 111, 112)] + mech_dyn(s, hl=(), clip_dial=True, show_hangers=False, parts=('nose', 'crank', 'rack', 'needle'))
    ms.append(box(100, 2, 110, 'dark', oid=104).xf(T(-5, 5, 70)))
    fr = rend(ms, cam); bg_dots(fr, t); img = fr.col
    helix(fr, (0, Y_LEV - s + 0.5, NOSE[1]), (0, 48, NOSE[1]), 6.0, 9)
    # 움직임 화살표
    nx, ny = P2(cam, (0, Y_LEV - s - 2, NOSE[1]))
    if W < 59: thick_arrow(img, nx + 14, ny - 12, nx + 14, ny + 2, hx('a8f0a0'), 4)
    tr = rack_tr(s)
    rx_, ry_ = P2(cam, (16 + tr, 34, 90.8))
    if 0.8 < db < 3.6: thick_arrow(img, rx_ - 4, ry_ + 10, rx_ + 12, ry_ + 18, hx('d77643'), 4)
    # 박 강세
    if bi == 0: star(img, nx, ny, 3 + 6 * a, hx('a8f0a0'))
    elif bi == 1:
        bx, by = P2(cam, (-20, 16 + 18, 90.8)); star(img, bx, by, 3 + 6 * a)
    elif bi == 2:
        star(img, rx_, ry_, 3 + 6 * a, hx('feae34'))
    else:
        px, py = P2(cam, (DIAL_C[0], DIAL_Y + 1, DIAL_C[1])); star(img, px, py, 3 + 7 * a); burst(img, px, py, 1 - a, n=10, r0=6, r1=18)
    # 눈금판 크게
    dial_inset(img, 222, 340, 34, 0, W)
    ptext(img, f'{W:.0f}kg', 222, 380, hx('fee761'), 11, box=True, center=True)
    ptext(img, f'톱니 막대 {tr:.1f}mm', 80, 392, hx('ead4aa'), 9, box=True, center=True)
    # 이름표
    gx, gy = P2(cam, (DIAL_C[0], 36, DIAL_C[1] - 3))
    bx, by = P2(cam, (-20, 22, 90.8))
    callout(img, '꺾인 지렛대', 56, 176, bx, by, hx('feae34'))
    cx.tag_xy = (150, 160)
    return img

# =====================================================================
# 장면: 반전 — 레버 하나 옆에서(지렛대)
# =====================================================================
SH_TW = frame_shot(108, 14, 0, 1.05, yaw=0, elev=14.4775, sy=262)
def draw_twist(cx):
    t = cx.t; db = cx.u / cx.beat; a = accent(cx)
    bi = min(3, int(round((cx.u - cx.beat_since) / cx.beat)))
    f = db - math.floor(db + 1e-6)
    s = stretch(60.0) * (1 + 0.25 * math.exp(-f * 5) * math.cos(f * 16))
    ang = s / 207.0
    cam = camof(drift(SH_TW, t, 0.5, 0.3))
    ms = []
    ms.append(box(240, 2, 40, 'pan', oid=100).xf(T(100, 5, 0)))
    ms.append(extrude([(-8, 6), (8, 6), (0, 12)], 16, 'dark', oid=102).xf(T(0, 0, 0)))      # 칼날 받침
    lev = box(207, 6, 12, 'lever', oid=120).xf(chain(T(0, 15, 0), Rz(-ang), T(103.5, 0, 0)))
    ms.append(lev)
    hy = 15 + 3 - 17 * ang
    ms.append(box(5, 30, 5, 'alu', oid=130).xf(T(17, hy + 15, 0)))
    ms.append(box(40, 3, 30, 'cover', oid=170).xf(T(17, hy + 31.5, 0)))
    tipy = 15 - 207 * ang
    ms.append(box(14, 3, 14, 'steel', oid=140).xf(T(207, tipy - 4.5, 0)))
    fr = rend(ms, cam); bg_dots(fr, t); img = fr.col
    helix(fr, (207, tipy - 3, 0), (207, 60, 0), 6.0, 7)
    # 힘 화살표(길이 = 힘)
    lx, ly = P2(cam, (17, hy + 34, 0)); tx_, ty_ = P2(cam, (207, tipy - 6, 0)); px_, py_ = P2(cam, (0, 6, 0))
    k1 = eo(min(1, db / 0.3)); k2 = eo(min(1, (db - 1) / 0.3)) if db >= 1 else 0; k3 = eo(min(1, (db - 2) / 0.3)) if db >= 2 else 0
    if k1 > 0:
        fat_arrow(img, lx, ly - 2 - 60 * k1, ly - 2, 6, hx('e43b44'))
        ptext(img, '60kg', lx + 26, ly - 60 * k1 + 2, hx('f6757a'), 11, box=True, center=True)
    if k2 > 0:
        fat_arrow(img, tx_, ty_ - 8 - 8 * k2, ty_ - 2 if False else ty_ + 2, 4, hx('63c74d'))
        ptext(img, '5kg', tx_ - 2, ty_ - 34, hx('a8f0a0'), 11, box=True, center=True)
    if k3 > 0:
        fat_arrow(img, px_, py_ + 8 + 55 * k3, py_ + 8, 6, hx('0099db'))
        ptext(img, '55kg', px_ + 28, py_ + 20 + 30 * k3, hx('86c8f0'), 11, box=True, center=True)
    # 거리 표시: 17mm vs 207mm
    if db >= 3:
        y = int(P2(cam, (0, -6, 0))[1]) + 6
        x0 = P2(cam, (0, 0, 0))[0]; x1 = P2(cam, (17, 0, 0))[0]; x2 = P2(cam, (207, 0, 0))[0]
        y = min(y, 392)
        line2(img, x0, y, x1, y, hx('f6757a')); line2(img, x0, y + 8, x2, y + 8, hx('a8f0a0'))
        ptext(img, '17mm', (x0 + x1) / 2 + 16, y - 10, hx('f6757a'), 9, box=False, center=True)
        ptext(img, '207mm (12배)', (x0 + x2) / 2 + 30, y + 11, hx('a8f0a0'), 9, box=False, center=True)
    # 박 강세
    if bi == 0: star(img, lx, ly, 3 + 6 * a, hx('f6757a'))
    elif bi == 1: star(img, tx_, ty_, 3 + 6 * a, hx('a8f0a0')); burst(img, tx_, ty_, 1 - a, n=8, r0=5, r1=14)
    elif bi == 2: star(img, px_, py_, 3 + 6 * a, hx('86c8f0')); burst(img, px_, py_, 1 - a, n=10, r0=6, r1=18)
    elif a > 0.1: star(img, (lx + tx_) / 2, ly + 10, 2 + 5 * a)
    callout(img, '받침', px_ + 4, py_ + 30 if k3 == 0 else py_ - 22, px_, py_ - 4, WHT) if db < 2 else None
    cx.tag_xy = None
    return img

# =====================================================================
# 장면: 디지털 체중계 속(로드셀 4개)
# =====================================================================
SH_DIG = frame_shot(0, 30, 0, 0.6, yaw=-45, elev=30, sy=280)
def draw_digital(cx):
    t = cx.t; db = cx.u / cx.beat; a = accent(cx)
    bi = min(3, int(round((cx.u - cx.beat_since) / cx.beat)))
    lit = tuple(k for k in range(4) if db >= [0, 1, 2, 3][k])
    order = [2, 0, 3, 1]
    lit = tuple(order[k] for k in range(4) if db >= k)
    h = 0.0 if db >= 0.15 else HOVER * (1 - (db / 0.15) ** 2) * 0.4
    sh = SH_DIG
    # '살짝 휜다'(2박)부터 귀퉁이로 천천히 밀어 들어감: 2박→4박(약 1.7초) smoothstep
    if db > 2.0: sh = cam_lerp(SH_DIG, frame_shot(-118, 14, 118, 1.0, yaw=-45, elev=30, sy=300), sm((db - 2.0) / 2.0))
    cam = camof(drift(sh, t, 1.0, 0.7))
    ms = list(digi_static(lit, cut_pod=2)) + iron_cube(GLASS_Y1 + h, 0, -30) + [floor_mesh()]
    fr = rend(ms, cam); bg_dots(fr, t); img = fr.col
    wires(img, cam, glow=1.0, t=t, which=lit)
    wires(img, cam, glow=0.0, t=t, which=tuple(k for k in range(4) if k not in lit))
    glass_overlay(img, cam, 0.0, True, t)
    W = 15.0 * len(lit)
    lcd_digits(img, cam, reading_text(W))
    for j, k in enumerate(order):
        if k not in lit: continue
        x, z = PODS[k]; px, py = P2(cam, (x, 22, z))
        if bi == j: star(img, px, py, 3 + 6 * a, hx('2ce8f5')); burst(img, px, py, 1 - a, n=8, r0=5, r1=14, col=hx('2ce8f5'))
        if db < 2.6: ptext(img, '15kg', px, py + 10, hx('86c8f0'), 9, box=True, center=True)
    panel(img, 180, 338, 78, 36, border=hx('3e8948'), fill=hx('10261c'))
    seg7(img, 186, 343, reading_text(W), 3, hx('a8f0a0'), off=hx('173826'))
    ptext(img, 'kg', 247, 362, hx('a8f0a0'), 9, box=False)
    if db < 2.6:
        lx, ly = P2(cam, (0, 20, LCD_Z))
        callout(img, '전자 회로', lx - 50, ly + 26, lx - 20, ly + 2, hx('a8f0a0'))
    else:
        px, py = P2(cam, (PODS[2][0] + 2, 14, PODS[2][1]))
        callout(img, '로드셀 34mm', 70, 380, px, py, hx('c0cbdc'))
    cx.tag_xy = (8, 380) if db < 2.6 else (150, 170)
    return img

# =====================================================================
# 장면: 로드셀 단면(휨 과장)
# =====================================================================
BEAM_X0, BEAM_X1 = -13.0, 4.0        # 혀(가운데 막대): 바깥틀(-13)에 붙고 +4에서 하중 받침
GAUGE_A = (-10.5, -7.5)              # 늘어나는 게이지(위면, 고정단 쪽)
GAUGE_B = (-1.5, 1.5)                # 줄어드는 게이지(위면, 하중 쪽)
EXAG = 200.0
def beam_dy(x, defl):
    """양끝 회전 막힌 보(S자): y = -defl * (3f² - 2f³), f = 0..1."""
    f = np.clip((np.asarray(x, float) - BEAM_X0) / (BEAM_X1 - BEAM_X0), 0, 1)
    return -defl * (3 * f ** 2 - 2 * f ** 3)

def cell_meshes(defl, glow=False):
    ms = []
    clip = ((0, 0, 1), 0.0)
    # 바깥틀(34 x 34, 두께 7) 앞 절반을 잘라 봄: 왼쪽·오른쪽 벽 + 뒤 벽
    def CB(sx, sy, sz, x, y, z, mat='cellm', oid=400):
        m = box(sx, sy, sz, mat, oid=oid, clip=clip, cap='cut2'); return m.xf(T(x, y, z))
    ms.append(CB(4, 7, 34, -15, 3.5, 0))
    ms.append(CB(4, 7, 34, 15, 3.5, 0))
    ms.append(box(26, 7, 4, 'cellm', oid=401).xf(T(0, 3.5, -15)))
    # 혀: 조각을 굽혀 놓음(두께 2mm, 폭 8mm)
    n = 18
    xs = np.linspace(BEAM_X0, BEAM_X1, n + 1)
    for i in range(n):
        xm = (xs[i] + xs[i + 1]) / 2; dy = float(beam_dy(xm, defl)); sl = float((beam_dy(xs[i + 1], defl) - beam_dy(xs[i], defl)) / (xs[i + 1] - xs[i]))
        m = box(xs[i + 1] - xs[i] + 0.05, 2.0, 8.0, 'cellm', oid=402, clip=clip, cap='cut2')
        ms.append(m.xf(chain(T(xm, 5.0 + dy, 0), Rz(math.atan(sl)))))
    # 하중 받침(가운데 덩어리)
    dyc = float(beam_dy(BEAM_X1, defl))
    ms.append(box(10, 7, 10, 'cellm', oid=403, clip=clip, cap='cut2').xf(T(BEAM_X1 + 5, 3.5 + dyc, 0)))
    # 받침 위 누르는 컵(유리에서 오는 힘), 아래 고무발
    ms.append(cyl(5, 8, 14, 'pod', y0=0, oid=404, clip=clip, cap='chip').xf(T(BEAM_X1 + 5, 7 + dyc, 0)))
    ms.append(box(40, 3, 40, 'rubber', oid=405, clip=clip, cap='chip').xf(T(0, -1.5, 0)))
    for x in (-15, 15):
        ms.append(box(4, 2, 34, 'rubber', oid=406, clip=clip, cap='chip').xf(T(x, -0.5 + 0.0, 0)))
    return ms

SH_CELL = frame_shot(0, 4, 0, 7.0, yaw=0, elev=14.4775, sy=254)
def gauge_draw(img, cam, defl, x0, x1, col, k):
    """게이지(지그재그 선) — 보 윗면을 따라."""
    pts = []
    n = 10
    for j in range(n + 1):
        x = x0 + (x1 - x0) * j / n
        y = 6.0 + float(beam_dy(x, defl)) + 0.1
        pts.append((x, y))
    for zz in np.linspace(-2.6, 2.6, 6):
        P = [P2(cam, (x, y, zz)) for (x, y) in pts]
        for i in range(len(P) - 1): line2(img, *P[i], *P[i + 1], col)
    a0 = P2(cam, (x0, 6.0 + float(beam_dy(x0, defl)), -2.6)); a1 = P2(cam, (x0, 6.0 + float(beam_dy(x0, defl)), 2.6))
    line2(img, *a0, *a1, col)

def draw_cell(cx):
    t = cx.t; db = cx.u / cx.beat; a = accent(cx)
    bi = min(3, int(round((cx.u - cx.beat_since) / cx.beat)))
    f = db - math.floor(db + 1e-6)
    real_d = 0.006 * (1 - 0.35 * math.exp(-f * 5) * math.cos(f * 14)) * eo(min(1, db / 0.4), 2.0)   # 실제 약 0.006mm(가정)
    defl = real_d * EXAG
    cam = camof(drift(SH_CELL, t, 0.08, 0.05))
    fr = rend(cell_meshes(defl), cam); bg_dots(fr, t); img = fr.col
    # 하중 화살표
    lx, ly = P2(cam, (BEAM_X1 + 5, 15 + float(beam_dy(BEAM_X1, defl)), 0))
    thick_arrow(img, lx, ly - 30, lx, ly - 2, hx('fee761'), 5)
    ptext(img, '15kg', lx + 22, ly - 30, hx('fee761'), 11, box=True, center=True)
    gauge_draw(img, cam, defl, *GAUGE_A, hx('f77622') if db >= 2 else hx('fee761'), 1)
    gauge_draw(img, cam, defl, *GAUGE_B, hx('2ce8f5') if db >= 3 else hx('fee761'), 1)
    # 확대경: 게이지 지그재그가 늘어남 / 줄어듦
    which = 'A' if db < 3 else 'B'
    gx0, gx1 = GAUGE_A if which == 'A' else GAUGE_B
    sx, sy = P2(cam, ((gx0 + gx1) / 2, 6.0 + float(beam_dy((gx0 + gx1) / 2, defl)), 0))
    ins = np.zeros((120, 120, 3)); ins[:] = hx('3e2731')
    ins[20:100, 14:106] = hx('5a3a3a')                       # 게이지 바탕 필름
    strain = (1 if which == 'A' else -1) * min(1.0, defl / (0.006 * EXAG))
    sc = 1 + 0.2 * strain
    col = hx('feae34') if which == 'A' else hx('86c8f0')
    th = 3 if abs(strain) < 0.3 else (2 if strain > 0 else 4)
    rows = 8; gap = 8
    for i in range(rows):
        y = 60 - (rows - 1) * gap // 2 + i * gap
        xa = int(60 - 36 * sc); xb = int(60 + 36 * sc)
        ins[y:y + th, xa:xb] = col
        if i < rows - 1:
            xe = xb - th if i % 2 == 0 else xa
            ins[y:y + gap + th, xe:xe + th] = col
    ins[24:28, int(60 - 36 * sc) - 8:int(60 - 36 * sc)] = col; ins[92:96, int(60 - 36 * sc) - 8:int(60 - 36 * sc)] = col
    col = hx('e43b44') if which == 'A' else hx('0099db')
    mx, my = (200, 350)
    magnifier(img, ins, mx, my, 38, src_xy=(sx, sy), ring=col)
    lab = '늘어남 → 저항↑' if which == 'A' else '줄어듦 → 저항↓'
    ptext(img, lab, mx - 20, my + 42, col, 11, box=True, center=True)
    # 박 강세
    if bi == 0: star(img, lx, ly, 3 + 6 * a)
    elif bi == 1: star(img, sx, sy, 2 + 5 * a)
    elif bi == 2: star(img, sx, sy, 3 + 6 * a, hx('f77622')); burst(img, sx, sy, 1 - a, n=8, r0=5, r1=14, col=hx('f77622'))
    else: star(img, sx, sy, 3 + 6 * a, hx('2ce8f5')); burst(img, sx, sy, 1 - a, n=8, r0=5, r1=14, col=hx('2ce8f5'))
    # 이름표
    bx, by = P2(cam, (-14, 7, 0))
    callout(img, '고정된 틀', 46, 330, bx, by, WHT)
    cx.tag_xy = (8, 160)
    return img

# =====================================================================
# 장면: 휘트스톤 브리지
# =====================================================================
def resistor(img, a, b, col, n=5, w=4):
    ax_, ay_ = a; bx_, by_ = b; L = math.hypot(bx_ - ax_, by_ - ay_); ux, uy = (bx_ - ax_) / L, (by_ - ay_) / L; nx, ny = -uy, ux
    q0 = (ax_ + ux * L * 0.25, ay_ + uy * L * 0.25); q1 = (ax_ + ux * L * 0.75, ay_ + uy * L * 0.75)
    for o in ((1, 1), (0, 0)):
        c_ = INK if o == (1, 1) else hx('8b9bb4')
        line2(img, ax_ + o[0], ay_ + o[1], q0[0] + o[0], q0[1] + o[1], c_); line2(img, q1[0] + o[0], q1[1] + o[1], bx_ + o[0], by_ + o[1], c_)
    pts = [q0]
    for k in range(1, 2 * n):
        f = k / (2 * n); s = w if k % 2 else -w
        pts.append((q0[0] + (q1[0] - q0[0]) * f + nx * s, q0[1] + (q1[1] - q0[1]) * f + ny * s))
    pts.append(q1)
    for i in range(len(pts) - 1):
        line2(img, pts[i][0] + 1, pts[i][1] + 1, pts[i + 1][0] + 1, pts[i + 1][1] + 1, INK)
    for i in range(len(pts) - 1):
        line2(img, *pts[i], *pts[i + 1], col); line2(img, pts[i][0], pts[i][1] - 1, pts[i + 1][0], pts[i + 1][1] - 1, col)

def draw_bridge(cx):
    t = cx.t; db = cx.u / cx.beat; a = accent(cx)
    bi = min(3, int(round((cx.u - cx.beat_since) / cx.beat)))
    f = db - math.floor(db + 1e-6)
    load = eo(min(1, db / 0.5), 2.0) * (1 - 0.2 * math.exp(-f * 5) * math.cos(f * 14))
    # 위: 작은 로드셀(휘는 중)
    cam = camof(drift(frame_shot(-3, 4, 0, 3.5, yaw=0, elev=14.4775, sy=196), t, 0.1, 0.06))
    defl = 0.006 * EXAG * load
    fr = rend(cell_meshes(defl), cam); bg_dots(fr, t); img = fr.col
    gauge_draw(img, cam, defl, *GAUGE_A, hx('f77622'), 1)
    gauge_draw(img, cam, defl, *GAUGE_B, hx('2ce8f5'), 1)
    # 아래: 다리 회로(마름모)
    cxm, cym, r = 120, 318, 58
    T_, B_, L_, R_ = (cxm, cym - r), (cxm, cym + r), (cxm - r, cym), (cxm + r, cym)
    panel(img, cxm - r - 22, cym - r - 12, 2 * r + 44 + 70, 2 * r + 24, border=hx('3a4466'), fill=hx('0b0e1c'))
    on = load
    resistor(img, T_, L_, hx('f77622') if db >= 0.5 else hx('c0cbdc'))
    resistor(img, T_, R_, hx('c0cbdc'))
    resistor(img, L_, B_, hx('c0cbdc'))
    resistor(img, R_, B_, hx('2ce8f5') if db >= 0.5 else hx('c0cbdc'))
    for (p, s_) in ((T_, '+3.3V'), (B_, '0V')):
        img[int(p[1]) - 2:int(p[1]) + 3, int(p[0]) - 2:int(p[0]) + 3] = INK; img[int(p[1]) - 1:int(p[1]) + 2, int(p[0]) - 1:int(p[0]) + 2] = hx('fee761')
        ptext(img, s_, p[0] + 26, p[1] - 5, hx('fee761'), 9, box=False, center=True)
    # 전류 알갱이(위 → 양쪽 → 아래)
    o = (tmod(t) / (4 * BEAT) * 4) % 1.0
    for side in (L_, R_):
        for j in range(3):
            ff = (j / 3 + o / 3) % 1.0
            for (p, q) in ((T_, side), (side, B_)):
                x = p[0] + (q[0] - p[0]) * ff; y = p[1] + (q[1] - p[1]) * ff
                img[int(y) - 1:int(y) + 2, int(x) - 1:int(x) + 2] = INK; img[int(y):int(y) + 1, int(x):int(x) + 1] = hx('fee761')
    # 전압계(가운데 가로)
    vx, vy = cxm, cym
    line2(img, L_[0], L_[1], vx - 14, vy, hx('8b9bb4')); line2(img, vx + 14, vy, R_[0], R_[1], hx('8b9bb4'))
    yy, xx = np.mgrid[0:img.shape[0], 0:img.shape[1]]; d = np.hypot(xx - vx, yy - vy)
    img[d <= 15] = INK; img[d <= 13] = hx('e4e8f0')
    q = math.radians(-90 - 60 + 120 * clamp01(0.5 + 0.45 * on))
    for k in range(11): img[int(vy + k * math.sin(q)), int(vx + k * math.cos(q))] = hx('e43b44')
    ptext(img, 'mV', vx, vy + 3, hx('181425'), 9, box=False, center=True) if False else None
    # 숫자 판(오른쪽)
    mv = 0.99 * on; dR = 0.6 * on
    panel(img, 200, 268, 58, 100, border=hx('68386c'))
    ptext(img, '저항 변화', 229, 272, hx('f6757a'), 9, box=False, center=True)
    ptext(img, f'{dR:.1f}옴', 229, 286, WHT, 11, box=False, center=True)
    ptext(img, '/ 1,000옴', 229, 302, hx('8b9bb4'), 9, box=False, center=True)
    ptext(img, '전압 차이', 229, 322, hx('2ce8f5'), 9, box=False, center=True)
    ptext(img, f'{mv:.2f}mV', 229, 336, WHT, 11, box=False, center=True)
    ptext(img, '0.00099V', 229, 352, hx('8b9bb4'), 9, box=False, center=True) if db >= 2 else None
    # 박 강세
    if bi == 0: star(img, (T_[0] + L_[0]) / 2, (T_[1] + L_[1]) / 2, 3 + 6 * a, hx('f77622'))
    elif bi == 1: star(img, (R_[0] + B_[0]) / 2, (R_[1] + B_[1]) / 2, 3 + 6 * a, hx('2ce8f5'))
    elif bi == 2: star(img, vx, vy, 3 + 7 * a); burst(img, vx, vy, 1 - a, n=10, r0=8, r1=22)
    else: star(img, 229, 340, 2 + 5 * a)
    cx.tag_xy = (8, 160)
    return img

# =====================================================================
# 장면: 증폭·ADC·표시(1초에 10번)
# =====================================================================
def adc_meshes():
    if 'adc' in _ST: return _ST['adc']
    ms = [box(60, 1.6, 34, 'pcb', oid=500).xf(T(0, 0.8, 0))]
    ms.append(box(8, 2.2, 10, 'chip', oid=501).xf(T(-14, 2.7, 2)))        # 증폭 + ADC (SOP-16)
    for i in range(8):
        for sgn in (-1, 1):
            ms.append(box(0.5, 0.6, 1.6, 'steel', oid=502).xf(T(-17.5 + i, 1.9, 2 + sgn * 5.8)))
    ms.append(box(9, 1.6, 9, 'chip', oid=503).xf(T(6, 2.4, 4)))          # 제어 칩
    ms.append(box(14, 0.8, 4, 'gold', oid=504).xf(T(-24, 2.0, -12)))     # 로드셀 선 단자
    ms.append(box(40, 6, 14, 'housing', oid=505).xf(T(10, 4.6, -10)))    # LCD 틀
    ms.append(box(34, 0.6, 10, 'lcd', oid=506).xf(T(10, 7.9, -10)))
    ms.append(cyl(3, 4, 10, 'steel', y0=1.6, oid=507).xf(T(22, 0, 9)))   # 콘덴서
    _ST['adc'] = ms
    return ms

SH_ADC = frame_shot(-2, 2, 0, 3.0, yaw=-45, elev=30, sy=220)
def draw_adc(cx):
    t = cx.t; db = cx.u / cx.beat; a = accent(cx)
    bi = min(3, int(round((cx.u - cx.beat_since) / cx.beat)))
    cam = camof(drift(SH_ADC, t, 0.15, 0.1))
    fr = rend(adc_meshes(), cam); bg_dots(fr, t); img = fr.col
    # 선: 단자 → 증폭 칩 → 제어 칩 → LCD
    A = P2(cam, (-24, 2.4, -12)); Bc = P2(cam, (-14, 3.8, 2)); Cc = P2(cam, (6, 3.2, 4)); D = P2(cam, (10, 8.2, -10))
    for (p, q, act) in ((A, Bc, True), (Bc, Cc, db >= 1), (Cc, D, db >= 2)):
        line2(img, p[0], p[1] + 1, q[0], q[1] + 1, INK); line2(img, *p, *q, hx('63c74d') if act else hx('265c42'))
        if act:
            o = (tmod(t) * 2.0) % 1.0
            for j in range(3):
                ff = (j / 3 + o / 3) % 1.0; x = p[0] + (q[0] - p[0]) * ff; y = p[1] + (q[1] - p[1]) * ff
                img[int(y) - 1:int(y) + 2, int(x) - 1:int(x) + 2] = INK; img[int(y), int(x)] = hx('fee761')
    # 표본 막대(1초에 10번: 0.1초마다 한 개)
    n_s = int(cx.u / 0.1) + 1
    gx, gy = 20, 388
    panel(img, gx - 6, gy - 84, 140, 96)
    ptext(img, '1초에 10번 측정', gx + 64, gy - 80, hx('86c8f0'), 9, box=False, center=True)
    for k in range(min(n_s, 26)):
        Wk = 60.0 * (1 - math.exp(-(k * 0.1) / 0.25))
        hgt = int(Wk * 0.9); x = gx + k * 5
        img[gy - hgt:gy, x:x + 3] = hx('2ce8f5') if k < n_s - 1 else hx('fee761')
    img[gy, gx - 2:gx + 130] = WHT
    # 표시 숫자: 표본마다 갱신, 2박부터 60.0 고정
    Wn = 60.0 * (1 - math.exp(-((n_s - 1) * 0.1) / 0.25)) if db < 2 else 60.0
    panel(img, 160, 312, 98, 46, border=hx('3e8948'), fill=hx('10261c'))
    seg7(img, 166, 318, f'{Wn:4.1f}', 4, hx('a8f0a0'), off=hx('173826'))
    ptext(img, 'kg', 247, 345, hx('a8f0a0'), 9, box=False)
    lcd = P2(cam, (10, 8.4, -10)); seg7(img, lcd[0] - 10, lcd[1] - 3, f'{Wn:4.1f}', 1, hx('a8f0a0'), off=hx('1e4a30'))
    # 이름표
    callout(img, '증폭 + ADC', Bc[0] - 20, Bc[1] + 40, Bc[0], Bc[1], hx('2ce8f5'))
    callout(img, '제어 칩', Cc[0] + 40, Cc[1] + 34, Cc[0], Cc[1], hx('a8f0a0'))
    ptext(img, '128배', Bc[0] - 20, Bc[1] - 26, hx('fee761'), 9, box=True, center=True)
    # 박 강세
    if bi == 0: star(img, Bc[0], Bc[1], 3 + 6 * a, hx('2ce8f5'))
    elif bi == 1: star(img, Cc[0], Cc[1], 3 + 6 * a, hx('a8f0a0'))
    elif bi == 2: star(img, 209, 314, 3 + 7 * a); burst(img, 209, 334, 1 - a, n=10, r0=10, r1=26)
    else: star(img, D[0], D[1], 3 + 6 * a)
    cx.tag_xy = (8, 160)
    return img

def draw_end(cx):
    return draw_real(cx, u=cx.u)

DRAW = {'real': draw_real, 'lever': draw_lever, 'spring': draw_spring, 'dial': draw_dial, 'twist': draw_twist,
        'digital': draw_digital, 'cell': draw_cell, 'bridge': draw_bridge, 'adc': draw_adc, 'end': draw_end}
def draw3(cx):
    return DRAW[cx.seg['id']](cx)
