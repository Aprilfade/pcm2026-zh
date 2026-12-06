"""PCM 2026 rider carac cap breakthrough (85 -> 99).

The game hard-codes 85 as the maximum rider characteristic in several places
(setters, save loading, age conversion and the carac->label conversion).
This tool patches those immediates in GameCyclingDLL_Master.dll (backup is
created next to it) and can optionally raise the characteristics of the
player's team in a save file.

usage:
  python tools/pcm2026_cap_patch.py                       # patch the installed DLL
  python tools/pcm2026_cap_patch.py --cap 99
  python tools/pcm2026_cap_patch.py --save "<...>Career_2.cdb"
  python tools/pcm2026_cap_patch.py --restore             # restore DLL backup
"""
import argparse
import shutil
import struct
import sys
from pathlib import Path

from pcm26_paths import (cloud_dir as _pcm_cloud_dir,
                         latest_career as _pcm_latest_career,
                         appdata_game as _pcm_appdata_game)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

DEFAULT_DLL = Path(r"D:\Steam\steamapps\common\Pro Cycling Manager 2026\PCM\Binaries\Win64\GameCyclingDLL_Master.dll")
DEFAULT_CLOUD = _pcm_cloud_dir()

# (rva, old bytes, description) - PCM26 layout, reverse-engineered from the same
# clamp idiom used in PCM25 (mov/cmp reg,0x55 followed by cmovg against 0x32).
DLL_SITES = [
    (0x1DD18A, "83 FF 55", "SetCarac cmp edi,85"),
    (0x1DD18D, "B8 55 00 00 00", "SetCarac mov eax,85"),
    (0x1DDF3D, "B9 55 00 00 00", "SetLimit mov ecx,85"),
    (0x1E1718, "83 F9 55", "LoadFromTR_Age cmp ecx,85"),
    (0x1E171B, "B8 55 00 00 00", "LoadFromTR_Age mov eax,85"),
    (0x34754C, "41 BB 55 00 00 00", "LoadFromDB clamp bound r11d,85"),
    (0x4DEC9E, "83 F8 55", "carac label cmp eax,85"),
    (0x1DDDE5, "B8 55 00 00 00", "SetCarac mov eax,85 (真实函数)"),
    (0x347615, "83 F9 55", "LoadFromDB cmp ecx,85 (a)"),
    (0x347735, "83 F9 55", "LoadFromDB cmp ecx,85 (b)"),
]


def sections(data):
    pe = struct.unpack_from("<I", data, 60)[0]
    opt = pe + 24
    count = struct.unpack_from("<H", data, pe + 6)[0]
    st = opt + struct.unpack_from("<H", data, pe + 20)[0]
    return [struct.unpack_from("<IIII", data, st + i * 40 + 8) for i in range(count)]


def rva_to_off(secs, rva):
    for vs, va, rs, ro in secs:
        if va <= rva < va + max(rs, vs):
            return ro + (rva - va)
    raise SystemExit(f"rva not mapped: {rva:#x}")


def patch_dll(path, cap):
    data = bytearray(path.read_bytes())
    secs = sections(data)
    cap_byte = f"{cap:02X}"
    patched = 0
    for rva, old_hex, desc in DLL_SITES:
        old = bytes.fromhex(old_hex)
        new = bytes.fromhex(old_hex.replace("55", cap_byte))
        off = rva_to_off(secs, rva)
        cur = bytes(data[off:off + len(old)])
        if cur == new:
            print(f"  已打过: {desc}")
            continue
        if cur != old:
            raise SystemExit(f"字节不匹配 {desc} @{rva:#x}: {cur.hex()} != {old.hex()}")
        data[off:off + len(old)] = new
        patched += 1
        print(f"  补丁: {desc} @{rva:#x} {cur.hex()} -> {new.hex()}")
    if patched:
        backup = path.with_name(path.stem + ".bak-cap-orig" + path.suffix)
        if not backup.exists():
            shutil.copy2(path, backup)
            print(f"备份: {backup.name}")
        path.write_bytes(bytes(data))
    print(f"DLL 完成，补丁 {patched} 处")


def latest_save(cloud):
    best = None
    for f in Path(cloud).glob("*.cdb"):
        if "-" in f.stem:
            continue
        if best is None or f.stat().st_mtime > best.stat().st_mtime:
            best = f
    return best


def raise_save_caracs(save_path, cap):
    from cdb import read_cdb, write_cdb
    from extract import table_columns
    from rewrite_riders import set_int, fbits

    data = bytearray(read_cdb(str(save_path)))
    cyc = {c["name"]: c["values"] for c in table_columns(data, "DYN_cyclist")}
    usr = {c["name"]: c["values"] for c in table_columns(data, "GAM_user")}
    team_id = usr["fkIDteam_duplicate"][0]
    charcols = [n for n in cyc if n.startswith("charac_i_")]
    n = 0
    for i in range(len(cyc["IDcyclist"])):
        if cyc["fkIDteam"][i] != team_id:
            continue
        for col in charcols:
            if int(cyc[col][i]) < cap:
                set_int(data, "DYN_cyclist", col, i, cap)
            lim = "limit_i_" + col[len("charac_i_"):]
            if lim in cyc and int(cyc[lim][i]) < cap:
                set_int(data, "DYN_cyclist", lim, i, cap)
        set_int(data, "DYN_cyclist", "value_f_current_ability", i, fbits(float(cap)))
        n += 1
    backup = save_path.with_suffix(save_path.suffix + ".bak-cap99")
    if not backup.exists():
        shutil.copy2(save_path, backup)
    write_cdb(str(save_path), bytes(data))
    print(f"存档已改: {save_path.name}，{n} 名车手属性/上限 -> {cap}，备份 {backup.name}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dll", type=Path, default=DEFAULT_DLL)
    ap.add_argument("--cap", type=int, default=99, choices=(86, 90, 95, 99))
    ap.add_argument("--save", type=Path, default=None)
    ap.add_argument("--cloud", type=Path, default=DEFAULT_CLOUD)
    ap.add_argument("--restore", action="store_true")
    ap.add_argument("--skip-dll", action="store_true")
    args = ap.parse_args()

    if args.restore:
        backup = args.dll.with_name(args.dll.stem + ".bak-cap-orig" + args.dll.suffix)
        if not backup.exists():
            raise SystemExit("没有找到备份")
        shutil.copy2(backup, args.dll)
        print("已恢复原版 DLL")
        return

    if not args.skip_dll:
        if not args.dll.exists():
            raise SystemExit(f"找不到 DLL: {args.dll}")
        print(f"== 补丁 DLL: {args.dll.name} (cap {args.cap}) ==")
        patch_dll(args.dll, args.cap)

    save = args.save or latest_save(args.cloud)
    if save and save.exists():
        print(f"== 修改存档: {save.name} ==")
        raise_save_caracs(save, args.cap)
    else:
        print("未找到存档，跳过存档修改")


if __name__ == "__main__":
    main()
