"""정지 그림 자동 검사 (numpy + ffmpeg만).

민님 규칙: 영상에 정지 그림 금지 — 줌·팬만 한 정지 화면도 금지. 모든 장면은 그림 속 무언가가 실제로 움직여야 한다.
검사 방법(장면마다, 0.33초 떨어진 두 프레임씩):
  1. 블록 맞추기로 움직임 벡터를 구하고, 화면 전체 카메라 움직임(이동·확대·회전)을 맞춘다.
  2. 카메라 움직임을 빼고도 바뀐 곳(=그림 속이 진짜 움직인 곳)이 화면의 몇 %인지 잰다.
     가만히 있는 글자(자막·제목)는 카메라를 빼기 전에도 안 바뀌므로 움직임으로 안 셈.
  3. 1.5초 창에서 그 비율의 상위 25% 값이 기준(기본 0.35%)보다 작으면 '정지(줌·팬만)' 구간.
또 하드컷 사이 장면 길이를 재서 공장 기준(PROFILES)보다 짧으면 '전환이 빠름'으로 알림.

쓰기:  python3 stillcheck.py 영상.mp4 [--profile dot_principle|whatif|roblox|body_science] [--region 0.23:0.66] [--json 결과.json]
끝 코드: 0 통과, 1 문제 있음.
"""
import sys, os, json, math, subprocess, argparse
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from animator import PROFILES

AW, AH, AFPS = 360, 640, 15          # 분석 해상도·프레임(블록 맞추기는 절반 크기에서)
GAP = 5                              # 0.33초 떨어진 프레임끼리 비교
GAP2 = 15                            # 1초 떨어진 프레임도 비교(천천히 움직이는 것·박자에 맞춰 툭툭 움직이는 것)
BLK, R = 10, 8                       # 블록 크기, 찾는 범위(픽셀)
MIN_FRAC = 0.0010                    # 그림 속 움직임 최소 비율(창 중앙값, 깎기 뒤)
WIN = 1.5                            # 창 길이(초)
THR = 14.0                           # 밝기 차이 기준(0..255, 흐림 뒤)
EDGE_TOL = 1                         # 카메라를 뺀 뒤 허용하는 어긋남(픽셀): 이 안에서 같은 밝기를 찾으면 '카메라 탓'

def decode(path, fps=AFPS):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-vf', f'fps={fps},scale={AW}:{AH}:flags=area,format=gray', '-f', 'rawvideo', '-'],
                       capture_output=True, check=True)
    a = np.frombuffer(r.stdout, np.uint8)
    return a.reshape(-1, AH, AW).astype(np.float32)

def blur(a, k=1):
    """3x3 상자 흐림 k번."""
    for _ in range(k):
        p = np.pad(a, 1, mode='edge')
        a = (p[:-2, :-2] + p[:-2, 1:-1] + p[:-2, 2:] + p[1:-1, :-2] + p[1:-1, 1:-1] + p[1:-1, 2:] + p[2:, :-2] + p[2:, 1:-1] + p[2:, 2:]) / 9
    return a

def block_vectors(A, B):
    """A의 각 블록이 B에서 어디로 갔는지(dx, dy)와 블록 중심, 질감(표준편차)."""
    H, W = A.shape; by, bx = H // BLK, W // BLK
    Ac = A[:by * BLK, :bx * BLK]
    P = np.pad(B, R, mode='edge')
    best = np.full((by, bx), np.inf); bdx = np.zeros((by, bx)); bdy = np.zeros((by, bx))
    for dy in range(-R, R + 1):
        for dx in range(-R, R + 1):
            Bs = P[R + dy:R + dy + by * BLK, R + dx:R + dx + bx * BLK]
            sad = np.abs(Ac - Bs).reshape(by, BLK, bx, BLK).sum(axis=(1, 3)) + 0.02 * (dx * dx + dy * dy)
            m = sad < best; best[m] = sad[m]; bdx[m] = dx; bdy[m] = dy
    tex = Ac.reshape(by, BLK, bx, BLK).std(axis=(1, 3))
    cy, cx = np.mgrid[0:by, 0:bx]
    return bdx.ravel(), bdy.ravel(), (cx.ravel() + 0.5) * BLK, (cy.ravel() + 0.5) * BLK, tex.ravel()

