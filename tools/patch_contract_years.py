"""Patch the game DLL so ProCyclist contracts last a random 1-5 years.

Where the length comes from
---------------------------
GameProcess_Contract::OfficializeProCyclistTransfer (RVA 0x2d6050) writes the
new contract twice with the same value (current year + 1), i.e. a one-year
deal:

    ... Access(...)
    4533c9          xor  r9d, r9d
    448b4584        mov  r8d, [rbp-0x7c]        <- current year + 1
    e8 ...          call DBS_CColumn::SetIntData
    ...
    4533c9          xor  r9d, r9d
    448b4584        mov  r8d, [rbp-0x7c]
    e8 ...          call DBS_CColumn::SetIntData

Patch: replace the second write's two instructions with a jump to injected
code that draws a random 1..5 with the game's own CRandomUnique
(Cym5Random::s_fn_poGetRandom -> CRandomUnique::GetRandom) and writes
current+1 + (1..5 - 1), then jumps back.

The injected code goes into a new executable PE section, the same technique
the localization build already uses for .cjkext.

usage:
  python tools/patch_contract_years.py --dll <GameCyclingDLL_Master.dll> [--site second|first] [--dry-run]
"""
import argparse
import hashlib
import struct
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

SITE_OLD = bytes.fromhex("4533c9448b4584")   # xor r9d,r9d ; mov r8d,[rbp-0x7c]
SITES = {
    "first": dict(rva=0x2D69FD, back=0x2D6A04),
    "second": dict(rva=0x2D6ADF, back=0x2D6AE6),
}
RNG_WRAPPER = 0x0C5B70      # Cym5Random::s_fn_poGetRandom -> rax = CRandomUnique*
RNG_GET = 0x79A6B0          # CRandomUnique::GetRandom -> eax (24-bit random)


def align(n, a):
    return (n + a - 1) // a * a


def read_pe(data):
    pe = struct.unpack_from("<I", data, 60)[0]
    opt = pe + 24
    count = struct.unpack_from("<H", data, pe + 6)[0]
    opt_size = struct.unpack_from("<H", data, pe + 20)[0]
    st = opt + opt_size
    section_align, file_align = struct.unpack_from("<II", data, opt + 32)
    sections = [struct.unpack_from("<IIII", data, st + i * 40 + 8) for i in range(count)]
    return dict(pe=pe, opt=opt, count=count, st=st, sa=section_align, fa=file_align,
                sections=sections)


def rva_to_off(pe_info, rva):
    for vs, va, rs, ro in pe_info["sections"]:
        if va <= rva < va + rs:
            return ro + rva - va
    return None


def build_cave(pe_info, back_rva, mode="fixed", years=3):
    base = align(max(va + max(vs, rs) for vs, va, rs, ro in pe_info["sections"]),
                 pe_info["sa"])
    code = bytearray()
    fixups = []   # (pos, absolute rva target)

    def emit(h):
        code.extend(bytes.fromhex(h))

    def rel_call(target_rva):
        emit("E8")
        fixups.append((len(code), target_rva))
        code.extend(b"\0" * 4)

    def rel_jmp(target_rva):
        emit("E9")
        fixups.append((len(code), target_rva))
        code.extend(b"\0" * 4)

    if mode == "random":
        # The instructions right after the patch site call
        # DBS_CColumn::SetIntData with rcx = column pointer and edx = data
        # offset. Calling the RNG clobbers both, so save them first.
        emit("51")                # push rcx
        emit("52")                # push rdx      (stack stays 16-byte aligned)
        rel_call(RNG_WRAPPER)
        emit("4889C1")            # mov rcx, rax
        rel_call(RNG_GET)         # eax = random 24-bit value
        emit("6BC005")            # imul eax, eax, 5        (no overflow: 24bit * 5)
        emit("C1E818")            # shr eax, 24             -> 0..4
        emit("4533C9")            # xor r9d, r9d   (argument that the original code set)
        emit("448B4584")          # mov r8d, [rbp-0x7c]   (current year + 1)
        emit("4101C0")            # add r8d, eax   -> 1..5 year contract
        emit("5A")                # pop rdx
        emit("59")                # pop rcx
        rel_jmp(back_rva)
    else:
        # fixed extra years: end = current + 1 + (years - 1)
        emit("4533C9")            # xor r9d, r9d
        emit("448B4584")          # mov r8d, [rbp-0x7c]
        if years - 1:
            emit("4183C0" + f"{(years - 1) & 0xFF:02X}")   # add r8d, imm8
        rel_jmp(back_rva)
    end = len(code)
    pad = align(end, 16) - end
    code.extend(b"\0" * pad)
    for pos, target in fixups:
        struct.pack_into("<i", code, pos, target - (base + pos + 4))
    return base, bytes(code)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dll", type=Path, required=True)
    ap.add_argument("--site", choices=("first", "second"), default="second")
    ap.add_argument("--mode", choices=("fixed", "random"), default="fixed")
    ap.add_argument("--years", type=int, default=3)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    path = args.dll.resolve()
    data = bytearray(path.read_bytes())
    pe_info = read_pe(data)
    site = SITES[args.site]
    where = rva_to_off(pe_info, site["rva"])
    assert where is not None, "site rva not mapped"
    got = bytes(data[where:where + len(SITE_OLD)])
    assert got == SITE_OLD, f"unexpected bytes at site: {got.hex()}"

    assert 1 <= args.years <= 5, "years must be 1..5"
    base, cave = build_cave(pe_info, site["back"], args.mode, args.years)
    print(f"DLL: {path}  ({len(data)} bytes, {pe_info['count']} sections)")
    print(f"site {args.site}: rva={site['rva']:#x} old={SITE_OLD.hex()}  mode={args.mode} years={args.years}")
    print(f"cave: rva={base:#x} size={len(cave)}")
    print("cave bytes:", cave.hex())

    if args.dry_run:
        print("dry run, file unchanged")
        return

    # 1) redirect the site
    jump = b"\xE9" + struct.pack("<i", base - site["rva"] - 5)
    new_site = jump + b"\x90" * (len(SITE_OLD) - len(jump))
    data[where:where + len(SITE_OLD)] = new_site

    # 2) append a new executable section holding the cave
    st = pe_info["st"]
    count = pe_info["count"]
    hdr = bytearray(40)
    hdr[:8] = b".gmext\0\0"
    raw_align = pe_info["fa"]
    raw_size = align(len(cave), raw_align)
    raw_ptr = align(len(data), raw_align)
    struct.pack_into("<IIII", hdr, 8, len(cave), base, raw_size, raw_ptr)
    struct.pack_into("<I", hdr, 36, 0x60000020)   # code | execute | read
    data[st + count * 40: st + (count + 1) * 40] = hdr
    struct.pack_into("<H", data, pe_info["pe"] + 6, count + 1)
    struct.pack_into("<I", data, pe_info["opt"] + 56, align(base + len(cave), pe_info["sa"]))
    struct.pack_into("<I", data, pe_info["opt"] + 64, 0)   # checksum placeholder
    data.extend(b"\0" * (raw_ptr - len(data)))
    data.extend(cave)
    data.extend(b"\0" * (align(len(data), raw_align) - len(data)))

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = path.with_name(path.name + f".bak-contract-{stamp}")
    backup.write_bytes(path.read_bytes())
    path.write_bytes(data)
    print(f"backup: {backup.name}")
    print(f"written: {path}  ({len(data)} bytes)")
    print("sha256:", hashlib.sha256(data).hexdigest())


if __name__ == "__main__":
    main()
