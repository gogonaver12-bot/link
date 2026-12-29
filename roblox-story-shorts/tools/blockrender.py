"""블록 캐릭터 3D 렌더러 (numpy + Pillow만 사용, 로블록스 자산·로고 없음).
make_episode.py 가 장면마다 preset 이름으로 불러 씁니다.
"""
import math
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 1080, 1920
HQ = True
SS = 1.5                      # 슈퍼샘플링(계단 현상 줄이기)
RW, RH = int(W * SS), int(H * SS)
LIGHT = np.array([-0.45, 0.8, 0.4]); LIGHT = LIGHT / np.linalg.norm(LIGHT)


def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rot_x(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def lerp(a, b, t):
    return a + (b - a) * t


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def V(*a):
    return np.array(a, dtype=float)


class Camera:
    def __init__(self, eye, target, fov=50, roll=0.0):
        self.eye = np.asarray(eye, float)
        self.target = np.asarray(target, float)
        self.fov = fov
        f = np.asarray(target, float) - self.eye
        self.f = f / np.linalg.norm(f)
        r = np.cross(self.f, [0, 1, 0]); r /= np.linalg.norm(r)
        u = np.cross(r, self.f)
        if roll:
            r, u = r * math.cos(roll) + u * math.sin(roll), u * math.cos(roll) - r * math.sin(roll)
        self.r, self.u = r, u
        self.focal = (RH / 2) / math.tan(math.radians(fov) / 2)

    def to_cam(self, pts):
        d = pts - self.eye
        return np.stack([d @ self.r, d @ self.u, d @ self.f], axis=-1)

    def proj(self, c):
        return np.stack([RW / 2 + c[:, 0] / c[:, 2] * self.focal,
                         RH / 2 - c[:, 1] / c[:, 2] * self.focal], axis=-1)


NEAR = 0.15


def clip_near(poly):
    out = []
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        ain, bin_ = a[2] > NEAR, b[2] > NEAR
        if ain:
            out.append(a)
        if ain != bin_:
            t = (NEAR - a[2]) / (b[2] - a[2])
            out.append(a + (b - a) * t)
    return np.array(out) if len(out) >= 3 else None


BOX_FACES = [  # (정점 인덱스, 로컬 법선)
    ([4, 5, 7, 6], (1, 0, 0)), ([0, 2, 3, 1], (-1, 0, 0)),
    ([2, 6, 7, 3], (0, 1, 0)), ([0, 1, 5, 4], (0, -1, 0)),
    ([1, 3, 7, 5], (0, 0, 1)), ([0, 4, 6, 2], (0, 0, -1)),
]
CORNERS = np.array([[x, y, z] for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)])


class Scene:
    def __init__(self):
        self.boxes = []      # (center, size, R, color, glow)
        self.decals = []     # (4점 월드좌표, color) 얼굴 등
        self.sprites = []    # (pos, radius, color, alpha, glow)
        self.lights = []     # (pos, color, strength)
        self.bg_top = (14, 16, 34)
        self.bg_bottom = (36, 30, 58)
        self.fade = 0.0
        self.tint = None
        self.faces = []      # (pts(n,3), normal, color, glow) 둥근 파츠용 다각형
        self.vignette = 0.45
        self.dof = 0.0

    def box(self, center, size, color, R=None, glow=False, mat=0):
        self.boxes.append((np.asarray(center, float), np.asarray(size, float),
                           np.eye(3) if R is None else R, color, glow, mat))

    def render(self, cam):
        if HQ:
            import hq
            return hq.render_hq(self, cam, W, H)
        return self.render_flat(cam)

    def render_flat(self, cam):
        img = Image.new("RGB", (RW, RH))
        grad = np.linspace(0, 1, RH)[:, None]
        top, bot = np.array(self.bg_top), np.array(self.bg_bottom)
        bg = (top * (1 - grad) + bot * grad).astype(np.uint8)
        img.paste(Image.fromarray(np.repeat(bg[:, None, :], RW, axis=1).reshape(RH, RW, 3)))
        draw = ImageDraw.Draw(img)
        items = []
        for center, size, R, color, glow, *_ in self.boxes:
            wc = center + (CORNERS * size) @ R.T
            cc = cam.to_cam(wc)
            if (cc[:, 2] < NEAR).all():
                continue
            for idx, ln in BOX_FACES:
                n = R @ np.array(ln, float)
                fc = wc[idx].mean(axis=0)
                if np.dot(n, cam.eye - fc) <= 0:
                    continue
                poly = clip_near(cc[idx])
                if poly is None:
                    continue
                col = self.shade(color, n, fc, glow)
                items.append((poly[:, 2].mean(), cam.proj(poly), col, None))
        for pts, n, color, glow in self.faces:
            fc = pts.mean(axis=0)
            if np.dot(n, cam.eye - fc) <= 0:
                continue
            poly = clip_near(cam.to_cam(pts))
            if poly is None:
                continue
            items.append((poly[:, 2].mean(), cam.proj(poly), self.shade(color, n, fc, glow), None))
        for pts, color, anchor in self.decals:
            cc = cam.to_cam(pts)
            if (cc[:, 2] < NEAR).any():
                continue
            if np.dot(anchor[1], cam.eye - anchor[0]) <= 0:
                continue
            ad = cam.to_cam(anchor[0][None])[0, 2]
            items.append((ad - 0.005, cam.proj(cc), color, None))
        glow_items = []
        for pos, rad, color, alpha, glow in self.sprites:
            c = cam.to_cam(pos[None])[0]
            if c[2] < NEAR:
                continue
            p = cam.proj(c[None])[0]
            r = rad / c[2] * cam.focal
            items.append((c[2], p, color, r))
            if glow:
                glow_items.append((p, r, color, alpha))
        items.sort(key=lambda it: -it[0])
        for depth, pts, col, r in items:
            if r is None:
                draw.polygon([tuple(q) for q in pts], fill=col, outline=col)
            else:
                draw.ellipse([pts[0] - r, pts[1] - r, pts[0] + r, pts[1] + r], fill=col)
        img = img.resize((W, H), Image.LANCZOS)
        if glow_items:
            gl = Image.new("RGB", (W, H))
            gd = ImageDraw.Draw(gl)
            for p, r, col, a in glow_items:
                p = p / SS; r = r / SS * 2.2
                gd.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r],
                           fill=tuple(int(c * a) for c in col))
            gl = gl.filter(ImageFilter.GaussianBlur(40))
            img = Image.fromarray(np.clip(np.asarray(img, int) + np.asarray(gl, int), 0, 255).astype(np.uint8))
        arr = np.asarray(img).astype(float)
        yy, xx = np.mgrid[0:H, 0:W]
        vig = 1 - self.vignette * (((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.7)) ** 2)
        arr *= np.clip(vig, 0.35, 1)[:, :, None]
        if self.tint is not None:
            arr = arr * (1 - self.tint[1]) + np.array(self.tint[0]) * self.tint[1]
        arr *= (1 - self.fade)
        return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))

    def shade(self, color, n, p, glow):
        if glow:
            return tuple(int(c) for c in color)
        k = 0.5 + 0.5 * max(0.0, float(n @ LIGHT))
        light = np.array([k, k, k])
        for lp, lc, st in self.lights:
            d = lp - p
            dist2 = float(d @ d)
            facing = max(0.0, float(n @ (d / math.sqrt(dist2 + 1e-6))))
            light += np.array(lc) / 255 * min(st * facing / (1 + dist2 / 18), 0.9)
        c = np.array(color, float) * light + 12
        return tuple(int(v) for v in np.clip(c, 0, 255))


