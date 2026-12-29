@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONDONTWRITEBYTECODE=1
set PYTHONUTF8=1
echo [채널 한 번에 연결] 브라우저 창에서 이어서 해 주세요
python google_login_all.py %*
if errorlevel 9009 echo 파이썬이 없어서 못 열었어요. 링크 앱의 채널 한 번에 연결 버튼을 써 주세요. & pause
