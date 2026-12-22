# 매일 도트 원리 5편 세이브본 만들기 (루틴 프롬프트 초안)
> 2026-12-22 이후로는 factory/run_day.md(2세대 공장 지시서)를 쓴다. 아래 1세대 내용은 기록용.
링크 메인 저장소 gogonaver12-bot/link 의 dot-principle-src 브랜치를 받아서 일한다(이 루틴엔 프로젝트 폴더가 안 붙을 수 있음).
1. dot-principle/topics.json에서 "done"이 없는 주제 5개를 고른다(기계식·전자식 짝이 있으면 둘 다 한 편 안에서 비교).
2. 편마다 dot-principle/episodes/epNNN-<id>/spec.json 작성: 질문형 제목, 4~6줄 설명, 단계 이름표 3~4개 자막, facts(주장·출처 URL·계산식), 태그 12~15개, 노래 설정(bpm·스타일·시드).
   사실은 웹에서 출처 페이지를 직접 읽고 쓴다. 숫자는 calc에 식으로.
3. (필수 기준, 민님 말 "무조건 실제랑 거의 같게", "비트 싱크는 무조건 적용") 그림은 실물·해부도와 거의 같게: 실제 사진·도면을 먼저 찾아 보고 모양·위치·색 구분을 맞춘다(예: heart_art.py처럼 입체 명암·실제 부품 배치). 핵심 동작은 모든 편에서 노래 박자에 맞춘다(오차 1ms 이내 확인).
   장면 코드 render_<id>.py 작성: render_c.py 구조 그대로(135x240 도트, 8배 확대, SONG 박자표 읽어 핵심 동작을 박·마디에 맞춤, 모든 장면 움직임, 1/N 느린 화면 구간, 단계 이름표, 위 자막 2줄+영어 1줄, 단순화 문구).
4. python3 dot-principle/make_package.py dot-principle/episodes/epNNN-<id> 실행. check.json에서 pass_motion·pass_loudness가 false면 고치고 다시.
5. 원리 점검 의견: crosscheck_prompt.md를 링크 메인 Actions의 AI 키로 ChatGPT(사실 오류)·Gemini(오해 소지)·NVIDIA(계산)에 역할 나눠 돌리고, 지적이 있으면 고친 뒤 check.json에 결과 저장. 키는 채팅·파일에 옮기지 않는다.
6. 화면 몇 장을 직접 보고 글자 겹침·잘림이 없는지 확인.
7. 완성 video.mp4, thumb.png, upload.txt를 dot-principle-media 브랜치 epNNN-<id>/ 에 올리고, 코드·spec은 dot-principle-src에 올린다. topics.json에 done 표시.
8. 업로드는 하지 않는다(민님이 직접 올림). 보고는 "오늘 5편 준비됨"과 편 제목 5개, 막힌 것만.
9. 한도에 걸리면(민님 말 "한도막히면 그작업하던거 다른ai한테가져가서 작업할수있도록"): 기다리지 말고 하던 일을 그대로 다른 AI로 넘겨 계속한다. 키는 링크 메인 Actions에서만 쓴다.
   넘기는 순서(역할이 겹치지 않게 한 편의 같은 단계만 넘김):
   - 대본·spec 작성: Claude → ChatGPT → Gemini
   - 원리 점검: ChatGPT(사실 오류)가 막히면 Gemini가 그 역할만 이어받고, Gemini(오해 소지)가 막히면 NVIDIA 무료 모델이 이어받는다. 한 AI가 두 역할을 동시에 맡지 않는다.
   - 계산 점검: NVIDIA → Groq 무료 모델 → 파이썬 계산(eval)
   넘길 때는 그 편의 spec.json과 지금까지 결과를 같이 넘기고, check.json에 어느 AI가 무엇을 했는지 적는다.
