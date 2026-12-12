import json
import threading
import time
import urllib.request
import urllib.error

import pytest

from mother import pcapp


def test_command_args_only_mother():
    assert pcapp.command_args('film "비행기" --aspect 9:16')[-4:] == ["film", "비행기", "--aspect", "9:16"]
    for bad in ["", "rm -rf /", "../x", "Film x", "&& calc"]:
        with pytest.raises(ValueError):
            pcapp.command_args(bad)


@pytest.fixture(scope="module")
def server():
    srv = pcapp.ThreadingHTTPServer(("127.0.0.1", 0), pcapp.H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def _req(url, body=None, key=None, origin=None):
    h = {"Content-Type": "application/json"}
    if key:
        h["X-Jarvis-Key"] = key
    if origin:
        h["Origin"] = origin
    r = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None, headers=h)
    try:
        with urllib.request.urlopen(r) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def test_serves_app_hides_code(server):
    assert _req(server + "/app/index.html")[0] == 200
    assert _req(server + "/mother/pcapp.py")[0] == 404
    assert _req(server + "/.git/config")[0] == 404


def test_run_needs_key_and_same_origin(server):
    assert _req(server + "/api/run", {"command": "status"})[0] == 403
    assert _req(server + "/api/run", {"command": "status"}, pcapp.KEY, "http://evil.example")[0] == 403
    assert _req(server + "/api/run", {"command": "rm -rf /"}, pcapp.KEY)[0] == 400
    code, body = _req(server + "/api/run", {"command": "--help"}, pcapp.KEY)
    assert code == 400


def test_run_job_finishes(server, monkeypatch):
    monkeypatch.setattr(pcapp, "command_args", lambda t: ["python", "-c", "print('hi')"])
    monkeypatch.setattr(pcapp.subprocess, "run", _fake_run)
    code, body = _req(server + "/api/run", {"command": "status"}, pcapp.KEY)
    jid = json.loads(body)["id"]
    for _ in range(50):
        j = json.loads(_req(server + f"/api/job?id={jid}", key=pcapp.KEY)[1])
        if j["status"] == "done":
            break
        time.sleep(0.05)
    assert j["status"] == "done" and "hi" in j["result"]


class _R:
    returncode, stdout, stderr = 0, "hi\n", ""


def _fake_run(*a, **k):
    return _R()


def test_phone_to_pc_queue(tmp_path, monkeypatch):
    monkeypatch.setattr(pcapp, "TASKS", tmp_path / "pc_tasks.json")
    git_calls, ran = [], []
    monkeypatch.setattr(pcapp, "_git", lambda *a: git_calls.append(a) or _R())
    monkeypatch.setattr(pcapp, "execute", lambda args, label, jid: ran.append(args) or (True, "끝\n"))
    assert "보냄" in pcapp.add_task("render")
    assert "보냄" in pcapp.add_task("cmd", 'film "블랙홀" --aspect 9:16')
    assert "실행할 수 없는" in pcapp.add_task("cmd", "rm -rf /")
    assert "할 수 있는 일" in pcapp.add_task("hack")
    assert "⏳" in pcapp.add_task("list")
    assert pcapp.poll_once() == 2
    assert ran[0] == pcapp.PC_ACTIONS["render"] and ran[1][-4:] == ["film", "블랙홀", "--aspect", "9:16"]
    d = json.loads(pcapp.TASKS.read_text(encoding="utf-8"))
    assert [t["status"] for t in d["tasks"]] == ["done", "done"] and d["seen"]
    assert any(c[0] == "push" for c in git_calls)
    assert pcapp.poll_once() == 0


def test_load_env_reads_keys_without_printing(tmp_path, monkeypatch):
    monkeypatch.setattr(pcapp, "ROOT", tmp_path)
    (tmp_path / ".env").write_text('GEMINI_API_KEY=abc   # 메모\nGROQ_API_KEY=\n# X=1\nbad line\nOPENAI_API_KEY="q w"\n', encoding="utf-8")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    assert pcapp.load_env() == 2
    import os
    assert os.environ["GEMINI_API_KEY"] == "abc" and os.environ["OPENAI_API_KEY"] == "q w"
