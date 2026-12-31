import ctypes
import ctypes.wintypes as wt
import struct
from pathlib import Path
import capstone

DIR = r"D:\Steam\steamapps\common\Pro Cycling Manager 2026\PCM\Binaries\Win64"
DLL = DIR + r"\GameCyclingDLL_Master.dll"
IMG = 0x180000000
OUT = Path(r"D:\Desktop\work\pcm2026-汉化\build\flow_trace.txt")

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
sec_off = opt + struct.unpack_from("<H", data, e + 20)[0]
secs = []
for i in range(nsec):
    o = sec_off + i * 40
    vs, va, rs, ro = struct.unpack_from("<IIII", data, o + 8)
    secs.append((va, max(vs, rs), ro, data[o:o + 8].rstrip(b"\0").decode("latin1")))


def r2o(rva):
    for va, size, ro, nm in secs:
        if va <= rva < va + size:
            return ro + (rva - va)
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


def str_at(rva):
    o = r2o(rva)
    if not o:
        return ""
    raw = data[o:o + 96].split(b"\0")[0]
    if len(raw) >= 4 and all(32 <= c < 127 for c in raw):
        return raw.decode()
    return ""


targets = [
    "GM2_CGameProcess_Staff::HireStaff",
    "GM2_CGameProcess_Staff::FireStaff",
    "MainWinCommon::InitGui",
    "Gui_CWindowsManager::Init",
    "Gui_CManager::Gui_CManager",
    "Gui_CComponent::LoadGuiComponentChildren",
    "Gui_Shell_CManager::Eval",
    "Game_Cycling::OnConsoleActivationStateChanged",
    "GameCyclingDLL_OnConsoleActivationStateChanged",
]
lines = []
for fn in targets:
    a = syms.get(fn)
    if not a:
        lines.append(f"== {fn}: MISSING")
        continue
    rva = a - IMG
    off = r2o(rva)
    lines.append(f"\n===== {fn} RVA={rva:#x} =====")
    n = 0
    for ins in md.disasm(data[off:off + 8000], IMG + rva):
        txt = f"{ins.address:#x}: {ins.mnemonic:8s} {ins.op_str}"
        extra = ""
        if ins.mnemonic == "call":
            try:
                t = ins.operands[0].imm
                extra = f"   ; {owner(t - IMG)}"
            except Exception:
                pass
        elif ins.mnemonic == "lea" and ins.operands and ins.operands[-1].type == capstone.x86.X86_OP_MEM:
            m = ins.operands[-1].mem
            if m.base == capstone.x86.X86_REG_RIP:
                s = str_at(ins.address + ins.size + m.disp - IMG)
                if s:
                    extra = f"   ; \"{s}\""
        lines.append(txt + extra)
        n += 1
        if ins.mnemonic == "ret" or n > 1200:
            break
    lines.append(f"-- {n} instructions")

OUT.write_text("\n".join(lines), encoding="utf-8")
print("wrote", OUT, "lines", len(lines))
