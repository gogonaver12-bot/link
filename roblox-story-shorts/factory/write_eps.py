"""오늘 3편(조사 1·2·3위 포맷)의 장면 설명 JSON을 만든다. role: narr/rank/res/sys -> 목소리."""
import json
from pathlib import Path
EP = Path(__file__).resolve().parent.parent / "episodes"

def S(i, role, line, s3, speaker=None, sfx=None, rec=None, no_cut=False):
    MAP = {"thud": "shove", "riser": "sting", "zap": "fire", "ding": "chime"}
    sfx = [MAP.get(x.split("@")[0], x.split("@")[0]) + ("@" + x.split("@")[1] if "@" in x else "") for x in (sfx or [])]
    d = {"id": f"s{i:02d}", "role": role, "line": line, "scene3d": s3, "sfx": sfx}
    if speaker: d["speaker"] = speaker
    if no_cut: d["no_cut"] = True
    d["rec"] = rec or round(max(1.6, len(line.replace(' ', '')) * 0.19 + 0.6), 2)
    d["dur"] = d["rec"]
    return d

def base(ep, tag, title, bar, thumb, narr, music, cta, scenes, tags, desc):
    return {"series": "블록sull", "episode": ep, "clip_tag": tag, "out_name": tag, "title": title, "title_bar": bar,
            "thumb_text": thumb, "voice": {"backend": "wav"}, "narr_voice": narr, "format": "video", "style": "roblox",
            "fps": 24, "music": music, "cta": cta, "tags": tags, "description": desc, "scenes": scenes}

# ---------- 2화: 거울이 없는 마을 (마을 규칙형, 현수) ----------
T = {"set": "town", "cover_windows": True}
def t(**k): d = dict(T); d.update(k); return d
M = [0, -10, 0]          # 거울: 도로 가운데, +z 쪽을 봄
mir = [
 S(1, "narr", "이 마을에는 거울이 하나도 없다.", t(cast=[{"who": "hero2", "at": [1.5, 14], "walk_to": [1.5, 5], "pose": "walk", "walk_span": [0, 1], "face": "neutral"},
        {"who": "s2", "at": [-6, 9], "face_to": "hero2"}, {"who": "s5", "at": [6.5, 2], "face_to": "hero2"}], cam={"shot": "medium", "on": "hero2", "side": 0.5}), sfx=["steps"]),
 S(2, "narr", "창문은 전부 검게 칠했고,", t(cast=[{"who": "s3", "at": [-13.5, 0], "face_to": -90, "pose": "raise"}],
        cam={"shot": "free", "eye": [-2, 4, 10], "tgt": [-16, 6, -2], "eye2": [-3, 5, 2], "tgt2": [-16, 7, -10], "fov": 48}), sfx=["whoosh"]),
 S(3, "narr", "물웅덩이까지 판자로 덮어 놨다.", t(props=[{"pos": [3, 0.03, 0], "size": [3.4, 0.06, 2.6], "color": [70, 110, 160], "mat": 5},
        {"pos": [3, 2.6, 1.6], "to": [3, 0.12, 0], "span": [0.1, 0.55], "size": [3.8, 0.2, 3.0], "color": [150, 110, 70], "mat": 2}],
        cast=[{"who": "s6", "at": [0.6, 0.4], "face_to": 90, "pose": "hold", "face": "determined"}], cam={"shot": "free", "eye": [7.5, 4.2, -4.5], "tgt": [2.4, 1.0, 0.3], "eye2": [6.5, 3.6, -3.6], "fov": 48}),
        sfx=["thud@0.9"]),
 S(4, "rank", "뭐야 이 마을? 거울 하나 갖다 놔야지.", t(cast=[{"who": "hero2", "at": [1.5, 5], "face_to": "s5", "pose": "laugh", "face": "laugh", "talk": [0.05, 0.85]},
        {"who": "s5", "at": [4.5, 9], "face_to": "hero2", "face": "shock"}], cam={"shot": "ots", "on": "s5", "to": "hero2", "side": 1}), speaker="새로 온 애"),
 S(5, "narr", "주민들이 소리쳤다.", t(cast=[{"who": "hero2", "at": [0, -4], "face_to": 180, "pose": "raise_item", "item": {"color": [200, 220, 240]}},
        {"who": "s1", "at": [-6, 8], "walk_to": [-2, 0], "pose": "run", "walk_span": [0, 1], "face": "shock"},
        {"who": "s4", "at": [6, 9], "walk_to": [2.5, 1], "pose": "run", "walk_span": [0, 1], "face": "shock"},
        {"who": "s0", "at": [0, 12], "walk_to": [0, 3], "pose": "run", "walk_span": [0, 1], "face": "shock"}],
        cam={"shot": "free", "eye": [0, 6, -14], "tgt": [0, 2.5, 2], "eye2": [1, 5, -11], "fov": 50, "shake": [0.3, 1], "shake_amp": 0.12}), sfx=["riser"]),
 S(6, "res", "제발, 그것만은 하지 마!", t(cast=[{"who": "s1", "at": [-2, 0], "face_to": "hero2", "pose": "point", "face": "shock", "talk": [0.05, 0.8]},
        {"who": "hero2", "at": [0, -4], "face_to": "s1", "face": "neutral"}], cam={"shot": "ots", "on": "hero2", "to": "s1", "side": 1, "punch": [0.05, 0.12]}), speaker="주민"),
 S(7, "narr", "하지만 거울은 이미 세워졌다.", t(mirror=M, cast=[{"who": "hero2", "at": [0, -6.2], "face_to": 180, "face": "smirk"}],
        cam={"shot": "free", "eye": [7, 5, 1], "tgt": [0, 3, -8.5], "eye2": [6, 4.6, -0.5], "fov": 50}), sfx=["thud"]),
 S(8, "narr", "거울 속 마을에는, 사람이 한 명도 없었다.", t(mirror=M, mirror_glow="empty", cast=[{"who": "hero2", "at": [0, -5.8], "face_to": 180, "face": "shock", "hide": True}],
        cam={"shot": "free", "eye": [0.8, 3.8, -1.5], "tgt": [0, 3.4, -11], "eye2": [0.5, 3.6, -4], "fov": 50}), sfx=["glitch@0.5"]),
 S(9, "narr", "대신 거울 속 그 친구가, 먼저 웃고 있었다.", t(mirror=M, cast=[{"who": "hero2", "id": "refl", "at": [0, -10.9], "face_to": 0, "face": "smirk", "glow_eyes": 0.4},
        {"who": "hero2", "at": [0, -6], "face_to": 180, "face": "shock"}], cam={"shot": "ots", "on": "hero2", "to": "refl", "side": 0.6, "push": True}), sfx=["riser"]),
 S(10, "sys", "플레이어 교체 완료.", t(mirror=M, mirror_glow=True, cast=[{"who": "hero2", "at": [0, -6], "face_to": 0, "face": "shock", "face2": "smirk", "face_at": 0.55, "glow_eyes": 0.55}],
        cam={"shot": "close", "on": "hero2", "punch": [0.5, 0.2], "shake": [0.0, 0.5], "shake_amp": 0.3}, flash=0.5, flash_amt=0.6, flash_col=[255, 30, 30]), sfx=["glitch", "boom@0.5"]),
 S(11, "narr", "그날 이후, 그 친구는 거울을 절대 보지 않는다.", t(time="night", cast=[{"who": "hero2", "at": [-1, 12], "walk_to": [-1, 2], "pose": "walk", "walk_span": [0, 1], "face": "neutral", "glow_eyes": 0.15}],
        cam={"shot": "medium", "on": "hero2", "side": -0.5}), sfx=["steps"]),
 S(12, "narr", "당신이라면, 거울을 본다? 안 본다?", t(time="night", cast=[{"who": "hero2", "at": [-1, 2], "face_to": 0, "face": "smirk", "glow_eyes": 0.25}],
        cam={"shot": "close", "on": "hero2", "push": True})),
 S(13, "narr", "본다면 좋아요, 안 본다면 댓글! 구독도 꾹!", t(time="night", cast=[{"who": "hero2", "at": [-1, 2], "face_to": 0, "face": "laugh", "glow_eyes": 0.25}],
        cam={"shot": "close", "on": "hero2", "side": 0.3}), rec=4.6),
]
ep2 = base(2, "story6_mirror_town", "거울이 하나도 없는 마을의 비밀｜로블록스 스토리", ["거울이 하나도 없는 마을", "이유를 알면 소름"], "거울 금지 마을",
           "ko-KR-HyunsuMultilingualNeural", "dark", ["본다면", "안 본다면"], mir,
           ["로블록스", "roblox", "로블록스썰", "로블록스 스토리", "이 마을은", "공포", "반전", "shorts"],
           "이 마을에는 왜 거울이 하나도 없을까?\n다음 썰이 궁금하면 좋아요, 댓글 부탁드려요\n#로블록스 #로블록스썰 #shorts")

