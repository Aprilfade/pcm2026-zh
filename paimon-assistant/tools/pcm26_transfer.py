#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""个人模式转会期：读存档生成报价，选择后记录意向。

当前阶段：只读存档 + 生成报价 + 记录选择（不写存档，避免损坏）。
应用转会（写存档/内存）作为下一步单独启用。
"""
from __future__ import annotations

import json
import random
import sys
import time
from pathlib import Path

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
sys.path.insert(0, str(ROOT / "tools"))

STATE = ROOT / "build" / "career_transfer.json"


def _load():
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except Exception:
        return {"offers": [], "chosen": None, "history": []}


def _save(data):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def read_player(save_path=None):
    """读存档：玩家车队、工资、车队预算列表。"""
    from cdb import read_cdb
    from extract import table_columns
    import pcm2026_procyclist as P

    save = Path(save_path) if save_path else P.latest_procyclist_save()
    data = read_cdb(str(save))
    dp, cyc, idx, rid = P.procyclist_info(data)

    tcols = {c["name"]: c["values"] for c in table_columns(data, "DYN_team")}
    teams = {}
    for i in range(len(tcols["IDteam"])):
        tid = int(tcols["IDteam"][i])
        teams[tid] = {
            "name": tcols["gene_sz_name"][i],
            "budget": int(tcols.get("value_i_budget", [0] * len(tcols["IDteam"]))[i] or 0),
            "value": float(tcols.get("value_f_current_evaluation", [0] * len(tcols["IDteam"]))[i] or 0),
        }

    cur_team = int(cyc["fkIDteam"][idx]) if "fkIDteam" in cyc else 0
    ccols = {c["name"]: c["values"] for c in table_columns(data, "DYN_contract_cyclist")}
    fkc = [int(x) for x in ccols["fkIDcyclist"]]
    wage = 0          # €/月
    next_team = 0
    next_wage = 0
    for i, cid in enumerate(fkc):
        if cid != rid:
            continue
        team_i = int(ccols["fkIDteam"][i] or 0)
        w = int(ccols["finan_i_period_wage"][i] or 0)
        if team_i == cur_team and w:
            wage = w
        elif team_i and team_i != cur_team:
            next_team, next_wage = team_i, w

    return {
        "save": str(save),
        "rider_id": rid,
        "rider_name": f"{cyc.get('gene_sz_firstname', [''])[idx]} {cyc.get('gene_sz_lastname', [''])[idx]}".strip(),
        "team_id": cur_team,
        "team_name": teams.get(cur_team, {}).get("name", "?"),
        "wage": wage,
        "next_team_id": next_team,
        "next_team_name": teams.get(next_team, {}).get("name", "") if next_team else "",
        "next_wage": next_wage,
        "teams": teams,
    }


def make_offers(player, n=6, rng=None):
    """按车队预算生成报价。"""
    rng = rng or random.Random()
    teams = player["teams"]
    cur = player["team_id"]
    wage = player["wage"] or 100000
    # 工资按月（€/月）；车队预算按年，换算成可承受月薪
    nxt = player.get("next_team_id") or 0
    cands = [(tid, t) for tid, t in teams.items()
             if tid not in (cur, nxt) and t["budget"] > wage * 12 * 2 and t["name"]]
    cands.sort(key=lambda x: -x[1]["budget"])
    offers = []
    mults = [1.70, 1.55, 1.40, 1.25, 1.15, 1.05]
    for idx, (tid, t) in enumerate(cands[:n]):
        cap = max(100000, t["budget"] // 12 // 3)  # 预算可承受的月薪上限
        base = wage * mults[min(idx, len(mults) - 1)] * rng.uniform(0.96, 1.04)
        offer_wage = int(max(wage * 0.95, min(base, cap)) / 500) * 500
        years = rng.choice([2, 3, 3, 4])
        role = rng.choice(["主将", "副将", "自由人", "带新人"])
        bonus = int(offer_wage * rng.choice([2, 3, 4, 6]))
        offers.append({"team_id": tid, "team": t["name"], "wage": offer_wage,
                       "years": years, "role": role, "bonus": bonus})
    offers.sort(key=lambda o: -o["wage"])
    return offers


def ensure_offers(force=False):
    data = _load()
    if data.get("offers") and not force:
        return data
    player = read_player()
    blocked = player.get("next_team_name") or ""
    data = {
        "player": {k: player[k] for k in ("save", "rider_name", "team_name", "wage",
                                          "next_team_name", "next_wage")},
        "blocked": blocked,
        "offers": [] if blocked else make_offers(player),
        "chosen": None,
        "history": data.get("history", []),
        "generated": time.strftime("%Y-%m-%d %H:%M"),
    }
    _save(data)
    return data


def choose(offer):
    data = ensure_offers()
    data["chosen"] = offer
    data.setdefault("history", []).append({
        "time": time.strftime("%Y-%m-%d %H:%M"),
        "team": offer["team"], "wage": offer["wage"],
        "years": offer["years"], "role": offer["role"],
    })
    _save(data)
    return data


def reset():
    _save({"offers": [], "chosen": None, "history": []})


if __name__ == "__main__":
    d = ensure_offers(force=True)
    print(json.dumps(d, ensure_ascii=False, indent=1)[:2000])
