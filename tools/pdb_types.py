import ctypes
import ctypes.wintypes as wt
from pathlib import Path

DIR = r"D:\Steam\steamapps\common\Pro Cycling Manager 2026\PCM\Binaries\Win64"
DLL = DIR + r"\GameCyclingDLL_Master.dll"

DBG = ctypes.WinDLL("dbghelp", use_last_error=True)
DBG.SymInitialize.argtypes = [wt.HANDLE, wt.LPCSTR, wt.BOOL]
DBG.SymInitialize.restype = wt.BOOL
DBG.SymLoadModuleEx.argtypes = [wt.HANDLE, wt.HANDLE, wt.LPCSTR, wt.LPCSTR, ctypes.c_ulonglong, wt.DWORD, ctypes.c_void_p, wt.DWORD]
DBG.SymLoadModuleEx.restype = ctypes.c_ulonglong
DBG.SymGetTypeFromName.argtypes = [wt.HANDLE, ctypes.c_ulonglong, wt.LPCSTR, ctypes.c_void_p]
DBG.SymGetTypeFromName.restype = wt.BOOL
DBG.SymGetTypeInfo.argtypes = [wt.HANDLE, ctypes.c_ulonglong, wt.DWORD, ctypes.c_int, ctypes.c_void_p]
DBG.SymGetTypeInfo.restype = wt.BOOL

DBG.SymSetOptions(0x2 | 0x4 | 0x10 | 0x40000)


class SI(ctypes.Structure):
    _fields_ = [
        ("SizeOfStruct", wt.ULONG), ("TypeIndex", wt.ULONG), ("Reserved", ctypes.c_ulonglong * 2),
        ("Index", wt.ULONG), ("Size", wt.ULONG), ("ModBase", ctypes.c_ulonglong), ("Flags", wt.ULONG),
        ("Value", ctypes.c_ulonglong), ("Address", ctypes.c_ulonglong), ("Register", wt.ULONG),
        ("Scope", wt.ULONG), ("Tag", wt.ULONG), ("NameLen", wt.ULONG), ("MaxNameLen", wt.ULONG),
        ("Name", ctypes.c_char * 512),
    ]


TI_GET_SYMTAG = 0
TI_GET_SYMNAME = 1
TI_GET_LENGTH = 2
TI_GET_OFFSET = 10
TI_GET_CHILDRENCOUNT = 12
TI_GET_NUM_ELEMS = 9
TI_FINDCHILDREN = 7


class FCP(ctypes.Structure):
    _fields_ = [("Count", wt.ULONG), ("Start", wt.ULONG), ("ChildId", wt.ULONG * 1)]


proc = ctypes.c_void_p(-1)
assert DBG.SymInitialize(proc, DIR.encode(), False)
base = DBG.SymLoadModuleEx(proc, None, DLL.encode(), None, 0x180000000, 0, None, 0)
print("module", hex(base))


def type_from_name(name: str) -> int:
    buf = SI()
    buf.SizeOfStruct = ctypes.sizeof(SI)
    buf.MaxNameLen = 512
    if not DBG.SymGetTypeFromName(proc, base, name.encode(), ctypes.byref(buf)):
        return 0
    return buf.TypeIndex


def tag_of(tid: int) -> int:
    v = ctypes.c_int(0)
    DBG.SymGetTypeInfo(proc, base, tid, TI_GET_SYMTAG, ctypes.byref(v))
    return v.value


def length_of(tid: int) -> int:
    v = ctypes.c_ulonglong(0)
    DBG.SymGetTypeInfo(proc, base, tid, TI_GET_LENGTH, ctypes.byref(v))
    return v.value


def offset_of(tid: int) -> int:
    v = ctypes.c_ulong(0)
    DBG.SymGetTypeInfo(proc, base, tid, TI_GET_OFFSET, ctypes.byref(v))
    return v.value


def name_of(tid: int) -> str:
    p = ctypes.c_void_p(0)
    if not DBG.SymGetTypeInfo(proc, base, tid, TI_GET_SYMNAME, ctypes.byref(p)):
        return ""
    try:
        return ctypes.wstring_at(p.value)
    except Exception:
        return ""


def children_count(tid: int) -> int:
    v = ctypes.c_ulong(0)
    DBG.SymGetTypeInfo(proc, base, tid, TI_GET_CHILDRENCOUNT, ctypes.byref(v))
    return v.value


def find_children(tid: int, count: int) -> list[int]:
    if count <= 0:
        return []
    size = ctypes.sizeof(FCP) + (count - 1) * 4
    buf = ctypes.create_string_buffer(size)
    fc = FCP.from_buffer(buf)
    fc.Count = count
    fc.Start = 0
    if not DBG.SymGetTypeInfo(proc, base, tid, TI_FINDCHILDREN, ctypes.byref(fc)):
        return []
    return [fc.ChildId[i] for i in range(count)]


def dump_type(name: str, limit: int = 200) -> None:
    tid = type_from_name(name)
    if not tid:
        print(f"== {name}: NOT FOUND")
        return
    print(f"== {name}: typeid={tid} tag={tag_of(tid)} size={length_of(tid)} children={children_count(tid)}")
    kids = find_children(tid, children_count(tid))
    for k in kids[:limit]:
        nm = name_of(k)
        print(f"   +0x{offset_of(k):04X}  size={length_of(k):4d}  type={tag_of(k)}  {nm}")


for t in ("CCyclist", "CCyclistRoadPhysio", "CAbstractCyclistPhysio", "CSimulatedPlayerCyclist"):
    dump_type(t, 60)
