import struct
import uuid
from pathlib import Path

DIR = r"D:\Steam\steamapps\common\Pro Cycling Manager 2026\PCM\Binaries\Win64"
PDB = DIR + r"\GameCyclingDLL_Master.pdb"
DLL = DIR + r"\GameCyclingDLL_Master.dll"

pd = Path(PDB).read_bytes()
ps = struct.unpack_from("<I", pd, 32)[0]
db = struct.unpack_from("<I", pd, 44)[0]
bm = struct.unpack_from("<I", pd, 52)[0]
nd = (db + ps - 1) // ps
dir_blocks = struct.unpack_from("<%dI" % nd, pd, bm * ps)
d = b"".join(pd[b * ps:b * ps + ps] for b in dir_blocks)[:db]
nstreams = struct.unpack_from("<I", d, 0)[0]
sizes = list(struct.unpack_from("<%dI" % nstreams, d, 4))
ptr_off = 4 + nstreams * 4
ptrs = []
for i in range(nstreams):
    if sizes[i] == 0xFFFFFFFF:
        ptrs.append(None)
        continue
    cnt = (sizes[i] + ps - 1) // ps
    blocks = struct.unpack_from("<%dI" % cnt, d, ptr_off)
    ptr_off += cnt * 4
    ptrs.append(blocks)
info = b"".join(pd[b * ps:b * ps + ps] for b in ptrs[1])
print("info size", sizes[1])
print("info head", info[:64].hex())
ver = struct.unpack_from("<I", info, 0)[0]
print("version", hex(ver), ver)
for off in range(4, 40, 4):
    print(f"  +{off:02d}: {struct.unpack_from('<I', info, off)[0]:#010x}")

# 尝试两种布局
g1 = info[4:20]
a1 = struct.unpack_from("<I", info, 20)[0]
print("layout A (GUID@4, age@20):", uuid.UUID(bytes_le=g1), a1)
g2 = info[12:28]
a2 = struct.unpack_from("<I", info, 28)[0]
print("layout B (GUID@12, age@28):", uuid.UUID(bytes_le=g2), a2)

# DLL RSDS
data = Path(DLL).read_bytes()
e = struct.unpack_from("<I", data, 0x3C)[0]
nsec = struct.unpack_from("<H", data, e + 6)[0]
opt = e + 24
magic = struct.unpack_from("<H", data, opt)[0]
dd = opt + (112 if magic == 0x20B else 96)
dbg_rva, dbg_size = struct.unpack_from("<II", data, dd + 6 * 8)
sec_off = opt + struct.unpack_from("<H", data, e + 20)[0]
secs = []
for i in range(nsec):
    o = sec_off + i * 40
    vs, va, rs, ro = struct.unpack_from("<IIII", data, o + 8)
    secs.append((va, max(vs, rs), ro))


def r2o(rva):
    for va, size, ro in secs:
        if va <= rva < va + size:
            return ro + (rva - va)
    return None


o = r2o(dbg_rva)
for i in range(dbg_size // 28):
    p = o + i * 28
    typ = struct.unpack_from("<I", data, p + 12)[0]
    size, addr, ptr = struct.unpack_from("<III", data, p + 16)
    if typ == 2:
        cv = data[ptr:ptr + size]
        print("RSDS", cv[:4], "GUID", uuid.UUID(bytes_le=cv[4:20]), "age", struct.unpack_from("<I", cv, 20)[0])
        print("pdb path", cv[24:].split(b"\0")[0].decode("latin1"))
