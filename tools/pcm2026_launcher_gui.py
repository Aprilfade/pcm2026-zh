#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PCM26 中文版 · 派蒙启动器（二次元风格图形界面）

打开后自动：
  1. 青训/经理模式结算
  2. 个人模式结算（防衰退）
  3. 个人钱包收入入账
按钮：状态恢复 / 经纪人 / 年轻1岁 / 启动游戏
"""
from __future__ import annotations

import json
import os
import random
import re
import subprocess
import sys
import threading
import time
import webbrowser
import tkinter as tk
from pathlib import Path

from pcm26_paths import (cloud_dir as _pcm_cloud_dir,
                         latest_career as _pcm_latest_career,
                         appdata_game as _pcm_appdata_game)

from pcm26_log import install_error_log

install_error_log("launcher")
from tkinter import messagebox, scrolledtext

import sys as _sys
if getattr(_sys, "frozen", False):
    ROOT = Path(_sys.executable).resolve().parent
else:
    ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

APP_VERSION = "2.7"
VERSION_URL = ("https://raw.githubusercontent.com/Aprilfade/pcm2026-zh/"
               "main/paimon-assistant/version.json")
RELEASES_URL = "https://github.com/Aprilfade/pcm2026-zh/releases"


def _first_existing(paths: list[Path]) -> Path | None:
    for p in paths:
        try:
            if p.is_file():
                return p
        except OSError:
            pass
    return None


_VENV = ROOT / ".venv" / "Scripts"
_RUNTIME = ROOT / "runtime"
PY = _first_existing([_VENV / "python.exe", _RUNTIME / "python.exe"]) or Path("python")
PYW = _first_existing([_VENV / "pythonw.exe", _RUNTIME / "pythonw.exe",
                       _RUNTIME / "python.exe"]) or PY
TOOLBOX_EXE = ROOT / "PCM26_Paimon_Toolbox.exe"


def _find_asset(name: str) -> Path | None:
    """在源码目录、exe 目录和 PyInstaller 解包目录里找素材。"""
    bases = [ROOT / "tools" / "assets", ROOT / "assets"]
    try:
        exe_dir = Path(sys.executable).resolve().parent
        bases += [exe_dir / "tools" / "assets", exe_dir / "assets", exe_dir / "_internal" / "assets"]
    except Exception:
        pass
    try:
        bases.append(Path(sys._MEIPASS) / "assets")
    except Exception:
        pass
    for base in bases:
        try:
            if base.is_dir() and (base / name).is_file():
                return base / name
        except OSError:
            pass
    return None
GAME_URI = "steam://rungameid/3936530"
WALLET_STATE = ROOT / "build" / "procyclist_wallet.json"

# 二次元配色
BG = "#eaf5ff"
CARD = "#ffffff"
CARD_EDGE = "#bcdcf5"
TITLE = "#4a6fa5"
TEXT = "#4a5a72"
ACCENT = "#7fb6e8"
ACCENT_DARK = "#5d97cf"
GOLD = "#f0c060"
GOLD_DARK = "#d9a63c"
GREEN = "#6fbf8f"
GREEN_DARK = "#4f9e72"
PINK = "#f5a9b8"
FG = "#33475b"
WARN = "#d96a4a"

PAIMON_LINES = [
    "旅行者，今天也要好好训练哦！",
    "派蒙帮你把钱包看好了！",
    "哇，你的车手好厉害呀！",
    "派蒙觉得这个价格很公道！",
    "出发吧，向着冠军！",
]


def wallet_balance() -> int:
    try:
        st = json.loads(WALLET_STATE.read_text(encoding="utf-8"))
        return int(st.get("balance", 0))
    except Exception:
        return 0


def game_running() -> bool:
    import ctypes
    from ctypes import wintypes

    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    CreateToolhelp32Snapshot = k32.CreateToolhelp32Snapshot
    CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    Process32First = k32.Process32FirstW
    Process32Next = k32.Process32NextW

    class PROCESSENTRY32W(ctypes.Structure):
        _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD),
                    ("th32ProcessID", wintypes.DWORD), ("th32DefaultHeapID", ctypes.c_void_p),
                    ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
                    ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", ctypes.c_long),
                    ("dwFlags", wintypes.DWORD), ("szExeFile", wintypes.WCHAR * 260)]

    snap = CreateToolhelp32Snapshot(0x2, 0)
    if snap in (0, -1):
        return False
    entry = PROCESSENTRY32W()
    entry.dwSize = ctypes.sizeof(PROCESSENTRY32W)
    try:
        ok = Process32First(snap, ctypes.byref(entry))
        while ok:
            if entry.szExeFile.lower().startswith("pcm"):
                return True
            ok = Process32Next(snap, ctypes.byref(entry))
    finally:
        k32.CloseHandle(snap)
    return False


def rounded_rect(canvas: tk.Canvas, x1, y1, x2, y2, r, **kw):
    pts = [x1 + r, y1, x1 + r, y1, x2 - r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
           x2, y1 + r, x2, y2 - r, x2, y2 - r, x2, y2, x2 - r, y2,
           x2 - r, y2, x1 + r, y2, x1 + r, y2, x1, y2, x1, y2 - r,
           x1, y2 - r, x1, y1 + r, x1, y1 + r, x1, y1]
    return canvas.create_polygon(pts, smooth=True, **kw)


class RoundButton(tk.Canvas):
    def __init__(self, parent, text, command, w=168, h=52, bg=ACCENT, hover=ACCENT_DARK, fg="white"):
        super().__init__(parent, width=w, height=h, bg=parent["bg"], highlightthickness=0, bd=0)
        self.w, self.h = w, h
        self.command = command
        self.bg_color = bg
        self.hover_color = hover
        self.enabled = True
        self._shape = rounded_rect(self, 1, 1, w - 1, h - 1, 18, fill=bg, outline="")
        self._text = self.create_text(w // 2, h // 2, text=text, fill=fg,
                                      font=("Microsoft YaHei UI", 11, "bold"))
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_click)

    def _on_enter(self, _):
        if self.enabled:
            self.itemconfig(self._shape, fill=self.hover_color)
            self.configure(cursor="hand2")

    def _on_leave(self, _):
        self.itemconfig(self._shape, fill=self.bg_color if self.enabled else "#c9d6e4")
        self.configure(cursor="")

    def _on_click(self, _):
        if self.enabled and self.command:
            self.command()

    def set_enabled(self, on: bool) -> None:
        self.enabled = on
        self.itemconfig(self._shape, fill=self.bg_color if on else "#c9d6e4")

    def set_label(self, text: str, bg=None) -> None:
        self.itemconfig(self._text, text=text)
        if bg:
            self.bg_color = bg
            self.itemconfig(self._shape, fill=bg)


class Launcher:
    def __init__(self, root: tk.Tk):
        self.root = root
        root.title(f"PCM26 中文版 · 派蒙启动器 v{APP_VERSION}")
        root.geometry("900x660")
        root.minsize(860, 620)
        root.configure(bg=BG)
        root.resizable(False, False)

        # 顶部标题
        header = tk.Frame(root, bg=BG)
        header.pack(fill="x", padx=18, pady=(12, 4))
        tk.Label(header, text="✦ PCM26 中文版 ✦", font=("Microsoft YaHei UI", 20, "bold"),
                 fg=TITLE, bg=BG).pack(side="left")
        tk.Label(header, text="派蒙启动器", font=("Microsoft YaHei UI", 11),
                 fg=ACCENT_DARK, bg=BG).pack(side="left", padx=10, pady=(8, 0))
        self.version_lbl = tk.Label(header, text=f"v{APP_VERSION}", font=("Microsoft YaHei UI", 9),
                                    fg="#8aa0b8", bg=BG)
        self.version_lbl.pack(side="right", pady=(10, 0))
        self.update_link = tk.Label(header, text="检查更新", font=("Microsoft YaHei UI", 9),
                                    fg=ACCENT_DARK, bg=BG, cursor="hand2")
        self.update_link.pack(side="right", padx=(0, 10), pady=(10, 0))
        self.update_link.bind("<Button-1>", lambda e: self._start_update_check(manual=True))
        for text, cmd in (("自检", self.run_diagnostics),
                          ("结算", self._manual_settle),
                          ("打开日志", self.open_error_log),
                          ("关于", self.show_about)):
            lb = tk.Label(header, text=text, font=("Microsoft YaHei UI", 9),
                          fg=ACCENT_DARK, bg=BG, cursor="hand2")
            lb.pack(side="right", padx=(0, 10), pady=(10, 0))
            lb.bind("<Button-1>", lambda e, c=cmd: c())

        body = tk.Frame(root, bg=BG)
        body.pack(fill="both", expand=True, padx=18, pady=6)

        # 左：派蒙 + 对话气泡
        left = tk.Frame(body, bg=BG, width=290)
        left.pack(side="left", fill="y")
        left.pack_propagate(False)
        self.paimon_photo = None
        try:
            from PIL import Image, ImageTk
            official = _find_asset("paimon_en.png")
            if official:
                im = Image.open(official).convert("RGBA")
                ratio = 300 / im.height
                im = im.resize((max(1, int(im.width * ratio)), 300), Image.LANCZOS)
                # 柔和底光
                bgimg = Image.new("RGBA", (im.width + 40, im.height + 20), (0, 0, 0, 0))
                bgimg.alpha_composite(im, (20, 10))
                self.paimon_photo = ImageTk.PhotoImage(bgimg)
            else:
                import paimon_art
                self.paimon_photo = ImageTk.PhotoImage(paimon_art.draw_paimon(240))
            tk.Label(left, image=self.paimon_photo, bg=BG).pack(pady=(2, 0))
            try:  # 窗口图标也用派蒙
                root.iconphoto(True, self.paimon_photo)
            except Exception:
                pass
            try:  # 任务栏图标：使用派蒙 ico + AppUserModelID
                ico = _find_asset("paimon.ico")
                if ico:
                    root.iconbitmap(str(ico))
            except Exception:
                pass
            try:
                import ctypes as _ct
                _ct.windll.shell32.SetCurrentProcessExplicitAppUserModelID("PCM26.PaimonLauncher")
            except Exception:
                pass
        except Exception:
            tk.Label(left, text="(✧∇✧)", font=("Microsoft YaHei UI", 44), fg=ACCENT_DARK,
                     bg=BG).pack(pady=30)

        self.bubble = tk.Canvas(left, width=250, height=96, bg=BG, highlightthickness=0)
        self.bubble.pack(pady=(0, 6))
        rounded_rect(self.bubble, 4, 4, 246, 82, 18, fill=CARD, outline=CARD_EDGE, width=2)
        self.bubble.create_polygon([96, 82, 116, 82, 104, 96], fill=CARD, outline=CARD_EDGE, width=2)
        self.speech = self.bubble.create_text(125, 43, width=214, text="派蒙来帮忙啦！",
                                              font=("Microsoft YaHei UI", 10), fill=TEXT,
                                              justify="center")

        # 右：余额 + 按钮 + 日志
        right = tk.Frame(body, bg=BG)
        right.pack(side="left", fill="both", expand=True, padx=(14, 0))

        card = tk.Frame(right, bg=CARD, highlightbackground=CARD_EDGE, highlightthickness=2)
        card.pack(fill="x", pady=(2, 10))
        tk.Label(card, text="钱包余额", font=("Microsoft YaHei UI", 10), fg=TEXT, bg=CARD).pack(pady=(10, 0))
        self.balance_var = tk.StringVar(value="读取中…")
        tk.Label(card, textvariable=self.balance_var, font=("Microsoft YaHei UI", 22, "bold"),
                 fg=ACCENT_DARK, bg=CARD).pack(pady=(0, 10))

        btns = tk.Frame(right, bg=BG)
        btns.pack(fill="x")
        self.btn_restore = RoundButton(btns, "状态恢复 2万", self.buy_restore, w=150, h=42, bg=ACCENT)
        self.btn_restore.grid(row=0, column=0, padx=4, pady=4)
        self.btn_agent = RoundButton(btns, "经纪人 30万", self.buy_agent, w=150, h=42, bg=GOLD, hover=GOLD_DARK)
        self.btn_agent.grid(row=0, column=1, padx=4, pady=4)
        self.btn_age = RoundButton(btns, "年轻1岁 100万", self.buy_age, w=150, h=42, bg=PINK, hover="#e3899c")
        self.btn_age.grid(row=0, column=2, padx=4, pady=4)
        act = tk.Frame(right, bg=BG)
        act.pack(fill="x", pady=(6, 8))
        self.btn_launch = RoundButton(act, "▶ 启动", self.launch_game, w=96, h=46,
                                      bg=GREEN, hover=GREEN_DARK)
        self.btn_launch.pack(side="left")
        self.btn_boost = RoundButton(act, "加速", self.toggle_boost, w=80, h=46,
                                     bg="#b48ad8", hover="#9a6cc4")
        self.btn_boost.pack(side="left", padx=(8, 0))
        self.btn_hud = RoundButton(act, "赛事助手", self.open_hud, w=92, h=46,
                                   bg="#7fb8e8", hover="#5f9bd0")
        self.btn_hud.pack(side="left", padx=(8, 0))
        self.btn_hist = RoundButton(act, "战报", self.open_history, w=70, h=46,
                                    bg="#e8b36a", hover="#d09a4f")
        self.btn_hist.pack(side="left", padx=(8, 0))
        self.btn_prof = RoundButton(act, "个人主页", self.open_profile, w=88, h=46,
                                    bg="#8fd3c7", hover="#6fb8ab")
        self.btn_prof.pack(side="left", padx=(8, 0))
        row2 = tk.Frame(right, bg=BG)
        row2.pack(fill="x", pady=(0, 8))
        self.btn_restore = RoundButton(row2, "状态恢复", self.restore_state_free, w=104, h=36,
                                       bg="#c9e6b8", hover="#a9d294")
        self.btn_restore.pack(side="left")
        self.btn_tuning = RoundButton(row2, "个人调校", self.open_tuning, w=92, h=36,
                                      bg="#f5d9a8", hover="#e8c48a")
        self.btn_tuning.pack(side="left", padx=(8, 0))
        self.btn_dbtables = RoundButton(row2, "数据表", self.open_dbedit, w=80, h=36,
                                        bg="#a8c8e8", hover="#84aed6")
        self.btn_dbtables.pack(side="left", padx=(8, 0))
        self.btn_riders = RoundButton(row2, "车手表", self.open_rider_editor, w=80, h=36,
                                      bg="#e8c2a8", hover="#d6a884")
        self.btn_riders.pack(side="left", padx=(8, 0))
        self.btn_vram = RoundButton(row2, "释放显存", self.free_vram, w=92, h=36,
                                    bg="#d8d8f0", hover="#c0c0e0")
        self.btn_vram.pack(side="left", padx=(8, 0))
        row3 = tk.Frame(right, bg=BG)
        row3.pack(fill="x", pady=(0, 8))
        self.btn_content = RoundButton(row3, "内容增强（奖金/赞助/报价）", self.open_content, w=120, h=36,
                                       bg="#f7c6d9", hover="#e8a8c2")
        self.btn_content.pack(side="left")
        self.btn_manager = RoundButton(row3, "经理助手", self.open_manager, w=84, h=36,
                                       bg="#b8e0c8", hover="#96cfa8")
        self.btn_manager.pack(side="left", padx=(8, 0))
        self.btn_rt = RoundButton(row3, "实时战术", self.open_rt_tactics, w=80, h=36,
                                  bg="#f5c6a8", hover="#e8a884")
        self.btn_rt.pack(side="left", padx=(8, 0))
        self.btn_auto = RoundButton(row3, "AI驾驶", self.open_auto_ds, w=76, h=36,
                                    bg="#c9b3f0", hover="#b09ce0")
        self.btn_auto.pack(side="left", padx=(8, 0))
        self.btn_newcareer = RoundButton(row3, "新档初始化", self.new_career, w=88, h=36,
                                         bg="#ffd9a8", hover="#efc48a")
        self.btn_newcareer.pack(side="left", padx=(8, 0))
        self.btn_backfill = RoundButton(row3, "补录比赛", self.backfill_race, w=92, h=36,
                                        bg="#cfe8ff", hover="#b3d4f0")
        self.btn_backfill.pack(side="left", padx=(8, 0))

        self.log = scrolledtext.ScrolledText(right, height=8, font=("Microsoft YaHei UI", 9),
                                             bg="#f7fbff", fg=TEXT, relief="flat",
                                             highlightbackground=CARD_EDGE, highlightthickness=2)
        self.log.pack(fill="both", expand=True)

        self.refresh_balance()
        self.refresh_boost()
        self.say("派蒙正在帮你结算…")
        threading.Thread(target=self.settle, daemon=True).start()
        self.root.after(1200, self._start_update_check)

    # ------------------------------------------------------------------ 更新检查
    def _start_update_check(self, manual: bool = False) -> None:
        import json as _json
        import time as _time
        cache = ROOT / "build" / "update_check.json"
        try:
            if not manual and cache.exists():
                ts = float(_json.loads(cache.read_text(encoding="utf-8")).get("ts", 0))
                if _time.time() - ts < 12 * 3600:
                    return
        except Exception:
            pass
        try:
            cache.parent.mkdir(parents=True, exist_ok=True)
            cache.write_text(_json.dumps({"ts": _time.time()}), encoding="utf-8")
        except Exception:
            pass
        threading.Thread(target=self._check_update, args=(manual,), daemon=True).start()
        threading.Thread(target=self._check_zh_update, args=(manual,), daemon=True).start()

    @staticmethod
    def _version_tuple(v: str) -> tuple:
        nums = re.findall(r"\d+", v or "")
        return tuple(int(x) for x in nums[:3]) if nums else (0,)

    def _check_update(self, manual: bool = False) -> None:
        import base64
        import json
        import urllib.request

        def _load_info(url: str, api: bool = False):
            headers = {"User-Agent": "PCM26-Paimon"}
            if api:
                headers["Accept"] = "application/vnd.github+json"
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode("utf-8", "replace"))
            if api:
                return json.loads(base64.b64decode(data["content"]).decode("utf-8", "replace"))
            return data

        api_url = ("https://api.github.com/repos/Aprilfade/pcm2026-zh/"
                   "contents/paimon-assistant/version.json")
        info = None
        err = None
        for url, api in ((api_url, True), (VERSION_URL, False)):
            try:
                info = _load_info(url, api)
                break
            except Exception as e:  # 依次尝试 API、raw
                err = e
        if info is None:
            if manual:
                self.root.after(0, self.say, f"检查更新失败：{err}")
            return
        remote = str(info.get("version", "")).strip().lstrip("v")
        url = info.get("download") or RELEASES_URL
        if not self._version_tuple(remote) > self._version_tuple(APP_VERSION):
            if manual:
                self.root.after(0, self.say, f"已是最新版本 v{APP_VERSION}")
            return
        self.root.after(0, self._show_update, remote, url)


    def _show_update(self, version: str, url: str) -> None:
        self.say(f"🔔 发现新版本 v{version}（当前 v{APP_VERSION}）")
        self.paimon_says("旅行者，有新版本可以更新啦！")
        try:
            btn = tk.Button(self.root, text=f"下载 v{version}", bg=GOLD, fg="#5a4a28",
                            relief="flat", font=("Microsoft YaHei UI", 9, "bold"),
                            command=lambda: webbrowser.open(url))
            btn.place(relx=0.995, rely=0.012, anchor="ne")
        except Exception:
            pass

    # ------------------------------------------------------- 汉化补丁版本检查
    @staticmethod
    def _detect_zh_version() -> str | None:
        """从仓库 README 里读汉化版本（v0.8.6-preview 这种）。"""
        for cand in (ROOT / "README.md", ROOT.parent / "README.md"):
            try:
                if cand.is_file():
                    m = re.search(r"v\d+\.\d+\.\d+[-\w]*", cand.read_text(encoding="utf-8"))
                    if m:
                        return m.group(0)
            except OSError:
                pass
        return None

    def _zh_release_latest(self) -> dict | None:
        """查汉化补丁的最新 Release（排除助手自己的 release）；带 6 小时缓存。"""
        import json as _json
        import time as _time
        import urllib.request as _ur
        cache_path = ROOT / "build" / "zh_release_cache.json"
        try:
            if cache_path.is_file():
                cache = _json.loads(cache_path.read_text(encoding="utf-8"))
                if _time.time() - cache.get("ts", 0) < 6 * 3600 and cache.get("tag"):
                    return cache
        except Exception:
            pass
        try:
            req = _ur.Request("https://api.github.com/repos/Aprilfade/pcm2026-zh/releases",
                              headers={"User-Agent": "PCM26-Paimon",
                                       "Accept": "application/vnd.github+json"})
            with _ur.urlopen(req, timeout=8) as resp:
                releases = _json.loads(resp.read().decode("utf-8", "replace"))
        except Exception as e:
            if cache_path.is_file():
                try:
                    return _json.loads(cache_path.read_text(encoding="utf-8"))
                except Exception:
                    pass
            return None
        for rel in releases:
            tag = str(rel.get("tag_name") or "")
            if tag.startswith("paimon-assistant"):
                continue
            info = {"ts": _time.time(), "tag": tag, "name": rel.get("name", tag),
                    "html_url": rel.get("html_url", RELEASES_URL)}
            try:
                cache_path.parent.mkdir(parents=True, exist_ok=True)
                cache_path.write_text(_json.dumps(info, ensure_ascii=False), encoding="utf-8")
            except OSError:
                pass
            return info
        return None

    def _check_zh_update(self, manual: bool = False) -> None:
        local = self._detect_zh_version()
        rel = self._zh_release_latest()
        if not rel:
            if manual:
                self.root.after(0, self.say, "汉化补丁检查失败（网络不可用）")
            return
        tag = rel.get("tag", "")
        if local and tag and tag.replace("v", "") == local.replace("v", ""):
            self.root.after(0, self.say, f"汉化补丁：已是最新（{tag}）")
            return
        if local:
            self.root.after(0, self.say, f"🔔 汉化补丁有新版本：{tag}（当前 {local}）")
        else:
            self.root.after(0, self.say, f"汉化补丁最新版本：{tag}（本地未检测到汉化版本信息）")

        def _btn():
            try:
                btn = tk.Button(self.root, text=f"汉化 {tag}", bg="#b8e0c8", fg="#2f5540",
                                relief="flat", font=("Microsoft YaHei UI", 9, "bold"),
                                command=lambda: webbrowser.open(rel.get("html_url") or RELEASES_URL))
                btn.place(relx=0.995, rely=0.075, anchor="ne")
            except Exception:
                pass
        self.root.after(0, _btn)

    # --------------------------------------------------------------- 环境自检
    def _find_game_dir(self) -> Path | None:
        """通过 Steam 库目录找 PCM26 游戏根目录。"""
        import re as _re
        libraries = []
        try:
            import winreg as _wr
            for hive, key in ((_wr.HKEY_CURRENT_USER, r"Software\Valve\Steam"),
                              (_wr.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam")):
                try:
                    with _wr.OpenKey(hive, key) as k:
                        val, _ = _wr.QueryValueEx(k, "SteamPath")
                        libraries.append(Path(val))
                except OSError:
                    pass
        except Exception:
            pass
        for lib in list(libraries):
            try:
                vdf = lib / "steamapps" / "libraryfolders.vdf"
                if vdf.is_file():
                    text = vdf.read_text(encoding="utf-8", errors="ignore")
                    for m in _re.finditer(r'"path"\s+"([^"]+)"', text):
                        libraries.append(Path(m.group(1)))
            except OSError:
                pass
        for lib in libraries:
            game = lib / "steamapps" / "common" / "Pro Cycling Manager 2026"
            if (game / "PCM" / "Binaries" / "Win64" / "GameCyclingDLL_Master.dll").is_file():
                return game
        return None

    def run_diagnostics(self) -> None:
        threading.Thread(target=self._diagnostics_worker, daemon=True).start()
        self.say("—— 环境自检开始 ——")

    def _diagnostics_worker(self) -> None:
        from pathlib import Path as _P
        lines: list[tuple[str, str, str]] = []  # (status OK/WARN/FAIL, 项目, 详情)

        def add(status: str, item: str, detail: str) -> None:
            lines.append((status, item, detail))

        # 1) 助手版本 + 运行环境
        add("OK", "助手版本", f"v{APP_VERSION}")
        try:
            if PYW.is_file():
                add("OK", "Python 运行时", str(PYW))
                try:
                    out = subprocess.run([str(PY), "-c", "import sys;print(sys.version.split()[0])"],
                                         capture_output=True, text=True, timeout=10,
                                         creationflags=0x08000000)
                    add("OK", "Python 版本", (out.stdout or "").strip() or "未知")
                except Exception as e:
                    add("WARN", "Python 版本", f"检测失败：{e}")
            else:
                add("FAIL", "Python 运行时", f"未找到：{PYW}")
        except Exception as e:
            add("FAIL", "Python 运行时", str(e))

        # 2) 存档
        try:
            import sys as _sys
            _sys.path.insert(0, str(ROOT / "tools"))
            import pcm26_paths as _paths
            cloud = _paths.cloud_dir()
            latest = _paths.latest_career()
            if cloud.is_dir():
                careers = sorted(cloud.glob("Career_*.cdb"), key=lambda x: x.stat().st_mtime, reverse=True)
                add("OK", "存档目录", f"{cloud}（{len(careers)} 个 Career）")
            else:
                add("FAIL", "存档目录", f"不存在：{cloud}")
            if latest.is_file():
                mt = time.strftime("%Y-%m-%d %H:%M", time.localtime(latest.stat().st_mtime))
                add("OK", "最新存档", f"{latest.name}（{mt}）")
                try:
                    from cdb import read_cdb
                    data = read_cdb(str(latest))
                    n = data.count(b"\x00")  # 粗略
                    add("OK", "存档读取", f"可读取（{latest.stat().st_size/1024/1024:.1f} MB）")
                except Exception as e:
                    add("WARN", "存档读取", f"读取失败：{e}")
            else:
                add("WARN", "最新存档", f"未找到：{latest}")
        except Exception as e:
            add("FAIL", "存档检测", str(e))

        # 3) 游戏目录
        try:
            game = self._find_game_dir()
            if game:
                add("OK", "游戏目录", str(game))
                backups = list(game.glob("PCM26-ZH-Backup-*"))
                if backups:
                    add("OK", "汉化补丁", f"已安装（备份目录 {backups[0].name}）")
                else:
                    add("WARN", "汉化补丁", "未检测到汉化备份目录（可能未安装汉化）")
            else:
                add("WARN", "游戏目录", "未在 Steam 库中找到游戏（游戏可能装在其他位置）")
        except Exception as e:
            add("WARN", "游戏目录", str(e))

        # 4) 汉化版本
        try:
            local = self._detect_zh_version()
            add("OK" if local else "WARN", "汉化版本",
                local or "未检测到（不是从汉化仓库目录运行）")
        except Exception as e:
            add("WARN", "汉化版本", str(e))

        # 5) 日志 / 运行状态
        log_path = ROOT / "build" / "gui_error.log"
        if log_path.is_file():
            add("OK", "错误日志", f"{log_path}（{log_path.stat().st_size/1024:.1f} KB）")
        else:
            add("OK", "错误日志", "暂无（没有报错）")
        add("OK" if not game_running() else "WARN", "游戏进程",
            "未运行" if not game_running() else "正在运行（写存档功能会受限）")

        # 6) 保存报告
        stamp = time.strftime("%Y%m%d_%H%M%S")
        report = ROOT / "build" / f"diagnostics_{stamp}.txt"
        try:
            report.parent.mkdir(parents=True, exist_ok=True)
            text = "\n".join(f"[{st}] {item}: {detail}" for st, item, detail in lines)
            report.write_text(text + "\n", encoding="utf-8")
        except OSError:
            report = None

        self.root.after(0, self.say, f"自检完成：{sum(1 for x in lines if x[0] == 'FAIL')} 项失败，"
                                     f"{sum(1 for x in lines if x[0] == 'WARN')} 项警告")
        self.root.after(0, self._show_diagnostics, lines, report)

    def _show_diagnostics(self, lines, report) -> None:
        win = tk.Toplevel(self.root)
        win.title("环境自检 · 派蒙助手")
        win.configure(bg=BG)
        win.geometry("640x460")
        try:
            win.attributes("-topmost", True)
        except Exception:
            pass
        tk.Label(win, text="✦ 环境自检 ✦", bg=BG, fg=TITLE,
                 font=("Microsoft YaHei UI", 14, "bold")).pack(anchor="w", padx=16, pady=(10, 4))
        box = tk.Text(win, bg=CARD, fg=TEXT, relief="flat", font=("Microsoft YaHei UI", 10),
                      wrap="word", highlightthickness=0, padx=10, pady=8)
        box.pack(fill="both", expand=True, padx=16, pady=6)
        colors = {"OK": "#6fbf8f", "WARN": "#d9a63c", "FAIL": "#d96a4a"}
        for st, item, detail in lines:
            box.insert("end", f"[{st}] ", ("tag_" + st,))
            box.insert("end", f"{item}：{detail}\n")
        for st, color in colors.items():
            box.tag_config("tag_" + st, foreground=color)
        box.config(state="disabled")
        btns = tk.Frame(win, bg=BG)
        btns.pack(fill="x", padx=16, pady=(0, 10))

        def save_report():
            if report:
                os.startfile(str(report))
            else:
                self.say("报告保存失败")

        tk.Button(btns, text="打开报告", command=save_report, bg=CARD, fg=TEXT, relief="flat",
                  font=("Microsoft YaHei UI", 10), padx=12, pady=4).pack(side="left", padx=4)
        tk.Button(btns, text="关闭", command=win.destroy, bg=CARD, fg=TEXT, relief="flat",
                  font=("Microsoft YaHei UI", 10), padx=12, pady=4).pack(side="left", padx=4)
        if report:
            tk.Label(btns, text=f"报告：{report.name}", bg=BG, fg="#8aa0b8",
                     font=("Microsoft YaHei UI", 9)).pack(side="right")

    # ------------------------------------------------------------------ 工具
    def say(self, text: str) -> None:
        self.log.insert("end", text + "\n")
        self.log.see("end")

    def paimon_says(self, text: str) -> None:
        self.bubble.itemconfig(self.speech, text=text)

    def refresh_balance(self) -> None:
        self.balance_var.set(f"{wallet_balance():,} 元")

    def run_tool(self, args: list[str]) -> str:
        env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}
        try:
            out = subprocess.run([str(PY), *args], cwd=str(ROOT), capture_output=True,
                                 text=True, encoding="utf-8", errors="replace",
                                 env=env, timeout=600)
            return ((out.stdout or "") + (out.stderr or "")).strip()
        except Exception as e:
            return f"执行失败: {e}"

    # ------------------------------------------------------------------ 流程
    def settle(self, force: bool = False) -> None:
        running = game_running()
        if running and not force:
            self.root.after(0, self.say,
                            "检测到游戏正在运行，已跳过自动结算（退出游戏后重新打开启动器即可结算）。")
            self.root.after(0, self.paimon_says, "游戏还开着，先不结算啦～ 退出后再来找我！")
            self.root.after(0, self.refresh_balance)
            self.root.after(0, self.refresh_boost)
            self.root.after(0, self.show_last_race_report)
            return
        try:
            import json as _json
            import time as _time
            stamp = ROOT / "build" / "last_settle.json"
            if not force and stamp.exists():
                ts = float(_json.loads(stamp.read_text(encoding="utf-8")).get("ts", 0))
                if _time.time() - ts < 1800:
                    self.root.after(0, self.refresh_balance)
                    return
            stamp.parent.mkdir(parents=True, exist_ok=True)
            stamp.write_text(_json.dumps({"ts": _time.time()}), encoding="utf-8")
        except Exception:
            pass
        tasks = [
            ("青训/经理模式", ["tools/youth_manager.py", "apply"] + (["--force"] if force else [])),
            ("个人模式", ["tools/pcm2026_procyclist.py", "auto"] + (["--force"] if force else [])),
            ("钱包收入", ["tools/pcm2026_wallet.py", "income"] + (["--force"] if force else [])),
        ]
        for name, args in tasks:
            self.root.after(0, self.say, f"—— {name} ——")
            text = self.run_tool(args)
            self.root.after(0, self.say, text)
        self.root.after(0, self.refresh_balance)
        self.root.after(0, self.refresh_boost)
        self.root.after(0, self.show_last_race_report)

        def _skill_notice():
            try:
                info = self._read_personal_info()
                pcomp = info.get("pcomp") or 0
                if pcomp > 0:
                    self.say(f"✨ 你有 {pcomp} 点技能点可用！打开游戏 → 技能页面分配")
                    self.paimon_says(f"技能点有 {pcomp} 点可用哦～")
            except Exception:
                pass
        self.root.after(1200, _skill_notice)

        def _auto_post_race():
            try:
                rp = ROOT / "build" / "race_report.json"
                mk = ROOT / "build" / "last_auto_restore.json"
                if not rp.exists():
                    return
                rep = json.loads(rp.read_text(encoding="utf-8"))
                t = rep.get("time")
                last = {}
                if mk.exists():
                    last = json.loads(mk.read_text(encoding="utf-8"))
                if last.get("time") == t:
                    return
                ok, msg = self._do_restore()
                if ok:
                    self.say("🔄 赛后自动恢复：疲劳清零，体能/锐度已拉满（免费）")
                    mk.write_text(json.dumps({"time": t}), encoding="utf-8")
            except Exception:
                pass
        self.root.after(2500, _auto_post_race)
        try:
            self.root.after(0, self.show_objectives)
        except Exception:
            pass
        self.root.after(0, self.paimon_says,
                        "都算好啦！钱包鼓鼓的～" if force or not running else "需要结算的话下次关游戏再开哦～")

    def buy(self, item: str) -> None:
        extra = []
        if game_running():
            extra = ["--force"]
        self.root.after(0, self.say, f"—— 购买 {item} ——")
        text = self.run_tool(["tools/pcm2026_wallet.py", "buy", item, *extra])
        self.root.after(0, self.say, text)
        self.root.after(0, self.refresh_balance)
        self.root.after(0, self.paimon_says, random.choice(PAIMON_LINES))

    def _manual_settle(self) -> None:
        """手动结算：游戏运行中会弹确认，只写数据不碰代码。"""
        if game_running():
            ok = messagebox.askyesno(
                "派蒙提醒",
                "检测到游戏正在运行。\n\n请先把游戏退到【主菜单】（不要停在已载入的存档/比赛），\n"
                "确认后派蒙会手动结算，写入会在下次读档时生效。\n\n现在结算吗？",
            )
            if not ok:
                return
            threading.Thread(target=self.settle, kwargs={"force": True}, daemon=True).start()
        else:
            threading.Thread(target=self.settle, daemon=True).start()
        self.say("手动结算开始…")

    def open_error_log(self) -> None:
        path = ROOT / "build" / "gui_error.log"
        if not path.exists():
            self.say(f"暂无错误日志（{path}）")
            return
        try:
            os.startfile(str(path))  # noqa: S606
        except Exception as e:
            self.say(f"打开日志失败：{e}")

    def show_about(self) -> None:
        import re as _re
        win = tk.Toplevel(self.root)
        win.title("关于 · 派蒙助手")
        win.configure(bg=BG)
        win.geometry("520x360")
        win.resizable(False, False)
        try:
            win.attributes("-topmost", True)
        except Exception:
            pass

        def line(text: str, bold: bool = False, color=TEXT):
            tk.Label(win, text=text, bg=BG, fg=color, anchor="w", justify="left",
                     font=("Microsoft YaHei UI", 11 if bold else 10, "bold" if bold else "normal"),
                     wraplength=480).pack(fill="x", padx=18, pady=2)

        # 汉化补丁版本：在仓库根目录时读 README/resources
        zh_version = "未检测到（当前目录不是汉化根目录）"
        for cand in (ROOT / "README.md", ROOT.parent / "README.md"):
            try:
                if cand.is_file():
                    m = _re.search(r"v\d+\.\d+\.\d+[-\w]*", cand.read_text(encoding="utf-8"))
                    if m:
                        zh_version = m.group(0)
                        break
            except OSError:
                pass
        # 内嵌 Python 版本
        py_version = "未找到运行时"
        try:
            import subprocess as _sp
            out = _sp.run([str(PY), "-c", "import sys;print(sys.version.split()[0])"],
                          capture_output=True, text=True, timeout=10,
                          creationflags=0x08000000)
            if out.returncode == 0 and out.stdout.strip():
                py_version = out.stdout.strip()
        except Exception:
            pass

        line("✦ PCM26 派蒙助手 ✦", bold=True, color=TITLE)
        line(f"助手版本：v{APP_VERSION}")
        line(f"运行环境：{py_version}（{PY}）")
        line(f"汉化补丁：{zh_version}")
        line(f"错误日志：{ROOT / 'build' / 'gui_error.log'}")
        line("")
        line("GitHub：https://github.com/Aprilfade/pcm2026-zh", color=ACCENT_DARK)

        btns = tk.Frame(win, bg=BG)
        btns.pack(fill="x", padx=18, pady=12)
        for text, cmd in (("打开日志", self.open_error_log),
                          ("打开发布页", lambda: webbrowser.open(RELEASES_URL)),
                          ("关闭", win.destroy)):
            tk.Button(btns, text=text, command=cmd, bg=CARD, fg=TEXT, relief="flat",
                      font=("Microsoft YaHei UI", 10), padx=12, pady=4).pack(side="left", padx=4)

    def _confirm_running(self) -> bool:
        if not game_running():
            return True
        return messagebox.askyesno(
            "派蒙提醒",
            "游戏正在运行。\n\n请先把游戏退回到【主菜单】（不要停在已载入的存档/比赛中），\n"
            "确认后派蒙会直接写入存档，下次读档时生效。\n\n现在写入吗？",
        )

    def buy_restore(self):
        if self._confirm_running():
            threading.Thread(target=self.buy, args=("restore",), daemon=True).start()

    def buy_agent(self):
        if self._confirm_running():
            threading.Thread(target=self.buy, args=("agent",), daemon=True).start()

    def buy_age(self):
        if not self._confirm_running():
            return
        if messagebox.askyesno("派蒙确认", "真的要花 100 万让车手年轻 1 岁吗？"):
            threading.Thread(target=self.buy, args=("age",), daemon=True).start()

    def free_vram(self) -> None:
        stopped = []
        try:
            import pcm26_gptsovits as gs
            if gs.server_up():
                gs.stop_server()
                stopped.append("GPT-SoVITS")
        except Exception:
            pass
        try:
            import pcm26_voice as v
            if v.stop_server():
                stopped.append("CosyVoice")
        except Exception:
            pass
        msg = ("已释放：" + "、".join(stopped)) if stopped else "当前没有运行中的语音服务"
        try:
            self.paimon_says(msg)
        except Exception:
            pass

    def backfill_race(self) -> None:
        win = tk.Toplevel(self.root)
        win.title("补录上一场比赛")
        win.configure(bg=BG)
        win.geometry("340x240")
        try:
            win.attributes("-topmost", True)
        except Exception:
            pass
        tk.Label(win, text="名次（留空表示未完赛）", bg=BG, fg=TEXT,
                 font=("Microsoft YaHei UI", 10)).pack(anchor="w", padx=16, pady=(14, 2))
        e_rank = tk.Entry(win, font=("Microsoft YaHei UI", 11))
        e_rank.pack(fill="x", padx=16)
        tk.Label(win, text="挑战完成数（0-3）", bg=BG, fg=TEXT,
                 font=("Microsoft YaHei UI", 10)).pack(anchor="w", padx=16, pady=(10, 2))
        e_pass = tk.Entry(win, font=("Microsoft YaHei UI", 11))
        e_pass.pack(fill="x", padx=16)
        e_pass.insert(0, "0")

        def go() -> None:
            txt = e_rank.get().strip()
            try:
                rk = int(txt) if txt else None
            except Exception:
                rk = None
            try:
                ps = max(0, min(3, int(e_pass.get().strip() or 0)))
            except Exception:
                ps = 0
            try:
                import importlib.util
                p = ROOT / "tools" / "pcm26_backfill.py"
                if not p.exists():
                    p = ROOT.parent / "tools" / "pcm26_backfill.py"
                spec = importlib.util.spec_from_file_location("pcm26_backfill", p)
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                res = mod.backfill(rk, ps)
                self.say("—— 补录完成 ——")
                for line in res.get("steps", []):
                    self.say(line)
                self.paimon_says("成绩补上啦，下一场结束会弹采访")
            except Exception as e:
                self.say(f"补录失败：{e}")
            win.destroy()

        RoundButton(win, "确认补录", go, w=150, h=42, bg=GREEN, hover=GREEN_DARK).pack(pady=16)

    def new_career(self) -> None:
        import tkinter.messagebox as mb
        ok = mb.askyesno(
            "派蒙确认",
            "要把助手侧的个人模式进度重置为新档初始值吗？\n\n"
            "钱包、人气、车队关系、剧情历史、训练、卡片\n"
            "都会清零（会先自动备份到 build 目录）")
        if not ok:
            return
        try:
            import importlib.util
            p = ROOT / "tools" / "pcm26_newcareer.py"
            if not p.exists():
                p = ROOT.parent / "tools" / "pcm26_newcareer.py"
            spec = importlib.util.spec_from_file_location("pcm26_newcareer", p)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            r = mod.reset()
            self.paimon_says("新档初始化完成，旧数据已备份")
            self.say("已重置：" + "、".join(r["files"]))
            self.refresh_balance()
        except Exception as e:
            self.say(f"初始化失败：{e}")

    def launch_game(self) -> None:
        self._pre_race_check()
        self.paimon_says("出发！派蒙会给你加油的！")
        self.say("正在通过 Steam 启动 PCM26…")
        try:
            os.startfile(GAME_URI)  # noqa: S606
        except Exception:
            subprocess.Popen(["cmd", "/c", "start", "", GAME_URI])
        self.say("已发出启动请求，这个窗口可以关掉啦～")
        self.root.after(8000, self.refresh_boost)
        self.root.after(1000, self._wait_game_then_hud)

    def _wait_game_then_hud(self) -> None:
        """游戏进程出现后自动打开赛事助手（只开一次，HUD 自带单实例保护）。"""
        if game_running():
            self.open_hud()
            return
        if getattr(self, "_hud_wait_rounds", 0) < 60:
            self._hud_wait_rounds = getattr(self, "_hud_wait_rounds", 0) + 1
            self.root.after(2000, self._wait_game_then_hud)

    def open_hud(self) -> None:
        """打开派蒙赛事助手悬浮窗（比赛中显示速度/功率/心率/体力）。"""
        script = str(ROOT / "tools" / "pcm2026_race_hud.py")
        try:
            subprocess.Popen([str(PYW), script],
                             cwd=str(ROOT))
            self.say("赛事助手已打开：比赛中会显示速度/功率/心率/体力～")
            self.paimon_says("派蒙把数据板搬过来啦！")
        except Exception as e:
            self.say(f"打开赛事助手失败: {e}")

    def _pre_race_check(self) -> None:
        """赛前准备检查：疲劳偏高/体能不足时提醒。"""
        try:
            info = self._read_personal_info()
            fat = info.get("fatigue")
            fit = info.get("fit")
            fresh = info.get("fresh")
            msgs = []
            if fat is not None and fat > 20:
                msgs.append(f"疲劳偏高（{fat}），建议先做状态恢复")
            if fit is not None and fit < 70:
                msgs.append(f"体能不足（{fit}），状态不佳")
            if fresh is not None and fresh < 70:
                msgs.append(f"锐度偏低（{fresh}）")
            if msgs:
                self.say("⚠ 赛前检查：" + "；".join(msgs))
                self.paimon_says("派蒙：状态好像不太行，要恢复一下吗？")
            else:
                self.say("✅ 赛前检查：状态良好，出发！")
        except Exception:
            pass

    def _do_restore(self):
        """实际执行状态恢复，返回 (ok, msg)。游戏必须在关闭状态。"""
        if game_running():
            return False, "游戏正在运行，请先退出游戏再恢复状态"
        try:
            import sys as _sys
            _sys.path.insert(0, str(ROOT / "tools"))
            from cdb import read_cdb, write_cdb, parse_block, walk
            from extract import table_columns
            import struct as _struct, shutil as _shutil, datetime as _dt
            save_dir = _pcm_cloud_dir()
            cand = sorted(save_dir.glob("ProCyclist_*.cdb"))
            if not cand:
                return False, "找不到个人模式存档"
            path = cand[-1]
            data = bytearray(read_cdb(str(path)))
            root = parse_block(bytes(data), 0)
            tabs = {b.name: b for b in walk(root) if b.btype == 16 and b.name}
            pc = {c["name"]: c["values"] for c in table_columns(bytes(data), "DYN_procyclist")}
            rid = int(pc["fkIDcyclist"][0])
            fit_blk = tabs.get("DYN_cyclist_fitness")
            if fit_blk is None:
                return False, "找不到体能表"
            cont = next(c for c in fit_blk.children if c.btype == 18)
            idf = next(x for x in cont.children if x.btype == 32 and x.name == "IDcyclist")
            idg = next(g for g in idf.children if g.btype == 34)
            row = None
            for i in range(0, 20000):
                off = idg.payload_off + i * 4
                if off + 4 > len(data):
                    break
                if _struct.unpack_from("<i", data, off)[0] == rid:
                    row = i
                    break
            if row is None:
                return False, "找不到车手行"
            for col, val in (("value_f_FIT", 100.0), ("value_f_prepa", 100.0), ("value_f_freshness", 100.0),
                             ("value_f_fat_phy", 0.0), ("peak_value", 100.0)):
                try:
                    f = next(x for x in cont.children if x.btype == 32 and x.name == col)
                    g = next(g for g in f.children if g.btype == 34)
                    raw = _struct.unpack("<I", _struct.pack("<f", float(val)))[0]
                    _struct.pack_into("<I", data, g.payload_off + row * 4, raw)
                except Exception:
                    pass
            stamp = _dt.datetime.now().strftime("%Y%m%d-%H%M%S")
            _shutil.copy2(path, path.with_name(path.name + f".bak-restore-{stamp}"))
            write_cdb(str(path), bytes(data))
            return True, "状态恢复完成：疲劳清零，体能/锐度/备战 100（免费）"
        except Exception as e:
            return False, f"状态恢复失败：{e}"

    def restore_state_free(self) -> None:
        ok, msg = self._do_restore()
        self.say(("✅ " if ok else "⚠ ") + msg)
        if ok:
            self.paimon_says("状态拉满！出发吧～")

    def open_auto_ds(self) -> None:
        script = str(ROOT / "tools" / "pcm2026_ai_driver.py")
        try:
            subprocess.Popen([str(PY), script],
                             cwd=str(ROOT), creationflags=0x00000010)
            self.say("已启动 AI 驾驶（按键版）：比赛中自动下发战术指令，控制台窗口=开关")
        except Exception as e:
            self.say(f"启动失败：{e}")

    def open_rt_tactics(self) -> None:
        script = str(ROOT / "tools" / "pcm2026_manager_race.py")
        try:
            subprocess.Popen([str(PYW), script], cwd=str(ROOT))
            self.say("已打开实时战术面板（比赛中用，F11 隐藏）")
        except Exception as e:
            self.say(f"打开失败：{e}")

    def open_manager(self) -> None:
        script = str(ROOT / "tools" / "pcm2026_manager_assist.py")
        try:
            subprocess.Popen([str(PYW), script], cwd=str(ROOT))
            self.say("已打开经理模式助手（车队总览/阵容/合同到期/潜力榜/目标赛事/财务）")
        except Exception as e:
            self.say(f"打开失败：{e}")

    def open_content(self) -> None:
        script = str(ROOT / "tools" / "pcm2026_content_boost.py")
        try:
            subprocess.Popen([str(PYW), script], cwd=str(ROOT))
            self.say("已打开内容增强（比赛奖金/赞助预算/赛事声望/合同报价有效期）")
        except Exception as e:
            self.say(f"打开失败：{e}")

    def open_tuning(self) -> None:
        script = str(ROOT / "tools" / "pcm2026_procyclist_tuning.py")
        try:
            subprocess.Popen([str(PYW), script], cwd=str(ROOT))
            self.say("已打开个人模式调校（成长速度/属性成长/疲劳/难度/XP）")
        except Exception as e:
            self.say(f"打开失败：{e}")

    def open_dbedit(self) -> None:
        script = str(ROOT / "tools" / "pcm2026_dbedit.py")
        try:
            subprocess.Popen([str(PYW), script], cwd=str(ROOT))
            self.say("已打开数据表编辑器（通用 CDB 表浏览/编辑）")
        except Exception as e:
            self.say(f"打开失败：{e}")

    def open_rider_editor(self) -> None:
        script = str(ROOT / "tools" / "pcm2026_editor.py")
        try:
            subprocess.Popen([str(PYW), script], cwd=str(ROOT))
            self.say("已打开车手编辑器（属性/潜力/合同批量编辑）")
        except Exception as e:
            self.say(f"打开失败：{e}")

    # ---------------------------------------------------------- 个人主页
    def _read_personal_info(self) -> dict:
        """从个人模式存档读取：车手、等级XP、技能点、合同、球队、状态等。"""
        info = {}
        try:
            import sys as _sys
            _sys.path.insert(0, str(ROOT / "tools"))
            from cdb import read_cdb, parse_block, walk
            from extract import table_columns
            save_dir = _pcm_cloud_dir()
            cand = sorted(save_dir.glob("ProCyclist_*.cdb"))
            if not cand:
                return info
            data = read_cdb(str(cand[-1]))
            root = parse_block(data, 0)
            tabs = {b.name for b in walk(root) if b.btype == 16 and b.name}

            def cols(nm):
                return {c["name"]: c["values"] for c in table_columns(data, nm)}

            pc = cols("DYN_procyclist") if "DYN_procyclist" in tabs else {}
            cyc = cols("DYN_cyclist") if "DYN_cyclist" in tabs else {}
            rider_id = None
            if pc.get("fkIDcyclist"):
                rider_id = int(pc["fkIDcyclist"][0])
                info["xp"] = int(pc.get("value_i_xp", [0])[0])
                info["pcomp"] = int(pc.get("value_i_pcomp", [0])[0])
            if rider_id and cyc.get("IDcyclist"):
                idx = None
                for i, cid in enumerate(cyc["IDcyclist"]):
                    if int(cid) == rider_id:
                        idx = i
                        break
                if idx is not None:
                    info["name"] = f"{cyc['gene_sz_firstname'][idx]} {cyc['gene_sz_lastname'][idx]}"
                    bd = int(cyc.get("gene_i_birthdate", [0])[idx]) if cyc.get("gene_i_birthdate") else 0
                    info["birth"] = bd
                    team_id = int(cyc.get("fkIDteam", [0])[idx]) if cyc.get("fkIDteam") else 0
                    info["team_id"] = team_id
            if "DYN_team" in tabs and info.get("team_id"):
                team = cols("DYN_team")
                for i, tid in enumerate(team.get("IDteam", [])):
                    if int(tid) == info["team_id"]:
                        info["team"] = team.get("gene_sz_name", [""])[i]
                        break
            if "DYN_cyclist_fitness" in tabs and rider_id:
                import struct as _struct
                fit = cols("DYN_cyclist_fitness")
                fi = None
                for i, cid in enumerate(fit.get("IDcyclist", [])):
                    if int(cid) == rider_id:
                        fi = i
                        break
                if fi is not None:
                    def _f(col):
                        try:
                            raw = fit[col][fi]
                            return round(_struct.unpack("<f", _struct.pack("<I", int(raw)))[0], 1)
                        except Exception:
                            return None
                    info["fit"] = _f("value_f_FIT")
                    info["prepa"] = _f("value_f_prepa")
                    info["fresh"] = _f("value_f_freshness")
                    info["fatigue"] = _f("value_f_fat_phy")
            if "DYN_contract_cyclist" in tabs and rider_id:
                con = cols("DYN_contract_cyclist")
                for i, cid in enumerate(con.get("fkIDcyclist", [])):
                    if int(cid) == rider_id and int(con.get("gene_b_active_contract", [0])[i] or 0):
                        info["wage"] = int(con.get("finan_i_period_wage", [0])[i])
                        info["year_begin"] = int(con.get("iYearBegin", [0])[i])
                        info["year_end"] = int(con.get("iYearEnd", [0])[i])
                        break
        except Exception as e:
            info["err"] = str(e)
        # 钱包
        try:
            import json as _json
            w = ROOT / "build" / "procyclist_wallet.json"
            if w.exists():
                info["wallet"] = int(_json.loads(w.read_text(encoding="utf-8")).get("balance", 0))
        except Exception:
            pass
        return info

    def _player_status_text(self) -> list:
        """调用个人模式工具读取状态（疲劳/体能/锐度/备战/潜力等）。"""
        try:
            out = self.run_tool(["tools/pcm2026_procyclist.py", "status"])
            lines = [ln.strip() for ln in out.splitlines() if ln.strip()]
            return lines[:16]
        except Exception:
            return []

    def open_profile(self) -> None:
        import datetime as _dt
        win = tk.Toplevel(self.root)
        win.title("派蒙 · 个人主页")
        win.configure(bg=BG)
        win.geometry("560x620+260+120")
        info = self._read_personal_info()
        pad = tk.Frame(win, bg=BG, padx=16, pady=12)
        pad.pack(fill="both", expand=True)
        tk.Label(pad, text="✦ 个人模式主页 ✦", fg=ACCENT_DARK, bg=BG,
                 font=("Microsoft YaHei", 14, "bold")).pack(anchor="w")

        def row(label, value, color=TEXT):
            f = tk.Frame(pad, bg=BG)
            f.pack(fill="x", pady=1)
            tk.Label(f, text=label, fg="#6b7c93", bg=BG, width=9, anchor="w",
                     font=("Microsoft YaHei", 10)).pack(side="left")
            tk.Label(f, text=str(value), fg=color, bg=BG, anchor="w",
                     font=("Microsoft YaHei", 10, "bold")).pack(side="left")

        row("车手", info.get("name", "?"))
        row("车队", info.get("team", "?"))
        bd = info.get("birth") or 0
        if bd:
            by, bm, bdd = bd // 10000, (bd // 100) % 100, bd % 100
            today = _dt.date.today()
            age = today.year - by - ((today.month, today.day) < (bm, bdd))
            row("年龄", f"{age} 岁（{by}-{bm:02d}-{bdd:02d}）")
        row("经验 XP", info.get("xp", "?"))
        row("技能点", info.get("pcomp", "?"), ACCENT_DARK if info.get("pcomp") else TEXT)
        row("钱包", f"{info.get('wallet', 0):,} 元")
        if info.get("wage"):
            row("合同", f"{info.get('year_begin')}~{info.get('year_end')} · 月薪 {info.get('wage',0):,}")
        if info.get("fit") is not None:
            fat = info.get("fatigue")
            row("体能", f"{info.get('fit')}  （锐度 {info.get('fresh')} · 备战 {info.get('prepa')}）")
            row("疲劳", f"{fat} " + ("⚠ 偏高" if fat and fat > 20 else "✅"), WARN if fat and fat > 20 else TEXT)

        tk.Label(pad, text="「当前状态」", fg=PINK, bg=BG,
                 font=("Microsoft YaHei", 10, "bold")).pack(anchor="w", pady=(10, 2))
        txt = tk.Text(pad, height=6, bg="#f7fbff", fg=TEXT, font=("Consolas", 9))
        txt.pack(fill="x")
        status_lines = self._player_status_text()
        if status_lines:
            txt.insert("end", "\n".join(status_lines))
        else:
            txt.insert("end", "（需要在游戏关闭时读取；或运行 tools/pcm2026_procyclist.py status）")
        txt.config(state="disabled")

        tk.Label(pad, text="「本赛季目标比赛」", fg=PINK, bg=BG,
                 font=("Microsoft YaHei", 10, "bold")).pack(anchor="w", pady=(10, 2))
        names = self._load_objectives()
        tk.Label(pad, text="、".join(names) if names else "（未读取到）",
                 fg=TEXT, bg=BG, wraplength=500, justify="left",
                 font=("Microsoft YaHei", 10)).pack(anchor="w")

        tk.Button(pad, text="刷新", command=lambda: (win.destroy(), self.open_profile()),
                  bg="#cfe8ff", fg=TEXT, relief="flat",
                  font=("Microsoft YaHei", 10)).pack(anchor="e", pady=(12, 0))

    # ---------------------------------------------------------- 战报/成长
    def open_history(self) -> None:
        """打开战报历史窗口：最近比赛列表 + 功率/心率/体力趋势曲线。"""
        import json as _json
        win = tk.Toplevel(self.root)
        win.title("派蒙战报 · 成长曲线")
        win.configure(bg=BG)
        win.geometry("760x520+200+120")
        win.attributes("-topmost", False)
        hist = []
        hp = ROOT / "build" / "race_history.json"
        try:
            if hp.exists():
                hist = _json.loads(hp.read_text(encoding="utf-8"))
        except Exception:
            hist = []
        tk.Label(win, text="比赛历史（最近 10 场）", fg=ACCENT, bg=BG,
                 font=("Microsoft YaHei", 12, "bold")).pack(anchor="w", padx=12, pady=(10, 2))
        txt = tk.Text(win, height=8, bg="#f7fbff", fg=FG, font=("Consolas", 9))
        txt.pack(fill="x", padx=12)
        if not hist:
            txt.insert("end", "还没有比赛记录。跑一场完整比赛后会自动记录。")
        else:
            for r in hist[-10:][::-1]:
                txt.insert("end", f"{r.get('time','?')} | {r.get('duration_s',0)}s | "
                                   f"均功 {r.get('avg_power',0):.0f}W ({r.get('avg_wkg',0):.2f}W/kg) | "
                                   f"峰值 {r.get('max_power',0):.0f}W | 心率 {r.get('avg_hr',0):.0f}/{r.get('max_hr',0):.0f} | "
                                   f"最低体力 {r.get('energy_min_pct')}% | 挑战 {r.get('passed',0)}/3 | +{r.get('reward',0)}\n")
        txt.config(state="disabled")

        tk.Label(win, text="成长曲线（蓝=平均功率 红=平均心率 绿=最低体力%）", fg=PINK, bg=BG,
                 font=("Microsoft YaHei", 10)).pack(anchor="w", padx=12, pady=(8, 2))
        cv = tk.Canvas(win, bg="#f7fbff", height=230, highlightthickness=0)
        cv.pack(fill="x", padx=12, pady=(0, 10))
        self._draw_curves(cv, hist[-20:])

        def on_resize(_e):
            cv.delete("all")
            self._draw_curves(cv, hist[-20:])
        cv.bind("<Configure>", on_resize)

        # 战报卡片图片
        try:
            card = ROOT / "build" / "report_card.png"
            if card.exists():
                im = Image.open(card)
                im.thumbnail((760, 250))
                self._hist_card_img = ImageTk.PhotoImage(im)
                tk.Label(win, image=self._hist_card_img, bg=BG).pack(pady=(0, 8))
        except Exception:
            pass

    def _draw_curves(self, cv: tk.Canvas, data: list) -> None:
        w = cv.winfo_width() or 720
        h = cv.winfo_height() or 230
        pad = 30
        if not data:
            cv.create_text(w // 2, h // 2, text="暂无数据（跑几场比赛后出现曲线）", fill=FG)
            return

        def series(key):
            vals = []
            for r in data:
                v = r.get(key)
                if v is None:
                    vals.append(0.0)
                else:
                    vals.append(float(v))
            return vals

        pv = series("avg_power")
        hv = series("avg_hr")
        ev = series("energy_min_pct")
        n = len(data)
        maxp = max(1.0, max(pv))
        maxh = max(1.0, max(hv))

        def points(vals, vmax):
            pts = []
            for i, v in enumerate(vals):
                x = pad + (w - 2 * pad) * (i / max(1, n - 1))
                y = h - pad - (h - 2 * pad) * (v / vmax)
                pts.extend([x, y])
            return pts

        cv.create_line(pad, h - pad, w - pad, h - pad, fill="#334")
        cv.create_line(pad, pad, pad, h - pad, fill="#334")
        cv.create_line(*points(pv, maxp), fill=ACCENT, width=2)
        cv.create_line(*points(hv, maxh), fill=WARN, width=2)
        cv.create_line(*points(ev, 100.0), fill=GREEN, width=2)
        cv.create_text(pad + 4, pad + 2, text=f"功率峰值 {maxp:.0f}W", fill=ACCENT, anchor="nw")
        cv.create_text(w - pad - 4, pad + 2, text=f"心率峰值 {maxh:.0f}", fill=WARN, anchor="ne")

    def _load_objectives(self):
        """从个人模式存档读取本赛季目标比赛名称。"""
        try:
            import sys as _sys
            _sys.path.insert(0, str(ROOT / "tools"))
            from cdb import read_cdb, parse_block, walk
            from extract import table_columns
            save_dir = _pcm_cloud_dir()
            cand = sorted(save_dir.glob("ProCyclist_*.cdb"))
            if not cand:
                return []
            data = read_cdb(str(cand[-1]))
            root = parse_block(data, 0)
            tabs = {b.name: b for b in walk(root) if b.btype == 16 and b.name}
            if "DYN_cyclist_objective" not in tabs or "STA_race" not in tabs:
                return []
            obj = {c["name"]: c["values"] for c in table_columns(data, "DYN_cyclist_objective")}
            pc = {c["name"]: c["values"] for c in table_columns(data, "DYN_procyclist")}
            rider_ids = set(pc.get("fkIDcyclist", []))
            race_tab = {c["name"]: c["values"] for c in table_columns(data, "STA_race")}
            id2name = {}
            for i, rid in enumerate(race_tab.get("IDrace", [])):
                nm = race_tab.get("gene_sz_race_name", [None] * len(race_tab["IDrace"]))[i]
                if nm:
                    id2name[int(rid)] = nm
            out = []
            for i, cid in enumerate(obj.get("fkIDcyclist", [])):
                if int(cid) in rider_ids:
                    rid = int(obj["fkIDrace"][i])
                    if rid in id2name:
                        out.append(id2name[rid])
            return out
        except Exception:
            return []

    def show_objectives(self) -> None:
        names = self._load_objectives()
        if not names:
            return
        self.say("🎯 本赛季目标比赛：" + "、".join(names))

    # ---------------------------------------------------------- 比赛加速开关
    def boost_read(self) -> str | None:
        text = self.run_tool(["tools/pcm2026_race_speed2.py", "read"])
        if "开关: 01" in text:
            return "on"
        if "开关: 00" in text:
            return "off"
        return None

    def show_last_race_report(self) -> None:
        """启动时显示上一场比赛的战报（由赛事助手生成）。"""
        rp = ROOT / "build" / "race_report.json"
        if not rp.exists():
            return
        try:
            r = json.loads(rp.read_text(encoding="utf-8"))
        except Exception:
            return
        self.say("📋 上一场战报：")
        self.say(f"  时长 {r.get('duration_s', 0)} 秒 | 平均 {r.get('avg_power', 0):.0f}W "
                 f"({r.get('avg_wkg', 0):.2f}W/kg) | 最高 {r.get('max_power', 0):.0f}W")
        self.say(f"  平均心率 {r.get('avg_hr', 0):.0f} bpm | 挑战 {r.get('passed', 0)}/3 完成 "
                 f"| 奖励 {r.get('reward', 0):,}")
        for c in r.get("challenges", []):
            self.say(f"  {'✅' if c.get('ok') else '❌'} {c.get('name')}（{c.get('value')}）")
        if r.get("reward"):
            self.say("  （奖励已加到钱包余额）")

    def refresh_boost(self) -> None:
        if not game_running():
            self.btn_boost.set_label("加速：需比赛", "#9aa7b8")
            return
        state = self.boost_read()
        if state == "on":
            self.btn_boost.set_label("加速：开", "#e08a3c")
        elif state == "off":
            self.btn_boost.set_label("加速：关", "#b48ad8")
        else:
            self.btn_boost.set_label("加速：不可用", "#9aa7b8")

    def toggle_boost(self) -> None:
        if not game_running():
            self.say("游戏未运行：请先进比赛，再点这个按钮开启加速。")
            self.paimon_says("先进比赛再点派蒙哦～")
            self.refresh_boost()
            return
        threading.Thread(target=self._do_toggle_boost, daemon=True).start()

    def _do_toggle_boost(self) -> None:
        current = self.boost_read()
        if current is None:
            self.root.after(0, self.say, "比赛加速不可用：补丁未安装或游戏版本不匹配。")
            self.root.after(0, self.refresh_boost)
            return
        action = "off" if current == "on" else "on"
        text = self.run_tool(["tools/pcm2026_race_speed2.py", action])
        self.root.after(0, self.say, text)
        self.root.after(0, self.refresh_boost)
        self.root.after(0, self.show_last_race_report)
        try:
            self.root.after(0, self.show_objectives)
        except Exception:
            pass
        self.root.after(0, self.paimon_says,
                        "功率加成已开启，冲呀！" if action == "on" else "功率加成已关闭～")


def _log_launcher(msg: str) -> None:
    try:
        import time as _t
        with open(ROOT / "build" / "launcher_run.log", "a", encoding="utf-8") as f:
            f.write(_t.strftime("%Y-%m-%d %H:%M:%S ") + msg + "\n")
    except Exception:
        pass


def main() -> None:
    import sys as _sys
    def _hook(t, e, tb):
        try:
            import traceback
            (ROOT / "build" / "launcher_crash.log").write_text(
                "".join(traceback.format_exception(t, e, tb)), encoding="utf-8")
        except Exception:
            pass
        _log_launcher("EXC " + repr(e))
    _sys.excepthook = _hook
    _log_launcher("start")
    try:
        import ctypes
        from ctypes import wintypes as wt
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.CreateMutexW.restype = wt.HANDLE
        k32.CreateMutexW(None, False, "PCM26_PaimonLauncher_v1")
        if ctypes.get_last_error() == 183:
            return
    except Exception:
        pass
    try:  # 高 DPI 清晰显示
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    root = tk.Tk()

    def _close_all() -> None:
        _log_launcher("close requested")
        try:
            import pcm26_launcher
            pcm26_launcher.stop()
        except Exception:
            pass
        try:
            root.destroy()
        except Exception:
            pass

    try:
        root.protocol("WM_DELETE_WINDOW", _close_all)
    except Exception:
        pass
    _log_launcher("window shown")
    _pos_file = ROOT / "build" / "launcher_position.json"
    try:
        if _pos_file.exists():
            _pos = __import__("json").loads(_pos_file.read_text(encoding="utf-8"))
            root.geometry(f"+{int(_pos.get('x', 0))}+{int(_pos.get('y', 0))}")
    except Exception:
        pass
    Launcher(root)
    _last = {"t": 0.0, "x": -1, "y": -1}
    def _save_pos(_e=None):
        import time as _t, json as _j
        now = _t.time()
        x, y = root.winfo_x(), root.winfo_y()
        if now - _last["t"] > 1.0 and (abs(x - _last["x"]) > 4 or abs(y - _last["y"]) > 4):
            _last.update(t=now, x=x, y=y)
            try:
                (ROOT / "build" / "launcher_position.json").write_text(
                    _j.dumps({"x": x, "y": y}), encoding="utf-8")
            except Exception:
                pass
    root.bind("<Configure>", _save_pos)
    root.mainloop()


if __name__ == "__main__":
    main()
