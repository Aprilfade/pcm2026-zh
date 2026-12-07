#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把车手姓名里的变音符号转成 ASCII（汉化字体缺 Latin Extended 的应急处理）。

Pogačar -> Pogacar, Roglič -> Roglic, Küng -> Kung, João -> Joao ...

用法：
  python tools/pcm26_name_ascii.py                # 最新 ProCyclist 存档（自动备份）
  python tools/pcm26_name_ascii.py --save <路径>
  python tools/pcm26_name_ascii.py --no-write
"""
from __future__ import annotations

import argparse
import shutil
import sys
import time
import unicodedata
from pathlib import Path

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
sys.path.insert(0, str(ROOT / "tools"))

import struct  # noqa: E402

from cdb import read_cdb, write_cdb  # noqa: E402
from repack import build_patch, apply_patches, collect_column  # noqa: E402

SENTINEL_MIN = 0x1000000


def read_slot_strings(inner, table, col):
    got = collect_column(inner, table, col)
    if got is None:
        raise SystemExit(f"column {table}.{col} not found")
    blk34, blk35, lens = got
    pos = blk35.payload_off + 4
    out = []
    for L in lens:
        if L >= SENTINEL_MIN:
            out.append("")
            continue
        raw = inner[pos:pos + L]
        pos += L
        out.append(raw.rstrip(b"\x00").decode("utf-8", "replace"))
    return out
import pcm2026_procyclist as P  # noqa: E402

SPECIAL = {
    "ø": "o", "Ø": "O", "ł": "l", "Ł": "L", "đ": "d", "Đ": "D",
    "ß": "ss", "æ": "ae", "Æ": "AE", "œ": "oe", "Œ": "OE",
    "ð": "d", "þ": "th", "Þ": "Th", "ħ": "h", "ı": "i",
}


def ascii_name(s: str) -> str:
    out = []
    for ch in s or "":
        if ch in SPECIAL:
            out.append(SPECIAL[ch])
            continue
        d = unicodedata.normalize("NFKD", ch)
        d = "".join(c for c in d if not unicodedata.combining(c))
        d = d.encode("ascii", "ignore").decode("ascii")
        out.append(d if d else "")
    # 多空格归一
    return " ".join("".join(out).split())


def apply(save: Path, write: bool = True) -> dict:
    out = read_cdb(str(save))
    orig_len = len(out)
    changed = 0
    sample = []
    # 两列分别处理：每列改完再重新定位，避免父块 size 补丁重叠
    for col in ("gene_sz_firstname", "gene_sz_lastname"):
        strings = read_slot_strings(bytes(out), "DYN_cyclist", col)
        new = []
        for s in strings:
            n = ascii_name(s)
            if n != s:
                changed += 1
                if len(sample) < 12:
                    sample.append(f"{s!r}->{n!r}")
            new.append(n)
        patches = build_patch(bytes(out), "DYN_cyclist", col, new)
        out = apply_patches(bytes(out), patches)
    info = {"changed": changed, "sample": sample, "bytes": len(out) - orig_len}
    if write:
        if P.game_running():
            print("警告：游戏正在运行，改名可能被游戏覆盖；建议退出游戏后再执行。")
        backup = save.with_name(save.name + f".bak-ascii-{time.strftime('%Y%m%d-%H%M%S')}")
        shutil.copy2(save, backup)
        write_cdb(str(save), bytes(out))
        info["backup"] = backup.name
    return info


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--save", default=None)
    ap.add_argument("--no-write", action="store_true")
    args = ap.parse_args()
    save = Path(args.save) if args.save else P.latest_procyclist_save()
    res = apply(save, write=not args.no_write)
    print("存档:", save.name)
    print("改名数量:", res["changed"], " 体积变化:", res["bytes"])
    for s in res["sample"]:
        print("  ", s)
    if "backup" in res:
        print("备份:", res["backup"])


if __name__ == "__main__":
    main()