# ---------- 둥근 파츠 ----------
def lathe(sc, center, R, profile, color, n=18, glow=False, scale=(1.0, 1.0)):
    """profile: [(y, r), ...] 아래에서 위로. y축 회전체를 다각형 면으로."""
    sx, sz = scale
    rings = []
    for y, r in profile:
        rings.append([center + R @ V(math.sin(a) * r * sx, y, math.cos(a) * r * sz)
                      for a in np.linspace(0, math.tau, n, endpoint=False)])
    angs = np.linspace(0, math.tau, n, endpoint=False)
    vn = []
    for k, (y, r) in enumerate(profile):
        y0, r0 = profile[max(0, k - 1)]; y1, r1 = profile[min(len(profile) - 1, k + 1)]
        ny, nr = -(r1 - r0), (y1 - y0)
        ln = math.hypot(ny, nr) + 1e-9
        vn.append([R @ V(math.sin(a) * nr / ln, ny / ln, math.cos(a) * nr / ln) for a in angs])
    for k in range(len(rings) - 1):
        A, B = rings[k], rings[k + 1]
        for i in range(n):
            j = (i + 1) % n
            pts = np.array([A[i], A[j], B[j], B[i]])
            vns = np.array([vn[k][i], vn[k][j], vn[k + 1][j], vn[k + 1][i]])
            if profile[k][1] < 1e-4:
                pts = pts[[0, 2, 3]]; vns = vns[[0, 2, 3]]
            elif profile[k + 1][1] < 1e-4:
                pts = pts[[0, 1, 3]]; vns = vns[[0, 1, 3]]
            nn = np.cross(pts[1] - pts[0], pts[-1] - pts[0])
            ln = np.linalg.norm(nn)
            if ln < 1e-9:
                continue
            nn = nn / ln
            if np.dot(nn, pts.mean(axis=0) - center) < 0:
                nn = -nn
            if np.dot(vns.mean(axis=0), nn) < 0:
                vns = -vns
            sc.faces.append((pts, nn, color, glow, vns))
    for ring, (y, r), sgn in ((rings[0], profile[0], -1), (rings[-1], profile[-1], 1)):
        if r > 1e-4:
            sc.faces.append((np.array(ring[::sgn]), R @ V(0, sgn, 0), color, glow))


HEAD_R = 0.62      # 로블록스식 원통 머리 반지름
HEAD_PROFILE = [(-0.6, 0.47), (-0.52, 0.58), (-0.4, 0.62), (0.4, 0.62), (0.52, 0.58), (0.6, 0.47)]


def on_head(hc, R, pts2d, lift=0.012):
    out = []
    for x, y in pts2d:
        z = math.sqrt(max(HEAD_R ** 2 - x * x, 0.0)) + lift
        out.append(hc + R @ V(x, y, z))
    return np.array(out)


def ellipse2d(cx, cy, rx, ry, n=12):
    return [(cx + math.cos(a) * rx, cy + math.sin(a) * ry) for a in np.linspace(0, math.tau, n, endpoint=False)]


def arc2d(cx, cy, rx, ry, a0, a1, th, n=10):
    outer = [(cx + math.cos(a) * rx, cy + math.sin(a) * ry) for a in np.linspace(a0, a1, n)]
    inner = [(cx + math.cos(a) * (rx - th), cy + math.sin(a) * (ry - th)) for a in np.linspace(a1, a0, n)]
    return outer + inner


# ---------- 캐릭터 ----------
SKIN = (246, 214, 160)


STYLE = "roblox"   # "anime" 이면 어른 3D 애니 그림체


