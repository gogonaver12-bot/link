"""시네마틱 다큐 영상 — 주제 한 줄 → AI 대본 → 한국어 음성(edge-tts) → 카메라가 카드 보드를 훑는 영상 → 앱 '영상확인'.

엔진: .claude/skills/cinematic-film (MIT, Moh4696/cinematic-skill). 사진·유료 API 없이 코드로만 그림.
필요: pip install skia-python numpy pillow, ffmpeg, libegl1 (리눅스).
"""
import asyncio
import json
import os
import shutil
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / ".claude" / "skills" / "cinematic-film" / "scripts"
WORK = ROOT / "workspace" / "films"
FONT_BOLD = ROOT / "shorts_factory" / "assets" / "BlackHanSans.ttf"
FONT_BODY = ROOT / "data" / "cache" / "fonts" / "NotoSansKR.ttf"
FONT_BODY_URL = "https://raw.githubusercontent.com/google/fonts/main/ofl/notosanskr/NotoSansKR%5Bwght%5D.ttf"  # OFL
SIZES = {"16:9": "1280x720", "9:16": "720x1280"}
LOOKS = ("studio", "charcoal", "blueprint", "night", "paper")
ACCENT = {"studio": (198, 92, 46), "charcoal": (230, 180, 70), "blueprint": (240, 240, 230),
          "night": (90, 200, 255), "paper": (180, 40, 40)}

PROMPT = """주제: {topic}

이 주제로 {sec}초 안팎의 한국어 내레이션 다큐 영상 대본을 써라. 얼굴 없는 유튜브 채널용.
규칙:
- lines 는 {n}개. 1번은 3초 안에 붙잡는 훅(질문·반전·숫자), 마지막은 한 문장 결론.
- text: 실제로 읽을 문장, 한 줄 45자 이내, 숫자는 한글로 읽히게(예: 이백 도).
- typed: 화면 카드 제목, 8자 이내 핵심어. body: 카드 설명 18자 이내.
- 숫자가 핵심인 줄은 number(정수)와 unit(예: %, 만 명, 년)을 넣는다. 없으면 생략.
- 지어낸 통계·인용 금지. 확실하지 않으면 숫자를 쓰지 않는다.
JSON만 출력: {{"title": "영상 제목(20자 이내)", "lines": [{{"text": "", "typed": "", "body": "", "number": 0, "unit": ""}}]}}"""


def _run(cmd, cwd=None):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, cwd=cwd)
    if r.returncode:
        raise RuntimeError(f"{Path(str(cmd[1])).name if len(cmd) > 1 else cmd[0]} 실패: {(r.stderr or r.stdout)[-400:]}")
    return r.stdout


def slug(text):
    s = re.sub(r"[^0-9A-Za-z가-힣]+", "-", text).strip("-")[:30]
    return s or "film"


def clean(raw, n_max=8):
    """AI 대본 검사·정리 → {'title', 'lines'}; 쓸 수 없으면 ValueError."""
    lines = []
    for x in (raw or {}).get("lines", [])[:n_max]:
        text = str(x.get("text", "")).strip()
        if not text:
            continue
        num = x.get("number")
        lines.append({"text": text[:80], "typed": str(x.get("typed", "")).strip()[:12],
                      "body": str(x.get("body", "")).strip()[:28],
                      "number": int(num) if isinstance(num, (int, float)) and num else None,
                      "unit": str(x.get("unit", "") or "").strip()[:6]})
    if len(lines) < 3:
        raise ValueError("대본 줄이 3개보다 적음")
    title = str(raw.get("title", "")).strip()[:30] or lines[0]["typed"] or "다큐"
    return {"title": title, "lines": lines}


def write_script(topic, sec=60):
    from . import providers
    from .story import parse
    n = max(5, min(8, round(sec / 9)))
    prompt = PROMPT.format(topic=topic, sec=sec, n=n)
    system = "너는 조회수 높은 얼굴 없는 다큐 채널 작가다. JSON만 출력한다."
    try:
        text, _ = providers.complete(prompt, system=system, agent="film")
        return clean(parse(text))
    except Exception as first:
        try:
            return clean(providers.json_complete(system, prompt, {"type": "object"}, agent="film_json"))
        except Exception as e:
            raise RuntimeError(f"대본을 받지 못함: {str(first)[:80]} / {str(e)[:80]}")


def script_json(s):
    """엔진용 script.json: 첫 줄=오프닝, 중간=본문, 마지막=마무리."""
    L = s["lines"]
    row = lambda i, x: {"id": i + 1, "text": x["text"], "spoken": x["text"], "hero": x["typed"] or "card", "typed": x["typed"]}
    takes = [{"take": "T01_open", "lines": [dict(row(0, L[0]), gap_after=0.8)]},
             {"take": "T02_body", "lines": [row(i, x) for i, x in enumerate(L[1:-1], 1)]},
             {"take": "T03_close", "lines": [row(len(L) - 1, L[-1])]}]
    return {"title": s["title"], "takes": takes, "fact_notes": []}


