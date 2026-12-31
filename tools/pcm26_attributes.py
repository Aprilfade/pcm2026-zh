#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""读写 ProCyclist 存档里的车手属性（charac_i_* / limit_i_*）。

数值列在存档里是「每行一个 u32」，位于字段的 type-34 块里。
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
    "charac_i_plain", "charac_i_mountain", "charac_i_medium_mountain", "charac_i_hill",
    "charac_i_sprint", "charac_i_timetrial", "charac_i_prologue", "charac_i_endurance",
    "charac_i_resistance", "charac_i_recuperation", "charac_i_acceleration",
    "charac_i_downhilling", "charac_i_cobble", "charac_i_baroudeur",
]
LIMITS = ["limit_i_sprint", "limit_i_acceleration", "limit_i_endurance", "limit_i_resistance"]

LABELS = {
    "charac_i_plain": "平路", "charac_i_mountain": "高山", "charac_i_medium_mountain": "山地",
    "charac_i_hill": "丘陵", "charac_i_sprint": "冲刺", "charac_i_timetrial": "计时",
    "charac_i_prologue": "序章", "charac_i_endurance": "耐力", "charac_i_resistance": "抗性",
    "charac_i_recuperation": "恢复", "charac_i_acceleration": "加速",
    "charac_i_downhilling": "下坡", "charac_i_cobble": "石板", "charac_i_baroudeur": "突围",
}


def _table(data):
    return R.table_parts(data, "DYN_cyclist")


def _col_block(data, table, name):
    root, tbl, container, fields, rows, meta17 = table
    f = fields[name]
    return next(g for g in f.children if g.btype == 34)


def _col_width(data, table, name):
    """按 payload 字节数 / 行数推断字节宽度：新档 4，旧档部分列 1。"""
    blk = _col_block(data, table, name)
    nrows = int(table[4]) or 0
    nbytes = blk.payload_end - blk.payload_off
    if nrows and nbytes >= nrows:
        for w in (4, 2, 1):
            if nbytes // nrows == w:
                return w
    return 4


def _read_u32(data, table, name, row):
    blk = _col_block(data, table, name)
    w = _col_width(data, table, name)
    off = blk.payload_off + row * w
    return int.from_bytes(data[off:off + w], "little")


def _write_u32(data, table, name, row, value):
    blk = _col_block(data, table, name)
    w = _col_width(data, table, name)
    off = blk.payload_off + row * w
    data[off:off + w] = int(value).to_bytes(w, "little")


def read_attributes(save_path=None):
    save = Path(save_path) if save_path else P.latest_procyclist_save()
    data = read_cdb(str(save))
    dp, cyc, idx, rid = P.procyclist_info(data)
    table = _table(data)
    out = {"id": rid, "row": idx, "attrs": {}, "limits": {}}
    for name in ATTRS:
        out["attrs"][name] = _read_u32(data, table, name, idx)
    for name in LIMITS:
        out["limits"][name] = _read_u32(data, table, name, idx)
    return out


def read_for(rid: int, save_path=None):
    save = Path(save_path) if save_path else P.latest_procyclist_save()
    data = read_cdb(str(save))
    dp, cyc, idx, rid0 = P.procyclist_info(data)
    ids = [int(x) for x in cyc["IDcyclist"]]
    if int(rid) not in ids:
        return None
    row = ids.index(int(rid))
    table = _table(data)
    out = {"id": int(rid), "row": row, "attrs": {}, "limits": {}}
    for name in ATTRS:
        out["attrs"][name] = _read_u32(data, table, name, row)
    for name in LIMITS:
        out["limits"][name] = _read_u32(data, table, name, row)
    return out


def apply_updates(updates: dict, save_path=None) -> dict:
    """updates: {column: delta}，按当前值 +delta 写入（0~99，受 limit 限制）。"""
    save = Path(save_path) if save_path else P.latest_procyclist_save()
    data = bytearray(read_cdb(str(save)))
    dp, cyc, idx, rid = P.procyclist_info(data)
    table = _table(data)
    applied = {}
    for name, delta in updates.items():
        if name not in ATTRS or not delta:
            continue
        val = _read_u32(data, table, name, idx)
        limit = 99
        lim_name = name.replace("charac_i_", "limit_i_")
        if lim_name in LIMITS:
            try:
                limit = min(99, _read_u32(data, table, lim_name, idx))
            except Exception:
                limit = 99
        new = max(0, min(limit, val + int(delta)))
        if new == val:
            applied[name] = 0
            continue
        _write_u32(data, table, name, idx, new)
        applied[name] = new - val
    backup = save.with_name(save.name + f".bak-attr-{time.strftime('%Y%m%d-%H%M%S')}")
    shutil.copy2(save, backup)
    write_cdb(str(save), bytes(data))
    return {"applied": applied, "backup": backup.name}


if __name__ == "__main__":
    import json
    info = read_attributes()
    print(json.dumps({LABELS.get(k, k): v for k, v in info["attrs"].items()},
                     ensure_ascii=False, indent=1))
    print("limits:", info["limits"])
