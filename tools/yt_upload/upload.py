#!/usr/bin/env python3
"""대기열(data/upload_queue.json)의 영상 한 편을 골라 유튜브 채널에 올린다. 앱에서 '올리기'를 누른 영상만 실행된다.

방법 (GitHub Secrets에 있는 것 순서대로):
  1) 기존 자비스 구글 앱 (YT_REFRESH_<채널키 대문자> + GOOGLE_OAUTH_CLIENT_ID/SECRET) — 예전 숏츠가 공개로 올라간 그 통로.
     토큰은 PC에서 tools/google_login/google_login_<채널키>.bat 로 만든다. 하루 약 6편(구글 API 하루 한도 10,000점, 1편 1,600점).
  2) Upload-Post (UPLOADPOST_API_KEY) — 무료 월 10편, 1)이 없을 때만.
키 값은 출력·파일 어디에도 남기지 않는다. 표준 라이브러리만 쓴다.
사용: python tools/yt_upload/upload.py --id bs-story6_mirror_town --channel blocksull
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ytkeys  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
QUEUE = ROOT / "data" / "upload_queue.json"
CHANNELS = ROOT / "data" / "upload_channels.json"
UA = {"User-Agent": "link-yt-upload/1.0"}
WAIT = 5


class Unsure(Exception):
    """보내다 끊겨 유튜브가 받았는지 모름. 확인 전에는 다시 올리지 않는다."""


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def http(url, data=None, headers=None, method=None, timeout=600):
    req = urllib.request.Request(url, data=data, headers={**UA, **(headers or {})}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()


def shorts_title(it):
    if it.get("kind") == "long":
        return (it.get("title_edit") or it["title"]).strip()[:100]
    t = (it.get("title_edit") or it["title"]).strip()[:90]
    return t if "#shorts" in t.lower() else (t + " #shorts")[:100]


def clean_description(value):
    """Match the app preview: YouTube disallows ASCII angle brackets and >5000 UTF-8 bytes."""
    t = str(value or "").replace("->", "→").replace("<-", "←").replace("<", "‹").replace(">", "›")
    t = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", t)
    raw = t.encode("utf-8")
    if len(raw) <= 5000:
        return t
    return raw[:5000].decode("utf-8", "ignore").rstrip()


def category(it, ch):
    """유튜브 분류: 채널 설정(category)이 있으면 그것, 없으면 예전 규칙."""
    return str(ch.get("category") or ("20" if it["source"] == "blocksull" else "28" if it["source"].startswith(("whatif", "body")) else "27"))


def publish_time(value, at=None):
    """예약 공개 시각 검사: 15분 뒤 ~ 14일 안의 UTC 시각만. 빈 값이면 바로 공개."""
    if not value:
        return ""
    if not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", value):
        raise ValueError("예약 시각 모양이 잘못됐어요")
    t, n = datetime.fromisoformat(value.replace("Z", "+00:00")), at or datetime.now(timezone.utc)
    if not n + timedelta(minutes=15) <= t <= n + timedelta(days=14):
        raise ValueError("예약 시각이 지났거나 너무 멀어요. 다시 골라 주세요")
    return value


def multipart(fields, files):
    b = uuid.uuid4().hex
    out = bytearray()
    for k, v in fields:
        out += f"--{b}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n".encode() + str(v).encode() + b"\r\n"
    for k, name, data, ctype in files:
        out += f"--{b}\r\nContent-Disposition: form-data; name=\"{k}\"; filename=\"{name}\"\r\nContent-Type: {ctype}\r\n\r\n".encode()
        out += data + b"\r\n"
    out += f"--{b}--\r\n".encode()
    return bytes(out), f"multipart/form-data; boundary={b}"


def via_uploadpost(it, ch, video, key):
    fields = [("user", ch.get("uploadpost_user") or ch["key"]), ("platform[]", "youtube"),
              ("title", shorts_title(it)), ("youtube_title", shorts_title(it)),
              ("description", clean_description(it.get("description", ""))), ("privacyStatus", it.get("privacy", "public")),
              ("selfDeclaredMadeForKids", "false"), ("containsSyntheticMedia", "true"), ("categoryId", category(it, ch))]
    fields += [("tags[]", t) for t in it.get("tags", [])]
    body, ctype = multipart(fields, [("video", Path(it["path"]).name, video, "video/mp4")])
    try:
        code, _, resp = http("https://api.upload-post.com/api/upload", body, {"Authorization": f"Apikey {key}", "Content-Type": ctype}, "POST", 900)
    except Exception:
        raise Unsure("보내다 끊겨서 올라갔는지 몰라요. 유튜브 채널에서 먼저 봐 주세요")
    txt = resp.decode("utf-8", "replace")
    if code >= 500:
        raise Unsure("보내다 끊겨서 올라갔는지 몰라요. 유튜브 채널에서 먼저 봐 주세요")
    if code >= 300:
        raise RuntimeError(f"Upload-Post {code}: {txt[:300]}")
    m = re.search(r"(?:youtube\.com/(?:shorts/|watch\?v=)|youtu\.be/)([\w-]{11})", txt) or re.search(r'"video_id"\s*:\s*"([\w-]{11})"', txt)
    return {"method": "uploadpost", "youtube_id": m.group(1) if m else "", "locked_private": False, "note": "" if m else txt[:200]}


def cross_post(it, ch, video, key):
    """유튜브에 올린 같은 영상을 틱톡·인스타 릴스에도 (채널의 cross_platforms에 적힌 곳만, Upload-Post 계정에 연결돼 있어야 함).
    실패해도 유튜브 업로드는 그대로 성공으로 둔다."""
    plats = [p for p in ch.get("cross_platforms", []) if p in ("tiktok", "instagram")]
    if not plats or not key:
        return {}
    title = shorts_title(it)
    caption = (title + "\n" + " ".join("#" + t.replace(" ", "") for t in it.get("tags", [])[:6])).strip()
    fields = [("user", ch.get("uploadpost_user") or ch["key"]), ("title", caption)]
    fields += [("platform[]", p) for p in plats]
    if "instagram" in plats:
        fields += [("media_type", "REELS"), ("share_to_feed", "true")]
    if "tiktok" in plats:
        fields += [("privacy_level", "PUBLIC_TO_EVERYONE"), ("is_aigc", "true")]
    body, ctype = multipart(fields, [("video", Path(it["path"]).name, video, "video/mp4")])
    try:
        code, _, resp = http("https://api.upload-post.com/api/upload", body, {"Authorization": f"Apikey {key}", "Content-Type": ctype}, "POST", 900)
        txt = resp.decode("utf-8", "replace")
        return {"cross": {"platforms": plats, "ok": code < 300, "at": now(), "note": "" if code < 300 else txt[:200]}}
    except Exception as e:
        return {"cross": {"platforms": plats, "ok": False, "at": now(), "note": str(e).replace(key, "***")[:200]}}


def google_token(refresh):
    tok = urllib.parse.urlencode({"client_id": os.environ["GOOGLE_OAUTH_CLIENT_ID"], "client_secret": os.environ["GOOGLE_OAUTH_CLIENT_SECRET"],
                                  "refresh_token": refresh, "grant_type": "refresh_token"}).encode()
    code, _, r = http("https://oauth2.googleapis.com/token", tok, {"Content-Type": "application/x-www-form-urlencoded"}, "POST", 60)
    if code != 200:
        raise RuntimeError(f"구글 로그인 갱신 실패 {code} — 채널을 다시 연결해 주세요")
    return json.loads(r)["access_token"]


def find_recent(want, access, since):
    """채널의 최근 올린 영상에서 같은 제목을 찾는다(since 뒤에 올라간 것만). 찾으면 id, 없으면 "". 못 읽으면 Unsure."""
    hdr = {"Authorization": f"Bearer {access}"}
    try:
        code, _, r = http("https://www.googleapis.com/youtube/v3/channels?part=contentDetails&mine=true", headers=hdr, timeout=60)
        pl = json.loads(r)["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"] if code == 200 else ""
        rows, page = [] if pl else None, ""
        for _ in range(6 if pl else 0):   # 최근 300편까지
            code, _, r = http(f"https://www.googleapis.com/youtube/v3/playlistItems?part=snippet&maxResults=50&playlistId={pl}" + (f"&pageToken={page}" if page else ""), headers=hdr, timeout=60)
            if code == 404 and not rows:   # 아직 한 편도 안 올린 새 채널
                break
            j = json.loads(r) if code == 200 else None
            if j is None:
                rows = None
                break
            rows, page = rows + j["items"], j.get("nextPageToken", "")
            if not page or (since and j["items"] and j["items"][-1]["snippet"]["publishedAt"] < since[:16]):
                break
    except Exception:
        rows = None
    if rows is None:
        raise Unsure("올라갔는지 아직 확인하지 못했어요. 유튜브 채널에서 먼저 봐 주세요")
    return next((x["snippet"]["resourceId"]["videoId"] for x in rows
                 if x["snippet"]["title"].strip() == want.strip() and x["snippet"]["publishedAt"] >= since[:16]), "")


def send_video(it, loc, video, access, since):
    """영상 본문 보내기. 답을 못 받으면 같은 전송 창구에 결과를 물어보고, 그래도 모르면 채널에서 찾아본다."""
    try:
        code, _, r = http(loc, video, {"Content-Type": "video/mp4"}, "PUT", 900)
    except Exception:
        code, r = 0, b""
    cut = not code or code >= 500   # 한 번이라도 끊겼으면 뒤의 거절(4xx)은 '안 올라감'의 증거가 아님
    for _ in range(3):
        if code and code < 500:
            break
        time.sleep(WAIT)
        try:
            code, _, r = http(loc, b"", {"Content-Range": f"bytes */{len(video)}"}, "PUT", 60)
        except Exception:
            code, r = 0, b""
    if code in (200, 201):
        return json.loads(r)
    if code and code != 308 and not cut:
        raise RuntimeError(f"유튜브 업로드 실패 {code}: {r.decode('utf-8', 'replace')[:300]}")
    vid = find_recent(shorts_title(it), access, since)   # 못 읽으면 Unsure
    if vid:
        return {"id": vid}
    if code == 308:
        raise RuntimeError("유튜브로 보내다 끊겼어요. 채널에 올라간 영상은 없어요. 다시 올려 주세요")
    raise Unsure("보내다 끊겨서 올라갔는지 몰라요. 잠시 뒤 다시 누르면 먼저 확인해요")


def look_first(it, channel, refresh):
    """'확인 필요' 영상을 보낸 채널에서 찾는다. 찾으면 id, 확실히 없으면 "". 그 밖의 모든 경우는 Unsure(올리지 않음)."""
    if channel != it.get("channel"):
        raise Unsure("지난번에 보낸 채널에서 먼저 확인해야 해요. 그 채널을 골라 다시 눌러 주세요")
    try:
        sent = it["first_sent_at"]
        vid = find_recent(it["sent_title"], google_token(refresh), sent)
        old = datetime.now(timezone.utc) - datetime.fromisoformat(sent) >= timedelta(minutes=15)
    except Unsure:
        raise
    except Exception:
        raise Unsure("올라갔는지 아직 확인하지 못했어요. 유튜브 채널에서 먼저 봐 주세요")
    if not vid and not old:
        raise Unsure("유튜브가 아직 정리 중일 수 있어요. 15분 뒤에 다시 눌러 주세요")
    return vid


def set_thumb(it, vid, access):
    """긴 영상만 준비한 썸네일을 단다(쇼츠는 영상 장면이 보여서 안 씀). 실패해도 업로드는 성공으로 둔다."""
    if it.get("kind") != "long" or not it.get("thumb_url"):
        return {}
    try:
        code, _, img = http(it["thumb_url"], timeout=60)
        if code != 200 or not 1000 < len(img) <= 2_000_000:
            return {"thumb_set": False}
        ctype = "image/png" if img[:4] == b"\x89PNG" else "image/jpeg"
        code, _, _ = http(f"https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={vid}", img,
                          {"Authorization": f"Bearer {access}", "Content-Type": ctype}, "POST", 120)
        return {"thumb_set": code == 200}
    except Exception:
        return {"thumb_set": False}


def via_google(it, ch, video, refresh, publish_at=""):
    access = google_token(refresh)
    meta = {"snippet": {"title": shorts_title(it), "description": clean_description(it.get("description", "")), "tags": it.get("tags", []),
                        "categoryId": category(it, ch), "defaultLanguage": it.get("lang", "ko"), "defaultAudioLanguage": it.get("lang", "ko")},
            "status": {"privacyStatus": it.get("privacy", "public"), "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True}}
    if publish_at:  # 예약 공개: 비공개로 올려 두면 유튜브가 그 시각에 공개로 바꿈
        meta["status"].update({"privacyStatus": "private", "publishAt": publish_at})
    code, h, r = http("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
                      json.dumps(meta).encode(), {"Authorization": f"Bearer {access}", "Content-Type": "application/json; charset=UTF-8",
                                                  "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(len(video))}, "POST", 60)
    loc = h.get("Location") or h.get("location")
    if code != 200 or not loc:
        raise RuntimeError(f"유튜브 업로드 시작 실패 {code}: {r.decode('utf-8', 'replace')[:300]}")
    v = send_video(it, loc, video, access, it.get("attempted_at") or now())
    return {"method": "google", "youtube_id": v["id"], **({"publish_at": publish_at} if publish_at else {}), **set_thumb(it, v["id"], access),
            "locked_private": not publish_at and v.get("status", {}).get("privacyStatus", "public") != "public"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--id", required=True)
    ap.add_argument("--channel", required=True)
    ap.add_argument("--publish-at", default="", help="예약 공개 UTC 시각(예: 2026-12-29T10:30:00Z). 비우면 바로 공개")
    a = ap.parse_args()
    q = json.loads(QUEUE.read_text(encoding="utf-8"))
    chs = {c["key"]: c for c in json.loads(CHANNELS.read_text(encoding="utf-8"))["channels"]}
    it = next((i for i in q["items"] if i["id"] == a.id), None)
    ch = chs.get(a.channel)
    if not it or not ch:
        sys.exit(f"대기열에 {a.id} 또는 채널 {a.channel}이 없어요")
    if it.get("status") == "uploaded":
        sys.exit(f"이미 올린 영상이에요 ({it.get('youtube_id')}) — 두 번 올리지 않아요")

    unsure = it.get("status") == "check"
    it["attempted_at"] = now()
    upkey = os.getenv("UPLOADPOST_API_KEY", "").strip()
    refresh = ytkeys.refresh(a.channel)
    try:
        vid = ""
        if unsure:  # 지난번에 올라갔는지 모르는 영상: 채널부터 찾아보고, 없는 게 확실할 때만 다시 올린다
            vid = look_first(it, a.channel, refresh)
        if not vid:
            it["status"] = "ready"
            it.pop("publish_at", None)
            if not upkey and not refresh:
                raise RuntimeError(f"채널 '{ch['name']}' 연결 키가 아직 없어요")
            publish_at = publish_time(a.publish_at)
            if publish_at and not refresh:
                raise RuntimeError("예약 공개는 채널이 구글로 연결돼 있어야 해요")
            if publish_at and any(i["id"] != a.id and i.get("channel") == a.channel and i.get("publish_at") == publish_at for i in q["items"]):
                raise RuntimeError("그 시각에는 이미 다른 영상이 예약돼 있어요. 다시 골라 주세요")
            if refresh:  # 기록이 빠졌어도 채널에 같은 제목이 이미 있으면 올리지 않는다
                try:
                    vid = find_recent(shorts_title(it), google_token(refresh), "")
                except Unsure:
                    raise RuntimeError("채널에 같은 영상이 있는지 확인하지 못해 올리지 않았어요. 잠시 뒤 다시 눌러 주세요")
        if vid:
            res, video = {"method": "google", "youtube_id": vid, "locked_private": False}, b""
        else:
            code, _, video = http(it["video_url"], timeout=300)
            if code != 200 or len(video) < 10000:
                raise RuntimeError(f"영상 파일을 못 받음 ({code})")
            # 보내기 직전에 '확인 필요'로 적어 둔다: 도중에 실행이 꺼져도 다음에 확인부터 하게
            it.update({"status": "check", "error": "보내는 중에 멈췄어요. 다시 누르면 먼저 확인해요", "channel": a.channel, "first_sent_at": now(),
                       "sent_title": shorts_title(it), **({"publish_at": publish_at} if publish_at else {})})
            QUEUE.write_text(json.dumps(q, ensure_ascii=False, indent=1), encoding="utf-8")
            res = via_google(it, ch, video, refresh, publish_at) if refresh else via_uploadpost(it, ch, video, upkey)
        it.update({"status": "uploaded", "channel": a.channel, "uploaded_at": (it.get("first_sent_at") if vid else "") or now(), **res})
        for k in ("error", "first_sent_at", "sent_title"):
            it.pop(k, None)
        if it.get("youtube_id"):
            it["youtube_url"] = ("https://www.youtube.com/watch?v=" if it.get("kind") == "long" else "https://youtube.com/shorts/") + it["youtube_id"]
        if not it.get("publish_at") and video:  # 예약 공개는 다른 곳에 먼저 새어 나가지 않게
            it.update(cross_post(it, ch, video, upkey))
    except Unsure as e:
        it.update({"status": "check", "error": str(e)[:300]})
    except Exception as e:  # 다운로드/네트워크 오류도 대기열에 기록; 키 값은 남기지 않음
        msg = str(e).replace(upkey or "\0", "***").replace(refresh or "\0", "***")
        for k in ("publish_at", "first_sent_at", "sent_title"):
            it.pop(k, None)
        it.update({"status": "failed", "error": msg[:300], "channel": a.channel})
    q["updated"] = now()
    QUEUE.write_text(json.dumps(q, ensure_ascii=False, indent=1), encoding="utf-8")
    print(("✅ 올림: " + it.get("youtube_url", it["id"])) if it["status"] == "uploaded" else ("⚠️ " + it.get("error", "")))
    if it["status"] != "uploaded":
        sys.exit(1)


if __name__ == "__main__":
    main()
