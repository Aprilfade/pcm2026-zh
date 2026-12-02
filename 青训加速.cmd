@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PY=.venv\Scripts\python.exe
echo ==========================================
echo   PCM26 青训管理器（成长/续约/目标奖励）
echo ==========================================
"%PY%" tools\youth_manager.py status
echo.
choice /c YN /n /m "现在结算吗（需游戏已退出）? [Y/N] "
if errorlevel 2 goto end
echo.
"%PY%" tools\youth_manager.py apply
:end
echo.
pause