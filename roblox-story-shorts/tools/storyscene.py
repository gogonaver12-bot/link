"""장면 설명(JSON) -> 3D 블록 장면. 새 에피소드는 JSON만 쓰면 그려집니다.

scene 예시:
{
  "set": "hall" | "corridor" | "yard",
  "orb": {"color": "white", "to": "off", "at": 0.4},          # hall 전용 큰 구슬
  "cast": [
    {"who": "hero", "at": [0, 4], "face_to": "leader", "pose": "walk", "walk_to": [0, 2],
     "face": "shock", "face2": "determined", "face_at": 0.5,
     "orb": "clear", "orb_to": "fire", "orb_at": 0.5, "fx": "fire_hand", "fx_at": 0.4}
  ],
  "crowd": {"layout": "line|ring|walls|none", "mood": "none|murmur|laugh|shock", "look_at": "hero"},
  "cam": {"shot": "wide|medium|close|chest|hand|ots|low|bigorb", "on": "hero", "to": "leader",
          "side": -1|0|1, "push": true, "orbit": false, "shake": [0.4, 0.6]},
  "fade_out": true
}
"""
import math
import random
import numpy as np
import sets2
try:   # 애니메이터(영상 전용 움직임 모듈, tools/animator) — 장면 JSON에 "animator": true 인 편만 씀
    import os as _os, sys as _sys
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "animator"))
    from adapters import roblox_pose as _ANIM
except Exception:
    _ANIM = None
from blockrender import (Scene, Camera, V, rot_y, lerp, ease, character, fire, hall, shake,
                         ORB_POS, STUDENT_LOOKS)

ELEMENT = {  # (색, 빛 세기)
    "clear": ((200, 215, 230), 0.0), "fire": ((255, 110, 40), 0.9), "ice": ((110, 195, 255), 0.9),
    "wind": ((215, 245, 235), 0.5), "water": ((60, 140, 255), 0.6), "light": ((255, 240, 205), 0.35),
    "dim": ((80, 120, 150), 0.1), "white": ((255, 250, 235), 0.9), "off": ((70, 72, 80), 0.0),
}

ROSTER = {
    "hero": dict(shirt=(232, 226, 214), pants=(62, 82, 122), hair=(22, 20, 26), hair_style="short", orb="clear"),
    "leader": dict(shirt=(190, 52, 46), trim=(222, 182, 80), pants=(38, 36, 40), hair=(215, 75, 45),
                   hair_style="spiky", orb="fire"),
    "seori": dict(shirt=(214, 186, 124), trim=(60, 58, 80), pants=(40, 38, 48), skirt=(48, 52, 78),
                  hair=(228, 230, 238), hair_style="long", orb="ice"),
    "hajun": dict(shirt=(150, 150, 156), pants=(36, 36, 40), hair=(34, 30, 30), glasses=True, orb="light"),
    "teacher": dict(shirt=(58, 78, 70), trim=(200, 200, 205), pants=(40, 44, 44), hair=(172, 172, 176)),
}
ROSTER.update({
    "newbie": dict(shirt=(150, 150, 156), pants=(70, 90, 130), hair=(40, 34, 30), hair_style="short", no_jacket=True, orb=None),
    "rich1": dict(shirt=(240, 200, 60), trim=(255, 240, 160), pants=(30, 30, 34), hair=(250, 250, 250), hair_style="spiky",
                  hat=(30, 30, 34), orb=None, tie=(20, 20, 20)),
    "rich2": dict(shirt=(160, 60, 200), trim=(240, 200, 255), pants=(30, 30, 34), hair=(230, 120, 170), hair_style="long",
                  orb=None, tie=(255, 215, 0)),
    "hero2": dict(shirt=(60, 70, 90), pants=(40, 44, 54), hair=(26, 24, 30), hair_style="short", no_jacket=True, orb=None),
    "fisher": dict(shirt=(120, 96, 70), pants=(64, 72, 96), hair=(70, 50, 36), hair_style="short", no_jacket=True, orb=None,
                   hat=(150, 120, 70)),
    "ranker": dict(shirt=(30, 150, 220), trim=(250, 250, 250), pants=(240, 240, 240), hair=(250, 210, 60), hair_style="spiky", orb=None),
    "survivor": dict(shirt=(110, 120, 90), pants=(60, 64, 50), hair=(36, 30, 26), hair_style="short", no_jacket=True, orb=None),
    "friend": dict(shirt=(150, 70, 50), pants=(50, 50, 56), hair=(150, 90, 40), hair_style="spiky", no_jacket=True, orb=None),
    "medic": dict(shirt=(236, 236, 240), trim=(200, 40, 40), pants=(220, 220, 226), hair=(60, 50, 44), hair_style="bun", no_jacket=True,
                  orb=None, glasses=True),
    "monster": dict(shirt=(30, 30, 34), pants=(24, 24, 28), hair=(12, 12, 14), hair_style="short", skin=(90, 96, 100), no_jacket=True, orb=None),
})
for i, lk in enumerate(STUDENT_LOOKS):
    d = dict(lk); d["orb"] = ["water", "wind", "light", "fire", "water", "wind", "ice", "water"][i % 8]
    ROSTER[f"s{i}"] = d


