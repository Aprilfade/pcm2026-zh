import struct
from pathlib import Path

DLL = r"D:\Steam\steamapps\common\Pro Cycling Manager 2026\PCM\Binaries\Win64\GameCyclingDLL_Master.dll"
IMG = 0x180000000
data = Path(DLL).read_bytes()
e = struct.unpack_from("<I", data, 0x3C)[0]
nsec = struct.unpack_from("<H", data, e + 6)[0]
opt = e + 24
sec_off = opt + struct.unpack_from("<H", data, e + 20)[0]
sections = []
for i in range(nsec):
    o = sec_off + i * 40
    vs, va, rs, ro = struct.unpack_from("<IIII", data, o + 8)
    sections.append((va, max(vs, rs), ro, data[o:o + 8].rstrip(b"\0").decode("latin1")))


def off2rva(off):
    for va, size, ro, nm in sections:
        if ro <= off < ro + size:
            return va + (off - ro), nm
    return None, None


def rva2off(rva):
    for va, size, ro, nm in sections:
        if va <= rva < va + size:
            return ro + (rva - va)
    return None


# 找到 "GameManager_FireStaff" 字符串的 RVA
needle = b"GameManager_FireStaff\x00"
off = data.find(needle)
rva, sec = off2rva(off)
print("string off", off, "rva", hex(rva) if rva else None, "section", sec)
va = IMG + rva
print("VA", hex(va))

# 在 .rdata/.data 中找指向该字符串的指针（命令表）
hits = []
for va_sec, size, ro, nm in sections:
    if nm not in (".rdata", ".data"):
        continue
    blob = data[ro:ro + size]
    for i in range(0, len(blob) - 8, 8):
        q = struct.unpack_from("<Q", blob, i)[0]
        if q == va:
            hits.append((va_sec + i, nm))
print("pointer hits", [(hex(a), n) for a, n in hits])

# 打印附近表项：假设 {name_ptr, func_ptr} 或 name 字符串数组
for a, nm in hits[:4]:
    o = rva2off(a)
    start = o - 0x80
    print(f"\n-- around {a:#x} ({nm})")
    for i in range(0, 0x120, 8):
        q = struct.unpack_from("<Q", data, start + i)[0]
        r = q - IMG if IMG <= q < IMG + 0x2000000 else None
        s = ""
        if r:
            so = rva2off(r)
            if so:
                raw = data[so:so + 48].split(b"\0")[0]
                if all(32 <= c < 127 for c in raw) and len(raw) >= 3:
                    s = raw.decode()
        print(f"   +0x{i:03x}: {q:#018x} {('-> ' + s) if s else ''}")
