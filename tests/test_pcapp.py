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
