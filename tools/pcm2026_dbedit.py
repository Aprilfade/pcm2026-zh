#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PCM26 数据库表编辑器（派蒙版）

参考 Lachis Editor 的「按表网格编辑」思路，但直接使用我们自己的 CDB 读写引擎
（不依赖 Exporter.exe，因此 PCM26 的 CDB 也能安全修改）。

功能：
- 打开任意 CDB（经理/个人存档；游戏数据库同样适用）
- 列出全部表，按表分页浏览
- 双击单元格编辑（自动识别 整数/浮点/字符串/数组列）
- 写回前自动备份
"""
from __future__ import annotations

import shutil
import struct
import subprocess
import sys
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from cdb import read_cdb, write_cdb, parse_block, walk          # noqa: E402
from extract import table_columns                               # noqa: E402
from rewrite_riders import fbits, rebuild_string_column         # noqa: E402

SAVE_DIR = Path(r"C:\Users\ice\AppData\Roaming\Pro Cycling Manager 2026\Cloud\76561198399095160")

BG = "#eaf5ff"
CARD = "#ffffff"
CARD_EDGE = "#bcd8ef"
TEXT = "#33475b"
ACCENT = "#7fb6e8"
ACCENT_DARK = "#5d97cf"
GREEN = "#6fbf8f"
PINK = "#f5a9b8"

PAGE = 400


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
    return ("_f_" in n) or n.startswith("value_f_") or n.startswith("gene_f_") or n.startswith("charac_f_") or n.startswith("finan_f_")


class CdbWork:
    def __init__(self, path: Path):
        self.path = path
        self.data = bytearray(read_cdb(str(path)))
        self.tables: dict[str, list[dict]] = {}
        self._scan()

    def _scan(self) -> None:
        root = parse_block(bytes(self.data), 0)
        for b in walk(root):
            if b.btype == 16 and b.name:
                try:
                    self.tables[b.name] = table_columns(bytes(self.data), b.name)
                except Exception:
                    self.tables[b.name] = []

    def rows(self, table: str) -> int:
        cols = self.tables.get(table) or []
        if not cols:
            return 0
        return max(0, len(cols[0].get("values", [])) - 1)

    def col_meta(self, table: str, column: str):
        """返回 (payload_off, payload_size, rows, kind)。"""
        root = parse_block(bytes(self.data), 0)
        tb = next(b for b in walk(root) if b.btype == 16 and b.name == table)
        cont = next(c for c in tb.children if c.btype == 18)
        f = next(x for x in cont.children if x.btype == 32 and x.name == column)
        g = next(x for x in f.children if x.btype == 34)
        rows = self.rows(table)
        return g.payload_off, g.payload_end - g.payload_off, rows, f

    def get_cell(self, table: str, column: str, row: int):
        poff, size, rows, f = self.col_meta(table, column)
        if is_float_col(column):
            if size >= rows * 4:
                return f_from_bits(struct.unpack_from("<I", self.data, poff + row * 4)[0])
        # 字符串列
        try:
            kind = next(c for c in self.tables[table] if c["name"] == column).get("kind")
        except Exception:
            kind = None
        if kind == "str":
            try:
                from rewrite_riders import read_strings
                vals = read_strings(self.data, table, column)
                return vals[row] if row < len(vals) else ""
            except Exception:
                return ""
        if size >= rows * 4:
            return struct.unpack_from("<I", self.data, poff + row * 4)[0]
        if size >= rows * 2:
            return struct.unpack_from("<H", self.data, poff + row * 2)[0]
        if size >= rows:
            return self.data[poff + row]
        return 0

    def set_cell(self, table: str, column: str, row: int, value, as_float: bool) -> None:
        poff, size, rows, f = self.col_meta(table, column)
        if as_float and size >= rows * 4:
            try:
                v = fbits(float(value))
            except Exception:
                v = 0
            struct.pack_into("<I", self.data, poff + row * 4, v & 0xFFFFFFFF)
            return
        try:
            v = int(value)
        except Exception:
            try:
                v = int(float(value))
            except Exception:
                v = 0
        v &= 0xFFFFFFFF
        if size >= rows * 4:
            struct.pack_into("<I", self.data, poff + row * 4, v)
        elif size >= rows * 2:
            struct.pack_into("<H", self.data, poff + row * 2, v & 0xFFFF)
        elif size >= rows:
            self.data[poff + row] = v & 0xFF

    def set_string(self, table: str, column: str, row: int, text: str) -> None:
        rebuild_string_column(self.data, table, column, {row: text})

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
        self.filter_var = tk.StringVar()
        self._build()

    def _build(self) -> None:
        top = tk.Frame(self, bg=BG, padx=10, pady=8)
        top.pack(fill="x")
        tk.Label(top, text="◎ 派蒙数据库表编辑器", fg=ACCENT_DARK, bg=BG,
                 font=("Microsoft YaHei", 15, "bold")).pack(side="left")
        tk.Label(top, text="CDB 文件：", fg=TEXT, bg=BG, font=("Microsoft YaHei", 10)).pack(side="left", padx=(16, 2))
        self.path_var = tk.StringVar()
        tk.Entry(top, textvariable=self.path_var, width=70).pack(side="left")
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

        self.log = tk.Text(self, height=5, bg="#f7fbff", fg=TEXT, font=("Consolas", 9))
        self.log.pack(fill="x", padx=10, pady=(0, 8))
        self.say("选择 CDB → 打开 → 左侧选表 → 双击单元格编辑 → 保存到 CDB（自动备份）")
        try:
            files = sorted(SAVE_DIR.glob("*.cdb"), key=lambda x: x.stat().st_mtime, reverse=True)
            files = [f for f in files if not any(k in f.name for k in (".bak", ".before", ".test", ".skillrevert", ".xprevert"))]
            if files:
                self.path_var.set(str(files[0]))
                self.do_open()
        except Exception:
            pass

    # ---------------------------------------------------------------- actions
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
        try:
            self.work = CdbWork(p)
        except Exception as e:
            messagebox.showerror("打开失败", str(e))
            return
        self.refresh_tables()
        self.say(f"已打开 {p.name}：{len(self.work.tables)} 张表")

    def refresh_tables(self) -> None:
        if not self.work:
            return
        q = self.tbl_filter.get().lower()
        self.tbl_list.delete(0, "end")
        for name in sorted(self.work.tables):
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
        n = self.work.rows(self.table_name)
        ncols = len(self.work.tables.get(self.table_name, []))
        self.title_lbl.config(text=f"{self.table_name}  ·  {n} 行 × {ncols} 列")
        self.render_rows()

    def _filtered_rows(self) -> list[int]:
        if not (self.work and self.table_name):
            return []
        cols = self.work.tables[self.table_name]
        n = self.work.rows(self.table_name)
        q = self.filter_var.get().strip().lower()
        out = []
        for r in range(n):
            if q:
                parts = []
                for c in cols[:12]:
                    try:
                        parts.append(str(self.work.get_cell(self.table_name, c["name"], r)))
                    except Exception:
                        pass
                if q not in " ".join(parts).lower():
                    continue
            out.append(r)
        return out

    def render_rows(self) -> None:
        if not (self.work and self.table_name):
            return
        cols = self.work.tables[self.table_name]
        rows = self._filtered_rows()
        start = self.page * PAGE
        chunk = rows[start:start + PAGE]
        self.tree.delete(*self.tree.get_children())
        names = [c["name"] for c in cols]
        self.tree["columns"] = names
        for c in cols:
            nm = c["name"]
            self.tree.heading(nm, text=nm)
            self.tree.column(nm, width=110, anchor="w")
        for r in chunk:
            vals = []
            for c in cols:
                try:
                    vals.append(str(self.work.get_cell(self.table_name, c["name"], r)))
                except Exception:
                    vals.append("")
            self.tree.insert("", "end", iid=str(r), values=vals)
        total_pages = max(1, (len(rows) + PAGE - 1) // PAGE)
        self.page_lbl.config(text=f"第 {self.page + 1}/{total_pages} 页 · 共 {len(rows)} 行")

    def flip(self, d: int) -> None:
        if not (self.work and self.table_name):
            return
        total = max(1, (len(self._filtered_rows()) + PAGE - 1) // PAGE)
        self.page = max(0, min(total - 1, self.page + d))
        self.render_rows()

    def _col_kind(self, column: str) -> str:
        for c in self.work.tables.get(self.table_name, []):
            if c["name"] == column:
                k = c.get("kind")
                if k == "str":
                    return "字符串"
        if is_float_col(column):
            return "浮点"
        return "整数"

    def on_double_click(self, e) -> None:
        if not (self.work and self.table_name):
            return
        iid = self.tree.identify_row(e.y)
        col = self.tree.identify_column(e.x)
        if not iid or not col:
            return
        ci = int(col[1:]) - 1
        cols = self.work.tables[self.table_name]
        if ci >= len(cols):
            return
        column = cols[ci]["name"]
        row = int(iid)
        cur = self.work.get_cell(self.table_name, column, row)
        kind = self._col_kind(column)

        win = tk.Toplevel(self)
        win.title("编辑单元格")
        win.configure(bg=CARD)
        tk.Label(win, text=f"行 {row} · {column}（{kind}）", bg=CARD, fg=TEXT,
                 font=("Microsoft YaHei", 10)).pack(padx=10, pady=6)
        var = tk.StringVar(value=str(cur))
        tk.Entry(win, textvariable=var, width=60).pack(padx=10)
        as_float_var = tk.IntVar(value=1 if kind == "浮点" else 0)
        if kind in ("浮点", "整数"):
            tk.Checkbutton(win, text="按浮点写入", variable=as_float_var, bg=CARD, fg=TEXT).pack(anchor="w", padx=10)

        def ok() -> None:
            val = var.get().strip()
            try:
                if kind == "字符串":
                    self.work.set_string(self.table_name, column, row, val)
                else:
                    self.work.set_cell(self.table_name, column, row, val, bool(as_float_var.get()))
            except Exception as ex:
                messagebox.showerror("写入失败", str(ex))
                return
            win.destroy()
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
