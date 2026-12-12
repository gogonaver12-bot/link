---
name: game-dev-core
description: "Use when making ANY game (new or existing) — the shared upgrade-style workflow, roles, Unity rules and tools; start here, then load the game's own profile skill (skills/game-<프로젝트>.md)"
---
<!-- 자동 생성: skills/game-dev-core.md 에서 (mother hub sync) -->
# 게임 제작 공통 규칙 (모든 게임)

## 원칙
- 코드를 매번 새로 짜지 않고 **스킬·프롬프트·에이전트를 고쳐서** 게임을 키운다(버전·changelog 기록).
  - 공통: 이 스킬 · `prompts/game/prompts.md` · `agents/game_dev.yaml`
  - 게임별: `skills/game-<프로젝트>.md`(프로필: 게임 정보·전용 규칙·전용 프롬프트·배운 점)
- 기존 게임 IP(이름·캐릭터·그림·레벨·고유 연출) 복제 금지. 장르·메커니즘·원리만 참고.
- 키·계정 정보는 커밋하지 않는다.

## 새 게임 시작 (5분)
1. `prompts/game/new-project-template.md`를 복사해 `skills/game-<프로젝트>.md`로 저장, 칸을 채운다.
2. `game-genre-research`로 같은 장르 인기작 Top 15 → 상위 3개 트레일러를 `game-video-analysis`로 분석.
3. 프롬프트 1번(기획)·6번(벤치마킹)으로 핵심 루프와 '가져올 것 3개'를 정해 프로필에 적는다.
4. `python -m mother hub` → 모든 세션이 새 프로필을 자동으로 쓴다.

## 역할 분담 (클라우드 ↔ PC)
- 클라우드: 스킬·프롬프트·에이전트 업그레이드, 장르 조사·영상 분석, 기획 문서 → 브랜치/PR
- PC: 엔진 빌드·플레이 테스트·성능 측정·에셋/모션 생성 → 게임 저장소에 커밋, 배운 점을 프로필에 반영

## 절차 (매 작업)
1. 프로필 스킬로 게임 정보 확인 → `prompts/game/prompts.md`에서 맞는 프롬프트 선택.
2. 새 기능·시스템·UI는 먼저 인기작 조사·영상 분석으로 레퍼런스를 본다.
3. 스펙 문서(예: `DESIGN.md`)에 1단락 적고 맞춘 뒤 구현한다.
4. Unity는 관련 스킬 우선: `unity:using-unity`(목록), `unity:craft-game-floors`(완성도), `unity-perf:unity-performance`(성능), `unity:ui`(UI). 웹 게임은 `threejs-game-director`.
5. 바꾸기 전후 스모크 테스트 → 결과·FPS를 `data/game/<프로젝트>.jsonl`에 한 줄.
6. 게임 하나에만 맞는 교훈은 프로필 '배운 점', 모든 게임에 맞는 교훈은 이 스킬 '공통 배운 점'에 1줄 → `python -m mother hub`.

## Unity 7 대비 (2026-11-26 알파 기준 · 2026-12-10 정리)
- Built-in 제거, HDRP 중단 예정 → **URP만 남음**. 새 게임은 URP로 시작, HDRP 전용 에셋·셰이더는 들이지 않는다.
- C# 9 → C# 14(`field` 키워드, 확장 프로퍼티 `extension(...)`, 널 조건 대입 `a?.b = c`), Mono → CoreCLR.
  Unity 6.x에서는 **C# 9 문법만**. 7로 올릴 때 AI 규칙 파일에 C# 14 허용을 추가.
- CoreCLR 대비: 리플렉션·`System.Reflection.Emit`·Mono 전용 동작에 기대지 않는다.
- 정식 출시 전엔 이전하지 않는다. 출시 후 `unity:using-unity`로 마이그레이션 가이드 먼저 확인.

## 참고 도구 (2026-12-10 검증)
- 도트 연출·스프라이트 아이디어: `pixelcore` 스킬(MIT, 로컬 WebGL2, Node 22+·Chrome) — 조명·그림자·모션 참고용. 실제 에셋은 엔진에서.
- 3D 배경: blender-skills(MIT, Blender 5.2+, PC 설치 승인 후) · 모델 점검 `blender-asset-qa`, 최적화 `blender-game-optimization`.
- 오픈소스 부품(참고): Jolt Physics, Recast Navigation, Effekseer — Unity 내장 대체재가 있으면 내장 우선.
- 유료 도구(Tripo 등 구독·API 키 필요)는 쓰지 않는다.

## 공통 배운 점
- 웹 프로토타입은 `#debug` 훅(step·buy·wave)을 넣어 Playwright 봇으로 수십 웨이브를 몇 초에 돌린다 → '조작 없음 봇 vs 잘하는 봇' 생존 웨이브 차이로 난이도·조작 의미를 잰다(예: `game-rail-shift`).
- 상용(스팀) 목표 게임은 첫 결과물부터 상품 수준으로: 기획서·컨셉 아트를 체크리스트(맵 구성·HUD 배치·카드·캐릭터 도트·연출)로 뽑아 하나씩 대조한 뒤 보여준다. 사각형 그래픽 프로토타입은 내부 테스트용으로만 쓰고 사용자에게 완성본처럼 내놓지 않는다.
- 그림 파일 없이 코드로 도트를 그릴 땐 아스키 아트 대신 '모델링'을 한다: 구·원통·상자 모양에 광원 방향으로 픽셀 음영 계산 → 5~6단 색 램프로 스냅 → 외곽선(pixelcore 원칙 차용). 방향별 스프라이트는 회전 말고 따로 그리고, 스프라이트시트로 확대 확인(6배) 후 게임 화면 1배로 다시 본다.
- 웹 게임 스팀 출시 = Electron 포장 + steamworks.js(전례: Phaser+Electron으로 나온 인디 히트작). 도트는 내부 저해상도(예: 480×270) 정수배 확대로 그려 1080p·4K에서 선명하게.
- 빌보드 도트 캐릭터는 카메라 각도·픽셀 크기를 고정해야 흔들림이 없다(`unity:2d-pixel-perfect`).
- 성능 측정은 Unity 에디터를 닫고 배치모드 스모크 테스트로 한다(에디터가 열려 있으면 막힘).
