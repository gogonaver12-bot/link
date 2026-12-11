import pytest

from mother import film

RAW = {"title": "커피 한 잔의 여정", "lines": [
    {"text": "아침 커피, 원래는 빨간 열매였다?", "typed": "커피의 시작"},
    {"text": "적도 근처에서 자랍니다.", "typed": "재배", "body": "커피 벨트"},
    {"text": "이백 도에서 볶습니다.", "typed": "로스팅", "number": 200, "unit": "°C"},
    {"text": "몇 분의 한 잔이 됩니다.", "typed": "한 잔"}]}


def test_clean_and_script_json():
    s = film.clean(RAW)
    assert s["lines"][2]["number"] == 200 and s["lines"][0]["number"] is None
    sj = film.script_json(s)
    assert [t["take"] for t in sj["takes"]] == ["T01_open", "T02_body", "T03_close"]
    assert [l["id"] for t in sj["takes"] for l in t["lines"]] == [1, 2, 3, 4]


def test_clean_rejects_short():
    with pytest.raises(ValueError):
        film.clean({"lines": [{"text": "하나"}]})


@pytest.mark.parametrize("aspect", ["16:9", "9:16"])
def test_scene_compiles(aspect):
    code = film.scene_py(film.clean(RAW), aspect, "night")
    compile(code, "scene.py", "exec")
    assert "build_film" in code


def test_film_plan_queues_pc_job(tmp_path, monkeypatch):
    import json
    from mother import localshorts
    monkeypatch.setattr(localshorts, "PLANS", tmp_path / "plans")
    monkeypatch.setattr(localshorts, "JOBS", tmp_path / "jobs.json")
    monkeypatch.setattr(film, "write_script", lambda topic, sec=60: film.clean(RAW))
    out = localshorts.plan("film", "커피", aspect="9:16", look="night")
    job = localshorts.jobs()[-1]
    assert job["kind"] == "film" and job["status"] == "pending" and "PC 대기열" in out
    p = json.loads((tmp_path / "plans" / (job["id"] + ".json")).read_text(encoding="utf-8"))
    assert p["aspect"] == "9:16" and p["film"]["title"] == RAW["title"]


def test_supertonic_batch(tmp_path):
    import sys
    worker = tmp_path / "worker.py"  # 영상 공장 ko_tts_worker.py 와 같은 입출력(JSON 작업 파일 → wav)
    worker.write_text("import json,sys,wave\njob=json.load(open(sys.argv[1],encoding='utf-8'))\n"
                      "for l in job['lines']:\n w=wave.open(l['out'],'wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(44100);"
                      "w.writeframes(b'\\0\\0'*4410);w.close()\n", encoding="utf-8")
    outs = [tmp_path / "a.raw", tmp_path / "b.raw"]
    film.supertonic({"python": sys.executable, "worker": str(worker), "model_dir": "m"}, ["하나", "둘"], outs)
    assert all(o.exists() for o in outs)


def test_judge_blank_and_still():
    np = pytest.importorskip("numpy")
    flat = np.zeros((16, 16))
    rng = np.random.default_rng(0)
    moving = [rng.integers(0, 255, (16, 16)) for _ in range(4)]
    assert film.judge(moving) == []
    probs = film.judge([flat, flat, flat])
    assert "1번 프레임 빈 화면" in probs and any("정지" in p for p in probs)
