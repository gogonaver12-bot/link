"""첫 장면(훅)용 AI 영상 (9:16, 무음). 키·예산 없으면 None → 이미지/실사로 대체.
- gemini (기본): Gemini 영상 모델 — GEMINI_API_KEY, AI Studio 결제 연결 필요. (jarvis/geminivideo.py 방식 계승)
- higgsfield (선택): HF_API_KEY_ID + HF_API_KEY_SECRET, API 잔액에서 차감.
AI_VIDEO_PROVIDER 로 선택.
"""
import base64, json, os, time, urllib.error, urllib.request
from datetime import date
from pathlib import Path

BASE = "https://api.higgsfield.ai"
MODEL = "alibaba/wan-3.0/text-to-video"
LOG = Path(__file__).resolve().parent / "aivideo_log.json"
STYLE = ("vertical 9:16 cinematic shot, photorealistic, dynamic camera push-in, single clear subject, "
         "dramatic natural light, no text, no letters, no watermark")


def _auth():
    kid, sec = os.environ.get("HF_API_KEY_ID"), os.environ.get("HF_API_KEY_SECRET")
    if kid and sec:
        return f"Key {kid}:{sec}"
    if os.environ.get("HF_KEY"):
        return f"Key {os.environ['HF_KEY']}"
    return None


def _call(method, url, body=None):
    r = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None, method=method,
                               headers={"Authorization": _auth(), "Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=60) as f:
        return json.load(f)


def month_spent():
    rows = json.loads(LOG.read_text(encoding="utf-8")) if LOG.exists() else []
    m = date.today().isoformat()[:7]
    return sum(float(r.get("usd", 0)) for r in rows if r["date"][:7] == m)


GEMINI_API = "https://generativelanguage.googleapis.com/v1beta/interactions"
GEMINI_MODEL = os.environ.get("GEMINI_VIDEO_MODEL", "gemini-omni-1.2-flash")
GEMINI_USD_PER_SEC = 0.07  # 720p 기준(2026-11-16 확인값, jarvis/geminivideo.py)


def _log(usd, model, subject):
    rows = json.loads(LOG.read_text(encoding="utf-8")) if LOG.exists() else []
    rows.append({"date": date.today().isoformat(), "usd": usd, "model": model, "subject": subject[:80]})
    LOG.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")


def gemini_clip(subject, out_dir: Path, seconds=4):
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        return None
    budget = float(os.environ.get("AI_VIDEO_BUDGET", "5"))
    usd = round(seconds * GEMINI_USD_PER_SEC, 2)
    if month_spent() + usd > budget:
        print(f"  💸 이번 달 AI 영상 예산 ${budget} 초과 예정 → 건너뜀")
        return None
    body = {"model": GEMINI_MODEL, "input": f"{subject}. {STYLE}",
            "response_format": {"type": "video", "aspect_ratio": "9:16", "resolution": "720p", "duration": f"{seconds}s"}}
    req = urllib.request.Request(GEMINI_API, json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "x-goog-api-key": key})
    try:
        with urllib.request.urlopen(req, timeout=900) as r:
            reply = json.load(r)
    except urllib.error.HTTPError as e:
        print(f"  ⚠️ Gemini 영상 불가({e.code}) — AI Studio 결제 연결이 필요할 수 있어요")
        return None
    video = None
    for step in reply.get("steps", []):
        if step.get("type") == "model_output":
            video = next((c for c in step.get("content", []) if c.get("type") == "video" and c.get("data")), None) or video
    if not video:
        print("  ⚠️ Gemini 영상이 오지 않음(안전 필터 등)")
        return None
    out = out_dir / "ai_hook.mp4"
    out.write_bytes(base64.b64decode(video["data"]))
    _log(usd, GEMINI_MODEL, subject)
    print(f"  🎬 AI 훅 영상(Gemini) ${usd}, 이번 달 ${month_spent():.2f}/${budget}")
    return out


