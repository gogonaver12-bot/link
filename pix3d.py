"""pix3d: 3D 모양을 손으로 찍은 듯한 도트로 그리는 작은 렌더러 (numpy만 씀).
- 면 단위 평면 명암을 재료별 6단계 색 띠(ramp)로 끊어 칠함(툰 명암, 디더 없음)
- 물체 경계는 그 물체의 가장 어두운 색으로 1칸 외곽선
- clip 평면을 준 물체는 잘라낸 단면을 cap 색으로 칠함(절개도)
- emit 재료는 빛과 상관없이 밝게(불꽃, 창문 불빛)
기본 해상도 270x480, 최종 4배 확대.
"""
import numpy as np, math

def hx(h): return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)
def ramp(*hs): return np.array([hx(h) for h in hs])

# ---------------- 기본 도형 ----------------
class Mesh:
    def __init__(self, V, F, mat, clip=None, cap=None, oid=None, pattern=None, outline=True, emit=False, double=True):
        self.V = np.asarray(V, float); self.F = np.asarray(F, int)
        self.mat = mat; self.clip = clip; self.cap = cap; self.oid = oid
        self.pattern = pattern; self.outline = outline; self.emit = emit
    def xf(self, M):
        V = np.c_[self.V, np.ones(len(self.V))] @ np.asarray(M).T
        m = Mesh(V[:, :3], self.F, self.mat, self.clip, self.cap, self.oid, self.pattern, self.outline, self.emit)
        m.bold = getattr(self, 'bold', False)
        return m
    def copy(self, **kw):
        m = Mesh(self.V.copy(), self.F, self.mat, self.clip, self.cap, self.oid, self.pattern, self.outline, self.emit)
        m.bold = getattr(self, 'bold', False)
        for k, v in kw.items(): setattr(m, k, v)
        return m

def T(x=0, y=0, z=0):
    M = np.eye(4); M[:3, 3] = (x, y, z); return M
def Sc(x, y=None, z=None):
    y = x if y is None else y; z = x if z is None else z
    return np.diag([x, y, z, 1.0])
def Rx(a):
    c, s = math.cos(a), math.sin(a); M = np.eye(4); M[1, 1] = c; M[1, 2] = -s; M[2, 1] = s; M[2, 2] = c; return M
def Ry(a):
    c, s = math.cos(a), math.sin(a); M = np.eye(4); M[0, 0] = c; M[0, 2] = s; M[2, 0] = -s; M[2, 2] = c; return M
def Rz(a):
    c, s = math.cos(a), math.sin(a); M = np.eye(4); M[0, 0] = c; M[0, 1] = -s; M[1, 0] = s; M[1, 1] = c; return M
def chain(*Ms):
    M = np.eye(4)
    for m in Ms: M = M @ m
    return M

def box(sx, sy, sz, mat, **kw):
    x, y, z = sx / 2, sy / 2, sz / 2
    V = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    F = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (2, 3, 7), (2, 7, 6), (1, 2, 6), (1, 6, 5), (0, 4, 7), (0, 7, 3)]
    return Mesh(V, F, mat, **kw)

def lathe(profile, n, mat, a0=0.0, a1=2 * math.pi, close=True, **kw):
    """profile: [(r, y)] 아래에서 위로. y축 둘레로 돌림. 시계 반대(바깥이 앞)."""
    prof = np.asarray(profile, float); m = len(prof)
    full = abs((a1 - a0) - 2 * math.pi) < 1e-6
    na = n if full else n + 1
    ang = a0 + (a1 - a0) * np.arange(na) / n
    V = []
    for a in ang:
        for (r, y) in prof: V.append((r * math.cos(a), y, -r * math.sin(a)))
    F = []
    for i in range(n):
        i2 = (i + 1) % na if full else i + 1
        for j in range(m - 1):
            a, b, c_, d = i * m + j, i2 * m + j, i2 * m + j + 1, i * m + j + 1
            F += [(a, b, c_), (a, c_, d)]
    V = np.array(V)
    if close:
        # 위·아래 뚜껑(반지름 0 아니면)
        for (j, up) in ((0, False), (m - 1, True)):
            if prof[j][0] > 1e-9:
                ci = len(V); V = np.vstack([V, [0, prof[j][1], 0]])
                for i in range(n):
                    i2 = (i + 1) % na if full else i + 1
                    a, b = i * m + j, i2 * m + j
                    F.append((ci, b, a) if not up else (ci, a, b))
        if not full:
            # 부채꼴 옆면 두 장
            for i in (0, na - 1):
                ci0 = len(V); V = np.vstack([V, [[0, y, 0] for (_, y) in prof]])
                for j in range(m - 1):
                    a, b = i * m + j, i * m + j + 1; c0, c1 = ci0 + j, ci0 + j + 1
                    F += [(a, b, c1), (a, c1, c0)] if i == 0 else [(a, c1, b), (a, c0, c1)]
    return Mesh(V, F, mat, **kw)

