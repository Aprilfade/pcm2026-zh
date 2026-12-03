#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PCM26 比赛「速度倍率」补丁（玩家车手，最终速度 ×mult）

链路：ComputeSpeedFromPower → s_ComputeSpeedFromPowerAndSpeedRange（含速度上限截断）
本补丁在截断后的最终返回值上乘倍率：
  入口 0x690470 保存 this（车手指针）
  入口 0x6905F0 保存 rcx（候选车手指针）
  结尾 0x6907C1 处：开关开 + IsHumanControlled → xmm0 *= mult

用法：
  python tools/pcm2026_race_speed2.py apply [--mult 1.3]
  python tools/pcm2026_race_speed2.py revert
  python tools/pcm2026_race_speed2.py status
  python tools/pcm2026_race_speed2.py on|off|mult 1.5|read
"""
from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes as wt
import json
import shutil
import struct
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GAME = Path(r"D:\Steam\steamapps\common\Pro Cycling Manager 2026")
DLL = GAME / "PCM" / "Binaries" / "Win64" / "GameCyclingDLL_Master.dll"
STATE = ROOT / "build" / "race_speed2_state.json"

CAVE = 0x10AFEA2          # .cjkext 零区（可执行）
ENTRY_A = 0x690470        # ComputeSpeedFromPower 入口（5 字节可覆盖）
ENTRY_B = 0x6905F0        # s_ComputeSpeedFromPowerAndSpeedRange 入口（8 字节可覆盖）
EPI = 0x6907C1            # movaps xmm0, xmm8（4）/ 下一条 movaps xmm8,[rsp+0xb0]（9）
EPI_NEXT = 0x6907CE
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


def find_writable(data: bytes, need: int = 64):
    for name, vs, va, rs, ro, ch in sections(data):
        if not (ch & 0x80000000):
            continue
        blob = data[ro:ro + rs]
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


def rel32(target: int, addr: int) -> bytes:
    return struct.pack("<i", target - (addr + 5))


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


def build(mult: float, flag: int, const: int, slotA: int, slotB: int, counter: int, target: str = 'human'):
    cave = bytearray()
    # ---- cave A: 保存 this（ComputeSpeedFromPower 入口）----
    a = CAVE
    cave += b"\x48\x89\x0d" + struct.pack("<i", slotA - (a + 7))    # mov [slotA], rcx
    cave += b"\x48\x89\x5c\x24\x08"                                  # mov [rsp+8], rbx（原第一条）
    a = CAVE + len(cave)
    cave += b"\xe9" + rel32(0x690475, a)
    entryA = b"\xe9" + rel32(CAVE, ENTRY_A)
    entryB = b"\x90" * 5

    # ---- cave C: 最终速度处理 ----
    startC = CAVE + len(cave)
    cave += b"\x41\x0f\x28\xc0"                                      # movaps xmm0, xmm8
    a = CAVE + len(cave)
    cave += b"\x80\x3d" + struct.pack("<i", flag - (a + 7)) + b"\x00"  # cmp byte [flag],0
    jz1 = len(cave)
    cave += b"\x74\x00"
    if target == "human":
        a = CAVE + len(cave)
        cave += b"\x48\x8b\x0d" + struct.pack("<i", slotA - (a + 7))     # mov rcx,[slotA]
        cave += b"\x48\x85\xc9"                                          # test rcx,rcx
        jz2 = len(cave)
        cave += b"\x74\x00"
        cave += b"\x48\x89\xc8"                                          # mov rax, rcx
        cave += b"\x48\xc1\xe8\x2f"                                      # shr rax, 47
        cave += b"\x48\x85\xc0"                                          # test rax, rax
        jae_j = len(cave)
        cave += b"\x75\x00"
        a = CAVE + len(cave)
        cave += b"\xe8" + rel32(IS_HUMAN, a)
        cave += b"\x85\xc0"
        jz3 = len(cave)
        cave += b"\x74\x00"
        a = CAVE + len(cave)
        cave += b"\xff\x05" + struct.pack("<i", counter - (a + 6))
        a = CAVE + len(cave)
        cave += b"\x48\x89\x0d" + struct.pack("<i", slotB - (a + 7))
        jz_list = [jz2, jz3]
        jae_list = [jae_j]
    else:
        a = CAVE + len(cave)
        cave += b"\xff\x05" + struct.pack("<i", counter - (a + 6))
        jz_list = []
        jae_list = []
    a = CAVE + len(cave)
    cave += b"\xf3\x0f\x59\x05" + struct.pack("<i", const - (a + 8)) # mulss xmm0,[const]
    orig = CAVE + len(cave)
    cave += b"\x44\x0f\x28\x84\x24\xb0\x00\x00\x00"               # movaps xmm8, [rsp+0xb0]
    a = CAVE + len(cave)
    cave += b"\xe9" + rel32(EPI_NEXT, a)
    cave[jz1 + 1] = (orig - (CAVE + jz1 + 2)) & 0xFF
    for jp in jz_list:
        cave[jp + 1] = (orig - (CAVE + jp + 2)) & 0xFF
    for jp in jae_list:
        cave[jp + 1] = (orig - (CAVE + jp + 2)) & 0xFF
    epi_patch = b"\xe9" + rel32(startC, EPI)
    return bytes(cave), entryA, entryB, epi_patch


def cmd_apply(args) -> None:
    if game_running():
        raise SystemExit("游戏正在运行，请完全退出后再打补丁")
    mult = float(args.mult)
    data = bytearray(DLL.read_bytes())
    if data[off(data, ENTRY_A)] == 0xE9:
        raise SystemExit("已有速度补丁；请先 revert")
    slot = find_writable(data, 64)
    flag, const = slot, slot + 8
    slotA, slotB, counter = slot + 16, slot + 24, slot + 32
    cave, entryA, entryB, epi_patch = build(mult, flag, const, slotA, slotB, counter, args.target)
    if len(cave) > 0x400:
        raise SystemExit(f"cave 太长 {len(cave)}")
    backup = DLL.with_name(DLL.stem + ".bak-racespeed2" + DLL.suffix)
    if not backup.exists():
        shutil.copy2(DLL, backup)
    data[off(data, CAVE):off(data, CAVE) + len(cave)] = cave
    data[off(data, ENTRY_A):off(data, ENTRY_A) + 5] = entryA
    data[off(data, EPI):off(data, EPI) + 5] = epi_patch
    struct.pack_into("<f", data, off(data, const), mult)
    DLL.write_bytes(bytes(data))
    STATE.write_text(json.dumps({"mult": mult, "target": args.target, "flag": hex(flag), "const": hex(const),
                                 "slotA": hex(slotA), "slotB": hex(slotB), "counter": hex(counter),
                                 "cave": hex(CAVE)}, indent=1), encoding="utf-8")
    print(f"已打速度倍率补丁：最终速度 ×{mult}（默认关闭）")
    print(f"开关 {flag:#x} | 倍率 {const:#x} | 备份: {backup.name}")


def cmd_revert(args) -> None:
    if game_running():
        raise SystemExit("游戏正在运行，请退出后再还原")
    backup = DLL.with_name(DLL.stem + ".bak-racespeed2" + DLL.suffix)
    if not backup.exists():
        raise SystemExit("找不到备份")
    shutil.copy2(backup, DLL)
    STATE.unlink(missing_ok=True)
    print("已还原 DLL")


def cmd_status(args) -> None:
    data = DLL.read_bytes()
    print("入口A:", data[off(data, ENTRY_A):off(data, ENTRY_A) + 5].hex())
    print("入口B:", data[off(data, ENTRY_B):off(data, ENTRY_B) + 5].hex())
    print("结尾:", data[off(data, EPI):off(data, EPI) + 5].hex())
    print("速度补丁:", "已打" if data[off(data, EPI)] == 0xE9 else "未打")
    if STATE.exists():
        print(STATE.read_text(encoding="utf-8"))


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


def runtime(args) -> None:
    st = json.loads(STATE.read_text(encoding="utf-8"))
    info = game_info()
    if not info:
        raise SystemExit("游戏没有运行")
    pid, base = info
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.OpenProcess.restype = wt.HANDLE
    h = k32.OpenProcess(0x0400 | 0x0008 | 0x0010 | 0x0020, False, pid)

    def rd(a, n):
        b = ctypes.create_string_buffer(n)
        g = ctypes.c_size_t(0)
        k32.ReadProcessMemory(h, ctypes.c_void_p(a), b, n, ctypes.byref(g))
        return b.raw[:g.value]

    def wr(a, blob):
        old = ctypes.c_ulong(0)
        k32.VirtualProtectEx(h, ctypes.c_void_p(a), len(blob), 0x04, ctypes.byref(old))
        g = ctypes.c_size_t(0)
        ok = bool(k32.WriteProcessMemory(h, ctypes.c_void_p(a), blob, len(blob), ctypes.byref(g)))
        k32.VirtualProtectEx(h, ctypes.c_void_p(a), len(blob), old.value, ctypes.byref(old))
        return ok

    flag = base + int(st["flag"], 16)
    const = base + int(st["const"], 16)
    slotA = base + int(st["slotA"], 16)
    slotB = base + int(st["slotB"], 16)
    counter = base + int(st["counter"], 16)
    action = args.run_cmd
    if action in ("on", "off"):
        ok = wr(flag, b"\x01" if action == "on" else b"\x00")
        print(f"速度加成已{'开启' if action == 'on' else '关闭'} {'✅' if ok else '❌'}")
    elif action == "mult":
        mult = float(args.value)
        ok = wr(const, struct.pack("<f", mult))
        print(f"倍率已改为 ×{mult} {'✅' if ok else '❌'}")
    else:
        print(f"进程 {pid}")
        print("开关:", rd(flag, 1).hex())
        print("倍率:", struct.unpack("<f", rd(const, 4))[0])
        print("this 指针(slotA):", hex(struct.unpack("<Q", rd(slotA, 8))[0]))
        print("候选指针(slotB):", hex(struct.unpack("<Q", rd(slotB, 8))[0]))
        print("生效次数:", struct.unpack("<I", rd(counter, 4))[0])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["apply", "revert", "status", "on", "off", "mult", "read"])
    ap.add_argument("--mult", default="1.3")
    ap.add_argument("--target", choices=["human", "all"], default="human", help="human=只玩家; all=所有车手")
    ap.add_argument("value", nargs="?")
    args = ap.parse_args()
    if args.action in ("on", "off", "mult", "read"):
        args.run_cmd = args.action
        runtime(args)
    elif args.action == "apply":
        cmd_apply(args)
    elif args.action == "revert":
        cmd_revert(args)
    else:
        cmd_status(args)


if __name__ == "__main__":
    main()
