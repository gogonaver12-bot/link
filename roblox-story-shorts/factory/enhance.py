"""공장 자동 업그레이드(민님 12-22 '퀄리티 5단계'): 목소리 길이가 정해진 뒤 실행.
1) 긴 장면은 한 장면 안에서 다른 각도로 하드컷(cam2) → 컷 평균 2초 안팎
2) 컷마다 짧은 휙 소리
3) 거리 장면에 사람·소품·빛 알갱이(life) 기본
python factory/enhance.py episodes/X.json"""
import json, sys
from pathlib import Path

CUT_OVER = 2.5   # 이보다 긴 장면은 자름

def main_who(sc):
    cam = sc["scene3d"].get("cam", {})
    if cam.get("on"):
        return cam["on"]
    cast = [c for c in sc["scene3d"].get("cast", []) if not c.get("hide")]
    return (cast[0].get("id", cast[0]["who"])) if cast else None

def second_cam(sc):
    s3 = sc["scene3d"]; cam = s3.get("cam", {}); shot = cam.get("shot", "wide"); who = main_who(sc)
    if not who:
        return None
    if shot == "ots" and cam.get("to"):
        return {"shot": "ots", "on": cam["to"], "to": cam["on"], "side": -cam.get("side", 1) or -1}
    if shot in ("close", "chest", "hand"):
        return {"shot": "medium", "on": who, "side": -0.6 if cam.get("side", 0) >= 0 else 0.6}
    if shot == "medium":
        return {"shot": "close", "on": who, "side": 0.5 if cam.get("side", 0) <= 0 else -0.5, "push": True}
    return {"shot": "close", "on": who, "side": 0.3, "push": True}

def main():
    p = Path(sys.argv[1]); ep = json.loads(p.read_text(encoding="utf-8"))
    n = 0
    no = int(ep.get("episode", 1))
    # 편마다 이어지되 달라지는 것(같은 화면 복붙 금지): 색 온도 살짝, 거리 행인 수
    ep.setdefault("look", {"warm": round(((no * 37) % 7 - 3) * 0.012, 3), "sat": round(1.10 + (no % 3) * 0.03, 2)})
    prev = None
    for i, sc in enumerate(ep["scenes"]):
        s3 = sc["scene3d"]
        if s3.get("set") == "town":
            s3.setdefault("life", True)
            s3.setdefault("walkers", 2 + no % 4)
        # 컷별 변주: 앞 컷과 구도·대상이 같으면 각도를 반대로
        cam = s3.setdefault("cam", {"shot": "wide"})
        key = (cam.get("shot"), cam.get("on"), round(float(cam.get("side", 0)), 1))
        if prev == key:
            cam["side"] = -(cam.get("side", 0) or 0.5)
        prev = (cam.get("shot"), cam.get("on"), round(float(cam.get("side", 0)), 1))
        last = i == len(ep["scenes"]) - 1
        if sc.get("rec", 0) > (4.2 if ep.get("style2") == "infocard" else CUT_OVER) and not s3.get("cam2") and not sc.get("no_cut") and not last:
            c2 = second_cam(sc)
            if c2:
                s3["cam2"] = c2; s3["cut_at"] = round(min(0.62, max(0.4, 1.25 / sc["rec"] + 0.1)), 2)
                sc.setdefault("sfx", []).append(f"whoosh@{s3['cut_at'] * sc['rec']:.2f}")
                n += 1
    p.write_text(json.dumps(ep, ensure_ascii=False, indent=1), encoding="utf-8")
    shots = sum(2 if s["scene3d"].get("cam2") else 1 for s in ep["scenes"])
    tot = sum(s["rec"] for s in ep["scenes"])
    print(f"자동 컷 {n}개 추가 → 컷 {shots}개, 평균 {tot / shots:.2f}초")

if __name__ == "__main__":
    main()
