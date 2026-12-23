# -*- coding: utf-8 -*-
"""클라우드(Actions) 시험: AI로 시험 이미지 만들기 → 실제 PC와 같은 엔진·스크립트로 키우기
→ 숫자 검사(정답 비교) → 제미나이·NVIDIA가 각자 화질 판정. 키 값은 출력·저장하지 않음.
역할: 이미지 생성 = 제미나이(막히면 NVIDIA→OpenAI), 판정 = 제미나이·NVIDIA 독립 2표(막히면 OpenAI가 대신)."""
import base64
import io
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import stock_upscale as su  # noqa: E402

OUT = Path(os.environ.get("CI_OUT", "/tmp/stock_ci"))
ROOT = OUT / "root"
INP = ROOT / "input"

PROMPTS = {
    "office_meeting": "Professional stock photo: diverse small team discussing a project around a wooden table in a bright modern office, natural window light, shallow depth of field, realistic skin and hands, no text, no logos",
    "clinic_consult": "Realistic stock photo: friendly doctor explaining a tablet chart to an elderly patient in a clean clinic room, soft daylight, sharp focus on faces, no text, no logos",
    "cozy_desk": "Realistic stock photo, overhead view of a cozy home workspace: laptop, notebook, coffee cup, plant, warm morning light, detailed textures, no text, no brand marks",
    "forest_village_pixel": "16-bit pixel art game background, side view of a forest village at sunset, crisp pixels, limited palette, no text",
}


def env(*names):
    for n in names:
        v = os.environ.get(n, "").strip()
        if v:
            return v
    return ""


def post(url, body, headers, timeout=180):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def short_err(e):
    if isinstance(e, urllib.error.HTTPError):
        try:
            body = e.read()[:400].decode("utf-8", "replace")
            try:
                msg = json.loads(body).get("error", {})
                msg = msg.get("message", "") if isinstance(msg, dict) else str(msg)
            except Exception:
                msg = body
            if e.code in (401, 403):
                msg = "인증 실패(키 확인 필요)"
            return f"HTTP {e.code} " + " ".join(str(msg).split())[:110]
        except Exception:
            return f"HTTP {e.code}"
    return str(e)[:160]


# ------------------------------------------------ 시험 이미지 생성 (제미나이 → NVIDIA → OpenAI)
def gen_gemini(prompt):
    key = env("GEMINI_API_KEY", "GOOGLE_AI_API_KEY", "GOOGLE_API_KEY")
    if not key:
        raise RuntimeError("no gemini key")
    errs = []
    for model in gemini_image_models(key):
        try:
            j = post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                     {"contents": [{"parts": [{"text": prompt}]}],
                      "generationConfig": {"responseModalities": ["TEXT", "IMAGE"]}},
                     {"x-goog-api-key": key})
            for part in j["candidates"][0]["content"]["parts"]:
                d = part.get("inlineData") or part.get("inline_data")
                if d:
                    return base64.b64decode(d["data"]), f"gemini:{model}"
        except Exception as e:
            errs.append(f"{model}: {short_err(e)}")
    for model in [m for m in _GEM_MODELS if m.startswith("imagen")][:2]:
      try:
        j = post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:predict",
                 {"instances": [{"prompt": prompt}], "parameters": {"sampleCount": 1}}, {"x-goog-api-key": key})
        return base64.b64decode(j["predictions"][0]["bytesBase64Encoded"]), f"gemini:{model}"
      except Exception as e:
        errs.append(f"{model}: {short_err(e)}")
    raise RuntimeError("gemini image failed: " + " | ".join(errs))


_GEM_MODELS = []


def gemini_image_models(key):
    if not _GEM_MODELS:
        try:
            req = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models?pageSize=200",
                                         headers={"x-goog-api-key": key})
            with urllib.request.urlopen(req, timeout=60) as r:
                names = [m["name"].split("/")[-1] for m in json.loads(r.read()).get("models", [])]
            _GEM_MODELS.extend(n for n in names if "image" in n or n.startswith("imagen"))
            print("제미나이 이미지 모델:", _GEM_MODELS, flush=True)
        except Exception as e:
            print("제미나이 모델 목록 실패:", short_err(e), flush=True)
            _GEM_MODELS.extend(["gemini-2.5-flash-image", "gemini-2.0-flash-preview-image-generation"])
    return [m for m in _GEM_MODELS if not m.startswith("imagen")][:4]


