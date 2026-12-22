"""고품질 렌더 경로: Scene 내용을 둥근 모서리 메시로 바꿔 C 렌더러(raster/libraster.so)로 그림.
태양+하늘 앰비언트, 소프트 섀도(PCF), SSAO, 플라스틱 스페큘러, 안개, 발광체 블룸, ACES 톤매핑, 1.5배 슈퍼샘플."""
import ctypes, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

_lib = ctypes.CDLL(str(Path(__file__).resolve().parent / "raster" / "libraster.so"))
_fp = ctypes.POINTER(ctypes.c_float)
_lib.render.argtypes = [ctypes.c_int, _fp, _fp, _fp, _fp, _fp, _fp, ctypes.c_int, _fp,
                        ctypes.c_int, ctypes.c_int, _fp, _fp, _fp, ctypes.c_int]

def _p(a):
    return a.ctypes.data_as(_fp)

# ---------- 둥근 모서리 박스 템플릿 ----------
_G = [(-1, 0.0), (-1, 0.35), (-1, 1.0), (1, -1.0), (1, -0.35), (1, 0.0)]

def _box_template():
    A, B, T = [], [], []
    faces = [(0, 1, 2, 1), (0, 1, 2, -1), (1, 2, 0, 1), (1, 2, 0, -1), (2, 0, 1, 1), (2, 0, 1, -1)]
    for ax, u, v, s in faces:
        base = len(A)
        for gi in _G:
            for gj in _G:
                a = [0, 0, 0]; b = [0, 0, 0]
                a[ax] = s; b[ax] = 0
                a[u], b[u] = gi
                a[v], b[v] = gj
                A.append(a); B.append(b)
        n = len(_G)
        for i in range(n - 1):
            for j in range(n - 1):
                q = [base + i * n + j, base + (i + 1) * n + j, base + (i + 1) * n + j + 1, base + i * n + j + 1]
                T += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
    return np.array(A, float), np.array(B, float), np.array(T, int)

TA, TB, TT = _box_template()


def boxes_to_tris(boxes):
    if not boxes:
        return np.zeros((0, 3, 3)), np.zeros((0, 3, 3)), np.zeros((0, 3)), np.zeros((0, 4))
    C = np.array([b[0] for b in boxes]); S = np.array([b[1] for b in boxes]) / 2
    R = np.array([b[2] for b in boxes]); col = np.array([b[3] for b in boxes], float)
    glow = np.array([1.0 if b[4] else 0.0 for b in boxes])
    matid = np.array([float(b[5]) if len(b) > 5 else 0.0 for b in boxes])
    r = np.clip(0.05 * S.min(axis=1) * 2, 0.02, 0.14)[:, None, None]           # 모서리 반경
    h = S[:, None, :]
    p = TA[None] * h + TB[None] * r                                              # (nb, nv, 3)
    inner = np.clip(p, -(h - r), h - r)
    d = p - inner
    n = d / (np.linalg.norm(d, axis=2, keepdims=True) + 1e-9)
    v = inner + n * r
    vw = np.einsum("bij,bvj->bvi", R, v) + C[:, None, :]
    nw = np.einsum("bij,bvj->bvi", R, n)
    tri = vw[:, TT]                                                              # (nb, nt, 3, 3)
    trn = nw[:, TT]
    nt = TT.shape[0]
    cols = np.repeat(col[:, None, :], nt, axis=1)
    mats = np.zeros((len(boxes), nt, 4)); mats[:, :, 0] = glow[:, None] * 0.6; mats[:, :, 1] = 0.18
    mats[:, :, 3] = matid[:, None]
    mats[:, :, 1] = np.where(matid[:, None] == 5, 0.45, np.where(matid[:, None] >= 1, 0.06, 0.18))
    return tri.reshape(-1, 3, 3), trn.reshape(-1, 3, 3), cols.reshape(-1, 3), mats.reshape(-1, 4)


_SPH = None

def _sphere(n=14):
    global _SPH
    if _SPH is None:
        V, T = [], []
        for i in range(n + 1):
            th = math.pi * i / n
            for j in range(2 * n):
                ph = math.tau * j / (2 * n)
                V.append((math.sin(th) * math.cos(ph), math.cos(th), math.sin(th) * math.sin(ph)))
        m = 2 * n
        for i in range(n):
            for j in range(m):
                a, b, c, d = i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j
                T += [(a, b, c), (a, c, d)]
        _SPH = (np.array(V), np.array(T))
    return _SPH


