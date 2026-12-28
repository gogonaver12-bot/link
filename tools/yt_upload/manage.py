#!/usr/bin/env python3
"""채널 관리판(앱 '채널 관리' 화면)의 재료를 만든다. 인터넷·키를 쓰지 않고 data/ 파일만 읽고 쓴다.

읽기: upload_queue.json(영상·성적) · upload_channels.json · upload_channel_status.json(구독자)
      channel_lessons.json(사람·Claude가 직접 본 고칠 점) · video_notes.json(민님이 앱에 적은 '고쳐 주세요')
쓰기: video_history.json  영상·채널 성적을 하루 한 줄씩 쌓음(나중에 '올린 지 2일째' 끼리 비교)
      channel_plan.json   채널마다 올릴 추천 3편과 이유, 성적 요약, 다음 영상에 고칠 점
사용: python tools/yt_upload/manage.py
"""
import json
import re
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from math import comb
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
SPREAD = 300        # 이만큼 넘으면 '퍼진 영상'으로 셈(지금 채널들은 0~30회 아니면 400회 이상으로 갈림)
MATURE_H = 48       # 올린 지 48시간 지난 뒤 잰 것만 비교에 씀
MIN_GROUP = 3       # 한쪽에 3편도 없으면 비교하지 않음
TESTS = 4           # 한 번에 보는 비교 수(우연히 하나 걸릴 확률을 그만큼 깎음)
STOP = set("진짜 이유 원리 만약에 what the and you your with from how does why shorts 쇼츠 로블록스 스토리 roblox 로블록스썰 로블록스스토리 "
           "과학 상식 science physics pixel art 도트 픽셀아트 pixelart 몸 인체 있는 없는 하면 되는 왜 어떻게 절대 매일 if were had all".split())
JOSA = re.compile(r"(으로|에서|에게|까지|부터|이나|은|는|이|가|을|를|의|에|로|도|과|와)$")


def load(name, default):
    p = DATA / name
    try:
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default
    except ValueError:
        return default


def save(name, obj):
    (DATA / name).write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def ts(s):
    try:
        d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def title_of(it):
    return it.get("title_edit") or it.get("title") or it["id"]


def words(it):
    """제목과 태그에서 소재 낱말만. 조사를 떼고 흔한 말은 뺀다."""
    raw = re.split(r"[^0-9A-Za-z가-힣]+", title_of(it).split("|")[0].split("｜")[0]) + list(it.get("tags") or [])
    out = set()
    for w in raw:
        w = re.sub(r"\s+", "", str(w)).lower().lstrip("#")
        if re.search("[가-힣]", w) and len(w) > 2:
            w = JOSA.sub("", w)
        if len(w) >= 2 and not w.isdigit() and w not in STOP:
            out.add(w)
    return out


def channel_of(it, channels):
    if it.get("channel"):
        return it["channel"]
    return next((c["key"] for c in channels if it.get("source") in (c.get("sources") or [])), "")


def live_at(it):
    """공개된 시각(예약이면 예약 시각)."""
    return ts(it.get("publish_at")) or ts(it.get("uploaded_at"))


def mature(it):
    up, at = live_at(it), ts((it.get("stats") or {}).get("at"))
    if it.get("status") != "uploaded" or not at or (it.get("stats") or {}).get("privacy") not in ("public", "", None):
        return False
    return up is None or at - up >= timedelta(hours=MATURE_H)


def push_day(rows, row):
    """같은 날이면 바꾸고 아니면 더한다. 최근 90줄만."""
    rows = [r for r in rows if str(r[0])[:10] != str(row[0])[:10]] + [row]
    return sorted(rows, key=lambda r: str(r[0]))[-90:]


def add_history(hist, items, status):
    v, c = hist.setdefault("videos", {}), hist.setdefault("channels", {})
    for it in items:
        s = it.get("stats") or {}
        if it.get("status") == "uploaded" and it.get("youtube_id") and s.get("at"):
            row = [s["at"], s.get("views", 0), s.get("likes", 0), s.get("comments", 0)]
            if s.get("watched") is not None:
                row.append(s["watched"])
            v[it["youtube_id"]] = push_day(v.get(it["youtube_id"], []), row)
    for k, s in status.items():
        if s.get("connected") and s.get("subs") is not None:
            c[k] = push_day(c.get(k, []), [s.get("checked_at", ""), s["subs"], s.get("total_views", 0), s.get("videos", 0)])
    return hist


