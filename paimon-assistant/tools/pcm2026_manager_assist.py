#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PCM26 经理模式 · 派蒙助手 v3（悬浮窗 + 赛前决策）

新增（v3）：
- 首发推荐：按下一场比赛地形权重给全队打分，推荐 8 人首发
- 阵容缺口：统计未来赛事类型需求 vs 现有车手类型，提示缺哪类
- 状态预警：体能/新鲜度/疲劳/伤病异常提醒
- 转会估值：用存档 value_f_capital 作为身价参考，给出性价比排序
- 悬浮窗设置：缩放 / 透明度 / 板块开关（保存配置）
快捷键：F10 隐藏/显示悬浮窗
只读 Career 存档，不修改任何数据。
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
CFG_FILE = ROOT / "build" / "manager_overlay_config.json"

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

SECTIONS = [
    ("lineup", "首发推荐"),
    ("warnings", "状态预警"),
    ("gaps", "阵容缺口"),
    ("races", "下一场比赛"),
    ("contracts", "合同到期"),
    ("talents", "潜力目标"),
    ("finance", "最近财务"),
]
DEFAULT_CFG = {"scale": 1.0, "opacity": 1.0, "sections": {k: True for k, _ in SECTIONS}}


def f_from_bits(v) -> float:
    try:
        return round(struct.unpack("<f", struct.pack("<I", int(v) & 0xFFFFFFFF))[0], 2)
    except Exception:
        return 0.0


def latest_save() -> Path | None:
    files = sorted(SAVE_DIR.glob("Career_*.cdb"), key=lambda x: x.stat().st_mtime, reverse=True)
    files = [f for f in files if not any(k in f.name for k in (".bak", ".before", ".test", ".original"))]
    return files[0] if files else None


def load_cfg() -> dict:
    try:
        cfg = json.loads(CFG_FILE.read_text(encoding="utf-8"))
    except Exception:
        cfg = {}
    out = json.loads(json.dumps(DEFAULT_CFG))
    out.update({k: cfg.get(k, out[k]) for k in ("scale", "opacity")})
    out["sections"].update(cfg.get("sections", {}))
    return out


def save_cfg(cfg: dict) -> None:
    try:
        CFG_FILE.write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")
    except Exception:
        pass


# 比赛类型 -> (属性权重, 显示名)
TYPE_STYLE = {
    "GRAND_TOUR": "大环赛", "PETITS_TOURS_MO_TT": "山地多日", "PETITS_TOURS_MO_NOTT": "山地多日",
    "PETITS_TOURS_VAL_TT": "丘陵多日", "PETITS_TOURS_VAL_NOTT": "丘陵多日", "PETITS_TOURS_NORD": "北方多日",
    "PETITS_TOURS_PL_VAL": "平路/丘陵多日", "PETITS_TOURS_PL_TT": "平路多日", "CLAS_PLVAL": "平路/丘陵经典",
    "CLAS_VAL": "丘陵经典", "CLAS_ROUBAIX": "石板经典", "CLAS_RVV": "石板经典", "CLAS_TT_MO": "山地计时",
    "CLAS_MO": "山地经典", "CLAS_PLONLY": "平路经典", "PETITS_TOURS_PL_NOTT": "平路多日",
    "CLAS_PLPAV": "平路/石板", "PETITS_TOURS_MO_GOATS": "山地多日", "CLAS_TT_FLAT": "平路计时",
    "CLAS_TT_FLATHILL": "平路/丘陵计时", "CLAS_TT_HILL": "丘陵计时", "CLAS_TT_FLATMO": "平路/山地计时",
    "CLAS_MM": "中丘经典",
}

WEIGHT_KEYS = [("mo_weight", "mountain", "山地"), ("val_weight", "hill", "丘陵"),
               ("rec_weight", "medium_mountain", "中丘"), ("itt_weight", "timetrial", "计时"),
               ("pav_weight", "cobble", "石板"), ("sp_weight", "sprint", "冲刺"),
               ("pl_weight", "plain", "平路"), ("mm_weight", "medium_mountain", "中丘")]


