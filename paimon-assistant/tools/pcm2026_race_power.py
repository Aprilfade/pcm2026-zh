#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PCM26 比赛「功率加成」DLL 补丁（只对玩家控制的车手生效）

原理：
IRS3_CRoadCyclist::GetMaxPowerAvailable (0x690144) 内部会调用
IsHumanControlled 判断是否玩家车手；我们在函数末尾hook：
  若 human → 返回值 ×倍率（默认 1.5）
  否则原样返回
调用点在 0x6901c5；代码洞位于 .text 尾部 0xb9c82f。

用法：
  python tools/pcm2026_race_power.py apply [--mult 1.5]
  python tools/pcm2026_race_power.py revert
  python tools/pcm2026_race_power.py status
"""
from __future__ import annotations

import argparse
import json
import shutil
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

GAME = Path(r"D:\Steam\steamapps\common\Pro Cycling Manager 2026")
DLL = GAME / "PCM" / "Binaries" / "Win64" / "GameCyclingDLL_Master.dll"
STATE = ROOT / "build" / "race_power_patch.json"

CAVE = 0xB9C82F
SITE = 0x6901C5            # movaps xmm0, xmm7
RESUME = 0x6901D0          # movaps xmm7, [rsp+0x40]
IS_HUMAN = 0x5D5080
HUMAN_FLAG_OFF = 0x784


def pe_sections(data: bytes):
    pe = struct.unpack_from("<I", data, 60)[0]
    opt = pe + 24
    cnt = struct.unpack_from("<H", data, pe + 6)[0]
    st = opt + struct.unpack_from("<H", data, pe + 20)[0]
    return [struct.unpack_from("<IIII", data, st + i * 40 + 8) for i in range(cnt)]


def off(data: bytes, rva: int) -> int:
    for vs, va, rs, ro in pe_sections(data):
        if va <= rva < va + rs:
            return ro + rva - va
    raise SystemExit(f"RVA 不在段内: {rva:#x}")


def game_running() -> bool:
    import subprocess
    try:
        out = subprocess.check_output(
            ["powershell", "-NoProfile", "-Command",
             "(Get-Process PCM-Win64-Shipping -ErrorAction SilentlyContinue | Measure-Object).Count"],
            timeout=10,
        ).decode().strip()
        return out not in ("0", "")
    except Exception:
        return False


def build_stub(mult: float) -> bytes:
    from keystone import Ks, KS_ARCH_X86, KS_MODE_64
    ks = Ks(KS_ARCH_X86, KS_MODE_64)
    src = f"""
        mov rcx, rbx
        call {IS_HUMAN:#x}
        test eax, eax
        jz skip
        mulss xmm7, dword ptr [rip + const]
    skip:
        movaps xmm0, xmm7
        movss dword ptr [rbx + {HUMAN_FLAG_OFF:#x}], xmm7
        jmp {RESUME:#x}
    const:
        .long {struct.unpack('<I', struct.pack('<f', mult))[0]}
    """
    enc, _ = ks.asm(src, addr=CAVE, as_bytes=True)
    return bytes(enc)


def cmd_status(args) -> None:
    data = DLL.read_bytes()
    cur = data[off(data, SITE):off(data, SITE) + 8].hex()
    patched = cur.startswith("e9")
    print(f"DLL: {DLL}")
    print(f"site 字节: {cur}")
    print("功率加成补丁:", "已打" if patched else "未打")
    if STATE.exists():
        print("补丁记录:", STATE.read_text(encoding="utf-8"))


def cmd_apply(args) -> None:
    if game_running():
        raise SystemExit("游戏正在运行：请完全退出游戏后再打补丁（DLL 不能在运行时修改）")
    mult = float(args.mult)
    data = bytearray(DLL.read_bytes())
    site_off = off(data, SITE)
    original = bytes(data[site_off:site_off + 11])
    if original[0] == 0xE9:
        raise SystemExit("补丁已存在；如需换倍率先 revert")
    backup = DLL.with_name(DLL.stem + ".bak-racepower" + DLL.suffix)
    if not backup.exists():
        shutil.copy2(DLL, backup)
    stub = build_stub(mult)
    cave_off = off(data, CAVE)
    if len(stub) > 96:
        raise SystemExit(f"桩太长: {len(stub)}")
    data[cave_off:cave_off + 96] = stub + b"\x90" * (96 - len(stub))
    disp = CAVE - (SITE + 5)
    data[site_off:site_off + 5] = b"\xe9" + struct.pack("<i", disp)
    # site 剩余 6 字节保持原样（不会执行）
    DLL.write_bytes(bytes(data))
    STATE.write_text(json.dumps({"mult": mult, "site": hex(SITE), "cave": hex(CAVE),
                                 "original": original.hex()}, indent=1), encoding="utf-8")
    print(f"已打功率加成补丁：玩家车手最大功率 ×{mult}")
    print(f"备份: {backup.name}")


def cmd_revert(args) -> None:
    if game_running():
        raise SystemExit("游戏正在运行：请完全退出游戏后再还原")
    backup = DLL.with_name(DLL.stem + ".bak-racepower" + DLL.suffix)
    if backup.exists():
        shutil.copy2(backup, DLL)
    else:
        data = bytearray(DLL.read_bytes())
        site_off = off(data, SITE)
        data[site_off:site_off + 5] = b"\x0f\x28\xc7"
        DLL.write_bytes(bytes(data))
    STATE.unlink(missing_ok=True)
    print("已还原 DLL（撤销功率加成补丁）")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["apply", "revert", "status"])
    ap.add_argument("--mult", default="1.5")
    args = ap.parse_args()
    {"apply": cmd_apply, "revert": cmd_revert, "status": cmd_status}[args.action](args)


if __name__ == "__main__":
    main()
