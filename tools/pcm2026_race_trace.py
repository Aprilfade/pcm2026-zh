#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PCM26 比赛函数「调用探针」：同时给多个比赛物理函数装计数器，判断谁在比赛里被调用。

做法（加载阶段绝对安全，不调用任何游戏函数）：
  entry → inc dword [counter] → 执行原函数前几条指令 → jmp 回原函数

用法：
  python tools/pcm2026_race_trace.py apply     # 游戏关闭时安装
  python tools/pcm2026_race_trace.py read      # 游戏运行/比赛中读取计数
  python tools/pcm2026_race_trace.py revert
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
STATE = ROOT / "build" / "race_trace_state.json"

# 候选函数（每帧/物理相关的 IRS3）
CANDIDATES = [
    ("OneLoop1_Cyclist", 0x613270),
    ("GetForce", 0x692DE0),
    ("GetForceFromWish", 0x690ED0),
    ("ComputeSpeedFromPower", 0x690470),
    ("GetCurrentWatts", 0x68C200),
    ("UpdatePower", 0x68E0A0),
    ("GetMaxPower", 0x68FF80),
    ("OneLoopPhysio", 0x5EB360),
    ("s_ComputeSpeedFromPower", 0x690800),
    ("s_ComputeSpeed_2_WithWatts", 0x68FAA0),
    ("GetCyclistSpeedAtMyPositionWithGivenPower", 0x690B20),
    ("ComputeSpeedRange", 0x68F060),
    ("OneLoop2", 0x6144E0),
]

CODE_RVA = 0x10AFEA2   # .cjkext 内的大片零区（可执行）
CODE_SIZE = 0x4000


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


def alloc_counters(data: bytes, n: int):
    """在可写段里找 n 个 16 对齐的零 dword 作为计数器。"""
    result = []
    for name, vs, va, rs, ro, ch in sections(data):
        if not (ch & 0x80000000):
            continue
        blob = data[ro:ro + rs]
        i = 0
        while i + 16 <= len(blob) and len(result) < n:
            if (va + i) % 16 == 0 and blob[i:i + 16] == b"\x00" * 16:
                result.append(va + i)
                i += 16
            else:
                i += 4
        if len(result) >= n:
            break
    if len(result) < n:
        raise SystemExit(f"可写空闲区不足：需要 {n} 个，找到 {len(result)} 个")
    return result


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


def safe_prefix(data: bytes, rva: int, min_len: int = 6):
    """从函数入口取足够长的、无 RIP/相对跳转的指令前缀。"""
    import capstone
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    md.detail = True
    from capstone import x86
    taken = 0
    for ins in md.disasm(data[off(data, rva):off(data, rva) + 32], rva):
        text = f"{ins.mnemonic} {ins.op_str}"
        bad = ins.mnemonic in ("jmp", "call", "ret", "jcc") or any(
            k in text for k in ("rip", "eip"))
        if bad and taken >= min_len:
            break
        if bad:
            return None
        taken += ins.size
        if taken >= min_len:
            return taken
    return None


def rel32(target: int, addr: int) -> bytes:
    return struct.pack("<i", target - (addr + 5))


