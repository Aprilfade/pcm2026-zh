#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PCM26 经理模式 · 派蒙助手 v4（悬浮窗 + 赛前决策 + 可玩性）

v4 新增：
- 战术建议：按地形+对手强弱给战术（控场/冲刺/突围/计时），并分配角色
- 对手分析：同场比赛对手车队强度排名 + 对方主将 + 威胁等级
- 重点赛事：目标赛事在赛程中标记
- 派蒙挑战：本赛季目标（预算/能力/无伤病/合同/胜场/潜力），完成记录
- 车队雷达图：六维（爬坡/冲刺/计时/石板/耐力/恢复）
- 悬浮窗设置：缩放/透明度/板块开关
快捷键：F10 隐藏/显示；只读存档，不修改数据。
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

from pcm26_paths import (cloud_dir as _pcm_cloud_dir,
                         latest_career as _pcm_latest_career,
                         appdata_game as _pcm_appdata_game)

from pcm26_log import install_error_log

install_error_log("manager_assist")
from tkinter import ttk

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from cdb import read_cdb                                        # noqa: E402
from extract import table_columns                               # noqa: E402

SAVE_DIR = _pcm_cloud_dir()
POS_FILE = ROOT / "build" / "manager_overlay_position.json"
CFG_FILE = ROOT / "build" / "manager_overlay_config.json"
CHAL_FILE = ROOT / "build" / "manager_challenges.json"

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
    ("tactics", "战术建议"),
    ("opponents", "对手分析"),
    ("lineup", "首发推荐"),
    ("warnings", "状态预警"),
    ("gaps", "阵容缺口"),
    ("keyraces", "重点赛事"),
    ("challenges", "派蒙挑战"),
    ("races", "下一场比赛"),
    ("contracts", "合同到期"),
    ("talents", "潜力目标"),
    ("finance", "最近财务"),
]
DEFAULT_CFG = {"scale": 1.0, "opacity": 1.0, "sections": {k: True for k, _ in SECTIONS}}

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

WEIGHT_KEYS = [("mo_weight", "mountain"), ("val_weight", "hill"),
               ("rec_weight", "medium_mountain"), ("itt_weight", "timetrial"),
               ("pav_weight", "cobble"), ("sp_weight", "sprint"),
               ("pl_weight", "plain"), ("mm_weight", "medium_mountain")]

RADAR_KEYS = [
    ("爬坡", ["mountain", "hill", "medium_mountain"]),
    ("冲刺", ["sprint", "acceleration"]),
    ("计时", ["timetrial", "prologue"]),
    ("石板", ["cobble", "resistance"]),
    ("耐力", ["endurance", "plain"]),
    ("恢复", ["recuperation", "downhilling"]),
]


def f_from_bits(v) -> float:
    try:
        return round(struct.unpack("<f", struct.pack("<I", int(v) & 0xFFFFFFFF))[0], 2)
    except Exception:
        return 0.0


def latest_save() -> Path | None:
    files = sorted(SAVE_DIR.glob("Career_*.cdb"), key=lambda x: x.stat().st_mtime, reverse=True)
    files = [f for f in files if not any(k in f.name for k in (".bak", ".before", ".test", ".original"))]
    return files[0] if files else None


def load_json(path: Path, default: dict) -> dict:
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(d, dict):
            return d
    except Exception:
        pass
    return default


def save_json(path: Path, data: dict) -> None:
    try:
        path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    except Exception:
        pass


