#!/usr/bin/env python3
"""장면 묶음(4.5~5초) + 0.8초 밀어 넘기기로 한 편을 만든다 (애니메이터 규칙, 민님 "화면전환이 너무빨라").
  python factory/group_make.py episodes/X.json
장면 JSON에 "groups": [{"ids": ["s01","s03"], "base": "s03"}, ...] 이 있어야 한다.
- 묶음마다 base 장면 그림을 묶음 길이만큼 한 번에 렌더(안쪽 하드컷 cam2 없음) → 대사별로 잘라 clips/<태그>/<id>.mp4
- 합치기(make_video_episode --voice wav) → 묶음 경계에 0.8초 밀어 넘기기(위 제목 띠는 그대로) → cta.py → 검사
"""
import copy, json, subprocess, sys, shutil
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable
W, H, FPS, TOP = 1080, 1920, 30, 500


def run(*a, ok=False):
    print("$", " ".join(map(str, a)), flush=True)
    r = subprocess.run(list(map(str, a)), cwd=ROOT)
    if r.returncode and not ok:
        raise SystemExit(f"실패: {a[:2]}")
    return r.returncode


def push(src, dst, bounds, tr=0.8, inner=()):
    """bounds(초)마다 앞 장면은 왼쪽으로, 뒤 장면은 오른쪽에서 들어온다. 소리는 그대로."""
    fr = [round(b * FPS) for b in bounds]; half = round(tr * FPS / 2)
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(src), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    frames = []
    while True:
        b = dec.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        frames.append(np.frombuffer(b, np.uint8).reshape(H, W, 3))
    out = [f.copy() for f in frames]; n = len(frames)
    ease = lambda x: x * x * (3 - 2 * x)
    for b_ in inner:   # 묶음 안 대사 경계: 그림이 확 튀면 0.3초 녹여 넘기기
        c0 = round(b_ * FPS)   # 장면 길이 반올림으로 한두 칸 어긋날 수 있어 가장 크게 바뀌는 칸을 찾음
        cands = [x for x in range(c0 - 4, c0 + 5) if 1 <= x < n - 9]
        if not cands: continue
        c = max(cands, key=lambda x: np.abs(frames[x].astype(np.int16) - frames[x - 1].astype(np.int16)).mean())
        if np.abs(frames[c].astype(np.int16) - frames[c - 1].astype(np.int16)).mean() > 14:
            A = frames[c - 1].astype(np.float32)
            for j in range(9):
                a_ = ease((j + 1) / 10); out[c + j] = (A * (1 - a_) + frames[c + j].astype(np.float32) * a_).astype(np.uint8)
            frames = list(frames); frames[c:c + 9] = [o.copy() for o in out[c:c + 9]]
    for c in fr:
        if c - half < 1 or c + half >= n: continue
        A_last, B_first = frames[c - 1], frames[c]
        for i in range(c - half, c + half):
            p = ease((i - (c - half) + 0.5) / (2 * half)); s = int(round(p * W))
            A = frames[i] if i < c else A_last; B = B_first if i < c else frames[i]
            o = out[i]; o[TOP:, :W - s] = A[TOP:, s:]; o[TOP:, W - s:] = B[TOP:, :s]
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-i", str(src), "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                            "-pix_fmt", "yuv420p", "-c:a", "copy", "-shortest", str(dst)], stdin=subprocess.PIPE)
    for f in out: enc.stdin.write(f.tobytes())
    enc.stdin.close(); enc.wait()


