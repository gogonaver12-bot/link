import json

from mother import jackpot


def test_jackpot_picks_cross_scored_winner(monkeypatch, tmp_path):
    ais = [("gemini", "g"), ("groq", "q"), ("nvidia", "n")]
    monkeypatch.setattr(jackpot, "participants", lambda: ais)
    monkeypatch.setattr(jackpot, "research", lambda hint="": "근거")
    titles = {"gemini": "A안", "groq": "B안", "nvidia": "C안"}

    def ask(p, m, prompt):
        if "투자 심사위원" in prompt:  # 모두 B안(label B)에 높은 점수
            return json.dumps({"scores": [{"label": "A", "score": 40, "reason": "x"},
                                          {"label": "B", "score": 90, "reason": "y"},
                                          {"label": "C", "score": 50, "reason": "z"}]})
        return "설명 " + json.dumps({"title": titles[p], "market": "KR", "platform": "크몽", "model": "외주",
                                     "price": "5만원", "first_step": "등록", "evidence": "e", "why_money": "w"})
    monkeypatch.setattr(jackpot, "_ask", ask)
    book = []
    monkeypatch.setattr(jackpot.store, "load_json", lambda n, d=None: book)
    monkeypatch.setattr(jackpot.store, "save_json", lambda n, v: None)
    monkeypatch.setattr(jackpot.store, "REPORTS", tmp_path)
    monkeypatch.setattr(jackpot.store, "DATA", tmp_path)
    monkeypatch.setattr(jackpot.business, "approve", lambda i: None)
    made = {}
    monkeypatch.setattr(jackpot.product, "make", lambda i, pages, writers: made.update(w=writers) or
                        {"title": "T", "sections": 8, "chars": 9000, "pdf": True, "models": ["gemini:g"], "report": "r"})
    import mother.viability as v
    monkeypatch.setattr(v, "test_idea", lambda i, kill=False: (None, {"pass": True, "why": "ok"}))
    r = jackpot.run()
    assert r["winner"] == "B안" and r["score"] == 90 and r["made"]
    assert made["w"] == ["gemini:g", "groq:q", "nvidia:n"]
    assert "B안" in (tmp_path / r["report"].split("/")[-1]).read_text(encoding="utf-8")
