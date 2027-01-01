[CmdletBinding()]
param([string]$GamePath = '')
$ErrorActionPreference = 'Stop'
# 共用游戏路径、构建号、文件哈希和备份检查；不提供强制删除选项。
& (Join-Path $PSScriptRoot 'install_super.ps1') -GamePath $GamePath -Uninstall