def cmd_apply(args) -> None:
    if game_running():
        raise SystemExit("游戏正在运行，请完全退出后再安装探针")
    cands = CANDIDATES
    if getattr(args, "only", None):
        wanted = [x.strip() for x in args.only.split(",") if x.strip()]
        cands = [c for c in CANDIDATES if c[0] in wanted]
        if not cands:
            raise SystemExit(f"未知探针: {args.only}")
    data = bytearray(DLL.read_bytes())
    counters = alloc_counters(data, len(cands))
    backup = DLL.with_name(DLL.stem + ".bak-racetrace" + DLL.suffix)
    if not backup.exists():
        shutil.copy2(DLL, backup)
    code_cur = CODE_RVA
    patches = []
    for i, (name, rva) in enumerate(cands):
        prefix = safe_prefix(data, rva)
        if not prefix:
            print(f"[跳过] {name}: 入口前 {6} 字节内有 RIP/跳转指令")
            continue
        counter_rva = counters[i]
        stub_at = code_cur
        code_cur += 0x40
        stub = bytearray()
        # inc dword [rip+counter]
        a = stub_at + len(stub)
        stub += b"\xff\x05" + struct.pack("<i", counter_rva - (a + 6))
        # 复制原指令
        stub += bytes(data[off(data, rva):off(data, rva) + prefix])
        # jmp 回原函数
        a = stub_at + len(stub)
        stub += b"\xe9" + rel32(rva + prefix, a)
        # 写桩
        data[off(data, stub_at):off(data, stub_at) + len(stub)] = stub
        # 函数入口 jmp 桩（用 NOP 补齐被覆盖的原指令长度）
        entry = b"\xe9" + rel32(stub_at, rva)
        if len(entry) > prefix:
            print(f"[跳过] {name}: 前缀太短")
            continue
        data[off(data, rva):off(data, rva) + prefix] = entry + b"\x90" * (prefix - len(entry))
        patches.append({"name": name, "rva": hex(rva), "counter": hex(counter_rva),
                        "orig": bytes(data[off(data, rva):off(data, rva) + prefix]).hex()})
        print(f"[安装] {name} @ {rva:#x} 前缀 {prefix} 字节 → 桩 {stub_at:#x}")
    DLL.write_bytes(bytes(data))
    STATE.write_text(json.dumps({"patches": patches}, indent=1), encoding="utf-8")
    print(f"共安装 {len(patches)} 个探针，备份: {backup.name}")


def cmd_read(args) -> None:
    if not STATE.exists():
        raise SystemExit("没有探针状态文件")
    st = json.loads(STATE.read_text(encoding="utf-8"))
    try:
        out = subprocess.check_output(
            ["powershell", "-NoProfile", "-Command",
             "$p=Get-Process PCM-Win64-Shipping -ErrorAction SilentlyContinue|Select-Object -First 1;"
             "if($p){$m=$p.Modules|Where-Object{$_.ModuleName -like 'GameCyclingDLL*'}|Select-Object -First 1;"
             "Write-Output \"$($p.Id) $($m.BaseAddress.ToString('x'))\"}else{Write-Output ''}"],
            timeout=20, stderr=subprocess.DEVNULL,
        ).decode().strip()
    except Exception:
        out = ""
    if not out:
        raise SystemExit("游戏没运行")
    import ctypes
    import ctypes.wintypes as wt
    pid, base = out.split()
    pid = int(pid)
    base = int(base, 16)
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.OpenProcess.restype = wt.HANDLE
    h = k32.OpenProcess(0x0400 | 0x0010, False, pid)

    def rd(addr, n):
        buf = ctypes.create_string_buffer(n)
        got = ctypes.c_size_t(0)
        k32.ReadProcessMemory(h, ctypes.c_void_p(addr), buf, n, ctypes.byref(got))
        return buf.raw[:got.value]

    print(f"进程 {pid}")
    for p in st["patches"]:
        raw = rd(base + int(p["counter"], 16), 4)
        val = struct.unpack("<I", raw)[0] if len(raw) == 4 else None
        print(f"  {p['name']:22s} 调用次数: {val}")


def cmd_revert(args) -> None:
    if game_running():
        raise SystemExit("游戏正在运行，请退出后再还原")
    backup = DLL.with_name(DLL.stem + ".bak-racetrace" + DLL.suffix)
    if not backup.exists():
        raise SystemExit("找不到备份")
    shutil.copy2(backup, DLL)
    STATE.unlink(missing_ok=True)
    print("已还原 DLL")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["apply", "read", "revert"])
    ap.add_argument("--only", help="只安装指定名字的探针")
    args = ap.parse_args()
    {"apply": cmd_apply, "read": cmd_read, "revert": cmd_revert}[args.action](args)


if __name__ == "__main__":
    main()
