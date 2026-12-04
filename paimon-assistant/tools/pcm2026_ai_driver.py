#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PCM26 经理模式 · 派蒙按键版 AI 驾驶（AI 大战 AI）

已验证的按键控制（游戏默认按键）：
  数字键盘 0        选中当前集团内全部队友
  Ctrl+数字键盘1~9  逐个选中多名队友
  Q 进攻 / T 持续领骑 / R 轮换领骑 / W 保持位置 / E 固定发力
  A 保护目标 / S 跟随目标 / D 等待目标 / G 移动到目标旁边
  I 能量胶 / U 自动

策略（每 3 秒评估一次）：
  - 落后领先集团 >100m 且剩余 >6km  → 全队轮换领骑追击（R）
  - 最后 3km 且我方在领先集团        → 全队进攻（Q）
  - 某车手体力 <25%                  → 全队保持位置（W）保存
  - 体力 <45%                        → 吃能量胶（I，20 秒冷却）
  - 其他情况不干扰（默认 AI 行为）

用法：比赛进行中运行（需要游戏窗口可切前台）。Ctrl+C 结束。
日志：build/ai_keys_log.csv
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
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

LOG = ROOT / "build" / "ai_keys_log.csv"

VK = {"Q": 0x51, "W": 0x57, "E": 0x45, "R": 0x52, "T": 0x54, "Y": 0x59,
      "U": 0x55, "I": 0x49, "A": 0x41, "S": 0x53, "D": 0x44, "G": 0x47,
      "CTRL": 0x11, "NUM0": 0x60,
      "NUM1": 0x61, "NUM2": 0x62, "NUM3": 0x63, "NUM4": 0x64,
      "NUM5": 0x65, "NUM6": 0x66, "NUM7": 0x67, "NUM8": 0x68, "NUM9": 0x69}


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
    fg = user32.GetForegroundWindow()
    if fg == hwnd:
        return True
    tid_fg = user32.GetWindowThreadProcessId(ctypes.c_void_p(fg), None)
    tid_my = k32.GetCurrentThreadId()
    user32.AttachThreadInput(tid_my, tid_fg, True)
    user32.ShowWindow(ctypes.c_void_p(hwnd), 9)
    user32.SetForegroundWindow(ctypes.c_void_p(hwnd))
    user32.AttachThreadInput(tid_my, tid_fg, False)
    time.sleep(0.2)
    return user32.GetForegroundWindow() == hwnd


def key(vk: int, up: bool = False) -> None:
    user32.keybd_event(vk, 0, 2 if up else 0, 0)


def tap(vk: int) -> None:
    key(vk, False)
    time.sleep(0.03)
    key(vk, True)
    time.sleep(0.08)


def adjust_effort(up: int = 0, down: int = 0) -> None:
    """小键盘 8 提高发力 / 5 降低发力。"""
    for _ in range(max(0, up)):
        tap(VK["NUM8"])
        time.sleep(0.08)
    for _ in range(max(0, down)):
        tap(VK["NUM5"])
        time.sleep(0.08)


def select_team() -> None:
    """Ctrl+小键盘1~8 选中全队。"""
    key(VK["CTRL"], False)
    time.sleep(0.02)
    for n in ("NUM1", "NUM2", "NUM3", "NUM4", "NUM5", "NUM6", "NUM7", "NUM8"):
        tap(VK[n])
    key(VK["CTRL"], True)
    time.sleep(0.2)


