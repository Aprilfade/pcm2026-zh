#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PCM26 经理模式 · 派蒙实时闭环 AI 驾驶（AI 大战 AI）

不是阶段策略，而是 0.2 秒一次的闭环控制：
  读取：我方最前车手 vs 领先集团差距、差距变化趋势、体力、剩余距离
  控制：小键盘 8 加发力 / 5 减发力（连续微调）+ 模式键
        - 差距被拉开 → 加发力（必要时轮换领骑 R 追击）
        - 差距在缩小 → 收一点发力省体力
        - 体力过低 → 减发力 + 保持位置 W
        - 最后 3km 且贴近领先 → 进攻 Q + 满发力
  选择：每 20 秒重新 Ctrl+小键盘1-8 选中全队（选中状态保持）

按键（游戏默认）：
:   Ctrl+Num1-9 选中队友 / Q 进攻 / R 轮换领骑 / T 持续领骑 / W 保持位置
  U 自动 / I 能量胶 / 小键盘 8 提高发力 / 5 降低发力 / P 暂停
用法：比赛进行中运行，Ctrl+C 停止。日志 build/rt_control_log.csv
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

LOG = ROOT / "build" / "rt_control_log.csv"
VK = {"Q": 0x51, "W": 0x57, "E": 0x45, "R": 0x52, "T": 0x54, "U": 0x55, "I": 0x49,
      "CTRL": 0x11, "NUM5": 0x65, "NUM8": 0x68,
      "NUM1": 0x61, "NUM2": 0x62, "NUM3": 0x63, "NUM4": 0x64,
      "NUM6": 0x66, "NUM7": 0x67, "NUM9": 0x69}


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
    time.sleep(0.15)
    return user32.GetForegroundWindow() == hwnd


def key(vk: int, up: bool = False) -> None:
    user32.keybd_event(vk, 0, 2 if up else 0, 0)


def tap(vk: int) -> None:
    key(vk, False)
    time.sleep(0.02)
    key(vk, True)
    time.sleep(0.04)


