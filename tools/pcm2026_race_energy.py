#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PCM26 「加速但消耗不变」补偿器（B 方案）

原理：速度 ×mult 后，引擎按更高速度算体力消耗。本工具在外部循环里
把多掉的那部分体力补回去，使净消耗速率 ≈ 未加速时的水平：

  每次采样：drain = prev - now（本次掉量）
  补偿写回：now' = now + (1 - 1/mult) * drain
  → 净掉量 ≈ drain / mult，配合速度 ×mult，消耗与原来持平

依赖 pcm2026_race_speed2 补丁记录的 slotB（玩家车手）。

用法：
  python tools/pcm2026_race_energy.py run [--interval 0.05]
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
STATE = ROOT / "build" / "race_speed2_state.json"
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


def get_human_ptr(p: Proc, base: int, st: dict) -> int:
    v = p.rd(base + int(st["slotB"], 16), 8)
    if len(v) == 8:
        ptr = struct.unpack("<Q", v)[0]
        if 0x10000 < ptr < 0x7FFFFFFFFFFF:
            return ptr
    return 0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["run"], default="run", nargs="?")
    ap.add_argument("--interval", type=float, default=0.05)
    args = ap.parse_args()
    st = json.loads(STATE.read_text(encoding="utf-8"))
    mult = float(st["mult"])
    if mult <= 1.0:
        raise SystemExit("倍率必须 >1")
    comp = 1.0 - 1.0 / mult
    info = game_info()
    if not info:
        raise SystemExit("游戏没有运行")
    pid, base = info
    p = Proc(pid)
    flag_addr = base + int(st["flag"], 16)

    ptr = 0
    physio = 0
    prev = {}
    print(f"消耗补偿器启动：速度 ×{mult}，补偿比例 {comp:.3f}", flush=True)
    print("（速度开关关闭时不做任何写回）", flush=True)
    while True:
        try:
            if not ptr:
                ptr = get_human_ptr(p, base, st)
                if not ptr:
                    time.sleep(0.5)
                    continue
                print(f"玩家车手: {ptr:#x}", flush=True)
            v = p.rd(ptr + PHYSIO_OFF, 8)
            if len(v) != 8:
                ptr = 0
                time.sleep(0.3)
                continue
            physio = struct.unpack("<Q", v)[0]
            if not (0x10000 < physio < 0x7FFFFFFFFFFF):
                ptr = 0
                continue
            flag = p.rd(flag_addr, 1)
            enabled = flag and flag[0] == 1
            for name, cur, mx in (("blue", BLUE_CUR, BLUE_MAX), ("red", RED_CUR, RED_MAX)):
                raw = p.rd(physio + cur, 4)
                if len(raw) != 4:
                    continue
                now = struct.unpack("<f", raw)[0]
                if name in prev and enabled:
                    drain = prev[name] - now
                    if drain > 0:
                        add = comp * drain
                        newv = now + add
                        p.wr(physio + cur, struct.pack("<f", newv))
                        now = newv
                prev[name] = now
        except Exception:
            time.sleep(0.3)
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
