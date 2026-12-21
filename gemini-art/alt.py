"""Gemini key has no image quota, so try the other image AIs whose keys are in this repo's secrets (user approved 2026-12-22).
Every success is saved; keys are never printed."""
import base64, json, os, time, urllib.parse, urllib.request, urllib.error
import importlib.util
spec = importlib.util.spec_from_file_location("g", os.path.join(os.path.dirname(__file__), "gen_prompts.py"))
g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
OUT = os.path.join(os.path.dirname(__file__), "out"); os.makedirs(OUT, exist_ok=True)

def req(url, body=None, headers=None, method=None, timeout=240, raw=False):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(url, data=data, method=method or ("POST" if data else "GET"),
                               headers={**({"Content-Type": "application/json"} if data else {}), "User-Agent": "link-gemini-art/1.0", **(headers or {})})
    try:
        with urllib.request.urlopen(r, timeout=timeout) as res:
            b = res.read(); return res.status, (b if raw else json.loads(b))
    except urllib.error.HTTPError as e:
        return e.code, {"error": e.read()[:240].decode("utf8", "ignore")}
    except Exception as e:
        return 0, {"error": str(e)[:200]}

def env(k): return os.environ.get(k, "").strip()
def isimg(b): return isinstance(b, (bytes, bytearray)) and (b[:3] == b"\xff\xd8\xff" or b[:4] == b"\x89PNG" or b[8:12] == b"WEBP")

def xai(p):
    k = env("XAI_API_KEY")
    if not k: return None, "no key"
    for m in ("grok-imagine-image", "grok-2-image-1212", "grok-2-image"):
        st, js = req("https://api.x.ai/v1/images/generations", {"model": m, "prompt": p, "n": 1, "response_format": "b64_json"}, {"Authorization": "Bearer " + k})
        if st == 200 and js.get("data"): return base64.b64decode(js["data"][0]["b64_json"]), m
        print("  xai", m, st, str(js.get("error"))[:140])
    return None, "fail"

def together(p):
    k = env("TOGETHER_API_KEY")
    if not k: return None, "no key"
    for m in ("black-forest-labs/FLUX.1.1-pro", "black-forest-labs/FLUX.1-dev", "black-forest-labs/FLUX.1-schnell-Free", "black-forest-labs/FLUX.1-schnell"):
        body = {"model": m, "prompt": p, "width": 1792, "height": 1008, "n": 1, "response_format": "b64_json"}
        if "dev" in m: body["steps"] = 28
        if "schnell" in m: body["steps"] = 4
        st, js = req("https://api.together.xyz/v1/images/generations", body, {"Authorization": "Bearer " + k})
        if st == 200 and js.get("data"):
            d = js["data"][0]
            if d.get("b64_json"): return base64.b64decode(d["b64_json"]), m
            if d.get("url"):
                s2, b = req(d["url"], raw=True)
                if isimg(b): return b, m
        print("  together", m, st, str(js.get("error"))[:140])
    return None, "fail"

def dashscope(p):
    k = env("DASHSCOPE_API_KEY")
    if not k: return None, "no key"
    for host in ("https://dashscope-intl.aliyuncs.com", "https://dashscope.aliyuncs.com"):
        for m, size in (("qwen-image-plus", "1664*928"), ("wan2.2-t2i-plus", "1920*1080"), ("qwen-image", "1664*928")):
            st, js = req(host + "/api/v1/services/aigc/text2image/image-synthesis",
                         {"model": m, "input": {"prompt": p[:780]}, "parameters": {"size": size, "n": 1, "prompt_extend": False, "watermark": False}},
                         {"Authorization": "Bearer " + k, "X-DashScope-Async": "enable"})
            if st != 200:
                print("  dashscope", host[8:20], m, st, str(js.get("error"))[:140])
                if st in (401, 403): break
                continue
            tid = js.get("output", {}).get("task_id")
            for _ in range(60):
                time.sleep(5)
                s2, t = req(host + f"/api/v1/tasks/{tid}", headers={"Authorization": "Bearer " + k})
                stt = t.get("output", {}).get("task_status")
                if stt == "SUCCEEDED":
                    url = t["output"]["results"][0].get("url")
                    s3, b = req(url, raw=True)
                    if isimg(b): return b, m
                    break
                if stt in ("FAILED", "CANCELED", "UNKNOWN"): print("  dashscope task", stt, str(t.get("output"))[:140]); break
    return None, "fail"

def hf(p):
    k = env("HF_TOKEN") or env("HUGGINGFACE_TOKEN")
    if not k: return None, "no key"
    for m in ("black-forest-labs/FLUX.1-dev", "black-forest-labs/FLUX.1-schnell"):
        st, b = req(f"https://router.huggingface.co/hf-inference/models/{m}",
                    {"inputs": p, "parameters": {"width": 1344, "height": 768}}, {"Authorization": "Bearer " + k, "Accept": "image/png"}, raw=True)
        if st == 200 and isimg(b): return b, m
        print("  hf", m, st, (b.get("error") if isinstance(b, dict) else "")[:140])
    return None, "fail"

def pollinations(p):
    tok = env("POLLINATIONS_TOKEN")
    q = urllib.parse.urlencode({"width": 1920, "height": 1080, "seed": 11, "model": "flux", "nologo": "true", "private": "true", "enhance": "false"})
    url = f"https://image.pollinations.ai/prompt/{urllib.parse.quote(p[:900])}?{q}"
    for k in range(3):
        st, b = req(url, headers={"Authorization": f"Bearer {tok}"} if tok else {}, raw=True, timeout=200)
        if st == 200 and isimg(b): return b, "pollinations flux"
        print("  pollinations", st); time.sleep(40)
    return None, "fail"

log = {}
ONLY = os.environ.get("ONLY", "")
for tag in ("ink", "storm", "dawn"):
    p = g.PROMPTS[tag]
    for name, fn in (("dashscope", dashscope), ("xai", xai), ("together", together), ("hf", hf), ("pollinations", pollinations)):
        if ONLY and name != ONLY: continue
        b, m = fn(p)
        print(tag, name, "->", "ok " + m if b else m)
        if b:
            ext = "png" if b[:4] == b"\x89PNG" else ("webp" if b[8:12] == b"WEBP" else "jpg")
            open(os.path.join(OUT, f"{tag}_{name}.{ext}"), "wb").write(b)
            log[f"{tag}_{name}"] = {"model": m, "bytes": len(b)}
json.dump(log, open(os.path.join(OUT, "alt_log.json"), "w"), indent=1)
print(json.dumps(log))
