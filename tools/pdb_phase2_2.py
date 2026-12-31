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


md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
md.detail = True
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


# 1) 0xDF3648/0xDF3700 附近数据符号
print("== data symbols 0xDF3640-0xDF4200")
rows = []
for n, (a, sz, ti) in syms.items():
    if a >= IMG:
        rva = a - IMG
        if 0xDF3640 <= rva <= 0xDF4200:
            rows.append((rva, n, sz, ti))
for rva, n, sz, ti in sorted(rows):
    print(f"  {rva:#x} size={sz} type={ti} {n}")

# 2) xrefs to staff functions
print("\n== xrefs (call rel32)")
text = next((s for s in sections if s[3] == ".text"), None)
tv, ts, to = text[0], text[1], text[2]
blob = data[to:to + ts]
for label, target in (
    ("HireStaff", 0x4BB7D0),
    ("FireStaff", 0x4BAFF0),
    ("ManageContractEnding", 0x4B9D30),
    ("LibGameManager_HireStaff", 0x0E5D90),
    ("LibGameManager_FireStaff", 0x0E5D00),
):
    hits = []
    for i in range(len(blob) - 5):
        if blob[i] != 0xE8:
            continue
        rel = struct.unpack_from("<i", blob, i + 1)[0]
        addr = tv + i
        if addr + 5 + rel == target:
            hits.append(addr)
    print(f"-- {label} target={target:#x} xrefs={len(hits)}")
    for h in hits[:8]:
        print(f"   caller {h:#x}  {owner(h)}")

# 3) 参数读取函数 0x18008E830
print("\n== 0x18008E830 (wrapper 的参数读取)")
off = rva2off(0x8E830)
for ins in md.disasm(data[off:off + 80], IMG + 0x8E830):
    print(f"   {ins.address:#x}: {ins.mnemonic:8s} {ins.op_str}")
    if ins.mnemonic == "ret":
        break

# 4) GUI: manager 构造/全局 + AddCustomComponent
for name in ("Gui_CManager::Gui_CManager", "Gui_CManager::Init", "Gui_CManager::AddCustomComponent", "Gui_CManager::AddWidgetInterface", "Gui_CManager::GetwidgetInterface", "Gui_CComponent::Gui_CComponent"):
    a = syms.get(name)
    print(f"\n== {name}: {hex(a[0]) if a else 'MISSING'}")
    if not a:
        continue
    rva = a[0] - IMG
    off = rva2off(rva)
    n = 0
    for ins in md.disasm(data[off:off + 120], IMG + rva):
        print(f"   {ins.address:#x}: {ins.mnemonic:8s} {ins.op_str}")
        n += 1
        if n > 22 or ins.mnemonic == "ret":
            break