# ---------- 3화: 능력 0을 뽑은 아이 (능력 각성형, 인준) ----------
zero = [
 S(1, "narr", "이 마을 아이들은 열 살이 되면", {"set": "hall", "orb": {"color": "white"}, "cast": [{"who": "hero", "at": [-1.2, 4.2], "walk_to": [0.4, 7.2], "pose": "walk", "walk_span": [0, 1], "face": "neutral"}],
        "crowd": {"layout": "line", "mood": "murmur", "look_at": "hero"}, "cam": {"shot": "free", "eye": [0.6, 5.2, 11], "tgt": [-0.6, 5.2, 5], "eye2": [0.4, 5, 10.2], "tgt2": [0.3, 5.2, 7], "fov": 46}}, sfx=["steps"]),
 S(2, "narr", "능력을 하나 뽑는다.", {"set": "hall", "orb": {"color": "white"}, "cast": [], "crowd": {"layout": "line", "mood": "murmur"}, "cam": {"shot": "bigorb"}}, sfx=["chime"]),
 S(3, "sys", "능력, 불꽃. 등급 에스.", {"set": "hall", "orb": {"color": "white", "to": "fire", "at": 0.15}, "cast": [{"who": "leader", "at": [0, 3.4], "face_to": 0, "pose": "raise", "face": "laugh", "fx": "fire_hand", "fx_at": 0.3}],
        "crowd": {"layout": "line", "mood": "shock", "look_at": "leader"}, "cam": {"shot": "free", "eye": [1.2, 3.0, 9.4], "tgt": [0, 6.4, 3.4], "eye2": [0.6, 3.2, 8.6], "fov": 50}}, sfx=["zap", "boom@0.3"]),
 S(4, "narr", "그런데 내 차례에 나온 숫자는,", {"set": "hall", "orb": {"color": "white"}, "cast": [{"who": "hero", "at": [0, 2.6], "face_to": 180, "pose": "touch", "face": "neutral"}],
        "cam": {"shot": "touch", "on": "hero"}}, sfx=["riser"]),
 S(5, "narr", "영이었다.", {"set": "hall", "orb": {"color": "white", "to": "off", "at": 0.05}, "cast": [{"who": "hero", "at": [0, 2.6], "face_to": 0, "face": "shock"}],
        "cam": {"shot": "close", "on": "hero", "punch": [0.15, 0.2]}}, sfx=["thud"], rec=1.6),
 S(6, "rank", "영? 능력이 없다는 거잖아!", {"set": "hall", "orb": {"color": "off"}, "cast": [{"who": "hero", "at": [0, 2.6], "face_to": "leader", "face": "sad"},
        {"who": "leader", "at": [3.5, 7], "face_to": "hero", "pose": "point", "face": "laugh", "talk": [0.05, 0.85]}], "crowd": {"layout": "line", "mood": "laugh", "look_at": "hero"},
        "cam": {"shot": "ots", "on": "hero", "to": "leader", "side": 1}}, speaker="에스급", sfx=["laugh@0.4"]),
 S(7, "narr", "그날부터 나는 마을의 웃음거리가 됐다.", {"set": "town", "cast": [{"who": "hero", "at": [2, 12], "walk_to": [2, 3], "pose": "walk", "walk_span": [0, 1], "face": "sad"},
        {"who": "s2", "at": [-5, 6], "face_to": "hero", "pose": "laugh", "face": "laugh"}, {"who": "s6", "at": [-6.5, 8], "face_to": "hero", "pose": "point", "face": "laugh"}],
        "cam": {"shot": "medium", "on": "hero", "side": 0.5}}, sfx=["steps"]),
 S(8, "narr", "그러다 괴물이 마을을 덮친 날,", {"set": "town", "time": "night", "red_sky": 0.01, "cast": [{"who": "monster", "at": [0, -14], "walk_to": [0, -5], "pose": "walk", "walk_span": [0, 1], "face_to": 0, "glow_eyes": 0.9}],
        "cam": {"shot": "low", "on": "monster", "shake": [0, 1], "shake_amp": 0.15}}, sfx=["boom", "riser"]),
 S(9, "narr", "불꽃도, 얼음도, 아무것도 통하지 않았다.", {"set": "town", "time": "night", "red_sky": 0.01, "cast": [{"who": "monster", "at": [0, -5], "face_to": 0, "glow_eyes": 0.9},
        {"who": "leader", "at": [-3, 3], "face_to": "monster", "pose": "raise", "face": "determined", "fx": "fire_hand", "fx_at": 0.1},
        {"who": "seori", "at": [3, 3.5], "face_to": "monster", "pose": "raise", "face": "shock", "fx": "ice_burst", "fx_at": 0.45}],
        "bursts": [{"at": 0.25, "pos": [0, 3, -4.5], "color": [255, 140, 60]}, {"at": 0.6, "pos": [0, 3, -4.5], "color": [150, 210, 255]}],
        "cam": {"shot": "free", "eye": [13, 6.5, 4], "tgt": [0, 3, -1], "eye2": [12, 6, 2], "fov": 52}}, sfx=["zap@0.2", "zap@0.55"]),
 S(10, "narr", "내가 손을 대는 순간,", {"set": "town", "time": "night", "red_sky": 0.01, "cast": [{"who": "monster", "at": [0, -5], "face_to": 0, "glow_eyes": 0.9},
        {"who": "hero", "at": [0, 2], "walk_to": [0, -3], "walk_span": [0, 0.6], "pose": "walk", "face_to": 180, "face": "determined"}], "cam": {"shot": "free", "eye": [6.5, 3.6, -9], "tgt": [0, 3, -1], "eye2": [5.5, 3.4, -8], "fov": 50}}, sfx=["steps", "riser"]),
 S(11, "narr", "괴물의 능력이 영이 됐다.", {"set": "town", "time": "night", "red_sky": 0.01, "cast": [{"who": "monster", "at": [0, -5], "face_to": 0, "glow_eyes": 0.0, "vanish_at": 0.55},
        {"who": "hero", "at": [0, -3], "face_to": 180, "pose": "touch", "face": "determined"}], "bursts": [{"at": 0.55, "pos": [0, 3, -5], "color": [230, 230, 240], "n": 70}],
        "cam": {"shot": "free", "eye": [8, 4.5, -0.5], "tgt": [0, 3.4, -4.2], "eye2": [7, 4.2, -1.2], "fov": 50}, "flash": 0.55, "flash_amt": 0.7}, sfx=["boom@0.55"]),
 S(12, "sys", "능력, 무효화. 등급 측정 불가.", {"set": "hall", "orb": {"color": "off", "to": "light", "at": 0.1}, "cast": [{"who": "hero", "at": [0, 3.4], "face_to": 0, "pose": "raise", "face": "determined"}],
        "crowd": {"layout": "line", "mood": "shock", "look_at": "hero"}, "cam": {"shot": "free", "eye": [-1.2, 3.0, 9.4], "tgt": [0, 6.4, 3.4], "eye2": [-0.6, 3.2, 8.6], "fov": 50}, "flash": 0.2, "flash_amt": 0.4, "flash_col": [255, 220, 120]}, sfx=["chime", "boom@0.2"]),
 S(13, "narr", "날 놀렸던 애들, 용서한다? 안 한다?", {"set": "hall", "orb": {"color": "light"}, "cast": [{"who": "hero", "at": [0, 2.6], "face_to": 0, "face": "neutral"},
        {"who": "leader", "at": [2.5, 7], "face_to": "hero", "face": "sad"}], "cam": {"shot": "close", "on": "hero", "push": True}}),
 S(14, "narr", "용서한다면 좋아요, 절대 안 되면 댓글! 구독도 꾹!", {"set": "hall", "orb": {"color": "light"}, "cast": [{"who": "hero", "at": [0, 2.6], "face_to": 0, "face": "smirk"}],
        "cam": {"shot": "close", "on": "hero", "side": -0.3}}, rec=4.8),
]
ep3 = base(3, "story7_zero_skill", "능력 뽑기에서 0을 뽑은 아이의 정체｜로블록스 스토리", ["능력 뽑기 꼴찌", "알고 보니 최강"], "능력 0의 정체",
           "ko-KR-InJoonNeural", "upbeat", ["용서한다면", "절대 안 되면"], zero,
           ["로블록스", "roblox", "로블록스썰", "로블록스 스토리", "능력", "각성", "반전", "shorts"],
           "능력 0을 뽑은 아이, 알고 보니?\n다음 썰이 궁금하면 좋아요, 댓글 부탁드려요\n#로블록스 #로블록스썰 #shorts")

