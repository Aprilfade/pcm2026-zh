from pathlib import Path
import ctypes
import ctypes.wintypes as wt

DIR = r"D:\Steam\steamapps\common\Pro Cycling Manager 2026\PCM\Binaries\Win64"
DLL = DIR + r"\GameCyclingDLL_Master.dll"

DBG = ctypes.WinDLL("dbghelp", use_last_error=True)
DBG.SymInitialize.argtypes = [wt.HANDLE, wt.LPCSTR, wt.BOOL]
DBG.SymInitialize.restype = wt.BOOL
DBG.SymLoadModuleEx.argtypes = [wt.HANDLE, wt.HANDLE, wt.LPCSTR, wt.LPCSTR, ctypes.c_ulonglong, wt.DWORD, ctypes.c_void_p, wt.DWORD]
DBG.SymLoadModuleEx.restype = ctypes.c_ulonglong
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


CB = ctypes.WINFUNCTYPE(wt.BOOL, ctypes.POINTER(SI), wt.DWORD, ctypes.c_void_p)
DBG.SymEnumTypes.argtypes = [wt.HANDLE, ctypes.c_ulonglong, CB, ctypes.c_void_p]
DBG.SymEnumTypes.restype = wt.BOOL

TI_GET_SYMTAG = 0
TI_GET_SYMNAME = 1
TI_GET_LENGTH = 2
TI_GET_OFFSET = 10
TI_GET_CHILDRENCOUNT = 12
TI_FINDCHILDREN = 7


class FCP(ctypes.Structure):
    _fields_ = [("Count", wt.ULONG), ("Start", wt.ULONG), ("ChildId", wt.ULONG * 1)]


proc = ctypes.c_void_p(-1)
assert DBG.SymInitialize(proc, DIR.encode(), False)
base = DBG.SymLoadModuleEx(proc, None, DLL.encode(), None, 0x180000000, 0, None, 0)
print("module", hex(base))

types: dict[str, list[int]] = {}


def cb(p, size, ctx):
    s = p.contents
    try:
        nm = bytes(s.Name).split(b"\0")[0].decode("utf-8", "ignore")
        if nm:
            types.setdefault(nm, []).append(s.TypeIndex)
    except Exception:
        pass
    return True


ref = CB(cb)
DBG.SymEnumTypes(proc, base, ref, None)
print("types", len(types))


def info_int(tid, kind):
    v = ctypes.c_ulong(0)
    DBG.SymGetTypeInfo(proc, base, tid, kind, ctypes.byref(v))
    return v.value


def name_of(tid):
    p = ctypes.c_void_p(0)
    if DBG.SymGetTypeInfo(proc, base, tid, TI_GET_SYMNAME, ctypes.byref(p)) and p.value:
        try:
            return ctypes.wstring_at(p.value)
        except Exception:
            return ""
    return ""


def find_children(tid, count):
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


def dump(name, limit=80):
    ids = types.get(name) or []
    if not ids:
        print(f"== {name}: not in types")
        return
    best = None
    for tid in ids:
        cnt = info_int(tid, TI_GET_CHILDRENCOUNT)
        size = info_int(tid, TI_GET_LENGTH)
        print(f"   cand id={tid} tag={info_int(tid, TI_GET_SYMTAG)} size={size} children={cnt}")
        if cnt and (best is None or size > best[1]):
            best = (tid, size, cnt)
    if not best:
        print(f"== {name}: all forward decls")
        return
    tid, size, cnt = best
    print(f"== {name}: id={tid} size={size} children={cnt}")
    for k in find_children(tid, cnt)[:limit]:
        nm = name_of(k)
        print(f"   +0x{info_int(k, TI_GET_OFFSET):04X} {nm}")


for t in ("CCyclistRoadPhysio", "CAbstractCyclistPhysio", "CSimulatedPlayerCyclist"):
    dump(t, 60)

# 搜索成员名里带 speed/power/energy/hr/weight 的类型
import re
keys = re.compile(r"(speed|power|watt|energy|heart|hr|weight|fatigue|form)", re.I)
for tname in ("CCyclistRoadPhysio", "CAbstractCyclistPhysio"):
    tid = types.get(tname, [0])[0]
    cnt = info_int(tid, TI_GET_CHILDRENCOUNT)
    for k in find_children(tid, cnt):
        nm = name_of(k)
        if keys.search(nm):
            print(f"[{tname}] +0x{info_int(k, TI_GET_OFFSET):04X} {nm}")
