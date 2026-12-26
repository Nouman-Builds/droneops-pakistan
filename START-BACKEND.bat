@echo off
title DroneOps Pakistan - Backend (keep this window open)
cd /d "%~dp0backend"
echo Installing/checking backend libraries...
python -m pip install -r requirements.txt
echo Seeding demo users and drones (safe to run again)...
python -m app.seed
echo.
echo Backend starting: http://localhost:8000/docs
echo Keep this window open. Press Ctrl+C to stop.
python -m uvicorn app.main:app --reload --port 8000
pause