# ---------- 4화: 밤 12시 점프 금지 서버 (공포 반전형, 현수) ----------
N = {"set": "town", "time": "night", "flicker": True}
def n(**k): d = dict(N); d.update(k); return d
FLOAT = [{"who": f"s{i}", "id": f"f{i}", "at": [x, z], "y": y, "face_to": 0, "pose": "tremble", "face": "shock"}
         for i, (x, z, y) in enumerate([(-6, -8, 13), (-2, -12, 15.5), (3, -9, 12.5), (7, -13, 16), (0, -16, 18), (-8, -15, 17.5)])]
jump = [
 S(1, "narr", "이 서버에는 규칙이 딱 하나 있다.", n(cast=[{"who": "hero", "at": [1, 14], "walk_to": [1, 5], "pose": "walk", "walk_span": [0, 1], "face": "neutral"}],
        cam={"shot": "medium", "on": "hero", "side": 0.5}), sfx=["steps"]),
 S(2, "sys", "밤 열두 시, 점프 금지.", n(clock=[0, -26], red_sky=0.1, cast=[{"who": "hero", "at": [1, 4], "face_to": 180, "face": "neutral"}],
        cam={"shot": "free", "eye": [6, 1.8, 9], "tgt": [0, 14, -26], "eye2": [5, 1.7, 6], "fov": 46}), sfx=["ding", "riser"]),
 S(3, "narr", "다들 웃었다. 장난인 줄 알았으니까.", n(clock=[0, -26], cast=[{"who": "ranker", "at": [0, -2], "face_to": 0, "pose": "laugh", "face": "laugh"},
        {"who": "hero", "at": [3, 4], "face_to": "ranker"}], crowd={"layout": "ring", "mood": "laugh", "look_at": "ranker"},
        cam={"shot": "free", "eye": [-9, 9, 12], "tgt": [0, 2, -2], "eye2": [-6, 8, 10], "fov": 50}), sfx=["laugh"]),
 S(4, "rank", "이거 뻥이지? 내가 뛰어볼게.", n(clock=[0, -26], cast=[{"who": "ranker", "at": [0, -2], "face_to": "hero", "pose": "raise", "face": "laugh", "talk": [0.05, 0.85]},
        {"who": "hero", "at": [3, 4], "face_to": "ranker", "face": "shock"}], cam={"shot": "ots", "on": "hero", "to": "ranker", "side": -1}), speaker="랭커"),
 S(5, "narr", "그 순간, 그 친구가 공중에서 멈췄다.", n(clock=[0, -26], clock_strike=True, red_sky=0.01, cast=[{"who": "ranker", "at": [0, -2], "jump": [0.12, 3.2], "face_to": 0, "pose": "raise", "face": "shock"}],
        cam={"shot": "free", "eye": [3, 1.2, 6], "tgt": [0, 5.5, -2], "eye2": [2.4, 1.1, 4.6], "fov": 50, "shake": [0.3, 0.6], "shake_amp": 0.2},
        flash=0.3, flash_amt=0.5, flash_col=[255, 40, 40]), sfx=["glitch@0.3", "boom@0.3"]),
 S(6, "narr", "다음 날, 접속자 목록에서 그 이름이 사라졌다.", n(clock=[0, -26], cast=[{"who": "ranker", "at": [0, -2], "y": 3.2, "face_to": 0, "pose": "raise", "face": "shock", "vanish_at": 0.35}],
        bursts=[{"at": 0.35, "pos": [0, 6, -2], "color": [255, 60, 60], "n": 50}], cam={"shot": "medium", "on": "ranker"}), sfx=["glitch@0.35"]),
 S(7, "narr", "그리고 오늘 밤, 나한테 메시지가 왔다.", n(cast=[{"who": "hero", "at": [1, 3], "face_to": 0, "pose": "look_hand", "face": "neutral", "item": {"color": [140, 220, 255]}}],
        cam={"shot": "hand", "on": "hero"}), sfx=["ding@0.5"]),
 S(8, "rank", "위로 올라오지 마. 여기 진짜 이상해.", n(cast=[{"who": "hero", "at": [1, 3], "face_to": 0, "pose": "look_hand", "face": "shock", "item": {"color": [255, 80, 80]}}],
        cam={"shot": "close", "on": "hero", "push": True}, dark=0.15), speaker="사라진 랭커", sfx=["riser"]),
 S(9, "narr", "보낸 사람은, 어제 사라진 그 친구였다.", n(red_sky=0.01, cast=[{"who": "hero", "at": [1, 3], "face_to": 180, "face": "shock"}] + FLOAT + [
        {"who": "ranker", "id": "fr", "at": [1, -6], "y": 9.5, "face_to": 0, "pose": "tremble", "face": "sad", "glow_eyes": 0.3}],
        cam={"shot": "free", "eye": [4.5, 1.6, 8], "tgt": [1, 4, 3], "eye2": [3.5, 1.3, 7], "tgt2": [0, 13, -10], "fov": 58}), sfx=["riser", "boom@0.85"]),
 S(10, "narr", "당신이라면, 점프한다? 안 한다?", n(red_sky=0.01, cast=[{"who": "hero", "at": [1, 3], "face_to": 0, "face": "shock"}], cam={"shot": "close", "on": "hero", "push": True})),
 S(11, "narr", "점프한다면 좋아요, 절대 안 하면 댓글! 구독도 꾹!", n(red_sky=0.01, cast=[{"who": "hero", "at": [1, 3], "face_to": 0, "face": "determined"}],
        cam={"shot": "close", "on": "hero", "side": 0.3}), rec=4.8),
]
ep4 = base(4, "story8_midnight_jump", "밤 12시에 절대 점프하면 안 되는 서버｜로블록스 스토리", ["밤 12시에 점프하면", "사라지는 서버"], "점프 금지 서버",
           "ko-KR-HyunsuMultilingualNeural", "dark", ["점프한다면", "절대 안 하면"], jump,
           ["로블록스", "roblox", "로블록스썰", "로블록스 스토리", "공포", "괴담", "반전", "shorts"],
           "밤 12시, 이 서버에서 점프하면 생기는 일\n다음 썰이 궁금하면 좋아요, 댓글 부탁드려요\n#로블록스 #로블록스썰 #shorts")

