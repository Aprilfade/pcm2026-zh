import struct
from pathlib import Path
import capstone

DLL = r"D:\Steam\steamapps\common\Pro Cycling Manager 2026\PCM\Binaries\Win64\GameCyclingDLL_Master.dll"
IMG = 0x180000000
data = Path(DLL).read_bytes()
e = struct.unpack_from("<I", data, 0x3C)[0]
nsec = struct.unpack_from("<H", data, e + 6)[0]
opt = e + 24
so = opt + struct.unpack_from("<H", data, e + 20)[0]
secs = []
for i in range(nsec):
    o = so + i * 40
    vs, va, rs, ro = struct.unpack_from("<IIII", data, o + 8)
    secs.append((va, max(vs, rs), ro, data[o:o + 8].rstrip(b"\0").decode("latin1")))


def off2rva(off):
    for va, s, ro, nm in secs:
        if ro <= off < ro + s:
            return va + (off - ro), nm
    return None, None


def r2o(r):
    for va, s, ro, nm in secs:
        if va <= r < va + s:
            return ro + (r - va)
    return None


tv, ts, to, _ = next(s for s in secs if s[3] == ".text")
blob = data[to:to + ts]
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
md.detail = True

targets = []
for off in (12387472, 12388200, 12397184):
    rva, sec = off2rva(off)
    s = data[off:off + 40].split(b"\0")[0].decode("latin1")
    print(f"string off={off} rva={rva:#x} sec={sec} text={s!r}")
    targets.append((rva, s))

for rva, s in targets:
    va_t = IMG + rva
    refs = []
    for i in range(len(blob) - 7):
        if blob[i] == 0x48 and blob[i + 1] == 0x8D and (blob[i + 2] & 0xC7) == 0x05:
            disp = struct.unpack_from("<i", blob, i + 3)[0]
            addr = tv + i
            if addr + 7 + disp == va_t:
                refs.append(addr)
    print(f"\n== {s}: lea refs {len(refs)} {[hex(x) for x in refs[:6]]}")
    for r in refs[:3]:
        off = r2o(r - 0x40)
        print("  context:")
        n = 0
        for ins in md.disasm(data[off:off + 0x120], IMG + r - 0x40):
            print(f"    {ins.address:#x}: {ins.mnemonic:8s} {ins.op_str}")
            n += 1
            if n > 40:
                break
