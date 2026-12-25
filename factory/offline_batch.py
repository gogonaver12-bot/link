#!/usr/bin/env python3
"""Continue the existing body-science factory without AI or network calls.

Plan is read-only. --run renders only pre-reviewed, not-yet-queued episodes with
all cached voices and the existing renderer/QA. Nothing is uploaded or pushed.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ID = re.compile(r"^[a-zA-Z0-9_-]+$")


def read_json(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def ready_voice(work: Path, ep: dict) -> bool:
    folder = work / "voice" / ep["id"]
    names = [f"{i:02d}" for i in range(len(ep["lines"]))] + ["share", "ask"]
    return all((folder / f"{name}.mp3").is_file() and (folder / f"{name}.mp3").stat().st_size > 1000 for name in names)


def produced(dest: Path, eid: str) -> bool:
    folder = dest / eid
    try:
        # Local results are reusable only if the QA proof and metadata still exist.
        qa = read_json(folder / "offline_qa.json")
        return bool(qa.get("qa_all") is True and qa.get("pass_all") is True and (folder / "video.mp4").stat().st_size > 10000 and (folder/"upload.txt").stat().st_size and (folder/"upload_settings.json").stat().st_size)
    except (OSError, ValueError):
        return False


def inspect(work: Path, queue: Path, dest: Path):
    data = read_json(queue)
    if not isinstance(data.get("items"), list):
        raise ValueError("대기열 JSON에 items 목록이 없습니다")
    # Any queue state (including upload failure) means the original video was
    # already produced. Rendering it again won't repair an upload error.
    existing = {x.get("id") for x in data["items"] if isinstance(x, dict)}
    episodes = read_json(work / "scripts.json")["episodes"]
    rows = []
    for e in episodes:
        eid = e["id"]
        if not ID.fullmatch(eid):
            raise ValueError(f"잘못된 편 ID: {eid!r}")
        if f"body-{eid}" in existing or eid in existing:
            state = "already_queued"
        elif produced(dest, eid):
            state = "local_complete"
        elif (dest/eid).exists():
            # Preserve partial/user work; don't auto-delete or replace it.
            state = "existing_output_review"
        elif e.get("fact_ok") is not True:
            state = "fact_review_required"
        elif not (work/"episodes"/f"{eid}.py").is_file():
            state = "renderer_source_missing"
        elif not ready_voice(work, e):
            state = "cached_voice_missing"
        else:
            state = "ready"
        rows.append({"id": eid, "status": state})
    return rows


def pack(work: Path, dest: Path, growth: Path, eid: str):
    # Renderer and metadata tool work with fixed relative dirs; the original
    # directory stays untouched except its standard out folder. Stage the
    # tools, source, fonts and voice files in a fresh workspace instead.
    dest.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="jarvis-offline-", dir=dest) as td:
        temp = Path(td)
        scratch = temp/"factory"; scratch.mkdir()
        for name in ("bs_core.py", "make_meta.py", "scripts.json"):
            shutil.copy2(work/name, scratch/name)
        for name in ("episodes", "fonts", "channel"):
            shutil.copytree(work/name, scratch/name)
        # Only copy the requested episode's voice.
        (scratch/"voice").mkdir()
        shutil.copytree(work/"voice"/eid, scratch/"voice"/eid)
        out = scratch/"out"/eid;out.mkdir(parents=True)
        video = out/"video.mp4"
        # Force a local-only execution environment: no provider credentials.
        env = {k:v for k,v in os.environ.items() if k in {"PATH","HOME","USERPROFILE","SYSTEMROOT","WINDIR","TEMP","TMP","TMPDIR","LANG","LC_ALL","PYTHONPATH","OMP_NUM_THREADS"}}
        env["BS_VOICE"] = str(scratch/"voice")
        subprocess.run([sys.executable,str(scratch/"bs_core.py"),eid,str(video)],cwd=scratch,env=env,check=True,timeout=3600)
        if not video.is_file() or video.stat().st_size<=10000:
            raise RuntimeError("렌더 파일 생성 실패")
        r=subprocess.run([sys.executable,str(growth/"check_growth.py"),str(video),"--channel","bodyscience"],cwd=scratch,env=env,check=True,capture_output=True,text=True,timeout=300)
        a,b=r.stdout.find("{"),r.stdout.rfind("}")
        if a<0 or b<a:
            raise RuntimeError("검수 JSON 없음")
        qa=json.loads(r.stdout[a:b+1])
        if qa.get("qa_all") is not True or qa.get("pass_all") is not True:
            raise RuntimeError("기존 품질 검수를 통과하지 못했습니다")
        subprocess.run([sys.executable,str(scratch/"make_meta.py")],cwd=scratch,env=env,check=True,timeout=120,capture_output=True)
        # Existing metadata remains authoritative. No free-form AI generation.
        final=temp/eid;final.mkdir()
        for name in ("video.mp4","upload.txt","upload_settings.json"):
            src=out/name
            if not src.is_file() or not src.stat().st_size:
                raise RuntimeError(f"결과 파일 누락: {name}")
            shutil.copy2(src,final/name)
        (final/"offline_qa.json").write_text(json.dumps(qa,ensure_ascii=False,indent=2),encoding="utf-8")
        if (dest/eid).exists():
            raise FileExistsError("같은 편의 결과가 이미 있음: 덮어쓰지 않음")
        final.rename(dest/eid)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workdir",type=Path,default=Path(__file__).resolve().parent)
    parser.add_argument("--queue",type=Path,required=True,help="최근 data/upload_queue.json 사본 (이미 제작된 편 중복 방지)")
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--growth-dir",type=Path,help="기존 growth/check_growth.py가 있는 폴더")
    parser.add_argument("--run",action="store_true",help="기본은 계획만 출력; 실제 렌더 시작")
    parser.add_argument("--limit",type=int,default=1,help="1회 처리 최대 편 수")
    args=parser.parse_args(argv)
    if args.limit<1 or args.limit>20:
        parser.error("--limit은 1~20")
    work,queue,dest = args.workdir.resolve(), args.queue.resolve(), args.output.resolve()
    if dest == work or dest in work.parents:
        parser.error("출력 폴더는 소스 폴더나 상위 폴더와 같을 수 없습니다")
    rows=inspect(work,queue,dest)
    if args.run and any(row["status"]=="ready" for row in rows):
        growth=args.growth_dir.resolve() if args.growth_dir else None
        if not growth or not (growth/"check_growth.py").is_file():
            parser.error("렌더 실행에는 기존 --growth-dir이 필요합니다")
        for name in ("bs_core.py","make_meta.py"):
            if not (work/name).is_file(): parser.error(f"기존 {name} 없음")
        if not shutil.which("ffmpeg"):
            parser.error("ffmpeg 없음")
        for row in [r for r in rows if r["status"]=="ready"][:args.limit]:
            try:
                pack(work,dest,growth,row["id"])
                row["status"]="local_complete"
            except Exception as ex:
                row["status"]="render_or_qa_failed";row["error"]=str(ex)[:500]
    counts={}
    for row in rows: counts[row["status"]]=counts.get(row["status"],0)+1
    print(json.dumps({"mode":"run" if args.run else "plan","counts":counts,"episodes":rows,"upload":False},ensure_ascii=False,indent=2))
    return 1 if any(r["status"]=="render_or_qa_failed" for r in rows) else 0


if __name__=="__main__":
    raise SystemExit(main())
