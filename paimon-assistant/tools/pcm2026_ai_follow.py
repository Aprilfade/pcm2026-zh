#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PCM26 经理模式 · 派蒙「跟住集团」实时闭环（不依赖总排名）

之前的问题：服务器阵列不含突围集团 → "差0m" 是误判。
本版改为「邻近集团速度闭环」：
  1. 读我方 8 人和全场车手（过滤无效距离）
  2. 取我方最前车手前后 150m 内的车手作为「邻近集团」
  3. 计算邻近集团平均速度
  4. 闭环：我方速度 < 集团速度 - 0.6 → 加发力（小键盘8）
           我方速度 > 集团速度 + 0.8 且体力充足 → 收力（小键盘5）
           体力 < 30% → 收力 + 能量胶
  5. 每 20 秒重新选中全队；发力键 1 秒冷却

用法：比赛进行中运行，Ctrl+C 停止。日志 build/follow_log.csv
"""
from __future__ import annotations

import ctypes
import struct
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import pcm2026_manager_assist as MA                          # noqa: E402
import pcm2026_manager_race as MR                            # noqa: E402

user32 = ctypes.WinDLL("user32", use_last_error=True)
k32 = ctypes.WinDLL("kernel32", use_last_error=True)

LOG = ROOT / "build" / "follow_log.csv"
VK = {"Q": 0x51, "W": 0x57, "R": 0x52, "U": 0x55, "I": 0x49,
      "CTRL": 0x11, "NUM5": 0x65, "NUM8": 0x68,
      "NUM1": 0x61, "NUM2": 0x62, "NUM3": 0x63, "NUM4": 0x64,
      "NUM6": 0x66, "NUM7": 0x67, "NUM9": 0x69}
GLOBAL_CLIENT = 0xDF3858
CLIENT_LIST_OFF = 0xD0


def game_hwnd() -> int:
    try:
        return int(subprocess.check_output(
            ["powershell", "-NoProfile", "-Command",
             "(Get-Process PCM-Win64-Shipping -ErrorAction SilentlyContinue | Select-Object -First 1).MainWindowHandle"],
            creationflags=0x08000000, stderr=subprocess.DEVNULL).decode().strip() or 0)
    except Exception:
        return 0


def focus_game() -> bool:
    hwnd = game_hwnd()
    if not hwnd:
        return False
    if user32.GetForegroundWindow() == hwnd:
        return True
    fg = user32.GetForegroundWindow()
    tid_fg = user32.GetWindowThreadProcessId(ctypes.c_void_p(fg), None)
    tid_my = k32.GetCurrentThreadId()
    user32.AttachThreadInput(tid_my, tid_fg, True)
    user32.ShowWindow(ctypes.c_void_p(hwnd), 9)
    user32.SetForegroundWindow(ctypes.c_void_p(hwnd))
    user32.AttachThreadInput(tid_my, tid_fg, False)
    time.sleep(0.12)
    return user32.GetForegroundWindow() == hwnd


def key(vk: int, up: bool = False) -> None:
    user32.keybd_event(vk, 0, 2 if up else 0, 0)


def tap(vk: int) -> None:
    key(vk, False)
    time.sleep(0.02)
    key(vk, True)
    time.sleep(0.04)


class FollowController:
    def __init__(self) -> None:
        self.career = MA.Career(MA.latest_save())
        self.roster = {r["id"]: r for r in self.career.roster(self.career.player_team)}
        self.proc = MR.Proc()
        self.last_select = 0.0
        self.last_effort = 0.0
        self.last_gel = 0.0
        self.last_mode: dict[str, float] = {}
        self.cache_t = 0.0
        self.field: list = []
        self.total = None
        self.race_id = None
        self.terrain = ""
        self.weights = {}
        self.leader_id = None
        self._pick_leader()
        LOG.write_text("t,my_speed,group_speed,delta,min_energy,remaining,action\n", encoding="utf-8")
        print("跟住集团模式启动（0.2s 闭环，不依赖排名）", flush=True)
        print(f"车队: {self.career.teams.get(self.career.player_team, {}).get('name')}", flush=True)

    def _pick_leader(self) -> None:
        """按当前比赛地形选最适合的车手作为主将/冲刺手。"""
        try:
            race = MR.u64(self.proc, self.proc.base + MR.GLOBAL_SERVER)
            # race_id 在服务端对象 +0xB18（与客户端相同的布局）
            rid = MR.u32(self.proc, race + MR.RACE_ID_OFF) if 0x10000 < race < 0x7FFFFFFFFFFF else 0
            self.race_id = rid or None
            if rid:
                prof = self.career.race_profile(rid)
                self.terrain = prof.get("name", "")
                self.weights = prof.get("weights", {})
        except Exception:
            pass
        best = None
        best_score = -1
        for r in self.roster.values():
            if self.weights:
                score = sum(r["attrs"].get(a, 0) * w for a, w in self.weights.items()) / max(1, sum(self.weights.values()))
            else:
                score = r["ability"]
            if score > best_score:
                best_score = score
                best = r["id"]
        self.leader_id = best

    # ------------------------------------------------------------ 输入
    def select_team(self) -> None:
        if not focus_game():
            return
        key(VK["CTRL"], False)
        time.sleep(0.02)
        for n in ("NUM1", "NUM2", "NUM3", "NUM4", "NUM5", "NUM6", "NUM7", "NUM8", "NUM9"):
            tap(VK[n])
        key(VK["CTRL"], True)
        time.sleep(0.08)
        self.last_select = time.time()

    def effort(self, up: int = 0, down: int = 0) -> None:
        now = time.time()
        if now - self.last_effort < 1.0:
            return
        self.last_effort = now
        if not focus_game():
            return
        for _ in range(up):
            tap(VK["NUM8"])
        for _ in range(down):
            tap(VK["NUM5"])

    # ------------------------------------------------------------ 数据
    def valid_dist(self, d) -> bool:
        return d is not None and 0 <= d <= 300000

    def valid_speed(self, s) -> bool:
        return s is not None and -2 <= s <= 40

    def refresh(self) -> None:
        p = self.proc
        if not p.refresh():
            return
        race = MR.u64(p, p.base + MR.GLOBAL_SERVER)
        if not (0x10000 < race < 0x7FFFFFFFFFFF):
            return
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
            return
        spline = MR.u64(p, p.base + MR.GLOBAL_SPLINE)
        self.total = MR.f32(p, spline + MR.SPLINE_LENGTH_OFF) if 0x10000 < spline < 0x7FFFFFFFFFFF else None
        field = []
        for i in range(arr[1] + 10):
            ptr = MR.u64(p, race + arr[0] + i * 8)
            if not (0x10000 < ptr < 0x7FFFFFFFFFFF):
                break
            rid = MR.u16(p, ptr + 0x3E8)
            if not (1 <= rid <= 60000):
                break
            dist = MR.f32(p, ptr + 0x2C0)
            speed = MR.f32(p, ptr + 0x2BC)
            if not self.valid_dist(dist):
                continue
            if not self.valid_speed(speed):
                continue
            en = None
            ph = MR.u64(p, ptr + 0x490)
            if 0x10000 < ph < 0x7FFFFFFFFFFF:
                cur = MR.f32(p, ph + 0x4C)
                mx = MR.f32(p, ph + 0x5C)
                if cur is not None and mx is not None and 0 < mx < 100000 and 0 <= cur <= mx * 1.05:
                    en = max(0.0, min(100.0, cur / mx * 100))
            field.append({"id": rid, "dist": dist, "speed": speed, "energy": en})
        # 合并客户端列表（突围集团可能在这里）
        race_c = MR.u64(p, p.base + GLOBAL_CLIENT)
        if 0x10000 < race_c < 0x7FFFFFFFFFFF:
            for i in range(40):
                ptr = MR.u64(p, race_c + CLIENT_LIST_OFF + i * 8)
                if not (0x10000 < ptr < 0x7FFFFFFFFFFF):
                    continue
                rid = MR.u32(p, ptr + 0x28C)
                if not (1 <= rid <= 60000):
                    continue
                d = MR.f32(p, ptr + 0x14)
                if not self.valid_dist(d):
                    continue
                if any(r["id"] == rid for r in field):
                    continue
                sp = MR.f32(p, ptr + 0x1C)
                field.append({"id": rid, "dist": d,
                              "speed": sp if self.valid_speed(sp) else 0.0, "energy": None})
        self.field = field
        self.cache_t = time.time()

    # ------------------------------------------------------------ 控制
    def tick(self) -> None:
        if time.time() - self.cache_t > 1.0 or not self.field:
            self.refresh()
        field = self.field
        if not field:
            return
        now = time.time()
        if now - self.last_select > 20:
            self.select_team()
        mine = [r for r in field if r["id"] in self.roster]
        if not mine:
            return
        mine.sort(key=lambda r: -r["dist"])
        best = mine[0]
        neigh = [r for r in field if abs(r["dist"] - best["dist"]) <= 150 and r["id"] != best["id"]]
        gspeed = (sum(r["speed"] for r in neigh) / len(neigh)) if neigh else best["speed"]
        my_speed = best["speed"]
        valid_en = [r["energy"] for r in mine if r["energy"] is not None]
        min_en = min(valid_en) if valid_en else 100.0
        remaining = (self.total - best["dist"]) if self.total and self.total > best["dist"] else None
        delta = my_speed - gspeed
        action = "-"
        leader = next((r for r in mine if r["id"] == self.leader_id), best)
        # 赢的模式：最后 3km 开始拉前/冲刺
        if remaining is not None and remaining < 1000:
            self.effort(up=3)
            if now - self.last_mode.get("Q", 0) > 10:
                tap(VK["Q"])
                self.last_mode["Q"] = now
            action = "最后1km→全力进攻！"
        elif remaining is not None and remaining < 3000:
            self.effort(up=2)
            if min_en < 65 and now - self.last_gel > 20:
                tap(VK["I"])
                self.last_gel = now
                action = "最后3km→拉前部+能量胶"
            else:
                action = "最后3km→拉到集团前部"
        elif min_en < 28:
            self.effort(down=1)
            if now - self.last_gel > 25:
                tap(VK["I"])
                self.last_gel = now
            action = "体力低→收力+能量胶"
        elif delta < -0.6:
            self.effort(up=2)
            action = f"比集团慢{abs(delta):.1f}m/s→加发力"
        elif delta > 0.8 and min_en > 70:
            self.effort(down=1)
            action = f"比集团快{delta:.1f}m/s→收力省体力"
        if action != "-" or now - getattr(self, "last_log", 0) > 2:
            self.last_log = now
            with open(LOG, "a", encoding="utf-8") as f:
                f.write(f"{round(now,1)},{my_speed:.2f},{gspeed:.2f},{delta:+.2f},"
                        f"{min_en:.0f},{round((remaining or 0) / 1000, 2)},{action}\n")
            print(f"[{time.strftime('%H:%M:%S')}] 我{my_speed:.1f}m/s 集团{gspeed:.1f}m/s "
                  f"Δ{delta:+.1f} 体力{min_en:.0f}% 剩{(remaining or 0)/1000:.1f}km → {action}",
                  flush=True)

    def run(self) -> None:
        try:
            while True:
                self.tick()
                time.sleep(0.2)
        except KeyboardInterrupt:
            print("已停止", flush=True)


if __name__ == "__main__":
    FollowController().run()
