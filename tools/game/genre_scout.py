"""장르 인기작 조사: Steam 태그(판매 인기 상위 100) → 평가·리뷰 순위 + 기능·테마·트레일러 정리.

사용: python tools/game/genre_scout.py "Roguelike" --top 15 [--min-reviews 2000] [--out research/games]
출력: <out>/<태그>/top.md (표·기능 비교), top.json (트레일러·스크린샷 URL 포함)
"""
import argparse, json, re, time, urllib.parse, urllib.request
from pathlib import Path

UA = {"User-Agent": "game-research-bot/1.0"}


def get_json(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(2 ** i)


def tag_id(tag):
    """태그 이름(영어·한국어) → Steam 태그 번호."""
    if tag.isdigit():
        return int(tag), tag
    for lang in ("english", "koreana"):
        for t in get_json(f"https://store.steampowered.com/tagdata/populartags/{lang}"):
            if t["name"].lower() == tag.lower():
                return t["tagid"], t["name"]
    raise SystemExit(f"'{tag}' 태그 없음 — Steam 태그명으로 다시(예: Roguelike, Souls-like, Metroidvania, 로그라이크)")


def parse_rows(html):
    """Steam 검색 결과 HTML → [{appid, name, positive, negative}]"""
    rows = []
    for chunk in html.split("<a href=")[1:]:
        m = re.search(r'data-ds-appid="(\d+)"', chunk)
        t = re.search(r'class="title">([^<]+)', chunk)
        r = re.search(r"(\d+)% of the ([\d,]+) user reviews", chunk)
        if not (m and t):
            continue
        total = int(r.group(2).replace(",", "")) if r else 0
        pos = round(total * int(r.group(1)) / 100) if r else 0
        rows.append({"appid": m.group(1), "name": t.group(1), "positive": pos, "negative": total - pos})
    return rows


def search(tagid, pages=4):
    """판매 인기순(topsellers) 상위 25×pages개."""
    rows = []
    for i in range(pages):
        q = urllib.parse.urlencode({"tags": tagid, "filter": "topsellers", "infinite": 1, "start": i * 25,
                                    "count": 25, "cc": "kr", "l": "english"})
        rows += parse_rows(get_json("https://store.steampowered.com/search/results/?" + q)["results_html"])
        time.sleep(1)
    for n, r in enumerate(rows, 1):
        r["sales_rank"] = n
    return rows


def rank(apps, min_reviews=1000):
    """(긍정률을 리뷰 수로 보정한 점수) 순 정렬. 리뷰 적은 게임은 제외."""
    out = []
    for a in apps:
        pos, neg = int(a.get("positive", 0)), int(a.get("negative", 0))
        total = pos + neg
        if total < min_reviews:
            continue
        rate = pos / total
        z = 1.96  # 윌슨 하한(95%)
        wilson = (rate + z*z/(2*total) - z*((rate*(1-rate) + z*z/(4*total))/total) ** 0.5) / (1 + z*z/total)
        out.append({"appid": int(a["appid"]), "name": a.get("name", ""), "reviews": total,
                    "positive_rate": round(rate * 100, 1), "score": round(wilson * 100, 1),
                    "sales_rank": a.get("sales_rank", 0)})
    return sorted(out, key=lambda x: (x["score"], x["reviews"]), reverse=True)


def details(appid):
    d = get_json(f"https://store.steampowered.com/api/appdetails?appids={appid}&l=korean").get(str(appid), {})
    d = d.get("data") or {}
    movies = [m.get("hls_h264") or (m.get("mp4") or {}).get("480") for m in d.get("movies", [])]
    return {"short": re.sub(r"<[^>]+>", "", d.get("short_description", "")),
            "genres": [g["description"] for g in d.get("genres", [])],
            "features": [c["description"] for c in d.get("categories", [])],
            "price": (d.get("price_overview") or {}).get("final_formatted", "무료" if d.get("is_free") else ""),
            "release": (d.get("release_date") or {}).get("date", ""),
            "developer": ", ".join(d.get("developers", [])),
            "trailers": [m for m in movies if m][:2],
            "screenshots": [s["path_full"] for s in d.get("screenshots", [])[:4]],
            "store": f"https://store.steampowered.com/app/{appid}"}


def to_md(tag, games):
    lines = [f"# {tag} 장르 인기작 Top {len(games)}", "",
             "잘 만든 순(긍정률을 리뷰 수로 보정한 점수). 판매순위 = Steam 인기 판매 순위. 출처: Steam 스토어.", "",
             "| # | 게임 | 점수 | 긍정률 | 리뷰 | 판매순위 | 가격 | 출시 | 장르 |", "|---|---|---|---|---|---|---|---|---|"]
    for i, g in enumerate(games, 1):
        lines.append(f"| {i} | [{g['name']}]({g.get('store','')}) | {g['score']} | {g['positive_rate']}% | "
                     f"{g['reviews']:,} | {g.get('sales_rank','')} | {g.get('price','')} | {g.get('release','')} | {', '.join(g.get('genres', [])[:3])} |")
    feats = {}
    for g in games:
        for f in g.get("features", []):
            feats[f] = feats.get(f, 0) + 1
    lines += ["", "## 공통 기능 (상위작 중 몇 개가 가졌나)", ""]
    lines += [f"- {f}: {n}/{len(games)}" for f, n in sorted(feats.items(), key=lambda x: -x[1])]
    lines += ["", "## 한 줄 소개", ""] + [f"- **{g['name']}**: {g.get('short','')}" for g in games]
    lines += ["", "다음: 상위 3개 트레일러를 `video_frames.py`로 분석 → 기능·시스템·테마·UI 표로 정리"]
    return "\n".join(lines) + "\n"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("tag"); p.add_argument("--top", type=int, default=15)
    p.add_argument("--min-reviews", type=int, default=1000); p.add_argument("--out", default="research/games")
    a = p.parse_args()
    tid, a.tag = tag_id(a.tag)
    games = rank(search(tid), a.min_reviews)[: a.top]
    if not games:
        raise SystemExit(f"'{a.tag}' 결과 없음 — --min-reviews를 낮춰 다시")
    for g in games:
        try:
            g.update(details(g["appid"]))
        except Exception as e:
            g["error"] = str(e)[:100]
        time.sleep(1.2)  # Steam 요청 간격
    d = Path(a.out) / re.sub(r"[^\w-]+", "_", a.tag)
    d.mkdir(parents=True, exist_ok=True)
    (d / "top.json").write_text(json.dumps(games, ensure_ascii=False, indent=1), encoding="utf-8")
    (d / "top.md").write_text(to_md(a.tag, games), encoding="utf-8")
    print(f"✅ {len(games)}개 → {d/'top.md'}")


if __name__ == "__main__":
    main()
