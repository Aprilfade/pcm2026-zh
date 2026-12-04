#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PCM26 经理模式 · 派蒙助手

读取 Career 存档，提供：
- 车队总览（预算/阵容/年龄/能力/薪资占用）
- 阵容名单（年龄/能力/潜力/薪资/合同）
- 合同到期表（今年/明年到期优先级）
- 潜力车手榜（全库年轻高潜力）
- 目标赛事（车手个人目标对应比赛）
- 财务流水（最近收支）

只读存档，不会修改任何数据。
"""
from __future__ import annotations

import struct
import sys
import tkinter as tk
from pathlib import Path
from tkinter import ttk

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from cdb import read_cdb                                        # noqa: E402
from extract import table_columns                               # noqa: E402

SAVE_DIR = Path(r"C:\Users\ice\AppData\Roaming\Pro Cycling Manager 2026\Cloud\76561198399095160")

BG = "#eaf5ff"
CARD = "#ffffff"
CARD_EDGE = "#bcd8ef"
TEXT = "#33475b"
ACCENT = "#7fb6e8"
ACCENT_DARK = "#5d97cf"
GREEN = "#6fbf8f"
PINK = "#f5a9b8"

ATTR_NAMES = ["平路", "山地", "中丘", "下坡", "石板", "计时", "序幕", "冲刺",
              "加速", "耐力", "抗性", "恢复", "丘陵", "突围"]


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
            return int(c["gene_i_date"][0]) // 10000
        except Exception:
            return 2030

    def _teams(self) -> dict:
        c = self.cols("DYN_team")
        out = {}
        ids = c.get("IDteam", [])
        names = c.get("gene_sz_name", [])
        budgets = c.get("value_i_budget", [])
        divs = c.get("fkIDdivision", [])
        for i, tid in enumerate(ids):
            try:
                tid = int(tid)
            except Exception:
                continue
            out[tid] = {
                "name": names[i] if i < len(names) else f"Team {tid}",
                "budget": int(budgets[i]) if i < len(budgets) else 0,
                "division": int(divs[i]) if i < len(divs) else 0,
            }
        return out

    def _riders(self) -> list:
        c = self.cols("DYN_cyclist")
        n = len(c.get("IDcyclist", [])) - 1
        out = []
        for i in range(max(0, n)):
            try:
                rid = int(c["IDcyclist"][i])
            except Exception:
                continue
            attrs = []
            for a in ("plain", "mountain", "medium_mountain", "downhilling", "cobble",
                      "timetrial", "prologue", "sprint", "acceleration", "endurance",
                      "resistance", "recuperation", "hill", "baroudeur"):
                key = f"charac_i_{a}"
                attrs.append(int(c[key][i]) if key in c else 0)
            out.append({
                "id": rid, "row": i,
                "first": c.get("gene_sz_firstname", [""] * (n + 1))[i] or "",
                "last": c.get("gene_sz_lastname", [""] * (n + 1))[i] or "",
                "team": int(c["fkIDteam"][i]) if "fkIDteam" in c else 0,
                "birth": int(c["gene_i_birthdate"][i]) if "gene_i_birthdate" in c else 0,
                "ability": f_from_bits(c["value_f_current_ability"][i]) if "value_f_current_ability" in c else 0,
                "potential": f_from_bits(c["value_f_potentiel"][i]) if "value_f_potentiel" in c else 0,
                "attrs": attrs,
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
                "active": active,
            }
        return out

    def _races(self) -> dict:
        c = self.cols("STA_race")
        out = {}
        ids = c.get("IDrace", [])
        names = c.get("gene_sz_race_name", [])
        for i, rid in enumerate(ids):
            try:
                out[int(rid)] = names[i] if i < len(names) else str(rid)
            except Exception:
                pass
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
        # 兜底：人数最多的车队
        counts = {}
        for r in self.riders:
            counts[r["team"]] = counts.get(r["team"], 0) + 1
        return max(counts, key=counts.get) if counts else 0

    def _finance(self) -> list:
        c = self.cols("DYN_finance")
        out = []
        ids = c.get("IDoperation", [])
        for i in range(max(0, len(ids) - 1)):
            try:
                out.append({
                    "op": int(c["IDoperation"][i]),
                    "date": int(c["gene_i_date"][i]) if "gene_i_date" in c else 0,
                    "value": int(c["gene_i_value"][i]) if "gene_i_value" in c else 0,
                    "arg": c.get("gene_sz_argument", [""] * len(ids))[i] or "",
                })
            except Exception:
                pass
        return out

    # ------------------------------------------------------------- 统计
    def age(self, birth: int) -> int:
        if not birth:
            return 0
        return self.year - birth // 10000

    def roster(self, team_id: int) -> list:
        return [r for r in self.riders if r["team"] == team_id]

    def team_overview(self, team_id: int) -> dict:
        roster = self.roster(team_id)
        n = len(roster)
        wages = 0
        for r in roster:
            con = self.contracts.get(r["id"])
            if con:
                wages += con["wage"]
        ages = [self.age(r["birth"]) for r in roster if r["birth"]]
        ab = [r["ability"] for r in roster if r["ability"] > 0]
        pt = [r["potential"] for r in roster if r["potential"] > 0]
        expiring = sum(1 for r in roster if self.contracts.get(r["id"], {}).get("ye", 9999) <= self.year)
        return {
            "team": self.teams.get(team_id, {}).get("name", f"Team {team_id}"),
            "budget": self.teams.get(team_id, {}).get("budget", 0),
            "division": self.teams.get(team_id, {}).get("division", 0),
            "count": n,
            "avg_age": round(sum(ages) / len(ages), 1) if ages else 0,
            "avg_ability": round(sum(ab) / len(ab), 1) if ab else 0,
            "avg_potential": round(sum(pt) / len(pt), 2) if pt else 0,
            "wages": wages,
            "expiring": expiring,
        }


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("PCM26 经理模式 · 派蒙助手")
        self.configure(bg=BG)
        self.geometry("1280x800")
        try:
            ico = ROOT / "tools" / "assets" / "paimon.ico"
            if ico.exists():
                self.iconbitmap(str(ico))
        except Exception:
            pass
        self.career: Career | None = None
        self._build()
        self.load()

    def _build(self) -> None:
        top = tk.Frame(self, bg=BG, padx=10, pady=8)
        top.pack(fill="x")
        tk.Label(top, text="◎ 经理模式 · 派蒙助手", fg=ACCENT_DARK, bg=BG,
                 font=("Microsoft YaHei", 15, "bold")).pack(side="left")
        tk.Label(top, text="存档：", fg=TEXT, bg=BG, font=("Microsoft YaHei", 10)).pack(side="left", padx=(16, 2))
        self.save_lbl = tk.Label(top, text="", fg=TEXT, bg=BG, font=("Microsoft YaHei", 10))
        self.save_lbl.pack(side="left")
        tk.Button(top, text="刷新", command=self.load, bg=CARD, fg=TEXT, relief="flat",
                  font=("Microsoft YaHei", 10)).pack(side="left", padx=8)
        tk.Label(top, text="车队：", fg=TEXT, bg=BG, font=("Microsoft YaHei", 10)).pack(side="left", padx=(8, 2))
        self.team_var = tk.StringVar()
        self.team_box = ttk.Combobox(top, textvariable=self.team_var, width=34, state="readonly")
        self.team_box.pack(side="left")
        self.team_box.bind("<<ComboboxSelected>>", lambda e: self.refresh())

        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=10, pady=6)

        self.tab_over = tk.Frame(self.nb, bg=CARD)
        self.tab_roster = tk.Frame(self.nb, bg=CARD)
        self.tab_contract = tk.Frame(self.nb, bg=CARD)
        self.tab_talent = tk.Frame(self.nb, bg=CARD)
        self.tab_obj = tk.Frame(self.nb, bg=CARD)
        self.tab_fin = tk.Frame(self.nb, bg=CARD)
        for tab, name in ((self.tab_over, "车队总览"), (self.tab_roster, "阵容"),
                          (self.tab_contract, "合同到期"), (self.tab_talent, "潜力车手榜"),
                          (self.tab_obj, "目标赛事"), (self.tab_fin, "财务")):
            self.nb.add(tab, text=name)

        self.over_text = tk.Message(self.tab_over, text="", width=1100, bg=CARD, fg=TEXT,
                                    font=("Microsoft YaHei", 12), justify="left")
        self.over_text.pack(anchor="nw", padx=20, pady=16)

        self.roster_tree = self._tree(self.tab_roster, (
            ("name", "车手", 160), ("age", "年龄", 50), ("ability", "能力", 60), ("potential", "潜力", 60),
            ("wage", "月薪", 90), ("years", "合同", 110), ("team", "车队", 180)))
        self.contract_tree = self._tree(self.tab_contract, (
            ("name", "车手", 160), ("age", "年龄", 50), ("wage", "月薪", 90), ("years", "合同", 110),
            ("left", "剩余年", 70), ("ability", "能力", 60), ("potential", "潜力", 60)))
        self.talent_tree = self._tree(self.tab_talent, (
            ("name", "车手", 160), ("age", "年龄", 50), ("ability", "能力", 60), ("potential", "潜力", 60),
            ("team", "车队", 200), ("country", "国家/地区", 100)))
        self.obj_tree = self._tree(self.tab_obj, (
            ("rider", "车手", 160), ("race", "目标赛事", 380)))
        self.fin_tree = self._tree(self.tab_fin, (
            ("date", "日期", 100), ("value", "金额", 130), ("arg", "备注", 420)))

    def _tree(self, parent, columns) -> ttk.Treeview:
        frame = tk.Frame(parent, bg=CARD)
        frame.pack(fill="both", expand=True, padx=8, pady=8)
        tree = ttk.Treeview(frame, columns=[c[0] for c in columns], show="headings")
        for key, title, w in columns:
            tree.heading(key, text=title)
            tree.column(key, width=w, anchor="w")
        ys = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=ys.set)
        tree.pack(side="left", fill="both", expand=True)
        ys.pack(side="left", fill="y")
        return tree

    # ---------------------------------------------------------------- 数据
    def load(self) -> None:
        p = latest_save()
        if not p:
            self.save_lbl.config(text="找不到 Career 存档")
            return
        self.career = Career(p)
        self.save_lbl.config(text=p.name)
        items = [f"{tid}:{t['name']}" for tid, t in sorted(self.career.teams.items(), key=lambda x: x[1]["name"])]
        self.team_box["values"] = items
        pt = self.career.player_team
        pick = next((x for x in items if x.split(":", 1)[0] == str(pt)), items[0] if items else "")
        self.team_var.set(pick)
        self.refresh()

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
        wage_pct = (ov["wages"] / ov["budget"] * 100) if ov["budget"] else 0
        self.over_text.config(text=(
            f"车队：{ov['team']}\n"
            f"级别：{ov['division']}    预算：{ov['budget']:,} €/月    薪资总额：{ov['wages']:,} €/月（{wage_pct:.1f}%）\n"
            f"阵容：{ov['count']} 人    平均年龄：{ov['avg_age']}    平均能力：{ov['avg_ability']}    平均潜力：{ov['avg_potential']}\n"
            f"本赛季合同到期：{ov['expiring']} 人\n"
            f"当前年份：{c.year}    存档：{c.path.name}"
        ))

        # 阵容
        self.roster_tree.delete(*self.roster_tree.get_children())
        for r in sorted(c.roster(tid), key=lambda x: (-x["ability"], x["birth"])):
            con = c.contracts.get(r["id"], {})
            self.roster_tree.insert("", "end", values=(
                f"{r['first']} {r['last']}", c.age(r["birth"]), f"{r['ability']:.1f}",
                f"{r['potential']:.2f}", f"{con.get('wage', 0):,}",
                f"{con.get('yb', 0)}-{con.get('ye', 0)}", c.teams.get(r["team"], {}).get("name", "")))

        # 合同到期（全队，按剩余年排序）
        self.contract_tree.delete(*self.contract_tree.get_children())
        rows = []
        for r in c.roster(tid):
            con = c.contracts.get(r["id"])
            if not con:
                continue
            left = max(0, con["ye"] - c.year)
            rows.append((left, r, con))
        for left, r, con in sorted(rows, key=lambda x: (x[0], -x[1]["ability"])):
            self.contract_tree.insert("", "end", values=(
                f"{r['first']} {r['last']}", c.age(r["birth"]), f"{con['wage']:,}",
                f"{con['yb']}-{con['ye']}", left, f"{r['ability']:.1f}", f"{r['potential']:.2f}"))

        # 潜力榜（全库，24岁以下，潜力>=4.0）
        self.talent_tree.delete(*self.talent_tree.get_children())
        talents = [r for r in c.riders
                   if r["birth"] and c.age(r["birth"]) <= 23 and r["potential"] >= 4.0]
        talents.sort(key=lambda x: (-x["potential"], -x["ability"]))
        for r in talents[:200]:
            self.talent_tree.insert("", "end", values=(
                f"{r['first']} {r['last']}", c.age(r["birth"]), f"{r['ability']:.1f}",
                f"{r['potential']:.2f}", c.teams.get(r["team"], {}).get("name", ""), ""))

        # 目标赛事
        self.obj_tree.delete(*self.obj_tree.get_children())
        by_id = {r["id"]: r for r in c.riders}
        for rid in c.roster(tid):
            for race_id in c.objectives.get(rid["id"], []):
                self.obj_tree.insert("", "end", values=(
                    f"{rid['first']} {rid['last']}", c.races.get(race_id, str(race_id))))

        # 财务（最近 100 条，按日期倒序）
        self.fin_tree.delete(*self.fin_tree.get_children())
        for f in sorted(c.finance, key=lambda x: x["date"], reverse=True)[:100]:
            self.fin_tree.insert("", "end", values=(
                str(f["date"]), f"{f['value']:,}", f["arg"]))


def main() -> None:
    App().mainloop()


if __name__ == "__main__":
    main()
