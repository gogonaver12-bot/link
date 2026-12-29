"""여러 채널을 한 창에서 연결하는 도우미: 짝이 안 맞거나 겹친 채널은 저장하지 않는지, 키가 화면에 안 나오는지."""
import html
import importlib.util
import threading
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

P = Path(__file__).resolve().parents[1] / "tools" / "google_login" / "google_login_all.py"
sp = importlib.util.spec_from_file_location("gla", P); g = importlib.util.module_from_spec(sp); sp.loader.exec_module(g)
CH = [{"key": "a", "name": "가", "channel_id": "UCa"}, {"key": "b", "name": "나", "expect_id": "UCb"}, {"key": "n1", "name": "새1"}, {"key": "n2", "name": "새2"}]


def wiz(picks, ok=True):
    saved, it = [], iter(picks)

    def fetch(url, data=None, bearer=None):
        if data:
            assert data["code_verifier"] and data["client_secret"] == "sec"
            return {"refresh_token": "TOK-" + data["code"], "access_token": "x"}
        c = next(it)
        return {"items": [{"id": c, "snippet": {"title": "<b>" + c}}]} if c else {"items": []}
    return g.Wizard(CH, ("cid", "sec"), lambda k, v: saved.append((k, v)) or ok, "http://127.0.0.1:1", fetch), saved


def step(w, code="c"):
    s, url = w.handle(w.act("go")); assert s == 302 and url.startswith("https://accounts.google.com/")
    q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query)); assert q["code_challenge_method"] == "S256" and "sec" not in url.split("scope")[0]
    s, body = w.handle("/?" + urllib.parse.urlencode({"state": q["state"], "code": code})); assert "TOK-" not in body and "<b><b>" not in body and "sec" not in body.split("<style>")[0]
    return html.unescape(body)


def test_order_and_refusals():
    w, saved = wiz(["UCb", "UCa", "UCb", "UCa", "UCnew", "UCnew", "UCnew2"])
    assert "'나' 자리" in step(w) and not saved            # 다른 채널 자리
    assert "연결됐어요" in step(w, "1") and saved == [("a", "TOK-1")]
    step(w, "2"); assert saved[-1] == ("b", "TOK-2")
    assert "'가' 자리" in step(w)                          # 새 자리에 이미 있는 채널
    assert "UCnew" in step(w, "3") and len(saved) == 2      # 새 채널은 보여 주고 기다림
    w.handle(w.act("yes")); assert saved[-1] == ("n1", "TOK-3")
    assert "'새1' 자리" in step(w)                          # 방금 쓴 채널을 또 고름
    step(w, "4"); w.handle(w.act("yes")); assert saved[-1] == ("n2", "TOK-4")
    assert "4개 채널" in w.handle(w.act("go"))[1] and w.finished


def test_guards():
    w, saved = wiz(["UCa"])
    assert w.handle("/do?a=go&k=x")[0] == 403 and w.handle("/?k=x")[0] == 404
    assert "오래된" in w.handle("/?state=zz&code=1")[1]
    s, u = w.handle(w.act("go")); st = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(u).query))["state"]
    assert "허용을" in w.handle(f"/?state={st}&error=access_denied")[1] and "오래된" in w.handle(f"/?state={st}&code=1")[1]
    w.handle(w.act("yes")); assert not saved
    w2, _ = wiz(["UCa"], ok=False); assert "저장하지 못했어요" in step(w2) and w2.i == 0
    for _ in CH: w.handle(w.act("skip"))
    assert w.finished and not saved


def test_server_and_channels():
    w, _ = wiz([]); srv = HTTPServer(("127.0.0.1", 0), BaseHTTPRequestHandler); t = threading.Thread(target=g.serve, args=(w, srv)); t.start()
    b = f"http://127.0.0.1:{srv.server_port}"; assert "앱 게시" in urllib.request.urlopen(f"{b}/?k={w.key}").read().decode()
    for _ in CH: urllib.request.urlopen(b + w.act("skip")).read()
    t.join(5); assert not t.is_alive()
    c = g.load_channels(); assert [x["key"] for x in c] == ["kstory", "beatmachine", "blocksull", "beatscience", "bodyscience", "longform", "horror", "clouder"]
    assert g.judge(c[0], c, "UCoLt2P-hIgVm2scoKcFt-hA", {})[0] == "ok" and g.judge(c[5], c, "UCoLt2P-hIgVm2scoKcFt-hA", {})[0] == "no" and g.judge(c[5], c, "UCzzz", {})[0] == "ask"


if __name__ == "__main__":
    test_order_and_refusals(); test_guards(); test_server_and_channels(); print("google_login_all OK")
