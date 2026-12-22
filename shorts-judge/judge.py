"""다른 AI로 화면 퀄리티 교차 점검. 영상마다 8장 모아 한 장으로 만들어 점수(1~10)를 받는다.
Gemini 먼저, 한도(429)·오류면 OpenAI로 넘김(민님 12-22 '한도막히면 다른 AI로'). 키는 Actions secrets."""
import base64, json, os, subprocess, sys, time, urllib.request
from pathlib import Path

PROMPT = ("You are a strict YouTube Shorts art director. The image is a contact sheet of 8 frames (in time order) from one vertical "
          "Roblox-style story short made with code-rendered blocky 3D characters. Score 1-10 each: composition, lighting_color, "
          "character_expression, environment_detail, caption_readability, looks_professional (as good as top Roblox story channels). "
          "Then give the 3 most important concrete fixes. Reply ONLY JSON: {\"scores\":{...},\"fixes\":[...]}")

def sheet(mp4, out):
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", mp4]))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mp4, "-vf", f"fps=8/{dur:.2f},scale=270:480,tile=4x2", "-frames:v", "1", out], check=True)

def gemini(img):
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_AI_API_KEY")
    if not key:
        raise RuntimeError("no gemini key")
    lst = json.load(urllib.request.urlopen(f"https://generativelanguage.googleapis.com/v1beta/models?key={key}&pageSize=200", timeout=30))
    names = [m["name"].split("/")[-1] for m in lst.get("models", []) if "generateContent" in m.get("supportedGenerationMethods", [])]
    names = [n for n in names if "flash" in n and not any(b in n for b in ("tts", "image", "audio", "live", "embedding"))]
    names.sort(key=lambda n: ("lite" in n, "preview" in n, n), reverse=False)
    print("gemini 후보:", names[:5])
    for model in names[:4]:
        body = {"contents": [{"parts": [{"text": PROMPT}, {"inline_data": {"mime_type": "image/jpeg", "data": img}}]}],
                "generationConfig": {"responseMimeType": "application/json"}}
        req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}",
                                     data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
        try:
            r = json.load(urllib.request.urlopen(req, timeout=90))
            return model, r["candidates"][0]["content"]["parts"][0]["text"]
        except Exception as e:
            print("gemini", model, "실패:", str(e)[:120]); time.sleep(12)
    raise RuntimeError("gemini all failed")

def _chat(url, key, model, img, extra=None):
    body = {"model": model, "max_tokens": 800,
            "messages": [{"role": "user", "content": [{"type": "text", "text": PROMPT},
                                                       {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + img}}]}]}
    body.update(extra or {})
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "Authorization": "Bearer " + key})
    t = json.load(urllib.request.urlopen(req, timeout=120))["choices"][0]["message"]["content"]
    return t[t.find("{"):t.rfind("}") + 1]

def openai(img):
    err = None
    for name in ("OPENAI_API_KEY", "GPT_API_KEY", "CHATGPT_API_KEY"):
        key = (os.environ.get(name) or "").strip()
        if not key:
            continue
        try:
            return "openai:gpt-4o-mini", _chat("https://api.openai.com/v1/chat/completions", key, "gpt-4o-mini", img)
        except Exception as e:
            err = e; print("openai", name, "실패:", str(e)[:100])
    raise RuntimeError(f"openai all failed {err}")

def groq(img):
    key = (os.environ.get("GROQ_API_KEY") or "").strip()
    if not key:
        raise RuntimeError("no groq key")
    m = "meta-llama/llama-4-scout-17b-16e-instruct"
    return "groq:" + m, _chat("https://api.groq.com/openai/v1/chat/completions", key, m, img)

def openrouter(img):
    key = (os.environ.get("OPENROUTER_API_KEY") or "").strip()
    if not key:
        raise RuntimeError("no openrouter key")
    for m in ("google/gemma-3-27b-it:free", "meta-llama/llama-4-maverick:free", "qwen/qwen2.5-vl-72b-instruct:free"):
        try:
            return "openrouter:" + m, _chat("https://openrouter.ai/api/v1/chat/completions", key, m, img)
        except Exception as e:
            print("openrouter", m, "실패:", str(e)[:100])
    raise RuntimeError("openrouter all failed")

def nvidia(img):
    key = (os.environ.get("NVIDIA_API_KEY") or "").strip()
    if not key:
        raise RuntimeError("no nvidia key")
    ms = json.load(urllib.request.urlopen(urllib.request.Request("https://integrate.api.nvidia.com/v1/models",
                                                                 headers={"Authorization": "Bearer " + key}), timeout=30))
    cand = [m["id"] for m in ms.get("data", []) if any(w in m["id"] for w in ("vision", "llama-4", "-vl", "multimodal")) and "embed" not in m["id"]]
    print("nvidia 후보:", cand[:6])
    model = cand[0] if cand else "meta/llama-4-maverick-17b-128e-instruct"
    return "nvidia:" + model, _chat("https://integrate.api.nvidia.com/v1/chat/completions", key, model, img)

def main():
    items = json.loads(Path(sys.argv[1]).read_text())
    res = {}
    for name in items:
        mp4 = f"media/shorts/{name}.mp4"
        sheet(mp4, f"/tmp/{name}.jpg")
        img = base64.b64encode(open(f"/tmp/{name}.jpg", "rb").read()).decode()
        for fn in (gemini, groq, nvidia, openrouter, openai):
            try:
                model, txt = fn(img); res[name] = {"model": model, **json.loads(txt)}; break
            except Exception as e:
                print(fn.__name__, "실패:", str(e)[:160]); res[name] = {"error": str(e)[:200]}
        print(name, json.dumps(res[name], ensure_ascii=False))
    print("JUDGE_RESULT " + json.dumps(res, ensure_ascii=False))

if __name__ == "__main__":
    main()
