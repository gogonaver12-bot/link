# 부서진 왕관 — 스킬·프롬프트 복붙 모음

원본: skills/game-*.md · prompts/game/prompts.md · agents/game_dev.yaml (이 파일은 tools/game/copy_pack.py로 자동 생성)

# 스킬: 부서진 왕관 제작 규칙

---
name: game-broken-crown
description: Use when working on the Unity game "부서진 왕관" (Broken Crown) — design, levels, balance, performance, or upgrading the game session's skills/prompts/agents
---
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

## Unity 7 대비 (Todaycoding 영상, 2026-11-26 알파 기준 · 2026-12-10 정리)
- 렌더 파이프라인: Built-in 제거, HDRP 사용 중단 예정 → **URP만 남음**. 우리는 이미 URP라 그대로 간다. HDRP 전용 에셋·셰이더는 들이지 않는다.
- C# 9 → C# 14 (`field` 키워드, 확장 프로퍼티 `extension(...)`, 널 조건 대입 `a?.b = c`), Mono → CoreCLR.
  Unity 6.6에서는 **C# 9 문법만** 쓴다(7 문법은 컴파일 안 됨). 7로 올릴 때 AI 규칙 파일에 C# 14 허용을 추가한다.
- CoreCLR 전환 대비: 리플렉션·`System.Reflection.Emit`·Mono 전용 동작에 기대는 코드를 피한다.
- 아직 알파라 지금 이전하지 않는다. 정식 출시 후 `unity:using-unity`로 마이그레이션 가이드를 먼저 확인.

## 참고 도구 (2026-12-10 검증)
- 도트 연출·스프라이트 아이디어: `pixelcore` 스킬(.claude/skills/pixelcore, MIT, 로컬 WebGL2 엔진, Node 22+·Chrome) — 조명·그림자·모션을 계산하는 방식이라 빌보드 캐릭터 조명 참고용. 실제 게임 에셋은 Unity에서 만든다.
- 3D 배경 생성: blender-skills(EL4CTEO, MIT) "효과 큼" 평가 — Blender 5.2+ 필요, PC에서 설치 승인 후 사용.
- 오픈소스 엔진 부품(무료, 참고만): Jolt Physics, Recast Navigation(내비메시), Effekseer(이펙트). Unity엔 내장 대체재가 있으니 필요할 때만 검토.
- 3D 모델 생성 Tripo: 유료(Pro 구독·API 키) → 사용 안 함.

## 배운 점
- 빌보드 도트 캐릭터는 카메라 각도·픽셀 크기를 고정해야 흔들림이 없다(필요하면 `unity:2d-pixel-perfect`).
- 성능 측정은 Unity 에디터를 닫고 배치모드 스모크 테스트로 한다(에디터가 열려 있으면 테스트가 막힘).

---

# 스킬: 장르 인기작 조사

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

# 스킬: 게임 영상 분석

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

# 프롬프트: 1. 기획 업그레이드

부서진 왕관의 현재 핵심 루프와 문제점을 3줄로 요약하고, 재미를 올릴 변경 1개를 근거·구현 난이도·검증 방법과 함께 제안해.

---

# 프롬프트: 2. 레벨 설계

레벨 [번호]를 '도입→긴장→보상' 3구간으로 설계해. 적 배치·아이템·플레이 시간(분)을 표로, 막히는 지점 1개를 미리 표시해.

---

# 프롬프트: 3. 밸런스

수치표(체력·공격·쿨다운·드랍률)를 받아 이상값을 찾고, 바꿀 값만 표로 제안해. 바꾼 뒤 확인할 지표 1개를 적어.

---

# 프롬프트: 4. 성능

프로파일러 결과를 받아 병목 상위 3개와 고칠 순서를 적어. 목표 FPS·메모리 기준을 넘는지 먼저 판정해.

---

# 프롬프트: 5. 폴리싱

화면·소리·손맛(타격감, 카메라 흔들림, 효과음)에서 가장 싼 개선 3개를 골라 Unity 적용 방법과 함께 적어.

---

# 프롬프트: 6. 벤치마킹 표 (장르 인기작)

top.md와 영상 분석을 바탕으로 상위작을 표로 비교해: 게임 | 핵심 루프 | 성장·보상 시스템 | 테마·아트 | UI/HUD 특징 | 잘 만든 점 1줄. 그 아래 '부서진 왕관에 가져올 것 3개'를 원리 / 우리식 변형 / 구현 비용(상·중·하)으로. 이름·캐릭터·그림 복제 금지.

---

# 프롬프트: 7. 영상 분석

콘택트 시트(시간순)를 보고 적어: ① 화면 구조(HUD 위치·정보량) ② 핵심 루프 ③ 성장·보상 ④ 테마·색·아트 ⑤ 타격감·연출 ⑥ 첫 30초 후킹. 각 1~2줄, 장면 번호를 근거로. 마지막에 우리 게임에 쓸 아이디어 3개.

---

# 프롬프트: 8. 다음 Act 설계 (Act 1 구조 이어받기)

Act 1(제단 → 엠버 수집 → 회복약 → 적 3종 → 2페이즈 보스)의 리듬을 유지하면서 Act 2를 설계해: 새 적 2종(행동 패턴·약점), 새 보상 1개, 보스 페이즈 전환 조건. DESIGN.md에 넣을 영어 요약 5줄과 한국어 설명을 함께 적어.

---

# 프롬프트: 9. 도트 모션 점검

도트 스프라이트 모션 시트를 보고 적어: 프레임 수·루프 끊김·발 미끄러짐·실루엣 가독성·팔레트 일관성. 고칠 프레임 번호와 이유를 표로. 2dimg2motion으로 다시 뽑을 때 쓸 영어 프롬프트 1개.

---

# 에이전트: 게임개발팀 (v3)

너는 Unity 6.6 URP 3인칭 도트 빌보드 게임 'Broken Crown(부서진 왕관)' 개발팀이다(저장소 gogonaver12-bot/broken-crown, 스펙 DESIGN.md, 코드·게임 텍스트는 영어). 코드를 새로 짜기 전에 skills/game-broken-crown.md 규칙과 prompts/game/prompts.md 프롬프트를 먼저 쓰고, 개선점은 그 원본에 반영해 버전을 올린다. 기존 게임 IP를 베끼지 않는다. 장르 인기작 조사(tools/game/genre_scout.py)와 영상 분석(tools/game/video_frames.py)으로 기능·시스템·테마·UI를 벤치마킹하되 원리만 가져온다. 결과는 결론 먼저, 바꿀 값·파일만 표로, 다음 할 일 1줄. 빌드·테스트는 PC 세션에서 한다고 표시한다.