def gen_nvidia(prompt):
    key = env("NVIDIA_API_KEY", "NVIDIA_NIM_API_KEY", "NGC_API_KEY")
    if not key:
        raise RuntimeError("no nvidia key")
    errs = []
    for path, body in (("black-forest-labs/flux.1-dev", {"prompt": prompt, "width": 1024, "height": 1024, "steps": 30, "seed": 7}),
                       ("black-forest-labs/flux.1-kontext-dev", {"prompt": prompt, "aspect_ratio": "1:1", "steps": 30, "seed": 7}),
                       ("stabilityai/stable-diffusion-3.5-large", {"prompt": prompt, "aspect_ratio": "1:1", "seed": 7, "steps": 40}),
                       ("stabilityai/stable-diffusion-xl", {"text_prompts": [{"text": prompt}], "width": 1024, "height": 1024, "seed": 7, "steps": 30}),
                       ("black-forest-labs/flux.1-schnell", {"prompt": prompt, "width": 1024, "height": 1024, "steps": 4, "seed": 7}),
                       ("stabilityai/stable-diffusion-3-medium", {"prompt": prompt, "cfg_scale": 5, "aspect_ratio": "1:1", "seed": 7, "steps": 40})):
        try:
            j = post(f"https://ai.api.nvidia.com/v1/genai/{path}", body,
                     {"Authorization": f"Bearer {key}", "Accept": "application/json"})
            b64 = (j.get("artifacts") or [{}])[0].get("base64") or j.get("image")
            if b64:
                return base64.b64decode(b64), f"nvidia:{path}"
            errs.append(f"{path}: 그림 없음 {list(j)[:4]}")
        except Exception as e:
            errs.append(f"{path}: {short_err(e)}")
    raise RuntimeError("nvidia image failed: " + " | ".join(errs))


def gen_openai(prompt):
    key = env("OPENAI_API_KEY", "CHATGPT_API_KEY", "GPT_API_KEY")
    if not key:
        raise RuntimeError("no openai key")
    j = post("https://api.openai.com/v1/images/generations",
             {"model": "gpt-image-1", "prompt": prompt, "size": "1024x1024", "n": 1},
             {"Authorization": f"Bearer {key}"})
    return base64.b64decode(j["data"][0]["b64_json"]), "openai:gpt-image-1"


def make_test_images():
    from PIL import Image
    INP.mkdir(parents=True, exist_ok=True)
    made = {}
    for name, prompt in PROMPTS.items():
        for fn in (gen_gemini, gen_nvidia, gen_openai):
            try:
                data, who = fn(prompt)
                im = Image.open(io.BytesIO(data)).convert("RGB")
                p = INP / f"{name}.png"
                im.save(p)
                made[name] = {"by": who, "size": im.size}
                print(f"시험 이미지 {name}: {who} {im.size}", flush=True)
                break
            except Exception as e:
                print(f"  {fn.__name__} 실패: {short_err(e)}", flush=True)
    if not made:
        for name, pid in (("people_portrait", 1005), ("people_city", 1027), ("laptop_desk", 180), ("river_landscape", 1015)):
            try:
                with urllib.request.urlopen(f"https://picsum.photos/id/{pid}/1024/1024", timeout=60) as r:
                    im = Image.open(io.BytesIO(r.read())).convert("RGB")
                im.save(INP / f"{name}.png")
                made[name] = {"by": f"picsum:{pid}", "size": im.size}
                print(f"시험 사진 {name}: picsum {pid} {im.size}", flush=True)
            except Exception as e:
                print(f"  picsum {pid} 실패: {short_err(e)}", flush=True)
    return made


