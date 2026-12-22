# 도트 원리 채널 제작 틀
한 편 = episodes/<id>/ 폴더 하나. spec.json(대본·사실·출처·태그·노래 설정) + 장면 코드(renderer).
`python3 make_package.py episodes/<id>` 하면 순서대로:
1. 노래 따로 작곡 (../music_make.py, 스타일 calm/bright/drive, 박자표 song.json)
2. 장면 렌더: 장면 코드가 SONG 박자표를 읽고 움직임을 박/마디에 맞춤 (예: ../render_c.py 심장)
3. 점검: 0.5초 넘게 멈춘 화면 없음, -14 LUFS, 계산 사실 확인 → check.json
4. 썸네일 thumb.png (1080x1920, 큰 질문 제목)
5. 올리기용 upload.txt (제목, 설명, 출처, 태그)
다른 노래에 맞출 땐: ../beat_analyze.py 노래파일 결과.json (박 오차 약 25ms 이내로 시험함).
원리 점검 의견(한도 걸리면 routine_prompt.md 9번대로 다른 AI로 넘김): crosscheck_prompt.md를 링크 메인 Actions에서 ChatGPT·Gemini·NVIDIA에 역할 나눠 돌림.
주제 목록: topics.json (기계식 vs 전자식 짝 26개).
업로드는 민님이 직접. 완성 묶음은 재생 페이지 + 링크 메인 dot-principle-media 브랜치(폰에서 받기용).
