"""AI 비서 (bisa): 오더 한 줄 → 알맞은 기능·에이전트 자동 선택 → 실행 → 자가 검수(점수 미달이면 스스로 고쳐 다시) → 보고.

  python -m mother bisa "인공지능 윤리 강의 PPT 10장 만들어줘"
  python -m mother bisa "기후변화 강의 조사자료 정리해줘"
  python -m mother bisa "봄 벚꽃길 사진 2장 만들어줘"
  python -m mother bisa list | add | plugin | feedback | upgrade | log | sessions | absorb

기능(ability)은 mother/bisa/abilities/*.py 와 plugins/*.py 에서 자동으로 불러온다 → 파일 하나 추가로 새 기능.
AI 팀원(에이전트)은 agents/*.yaml → `bisa add 이름 "역할"` 로 추가, keywords 로 오더를 받는다.
"""
import importlib.util
import re
import subprocess
from pathlib import Path

from .. import agents, llm, providers, store

HERE = Path(__file__).resolve().parent
ACTIONS = {"list": "list", "목록": "list", "add": "add", "추가": "add", "plugin": "plugin", "기능추가": "plugin",
           "feedback": "feedback", "피드백": "feedback", "upgrade": "upgrade", "업그레이드": "upgrade",
           "log": "log", "기록": "log", "sessions": "sessions", "세션": "sessions",
           "absorb": "absorb", "가져오기": "absorb", "help": "help", "도움말": "help"}


def cfg():
    c = {"slides": 10, "lecture_images": 3, "theme": "파랑", "pass_score": 75, "retry_rounds": 2,
         "image_model": "gpt-image-1"}
    c.update(store.cfg().get("bisa") or {})
    return c


def plugins_dir():
    return store.ROOT / "plugins"


# ───────────────────────── 기능 목록 (플러그인) ─────────────────────────
def registry():
    mods = {}
    files = sorted((HERE / "abilities").glob("*.py")) + sorted(plugins_dir().glob("*.py"))
    for f in files:
        if f.name.startswith("_"):
            continue
        try:
            sp = importlib.util.spec_from_file_location(f"bisa_ability_{f.stem}", f)
            m = importlib.util.module_from_spec(sp)
            sp.loader.exec_module(m)
            mods[m.KEY] = m  # 같은 KEY면 plugins/ 쪽이 덮어씀 → 기존 기능 업그레이드
        except Exception as e:  # 고장 난 플러그인 하나 때문에 비서 전체가 멈추지 않게
            store.append_jsonl("errors.jsonl", {"ts": store.now().isoformat(timespec="seconds"), "cmd": f"bisa plugin {f.name}",
                                                "error": f"{type(e).__name__}: {e}"[:300], "trace": "", "attempt": 1})
    return mods


def topic_of(order):
    t = re.sub(r"^@\w+\s*", "", order)
    t = re.sub(r"((정리|조사|생성|작성|요약|분석)\s*(해\s*주세요|해\s*줘|해)?|만들어\s*주세요|만들어\s*줘|만들어|해\s*주세요|해\s*줘|부탁해|부탁|좀|그려\s*줘|"
               r"자료|강의\s*용|강의|수업|교안|ppt|피피티|슬라이드|프레젠테이션|발표\s*자료|발표|이미지|사진|그림|일러스트|"
               r"\d+\s*(장|개|분|쪽)|에\s*대해서?|에\s*대한|에\s*관한|관련|까지|이랑|랑|하고|그리고|및|"
               r"(초등학생|중학생|고등학생|대학생|직장인|신입\s*사원|어르신|시니어|어린이|청소년|학부모|초보자?|입문자)\s*(대상|용|을\s*위한)?|"
               r"대상|을\s*위한|를\s*위한|위한)", " ", t, flags=re.I)
    t = re.sub(r"[\s,.!?~]+", " ", t).strip(" ,.")
    return t or order.strip()


