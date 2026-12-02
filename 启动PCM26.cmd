@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PY=.venv\Scripts\python.exe
echo ==== PCM26 启动器（青训管理器） ====
"%PY%" tools\youth_manager.py apply
echo.
echo 正在通过 Steam 启动 PCM26...
start "" "steam://rungameid/3936530"
timeout /t 3 >nul