def hook_clip(subject, out_dir: Path, seconds=5):
    """예산 안에서만 생성. 반환: mp4 경로 또는 None."""
    if os.environ.get("AI_VIDEO", "0") != "1":
        return None
    if os.environ.get("AI_VIDEO_PROVIDER", "gemini") == "gemini":
        return gemini_clip(subject, out_dir)
    if not _auth():
        return None
    budget = float(os.environ.get("AI_VIDEO_BUDGET", "5"))
    body = {"prompt": f"{subject}. {STYLE}", "duration": seconds, "resolution": "720p",
            "aspect_ratio": "9:16", "generate_audio": False}
    try:
        usd = float(_call("POST", f"{BASE}/estimate/{MODEL}", body).get("usd", 0))
    except Exception:
        usd = 0.5  # 견적 실패 시 보수적으로 계산
    if month_spent() + usd > budget:
        print(f"  💸 이번 달 AI 영상 예산 ${budget} 초과 예정 → 건너뜀")
        return None
    sub = _call("POST", f"{BASE}/{MODEL}", body)
    status_url = sub.get("status_url") or f"{BASE}/requests/{sub['request_id']}/status"
    for _ in range(72):  # 최대 6분 대기
        s = _call("GET", status_url)
        if s.get("status") in ("completed", "failed", "nsfw", "canceled"):
            break
        time.sleep(5)
    url = (s.get("video") or {}).get("url")
    if s.get("status") != "completed" or not url:
        print(f"  ⚠️ AI 영상 실패({s.get('status')})")
        return None
    out = out_dir / "ai_hook.mp4"
    urllib.request.urlretrieve(url, out)
    _log(usd, MODEL, subject)
    print(f"  🎬 AI 훅 영상 생성 (${usd:.2f}, 이번 달 ${month_spent():.2f}/${budget})")
    return out


# ───────────────── Gemini Veo: 사진 → 움직이는 영상 (Gemini API, AI Studio 결제 연결 필요) ─────────────────
VEO_USD_PER_SEC = float(os.environ.get("VEO_USD_PER_SEC", "0.15"))  # 빠른 모델 기준 보수적 추정 — 실제 요금은 AI Studio 청구서 기준
_veo = {"model": None, "down": False}


def _veo_model(key):
    if _veo["model"] is None:
        req = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models?pageSize=200", headers={"x-goog-api-key": key})
        with urllib.request.urlopen(req, timeout=30) as r:
            ms = [m["name"] for m in json.load(r).get("models", [])
                  if "veo" in m["name"].lower() and "predictLongRunning" in m.get("supportedGenerationMethods", [])]
        ms.sort(key=lambda n: ("fast" not in n, "preview" in n, n))  # 빠르고 싼 안정판 먼저
        _veo["model"] = ms[0] if ms else ""
    return _veo["model"]


def speech_cut(clip: Path, audio_out: Path, pad=0.3):
    """Veo가 말한 영상: 말이 끝난 지점까지만 영상·소리를 잘라 같은 길이로 저장(8초를 다 쓰지 않게). 반환: 잘린 영상 경로."""
    import re, subprocess
    r = subprocess.run(["ffmpeg", "-i", str(clip), "-af", "silencedetect=n=-32dB:d=0.35", "-f", "null", "-"], capture_output=True, text=True)
    total = float((re.findall(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr) or [("0", "0", "8")])[0][2]) or 8.0
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    trailing = starts and (not ends or starts[-1] > ends[-1] or ends[-1] >= total - 0.25)  # 파일 끝까지 조용함(끝에서 silence_end가 찍힘)
    end = starts[-1] if trailing and starts[-1] > 0.8 else total  # 말이 끝난 뒤 조용한 부분부터 잘라냄
    cut = min(total, end + pad)
    out = clip.with_name(clip.stem + "-talk.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(clip), "-t", f"{cut:.2f}", "-an", "-c:v", "libx264", "-preset", "veryfast",
                    "-pix_fmt", "yuv420p", str(out)], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(clip), "-t", f"{cut:.2f}", "-vn", "-ac", "1", "-ar", "24000", str(audio_out)], check=True)
    return out


