#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""找出玩家车手对象（按功率倍率跳变），然后读取它的体力(physio)字段，判断是否被外部修改器锁定。"""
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
PAGE = 4096

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.OpenProcess.restype = wt.HANDLE


class MBI(ctypes.Structure):
    _fields_ = [("BaseAddress", ctypes.c_ulonglong), ("AllocationBase", ctypes.c_ulonglong),
                ("AllocationProtect", wt.DWORD), ("__a1", wt.DWORD),
                ("RegionSize", ctypes.c_ulonglong), ("State", wt.DWORD),
                ("Protect", wt.DWORD), ("Type", wt.DWORD), ("__a2", wt.DWORD)]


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
    mult = struct.unpack("<f", rd(base + int(st["const"], 16), 4))[0]
    print("当前倍率:", mult)

    # 扫签名：[x] == [x+8]（功率双写）
    pages = set()
    cand_pages = {}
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
                m = (arr[:-2] == arr[2:]) & (arr[:-2] > 20) & (arr[:-2] < 6000)
                idx = np.nonzero(m)[0]
                for i in idx:
                    a = addr + int(i) * 4
                    p = a // PAGE * PAGE
                    pages.add(p)
                    cand_pages.setdefault(p, []).append(a - p)
        addr += size
        if addr > 0x7FFFFFFFFFFFFF or len(pages) > 4000:
            break
    page_list = sorted(pages)
    total = sum(len(v) for v in cand_pages.values())
    print("候选字段:", total, "页:", len(page_list))

    def sample():
        vals = {}
        for p in page_list:
            raw = rd(p, PAGE)
            arr = np.frombuffer(raw, dtype="<f4") if len(raw) >= PAGE else None
            if arr is None:
                continue
            for off in cand_pages.get(p, ()):
                if off + 4 <= PAGE:
                    vals[p + off] = float(arr[off // 4])
        return vals

    wr(flag_addr, b"\x01")
    time.sleep(0.4)
    on = sample()
    wr(flag_addr, b"\x00")
    time.sleep(0.15)
    off = sample()
    wr(flag_addr, b"\x01")
    rows = []
    for a, von in on.items():
        voff = off.get(a)
        if voff and voff > 5 and von > 5:
            rows.append((von / voff, von, voff, a - 0x4B4))
    rows.sort(key=lambda r: -r[0])
    print("\n功率跳变最大的对象（应≈倍率）:")
    for ratio, von, voff, obj in rows[:6]:
        print(f"  obj {obj:#x}: 开 {von:.1f} / 关 {voff:.1f} = {ratio:.2f}")
    if not rows:
        print("没有检测到跳变（可能没在骑/功率低）")
        return
    best = rows[0][3]
    print(f"\n玩家车手对象: {best:#x}")
    # 读取 physio 指针和能量字段
    ph = rd(best + 0x490, 8)
    if len(ph) != 8:
        print("读不到 physio 指针")
        return
    physio = struct.unpack("<Q", ph)[0]
    print(f"physio 对象: {physio:#x}")
    if not (0x10000 < physio < 0x7FFFFFFFFFFF):
        print("physio 指针无效")
        return
    raw = rd(physio + 0x20, 0x60)
    ints = list(struct.unpack("<%di" % (len(raw) // 4), raw))
    floats = list(struct.unpack("<%df" % (len(raw) // 4), raw))
    print("\nphysio 区域 float（+0x20 起）:")
    for i, f in enumerate(floats):
        off = 0x20 + i * 4
        if abs(f) > 1e-6 and abs(f) < 1e6:
            print(f"  +{off:#04x} = {f:.3f}")
    # 3 秒内采样这些 float 是否变化（判断是否被锁）
    print("\n3 秒内该对象 physio 字段变化情况:")
    keys = [0x20 + i * 4 for i, f in enumerate(floats) if abs(f) > 1e-6 and abs(f) < 1e6]
    series = {k: [] for k in keys}
    t0 = time.time()
    while time.time() - t0 < 3:
        raw = rd(physio + 0x20, 0x60)
        fl = struct.unpack("<%df" % (len(raw) // 4), raw)
        for k in keys:
            series[k].append(fl[(k - 0x20) // 4])
        time.sleep(0.1)
    for k in keys[:24]:
        v = series[k]
        print(f"  +{k:#04x}: min {min(v):.3f} max {max(v):.3f}  (变化 {'有' if max(v)-min(v) > 1e-4 else '无(疑似被锁)'})")


if __name__ == "__main__":
    main()
