import mmap, struct, zlib, hashlib
from pathlib import Path

PAK = Path(r"D:\Steam\steamapps\common\Pro Cycling Manager 2026\PCM\Content\Paks\pakchunk1-Windows.pak")
f = open(PAK, "rb")
mm = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
i = mm.rfind(struct.pack("<I", 0x5A6F12E1))
ioff, isize = struct.unpack_from("<qq", mm, i + 8)
p = ioff


def u32():
    global p
    v = struct.unpack_from("<I", mm, p)[0]; p += 4; return v


def u64():
    global p
    v = struct.unpack_from("<Q", mm, p)[0]; p += 8; return v


def fstring():
    global p
    n = u32(); raw = mm[p:p + n]; p += n
    return raw.rstrip(b"\0").decode("utf-8", "ignore")


fstring(); u32(); u64()
if u32():
    a = u64(); b = u64(); p += 20
if u32():
    a = u64(); b = u64(); p += 20
enc_size = u32(); enc_off = p

loc = 0x814C0
q = enc_off + loc
bits = struct.unpack_from("<I", mm, q)[0]; q += 4
comp = (bits >> 23) & 0x3F
enc = bool(bits & (1 << 22))
bc = (bits >> 6) & 0xFFFF
bsize_code = bits & 0x3F
if bsize_code == 0x3F:
    q += 4


def varint(bit):
    global q
    if bits & (1 << bit):
        v = struct.unpack_from("<I", mm, q)[0]; q += 4
    else:
        v = struct.unpack_from("<Q", mm, q)[0]; q += 8
    return v


offset = varint(31); unc = varint(30); csize = unc if comp == 0 else varint(29)
sizes = [struct.unpack_from("<I", mm, q + 4 * k)[0] for k in range(bc)]
print("comp", comp, "bc", bc, "csize", csize, "unc", unc, "blocks", sizes, "sum", sum(sizes))
data = mm[offset:offset + csize]
# try zlib/gzip on whole & blocks
for name, fn in (("zlib", lambda b: zlib.decompress(b)), ("raw", lambda b: zlib.decompress(b, -15)), ("gzip", lambda b: zlib.decompress(b, 16 + 15))):
    try:
        out = fn(data)
        print(name, "whole OK", len(out))
    except Exception as e:
        print(name, "whole fail", e)
block_data = data
pos = 0
try:
    outs = []
    for s in sizes:
        outs.append(zlib.decompress(block_data[pos:pos + s]))
        pos += s
    print("blocks zlib OK", sum(len(x) for x in outs))
except Exception as e:
    print("blocks zlib fail", e)
