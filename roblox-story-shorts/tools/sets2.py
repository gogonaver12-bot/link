"""대본 5편용 맵: 도시(street), 폐병원(hospital), 호수(lake), 벙커(bunker) + 움직이는 소품(props)."""
import math, random
import numpy as np
from blockrender import V, rot_y, rot_x, rot_z, lerp, ease


def street(sc, k, t, scene):
    sc.bg_top, sc.bg_bottom = (92, 156, 230), (200, 224, 248)
    sc.vignette = 0.22
    for i in range(-7, 8):
        for j in range(-7, 8):
            road = abs(i) <= 1
            c = (58, 58, 64) if road else ((172, 170, 168) if (i + j) % 2 == 0 else (162, 160, 158))
            sc.box((i * 6, -0.5, j * 6), (5.98, 1, 5.98), c, mat=1)
    for j in range(-7, 8):  # 차선
        sc.box((0, 0.02, j * 6), (0.3, 0.05, 2.6), (240, 220, 80))
    rnd = random.Random(21)
    cols = [(226, 214, 196), (196, 120, 100), (150, 170, 196), (230, 230, 226), (120, 140, 120), (210, 180, 140)]
    for side in (-1, 1):
        for n, z in enumerate(range(-40, 41, 12)):
            h = rnd.choice([14, 18, 24, 30])
            x = side * 22
            col = cols[(n + (side > 0) * 3) % len(cols)]
            sc.box((x, h / 2, z), (12, h, 11), col, mat=3 if n % 2 else 1)
            for fy in range(3, h - 1, 4):
                for fz in (-3, 0, 3):
                    sc.box((x - side * 6.02, fy, z + fz), (0.2, 2.0, 1.8), (140, 190, 235), glow=True)
            sc.box((x - side * 6.05, 1.6, z), (0.25, 3.2, 2.4), (90, 70, 60))
        for z in range(-36, 37, 12):  # 가로수·가로등
            x = side * 12
            sc.box((x, 1.5, z), (0.7, 3, 0.7), (110, 72, 44), mat=2)
            sc.box((x, 4.4, z), (3.2, 3.0, 3.2), (75, 151, 75), mat=4)
            sc.box((side * 9.5, 4, z + 6), (0.4, 8, 0.4), (52, 54, 60), mat=5)
            sc.box((side * 9.5, 8.2, z + 6), (1.0, 0.6, 1.0), (255, 236, 190), glow=True)
    for x, z, col in ((-3.2, -14, (196, 40, 28)), (3.2, 34, (13, 105, 172)), (-3.2, 22, (245, 205, 48))):  # 자동차
        sc.box((x, 1.0, z), (2.6, 1.4, 5.0), col)
        sc.box((x, 2.1, z - 0.3), (2.3, 1.0, 2.8), (150, 200, 235), glow=False)
        for dz in (-1.7, 1.7):
            for dx in (-1.3, 1.3):
                sc.box((x + dx, 0.45, z + dz), (0.4, 0.9, 0.9), (30, 30, 32))
    sc.lights.append((V(-20, 30, 20), (255, 245, 220), 0.0))


