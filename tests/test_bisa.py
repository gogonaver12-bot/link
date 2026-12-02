"""AI 비서(bisa) 오프라인 테스트: 네트워크·AI 키 없이 라우팅·PPT·이미지·자가수정·피드백·플러그인 검증."""
import shutil

import pytest

from mother import agents, bisa, llm, providers, store
from mother.bisa import deck, imagegen, web

ROWS = [{"title": f"광합성 자료 {i}", "url": f"https://example.org/{i}", "via": "위키백과",
         "snippet": f"광합성은 빛에너지를 화학 에너지로 바꾸는 과정이다. 광합성 {i}번째 설명 문장이 여기에 있다. "
                    f"식물은 광합성으로 산소를 만든다. 엽록체에서 광합성이 일어난다."} for i in range(4)]


@pytest.fixture(autouse=True)
def sandbox(tmp_path, monkeypatch):
    for name in ("DATA", "REPORTS", "WORKSPACE", "SKILLS"):
        d = tmp_path / name.lower()
        d.mkdir()
        monkeypatch.setattr(store, name, d)
    ag = tmp_path / "agents"
    shutil.copytree(store.ROOT / "agents", ag, ignore=shutil.ignore_patterns("_history"))
    monkeypatch.setattr(store, "AGENTS", ag)
    monkeypatch.setattr(bisa, "plugins_dir", lambda: tmp_path / "plugins")
    monkeypatch.setattr(web, "search", lambda q, n=6: [dict(r) for r in ROWS])
    monkeypatch.setattr(web, "papers", lambda q, n=3: [])
    monkeypatch.setattr(web, "en_title", lambda q: "Photosynthesis")
    monkeypatch.setattr(web, "read", lambda url, max_chars=2500: "")
    for eng in ("gemini", "openai", "pexels", "pollinations"):
        monkeypatch.setattr(imagegen, eng, lambda *a, **k: None)
    monkeypatch.setattr(providers, "complete", _no_ai)
    monkeypatch.setattr(llm, "ask_json", _no_ai)


def _no_ai(*a, **k):
    raise providers.ProviderError("AI 키가 없어요")


def test_route_and_topic():
    assert bisa.route("인공지능 윤리 강의 PPT 10장 만들어줘") == ("ability", "lecture")
    assert bisa.route("기후변화 강의 조사자료 정리해줘") == ("ability", "research")
    assert bisa.route("봄 벚꽃길 사진 2장 만들어줘") == ("ability", "image")
    assert bisa.route("회의록 정리해줘") == ("agent", "office_assistant")
    assert bisa.route("@researcher 경쟁사 찾아") == ("agent", "researcher")
    assert bisa.route("오늘 기분 어때") == ("mother", None)
    assert bisa.topic_of("광합성 중학생 강의 PPT 6장 만들어줘") == "광합성"
    assert bisa.Ctx("신입사원 대상 엑셀 기초 교안", store.WORKSPACE / "x").audience == "신입사원"


def test_lecture_offline_makes_pptx():
    out = bisa.execute("광합성 강의 PPT 5장 만들어줘")
    assert "PPT 강의 완료" in out
    row = store.read_jsonl("bisa.jsonl")[-1]
    assert row["key"] == "lecture" and row["score"] >= bisa.cfg()["pass_score"]
    pptx = next(store.WORKSPACE.rglob("*.pptx"))
    slides = deck.inspect(pptx)
    assert len(slides) == 5 + 4  # 표지·목차·본문 5·정리·출처
    assert all(len(s["notes"]) > 20 for s in slides[2:7])  # 발표자 대본
    assert (pptx.parent / "script.md").exists() and (pptx.parent / "research.md").exists()
    assert list((store.REPORTS / "bisa").glob("*.md"))


