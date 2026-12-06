#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把个人车手的「技能树等级 / 技能点 / 已用点数」恢复成强化前的值。

数据来源：存档备份 ProCyclist_2.cdb.bak-pcbuff-20261202-173900
（该备份是执行技能强化之前的原始存档）

用法：
  python tools/pcm2026_procyclist_unbuff.py
"""
from __future__ import annotations

import shutil
import struct
import sys
from datetime import datetime
from pathlib import Path

from pcm26_paths import (cloud_dir as _pcm_cloud_dir,
                         latest_career as _pcm_latest_career,
                         appdata_game as _pcm_appdata_game)

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cdb import read_cdb, write_cdb, parse_block, walk     # noqa: E402
from extract import table_columns                          # noqa: E402

SAVE_DIR = _pcm_cloud_dir()
CUR = SAVE_DIR / "ProCyclist_2.cdb"
BAK = SAVE_DIR / "ProCyclist_2.cdb.bak-pcbuff-20261202-173900"


def table_block(data: bytes, name: str):
    root = parse_block(data, 0)
    return next(b for b in walk(root) if b.btype == 16 and b.name == name)


def read_values(path: Path):
    data = read_cdb(str(path))
    out = {}
    for name, col in (("DYN_procyclist", "value_i_pcomp"),):
        blk = table_block(data, name)
        cont = next(c for c in blk.children if c.btype == 18)
        f = next(x for x in cont.children if x.btype == 32 and x.name == col)
        g = next(g for g in f.children if g.btype == 34)
        out[col] = struct.unpack_from("<I", data, g.payload_off)[0]
    blk = table_block(data, "DYN_procyclist_skilltree")
    cont = next(c for c in blk.children if c.btype == 18)
    for col in ("value_i_level", "value_i_used"):
        f = next(x for x in cont.children if x.btype == 32 and x.name == col)
        g = next(g for g in f.children if g.btype == 34)
        words = []
        for i in range(3):
            b = data[g.payload_off + i * 4: g.payload_off + i * 4 + 4]
            if len(b) < 4:
                break
            words.append(struct.unpack("<I", b)[0])
        out[col] = words
    return out


def main() -> None:
    if not BAK.exists():
        raise SystemExit(f"缺少备份: {BAK}")
    old = read_values(BAK)
    print("强化前的值:")
    print("  技能点 pcomp:", old["value_i_pcomp"])
    print("  技能等级 words:", [hex(w) for w in old["value_i_level"]])
    print("  已用点数 words:", [hex(w) for w in old["value_i_used"]])

    data = bytearray(read_cdb(str(CUR)))
    # 1) 技能点
    blk = table_block(bytes(data), "DYN_procyclist")
    cont = next(c for c in blk.children if c.btype == 18)
    f = next(x for x in cont.children if x.btype == 32 and x.name == "value_i_pcomp")
    g = next(g for g in f.children if g.btype == 34)
    struct.pack_into("<I", data, g.payload_off, old["value_i_pcomp"])
    # 2) 技能等级 + 已用点数
    blk = table_block(bytes(data), "DYN_procyclist_skilltree")
    cont = next(c for c in blk.children if c.btype == 18)
    for col in ("value_i_level", "value_i_used"):
        f = next(x for x in cont.children if x.btype == 32 and x.name == col)
        g = next(g for g in f.children if g.btype == 34)
        for i, w in enumerate(old[col]):
            struct.pack_into("<I", data, g.payload_off + i * 4, w)

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = CUR.with_name(f"{CUR.name}.bak-skillrevert-{stamp}")
    shutil.copy2(CUR, backup)
    write_cdb(str(CUR), bytes(data))
    print(f"\n已恢复技能等级/技能点，备份: {backup.name}")
    print("进游戏打开技能页面确认。")


if __name__ == "__main__":
    main()
