"""영상 올리기 대기열: 도트 원리 upload.txt 해석, 쇼츠 제목, 중복 업로드 막기."""
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / "yt_upload" / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_parse_upload_txt():
    bq = load("build_queue")
    t, d, tags = bq.parse_upload_txt("제목입니다\n\n설명 한 줄\n\n#심장 #shorts #pixelart\n")
    assert t == "제목입니다" and "설명 한 줄" in d and tags == ["심장", "shorts", "pixelart"]


def test_shorts_title():
    up = load("upload")
    assert up.shorts_title({"title": "거울 마을"}).endswith("#shorts")
    assert up.shorts_title({"title": "a #Shorts"}) == "a #Shorts"
    assert len(up.shorts_title({"title": "가" * 200})) <= 100


def test_no_double_upload(tmp_path, monkeypatch):
    up = load("upload")
    q = tmp_path / "q.json"
    q.write_text(json.dumps({"items": [{"id": "x", "status": "uploaded", "youtube_id": "abc", "source": "dot", "title": "t"}]}))
    c = tmp_path / "c.json"
    c.write_text(json.dumps({"channels": [{"key": "dot", "name": "도트"}]}))
    monkeypatch.setattr(up, "QUEUE", q)
    monkeypatch.setattr(up, "CHANNELS", c)
    monkeypatch.setattr(up, "http", lambda *a, **k: pytest.fail("업로드하면 안 됨"))
    monkeypatch.setattr("sys.argv", ["x", "--id", "x", "--channel", "dot"])
    with pytest.raises(SystemExit):
        up.main()


def test_whatif_ko_en_split(monkeypatch):
    bq = load("build_queue")
    files = "w01/video.mp4\nw01/upload.txt\nw01/video_en.mp4\nw01/upload_en.txt\nw02/video.mp4\nw02/upload.txt"
    monkeypatch.setattr(bq, "git", lambda *a, **k: files)
    monkeypatch.setattr(bq, "show", lambda ref, p: ("What if Earth stopped?\n\ndesc\n#whatif #science" if p.endswith("_en.txt") else "지구가 멈추면?\n\n설명\n#만약에"))
    items = {i["id"]: i for i in bq.items_dot("r", "beatscience-media", "bsci", "whatif")}
    assert set(items) == {"bsci-w01", "bsci-w01-en", "bsci-w02"}
    assert items["bsci-w01-en"]["source"] == "whatif_en" and items["bsci-w01-en"]["lang"] == "en"
    assert items["bsci-w01-en"]["path"] == "w01/video_en.mp4" and items["bsci-w01-en"]["tags"] == ["whatif", "science"]
    assert items["bsci-w02"]["source"] == "whatif_ko"


def test_stats_duration_and_reupload_flag():
    st = load("stats")
    assert st.iso_dur("PT59S") == 59 and st.iso_dur("PT1M5S") == 65 and st.iso_dur("bad") is None
    items = [{"youtube_id": "aaaaaaaaaaa"}, {"youtube_id": "bbbbbbbbbbb"}, {"youtube_id": "ccccccccccc", "reupload": True}, {"youtube_id": "ddddddddddd"}]
    found = {"aaaaaaaaaaa": {"views": 10, "duration_s": 40}, "bbbbbbbbbbb": {"views": 3, "duration_s": 40},
             "ccccccccccc": {"views": 1, "duration_s": 300}}
    st.apply(items, found, {"aaaaaaaaaaa": True, "bbbbbbbbbbb": False, "ccccccccccc": True}, "t")
    assert items[0]["stats"]["is_short"] is True and "reupload" not in items[0]
    assert items[1]["stats"]["is_short"] is False and items[1]["reupload"] is True
    assert items[2]["stats"]["is_short"] is False and items[2]["reupload"] is True   # 3분 넘으면 쇼츠 아님
    assert "stats" not in items[3]   # 못 받은 영상은 그대로


def test_stats_no_key_reads_nothing(monkeypatch):
    st = load("stats")
    monkeypatch.setattr(st, "http", lambda *a, **k: (_ for _ in ()).throw(AssertionError("키 없이 호출하면 안 됨")))
    assert st.fetch_videos(["aaaaaaaaaaa"]) == {}


