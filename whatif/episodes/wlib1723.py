"""만약에 #17~#23 공용 그림 도구 (이 작업자 전용 — whatif_core는 건드리지 않음).
구(지구·화성·농구공) 렌더러, 마른 바다 지도, 화성 지도, 블랙홀, 온도계, 계기판, 시계, 산, 저울, 번개 병, 대권 호, 글자 폭 검사."""
import math, numpy as np
from PIL import ImageFont
from whatif_core import *
import render_whatif as rw

TXW, TXH = rw.TXW, rw.TXH
LAND, DESERT, ICE = rw.LAND, rw.DESERT, rw.ICE
UNI = rw.UNI

# ---------- 글자 폭 검사 ----------
def text_w(s, scale=1):
    w = UNI.getlength(s)
    return w if scale == 1 else (w + 4) * scale

class _D(dict):
    def __missing__(self, k): return '88,888'

def check_tx(TX, TXS, limit=264):
    """TXS: {키: 크기}. 기본 1, h1/h2/next 는 2. 넘치면 목록 반환({x} 자리는 88,888로 재봄)."""
    bad = []
    for L, d in TX.items():
        for k, s in d.items():
            if not isinstance(s, str) or not s: continue
            sc = TXS.get(k, 2 if k in ('h1', 'h2', 'next') else 1)
            w = text_w(s.format_map(_D()), sc)
            if w > limit: bad.append((L, k, s, round(w)))
    return bad

# ---------- 구 렌더러 ----------
def sphere(img, cx, cy, R, rot, texfn, light=(-0.55, -0.35, 0.76), rim=None, halo=None, ambient=0.18, tiltdeg=0.0, night=None):
    """정사영 구. texfn(lat, lon, v, X, Y) -> (n,3) 색. v = 명암 단계 0~4."""
    x0, x1 = max(0, int(cx - R - 2)), min(W, int(cx + R + 3)); y0, y1 = max(0, int(cy - R - 2)), min(H, int(cy + R + 3))
    if x0 >= x1 or y0 >= y1: return
    X = (XX[y0:y1, x0:x1] + 0.5 - cx) / R; Y = (YY[y0:y1, x0:x1] + 0.5 - cy) / R
    rr = X * X + Y * Y; m = rr <= 1
    Z = np.sqrt(np.clip(1 - rr, 0, 1))
    if tiltdeg:
        a = math.radians(tiltdeg); Xr = X * math.cos(a) + Y * math.sin(a); Yr = -X * math.sin(a) + Y * math.cos(a)
    else:
        Xr, Yr = X, Y
    lat = np.degrees(np.arcsin(np.clip(-Yr, -1, 1)))
    lon = (np.degrees(np.arctan2(Xr, Z)) + rot + 540) % 360 - 180
    Lv = np.array(light, float); Lv = Lv / np.linalg.norm(Lv)
    shade = np.clip(X * Lv[0] + Y * Lv[1] + Z * Lv[2], 0, 1)
    v = np.clip((ambient + 0.9 * shade ** 0.8) * 4 + THR[y0:y1, x0:x1] - 0.5, 0, 4).astype(int)
    col = texfn(lat[m], lon[m], v[m], X[m], Y[m])
    sub = img[y0:y1, x0:x1]
    if night is not None:   # 밤쪽을 확 어둡게 + 경계 1줄
        sh = shade[m]; nm = sh < night
        col[nm] = col[nm] * 0.26 + c('02040c') * 0.3
        tm = (sh >= night) & (sh < night + 0.07); col[tm] = col[tm] * 0.6
    if rim is not None:
        rm = (rr > (1 - 2.2 / R) ** 2)[m]
        col[rm] = col[rm] * 0.6 + np.array(rim, float) * 0.4
    sub[m] = col
    if halo is not None:
        hm = (rr > 1) & (rr < (1 + 1.6 / R) ** 2)
        sub[hm] = sub[hm] * 0.5 + np.array(halo, float) * 0.5