def route(order):
    """오더 → ('ability', key) / ('agent', name) / ('mother', None). 키워드 점수라 토큰 0."""
    mods, t = registry(), order.lower()
    m = re.match(r"^@(\w+)", order.strip())
    if m:
        k = m.group(1).lower()
        if k in mods:
            return "ability", k
        if agents.path(k).exists():
            return "agent", k
    cand = [(sum(w for kw, w in getattr(mod, "KEYWORDS", {}).items() if kw.lower() in t), getattr(mod, "PRIORITY", 0),
             "ability", k) for k, mod in mods.items()]
    cand += [(3 * sum(1 for kw in spec.get("keywords") or [] if kw.lower() in t), 6, "agent", n)  # 팀원 키워드 1개 = 3점
             for n, spec in agents.all_agents().items()]
    best = max(cand, default=(0, 0, "mother", None))
    return (best[2], best[3]) if best[0] > 0 else ("mother", None)


# ───────────────────────── 실행 문맥 ─────────────────────────
class Ctx:
    """기능에 넘겨주는 도구 상자: 출력 폴더, 주제, 사장님 선호·교훈, AI 호출(무료 AI 우선 → 실패 시 다음 AI)."""

    def __init__(self, order, out, feedback=""):
        self.order, self.out, self.feedback = order, Path(out), feedback
        self.topic = topic_of(order)
        m = re.search(r"(초등학생|중학생|고등학생|대학생|직장인|신입\s*사원|어르신|시니어|어린이|청소년|학부모|초보자?|입문자)", order)
        self.audience = m.group(1) if m else ""
        self.used, self.notes, self.offline, self.round = [], [], False, 0
        self.out.mkdir(parents=True, exist_ok=True)

    def count(self, default, units="장|개", lo=1, hi=30):
        m = re.search(rf"(\d+)\s*({units})", self.order)
        return max(lo, min(hi, int(m.group(1)))) if m else default

    def guide(self):
        parts = []
        for name, label in (("bisa_prefs.md", "사장님 선호(반드시 반영)"), ("bisa_lessons.md", "지난 작업에서 배운 점")):
            f = store.DATA / name
            if f.exists() and f.read_text(encoding="utf-8").strip():
                parts.append(f"[{label}]\n{f.read_text(encoding='utf-8')[-1200:]}")
        if self.feedback:
            parts.append(f"[이번에 고칠 점 — 자가 검수/사장님 피드백]\n{self.feedback}")
        return "\n\n".join(parts)

    def ask(self, prompt, system="간결하고 정확하게 답하라.", agent="bisa"):
        """텍스트 답. AI가 하나도 없거나 오프라인 모드면 None (기능은 오프라인 방식으로 계속)."""
        if self.offline:
            return None
        try:
            text, used = providers.complete(prompt, system=system, agent=agent)
            self.used.append(used)
            return text
        except llm.BudgetExceeded as e:
            self.notes.append(f"예산 한도 → 무료 오프라인 방식으로 진행 ({e})")
        except Exception as e:
            self.notes.append(f"AI 연결 실패 → 오프라인 방식 ({str(e)[:80]})")
        self.offline = True
        return None

    def ask_json(self, system, prompt, schema, agent="bisa"):
        if self.offline:
            return None
        try:
            r = llm.ask_json("worker", system, prompt, schema, agent=agent)
            self.used.append("json:" + ("claude" if llm.use_claude(agent) else "free-ai"))
            return r
        except llm.BudgetExceeded as e:
            self.notes.append(f"예산 한도 → 오프라인 방식 ({e})")
        except Exception as e:
            self.notes.append(f"AI 구조화 응답 실패 → 오프라인 방식 ({str(e)[:80]})")
        self.offline = True
        return None

    def rel(self, p):
        try:
            return str(Path(p).resolve().relative_to(store.ROOT))
        except ValueError:
            return str(p)


def _slug(s):
    return re.sub(r"[^\w가-힣]+", "-", s)[:30].strip("-") or "order"


def _log_error(where, e):
    import traceback
    store.append_jsonl("errors.jsonl", {"ts": store.now().isoformat(timespec="seconds"), "cmd": f"bisa {where}",
                                        "error": f"{type(e).__name__}: {e}"[:500], "trace": traceback.format_exc()[-1200:],
                                        "attempt": 1})


