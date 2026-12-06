#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PCM26 经理模式 · 派蒙自动战术（AI 大战 AI）

原理（已逆向验证）：
- 服务端比赛对象 → 车手数组 → 车手对象
- 车手对象 +0x3E8 = 车手 ID，+0x2C0 = 距离，+0x2BC = 速度，+0x4B4 = 功率，+0x490→physio 体力
- 车手对象 +0x3A8 = 战术指令（实测 0 = 正常/自由，1 = 进攻，2 = 跟车/等待）

本工具每 0.2 秒读取全场状态，自动给我方车手下达指令：
- 默认全队正常（0）
- 落后领先集团 >80m 时，派能力最强的 3 人追击（进攻指令）
- 主将处于领先集团、剩余 <3km、体力充足 → 主将进攻（1）
- 最后 1km → 体力充足的车手全部进攻（1）
- 体力 <25% 的车手跟车/休息（2）

用法：比赛进行中运行（可配合实时战术面板一起开）
按 Ctrl+C 结束。日志写到 build/auto_ds_log.csv
"""
from __future__ import annotations

import ctypes
import struct
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import pcm2026_manager_assist as MA                          # noqa: E402
import pcm2026_manager_race as MR                            # noqa: E402

LOG = ROOT / "build" / "auto_ds_log.csv"
ORDER_OFF = 0x3A8
# 实测：0 = 正常/自由，1 = 进攻，2 = 跟车/等待（会坐起来掉位置）
ATTACK, NORMAL, SAVE = 1, 0, 2


class AutoDS:
    def __init__(self) -> None:
        self.career = MA.Career(MA.latest_save())
        self.roster = {r["id"]: r for r in self.career.roster(self.career.player_team)}
        self.proc = MR.Proc()
        self.best = max(self.roster, key=lambda k: self.roster[k]["ability"])
        LOG.write_text("t,rider,order,rank,gap_m,energy\n", encoding="utf-8")
        print(f"车队: {self.career.teams.get(self.career.player_team, {}).get('name')}")
        print(f"主将: {self.roster[self.best]['first']} {self.roster[self.best]['last']}")

    def write(self, ptr: int, order: int) -> bool:
        g = ctypes.c_size_t(0)
        buf = ctypes.create_string_buffer(struct.pack("<I", order), 4)
        return bool(self.proc.k32.WriteProcessMemory(
            self.proc.h, ctypes.c_void_p(ptr + ORDER_OFF), buf, 4, ctypes.byref(g)))

    def scan(self):
        p = self.proc
        if not p.refresh():
            return None
        race = MR.u64(p, p.base + 0xDF51D0)
        if not (0x10000 < race < 0x7FFFFFFFFFFF):
            return None
        arr = None
        for off in range(0, 0x40000, 0x1000):
            raw = p.rd(race + off, 0x1000)
            if len(raw) != 0x1000:
                continue
            i = 0
            while i < 0x1000 - 8:
                q = struct.unpack_from("<Q", raw, i)[0]
                if not (0x10000 < q < 0x7FFFFFFFFFFF):
                    i += 8
                    continue
                rid = MR.u16(p, q + 0x3E8)
                if not (1 <= rid <= 60000):
                    i += 8
                    continue
                st = i
                cnt = 0
                while i < 0x1000 - 8:
                    q2 = struct.unpack_from("<Q", raw, i)[0]
                    rid2 = MR.u16(p, q2 + 0x3E8) if 0x10000 < q2 < 0x7FFFFFFFFFFF else 0
                    if not (1 <= rid2 <= 60000):
                        break
                    cnt += 1
                    i += 8
                if cnt >= 20:
                    arr = (off + st, cnt)
                    break
                i = max(i, st + 8)
            if arr:
                break
        if not arr:
            return None
        spline = MR.u64(p, p.base + MR.GLOBAL_SPLINE)
        total = MR.f32(p, spline + MR.SPLINE_LENGTH_OFF) if 0x10000 < spline < 0x7FFFFFFFFFFF else None
        race_id = MR.u32(p, race + MR.RACE_ID_OFF) or None
        field = []
        for i in range(arr[1] + 10):
            ptr = MR.u64(p, race + arr[0] + i * 8)
            if not (0x10000 < ptr < 0x7FFFFFFFFFFF):
                break
            rid = MR.u16(p, ptr + 0x3E8)
            if not (1 <= rid <= 60000):
                break
            dist = MR.f32(p, ptr + 0x2C0)
            if dist is None or not (-10 <= dist <= 300000):
                continue
            en = None
            ph = MR.u64(p, ptr + 0x490)
            if 0x10000 < ph < 0x7FFFFFFFFFFF:
                cur = MR.f32(p, ph + 0x4C)
                mx = MR.f32(p, ph + 0x5C)
                if cur is not None and mx:
                    en = max(0.0, min(100.0, cur / mx * 100))
            field.append({"ptr": ptr, "id": rid, "dist": dist, "energy": en})
        return field, total, race_id

    def tick(self):
        res = self.scan()
        if not res:
            return
        field, total, race_id = res
        if not field:
            return
        field.sort(key=lambda r: -r["dist"])
        n = len(field)
        ranks = {r["id"]: i + 1 for i, r in enumerate(field)}
        leader_dist = field[0]["dist"]
        remaining = (total - leader_dist) if total and total > leader_dist else None
        mine = [r for r in field if r["id"] in self.roster]
        if not mine:
            return
        mine.sort(key=lambda r: -r["dist"])
        best_row = next((r for r in mine if r["id"] == self.best), mine[0])
        best_gap = leader_dist - best_row["dist"]
        # 追赶：落后领先 >80m 时，派能力最强的 3 人追击
        chasers = set()
        if best_gap > 80:
            strong = sorted([r for r in mine if (r["energy"] or 100) > 40],
                            key=lambda r: -self.roster[r["id"]]["ability"])
            chasers = {r["id"] for r in strong[:3]}
        t = round(time.time(), 1)
        rows = []
        for r in mine:
            en = r["energy"]
            order = NORMAL
            if en is not None and en < 25:
                order = SAVE
            elif remaining is not None and remaining < 1000 and (en or 100) > 20:
                order = ATTACK
            elif r["id"] in chasers:
                order = ATTACK
            elif r["id"] == self.best and remaining is not None and remaining < 3000 \
                    and best_gap < 30 and (en or 100) > 40:
                order = ATTACK
            ok = self.write(r["ptr"], order)
            rows.append((t, r["id"], order, ranks.get(r["id"], 0),
                         round(leader_dist - r["dist"]), round(en or 0), ok))
        with open(LOG, "a", encoding="utf-8") as f:
            for row in rows:
                f.write(",".join(str(x) for x in row) + "\n")
        if int(time.time()) % 5 == 0:
            acts = [r for r in rows if r[2] == ATTACK]
            print(f"t={t:.0f} 全场{n}人 剩余{(remaining or 0)/1000:.1f}km "
                  f"我方最好#{ranks.get(best_row['id'])} 主将差{best_gap:.0f}m "
                  f"进攻车手{len(acts)} 人", flush=True)

    def run(self):
        print("自动战术启动：每 0.2 秒下发指令（Ctrl+C 停止）", flush=True)
        try:
            while True:
                self.tick()
                time.sleep(0.2)
        except KeyboardInterrupt:
            print("\n已停止")
        except Exception as e:
            print("异常:", e)


if __name__ == "__main__":
    AutoDS().run()