def proj(lat, lon, rot, cx, cy, R):
    """위경도 -> 화면 (x, y, 보임)."""
    la, lo = math.radians(lat), math.radians(lon - rot)
    x = math.cos(la) * math.sin(lo); y = -math.sin(la); z = math.cos(la) * math.cos(lo)
    return cx + x * R, cy + y * R, z > 0

def gc_points(a, b, n=80):
    """대권 위 점(위경도)."""
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    p1 = np.array([math.cos(la1) * math.cos(lo1), math.cos(la1) * math.sin(lo1), math.sin(la1)])
    p2 = np.array([math.cos(la2) * math.cos(lo2), math.cos(la2) * math.sin(lo2), math.sin(la2)])
    om = math.acos(max(-1, min(1, p1 @ p2))); out = []
    for i in range(n + 1):
        f = i / n; p = (math.sin((1 - f) * om) * p1 + math.sin(f * om) * p2) / math.sin(om)
        out.append((math.degrees(math.asin(p[2])), math.degrees(math.atan2(p[1], p[0]))))
    return out

def haversine(a, b, R=6371.0):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))

# ---------- 지구 무늬 ----------
def _tidx(lat, lon):
    ty = np.clip(((90 - lat) * 2).astype(int), 0, TXH - 1); tx = np.clip(((lon + 180) * 2).astype(int), 0, TXW - 1)
    return ty, tx

# 바다 깊이: 땅·해령에서 떨어진 정도(8방향 거리, 위도 보정) -> 흐리게
from PIL import Image as _Im, ImageDraw as _ID, ImageFilter as _IF
_coslat = np.cos(np.radians(90 - (np.arange(TXH) + 0.5) / 2))[:, None]
def _dist(src):
    d = np.where(src, 0.0, 999.0)
    sx = np.maximum(0.15, _coslat)
    for it in range(140):
        cand = [np.roll(d, 1, 1) + sx, np.roll(d, -1, 1) + sx, np.vstack([d[:1], d[:-1]]) + 1, np.vstack([d[1:], d[-1:]]) + 1,
                np.vstack([np.roll(d, 1, 1)[:1], np.roll(d, 1, 1)[:-1]]) + np.hypot(sx, 1), np.vstack([np.roll(d, -1, 1)[1:], np.roll(d, -1, 1)[-1:]]) + np.hypot(sx, 1),
                np.vstack([np.roll(d, -1, 1)[:1], np.roll(d, -1, 1)[:-1]]) + np.hypot(sx, 1), np.vstack([np.roll(d, 1, 1)[1:], np.roll(d, 1, 1)[-1:]]) + np.hypot(sx, 1)]
        nd = np.minimum(d, np.minimum.reduce(cand))
        if np.abs(nd - d).max() < 1e-6: break
        d = nd
    return d
RIDGES = [[(-18, 66), (-28, 57), (-33, 52), (-29, 45), (-36, 37), (-44, 28), (-46, 18), (-42, 10), (-30, 2), (-18, -3), (-13, -12), (-13, -25), (-15, -36), (-15, -46), (-5, -53), (10, -54)],
          [(10, -54), (30, -45), (50, -36), (69, -26)], [(69, -26), (67, -12), (66, 0), (60, 10), (51, 13)],
          [(69, -26), (88, -40), (110, -49), (140, -51), (160, -61), (180, -63)], [(-180, -63), (-150, -63), (-118, -55), (-111, -36), (-106, -20), (-103, -5), (-104, 10), (-108, 21)]]
_rm = _Im.new('L', (TXW, TXH), 0); _rd = _ID.Draw(_rm)
for _ln in RIDGES: _rd.line([((lo + 180) * 2, (90 - la) * 2) for lo, la in _ln], fill=255, width=3)
RIDGE = (np.array(_rm) > 0) & ~LAND
import os as _os
_CACHE = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '_wlib1723_depth.npy')
if _os.path.exists(_CACHE):
    _dep = np.load(_CACHE)
