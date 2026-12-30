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
import hashlib
import json
import os
import re
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
QUEUE = ROOT / "data" / "upload_queue.json"
CHANNELS = ROOT / "data" / "upload_channels.json"
STATUS = ROOT / "data" / "upload_channel_status.json"
UA = {"User-Agent": "link-yt-upload/1.0"}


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


def category(it):
    """유튜브 분류: 로블록스 20(게임), 만약에·몸 상식 28(과학), 이야기 채널 24(엔터테인먼트), 나머지 27(교육)."""
    s = it["source"]
    return "20" if s == "blocksull" else "24" if s == "kstory" else "28" if s.startswith(("whatif", "body")) else "27"


def check_channel_id(ch, access):
    """채널 목록에 channel_id가 적힌 채널은, 로그인된 유튜브 채널이 정말 그 채널일 때만 올린다(이름은 바뀔 수 있어 ID로 본다)."""
    want = (ch.get("channel_id") or "").strip()
    if not want:
        return
    code, _, r = http("https://www.googleapis.com/youtube/v3/channels?part=id&mine=true", headers={"Authorization": f"Bearer {access}"}, timeout=60)
    got = [i.get("id") for i in json.loads(r).get("items", [])] if code == 200 else []
    if got != [want]:
        raise RuntimeError(f"올리지 않고 멈췄어요: 연결된 유튜브 채널이 '{ch['name']}'이 아니에요 — 연결 파일을 다시 실행해 그 채널을 골라 주세요" if got
                           else f"올리지 않고 멈췄어요: 연결된 채널을 확인하지 못했어요({code})")


def check_before_private(it, ch, access):
    """비공개로 올려 두기 전에: 연결 확인 때 적어 둔 채널 ID와 같은지, 같은 제목이 이미 그 채널에 없는지 본다. 하나라도 확인이 안 되면 멈춘다."""
    want = json.loads(STATUS.read_text(encoding="utf-8")).get(ch["key"], {}).get("channel_id", "")
    if not want:
        raise RuntimeError("올리지 않고 멈췄어요: 이 채널의 ID가 아직 확인되지 않았어요")
    check_channel_id({**ch, "channel_id": want}, access)
    api, auth = "https://www.googleapis.com/youtube/v3/", {"Authorization": f"Bearer {access}"}

    def get(q):
        code, _, r = http(api + q, headers=auth, timeout=60)
        if code != 200:
            raise RuntimeError(f"올리지 않고 멈췄어요: 이미 올라간 편인지 확인하지 못했어요({code})")
        return json.loads(r)
    bare = lambda t: re.sub(r"\s+|#shorts", "", t.lower())
    pl = get("channels?part=contentDetails&mine=true")["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    page = ""
    for _ in range(20):
        d = get(f"playlistItems?part=snippet&maxResults=50&playlistId={pl}" + (f"&pageToken={page}" if page else ""))
        for v in d.get("items", []):
            if bare(v["snippet"]["title"]) == bare(shorts_title(it)):
                raise RuntimeError(f"올리지 않고 멈췄어요: 같은 제목이 이미 채널에 있어요({v['snippet']['resourceId']['videoId']})")
        page = d.get("nextPageToken", "")
        if not page:
            return
    raise RuntimeError("올리지 않고 멈췄어요: 채널의 영상을 끝까지 확인하지 못했어요")


def get_video(it):
    """올릴 파일을 받는다. 나눠 둔 큰 원본(parts)은 이어 붙이고, 적어 둔 sha256과 다르면 멈춘다."""
    urls = it.get("parts") or [it["video_url"]]
    buf = []
    for u in urls:
        code, _, b = http(u, timeout=300)
        if code != 200 or not b:
            raise RuntimeError(f"영상 파일을 못 받음 ({code})")
        buf.append(b)
    video = b"".join(buf)
    if it.get("parts") and hashlib.sha256(video).hexdigest() != it.get("full_sha256"):
        raise RuntimeError("영상 파일 조각이 원본과 달라 올리지 않았어요")
    if len(video) < 10000:
        raise RuntimeError("영상 파일을 못 받음 (너무 작음)")
    return video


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
              ("selfDeclaredMadeForKids", "true" if it.get("made_for_kids") else "false"), ("containsSyntheticMedia", "true"), ("categoryId", category(it))]
    fields += [("tags[]", t) for t in it.get("tags", [])]
    body, ctype = multipart(fields, [("video", Path(it["path"]).name, video, "video/mp4")])
    code, _, resp = http("https://api.upload-post.com/api/upload", body, {"Authorization": f"Apikey {key}", "Content-Type": ctype}, "POST", 900)
    txt = resp.decode("utf-8", "replace")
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