def near_min(Wp, A, r):
    """A의 각 점에서 Wp의 ±r픽셀 이웃 중 가장 비슷한 밝기 차이."""
    r = int(round(r)); P = np.pad(Wp, r, mode='edge'); H, W = A.shape; best = np.full(A.shape, np.inf, np.float32)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            best = np.minimum(best, np.abs(P[r + dy:r + dy + H, r + dx:r + dx + W] - A))
    return best

def density(m, r):
    """(2r+1)x(2r+1) 창 안 비율(적분 영상)."""
    H, W = m.shape; c = np.pad(m, ((r + 1, r), (r + 1, r))).cumsum(0).cumsum(1); k = 2 * r + 1
    return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)

def half(a):
    H, W = a.shape; return a[:H // 2 * 2, :W // 2 * 2].reshape(H // 2, 2, W // 2, 2).mean(axis=(1, 3))

def fit_similarity(dx, dy, x, y, w, shape):
    """x' = a x - b y + tx, y' = b x + a y + ty (가운데 기준). 튀는 블록은 3번 걸러냄."""
    H, W = shape; X = x - W / 2; Y = y - H / 2
    keep = w > 0
    p = np.array([1.0, 0.0, 0.0, 0.0])
    for _ in range(3):
        if keep.sum() < 6: break
        M = np.zeros((2 * keep.sum(), 4)); v = np.zeros(2 * keep.sum())
        Xk, Yk = X[keep], Y[keep]
        M[0::2] = np.c_[Xk, -Yk, np.ones_like(Xk), np.zeros_like(Xk)]; v[0::2] = Xk + dx[keep]
        M[1::2] = np.c_[Yk, Xk, np.zeros_like(Xk), np.ones_like(Xk)]; v[1::2] = Yk + dy[keep]
        p, *_ = np.linalg.lstsq(M, v, rcond=None)
        px = p[0] * X - p[1] * Y + p[2]; py = p[1] * X + p[0] * Y + p[3]
        res = np.hypot(px - (X + dx), py - (Y + dy))
        keep = (w > 0) & (res < 1.6)
    return p

def warp(A, p):
    """A를 맞춘 카메라 움직임대로 옮겨 B 자리에 맞춤(역변환, 양선형)."""
    H, W = A.shape; a, b, tx, ty = p; det = a * a + b * b
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32); X = xs - W / 2 - tx; Y = ys - H / 2 - ty
    sx = (a * X + b * Y) / det + W / 2; sy = (-b * X + a * Y) / det + H / 2
    x0 = np.clip(np.floor(sx).astype(int), 0, W - 2); y0 = np.clip(np.floor(sy).astype(int), 0, H - 2)
    fx = np.clip(sx - x0, 0, 1); fy = np.clip(sy - y0, 0, 1)
    out = (A[y0, x0] * (1 - fx) + A[y0, x0 + 1] * fx) * (1 - fy) + (A[y0 + 1, x0] * (1 - fx) + A[y0 + 1, x0 + 1] * fx) * fy
    valid = (sx >= 0) & (sx <= W - 1) & (sy >= 0) & (sy <= H - 1)
    return out, valid

def sample(I, sx, sy):
    H, W = I.shape
    x0 = np.clip(np.floor(sx).astype(int), 0, W - 2); y0 = np.clip(np.floor(sy).astype(int), 0, H - 2)
    fx = np.clip(sx - x0, 0, 1); fy = np.clip(sy - y0, 0, 1)
    return (I[y0, x0] * (1 - fx) + I[y0, x0 + 1] * fx) * (1 - fy) + (I[y0 + 1, x0] * (1 - fx) + I[y0 + 1, x0 + 1] * fx) * fy