def hospital(sc, k, t, scene):
    red = scene.get("red_at") is not None and k >= scene["red_at"]
    sc.bg_top, sc.bg_bottom = (8, 8, 12), (16, 14, 18)
    sc.vignette = 0.5
    sc.env = dict(sun_int=0.15, sky_int=0.12, gnd_int=0.06, sky_col=(90, 100, 120), fog_col=(10, 10, 14),
                  fog_start=6, fog_den=0.09, ao=0.4, exposure=1.0)
    for j in range(-10, 11):
        for i in (-1, 0, 1):
            c = (120, 128, 120) if (i + j) % 2 == 0 else (104, 112, 106)
            sc.box((i * 4.4, -0.5, j * 4.4), (4.38, 1, 4.38), c, mat=1)
    for side in (-1, 1):
        x = side * 6.6
        sc.box((x, 6, 0), (1, 13, 92), (150, 160, 150), mat=1)
        sc.box((x - side * 0.05, 0.8, 0), (1.05, 1.6, 92), (80, 96, 90))
        for jz in range(-8, 9):
            z = jz * 5 + (2.5 if side > 0 else 0)
            ang = 0.0
            if scene.get("doors_rattle") and k > scene["doors_rattle"]:
                ang = 0.5 * max(0.0, math.sin(t * 9 + jz * 1.7)) ** 3
            R = rot_y(side * ang)
            hinge = V(x - side * 0.6, 3.3, z - 1.2)
            sc.box(hinge + R @ V(0, 0, 1.2), (0.25, 6.0, 2.4), (96, 84, 70), R, mat=2)
    sc.box((0, 12.7, 0), (16, 0.6, 92), (110, 114, 110))
    for j in range(-8, 9):
        z = j * 6
        on = 1.0
        if scene.get("flicker"):
            on = 1.0 if math.sin(t * 23 + j * 3.1) + math.sin(t * 7.3 + j) > -0.6 else 0.0
        col = (255, 40, 30) if red else (220, 235, 255)
        sc.box((0, 12.3, z), (2.4, 0.2, 1.0), tuple(int(c * (0.25 + 0.75 * on)) for c in col), glow=True)
        if on > 0.5 and abs(z) < 26:
            sc.lights.append((V(0, 11.5, z), col, 0.7 if red else 0.5))
    if scene.get("mirror"):  # 복도 끝 큰 거울(유리판)
        mz = scene["mirror"]
        for x, y, w, h in ((-4.6, 5.5, 0.6, 11), (4.6, 5.5, 0.6, 11), (0, 0.3, 9.8, 0.6), (0, 10.8, 9.8, 0.6)):
            sc.box((x, y, mz), (w, h, 0.6), (70, 56, 44), mat=2)   # 액자 틀
        sc.box((0, 5.5, mz - 2.6), (8.6, 10.4, 0.3), (24, 26, 32), mat=5)   # 거울 속 어둠
        for side in (-1, 1):
            sc.box((side * 4.4, 5.5, mz - 1.3), (0.2, 10.4, 2.6), (30, 32, 38), mat=5)


def lake(sc, k, t, scene):
    sc.bg_top, sc.bg_bottom = (110, 170, 238), (220, 236, 250)
    sc.vignette = 0.2
    sc.env = dict(fog_col=(210, 225, 240), fog_start=45, fog_den=0.01)
    for i in range(-9, 10):  # 물 (일렁임)
        for j in range(-12, 3):
            w = 0.12 * math.sin(t * 1.6 + i * 0.9 + j * 1.3)
            c = (52, 128, 196) if (i + j) % 2 == 0 else (46, 118, 186)
            sc.box((i * 6, -0.6 + w, j * 6 - 6), (6.02, 1, 6.02), c, mat=0)
    for i in range(-9, 10):  # 땅
        for j in range(3, 9):
            sc.box((i * 6, -0.2, j * 6 - 6), (5.98, 1, 5.98), (90, 160, 80), mat=4)
    for z in range(-2, 11, 2):  # 나무 선착장
        sc.box((0, 0.6, -z * 0.9 + 8), (4.2, 0.3, 1.7), (150, 100, 60), mat=2)
    for x, z in ((-30, 22), (-18, 28), (20, 26), (34, 20), (-40, -40), (40, -44)):
        sc.box((x, 3, z), (1.4, 6, 1.4), (105, 64, 40), mat=2)
        sc.box((x, 8, z), (6, 5, 6), (64, 140, 70), mat=4)
    hr = random.Random(5)
    for n in range(-6, 7):  # 먼 언덕 (높이가 다른 여러 덩어리 + 나무)
        x = n * 14 + hr.uniform(-3, 3)
        h = hr.choice([6, 9, 12, 15])
        sc.box((x, h / 2 - 1, -82 + hr.uniform(-4, 4)), (16, h, 14), (84 + hr.randint(-8, 8), 146, 84), mat=4)
        sc.box((x + 3, h + 2, -80), (4, 4, 4), (58, 128, 64), mat=4)


