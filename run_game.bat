@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
    py play_robocode.py
) else (
    python play_robocode.py
)
if errorlevel 1 pause
endlocal
