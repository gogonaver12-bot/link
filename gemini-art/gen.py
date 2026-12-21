"""Ask Gemini's image model for epic original dragon artwork (and a depth map of it).
Key comes from the GEMINI_API_KEY secret; it is never printed or written to disk."""
import base64, json, os, sys, time, urllib.request, urllib.error

KEY = os.environ.get("GEMINI_API_KEY", "").strip()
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

def main():
    if not KEY: sys.exit("GEMINI_API_KEY secret is empty")
    models = pick_models()
    log = {}
    for tag, prompt in PROMPTS.items():
        done = False
        for model in models:
            for size in ("4K", "2K", None):
                res, why = gen(model, [{"text": prompt}], size)
                print(f"{tag}: {model} size={size} -> {why}")
                if res:
                    mime, data = res
                    ext = "png" if "png" in mime else "jpg"
                    p = os.path.join(OUT, f"{tag}.{ext}")
                    open(p, "wb").write(data)
                    log[tag] = {"model": model, "size": size, "bytes": len(data)}
                    # depth map of the same picture, for the parallax wallpaper
                    dres, dwhy = gen(model, [{"inlineData": {"mimeType": mime, "data": base64.b64encode(data).decode()}},
                        {"text": "Create a precise grayscale depth map of this exact image, same framing and same aspect ratio. "
                                 "Nearest objects pure white, farthest sky black, smooth gradients inside each object, sharp edges at object borders. "
                                 "Output only the depth map image."}], size)
                    print(f"{tag} depth: {dwhy}")
                    if dres: open(os.path.join(OUT, f"{tag}_depth.png"), "wb").write(dres[1])
                    done = True
                    break
                if why.startswith("4") and "imageSize" not in why and "size" not in why.lower() and size == "4K":
                    break  # model refused for another reason: try next model
            if done: break
        if not done: log[tag] = {"error": "all models failed"}
    json.dump(log, open(os.path.join(OUT, "log.json"), "w"), indent=1)
    print(json.dumps(log))

main()