class AIDriver:
    def __init__(self) -> None:
        self.career = MA.Career(MA.latest_save())
        self.roster = {r["id"]: r for r in self.career.roster(self.career.player_team)}
        self.proc = MR.Proc()
        self.best = max(self.roster, key=lambda k: self.roster[k]["ability"])
        LOG.write_text("t,action,remaining,my_best_rank,gap_m,min_energy\n", encoding="utf-8")
        self.last_action = {}
        self.cancel_at = None      # 到点发 U（自动）取消短促指令
        self.phase = "早段"
        print("按键版 AI 驾驶启动", flush=True)
        print(f"车队: {self.career.teams.get(self.career.player_team, {}).get('name')} "
              f"主将: {self.roster[self.best]['last']}", flush=True)

    # ------------------------------------------------------------ 数据
    def scan(self):
        p = self.proc
        if not p.refresh():
            return None
        race = MR.u64(p, p.base + MR.GLOBAL_SERVER)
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
            field.append({"id": rid, "dist": dist, "energy": en})
        return field, total, race_id

    def can(self, action: str, cooldown: float) -> bool:
        now = time.time()
        if now - self.last_action.get(action, 0) < cooldown:
            return False
        self.last_action[action] = now
        return True

    def act(self, action: str, keys: list, effort_up: int = 0, effort_down: int = 0) -> None:
        if not focus_game():
            return
        select_team()
        for k in keys:
            tap(VK[k])
        if effort_up or effort_down:
            adjust_effort(up=effort_up, down=effort_down)
        print(f"[{time.strftime('%H:%M:%S')}] 指令: {'+'.join(keys)}"
              f"{f' 发力+{effort_up}' if effort_up else ''}"
              f"{f' 发力-{effort_down}' if effort_down else ''}", flush=True)

    # ------------------------------------------------------------ 主循环
    def tick(self):
        res = self.scan()
        if not res:
            return
        field, total, race_id = res
        if not field:
            return
        field.sort(key=lambda r: -r["dist"])
        leader_dist = field[0]["dist"]
        ranks = {r["id"]: i + 1 for i, r in enumerate(field)}
        remaining = (total - leader_dist) if total and total > leader_dist else None
        mine = [r for r in field if r["id"] in self.roster]
        if not mine:
            return
        mine.sort(key=lambda r: -r["dist"])
        best_row = mine[0]
        best_gap = leader_dist - best_row["dist"]
        min_en = min((r["energy"] for r in mine if r["energy"] is not None), default=100)
        action = "-"
        t = round(time.time(), 1)
        now = time.time()
        # 到点取消短促指令 → 自动模式
        if self.cancel_at and now >= self.cancel_at:
            self.act("U", ["U"], effort_down=3)
            action = "U(取消追击+降发力)"
            self.cancel_at = None
        elif min_en < 28 and self.can("W", 30):
            self.act("W", ["W"], effort_down=5)
            action = "W(保存+降发力)"
        elif remaining is not None and remaining < 3000 and best_gap < 25 and min_en > 40 and self.can("Q", 20):
            self.act("Q", ["Q"], effort_up=5)
            action = "Q(最后进攻+满发力)"
        elif best_gap > 100 and remaining is not None and remaining > 5000 and min_en > 60 and self.can("R", 35):
            self.act("R", ["R"], effort_up=5)
            action = "R(领骑追击+加发力)"
            self.cancel_at = now + 12
        elif min_en < 60 and self.can("I", 30):
            self.act("I", ["I"])
            action = "I(能量胶)"
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(f"{t},{action},{round((remaining or 0) / 1000, 2)},"
                    f"{ranks.get(best_row['id'], 0)},{round(best_gap)},"
                    f"{round(min_en)}\n")
        print(f"[{time.strftime('%H:%M:%S')}] 全场{len(field)}人 剩{(remaining or 0)/1000:.1f}km "
              f"我方#{ranks.get(best_row['id'])} 差{best_gap:.0f}m 最低体力{min_en:.0f}% "
              f"→ {action}", flush=True)

    def run(self) -> None:
        print("每 3 秒评估一次（Ctrl+C 停止）", flush=True)
        try:
            while True:
                self.tick()
                time.sleep(3.0)
        except KeyboardInterrupt:
            print("已停止", flush=True)


if __name__ == "__main__":
    AIDriver().run()
