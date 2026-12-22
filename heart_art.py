"""해부도처럼 보이는 도트 심장(앞에서 본 단면). 135x240 좌표.
화면 왼쪽 = 몸의 오른쪽(우심방·우심실), 화면 오른쪽 = 몸의 왼쪽(좌심방·좌심실).
draw(img, a, v, av, sl, t): a=심방 수축(0~1), v=심실 수축(0~1), av/sl=방실판막·반월판 열림."""
import numpy as np, math

W, H = 135, 240
YY, XX = np.mgrid[0:H, 0:W].astype(float)
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
THR = np.tile(BAYER, (H // 4 + 1, W // 4 + 1))[:H, :W]
def c(h): return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)

MUSCLE = np.array([c('3a0a14'), c('6a1424'), c('9a2434'), c('c4404a'), c('e2706a'), c('f6a894')])
FAT = np.array([c('6a5020'), c('a88a3a'), c('d8bc62'), c('f2df98')])
ART = np.array([c('4a0610'), c('8a0e1c'), c('c8202c'), c('f04a48'), c('ff9a88')])   # 빨간 관(산소 많은 피)
VEIN = np.array([c('0c1438'), c('1a2c78'), c('2c4ab8'), c('4c78e0'), c('9ab8ff')])  # 파란 관
CAV_R = np.array([c('3a0610'), c('6a0c18'), c('9c1824')])   # 방 속 빨간 피
CAV_B = np.array([c('0a1030'), c('162660'), c('22408e')])   # 방 속 파란 피
VALVE = np.array([c('8a7a68'), c('e8dcc4'), c('fff8e8')])
OUTL = c('16040a')
L = np.array([-0.55, -0.6, 0.58]); L /= np.linalg.norm(L)

def chaikin(pts, n=3):
    p = np.array(pts, float)
    for _ in range(n):
        q = np.roll(p, -1, 0)
        p = np.stack([0.75 * p + 0.25 * q, 0.25 * p + 0.75 * q], 1).reshape(-1, 2)
    return p

def chaikin_open(pts, n=3):
    p = np.array(pts, float)
    for _ in range(n):
        q = [p[0]]
        for a, b in zip(p[:-1], p[1:]): q += [0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b]
        q.append(p[-1]); p = np.array(q)
    return p

def poly_mask(p):
    """닫힌 다각형 안쪽(짝홀 규칙)."""
    m = np.zeros((H, W), bool); x = XX + 0.5; y = YY + 0.5
    q = np.roll(p, -1, 0)
    for (x0, y0), (x1, y1) in zip(p, q):
        cond = ((y0 > y) != (y1 > y))
        xi = x0 + (y - y0) * (x1 - x0) / (y1 - y0 + 1e-9)
        m ^= cond & (x < xi)
    return m

def seg_dist(pts):
    """선(점 목록)까지 거리와, 가장 가까운 선 위 위치(0~1)."""
    d = np.full((H, W), 1e9); u = np.zeros((H, W))
    total = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])); acc = 0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        dx, dy = x1 - x0, y1 - y0; ln2 = dx * dx + dy * dy + 1e-9; ln = math.sqrt(ln2)
        tt = np.clip(((XX + 0.5 - x0) * dx + (YY + 0.5 - y0) * dy) / ln2, 0, 1)
        dd = np.hypot(XX + 0.5 - (x0 + tt * dx), YY + 0.5 - (y0 + tt * dy))
        better = dd < d; d[better] = dd[better]; u[better] = (acc + tt[better] * ln) / total; acc += ln
    return d, u

def ell(cx, cy, rx, ry, ang=0.0):
    ca, sa = math.cos(ang), math.sin(ang)
    x = XX + 0.5 - cx; y = YY + 0.5 - cy
    xr = x * ca + y * sa; yr = -x * sa + y * ca
    return (xr / rx) ** 2 + (yr / ry) ** 2

def shade_ramp(img, m, nz_like, ramp, tex=None, gain=1.0):
    v = np.clip(nz_like * gain + (THR - 0.5) * 0.35 + (0 if tex is None else tex), 0, 0.999)
    idx = (v * len(ramp)).astype(int)
    img[m] = ramp[idx[m]]

