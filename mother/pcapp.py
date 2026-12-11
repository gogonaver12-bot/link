"""JARVIS PC 프로그램: 폰 앱(app/)과 같은 화면을 내 PC에서 열고, 명령을 GitHub Actions 대신 이 PC에서 바로 실행한다.
python -m mother app   → http://127.0.0.1:8765/app/ (JARVIS.bat 더블클릭과 같음)
PC 전용: 영상공장 대기열 렌더(Supertonic), 인스타 저장소 확인처럼 로그인 브라우저·로컬 모델이 필요한 일.
안전: 127.0.0.1 에서만 열림 · 실행마다 시작 때 만든 키(헤더) + 같은 출처 확인 · `python -m mother <명령>` 만 실행(셸 없음).
"""
import json
import re
import secrets
import shlex
import subprocess
import sys
import threading
import time
import urllib.parse
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KEY = secrets.token_urlsafe(12)
JOBS = {}
PC_ACTIONS = {  # 앱 'PC 전용' 버튼 → 실제 명령 (mother 밖의 것은 여기서만 허용)
    "render": [sys.executable, str(ROOT / "tools" / "local_runner" / "run_local_jobs.py")],
    "insta": [sys.executable, "-m", "mother", "bisa", "인스타 저장소 확인"],
    "update": ["git", "-C", str(ROOT), "pull", "-q", "--rebase", "--autostash", "origin", "main"],
}


def commands():
    """mother 하위 명령 이름 목록 (__main__.py 의 add_parser 에서 읽음)."""
    src = (ROOT / "mother" / "__main__.py").read_text(encoding="utf-8")
    names = set(re.findall(r'add_parser\(\s*"([a-z][a-z-]*)"', src))
    for tup in re.findall(r'for c in \(([^)]*)\):', src):
        names |= set(re.findall(r'"([a-z][a-z-]*)"', tup))
    return names - {"app"}  # 서버 안에서 서버를 또 켜지 않게


def command_args(text):
    """앱이 보낸 명령 문자열 → 실행 인자. mother 하위 명령만, 첫 단어는 영문 소문자 명령이어야 함."""
    parts = shlex.split(text or "")
    if not parts or parts[0] not in commands():
        raise ValueError("명령 형식이 아니에요")
    return [sys.executable, "-m", "mother", *parts]


def _run(jid, args):
    JOBS[jid]["status"] = "running"
    try:
        r = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=3600)
        out = (r.stdout or "") + (("\n" + r.stderr[-1500:]) if r.returncode else "")
        JOBS[jid].update(status="done" if r.returncode == 0 else "error", result=out[-6000:], ended=time.time())
        label = JOBS[jid]["label"]
        tmp = ROOT / "data" / "cache" / f"pc-{jid}.txt"  # 폰 앱과 같은 '최근 명령 결과'에 남김
        tmp.parent.mkdir(parents=True, exist_ok=True)
        tmp.write_text(out, encoding="utf-8")
        subprocess.run([sys.executable, "-m", "mother", "record", str(r.returncode), str(tmp), label],
                       cwd=ROOT, capture_output=True)
        subprocess.run([sys.executable, "-m", "mother", "export"], cwd=ROOT, capture_output=True)
    except Exception as e:
        JOBS[jid].update(status="error", result=f"⚠️ {type(e).__name__}: {str(e)[:200]}", ended=time.time())


class H(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(ROOT), **k)

    def log_message(self, *a):
        pass

    def _json(self, obj, code=200):
        b = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def _allowed(self):
        origin = self.headers.get("Origin", "")
        same = not origin or urllib.parse.urlparse(origin).netloc == self.headers.get("Host", "")
        return same and secrets.compare_digest(self.headers.get("X-Jarvis-Key", ""), KEY)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        if u.path == "/":
            self.send_response(302)
            self.send_header("Location", "/app/")
            self.end_headers()
            return
        if u.path == "/api/job":
            if not self._allowed():
                return self._json({"error": "forbidden"}, 403)
            jid = urllib.parse.parse_qs(u.query).get("id", [""])[0]
            return self._json(JOBS.get(jid) or {"status": "unknown"})
        top = u.path.lstrip("/").split("/")[0]
        if top not in ("app", "data", "reports", "skills", "fitness", "index.html", "workspace"):  # 코드·.env·.git 은 안 보여 줌
            return self._json({"error": "not found"}, 404)
        if top == "data" and u.path.endswith((".env", ".bin", ".key")):
            return self._json({"error": "not found"}, 404)
        return super().do_GET()

    def do_POST(self):
        if not self._allowed():
            return self._json({"error": "forbidden"}, 403)
        n = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(min(n, 20000)) or b"{}")
        try:
            if self.path == "/api/run":
                if body.get("goal"):
                    args, label = [sys.executable, "-m", "mother", "run", body["goal"]], body.get("label") or "목표"
                else:
                    args, label = command_args(body.get("command") or "daily"), body.get("label") or body.get("command", "")[:40]
            elif self.path == "/api/pc" and body.get("action") in PC_ACTIONS:
                args, label = PC_ACTIONS[body["action"]], body.get("label") or body["action"]
            else:
                return self._json({"error": "unknown"}, 404)
        except ValueError as e:
            return self._json({"error": str(e)}, 400)
        jid = secrets.token_hex(4)
        JOBS[jid] = {"status": "queued", "label": label, "started": time.time()}
        threading.Thread(target=_run, args=(jid, args), daemon=True).start()
        return self._json({"id": jid})


def serve(port=8765, open_browser=True):
    srv = ThreadingHTTPServer(("127.0.0.1", port), H)
    url = f"http://127.0.0.1:{port}/app/#pckey={KEY}"
    print(f"🤖 JARVIS PC 실행 중 → {url}\n   이 창을 닫으면 꺼져요.", flush=True)
    if open_browser:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    srv.serve_forever()
