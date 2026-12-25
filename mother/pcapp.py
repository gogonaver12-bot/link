"""JARVIS PC 프로그램: 폰 앱(app/)과 같은 화면을 내 PC에서 열고, 명령을 GitHub Actions 대신 이 PC에서 바로 실행한다.
python -m mother app   → http://127.0.0.1:8765/app/ (JARVIS.bat 더블클릭과 같음)
폰 원격: 폰 앱 'PC 전용' 버튼 → 클라우드가 jarvis/pc_tasks.json 에 넣음(`mother pc ...`) → 켜져 있는 PC 프로그램이 1분마다 받아 실행 → 결과를 올려 폰에 표시.
PC 전용: 영상공장 대기열 렌더(Supertonic), 인스타 저장소 확인처럼 로그인 브라우저·로컬 모델이 필요한 일.
안전: 127.0.0.1 에서만 열림 · 실행마다 시작 때 만든 키(헤더) + 같은 출처 확인 · `python -m mother <명령>` 만 실행(셸 없음).
"""
import json
import os
import shutil
import re
import secrets
import shlex
import subprocess
import sys
import threading
import time
from datetime import datetime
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
    "update": ["git", "-C", str(ROOT), "pull", "--ff-only", "origin", "main"],
}


def load_env(override=True):
    """PC의 .env(키 보관, 저장소엔 안 올라감)를 읽어 실행하는 명령에 넘김. 키 이름 개수만 돌려줌(값은 출력 안 함)."""
    f = ROOT / ".env"
    n = 0
    if f.exists():
        for line in f.read_text(encoding="utf-8-sig").splitlines():
            k, sep, v = line.partition("=")
            k, v = k.strip(), re.split(r"\s+#", v, maxsplit=1)[0].strip().strip('"').strip("'")
            if sep and re.fullmatch(r"[A-Z][A-Z0-9_]*", k) and v:
                if override or k not in os.environ:
                    os.environ[k] = v
                n += 1
    return n


def open_keys():
    """🔑 PC 키 넣기: .env 가 없으면 .env.example 로 만들고 메모장으로 엶. 저장하면 다음 명령부터 바로 적용."""
    f = ROOT / ".env"
    if not f.exists() and (ROOT / ".env.example").exists():
        shutil.copy(ROOT / ".env.example", f)
    if sys.platform == "win32":
        subprocess.Popen(["notepad.exe", str(f)])
        return "📝 메모장에 키 파일(.env)을 열었어요 — '이름=값' 으로 넣고 저장하면 다음 명령부터 적용돼요"
    return f"📝 이 파일에 키를 넣어 주세요: {f}"


def commands():
    """mother 하위 명령 이름 목록 (__main__.py 의 add_parser 에서 읽음)."""
    src = (ROOT / "mother" / "__main__.py").read_text(encoding="utf-8")
    names = set(re.findall(r'add_parser\(\s*"([a-z][a-z-]*)"', src))
    for tup in re.findall(r'for c in \(([^)]*)\):', src):
        names |= set(re.findall(r'"([a-z][a-z-]*)"', tup))
    return names - {"app", "pc"}  # 서버 안에서 서버를 또 켜거나 대기열을 되먹이지 않게


def command_args(text):
    """앱이 보낸 명령 문자열 → 실행 인자. mother 하위 명령만, 첫 단어는 영문 소문자 명령이어야 함."""
    parts = shlex.split(text or "")
    if not parts or parts[0] not in commands():
        raise ValueError("명령 형식이 아니에요")
    return [sys.executable, "-m", "mother", *parts]