def rate(vs):
    return sum(1 for v in vs if v >= SPREAD) / len(vs)


def fisher(a, n1, b, n2):
    """두 비율 차이가 우연일 확률(피셔 정확 검정, 양쪽)."""
    k, n = a + b, n1 + n2
    pr = lambda x: comb(n1, x) * comb(n2, k - x) / comb(n, k)
    p0 = pr(a)
    return sum(pr(x) for x in range(max(0, k - n2), min(k, n1) + 1) if pr(x) <= p0 * (1 + 1e-9))


def compare(done, test, yes, no):
    """두 묶음의 '퍼진 비율'을 견준다. 우연으로 보기 어려울 때만 한 줄, 편수가 적으면 '참고'로 낮춰 적는다."""
    a = [i["stats"]["views"] for i in done if test(i)]
    b = [i["stats"]["views"] for i in done if not test(i)]
    if len(a) < MIN_GROUP or len(b) < MIN_GROUP:
        return None
    ra, rb = rate(a), rate(b)
    p = fisher(round(ra * len(a)), len(a), round(rb * len(b)), len(b))
    if abs(ra - rb) < 0.3 or p > 0.1:
        return None
    sure = p * TESTS <= 0.05 and min(len(a), len(b)) >= 8
    pick, r1, n1, r2, n2 = (yes, ra, len(a), rb, len(b)) if ra > rb else (no, rb, len(b), ra, len(a))
    return {"text": pick, "sure": sure, "why": f"{'' if sure else '참고만, 아직 편수가 적어요. '}퍼진 비율 {round(r1 * 100)}%({n1}편) 대 {round(r2 * 100)}%({n2}편)", "gap": round(abs(ra - rb), 2)}


def batch_index(items):
    """한 시간 안에 이어 올린 묶음에서 몇 번째인지."""
    out, last, n = {}, None, 0
    for it in sorted((i for i in items if live_at(i)), key=live_at):
        t = live_at(it)
        n = n + 1 if last and t - last <= timedelta(hours=1) else 1
        out[it["id"]], last = n, t
    return out


def lessons(done, uploaded):
    if len(done) < 5:
        return [{"text": "아직 견줄 영상이 적어요. 5편이 이틀 지나면 고칠 점이 나와요.", "why": f"지금 {len(done)}편", "gap": 0}]
    bi = batch_index(uploaded)
    out = [
        compare(done, lambda i: bi.get(i["id"], 1) <= 3, "한 번에 3편까지만 올리기", "이어서 많이 올려도 괜찮음"),
        compare(done, lambda i: bool(re.search(r"\d", re.sub(r"#\s*\d+", "", title_of(i)))), "제목에 숫자 하나 넣기", "제목에서 숫자 빼기"),
        compare(done, lambda i: "?" in title_of(i), "제목을 질문으로 하기", "제목을 질문 대신 결과로 하기"),
        compare(done, lambda i: (i["stats"].get("duration_s") or 0) <= 35, "35초 안쪽으로 짧게 만들기", "35초보다 조금 길게 만들기"),
    ]
    w = [i for i in done if i["stats"].get("watched") is not None]
    if len(w) >= MIN_GROUP * 2:
        m = median(i["stats"]["watched"] for i in w)
        low = min(w, key=lambda i: i["stats"]["watched"])
        if m < (35 if all(i.get("kind") == "long" for i in w) else 70):
            out.append({"text": "첫 3초에 결과나 사건부터 보여 주기", "why": f"평균 시청률 가운데값 {round(m)}%, 가장 낮은 편 '{title_of(low)[:24]}' {round(low['stats']['watched'])}%", "gap": 0.5})
    out = sorted((x for x in out if x), key=lambda x: -x["gap"])
    return out[:3] or [{"text": "아직 뚜렷한 차이가 없어요. 한 번에 한 가지만 바꿔 보기.", "why": f"{len(done)}편을 견줌", "gap": 0}]


def clean_ok(it):
    d = str(it.get("description") or "")
    return bool(title_of(it).strip()) and bool(d.strip()) and bool(it.get("tags"))


