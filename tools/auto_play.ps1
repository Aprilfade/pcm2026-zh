# PCM2026 自动挑战启动器
# 启动游戏 → 等待退出 → 自动检查赛季挑战（12 月自动结算 / 其他月份记录进度）
param(
    [string]$CloudDir = "C:\Users\ice\AppData\Roaming\Pro Cycling Manager 2026\Cloud\76561198399095160",
    [string]$GameExe = "D:\Steam\steamapps\common\Pro Cycling Manager 2026\PCM\Binaries\Win64\PCM-Win64-Shipping.exe",
    [string]$GameArgs = ""
)
$ErrorActionPreference = "Continue"
$root = Split-Path $PSScriptRoot -Parent
$python = Join-Path $root ".venv\Scripts\python.exe"
$tool = Join-Path $root "tools\season_challenge.py"

if (-not (Test-Path $GameExe)) {
    Write-Host "找不到游戏 exe：$GameExe" -ForegroundColor Red
    Read-Host "按回车关闭"
    exit 1
}

Write-Host "正在启动游戏（不经 Steam 启动器）..."
if ($GameArgs -ne "") {
    $game = Start-Process -FilePath $GameExe -ArgumentList $GameArgs -WorkingDirectory (Split-Path $GameExe) -PassThru
} else {
    $game = Start-Process -FilePath $GameExe -WorkingDirectory (Split-Path $GameExe) -PassThru
}
Write-Host "游戏已启动 (PID $($game.Id))，正常游玩即可。退出游戏后会自动检查赛季挑战。"
$game.WaitForExit()

Write-Host ""
Write-Host "游戏已退出，检查赛季挑战..."
if (Test-Path $python) {
    & $python $tool auto --cloud $CloudDir
} else {
    Write-Host "找不到 .venv 里的 Python，跳过自动结算" -ForegroundColor Yellow
}
Write-Host ""
Read-Host "按回车关闭本窗口"
