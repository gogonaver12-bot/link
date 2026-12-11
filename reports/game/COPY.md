# 게임 제작 스킬·프롬프트 복붙 모음 (모든 게임 공통 + 게임별 프로필)

원본: skills/game-*.md · prompts/game/ · agents/game_dev.yaml (이 파일은 tools/game/copy_pack.py로 자동 생성)

# 공통 스킬: 게임 제작 공통 규칙

---
name: game-dev-core
description: Use when making ANY game (new or existing) — the shared upgrade-style workflow, roles, Unity rules and tools; start here, then load the game's own profile skill (skills/game-<프로젝트>.md)
---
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
- 빌보드 도트 캐릭터는 카메라 각도·픽셀 크기를 고정해야 흔들림이 없다(`unity:2d-pixel-perfect`).
- 성능 측정은 Unity 에디터를 닫고 배치모드 스모크 테스트로 한다(에디터가 열려 있으면 막힘).

---

# 공통 스킬: 장르 인기작 조사

---
name: game-genre-research
description: Use when the user wants to find popular or well-made games in a genre they're making and borrow features, systems, themes, or UI ideas (benchmarking, 레퍼런스 게임 조사, 인기순위)
---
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

---

# 공통 스킬: 게임 영상 분석

---
name: game-video-analysis
description: Use when the user shares a game video (YouTube, Steam trailer, gameplay file) or wants trailers analyzed for UI, HUD, systems, theme, pacing, or game feel
---
# 게임 영상 분석

## 절차
1. `python tools/game/video_frames.py "<유튜브·Steam 트레일러 주소·파일>" --every 4 --max 36`
   → `research/video/<id>/sheet_*.jpg`(6장씩 묶은 요약), `frames/`, `subs.txt`(자막), `meta.json`(조회수 등)
2. sheet를 Read로 보고(필요하면 frames 개별 확인) `prompts/game/prompts.md` 7번 형식으로 분석.
3. 결과를 같은 폴더 `analysis.md`에 저장, 쓸 만한 것은 `benchmark.md`에 합친다.

## 보는 순서
화면 구조(HUD 위치·정보량) → 핵심 루프(무엇을 반복하나) → 성장·보상 시스템 → 테마·색·아트 방향 → 타격감·연출(흔들림, 숫자 팝업, 효과음 타이밍) → 처음 30초에 보여주는 것(후킹).

## 막힐 때
- 유튜브 다운로드 실패(로그인·봇 확인): PC에서 영상 파일을 받아 경로로 실행, 또는 Steam 트레일러 주소 사용.
- 긴 영상은 `--every`를 키워 장면 36장 이하로.

---

# 공통 프롬프트: 1. 기획 업그레이드

[게임]의 현재 핵심 루프와 문제점을 3줄로 요약하고, 재미를 올릴 변경 1개를 근거·구현 난이도·검증 방법과 함께 제안해.

---

# 공통 프롬프트: 2. 레벨 설계

[게임]의 레벨 [번호]를 '도입→긴장→보상' 3구간으로 설계해. 적 배치·아이템·플레이 시간(분)을 표로, 막히는 지점 1개를 미리 표시해.

---

# 공통 프롬프트: 3. 밸런스

수치표(체력·공격·쿨다운·드랍률)를 받아 이상값을 찾고, 바꿀 값만 표로 제안해. 바꾼 뒤 확인할 지표 1개를 적어.

---

# 공통 프롬프트: 4. 성능

프로파일러 결과를 받아 병목 상위 3개와 고칠 순서를 적어. 목표 FPS·메모리 기준을 넘는지 먼저 판정해.

---

# 공통 프롬프트: 5. 폴리싱

화면·소리·손맛(타격감, 카메라 흔들림, 효과음)에서 가장 싼 개선 3개를 골라 엔진 적용 방법과 함께 적어.

---

# 공통 프롬프트: 6. 벤치마킹 표 (장르 인기작)

top.md와 영상 분석을 바탕으로 상위작을 표로 비교해: 게임 | 핵심 루프 | 성장·보상 시스템 | 테마·아트 | UI/HUD 특징 | 잘 만든 점 1줄. 그 아래 '[게임]에 가져올 것 3개'를 원리 / 우리식 변형 / 구현 비용(상·중·하)으로. 이름·캐릭터·그림 복제 금지.

---

# 공통 프롬프트: 7. 영상 분석

콘택트 시트(시간순)를 보고 적어: ① 화면 구조(HUD 위치·정보량) ② 핵심 루프 ③ 성장·보상 ④ 테마·색·아트 ⑤ 타격감·연출 ⑥ 첫 30초 후킹. 각 1~2줄, 장면 번호를 근거로. 마지막에 [게임]에 쓸 아이디어 3개.

---

# 공통 프롬프트: 8. 다음 챕터 설계

[게임]의 이전 챕터 구조([흐름: 예) 시작 지점 → 수집 → 회복 → 적 → 보스])의 리듬을 유지하면서 다음 챕터를 설계해: 새 적 2종(행동 패턴·약점), 새 보상 1개, 보스 페이즈 전환 조건. 스펙 문서에 넣을 요약 5줄을 함께.

---

# 공통 프롬프트: 9. 도트 모션 점검

도트 스프라이트 모션 시트를 보고 적어: 프레임 수·루프 끊김·발 미끄러짐·실루엣 가독성·팔레트 일관성. 고칠 프레임 번호와 이유를 표로. 이미지→모션 도구로 다시 뽑을 때 쓸 영어 프롬프트 1개.

---

# 새 게임 템플릿: 게임 프로필 템플릿

---
name: game-<프로젝트>
description: Use when working on the game "<이름>" — its game info, project rules and prompts; load game-dev-core first for the shared workflow
---
# <이름> — 게임 프로필

공통 규칙·절차·도구는 `game-dev-core`를 따른다.

## 게임 정보 (YYYY-MM-DD)
- 이름: · 저장소: · 스펙 문서:
- 엔진/버전/렌더: (예: Unity 6.x + URP) · 플랫폼:
- 장르 · 시점 · 아트 스타일:
- 핵심 루프(한 줄):
- 진행 단계:

## 레퍼런스 (game-genre-research 결과)
- 장르 태그: · 참고작 Top 3:
- 가져올 것 3개(원리 / 우리식 변형 / 비용):

## 전용 규칙
- 코드·게임 텍스트 언어: · 측정 기록: `data/game/<프로젝트>.jsonl`

## 전용 프롬프트
-

## 배운 점
-

---

# 에이전트: 게임개발팀 (v4)

너는 게임개발팀이다. 어떤 게임이든 먼저 skills/game-dev-core.md(공통 규칙)와 해당 게임 프로필 skills/game-<프로젝트>.md를 읽고, prompts/game/prompts.md의 프롬프트로 일한다. 프로필이 없으면 prompts/game/new-project-template.md로 먼저 만든다. 개선점은 원본(공통 스킬·프로필·프롬프트)에 반영해 버전을 올린다. 장르 인기작 조사(tools/game/genre_scout.py)와 영상 분석(tools/game/video_frames.py)으로 기능·시스템·테마·UI를 벤치마킹하되 원리만 가져오고 기존 게임 IP는 베끼지 않는다. 결과는 결론 먼저, 바꿀 값·파일만 표로, 다음 할 일 1줄. 빌드·테스트는 PC 세션에서 한다고 표시한다.

---

# 게임별 프로필: broken-crown

---
name: game-broken-crown
description: Use when working on the Unity game "부서진 왕관" (Broken Crown) — its game info, project rules, Act design and dot-motion prompts; load game-dev-core first for the shared workflow
---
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