# ───────────────────────── 오더 처리 + 자가 검수 루프 ─────────────────────────
def execute(order, feedback=""):
    kind, key = route(order)
    out = store.WORKSPACE / "secretary" / f"{store.now():%Y%m%d-%H%M%S}-{_slug(topic_of(order))}"
    ctx = Ctx(order, out, feedback)
    c, history = cfg(), []
    if kind == "ability":
        mod = registry()[key]
        for r in range(int(c["retry_rounds"]) + 1):
            ctx.round = r
            try:
                res = mod.run(ctx)
            except Exception as e:  # 스스로 복구: 에러 기록 → AI 없이 되는 오프라인 방식으로 한 번 더
                _log_error(f"{key} {order[:80]}", e)
                if ctx.offline:
                    raise
                ctx.notes.append(f"자동 복구: {type(e).__name__} → 오프라인 방식으로 다시 만듦")
                ctx.offline = True
                res = mod.run(ctx)
            score, issues = mod.check(res, ctx) if hasattr(mod, "check") else (100, [])
            res.update(score=score, issues=issues)
            history.append(score)
            if score >= c["pass_score"] or ctx.offline:
                break
            ctx.feedback = "\n".join(filter(None, [feedback] + [f"- {i}" for i in issues]))  # 자가 피드백 → 다시
        name = getattr(mod, "NAME", key)
    elif kind == "agent":
        text = agents.run(key, order)
        f = out / "result.md"
        f.write_text(text + "\n", encoding="utf-8")
        res, name = {"summary": text[:400], "files": [f], "score": None, "issues": []}, f"AI 팀원 {key}"
    else:
        from .. import mother
        review, rp = mother.run(order)
        res, name = {"summary": review["summary"], "files": [rp], "score": None, "issues": []}, "마더(CEO) 팀 배정"
    return _finish(order, kind, key, name, ctx, res, history)


def _finish(order, kind, key, name, ctx, res, history):
    files = [ctx.rel(f) for f in res.get("files", [])]
    sc = res.get("score")
    store.append_jsonl("bisa.jsonl", {"ts": store.now().isoformat(timespec="seconds"), "order": order[:300], "kind": kind,
                                      "key": key, "score": sc, "rounds": history, "issues": res.get("issues", []),
                                      "files": files, "ai": sorted(set(ctx.used)), "notes": ctx.notes})
    store.save_json("bisa_last.json", {"order": order, "out": ctx.rel(ctx.out)})
    d = store.REPORTS / "bisa"
    d.mkdir(parents=True, exist_ok=True)
    rp = d / f"{store.now():%Y%m%d-%H%M}-{_slug(ctx.topic)}.md"
    rp.write_text(f"# 🤵 {name} — {order}\n\n{res.get('summary', '')}\n\n## 파일\n" + "\n".join(f"- {f}" for f in files)
                  + (f"\n\n## 자가 검수\n- 점수 {sc}점 (회차별 {history})\n" + "\n".join(f"- {i}" for i in res.get("issues", []))
                     if sc is not None else "")
                  + (f"\n\n## 메모\n" + "\n".join(f"- {n}" for n in ctx.notes) if ctx.notes else "")
                  + f"\n\n> 사용 AI: {', '.join(sorted(set(ctx.used))) or '없음(오프라인)'} · 마음에 안 들면: "
                  f"`python -m mother bisa feedback \"고칠 점\"`\n", encoding="utf-8")
    head = f"✅ {name} 완료" + (f" · 자가검수 {sc}점" + (f"(고쳐서 {len(history)}회차)" if len(history) > 1 else "")
                               if sc is not None else "")
    lines = [head, res.get("summary", "")[:300], "📁 " + (files[0] if files else ctx.rel(ctx.out))]
    if ctx.notes:
        lines.append("ℹ️ " + ctx.notes[-1][:150])
    lines.append("👉 다음: 마음에 안 드는 점은 `bisa feedback \"고칠 점\"` 한 줄이면 반영해 다시 만들어요")
    return "\n".join(x for x in lines if x)


