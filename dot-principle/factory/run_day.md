# 도트 원리 공장: 하루 작업 지시서 (2세대 기준)
기준(민님 말): "무조건 실제랑 거의 같게", "비트 싱크는 무조건 적용", 퀄리티는 보내 준 릴스 이상, 업로드는 안 함("내가 따로 올릴 테니까").
작업 위치: 링크 메인 gogonaver12-bot/link 의 dot-principle-src 브랜치(코드), 완성본은 dot-principle-media 브랜치. 키는 링크 메인 Actions에서만.

1. factory/queue.json 위에서 5개를 고른다(done 제외). beat가 null이면 make_beats.py에 그 주제(bpm·style)를 넣어 곡을 먼저 만든다(비트 담당 생성기 그대로, 28초 근처).
2. 5편을 하위 에이전트 5명에게 동시에 맡긴다. 지시는 factory/brief_template.md에 값만 넣어 쓴다. 한 편 = 한 에이전트 = 자기 파일 두 개만.
3. 돌아오면 편마다:
   - factory/check.py 통과(박자 강세 ≥2.5배, 북소리 오차 ≤20ms, 멈춤 ≤15프레임, -14 LUFS). 못 넘으면 그 편 에이전트에 고칠 점을 주고 다시.
   - 교차 점검(ai-relay, dp-crosscheck 브랜치): 사실(dp-facts 형식, Gemini) · 박자(dp-beat + .video, Gemini가 소리와 함께 봄) · 그림(dp-blind, 참고 릴스와 이름 가리고 3회 평균). 목표: 사실 오류 0, 박자 10, 그림 평균 8 이상.
   - 사실 지적은 고치고 다시 만든다.
4. 통과한 편: media 브랜치 epNNN-id/에 video.mp4·thumb.png·upload.txt·beat.mp3, src 브랜치에 코드·spec. queue.json에서 done으로 옮김. 재생 페이지(artifact LJ7m4cJ4m7iRkv7SxM7MN3)에 섹션 추가(먼저 다시 읽고 patch).
5. 한도 걸리면 기다리지 말고 같은 일을 다른 AI로(역할 안 겹치게): 사실 Gemini→ChatGPT→Groq, 박자·그림 영상 채점 Gemini 모델 순환(3.x flash들) → 그래도 막히면 check.py 숫자로 판정하고 다음 날 재채점. Claude 한도면 남은 편을 다음 실행으로 넘김.
6. 보고는 짧게: "오늘 N편 준비됨" + 제목 + 점수, 막힌 것만.
7. 실험(조사 결과): 5편 묶음마다 한 가지만 바꿔 본다(예: 12~15초 컷, 영어판, 시리즈 제목) — 올린 뒤 48시간 조회로 판단.
