# 입체 도트 몬스터 렌더러: 도형(타원·캡슐·다각형) -> 깊이·법선 -> 빛 단계 -> 외곽선
import numpy as np
from PIL import Image

L = np.array([-0.55, -0.72, 0.62]); L = L / np.linalg.norm(L)

def sh2(a, dy, dx, fill):
    out = np.full_like(a, fill); H, W = a.shape
    ys, yd = (slice(0, H - dy), slice(dy, H)) if dy >= 0 else (slice(-dy, H), slice(0, H + dy))
    xs, xd = (slice(0, W - dx), slice(dx, W)) if dx >= 0 else (slice(-dx, W), slice(0, W + dx))
    out[yd, xd] = a[ys, xs]; return out

def hexc(h):
    h = h.lstrip('#'); return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))

class Canvas:
    def __init__(s, W, H, pad=3, scale=1.0):
        W, H = int(W * scale) + pad * 2, int(H * scale) + pad * 2
        s.W, s.H = W, H
        s.yy, s.xx = (np.mgrid[0:H, 0:W].astype(float) + 0.5 - pad) / scale
        s.depth = np.full((H, W), -1e9); s.nx = np.zeros((H, W)); s.ny = np.zeros((H, W)); s.nz = np.ones((H, W))
        s.mat = np.full((H, W), -1, int); s.pid = np.full((H, W), -1, int); s.tex = np.zeros((H, W)); s.glow = np.zeros((H, W), bool)
        s.mats = []; s.n = 0

    def _put(s, m, d, nx, ny, nz, mat, tex=None, glow=False):
        w = m & (d > s.depth)
        s.depth[w] = d[w]; s.nx[w] = nx[w]; s.ny[w] = ny[w]; s.nz[w] = nz[w]
        mi = s._mid(mat); s.mat[w] = mi; s.pid[w] = s.n; s.glow[w] = glow
        s.tex[w] = (tex[w] if tex is not None else 0)
        s.n += 1
        return w

    def _mid(s, mat):
        for i, x in enumerate(s.mats):
            if x is mat: return i
        s.mats.append(mat); return len(s.mats) - 1

    def ell(s, cx, cy, rx, ry, z, mat, rot=0, flat=0.0, tex=None, glow=False):
        c, si = np.cos(rot), np.sin(rot)
        dx, dy = s.xx - cx, s.yy - cy
        u = (dx * c + dy * si) / rx; v = (-dx * si + dy * c) / ry
        d2 = u * u + v * v; m = d2 < 1
        nz = np.sqrt(np.clip(1 - d2, 0, 1)); nz = nz * (1 - flat) + flat
        nxl, nyl = u * (1 - flat * 0.7), v * (1 - flat * 0.7)
        nx = nxl * c - nyl * si; ny = nxl * si + nyl * c
        n = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-9
        t = tex(s, u, v) if tex else None
        return s._put(m, z + nz * min(rx, ry), nx / n, ny / n, nz / n, mat, t, glow)

    def cap(s, x0, y0, x1, y1, r0, r1, z, mat, tex=None, glow=False, z1=None, flat=0.0):
        z1 = z if z1 is None else z1
        ax, ay = x1 - x0, y1 - y0; L2 = ax * ax + ay * ay + 1e-9
        t = np.clip(((s.xx - x0) * ax + (s.yy - y0) * ay) / L2, 0, 1)
        px, py = x0 + ax * t, y0 + ay * t; r = r0 + (r1 - r0) * t
        ox, oy = s.xx - px, s.yy - py; d = np.sqrt(ox * ox + oy * oy)
        m = d < r; q = np.clip(d / np.maximum(r, 1e-6), 0, 1)
        nz = np.sqrt(1 - q * q); nx = ox / np.maximum(r, 1e-6); ny = oy / np.maximum(r, 1e-6)
        if flat: nz = nz * (1 - flat) + flat; nx = nx * (1 - flat * 0.7); ny = ny * (1 - flat * 0.7); nn = np.sqrt(nx * nx + ny * ny + nz * nz); nx, ny, nz = nx / nn, ny / nn, nz / nn
        tt = tex(s, t, ox * (-ay) / np.sqrt(L2) + oy * ax / np.sqrt(L2)) if tex else None
        return s._put(m, z + (z1 - z) * t + nz * r, nx, ny, nz, mat, tt, glow)

    def poly(s, pts, z, mat, bevel=2.0, tex=None, glow=False, tilt=(0, 0)):
        pts = np.array(pts, float); n = len(pts)
        inside = np.zeros((s.H, s.W), bool); dmin = np.full((s.H, s.W), 1e9); gx = np.zeros((s.H, s.W)); gy = np.zeros((s.H, s.W))
        for i in range(n):
            (xa, ya), (xb, yb) = pts[i], pts[(i + 1) % n]
            cond = ((ya > s.yy) != (yb > s.yy)) & (s.xx < (xb - xa) * (s.yy - ya) / (yb - ya + 1e-12) + xa)
            inside ^= cond
            ax, ay = xb - xa, yb - ya; L2 = ax * ax + ay * ay + 1e-9
            t = np.clip(((s.xx - xa) * ax + (s.yy - ya) * ay) / L2, 0, 1)
            ox, oy = s.xx - (xa + ax * t), s.yy - (ya + ay * t); d = np.sqrt(ox * ox + oy * oy)
            w = d < dmin; dmin[w] = d[w]; gx[w] = -ox[w] / (d[w] + 1e-9); gy[w] = -oy[w] / (d[w] + 1e-9)
        q = np.clip(dmin / bevel, 0, 1)
        nx = -gx * (1 - q) + tilt[0]; ny = -gy * (1 - q) + tilt[1]; nz = 0.35 + q * 0.65
        nn = np.sqrt(nx * nx + ny * ny + nz * nz)
        tt = tex(s, s.xx, s.yy) if tex else None
        return s._put(inside, z + q * bevel * 0.5, nx / nn, ny / nn, nz / nn, mat, tt, glow)

    def px(s, x, y, col, z=2000):
        if not hasattr(s, '_pm'): s._pm = {}
        m = s._pm.setdefault(col, dict(ramp=[col], out='#000000'))
        return s.ell(x + 0.5, y + 0.5, 0.55, 0.55, z, m, flat=1.0, glow=True)

    def pxs(s, x0, y0, rows, pal, z=2000):
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch in pal: s.px(x0 + i, y0 + j, pal[ch], z)

    def dot(s, x, y, mat, r=0.8, z=999, glow=True):
        return s.ell(x, y, r, r, z, mat, flat=1.0, glow=glow)

    # --- 마무리: 빛 단계, 그림자, 외곽선 ---
    def render(s, ao=True, outline=True, rim=True):
        H, W = s.H, s.W
        img = np.zeros((H, W, 4), np.uint8); op = s.mat >= 0
        nx, ny, nz = s.nx.copy(), s.ny.copy(), s.nz.copy()
        for i, m in enumerate(s.mats):
            if not m.get('facet'): continue
            w = s.mat == i
            az = np.arctan2(ny, nx); el = np.arccos(np.clip(nz, -1, 1))
            k = m['facet']; az = np.round(az / (2 * np.pi / k)) * (2 * np.pi / k) + (s.pid % 3) * 0.2; el = np.round(el / 0.45) * 0.45
            nx[w] = (np.sin(el) * np.cos(az))[w]; ny[w] = (np.sin(el) * np.sin(az))[w]; nz[w] = np.cos(el)[w]
        dif = np.clip(nx * L[0] + ny * L[1] + nz * L[2], 0, 1)
        # 깊이 차이 그림자(접촉 그림자): 주변 최대 깊이보다 많이 낮으면 한 단계 어둡게
        sh = np.zeros((H, W))
        if ao:
            dp = np.where(op, s.depth, -1e9)
            # 빛이 오는 왼쪽 위 방향의 더 높은 표면이 그림자를 드리움
            for k in range(1, 5):
                up = np.full_like(dp, -1e9); up[k:, k:] = dp[:-k, :-k]
                sh = np.maximum(sh, ((up - dp) > 3.0 + k * 1.2) & op)
        for i, m in enumerate(s.mats):
            w = s.mat == i
            if not w.any(): continue
            ramp = [hexc(c) for c in m['ramp']]; n = len(ramp)
            amb = m.get('amb', 0.22)
            v = amb + dif * (1 - amb)
            idx = np.floor(v * (n - 1) + 0.5 + s.tex - sh * (0.0 if m.get('noao') else 1.0)).astype(int)
            if s.glow[w].any():
                idx = np.where(s.glow, n - 1, idx)
            idx = np.clip(idx, 0, n - 1)
            col = np.array(ramp)[idx]
            if m.get('spec'):
                hl = w & (dif > m.get('spec_t', 0.97)) & ~s.glow
                col[hl] = hexc(m['spec'])
            if rim and m.get('rim'):
                # 오른쪽 가장자리 1칸만 역광
                rnb = sh2(op, 0, -1, False)
                dpr = sh2(np.where(op, s.depth, -1e9), 0, -1, -1e9)
                edge = (~rnb) | (s.depth - dpr > 4)
                rm = w & edge & (s.nx > 0.25) & (s.ny < 0.5) & ~s.glow
                col[rm] = hexc(m['rim'])
            img[w, :3] = col[w]; img[w, 3] = 255
        if outline:
            # 안쪽 선: 깊이가 크게 떨어지는 경계의 뒤쪽 칸 어둡게
            dp = np.where(op, s.depth, -1e9); inner = np.zeros((H, W), bool)
            for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
                nb = sh2(dp, dy, dx, -1e9); npid = sh2(s.pid, dy, dx, -1)
                nmat = sh2(s.mat, dy, dx, -1)
                inner |= op & (npid != s.pid) & (((nb - dp > 4.0) & (nmat != s.mat)) | (nb - dp > 9.0))
            inner &= ~s.glow
            for i, m in enumerate(s.mats):
                w = inner & (s.mat == i)
                if m.get('noline'): continue
                img[w, :3] = hexc(m.get('line', m['ramp'][0]))
            # 바깥 선: 빈 칸 중 이웃이 차 있으면 이웃 재질의 선 색
            out = img.copy()
            for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
                nb_op = sh2(op, dy, dx, False); nb_mat = sh2(s.mat, dy, dx, -1)
                w = (~op) & nb_op & (out[..., 3] == 0)
                for i, m in enumerate(s.mats):
                    ww = w & (nb_mat == i)
                    out[ww, :3] = hexc(m.get('out', '#120a14')); out[ww, 3] = 255
            img = out
        a = img[..., 3] > 0; lab = np.zeros(a.shape, int); cur = 0
        for y0, x0 in zip(*np.nonzero(a)):
            if lab[y0, x0]: continue
            cur += 1; st = [(y0, x0)]; lab[y0, x0] = cur; comp = []
            while st:
                y, x = st.pop(); comp.append((y, x))
                for yy, xx in ((y+1, x), (y-1, x), (y, x+1), (y, x-1)):
                    if 0 <= yy < H and 0 <= xx < W and a[yy, xx] and not lab[yy, xx]: lab[yy, xx] = cur; st.append((yy, xx))
            if len(comp) < 12:
                for y, x in comp: img[y, x] = 0
        im = Image.fromarray(img, 'RGBA'); return im.crop(im.getbbox())

