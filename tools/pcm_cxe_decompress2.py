import mmap, struct, ctypes, hashlib
from pathlib import Path

PAK = Path(r"D:\Steam\steamapps\common\Pro Cycling Manager 2026\PCM\Content\Paks\pakchunk1-Windows.pak")
f = open(PAK, "rb")
mm = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
data_off = 0x223E00000
# FPakEntry 数据区头
off = data_off
zero = struct.unpack_from("<Q", mm, off)[0]; off += 8
csize = struct.unpack_from("<Q", mm, off)[0]; off += 8
unc = struct.unpack_from("<Q", mm, off)[0]; off += 8
method = struct.unpack_from("<I", mm, off)[0]; off += 4
h = mm[off:off + 20]; off += 20
nblocks = struct.unpack_from("<I", mm, off)[0]; off += 4
blocks = []
for _ in range(nblocks):
    s, e = struct.unpack_from("<QQ", mm, off); off += 16
    blocks.append((s, e))
flags = mm[off]; off += 1
bsize = struct.unpack_from("<I", mm, off)[0]; off += 4
header_size = off - data_off
print("data header:", "zero", zero, "csize", csize, "unc", unc, "method", method, "nblocks", nblocks, "header", header_size, "flags", flags, "bsize", bsize)
print("blocks", blocks)

payload = data_off
lib = ctypes.WinDLL(r"D:\Desktop\work\pcm2026-汉化\build\oo2core_9_win64.dll")
fn = lib.OodleLZ_Decompress
fn.restype = ctypes.c_ssize_t
fn.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t,
               ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint64,
               ctypes.c_size_t, ctypes.c_uint64, ctypes.c_uint64, ctypes.c_void_p,
               ctypes.c_size_t, ctypes.c_uint32]

parts = []
total_unc = unc
done = 0
for i, (s, e) in enumerate(blocks):
    comp = mm[payload + s: payload + e]
    osz = min(bsize, total_unc - done) if bsize else (e - s)
    ob = ctypes.create_string_buffer(osz)
    n = fn(comp, len(comp), ob, osz, 1, 0, 0, 0, 0, 0, 0, None, 0, 3)
    print("block", i, "comp", len(comp), "out", osz, "ret", n)
    if n != osz:
        raise SystemExit("fail block %d" % i)
    parts.append(ob.raw[:osz])
    done += osz
out = b"".join(parts)
Path(r"D:\Desktop\work\pcm2026-汉化\build\pcm_cxe.bin").write_bytes(out)
print("total", len(out), "expected", unc, "sha256", hashlib.sha256(out).hexdigest())
for key in (b"GameManager", b"FireStaff", b"HireStaff", b"GameManager_FireStaff"):
    print(key, out.find(key))
print("head", out[:64].hex())
print("ascii", "".join(chr(b) if 32 <= b < 127 else "." for b in out[:64]))
