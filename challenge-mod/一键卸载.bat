@echo off
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0uninstall_challenge.ps1" %*
pause
