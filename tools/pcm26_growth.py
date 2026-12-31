#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""个人模式成长系统：经验/等级/技能点 + 训练积累的属性成长点。"""
from __future__ import annotations

import json
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
STATE = ROOT / "build" / "career_growth.json"
sys.path.insert(0, str(ROOT / "tools"))

SKILLS = {
    "sprint": "冲刺", "climb": "爬坡", "endurance": "耐力",
    "recovery": "恢复", "tactics": "战术",
}
SKILL_MAX = 5

PLAN_ATTR = {
    "hill": "charac_i_hill", "sprint": "charac_i_sprint",
    "endurance": "charac_i_endurance", "tt": "charac_i_timetrial",
    "recovery": "charac_i_recuperation",
}
ATTR_LABEL = {
    "charac_i_hill": "丘陵", "charac_i_sprint": "冲刺",
    "charac_i_endurance": "耐力", "charac_i_timetrial": "计时",
    "charac_i_recuperation": "恢复", "charac_i_mountain": "爬坡",
    "charac_i_plain": "平路", "charac_i_resistance": "抗疲劳",
    "charac_i_acceleration": "加速",
}

DEFAULT = {
    "xp": 0, "level": 1, "sp": 0,
    "skills": {k: 0 for k in SKILLS},
    "plan_xp": {k: 0 for k in ("hill", "sprint", "endurance", "tt", "recovery")},
    "attr_pending": {},
    "races": 0,
    "alien_level": 0,
    "alien_xp": 0,
}

ALIEN_LEVEL_REQ = 12      # 达到 12 级解锁外星人
ALIEN_SKILL_REQ = 2       # 且五项技能都至少 2 级
ALIEN_XP_PER_LEVEL = 600  # 每 600 XP 升一档
ALIEN_MAX = 10


def alien_unlocked(d: dict) -> bool:
    if int(d.get("level", 1)) < ALIEN_LEVEL_REQ:
        return False
    return all(int(v) >= ALIEN_SKILL_REQ for v in (d.get("skills") or {}).values())


def _load() -> dict:
    try:
        d = json.loads(STATE.read_text(encoding="utf-8"))
        for k, v in DEFAULT.items():
            d.setdefault(k, json.loads(json.dumps(v)))
        return d
    except Exception:
        return json.loads(json.dumps(DEFAULT))


def _save(d: dict) -> None:
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def xp_next(level: int) -> int:
    return 120 + (level - 1) * 90


def add_race(rank=None, passed: int = 0, plan: str | None = None) -> dict:
    d = _load()
    gain = 10 + int(passed or 0) * 10
    if rank == 1:
        gain += 60
    elif rank and rank <= 3:
        gain += 40
    elif rank and rank <= 10:
        gain += 25
    elif rank and rank <= 30:
        gain += 15
    d["xp"] += gain
    d["races"] += 1
    levels = 0
    while d["xp"] >= xp_next(d["level"]):
        d["xp"] -= xp_next(d["level"])
        d["level"] += 1
        d["sp"] += 1
        levels += 1
    pending = 0
    alien_up = 0
    if alien_unlocked(d) and d.get("alien_level", 0) < ALIEN_MAX:
        d["alien_xp"] = d.get("alien_xp", 0) + gain
        while d["alien_xp"] >= ALIEN_XP_PER_LEVEL and d["alien_level"] < ALIEN_MAX:
            d["alien_xp"] -= ALIEN_XP_PER_LEVEL
            d["alien_level"] += 1
            alien_up += 1
    if plan in d["plan_xp"]:
        d["plan_xp"][plan] += 1
        attr = PLAN_ATTR.get(plan)
        if attr and d["plan_xp"][plan] % 3 == 0:
            d["attr_pending"][attr] = d["attr_pending"].get(attr, 0) + 1
            pending = 1
    _save(d)
    return {"gain": gain, "levels": levels, "level": d["level"],
            "sp": d["sp"], "attr_pending": pending, "plan": plan,
            "alien_up": alien_up, "alien_level": d.get("alien_level", 0)}


def buy(skill: str) -> dict:
    d = _load()
    if skill not in SKILLS:
        return {"ok": False, "msg": "未知技能"}
    if d["skills"].get(skill, 0) >= SKILL_MAX:
        return {"ok": False, "msg": f"{SKILLS[skill]}已满级"}
    if d["sp"] <= 0:
        return {"ok": False, "msg": "技能点不足"}
    d["skills"][skill] = d["skills"].get(skill, 0) + 1
    d["sp"] -= 1
    _save(d)
    return {"ok": True, "msg": f"{SKILLS[skill]}升到 {d['skills'][skill]} 级"}