def srgb2lin(c):
    c = np.asarray(c, float) / 255.0
    return np.power(c, 2.2)


def build_mesh(sc):
    tris, nrms, cols, mats = [], [], [], []
    t, n, c, m = boxes_to_tris(sc.boxes)
    tris.append(t); nrms.append(n); cols.append(c); mats.append(m)
    for f in sc.faces:
        pts, nn, color, glow = f[:4]
        vn = f[4] if len(f) > 4 and f[4] is not None else np.repeat(np.asarray(nn)[None], len(pts), 0)
        for k in range(1, len(pts) - 1):
            tris.append(np.array([[pts[0], pts[k], pts[k + 1]]]))
            nrms.append(np.array([[vn[0], vn[k], vn[k + 1]]]))
            em = float(glow) if not isinstance(glow, bool) else (0.6 if glow else 0.0)
            cols.append(np.array([color], float)); mats.append(np.array([[em, 0.2, 0, 0]]))
    for pts, color, anchor in sc.decals:
        nn = anchor[1]
        for k in range(1, len(pts) - 1):
            tris.append(np.array([[pts[0], pts[k], pts[k + 1]]]))
            nrms.append(np.array([[nn, nn, nn]]))
            cols.append(np.array([color], float)); mats.append(np.array([[0, 0.05, 0.012, 0]]))
    SV, ST = _sphere()
    for spr in sc.sprites:
        pos, rad, color, alpha, glow = spr[:5]
        tag = spr[5] if len(spr) > 5 else None
        if tag == "halo":
            continue
        if tag == "fire":   # 불꽃: 작고 밝게 빛나는 알갱이
            v = SV * (rad * 0.5) + np.asarray(pos)
            tris.append(v[ST]); nrms.append(SV[ST])
            cols.append(np.repeat(np.array([color], float), len(ST), 0))
            mats.append(np.repeat(np.array([[1.4 + 3.0 * alpha, 0.0, 0, 0]]), len(ST), 0))
            continue
        if rad < 0.16 and not glow:
            continue                      # 먼지·하이라이트 점은 반사광이 대신함
        if rad < 0.2 and glow and alpha < 0.3:
            continue
        v = SV * rad + np.asarray(pos)
        tris.append(v[ST]); nrms.append(SV[ST])
        cols.append(np.repeat(np.array([color], float), len(ST), 0))
        em = ((0.35 + 1.1 * alpha) if rad > 1.0 else (0.9 + 2.0 * alpha)) if glow else 0.0
        mats.append(np.repeat(np.array([[em, 0.35, 0, 0]]), len(ST), 0))
    T = np.concatenate([x.reshape(-1, 3, 3) for x in tris]).astype(np.float32)
    N = np.concatenate([x.reshape(-1, 3, 3) for x in nrms]).astype(np.float32)
    Cc = srgb2lin(np.concatenate(cols)).astype(np.float32)
    M = np.concatenate(mats).astype(np.float32)
    return T, N, Cc, M


def aces(x):
    a, b, c, d, e = 2.51, 0.03, 2.43, 0.59, 0.14
    return np.clip((x * (a * x + b)) / (x * (c * x + d) + e), 0, 1)


