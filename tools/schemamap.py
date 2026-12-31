import struct
from pathlib import Path
import capstone

DLL = r"D:\Steam\steamapps\common\Pro Cycling Manager 2026\PCM\Binaries\Win64\GameCyclingDLL_Master.dll"
IMG = 0x180000000
OUT = Path(r"D:\Desktop\work\pcm2026-汉化\build\schemamap.txt")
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


def r2o(r):
    for va, s, ro, nm in secs:
        if va <= r < va + s:
            return ro + (r - va)
    return None


def str_at(rva):
    o = r2o(rva)
    if not o:
        return ""
    raw = data[o:o + 80].split(b"\0")[0]
    if len(raw) >= 3 and all(32 <= c < 127 for c in raw):
        return raw.decode()
    return ""


md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
md.detail = True
md.skipdata = True
tv, ts, to, _ = next(s for s in secs if s[3] == ".text")

SETTABLE = IMG + 0x138CF0
CHECKCOL = IMG + 0x139110

rows = []
regs = {}
last_edx = None
for ins in md.disasm(data[to:to + ts], IMG + tv):
    try:
        if ins.mnemonic == "lea" and ins.operands and ins.operands[-1].type == capstone.x86.X86_OP_MEM:
            m = ins.operands[-1].mem
            if m.base == capstone.x86.X86_REG_RIP:
                s = str_at(ins.address + ins.size + m.disp - IMG)
                if s:
                    rname = ins.reg_name(ins.operands[0].reg)
                    regs[rname] = (s, ins.address)
        elif ins.mnemonic == "mov" and len(ins.operands) == 2 and ins.operands[0].type == capstone.x86.X86_OP_REG:
            if ins.reg_name(ins.operands[0].reg) == "edx" and ins.operands[1].type == capstone.x86.X86_OP_IMM:
                last_edx = ins.operands[1].imm
        elif ins.mnemonic == "call":
            tgt = ins.operands[0].imm if ins.operands[0].type == capstone.x86.X86_OP_IMM else 0
            if tgt in (SETTABLE, CHECKCOL):
                kind = "SETTABLE" if tgt == SETTABLE else "CHECKCOL"
                s = None
                for reg in ("r8", "rdx"):
                    if reg in regs and abs(regs[reg][1] - ins.address) < 0x40:
                        s = regs[reg][0]
                        break
                rows.append((kind, last_edx, s, ins.address))
    except Exception:
        pass

lines = ["# kind id table_or_column name call_site"]
for kind, imm, s, at in rows:
    lines.append(f"{kind} {imm if imm is None else hex(imm)} {s} {at:#x}")
OUT.write_text("\n".join(lines), encoding="utf-8")
print("rows", len(rows), "->", OUT)
for r in rows[:40]:
    print(r)
