@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PY=.venv\Scripts\python.exe
echo ==========================================
echo   PCM26 个人钱包
echo ==========================================
"%PY%" tools\pcm2026_wallet.py status
echo.
echo   [1] 状态恢复        2 万
echo   [2] 经纪人          30 万
echo   [3] 年轻 1 岁       100 万
echo   [4] 结算收入
echo   [0] 退出
echo.
choice /c 12340 /n /m "请选择: "
if errorlevel 5 goto end
if errorlevel 4 goto income
if errorlevel 3 goto age
if errorlevel 2 goto agent
if errorlevel 1 goto restore
:restore
"%PY%" tools\pcm2026_wallet.py buy restore
goto end
:agent
"%PY%" tools\pcm2026_wallet.py buy agent
goto end
:age
"%PY%" tools\pcm2026_wallet.py buy age
goto end
:income
"%PY%" tools\pcm2026_wallet.py income
:end
echo.
pause