class Career:
    def __init__(self, path: Path):
        self.path = path
        self.data = read_cdb(str(path))
        self.year = self._year()
        self.teams = self._teams()
        self.riders = self._riders()
        self.contracts = self._contracts()
        self.races = self._races()
        self.race_type = self._race_type()
        self.race_dates = self._race_dates()
        self.team_races = self._team_races()
        self.objectives = self._objectives()
        self.player_team = self._player_team()
        self.finance = self._finance()
        self.fitness = self._fitness()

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
        for i, tid in enumerate(c.get("IDteam", [])):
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
            attrs = {}
            for key in ("plain", "mountain", "medium_mountain", "downhilling", "cobble", "timetrial",
                        "prologue", "sprint", "acceleration", "endurance", "resistance",
                        "recuperation", "hill", "baroudeur"):
                col = f"charac_i_{key}"
                attrs[key] = int(c[col][i]) if col in c else 0
            out.append({
                "id": rid, "row": i,
                "first": first[i] or "", "last": last[i] or "",
                "team": int(c["fkIDteam"][i]) if "fkIDteam" in c else 0,
                "birth": int(c["gene_i_birthdate"][i]) if "gene_i_birthdate" in c else 0,
                "ability": f_from_bits(c["value_f_current_ability"][i]) if "value_f_current_ability" in c else 0,
                "potential": f_from_bits(c["value_f_potentiel"][i]) if "value_f_potentiel" in c else 0,
                "capital": f_from_bits(c["value_f_capital"][i]) if "value_f_capital" in c else 0,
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
            }
        return out

    def _races(self) -> dict:
        c = self.cols("STA_race")
        return {int(rid): nm for rid, nm in zip(c.get("IDrace", []), c.get("gene_sz_race_name", []))}

    def _race_type(self) -> dict:
        """race_id -> race_type_id"""
        c = self.cols("STA_race")
        return {int(rid): int(rt) for rid, rt in zip(c.get("IDrace", []), c.get("fkIDrace_type", []))}

    def _race_dates(self) -> dict:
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
                out.setdefault(int(tid), set()).add(int(c["fkIDrace"][i]))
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

    def _fitness(self) -> dict:
        c = self.cols("DYN_cyclist_fitness")
        out = {}
        ids = c.get("IDcyclist", [])
        for i, rid in enumerate(ids):
            try:
                out[int(rid)] = {
                    "fit": f_from_bits(c["value_f_FIT"][i]) if "value_f_FIT" in c else 0,
                    "fresh": f_from_bits(c["value_f_freshness"][i]) if "value_f_freshness" in c else 0,
                    "fat": f_from_bits(c["value_f_fat_phy"][i]) if "value_f_fat_phy" in c else 0,
                    "injury": f_from_bits(c["value_f_injury"][i]) if "value_f_injury" in c else 0,
                    "days": int(c["value_i_injury_num_days"][i]) if "value_i_injury_num_days" in c else 0,
                }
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
        today = getattr(self, "date", self.year * 10000 + 101)
        rows = [(self.race_dates[rid], self.races.get(rid, str(rid)), rid)
                for rid in self.team_races.get(team_id, set()) if self.race_dates.get(rid)]
        rows.sort()
        future = [x for x in rows if x[0] >= today]
        return (future if future else rows)[-n:]

    def race_profile(self, race_id: int) -> dict:
        """返回比赛地形权重 {attr: weight} 和类型名。"""
        rt = self.race_type.get(race_id, 0)
        c = self.cols("STA_race_type")
        idx = None
        ids = c.get("IDrace_type", [])
        for i, v in enumerate(ids):
            try:
                if int(v) == int(rt):
                    idx = i
                    break
            except Exception:
                continue
        if idx is None:
            return {"name": "", "weights": {}}
        weights = {}
        for col, attr, label in WEIGHT_KEYS:
            try:
                w = int(c[col][idx])
            except Exception:
                w = 0
            if w:
                weights[attr] = weights.get(attr, 0) + w
        const = ""
        try:
            const = c["CONSTANT"][idx]
        except Exception:
            pass
        return {"name": TYPE_STYLE.get(const, const), "weights": weights}

    def rider_score(self, rider: dict, weights: dict) -> float:
        if not weights:
            return rider["ability"]
        total = 0.0
        wsum = sum(weights.values())
        for attr, w in weights.items():
            total += rider["attrs"].get(attr, 0) * w
        return round(total / max(1, wsum), 1)

    def lineup(self, team_id: int, race_id: int, size: int = 8) -> list:
        profile = self.race_profile(race_id)
        roster = self.roster(team_id)
        scored = []
        for r in roster:
            score = self.rider_score(r, profile["weights"])
            fit = self.fitness.get(r["id"], {})
            if fit.get("injury", 0) > 0:
                score -= 30
            if fit.get("fit", 100) < 70:
                score -= 5
            scored.append((round(score, 1), r))
        scored.sort(key=lambda x: -x[0])
        return [(s, r) for s, r in scored[:size]] + [{"profile": profile}]

    def squad_types(self, team_id: int) -> dict:
        """按主属性给车手归类统计。"""
        groups = {"爬坡": 0, "冲刺": 0, "计时": 0, "石板": 0, "全能": 0}
        for r in self.roster(team_id):
            a = r["attrs"]
            vals = {
                "爬坡": a.get("mountain", 0) + a.get("hill", 0) + a.get("medium_mountain", 0),
                "冲刺": a.get("sprint", 0) + a.get("acceleration", 0),
                "计时": a.get("timetrial", 0) + a.get("prologue", 0),
                "石板": a.get("cobble", 0) + a.get("resistance", 0),
                "全能": a.get("plain", 0) + a.get("endurance", 0),
            }
            groups[max(vals, key=vals.get)] += 1
        return groups

    def squad_gaps(self, team_id: int, races_ahead: int = 8) -> list:
        """未来赛事需求 vs 现有阵容，返回缺口列表 [(类型, 需求场次, 现有人数, 建议)]"""
        needs = {}
        for d, nm, rid in self.next_races(team_id, races_ahead):
            prof = self.race_profile(rid)
            w = prof["weights"]
            if not w:
                continue
            main = max(w, key=w.get)
            need = {"mountain": "爬坡", "hill": "爬坡", "medium_mountain": "爬坡",
                    "sprint": "冲刺", "timetrial": "计时", "prologue": "计时",
                    "cobble": "石板", "plain": "全能"}.get(main, "全能")
            needs[need] = needs.get(need, 0) + 1
        have = self.squad_types(team_id)
        out = []
        for need, cnt in sorted(needs.items(), key=lambda x: -x[1]):
            h = have.get(need, 0)
            if h <= 0:
                out.append((need, cnt, h, "缺人！"))
            elif h < 2:
                out.append((need, cnt, h, "偏少"))
        return out

    def expiring(self, team_id: int) -> list:
        out = []
        for r in self.roster(team_id):
            con = self.contracts.get(r["id"])
            if not con:
                continue
            out.append((max(0, con["ye"] - self.year), f"{r['first']} {r['last']}",
                        con["wage"], r["ability"], r["potential"]))
        out.sort(key=lambda x: (x[0], -x[3]))
        return out

    def renew_advice(self, team_id: int) -> list:
        rows = []
        for left, name, wage, ab, pt in self.expiring(team_id)[:20]:
            if left > 1:
                continue
            score = ab + pt * 5 - wage / 5000
            advice = "优先续约" if score >= 85 else ("考虑续约" if score >= 75 else "可放走")
            rows.append((name, left, wage, round(score, 1), advice))
        rows.sort(key=lambda x: -x[3])
        return rows

    def talents(self, limit: int = 8) -> list:
        out = [r for r in self.riders if r["birth"] and self.age(r["birth"]) <= 22 and r["potential"] >= 4.5]
        out.sort(key=lambda x: (-x["potential"], -x["ability"]))
        return out[:limit]

    def transfer_value(self, rider: dict) -> int:
        """身价估值：优先用存档 value_f_capital（没值时按能力/潜力/年龄估算）。"""
        if rider.get("capital", 0) > 0:
            v = int(rider["capital"])
            # 存档里 capital 通常是 k€ 单位
            return v * 1000 if v < 100000 else v
        age = self.age(rider["birth"]) or 25
        base = rider["ability"] ** 2 * 200 + rider["potential"] * 40000
        factor = 1.6 if age <= 22 else (1.2 if age <= 26 else (0.8 if age <= 30 else 0.5))
        return int(base * factor)

    def warnings(self, team_id: int) -> list:
        out = []
        for r in self.roster(team_id):
            fit = self.fitness.get(r["id"])
            if not fit:
                continue
            nm = f"{r['first']} {r['last']}"
            if fit.get("injury", 0) > 0 or fit.get("days", 0) > 0:
                out.append((WARN, f"{nm} 伤病 {fit.get('days', 0)} 天"))
            elif fit.get("fit", 100) < 70:
                out.append((WARN, f"{nm} 体能低 {fit['fit']:.0f}"))
            elif fit.get("fresh", 100) < 70:
                out.append((YELLOW, f"{nm} 新鲜度低 {fit['fresh']:.0f}"))
            elif fit.get("fat", 0) > 20:
                out.append((YELLOW, f"{nm} 疲劳 {fit['fat']:.1f}"))
        out.sort(key=lambda x: 0 if x[0] == WARN else 1)
        return out[:6]


class ManagerOverlay:
    def __init__(self) -> None:
        self.career: Career | None = None
        self.save_path: Path | None = None
        self._hide = False
        self._last_mtime = 0.0
        self.cfg = load_cfg()
        self.scale = float(self.cfg.get("scale", 1.0)) or 1.0

        self.root = tk.Tk()
        self.root.title("派蒙 · 经理助手")
        self.root.configure(bg=BG)
        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", float(self.cfg.get("opacity", 1.0)) or 1.0)
        self.root.geometry(f"{int(390 * self.scale)}x{int(680 * self.scale)}+20+110")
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

    def F(self, size: int, bold: bool = False):
        return ("Microsoft YaHei", max(7, int(size * self.scale)), "bold" if bold else "normal")

    # ---------------------------------------------------------------- UI
    def _build(self) -> None:
        for w in self.root.winfo_children():
            w.destroy()
        head = tk.Frame(self.root, bg=BG, padx=10, pady=5)
        head.pack(fill="x")
        tk.Label(head, text="✦ 派蒙 · 经理助手", fg=PINK, bg=BG, font=self.F(11, True)).pack(side="left")
        tk.Label(head, text="F10 隐藏", fg=DIM, bg=BG, font=self.F(7)).pack(side="right")
        tk.Button(head, text="⚙", command=self.open_settings, bg=CARD, fg=DIM, relief="flat",
                  font=self.F(8)).pack(side="right", padx=4)

        bar = tk.Frame(self.root, bg=BG, padx=8)
        bar.pack(fill="x")
        self.team_var = tk.StringVar()
        self.team_box = ttk.Combobox(bar, textvariable=self.team_var, width=int(24 * self.scale), state="readonly")
        self.team_box.pack(side="left")
        self.team_box.bind("<<ComboboxSelected>>", lambda e: self.refresh())
        tk.Button(bar, text="刷新", command=lambda: self.reload(force=True), bg=CARD, fg=TEXT,
                  relief="flat", font=self.F(7)).pack(side="left", padx=3)
        tk.Button(bar, text="详细", command=self.open_detail, bg="#2d5a7a", fg="white",
                  relief="flat", font=self.F(7, True)).pack(side="left")

        self.body = tk.Frame(self.root, bg=BG, padx=8, pady=3)
        self.body.pack(fill="both", expand=True)
        self.labels: dict[str, tk.Label] = {}
        sec = self.cfg.get("sections", {})
        for key, title in SECTIONS:
            if not sec.get(key, True):
                continue
            card = tk.Frame(self.body, bg=CARD, highlightbackground=EDGE, highlightthickness=1)
            card.pack(fill="x", pady=2)
            tk.Label(card, text=title, fg=BLUE, bg=CARD, font=self.F(8, True), anchor="w").pack(
                fill="x", padx=7, pady=(3, 0))
            lbl = tk.Label(card, text="", bg=CARD, fg=TEXT, justify="left", anchor="w", font=self.F(8))
            lbl.pack(fill="x", padx=7, pady=3)
            self.labels[key] = lbl

        foot = tk.Frame(self.root, bg=BG, padx=8, pady=3)
        foot.pack(fill="x")
        self.status_lbl = tk.Label(foot, text="", fg=DIM, bg=BG, font=self.F(7))
        self.status_lbl.pack(side="left")
        tk.Button(foot, text="退出", command=self.root.destroy, bg=CARD, fg=DIM, relief="flat",
                  font=self.F(7)).pack(side="right")

        self.root.bind("<ButtonPress-1>", self._drag_start)
        self.root.bind("<B1-Motion>", self._drag_move)
        self.root.protocol("WM_DELETE_WINDOW", self.root.destroy)

    def open_settings(self) -> None:
        win = tk.Toplevel(self.root)
        win.title("悬浮窗设置")
        win.configure(bg=BG)
        win.attributes("-topmost", True)
        win.geometry("300x420+480+160")
        tk.Label(win, text="缩放", fg=TEXT, bg=BG, font=self.F(9, True)).pack(anchor="w", padx=10, pady=(8, 0))
        scale_var = tk.StringVar(value=str(self.cfg.get("scale", 1.0)))
        ttk.Combobox(win, textvariable=scale_var, values=["0.85", "1.0", "1.15", "1.3"],
                     state="readonly", width=10).pack(anchor="w", padx=10)
        tk.Label(win, text="透明度", fg=TEXT, bg=BG, font=self.F(9, True)).pack(anchor="w", padx=10, pady=(8, 0))
        op_var = tk.DoubleVar(value=float(self.cfg.get("opacity", 1.0)))
        tk.Scale(win, variable=op_var, from_=0.5, to=1.0, resolution=0.05, orient="horizontal",
                 bg=BG, fg=TEXT, highlightthickness=0, length=200).pack(anchor="w", padx=10)
        tk.Label(win, text="显示的板块", fg=TEXT, bg=BG, font=self.F(9, True)).pack(anchor="w", padx=10, pady=(8, 0))
        sec_vars = {}
        for key, title in SECTIONS:
            v = tk.BooleanVar(value=self.cfg.get("sections", {}).get(key, True))
            tk.Checkbutton(win, text=title, variable=v, bg=BG, fg=TEXT, selectcolor=CARD,
                           font=self.F(8), activebackground=BG).pack(anchor="w", padx=14)
            sec_vars[key] = v

        def apply_cfg() -> None:
            self.cfg["scale"] = float(scale_var.get())
            self.cfg["opacity"] = float(op_var.get())
            self.cfg["sections"] = {k: bool(v.get()) for k, v in sec_vars.items()}
            save_cfg(self.cfg)
            win.destroy()
            self._restart_ui()

        tk.Button(win, text="应用", command=apply_cfg, bg=GREEN, fg="#123", relief="flat",
                  font=self.F(9, True)).pack(pady=12)

    def _restart_ui(self) -> None:
        self.scale = float(self.cfg.get("scale", 1.0)) or 1.0
        self.root.attributes("-alpha", float(self.cfg.get("opacity", 1.0)) or 1.0)
        self.root.geometry(f"{int(390 * self.scale)}x{int(680 * self.scale)}")
        self._build()
        self.refresh()

    # ---------------------------------------------------------------- 数据
    def _load_pos(self) -> None:
        try:
            if POS_FILE.exists():
                p = json.loads(POS_FILE.read_text(encoding="utf-8"))
                self.root.geometry(f"+{int(p.get('x', 20))}+{int(p.get('y', 110))}")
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

    def set_text(self, key: str, text: str, fg: str = TEXT) -> None:
        lbl = self.labels.get(key)
        if lbl is not None:
            lbl.config(text=text, fg=fg)

    def refresh(self) -> None:
        c = self.career
        if not c:
            return
        tid = self.team_id()
        ov = c.team_overview(tid)
        races = c.next_races(tid, 3)

        # 首发推荐（下一场）
        if "lineup" in self.labels and races:
            d, nm, rid = races[0]
            profile = c.race_profile(rid)
            scorer = c.lineup(tid, rid, 8)
            rows = scorer[:-1]
            profile = scorer[-1].get("profile", profile)
            lines = [f"下一场：{nm}（{profile['name'] or '未知类型'}）"]
            for score, r in rows[:8]:
                fit = c.fitness.get(r["id"], {})
                flag = "!" if fit.get("fit", 100) < 70 else " "
                lines.append(f"{flag}{r['first']} {r['last']:<14} {score:5.1f}  能力{r['ability']:.0f}")
            self.set_text("lineup", "\n".join(lines), YELLOW)
        elif "lineup" in self.labels:
            self.set_text("lineup", "暂无赛程数据")

        # 状态预警
        if "warnings" in self.labels:
            ws = c.warnings(tid)
            if ws:
                self.set_text("warnings", "\n".join(t for _, t in ws), WARN)
            else:
                self.set_text("warnings", "全队状态良好 ✓", GREEN)

        # 阵容缺口
        if "gaps" in self.labels:
            gaps = c.squad_gaps(tid)
            if gaps:
                self.set_text("gaps", "\n".join(f"{need}: 未来 {cnt} 场 · 现有 {h} 人 · {adv}"
                                                for need, cnt, h, adv in gaps), PINK)
            else:
                self.set_text("gaps", "阵容结构合理 ✓", GREEN)

        # 下一场比赛
        if "races" in self.labels:
            lines = []
            for d, nm2, rid2 in races:
                prof = c.race_profile(rid2)
                lines.append(f"{d // 10000}-{d // 100 % 100:02d}-{d % 100:02d}  {nm2}（{prof['name'] or '?'}）")
            self.set_text("races", "\n".join(lines) if lines else "暂无赛程数据")

        # 合同到期
        if "contracts" in self.labels:
            lines = []
            for left, name, wage, ab, pt in c.expiring(tid)[:5]:
                mark = "⚠" if left <= 0 else ("!" if left == 1 else " ")
                lines.append(f"{mark} {name:<16} {left}年 {wage:,}€ {ab:.1f}")
            self.set_text("contracts", "\n".join(lines) if lines else "没有即将到期合同")

        # 潜力目标
        if "talents" in self.labels:
            lines = []
            for r in c.talents(5):
                val = c.transfer_value(r)
                lines.append(f"{r['first']} {r['last']:<12} {c.age(r['birth'])}岁 "
                             f"{r['ability']:.1f}/{r['potential']:.2f} ~{val / 1e6:.2f}M")
            self.set_text("talents", "\n".join(lines) if lines else "暂无合适目标", GREEN)

        # 财务
        if "finance" in self.labels:
            fin = sorted(c.finance, key=lambda x: x["date"], reverse=True)[:3]
            self.set_text("finance", "\n".join(f"{f['date']}  {f['value']:+,}  {f['arg'][:12]}" for f in fin)
                          if fin else "暂无财务记录", DIM)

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
        races = c.next_races(tid, 3)

        def tree_tab(title, columns, rows):
            tab = tk.Frame(nb, bg="#ffffff")
            nb.add(tab, text=title)
            frame = tk.Frame(tab, bg="#ffffff")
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
            ("车队", ov["name"]), ("级别", ov["division"]), ("预算(月)", f"{ov['budget']:,}"),
            ("薪资总额(月)", f"{ov['wages']:,}"), ("阵容人数", ov["count"]),
            ("平均年龄", ov["avg_age"]), ("平均能力", ov["avg_ability"]),
            ("平均潜力", ov["avg_potential"]), ("本赛季到期", ov["expiring"]),
        ])

        if races:
            d, nm, rid = races[0]
            prof = c.race_profile(rid)
            rows = [(sc, f"{r['first']} {r['last']}", c.age(r["birth"]), r["ability"],
                     r["potential"]) for sc, r in c.lineup(tid, rid, 10)[:-1]]
            tree_tab(f"首发推荐({nm[:10]})", (("s", "适合度", 80), ("n", "车手", 200),
                                            ("a", "年龄", 60), ("ab", "能力", 70), ("pt", "潜力", 70)),
                     [(r[0], r[1], r[2], f"{r[3]:.1f}", f"{r[4]:.2f}") for r in rows])

        tree_tab("阵容", (("n", "车手", 200), ("a", "年龄", 60), ("ab", "能力", 70),
                          ("pt", "潜力", 70), ("w", "月薪", 100), ("y", "合同", 110)),
                 [(f"{r['first']} {r['last']}", c.age(r["birth"]), f"{r['ability']:.1f}",
                   f"{r['potential']:.2f}", f"{c.contracts.get(r['id'], {}).get('wage', 0):,}",
                   f"{c.contracts.get(r['id'], {}).get('yb', 0)}-{c.contracts.get(r['id'], {}).get('ye', 0)}")
                  for r in sorted(c.roster(tid), key=lambda x: -x["ability"])])

        tree_tab("续约建议", (("n", "车手", 200), ("l", "剩余年", 70), ("w", "月薪", 100),
                              ("s", "评分", 70), ("adv", "建议", 110)),
                 [(r[0], r[1], f"{r[2]:,}", r[3], r[4]) for r in c.renew_advice(tid)])

        tree_tab("转会估值", (("n", "车手", 200), ("a", "年龄", 60), ("ab", "能力", 70),
                              ("pt", "潜力", 70), ("val", "估值", 120), ("cos", "性价比", 80),
                              ("t", "现车队", 180)),
                 [(f"{r['first']} {r['last']}", c.age(r["birth"]), f"{r['ability']:.1f}",
                   f"{r['potential']:.2f}", f"{c.transfer_value(r):,}",
                   f"{(r['ability'] + r['potential'] * 5) / max(1, c.transfer_value(r) / 1e6):.1f}",
                   c.teams.get(r["team"], {}).get("name", ""))
                  for r in c.talents(60)])

        tree_tab("目标赛事", (("r", "车手", 180), ("race", "目标赛事", 420)),
                 [(f"{next((x for x in c.riders if x['id'] == rid2), {}).get('first', '')} "
                   f"{next((x for x in c.riders if x['id'] == rid2), {}).get('last', '')}",
                   c.races.get(race_id, str(race_id)))
                  for rid2 in c.roster(tid) for race_id in c.objectives.get(rid2["id"], [])])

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
