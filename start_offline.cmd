@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
    python start_offline.py
) else (
    py -3 start_offline.py
)
pause
