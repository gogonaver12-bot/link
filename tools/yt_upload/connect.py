#!/usr/bin/env python3
"""폰만으로 유튜브 채널 연결 (PC 없이 google_login_<채널>.bat 대신).

앱이 Actions(yt-connect.yml)를 두 번 부른다:
  1) start  — 기존 자비스 구글 앱(GOOGLE_OAUTH_CLIENT_ID, 데스크톱 앱)으로 로그인 주소를 만든다.
  2) finish — 민님이 폰 브라우저에서 허용한 뒤 'localhost' 주소째 붙여넣은 코드를 refresh token 으로 바꾼다.
결과는 앱이 그때그때 만든 임시 공개키(pk)로 봉인(sealed box)해서 data/yt_connect.json 에 적는다.
열쇠(비밀키)는 그 폰에만 있으니 저장소에 올라가도 아무도 못 연다. 폰이 열어서 바로 GitHub Secrets
(YT_REFRESH_<채널>)에 넣고 지운다. 키 값은 로그·파일에 평문으로 남기지 않는다.
사용(Actions): STEP=start|finish CHANNEL=beatscience PK=<base64> REQ=<id> [CODE=<주소 또는 코드>] python tools/yt_upload/connect.py
"""
import base64
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "yt_connect.json"
REDIRECT = "http://localhost"
SCOPES = "https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly"


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def seal(pk_b64, obj):
    from nacl.public import PublicKey, SealedBox  # pip install pynacl (Actions에서만)
    pk = base64.b64decode(pk_b64)
    if len(pk) != 32:
        raise ValueError("공개키 길이가 맞지 않아요")
    return base64.b64encode(SealedBox(PublicKey(pk)).encrypt(json.dumps(obj).encode())).decode()


def code_from(text):
    """붙여넣은 'http://localhost/?code=...&scope=...' 주소나 코드만 받아도 코드를 꺼낸다."""
    t = (text or "").strip()
    m = re.search(r"[?&]code=([^&#\s]+)", t)
    c = urllib.parse.unquote(m.group(1)) if m else t
    return c if re.fullmatch(r"[\w\-/.~]{10,512}", c) else ""


def auth_url(client_id, req):
    q = {"client_id": client_id, "redirect_uri": REDIRECT, "response_type": "code", "scope": SCOPES,
         "access_type": "offline", "prompt": "consent select_account", "include_granted_scopes": "true", "state": req}
    return "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode(q)


def post(url, data, headers=None):
    req = urllib.request.Request(url, urllib.parse.urlencode(data).encode(), {"Content-Type": "application/x-www-form-urlencoded", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except ValueError:
            return e.code, {}


def channel_title(access):
    req = urllib.request.Request("https://www.googleapis.com/youtube/v3/channels?part=snippet&mine=true", headers={"Authorization": f"Bearer {access}"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            items = json.loads(r.read()).get("items", [])
            return (items[0]["snippet"]["title"], items[0]["id"]) if items else ("", "")
    except Exception:
        return "", ""


def wrong_channel(key, title, cid, root=ROOT):
    """고른 유튜브 채널이 이 자리에 맞는지. 맞으면 빈 글, 아니면 이유. 새 채널처럼 ID를 모르면 다른 자리와 겹치는지만 본다."""
    read = lambda n: json.loads((root / "data" / n).read_text(encoding="utf-8")) if (root / "data" / n).exists() else {}
    chs, st = read("upload_channels.json").get("channels", []), read("upload_channel_status.json")
    ids = {c["key"]: c.get("channel_id") or c.get("expect_id") or st.get(c["key"], {}).get("channel_id", "") for c in chs}
    name = {c["key"]: re.sub(r"\s*\(.*\)\s*$", "", c["name"]) for c in chs}
    if not cid:
        return "어느 유튜브 채널인지 확인하지 못해 저장하지 않았어요. 유튜브 채널이 있는 계정인지 보고 다시 해 주세요"
    if ids.get(key) and ids[key] != cid:
        return f"고른 채널이 '{title}'이에요. '{name.get(key, key)}' 채널이 아니라서 저장하지 않았어요"
    dup = next((k for k, v in ids.items() if v == cid and k != key), "")
    return f"고른 채널 '{title}'은 이미 '{name[dup]}' 자리에 쓰는 채널이라 저장하지 않았어요" if dup else ""


def run(step, channel, pk, req, code, cid, sec, exchange=post, title=channel_title, wrong=wrong_channel):
    rec = {"req": req, "channel": channel, "step": step, "at": now(), "ok": False}
    if not cid or not sec:
        rec["error"] = "자비스 구글 앱 키(GOOGLE_OAUTH_CLIENT_ID/SECRET)가 Secrets에 없어요"
        return rec
    if step == "start":
        rec.update(ok=True, sealed=seal(pk, {"url": auth_url(cid, req)}))
        return rec
    c = code_from(code)
    if not c:
        rec["error"] = "붙여넣은 주소에서 코드를 못 찾았어요. 'localhost' 로 시작하는 주소 전체를 복사해 주세요"
        return rec
    st, j = exchange("https://oauth2.googleapis.com/token", {"code": c, "client_id": cid, "client_secret": sec,
                                                               "redirect_uri": REDIRECT, "grant_type": "authorization_code"})
    if st != 200 or not j.get("refresh_token"):
        why = j.get("error_description") or j.get("error") or f"HTTP {st}"
        if j.get("error") == "invalid_grant":
            rec["error"] = "코드가 만료됐거나 이미 썼어요. 처음부터 다시 해 주세요"
        elif st == 200:
            rec["error"] = "구글이 오래 쓰는 키를 안 줬어요. 처음부터 다시 해서 '허용'을 눌러 주세요"
        else:
            rec["error"] = f"구글 연결 실패 ({str(why)[:120]})"
        return rec
    t, yid = title(j.get("access_token", "")) if j.get("access_token") else ("", "")
    bad = wrong(channel, t, yid)
    if bad:
        rec.update(error=bad, wrong_channel=True)
        return rec
    rec.update(ok=True, channel_title=t, channel_id=yid, sealed=seal(pk, {"refresh_token": j["refresh_token"], "channel_title": t, "channel_id": yid}))
    return rec


def main():
    step, ch, pk, req = (os.getenv(k, "").strip() for k in ("STEP", "CHANNEL", "PK", "REQ"))
    if step not in ("start", "finish") or not re.fullmatch(r"[a-z0-9_]{2,30}", ch) or not re.fullmatch(r"[A-Za-z0-9_-]{6,40}", req) \
            or not re.fullmatch(r"[A-Za-z0-9+/=]{40,60}", pk):
        sys.exit("입력값이 맞지 않아요")
    rec = run(step, ch, pk, req, os.getenv("CODE", ""), os.getenv("GOOGLE_OAUTH_CLIENT_ID", "").strip(), os.getenv("GOOGLE_OAUTH_CLIENT_SECRET", "").strip())
    OUT.write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
    print(("✅ " if rec["ok"] else "⚠️ ") + f"{step} {ch} — " + (rec.get("error") or ("연결됨: " + rec.get("channel_title", "") if step == "finish" else "로그인 주소 준비됨")))


if __name__ == "__main__":
    main()