def character(sc, pos, yaw, look, pose=None):
    """look = dict(shirt, pants, hair, hair_style, face)"""
    p = pose or {}
    if STYLE == "anime":
        import human
        return human.human(sc, pos, yaw, look, p)
    pos = np.asarray(pos, float)
    Rb = rot_y(yaw) @ rot_x(p.get("body_pitch", 0.0))
    if p.get("body_pitch", 0.0) < -1.0:   # 누운 자세: 바닥 높이로
        pos = pos + V(0, 0.55, 0) + rot_y(yaw) @ V(0, 0, -2.4)
    elif p.get("body_pitch", 0.0) > 0.9:  # 기는 자세
        pos = pos + V(0, -1.2, 0)
    bob = p.get("bob", 0.0)
    swing = p.get("swing", 0.0)
    tt = p.get("t")
    if tt is not None:  # 숨쉬기·미세 고개 움직임 (완전 정지 금지)
        ph = p.get("phase", 0.0)
        bob += 0.035 * math.sin(tt * math.tau / 2.1 + ph)
        p = dict(p); p["head_yaw"] = p.get("head_yaw", 0.0) + 0.05 * math.sin(tt * 1.3 + ph * 2)
        p["head_pitch"] = p.get("head_pitch", 0.0) + 0.03 * math.sin(tt * 0.9 + ph)
    base = pos + V(0, bob, 0)
    # 다리 (허벅지·정강이 나눠 무릎이 굽음, 신발)
    for side, s in ((-0.5, 1), (0.5, -1)):
        hip = base + Rb @ V(side, 2.0, 0)
        R = Rb @ rot_x(swing * s * 0.85)
        sc.box(hip + R @ V(0, -0.5, 0), (0.95, 1.04, 0.95), look["pants"], R)
        knee = hip + R @ V(0, -1.0, 0)
        R2 = R @ rot_x(0.9 * max(0.0, -swing * s))
        sc.box(knee + R2 @ V(0, -0.38, 0), (0.92, 0.8, 0.92), look["pants"], R2)
        sc.box(knee + R2 @ V(0, -0.86, 0.06), (0.94, 0.28, 1.06), look.get("shoe", (38, 34, 36)), R2)
    torso_c = base + Rb @ V(0, 3.0, 0)
    sc.box(torso_c, (2.0, 2.0, 1.0), look["shirt"], Rb)
    sc.box(base + Rb @ V(0, 2.08, 0), (2.02, 0.16, 1.02), (34, 30, 30), Rb)      # 벨트
    if HQ and not look.get("no_jacket"):
        jacket(sc, torso_c, Rb, look)
    if look.get("trim"):
        sc.box(torso_c + Rb @ V(0, 0.85, 0.02), (2.04, 0.3, 1.04), look["trim"], Rb)
    if look.get("skirt"):
        sc.box(base + Rb @ V(0, 1.7, 0), (2.2, 0.8, 1.2), look["skirt"], Rb)
    orb = p.get("orb", look.get("orb"))
    if isinstance(orb, str):
        orb = None
    if orb is not None:
        col, glow = orb if isinstance(orb[0], (tuple, list)) else (orb, 0.0)
        oc = base + Rb @ V(0, 3.15, 0.62)
        if HQ:  # 가슴에 박힌 보석 (앞으로 살짝 볼록)
            lathe(sc, base + Rb @ V(0, 3.15, 0.5), Rb @ rot_x(math.pi / 2),
                  [(0.0, 0.42), (0.1, 0.38), (0.18, 0.25), (0.23, 0.0)], tuple(int(c) for c in col), n=16,
                  glow=(0.5 + 1.6 * glow) if glow > 0.05 else False)
            if glow > 0.05:
                sc.sprites.append((oc, 0.3, tuple(int(c) for c in col), glow * 0.35, True, "halo"))
        else:
            sc.sprites.append((oc, 0.44, tuple(int(c) for c in col), glow * 0.35, glow > 0.05))
            sc.sprites.append((oc + Rb @ V(-0.13, 0.14, 0.05), 0.12, (255, 255, 255), 0, False))
        if glow > 0.2:
            sc.lights.append((oc + Rb @ V(0, 0, 1.2), tuple(c * 0.8 for c in col), 0.3 * glow))
    # 팔
    for side, key in ((-1.5, "arm_r"), (1.5, "arm_l")):
        sh = base + Rb @ V(side, 3.85, 0)
        ang = p.get(key, -swing if side < 0 else swing)
        side_out = p.get(key + "_out", 0.0) * (-1 if side < 0 else 1)
        R = Rb @ rot_z(side_out) @ rot_x(ang)
        sc.box(sh + R @ V(0, -0.45, 0), (0.95, 1.06, 0.95), look["shirt"], R)
        elbow = sh + R @ V(0, -0.95, 0)
        R2 = R @ rot_x(-0.22 - 0.25 * max(0.0, abs(swing)))
        sc.box(elbow + R2 @ V(0, -0.36, 0), (0.92, 0.78, 0.92), look["shirt"], R2)
        sc.box(elbow + R2 @ V(0, -0.86, 0), (0.86, 0.3, 0.86), look.get("skin", SKIN), R2)
        if key == "arm_r":
            sc._hand_r = elbow + R2 @ V(0, -1.0, 0)
    # 머리 (둥근 원통 + 머리카락 파츠)
    Rh = Rb @ rot_y(p.get("head_yaw", 0.0)) @ rot_x(p.get("head_pitch", 0.0))
    sc.box(base + Rb @ V(0, 4.08, 0), (0.7, 0.2, 0.7), look.get("skin", SKIN), Rb)
    hc = base + Rb @ V(0, 4.75, 0)
    lathe(sc, hc, Rh, HEAD_PROFILE, look.get("skin", SKIN), n=20)
    hair = look.get("hair", (40, 30, 30))
    style = look.get("hair_style", "short")
    if style != "bald":
        # 정수리를 덮는 둥근 머리카락 (앞이마는 열어 둠)
        lathe(sc, hc + Rh @ V(0, 0, -0.06), Rh,
              [(0.18, 0.69), (0.42, 0.70), (0.62, 0.56), (0.74, 0.30), (0.78, 0.0)], hair, n=18)
        sc.box(hc + Rh @ V(0, -0.02, -0.44), (1.22, 0.56, 0.3), hair, Rh)
    if style == "spiky":
        for dx, dz, tilt in ((-0.35, 0.12, 0.5), (0.0, 0.18, 0.0), (0.35, 0.12, -0.5), (0.0, -0.3, 0.0)):
            lathe(sc, hc + Rh @ V(dx, 0.68, dz - 0.1), Rh @ rot_z(tilt * 0.6) @ rot_x(-0.7),
                  [(0.0, 0.2), (0.34, 0.0)], hair, n=8)
    elif style == "long":
        sc.box(hc + Rh @ V(0, -0.65, -0.48), (1.3, 1.25, 0.32), hair, Rh)
        for sx_ in (-1, 1):
            sc.box(hc + Rh @ V(sx_ * 0.66, -0.25, -0.05), (0.18, 1.0, 0.9), hair, Rh)
    elif style == "bun":
        lathe(sc, hc + Rh @ V(0, 0.55, -0.55), Rh, [(-0.25, 0.0), (-0.2, 0.22), (0.1, 0.26), (0.3, 0.0)], hair, n=12)
    if look.get("hat"):
        hat = look["hat"]
        lathe(sc, hc + Rh @ V(0, 0.55, 0), Rh, [(0.0, 0.0), (0.0, 0.95), (0.08, 0.95), (0.08, 0.66), (0.5, 0.62), (0.56, 0.0)], hat, n=18)
    if look.get("glasses"):
        start = len(sc.decals)
        frame = (35, 30, 35)
        for cx in (-0.24, 0.24):
            sc.decals.append((on_head(hc, Rh, ellipse2d(cx, 0.1, 0.17, 0.13), 0.02), frame))
            sc.decals.append((on_head(hc, Rh, ellipse2d(cx, 0.1, 0.12, 0.085), 0.024), (215, 230, 240)))
        sc.decals.append((on_head(hc, Rh, [(-0.08, 0.13), (0.08, 0.13), (0.08, 0.16), (-0.08, 0.16)], 0.02), frame))
        anchor = (hc + Rh @ V(0, 0, HEAD_R), Rh @ V(0, 0, 1))
        sc.decals[start:] = [(pts, col, anchor) for pts, col in sc.decals[start:]]
    blink = False
    if "blink" in p:   # 애니메이터가 정한 깜빡임(2~6초 불규칙)
        blink = bool(p["blink"])
    elif tt is not None:
        bph = (tt + p.get("phase", 0.0) * 0.77) % 3.3
        blink = bph < 0.13
    face(sc, hc, Rh, p.get("face", look.get("face", "neutral")), p.get("mouth", 0.0), blink and not p.get("glow_eyes"))
    if p.get("glow_eyes"):   # 빛나는 눈 (괴물·감염자)
        for ex_ in (-0.19, 0.19):
            sc.sprites.append((hc + Rh @ V(ex_, 0.1, 0.66), 0.09, p["glow_eyes"], 0.9, True, "fire"))
        sc.lights.append((hc + Rh @ V(0, 0.1, 1.2), p["glow_eyes"], 0.6))
    if p.get("item") and hasattr(sc, "_hand_r"):
        it = p["item"]
        if it.get("kind") == "rod":   # 낚싯대: 손에서 앞으로 뻗고, bend만큼 휘며 줄이 물까지
            pos = sc._hand_r + Rb @ V(0, 0.1, 0.2)
            a = 0.75
            bend = it.get("bend", 0.0)
            if it.get("wobble"):
                bend += it["wobble"] * math.sin((tt or 0) * 14)
            for i in range(7):
                R = Rb @ rot_x(a)
                d = R @ V(0, 1, 0)
                sc.box(pos + d * 0.42, (0.11 - i * 0.008, 0.86, 0.11 - i * 0.008), (128, 86, 44), R, mat=2)
                pos = pos + d * 0.84
                a += 0.05 + bend * 0.22
            sc.box(V(pos[0], pos[1] * 0.5, pos[2]), (0.07, max(0.1, pos[1]), 0.07), (245, 245, 245))
            sc.box(V(pos[0], 0.15, pos[2]), (0.22, 0.22, 0.22), (230, 40, 30))
        else:
          sc.box(sc._hand_r + V(0, 0.35, 0), (0.5, 0.7, 0.2), tuple(it.get("color", (255, 210, 60))), Rb, glow=it.get("glow", True))
        if it.get("glow", True) and it.get("kind") != "rod":
            sc.lights.append((sc._hand_r + V(0, 0.6, 0.6), tuple(it.get("color", (255, 210, 60))), 0.9))
    if not hasattr(sc, "hands"):
        sc.hands, sc.heads = {}, {}
    return hc


