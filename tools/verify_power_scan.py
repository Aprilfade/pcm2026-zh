#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""客观验证「功率倍率」是否生效：
1) 在内存中找车手对象的功率字段对（[obj+0x4b4] == [obj+0x4bc] 且为合理瓦数）
2) 先采样（开关开），再切换开关为关，再采样
3) 玩家车手的功率应呈 ≈倍率 的变化，AI 车手约为 1 倍
"""
import ctypes
import ctypes.wintypes as wt
import json
import struct
import subprocess
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / "build" / "race_power2_state.json"
PROC = 0x0400 | 0x0008 | 0x0010 | 0x0020

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.OpenProcess.restype = wt.HANDLE


def game_info():
    out = subprocess.check_output(
        ["powershell", "-NoProfile", "-Command",
         "$p=Get-Process PCM-Win64-Shipping -ErrorAction SilentlyContinue|Select-Object -First 1;"
         "if($p){$m=$p.Modules|Where-Object{$_.ModuleName -like 'GameCyclingDLL*'}|Select-Object -First 1;"
         "Write-Output \"$($p.Id) $($m.BaseAddress.ToString('x'))\"}else{Write-Output ''}"],
        stderr=subprocess.DEVNULL).decode().strip()
    if not out:
        raise SystemExit("游戏没运行")
    pid, base = out.split()
    return int(pid), int(base, 16)


class MBI(ctypes.Structure):
    _fields_ = [("BaseAddress", ctypes.c_ulonglong), ("AllocationBase", ctypes.c_ulonglong),
                ("AllocationProtect", wt.DWORD), ("__a1", wt.DWORD),
                ("RegionSize", ctypes.c_ulonglong), ("State", wt.DWORD),
                ("Protect", wt.DWORD), ("Type", wt.DWORD), ("__a2", wt.DWORD)]


def main():
    st = json.loads(STATE.read_text(encoding="utf-8"))
    pid, base = game_info()
    print("pid:", pid)
    h = k32.OpenProcess(PROC, False, pid)

    def rd(addr, n):
        buf = ctypes.create_string_buffer(n)
        got = ctypes.c_size_t(0)
        k32.ReadProcessMemory(h, ctypes.c_void_p(addr), buf, n, ctypes.byref(got))
        return buf.raw[:got.value]

    def wr(addr, blob):
        old = ctypes.c_ulong(0)
        k32.VirtualProtectEx(h, ctypes.c_void_p(addr), len(blob), 0x04, ctypes.byref(old))
        got = ctypes.c_size_t(0)
        ok = bool(k32.WriteProcessMemory(h, ctypes.c_void_p(addr), blob, len(blob), ctypes.byref(got)))
        k32.VirtualProtectEx(h, ctypes.c_void_p(addr), len(blob), old.value, ctypes.byref(old))
        return ok

    flag_addr = base + int(st["flag"], 16)
    const_addr = base + int(st["const"], 16)
    mult = struct.unpack("<f", rd(const_addr, 4))[0]
    print("倍率:", mult, "| 当前开关:", rd(flag_addr, 1).hex())

    # 1) 扫描签名：[obj+0x4b4] == [obj+0x4bc]
    cands = []
    addr = 0
    while True:
        mbi = MBI()
        if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
            break
        size = int(mbi.RegionSize)
        if size and mbi.State == 0x1000 and mbi.Protect in (0x04, 0x20, 0x40, 0x02, 0x80) and size < 64 * 1024 * 1024:
            raw = rd(addr, size)
            n = len(raw) // 4
            if n > 64:
                arr = np.frombuffer(raw[:n * 4], dtype="<f4")
                # 位置 i 和 i+2 相等，值合理
                m = (arr[:-2] == arr[2:]) & (arr[:-2] > 30) & (arr[:-2] < 5000)
                idx = np.nonzero(m)[0]
                for i in idx:
                    cands.append(addr + int(i) * 4)
                    if len(cands) > 20000:
                        break
        addr += size
        if addr > 0x7FFFFFFFFFFF or len(cands) > 20000:
            break
    print("功率签名字段候选:", len(cands))
    if not cands:
        print("没找到候选（可能不在比赛/平路功率低于30W）")
        return

    def sample(sec=1.2):
        data = {}
        t0 = time.time()
        while time.time() - t0 < sec:
            for a in cands:
                b = rd(a - 0x4B4, 0x4B8) if False else rd(a, 4)
                # a 是 [obj+0x4b4] 的地址；对象基址 = a-0x4b4
                if len(b) == 4:
                    data.setdefault(a, []).append(struct.unpack("<f", b)[0])
            time.sleep(0.05)
        return {a: float(np.mean(v)) for a, v in data.items() if v}

    # 2) 开 → 关 → 采样对比
    wr(flag_addr, b"\x01")
    time.sleep(0.5)
    on_vals = sample(1.2)
    wr(flag_addr, b"\x00")
    time.sleep(0.5)
    off_vals = sample(1.2)
    wr(flag_addr, b"\x01")

    rows = []
    for a, von in on_vals.items():
        voff = off_vals.get(a)
        if not voff or voff < 5 or von < 5:
            continue
        ratio = von / voff
        rows.append((ratio, von, voff, a - 0x4B4))
    rows.sort(key=lambda r: -abs(r[0] - 1))
    print(f"可比较对象: {len(rows)}")
    print("最异常（开关开/关 功率比）前 15:")
    for ratio, von, voff, obj in rows[:15]:
        print(f"  obj {obj:#x}: 开 {von:.1f} W / 关 {voff:.1f} W  比值 {ratio:.2f}")
    print(f"\n（如果玩家车手生效，应出现比值 ≈ {mult:.2f} 的对象）")


if __name__ == "__main__":
    main()
