#!/usr/bin/env python3
"""여러 업로드가 동시에 돌아도 서로 결과를 덮지 않게, 최신 main의 대기열에 '이번 실행의 결과'만 합친다.

사용: python tools/yt_upload/save_queue.py --from /tmp/q_after.json [--item <id>]
  --item 이 있으면 그 영상 한 줄은 이번 실행 결과로 바꾸고, 나머지는 최신 main 값을 지킨다.
  새로 생긴 영상(새로고침으로 찾은 것)은 추가한다. 올림 > 실패 > 대기 순으로 더 진행된 상태를 지킨다.
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
QUEUE = ROOT / "data" / "upload_queue.json"
RANK = {"uploaded": 3, "failed": 2, "ready": 1}


def merge(latest, after, item=""):
    lat = {i["id"]: i for i in latest.get("items", [])}
    out = []
    for a in after.get("items", []):
        l = lat.pop(a["id"], None)
        # 확정 업로드는 뒤늦은 실패/대기 결과로 되돌리지 않는다.
        if l and l.get("status") == "uploaded" and a.get("status") != "uploaded":
            out.append({**a, **{k: l[k] for k in l if k not in ("video_url", "thumb_url", "path", "branch")}})
        elif a["id"] == item or l is None:
            out.append(a)
        elif RANK.get(l.get("status"), 0) > RANK.get(a.get("status"), 0) or (l.get("status") == "uploaded"):
            out.append({**a, **{k: l[k] for k in l if k not in ("video_url", "thumb_url", "path", "branch")}})
        else:
            out.append(a)
    out += list(lat.values())  # 최신 main에만 있는 줄도 버리지 않음
    for i in out:
        if i.get("status") == "uploaded":
            i.pop("error", None)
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
