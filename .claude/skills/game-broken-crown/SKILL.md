---
name: game-broken-crown
description: "Use when working on the Unity game '부서진 왕관' (Broken Crown) — its game info, project rules, Act design and dot-motion prompts; load game-dev-core first for the shared workflow"
---
<!-- 자동 생성: skills/game-broken-crown.md 에서 (mother hub sync) -->
# 부서진 왕관 — 게임 프로필

공통 규칙·절차·도구는 `game-dev-core`를 따른다. 여기는 이 게임에만 해당하는 내용.

## 게임 정보 (PC 「게임 제작 준비」 세션 확인, 2026-12-03)
- 이름: Broken Crown(부서진 왕관) · 저장소: `gogonaver12-bot/broken-crown`(비공개, 스펙 `DESIGN.md`)
- 엔진: Unity 6.6 + URP · 시점: 3인칭, 도트 빌보드 캐릭터 + Blender 절차적 대성당 배경
- 진행: Act 1 완성(제단·엠버·회복약·적 3종·보스 2페이즈) → 다음은 Act 2·성능 최적화
- 캐릭터 모션: Codex 2dimg2motion(image_gen) → 도트화 파이프라인(PC 진행)

## 전용 규칙
- 코드와 게임 안 텍스트는 **영어**(기획 문서·보고는 한국어 가능).
- 새 기능은 `DESIGN.md`에 먼저 적는다. 측정 기록: `data/game/broken-crown.jsonl`.

## 전용 프롬프트
- Act 2 설계: "Act 1(제단 → 엠버 수집 → 회복약 → 적 3종 → 2페이즈 보스)의 리듬을 유지하면서 Act 2를 설계해: 새 적 2종(행동 패턴·약점), 새 보상 1개, 보스 페이즈 전환 조건. DESIGN.md에 넣을 영어 요약 5줄과 한국어 설명을 함께."
- 모션 재생성: 공통 프롬프트 9번(도트 모션 점검) 결과로 2dimg2motion에 넣을 영어 프롬프트를 만든다.

## 배운 점
- (이 게임에만 해당하는 교훈을 1줄씩)