else:
    ODIST = _dist(LAND); RDIST = _dist(RIDGE)
    _DN = rw.vnoise(TXH, TXW, 4, 31)
    _dep = np.clip(ODIST / 18.0, 0, 1) ** 0.6 * (0.45 + 0.55 * np.clip(RDIST / 16.0, 0, 1)) * 0.9 + _DN * 0.1
    _dep = np.array(_Im.fromarray((np.clip(_dep, 0, 1) * 255).astype(np.uint8)).filter(_IF.GaussianBlur(2.5)), float) / 255
    np.save(_CACHE, _dep)
DEPTH = np.where(LAND, 0, _dep)
_LA = 90 - (np.arange(TXH) + 0.5) / 2; _LO = (np.arange(TXW) + 0.5) / 2 - 180
LAg, LOg = np.meshgrid(_LA, _LO, indexing='ij')
_mar = np.hypot(LAg - 16.5, (LOg - 138.0) * 0.96)
TRENCH = (~LAND) & (np.abs(_mar - 7.0) < 0.8) & (LOg > 140.5) & (LAg > 10) & (LAg < 24)      # 마리아나 해구(동쪽으로 볼록한 호)
TRENCH |= (~LAND) & (np.abs(LOg + 73.5 - (LAg + 25) * 0.04) < 0.8) & (LAg < -5) & (LAg > -45)   # 페루·칠레 해구
TRENCH |= (~LAND) & (np.abs(LOg - (144 + (LAg - 35) * 0.6)) < 0.8) & (LAg > 30) & (LAg < 48)  # 일본 해구
FLOODR = ramp('0c3a5a', '146a8a', '2a98b8', '5ac4dc', 'a8ecf4')
SEAB = ramp('2a1a12', '4a3020', '76502e', 'a47a48', 'd4ae72')
SHELF = ramp('3a3424', '6a5c3a', '9a8a58', 'c8b47a', 'ece0a8')

def earth_tex(water=1.0, ice=True, clouds_t=None, dull=0.0, dryfn=None, floodfn=None):
    """water: 1 = 지금 바다, 0 = 다 빠짐. 얕은 곳부터 마름. dryfn(lat,lon,dep)/floodfn(lat,lon) -> 불 배열(추가로 마르는 바다/잠기는 땅)."""
    def f(lat, lon, v, X, Y):
        ty, tx = _tidx(lat, lon)
        land = LAND[ty, tx]; des = DESERT[ty, tx]; ic = ICE[ty, tx] & ice
        col = OCEAN[v].copy()
        col[land] = LANDR[v[land]]
        dd = land & des; col[dd] = DES[v[dd]]
        ii = land & ic; col[ii] = ICER[v[ii]]
        dep = DEPTH[ty, tx]
        if water < 1.0 or dryfn is not None:
            dry = (~land) & (dep < 1.0 - water) if water < 1.0 else np.zeros_like(land)
            k = np.clip(v - (dep * 2.6 + 0.4).astype(int) + 1, 0, 4)
            sb = SEAB[k]; sh = SHELF[np.clip(v, 0, 4)]
            cc = np.where((dep < 0.12)[:, None], sh, sb)
            rg = RIDGE[ty, tx] & (dep > 0.3); cc[rg] = SHELF[np.clip(v[rg] + 1, 0, 4)] * 0.85
            tr = TRENCH[ty, tx]; cc[tr] = SEAB[0] * 0.6
            col[dry] = cc[dry]
            # 남은 물 가장자리 반짝
            edge = (~land) & (~dry) & (dep < 1.0 - water + 0.02) & (water < 1.0)
            col[edge] = col[edge] * 0.4 + c('bfe8ff') * 0.6
            if dryfn is not None:
                d2 = (~land) & dryfn(lat, lon, dep); col[d2] = cc[d2]
        if floodfn is not None:
            fl = land & floodfn(lat, lon); col[fl] = FLOODR[np.clip(v[fl], 0, 4)]
        if clouds_t is not None:
            cl = rw.CLOUD[ty, (tx + int(clouds_t * 6)) % TXW]
            cm = (cl > 0.8) & (cl + THR[0, 0] * 0 > 0.8)
            col[cm] = ICER[np.clip(v[cm], 0, 4)] * 0.85 + col[cm] * 0.15
        if dull: col = col * (1 - dull) + col.mean(1, keepdims=True) * dull
        return col
    return f