def tube(img, pts, r, ramp, depth_mask=None):
    """빛 받은 원통처럼 보이는 관. 반환: 관 마스크."""
    d, u = seg_dist(pts)
    m = d < r
    if depth_mask is not None: m &= ~depth_mask
    # 원통 단면 법선 근사: 중심에서 거리 비율로, 왼쪽 위 빛
    k = np.clip(d / r, 0, 1)
    nz = np.sqrt(np.clip(1 - k * k, 0, 1))
    # 관 방향과 상관없이 왼쪽 위가 밝게 보이도록 화면 기준 보정
    gx = np.gradient(d, axis=1); gy = np.gradient(d, axis=0)
    lam = np.clip(nz * L[2] + k * (-gx * L[0] - gy * L[1]) * 0.9, 0, 1)
    v = 0.15 + 0.85 * lam
    shade_ramp(img, m, v, ramp)
    edge = m & (k > 0.82); img[edge] = img[edge] * 0.55
    return m

def heart_outline(s):
    base = [(26, 112), (38, 104), (54, 106), (68, 110), (84, 106), (100, 108), (110, 118), (114, 134),
            (112, 152), (106, 170), (98, 186), (90, 202), (82, 198), (66, 184), (48, 170), (34, 156), (26, 140), (24, 124)]
    cx, cy = 68, 152
    p = chaikin([(cx + (x - cx) * s, cy + (y - cy) * s) for x, y in base], 3)
    return p

# 피 흐름 경로(점 목록) — 관문 번호: 0 늘, 1 방실판막, 2 심실 안, 3 반월판, 4 나가는 관
PATH_B = [[(34, 64), (34, 104), (38, 118)], [(38, 118), (44, 136)], [(44, 136), (46, 160), (54, 164), (58, 140), (58, 124)], [(58, 124), (58, 114)], [(58, 114), (56, 100), (46, 92), (2, 92)]]
PATH_R = [[(134, 120), (116, 116), (100, 116), (94, 120)], [(94, 120), (90, 132)], [(90, 132), (88, 168), (84, 184), (76, 160), (73, 124)], [(73, 124), (73, 116)], [(73, 116), (73, 88), (86, 76), (100, 80), (106, 96)]]

