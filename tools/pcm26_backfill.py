#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""补录一场比赛：把漏记的成绩折算成助手侧的成长/媒体/剧情/历史。"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
sys.path.insert(0, str(ROOT / "tools"))


def backfill(rank: int | None, passed: int = 0, plan: str | None = None) -> dict:
    out = {"steps": []}
    metrics = {"rank": rank, "passed": int(passed), "energy_min": None}

    try:
        import pcm26_growth as G
        if plan is None:
            try:
                import pcm26_training as T
                plan = (T.state() or {}).get("plan")
            except Exception:
                plan = None
        r = G.add_race(rank, passed, plan)
        out["growth"] = r
        out["steps"].append(f"成长 +{r.get('gain', 0)} XP（Lv.{r.get('level')}）")
    except Exception as e:
        out["steps"].append(f"成长失败：{e}")

    try:
        import pcm26_media as M
        md = M.on_race(rank)
        out["steps"].append("媒体：" + (md.get("msg") or ""))
    except Exception as e:
        out["steps"].append(f"媒体失败：{e}")

    try:
        import pcm26_cards as C
        pts = C.award(rank if rank else 99, True)
        out["steps"].append(f"车队积分 +{pts}")
    except Exception as e:
        out["steps"].append(f"积分失败：{e}")

    try:
        import pcm26_training as T
        tr = T.on_race(rank)
        msg = (tr.get("history") or [{}])[-1].get("msg") if tr.get("history") else ""
        if msg:
            out["steps"].append("训练：" + msg)
    except Exception as e:
        out["steps"].append(f"训练失败：{e}")

    # 把采访卡排队，下一场结束弹
    try:
        import pcm26_story as S
        st = S.load_state()
        st.pop("postponed", None)
        card = S.pick_card(st, metrics)
        if card:
            st.setdefault("postponed", []).append(card)
            S.save_state(st)
            out["steps"].append("采访卡已排队（下一场结束弹出）")
    except Exception as e:
        out["steps"].append(f"剧情跳过：{e}")

    # 写进比赛历史
    try:
        hist_path = ROOT / "build" / "race_history.json"
        hist = []
        if hist_path.exists():
            try:
                hist = json.loads(hist_path.read_text(encoding="utf-8"))
            except Exception:
                hist = []
        hist.append({
            "time": time.strftime("%Y-%m-%d %H:%M"),
            "backfilled": True,
            "rank": rank,
            "passed": int(passed),
            "challenges": [{"name": f"补录挑战 {i+1}", "ok": i < int(passed)} for i in range(3)],
        })
        hist_path.write_text(json.dumps(hist[-200:], ensure_ascii=False, indent=1), encoding="utf-8")
        out["steps"].append("已写入比赛历史")
    except Exception as e:
        out["steps"].append(f"历史写入失败：{e}")

    return out


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--rank", type=int, default=None)
    ap.add_argument("--passed", type=int, default=0)
    ap.add_argument("--plan", default=None)
    a = ap.parse_args()
    r = backfill(a.rank, a.passed, a.plan)
    for s in r["steps"]:
        print("-", s)
