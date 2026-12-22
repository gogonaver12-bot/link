#!/usr/bin/env python3
"""영상 보관 브랜치(blocksull-media, dot-principle-media)를 훑어 data/upload_queue.json(올리기 대기열)을 만든다.

이미 있는 항목의 상태(올림·실패·제목 수정)는 그대로 둔다. 키는 쓰지 않는다.
사용: python tools/yt_upload/build_queue.py   (저장소 루트에서, git 필요)
"""
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
QUEUE = ROOT / "data" / "upload_queue.json"
REPO = "gogonaver12-bot/link"
SOURCES = {"blocksull": "blocksull-media", "dot": "dot-principle-media"}
ALREADY = {"bs-ep01_admin": "Q_UgWQuFFS0"}  # 2026-12-22 Windsor로 블록sull에 올린 1화


def git(*a, check=True):
    return subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True, check=check).stdout


def fetch(branch):
    ref = f"refs/remotes/origin/{branch}"
    r = subprocess.run(["git", "-C", str(ROOT), "fetch", "-q", "--depth=1", "origin", f"+{branch}:{ref}"], capture_output=True, text=True)
    return ref if r.returncode == 0 else None


def show(ref, path):
    try:
        return git("show", f"{ref}:{path}")
    except subprocess.CalledProcessError:
        return None


def raw(branch, path):
    return f"https://raw.githubusercontent.com/{REPO}/{branch}/{path}"


def parse_upload_txt(txt):
    """도트 원리 upload.txt: 첫 줄 제목, 빈 줄 뒤 설명, 마지막 # 줄은 태그."""
    lines = txt.strip("\n").split("\n")
    title = lines[0].strip()
    body = "\n".join(lines[1:]).strip()
    tags = []
    last = body.split("\n")[-1] if body else ""
    if last.strip().startswith("#"):
        tags = [t.lstrip("#") for t in last.split() if t.startswith("#")]
    return title, body, tags


def items_blocksull(ref, branch):
    files = git("ls-tree", "-r", "--name-only", ref).split()
    for f in files:
        if not f.endswith(".mp4"):
            continue
        stem = f[:-4]
        meta = {}
        j = show(ref, stem + ".json")
        if j:
            try:
                meta = json.loads(j)
            except ValueError:
                meta = {}
        thumb = stem + ".jpg" if (stem + ".jpg") in files else ""
        name = Path(stem).name
        yield {"id": f"bs-{name}", "source": "blocksull", "branch": branch, "path": f,
               "video_url": raw(branch, f), "thumb_url": raw(branch, thumb) if thumb else "",
               "title": meta.get("title") or name, "description": meta.get("description", ""),
               "tags": meta.get("tags", [])}


def items_dot(ref, branch):
    files = git("ls-tree", "-r", "--name-only", ref).split()
    for f in files:
        if not f.endswith("/video.mp4"):
            continue
        folder = f.rsplit("/", 1)[0]
        title, desc, tags = folder, "", []
        t = show(ref, folder + "/upload.txt")
        if t:
            title, desc, tags = parse_upload_txt(t)
        thumb = next((folder + "/" + n for n in ("thumb.png", "thumb.jpg") if folder + "/" + n in files), "")
        yield {"id": f"dp-{folder}", "source": "dot", "branch": branch, "path": f,
               "video_url": raw(branch, f), "thumb_url": raw(branch, thumb) if thumb else "",
               "title": title, "description": desc, "tags": tags}


def main():
    old = json.loads(QUEUE.read_text(encoding="utf-8")) if QUEUE.exists() else {"items": []}
    keep = {i["id"]: i for i in old.get("items", [])}
    out, seen = [], set()
    for src, branch in SOURCES.items():
        ref = fetch(branch)
        if not ref:
            print(f"⚠️ {branch} 브랜치를 못 받음 — 건너뜀")
            continue
        gen = items_blocksull(ref, branch) if src == "blocksull" else items_dot(ref, branch)
        for it in gen:
            seen.add(it["id"])
            prev = keep.get(it["id"], {})
            it["title"] = re.sub(r"\s+", " ", it["title"]).strip()[:100]
            it["tags"] = [str(t)[:30] for t in it["tags"]][:30]
            it.update({"made_for_kids": False, "privacy": "public",
                       "status": prev.get("status", "ready"), "added": prev.get("added") or datetime.now(timezone.utc).isoformat(timespec="seconds")})
            for k in ("youtube_id", "youtube_url", "channel", "method", "uploaded_at", "error", "locked_private", "title_edit"):
                if prev.get(k):
                    it[k] = prev[k]
            if it["id"] in ALREADY and it["status"] == "ready":
                it.update({"status": "uploaded", "youtube_id": ALREADY[it["id"]], "channel": "blocksull", "method": "windsor", "title": "1화 신입 관리자"})
            out.append(it)
    for i in old.get("items", []):  # 브랜치에서 사라졌어도 올린 기록은 남김
        if i["id"] not in seen and i.get("status") == "uploaded":
            out.append(i)
    out.sort(key=lambda i: (i["status"] == "uploaded", i["source"], i["id"]))
    QUEUE.write_text(json.dumps({"updated": datetime.now(timezone.utc).isoformat(timespec="seconds"), "items": out},
                                ensure_ascii=False, indent=1), encoding="utf-8")
    ready = sum(1 for i in out if i["status"] == "ready")
    print(f"📋 대기열 {len(out)}편 (올릴 차례 {ready}편)")


if __name__ == "__main__":
    main()
