import mmap, struct, hashlib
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


mount = fstring(); num = u32(); seed = u64()
has_phi = u32(); phi = None
if has_phi:
    a = u64(); b = u64(); h = mm[p:p + 20]; p += 20; phi = (a, b, h)
has_fdi = u32(); fdi = None
if has_fdi:
    a = u64(); b = u64(); h = mm[p:p + 20]; p += 20; fdi = (a, b, h)
enc_size = u32(); enc_off = p; p += enc_size
nonenc = u32()

loc = 0x814C0
q = enc_off + loc
bits = struct.unpack_from("<I", mm, q)[0]; q += 4
comp = (bits >> 23) & 0x3F
enc = bool(bits & (1 << 22))
bc = (bits >> 6) & 0xFFFF
bsize_code = bits & 0x3F
if bsize_code == 0x3F:
    bsize = struct.unpack_from("<I", mm, q)[0]; q += 4
else:
    bsize = bsize_code << 11
print("bits", hex(bits), "comp", comp, "enc", enc, "bc", bc, "bsize", bsize)


def varint(bit):
    global q
    if bits & (1 << bit):
        v = struct.unpack_from("<I", mm, q)[0]; q += 4
    else:
        v = struct.unpack_from("<Q", mm, q)[0]; q += 8
    return v


offset = varint(31)
unc = varint(30)
csize = unc if comp == 0 else varint(29)
serial = 8 + 8 + 8 + 4 + 0 + 20 + ((4 + 16 * bc) if comp else 0) + 1 + 4
print("offset", hex(offset), "csize", csize, "unc", unc, "serialized_size", serial, "entry_bytes_used", q - (enc_off + loc))
assert offset + csize <= len(mm), "out of range"

raw = mm[offset:offset + csize]
print("sha256 compressed", hashlib.sha256(raw).hexdigest(), "len", len(raw))
print("head", raw[:64].hex())
print("ascii", "".join(chr(b) if 32 <= b < 127 else "." for b in raw[:64]))
Path(r"D:\Desktop\work\pcm2026-汉化\build\pcm_cxe_raw.bin").write_bytes(raw)