def execute(args, label, jid):
    """실행 → (성공?, 출력). 폰 앱과 같은 '최근 명령 결과'에도 남김."""
    load_env()  # 방금 넣은 키도 바로 반영
    r = subprocess.run(args, cwd=ROOT, capture_output=True, encoding="utf-8", errors="replace", timeout=3600, env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    out = (r.stdout or "") + (("\n" + r.stderr[-1500:]) if r.returncode else "")
    out = re.sub(r"(https?://)[^/\s@]+@", r"\1***@", out)
    tmp = ROOT / "data" / "cache" / f"pc-{jid}.txt"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_text(out, encoding="utf-8")
    try:
        rec = subprocess.run([sys.executable, "-m", "mother", "record", str(r.returncode), str(tmp), label], cwd=ROOT, capture_output=True)
        exp = subprocess.run([sys.executable, "-m", "mother", "export"], cwd=ROOT, capture_output=True)
    finally:
        tmp.unlink(missing_ok=True)
    if rec.returncode:
        out += f"\n최근 명령 기록 실패 (코드 {rec.returncode})"
    if exp.returncode:
        out += f"\n앱 데이터 갱신 실패 (코드 {exp.returncode}) — 영상 제작 자체와는 별개입니다."
    return r.returncode == 0 and rec.returncode == 0 and exp.returncode == 0, out


def _run(jid, args):
    JOBS[jid]["status"] = "running"
    try:
        ok, out = execute(args, JOBS[jid]["label"], jid)
        JOBS[jid].update(status="done" if ok else "error", result=out[-6000:], ended=time.time())
    except Exception as e:
        JOBS[jid].update(status="error", result=f"⚠️ {type(e).__name__}: {str(e)[:200]}", ended=time.time())


# ───────── 폰 → PC 원격 대기열 ─────────
TASKS = ROOT / "jarvis" / "pc_tasks.json"
LABELS = {"render": "PC 영상공장 렌더", "insta": "인스타 저장소 확인", "update": "자비스 업데이트"}


def _load():
    try:
        return json.loads(TASKS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"tasks": [], "seen": ""}


def _save(d):
    d["tasks"] = d["tasks"][-30:]
    TASKS.parent.mkdir(parents=True, exist_ok=True)
    TASKS.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def add_task(action, command=""):
    """(클라우드/폰) PC가 할 일을 대기열에 넣음."""
    if action == "list":
        d = _load()
        rows = [f"{'✅' if t['status'] == 'done' else '⚠️' if t['status'] == 'failed' else '⏳'} {t['label']} · {t['ts'][5:16]}" for t in d["tasks"][-8:]]
        return (f"🖥 PC 마지막 응답: {d.get('seen') or '아직 없음'}\n" + "\n".join(rows)) if rows else "🖥 PC 대기열이 비어 있어요"
    if action == "cmd":
        try:
            command_args(command)  # 형식 먼저 검사
        except ValueError:
            return f"⚠️ PC에서 실행할 수 없는 명령이에요: {command[:40]}"
    elif action not in PC_ACTIONS:
        return f"할 수 있는 일: {', '.join(PC_ACTIONS)}, cmd \"명령\", list"
    d = _load()
    t = {"id": secrets.token_hex(4), "action": action, "command": command, "status": "pending",
         "label": LABELS.get(action) or f"PC: {command[:40]}", "ts": datetime.now().isoformat(timespec="seconds")}
    d["tasks"].append(t)
    _save(d)
    return f"📨 PC에 보냄: {t['label']}\n🖥 PC에서 JARVIS 프로그램이 켜져 있으면 1분 안에 시작해요 (마지막 응답: {d.get('seen') or '아직 없음'})"


def _git(*a):
    return subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, encoding="utf-8", errors="replace")


def _git_ok(*args):
    result = _git(*args)
    if result.returncode:
        raise RuntimeError(f"Git {args[0]} 실패 (코드 {result.returncode}) — PC 상태 확인 필요")
    return result.stdout.strip()


def _result_marker():
    p = Path(_git_ok("rev-parse", "--git-path", "jarvis-pc-pending-result.json"))
    return p if p.is_absolute() else ROOT / p


