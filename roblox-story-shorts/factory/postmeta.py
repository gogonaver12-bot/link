"""편마다 편집 기록·업로드 글·자가 점검(안티 슬롭 + 성장 규칙). 렌더 뒤 실행.
python factory/postmeta.py episodes/X.json out/X.mp4  → out/X.meta.json"""
import json, sys, subprocess, glob, os
from pathlib import Path
HERE = Path(__file__).resolve().parent
RULES = json.loads((HERE / "growth_rules.json").read_text(encoding="utf-8"))

def cut_sheet(ep):
    t = 0.0; rows = []
    for i, sc in enumerate(ep["scenes"]):
        s3 = sc["scene3d"]; cam = s3.get("cam", {}); rec = float(sc["rec"])
        tr = "hard cut" if i else "open"
        if i and any(str(x).startswith(("whoosh", "sting")) for x in sc.get("sfx", [])[:1]): tr = "sound lead-in"
        if i and ep["scenes"][i - 1]["scene3d"].get("set") == s3.get("set") and cam.get("on") == ep["scenes"][i - 1]["scene3d"].get("cam", {}).get("on"):
            tr = "match cut" if tr == "hard cut" else tr
        parts = [(cam, rec * float(s3.get("cut_at", 1)))]
        if s3.get("cam2"): parts.append((s3["cam2"], rec * (1 - float(s3["cut_at"]))))
        for j, (c, L) in enumerate(parts):
            rows.append({"t": round(t, 2), "len": round(L, 2), "scene": sc["id"], "shot": c.get("shot"), "on": c.get("on"),
                         "action": ",".join(sorted({x.get("pose", "") for x in s3.get("cast", [])})),
                         "audio": ([sc["role"]] + [str(x).split("@")[0] for x in sc.get("sfx", [])]) if j == 0 else ["cut-whoosh", sc["role"]],
                         "transition": tr if j == 0 else "hard cut (inner)"})
            t += L
    return rows

def variation(rows):
    bad = 0
    for a, b in zip(rows, rows[1:]):
        ch = (a["shot"] != b["shot"] or a["on"] != b["on"]) + (a["action"] != b["action"]) + (a["audio"] != b["audio"])
        if ch < 2: bad += 1
    return bad

def prev_episode(ep):
    no = ep.get("episode", 0); best = None
    for f in glob.glob(str(HERE.parent / "episodes" / "story*.json")):
        try: e = json.loads(Path(f).read_text(encoding="utf-8"))
        except Exception: continue
        if e.get("episode") == no - 1: best = e
    return best

def meta(ep):
    ch = RULES["channels"]["blocksull"]; com = RULES["common"]
    title = ep["title"].replace("｜로블록스 스토리", "")
    title = (title + f" | 로블록스 썰 {ep['episode']}화")[:com["title"]["max_chars"]]
    extra = [t for t in ep.get("tags", []) if t not in ch["tags"] and t != "shorts"][:4]
    hashtags = list(dict.fromkeys(ch["hashtags"] + ["#" + extra[0].replace(" ", "")] if extra else ch["hashtags"]))[:5]
    hook = ep["scenes"][0]["line"]
    a, b = ep.get("cta", ["A", "B"])
    desc = "\n".join([hook, "", "끝까지 보면 반전이 있어요.", f"너라면 {a}? {b}? 댓글로 알려 주세요.", "", "구독하면 다음 편 알림이 가요.", "", " ".join(hashtags)])
    return {"youtube_shorts": {"title": title, "description": desc, "tags": list(dict.fromkeys(extra + ch["tags"]))[:12],
                               "pinned_comment": f"너라면 {a}야 {b}야? 👇 다음 화도 내일 같은 시간", "post_time_kst": ch["post_time_kst"]},
            "instagram_reels": {"caption": f"{hook}\n\n너라면 {a}? {b}? 댓글로!\n\n" + " ".join(hashtags + ["#릴스", "#reels"]),
                                "cover_text": ep.get("thumb_text", "")}}

def probe(mp4):
    try:
        return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", mp4]))
    except Exception: return None

def main():
    ep = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")); mp4 = sys.argv[2]
    rows = cut_sheet(ep); bad = variation(rows); pv = prev_episode(ep)
    dup = None
    if pv:
        same_lines = len({s["line"] for s in ep["scenes"]} & {s["line"] for s in pv["scenes"]})
        same_look = ep.get("look") == pv.get("look")
        dup = {"prev": pv.get("clip_tag"), "same_lines": same_lines, "same_look": same_look}
    roles = {r for s in ep["scenes"] for r in [s["role"]]}
    sfx_n = sum(len(s.get("sfx", [])) for s in ep["scenes"])
    dur = probe(mp4)
    lo, hi = RULES["channels"]["blocksull"]["length_s"]
    checks = {"variation_ok": bad <= max(1, len(rows) // 8), "dup_ok": not dup or (dup["same_lines"] == 0 and not dup["same_look"]),
              "audio_layers_ok": len(roles) >= 2 and sfx_n >= len(ep["scenes"]) // 2,
              "length_ok": dur is not None and lo - 2 <= dur <= 58, "avg_cut_ok": dur is not None and dur / len(rows) <= (3.6 if ep.get("style2") == "infocard" else 2.8)}
    out = {"cut_sheet": rows, "cuts": len(rows), "avg_cut_s": round(dur / len(rows), 2) if dur else None, "low_variation_cuts": bad,
           "continuity": {"look": ep.get("look"), "vs_prev": dup}, "audio": {"voices": sorted(roles), "sfx": sfx_n, "music": ep.get("music")},
           "meta": meta(ep), "self_check": {**checks, "verdict": "pass" if all(checks.values()) else "hold"}}
    Path(mp4[:-4] + ".meta.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out["self_check"], ensure_ascii=False))

if __name__ == "__main__":
    main()
