import mmap, struct
from pathlib import Path

ROOT = Path(r"D:\Steam\steamapps\common\Pro Cycling Manager 2026\PCM\Content\Paks")
MAGIC = struct.pack("<I", 0x5A6F12E1)
KEYS = ("oo2core", "oodle", ".chk", "script", ".cxe", ".cdb", "/vm", "vm/", "database")

for pak in sorted(ROOT.glob("*.pak")):
    try:
        f = open(pak, "rb")
        mm = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
        sz = len(mm)
        i = mm.rfind(MAGIC)
        if i < 0 or sz - i > 4096:
            print(pak.name, "no footer"); continue
        ver = struct.unpack_from("<I", mm, i + 4)[0]
        ioff, isize = struct.unpack_from("<qq", mm, i + 8)
        p = [ioff]

        def u32():
            v = struct.unpack_from("<I", mm, p[0])[0]; p[0] += 4; return v

        def u64():
            v = struct.unpack_from("<Q", mm, p[0])[0]; p[0] += 8; return v

        def fstr():
            n = u32()
            if n > 4096: raise ValueError("bad fstr")
            raw = mm[p[0]:p[0] + n]; p[0] += n
            return raw.rstrip(b"\0").decode("utf-8", "ignore")

        mount = fstr(); num = u32(); seed = u64()
        fdi = None
        if u32():
            u64(); u64(); p[0] += 20
        if u32():
            a = u64(); b = u64(); p[0] += 20; fdi = (a, b)
        enc_size = u32(); enc_off = p[0]
        u32()
        if not fdi:
            print(pak.name, ver, mount, "noFDI"); mm.close(); continue
        a, b = fdi
        d = mm[a:a + b]
        q = [0]

        def du32():
            v = struct.unpack_from("<I", d, q[0])[0]; q[0] += 4; return v

        def dstr():
            n = du32()
            if n > len(d) or q[0] + n > len(d):
                raise ValueError("bad dstr")
            raw = d[q[0]:q[0] + n]; q[0] += n
            return raw.rstrip(b"\0").decode("utf-8", "ignore")

        ndir = du32()
        hits = []
        files = 0
        err = None
        try:
            for _ in range(ndir):
                dn = dstr(); nf = du32()
                for _ in range(nf):
                    fn = dstr(); loc = struct.unpack_from("<i", d, q[0])[0]; q[0] += 4
                    files += 1
                    full = dn + fn
                    low = full.lower()
                    if any(k in low for k in KEYS):
                        hits.append((full, loc))
        except Exception as e:
            err = str(e)
        print(pak.name, "ver", ver, "mount", mount, "num", num, "dirs", ndir, "parsedFiles", files, "err", err, "hits", len(hits))
        for h in hits[:12]:
            print("   ", h[0], hex(h[1]) if h[1] >= 0 else h[1])
        mm.close()
    except Exception as e:
        print(pak.name, "FAIL", e)
