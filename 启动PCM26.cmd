@echo off
chcp 65001 >nul
cd /d "%~dp0"
start "" ".venv\Scripts\pythonw.exe" "tools\pcm2026_launcher_gui.py"