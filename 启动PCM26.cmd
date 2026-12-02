@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PY=.venv\Scripts\python.exe
echo ==========================================
echo   PCM26 中文版启动器
echo   （青训管理器 + 个人模式防衰退 + 启动）
echo ==========================================
echo.
echo [1/3] 青训/经理模式结算...
"%PY%" tools\youth_manager.py apply
echo.
echo [2/3] 个人模式结算...
"%PY%" tools\pcm2026_procyclist.py auto
echo.
echo [3/3] 正在通过 Steam 启动 PCM26...
start "" "steam://rungameid/3936530"
timeout /t 3 >nul