#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PCM26 比赛「功率倍率」补丁（玩家车手）—— 针对真正每帧写当前功率的函数

目标：IRS3_CRoadCyclist::AdjustPowerToConstrainedAcceleration (0x690A00)
它每帧把计算出的当前功率写入 [cyclist+0x4b4] / [cyclist+0x4bc]。
我们在写入前拦截：
  开关=0（加载阶段/未开启）→ 原样
  开关=1（比赛中开启）→ 判断玩家车手 → 功率 × mult

用法：
  python tools/pcm2026_race_power2.py apply [--mult 1.5]
  python tools/pcm2026_race_power2.py revert
  python tools/pcm2026_race_power2.py status
  python tools/pcm2026_race_power2.py on|off|mult 2.0   # 运行时开关/倍率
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
STATE = ROOT / "build" / "race_power2_state.json"

CAVE = 0xB9C82F
SITE = 0x68E0DE
RESUME = 0x68E0EE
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


def find_writable(data: bytes, need: int = 32):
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


def build_stub(mult: float, flag_rva: int, const_rva: int,
               slot2_rva: int = 0, counter_rva: int = 0, target: str = "human") -> bytes:
    """功率钩子桩（x64，严格指令长度）。

    结构：
        cmp byte [rip+flag],0
        jz  STORE                ; 关掉时原样存储
        mov rcx,rbx ; call IsHuman ; test eax,eax
        jz  MUL_OR_STORE         ; all: 继续乘(所有车手)；human: 跳到 STORE(只玩家乘)
        mov [rip+slot2],rbx ; inc [rip+counter]
    MUL:  mulss xmm0,[rip+const]
    STORE: movss [rbx+0x4b4],xmm0
           movss [rbx+0x4bc],xmm0
           jmp RESUME
    """
    cave = bytearray()
    # 记录各跳转的占位位置
    def add_cmp_flag() -> int:
        p0 = CAVE + len(cave)
        cave.extend(b"\x80\x3d")
        cave.extend(struct.pack("<i", flag_rva - (p0 + 7)))
        cave.extend(b"\x00")
        return p0
    p_flag = add_cmp_flag()
    jz_flag_pos = len(cave)
    cave.extend(b"\x74\x00")
    cave.extend(b"\x48\x89\xd9")               # mov rcx,rbx
    p_call = CAVE + len(cave)
    cave.extend(b"\xe8")
    cave.extend(struct.pack("<i", IS_HUMAN - (p_call + 5)))
    cave.extend(b"\x85\xc0")                    # test eax,eax
    jz_human_pos = len(cave)
    cave.extend(b"\x74\x00")
    if slot2_rva:
        p = CAVE + len(cave)
        cave.extend(b"\x48\x89\x1d")
        cave.extend(struct.pack("<i", slot2_rva - (p + 7)))
    if counter_rva:
        p = CAVE + len(cave)
        cave.extend(b"\xff\x05")
        cave.extend(struct.pack("<i", counter_rva - (p + 6)))
    mul_pos = CAVE + len(cave)
    p = CAVE + len(cave)
    cave.extend(b"\xf3\x0f\x59\x05")
    cave.extend(struct.pack("<i", const_rva - (p + 8)))
    store_pos = CAVE + len(cave)
    cave.extend(b"\xf3\x0f\x11\x83\xb4\x04\x00\x00")
    cave.extend(b"\xf3\x0f\x11\x83\xbc\x04\x00\x00")
    p = CAVE + len(cave)
    cave.extend(b"\xe9")
    cave.extend(struct.pack("<i", RESUME - (p + 5)))
    # 回填 jz
    def rel8(target: int, ins_pos_byte: int) -> int:
        # jz 指令 2 字节：下一指令 = 指令首字节 + 2
        return (target - (CAVE + ins_pos_byte + 2)) & 0xFF
    cave[jz_flag_pos + 1] = rel8(store_pos, jz_flag_pos)
    jump_target = mul_pos if target == "all" else store_pos
    cave[jz_human_pos + 1] = rel8(jump_target, jz_human_pos)
    return bytes(cave)