def picks(ready, done, notes, n=3):
    """잘 퍼진 소재와 겹치는 영상부터. 같은 소재가 줄줄이 나오지 않게 한 편 고를 때마다 겹침을 깎는다."""
    base = rate([i["stats"]["views"] for i in done]) if done else 0.5
    g = defaultdict(list)
    for i in done:
        for w in words(i):
            g[w].append(1 if i["stats"]["views"] >= SPREAD else 0)
    val = {w: (sum(h) + 2 * base) / (len(h) + 2) for w, h in g.items() if len(h) >= 2}
    pool = []
    for it in ready:
        if (notes.get(it["id"]) or {}).get("note"):
            continue
        ws = words(it)
        hit = sorted(((val[w], len(g[w]), w) for w in ws if w in val), reverse=True)
        pool.append({"it": it, "ws": ws, "score": (sum(h[0] for h in hit[:3]) + base) / (len(hit[:3]) + 1), "hit": hit})
    out, used = [], set()
    while pool and len(out) < n:
        pool.sort(key=lambda p: (-(p["score"] - 0.15 * len(p["ws"] & used)), not p["it"].get("thumb_url"), p["it"]["id"]))
        p = pool.pop(0)
        used |= p["ws"]
        top = next((h for h in p["hit"] if h[0] > base and sum(g[h[2]]) >= 2), None)
        it = p["it"]
        out.append({"id": it["id"], "reason": f"'{top[2]}' 소재가 {top[1]}편 중 {sum(g[top[2]])}편 퍼졌어요" if top else "새 소재라 반응을 볼 차례예요",
                    "ready": clean_ok(it)})
    return out


def plan(queue, channels, status, hist, notes, manual):
    items, out = queue.get("items", []), {}
    for ch in channels:
        k = ch["key"]
        mine = [i for i in items if channel_of(i, channels) == k]
        up = [i for i in mine if i.get("status") == "uploaded"]
        ready = [i for i in mine if i.get("status") in ("ready", "failed")]
        if ch.get("pending") and not up:
            continue
        got = [i for i in up if (i.get("stats") or {}).get("at")]
        done = [i for i in up if mature(i)]
        views = [i["stats"]["views"] for i in done]
        best = max(done, key=lambda i: i["stats"]["views"], default=None)
        ch_h = hist.get("channels", {}).get(k, [])
        week = [r for r in ch_h if ts(r[0]) and ts(ch_h[-1][0]) - ts(r[0]) >= timedelta(days=6.5)] if ch_h else []
        s = status.get(k, {})
        out[k] = {
            "uploaded": len(up), "ready": len(ready), "noted": sum(1 for i in ready if (notes.get(i["id"]) or {}).get("note")),
            "subs": s.get("subs"), "subs_week": ch_h[-1][1] - week[-1][1] if week else None,
            "views": sum(i["stats"].get("views", 0) for i in got), "likes": sum(i["stats"].get("likes", 0) for i in got),
            "comments": sum(i["stats"].get("comments", 0) for i in got),
            "compared": len(done), "median": round(median(views)) if views else None, "spread": sum(1 for v in views if v >= SPREAD),
            "best": {"id": best["id"], "title": title_of(best), "views": best["stats"]["views"]} if best and best["stats"]["views"] else None,
            "measured_at": max((i["stats"]["at"] for i in got), default=None),
            "picks": picks(ready, done, notes),
            "lessons": (manual.get(k) or [])[:2] + lessons(done, up),
        }
    return out


def main():
    queue = load("upload_queue.json", {"items": []})
    channels = load("upload_channels.json", {"channels": []})["channels"]
    status = load("upload_channel_status.json", {})
    hist = add_history(load("video_history.json", {}), queue["items"], status)
    save("video_history.json", hist)
    out = plan(queue, channels, status, hist, load("video_notes.json", {}), load("channel_lessons.json", {}))
    save("channel_plan.json", {"updated": datetime.now(timezone.utc).isoformat(timespec="seconds"), "channels": out})
    print(f"채널 {len(out)}개, 올릴 추천 {sum(len(c['picks']) for c in out.values())}편")


if __name__ == "__main__":
    main()
