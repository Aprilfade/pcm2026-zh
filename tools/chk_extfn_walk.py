import struct
from pathlib import Path

d = Path(r"D:\Desktop\work\pcm2026-汉化\build\pcm_cxe_chk.bin").read_bytes()
N = len(d)
MAGIC = b"\xaa\xaa\xaa\xaa"
END = b"\xbb\xbb\xbb\xbb"


def read_chunk(pos):
    """解析 chunk，返回 (name 或 None, next_pos)"""
    if d[pos:pos + 4] != MAGIC:
        return None
    f = struct.unpack_from("<5I", d, pos + 4)
    f1, f2, f3, has, ln = f
    p = pos + 24
    name = None
    if has == 1:
        raw = d[p:p + ln]
        name = raw.split(b"\0")[0].decode("latin1", "ignore")
        p += ln
        p = (p + 3) & ~3
    if d[p:p + 4] != END:
        return None
    return name, p + 4


start = 0x6082A0
count = struct.unpack_from("<I", d, start + 4)[0]
print("array count", count)
pos = start + 8
names = []
i = 0
while i < count and pos < N:
    r = read_chunk(pos)
    if not r:
        print("fail at element", i, hex(pos), d[pos:pos + 24].hex())
        break
    name, pos = r
    # 子 chunk（签名）
    if d[pos:pos + 4] == MAGIC:
        r2 = read_chunk(pos)
        if r2:
            _, pos = r2
    # u32 + 8 字节
    cnt = struct.unpack_from("<I", d, pos)[0]
    pos += 4 + 8 * cnt
    names.append((i, name))
    i += 1

print("parsed elements", len(names), "cursor", hex(pos))
for k, nm in names[:5]:
    print("  ", k, nm)
idx = [k for k, nm in names if nm == "GameManager_FireStaff"]
print("FireStaff index", idx)
if idx:
    print("neighbors", names[idx[0] - 2:idx[0] + 2])
