"""AI 실사 드라마 보관함: 드라마 전용 계정(YOUTUBE_STORY_REFRESH_TOKEN) 연결 전에는 메인 채널에 올리지 않고
완성 영상을 GitHub 릴리스 'story-backlog'에 보관 → 계정이 연결되면 매일 실행 때 오래된 순서로 그 계정에 자동 업로드.
(저장소에 큰 영상 파일을 쌓지 않음 · 앱 '영상확인' 미리보기는 그대로)
"""
import json
import os
import shutil
import subprocess
import sys

import requests

from . import store

TAG = "story-backlog"
API = "https://api.github.com"


def _gh():
    tok, repo = os.getenv("GITHUB_TOKEN") or os.getenv("GH_TOKEN"), os.getenv("GITHUB_REPOSITORY")
    if not (tok and repo):
        return None
    return repo, {"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}


def _release(repo, h):
    r = requests.get(f"{API}/repos/{repo}/releases/tags/{TAG}", headers=h, timeout=30)
    if r.status_code == 404:
        r = requests.post(f"{API}/repos/{repo}/releases", headers=h, timeout=30,
                          json={"tag_name": TAG, "name": "AI 실사 드라마 보관함", "prerelease": True,
                                "body": "드라마 전용 계정 연결 전까지 보관하는 완성 영상 (연결되면 자동 업로드 후 삭제)"})
    r.raise_for_status()
    return r.json()


def items():
    return store.load_json("story_backlog.json", [])


def hold(mp4, meta):
    """완성 영상을 보관함에 넣음. 반환: 안내 한 줄."""
    q = [x for x in items() if x["file"] != mp4.name]
    entry = {"file": mp4.name, "title": meta.get("title", ""), "date": store.today(), "meta": meta}
    g = _gh()
    if g:
        repo, h = g
        try:
            rel = _release(repo, h)
            for a in rel.get("assets", []):  # 같은 이름이 있으면 교체
                if a["name"] == mp4.name:
                    requests.delete(f"{API}/repos/{repo}/releases/assets/{a['id']}", headers=h, timeout=30)
            up = rel["upload_url"].split("{")[0]
            with open(mp4, "rb") as f:
                r = requests.post(up, params={"name": mp4.name}, data=f, timeout=600,
                                  headers={**h, "Content-Type": "video/mp4"})
            r.raise_for_status()
            entry["asset_id"] = r.json()["id"]
        except Exception as e:
            return f"⚠️ 보관함 저장 실패({str(e)[:80]}) — 앱 미리보기만 남음"
    store.save_json("story_backlog.json", q + [entry])
    return (f"📦 드라마 계정 연결 전 → 메인 채널에 안 올리고 보관함에 저장 ({len(q) + 1}편 대기) · "
            "PC에서 google_login_story.bat 로 다른 계정을 연결하면 자동 업로드")


def flush(limit=3):
    """드라마 계정이 연결돼 있으면 보관함 영상을 오래된 순서로 그 계정에 업로드. 반환: 로그 줄 목록."""
    q = items()
    if not q or not os.getenv("YOUTUBE_STORY_REFRESH_TOKEN"):
        return []
    g, out, left = _gh(), [], []
    sf = store.ROOT / "shorts_factory"
    for x in q:
        if len(out) >= limit or not g or not x.get("asset_id"):
            left.append(x)
            continue
        repo, h = g
        mp4 = sf / "out" / x["file"]
        try:
            mp4.parent.mkdir(parents=True, exist_ok=True)
            with requests.get(f"{API}/repos/{repo}/releases/assets/{x['asset_id']}", stream=True, timeout=600,
                              headers={**h, "Accept": "application/octet-stream"}) as r:
                r.raise_for_status()
                with open(mp4, "wb") as f:
                    shutil.copyfileobj(r.raw, f)
            mp4.with_suffix(".json").write_text(json.dumps(x["meta"], ensure_ascii=False, indent=2), encoding="utf-8")
            pub = store.cfg().get("story", {}).get("privacy", "public") != "public"
            res = subprocess.run([sys.executable, str(sf / "upload.py"), str(mp4)] + (["--private"] if pub else []),
                                 capture_output=True, text=True, cwd=sf, timeout=900).stdout
        except Exception as e:
            out.append(f"⚠️ 보관함 업로드 실패 {x['file']}: {str(e)[:80]}")
            left.append(x)
            continue
        if "youtube.com/shorts/" in res:
            requests.delete(f"{API}/repos/{repo}/releases/assets/{x['asset_id']}", headers=h, timeout=30)
            out.append(f"✅ 보관함 → 드라마 계정 업로드: {x['title']} {res.strip().splitlines()[-1][-60:]}")
        else:
            left.append(x)
            out.append(f"⚠️ 보관함 업로드 보류 {x['file']}: {res.strip()[-120:]}")
            if "한도" in res:
                left += [y for y in q[q.index(x) + 1:] if y not in left]
                break
    store.save_json("story_backlog.json", left)
    return out
