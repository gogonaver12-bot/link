#!/usr/bin/env python3
"""새 유튜브 채널을 관리판에 더한다. 목록 한 줄만 넣고, 채널 개설·로그인·허용은 민님이 직접 한다.

예) python tools/yt_upload/add_channel.py --key history --name "역사 체험" --format long --lang en
그다음: 영상은 <key>-media 가지에 폴더마다 video.mp4 + upload.txt(+thumb.png), 앱 '채널 관리'에서 '폰으로 연결'.
"""
import argparse
import json
import re
import sys
from pathlib import Path

CHANNELS = Path(__file__).resolve().parents[2] / "data" / "upload_channels.json"
TIMES = {"ko": {"tz": "Asia/Seoul", "slots": ["19:30", "21:00"]}, "ja": {"tz": "Asia/Tokyo", "slots": ["19:30", "21:00"]},
         "en": {"tz": "America/New_York", "slots": ["19:00", "21:00"]}}


def entry(key, name, fmt="shorts", lang="ko", branch="", category=""):
    if not re.fullmatch(r"[a-z][a-z0-9_]{1,20}", key):
        raise ValueError("key는 영문 소문자로 시작하고 소문자·숫자·_만 (2~21자)")
    if fmt not in ("shorts", "long"):
        raise ValueError("format은 shorts 또는 long")
    m = {"source": key, "branch": branch or f"{key.replace('_', '-')}-media", "lang": lang, **({"kind": "long"} if fmt == "long" else {})}
    return {"key": key, "name": name.strip(), "sources": [key], "media": [m], "uploadpost_user": key, "lang": lang,
            "publish": TIMES.get(lang, TIMES["en"]), **({"category": category} if category else {}), "cross_platforms": []}


def add(data, e):
    if any(c["key"] == e["key"] or e["key"] in (c.get("sources") or []) for c in data["channels"]):
        raise ValueError(f"'{e['key']}'는 이미 있어요")
    data["channels"].append(e)
    return data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--key", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--format", default="shorts")
    ap.add_argument("--lang", default="ko")
    ap.add_argument("--branch", default="")
    ap.add_argument("--category", default="", help="유튜브 분류 번호(예: 27 교육, 24 엔터테인먼트)")
    a = ap.parse_args()
    data = json.loads(CHANNELS.read_text(encoding="utf-8"))
    try:
        add(data, entry(a.key, a.name, a.format, a.lang, a.branch, a.category))
    except ValueError as e:
        sys.exit(str(e))
    CHANNELS.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"'{a.name}' 채널을 더했어요. 남은 일: 앱 채널 관리에서 폰으로 연결")


if __name__ == "__main__":
    main()
