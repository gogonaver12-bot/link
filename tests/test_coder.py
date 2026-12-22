"""coder(클로드 코드식 에이전트)·keys(키 찾기) 오프라인 시험 — 진짜 AI 호출 없이 흐름만 확인."""
import json
import os

from mother import coder, keys, llm, providers


def _fake_world(monkeypatch, fail=("openai",)):
    monkeypatch.setattr(llm, "has_claude", lambda: False)
    monkeypatch.setattr(providers, "available", lambda p: p in ("openai", "groq", "nvidia", "gemini"))
    monkeypatch.setattr(providers, "pick_model", lambda p: f"{p}-m")
    monkeypatch.setattr(providers, "_log", lambda *a, **k: None)
    state = {"step": 0, "calls": []}

    def post(url, headers, body, timeout=120):
        model = body["model"]
        state["calls"].append(model)
        if any(model.startswith(f) for f in fail):
            raise providers.ProviderError(f"{model} 429: rate limit")
        sys_ = body["messages"][0]["content"]
        if "계획 담당" in sys_:
            txt = json.dumps({"goal": "더하기 함수", "steps": ["add.py 작성", "테스트"],
                              "checks": ["python3 -c 'from add import add; assert add(2,3)==5'"], "deliverables": ["add.py"]})
            return {"choices": [{"message": {"content": txt}}]}
        if "검사 담당" in sys_:
            return {"choices": [{"message": {"content": '{"pass": true, "score": 9, "issues": []}'}}]}
        state["step"] += 1
        script = {
            1: ("write_file", {"path": "add.py", "content": "def add(a, b):\n    return a + b\n"}),
            2: ("run", {"cmd": "python3 -c 'from add import add; print(add(2,3))'"}),
            3: ("done", {"summary": "add.py 만들고 확인"}),
        }
        name, args = script.get(state["step"], ("done", {"summary": "끝"}))
        return {"choices": [{"message": {"content": "", "tool_calls": [
            {"id": f"c{state['step']}", "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}]}}]}

    monkeypatch.setattr(providers, "_post", post)
    return state


def test_coder_plans_builds_checks_and_hands_over(monkeypatch, tmp_path):
    from mother import store
    state = _fake_world(monkeypatch)
    monkeypatch.setattr(store, "REPORTS", tmp_path / "rep")
    monkeypatch.setattr(store, "append_jsonl", lambda *a, **k: None)
    r = coder.run("2+3 더하기 함수", workdir=tmp_path / "w", log=lambda *a: None)
    assert r["pass"] is True
    assert (tmp_path / "w" / "add.py").exists()
    # 챗GPT가 한도에 걸리자 다음 AI가 만들기를 이어받음, 세 역할은 서로 다른 AI
    assert any(s.startswith("openai") for s in r["switches"])
    roles = r["roles"]
    assert len({roles["planner"], roles["builder"], roles["checker"]}) == 3
    assert not roles["builder"].startswith("openai")


def test_coder_box_stays_inside_and_hides_keys(tmp_path, monkeypatch):
    monkeypatch.setenv("NVIDIA_API_KEY", "nvapi-secretvalue-123456")
    b = coder.Box(tmp_path)
    assert "error" in coder._call_tool(b, {"function": {"name": "read_file", "arguments": '{"path": "../../etc/passwd"}'}})
    out = b.run("env")
    assert "nvapi-secretvalue" not in out  # 실행 환경에 키 없음
    assert "고침" in (b.write_file("a.txt", "x=1") and b.edit_file("a.txt", "x=1", "x=2"))


def test_keys_find_aliases_and_load(monkeypatch, tmp_path):
    for k in ("OPENAI_API_KEY", "CHATGPT_API", "NVIDIA_API_KEY", "GITHUB_ENV", "GITHUB_ACTIONS"):
        monkeypatch.delenv(k, raising=False)
    env_file = tmp_path / "env"
    monkeypatch.setenv("GITHUB_ENV", str(env_file))
    opened = keys.load(json.dumps({"CHATGPT_API": "sk-aaaaaaaaaaaa", "NVIDIA_API_KEY": "nvapi-bbbbbbbb", "github_token": "x"}))
    assert "NVIDIA_API_KEY" in opened and any(o.startswith("OPENAI_API_KEY") for o in opened)
    assert keys.find_name("챗지피티") in ("OPENAI_API_KEY", "CHATGPT_API")
    assert keys.find_name("엔비디아") == "NVIDIA_API_KEY"
    assert keys.get("nvidia") == "nvapi-bbbbbbbb"
    assert "OPENAI_API_KEY<<" in env_file.read_text()
    assert "github_token" not in env_file.read_text()
    os.environ.pop("CHATGPT_API", None); os.environ.pop("OPENAI_API_KEY", None); os.environ.pop("NVIDIA_API_KEY", None)
