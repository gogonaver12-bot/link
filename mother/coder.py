"""클로드 코드처럼 일하는 에이전트 (다른 AI용).

계획(planner) → 만들기(builder, 도구로 파일 읽기·쓰기·명령 실행) → 검사(명령 + 다른 AI 교차 검사)
→ 실패하면 고쳐서 다시. 한 AI가 한도·오류로 멈추면 같은 대화를 다음 AI로 넘긴다.
세 역할은 서로 다른 AI가 맡는다(겹치지 않게). 키는 링크 메인 Secrets(keys.py)에서 자동으로 찾는다.

실행: python -m mother code "할 일" [--rounds 3] [--turns 40]
"""
import json
import os
import pathlib
import re
import subprocess
import time

from . import keys, llm, providers, store

MINDSET = (store.SKILLS / "claude-code-mindset.md")

ROLE_ORDER = {  # 민님 지정: Claude 계획 · 챗GPT 코드 · 제미나이 그림/컨셉 · NVIDIA 등 무료 AI 보조
    "planner": ["anthropic", "gemini", "openai", "nvidia", "groq", "cerebras", "openrouter", "mistral", "deepseek", "qwen", "together"],
    "builder": ["openai", "groq", "cerebras", "nvidia", "deepseek", "qwen", "openrouter", "gemini", "mistral", "together", "xai", "moonshot"],
    "checker": ["nvidia", "gemini", "groq", "cerebras", "openrouter", "mistral", "openai", "deepseek", "qwen"],
}
SAFE_ENV = ("PATH", "HOME", "LANG", "LC_ALL", "TMPDIR", "PYTHONPATH", "TERM")
MAX_OUT = 6000


