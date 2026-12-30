@echo off
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0uninstall_nego.ps1" %*
pause