def mix_orb(a, b, k):
    ca, ga = ELEMENT[a]; cb, gb = ELEMENT[b]
    return (tuple(lerp(x, y, k) for x, y in zip(ca, cb)), lerp(ga, gb, k))


# ---------- 배경 ----------
def corridor(sc):
    sc.bg_top, sc.bg_bottom = (180, 200, 225), (225, 220, 210)
    for j in range(-10, 11):
        for i in (-1, 0, 1):
            c = (196, 168, 128) if (i + j) % 2 == 0 else (184, 156, 118)
            sc.box((i * 4.4, -0.5, j * 4.4), (4.4, 1, 4.4), c)
    for side in (-1, 1):
        x = side * 7.2
        sc.box((x, 6, 0), (1, 13, 90), (232, 226, 212))
        sc.box((x - side * 0.05, 0.6, 0), (1.05, 1.2, 90), (150, 120, 90))
        for j in range(-8, 9):
            z = j * 5
            if side < 0:
                sc.box((x + 0.55, 6.5, z), (0.1, 4.5, 3.4), (170, 215, 250), glow=True)
            else:
                sc.box((x - 0.6, 3.3, z), (0.4, 6.0, 2.2), (90, 120, 160))
                sc.box((x - 0.82, 4.5, z + 0.6), (0.05, 0.6, 0.15), (60, 70, 90))
    sc.box((0, 12.7, 0), (16, 0.6, 90), (240, 238, 232))
    for j in range(-8, 9):
        sc.sprites.append((V(0, 12.2, j * 6), 0.6, (255, 250, 230), 0.25, True))


def yard(sc):
    sc.bg_top, sc.bg_bottom = (120, 175, 240), (215, 230, 245)
    for i in range(-7, 8):
        for j in range(-7, 8):
            c = (110, 175, 95) if (i + j) % 2 == 0 else (100, 165, 88)
            sc.box((i * 5, -0.5, j * 5), (5, 1, 5), c)
    sc.box((0, 9, -34), (60, 18, 8), (232, 222, 200))
    for i in range(-5, 6):
        for r in (5, 11):
            sc.box((i * 5, r, -29.9), (2.6, 2.6, 0.2), (150, 200, 240), glow=True)
    sc.box((0, 18.6, -34), (62, 1.2, 9), (170, 80, 70))
    rnd = random.Random(11)
    for x, z in ((-24, -16), (22, -18), (-28, 6), (27, 8), (-14, -24), (12, -25)):
        sc.box((x, 2.5, z), (1.2, 5, 1.2), (120, 85, 60))
        for _ in range(3):
            sc.box((x + rnd.uniform(-1, 1), 6 + rnd.uniform(0, 2), z + rnd.uniform(-1, 1)),
                   (3.6, 3.0, 3.6), (70 + rnd.randint(0, 30), 140 + rnd.randint(0, 30), 70))
    sc.lights.append((V(-20, 30, 20), (255, 245, 220), 0.0))


