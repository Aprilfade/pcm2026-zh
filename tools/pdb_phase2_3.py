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
proc = ctypes.c_void_p(-1)
DBG.SymInitialize(proc, DIR.encode(), False)
base = DBG.SymLoadModuleEx(proc, None, DLL.encode(), None, IMG, 0, None, 0)
syms = {}


def cb(p, size, ctx):
    s = p.contents
    try:
        n = bytes(s.Name).split(b"\0")[0].decode("utf-8", "ignore")
        if n:
            syms.setdefault(n, (s.Address, s.Size, s.TypeIndex))
    except Exception:
        pass
    return True


DBG.SymEnumSymbols(proc, base, b"*", CB(cb), None)

TI_GET_SYMNAME, TI_GET_TYPE = 1, 3


def tname(tid, depth=0):
    if not tid or depth > 3:
        return ""
    p = ctypes.c_void_p(0)
    if DBG.SymGetTypeInfo(proc, base, tid, TI_GET_SYMNAME, ctypes.byref(p)) and p.value:
        return ctypes.wstring_at(p.value)
    v = ctypes.c_ulong(0)
    if DBG.SymGetTypeInfo(proc, base, tid, TI_GET_TYPE, ctypes.byref(v)) and v.value:
        return tname(v.value, depth + 1)
    return ""


for n in ("Game_Cycling::s_poGame", "CyclingBasic::s_poServerDB", "Game_Cycling::s_poGUIManager",
          "Game_Cycling::s_poDBManager", "Game_Cycling::s_poShellManager", "Game_Cycling::s_poMenuEngine"):
    a = syms.get(n)
    if a:
        print(f"{n}: rva={a[0]-IMG:#x} typeid={a[2]} -> {tname(a[2])}")

data = Path(DLL).read_bytes()
e = struct.unpack_from("<I", data, 0x3C)[0]
nsec = struct.unpack_from("<H", data, e + 6)[0]
opt = e + 24
sec_off = opt + struct.unpack_from("<H", data, e + 20)[0]
sections = []
for i in range(nsec):
    o = sec_off + i * 40
    vs, va, rs, ro = struct.unpack_from("<IIII", data, o + 8)
    sections.append((va, max(vs, rs), ro, data[o:o + 8].rstrip(b"\0").decode("latin1")))


def rva2off(rva):
    for va, size, ro, nm in sections:
        if va <= rva < va + size:
            return ro + (rva - va)
    return None


tv, ts, to, _ = next(s for s in sections if s[3] == ".text")
blob = data[to:to + ts]
by_addr = sorted((v[0] - IMG, k) for k, v in syms.items() if v[0] >= IMG)


def owner(rva):
    lo, hi = 0, len(by_addr) - 1
    ans = ""
    while lo <= hi:
        mid = (lo + hi) // 2
        if by_addr[mid][0] <= rva:
            ans = by_addr[mid][1]
            lo = mid + 1
        else:
            hi = mid - 1
    return ans


def xrefs(target):
    out = []
    for i in range(len(blob) - 5):
        if blob[i] != 0xE8:
            continue
        rel = struct.unpack_from("<i", blob, i + 1)[0]
        a = tv + i
        if a + 5 + rel == target:
            out.append(a)
    return out


print("\n== GUI xrefs")
for label, target in (("Gui_CManager ctor", 0x6FED10), ("AddWidgetInterface", 0x701D00),
                      ("AddCustomComponent", 0x702120), ("Gui_CComponent ctor", 0x6E4A70)):
    hs = xrefs(target)
    print(f"-- {label} ({len(hs)})")
    for h in hs[:10]:
        print(f"   {h:#x} {owner(h)}")

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
md.detail = True
print("\n== Gui_CManager::GetwidgetInterface 参数/返回（前 60 条）")
a = syms["Gui_CManager::GetwidgetInterface"][0]
rva = a - IMG
off = rva2off(rva)
n = 0
for ins in md.disasm(data[off:off + 260], IMG + rva):
    print(f"   {ins.address:#x}: {ins.mnemonic:8s} {ins.op_str}")
    n += 1
    if n > 60 or ins.mnemonic == "ret":
        break