def scene_py(s, aspect="16:9", look="studio"):
    """카드 보드 장면 코드(가로: 한 줄로, 세로: 위아래로). 데이터는 코드 안에 JSON으로 박는다."""
    cards = [{"line": i + 1, "title": x["typed"] or f"#{i}", "body": x["body"], "number": x["number"], "unit": x["unit"]}
             for i, x in enumerate(s["lines"][1:-1], 1)]
    data = json.dumps({"title": s["title"], "cards": cards, "close": s["lines"][-1]["typed"],
                       "n": len(s["lines"]), "vertical": aspect == "9:16", "look": look,
                       "accent": ACCENT.get(look, ACCENT["studio"])}, ensure_ascii=False)
    return f'''"""자동 생성: mother/film.py — 카드 보드 다큐."""
import json
from engine import BigText, Card, Counter, Film, PenMark, Route

D = json.loads({data!r})
ACCENT = tuple(D["accent"])
INK = (34, 32, 30) if D["look"] in ("studio", "paper") else (240, 236, 228)
CW, CH = 3200, 1800
STEP = 2600 if D["vertical"] else 4400


def pos(i):
    return (0, i * STEP) if D["vertical"] else (i * STEP, 0)


def build_film(doc):
    L, E = doc.L, doc.E
    film = Film(doc.duration, fps=30, look=D["look"])
    k = len(D["cards"])
    last = pos(k - 1)
    mx, my = last[0] / 2, last[1] / 2
    ty = -2300 if not D["vertical"] else -2400
    film.add(BigText(D["title"], mx if not D["vertical"] else 0, ty, 620, L(1) - 0.1, rgb=INK, shadow=False, grunge=False, type_on=0.7))
    film.add(PenMark("underline", mx if not D["vertical"] else 0, ty + 260, 4200, 60, t_in=L(1) + 0.8, dur=0.5, width=34, rgb=ACCENT))
    for i, c in enumerate(D["cards"]):
        x, y = pos(i)
        film.add(Card(x, y, CW, CH, L(c["line"]) + 0.05, title=c["title"], lines=[c["body"]] if c["body"] else [],
                      accent=ACCENT, title_size=300, body_size=150))
        if c["number"]:
            film.add(Counter(x, y + CH / 2 + 380, 520, c["number"], L(c["line"]) + 0.6, dur=1.0, suffix=c["unit"] or "",
                             caption=None, rgb=ACCENT))
        if i:
            a, b = pos(i - 1), (x, y)
            if D["vertical"]:
                film.add(Route((a[0], a[1] + CH / 2 + 80), (b[0], b[1] - CH / 2 - 80), t_in=L(c["line"]) - 0.2, dur=0.5, bend=0.3, width=24, rgb=INK))
            else:
                film.add(Route((a[0] + CW / 2 + 80, a[1]), (b[0] - CW / 2 - 80, b[1]), t_in=L(c["line"]) - 0.2, dur=0.5, bend=-0.3, width=24, rgb=INK))
    if D["close"]:
        film.add(BigText(D["close"], mx, my + (2300 if not D["vertical"] else 0) + (0 if not D["vertical"] else last[1] / 2 + 2300),
                         520, L(D["n"]) + 0.3, rgb=ACCENT, shadow=False, grunge=False))
    z_card, z_wide = (0.62, 0.34) if not D["vertical"] else (0.62, 0.4)
    film.shot(0.0, mx if not D["vertical"] else 0, ty + 50, 0.85 if D["vertical"] else 0.5)
    film.shot(E(1) + 0.3, mx, (ty + 1200) if not D["vertical"] else ty + 1800, z_wide)
    for i, c in enumerate(D["cards"]):
        x, y = pos(i)
        film.shot(L(c["line"]) + 0.45, x, y + 350, z_card, rot=-0.4 if i % 2 else 0.4)
        film.shot(E(c["line"]) - 0.1, x + 250, y + 450, z_card - 0.04)
    span = max(abs(last[0]), abs(last[1])) + 6000
    film.shot(L(D["n"]) + 0.6, mx, my, max(0.12, min(0.3, 9000 / span)))
    film.shot(film.duration, mx, my + 200, max(0.1, min(0.25, 8000 / span)), radius=20000, strength=0.1)
    return film
'''