def veo_animate(img, prompt, out: Path, seconds=8, dialogue=None):
    """장면 사진(인물 참조 포함)을 Veo로 움직이는 영상으로. 예산·결제·한도 안 되면 None → 무료 영상 AI/사진 줌으로."""
    key = os.environ.get("GEMINI_API_KEY")
    if _veo["down"] or not key or os.environ.get("GEMINI_VIDEO", "1") != "1":
        return None
    out = Path(out)
    if out.exists():
        return out
    budget = float(os.environ.get("AI_VIDEO_BUDGET", "5"))
    usd = round(seconds * VEO_USD_PER_SEC, 2)
    if month_spent() + usd > budget:
        print(f"  💸 이번 달 Gemini 영상 예산 ${budget} 다 씀 → 무료 영상 AI로", flush=True)
        _veo["down"] = True
        return None
    try:
        model = _veo_model(key)
        if not model:
            raise RuntimeError("Veo 모델이 이 키에 안 보임")
        data = Path(img).read_bytes()
        mime = "image/jpeg" if str(img).lower().endswith((".jpg", ".jpeg")) else "image/png"
        if dialogue:  # 주인공이 직접 말하게: Veo가 대사 음성과 입 모양을 함께 만듦
            prompt = (prompt[:1200] + f' The character speaks this Korean line clearly with natural lip movement, then stays silent: "{dialogue}". '
                      "Synchronized speech audio only, no music, no narration.")
        body = {"instances": [{"prompt": prompt[:1500], "image": {"bytesBase64Encoded": base64.b64encode(data).decode(), "mimeType": mime}}],
                "parameters": {"aspectRatio": "9:16", "personGeneration": "allow_adult",
                               "negativePrompt": "text, subtitles, watermark, distorted face, extra fingers"}}
        hdr = {"Content-Type": "application/json", "x-goog-api-key": key}
        try:
            req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/{model}:predictLongRunning",
                                         json.dumps(body).encode(), headers=hdr, method="POST")
            with urllib.request.urlopen(req, timeout=60) as r:
                op = json.load(r)
        except urllib.error.HTTPError as e:
            if e.code != 400:
                raise
            body["parameters"].pop("personGeneration", None)  # 일부 모델·지역은 이 옵션을 안 받음
            req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/{model}:predictLongRunning",
                                         json.dumps(body).encode(), headers=hdr, method="POST")
            with urllib.request.urlopen(req, timeout=60) as r:
                op = json.load(r)
        for _ in range(60):  # 최대 약 10분
            time.sleep(10)
            with urllib.request.urlopen(urllib.request.Request(
                    f"https://generativelanguage.googleapis.com/v1beta/{op['name']}", headers={"x-goog-api-key": key}), timeout=30) as r:
                op = json.load(r)
            if op.get("done"):
                break
        if op.get("error") or not op.get("done"):
            raise RuntimeError(str(op.get("error") or "시간 초과")[:120])
        res = op.get("response", {})
        samples = (res.get("generateVideoResponse") or res).get("generatedSamples") or res.get("videos") or []
        uri = (samples[0].get("video") or {}).get("uri") if samples else None
        if not uri:
            raise RuntimeError("영상이 오지 않음(안전 필터 등)")
        with urllib.request.urlopen(urllib.request.Request(uri, headers={"x-goog-api-key": key}), timeout=120) as r:
            out.write_bytes(r.read())
        _log(usd, model.split("/")[-1], prompt)
        print(f"  🎬 Gemini Veo 영상 {out.name} (${usd}, 이번 달 ${month_spent():.2f}/${budget})", flush=True)
        return out
    except Exception as e:
        _veo["down"] = True  # 이번 실행에서는 더 부르지 않음
        code = getattr(e, "code", "")
        why = "AI Studio 결제 연결이 필요해요" if code in (429, 403, 400) else str(e)[:80]
        print(f"  ⚠️ Gemini Veo 불가({code or 'x'}) — {why} → 무료 영상 AI로", flush=True)
        return None


def _b64img(p):
    p = Path(p)
    return base64.b64encode(p.read_bytes()).decode(), ("image/jpeg" if p.suffix.lower() in (".jpg", ".jpeg") else "image/png")


