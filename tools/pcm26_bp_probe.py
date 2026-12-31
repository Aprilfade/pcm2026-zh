"""最小断点采样器（只读采样，不修改游戏数据）。

用途：在 HireStaff / FireStaff / ManageContractEnding 入口临时下 0xCC 断点，
命中后记录 rcx/rdx/r8/r9、栈、时间，立即恢复原字节并继续。

<游戏运行中> 执行：
    python tools/pcm26_bp_probe.py [--seconds 300] [--samples 8]

采样结果：build/staff_bp_samples.json
安全：断点字节命中后立即恢复；不修改任何参数；不调用任何游戏函数。
"""
from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes as wt
import json
import struct
import time
from pathlib import Path

BUILD = Path(r"D:\Desktop\work\pcm2026-汉化\build")
PROCESS_NAME = "pcm-win64-shipping.exe"
DLL_NAME = "gamecyclingdll"
IMG = 0x180000000

BP_RVAS = {
    0x4BAFF0: "GM2_CGameProcess_Staff::FireStaff",
    0x4BB7D0: "GM2_CGameProcess_Staff::HireStaff",
    0x4B9D30: "GM2_CGameProcess_Staff::ManageContractEnding",
}

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
psapi = ctypes.WinDLL("psapi", use_last_error=True)
k32.OpenProcess.restype = wt.HANDLE
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ReadProcessMemory.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.WriteProcessMemory.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.VirtualProtectEx.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wt.DWORD, ctypes.POINTER(wt.DWORD)]
k32.DebugSetProcessKillOnExit = k32.DebugSetProcessKillOnExit
k32.DebugSetProcessKillOnExit.argtypes = [wt.BOOL]
k32.DebugActiveProcess.argtypes = [wt.DWORD]
k32.DebugActiveProcess.restype = wt.BOOL
k32.DebugActiveProcessStop.argtypes = [wt.DWORD]
k32.DebugActiveProcessStop.restype = wt.BOOL
psapi.EnumProcesses.argtypes = [ctypes.POINTER(wt.DWORD), wt.DWORD, ctypes.POINTER(wt.DWORD)]
psapi.EnumProcessModulesEx.argtypes = [wt.HANDLE, ctypes.POINTER(wt.HMODULE), wt.DWORD, ctypes.POINTER(wt.DWORD), wt.DWORD]
psapi.GetModuleBaseNameW.argtypes = [wt.HANDLE, wt.HMODULE, wt.LPWSTR, wt.DWORD]
psapi.GetModuleBaseNameW.restype = wt.DWORD

PROCESS_ALL_ACCESS = 0x1F0FFF


