import ctypes
import ctypes.wintypes as wt
import struct
from pathlib import Path

import capstone

BUILD = Path(r"D:\Desktop\work\pcm2026-汉化\build")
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

syms: dict[str, int] = {}


def cb(p, size, ctx):
    s = p.contents
    try:
        n = bytes(s.Name).split(b"\0")[0].decode("utf-8", "ignore")
        if n:
            syms.setdefault(n, s.Address)
    except Exception:
        pass
    return True


DBG.SymEnumSymbols(proc, base, b"*", CB(cb), None)
print("symbols", len(syms))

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

groups = {
    "STAFF": "GM2_CGameProcess_Staff",
    "CONTRACT": "GameProcess_Contract",
    "GUI": "Gui_CManager",
    "WIDGET": "Gui_CWidgetInterface",
}

report = []
report.append("# PDB 符号分析报告（GameCyclingDLL_Master.pdb）")
report.append(f"image base {IMG:#x}\n")

for label, prefix in groups.items():
    names = sorted(n for n in syms if prefix in n)
    report.append(f"## {label}: {prefix}  符号数 {len(names)}")
    for n in names:
        a = syms[n]
        rva = a - IMG if a >= IMG else a
        report.append(f"  {n}  RVA={rva:#x}")
    report.append("")

# 反汇编关键函数
targets = [
    "GM2_CGameProcess_Staff::FireStaff",
    "GM2_CGameProcess_Staff::ConvertToStaff",
    "GM2_CGameProcess_Staff::DeleteExtraStaff",
    "GM2_CGameProcess_Staff::ComputeCoachCaracsWage",
    "GM2_CGameProcess_Staff::ComputeScoutWage",
    "GM2_CGameProcess_Staff::ComputePhysicianWage",
]
report.append("## 关键函数反汇编（前 40 条）")
for t in targets:
    a = syms.get(t)
    if not a:
        report.append(f"== {t}: 无地址")
        continue
    rva = a - IMG
    off = rva2off(rva)
    report.append(f"== {t} RVA={rva:#x}")
    if off is None:
        continue
    cnt = 0
    for ins in md.disasm(data[off:off + 160], IMG + rva):
        report.append(f"   {ins.address:#x}: {ins.mnemonic:8s} {ins.op_str}")
        cnt += 1
        if cnt >= 40 or ins.mnemonic == "ret":
            break
    report.append("")

# 找构造函数
ctors = [n for n in syms if n.endswith("::GM2_CGameProcess_Staff") and "dtor" not in n and "RTTI" not in n]
report.append("## 构造函数候选")
for n in ctors:
    a = syms[n]
    report.append(f"  {n} RVA={a - IMG:#x}")

# xref：找 call ctor 的位置，及其前面的 lea rcx,[rip+global]
def find_xrefs(target_rva):
    hits = []
    text_va, text_size, text_off = None, None, None
    for va, size, ro, nm in sections:
        if nm == ".text":
            text_va, text_size, text_off = va, size, ro
    if text_va is None:
        return hits
    blob = data[text_off:text_off + text_size]
    for i in range(len(blob) - 5):
        if blob[i] != 0xE8:
            continue
        rel = struct.unpack_from("<i", blob, i + 1)[0]
        addr = text_va + i
        if addr + 5 + rel == target_rva:
            hits.append(addr)
    return hits


if ctors:
    ctor_rva = syms[ctors[0]] - IMG
    xr = find_xrefs(ctor_rva)
    report.append(f"## 构造函数 xref（call 到 RVA {ctor_rva:#x}）：{len(xr)} 处")
    for x in xr[:10]:
        off = rva2off(x)
        report.append(f"  caller RVA={x:#x}")
        if off:
            for ins in md.disasm(data[off - 40:off + 5], IMG + x - 40):
                report.append(f"     {ins.address:#x}: {ins.mnemonic:8s} {ins.op_str}")

BUILD.joinpath("pdb_staff_report.txt").write_text("\n".join(report), encoding="utf-8")
print("report lines", len(report))
print("\n".join(report[:40]))
