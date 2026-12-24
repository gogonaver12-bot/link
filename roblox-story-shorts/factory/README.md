# 블록sull 쇼츠 공장

1. `python factory/write_eps.py` → episodes/<tag>.json (대본·장면·제목·태그·설명·cta)
2. `factory/queue.json`에 만들 편 이름을 넣고 shorts-factory 브랜치에 푸시
3. Actions(shorts-factory): 목소리(edge-tts) → 장면 렌더 → 합치기 → 끝 유도 패널·소리 -14 LUFS → 점검(받아쓰기 줄별) → blocksull-media 브랜치 shorts/<tag>.mp4
4. 업로드는 민님이 카드로 허락한 편만 (윈저 youtube_upload_video, video_url = raw.githubusercontent.com/gogonaver12-bot/link/blocksull-media/shorts/<tag>.mp4)

## 한도에 걸리면 (민님 말 2026-12-22: "한도막히면 그작업하던거 다른ai한테가져가서 작업할수있도록")
기다리지 말고 같은 일을 다른 AI로 넘겨 계속한다. 키는 링크 메인 Actions secrets에서만.
- 대본 쓰기: Claude → (막히면) Gemini → ChatGPT
- 목소리: edge-tts(무료, 한도 없음) 기본 / Gemini TTS는 보조, 429면 바로 edge-tts
- 점검: faster-whisper(로컬) / 판정 AI가 429·503이면 다른 AI(ChatGPT, NVIDIA)로
- 역할은 겹치지 않게: 한 편의 한 단계는 한 AI만 맡는다.

## 애니메이터 단계 (12-23, 새 편부터)
민님 말 "따로 애니메이터 AI 에이전트를 좀 고용한 것처럼 제대로". 새 편은 장면마다 `"animator": true`를 넣는다(예전 편은 그대로 렌더됨).
- 켜면: 걷기 속도 램프(발 미끄럼 없음)·멈출 때 쏠림·숨쉬기·시선·2~6초 불규칙 깜빡임. 반응은 cast에 `"react": ["surprise", 0.45]`(surprise laugh sad nod no flinch cheer think, 장면 진행 비율).
- 장면은 약 4.5~5초로 묶고(같은 장면 안 `cam2` 하드컷 대신 `eye2` 카메라 이동), 장면 사이 0.8초 부드럽게.
- 렌더 뒤 `python3 tools/animator/stillcheck.py <영상> --profile roblox` 통과(정지 그림·줌팬만 한 장면·빠른 전환 잡음). 규칙 전체: `tools/animator/SKILL.md`.

## 작업 컴퓨터에서 만들기 (12-24부터, GitHub Actions 렌더는 꺼 둠)
GitHub 이용 규칙(저장소 프로그램 제작과 무관한 작업 금지) 때문에 shorts-factory 워크플로는 꺼 두었다(다시 켜기: Actions에서 Enable).
```
python factory/local_make.py episodes/X.json [--publish ../media]   # 목소리→다듬기→렌더→합치기→끝 화면→검사, 결과 out/X.*
```
- 렌더 캐시: ~/.cache/blocksull-clips (장면·렌더 코드가 같으면 다시 안 그림). 4코어에서 한 편 약 1시간.
- 목소리(edge-tts)·받아쓰기 검사(faster-whisper)는 접속이 되는 컴퓨터에서만 된다. 안 되면 voice/<태그>/*.wav 를 넣고 돌린다.
- 자막 글꼴은 Noto Sans CJK가 있어야 기존 판과 같다(없으면 BlackHanSans로 나옴).
- --publish 는 대기열에 이미 있는 편은 덮지 않는다.