def crowd(sc, spec, t, positions):
    layout = spec.get("layout", "none")
    if layout == "none":
        return
    mood = spec.get("mood", "none")
    if layout == "line":
        spots = [(-6, 12), (-2, 12), (2, 12), (6, 12), (-6, 17), (-2, 17), (2, 17), (6, 17)]
    elif layout == "ring":
        spots = [(math.cos(a) * 9, 4 + math.sin(a) * 9) for a in np.linspace(0.3, math.pi - 0.3, 7)] + \
                [(math.cos(a) * 11, 4 - math.sin(a) * 7) for a in np.linspace(0.6, math.pi - 0.6, 3)]
    else:  # walls (복도 양옆)
        spots = [(-5.2, -6), (5.0, -3), (-5.0, 3), (5.2, 7), (-5.3, 10), (5.1, -9), (-5.1, -12), (5.0, 13)]
    target = positions.get(spec.get("look_at", "hero"), V(0, 0, 3))
    for i, (x, z) in enumerate(spots):
        yaw = math.atan2(target[0] - x, target[2] - z)
        pose = {}
        if mood == "murmur":
            pose = dict(bob=abs(math.sin(t * 6 + i)) * 0.12, head_yaw=math.sin(t * 2 + i) * 0.35,
                        face="shock" if i % 2 else "neutral")
        elif mood == "laugh":
            pose = dict(bob=abs(math.sin(t * 13 + i)) * 0.3, face="laugh", arm_l=-0.3, arm_r=-0.3)
        elif mood == "shock":
            pose = dict(face="shock", arm_l=-0.5, arm_r=-0.5)
        pose["t"] = t; pose["phase"] = i * 0.9
        pose["orb"] = ELEMENT[spec.get("orb") or ROSTER[f"s{i % 8}"]["orb"]]
        if spec.get("turn_at") is not None:  # 하나씩 고개 돌리기
            tk = ease((t / max(0.01, spec.get("dur", 2.0)) - spec["turn_at"] - i * 0.06) / 0.15)
            yaw = lerp(yaw + math.pi * 0.5 * (1 if i % 2 else -1), yaw, tk)
        character(sc, (x, 0, z), yaw, ROSTER[f"s{i % 8}"], pose)


# ---------- 배역 ----------
CUR_SET = ["hall"]
HANDHELD = 0.06


def ground_y(x, z):
    """홀 제단 계단 위에 서면 그 높이에 발을 둠."""
    if CUR_SET[0] != "hall":
        return 0.0
    if abs(x) < 3.0 and abs(z) < 3.0:
        return 2.0
    if abs(x) < 4.0 and abs(z) < 4.0:
        return 1.0
    return 0.0


def resolve_xy(c, k, anim=None):
    at = V(c["at"][0], 0, c["at"][1])
    if c.get("walk_to") is not None:
        to = V(c["walk_to"][0], 0, c["walk_to"][1])
        ws, we = c.get("walk_span", [0.0, 0.8])
        if anim is not None and _ANIM is not None:   # 애니메이터: 속도 램프를 적분한 실제 이동(발 미끄럼 없음)
            at = lerp(at, to, _ANIM.walk_fraction(c, anim[0], anim[1]))
        else:
            at = lerp(at, to, ease((k - ws) / max(0.01, we - ws)))
    at[1] = c.get("y", ground_y(at[0], at[2]))
    if c.get("jump"):   # [시작 k, 높이]: 뛰어올라 공중에 멈춤
        j0, hgt = c["jump"][:2]
        at[1] += hgt * ease((k - j0) / 0.18)
    return at


