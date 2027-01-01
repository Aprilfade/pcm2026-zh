@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0install_super.ps1" %*
set "result=%errorlevel%"
pause
exit /b %result%