def jacket(sc, torso_c, Rb, look):
    """로블록스 셔츠 그림처럼 몸통 앞에 정장 제복: 흰 셔츠 V넥, 옷깃, 넥타이, 단추, 주머니."""
    start = len(sc.decals)
    f = lambda pts, col, z=0.512: sc.decals.append((np.array([torso_c + Rb @ V(x, y, z) for x, y in pts]), col))
    shirt = look["shirt"]
    dark = tuple(int(c * 0.6) for c in shirt)
    f([(-0.42, 1.0), (0.42, 1.0), (0.0, -0.05)], (244, 244, 240))
    for sd in (-1, 1):
        f([(sd * 0.42, 1.0), (sd * 0.62, 0.98), (sd * 0.1, -0.2), (0.0, -0.08)], dark, 0.515)
        f([(sd * 0.55, -0.45), (sd * 0.85, -0.45), (sd * 0.85, -0.49), (sd * 0.55, -0.49)], dark, 0.515)   # 주머니
    tie = look.get("tie", (150, 30, 40))
    if look.get("hair_style") in ("long", "bun") or look.get("skirt"):
        f([(-0.26, 0.9), (0.0, 0.78), (-0.26, 0.64)], tie, 0.518); f([(0.26, 0.9), (0.0, 0.78), (0.26, 0.64)], tie, 0.518)
    else:
        f([(-0.07, 0.98), (0.07, 0.98), (0.11, 0.25), (0.0, 0.12), (-0.11, 0.25)], tie, 0.518)
    for by in (-0.35, -0.7):
        f([(x * 0.05, by + y * 0.05) for x, y in ((1, 0), (0.7, 0.7), (0, 1), (-0.7, 0.7), (-1, 0), (-0.7, -0.7), (0, -1), (0.7, -0.7))],
          dark, 0.515)
    anchor = (torso_c + Rb @ V(0, 0, 0.5), Rb @ V(0, 0, 1))
    sc.decals[start:] = [(pts, col, anchor) for pts, col in sc.decals[start:]]