def pose_for(c, t, k):
    pose = {}
    kind = c.get("pose", "stand")
    if kind == "walk":
        ws, we = c.get("walk_span", [0.0, 0.8])
        moving = ws <= k <= we
        pose["swing"] = math.sin(t * 7) * 0.6 if moving else 0.0
    elif kind == "raise":
        pose["arm_r"] = -2.3
    elif kind == "point":
        pose["arm_r"] = -1.55
    elif kind == "touch":
        pose["arm_r"] = -1.4
    elif kind == "look_hand":
        pose["arm_r"] = -1.3
    elif kind == "laugh":
        pose.update(bob=abs(math.sin(t * 12)) * 0.25, arm_r=-0.35, arm_l=-0.35)
    elif kind == "cross":
        pose.update(arm_r=-1.0, arm_l=-1.0, arm_r_out=-0.35, arm_l_out=-0.35)
    elif kind == "shove":
        hit = c.get("hit_at", 0.45)
        thrust = ease((k - hit + 0.12) / 0.12) * (1 - ease((k - hit - 0.25) / 0.3))
        pose.update(arm_r=lerp(-0.6, -1.6, thrust), arm_l=lerp(-0.6, -1.6, thrust))
    elif kind == "stagger":
        pose.update(arm_r=-0.6, arm_l=-0.6, arm_r_out=0.6, arm_l_out=0.6)
    elif kind == "hold":
        pose["arm_r"] = -1.2
    elif kind == "run":
        pose["swing"] = math.sin(t * 13) * 1.0
        pose["body_pitch"] = 0.18
    elif kind == "crawl":
        pose["swing"] = math.sin(t * 11) * 0.7
        pose["body_pitch"] = 1.15
    elif kind == "lie":
        pose["body_pitch"] = -1.45
    elif kind == "raise_item":
        pose["arm_r"] = -2.9
    elif kind == "wave":
        pose["arm_r"] = -2.7; pose["arm_r_out"] = 0.3 + 0.3 * math.sin(t * 8)
    elif kind == "tremble":
        pose["bob"] = 0.05 * math.sin(t * 40); pose["head_yaw"] = 0.15 * math.sin(t * 31)
        pose["arm_r"] = -0.6 + 0.4 * math.sin(t * 27); pose["arm_l"] = -0.6 + 0.4 * math.sin(t * 23)
    elif kind == "sit":
        pose["sit"] = True
    elif kind == "dance":
        pose["bob"] = abs(math.sin(t * 6)) * 0.3; pose["arm_r"] = -2.4 + 0.6 * math.sin(t * 6); pose["arm_l"] = -2.4 - 0.6 * math.sin(t * 6)
    face = c.get("face", "neutral")
    if c.get("face2") and k >= c.get("face_at", 0.5):
        face = c["face2"]
    pose["face"] = face
    pose["t"] = t; pose["phase"] = (sum(map(ord, c["who"])) % 100) / 16.0
    if c.get("glow_eyes") is not None and k >= c["glow_eyes"]:
        pose["glow_eyes"] = tuple(c.get("eye_color", (255, 30, 30)))
    if c.get("item"):
        pose["item"] = c["item"]
    tk = c.get("talk")  # [시작k, 끝k] 동안 입 움직임 + 고개 끄덕임
    if tk and tk[0] <= k <= tk[1]:
        env = c.get("talk_env")
        if env:
            i = int((k - tk[0]) / max(1e-6, tk[1] - tk[0]) * (len(env) - 1))
            m = env[max(0, min(len(env) - 1, i))]
        else:
            m = max(0.0, math.sin(t * 25.0) * 0.6 + math.sin(t * 9.3) * 0.5)
        pose["mouth"] = m
        pose["head_pitch"] = pose.get("head_pitch", 0.0) + 0.07 * m
        pose["head_yaw"] = pose.get("head_yaw", 0.0) + 0.04 * math.sin(t * 3.1)
    orb = c.get("orb", ROSTER.get(c["who"], {}).get("orb"))
    if orb:
        if c.get("orb_to"):
            oa = c.get("orb_at", 0.5)
            m = ease((k - oa) / 0.18)
            col, glow = mix_orb(orb, c["orb_to"], m)
        else:
            col, glow = ELEMENT[orb]
        if c.get("fx") == "orb_flicker" and k >= c.get("fx_at", 0.3):
            glow *= 0.35 + 0.35 * abs(math.sin(t * 9))
            col = tuple(v * (0.6 + 0.4 * abs(math.sin(t * 9))) for v in col)
        pose["orb"] = (col, glow)
    return pose


