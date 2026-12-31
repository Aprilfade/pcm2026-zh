#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""能力雷达：玩家 vs 宿敌 vs 上赛季快照。"""
from __future__ import annotations

import json
import time
from pathlib import Path
import sys

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
sys.path.insert(0, str(ROOT / "tools"))
import pcm26_attributes as AT  # noqa: E402

HISTORY = ROOT / "build" / "attr_history.json"

AXES = [
    ("平路", "charac_i_plain"),
    ("爬坡", "charac_i_mountain"),
    ("丘陵", "charac_i_hill"),
    ("冲刺", "charac_i_sprint"),
    ("计时", "charac_i_timetrial"),
    ("耐力", "charac_i_endurance"),
]


def values(attrs: dict) -> list:
    return [int(attrs.get(k, 0)) for _, k in AXES]


def _read() -> list:
    try:
        d = json.loads(HISTORY.read_text(encoding="utf-8"))
        return d if isinstance(d, list) else []
    except Exception:
        return []


def save_snapshot(attrs: dict) -> list:
    d = _read()
    d.append({"time": time.strftime("%Y-%m-%d %H:%M"), "values": values(attrs)})
    d = d[-24:]
    HISTORY.parent.mkdir(parents=True, exist_ok=True)
    HISTORY.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    return d


def last_snapshot() -> list | None:
    d = _read()
    return d[-1] if d else None


def gather(player_rid: int, rival_rid: int | None) -> dict:
    p = AT.read_for(player_rid) or AT.read_attributes()
    out = {"player": values(p["attrs"]), "rival": None, "prev": None,
           "rival_name": "", "player_raw": p["attrs"]}
    if rival_rid:
        r = AT.read_for(rival_rid)
        if r:
            out["rival"] = values(r["attrs"])
    prev = last_snapshot()
    if prev:
        out["prev"] = prev.get("values")
        out["prev_time"] = prev.get("time")
    return out
