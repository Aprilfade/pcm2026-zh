#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把个人模式车手的国籍改成指定国家（改存档 DYN_cyclist.fkIDregion）。

用法:
  python tools/set_nationality.py --country China --dry-run
  python tools/set_nationality.py --country China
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
import rewrite_riders as R  # noqa: E402
import pcm2026_procyclist as P  # noqa: E402


def table_cols(data, name):
    return {c["name"]: c["values"] for c in P.table_columns(data, name)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--save", type=Path, default=None)
    ap.add_argument("--country", default="China")
    ap.add_argument("--region", type=int, default=None)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    save = args.save
    if save is None:
        cands = sorted(P.SAVE_DIR.glob("*.cdb"), key=lambda p: p.stat().st_mtime)
        cands = [p for p in cands if P.SAVE_DIR == p.parent and not p.name.startswith("Career_")]
        if not cands:
            raise SystemExit("找不到个人模式存档")
        save = cands[-1]
    data = bytearray(read_cdb(str(save)))
    dp, cyc, idx, rid = P.procyclist_info(data)

    country = table_cols(data, "STA_country")
    region = table_cols(data, "STA_region")
    names = country.get("gene_sz_flag") or country.get("gene_sz_name") or []
    ids = country.get("IDcountry") or []
    want = args.country.strip().lower()
    cn_ids = [int(cid) for cid, nm in zip(ids, names)
              if str(nm).strip().lower() in (want, "chn", "china", "中国")]
    if not cn_ids:
        print("找不到国家:", args.country)
        print("可用示例:", [str(n) for n in names[:20]])
        return 1
    rids = region.get("IDregion") or []
    rcids = region.get("fkIDcountry") or []
    regions = [int(rid_) for rid_, cid in zip(rids, rcids) if int(cid) in cn_ids]
    if not regions:
        print("该国没有 region 记录")
        return 1
    target_region = args.region if args.region is not None else regions[0]

    cur_region = int(cyc["fkIDregion"][idx])
    cur_country = None
    for rid_, cid in zip(rids, rcids):
        if int(rid_) == cur_region:
            cur_country = int(cid)
            break
    cur_name = next((nm for cid, nm in zip(ids, names) if int(cid) == cur_country), "?")

    print(f"存档: {save}")
    print(f"车手: {cyc['gene_sz_firstname'][idx]} {cyc['gene_sz_lastname'][idx]} (id={rid})")
    print(f"当前: region={cur_region} country={cur_country} ({cur_name})")
    print(f"目标: region={target_region} country={cn_ids[0]} ({args.country})")
    if args.dry_run:
        print("dry-run，不写入")
        return 0

    bak = ROOT / "build" / f"backup_nationality_{time.strftime('%Y%m%d_%H%M%S')}" / save.name
    bak.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(save, bak)
    R.set_int(data, "DYN_cyclist", "fkIDregion", idx, target_region)
    write_cdb(str(save), bytes(data))
    chk = bytearray(read_cdb(str(save)))
    _, cyc2, idx2, _ = P.procyclist_info(chk)
    print("已写入，新 region =", int(cyc2["fkIDregion"][idx2]))
    print("备份:", bak)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
