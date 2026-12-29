"""유튜브 채널 여덟 개를 창 하나에서 차례로 연결 (PC에서 google_login_all.bat 더블클릭).

브라우저 탭 하나가 '구글에서 채널 고르고 허용' → '저장됨' → 다음 채널로 스스로 넘어간다.
- 받은 연결 키는 GitHub Secrets 로만 바로 보내고, 화면·파일·기록 어디에도 남기지 않는다.
- 다른 채널을 고르면 저장하지 않고 다시 고르게 한다. ID를 모르는 새 채널은 이름과 ID를 보여 주고 확인받는다.
- 추가 설치 없음(파이썬 기본 기능만), 임시 파일 없음.
준비: 같은 폴더의 client_secret.json, GitHub CLI(gh) 로그인.  `--only=kstory,beatmachine` 으로 일부만.
"""
import base64
import hashlib
import html
import json
import os
import secrets
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

REPO = "gogonaver12-bot/link"
SCOPES = "https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly"
HERE = Path(__file__).resolve().parent
PUBLISH = "https://console.cloud.google.com/auth/audience"
AUTH, TOKEN, API = "https://accounts.google.com/o/oauth2/v2/auth", "https://oauth2.googleapis.com/token", "https://www.googleapis.com/youtube/v3/channels?part=snippet&mine=true"


class Stop(Exception):
    pass


def load_client(folder=HERE):
    files = sorted(folder.glob("client_secret*.json"))
    if not files:
        raise Stop("같은 폴더에 client_secret.json 이 없어요. 전에 채널을 연결할 때 쓴 파일을 이 폴더에 넣어 주세요.")
    d = json.loads(files[0].read_text(encoding="utf-8"))
    c = d.get("installed") or d.get("web") or {}
    if not c.get("client_id") or not c.get("client_secret"):
        raise Stop("client_secret.json 안에 필요한 내용이 없어요. 구글 클라우드에서 다시 받아 주세요.")
    return c["client_id"], c["client_secret"]


def load_channels(root=HERE.parents[1]):
    d = json.loads((root / "data" / "upload_channels.json").read_text(encoding="utf-8"))
    by = {c["key"]: c for c in d["channels"]}
    return [by[k] for k in d.get("connect_order", list(by)) if k in by]


def judge(ch, chans, cid, taken):
    """저장해도 되는지: ('ok'|'ask'|'no', 까닭). 짝이 안 맞거나 이미 다른 자리에 쓴 채널이면 'no'."""
    if not cid:
        return "no", "이 계정에는 유튜브 채널이 없어요. 다른 채널을 골라 주세요."
    want = ch.get("expect_id") or ch.get("channel_id")
    for o in chans:
        if o["key"] != ch["key"] and cid in (o.get("expect_id"), o.get("channel_id"), taken.get(o["key"])):
            return "no", f"고르신 채널은 '{o['name']}' 자리예요. 저장하지 않았어요."
    if want:
        return ("ok", "") if cid == want else ("no", "고르신 채널이 이 자리와 달라요. 저장하지 않았어요.")
    return "ask", ""


def gh_ready():
    gh = shutil.which("gh")
    if not gh or subprocess.run([gh, "auth", "status"], capture_output=True).returncode != 0:
        raise Stop("이 컴퓨터의 GitHub 로그인이 안 보여서 연결 키를 안전하게 저장할 수 없어요. 링크 앱의 '채널 한 번에 연결' 버튼을 써 주세요.")
    return gh


def save_secret(gh, key, value):
    r = subprocess.run([gh, "secret", "set", "YT_REFRESH_" + key.upper(), "--repo", REPO], input=value, text=True, capture_output=True)
    return r.returncode == 0


def http_json(url, data=None, bearer=None):
    req = urllib.request.Request(url, data=urllib.parse.urlencode(data).encode() if data else None)
    if bearer:
        req.add_header("Authorization", "Bearer " + bearer)
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.load(r)