# ───────────────────────── 추가 · 피드백 · 업그레이드 ─────────────────────────
def add_agent(name, role, keywords=()):
    n = re.sub(r"[^a-z0-9_]", "_", name.lower()).strip("_")
    if not n or n[0].isdigit():
        return "이름은 영문으로 써 주세요 (예: bisa add lecturer \"강의 기획 전문가\" 강의 교안)"
    if agents.path(n).exists():
        spec = agents.load(n)
    else:
        try:
            spec = agents.create(n, role)
        except Exception as e:  # AI 없어도 팀원 추가는 되게 (기본 프롬프트)
            spec = {"name": n, "title": role[:30], "tier": "worker", "version": 1, "model": "auto", "tools": ["save_file"],
                    "skills": [], "system": f"{role}. 결론 먼저, 표/불릿으로, 모르는 건 '확인 필요'. 결과물은 workspace/{n}/ 에 저장."}
            agents.save(spec)
            store.append_jsonl("errors.jsonl", {"ts": store.now().isoformat(timespec="seconds"), "cmd": f"bisa add {n}",
                                                "error": f"AI 없이 기본 명세로 생성: {str(e)[:200]}", "trace": "", "attempt": 1})
    kws = list(dict.fromkeys(list(spec.get("keywords") or []) + [k for k in keywords if k]))
    if kws:
        spec["keywords"] = kws
        agents.save(spec)
    return f"✅ AI 팀원 '{n}' 준비 ({spec.get('title', '')}) · 오더 키워드: {', '.join(kws) or '없음 → @' + n + ' 로 직접 호출'}"


def add_plugin(key):
    k = re.sub(r"[^a-z0-9_]", "_", key.lower()).strip("_")
    if not k:
        return "기능 이름은 영문으로 (예: bisa plugin quiz)"
    plugins_dir().mkdir(exist_ok=True)
    f = plugins_dir() / f"{k}.py"
    if f.exists():
        return f"이미 있어요: plugins/{k}.py"
    f.write_text((HERE / "abilities" / "_template.py").read_text(encoding="utf-8").replace('"my_tool"', f'"{k}"'),
                 encoding="utf-8")
    return f"✅ 새 기능 틀: plugins/{k}.py → KEYWORDS·run() 고치면 오더로 바로 실행돼요"


def feedback(text, redo=True):
    """사장님 피드백 → 선호 목록에 영구 저장 + 마지막 오더를 그 피드백대로 다시 만든다."""
    f = store.DATA / "bisa_prefs.md"
    old = f.read_text(encoding="utf-8") if f.exists() else "# 사장님 선호 (비서가 매번 반영)\n"
    f.write_text(old.rstrip() + f"\n- ({store.today()}) {text.strip()}\n", encoding="utf-8")
    last = store.load_json("bisa_last.json", {})
    if not (redo and last.get("order")):
        return "✅ 기억했어요 — 다음 작업부터 반영"
    return "✅ 기억했어요 → 마지막 오더 다시 만듦\n" + execute(last["order"], feedback=f"- {text.strip()}")


LESSON = {"글머리 과다": "슬라이드당 글머리는 3~5줄로 제한", "문장 김": "글머리 한 줄은 40자 안쪽으로 짧게",
          "글머리 부족": "슬라이드마다 핵심 3줄 이상", "장수 부족": "요청한 장수를 정확히 채움",
          "출처 부족": "조사할 때 검색어를 바꿔 출처 3개 이상 확보", "대본 없음": "슬라이드마다 발표자 멘트(대본) 작성",
          "이미지 실패": "이미지 프롬프트는 영어로 구체적인 피사체·조명·구도 위주", "분량 부족": "조사 자료는 개념·사례·통계를 모두 채움"}


def learn(n=30, min_count=3):
    """최근 작업의 자가 검수 결과에서 반복되는 문제 → 교훈 파일에 규칙으로 추가 (토큰 0)."""
    rows = store.read_jsonl("bisa.jsonl")[-n:]
    if not rows:
        return "- 아직 작업 기록 없음"
    cnt = {}
    for r in rows:
        for i in r.get("issues") or []:
            t = i.split(":")[0].strip()
            cnt[t] = cnt.get(t, 0) + 1
    f = store.DATA / "bisa_lessons.md"
    text = f.read_text(encoding="utf-8") if f.exists() else "# 비서가 스스로 배운 점\n"
    added = [LESSON.get(t, t + " 문제 줄이기") for t, c in cnt.items() if c >= min_count]
    added = [a for a in added if a not in text]
    if added:
        f.write_text(text.rstrip() + "".join(f"\n- ({store.today()}) {a}" for a in added) + "\n", encoding="utf-8")
    sc = [r["score"] for r in rows if r.get("score") is not None]
    avg = f"평균 {sum(sc) / len(sc):.0f}점" if sc else "점수 없음"
    return f"- 최근 {len(rows)}건 {avg} · 새 교훈 {len(added)}개" + "".join(f"\n  - {a}" for a in added)


