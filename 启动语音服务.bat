@echo off
chcp 65001 >nul
cd /d D:\pcm2026-tts\CosyVoice-main
echo 正在启动派蒙语音服务...
"D:\pcm2026-tts\.venv-cv310\Scripts\python.exe" "D:\Desktop\work\pcm2026-汉化\tools\cosyvoice_server.py"
pause
