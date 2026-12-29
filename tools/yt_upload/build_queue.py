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
SOURCES = {"blocksull": "blocksull-media", "dot": "dot-principle-media", "whatif": "beatscience-media", "body": "bodyscience-media"}
CHANNELS = ROOT / "data" / "upload_channels.json"
PREFIX = {"dot": "dp", "whatif": "bsci", "body": "body"}
RELEASE = f"https://github.com/{REPO}/releases/download/"   # 100MB 넘는 긴 영상은 릴리스에 두고 폴더에 video_url.txt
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


META_LINES = ("태그:", "고정 댓글", "관련 동영상", "올릴 시간")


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


MAKERS = {"codex": "챗GPT(코덱스)", "chatgpt": "챗GPT", "gemini": "제미나이", "muse": "뮤즈"}


def made_by(txt):
    """Claude가 한도로 멈춘 사이 다른 AI가 만든 편(video-kit의 handoff.json). Claude가 본 뒤엔 reviewed_by가 적혀 표시가 사라진다."""
    try:
        d = json.loads(txt or "{}")
    except ValueError:
        return {}
    if not isinstance(d, dict) or not isinstance(d.get("made_by"), str):
        return {}
    return {"made_by": MAKERS[d["made_by"]]} if d["made_by"] in MAKERS and not d.get("reviewed_by") else {}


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
        big = f.endswith("/video_url.txt")
        if not f.endswith("/video.mp4") and not big:
            continue
        folder = f.rsplit("/", 1)[0]
        thumb = next((folder + "/" + n for n in ("thumb.png", "thumb.jpg") if folder + "/" + n in files), "")
        langs = [("ko", f, "upload.txt", "")]
        if source == "whatif" and folder + "/video_en.mp4" in files and folder + "/upload_en.txt" in files:
            langs.append(("en", folder + "/video_en.mp4", "upload_en.txt", "-en"))
        for lang, vid, txt, suf in langs:
            title, desc, tags = folder, "", []
            t = show(ref, folder + "/" + txt)
            if t:
                title, desc, tags = parse_upload_txt(t)
            src = f"{source}_{lang}" if source == "whatif" else source
            iid = f"{prefix}-{folder}{suf}"
            m = re.match(r"i18n/([a-z]{2})/(.+)$", folder)   # 다국어판(dp-i18n): i18n/<lang>/<편>/
            if m:
                lang = m.group(1); src = f"{source}_{lang}"; iid = f"{prefix}-{lang}-{m.group(2)}"
            url = raw(branch, vid)
            if big:
                url = (show(ref, f) or "").strip()
                if not url.startswith(RELEASE) or re.search(r"\s|\.\.", url):
                    continue
            yield {**made_by(show(ref, folder + "/handoff.json") if folder + "/handoff.json" in files else None),
                   "id": iid, "source": src, "lang": lang, "branch": branch, "path": vid,
                   "video_url": url, "thumb_url": raw(branch, thumb) if thumb else "",
                   "title": title, "description": desc, "tags": tags}


def media(channels):
    """채널 목록(upload_channels.json)에 적힌 media까지 합친 [(소재, 가지, id 앞글자, 설정)].
    새 채널은 목록에 media만 적으면 된다: {"source": "history", "branch": "history-media", "kind": "long"}"""
    out = [(s, b, PREFIX.get(s, "bs"), {}) for s, b in SOURCES.items()]
    for c in channels:
        for m in c.get("media", []):
            if re.fullmatch(r"[a-z0-9_]+", m.get("source", "")) and re.fullmatch(r"[A-Za-z0-9._/-]+", m.get("branch", "")):
                out.append((m["source"], m["branch"], m["source"], {k: m[k] for k in ("kind", "lang") if m.get(k)}))
    return out


def main():
    old = json.loads(QUEUE.read_text(encoding="utf-8")) if QUEUE.exists() else {"items": []}
    keep = {i["id"]: i for i in old.get("items", [])}
    out, seen = [], set()
    channels = json.loads(CHANNELS.read_text(encoding="utf-8"))["channels"] if CHANNELS.exists() else []
    for src, branch, prefix, extra in media(channels):
        ref = fetch(branch)
        if not ref:
            print(f"⚠️ {branch} 브랜치를 못 받음 — 건너뜀")
            continue
        gen = items_blocksull(ref, branch) if src == "blocksull" else items_dot(ref, branch, prefix, src)
        for it in gen:
            it.update(extra)
            seen.add(it["id"])
            prev = keep.get(it["id"], {})
            it["title"] = re.sub(r"\s+", " ", it["title"]).strip()[:100]
            it["tags"] = [str(t)[:30] for t in it["tags"]][:30]
            it.update({"made_for_kids": False, "privacy": "public",
                       "status": prev.get("status", "ready"), "added": prev.get("added") or datetime.now(timezone.utc).isoformat(timespec="seconds")})
            for k in ("youtube_id", "youtube_url", "channel", "method", "uploaded_at", "attempted_at", "error", "locked_private", "title_edit", "stats", "reupload", "cross", "publish_at", "thumb_set", "first_sent_at", "sent_title", "kind"):
                if prev.get(k):
                    it[k] = prev[k]
            if it["id"] in ALREADY:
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
