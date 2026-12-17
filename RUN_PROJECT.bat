@echo off
setlocal
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0run_all.ps1"
set "run_result=%ERRORLEVEL%"
echo.
if not "%run_result%"=="0" echo Project run ended with an error. Read the message above.
pause
exit /b %run_result%
