@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PY=.venv\Scripts\python.exe
echo ==========================================
echo   PCM26 青训加速（每月每项 +1，上限 90）
echo ==========================================
"%PY%" tools\youth_boost.py status
echo.
choice /c YN /n /m "现在结算成长吗（需要游戏已退出）? [Y/N] "
if errorlevel 2 goto end
echo.
"%PY%" tools\youth_boost.py apply
:end
echo.
pause