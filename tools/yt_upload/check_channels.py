#!/usr/bin/env python3
"""채널마다 연결 키(YT_REFRESH_<채널>)가 있고 실제로 그 유튜브 채널에 들어가지는지 읽기만 해서 확인한다.

결과: data/upload_channel_status.json  {채널키: {connected, channel_title, channel_id, checked_at, error}}
올리기·바꾸기는 하지 않는다(channels.list mine=true 읽기 한 번). 키 값은 어디에도 쓰지 않는다.
"""
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "upload_channel_status.json"
CHANNELS = ROOT / "data" / "upload_channels.json"


def http(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": "link-yt-check/1.0", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except Exception:
        return 0, b""


def check(key):
    ref = os.getenv("YT_REFRESH_" + re.sub(r"\W", "_", key.upper()), "").strip()
    if not ref:
        return {"connected": False, "error": "연결 키가 아직 없어요"}
    body = urllib.parse.urlencode({"client_id": os.getenv("GOOGLE_OAUTH_CLIENT_ID", ""), "client_secret": os.getenv("GOOGLE_OAUTH_CLIENT_SECRET", ""),
                                   "refresh_token": ref, "grant_type": "refresh_token"}).encode()
    code, r = http("https://oauth2.googleapis.com/token", body, {"Content-Type": "application/x-www-form-urlencoded"})
    if code != 200:
        return {"connected": False, "error": f"구글 로그인 갱신 실패({code}) — 연결 파일을 다시 실행해 주세요"}
    tok = json.loads(r)["access_token"]
    code, r = http("https://www.googleapis.com/youtube/v3/channels?part=snippet&mine=true", headers={"Authorization": f"Bearer {tok}"})
    if code != 200:
        return {"connected": False, "error": f"채널 읽기 실패({code})"}
    items = json.loads(r).get("items", [])
    if not items:
        return {"connected": False, "error": "이 구글 계정에 유튜브 채널이 없어요"}
    sn = items[0]["snippet"]
    code, r = http("https://oauth2.googleapis.com/tokeninfo?access_token=" + urllib.parse.quote(tok))
    scopes = json.loads(r).get("scope", "") if code == 200 else ""
    can_upload = "youtube.upload" in scopes or "auth/youtube " in scopes + " "
    return {"connected": True, "can_upload": can_upload, "channel_title": sn.get("title", ""), "channel_id": items[0]["id"], "handle": sn.get("customUrl", "")}


def main():
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    out = {}
    for c in json.loads(CHANNELS.read_text(encoding="utf-8"))["channels"]:
        if c.get("pending") and not os.getenv("YT_REFRESH_" + re.sub(r"\W", "_", c["key"].upper()), "").strip():
            continue  # 아직 연결 전인 채널은 조용히 건너뜀(키가 생기면 그때부터 확인)
        st = check(c["key"])
        if st.get("connected") and (c.get("channel_id") or c.get("expect_id")) and st.get("channel_id") != (c.get("channel_id") or c["expect_id"]):
            st = {"connected": False, "error": f"다른 유튜브 채널({st.get('channel_title', '')})에 연결됐어요 — 연결 파일을 다시 실행해 맞는 채널을 골라 주세요"}
        dup = next((k for k, v in out.items() if v.get("connected") and v.get("channel_id") == st.get("channel_id")), "") if st.get("connected") else ""
        if dup:
            st = {"connected": False, "error": f"'{st.get('channel_title', '')}' 채널은 이미 다른 자리({dup})에 연결돼 있어요 — 맞는 채널로 다시 연결해 주세요"}
        out[c["key"]] = {**st, "checked_at": now}
        print(c["key"], ("✅ " + out[c["key"]].get("channel_title", "") + (" · 올리기 권한 있음" if out[c["key"]].get("can_upload") else " · 올리기 권한 없음")) if out[c["key"]]["connected"] else "⚠️ " + out[c["key"]]["error"])
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
