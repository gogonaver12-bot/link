---
name: game-rail-shift
description: "Use when working on the web game '레일 시프트: 무빙 포트리스' (Rail-Shift Defense) — armed-train rail tower defense; its GDD, prototype, balance numbers and test bot; load game-dev-core first for the shared workflow"
---
<!-- 자동 생성: skills/game-rail-shift.md 에서 (mother hub sync) -->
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
