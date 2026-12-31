import ctypes
import ctypes.wintypes as wt
from pathlib import Path

BUILD = Path(r"D:\Desktop\work\pcm2026-汉化\build")
DIR = r"D:\Steam\steamapps\common\Pro Cycling Manager 2026\PCM\Binaries\Win64"
DLL = DIR + r"\GameCyclingDLL_Master.dll"

DBG = ctypes.WinDLL("dbghelp", use_last_error=True)
DBG.SymInitialize.argtypes = [wt.HANDLE, wt.LPCSTR, wt.BOOL]
DBG.SymInitialize.restype = wt.BOOL
DBG.SymLoadModuleEx.argtypes = [wt.HANDLE, wt.HANDLE, wt.LPCSTR, wt.LPCSTR, ctypes.c_ulonglong, wt.DWORD, ctypes.c_void_p, wt.DWORD]
DBG.SymLoadModuleEx.restype = ctypes.c_ulonglong
DBG.SymSetOptions(0x2 | 0x4 | 0x10 | 0x40000)


class SI(ctypes.Structure):
    _fields_ = [
        ("SizeOfStruct", wt.ULONG), ("TypeIndex", wt.ULONG), ("Reserved", ctypes.c_ulonglong * 2),
        ("Index", wt.ULONG), ("Size", wt.ULONG), ("ModBase", ctypes.c_ulonglong), ("Flags", wt.ULONG),
        ("Value", ctypes.c_ulonglong), ("Address", ctypes.c_ulonglong), ("Register", wt.ULONG),
        ("Scope", wt.ULONG), ("Tag", wt.ULONG), ("NameLen", wt.ULONG), ("MaxNameLen", wt.ULONG),
        ("Name", ctypes.c_char * 1024),
    ]


CB = ctypes.WINFUNCTYPE(wt.BOOL, ctypes.POINTER(SI), wt.DWORD, ctypes.c_void_p)
DBG.SymEnumSymbols.argtypes = [wt.HANDLE, ctypes.c_ulonglong, wt.LPCSTR, CB, ctypes.c_void_p]
DBG.SymEnumSymbols.restype = wt.BOOL
DBG.SymEnumTypes.argtypes = [wt.HANDLE, ctypes.c_ulonglong, CB, ctypes.c_void_p]
DBG.SymEnumTypes.restype = wt.BOOL

proc = ctypes.c_void_p(-1)
print("init", DBG.SymInitialize(proc, DIR.encode(), False))
base = DBG.SymLoadModuleEx(proc, None, DLL.encode(), None, 0x180000000, 0, None, 0)
print("module", hex(base))

syms = []


def cb_sym(p, size, ctx):
    s = p.contents
    try:
        syms.append(bytes(s.Name).split(b"\0")[0].decode("utf-8", "ignore"))
    except Exception:
        pass
    return True


ref = CB(cb_sym)
ok = DBG.SymEnumSymbols(proc, base, b"*", ref, None)
print("symbols", ok, len(syms))

types = []


def cb_type(p, size, ctx):
    s = p.contents
    try:
        types.append(bytes(s.Name).split(b"\0")[0].decode("utf-8", "ignore"))
    except Exception:
        pass
    return True


ref2 = CB(cb_type)
ok2 = DBG.SymEnumTypes(proc, base, ref2, None)
print("types", ok2, len(types))

(BUILD / "pdb_symbols.txt").write_text("\n".join(sorted(set(syms))), encoding="utf-8")
(BUILD / "pdb_types.txt").write_text("\n".join(sorted(set(types))), encoding="utf-8")

for label, names in (("SYMBOL", syms), ("TYPE", types)):
    keys = ("rider", "contract", "staff", "recruit", "transfer", "cyclist", "player", "coach", "scout")
    hits = [n for n in names if any(k in n.lower() for k in keys)]
    print(label, "hits", len(hits))
    for n in hits[:25]:
        print("  ", n)
