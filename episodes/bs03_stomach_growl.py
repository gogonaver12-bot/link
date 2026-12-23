"""#3 배에서 꼬르륵 소리가 나는 진짜 이유 — 장면 모듈.
과학: 위·소장이 비면 이동성 운동 복합체(MMC)가 약 90~120분마다 돌아옴. 3상(강한 수축 띠)이 위에서 소장 끝까지
내려가며 남은 찌꺼기·세균을 대장 쪽으로 쓸어냄. 빈 장에선 공기·액체가 움직여 꼬르륵(복명)이 크게 들리고,
먹은 뒤에도 소리는 나지만 음식이 덮어 작게 들림.
"""
import math, numpy as np
from PIL import Image, ImageDraw, ImageFilter
from bsx import *
from bsx import _box

# ---------- 색 ----------
WALL = C('#e9867c'); LUMEN = C('#5a1622'); GUT = C('#f0a28f'); COLON = C('#b98478')
GAS = C('#dff4ff'); RINGC = C('#ffb25c'); CYAN = C('#6fd6ff'); RUGA = C('#b9505a')
FOODS = [C('#d9a54a'), C('#8fb04e'), C('#c7703e'), C('#e8cf72'), C('#a8583a')]

# ---------- 경로 도우미 ----------
def chaikin(pts, it=3):
    p = np.asarray(pts, float)
    for _ in range(it):
        q = p[:-1] * 0.75 + p[1:] * 0.25; r = p[:-1] * 0.25 + p[1:] * 0.75
        p = np.vstack([p[:1], np.stack([q, r], 1).reshape(-1, 2), p[-1:]])
    return p

def resample(pts, step):
    pts = np.asarray(pts, float); seg = np.hypot(*np.diff(pts, axis=0).T); cum = np.concatenate([[0], np.cumsum(seg)])
    n = max(2, int(cum[-1] / step) + 1); s = np.linspace(0, cum[-1], n)
    return np.stack([np.interp(s, cum, pts[:, 0]), np.interp(s, cum, pts[:, 1])], 1)

def arclen(p):
    return np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])

# 위(앞에서 본 모습: 몸 왼쪽 = 화면 오른쪽). 들문(식도) → 위바닥 → 위몸통 → 큰굽이 → 날문
_SC = np.array([(86, -196), (108, -170), (118, -132), (110, -94), (86, -62), (50, -44), (10, -44), (-26, -56), (-50, -74)], float)
_SR = np.array([40, 46, 46, 43, 39, 33, 27, 21, 15], float)
ST_P = resample(chaikin(_SC, 3), 13); _t = np.linspace(0, 1, len(ST_P))
ST_R = np.interp(_t, np.linspace(0, 1, len(_SR)), _SR) * 0.62
ST_S = arclen(ST_P)
FUNDUS = (126, -206, 27)
CHAR = [(108, -178, 40), (112, -128, 40), (88, -84, 35), (46, -60, 29), (4, -62, 23), (-32, -76, 16), (124, -204, 30)]
ESO = [(70, -330), (74, -270), (80, -215)]

# 샘창자(C자) + 빈창자·돌창자 고리 → 돌막창자 이음부(화면 왼쪽 아래)
_ip = [(-54, -76), (-86, -70), (-104, -42), (-104, -6), (-84, 20), (-44, 32), (0, 30), (36, 22), (70, 30), (118, 40), (146, 60)]
_X = 136
for _k in range(5):
    _y = 66 + 41 * _k
    _xs = np.linspace(_X, -_X, 22) if _k % 2 == 0 else np.linspace(-_X, _X, 22)
    for _x in _xs: _ip.append((_x + 6 * math.sin(_x * 0.09 + _k), _y + 13 * math.sin(_x * 0.047 + _k * 1.9) + 6 * math.sin(_x * 0.11 + _k * 3.1)))
    if _k < 4: _ip.append(((-1 if _k % 2 == 0 else 1) * (_X + 22), _y + 20))
_ip += [(-160, 244), (-186, 236)]
IN_P = resample(chaikin(_ip, 3), 8)
IN_R = np.full(len(IN_P), 15.5); IN_R[:40] = np.linspace(12, 15.5, 40)
IN_S = arclen(IN_P) + ST_S[-1] + 6
GI_LEN = IN_S[-1]
COLON_P = resample(chaikin([(-186, 236), (-200, 200), (-202, 60), (-196, 0), (-170, -14), (-60, -4), (60, -8), (170, -20), (194, 10), (198, 120),
                            (196, 200), (170, 248), (120, 262)], 3), 10)

def gi_point(s):
    """위장관 길이 s(월드) → (점, 반지름, 접선)."""
    if s <= ST_S[-1]:
        P, S, R = ST_P, ST_S, ST_R * 1.6
    else:
        P, S, R = IN_P, IN_S, IN_R
    x = np.interp(s, S, P[:, 0]); y = np.interp(s, S, P[:, 1]); r = np.interp(s, S, R)
    i = int(np.clip(np.searchsorted(S, s), 1, len(S) - 1)); d = P[i] - P[i - 1]; d = d / (np.hypot(*d) + 1e-6)
    return np.array([x, y]), r, d