class Wizard:
    """화면 순서와 상태. fetch/save 를 바꿔 끼워 시험할 수 있다."""

    def __init__(self, chans, client, save, base, fetch=http_json, every=None):
        self.chans, self.every, self.client, self.save, self.base, self.fetch = chans, every or chans, client, save, base, fetch
        self.i, self.done, self.skipped, self.taken = 0, [], [], {}
        self.key = secrets.token_urlsafe(18)  # 이 창에서만 통하는 표: 다른 웹페이지가 대신 누르지 못하게
        self.state = self.verifier = None
        self.hold = None  # 확인을 기다리는 (연결 키, 이름, ID)
        self.finished = False

    def cur(self):
        return self.chans[self.i] if self.i < len(self.chans) else None

    def google(self):
        self.state, self.verifier = secrets.token_urlsafe(18), secrets.token_urlsafe(48)
        ch = base64.urlsafe_b64encode(hashlib.sha256(self.verifier.encode()).digest()).decode().rstrip("=")
        return AUTH + "?" + urllib.parse.urlencode({"client_id": self.client[0], "redirect_uri": self.base, "response_type": "code", "scope": SCOPES,
                                                    "access_type": "offline", "prompt": "consent select_account", "state": self.state, "code_challenge": ch, "code_challenge_method": "S256"})

    def act(self, a):
        return f"/do?a={a}&k={self.key}"

    def page(self, title, body, go=None, wait=2):
        rows = "".join(f"<li class='{'on' if n == self.i else ''}'>{'✓ ' if c['key'] in self.done else ''}{html.escape(c['name'])}{' (건너뜀)' if c['key'] in self.skipped else ''}</li>" for n, c in enumerate(self.chans))
        meta = f"<meta http-equiv='refresh' content='{wait};url={html.escape(go, quote=True)}'>" if go else ""
        return (f"<!doctype html><html lang=ko><meta charset=utf-8><title>채널 한 번에 연결</title>{meta}<style>body{{font:18px/1.6 'Malgun Gothic',sans-serif;max-width:640px;margin:48px auto;padding:0 20px;color:#16233a}}"
                "h1{font-size:28px}a.b{display:inline-block;background:#1f5fa8;color:#fff;text-decoration:none;padding:14px 26px;border-radius:12px;margin:8px 8px 8px 0;font-weight:700}a.s{color:#51607a;margin-left:8px}"
                "ol{color:#51607a}li.on{color:#16233a;font-weight:700}.w{background:#fdeeee;border-radius:12px;padding:12px 16px}</style>"
                f"<h1>{html.escape(title)}</h1>{body}<ol>{rows}</ol></html>")

    def intro(self):
        return self.page("채널 한 번에 연결", f"<p>먼저 <b>앱 게시</b>를 한 번 눌러 주세요. 안 하면 7일 뒤에 연결이 다시 끊겨요.<br><a class=b href='{PUBLISH}' target=_blank rel=noreferrer>구글 앱 게시 화면 열기</a><br>이미 '프로덕션'이라고 보이면 넘어가세요.</p>"
                         f"<p>그다음 아래를 누르면 채널이 차례로 이어져요. '확인되지 않은 앱'이 나오면 '고급', '이동'을 누르세요.</p><a class=b href='{self.act('go')}'>연결 시작</a>")

    def ask(self, warn=""):
        c = self.cur()
        if not c:
            self.finished = True
            left = [x["name"] for x in self.chans if x["key"] not in self.done]
            return self.page("끝났어요", f"<p>{len(self.done)}개 채널을 연결했어요." + (f" 남은 채널: {html.escape(', '.join(left))}. 이 파일을 다시 열면 이어서 할 수 있어요." if left else "") + "</p><p>이 창은 닫으셔도 돼요.</p>")
        w = f"<p class=w>{html.escape(warn)}</p>" if warn else ""
        return self.page(c["name"], f"{w}<p>구글 화면에서 <b>{html.escape(c['name'])}</b> 채널을 고르고 허용해 주세요.</p><a class=b href='{self.act('go')}'>구글에서 고르기</a><a class=s href='{self.act('skip')}'>건너뛰기</a>", None)

    def saved(self, token, cid):
        c = self.cur()
        if not self.save(c["key"], token):
            return self.ask("GitHub에 저장하지 못했어요. 인터넷을 확인하고 다시 눌러 주세요.")
        self.done.append(c["key"]); self.taken[c["key"]] = cid; self.hold = None; self.i += 1
        n = self.cur()
        return self.page(f"{c['name']} 연결됐어요", f"<p>{'곧 다음 채널 ' + html.escape(n['name']) + '(으)로 넘어가요.' if n else '마지막 채널이에요.'}</p><a class=b href='{self.act('go')}'>바로 넘어가기</a>" + (f"<a class=s href='{self.act('skip')}'>다음 채널 건너뛰기</a>" if n else ""), self.act("go"), 4)

    def callback(self, q):
        st, self.state = self.state, None
        if not st or q.get("state") != st or not self.cur():
            return self.ask("오래된 창이에요. 아래를 다시 눌러 주세요.")
        if not q.get("code"):
            return self.ask("허용을 누르지 않아서 연결하지 않았어요.")
        try:
            t = self.fetch(TOKEN, {"code": q["code"], "client_id": self.client[0], "client_secret": self.client[1], "redirect_uri": self.base, "grant_type": "authorization_code", "code_verifier": self.verifier})
            if not t.get("refresh_token"):
                return self.ask("구글이 연결 키를 주지 않았어요. 다시 눌러 주세요.")
            if "youtube.upload" not in t.get("scope", "youtube.upload"):
                return self.ask("유튜브에 올리는 권한이 체크되지 않았어요. 다음 화면에서 모두 체크해 주세요.")
            it = (self.fetch(API, None, t["access_token"]).get("items") or [{}])[0]
        except (urllib.error.URLError, OSError, ValueError, KeyError):
            return self.ask("구글이 답하지 않았어요. 다시 눌러 주세요.")
        cid, name = it.get("id", ""), (it.get("snippet") or {}).get("title", "")
        v, why = judge(self.cur(), self.every, cid, self.taken)
        if v == "no":
            return self.ask((f"'{name}' 채널을 고르셨어요. " if name else "") + why)
        if v == "ok":
            return self.saved(t["refresh_token"], cid)
        self.hold = (t["refresh_token"], name, cid)
        return self.page(self.cur()["name"], f"<p>고르신 채널이 맞나요?</p><p><b>{html.escape(name)}</b><br>{html.escape(cid)}</p><a class=b href='{self.act('yes')}'>맞아요, 저장</a><a class=s href='{self.act('go')}'>다른 채널 고르기</a>")

    def handle(self, path):
        """→ (상태, 본문 또는 옮겨 갈 주소)"""
        u = urllib.parse.urlsplit(path); q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
        if u.path == "/do":
            if not secrets.compare_digest(q.get("k", ""), self.key):
                return 403, "이 창에서만 누를 수 있어요."
            a = q.get("a")
            if a == "yes" and self.hold:
                return 200, self.saved(self.hold[0], self.hold[2])
            self.hold = None
            if a == "skip" and self.cur():
                self.skipped.append(self.cur()["key"]); self.i += 1
                return 200, self.ask()
            return (302, self.google()) if a == "go" and self.cur() else (200, self.ask())
        if u.path == "/" and ("code" in q or "error" in q):
            return 200, self.callback(q)
        if u.path == "/" and q.get("k") == self.key:
            return 200, self.intro()
        return 404, "없는 화면이에요."