def quad(c, R, x0, y0, x1, y1, z=0.76):
    return np.array([c + R @ V(x, y, z) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))])


def face(sc, hc, R, kind, mouth=0.0, blink=False):
    start = len(sc.decals)
    _face(sc, hc, R, kind, mouth, blink)
    anchor = (hc + R @ V(0, 0, HEAD_R), R @ V(0, 0, 1))
    sc.decals[start:] = [(pts, col, anchor) for pts, col in sc.decals[start:]]


def _face(sc, hc, R, kind, mouth=0.0, blink=False):
    """로블록스 기본 얼굴처럼: 세로 타원 점 눈 + 선 입. mouth>0 이면 말하는 입, blink면 눈 감음."""
    ink = (20, 18, 22)
    add = lambda pts, c=ink, lift=0.012: sc.decals.append((on_head(hc, R, pts, lift), c))
    eye_y, ex = 0.1, 0.19
    if blink or mouth > 0.12:
        # 눈: 깜빡이면 가는 선, 아니면 표정에 맞는 점 눈
        for cx in (-ex, ex):
            if blink:
                add([(cx - 0.07, eye_y - 0.01), (cx + 0.07, eye_y - 0.01), (cx + 0.07, eye_y + 0.02), (cx - 0.07, eye_y + 0.02)])
            elif kind == "shock":
                add(ellipse2d(cx, eye_y + 0.02, 0.07, 0.11))
                add(ellipse2d(cx + 0.02, eye_y + 0.07, 0.022, 0.03), (255, 255, 255), 0.016)
            elif kind == "laugh":
                add(arc2d(cx, eye_y - 0.03, 0.09, 0.08, 0.15, math.pi - 0.15, 0.035))
            else:
                add(ellipse2d(cx, eye_y, 0.055, 0.08))
            if kind in ("sad", "determined") and not blink:
                sgn = -1 if cx < 0 else 1
                hi, lo = (0.28, 0.24) if kind == "sad" else (0.26, 0.21)
                add([(cx - 0.1 * sgn, hi), (cx + 0.08 * sgn, lo), (cx + 0.08 * sgn, lo - 0.03), (cx - 0.1 * sgn, hi - 0.03)])
        if mouth > 0.12:
            h = 0.04 + 0.12 * min(1.0, mouth)
            w = 0.16 if kind != "shock" else 0.1
            add(ellipse2d(0.02 if kind == "smirk" else 0, -0.22, w, h, 14), (110, 25, 35))
            add([(-w * 0.7, -0.22 + h * 0.55), (w * 0.7, -0.22 + h * 0.55), (w * 0.6, -0.22 + h * 0.9), (-w * 0.6, -0.22 + h * 0.9)],
                (250, 250, 250), 0.016)
            return
        # 깜빡임만: 입은 아래 기본 표정대로 (눈은 이미 그림)
        kind = kind + "_mouthonly"
    base = kind.replace("_mouthonly", "")
    eyes = not kind.endswith("_mouthonly")
    kind = base
    if not eyes:
        if kind == "laugh":
            add(ellipse2d(0, -0.2, 0.22, 0.15, 14)[7:] + [(0.22, -0.2)], (110, 25, 35))
            add([(-0.2, -0.2), (0.2, -0.2), (0.17, -0.25), (-0.17, -0.25)], (250, 250, 250), 0.016)
        elif kind == "shock":
            add(ellipse2d(0, -0.24, 0.08, 0.1))
        elif kind == "smirk":
            add(arc2d(0.05, -0.1, 0.2, 0.13, math.pi * 1.15, math.pi * 1.95, 0.04))
        elif kind == "sad":
            add(arc2d(0, -0.36, 0.16, 0.12, math.pi * 0.15, math.pi * 0.85, 0.04))
        elif kind == "determined":
            add([(-0.12, -0.21), (0.12, -0.21), (0.12, -0.25), (-0.12, -0.25)])
        else:
            add(arc2d(0, -0.08, 0.2, 0.15, math.pi * 1.2, math.pi * 1.8, 0.04))
        return
    if kind == "laugh":
        for cx in (-ex, ex):
            add(arc2d(cx, eye_y - 0.03, 0.09, 0.08, 0.15, math.pi - 0.15, 0.035))
        add(ellipse2d(0, -0.2, 0.22, 0.15, 14)[7:] + [(0.22, -0.2)], (110, 25, 35))
        add([(-0.2, -0.2), (0.2, -0.2), (0.17, -0.25), (-0.17, -0.25)], (250, 250, 250), 0.016)
    elif kind == "shock":
        for cx in (-ex, ex):
            add(ellipse2d(cx, eye_y + 0.02, 0.07, 0.11))
            add(ellipse2d(cx + 0.02, eye_y + 0.07, 0.022, 0.03), (255, 255, 255), 0.016)
        add(ellipse2d(0, -0.24, 0.08, 0.1))
    elif kind == "smirk":
        for cx in (-ex, ex):
            add(ellipse2d(cx, eye_y, 0.055, 0.075))
        add(arc2d(0.05, -0.1, 0.2, 0.13, math.pi * 1.15, math.pi * 1.95, 0.04))
    elif kind == "sad":
        for cx in (-ex, ex):
            add(ellipse2d(cx, eye_y - 0.02, 0.055, 0.07))
            sgn = -1 if cx < 0 else 1
            add([(cx - 0.1 * sgn, 0.28), (cx + 0.08 * sgn, 0.24), (cx + 0.08 * sgn, 0.21), (cx - 0.1 * sgn, 0.25)])
        add(arc2d(0, -0.36, 0.16, 0.12, math.pi * 0.15, math.pi * 0.85, 0.04))
    elif kind == "determined":
        for cx in (-ex, ex):
            add(ellipse2d(cx, eye_y, 0.055, 0.075))
            sgn = -1 if cx < 0 else 1
            add([(cx - 0.1 * sgn, 0.26), (cx + 0.08 * sgn, 0.21), (cx + 0.08 * sgn, 0.18), (cx - 0.1 * sgn, 0.23)])
        add([(-0.12, -0.21), (0.12, -0.21), (0.12, -0.25), (-0.12, -0.25)])
    else:  # 기본 미소
        for cx in (-ex, ex):
            add(ellipse2d(cx, eye_y, 0.055, 0.08))
        add(arc2d(0, -0.08, 0.2, 0.15, math.pi * 1.2, math.pi * 1.8, 0.04))


