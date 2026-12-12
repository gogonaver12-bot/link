@echo off
rem JARVIS PC 프로그램 — 더블클릭하면 자비스 앱이 브라우저로 열리고, 명령은 이 PC에서 바로 실행돼요.
chcp 65001 >nul
cd /d "%~dp0"
where python >nul 2>nul || (echo 파이썬이 없어요: https://www.python.org/downloads/ 에서 설치 후 다시 실행 & pause & exit /b)
if not exist .venv (python -m venv .venv)
call .venv\Scripts\activate.bat
python -m pip install -q -r requirements.txt
git pull -q --rebase --autostash origin main 2>nul
python -m mother app
pause
