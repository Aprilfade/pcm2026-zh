import ctypes
import ctypes.wintypes as wt
import struct
from pathlib import Path
import capstone

DIR = r"D:\Steam\steamapps\common\Pro Cycling Manager 2026\PCM\Binaries\Win64"
DLL = DIR + r"\GameCyclingDLL_Master.dll"
IMG = 0x180000000
OUT = Path(r"D:\Desktop\work\pcm2026-汉化\build\phase14.txt")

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
        syms.setdefault(n, s.Address)
    except Exception:
        pass
    return True


DBG.SymEnumSymbols(proc, IMG, b"*", CB(cb), None)
data = Path(DLL).read_bytes()
e = struct.unpack_from("<I", data, 0x3C)[0]
nsec = struct.unpack_from("<H", data, e + 6)[0]
opt = e + 24
so = opt + struct.unpack_from("<H", data, e + 20)[0]
secs = []
for i in range(nsec):
    o = so + i * 40
    vs, va, rs, ro = struct.unpack_from("<IIII", data, o + 8)
    secs.append((va, max(vs, rs), ro, data[o:o + 8].rstrip(b"\0").decode("latin1")))


def r2o(r):
    for va, s, ro, nm in secs:
        if va <= r < va + s:
            return ro + (r - va)
    return None


md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
md.detail = True
by = sorted((v - IMG, k) for k, v in syms.items() if v >= IMG)


def owner(rva):
    lo, hi = 0, len(by) - 1
    ans = ""
    while lo <= hi:
        mid = (lo + hi) // 2
        if by[mid][0] <= rva:
            ans = by[mid][1]
            lo = mid + 1
        else:
            hi = mid - 1
    return ans


lines = []


def dump(name, maxins=1200, maxbytes=20000):
    a = syms.get(name)
    if not a:
        lines.append(f"== {name}: MISSING")
        return
    rva = a - IMG
    off = r2o(rva)
    lines.append(f"\n===== {name} RVA={rva:#x} =====")
    n = 0
    for ins in md.disasm(data[off:off + maxbytes], IMG + rva):
        t = f"{ins.address:#x}: {ins.mnemonic:8s} {ins.op_str}"
        if ins.mnemonic == "call":
            try:
                t += f"   ; {owner(ins.operands[0].imm - IMG)}"
            except Exception:
                pass
        if any(k in ins.op_str for k in ("0x1068", "0x1080", "0x1060", "0x60]")):
            t += "   <<<"
        lines.append(t)
        n += 1
        if ins.mnemonic == "ret" or n > maxins:
            break
    lines.append(f"-- {n} instructions")


dump("DBS_CDatabase::DBS_CDatabase", 900)
dump("DBS_CDatabase::~DBS_CDatabase", 300)
dump("DBS_CAccessor::Join", 900)
dump("DBS_CAccessor::AddJoin", 500)
dump("DBS_CAccessor::InitJoin", 700)

# xrefs to GetTableFromId
tv, ts, to, _ = next(s for s in secs if s[3] == ".text")
blob = data[to:to + ts]
lines.append("\n## callers of DBS_CDatabase::GetTableFromId")
target = syms["DBS_CDatabase::GetTableFromId"] - IMG
n = 0
for i in range(len(blob) - 5):
    if blob[i] != 0xE8:
        continue
    rel = struct.unpack_from("<i", blob, i + 1)[0]
    a = tv + i
    if a + 5 + rel == target:
        lines.append(f"  {a:#x}  {owner(a)}")
        n += 1
lines.append(f"-- {n} callers")

OUT.write_text("\n".join(lines), encoding="utf-8")
print("wrote", OUT, "lines", len(lines))