def main():
    p = Path(sys.argv[1]).resolve(); stem = p.stem
    ep = json.loads(p.read_text(encoding="utf-8")); tag = ep["clip_tag"]
    by = {s["id"]: s for s in ep["scenes"]}
    # 1) 대사마다 렌더하되, 같은 묶음 안에서는 앞 대사 구도에서 카메라가 0.8초 동안 옮겨 감(컷 없음).
    #    앞 대사에 있던 사람은 계속 화면에 남게 등장인물을 합침. 묶음 사이에만 0.8초 밀어 넘기기.
    def key(c): return c.get("id", c["who"])
    lines = []
    for g in ep["groups"]:
        S = []
        for sid in g["ids"]:
            s3 = copy.deepcopy(by[sid]["scene3d"]); s3.pop("cam2", None); s3.pop("cut_at", None); s3["animator"] = True
            S.append(s3)
        # 같은 사람은 묶음 안에서 한 자리(뒤 대사 자리)에: 카메라가 옮겨 갈 때 사람·배경이 튀지 않게
        pos = {}
        for s3 in reversed(S):
            for c in s3.get("cast", []):
                if key(c) in pos:
                    c["at"], ft = pos[key(c)]; c.pop("walk_to", None)
                    if ft: c["face_to"] = ft
                else: pos[key(c)] = (c["at"], c.get("face_to"))
        # 카메라가 앞 대사 구도에서 옮겨 올 때 그 구도가 겨누는 사람만 더함(다른 장면 구도를 가리지 않게)
        allc = {}
        for s3 in S:
            for c in s3.get("cast", []): allc.setdefault(key(c), c)
        for i, s3 in enumerate(S):
            need = set()
            free_now = s3.get("cam", {}).get("shot") == "free"   # 고정 구도(괴물·보스 장면 등)는 원래 사람만, 카메라 옮김 없이 녹여 넘김
            cams = [s3.get("cam", {})] + ([S[i - 1].get("cam", {})] if i and not free_now else [])
            for cm in cams:
                if cm.get("shot") != "free":
                    need |= {cm.get("on"), cm.get("to")}
            have = {key(c) for c in s3.get("cast", [])}
            for k_ in need - have - {None}:
                if k_ in allc:
                    cc = copy.deepcopy(allc[k_]); cc.pop("walk_to", None); s3.setdefault("cast", []).append(cc)
        for i, (sid, s3) in enumerate(zip(g["ids"], S)):
            if i and s3.get("cam", {}).get("shot") != "free":
                s3["cam_from"] = copy.deepcopy(S[i - 1]["cam"]); s3["cam_blend"] = round(min(0.45, 0.8 / by[sid]["rec"]), 3)
            lines.append({"id": sid, "line": by[sid]["line"], "scene3d": s3, "rec": by[sid]["rec"], "dur": by[sid]["rec"]})
    if len(ep["groups"][-1]["ids"]) == 1 and ep.get("reedit"):   # 끝 장면 = 실제로 렌더된 첫 장면과 같은 그림(다시 보기 이음새)
        first = copy.deepcopy(lines[0]["scene3d"]); first.pop("cam_from", None); first.pop("cam_blend", None)
        lines[-1]["scene3d"] = first
    cd = ROOT / "clips" / tag; cd.mkdir(parents=True, exist_ok=True)
    todo = []
    for L in lines:
        sp = cd / f"{L['id']}.spec"; k_ = json.dumps([L["scene3d"], L["rec"]], sort_keys=True)
        if not (cd / f"{L['id']}.mp4").exists() or not sp.exists() or sp.read_text() != k_:
            todo.append(L)
    if todo:
        tp = ROOT / "episodes" / f"_{stem}_todo.json"; tp.write_text(json.dumps(dict(ep, scenes=todo, clip_tag=tag), ensure_ascii=False), encoding="utf-8")
        run(PY, "tools/render_clips.py", tp)
        for L in todo:
            (cd / f"{L['id']}.spec").write_text(json.dumps([L["scene3d"], L["rec"]], sort_keys=True))
    bounds, inner, t = [], [], 0.0
    for g in ep["groups"]:
        for j, i in enumerate(g["ids"]):
            if j: inner.append(t)
            t += by[i]["rec"]
        bounds.append(t)
    # 3) 합치기 → 넘기기 → 끝 화면 → 검사
    run(PY, "tools/make_video_episode.py", p, "--voice", "wav")
    mid = sorted((ROOT / "out").glob(f"*_{ep['out_name']}_wav.mp4"), key=lambda f: f.stat().st_mtime)[-1]
    pushed = ROOT / "out" / f"{stem}_push.mp4"
    push(mid, pushed, bounds[:-1], inner=inner)
    run(PY, "factory/cta.py", pushed, f"out/{stem}.mp4", "--ep", p)
    shutil.copy(mid.with_suffix(".jpg"), ROOT / f"out/{stem}.jpg")
    run(PY, "factory/check.py", f"out/{stem}.mp4", p)
    run(PY, "factory/postmeta.py", p, f"out/{stem}.mp4", ok=True)
    if run(PY, "factory/check_growth.py", f"out/{stem}.mp4", "--channel", "blocksull", ok=True) == 0:
        shutil.copy(ROOT / "out/growth_check.json", ROOT / f"out/{stem}.growth.json")
    run(PY, "tools/animator/stillcheck.py", f"out/{stem}.mp4", "--profile", "roblox", "--json", f"out/{stem}.still.json", ok=True)
    shutil.copy(p, ROOT / f"out/{stem}.json")
    print("끝:", f"out/{stem}.mp4", "묶음 경계", [round(b, 2) for b in bounds])


if __name__ == "__main__":
    main()
