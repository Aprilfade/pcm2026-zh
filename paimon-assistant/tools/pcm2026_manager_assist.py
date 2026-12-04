#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PCM26 经理模式 · 派蒙助手（悬浮窗版）

设计目标：游戏里用，不要占屏幕。
- 默认显示紧凑悬浮窗（置顶、可拖动、记住位置、F10 隐藏/显示）
- 只显示关键信息：车队状态 / 下一场比赛 / 合同到期 / 潜力目标 / 财务
- 点「详细」才打开完整数据窗口（车队总览/阵容/合同/潜力榜/目标赛事/财务）
- 只读 Career 存档，不修改数据

快捷键：F10 显示/隐藏悬浮窗
"""
from __future__ import annotations

import json
import struct
import sys
import threading
import time
import tkinter as tk
import ctypes
import ctypes.wintypes as wt
from pathlib import Path
from tkinter import ttk

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from cdb import read_cdb                                        # noqa: E402
from extract import table_columns                               # noqa: E402

SAVE_DIR = Path(r"C:\Users\ice\AppData\Roaming\Pro Cycling Manager 2026\Cloud\76561198399095160")
POS_FILE = ROOT / "build" / "manager_overlay_position.json"

BG = "#141c28"
CARD = "#1b2635"
EDGE = "#2e4258"
TEXT = "#dbe7f3"
DIM = "#8fa3ba"
BLUE = "#7fc6ff"
GREEN = "#8fe3b0"
YELLOW = "#f5d78a"
PINK = "#f5a9b8"
WARN = "#ff9b6a"

ATTRS = ("plain", "mountain", "medium_mountain", "downhilling", "cobble", "timetrial",
         "prologue", "sprint", "acceleration", "endurance", "resistance", "recuperation",
         "hill", "baroudeur")


def f_from_bits(v) -> float:
    try:
        return round(struct.unpack("<f", struct.pack("<I", int(v) & 0xFFFFFFFF))[0], 2)
    except Exception:
        return 0.0


def latest_save() -> Path | None:
    files = sorted(SAVE_DIR.glob("Career_*.cdb"), key=lambda x: x.stat().st_mtime, reverse=True)
    files = [f for f in files if not any(k in f.name for k in (".bak", ".before", ".test", ".original"))]
    return files[0] if files else None


class Career:
    def __init__(self, path: Path):
        self.path = path
        self.data = read_cdb(str(path))
        self.year = self._year()
        self.teams = self._teams()
        self.riders = self._riders()
        self.contracts = self._contracts()
        self.races = self._races()
        self.race_dates = self._race_dates()
        self.team_races = self._team_races()
        self.objectives = self._objectives()
        self.player_team = self._player_team()
        self.finance = self._finance()

    def cols(self, table: str) -> dict:
        try:
            return {c["name"]: c["values"] for c in table_columns(self.data, table)}
        except Exception:
            return {}

    def _year(self) -> int:
        c = self.cols("GAM_config")
        try:
            self.date = int(c["gene_i_date"][0])
            return self.date // 10000
        except Exception:
            self.date = 20300101
            return 2030

    def _teams(self) -> dict:
        c = self.cols("DYN_team")
        out = {}
        ids = c.get("IDteam", [])
        for i, tid in enumerate(ids):
            try:
                tid = int(tid)
            except Exception:
                continue
            out[tid] = {
                "name": c.get("gene_sz_name", [f"Team {tid}"] * (i + 1))[i] or f"Team {tid}",
                "budget": int(c["value_i_budget"][i]) if "value_i_budget" in c else 0,
                "division": int(c["fkIDdivision"][i]) if "fkIDdivision" in c else 0,
            }
        return out

    def _riders(self) -> list:
        c = self.cols("DYN_cyclist")
        n = len(c.get("IDcyclist", [])) - 1
        out = []
        first = c.get("gene_sz_firstname", [""] * (n + 2))
        last = c.get("gene_sz_lastname", [""] * (n + 2))
        for i in range(max(0, n)):
            try:
                rid = int(c["IDcyclist"][i])
            except Exception:
                continue
            out.append({
                "id": rid, "row": i,
                "first": first[i] or "", "last": last[i] or "",
                "team": int(c["fkIDteam"][i]) if "fkIDteam" in c else 0,
                "birth": int(c["gene_i_birthdate"][i]) if "gene_i_birthdate" in c else 0,
                "ability": f_from_bits(c["value_f_current_ability"][i]) if "value_f_current_ability" in c else 0,
                "potential": f_from_bits(c["value_f_potentiel"][i]) if "value_f_potentiel" in c else 0,
            })
        return out

    def _contracts(self) -> dict:
        c = self.cols("DYN_contract_cyclist")
        out = {}
        for i, rid in enumerate(c.get("fkIDcyclist", [])):
            try:
                rid = int(rid)
            except Exception:
                continue
            try:
                active = int(c["gene_b_active_contract"][i]) if "gene_b_active_contract" in c else 1
            except Exception:
                active = 1
            if rid in out and not active:
                continue
            out[rid] = {
                "wage": int(c["finan_i_period_wage"][i]) if "finan_i_period_wage" in c else 0,
                "yb": int(c["iYearBegin"][i]) if "iYearBegin" in c else 0,
                "ye": int(c["iYearEnd"][i]) if "iYearEnd" in c else 0,
                "team": int(c["fkIDteam"][i]) if "fkIDteam" in c else 0,
            }
        return out

    def _races(self) -> dict:
        c = self.cols("STA_race")
        return {int(rid): nm for rid, nm in zip(c.get("IDrace", []), c.get("gene_sz_race_name", []))}

    def _race_dates(self) -> dict:
        """race_id -> 最早阶段日期(YYYYMMDD)"""
        c = self.cols("STA_stage")
        out = {}
        for i, rid in enumerate(c.get("fkIDrace", [])):
            try:
                rid = int(rid)
                d = int(c["gene_i_computed_date"][i]) if "gene_i_computed_date" in c else 0
            except Exception:
                continue
            if d and (rid not in out or d < out[rid]):
                out[rid] = d
        return out

    def _team_races(self) -> dict:
        c = self.cols("DYN_team_race")
        out = {}
        for i, tid in enumerate(c.get("fkIDteam", [])):
            try:
                tid = int(tid)
                rid = int(c["fkIDrace"][i])
            except Exception:
                continue
            out.setdefault(tid, set()).add(rid)
        return out

    def _objectives(self) -> dict:
        c = self.cols("DYN_cyclist_objective")
        out = {}
        for i, rid in enumerate(c.get("fkIDcyclist", [])):
            try:
                out.setdefault(int(rid), []).append(int(c["fkIDrace"][i]))
            except Exception:
                pass
        return out

    def _player_team(self) -> int:
        u = self.cols("GAM_user")
        try:
            tid = int(u["fkIDteam_duplicate"][0])
            if tid in self.teams:
                return tid
        except Exception:
            pass
        counts = {}
        for r in self.riders:
            counts[r["team"]] = counts.get(r["team"], 0) + 1
        return max(counts, key=counts.get) if counts else 0

    def _finance(self) -> list:
        c = self.cols("DYN_finance")
        out = []
        for i in range(max(0, len(c.get("IDoperation", [])) - 1)):
            try:
                out.append({"date": int(c["gene_i_date"][i]) if "gene_i_date" in c else 0,
                            "value": int(c["gene_i_value"][i]) if "gene_i_value" in c else 0,
                            "arg": (c.get("gene_sz_argument") or [""] * (i + 1))[i] or ""})
            except Exception:
                pass
        return out

    # -------------------------------------------------------------- 查询
    def age(self, birth: int) -> int:
        return self.year - birth // 10000 if birth else 0

    def roster(self, team_id: int) -> list:
        return [r for r in self.riders if r["team"] == team_id]

    def team_overview(self, team_id: int) -> dict:
        roster = self.roster(team_id)
        ages = [self.age(r["birth"]) for r in roster if r["birth"]]
        ab = [r["ability"] for r in roster if r["ability"] > 0]
        pt = [r["potential"] for r in roster if r["potential"] > 0]
        wages = sum(self.contracts.get(r["id"], {}).get("wage", 0) for r in roster)
        expiring = sum(1 for r in roster if self.contracts.get(r["id"], {}).get("ye", 9999) <= self.year)
        return {
            "name": self.teams.get(team_id, {}).get("name", f"Team {team_id}"),
            "budget": self.teams.get(team_id, {}).get("budget", 0),
            "division": self.teams.get(team_id, {}).get("division", 0),
            "count": len(roster),
            "avg_age": round(sum(ages) / len(ages), 1) if ages else 0,
            "avg_ability": round(sum(ab) / len(ab), 1) if ab else 0,
            "avg_potential": round(sum(pt) / len(pt), 2) if pt else 0,
            "wages": wages,
            "expiring": expiring,
        }

    def next_races(self, team_id: int, n: int = 3) -> list:
        """返回 [(日期, 赛事名)]，今天之后的最近 n 场（按阶段日期）。"""
        today = getattr(self, "date", self.year * 10000 + 101)
        races = self.team_races.get(team_id, set())
        rows = []
        for rid in races:
            d = self.race_dates.get(rid, 0)
            if d:
                rows.append((d, self.races.get(rid, str(rid))))
        rows.sort()
        future = [x for x in rows if x[0] >= today]
        return (future if future else rows)[:n]

    def expiring(self, team_id: int) -> list:
        """合同即将到期的车手 [(剩余年, 车手名, 月薪, 能力, 潜力)]"""
        out = []
        for r in self.roster(team_id):
            con = self.contracts.get(r["id"])
            if not con:
                continue
            left = max(0, con["ye"] - self.year)
            out.append((left, f"{r['first']} {r['last']}", con["wage"], r["ability"], r["potential"]))
        out.sort(key=lambda x: (x[0], -x[3]))
        return out

    def renew_advice(self, team_id: int) -> list:
        """续约建议：评分 = 能力/年龄/潜力 vs 工资"""
        rows = []
        for left, name, wage, ab, pt in self.expiring(team_id)[:20]:
            if left > 1:
                continue
            score = ab + pt * 5 - wage / 5000
            if score >= 85:
                advice = "优先续约"
            elif score >= 75:
                advice = "考虑续约"
            else:
                advice = "可放走"
            rows.append((name, left, wage, round(score, 1), advice))
        rows.sort(key=lambda x: -x[3])
        return rows

    def talents(self, limit: int = 8) -> list:
        out = [r for r in self.riders if r["birth"] and self.age(r["birth"]) <= 22 and r["potential"] >= 4.5]
        out.sort(key=lambda x: (-x["potential"], -x["ability"]))
        return out[:limit]


class ManagerOverlay:
    """紧凑悬浮窗 + 详细窗口。"""

    def __init__(self) -> None:
        self.career: Career | None = None
        self.save_path: Path | None = None
        self._hide = False
        self._last_mtime = 0.0

        self.root = tk.Tk()
        self.root.title("派蒙 · 经理助手")
        self.root.configure(bg=BG)
        self.root.attributes("-topmost", True)
        self.root.geometry("380x640+20+120")
        try:
            ico = ROOT / "tools" / "assets" / "paimon.ico"
            if ico.exists():
                self.root.iconbitmap(str(ico))
        except Exception:
            pass
        self._load_pos()
        self._build()
        self.reload(force=True)
        self.root.after(2000, self._tick)
        threading.Thread(target=self._hotkey_loop, daemon=True).start()

    # ---------------------------------------------------------------- UI
    def _build(self) -> None:
        head = tk.Frame(self.root, bg=BG, padx=10, pady=6)
        head.pack(fill="x")
        tk.Label(head, text="✦ 派蒙 · 经理助手", fg=PINK, bg=BG,
                 font=("Microsoft YaHei", 12, "bold")).pack(side="left")
        tk.Label(head, text="F10 隐藏", fg=DIM, bg=BG, font=("Microsoft YaHei", 8)).pack(side="right")

        bar = tk.Frame(self.root, bg=BG, padx=8)
        bar.pack(fill="x")
        self.team_var = tk.StringVar()
        self.team_box = ttk.Combobox(bar, textvariable=self.team_var, width=28, state="readonly")
        self.team_box.pack(side="left")
        self.team_box.bind("<<ComboboxSelected>>", lambda e: self.refresh())
        tk.Button(bar, text="刷新", command=lambda: self.reload(force=True), bg=CARD, fg=TEXT,
                  relief="flat", font=("Microsoft YaHei", 8)).pack(side="left", padx=4)
        tk.Button(bar, text="详细", command=self.open_detail, bg="#2d5a7a", fg="white",
                  relief="flat", font=("Microsoft YaHei", 8, "bold")).pack(side="left")

        self.body = tk.Frame(self.root, bg=BG, padx=10, pady=4)
        self.body.pack(fill="both", expand=True)

        # 车队状态
        self.ov_card = self._card("车队状态")
        self.lbl_team = tk.Label(self.ov_card, text="", bg=CARD, fg=TEXT, justify="left",
                                 font=("Microsoft YaHei", 9), anchor="w")
        self.lbl_team.pack(fill="x", padx=8, pady=4)

        # 下一场比赛
        self.race_card = self._card("下一场比赛")
        self.lbl_race = tk.Label(self.race_card, text="", bg=CARD, fg=YELLOW, justify="left",
                                 font=("Microsoft YaHei", 9), anchor="w")
        self.lbl_race.pack(fill="x", padx=8, pady=4)

        # 合同到期
        self.con_card = self._card("合同到期（1年内）")
        self.lbl_con = tk.Label(self.con_card, text="", bg=CARD, fg=TEXT, justify="left",
                                font=("Microsoft YaHei", 9), anchor="w")
        self.lbl_con.pack(fill="x", padx=8, pady=4)

        # 潜力目标
        self.tal_card = self._card("潜力目标（≤22岁 · 潜力≥4.5）")
        self.lbl_tal = tk.Label(self.tal_card, text="", bg=CARD, fg=GREEN, justify="left",
                                font=("Microsoft YaHei", 9), anchor="w")
        self.lbl_tal.pack(fill="x", padx=8, pady=4)

        # 财务
        self.fin_card = self._card("最近财务")
        self.lbl_fin = tk.Label(self.fin_card, text="", bg=CARD, fg=DIM, justify="left",
                                font=("Microsoft YaHei", 9), anchor="w")
        self.lbl_fin.pack(fill="x", padx=8, pady=4)

        foot = tk.Frame(self.root, bg=BG, padx=10, pady=4)
        foot.pack(fill="x")
        self.status_lbl = tk.Label(foot, text="", fg=DIM, bg=BG, font=("Microsoft YaHei", 8))
        self.status_lbl.pack(side="left")
        tk.Button(foot, text="退出", command=self.root.destroy, bg=CARD, fg=DIM, relief="flat",
                  font=("Microsoft YaHei", 8)).pack(side="right")

        self.root.bind("<ButtonPress-1>", self._drag_start)
        self.root.bind("<B1-Motion>", self._drag_move)
        self.root.protocol("WM_DELETE_WINDOW", self.root.destroy)

    def _card(self, title: str) -> tk.Frame:
        card = tk.Frame(self.body, bg=CARD, highlightbackground=EDGE, highlightthickness=1)
        card.pack(fill="x", pady=3)
        tk.Label(card, text=title, fg=BLUE, bg=CARD, font=("Microsoft YaHei", 9, "bold"),
                 anchor="w").pack(fill="x", padx=8, pady=(4, 0))
        return card

    # ---------------------------------------------------------------- 数据
    def _load_pos(self) -> None:
        try:
            if POS_FILE.exists():
                p = json.loads(POS_FILE.read_text(encoding="utf-8"))
                self.root.geometry(f"+{int(p.get('x', 20))}+{int(p.get('y', 120))}")
        except Exception:
            pass

    def _save_pos(self) -> None:
        try:
            POS_FILE.write_text(json.dumps({"x": self.root.winfo_x(), "y": self.root.winfo_y()}),
                                encoding="utf-8")
        except Exception:
            pass

    def _drag_start(self, e) -> None:
        self._drag = (e.x_root - self.root.winfo_x(), e.y_root - self.root.winfo_y())

    def _drag_move(self, e) -> None:
        if hasattr(self, "_drag"):
            self.root.geometry(f"+{e.x_root - self._drag[0]}+{e.y_root - self._drag[1]}")

    def reload(self, force: bool = False) -> None:
        self._save_pos()
        p = latest_save()
        if not p:
            self.status_lbl.config(text="找不到 Career 存档")
            return
        mtime = p.stat().st_mtime
        if not force and p == self.save_path and mtime == self._last_mtime:
            return
        self.save_path, self._last_mtime = p, mtime
        try:
            self.career = Career(p)
        except Exception as e:
            self.status_lbl.config(text=f"读取失败: {e}")
            return
        items = [f"{tid}:{t['name']}" for tid, t in sorted(self.career.teams.items(), key=lambda x: x[1]["name"])]
        self.team_box["values"] = items
        cur = self.team_var.get()
        if not cur or cur not in items:
            pick = next((x for x in items if x.split(":", 1)[0] == str(self.career.player_team)), items[0] if items else "")
            self.team_var.set(pick)
        self.refresh()
        self.status_lbl.config(text=f"{p.name} · {self.career.year} 年 · 只读")

    def _tick(self) -> None:
        try:
            self.reload()
        except Exception:
            pass
        self.root.after(20000, self._tick)

    def team_id(self) -> int:
        try:
            return int(self.team_var.get().split(":", 1)[0])
        except Exception:
            return self.career.player_team if self.career else 0

    def refresh(self) -> None:
        c = self.career
        if not c:
            return
        tid = self.team_id()
        ov = c.team_overview(tid)
        pct = ov["wages"] / ov["budget"] * 100 if ov["budget"] else 0
        warn = "  ⚠ 超预算" if pct > 90 else ""
        self.lbl_team.config(text=(
            f"{ov['name']}（级别 {ov['division']}）\n"
            f"预算 {ov['budget']:,} €/月 · 薪资 {ov['wages']:,}（{pct:.0f}%）{warn}\n"
            f"阵容 {ov['count']} 人 · 均龄 {ov['avg_age']} · 能力 {ov['avg_ability']} · 潜力 {ov['avg_potential']}"
        ), fg=(WARN if pct > 90 else TEXT))

        races = c.next_races(tid, 3)
        if races:
            lines = []
            for d, nm in races:
                ds = f"{d // 10000}-{d // 100 % 100:02d}-{d % 100:02d}"
                lines.append(f"{ds}  {nm}")
            self.lbl_race.config(text="\n".join(lines))
        else:
            self.lbl_race.config(text="暂无赛程数据")

        ex = c.expiring(tid)
        lines = []
        for left, name, wage, ab, pt in ex[:5]:
            mark = "⚠" if left <= 0 else ("!" if left == 1 else " ")
            lines.append(f"{mark} {name:<18} {left}年  {wage:,}€  {ab:.1f}")
        self.lbl_con.config(text="\n".join(lines) if lines else "没有即将到期合同")

        tal = c.talents(6)
        lines = [f"{r['first']} {r['last']:<12} {c.age(r['birth'])}岁 {r['ability']:.1f}/{r['potential']:.2f}"
                 for r in tal]
        self.lbl_tal.config(text="\n".join(lines) if lines else "暂无合适目标")

        fin = sorted(c.finance, key=lambda x: x["date"], reverse=True)[:3]
        lines = [f"{f['date']}  {f['value']:+,}  {f['arg'][:14]}" for f in fin]
        self.lbl_fin.config(text="\n".join(lines) if lines else "暂无财务记录")

    # ---------------------------------------------------------------- 详细窗口
    def open_detail(self) -> None:
        c = self.career
        if not c:
            return
        win = tk.Toplevel(self.root)
        win.title("派蒙 · 经理模式详细数据")
        win.geometry("1200x760")
        win.configure(bg="#eaf5ff")
        nb = ttk.Notebook(win)
        nb.pack(fill="both", expand=True, padx=8, pady=8)
        tid = self.team_id()

        def tree_tab(title, columns, rows):
            tab = tk.Frame(nb, bg=CARD)
            nb.add(tab, text=title)
            frame = tk.Frame(tab, bg=CARD)
            frame.pack(fill="both", expand=True, padx=8, pady=8)
            tv = ttk.Treeview(frame, columns=[x[0] for x in columns], show="headings")
            for key, hdr, w in columns:
                tv.heading(key, text=hdr)
                tv.column(key, width=w, anchor="w")
            ys = ttk.Scrollbar(frame, orient="vertical", command=tv.yview)
            tv.configure(yscrollcommand=ys.set)
            tv.pack(side="left", fill="both", expand=True)
            ys.pack(side="left", fill="y")
            for row in rows:
                tv.insert("", "end", values=row)

        ov = c.team_overview(tid)
        tree_tab("车队总览", (("k", "项目", 200), ("v", "数值", 400)), [
            ("车队", ov["name"]), ("级别", ov["division"]),
            ("预算(月)", f"{ov['budget']:,}"), ("薪资总额(月)", f"{ov['wages']:,}"),
            ("阵容人数", ov["count"]), ("平均年龄", ov["avg_age"]),
            ("平均能力", ov["avg_ability"]), ("平均潜力", ov["avg_potential"]),
            ("本赛季到期", ov["expiring"]),
        ])
        tree_tab("阵容", (("n", "车手", 200), ("a", "年龄", 60), ("ab", "能力", 70),
                          ("pt", "潜力", 70), ("w", "月薪", 100), ("y", "合同", 110)),
                 [(f"{r['first']} {r['last']}", c.age(r["birth"]), f"{r['ability']:.1f}",
                   f"{r['potential']:.2f}", f"{c.contracts.get(r['id'], {}).get('wage', 0):,}",
                   f"{c.contracts.get(r['id'], {}).get('yb', 0)}-{c.contracts.get(r['id'], {}).get('ye', 0)}")
                  for r in sorted(c.roster(tid), key=lambda x: -x["ability"])])
        tree_tab("续约建议", (("n", "车手", 200), ("l", "剩余年", 70), ("w", "月薪", 100),
                              ("s", "评分", 70), ("adv", "建议", 110)),
                 [(r[0], r[1], f"{r[2]:,}", r[3], r[4]) for r in c.renew_advice(tid)])
        tree_tab("潜力目标", (("n", "车手", 200), ("a", "年龄", 60), ("ab", "能力", 70),
                              ("pt", "潜力", 70), ("t", "现车队", 200)),
                 [(f"{r['first']} {r['last']}", c.age(r["birth"]), f"{r['ability']:.1f}",
                   f"{r['potential']:.2f}", c.teams.get(r["team"], {}).get("name", ""))
                  for r in c.talents(60)])
        tree_tab("目标赛事", (("r", "车手", 180), ("race", "目标赛事", 420)),
                 [(f"{next((x for x in c.riders if x['id'] == rid), {}).get('first', '')} "
                   f"{next((x for x in c.riders if x['id'] == rid), {}).get('last', '')}",
                   c.races.get(race_id, str(race_id)))
                  for rid in c.roster(tid) for race_id in c.objectives.get(rid["id"], [])])
        tree_tab("财务", (("d", "日期", 100), ("v", "金额", 140), ("a", "备注", 420)),
                 [(str(f["date"]), f"{f['value']:,}", f["arg"][:60])
                  for f in sorted(c.finance, key=lambda x: x["date"], reverse=True)[:200]])

    # ---------------------------------------------------------------- 热键
    def _hotkey_loop(self) -> None:
        try:
            user32 = ctypes.WinDLL("user32", use_last_error=True)
            user32.RegisterHotKey.restype = wt.BOOL
            if not user32.RegisterHotKey(None, 21, 0x4000, 0x79):  # F10
                return
            msg = wt.MSG()
            while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
                if msg.message == 0x0312:
                    self.root.after(0, self._toggle)
        except Exception:
            pass

    def _toggle(self) -> None:
        try:
            self._save_pos()
            if self._hide:
                self.root.deiconify()
                self.root.attributes("-topmost", True)
            else:
                self.root.withdraw()
            self._hide = not self._hide
        except Exception:
            pass

    def run(self) -> None:
        self.root.mainloop()


if __name__ == "__main__":
    ManagerOverlay().run()