def fonts(proj):
    """한글 글꼴: 굵은 제목=Black Han Sans, 본문=Noto Sans KR(처음 한 번 내려받아 캐시)."""
    d = proj / "fonts"
    d.mkdir(parents=True, exist_ok=True)
    if not FONT_BODY.exists():
        FONT_BODY.parent.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(FONT_BODY_URL, headers={"User-Agent": "link-film/1.0"})
        with urllib.request.urlopen(req, timeout=120) as r:
            FONT_BODY.write_bytes(r.read())
    for role in ("cond", "label"):
        (d / f"{role}.ttf").write_bytes(FONT_BOLD.read_bytes())
    for role in ("serif", "labelm", "mono", "hand"):
        (d / f"{role}.ttf").write_bytes(FONT_BODY.read_bytes())


def supertonic(cfg, texts, outs):
    """영상 공장 ko_tts_worker.py(Supertonic 3, 로컬·OpenRAIL-M 상업 가능) 한 번 호출로 모든 줄 합성."""
    job = {"model_dir": cfg["model_dir"], "voice": cfg.get("voice", "M3"), "speed": float(cfg.get("speed", 1.0)), "steps": 8,
           "lines": [{"text": t, "out": str(o)} for t, o in zip(texts, outs)]}
    jp = Path(outs[0]).with_name("tts_job.json")
    jp.write_text(json.dumps(job, ensure_ascii=False), encoding="utf-8")
    r = subprocess.run([cfg["python"], "-I", cfg["worker"], str(jp)], capture_output=True, text=True, timeout=900)
    if r.returncode or not all(Path(o).exists() for o in outs):
        raise RuntimeError(f"Supertonic 실패: {(r.stderr or r.stdout)[-300:]}")


def voice(proj, s, spec="ko-KR-InJoonNeural", rate="+5%"):
    """줄마다 음성 → audio/lines/segNN.wav + segments.json (split_takes.py 출력 형식).
    우선순위: FILM_SUPERTONIC(PC 영상 공장) → FILM_TTS_CMD(아무 명령, {txt}→{out}) → edge-tts → espeak-ng."""
    lines_dir = proj / "audio" / "lines"
    lines_dir.mkdir(parents=True, exist_ok=True)
    segs, engine = [], "edge"
    st = json.loads(os.environ.get("FILM_SUPERTONIC") or "{}")
    if st:
        supertonic(st, [x["text"] for x in s["lines"]], [lines_dir / f"seg{i:02d}.raw" for i in range(1, len(s["lines"]) + 1)])
    for i, x in enumerate(s["lines"], 1):
        raw, wav = lines_dir / f"seg{i:02d}.raw", lines_dir / f"seg{i:02d}.wav"
        cmd = "" if st else os.environ.get("FILM_TTS_CMD", "")
        if st:
            pass  # supertonic() 가 이미 만듦
        elif cmd:
            txt = lines_dir / f"seg{i:02d}.txt"
            txt.write_text(x["text"], encoding="utf-8")
            r = subprocess.run(cmd.replace("{txt}", str(txt)).replace("{out}", str(raw)), shell=True, capture_output=True, text=True)
            txt.unlink(missing_ok=True)
            if r.returncode or not raw.exists():
                raise RuntimeError(f"FILM_TTS_CMD 실패: {(r.stderr or r.stdout)[-300:]}")
        elif engine == "edge":
            try:
                import edge_tts
                asyncio.run(edge_tts.Communicate(x["text"], spec, rate=rate).save(str(raw)))
            except Exception:
                engine = "espeak"  # 네트워크가 막히면 무료 로컬 음성으로(품질 낮음)
        if engine == "espeak":
            _run(["espeak-ng", "-v", "ko", "-s", "165", "-w", raw, x["text"]])
        _run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-ar", "48000", "-ac", "1", wav])
        raw.unlink()
        take = "T01_open" if i == 1 else "T03_close" if i == len(s["lines"]) else "T02_body"
        segs.append({"id": i, "scene": take, "caption": x["text"], "vo": x["text"],
                     "gap_after": 0.8 if i == 1 else 0.0 if i == len(s["lines"]) else 0.45})
    (proj / "audio" / "segments.json").write_text(json.dumps({"segments": segs}, ensure_ascii=False, indent=1), encoding="utf-8")


def judge(frames, blank_std=4.0, still_diff=1.5):
    """프레임(흑백 numpy 배열들) → 문제 목록. 빈 화면(밝기 변화 거의 없음)·정지 화면(연속 프레임이 거의 같음)을 잡는다."""
    import numpy as np
    bad = [f"{i + 1}번 프레임 빈 화면" for i, f in enumerate(frames) if float(np.std(f)) < blank_std]
    diffs = [float(np.mean(np.abs(a.astype(float) - b.astype(float)))) for a, b in zip(frames, frames[1:])]
    if diffs and max(diffs) < still_diff:
        bad.append("장면이 움직이지 않음(정지 화면)")
    return bad


