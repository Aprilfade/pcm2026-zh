#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PCM26 数据库编辑器（派蒙版）

功能：
- 打开/编辑个人模式(ProCyclist_*.cdb)与经理模式(Career_*.cdb)存档
- 车手列表：搜索、按车队筛选
- 编辑：姓名、出生日期、车队、14 项属性、14 项上限、潜力、能力
- 合同：月薪、开始/结束年份
- 批量工具：全部属性/上限、潜力、年龄、合同续约、统一工资
- Excel 导入/导出
- 自动备份

要求：写存档时游戏必须完全退出。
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

install_error_log("rider_editor")
from tkinter import filedialog, messagebox, ttk

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from cdb import read_cdb, write_cdb, parse_block, walk          # noqa: E402
from extract import table_columns                               # noqa: E402
from rewrite_riders import (                                    # noqa: E402
    fbits, table_parts, set_int, read_ints, read_strings, rebuild_string_column,
)

SAVE_DIR = _pcm_cloud_dir()
EXPORT_XLSX = ROOT / "build" / "PCM26_车手导出.xlsx"

ATTRS = ["plain", "mountain", "medium_mountain", "downhilling", "cobble",
         "timetrial", "prologue", "sprint", "acceleration", "endurance",
         "resistance", "recuperation", "hill", "baroudeur"]
ATTR_CN = {"plain": "平路", "mountain": "山地", "medium_mountain": "中丘", "downhilling": "下坡",
           "cobble": "石板", "timetrial": "计时", "prologue": "序幕", "sprint": "冲刺",
           "acceleration": "加速", "endurance": "耐力", "resistance": "抗性",
           "recuperation": "恢复", "hill": "丘陵", "baroudeur": "突围"}

BG = "#eaf5ff"
CARD = "#ffffff"
CARD_EDGE = "#bcd8ef"
TEXT = "#33475b"
ACCENT = "#7fb6e8"
ACCENT_DARK = "#5d97cf"
GREEN = "#6fbf8f"
GREEN_DARK = "#4f9e72"
PINK = "#f5a9b8"
WARN = "#d96a4a"


def game_running() -> bool:
    try:
        out = subprocess.check_output(
            ["powershell", "-NoProfile", "-Command",
             "(Get-Process PCM-Win64-Shipping -ErrorAction SilentlyContinue | Measure-Object).Count"],
            timeout=10, stderr=subprocess.DEVNULL, creationflags=0x08000000).decode().strip()
        return out not in ("0", "")
    except Exception:
        return False


def f_from_bits(v: int) -> float:
    try:
        return round(struct.unpack("<f", struct.pack("<I", int(v) & 0xFFFFFFFF))[0], 2)
    except Exception:
        return 0.0


