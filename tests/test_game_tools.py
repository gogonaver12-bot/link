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