HERO = dict(shirt=(235, 235, 240), pants=(50, 60, 90), hair=(30, 28, 36), hair_style="spiky")
LEADER = dict(shirt=(200, 50, 40), pants=(40, 40, 45), hair=(220, 70, 40), hair_style="spiky")
STUDENT_LOOKS = [
    dict(shirt=(70, 130, 220), pants=(40, 50, 70), hair=(90, 60, 40)),
    dict(shirt=(240, 190, 60), pants=(60, 50, 40), hair=(30, 30, 30), hair_style="long"),
    dict(shirt=(90, 190, 130), pants=(40, 60, 50), hair=(200, 170, 90)),
    dict(shirt=(170, 100, 210), pants=(50, 40, 60), hair=(60, 40, 30), hair_style="long"),
    dict(shirt=(230, 120, 150), pants=(60, 50, 60), hair=(40, 30, 25)),
    dict(shirt=(110, 200, 230), pants=(40, 60, 80), hair=(240, 230, 210)),
    dict(shirt=(150, 150, 160), pants=(50, 50, 55), hair=(120, 80, 50), hair_style="long"),
    dict(shirt=(250, 150, 60), pants=(70, 50, 40), hair=(20, 20, 20)),
]

ORB_WHITE = (255, 250, 235)
ORB_COLORS = [(255, 90, 40), (80, 170, 255), (255, 230, 90)]
ORB_POS = V(0, 5.6, 0)


def props(sc):
    """배경 소품: 벤치, 가로등, 화분, 깃발, 상자 (맵 밀도)."""
    for side in (-1, 1):
        for z in (-18, -6, 6, 18):
            x = side * 19
            sc.box((x, 1.0, z), (1.6, 0.3, 5.2), (160, 95, 52), mat=2)           # 벤치 판
            sc.box((x - side * 0.6, 1.9, z), (0.3, 1.6, 5.2), (160, 95, 52), mat=2)
            for dz in (-2.2, 2.2):
                sc.box((x, 0.45, z + dz), (1.4, 0.9, 0.3), (60, 60, 66))
        for z in (-26, -12, 12, 26):                                       # 가로등
            x = side * 15
            sc.box((x, 4, z), (0.45, 8, 0.45), (52, 54, 60), mat=5)
            sc.box((x, 8.3, z), (1.2, 0.7, 1.2), (255, 236, 190), glow=True)
        for z in (-24, 0, 24):                                             # 화분 + 둥근 나무
            x = side * 28
            sc.box((x, 0.9, z), (2.4, 1.8, 2.4), (196, 112, 70))
            sc.box((x, 2.0, z), (2.0, 0.4, 2.0), (98, 72, 48))
            sc.box((x, 3.6, z), (0.6, 3.2, 0.6), (110, 72, 44))
            sc.box((x, 6.2, z), (3.6, 3.0, 3.6), (75, 151, 75), mat=4)
            sc.box((x, 7.6, z), (2.4, 1.6, 2.4), (90, 168, 88), mat=4)
    for i, col in enumerate(((196, 40, 28), (13, 105, 172), (245, 205, 48), (75, 151, 75))):   # 건물 깃발
        x = -21 + i * 14
        sc.box((x, 13, -27.6), (3.0, 6.5, 0.2), col)
        sc.box((x, 16.4, -27.5), (3.4, 0.3, 0.4), (90, 90, 96))
    for x, z, s_ in ((-12, -22, 1.6), (-10.2, -22.4, 1.3), (11, -23, 1.8), (12.6, -21.6, 1.2)):      # 상자
        sc.box((x, s_ / 2, z), (s_, s_, s_), (186, 140, 88), mat=2)


