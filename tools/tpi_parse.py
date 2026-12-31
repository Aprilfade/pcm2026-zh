"""最小 PDB TPI 解析器：取 UDT 成员与枚举（绕过 dbghelp 的 children=0 问题）。"""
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
ptr_off = 4 + nstreams * 4
ptrs = []
for i in range(nstreams):
    if sizes[i] == 0xFFFFFFFF:
        ptrs.append(None)
        continue
    cnt = (sizes[i] + ps - 1) // ps
    ptrs.append(struct.unpack_from("<%dI" % cnt, d, ptr_off))
    ptr_off += cnt * 4


def stream(i: int) -> bytes:
    if ptrs[i] is None:
        return b""
    return b"".join(data[b * ps:b * ps + ps] for b in ptrs[i])[: sizes[i]]


tpi = stream(2)
ver, hsz, ibegin, iend, recbytes = struct.unpack_from("<5I", tpi, 0)
print("TPI", hex(ver), "header", hsz, "types", ibegin, iend, "bytes", recbytes)

LF_CLASS, LF_STRUCTURE, LF_UNION, LF_ENUM = 0x1504, 0x1505, 0x1506, 0x1507
LF_POINTER, LF_MODIFIER, LF_PROCEDURE, LF_MFUNCTION = 0x1002, 0x1001, 0x1008, 0x1009
LF_ARGLIST, LF_FIELDLIST, LF_BITFIELD, LF_METHODLIST = 0x1201, 0x1203, 0x1205, 0x1206
LF_MEMBER, LF_STMEMBER, LF_METHOD, LF_NESTTYPE = 0x150D, 0x150E, 0x150F, 0x1510
LF_ONEMETHOD, LF_ENUMERATE, LF_BCLASS, LF_INDEX = 0x1512, 0x1502, 0x1400, 0x1404
LF_VFUNCTAB, LF_VBCLASS, LF_IVBCLASS = 0x1511, 0x1401, 0x1402
LF_NESTTYPEEX, LF_VFUNCOFF = 0x1513, 0x1409


def u16(b, p):
    return struct.unpack_from("<H", b, p)[0]


def u32(b, p):
    return struct.unpack_from("<I", b, p)[0]


def zn(b, p):
    e = b.find(b"\0", p)
    return b[p:e].decode("utf-8", "ignore"), e + 1


def num(b, p):
    v = u16(b, p)
    if v < 0x8000:
        return v, p + 2
    code = v - 0x8000
    if code == 0:
        return struct.unpack_from("<b", b, p + 2)[0], p + 3
    if code == 1:
        return struct.unpack_from("<h", b, p + 2)[0], p + 4
    if code == 2:
        return struct.unpack_from("<H", b, p + 2)[0], p + 4
    if code == 3:
        return struct.unpack_from("<i", b, p + 2)[0], p + 6
    if code == 4:
        return struct.unpack_from("<I", b, p + 2)[0], p + 6
    return 0, p + 2


types = {}
pos = hsz
idx = ibegin
while pos + 4 <= hsz + recbytes and idx < iend:
    ln = u16(tpi, pos)
    kind = u16(tpi, pos + 2)
    body = tpi[pos + 4:pos + ln]
    types[idx] = (kind, body)
    idx += 1
    pos += ln + 2
print("parsed records", len(types))


def type_name(tid):
    if tid in types:
        k, b = types[tid]
        if k in (LF_CLASS, LF_STRUCTURE, LF_UNION):
            p = 16
            _, p = num(b, p)
            return zn(b, p)[0]
        if k == LF_ENUM:
            p = 16
            _, p = num(b, p)
            return zn(b, p)[0]
        if k == LF_POINTER:
            return type_name(u32(b, 4))
        if k == LF_MODIFIER:
            return type_name(u32(b, 4))
    return f"<{tid:#x}>"


def members(tid, limit=200):
    if tid not in types:
        return []
    k, b = types[tid]
    if k not in (LF_CLASS, LF_STRUCTURE, LF_UNION):
        return []
    p = 16
    _, p = num(b, p)
    name, _ = zn(b, p)
    fl = u32(b, 4)
    out = []
    if fl not in types:
        return out
    fk, fb = types[fl]
    if fk != LF_FIELDLIST:
        return out
    q = 0
    while q + 2 <= len(fb):
        leaf = u16(fb, q)
        q += 2
        if leaf == LF_MEMBER:
            attr = u16(fb, q); q += 2
            mt = u32(fb, q); q += 4
            off, q = num(fb, q)
            nm, q = zn(fb, q)
            out.append((off, nm, mt))
        elif leaf == LF_STMEMBER:
            q += 2 + 4
            nm, q = zn(fb, q)
        elif leaf == LF_METHOD:
            q += 2 + 4
            nm, q = zn(fb, q)
        elif leaf == LF_ONEMETHOD:
            attr = u16(fb, q); q += 2
            q += 4
            # vtable offset present for some props
            nm, q = zn(fb, q)
        elif leaf == LF_BCLASS:
            q += 2 + 4
            _, q = num(fb, q)
        elif leaf == LF_INDEX:
            q += 2 + 4
        elif leaf == LF_NESTTYPE or leaf == LF_NESTTYPEEX:
            q += 2
            q += 4
            nm, q = zn(fb, q)
        elif leaf == LF_VFUNCTAB:
            q += 2 + 4
        else:
            break
        if len(out) > limit:
            break
    return out


def dump(name):
    found = [i for i, (k, b) in types.items() if k in (LF_CLASS, LF_STRUCTURE, LF_UNION, LF_ENUM) and type_name(i) == name]
    print(f"\n== {name}: candidates {found[:4]}")
    for tid in found[:2]:
        k, b = types[tid]
        if k == LF_ENUM:
            print("  enum")
            continue
        ms = members(tid)
        print(f"  typeid {tid:#x} members {len(ms)}")
        for off, nm, mt in ms:
            print(f"    +0x{off:04X} {nm}  : {type_name(mt)}")


for t in ("DBS_CAccessor", "DBS_CColumn", "DBS_CTable", "DBS_CDatabase", "_LIST_ENTRY"):
    dump(t)