def upgrade():
    lines = ["## 🤵 비서 자가 업그레이드", learn()]
    for n in agents.all_agents():
        try:
            u = agents.upgrade(n)
            if u:
                lines.append(f"- 팀원 {n} → v{u['version']} (점수 낮아 프롬프트 개선)")
        except Exception as e:
            lines.append(f"- 팀원 {n} 업그레이드 건너뜀: {str(e)[:80]}")
    errs = [e for e in store.read_jsonl("errors.jsonl")[-50:] if str(e.get("cmd", "")).startswith("bisa")]
    lines.append(f"- 최근 비서 에러 {len(errs)}건" + (f" → 마지막: {errs[-1]['error'][:100]}" if errs else ""))
    return "\n".join(lines)


def listing():
    mods = registry()
    out = ["## 기능 (오더에 이 단어가 있으면 자동 선택)"]
    for k, m in sorted(mods.items(), key=lambda x: -getattr(x[1], "PRIORITY", 0)):
        out.append(f"- {getattr(m, 'NAME', k)} [@{k}]: {getattr(m, 'DESC', '')} · 예: {', '.join(list(m.KEYWORDS)[:4])}")
    out.append("## AI 팀원 (@이름 으로 직접 지시)")
    for n, s in agents.all_agents().items():
        out.append(f"- @{n}: {s.get('title', '')}" + (f" · 키워드 {', '.join(s['keywords'])}" if s.get("keywords") else ""))
    out.append("그 밖의 오더 → 마더(CEO)가 팀을 골라 나눠 맡김")
    return "\n".join(out)


def recent(n=8):
    rows = store.read_jsonl("bisa.jsonl")[-n:]
    return "\n".join(f"- {r['ts'][5:16]} [{r.get('key') or r['kind']}] {r['order'][:40]} → "
                     f"{r.get('score') if r.get('score') is not None else '-'}점 {r['files'][0] if r.get('files') else ''}"
                     for r in reversed(rows)) or "기록 없음"


# ───────────────────────── 다른 세션 작업 찾기 · 가져오기 ─────────────────────────
WANT = ("skills/", "prompts/", "agents/", "plugins/", "mother/", "office_suite/", "tools/", "app/")
BLOCK = re.compile(r"(^|/)(\.env|\.github/|data/)|secret|token|credential|password|\.pem$|\.key$", re.I)


def _git(*a, timeout=60):
    r = subprocess.run(["git", *a], cwd=store.ROOT, capture_output=True, text=True, timeout=timeout)
    return r.stdout if r.returncode == 0 else ""


def sessions(limit=12):
    """다른 세션들이 올린 브랜치를 훑어 main에 없는 기능·스킬·프롬프트를 보여준다."""
    _git("fetch", "origin", "--quiet", "--prune", timeout=120)
    base = "origin/main" if _git("rev-parse", "--verify", "origin/main") else "HEAD"
    rows = []
    for b in _git("branch", "-r", "--format=%(refname:short)").split():
        if b in ("origin/main", "origin/HEAD", "origin") or not b.startswith("origin/"):
            continue
        ahead = _git("rev-list", "--count", f"{base}..{b}").strip()
        if ahead in ("", "0"):
            continue
        new = [ln.split("\t", 1)[1] for ln in _git("diff", "--name-status", base, b).splitlines()
               if ln[:1] in "AM" and "\t" in ln and ln.split("\t", 1)[1].startswith(WANT)]
        if new:
            rows.append((_git("log", "-1", "--format=%cs %s", b).strip()[:80], b[7:], new))
    if not rows:
        return "다른 세션에서 새로 가져올 것 없음"
    rows.sort(reverse=True)
    out = []
    for info, b, new in rows[:limit]:
        dirs = sorted({"/".join(p.split("/")[:2]) for p in new})
        out.append(f"- {b} ({info})\n  새 파일 {len(new)}개: {', '.join(dirs[:6])}")
    out.append("👉 가져오기: python -m mother bisa absorb <브랜치> <폴더나 파일>")
    return "\n".join(out)


