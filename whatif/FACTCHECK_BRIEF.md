# 만약에 30편 사실 점검 지시서 (작업자용)

이 영어판은 외국인 시청자 대상 채널(Bit science)에 올라가요. 시청자가 댓글로 틀린 걸 바로 지적하니, 화면에 나오는 모든 숫자·주장이 믿을 만한 출처와 맞아야 해요.

## 편마다 할 일
1. 읽기: `episodes/epNN_*.py`의 TX['en'], TX['ko'](화면 글자 전부), FACTS, CHECKS, META(설명·고정 댓글·출처), 그리고 `out/whatifNN/upload_en.txt`, `upload.txt`.
   - #1만 예외: 화면 글자는 `render_whatif.py`의 TX 표(en·ko), 업로드 글은 `spec01_en.json`, `spec01.json`. #1을 고칠 땐 그 파일을 고치고 `WF_LANG=en python3 render_whatif.py whatif01_en.mp4`, `WF_LANG=ko python3 render_whatif.py whatif01.mp4`로 다시 만든 뒤 out/whatif01/video_en.mp4·video.mp4로 복사, 업로드 글은 `python3 /mnt/project-files/growth/meta.py spec01_en.json > out/whatif01/upload_en.txt` (ko도), 마지막 줄 '올릴 시간(KST)' 끝에 ' · 아동용 아님'을 붙이고 '제목 점수' 줄이 있으면 지우기.
2. 핵심 주장·숫자 목록 만들기(화면에 나오는 것 + 설명란 + 고정 댓글 + 제목).
3. 하나씩 WebSearch/WebFetch로 믿을 만한 출처(NASA, NOAA, USGS, NIST, ESA, 대학·논문, 기상청·NWS, 공식 기관, 백과 원문)와 대조. 블로그·AI 요약 사이트는 근거로 쓰지 말 것.
4. 계산은 python3로 다시 돌려서 확인(단위 변환 mph·miles·°F 포함, 반올림이 화면 표기와 맞는지).
5. 틀리거나 오해를 부르는 것: 편 모듈을 고쳐서 바로잡기(화면 글자·설명·출처 모두). 확실하지 않은 수치는 'about/약', 범위, 'could/수 있어요'로 표현을 낮추기. 화면 글자 폭 규칙은 EPISODE_BRIEF.md 그대로(1배 영문 33자/한글 16자, 2배 16/8, 3배 11/5).
6. 영어판에 한국어가 한 글자도 없는지: `python3 scan_lang.py epNN_이름 en` → 'OK' 여야 함(화면 글자·업로드 글). 한국어가 나오면 영어로 고치기. 한국어판 화면은 한국어가 맞음.
7. 모듈을 고쳤으면 `python3 whatif_core.py epNN_이름 package /mnt/project-files/new-formats/whatif/out/whatifNN` 로 다시 만들고 check.json의 en·ko growth.pass_all 둘 다 true 확인. 고친 장면은 still로 열어 보고 글자 잘림 없는지 확인.
8. 기록: `out/whatifNN/factcheck.json` 에 아래 형식으로 저장.
```
{"ep": NN, "status": "verified" 또는 "needs_attention", "checked_at": "2026-12-23",
 "claims": [{"claim": "...(영어)", "value": "...", "source": "출처 이름", "url": "https://...", "ok": true, "note": ""}],
 "fixes": ["무엇을 어떻게 고쳤는지"], "hangul_scan_en": "OK"}
```
   status는 모든 주장이 출처로 확인됐고 한글 검사 OK, 자동 검사 통과일 때만 verified.

## 하지 말 것
- whatif_core.py, render_whatif.py(#1 TX 표 제외), worldmap.py, chip.py, 다른 작업자 편 파일, 공용 도우미 파일(wk_lib.py, kit1016.py, wlib1723.py, kit2430.py)은 고치지 말 것. 도우미가 틀렸으면 자기 편 모듈 안에서 덮어쓰기.
- mcp__hearthbot__ 도구 쓰지 말 것. 업로드·게시 금지. 패키지 설치 금지.
- CPU 4개를 4명이 같이 쓰니 package는 한 번에 하나씩.

## 보고(마지막 메시지)
편마다 한 줄: 번호, verified/needs_attention, 확인한 주장 수, 고친 것(있으면 무엇이 틀렸고 무엇으로), 남은 의문.
