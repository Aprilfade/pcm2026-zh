#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PCM26 比赛速度加成「运行时开关」工具

游戏运行时，把开关字节写入 DLL 的 .data（默认 0=关闭）：
  on    开启速度加成（进入比赛后使用）
  off   关闭
  status 查看状态

用法：
  python tools/pcm2026_race_toggle.py on
  python tools/pcm2026_race_toggle.py off
  python tools/pcm2026_race_toggle.py status
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes
import json
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / "build" / "race_speed_state.json"


def game_info():
    try:
        out = subprocess.check_output(
            ["powershell", "-NoProfile", "-Command",
             "$p=Get-Process PCM-Win64-Shipping -ErrorAction SilentlyContinue | Select-Object -First 1;"
             "if($p){$m=$p.Modules|Where-Object{$_.ModuleName -like 'GameCyclingDLL*'}|Select-Object -First 1;"
             "Write-Output \"$($p.Id) $($m.BaseAddress.ToString('x'))\"} else { Write-Output '' }"],
            timeout=20, stderr=subprocess.DEVNULL,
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


def open_proc(pid):
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.OpenProcess.restype = ctypes.wintypes.HANDLE
    k32.OpenProcess.argtypes = [ctypes.wintypes.DWORD, ctypes.wintypes.BOOL, ctypes.wintypes.DWORD]
    return k32, k32.OpenProcess(0x0400 | 0x0008 | 0x0010 | 0x0020, False, pid)


def read_mem(k32, h, addr, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(addr), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]


def write_mem(k32, h, addr, data: bytes) -> bool:
    got = ctypes.c_size_t(0)
    ok = k32.WriteProcessMemory(h, ctypes.c_void_p(addr), data, len(data), ctypes.byref(got))
    return bool(ok)


def load_state():
    if not STATE.exists():
        raise SystemExit("没有补丁状态文件，请先运行 pcm2026_race_speed.py apply")
    return json.loads(STATE.read_text(encoding="utf-8"))


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("用法: pcm2026_race_toggle.py on|off|status")
    action = sys.argv[1]
    st = load_state()
    flag_rva = int(st["flag"], 16)
    info = game_info()
    if not info:
        raise SystemExit("游戏没有运行（请先进比赛再开启）")
    pid, base = info
    k32, h = open_proc(pid)
    if not h:
        raise SystemExit("无法打开游戏进程")
    if action == "mult":
        if len(sys.argv) < 3:
            raise SystemExit("用法: pcm2026_race_toggle.py mult <数值>")
        mult = float(sys.argv[2])
        import struct as _struct
        const_rva = int(st["const"], 16)
        addr = base + const_rva
        old = ctypes.c_ulong(0)
        k32.VirtualProtectEx(h, ctypes.c_void_p(addr), 4, 0x04, ctypes.byref(old))
        got = ctypes.c_size_t(0)
        data = _struct.pack("<f", mult)
        ok = bool(k32.WriteProcessMemory(h, ctypes.c_void_p(addr), data, 4, ctypes.byref(got)))
        k32.VirtualProtectEx(h, ctypes.c_void_p(addr), 4, old.value, ctypes.byref(old))
        print(f"倍率已改为 ×{mult}（地址 {addr:#x}）")
        if not ok:
            print("写入失败")
        return
    if action in ("on", "off"):
        val = b"\x01" if action == "on" else b"\x00"
        ok = write_mem(k32, h, base + flag_rva, val)
        print(f"速度加成已{'开启' if action == 'on' else '关闭'}"
              f"（进程 {pid}，开关地址 {base + flag_rva:#x}）")
        if not ok:
            print("写入失败：可能权限不足或地址错误")
    else:
        raw = read_mem(k32, h, base + flag_rva, 1)
        print(f"进程 {pid} | 开关地址 {base + flag_rva:#x}")
        print(f"当前开关值: {raw.hex() if raw else '读取失败'}")
        # 同时确认补丁入口是否在内存
        data = read_mem(k32, h, base + 0x6929E0, 5)
        print("入口跳转:", data.hex() if data else "读取失败")


if __name__ == "__main__":
    main()
