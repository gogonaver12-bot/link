# -*- coding: utf-8 -*-
"""Adobe Stock용 이미지 4배 키우기 (PC 그래픽카드 사용, 전부 무료·오픈소스).

흐름: (1) 링크 메인 `stock-raw` 가지에서 새 이미지 받기 (+ input 폴더에 직접 넣은 것)
      (2) Real-ESRGAN(ncnn-vulkan, BSD-3 상업 사용 가능)으로 4배 키우기
          - 경로나 이름에 'pixel'이 들어간 도트 그림은 AI 대신 계단 그대로(최근접) 키움
      (3) Adobe 기준 검사: JPEG·sRGB·4~100MP·45MB 이하 + 뭉개짐·색 틀어짐 자동 검사
      (4) 결과를 out\\날짜 폴더에 두고, 링크 메인 `stock-upscaled` 가지로 돌려놓기
키 값은 쓰지 않는다. 깃허브 로그인은 PC의 Git 로그인(처음 한 번 창이 뜸)을 그대로 씀.
"""
import argparse
import datetime as dt
import hashlib
import io
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_URL = "https://github.com/gogonaver12-bot/link.git"
BRANCH_IN = "stock-raw"          # 생성 AI가 원본을 올리는 가지
BRANCH_OUT = "stock-upscaled"    # 키운 결과를 돌려놓는 가지 (최신 묶음만 유지, 저장소가 안 불어나게)

# Real-ESRGAN 공식 배포본(xinntao/Real-ESRGAN v0.2.5.0). 받은 뒤 지문(sha256)이 다르면 쓰지 않음.
ENGINE = {
    "win32": ("https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/"
              "realesrgan-ncnn-vulkan-20220424-windows.zip",
              "abc02804e17982a3be33675e4d471e91ea374e65b70167abc09e31acb412802d",
              "realesrgan-ncnn-vulkan.exe"),
    "linux": ("https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/"
              "realesrgan-ncnn-vulkan-20220424-ubuntu.zip",
              "e5aa6eb131234b87c0c51f82b89390f5e3e642b7b70f2b9bbe95b6a285a40c96",
              "realesrgan-ncnn-vulkan"),
}
MODEL = "realesrgan-x4plus"      # 사진·일러스트 공용, 화질 최상위(애니 모델은 사진을 뭉갬)

MIN_PX = 4_000_000               # Adobe 최소 4MP
MAX_PX = 100_000_000             # Adobe 최대 100MP
MAX_BYTES = 45 * 1024 * 1024     # Adobe 최대 45MB
TARGET_PX = 4_200_000            # 작은 원본을 더 키울 때 목표(여유 5%)
# AI 4배 결과를 그대로 쓰면 풀·바위·피부가 그림처럼 뭉개져 보여 거절될 수 있음(시험에서 제미나이도 지적).
# 그래서 4배로 키운 뒤 약 5MP로 다시 줄여 저장(뭉개짐이 거의 안 보임, Adobe 최소 4MP는 넉넉히 넘김).
OUT_PX = 5_000_000
JPEG_Q = 95
IMG_EXT = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
# 자동 검사 기준: 키운 그림을 원래 크기로 줄였을 때 원본과 얼마나 같은지
PSNR_MIN = 26.0                  # 이보다 낮으면 모양·색이 바뀐 것 → '확인필요'로 뺌
COLOR_SHIFT_MAX = 6.0            # 평균 색 차이(0~255) 한도


def log(msg):
    print(msg, flush=True)


