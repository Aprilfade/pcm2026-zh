#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PCM26 助手公共路径工具。

核心功能：**自动检测存档路径**，不再写死 `C:\\Users\\<某人>\\AppData\\...`。
- 扫描 `%APPDATA%\\Pro Cycling Manager 2026\\Cloud\\*`（每个 Steam 账号一个子目录）
- 取「包含最新 Career_*.cdb」的账号目录
- 支持环境变量覆盖：`PCM26_CLOUD_DIR`（云存档目录）、`PCM26_SAVE`（指定存档文件）

所有工具统一 `from pcm26_paths import cloud_dir, latest_career` 使用。
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

APP_DIR_NAME = "Pro Cycling Manager 2026"
GITHUB_REPO = "Aprilfade/pcm2026-zh"
GITHUB_URL = f"https://github.com/{GITHUB_REPO}"
RELEASES_URL = f"{GITHUB_URL}/releases"


def _frozen_root() -> Path | None:
    """PyInstaller 打包后返回 exe 所在目录。"""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return None


def tools_root() -> Path:
    """仓库/助手包根目录（tools 的上一级）。"""
    frozen = _frozen_root()
    if frozen is not None:
        return frozen
    return Path(__file__).resolve().parents[1]


def appdata_root() -> Path:
    """%APPDATA% 或用户目录下的 Roaming。"""
    appdata = os.environ.get("APPDATA")
    if appdata:
        return Path(appdata)
    return Path.home() / "AppData" / "Roaming"


def appdata_game() -> Path:
    """游戏的 %APPDATA% 目录。"""
    return appdata_root() / APP_DIR_NAME


def cloud_root() -> Path:
    """云存档根目录（可被 PCM26_CLOUD_DIR 覆盖）。"""
    override = os.environ.get("PCM26_CLOUD_DIR")
    if override:
        return Path(override)
    return appdata_game() / "Cloud"


def _is_file(path: Path) -> bool:
    try:
        return path.is_file()
    except OSError:
        return False


def _career_files(directory: Path) -> list[Path]:
    try:
        return [p for p in directory.glob("Career_*.cdb") if _is_file(p)]
    except OSError:
        return []


def account_dirs() -> list[Path]:
    """云存档下所有账号子目录，按其中最新 Career 存档时间倒序。"""
    root = cloud_root()
    dirs = []
    try:
        for d in root.iterdir():
            try:
                if d.is_dir():
                    dirs.append(d)
            except OSError:
                continue
    except OSError:
        return []

    def newest(d: Path) -> float:
        mtimes = []
        for f in _career_files(d):
            try:
                mtimes.append(f.stat().st_mtime)
            except OSError:
                pass
        return max(mtimes, default=0.0)

    dirs.sort(key=newest, reverse=True)
    return dirs


def cloud_dir() -> Path:
    """返回当前使用的云存档目录（找有最新 Career 存档的账号；找不到则返回根目录）。"""
    override = os.environ.get("PCM26_CLOUD_DIR")
    if override:
        return Path(override)
    for d in account_dirs():
        if _career_files(d):
            return d
    return cloud_root()


def latest_career() -> Path:
    """最新 Career 存档文件；找不到时返回 cloud_dir()/Career_2.cdb（便于报错）。"""
    override = os.environ.get("PCM26_SAVE")
    if override:
        return Path(override)
    candidates: list[Path] = []
    for d in [cloud_root(), *account_dirs()]:
        candidates.extend(_career_files(d))
    if candidates:
        def mtime(p: Path) -> float:
            try:
                return p.stat().st_mtime
            except OSError:
                return 0.0

        candidates.sort(key=mtime, reverse=True)
        return candidates[0]
    return cloud_dir() / "Career_2.cdb"


def find_save(name: str = "Career_2.cdb") -> Path:
    """按文件名找存档（如 Career_1.cdb），找不到时回退到最新存档。"""
    for d in [cloud_root(), *account_dirs()]:
        p = d / name
        if _is_file(p):
            return p
    return latest_career()


def mod_dir() -> Path:
    """游戏 Mod 目录。"""
    return appdata_game() / "Mod"


def describe() -> str:
    """给日志/命令行看的一行摘要。"""
    return f"cloud_dir={cloud_dir()} latest={latest_career()}"
