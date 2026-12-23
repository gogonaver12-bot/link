"""#2 물에 불은 손가락 — 쭈글쭈글한 진짜 이유. 장면 모듈.
과학: 물에 오래 닿으면 교감신경 신호 → 손끝 속살(지방 패드) 혈관 수축 → 속 부피 감소 → 깊은 조직에 붙어 있는 겉 피부가 접혀 주름(물길).
손가락 신경이 손상되면 주름이 안 생김(1935년 관찰, 신경 검사로 쓰임). 2013 Kareklas 실험: 젖은 구슬 더 빨리 옮김. 2014 반대 결과 → 아직 연구 중.
"""
import math, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from bsx import *
from bsx import _box, FONT

SKIN = C('#eeb193'); SKIN_D = C('#c97a62'); RIM = C('#ff9f80')
NERVE = C('#ffd34d'); BLOOD = C('#c8202c'); WATER = np.array([0.30, 0.62, 0.92], np.float32)


# =====================================================================
# 기본 도형
# =====================================================================
def ell(cv, x, y, rx, ry, col, a=1.0, ang=0.0, spec=0.5, rim=0.35, sss=0.2, shin=28, amb=0.3, rimcol=None):
    """돌아간 타원 3D 덩어리(손톱·지방·눈·구슬)."""
    R = max(rx, ry) + 1.5
    b = _box(cv, x - R, y - R, x + R, y + R)
    if not b or min(rx, ry) < 0.5: return
    x0, y0, x1, y1 = b; yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    c, s = math.cos(ang), math.sin(ang); dx, dy = xx - x, yy - y
    lu = (dx * c + dy * s) / rx; lv = (-dx * s + dy * c) / ry; d2 = lu * lu + lv * lv
    m = np.clip((1 - d2) * min(rx, ry) * 0.9, 0, 1)
    if not m.any(): return
    dz = np.sqrt(np.clip(1 - d2, 0, 1)); n = np.stack([lu * c - lv * s, lu * s + lv * c, dz], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-6
    col = shade(n, np.asarray(col, np.float32), spec, shin, amb, rim, None if rimcol is None else np.asarray(rimcol, np.float32), sss)
    m = (m * a)[..., None]; cv[y0:y1, x0:x1] = cv[y0:y1, x0:x1] * (1 - m) + col * m


def ring(cv, x, y, rx, ry, col, a=1.0, w=3):
    """물결 고리·외곽선."""
    b = _box(cv, x - rx - w - 2, y - ry - w - 2, x + rx + w + 2, y + ry + w + 2)
    if not b or a <= 0.01: return
    x0, y0, x1, y1 = b; im = Image.new('L', (x1 - x0, y1 - y0), 0)
    ImageDraw.Draw(im).ellipse([x - rx - x0, y - ry - y0, x + rx - x0, y + ry - y0], outline=255, width=max(1, int(w)))
    im = im.filter(ImageFilter.GaussianBlur(0.8))
    m = (np.asarray(im).astype(np.float32) / 255 * a)[..., None]
    cv[y0:y1, x0:x1] = cv[y0:y1, x0:x1] * (1 - m) + np.asarray(col, np.float32) * m


def add_glow_line(cv, pts, col, w=6, k=0.8, blur_r=4):
    """빛나는 선(신경 빛)."""
    pts = np.asarray(pts, np.float32)
    b = _box(cv, pts[:, 0].min() - 20, pts[:, 1].min() - 20, pts[:, 0].max() + 20, pts[:, 1].max() + 20)
    if not b: return
    x0, y0, x1, y1 = b; im = Image.new('L', (x1 - x0, y1 - y0), 0)
    ImageDraw.Draw(im).line([(float(p[0] - x0), float(p[1] - y0)) for p in pts], fill=255, width=int(w), joint='curve')
    g = np.asarray(im.filter(ImageFilter.GaussianBlur(blur_r))).astype(np.float32) / 255
    cv[y0:y1, x0:x1] += np.asarray(col, np.float32) * g[..., None] * k


def glossy_text(cv, text, x, y, size, col, a=1.0):
    """도톰한 3D 글자(물음표)."""
    f = ImageFont.truetype(FONT, int(size)); H, W = cv.shape[:2]
    w = int(f.getlength(text)) + 40; h = int(size * 1.5) + 40
    X0, Y0 = int(round(x - w / 2)), int(round(y - h / 2))
    x0, y0, x1, y1 = max(0, X0), max(0, Y0), min(W, X0 + w), min(H, Y0 + h)
    if x1 <= x0 or y1 <= y0: return
    im = Image.new('L', (w, h), 0); ImageDraw.Draw(im).text((w / 2, h / 2), text, font=f, fill=255, anchor='mm')
    m0 = np.asarray(im).astype(np.float32) / 255
    hgt = np.asarray(im.filter(ImageFilter.GaussianBlur(size * 0.06))).astype(np.float32) / 255
    gy, gx = np.gradient(hgt); n = np.stack([-gx * 9, -gy * 9, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    c = shade(n, np.asarray(col, np.float32), 0.8, 30, 0.35, 0.3)
    sh = np.asarray(im.filter(ImageFilter.GaussianBlur(8))).astype(np.float32) / 255
    sh = np.roll(np.roll(sh, 8, 0), 8, 1)
    sl = (slice(y0 - Y0, y1 - Y0), slice(x0 - X0, x1 - X0))
    cv[y0:y1, x0:x1] *= (1 - 0.45 * sh[sl] * a)[..., None]
    m = (m0[sl] * a)[..., None]; cv[y0:y1, x0:x1] = cv[y0:y1, x0:x1] * (1 - m) + c[sl] * m


def sparkle(cv, x, y, r, col, k=1.0):
    """반짝이 별(+ 모양 빛)."""
    glow_dot(cv, x, y, r * 0.35, col, k)
    b = _box(cv, x - r * 2, y - r * 2, x + r * 2, y + r * 2)
    if not b: return
    x0, y0, x1, y1 = b; yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dx, dy = np.abs(xx - x) / r, np.abs(yy - y) / r
    g = np.exp(-dy * dy * 60) * np.clip(1 - dx / 2, 0, 1) ** 2 + np.exp(-dx * dx * 60) * np.clip(1 - dy / 2, 0, 1) ** 2
    cv[y0:y1, x0:x1] += np.asarray(col, np.float32) * g[..., None] * k


def bokeh(cv, seed, n, t, col, k=0.12, rr=(10, 30)):
    R = np.random.default_rng(seed); H, W = cv.shape[:2]
    for i in range(n):
        x = R.uniform(0, W) + 12 * math.sin(t * 0.4 + i); y = R.uniform(0, H) + 8 * math.cos(t * 0.3 + i * 2)
        glow_dot(cv, x, y, R.uniform(*rr), col, k * R.uniform(0.5, 1.0))


def water_surface(cv, ylev, t, tint=WATER, a=0.42, amp=4.0, caustic=0.25, x0=0, x1=None):
    """화면 y=ylev 아래는 물(푸른 투명 + 빛 무늬 + 수면 반짝 선)."""
    H, W = cv.shape[:2]; x1 = W if x1 is None else x1
    ytop = int(max(0, ylev - amp - 3))
    if ytop >= H: return
    xs = np.arange(W, dtype=np.float32)
    surf = ylev + amp * np.sin(xs * 0.035 + t * 2.1) + amp * 0.5 * np.sin(xs * 0.09 - t * 3.3)
    yy = np.arange(ytop, H, dtype=np.float32)[:, None]; xx = xs[None, :]
    m = np.clip(yy - surf[None, :], 0, 1)
    m[:, :int(x0)] = 0; m[:, int(x1):] = 0
    depth = np.clip((yy - surf[None, :]) / 200, 0, 1)
    cs = np.sin(xx * 0.045 + t * 1.3 + np.sin(yy * 0.06 + t * 0.9) * 1.8) * np.sin(yy * 0.07 - t * 1.1 + np.sin(xx * 0.03 - t * 0.7) * 1.6)
    cst = np.clip(cs, 0, 1) ** 6 * caustic
    reg = cv[ytop:]
    col = tint[None, None, :] * (1 - 0.5 * depth[..., None])
    mm = (m * (a + 0.25 * depth))[..., None]
    reg[:] = reg * (1 - mm) + col * mm + (cst * m)[..., None] * np.array([0.6, 0.9, 1.0], np.float32)
    # 수면 반짝 선
    line = np.exp(-((yy - surf[None, :]) / 1.6) ** 2) * (0.55 + 0.45 * np.sin(xx * 0.05 + t * 2.0))
    line[:, :int(x0)] = 0; line[:, int(x1):] = 0
    reg += line[..., None] * np.array([0.85, 0.95, 1.0], np.float32) * 0.8


# =====================================================================
# 손가락 · 손
# =====================================================================
def finger(cv, cam, base, tip, r, t=0.0, wr=0.0, view='pad', a=1.0, r_tip=None, seed=0, col=None, creases=True, xray=0.0, tint=None, dorsal=-1):
    """캡슐 손가락. view='pad'(지문 쪽: 주름·지문) / 'back'(손톱 쪽) / 'side'(옆: 손톱이 dorsal 쪽 가장자리). wr 0..1 = 물 주름."""
    col = SKIN if col is None else np.asarray(col, np.float32)
    Bx, By = cam.p(*base); Tx, Ty = cam.p(*tip); R0 = cam.s(r); R1 = cam.s(r_tip if r_tip else r * 0.9)
    RM = max(R0, R1) + 2
    b = _box(cv, min(Bx, Tx) - RM, min(By, Ty) - RM, max(Bx, Tx) + RM, max(By, Ty) + RM)
    if not b: return
    x0, y0, x1, y1 = b; yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    vx, vy = Tx - Bx, Ty - By; L = math.hypot(vx, vy) + 1e-6; d0, d1 = vx / L, vy / L; n0, n1 = -d1, d0
    al = (xx - Bx) * d0 + (yy - By) * d1; lt = (xx - Bx) * n0 + (yy - By) * n1
    ac = np.clip(al, 0, L); rad = R0 + (R1 - R0) * ac / L; da = al - ac
    dist = np.sqrt(da * da + lt * lt); s = dist / rad
    m = np.clip((1 - s) * rad * 0.9, 0, 1)
    if not m.any(): return
    dz = np.sqrt(np.clip(1 - s * s, 0, 1))
    nx = (da * d0 + lt * n0) / rad; ny = (da * d1 + lt * n1) / rad
    nrm = np.stack([nx, ny, dz], -1)
    base_col = col[None, None, :] * (0.92 + 0.08 * (ac / L))[..., None]
    if tint is not None: base_col = base_col * (1 - tint[1]) + np.asarray(tint[0], np.float32) * tint[1]
    dark = np.zeros_like(xx); light = np.zeros_like(xx)
    ln = lt / R1
    if view == 'pad':
        pc_a = L - 0.9 * R1
        rr = np.sqrt(((al - pc_a) / 1.25) ** 2 + lt * lt) / R1
        fp = np.where(al > L - 2.4 * R1, 1.0, 0.0) * np.clip(1.2 - rr, 0, 1)
        dark += fp * 0.05 * (0.5 + 0.5 * np.sin(rr * 55))
        if wr > 0.01:
            # 손끝 둥근 끝(캡)에서는 좌표를 구면처럼 감아서 주름이 끝을 돌아감
            aa = np.where(al > L, L + (al - L) * 1.25, al) / R1
            ll = lt / R1 / np.maximum(0.35, np.where(al > L, np.sqrt(np.clip(1 - ((al - L) / R1) ** 2, 0, 1)), 1.0))
            g, pa, pl = wrinkle_relief(aa, ll, seed, 0.055)
            env = np.clip((al - (L - 2.6 * R1)) / (0.9 * R1), 0, 1) * np.clip((1 - s) * 5, 0, 1)
            kk = env * wr
            dark += g * kk * 0.30
            nrm[..., 0] += (pa * d0 + pl * n0) * kk * 0.9
            nrm[..., 1] += (pa * d1 + pl * n1) * kk * 0.9
            light += np.clip(-((pa * d0 + pl * n0) * 0.6 + (pa * d1 + pl * n1) * 0.8), 0, 1) * kk * 0.12
    if creases:
        for ka in (0.36, 0.64):
            cd = (al - L * ka - 0.18 * R0 * ln * ln) / (0.06 * R0)
            dark += np.exp(-cd * cd) * 0.28 * np.clip(1 - np.abs(ln) * 0.8, 0, 1)
            light += np.exp(-((cd - 2.2) ** 2)) * 0.07
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True) + 1e-6
    c = shade(nrm, base_col, 0.38, 22, 0.36, 0.42, RIM, 0.4)
    c = c * (1 - dark[..., None]) + light[..., None] * np.array([1, 0.92, 0.85], np.float32)
    if view in ('back', 'side'):
        if view == 'back':
            na = (al - (L - 0.45 * R1)) / (1.05 * R1); nl = ln / 0.70
        else:   # 옆: 손톱은 dorsal 가장자리 쪽 얇은 판
            na = (al - (L - 0.55 * R1)) / (1.05 * R1); nl = (ln * dorsal - 0.80) / 0.20
        nm = np.clip((1 - (np.abs(na) ** 2.6 + np.abs(nl) ** 2.6)) * 6, 0, 1) * (s < 1)
        ncol = np.array([0.98, 0.78, 0.74], np.float32) * (0.85 + 0.15 * dz[..., None])
        tipw = np.clip((na - 0.62) * 8, 0, 1)[..., None]
        ncol = ncol * (1 - tipw) + np.array([1, 0.97, 0.92], np.float32) * tipw
        hl = np.exp(-((nl + 0.35) / 0.18) ** 2) * 0.5
        ncol = ncol + hl[..., None]
        c = c * (1 - nm[..., None]) + ncol * nm[..., None]
    if xray > 0:
        c = c * (1 - xray) + (np.array([0.35, 0.6, 0.85], np.float32) * (0.35 + 0.65 * (1 - dz))[..., None] + np.array([0.08, 0.12, 0.2], np.float32)) * xray
    mm = (m * a)[..., None]; cv[y0:y1, x0:x1] = cv[y0:y1, x0:x1] * (1 - mm) + c * mm


def rot(p, ang):
    c, s = math.cos(ang), math.sin(ang); return np.array([p[0] * c - p[1] * s, p[0] * s + p[1] * c])


HAND = [  # (뿌리x, 뿌리y, 길이, 반지름, 벌림각) — 손바닥 중심 기준, 손가락 위(-y). 뿌리는 손바닥 안쪽.
    (-72, -78, 160, 19.0, -0.13),   # 새끼
    (-25, -88, 195, 21.5, -0.04),   # 약지
    (23, -90, 210, 22.5, 0.02),     # 중지
    (70, -82, 192, 21.5, 0.10),     # 검지
]


def hand_geom(cx, cy, sc=1.0, ang=0.0, mirror=1, spread=1.0):
    out = []
    for (bx, by, L, r, sp) in HAND:
        b = np.array([bx * mirror, by]); d = rot(np.array([0, -1.0]), sp * mirror * spread)
        tp = b + d * L
        out.append((np.array([cx, cy]) + rot(b, ang) * sc, np.array([cx, cy]) + rot(tp, ang) * sc, r * sc))
    tb = np.array([70 * mirror, 55]); tt = tb + rot(np.array([0, -1.0]), 0.72 * mirror * spread) * 150
    thumb = (np.array([cx, cy]) + rot(tb, ang) * sc, np.array([cx, cy]) + rot(tt, ang) * sc, 25 * sc)
    return out, thumb


def hand(cv, cam, cx, cy, sc=1.0, t=0.0, wr=0.0, view='pad', ang=0.0, mirror=1, a=1.0, xray=0.0, spread=1.0, wrist=260, tint=None):
    fingers, thumb = hand_geom(cx, cy, sc, ang, mirror, spread)
    def draw_f(b, tp, r, i, wrr):
        finger(cv, cam, b, tp, r, t, wrr, view, a, seed=i * 13 + 5, xray=xray, tint=tint)
    draw_f(*thumb, 9, wr)
    for i, (b, tp, r) in enumerate(fingers): draw_f(b, tp, r, i, wr)
    palm(cv, cam, cx, cy, sc, ang, mirror, view, a, xray, tint, wrist)
    return fingers, thumb


# =====================================================================
# 손끝 가로 단면(뼈·손톱·속살 지방·혈관·신경·피부층)
# =====================================================================
def tip_section(cv, cam, t, shrink=0.0, vsq=0.0, nerve_k=0.0, rng_seed=4):
    """shrink 0..1: 속살 부피 감소 → 아래(지문 쪽) 피부가 접힘. vsq: 혈관 좁아짐."""
    H, W = cv.shape[:2]; cx, cy = cam.p(0, 0); z = cam.z
    RX, RY = 175 * z, 150 * z; EPI, DER = 13 * z, 20 * z
    NF = 7
    def r_outer(th):
        base = 1.0 / np.sqrt((np.cos(th) / RX) ** 2 + (np.sin(th) / RY) ** 2)
        pal = np.clip(np.sin(th), 0, 1) ** 0.7                 # 아래쪽(지문 쪽) 가중
        fr = (th * NF / math.pi) % 1.0
        groove = np.exp(-((fr - 0.5) / 0.11) ** 2)
        return base * (1 - 0.06 * shrink * pal) - 19 * z * shrink * pal * groove
    # 뒤쪽 손가락 몸통(깊이감): 살짝 위 오른쪽으로 이어짐
    off = np.array([22, -26]) * z
    b = _box(cv, cx - RX - 40 * z, cy - RY - 60 * z, cx + RX + 40 * z, cy + RY + 40 * z)
    x0, y0, x1, y1 = b; yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    for kk in range(6, 0, -1):
        o = off * kk / 6
        dx, dy = xx - (cx + o[0]), yy - (cy + o[1]); rho = np.hypot(dx, dy); th = np.arctan2(dy, dx)
        ro = r_outer(th) * (1 - 0.01 * kk); d = ro - rho
        m = np.clip(d, 0, 1)
        nn = np.stack([dx / (ro + 1e-6), dy / (ro + 1e-6), np.sqrt(np.clip(1 - (rho / (ro + 1e-6)) ** 2, 0, 1))], -1)
        col = shade(nn, SKIN * (0.78 + 0.04 * (6 - kk)), 0.3, 20, 0.35, 0.5, RIM, 0.4)
        cv[y0:y1, x0:x1] = cv[y0:y1, x0:x1] * (1 - m[..., None]) + col * m[..., None]
    # 자른 면
    dx, dy = xx - cx, yy - cy; rho = np.hypot(dx, dy); th = np.arctan2(dy, dx)
    ro = r_outer(th); d = (ro - rho)
    face = np.clip(d, 0, 1)
    epi = np.array([0.96, 0.80, 0.68], np.float32); der = np.array([0.88, 0.55, 0.47], np.float32); pulp = np.array([0.98, 0.84, 0.55], np.float32)
    w_e = np.clip((EPI - d) / 2, 0, 1); w_d = np.clip((EPI + DER - d) / 2, 0, 1) * (1 - w_e)
    w_p = 1 - w_e - w_d
    col = epi * w_e[..., None] + der * w_d[..., None] + pulp * w_p[..., None]
    # 각질 바깥 선(밝게), 층 경계 어둡게, 안쪽 그늘
    col += (np.exp(-(d / 1.5) ** 2) * 0.25)[..., None]
    col *= (1 - 0.22 * np.exp(-((d - EPI) / 1.6) ** 2) - 0.25 * np.exp(-((d - EPI - DER) / 2.0) ** 2))[..., None]
    col *= (0.82 + 0.18 * np.clip(d / (60 * z), 0, 1))[..., None]
    # 진피 유두(물결 경계)
    pap = np.exp(-((d - EPI - 2 * z * np.sin(th * 60)) / (2.5 * z)) ** 2) * 0.12
    col -= pap[..., None] * np.array([0.1, 0.25, 0.25], np.float32)
    cv[y0:y1, x0:x1] = cv[y0:y1, x0:x1] * (1 - face[..., None]) + col * face[..., None]
    inside = lambda px, py, margin: (r_outer(math.atan2(py - cy, px - cx)) - math.hypot(px - cx, py - cy)) > margin
    # 손톱(위쪽 판) + 손톱 바닥
    nb = []
    for k in np.linspace(-2.35, -0.79, 20):
        rr = float(r_outer(np.array(k)))
        nb.append((cx + math.cos(k) * (rr - 3 * z), cy + math.sin(k) * (rr - 3 * z)))
    tube(cv, nb, 9 * z, C('#f6d9d2'), spec=0.85, rim=0.3, sss=0.2)
    # 지방 덩어리(속살) — 줄어들면 안쪽으로 모임
    R = np.random.default_rng(rng_seed)
    sc_in = 1 - 0.07 * shrink
    for i in range(46):
        ang = R.uniform(0.25, math.pi - 0.25) if i < 34 else R.uniform(-0.3, math.pi + 0.3)
        rad = R.uniform(0.25, 0.80)
        px = cx + math.cos(ang) * RX * rad * sc_in; py = cy + 10 * z + math.sin(ang) * RY * rad * sc_in * 0.9
        rr = R.uniform(10, 17) * z * (1 - 0.15 * shrink)
        if not inside(px, py, EPI + DER + rr * 0.9): continue
        if math.hypot(px - cx, py - (cy - 42 * z)) < 72 * z: continue
        sphere(cv, px + 1.5 * math.sin(t * 2 + i), py, rr, C('#ffe39a'), 0.55, 0.45, 0.4, None, 0.4)
    # 뼈(끝마디뼈)
    ell(cv, cx, cy - 42 * z, 62 * z, 40 * z, C('#f6eedc'), 1.0, 0.0, 0.25, 0.2, 0.3, 14, 0.55)
    ell(cv, cx + 2 * z, cy - 41 * z, 47 * z, 28 * z, C('#e9c48c'), 0.9, 0.0, 0.05, 0.05, 0.3, 10, 0.6)
    Rb = np.random.default_rng(2)
    for i in range(14):   # 해면뼈 구멍
        aa = Rb.uniform(0, 6.28); rr = Rb.uniform(0, 0.8)
        ell(cv, cx + math.cos(aa) * 40 * z * rr, cy - 41 * z + math.sin(aa) * 22 * z * rr, 3.5 * z, 2.5 * z, C('#c98f5a'), 0.3, 0, 0.0, 0.0, 0.0)
    # 혈관·신경(양쪽 아래, 지문 쪽)
    for sgn in (-1, 1):
        ax, ay = cx + sgn * 92 * z * sc_in, cy + 52 * z * sc_in
        ra = (14 - 7 * vsq) * z
        ell(cv, ax, ay, ra * 1.25, ra * 1.25, C('#e07a7a'), 0.9, 0, 0.3, 0.3)       # 벽(민무늬근)
        ell(cv, ax, ay, ra, ra, BLOOD * (1 + 0.15 * math.sin(t * 7)), 1.0, 0, 0.6, 0.3)
        vx_, vy_ = cx + sgn * 62 * z * sc_in, cy + 70 * z * sc_in
        ell(cv, vx_, vy_, (9 - 3 * vsq) * z, (9 - 3 * vsq) * z, C('#5a4bb0'), 0.95, 0, 0.5, 0.3)   # 정맥
        nx_, ny_ = cx + sgn * 118 * z * sc_in, cy + 30 * z * sc_in
        ell(cv, nx_, ny_, 11 * z, 11 * z, NERVE, 1.0, 0, 0.6, 0.35)
        if nerve_k > 0:
            glow_dot(cv, nx_, ny_, 12 * z, C('#ffd84a'), nerve_k * (0.6 + 0.4 * math.sin(t * 10)))
        # 잔혈관 그물
        for j in range(3):
            ang0 = (0.35 + 0.32 * j) if sgn > 0 else (math.pi - 0.35 - 0.32 * j)
            ex = cx + math.cos(ang0) * RX * 0.74 * sc_in; ey = cy + math.sin(ang0) * RY * 0.74 * sc_in
            q = bez((ax, ay), ((ax + ex) / 2 + 6 * z * sgn, (ay + ey) / 2 - 6 * z), (ex, ey), 10)
            tube(cv, q, (3.2 - 1.8 * vsq) * z, BLOOD * 1.05, a=0.9, spec=0.5, r1=(2.0 - 1.0 * vsq) * z)


# =====================================================================
# 피부 세로 단면(표피·진피·혈관)
# =====================================================================
def skin_slab(cv, cam, t, ysurf=-120, swell=0.0, ridges=True, cells=True):
    """위쪽이 피부 겉. 반환: 표면 y 함수."""
    sx = lambda xs: cam.p(0, ysurf)[1] + cam.s(5 + swell * 6) * np.sin(xs * 0.022 / cam.z * 2 + 0.4) + (cam.s(2.2) * np.sin(xs * 0.16 / cam.z) if ridges else 0) - cam.s(10 * swell)
    layer(cv, sx, '#fbe0cc', '#efb89c', thick=cam.s(16), spec=0.45)                            # 각질층
    layer(cv, lambda xs: sx(xs) + cam.s(14), '#f2b598', '#e3937b', thick=cam.s(70), spec=0.05)  # 표피
    dsurf = lambda xs: sx(xs) + cam.s(56) + cam.s(8) * np.sin(xs * 0.09 / cam.z + 1)                # 진피 유두
    layer(cv, dsurf, '#e07f6e', '#8f3a3a', thick=cam.s(600), spec=0.12)
    if cells:   # 표피 세포(납작하게 쌓임)
        W = cv.shape[1]
        for row in range(2):
            for i in range(14):
                px = (i + 0.5 * row) * W / 13 - 10; yb = float(sx(np.array([px]))[0])
                py = yb + cam.s(26 + 14 * row)
                ell(cv, px, py, cam.s(20 - 4 * row), cam.s(6 + 2 * row), C('#f7c3a8'), 0.35, 0.0, 0.3, 0.3, 0.2)
                ell(cv, px + cam.s(2), py, cam.s(5), cam.s(3), C('#c9705e'), 0.25, 0.0, 0.1, 0.0, 0.0)
    return sx


def rbc(cv, x, y, r, ang, a=1.0):
    ell(cv, x, y, r, r * 0.55, C('#d0242c'), a, ang, 0.55, 0.35, 0.3)
    ell(cv, x, y, r * 0.45, r * 0.22, C('#8a0c14'), a * 0.55, ang, 0.1, 0.0, 0.0)


def vessel(cv, cam, y, x0, x1, r, t, speed=60, k=1.0, nseed=1, wobble=0.0, squeeze=0.0):
    """가로 혈관 + 흐르는 적혈구. squeeze: 민무늬근 띠 조임."""
    xs = np.linspace(x0, x1, 22)
    wall = [cam.p(x, y + wobble * math.sin(x * 0.02 + t)) for x in xs]
    tube(cv, wall, cam.s(r * 1.28), C('#e9837a'), spec=0.4, rim=0.45, sss=0.4)
    tube(cv, wall, cam.s(r), C('#9c1420'), a=0.85, spec=0.2, rim=0.1)
    R = np.random.default_rng(nseed); n = int((x1 - x0) / (r * 1.1))
    for i in range(n):
        ph = R.uniform(0, 1); oy = R.uniform(-0.55, 0.55) * r
        x = x0 + ((ph * (x1 - x0) + t * speed) % (x1 - x0))
        if x < x0 + r or x > x1 - r: continue
        px, py = cam.p(x, y + oy + wobble * math.sin(x * 0.02 + t))
        rbc(cv, px, py, cam.s(min(r * 0.42, 13)), R.uniform(-0.6, 0.6) + t * 0.5, 0.95)
    # 혈관 벽 민무늬근 띠
    for i in range(int((x1 - x0) / 26)):
        x = x0 + 13 + i * 26; px, py = cam.p(x, y + wobble * math.sin(x * 0.02 + t))
        ring(cv, px, py, cam.s(r * 0.32), cam.s(r * 1.26), C('#ffb3a6'), 0.10 + 0.22 * squeeze, cam.s(2.0))


# =====================================================================
# 물방울·물 분자·구슬
# =====================================================================
def drop(cv, x, y, r, a=1.0, stretch=1.3):
    """맑은 물방울: 투명 몸 + 아래 밝은 굴절 + 위 반짝."""
    ell(cv, x, y, r, r * stretch, np.array([0.62, 0.84, 1.0], np.float32), a * 0.45, 0, 1.0, 0.9, 0.1, 50, 0.15)
    glow_dot(cv, x + r * 0.2, y + r * 0.45 * stretch, r * 0.35, C('#bfe8ff'), 0.35 * a)
    glow_dot(cv, x - r * 0.35, y - r * 0.45 * stretch, r * 0.22, C('#ffffff'), 0.9 * a)


def h2o(cv, x, y, r, ang, a=1.0):
    for s in (-1, 1):
        hx = x + math.cos(ang + s * 0.91) * r * 0.95; hy = y + math.sin(ang + s * 0.91) * r * 0.95
        sphere(cv, hx, hy, r * 0.6, C('#f4f8ff'), a, 0.7, 0.4)
    sphere(cv, x, y, r, C('#3e8ef0'), a, 0.8, 0.5)


def marble(cv, x, y, r, a=1.0, hue=(0.35, 0.75, 0.95)):
    ell(cv, x, y, r, r, np.array(hue, np.float32) * 0.55, a, 0, 1.0, 0.8, 0.5, 60)
    # 속 빛(굴절)
    glow_dot(cv, x + r * 0.3, y + r * 0.35, r * 0.45, np.array(hue, np.float32), 0.5 * a)
    # 속 소용돌이 띠
    q = bez((x - r * 0.6, y + r * 0.1), (x, y - r * 0.6), (x + r * 0.5, y + r * 0.3), 10)
    tube(cv, q, r * 0.08, C('#ffffff'), a=0.35 * a, spec=0.9)
    glow_dot(cv, x - r * 0.38, y - r * 0.42, r * 0.16, C('#ffffff'), 1.0 * a)


def bowl(cv, cam, x, y, w, h, t, water=True, col='#cfe6f2', a=1.0):
    """반투명 그릇(옆에서 약간 위)."""
    cxp, cyp = cam.p(x, y); W2, H2 = cam.s(w), cam.s(h)
    pts = [(cxp - W2, cyp)] + [(cxp + W2 * math.cos(k), cyp + H2 * math.sin(k) * 1.0) for k in np.linspace(math.pi, 0, 30)][1:] + [(cxp + W2, cyp)]
    body = [(cxp - W2, cyp)] + [(cxp + W2 * math.cos(k), cyp + H2 * math.sin(k)) for k in np.linspace(math.pi, 0, 30)]
    poly(cv, body, C(col) * 0.6, a=0.55 * a)
    if water:
        wy = cyp + cam.s(10)
        wb = [(cxp + W2 * 0.96 * math.cos(k), wy + (H2 - cam.s(10)) * 0.95 * math.sin(k)) for k in np.linspace(math.pi, 0, 30)]
        poly(cv, wb, WATER * 0.8, a=0.55 * a)
        ring(cv, cxp, wy, W2 * 0.96, cam.s(12), C('#bfe6ff'), 0.6 * a, cam.s(2))
    ring(cv, cxp, cyp, W2, cam.s(16), C('#eaf6ff'), 0.85 * a, cam.s(3))
    # 유리 광택 띠
    q = [(cxp - W2 * 0.78 + cam.s(4) * math.cos(k * 0.3), cyp + H2 * 0.15 + H2 * 0.6 * k) for k in np.linspace(0, 1, 8)]
    tube(cv, q, cam.s(3.5), C('#ffffff'), a=0.35 * a, spec=0.9)


def common_bath_bg(cv, t, warm=0.55):
    bg(cv, '#0d2038', '#03070e', glow='#8a5a34', glow_xy=(0.5, 0.42), glow_r=0.75)
    bokeh(cv, 21, 9, t, C('#ffd7a0'), 0.10)


# =====================================================================
# 장면
# =====================================================================
def bath_hand(c):
    """훅: 물에서 쑥 올라오는 손가락들, 손끝 쭈글쭈글, 물방울 튐·뚝뚝 — 아래 2/3에."""
    cv = c.cv; u = c.u; t = c.t
    bg(cv, '#14304e', '#050b16', glow='#c07a44', glow_xy=(0.5, 0.55), glow_r=0.65)
    bokeh(cv, 21, 10, c.T, C('#ffd7a0'), 0.16)
    cam = cam_push(cv, u, 1.15, 1.32, cx=(0, 15), cy=(-50, -72))
    rise = 80 * (1 - eout(min(1, u * 1.7)))
    fingers, thumb = hand(cv, cam, 0, 200 + rise, 1.15, t, wr=1.0, view='pad', wrist=320)
    wl = cam.p(0, 60)[1]
    water_surface(cv, wl, c.T, tint=np.array([0.08, 0.26, 0.46], np.float32), a=0.52, amp=5, caustic=0.35)
    R = np.random.default_rng(5)
    for i in range(18):   # 처음 솟아오를 때 튀는 물
        vx = R.uniform(-160, 160); vy = R.uniform(-330, -190); x0 = R.uniform(-150, 150)
        tt = t * 0.95 - R.uniform(0, 0.15)
        if tt <= 0: continue
        x = x0 + vx * tt; y = 60 + vy * tt + 0.5 * 750 * tt * tt
        if y > 60: continue
        drop(cv, *cam.p(x, y), cam.s(R.uniform(2.5, 6)), 0.9, 1.2)
    for i, (b, tp, r) in enumerate(fingers + [thumb]):   # 손끝에서 뚝뚝
        ph = (t * 0.85 + i * 0.37) % 1.0
        d = (tp - b) / np.linalg.norm(tp - b)
        if d[1] > -0.5: continue
        px, py = cam.p(tp[0], tp[1] + r * 0.2)
        if ph < 0.35:   # 매달린 물방울 커짐
            drop(cv, px + cam.s(r * 0.55), py + cam.s(r * 0.6), cam.s(3 + 5 * ph / 0.35), 0.9, 1.1)
    # 손가락 옆 흐르는 물방울
    for i, (b, tp, r) in enumerate(fingers):
        ph = (t * 0.6 + i * 0.29) % 1.0
        p = b + (tp - b) * (0.85 - 0.6 * ph)
        drop(cv, *cam.p(p[0] + r * 0.6, p[1]), cam.s(4.5), 0.8, 1.5)
    for i in range(6):   # 수면 동심원
        ph = (t * 0.7 + i * 0.21) % 1.0; x = -150 + i * 60
        ring(cv, cam.p(x, 60)[0], wl + 3, cam.s(18 + 60 * ph), cam.s(4 + 10 * ph), C('#d8f1ff'), 0.6 * (1 - ph), 2)
    particles(cv, 31, 14, t, C('#ffffff'), area=(0, 0, 720, 550), r=(1.5, 3.5), speed=(-15, -35), a=0.18)
    cv *= 1.22
    bloom(cv, 0.75, 12, 0.6); finish(cv, c.rng, vig=0.3)


def water_soak(c):
    """오해: 물 분자가 피부 속으로 스며든다? (피부 세로 단면 + 물 분자)."""
    cv = c.cv; u = c.u; t = c.t
    bg(cv, '#0b2a4a', '#2a0c10')
    cam = cam_push(cv, u, 1.1, 1.32, cx=(-20, 10), cy=(10, 30))
    sx = skin_slab(cv, cam, t, ysurf=-10, swell=0.5 * u)
    H, W = cv.shape[:2]; xs = np.arange(W, dtype=np.float32); top = sx(xs)
    yy = np.arange(H, dtype=np.float32)[:, None]; wm = np.clip(top[None, :] - yy, 0, 1) * 0.35
    cv[:] = cv * (1 - wm[..., None]) + WATER * wm[..., None] * 0.9
    # 물빛 무늬
    xx = xs[None, :]
    cs = np.clip(np.sin(xx * 0.05 + t * 1.4 + np.sin(yy * 0.06 + t) * 1.5) * np.sin(yy * 0.05 - t * 1.2 + np.sin(xx * 0.04) * 1.4), 0, 1) ** 5
    cv += (cs * np.clip(top[None, :] - yy, 0, 1) * 0.15)[..., None] * np.array([0.6, 0.9, 1], np.float32)
    R = np.random.default_rng(8)
    for i in range(24):
        x = R.uniform(-300, 300); y0 = R.uniform(-240, -40); sp = R.uniform(50, 95)
        y = y0 + sp * t * 1.3
        ang = R.uniform(0, 6.28) + t * R.uniform(-2, 2)
        px, py = cam.p(x + 8 * math.sin(t * 2 + i), y)
        surf_here = float(sx(np.array([px]))[0])
        a = 1.0 if py < surf_here else max(0, 1 - (py - surf_here) / cam.s(26))
        if a > 0: h2o(cv, px, py, cam.s(10), ang, a)
    if u > 0.3:
        label(cv, '흡수?', *cam.p(150, 115), size=34, box=(0.15, 0.45, 0.8))
    bloom(cv, 0.8, 8, 0.45); finish(cv, c.rng)


NPATHS = None


def nerve_paths(fingers, thumb, cam, wrist_xy):
    """손목 → 손가락 양옆 신경(바닥쪽 손가락 신경)."""
    paths = []
    W0 = np.array(wrist_xy)
    for (b, tp, r) in fingers + [thumb]:
        d = (tp - b) / np.linalg.norm(tp - b); n = np.array([-d[1], d[0]])
        for s in (-1, 1):
            p0 = W0 + np.array([s * 14, 0]); p1 = b + n * s * r * 0.55 + d * (-60)
            p2 = b + n * s * r * 0.55; p3 = tp - d * r * 0.3 + n * s * r * 0.35
            q = list(bez(cam.p(*p0), cam.p(*(W0 * 0.4 + p1 * 0.6)), cam.p(*p1), 12)) + list(bez(cam.p(*p1), cam.p(*p2), cam.p(*p3), 12))[1:]
            paths.append(np.array(q))
    return paths


def nerve_hand(c):
    """손 전체 + 빛나는 신경 길(반투명 피부)."""
    cv = c.cv; u = c.u; t = c.t
    bg(cv, '#06121f', '#020509', glow='#1d4d7a', glow_xy=(0.5, 0.45), glow_r=0.8)
    cam = cam_push(cv, u, 0.78, 0.92, cx=(0, 0), cy=(-20, -40), rot=(0.06, -0.02))
    fingers, thumb = hand(cv, cam, 0, 90, 1.0, t, wr=0.0, view='pad', xray=0.65, wrist=330)
    paths = nerve_paths(fingers, thumb, cam, (0, 420))
    for i, q in enumerate(paths):
        tube(cv, q, cam.s(3.2), NERVE, a=0.95, spec=0.6, r1=cam.s(2.2))
        add_glow_line(cv, q, C('#ffcc33'), w=cam.s(6), k=0.35, blur_r=5)
        pulse_along(cv, q, (t * 0.75 + i * 0.11) % 1.0, C('#fff1a0'), cam.s(7), n=2, spacing=0.5)
    if u > 0.3: label(cv, '신경', *cam.p(-230, 120), size=34, box=(0.75, 0.55, 0.05))
    bloom(cv, 0.72, 10, 0.7); finish(cv, c.rng)


def side_finger(cv, cam, t, base=(-330.0, -10), tip=(200.0, 25), r=62, wr=0.0, vsq=0.0, xr=0.35, cut=None, inner=0.8):
    """옆에서 본 손가락: 손톱 위쪽, 반투명 피부 속 뼈 3마디·동맥·신경."""
    base = np.asarray(base, float); tip = np.asarray(tip, float)
    d = (tip - base) / np.linalg.norm(tip - base); n = np.array([-d[1], d[0]])
    dors = -1 if n[1] > 0 else 1        # 화면 위쪽이 손톱(손등) 쪽
    finger(cv, cam, base, tip, r, t, 0.0, 'side', 1.0, r_tip=r * 0.9, creases=True, xray=xr * 0.3, dorsal=dors)
    # 잘라 본 속(진피·속살 색) — 손톱 쪽 가장자리는 남김
    finger(cv, cam, base, tip, r * 0.84, t, 0.0, 'pad', 0.82, r_tip=r * 0.74, creases=False, col=C('#e79b86'), tint=(C('#b85a50'), 0.25))
    up = n if dors > 0 else -n          # 손등 방향 벡터
    # 뼈 3마디(손등 쪽으로 살짝 치우침)
    for (s0, s1, rr) in [(-0.1, 0.38, 0.36), (0.44, 0.68, 0.32), (0.74, 0.90, 0.26)]:
        q = [cam.p(*(base + (tip - base) * s + up * r * 0.12)) for s in np.linspace(s0, s1, 6)]
        tube(cv, q, cam.s(rr * r), C('#efe6d2'), a=0.55 * inner, spec=0.35, rim=0.3)
    # 동맥(빨강)·신경(노랑) — 지문 쪽(아래)으로
    art = np.array([cam.p(*(base + (tip - base) * s - up * r * (0.48 - 0.1 * s) + up * 3 * math.sin(s * 9))) for s in np.linspace(0, 0.97, 30)])
    tube(cv, art, cam.s(7 - 3.5 * vsq), BLOOD * 1.1, a=0.95 * inner, spec=0.6, r1=cam.s(5 - 2.5 * vsq))
    endp = base + (tip - base) * 0.97 - up * r * 0.38
    for j in range(5):
        e2 = endp + rot(d, -1.0 + j * 0.5) * r * 0.5
        q = bez(cam.p(*endp), cam.p(*((endp + e2) / 2 - up * 5)), cam.p(*e2), 8)
        tube(cv, q, cam.s(2.6 - 1.3 * vsq), BLOOD * 1.1, a=0.9 * inner, spec=0.5, r1=cam.s(1.4))
    nv = np.array([cam.p(*(base + (tip - base) * s - up * r * (0.62 - 0.12 * s) + up * 3 * math.sin(s * 7 + 1))) for s in np.linspace(0, 0.95, 34)])
    if cut is None:
        tube(cv, nv, cam.s(4.5), NERVE, a=inner, spec=0.6, r1=cam.s(3.2))
        add_glow_line(cv, nv, C('#ffcc33'), w=cam.s(7), k=0.3 * inner)
    else:
        i0 = int(len(nv) * cut); g = 2
        tube(cv, nv[:i0], cam.s(4.5), NERVE, a=1.0, spec=0.6)
        add_glow_line(cv, nv[:i0], C('#ffcc33'), w=cam.s(7), k=0.3)
        tube(cv, nv[i0 + g:], cam.s(4.2), C('#9a948a'), a=0.95, spec=0.3, r1=cam.s(3.2))
    return nv, endp


def signal_travel(c):
    """손끝이 물에 잠김 → 교감신경 따라 빛 신호가 손끝 혈관으로."""
    cv = c.cv; u = c.u; t = c.t
    bg(cv, '#0a1a2c', '#03060c', glow='#204a70', glow_xy=(0.6, 0.45), glow_r=0.8)
    cam = cam_push(cv, u, 0.95, 1.1, cx=(-20, 20), cy=(-10, 10))
    base, tip = (-420, -210), (190, 95)
    nv, endp = side_finger(cv, cam, t, base, tip, r=64, xr=0.35)
    for j in range(3):
        v = u * 1.7 - j * 0.25
        if v > 0: pulse_along(cv, nv, min(0.999, v % 1.0), C('#fff2a0'), cam.s(10), n=1)
    ep = cam.p(*endp)
    glow_dot(cv, ep[0], ep[1], cam.s(28), C('#ff5050'), 0.4 * eout(max(0, u * 2 - 0.6)))
    wl = cam.p(0, 40)[1]
    water_surface(cv, wl, c.T, a=0.45, amp=4)
    # 손가락이 물에 들어간 자리 물결
    ex = cam.p(70, 40)[0]
    for k in range(3):
        ph = (t * 0.8 + k / 3) % 1.0
        ring(cv, ex, wl + 2, cam.s(40 + 120 * ph), cam.s(6 + 14 * ph), C('#d8f1ff'), 0.6 * (1 - ph), 2)
    particles(cv, 41, 10, t, C('#cfeeff'), area=(0, wl + 10, 720, 550), r=(2, 4.5), speed=(-30, -60), a=0.45)
    if u > 0.25: label(cv, '교감신경', *cam.p(-250, -10), size=30, box=(0.75, 0.55, 0.05))
    bloom(cv, 0.74, 10, 0.65); finish(cv, c.rng)


def vessel_narrow(c):
    """확대: 피부 아래 혈관이 조여 좁아짐(신경 끝이 닿아 신호), 적혈구 흐름 느려짐."""
    cv = c.cv; u = c.u; t = c.t
    bg(cv, '#2a0c10', '#12040a')
    cam = cam_push(cv, u, 1.0, 1.2, cx=(0, -10), cy=(-10, 10))
    skin_slab(cv, cam, t, ysurf=-215)
    sq = eout(min(1, max(0, (u - 0.1) * 1.5)))
    r = 62 - 30 * sq
    vessel(cv, cam, 50, -420, 420, r, t, speed=150 - 90 * sq, nseed=3, wobble=6, squeeze=sq)
    # 신경 가지(위에서 혈관 벽으로)
    for k, xn in enumerate((-160, 130)):
        q = bez(cam.p(xn - 120, -150), cam.p(xn - 30, -60), cam.p(xn, 50 - r * 1.25), 16)
        tube(cv, q, cam.s(4.5), NERVE, a=1.0, spec=0.6, r1=cam.s(3))
        add_glow_line(cv, q, C('#ffcc33'), w=cam.s(6), k=0.3)
        pulse_along(cv, q, (t * 1.3 + k * 0.4) % 1.0, C('#fff2a0'), cam.s(8), n=2, spacing=0.5)
    # 조이는 화살표
    if u > 0.2:
        aa = min(1, (u - 0.2) * 4)
        for xa in (-40, 260):
            arrow(cv, *cam.p(xa, -75 - 10 * math.sin(t * 6)), *cam.p(xa, 50 - r * 1.3 - 6), col=(1, 0.86, 0.15), w=6, a=aa)
            arrow(cv, *cam.p(xa, 175 + 10 * math.sin(t * 6)), *cam.p(xa, 50 + r * 1.3 + 6), col=(1, 0.86, 0.15), w=6, a=aa)
    if u > 0.3: label(cv, '혈관', *cam.p(-270, 185), size=34, box=(0.75, 0.12, 0.15))
    bloom(cv, 0.78, 9, 0.5); finish(cv, c.rng)


def skin_fold(c):
    """손끝 가로 단면: 속살 줄어듦 → 겉 피부 접힘(주름)."""
    cv = c.cv; u = c.u; t = c.t
    bg(cv, '#1c0c16', '#07030a', glow='#5a2440', glow_xy=(0.5, 0.5), glow_r=0.8)
    cam = cam_push(cv, u, 1.18, 1.32, cx=(0, 0), cy=(-5, 15))
    s = eout(min(1, max(0, (u - 0.05) * 1.35)))
    tip_section(cv, cam, t, shrink=s, vsq=s, nerve_k=0.3)
    # 안으로 모이는 화살표
    if u > 0.15:
        aa = min(1, (u - 0.15) * 4)
        for ang in (0.35, math.pi - 0.35):
            r0 = 230 - 10 * math.sin(t * 5); r1 = 168
            arrow(cv, *cam.p(math.cos(ang) * r0, math.sin(ang) * r0 * 0.85), *cam.p(math.cos(ang) * r1, math.sin(ang) * r1 * 0.85), col=(1, 0.86, 0.15), w=6, a=aa)
    if u > 0.45: label(cv, '주름', *cam.p(0, 205), size=34, box=(0.8, 0.35, 0.1))
    bloom(cv, 0.8, 9, 0.45); finish(cv, c.rng)


def nerve_cut(c):
    """손가락 신경이 끊김: 신호가 끊긴 곳에서 멈춰 튐."""
    cv = c.cv; u = c.u; t = c.t
    bg(cv, '#160a12', '#050207', glow='#4a1a24', glow_xy=(0.45, 0.5), glow_r=0.8)
    cam = cam_push(cv, u, 0.92, 1.1, cx=(10, 30), cy=(30, 25), rot=(0.04, -0.03))
    nv, endp = side_finger(cv, cam, t, (-420, 120), (260, -50), r=66, xr=0.45, cut=0.38, inner=0.7)
    i0 = int(len(nv) * 0.38)
    pre = nv[:i0]
    for j in range(2):
        ph = (t * 1.1 + j * 0.5) % 1.0
        pulse_along(cv, pre, min(0.999, ph), C('#fff2a0'), cam.s(9), n=1)
    gx, gy = (nv[i0 - 1] + nv[min(len(nv) - 1, i0 + 3)]) / 2
    fl = 0.5 + 0.5 * math.sin(t * 18)
    glow_dot(cv, gx, gy, cam.s(14), C('#ff4030'), 0.7 * fl + 0.3)
    R = np.random.default_rng(int(t * 12))
    for k in range(6):
        a = R.uniform(0, 6.28); rr = R.uniform(8, 26)
        sphere(cv, gx + math.cos(a) * cam.s(rr), gy + math.sin(a) * cam.s(rr), cam.s(2.2), C('#ffb060'), 0.8)
    xs = cam.s(10); oy = -cam.s(30)
    im = Image.fromarray((np.clip(cv, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    for (a0, b0, a1, b1) in ((-1, -1, 1, 1), (-1, 1, 1, -1)):
        d.line([gx + a0 * xs, gy + oy + b0 * xs, gx + a1 * xs, gy + oy + b1 * xs], fill=(255, 60, 50), width=int(cam.s(5)))
    cv[:] = np.asarray(im).astype(np.float32) / 255
    if u > 0.3: label(cv, '신경 손상', *cam.p(-170, -100), size=30, box=(0.75, 0.15, 0.15))
    bloom(cv, 0.84, 9, 0.5); finish(cv, c.rng)


def clock(cv, x, y, r, t, a=1.0):
    ell(cv, x, y, r, r, C('#f2f2f2'), a, 0, 0.8, 0.4, 0.1)
    ring(cv, x, y, r * 0.98, r * 0.98, C('#334455'), a, max(2, r * 0.1))
    for k in range(12):
        an = k * math.pi / 6; glow_dot(cv, x + math.cos(an) * r * 0.78, y + math.sin(an) * r * 0.78, r * 0.035, C('#223344'), -2.0 * a)
    im = Image.fromarray((np.clip(cv, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    am = t * 6.0; ah = t * 0.5
    d.line([x, y, x + math.sin(am) * r * 0.75, y - math.cos(am) * r * 0.75], fill=(30, 40, 60), width=max(2, int(r * 0.08)))
    d.line([x, y, x + math.sin(ah) * r * 0.5, y - math.cos(ah) * r * 0.5], fill=(30, 40, 60), width=max(3, int(r * 0.12)))
    d.ellipse([x - r * 0.08, y - r * 0.08, x + r * 0.08, y + r * 0.08], fill=(220, 60, 50))
    cv[:] = np.asarray(im).astype(np.float32) / 255


def smooth_finger(c):
    """물속 두 손가락: 정상은 주름이 생기고, 신경 손상 쪽은 매끈."""
    cv = c.cv; u = c.u; t = c.t
    bg(cv, '#0e2a48', '#040a14', glow='#3a7aaa', glow_xy=(0.5, 0.3), glow_r=0.8)
    cam = cam_push(cv, u, 1.0, 1.12, cx=(0, 0), cy=(10, 0))
    wr = eout(min(1, u * 1.4))
    for sx, w_, sd in ((-120, wr, 3), (120, 0.0, 7)):
        bob = 4 * math.sin(t * 2 + sx)
        finger(cv, cam, (sx, 330 + bob), (sx, -80 + bob), 56, t, w_, 'pad', 1.0, r_tip=52, seed=sd)
    H, W = cv.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cs = np.sin(xx * 0.035 + c.T * 1.3 + np.sin(yy * 0.04 + c.T) * 2.2) * np.sin(yy * 0.045 - c.T * 1.1 + np.sin(xx * 0.03) * 2.0)
    cv[:] = cv * 0.9 + WATER * 0.05 + (np.clip(cs, 0, 1) ** 4 * 0.07)[..., None] * np.array([0.6, 0.9, 1], np.float32)
    particles(cv, 51, 16, t, C('#cfeeff'), area=(0, 0, 720, 550), r=(2, 5), speed=(-40, -80), a=0.4)
    clock(cv, *cam.p(0, -170), cam.s(36), c.T * 3.0)
    label(cv, '정상', *cam.p(-120, 210), size=32, box=(0.12, 0.5, 0.3))
    label(cv, '신경 손상', *cam.p(120, 210), size=30, box=(0.75, 0.15, 0.15))
    bloom(cv, 0.8, 9, 0.45); finish(cv, c.rng)


def question(c):
    """주름진 손끝 클로즈업 + 통통 튀는 물음표."""
    cv = c.cv; u = c.u; t = c.t
    bg(cv, '#1a1030', '#06040c', glow='#6a3a8a', glow_xy=(0.5, 0.4), glow_r=0.75)
    bokeh(cv, 61, 8, c.T, C('#c9a0ff'), 0.08)
    cam = cam_push(cv, u, 1.4, 1.6, cx=(-60, -40), cy=(-60, -50), rot=(-0.05, 0.05))
    finger(cv, cam, (-80, 400), (-80, -120), 80, t, 1.0, 'pad', 1.0, r_tip=74, seed=11, creases=True)
    bounce = abs(math.sin(t * 5.0)) * 40
    sq = 1.0
    px, py = cam.p(95, -110 - bounce)
    glow_dot(cv, px, py, 60, C('#ffcc33'), 0.25)
    glossy_text(cv, '?', px, py, 190, C('#ffd02a'))
    for k in range(4):
        a = t * 2 + k * 1.57; sparkle(cv, px + math.cos(a) * 110, py + math.sin(a) * 80, 10, C('#fff2b0'), 0.8)
    bloom(cv, 0.78, 10, 0.55); finish(cv, c.rng)


def marble_test(c):
    """2013년 실험: 물그릇 속 젖은 구슬을 주름진 손이 집으러 내려옴 + 초시계."""
    cv = c.cv; u = c.u; t = c.t
    bg(cv, '#10243a', '#05090f', glow='#3a6a90', glow_xy=(0.45, 0.35), glow_r=0.85)
    cam = cam_push(cv, u, 0.95, 1.05, cx=(-30, -20), cy=(0, 20))
    H, W = cv.shape[:2]; ty = int(cam.p(0, 190)[1])
    if ty < H:
        g = np.linspace(0, 1, H - ty)[:, None, None]
        cv[ty:] = cv[ty:] * 0.25 + (C('#5d4231') * (1 - g) + C('#22170f') * g) * 0.75
        cv[ty:ty + 2] += 0.12
    bowl(cv, cam, -150, 120, 170, 90, t, water=True)
    bowl(cv, cam, 230, 135, 120, 64, t, water=False, col='#dfe8ee')
    R = np.random.default_rng(3)
    for i in range(10):
        x = -150 + R.uniform(-120, 120); y = 160 + R.uniform(-15, 30)
        marble(cv, *cam.p(x, y + 2 * math.sin(t * 2 + i)), cam.s(17), 0.9, hue=[(0.35, 0.75, 0.95), (0.95, 0.5, 0.35), (0.5, 0.9, 0.5)][i % 3])
    for i in range(2):
        marble(cv, *cam.p(210 + i * 40, 160), cam.s(17), 1.0, hue=[(0.95, 0.5, 0.35), (0.35, 0.75, 0.95)][i])
    # 위에서 내려오는 손(손등, 손가락 아래로) — 손끝이 물에 들어갔다 나옴
    dn = 115 * (0.5 - 0.5 * math.cos(t * 3.0))
    hand(cv, cam, -150, -255 + dn, 0.85, t, wr=1.0, view='back', ang=math.pi, mirror=1, wrist=300, spread=0.5)
    bowl(cv, cam, -150, 120, 170, 90, t, water=True, a=0.3)
    clock(cv, *cam.p(235, -110), cam.s(48), c.T * 4)
    label(cv, '2013년', *cam.p(235, -200), size=34, box=(0.85, 0.6, 0.1))
    bloom(cv, 0.8, 9, 0.5); finish(cv, c.rng)


def marble_move(c):
    """엄지·검지로 젖은 구슬을 집어 빠르게 옮김(카메라가 따라감, 잔상·튀는 물)."""
    cv = c.cv; u = c.u; t = c.t
    ph = (u * 1.6) % 1.0
    k = ease(min(1, ph / 0.8))
    def pos(kk):
        return np.array([-260 + 520 * kk, 70 - 150 * math.sin(math.pi * kk)])
    p = pos(k)
    bg(cv, '#0b2036', '#03070d', glow='#2f6c96', glow_xy=(0.5, 0.45), glow_r=0.8)
    cam = Cam(cv, p[0] * 0.75, 10 + 0.3 * (p[1] - 70), 1.15)
    bowl(cv, cam, -260, 150, 130, 70, t, water=True)
    bowl(cv, cam, 260, 150, 130, 70, t, water=False, col='#dfe8ee')
    for j in range(10, 0, -1):   # 잔상
        kk = k - j * 0.025
        if kk <= 0 or k >= 0.999: continue
        q = pos(kk); marble(cv, *cam.p(*q), cam.s(30), 0.08 * (11 - j) / 10)
    if 0.03 < k < 0.97:
        trail = [cam.p(*pos(max(0, k - j * 0.02))) for j in range(12)]
        add_glow_line(cv, trail, C('#9fdcff'), w=cam.s(16), k=0.35, blur_r=6)
    mx, my = p
    finger(cv, cam, (mx - 420, my - 330), (mx - 14, my - 38), 33, t, 1.0, 'pad', 1.0, r_tip=30, seed=3)
    marble(cv, *cam.p(mx, my), cam.s(30), 1.0)
    finger(cv, cam, (mx - 450, my + 250), (mx - 24, my + 34), 37, t, 1.0, 'pad', 1.0, r_tip=33, seed=9)
    R = np.random.default_rng(int(u * 1.6) + 4)
    for i in range(12):
        tt = ph * 1.3 - R.uniform(0, 0.25)
        if tt <= 0: continue
        sp = pos(max(0, min(1, k - 0.08)))
        x = sp[0] + R.uniform(-70, 70) * tt * 2.5; y = sp[1] + 30 + (-100 * tt + 650 * tt * tt)
        drop(cv, *cam.p(x, y), cam.s(R.uniform(3, 6)), max(0, 1 - tt))
    bloom(cv, 0.78, 10, 0.55); finish(cv, c.rng)


def tire_tread(c):
    """타이어 홈이 물을 빼듯 → 손끝 주름도 물길(같은 흐름으로 바뀜)."""
    cv = c.cv; u = c.u; t = c.t
    H, W = cv.shape[:2]
    mix_k = ease(min(1, max(0, (u - 0.42) / 0.18)))
    cam = cam_push(cv, u, 1.0, 1.15, cx=(0, 0), cy=(0, 0), rot=(0.0, 0.04))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    # ---- 타이어 바닥면(위에서 본 접지면)
    A = np.zeros((H, W, 3), np.float32)
    if mix_k < 1:
        bg(A, '#2a3440', '#10151c')
        lx = (xx - W / 2) / cam.z; ly = (yy - H / 2) / cam.z + t * 260
        tw = 230
        inside = np.clip((tw - np.abs(lx)) * 0.5, 0, 1)
        vg = ((ly - 0.75 * np.abs(lx)) % 90)
        groove_v = np.clip(1 - np.abs(vg - 45) / 9, 0, 1) * (np.abs(lx) > 18)
        groove_c = np.clip(1 - np.abs(np.abs(lx) - 95) / 10, 0, 1)
        gr = np.maximum(groove_v, groove_c)
        rub = np.array([0.13, 0.13, 0.15], np.float32) + 0.05 * np.sin(ly * 0.5)[..., None] * 0
        blockhl = np.clip(1 - gr * 3, 0, 1)
        cyl = 0.35 + 0.65 * np.cos(np.clip(lx / tw, -1, 1) * 1.25)
        col = rub * ((1 + 0.9 * blockhl) * cyl)[..., None] + (np.exp(-((lx + 0.35 * tw) / 40) ** 2) * 0.06 * blockhl)[..., None]
        # 블록 가장자리 하이라이트
        edge = np.exp(-((vg - 33) / 2.5) ** 2) * (np.abs(lx) > 18) * 0.25
        col = col + edge[..., None]
        wcol = np.array([0.25, 0.55, 0.85], np.float32) * (0.7 + 0.3 * np.sin(ly * 0.2 - t * 20)[..., None])
        col = col * (1 - gr[..., None]) + wcol * gr[..., None]
        A = A * (1 - inside[..., None]) + col * inside[..., None]
        # 양옆 물보라 입자
        R = np.random.default_rng(7)
        for i in range(40):
            ph = (R.uniform(0, 1) + t * 1.6) % 1.0; side = 1 if i % 2 else -1
            x = W / 2 + side * cam.s(tw + 10 + 120 * ph); y = R.uniform(0, H) + 30 * math.sin(i)
            drop(A, x, y, R.uniform(2.5, 5.5) * cam.z, (1 - ph), 1.0)
        # 홈 따라 흘러 나가는 물 알갱이
        for i in range(30):
            ph = (R.uniform(0, 1) + t * 1.2) % 1.0; side = 1 if i % 2 else -1
            s = 20 + ph * (tw - 20); row = R.integers(-4, 5)
            ly0 = row * 90 + 45 + 0.75 * s - (t * 260) % 90
            x = W / 2 + side * cam.s(s); y = H / 2 + cam.s(ly0)
            glow_dot(A, x, y, 3.5, C('#9fdcff'), 0.8)
        A = bloom(A, 0.75, 8, 0.4)
        label(A, '타이어 홈', W / 2, 60, size=34, box=(0.15, 0.15, 0.18))
    # ---- 손끝 바닥면(지문 쪽, 물길 주름)
    B = np.zeros((H, W, 3), np.float32)
    if mix_k > 0:
        bg(B, '#1a2a3a', '#070b12', glow='#2a5a80', glow_xy=(0.5, 0.5), glow_r=0.7)
        cx, cy = W / 2, H / 2 + 20
        rx, ry = 210 * cam.z, 250 * cam.z
        dx, dy = (xx - cx) / rx, (yy - cy) / ry; d2 = dx * dx + dy * dy
        m = np.clip((1 - d2) * 40, 0, 1)
        dz = np.sqrt(np.clip(1 - d2, 0, 1)); n = np.stack([dx, dy, dz + 0.3], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
        rr = np.sqrt(d2)
        g, pa, pl = wrinkle_relief(dy * ry / rx * 1.3, dx * 1.3, 17, 0.05)
        env = np.clip((rr - 0.08) * 6, 0, 1)
        n[..., 0] += pl * env * 0.9; n[..., 1] += pa * env * 0.9
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        fp = 0.035 * (0.5 + 0.5 * np.sin(rr * 120))
        col = shade(n, SKIN, 0.4, 22, 0.38, 0.4, RIM, 0.4)
        col = col * (1 - (0.30 * g * env + fp)[..., None])
        flow = g * env * (0.55 + 0.45 * np.sin(rr * 26 - t * 12))
        col = col * (1 - 0.6 * flow[..., None]) + (flow * 0.85)[..., None] * np.array([0.35, 0.72, 1.0], np.float32)
        B = B * (1 - m[..., None]) + col * m[..., None]
        R = np.random.default_rng(9)
        for i in range(26):
            ph = (R.uniform(0, 1) + t * 0.9) % 1.0
            r_ = 1.02 + ph * 0.35; th_ = R.uniform(0, 6.28)
            drop(B, cx + math.cos(th_) * rx * r_, cy + math.sin(th_) * ry * r_, 4.5, 1 - ph, 1.0)
        B = bloom(B, 0.8, 8, 0.4)
        label(B, '손끝 주름', W / 2, 60, size=34, box=(0.15, 0.4, 0.7))
    cv[:] = A * (1 - mix_k) + B * mix_k
    finish(cv, c.rng)


def paper(cv, cam, x, y, w, h, ang, t, bars, mark, a=1.0):
    """연구 논문 카드: 글줄 + 막대그래프."""
    cs, sn = math.cos(ang), math.sin(ang)
    P = lambda px, py: cam.p(x + px * cs - py * sn, y + px * sn + py * cs)
    # 그림자
    poly(cv, [P(-w / 2 + 14, -h / 2 + 18), P(w / 2 + 14, -h / 2 + 18), P(w / 2 + 14, h / 2 + 18), P(-w / 2 + 14, h / 2 + 18)], (0, 0, 0), a=0.45 * a, blur_r=10)
    poly(cv, [P(-w / 2, -h / 2), P(w / 2, -h / 2), P(w / 2, h / 2), P(-w / 2, h / 2)], C('#f4f1ea'), a=a)
    poly(cv, [P(-w / 2, -h / 2), P(w / 2, -h / 2), P(w / 2, -h / 2 + 10), P(-w / 2, -h / 2 + 10)], C('#ffffff'), a=0.6 * a)
    for i in range(4):   # 글줄
        ww = w * (0.75 if i else 0.55)
        tube(cv, [P(-w / 2 + 22, -h / 2 + 34 + i * 20), P(-w / 2 + 22 + ww, -h / 2 + 34 + i * 20)], cam.s(4), C('#9aa3ad'), a=a, spec=0.0, rim=0.0)
    # 막대 2개 (주름 / 매끈)
    base_y = h / 2 - 30
    for j, (val, col) in enumerate(zip(bars, ('#e06a4a', '#4a8ae0'))):
        bx = -40 + j * 80; bh = val * (h * 0.42)
        pts = [P(bx - 22, base_y), P(bx + 22, base_y), P(bx + 22, base_y - bh), P(bx - 22, base_y - bh)]
        poly(cv, pts, C(col), a=a)
        poly(cv, [P(bx - 22, base_y - bh), P(bx - 10, base_y - bh), P(bx - 10, base_y), P(bx - 22, base_y)], (1, 1, 1), a=0.18 * a)
    tube(cv, [P(-w / 2 + 25, base_y), P(w / 2 - 25, base_y)], cam.s(2), C('#555b63'), a=a, spec=0, rim=0)


def research_page(c):
    """연구 결과 두 장: 하나는 차이 있음, 하나는 차이 없음 → 돋보기가 오가며 '연구 중'."""
    cv = c.cv; u = c.u; t = c.t
    bg(cv, '#14202e', '#05080d', glow='#3a4f6a', glow_xy=(0.5, 0.4), glow_r=0.8)
    bokeh(cv, 71, 8, c.T, C('#a0c8ff'), 0.07)
    cam = cam_push(cv, u, 0.95, 1.08, cx=(0, 0), cy=(-10, -20))
    g = eout(min(1, u * 2.2))
    paper(cv, cam, -150, -10 + 6 * math.sin(t * 1.5), 230, 300, -0.07, t, (0.95 * g, 0.55 * g), 'diff')
    paper(cv, cam, 150, -10 + 6 * math.sin(t * 1.5 + 1.5), 230, 300, 0.07, t, (0.75 * g, 0.75 * g), 'same')
    # 카드 위 작은 표시: 왼쪽 초록 체크 원, 오른쪽 회색 물결 원
    for (x, colr) in ((-150, '#3fbf6a'), (150, '#9aa3ad')):
        ell(cv, *cam.p(x, -195 + 4 * math.sin(t * 3 + x)), cam.s(20), cam.s(20), C(colr), g, 0, 0.6, 0.3)
    ck = [cam.p(-161, -195), cam.p(-152, -186), cam.p(-137, -205)]
    if g > 0.3: tube(cv, ck, cam.s(3), C('#ffffff'), a=1.0, spec=0, rim=0)
    q = [cam.p(150 - 12 + j * 3, -195 + 4 * math.sin(j * 1.2)) for j in range(9)]
    if g > 0.3: tube(cv, q, cam.s(2.5), C('#ffffff'), a=1.0, spec=0, rim=0)
    mx = 160 * math.sin(t * 2.4); my = 40 + 20 * math.cos(t * 2.4)
    px, py = cam.p(mx, my); R = cam.s(62)
    region = _box(cv, px - R, py - R, px + R, py + R)
    if region:
        x0, y0, x1, y1 = region; yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        d = np.hypot(xx - px, yy - py) / R; m = np.clip((1 - d) * R * 0.5, 0, 1)
        sx = np.clip((px + (xx - px) * 0.7).astype(int), 0, cv.shape[1] - 1); sy = np.clip((py + (yy - py) * 0.7).astype(int), 0, cv.shape[0] - 1)
        mag = cv[sy, sx] * 1.05 + 0.04
        cv[y0:y1, x0:x1] = cv[y0:y1, x0:x1] * (1 - m[..., None]) + mag * m[..., None]
    ring(cv, px, py, R, R, C('#d8dde4'), 1.0, cam.s(9))
    hx, hy = px + R * 0.72, py + R * 0.72
    tube(cv, [(hx, hy), (hx + cam.s(70), hy + cam.s(70))], cam.s(11), C('#3a2a22'), spec=0.5)
    glow_dot(cv, px - R * 0.45, py - R * 0.45, R * 0.12, C('#ffffff'), 0.6)
    dots = '.' * (1 + int(t * 3) % 3)
    label(cv, '연구 중' + dots, *cam.p(0, 205), size=34, box=(0.2, 0.3, 0.45))
    bloom(cv, 0.8, 9, 0.45); finish(cv, c.rng)


def end(c):
    """끝: 쭈글쭈글 손가락 캐릭터가 거품 목욕하며 통통 — 위 2/3."""
    cv = c.cv; u = c.u; t = c.t; T = c.T
    bg(cv, '#1a3a5a', '#08121e', glow='#ffb070', glow_xy=(0.5, 0.3), glow_r=0.7)
    bokeh(cv, 81, 10, T, C('#ffe0b0'), 0.1)
    cam = cam_push(cv, u, 1.0, 1.08, cx=(0, 0), cy=(0, -5))
    hop = abs(math.sin(t * 4.2)); sq = 1 + 0.08 * (1 - hop) - 0.05 * hop
    base_y = 80; top_y = -195 - 30 * hop
    w = 72 / math.sqrt(sq)
    # 몸통(손가락)
    finger(cv, cam, (0, base_y + 120), (0, top_y * sq), w, t, 1.0, 'pad', 1.0, r_tip=w * 0.95, seed=21, creases=True)
    # 얼굴
    fx, fy = cam.p(0, top_y * sq + 120)
    blink = 1.0 if (t % 1.6) > 0.12 else 0.15
    for s in (-1, 1):
        ex, ey = fx + s * cam.s(26), fy - cam.s(8)
        ell(cv, ex, ey, cam.s(13), cam.s(15) * blink, C('#ffffff'), 1, 0, 0.6, 0.2, 0.0)
        if blink > 0.5:
            ell(cv, ex + cam.s(2), ey + cam.s(3), cam.s(7.5), cam.s(9), C('#20140f'), 1, 0, 0.9, 0.2, 0.0)
            glow_dot(cv, ex - cam.s(1), ey - cam.s(2), cam.s(2), C('#ffffff'), 1.0)
        ell(cv, fx + s * cam.s(42), fy + cam.s(16), cam.s(12), cam.s(7), C('#ff7a80'), 0.55, 0, 0.1, 0.0, 0.0)
    im = Image.fromarray((np.clip(cv, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    mw = cam.s(18)
    d.chord([fx - mw, fy + cam.s(4), fx + mw, fy + cam.s(4) + mw * 1.3], 0, 180, fill=(120, 30, 40))
    d.ellipse([fx - mw * 0.5, fy + cam.s(4) + mw * 0.55, fx + mw * 0.5, fy + cam.s(4) + mw * 1.25], fill=(235, 100, 110))
    cv[:] = np.asarray(im).astype(np.float32) / 255
    # 거품 물(아래)
    wl = cam.p(0, 150)[1]
    water_surface(cv, wl, T, a=0.55, amp=5)
    R = np.random.default_rng(12)
    for i in range(22):
        x = R.uniform(-330, 330); y = 150 + R.uniform(-12, 8); r = R.uniform(14, 30)
        sphere(cv, *cam.p(x + 4 * math.sin(T * 2 + i), y + 3 * math.sin(T * 3 + i)), cam.s(r), C('#f4f9ff'), 0.92, 0.7, 0.6, None, 0.3)
    for i in range(10):   # 떠오르는 비눗방울
        ph = (R.uniform(0, 1) + t * 0.35) % 1.0
        x = R.uniform(-300, 300) + 20 * math.sin(t * 2 + i); y = 140 - ph * 380
        ring(cv, *cam.p(x, y), cam.s(10 + 6 * (i % 3)), cam.s(10 + 6 * (i % 3)), C('#d8f0ff'), 0.6 * (1 - ph), 2)
        glow_dot(cv, *cam.p(x - 4, y - 4), cam.s(2), C('#ffffff'), 0.6 * (1 - ph))
    for k in range(5):
        a = t * 1.8 + k * 1.256; sparkle(cv, *cam.p(math.cos(a) * 170, -60 + math.sin(a) * 120), 11, C('#fff4c0'), 0.8 * (0.6 + 0.4 * math.sin(t * 6 + k)))
    bloom(cv, 0.8, 10, 0.5); finish(cv, c.rng)



def wrinkle_relief(a, l, seed, w=0.075):
    """쭈글 주름 무늬: 손가락 길이 방향으로 길쭉하게 구불거리는 골(미로 모양). a,l = 손끝 반지름 단위 좌표.
    반환: g(골 깊이 0..1), pa, pl(법선 기울기, 길이·옆 방향)."""
    Rg = np.random.default_rng(seed)
    F = np.zeros_like(a); Fa = np.zeros_like(a); Fl = np.zeros_like(a)
    for i in range(7):
        kl = Rg.uniform(8.0, 13.0) * (1 if Rg.random() < 0.5 else -1)
        ka = Rg.uniform(1.5, 4.0) * (1 if Rg.random() < 0.5 else -1)
        ph = Rg.uniform(0, 6.28); amp = Rg.uniform(0.5, 1.0)
        arg = kl * l + ka * a + ph; cs = np.cos(arg)
        F += amp * np.sin(arg); Fl += amp * kl * cs; Fa += amp * ka * cs
    gr = np.sqrt(Fl * Fl + Fa * Fa) + 1e-3
    sd = F / gr; dist = np.abs(sd)
    g = np.exp(-(dist / w) ** 2)
    wb = w * 2.6
    k = np.exp(-(dist / wb) ** 2) * (dist / wb) * np.sign(sd) * 1.7
    return g, -k * Fa / gr, -k * Fl / gr


def palm(cv, cam, cx, cy, sc, ang, mirror, view, a=1.0, xray=0.0, tint=None, wrist=260):
    """손바닥/손등: 둥근 사다리꼴 + 엄지 두덩, 손목까지."""
    Cx, Cy = cam.p(cx, cy); z = cam.z * sc; c, s = math.cos(ang), math.sin(ang)
    R = (wrist + 130) * z
    b = _box(cv, Cx - R, Cy - R, Cx + R, Cy + R)
    if not b: return
    x0, y0, x1, y1 = b; yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dx, dy = xx - Cx, yy - Cy
    lx = (c * dx + s * dy) / z * mirror; ly = (-s * dx + c * dy) / z
    hw = np.where(ly < 55, 101 - 9 * np.clip((ly + 110) / 165, 0, 1), 92 - 28 * np.clip((ly - 55) / 95, 0, 1) ** 0.8)
    hw = hw + np.where(lx > 0, 16 * np.exp(-((ly - 35) / 55) ** 2), 6 * np.exp(-((ly - 40) / 60) ** 2))
    ytop = -104 + 9 * (lx / 100) ** 2
    dside = hw - np.abs(lx); dtop = ly - ytop; dbot = wrist - ly
    rc = 34.0
    dd = rc - np.hypot(np.maximum(rc - dside, 0), np.maximum(rc - dtop, 0))
    m = np.clip(dd * 0.9 * z, 0, 1) * np.clip(dbot * 0.2, 0, 1)
    if not m.any(): return
    q = np.clip(np.minimum(dside, dd + 14) / 48, 0, 1); qt = np.clip(np.minimum(dtop, dd + 14) / 34, 0, 1)
    nlx = np.sign(lx) * (1 - q) ** 1.6 * 0.95; nly = -(1 - qt) ** 1.6 * 0.95
    if view == 'pad':   # 손바닥 가운데 오목, 두덩 볼록
        bump = 0.25 * np.exp(-(((lx - 62) / 38) ** 2 + ((ly - 40) / 55) ** 2)) + 0.18 * np.exp(-(((lx + 65) / 35) ** 2 + ((ly - 45) / 60) ** 2))
        nlx += -0.18 * (lx / 90) * np.exp(-((ly + 10) / 60) ** 2) + bump * np.sign(lx) * 0.4
    nsx = (c * nlx * mirror - s * nly); nsy = (s * nlx * mirror + c * nly)
    dz = np.sqrt(np.clip(1 - nsx ** 2 - nsy ** 2, 0.02, 1))
    n = np.stack([nsx, nsy, dz], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    col = SKIN * 0.98
    if tint is not None: col = col * (1 - tint[1]) + np.asarray(tint[0], np.float32) * tint[1]
    cc = shade(n, col, 0.3, 20, 0.36, 0.45, RIM, 0.4)
    if view == 'pad':
        # 손금(감정선·생명선) + 손가락 뿌리 쪽 주름
        h1 = np.exp(-((ly - (-50 + 0.0035 * (lx + 20) ** 2 - 0.18 * lx)) / 2.2) ** 2) * (lx < 70) * (lx > -95)
        h2 = np.exp(-((lx - (55 - 0.006 * (ly - 30) ** 2 + 0.25 * (ly + 20))) / 2.2) ** 2) * (ly > -40) * (ly < 120)
        cc *= (1 - 0.22 * np.clip(h1 + h2, 0, 1))[..., None]
    else:
        # 손등 뼈마디 볼록 + 힘줄 결
        for fx in (-72, -25, 23, 70):
            kb = np.exp(-(((lx - fx) / 16) ** 2 + ((ly + 92) / 14) ** 2)); cc += (kb * 0.12)[..., None]
            tn = np.exp(-((lx - fx * (0.6 + 0.4 * np.clip((-ly + 40) / 130, 0, 1))) / 4) ** 2) * (ly > -85) * (ly < 60)
            cc += (tn * 0.04)[..., None]
    if xray > 0:
        cc = cc * (1 - xray) + (np.array([0.32, 0.55, 0.8], np.float32) * (0.35 + 0.65 * (1 - dz))[..., None] + np.array([0.06, 0.1, 0.18], np.float32)) * xray
    mm = (m * a)[..., None]; cv[y0:y1, x0:x1] = cv[y0:y1, x0:x1] * (1 - mm) + cc * mm

SHOTS = {'bath_hand': bath_hand, 'water_soak': water_soak, 'nerve_hand': nerve_hand, 'signal_travel': signal_travel,
         'vessel_narrow': vessel_narrow, 'skin_fold': skin_fold, 'nerve_cut': nerve_cut, 'smooth_finger': smooth_finger,
         'question': question, 'marble_test': marble_test, 'marble_move': marble_move, 'tire_tread': tire_tread,
         'research_page': research_page, 'end': end}
