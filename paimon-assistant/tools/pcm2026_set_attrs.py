#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""直接设置个人模式存档中玩家车手的属性值（用于测试超上限效果）。

用法：
    python pcm2026_set_attrs.py --set recuperation=255,endurance=255 --limits 255
    python pcm2026_set_attrs.py --restore
"""
from __future__ import annotations

import argparse
import json
import shutil
import struct
import sys
from datetime import datetime
from pathlib import Path

from pcm26_paths import (cloud_dir as _pcm_cloud_dir,
                         latest_career as _pcm_latest_career,
                         appdata_game as _pcm_appdata_game)

from pcm26_log import install_error_log

install_error_log("set_attrs")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from cdb import read_cdb, write_cdb, parse_block, walk          # noqa: E402


SAVE_DIR = _pcm_cloud_dir()
BAK_JSON = ROOT / "build" / "attr_test_original.json"
ATTRS = ["plain", "mountain", "medium_mountain", "downhilling", "cobble",
         "timetrial", "prologue", "sprint", "acceleration", "endurance",
         "resistance", "recuperation", "hill", "baroudeur"]


def latest_save() -> Path:
    files = sorted(SAVE_DIR.glob("ProCyclist_*.cdb"), key=lambda x: x.stat().st_mtime, reverse=True)
    files = [f for f in files if not any(k in f.name for k in (".bak", ".before", ".test", ".skillrevert", ".xprevert", ".tuning", ".content"))]
    return files[0]


def table_fields(data: bytes, table: str):
    root = parse_block(data, 0)
    tb = next(b for b in walk(root) if b.btype == 16 and b.name == table)
    cont = next(c for c in tb.children if c.btype == 18)
    rows = struct.unpack_from("<I", data, next(c for c in tb.children if c.btype == 17).payload_off)[0]
    out = {}
    for f in cont.children:
        if f.btype != 32 or not f.name:
            continue
        g = next(x for x in f.children if x.btype == 34)
        size = g.payload_end - g.payload_off
        elem = next((e for e in (4, 2, 1) if rows and size >= rows * e), None)
        out[f.name] = (g.payload_off, elem)
    return rows, out


def player_row(data: bytes, rows: int, fields: dict) -> int | None:
    off, elem = fields.get("IDcyclist", (0, 4))
    # 找 DYN_procyclist 的 fkIDcyclist
    pro_rows, pro_fields = table_fields(data, "DYN_procyclist")
    pf = pro_fields.get("fkIDcyclist", (0, 4))
    pid = struct.unpack_from("<I", data, pf[0])[0]
    for r in range(rows):
        v = struct.unpack_from("<I", data, off + r * 4)[0] if elem == 4 else data[off + r]
        if v == pid:
            return r
    return None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", default="", help="recuperation=255,endurance=255")
    ap.add_argument("--limits", type=int, default=None, help="同时设置对应上限值")
    ap.add_argument("--restore", action="store_true")
    ap.add_argument("--cdb", default="")
    args = ap.parse_args()

    path = Path(args.cdb) if args.cdb else latest_save()
    data = bytearray(read_cdb(str(path)))
    rows, fields = table_fields(bytes(data), "DYN_cyclist")
    row = player_row(bytes(data), rows, fields)
    if row is None:
        print("找不到玩家车手行")
        return
    print(f"存档: {path.name}  玩家行: {row}")

    if args.restore:
        orig = json.loads(BAK_JSON.read_text(encoding="utf-8"))
        for k, v in orig.items():
            poff, elem = fields[f"charac_i_{k}"]
            data[poff + row] = int(v) & 0xFF
        shutil.copy2(path, path.with_name(path.name + f".bak-attrrestore-{datetime.now():%Y%m%d-%H%M%S}"))
        write_cdb(str(path), bytes(data))
        print("已恢复原属性:", orig)
        return

    # 记录原值
    orig = {}
    for a in ATTRS:
        poff, elem = fields[f"charac_i_{a}"]
        orig[a] = int(data[poff + row])
    if not BAK_JSON.exists():
        BAK_JSON.write_text(json.dumps(orig), encoding="utf-8")

    sets = {}
    for part in args.set.split(","):
        if "=" in part:
            k, v = part.split("=", 1)
            sets[k.strip()] = int(v)
    changed = {}
    for k, v in sets.items():
        poff, elem = fields[f"charac_i_{k}"]
        old = int(data[poff + row])
        data[poff + row] = int(v) & 0xFF
        changed[k] = (old, int(v) & 0xFF)
        if args.limits is not None:
            lpoff, lelem = fields[f"limit_i_{k}"]
            data[lpoff + row] = int(args.limits) & 0xFF
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    shutil.copy2(path, path.with_name(path.name + f".bak-attr-{stamp}"))
    write_cdb(str(path), bytes(data))
    print("已写入:", changed, "上限:", args.limits)
    print("原值已记录:", BAK_JSON)


if __name__ == "__main__":
    main()
