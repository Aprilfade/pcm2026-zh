import ctypes
import ctypes.wintypes as wt
import struct
import uuid
from pathlib import Path

DIR = r"D:\Steam\steamapps\common\Pro Cycling Manager 2026\PCM\Binaries\Win64"
DLL = DIR + r"\GameCyclingDLL_Master.dll"
PDB = DIR + r"\GameCyclingDLL_Master.pdb"
IMG = 0x180000000

# ---------- 1. DLL debug directory (RSDS) ----------
data = Path(DLL).read_bytes()
e = struct.unpack_from("<I", data, 0x3C)[0]
nsec = struct.unpack_from("<H", data, e + 6)[0]
opt = e + 24
magic = struct.unpack_from("<H", data, opt)[0]
dd = opt + (112 if magic == 0x20B else 96)
dbg_rva, dbg_size = struct.unpack_from("<II", data, dd + 6 * 8)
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


dll_guid = None
dll_age = None
o = rva2off(dbg_rva)
for i in range(dbg_size // 28):
    p = o + i * 28
    typ = struct.unpack_from("<I", data, p + 12)[0]
    size, addr, ptr = struct.unpack_from("<III", data, p + 16)
    if typ == 2:
        cv = data[ptr:ptr + size]
        dll_guid = uuid.UUID(bytes_le=cv[4:20])
        dll_age = struct.unpack_from("<I", cv, 20)[0]
print("DLL GUID", dll_guid, "age", dll_age)

# ---------- 2. PDB GUID (MSF stream 1, PDB70) ----------
pd = Path(PDB).read_bytes()
page_size = struct.unpack_from("<I", pd, 32)[0]
num_pages = struct.unpack_from("<I", pd, 40)[0]
dir_bytes = struct.unpack_from("<I", pd, 44)[0]
dir_block = struct.unpack_from("<I", pd, 52)[0]


def page_off(block):
    return block * page_size


# block map 指向目录块列表
n_dir_blocks = (dir_bytes + page_size - 1) // page_size
bm_off = page_off(struct.unpack_from("<I", pd, 52)[0])
dir_blocks = struct.unpack_from("<%dI" % n_dir_blocks, pd, bm_off)
dir_data = b"".join(pd[page_off(b):page_off(b) + page_size] for b in dir_blocks)[:dir_bytes]
nstreams = struct.unpack_from("<I", dir_data, 0)[0]
sizes = list(struct.unpack_from("<%dI" % nstreams, dir_data, 4))
ptr_off = 4 + nstreams * 4
stream_ptrs = []
for i in range(nstreams):
    if sizes[i] == 0xFFFFFFFF:
        stream_ptrs.append(None)
        continue
    cnt = (sizes[i] + page_size - 1) // page_size
    blocks = struct.unpack_from("<%dI" % cnt, dir_data, ptr_off)
    ptr_off += cnt * 4
    stream_ptrs.append(blocks)

info_size = sizes[1]
info_blocks = stream_ptrs[1]
info = b"".join(pd[page_off(b):page_off(b) + page_size] for b in info_blocks)[:info_size]
ver = struct.unpack_from("<I", info, 0)[0]
pdb_guid = uuid.UUID(bytes_le=info[12:28])
pdb_age = struct.unpack_from("<I", info, 28)[0]
print("PDB version", hex(ver), "GUID", pdb_guid, "age", pdb_age)
print("GUID MATCH:", pdb_guid == dll_guid, "AGE MATCH:", pdb_age == dll_age)

# ---------- 3. data symbols near 0xDF3648 / 0xDF3700 ----------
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

hits = []


def cb(p, size, ctx):
    s = p.contents
    try:
        n = bytes(s.Name).split(b"\0")[0].decode("utf-8", "ignore")
        a = s.Address
        rva = a - IMG if a >= IMG else None
        if rva is not None and 0xDF3000 <= rva <= 0xDF3C00:
            hits.append((rva, n, s.Size, s.TypeIndex))
    except Exception:
        pass
    return True


DBG.SymEnumSymbols(proc, base, b"*", CB(cb), None)
hits.sort()
print("symbols near 0xDF3648/0xDF3700:", len(hits))
for rva, n, sz, ti in hits[:40]:
    print(f"  {rva:#x} size~{sz} type={ti} {n}")
