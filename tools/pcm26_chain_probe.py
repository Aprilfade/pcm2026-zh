"""PCM26 对象链只读探测器（不写任何游戏内存）。

用法：游戏运行后执行
    python tools/pcm26_chain_probe.py
输出：build/chain_probe.json + 控制台表格

链条（静态分析得到，待运行时验证）：
    base + 0xDF3700  → Game_Cycling::s_poGame
    [game + 0xB08]   → GameManager（Career/ProCyclist，待确认类型）
    [mgr + 0x1FE0]   → GM2_CGameProcess_Staff（员工系统）
    [mgr + 0x2000]   → GameProcess_Contract（合同系统）
    base + 0xDF3648  → CyclingBasic::s_poServerDB（DBS_CDatabaseData）
    base + 0xDF36F8  → Game_Cycling::s_poGUIManager（Gui_CWindowsManager）
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import json
import struct
from pathlib import Path

BUILD = Path(r"D:\Desktop\work\pcm2026-汉化\build")
PROCESS_NAME = "pcm-win64-shipping.exe"
DLL_NAME = "gamecyclingdll"

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
psapi = ctypes.WinDLL("psapi", use_last_error=True)
k32.OpenProcess.restype = wt.HANDLE
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
psapi.EnumProcesses.argtypes = [ctypes.POINTER(wt.DWORD), wt.DWORD, ctypes.POINTER(wt.DWORD)]
psapi.EnumProcessModulesEx.argtypes = [wt.HANDLE, ctypes.POINTER(wt.HMODULE), wt.DWORD, ctypes.POINTER(wt.DWORD), wt.DWORD]
psapi.GetModuleBaseNameW.argtypes = [wt.HANDLE, wt.HMODULE, wt.LPWSTR, wt.DWORD]
psapi.GetModuleBaseNameW.restype = wt.DWORD

PROCESS_QUERY_INFORMATION = 0x0400
PROCESS_VM_READ = 0x0010


def find_game() -> tuple[int, int] | None:
    arr = (wt.DWORD * 8192)()
    need = wt.DWORD()
    if not psapi.EnumProcesses(arr, ctypes.sizeof(arr), ctypes.byref(need)):
        return None
    for i in range(need.value // 4):
        pid = int(arr[i])
        if not pid:
            continue
        h = k32.OpenProcess(PROCESS_QUERY_INFORMATION | PROCESS_VM_READ, False, pid)
        if not h:
            continue
        try:
            mods = (wt.HMODULE * 2048)()
            got = wt.DWORD()
            if not psapi.EnumProcessModulesEx(h, mods, ctypes.sizeof(mods), ctypes.byref(got), 0x03):
                continue
            cnt = got.value // ctypes.sizeof(wt.HMODULE)
            name = ctypes.create_unicode_buffer(260)
            psapi.GetModuleBaseNameW(h, mods[0], name, 260)
            if name.value.lower() != PROCESS_NAME:
                continue
            for j in range(cnt):
                nm = ctypes.create_unicode_buffer(260)
                psapi.GetModuleBaseNameW(h, mods[j], nm, 260)
                if nm.value.lower().startswith(DLL_NAME):
                    return pid, int(mods[j])
            return pid, int(mods[0])
        finally:
            k32.CloseHandle(h)
    return None


class Mem:
    def __init__(self, pid: int):
        self.h = k32.OpenProcess(PROCESS_QUERY_INFORMATION | PROCESS_VM_READ, False, pid)

    def rd(self, addr: int, n: int) -> bytes | None:
        buf = ctypes.create_string_buffer(n)
        got = ctypes.c_size_t(0)
        ok = k32.ReadProcessMemory(wt.HANDLE(self.h), ctypes.c_void_p(addr), buf, n, ctypes.byref(got))
        return buf.raw[: got.value] if ok and got.value == n else None


class MBI(ctypes.Structure):
    _fields_ = [
        ("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
        ("AllocationProtect", wt.DWORD), ("PartitionId", wt.WORD), ("__pad", wt.WORD),
        ("RegionSize", ctypes.c_size_t), ("State", wt.DWORD), ("Protect", wt.DWORD), ("Type", wt.DWORD),
    ]


def region_info(m: Mem, addr: int) -> dict:
    mbi = MBI()
    ok = k32.VirtualQueryEx(wt.HANDLE(m.h), ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi))
    if not ok:
        return {"valid": False}
    state = {0x1000: "MEM_COMMIT", 0x10000: "MEM_FREE", 0x2000: "MEM_RESERVE"}.get(mbi.State, hex(mbi.State))
    typ = {0x20000: "MEM_PRIVATE", 0x1000000: "MEM_IMAGE", 0x40000: "MEM_MAPPED"}.get(mbi.Type, hex(mbi.Type))
    return {
        "valid": True, "base": hex(mbi.BaseAddress or 0), "size": mbi.RegionSize,
        "state": state, "type": typ, "protect": hex(mbi.Protect),
    }


def u64(m: Mem, addr: int) -> int:
    raw = m.rd(addr, 8)
    return struct.unpack("<Q", raw)[0] if raw else 0


def ptr_ok(v: int) -> bool:
    return 0x10000 < v < 0x7FFFFFFFFFFF


def main() -> None:
    info = find_game()
    if not info:
        print("找不到运行中的 PCM26（PCM-Win64-Shipping.exe）")
        return
    pid, base = info
    m = Mem(pid)
    print(f"pid={pid} GameCyclingDLL base={base:#x}")

    def val(a):
        return u64(m, a)

    chain: dict[str, dict] = {}
    game = val(base + 0xDF3700)
    chain["s_poGame"] = {"addr": hex(base + 0xDF3700), "ptr": hex(game),
                          "ok": ptr_ok(game), **({} if not ptr_ok(game) else region_info(m, game))}
    if ptr_ok(game):
        mgr = val(game + 0xB08)
        chain["manager(+0xB08)"] = {"ptr": hex(mgr), "ok": ptr_ok(mgr),
                                    **({} if not ptr_ok(mgr) else region_info(m, mgr))}
        if ptr_ok(mgr):
            staff = val(mgr + 0x1FE0)
            contract = val(mgr + 0x2000)
            chain["staff(+0x1FE0)"] = {"ptr": hex(staff), "ok": ptr_ok(staff),
                                       **({} if not ptr_ok(staff) else region_info(m, staff))}
            chain["contract(+0x2000)"] = {"ptr": hex(contract), "ok": ptr_ok(contract),
                                          **({} if not ptr_ok(contract) else region_info(m, contract))}
    for name, rva in (("s_poServerDB", 0xDF3648), ("s_poGUIManager", 0xDF36F8), ("s_poDBManager", 0xDF3708)):
        p = val(base + rva)
        chain[name] = {"addr": hex(base + rva), "ptr": hex(p), "ok": ptr_ok(p),
                       **({} if not ptr_ok(p) else region_info(m, p))}

    BUILD.mkdir(parents=True, exist_ok=True)
    (BUILD / "chain_probe.json").write_text(json.dumps({"pid": pid, "base": hex(base), "chain": chain}, ensure_ascii=False, indent=1), encoding="utf-8")
    for k, v in chain.items():
        print(f"{k:16s} {v}")


if __name__ == "__main__":
    main()
