#!/usr/bin/env python3
"""여러 업로드가 동시에 돌아도 서로 결과를 덮지 않게, 최신 main의 대기열에 '이번 실행의 결과'만 합친다.

사용: python tools/yt_upload/save_queue.py --from /tmp/q_after.json [--item <id>]
  --item 이 있으면 그 영상 한 줄은 이번 실행 결과로 바꾸고, 나머지는 최신 main 값을 지킨다.
  새 영상은 추가하고, 다른 영상의 최신 결과는 유지한다. 검증된 업로드는 실패로 되돌리지 않는다.
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
QUEUE = ROOT / "data" / "upload_queue.json"
# Catalog fields are refreshed only by a catalog build, not by an upload worker.
CATALOG = ("source", "lang", "branch", "path", "video_url", "thumb_url", "title", "description", "tags")


def normalized(row):
    row = dict(row)
    if row.get("status") == "uploaded":
        row.pop("error", None)
    return row


def merge_stats(row, candidate):
    # Never attach statistics for another video or overwrite a newer observation.
    stats = candidate.get("stats")
    current = row.get("stats") or {}
    if (row.get("status") == "uploaded" and row.get("youtube_id")
            and row["youtube_id"] == candidate.get("youtube_id")
            and isinstance(stats, dict) and stats.get("at")
            and stats["at"] >= current.get("at", "")):
        row["stats"] = stats
        if candidate.get("reupload"):
            row["reupload"] = True
        else:
            row.pop("reupload", None)
    return row


def merge(latest, after, item=""):
    lat = {i["id"]: normalized(i) for i in latest.get("items", [])}
    for a in after.get("items", []):
        l = lat.get(a["id"])
        if l is None:
            # Newly discovered items are allowed; no stale record exists.
            lat[a["id"]] = normalized(a)
            continue
        if a["id"] == item and l.get("status") != "uploaded" and a.get("status") in ("uploaded", "failed"):
            # Only the explicitly selected upload result may change a known status.
            # Preserve independent fields from latest, but clear old result fields.
            row = dict(l)
            for k in ("error", "youtube_id", "youtube_url", "uploaded_at", "method", "locked_private", "note", "cross", "stats", "reupload"):
                row.pop(k, None)
            row.update({k: a[k] for k in ("status", "error", "channel", "youtube_id", "youtube_url",
                                          "uploaded_at", "method", "locked_private", "note", "cross")
                        if k in a})
        else:
            row = dict(l)
            if not item and l.get("status") != "uploaded":
                row.update({k: a[k] for k in CATALOG if k in a})
        lat[a["id"]] = merge_stats(normalized(row), a)
    out = list(lat.values())
    out.sort(key=lambda i: (i.get("status") == "uploaded", i.get("source", ""), i["id"]))
    return {"updated": max(latest.get("updated", ""), after.get("updated", "")), "items": out}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="src", required=True)
    ap.add_argument("--item", default="")
    a = ap.parse_args()
    after = json.loads(Path(a.src).read_text(encoding="utf-8"))
    latest = json.loads(QUEUE.read_text(encoding="utf-8")) if QUEUE.exists() else {"items": []}
    QUEUE.write_text(json.dumps(merge(latest, after, a.item), ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
