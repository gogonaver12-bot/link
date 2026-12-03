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

## 게임 정보 (PC 「게임 제작 준비」 세션 확인, 2026-12-03)
- 이름: Broken Crown(부서진 왕관) · 저장소: `gogonaver12-bot/broken-crown`(비공개, 스펙 `DESIGN.md`)
- 엔진: Unity 6.6 + URP · 시점: 3인칭, 도트 빌보드 캐릭터 + Blender 절차적 대성당 배경
- 진행: Act 1 완성(제단·엠버·회복약·적 3종·보스 2페이즈) → 다음은 Act 2·성능 최적화
- 코드와 게임 안 텍스트는 **영어**(기획 문서·보고는 한국어 가능)
- 캐릭터 모션: Codex 2dimg2motion(image_gen) → 도트화 파이프라인으로 업그레이드 중(PC 진행)

## 역할 분담 (클라우드 ↔ PC 협력)
- 클라우드: 스킬·프롬프트·에이전트 업그레이드, 장르 조사·영상 분석, 기획 문서 → 브랜치/PR로 남김
- PC: Unity 빌드·플레이 테스트·성능 측정·모션 생성 → `broken-crown` 저장소에 커밋, 배운 점을 이 스킬에 반영

## 절차
1. 할 일 → `prompts/game/prompts.md`에서 맞는 프롬프트 선택(기획·레벨·밸런스·성능·폴리싱).
2. 새 기능·시스템·UI를 정할 땐 먼저 `game-genre-research`(인기작 순위)·`game-video-analysis`(트레일러 분석)로 레퍼런스를 본다.
3. 새 기능은 먼저 `DESIGN.md`에 1단락으로 적고 맞춘 뒤 구현한다(스펙 우선).
4. Unity 작업은 관련 unity 스킬 우선: `unity:craft-game-floors`(완성도), `unity-perf:unity-performance`(성능), `unity:ui`(UI).
5. 바꾸기 전후로 스모크 테스트(에디터 닫고 배치모드) → 결과·FPS를 `data/game/broken-crown.jsonl`에 한 줄 기록.
6. 잘 된 방법은 이 스킬 '배운 점'에 1줄 추가 → `python -m mother hub`.

## 배운 점
- 빌보드 도트 캐릭터는 카메라 각도·픽셀 크기를 고정해야 흔들림이 없다(필요하면 `unity:2d-pixel-perfect`).
- 성능 측정은 Unity 에디터를 닫고 배치모드 스모크 테스트로 한다(에디터가 열려 있으면 테스트가 막힘).
