@echo off
REM AI Royale launcher: starts the local proxy, then opens the game.
cd /d "%~dp0"
where node >nul 2>nul
if errorlevel 1 (
  echo Node.js is required. Install it from https://nodejs.org then re-run.
  pause
  exit /b 1
)
start "AI Royale Proxy" cmd /k node "%~dp0proxy.js"
timeout /t 1 >nul
start "" "%~dp0ai-royale.html"
