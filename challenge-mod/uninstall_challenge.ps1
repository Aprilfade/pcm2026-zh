[CmdletBinding()]
param(
    [string]$GamePath = '',
    [switch]$Force
)
$ErrorActionPreference = 'Stop'
$Here = Split-Path -Parent $MyInvocation.MyCommand.Path
function Resolve-GameRoot {
    param([string]$Given, [string]$RepoRoot)
    $candidates = @()
    if ($Given) { $candidates += $Given }
    $steamPath = $null
    try { $steamPath = (Get-ItemProperty -Path 'HKCU:/Software/Valve/Steam' -ErrorAction Stop).SteamPath } catch {}
    $libs = @()
    if ($steamPath) {
        $libs += $steamPath
        $vdf = Join-Path $steamPath 'steamapps\libraryfolders.vdf'
        if (Test-Path -LiteralPath $vdf) {
            $txt = [System.IO.File]::ReadAllText($vdf)
            foreach ($m in [regex]::Matches($txt, '"path"\s+"([^"]+)"')) {
                $libs += ($m.Groups[1].Value -replace '\\\\', '\')
            }
        }
    }
    foreach ($lib in $libs) { $candidates += (Join-Path $lib 'steamapps\common\Pro Cycling Manager 2026') }
    $candidates += 'D:/Steam/steamapps/common/Pro Cycling Manager 2026'
    $candidates += 'C:/Program Files (x86)\Steam\steamapps\common\Pro Cycling Manager 2026'
    foreach ($c in $candidates) {
        if ($c -and (Test-Path -LiteralPath (Join-Path $c 'PCM\Content\Paks'))) { return (Resolve-Path -LiteralPath $c).Path }
    }
    throw '未找到游戏目录（含 PCM\Content\Paks）。请用 -GamePath 指定，例如：.\install_challenge.ps1 -GamePath "D:/Steam/steamapps/common/Pro Cycling Manager 2026"'
}

function Assert-GameNotRunning {
    $procs = @(Get-Process -Name 'PCM', 'PCM-Win64-Shipping' -ErrorAction SilentlyContinue)
    if ($procs.Count -gt 0) { throw '检测到游戏仍在运行。请先完全退出 PCM26 后再执行安装或卸载。' }
}

function Get-SteamBuildId {
    param([string]$GameRoot)
    $acf = $null
    $dir = $GameRoot
    for ($i = 0; $i -lt 4 -and $dir; $i++) {
        $cand = Join-Path $dir 'appmanifest_3936530.acf'
        if (Test-Path -LiteralPath $cand) { $acf = $cand; break }
        $parent = Split-Path $dir -Parent
        if ($parent -eq $dir) { break }
        $dir = $parent
    }
    if (!$acf) { throw "未找到 Steam 应用清单 appmanifest_3936530.acf（从 $GameRoot 向上查找）" }
    $txt = [System.IO.File]::ReadAllText($acf)
    $m = [regex]::Match($txt, '"buildid"\s+"(\d+)"')
    if (!$m.Success) { throw "无法从 $acf 解析 buildid" }
    return $m.Groups[1].Value
}

$statePath = Join-Path $Here 'install_state.json'
$manifestPath = Join-Path $Here 'manifest.json'
$pakName = 'PCM26Challenge_P.pak'
$pakSha = $null
if (Test-Path -LiteralPath $manifestPath) {
    $m = Get-Content -LiteralPath $manifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($m.pak_name) { $pakName = [string]$m.pak_name }
    if ($m.pak_sha256) { $pakSha = ([string]$m.pak_sha256).ToLowerInvariant() }
}
$state = $null
if (Test-Path -LiteralPath $statePath) {
    $state = Get-Content -LiteralPath $statePath -Raw -Encoding UTF8 | ConvertFrom-Json
}
Assert-GameNotRunning
if ($GamePath) {
    $game = Resolve-GameRoot -Given $GamePath -RepoRoot $Here
} elseif ($state -and $state.game_path) {
    $game = Resolve-GameRoot -Given ([string]$state.game_path) -RepoRoot $Here
} else {
    $game = Resolve-GameRoot -Given '' -RepoRoot $Here
}

$dst = Join-Path (Join-Path (Join-Path $game 'PCM\Content\Paks') '~mods') $pakName
if (Test-Path -LiteralPath $dst) {
    $curSha = (Get-FileHash -LiteralPath $dst -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($pakSha -and $curSha -ne $pakSha -and !$Force) {
        throw "目标 pak 哈希与本 Mod 记录不一致（可能已被第三方替换）：$dst 。为保护其他文件拒绝删除；确认要删除可加 -Force。"
    }
    Remove-Item -LiteralPath $dst -Force
    Write-Host "已移除 $dst"
} else {
    Write-Host '未检测到已安装的 Mod pak（无需删除）。'
}

if ($state) {
    if ($state.backup_old_pak -and (Test-Path -LiteralPath ([string]$state.backup_old_pak))) {
        Copy-Item -LiteralPath ([string]$state.backup_old_pak) -Destination $dst -Force
        Write-Host ("已恢复安装前原有同名 pak：{0}" -f $state.backup_old_pak)
    }
    if ($state.moved_conflicts) {
        $modsDir = Join-Path (Join-Path $game 'PCM\Content\Paks') '~mods'
        foreach ($conf in @($state.moved_conflicts)) {
            if ($conf -and (Test-Path -LiteralPath ([string]$conf))) {
                $name = Split-Path ([string]$conf) -Leaf
                $target = Join-Path $modsDir $name
                if (!(Test-Path -LiteralPath $target)) {
                    Copy-Item -LiteralPath ([string]$conf) -Destination $target -Force
                    Write-Host ("已恢复之前隔离的文件：{0}" -f $name)
                }
            }
        }
    }
}
if (Test-Path -LiteralPath $statePath) { Remove-Item -LiteralPath $statePath -Force }
Write-Host ''
Write-Host '卸载完成，游戏 PCM.cxe 已恢复原样加载（未改动任何原版 pak、DLL 或存档）。' -ForegroundColor Green
