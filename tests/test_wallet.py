"""클로드 한 달 한도(wallet) 시험 — 진짜 클로드·깃허브 호출 없음(가짜 깃허브 장부 + 가짜 클로드)."""
import base64
import datetime as dt
import json
import threading
import types

import anthropic
import pytest
import requests

from mother import coder, keys, llm, providers, store, tools, wallet


class Hub:
    """가짜 깃허브: '읽은 판 그대로일 때만' 저장(진짜와 같은 규칙)."""

    def __init__(self, led=None):
        self.lock, self.n, self.conflicts, self.puts = threading.Lock(), 0, 0, 0
        self.text = json.dumps(led if led is not None else {"v": 1, "months": {}})
        self.get_status, self.lose_reply = 200, 0

    def res(self, code, body=None):
        return types.SimpleNamespace(status_code=code, json=lambda: body)

    def get(self, url, headers=None, params=None, timeout=None):
        assert params == {"ref": "claude-budget"} and url.endswith("/repos/o/r/contents/ledger.json")
        with self.lock:
            if self.get_status != 200:
                return self.res(self.get_status, {})
            out = {"sha": str(self.n), "content": base64.b64encode(self.text.encode()).decode()}
        threading.Event().wait(0.003)  # 읽고 쓰는 사이에 다른 작업이 끼어들게
        return self.res(200, out)

    def put(self, url, headers=None, json=None, timeout=None):
        with self.lock:
            self.puts += 1
            if json["sha"] != str(self.n):
                self.conflicts += 1
                return self.res(409)
            self.text, self.n = base64.b64decode(json["content"]).decode(), self.n + 1
            if self.lose_reply:
                self.lose_reply -= 1
                raise requests.ConnectionError("답을 못 받음")
        return self.res(200)

    @property
    def month(self):
        return json.loads(self.text)["months"].get(wallet.month(), {"spent_usd": 0, "open": {}})

    @property
    def total(self):
        return wallet._total(self.month)


class Claude:
    """가짜 클로드. out: 답(글) 또는 예외."""

    def __init__(self, out="답", usage=(1000, 500), stop="end_turn"):
        self.calls, self.out, self.usage, self.stop = [], out, usage, stop
        self.beta = types.SimpleNamespace(messages=types.SimpleNamespace(create=self.create))

    def create(self, **k):
        self.calls.append(k)
        if isinstance(self.out, Exception):
            raise self.out
        u = types.SimpleNamespace(input_tokens=self.usage[0], output_tokens=self.usage[1], cache_creation_input_tokens=0,
                                  cache_read_input_tokens=0, server_tool_use=None)
        return types.SimpleNamespace(model=k["model"], usage=u, stop_reason=self.stop, stop_details=None,
                                     content=[types.SimpleNamespace(type="text", text=self.out)])


def err(cls, msg="x", code=None):
    e = cls.__new__(cls)
    Exception.__init__(e, msg)
    if code:
        e.status_code = code
    return e


@pytest.fixture
def world(monkeypatch, tmp_path):
    for name in ("DATA", "REPORTS", "WORKSPACE"):
        (tmp_path / name).mkdir()
        monkeypatch.setattr(store, name, tmp_path / name)
    monkeypatch.setattr(tools, "CACHE", tmp_path)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "fake")
    monkeypatch.setenv("LINK_BUDGET_TOKEN", "fake-token")
    monkeypatch.setenv("GITHUB_REPOSITORY", "o/r")
    monkeypatch.setattr(llm, "_claude_down", None)
    monkeypatch.setattr(providers, "available", lambda p: p in ("gemini", "openai", "anthropic"))
    monkeypatch.setattr(providers, "pick_models", lambda p, n=1: [f"{p}-m"])
    monkeypatch.setattr(providers, "_post", lambda *a, **k: {"choices": [{"message": {"content": '{"by": "free"}'}}], "usage": {}})
    hub = Hub()
    monkeypatch.setattr(wallet.requests, "get", hub.get)
    monkeypatch.setattr(wallet.requests, "put", hub.put)
    monkeypatch.setattr(wallet.time, "sleep", lambda s: None)

    def claude(*a, **k):
        c = Claude(*a, **k)
        monkeypatch.setattr(llm, "_client", c)
        return c
    return types.SimpleNamespace(hub=hub, claude=claude)


def fill(hub, usd):
    hub.text = json.dumps({"v": 1, "months": {wallet.month(): {"spent_usd": usd, "calls": 1, "open": {}}}})


def test_limit_is_under_10000_won_with_room():
    # 지금 환율(약 1,337원)은 물론 20% 가까이 오르고 부가세 10%가 붙어도 만 원 안
    assert wallet.limit_usd() * 1337 * 1.19 * 1.13 <= 10_000
    assert 5 < wallet.limit_usd() < 6
    for m in (store.cfg()["models"]["mother"], store.cfg()["models"]["worker"], store.cfg()["shorts"]["writer"].split(":")[1]):
        assert wallet.price(m)