def load_cfg() -> dict:
    cfg = load_json(CFG_FILE, {})
    out = json.loads(json.dumps(DEFAULT_CFG))
    out.update({k: cfg.get(k, out[k]) for k in ("scale", "opacity")})
    out["sections"].update(cfg.get("sections", {}))
    return out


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
        self.race_teams = self._race_teams()
        self.objectives = self._objectives()
        self.player_team = self._player_team()
        self.finance = self._finance()
        self.fitness = self._fitness()
        self.stage_results = self._stage_results()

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

    def _race_teams(self) -> dict:
        """race_id -> [(team_id, 车队强度评分, 结果名次)]"""
        c = self.cols("DYN_team_race")
        out = {}
        for i, rid in enumerate(c.get("fkIDrace", [])):
            try:
                rid = int(rid)
                tid = int(c["fkIDteam"][i])
            except Exception:
                continue
            score = f_from_bits(c["gene_f_score"][i]) if "gene_f_score" in c else 0
            rank = int(c["gene_i_rank"][i]) if "gene_i_rank" in c else 0
            out.setdefault(rid, []).append((tid, score, rank))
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
        for i, rid in enumerate(c.get("IDcyclist", [])):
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

    def _stage_results(self) -> list:
        """本队赛季成绩 [(stage_id, 名次)]"""
        c = self.cols("DYN_result_season_team")
        out = []
        for i, tid in enumerate(c.get("fkIDteam", [])):
            try:
                if int(tid) != self.player_team:
                    continue
                out.append((int(c["fkIDstage"][i]) if "fkIDstage" in c else 0,
                            int(c["gene_i_rank_stage"][i]) if "gene_i_rank_stage" in c else 0))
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
        return {"name": self.teams.get(team_id, {}).get("name", f"Team {team_id}"),
                "budget": self.teams.get(team_id, {}).get("budget", 0),
                "division": self.teams.get(team_id, {}).get("division", 0),
                "count": len(roster),
                "avg_age": round(sum(ages) / len(ages), 1) if ages else 0,
                "avg_ability": round(sum(ab) / len(ab), 1) if ab else 0,
                "avg_potential": round(sum(pt) / len(pt), 2) if pt else 0,
                "wages": wages, "expiring": expiring}

    def next_races(self, team_id: int, n: int = 3) -> list:
        today = getattr(self, "date", self.year * 10000 + 101)
        rows = [(self.race_dates[rid], self.races.get(rid, str(rid)), rid)
                for rid in self.team_races.get(team_id, set()) if self.race_dates.get(rid)]
        rows.sort()
        future = [x for x in rows if x[0] >= today]
        return (future if future else rows)[-n:]

    def race_profile(self, race_id: int) -> dict:
        rt = self.race_type.get(race_id, 0)
        c = self.cols("STA_race_type")
        idx = None
        for i, v in enumerate(c.get("IDrace_type", [])):
            try:
                if int(v) == int(rt):
                    idx = i
                    break
            except Exception:
                continue
        if idx is None:
            return {"name": "", "weights": {}}
        weights = {}
        for col, attr in WEIGHT_KEYS:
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
        total = sum(rider["attrs"].get(a, 0) * w for a, w in weights.items())
        return round(total / max(1, sum(weights.values())), 1)

    def lineup(self, team_id: int, race_id: int, size: int = 8) -> list:
        profile = self.race_profile(race_id)
        scored = []
        for r in self.roster(team_id):
            score = self.rider_score(r, profile["weights"])
            fit = self.fitness.get(r["id"], {})
            if fit.get("injury", 0) > 0:
                score -= 30
            if fit.get("fit", 100) < 70:
                score -= 5
            scored.append((round(score, 1), r))
        scored.sort(key=lambda x: -x[0])
        return [(s, r) for s, r in scored[:size]]

    def squad_types(self, team_id: int) -> dict:
        groups = {"爬坡": 0, "冲刺": 0, "计时": 0, "石板": 0, "全能": 0}
        for r in self.roster(team_id):
            a = r["attrs"]
            vals = {"爬坡": a.get("mountain", 0) + a.get("hill", 0) + a.get("medium_mountain", 0),
                    "冲刺": a.get("sprint", 0) + a.get("acceleration", 0),
                    "计时": a.get("timetrial", 0) + a.get("prologue", 0),
                    "石板": a.get("cobble", 0) + a.get("resistance", 0),
                    "全能": a.get("plain", 0) + a.get("endurance", 0)}
            groups[max(vals, key=vals.get)] += 1
        return groups

    def squad_gaps(self, team_id: int, races_ahead: int = 8) -> list:
        needs = {}
        for d, nm, rid in self.next_races(team_id, races_ahead):
            w = self.race_profile(rid)["weights"]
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

    def radar(self, team_id: int) -> dict:
        roster = sorted(self.roster(team_id), key=lambda r: -r["ability"])[:8]
        out = {}
        for label, attrs in RADAR_KEYS:
            vals = [sum(r["attrs"].get(a, 0) for a in attrs) / len(attrs) for r in roster]
            out[label] = round(sum(vals) / len(vals), 1) if vals else 0
        return out

    def opponents(self, race_id: int, my_team: int, n: int = 4) -> list:
        rows = []
        for tid, score, rank in self.race_teams.get(race_id, []):
            if tid == my_team:
                continue
            name = self.teams.get(tid, {}).get("name", str(tid))
            roster = self.roster(tid)
            top = max(roster, key=lambda r: r["ability"]) if roster else None
            rows.append((score, name, top["first"] + " " + top["last"] if top else "-", len(roster)))
        rows.sort(key=lambda x: -x[0])
        return rows[:n]

    def tactics(self, race_id: int, my_team: int) -> dict:
        profile = self.race_profile(race_id)
        w = profile["weights"]
        if not w:
            return {"plan": "正常发挥", "roles": "", "note": "无地形数据"}
        main = max(w, key=w.get)
        my = next((s for tid, s, _ in self.race_teams.get(race_id, []) if tid == my_team), 0)
        field = [s for tid, s, _ in self.race_teams.get(race_id, []) if tid != my_team]
        my_rank = 1 + sum(1 for s in field if s > my) if field else 1
        n_teams = len(field) + 1
        lineup = self.lineup(my_team, race_id, 3)
        stars = "、".join(f"{r['first']} {r['last']}" for _, r in lineup)
        if main in ("mountain", "hill", "medium_mountain"):
            plan = "控场保黄衫" if my_rank <= 2 else ("主将进攻抢单站" if my_rank <= 5 else "突围争取曝光")
            role = "主将：" + stars
        elif main == "sprint":
            plan = "冲刺火车争胜" if my_rank <= 3 else "跟冲刺手抢位/突围攻单站"
            role = "冲刺手：" + stars
        elif main in ("timetrial", "prologue"):
            plan = "计时赛拼个人发挥"
            role = "计时主将：" + stars
        elif main == "cobble":
            plan = "石板路卡位保主将" if my_rank <= 3 else "积极突围/抢位"
            role = "石板主将：" + stars
        else:
            plan = "平路控场" if my_rank <= 3 else "跟车保存体力"
            role = "主将：" + stars
        return {"plan": plan, "roles": role, "note": f"车队实力排第 {my_rank}/{n_teams}"}

    def key_races(self, team_id: int, n: int = 8) -> list:
        """未来赛程中标记目标赛事：[(日期, 赛事, 是否目标, 地形)]"""
        obj_races = set()
        for r in self.roster(team_id):
            obj_races.update(self.objectives.get(r["id"], []))
        rows = []
        for d, nm, rid in self.next_races(team_id, n):
            prof = self.race_profile(rid)
            rows.append((d, nm, rid in obj_races, prof["name"]))
        return rows

    def wins(self) -> int:
        return sum(1 for stage, rank in self.stage_results if rank == 1)

    def challenges(self, team_id: int) -> list:
        ov = self.team_overview(team_id)
        fit = [self.fitness.get(r["id"], {}) for r in self.roster(team_id)]
        injured = sum(1 for f in fit if f.get("injury", 0) > 0 or f.get("days", 0) > 0)
        expiring = ov["expiring"]
        high_pot = sum(1 for r in self.roster(team_id)
                       if r["potential"] >= 6.0 and self.age(r["birth"]) <= 23)
        key = self.key_races(team_id, 20)
        key_count = sum(1 for _, _, flag, _ in key if flag)
        return [
            ("预算不超支", ov["wages"] <= ov["budget"] if ov["budget"] else False,
             f"{ov['wages']:,}/{ov['budget']:,} €/月"),
            ("阵容平均能力 ≥85", ov["avg_ability"] >= 85, f"当前 {ov['avg_ability']}"),
            ("全队无伤病", injured == 0, f"伤病 {injured} 人"),
            ("本赛季合同到期 ≤3", expiring <= 3, f"到期 {expiring} 人"),
            ("拥有潜力≥6.0 新星", high_pot >= 1, f"符合 {high_pot} 人"),
            ("目标赛事在赛程 ≥3", key_count >= 3, f"目标 {key_count} 场"),
            ("本赛季胜场 ≥5", self.wins() >= 5, f"胜场 {self.wins()}"),
        ]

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
        if rider.get("capital", 0) > 0:
            v = int(rider["capital"])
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
                out.append((YELLOW, f"{nm} 锐度低 {fit['fresh']:.0f}"))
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
        self.completed = load_json(CHAL_FILE, {})

        self.root = tk.Tk()
        self.root.title("派蒙 · 经理助手")
        self.root.configure(bg=BG)
        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", float(self.cfg.get("opacity", 1.0)) or 1.0)
        self.root.geometry(f"{int(400 * self.scale)}x{int(760 * self.scale)}+20+100")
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
        head = tk.Frame(self.root, bg=BG, padx=10, pady=4)
        head.pack(fill="x")
        tk.Label(head, text="✦ 派蒙 · 经理助手", fg=PINK, bg=BG, font=self.F(11, True)).pack(side="left")
        tk.Button(head, text="⚙", command=self.open_settings, bg=CARD, fg=DIM, relief="flat",
                  font=self.F(8)).pack(side="right")
        tk.Label(head, text="F10", fg=DIM, bg=BG, font=self.F(7)).pack(side="right", padx=4)

        bar = tk.Frame(self.root, bg=BG, padx=8)
        bar.pack(fill="x")
        self.team_var = tk.StringVar()
        self.team_box = ttk.Combobox(bar, textvariable=self.team_var, width=int(22 * self.scale), state="readonly")
        self.team_box.pack(side="left")
        self.team_box.bind("<<ComboboxSelected>>", lambda e: self.refresh())
        tk.Button(bar, text="刷新", command=lambda: self.reload(force=True), bg=CARD, fg=TEXT,
                  relief="flat", font=self.F(7)).pack(side="left", padx=3)
        tk.Button(bar, text="详细", command=self.open_detail, bg="#2d5a7a", fg="white",
                  relief="flat", font=self.F(7, True)).pack(side="left")

        wrap = tk.Frame(self.root, bg=BG)
        wrap.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(wrap, bg=BG, highlightthickness=0)
        vsb = ttk.Scrollbar(wrap, orient="vertical", command=self.canvas.yview)
        self.body = tk.Frame(self.canvas, bg=BG, padx=8, pady=2)
        self._body_id = self.canvas.create_window((0, 0), window=self.body, anchor="nw")
        self.canvas.configure(yscrollcommand=vsb.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        self.body.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self._body_id, width=e.width))
        self.canvas.bind_all("<MouseWheel>", lambda e: self.canvas.yview_scroll(int(-1 * (e.delta / 120)), "units"))
        self.labels: dict[str, tk.Label] = {}
        for key, title in SECTIONS:
            if not self.cfg.get("sections", {}).get(key, True):
                continue
            card = tk.Frame(self.body, bg=CARD, highlightbackground=EDGE, highlightthickness=1)
            card.pack(fill="x", pady=2)
            tk.Label(card, text=title, fg=BLUE, bg=CARD, font=self.F(8, True), anchor="w").pack(
                fill="x", padx=7, pady=(2, 0))
            lbl = tk.Label(card, text="", bg=CARD, fg=TEXT, justify="left", anchor="w", font=self.F(8))
            lbl.pack(fill="x", padx=7, pady=2)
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
        win.geometry("300x520+480+120")
        tk.Label(win, text="缩放", fg=TEXT, bg=BG, font=self.F(9, True)).pack(anchor="w", padx=10, pady=(8, 0))
        scale_var = tk.StringVar(value=str(self.cfg.get("scale", 1.0)))
        ttk.Combobox(win, textvariable=scale_var, values=["0.85", "1.0", "1.15", "1.3"],
                     state="readonly", width=10).pack(anchor="w", padx=10)
        tk.Label(win, text="透明度", fg=TEXT, bg=BG, font=self.F(9, True)).pack(anchor="w", padx=10, pady=(6, 0))
        op_var = tk.DoubleVar(value=float(self.cfg.get("opacity", 1.0)))
        tk.Scale(win, variable=op_var, from_=0.5, to=1.0, resolution=0.05, orient="horizontal",
                 bg=BG, fg=TEXT, highlightthickness=0, length=200).pack(anchor="w", padx=10)
        tk.Label(win, text="显示的板块", fg=TEXT, bg=BG, font=self.F(9, True)).pack(anchor="w", padx=10, pady=(6, 0))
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
            save_json(CFG_FILE, self.cfg)
            win.destroy()
            self._restart_ui()

        tk.Button(win, text="应用", command=apply_cfg, bg=GREEN, fg="#123", relief="flat",
                  font=self.F(9, True)).pack(pady=10)

    def _restart_ui(self) -> None:
        self.scale = float(self.cfg.get("scale", 1.0)) or 1.0
        self.root.attributes("-alpha", float(self.cfg.get("opacity", 1.0)) or 1.0)
        self.root.geometry(f"{int(400 * self.scale)}x{int(760 * self.scale)}")
        self._build()
        self.refresh()

    # ---------------------------------------------------------------- 数据
    def _load_pos(self) -> None:
        try:
            if POS_FILE.exists():
                p = json.loads(POS_FILE.read_text(encoding="utf-8"))
                self.root.geometry(f"+{int(p.get('x', 20))}+{int(p.get('y', 100))}")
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
        races = c.next_races(tid, 3)

        # 战术建议 + 对手分析 + 首发（基于下一场）
        if races:
            d, nm, rid = races[0]
            tac = c.tactics(rid, tid)
            if "tactics" in self.labels:
                self.set_text("tactics", f"{tac['plan']}\n{tac['roles']}\n{tac['note']}", YELLOW)
            if "opponents" in self.labels:
                ops = c.opponents(rid, tid, 4)
                lines = []
                for score, oname, star, cnt in ops:
                    lines.append(f"{oname[:18]:<18} 强度{score:5.1f}  主将 {star}")
                self.set_text("opponents", "\n".join(lines) if lines else "无对手数据", PINK)
            if "lineup" in self.labels:
                rowsu = c.lineup(tid, rid, 8)
                prof = c.race_profile(rid)
                lines = [f"{nm}（{prof['name']}）"]
                for score, r in rowsu:
                    fit = c.fitness.get(r["id"], {})
                    flag = "!" if fit.get("fit", 100) < 70 else " "
                    lines.append(f"{flag}{r['first']} {r['last']:<13} {score:5.1f}")
                self.set_text("lineup", "\n".join(lines), YELLOW)

        if "warnings" in self.labels:
            ws = c.warnings(tid)
            self.set_text("warnings", "\n".join(t for _, t in ws) if ws else "全队状态良好 ✓",
                          WARN if ws else GREEN)

        if "gaps" in self.labels:
            gaps = c.squad_gaps(tid)
            if gaps:
                txt = "\n".join(f"{g[0]}: 未来{g[1]}场 · 现有{g[2]}人 · {g[3]}" for g in gaps)
                self.set_text("gaps", txt, PINK)
            else:
                self.set_text("gaps", "阵容结构合理 ✓", GREEN)

        if "keyraces" in self.labels:
            rows = c.key_races(tid, 6)
            lines = []
            for d, nm2, is_obj, terrain in rows:
                mark = "★目标" if is_obj else "  "
                lines.append(f"{mark} {d // 10000}-{d // 100 % 100:02d}-{d % 100:02d} {nm2[:16]}（{terrain}）")
            self.set_text("keyraces", "\n".join(lines) if lines else "暂无赛程", BLUE)

        if "challenges" in self.labels:
            chs = c.challenges(tid)
            done = 0
            lines = []
            for name, ok, detail in chs:
                mark = "✓" if ok else "·"
                if ok:
                    done += 1
                lines.append(f"{mark} {name}（{detail}）")
            lines.append(f"完成 {done}/{len(chs)}")
            self.set_text("challenges", "\n".join(lines), GREEN if done == len(chs) else DIM)

        if "races" in self.labels:
            lines = []
            for d, nm2, rid2 in races:
                prof = c.race_profile(rid2)
                lines.append(f"{d // 10000}-{d // 100 % 100:02d}-{d % 100:02d} {nm2}（{prof['name'] or '?'}）")
            self.set_text("races", "\n".join(lines) if lines else "暂无赛程数据")

        if "contracts" in self.labels:
            lines = []
            for left, name, wage, ab, pt in c.expiring(tid)[:5]:
                mark = "⚠" if left <= 0 else ("!" if left == 1 else " ")
                lines.append(f"{mark} {name:<15} {left}年 {wage:,}€ {ab:.1f}")
            self.set_text("contracts", "\n".join(lines) if lines else "没有即将到期合同")

        if "talents" in self.labels:
            lines = []
            for r in c.talents(5):
                val = c.transfer_value(r)
                lines.append(f"{r['first']} {r['last']:<11} {c.age(r['birth'])}岁 "
                             f"{r['ability']:.1f}/{r['potential']:.2f} ~{val / 1e6:.2f}M")
            self.set_text("talents", "\n".join(lines) if lines else "暂无合适目标", GREEN)

        if "finance" in self.labels:
            fin = sorted(c.finance, key=lambda x: x["date"], reverse=True)[:3]
            self.set_text("finance", "\n".join(f"{f['date']} {f['value']:+,} {f['arg'][:10]}" for f in fin)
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
            ("本赛季胜场", c.wins()),
        ])

        if races:
            d, nm, rid = races[0]
            tac = c.tactics(rid, tid)
            rows = [(sc, f"{r['first']} {r['last']}", c.age(r["birth"]), r["ability"], r["potential"])
                    for sc, r in c.lineup(tid, rid, 10)]
            tree_tab(f"战术/首发（{nm[:8]}）", (("s", "适合度", 80), ("n", "车手", 200),
                                            ("a", "年龄", 60), ("ab", "能力", 70), ("pt", "潜力", 70)),
                     [(r[0], r[1], r[2], f"{r[3]:.1f}", f"{r[4]:.2f}") for r in rows])
            nb.nametowidget(nb.tabs()[-1]).pack_propagate(True)

        if races:
            d, nm, rid = races[0]
            tree_tab("对手分析", (("t", "车队", 220), ("s", "强度", 80), ("star", "主将", 180), ("n", "人数", 60)),
                     [(name, f"{score:.1f}", star, cnt) for score, name, star, cnt in c.opponents(rid, tid, 15)])

        tree_tab("赛程与目标", (("d", "日期", 100), ("n", "赛事", 300), ("t", "地形", 160), ("o", "目标", 80)),
                 [(f"{d // 10000}-{d // 100 % 100:02d}-{d % 100:02d}", nm, terrain, "★" if is_obj else "")
                  for d, nm, is_obj, terrain in c.key_races(tid, 15)])

        tree_tab("派蒙挑战", (("n", "挑战", 220), ("s", "状态", 80), ("d", "进度", 260)),
                 [(name, "✓ 完成" if ok else "未完成", detail) for name, ok, detail in c.challenges(tid)])

        tree_tab("阵容", (("n", "车手", 200), ("a", "年龄", 60), ("ab", "能力", 70), ("pt", "潜力", 70),
                          ("w", "月薪", 100), ("y", "合同", 110)),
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
                   c.teams.get(r["team"], {}).get("name", "")) for r in c.talents(60)])

        # 雷达图 canvas
        tab = tk.Frame(nb, bg="#ffffff")
        nb.add(tab, text="车队雷达图")
        cv = tk.Canvas(tab, bg="#ffffff", highlightthickness=0)
        cv.pack(fill="both", expand=True, padx=10, pady=10)
        tab.bind("<Configure>", lambda e: self._draw_radar(cv, c.radar(tid)))

        tree_tab("财务", (("d", "日期", 100), ("v", "金额", 140), ("a", "备注", 420)),
                 [(str(f["date"]), f"{f['value']:,}", f["arg"][:60])
                  for f in sorted(c.finance, key=lambda x: x["date"], reverse=True)[:200]])

    def _draw_radar(self, cv: tk.Canvas, data: dict) -> None:
        cv.delete("all")
        labels = list(data.keys())
        vals = [data[k] for k in labels]
        if not labels:
            return
        w = max(200, cv.winfo_width())
        h = max(200, cv.winfo_height())
        cx, cy = w // 2, h // 2
        r = min(w, h) // 2 - 60
        n = len(labels)
        import math
        for ring in (0.25, 0.5, 0.75, 1.0):
            pts = []
            for i in range(n):
                ang = -math.pi / 2 + 2 * math.pi * i / n
                pts.extend([cx + r * ring * math.cos(ang), cy + r * ring * math.sin(ang)])
            cv.create_polygon(*pts, outline="#c9d6e4", fill="")
        maxv = max(vals) if max(vals) > 0 else 1
        pts = []
        for i in range(n):
            ang = -math.pi / 2 + 2 * math.pi * i / n
            rr = r * (vals[i] / maxv)
            pts.extend([cx + rr * math.cos(ang), cy + rr * math.sin(ang)])
            lx = cx + (r + 26) * math.cos(ang)
            ly = cy + (r + 26) * math.sin(ang)
            cv.create_text(lx, ly, text=f"{labels[i]} {vals[i]:.0f}", fill="#33475b",
                           font=("Microsoft YaHei", 10))
        cv.create_polygon(*pts, fill="#7fb6e8", outline="#2d5a7a", width=2, stipple="gray25")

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
