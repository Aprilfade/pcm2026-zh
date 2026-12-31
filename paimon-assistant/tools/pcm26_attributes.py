#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""读写 ProCyclist 存档里的车手属性（charac_i_* / limit_i_*）。

属性在存档里是「每行 1 字节、4 行打包进一个 u32」，位于字段的 type-34 块里。
写属性必须在游戏退出后执行，否则会被游戏覆盖。
"""
from __future__ import annotations

import shutil
import sys
import time
from pathlib import Path

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
sys.path.insert(0, str(ROOT / "tools"))

from cdb import read_cdb, write_cdb  # noqa: E402
import rewrite_riders as R  # noqa: E402
import pcm2026_procyclist as P  # noqa: E402

ATTRS = [
    "charac_i_plain", "charac_i_mountain", "charac_i_hill", "charac_i_sprint",
    "charac_i_timetrial", "charac_i_endurance", "charac_i_resistance",
    "charac_i_recuperation", "charac_i_acceleration",
]
LIMITS = ["limit_i_sprint", "limit_i_acceleration", "limit_i_endurance", "limit_i_resistance"]

LABELS = {
    "charac_i_plain": "平路", "charac_i_mountain": "爬坡", "charac_i_hill": "丘陵",
    "charac_i_sprint": "冲刺", "charac_i_timetrial": "计时", "charac_i_endurance": "耐力",
    "charac_i_resistance": "抗疲劳", "charac_i_recuperation": "恢复",
    "charac_i_acceleration": "加速",
}


def _parts(data):
    return R.table_parts(data, "DYN_cyclist")


def _col_block(data, table, name):
    root, tbl, container, fields, rows, meta17 = table
    f = fields[name]
    return next(g for g in f.children if g.btype == 34)


def read_attributes(save_path=None):
    save = Path(save_path) if save_path else P.latest_procyclist_save()
    data = read_cdb(str(save))
    dp, cyc, idx, rid = P.procyclist_info(data)
    table = R.table_parts(data, "DYN_cyclist")
    out = {"id": rid, "row": idx, "attrs": {}, "limits": {}}
    for name in ATTRS + LIMITS:
        blk = _col_block(data, table, name)
        word = int.from_bytes(data[blk.payload_off + (idx // 4) * 4:
                                  blk.payload_off + (idx // 4) * 4 + 4], "little")
        out["attrs" if name in ATTRS else "limits"][name] = (word >> (8 * (idx % 4))) & 0xFF
    return out


def apply_updates(updates: dict, save_path=None) -> dict:
    """updates: {column: delta}，按当前值 +delta 写入（0~99，受 limit 限制）。"""
    save = Path(save_path) if save_path else P.latest_procyclist_save()
    data = bytearray(read_cdb(str(save)))
    dp, cyc, idx, rid = P.procyclist_info(data)
    table = R.table_parts(data, "DYN_cyclist")
    cur = read_attributes(save)
    applied = {}
    for name, delta in updates.items():
        if name not in ATTRS or not delta:
            continue
        blk = _col_block(data, table, name)
        word_off = blk.payload_off + (idx // 4) * 4
        word = int.from_bytes(data[word_off:word_off + 4], "little")
        shift = 8 * (idx % 4)
        val = (word >> shift) & 0xFF
        limit = 99
        lim_name = name.replace("charac_i_", "limit_i_")
        if lim_name in LIMITS:
            lb = _col_block(data, table, lim_name)
            lw = int.from_bytes(data[lb.payload_off + (idx // 4) * 4:
                                     lb.payload_off + (idx // 4) * 4 + 4], "little")
            limit = min(99, (lw >> shift) & 0xFF)
        new = max(0, min(limit, val + int(delta)))
        if new == val:
            applied[name] = 0
            continue
        word = (word & ~(0xFF << shift)) | (new << shift)
        data[word_off:word_off + 4] = word.to_bytes(4, "little")
        applied[name] = new - val
    backup = save.with_name(save.name + f".bak-attr-{time.strftime('%Y%m%d-%H%M%S')}")
    shutil.copy2(save, backup)
    write_cdb(str(save), bytes(data))
    return {"applied": applied, "backup": backup.name}


if __name__ == "__main__":
    import json
    info = read_attributes()
    print(json.dumps({ATTRS and LABELS.get(k, k): v for k, v in info["attrs"].items()},
                     ensure_ascii=False, indent=1))
    print("limits:", info["limits"])
