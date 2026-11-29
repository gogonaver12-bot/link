@echo off
chcp 65001 >nul
rem Google ARTEMIS (Apache-2.0): AI가 진짜 안드로이드 폰을 직접 조작(탭·스와이프·입력) — Claude Code에 MCP로 연결
rem 준비: 휴대폰 설정 - 휴대폰 정보 - 빌드번호 7번 탭(개발자 모드) - USB 디버깅 켜기 - PC와 USB 연결
where git >nul 2>nul || (echo Git이 필요해요: https://git-scm.com/download/win 설치 후 다시 실행 & pause & exit /b 1)
cd /d "%USERPROFILE%"
if not exist artemis git clone https://github.com/google/artemis.git
cd artemis
git pull --ff-only
echo.
echo [설치·실행] ADB·scrcpy·FFmpeg·Python(uv)을 자동으로 깔고 브라우저(localhost:8000)에 연결 마법사가 열려요.
echo  - 모델 키를 물으면 무료 Gemini 키를 넣으세요 (채팅·메모에 키 남기지 않기)
echo  - Claude Code 연결을 물으면 Y (또는 나중에: uv run artemis mcp --install all)
call start.bat
pause