# --- 질감 ---
def tex_scales(size=4.0, amt=0.9):
    def f(s, a, b):
        x, y = s.xx / size, s.yy / (size * 0.8)
        row = np.floor(y); xo = x + (row % 2) * 0.5
        fx = xo - np.floor(xo) - 0.5; fy = y - row
        return -amt * ((fx * fx * 1.6 + (fy - 0.15) ** 2) > 0.28)
    return f

def tex_fur(amt=0.9, seed=1, dirx=1.0):
    rng = np.random.default_rng(seed)
    def f(s, a, b):
        ph = rng.random(64) * 6.28
        k = (s.xx * dirx * 0.9 + s.yy * 0.35)
        v = np.sin(k * 1.7 + ph[(s.yy.astype(int)) % 64] * 0.6) + np.sin(s.xx * 0.53 + s.yy * 1.1)
        return -amt * (v > 1.15)
    return f

def tex_cracks(seed=3, n=6, amt=1.0):
    rng = np.random.default_rng(seed)
    def f(s, a, b):
        out = np.zeros((s.H, s.W))
        for _ in range(n):
            x, y = rng.random() * s.W, rng.random() * s.H; ang = rng.random() * 6.28
            for _ in range(int(6 + rng.random() * 10)):
                ang += rng.normal(0, 0.6); x += np.cos(ang); y += np.sin(ang)
                xi, yi = int(x), int(y)
                if 0 <= xi < s.W and 0 <= yi < s.H: out[yi, xi] = -amt
        return out
    return f

def tex_bands(period=4.0, amt=1.0, axis='t'):
    def f(s, t, o):
        return -amt * ((np.floor(t * period) % 2) == 1)
    return f

def save(img, path, scale=1):
    if scale > 1: img = img.resize((img.width * scale, img.height * scale), Image.NEAREST)
    img.save(path)
