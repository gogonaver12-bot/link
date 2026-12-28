"""채널 관리판: 새 조회수 지키기, 추천, 고칠 점, 예약 공개, 댓글 초안, 새 채널 더하기. 인터넷·키 없이 돈다."""
import importlib.util
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location("hub_" + name, ROOT / "tools" / "yt_upload" / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def up(i, views, title="t", hours=100, **k):
    at = datetime(2026, 12, 28, tzinfo=timezone.utc)
    return {"id": i, "status": "uploaded", "youtube_id": "yt" + i, "source": "a", "title": title, "tags": k.pop("tags", []),
            "uploaded_at": (at - timedelta(hours=hours)).isoformat(), "stats": {"views": views, "at": at.isoformat(), "privacy": "public", **k}}


def test_new_stats_survive_save():
    sq = load("save_queue")
    old = {"id": "a", "status": "uploaded", "youtube_id": "A", "stats": {"views": 0, "at": "2026-12-24T01:00:00+00:00"}, "reupload": True}
    new = {**old, "stats": {"views": 1200, "at": "2026-12-28T01:00:00+00:00"}}
    new.pop("reupload")
    got = sq.merge({"items": [old]}, {"items": [new]})["items"][0]
    assert got["stats"]["views"] == 1200 and got["youtube_id"] == "A" and "reupload" not in got
    back = sq.merge({"items": [new]}, {"items": [old]})["items"][0]   # 늦게 끝난 옛 실행이 새 값을 덮지 못함
    assert back["stats"]["views"] == 1200


def test_title_edit_made_during_run_is_kept():
    sq = load("save_queue")
    got = sq.merge({"items": [{"id": "a", "status": "ready", "title": "x", "title_edit": "새 제목"}]}, {"items": [{"id": "a", "status": "ready", "title": "x"}]})
    assert got["items"][0]["title_edit"] == "새 제목"


def test_picks_prefer_spread_topic_and_skip_noted():
    m = load("manage")
    done = [up(str(n), 1200, "능력 뽑기", tags=["능력"]) for n in range(3)] + [up("x" + str(n), 2, "거울 마을", tags=["마을"]) for n in range(3)]
    ready = [{"id": "r1", "status": "ready", "title": "마을 비밀", "tags": ["마을"], "description": "d"},
             {"id": "r2", "status": "ready", "title": "능력 복사", "tags": ["능력"], "description": "d"},
             {"id": "r3", "status": "ready", "title": "능력 정지", "tags": ["능력"], "description": "d"}]
    got = m.picks(ready, done, {"r2": {"note": "목소리 천천히"}})
    assert got[0]["id"] == "r3" and "능력" in got[0]["reason"] and all(p["id"] != "r2" for p in got)


def test_only_mature_public_videos_are_compared():
    m = load("manage")
    assert m.mature(up("a", 5, hours=49)) and not m.mature(up("a", 5, hours=10))
    assert not m.mature(up("a", 0, privacy="private")) and not m.mature({**up("a", 5), "stats": {}})
    late = up("a", 0, hours=100)
    late["publish_at"] = "2026-12-27T12:00:00Z"   # 예약 공개는 공개된 때부터 센다
    assert not m.mature(late)


def test_lessons_need_enough_videos_and_real_gap():
    m = load("manage")
    assert "적어요" in m.lessons([up("a", 1)], [])[0]["text"]
    flat = [up(str(n), 500, "질문?" if n % 2 else "답", hours=100 + 5 * n) for n in range(10)]
    assert "뚜렷한 차이가 없어요" in m.lessons(flat, flat)[0]["text"]
    burst = [up(str(n), 900 if n < 3 else 1, hours=100 - n * 0.01) for n in range(8)]
    assert m.lessons(burst, burst)[0]["text"] == "한 번에 3편까지만 올리기"


def test_history_one_row_a_day():
    m = load("manage")
    it = up("a", 5)
    h = m.add_history({}, [it], {"c": {"connected": True, "subs": 20, "checked_at": "2026-12-28T00:00:00+00:00"}})
    it["stats"].update(views=9, at="2026-12-28T09:00:00+00:00")
    h = m.add_history(h, [it], {})
    assert len(h["videos"]["yta"]) == 1 and h["videos"]["yta"][0][1] == 9 and h["channels"]["c"][0][1] == 20


def test_publish_time_window():
    u, now = load("upload"), datetime(2026, 12, 29, tzinfo=timezone.utc)
    assert u.publish_time("") == "" and u.publish_time("2026-12-29T10:30:00Z", now) == "2026-12-29T10:30:00Z"
    for bad in ("2026-12-29T00:05:00Z", "2027-02-01T00:00:00Z", "내일", "2026-12-29T10:30:00Z; rm"):
        with pytest.raises(ValueError):
            u.publish_time(bad, now)


@pytest.mark.parametrize("when", ["", "2026-12-29T10:30:00Z"])
def test_google_upload_body(monkeypatch, when):
    u, sent = load("upload"), []

    def http(url, data=None, headers=None, method=None, timeout=0):
        sent.append((url, data))
        if "oauth2" in url:
            return 200, {}, b'{"access_token":"t"}'
        if "resumable" in url:
            return 200, {"Location": "https://up"}, b""
        if "thumbnails" in url:
            return 200, {}, b"{}"
        if url.endswith("t.jpg"):
            return 200, {}, b"x" * 5000
        return 200, {}, json.dumps({"id": "vid", "status": {"privacyStatus": "private" if when else "public"}}).encode()
    monkeypatch.setattr(u, "http", http)
    monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_ID", "i")
    monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_SECRET", "s")
    it = {"title": "긴 영상", "source": "history", "kind": "long", "thumb_url": "https://x/t.jpg", "description": "d"}
    r = u.via_google(it, {"key": "history"}, b"v", "refresh", when)
    st = json.loads(next(d for w, d in sent if "resumable" in w))
    assert st["snippet"]["title"] == "긴 영상" and "#shorts" not in st["snippet"]["title"]
    assert st["status"]["privacyStatus"] == ("private" if when else "public") and st["status"].get("publishAt", "") == when
    assert r["locked_private"] is False and r.get("publish_at", "") == when and r["thumb_set"] is True


def test_scheduled_and_long_are_not_flagged_as_bad_shorts():
    s = load("stats")
    items = [{"youtube_id": "a", "kind": "long"}, {"youtube_id": "b"}]
    s.apply(items, {"a": {"privacy": "public", "duration_s": 600}, "b": {"privacy": "private", "duration_s": 30}}, {"a": False, "b": False}, "t")
    assert all(i["stats"]["is_short"] is None and "reupload" not in i for i in items)


def test_comments_only_unanswered_and_no_names():
    c = load("comments")

    def th(i, who, text, replies=()):
        return {"snippet": {"topLevelComment": {"id": i, "snippet": {"authorChannelId": {"value": who}, "authorDisplayName": "비밀이름", "textOriginal": text}}},
                "replies": {"comments": [{"snippet": {"authorChannelId": {"value": r}}} for r in replies]}}
    got = c.unanswered([th("1", "fan", "재밌어요"), th("2", "me", "내 댓글"), th("3", "fan", "왜요?", ["me"])], "me")
    assert [g["cid"] for g in got] == ["1"] and "비밀이름" not in json.dumps(got, ensure_ascii=False)
    assert c.safe_draft("고마워요!") and not c.safe_draft("여기로 오세요 https://x.y") and not c.safe_draft("문의 01012345678")


def test_new_channel_is_one_entry(monkeypatch):
    a, b = load("add_channel"), load("build_queue")
    d = a.add({"channels": []}, a.entry("history", "역사 체험", "long", "en"))
    assert ("history", "history-media", "history", {"kind": "long", "lang": "en"}) in b.media(d["channels"])
    with pytest.raises(ValueError):
        a.add(d, a.entry("history", "또"))
    with pytest.raises(ValueError):
        a.entry("역사", "x")
    k = load("ytkeys")
    monkeypatch.setenv("SECRETS_JSON", json.dumps({"YT_REFRESH_HISTORY": "r"}))
    assert k.refresh("history") == "r" and k.refresh("none") == ""


def test_big_video_url_must_be_our_release(monkeypatch):
    b = load("build_queue")
    monkeypatch.setattr(b, "git", lambda *a, **k: "e1/video_url.txt\ne1/upload.txt\ne2/video_url.txt\ne2/upload.txt")
    monkeypatch.setattr(b, "show", lambda ref, p: {"e1/video_url.txt": b.RELEASE + "v1/e1.mp4\n", "e2/video_url.txt": "https://evil.example/x.mp4"}.get(p, "제목\n\n설명\n태그: 역사"))
    got = list(b.items_dot("r", "history-media", "history", "history"))
    assert [g["id"] for g in got] == ["history-e1"] and got[0]["video_url"].endswith("e1.mp4")


def test_workflow_uploads_only_when_pressed_on_main():
    y = (ROOT / ".github/workflows/yt-upload.yml").read_text(encoding="utf-8")
    assert "github.event.inputs.action == 'upload' && github.ref_name == 'main'" in y
    assert y.count("- cron:") == 1 and y.count("upload.py") == 1
