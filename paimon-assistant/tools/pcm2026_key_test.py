#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按键测试：向游戏窗口发送车手指令快捷键，验证是否能控制。

按键表（游戏内按键快捷）：
  数字键盘 0       选中当前集团内全部队友
  Ctrl+数字键盘1-9 逐个选中多名队友
  上/下方向键      切换至下/上一队友
  Q 进攻 / T 持续领骑 / R 轮换领骑 / W 保持位置 / E 固定发力
  A 保护目标 / S 跟随目标 / D 等待目标 / G 移动到目标旁边
  I 能量胶 / U 自动
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import struct
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import pcm2026_manager_assist as MA                          # noqa: E402
import pcm2026_manager_race as MR                            # noqa: E402

user32 = ctypes.WinDLL("user32", use_last_error=True)

ULONG_PTR = ctypes.c_ulonglong if ctypes.sizeof(ctypes.c_void_p) == 8 else ctypes.c_ulong


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wt.WORD), ("wScan", wt.WORD), ("dwFlags", wt.DWORD),
                ("time", wt.DWORD), ("dwExtraInfo", ULONG_PTR)]


class INPUT(ctypes.Structure):
    class _I(ctypes.Union):
        _fields_ = [("ki", KEYBDINPUT)]

    _anonymous_ = ("i",)
    _fields_ = [("type", wt.DWORD), ("i", _I)]


KEYEVENTF_KEYUP = 0x0002
VK = {"Q": 0x51, "W": 0x57, "E": 0x45, "R": 0x52, "T": 0x54, "Y": 0x59,
      "U": 0x55, "I": 0x49, "A": 0x41, "S": 0x53, "D": 0x44, "G": 0x47,
      "Z": 0x5A, "UP": 0x26, "DOWN": 0x28,
      "NUM0": 0x60, "NUM1": 0x61, "NUM2": 0x62, "NUM3": 0x63, "NUM4": 0x64,
      "NUM5": 0x65, "NUM6": 0x66, "NUM7": 0x67, "NUM8": 0x68, "NUM9": 0x69,
      "CTRL": 0x11, "P": 0x50, "TAB": 0x09}


def send_key(vk: int, up: bool = False) -> None:
    inp = INPUT()
    inp.type = 1
    inp.ki = KEYBDINPUT(wVk=vk, wScan=0,
                        dwFlags=KEYEVENTF_KEYUP if up else 0,
                        time=0, dwExtraInfo=0)
    user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))


def press(name: str, hold: float = 0.03) -> None:
    vk = VK[name]
    send_key(vk, up=False)
    time.sleep(hold)
    send_key(vk, up=True)
    time.sleep(0.05)


def combo(mod: str, key: str) -> None:
    send_key(VK[mod], up=False)
    time.sleep(0.02)
    press(key)
    send_key(VK[mod], up=True)
    time.sleep(0.05)


def focus_game() -> bool:
    try:
        import subprocess
        hwnd = int(subprocess.check_output(
            ["powershell", "-NoProfile", "-Command",
             "(Get-Process PCM-Win64-Shipping -ErrorAction SilentlyContinue | Select-Object -First 1).MainWindowHandle"],
            creationflags=0x08000000, stderr=subprocess.DEVNULL).decode().strip() or 0)
        if not hwnd:
            return False
        user32.SetForegroundWindow(ctypes.c_void_p(hwnd))
        time.sleep(0.3)
        return True
    except Exception:
        return False


def order_values():
    """读取我方车手当前显示的指令值 +0x3A8。"""
    c = MA.Career(MA.latest_save())
    roster = {r["id"]: f"{r['first']} {r['last']}" for r in c.roster(c.player_team)}
    proc = MR.Proc()
    proc.refresh()
    race = MR.u64(proc, proc.base + MR.GLOBAL_SERVER)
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
            rid = MR.u16(proc, q + 0x3E8)
            if not (1 <= rid <= 60000):
                i += 8
                continue
            st = i
            cnt = 0
            while i < 0x1000 - 8:
                q2 = struct.unpack_from("<Q", raw, i)[0]
                rid2 = MR.u16(proc, q2 + 0x3E8) if 0x10000 < q2 < 0x7FFFFFFFFFFF else 0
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
    out = {}
    if not arr:
        return out
    for i in range(arr[1] + 10):
        ptr = MR.u64(proc, race + arr[0] + i * 8)
        if not (0x10000 < ptr < 0x7FFFFFFFFFFF):
            break
        rid = MR.u16(proc, ptr + 0x3E8)
        if rid in roster:
            out[roster[rid]] = (MR.u32(proc, ptr + 0x3A8), MR.f32(proc, ptr + 0x4B4) or 0)
    return out


def main() -> None:
    print("按键测试开始")
    print("聚焦游戏窗口:", focus_game())
    print("操作前:", order_values())
    # 选中当前集团内全部队友 → 持续领骑
    press("NUM0")
    time.sleep(0.3)
    press("T")
    print("发送 Num0 + T（全队持续领骑）")
    time.sleep(2.0)
    print("操作后:", order_values())
    time.sleep(2.0)
    # 再试进攻
    press("NUM0")
    time.sleep(0.3)
    press("Q")
    print("发送 Num0 + Q（全队进攻）")
    time.sleep(2.0)
    print("操作后2:", order_values())


if __name__ == "__main__":
    main()