def bonus() -> dict:
    d = _load()
    s = d["skills"]
    out = {"energy_pct": 0.0, "energy_max_pct": 0.0, "regen_pct": 0.0}
    out["energy_pct"] += s.get("sprint", 0) * 0.6 + s.get("tactics", 0) * 0.3
    out["energy_max_pct"] += s.get("climb", 0) * 0.5 + s.get("endurance", 0) * 0.4
    out["regen_pct"] += s.get("recovery", 0) * 0.8 + s.get("endurance", 0) * 0.4
    alien = int(d.get("alien_level", 0) or 0)
    if alien:
        extra = 0.0
        if alien >= 3:
            extra += 5.0
        if alien >= 6:
            extra += 5.0
        if alien >= 10:
            extra += 10.0
        val = alien * 2.5 + extra
        out["energy_pct"] += val
        out["energy_max_pct"] += val
        out["regen_pct"] += val
    return out


def attr_pending() -> dict:
    return _load().get("attr_pending") or {}


def apply_attr_points() -> dict:
    d = _load()
    pend = {k: v for k, v in (d.get("attr_pending") or {}).items() if v > 0}
    if not pend:
        return {"ok": False, "msg": "没有可加的属性点"}
    try:
        import pcm26_attributes as A
        import pcm2026_procyclist as P
        _running = False
        try:
            import subprocess as _sp
            _out = _sp.run(["tasklist", "/FI", "IMAGENAME eq PCM-Win64-Shipping.exe", "/NH"],
                           capture_output=True, text=True, timeout=10).stdout
            _running = "PCM-Win64-Shipping" in _out
        except Exception:
            _running = False
        if _running:
            return {"ok": False, "msg": "请先完全退出游戏再属性加点（避免写坏内存）"}
        # 优先使用 Recon 写下的当前存档，避免两边读的不是同一个档
        save = None
        try:
            import json as _json
            _active = ROOT / "build" / "active_save.json"
            if _active.exists():
                _p = Path(_json.loads(_active.read_text(encoding="utf-8")).get("path") or "")
                if _p.is_file():
                    save = _p
        except Exception:
            save = None
        if save is None:
            cands = [q for q in P.SAVE_DIR.glob("*.cdb") if not q.name.startswith("Career_")]
            if not cands:
                return {"ok": False, "msg": "找不到生涯存档"}
            save = max(cands, key=lambda q: q.stat().st_mtime)
        bak = ROOT / "build" / f"backup_growth_{time.strftime('%Y%m%d_%H%M%S')}" / Path(save).name
        bak.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(save, bak)
        res = A.apply_updates(pend, save_path=save)
        applied = res.get("applied") or {}
        for k in applied:
            d["attr_pending"].pop(k, None)
        _save(d)
        names = "、".join(f"{ATTR_LABEL.get(k, k)}+{v}" for k, v in applied.items())
        try:
            import pcm26_audit as _a
            _a.log("growth_attr", f"{names or '无'} → {Path(save).name}")
        except Exception:
            pass
        return {"ok": True, "msg": names or "没有写入任何属性", "backup": str(bak)}
    except Exception as e:
        return {"ok": False, "msg": f"写入失败：{e}"}


def status() -> dict:
    d = _load()
    return {
        "level": d["level"], "xp": d["xp"], "xp_next": xp_next(d["level"]),
        "sp": d["sp"], "skills": {SKILLS[k]: v for k, v in d["skills"].items()},
        "attr_pending": {ATTR_LABEL.get(k, k): v for k, v in (d.get("attr_pending") or {}).items()},
        "plan_xp": d["plan_xp"], "races": d["races"],
        "alien_level": d.get("alien_level", 0), "alien_xp": d.get("alien_xp", 0),
        "alien_next": ALIEN_XP_PER_LEVEL, "alien_unlocked": alien_unlocked(d),
        "alien_max": ALIEN_MAX, "alien_level_req": ALIEN_LEVEL_REQ,
        "alien_skill_req": ALIEN_SKILL_REQ,
        "alien_skill_ok": all(int(v) >= ALIEN_SKILL_REQ for v in (d.get("skills") or {}).values()),
    }


if __name__ == "__main__":
    print(json.dumps(status(), ensure_ascii=False, indent=1))
