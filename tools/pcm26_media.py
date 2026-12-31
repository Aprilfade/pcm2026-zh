#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""媒体/粉丝经营：粉丝数、热度、社交事件。

- 赛后按名次涨粉
- 粉丝数影响赞助报价、表演赛出场费
- 随机社交事件（涨粉/翻车）
"""
from __future__ import annotations

import json
import random
import time
from pathlib import Path

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
STATE = ROOT / "build" / "career_media.json"

EVENTS_POS = [
    ("车队官方账号转发了你的赛后采访", 1200),
    ("骑行媒体给你做了专题", 800),
    ("粉丝在路边举了你的应援牌", 500),
]
EVENTS_NEG = [
    ("你在采访里说错话，被剪成梗", -900),
    ("有人拍到你在补给区扔水壶", -600),
    ("社交媒体上出现质疑你状态的声音", -400),
]


def _read() -> dict:
    try:
        d = json.loads(STATE.read_text(encoding="utf-8"))
    except Exception:
        d = {}
    d.setdefault("fans", 5000)
    d.setdefault("hype", 50)
    d.setdefault("events", [])
    return d


def _write(d: dict) -> None:
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def fans() -> int:
    return int(_read().get("fans", 0))


def multiplier() -> float:
    """粉丝带来的商业加成（1.0~1.8）。"""
    f = fans()
    return min(1.8, 1.0 + f / 60000.0)


def add_fans(n: int, reason: str = "") -> dict:
    d = _read()
    d["fans"] = max(0, int(d.get("fans", 0)) + int(n))
    if reason:
        d.setdefault("events", []).append({
            "time": time.strftime("%Y-%m-%d %H:%M"), "delta": int(n), "reason": reason,
        })
        d["events"] = d["events"][-50:]
    _write(d)
    return d


def on_race(rank, rng=random.Random()) -> dict:
    """赛后涨粉 + 可能触发社交事件，返回结果。"""
    if rank == 1:
        base = 4000
    elif rank is not None and rank <= 3:
        base = 2200
    elif rank is not None and rank <= 10:
        base = 900
    else:
        base = 250
    d = _read()
    gain = base
    msg = f"粉丝 +{gain}"
    d["fans"] = int(d.get("fans", 0)) + gain
    # 热度随成绩变化
    hype = int(d.get("hype", 50)) + (3 if rank and rank <= 3 else 0) - 1
    d["hype"] = max(0, min(100, hype))
    # 社交事件
    if rng.random() < 0.35:
        pool = EVENTS_POS if rng.random() < 0.65 else EVENTS_NEG
        text, delta = rng.choice(pool)
        d["fans"] = max(0, d["fans"] + delta)
        d.setdefault("events", []).append({
            "time": time.strftime("%Y-%m-%d %H:%M"), "delta": delta, "reason": text,
        })
        msg += f"；{text}（{delta:+d}）"
    d["events"] = d.get("events", [])[-50:]
    _write(d)
    return {"msg": msg, "fans": d["fans"], "hype": d["hype"]}


def on_choice(bold: bool) -> str:
    """采访选择对粉丝的影响：高调涨粉但掉车队关系（关系由 story 处理）。"""
    if bold:
        d = add_fans(700, "采访高调发言")
        return "采访高调：粉丝 +700"
    d = add_fans(150, "采访低调发言")
    return "采访低调：粉丝 +150"


def status() -> dict:
    d = _read()
    return {"fans": int(d.get("fans", 0)), "hype": int(d.get("hype", 50)),
            "multiplier": round(multiplier(), 2),
            "events": list(d.get("events", []))[-8:]}
