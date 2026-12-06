#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PCM26 数据库表编辑器（派蒙版 · 性能优化版）

参考 Lachis Editor 的「按表网格编辑」思路，但直接使用我们自己的 CDB 引擎：
- 打开时只扫描表名（不解析内容），秒开
- 选中表时才解析该表一次，之后全部走缓存
- 渲染/筛选只访问缓存列表，不再逐单元格解析（消除卡死）
"""
from __future__ import annotations

import shutil
import struct
import subprocess
import sys
import time
import tkinter as tk
from datetime import datetime
from pathlib import Path

from pcm26_paths import (cloud_dir as _pcm_cloud_dir,
                         latest_career as _pcm_latest_career,
                         appdata_game as _pcm_appdata_game)

from pcm26_log import install_error_log

install_error_log("dbbed")
from tkinter import filedialog, messagebox, ttk

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from cdb import read_cdb, write_cdb, parse_block, walk          # noqa: E402
from extract import table_columns                               # noqa: E402
from rewrite_riders import fbits, rebuild_string_column         # noqa: E402

SAVE_DIR = _pcm_cloud_dir()

BG = "#eaf5ff"
CARD = "#ffffff"
CARD_EDGE = "#bcd8ef"
TEXT = "#33475b"
ACCENT = "#7fb6e8"
ACCENT_DARK = "#5d97cf"
GREEN = "#6fbf8f"

PAGE = 300
FILTER_COLS = 8
COL_PAGE = 18   # 每屏显示列数（可翻列组）


def game_running() -> bool:
    try:
        out = subprocess.check_output(
            ["powershell", "-NoProfile", "-Command",
             "(Get-Process PCM-Win64-Shipping -ErrorAction SilentlyContinue | Measure-Object).Count"],
            timeout=10, stderr=subprocess.DEVNULL, creationflags=0x08000000).decode().strip()
        return out not in ("0", "")
    except Exception:
        return False


def f_from_bits(v) -> float:
    try:
        return round(struct.unpack("<f", struct.pack("<I", int(v) & 0xFFFFFFFF))[0], 3)
    except Exception:
        return 0.0


def is_float_col(name: str) -> bool:
    n = name.lower()
    return ("_f_" in n) or n.startswith("value_f_") or n.startswith("gene_f_") \
        or n.startswith("charac_f_") or n.startswith("finan_f_")


class CdbWork:
    def __init__(self, path: Path):
        self.path = path
        t0 = time.time()
        self.data = bytearray(read_cdb(str(path)))
        self.names: dict[str, object] = {}
        self.cache: dict[str, dict] = {}
        self._scan()
        self.open_time = time.time() - t0

    def _scan(self) -> None:
        root = parse_block(bytes(self.data), 0)
        for b in walk(root):
            if b.btype == 16 and b.name:
                self.names[b.name] = b
        self.cache.clear()
        self._team_map = None

    def team_map(self) -> dict[int, str]:
        if getattr(self, "_team_map", None) is not None:
            return self._team_map
        out: dict[int, str] = {}
        try:
            if "DYN_team" in self.names:
                t = self.ensure("DYN_team")
                id_ci = next((i for i, c in enumerate(t["cols"]) if c["name"] == "IDteam"), None)
                nm_ci = next((i for i, c in enumerate(t["cols"]) if c["name"] == "gene_sz_name"), None)
                if id_ci is not None and nm_ci is not None:
                    for r in range(t["rows"]):
                        try:
                            tid = int(float(self.cell("DYN_team", id_ci, r)))
                            name = self.cell("DYN_team", nm_ci, r)
                            out[tid] = name
                        except Exception:
                            pass
        except Exception:
            pass
        self._team_map = out
        return out

    def col_index(self, table: str, name: str) -> int | None:
        t = self.ensure(table)
        for i, c in enumerate(t["cols"]):
            if c["name"] == name:
                return i
        return None

    def tables(self) -> list[str]:
        return sorted(self.names)

    # ---------------------------------------------------------------- table
    def ensure(self, name: str) -> dict:
        if name in self.cache:
            return self.cache[name]
        t0 = time.time()
        raw_cols = table_columns(bytes(self.data), name)
        block = self.names[name]
        nrows = max(0, len(raw_cols[0]["values"]) - 1) if raw_cols else 0
        cols = []
        for c in raw_cols:
            cn = c["name"]
            kind = c.get("kind")
            is_str = kind == "str"
            is_list = kind in ("list_int", "list_float") or str(kind).startswith("list")
            is_float = (not is_str) and (not is_list) and is_float_col(cn)
            entry = {"name": cn, "kind": kind, "str": is_str, "list": is_list,
                     "float": is_float, "values": c["values"], "payload_off": 0,
                     "size": 0, "elem": 4}
            if not is_str:
                try:
                    cont = next(x for x in block.children if x.btype == 18)
                    f = next(x for x in cont.children if x.btype == 32 and x.name == cn)
                    g = next(x for x in f.children if x.btype == 34)
                    entry["payload_off"] = g.payload_off
                    entry["size"] = g.payload_end - g.payload_off
                    if nrows:
                        if entry["size"] >= nrows * 4:
                            entry["elem"] = 4
                        elif entry["size"] >= nrows * 2:
                            entry["elem"] = 2
                        else:
                            entry["elem"] = 1
                except Exception:
                    pass
            cols.append(entry)
        t = {"name": name, "cols": cols, "rows": nrows, "load_ms": int((time.time() - t0) * 1000)}
        self.cache[name] = t
        return t

    def cell(self, table: str, ci: int, row: int) -> str:
        t = self.ensure(table)
        c = t["cols"][ci]
        if c["str"]:
            try:
                return str(c["values"][row])
            except Exception:
                return ""
        if c["list"]:
            try:
                v = c["values"][row]
            except Exception:
                return ""
            if isinstance(v, (list, tuple)):
                return ",".join(str(x) for x in v)
            return str(v)
        # 数值列：直接从 payload 读（支持 u32/u16/u8 数组）
        try:
            off = c["payload_off"] + row * c["elem"]
            if c["elem"] == 4:
                raw = struct.unpack_from("<I", self.data, off)[0]
            elif c["elem"] == 2:
                raw = struct.unpack_from("<H", self.data, off)[0]
            else:
                raw = self.data[off]
        except Exception:
            return ""
        if c["float"]:
            return f"{f_from_bits(raw):.2f}"
        return str(raw)

    def set_cell(self, table: str, ci: int, row: int, text: str, as_float: bool) -> bool:
        """返回是否改变了数据布局（字符串列会变，需要重新扫描）。"""
        t = self.ensure(table)
        c = t["cols"][ci]
        if c["str"]:
            rebuild_string_column(self.data, table, c["name"], {row: text})
            self._scan()
            return True
        if as_float or c["float"]:
            try:
                bits = fbits(float(text.split()[0]))
            except Exception:
                bits = 0
            if c["elem"] == 4:
                struct.pack_into("<I", self.data, c["payload_off"] + row * 4, bits & 0xFFFFFFFF)
            elif c["elem"] == 2:
                struct.pack_into("<H", self.data, c["payload_off"] + row * 2, bits & 0xFFFF)
            else:
                self.data[c["payload_off"] + row] = bits & 0xFF
        else:
            try:
                v = int(float(text.split()[0]))
            except Exception:
                v = 0
            v &= 0xFFFFFFFF
            if c["elem"] == 4:
                struct.pack_into("<I", self.data, c["payload_off"] + row * 4, v)
            elif c["elem"] == 2:
                struct.pack_into("<H", self.data, c["payload_off"] + row * 2, v & 0xFFFF)
            else:
                self.data[c["payload_off"] + row] = v & 0xFF
        return False

    def save(self) -> None:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        shutil.copy2(self.path, self.path.with_name(self.path.name + f".bak-editor-{stamp}"))
        write_cdb(str(self.path), bytes(self.data))


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("PCM26 数据库表编辑器 · 派蒙版")
        self.configure(bg=BG)
        self.geometry("1400x860")
        try:
            ico = ROOT / "tools" / "assets" / "paimon.ico"
            if ico.exists():
                self.iconbitmap(str(ico))
        except Exception:
            pass
        self.work: CdbWork | None = None
        self.table_name = ""
        self.page = 0
        self.col_page = 0
        self.filter_var = tk.StringVar()
        self.team_var = tk.StringVar(value="全部车队")
        self.sort_ci = None
        self.sort_desc = False
        self._build()
        self._auto_open()

    def _build(self) -> None:
        top = tk.Frame(self, bg=BG, padx=10, pady=8)
        top.pack(fill="x")
        tk.Label(top, text="◎ 派蒙数据库表编辑器", fg=ACCENT_DARK, bg=BG,
                 font=("Microsoft YaHei", 15, "bold")).pack(side="left")
        tk.Label(top, text="CDB：", fg=TEXT, bg=BG, font=("Microsoft YaHei", 10)).pack(side="left", padx=(14, 2))
        self.path_var = tk.StringVar()
        tk.Entry(top, textvariable=self.path_var, width=66).pack(side="left")
        tk.Button(top, text="选择", command=self.choose_cdb, bg=CARD, fg=TEXT, relief="flat",
                  font=("Microsoft YaHei", 10)).pack(side="left", padx=4)
        tk.Button(top, text="打开", command=self.do_open, bg=ACCENT, fg="white", relief="flat",
                  font=("Microsoft YaHei", 10, "bold")).pack(side="left", padx=4)
        tk.Button(top, text="保存到 CDB", command=self.do_save, bg=GREEN, fg="white", relief="flat",
                  font=("Microsoft YaHei", 10, "bold")).pack(side="left", padx=4)

        main = tk.Frame(self, bg=BG, padx=10, pady=4)
        main.pack(fill="both", expand=True)
        left = tk.Frame(main, bg=BG, width=280)
        left.pack(side="left", fill="y")
        left.pack_propagate(False)
        tk.Label(left, text="表列表", fg=ACCENT_DARK, bg=BG, font=("Microsoft YaHei", 11, "bold")).pack(anchor="w")
        self.tbl_filter = tk.StringVar()
        self.tbl_filter.trace_add("write", lambda *a: self.refresh_tables())
        tk.Entry(left, textvariable=self.tbl_filter).pack(fill="x", pady=2)
        self.tbl_list = tk.Listbox(left, width=44)
        self.tbl_list.pack(fill="both", expand=True)
        self.tbl_list.bind("<<ListboxSelect>>", lambda e: self.on_table_select())

        right = tk.Frame(main, bg=CARD, highlightbackground=CARD_EDGE, highlightthickness=2)
        right.pack(side="left", fill="both", expand=True, padx=(10, 0))
        bar = tk.Frame(right, bg=CARD, padx=6, pady=6)
        bar.pack(fill="x")
        self.title_lbl = tk.Label(bar, text="（先选择 CDB 并打开）", fg=ACCENT_DARK, bg=CARD,
                                  font=("Microsoft YaHei", 12, "bold"))
        self.title_lbl.pack(side="left")
        tk.Label(bar, text="筛选：", fg=TEXT, bg=CARD, font=("Microsoft YaHei", 9)).pack(side="left", padx=(12, 2))
        self.filter_var.trace_add("write", lambda *a: self.render_rows())
        tk.Entry(bar, textvariable=self.filter_var, width=18).pack(side="left")
        self.page_lbl = tk.Label(bar, text="", fg=TEXT, bg=CARD, font=("Microsoft YaHei", 9))
        self.page_lbl.pack(side="left", padx=10)
        tk.Button(bar, text="上一页", command=lambda: self.flip(-1), bg=CARD, fg=TEXT, relief="flat").pack(side="left")
        tk.Button(bar, text="下一页", command=lambda: self.flip(1), bg=CARD, fg=TEXT, relief="flat").pack(side="left", padx=4)
        tk.Button(bar, text="◀ 列", command=lambda: self.flip_col(-1), bg=CARD, fg=TEXT, relief="flat").pack(side="left", padx=(12, 0))
        self.col_lbl = tk.Label(bar, text="列 --", fg=TEXT, bg=CARD, font=("Microsoft YaHei", 9))
        self.col_lbl.pack(side="left", padx=4)
        tk.Button(bar, text="列 ▶", command=lambda: self.flip_col(1), bg=CARD, fg=TEXT, relief="flat").pack(side="left")
        tk.Label(bar, text="车队：", fg=TEXT, bg=CARD, font=("Microsoft YaHei", 9)).pack(side="left", padx=(14, 2))
        self.team_box = ttk.Combobox(bar, textvariable=self.team_var, width=22, state="readonly")
        self.team_box.pack(side="left")
        self.team_box.bind("<<ComboboxSelected>>", lambda e: self.on_team_filter())
        tk.Button(bar, text="车队统计", command=self.team_stats, bg="#c9b3f0", fg=TEXT, relief="flat",
                  font=("Microsoft YaHei", 9, "bold")).pack(side="right", padx=(8, 0))
        tk.Button(bar, text="批量修改", command=self.batch_edit, bg="#e8c2a8", fg=TEXT, relief="flat",
                  font=("Microsoft YaHei", 9, "bold")).pack(side="right", padx=(8, 0))

        frame = tk.Frame(right, bg=CARD)
        frame.pack(fill="both", expand=True, padx=6, pady=(0, 6))
        self.tree = ttk.Treeview(frame, show="headings", selectmode="browse")
        ys = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        xs = ttk.Scrollbar(frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=ys.set, xscrollcommand=xs.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        ys.grid(row=0, column=1, sticky="ns")
        xs.grid(row=1, column=0, sticky="ew")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        self.tree.bind("<Double-1>", self.on_double_click)

        self.log = tk.Text(self, height=4, bg="#f7fbff", fg=TEXT, font=("Consolas", 9))
        self.log.pack(fill="x", padx=10, pady=(0, 8))
        self.say("选择 CDB → 打开 → 左侧选表 → 双击单元格编辑 → 保存到 CDB（自动备份）")

    # ---------------------------------------------------------------- actions
    def _auto_open(self) -> None:
        try:
            files = sorted(SAVE_DIR.glob("*.cdb"), key=lambda x: x.stat().st_mtime, reverse=True)
            files = [f for f in files if not any(k in f.name for k in (".bak", ".before", ".test", ".skillrevert", ".xprevert"))]
            if files:
                self.path_var.set(str(files[0]))
                self.do_open()
        except Exception:
            pass

    def choose_cdb(self) -> None:
        p = filedialog.askopenfilename(title="选择 CDB 文件", initialdir=str(SAVE_DIR),
                                       filetypes=[("CDB", "*.cdb"), ("所有文件", "*.*")])
        if p:
            self.path_var.set(p)

    def do_open(self) -> None:
        p = Path(self.path_var.get().strip())
        if not p.exists():
            messagebox.showwarning("提示", "请先选择存在的 .cdb 文件")
            return
        self.say("正在读取 CDB…")
        self.update_idletasks()
        try:
            self.work = CdbWork(p)
        except Exception as e:
            messagebox.showerror("打开失败", str(e))
            return
        self.refresh_tables()
        try:
            tm = self.work.team_map()
            items = ["全部车队"] + [f"{tid}:{nm}" for tid, nm in sorted(tm.items())]
            self.team_box["values"] = items
            self.team_var.set("全部车队")
        except Exception:
            pass
        self.say(f"已打开 {p.name}：{len(self.work.names)} 张表（{self.work.open_time:.2f} 秒）")
        try:
            names = list(self.tbl_list.get(0, "end"))
            if "DYN_cyclist" in names:
                idx = names.index("DYN_cyclist")
                self.tbl_list.selection_clear(0, "end")
                self.tbl_list.selection_set(idx)
                self.tbl_list.see(idx)
                self.on_table_select()
        except Exception:
            pass

    def refresh_tables(self) -> None:
        if not self.work:
            return
        q = self.tbl_filter.get().lower()
        self.tbl_list.delete(0, "end")
        for name in self.work.tables():
            if q and q not in name.lower():
                continue
            self.tbl_list.insert("end", name)

    def on_table_select(self) -> None:
        if not self.work:
            return
        sel = self.tbl_list.curselection()
        if not sel:
            return
        self.table_name = self.tbl_list.get(sel[0])
        self.page = 0
        self.col_page = 0
        self.filter_var.set("")
        t = self.work.ensure(self.table_name)
        self.title_lbl.config(text=f"{self.table_name}  ·  {t['rows']} 行 × {len(t['cols'])} 列  ·  载入 {t['load_ms']}ms")
        self.render_rows()

    def _row_ids(self) -> list[int]:
        if not (self.work and self.table_name):
            return []
        t = self.work.ensure(self.table_name)
        q = self.filter_var.get().strip().lower()
        team_ci = self.work.col_index(self.table_name, "fkIDteam")
        team_sel = self.team_var.get()
        team_id = None
        if team_sel and team_sel != "全部车队" and ":" in team_sel:
            try:
                team_id = int(team_sel.split(":", 1)[0])
            except Exception:
                team_id = None
        out = []
        cols = min(FILTER_COLS, len(t["cols"]))
        for r in range(t["rows"]):
            if team_id is not None and team_ci is not None:
                try:
                    if int(float(self.work.cell(self.table_name, team_ci, r))) != team_id:
                        continue
                except Exception:
                    continue
            if q:
                hit = False
                for ci in range(cols):
                    if q in self.work.cell(self.table_name, ci, r).lower():
                        hit = True
                        break
                if not hit:
                    continue
            out.append(r)
        if self.sort_ci is not None:
            out.sort(key=self._sort_key, reverse=self.sort_desc)
        return out

    def _sort_key(self, r: int):
        try:
            v = self.work.cell(self.table_name, self.sort_ci, r)
        except Exception:
            return (1, 0.0)
        try:
            return (0, float(v.replace(",", "").split()[0]))
        except Exception:
            return (1, v.lower())

    def sort_by(self, ci: int) -> None:
        if self.sort_ci == ci:
            if self.sort_desc:
                self.sort_ci = None
                self.sort_desc = False
            else:
                self.sort_desc = True
        else:
            self.sort_ci = ci
            self.sort_desc = False
        self.page = 0
        self.render_rows()

    def team_stats(self) -> None:
        """按车队分组统计（人数/平均/最小/最大）。"""
        if not (self.work and self.table_name):
            return
        t = self.work.ensure(self.table_name)
        team_ci = self.work.col_index(self.table_name, "fkIDteam")
        if team_ci is None:
            messagebox.showinfo("提示", "当前表没有 fkIDteam 列，无法按车队统计")
            return
        numeric_cols = [c["name"] for c in t["cols"] if not c["str"] and not c["list"]]
        if not numeric_cols:
            messagebox.showinfo("提示", "当前表没有数值列")
            return
        team_map = self.work.team_map()

        win = tk.Toplevel(self)
        win.title("车队统计")
        win.configure(bg=CARD)
        win.geometry("760x620")
        tk.Label(win, text=f"按车队统计 · {self.table_name}", bg=CARD, fg=ACCENT_DARK,
                 font=("Microsoft YaHei", 12, "bold")).pack(anchor="w", padx=10, pady=(8, 2))
        row = tk.Frame(win, bg=CARD)
        row.pack(fill="x", padx=10)
        tk.Label(row, text="统计列：", bg=CARD, fg=TEXT, font=("Microsoft YaHei", 9)).pack(side="left")
        var_col = tk.StringVar(value="value_f_current_ability" if "value_f_current_ability" in numeric_cols else numeric_cols[0])
        cb = ttk.Combobox(row, textvariable=var_col, values=numeric_cols, state="readonly", width=34)
        cb.pack(side="left", padx=4)
        var_sort = tk.BooleanVar(value=True)
        tk.Checkbutton(row, text="按平均排序", variable=var_sort, bg=CARD, fg=TEXT).pack(side="left", padx=8)

        frame = tk.Frame(win, bg=CARD)
        frame.pack(fill="both", expand=True, padx=10, pady=8)
        cols = ("team", "n", "avg", "min", "max")
        tree = ttk.Treeview(frame, columns=cols, show="headings")
        for c, txt, w in (("team", "车队", 250), ("n", "人数", 60), ("avg", "平均", 90),
                          ("min", "最小", 80), ("max", "最大", 80)):
            tree.heading(c, text=txt)
            tree.column(c, width=w, anchor="center" if c != "team" else "w")
        ys = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=ys.set)
        tree.pack(side="left", fill="both", expand=True)
        ys.pack(side="left", fill="y")

        def compute(*_a) -> None:
            ci = self.work.col_index(self.table_name, var_col.get())
            if ci is None:
                return
            agg: dict[int, list[float]] = {}
            nrows = t["rows"]
            for r in range(nrows):
                try:
                    tid = int(float(self.work.cell(self.table_name, team_ci, r)))
                except Exception:
                    continue
                try:
                    v = float(self.work.cell(self.table_name, ci, r).split()[0])
                except Exception:
                    continue
                agg.setdefault(tid, []).append(v)
            data = []
            for tid, vals in agg.items():
                if not vals:
                    continue
                data.append((team_map.get(tid, str(tid)), len(vals), sum(vals) / len(vals),
                             min(vals), max(vals)))
            if var_sort.get():
                data.sort(key=lambda x: -x[2])
            else:
                data.sort(key=lambda x: x[0])
            tree.delete(*tree.get_children())
            for d in data:
                tree.insert("", "end", values=(d[0], d[1], f"{d[2]:.2f}", f"{d[3]:.0f}", f"{d[4]:.0f}"))
            info_lbl.config(text=f"共 {len(data)} 支车队 · 车手 {nrows} 人 · 统计列 {var_col.get()}")

        info_lbl = tk.Label(win, text="", bg=CARD, fg="#6b7c93", font=("Microsoft YaHei", 9))
        info_lbl.pack(anchor="w", padx=10, pady=(0, 8))
        cb.bind("<<ComboboxSelected>>", compute)
        var_sort.trace_add("write", lambda *a: compute())
        compute()

    def batch_edit(self) -> None:
        """批量修改：针对当前筛选出的行（例如某支车队）做统一/缩放修改。"""
        if not (self.work and self.table_name):
            return
        t = self.work.ensure(self.table_name)
        numeric_cols = [(i, c["name"]) for i, c in enumerate(t["cols"]) if not c["str"]]
        if not numeric_cols:
            messagebox.showinfo("提示", "当前表没有可批量修改的数值列")
            return
        win = tk.Toplevel(self)
        win.title("批量修改")
        win.configure(bg=CARD)
        tk.Label(win, text="作用于当前筛选出的所有行", bg=CARD, fg=TEXT,
                 font=("Microsoft YaHei", 10)).pack(padx=10, pady=4)
        var_col = tk.StringVar(value=numeric_cols[0][1])
        ttk.Combobox(win, textvariable=var_col, values=[n for _, n in numeric_cols],
                     state="readonly", width=30).pack(padx=10, pady=4)
        var_op = tk.StringVar(value="乘以")
        ttk.Combobox(win, textvariable=var_op, values=["设为", "乘以", "加上"], state="readonly", width=10).pack(padx=10, pady=4)
        var_val = tk.StringVar(value="1.0")
        tk.Entry(win, textvariable=var_val, width=20).pack(padx=10, pady=4)
        tk.Label(win, text="示例：选车队→筛选→列=charac_i_plain，乘以 1.2，把该队属性统一放大 20%",
                 bg=CARD, fg="#6b7c93", font=("Microsoft YaHei", 9), wraplength=360).pack(padx=10)

        def apply_batch() -> None:
            col_name = var_col.get()
            ci = self.work.col_index(self.table_name, col_name)
            if ci is None:
                return
            try:
                num = float(var_val.get())
            except Exception:
                messagebox.showerror("错误", "请输入数字")
                return
            rows = self._row_ids()
            c = t["cols"][ci]
            is_float_col = c["float"]
            changed = 0
            for r in rows:
                try:
                    cur = float(self.work.cell(self.table_name, ci, r).split()[0])
                except Exception:
                    cur = 0.0
                if var_op.get() == "设为":
                    new = num
                elif var_op.get() == "乘以":
                    new = cur * num
                else:
                    new = cur + num
                if is_float_col:
                    new = max(-1e6, min(1e6, new))
                else:
                    new = int(round(new))
                try:
                    self.work.set_cell(self.table_name, ci, r, str(new), is_float_col)
                    changed += 1
                except Exception:
                    pass
            win.destroy()
            self.render_rows()
            self.say(f"批量修改完成：{col_name} × {var_op.get()} {num}，共 {changed} 行")

        tk.Button(win, text="执行", command=apply_batch, bg=GREEN, fg="white", relief="flat").pack(pady=8)

    def on_team_filter(self) -> None:
        self.page = 0
        self.render_rows()

    def render_rows(self) -> None:
        if not (self.work and self.table_name):
            return
        t0 = time.time()
        t = self.work.ensure(self.table_name)
        rows = self._row_ids()
        start = self.page * PAGE
        chunk = rows[start:start + PAGE]
        all_cols = t["cols"]
        ncol = len(all_cols)
        col_groups = max(1, (ncol + COL_PAGE - 1) // COL_PAGE)
        ci0 = self.col_page * COL_PAGE
        ci1 = min(ncol, ci0 + COL_PAGE)
        shown = list(range(ci0, ci1))
        team_ci = self.work.col_index(self.table_name, "fkIDteam")
        team_map = self.work.team_map() if team_ci is not None else {}
        names = ["行"] + (["车队"] if team_ci is not None else []) + [all_cols[ci]["name"] for ci in shown]
        self.tree.delete(*self.tree.get_children())
        self.tree["columns"] = names
        self.tree.heading("行", text="行")
        self.tree.column("行", width=56, minwidth=40, stretch=False, anchor="center")
        if team_ci is not None:
            self.tree.heading("车队", text="车队")
            self.tree.column("车队", width=170, minwidth=120, stretch=False, anchor="w")
        for ci in shown:
            nm = all_cols[ci]["name"]
            arrow = ""
            if self.sort_ci == ci:
                arrow = " ▼" if self.sort_desc else " ▲"
            self.tree.heading(nm, text=nm + arrow, command=lambda c=ci: self.sort_by(c))
            self.tree.column(nm, width=150, minwidth=80, stretch=False, anchor="w")
        for r in chunk:
            vals = [str(r)]
            if team_ci is not None:
                try:
                    tid = int(float(self.work.cell(self.table_name, team_ci, r)))
                except Exception:
                    tid = 0
                vals.append(team_map.get(tid, str(tid)))
            vals += [self.work.cell(self.table_name, ci, r) for ci in shown]
            self.tree.insert("", "end", iid=str(r), values=vals)
        total_pages = max(1, (len(rows) + PAGE - 1) // PAGE)
        self.page_lbl.config(text=f"第 {self.page + 1}/{total_pages} 页 · 共 {len(rows)} 行 · 渲染 {int((time.time() - t0) * 1000)}ms")
        self.col_lbl.config(text=f"列 {ci0 + 1}-{ci1}/{ncol}（第 {self.col_page + 1}/{col_groups} 组）")

    def flip_col(self, d: int) -> None:
        if not (self.work and self.table_name):
            return
        t = self.work.ensure(self.table_name)
        groups = max(1, (len(t["cols"]) + COL_PAGE - 1) // COL_PAGE)
        self.col_page = max(0, min(groups - 1, self.col_page + d))
        self.render_rows()

    def flip(self, d: int) -> None:
        if not (self.work and self.table_name):
            return
        total = max(1, (len(self._row_ids()) + PAGE - 1) // PAGE)
        self.page = max(0, min(total - 1, self.page + d))
        self.render_rows()

    def on_double_click(self, e) -> None:
        if not (self.work and self.table_name):
            return
        iid = self.tree.identify_row(e.y)
        col = self.tree.identify_column(e.x)
        if not iid or not col:
            return
        ci = int(col[1:]) - 1
        t = self.work.ensure(self.table_name)
        if ci >= len(t["cols"]):
            return
        c = t["cols"][ci]
        row = int(iid)
        cur = self.work.cell(self.table_name, ci, row)
        kind = "字符串" if c["str"] else ("浮点" if c["float"] else "整数")

        win = tk.Toplevel(self)
        win.title("编辑单元格")
        win.configure(bg=CARD)
        tk.Label(win, text=f"行 {row} · {c['name']}（{kind}）", bg=CARD, fg=TEXT,
                 font=("Microsoft YaHei", 10)).pack(padx=10, pady=6)
        var = tk.StringVar(value=cur)
        tk.Entry(win, textvariable=var, width=60).pack(padx=10)
        as_float = tk.IntVar(value=1 if c["float"] else 0)
        if not c["str"]:
            tk.Checkbutton(win, text="按浮点写入", variable=as_float, bg=CARD, fg=TEXT).pack(anchor="w", padx=10)

        def ok() -> None:
            try:
                relayout = self.work.set_cell(self.table_name, ci, row, var.get().strip(), bool(as_float.get()))
            except Exception as ex:
                messagebox.showerror("写入失败", str(ex))
                return
            win.destroy()
            if relayout:
                self.on_table_select()
            else:
                self.render_rows()

        tk.Button(win, text="确定", command=ok, bg=GREEN, fg="white", relief="flat").pack(pady=8)

    def do_save(self) -> None:
        if not self.work:
            return
        if game_running():
            messagebox.showwarning("提示", "游戏正在运行，请先完全退出再保存 CDB")
            return
        if not messagebox.askyesno("确认", f"写回 {self.work.path.name}？（自动备份）"):
            return
        try:
            self.work.save()
        except Exception as e:
            messagebox.showerror("保存失败", str(e))
            return
        self.say(f"已保存 {self.work.path.name}")

    def say(self, text: str) -> None:
        self.log.insert("end", text + "\n")
        self.log.see("end")


if __name__ == "__main__":
    App().mainloop()
