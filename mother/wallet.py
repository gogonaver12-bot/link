"""클로드 한 달 지갑: 무거운 작업만 클로드를 쓰고, 한 달 한도(원)를 절대 넘지 않게 막는다.

- 부르기 전에 '이번 호출이 가장 비쌀 때의 값'을 먼저 떼어 놓는다(예약). 이번 달 누적 + 예약이 한도를 넘으면 부르지 않는다.
- 장부는 이 저장소의 claude-budget 가지 ledger.json 한 파일. 깃허브가 '읽은 뒤 바뀌지 않았을 때만' 저장해 주므로
  여러 작업이 동시에 돌아도 한도가 겹쳐 새지 않는다.
- 장부를 못 읽거나 못 쓰면 클로드를 부르지 않는다(무료 AI로 넘어감).
- 결과를 알 수 없는 호출(시간초과 등)은 예약한 값을 그대로 쓴 돈으로 친다.
설정: config.yaml 의 claude. 장부에는 금액·횟수·담당 이름만 남긴다(키·내용 없음).
"""
import base64
import datetime as dt
import fnmatch
import json
import math
import os
import random
import time
import uuid

import requests

from . import store

BRANCH, FILE = "claude-budget", "ledger.json"
KST = dt.timezone(dt.timedelta(hours=9))
TRIES = 10


class Blocked(RuntimeError):
    """클로드를 부르면 안 됨 → 부른 쪽은 무료 AI로 넘어간다."""


class _Conflict(Exception):
    pass


def _cfg():
    return store.cfg()["claude"]


def is_heavy(agent):
    return bool(agent) and any(fnmatch.fnmatchcase(agent, pat) for pat in _cfg()["heavy"])


def limit_usd():
    c = _cfg()
    usd = float(c["monthly_krw"]) / (float(c["krw_per_usd"]) * float(c["fees"]))
    if not math.isfinite(usd) or usd < 0:
        raise Blocked("클로드 한도 설정이 잘못됨")
    return usd


def month():
    return store.now().astimezone(KST).strftime("%Y-%m")


# ───────────────────────── 장부 읽기·쓰기 ─────────────────────────
def _api():
    tok, repo = os.getenv("LINK_BUDGET_TOKEN"), os.getenv("GITHUB_REPOSITORY")
    if not tok or not repo:
        raise Blocked("클로드 장부에 연결할 수 없음(깃허브 자동 작업 밖)")
    return f"https://api.github.com/repos/{repo}/contents/{FILE}", {
        "Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json", "Cache-Control": "no-cache"}


def _num(x):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) or x < 0:
        raise ValueError("금액이 이상함")
    return float(x)


def _load():
    """반환: (장부, 판 번호). 없거나 깨졌으면 Blocked — 새로 만들지 않는다(누적을 0으로 되돌리는 사고 방지)."""
    url, h = _api()
    try:
        r = requests.get(url, headers=h, params={"ref": BRANCH}, timeout=15)
        if r.status_code != 200:
            raise ValueError(f"상태 {r.status_code}")
        d = r.json()
        led = json.loads(base64.b64decode(d["content"]))
        for m in led["months"].values():
            _num(m["spent_usd"])
            for o in m["open"].values():
                _num(o["usd"])
        return led, d["sha"]
    except (requests.RequestException, ValueError, KeyError, TypeError, AttributeError) as e:
        raise Blocked(f"클로드 장부를 못 읽음({type(e).__name__}) → 클로드 안 씀") from e


def _save(led, sha, msg):
    url, h = _api()
    who = {"name": "link-budget", "email": "link-budget@users.noreply.github.com"}
    body = {"message": msg, "branch": BRANCH, "sha": sha, "committer": who, "author": who,
            "content": base64.b64encode((json.dumps(led, ensure_ascii=False, indent=1, sort_keys=True) + "\n").encode()).decode()}
    r = requests.put(url, headers=h, json=body, timeout=20)
    if r.status_code in (409, 422):  # 그 사이 다른 작업이 장부를 바꿈
        raise _Conflict()
    if r.status_code not in (200, 201):
        raise Blocked(f"클로드 장부를 못 씀(상태 {r.status_code}) → 클로드 안 씀")


