import struct, re
from pathlib import Path

d = Path(r"D:\Desktop\work\pcm2026-汉化\build\pcm_cxe_chk.bin").read_bytes()
N = len(d)
MAGIC = b"\xaa\xaa\xaa\xaa"
END = b"\xbb\xbb\xbb\xbb"


def parse_chunk(pos):
    """解析一个名称型 chunk，返回 (name, next_pos) 或 None"""
    if d[pos:pos + 4] != MAGIC:
        return None
    p = pos + 4
    f1, f2, f3, hasname, namelen = struct.unpack_from("<5I", d, p)
    p += 20
    if hasname == 0:
        # 名称 chunk 应有 hasname=1
        return None
    if namelen == 0 or p + namelen > N:
        return None
    name = d[p:p + namelen].split(b"\0")[0]
    p += namelen
    p = (p + 3) & ~3
    if d[p:p + 4] != END:
        return None
    p += 4
    return name, p


# 找 DDDDDDDD + count + AAAAAAAA 的数组候选
hits = []
pos = 0
while True:
    i = d.find(b"\xdd\xdd\xdd\xdd", pos)
    if i < 0:
        break
    pos = i + 1
    if i + 8 > N:
        continue
    count = struct.unpack_from("<I", d, i + 4)[0]
    if count == 0 or count > 5000:
        continue
    if d[i + 8:i + 12] != MAGIC:
        continue
    p = i + 8
    names = []
    ok = True
    for _ in range(count):
        r = parse_chunk(p)
        if not r:
            ok = False
            break
        nm, p = r
        names.append(nm)
    if ok:
        hits.append((i, count, names))
        print("candidate array at", hex(i), "count", count, "end", hex(p))
        for k, nm in enumerate(names[:6]):
            print("   ", k, nm.decode("utf-8", "ignore"))
        fi = [k for k, nm in enumerate(names) if b"FireStaff" in nm]
        print("   FireStaff idx", fi)

print("total candidates", len(hits))
