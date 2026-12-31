import ctypes
import ctypes.wintypes as wt
import struct
from pathlib import Path
import capstone

DIR = r"D:\Steam\steamapps\common\Pro Cycling Manager 2026\PCM\Binaries\Win64"
DLL = DIR + r"\GameCyclingDLL_Master.dll"
IMG = 0x180000000

DBG = ctypes.WinDLL("dbghelp", use_last_error=True)
DBG.SymInitialize.argtypes = [wt.HANDLE, wt.LPCSTR, wt.BOOL]
DBG.SymInitialize.restype = wt.BOOL
DBG.SymLoadModuleEx.argtypes = [wt.HANDLE, wt.HANDLE, wt.LPCSTR, wt.LPCSTR, ctypes.c_ulonglong, wt.DWORD, ctypes.c_void_p, wt.DWORD]
DBG.SymLoadModuleEx.restype = ctypes.c_ulonglong
DBG.SymEnumSymbols.argtypes = [wt.HANDLE, ctypes.c_ulonglong, wt.LPCSTR, ctypes.c_void_p, ctypes.c_void_p]
DBG.SymEnumSymbols.restype = wt.BOOL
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
assert DBG.SymInitialize(proc, DIR.encode(), False)
base = DBG.SymLoadModuleEx(proc, None, DLL.encode(), None, IMG, 0, None, 0)
syms = {}


def cb(p, size, ctx):
    s = p.contents
    try:
        n = bytes(s.Name).split(b"\0")[0].decode("utf-8", "ignore")
        if n and n not in syms:
            syms[n] = s.Address
    except Exception:
        pass
    return True


DBG.SymEnumSymbols(proc, base, b"*", CB(cb), None)
data = Path(DLL).read_bytes()
e = struct.unpack_from("<I", data, 0x3C)[0]
nsec = struct.unpack_from("<H", data, e + 6)[0]
opt = e + 24
sec_off = opt + struct.unpack_from("<H", data, e + 20)[0]
sections = []
for i in range(nsec):
    o = sec_off + i * 40
    vs, va, rs, ro = struct.unpack_from("<IIII", data, o + 8)
    sections.append((va, max(vs, rs), ro))


def rva2off(rva):
    for va, size, ro in sections:
        if va <= rva < va + size:
            return ro + (rva - va)
    return None


md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
md.detail = True

targets = [
    "LibGameManager_HireStaff",
    "LibGameManager_FireStaff",
    "LibGameManager_SignContract",
    "GM2_CGameProcess_Staff::HireStaff",
]
for t in targets:
    a = syms.get(t)
    print("==", t, hex(a) if a else "MISSING")
    if not a:
        continue
    rva = a - IMG
    off = rva2off(rva)
    if off is None:
        continue
    n = 0
    for ins in md.disasm(data[off:off + 220], IMG + rva):
        print(f"   {ins.address:#x}: {ins.mnemonic:8s} {ins.op_str}")
        n += 1
        if n > 45 or ins.mnemonic == "ret":
            break
    print()