def _clip(t, n=MAX_OUT):
    t = store.redact(t)
    return t if len(t) <= n else t[: n // 3] + f"\n…(중간 {len(t) - n}자 생략)…\n" + t[-2 * n // 3:]


# ───────────────────────── 역할 자리(한도 걸리면 다음 AI로) ─────────────────────────
class Seat:
    taken = {}   # role → provider (다른 역할과 겹치지 않게)
    dead = set()  # 이번 실행에서 한도·오류로 멈춘 provider

    def __init__(self, role, needs_tools=False):
        self.role, self.needs_tools = role, needs_tools
        self.p = self.m = None
        self.history = []  # 거쳐간 AI 기록
        self._advance()

    def _usable(self, p):
        if p in Seat.dead or p not in providers.cfgp():
            return False
        if p == "anthropic":
            return (not self.needs_tools) and llm.has_claude()
        if self.needs_tools and not providers.cfgp()[p].get("tools", True):
            return False
        return providers.available(p)

    def _advance(self, reason=""):
        if self.p:
            Seat.dead.add(self.p)
            self.history.append(f"{self.p}:{self.m} ✗ {reason[:80]}")
        others = {v for k, v in Seat.taken.items() if k != self.role}
        force = os.environ.get(f"CODER_{self.role.upper()}", "")  # 예: CODER_BUILDER=mistral:mistral-medium-latest
        if force and ":" in force:
            fp, fm = force.split(":", 1)
            if fp not in Seat.dead and self._usable(fp):
                self.p, self.m = fp, fm
                Seat.taken[self.role] = fp
                return
            self.history.append(f"{force} 못 씀(키 없음·한도) → 기본 순서")
        order = ROLE_ORDER[self.role]
        pool = [p for p in order if self._usable(p) and p not in others] or [p for p in order if self._usable(p)]
        for p in pool:  # 겹치지 않는 AI 먼저, 없으면 겹쳐서라도 계속
            try:
                self.m = store.cfg()["models"]["worker"] if p == "anthropic" else providers.pick_model(p)
            except Exception as e:
                Seat.dead.add(p)
                self.history.append(f"{p} ✗ 모델 목록 {str(e)[:60]}")
                continue
            self.p = p
            Seat.taken[self.role] = p
            return
        self.p = self.m = None
        Seat.taken.pop(self.role, None)

    @property
    def name(self):
        return f"{self.p}:{self.m}" if self.p else "없음"

    def chat(self, messages, tools=None, max_tokens=None):
        """messages(OpenAI 형식)를 보내고 assistant 메시지(dict)를 받는다. 실패하면 다음 AI로 넘겨 재시도."""
        while self.p:
            try:
                if self.p == "anthropic":
                    sys_ = "\n".join(m["content"] for m in messages if m["role"] == "system")
                    rest = [{"role": m["role"], "content": m["content"]} for m in messages if m["role"] in ("user", "assistant")]
                    r = llm.call("worker", sys_, rest, agent=f"coder-{self.role}", model=self.m, max_tokens=max_tokens or 8000)
                    return {"role": "assistant", "content": llm.text_of(r)}
                body = {"model": self.m, "messages": messages}
                if tools:
                    body["tools"] = tools
                d = providers._post(providers.cfgp()[self.p]["base"].rstrip("/") + "/chat/completions",
                                    providers._headers(self.p), body, timeout=180)
                providers._log(self.p, self.m, f"coder-{self.role}", d.get("usage") or {})
                msg = d["choices"][0]["message"]
                return {"role": "assistant", "content": msg.get("content") or "", "tool_calls": msg.get("tool_calls") or []}
            except llm.BudgetExceeded:
                raise
            except Exception as e:  # 한도(429)·잔액·키 오류·시간초과 → 다음 AI가 같은 대화를 이어감
                self._advance(store.redact(str(e)))
        raise RuntimeError(f"{self.role}: 쓸 수 있는 AI가 없어요 ({' / '.join(self.history)[-300:]})")


# ───────────────────────── 만들기 담당의 도구 ─────────────────────────
class Box:
    """작업 폴더 안에서만 읽고 쓰고 실행한다. 실행 환경에는 키를 넣지 않는다."""

    def __init__(self, root):
        self.root = pathlib.Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.done_summary = None

    def _path(self, p):
        q = (self.root / (p or ".")).resolve()
        if q != self.root and self.root not in q.parents:
            raise ValueError("작업 폴더 밖은 못 건드려요")
        return q

    def list_files(self, path="."):
        base = self._path(path)
        rows = []
        for f in sorted(base.rglob("*")):
            if any(x in f.parts for x in (".git", "node_modules", "__pycache__")):
                continue
            if f.is_file():
                rows.append(f"{f.relative_to(self.root)}  ({f.stat().st_size}B)")
        return "\n".join(rows[:300]) or "(비어 있음)"

    def read_file(self, path, start=1, end=0):
        lines = self._path(path).read_text(encoding="utf-8", errors="replace").splitlines()
        end = end or min(len(lines), start + 399)
        return "\n".join(f"{i}\t{l}" for i, l in enumerate(lines[start - 1:end], start)) + \
            (f"\n…(총 {len(lines)}줄)" if end < len(lines) else "")

    def write_file(self, path, content):
        f = self._path(path)
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(content, encoding="utf-8")
        return f"저장: {path} ({len(content)}자)"

    def edit_file(self, path, old, new):
        f = self._path(path)
        t = f.read_text(encoding="utf-8")
        n = t.count(old)
        if n != 1:
            return f"error: old 문자열이 {n}번 나와요 — 앞뒤를 더 넣어 한 곳만 맞게"
        f.write_text(t.replace(old, new), encoding="utf-8")
        return f"고침: {path}"

    def run(self, cmd, timeout=180):
        env = {k: os.environ[k] for k in SAFE_ENV if k in os.environ}
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        try:
            r = subprocess.run(cmd, shell=True, cwd=self.root, env=env, capture_output=True, text=True,
                               timeout=min(int(timeout or 180), 600))
            return f"exit={r.returncode}\n" + _clip((r.stdout or "") + ("\n[stderr]\n" + r.stderr if r.stderr else ""))
        except subprocess.TimeoutExpired:
            return f"exit=124 (시간초과 {timeout}s)"

    def ask_ai(self, prompt, purpose="general"):
        """키가 필요한 AI 호출은 여기서 대신 (키는 작업 폴더로 안 넘어감)."""
        text, who = providers.complete(prompt, system=f"용도: {purpose}. 정확하고 간결하게.", agent="coder-ask")
        return f"[{who}]\n{_clip(text, 4000)}"

    def keys(self):
        return "쓸 수 있는 키(이름만): " + ", ".join(keys.present()) if keys.present() else "키 없음"

    def done(self, summary):
        self.done_summary = summary
        return "끝 신호 받음 — 이제 검사 단계로 넘어감"


def _fn(name, desc, props, req):
    return {"type": "function", "function": {"name": name, "description": desc,
                                             "parameters": {"type": "object", "properties": props, "required": req}}}


S = {"type": "string"}
I = {"type": "integer"}
TOOLS = [
    _fn("list_files", "작업 폴더 파일 목록", {"path": S}, []),
    _fn("read_file", "파일 읽기(줄번호). 고치기 전에 반드시 읽는다", {"path": S, "start": I, "end": I}, ["path"]),
    _fn("write_file", "새 파일 만들기/통째로 쓰기", {"path": S, "content": S}, ["path", "content"]),
    _fn("edit_file", "파일의 한 곳만 바꾸기(old는 정확히 한 번 나와야 함)", {"path": S, "old": S, "new": S}, ["path", "old", "new"]),
    _fn("run", "셸 명령 실행(작업 폴더, 키 없음). 테스트·시뮬레이션·빌드 확인용", {"cmd": S, "timeout": I}, ["cmd"]),
    _fn("ask_ai", "다른 AI에게 질문(그림 프롬프트·자료·번역 등). 키는 자동", {"prompt": S, "purpose": S}, ["prompt"]),
    _fn("keys", "링크 메인에 들어 있는 키 이름 목록", {}, []),
    _fn("done", "모든 검사 명령이 통과한 뒤에만 호출. 한 일을 요약", {"summary": S}, ["summary"]),
]


def _call_tool(box, call):
    name = call["function"]["name"]
    try:
        args = json.loads(call["function"].get("arguments") or "{}")
    except json.JSONDecodeError as e:
        return f"error: 인자 JSON이 깨졌어요 ({e})"
    fn = getattr(box, name, None)
    if not fn or name.startswith("_"):
        return f"error: 없는 도구 {name}"
    try:
        return _clip(str(fn(**args)))
    except TypeError as e:
        return f"error: 인자 오류 {e}"
    except Exception as e:
        return f"error: {type(e).__name__}: {store.redact(str(e))[:400]}"


def _json_of(text):
    t = text or ""
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", t, re.S)
    t = m.group(1) if m else t[t.find("{"): t.rfind("}") + 1]
    return json.loads(t)


def _trim(msgs, limit=110_000):
    """대화가 너무 길면 오래된 도구 결과부터 줄인다(최근 6개는 유지)."""
    total = sum(len(str(m.get("content") or "")) for m in msgs)
    tool_idx = [i for i, m in enumerate(msgs) if m["role"] == "tool"][:-6]
    for i in tool_idx:
        if total <= limit:
            break
        total -= len(msgs[i]["content"]) - 20
        msgs[i]["content"] = "(오래된 결과 생략)"


# ───────────────────────── 전체 흐름 ─────────────────────────
def plan(task, planner):
    sys_ = MINDSET.read_text(encoding="utf-8") + "\n\n너는 계획 담당이다. 코드는 쓰지 말고 계획만 JSON으로."
    ask = (f"할 일: {task}\n\n작업 폴더는 비어 있는 리눅스 폴더(python3, node, bash 있음, 인터넷 가능).\n"
           "JSON만 출력: {\"goal\": 한 문장, \"steps\": [짧은 단계들], "
           "\"checks\": [통과하면 끝이라고 볼 셸 명령들 — exit 0 이면 통과, 실제 동작·계산·시뮬레이션을 확인하는 것], "
           "\"deliverables\": [만들 파일 경로]}")
    for _ in range(3):
        msg = planner.chat([{"role": "system", "content": sys_}, {"role": "user", "content": ask}], max_tokens=4000)
        try:
            p = _json_of(msg["content"])
            if p.get("steps") and p.get("checks"):
                return p
        except (ValueError, json.JSONDecodeError):
            pass
        planner._advance("계획 JSON 형식 오류")
    raise RuntimeError("계획을 못 세웠어요")


def verify(box, pl, task, checker):
    results = []
    for c in pl.get("checks", [])[:8]:
        out = box.run(c, timeout=300)
        results.append({"cmd": c, "ok": out.startswith("exit=0"), "out": out[:1500]})
    files = box.list_files()
    peek = ""
    for d in pl.get("deliverables", [])[:4]:
        try:
            peek += f"\n--- {d} ---\n" + box.read_file(d, 1, 120)
        except Exception as e:
            peek += f"\n--- {d} --- 없음 ({e})"
    sys_ = "너는 검사 담당이다. 만든 AI와 다른 AI다. 엄격하게, 실제 결과만 보고 판단한다."
    ask = (f"할 일: {task}\n목표: {pl.get('goal')}\n\n검사 명령 결과:\n"
           + "\n".join(f"[{'통과' if r['ok'] else '실패'}] {r['cmd']}\n{r['out'][:800]}" for r in results)
           + f"\n\n파일:\n{files[:3000]}\n{_clip(peek, 9000)}\n\n"
           "JSON만: {\"pass\": true/false, \"score\": 0~10, \"issues\": [고칠 점, 구체적으로]}")
    try:
        v = _json_of(checker.chat([{"role": "system", "content": sys_}, {"role": "user", "content": ask}], max_tokens=3000)["content"])
    except Exception as e:
        v = {"pass": all(r["ok"] for r in results), "score": None, "issues": [f"교차 검사 실패: {str(e)[:120]}"]}
    v["checks"] = results
    v["pass"] = bool(v.get("pass")) and all(r["ok"] for r in results)  # 명령이 하나라도 실패면 통과 아님
    return v


def run(task, rounds=3, turns=40, workdir=None, log=print):
    Seat.taken, Seat.dead = {}, set()
    stamp = store.now().strftime("%Y%m%d-%H%M%S")
    box = Box(workdir or (store.WORKSPACE / "agent" / stamp))
    builder = Seat("builder", needs_tools=True)
    planner = Seat("planner")
    checker = Seat("checker")
    log(f"🧠 역할: 계획 {planner.name} · 만들기 {builder.name} · 검사 {checker.name}")
    pl = plan(task, planner)
    log(f"📋 계획 {len(pl['steps'])}단계 · 검사 {len(pl['checks'])}개")

    sys_ = (MINDSET.read_text(encoding="utf-8") + "\n\n너는 만들기 담당이다. 도구로 직접 파일을 만들고 실행해서 확인한다. "
            "말로만 설명하지 말고 도구를 써라. 검사 명령이 모두 통과하면 done 을 호출한다.")
    msgs = [{"role": "system", "content": sys_},
            {"role": "user", "content": f"할 일: {task}\n\n계획:\n{json.dumps(pl, ensure_ascii=False, indent=1)}\n\n지금 시작."}]
    verdict, t0 = None, time.time()
    for rnd in range(1, rounds + 1):
        box.done_summary = None
        for _ in range(turns):
            _trim(msgs)
            m = builder.chat(msgs, tools=TOOLS)
            calls = m.get("tool_calls") or []
            msgs.append({"role": "assistant", "content": m.get("content") or "", **({"tool_calls": calls} if calls else {})})
            if not calls:
                if box.done_summary is None:
                    msgs.append({"role": "user", "content": "도구를 써서 계속하라. 다 됐으면 검사 명령을 run 으로 돌리고 done 호출."})
                    continue
                break
            for c in calls:
                msgs.append({"role": "tool", "tool_call_id": c.get("id", ""), "content": _call_tool(box, c)})
            if box.done_summary is not None:
                break
        verdict = verify(box, pl, task, checker)
        log(f"🔎 {rnd}회차 검사: {'통과' if verdict['pass'] else '실패'} (점수 {verdict.get('score')}, 검사 {sum(r['ok'] for r in verdict['checks'])}/{len(verdict['checks'])})")
        if verdict["pass"]:
            break
        msgs.append({"role": "user", "content": "검사 결과 아직 안 됐다. 원인을 한 줄로 쓰고 고쳐서 다시 확인하라.\n"
                     + json.dumps({"issues": verdict.get("issues", []),
                                   "failed": [r for r in verdict["checks"] if not r["ok"]]}, ensure_ascii=False)[:6000]})
    res = {"ts": store.now().isoformat(timespec="seconds"), "task": task[:300], "pass": bool(verdict and verdict["pass"]),
           "score": verdict.get("score") if verdict else None, "rounds": rnd, "sec": round(time.time() - t0),
           "roles": {"planner": planner.name, "builder": builder.name, "checker": checker.name},
           "switches": planner.history + builder.history + checker.history, "workdir": str(box.root.relative_to(store.ROOT))
           if store.ROOT in box.root.parents else str(box.root)}
    store.append_jsonl("agent_runs.jsonl", res)
    rep = store.REPORTS / "agent" / f"{stamp}.md"
    rep.parent.mkdir(parents=True, exist_ok=True)
    rep.write_text(store.redact(
        f"# {'✅ 통과' if res['pass'] else '❌ 미통과'} — {task[:80]}\n\n"
        f"- 역할: 계획 {res['roles']['planner']} · 만들기 {res['roles']['builder']} · 검사 {res['roles']['checker']}\n"
        f"- 한도·오류로 넘긴 AI: {', '.join(res['switches']) or '없음'}\n- 회차 {rnd} · {res['sec']}초 · 점수 {res['score']}\n"
        f"- 결과 폴더: `{res['workdir']}`\n\n## 계획\n```json\n{json.dumps(pl, ensure_ascii=False, indent=1)}\n```\n\n"
        "## 검사\n" + "\n".join(f"- {'✅' if r['ok'] else '❌'} `{r['cmd']}`" for r in (verdict or {}).get("checks", []))
        + "\n\n## 교차 검사 의견\n" + "\n".join(f"- {i}" for i in (verdict or {}).get("issues", []))
        + f"\n\n## 만든 AI 요약\n{box.done_summary or '(요약 없음)'}\n\n## 파일\n```\n{box.list_files()}\n```\n"), encoding="utf-8")
    res["report"] = str(rep.relative_to(store.ROOT)) if store.ROOT in rep.parents else str(rep)
    log(f"{'✅' if res['pass'] else '❌'} 끝: {res['report']}")
    return res