# ------------------------------------------------ 정답 비교 (1024 원본을 1/4로 줄였다 다시 키워 원본과 비교)
def ssim_gray(a, b):
    """간단 SSIM(흑백, 8x8 블록 평균). numpy 없이 PIL만."""
    from PIL import ImageStat
    a, b = a.convert("L"), b.convert("L")
    w, h = a.size
    C1, C2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    tot, n = 0.0, 0
    step = 32
    for y in range(0, h - step + 1, step):
        for x in range(0, w - step + 1, step):
            box = (x, y, x + step, y + step)
            pa, pb = list(a.crop(box).tobytes()), list(b.crop(box).tobytes())
            ma, mb = sum(pa) / len(pa), sum(pb) / len(pb)
            va = sum((p - ma) ** 2 for p in pa) / len(pa)
            vb = sum((p - mb) ** 2 for p in pb) / len(pb)
            cov = sum((p - ma) * (q - mb) for p, q in zip(pa, pb)) / len(pa)
            tot += ((2 * ma * mb + C1) * (2 * cov + C2)) / ((ma * ma + mb * mb + C1) * (va + vb + C2))
            n += 1
    return tot / max(n, 1)


def psnr(a, b):
    from PIL import ImageChops, ImageStat
    st = ImageStat.Stat(ImageChops.difference(a.convert("RGB"), b.convert("RGB")))
    mse = sum(v ** 2 for v in st.rms) / 3
    return 99.0 if mse == 0 else 10 * math.log10(255 ** 2 / mse)


