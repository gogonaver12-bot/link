@echo off
chcp 65001 >nul
cd /d %~dp0
title Adobe Stock 이미지 4배 키우기
where python >nul 2>nul
if errorlevel 1 (
  echo 파이썬이 없어요. python.org 에서 설치할 때 "Add python.exe to PATH" 를 체크해 주세요.
  pause
  exit /b 1
)
python stock_upscale.py %*
if not "%1"=="auto" pause
