# 검의 문장 — 자비스 인계

중세 판타지 도트 턴제 블록 퍼즐 배틀 게임 소스 전체(그림 포함)예요. 2026-12-22 판.

## 자비스로 이어서 작업하기
- `python -m mother code "projects/geom 에서 <할 일>"` (계획·만들기·검사를 서로 다른 AI가 맡고, 한도 걸리면 다음 AI로 넘김)
- 만들기 담당 모델 고정: 환경 변수 `CODER_BUILDER=공급자:모델` (예: `CODER_BUILDER=mistral:mistral-medium-latest`). 키가 없거나 한도면 자동으로 기본 순서로 돌아가요.
- 지금 Secrets에는 MISTRAL_API_KEY·OPENROUTER_API_KEY가 없어서 미스트랄 미디엄은 아직 못 불러요 (NVIDIA 무료 목록에도 없음). console.mistral.ai 무료 키를 Secrets에 MISTRAL_API_KEY로 넣으면 바로 쓸 수 있어요.

## 규칙·작업법
- chatgpt-skills/00-민님-작업-규칙.md, 01-검의문장-작업법.md, 검의문장-스킬모음.md
- 바꾼 뒤 꼭: `node build.js`, `HI=1 node test/headless.js`, `HI=0 node test/headless.js`, `node sim.js`
- 키·비밀 값은 코드에 쓰지 않기.