for e in (ep2, ep3, ep4):
    p = EP / f"{e['clip_tag']}.json"
    p.write_text(json.dumps(e, ensure_ascii=False, indent=1), encoding="utf-8")
    print(p.name, len(e["scenes"]), "장면", round(sum(s["rec"] for s in e["scenes"]), 1), "초(예상)")

# ---------- 5화: 밤 9시 이후 문 열지 마 (마을 규칙 공포, 인준) ----------
HOUSE = [{"pos": [0, 4, -8], "size": [14, 8, 1], "color": [196, 184, 164], "mat": 1},
         {"pos": [0, 2.1, -7.42], "size": [2.4, 4.2, 0.2], "color": [96, 62, 40], "mat": 2},
         {"pos": [0.85, 2.1, -7.28], "size": [0.25, 0.25, 0.12], "color": [230, 200, 90], "mat": 5},
         {"pos": [-4.2, 4.6, -7.45], "size": [2.6, 2.2, 0.12], "color": [18, 18, 22]},
         {"pos": [4.2, 4.6, -7.45], "size": [2.6, 2.2, 0.12], "color": [18, 18, 22]},
         {"pos": [2.0, 4.9, -7.35], "size": [0.5, 0.5, 0.3], "color": [255, 214, 150], "glow": True, "light": 0.7},
         {"pos": [0, 8.4, -7.6], "size": [15, 0.8, 2.2], "color": [120, 60, 50], "mat": 2}]