def draw(img, a, v, av, sl, t):
    s = 1.0 - 0.035 * v + 0.012 * a
    # 1) 뒤쪽 관: 대정맥(위·아래), 대동맥 내려가는 부분, 폐정맥
    svc = tube(img, [(34, 64), (34, 112)], 7.5, VEIN)           # 위대정맥
    tube(img, [(33, 188), (36, 160)], 6.5, VEIN)                # 아래대정맥
    tube(img, [(104, 92), (106, 112)], 6.5, ART)                # 내려가는 대동맥(심장 뒤로)
    pv = tube(img, [(134, 112), (112, 116)], 4.0, ART) | tube(img, [(134, 126), (114, 128)], 4.0, ART)  # 폐정맥
    # 2) 심장 몸통
    out = heart_outline(s); body = poly_mask(out)
    # 몸통 입체: 안쪽 거리(침식)로 둥근 볼록면
    depth = np.zeros((H, W)); m = body.copy()
    for i in range(14):
        depth += m; m = m & np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1)
    dn = depth / 14
    nz = np.sqrt(np.clip(dn * (2 - dn), 0, 1))
    gx = np.gradient(depth, axis=1); gy = np.gradient(depth, axis=0)
    nx, ny = -gx, -gy
    lam = np.clip(nz * L[2] + (nx * L[0] + ny * L[1]) * 0.35, 0, 1)
    fib = 0.06 * np.sin((XX * 0.9 + YY * 0.45) + np.sin(YY * 0.3) * 2)    # 근육결
    shade_ramp(img, body, 0.1 + 0.9 * lam, MUSCLE, tex=fib)
    # 관상 홈의 지방 띠 + 관상동맥(표면)
    groove, gu = seg_dist(chaikin_open([(28, 130), (50, 128), (70, 132), (96, 128), (112, 138)], 2))
    fat = body & (groove < 1.2 + 1.0 * np.sin(gu * 23) ** 2)
    shade_ramp(img, fat, 0.2 + 0.8 * lam, FAT)
    cor, cu = seg_dist(chaikin_open([(70, 132), (74, 150), (80, 172), (86, 194)], 2))
    img[body & (cor < 1.2)] = ART[3]; img[body & (cor >= 1.2) & (cor < 1.8)] = ART[1]
    cor2, _ = seg_dist(chaikin_open([(34, 132), (32, 146), (40, 160)], 2))
    img[body & (cor2 < 1.0)] = ART[2]
    # 3) 단면 창(잘라서 속을 보여 줌): 네 개의 방
    ra = ell(39, 121, 10 - 3 * a, 10 - 3 * a) < 1
    la = ell(93, 120, 10 - 3 * a, 8 - 2 * a) < 1
    rv = (ell(50, 152, 12 - 4 * v, 17 - 5 * v, -0.25) < 1) & body
    lv = (ell(82, 158, 9 - 4 * v, 22 - 7 * v, -0.38) < 1) & body
    rim = np.zeros((H, W), bool)
    for m_ in (ra, la, rv, lv):
        g = m_ | np.roll(m_, 1, 0) | np.roll(m_, -1, 0) | np.roll(m_, 1, 1) | np.roll(m_, -1, 1)
        rim |= g & ~m_
    img[rim & body] = MUSCLE[1]
    for m_, ramp in ((ra, CAV_B), (rv, CAV_B), (la, CAV_R), (lv, CAV_R)):
        # 방 안쪽은 위가 어둡고 아래가 밝게(움푹 들어간 공간)
        e = np.clip((YY - YY[m_].min()) / max(1, np.ptp(YY[m_])), 0, 1) if m_.any() else YY * 0
        shade_ramp(img, m_, 0.25 + 0.6 * e, ramp)
    # 근육 기둥(유두근) 몇 개 + 힘줄
    for (x0, y0, x1, y1) in ((47, 162, 44, 136), (54, 166, 54, 136), (86, 176, 90, 134), (80, 172, 84, 134)):
        if av:
            img[int(y0 - 3):int(y0), int(x0)] = MUSCLE[3]
        dline, _ = seg_dist([(x0, y0 - 3), (x1, y1)])
        img[(dline < 0.5) & (rv | lv)] = VALVE[0]
    # 4) 판막: 방실판막(삼첨판·승모판), 반월판
    def valve_flap(cx, cy, half, open_, ramp=VALVE):
        if open_:
            for sx in (-1, 1):
                dl, _ = seg_dist([(cx + sx * half, cy), (cx + sx * (half - 1), cy + 7)])
                img[dl < 0.9] = ramp[1]
        else:
            dl, _ = seg_dist([(cx - half, cy), (cx, cy + 2), (cx + half, cy)])
            img[dl < 0.9] = ramp[2]
    # 방과 방 사이 통로(열렸을 때만 피가 지나는 길)
    if av:
        img[(np.abs(XX - 44) < 5) & (YY > 128) & (YY < 137) & body] = CAV_B[1]
        img[(np.abs(XX - 91) < 5) & (YY > 125) & (YY < 136) & body] = CAV_R[1]
    valve_flap(44, 132, 6, av); valve_flap(91, 129, 6, av)
    # 5) 앞쪽 관: 폐동맥(파랑)과 대동맥 활(빨강) + 머리·팔로 가는 가지
    tube(img, [(84, 84), (82, 68)], 3.2, ART); tube(img, [(93, 82), (94, 66)], 3.0, ART); tube(img, [(100, 86), (104, 70)], 3.0, ART)
    aorta = tube(img, chaikin_open([(73, 128), (73, 96), (78, 82), (92, 78), (102, 84), (106, 96)], 3).tolist(), 7.0, ART)
    tube(img, [(56, 96), (79, 100)], 3.5, VEIN)   # 몸 왼쪽 폐로 가는 가지(대동맥 밑으로)
    pul = tube(img, chaikin_open([(58, 130), (58, 106), (54, 96), (44, 92), (4, 92)], 3).tolist(), 5.0, VEIN)
    # 반월판(관 뿌리)
    for (cx, cy) in ((58, 120), (73, 120)):
        if sl:
            img[cy - 4:cy + 1, cx - 4] = VALVE[1]; img[cy - 4:cy + 1, cx + 4] = VALVE[1]
        else:
            dl, _ = seg_dist([(cx - 5, cy), (cx, cy - 2), (cx + 5, cy)]); img[dl < 0.8] = VALVE[2]
    # 6) 전체 외곽선
    allm = body | aorta | pul
    edge = allm & ~(np.roll(allm, 1, 0) & np.roll(allm, -1, 0) & np.roll(allm, 1, 1) & np.roll(allm, -1, 1))
    img[edge & body] = OUTL
    # 반짝이는 하이라이트(젖은 근육 느낌)
    spec = body & (lam > 0.93) & (THR < 0.5)
    img[spec] = MUSCLE[5]
    return {'ra': ra, 'la': la, 'rv': rv, 'lv': lv, 'body': body, 'aorta': aorta, 'pul': pul, 'vessels': aorta | pul | svc | pv}