def qa(video, n=4):
    """렌더 뒤 자동 점검(video-hub 규칙): 프레임 n장을 out/qa/ 에 저장하고 빈 화면·정지 화면을 qa.json 에 기록."""
    import numpy as np
    from PIL import Image
    video = Path(video)
    d = video.parent / "qa"
    d.mkdir(exist_ok=True)
    dur = float(_run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video]).strip() or 0)
    frames = []
    for i in range(n):
        f = d / f"f{i + 1}.jpg"
        _run(["ffmpeg", "-y", "-v", "error", "-ss", f"{dur * (i + 0.5) / n:.2f}", "-i", video, "-frames:v", "1", f])
        frames.append(np.asarray(Image.open(f).convert("L").resize((160, 160))))
    res = {"duration": round(dur, 1), "problems": judge(frames), "frames": [f"qa/f{i + 1}.jpg" for i in range(n)]}
    (d / "qa.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return res


def make(topic, aspect="16:9", sec=60, look="studio", script=None, log=print):
    """영상 1편 제작 → 최종 mp4 경로. script를 주면 AI 대본 단계를 건너뜀."""
    aspect = aspect if aspect in SIZES else "16:9"
    look = look if look in LOOKS else "studio"
    s = clean(script) if script else write_script(topic, sec)
    log(f"📝 대본: {s['title']} ({len(s['lines'])}줄)")
    WORK.mkdir(parents=True, exist_ok=True)
    name = slug(s["title"])
    proj = WORK / name
    if proj.exists():
        shutil.rmtree(proj)
    py = sys.executable
    _run([py, SKILL / "new_project.py", name], cwd=WORK)
    (proj / "script.json").write_text(json.dumps(script_json(s), ensure_ascii=False, indent=1), encoding="utf-8")
    (proj / "scene.py").write_text(scene_py(s, aspect, look), encoding="utf-8")
    fonts(proj)
    _run([py, SKILL / "prep_assets.py", "--project", proj])  # 보드 질감(없으면 렌더 워커가 멈춤)
    voice(proj, s)
    _run([py, SKILL / "build_narration.py", "--project", proj])
    log("🎙 음성 완료")
    size = SIZES[aspect]
    _run([py, SKILL / "render.py", "--project", proj, "--size", size, "--out", "out/silent.mp4"])
    log("🎬 화면 렌더 완료")
    _run([py, SKILL / "render.py", "--project", proj, "--cues"])
    _run([py, SKILL / "build_sfx.py", "--project", proj])
    _run([py, SKILL / "mix_soundtrack.py", "--project", proj, "--out", "audio/mix.m4a"])
    _run([py, SKILL / "burn_captions.py", "--project", proj, "--video", "out/silent.mp4", "--audio", "audio/mix.m4a",
          "--style", "clean", "--out", "out/final.mp4"])
    out = proj / "out" / "final.mp4"
    meta = {"title": s["title"], "topic": topic, "aspect": aspect, "look": look, "lines": [x["text"] for x in s["lines"]]}
    (proj / "film.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    log("✅ 효과음·자막 완료")
    try:
        r = qa(out)
        meta["qa"] = r["problems"]
        log("🔎 점검: " + ("문제 없음" if not r["problems"] else ", ".join(r["problems"])) + f" ({r['duration']}초, 프레임 out/qa/)")
    except Exception as e:  # 점검 실패가 완성본을 막지 않게
        log(f"🔎 점검 건너뜀: {e}")
    return out, meta


def run(topic, aspect="16:9", sec=60, look="studio", plan="", output=""):
    """CLI/앱 진입점: 만들고 앱 '영상확인'에 미리보기로 올림 (유튜브 업로드는 안 함).
    plan(JSON 대본 파일)을 주면 AI 대본 없이 그 대본으로, output을 주면 결과 mp4만 그 폴더에 복사(PC 영상 공장 대기열용)."""
    msgs = []
    p = json.loads(Path(plan).read_text(encoding="utf-8")) if plan else {}
    aspect, look = p.get("aspect", aspect), p.get("look", look)
    out, meta = make(topic or p.get("topic", ""), aspect, sec, look, script=p.get("film"), log=msgs.append)  # 실패는 __main__ 이 errors.jsonl 에 기록
    if output:
        Path(output).mkdir(parents=True, exist_ok=True)
        shutil.copy(out, Path(output) / f"{slug(meta['title'])}.mp4")
        return "\n".join(msgs + [f"🎞 '{meta['title']}' → {output}"])
    from .publish import preview
    pv = preview(out, meta)
    msgs.append(f"🎞 '{meta['title']}' 완성 ({aspect}) → " + ("앱 '영상확인'에서 보세요" if pv else f"미리보기 실패, 원본: {out}"))
    return "\n".join(msgs)