K = {"set": "town", "time": "night", "flicker": True, "props": HOUSE}
def kk(**k): d = dict(K); d.update(k); return d
H0 = [0, -5.3]
knock = [
 S(1, "narr", "이 마을에선 밤 아홉 시가 넘으면,", kk(cast=[{"who": "hero", "at": [2, 8], "walk_to": [0.3, -4.6], "pose": "walk", "walk_span": [0, 1], "face": "neutral", "face_to": 180}],
        cam={"shot": "free", "eye": [5, 4.2, -2], "tgt": [1, 4.5, 4], "eye2": [4, 4, -3.5], "tgt2": [0.3, 4.5, -3], "fov": 50}), sfx=["steps"]),
 S(2, "narr", "절대 문을 열면 안 된다.", kk(cast=[{"who": "hero", "at": H0, "face_to": 180, "face": "neutral"}],
        cam={"shot": "free", "eye": [3.5, 4.5, 4], "tgt": [0, 3, -7.5], "eye2": [2.4, 4, 1], "fov": 46})),
 S(3, "narr", "오늘은 엄마가 늦는다고 했다.", kk(cast=[{"who": "hero", "at": H0, "face_to": 0, "pose": "look_hand", "face": "neutral", "item": {"color": [140, 220, 255]}}],
        cam={"shot": "hand", "on": "hero"})),
 S(4, "res", "나야, 엄마. 문 좀 열어 줘.", kk(cast=[{"who": "hero", "at": H0, "face_to": 0, "face": "shock"}],
        cam={"shot": "medium", "on": "hero", "side": 0.3, "shake": [0, 0.3], "shake_amp": 0.08}),
        speaker="문밖", sfx=["knock"]),
 S(5, "narr", "목소리는 분명 엄마였다.", kk(cast=[{"who": "hero", "at": H0, "face_to": 0, "face": "sad"}],
        cam={"shot": "close", "on": "hero", "side": -0.4, "push": True})),
 S(6, "narr", "그때 휴대폰이 울렸다.", kk(cast=[{"who": "hero", "at": H0, "face_to": 0, "pose": "look_hand", "face": "shock", "item": {"color": [140, 220, 255]}}],
        cam={"shot": "hand", "on": "hero", "punch": [0.1, 0.12]}), sfx=["chime@0.1"]),
 S(7, "res", "엄마 오늘 야근이야. 절대 문 열지 마.", kk(cast=[{"who": "hero", "at": H0, "face_to": 0, "pose": "look_hand", "face": "shock", "item": {"color": [255, 90, 80]}}],
        cam={"shot": "close", "on": "hero", "push": True}), speaker="엄마 문자", sfx=["sting"]),
 S(8, "narr", "그럼 지금 문밖에 있는 건, 누구지?", kk(cast=[{"who": "hero", "at": H0, "face_to": 0, "pose": "tremble", "face": "shock"}],
        cam={"shot": "medium", "on": "hero", "side": 0.4}), sfx=["knock@0.6"]),
 S(9, "creep", "왜 안 열어 줘?", kk(cast=[{"who": "hero", "at": H0, "face_to": 0, "face": "shock", "pose": "tremble"}],
        cam={"shot": "close", "on": "hero", "side": 0.5}, dark=0.15), speaker="문밖", sfx=["knock"]),
 S(10, "narr", "그런데 그 목소리는, 내 뒤에서 들렸다.", kk(cast=[{"who": "hero", "at": H0, "face_to": 0, "face": "shock"},
        {"who": "monster", "at": [-2.0, -7.0], "face_to": 20, "glow_eyes": 0.9, "appear_at": 0.45}],
        cam={"shot": "free", "eye": [3, 4.6, 4], "tgt": [-0.8, 3.8, -6], "eye2": [2.6, 4.4, 3], "fov": 50, "punch": [0.45, 0.15]},
        flash=0.45, flash_amt=0.35, flash_col=[255, 30, 30]), sfx=["boom@0.45"]),
 S(11, "narr", "당신이라면, 뒤를 본다? 안 본다?", kk(cast=[{"who": "hero", "at": H0, "face_to": 0, "face": "shock"}], cam={"shot": "close", "on": "hero", "push": True})),
 S(12, "narr", "본다면 좋아요, 안 본다면 댓글! 구독도 꾹!", kk(cast=[{"who": "hero", "at": H0, "face_to": 0, "face": "shock"}],
        cam={"shot": "close", "on": "hero", "side": -0.3}), rec=4.8),
]
ep5 = base(5, "story9_knock", "밤 9시 이후 절대 문을 열면 안 되는 마을｜로블록스 스토리", ["밤 9시 이후", "절대 문 열지 마"], "문 열지 마",
           "ko-KR-InJoonNeural", "dark", ["본다면", "안 본다면"], knock,
           ["로블록스", "roblox", "로블록스썰", "로블록스 스토리", "이 마을은", "공포", "괴담", "shorts"],
           "엄마 목소리로 문을 두드리는 건 누구일까?\n다음 썰이 궁금하면 좋아요, 댓글 부탁드려요\n#로블록스 #로블록스썰 #shorts")

