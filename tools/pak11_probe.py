import mmap, struct, ctypes, hashlib
from pathlib import Path

PAK = Path(r"D:\Steam\steamapps\common\Pro Cycling Manager 2026\PCM\Content\Paks\pakchunk1-Windows.pak")
f = open(PAK, "rb")
mm = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
i = mm.rfind(struct.pack("<I", 0x5A6F12E1))
ioff, isize = struct.unpack_from("<qq", mm, i + 8)
p = [ioff]


def u32():
    v = struct.unpack_from("<I", mm, p[0])[0]; p[0] += 4; return v


def u64():
    v = struct.unpack_from("<Q", mm, p[0])[0]; p[0] += 8; return v


def fstr():
    n = u32(); raw = mm[p[0]:p[0] + n]; p[0] += n
    return raw.rstrip(b"\0").decode("utf-8", "ignore")


mount = fstr(); num = u32(); seed = u64()
if u32():
    u64(); u64(); p[0] += 20
fdi = None
if u32():
    a = u64(); b = u64(); p[0] += 20; fdi = (a, b)
enc_size = u32(); enc_off = p[0]
u32()
d = mm[fdi[0]:fdi[0] + fdi[1]]
q = [0]


def du32():
    v = struct.unpack_from("<I", d, q[0])[0]; q[0] += 4; return v


def dstr():
    n = du32(); raw = d[q[0]:q[0] + n]; q[0] += n
    return raw.rstrip(b"\0").decode("utf-8", "ignore")


ndir = du32(); targets = {}
for _ in range(ndir):
    dn = dstr(); nf = du32()
    for _ in range(nf):
        fn = dstr(); loc = struct.unpack_from("<i", d, q[0])[0]; q[0] += 4
        if fn in ("PCM.cxe", "Config.dat", "DefaultOptions.xml"):
            targets[dn + fn] = loc

lib = ctypes.WinDLL(r"D:\Desktop\work\pcm2026-汉化\build\oo2core_9_win64.dll")
fn = lib.OodleLZ_Decompress
fn.restype = ctypes.c_ssize_t
fn.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t,
               ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint64,
               ctypes.c_size_t, ctypes.c_uint64, ctypes.c_uint64, ctypes.c_void_p,
               ctypes.c_size_t, ctypes.c_uint32]


def decode(loc):
    b = [enc_off + loc]
    bits = struct.unpack_from("<I", mm, b[0])[0]; b[0] += 4
    comp = (bits >> 23) & 0x3F
    enc = bool(bits & (1 << 22))
    bc = (bits >> 6) & 0xFFFF
    bs = bits & 0x3F
    if bs == 0x3F:
        b[0] += 4
    def vi(bit):
        nonlocal b
        if bits & (1 << bit):
            v = struct.unpack_from("<I", mm, b[0])[0]; b[0] += 4
        else:
            v = struct.unpack_from("<Q", mm, b[0])[0]; b[0] += 8
        return v
    off = vi(31); unc = vi(30)
    csize = unc if comp == 0 else vi(29)
    sizes = [struct.unpack_from("<I", mm, b[0] + 4 * k)[0] for k in range(bc)]
    return dict(bits=bits, comp=comp, enc=enc, bc=bc, bs=bs, off=off, unc=unc, csize=csize, blocks=sizes)

for name, loc in targets.items():
    e = decode(loc)
    print("==", name, "loc", hex(loc), "comp", e["comp"], "enc", e["enc"], "bc", e["bc"], "off", hex(e["off"]), "csize", e["csize"], "unc", e["unc"], "blocks", e["blocks"][:8])
    data = mm[e["off"]:e["off"] + e["csize"]]
    print("   head", data[:32].hex())
    if e["comp"] == 0:
        print("   text?", data[:80])
