import ctypes
import ctypes.wintypes as wt
import struct
from pathlib import Path
import capstone

DIR = r"D:\Steam\steamapps\common\Pro Cycling Manager 2026\PCM\Binaries\Win64"
DLL = DIR + r"\GameCyclingDLL_Master.dll"
IMG = 0x180000000
OUT = Path(r"D:\Desktop\work\pcm2026-汉化\build\staff_full_disasm.txt")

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
syms = {}


def cb(p, size, ctx):
    s = p.contents
    try:
        n = bytes(s.Name).split(b"\0")[0].decode("utf-8", "ignore")
        if n:
            syms.setdefault(n, (s.Address, s.Size))
    except Exception:
        pass
    return True


DBG.SymEnumSymbols(proc, IMG, b"*", CB(cb), None)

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


funcs = [
    "GM2_CGameProcess_Staff::FireStaff",
    "GM2_CGameProcess_Staff::HireStaff",
    "GM2_CGameProcess_Staff::ManageContractEnding",
    "GM2_CGameProcess_Staff::DeleteExtraStaff",
]
lines = []
for fn in funcs:
    if fn not in syms:
        lines.append(f"== {fn} MISSING")
        continue
    addr = syms[fn][0]
    rva = addr - IMG
    off = rva2off(rva)
    lines.append(f"\n===== {fn}  RVA={rva:#x} =====")
    calls = {}
    fields = set()
    n = 0
    for ins in md.disasm(data[off:off + 12000], IMG + rva):
        op = ins.op_str
        lines.append(f"{ins.address:#x}: {ins.mnemonic:8s} {op}")
        if ins.mnemonic == "call":
            try:
                tgt = ins.operands[0].imm
                calls[tgt] = calls.get(tgt, 0) + 1
            except Exception:
                pass
        if "[" in op:
            fields.add(op)
        n += 1
        if ins.mnemonic == "ret" or n > 2600:
            break
    lines.append(f"-- 指令数 {n}")
    for tgt, cnt in sorted(calls.items(), key=lambda x: -x[1])[:40]:
        lines.append(f"   call {tgt:#x} x{cnt}  {owner(tgt - IMG)}")
    lines.append("-- 内存访问:")
    for f in sorted(fields)[:120]:
        lines.append(f"   {f}")

OUT.write_text("\n".join(lines), encoding="utf-8")
print("wrote", OUT, "lines", len(lines))