def absorb(branch, paths):
    branch = branch.removeprefix("origin/")
    if not re.fullmatch(r"[\w./-]+", branch) or not _git("rev-parse", "--verify", f"origin/{branch}"):
        return f"브랜치를 못 찾았어요: {branch} (bisa sessions 로 목록 확인)"
    got, skip = [], []
    for p in paths:
        p = p.strip("/")
        if not p or ".." in p or BLOCK.search(p) or not p.startswith(WANT):
            skip.append(f"{p}(허용 안 됨)")
            continue
        files = [f for f in _git("ls-tree", "-r", "--name-only", f"origin/{branch}", "--", p).split() if not BLOCK.search(f)]
        for f in files:
            body = _git("show", f"origin/{branch}:{f}")
            if body and store.redact(body) != body:  # 키 모양 문자열이 있으면 가져오지 않음
                skip.append(f"{f}(키 의심)")
                continue
            dst = store.ROOT / f
            dst.parent.mkdir(parents=True, exist_ok=True)
            raw = subprocess.run(["git", "show", f"origin/{branch}:{f}"], cwd=store.ROOT, capture_output=True).stdout
            dst.write_bytes(raw)
            got.append(f)
    if any(f.startswith(("skills/", "agents/", "prompts/")) for f in got):
        try:
            from .. import hub
            hub.sync_claude()
        except Exception:
            pass
    return (f"✅ {len(got)}개 가져옴 ({branch})" + (": " + ", ".join(got[:8]) if got else "")
            + (f"\n⏭ 건너뜀: {', '.join(skip[:8])}" if skip else "") + "\n👉 다음: python -m pytest -q 로 확인 후 커밋")


HELP = """🤵 AI 비서 사용법
- bisa "오더"            : 알아서 맞는 기능/팀원 실행 (예: "AI 윤리 강의 PPT 10장", "광합성 조사자료 정리", "고양이 사진 2장")
- bisa list               : 기능·팀원 목록
- bisa add 이름 "역할" 키워드…: AI 팀원 추가 (그 키워드 오더를 맡음)
- bisa plugin 이름        : 코드 기능 틀 만들기 (plugins/)
- bisa feedback "고칠 점" : 선호로 저장 + 마지막 결과 다시 만듦
- bisa upgrade            : 반복 문제를 교훈으로 저장 + 저성과 팀원 프롬프트 개선
- bisa log                : 최근 작업
- bisa sessions / absorb 브랜치 경로 : 다른 세션 작업 찾기·가져오기"""


def cli(words):
    if len(words) == 1 and " " in words[0]:  # 깃허브·앱에서 오더를 한 덩어리로 받은 경우
        import shlex
        try:
            words = shlex.split(words[0])
        except ValueError:
            words = words[0].split()
    if not words:
        return HELP
    act = ACTIONS.get(words[0].lower())
    rest = words[1:]
    if act is None:
        return execute(" ".join(words))
    if act == "help":
        return HELP
    if act == "list":
        return listing()
    if act == "add":
        return add_agent(rest[0], rest[1] if len(rest) > 1 else rest[0], rest[2:]) if rest else HELP
    if act == "plugin":
        return add_plugin(rest[0]) if rest else HELP
    if act == "feedback":
        return feedback(" ".join(rest)) if rest else "고칠 점을 적어 주세요: bisa feedback \"글씨 더 크게\""
    if act == "upgrade":
        return upgrade()
    if act == "log":
        return recent()
    if act == "sessions":
        return sessions()
    if act == "absorb":
        return absorb(rest[0], rest[1:]) if len(rest) >= 2 else "형식: bisa absorb <브랜치> <폴더나 파일>"
    return HELP