def hall(sc, orb_color=ORB_WHITE, orb_on=1.0):
    """로블록스 게임 맵 느낌: 밝은 하늘, 회색 베이스플레이트, 단순한 블록 건물."""
    sc.bg_top, sc.bg_bottom = (96, 160, 232), (196, 222, 248)
    sc.vignette = 0.22
    for i in range(-7, 8):
        for j in range(-7, 8):
            v = 1 + 0.06 * math.sin(i * 12.9898 + j * 78.233) * math.cos(i * 4.1 + j * 1.7)
            base_c = ((163, 162, 165), (152, 151, 156)) if STYLE != "anime" else ((226, 216, 198), (208, 196, 178))
            c = tuple(int(x * v) for x in base_c[(i + j) % 2])
            sc.box((i * 6, -0.5, j * 6), (5.98, 1, 5.98), c, mat=1)
    props(sc)
    # 계단 제단 (밝은 블록)
    if STYLE == "anime":   # 대리석 제단 + 금장식
        sc.box((0, 0.5, 0), (8, 1, 8), (236, 232, 224))
        sc.box((0, 1.5, 0), (6, 1, 6), (214, 208, 198))
        sc.box((0, 2.04, 0), (6.1, 0.1, 6.1), (212, 170, 80))
        sc.box((0, 3.0, 0), (2.4, 2.0, 2.4), (90, 70, 120))
        sc.box((0, 4.02, 0), (2.6, 0.12, 2.6), (212, 170, 80))
    else:
        sc.box((0, 0.5, 0), (8, 1, 8), (240, 238, 232), mat=1)
        sc.box((0, 1.5, 0), (6, 1, 6), (52, 142, 64), mat=4)
        sc.box((0, 3.0, 0), (2.4, 2.0, 2.4), (13, 105, 172), mat=1)
    # 뒤쪽 학교 건물
    sc.box((0, 9, -30), (64, 18, 4), (226, 214, 196), mat=3)
    sc.box((0, 18.6, -30), (66, 1.4, 6), (196, 40, 28))
    for i in range(-6, 7):
        for r in (5, 12):
            sc.box((i * 5, r, -27.9), (2.8, 3.0, 0.3), (120, 190, 240), glow=True)
    sc.box((0, 3.5, -27.8), (6, 7, 0.4), (124, 92, 70))
    # 양옆 벽과 기둥
    for side in (-1, 1):
        sc.box((side * 34, 5, -4), (4, 10, 56), (205, 160, 130), mat=3)
        for z in (-24, -12, 0, 12, 24):
            sc.box((side * 24, 4, z), (2, 8, 2), (248, 248, 248), mat=1)
            sc.box((side * 24, 8.4, z), (2.6, 0.8, 2.6), (245, 205, 48))
    # 나무 몇 그루
    for x, z in ((-40, -20), (40, -18), (-44, 10), (44, 14)):
        sc.box((x, 3, z), (1.6, 6, 1.6), (105, 64, 40))
        sc.box((x, 8, z), (6, 5, 6), (75, 151, 75), mat=4)
    # 구슬
    oc = tuple(int(lerp(c0, c, orb_on)) for c0, c in zip((128, 134, 148), orb_color))
    sc.sprites.append((ORB_POS, 1.6, oc, 0.28 * orb_on + 0.05, orb_on > 0.05))
    sc.sprites.append((ORB_POS + V(-0.5, 0.5, 0.9), 0.45, tuple(min(255, c + 60) for c in oc), 0, False))
    if orb_on > 0.05:
        sc.lights.append((ORB_POS, tuple(c * 0.9 for c in orb_color), 0.55 * orb_on))
    # 공중 먼지
    rnd = random.Random(7)
    for _ in range(40):
        sc.sprites.append((V(rnd.uniform(-25, 25), rnd.uniform(2, 20), rnd.uniform(-25, 25)), 0.07,
                           (255, 255, 255), 0, False))


def students(sc, t, mood=None, look_at=None, skip=()):
    """줄 선 학생 8명. mood: None|'murmur'|'laugh'"""
    spots = [(-6, 12), (-2, 12), (2, 12), (6, 12), (-6, 17), (-2, 17), (2, 17), (6, 17)]
    for i, (x, z) in enumerate(spots):
        if i in skip:
            continue
        pose = {}
        yaw = math.pi
        if look_at is not None:
            dx, dz = look_at[0] - x, look_at[1] - z
            yaw = math.atan2(dx, dz)
        if mood == "murmur":
            pose = dict(bob=abs(math.sin(t * 6 + i)) * 0.15, head_yaw=math.sin(t * 2 + i) * 0.4,
                        face="shock" if i % 2 else "neutral")
        elif mood == "laugh":
            pose = dict(bob=abs(math.sin(t * 14 + i)) * 0.35, face="laugh", arm_l=-0.3, arm_r=-0.3)
        character(sc, (x, 0, z), yaw, STUDENT_LOOKS[i % len(STUDENT_LOOKS)], pose)


def fire(sc, hand, strength, t):
    if strength <= 0:
        return
    rnd = random.Random(3)
    for i in range(46):
        life = rnd.uniform(0.5, 0.9)
        age = ((t + rnd.uniform(0, 1)) % life) / life
        off = V(rnd.uniform(-0.35, 0.35), age * 2.4 * strength, rnd.uniform(-0.35, 0.35))
        r = (0.4 - 0.32 * age) * strength
        col = (255, int(lerp(230, 60, age)), int(lerp(120, 10, age)))
        sc.sprites.append((hand + off, r, col, 0.35 * (1 - age) * strength, i % 6 == 0, "fire"))
    sc.lights.append((hand + V(0.6, 0.4, 0.6), (255, 120, 30), 0.8 * strength))


def shake(cam_eye, t, amt):
    return cam_eye + V(math.sin(t * 47) * amt, math.cos(t * 39) * amt, 0)