class DBModel:
    """加载存档并维护行索引。"""

    def __init__(self, path: Path):
        self.path = path
        self.data = bytearray(read_cdb(str(path)))
        cfg = self.cols("GAM_config")
        self.year = int(cfg["gene_i_date"][0]) // 10000
        self.team_names = {}
        team_tab = self.cols("DYN_team")
        for i, tid in enumerate(team_tab["IDteam"]):
            nm = team_tab["gene_sz_name"][i] if i < len(team_tab.get("gene_sz_name", [])) else ""
            self.team_names[int(tid)] = nm or f"队 {tid}"
        self.riders = self._load_riders()
        self.contracts = self._load_contracts()

    def cols(self, table: str) -> dict:
        return {c["name"]: c["values"] for c in table_columns(bytes(self.data), table)}

    def _meta(self, table: str):
        return table_parts(bytes(self.data), table)

    def col_bytes(self, table: str, column: str) -> tuple[int, int, int]:
        """返回 (payload_off, payload_size, rows)。"""
        root, t, cont, fields, rows, meta17 = self._meta(table)
        f = fields[column]
        g = next(x for x in f.children if x.btype == 34)
        return g.payload_off, g.payload_end - g.payload_off, rows

    def read_attr(self, row: int, column: str) -> int:
        """读取属性：自动识别 u32 / 1字节 / 2字节 数组。"""
        poff, size, rows = self.col_bytes("DYN_cyclist", column)
        if size >= rows * 4:
            return struct.unpack_from("<I", self.data, poff + row * 4)[0]
        if size >= rows * 2:
            return struct.unpack_from("<H", self.data, poff + row * 2)[0]
        return int(self.data[poff + row])

    def write_attr(self, row: int, column: str, value: int) -> None:
        poff, size, rows = self.col_bytes("DYN_cyclist", column)
        v = int(value) & 0xFFFFFFFF
        if size >= rows * 4:
            struct.pack_into("<I", self.data, poff + row * 4, v)
        elif size >= rows * 2:
            struct.pack_into("<H", self.data, poff + row * 2, v & 0xFFFF)
        else:
            self.data[poff + row] = v & 0xFF

    def _load_riders(self) -> list:
        c = self.cols("DYN_cyclist")
        n = len(c["IDcyclist"]) - 1
        out = []
        for i in range(n):
            attrs = [self.read_attr(i, f"charac_i_{a}") if f"charac_i_{a}" in c else 0 for a in ATTRS]
            limits = [self.read_attr(i, f"limit_i_{a}") if f"limit_i_{a}" in c else 99 for a in ATTRS]
            out.append({
                "row": i,
                "id": int(c["IDcyclist"][i]),
                "first": c["gene_sz_firstname"][i] if "gene_sz_firstname" in c else "",
                "last": c["gene_sz_lastname"][i] if "gene_sz_lastname" in c else "",
                "team": int(c["fkIDteam"][i]) if "fkIDteam" in c else 0,
                "birth": int(c["gene_i_birthdate"][i]) if "gene_i_birthdate" in c else 0,
                "potential": f_from_bits(c["value_f_potentiel"][i]) if "value_f_potentiel" in c else 0.0,
                "ability": f_from_bits(c["value_f_current_ability"][i]) if "value_f_current_ability" in c else 0.0,
                "attrs": attrs,
                "limits": limits,
            })
        return out

    def _load_contracts(self) -> dict:
        c = self.cols("DYN_contract_cyclist")
        out = {}
        for i, cid in enumerate(c["fkIDcyclist"]):
            try:
                cid = int(cid)
            except Exception:
                continue
            active = int(c.get("gene_b_active_contract", [1] * (i + 1))[i] or 0) if "gene_b_active_contract" in c else 1
            if cid in out and not active:
                continue
            out[cid] = {
                "row": i,
                "team": int(c["fkIDteam"][i]) if "fkIDteam" in c else 0,
                "wage": int(c["finan_i_period_wage"][i]) if "finan_i_period_wage" in c else 0,
                "year_begin": int(c["iYearBegin"][i]) if "iYearBegin" in c else 0,
                "year_end": int(c["iYearEnd"][i]) if "iYearEnd" in c else 0,
            }
        return out

    def age(self, birth: int) -> int:
        if not birth:
            return 0
        return self.year - birth // 10000


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("PCM26 数据库编辑器 · 派蒙版")
        self.configure(bg=BG)
        self.geometry("1280x780")
        try:
            ico = ROOT / "tools" / "assets" / "paimon.ico"
            if ico.exists():
                self.iconbitmap(str(ico))
        except Exception:
            pass
        self.model: DBModel | None = None
        self.filtered: list = []
        self.cur: dict | None = None
        self.attr_vars: list[tk.IntVar] = []
        self.limit_vars: list[tk.IntVar] = []
        self.entries: dict[str, tk.Variable] = {}
        self._build_ui()
        self.refresh_saves()
        self.say("派蒙数据库编辑器：先选择存档，点「打开」")
        self._auto_open()

    # ---------------------------------------------------------------- UI
    def _build_ui(self) -> None:
        top = tk.Frame(self, bg=BG, padx=10, pady=8)
        top.pack(fill="x")
        tk.Label(top, text="◎ 派蒙数据库编辑器", fg=ACCENT_DARK, bg=BG,
                 font=("Microsoft YaHei", 15, "bold")).pack(side="left")
        tk.Label(top, text="存档：", fg=TEXT, bg=BG, font=("Microsoft YaHei", 10)).pack(side="left", padx=(18, 2))
        self.save_var = tk.StringVar()
        self.save_box = ttk.Combobox(top, textvariable=self.save_var, width=42, state="readonly")
        self.save_box.pack(side="left")
        tk.Button(top, text="刷新", command=self.refresh_saves, bg=CARD, fg=TEXT, relief="flat",
                  font=("Microsoft YaHei", 10)).pack(side="left", padx=6)
        tk.Button(top, text="打开", command=self.open_selected, bg=ACCENT, fg="white", relief="flat",
                  font=("Microsoft YaHei", 10, "bold")).pack(side="left")
        tk.Button(top, text="备份", command=self.backup_save, bg="#f7d9a8", fg=TEXT, relief="flat",
                  font=("Microsoft YaHei", 10)).pack(side="left", padx=6)

        main = tk.Frame(self, bg=BG, padx=10, pady=4)
        main.pack(fill="both", expand=True)

        # 左侧列表
        left = tk.Frame(main, bg=BG)
        left.pack(side="left", fill="both", expand=False)
        sr = tk.Frame(left, bg=BG)
        sr.pack(fill="x")
        tk.Label(sr, text="搜索：", fg=TEXT, bg=BG, font=("Microsoft YaHei", 10)).pack(side="left")
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *a: self.apply_filter())
        tk.Entry(sr, textvariable=self.search_var, width=22).pack(side="left")
        self.team_filter = tk.StringVar(value="全部车队")
        self.team_box = ttk.Combobox(sr, textvariable=self.team_filter, width=18, state="readonly")
        self.team_box.pack(side="left", padx=4)
        self.team_box.bind("<<ComboboxSelected>>", lambda e: self.apply_filter())

        cols = ("name", "team", "age", "ability", "potential")
        self.tree = ttk.Treeview(left, columns=cols, show="headings", height=28, selectmode="browse")
        for c, t, w in (("name", "车手", 130), ("team", "车队", 120), ("age", "年龄", 44),
                        ("ability", "能力", 50), ("potential", "潜力", 50)):
            self.tree.heading(c, text=t)
            self.tree.column(c, width=w, anchor="center")
        self.tree.pack(side="left", fill="y")
        sb = ttk.Scrollbar(left, orient="vertical", command=self.tree.yview)
        sb.pack(side="left", fill="y")
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.bind("<<TreeviewSelect>>", lambda e: self.on_select())

        # 右侧编辑
        right = tk.Frame(main, bg=CARD, highlightbackground=CARD_EDGE, highlightthickness=2, padx=12, pady=8)
        right.pack(side="left", fill="both", expand=True, padx=(10, 0))
        tk.Label(right, text="车手编辑", fg=ACCENT_DARK, bg=CARD,
                 font=("Microsoft YaHei", 12, "bold")).grid(row=0, column=0, columnspan=6, sticky="w")

        def add_entry(row, col, label, key, width=12):
            tk.Label(right, text=label, fg=TEXT, bg=CARD, font=("Microsoft YaHei", 9)).grid(
                row=row, column=col, sticky="e", padx=2, pady=2)
            var = tk.StringVar()
            e = tk.Entry(right, textvariable=var, width=width)
            e.grid(row=row, column=col + 1, sticky="w", padx=2, pady=2)
            self.entries[key] = var
            return e

        add_entry(1, 0, "名", "first")
        add_entry(1, 2, "姓", "last")
        add_entry(1, 4, "出生日期", "birth")
        add_entry(2, 0, "车队", "team")
        add_entry(2, 2, "潜力", "potential")
        add_entry(2, 4, "当前能力", "ability")
        add_entry(3, 0, "月薪", "wage")
        add_entry(3, 2, "合同开始年", "year_begin")
        add_entry(3, 4, "合同结束年", "year_end")
        self.rider_id_lbl = tk.Label(right, text="", fg="#6b7c93", bg=CARD, font=("Microsoft YaHei", 9))
        self.rider_id_lbl.grid(row=1, column=6, rowspan=3, sticky="nw", padx=6)

        grid = tk.Frame(right, bg=CARD)
        grid.grid(row=4, column=0, columnspan=7, sticky="w", pady=(8, 2))
        tk.Label(grid, text="属性 / 上限", fg=ACCENT_DARK, bg=CARD,
                 font=("Microsoft YaHei", 10, "bold")).grid(row=0, column=0, columnspan=4, sticky="w")
        for i, a in enumerate(ATTRS):
            r, c = i // 2 + 1, (i % 2) * 2
            tk.Label(grid, text=ATTR_CN.get(a, a), fg=TEXT, bg=CARD, font=("Microsoft YaHei", 9)).grid(
                row=r, column=c, sticky="e", padx=2)
            av = tk.IntVar()
            lv = tk.IntVar()
            tk.Spinbox(grid, from_=1, to=99, textvariable=av, width=5).grid(row=r, column=c + 1, padx=(2, 6))
            tk.Spinbox(grid, from_=1, to=99, textvariable=lv, width=5).grid(row=r, column=c + 2, padx=2)
            self.attr_vars.append(av)
            self.limit_vars.append(lv)

        btns = tk.Frame(right, bg=CARD)
        btns.grid(row=5, column=0, columnspan=7, sticky="w", pady=(6, 2))
        for text, cmd, color in (
            ("保存车手", self.save_rider, GREEN),
            ("全部属性90/上限99", self.batch_all_90, ACCENT),
            ("潜力统一 6.0", self.batch_potential, "#c9b3f0"),
            ("年龄改为 15", self.batch_age15, "#f7d9a8"),
            ("合同续约 +5 年", self.batch_contract, "#f5a9b8"),
            ("Excel 导出", self.export_excel, "#a8d8c0"),
            ("Excel 导入", self.import_excel, "#a8c8e8"),
        ):
            tk.Button(btns, text=text, command=cmd, bg=color, fg=TEXT, relief="flat",
                      font=("Microsoft YaHei", 9, "bold"), padx=8, pady=3).pack(side="left", padx=3)

        tk.Label(right, text="说明：编辑后点「保存车手」；批量工具作用于当前筛选出的车手。写存档前游戏必须已退出。",
                 fg="#6b7c93", bg=CARD, font=("Microsoft YaHei", 9), wraplength=760, justify="left").grid(
            row=6, column=0, columnspan=7, sticky="w", pady=(4, 0))

        self.log = tk.Text(self, height=5, bg="#f7fbff", fg=TEXT, font=("Consolas", 9))
        self.log.pack(fill="x", padx=10, pady=(0, 8))

    # ---------------------------------------------------------------- 存档
    def refresh_saves(self) -> None:
        items = []
        try:
            for p in sorted(SAVE_DIR.glob("*.cdb")):
                if any(x in p.name for x in (".bak", ".before", ".test", ".skillrevert", ".xprevert")):
                    continue
                items.append(p.name)
        except Exception:
            pass
        self.save_box["values"] = items
        if items and not self.save_var.get():
            self.save_var.set(items[0])

    def _auto_open(self) -> None:
        try:
            files = sorted(SAVE_DIR.glob("*.cdb"), key=lambda p: p.stat().st_mtime, reverse=True)
            files = [p for p in files if not any(x in p.name for x in (".bak", ".before", ".test", ".skillrevert", ".xprevert"))]
            if not files:
                return
            self.save_var.set(files[0].name)
            self.open_selected()
        except Exception:
            pass

    def save_path(self) -> Path | None:
        name = self.save_var.get()
        if not name:
            return None
        return SAVE_DIR / name

    def open_selected(self) -> None:
        p = self.save_path()
        if not p or not p.exists():
            messagebox.showwarning("提示", "请先选择存档文件")
            return
        try:
            self.model = DBModel(p)
        except Exception as e:
            messagebox.showerror("打开失败", f"{e}")
            return
        self.apply_filter()
        self.team_box["values"] = ["全部车队"] + [f"{tid}:{nm}" for tid, nm in sorted(self.model.team_names.items())]
        self.team_filter.set("全部车队")
        self.say(f"已打开 {p.name}：{len(self.model.riders)} 名车手，赛季年份 {self.model.year}")

    def backup_save(self) -> None:
        p = self.save_path()
        if not p or not p.exists() or not self.model:
            return
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        dst = p.with_name(p.name + f".bak-editor-{stamp}")
        shutil.copy2(p, dst)
        self.say(f"已备份：{dst.name}")

    # ---------------------------------------------------------------- 列表
    def apply_filter(self) -> None:
        if not self.model:
            return
        q = self.search_var.get().strip().lower()
        team_sel = self.team_filter.get()
        team_id = None
        if team_sel and team_sel != "全部车队" and ":" in team_sel:
            try:
                team_id = int(team_sel.split(":", 1)[0])
            except Exception:
                team_id = None
        rows = []
        for r in self.model.riders:
            if team_id is not None and r["team"] != team_id:
                continue
            name = f"{r['first']} {r['last']}".strip()
            if q and q not in name.lower() and q not in str(r["id"]):
                continue
            rows.append(r)
        self.filtered = rows[:800]
        self.tree.delete(*self.tree.get_children())
        for r in self.filtered:
            self.tree.insert("", "end", iid=str(r["row"]), values=(
                f"{r['first']} {r['last']}", self.model.team_names.get(r["team"], ""),
                self.model.age(r["birth"]), f"{r['ability']:.1f}", f"{r['potential']:.2f}"))
        self.say(f"筛选出 {len(rows)} 名车手（显示前 {len(self.filtered)}）")

    def on_select(self) -> None:
        sel = self.tree.selection()
        if not sel or not self.model:
            return
        row = int(sel[0])
        r = next((x for x in self.model.riders if x["row"] == row), None)
        if not r:
            return
        self.cur = r
        e = self.entries
        e["first"].set(r["first"])
        e["last"].set(r["last"])
        e["birth"].set(str(r["birth"]))
        e["team"].set(str(r["team"]))
        e["potential"].set(f"{r['potential']:.2f}")
        e["ability"].set(f"{r['ability']:.2f}")
        con = self.model.contracts.get(r["id"], {})
        e["wage"].set(str(con.get("wage", 0)))
        e["year_begin"].set(str(con.get("year_begin", 0)))
        e["year_end"].set(str(con.get("year_end", 0)))
        for i in range(14):
            self.attr_vars[i].set(r["attrs"][i])
            self.limit_vars[i].set(r["limits"][i])
        self.rider_id_lbl.config(text=f"ID {r['id']}\n行号 {r['row']}")

    # ---------------------------------------------------------------- 保存
    def _require_write(self) -> DBModel | None:
        if not self.model:
            messagebox.showwarning("提示", "请先打开存档")
            return None
        if game_running():
            messagebox.showwarning("提示", "游戏正在运行，请先完全退出游戏再写存档")
            return None
        return self.model

    def _backup_before_write(self) -> None:
        if not self.model:
            return
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        shutil.copy2(self.model.path, self.model.path.with_name(self.model.path.name + f".bak-editor-{stamp}"))

    def _commit(self) -> None:
        if not self.model:
            return
        self._backup_before_write()
        write_cdb(str(self.model.path), bytes(self.model.data))
        self.say(f"已写入 {self.model.path.name}")
        self.open_selected()

    def save_rider(self) -> None:
        m = self._require_write()
        if not m or not self.cur:
            return
        r = self.cur
        e = self.entries
        try:
            birth = int(e["birth"].get() or r["birth"])
            team = int(e["team"].get() or r["team"])
            potential = float(e["potential"].get() or r["potential"])
            ability = float(e["ability"].get() or r["ability"])
            attrs = [int(self.attr_vars[i].get()) for i in range(14)]
            limits = [int(self.limit_vars[i].get()) for i in range(14)]
            wage = int(e["wage"].get() or 0)
            yb = int(e["year_begin"].get() or 0)
            ye = int(e["year_end"].get() or 0)
        except Exception as ex:
            messagebox.showerror("输入错误", f"{ex}")
            return
        data = m.data
        row = r["row"]
        set_int(data, "DYN_cyclist", "fkIDteam", row, team)
        set_int(data, "DYN_cyclist", "gene_i_birthdate", row, birth)
        set_int(data, "DYN_cyclist", "value_f_potentiel", row, fbits(potential))
        set_int(data, "DYN_cyclist", "value_f_current_ability", row, fbits(ability))
        for i, a in enumerate(ATTRS):
            m.write_attr(row, f"charac_i_{a}", attrs[i])
            m.write_attr(row, f"limit_i_{a}", limits[i])
        # 姓名
        new_first = e["first"].get().strip()
        new_last = e["last"].get().strip()
        if new_first and new_first != r["first"]:
            rebuild_string_column(data, "DYN_cyclist", "gene_sz_firstname", {row: new_first})
        if new_last and new_last != r["last"]:
            rebuild_string_column(data, "DYN_cyclist", "gene_sz_lastname", {row: new_last})
        # 合同
        con = m.contracts.get(r["id"])
        if con:
            for col, val in (("finan_i_period_wage", wage), ("iYearBegin", yb),
                             ("iYearEnd", ye), ("fkIDteam", team)):
                try:
                    set_int(data, "DYN_contract_cyclist", col, con["row"], val)
                except Exception:
                    pass
        self._commit()

    def _batch_ids(self) -> list:
        if not self.model:
            return []
        return [r["row"] for r in self.filtered]

    def batch_all_90(self) -> None:
        m = self._require_write()
        if not m:
            return
        rows = self._batch_ids()
        for row in rows:
            for a in ATTRS:
                m.write_attr(row, f"charac_i_{a}", 90)
                m.write_attr(row, f"limit_i_{a}", 99)
        self._commit()
        self.say(f"已把 {len(rows)} 名车手属性设为 90/上限 99")

    def batch_potential(self) -> None:
        m = self._require_write()
        if not m:
            return
        rows = self._batch_ids()
        for row in rows:
            set_int(m.data, "DYN_cyclist", "value_f_potentiel", row, fbits(6.0))
        self._commit()
        self.say(f"已把 {len(rows)} 名车手潜力设为 6.0")

    def batch_age15(self) -> None:
        m = self._require_write()
        if not m:
            return
        rows = self._batch_ids()
        birth = (m.year - 15) * 10000 + 101
        for row in rows:
            set_int(m.data, "DYN_cyclist", "gene_i_birthdate", row, birth)
        self._commit()
        self.say(f"已把 {len(rows)} 名车手年龄改为 15 岁")

    def batch_contract(self) -> None:
        m = self._require_write()
        if not m:
            return
        rows = self._batch_ids()
        done = 0
        for r in m.riders:
            if r["row"] not in rows:
                continue
            con = m.contracts.get(r["id"])
            if not con:
                continue
            try:
                set_int(m.data, "DYN_contract_cyclist", "iYearEnd", con["row"], max(m.year + 5, con["year_end"] + 5))
                set_int(m.data, "DYN_contract_cyclist", "finan_i_period_wage", con["row"], max(10000, con["wage"]))
                done += 1
            except Exception:
                pass
        self._commit()
        self.say(f"已为 {done} 名车手续约（合同结束年 +5）")

    # ---------------------------------------------------------------- Excel
    def export_excel(self) -> None:
        if not self.model:
            return
        try:
            from openpyxl import Workbook
        except Exception:
            messagebox.showerror("缺少库", "请先安装 openpyxl：pip install openpyxl")
            return
        wb = Workbook()
        ws = wb.active
        ws.title = "车手"
        header = ["ID", "名", "姓", "车队ID", "车队", "出生日期", "年龄", "潜力", "能力",
                  "月薪", "合同开始", "合同结束"] + [f"{ATTR_CN[a]}" for a in ATTRS] + [f"{ATTR_CN[a]}上限" for a in ATTRS]
        ws.append(header)
        for r in self.model.riders:
            con = self.model.contracts.get(r["id"], {})
            ws.append([r["id"], r["first"], r["last"], r["team"], self.model.team_names.get(r["team"], ""),
                       r["birth"], self.model.age(r["birth"]), r["potential"], r["ability"],
                       con.get("wage", 0), con.get("year_begin", 0), con.get("year_end", 0)]
                      + r["attrs"] + r["limits"])
        wb.save(EXPORT_XLSX)
        self.say(f"已导出 {len(self.model.riders)} 名车手 -> {EXPORT_XLSX}")

    def import_excel(self) -> None:
        m = self._require_write()
        if not m:
            return
        try:
            from openpyxl import load_workbook
        except Exception:
            messagebox.showerror("缺少库", "请先安装 openpyxl")
            return
        path = filedialog.askopenfilename(title="选择 Excel", filetypes=[("Excel", "*.xlsx")])
        if not path:
            return
        try:
            wb = load_workbook(path, data_only=True)
            ws = wb.active
        except Exception as e:
            messagebox.showerror("读取失败", str(e))
            return
        id2row = {r["id"]: r["row"] for r in m.riders}
        updated = 0
        for row in ws.iter_rows(min_row=2, values_only=True):
            if not row or row[0] is None:
                continue
            try:
                rid = int(row[0])
            except Exception:
                continue
            if rid not in id2row:
                continue
            rrow = id2row[rid]
            try:
                potential = float(row[7]) if row[7] is not None else None
                ability = float(row[8]) if row[8] is not None else None
                wage = int(row[9]) if row[9] is not None else None
                yb = int(row[10]) if row[10] is not None else None
                ye = int(row[11]) if row[11] is not None else None
                attrs = [int(v) for v in row[12:26] if v is not None]
                limits = [int(v) for v in row[26:40] if v is not None]
            except Exception:
                continue
            if potential is not None:
                set_int(m.data, "DYN_cyclist", "value_f_potentiel", rrow, fbits(potential))
            if ability is not None:
                set_int(m.data, "DYN_cyclist", "value_f_current_ability", rrow, fbits(ability))
            for i, a in enumerate(ATTRS):
                if i < len(attrs):
                    m.write_attr(rrow, f"charac_i_{a}", attrs[i])
                if i < len(limits):
                    m.write_attr(rrow, f"limit_i_{a}", limits[i])
            con = m.contracts.get(rid)
            if con:
                try:
                    if wage is not None:
                        set_int(m.data, "DYN_contract_cyclist", "finan_i_period_wage", con["row"], wage)
                    if yb is not None:
                        set_int(m.data, "DYN_contract_cyclist", "iYearBegin", con["row"], yb)
                    if ye is not None:
                        set_int(m.data, "DYN_contract_cyclist", "iYearEnd", con["row"], ye)
                except Exception:
                    pass
            updated += 1
        self._commit()
        self.say(f"Excel 导入完成，更新 {updated} 名车手")

    # ---------------------------------------------------------------- 工具
    def say(self, text: str) -> None:
        self.log.insert("end", text + "\n")
        self.log.see("end")


def main() -> None:
    App().mainloop()


if __name__ == "__main__":
    main()
