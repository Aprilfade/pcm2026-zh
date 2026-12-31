import ctypes
import ctypes.wintypes as wt
import struct
from pathlib import Path

DIR = r"D:\Steam\steamapps\common\Pro Cycling Manager 2026\PCM\Binaries\Win64"
DLL = DIR + r"\GameCyclingDLL_Master.dll"
IMG = 0x180000000

# 复用 probe 的附加逻辑
import importlib.util
spec = importlib.util.spec_from_file_location("probe", r"D:\Desktop\work\pcm2026-汉化\tools\pcm26_chain_probe.py")
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)

info = probe.find_game()
if not info:
    print("no game")
    raise SystemExit
pid, base = info
m = probe.Mem(pid)

# PDB 符号：vftable 名字
DBG = ctypes.WinDLL("dbghelp", use_last_error=True)
DBG.SymInitialize.argtypes = [wt.HANDLE, wt.LPCSTR, wt.BOOL]
DBG.SymLoadModuleEx.argtypes = [wt.HANDLE, wt.HANDLE, wt.LPCSTR, wt.LPCSTR, ctypes.c_ulonglong, wt.DWORD, ctypes.c_void_p, wt.DWORD]
DBG.SymLoadModuleEx.restype = ctypes.c_ulonglong
DBG.SymEnumSymbols.argtypes = [wt.HANDLE, ctypes.c_ulonglong, wt.LPCSTR, ctypes.c_void_p, ctypes.c_void_p]
DBG.SymSetOptions(0x2 | 0x4 | 0x10 | 0x40000)


class SI(ctypes.Structure):
    _fields_ = [
        ("SizeOfStruct", wt.ULONG), ("TypeIndex", wt.ULONG), ("Reserved", ctypes.c_ulonglong * 2),
        ("Index", wt.ULONG), ("Size", wt.ULONG), ("ModBase", ctypes.c_ulonglong), ("Flags", wt.ULONG),
        ("Value", ctypes.c_ulonglong), ("Address", ctypes.c_ulonglong), ("Register", wt.ULONG),
        ("Scope", wt.ULONG), ("Tag", wt.ULONG), ("NameLen", wt.ULONG), ("MaxNameLen", wt.ULONG),
        ("Name", ctypes.c_char * 512),
    ]


CB = ctypes.WINFUNCTYPE(wt.BOOL, ctypes.POINTER(SI), wt.DWORD, ctypes.c_void_p)
proc = ctypes.c_void_p(-1)
DBG.SymInitialize(proc, DIR.encode(), False)
DBG.SymLoadModuleEx(proc, None, DLL.encode(), None, IMG, 0, None, 0)
vts = {}


def cb(p, size, ctx):
    s = p.contents
    try:
        n = bytes(s.Name).split(b"\0")[0].decode("utf-8", "ignore")
        if n.endswith("`vftable'"):
            vts[n] = (s.Address - IMG) if s.Address >= IMG else s.Address
    except Exception:
        pass
    return True


DBG.SymEnumSymbols(proc, base if False else IMG and 0x180000000, b"*", CB(cb), None)

game = probe.u64(m, base + 0xDF3700)
srvdb = probe.u64(m, base + 0xDF3648)
gui = probe.u64(m, base + 0xDF36F8)
dbm = probe.u64(m, base + 0xDF3708)

for label, obj, want in (
    ("s_poGame", game, ("Game_Cycling::`vftable'", "Game_Cycling::CGame::`vftable'")),
    ("s_poServerDB", srvdb, ("DBS_CDatabaseData::`vftable'",)),
    ("s_poGUIManager", gui, ("Gui_CWindowsManager::`vftable'",)),
    ("s_poDBManager", dbm, ("DBS_CManager::`vftable'",)),
):
    if not obj:
        print(label, "null")
        continue
    raw = m.rd(obj, 8)
    vt = struct.unpack("<Q", raw)[0] if raw else 0
    rva = vt - base
    names = [n for n, v in vts.items() if v == rva]
    print(f"{label}: obj={obj:#x} vt={vt:#x} rva={rva:#x} match={names[:3]}")
