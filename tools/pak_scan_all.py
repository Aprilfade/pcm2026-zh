import mmap, struct
from pathlib import Path

ROOT = Path(r"D:\Steam\steamapps\common\Pro Cycling Manager 2026\PCM\Content\Paks")
MAGIC = struct.pack("<I", 0x5A6F12E1)


def parse(pak):
    f = open(pak, "rb")
    mm = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
    sz = len(mm)
    i = mm.rfind(MAGIC)
    if i < 0 or sz - i > 4096:
        return None
    ver = struct.unpack_from("<I", mm, i + 4)[0]
    ioff, isize = struct.unpack_from("<qq", mm, i + 8)
    p = ioff

    def u32():
        nonlocal p
        v = struct.unpack_from("<I", mm, p)[0]; p += 4; return v

    def u64():
        nonlocal p
        v = struct.unpack_from("<Q", mm, p)[0]; p += 8; return v

    def fstring():
        nonlocal p
        n = u32(); raw = mm[p:p + n]; p += n
        return raw.rstrip(b"\0").decode("utf-8", "ignore")

    mount = fstring(); num = u32(); seed = u64()
    fdi = None
    if u32():
        a = u64(); b = u64(); p += 20
    if u32():
        a = u64(); b = u64(); p += 20
        fdi = (a, b)
    enc_size = u32(); enc_off = p
    u32()  # nonenc count
    return dict(pak=pak, mm=mm, ver=ver, mount=mount, num=num, fdi=fdi, enc_off=enc_off, enc_size=enc_size)


pat = ("oo2core", "oodle", "Oodle", ".chk", "Script", "script", "VM", ".cxe", ".cdb")
for pak in sorted(ROOT.glob("*.pak")):
    try:
        r = parse(pak)
    except Exception as e:
        print(pak.name, "parse-fail", e); continue
    if not r:
        print(pak.name, "no footer"); continue
    mm = r["mm"]
    if not r["fdi"]:
        print(pak.name, r["ver"], r["mount"], "no FDI"); continue
    a, b = r["fdi"]
    d = mm[a:a + b]
    q = [0]

    def du32():
        v = struct.unpack_from("<I", d, q[0])[0]; q[0] += 4; return v

    def dstr():
        n = du32()
        if n > len(d) or q[0] + n > len(d):
            raise ValueError("bad string len")
        raw = d[q[0]:q[0] + n]; q[0] += n
        return raw.rstrip(b"\0").decode("utf-8", "ignore")

    try:
        ndir = du32()
    except Exception as e:
        print(pak.name, "FDI fail", e); mm.close(); continue
    hits = []
    for _ in range(ndir):
        dn = dstr(); nf = du32()
        for _ in range(nf):
            fn = dstr(); loc = struct.unpack_from("<i", d, q[0])[0]; q[0] += 4
            full = dn + fn
            low = full.lower()
            if any(k.lower() in low for k in pat):
                hits.append((full, loc))
    print(pak.name, "ver", r["ver"], "mount", r["mount"], "files", r["num"], "dirs", ndir, "hits", len(hits))
    for h in hits[:15]:
        print("   ", h[0], hex(h[1]) if h[1] >= 0 else h[1])
    mm.close()