def scene_clip(prompt, refs, out: Path, aspect="9:16", seconds=8):
    """Flow 자동 모드: Flow에 붙여넣던 장면 프롬프트 그대로 구글 영상 모델(API)로 생성 — 사람 손 없이.
    인물 사진(refs, 최대 3장)을 재료로 같은 얼굴 유지. 순서: Veo(predictLongRunning) → Gemini Omni(interactions).
    예산(AI_VIDEO_BUDGET)·결제 안 되면 None → 무료 영상 AI/그림으로."""
    key = os.environ.get("GEMINI_API_KEY")
    out = Path(out)
    if out.exists():
        return out
    if _veo["down"] or not key or os.environ.get("GEMINI_VIDEO", "1") != "1":
        return None
    budget = float(os.environ.get("AI_VIDEO_BUDGET", "5"))
    usd = round(seconds * max(VEO_USD_PER_SEC, GEMINI_USD_PER_SEC), 2)
    if month_spent() + usd > budget:
        print(f"  💸 이번 달 AI 영상 예산 ${budget} 다 씀 → 남은 장면은 무료 영상/그림", flush=True)
        _veo["down"] = True
        return None
    refs = [Path(r) for r in (refs or []) if r and Path(r).exists()][:3]
    hdr = {"Content-Type": "application/json", "x-goog-api-key": key}
    errs = []
    try:  # 1) Veo
        model = _veo_model(key)
    except Exception as e:
        model, errs = "", [f"모델 목록 {str(e)[:60]}"]
    if model:
        inst = {"prompt": prompt[:1800]}
        if refs:
            inst["referenceImages"] = [{"image": dict(zip(("bytesBase64Encoded", "mimeType"), _b64img(r))), "referenceType": "asset"} for r in refs]
        params = {"aspectRatio": aspect, "resolution": "720p", "personGeneration": "allow_adult",
                  "negativePrompt": "text, subtitles, watermark, distorted face, extra fingers"}
        tries = [(inst, params), (inst, {k: v for k, v in params.items() if k not in ("personGeneration", "resolution")})]
        if refs:  # 참조 사진 여러 장을 못 받는 모델이면: 첫 사진으로 시작하는 영상
            one = {"prompt": inst["prompt"], "image": dict(zip(("bytesBase64Encoded", "mimeType"), _b64img(refs[0])))}
            tries.append((one, {"aspectRatio": aspect}))
        for inst_i, par in tries:
            try:
                req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/{model}:predictLongRunning",
                                             json.dumps({"instances": [inst_i], "parameters": par}).encode(), headers=hdr, method="POST")
                with urllib.request.urlopen(req, timeout=60) as r:
                    op = json.load(r)
                for _ in range(72):  # 최대 약 12분
                    time.sleep(10)
                    with urllib.request.urlopen(urllib.request.Request(
                            f"https://generativelanguage.googleapis.com/v1beta/{op['name']}", headers={"x-goog-api-key": key}), timeout=30) as r:
                        op = json.load(r)
                    if op.get("done"):
                        break
                res = op.get("response", {})
                samples = (res.get("generateVideoResponse") or res).get("generatedSamples") or res.get("videos") or []
                uri = (samples[0].get("video") or {}).get("uri") if samples else None
                if not uri:
                    raise RuntimeError(str(op.get("error") or "영상이 오지 않음(안전 필터 등)")[:100])
                with urllib.request.urlopen(urllib.request.Request(uri, headers={"x-goog-api-key": key}), timeout=180) as r:
                    out.write_bytes(r.read())
                _log(usd, model.split("/")[-1], prompt)
                print(f"  🎬 Flow 자동(Veo) {out.name} (${usd}, 이번 달 ${month_spent():.2f}/${budget})", flush=True)
                return out
            except urllib.error.HTTPError as e:
                errs.append(f"Veo {e.code}")
                if e.code in (401, 403, 429):
                    break
            except Exception as e:
                errs.append(f"Veo {str(e)[:60]}")
                break
    # 2) Gemini Omni (Veo 후속 모델, interactions API)
    parts = [{"type": "text", "text": prompt[:1800]}] + [
        {"type": "image", "data": d, "mime_type": m} for d, m in (_b64img(r) for r in refs)]
    for inp in ([parts] if refs else []) + [prompt[:1800]]:
        body = {"model": GEMINI_MODEL, "input": inp,
                "response_format": {"type": "video", "aspect_ratio": aspect, "resolution": "720p", "duration": f"{seconds}s"}}
        try:
            req = urllib.request.Request(GEMINI_API, json.dumps(body).encode(), method="POST", headers=hdr)
            with urllib.request.urlopen(req, timeout=900) as r:
                reply = json.load(r)
            video = None
            for step in reply.get("steps", []):
                if step.get("type") == "model_output":
                    video = next((c for c in step.get("content", []) if c.get("type") == "video" and c.get("data")), None) or video
            if not video:
                errs.append("Omni 영상 없음")
                continue
            out.write_bytes(base64.b64decode(video["data"]))
            _log(usd, GEMINI_MODEL, prompt)
            print(f"  🎬 Flow 자동(Gemini Omni) {out.name} (${usd}, 이번 달 ${month_spent():.2f}/${budget})", flush=True)
            return out
        except urllib.error.HTTPError as e:
            errs.append(f"Omni {e.code}")
            if e.code in (401, 403, 429):
                break
        except Exception as e:
            errs.append(f"Omni {str(e)[:60]}")
    _veo["down"] = True
    print(f"  ⚠️ Flow 자동 모드 불가({', '.join(errs)[:120]}) — AI Studio 결제 연결이 필요할 수 있어요 → 무료 영상/그림", flush=True)
    return None