def ice_burst(sc, center, strength, t):
    if strength <= 0:
        return
    rnd = random.Random(5)
    for i in range(36):
        a = rnd.uniform(0, math.tau)
        r = (1.2 + rnd.uniform(0, 4.5)) * strength
        h = rnd.uniform(0.2, 2.5) * strength
        sc.box(center + V(math.cos(a) * r, h / 2 - 0.1, math.sin(a) * r), (0.4, h, 0.4),
               (170, 225, 255), rot_y(a), glow=False)
    for i in range(24):
        a = i / 24 * math.tau + t
        sc.sprites.append((center + V(math.cos(a) * 2.5, 2 + math.sin(t * 2 + i), math.sin(a) * 2.5),
                           0.12, (220, 245, 255), 0.25, i % 6 == 0))
    sc.lights.append((center + V(0, 3, 2), (120, 200, 255), 0.5 * strength))


def build(scene, t, dur):
    k = t / dur
    sc = Scene()
    st = scene.get("set", "hall")
    if st == "hall":
        orb = scene.get("orb", {"color": "white"})
        c0 = orb.get("color", "white")
        if orb.get("to"):
            m = ease((k - orb.get("at", 0.4)) / 0.3)
            col, glow = mix_orb(c0, orb["to"], m)
        else:
            col, glow = ELEMENT[c0]
        hall(sc, tuple(int(v) for v in col), orb_on=min(1.0, glow / 0.9) if glow > 0 else 0.0)
    elif st == "corridor":
        corridor(sc)
    elif st in sets2.SETS:
        sets2.SETS[st](sc, k, t, scene)
    else:
        yard(sc)
    CUR_SET[0] = st
    sets2.props(sc, scene.get("props", []), k, t)

    positions, facing, heads, hands = {}, {}, {}, {}
    cast = scene.get("cast", [])
    anim = (t, dur) if (scene.get("animator") and _ANIM is not None) else None
    for c in cast:
        positions[c.get("id", c["who"])] = resolve_xy(c, k, anim)
    for c in cast:
        key = c.get("id", c["who"])
        p = positions[key]
        ft = c.get("face_to")
        if isinstance(ft, str) and ft in positions:
            q = positions[ft]; yaw = math.atan2(q[0] - p[0], q[2] - p[2])
        elif isinstance(ft, (int, float)):
            yaw = math.radians(ft)
        elif c.get("walk_to") is not None and c.get("pose") == "walk":
            d = V(c["walk_to"][0], 0, c["walk_to"][1]) - V(c["at"][0], 0, c["at"][1])
            yaw = math.atan2(d[0], d[2])
        else:
            yaw = math.pi
        if c.get("pose") == "stagger":
            hit = c.get("hit_at", 0.45)
            back = rot_y(yaw) @ V(0, 0, -1)
            p = p + back * 1.6 * ease((k - hit) / 0.2)
            positions[key] = p
        facing[key] = yaw
        if c.get("hide") or (c.get("vanish_at") is not None and k >= c["vanish_at"]) or (c.get("appear_at") is not None and k < c["appear_at"]):
            heads[key] = p + V(0, 4.75, 0); hands[key] = p + V(0, 3, 0)
            continue
        pz = pose_for(c, t, k)
        if anim is not None:   # 애니메이터: 걷기 램프·숨쉬기·시선·불규칙 깜빡임·반응
            pz = _ANIM.enhance(pz, c, t, k, dur, positions)
        hc = character(sc, p, yaw, ROSTER[c["who"]], pz)
        heads[key] = hc
        hands[key] = sc._hand_r
        fx = c.get("fx")
        if fx:
            s = ease((k - c.get("fx_at", 0.3)) / 0.25)
            if fx == "fire_hand":
                fire(sc, sc._hand_r, s, t)
            elif fx == "ice_burst":
                ice_burst(sc, p, s, t)
            elif fx == "drop_orb":
                drop = ease((k - c.get("fx_at", 0.4)) / 0.35)
                pos = sc._hand_r + V(0, -drop * (sc._hand_r[1] - 0.3), 0)
                sc.sprites.append((pos, 0.3, (190, 205, 220), 0.0, False))
    cspec = dict(scene.get("crowd", {})); cspec["dur"] = dur
    crowd(sc, cspec, t, positions)

    cspec_cam = scene.get("cam", {}); kc = k
    if scene.get("cam2") and k >= scene.get("cut_at", 0.5):   # 한 장면 안에서 다른 각도로 하드컷
        c0 = scene.get("cut_at", 0.5); cspec_cam = scene["cam2"]; kc = (k - c0) / max(1e-6, 1 - c0)
    elif scene.get("cam2"):
        kc = k / max(1e-6, scene.get("cut_at", 0.5))
    cam = camera(cspec_cam, kc, t, positions, facing, heads, hands, st)
    if scene.get("cam_from") and k < scene.get("cam_blend", 0.2):   # 묶음 안 대사 바뀔 때 앞 대사 구도에서 카메라가 부드럽게 옮겨 감(컷 없음)
        ca = camera(scene["cam_from"], 1.0, t, positions, facing, heads, hands, st)
        w = ease(k / max(1e-6, scene.get("cam_blend", 0.2)))
        tg = lerp(ca.target, cam.target, w)   # 대상 둘레로 돌아가며 옮김(사람을 뚫고 지나가지 않게)
        da, db = ca.eye - ca.target, cam.eye - cam.target; la, lb = np.linalg.norm(da), np.linalg.norm(db)
        ua, ub = da / la, db / lb; om = math.acos(max(-1.0, min(1.0, float(ua @ ub))))
        u = ua if om < 1e-4 else (math.sin((1 - w) * om) * ua + math.sin(w * om) * ub) / math.sin(om)
        cam = Camera(tg + u * (la * (1 - w) + lb * w), tg, fov=ca.fov * (1 - w) + cam.fov * w)
    shot = cspec_cam.get("shot", "wide")
    sc.dof = cspec_cam.get("dof", {"close": 1.0, "medium": 0.9, "chest": 1.0, "hand": 1.0, "low": 0.8, "ots": 0.9,
                                             "touch": 0.7, "follow": 0.4, "two": 0.6}.get(shot, 0.0))
    if scene.get("dark"):
        dk = scene["dark"]
        sc.fade = dk[0] * ease((k - dk[1]) / 0.12) if isinstance(dk, list) else dk
    if scene.get("fade_out"):
        sc.fade = max(sc.fade, ease((k - 0.75) / 0.25) * 0.85)
    if scene.get("flash"):
        fa = scene["flash"]
        amt = scene.get("flash_amt", 0.7)
        w = scene.get("flash_w", 0.06)
        sc.tint = (tuple(scene.get("flash_col", (255, 255, 255))), max(0.0, 1 - abs(k - fa) / w) * amt)
    for b in scene.get("bursts", []):
        burst(sc, b, t, dur)
    return sc, cam


