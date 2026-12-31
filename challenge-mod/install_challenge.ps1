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
    throw '未找到游戏目录（含 PCM\Content\Paks）。请用 -GamePath 指定，例如：.\install_nego.ps1 -GamePath "D:/Steam/steamapps/common/Pro Cycling Manager 2026"'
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

$manifestPath = Join-Path $Here 'manifest.json'
if (!(Test-Path -LiteralPath $manifestPath)) { throw "缺少 manifest.json：$manifestPath" }
$manifest = Get-Content -LiteralPath $manifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
$pakName = [string]$manifest.pak_name
$pakSha = ([string]$manifest.pak_sha256).ToLowerInvariant()
$expectedBuild = [string]$manifest.supported_steam_buildid
$payloadPak = Join-Path $Here ('payload\' + $pakName)
if (!(Test-Path -LiteralPath $payloadPak)) { throw "缺少载荷 pak：$payloadPak" }

$game = Resolve-GameRoot -Given $GamePath -RepoRoot $Here
$buildId = Get-SteamBuildId -GameRoot $game
if ($buildId -ne $expectedBuild) {
    throw "游戏 Steam BuildID 不匹配：当前为 $buildId，本 Mod 仅适配 $expectedBuild（Chk 字节码硬编码偏移，版本不符拒绝安装）。"
}
$actualPakSha = (Get-FileHash -LiteralPath $payloadPak -Algorithm SHA256).Hash.ToLowerInvariant()
if ($actualPakSha -ne $pakSha) { throw "载荷 pak SHA256 校验失败：$actualPakSha != $pakSha" }
Assert-GameNotRunning

$paksDir = Join-Path $game 'PCM\Content\Paks'
$modsDir = Join-Path $paksDir '~mods'
if (!(Test-Path -LiteralPath $modsDir)) { New-Item -ItemType Directory -Path $modsDir | Out-Null }
$dst = Join-Path $modsDir $pakName
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$backupDir = Join-Path $Here ('backup\' + $stamp)
$statePath = Join-Path $Here 'install_state.json'
$movedConflicts = @()
$backupOfOld = $null

# Move old PoC VM pak out so two PCM.cxe overrides never compete.
$oldPoc = Join-Path $modsDir 'PCM26Nego_P.pak'
if (Test-Path -LiteralPath $oldPoc) {
    if (!$Force) {
        throw "检测到冲突 Mod ~mods\PCM26Nego_P.pak 与本 Mod 都覆盖 PCM.cxe。请手动移走它（同一时间只能有一个 Mod 覆盖 PCM.cxe），或加 -Force 让它自动备份隔离。"
    }
    if (!(Test-Path -LiteralPath $backupDir)) { New-Item -ItemType Directory -Path $backupDir -Force | Out-Null }
    $confDst = Join-Path $backupDir 'PCM26Nego_P.pak'
    Move-Item -LiteralPath $oldPoc -Destination $confDst
    $movedConflicts += $confDst
    Write-Host "已将旧 PCM26Nego_P.pak 备份隔离到 $confDst"
}

if (Test-Path -LiteralPath $dst) {
    $existSha = (Get-FileHash -LiteralPath $dst -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($existSha -ne $pakSha) {
        if (!(Test-Path -LiteralPath $backupDir)) { New-Item -ItemType Directory -Path $backupDir -Force | Out-Null }
        Copy-Item -LiteralPath $dst -Destination (Join-Path $backupDir $pakName)
        $backupOfOld = Join-Path $backupDir $pakName
        Write-Host "已备份原有同名 pak 到 $backupOfOld"
    }
}

$tmpDst = Join-Path $modsDir ('.' + $pakName + '.tmp')
Copy-Item -LiteralPath $payloadPak -Destination $tmpDst -Force
try {
    Copy-Item -LiteralPath $tmpDst -Destination $dst -Force
    $installedSha = (Get-FileHash -LiteralPath $dst -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($installedSha -ne $pakSha) { throw "安装后校验不一致：$installedSha" }
} finally {
    if (Test-Path -LiteralPath $tmpDst) { Remove-Item -LiteralPath $tmpDst -Force }
}

$state = [ordered]@{
    game_path = $game
    pak_name = $pakName
    pak_sha256 = $pakSha
    installed_at = (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')
    backup_old_pak = $backupOfOld
    moved_conflicts = $movedConflicts
}
$state | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $statePath -Encoding UTF8
Write-Host ''
Write-Host '安装成功！' -ForegroundColor Green
Write-Host ("  游戏目录 : {0}" -f $game)
Write-Host ("  Steam构建: {0}" -f $buildId)
Write-Host ("  已写入   : {0}" -f $dst)
Write-Host '  启动方式 : 从 Steam 或游戏根目录 PCM.exe 启动；与汉化包、PCMAssets_P.pak 可共存。'
Write-Host '  卸载方式 : 双击「一键卸载.bat」或运行 .\uninstall_challenge.ps1'
