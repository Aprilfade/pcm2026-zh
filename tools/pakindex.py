import struct, sys
from pathlib import Path

PAK = Path(sys.argv[1] if len(sys.argv) > 1 else r"D:\Steam\steamapps\common\Pro Cycling Manager 2026\PCM\Content\Paks\pakchunk0-Windows.pak")
d = PAK.read_bytes()
size = len(d)
# 找 footer magic
MAGIC = 0x5A6F12E1
idx = d.rfind(struct.pack("<I", MAGIC), max(0, size - 0x2000))
print("file", PAK.name, "size", size, "footer magic at", hex(idx))
off = idx
magic, ver = struct.unpack_from("<II", d, off); off += 8
index_offset, index_size = struct.unpack_from("<qq", d, off); off += 16
index_hash = d[off:off+20]; off += 20
b_enc = d[off]; off += 1
guid = d[off:off+16]
print("version", ver, "indexOffset", hex(index_offset), "indexSize", hex(index_size), "encrypted", b_enc)
print("guid", guid.hex())

if b_enc:
    print("encrypted index -> stop")
    sys.exit(0)

def fstring(buf, p):
    n = struct.unpack_from("<i", buf, p)[0]; p += 4
    if n == 0:
        return "", p
    if n > 0:
        s = buf[p:p+n-1].decode("utf-8", "ignore"); p += n
    else:
        s = buf[p:p + (-n-1)*2].decode("utf-16-le", "ignore"); p += (-n)*2
    return s, p

idxbuf = d[index_offset:index_offset+index_size]
mount, p = fstring(idxbuf, 0)
num = struct.unpack_from("<i", idxbuf, p)[0]; p += 4
print("mount", mount, "entries", num)
rows = []
for i in range(min(num, 30)):
    name, p = fstring(idxbuf, p)
    # FPakEntry 尝试 UE4.22+/UE5
    entry_off, compressed, uncompressed = struct.unpack_from("<qqq", idxbuf, p); p += 24
    h = idxbuf[p:p+20]; p += 20
    method = struct.unpack_from("<I", idxbuf, p)[0]; p += 4
    # 压缩块
    nblocks = struct.unpack_from("<i", idxbuf, p)[0]; p += 4
    blocks = []
    for b in range(max(0, min(nblocks, 1000))):
        cs, ce = struct.unpack_from("<qq", idxbuf, p); p += 16
        blocks.append((cs, ce))
    flags = 0
    if p < len(idxbuf):
        flags = idxbuf[p]; p += 1
    print(i, name, "off", hex(entry_off), "comp", compressed, "uncomp", uncompressed, "method", method, "blocks", nblocks, "flags", flags)