def test_connect_code_from_url():
    cn = load("connect")
    assert cn.code_from("http://localhost/?state=c1&code=4/0AbCd-EF_gh&scope=https://www.googleapis.com/auth/youtube.upload") == "4/0AbCd-EF_gh"
    assert cn.code_from("4/0AbCdEFghij") == "4/0AbCdEFghij"
    assert cn.code_from("http://localhost/?error=access_denied") == ""


def test_connect_start_and_finish(monkeypatch):
    cn = load("connect")
    monkeypatch.setattr(cn, "seal", lambda pk, obj: "SEALED:" + json.dumps(obj, sort_keys=True))
    r = cn.run("start", "beatscience", "pk", "c123456", "", "cid.apps", "sec")
    assert r["ok"] and "redirect_uri=http%3A%2F%2Flocalhost" in r["sealed"] and "cid.apps" in r["sealed"] and "sec" not in r["sealed"].replace("select", "")
    calls = []
    def fake_post(url, data, headers=None):
        calls.append(data)
        return 200, {"refresh_token": "1//rt", "access_token": "at"}
    r = cn.run("finish", "beatscience", "pk", "c123456", "http://localhost/?code=4/0Xyz-abcdefg&scope=x", "cid.apps", "sec",
               exchange=fake_post, title=lambda a: ("Bit science", "UC2FKqGR4lFhu3boTSADdLFw"))
    assert r["ok"] and r["channel_title"] == "Bit science" and "1//rt" in r["sealed"] and "1//rt" not in json.dumps({k: v for k, v in r.items() if k != "sealed"})
    assert calls[0]["code"] == "4/0Xyz-abcdefg" and calls[0]["redirect_uri"] == "http://localhost"
    r = cn.run("finish", "beatscience", "pk", "c123456", "4/0Xyz-abcdefg", "cid", "sec", exchange=lambda *a, **k: (400, {"error": "invalid_grant"}))
    assert not r["ok"] and "만료" in r["error"]
    r = cn.run("start", "beatscience", "pk", "c123456", "", "", "")
    assert not r["ok"] and "Secrets" in r["error"]


def test_save_queue_merge_keeps_parallel_results():
    sq = load("save_queue")
    latest = {"items": [{"id": "a", "status": "uploaded", "youtube_id": "AAA"}, {"id": "b", "status": "ready"}]}
    after = {"items": [{"id": "a", "status": "ready"}, {"id": "b", "status": "uploaded", "youtube_id": "BBB"}, {"id": "c", "status": "ready"}]}
    m = {i["id"]: i for i in sq.merge(latest, after, "b")["items"]}
    assert m["a"]["status"] == "uploaded" and m["a"]["youtube_id"] == "AAA"  # 다른 실행이 올린 것 지킴
    assert m["b"]["youtube_id"] == "BBB" and "c" in m


def private_run(tmp_path, monkeypatch, args, mine="UC1", titles=(), back=None):
    """가짜 유튜브로 한 편 올려 보고 (올림 뒤 대기열 줄, 보낸 공개 상태들, 종료 신호)를 돌려준다."""
    up = load("upload")
    q, c, st = tmp_path / "q.json", tmp_path / "c.json", tmp_path / "s.json"
    q.write_text(json.dumps({"items": [{"id": "x", "status": "ready", "source": "body", "title": "제목 #쇼츠", "video_url": "v", "path": "x.mp4", "privacy": "public"}]}))
    c.write_text(json.dumps({"channels": [{"key": "bodyscience", "name": "몸", "cross_platforms": ["tiktok"]}]}))
    st.write_text(json.dumps({"bodyscience": {"channel_id": "UC1"}}))
    sent = []

    def http(url, data=None, headers=None, method=None, timeout=0):
        J = lambda o: (200, {}, json.dumps(o).encode())
        if url == "v":
            return 200, {}, b"0" * 20000
        if "oauth2" in url:
            return J({"access_token": "a"})
        if "channels?part=id" in url:
            return J({"items": [{"id": mine}]})
        if "contentDetails" in url:
            return J({"items": [{"contentDetails": {"relatedPlaylists": {"uploads": "UU1"}}}]})
        if "playlistItems" in url:
            return J({"items": [{"snippet": {"title": t, "resourceId": {"videoId": "old"}}} for t in titles]})
        if "uploadType" in url:
            sent.append(json.loads(data)["status"]["privacyStatus"])
            return 200, {"Location": "put"}, b""
        if url == "put":
            return J({"id": "abc", "status": {"privacyStatus": back or sent[-1]}})
        sent.append("cross")
        return J({})
    monkeypatch.setattr(up, "QUEUE", q); monkeypatch.setattr(up, "CHANNELS", c); monkeypatch.setattr(up, "STATUS", st); monkeypatch.setattr(up, "http", http)
    for k in ("GOOGLE_OAUTH_CLIENT_ID", "GOOGLE_OAUTH_CLIENT_SECRET", "YT_REFRESH_BODYSCIENCE"):
        monkeypatch.setenv(k, "z")
    monkeypatch.setenv("UPLOADPOST_API_KEY", "u")
    monkeypatch.setattr("sys.argv", ["x", "--id", "x", "--channel", "bodyscience", *args])
    stop = None
    try:
        up.main()
    except SystemExit as e:
        stop = str(e)
    return json.loads(q.read_text())["items"][0], sent, stop


