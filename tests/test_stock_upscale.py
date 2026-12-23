import importlib.util
from pathlib import Path

_p = Path(__file__).resolve().parents[1] / "tools" / "stock_upscale" / "stock_upscale.py"
_spec = importlib.util.spec_from_file_location("stock_upscale", _p)
su = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(su)


def test_pick_gpu_prefers_nvidia_over_igpu():
    log = ("[0 Intel(R) UHD Graphics]  queueC=0[1]  queueG=0[1]  queueT=0[1]\n"
           "[1 NVIDIA GeForce RTX 3060 Laptop GPU]  queueC=2[8]  queueG=0[16]  queueT=1[2]\n")
    gpus = su.parse_gpus(log)
    assert gpus[1].startswith("NVIDIA")
    assert su.pick_gpu(gpus) == 1
    assert su.pick_gpu({}) == 0


def test_sizes():
    w, h = su.finish_size(4096, 4096)                      # 1024 원본 x4 = 16.8MP → 약 5MP로 줄임
    assert su.MIN_PX <= w * h <= su.OUT_PX and w == h
    assert su.finish_size(4096, 4096, out_px=None) is None # --full 이면 그대로
    w, h = su.finish_size(5376, 3072)                      # 16:9 원본 x4
    assert su.MIN_PX <= w * h and abs(w / h - 5376 / 3072) < 0.01
    w, h = su.finish_size(1024, 1024)                      # 256 원본 x4 = 1MP → 키움
    assert w * h >= su.MIN_PX
    w, h = su.finish_size(12000, 12000, out_px=None)       # 144MP → 100MP 아래로
    assert w * h <= su.MAX_PX
    f = su.nearest_factor(320, 180)
    assert 320 * f * 180 * f >= su.MIN_PX and f == 9


def test_pixel_detection():
    assert su.is_pixel_art(Path("raw/2027-01-01/pixel/castle.png"))
    assert su.is_pixel_art(Path("forest_pixel_bg.png"))
    assert not su.is_pixel_art(Path("raw/doctor_office.png"))


def test_check_flags_bad_and_passes_good(tmp_path):
    from PIL import Image, ImageFilter
    orig = Image.effect_noise((256, 256), 60).convert("RGB").filter(ImageFilter.GaussianBlur(1))
    good = orig.resize((2048, 2048), Image.LANCZOS)
    g = tmp_path / "g.jpg"
    su.save_jpeg(good, g)
    r = su.check_output(g, orig)
    assert r["problems"] == [] and r["mp"] > 4
    bad = Image.new("RGB", (2048, 2048), (20, 200, 20))    # 원본과 전혀 다른 그림
    b = tmp_path / "b.jpg"
    su.save_jpeg(bad, b)
    assert su.check_output(b, orig)["problems"]