def refine(A, B, p, iters=8):
    """블록으로 구한 카메라 값을 픽셀 단위 이하로 다듬음(루카스-카나데, 튀는 곳은 덜 믿음)."""
    H, W = A.shape; ys, xs = np.mgrid[0:H, 0:W].astype(np.float32); X = xs - W / 2; Y = ys - H / 2
    gy, gx = np.gradient(B)
    p = np.array(p, float)
    for _ in range(iters):
        a, b, tx, ty = p
        sx = a * X - b * Y + tx + W / 2; sy = b * X + a * Y + ty + H / 2
        valid = (sx >= 1) & (sx <= W - 2) & (sy >= 1) & (sy <= H - 2)
        Bw = sample(B, sx, sy); Gx = sample(gx, sx, sy); Gy = sample(gy, sx, sy)
        r = (Bw - A)[valid]
        J = np.stack([Gx * X + Gy * Y, -Gx * Y + Gy * X, Gx, Gy], -1)[valid]
        c = 6.0; w = np.where(np.abs(r) < c, 1.0, c / (np.abs(r) + 1e-6))   # 휴버 가중
        JW = J * w[:, None]
        dp = np.linalg.lstsq(JW.T @ J + 1e-3 * np.eye(4), -(JW.T @ r), rcond=None)[0]
        p += dp
        if np.abs(dp[2:]).max() < 0.01 and np.abs(dp[:2]).max() < 1e-5: break
    return p

def content_motion(A, B, region=None, edge_tol=None):
    """카메라 움직임을 뺀 '그림 속 움직임' 비율(0..1)과 카메라 값."""
    Ab, Bb = blur(A, 2), blur(B, 2)
    As, Bs = half(Ab), half(Bb)
    dx, dy, x, y, tex = block_vectors(As, Bs)
    p = fit_similarity(dx, dy, x, y, (tex > 3.0).astype(float), As.shape)
    p = refine(As, Bs, p, 5)
    p = np.array([p[0], p[1], p[2] * 2, p[3] * 2])
    p = refine(Ab, Bb, p, 4)
    H, W = Ab.shape; ys, xs = np.mgrid[0:H, 0:W].astype(np.float32); X = xs - W / 2; Y = ys - H / 2
    tol = EDGE_TOL if edge_tol is None else edge_tol
    a_, b_, tx, ty = p; det = a_ * a_ + b_ * b_
    sx = a_ * X - b_ * Y + tx + W / 2; sy = b_ * X + a_ * Y + ty + H / 2              # A의 점 → B 자리
    ix = ((a_ * (X - tx) + b_ * (Y - ty)) / det + W / 2); iy = ((-b_ * (X - tx) + a_ * (Y - ty)) / det + H / 2)   # B의 점 → A 자리
    validA = (sx >= 1) & (sx <= W - 2) & (sy >= 1) & (sy <= H - 2)
    validB = (ix >= 1) & (ix <= W - 2) & (iy >= 1) & (iy <= H - 2)
    r_id = np.abs(Bb - Ab)
    mA = (near_min(sample(Bb, sx, sy), Ab, tol) > THR) & (r_id > THR) & validA
    mB = (near_min(sample(Ab, ix, iy), Bb, tol) > THR) & (r_id > THR) & validB
    # 양쪽에서 다 설명이 안 될 때만 움직임(가만히 있는 자막 테두리가 움직이는 배경을 가리는 곳은 빼기)
    m = mA & mB[np.clip(np.round(sy).astype(int), 0, H - 1), np.clip(np.round(sx).astype(int), 0, W - 1)]
    valid = validA
    # 외따로 떨어진 가는 선(다시 뽑기 오차)은 빼고, 바뀐 점이 모여 있는 곳(진짜 움직인 물체·스프링·불꽃)만 셈
    m = density(m.astype(np.float32), 3) > 0.30
    if region is not None:
        y0, y1 = int(region[0] * AH), int(region[1] * AH); m = m[y0:y1]; valid = valid[y0:y1]
    frac = m.sum() / max(1, valid.sum())
    raw = float(np.mean(r_id))
    return float(frac), raw, p

def hard_cuts(F):
    d = np.array([np.mean(np.abs(F[i + 1] - F[i])) for i in range(len(F) - 1)])
    cuts = []
    for i in range(len(d)):
        nb = max(d[i - 1] if i > 0 else 0, d[i + 1] if i + 1 < len(d) else 0)
        if d[i] > 18 and d[i] > 2.5 * max(nb, 2.0):
            cuts.append(i + 1)
    return cuts, d