def test_button_upload_is_unchanged(tmp_path, monkeypatch):
    it, sent, stop = private_run(tmp_path, monkeypatch, [], mine="다른 채널", titles=["제목 #쇼츠 #shorts"])   # 단추 길은 전처럼 공개, 새 확인도 안 함
    assert it["status"] == "uploaded" and it["privacy"] == "public" and sent == ["public", "cross"] and stop is None


def test_private_upload(tmp_path, monkeypatch):
    it, sent, stop = private_run(tmp_path, monkeypatch, ["--privacy", "private"], titles=["다른 제목 #shorts"])
    assert it["status"] == "uploaded" and it["yt_privacy"] == it["privacy"] == "private" and it["locked_private"] is False and sent == ["private"] and stop is None


@pytest.mark.parametrize("kw", [{"mine": "UC9"}, {"titles": ["제목 #쇼츠 #shorts"]}])
def test_private_stops_before_upload(tmp_path, monkeypatch, kw):
    it, sent, stop = private_run(tmp_path, monkeypatch, ["--privacy", "private"], **kw)
    assert it["status"] == "failed" and "올리지 않고 멈췄어요" in it["error"] and sent == [] and stop


def test_private_but_public_answer_is_an_error(tmp_path, monkeypatch):
    it, sent, stop = private_run(tmp_path, monkeypatch, ["--privacy", "private"], back="public")
    assert it["status"] == "uploaded" and it["yt_privacy"] == "public" and "멈춰" in stop


def test_connect_refuses_other_channels(monkeypatch):
    """다른 채널을 고르면 열쇠를 돌려주지 않는다. 새 채널은 ID를 몰라도 되지만 다른 자리와 겹치면 안 된다."""
    cn = load("connect")
    monkeypatch.setattr(cn, "seal", lambda pk, obj: "SEALED:" + json.dumps(obj))
    go = lambda ch, who: cn.run("finish", ch, "pk", "c123456", "4/0Xyz-abcdefg", "cid", "sec", exchange=lambda *a, **k: (200, {"refresh_token": "1//rt", "access_token": "at"}), title=lambda a: who)
    sw = "UCoLt2P-hIgVm2scoKcFt-hA"
    assert go("kstory", ("스위치극장", sw))["ok"] and go("horror", ("새 채널", "UCnew"))["ok"]
    for ch, who in (("kstory", ("Bit science", "UC2FKqGR4lFhu3boTSADdLFw")), ("horror", ("스위치극장", sw)), ("horror", ("", "")), ("blocksull", ("몸", "UCAyrKjbZOfGf5FqhlDs04uw"))):
        r = go(ch, who)
        assert not r["ok"] and "sealed" not in r and "저장하지 않았어요" in r["error"]


def test_connect_order_and_secrets():
    d = json.loads((ROOT / "data" / "upload_channels.json").read_text(encoding="utf-8"))
    wf = (ROOT / ".github/workflows/yt-upload.yml").read_text(encoding="utf-8")
    keys = [c["key"] for c in d["channels"]]
    assert d["connect_order"][0] == "kstory" and len(d["connect_order"]) == 8 and set(d["connect_order"]) <= set(keys)
    assert all(wf.count("YT_REFRESH_" + k.upper() + ":") == 3 for k in d["connect_order"])