# ---------- 화성 무늬 ----------
_MN = rw.vnoise(TXH, TXW, 5, 77); _MN2 = rw.vnoise(TXH, TXW, 3, 78)
MARS_DARK = (_MN * 0.7 + _MN2 * 0.3) > 0.60
MARS_DARK &= ~((np.abs(LAg) > 62))
_vm = (np.abs(LAg + 8 + 2 * np.sin(np.radians(LOg * 6))) < 1.6) & (LOg > -95) & (LOg < -40)     # 마리네리스 협곡
_om = np.hypot(LAg - 18.6, (LOg + 134) * 0.95) < 5.5                                         # 올림푸스 산
_omc = np.hypot(LAg - 18.6, (LOg + 134) * 0.95) < 1.6
MARS_VM, MARS_OM, MARS_OMC = _vm, _om, _omc
MARSR = ramp('4a1c0e', '8a3418', 'c05a2a', 'e08a4c', 'f6bc84')
MARSD = ramp('2a120a', '4a2214', '6a3420', '8a4a2e', 'a86240')
def mars_tex(lat, lon, v, X, Y):
    ty, tx = _tidx(lat, lon)
    col = MARSR[v].copy()
    dk = MARS_DARK[ty, tx]; col[dk] = MARSD[v[dk]]
    vm = MARS_VM[ty, tx]; col[vm] = MARSD[np.clip(v[vm] - 1, 0, 4)]
    om = MARS_OM[ty, tx]; col[om] = MARSR[np.clip(v[om] + 1, 0, 4)]
    oc = MARS_OMC[ty, tx]; col[oc] = MARSD[np.clip(v[oc], 0, 4)]
    cap = np.abs(lat) > 80 + 2 * np.sin(np.radians(lon * 5)); col[cap] = ICER[np.clip(v[cap] + 1, 0, 4)]
    return col

def mars(img, cx, cy, R, rot, light=(-0.55, -0.35, 0.76)):
    sphere(img, cx, cy, R, rot, mars_tex, light, rim=c('f0a070'), halo=c('6a3020'))

# ---------- 농구공 ----------
BALLR = ramp('5a1e04', 'a8400c', 'e0661a', 'f48a34', 'ffb870')
def ball_tex(spin):
    def f(lat, lon, v, X, Y):
        la, lo = np.radians(lat), np.radians(lon + spin)
        x = np.cos(la) * np.sin(lo); y = np.sin(la); z = np.cos(la) * np.cos(lo)
        col = BALLR[v].copy()
        w = 0.05
        seam = (np.abs(x) < w) | (np.abs(y) < w) | (np.abs(np.abs(z) - 0.68) < w * 0.9)
        col[seam] = c('1a0a06')
        # 오돌토돌(작은 점)
        pb = ((XX.shape[0] * 0) + (np.floor((lat + 90) * 1.3) + np.floor((lon + spin) * 1.3)) % 4 == 0) & (v > 1) & ~seam
        col[pb] = col[pb] * 0.88
        return col
    return f
def basketball(img, cx, cy, R, spin=0.0, tilt=22.0):
    sphere(img, cx, cy, R, 0, ball_tex(spin), rim=c('ffd8a0'), tiltdeg=tilt)