def cmd_apply(args) -> None:
    if game_running():
        raise SystemExit("游戏正在运行，请完全退出后再打补丁")
    mult = float(args.mult)
    data = bytearray(DLL.read_bytes())
    if data[off(data, SITE)] == 0xE9:
        raise SystemExit("已有功率补丁；请先 revert")
    slot = find_writable(data, 64)
    flag_rva = slot
    const_rva = slot + 8
    slot2_rva = slot + 16
    counter_rva = slot + 24
    target = getattr(args, "target", "human")
    stub = build_stub(mult, flag_rva, const_rva, slot2_rva, counter_rva, target)
    if len(stub) > 96:
        raise SystemExit(f"桩太长 {len(stub)}")
    backup = DLL.with_name(DLL.stem + ".bak-racepower2" + DLL.suffix)
    if not backup.exists():
        shutil.copy2(DLL, backup)
    cave_off = off(data, CAVE)
    payload = bytearray(stub) + b"\x90" * (96 - len(stub))
    data[cave_off:cave_off + 96] = payload
    # 开关=0（默认关），倍率写在 .data
    struct.pack_into("<f", data, off(data, const_rva), mult)
    site_off = off(data, SITE)
    data[site_off:site_off + 5] = b"\xe9" + rel32(CAVE, SITE)
    DLL.write_bytes(bytes(data))
    STATE.write_text(json.dumps({"mult": mult, "target": target, "flag": hex(flag_rva), "const": hex(const_rva),
                                 "slot2": hex(slot2_rva), "counter": hex(counter_rva),
                                 "site": hex(SITE), "cave": hex(CAVE)}, indent=1), encoding="utf-8")
    print(f"已打功率倍率补丁：×{mult}（默认关闭，比赛中用 on 开启）")
    print(f"开关 {flag_rva:#x} | 倍率 {const_rva:#x}")
    print(f"备份: {backup.name}")


def cmd_revert(args) -> None:
    if game_running():
        raise SystemExit("游戏正在运行，请退出后再还原")
    backup = DLL.with_name(DLL.stem + ".bak-racepower2" + DLL.suffix)
    if not backup.exists():
        raise SystemExit("找不到备份")
    shutil.copy2(backup, DLL)
    STATE.unlink(missing_ok=True)
    print("已还原 DLL")


def cmd_status(args) -> None:
    data = DLL.read_bytes()
    print("site 字节:", data[off(data, SITE):off(data, SITE) + 8].hex())
    print("功率补丁:", "已打" if data[off(data, SITE)] == 0xE9 else "未打")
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


def write_proc(pid: int, addr: int, blob: bytes, protect_rw: bool) -> bool:
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.OpenProcess.restype = wt.HANDLE
    h = k32.OpenProcess(0x0400 | 0x0008 | 0x0010 | 0x0020, False, pid)
    if not h:
        return False
    old = ctypes.c_ulong(0)
    if protect_rw:
        k32.VirtualProtectEx(h, ctypes.c_void_p(addr), len(blob), 0x04, ctypes.byref(old))
    got = ctypes.c_size_t(0)
    ok = bool(k32.WriteProcessMemory(h, ctypes.c_void_p(addr), blob, len(blob), ctypes.byref(got)))
    if protect_rw:
        k32.VirtualProtectEx(h, ctypes.c_void_p(addr), len(blob), old.value, ctypes.byref(old))
    return ok


def read_proc(pid: int, addr: int, n: int) -> bytes:
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.OpenProcess.restype = wt.HANDLE
    h = k32.OpenProcess(0x0400 | 0x0010, False, pid)
    buf = ctypes.create_string_buffer(n)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(addr), buf, n, ctypes.byref(got))
    return buf.raw[:got.value]


def runtime(args) -> None:
    if not STATE.exists():
        raise SystemExit("补丁未安装")
    st = json.loads(STATE.read_text(encoding="utf-8"))
    info = game_info()
    if not info:
        raise SystemExit("游戏没有运行")
    pid, base = info
    flag_addr = base + int(st["flag"], 16)
    const_addr = base + int(st["const"], 16)
    action = args.run_cmd
    if action in ("on", "off"):
        ok = write_proc(pid, flag_addr, b"\x01" if action == "on" else b"\x00", protect_rw=False)
        print(f"功率加成已{'开启' if action == 'on' else '关闭'}（{flag_addr:#x}）{'✅' if ok else '❌写入失败'}")
    elif action == "mult":
        if not getattr(args, "value", None):
            raise SystemExit("用法: mult <数值>")
        mult = float(args.value)
        ok = write_proc(pid, const_addr, struct.pack("<f", mult), protect_rw=False)
        print(f"倍率已改为 ×{mult} {'✅' if ok else '❌写入失败'}")
    else:
        print(f"进程 {pid}")
        print("开关:", read_proc(pid, flag_addr, 1).hex())
        raw = read_proc(pid, const_addr, 4)
        print("倍率:", struct.unpack("<f", raw)[0] if len(raw) == 4 else "?")
        print("site 跳转:", read_proc(pid, base + SITE, 5).hex())


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["apply", "revert", "status", "on", "off", "mult", "read"])
    ap.add_argument("--mult", default="1.5")
    ap.add_argument("--target", choices=["human", "all"], default="human")
    ap.add_argument("value", nargs="?", help="mult 的数值")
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