def test_only_heavy_agents_use_claude(world):
    c = world.claude('{"by": "claude"}')
    for a in ("mother", "coder-planner", "shorts_writer", "story_writer", "order_ppt", "bisa_lecture", "judge"):
        assert llm.ask_json("worker", "s", "p", {"type": "object"}, agent=a) == {"by": "claude"}, a
    n = len(c.calls)
    for a in ("researcher", "estimator", "biz_fixer", "idea_scorer", "investor", "product_planner", "product_writer", "prompt_engineer",
              "cto", "doctor", "blogger", "hook_writer", "bisa", "coder-builder", "coder-checker", "coder-ask", "shorts_feedback", "기타", ""):
        assert llm.ask_json("mother", "s", "p", {"type": "object"}, agent=a) == {"by": "free"}, a
        assert providers.complete(f"질문 {a}", agent=a, spec={"tier": "mother", "tools": [], "model": "anthropic:claude-fable-5-2"})[1] == "gemini:gemini-m"
        with pytest.raises(llm.ClaudeBlocked):
            llm.call("mother", "s", [{"role": "user", "content": "p"}], agent=a)
    assert len(c.calls) == n


def test_actual_cost_is_booked_and_no_paid_extras(world):
    c = world.claude("대본", usage=(3000, 2000))
    assert providers.complete("p", agent="shorts_writer", spec={"tier": "worker", "tools": [], "model": "anthropic:claude-fable-5-2"}) \
        == ("대본", "anthropic:claude-fable-5-2")
    assert world.hub.month["open"] == {} and world.hub.total == pytest.approx(3000 * 8e-6 + 2000 * 40e-6)
    assert not {"fallbacks", "betas", "cache_control", "tools"} & set(c.calls[0])  # 값을 미리 못 재는 옵션 없음
    assert json.loads((store.DATA / "usage.jsonl").read_text())["usd"] == pytest.approx(0.104)


def test_over_limit_goes_free_without_calling(world):
    c = world.claude('{"by": "claude"}')
    fill(world.hub, wallet.limit_usd() - 0.01)
    assert llm.ask_json("mother", "s", "p", {"type": "object"}, agent="mother") == {"by": "free"}
    assert providers.complete("p", agent="story_writer", spec={"model": "anthropic:claude-fable-5-2"})[1] == "gemini:gemini-m"
    seat = coder.Seat("planner")
    assert seat.p == "anthropic"
    coder.Seat.taken, coder.Seat.dead = {}, set()
    assert seat.chat([{"role": "system", "content": "s"}, {"role": "user", "content": "u"}])["content"] == '{"by": "free"}'
    coder.Seat.taken, coder.Seat.dead = {}, set()
    assert c.calls == [] and world.hub.puts == 0


@pytest.mark.parametrize("bad", ["404", "500", "깨진글", "음수", "NaN", "연결끊김", "토큰없음", "모양다름"])
def test_unreadable_ledger_means_no_claude(world, monkeypatch, bad):
    c = world.claude('{"by": "claude"}')
    if bad.isdigit():
        world.hub.get_status = int(bad)
    elif bad == "연결끊김":
        monkeypatch.setattr(wallet.requests, "get", lambda *a, **k: (_ for _ in ()).throw(requests.ConnectionError()))
    elif bad == "토큰없음":
        monkeypatch.delenv("LINK_BUDGET_TOKEN")
    else:
        world.hub.text = {"깨진글": "{", "모양다름": "[]", "음수": '{"months": {"2026-12": {"spent_usd": -5, "open": {}}}}',
                          "NaN": '{"months": {"2026-12": {"spent_usd": NaN, "open": {}}}}'}[bad]
    assert llm.ask_json("mother", "s", "p", {"type": "object"}, agent="mother") == {"by": "free"}
    assert c.calls == []


def test_cannot_write_ledger_means_no_claude(world, monkeypatch):
    c = world.claude('{"by": "claude"}')
    for code in (403, 404, 500, 409):
        monkeypatch.setattr(wallet.requests, "put", lambda *a, **k: types.SimpleNamespace(status_code=code))
        assert llm.ask_json("mother", "s", "p", {"type": "object"}, agent="mother") == {"by": "free"}
    assert c.calls == []


