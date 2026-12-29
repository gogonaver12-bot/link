# handoff
Claude가 한도로 멈추면 다른 AI가 하던 일을 이어받는다. Claude가 꺼져 있어도 GitHub에서 혼자 돈다.

- 10분마다 확인(깃허브가 자주 건너뛰어 실제로는 더 뜸함): `state.json`의 beat와 이 저장소의 마지막 Claude 커밋이 둘 다 90분 넘게 조용하면 시작한다.
- 할 일마다: 만드는 AI → 자동 시험(인터넷·키 없는 상자) → **만들지 않은** AI가 검수. 떨어지면 최대 4번 고친다. 막힌 AI는 다음 AI로 넘어간다(순서는 `run.js`의 `CHAIN`).
- 시작 전에 읽는 것(`brief.js`): `brain.age`(인수인계 지침, 역할 글, 장부. 넘길 때마다 새로)와 `skills.age`(스킬 글). 목록을 보고 스킬을 고르고, 스킬에서 옮긴 문장이 진짜 있어야 통과한다. 읽은 스킬과 쓴 곳은 결과의 `read`에 남는다.
- 큰 일(`split: N`)은 겹치지 않는 몫을 먼저 정하고 다른 AI들이 동시에 한다. 한 데까지는 `out/<이름>.carry.age`에 바로바로 남아 다음 AI가 거기서 잇는다. 만든 AI는 나중 실행에서도 검수하지 않는다.
- 한도가 가까운 AI(남은 횟수 15% 아래, 한 시간 안에 연달아 두 번 막힘)는 뒤로 뺀다(`state.json`의 usage). 검수할 AI만 막히면 실패로 안 세고 기다린다.
- 결과는 `out/<이름>.v<판>.age`에 새로 남고 원본은 아무것도 안 바뀐다. 게임에 넣는 건 Claude가 돌아와 확인한 뒤.
- 공개 저장소라 할 일·인계 글·결과는 모두 잠긴 채로만 올라간다(잠금은 `game-studio/lib.js`, 푸는 열쇠는 Actions 안에만). 이름에도 내용을 적지 않는다.
- 코드에는 자동 시험이 꼭 있어야 한다. 글(role text)은 시험 없이도 되고, 그때는 언어·길이만 기계로 보고 검수를 거친 초안(draft)으로 남는다. 초안의 재미와 사실은 Claude가 다시 본다. 그림, 손맛, 결정은 넣지 않는다.
- `signal.json`(언제까지 한도인지, 시각만)이 이 가지에 올라오면 예약을 기다리지 않고 바로 시작한다. 비공개 장부의 `baton.py limit`이 올린다.
- 넣은 일은 Claude가 일하는 중이어도 바로 시작하고, 남은 일이 있으면 다음 실행을 스스로 불러 다 할 때까지 계속한다. Claude가 직접 할 수도 있는 일은 `wait`로 넣으면 멈췄을 때만 한다(직접 하기로 하면 `taken`).
- `repeat=N`은 다른 일이 다 떨어졌을 때 하는 '늘 있는 일'. 앞에 나온 것과 겹치지 않게 N번까지 하고 멈춘다. 돌아온 Claude가 읽고 다시 채운다.
- 예약은 main의 `handoff.yml`이 맡고, 데이터는 이 가지(handoff)에만 있다.

## 사용량 90%를 넘으면 (Claude가 할 일은 이 한 줄, 폴더도 필요 없음)
```
gh api -X POST repos/gogonaver12-bot/link/actions/workflows/handoff.yml/dispatches -f ref=main -f 'inputs[limit_until]=<한도가 풀리는 시각, 예 2026-12-25T03:50:00+09:00>'
```
바로 시작하고, 그 시각까지 매시간 남은 할 일을 다른 AI가 맡는다. 시각이 지나면 저절로 풀린다. 먼저 풀려면 `off`. 돌아오면 `pull`로 결과를 받는다.

Claude 세션이 쓰는 법: 이 가지만 받은 **전용 폴더**에서 (`git clone --depth 1 -b handoff …`, 저장 때 폴더를 최신으로 되돌림)
```
node handoff/claude.js add <할일.json> <이름>    # 멈추기 전에 다음 할 일을 넣어 둔다
node handoff/claude.js context <인계글.md>       # 결정이 바뀌면 갱신
node handoff/claude.js go                        # 한도가 거의 찼을 때 바로 넘기기
node handoff/claude.js status / pull <밖의 폴더> / taken <이름> / beat
node handoff/claude.js skills <스킬 폴더>         # 읽을 스킬 바꾸기. take는 비공개 장부의 baton.py handover가 부른다
node handoff/test/selftest.js && bash handoff/test/main.sh
```
할 일 칸: title, role(code|text), task, outputs[], check, check_files{}, files{}(참고 원본, 선택). 시험은 마지막 줄에 `CHECK_OK`를 찍어야 통과.
