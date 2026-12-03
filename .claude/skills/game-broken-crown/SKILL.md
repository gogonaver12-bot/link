---
name: game-broken-crown
description: "Use when working on the Unity game '부서진 왕관' (Broken Crown) — design, levels, balance, performance, or upgrading the game session's skills/prompts/agents"
---
<!-- 자동 생성: skills/game-broken-crown.md 에서 (mother hub sync) -->
# 부서진 왕관 (Unity 게임) 제작 규칙

## 원칙
- 게임은 코드를 매번 새로 짜지 않고 이 스킬·`prompts/game/prompts.md`·`agents/game_dev.yaml`을 고쳐서 개선한다(버전·changelog 기록).
- 프로젝트 파일은 사용자 PC(Unity)에 있다. 클라우드에서는 기획·프롬프트·규칙만 만들고, 빌드·플레이 테스트는 PC 세션에서 한다.
- 기존 게임 IP(이름·캐릭터·그림·레벨) 복제 금지. 장르·메커니즘 참고와 사용자 자체 디자인만.

## 게임 정보 (PC 세션에서 채움)
- 장르/시점: 확인 필요 · Unity 버전/렌더 파이프라인: 확인 필요 · 목표 플랫폼: 확인 필요
- 핵심 루프: 확인 필요 · 현재 단계: 성능 최적화 진행 중(2026-12-02)

## 절차
1. 할 일 → `prompts/game/prompts.md`에서 맞는 프롬프트 선택(기획·레벨·밸런스·성능·폴리싱).
2. 새 기능·시스템·UI를 정할 땐 먼저 `game-genre-research`(인기작 순위)·`game-video-analysis`(트레일러 분석)로 레퍼런스를 본다.
3. Unity 작업은 관련 unity 스킬 우선: `unity:craft-game-floors`(완성도), `unity-perf:unity-performance`(성능), `unity:ui`(UI).
4. 바꾸기 전후로 스모크 테스트(에디터 닫고 배치모드) → 결과·FPS를 `data/game/broken-crown.jsonl`에 한 줄 기록.
5. 잘 된 방법은 이 스킬 '배운 점'에 1줄 추가 → `python -m mother hub`.

## 배운 점
- (비어 있음 — 업그레이드할 때마다 1줄씩)