def test_parallel_jobs_never_pass_limit(world):
    lim, ok, no = wallet.limit_usd(), [], []

    def job(i):
        try:
            t = wallet.reserve(0.5, f"mother{i}")
            ok.append(t)
        except wallet.Blocked:
            no.append(i)
    ts = [threading.Thread(target=job, args=(i,)) for i in range(24)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert world.hub.conflicts > 0  # 정말로 겹쳤는지
    assert world.hub.total <= lim and world.hub.total == pytest.approx(0.5 * len(ok)) and 1 <= len(ok) <= int(lim / 0.5)
    assert len(ok) + len(no) == 24


def test_lost_reply_does_not_double_book(world):
    world.hub.lose_reply = 1
    t = wallet.reserve(0.4, "mother")
    assert world.hub.total == pytest.approx(0.4)
    world.hub.lose_reply = 1
    assert wallet.settle(t, 0.1) and world.hub.total == pytest.approx(0.1)


@pytest.mark.parametrize("e,kept", [
    (err(anthropic.AuthenticationError, "401 invalid x-api-key", 401), False),
    (err(anthropic.RateLimitError, "429", 429), False),
    (err(anthropic.BadRequestError, "You have reached your specified API usage limits", 400), False),
    (err(anthropic.InternalServerError, "500", 500), True),
    (err(anthropic.APITimeoutError, "timeout"), True),
    (err(anthropic.APIConnectionError, "conn"), True)])
def test_every_failure_goes_free_and_is_counted_safely(world, e, kept):
    c = world.claude(e)
    assert llm.ask_json("mother", "s", "p", {"type": "object"}, agent="mother") == {"by": "free"}
    assert len(c.calls) == 1
    assert (world.hub.total > 0.1) is kept  # 돈이 나갔을지 모르면 최대값을 쓴 것으로 침
    down = isinstance(e, anthropic.AuthenticationError) or "usage limits" in str(e)
    assert llm.has_claude() is (not down)
    llm.ask_json("mother", "s", "p", {"type": "object"}, agent="mother")
    assert len(c.calls) == (1 if down else 2)


@pytest.mark.parametrize("out,stop", [("", "refusal"), ("{", "max_tokens"), ("", "max_tokens")])
def test_unusable_answer_goes_free(world, out, stop):
    world.claude(out, stop=stop)
    assert llm.ask_json("mother", "s", "p", {"type": "object"}, agent="mother") == {"by": "free"}
    if not out:
        assert providers.complete("p", agent="mother")[1] == "gemini:gemini-m"
    assert world.hub.month["open"] == {} and world.hub.total > 0  # 답을 못 써도 쓴 돈은 적힘


def test_new_month_starts_at_zero_in_korean_time(world, monkeypatch):
    monkeypatch.setattr(store, "now", lambda: dt.datetime(2026, 12, 31, 14, 59, tzinfo=dt.timezone.utc))
    assert wallet.month() == "2026-12"
    fill(world.hub, 5.5)
    with pytest.raises(wallet.Blocked):
        wallet.reserve(0.5, "mother")
    monkeypatch.setattr(store, "now", lambda: dt.datetime(2026, 12, 31, 15, 0, tzinfo=dt.timezone.utc))
    assert wallet.month() == "2027-01" and wallet.reserve(0.5, "mother")
    assert json.loads(world.hub.text)["months"]["2026-12"]["spent_usd"] == 5.5


def test_worst_case_is_above_any_real_bill():
    msg = [{"role": "user", "content": "가나다" * 1000}]
    w = wallet.worst_usd("claude-opus-5-5", "s", msg, None, None, 8000)
    assert w >= (9000 * 4 * 1.25 + 8000 * 20) / 1e6
    with pytest.raises(wallet.Blocked):
        wallet.worst_usd("claude-모르는모델", "s", msg, None, None, 10)
    with pytest.raises(wallet.Blocked):
        wallet.worst_usd("claude-opus-5-5", "s", msg, [{"type": "web_search_20260209", "name": "web_search"}], None, 10)
    with pytest.raises(wallet.Blocked):
        wallet.worst_usd("claude-opus-5-5", "s", [{"role": "user", "content": [{"type": "image"}]}], None, None, 10)


def test_free_ai_keeps_going_when_daily_paid_budget_is_gone(world):
    world.claude('{"by": "claude"}')
    store.append_jsonl("usage.jsonl", {"ts": store.now().isoformat(), "usd": 99})
    assert providers.complete("안녕", agent="researcher")[1] == "gemini:gemini-m"
    assert llm.ask_json("mother", "s", "p", {"type": "object"}, agent="mother") == {"by": "free"}


def test_new_claude_key_wins_over_old_one(monkeypatch, tmp_path):
    monkeypatch.setenv("GITHUB_ENV", str(tmp_path / "env"))
    for k in ("ANTHROPIC_API_KEY", "CLAUDE_API_KEY"):
        monkeypatch.setenv(k, "")
    keys.load(json.dumps({"ANTHROPIC_API_KEY": "old-old-old", "CLAUDE_API_KEY": "new-new-new"}))
    assert keys.get("클로드") == "new-new-new"
    assert (tmp_path / "env").read_text().rstrip().splitlines()[-2] == "new-new-new"


def test_nothing_else_calls_claude_directly():
    root = store.ROOT
    hits = [str(p.relative_to(root)) for d in ("mother", "shorts_factory", "tools", "ai-relay", "stock-coach", "game-review")
            for p in (root / d).rglob("*") if p.suffix in (".py", ".js", ".mjs", ".sh") and "node_modules" not in p.parts
            and any(w in p.read_text(encoding="utf-8", errors="ignore") for w in ("import anthropic", "api.anthropic.com/v1"))]
    assert hits == ["mother/llm.py"]
