#!/usr/bin/env python3
"""Offline, resumable visual rendering for the existing video-studio scenes.
No network, AI requests, GitHub Actions, or public upload.
"""
import argparse, ast, hashlib, json, re, shutil, subprocess, sys
from pathlib import Path

def check(root, ep):
    scenes=root/"scenes"; files=[scenes/f"{ep}.py",scenes/f"{ep}.json",root/"engine"/"kit.py",root/"engine"/"animator.py"]
    router=scenes/f"{ep}.py"
    if router.is_file():
        for node in ast.parse(router.read_text(encoding="utf-8")).body:
            if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="OWN" for t in node.targets):
                owners=ast.literal_eval(node.value)
                files.extend(scenes/f"{ep}_{o}.py" for o in sorted(set(owners.values())))
    missing=[str(p.relative_to(root)) for p in files if not p.is_file()]
    total=None
    if (scenes/f"{ep}.json").is_file():
        tl=json.loads((scenes/f"{ep}.json").read_text(encoding="utf-8"))
        shots=tl["shots"]
        if not shots or shots[0][0]!=0 or any(a>=b for a,b in shots) or any(shots[i][1]!=shots[i+1][0] for i in range(len(shots)-1)):
            raise ValueError("장면 프레임 범위가 이어지지 않습니다")
        total=shots[-1][1]
    return missing,total

def fingerprint(root,ep):
    h=hashlib.sha256()
    files=sorted([*root.glob("engine/**/*.py"),*root.glob(f"scenes/{ep}*.py"),root/"scenes"/f"{ep}.json"])
    for p in files: h.update(str(p.relative_to(root)).encode());h.update(p.read_bytes())
    return h.hexdigest()

def valid_png(p):
    try:
        with p.open("rb") as f:
            if f.read(8)!=b"\x89PNG\r\n\x1a\n": return False
            f.seek(-8,2);return f.read(8)==b"IEND\xaeB\x60\x82"
    except OSError: return False

def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root",type=Path,default=Path.cwd())
    ap.add_argument("--ep",default="bs21")
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--width",type=int,default=540);ap.add_argument("--height",type=int,default=960);ap.add_argument("--samples",type=int,default=24)
    ap.add_argument("--frames",help="preview frame IDs separated with commas, default all frames")
    ap.add_argument("--blender",default="blender")
    ap.add_argument("--no-denoise",action="store_true",help="preview/test only; use default for quality render")
    ap.add_argument("--render",action="store_true")
    ap.add_argument("--join",action="store_true",help="join complete frames into silent clean.mp4 (not final audio edit)")
    a=ap.parse_args(argv)
    if not re.fullmatch(r"[a-zA-Z0-9_-]+",a.ep) or min(a.width,a.height,a.samples)<1:ap.error("잘못된 렌더 설정")
    root=a.root.resolve();out=a.out.resolve();missing,total=check(root,a.ep)
    if out==root or out in root.parents: ap.error("출력 폴더는 별도로 지정하세요")
    if missing or total is None:
        print(json.dumps({"episode":a.ep,"status":"source_missing","missing":missing,"frame_count":total,"rendered":False},ensure_ascii=False,indent=2))
        return 2 if a.render or a.join else 0
    frames=list(range(total)) if not a.frames else sorted(set(int(i) for i in a.frames.split(",")))
    if not frames or min(frames)<0 or max(frames)>=total:ap.error("프레임 범위 오류")
    config={"ep":a.ep,"width":a.width,"height":a.height,"samples":a.samples,"denoise":not a.no_denoise,"source_sha256":fingerprint(root,a.ep)}
    manifest=out/"render_manifest.json";folder=out/"frames"
    if manifest.exists() and json.loads(manifest.read_text(encoding="utf-8"))!=config:ap.error("소스 또는 해상도가 달라졌습니다. 새 출력 폴더를 사용하세요")
    if not manifest.exists() and folder.exists() and any(folder.iterdir()):ap.error("기존 프레임의 소스를 확인할 수 없습니다. 새 출력 폴더를 사용하세요")
    todo=[i for i in frames if not valid_png(folder/f"{i:05d}.png")]
    print(json.dumps({"episode":a.ep,"status":"ready","total":total,"requested":len(frames),"missing_frames":len(todo),"rendered":len(frames)-len(todo),"mode":"local only"},ensure_ascii=False,indent=2),flush=True)
    if a.render:
        if not shutil.which(a.blender):ap.error("Blender 실행 파일 없음")
        folder.mkdir(parents=True,exist_ok=True);manifest.write_text(json.dumps(config,indent=2),encoding="utf-8")
        if todo:
            job=out/"render_job.json";job.write_text(json.dumps({**config,"root":str(root),"out":str(folder),"frames":todo}),encoding="utf-8")
            subprocess.run([a.blender,"-b","--factory-startup","--python-exit-code","1","-P",str(Path(__file__).with_name("offline_blender.py")),"--",str(job)],check=True)
            if any(not valid_png(folder/f"{i:05d}.png") for i in todo):raise RuntimeError("일부 프레임이 누락됐습니다. 재실행하면 이어서 처리합니다")
    if a.join:
        if not manifest.is_file() or any(not valid_png(folder/f"{i:05d}.png") for i in range(total)):ap.error("전체 프레임이 필요합니다. 빈 영상으로 만들지 않아요")
        tl=json.loads((root/"scenes"/f"{a.ep}.json").read_text(encoding="utf-8"));fps=tl["fps"]
        if not shutil.which("ffmpeg"):ap.error("ffmpeg 없음")
        final=out/"clean.mp4";tmp=out/"clean.tmp.mp4"
        if final.exists():ap.error("기존 clean.mp4를 보존합니다")
        subprocess.run(["ffmpeg","-v","error","-y","-framerate",str(fps),"-start_number","0","-i",str(folder/"%05d.png"),"-frames:v",str(total),"-an","-c:v","libx264","-crf","12","-pix_fmt","yuv420p",str(tmp)],check=True)
        tmp.rename(final)
    return 0
if __name__=="__main__":raise SystemExit(main())
