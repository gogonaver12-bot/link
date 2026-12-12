from tools.game.genre_scout import parse_rows, rank, to_md


HTML = ('<a href="x" data-ds-appid="10"><span class="title">Good</span>'
        'data-tooltip-html="Very Positive&lt;br&gt;95% of the 2,000 user reviews"</a>'
        '<a href="y" data-ds-appid="20"><span class="title">Few</span>'
        'data-tooltip-html="Positive&lt;br&gt;100% of the 12 user reviews"</a>'
        '<a href="z" data-ds-appid="30"><span class="title">Mixed</span>'
        'data-tooltip-html="Mixed&lt;br&gt;60% of the 50,000 user reviews"</a>')


def test_parse_and_rank():
    rows = parse_rows(HTML)
    assert [r["appid"] for r in rows] == ["10", "20", "30"]
    assert rows[0]["positive"] == 1900 and rows[0]["negative"] == 100
    ranked = rank(rows, min_reviews=1000)
    assert [g["name"] for g in ranked] == ["Good", "Mixed"]  # 리뷰 12개짜리는 제외
    assert "| 1 | [Good]" in to_md("Test", ranked)


def test_copy_pack_collects_all():
    from tools.game.copy_pack import collect, to_md
    items = collect()
    groups = {i["g"] for i in items}
    assert {"공통 스킬", "공통 프롬프트", "새 게임 템플릿", "에이전트", "게임별 프로필"} <= groups
    assert sum(i["g"] == "공통 프롬프트" for i in items) >= 9
    assert not any("부서진 왕관" in i["x"] for i in items if i["g"] == "공통 프롬프트")
    assert "# 에이전트:" in to_md(items)


def test_rail_shift_prototype_script_parses():
    import shutil, subprocess, pathlib, pytest
    if not shutil.which("node"):
        pytest.skip("node 없음")
    html = pathlib.Path("games/rail-shift/index.html").read_text(encoding="utf-8")
    js = html.split("<script>")[-1].split("</script>")[0]
    r = subprocess.run(["node", "-e", "new Function(require('fs').readFileSync(0,'utf8'))"], input=js,
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-300:]


def test_hub_front_handles_colon_in_description():
    import pytest
    _front = pytest.importorskip("mother.hub")._front
    fm = _front("---\nname: x\ndescription: Use for 레일 시프트: 무빙 포트리스 game\n---\nbody")
    assert fm["name"] == "x" and fm["description"].startswith("Use for 레일 시프트: 무빙")
