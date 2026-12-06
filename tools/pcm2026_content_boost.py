#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PCM26 个人模式内容增强（派蒙版）

在个人模式存档里直接改「内容经济」：
- 比赛奖金倍率（STA_race.value_i_prime）
- 车队赞助预算倍率（DYN_team_sponsor.value_i_budget / value_i_budget_next）
- 赛事声望/关注度倍率（STA_race.gene_f_popularity）
- 合同报价有效期延长（DYN_procyclist_contract_offer.value_i_date_withdrawal）

全部可一键恢复原版；写存档前游戏必须退出。
"""
from __future__ import annotations

import json
import shutil
import struct
import subprocess
import sys
import tkinter as tk
from datetime import datetime, timedelta
from pathlib import Path

from pcm26_paths import (cloud_dir as _pcm_cloud_dir,
                         latest_career as _pcm_latest_career,
                         appdata_game as _pcm_appdata_game)

from pcm26_log import install_error_log

install_error_log("content_boost")
from tkinter import messagebox

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from cdb import read_cdb, write_cdb, parse_block, walk          # noqa: E402
from extract import table_columns                               # noqa: E402
from rewrite_riders import table_parts                         # noqa: E402

SAVE_DIR = _pcm_cloud_dir()
ORIG_FILE = ROOT / "build" / "content_boost_original.json"

BG = "#eaf5ff"
CARD = "#ffffff"
CARD_EDGE = "#bcd8ef"
TEXT = "#33475b"
ACCENT = "#7fb6e8"
ACCENT_DARK = "#5d97cf"
GREEN = "#6fbf8f"
PINK = "#f5a9b8"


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


def f_from_bits(v) -> float:
    return round(struct.unpack("<f", struct.pack("<I", int(v) & 0xFFFFFFFF))[0], 4)


class Booster:
    def __init__(self, path: Path):
        self.path = path
        self.data = bytearray(read_cdb(str(path)))

    def _field(self, table: str, column: str):
        root = parse_block(bytes(self.data), 0)
        tb = next(b for b in walk(root) if b.btype == 16 and b.name == table)
        cont = next(c for c in tb.children if c.btype == 18)
        f = next(x for x in cont.children if x.btype == 32 and x.name == column)
        g = next(x for x in f.children if x.btype == 34)
        rows = table_parts(self.data, table)[4]
        size = g.payload_end - g.payload_off
        elem = 4
        if rows:
            for e in (4, 2, 1):
                if size >= rows * e:
                    elem = e
                    break
        return g.payload_off, size, rows, elem

    def scale_u32(self, table: str, column: str, mult: float) -> int:
        off, size, rows, elem = self._field(table, column)
        if elem != 4:
            return 0
        n = 0
        for r in range(rows):
            cur = struct.unpack_from("<I", self.data, off + r * 4)[0]
            if cur > 1_000_000_000:      # sentinel / 无效值
                continue
            new = int(cur * mult) & 0xFFFFFFFF
            struct.pack_into("<I", self.data, off + r * 4, new)
            n += 1
        return n

    def scale_float(self, table: str, column: str, mult: float) -> int:
        off, size, rows, elem = self._field(table, column)
        if elem != 4:
            return 0
        n = 0
        for r in range(rows):
            bits = struct.unpack_from("<I", self.data, off + r * 4)[0]
            val = f_from_bits(bits)
            if val <= 0 or val > 1e6:
                continue
            struct.pack_into("<I", self.data, off + r * 4, fbits(val * mult))
            n += 1
        return n

    def extend_offer_dates(self, days: int) -> int:
        off, size, rows, elem = self._field("DYN_procyclist_contract_offer", "value_i_date_withdrawal")
        n = 0
        for r in range(rows):
            v = struct.unpack_from("<I", self.data, off + r * 4)[0]
            y, m, d = v // 10000, (v // 100) % 100, v % 100
            if not (2000 <= y <= 2100 and 1 <= m <= 12 and 1 <= d <= 31):
                continue
            try:
                new = (datetime(y, m, d) + timedelta(days=days)).strftime("%Y%m%d")
            except Exception:
                continue
            struct.pack_into("<I", self.data, off + r * 4, int(new))
            n += 1
        return n

    def snapshot(self) -> dict:
        race = table_columns(bytes(self.data), "STA_race")
        spon = table_columns(bytes(self.data), "DYN_team_sponsor")
        offers = table_columns(bytes(self.data), "DYN_procyclist_contract_offer")
        return {
            "race_prime": {c["name"]: c["values"] for c in race}.get("value_i_prime"),
            "race_pop": {c["name"]: c["values"] for c in race}.get("gene_f_popularity"),
            "sponsor_budget": {c["name"]: c["values"] for c in spon}.get("value_i_budget"),
            "sponsor_budget_next": {c["name"]: c["values"] for c in spon}.get("value_i_budget_next"),
            "offer_withdrawal": {c["name"]: c["values"] for c in offers}.get("value_i_date_withdrawal"),
        }

    def save(self) -> None:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        shutil.copy2(self.path, self.path.with_name(self.path.name + f".bak-content-{stamp}"))
        write_cdb(str(self.path), bytes(self.data))


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("PCM26 个人模式内容增强 · 派蒙版")
        self.configure(bg=BG)
        self.geometry("600x560")
        try:
            ico = ROOT / "tools" / "assets" / "paimon.ico"
            if ico.exists():
                self.iconbitmap(str(ico))
        except Exception:
            pass
        self.path = self._latest_save()
        self.vars: dict[str, tk.Variable] = {}
        self._build()

    def _latest_save(self) -> Path | None:
        files = sorted(SAVE_DIR.glob("ProCyclist_*.cdb"), key=lambda x: x.stat().st_mtime, reverse=True)
        files = [f for f in files if not any(k in f.name for k in (".bak", ".before", ".test", ".skillrevert", ".xprevert", ".tuning", ".content"))]
        return files[0] if files else None

    def _build(self) -> None:
        head = tk.Frame(self, bg=BG, padx=12, pady=10)
        head.pack(fill="x")
        tk.Label(head, text="◎ 个人模式内容增强", fg=ACCENT_DARK, bg=BG,
                 font=("Microsoft YaHei", 15, "bold")).pack(side="left")
        self.path_lbl = tk.Label(head, text="", fg=TEXT, bg=BG, font=("Microsoft YaHei", 9))
        self.path_lbl.pack(side="left", padx=10)
        if self.path:
            self.path_lbl.config(text=self.path.name)

        card = tk.Frame(self, bg=CARD, highlightbackground=CARD_EDGE, highlightthickness=2, padx=14, pady=10)
        card.pack(fill="x", padx=12, pady=6)
        tk.Label(card, text="倍率设置（1.0 = 不变）", bg=CARD, fg=ACCENT_DARK,
                 font=("Microsoft YaHei", 11, "bold")).pack(anchor="w")
        for key, label, hint, default in (
            ("prime", "比赛奖金倍率", "所有赛事冠军/名次奖金 ×N（STA_race）", "2.0"),
            ("sponsor", "赞助预算倍率", "所有车队赞助预算 ×N（DYN_team_sponsor）", "1.0"),
            ("pop", "赛事声望倍率", "所有赛事关注度 ×N（gene_f_popularity）", "1.0"),
            ("offer_days", "合同报价延长", "现有合同报价有效期 +N 天", "0"),
        ):
            row = tk.Frame(card, bg=CARD)
            row.pack(fill="x", pady=4)
            tk.Label(row, text=label, bg=CARD, fg=TEXT, font=("Microsoft YaHei", 10), width=12, anchor="w").pack(side="left")
            var = tk.StringVar(value=default)
            tk.Entry(row, textvariable=var, width=8).pack(side="left")
            tk.Label(row, text=hint, bg=CARD, fg="#6b7c93", font=("Microsoft YaHei", 8)).pack(side="left", padx=8)
            self.vars[key] = var

        btns = tk.Frame(self, bg=BG, padx=12, pady=8)
        btns.pack(fill="x")
        tk.Button(btns, text="应用并保存", command=self.apply, bg=GREEN, fg="white",
                  relief="flat", font=("Microsoft YaHei", 11, "bold"), padx=14, pady=4).pack(side="left")
        tk.Button(btns, text="恢复原版", command=self.restore, bg="#f7d9a8", fg=TEXT,
                  relief="flat", font=("Microsoft YaHei", 10)).pack(side="left", padx=8)

        self.log = tk.Text(self, height=14, bg="#f7fbff", fg=TEXT, font=("Consolas", 9))
        self.log.pack(fill="both", expand=True, padx=12, pady=(4, 10))
        self.say("说明：只改个人模式存档里的经济/内容数值，游戏直接读取，安全可逆。写存档前请退出游戏。")
        self.say("提示：奖金/赞助改完要下一场比赛/下个赞助周期生效。")

    def say(self, text: str) -> None:
        self.log.insert("end", text + "\n")
        self.log.see("end")

    def apply(self) -> None:
        if not self.path:
            self.say("找不到个人模式存档")
            return
        if game_running():
            messagebox.showwarning("提示", "游戏正在运行，请先完全退出游戏再修改存档")
            return
        try:
            prime = float(self.vars["prime"].get())
            spon = float(self.vars["sponsor"].get())
            pop = float(self.vars["pop"].get())
            days = int(float(self.vars["offer_days"].get()))
        except Exception:
            messagebox.showerror("输入错误", "请填写数字")
            return
        try:
            b = Booster(self.path)
            if not ORIG_FILE.exists():
                snap = b.snapshot()
                ORIG_FILE.write_text(json.dumps(snap), encoding="utf-8")
                self.say("已记录原版数值（可恢复）")
            n1 = b.scale_u32("STA_race", "value_i_prime", prime)
            n2 = b.scale_u32("DYN_team_sponsor", "value_i_budget", spon)
            n3 = b.scale_u32("DYN_team_sponsor", "value_i_budget_next", spon)
            n4 = b.scale_float("STA_race", "gene_f_popularity", pop)
            n5 = b.extend_offer_dates(days) if days else 0
            b.save()
            self.say(f"已保存：奖金×{prime}（{n1} 场）· 赞助×{spon}（{n2 + n3} 条）· 声望×{pop}（{n4} 场）· 报价+{days}天（{n5} 条）")
        except Exception as e:
            self.say(f"失败：{e}")

    def restore(self) -> None:
        if not self.path:
            return
        try:
            orig = json.loads(ORIG_FILE.read_text(encoding="utf-8"))
        except Exception:
            messagebox.showinfo("提示", "还没有记录原版数值，请先应用一次")
            return
        if game_running():
            messagebox.showwarning("提示", "游戏正在运行，请先退出")
            return
        try:
            b = Booster(self.path)

            def put_u32(table: str, column: str, values: list) -> None:
                off, size, rows, elem = b._field(table, column)
                for r, v in enumerate(values):
                    if r >= rows or v is None:
                        continue
                    struct.pack_into("<I", b.data, off + r * 4, int(v) & 0xFFFFFFFF)

            put_u32("STA_race", "value_i_prime", orig.get("race_prime") or [])
            put_u32("STA_race", "gene_f_popularity", orig.get("race_pop") or [])
            put_u32("DYN_team_sponsor", "value_i_budget", orig.get("sponsor_budget") or [])
            put_u32("DYN_team_sponsor", "value_i_budget_next", orig.get("sponsor_budget_next") or [])
            put_u32("DYN_procyclist_contract_offer", "value_i_date_withdrawal", orig.get("offer_withdrawal") or [])
            b.save()
            self.say("已恢复原版数值")
        except Exception as e:
            self.say(f"恢复失败：{e}")


if __name__ == "__main__":
    App().mainloop()
