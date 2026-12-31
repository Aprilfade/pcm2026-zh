@echo off
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install_challenge.ps1" %*
pause