def render_hq(sc, cam, W, H, SS=1.5):
    RW, RH = int(W * SS), int(H * SS)
    T, N, C, M = build_mesh(sc)
    env = getattr(sc, "env", {})
    sun = np.array(env.get("sun_dir", (0.42, 0.78, 0.48)), float)
    sun_col = srgb2lin(env.get("sun_col", (255, 244, 214))) * env.get("sun_int", 2.1)
    sky = srgb2lin(env.get("sky_col", (150, 170, 200))) * env.get("sky_int", 0.95)
    gnd = srgb2lin(env.get("gnd_col", (110, 112, 118))) * env.get("gnd_int", 0.45)
    fog = srgb2lin(env.get("fog_col", (210, 220, 235)))
    look = cam.eye + cam.f * 14
    look[1] = 0
    envv = np.array([*sun, *sun_col, *sky, *gnd, *fog, env.get("fog_start", 40), env.get("fog_den", 0.012),
                     env.get("ao", 0.32), env.get("ao_rad", 0.9), env.get("exposure", 1.0), *look, env.get("shadow_ext", 34)],
                    np.float32)
    lights = []
    rim = getattr(sc, "rim", 1.0)
    if rim > 0:   # 테두리 빛: 카메라 반대쪽 위에서 인물 윤곽을 밝혀 배경과 떼어 놓음
        tgt = getattr(cam, "target", cam.eye + cam.f * 8)
        rp = tgt + cam.f * 4.5 + np.array([0, 4.5, 0]) + cam.r * 1.5
        rc = np.array(getattr(sc, "rim_col", (190, 210, 255)), float) / 255.0
        lights += [*rp, *rc, 1.6 * rim]
    for lp, lc, st in sc.lights:
        lights += [*lp, *(np.array(lc) / 255.0), st * 2.2]
    L = np.array(lights or [0] * 7, np.float32)
    focal = cam.focal * (RH / (H * 1.5))
    camv = np.array([*cam.eye, *cam.f, *cam.r, *cam.u, focal], np.float32)
    out = np.zeros((RH, RW, 3), np.float32); oe = np.zeros((RH, RW), np.float32); od = np.zeros((RH, RW), np.float32)
    _lib.render(len(T), _p(T), _p(N), _p(C), _p(M), _p(camv), _p(envv), len(L) // 7, _p(L), RW, RH,
                _p(out), _p(oe), _p(od), 2048)
    # 하늘
    bgm = out[:, :, 0] < 0
    g = np.linspace(0, 1, RH)[:, None, None]
    top, bot = srgb2lin(sc.bg_top), srgb2lin(sc.bg_bottom)
    skyimg = top * (1 - g) + bot * g
    out = np.where(bgm[:, :, None], np.broadcast_to(skyimg, out.shape), out)
    # 블룸 (발광체만)
    em = np.where((oe > 0)[:, :, None], out, 0)
    lin = out
    if em.any():
        e8 = Image.fromarray(np.clip(np.power(aces(em), 1 / 2.2) * 255, 0, 255).astype(np.uint8)).resize((RW // 4, RH // 4))
        b1 = np.asarray(e8.filter(ImageFilter.GaussianBlur(5)), float) / 255
        b2 = np.asarray(e8.filter(ImageFilter.GaussianBlur(28)), float) / 255
        bl = np.asarray(Image.fromarray(np.clip((b1 * 0.55 + b2 * 0.55) * 255, 0, 255).astype(np.uint8)).resize((RW, RH), Image.BILINEAR), float) / 255
        glow_amt = getattr(sc, "bloom", 1.0)
        lin = out + np.power(bl, 2.2) * glow_amt
    col = np.power(aces(lin * 1.0), 1 / 2.2)
    dof = getattr(sc, "dof", 0.0)
    if dof > 0:   # 피사계 심도: 초점 밖 배경을 부드럽게 흐림
        fz = float(np.dot(getattr(cam, "target", cam.eye + cam.f * 8) - cam.eye, cam.f))
        d = np.where(od > 0, od, 1e4)
        coc = np.clip(np.abs(1.0 / fz - 1.0 / d) * fz * 1.1 - 0.12, 0, 1) * dof
        im8 = Image.fromarray(np.clip(col * 255, 0, 255).astype(np.uint8))
        small = im8.resize((RW // 3, RH // 3), Image.BILINEAR).filter(ImageFilter.GaussianBlur(4))
        bl = np.asarray(small.resize((RW, RH), Image.BILINEAR), float) / 255
        cm = np.asarray(Image.fromarray((coc * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3)), float)[:, :, None] / 255
        col = col * (1 - cm) + bl * cm
    img = Image.fromarray(np.clip(col * 255, 0, 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)
    arr = np.asarray(img).astype(float)
    # 살짝 대비·채도
    gray = arr.mean(axis=2, keepdims=True)
    arr = gray + (arr - gray) * 1.08
    yy, xx = np.mgrid[0:H, 0:W]
    vig = 1 - sc.vignette * (((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.7)) ** 2)
    arr *= np.clip(vig, 0.35, 1)[:, :, None]
    if sc.tint is not None:
        arr = arr * (1 - sc.tint[1]) + np.array(sc.tint[0]) * sc.tint[1]
    arr *= (1 - sc.fade)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