def test_self_fix_loop_uses_feedback(monkeypatch):
    calls = []

    def fake_json(tier, system, prompt, schema, agent="x", max_tokens=0):
        calls.append(prompt)
        many = len(calls) == 1  # 1회차: 글머리 8줄 → 자가 검수 탈락 → 피드백 넣고 2회차
        sl = [{"title": f"광합성 {i}", "bullets": [f"광합성 핵심 {j}" for j in range(8 if many else 3)],
               "notes": "광합성을 설명하는 발표자 대본입니다. 예시를 들어 설명합니다.", "image_prompt": "leaf"} for i in range(4)]
        return {"title": "광합성", "subtitle": "s", "opening": "o", "closing": "c", "summary": ["a"], "slides": sl}

    monkeypatch.setattr(providers, "complete", lambda *a, **k: ("광합성 요약 노트", "fake:model"))
    monkeypatch.setattr(llm, "ask_json", fake_json)
    bisa.execute("광합성 강의 PPT 4장")
    row = store.read_jsonl("bisa.jsonl")[-1]
    assert len(row["rounds"]) == 2 and row["rounds"][-1] > row["rounds"][0]
    assert "글머리 과다" in calls[1]  # 자가 검수 문제가 다음 회차 프롬프트에 들어감


def test_image_falls_back_to_placeholder():
    out = bisa.execute("고양이 사진 2장 만들어줘")
    row = store.read_jsonl("bisa.jsonl")[-1]
    assert row["key"] == "image" and len(row["files"]) == 2
    assert any("이미지 실패" in i for i in row["issues"])
    assert all(imagegen._ok(f) for f in store.WORKSPACE.rglob("*.png"))
    assert "완료" in out


def test_feedback_redo_and_learn():
    bisa.execute("광합성 조사자료 정리해줘")
    out = bisa.feedback("표를 더 많이")
    assert "다시 만듦" in out and "표를 더 많이" in (store.DATA / "bisa_prefs.md").read_text(encoding="utf-8")
    for _ in range(3):
        store.append_jsonl("bisa.jsonl", {"ts": "t", "order": "o", "kind": "ability", "key": "lecture", "score": 70,
                                          "issues": ["글머리 과다: 슬라이드 1"], "files": []})
    assert "새 교훈 1개" in bisa.learn()
    assert "3~5줄" in (store.DATA / "bisa_lessons.md").read_text(encoding="utf-8")
    assert "3~5줄" in bisa.Ctx("x", store.WORKSPACE / "y").guide()  # 교훈이 다음 작업 프롬프트에 들어감


def test_add_agent_without_ai_and_route(monkeypatch):
    monkeypatch.setattr(agents, "create", _no_ai)
    assert "준비" in bisa.add_agent("estimator", "견적서 작성 전문가", ["견적"])
    assert agents.load("estimator")["keywords"] == ["견적"]
    assert bisa.route("전기공사 견적 내줘") == ("agent", "estimator")


def test_plugin_template_loads():
    assert "plugins/quiz.py" in bisa.add_plugin("quiz")
    assert "quiz" in bisa.registry()
    assert "quiz" in bisa.listing()


def test_absorb_blocks_secrets():
    for bad in (".env", "data/token.json", ".github/workflows/x.yml", "skills/my_secret.md"):
        assert bisa.BLOCK.search(bad)
    assert not bisa.BLOCK.search("skills/lecture.md")
    assert "못 찾았어요" in bisa.absorb("no-such-branch-xyz", ["skills/a.md"])


def test_cli_dispatch():
    assert "기능" in bisa.cli(["list"]) and "사용법" in bisa.cli([])
    assert "기록 없음" in bisa.cli(["log"])


def test_insta_scan_routes_and_stays_on_pc(monkeypatch):
    assert bisa.route("인스타 저장소 확인해줘") == ("ability", "insta_scan")
    assert bisa.route("저장한 릴스 새로 본 거 정리") == ("ability", "insta_scan")
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    out = bisa.execute("인스타 저장소 확인해줘")
    assert "내 PC에서만" in out
    assert store.read_jsonl("bisa.jsonl")[-1]["key"] == "insta_scan"
