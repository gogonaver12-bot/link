#!/usr/bin/env python3
"""올린 영상(data/upload_queue.json 의 status=uploaded)의 조회수·좋아요·댓글·공개 상태를 받아 오고,
쇼츠로 잡혔는지(youtube.com/shorts/<id> 가 그대로 열리는지) 확인해 앱이 보여 줄 수 있게 적는다.

- 읽기만 한다. 올리기·지우기·수정은 하지 않는다.
- 쇼츠로 안 잡힌 영상은 reupload=True 표시만 한다(다시 올리는 건 민님이 앱에서 영상마다 정함).
- 키는 GitHub Secrets 환경변수에서만 읽고 어디에도 쓰지 않는다: YOUTUBE_API_KEY(공개 영상) 또는
  채널별 YT_REFRESH_<채널> + GOOGLE_OAUTH_CLIENT_ID/SECRET(비공개 영상까지).
사용: python tools/yt_upload/stats.py   (실패해도 대기열은 그대로 둠)
"""
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ytkeys  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
QUEUE = ROOT / "data" / "upload_queue.json"
UA = {"User-Agent": "link-yt-stats/1.0"}
API = "https://www.googleapis.com/youtube/v3/videos"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def http(url, data=None, headers=None, method=None, follow=True, timeout=60):
    req = urllib.request.Request(url, data=data, headers={**UA, **(headers or {})}, method=method)
    opener = urllib.request.build_opener() if follow else urllib.request.build_opener(NoRedirect)
    try:
        with opener.open(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except Exception:
        return 0, b""


def iso_dur(d):
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", d or "")
    if not m:
        return None
    dd, h, mi, s = (int(x or 0) for x in m.groups())
    return dd * 86400 + h * 3600 + mi * 60 + s


def access_token(channel):
    ref = ytkeys.refresh(channel)
    cid, sec = os.getenv("GOOGLE_OAUTH_CLIENT_ID", "").strip(), os.getenv("GOOGLE_OAUTH_CLIENT_SECRET", "").strip()
    if not (ref and cid and sec):
        return ""
    body = urllib.parse.urlencode({"client_id": cid, "client_secret": sec, "refresh_token": ref, "grant_type": "refresh_token"}).encode()
    code, r = http("https://oauth2.googleapis.com/token", body, {"Content-Type": "application/x-www-form-urlencoded"}, "POST")
    try:
        return json.loads(r)["access_token"] if code == 200 else ""
    except (ValueError, KeyError):
        return ""


def fetch_videos(ids, token="", key=""):
    """videos.list 로 통계·상태·길이를 받는다(50개씩). 키가 없으면 빈 dict."""
    out = {}
    for n in range(0, len(ids), 50):
        q = {"part": "statistics,status,contentDetails", "id": ",".join(ids[n:n + 50])}
        hdr = {}
        if token:
            hdr["Authorization"] = f"Bearer {token}"
        elif key:
            q["key"] = key
        else:
            return out
        code, r = http(API + "?" + urllib.parse.urlencode(q), headers=hdr)
        if code != 200:
            continue
        for v in json.loads(r).get("items", []):
            st, cd, ss = v.get("statistics", {}), v.get("contentDetails", {}), v.get("status", {})
            out[v["id"]] = {"views": int(st.get("viewCount", 0) or 0), "likes": int(st.get("likeCount", 0) or 0),
                            "comments": int(st.get("commentCount", 0) or 0), "privacy": ss.get("privacyStatus", ""),
                            "duration_s": iso_dur(cd.get("duration"))}
    return out


def fetch_watched(token):
    """영상별 평균 시청률(%). 채널 연결에 '분석 읽기' 허락(yt-analytics.readonly)이 있을 때만, 없으면 빈 dict."""
    q = {"ids": "channel==MINE", "startDate": "2026-01-01", "endDate": datetime.now(timezone.utc).date().isoformat(),
         "metrics": "views,averageViewPercentage,subscribersGained", "dimensions": "video", "sort": "-views", "maxResults": 200}
    code, r = http("https://youtubeanalytics.googleapis.com/v2/reports?" + urllib.parse.urlencode(q), headers={"Authorization": f"Bearer {token}"})
    if code != 200:
        return {}
    return {row[0]: {"watched": round(row[2], 1), "subs_gained": int(row[3])} for row in json.loads(r).get("rows") or []}


def shorts_check(vid):
    """youtube.com/shorts/<id> 가 200이면 쇼츠, 다른 곳(watch)으로 넘기면 쇼츠 아님. 못 알아내면 None."""
    code, _ = http(f"https://www.youtube.com/shorts/{urllib.parse.quote(vid)}", follow=False, timeout=30)
    return True if code == 200 else False if code in (301, 302, 303, 307, 308) else None


def apply(items, found, shorts, at):
    """받은 값을 대기열 항목에 적는다. 쇼츠 아님(또는 3분 넘는 길이)이면 reupload 표시."""
    for it in items:
        vid = it.get("youtube_id")
        if not vid or vid not in found:
            continue
        st = dict(found[vid])
        if it.get("kind") == "long" or st.get("privacy") not in (None, "", "public"):  # 긴 영상·예약(아직 비공개)은 쇼츠 검사를 안 함
            it["stats"] = {**st, "is_short": None, "at": at}
            it.pop("reupload", None)
            continue
        sh = shorts.get(vid)
        if st.get("duration_s") and st["duration_s"] > 180:
            sh = False
        st["is_short"] = sh
        st["at"] = at
        it["stats"] = st
        if sh is False:
            it["reupload"] = True
        else:
            it.pop("reupload", None)
    return items


def main():
    q = json.loads(QUEUE.read_text(encoding="utf-8"))
    up = [i for i in q.get("items", []) if i.get("status") == "uploaded" and i.get("youtube_id")]
    if not up:
        print("올린 영상 없음")
        return
    key = os.getenv("YOUTUBE_API_KEY", "").strip()
    found = {}
    by_ch = {}
    for it in up:
        by_ch.setdefault(it.get("channel", ""), []).append(it["youtube_id"])
    for ch, ids in by_ch.items():
        tok = access_token(ch) if ch else ""
        got = fetch_videos(ids, tok, key)
        for vid, w in (fetch_watched(tok) if tok else {}).items():
            if vid in got:
                got[vid].update(w)
        found.update(got)
    shorts = {i["youtube_id"]: shorts_check(i["youtube_id"]) for i in up}
    at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    apply(up, found, shorts, at)
    QUEUE.write_text(json.dumps(q, ensure_ascii=False, indent=1), encoding="utf-8")
    bad = sum(1 for i in up if i.get("reupload"))
    print(f"📊 올린 영상 {len(up)}편 중 조회수 받은 것 {sum(1 for i in up if i['youtube_id'] in found)}편, 쇼츠로 안 잡힌 것 {bad}편")


if __name__ == "__main__":
    main()