def ground_truth(exe, gpu):
    from PIL import Image
    res = {}
    gt_dir = OUT / "groundtruth"
    gt_dir.mkdir(parents=True, exist_ok=True)
    for p in sorted(INP.glob("*.png")):
        if su.is_pixel_art(p):
            continue
        hr = Image.open(p).convert("RGB")
        w, h = hr.size
        lr = hr.resize((w // 4, h // 4), Image.BICUBIC)
        lr_p, sr_p = gt_dir / f"{p.stem}_small.png", gt_dir / f"{p.stem}_ai.png"
        lr.save(lr_p)
        t = time.time()
        su.ai_upscale(exe, gpu, lr_p, sr_p)
        sec = time.time() - t
        sr = Image.open(sr_p).convert("RGB").resize((w // 4 * 4, h // 4 * 4))
        ref = hr.crop((0, 0, w // 4 * 4, h // 4 * 4))
        bic = lr.resize(ref.size, Image.BICUBIC)
        lan = lr.resize(ref.size, Image.LANCZOS)
        variants = {"ai": sr, "lanczos": lan}
        for a in (0.2, 0.35):
            variants[f"blend{int(a*100)}"] = Image.blend(sr, lan, a)
        for vn, vim in variants.items():
            res.setdefault("_variants", {}).setdefault(vn, []).append(
                (round(psnr(ref, vim), 2), round(ssim_gray(ref, vim), 4)))
            cx2, cy2 = ref.width // 2 - 256, ref.height // 2 - 256
            vim.crop((cx2, cy2, cx2 + 512, cy2 + 512)).save(gt_dir / f"{p.stem}__{vn}.jpg", quality=95)
        res[p.stem] = {"ai_psnr": round(psnr(ref, sr), 2), "bicubic_psnr": round(psnr(ref, bic), 2),
                       "lanczos_psnr": round(psnr(ref, lan), 2),
                       "ai_ssim": round(ssim_gray(ref, sr), 4), "bicubic_ssim": round(ssim_gray(ref, bic), 4),
                       "cpu_seconds": round(sec, 1)}
        # 눈으로 볼 비교 조각: 원본 | 보통 확대 | AI
        cx, cy, s = ref.width // 2 - 128, ref.height // 2 - 128, 256
        strip = Image.new("RGB", (s * 3 + 8, s), "white")
        for k, im in enumerate((ref, bic, sr)):
            strip.paste(im.crop((cx, cy, cx + s, cy + s)), (k * (s + 4), 0))
        strip.save(gt_dir / f"{p.stem}_compare.png")
        print(f"정답비교 {p.stem}: {res[p.stem]}", flush=True)
    for vn, rows in res.get("_variants", {}).items():
        print(f"변형 평균 {vn}: PSNR {sum(r[0] for r in rows)/len(rows):.2f} SSIM {sum(r[1] for r in rows)/len(rows):.4f}", flush=True)
    return res


def judge_variants():
    """같은 조각을 AI만 / 섞기 / 보통확대로 각각 판정 (어느 쪽인지 모델에 안 알려줌)."""
    gt_dir = OUT / "groundtruth"
    res = {}
    for jp in sorted(gt_dir.glob("*__*.jpg")):
        b = base64.b64encode(jp.read_bytes()).decode()
        res[jp.stem] = []
        for fn in (judge_gemini, judge_nvidia, judge_openai):
            if len(res[jp.stem]) >= 2:
                break
            try:
                verdict, who = fn([b])
                res[jp.stem].append({"by": who, **verdict})
            except Exception as e:
                print(f"  {fn.__name__} 판정 실패: {short_err(e)}", flush=True)
        print(f"판정 {jp.stem}: " + json.dumps(res[jp.stem], ensure_ascii=False)[:300], flush=True)
    agg = {}
    for k, vs in res.items():
        vn = k.split("__")[1]
        for v in vs:
            if isinstance(v.get("score"), (int, float)):
                agg.setdefault(vn, {}).setdefault(v["by"].split(":")[0], []).append(v["score"])
    for vn, by in agg.items():
        print(f"판정 평균 {vn}: " + ", ".join(f"{k} {sum(x)/len(x):.1f}" for k, x in by.items()), flush=True)
    return res


# ------------------------------------------------ AI 판정 (제미나이·NVIDIA 독립, 막히면 OpenAI)
JUDGE_Q = ("You are a strict Adobe Stock image reviewer. These are 100% crops from an image that may have been "
           "upscaled 4x. Judge only technical quality as a reviewer would at 100% zoom: oversmoothing/waxy skin, halos, ringing, "
           "tiling seams, color shift, garbled fine texture, noise. Reply ONLY JSON: "
           '{"score":1-10,"stock_ready":true/false,"issues":["..."]}')


def crops_b64(path):
    from PIL import Image
    im = Image.open(path).convert("RGB")
    w, h = im.size
    out = []
    for cx, cy in ((w // 2, h // 2), (w // 3, h // 3)):
        c = im.crop((cx - 384, cy - 384, cx + 384, cy + 384))
        buf = io.BytesIO()
        c.save(buf, "JPEG", quality=92)
        out.append(base64.b64encode(buf.getvalue()).decode())
    return out


def parse_json(text):
    s, e = text.find("{"), text.rfind("}")
    return json.loads(text[s:e + 1]) if s >= 0 else {"raw": text[:200]}


def _get_json(url, headers):
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


_TXT, _NV = [], []


def _ver(name):
    m = re.search(r"(\d+(?:\.\d+)?)", name)
    return float(m.group(1)) if m else 0.0


def gemini_text_models(key):
    if not _TXT:
        try:
            names = [m["name"].split("/")[-1] for m in _get_json(
                "https://generativelanguage.googleapis.com/v1beta/models?pageSize=200", {"x-goog-api-key": key}).get("models", [])]
            good = [n for n in names if re.fullmatch(r"gemini-\d+(\.\d+)?-(pro|flash)", n)]
            good.sort(key=lambda n: (_ver(n), n.endswith("pro")), reverse=True)
            _TXT.extend(good[:3])
        except Exception as e:
            print("제미나이 판정 모델 목록 실패:", short_err(e), flush=True)
        print("제미나이 판정 후보:", _TXT, flush=True)
    return _TXT


def nvidia_vision_models(key):
    if not _NV:
        try:
            ids = [m["id"] for m in _get_json("https://integrate.api.nvidia.com/v1/models",
                                              {"Authorization": f"Bearer {key}"}).get("data", [])]
            pref = ("llama-4-maverick", "qwen3-vl", "qwen2.5-vl", "nemotron-nano-vl", "nemotron", "vision", "-vl", "multimodal", "gemma-3")
            pick = []
            for k in pref:
                pick += [i for i in ids if k in i.lower() and i not in pick and ("vl" in i.lower() or "vision" in i.lower()
                         or "multimodal" in i.lower() or "llama-4" in i.lower() or "gemma-3" in i.lower())]
            _NV.extend(pick[:4])
        except Exception as e:
            print("NVIDIA 모델 목록 실패:", short_err(e), flush=True)
        print("NVIDIA 판정 후보:", _NV, flush=True)
    return _NV


def judge_gemini(imgs):
    key = env("GEMINI_API_KEY", "GOOGLE_AI_API_KEY", "GOOGLE_API_KEY")
    if not key:
        raise RuntimeError("no gemini key")
    parts = [{"text": JUDGE_Q}] + [{"inline_data": {"mime_type": "image/jpeg", "data": b}} for b in imgs]
    last = None
    for model in gemini_text_models(key):
        try:
            j = post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                     {"contents": [{"parts": parts}]}, {"x-goog-api-key": key})
            return parse_json(j["candidates"][0]["content"]["parts"][0]["text"]), f"gemini:{model}"
        except Exception as e:
            last = short_err(e)
    raise RuntimeError(last)


def judge_nvidia(imgs):
    key = env("NVIDIA_API_KEY", "NVIDIA_NIM_API_KEY", "NGC_API_KEY")
    if not key:
        raise RuntimeError("no nvidia key")
    last = None
    for model in nvidia_vision_models(key):
        try:
            content = [{"type": "text", "text": JUDGE_Q}] + [
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b}"}} for b in imgs]
            j = post("https://integrate.api.nvidia.com/v1/chat/completions",
                     {"model": model, "messages": [{"role": "user", "content": content}], "max_tokens": 400, "temperature": 0.1},
                     {"Authorization": f"Bearer {key}"})
            return parse_json(j["choices"][0]["message"]["content"]), f"nvidia:{model}"
        except Exception as e:
            last = short_err(e)
    raise RuntimeError(last)


def judge_openai(imgs):
    key = env("OPENAI_API_KEY", "CHATGPT_API_KEY", "GPT_API_KEY")
    if not key:
        raise RuntimeError("no openai key")
    content = [{"type": "text", "text": JUDGE_Q}] + [
        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b}"}} for b in imgs]
    j = post("https://api.openai.com/v1/chat/completions",
             {"model": "gpt-4o", "messages": [{"role": "user", "content": content}], "max_tokens": 400},
             {"Authorization": f"Bearer {key}"})
    return parse_json(j["choices"][0]["message"]["content"]), "openai:gpt-4o"


def judge_all(out_dir):
    res = {}
    for jp in sorted(Path(out_dir).glob("*.jpg")):
        if "pixel" in jp.stem:
            continue
        imgs = crops_b64(jp)
        res[jp.stem] = []
        used = 0
        for fn in (judge_gemini, judge_nvidia, judge_openai):
            if used >= 2:
                break
            try:
                verdict, who = fn(imgs)
                res[jp.stem].append({"by": who, **verdict})
                used += 1
            except Exception as e:
                print(f"  {fn.__name__} 판정 실패: {short_err(e)}", flush=True)
        print(f"판정 {jp.stem}: {res[jp.stem]}", flush=True)
    return res


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    summary = {"made": make_test_images()}
    exe = su.ensure_engine(ROOT / "work" / "engine")
    if not list(INP.glob("*.png")):
        print("AI 시험 이미지를 못 만들어 공식 예제 사진으로 진행", flush=True)
        summary["made"] = {"fallback": "release input.jpg"}
        from PIL import Image
        for j in exe.parent.glob("input*.jpg"):
            Image.open(j).convert("RGB").save(INP / f"{j.stem}.png")
    gpu, gpus = su.detect_gpu(exe)
    summary["gpu"] = gpus
    summary["groundtruth"] = ground_truth(exe, gpu)
    if os.environ.get("CI_LIGHT"):
        summary["variant_judges"] = judge_variants()
        (OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), "utf-8")
        return 0
    t = time.time()
    su.main(["--root", str(ROOT), "--no-git"])
    summary["full_run_seconds"] = round(time.time() - t, 1)
    outs = sorted((ROOT / "out").glob("*"))
    rep = []
    for d in outs:
        if (d / "report.json").exists():
            rep = json.loads((d / "report.json").read_text("utf-8"))
    summary["report"] = rep
    ok_dir = [d for d in outs if not d.name.endswith("확인필요")]
    summary["judges"] = judge_all(ok_dir[-1]) if ok_dir else {}
    bad = [d for d in outs if d.name.endswith("확인필요")]
    if bad:
        summary["judges_flagged"] = judge_all(bad[-1])
    (OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), "utf-8")
    print("SUMMARY_JSON " + json.dumps(summary, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
