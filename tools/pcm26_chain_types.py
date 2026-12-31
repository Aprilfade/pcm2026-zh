import ctypes
import ctypes.wintypes as wt
import struct
import importlib.util

DIR = r"D:\Steam\steamapps\common\Pro Cycling Manager 2026\PCM\Binaries\Win64"
DLL = DIR + r"\GameCyclingDLL_Master.dll"
IMG = 0x180000000

spec = importlib.util.spec_from_file_location("probe", r"D:\Desktop\work\pcm2026-汉化\tools\pcm26_chain_probe.py")
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)

pid, base = probe.find_game()
m = probe.Mem(pid)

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
            vts.setdefault(s.Address - IMG if s.Address >= IMG else s.Address, []).append(n)
    except Exception:
        pass
    return True


DBG.SymEnumSymbols(proc, IMG, b"*", CB(cb), None)

game = probe.u64(m, base + 0xDF3700)
mgr = probe.u64(m, game + 0xB08)
staff = probe.u64(m, mgr + 0x1FE0)
contract = probe.u64(m, mgr + 0x2000)

rows = [("manager", mgr), ("staff", staff), ("contract", contract), ("game", game)]
for label, obj in rows:
    raw = m.rd(obj, 8)
    vt = struct.unpack("<Q", raw)[0] if raw else 0
    rva = vt - base if vt >= base else vt
    names = vts.get(rva, [])
    print(f"{label:9s} obj={obj:#x} vt={vt:#x} rva={rva:#x} -> {names[:2]}")