def cyl(r, h, n, mat, y0=None, **kw):
    y0 = -h / 2 if y0 is None else y0
    return lathe([(r, y0), (r, y0 + h)], n, mat, **kw)

def tube(r_out, r_in, h, n, mat, y0=None, **kw):
    y0 = -h / 2 if y0 is None else y0
    return lathe([(r_in, y0), (r_out, y0), (r_out, y0 + h), (r_in, y0 + h), (r_in, y0)], n, mat, close=False, **kw)

def sphere(r, n, mat, **kw):
    prof = [(r * math.sin(a), -r * math.cos(a)) for a in np.linspace(0, math.pi, n // 2 + 1)]
    prof[0] = (0, -r); prof[-1] = (0, r)
    return lathe(prof, n, mat, close=False, **kw)

def extrude(poly, depth, mat, **kw):
    """xy 다각형(시계 반대)을 z 방향 -d/2..d/2로 밀어냄. 볼록/오목 상관없이 귀자르기로 삼각형."""
    P = np.asarray(poly, float); n = len(P); d = depth / 2
    V = np.vstack([np.c_[P, -np.full(n, d)], np.c_[P, np.full(n, d)]])
    tri = earclip(P)
    F = [(n + a, n + b, n + c_) for (a, b, c_) in tri] + [(c_, b, a) for (a, b, c_) in tri]
    for i in range(n):
        j = (i + 1) % n; F += [(i, j, n + j), (i, n + j, n + i)]
    return Mesh(V, F, mat, **kw)

def earclip(P):
    idx = list(range(len(P))); out = []
    area = 0.5 * sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P)))
    if area < 0: idx = idx[::-1]
    guard = 0
    while len(idx) > 3 and guard < 10000:
        guard += 1
        for k in range(len(idx)):
            a, b, c_ = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            A, B, C = P[a], P[b], P[c_]
            if (B[0] - A[0]) * (C[1] - A[1]) - (B[1] - A[1]) * (C[0] - A[0]) <= 1e-12: continue
            ok = True
            for o in idx:
                if o in (a, b, c_): continue
                p = P[o]
                d1 = (B[0] - A[0]) * (p[1] - A[1]) - (B[1] - A[1]) * (p[0] - A[0])
                d2 = (C[0] - B[0]) * (p[1] - B[1]) - (C[1] - B[1]) * (p[0] - B[0])
                d3 = (A[0] - C[0]) * (p[1] - C[1]) - (A[1] - C[1]) * (p[0] - C[0])
                if d1 > 0 and d2 > 0 and d3 > 0: ok = False; break
            if ok: out.append((a, b, c_)); idx.pop(k); break
        else: break
    if len(idx) == 3: out.append(tuple(idx))
    return out

def merge(meshes):
    return [m for m in meshes if m is not None]

# ---------------- 카메라·렌더 ----------------
PIXEL = True   # 도트 화가처럼: 원근 없음, 2:1·4:1 계단이 나오는 각도로 맞춤, 화면 이동은 정수 칸
YAWS = np.radians(np.arange(0, 360, 45)); ELEVS = np.radians([0.0, 14.4775, 30.0])

