[CmdletBinding()]
param(
    [string]$GamePath = '',
    [switch]$Uninstall
)
$ErrorActionPreference = 'Stop'
$pakName = 'PCM26Super_P.pak'
$legacy = @('PCM26Nego_P.pak', 'PCM26Challenge_P.pak')
$buildId = '27476508'
$statePath = Join-Path $PSScriptRoot 'install_state.json'

function Resolve-GameRoot([string]$Given) {
    if ($Given) {
        # Never fall back to a different installation for an explicit or saved path.
        $game = (Resolve-Path -LiteralPath $Given).ProviderPath
        if (!(Test-Path -LiteralPath (Join-Path $game 'PCM\Content\Paks') -PathType Container)) {
            throw "游戏目录无效：$game"
        }
        return $game
    }
    $steam = (Get-ItemProperty -LiteralPath 'HKCU:\Software\Valve\Steam' -ErrorAction SilentlyContinue).SteamPath
    $libraries = @()
    foreach ($root in @($steam, 'C:\Program Files (x86)\Steam', 'C:\Steam', 'D:\Steam', 'E:\Steam')) {
        if (!$root -or ![IO.Directory]::Exists($root)) { continue }
        $libraries += $root
        $vdf = Join-Path $root 'steamapps\libraryfolders.vdf'
        if ([IO.File]::Exists($vdf)) {
            foreach ($match in [regex]::Matches([IO.File]::ReadAllText($vdf), '"path"\s+"([^"]+)"')) {
                $libraries += $match.Groups[1].Value.Replace('\\', '\')
            }
        }
    }
    $libraries += @('D:\SteamLibrary', 'E:\SteamLibrary', 'C:\SteamLibrary')
    foreach ($lib in $libraries) {
        if (![IO.Directory]::Exists($lib)) { continue }
        $candidate = Join-Path $lib 'steamapps\common\Pro Cycling Manager 2026'
        if (Test-Path -LiteralPath (Join-Path $candidate 'PCM\Content\Paks') -PathType Container) {
            return (Resolve-Path -LiteralPath $candidate).ProviderPath
        }
    }
    throw '未找到 Pro Cycling Manager 2026，请使用 -GamePath 指定游戏目录。'
}

function Assert-GameReady([string]$Root) {
    if (Get-Process -Name 'PCM', 'PCM-Win64-Shipping' -ErrorAction SilentlyContinue) {
        throw '请完全退出 PCM 2026 后再安装或卸载。'
    }
    $steamApps = Split-Path -Parent (Split-Path -Parent $Root)
    $acf = Join-Path $steamApps 'appmanifest_3936530.acf'
    if (![IO.File]::Exists($acf)) { throw "未找到 Steam 应用清单：$acf" }
    $found = [regex]::Match([IO.File]::ReadAllText($acf), '(?i)"buildid"\s+"(\d+)"')
    if (!$found.Success -or $found.Groups[1].Value -ne $buildId) {
        throw "Steam BuildID 不匹配，超级 Mod 仅适配 $buildId。"
    }
}

function Get-Sha([string]$Path) {
    return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}

function Assert-Sha([string]$Path, [string]$Expected) {
    if ($Expected -notmatch '^[0-9a-f]{64}$' -or (Get-Sha $Path) -ne $Expected) {
        throw "SHA256 校验失败，拒绝覆盖或删除：$Path"
    }
}

function Restore-Backups {
    if ($backups.Count) { [void][IO.Directory]::CreateDirectory($mods) }
    foreach ($item in $backups) {
        $target = Join-Path $mods $item.name
        if (![IO.File]::Exists($target)) {
            [IO.File]::Copy((Join-Path $backupDir $item.name), $target)
        }
        Assert-Sha $target $item.sha256
    }
}

$manifest = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'manifest.json') -Encoding UTF8 -Raw | ConvertFrom-Json
$pakSha = [string]$manifest.pak_sha256
if ($manifest.pak_name -cne $pakName -or $manifest.supported_steam_buildid -ne $buildId -or
    $manifest.framework -ne 'supermod' -or $manifest.version -ne '0.1.0' -or $pakSha -notmatch '^[0-9a-f]{64}$') {
    throw 'manifest.json 与超级 Mod v0.1.0 不匹配。'
}
$state = $null
if (Test-Path -LiteralPath $statePath) {
    $state = Get-Content -LiteralPath $statePath -Encoding UTF8 -Raw | ConvertFrom-Json
    if (!$state.game_path -or $state.pak_name -cne $pakName -or $state.pak_sha256 -ne $pakSha -or
        $state.backup_id -notmatch '^[0-9a-f]{32}$' -or $state.backups -isnot [array]) {
        throw '安装记录无效或与当前包不符，请使用原安装包卸载。'
    }
    if (!$GamePath) { $GamePath = $state.game_path }
}
$game = Resolve-GameRoot $GamePath
if ($state -and $game -ne $state.game_path) { throw '游戏目录与本包的安装记录不符。' }
Assert-GameReady $game
$paks = Join-Path $game 'PCM\Content\Paks'
if (($PSScriptRoot + '\').StartsWith($paks + '\', [StringComparison]::OrdinalIgnoreCase)) {
    throw '请将完整发布包移到游戏 Paks 目录之外，避免游戏加载载荷或备份。'
}
$mods = Join-Path $paks '~mods'
$dst = Join-Path $mods $pakName
$payload = Join-Path $PSScriptRoot "payload\$pakName"
if (!$Uninstall) { Assert-Sha $payload $pakSha }
if (Test-Path -LiteralPath $dst) { Assert-Sha $dst $pakSha }

$backups = @()
if ($state) {
    $backupDir = Join-Path $PSScriptRoot "backup\$($state.backup_id)"
    foreach ($item in $state.backups) {
        if ($item.name -cnotin $legacy) { throw '安装记录包含意外的备份文件名。' }
        Assert-Sha (Join-Path $backupDir $item.name) $item.sha256
        $target = Join-Path $mods $item.name
        if (Test-Path -LiteralPath $target) { Assert-Sha $target $item.sha256 }
        $backups += $item
    }
}

if ($Uninstall) {
    if (!$state) {
        if (Test-Path -LiteralPath $dst) { throw '缺少 install_state.json，请从原安装目录卸载。' }
        Write-Host '未检测到本包的安装记录。'
        return
    }
    # Validate all backups and destinations before removing a matching installation.
    if ([IO.File]::Exists($dst)) {
        Assert-Sha $dst $pakSha
        Remove-Item -LiteralPath $dst
    }
    Restore-Backups
    Remove-Item -LiteralPath $statePath
    Write-Host '卸载完成，已恢复安装前备份的独立模块。' -ForegroundColor Green
    return
}

if (Test-Path -LiteralPath (Join-Path $mods 'PCM26VmPoc_P.pak')) {
    throw '请先移走覆盖 PCM.cxe 的旧测试包 PCM26VmPoc_P.pak。'
}
if ($state) {
    foreach ($name in $legacy) {
        if ((Test-Path -LiteralPath (Join-Path $mods $name)) -and $name -notin $backups.name) {
            throw "检测到安装后新增的独立模块，请先移走：$name"
        }
    }
}
[void][IO.Directory]::CreateDirectory($mods)
$tmp = Join-Path $mods ('.super-' + [guid]::NewGuid().ToString('N') + '.tmp')
try {
    [IO.File]::Copy($payload, $tmp)
    Assert-Sha $tmp $pakSha
    if (!$state) {
        $id = [guid]::NewGuid().ToString('N')
        $backupDir = Join-Path $PSScriptRoot "backup\$id"
        foreach ($name in $legacy) {
            $source = Join-Path $mods $name
            if (!(Test-Path -LiteralPath $source)) { continue }
            [void][IO.Directory]::CreateDirectory($backupDir)
            $saved = Join-Path $backupDir $name
            $sha = Get-Sha $source
            [IO.File]::Copy($source, $saved)
            Assert-Sha $saved $sha
            $backups += [ordered]@{name = $name; sha256 = $sha}
        }
        # Persist recovery information before touching any existing pak.
        $record = [ordered]@{
            game_path = $game; pak_name = $pakName; pak_sha256 = $pakSha
            backup_id = $id; backups = $backups; installed_at = (Get-Date -Format 's')
        }
        $stateTmp = Join-Path $PSScriptRoot "$id.tmp"
        try {
            $record | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $stateTmp -Encoding UTF8
            [IO.File]::Move($stateTmp, $statePath)
        } finally {
            if ([IO.File]::Exists($stateTmp)) { Remove-Item -LiteralPath $stateTmp }
        }
    }
    try {
        foreach ($item in $backups) {
            $source = Join-Path $mods $item.name
            if ([IO.File]::Exists($source)) {
                Assert-Sha $source $item.sha256
                Remove-Item -LiteralPath $source
            }
        }
        if (![IO.File]::Exists($dst)) { [IO.File]::Move($tmp, $dst) }
        Assert-Sha $dst $pakSha
    } catch {
        if (![IO.File]::Exists($dst)) { Restore-Backups }
        throw
    }
} finally {
    if ([IO.File]::Exists($tmp)) { Remove-Item -LiteralPath $tmp }
}
Write-Host "安装成功：$dst。请保留本目录及安装记录以便卸载。" -ForegroundColor Green
