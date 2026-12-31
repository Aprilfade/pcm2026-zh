import ctypes
import ctypes.wintypes as wt
import struct
from pathlib import Path
import capstone

DIR = r"D:\Steam\steamapps\common\Pro Cycling Manager 2026\PCM\Binaries\Win64"
DLL = DIR + r"\GameCyclingDLL_Master.dll"
IMG = 0x180000000
OUT = Path(r"D:\Desktop\work\pcm2026-汉化\build\phase16.txt")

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


def dump(name, maxins=900, maxbytes=25000):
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
        lines.append(t)
        n += 1
        if ins.mnemonic == "ret" or n > maxins:
            break
    lines.append(f"-- {n}")


# symbols containing InitColumn
for n in sorted(syms):
    if "InitColumn" in n or "ColumnExists" in n or "IsValidColumnId" in n:
        lines.append(f"SYM {n} RVA={syms[n]-IMG:#x}")

dump("Database_InitColumn", 400)
dump("DB_ColumnExists", 150)
dump("DB_IsValidColumnId", 150)

# vtable+0x50 of DBS_CDatabaseData
for vtname in ("DBS_CDatabaseData::`vftable'", "DBS_CDatabase::`vftable'"):
    a = syms.get(vtname)
    if a:
        rva = a - IMG
        off = r2o(rva)
        raw = data[off + 0x50:off + 0x58]
        val = struct.unpack("<Q", raw)[0]
        lines.append(f"VFT {vtname} RVA={rva:#x} slot+0x50={val:#x} -> {owner(val-IMG) if val>=IMG else '?'}")

# AddTmpTable callers
tv, ts, to, _ = next(s for s in secs if s[3] == ".text")
blob = data[to:to + ts]
lines.append("\n## AddTmpTable callers")
tgt = syms["DBS_CDatabaseData::AddTmpTable"] - IMG
cnt = 0
for i in range(len(blob) - 5):
    if blob[i] != 0xE8:
        continue
    rel = struct.unpack_from("<i", blob, i + 1)[0]
    a = tv + i
    if a + 5 + rel == tgt:
        lines.append(f"  {a:#x} {owner(a)}")
        cnt += 1
lines.append(f"-- {cnt}")

# ConvertToStaff calls to Join functions
lines.append("\n## ConvertToStaff Join calls")
st = syms["GM2_CGameProcess_Staff::ConvertToStaff"] - IMG
off = r2o(st)
join_targets = {syms.get("DBS_CAccessor::Join", 0) - IMG: "Accessor::Join",
                syms.get("DBS_CDatabase::Join", 0) - IMG: "DB::Join"}
n = 0
for ins in md.disasm(data[off:off + 20000], IMG + st):
    if ins.mnemonic == "call":
        t = ins.operands[0].imm - IMG
        if t in join_targets:
            lines.append(f"  {ins.address:#x} call {join_targets[t]}")
            for back in md.disasm(data[r2o(ins.address - IMG - 0x30):r2o(ins.address - IMG)], IMG + ins.address - IMG - 0x30):
                lines.append(f"      {back.address:#x}: {back.mnemonic} {back.op_str}")
    n += 1
    if n > 2600:
        break
lines.append("-- end")

OUT.write_text("\n".join(lines), encoding="utf-8")
print("wrote", OUT, "lines", len(lines))
