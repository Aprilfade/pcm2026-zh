#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PCM26 比赛功率 hook「诊断版」：带调用计数器，验证函数是否被调用。

在 GetMaxPowerAvailable 末尾 hook：
- 玩家车手：计数 human++，功率 ×mult
- AI 车手：计数 ai++
计数器放在 DLL 可写段（.data）的空闲区，进入比赛后读取计数即可判断：
  human 计数 > 0 → 玩家车手分支确实在走
  两者都为 0 → 该函数在个人模式比赛中根本不被调用，需要换 hook 点

用法：
  python tools/pcm2026_race_probe.py apply [--mult 3.0]
  python tools/pcm2026_race_probe.py read      # 游戏运行时读取计数
  python tools/pcm2026_race_probe.py revert
"""
from __future__ import annotations

import argparse
import json
import shutil
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GAME = Path(r"D:\Steam\steamapps\common\Pro Cycling Manager 2026")
DLL = GAME / "PCM" / "Binaries" / "Win64" / "GameCyclingDLL_Master.dll"
STATE = ROOT / "build" / "race_probe.json"

CAVE = 0xB9C82F
SITE = 0x6901C5
RESUME = 0x6901D0
IS_HUMAN = 0x5D5080


def sections(data: bytes):
    pe = struct.unpack_from("<I", data, 60)[0]
    opt = pe + 24
    cnt = struct.unpack_from("<H", data, pe + 6)[0]
    st = opt + struct.unpack_from("<H", data, pe + 20)[0]
    out = []
    for i in range(cnt):
        base = st + i * 40
        name = data[base:base + 8].rstrip(b"\0").decode("ascii", "ignore")
        vs, va, rs, ro = struct.unpack_from("<IIII", data, base + 8)
        chars = struct.unpack_from("<I", data, base + 36)[0]
        out.append((name, vs, va, rs, ro, chars))
    return out


def off(data: bytes, rva: int) -> int:
    for name, vs, va, rs, ro, ch in sections(data):
        if va <= rva < va + rs:
            return ro + rva - va
    raise SystemExit(f"RVA 不在段内: {rva:#x}")


def find_writable(dll_data: bytes, need: int = 64):
    for name, vs, va, rs, ro, ch in sections(dll_data):
        if not (ch & 0x80000000):
            continue
        blob = dll_data[ro:ro + rs]
        run = 0
        start = 0
        for i, b in enumerate(blob):
            if b == 0:
                if run == 0:
                    start = i
                run += 1
                if run >= need and (va + start) % 16 == 0:
                    return va + start
            else:
                run = 0
    raise SystemExit("找不到可写空闲区")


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


def build_stub(mult: float, counter_rva: int, mult_rva: int) -> bytes:
    def rel32(target, ins_addr):
        return struct.pack("<i", target - (ins_addr + 5))

    code = bytearray()
    # mov rcx, rbx
    code += b"\x48\x89\xd9"
    # call IsHuman
    call_addr = CAVE + len(code)
    code += b"\xe8" + rel32(IS_HUMAN, call_addr)
    # test eax,eax ; jz skip
    code += b"\x85\xc0"
    jz_pos = CAVE + len(code)
    code += b"\x74\x00"  # placeholder
    # inc dword [rip + d_human]
    inc1 = CAVE + len(code)
    code += b"\xff\x05" + struct.pack("<i", counter_rva - (inc1 + 6))
    # mulss xmm7, [rip+mult]
    mul = CAVE + len(code)
    code += b"\xf3\x0f\x59\x3d" + struct.pack("<i", mult_rva - (mul + 8))
    # jmp after
    jmp1 = CAVE + len(code)
    code += b"\xeb\x00"
    # skip: inc dword [rip+d_ai]
    skip_addr = CAVE + len(code)
    inc2 = CAVE + len(code)
    code += b"\xff\x05" + struct.pack("<i", (counter_rva + 4) - (inc2 + 6))
    after = CAVE + len(code)
    # patch jz/jmp rel8
    code[jz_pos - CAVE + 1] = skip_addr - (jz_pos + 2)
    code[jmp1 - CAVE + 1] = after - (jmp1 + 2)
    # movaps xmm0, xmm7
    code += b"\x0f\x28\xc7"
    # movss [rbx+0x784], xmm7
    code += b"\xf3\x0f\x11\xbb\x84\x07\x00\x00"
    # jmp RESUME
    jmp2 = CAVE + len(code)
    code += b"\xe9" + rel32(RESUME, jmp2)
    return bytes(code)


def cmd_apply(args) -> None:
    info = game_info()
    if info:
        raise SystemExit("游戏正在运行，请先完全退出再打补丁")
    mult = float(args.mult)
    data = bytearray(DLL.read_bytes())
    counter_rva = find_writable(data, 64)
    mult_rva = CAVE + 80  # 常量放在代码洞尾部（只读段可读）
    site_off = off(data, SITE)
    if data[site_off] == 0xE9:
        raise SystemExit("已有 hook，请先 revert")
    backup = DLL.with_name(DLL.stem + ".bak-raceprobe" + DLL.suffix)
    if not backup.exists():
        shutil.copy2(DLL, backup)
    stub = build_stub(mult, counter_rva, mult_rva)
    if len(stub) > 80:
        raise SystemExit(f"桩太长 {len(stub)}")
    cave_off = off(data, CAVE)
    payload = bytearray(stub)
    payload += b"\x90" * (80 - len(stub))
    payload += struct.pack("<f", mult)
    data[cave_off:cave_off + len(payload)] = payload
    disp = CAVE - (SITE + 5)
    data[site_off:site_off + 5] = b"\xe9" + struct.pack("<i", disp)
    DLL.write_bytes(bytes(data))
    STATE.write_text(json.dumps({"mult": mult, "counter_rva": hex(counter_rva),
                                 "counter_off": hex(off(data, counter_rva)),
                                 "mult_rva": hex(mult_rva)}, indent=1), encoding="utf-8")
    print(f"已打诊断补丁：倍率 ×{mult}")
    print(f"计数器 RVA: {counter_rva:#x}（human, ai）")
    print(f"备份: {backup.name}")
    print("进比赛骑 20 秒后运行 read 命令查看计数")


def cmd_read(args) -> None:
    info = game_info()
    if not info:
        raise SystemExit("游戏没运行")
    st = json.loads(STATE.read_text(encoding="utf-8"))
    pid, base = info
    import ctypes
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    h = k32.OpenProcess(0x0400 | 0x0010, False, pid)
    def read(addr, size):
        buf = ctypes.create_string_buffer(size)
        got = ctypes.c_size_t(0)
        k32.ReadProcessMemory(h, ctypes.c_void_p(addr), buf, size, ctypes.byref(got))
        return buf.raw[:got.value]
    rva = int(st["counter_rva"], 16)
    raw = read(base + rva, 8)
    human, ai = struct.unpack("<II", raw) if len(raw) == 8 else (None, None)
    print(f"进程 {pid} 基址 {base:#x}")
    print(f"玩家车手分支调用次数: {human}")
    print(f"AI 车手分支调用次数: {ai}")


def cmd_revert(args) -> None:
    if game_info():
        raise SystemExit("游戏正在运行，请先退出")
    backup = DLL.with_name(DLL.stem + ".bak-raceprobe" + DLL.suffix)
    if backup.exists():
        shutil.copy2(backup, DLL)
    STATE.unlink(missing_ok=True)
    print("已还原 DLL")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["apply", "read", "revert"])
    ap.add_argument("--mult", default="3.0")
    args = ap.parse_args()
    {"apply": cmd_apply, "read": cmd_read, "revert": cmd_revert}[args.action](args)


if __name__ == "__main__":
    main()
