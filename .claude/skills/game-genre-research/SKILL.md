---
name: game-genre-research
description: "Use when the user wants to find popular or well-made games in a genre they're making and borrow features, systems, themes, or UI ideas (benchmarking, 레퍼런스 게임 조사, 인기순위)"
---
<!-- 자동 생성: skills/game-genre-research.md 에서 (mother hub sync) -->
# 장르 인기작 조사 → 기능·시스템·테마·UI 활용

## 절차
1. 순위: `python tools/game/genre_scout.py "<장르 태그>" --top 15` (영어·한국어 Steam 태그: Roguelike, Souls-like, Metroidvania, 로그라이크 …)
   → `research/games/<태그>/top.md`(잘 만든 순 점수·판매순위·가격·공통 기능), `top.json`(트레일러·스크린샷 주소)
2. 모바일 장르면 웹 검색으로 Google Play·App Store 장르 차트 상위 10개를 추가(출처 URL 필수).
3. 상위 3~5개 트레일러를 `game-video-analysis` 스킬로 분석.
4. `prompts/game/prompts.md` 6번(벤치마킹 표)으로 정리 → `research/games/<태그>/benchmark.md`.
5. 우리 게임에 넣을 것 3개만 골라 '가져올 원리 / 우리식 변형 / 비용'으로 적고, 채택된 것은 게임 스킬 '배운 점'에 1줄.

## 규칙
- 원리·구조(루프, 보상 주기, UI 배치 원칙)만 가져오고 이름·캐릭터·그림·레벨·고유 연출은 베끼지 않는다.
- 숫자는 출처(Steam·스토어·조사일)를 표에 함께 적는다. 리뷰 1,000개 미만은 기본 제외.
- 막히면(429·차단) 지수 백오프로 재시도, 그래도 안 되면 웹 검색(SteamDB·Metacritic)으로 대체.
