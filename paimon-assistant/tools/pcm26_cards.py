#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""车队战术卡 + 车队积分（个人模式深度机制）。

每场比赛最多用 2 张卡，消耗积分；积分靠比赛成绩赚。
效果通过写车手体力实现（游戏线程外的内存写入，已验证可行）。
"""
from __future__ import annotations

import json
import time
from pathlib import Path

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
STATE = ROOT / "build" / "career_cards.json"

CARDS = {
    "supply": {"name": "补给车", "cost": 2, "desc": "全队 +15% 体力"},
    "air": {"name": "空中支援", "cost": 3, "desc": "全队体力上限 +5%，并回复 25%"},
    "radio": {"name": "无线电干扰", "cost": 3, "desc": "对手体力 -5%"},
    "intervene": {"name": "突围干预", "cost": 2, "desc": "改写突围车手的 AI 战术"},
}
LIMIT_PER_RACE = 2


def _state() -> dict:
    try:
        d = json.loads(STATE.read_text(encoding="utf-8"))
    except Exception:
        d = {}
    d.setdefault("points", 5)
    d.setdefault("race", "")
    d.setdefault("used", [])
    d.setdefault("history", [])
    return d


def _save(d: dict) -> None:
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def points() -> int:
    return int(_state().get("points", 0))


def begin_race(race_key: str) -> None:
    d = _state()
    if d.get("race") != race_key:
        d["race"] = race_key
        d["used"] = []
        _save(d)


def can_use(card: str) -> tuple[bool, str]:
    d = _state()
    c = CARDS.get(card)
    if not c:
        return False, "没有这张卡"
    if len(d.get("used", [])) >= LIMIT_PER_RACE:
        return False, f"本场已用 {LIMIT_PER_RACE} 张卡"
    if d.get("points", 0) < c["cost"]:
        return False, f"积分不够（需要 {c['cost']}）"
    return True, ""


def use(card: str) -> tuple[bool, str]:
    d = _state()
    ok, msg = can_use(card)
    if not ok:
        return False, msg
    c = CARDS[card]
    d["points"] = int(d.get("points", 0)) - c["cost"]
    d.setdefault("used", []).append(card)
    d.setdefault("history", []).append({
        "time": time.strftime("%Y-%m-%d %H:%M"), "card": card, "cost": c["cost"],
    })
    _save(d)
    return True, f"使用「{c['name']}」：{c['desc']}（剩 {d['points']} 积分）"


def award(rank, finished: bool = True) -> int:
    """赛后按名次发积分，返回获得的积分。"""
    if not finished:
        return 0
    if rank is None:
        gained = 1
    elif rank == 1:
        gained = 5
    elif rank <= 3:
        gained = 3
    elif rank <= 10:
        gained = 2
    else:
        gained = 1
    d = _state()
    d["points"] = int(d.get("points", 0)) + gained
    _save(d)
    return gained


def status() -> dict:
    d = _state()
    return {"points": int(d.get("points", 0)),
            "used": list(d.get("used", [])),
            "left": LIMIT_PER_RACE - len(d.get("used", []))}
