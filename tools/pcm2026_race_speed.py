#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PCM26 比赛「速度加成」补丁（带运行时开关，加载阶段零风险）

目标：IRS3_CRoadCyclist::GetSpeedFromWish (0x6929E0)
- 入口：把 this 保存到 .data 槽（不调用任何游戏函数，加载期安全）
- 返回前：先检查开关字节
     开关 = 0（默认/加载阶段）→ 原样返回
     开关 = 1（进入比赛后由外部工具开启）→ 判断 IsHumanControlled：
          玩家车手 → 期望速度 × mult
          其他车手 → 原样

开关由 tools/pcm2026_race_toggle.py 在游戏运行时写入。

用法：
  python tools/pcm2026_race_speed.py apply [--mult 1.15]
  python tools/pcm2026_race_speed.py revert
  python tools/pcm2026_race_speed.py status
"""
from __future__ import annotations

import argparse
import json
import shutil
import struct
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GAME = Path(r"D:\Steam\steamapps\common\Pro Cycling Manager 2026")
DLL = GAME / "PCM" / "Binaries" / "Win64" / "GameCyclingDLL_Master.dll"
STATE = ROOT / "build" / "race_speed_state.json"

CAVE = 0xB9C82F
ENTRY = 0x6929E0
ENTRY_BACK = 0x6929EB
RESULT = 0x692A19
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


def find_writable(dll_data: bytes, need: int = 48):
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


def game_running() -> bool:
    try:
        out = subprocess.check_output(
            ["powershell", "-NoProfile", "-Command",
             "(Get-Process PCM-Win64-Shipping -ErrorAction SilentlyContinue | Measure-Object).Count"],
            timeout=10, stderr=subprocess.DEVNULL,
        ).decode().strip()
        return out not in ("0", "")
    except Exception:
        return False


def rel32(target: int, addr: int) -> bytes:
    return struct.pack("<i", target - (addr + 5))


def build_patches(mult: float, slot_rva: int, flag_rva: int):
    cave = bytearray()

    # cave1: 保存 this + 复原入口前 3 条指令（不调用游戏函数）
    a = CAVE
    cave += b"\x48\x89\x0d" + struct.pack("<i", slot_rva - (a + 7))   # mov [rip+slot], rcx
    cave += b"\x4c\x8b\xdc"                                            # mov r11, rsp
    cave += b"\x48\x83\xec\x58"                                        # sub rsp, 0x58
    cave += b"\x49\x8d\x43\x18"                                        # lea rax, [r11+0x18]
    a = CAVE + len(cave)
    cave += b"\xe9" + rel32(ENTRY_BACK, a)
    start2 = CAVE + len(cave)

    # cave2: 开关检查 → human 检查 → 倍率
    cave += b"\xf3\x0f\x10\x44\x24\x68"                                # movss xmm0,[rsp+0x68]
    a = CAVE + len(cave)
    cave += b"\x80\x3d" + struct.pack("<i", flag_rva - (a + 7)) + b"\x00"  # cmp byte [rip+flag],0
    jz_flag = len(cave)
    cave += b"\x74\x00"                                                # jz skip
    a = CAVE + len(cave)
    cave += b"\x48\x8b\x0d" + struct.pack("<i", slot_rva - (a + 7))    # mov rcx,[rip+slot]
    a = CAVE + len(cave)
    cave += b"\xe8" + rel32(IS_HUMAN, a)
    cave += b"\x85\xc0"                                                 # test eax,eax
    jz_human = len(cave)
    cave += b"\x74\x00"                                                 # jz skip
    mul_pos = len(cave)
    cave += b"\xf3\x0f\x59\x05" + b"\x00\x00\x00\x00"                   # mulss xmm0,[rip+const]
    skip_addr = CAVE + len(cave)
    cave += b"\x48\x83\xc4\x58\xc3"                                     # add rsp,0x58; ret
    const_rva = CAVE + len(cave)
    cave += struct.pack("<f", mult)
    cave[jz_flag + 1] = (skip_addr - (CAVE + jz_flag + 2)) & 0xFF
    cave[jz_human + 1] = (skip_addr - (CAVE + jz_human + 2)) & 0xFF
    struct.pack_into("<i", cave, mul_pos + 4, const_rva - (CAVE + mul_pos + 8))

    entry_patch = b"\xe9" + rel32(CAVE, ENTRY)
    result_patch = b"\xe9" + rel32(start2, RESULT)
    return bytes(cave), entry_patch, result_patch


def cmd_apply(args) -> None:
    if game_running():
        raise SystemExit("游戏正在运行，请完全退出后再打补丁")
    mult = float(args.mult)
    data = bytearray(DLL.read_bytes())
    if data[off(data, ENTRY)] == 0xE9:
        raise SystemExit("已有速度补丁；请先 revert")
    slot = find_writable(data, 48)
    flag = slot + 16
    cave, entry_patch, result_patch = build_patches(mult, slot, flag)
    if len(cave) > 96:
        raise SystemExit(f"cave 太长 {len(cave)}")
    backup = DLL.with_name(DLL.stem + ".bak-racespeed" + DLL.suffix)
    if not backup.exists():
        shutil.copy2(DLL, backup)
    data[off(data, CAVE):off(data, CAVE) + len(cave)] = cave
    data[off(data, ENTRY):off(data, ENTRY) + 5] = entry_patch
    data[off(data, RESULT):off(data, RESULT) + 5] = result_patch
    DLL.write_bytes(bytes(data))
    const_rva = CAVE + len(cave) - 4
    STATE.write_text(json.dumps({"mult": mult, "slot": hex(slot), "flag": hex(flag),
                                 "const": hex(const_rva)}, indent=1),
                     encoding="utf-8")
    print(f"已打速度补丁：×{mult}（默认关闭，进比赛后用 toggle 开启）")
    print(f"this 槽: {slot:#x} | 开关: {flag:#x} | 备份: {backup.name}")


def cmd_revert(args) -> None:
    if game_running():
        raise SystemExit("游戏正在运行，请退出后再还原")
    backup = DLL.with_name(DLL.stem + ".bak-racespeed" + DLL.suffix)
    if not backup.exists():
        raise SystemExit("找不到备份")
    shutil.copy2(backup, DLL)
    STATE.unlink(missing_ok=True)
    print("已还原 DLL")


def cmd_status(args) -> None:
    data = DLL.read_bytes()
    print("入口字节:", data[off(data, ENTRY):off(data, ENTRY) + 8].hex())
    print("返回点字节:", data[off(data, RESULT):off(data, RESULT) + 8].hex())
    print("速度补丁:", "已打" if data[off(data, ENTRY)] == 0xE9 else "未打")
    if STATE.exists():
        print(STATE.read_text(encoding="utf-8"))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["apply", "revert", "status"])
    ap.add_argument("--mult", default="1.15")
    args = ap.parse_args()
    {"apply": cmd_apply, "revert": cmd_revert, "status": cmd_status}[args.action](args)


if __name__ == "__main__":
    main()
