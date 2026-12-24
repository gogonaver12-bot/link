"""AI 영상(유튜브)·AI 뉴스 수집기. 표준 라이브러리만. 키는 헤더로만 보내고 절대 출력하지 않는다.

사용(Actions): YOUTUBE_API_KEY=... python3 tools/intel/collect.py --out out/
유튜브 하루 할당(프로젝트당 보통 10,000)을 업로드와 같이 쓸 수 있어서 이 스크립트는 --budget(기본 2,500)에서 멈춘다.
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter

UA = "Mozilla/5.0 (intel-collector; +github actions)"
YT = "https://www.googleapis.com/youtube/v3/"

QUERIES = [
    ("AI video generation tutorial", "en"), ("Veo 3 Kling Sora comparison", "en"), ("AI short film made with AI", "en"),
    ("AI 3D game development Blender", "en"), ("Unity AI game development 2026", "en"), ("Blender AI 3D modeling workflow", "en"),
    ("Claude Code tutorial", "en"), ("AI coding agent workflow", "en"), ("ChatGPT GPT-6 new features", "en"),
    ("AI automation make money", "en"), ("faceless YouTube channel AI", "en"), ("AI animation workflow", "en"),
    ("AI news this week", "en"), ("open source AI video model local", "en"), ("AI music generation tutorial", "en"),
    ("AI 영상 만들기", "ko"), ("AI 게임 개발", "ko"), ("AI 자동화 부업", "ko"), ("클로드 코드", "ko"), ("AI 쇼츠 만들기", "ko"),
    ("인공지능 뉴스", "ko"), ("블렌더 AI", "ko"),
]

NEWS_FEEDS = [
    ("techcrunch-ai", "https://techcrunch.com/category/artificial-intelligence/feed/"),
    ("verge-ai", "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml"),
    ("venturebeat-ai", "https://venturebeat.com/category/ai/feed/"),
    ("mit-tr-ai", "https://www.technologyreview.com/topic/artificial-intelligence/feed"),
    ("ars-ai", "https://arstechnica.com/ai/feed/"),
    ("the-decoder", "https://the-decoder.com/feed/"),
    ("marktechpost", "https://www.marktechpost.com/feed/"),
    ("hf-blog", "https://huggingface.co/blog/feed.xml"),
    ("openai-news", "https://openai.com/news/rss.xml"),
    ("deepmind", "https://deepmind.google/blog/rss.xml"),
    ("google-ai", "https://blog.google/technology/ai/rss/"),
    ("simonwillison", "https://simonwillison.net/atom/everything/"),
    ("latent-space", "https://www.latent.space/feed"),
    ("aitimes-kr", "https://www.aitimes.com/rss/allArticle.xml"),
    ("zdnet-kr", "https://feeds.feedburner.com/zdkorea"),
    ("80lv", "https://80.lv/feed/"),
    ("cgchannel", "https://www.cgchannel.com/feed/"),
    ("blender-news", "https://www.blender.org/feed/"),
    ("unity-blog", "https://blog.unity.com/feed"),
    ("tubefilter", "https://www.tubefilter.com/feed/"),
]
GNEWS = [
    ("AI video generation", "en"), ("AI agents", "en"), ("Claude Anthropic", "en"), ("OpenAI", "en"), ("Gemini Google AI", "en"),
    ("AI game development", "en"), ("Blender AI", "en"), ("Unity AI", "en"), ("YouTube AI policy", "en"), ("AI automation business", "en"),
    ("생성형 AI", "ko"), ("AI 영상", "ko"), ("AI 에이전트", "ko"), ("AI 게임", "ko"), ("유튜브 AI", "ko"), ("오픈AI", "ko"), ("클로드", "ko"),
]


def get(url: str, headers: dict | None = None, timeout: int = 25) -> tuple[int, bytes]:
    req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b""
    except Exception:
        return 0, b""


class YouTube:
    COST = {"search": 100, "videos": 1, "channels": 1, "playlistItems": 1}

    def __init__(self, key: str, budget: int):
        self.key, self.budget, self.used, self.errors = key, budget, 0, Counter()

    def call(self, ep: str, **params):
        cost = self.COST[ep]
        if self.used + cost > self.budget:
            return None
        self.used += cost
        code, body = get(YT + ep + "?" + urllib.parse.urlencode(params), {"X-goog-api-key": self.key})
        if code != 200:
            self.errors[f"{ep}:{code}"] += 1  # 코드만 남김, 주소·키는 남기지 않음
            return None
        return json.loads(body)


def iso_dur(s: str) -> int:
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", s or "")
    if not m:
        return 0
    d, h, mi, se = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + se


def collect_youtube(key: str, budget: int, after: str) -> tuple[list[dict], dict]:
    yt = YouTube(key, budget)
    found: dict[str, dict] = {}
    chan_count: Counter = Counter()
    for q, lang in QUERIES:
        r = yt.call("search", part="snippet", q=q, type="video", order="viewCount", maxResults=50,
                    publishedAfter=after, relevanceLanguage=lang)
        if r is None:
            if yt.used + 100 > yt.budget:
                break
            continue
        for it in r.get("items", []):
            vid = it["id"].get("videoId")
            if vid and vid not in found:
                found[vid] = {"id": vid, "src": "search:" + q}
                chan_count[it["snippet"]["channelId"]] += 1
    # 자주 나온 채널의 최근 업로드(아주 싸다: 50개당 1)
    top = [c for c, _ in chan_count.most_common(80)]
    uploads = {}
    for i in range(0, len(top), 50):
        r = yt.call("channels", part="contentDetails,statistics,snippet", id=",".join(top[i:i + 50]), maxResults=50)
        for it in (r or {}).get("items", []):
            uploads[it["id"]] = it["contentDetails"]["relatedPlaylists"]["uploads"]
    for ch, pl in uploads.items():
        token = None
        for _ in range(2):  # 채널당 최근 100편
            p = {"part": "contentDetails", "playlistId": pl, "maxResults": 50}
            if token:
                p["pageToken"] = token
            r = yt.call("playlistItems", **p)
            if not r:
                break
            for it in r.get("items", []):
                vid = it["contentDetails"]["videoId"]
                found.setdefault(vid, {"id": vid, "src": "channel:" + ch})
            token = r.get("nextPageToken")
            if not token:
                break
    ids = list(found)
    out = []
    for i in range(0, len(ids), 50):
        r = yt.call("videos", part="snippet,statistics,contentDetails", id=",".join(ids[i:i + 50]), maxResults=50)
        for it in (r or {}).get("items", []):
            sn, st = it["snippet"], it.get("statistics", {})
            out.append({"id": it["id"], "title": sn.get("title", ""), "channel": sn.get("channelTitle", ""),
                        "channelId": sn.get("channelId", ""), "published": sn.get("publishedAt", "")[:10],
                        "views": int(st.get("viewCount", 0) or 0), "likes": int(st.get("likeCount", 0) or 0),
                        "comments": int(st.get("commentCount", 0) or 0),
                        "seconds": iso_dur(it.get("contentDetails", {}).get("duration", "")),
                        "lang": sn.get("defaultAudioLanguage") or sn.get("defaultLanguage") or "",
                        "tags": (sn.get("tags") or [])[:12], "desc": (sn.get("description") or "")[:500],
                        "src": found[it["id"]]["src"]})
    return out, {"units_used": yt.used, "budget": yt.budget, "errors": dict(yt.errors), "videos": len(out)}


def strip(t: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t or ""))).strip()


def parse_feed(name: str, body: bytes) -> list[dict]:
    try:
        root = ET.fromstring(body)
    except ET.ParseError:
        return []
    ns = {"a": "http://www.w3.org/2005/Atom"}
    out = []
    for it in root.iter("item"):
        out.append({"title": strip(it.findtext("title")), "link": (it.findtext("link") or "").strip(),
                    "date": (it.findtext("pubDate") or "").strip(), "summary": strip(it.findtext("description"))[:400],
                    "source": name})
    for e in root.findall("a:entry", ns):
        link = e.find("a:link", ns)
        out.append({"title": strip(e.findtext("a:title", default="", namespaces=ns)),
                    "link": link.get("href") if link is not None else "",
                    "date": e.findtext("a:updated", default="", namespaces=ns),
                    "summary": strip(e.findtext("a:summary", default="", namespaces=ns) or e.findtext("a:content", default="", namespaces=ns))[:400],
                    "source": name})
    return out


def collect_news() -> tuple[list[dict], dict]:
    items, stat = [], {}
    feeds = list(NEWS_FEEDS)
    for q, lang in GNEWS:
        hl, gl = ("ko", "KR") if lang == "ko" else ("en-US", "US")
        feeds.append((f"gnews:{q}", "https://news.google.com/rss/search?" + urllib.parse.urlencode(
            {"q": q + " when:30d", "hl": hl, "gl": gl, "ceid": f"{gl}:{hl.split('-')[0]}"})))
    for name, url in feeds:
        code, body = get(url)
        got = parse_feed(name, body) if code == 200 else []
        stat[name] = len(got) if code == 200 else f"http {code}"
        items += got
        time.sleep(0.3)
    # 해커뉴스: 최근 30일 AI 이야기 중 점수 높은 것
    since = int(time.time()) - 30 * 86400
    for q in ["AI", "LLM", "Claude", "OpenAI", "agent", "video generation", "Blender", "game AI"]:
        for page in range(3):
            code, body = get("https://hn.algolia.com/api/v1/search?" + urllib.parse.urlencode(
                {"query": q, "tags": "story", "numericFilters": f"created_at_i>{since},points>40", "hitsPerPage": 100, "page": page}))
            if code != 200:
                break
            hits = json.loads(body).get("hits", [])
            for h in hits:
                items.append({"title": h.get("title", ""), "link": h.get("url") or f"https://news.ycombinator.com/item?id={h.get('objectID')}",
                              "date": (h.get("created_at") or "")[:10], "summary": f"HN {h.get('points')}점 댓글 {h.get('num_comments')}",
                              "source": "hackernews", "points": h.get("points", 0)})
            if len(hits) < 100:
                break
    stat["hackernews"] = sum(1 for i in items if i["source"] == "hackernews")
    code, body = get("https://huggingface.co/api/daily_papers?limit=100")
    if code == 200:
        for p in json.loads(body):
            pa = p.get("paper", {})
            items.append({"title": pa.get("title", ""), "link": "https://huggingface.co/papers/" + pa.get("id", ""),
                          "date": (p.get("publishedAt") or "")[:10], "summary": strip(pa.get("summary", ""))[:400],
                          "source": "hf-papers", "points": pa.get("upvotes", 0)})
    stat["hf-papers"] = sum(1 for i in items if i["source"] == "hf-papers")
    seen, uniq = set(), []
    for i in items:
        k = re.sub(r"\W+", "", i["title"].lower())[:90]
        if i["title"] and k not in seen:
            seen.add(k)
            uniq.append(i)
    return uniq, stat


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="out")
    ap.add_argument("--budget", type=int, default=2500)
    ap.add_argument("--after", default="2026-06-01T00:00:00Z")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    report = {"date": time.strftime("%Y-%m-%d")}
    key = os.environ.get("YOUTUBE_API_KEY", "")
    if key:
        vids, report["youtube"] = collect_youtube(key, a.budget, a.after)
        with open(os.path.join(a.out, "yt_videos.jsonl"), "w", encoding="utf-8") as f:
            for v in vids:
                f.write(json.dumps(v, ensure_ascii=False) + "\n")
    else:
        report["youtube"] = "no key"
    news, report["news"] = collect_news()
    with open(os.path.join(a.out, "news.jsonl"), "w", encoding="utf-8") as f:
        for n in news:
            f.write(json.dumps(n, ensure_ascii=False) + "\n")
    report["news_total"] = len(news)
    json.dump(report, open(os.path.join(a.out, "report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in report.items() if k != "news"}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