def vtube(cv, pts, rads, col, a=1.0, spec=0.5, rim=0.35, sss=0.25, cols=None):
    """점마다 반지름이 다른 관(이음매 없이)."""
    pts = np.asarray(pts, np.float32); rads = np.asarray(rads, np.float32)
    rm = rads.max() + 2
    b = _box(cv, pts[:, 0].min() - rm, pts[:, 1].min() - rm, pts[:, 0].max() + rm, pts[:, 1].max() + rm)
    if not b: return
    x0, y0, x1, y1 = b; yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    best = np.full(xx.shape, 1e9, np.float32); bvx = np.zeros_like(xx); bvy = np.zeros_like(xx); brad = np.ones_like(xx); bi = np.zeros_like(xx)
    for i in range(len(pts) - 1):
        ax, ay = pts[i]; bx, by = pts[i + 1]; vx, vy = bx - ax, by - ay; ll = vx * vx + vy * vy + 1e-6
        tt = np.clip(((xx - ax) * vx + (yy - ay) * vy) / ll, 0, 1)
        qx, qy = ax + tt * vx - xx, ay + tt * vy - yy; d = np.hypot(qx, qy)
        rad = rads[i] + (rads[i + 1] - rads[i]) * tt; dn = d / rad
        sel = dn < best
        best = np.where(sel, dn, best); bvx = np.where(sel, -qx, bvx); bvy = np.where(sel, -qy, bvy); brad = np.where(sel, rad, brad); bi = np.where(sel, i + tt, bi)
    s_ = np.clip(best, 0, 1); dz = np.sqrt(np.clip(1 - s_ * s_, 0, 1)); nn = np.hypot(bvx, bvy) + 1e-6
    n = np.stack([bvx / nn * s_, bvy / nn * s_, dz], -1)
    m = np.clip((1 - best) * brad * 0.9, 0, 1)
    if cols is not None:
        cols = np.asarray(cols, np.float32); k = np.clip(bi, 0, len(cols) - 1)
        i0 = np.floor(k).astype(int); i1 = np.minimum(i0 + 1, len(cols) - 1); f = (k - i0)[..., None]
        cc = cols[i0] * (1 - f) + cols[i1] * f
    else: cc = np.asarray(col, np.float32)
    c = shade(n, cc, spec, 26, 0.3, rim, None, sss)
    m = (m * a)[..., None]; cv[y0:y1, x0:x1] = cv[y0:y1, x0:x1] * (1 - m) + c * m

def big_blobs(cv, pts, col, **kw):
    if not pts: return
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]; rm = max(p[2] for p in pts) * 3.2
    b = _box(cv, min(xs) - rm, min(ys) - rm, max(xs) + rm, max(ys) + rm)
    if b: blobs(cv, pts, col, bbox=b, **kw)