def serve(w, srv):
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            code, body = w.handle(self.path)
            self.send_response(code)
            self.send_header("Cache-Control", "no-store"); self.send_header("Referrer-Policy", "no-referrer")
            if code == 302:
                self.send_header("Location", body); self.end_headers(); return
            self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers(); self.wfile.write(body.encode())

        def log_message(self, *a):  # 주소에 한 번 쓰는 코드가 들어 있어 창에도 남기지 않음
            pass
    srv.RequestHandlerClass = H
    while not w.finished:
        srv.handle_request()


def main():
    only = next((a.split("=", 1)[1].split(",") for a in sys.argv[1:] if a.startswith("--only=")), None)
    client, every, gh = load_client(), load_channels(), gh_ready()
    chans = [c for c in every if not only or c["key"] in only]
    srv = HTTPServer(("127.0.0.1", 0), BaseHTTPRequestHandler)
    base = f"http://127.0.0.1:{srv.server_port}"
    w = Wizard(chans, client, lambda k, v: save_secret(gh, k, v), base, every=every)
    print("브라우저 창에서 이어서 해 주세요. 끝날 때까지 이 검은 창은 열어 두세요.")
    webbrowser.open(f"{base}/?k={w.key}")
    serve(w, srv)
    names = {c["key"]: c["name"] for c in every}
    print("연결됨:", ", ".join(names[k] for k in w.done) or "없음")
    if w.done:  # 앱에 연결 상태가 바로 보이게 '연결 확인'만 부름(올리지 않음)
        subprocess.run([gh, "workflow", "run", "yt-upload.yml", "--repo", REPO, "-f", "action=check"], capture_output=True)


if __name__ == "__main__":
    try:
        main()
    except Stop as e:
        print(f"\n{e}")
    except KeyboardInterrupt:
        pass
    if os.name == "nt":
        input("\nEnter 를 누르면 창이 닫혀요")
