"""액션 모션 학습 (인스타 릴스 @jaesung_moon8 방식 응용, 2026-11-29).
장르 하나 + 그 액션이 잘 된 명장면 유튜브 링크 최대 5개 → Gemini가 영상을 직접 보고 '무빙감·격투감의 원리'만 뽑아
skills/motion-<장르>.md 로 저장. 특정 안무·장면·캐릭터를 그대로 베끼지 않는다(원리만).
스토리 작가가 장면을 쓸 때 그 장르의 모션 원리를 자동으로 참고 → Flow/Veo 프롬프트까지 이어짐.
"""
import os
import re

import requests

from . import providers, store

API = "https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent"
MODELS = ("gemini-flash-latest", "gemini-2.5-flash", "gemini-flash-lite-latest")  # 유튜브 영상을 직접 보는 무료 모델
ASK = ("이 영상의 액션 장면을 보고 '무빙감과 격투감의 원리'만 분석해. 동작·안무·대사를 그대로 옮겨 적지 말고 일반화된 패턴으로: "
       "① 카메라(샷 크기·무빙·앵글 전환 타이밍) ② 리듬(준비-폭발-여운 박자, 컷 길이) ③ 타격감(임팩트 프레임, 무게 이동, 반동, 소리 타이밍) "
       "④ 공간 활용(지형·소품·거리 조절) ⑤ 감정(표정·호흡·피로가 쌓이는 방식) ⑥ AI 영상 프롬프트로 옮길 때 쓸 영어 키워드. 한국어로, 항목별 불릿.")


ASK_STYLE = ("이 영상을 처음부터 끝까지 보고 '왜 사람들이 끝까지 보는지' 연출 스타일만 분석해. 내용·대사·캐릭터를 옮겨 적지 말고 재현 가능한 규칙으로: "
             "① 구조(첫 10초 훅, 전개 단계, 끝맺음·다음 편 유도) ② 내레이션(시점·말투·문장 길이·속도·쉼, 인터뷰/기록 문서 같은 형식 장치) "
             "③ 화면(실사/3D/AI 이미지 비율, 샷 크기, 카메라 무빙, 평균 장면 길이 초, 전환 방식, 자막·문서·텍스트 오버레이 사용) "
             "④ 인물 비주얼(얼굴 일관성, 조명, 피부·의상 질감, 표정 연기) ⑤ 소리(배경음악 장르·크기, 효과음, 현장음, 침묵 활용) "
             "⑥ 색감·분위기 ⑦ 제목·길이·업로드 형식(가로/세로) ⑧ 우리 채널(같은 장르, 오리지널 캐릭터)로 옮길 때 쓸 규칙 10개와 AI 영상 프롬프트 영어 키워드. 한국어, 항목별 불릿.")


def _slug(genre):
    s = re.sub(r"[^0-9a-z가-힣]+", "-", genre.lower()).strip("-")
    return s[:40] or "action"


def _gemini(parts):
    key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not key:
        raise RuntimeError("GEMINI_API_KEY 없음 — 유튜브 영상 분석은 Gemini 키가 필요해요")
    last = None
    for m in MODELS:
        body = {"contents": [{"parts": parts}], "generationConfig": {"mediaResolution": "MEDIA_RESOLUTION_LOW"}}  # 긴 영상도 무료 한도 안에서
        r = requests.post(API.format(m=m), params={"key": key}, json=body, timeout=(10, 600))
        if r.status_code == 429:  # 분당 한도 → 1분 쉬고 한 번 더
            import time
            time.sleep(65)
            r = requests.post(API.format(m=m), params={"key": key}, json=body, timeout=(10, 600))
        if r.ok:
            c = (r.json().get("candidates") or [{}])[0].get("content", {}).get("parts", [])
            text = "".join(p.get("text", "") for p in c).strip()
            if text:
                return text, m
        last = f"{m} {r.status_code}: {r.text[:160]}"
    raise RuntimeError(f"Gemini 영상 분석 실패: {last}")


