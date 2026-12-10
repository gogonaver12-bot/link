# 도구 검증 기록 (skills/tool-verification.md 형식)

| 계정(게시물) | 찾은 것 | 판정 |
|---|---|---|
| claude.jipsa (Dgo_OADINJ8) | yt-dlp (yt-dlp/yt-dlp, Unlicense) | 이미 있음 — 설치돼 있고 tools/game/video_frames.py가 사용 |
| claude.jipsa (Dgo_OADINJ8) | watch (bradautomates/claude-video, MIT) | 기능만 반영 — 장면 전환 추출을 video_frames.py에 직접 구현. 플러그인 설치는 승인 필요(세션 시작 훅, Gemini 엔진은 영상이 구글로 전송·키 필요) |
| claude.jipsa (Dgo_OADINJ8) | earshot (Leonxlnx/earshot, MIT) | 기능만 반영 — 효과음 시각(소리 지도)을 직접 구현. 효과음 생성 프로그램·MCP 설치는 승인 필요(PyPI 같은 이름 다른 프로젝트 주의) |
| claude.jipsa (Dgo_OADINJ8) | Agent Reach (Panniantong/Agent-Reach, MIT) | 승인 필요 — 인스타·X·레딧은 로그인 쿠키·전용 브라우저 필요(계정 위험), 유튜브 검색·자막만 무로그인 |
| claude.jipsa (Dgo_OADINJ8) | OpenMontage (OpenMontageInc/OpenMontage, AGPL-3.0) | 승인 필요 — AGPL, AI 영상·음성 유료 API 연결 시 영상마다 비용 |
| claude.jipsa (Dgo_OADINJ8) 2차 | watch·earshot·Agent Reach 설치 시도 | 설치 차단 — 이 클라우드 세션 보안 검사가 외부 프로그램 설치(git·PyPI)를 막음. 대신 장면 자동 선별·시각 표시·장면/소리/자막 시간표를 직접 구현. 내 PC 세션에서는 설치 가능 |
| moodmode.ai 칼럼(얼굴 없는 유튜브) | cinematic-skill (Moh4696/cinematic-skill, MIT, ★1.7k·커밋 3개) | 승인 필요 — 무료(skia·numpy·pillow·ffmpeg, 키 없음, 위키미디어 공개 이미지)지만 curl\|bash 설치가 매번 원격 main을 받아 실행. 설치하려면 커밋 고정 후 코드 점검. 아이디어(첫 5초 궁금증·날짜/숫자 크게·출처 credits.md·9:16 동시 제작)는 shorts_factory에 그대로 적용 가능 |
| haebuhak.daonseojae.com (근육 해부학 광고) | 판매 페이지 | 확인 불가 — 사이트가 자동 접속 차단(403). 우회하지 않음. 화면 캡처·본문 붙여넣기로 받으면 분석 |
| 유튜브 쇼츠 ZzHRAvOF-PM(오피스·포토샵 무료 근황)·ffUD61ps4LY(안 쓰는 삼성폰 홈서버) | 제목만 확인 | 확인 불가 — 유튜브가 클라우드 접속을 봇으로 막음(로그인 요구). 영상 파일·자막 받으면 video_frames.py로 분석 |
| 유튜브 커뮤니티 글 Ugkxq1kmeraPyzUw… | — | 404(삭제·비공개) |
