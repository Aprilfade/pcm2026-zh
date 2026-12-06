#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PCM26 助手统一错误日志。

GUI 工具的异常默认会被 `except: pass` 或 Tk 回调吞掉，排障困难。
这里提供：
- `install_error_log("工具名")`：安装 sys/threading/Tk 回调异常钩子
- `log_exception(...)`：手动记录异常
- 日志写入 `build/gui_error.log`（超出 1MB 自动轮转一份 .1）

用法（放在工具入口导入区）：
    from pcm26_log import install_error_log
    install_error_log("manager_assist")
"""
from __future__ import annotations

import sys
import threading
import time
import traceback
from pathlib import Path

from pcm26_paths import tools_root

LOG_DIR = tools_root() / "build"
LOG_PATH = LOG_DIR / "gui_error.log"
MAX_BYTES = 1024 * 1024
_installed: set[str] = set()


def _rotate_if_needed() -> None:
    try:
        if LOG_PATH.exists() and LOG_PATH.stat().st_size > MAX_BYTES:
            backup = LOG_PATH.with_suffix(".log.1")
            if backup.exists():
                backup.unlink()
            LOG_PATH.rename(backup)
    except OSError:
        pass


def log_exception(exc_type, exc, tb, context: str = "") -> None:
    """记录异常到 build/gui_error.log（永不抛错）。"""
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        _rotate_if_needed()
        stamp = time.strftime("%Y-%m-%d %H:%M:%S")
        parts = [f"[{stamp}] [{context or 'unknown'}] {exc_type.__name__}: {exc}"]
        parts.append("".join(traceback.format_exception(exc_type, exc, tb)).rstrip())
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write("\n".join(parts) + "\n\n")
    except Exception:
        pass


def log_message(message: str, context: str = "") -> None:
    """记录一条普通信息（同样进日志文件）。"""
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        _rotate_if_needed()
        stamp = time.strftime("%Y-%m-%d %H:%M:%S")
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(f"[{stamp}] [{context or 'info'}] {message}\n")
    except Exception:
        pass


def _sys_hook(exc_type, exc, tb) -> None:
    log_exception(exc_type, exc, tb, _context)
    sys.__excepthook__(exc_type, exc, tb)


def _thread_hook(args) -> None:
    log_exception(args.exc_type, args.exc_value, args.exc_traceback,
                  f"{_context}/thread")


def _tk_callback_hook(self, exc, val, tb) -> None:  # noqa: ANN001
    log_exception(exc, val, tb, f"{_context}/tk")
    try:
        import tkinter.messagebox as mb
        mb.showerror("派蒙助手出错了", f"{exc.__name__}: {val}\n\n详情见 build/gui_error.log")
    except Exception:
        pass


_context = "unknown"


def install_error_log(context: str = "tool") -> None:
    """安装全局异常钩子（重复调用只生效一次）。"""
    global _context
    _context = context
    if context in _installed:
        return
    _installed.add(context)
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    sys.excepthook = _sys_hook
    try:
        threading.excepthook = _thread_hook
    except Exception:
        pass
    try:
        import tkinter as tk
        tk.Tk.report_callback_exception = _tk_callback_hook
    except Exception:
        pass
    log_message("启动", context)
