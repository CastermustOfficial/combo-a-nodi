@echo off
title Combo a nodi
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 app.py
) else (
  python app.py
)
if errorlevel 1 (
  echo.
  echo Non riesco ad avviare il programma. Serve Python 3.8 o successivo, a 64 bit: https://www.python.org/downloads/
)
pause