def bunker(sc, k, t, scene):
    alarm = scene.get("alarm", False)
    dark = scene.get("power_off") is not None and k >= scene["power_off"]
    sc.bg_top, sc.bg_bottom = (10, 10, 12), (18, 18, 20)
    sc.vignette = 0.45
    sc.env = dict(sun_int=0.0, sky_int=0.25 if not dark else 0.04, gnd_int=0.12 if not dark else 0.02,
                  sky_col=(150, 160, 175), fog_col=(12, 12, 14), fog_start=14, fog_den=0.05, ao=0.45)
    for i in range(-3, 4):
        for j in range(-4, 5):
            sc.box((i * 5, -0.5, j * 5), (4.96, 1, 4.96), (92, 96, 100), mat=5)
    for side in (-1, 1):
        sc.box((side * 16, 7, 0), (1, 14, 46), (110, 114, 118), mat=5)
        sc.box((0, 7, side * 22), (34, 14, 1), (104, 108, 112), mat=5)
        for z in range(-18, 19, 6):
            sc.box((side * 15.4, 7, z), (0.4, 14, 0.8), (70, 72, 76), mat=5)
    sc.box((0, 14.2, 0), (34, 0.6, 46), (70, 72, 76), mat=5)
    for x, z in ((-11, -16), (-12.5, -13), (11, 15), (12.6, 12)):   # 상자
        sc.box((x, 1.1, z), (2.2, 2.2, 2.2), (120, 110, 70), mat=2)
    mon = scene.get("monitor")
    if mon is not None:
        warn = k >= mon
        sc.box((0, 7.5, -21.3), (12, 6.5, 0.4), (200, 30, 30) if warn else (40, 90, 140), glow=True)
        if warn:
            for dx, dy, w, h in ((-1.2, 0.6, 1.0, 1.0), (1.2, 0.6, 1.0, 1.0), (0, -0.9, 2.6, 0.5)):
                sc.box((dx, 7.5 + dy, -21.05), (w, h, 0.2), (20, 10, 10), glow=True)
    if not dark:
        for x in (-8, 8):
            for z in (-14, 0, 14):
                sc.box((x, 13.7, z), (3, 0.3, 1.2), (230, 240, 255), glow=True)
                sc.lights.append((V(x, 12.5, z), (230, 240, 255), 0.55))
    if alarm or dark:   # 회전 경광등
        for x, z in ((-14, -20), (14, -20)):
            a = t * 6
            sc.box((x, 12, z + 1), (1.2, 1.2, 1.2), (255, 40, 20), glow=True)
            sc.lights.append((V(x + math.cos(a) * 6, 9, z + 6 + math.sin(a) * 6), (255, 40, 20), 1.6))
    vent = scene.get("vent")
    if vent:
        for z in range(-6, 7, 2):
            sc.box((0, 8, z), (3.4, 0.2, 2.0), (120, 124, 128), mat=5)
            sc.box((0, 11, z), (3.4, 0.2, 2.0), (120, 124, 128), mat=5)
            sc.box((-1.8, 9.5, z), (0.2, 3.2, 2.0), (110, 114, 118), mat=5)
            sc.box((1.8, 9.5, z), (0.2, 3.2, 2.0), (110, 114, 118), mat=5)