def big_sun(img, cx, cy, R, t):
    """큰 태양(디더 없이 단색 고리 + 쌀알 무늬 + 꿈틀대는 가장자리)."""
    dx = XX + 0.5 - cx; dy = YY + 0.5 - cy
    r = np.hypot(dx, dy); a = np.arctan2(dy, dx)
    edge = R + 2.0 * np.sin(a * 9 + t * 5) + 1.2 * np.sin(a * 17 - t * 7)
    m = r < edge
    k = np.clip(((1 - r / R) * 5.2).astype(int), 0, 4)
    col = SUNR[k]
    gran = (np.sin(dx * 0.9 + t * 2) * np.sin(dy * 0.9 - t * 1.5) > 0.55) & (k < 4)
    col = np.where(gran[..., None], SUNR[np.clip(k + 1, 0, 4)], col)
    img[m] = col[m]
    cor = (~m) & (r < edge + R * 0.12); img[cor] = img[cor] * 0.4 + SUNR[1] * 0.6
    cor2 = (~m) & (r >= edge + R * 0.12) & (r < edge + R * 0.22); img[cor2] = img[cor2] * 0.7 + SUNR[0] * 0.3

# ---------- 블랙홀 ----------
def black_hole(img, cx, cy, r, t, tilt=0.28):
    # 강착원반(뒤쪽 위로 휘어 보이는 띠) + 광자 고리 + 검은 그림자
    for yy in range(int(-r * 3.2), int(r * 3.2) + 1):
        for xx in range(int(-r * 3.4), int(r * 3.4) + 1):
            x, y = cx + xx, cy + yy
            if not (0 <= x < W and 0 <= y < H): continue
            d = math.hypot(xx, yy)
            # 원반: 납작한 타원 고리
            ex = math.hypot(xx, yy / tilt)
            back = yy < 0
            disk = 1.6 * r < ex < 3.3 * r and (not back or d > r * 1.05)
            # 렌즈로 위로 휜 원반 뒷면(검은 구 위로 아치)
            arch = abs(d - 1.75 * r) < 0.9 and yy < 0
            if disk or arch:
                a = math.atan2(yy / tilt, xx)
                bright = 0.55 + 0.45 * math.cos(a) * -1   # 왼쪽(다가오는 쪽) 밝게
                swirl = 0.5 + 0.5 * math.sin(a * 6 - t * 5 + ex * 0.6)
                k = int(np.clip(bright * 3 + swirl * 1.4 + THR[y, x] * 0.8 - 0.6, 0, 4))
                put(img, x, y, HOT[k] if not arch else HOT[min(4, k + 1)])
    for yy in range(int(-r * 1.4), int(r * 1.4) + 1):
        for xx in range(int(-r * 1.4), int(r * 1.4) + 1):
            d = math.hypot(xx, yy)
            if d <= r: put(img, cx + xx, cy + yy, c('000000'))
            elif d <= r + 1.1:
                put(img, cx + xx, cy + yy, c('fff0c0') if (math.atan2(yy, xx) * 4 + t * 6) % 6.28 < 4.5 else c('ffb050'))
    # 원반 앞면(검은 구 앞을 지나감)
    for xx in range(int(-r * 3.3), int(r * 3.3) + 1):
        for yy in range(0, int(r * 3.3 * tilt) + 2):
            ex = math.hypot(xx, yy / tilt)
            if 1.6 * r < ex < 3.3 * r and abs(xx) < r * 1.4:
                x, y = cx + xx, cy + yy
                if 0 <= x < W and 0 <= y < H:
                    a = math.atan2(yy / tilt, xx); sw = 0.5 + 0.5 * math.sin(a * 6 - t * 5 + ex * 0.6)
                    put(img, x, y, HOT[int(np.clip(2 + sw * 1.6 + THR[y, x] * 0.6, 0, 4))])

# ---------- 작은 도구 ----------
def outline_rect(img, x0, y0, x1, y1, col):
    rect(img, x0, y0, x1, y0 + 1, col); rect(img, x0, y1 - 1, x1, y1, col)
    rect(img, x0, y0, x0 + 1, y1, col); rect(img, x1 - 1, y0, x1, y1, col)

