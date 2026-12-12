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
- 웹 프로토타입은 `#debug` 훅(step·buy·wave)을 넣어 Playwright 봇으로 수십 웨이브를 몇 초에 돌린다 → '조작 없음 봇 vs 잘하는 봇' 생존 웨이브 차이로 난이도·조작 의미를 잰다(예: `game-rail-shift`).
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

# 에이전트: 게임개발팀 (v5)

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

---

# 게임별 프로필: rail-shift

---
name: game-rail-shift
description: Use when working on the web game "레일 시프트: 무빙 포트리스" (Rail-Shift Defense) — armed-train rail tower defense; its GDD, prototype, balance numbers and test bot; load game-dev-core first for the shared workflow
---
# 레일 시프트: 무빙 포트리스 — 게임 프로필

공통 규칙·절차·도구는 `game-dev-core`를 따른다.

## 게임 정보 (2026-12-12)
- 이름: 레일 시프트: 무빙 포트리스 (Rail-Shift Defense) · 기획: Gemini 대화 → `games/rail-shift/GDD.md`
- 장르: 2D 탑다운 도트 전략 디펜스 + 로그라이트 · 플랫폼: PC·모바일 웹
- 엔진: 순수 HTML5 Canvas 단일 파일 `games/rail-shift/index.html`(라이브러리 없음, Phaser 이전은 규모가 커지면 검토)
- 핵심 루프: 준비(3택 객차 드래프트·순서 배치·강화) → 전투(열차 자동 주행·사격 + 분기점 레버 2개) → 특수 레일·과부하 → 보상
- 컨셉 아트: `games/rail-shift/concept/`(cars·monsters·hud)

## 구현 현황 (프로토타입 v1)
- 선로: 바깥 루프 + 안쪽 루프(코어 둘레), 레버 A(바깥↔안쪽 진입)·D(안쪽↔바깥 탈출), 객차는 기관차 경로 기록을 따라 곡선 주행
- 객차 6종: 기관총·화염·냉각·테슬라·박격포·자석/증폭, GDD 인접 시너지 전부 구현, ★2~5 강화(공격 +40%/단계), 판매 50%
- 특수 레일 3종(가속·증폭·충전), 과부하 5초 폭주 + 종료 시 1량 과열 정지
- 적 5종 + 분열 슬라임 소형, 5웨이브마다 보스(선로 빙결, 처치 시 하트 +1)
- 효과음(WebAudio 합성, 소리 켬/끔), 화면 흔들림·피격 플래시, 1x/2x 속도, 최고 기록 저장, 모바일 레버 버튼

## 밸런스 기준 (봇 테스트, 2026-12-12)
- 테스트: 주소 끝에 `#debug` → `window.__rs`(step·buy·wave·lever·up)로 빠른 자동 플레이. 시뮬 스크립트 예시는 이 스킬 '테스트 방법'.
- 목표 곡선: 아무 조작 없는 봇 3~7웨이브, 시너지 정렬+레버+강화 봇 8~14웨이브. 바꾼 뒤 이 범위를 벗어나면 되돌린다.
- 현재 수치: 열차 125px/s, 적 HP +10%/웨이브, 마릿수 6+2.5×웨이브, 웨이브 보상 60+12×웨이브, 보스 700HP(×0.7 스케일)
- 초반 완화(2026-12-13): 분열 소형 슬라임 HP 9, 슬라임 출현 25% → 6판 평균 조작 없음 봇 중앙값 6웨이브, 잘하는 봇 9~10웨이브(최고 15)
- 주요 누수: 박쥐(비행, 화염·박격포 무시) → 대공 카운터(테슬라·냉각·기관총) 비중이 승부처

## 테스트 방법
1. Playwright로 `index.html#debug` 열기 → `__rs.start()` → 카드 구매 `__rs.buy(i)` → `__rs.wave()` → `__rs.step(프레임수)` 반복
2. 웨이브별 `__rs.S().leaks`(누수 적 종류)·`hearts`·`gold` 기록 → 3판 이상 평균으로 판단
3. 화면은 데스크톱 1200px·아이폰 13 스크린샷으로 확인

## 다음 업그레이드 후보
- 맵 2~3종(8자형·다중 루프), 객차 드래그 정렬, 적 경로(성문→보행로) 다양화, 일일 시드 도전
- 컨셉 아트 스타일의 도트 스프라이트 제작(`pixelcore` 참고) 후 사각형 그래픽 교체

## 배운 점
- 적이 코어까지 걷는 시간이 열차 한 바퀴 시간보다 짧으면 레버 조작이 무의미해진다 → 성문을 모서리로 옮기고 적 속도를 낮춰 해결.
- 골드가 쌓이면 지루해진다 → 객차 강화(★)로 골드를 쓸 곳을 만든다.
