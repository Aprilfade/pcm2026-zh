#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PCM26 个人模式调校（派蒙版）

直接修改个人模式存档里的 GAM_config 成长参数，让个人模式更轻松/成长更快：
- 成长速度 gene_f_progressSpeed（默认 1.0）
- 属性成长速度 gene_i_caracProgressSpeed（默认 2）
- 疲劳影响 gene_i_freshnessImpact（默认 0）
- 比赛难度 gene_f_raceDifficulty（默认 1.05）
- 经验值 DYN_procyclist.value_i_xp（直接设数值）

会先备份存档；首次使用会记录原版数值，随时可一键恢复。
写存档前游戏必须退出。
"""
from __future__ import annotations

import json
import shutil
import struct
import subprocess
import sys
import tkinter as tk
from datetime import datetime
from pathlib import Path

from pcm26_paths import (cloud_dir as _pcm_cloud_dir,
                         latest_career as _pcm_latest_career,
                         appdata_game as _pcm_appdata_game)

from pcm26_log import install_error_log

install_error_log("tuning")
from tkinter import messagebox

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from cdb import read_cdb, write_cdb, parse_block, walk          # noqa: E402
from extract import table_columns                               # noqa: E402
from rewrite_riders import set_int, table_parts                 # noqa: E402

SAVE_DIR = _pcm_cloud_dir()
ORIG_FILE = ROOT / "build" / "procyclist_tuning_original.json"

BG = "#eaf5ff"
CARD = "#ffffff"
CARD_EDGE = "#bcd8ef"
TEXT = "#33475b"
ACCENT = "#7fb6e8"
ACCENT_DARK = "#5d97cf"
GREEN = "#6fbf8f"
PINK = "#f5a9b8"

PRESETS = {
    "原版": {"progress": 1.0, "carac": 2, "fresh": 0, "diff": 1.05},
    "休闲成长": {"progress": 1.5, "carac": 3, "fresh": 0, "diff": 1.0},
    "快速成长": {"progress": 2.0, "carac": 4, "fresh": 0, "diff": 0.95},
    "极速成长": {"progress": 3.0, "carac": 5, "fresh": 0, "diff": 0.9},
}


def game_running() -> bool:
    try:
        out = subprocess.check_output(
            ["powershell", "-NoProfile", "-Command",
             "(Get-Process PCM-Win64-Shipping -ErrorAction SilentlyContinue | Measure-Object).Count"],
            timeout=10, stderr=subprocess.DEVNULL, creationflags=0x08000000).decode().strip()
        return out not in ("0", "")
    except Exception:
        return False


def fbits(x: float) -> int:
    return struct.unpack("<I", struct.pack("<f", float(x)))[0]


def f_from_bits(v: int) -> float:
    return round(struct.unpack("<f", struct.pack("<I", int(v) & 0xFFFFFFFF))[0], 4)


class Tuning:
    def __init__(self, path: Path):
        self.path = path
        self.data = bytearray(read_cdb(str(path)))
        self.cfg = {c["name"]: c["values"] for c in table_columns(bytes(self.data), "GAM_config")}
        self.pro = {c["name"]: c["values"] for c in table_columns(bytes(self.data), "DYN_procyclist")}

    def get(self, name: str) -> int:
        return int(self.cfg[name][0])

    def set(self, name: str, value: int) -> None:
        set_int(self.data, "GAM_config", name, 0, int(value) & 0xFFFFFFFF)

    def values(self) -> dict:
        return {
            "progress": f_from_bits(self.get("gene_f_progressSpeed")),
            "carac": self.get("gene_i_caracProgressSpeed"),
            "fresh": self.get("gene_i_freshnessImpact"),
            "diff": f_from_bits(self.get("gene_f_raceDifficulty")),
            "xp": int(self.pro["value_i_xp"][0]),
        }

    def apply(self, progress: float, carac: int, fresh: int, diff: float, xp: int | None = None) -> None:
        self.set("gene_f_progressSpeed", fbits(progress))
        self.set("gene_i_caracProgressSpeed", int(carac))
        self.set("gene_i_freshnessImpact", int(fresh))
        self.set("gene_f_raceDifficulty", fbits(diff))
        if xp is not None:
            set_int(self.data, "DYN_procyclist", "value_i_xp", 0, int(xp))

    def save(self) -> None:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        shutil.copy2(self.path, self.path.with_name(self.path.name + f".bak-tuning-{stamp}"))
        write_cdb(str(self.path), bytes(self.data))


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("PCM26 个人模式调校 · 派蒙版")
        self.configure(bg=BG)
        self.geometry("560x520")
        try:
            ico = ROOT / "tools" / "assets" / "paimon.ico"
            if ico.exists():
                self.iconbitmap(str(ico))
        except Exception:
            pass
        self.path = self._latest_save()
        self.t: Tuning | None = None
        self.vars: dict[str, tk.Variable] = {}
        self._build()
        self.reload()

    def _latest_save(self) -> Path | None:
        files = sorted(SAVE_DIR.glob("ProCyclist_*.cdb"), key=lambda x: x.stat().st_mtime, reverse=True)
        files = [f for f in files if not any(k in f.name for k in (".bak", ".before", ".test", ".skillrevert", ".xprevert", ".tuning"))]
        return files[0] if files else None

    def _build(self) -> None:
        head = tk.Frame(self, bg=BG, padx=12, pady=10)
        head.pack(fill="x")
        tk.Label(head, text="◎ 个人模式调校", fg=ACCENT_DARK, bg=BG,
                 font=("Microsoft YaHei", 15, "bold")).pack(side="left")
        tk.Label(head, text="存档：", fg=TEXT, bg=BG, font=("Microsoft YaHei", 9)).pack(side="left", padx=(12, 2))
        self.path_lbl = tk.Label(head, text="", fg=TEXT, bg=BG, font=("Microsoft YaHei", 9))
        self.path_lbl.pack(side="left")

        card = tk.Frame(self, bg=CARD, highlightbackground=CARD_EDGE, highlightthickness=2, padx=14, pady=10)
        card.pack(fill="x", padx=12, pady=6)

        def add_row(label: str, key: str, hint: str, width=12):
            row = tk.Frame(card, bg=CARD)
            row.pack(fill="x", pady=3)
            tk.Label(row, text=label, fg=TEXT, bg=CARD, font=("Microsoft YaHei", 10), width=14, anchor="w").pack(side="left")
            var = tk.StringVar()
            tk.Entry(row, textvariable=var, width=width).pack(side="left")
            tk.Label(row, text=hint, fg="#6b7c93", bg=CARD, font=("Microsoft YaHei", 8)).pack(side="left", padx=8)
            self.vars[key] = var

        add_row("成长速度", "progress", "默认 1.0；2.0 = 双倍成长")
        add_row("属性成长速度", "carac", "默认 2；3~5 更快")
        add_row("疲劳影响", "fresh", "默认 0；越小越不累")
        add_row("比赛难度", "diff", "默认 1.05；0.9 = 简单")
        add_row("当前经验 XP", "xp", "可直接改经验值")

        pk = tk.Frame(self, bg=BG, padx=12, pady=4)
        pk.pack(fill="x")
        tk.Label(pk, text="预设：", fg=TEXT, bg=BG, font=("Microsoft YaHei", 10)).pack(side="left")
        for label in PRESETS:
            tk.Button(pk, text=label, command=lambda l=label: self.apply_preset(l), bg="#c9e6b8",
                      fg=TEXT, relief="flat", font=("Microsoft YaHei", 9)).pack(side="left", padx=3)

        btns = tk.Frame(self, bg=BG, padx=12, pady=8)
        btns.pack(fill="x")
        tk.Button(btns, text="应用并保存", command=self.apply_custom, bg=GREEN, fg="white",
                  relief="flat", font=("Microsoft YaHei", 11, "bold"), padx=14, pady=4).pack(side="left")
        tk.Button(btns, text="恢复原版数值", command=self.restore_original, bg="#f7d9a8", fg=TEXT,
                  relief="flat", font=("Microsoft YaHei", 10)).pack(side="left", padx=8)

        self.log = tk.Text(self, height=8, bg="#f7fbff", fg=TEXT, font=("Consolas", 9))
        self.log.pack(fill="both", expand=True, padx=12, pady=(4, 10))
        self.say("修改只影响个人模式（ProCyclist 存档），会自动备份；写存档前请退出游戏。")

    def log_line(self, text: str) -> None:
        self.log.insert("end", text + "\n")
        self.log.see("end")

    say = log_line

    def reload(self) -> None:
        if not self.path:
            self.say("找不到个人模式存档")
            return
        self.path_lbl.config(text=self.path.name)
        try:
            self.t = Tuning(self.path)
        except Exception as e:
            self.say(f"读取失败：{e}")
            return
        v = self.t.values()
        for k in ("progress", "carac", "fresh", "diff", "xp"):
            self.vars[k].set(str(v[k]))
        self.say(f"当前数值：成长 {v['progress']} · 属性成长 {v['carac']} · 疲劳影响 {v['fresh']} · 难度 {v['diff']} · XP {v['xp']}")

    def _backup_original(self) -> None:
        try:
            if not ORIG_FILE.exists() and self.t:
                ORIG_FILE.write_text(json.dumps(self.t.values()), encoding="utf-8")
                self.say("已记录原版数值（可随时恢复）")
        except Exception:
            pass

    def _write(self, preset: dict, xp: int | None = None) -> None:
        if not self.t:
            return
        if game_running():
            messagebox.showwarning("提示", "游戏正在运行，请先完全退出游戏再修改存档")
            return
        self._backup_original()
        try:
            self.t.apply(preset["progress"], preset["carac"], preset["fresh"], preset["diff"], xp)
            self.t.save()
            self.reload()
            self.say(f"已保存：成长 {preset['progress']} · 属性成长 {preset['carac']} · 疲劳影响 {preset['fresh']} · 难度 {preset['diff']}")
        except Exception as e:
            self.say(f"保存失败：{e}")

    def apply_preset(self, label: str) -> None:
        self._write(PRESETS[label])
        self.say(f"已应用预设「{label}」")

    def apply_custom(self) -> None:
        try:
            preset = {
                "progress": float(self.vars["progress"].get()),
                "carac": int(float(self.vars["carac"].get())),
                "fresh": int(float(self.vars["fresh"].get())),
                "diff": float(self.vars["diff"].get()),
            }
            xp = int(float(self.vars["xp"].get()))
        except Exception:
            messagebox.showerror("输入错误", "请填写数字")
            return
        self._write(preset, xp)

    def restore_original(self) -> None:
        try:
            orig = json.loads(ORIG_FILE.read_text(encoding="utf-8"))
        except Exception:
            messagebox.showinfo("提示", "还没有记录原版数值，请先应用一次任意预设")
            return
        self._write(orig, None)


if __name__ == "__main__":
    App().mainloop()
