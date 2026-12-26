@echo off
title DroneOps Pakistan - Frontend (keep this window open)
cd /d "%~dp0frontend"
if not exist node_modules (
  echo First time: installing frontend libraries, 1-3 minutes...
  call npm install
)
echo.
echo Frontend starting: http://localhost:5173
echo Keep this window open. Press Ctrl+C to stop.
call npm run dev
pause
