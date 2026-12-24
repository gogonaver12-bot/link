#!/usr/bin/env python3
"""블록sull 한 편을 이 컴퓨터에서 명령 하나로 만든다 (GitHub Actions 안 씀, 12-24 민님 '옮겨줘').
  python factory/local_make.py episodes/X.json [episodes/Y.json ...]
     --fresh         렌더 캐시 무시하고 새로 렌더
     --no-voice      목소리 없이(시험용) 만든다
     --publish DIR   blocksull-media 클론 DIR/shorts 에 '새 편만' 복사(이미 있는 파일은 안 덮음)
순서: 목소리(voice.py, edge-tts) → 다듬기(enhance.py) → 장면 렌더(캐시) → 합치기 → 끝 화면(cta.py)
      → 검사(check.py, postmeta.py, check_growth.py). 결과는 out/<태그>.*
"""
import argparse, hashlib, json, shutil, subprocess, sys, tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = Path.home() / ".cache" / "blocksull-clips"
PY = sys.executable


def run(*a, ok=False):
    print("$", " ".join(map(str, a)), flush=True)
    r = subprocess.run(list(map(str, a)), cwd=ROOT)
    if r.returncode and not ok:
        raise SystemExit(f"실패: {a[1] if len(a) > 1 else a[0]}")
    return r.returncode


def clip_hash(ep):
    t = b"".join((ROOT / "tools" / f).read_bytes() for f in ("storyscene.py", "sets2.py", "blockrender.py", "hq.py"))
    return hashlib.sha1(t + json.dumps([[s["id"], s["line"], s["scene3d"]] for s in ep["scenes"]], sort_keys=True).encode()).hexdigest()[:12]


def voice_ready(ep):
    vd = ROOT / "voice" / ep["clip_tag"]
    return all((vd / f"{s['id']}.wav").exists() for s in ep["scenes"])


def make(p, a):
    stem = p.stem
    ep = json.loads(p.read_text(encoding="utf-8"))
    # 1) 목소리
    if not a.no_voice and not voice_ready(ep):
        try:
            import edge_tts  # noqa: F401
        except ImportError:
            raise SystemExit("목소리 단계 막힘: edge-tts가 없음(이 컴퓨터에서 설치·접속이 안 되면 voice/<태그>/*.wav 를 넣어 주세요)")
        run(PY, "factory/voice.py", p)
    # 2) 다듬기 (한 번만)
    ep = json.loads(p.read_text(encoding="utf-8"))
    if "look" not in ep:
        run(PY, "factory/enhance.py", p)
        ep = json.loads(p.read_text(encoding="utf-8"))
    # 3) 렌더 (같은 장면이면 캐시 재사용)
    lib = ROOT / "tools/raster/libraster.so"
    if not lib.exists():
        subprocess.run(["gcc", "-O3", "-shared", "-fPIC", "-o", "libraster.so", "raster.c", "-lm", "-lpthread"], cwd=lib.parent, check=True)
    H, tag = clip_hash(ep), ep["clip_tag"]
    CACHE.mkdir(parents=True, exist_ok=True)
    tar = CACHE / f"{stem}-{H}.tar"
    if not a.fresh and not tar.exists():
        g = subprocess.run(["git", "show", f"origin/shorts-clips:{stem}-{H}.tar"], cwd=ROOT, capture_output=True)
        if g.returncode == 0 and g.stdout:
            tar.write_bytes(g.stdout)
    if tar.exists() and not a.fresh:
        shutil.rmtree(ROOT / "clips" / tag, ignore_errors=True)
        with tarfile.open(tar) as t:
            t.extractall(ROOT / "clips", filter="data")
        print("렌더 캐시 사용", tar.name)
    else:
        run(PY, "tools/render_clips.py", p)
        with tarfile.open(tar, "w") as t:
            t.add(ROOT / "clips" / tag, arcname=tag)
    # 4) 합치기 + 끝 화면
    run(PY, "tools/make_video_episode.py", p, "--voice", "none" if a.no_voice else "wav")
    mid = sorted((ROOT / "out").glob(f"*_{stem}_{'none' if a.no_voice else 'wav'}.mp4"))
    if not mid:
        mid = sorted((ROOT / "out").glob(f"*_{stem}_*.mp4"), key=lambda f: f.stat().st_mtime)
    f = mid[-1]
    run(PY, "factory/cta.py", f, f"out/{stem}.mp4", "--ep", p)
    shutil.copy(f.with_suffix(".jpg"), ROOT / f"out/{stem}.jpg")
    # 5) 검사
    run(PY, "factory/check.py", f"out/{stem}.mp4", p)
    run(PY, "factory/postmeta.py", p, f"out/{stem}.mp4", ok=True)
    if run(PY, "factory/check_growth.py", f"out/{stem}.mp4", "--channel", "blocksull", ok=True) == 0:
        shutil.copy(ROOT / "out/growth_check.json", ROOT / f"out/{stem}.growth.json")
    shutil.copy(p, ROOT / f"out/{stem}.json")
    # 6) 대기열 폴더에 '새 편만'
    if a.publish:
        dst = Path(a.publish) / "shorts"; dst.mkdir(parents=True, exist_ok=True)
        if (dst / f"{stem}.mp4").exists():
            print("이미 대기열에 있는 편이라 덮지 않음:", stem)
        else:
            for ext in (".mp4", ".jpg", ".check.json", ".meta.json", ".growth.json", ".json"):
                s = ROOT / f"out/{stem}{ext}"
                if s.exists():
                    shutil.copy(s, dst / s.name)
            print("대기열 폴더에 넣음:", stem)
    print("끝:", f"out/{stem}.mp4")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("eps", nargs="+")
    ap.add_argument("--fresh", action="store_true")
    ap.add_argument("--no-voice", action="store_true")
    ap.add_argument("--publish")
    a = ap.parse_args()
    for e in a.eps:
        make(Path(e).resolve(), a)