def _update(change, msg):
    """읽기 → change(장부) → 안 바뀌었을 때만 저장. 겹치면 처음부터 다시. change 가 False 면 이미 반영된 것."""
    for i in range(TRIES):
        led, sha = _load()
        if change(led) is False:
            return
        try:
            return _save(led, sha, msg)
        except (_Conflict, requests.RequestException):  # 연결이 끊겨도 저장됐을 수 있음 → 다시 읽어 확인
            time.sleep(min(0.3 * 2 ** i, 5) * (0.5 + random.random()))
    raise Blocked("클로드 장부가 계속 바빠서 못 씀 → 클로드 안 씀")


def _total(m):
    return m["spent_usd"] + sum(o["usd"] for o in m["open"].values())


def reserve(max_usd, agent):
    """이번 호출의 최대 비용을 떼어 놓는다. 한도를 넘으면 Blocked. 반환: 예약표."""
    amt = math.ceil(_num(max_usd) * 1e6) / 1e6
    lim, key, rid = limit_usd(), month(), uuid.uuid4().hex[:16]

    def change(led):
        m = led["months"].setdefault(key, {"spent_usd": 0.0, "calls": 0, "open": {}})
        if rid in m["open"]:
            return False
        if _total(m) + amt > lim:
            raise Blocked(f"이번 달 클로드 한도({_cfg()['monthly_krw']:,}원)에 닿음 → 무료 AI로 넘김")
        m["open"][rid] = {"usd": amt, "agent": agent, "ts": store.now().isoformat(timespec="seconds")}

    _update(change, f"예약 {agent}")
    return key, rid, amt


def settle(ticket, actual_usd):
    """예약을 실제 쓴 값으로 바꾼다. 실패해도 예약이 남아 한도는 안전하다."""
    key, rid, _ = ticket
    amt = math.ceil(_num(actual_usd) * 1e6) / 1e6

    def change(led):
        m = led["months"].get(key)
        if not m or rid not in m["open"]:
            return False
        del m["open"][rid]
        m["spent_usd"] = round(m["spent_usd"] + amt, 6)
        m["calls"] = m.get("calls", 0) + (1 if amt else 0)

    try:
        _update(change, "정산")
        return True
    except Blocked:
        return False


# ───────────────────────── 한 번에 나갈 수 있는 최대 비용 ─────────────────────────
def price(model):
    p = store.cfg()["pricing_per_mtok"].get(model)
    if not p:
        raise Blocked(f"{model} 가격을 몰라서 클로드 안 씀")
    return p


def worst_usd(model, system, messages, tools, schema, max_tokens):
    """글자 한 바이트를 토큰 하나로 쳐서(실제보다 많게) 입력을 재고, 출력은 허용량을 다 쓴다고 본다."""
    if any("input_schema" not in t for t in tools or []):
        raise Blocked("클로드 웹검색은 값을 미리 못 재서 안 씀")
    if any(not isinstance(m["content"], str) and any(isinstance(b, dict) and b.get("type") in ("image", "document") for b in m["content"])
           for m in messages):
        raise Blocked("그림·문서 입력은 값을 미리 못 재서 안 씀")
    i, o, _ = price(model)
    size = len(json.dumps([system, messages, tools, schema], ensure_ascii=False, default=str).encode("utf-8")) + 3000
    size += max_tokens * sum(1 for m in messages if m["role"] == "assistant" and not isinstance(m["content"], str))  # 안 보이는 생각
    if model.startswith("claude-haiku-5-5") and size > 100_000:  # 긴 입력은 5배
        i, o = i * 5, o * 5
    return (size * i * 1.25 + max_tokens * o) / 1e6


def status():
    """앱·점검용 한 줄. 못 읽으면 그 사실을 말한다."""
    try:
        led, _ = _load()
        m = led["months"].get(month(), {"spent_usd": 0.0, "open": {}})
        won = _total(m) * float(_cfg()["krw_per_usd"]) * float(_cfg()["fees"])
        return f"이번 달 클로드 약 {won:,.0f}원 / {_cfg()['monthly_krw']:,}원 (환율·세금 넉넉히 잡은 값)"
    except Blocked as e:
        return str(e)
