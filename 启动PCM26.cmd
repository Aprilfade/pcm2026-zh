@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PY=.venv\Scripts\python.exe
echo ==========================================
echo   PCM26 中文版启动器
echo   （青训 + 个人模式 + 钱包收入 + 启动）
echo ==========================================
echo.
echo [1/4] 青训/经理模式结算...
"%PY%" tools\youth_manager.py apply
echo.
echo [2/4] 个人模式结算...
"%PY%" tools\pcm2026_procyclist.py auto
echo.
echo [3/4] 个人钱包收入...
"%PY%" tools\pcm2026_wallet.py income
echo.
echo [4/4] 正在通过 Steam 启动 PCM26...
start "" "steam://rungameid/3936530"
timeout /t 3 >nul