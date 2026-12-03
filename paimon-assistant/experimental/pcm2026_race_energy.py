#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PCM26 「加速但体力净消耗不变」（B 方案，合并版）

依赖：
  - pcm2026_race_speed2 补丁：最终速度 ×mult（带开关）
  - pcm2026_race_power2 补丁：倍率设为 1.0（中性），仅用于记录玩家车手指针 slot2

循环逻辑：
  读取玩家车手指针 → 体力对象 → 当前体力
  当速度开关开启时：把多掉的体力补回 (1 - 1/mult)，使净消耗≈未加速水平

用法：
  python tools/pcm2026_race_energy.py run
"""
from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes as wt
import json
import struct
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEED_STATE = ROOT / "build" / "race_speed2_state.json"
POWER_STATE = ROOT / "build" / "race_power2_state.json"
PROC = 0x0400 | 0x0008 | 0x0010 | 0x0020
PHYSIO_OFF = 0x490
BLUE_CUR, BLUE_MAX = 0x4C, 0x5C
RED_CUR, RED_MAX = 0x50, 0x60


def game_info():
    try:
        out = subprocess.check_output(
            ["powershell", "-NoProfile", "-Command",
             "$p=Get-Process PCM-Win64-Shipping -ErrorAction SilentlyContinue|Select-Object -First 1;"
             "if($p){$m=$p.Modules|Where-Object{$_.ModuleName -like 'GameCyclingDLL*'}|Select-Object -First 1;"
             "Write-Output \"$($p.Id) $($m.BaseAddress.ToString('x'))\"}else{Write-Output ''}"],
            timeout=15, stderr=subprocess.DEVNULL,
        ).decode().strip()
    except Exception:
        return None
    if not out:
        return None
    try:
        pid, base = out.split()
        return int(pid), int(base, 16)
    except Exception:
        return None


class Proc:
    def __init__(self, pid: int):
        self.k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self.k32.OpenProcess.restype = wt.HANDLE
        self.h = self.k32.OpenProcess(PROC, False, pid)
        if not self.h:
            raise RuntimeError("OpenProcess 失败")

    def rd(self, addr: int, n: int) -> bytes:
        b = ctypes.create_string_buffer(n)
        g = ctypes.c_size_t(0)
        self.k32.ReadProcessMemory(self.h, ctypes.c_void_p(addr), b, n, ctypes.byref(g))
        return b.raw[:g.value]

    def wr(self, addr: int, blob: bytes) -> bool:
        old = ctypes.c_ulong(0)
        self.k32.VirtualProtectEx(self.h, ctypes.c_void_p(addr), len(blob), 0x04, ctypes.byref(old))
        g = ctypes.c_size_t(0)
        ok = bool(self.k32.WriteProcessMemory(self.h, ctypes.c_void_p(addr), blob, len(blob), ctypes.byref(g)))
        self.k32.VirtualProtectEx(self.h, ctypes.c_void_p(addr), len(blob), old.value, ctypes.byref(old))
        return ok


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("action", nargs="?", default="run")
    ap.add_argument("--interval", type=float, default=0.05)
    args = ap.parse_args()
    sp = json.loads(SPEED_STATE.read_text(encoding="utf-8"))
    pw = json.loads(POWER_STATE.read_text(encoding="utf-8"))
    mult = float(sp["mult"])
    comp = 1.0 - 1.0 / mult if mult > 1.0 else 0.0
    info = game_info()
    if not info:
        raise SystemExit("游戏没有运行")
    pid, base = info
    p = Proc(pid)
    flag_speed = base + int(sp["flag"], 16)
    flag_power = base + int(pw["flag"], 16)
    slot2 = base + int(pw["slot2"], 16)
    ptr = 0
    prev = {}
    print(f"消耗补偿器启动（速度 ×{mult}，补偿 {comp:.3f}）", flush=True)
    try:
        p.wr(flag_power, b"\x01")  # 中性功率补丁开启（用于记录指针）
    except Exception:
        pass
    while True:
        try:
            if not ptr:
                v = p.rd(slot2, 8)
                if len(v) == 8:
                    cand = struct.unpack("<Q", v)[0]
                    if 0x10000 < cand < 0x7FFFFFFFFFFF:
                        ptr = cand
                if not ptr:
                    time.sleep(0.5)
                    continue
            v = p.rd(ptr + PHYSIO_OFF, 8)
            if len(v) != 8:
                ptr = 0
                time.sleep(0.2)
                continue
            physio = struct.unpack("<Q", v)[0]
            if not (0x10000 < physio < 0x7FFFFFFFFFFF):
                ptr = 0
                time.sleep(0.2)
                continue
            flag = p.rd(flag_speed, 1)
            enabled = bool(flag and flag[0] == 1)
            for name, cur, mx in (("blue", BLUE_CUR, BLUE_MAX), ("red", RED_CUR, RED_MAX)):
                raw = p.rd(physio + cur, 4)
                if len(raw) != 4:
                    continue
                now = struct.unpack("<f", raw)[0]
                if name in prev and enabled:
                    drain = prev[name] - now
                    if drain > 0:
                        newv = now + comp * drain
                        if p.wr(physio + cur, struct.pack("<f", newv)):
                            now = newv
                prev[name] = now
        except Exception:
            ptr = 0
            time.sleep(0.3)
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