def burst(sc, b, t, dur):
    """충격 효과: 빛 알갱이가 사방으로 튀고, 바닥에 빛 고리가 퍼짐."""
    t0 = b["at"] * dur
    age = t - t0
    if age < 0 or age > b.get("life", 0.9):
        return
    pos = V(*b["pos"]); col = tuple(b.get("color", (255, 245, 220)))
    life = b.get("life", 0.9); f = age / life
    rnd = random.Random(b.get("seed", 1))
    for i in range(b.get("n", 40)):
        d = V(rnd.uniform(-1, 1), rnd.uniform(-0.3, 1), rnd.uniform(-1, 1))
        d = d / (np.linalg.norm(d) + 1e-6)
        sp = rnd.uniform(4, 9) * b.get("speed", 1.0)
        p = pos + d * sp * age + V(0, -4.0 * age * age, 0)
        sc.sprites.append((p, 0.34 * (1 - f) + 0.05, col, 0.6 * (1 - f), True, "fire"))
    if b.get("ring", True):
        r = 1.0 + 11 * f
        y = b.get("ring_y", 0.15)
        for i in range(36):
            a = i / 36 * math.tau
            sc.sprites.append((V(pos[0] + math.cos(a) * r, y, pos[2] + math.sin(a) * r), 0.36 * (1 - f) + 0.04, col,
                               0.4 * (1 - f), True, "fire"))
    sc.lights.append((pos + V(0, 1, 2), col, 1.6 * (1 - f)))


