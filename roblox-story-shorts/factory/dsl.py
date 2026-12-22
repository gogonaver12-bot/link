"""세이브본 대량 제작용 장면 틀(검증된 구도만). 대본은 batch*.py에서 이 틀을 조합한다."""
import json
from pathlib import Path
EP = Path(__file__).resolve().parent.parent / "episodes"
MAP = {"thud": "shove", "riser": "sting", "zap": "fire", "ding": "chime"}

def _sfx(xs):
    return [MAP.get(x.split("@")[0], x.split("@")[0]) + ("@" + x.split("@")[1] if "@" in x else "") for x in (xs or [])]

# ---------- 장면 틀 (env는 세트·시간·소품 등 공통값) ----------
def walk(env, who, face="neutral", with_=None):
    c = [{"who": who, "at": [0.6, 12], "walk_to": [0.6, 3], "pose": "walk", "walk_span": [0, 1], "face": face}]
    if with_:
        c.append({"who": with_, "at": [-2.0, 13], "walk_to": [-2.0, 4], "pose": "walk", "walk_span": [0, 1], "face": "laugh"})
    return dict(env, cast=c, cam={"shot": "medium", "on": who, "side": 0.4})

def close(env, who, face="neutral", pose=None, side=0.0, glow=0.0, face2=None, at=0.5, **kw):
    c = {"who": who, "at": [0, 2], "face_to": 0, "face": face}
    if pose: c["pose"] = pose
    if glow: c["glow_eyes"] = glow
    if face2: c["face2"] = face2; c["face_at"] = at
    d = dict(env, cast=[c], cam={"shot": "close", "on": who, "side": side, "push": True}); d.update(kw); return d

def med(env, who, face="neutral", pose=None, side=0.4, item=None, **kw):
    c = {"who": who, "at": [0, 2], "face_to": 0, "face": face}
    if pose: c["pose"] = pose
    if item: c["item"] = {"color": item}
    d = dict(env, cast=[c], cam={"shot": "medium", "on": who, "side": side}); d.update(kw); return d

def hand(env, who, face="neutral", item=(140, 220, 255), **kw):
    d = dict(env, cast=[{"who": who, "at": [0, 2], "face_to": 0, "pose": "look_hand", "face": face, "item": {"color": list(item)}}],
             cam={"shot": "hand", "on": who}); d.update(kw); return d

def talk(env, talker, listener, tface="laugh", lface="neutral", tpose="point", **kw):
    d = dict(env, cast=[{"who": talker, "at": [-1.6, 5], "face_to": listener, "pose": tpose, "face": tface, "talk": [0.05, 0.9]},
                        {"who": listener, "at": [1.6, 3], "face_to": talker, "face": lface}],
             cam={"shot": "ots", "on": listener, "to": talker, "side": 1}); d.update(kw); return d

def group(env, hero, mood="laugh", hface="sad", **kw):
    d = dict(env, cast=[{"who": hero, "at": [0, 3], "face_to": 0, "face": hface}],
             crowd={"layout": "ring", "mood": mood, "look_at": hero},
             cam={"shot": "free", "eye": [9, 8, 17], "tgt": [0, 3, 3], "eye2": [7, 7, 15], "fov": 50}); d.update(kw); return d

def vanish(env, who, witness, color=(255, 50, 40), **kw):
    d = dict(env, cast=[{"who": who, "at": [-1.5, 5], "face_to": 0, "face": "shock", "vanish_at": 0.55},
                        {"who": witness, "at": [1.5, 4], "face_to": who, "face": "shock"}],
             bursts=[{"at": 0.55, "pos": [-1.5, 3.5, 5], "color": list(color), "n": 60}],
             cam={"shot": "free", "eye": [6, 5.5, 14], "tgt": [0, 3, 3], "eye2": [5, 5, 12], "fov": 50},
             flash=0.55, flash_amt=0.35, flash_col=list(color)); d.update(kw); return d

def behind(env, hero, thing="monster", glow=0.9, **kw):
    d = dict(env, cast=[{"who": hero, "at": [0.6, 0], "face_to": 0, "face": "shock"},
                        {"who": thing, "id": "behind", "at": [-1.4, -3.4], "face_to": 15, "glow_eyes": glow, "appear_at": 0.45}],
             cam={"shot": "free", "eye": [3, 4.6, 8], "tgt": [-0.4, 3.8, -1.5], "eye2": [2.6, 4.4, 7], "fov": 50, "punch": [0.45, 0.15]},
             flash=0.45, flash_amt=0.3, flash_col=[255, 30, 30]); d.update(kw); return d

def run(env, who, face="determined", chaser=None, **kw):
    c = [{"who": who, "at": [0, 14], "walk_to": [0, -4], "pose": "run", "walk_span": [0, 1], "face": face}]
    if chaser:
        c.append({"who": chaser, "at": [0.5, 22], "walk_to": [0.5, 5], "pose": "run", "walk_span": [0, 1], "face_to": 180, "glow_eyes": 0.8})
    d = dict(env, cast=c, cam={"shot": "medium", "on": who, "side": 0.4}); d.update(kw); return d

def power(env, who, fx="fire_hand", color=(255, 140, 60), face="determined", **kw):
    d = dict(env, cast=[{"who": who, "at": [0, 2], "face_to": 0, "pose": "raise", "face": face, "fx": fx, "fx_at": 0.2}],
             bursts=[{"at": 0.3, "pos": [0, 6, 2], "color": list(color), "n": 60}],
             cam={"shot": "medium", "on": who, "side": 0.3, "punch": [0.3, 0.12]}, flash=0.3, flash_amt=0.35, flash_col=list(color)); d.update(kw); return d