def soft_blob(cv, pts, col, spec=0.5, rim=0.45, sss=0.35, a=1.0, soft=0.28):
    """매끈한 말랑 덩어리: 메타볼 모양 + 흐린 높이맵 법선(혹 없음)."""
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]; rm = max(p[2] for p in pts) * 2.2
    b = _box(cv, min(xs) - rm, min(ys) - rm, max(xs) + rm, max(ys) + rm)
    if not b: return
    x0, y0, x1, y1 = b; yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32); f = np.zeros_like(xx)
    for (px, py, r) in pts: f += r * r / ((xx - px) ** 2 + (yy - py) ** 2 + 1.0)
    m = np.clip((f - 1.0) * 6, 0, 1)
    rr = max(2, int(np.median([p[2] for p in pts]) * soft))
    h = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(rr))).astype(np.float32) / 255
    h = np.sqrt(np.clip(h, 0, 1)) * rr * 1.6
    gy, gx = np.gradient(h); n = np.stack([-gx, -gy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    c = shade(n, np.asarray(col, np.float32), spec, 24, 0.32, rim, None, sss)
    m = (m * a)[..., None]; cv[y0:y1, x0:x1] = cv[y0:y1, x0:x1] * (1 - m) + c * m

# ---------- 효과 도우미 ----------
def rings(cv, x, y, t, col, n=4, rate=0.9, r0=10, maxr=260, w=5, k=0.8, damp=1.6, sq=1.0):
    b = _box(cv, x - maxr - 3 * w, y - maxr * sq - 3 * w, x + maxr + 3 * w, y + maxr * sq + 3 * w)
    if not b: return
    x0, y0, x1, y1 = b; yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    d = np.hypot(xx - x, (yy - y) / sq); g = np.zeros_like(d)
    for i in range(n):
        ph = (t * rate + i / n) % 1.0; R = r0 + ph * (maxr - r0); amp = k * (1 - ph) ** damp * min(1, ph * 8)
        g += np.exp(-((d - R) / w) ** 2) * amp
    cv[y0:y1, x0:x1] += np.asarray(col, np.float32) * g[..., None]

def sparkle(cv, x, y, s, col, k=1.0):
    b = _box(cv, x - s, y - s, x + s, y + s)
    if not b or s < 2: return
    x0, y0, x1, y1 = b; yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dx = np.abs(xx - x) / s; dy = np.abs(yy - y) / s
    g = np.exp(-(dx * 12) ** 2) * np.clip(1 - dy, 0, 1) ** 2 + np.exp(-(dy * 12) ** 2) * np.clip(1 - dx, 0, 1) ** 2 + np.exp(-(dx * dx + dy * dy) * 40)
    cv[y0:y1, x0:x1] += np.asarray(col, np.float32) * (g * k)[..., None]

def bubble(cv, x, y, r, a=0.6):
    sphere(cv, x, y, r, GAS * 0.9, a * 0.55, 0.95, 0.9, CYAN, 0.1)
    glow_dot(cv, x - r * 0.35, y - r * 0.4, max(1.0, r * 0.18), C('#ffffff'), 0.7 * a)

def body_outline(cv, cam, k=0.35):
    """몸통 실루엣 테두리(홀로그램 느낌)."""
    H, W = cv.shape[:2]; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy = cam.p(0, -20); ax, ay = cam.s(265), cam.s(330)
    d = (np.abs((xx - cx) / ax) ** 2.6 + np.abs((yy - cy) / ay) ** 2.6) ** (1 / 2.6)
    g = np.exp(-((d - 1) / 0.012) ** 2) * k + np.clip(1 - d, 0, 1) ** 0.5 * 0.06
    cv += CYAN * g[..., None] * 0.6

def wave_q(S, sw, w=42):
    if sw is None: return np.zeros_like(S)
    return np.exp(-((S - sw) / w) ** 2)

def ring_band(cv, cam, s, k=1.0, wide=1.0):
    """수축 고리: 관을 감싼 밝은 띠 + 빛."""
    p, r, d = gi_point(s); nrm = np.array([-d[1], d[0]])
    for off in (-7, 0, 7):
        c = p + d * off * wide
        a_ = cam.p(*(c + nrm * r * 0.78)); b_ = cam.p(*(c - nrm * r * 0.78))
        tube(cv, [a_, b_], cam.s(2.6 if off else 3.4), RINGC * (1.15 if off == 0 else 0.9), a=0.85 * k, spec=0.8)
    x, y = cam.p(*p); glow_dot(cv, x, y, cam.s(r * 1.5), RINGC, 0.75 * k); glow_dot(cv, x, y, cam.s(r * 0.6), C('#fff0c0'), 0.5 * k)

# ---------- 위 ----------
def stomach(cv, cam, t, q=None, cut=0.0, wob=0.0, food=0.0, gas=0.0, glaze=True, pocket=0.0, swell=1.0):
    q = np.zeros(len(ST_P)) if q is None else q
    tube(cv, [cam.p(*p) for p in ESO], cam.s(13), WALL * 0.95, spec=0.45, r1=cam.s(15))
    pts = []
    for j, (p, r) in enumerate(zip(ST_P, ST_R)):
        rr = r * swell * (1 - 0.32 * q[j]) * (1 + wob * 0.045 * math.sin(t * 34 + j * 1.3))
        x, y = cam.p(*p); pts.append((x, y, cam.s(rr)))
    fx, fy = cam.p(FUNDUS[0], FUNDUS[1]); pts.append((fx, fy, cam.s(FUNDUS[2] * swell * (1 + wob * 0.04 * math.sin(t * 29)))))
    soft_blob(cv, pts, WALL, spec=0.6, rim=0.45, sss=0.3)
    if cut > 0:
        inner = [(x, y, r * 0.74) for x, y, r in pts]
        lum = LUMEN if food <= 0 else LUMEN * (1 - food) + C('#9a6a2e') * food
        soft_blob(cv, inner, lum, spec=0.2, rim=0.1, a=0.9 * cut, sss=0.5)
        for off in (-0.75, -0.38, 0.0, 0.38, 0.75):       # 주름(위벽 점막 주름)
            rp = [cam.p(*(p + np.array([0.0, 1.0]) * 0)) for p in ST_P]
            line = []
            for j in range(1, len(ST_P) - 1):
                d = ST_P[j + 1] - ST_P[j - 1]; d = d / np.hypot(*d); nrm = np.array([-d[1], d[0]])
                w = off + 0.06 * math.sin(j * 1.7 + t * 2 + off * 9)
                line.append(cam.p(*(ST_P[j] + nrm * ST_R[j] * swell * 1.5 * w)))
            tube(cv, line, cam.s(3.6), RUGA, a=0.45 * cut * (1 - 0.8 * food), spec=0.4)
        if gas > 0:
            # 위바닥 공기주머니 + 떠오르는 방울
            px, py = cam.p(FUNDUS[0] - 6, FUNDUS[1] - 4)
            if pocket > 0:
                sphere(cv, px, py, cam.s(17 * (1 + 0.06 * math.sin(t * 7))), GAS, 0.32 * gas * pocket, 0.95, 0.9, CYAN, 0.1, squash=0.8)
            R = np.random.default_rng(5)
            for i in range(16):
                j = R.integers(1, len(ST_P) - 1); ph = (R.uniform() + t * R.uniform(0.25, 0.55)) % 1
                base = ST_P[j]; r = ST_R[j] * swell
                ox = R.uniform(-0.45, 0.45) * r + 4 * math.sin(t * 3 + i)
                oy = (0.45 - 1.2 * ph) * r
                x, y = cam.p(base[0] + ox, base[1] + oy)
                bubble(cv, x, y, cam.s(R.uniform(2.5, 6.5)), gas * min(1, (1 - ph) * 4))
        if food > 0:
            R = np.random.default_rng(9)
            for i in range(95):
                j = R.integers(1, len(ST_P) - 1); r = ST_R[j] * swell; ang = R.uniform(0, 6.28) + t * R.uniform(0.6, 1.4)
                rad = math.sqrt(R.uniform(0.0, 1.0)) * r * 1.9
                x, y = cam.p(ST_P[j][0] + rad * math.cos(ang), ST_P[j][1] + rad * math.sin(ang) * 0.8)
                sphere(cv, x, y, cam.s(R.uniform(3.5, 8)), FOODS[i % 5], food * 0.95, 0.5, 0.3)
        if glaze:
            soft_blob(cv, pts, WALL * 1.1, spec=0.9, rim=0.7, a=0.16 * cut, sss=0.0)
    return pts

# ---------- 장 전체(넓은 장면) ----------
def gut_scene(cv, cam, t, sw=None, cut=0.0, gas=0.0, food=0.0, wob=0.0, body=True, debris=0.0, gut_gas=0.0, chyme=0.0, ring=True, bgc=None):
    bg(cv, *(bgc or ('#081621', '#03070c')), glow='#3a1826', glow_xy=(0.5, 0.42), glow_r=0.75)
    if body: body_outline(cv, cam)
    tube(cv, [cam.p(*p) for p in COLON_P], cam.s(21), COLON, a=0.55, spec=0.3)
    cv[:] = blur(cv, 2.2)
    qi = wave_q(IN_S, sw)
    pp = np.array([cam.p(*p) for p in IN_P]); rr = IN_R * (1 - 0.48 * qi)
    if wob: rr = rr * (1 + wob * 0.05 * np.sin(t * 30 + np.arange(len(rr)) * 0.7))
    cols = GUT[None, :] * (1 - 0.25 * qi[:, None]) + C('#ff7a5a')[None, :] * 0.25 * qi[:, None]
    CH = 9
    for i0 in range(0, len(IN_P) - 1, CH):
        sl = slice(i0, min(len(IN_P), i0 + CH + 1))
        vtube(cv, pp[sl], cam.s(rr[sl]) * 1.28, C('#1a0a10'), a=0.35, spec=0, rim=0, sss=0)
        vtube(cv, pp[sl], cam.s(rr[sl]), GUT, spec=0.5, rim=0.35, sss=0.3, cols=cols[sl])
    if gut_gas > 0:
        R = np.random.default_rng(21)
        for i in range(26):
            s = (R.uniform(ST_S[-1] + 60, GI_LEN) + t * 45) % GI_LEN
            if s < ST_S[-1] + 20: continue
            p, r, d = gi_point(s); x, y = cam.p(*p)
            bubble(cv, x, y, cam.s(R.uniform(4, 8)), gut_gas)
    if chyme > 0:
        R = np.random.default_rng(23)
        for i in range(60):
            s = (R.uniform(ST_S[-1] + 20, GI_LEN) + t * 14) % GI_LEN
            if s < ST_S[-1] + 20: continue
            p, r, d = gi_point(s); nrm = np.array([-d[1], d[0]]); x, y = cam.p(*(p + nrm * R.uniform(-0.4, 0.4) * r))
            sphere(cv, x, y, cam.s(R.uniform(3, 5.5)), FOODS[i % 5], chyme * 0.9, 0.5, 0.3)
    if sw is not None and sw > ST_S[-1] and ring: ring_band(cv, cam, sw)
    qs = wave_q(ST_S, sw, 30)
    stomach(cv, cam, t, q=qs, cut=cut, wob=wob, food=food, gas=gas, pocket=1.0)
    if sw is not None and sw <= ST_S[-1] and ring:
        p, r, d = gi_point(sw); x, y = cam.p(*p); glow_dot(cv, x, y, cam.s(r * 0.9), RINGC, 0.55)

# ---------- 장 가까이(단면 관) ----------
def htube(cv, cam, yc_fn, R_fn, col, x_rng=(-900, 900), a=1.0, concave=False, spec=0.5, rim=0.35, sss=0.25):
    """화면 가로로 지나가는 굵은 관을 열 단위로 한 번에 그림(빠름). yc_fn/R_fn: 월드 x 배열 → 월드 y/반지름."""
    H, W = cv.shape[:2]; X = np.arange(W, dtype=np.float32)
    xw = (X - W / 2) / cam.z + cam.cx
    yc = H / 2 + (yc_fn(xw) - cam.cy) * cam.z; R = R_fn(xw) * cam.z
    sl = np.gradient(yc); th = np.arctan(sl); ct, st = np.cos(th), np.sin(th)
    valid = (xw >= x_rng[0]) & (xw <= x_rng[1])
    y0 = int(max(0, np.floor((yc - R / ct).min()) - 2)); y1 = int(min(H, np.ceil((yc + R / ct).max()) + 2))
    if y1 <= y0: return
    yy = np.arange(y0, y1, dtype=np.float32)[:, None]
    s = (yy - yc[None, :]) * ct[None, :] / R[None, :]
    m = np.clip((1 - np.abs(s)) * R[None, :] * 0.9, 0, 1) * valid[None, :]
    sc = np.clip(s, -1, 1); dz = np.sqrt(1 - sc * sc)
    nx = -st[None, :] * sc; ny = ct[None, :] * sc
    if concave: nx, ny = -nx, -ny
    n = np.stack([nx, ny, dz], -1)
    c = shade(n, np.asarray(col, np.float32), spec, 26, 0.3, rim, None, sss)
    m = (m * a)[..., None]; cv[y0:y1] = cv[y0:y1] * (1 - m) + c * m

def close_tube(cv, cam, t, xw=None, R0=78, slope=0.0, amp=22, debris=0.0, bact=0.0, gas=0.0, food=0.0, clean=0.0, villi=True, xw_w=70, bgc=('#0b1a24', '#03080d')):
    """소장 가까이: 바깥벽 → 잘라 본 속(어두운 안쪽 면) → 융모 → 내용물 → 수축 고리."""
    bg(cv, *bgc, glow='#3c1a2a', glow_xy=(0.5, 0.5), glow_r=0.8)
    yc = lambda x: slope * x + amp * np.sin(x * 0.0055 + 0.6)
    qf = (lambda x: np.exp(-((x - xw) / xw_w) ** 2)) if xw is not None else (lambda x: x * 0)
    Ro = lambda x: R0 * (1 - 0.42 * qf(x)) * (1 + 0.015 * np.sin(x * 0.04 + t * 2))
    Ri = lambda x: Ro(x) * 0.72
    # 뒤쪽 흐린 고리(깊이감)
    back = np.zeros_like(cv); back[:] = cv
    htube(back, Cam(cv, cam.cx * 0.6 + 160, cam.cy * 0.6 - 260, cam.z * 0.55), lambda x: 30 * np.sin(x * 0.006), lambda x: x * 0 + 70, GUT * 0.7)
    htube(back, Cam(cv, cam.cx * 0.6 - 140, cam.cy * 0.6 + 300, cam.z * 0.6), lambda x: 25 * np.sin(x * 0.007 + 2), lambda x: x * 0 + 70, GUT * 0.65)
    cv[:] = blur(back, 7)
    outer = GUT
    htube(cv, cam, yc, Ro, outer, spec=0.55, rim=0.4, sss=0.3)
    lum = LUMEN * (1 - food) + C('#7a5426') * food
    htube(cv, cam, yc, Ri, lum, concave=True, spec=0.25, rim=0.15, sss=0.5, a=0.95)
    # 화면에 보이는 월드 x 범위
    xa = cam.cx - cv.shape[1] / 2 / cam.z - 40; xb = cam.cx + cv.shape[1] / 2 / cam.z + 40
    def P(x, f):        # 관 속 위치(f: -1 위벽 ~ +1 아래벽)
        x = np.asarray(x, float); y = yc(x) + f * Ri(x) / math.cos(math.atan(slope)); return cam.p(float(x), float(y))
    if villi:
        for xv in np.arange(math.floor(xa / 18) * 18, xb, 18):
            for side in (-1, 1):
                sway = 0.18 * math.sin(t * 2.4 + xv * 0.05 + side)
                base = P(xv, side * 0.98); tip = P(xv + 8 * sway * 4, side * (0.98 - 0.26))
                tube(cv, [base, tip], cam.s(4.2), C('#d98078'), spec=0.55, r1=cam.s(3.4), sss=0.3)
    if clean > 0 and xw is not None:      # 지나간 자리 반짝(깨끗해짐)
        R = np.random.default_rng(31)
        for i in range(14):
            x = xw - R.uniform(80, 420); f = R.uniform(-0.6, 0.6)
            k = clean * (0.5 + 0.5 * math.sin(t * 9 + i * 2.1)) ** 2
            px, py = P(x, f); sparkle(cv, px, py, cam.s(R.uniform(9, 16)), C('#cfefff'), k * 0.9)
    def pushed(x0):
        if xw is None: return x0
        front = xw + 0.55 * xw_w
        return max(x0, front + (x0 - front) * 0.0) if x0 < front else x0
    if food > 0:
        R = np.random.default_rng(41)
        for i in range(70):
            x = R.uniform(xa, xb) + t * 12; f = R.uniform(-0.75, 0.75)
            px, py = P(x, f); sphere(cv, px, py, cam.s(R.uniform(7, 15)), FOODS[i % 5], food * 0.95, 0.45, 0.3)
    if debris > 0:
        R = np.random.default_rng(43)
        for i in range(22):
            x0 = R.uniform(xa, xb + 200); f = R.uniform(-0.6, 0.6)
            x = pushed(x0) + (R.uniform(0, 26) if xw is not None and x0 < xw + 0.55 * xw_w else 0)
            px, py = P(x, f * (1 - 0.5 * qf(np.array(x)))); sphere(cv, px, py, cam.s(R.uniform(6, 11)), FOODS[(i * 3) % 5] * 0.85, debris, 0.45, 0.3)
    if bact > 0:
        R = np.random.default_rng(47)
        for i in range(16):
            x0 = R.uniform(xa, xb + 200); f = R.uniform(-0.55, 0.55)
            x = pushed(x0) + (R.uniform(0, 30) if xw is not None and x0 < xw + 0.55 * xw_w else 0)
            ang = R.uniform(0, 3.14) + t * R.uniform(-1.5, 1.5); L = R.uniform(9, 13)
            cx, cy = P(x, f * (1 - 0.5 * qf(np.array(x))))
            dx, dy = math.cos(ang) * cam.s(L), math.sin(ang) * cam.s(L)
            col = C('#6fdc7a') if i % 3 else C('#b07cf0')
            tube(cv, [(cx - dx, cy - dy), (cx + dx, cy + dy)], cam.s(5.2), col, a=bact, spec=0.75, sss=0.3)
    if gas > 0:
        R = np.random.default_rng(53)
        for i in range(12):
            x = (R.uniform(xa, xb) + t * R.uniform(40, 90)); f = R.uniform(-0.5, 0.5) + 0.08 * math.sin(t * 3 + i)
            px, py = P(x, f); bubble(cv, px, py, cam.s(R.uniform(7, 16)), gas)
    if xw is not None:      # 수축 고리(돌림근 띠)
        for off, kk in ((-26, 0.7), (-9, 1.0), (9, 1.0), (26, 0.7)):
            x = xw + off; a_ = P(x, -1.32); b_ = P(x, 1.32)
            tube(cv, [a_, b_], cam.s(5.5), RINGC * (0.85 + 0.3 * kk), a=0.8 * kk, spec=0.85)
        cx_, cy_ = P(xw, 0); glow_dot(cv, cx_, cy_, cam.s(R0 * 0.9), RINGC, 0.35)

# ---------- 시계(120분 눈금) ----------
def clock(cv, x, y, r, frac, t, arc_k=1.0):
    sphere(cv, x, y, r * 1.1, C('#2a6b84'), 1, 0.85, 0.55, CYAN, 0.1)
    b = _box(cv, x - r, y - r, x + r, y + r); x0, y0, x1, y1 = b
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32); dx, dy = (xx - x) / r, (yy - y) / r; d = np.hypot(dx, dy)
    ang = (np.arctan2(dx, -dy) / (2 * np.pi)) % 1.0
    m = np.clip((0.93 - d) * r * 0.8, 0, 1)[..., None]
    face = C('#f2f8ff') * (1 - 0.25 * np.clip(dy + 0.3, 0, 1))[..., None] + C('#c9dfef') * 0.0
    reg = cv[y0:y1, x0:x1]; reg[:] = reg * (1 - m) + face * m
    # 지난 시간 부채꼴
    sec = (ang <= frac % 1.0 if frac < 1 else np.ones_like(ang, bool)) & (d < 0.86)
    reg[:] = reg * (1 - (sec * 0.4)[..., None]) + C('#4fb8e8') * (sec * 0.4)[..., None]
    # 90~120분 구간 띠
    band = (ang >= 0.75) & (d > 0.64) & (d < 0.86)
    puls = arc_k * (0.75 + 0.25 * math.sin(t * 8))
    reg[:] = reg * (1 - (band * 0.9 * puls)[..., None]) + C('#ff8a3d') * (band * 0.9 * puls)[..., None]
    im = Image.fromarray((np.clip(cv, 0, 1) * 255).astype(np.uint8)); dr = ImageDraw.Draw(im)
    for i in range(12):
        a = i / 12 * 2 * math.pi; L = 0.16 if i % 3 == 0 else 0.08
        dr.line([(x + math.sin(a) * r * 0.88, y - math.cos(a) * r * 0.88), (x + math.sin(a) * r * (0.88 - L), y - math.cos(a) * r * (0.88 - L))],
                fill=(30, 50, 70), width=max(2, int(r * (0.04 if i % 3 == 0 else 0.022))))
    cv[:] = np.asarray(im).astype(np.float32) / 255
    a = frac * 2 * math.pi
    tube(cv, [(x, y), (x + math.sin(a) * r * 0.74, y - math.cos(a) * r * 0.74)], r * 0.045, C('#203448'), spec=0.7, r1=r * 0.025)
    sphere(cv, x, y, r * 0.07, C('#ff8a3d'), 1, 0.8, 0.4)

# ---------- 장면 ----------
def belly_growl(c):
    """훅: 위가 꿀렁이며 공기방울이 요동치고 소리 파동이 퍼짐(아래 2/3)."""
    sh = 3.0 * math.sin(c.t * 47) * (0.6 + 0.4 * math.sin(c.t * 5))
    cam = cam_push(c.cv, c.u, 1.38, 1.62, cx=(72 + sh, 72 + sh), cy=(-170 + sh * 0.5, -160))
    bg(c.cv, '#1c0b1a', '#05040a', glow='#8a2448', glow_xy=(0.55, 0.66), glow_r=0.7)
    # 뒤쪽 흐린 소장 고리(깊이)
    back = c.cv.copy(); cb = Cam(c.cv, cam.cx - 10, cam.cy - 40, cam.z * 0.95)
    pp = np.array([cb.p(*p) for p in IN_P])
    for i0 in range(0, len(IN_P) - 1, 9):
        sl = slice(i0, min(len(IN_P), i0 + 10)); vtube(back, pp[sl], cb.s(IN_R[sl]), GUT * 0.55, spec=0.3)
    c.cv[:] = blur(back, 6)
    sw = ST_S[-1] * ((c.t * 0.9) % 1.3)
    stomach(c.cv, cam, c.t, q=wave_q(ST_S, sw, 26), cut=1.0, wob=1.2, gas=1.0, pocket=1.0)
    p, r, d = gi_point(min(sw, ST_S[-1])); x, y = cam.p(*p)
    if sw <= ST_S[-1]: glow_dot(c.cv, x, y, cam.s(26), RINGC, 0.5)
    x, y = cam.p(72, -118)
    rings(c.cv, x, y, c.t, C('#ffd27a'), n=3, rate=1.1, r0=cam.s(95), maxr=480, w=7, k=0.85, damp=1.2, sq=0.9)
    rings(c.cv, x, y, c.t + 0.1, CYAN, n=3, rate=1.1, r0=cam.s(95), maxr=480, w=3, k=0.45, damp=1.2, sq=0.9)
    c.cv *= 1.3; bloom(c.cv, 0.7, 10, 0.7); finish(c.cv, c.rng, vig=0.3)

def clean_sweep(c):
    """청소: 소장 단면에서 수축 고리가 지나가며 찌꺼기를 밀고, 지나간 자리는 반짝."""
    cam = cam_push(c.cv, c.u, 1.28, 1.4, cx=(-40, 40), cy=(0, 5))
    xw = -380 + 700 * ease(c.u * 0.9 + 0.05)
    close_tube(c.cv, cam, c.t, xw=xw, debris=1.0, bact=0.9, clean=1.0, slope=0.0, amp=18)
    bloom(c.cv, 0.75, 10, 0.55); finish(c.cv, c.rng)

def empty_gut(c):
    """위와 장이 비어 있음: 전체 모습, 텅 빈 속에 공기방울만 떠다님."""
    cam = cam_push(c.cv, c.u, 0.9, 0.98, cx=(-10, 0), cy=(-20, -35))
    gut_scene(c.cv, cam, c.t, cut=1.0, gas=0.7, gut_gas=0.8)
    if c.u > 0.2:
        label(c.cv, '위', *cam.p(205, -150), size=32, box=(0.82, 0.3, 0.32))
        label(c.cv, '소장', *cam.p(225, 120), size=32, box=(0.85, 0.45, 0.35))
    bloom(c.cv, 0.78, 9, 0.45); finish(c.cv, c.rng)

def clock_cycle(c):
    """약 90분~2시간마다: 120분 시계 바늘이 돌고 90~120분 구간이 빛남, 뒤엔 흐린 장."""
    cam = cam_push(c.cv, c.u, 1.0, 1.08, cx=(0, 0), cy=(-10, -20))
    gut_scene(c.cv, cam, c.t, sw=(c.t * 700) % GI_LEN, cut=0.0, body=False)
    c.cv[:] = blur(c.cv, 6) * 0.55
    frac = 0.08 + 0.95 * eout(min(1, c.u * 1.05))
    cx, cy = 360, 300 - 10 * ease(c.u); r = 165 * (0.92 + 0.08 * eout(c.u * 3))
    clock(c.cv, cx, cy, r, frac, c.t, arc_k=min(1, 0.4 + c.u * 1.4))
    if frac > 0.7:      # 구간 도달 → 소리 파동
        rings(c.cv, cx, cy, c.t, C('#ffb25c'), n=3, rate=1.2, r0=r * 1.12, maxr=r * 1.8, w=4, k=0.7)
    label(c.cv, '90분', cx - r * 1.42, cy, size=32, box=(0.95, 0.5, 0.15))
    label(c.cv, '2시간', cx, cy - r * 1.3, size=32, box=(0.95, 0.5, 0.15))
    bloom(c.cv, 0.8, 9, 0.45); finish(c.cv, c.rng)

def peristalsis_wave(c):
    """강한 수축 파도: 고리가 위에서 출발해 소장 고리를 따라 내려감."""
    cam = cam_push(c.cv, c.u, 1.0, 1.12, cx=(0, -10), cy=(-60, -10))
    sw = 40 + (GI_LEN * 0.62) * ease(c.u * 0.97)
    gut_scene(c.cv, cam, c.t, sw=sw, cut=0.6, gas=0.4)
    # 지나온 길 빛 꼬리
    for k in range(1, 7):
        s2 = sw - k * 38
        if s2 > 0:
            p, r, d = gi_point(s2); x, y = cam.p(*p); glow_dot(c.cv, x, y, cam.s(12), RINGC, 0.5 * (1 - k / 7))
    bloom(c.cv, 0.72, 10, 0.6); finish(c.cv, c.rng)

def push_debris(c):
    """찌꺼기와 세균을 아래로 싹: 비스듬한 소장 단면, 고리가 내용물을 몰아냄(카메라가 따라감)."""
    xw = -330 + 520 * ease(c.u)
    cam = cam_push(c.cv, c.u, 1.35, 1.5, cx=(-150, 220), cy=(-48, 70))
    close_tube(c.cv, cam, c.t, xw=xw, R0=72, slope=0.32, amp=10, debris=1.0, bact=1.0, xw_w=60, bgc=('#10141f', '#04060b'))
    if c.u > 0.15:
        x0_, x1_ = xw + 60, xw + 230
        p0 = cam.p(x0_, 0.32 * x0_ + 125); p1 = cam.p(x1_, 0.32 * x1_ + 125)
        arrow(c.cv, *p0, *p1, col=(1, 0.85, 0.2), w=7, a=min(1, (c.u - 0.15) * 4))
    if c.u > 0.3:
        lx, ly = cam.p(xw + 70, 0.32 * (xw + 70) - 115); label(c.cv, '세균', lx, ly, size=30, box=(0.2, 0.6, 0.3))
    bloom(c.cv, 0.75, 10, 0.55); finish(c.cv, c.rng)

def _trace(cv, x0, x1, y, upto, t, amp=70):
    """MMC 활동 기록: 1상(조용) → 2상(드문 수축) → 3상(강한 수축 몰림) → 조용."""
    xs = np.linspace(x0, x1, 420); f = (xs - x0) / (x1 - x0)
    R = np.random.default_rng(2); nz = R.normal(0, 1, len(xs))
    a = np.where(f < 0.32, 0.03, np.where(f < 0.66, 0.25 + 0.25 * (np.sin(xs * 0.9) > 0.55), np.where(f < 0.88, 1.0, 0.04)))
    sig = a * np.abs(np.sin(xs * 0.75)) ** 3 * (0.7 + 0.3 * np.abs(nz)) * amp + np.abs(nz) * 1.2
    ys = y - sig; keep = xs <= upto
    layerg = Image.new('L', (cv.shape[1], cv.shape[0]), 0); dl = ImageDraw.Draw(layerg)
    pts = list(zip(xs[keep].tolist(), ys[keep].tolist()))
    if len(pts) > 1: dl.line(pts, fill=255, width=3)
    g = np.asarray(layerg.filter(ImageFilter.GaussianBlur(4))).astype(np.float32) / 255
    s = np.asarray(layerg).astype(np.float32) / 255
    cv += RINGC * (g * 1.4)[..., None]; cv[:] = cv * (1 - s[..., None]) + C('#fff1c8') * s[..., None]
    if len(pts) > 1: glow_dot(cv, pts[-1][0], pts[-1][1], 6, C('#ffe1a0'), 1.2)

def label_mmc(c):
    """이동성 운동 복합체: 위쪽엔 장 전체에 수축 파도, 아래엔 활동 기록(1·2·3상)이 그려짐."""
    cam = cam_push(c.cv, c.u, 0.68, 0.72, cx=(-10, 10), cy=(66, 56))
    pen = 50 + 620 * min(1, 0.22 + c.u * 0.9)
    p3 = (pen - 50) / 620
    sw = None if p3 < 0.66 else ST_S[0] + (GI_LEN - 40) * min(1, (p3 - 0.66) / 0.34)
    gut_scene(c.cv, cam, c.t, sw=sw, cut=0.4, gas=0.3)
    H = c.cv.shape[0]; pan = c.cv[395:540]; pan *= 0.35; pan += C('#08131c') * 0.4
    _trace(c.cv, 50, 670, 520, pen, c.t, amp=95)
    if p3 > 0.75: label(c.cv, '강한 수축', 50 + 620 * 0.77, 410, size=30, box=(0.95, 0.5, 0.15))
    bloom(c.cv, 0.8, 9, 0.45); finish(c.cv, c.rng)

def gas_bubbles(c):
    """공기와 가스만: 위 속 가까이, 공기주머니와 방울이 떠오름(다른 각도)."""
    cam = cam_push(c.cv, c.u, 2.1, 2.4, cx=(95, 100), cy=(-150, -140), rot=(0.12, 0.06))
    bg(c.cv, '#0c1420', '#04060a', glow='#2a4a66', glow_xy=(0.45, 0.4), glow_r=0.7)
    stomach(c.cv, cam, c.t, cut=1.0, gas=1.0, pocket=1.0, wob=0.3)
    R = np.random.default_rng(61)
    for i in range(10):     # 큰 가스 방울(앞쪽)
        ph = (R.uniform() + c.t * R.uniform(0.25, 0.4)) % 1
        x, y = cam.p(R.uniform(70, 130), -80 - 110 * ph)
        bubble(c.cv, x, y, cam.s(R.uniform(5, 10)), min(1, (1 - ph) * 3) * min(1, ph * 6))
    if c.u > 0.25: label(c.cv, '가스', *cam.p(150, -238), size=32, box=(0.2, 0.5, 0.75))
    bloom(c.cv, 0.75, 10, 0.6); finish(c.cv, c.rng)

def drum_echo(c):
    """빈 통처럼 울림: 텅 빈 위가 떨리고, 안에서 메아리치다 밖으로 큰 파동이 퍼짐."""
    sh = 2.5 * math.sin(c.t * 41)
    cam = cam_push(c.cv, c.u, 1.3, 1.16, cx=(60 + sh, 55), cy=(-122, -126))
    bg(c.cv, '#140a1c', '#04030a', glow='#40204a', glow_xy=(0.5, 0.45), glow_r=0.8)
    x, y = cam.p(70, -112)
    rings(c.cv, x, y, c.t, C('#ffcf6a'), n=4, rate=0.85, r0=cam.s(105), maxr=520, w=9, k=1.0, damp=1.0, sq=0.9)
    rings(c.cv, x, y, c.t + 0.12, CYAN, n=4, rate=0.85, r0=cam.s(105), maxr=520, w=3, k=0.5, damp=1.0, sq=0.9)
    stomach(c.cv, cam, c.t, cut=1.0, wob=1.6, gas=0.8, pocket=1.0, glaze=False)
    big_blobs(c.cv, [(xx, yy, rr) for xx, yy, rr in [(*cam.p(*p), cam.s(r * (1 + 0.07 * math.sin(c.t * 34 + j)))) for j, (p, r) in enumerate(zip(ST_P, ST_R))]],
              WALL * 1.1, spec=0.9, rim=0.7, a=0.14, sss=0.0)
    bloom(c.cv, 0.7, 12, 0.7); finish(c.cv, c.rng)

def full_gut(c):
    """배가 불러도: 음식이 찬 위가 버무리고 소장엔 미즙, 작은 파동."""
    cam = cam_push(c.cv, c.u, 1.1, 1.2, cx=(30, 20), cy=(-80, -70))
    gut_scene(c.cv, cam, c.t, sw=ST_S[-1] + 120 + 700 * c.u, cut=1.0, food=1.0, chyme=1.0, gas=0.0, bgc=('#14110a', '#050403'))
    x, y = cam.p(60, -100)
    rings(c.cv, x, y, c.t, C('#ffd08a'), n=3, rate=1.0, r0=cam.s(60), maxr=cam.s(150), w=3, k=0.4)
    if c.u > 0.25: label(c.cv, '음식', *cam.p(210, -170), size=32, box=(0.75, 0.5, 0.15))
    bloom(c.cv, 0.8, 9, 0.45); finish(c.cv, c.rng)

def muffled(c):
    """음식이 소리를 덮음: 음식 가득한 장 속 방울에서 난 파동이 금세 줄어 사라짐 + 위 음량 막대."""
    cam = cam_push(c.cv, c.u, 1.5, 1.66, cx=(0, 30), cy=(30, 16))
    close_tube(c.cv, cam, c.t, xw=None, R0=82, slope=-0.12, amp=12, food=1.0, villi=True, bgc=('#14100a', '#050403'))
    bx, by = cam.p(20, -0.12 * 20 + 12 * math.sin(20 * 0.0055 + 0.6))
    bubble(c.cv, bx, by, cam.s(14 * (1 + 0.08 * math.sin(c.t * 12))), 1.0)
    rings(c.cv, bx, by, c.t, C('#ffe09a'), n=4, rate=1.3, r0=cam.s(16), maxr=cam.s(75), w=3, k=0.9, damp=3.0)
    # 음량 막대: 크게 → 작게
    lvl = 1 - 0.8 * ease(c.u * 1.2)
    for i in range(10):
        h = int(10 + 5.5 * i); on = i / 10 < lvl; x0 = 485 + i * 19; yb = 538
        if on: c.cv[yb - h:yb, x0:x0 + 12] = c.cv[yb - h:yb, x0:x0 + 12] * 0.15 + C('#ffd27a') * 0.85
        else: c.cv[yb - 6:yb, x0:x0 + 12] = c.cv[yb - 6:yb, x0:x0 + 12] * 0.4 + C('#777777') * 0.6
    bloom(c.cv, 0.8, 9, 0.45); finish(c.cv, c.rng)

def end(c):
    """끝: 귀여운 반짝이 위 캐릭터가 통통 튀며 웃음(위 2/3)."""
    bg(c.cv, '#2a1030', '#0a0512', glow='#7a3a6a', glow_xy=(0.5, 0.3), glow_r=0.7)
    hop = abs(math.sin(c.t * 4.2)); land = (1 - hop) ** 4
    cam = Cam(c.cv, 48, -46, 1.13 + 0.04 * c.u, rot=0.08 * math.sin(c.t * 2.1))
    oy = -30 * hop; pivot = cam.p(52, -30)[1]
    def P(x, y):
        X, Y = cam.p(x, y + oy); return X + (X - 360) * 0.06 * land, (Y - pivot) * (1 - 0.08 * land) + pivot
    glow_dot(c.cv, 360, pivot + 14, 70, C('#000000'), 0.0)
    rings(c.cv, *P(70, -120), c.t, C('#ffd27a'), n=3, rate=0.8, r0=cam.s(95), maxr=cam.s(175), w=3, k=0.4)
    tube(c.cv, [P(68, -300), P(80, -205)], cam.s(12), C('#f08a8a'), spec=0.5)
    pts = [(*P(x, y), cam.s(r) * (1 + 0.03 * math.sin(c.t * 6 + j))) for j, (x, y, r) in enumerate(CHAR)]
    soft_blob(c.cv, pts, C('#f58f8c'), spec=0.6, rim=0.5, sss=0.35)
    ex, ey = P(78, -128); blink = 1.0 if (c.t % 2.2) > 0.12 else 0.12
    for sgn in (-1, 1):
        dx = sgn * cam.s(22)
        sphere(c.cv, ex + dx, ey, cam.s(12), C('#ffffff'), 1, 0.6, 0.2, squash=blink)
        if blink > 0.5:
            sphere(c.cv, ex + dx + cam.s(2), ey + cam.s(2), cam.s(7.5), C('#1c1020'), 1, 0.9, 0.2)
            glow_dot(c.cv, ex + dx - cam.s(1), ey - cam.s(2.5), cam.s(2.2), C('#ffffff'), 1.0)
        glow_dot(c.cv, ex + sgn * cam.s(38), ey + cam.s(17), cam.s(7), C('#ff4f7a'), 0.45)
    mouth = bez((ex - cam.s(13), ey + cam.s(18)), (ex, ey + cam.s(32 + 5 * hop)), (ex + cam.s(13), ey + cam.s(18)), 14)
    tube(c.cv, mouth, cam.s(3), C('#5a1222'), spec=0.4)
    for i in range(9):
        ang = i / 9 * 6.28 + c.t * 0.6; rad = 205 + 20 * math.sin(c.t * 2 + i)
        k = (0.5 + 0.5 * math.sin(c.t * 5 + i * 1.7)) ** 2
        sparkle(c.cv, 360 + rad * math.cos(ang) * 1.3, 160 + rad * math.sin(ang) * 0.6, 16 + 8 * k, C('#fff0b0'), k)
    particles(c.cv, 77, 14, c.t, C('#ffc0e0'), area=(40, 20, 680, 320), r=(1.5, 3.5), speed=(-15, -35), a=0.5)
    bloom(c.cv, 0.8, 10, 0.5); finish(c.cv, c.rng, vig=0.35)

SHOTS = {'belly_growl': belly_growl, 'clean_sweep': clean_sweep, 'empty_gut': empty_gut, 'clock_cycle': clock_cycle,
         'peristalsis_wave': peristalsis_wave, 'push_debris': push_debris, 'label_mmc': label_mmc, 'gas_bubbles': gas_bubbles,
         'drum_echo': drum_echo, 'full_gut': full_gut, 'muffled': muffled, 'end': end}
