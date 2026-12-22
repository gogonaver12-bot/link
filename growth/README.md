# growth — 쇼츠 구독자 늘리기 키트 (공장 스레드용)
- rules.json: 공통 규칙 + 채널별(blocksull, beatmachine, beatscience) 제목 틀·끝 장면 문구·고정 댓글·올릴 시간.
- check_growth.py 영상.mp4 --channel 채널: 첫 소리 ≤0.15초, 첫 움직임 ≤0.2초, 길이, 멈춘 화면, 끝 3초 소리, 반복 재생 이음새(첫·끝 화면 차이 ≤18), -14 LUFS. 기존 공장 check 다음에 돌리기.
- meta.py spec.json: 제목·설명(다음 편 안내)·태그·고정 댓글·관련 동영상·올릴 시간 생성.
- 발견: 기존 ep002 시계·신입 관리자 편은 이음새 차이 44 → 끝 장면을 첫 장면 구도로 돌아오게 하면 반복 재생 조회가 늚. 새 편부터 적용(기존 편 수정 안 함).
- 새 형식 시험: ../new-formats/whatif/ (render_whatif.py, worldmap.py, whatif01.mp4, upload.txt).