class RTController:
    def __init__(self) -> None:
        self.career = MA.Career(MA.latest_save())
        self.roster = {r["id"]: r for r in self.career.roster(self.career.player_team)}
        self.proc = MR.Proc()
        self.last_select = 0.0
        self.last_mode: dict[str, float] = {}
        self.prev_gap = None
        self.last_log = 0.0
        LOG.write_text("t,gap,trend,effort,remaining,min_energy,action\n", encoding="utf-8")
        print("实时闭环 AI 驾驶启动（0.2s 一次）", flush=True)
        print(f"车队: {self.career.teams.get(self.career.player_team, {}).get('name')}", flush=True)

    # ------------------------------------------------------------ 输入
    def select_team(self) -> None:
        if not focus_game():
            return
        key(VK["CTRL"], False)
        time.sleep(0.02)
        for n in ("NUM1", "NUM2", "NUM3", "NUM4", "NUM5", "NUM6", "NUM7", "NUM8", "NUM9"):
            tap(VK[n])
        key(VK["CTRL"], True)
        time.sleep(0.1)
        self.last_select = time.time()

    def effort(self, up: int = 0, down: int = 0) -> None:
        now = time.time()
        if now - getattr(self, "last_effort", 0) < 1.0:
            return
        self.last_effort = now
        if not focus_game():
            return
        for _ in range(up):
            tap(VK["NUM8"])
        for _ in range(down):
            tap(VK["NUM5"])

    def mode(self, k: str, cooldown: float = 15.0) -> bool:
        now = time.time()
        if now - self.last_mode.get(k, 0) < cooldown:
            return False
        tap(VK[k])
        self.last_mode[k] = now
        return True

    # ------------------------------------------------------------ 数据
    def refresh_cache(self) -> bool:
        """每 1 秒扫描一次：找比赛对象、全场数组、我方车手指针。"""
        p = self.proc
        if not p.refresh():
            return False
        race = MR.u64(p, p.base + MR.GLOBAL_SERVER)
        if not (0x10000 < race < 0x7FFFFFFFFFFF):
            return False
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
            return False
        spline = MR.u64(p, p.base + MR.GLOBAL_SPLINE)
        total = MR.f32(p, spline + MR.SPLINE_LENGTH_OFF) if 0x10000 < spline < 0x7FFFFFFFFFFF else None
        # 全场车手指针与 ID（读一次，1 秒内复用）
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
                if cur is not None and mx is not None and 0 < mx < 100000 and 0 <= cur <= mx * 1.05:
                    en = max(0.0, min(100.0, cur / mx * 100))
            speed = MR.f32(p, ptr + 0x2BC)
            field.append({"ptr": ptr, "id": rid, "dist": dist, "energy": en,
                          "speed": speed if speed is not None and -2 <= speed <= 40 else None})
        self.cache = {"t": time.time(), "field": field, "total": total}
        return True

    def state(self):
        c = getattr(self, "cache", None)
        if not c or time.time() - c["t"] > 1.0 or not c["field"]:
            if not self.refresh_cache():
                return None
            c = self.cache
        field = c["field"]
        leader = field[0]["dist"]
        mine = [r for r in field if r["id"] in self.roster]
        if not mine:
            return None
        best = mine[0]
        gap = leader - best["dist"]
        valid_en = [r["energy"] for r in mine if r["energy"] is not None]
        min_en = min(valid_en) if valid_en else 100.0
        remaining = (c["total"] - leader) if c["total"] and c["total"] > leader else None
        top = [r for r in field[:10] if r["speed"] is not None]
        pack_speed = sum(r["speed"] for r in top) / len(top) if top else None
        my_speed = best["speed"]
        return {"gap": gap, "min_en": min_en, "remaining": remaining,
                "rank": field.index(best) + 1, "n": len(field),
                "my_speed": my_speed, "pack_speed": pack_speed}

    # ------------------------------------------------------------ 控制循环
    def tick(self) -> None:
        st = self.state()
        if not st:
            return
        now = time.time()
        if now - self.last_select > 20:
            self.select_team()
        gap = st["gap"]
        trend = 0 if self.prev_gap is None else gap - self.prev_gap
        self.prev_gap = gap
        remaining = st["remaining"]
        m_en = st["min_en"]
        action = "-"
        self.low_count = getattr(self, "low_count", 0)
        if m_en < 22:
            self.low_count += 1
        else:
            self.low_count = 0
        slow = (st.get("my_speed") is not None and st.get("pack_speed") is not None
                and st["my_speed"] < st["pack_speed"] - 0.8)
        if self.low_count >= 3:
            self.effort(down=2)
            self.mode("W", 20)
            action = "体力极低→降发力+保持"
        elif remaining is not None and remaining < 3000 and gap < 30 and m_en > 40:
            self.effort(up=2)
            self.mode("Q", 25)
            action = "最后3km→进攻"
        elif slow and m_en > 25:
            self.effort(up=2)
            if gap > 80 and m_en > 55:
                self.mode("R", 20)
            action = "速度落后集团→加发力"
        elif gap > 30 and trend > 1.0:
            self.effort(up=2)
            if gap > 80 and m_en > 55:
                self.mode("R", 20)
            action = f"被拉开({trend:+.1f}m)→加发力+追击"
        elif gap > 15 and trend > -0.5:
            self.effort(up=1)
            action = "差距未缩小→微加力"
        elif trend < -2.0 and gap < 15:
            self.effort(down=1)
            action = "明显追上→微省力"
        elif m_en < 45:
            self.mode("I", 30)
            action = "体力<45→能量胶"
        if action != "-" or now - self.last_log > 2:
            with open(LOG, "a", encoding="utf-8") as f:
                f.write(f"{round(now,1)},{round(gap)},{round(trend,1)},{m_en:.0f},"
                        f"{round((remaining or 0)/1000,2)},{round(m_en)},{action}\n")
            self.last_log = now
            print(f"[{time.strftime('%H:%M:%S')}] #{st['rank']}/{st['n']} 差{gap:.0f}m "
                  f"趋势{trend:+.1f} 体力{m_en:.0f}% 剩{(remaining or 0)/1000:.1f}km → {action}",
                  flush=True)

    def run(self) -> None:
        try:
            while True:
                self.tick()
                time.sleep(0.2)
        except KeyboardInterrupt:
            print("已停止", flush=True)


if __name__ == "__main__":
    RTController().run()