class Cam:
    def __init__(self, eye, target, up=(0, 1, 0), fov=30, W=270, H=480, ortho=None, snap=None):
        self.eye = np.asarray(eye, float); self.target = np.asarray(target, float)
        snap = PIXEL if snap is None else snap
        if snap and ortho is None:
            d = self.eye - self.target; dist = np.linalg.norm(d)
            yaw = math.atan2(d[0], d[2]); el = math.asin(np.clip(d[1] / dist, -1, 1))
            yaw = YAWS[np.argmin(np.abs(((YAWS - yaw + math.pi) % (2 * math.pi)) - math.pi))]
            el = ELEVS[np.argmin(np.abs(ELEVS - el))]
            d = np.array([math.sin(yaw) * math.cos(el), math.sin(el), math.cos(yaw) * math.cos(el)])
            ortho = dist * math.tan(math.radians(fov) / 2)
            ppu = round((H / 2) / ortho * 2) / 2          # 1단위당 칸 수를 0.5칸 단위로
            ortho = (H / 2) / ppu
            self.eye = self.target + d * dist
            self._snap = True
        else:
            self._snap = False
        f = self.target - self.eye; f /= np.linalg.norm(f)
        r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f)
        self.R = np.array([r, u, -f]); self.W, self.H = W, H
        self.f = (H / 2) / math.tan(math.radians(fov) / 2); self.ortho = ortho
        self.off = np.zeros(2)
        if self._snap:
            s0, _ = self.proj(np.zeros(3)); self.off = np.round(s0) - s0
    def view(self, P): return (np.asarray(P, float) - self.eye) @ self.R.T
    def proj(self, P):
        v = self.view(P); z = -v[..., 2]
        if self.ortho:
            s = (self.H / 2) / self.ortho
            return np.stack([self.W / 2 + v[..., 0] * s + self.off[0], self.H / 2 - v[..., 1] * s + self.off[1]], -1), z
        zz = np.maximum(z, 1e-3)
        return np.stack([self.W / 2 + v[..., 0] * self.f / zz, self.H / 2 - v[..., 1] * self.f / zz], -1), z

OUTLINE = np.array([12.0, 13.0, 24.0])

def cleanup(col):
    """손으로 다듬듯: 혼자 튀는 한 칸(4이웃 중 3개 이상이 같은 다른 색)을 그 색으로."""
    H, W = col.shape[:2]
    key = (col[..., 0].astype(np.int64) << 16) | (col[..., 1].astype(np.int64) << 8) | col[..., 2].astype(np.int64)
    out = col.copy()
    for _ in range(2):
        u = np.roll(key, 1, 0); d = np.roll(key, -1, 0); l = np.roll(key, 1, 1); r = np.roll(key, -1, 1)
        best = None
        for cand in (u, d, l, r):
            n = (u == cand).astype(int) + (d == cand) + (l == cand) + (r == cand)
            m = (n >= 3) & (cand != key)
            if best is None: best = np.where(m, cand, -1)
            else: best = np.where((best < 0) & m, cand, best)
        m = best >= 0
        m[0, :] = m[-1, :] = False; m[:, 0] = m[:, -1] = False
        if not m.any(): break
        key = np.where(m, best, key)
    out[..., 0] = (key >> 16) & 255; out[..., 1] = (key >> 8) & 255; out[..., 2] = key & 255
    return out

LIGHT = np.array([-0.55, 0.75, 0.45]); LIGHT = LIGHT / np.linalg.norm(LIGHT)

class Frame:
    """한 장 렌더 결과: col(H,W,3), z, oid. 이후 2D 덧그림에 씀."""
    pass