def circle(img, cx, cy, r, col, step=2):
    n = max(12, int(r * 7))
    for i in range(n):
        a = i / n * 6.283; put(img, cx + r * math.cos(a), cy + r * math.sin(a), col)

def fdisc(img, cx, cy, r, col):
    x0, x1 = max(0, int(cx - r) - 1), min(W, int(cx + r) + 2); y0, y1 = max(0, int(cy - r) - 1), min(H, int(cy + r) + 2)
    if x0 >= x1 or y0 >= y1: return
    dx = np.arange(x0, x1)[None, :] - int(cx) if False else np.arange(x0, x1)[None, :] - cx
    dy = np.arange(y0, y1)[:, None] - cy
    # put()과 같은 칸 규칙(정수 오프셋)을 흉내: 중심 기준 정수 격자
    ix = np.floor(cx + np.round(dx - (cx - np.floor(cx)) * 0)); 
    m = (np.round(dx) ** 2 + np.round(dy) ** 2) <= r * r
    img[y0:y1, x0:x1][m] = col

def thermometer(img, x, ytop, h, frac, col=None, t=0.0):
    """세로 온도계. frac 0~1 = 액체 높이."""
    col = c('ff4a3a') if col is None else col
    rect(img, x - 4, ytop - 1, x + 5, ytop + h + 1, c('0a0614'))
    rect(img, x - 3, ytop, x + 4, ytop + h, c('d8e4f0')); rect(img, x - 2, ytop + 1, x + 3, ytop + h, c('f4f8ff'))
    fdisc(img, x + 0.5, ytop + h + 6, 8, c('0a0614')); fdisc(img, x + 0.5, ytop + h + 6, 7, c('d8e4f0')); fdisc(img, x + 0.5, ytop + h + 6, 5.5, col)
    lh = int(h * max(0, min(1, frac)))
    rect(img, x - 1, ytop + h - lh, x + 2, ytop + h + 3, col)
    rect(img, x, ytop + h - lh, x + 1, ytop + h + 3, np.minimum(255, col * 1.25))
    put(img, x - 1 + 0.5, ytop + h + 3, c('ffffff'))
    for k in range(0, h, 8): rect(img, x + 4, ytop + k, x + 7, ytop + k + 1, c('8a94b0'))

def gauge(img, cx, cy, r, frac, col=None):
    """반원 계기판. frac 0(왼쪽)~1(오른쪽)."""
    col = c('ff5a5a') if col is None else col
    fdisc(img, cx, cy, r + 2, c('0a0614')); fdisc(img, cx, cy, r + 1, c('5a6480')); fdisc(img, cx, cy, r - 1, c('e8ecf4'))
    for k in range(11):
        a = math.pi + k / 10 * math.pi
        for d in range(int(r * 0.78), int(r * 0.95)): put(img, cx + d * math.cos(a), cy + d * math.sin(a), c('2a2a40') if k % 5 else c('ff5a5a'))
    a = math.pi + max(0, min(1, frac)) * math.pi
    for d in range(0, int(r * 0.8)): put(img, cx + d * math.cos(a), cy + d * math.sin(a), col); put(img, cx + d * math.cos(a) + 0.6, cy + d * math.sin(a), col)
    fdisc(img, cx, cy, 2, c('2a2a40'))

def clockface(img, cx, cy, r, hours, col_hand=None, n_marks=12):
    col_hand = c('ff5a5a') if col_hand is None else col_hand
    fdisc(img, cx, cy, r + 2, c('0a0614')); fdisc(img, cx, cy, r + 1, c('ffd85a')); fdisc(img, cx, cy, r - 1, c('fff8e8'))
    for k in range(n_marks):
        a = k / n_marks * 6.283 - math.pi / 2
        for d in range(int(r * 0.8), int(r * 0.93)): put(img, cx + d * math.cos(a), cy + d * math.sin(a), c('2a2a40'))
    a = (hours % 12) / 12 * 6.283 - math.pi / 2
    for d in range(0, int(r * 0.55)): put(img, cx + d * math.cos(a), cy + d * math.sin(a), c('2a2a40'))
    a2 = (hours % 1) * 6.283 - math.pi / 2
    for d in range(0, int(r * 0.8)): put(img, cx + d * math.cos(a2), cy + d * math.sin(a2), col_hand)
    fdisc(img, cx, cy, 1.5, c('2a2a40'))