def camera(spec, k, t, positions, facing, heads, hands, st):
    shot = spec.get("shot", "wide")
    on = spec.get("on") or (next(iter(positions)) if positions else None)
    if on and on in positions:
        P = positions[on]; H = heads[on]; F = rot_y(facing[on]) @ V(0, 0, 1)
    else:
        P = V(0, 0, 4); H = V(0, 4.8, 4); F = V(0, 0, 1)
    side = spec.get("side", 0)
    ang = side * 0.6
    if spec.get("orbit"):
        ang = lerp(-0.7, 0.7, ease(k)) + side * 0.3
    Fs = rot_y(ang) @ F
    push = lerp(1.2, 1.0, ease(k)) if spec.get("push", True) else 1.0
    import blockrender as _br
    if _br.STYLE == "anime" and shot in ("medium", "close", "chest", "hand", "low", "ots"):
        push *= 0.74
    if shot == "wide":
        C = np.mean(list(positions.values()), axis=0) if positions else P
        eye = C + Fs * 19 * push + V(0, 10, 0); tgt = C + V(0, 3, 0); fov = 52
    elif shot == "establish":
        eye = lerp(V(0, 24, 52), V(0, 13, 33), ease(k)); tgt = V(0, 4, 4); fov = 52
    elif shot == "follow":
        eye = P - F * 9 + V(0, 8.5, 0); tgt = P + F * 6 + V(0, 3, 0); fov = 50
    elif shot == "two":
        other = spec.get("to")
        Q = positions.get(other, P + F * 4)
        C = (P + Q) / 2; d = Q - P; d[1] = 0; d = d / (np.linalg.norm(d) + 1e-6)
        R = np.cross(d, [0, 1, 0]) * (1 if side >= 0 else -1)
        eye = C + R * 12 * push + V(0, 5.5, 0); tgt = C + V(0, 3.6, 0); fov = 44
    elif shot == "medium":
        eye = H + Fs * 9.5 * push + V(0, 0.8, 0); tgt = H - V(0, 1.4, 0); fov = 42
    elif shot == "close":
        eye = H + Fs * 6.5 * push + V(0, 0.3, 0); tgt = H - V(0, 0.5, 0); fov = 40
    elif shot == "chest":
        c = P + V(0, 3.9, 0)
        eye = c + Fs * 6.0 * push + V(0, 0.3, 0); tgt = c; fov = 40
    elif shot == "hand":
        hnd = hands.get(on, H)
        eye = hnd + Fs * 6.5 * push + V(0, 1.4, 0); tgt = (hnd + H) / 2; fov = 44
    elif shot == "ots":
        other = spec.get("to")
        T = heads.get(other, H + F * 6)
        d = T - H; d[1] = 0; d = d / (np.linalg.norm(d) + 1e-6)
        R = np.cross(d, [0, 1, 0])
        eye = H - d * 4.8 * push + R * (2.6 if side >= 0 else -2.6) + V(0, 1.3, 0); tgt = T - V(0, 0.6, 0); fov = 46
    elif shot == "low":
        eye = H + Fs * 7.5 * push + V(0, -3.0, 0); tgt = H + V(0, 0.2, 0); fov = 46
    elif shot == "touch":  # 큰 구슬 옆에서 손 대는 인물 얼굴과 구슬을 같이
        sx = 1 if side >= 0 else -1
        dist = spec.get("dist", 1.0) * push
        eye = V(sx * 8.6 * dist, 6.8, -2.6 * dist); tgt = V(sx * 0.9, 4.6, 2.2); fov = 46
        import blockrender as _b2
        if _b2.STYLE == "anime":
            eye = eye + V(0, 2.0, 0); tgt = tgt + V(0, 2.3, 0)
        else:   # 제단 계단 위에 서면 그만큼 카메라도 올림
            off = float(H[1]) - 4.75
            eye = eye + V(0, off, 0); tgt = tgt + V(0, off * 0.95, 0)
    elif shot == "pov":   # 1인칭 시점
        eye = H + F * 0.2 + V(0, 0.2, 0) + V(0.05 * math.sin(t * 9), 0.06 * abs(math.sin(t * 9)), 0)
        tgt = H + F * 10 + V(0, -0.6, 0); fov = 58
    elif shot == "tracking":   # 옆에서 같이 달리는 카메라
        Rr = np.cross(F, [0, 1, 0]); Rr = Rr / (np.linalg.norm(Rr) + 1e-6)
        eye = H + Rr * 9 * (1 if side >= 0 else -1) + F * 2 + V(0, 0.6, 0); tgt = H - V(0, 1.2, 0) + F * 1.5; fov = 46
    elif shot == "free":
        eye = V(*spec["eye"]); tgt = V(*spec["tgt"]); fov = spec.get("fov", 50)
        if spec.get("eye2"):
            eye = lerp(eye, V(*spec["eye2"]), ease(k)); tgt = lerp(tgt, V(*spec.get("tgt2", spec["tgt"])), ease(k))
    elif shot == "bigorb":
        eye = lerp(V(5.8, 8.2, -5.8), V(4.6, 7.6, -4.4), ease(k)); tgt = V(0.6, 5.2, 2.4); fov = 50
    else:
        eye = H + Fs * 8; tgt = H; fov = 45
    if st == "corridor":
        eye[0] = max(-6.2, min(6.2, eye[0])); eye[1] = min(eye[1], 11.5)
    if eye[1] < 0.6:
        eye[1] = 0.6
    if shot not in ("wide", "establish"):   # 손에 든 카메라 같은 미세한 흔들림
        eye = eye + V(0.05 * math.sin(t * 1.1), 0.04 * math.sin(t * 1.7 + 1), 0.03 * math.sin(t * 0.8 + 2))
        tgt = tgt + V(0.02 * math.sin(t * 0.9 + 3), 0.02 * math.sin(t * 1.3), 0)
    sh = spec.get("shake")
    if sh and sh[0] <= k <= sh[1]:
        amp = spec.get("shake_amp", 0.13) * (1 - (k - sh[0]) / max(1e-6, sh[1] - sh[0]) * 0.7)
        eye = shake(eye, t, amp)
        tgt = shake(tgt, t + 0.37, amp * 0.6)
    if spec.get("handheld", HANDHELD) > 0:   # 손으로 든 카메라처럼 아주 작게 흔들림(정지 화면 느낌 없애기)
        hh = spec.get("handheld", HANDHELD)
        off = V(math.sin(t * 1.3) * 0.6 + math.sin(t * 2.9 + 1.1) * 0.3, math.sin(t * 1.7 + 0.4) * 0.4, math.sin(t * 1.1 + 2.0) * 0.3) * hh
        eye = eye + off; tgt = tgt + off * 0.35
    pu = spec.get("punch")   # 순간 확대 (충격 줌)
    if pu:
        fov = fov * (1 - pu[1] * math.exp(-((k - pu[0]) / 0.06) ** 2))
    return Camera(eye, tgt, fov=fov)


def render_frame(scene, t, dur):
    sc, cam = build(scene, t, dur)
    return sc.render(cam)
