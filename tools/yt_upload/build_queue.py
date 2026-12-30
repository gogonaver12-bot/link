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
SOURCES = {"blocksull": "blocksull-media", "dot": "dot-principle-media", "whatif": "beatscience-media", "body": "bodyscience-media", "kstory": "kstory-media"}
ALREADY = {"bs-ep01_admin": "Q_UgWQuFFS0"}  # 2026-12-22 Windsor로 블록sull에 올린 1화


def git(*a, check=True):
    return subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True, check=check).stdout


def fetch(branch):
    ref = f"refs/remotes/origin/{branch}"
    r = subprocess.run(["git", "-C", str(ROOT), "fetch", "-q", "--depth=1", "--filter=blob:limit=300k", "origin", f"+{branch}:{ref}"], capture_output=True, text=True)
    return ref if r.returncode == 0 else None


def show(ref, path):
    try:
        return git("show", f"{ref}:{path}")
    except subprocess.CalledProcessError:
        return None


def raw(branch, path):
    return f"https://raw.githubusercontent.com/{REPO}/{branch}/{path}"


META_LINES = ("태그:", "고정 댓글", "관련 동영상", "올릴 시간", "형식:", "아동용:")


def parse_upload_txt(txt):
    """upload.txt: 첫 줄 제목, 다음은 설명(# 해시태그 줄 포함). '태그:' 줄이 있으면 그걸 태그로,
    없으면 마지막 # 줄을 태그로. '고정 댓글·관련 동영상·올릴 시간' 같은 메모 줄은 설명에서 뺀다."""
    lines = txt.strip("\n").split("\n")
    title = lines[0].strip()
    body, tags = [], []
    for ln in lines[1:]:
        t = ln.strip()
        if t.startswith("태그:"):
            tags = [x.strip().lstrip("#") for x in t[3:].replace("，", ",").split(",") if x.strip()]
            continue
        if t.startswith(META_LINES):
            continue
        body.append(ln)
    desc = "\n".join(body).strip()
    if not tags:
        hl = [x for x in desc.split("\n") if x.strip().startswith("#")]
        if hl:
            tags = [w.lstrip("#") for w in hl[-1].split() if w.startswith("#")]
    return title, desc, tags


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


def items_dot(ref, branch, prefix="dp", source="dot"):
    """폴더마다 video.mp4 + upload.txt. 만약에(whatif)는 한국어판(upload.txt)과
    영어판(video_en.mp4 + upload_en.txt, 있을 때만)을 따로 만든다."""
    files = git("ls-tree", "-r", "--name-only", ref).split()
    for f in files:
        if not f.endswith("/video.mp4"):
            continue
        folder = f.rsplit("/", 1)[0]
        thumb = next((folder + "/" + n for n in ("thumb.png", "thumb.jpg") if folder + "/" + n in files), "")
        langs = [("ko", f, "upload.txt", "")]
        if source == "whatif" and folder + "/video_en.mp4" in files and folder + "/upload_en.txt" in files:
            langs.append(("en", folder + "/video_en.mp4", "upload_en.txt", "-en"))
        for lang, vid, txt, suf in langs:
            title, desc, tags = folder, "", []
            t = show(ref, folder + "/" + txt)
            extra = {}
            if t:
                title, desc, tags = parse_upload_txt(t)
                if re.search(r"^형식:\s*롱폼", t, re.M):
                    extra["kind"] = "long"          # 쇼츠가 아닌 긴 영상: 제목에 #shorts를 붙이지 않음
                if re.search(r"^아동용:\s*묻기", t, re.M):
                    extra["ask_kids"] = True        # 올릴 때 아동용인지 앱에서 고름
            parts = sorted(x for x in files if x.startswith(folder + "/full/part"))
            if parts:                               # 100MB 넘는 원본은 나눠 둔 조각을 이어 붙여 올림(video.mp4는 미리보기)
                extra["parts"] = [raw(branch, x) for x in parts]
                extra["full_sha256"] = (show(ref, folder + "/full/sha256") or "").split(" ")[0].strip()
            src = f"{source}_{lang}" if source == "whatif" else source
            iid = f"{prefix}-{folder}{suf}"
            m = re.match(r"i18n/([a-z]{2})/(.+)$", folder)   # 다국어판(dp-i18n): i18n/<lang>/<편>/
            if m:
                lang = m.group(1); src = f"{source}_{lang}"; iid = f"{prefix}-{lang}-{m.group(2)}"
            yield {"id": iid, "source": src, "lang": lang, "branch": branch, "path": vid,
                   "video_url": raw(branch, vid), "thumb_url": raw(branch, thumb) if thumb else "",
                   "title": title, "description": desc, "tags": tags, **extra}


def main():
    old = json.loads(QUEUE.read_text(encoding="utf-8")) if QUEUE.exists() else {"items": []}
    keep = {i["id"]: i for i in old.get("items", [])}
    out, seen = [], set()
    for src, branch in SOURCES.items():
        ref = fetch(branch)
        if not ref:
            print(f"⚠️ {branch} 브랜치를 못 받음 — 건너뜀")
            continue
        gen = items_blocksull(ref, branch) if src == "blocksull" else items_dot(ref, branch, {"dot": "dp", "whatif": "bsci", "body": "body", "kstory": "ks"}[src], src)
        for it in gen:
            seen.add(it["id"])
            prev = keep.get(it["id"], {})
            it["title"] = re.sub(r"\s+", " ", it["title"]).strip()[:100]
            it["tags"] = [str(t)[:30] for t in it["tags"]][:30]
            it.update({"made_for_kids": bool(prev.get("made_for_kids")) if prev.get("status") == "uploaded" else False, "privacy": prev.get("privacy", "public") if prev.get("status") == "uploaded" else "public",
                       "status": prev.get("status", "ready"), "added": prev.get("added") or datetime.now(timezone.utc).isoformat(timespec="seconds")})
            for k in ("youtube_id", "youtube_url", "channel", "method", "uploaded_at", "attempted_at", "error", "locked_private", "yt_privacy", "title_edit", "stats", "reupload", "cross"):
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