# ---------------------------------------------------------------- 준비
def ensure_pillow():
    try:
        import PIL  # noqa: F401
    except ImportError:
        log("그림 도구(Pillow)를 처음 한 번 설치해요...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "--user", "-q", "pillow"])
    from PIL import Image  # noqa: F401


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def ensure_engine(engine_dir):
    plat = "win32" if sys.platform.startswith("win") else "linux"
    url, want_sha, exe_name = ENGINE[plat]
    engine_dir = Path(engine_dir)
    exe = engine_dir / exe_name
    if exe.exists() and (engine_dir / "models" / f"{MODEL}.bin").exists():
        return exe
    engine_dir.mkdir(parents=True, exist_ok=True)
    zpath = engine_dir / "engine.zip"
    log("키우기 엔진(Real-ESRGAN, 약 45MB)을 공식 배포처에서 처음 한 번 받아요...")
    urllib.request.urlretrieve(url, zpath)
    got = sha256_file(zpath)
    if got != want_sha:
        zpath.unlink(missing_ok=True)
        raise SystemExit("받은 엔진 파일 지문이 공식본과 달라서 쓰지 않았어요. 잠시 뒤 다시 실행해 주세요.")
    with zipfile.ZipFile(zpath) as z:
        for m in z.infolist():
            name = m.filename.split("/", 1)[-1] if "/" in m.filename and not m.filename.startswith("models") else m.filename
            if name.endswith(".mp4"):
                continue
            target = (engine_dir / name).resolve()
            if not str(target).startswith(str(engine_dir.resolve())):
                continue
            if m.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with z.open(m) as src, open(target, "wb") as dst:
                shutil.copyfileobj(src, dst)
    zpath.unlink(missing_ok=True)
    if plat == "linux":
        exe.chmod(0o755)
    return exe


GPU_LINE = re.compile(r"^\[(\d+)\s+(.+?)\]\s+queueC=")


def parse_gpus(text):
    """엔진이 처음에 찍는 '[0 NVIDIA GeForce RTX 3060 Laptop GPU]  queueC=...' 줄에서 목록 뽑기."""
    gpus = {}
    for line in text.splitlines():
        m = GPU_LINE.match(line.strip())
        if m:
            gpus[int(m.group(1))] = m.group(2)
    return gpus


def pick_gpu(gpus):
    """노트북은 0번이 내장 그래픽일 때가 많아서 NVIDIA를 먼저 고름."""
    for want in ("nvidia", "geforce", "rtx", "radeon", "amd"):
        for i, name in sorted(gpus.items()):
            if want in name.lower():
                return i
    return min(gpus) if gpus else 0


def detect_gpu(exe):
    with tempfile.TemporaryDirectory() as td:
        from PIL import Image
        src = Path(td) / "probe.png"
        Image.new("RGB", (8, 8), (128, 128, 128)).save(src)
        r = subprocess.run([str(exe), "-i", str(src), "-o", str(Path(td) / "o.png"), "-n", MODEL, "-s", "4"],
                           capture_output=True, text=True, errors="replace", cwd=exe.parent)
    gpus = parse_gpus(r.stderr + r.stdout)
    return pick_gpu(gpus), gpus


# ---------------------------------------------------------------- 원본 받기
def run_git(args, cwd=None, check=True):
    return subprocess.run(["git"] + args, cwd=cwd, capture_output=True, text=True, errors="replace", check=check)


def fetch_raw(work):
    """stock-raw 가지를 얕게 받아 와 이미지 경로 목록을 돌려줌. 가지가 없으면 빈 목록."""
    repo = Path(work) / "raw_repo"
    if not shutil.which("git"):
        log("Git이 없어 깃허브 원본은 건너뛰고 input 폴더만 써요.")
        return []
    try:
        if (repo / ".git").exists():
            run_git(["fetch", "--depth", "1", "origin", BRANCH_IN], cwd=repo)
            run_git(["reset", "--hard", f"origin/{BRANCH_IN}"], cwd=repo)
        else:
            run_git(["clone", "--depth", "1", "--branch", BRANCH_IN, "--single-branch", REPO_URL, str(repo)])
    except subprocess.CalledProcessError as e:
        msg = (e.stderr or "").lower()
        if "not found" in msg and "branch" in msg or "couldn't find remote ref" in msg:
            log(f"깃허브에 아직 '{BRANCH_IN}' 가지(생성된 원본)가 없어요. input 폴더만 써요.")
        else:
            log("깃허브에서 원본을 못 받았어요(인터넷·로그인 확인). input 폴더만 써요.")
        return []
    return [p for p in repo.rglob("*") if p.suffix.lower() in IMG_EXT and ".git" not in p.parts]


# ---------------------------------------------------------------- 키우기
def is_pixel_art(path):
    s = str(path).lower().replace("\\", "/")
    return "/pixel/" in s or "pixel" in Path(path).stem.lower()


def nearest_factor(w, h, min_px=MIN_PX):
    """도트 그림을 계단 그대로 키울 정수 배율(최소 2배)."""
    return max(2, math.ceil(math.sqrt(min_px / float(w * h))))


def finish_size(w, h, out_px=OUT_PX):
    """4MP가 안 되면 키울 크기, out_px(기본 5MP, full이면 100MP)를 넘으면 줄일 크기. 그대로면 None."""
    px = w * h
    cap = min(out_px, MAX_PX * 0.95) if out_px else MAX_PX * 0.95
    if px < MIN_PX:
        k = math.sqrt(TARGET_PX / px)
    elif px > cap:
        k = math.sqrt(cap / px)
    else:
        return None
    return max(1, round(w * k)), max(1, round(h * k))


def ai_upscale(exe, gpu, src, dst, tile=0):
    cmd = [str(exe), "-i", str(src), "-o", str(dst), "-n", MODEL, "-s", "4", "-f", "png", "-g", str(gpu)]
    if tile:
        cmd += ["-t", str(tile)]
    r = subprocess.run(cmd, capture_output=True, text=True, errors="replace", cwd=exe.parent)
    if r.returncode != 0 or not Path(dst).exists():
        raise RuntimeError((r.stderr or r.stdout)[-400:])


def to_rgb_srgb(im):
    from PIL import Image
    if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
        im = im.convert("RGBA")
        bg = Image.new("RGB", im.size, (255, 255, 255))   # 투명은 흰 배경(Adobe JPEG은 투명 없음)
        bg.paste(im, mask=im.split()[-1])
        return bg
    return im.convert("RGB")


def srgb_icc():
    from PIL import ImageCms
    return ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()


def save_jpeg(im, dst):
    icc = srgb_icc()
    q = JPEG_Q
    while True:
        im.save(dst, "JPEG", quality=q, subsampling=0 if q >= 90 else 2, optimize=True, icc_profile=icc)
        if Path(dst).stat().st_size <= MAX_BYTES or q <= 80:
            return q
        q -= 5


# ---------------------------------------------------------------- 검사
def psnr_and_shift(orig, big):
    """키운 그림을 원본 크기로 줄여 원본과 비교: PSNR(높을수록 같음)·평균 색 차이."""
    from PIL import Image, ImageChops, ImageStat
    a = to_rgb_srgb(orig)
    b = big.resize(a.size, Image.Resampling.BOX if hasattr(Image, "Resampling") else Image.BOX)
    diff = ImageChops.difference(a, b)
    st = ImageStat.Stat(diff)
    mse = sum(v ** 2 for v in st.rms) / 3.0
    psnr = 99.0 if mse == 0 else 10 * math.log10(255 ** 2 / mse)
    ma, mb = ImageStat.Stat(a).mean, ImageStat.Stat(b).mean
    shift = max(abs(x - y) for x, y in zip(ma, mb))
    return psnr, shift


def check_output(path, orig):
    from PIL import Image
    probs = []
    with Image.open(path) as im:
        im.load()
        w, h = im.size
        if im.format != "JPEG":
            probs.append("JPEG 아님")
        if not (MIN_PX <= w * h <= MAX_PX):
            probs.append(f"크기 {w*h/1e6:.1f}MP")
        icc = im.info.get("icc_profile")
        if not icc:
            probs.append("sRGB 정보 없음")
        psnr, shift = psnr_and_shift(orig, im.convert("RGB"))
    size = Path(path).stat().st_size
    if size > MAX_BYTES:
        probs.append(f"용량 {size/1e6:.1f}MB")
    if psnr < PSNR_MIN:
        probs.append(f"원본과 모양 차이 큼(PSNR {psnr:.1f})")
    if shift > COLOR_SHIFT_MAX:
        probs.append(f"색 틀어짐 {shift:.1f}")
    return {"w": w, "h": h, "mp": round(w * h / 1e6, 2), "mb": round(size / 1e6, 2),
            "psnr": round(psnr, 2), "color_shift": round(shift, 2), "problems": probs}


# ---------------------------------------------------------------- 돌려놓기
def push_results(out_dir, work):
    """결과 폴더를 stock-upscaled 가지에 '최신 묶음 하나'로 올림(지난 묶음은 덮어써 저장소가 안 커짐)."""
    if not shutil.which("git"):
        return "Git이 없어 깃허브로는 안 보냈어요(결과는 PC 폴더에 있음)."
    repo = Path(work) / "up_repo"
    if repo.exists():
        shutil.rmtree(repo, ignore_errors=True)
    repo.mkdir(parents=True)
    try:
        run_git(["init", "-q"], cwd=repo)
        run_git(["checkout", "-q", "-b", BRANCH_OUT], cwd=repo)
        dest = repo / "upscaled" / Path(out_dir).name
        shutil.copytree(out_dir, dest)
        run_git(["add", "-A"], cwd=repo)
        run_git(["-c", "user.name=stock-upscale-pc", "-c", "user.email=stock-upscale@localhost",
                 "commit", "-q", "-m", f"키운 이미지 {Path(out_dir).name}"], cwd=repo)
        run_git(["push", "-f", REPO_URL, f"{BRANCH_OUT}:{BRANCH_OUT}"], cwd=repo)
        return f"깃허브 '{BRANCH_OUT}' 가지로 보냈어요."
    except subprocess.CalledProcessError as e:
        tail = (e.stderr or "").strip().splitlines()[-1:] or [""]
        return f"깃허브로 못 보냈어요(로그인 필요할 수 있음): {tail[0][:120]}  결과는 PC 폴더에 있어요."


# ---------------------------------------------------------------- 본체
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", nargs="?", help="auto = 예약 실행(창 안 멈춤)")
    ap.add_argument("--root", default=str(HERE), help="작업 폴더(기본: 이 파일 있는 곳)")
    ap.add_argument("--no-git", action="store_true", help="깃허브 받기·보내기 안 함(시험용)")
    ap.add_argument("--no-push", action="store_true", help="결과를 깃허브로 안 보냄")
    ap.add_argument("--tile", type=int, default=0, help="그래픽 메모리 부족할 때 200 정도로")
    ap.add_argument("--redo", action="store_true", help="이미 키운 것도 다시")
    ap.add_argument("--full", action="store_true", help="4배 크기 그대로 저장(기본은 뭉개짐 줄이려 약 5MP로)")
    a = ap.parse_args(argv)

    root = Path(a.root)
    work, inp = root / "work", root / "input"
    inp.mkdir(parents=True, exist_ok=True)
    work.mkdir(parents=True, exist_ok=True)
    today = dt.datetime.now().strftime("%Y-%m-%d_%H%M")
    out_dir = root / "out" / today
    bad_dir = root / "out" / f"{today}_확인필요"
    done_path = work / "done.json"
    done = json.loads(done_path.read_text("utf-8")) if done_path.exists() else {}

    ensure_pillow()
    from PIL import Image
    exe = ensure_engine(work / "engine")
    gpu, gpus = detect_gpu(exe)
    log(f"그래픽카드: {gpus.get(gpu, '찾지 못함(CPU로 느리게 돌 수 있음)')}")

    srcs = [] if a.no_git else fetch_raw(work)
    srcs += [p for p in inp.rglob("*") if p.suffix.lower() in IMG_EXT]
    todo = []
    for p in srcs:
        key = sha256_file(p)
        if a.redo or key not in done:
            todo.append((p, key))
    if not todo:
        log("새로 키울 이미지가 없어요.")
        return 0
    log(f"새 이미지 {len(todo)}장 키우기 시작")
    out_dir.mkdir(parents=True, exist_ok=True)

    report, n_ok, n_bad = [], 0, 0
    with tempfile.TemporaryDirectory() as td:
        for i, (p, key) in enumerate(todo, 1):
            name = re.sub(r"[^\w\-]+", "_", p.stem)[:80] or f"img{i}"
            row = {"src": p.name}
            try:
                with Image.open(p) as orig:
                    orig.load()
                    ow, oh = orig.size
                    if is_pixel_art(p):
                        f = nearest_factor(ow, oh)
                        big = to_rgb_srgb(orig).resize((ow * f, oh * f), Image.NEAREST)
                        row["how"] = f"도트 계단 그대로 {f}배"
                    else:
                        tmp_in, tmp_out = Path(td) / f"{i}.png", Path(td) / f"{i}_x4.png"
                        to_rgb_srgb(orig).save(tmp_in)
                        ai_upscale(exe, gpu, tmp_in, tmp_out, a.tile)
                        with Image.open(tmp_out) as bi:
                            big = bi.convert("RGB")
                        row["how"] = "AI 4배"
                    fs = finish_size(*big.size, out_px=None if (a.full or is_pixel_art(p)) else OUT_PX)
                    if fs:
                        big = big.resize(fs, Image.LANCZOS)
                        row["how"] += f" → {fs[0]}x{fs[1]}"
                    dst = out_dir / f"{name}.jpg"
                    row["jpeg_q"] = save_jpeg(big, dst)
                    row.update(check_output(dst, orig))
                if row["problems"]:
                    bad_dir.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(dst), bad_dir / dst.name)
                    n_bad += 1
                else:
                    n_ok += 1
                done[key] = {"name": p.name, "at": today, "ok": not row["problems"]}
            except Exception as e:  # 한 장 실패해도 나머지는 계속
                row["problems"] = [f"실패: {str(e)[:200]}"]
                n_bad += 1
            report.append(row)
            log(f"[{i}/{len(todo)}] {p.name} → {row.get('mp', '?')}MP {'통과' if not row['problems'] else ', '.join(row['problems'])}")

    (out_dir / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), "utf-8")
    done_path.write_text(json.dumps(done, ensure_ascii=False, indent=1), "utf-8")
    log(f"\n끝: 통과 {n_ok}장 → {out_dir}")
    if n_bad:
        log(f"확인필요 {n_bad}장 → {bad_dir}")
    if not a.no_git and not a.no_push and n_ok:
        log(push_results(out_dir, work))
    return 0


if __name__ == "__main__":
    sys.exit(main())
