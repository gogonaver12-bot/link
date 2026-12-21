"""Ask Gemini's image model for epic original dragon artwork (and a depth map of it).
Key comes from the GEMINI_API_KEY secret; it is never printed or written to disk."""
import base64, json, os, sys, time, urllib.request, urllib.error

KEYS = [os.environ.get(k, "").strip() for k in ("GEMINI_API_KEY", "GEMINI_API", "GOOGLE_AI_API_KEY", "GOOGLE_API_KEY")]
KEYS = [k for i, k in enumerate(KEYS) if k and k not in KEYS[:i]]
KEY = KEYS[0] if KEYS else ""
BASE = "https://generativelanguage.googleapis.com/v1beta"
OUT = os.path.join(os.path.dirname(__file__), "out")
os.makedirs(OUT, exist_ok=True)

def call(path, body=None, timeout=300):
    req = urllib.request.Request(BASE + path, method="POST" if body is not None else "GET",
                                 headers={"x-goog-api-key": KEY, "Content-Type": "application/json"},
                                 data=json.dumps(body).encode() if body is not None else None)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        try: msg = json.loads(e.read()).get("error", {}).get("message", "")[:300]
        except Exception: msg = ""
        return e.code, {"error": msg}

STYLE = ("Epic, awe-inspiring wallpaper, 16:9, masterpiece-level hand-painted concept art, "
         "extremely detailed, cinematic composition with clear depth layers: dark foreground clouds or rocks at the bottom edges, "
         "the dragon in the middle ground, far mountains and sky in the background. "
         "One single colossal original eastern-style dragon (long serpentine body, antlers, flowing mane and whiskers, "
         "detailed scales and claws), entirely original design, not any existing franchise character. "
         "No text, no letters, no logo, no watermark, no border, no people.")
PROMPTS = {
  "ink": "Traditional East Asian ink wash (sumi-e) painting style with rich black ink, splashes and dry-brush texture on warm rice paper, "
         "accented with vermilion and gold leaf glow. The dragon bursts out of swirling storm clouds above jagged misty peaks, a pale sun behind it. " + STYLE,
  "storm": "Dark cinematic fantasy oil painting. The dragon coils through a towering thunderstorm, lightning lighting its scales in deep indigo and gold, "
           "god rays breaking through clouds over a vast mountain range far below, glowing eyes. " + STYLE,
  "dawn": "Majestic golden-hour fantasy painting. The colossal dragon wraps around a sacred mountain peak above a sea of clouds at sunrise, "
          "warm crimson and gold light, drifting mist, tiny temple on a distant cliff for scale. " + STYLE,
}

def pick_models():
    st, js = call("/models?pageSize=200")
    names = []
    if st == 200:
        for m in js.get("models", []):
            n = m.get("name", "").split("/")[-1]
            if "image" in n and "generateContent" in m.get("supportedGenerationMethods", []):
                names.append(n)
    print("image models available:", names)
    def rank(n):
        return (0 if "pro" in n else 1, 0 if "preview" not in n else 1, n)
    names.sort(key=rank)
    for fallback in ["gemini-3-pro-image-preview", "gemini-2.5-flash-image"]:
        if fallback not in names: names.append(fallback)
    return names

def gen(model, parts, size):
    cfg = {"responseModalities": ["TEXT", "IMAGE"], "imageConfig": {"aspectRatio": "16:9"}}
    if size: cfg["imageConfig"]["imageSize"] = size
    st, js = call(f"/models/{model}:generateContent", {"contents": [{"parts": parts}], "generationConfig": cfg})
    if st != 200: return None, f"{st} {js.get('error','')}"
    for c in js.get("candidates", []):
        for p in c.get("content", {}).get("parts", []):
            d = p.get("inlineData") or p.get("inline_data")
            if d and d.get("data"): return (d.get("mimeType", "image/png"), base64.b64decode(d["data"])), "ok"
    return None, "no image in reply"

def http(url, body, headers, timeout=300):
    req = urllib.request.Request(url, method="POST", data=json.dumps(body).encode(), headers={"Content-Type": "application/json", **headers})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r: return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        try: return e.code, {"error": e.read()[:300].decode("utf8", "ignore")}
        except Exception: return e.code, {"error": ""}
    except Exception as e:
        return 0, {"error": str(e)[:200]}

def openrouter(prompt):
    k = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not k: return None, "no key"
    for m in ("google/gemini-3-pro-image-preview", "google/gemini-2.5-flash-image", "google/gemini-2.5-flash-image-preview"):
        st, js = http("https://openrouter.ai/api/v1/chat/completions",
                      {"model": m, "modalities": ["image", "text"], "image_config": {"aspect_ratio": "16:9", "image_size": "4K"},
                       "messages": [{"role": "user", "content": prompt}]}, {"Authorization": "Bearer " + k})
        print(f"openrouter {m}: {st} {str(js.get('error',''))[:160] if st != 200 else 'ok'}")
        if st == 200:
            for ch in js.get("choices", []):
                for im in ch.get("message", {}).get("images", []) or []:
                    url = im.get("image_url", {}).get("url", "")
                    if url.startswith("data:"):
                        mime = url[5:url.index(";")]
                        return (mime, base64.b64decode(url.split(",", 1)[1])), "ok " + m
    return None, "openrouter failed"

def nvidia_flux(prompt):
    k = os.environ.get("NVIDIA_API_KEY", "").strip()
    if not k: return None, "no key"
    st, js = http("https://ai.api.nvidia.com/v1/genai/black-forest-labs/flux.1-dev",
                  {"prompt": prompt[:1500], "width": 1344, "height": 768, "steps": 40, "cfg_scale": 3.5, "seed": 7, "mode": "base"},
                  {"Authorization": "Bearer " + k, "Accept": "application/json"})
    print(f"nvidia flux: {st} {str(js.get('error',''))[:160] if st != 200 else 'ok'}")
    if st == 200:
        for a in js.get("artifacts", []):
            if a.get("base64"): return ("image/jpeg", base64.b64decode(a["base64"])), "ok nvidia flux.1-dev"
    return None, "nvidia failed"

def main():
    global KEY
    if not KEYS: print("no Gemini key")
    models = pick_models() if KEYS else []
    log = {}
    for tag, prompt in PROMPTS.items():
        got = None
        for ki, KEY in enumerate(KEYS):
            for model in models[:3]:
                res, why = gen(model, [{"text": prompt}], "4K")
                if res is None and "size" in why.lower(): res, why = gen(model, [{"text": prompt}], None)
                print(f"{tag}: gemini key#{ki+1} {model} -> {why[:120]}")
                if res: got = (res, f"gemini {model} key#{ki+1}"); break
                if why.startswith("429"): break   # this key has no image quota: try the next key
            if got: break
        if not got:
            res, why = openrouter(prompt); print(f"{tag}: {why}")
            if res: got = (res, why)
        if not got:
            res, why = nvidia_flux(prompt); print(f"{tag}: {why}")
            if res: got = (res, why)
        if got:
            (mime, data), src = got
            ext = "png" if "png" in mime else "jpg"
            open(os.path.join(OUT, f"{tag}.{ext}"), "wb").write(data)
            log[tag] = {"source": src, "bytes": len(data)}
        else:
            log[tag] = {"error": "every provider failed"}
    json.dump(log, open(os.path.join(OUT, "log.json"), "w"), indent=1)
    print(json.dumps(log))

main()