def reveal(env, who, face="smirk", glow=0.0, col=(255, 255, 255), **kw):
    c = {"who": who, "at": [0, 2], "face_to": 0, "face": face}
    if glow: c["glow_eyes"] = glow
    d = dict(env, cast=[c], cam={"shot": "close", "on": who, "punch": [0.25, 0.18], "shake": [0.25, 0.6], "shake_amp": 0.12},
             flash=0.25, flash_amt=0.5, flash_col=list(col)); d.update(kw); return d

def wide(env, cast, **kw):
    d = dict(env, cast=cast, cam={"shot": "free", "eye": [-8, 9, 18], "tgt": [0, 3, 2], "eye2": [-6, 8, 15], "fov": 52}); d.update(kw); return d

def low(env, who, face="smirk", pose="cross", **kw):
    d = dict(env, cast=[{"who": who, "at": [0, 2], "face_to": 0, "pose": pose, "face": face}],
             cam={"shot": "free", "eye": [1.2, 1.6, 9.5], "tgt": [0, 5.2, 2], "eye2": [0.8, 1.8, 8.6], "fov": 50}); d.update(kw); return d

def float_sky(env, hero, n=6, **kw):
    fl = [{"who": f"s{i}", "id": f"f{i}", "at": [x, z], "y": y, "face_to": 0, "pose": "tremble", "face": "shock"}
          for i, (x, z, y) in enumerate([(-6, -8, 13), (-2, -12, 15.5), (3, -9, 12.5), (7, -13, 16), (0, -16, 18), (-8, -15, 17.5)][:n])]
    d = dict(env, cast=[{"who": hero, "at": [1, 3], "face_to": 180, "face": "shock"}] + fl,
             cam={"shot": "free", "eye": [4.5, 1.6, 8], "tgt": [1, 4, 3], "eye2": [3.5, 1.3, 7], "tgt2": [0, 13, -10], "fov": 58}); d.update(kw); return d

# 홀(능력 뽑기 구슬) 전용
def h_orb(env, color="white", to=None):
    o = {"color": color}
    if to: o.update({"to": to, "at": 0.2})
    return dict(env, set="hall", orb=o, cast=[], crowd={"layout": "line", "mood": "murmur"}, cam={"shot": "bigorb"})

def h_draw(env, who, color="white", to=None, fx=None, face="laugh", crowd="shock"):
    o = {"color": color}
    if to: o.update({"to": to, "at": 0.15})
    c = {"who": who, "at": [0, 3.4], "face_to": 0, "pose": "raise", "face": face}
    if fx: c.update({"fx": fx, "fx_at": 0.3})
    return dict(env, set="hall", orb=o, cast=[c], crowd={"layout": "line", "mood": crowd, "look_at": who},
                cam={"shot": "free", "eye": [1.2, 3.0, 9.4], "tgt": [0, 6.4, 3.4], "eye2": [0.6, 3.2, 8.6], "fov": 50})

def h_close(env, who, color="white", face="shock", **kw):
    d = dict(env, set="hall", orb={"color": color}, cast=[{"who": who, "at": [0, 2.6], "face_to": 0, "face": face}],
             cam={"shot": "close", "on": who, "punch": [0.15, 0.15]}); d.update(kw); return d

# ---------- 한 편 만들기 ----------
def episode(num, tag, title, bar, thumb, narr, music, cta, tags, desc, hl, beats):
    scenes = []
    for i, b in enumerate(beats, 1):
        role, line, s3 = b[0], b[1], b[2]
        kw = b[3] if len(b) > 3 else {}
        sc = {"id": f"s{i:02d}", "role": role, "line": line, "scene3d": s3, "sfx": _sfx(kw.get("sfx"))}
        if kw.get("speaker"): sc["speaker"] = kw["speaker"]
        if kw.get("no_cut"): sc["no_cut"] = True
        sc["rec"] = kw.get("rec") or round(max(1.6, len(line.replace(" ", "")) * 0.19 + 0.6), 2)
        sc["dur"] = sc["rec"]
        scenes.append(sc)
    scenes[-1]["rec"] = scenes[-1]["dur"] = max(scenes[-1]["rec"], 4.8)
    ep = {"series": "블록sull", "episode": num, "clip_tag": tag, "out_name": tag, "title": title + "｜로블록스 스토리", "title_bar": bar,
          "thumb_text": thumb, "voice": {"backend": "wav"}, "narr_voice": narr, "format": "video", "style": "roblox", "fps": 24,
          "music": music, "cta": list(cta), "tags": ["로블록스", "roblox", "로블록스썰", "로블록스 스토리"] + tags + ["shorts"],
          "description": desc + "\n다음 썰이 궁금하면 좋아요, 댓글 부탁드려요\n#로블록스 #로블록스썰 #shorts", "hl": hl, "scenes": scenes}
    (EP / f"{tag}.json").write_text(json.dumps(ep, ensure_ascii=False, indent=1), encoding="utf-8")
    return ep

INJ, HYUN = "ko-KR-InJoonNeural", "ko-KR-HyunsuMultilingualNeural"
DUSK = {"set": "town"}
NIGHT = {"set": "town", "time": "night"}
NIGHTF = {"set": "town", "time": "night", "flicker": True}
HALL = {"set": "hall"}
HOUSE_P = [{"pos": [0, 4, -8], "size": [14, 8, 1], "color": [196, 184, 164], "mat": 1},
           {"pos": [0, 2.1, -7.42], "size": [2.4, 4.2, 0.2], "color": [96, 62, 40], "mat": 2},
           {"pos": [2.0, 4.9, -7.35], "size": [0.5, 0.5, 0.3], "color": [255, 214, 150], "glow": True, "light": 0.7},
           {"pos": [0, 8.4, -7.6], "size": [15, 0.8, 2.2], "color": [120, 60, 50], "mat": 2}]