def town(sc, k, t, scene):
    """'이 마을은' 형식용 거리: 해 질 녘 낮은 해(긴 그림자) 또는 밤(가로등 불빛)."""
    street(sc, k, t, scene)
    sc.lights[:] = [l for l in sc.lights if l[2] > 0]
    mode = scene.get("time", "dusk")
    if mode == "night":
        sc.bg_top, sc.bg_bottom = (10, 14, 34), (40, 46, 86)
        sc.env = dict(sun_dir=(-0.5, 0.55, 0.4), sun_col=(150, 170, 255), sun_int=0.35, sky_col=(40, 50, 90), sky_int=0.28,
                      gnd_col=(30, 30, 40), gnd_int=0.12, fog_col=(18, 20, 40), fog_start=26, fog_den=0.03, exposure=1.15)
        for side in (-1, 1):
            for z in range(-36, 37, 12):
                on = 1.0
                if scene.get("flicker") and abs(z + 6) < 14:
                    on = 1.0 if math.sin(t * 19 + z) + math.sin(t * 6.1 + side) > -0.5 else 0.15
                if abs(z) < 40:
                    sc.lights.append((V(side * 9.5, 7.6, z + 6), (255, 214, 150), 0.9 * on))
        sc.vignette = 0.34
    else:
        sc.bg_top, sc.bg_bottom = (96, 110, 180), (255, 176, 120)
        sc.env = dict(sun_dir=(0.86, 0.24, 0.45), sun_col=(255, 190, 130), sun_int=2.5, sky_col=(170, 150, 175), sky_int=0.6,
                      gnd_col=(120, 100, 90), gnd_int=0.35, fog_col=(245, 190, 150), fog_start=34, fog_den=0.014, exposure=1.05)
        sc.vignette = 0.26
    if scene.get("lamp_red") is not None:   # 가로등이 빨갛게 바뀜
        m = min(1.0, max(0.0, (k - scene["lamp_red"]) / 0.15))
        off = scene.get("lamp_off") or []
        for side in (-1, 1):
            for z in range(-36, 37, 12):
                if [side, z] in off:
                    sc.box((side * 9.5, 8.2, z + 6), (1.12, 0.7, 1.12), (30, 28, 30))
                    continue
                c = tuple(int(a * (1 - m) + b * m) for a, b in zip((255, 236, 190), (255, 40, 30)))
                sc.box((side * 9.5, 8.2, z + 6), (1.1, 0.68, 1.1), c, glow=True)
        sc.lights[:] = [(p, tuple(int(a * (1 - m) + b * m) for a, b in zip(col, (255, 50, 40))), st * (1 + 0.4 * m))
                        for p, col, st in sc.lights if not any(abs(p[0] - sd * 9.5) < 0.1 and abs(p[2] - (zz + 6)) < 0.1 for sd, zz in off)]
        sc.bg_bottom = tuple(int(a * (1 - 0.5 * m) + b * 0.5 * m) for a, b in zip(sc.bg_bottom, (120, 20, 20)))
    if scene.get("life", True):   # 화면 채우기: 벤치·표지판·화분·자전거 + 멀리 지나가는 사람 + 밤 빛 알갱이
        rnd = random.Random(7)
        for side in (-1, 1):
            for z in range(-30, 31, 12):
                sc.box((side * 13.6, 0.55, z + 3), (1.0, 0.25, 3.0), (120, 84, 52), mat=2)          # 벤치
                sc.box((side * 13.6, 1.1, z + 3 - side * 0.0), (0.2, 0.9, 3.0), (110, 76, 46), mat=2)
                sc.box((side * 13.6, 0.5, z - 3), (0.9, 1.0, 0.9), (170, 90, 60), mat=1)               # 화분
                sc.box((side * 13.6, 1.25, z - 3), (1.1, 0.7, 1.1), (70, 150, 70), mat=4)
            for z in (-18, 6, 30):
                sc.box((side * 10.6, 2.0, z), (0.18, 4.0, 0.18), (60, 62, 68), mat=5)                  # 표지판
                sc.box((side * 10.6, 3.8, z), (0.12, 1.0, 1.8), (40, 120, 200) if side > 0 else (210, 160, 40))
        for i in range(scene.get("walkers", 4)):   # 멀리 지나가는 사람(실루엣 크기의 블록 사람)
            side = -1 if i % 2 else 1
            zz = ((t * (1.6 + 0.3 * i) + i * 11) % 60) - 30
            x = side * 15.0; zz = zz if side > 0 else -zz
            col = [(200, 80, 70), (70, 120, 200), (230, 200, 90), (90, 170, 110), (180, 110, 200)][i % 5]
            sw = math.sin(t * 8 + i) * 0.35
            sc.box((x, 3.05, zz), (1.0, 1.3, 0.6), col)                         # 몸
            sc.box((x, 4.15, zz), (0.8, 0.8, 0.8), (245, 205, 160))            # 머리
            sc.box((x, 1.2, zz + sw), (0.45, 1.4, 0.5), (50, 50, 60))          # 다리
            sc.box((x, 1.2, zz - sw), (0.45, 1.4, 0.5), (50, 50, 60))
        if mode == "night":
            for i in range(36):   # 떠다니는 빛 알갱이
                a = rnd.random() * 6.28
                p0 = V(rnd.uniform(-14, 14), rnd.uniform(1, 9), rnd.uniform(-20, 20))
                p0 = p0 + V(math.sin(t * 0.6 + a) * 0.8, math.sin(t * 0.9 + a * 2) * 0.5, math.cos(t * 0.5 + a) * 0.8)
                sc.sprites.append((p0, 0.07, (255, 220, 160), 0.5, True))
    if scene.get("red_sky"):
        m = min(1.0, max(0.0, (k - scene["red_sky"]) / 0.25))
        sc.bg_top = tuple(int(a * (1 - m) + b * m) for a, b in zip(sc.bg_top, (90, 6, 10)))
        sc.bg_bottom = tuple(int(a * (1 - m) + b * m) for a, b in zip(sc.bg_bottom, (200, 30, 24)))
    if scene.get("clock"):   # 광장 시계탑
        cx, cz = scene["clock"]
        sc.box((cx, 9, cz), (4.2, 18, 4.2), (150, 120, 100), mat=1)
        sc.box((cx, 19, cz), (5.0, 2.2, 5.0), (90, 60, 50), mat=2)
        sc.box((cx, 14.5, cz + 2.15), (3.0, 3.0, 0.2), (255, 246, 210), glow=True)
        a = -math.pi / 2 + 0.02 * k if not scene.get("clock_strike") else -math.pi / 2
        for ln, w in ((1.2, 0.22), (0.85, 0.3)):
            sc.box((cx + math.cos(a) * ln / 2, 14.5 + math.sin(-a) * ln / 2, cz + 2.3), (0.12 if ln > 1 else 0.16, ln, 0.06),
                   (30, 26, 26), rot_z(a + math.pi / 2))
    if scene.get("mirror"):  # 길가에 세운 큰 거울 (x, z, 각도)
        mx, mz, yaw = scene["mirror"]
        R = rot_y(math.radians(yaw))
        c = V(mx, 0, mz)
        for x, y, w, h in ((-2.3, 3.4, 0.4, 6.8), (2.3, 3.4, 0.4, 6.8), (0, 0.2, 5.0, 0.4), (0, 6.6, 5.0, 0.4)):
            sc.box(c + R @ V(x, y, 0), (w, h, 0.5), (92, 64, 40), R, mat=2)
        mg = scene.get("mirror_glow")
        glass = {None: (22, 24, 32), False: (22, 24, 32), "empty": (104, 112, 140)}.get(mg, (120, 14, 18))
        sc.box(c + R @ V(0, 3.4, -1.7), (4.4, 6.4, 0.1), glass, R, mat=5, glow=bool(mg) and mg != "empty")   # 거울 속 어둠
        for x in (-2.15, 2.15):
            sc.box(c + R @ V(x, 3.4, -0.85), (0.1, 6.4, 1.7), (28, 30, 38), R, mat=5)
        sc.box(c + R @ V(0, 6.55, -0.85), (4.4, 0.1, 1.7), (28, 30, 38), R, mat=5)
    if scene.get("cover_windows"):   # 창문을 검게 칠한 마을
        for side in (-1, 1):
            for z in range(-40, 41, 12):
                for fy in (3, 7, 11):
                    for fz in (-3, 0, 3):
                        sc.box((side * 22 - side * 6.15, fy, z + fz), (0.3, 2.1, 1.9), (18, 18, 22), mat=1)


