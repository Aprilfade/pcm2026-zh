#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""记录我方车手对象内存字段，用于定位游戏内「战术指令」字段。

用法：比赛进行中运行，然后手动给车手下一个指令（进攻/保护/领骑…），
记录的文件用于对比指令前后的内存变化，从而找到指令字段和取值。

输出：build/order_probe.jsonl（每 0.5s 一行）
"""
from __future__ import annotations

import json
import struct
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import pcm2026_manager_assist as MA                          # noqa: E402
import pcm2026_manager_race as MR                            # noqa: E402

OUT = ROOT / "build" / "order_probe.jsonl"
GLOBAL_SERVER = 0xDF51D0
ID_OFF = 0x3E8
FIELD_SIZE = 0x800


def main() -> None:
    career = MA.Career(MA.latest_save())
    roster = {r["id"]: f"{r['first']} {r['last']}" for r in career.roster(career.player_team)}
    print("监控车队:", career.teams.get(career.player_team, {}).get("name"), "车手:", len(roster))
    proc = MR.Proc()
    OUT.write_text("", encoding="utf-8")
    print("开始记录，请现在手动下达一个战术指令（例如让一个车手进攻）…")
    n = 0
    t0 = time.time()
    while time.time() - t0 < 300:
        if not proc.refresh():
            time.sleep(0.5)
            continue
        race = MR.u64(proc, proc.base + GLOBAL_SERVER)
        if not (0x10000 < race < 0x7FFFFFFFFFFF):
            time.sleep(0.5)
            continue
        # 找全场数组（沿用实时面板逻辑）
        arr = None
        for off in range(0, 0x40000, 0x1000):
            raw = proc.rd(race + off, 0x1000)
            if len(raw) != 0x1000:
                continue
            i = 0
            while i < 0x1000 - 8:
                q = struct.unpack_from("<Q", raw, i)[0]
                if not (0x10000 < q < 0x7FFFFFFFFFFF):
                    i += 8
                    continue
                rid = MR.u16(proc, q + ID_OFF)
                if not (1 <= rid <= 60000):
                    i += 8
                    continue
                start = i
                cnt = 0
                while i < 0x1000 - 8:
                    q2 = struct.unpack_from("<Q", raw, i)[0]
                    rid2 = MR.u16(proc, q2 + ID_OFF) if 0x10000 < q2 < 0x7FFFFFFFFFFF else 0
                    if not (1 <= rid2 <= 60000):
                        break
                    cnt += 1
                    i += 8
                if cnt >= 20:
                    arr = (off + start, cnt)
                    break
                i = max(i, start + 8)
            if arr:
                break
        if not arr:
            time.sleep(0.5)
            continue
        sample = {"t": round(time.time() - t0, 2), "riders": {}}
        for i in range(arr[1] + 10):
            ptr = MR.u64(proc, race + arr[0] + i * 8)
            if not (0x10000 < ptr < 0x7FFFFFFFFFFF):
                break
            rid = MR.u16(proc, ptr + ID_OFF)
            if rid not in roster:
                continue
            raw = proc.rd(ptr, FIELD_SIZE)
            if len(raw) != FIELD_SIZE:
                continue
            ints = list(struct.unpack("<%dI" % (FIELD_SIZE // 4), raw))
            sample["riders"][str(rid)] = ints
        if sample["riders"]:
            with open(OUT, "a", encoding="utf-8") as f:
                f.write(json.dumps(sample) + "\n")
            n += 1
        time.sleep(0.5)
    print(f"记录结束：{n} 条 -> {OUT}")


if __name__ == "__main__":
    main()
