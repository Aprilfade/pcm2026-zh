#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""个人模式竞技状态（fitness）设为 100%。

用法：
  python tools/pcm26_form.py            # 用最新 ProCyclist 存档，设为 100
  python tools/pcm26_form.py --value 95
  python tools/pcm26_form.py --save <路径> --no-write   # 只测不写

对应表：DYN_cyclist_fitness
  value_f_FIT        当前竞技状态
  value_f_prepa      准备度（同步设为同值）
  value_f_freshness  新鲜度（设为 100）
"""
from __future__ import annotations

import argparse
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
sys.path.insert(0, str(ROOT / "tools"))

from cdb import read_cdb, write_cdb  # noqa: E402
from extract import table_columns  # noqa: E402
from rewrite_riders import set_int, fbits  # noqa: E402
import pcm2026_procyclist as P  # noqa: E402


def _f(bit) -> float:
    import struct
    try:
        return struct.unpack("<f", struct.pack("<I", int(bit)))[0]
    except Exception:
        return 0.0


def find_row(data, rid: int) -> int:
    cols = {c["name"]: c["values"] for c in table_columns(data, "DYN_cyclist_fitness")}
    ids = [int(x) for x in cols["IDcyclist"]]
    return ids.index(rid)


def apply(save: Path, value: float, write: bool = True) -> dict:
    data = bytearray(read_cdb(str(save)))
    dp, cyc, idx, rid = P.procyclist_info(data)
    row = find_row(data, rid)
    before = {}
    cols = {c["name"]: c["values"] for c in table_columns(bytes(data), "DYN_cyclist_fitness")}
    for k in ("value_f_FIT", "value_f_prepa", "value_f_freshness"):
        before[k] = round(_f(cols[k][row]), 2)
    set_int(data, "DYN_cyclist_fitness", "value_f_FIT", row, fbits(value))
    set_int(data, "DYN_cyclist_fitness", "value_f_prepa", row, fbits(value))
    set_int(data, "DYN_cyclist_fitness", "value_f_freshness", row, fbits(100.0))
    after = {}
    cols2 = {c["name"]: c["values"] for c in table_columns(bytes(data), "DYN_cyclist_fitness")}
    for k in ("value_f_FIT", "value_f_prepa", "value_f_freshness"):
        after[k] = round(_f(cols2[k][row]), 2)
    if write:
        if P.game_running():
            print("警告：游戏正在运行，存档可能被游戏覆盖；建议完全退出游戏后再执行。")
        backup = save.with_name(save.name + f".bak-form100-{time.strftime('%Y%m%d-%H%M%S')}")
        shutil.copy2(save, backup)
        write_cdb(str(save), bytes(data))
        print("已写入:", save, "备份:", backup.name)
    return {"rider": rid, "row": row, "before": before, "after": after}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--save", default=None)
    ap.add_argument("--value", type=float, default=100.0)
    ap.add_argument("--no-write", action="store_true")
    args = ap.parse_args()
    save = Path(args.save) if args.save else P.latest_procyclist_save()
    res = apply(save, args.value, write=not args.no_write)
    print("存档:", save.name)
    print("车手:", res["rider"], "行:", res["row"])
    print("修改前:", res["before"])
    print("修改后:", res["after"])


if __name__ == "__main__":
    main()
