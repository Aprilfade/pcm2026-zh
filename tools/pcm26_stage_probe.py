#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""比赛内诊断：识别当前舞台 .cds，并用内存爬坡表校准距离单位。

用法：python tools/pcm26_stage_probe.py
"""
from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "build"))

import pcm2026_race_hud as H  # noqa: E402
import pcm26_stage_profile as SP  # noqa: E402


def qword(m, addr):
    r = m.rd(addr, 8)
    return struct.unpack("<Q", r)[0] if len(r) == 8 else 0


def f32(m, addr):
    r = m.rd(addr, 4)
    return struct.unpack("<f", r)[0] if len(r) == 4 else None


def climb_table(m, race):
    out = []
    try:
        climbs = qword(m, race + 0x8D8)
        if not (0x10000 < climbs < 0x7FFFFFFFFFFF):
            return out
        beg = qword(m, climbs + 0x1B8)
        end = qword(m, climbs + 0x1C0)
        n = max(0, min((end - beg) // 20, 300)) if end > beg else 0
        raw = m.rd(beg, n * 20)
        for i in range(n):
            vals = struct.unpack_from("<5f", raw, i * 20)
            out.append(tuple(round(v, 2) for v in vals))
    except Exception:
        pass
    return out


def score_candidate(prof, name, climbs):
    p = prof.profiles.get(name)
    if not p or not p.get("d"):
        return []
    dists = p["d"]
    elevs = p["e"]
    results = []
    for scale in (1.0, 10.0):
        errs = []
        pairs = []
        for start, end, length, gain, avg in climbs[:8]:
            i = int(start / scale)
            j = int(end / scale)
            if 0 <= i < j < len(elevs):
                pg = elevs[j] - elevs[i]
                errs.append(abs(pg - gain))
                pairs.append((round(start, 0), round(gain, 1), round(pg, 1)))
        if errs:
            results.append((sum(errs) / len(errs), scale, pairs))
    results.sort()
    return results


def main() -> None:
    info = H.game_info()
    if not info:
        print("游戏未运行")
        return
    pid, base = info
    m = H.Mem(pid)
    try:
        st = json.loads(H.POWER_STATE.read_text(encoding="utf-8"))
        ptr = qword(m, base + int(st["slot2"], 16))
    except Exception as e:
        print("读玩家指针失败:", e)
        return
    dist = f32(m, ptr + 0x2C0)
    speed = f32(m, ptr + 0x2BC)
    race = qword(m, base + 0xDF51D0) or qword(m, base + 0xDF3858)
    print(f"player={hex(ptr)} dist={dist} speed={speed} race={hex(race)}")
    if not dist:
        print("不在比赛中（没有车手数据）")
        return

    prof = SP.shared()
    cands = prof.find_candidates(m, race)
    print("候选舞台:", cands[:20])
    climbs = climb_table(m, race)
    print("内存爬坡表:", len(climbs))
    for c in climbs[:10]:
        print("   ", c)

    scored = []
    for name in cands:
        for avg_err, scale, pairs in score_candidate(prof, name, climbs):
            scored.append((avg_err, scale, name, pairs))
    scored.sort()
    print("\n候选评分（误差越小越可能）:")
    for avg_err, scale, name, pairs in scored[:8]:
        print(f"  {name} scale=x{scale:.0f} 平均误差={avg_err:.1f}m  样本={pairs[:3]}")

    if scored:
        best = scored[0]
        print("\n>>> 推断舞台:", best[2], " 距离单位系数:", best[1])
        print("    实时坡度:", round(prof.slope_at(best[2], dist / best[1]) or 0, 2), "%")


if __name__ == "__main__":
    main()