# ---------- 6화: 모두 놀 때 혼자 훈련한 신입 (노력형, 현수) ----------
D = {"set": "town"}
def dd(**k): d = dict(D); d.update(k); return d
party = [{"who": f"s{i}", "at": [x, z], "face_to": f, "pose": "dance", "face": "laugh"} for i, (x, z, f) in enumerate([(-3, 2, 30), (2, 3, -40), (-1, 6, 170), (4, 7, 200), (-5, 6, 120)])]
train = [
 S(1, "narr", "다들 밤새 파티할 때,", dd(time="night", cast=party, cam={"shot": "free", "eye": [9, 7, 14], "tgt": [0, 2.5, 4], "eye2": [7, 6, 12], "fov": 50}), sfx=["laugh"]),
 S(2, "narr", "나는 혼자 달렸다.", dd(time="night", cast=[{"who": "hero", "at": [-4, 16], "walk_to": [-4, -6], "pose": "run", "walk_span": [0, 1], "face": "determined"}],
        cam={"shot": "tracking", "on": "hero"}), sfx=["steps"]),
 S(3, "rank", "야, 그런다고 뭐가 달라지냐?", dd(time="night", cast=[{"who": "leader", "at": [3, 4], "face_to": "hero", "pose": "point", "face": "laugh", "talk": [0.05, 0.85]},
        {"who": "hero", "at": [-2, 0], "face_to": "leader", "face": "neutral"}] + party[2:4], cam={"shot": "ots", "on": "hero", "to": "leader", "side": 1}), speaker="파티 대장", sfx=["laugh@0.5"]),
 S(4, "narr", "매일 밤, 백 일 동안.", dd(cast=[{"who": "hero", "at": [-4, 14], "walk_to": [-4, -4], "pose": "run", "walk_span": [0, 1], "face": "determined"}],
        cam={"shot": "medium", "on": "hero", "side": 0.5}), sfx=["steps"]),
 S(5, "narr", "그리고 서버 대회 날.", dd(cast=[{"who": "hero", "at": [-2, 4], "face_to": 0, "face": "determined"}, {"who": "ranker", "at": [2, 4], "face_to": 0, "pose": "cross", "face": "smirk"}],
        crowd={"layout": "ring", "mood": "murmur", "look_at": "hero"}, cam={"shot": "free", "eye": [0, 9, 22], "tgt": [0, 3, 4], "eye2": [0, 7, 18], "fov": 50}), sfx=["chime"]),
 S(6, "narr", "상대는 서버 랭킹 일 위였다.", dd(cast=[{"who": "ranker", "at": [2, 4], "face_to": 0, "pose": "cross", "face": "smirk"}], cam={"shot": "low", "on": "ranker"}), sfx=["sting"]),
 S(7, "sys", "대결 시작.", dd(cast=[{"who": "hero", "at": [-2, 8], "walk_to": [-2, -4], "pose": "run", "walk_span": [0.3, 1], "face_to": 180, "face": "determined"},
        {"who": "ranker", "at": [2, 8], "walk_to": [2, -3], "pose": "run", "walk_span": [0.3, 1], "face_to": 180, "face": "smirk"}],
        cam={"shot": "free", "eye": [0, 4, -12], "tgt": [0, 3, 6], "eye2": [0, 3.6, -9], "fov": 50}, flash=0.25, flash_amt=0.35), sfx=["boom@0.25"]),
 S(8, "narr", "모두가 내가 질 거라고 했다.", dd(cast=[{"who": "hero", "at": [-2, -4], "face_to": 180, "face": "determined"}],
        crowd={"layout": "ring", "mood": "laugh", "look_at": "hero"}, cam={"shot": "close", "on": "hero", "push": True}), sfx=["laugh"]),
 S(9, "narr", "하지만 백 일은 거짓말을 안 했다.", dd(cast=[{"who": "hero", "at": [-2, 6], "walk_to": [-2, -14], "pose": "run", "walk_span": [0, 1], "face": "determined"},
        {"who": "ranker", "at": [2, 4], "walk_to": [2, -8], "pose": "run", "walk_span": [0, 1], "face": "shock"}], cam={"shot": "tracking", "on": "hero"}), sfx=["whoosh@0.4"]),
 S(10, "sys", "우승, 신입 플레이어.", dd(cast=[{"who": "hero", "at": [-2, -14], "face_to": 0, "pose": "raise", "face": "laugh"}],
        bursts=[{"at": 0.15, "pos": [-2, 7, -14], "color": [255, 215, 80], "n": 70}], crowd={"layout": "ring", "mood": "shock", "look_at": "hero"},
        cam={"shot": "low", "on": "hero"}, flash=0.15, flash_amt=0.4, flash_col=[255, 220, 120]), sfx=["chime", "boom@0.15"]),
 S(11, "narr", "당신은 노력파다? 재능파다?", dd(cast=[{"who": "hero", "at": [-2, -14], "face_to": 0, "face": "smirk"}], cam={"shot": "close", "on": "hero", "push": True})),
 S(12, "narr", "노력파면 좋아요, 재능파면 댓글! 구독도 꾹!", dd(cast=[{"who": "hero", "at": [-2, -14], "face_to": 0, "face": "laugh"}], cam={"shot": "close", "on": "hero", "side": 0.3}), rec=4.8),
]
ep6 = base(6, "story10_training", "모두가 놀 때 혼자 훈련한 신입의 결말｜로블록스 스토리", ["모두가 놀 때", "혼자 훈련한 신입"], "백 일의 결과",
           "ko-KR-HyunsuMultilingualNeural", "upbeat", ["노력파면", "재능파면"], train,
           ["로블록스", "roblox", "로블록스썰", "로블록스 스토리", "노력", "역전", "반전", "shorts"],
           "모두가 놀 때 혼자 훈련한 신입, 대회 날 생긴 일\n다음 썰이 궁금하면 좋아요, 댓글 부탁드려요\n#로블록스 #로블록스썰 #shorts")
