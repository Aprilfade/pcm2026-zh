import mmap, struct, hashlib
from pathlib import Path

PAK = Path(r"D:\Steam\steamapps\common\Pro Cycling Manager 2026\PCM\Content\Paks\pakchunk1-Windows.pak")
f = open(PAK, "rb")
mm = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
sz = len(mm)

i = mm.rfind(struct.pack("<I", 0x5A6F12E1))
ver = struct.unpack_from("<I", mm, i + 4)[0]
ioff, isize = struct.unpack_from("<qq", mm, i + 8)
print("ver", ver, "ioff", hex(ioff), "isize", isize)

p = ioff


def u32():
    global p
    v = struct.unpack_from("<I", mm, p)[0]
    p += 4
    return v


def u64():
    global p
    v = struct.unpack_from("<Q", mm, p)[0]
    p += 8
    return v


def i32():
    global p
    v = struct.unpack_from("<i", mm, p)[0]
    p += 4
    return v


def fstring():
    global p
    n = u32()
    raw = mm[p:p + n]
    p += n
    return raw.rstrip(b"\0").decode("utf-8", "ignore")


mount = fstring()
num = u32()
seed = u64()
has_phi = u32()
phi = None
if has_phi:
    phi_off = u64(); phi_size = u64(); phi_hash = mm[p:p + 20]; p += 20
    phi = (phi_off, phi_size, phi_hash)
has_fdi = u32()
fdi = None
if has_fdi:
    fdi_off = u64(); fdi_size = u64(); fdi_hash = mm[p:p + 20]; p += 20
    fdi = (fdi_off, fdi_size, fdi_hash)
enc_size = u32()
enc_off = p
p += enc_size
nonenc = u32()
print("mount", mount, "num", num, "seed", hex(seed), "hasPHI", has_phi, "PHI", phi and (hex(phi[0]), phi[1]), "hasFDI", has_fdi, "FDI", fdi and (hex(fdi[0]), fdi[1]), "encSize", enc_size, "nonenc", nonenc)
print("index cursor end", hex(p), "index end", hex(ioff + isize))

# verify hashes
if phi:
    h = hashlib.sha1(mm[phi[0]:phi[0] + phi[1]]).digest()
    print("PHI sha1 match", h == phi[2])
if fdi:
    h = hashlib.sha1(mm[fdi[0]:fdi[0] + fdi[1]]).digest()
    print("FDI sha1 match", h == fdi[2])

# FDI parse
d = mm[fdi[0]:fdi[0] + fdi[1]]
q = 0


def dv_u32():
    global q
    v = struct.unpack_from("<I", d, q)[0]; q += 4; return v


def dv_i32():
    global q
    v = struct.unpack_from("<i", d, q)[0]; q += 4; return v


def dv_str():
    global q
    n = dv_u32()
    raw = d[q:q + n]; q += n
    return raw.rstrip(b"\0").decode("utf-8", "ignore")


ndir = dv_u32()
targets = {}
for _ in range(ndir):
    dn = dv_str()
    nf = dv_u32()
    for _ in range(nf):
        fn = dv_str()
        loc = dv_i32()
        targets[dn + fn] = loc
print("dirs", ndir, "files", len(targets))
for k in ("Content/Scripts/PCM.cxe", "Content/Database/OfficialRelease.cdb", "Content/Xml/Config.dat"):
    if k in targets:
        print("loc", k, hex(targets[k]) if targets[k] >= 0 else targets[k])
