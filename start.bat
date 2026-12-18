@echo off
rem Starts ReelForge at http://localhost:7860 and opens your browser. Keep this window open while you use it.
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo ReelForge is not installed yet. Double-click install.bat first.
  pause
  exit /b 1
)
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
".venv\Scripts\python.exe" app\server.py %*
pause