# ---------- 장면 preset ----------
# 각 함수: (t초, dur초) -> (Scene, Camera)

def p_hall_wide(t, dur):
    k = ease(t / dur)
    sc = Scene(); hall(sc); students(sc, t)
    character(sc, (0, 0, 21.5), math.pi, HERO)
    cam = Camera(lerp(V(0, 24, 52), V(0, 13, 33), k), V(0, 4, 4), fov=52)
    return sc, cam


def p_orb_colors(t, dur):
    k = t / dur
    ci = min(2, int(k * 3))
    sc = Scene(); hall(sc, ORB_COLORS[ci])
    students(sc, t, skip=(1,))
    character(sc, (0, 0, 3.4), math.pi, STUDENT_LOOKS[1], dict(arm_r=-2.4, face="smirk" if ci < 2 else "shock"))
    character(sc, (0, 0, 21.5), math.pi, HERO)
    cam = Camera(lerp(V(-17, 10, 19), V(-14, 9, 15), ease(k)), V(0, 4.5, 5), fov=48)
    return sc, cam


def p_hero_walk(t, dur):
    k = t / dur
    hz = lerp(16, 4.2, ease(k))
    sc = Scene(); hall(sc); students(sc, t, look_at=(0, hz))
    character(sc, (0, 0, hz), math.pi, HERO, dict(swing=math.sin(t * 7) * 0.6 * (1 - k * 0.8)))
    cam = Camera(V(0.0, 8.0, hz + 8.5), V(0, 4.5, hz - 6), fov=50)
    return sc, cam


def p_orb_close(t, dur):
    k = t / dur
    on = 1 - ease((k - 0.25) / 0.35)
    sc = Scene(); hall(sc, ORB_WHITE, orb_on=on)
    character(sc, (0, 0, 3.4), math.pi, HERO, dict(arm_r=-2.3, face="shock" if k > 0.5 else "neutral"))
    sc.lights.append((V(5, 7, 0), (120, 120, 140), 1.0))
    cam = Camera(lerp(V(5.8, 8.2, -5.8), V(4.6, 7.6, -4.4), ease(k)), V(0.6, 5.2, 2.4), fov=50)
    return sc, cam


def p_crowd_orbit(t, dur):
    k = ease(t / dur)
    sc = Scene(); hall(sc, ORB_WHITE, orb_on=0.0)
    students(sc, t, mood="murmur", look_at=(0, 3.4))
    character(sc, (0, 0, 3.4), 0.0, HERO, dict(face="shock"))
    a = lerp(-0.9, 0.7, k)
    eye = V(math.sin(a) * 17, 8, 14 + math.cos(a) * 17)
    cam = Camera(shake(eye, t, 0.08), V(0, 3.5, 11), fov=52)
    return sc, cam


def p_leader_laugh(t, dur):
    k = t / dur
    sc = Scene(); hall(sc, ORB_WHITE, orb_on=0.0)
    students(sc, t, mood="laugh", skip=(2,), look_at=(0, 3.4))
    lp = V(2.5, 0, 8.5)
    yaw = math.atan2(0 - lp[0], 3.4 - lp[2])
    hc = character(sc, lp, yaw, LEADER, dict(face="laugh", bob=abs(math.sin(t * 12)) * 0.25, arm_r=-1.6))
    fwd = rot_y(yaw) @ V(0, 0, 1)
    sc.lights.append((hc + fwd * 4 + V(0, 2, 0), (150, 140, 130), 0.6))
    cam = Camera(hc + fwd * lerp(6.5, 4.8, ease(k)) + V(0.8, 0.3, 0), hc + V(0, -0.2, 0), fov=45)
    return sc, cam


def p_fire_hand(t, dur):
    k = t / dur
    ignite = ease((k - 0.3) / 0.25)
    sc = Scene(); hall(sc, ORB_WHITE, orb_on=0.0)
    students(sc, t, mood="murmur", look_at=(0, 3.4))
    character(sc, (0, 0, 3.4), 0.0, HERO, dict(arm_r=-1.3, face="shock"))
    hand = sc._hand_r
    character(sc, (2.2, 0, 4.4), -2.2, LEADER, dict(arm_l=-1.5, face="smirk" if k < 0.4 else "shock"))
    fire(sc, hand, ignite, t)
    eye = hand + V(-3.5, 1.2, 4.8)
    if 0.3 < k < 0.55:
        eye = shake(eye, t, 0.12)
    cam = Camera(eye, hand + V(0, 0.6, 0), fov=50)
    return sc, cam


def p_hero_face(t, dur):
    k = t / dur
    sc = Scene(); hall(sc, ORB_WHITE, orb_on=0.0)
    character(sc, (0, 0, 3.4), 0.0, HERO, dict(arm_r=-1.3, face="determined"))
    fire(sc, sc._hand_r, 0.9 + 0.1 * math.sin(t * 9), t)
    sc.lights.append((V(0, 6, 8), (110, 110, 140), 1.0))
    cam = Camera(lerp(V(0.8, 5.2, 9.5), V(0.4, 5.0, 7.0), ease(k)), V(0, 4.9, 3.4), fov=42)
    sc.fade = ease((k - 0.72) / 0.28) * 0.85
    return sc, cam


PRESETS = {
    "hall_wide": p_hall_wide, "orb_colors": p_orb_colors, "hero_walk": p_hero_walk,
    "orb_close": p_orb_close, "crowd_orbit": p_crowd_orbit, "leader_laugh": p_leader_laugh,
    "fire_hand": p_fire_hand, "hero_face": p_hero_face,
}


def render_frame(preset, t, dur):
    sc, cam = PRESETS[preset](t, dur)
    return sc.render(cam)
