"""💰 잭팟: 연결된 모든 AI가 각자 '가장 돈 되는 사업 1개'를 제안 → 서로 익명 채점 → 1등만 상품까지 제작.

python -m mother money ["방향 힌트"]
"""
import json
import re
from concurrent.futures import ThreadPoolExecutor

from . import business, llm, product, providers, store, tools

# 세션에서 직접 조사한 근거(2026-12) — 매 실행 시 구글 검색 결과가 있으면 함께 넣는다
SEED_EVIDENCE = """- 크몽 'AI 사업·수익화 전자책' 588개 중 85%(500개)가 리뷰 0개 → 흔한 템플릿/전자책은 안 팔림
- 크몽 의뢰 본문 중 AI 언급 비중 2026-03~08 매달 18~30% → 'AI로 대신 해주는 서비스' 수요는 꾸준
- Inkfluence(2026-11) 12개 카테고리 분석: 노션·스프레드시트·캔바 템플릿 상위, AI 프롬프트 팩은 11위
- Etsy는 템플릿·디자인 자산 강세(수수료 ~14%), 프롬프트 팩은 Gumroad·자체 사이트 위주
- 이 회사 과거 상품(템플릿 30종 번들 10개 이상) 매출 $0 → 같은 형태 반복 금지"""

PROPOSE = """너는 냉정한 사업가다. 1인 + AI 자동화 공장(글·PDF·이미지·숏츠 영상·블로그 자동 제작, 크몽 주문 처리 가능)이
30일 안에 첫 매출, 90일 안에 월 300만원 이상을 노릴 수 있는 사업 1개만 제안하라.
조건: 합법·약관 준수(가짜 리뷰·스팸·무단 재업로드 금지), 초기비용 10만원 이하, 판매 채널이 실제로 존재.
아래 근거와 과거 실패를 반영하라.

[근거]
{evidence}

[과거 실패 교훈]
{lessons}
{hint}
JSON 객체 하나만 출력:
{{"title":"","market":"KR|US|JP|GLOBAL","platform":"","model":"판매/구독/외주 등","price":"",
"first_step":"오늘 할 첫 행동","evidence":"수요 근거","why_money":"왜 돈이 되는지 2문장"}}"""

JUDGE = """너는 투자 심사위원이다. 아래 사업안들을 0~100점으로 냉정하게 채점하라.
기준: 실제 수요 근거, 첫 매출 속도, 객단가·반복구매, 1인+AI로 실행 가능성, 경쟁 강도, 합법성.
JSON 객체 하나만 출력: {{"scores":[{{"label":"A","score":0,"reason":"한 줄"}}]}}

{sheet}"""


def _json(text):
    t = text[text.index("{"): text.rindex("}") + 1]
    return json.loads(t)


def participants():
    """키가 있는 모든 AI에서 모델 1개씩 + Claude."""
    out = []
    for p in providers.cfgp():
        if p == "anthropic" or not providers.available(p):
            continue
        try:
            out.append((p, providers.pick_model(p)))
        except Exception:
            continue
    if llm.has_claude():
        out.append(("anthropic", store.cfg()["models"]["mother"]))
    return out


def _ask(p, m, prompt):
    sysmsg = "JSON만 출력한다. 한국어로 쓴다."
    if p == "anthropic":
        r = llm.call("mother", sysmsg, [{"role": "user", "content": prompt}], agent="jackpot", model=m)
        return llm.text_of(r)
    return providers.run_openai(p, m, sysmsg, prompt, agent="jackpot", max_turns=1)


def _safe(fn, *a):
    try:
        return fn(*a)
    except llm.BudgetExceeded:
        raise
    except Exception as e:
        return e


def research(hint=""):
    rows = [SEED_EVIDENCE]
    for q, lang, cc in [("크몽 AI 서비스 인기 " + hint, "ko", "KR"), ("best selling AI service gig 2026 " + hint, "en", "US")]:
        r = _safe(tools.google_search, q.strip(), lang, cc, 6)
        if isinstance(r, str) and not r.startswith("GOOGLE_API_KEY"):
            rows.append(r[:1500])
    return "\n".join(rows)


