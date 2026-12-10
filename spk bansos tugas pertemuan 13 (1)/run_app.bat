@echo off
cd /d "%~dp0"
python main.py
if errorlevel 1 (
  echo.
  echo Aplikasi berhenti kerana ada error. Pastikan Python sudah terpasang.
  pause
)
