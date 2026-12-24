# game-studio
게임 전용 폴더. 게임 기획·모델링 같은 일을 역할별로 다른 AI에게 맡긴다.
자비스(`mother/`, `jarvis/`, `ai-relay/`)와 따로 돌고, 같이 쓰는 건 Actions Secrets의 키뿐이다.

## 역할 (겹치지 않음)
| 역할 | 먼저 맡는 AI | 맡는 것 |
|---|---|---|
| 기획 `planning` | 제미나이 Pro | 핵심 재미, 규칙, 숫자 |
| 모델링 `modeling` | 챗GPT | 블렌더 모델 모양, 비율, 재질 |
| 애니메이터 `animator` | NVIDIA | 뼈대, 자세, 키프레임 |
| 모션 `motion` | Qwen (Groq) | 동작 연결, 이동, 카메라 |
| 이펙트 `effects` | 제미나이 Flash | 타격, 스킬, 빛 |
| 검수 `review` | gpt-oss (Groq) | 앞 역할 결과 확인, 합격·불합격 (직접 고치지 않음) |

먼저 맡는 AI가 막히면(한도, 키 오류) `roles.json`의 다음 AI가 같은 일을 이어받는다. 뒤 역할은 앞 역할의 결정을 받아서 일한다.
지시문은 `roles/*.md`, 모든 역할 공통 규칙은 `roles/_common.md`.

## 잠금
저장소와 실행 로그가 공개라서 기획과 답은 [age](https://age-encryption.org)로 잠근 것만 올린다.
- `recipient.txt`는 **잠그기만** 되는 공개 열쇠다. 푸는 열쇠는 Actions가 돌 때마다 `GROQ_API_KEY` 시크릿에서 다시 계산하고 저장하지 않는다.
- 할 일과 답도 잠긴다. 답을 푸는 열쇠는 부른 쪽이 매번 새로 만들고, 끝나면 사라진다.
- 남에게 보이는 것: 이 폴더의 코드와 역할 지시문, 잠긴 파일의 이름과 크기, 어떤 AI가 답했는지, 실행 시각.
- 평문 원본은 저장소에 절대 커밋하지 않는다. `locked/`에는 `.age`만 들어간다. 파일 이름에도 내용을 적지 않는다.
- 저장소에 쓸 수 있는 사람은 워크플로를 바꿔 풀 수 있다. 쓰기 권한을 함부로 주지 않는다.
- 맡긴 AI 회사는 푼 내용을 받는다. 특정 회사를 빼려면 `--skip gemini,geminiflash`처럼 적는다.
- `GROQ_API_KEY`를 바꾸면 예전 잠긴 파일은 안 풀린다. 원본을 저장소 밖에 꼭 두고, 새 `recipient.txt`(실행 로그의 `RECIPIENT` 줄)로 다시 잠근다.

## 쓰는 법 (`age`, `gh` 필요)
```
node game-studio/box.js lock <밖에 둔 원본.md> <영어-이름>     # 그다음 locked/*.age 커밋
node game-studio/box.js ask <할일.md> --roles planning,modeling --plans <이름> --out <밖의 폴더>
node game-studio/box.js export --out <밖의 폴더>              # 잠긴 기획 전부 풀어 받기
node game-studio/test/selftest.js
```
`ask`는 끝날 때까지 켜 두어야 한다. 중간에 끄면 그 답은 아무도 못 여니 다시 부른다.

## 완성 무렵: 민님이 직접 여는 파일
`export`로 푼 뒤 `node game-studio/kit.js <푼 폴더> <나갈 폴더>`를 하면 `open.html`과 `unlock.txt`가 나온다.
윈도우에서 `open.html`을 더블클릭하고 `unlock.txt`를 고르면 열린다. `unlock.txt`는 저장소에 넣지 않는다.