def run(hint=""):
    ais = participants()
    if not ais:
        raise RuntimeError(llm.NO_KEY)
    lessons = (store.DATA / "lessons.md").read_text(encoding="utf-8")[-1200:] \
        if (store.DATA / "lessons.md").exists() else "없음"
    prompt = PROPOSE.format(evidence=research(hint), lessons=lessons, hint=f"\n[사장님 방향]\n{hint}\n" if hint else "")

    # 1) 모든 AI가 동시에 제안
    with ThreadPoolExecutor(8) as ex:
        raw = list(ex.map(lambda pm: _safe(lambda: _json(_ask(*pm, prompt))), ais))
    ideas = [(f"{p}:{m}", r) for (p, m), r in zip(ais, raw) if isinstance(r, dict) and r.get("title")]
    failed = [f"{p}:{m} ({str(r)[:60]})" for (p, m), r in zip(ais, raw) if not (isinstance(r, dict) and r.get("title"))]
    if not ideas:
        raise RuntimeError("모든 AI 제안 실패: " + " / ".join(failed))

    # 2) 모든 AI가 서로의 안을 익명 채점 (자기 안 점수는 제외)
    labels = [chr(65 + i) for i in range(len(ideas))]
    sheet = "\n\n".join(f"[{l}] {d['title']} | {d.get('market')}/{d.get('platform')} | {d.get('model')} | 가격 {d.get('price')}\n"
                        f"근거: {str(d.get('evidence'))[:300]}\n돈 되는 이유: {str(d.get('why_money'))[:300]}"
                        for l, (_, d) in zip(labels, ideas))
    with ThreadPoolExecutor(8) as ex:
        votes = list(ex.map(lambda pm: _safe(lambda: _json(_ask(*pm, JUDGE.format(sheet=sheet)))["scores"]), ais))
    tally = {l: [] for l in labels}
    reasons = {l: [] for l in labels}
    for (p, m), v in zip(ais, votes):
        if not isinstance(v, list):
            continue
        for s in v:
            l = str(s.get("label", "")).strip()[:1]
            if l in tally and ideas[labels.index(l)][0] != f"{p}:{m}":
                tally[l].append(max(0, min(100, float(s.get("score", 0)))))
                reasons[l].append(f"{p}: {str(s.get('reason', ''))[:80]}")
    avg = {l: round(sum(v) / len(v), 1) if v else 0 for l, v in tally.items()}
    rank = sorted(labels, key=lambda l: -avg[l])
    win_l = rank[0]
    who, win = ideas[labels.index(win_l)]

    # 3) 1등을 사업 장부에 등록 → 생존 테스트(참고용) → 상품 제작(모든 AI가 장 나눠 집필)
    book = store.load_json("ideas.json", [])
    idea = {k: str(win.get(k, "")) for k in ("title", "market", "platform", "model", "first_step", "evidence")}
    idea.update(id=f"I{len(book) + 1:04d}", score=avg[win_l], scores={}, status="candidate",
                created=store.today(), source=f"jackpot:{who}", price=str(win.get("price", "")),
                why_money=str(win.get("why_money", "")))
    book.append(idea)
    store.save_json("ideas.json", book)
    business.approve(idea["id"])
    via = None
    try:
        from . import viability
        _, via = viability.test_idea(idea["id"], kill=False)
    except llm.BudgetExceeded:
        raise
    except Exception as e:
        via = {"why": f"생존 테스트 실패: {str(e)[:120]}"}
    made = _safe(product.make, idea["id"], 30, [f"{p}:{m}" for p, m in ais])

    # 4) 보고서
    lines = [f"# 💰 잭팟 — {store.today()}", f"참가 AI {len(ais)}개: {', '.join(f'{p}:{m}' for p, m in ais)}",
             f"제안 실패: {', '.join(failed) or '없음'}", "", "## 순위 (서로 익명 채점, 자기 안 제외)"]
    for n, l in enumerate(rank, 1):
        mid, d = ideas[labels.index(l)]
        lines.append(f"{n}. **{avg[l]}점** {d['title']} — {d.get('market')}/{d.get('platform')} · {d.get('price')} (제안: {mid})")
    lines += ["", f"## 🏆 1등: {win['title']}", f"- 시장/채널: {win.get('market')} / {win.get('platform')}",
              f"- 수익 구조: {win.get('model')} · 가격 {win.get('price')}", f"- 돈 되는 이유: {win.get('why_money')}",
              f"- 근거: {win.get('evidence')}", f"- 오늘 할 일: {win.get('first_step')}",
              f"- 생존 테스트: {'통과' if (via or {}).get('pass') else '미통과/보류'} — {(via or {}).get('why', '')}",
              "- 심사평: " + " / ".join(reasons[win_l][:6]), ""]
    if isinstance(made, dict):
        lines += [f"## 상품 완성: {made['title']}", f"- {made['sections']}장 · {made['chars']:,}자 · PDF {'O' if made['pdf'] else 'X'}",
                  f"- 집필 AI: {', '.join(made['models'])}", f"- 파일: `workspace/products/{idea['id']}/` · 상세 {made['report']}"]
    else:
        lines.append(f"## 상품 제작 실패: {str(made)[:200]}")
    rp = store.REPORTS / f"{store.now():%Y%m%d-%H%M}-잭팟.md"
    rp.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"report": f"reports/{rp.name}", "winner": win["title"], "score": avg[win_l], "id": idea["id"],
            "ais": len(ais), "made": isinstance(made, dict)}