def mountain(img, cx, base, h, w, snow=True, col=None):
    """에베레스트 같은 뾰족 산(옆모습)."""
    col = ramp('2a2a38', '4a4a5a', '6a6a7a', '9a9aaa') if col is None else col
    for x in range(int(cx - w), int(cx + w) + 1):
        dx = (x - cx) / w
        top = base - h * max(0, 1 - abs(dx)) ** 1.15 * (1 + 0.06 * abs(dx) * math.sin(x * 0.9))
        for y in range(int(top), int(base)):
            k = 2 if dx < 0 else 1
            if abs(dx) < 0.08 and y < top + 6: k = 3
            cc = col[k]
            if snow and y < base - h * 0.62 + 4 * math.sin(x * 0.7): cc = c('f4f8ff') if dx < 0 else c('c8d4e8')
            put(img, x, y, cc)
        put(img, x, top, c('0a0614'))

def bolt(img, x, y, s, col=None, t=0.0):
    col = c('fff4a0') if col is None else col
    pts = [(0, 0), (-4, 9), (-1, 9), (-5, 19), (5, 6), (1, 6), (4, 0)]
    # 채운 번개(스캔라인)
    poly = [(x + px * s, y + py * s) for px, py in pts]
    ys = [p[1] for p in poly]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for i in range(len(poly)):
            (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % len(poly)]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                xs.append(x1 + (yy - y1) / (y2 - y1) * (x2 - x1))
        xs.sort()
        for a, b in zip(xs[::2], xs[1::2]):
            for xx in range(int(a), int(b) + 1): put(img, xx, yy, col)
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % len(poly)]
        n = int(max(abs(x2 - x1), abs(y2 - y1))) + 1
        for k in range(n):
            put(img, x1 + (x2 - x1) * k / n, y1 + (y2 - y1) * k / n, c('c08a10'))

def bottle(img, cx, cy, t):
    """유리병 + 안에서 번쩍이는 번개."""
    for yy in range(-26, 30):
        hw = 15 if yy > -6 else (15 - (-6 - yy) * 1.1 if yy > -14 else 6)
        hw = max(5, hw)
        for xx in range(int(-hw), int(hw) + 1):
            edge = abs(abs(xx) - hw) < 1 or yy == 29
            put(img, cx + xx, cy + yy, c('a8e8ff') if edge else (c('1a3858') if xx > -hw + 3 else c('4a7aa8')))
    rect(img, cx - 7, cy - 32, cx + 8, cy - 25, c('9a6a3a')); rect(img, cx - 7, cy - 32, cx + 8, cy - 31, c('c89a5a'))
    if int(t * 6) % 3 != 0:
        bolt(img, cx + 1, cy - 8, 1.6)
        for k in range(10):
            a = k / 10 * 6.28 + t * 4; put(img, cx + 10 * math.cos(a) * 0.8, cy + 10 + 10 * math.sin(a), c('fff4a0'))
    for yy in range(-4, 22, 5): put(img, cx - 11, cy + yy, c('e8fbff'))

def stars_fade(img, t, alpha, seed=5, n=140, ymax=None):
    r = np.random.default_rng(seed); ymax = ymax or H
    for _ in range(n):
        x, y, b, ph = r.random() * W, r.random() * ymax, r.random(), r.random() * 6.28
        tw = (0.5 + 0.5 * math.sin(t * 3 + ph)) * b * alpha
        if tw > 0.45: put(img, x, y, c('ffffff'))
        elif tw > 0.2: put(img, x, y, c('8a8ac8'))

