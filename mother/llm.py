"""Claude 호출 래퍼: 무거운 작업만 · 한 달 한도(wallet) · 실패하면 무료 AI · 비용 장부."""
import json
import os

import anthropic

from . import store, wallet

_client = None


class BudgetExceeded(RuntimeError):
    pass


NO_KEY = ("AI 키가 없어요. 저장소 Settings → Secrets → Actions 에 ANTHROPIC_API_KEY "
          "또는 무료 GEMINI_API_KEY(aistudio.google.com)를 넣어주세요.")


ClaudeBlocked = wallet.Blocked  # 가벼운 작업·한도 초과·장부 못 읽음 → 무료 AI로

_claude_down = None  # 크레딧 부족·키 오류가 나면 이번 실행 동안 Claude를 건너뛰고 무료 AI로 전환


DOWN_HOURS = 12  # 크레딧 부족이면 12시간 동안 Claude를 건너뛰고 그 뒤 한 번 다시 확인 (매 실행마다 실패·에러 기록 반복 방지)


def _down_saved():
    d = store.load_json("claude_down.json", {})
    if not d.get("until"):
        return None
    if store.now().isoformat(timespec="seconds") >= d["until"]:
        return None
    return d.get("why") or "Claude 크레딧 부족 → 무료 AI 사용 중"


def has_claude():
    if not (os.getenv("ANTHROPIC_API_KEY") or os.getenv("ANTHROPIC_AUTH_TOKEN")) or _claude_down:
        return False
    return not _down_saved()


def use_claude(agent):
    """이 담당이 지금 Claude를 써도 되나: 무거운 작업(config claude.heavy)이고 키가 살아 있을 때만."""
    return wallet.is_heavy(agent) and has_claude()


def _check_down(e):
    """복구 안 되는 Claude 오류(잔액 부족·키 오류·권한)면 이번 실행에서 Claude를 끈다."""
    global _claude_down
    msg = str(e).lower()
    if isinstance(e, (anthropic.AuthenticationError, anthropic.PermissionDeniedError)) \
            or any(w in msg for w in ("credit balance", "billing", "api usage limits")):  # 콘솔에서 건 한도에 닿은 것도 포함
        _claude_down = "Claude 크레딧 부족·키 오류 → 무료 AI로 자동 전환"
        import datetime as _dt
        store.save_json("claude_down.json", {"since": store.now().isoformat(timespec="seconds"), "why": _claude_down,
                                             "until": (store.now() + _dt.timedelta(hours=DOWN_HOURS)).isoformat(timespec="seconds")})
        store.append_jsonl("errors.jsonl", {"ts": store.now().isoformat(timespec="seconds"), "cmd": "claude",
                                            "error": f"{type(e).__name__}: {str(e)[:300]}", "trace": "", "attempt": 1})
        return True
    return False


def client():
    global _client
    if _client is None:
        _client = anthropic.Anthropic(max_retries=0)  # 자동 재시도는 돈이 두 번 나갈 수 있어 끔. ANTHROPIC_API_KEY 환경변수 사용
    return _client


def cost_usd(model, u):
    table = store.cfg()["pricing_per_mtok"]
    i, o, cr = table.get(model, table["claude-opus-5-5"])
    usd = (u.input_tokens * i
           + (u.cache_creation_input_tokens or 0) * i * 1.25
           + (u.cache_read_input_tokens or 0) * cr
           + u.output_tokens * o) / 1e6
    stu = getattr(u, "server_tool_use", None)
    usd += (getattr(stu, "web_search_requests", 0) or 0) * 0.01  # $10 / 1000 검색
    return usd


def call(tier, system, messages, tools=None, max_tokens=16000, agent="기타", schema=None, model=None):
    """Claude를 부르는 유일한 길. 무거운 작업이 아니거나 한도를 넘으면 ClaudeBlocked."""
    c = store.cfg()
    if not wallet.is_heavy(agent):
        raise ClaudeBlocked(f"가벼운 작업({agent})은 무료 AI로")
    if store.spend_on() >= c["budget"]["daily_usd"]:
        raise ClaudeBlocked("오늘 Claude 예산 소진 → 무료 AI로")
    if not has_claude():
        raise RuntimeError(NO_KEY)
    model = model or c["models"][tier]
    output_config = {"effort": c["effort"][tier]}
    if schema:
        output_config["format"] = {"type": "json_schema", "schema": schema}
    kw = dict(model=model, max_tokens=max_tokens, system=system, messages=messages, output_config=output_config)
    if tools:  # 여러 번 주고받을 때만 캐싱 (한 번짜리는 오히려 25% 비쌈)
        kw.update(tools=tools, cache_control={"type": "ephemeral"})
    ticket = wallet.reserve(wallet.worst_usd(model, system, messages, tools, schema, max_tokens), agent)
    try:
        resp = client().beta.messages.create(**kw)
    except anthropic.APIStatusError as e:
        code = getattr(e, "status_code", 0) or 0
        if 400 <= code < 500 or code == 529:  # 받아 주지 않은 요청은 돈이 안 나감 → 예약 풀기. 그 밖(시간초과·5xx)은 쓴 것으로 침
            wallet.settle(ticket, 0)
        if _check_down(e):
            raise RuntimeError(_claude_down) from e
        raise
    u = resp.usage
    usd = cost_usd(resp.model if resp.model in c["pricing_per_mtok"] else model, u)
    wallet.settle(ticket, usd)
    store.append_jsonl("usage.jsonl", {
        "ts": store.now().isoformat(timespec="seconds"), "agent": agent, "model": resp.model,
        "in": u.input_tokens, "out": u.output_tokens,
        "cache_read": u.cache_read_input_tokens or 0, "usd": round(usd, 5)})
    return resp


def text_of(resp):
    if resp.stop_reason == "refusal":
        d = resp.stop_details
        return f"[요청 거절됨: {getattr(d, 'category', None)}]"
    return "".join(b.text for b in resp.content if b.type == "text").strip()


def ask_json(tier, system, prompt, schema, agent="기타", max_tokens=8000):
    """구조화 출력(JSON). 무거운 작업은 Claude, 가벼운 작업·한도 초과·모든 실패는 무료 AI."""
    from . import providers
    if use_claude(agent):
        try:
            resp = call(tier, system, [{"role": "user", "content": prompt}], schema=schema,
                        agent=agent, max_tokens=max_tokens)
            if resp.stop_reason != "end_turn":  # 거절·잘림·형식 실패
                raise RuntimeError(f"Claude 답을 못 씀: {resp.stop_reason}")
            return json.loads(text_of(resp))
        except Exception as e:
            print(f"(Claude → 무료 AI: {store.redact(str(e))[:120]})")
    return providers.json_complete(system, prompt, schema, agent=agent)
