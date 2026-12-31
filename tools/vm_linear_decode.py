import struct
from pathlib import Path

d = Path(r"D:\Desktop\work\pcm2026-汉化\build\pcm_cxe_chk.bin").read_bytes()
MAGIC = b"\xaa\xaa\xaa\xaa"
END = b"\xbb\xbb\xbb\xbb"

# 已从构造函数提取的 opcode 长度表（raw = value，长度 = raw+1）；0x19..0x46 为 0
raw = {0:0,1:0,2:8,3:8,4:8,5:4,6:4,7:4,8:0,9:8,10:8,11:8,12:0,13:6,14:4,15:6,16:8,
       17:4,18:4,19:6,20:4,21:4,22:4,23:8,24:8}
for i in range(0x19,0x47):
    raw[i]=0
raw.update({0x47:6,0x48:4,0x49:6,0x4a:4})
LEN = {op: raw.get(op,0)+1 for op in range(0x58)}

cands = [0x3813BC, 0x382478, 0x383F30]


def find_chunk_before(pos):
    i = d.rfind(MAGIC, max(0, pos - 0x2000), pos)
    return i


def header_end(pos):
    if d[pos:pos+4] != MAGIC:
        return None
    f1,f2,f3,has,ln = struct.unpack_from("<5I", d, pos+4)
    p = pos+24
    if has == 1:
        p += ln
        p = (p+3)&~3
    if d[p:p+4] != END:
        return None
    return p+4, (f1,f2,f3,has,ln)


for c in cands:
    ch = find_chunk_before(c)
    print("candidate", hex(c), "nearest chunk", hex(ch) if ch is not None else None)
    if ch is None:
        continue
    he = header_end(ch)
    if not he:
        print("   header parse fail")
        continue
    start, fields = he
    print("   header", fields, "data start", hex(start))
    pos = start
    hit = False
    n = 0
    while pos < c and n < 20000:
        op = d[pos]
        l = LEN.get(op, 1)
        pos += l
        n += 1
    print("   decoded", n, "insns, stop", hex(pos), "candidate?", pos == c and d[pos] == 0x0F and struct.unpack_from("<i", d, pos+1)[0] == 1055)