for e in (ep5, ep6):
    p = EP / f"{e['clip_tag']}.json"
    p.write_text(json.dumps(e, ensure_ascii=False, indent=1), encoding="utf-8")
    print(p.name, len(e["scenes"]), "장면", round(sum(s["rec"] for s in e["scenes"]), 1), "초(예상)")

# ---------- 7화: 가로등이 빨개지면 말하면 안 되는 마을 (마을 규칙 공포, 인준) — 퀄리티 2단계 시험 편 ----------
R = {"set": "town", "time": "night", "walkers": 3}
def rr(**k): d = dict(R); d.update(k); return d
OFF = [[1, -12]]
red = [
 S(1, "narr", "이 마을엔 규칙이 하나 있다.", rr(cast=[{"who": "hero", "at": [1.5, 12], "walk_to": [1.5, 4], "pose": "walk", "walk_span": [0, 1], "face": "neutral"},
        {"who": "friend", "at": [-1.5, 13], "walk_to": [-1.5, 5], "pose": "walk", "walk_span": [0, 1], "face": "laugh"}],
        cam={"shot": "medium", "on": "hero", "side": 0.4}), sfx=["steps"]),
 S(2, "narr", "가로등이 빨갛게 켜지면,", rr(lamp_red=0.25, cast=[{"who": "hero", "at": [1.5, 4], "face_to": 160, "face": "shock"}],
        cam={"shot": "free", "eye": [5, 2.4, 9], "tgt": [9.5, 8, -10], "eye2": [4.6, 2.2, 7.6], "tgt2": [9.5, 8.5, -16], "fov": 50}), sfx=["sting@0.25"]),
 S(3, "narr", "절대 말을 하면 안 된다.", rr(lamp_red=0.0, cast=[{"who": "hero", "at": [1.5, 4], "face_to": 0, "face": "shock"}],
        cam={"shot": "close", "on": "hero", "punch": [0.2, 0.12]})),
 S(4, "rank", "에이, 그게 말이 돼? 야, 내 말 들려?", rr(lamp_red=0.0, cast=[{"who": "friend", "at": [-1.5, 5], "face_to": "hero", "pose": "laugh", "face": "laugh", "talk": [0.05, 0.9]},
        {"who": "hero", "at": [1.5, 4], "face_to": "friend", "face": "shock"}], cam={"shot": "ots", "on": "hero", "to": "friend", "side": 1}), speaker="친구"),
 S(5, "narr", "친구가 입을 연 순간,", rr(lamp_red=0.0, cast=[{"who": "friend", "at": [-1.5, 5], "face_to": 0, "face": "laugh"}],
        cam={"shot": "close", "on": "friend", "push": True}), sfx=["glitch@0.6"]),
 S(6, "narr", "가로등 하나가 꺼졌다.", rr(lamp_red=0.0, lamp_off=OFF, cast=[{"who": "friend", "at": [-1.5, 5], "face_to": 0, "face": "shock", "vanish_at": 0.55},
        {"who": "hero", "at": [1.5, 4], "face_to": "friend", "face": "shock"}], bursts=[{"at": 0.55, "pos": [-1.5, 3.5, 5], "color": [255, 50, 40], "n": 60}],
        cam={"shot": "free", "eye": [6, 5.5, 14], "tgt": [0, 3, 3], "eye2": [5, 5, 12], "fov": 50}, flash=0.55, flash_amt=0.35, flash_col=[255, 30, 30]),
        sfx=["boom@0.55"], no_cut=True),
 S(7, "narr", "친구는 그 자리에서 사라졌다.", rr(lamp_red=0.0, lamp_off=OFF, cast=[{"who": "hero", "at": [1.5, 4], "face_to": 230, "pose": "tremble", "face": "shock"}],
        cam={"shot": "close", "on": "hero", "side": -0.4}, dark=0.1)),
 S(8, "narr", "나는 숨도 참고 집까지 걸었다.", rr(lamp_red=0.0, lamp_off=OFF, cast=[{"who": "hero", "at": [1.5, 4], "walk_to": [1.5, -8], "pose": "walk", "walk_span": [0, 1], "face": "sad"}],
        cam={"shot": "medium", "on": "hero", "side": 0.4}), sfx=["steps", "heart"]),
 S(9, "narr", "그때 누군가 내 어깨를 잡았다.", rr(lamp_red=0.0, lamp_off=OFF, cast=[{"who": "hero", "at": [1.5, -8], "face_to": 0, "face": "shock"},
        {"who": "friend", "id": "ghost", "at": [0.2, -11.5], "face_to": 20, "pose": "touch", "face": "neutral", "glow_eyes": 0.0, "appear_at": 0.35}],
        cam={"shot": "free", "eye": [4, 4.6, -1], "tgt": [0.8, 4, -9.5], "eye2": [3.4, 4.4, -2.4], "fov": 48, "punch": [0.38, 0.14]}), sfx=["shove@0.35"], no_cut=True),
 S(10, "creep", "너 이름이 뭐야?", rr(lamp_red=0.0, lamp_off=OFF, cast=[{"who": "hero", "at": [1.5, -8], "face_to": 0, "face": "shock", "pose": "tremble"},
        {"who": "friend", "id": "ghost", "at": [0.2, -11.5], "face_to": 20, "face": "neutral"}], cam={"shot": "close", "on": "hero", "push": True}, dark=0.12), speaker="뒤에서"),
 S(11, "narr", "그 목소리는, 사라진 친구 목소리였다.", rr(lamp_red=0.0, lamp_off=OFF, cast=[{"who": "friend", "id": "ghost", "at": [0.2, -11.5], "face_to": 20, "face": "smirk", "glow_eyes": 0.9}],
        cam={"shot": "close", "on": "ghost", "push": True, "shake": [0.6, 1], "shake_amp": 0.1}), sfx=["sting", "boom@0.6"]),
 S(12, "narr", "당신이라면, 대답한다? 안 한다?", rr(lamp_red=0.0, lamp_off=OFF, cast=[{"who": "hero", "at": [1.5, -8], "face_to": 0, "face": "shock"}], cam={"shot": "close", "on": "hero", "push": True})),
 S(13, "narr", "대답하면 좋아요, 끝까지 참으면 댓글! 구독도 꾹!", rr(lamp_red=0.0, lamp_off=OFF, cast=[{"who": "hero", "at": [1.5, -8], "face_to": 0, "face": "determined"}],
        cam={"shot": "close", "on": "hero", "side": 0.3}), rec=4.8),
]
ep7 = base(7, "story11_red_lamp", "가로등이 빨개지면 절대 말하면 안 되는 마을｜로블록스 스토리", ["가로등이 빨개지면", "절대 말하지 마"], "말하면 사라짐",
           "ko-KR-InJoonNeural", "dark", ["대답하면", "끝까지 참으면"], red,
           ["로블록스", "roblox", "로블록스썰", "로블록스 스토리", "이 마을은", "공포", "괴담", "shorts"],
           "가로등이 빨갛게 켜지면, 이 마을에선 절대 말하면 안 된다\n다음 썰이 궁금하면 좋아요, 댓글 부탁드려요\n#로블록스 #로블록스썰 #shorts")
ep7["hl"] = ["빨갛게", "말을", "사라졌다", "이름이", "친구", "대답한다"]
p = EP / f"{ep7['clip_tag']}.json"; p.write_text(json.dumps(ep7, ensure_ascii=False, indent=1), encoding="utf-8")
print(p.name, len(ep7["scenes"]), "장면")
