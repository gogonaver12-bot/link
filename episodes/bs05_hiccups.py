"""#5 딸꾹질이 나는 진짜 이유 — 장면 모듈.
장면: 68년 기록(훅) → 기록책·트로피 → 가슴 X선 → 횡격막 경련 → 기관으로 공기 → 성문 닫힘(0.035초) → '딸꾹' 소리 파형
→ 자궁 속 태아 → 태아 딸꾹질 → 호흡근 연습 → 끝(딸꾹질하는 귀여운 폐 캐릭터).
"""
import math, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from bsx import *

W, H = 720, 550


# ---------------- 공용 도구 ----------------
def _paste(cv, X0, Y0, col, m):
    """col (h,w,3), m (h,w) 을 cv의 (X0,Y0)에 알파 합성(잘림 처리)."""
    h, w = m.shape
    x0, y0 = max(0, X0), max(0, Y0); x1, y1 = min(W, X0 + w), min(H, Y0 + h)
    if x1 <= x0 or y1 <= y0: return
    mm = m[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0][..., None]
    cc = col[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0] if col.ndim == 3 else col
    cv[y0:y1, x0:x1] = cv[y0:y1, x0:x1] * (1 - mm) + cc * mm


def gtext(cv, text, x, y, size, col, a=1.0, shadow=0.7, outline=True):
    """광택 있는 입체 글자(숫자 카운터·기록 숫자용)."""
    size = max(8, int(size)); f = ImageFont.truetype(FONT, size)
    l, t_, r, b = f.getbbox(text, anchor='mm'); pad = int(size * 0.18) + 8
    w, h = int(r - l + 2 * pad), int(b - t_ + 2 * pad); ox, oy = pad - l, pad - t_
    im = Image.new('L', (w, h), 0); ImageDraw.Draw(im).text((ox, oy), text, font=f, fill=255, anchor='mm')
    m = np.asarray(im, np.float32) / 255
    hg = np.asarray(im.filter(ImageFilter.GaussianBlur(max(1.5, size * 0.04))), np.float32) / 255
    gy, gx = np.gradient(hg); k = size * 0.16
    n = np.stack([-gx * k, -gy * k, np.ones_like(hg)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    c = shade(n, np.asarray(col, np.float32), 0.95, 22, 0.5, 0.25)
    c = c * np.linspace(1.18, 0.78, h, dtype=np.float32)[:, None, None]
    X0, Y0 = int(x - ox), int(y - oy)
    if shadow:
        sm = np.asarray(im.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(size * 0.06)), np.float32) / 255
        _paste(cv, X0 + int(size * 0.03), Y0 + int(size * 0.06), np.zeros((h, w, 3), np.float32), sm * shadow * a)
    if outline:
        om = np.asarray(im.filter(ImageFilter.MaxFilter(5 if size < 80 else 7)), np.float32) / 255
        _paste(cv, X0, Y0, np.full((h, w, 3), 0.05, np.float32), om * a)
    _paste(cv, X0, Y0, c, m * a)


def glines(cv, lines, col, w=3, blur_r=6, k=0.8, core=0.9):
    """빛나는 선(X선 뼈·파형·신경). lines = [폴리라인,...] 화면 좌표."""
    im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im)
    for pts in lines:
        pts = [tuple(map(float, p)) for p in pts]
        if len(pts) >= 2: d.line(pts, fill=255, width=max(1, int(round(w))), joint='curve')
    m = np.asarray(im, np.float32) / 255
    if k:
        if blur_r >= 4:
            sm = im.resize((W // 2, H // 2), Image.BILINEAR).filter(ImageFilter.GaussianBlur(blur_r / 2)).resize((W, H), Image.BILINEAR)
        else:
            sm = im.filter(ImageFilter.GaussianBlur(blur_r))
        m = m * core + np.asarray(sm, np.float32) / 255 * (k * 2.2)
    else:
        m = m * core
    cv += np.asarray(col, np.float32) * m[..., None]


def polys(cv, items, col, blur_r=0):
    """items=[(점들, 알파),...] 한 장에 그려 한 번에 합성."""
    im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im)
    for pts, a in items: d.polygon([tuple(map(float, p)) for p in pts], fill=int(255 * max(0, min(1, a))))
    if blur_r: im = im.filter(ImageFilter.GaussianBlur(blur_r))
    m = (np.asarray(im, np.float32) / 255)[..., None]; cv[:] = cv * (1 - m) + np.asarray(col, np.float32) * m


def ring(cv, x, y, r, w, col, k=1.0):
    if k <= 0.003 or r <= 0: return
    b = (max(0, int(x - r - 3 * w)), max(0, int(y - r - 3 * w)), min(W, int(x + r + 3 * w) + 1), min(H, int(y + r + 3 * w) + 1))
    if b[2] <= b[0] or b[3] <= b[1]: return
    yy, xx = np.mgrid[b[1]:b[3], b[0]:b[2]].astype(np.float32)
    d = np.hypot(xx - x, yy - y); g = np.exp(-((d - r) / w) ** 2) * k
    cv[b[1]:b[3], b[0]:b[2]] += np.asarray(col, np.float32) * g[..., None]


def sparkle(cv, x, y, s, col, k=1.0):
    glines(cv, [[(x - s, y), (x + s, y)], [(x, y - s), (x, y + s)]], col, w=2, blur_r=3, k=0.5 * k, core=0.9 * k)
    glow_dot(cv, x, y, s * 0.25, col, 0.9 * k)


def spring(a, f=9.0, damp=5.0):
    """튕김(0에서 1로 갔다가 흔들리며 1에 멈춤)."""
    if a <= 0: return 0.0
    return 1 - math.exp(-damp * a) * math.cos(f * a)


def hic_env(t, t0, rise=0.05, decay=0.35):
    """딸꾹 순간의 빠른 솟음 → 잦아듦."""
    a = t - t0
    if a < 0: return 0.0
    return min(1, a / rise) * math.exp(-max(0, a - rise) / decay)


def sblob(cv, pts, col, k=12.0, a=1.0, spec=0.5, rim=0.4, sss=0.25, shin=24, rimcol=None, flat=0.6):
    """매끈하게 이어 붙인 말랑한 덩어리(부드러운 최소 거리 합집합 → 둥근 높이 → 광택)."""
    pts = [(float(x), float(y), float(r)) for x, y, r in pts if r > 0.5]
    if not pts: return
    x0 = max(0, int(min(p[0] - p[2] for p in pts) - k - 2)); y0 = max(0, int(min(p[1] - p[2] for p in pts) - k - 2))
    x1 = min(W, int(max(p[0] + p[2] for p in pts) + k + 3)); y1 = min(H, int(max(p[1] + p[2] for p in pts) + k + 3))
    if x1 <= x0 + 1 or y1 <= y0 + 1: return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    d = rho = None
    for (px, py, r) in pts:
        di = np.hypot(xx - px, yy - py) - r
        if d is None: d = di; rho = np.full_like(di, r); continue
        h = np.clip(0.5 + 0.5 * (di - d) / k, 0, 1)
        d = di + (d - di) * h - k * h * (1 - h); rho = r + (rho - r) * h
    m = np.clip(0.5 - d, 0, 1)
    if not m.any(): return
    s = np.clip(-d / (rho * flat), 0, 1); z = rho * flat * np.sqrt(np.clip(1 - (1 - s) ** 2, 0, 1))
    gy, gx = np.gradient(z)
    idx = m > 0
    n = np.stack([-gx[idx], -gy[idx], np.ones(idx.sum(), np.float32)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    c = shade(n, np.asarray(col, np.float32), spec, shin, 0.32, rim, None if rimcol is None else np.asarray(rimcol, np.float32), sss)
    mm = (m[idx] * a)[:, None]; reg = cv[y0:y1, x0:x1]; reg[idx] = reg[idx] * (1 - mm) + c * mm


def lathe(cv, cx, cy, prof, col, a=1.0, spec=0.9, rim=0.4, shin=30):
    """회전체(트로피 컵·기둥): prof=[(y, 반폭),...] 화면 px, y는 cy 기준 아래로 +."""
    ys = np.array([p[0] for p in prof], np.float32) + cy; ws = np.array([p[1] for p in prof], np.float32)
    x0 = max(0, int(cx - ws.max() - 2)); x1 = min(W, int(cx + ws.max() + 3)); y0 = max(0, int(ys.min())); y1 = min(H, int(ys.max()) + 1)
    if x1 <= x0 + 1 or y1 <= y0 + 1: return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    wr = np.interp(np.arange(y0, y1, dtype=np.float32), ys, ws)[:, None] + 1e-3
    dw = np.gradient(wr[:, 0])[:, None] * np.ones_like(xx)
    dx = (xx - cx) / wr; nz = np.sqrt(np.clip(1 - dx * dx, 0, 1))
    n = np.stack([dx, -dw * nz, nz], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    m = np.clip((1 - np.abs(dx)) * wr, 0, 1) * a
    c = shade(n, np.asarray(col, np.float32), spec, shin, 0.3, rim, None, 0.1)
    m = m[..., None]; cv[y0:y1, x0:x1] = cv[y0:y1, x0:x1] * (1 - m) + c * m


# ---------------- 가슴 X선 장면(공용) ----------------
def ydia(x, con):
    base = 175 + 22 * con; h = 128 * (1 - 0.5 * con)
    return base - h * (np.exp(-((x + 90) / 95.0) ** 2) + 0.9 * np.exp(-((x - 95) / 95.0) ** 2))


def torso(cv, cam, t, con=0.0, dia_glow=0.0, nerve=None, scan=None, lungcol='#6fb6e6', fibers=False, ribk=1.0):
    bg(cv, '#061524', '#010409', glow='#0f4a72', glow_xy=(0.5, 0.42), glow_r=0.85)
    P = lambda x, y: cam.p(x, y); S = cam.s
    # 몸 윤곽
    half = [(55, -300), (62, -262), (150, -238), (228, -214), (250, -170), (238, -110), (212, -40), (192, 60), (186, 170), (200, 300)]
    outl = [P(x, y) for x, y in half] + [P(-x, y) for x, y in half[::-1]]
    poly(cv, outl, C('#0e3a58'), 0.55, blur_r=10)
    glines(cv, [[P(x, y) for x, y in half], [P(-x, y) for x, y in half]], C('#2fa6d8'), w=S(2), blur_r=8, k=0.25, core=0.35)
    # 척추
    for i in range(23):
        y = -285 + i * 25; px, py = P(0, y)
        sphere(cv, px, py, S(15), C('#9fd3ee'), 0.32, 0.4, 0.5, None, 0.1, squash=0.62)
    # 간(오른쪽 돔 아래)·위(왼쪽 돔 아래) 흐릿하게
    sblob(cv, [(*P(-115, ydia(-115, con) + 70), S(70)), (*P(-40, ydia(-40, con) + 55), S(48))], C('#6a3a3a'), k=S(40), a=0.28, rim=0.2)
    sblob(cv, [(*P(105, ydia(105, con) + 55), S(44)), (*P(140, ydia(140, con) + 85), S(30))], C('#5a4a6a'), k=S(40), a=0.25, rim=0.2)
    # 폐(돔 위에 얹힘)
    lc = C(lungcol)
    lowR = [(x, float(ydia(x, con)) - 44, 46) for x in (-170, -135, -100, -65)]
    lowL = [(x, float(ydia(x, con)) - 40, 42) for x in (165, 132, 100)]
    ptsR = [(-72, -215, 30), (-98, -165, 46), (-118, -100, 60), (-126, -35, 66), (-120, 20, 64), (-70, -60, 40), (-62, 0, 42)] + lowR
    ptsL = [(74, -210, 28), (100, -160, 44), (120, -95, 56), (130, -30, 60), (132, 25, 56), (78, -80, 34)] + lowL
    for pts in (ptsR, ptsL):
        sblob(cv, [(*P(x, y), S(r)) for x, y, r in pts], lc, k=S(40), a=0.5, rim=0.7, spec=0.35, sss=0.3, flat=0.9)
    # 심장
    beat = 1 + 0.05 * max(0, math.sin(t * 7.5)) ** 4
    hy = float(ydia(30, con)) - 48
    sblob(cv, [(*P(40, hy), S(50 * beat)), (*P(12, hy - 38), S(36 * beat)), (*P(62, hy - 30), S(34 * beat))], C('#c2485a'), k=S(28), a=0.6, rim=0.5, flat=0.9)
    # 기관·기관지
    tube(cv, [P(0, -300), P(0, -150)], S(13), C('#a9e2f6'), a=0.45, spec=0.5)
    tube(cv, bez(P(0, -152), P(-25, -130), P(-70, -100), 8), S(10), C('#a9e2f6'), a=0.42, r1=S(7))
    tube(cv, bez(P(0, -152), P(25, -130), P(68, -105), 8), S(10), C('#a9e2f6'), a=0.42, r1=S(7))
    # 갈비뼈
    ribs, front = [], []
    for i in range(11):
        y0 = -228 + i * 33; Wi = 120 + 85 * math.sin(math.pi * (i + 1.5) / 14)
        for s in (-1, 1):
            p3 = (s * Wi * 0.96, y0 + 48)
            ribs.append([P(*q) for q in bez((s * 14, y0), (s * Wi * 0.6, y0 - 30), (s * Wi * 1.02, y0 - 6), 16, p3)])
            if i < 10:
                front.append([P(*q) for q in bez(p3, (s * Wi * 0.88, y0 + 92), (s * 30, y0 + 70 + i * 6), 12)])
    glines(cv, front, C('#7fcfee'), w=S(3), blur_r=5, k=0.12 * ribk, core=0.3 * ribk)
    glines(cv, ribs, C('#c8f2ff'), w=S(5.5), blur_r=6, k=0.22 * ribk, core=0.75 * ribk)
    # 쇄골·흉골
    glines(cv, [[P(*q) for q in bez((s * 25, -262), (s * 110, -280), (s * 205, -240), 12)] for s in (-1, 1)] +
           [[P(0, -245), P(0, -40)]], C('#d6f6ff'), w=S(7), blur_r=6, k=0.2, core=0.7)
    # 횡격막(주인공)
    xs = np.linspace(-205, 205, 34); dpts = [P(x, float(ydia(x, con))) for x in xs]
    g = 0.55 + dia_glow
    glines(cv, [dpts], C('#ff6a3a'), w=S(10), blur_r=14, k=0.35 * g, core=0.0)
    tube(cv, dpts, S(9 + 4 * dia_glow), C('#ff5a44') * (1 + 0.35 * dia_glow), a=0.95, spec=0.55, rim=0.4)
    if fibers:
        fl = []
        for x in np.linspace(-195, 195, 40):
            y = float(ydia(x, con)); dy = float(ydia(x + 1, con) - y); nx, ny = -dy, 1.0; L = math.hypot(nx, ny); nx, ny = nx / L, ny / L
            fl.append([P(x - nx * 9, y - ny * 9), P(x + nx * 9, y + ny * 9)])
        glines(cv, fl, C('#ffc0a8'), w=max(1, S(1.6)), blur_r=2, k=0.1 * g, core=0.35 * g)
        tube(cv, [P(x, float(ydia(x, con))) for x in np.linspace(-35, 70, 8)], S(7), C('#ffe6d8'), a=0.65, spec=0.7)
    if nerve is not None:   # 횡격신경(목 → 횡격막)
        for s in (-1, 1):
            npts = bez(P(s * 30, -300), P(s * 48, -120), P(s * 62, float(ydia(s * 62, con)) - 60), 18, P(s * 66, float(ydia(s * 66, con))))
            tube(cv, npts, S(3.5), C('#ffe08a'), a=0.9, spec=0.6)
            if nerve > 0: pulse_along(cv, npts, min(0.999, nerve), C('#ffd23a'), S(8), n=1)
    if scan is not None:
        sy = P(0, scan)[1]
        yy = np.arange(H, dtype=np.float32)[:, None]; gl = np.exp(-((yy - sy) / 5) ** 2) * 0.55 + np.exp(-((yy - sy) / 40) ** 2) * 0.12
        cv += C('#7fe8ff') * gl[..., None]


# ---------------- 1. 훅: 68년 ----------------
def record_68(c):
    u, t = c.u, c.t
    cv = c.cv; bg(cv, '#1a0606', '#050102', glow='#7a1a10', glow_xy=(0.5, 0.66), glow_r=0.75)
    # 딸꾹 박자(쾅) — 화면 흔들림
    beats = [0.12, 0.46, 0.8]; e = sum(hic_env(u * c.dur, b * c.dur, 0.03, 0.18) for b in beats)
    shake = 6 * e * math.sin(t * 60)
    cam = cam_push(cv, u, 0.95, 1.12, cx=(0, 0), cy=(40, 25))
    cx, cy = cam.p(0, 110); cx += shake
    # 뒤로 날아가는 달력 종이
    R = np.random.default_rng(5); papers = []
    for i in range(16):
        ph = (t * 0.9 + i / 16) % 1.0; ang = R.uniform(-2.6, -0.5); sp = R.uniform(240, 420)
        x = cx + math.cos(ang) * sp * ph * 1.4 + R.uniform(-60, 60); y = cam.p(0, 0)[1] + math.sin(ang) * sp * ph + 120 * ph * ph
        s = cam.s(26) * (1 - 0.5 * ph); rot = t * R.uniform(-4, 4) + i
        pts = [(x + s * math.cos(rot + q), y + s * 0.8 * math.sin(rot + q)) for q in (0.6, 2.5, 3.75, 5.65)]
        papers.append((pts, 0.5 * (1 - ph)))
    polys(cv, papers, C('#e8dcc8'))
    cv[:] = blur(cv, 2.2) * 0.9 + cv * 0.1
    # 충격 고리(딸꾹 박자마다)
    for b in beats:
        a = u * c.dur - b * c.dur
        if a > 0: ring(cv, cx, cy, cam.s(90 + 520 * a), cam.s(10 + 18 * a), C('#ff7a3a'), 1.3 * math.exp(-a * 2.6))
    glow_dot(cv, cx, cy, cam.s(110), C('#ff5a1a'), 0.55 + 0.6 * e)
    # 넘어가는 연도 카드
    n = min(68, int(round(68 * eout(min(1, u / 0.78)))))
    yr = 1922 + n
    bx, by = cam.p(0, -10)[0] + shake, cam.p(0, -10)[1]
    poly(cv, [(bx - cam.s(95), by - cam.s(34)), (bx + cam.s(95), by - cam.s(34)), (bx + cam.s(95), by + cam.s(34)), (bx - cam.s(95), by + cam.s(34))], C('#1d1d22'), 0.9, blur_r=2)
    gtext(cv, f'{yr}', bx, by, cam.s(54), C('#f2f2f2'), shadow=0.0)
    glines(cv, [[(bx - cam.s(95), by), (bx + cam.s(95), by)]], C('#000000'), w=2, blur_r=1, k=0, core=-0.6)
    # 큰 68년
    pop = 1 + 0.08 * e
    gtext(cv, f'{n}년', cx, cy, cam.s(190) * pop, C('#ffcf3a'))
    particles(cv, 21, 26, t, C('#ffb060'), area=(0, 160, W, H), r=(1.2, 3), speed=(-20, -60), a=0.6)
    bloom(cv, 0.68, 14, 0.7); finish(cv, c.rng, vig=0.5)


# ---------------- 2. 기록책 + 트로피 ----------------
def trophy(cv, cam, x, y, s, t):
    P = lambda a, b: cam.p(x + a * s, y + b * s); S = lambda r: cam.s(r * s)
    gold, dk = C('#f0b429'), C('#b07818')
    cx, cy = P(0, 0)
    # 받침(검은 나무 상자)
    bx0, by0 = P(-62, 168); bx1, by1 = P(62, 205)
    poly(cv, [(bx0, by0), (bx1, by0), (bx1 + S(8), by1), (bx0 - S(8), by1)], C('#24150e'), 1.0)
    poly(cv, [(bx0, by0), (bx1, by0), (bx1, by0 + S(6)), (bx0, by0 + S(6))], C('#6a4a2a'), 1.0)
    poly(cv, [P(-34, 178), P(34, 178), P(34, 194), P(-34, 194)], C('#d8a838'), 0.9)
    # 손잡이(컵 뒤에서 앞으로)
    for sg in (-1, 1):
        tube(cv, bez(P(sg * 70, -88), P(sg * 150, -80), P(sg * 40, 18), 16), S(9), dk * 1.25, spec=0.95, r1=S(7))
    prof = [(-112, 86), (-100, 88), (-70, 84), (-40, 74), (-10, 56), (18, 32), (36, 16), (50, 11), (96, 10), (106, 22), (116, 24), (126, 12), (140, 16), (156, 44), (168, 52)]
    lathe(cv, cx, cy, [(S(a_), S(w_)) for a_, w_ in prof], gold, spec=1.0, rim=0.55)
    # 컵 입구(타원) + 안쪽 그늘
    sphere(cv, *P(0, -110), S(88), C('#ffd760'), 1, 0.9, 0.5, squash=0.2)
    sphere(cv, *P(0, -108), S(76), C('#5a3608'), 0.95, 0.15, 0.1, squash=0.15)
    # 움직이는 반짝 띠
    sx = math.sin(t * 2.0) * 45
    glines(cv, [[P(sx - 4, -95), P(sx * 0.6 + 2, 20)]], C('#fff6d0'), w=S(5), blur_r=5, k=0.3, core=0.45)
    gtext(cv, '68', *P(0, -45), S(50), C('#fff0b0'), shadow=0.3)


def record_book(c):
    u, t, cv = c.u, c.t, c.cv
    bg(cv, '#0a1230', '#03050f', glow='#2a3f8a', glow_xy=(0.5, 0.4), glow_r=0.8)
    cam = cam_push(cv, u, 1.0, 1.18, cx=(-20, 10), cy=(25, 15), rot=(0.04, -0.03))
    # 빛줄기
    rays = []
    for i in range(7):
        a = -1.9 + i * 0.22 + 0.05 * math.sin(t + i)
        x0, y0 = cam.p(0, -60); L = 700
        rays.append(([(x0, y0), (x0 + L * math.cos(a - 0.04), y0 + L * math.sin(a - 0.04)), (x0 + L * math.cos(a + 0.04), y0 + L * math.sin(a + 0.04))], 0.07))
    polys(cv, rays, C('#6a8aff'))
    # 책(펼침)
    P = cam.p; S = cam.s
    yb = 150
    cover = [P(-300, yb - 20), P(300, yb - 20), P(330, yb + 95), P(-330, yb + 95)]
    poly(cv, cover, C('#7a1020'), 1.0)
    poly(cv, [P(-330, yb + 95), P(330, yb + 95), P(330, yb + 108), P(-330, yb + 108)], C('#3a0610'), 1.0)
    for side in (-1, 1):
        pg = [P(0, yb - 10), P(side * 285, yb - 40), P(side * 300, yb + 80), P(0, yb + 88)]
        poly(cv, pg, C('#cfc2a6'), 1.0)
        poly(cv, [P(0, yb - 10), P(side * 60, yb - 18), P(side * 60, yb + 86), P(0, yb + 88)], C('#b8a888'), 0.45, blur_r=6)
        glines(cv, [[P(side * 70, yb + 5 + j * 15), P(side * (230 - j * 6), yb - 1 + j * 15)] for j in range(5)], C('#000000'), w=S(3), blur_r=1, k=0, core=-0.6)
    # 넘어가는 쪽
    f = (t * 0.8) % 1.0; ex = 285 * math.cos(math.pi * f); lift = 140 * math.sin(math.pi * f)
    pg = [P(0, yb - 10), P(ex, yb - 40 - lift), P(ex * 1.05, yb + 80 - lift * 0.9), P(0, yb + 88)]
    poly(cv, pg, C('#e2d6bc') * (0.75 + 0.25 * abs(math.cos(math.pi * f))), 0.95)
    label(cv, '기네스', *P(-170, yb + 25), size=30, col=(0.55, 0.08, 0.1))
    # 트로피 떠오름 + 회전 반짝
    rise = eout(min(1, u * 1.6)); bob = 6 * math.sin(t * 3)
    trophy(cv, cam, 0, -105 + 70 * (1 - rise) + bob, 0.82, t)
    for i in range(9):
        a = t * 1.3 + i * 0.7; r = 190 + 30 * math.sin(t * 2 + i)
        sx, sy = cam.p(math.cos(a) * r, -110 + math.sin(a) * r * 0.55)
        sparkle(cv, sx, sy, S(10 + 6 * math.sin(t * 5 + i)), C('#ffe7a0'), 0.8)
    particles(cv, 8, 20, t, C('#ffd27a'), r=(1, 2.5), speed=(-15, -40), a=0.5)
    bloom(cv, 0.72, 12, 0.6); finish(cv, c.rng)


# ---------------- 3. 가슴 X선 ----------------
def torso_xray(c):
    u, t = c.u, c.t
    cam = cam_push(c.cv, u, 0.86, 1.0, cx=(0, 0), cy=(-20, 30))
    con = 0.25 + 0.25 * math.sin(t * 2.4)
    torso(c.cv, cam, t, con=con, dia_glow=0.4 + 0.5 * ease(u * 1.5), scan=-300 + 640 * u)
    if u > 0.35:
        lx, ly = cam.p(0, 245)
        label(c.cv, '가슴 아래', lx, ly, size=30, box=(0.85, 0.3, 0.18))
    bloom(c.cv, 0.7, 10, 0.6); finish(c.cv, c.rng)


# ---------------- 4. 횡격막 경련 ----------------
def diaphragm_spasm(c):
    u, t = c.u, c.t
    t0 = 0.32
    con = 0.15 + 0.85 * spring((u - t0) * c.dur * 1.0, 22, 7) if u > t0 else 0.15
    jit = 0.0
    if u > t0: jit = 2.5 * math.sin(t * 70) * math.exp(-(u - t0) * 4)
    cam = cam_push(c.cv, u, 1.7, 1.9, cx=(-40, -55), cy=(95, 110))
    cam.cy += jit
    torso(c.cv, cam, t, con=con, dia_glow=1.0 if u > t0 else 0.5, nerve=min(0.999, u / t0) if u < t0 else 0.999, fibers=True, ribk=0.45, lungcol='#8cc4f0')
    if u > t0:
        a = (u - t0) * c.dur
        for k in range(2):
            ring(c.cv, *cam.p(-90, float(ydia(-90, con))), cam.s(30 + 200 * (a - k * 0.12)), cam.s(5), C('#ffb070'), 0.7 * math.exp(-max(0, a - k * 0.12) * 3) * (a > k * 0.12))
        al = min(1, a * 6)
        for x in (-150, -90, -30):
            y = float(ydia(x, con)); ax, ay = cam.p(x, y + 22); arrow(c.cv, ax, ay, ax, ay + cam.s(38), col=(1, 0.86, 0.15), w=6, a=al)
    label(c.cv, '횡격막', 110, H - 48, size=32, box=(0.85, 0.2, 0.15))
    bloom(c.cv, 0.7, 11, 0.7); finish(c.cv, c.rng)


# ---------------- 5. 공기 확 들어옴(기관) ----------------
def air_rush(c):
    u, t, cv = c.u, c.t, c.cv
    bg(cv, '#0a0f2a', '#02030a', glow='#1f3c8a', glow_xy=(0.5, 0.5), glow_r=0.8)
    cam = cam_push(cv, u, 1.0, 1.2, cx=(0, 0), cy=(-170, -40))
    P = cam.p; S = cam.s
    inf = 0.5 + 0.5 * ease(u * 1.3)
    # 폐(아래 양쪽, 부풂)
    for s in (-1, 1):
        pts = [(s * 250, 210, 120 * (0.85 + 0.15 * inf)), (s * 200, 130, 80), (s * 320, 300, 110 * (0.85 + 0.15 * inf)), (s * 180, 300, 90)]
        sblob(cv, [(*P(x, y), S(r)) for x, y, r in pts], C('#e07a8a'), k=S(60), flat=0.9, a=0.95, rim=0.6, spec=0.45, sss=0.35)
    # 기관지
    for s in (-1, 1):
        br = bez(P(0, -10), P(s * 60, 30), P(s * 190, 140), 14)
        tube(cv, br, S(44), C('#e9b9b2'), a=0.85, spec=0.55, r1=S(30))
    # 기관
    tube(cv, [P(0, -520), P(0, -5)], S(62), C('#ecc0b8'), a=0.82, spec=0.55, rim=0.45)
    # 연골 고리(C자)
    for j in range(15):
        y = -500 + j * 34
        arc = [P(x, y + 14 * math.sqrt(max(0, 1 - (x / 60) ** 2))) for x in np.linspace(-60, 60, 9)]
        tube(cv, arc, S(7), C('#fbe6dc'), a=0.8, spec=0.8)
    # 공기 흐름(빠른 줄무늬)
    R = np.random.default_rng(9); streaks = []; heads = []
    spd = 1.2 + 1.6 * ease(u * 2)
    for i in range(46):
        ph = (R.uniform(0, 1) + t * spd * R.uniform(0.7, 1.3)) % 1.0
        side = -1 if i % 2 else 1; ox = R.uniform(-40, 40)
        def pos(p):
            if p < 0.62:
                return (ox * (1 - 0.3 * p), -560 + p / 0.62 * 555)
            q = (p - 0.62) / 0.38; return (ox * 0.7 * (1 - q) + side * (60 * q + 130 * q * q), -5 + 150 * q)
        x1, y1 = pos(ph); x0, y0 = pos(max(0, ph - 0.07))
        streaks.append([P(x0, y0), P(x1, y1)]); heads.append(P(x1, y1))
    glines(cv, streaks, C('#bfefff'), w=S(3), blur_r=5, k=0.3, core=0.6)
    for hx, hy in heads: glow_dot(cv, hx, hy, S(4), C('#e8fbff'), 0.6)
    label(cv, '공기', 560, 70, size=32, box=(0.12, 0.45, 0.75))
    ay = 105 + 20 * ((t * 2.5) % 1.0)
    arrow(cv, 520, ay, 520, ay + 90, col=(0.75, 0.95, 1.0), w=6, a=0.9)
    bloom(cv, 0.72, 10, 0.6); finish(cv, c.rng)


# ---------------- 6. 성문 닫힘(위에서 본 성대) ----------------
def glottis_scene(cv, cam, t, close, vib=0.0, air=0.0):
    bg(cv, '#4a1018', '#120306', glow='#b04050', glow_xy=(0.5, 0.48), glow_r=0.75)
    P = cam.p; S = cam.s
    gap = lerp(118, 4, close)
    # 바깥 점막 주름(양 옆 벽)
    for s in (-1, 1):
        sblob(cv, [(*P(s * 260, -40), S(120)), (*P(s * 230, 120), S(110)), (*P(s * 200, -200), S(90)), (*P(s * 300, 230), S(110))], C('#c55a62'), k=S(110), rim=0.5, spec=0.35, sss=0.4, flat=0.9)
    # 어두운 숨길(기관 안)
    hole = [P(0, -150)] + [P(-gap * f - 6, -150 + 290 * f) for f in (0.35, 0.7, 1.0)] + [P(gap * f + 6, -150 + 290 * f) for f in (1.0, 0.7, 0.35)]
    poly(cv, hole, C('#0a0204'), 0.97, blur_r=4)
    if close < 0.9:   # 안쪽 기관 고리
        for k in range(4):
            yy = -40 + 50 * k + 20 * math.sin(t * 2); ww = gap * 0.55 * (1 - close)
            glines(cv, [[P(-ww, yy), P(0, yy + 8), P(ww, yy)]], C('#6a2030'), w=S(3), blur_r=3, k=0.2, core=0.4)
    # 가성대(바깥쪽 분홍 주름)
    for s in (-1, 1):
        tube(cv, bez(P(s * 14, -175), P(s * (gap * 0.6 + 60), -40), P(s * (gap + 82), 135), 16), S(28), C('#d9767e'), spec=0.4, r1=S(34), sss=0.4)
    # 진짜 성대(진주빛 흰 띠)
    for s in (-1, 1):
        wob = vib * math.sin(t * 90 + s) * 3
        tube(cv, bez(P(s * 3, -160), P(s * (gap * 0.5 + 4) + wob, -10), P(s * (gap + 6), 140), 18), S(15), C('#f6ebe6'), spec=0.85, r1=S(21), rim=0.3)
    # 피열연골(뒤쪽 둥근 혹)
    for s in (-1, 1):
        sphere(cv, *P(s * (gap + 34), 178), S(44), C('#d98088'), 1, 0.5, 0.4, None, 0.35)
    # 후두개(위쪽 잎)
    tube(cv, bez(P(-190, -205), P(0, -330), P(190, -205), 20), S(30), C('#e8949a'), spec=0.5)
    if air > 0:   # 빨려 들어가는 공기
        R = np.random.default_rng(4); ls = []
        for i in range(26):
            a = R.uniform(0, 6.28); ph = (R.uniform(0, 1) + t * 1.8) % 1.0; r0 = 330 * (1 - ph); r1 = r0 - 50
            ls.append([P(math.cos(a) * r0 * 0.7, -10 + math.sin(a) * r0 * 0.6), P(math.cos(a) * max(0, r1) * 0.7, -10 + math.sin(a) * max(0, r1) * 0.6)])
        glines(cv, ls, C('#d8f6ff'), w=S(2.5), blur_r=4, k=0.25 * air, core=0.5 * air)


def glottis_close(c):
    u, t, cv = c.u, c.t, c.cv
    tc = 0.46
    cl = 0.0 if u < tc else min(1.0, spring((u - tc) * c.dur, 30, 9))
    cam = cam_push(cv, u, 1.0, 1.2, cx=(0, 0), cy=(-10, 0), rot=(0.02, -0.02))
    if u > tc: cam.cy += 4 * math.sin(t * 80) * math.exp(-(u - tc) * 8)
    glottis_scene(cv, cam, t, cl, vib=0.0, air=1.0 if u < tc else max(0, 1 - (u - tc) * 8))
    if u > tc:
        a = (u - tc) * c.dur
        ring(cv, *cam.p(0, 0), cam.s(30 + 420 * a), cam.s(10), C('#fff2d8'), 1.4 * math.exp(-a * 4))
        glow_dot(cv, *cam.p(0, -10), cam.s(40), C('#fff0e0'), 0.8 * math.exp(-a * 5))
    v = 0.035 * min(1, u / tc)
    label(cv, f'{v:.3f}초', 112, 48, size=34, col=(1, 1, 1), box=(0.12, 0.12, 0.16) if u < tc else (0.8, 0.15, 0.15))
    lx, ly = cam.p(250, -120)
    label(cv, '성대', lx, ly, size=32, box=(0.3, 0.3, 0.38))
    bloom(cv, 0.75, 10, 0.55); finish(cv, c.rng)


# ---------------- 7. '딸꾹' 소리 파형 ----------------
def hic_wave(c):
    u, t, cv = c.u, c.t, c.cv
    cam = cam_push(cv, u, 0.55, 0.62, cx=(0, 0), cy=(0, 0))
    glottis_scene(cv, cam, t, 1.0, vib=0.6)
    cv[:] = blur(cv, 6) * 0.22
    bg2 = np.zeros_like(cv); bg(bg2, '#1a0a2e', '#05020c', glow='#4a2a8a', glow_xy=(0.5, 0.5), glow_r=0.7)
    cv[:] = cv + bg2 * 0.55
    tb = 0.42 * c.dur; a = t - tb
    cx, cy = W / 2, H * 0.56
    # 동심 소리 고리
    for k in range(3):
        ak = a - k * 0.09
        if ak > 0: ring(cv, cx, cy, 40 + 520 * ak, 7 + 10 * ak, C('#ffd84a'), 1.2 * math.exp(-ak * 2.4))
    # 오실로스코프 파형
    xs = np.linspace(0, W, 240)
    d = np.abs(xs - cx); r = max(0, a) * 520; A = 120 * math.exp(-max(0, a) * 1.6) if a > 0 else 0
    pre = 14 * ease(t / max(0.01, tb)) if a < 0 else 0
    yv = cy + (4 + pre) * np.sin(xs * 0.05 + t * 9) - A * np.exp(-((d - r) / 55) ** 2) * np.sin((d - r) * 0.11) - (A * 0.9 * np.exp(-(d / 30) ** 2) * math.exp(-max(0, a) * 8) if a > 0 else 0)
    pts = list(zip(xs, yv))
    glines(cv, [pts], C('#ffcf40'), w=4, blur_r=9, k=0.55, core=1.0)
    glines(cv, [[(0, cy + 70), (W, cy + 70)], [(0, cy - 70), (W, cy - 70)]], C('#5a4a9a'), w=1, blur_r=2, k=0.05, core=0.3)
    # 가운데 닫힌 성문 작은 그림
    sphere(cv, cx, cy, 26, C('#f6ebe6'), 0.9, 0.8, 0.4, squash=0.35)
    glines(cv, [[(cx - 22, cy), (cx + 22, cy)]], C('#000000'), w=2, blur_r=1, k=0, core=-0.7)
    if a > 0:
        s = spring(a * 1.2, 14, 6)
        gtext(cv, '딸꾹!', cx, cy - 150 - 10 * math.sin(t * 6), 34 * (0.4 + 0.6 * s), C('#ffffff'), a=min(1, a * 8))
    bloom(cv, 0.7, 12, 0.7); finish(cv, c.rng)


# ---------------- 8~10. 자궁 속 태아 ----------------
FETUS_BODY = [(-48, -82, 62), (-86, -64, 30), (-22, -32, 28), (18, -30, 42), (-2, 4, 42), (42, 18, 46), (6, 44, 44),
              (40, 70, 46), (24, 104, 42), (-2, 116, 34)]
FETUS_LEG = [(-6, 100, 30), (-36, 84, 26), (-62, 66, 22), (-76, 82, 18), (-80, 104, 16), (-66, 124, 14), (-48, 134, 12)]
FETUS_ARM = [(-14, -4, 16), (-36, 14, 13), (-54, 4, 12), (-70, -14, 11), (-80, -26, 11)]


def fetus_pts(cam, part, dx=0, dy=0, sc=1.0, breath=0.0):
    out = []
    for i, (x, y, r) in enumerate(part):
        rr = r * (1 + (0.04 * breath if part is FETUS_BODY and 3 <= i <= 6 else 0))
        out.append((*cam.p(dx + x * sc, dy + y * sc), cam.s(rr * sc)))
    return out


def draw_fetus(cv, cam, dy=0.0, breath=0.0, a=0.97):
    col = C('#f2b08c'); rimc = C('#ffd9a8'); k = cam.s(34)
    sblob(cv, fetus_pts(cam, FETUS_BODY, 0, dy, 1.0, breath), col, k=k, a=a, rim=0.9, spec=0.45, sss=0.6, rimcol=rimc)
    sblob(cv, fetus_pts(cam, FETUS_LEG, 0, dy), col * 1.04, k=cam.s(16), a=a, rim=0.9, spec=0.45, sss=0.6, rimcol=rimc)
    sblob(cv, fetus_pts(cam, FETUS_ARM, 0, dy), col * 1.06, k=cam.s(12), a=a, rim=0.9, spec=0.5, sss=0.6, rimcol=rimc)
    # 감은 눈·귀(아주 은은하게)
    ex, ey = cam.p(-74, -78 + dy)
    glines(cv, [[(ex - cam.s(8), ey), (ex, ey + cam.s(3)), (ex + cam.s(8), ey)]], C('#000000'), w=max(1, cam.s(2)), blur_r=1, k=0, core=-0.25 * a)


def womb(cv, cam, t, jolt=0.0, fa=0.95, ripple=None, inner=False):
    bg(cv, '#2a0810', '#0a0204', glow='#7a2030', glow_xy=(0.5, 0.5), glow_r=0.8)
    P = cam.p; S = cam.s
    breath = math.sin(t * 1.3)
    # 자궁(반투명 큰 구)
    wx, wy = P(0, 0)
    glow_dot(cv, wx, wy, S(170), C('#ff7a4a'), 0.22)
    sphere(cv, wx, wy, S(270 + 4 * breath), C('#c8505a'), 0.42, 0.45, 0.9, C('#ff9a7a'), 0.6)
    glow_dot(cv, wx - S(30), wy + S(10), S(120), C('#ffb070'), 0.25)
    # 표면 혈관
    vs = []
    for k in range(6):
        a0 = k * 1.05 + 0.3
        vs.append([P(math.cos(a0 + q * 0.5) * 262 * (0.92 + 0.08 * math.sin(q * 5 + k)), math.sin(a0 + q * 0.5) * 262 * (0.92 + 0.06 * math.cos(q * 4))) for q in np.linspace(0, 1, 12)])
    glines(cv, vs, C('#ff5060'), w=S(2.5), blur_r=4, k=0.12, core=0.35)
    # 태반(오른쪽 위 벽)
    sblob(cv, [(*P(150, -170), S(60)), (*P(195, -110), S(55)), (*P(105, -205), S(45))], C('#a02a3a'), k=S(40), a=0.9, rim=0.4, spec=0.4, sss=0.4)
    # 양수 속 입자
    particles(cv, 3, 30, t, C('#ffd0b0'), area=(int(wx - S(240)), int(wy - S(240)), int(wx + S(240)), int(wy + S(240))), r=(1, 2.8), speed=(-6, -16), a=0.35)
    dy = -14 * jolt
    # 탯줄
    cord = bez(P(10, 55 + dy), P(110, 90), P(200, -40), 24, P(165, -140))
    tube(cv, cord, S(9), C('#e9d0d6'), a=0.95, spec=0.7, sss=0.3)
    tw = [cord[i] for i in range(0, 24, 3)]
    for i, q in enumerate(tw[1:-1]): glow_dot(cv, q[0], q[1], S(3), C('#ffe8f0'), 0.25)
    # 뒤 빛(실루엣 테두리)
    hx, hy = P(-10, 20 + dy); glow_dot(cv, hx, hy, S(150), C('#ffb060'), 0.2)
    draw_fetus(cv, cam, dy, breath, fa)
    # 심장 박동(분당 약 140회)
    hb = max(0, math.sin(t * 2 * math.pi * 2.33)) ** 6
    cx, cy = P(0, 14 + dy); glow_dot(cv, cx, cy, S(12), C('#ff3a4a'), 0.35 + 0.8 * hb)
    if ripple is not None:
        for a in ripple:
            if a > 0:
                ring(cv, *P(10, 40 + dy), S(30 + 300 * a), S(5 + 5 * a), C('#ffe6c0'), 0.9 * math.exp(-a * 2.6))


def fetus(c):
    u, t = c.u, c.t
    cam = cam_push(c.cv, u, 0.88, 1.08, cx=(10, 0), cy=(-20, 0), rot=(0.05, -0.02))
    womb(c.cv, cam, t)
    if u > 0.3:
        label(c.cv, '아기', *cam.p(-170, -140), size=32, box=(0.75, 0.35, 0.25))
    bloom(c.cv, 0.7, 14, 0.65); finish(c.cv, c.rng)


def fetus_hic(c):
    u, t = c.u, c.t
    hs = [0.18 * c.dur, 0.66 * c.dur]
    j = sum(hic_env(t, h, 0.04, 0.16) for h in hs)
    cam = cam_push(c.cv, u, 1.75, 1.95, cx=(-20, -10), cy=(10, 10))
    cam.cy += 3 * j
    womb(c.cv, cam, t, jolt=j, ripple=[t - h for h in hs])
    # 가슴 속 횡격막 반짝(딸꾹 순간)
    P = cam.p
    arc = [P(x, 44 - 12 * math.cos((x - 15) / 34) - 14 * j) for x in np.linspace(-15, 48, 10)]
    glines(c.cv, [arc], C('#ff6a3a'), w=cam.s(4), blur_r=8, k=0.6 * j, core=0.9 * j)
    glow_dot(c.cv, *P(15, 38), cam.s(14), C('#ff7a3a'), 0.3 * j)
    if j > 0.08:
        label(c.cv, '딸꾹!', 140, 90 - 14 * j, size=34, col=(1, 0.95, 0.4))
    bloom(c.cv, 0.7, 14, 0.7); finish(c.cv, c.rng)


def breath_practice(c):
    u, t = c.u, c.t
    cam = cam_push(c.cv, u, 2.05, 2.3, cx=(-5, 10), cy=(0, 12))
    womb(c.cv, cam, t, fa=0.5)
    c.cv *= 0.8
    P, S = cam.p, cam.s
    rep = 0.5 - 0.5 * math.cos(t * 2 * math.pi * 1.6)      # 1초에 1.6번 '연습'
    # 폐(작게 접힌 분홍) — 횡격막이 내려가면 살짝 늘어남
    sblob(c.cv, [(*P(14, -8), S(20 + 2 * rep)), (*P(28, 10 + 3 * rep), S(19 + 2 * rep)), (*P(2, 12 + 3 * rep), S(16 + 2 * rep))], C('#ff9aa8'), k=S(10), a=0.95, rim=0.7, spec=0.6)
    sphere(c.cv, *P(-8, 22), S(10 * (1 + 0.08 * max(0, math.sin(t * 14.6)) ** 6)), C('#d8404a'), 0.9, 0.6, 0.4)
    # 횡격막(돔 → 납작)
    arc = [P(x, 44 + 7 * rep - (11 - 8 * rep) * math.cos((x - 16) / 30)) for x in np.linspace(-20, 52, 14)]
    glines(c.cv, [arc], C('#ff7a3a'), w=S(4), blur_r=9, k=0.35 + 0.45 * rep, core=0.0)
    tube(c.cv, arc, S(4.2), C('#ff5a44') * (1 + 0.3 * rep), spec=0.7)
    for x in (0, 18, 36):
        ax, ay = P(x, 54 + 7 * rep); arrow(c.cv, ax, ay, ax, ay + S(8 + 6 * rep), col=(1, 0.86, 0.2), w=4, a=0.4 + 0.6 * rep)
    # 뇌 → 횡격막 신호
    npts = bez(P(-50, -86), P(-20, -50), P(8, 0), 16, P(14, 34))
    glines(c.cv, [npts], C('#ffe08a'), w=S(1.3), blur_r=3, k=0.12, core=0.45)
    pulse_along(c.cv, npts, (t * 1.6) % 1.0, C('#ffd23a'), S(3.5), n=1)
    for k in range(3):   # 연습 횟수 점
        on = 1.0 if (t * 1.6) > k + 0.5 else 0.22
        glow_dot(c.cv, 610 + k * 32, 470, 7, C('#7affc0'), on)
    label(c.cv, '호흡근', 610, 420, size=32, box=(0.85, 0.25, 0.2))
    bloom(c.cv, 0.72, 12, 0.6); finish(c.cv, c.rng)


# ---------------- 끝: 딸꾹질하는 폐 캐릭터 ----------------
def end(c):
    # share·ask 두 줄에 걸쳐 이어지도록 전체 시간(T)으로 움직임
    cv = c.cv; t = c.T
    bg(cv, '#2a1440', '#0c0618', glow='#8a4ab0', glow_xy=(0.5, 0.32), glow_r=0.65)
    cam = Cam(cv, 0, -25 + 4 * math.sin(t * 0.9), 1.03 + 0.03 * math.sin(t * 0.6))
    P, S = cam.p, cam.s
    per = 1.1; ph = (t % per) / per
    hop = math.sin(min(1, ph / 0.45) * math.pi) if ph < 0.45 else 0.0
    sq = hic_env(ph, 0.0, 0.03, 0.08) * 0.18 - (0.1 * math.exp(-((ph - 0.47) / 0.04) ** 2))
    y0 = -92 - 36 * hop
    sx, sy = 1 - sq * 0.6, 1 + sq
    # 바닥 그림자
    gx, gy = P(0, 30)
    poly(cv, [(gx + S(95) * (1 - 0.35 * hop) * math.cos(a), gy + S(14) * (1 - 0.35 * hop) * math.sin(a)) for a in np.linspace(0, 6.28, 24)], C('#000000'), 0.45, blur_r=8)
    def Q(x, y): return P(x * sx * 0.97, y0 + y * sy * 0.97)
    Sc = lambda r: S(r * 0.97)
    # 기관(머리 위 줄기)
    tube(cv, [Q(0, -150), Q(0, -95)], Sc(14), C('#ffc4cc'), spec=0.8)
    for k in range(3):
        a_, b_ = Q(-13, -140 + k * 16), Q(13, -140 + k * 16)
        glines(cv, [[a_, b_]], C('#ffffff'), w=Sc(2), blur_r=2, k=0.05, core=0.3)
    # 몸(두 엽이 붙은 말랑한 폐)
    pts = [(-52, -55, 52), (-62, -5, 60), (-48, 40, 50), (52, -55, 50), (60, -5, 58), (46, 38, 48), (0, -60, 34)]
    sblob(cv, [(*Q(x, y), Sc(r)) for x, y, r in pts], C('#ff8aa0'), spec=0.85, rim=0.7, sss=0.5)
    # 볼 홍조
    for s in (-1, 1): glow_dot(cv, *Q(s * 58, 2), Sc(10), C('#ff4a70'), 0.5)
    # 눈(깜빡)
    blink = 1.0 if (t % 2.3) > 0.12 else 0.15
    for s in (-1, 1):
        ex, ey = Q(s * 34, -30)
        sphere(cv, ex, ey, Sc(16), C('#ffffff'), 1, 0.6, 0.2, squash=blink)
        if blink > 0.5:
            sphere(cv, ex + Sc(2), ey + Sc(3) - Sc(4) * hop, Sc(9), C('#1a0a14'), 1, 0.9, 0.2)
            glow_dot(cv, ex - Sc(2), ey - Sc(2) - Sc(4) * hop, Sc(2.5), C('#ffffff'), 1.0)
    # 입: 딸꾹 순간 'o', 평소 미소
    mx, my = Q(0, 2)
    if ph < 0.35:
        sphere(cv, mx, my, Sc(9), C('#7a1030'), 1, 0.4, 0.2, squash=1.2)
    else:
        glines(cv, [[Q(x, 0 + 6 * (1 - (x / 12) ** 2)) for x in np.linspace(-12, 12, 8)]], C('#5a0a20'), w=Sc(3), blur_r=1, k=0, core=-0.6)
    # 딸꾹 방울(입에서 솟는 고리)
    for k in range(3):
        a = ((t - k * per) % (per * 3)) if t > k * per else -1
        if 0 < a < 1.4:
            bx, by = P(70 + 30 * a, y0 - 40 - 110 * a)
            ring(cv, bx, by, S(10 + 8 * a), S(2.5), C('#ffffff'), 0.9 * (1 - a / 1.4))
    if ph < 0.4:
        label(cv, '딸꾹!', *P(120, -230), size=30, col=(1, 0.95, 0.45))
    for i in range(7):
        a = t * 0.9 + i * 0.9; r = 165 + 15 * math.sin(t * 2 + i)
        sx2, sy2 = P(math.cos(a) * r, -110 + math.sin(a) * r * 0.55)
        sparkle(cv, sx2, sy2, S(7 + 5 * math.sin(t * 6 + i)), C('#ffe6ff'), 0.8)
    bloom(cv, 0.72, 12, 0.6); finish(cv, c.rng, vig=0.4)


SHOTS = {'record_68': record_68, 'record_book': record_book, 'torso_xray': torso_xray, 'diaphragm_spasm': diaphragm_spasm,
         'air_rush': air_rush, 'glottis_close': glottis_close, 'hic_wave': hic_wave, 'fetus': fetus, 'fetus_hic': fetus_hic,
         'breath_practice': breath_practice, 'end': end}
