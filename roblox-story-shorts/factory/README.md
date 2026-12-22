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