def learn(genre, links, kind="motion"):
    ids = [re.search(r"(?:youtu\.be/|v=|shorts/)([\w-]{11})", u) for u in links if re.match(r"https://(www\.|m\.)?(youtube\.com|youtu\.be)/", u)]
    links = [f"https://www.youtube.com/watch?v={m.group(1)}" for m in ids if m][:5]  # 짧은 주소·쇼츠도 Gemini가 읽는 형식으로
    if not links:
        return "⚠️ 유튜브 링크를 1~5개 넣어 주세요 (예: motion learn \"사극 칼싸움\" https://youtu.be/...)"
    notes, used = [], ""
    for i, u in enumerate(links, 1):
        try:
            t, used = _gemini([{"file_data": {"file_uri": u}}, {"text": f"[장르: {genre}] " + (ASK_STYLE if kind == "style" else ASK)}])
            notes.append(f"### 레퍼런스 {i}\n{t}")
        except Exception as e:
            notes.append(f"### 레퍼런스 {i}\n- 분석 실패: {str(e)[:120]}")
    ok = [n for n in notes if "분석 실패" not in n]
    if not ok:
        return "⚠️ 영상 분석 실패:\n" + "\n".join(notes)
    if kind == "style":
        guide, writer = providers.complete(
            f"[장르: {genre}] 아래는 사장님이 고른 레퍼런스 영상 {len(ok)}개의 연출 분석이다. 공통점과 각 영상의 강점을 합쳐 "
            "'레퍼런스 스타일 바이블'을 한국어 마크다운으로 구체적으로 써라. 특정 작품의 캐릭터·대사·장면은 재현하지 말고(저작권) 원리만. "
            "목차: 1 핵심 규칙 10개(숫자로 측정 가능하게: 장면 길이 초, 훅 초, 문장 길이) 2 구조 템플릿(초 단위) 3 내레이션·대사 4 화면·카메라·전환 "
            "5 인물 비주얼 일관성 6 소리 설계 7 Flow/Veo 장면 프롬프트 템플릿(영어, 5단계 공식) 8 하지 말 것.\n\n" + "\n\n".join(ok),
            system="너는 유튜브 조회수 분석가이자 AI 영상 연출 감독이다.", agent="motion")
        f = store.SKILLS / f"style-{_slug(genre)}.md"
        f.write_text(f"---\ndescription: \"{genre} 레퍼런스 스타일 바이블 — 대본·장면·Flow 프롬프트 쓸 때\"\n---\n"
                     f"<!-- 자동 생성: python -m mother motion learn --kind style (레퍼런스 {len(ok)}개, 영상 분석 {used}, 정리 {writer}) — 원리만, 복제 금지 -->\n"
                     f"# {genre} 레퍼런스 스타일 바이블\n\n{guide.strip()}\n\n## 레퍼런스별 분석 원문\n\n" + "\n\n".join(ok) + "\n", encoding="utf-8")
        return f"🎬 '{genre}' 레퍼런스 스타일 바이블 저장 → skills/{f.name} (레퍼런스 {len(ok)}/{len(links)}개 분석) · 이 장르 대본·Flow 프롬프트에 자동 반영"
    guide, writer = providers.complete(
        f"[장르: {genre}] 아래는 명장면 {len(ok)}개의 모션 분석이다. 공통 원리만 뽑아 AI 실사 드라마용 '모션 바이블'을 한국어 마크다운으로 길고 구체적으로 써라. "
        "특정 작품의 안무·장면·캐릭터를 재현하지 말고 원리로만. 목차: 1 핵심 원칙 10개 2 카메라 3 리듬과 컷 4 타격감 5 공간 6 감정 "
        "7 장면 프롬프트 템플릿(영어, 5단계 공식: 샷·무빙 → 피사체·동작 1개 → 배경 → 조명 → 렌즈) 8 하지 말 것.\n\n" + "\n\n".join(ok),
        system="너는 액션 연출 감독이자 AI 영상 프롬프트 엔지니어다.", agent="motion")
    f = store.SKILLS / f"motion-{_slug(genre)}.md"
    f.write_text(f"---\ndescription: \"{genre} 액션 모션 바이블 — 장면 연출·Flow/Veo 프롬프트 쓸 때\"\n---\n"
                 f"<!-- 자동 생성: python -m mother motion learn (레퍼런스 {len(ok)}개, 영상 분석 {used}, 정리 {writer}) — 원리만, 장면 복제 금지 -->\n"
                 f"# {genre} 모션 바이블\n\n{guide.strip()}\n", encoding="utf-8")
    return f"🥋 '{genre}' 모션 바이블 저장 → skills/{f.name} (레퍼런스 {len(ok)}/{len(links)}개 분석) · 이 장르 스토리 장면에 자동 반영"


def brief(genre, limit=1800):
    """스토리 장르와 이름이 겹치는 모션 바이블의 앞부분(핵심 원칙)을 작가에게 전달."""
    g = (genre or "").lower()
    hits = []
    for f in sorted(store.SKILLS.glob("motion-*.md")) + sorted(store.SKILLS.glob("style-*.md")):
        key = f.stem.removeprefix("motion-").removeprefix("style-")
        words = [w for w in key.split("-") if len(w) > 1]
        if words and any(w in g for w in words):
            body = re.sub(r"^---\n.*?\n---\n", "", f.read_text(encoding="utf-8"), flags=re.S)
            what = "레퍼런스 스타일 바이블 — 구조·내레이션·장면 길이·소리를 이대로" if f.stem.startswith("style-") else "모션 바이블 — 액션 장면 shot 에 이 원리를 적용"
            hits.append(f"\n[{what}: {f.name} (복제 금지)]\n{body[:limit]}")
    return "".join(hits)