def check(path, profile='dot_principle', region=None):
    P = PROFILES[profile]
    F = decode(path); n = len(F); dur = n / AFPS
    cuts, d = hard_cuts(F)
    bounds = [0] + cuts + [n]
    shots = [(bounds[i] / AFPS, bounds[i + 1] / AFPS) for i in range(len(bounds) - 1)]
    times, fracs, raws, cams = [], [], [], []
    cutset = set(cuts)
    for i in range(0, n - GAP, 2):
        if any(c in cutset for c in range(i + 1, i + GAP + 1)): continue
        f, raw, p = content_motion(F[i], F[i + GAP], region)
        j = i + GAP2
        if j < n and not any(c in cutset for c in range(i + 1, j + 1)):
            f2, _, _ = content_motion(F[i], F[j], region, edge_tol=2); f = max(f, f2 * 0.6)
        times.append((i + GAP / 2) / AFPS); fracs.append(f); raws.append(raw)
        cams.append((math.hypot(p[0], p[1]), p[2], p[3]))
    times = np.array(times); fracs = np.array(fracs); raws = np.array(raws)
    issues = []
    # 정지 구간: 1.5초 창 중앙값
    still = []
    for t in np.arange(0, dur, 0.25):
        sel = (times >= t) & (times < t + WIN)
        if sel.sum() >= 3 and np.percentile(fracs[sel], 75) < MIN_FRAC:   # 박자에 맞춰 멈췄다 움직이는 것(홀드)은 통과, 계속 멈춘 것만 걸림
            cam = np.array(cams)[sel]; moving_cam = (np.abs(cam[:, 0] - 1) > 0.002).any() or (np.abs(cam[:, 1:]) > 0.4).any()
            still.append((float(t), float(t + WIN), 'zoompan' if moving_cam else ('freeze' if np.median(raws[sel]) < 0.6 else 'still')))
    merged = []
    for a, b, k in still:
        if merged and a <= merged[-1][1] and merged[-1][2] == k: merged[-1][1] = b
        else: merged.append([a, b, k])
    for a, b, k in merged:
        name = {'zoompan': '줌·팬만 하는 정지 그림', 'freeze': '완전히 멈춘 화면', 'still': '그림 속이 안 움직임'}[k]
        issues.append(dict(kind='still', what=name, start=round(a, 2), end=round(min(b, dur), 2)))
    # 전환 속도
    if not P['hard_cut_ok']:
        for (a, b) in shots:
            if b - a < P['min_shot'] and not (a == 0 or b >= dur - 0.05):
                issues.append(dict(kind='fast_cut', what=f'장면이 {b - a:.1f}초 만에 바로 바뀜(기준 {P["scene_min"]}~{P["scene_max"]}초, 넘김 {P["transition"]}초)', start=round(a, 2), end=round(b, 2)))
    else:
        for (a, b) in shots:
            if b - a < P['min_shot'] and not (a == 0 or b >= dur - 0.05):
                issues.append(dict(kind='fast_cut', what=f'컷이 {b - a:.2f}초로 너무 짧음(기준 {P["min_shot"]}초 이상)', start=round(a, 2), end=round(b, 2)))
    rep = dict(file=os.path.basename(path), profile=profile, duration=round(dur, 2), hard_cuts=[round(c / AFPS, 2) for c in cuts],
               shots=[round(b - a, 2) for a, b in shots], motion_median=round(float(np.median(fracs)) if len(fracs) else 0, 4),
               motion_p10=round(float(np.percentile(fracs, 10)) if len(fracs) else 0, 4), issues=issues, ok=not issues)
    return rep

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('video'); ap.add_argument('--profile', default='dot_principle', choices=list(PROFILES))
    ap.add_argument('--region'); ap.add_argument('--json')
    a = ap.parse_args()
    reg = tuple(float(x) for x in a.region.split(':')) if a.region else None
    rep = check(a.video, a.profile, reg)
    print(f"{rep['file']}  {rep['duration']}초  컷 {len(rep['hard_cuts'])}개  장면 길이 {rep['shots']}")
    print(f"그림 속 움직임 중앙값 {rep['motion_median'] * 100:.2f}%  (하위 10% {rep['motion_p10'] * 100:.2f}%, 기준 {MIN_FRAC * 100:.2f}%)")
    for it in rep['issues']: print(f"  ✗ {it['start']:5.1f}~{it['end']:5.1f}초  {it['what']}")
    print('통과' if rep['ok'] else '문제 있음')
    if a.json: json.dump(rep, open(a.json, 'w'), ensure_ascii=False, indent=1)
    sys.exit(0 if rep['ok'] else 1)

if __name__ == '__main__':
    main()