def render(meshes, cam, mats, bg=None, light=LIGHT, outline_all=True):
    W, H = cam.W, cam.H
    allV, allF, fmesh = [], [], []
    off = 0
    for k, m in enumerate(meshes):
        if m is None or len(m.F) == 0: continue
        allV.append(m.V); allF.append(m.F + off); fmesh.append(np.full(len(m.F), k)); off += len(m.V)
    V = np.vstack(allV); F = np.vstack(allF); FM = np.concatenate(fmesh)
    S, Z = cam.proj(V)
    A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    N = np.cross(B - A, C - A); nl = np.linalg.norm(N, axis=1); good = nl > 1e-12
    N[good] /= nl[good, None]
    cen = (A + B + C) / 3
    vd = (cam.eye[None, :] - cen) if not cam.ortho else np.tile(-cam.R[2] * -1, (len(F), 1))
    if cam.ortho: vd = np.tile(cam.R[2], (len(F), 1))
    back = (N * vd).sum(1) < 0
    sa, sb, sc = S[F[:, 0]], S[F[:, 1]], S[F[:, 2]]
    za, zb, zc = Z[F[:, 0]], Z[F[:, 1]], Z[F[:, 2]]
    vis = good & ((np.minimum(np.minimum(za, zb), zc) > 0.05) | bool(cam.ortho))
    x0 = np.floor(np.minimum(np.minimum(sa[:, 0], sb[:, 0]), sc[:, 0])).astype(int)
    x1 = np.ceil(np.maximum(np.maximum(sa[:, 0], sb[:, 0]), sc[:, 0])).astype(int)
    y0 = np.floor(np.minimum(np.minimum(sa[:, 1], sb[:, 1]), sc[:, 1])).astype(int)
    y1 = np.ceil(np.maximum(np.maximum(sa[:, 1], sb[:, 1]), sc[:, 1])).astype(int)
    vis &= (x1 >= 0) & (x0 < W) & (y1 >= 0) & (y0 < H)
    x0 = np.clip(x0, 0, W - 1); x1 = np.clip(x1, 0, W - 1); y0 = np.clip(y0, 0, H - 1); y1 = np.clip(y1, 0, H - 1)
    bw = np.maximum(x1 - x0 + 1, y1 - y0 + 1)
    pix_l, z_l, f_l, w_l = [], [], [], []
    fidx = np.nonzero(vis)[0]
    for K in (2, 4, 8, 16, 32, 64, 128, 256, 512):
        sel = fidx[(bw[fidx] <= K) & (bw[fidx] > K // 2 if K > 2 else bw[fidx] <= K)]
        if len(sel) == 0: continue
        for ch in range(0, len(sel), max(1, 400000 // (K * K))):
            s = sel[ch:ch + max(1, 400000 // (K * K))]
            gy, gx = np.mgrid[0:K, 0:K]
            px = x0[s, None, None] + gx[None]; py = y0[s, None, None] + gy[None]
            fx = px + 0.5; fy = py + 0.5
            ax, ay = sa[s, 0, None, None], sa[s, 1, None, None]
            bx, by = sb[s, 0, None, None], sb[s, 1, None, None]
            cx_, cy_ = sc[s, 0, None, None], sc[s, 1, None, None]
            den = (by - cy_) * (ax - cx_) + (cx_ - bx) * (ay - cy_)
            den = np.where(np.abs(den) < 1e-9, 1e-9, den)
            l1 = ((by - cy_) * (fx - cx_) + (cx_ - bx) * (fy - cy_)) / den
            l2 = ((cy_ - ay) * (fx - cx_) + (ax - cx_) * (fy - cy_)) / den
            l3 = 1 - l1 - l2
            ins = (l1 >= -1e-4) & (l2 >= -1e-4) & (l3 >= -1e-4) & (px <= x1[s, None, None]) & (py <= y1[s, None, None]) & (px < W) & (py < H)
            ii = np.nonzero(ins)
            if cam.ortho:
                zz = l1 * za[s, None, None] + l2 * zb[s, None, None] + l3 * zc[s, None, None]
                pix_l.append((py[ii] * W + px[ii]).astype(np.int64)); z_l.append(zz[ii]); f_l.append(s[ii[0]])
                w_l.append(np.stack([l1[ii], l2[ii], l3[ii]], 1))
            else:
                iw = l1 / za[s, None, None] + l2 / zb[s, None, None] + l3 / zc[s, None, None]
                zz = 1 / np.maximum(iw, 1e-9)
                pix_l.append((py[ii] * W + px[ii]).astype(np.int64)); z_l.append(zz[ii])
                f_l.append(s[ii[0]])
                w_l.append(np.stack([l1[ii] / za[s][ii[0]], l2[ii] / zb[s][ii[0]], l3[ii] / zc[s][ii[0]]], 1) * zz[ii][:, None])
    if not pix_l:   # 화면에 보이는 면이 하나도 없을 때(카메라가 빈 곳을 지날 때): 빈 조각으로 계속
        pix_l = [np.zeros(0, np.int64)]; z_l = [np.zeros(0)]; f_l = [np.zeros(0, np.int64)]; w_l = [np.zeros((0, 3))]
    pix = np.concatenate(pix_l); zf = np.concatenate(z_l); ff = np.concatenate(f_l); wf = np.concatenate(w_l)
    # 잘라내기(clip): 조각의 월드 좌표
    Pw = wf[:, 0:1] * A[ff] + wf[:, 1:2] * B[ff] + wf[:, 2:3] * C[ff]
    keep = np.ones(len(pix), bool)
    for k, m in enumerate(meshes):
        if m is None or m.clip is None: continue
        sel = FM[ff] == k
        if not sel.any(): continue
        for (n, d) in (m.clip if isinstance(m.clip, list) else [m.clip]):
            keep[sel] &= (Pw[sel] @ np.asarray(n, float)) <= d
    pix, zf, ff, Pw = pix[keep], zf[keep], ff[keep], Pw[keep]
    zbuf = np.full(W * H, np.inf); np.minimum.at(zbuf, pix, zf)
    win = zf <= zbuf[pix] + 1e-9
    fbuf = np.full(W * H, -1); fbuf[pix[win]] = ff[win]
    pwb = np.zeros((W * H, 3)); pwb[pix[win]] = Pw[win]
    # 색 칠하기
    col = np.zeros((W * H, 3))
    if bg is not None: col[:] = bg.reshape(-1, 3) if np.ndim(bg) == 3 else bg
    has = fbuf >= 0
    fi = fbuf[has]; mi = FM[fi]
    n = N[fi].copy(); bk = back[fi]
    n[bk] *= -1
    lam = np.clip(n @ light, 0, 1)
    if cam.ortho: vdir = np.tile(cam.R[2], (len(fi), 1))
    else:
        vdir = cam.eye[None] - pwb[has]; vdir /= np.linalg.norm(vdir, axis=1, keepdims=True) + 1e-9
    hv = light[None] + vdir; hv /= np.linalg.norm(hv, axis=1, keepdims=True)
    spec = np.clip((n * hv).sum(1), 0, 1) ** 40
    v = 0.18 + 0.72 * lam + 0.12 * np.clip(n[:, 1], 0, 1)
    tone = np.digitize(v, [0.28, 0.45, 0.62, 0.8]) + 0  # 0..4
    tone = tone.astype(int)
    out = np.zeros((len(fi), 3)); oidm = np.zeros(len(fi), int)
    for k in np.unique(mi):
        m = meshes[k]; sel = mi == k; R = mats[m.mat]
        tk = tone[sel].copy()
        if m.pattern is not None: tk = tk + m.pattern(pwb[has][sel])
        if m.emit:
            tk = np.full(sel.sum(), len(R) - 2) if m.pattern is None else np.clip(len(R) - 2 + m.pattern(pwb[has][sel]), 0, len(R) - 1)
        tk = np.clip(tk, 0, len(R) - 2)
        shine = mats.get('_shiny', set())
        if m.mat in shine: tk = np.where(spec[sel] > 0.55, len(R) - 1, tk)
        c_ = R[tk]
        if m.clip is not None and m.cap is not None:
            capc = mats[m.cap]
            bsel = bk[sel]
            # 단면: 밝은 평면 + 빗금
            P = pwb[has][sel][bsel]
            c_[bsel] = capc[3]
        out[sel] = c_; oidm[sel] = (m.oid if m.oid is not None else k + 1)
    col[has] = out
    obuf = np.zeros(W * H, int); obuf[has] = oidm
    capb = np.zeros(W * H, bool)
    for k in np.unique(mi):
        m = meshes[k]
        if m.clip is not None and m.cap is not None:
            sel = mi == k; capb[np.nonzero(has)[0][sel][bk[sel]]] = True
    # 외곽선: 다른 물체와 맞닿은 곳에서 가까운 쪽 물체를 그 물체 가장 어두운 색으로
    col = col.reshape(H, W, 3); ob = obuf.reshape(H, W); zb = zbuf.reshape(H, W); fb = fbuf.reshape(H, W)
    cb = capb.reshape(H, W)
    col = cleanup(col)
    darkest = {}
    for k, m in enumerate(meshes):
        if m is None: continue
        darkest[m.oid if m.oid is not None else k + 1] = (mats[m.mat][0], m.outline, getattr(m, 'bold', False))
    edge = np.zeros((H, W), bool)
    for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        o2 = np.roll(np.roll(ob, -dy, 0), -dx, 1); z2 = np.roll(np.roll(zb, -dy, 0), -dx, 1)
        t1 = 0.12 if cam.ortho else zb * 0.02
        t2 = 0.45 if cam.ortho else zb * 0.08
        e = (ob != o2) & (ob > 0) & ((z2 > zb + t1) | (o2 == 0))
        # 같은 물체 안에서 깊이가 크게 끊기는 곳
        e |= (ob == o2) & (ob > 0) & (z2 > zb + t2)
        c2 = np.roll(np.roll(cb, -dy, 0), -dx, 1)
        e |= (ob == o2) & cb & ~c2 & (dy + dx > 0)
        edge |= e
    edge[0, :] = edge[-1, :] = False; edge[:, 0] = edge[:, -1] = False
    pre = col.copy(); omask = np.zeros((H, W), bool)
    if outline_all:
        for o, (dk, use, bold) in darkest.items():
            if not use: continue
            sel = edge & (ob == o)
            if bold:
                g = sel.copy()
                for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)): g |= np.roll(np.roll(sel, dy, 0), dx, 1)
                sel = g & (ob == o)
            col[sel] = np.minimum(dk * 0.6, OUTLINE); omask |= sel
        # 픽셀 퍼펙트: 외곽선이 L자로 겹친 모서리 칸을 빼서 계단을 깔끔한 대각선으로
        def at(dy, dx): return np.roll(np.roll(omask, -dy, 0), -dx, 1)   # omask[y+dy, x+dx]
        n4 = at(-1, 0).astype(int) + at(1, 0) + at(0, -1) + at(0, 1)
        corner = np.zeros_like(omask)
        for dx in (-1, 1):
            for dy in (-1, 1):
                L = omask & (n4 == 2) & at(0, dx) & at(dy, 0)
                stair = at(dy, -dx) | at(-dy, dx)
                corner |= L & stair
        col[corner] = pre[corner]
    fr = Frame(); fr.col = col; fr.z = zb; fr.oid = ob; fr.cam = cam; fr.P = pwb.reshape(H, W, 3)
    return fr

# ---------------- 2D 덧그림 ----------------
def put(img, x, y, col, z=None, zbuf=None):
    x = int(round(x)); y = int(round(y)); H, W = img.shape[:2]
    if 0 <= x < W and 0 <= y < H:
        if zbuf is not None and z is not None and z > zbuf[y, x] + 0.002: return
        img[y, x] = col

def points(fr, P, col, size=1, depth=True):
    P = np.asarray(P, float).reshape(-1, 3)
    if len(P) == 0: return
    S, Z = fr.cam.proj(P); H, W = fr.col.shape[:2]
    xs = np.round(S[:, 0]).astype(int); ys = np.round(S[:, 1]).astype(int)
    for oy in range(size):
        for ox in range(size):
            x = xs + ox; y = ys + oy
            ok = (x >= 0) & (x < W) & (y >= 0) & (y < H) & (Z > 0)
            if depth: ok[ok] &= Z[ok] <= fr.z[y[ok], x[ok]] + 0.004
            c_ = np.asarray(col, float)
            if c_.ndim == 2: fr.col[y[ok], x[ok]] = c_[ok] if len(c_) == len(P) else c_[0]
            else: fr.col[y[ok], x[ok]] = c_

def line3(fr, P0, P1, col, depth=True, step=0.5):
    S0, Z0 = fr.cam.proj(np.asarray(P0, float)); S1, Z1 = fr.cam.proj(np.asarray(P1, float))
    n = int(max(abs(S1[0] - S0[0]), abs(S1[1] - S0[1])) / step) + 2
    t = np.linspace(0, 1, n)
    P = np.asarray(P0, float)[None] * (1 - t[:, None]) + np.asarray(P1, float)[None] * t[:, None]
    points(fr, P, col, 1, depth)

def poly3(fr, P, col, depth=True, closed=False):
    P = np.asarray(P, float)
    for i in range(len(P) - (0 if closed else 1)):
        line3(fr, P[i], P[(i + 1) % len(P)], col, depth)

def line2(img, x0, y0, x1, y1, col, dash=0):
    n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    H, W = img.shape[:2]
    for i in range(n + 1):
        if dash and (i // dash) % 2: continue
        t = i / max(n, 1); x = int(round(x0 + (x1 - x0) * t)); y = int(round(y0 + (y1 - y0) * t))
        if 0 <= x < W and 0 <= y < H: img[y, x] = col

def circle2(img, cx, cy, r, col, thick=1):
    H, W = img.shape[:2]; yy, xx = np.mgrid[0:H, 0:W]
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    img[(d <= r + thick / 2) & (d > r - thick / 2)] = col

def disc_mask(H, W, cx, cy, r):
    yy, xx = np.mgrid[0:H, 0:W]; return (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r
