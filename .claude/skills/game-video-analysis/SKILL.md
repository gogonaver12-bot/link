---
name: game-video-analysis
description: "Use when the user shares a game video (YouTube, Steam trailer, gameplay file) or wants trailers analyzed for UI, HUD, systems, theme, pacing, or game feel"
---
<!-- 자동 생성: skills/game-video-analysis.md 에서 (mother hub sync) -->
# 게임 영상 분석

## 절차
1. `python tools/game/video_frames.py "<유튜브·Steam 트레일러 주소·파일>" --max 36` (장면 전환 자동, 효과음 시각은 index.json `sound_hits`)
   → `research/video/<id>/sheet_*.jpg`(6장씩 묶은 요약), `frames/`, `subs.txt`(자막), `meta.json`(조회수 등)
2. sheet를 Read로 보고(필요하면 frames 개별 확인) `prompts/game/prompts.md` 7번 형식으로 분석.
3. 결과를 같은 폴더 `analysis.md`에 저장, 쓸 만한 것은 `benchmark.md`에 합친다.

## 보는 순서
화면 구조(HUD 위치·정보량) → 핵심 루프(무엇을 반복하나) → 성장·보상 시스템 → 테마·색·아트 방향 → 타격감·연출(흔들림, 숫자 팝업, 효과음 타이밍) → 처음 30초에 보여주는 것(후킹).

## 막힐 때
- 유튜브 다운로드 실패(로그인·봇 확인): PC에서 영상 파일을 받아 경로로 실행, 또는 Steam 트레일러 주소 사용.
- 긴 영상은 `--every`를 키워 장면 36장 이하로.
