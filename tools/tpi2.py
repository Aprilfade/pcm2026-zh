import struct
from pathlib import Path

PDB = Path(r"D:\Steam\steamapps\common\Pro Cycling Manager 2026\PCM\Binaries\Win64\GameCyclingDLL_Master.pdb")
data = PDB.read_bytes()
ps = struct.unpack_from("<I", data, 32)[0]
db = struct.unpack_from("<I", data, 44)[0]
bm = struct.unpack_from("<I", data, 52)[0]
nd = (db + ps - 1) // ps
dir_blocks = struct.unpack_from("<%dI" % nd, data, bm * ps)
d = b"".join(data[b * ps:b * ps + ps] for b in dir_blocks)[:db]
nstreams = struct.unpack_from("<I", d, 0)[0]
sizes = list(struct.unpack_from("<%dI" % nstreams, d, 4))
po = 4 + nstreams * 4
ptrs = []
for i in range(nstreams):
    if sizes[i] == 0xFFFFFFFF:
        ptrs.append(None)
        continue
    c = (sizes[i] + ps - 1) // ps
    ptrs.append(struct.unpack_from("<%dI" % c, d, po))
    po += c * 4


def stream(i):
    return b"".join(data[b * ps:b * ps + ps] for b in ptrs[i])[: sizes[i]]


tpi = stream(2)
hsz, ibegin, iend, recbytes = struct.unpack_from("<4I", tpi, 4)

U16 = lambda b, p: struct.unpack_from("<H", b, p)[0]
U32 = lambda b, p: struct.unpack_from("<I", b, p)[0]


def zn(b, p):
    e = b.find(b"\0", p)
    if e < 0:
        return "", len(b)
    return b[p:e].decode("utf-8", "ignore"), e + 1


def num(b, p):
    if p + 2 > len(b):
        return 0, len(b)
    v = U16(b, p)
    if v < 0x8000:
        return v, p + 2
    c = v - 0x8000
    m = {0: ("<b", 3), 1: ("<h", 4), 2: ("<H", 4), 3: ("<i", 6), 4: ("<I", 6)}
    if c in m:
        f, n = m[c]
        return struct.unpack_from(f, b, p + 2)[0], p + n
    return 0, p + 2


types = {}
pos = hsz
idx = ibegin
while pos + 4 <= hsz + recbytes and idx < iend:
    ln = U16(tpi, pos)
    kind = U16(tpi, pos + 2)
    body = tpi[pos + 4:pos + ln]
    types[idx] = (kind, body)
    idx += 1
    pos += ln + 2
print("records", len(types))

LF_CLASS, LF_STRUCTURE, LF_UNION, LF_ENUM, LF_FIELDLIST = 0x1504, 0x1505, 0x1506, 0x1507, 0x1203
LF_MEMBER, LF_STMEMBER, LF_METHOD, LF_NESTTYPE, LF_ONEMETHOD = 0x150D, 0x150E, 0x150F, 0x1510, 0x1512
LF_BCLASS, LF_INDEX, LF_VFUNCTAB, LF_VBCLASS, LF_IVBCLASS = 0x1400, 0x1404, 0x1511, 0x1401, 0x1402
LF_ENUMERATE, LF_NESTTYPEEX, LF_VFUNCOFF = 0x1502, 0x1513, 0x1409


def find_class(name):
    out = []
    for tid, (k, b) in types.items():
        if k in (LF_CLASS, LF_STRUCTURE, LF_UNION) and (name.encode() + b"\0") in b:
            out.append(tid)
    return out


def class_size(tid):
    k, b = types[tid]
    p = 16
    # 可选 unique name
    if len(b) > p:
        nm, p2 = zn(b, p)
        if nm and all(32 <= ord(ch) < 127 for ch in nm):
            p = p2
    return num(b, p)[0]


def type_name(tid, depth=0):
    if tid not in types or depth > 4:
        return f"<{tid:#x}>"
    k, b = types[tid]
    if k in (LF_CLASS, LF_STRUCTURE, LF_UNION, LF_ENUM):
        import re
        names = re.findall(rb"[A-Za-z_][A-Za-z0-9_:<>~, *&]{2,}", b)
        return names[-1].decode("latin1") if names else f"<{tid:#x}>"
    if k == 0x1002 and len(b) >= 8:
        return "*" + type_name(U32(b, 4), depth + 1)
    if k == 0x1001 and len(b) >= 8:
        return "mod " + type_name(U32(b, 4), depth + 1)
    return f"<{tid:#x}>"


def members(tid):
    k, b = types[tid]
    if len(b) < 8:
        return []
    fl = U32(b, 4)
    if fl not in types:
        return []
    fk, fb = types[fl]
    if fk != 0x1203:
        return []
    out = []
    q = 0
    while q < len(fb):
        if 0xF0 <= fb[q] <= 0xFF:
            q += 1
            continue
        if q + 2 > len(fb):
            break
        leaf = U16(fb, q)
        q += 2
        if leaf == 0x150D:  # MEMBER
            q += 2
            mt = U32(fb, q)
            q += 4
            off, q = num(fb, q)
            nm, q = zn(fb, q)
            out.append((off, nm, mt))
        elif leaf in (0x150E, 0x150F):  # STMEMBER / METHOD
            q += 2 + 4
            nm, q = zn(fb, q)
        elif leaf == 0x1511:  # ONEMETHOD
            attr = U16(fb, q)
            q += 2 + 4
            if attr & 0x10:
                q += 4
            nm, q = zn(fb, q)
        elif leaf in (0x1400, 0x1401, 0x1402):  # BCLASS
            q += 2 + 4
            _, q = num(fb, q)
        elif leaf == 0x1404:  # INDEX
            q += 2 + 4
        elif leaf in (0x1409, 0x140A):  # VFUNCTAB / VFUNCOFF
            q += 2 + 4
        elif leaf == 0x1513:  # NESTTYPEEX
            q += 2 + 4
            nm, q = zn(fb, q)
        elif leaf == 0x1510:  # NESTTYPE
            q += 2 + 4
            nm, q = zn(fb, q)
        elif leaf == 0x1502:  # ENUMERATE
            q += 2
            _, q = num(fb, q)
            nm, q = zn(fb, q)
        else:
            break
    return out


for name in ("DBS_CAccessor", "DBS_CColumn", "DBS_CTable", "DBS_CDatabase", "_LIST_ENTRY", "CCyclistRoadPhysio"):
    ids = find_class(name)
    print(f"\n== {name}: {[hex(i) for i in ids[:4]]}")
    for tid in ids[:2]:
        print(f"  tid {tid:#x} size {class_size(tid)} members {len(members(tid))}")
        for off, nm, mt in members(tid)[:40]:
            print(f"    +0x{off:04X} {nm} : {type_name(mt)}")