SETS = {"street": street, "town": town, "hospital": hospital, "lake": lake, "bunker": bunker}


def props(sc, items, k, t):
    for p in items:
        pos = V(*p["pos"])
        if p.get("to"):
            s0, s1 = p.get("span", [0.0, 1.0])
            pos = lerp(pos, V(*p["to"]), ease((k - s0) / max(0.01, s1 - s0)))
        if p.get("orbit"):
            cx, cz, r, sp = p["orbit"]
            a = t * sp + p.get("phase", 0.0)
            pos = V(cx + math.cos(a) * r, pos[1], cz + math.sin(a) * r)
        if p.get("bob"):
            pos = pos + V(0, p["bob"] * math.sin(t * 2.2 + p.get("phase", 0.0)), 0)
        if p.get("show_at") is not None and k < p["show_at"]:
            continue
        if p.get("hide_at") is not None and k >= p["hide_at"]:
            continue
        R = rot_y(p.get("yaw", 0.0) + t * p.get("spin", 0.0))
        if p.get("orbit"):
            R = rot_y(-(t * p["orbit"][3] + p.get("phase", 0.0)))
        kind = p.get("kind", "box")
        col = tuple(p.get("color", (200, 200, 200)))
        if kind == "boat":
            sc.box(pos, (2.8, 1.0, 6.0), col, R)
            sc.box(pos + R @ V(0, 0.9, -1.0), (2.2, 1.0, 2.0), (240, 240, 240), R)
            sc.box(pos + R @ V(0, 0.1, 3.2), (1.6, 0.6, 0.8), col, R)
        elif kind == "chest":
            sc.box(pos, (2.4, 1.6, 1.6), (150, 100, 40), R, mat=2)
            sc.box(pos + R @ V(0, 0.9, 0), (2.5, 0.5, 1.7), (212, 170, 60), R, glow=p.get("glow", False))
            sc.box(pos + R @ V(0, 0.3, 0.82), (0.4, 0.5, 0.1), (255, 220, 80), R, glow=True)
        elif kind == "rod":
            sc.box(pos, (0.12, 4.0, 0.12), (120, 80, 40), R @ rot_x(-0.6), mat=2)
        else:
            sc.box(pos, tuple(p.get("size", (1, 1, 1))), col, R, glow=p.get("glow", False), mat=p.get("mat", 0))
        if p.get("light"):
            sc.lights.append((pos + V(0, 1, 0), col, p["light"]))