def find_game() -> tuple[int, int] | None:
    arr = (wt.DWORD * 8192)()
    need = wt.DWORD()
    psapi.EnumProcesses(arr, ctypes.sizeof(arr), ctypes.byref(need))
    for i in range(need.value // 4):
        pid = int(arr[i])
        if not pid:
            continue
        h = k32.OpenProcess(PROCESS_ALL_ACCESS, False, pid)
        if not h:
            continue
        try:
            mods = (wt.HMODULE * 2048)()
            got = wt.DWORD()
            if not psapi.EnumProcessModulesEx(h, mods, ctypes.sizeof(mods), ctypes.byref(got), 0x03):
                continue
            name = ctypes.create_unicode_buffer(260)
            psapi.GetModuleBaseNameW(h, mods[0], name, 260)
            if name.value.lower() != PROCESS_NAME:
                continue
            for j in range(got.value // ctypes.sizeof(wt.HMODULE)):
                nm = ctypes.create_unicode_buffer(260)
                psapi.GetModuleBaseNameW(h, mods[j], nm, 260)
                if nm.value.lower().startswith(DLL_NAME):
                    return pid, int(mods[j])
            return pid, int(mods[0])
        finally:
            k32.CloseHandle(h)
    return None


# ---- DEBUG_EVENT / CONTEXT ----
class DEBUG_EVENT(ctypes.Structure):
    _fields_ = [
        ("dwDebugEventCode", wt.DWORD), ("dwProcessId", wt.DWORD), ("dwThreadId", wt.DWORD),
        ("u", ctypes.c_byte * 160),
    ]


class CONTEXT64(ctypes.Structure):
    _fields_ = [
        ("P1Home", ctypes.c_ulonglong), ("P2Home", ctypes.c_ulonglong), ("P3Home", ctypes.c_ulonglong),
        ("P4Home", ctypes.c_ulonglong), ("P5Home", ctypes.c_ulonglong), ("P6Home", ctypes.c_ulonglong),
        ("ContextFlags", wt.DWORD), ("MxCsr", wt.DWORD),
        ("SegCs", wt.WORD), ("SegDs", wt.WORD), ("SegEs", wt.WORD), ("SegFs", wt.WORD),
        ("SegGs", wt.WORD), ("SegSs", wt.WORD), ("EFlags", wt.DWORD),
        ("Dr0", ctypes.c_ulonglong), ("Dr1", ctypes.c_ulonglong), ("Dr2", ctypes.c_ulonglong),
        ("Dr3", ctypes.c_ulonglong), ("Dr6", ctypes.c_ulonglong), ("Dr7", ctypes.c_ulonglong),
        ("Rax", ctypes.c_ulonglong), ("Rcx", ctypes.c_ulonglong), ("Rdx", ctypes.c_ulonglong),
        ("Rbx", ctypes.c_ulonglong), ("Rsp", ctypes.c_ulonglong), ("Rbp", ctypes.c_ulonglong),
        ("Rsi", ctypes.c_ulonglong), ("Rdi", ctypes.c_ulonglong), ("R8", ctypes.c_ulonglong),
        ("R9", ctypes.c_ulonglong), ("R10", ctypes.c_ulonglong), ("R11", ctypes.c_ulonglong),
        ("R12", ctypes.c_ulonglong), ("R13", ctypes.c_ulonglong), ("R14", ctypes.c_ulonglong),
        ("R15", ctypes.c_ulonglong), ("Rip", ctypes.c_ulonglong),
        ("FltSave", ctypes.c_byte * 512),
        ("VectorRegister", ctypes.c_byte * 416), ("VectorControl", ctypes.c_ulonglong),
        ("DebugControl", ctypes.c_ulonglong), ("LastBranchToRip", ctypes.c_ulonglong),
        ("LastBranchFromRip", ctypes.c_ulonglong), ("LastExceptionToRip", ctypes.c_ulonglong),
        ("LastExceptionFromRip", ctypes.c_ulonglong),
    ]


CONTEXT_CONTROL = 0x00100001
CONTEXT_INTEGER = 0x00100002

k32.GetThreadContext.argtypes = [wt.HANDLE, ctypes.POINTER(CONTEXT64)]
k32.SetThreadContext.argtypes = [wt.HANDLE, ctypes.POINTER(CONTEXT64)]
k32.WaitForDebugEvent.argtypes = [ctypes.POINTER(DEBUG_EVENT), wt.DWORD]
k32.ContinueDebugEvent.argtypes = [wt.DWORD, wt.DWORD, wt.DWORD]
k32.OpenThread.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.OpenThread.restype = wt.HANDLE
k32.CloseHandle.argtypes = [wt.HANDLE]

EXCEPTION_DEBUG_EVENT = 1
CREATE_THREAD_DEBUG_EVENT = 2
CREATE_PROCESS_DEBUG_EVENT = 3
EXIT_THREAD_DEBUG_EVENT = 4
EXIT_PROCESS_DEBUG_EVENT = 5
LOAD_DLL_DEBUG_EVENT = 6
UNLOAD_DLL_DEBUG_EVENT = 7
OUTPUT_DEBUG_STRING_EVENT = 8
RIP_EVENT = 9

EXCEPTION_BREAKPOINT = 0x80000003
EXCEPTION_SINGLE_STEP = 0x80000004
DBG_CONTINUE = 0x00010002
DBG_EXCEPTION_NOT_HANDLED = 0x80010001

MEM_COMMIT = 0x1000


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seconds", type=int, default=300)
    ap.add_argument("--samples", type=int, default=8)
    args = ap.parse_args()

    info = find_game()
    if not info:
        print("找不到运行中的 PCM26")
        return
    pid, base = info
    print(f"pid={pid} base={base:#x}")

    h = k32.OpenProcess(PROCESS_ALL_ACCESS, False, pid)
    if not h:
        print("OpenProcess 失败", ctypes.get_last_error())
        return

    bps: dict[int, dict] = {}
    for rva, name in BP_RVAS.items():
        addr = base + rva
        orig = ctypes.create_string_buffer(1)
        got = ctypes.c_size_t(0)
        if not k32.ReadProcessMemory(wt.HANDLE(h), ctypes.c_void_p(addr), orig, 1, ctypes.byref(got)):
            print(f"读取断点地址失败: {name}")
            continue
        old = wt.DWORD(0)
        k32.VirtualProtectEx(wt.HANDLE(h), ctypes.c_void_p(addr), 1, 0x40, ctypes.byref(old))
        cc = ctypes.create_string_buffer(b"\xCC")
        k32.WriteProcessMemory(wt.HANDLE(h), ctypes.c_void_p(addr), cc, 1, ctypes.byref(got))
        k32.VirtualProtectEx(wt.HANDLE(h), ctypes.c_void_p(addr), 1, old.value, ctypes.byref(old))
        bps[addr] = {"name": name, "orig": orig.raw}

    if not bps:
        print("没有成功设置任何断点")
        return
    k32.DebugSetProcessKillOnExit(False)
    print("断点:", ", ".join(v["name"] for v in bps.values()))

    if not k32.DebugActiveProcess(pid):
        print("DebugActiveProcess 失败", ctypes.get_last_error())
        return

    ev = DEBUG_EVENT()
    samples = []
    t0 = time.time()
    restore: dict[int, int] = {}
    try:
        while True:
            if time.time() - t0 > args.seconds or len(samples) >= args.samples:
                break
            if not k32.WaitForDebugEvent(ctypes.byref(ev), 500):
                continue
            code = ev.dwDebugEventCode
            tid = ev.dwThreadId

            if code == EXCEPTION_DEBUG_EVENT:
                exc = ctypes.cast(ctypes.byref(ev.u, 0), ctypes.POINTER(wt.DWORD))[0]
                addr_raw = ctypes.string_at(ctypes.addressof(ev.u) + 16, 8)
                exc_addr = struct.unpack("<Q", addr_raw)[0]
                if exc == EXCEPTION_BREAKPOINT and exc_addr in bps:
                    th = k32.OpenThread(0x1FFFFF, False, tid)
                    ctx = CONTEXT64()
                    ctx.ContextFlags = CONTEXT_CONTROL | CONTEXT_INTEGER
                    k32.GetThreadContext(th, ctypes.byref(ctx))
                    # 栈采样
                    stack = []
                    for i in range(0, 0x80, 8):
                        buf = ctypes.create_string_buffer(8)
                        if k32.ReadProcessMemory(wt.HANDLE(h), ctypes.c_void_p(ctx.Rsp + i), buf, 8, ctypes.byref(ctypes.c_size_t(0))):
                            stack.append(hex(struct.unpack("<Q", buf.raw)[0]))
                    samples.append({
                        "time": time.strftime("%H:%M:%S"),
                        "bp": bps[exc_addr]["name"],
                        "rcx": hex(ctx.Rcx), "rdx": hex(ctx.Rdx), "r8": hex(ctx.R8), "r9": hex(ctx.R9),
                        "rip": hex(ctx.Rip), "rsp": hex(ctx.Rsp),
                        "stack": stack[:12],
                    })
                    print("hit", samples[-1]["bp"], samples[-1]["rcx"], samples[-1]["rdx"], samples[-1]["r8"], samples[-1]["r9"])
                    # 恢复原字节 + 单步
                    old = wt.DWORD(0)
                    k32.VirtualProtectEx(wt.HANDLE(h), ctypes.c_void_p(exc_addr), 1, 0x40, ctypes.byref(old))
                    k32.WriteProcessMemory(wt.HANDLE(h), ctypes.c_void_p(exc_addr), ctypes.create_string_buffer(bps[exc_addr]["orig"]), 1, ctypes.byref(ctypes.c_size_t(0)))
                    k32.VirtualProtectEx(wt.HANDLE(h), ctypes.c_void_p(exc_addr), 1, old.value, ctypes.byref(old))
                    ctx.Rip = exc_addr
                    ctx.EFlags |= 0x100
                    k32.SetThreadContext(th, ctypes.byref(ctx))
                    k32.CloseHandle(th)
                    restore[tid] = exc_addr
                    k32.ContinueDebugEvent(ev.dwProcessId, tid, DBG_CONTINUE)
                    continue
                if exc == EXCEPTION_SINGLE_STEP:
                    th = k32.OpenThread(0x1FFFFF, False, tid)
                    if th:
                        ctx = CONTEXT64()
                        ctx.ContextFlags = CONTEXT_CONTROL | CONTEXT_INTEGER
                        k32.GetThreadContext(th, ctypes.byref(ctx))
                        ctx.EFlags &= ~0x100  # 清 TF，避免单步风暴
                        k32.SetThreadContext(th, ctypes.byref(ctx))
                        k32.CloseHandle(th)
                    if tid in restore:
                        addr = restore.pop(tid)
                        old = wt.DWORD(0)
                        k32.VirtualProtectEx(wt.HANDLE(h), ctypes.c_void_p(addr), 1, 0x40, ctypes.byref(old))
                        k32.WriteProcessMemory(wt.HANDLE(h), ctypes.c_void_p(addr), ctypes.create_string_buffer(b"\xCC"), 1, ctypes.byref(ctypes.c_size_t(0)))
                        k32.VirtualProtectEx(wt.HANDLE(h), ctypes.c_void_p(addr), 1, old.value, ctypes.byref(old))
                    k32.ContinueDebugEvent(ev.dwProcessId, tid, DBG_CONTINUE)
                    continue
                k32.ContinueDebugEvent(ev.dwProcessId, tid, DBG_EXCEPTION_NOT_HANDLED)
                continue
            if code in (CREATE_PROCESS_DEBUG_EVENT, LOAD_DLL_DEBUG_EVENT):
                # 关闭句柄
                ctypes.cast(ctypes.byref(ev.u, 0), ctypes.POINTER(wt.HANDLE))
            k32.ContinueDebugEvent(ev.dwProcessId, tid, DBG_CONTINUE)
    finally:
        # 还原所有断点
        for addr, info2 in bps.items():
            old = wt.DWORD(0)
            k32.VirtualProtectEx(wt.HANDLE(h), ctypes.c_void_p(addr), 1, 0x40, ctypes.byref(old))
            k32.WriteProcessMemory(wt.HANDLE(h), ctypes.c_void_p(addr), ctypes.create_string_buffer(info2["orig"]), 1, ctypes.byref(ctypes.c_size_t(0)))
            k32.VirtualProtectEx(wt.HANDLE(h), ctypes.c_void_p(addr), 1, old.value, ctypes.byref(old))
        k32.DebugActiveProcessStop(pid)
        BUILD.mkdir(parents=True, exist_ok=True)
        (BUILD / "staff_bp_samples.json").write_text(json.dumps(samples, ensure_ascii=False, indent=1), encoding="utf-8")
        print("samples", len(samples), "-> build/staff_bp_samples.json")


if __name__ == "__main__":
    main()
