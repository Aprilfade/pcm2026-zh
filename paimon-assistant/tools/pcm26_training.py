#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""训练系统 v1：按比赛次数积累训练进度，转化为下一阶段的比赛加成。

- 每场比赛 = 1 次训练课
- 每 4 次训练课结算一次「训练成果」，生效 5 场
- 私人教练订阅（财务窗口）让每次训练课进度 +50%
- 不直接改存档属性，避免写坏；作为可叠加的比赛 buff
"""
from __future__ import annotations

import json
import time
from pathlib import Path

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
STATE = ROOT / "build" / "career_training.json"
PENDING = ROOT / "build" / "career_training_pending.json"
FINANCE = ROOT / "build" / "career_finance.json"

PLANS = {
    "hill": {"name": "爬坡训练", "desc": "体力上限 +1.5%，恢复 +1%（5 场）",
             "bonus": {"energy_max_pct": 1.5, "regen_pct": 1.0}},
    "sprint": {"name": "冲刺训练", "desc": "开场体力 +2%，体力上限 +1%（5 场）",
               "bonus": {"energy_pct": 2.0, "energy_max_pct": 1.0}},
    "endurance": {"name": "耐力训练", "desc": "恢复 +2%，体力上限 +1%（5 场）",
                  "bonus": {"regen_pct": 2.0, "energy_max_pct": 1.0}},
    "tt": {"name": "计时训练", "desc": "开场体力 +1.5%，体力上限 +1.5%（5 场）",
           "bonus": {"energy_pct": 1.5, "energy_max_pct": 1.5}},
    "recovery": {"name": "恢复周", "desc": "恢复 +3%，体力上限 +2%（5 场）",
                 "bonus": {"regen_pct": 3.0, "energy_max_pct": 2.0}},
}
SESSIONS_PER_BLOCK = 4
GAINS = {
    "hill": {"charac_i_mountain": 1, "charac_i_hill": 1},
    "sprint": {"charac_i_sprint": 1, "charac_i_acceleration": 1},
    "endurance": {"charac_i_endurance": 1, "charac_i_resistance": 1},
    "tt": {"charac_i_timetrial": 1, "charac_i_plain": 1},
    "recovery": {"charac_i_recuperation": 1, "charac_i_endurance": 1},
}
BUFF_RACES = 5


def _read(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def state() -> dict:
    d = _read(STATE, {})
    d.setdefault("plan", "hill")
    d.setdefault("sessions", 0)
    d.setdefault("buff", {})
    d.setdefault("history", [])
    return d


def coach() -> bool:
    return bool(_read(FINANCE, {}).get("coach"))


def choose(plan: str) -> dict:
    d = state()
    if plan in PLANS:
        d["plan"] = plan
        _write(STATE, d)
    return d


def active_buff() -> dict:
    """返回当前生效的训练成果（剩 0 场则无）。"""
    d = state()
    b = d.get("buff") or {}
    if b.get("races_left", 0) > 0:
        return b
    return {}


def bonus() -> dict:
    b = active_buff()
    out = {"energy_max_pct": 0.0, "energy_pct": 0.0, "regen_pct": 0.0}
    for k, v in (b.get("bonus") or {}).items():
        out[k] = out.get(k, 0.0) + float(v)
    return out


def on_race(rank=None) -> dict:
    """每场比赛结束调用：推进训练进度，可能结算训练成果。"""
    d = state()
    step = 1.5 if coach() else 1.0
    d["sessions"] = float(d.get("sessions", 0)) + step
    msg = ""
    if d["sessions"] >= SESSIONS_PER_BLOCK:
        d["sessions"] = 0.0
        plan = d.get("plan", "hill")
        p = PLANS.get(plan, PLANS["hill"])
        d["buff"] = {"plan": plan, "name": p["name"], "bonus": dict(p["bonus"]),
                     "races_left": BUFF_RACES, "time": time.strftime("%Y-%m-%d %H:%M")}
        gains = dict(GAINS.get(plan, {}))
        pend = _read(PENDING, {})
        for k, v in gains.items():
            pend[k] = int(pend.get(k, 0)) + int(v)
        _write(PENDING, pend)
        msg = f"训练成果：{p['name']}生效（{p['desc']}），属性成长待游戏退出后写入"
    b = active_buff()
    if b:
        b["races_left"] = max(0, int(b.get("races_left", 0)) - 1)
        d["buff"] = b if b["races_left"] > 0 else {}
    d.setdefault("history", []).append({
        "time": time.strftime("%Y-%m-%d %H:%M"), "rank": rank,
        "sessions": round(float(d.get("sessions", 0)), 1), "msg": msg,
    })
    d["history"] = d["history"][-60:]
    _write(STATE, d)
    return d


def pending() -> dict:
    return _read(PENDING, {})


def clear_pending() -> None:
    _write(PENDING, {})


def status() -> dict:
    d = state()
    p = PLANS.get(d.get("plan", "hill"), PLANS["hill"])
    return {"plan": d.get("plan"), "plan_name": p["name"], "desc": p["desc"],
            "sessions": round(float(d.get("sessions", 0)), 1),
            "need": SESSIONS_PER_BLOCK, "coach": coach(),
            "buff": active_buff()}
