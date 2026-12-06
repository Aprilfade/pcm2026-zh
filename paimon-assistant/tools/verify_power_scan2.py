#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""客观验证功率倍率（v2）：交替开关，按页批量采样，找出随开关变化的车手对象。"""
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
    h = k32.OpenProcess(PROC, False, pid)
    print("pid:", pid)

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
    print("倍率:", mult)

    # 1) 扫签名 [x] == [x+8]
    pages = set()
    candidates = []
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
                m = (arr[:-2] == arr[2:]) & (arr[:-2] > 30) & (arr[:-2] < 3000)
                idx = np.nonzero(m)[0]
                for i in idx:
                    a = addr + int(i) * 4
                    candidates.append(a)
                    pages.add(a // PAGE * PAGE)
                    if len(candidates) > 60000:
                        break
        addr += size
        if addr > 0x7FFFFFFFFFFFFF or len(candidates) > 60000:
            break
    print("候选字段:", len(candidates), "页数:", len(pages))
    page_list = sorted(pages)
    cand_set = set(candidates)
    # 每页内候选偏移
    page_cands = {}
    for a in candidates:
        p = a // PAGE * PAGE
        page_cands.setdefault(p, []).append(a - p)

    def sample_page():
        vals = {}
        for p in page_list:
            raw = rd(p, PAGE)
            if len(raw) < PAGE:
                continue
            arr = np.frombuffer(raw, dtype="<f4")
            np.save  # noqa
            for off in page_cands.get(p, ()):  # type: ignore
                if off + 4 <= len(raw):
                    vals[p + off] = float(struct.unpack_from("<f", raw, off)[0])
        return vals

    on_acc = {}
    off_acc = {}
    cycles = 4
    for c in range(cycles):
        wr(flag_addr, b"\x01")
        time.sleep(0.35)
        for a, v in sample_page().items():
            on_acc.setdefault(a, []).append(v)
        wr(flag_addr, b"\x00")
        time.sleep(0.35)
        for a, v in sample_page().items():
            off_acc.setdefault(a, []).append(v)
    wr(flag_addr, b"\x01")

    rows = []
    for a, onvs in on_acc.items():
        offvs = off_acc.get(a)
        if not offvs or len(onvs) < cycles or len(offvs) < cycles:
            continue
        on = float(np.mean(onvs))
        off = float(np.mean(offvs))
        if off < 5 or on < 5 or on > 5000:
            continue
        ratio = on / off
        # 每次循环都要有类似提升（稳定性）
        per = [onvs[i] / offvs[i] for i in range(min(len(onvs), len(offvs))) if offvs[i] > 5 and onvs[i] > 5]
        if not per:
            continue
        stable = sum(1 for r in per if 1.4 < r < 3.2)
        if stable >= max(2, len(per) - 1):
            rows.append((ratio, on, off, a - 0x4B4, stable, len(per)))
    rows.sort(key=lambda r: abs(r[0] - mult))
    print(f"稳定候选: {len(rows)}")
    for ratio, on, off, obj, stable, total in rows[:20]:
        print(f"  obj {obj:#x}: 开 {on:.1f}W / 关 {off:.1f}W 比值 {ratio:.2f}（稳定 {stable}/{total}）")
    hit = [r for r in rows if 1.6 <= r[0] <= 2.5]
    print(f"\n比值接近倍率({mult})的对象数: {len(hit)}")
    for ratio, on, off, obj, stable, total in hit[:10]:
        print(f"  ★ obj {obj:#x}  开 {on:.1f}W / 关 {off:.1f}W  比值 {ratio:.2f}")


if __name__ == "__main__":
    main()
