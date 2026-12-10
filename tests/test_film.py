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
