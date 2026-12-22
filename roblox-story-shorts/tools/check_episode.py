"""대본 자동 검사: 만들기 전에 실수를 잡아요. (오류=멈춤, 주의=그냥 진행)"""
import json, sys
from pathlib import Path

SETS = {"hall", "corridor", "yard"}
SHOTS = {"wide", "establish", "follow", "two", "medium", "close", "chest", "hand", "ots", "low", "bigorb"}
POSES = {"stand", "walk", "raise", "point", "touch", "look_hand", "laugh", "cross", "shove", "stagger", "hold"}
FX = {"fire_hand", "ice_burst", "drop_orb", "orb_flicker"}
ELEMS = {"clear", "fire", "ice", "wind", "water", "light", "dim", "white", "off"}
SFX = {"chime", "chime3", "steps", "powerdown", "murmur", "whoosh", "laugh", "fire", "boom", "ice", "shove", "sting"}


def check(ep):
    from storyscene import ROSTER
    out = []
    sc_list = ep.get("scenes", [])
    if not 6 <= len(sc_list) <= 12:
        out.append(f"주의: 장면 {len(sc_list)}개 (6~12개 추천)")
    total = sum(max(2.8, len(s.get("line", "")) * 0.14 + 0.6) for s in sc_list)
    if not 30 <= total <= 70:
        out.append(f"주의: 예상 길이 {total:.0f}초 (30~70초 추천)")
    if "｜" not in ep.get("title", ""):
        out.append("주의: 제목에 '｜시리즈 #N' 꼬리가 없어요")
    if sc_list and len(sc_list[0].get("line", "")) > 28:
        out.append("주의: 첫 장면 대사가 길어요 (2초 안에 꽂히게 28자 이하)")
    if sc_list and "다음 화" in sc_list[-1].get("line", ""):
        out.append("주의: 마지막을 '다음 화'로 끝내기보다 새 정보 한 줄로 끊기")
    ids = set()
    for s in sc_list:
        sid = s.get("id", "?")
        if sid in ids:
            out.append(f"오류: 장면 id 중복 {sid}")
        ids.add(sid)
        if len(s.get("line", "")) > 48:
            out.append(f"주의: {sid} 대사 {len(s['line'])}자 (48자 이하 추천)")
        for f in s.get("sfx", []):
            if f not in SFX:
                out.append(f"오류: {sid} 효과음 '{f}' 없음")
        if "set" not in s:
            if "preset" not in s:
                out.append(f"오류: {sid} set 또는 preset이 필요해요")
            continue
        if s["set"] not in SETS:
            out.append(f"오류: {sid} 배경 '{s['set']}' 없음 ({', '.join(sorted(SETS))})")
        cam = s.get("cam", {})
        if cam.get("shot", "wide") not in SHOTS:
            out.append(f"오류: {sid} 카메라 '{cam.get('shot')}' 없음")
        names = {c.get("who") for c in s.get("cast", [])}
        if cam.get("on") and cam["on"] not in names:
            out.append(f"오류: {sid} 카메라가 보는 '{cam['on']}'이 장면에 없어요")
        for c in s.get("cast", []):
            w = c.get("who")
            if w not in ROSTER:
                out.append(f"오류: {sid} 배역 '{w}' 없음")
            if c.get("pose", "stand") not in POSES:
                out.append(f"오류: {sid} {w} 자세 '{c.get('pose')}' 없음")
            if c.get("fx") and c["fx"] not in FX:
                out.append(f"오류: {sid} {w} 효과 '{c['fx']}' 없음")
            for key in ("orb", "orb_to"):
                if c.get(key) and c[key] not in ELEMS:
                    out.append(f"오류: {sid} {w} 구슬 '{c[key]}' 없음")
            if "at" not in c:
                out.append(f"오류: {sid} {w} 위치(at)가 없어요")
        o = s.get("orb")
        if o:
            for key in ("color", "to"):
                if o.get(key) and o[key] not in ELEMS:
                    out.append(f"오류: {sid} 큰 구슬 '{o[key]}' 없음")
    return out


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    for p in sys.argv[1:]:
        res = check(json.loads(Path(p).read_text(encoding="utf-8")))
        print(p, "문제 없음" if not res else "\n  " + "\n  ".join(res))