def via_google(it, ch, video, refresh):
    tok = urllib.parse.urlencode({"client_id": os.environ["GOOGLE_OAUTH_CLIENT_ID"], "client_secret": os.environ["GOOGLE_OAUTH_CLIENT_SECRET"],
                                  "refresh_token": refresh, "grant_type": "refresh_token"}).encode()
    code, _, r = http("https://oauth2.googleapis.com/token", tok, {"Content-Type": "application/x-www-form-urlencoded"}, "POST", 60)
    if code != 200:
        raise RuntimeError(f"구글 로그인 갱신 실패 {code} — 채널을 다시 연결해 주세요")
    access = json.loads(r)["access_token"]
    check_channel_id(ch, access)
    if it.get("privacy", "public") != "public":
        check_before_private(it, ch, access)
    meta = {"snippet": {"title": shorts_title(it), "description": clean_description(it.get("description", "")), "tags": it.get("tags", []),
                        "categoryId": category(it), "defaultLanguage": it.get("lang", "ko"), "defaultAudioLanguage": it.get("lang", "ko")},
            "status": {"privacyStatus": it.get("privacy", "public"), "selfDeclaredMadeForKids": bool(it.get("made_for_kids")), "containsSyntheticMedia": True}}
    code, h, r = http("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
                      json.dumps(meta).encode(), {"Authorization": f"Bearer {access}", "Content-Type": "application/json; charset=UTF-8",
                                                  "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(len(video))}, "POST", 60)
    loc = h.get("Location") or h.get("location")
    if code != 200 or not loc:
        raise RuntimeError(f"유튜브 업로드 시작 실패 {code}: {r.decode('utf-8', 'replace')[:300]}")
    code, _, r = http(loc, video, {"Content-Type": "video/mp4"}, "PUT", 900)
    if code not in (200, 201):
        raise RuntimeError(f"유튜브 업로드 실패 {code}: {r.decode('utf-8', 'replace')[:300]}")
    v = json.loads(r)
    return {"method": "google", "youtube_id": v["id"], "yt_privacy": v.get("status", {}).get("privacyStatus", ""), "locked_private": it.get("privacy", "public") == "public" and v.get("status", {}).get("privacyStatus") != "public"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--id", required=True)
    ap.add_argument("--channel", required=True)
    ap.add_argument("--privacy", default="public", choices=["public", "unlisted", "private"], help="private: 비공개로 올려 두고 나중에 유튜브 앱에서 공개")
    ap.add_argument("--kids", default="", choices=["", "yes", "no"], help="yes: 아동용, no: 아동용 아님. 비우면 아동용 아님(ask_kids 영상은 꼭 골라야 함)")
    a = ap.parse_args()
    q = json.loads(QUEUE.read_text(encoding="utf-8"))
    chs = {c["key"]: c for c in json.loads(CHANNELS.read_text(encoding="utf-8"))["channels"]}
    it = next((i for i in q["items"] if i["id"] == a.id), None)
    ch = chs.get(a.channel)
    if not it or not ch:
        sys.exit(f"대기열에 {a.id} 또는 채널 {a.channel}이 없어요")
    if it.get("status") == "uploaded":
        sys.exit(f"이미 올린 영상이에요 ({it.get('youtube_id')}) — 두 번 올리지 않아요")

    if it.get("ask_kids") and not a.kids:
        sys.exit("올리지 않았어요: 아동용인지 먼저 골라 주세요")
    it["made_for_kids"] = a.kids == "yes"
    it["attempted_at"] = now()
    it["privacy"] = a.privacy
    upkey = os.getenv("UPLOADPOST_API_KEY", "").strip()
    refresh = os.getenv("YT_REFRESH_" + re.sub(r"\W", "_", a.channel.upper()), "").strip()
    if a.privacy != "public" and not refresh:
        it.update({"status": "failed", "error": "비공개로 올리기는 구글 연결로만 돼요", "channel": a.channel})
    elif not upkey and not refresh:
        it.update({"status": "failed", "error": f"채널 '{ch['name']}' 연결 키가 아직 없어요", "channel": a.channel})
    elif ch.get("channel_id") and not refresh:  # 채널 ID를 확인할 수 없는 통로로는 올리지 않음
        it.update({"status": "failed", "error": f"채널 '{ch['name']}'은 구글 연결 뒤에만 올릴 수 있어요", "channel": a.channel})
    else:
        try:
            video = get_video(it)
            res = via_google(it, ch, video, refresh) if refresh else via_uploadpost(it, ch, video, upkey)
            it.update({"status": "uploaded", "channel": a.channel, "uploaded_at": now(), **res})
            it.pop("error", None)
            if res.get("youtube_id"):
                it["youtube_url"] = ("https://www.youtube.com/watch?v=" if it.get("kind") == "long" else "https://youtube.com/shorts/") + res["youtube_id"]
            if a.privacy == "public":  # 비공개로 올려 둔 영상은 다른 곳에도 퍼뜨리지 않음
                it.update(cross_post(it, ch, video, upkey))
        except Exception as e:  # 다운로드/네트워크 오류도 대기열에 기록; 키 값은 남기지 않음
            msg = str(e).replace(upkey or "\0", "***").replace(refresh or "\0", "***")
            it.update({"status": "failed", "error": msg[:300], "channel": a.channel})
    q["updated"] = now()
    QUEUE.write_text(json.dumps(q, ensure_ascii=False, indent=1), encoding="utf-8")
    print(("✅ 올림: " + it.get("youtube_url", it["id"])) if it["status"] == "uploaded" else ("⚠️ " + it.get("error", "")))
    if it["status"] != "uploaded":
        sys.exit(1)
    if a.privacy != "public" and it.get("yt_privacy") != a.privacy:
        sys.exit(f"⚠️ 비공개로 올렸는데 유튜브 응답이 '{it.get('yt_privacy')}'이에요. 여기서 멈춰 주세요")


if __name__ == "__main__":
    main()
