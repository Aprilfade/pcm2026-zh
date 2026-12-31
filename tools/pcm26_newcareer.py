#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""新档初始化：把助手侧的个人模式进度重置为初始值（先自动备份）。"""
from __future__ import annotations

import json
import shutil
import time
from pathlib import Path

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
BUILD = ROOT / "build"

DEFAULTS = {
    "procyclist_wallet.json": {"balance": 0, "last_date": 0, "log": []},
    "career_story.json": {
        "popularity": 0, "team_relation": 0, "pending": None,
        "history": [], "postponed": [], "rival": None, "role": "主将",
    },
    "career_finance.json": {"coach": False, "camp": False},
    "career_media.json": {"fans": 0, "hype": 0, "events": []},
    "career_training.json": {"plan": "endurance", "sessions": 0, "buff": None},
    "career_training_pending.json": {},
    "career_transfer.json": {},
    "career_cards.json": {"points": 0, "race": "", "used": [], "history": []},
    "race_history.json": [],
    "race_report.json": {},
    "attr_history.json": [],
    "agent_state.json": {},
    "career_growth.json": {
        "xp": 0, "level": 1, "sp": 0,
        "skills": {"sprint": 0, "climb": 0, "endurance": 0, "recovery": 0, "tactics": 0},
        "plan_xp": {"hill": 0, "sprint": 0, "endurance": 0, "tt": 0, "recovery": 0},
        "attr_pending": {}, "races": 0, "alien_level": 0, "alien_xp": 0,
    },
}


def reset(dry_run: bool = False) -> dict:
    stamp = time.strftime("%Y%m%d_%H%M%S")
    backup = BUILD / f"backup_newcareer_{stamp}"
    backup.mkdir(parents=True, exist_ok=True)
    done = []
    for name, default in DEFAULTS.items():
        p = BUILD / name
        if p.exists() and not dry_run:
            try:
                shutil.copy2(p, backup / name)
            except Exception:
                pass
        if not dry_run:
            p.write_text(json.dumps(default, ensure_ascii=False, indent=1), encoding="utf-8")
        done.append(name)
    return {"backup": str(backup), "files": done, "dry_run": dry_run}


if __name__ == "__main__":
    r = reset()
    print("已备份到:", r["backup"])
    print("已重置:", ", ".join(r["files"]))