def _retry_saved_result(marker):
    if not marker.exists():
        return
    saved = json.loads(marker.read_text(encoding="utf-8"))
    if _git_ok("rev-parse", "HEAD") != saved["head"]:
        raise RuntimeError("미전송 결과 이후 로컬 커밋이 변경됨 — 원래 작업을 다시 실행하지 않고 보류")
    for _ in range(3):
        if _git("push", "-q", "origin", "HEAD:main").returncode == 0:
            marker.unlink()
            return
        # Only this known local result commit may be rebased. Never force push.
        if _git_ok("log", "-1", "--format=%s") != saved["subject"]:
            break
        if _git_ok("status", "--porcelain", "--untracked-files=no"):
            break
        if _git("pull", "-q", "--rebase", "origin", "main").returncode:
            break
        if _git_ok("log", "-1", "--format=%s") != saved["subject"]:
            # The identical commit may have been delivered in the meantime.
            if _git("merge-base", "--is-ancestor", saved["head"], "origin/main").returncode == 0:
                marker.unlink()
                return
            break
        saved["head"] = _git_ok("rev-parse", "HEAD")
        marker.write_text(json.dumps(saved), encoding="utf-8")
    raise RuntimeError("결과 전송 실패 — 로컬 결과를 보존했고 다음 확인 때 전송만 재시도합니다")


def poll_once():
    """Fetch latest tasks; retry saved result transmission without rerendering."""
    marker = _result_marker()
    _retry_saved_result(marker)
    _git_ok("pull", "-q", "--ff-only", "origin", "main")
    if int(_git_ok("rev-list", "--count", "origin/main..HEAD") or "0"):
        raise RuntimeError("PC에 미전송 로컬 커밋이 있음 — 자동 전송하지 않고 보류")
    d = _load()
    todo = [t for t in d["tasks"] if t["status"] == "pending"]
    if not todo:
        return 0
    for t in todo:
        t["status"] = "running"
        try:
            args = command_args(t["command"]) if t["action"] == "cmd" else PC_ACTIONS[t["action"]]
            ok, out = execute(args, t["label"], t["id"])
        except Exception as e:
            ok, out = False, f"⚠️ {type(e).__name__}: {str(e)[:200]}"
        t.update(status="done" if ok else "failed", result=out[-1500:], done=datetime.now().isoformat(timespec="seconds"))
        d["seen"] = t["done"]
        _save(d)
    _git_ok("add", "--", *[x for x in ("jarvis", "data", "reports", "app/previews") if (ROOT / x).exists()])
    subject = "pc: 폰 작업 " + ",".join(t["id"] for t in todo)
    _git_ok("commit", "-qm", subject)
    marker.write_text(json.dumps({"head": _git_ok("rev-parse", "HEAD"), "subject": subject}), encoding="utf-8")
    _retry_saved_result(marker)
    return len(todo)


def _poller(every=60):
    while True:
        try:
            n = poll_once()
            if n:
                print(f"📨 폰에서 보낸 일 {n}개 처리함", flush=True)
        except Exception as e:  # 네트워크 끊김 등은 다음 차례에 다시
            print(f"⚠️ 대기열 확인 실패: {e}", flush=True)
        time.sleep(every)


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
        if top not in ("app", "data", "reports", "skills", "fitness", "index.html", "workspace", "jarvis"):  # 코드·.env·.git 은 안 보여 줌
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
            elif self.path == "/api/pc" and body.get("action") == "keys":
                jid = secrets.token_hex(4)
                JOBS[jid] = {"status": "done", "label": "PC 키 넣기", "result": open_keys(), "started": time.time()}
                return self._json({"id": jid})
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
    n = load_env()
    print(f"🔑 PC 키 {n}개 읽음 (.env)" if n else "🔑 PC 키가 아직 없어요 — 앱 더보기 → PC 전용 → 🔑 PC 키 넣기", flush=True)
    url = f"http://127.0.0.1:{port}/app/#pckey={KEY}"
    print(f"🤖 JARVIS PC 실행 중 → {url}\n   이 창을 닫으면 꺼져요.", flush=True)
    if (ROOT / ".git").exists():
        threading.Thread(target=_poller, daemon=True).start()
        print("📱 폰 원격 켜짐: 폰 앱 더보기 → PC 전용 버튼을 누르면 1분 안에 이 PC에서 실행돼요.", flush=True)
    if open_browser:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    srv.serve_forever()