def sky_grad(img, top, bot, y0=0, y1=None):
    y1 = H if y1 is None else y1
    for y in range(y0, y1):
        u = (y - y0) / max(1, y1 - y0 - 1)
        img[y] = np.array(top, float) * (1 - u) + np.array(bot, float) * u

def bands_sky(img, cols, y0, y1):
    """단색 띠 하늘(디더 없이) — 위에서 아래로 cols 순서."""
    n = len(cols)
    for y in range(y0, y1):
        k = min(n - 1, int((y - y0) / max(1, (y1 - y0)) * n))
        img[y] = cols[k]

def suit_person(img, x, y, rot=0.0, s=2, t=0.0, limbs=0.0):
    """우주복 입은 사람(흰 옷, 헬멧 창). y = 발끝, rot = 회전."""
    parts = []
    for dy in range(-9, -6):
        for dx in range(-1, 2): parts.append((dx, dy, c('f0f4fa')))
    parts += [(0, -8, c('3a6ab8')), (1, -8, c('6aa0e8'))]
    for dy in range(-6, -2):
        for dx in range(-1, 2): parts.append((dx, dy, c('e0e6f0') if dx < 1 else c('b8c0d0')))
    sp = int(round(limbs * 2))
    parts += [(-2 - sp, -6 + (sp > 0), c('d0d8e4')), (2 + sp, -6 + (sp > 0), c('d0d8e4')), (-3 - sp, -7 + 2 * (sp > 0), c('d0d8e4')), (3 + sp, -7 + 2 * (sp > 0), c('d0d8e4'))]
    parts += [(-1 - (sp > 0), -2, c('c0c8d4')), (1 + (sp > 0), -2, c('c0c8d4')), (-1 - sp, -1, c('8a94a8')), (1 + sp, -1, c('8a94a8'))]
    parts += [(0, -5, c('ff5a3a'))]
    cr, sr = math.cos(rot), math.sin(rot)
    for (dx, dy, col) in parts:
        px = x + (dx * cr - dy * sr) * s; py = y + (dx * sr + dy * cr) * s
        for a in range(s):
            for b in range(s): put(img, px + a, py + b, col)

def motes(img, t, n=40, x0=0, y0=0, x1=None, y1=None, col=None, vx=6.0, vy=-3.0, seed=11, size=1):
    """천천히 떠다니는 먼지·입자(정지 화면 막기)."""
    x1 = W if x1 is None else x1; y1 = H if y1 is None else y1
    col = c('e8e0d0') if col is None else col
    r = np.random.default_rng(seed)
    for k in range(n):
        bx, by, sp, ph = r.random(), r.random(), 0.6 + r.random(), r.random() * 6.28
        x = x0 + (bx * (x1 - x0) + t * vx * sp + 3 * math.sin(t * 1.3 + ph)) % (x1 - x0)
        y = y0 + (by * (y1 - y0) + t * vy * sp + 2 * math.sin(t * 1.7 + ph)) % (y1 - y0)
        a = 0.5 + 0.5 * math.sin(t * 4 + ph)
        for dx in range(size):
            for dy in range(size):
                xi, yi = int(x) + dx, int(y) + dy
                if 0 <= xi < W and 0 <= yi < H: img[yi, xi] = img[yi, xi] * (1 - a) + col * a

def clouds_band(img, t, y0, y1, speed=6.0, col=None, seed=4):
    """하늘의 작은 구름(가로로 흐름)."""
    col = c('f4f8ff') if col is None else col
    r = np.random.default_rng(seed)
    for k in range(5):
        w, h = 18 + r.integers(0, 16), 4 + r.integers(0, 3)
        x = (r.random() * (W + 60) + t * speed * (0.7 + 0.3 * k / 5)) % (W + 60) - 40
        y = y0 + r.random() * max(1, (y1 - y0 - h))
        for yy in range(h):
            inset = abs(yy - h / 2) * 1.6
            rect(img, x + inset, y + yy, x + w - inset, y + yy + 1, col if yy < h - 1 else col * 0.85)
