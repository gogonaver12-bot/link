# 작업 규칙 (이 저장소를 쓰는 모든 세션 공통)

## 보고 방식
- 한국어로 **결과만** 3문장, 많아도 5문장. 과정 설명이나 선택지를 늘어놓지 않고 쉬운 말로 쓴다.
- 사용자가 묻기 전에 필요한 다음 행동을 1줄로 미리 알려준다.
- 토큰 최소화: 필요한 파일 부분만 읽고, 이미 확인한 사실은 다시 확인하지 않는다.

## 에러 처리
- 코드 에러는 묻지 말고 원인을 찾아 직접 고친다 → `python -m pytest -q` 통과 확인 → 작업 브랜치에 커밋·푸시.
- 세션을 시작하면 `data/errors.jsonl`에 새 에러가 있는지 먼저 보고, 있으면 고친다.
- 결제, 계정, 키 입력, 삭제, main 병합은 사용자 확인을 받는다(한 줄로 요청).

## 보안·원칙
- 키와 계정 정보는 GitHub Secrets나 `.env`에만 둔다. 코드·로그·채팅에 키 값을 노출하지 않는다.
- 불법·약관위반 수단(가짜 계정 대량생성, 허위리뷰, 스팸, 무단 재업로드)은 쓰지 않는다.

## 키·클로드 코드식 AI (2026-12-22)
- API 키가 필요하면 `mother/keys.py`(`keys.get("엔비디아")`)로 찾는다. Actions는 `toJSON(secrets)`로 링크 메인 Secrets 전부를 연다(새 키도 자동). 키 값은 출력·저장 금지, 기록엔 이름만(`data/keys_status.json`).
- 다른 AI에게 코드·게임·자동화를 맡길 땐 `python -m mother code "할 일"` (계획·만들기·검사 서로 다른 AI, 한도 걸리면 다음 AI, 작업 방식은 `skills/claude-code-mindset.md`). Actions: `ai-agent.yml` 또는 `jarvis/agent_tasks/*.txt` 푸시. 앱: 명령 시트의 "클로드 코드처럼 만들기" 버튼.

## 클로드 유료 키 (민님 지정 2026-12-26)
- `CLAUDE_API_KEY`는 무거운 작업(`config.yaml`의 `claude.heavy`)만, 한 달 만 원 안에서만 쓴다. 가벼운 작업은 무료 키. Claude 호출은 반드시 `mother/llm.py`의 `call`·`ask_json`으로(`mother/wallet.py`가 부르기 전에 한도를 막음). 다른 곳에서 직접 부르지 않는다.
- 장부는 `claude-budget` 가지 `ledger.json`. 지우거나 되돌리지 않는다(없으면 클로드를 아예 안 부름).

## 구조
- `mother/` 마더 에이전트(CEO·팀·사업·AI 17종 라우터) · `agents/*.yaml` 팀 · `config.yaml` 설정
- `shorts_factory/` 숏츠 자동 제작 · `jarvis/jobs.json` 작업큐 · `data/` 장부·평가·에러 · `reports/` 결과
- 예정: PC 버전(`jarvis-ai-hub`, 윈도우 로컬 데이터)을 이 저장소로 통합. 데이터는 `data/` 형식으로 가져오고, 기능은 `mother/` 모듈로 합친다.

## 통합 스킬·프롬프트·에이전트 (모든 세션 공통)
- 회사 스킬은 `skills/*.md`, 에이전트는 `agents/*.yaml`가 원본이다. `python -m mother hub`(또는 매일 자동)로 `.claude/skills/`·`.claude/agents/`에 묶여, 이 저장소를 여는 모든 세션이 자동으로 쓴다. `.claude/` 자동 생성본은 직접 고치지 말고 원본을 고친다.
- 일을 시작하기 전에 `python -m mother search all "할 일"`로 이미 있는 스킬·에이전트부터 찾고, 없을 때만 skills.sh(공식 출처·설치 1,000+ 우선)에서 하나만 가져온다. 목록: `skills/INDEX.md`.
- 다른 저장소(jarvis-ai-hub·영상 공장·AI 협업)의 프롬프트·규칙은 사용자 승인(2026-11-26)으로 `prompts/<저장소>/`에 공개 통합했다. 키·계정 정보는 옮기지 않는다(통합 전 검사함).

## 게임 제작 방식 (사용자 지정 2026-12-03)
- 게임은 코드를 매번 새로 짜지 않고 **스킬·프롬프트·에이전트를 업그레이드하는 방식**으로 만든다. 모든 게임 공통: `skills/game-dev-core.md` · `prompts/game/prompts.md` · `agents/game_dev.yaml`. 게임별: `skills/game-<프로젝트>.md` 프로필(새 게임은 `prompts/game/new-project-template.md`로 시작).
- 개선점이 생기면 원본(스킬·프롬프트·에이전트)을 고치고 `python -m mother hub`로 묶는다. 나중에 게임 전용 세션에 이 묶음을 그대로 옮겨 업그레이드한다.
- 공유·외부개발용 사본: `gogonaver12-bot/broken-crown-kit`(비공개). 게임 스킬·프롬프트·에이전트를 고치면 키트에도 같이 반영한다.
- 자동 반영: main에 게임 파일이 바뀌거나 매일 08:17 KST에 `.github/workflows/game-kit-sync.yml`이 키트로 복사한다(`KIT_TOKEN` 시크릿 필요). 수동: `bash tools/game/sync_kit.sh <키트 폴더>`.
- 기존 게임 IP 복제 금지(이름·캐릭터·그림·레벨), 장르·메커니즘 참고와 사용자 자체 디자인만 사용.

## 채널 성장 · 숏츠 운영 (2026-12-28)
- 비트머신·블록sull·Bit Science·몸 상식 과학의 영상 작업을 시작하기 전에 `skills/shorts-channel-growth.md`를 읽는다. 채널별 성과·공개 레퍼런스·실험 결과에서만 가설을 갱신하고, 조회수·구독자·좋아요를 보장하거나 없는 Studio 지표를 추정하지 않는다. 기존 원본·업로드 방식 보존, 새 영상 기획부터 반영. 유료 API·결제·공개 업로드·main 병합은 사용자 승인 범위에서만 한다.
