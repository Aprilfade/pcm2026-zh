#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PCM26 个人模式（ProCyclist）存档工具

已破译的个人模式存档格式要点：
- DYN_cyclist 的 charac_i_* / limit_i_* 列在个人模式存档中是
  「每名车手 1 字节」的数组（按行号索引），不是 u32 数组。
- 潜力 value_f_potentiel 是 float（0.5 ~ 6.0，最大 6.0）。
- DYN_procyclist.value_i_pcomp 为可用技能点。
- DYN_procyclist_skilltree.value_i_level 为 3 个 u32，
  little-endian 字节即 12 个技能的等级。

用法：
  python tools/pcm2026_procyclist.py status
  python tools/pcm2026_procyclist.py buff          # 属性90/上限99/潜力6.0/技能满级/技能点
  python tools/pcm2026_procyclist.py buff --save <存档.cdb>
"""
from __future__ import annotations

import argparse
import shutil
import struct
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from cdb import read_cdb, write_cdb, parse_block, walk      # noqa: E402
from extract import table_columns                            # noqa: E402

SAVE_DIR = Path(
    r"C:\Users\ice\AppData\Roaming\Pro Cycling Manager 2026\Cloud\76561198399095160"
)
CAP = 90          # 属性上限（比赛内 90 不会被状态修正扣）
LIMIT_CAP = 99    # 潜力上限列
POTENTIAL = 6.0   # 潜力最大值
SKILL_MAX = 5     # 单技能最高等级
PCOMP = 60        # 可用技能点


def fbits(x: float) -> int:
    return struct.unpack("<I", struct.pack("<f", x))[0]


def fval(bits: int) -> float:
    return struct.unpack("<f", struct.pack("<I", int(bits) & 0xFFFFFFFF))[0]


def game_running() -> bool:
    import subprocess
    try:
        out = subprocess.check_output(
            ["powershell", "-NoProfile", "-Command",
             "(Get-Process PCM-Win64-Shipping -ErrorAction SilentlyContinue | Measure-Object).Count"],
            timeout=10,
        ).decode().strip()
        return out not in ("0", "")
    except Exception:
        return False


def latest_procyclist_save() -> Path:
    saves = sorted(SAVE_DIR.glob("ProCyclist_*.cdb"), key=lambda p: p.stat().st_mtime)
    if not saves:
        raise SystemExit(f"找不到个人模式存档: {SAVE_DIR}")
    return saves[-1]


def find_table(data: bytes, name: str):
    root = parse_block(data, 0)
    return next(b for b in walk(root) if b.btype == 16 and b.name == name)


def field_children(table, name: str):
    container = next(c for c in table.children if c.btype == 18)
    f = next(x for x in container.children if x.btype == 32 and x.name == name)
    return f.children


def byte_column(data: bytes, table, field: str):
    """返回 (payload_off, bytes)：1 字节/行的列；字段不存在返回 None。"""
    try:
        children = field_children(table, field)
    except StopIteration:
        return None
    for c in children:
        if c.btype == 34:
            return c.payload_off, data[c.payload_off:c.payload_end]
    return None


def set_byte_column(data: bytearray, table, field: str, row: int, value: int) -> bool:
    try:
        children = field_children(table, field)
    except StopIteration:
        return False
    for c in children:
        if c.btype == 34:
            data[c.payload_off + row] = value & 0xFF
            return True
    return False


def procyclist_info(data: bytes):
    dp = {c["name"]: c["values"] for c in table_columns(data, "DYN_procyclist")}
    rid = int(dp["fkIDcyclist"][0])
    cyc = {c["name"]: c["values"] for c in table_columns(data, "DYN_cyclist")}
    idx = next(i for i in range(len(cyc["IDcyclist"])) if int(cyc["IDcyclist"][i]) == rid)
    return dp, cyc, idx, rid


def cmd_status(args) -> None:
    path = Path(args.save) if args.save else latest_procyclist_save()
    data = read_cdb(str(path))
    dp, cyc, idx, rid = procyclist_info(data)
    table = find_table(data, "DYN_cyclist")
    print(f"存档: {path.name}")
    print(f"车手: {cyc['gene_sz_firstname'][idx]} {cyc['gene_sz_lastname'][idx]} (id={rid}) 行号={idx}")
    print(f"生日: {cyc['gene_i_birthdate'][idx]} 队伍: {cyc['fkIDteam'][idx]}")
    print(f"能力: {fval(cyc['value_f_current_ability'][idx]):.1f} 潜力: {fval(cyc['value_f_potentiel'][idx]):.2f}")
    print(f"XP: {dp['value_i_xp'][0]} 技能点: {dp['value_i_pcomp'][0]}")
    charcols = [c for c in cyc if c.startswith("charac_i_")]
    for c in charcols:
        col = byte_column(data, table, c)
        v = col[1][idx] if col and idx < len(col[1]) else None
        lcol = byte_column(data, table, "limit_i_" + c[len("charac_i_"):])
        lv = lcol[1][idx] if lcol and idx < len(lcol[1]) else None
        print(f"  {c[9:]:20s} {v} / 上限 {lv}")
    sk = {c["name"]: c["values"] for c in table_columns(data, "DYN_procyclist_skilltree")}
    print("技能树等级原始值:", sk["value_i_level"])
    lv = sk["value_i_level"]
    if lv and len(lv) >= 3:
        levels = []
        for word in lv[:3]:
            levels += list(struct.pack("<I", int(word) & 0xFFFFFFFF))
        print("技能等级(12项):", levels)


def cmd_buff(args) -> None:
    if game_running():
        raise SystemExit("游戏正在运行，请先完全退出游戏再修改存档")
    path = Path(args.save) if args.save else latest_procyclist_save()
    data = bytearray(read_cdb(str(path)))
    dp, cyc, idx, rid = procyclist_info(data)
    table = find_table(data, "DYN_cyclist")
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = path.with_suffix(path.suffix + f".bak-pcbuff-{stamp}")
    shutil.copy2(path, backup)

    # 1) 16 项属性 -> 90，上限 -> 99
    charcols = [c for c in cyc if c.startswith("charac_i_")]
    for c in charcols:
        set_byte_column(data, table, c, idx, CAP)
        set_byte_column(data, table, "limit_i_" + c[len("charac_i_"):], idx, LIMIT_CAP)

    # 2) 潜力 -> 6.0（float）
    root = parse_block(bytes(data), 0)
    table2 = next(b for b in walk(root) if b.btype == 16 and b.name == "DYN_cyclist")
    cont = next(c for c in table2.children if c.btype == 18)
    f = next(x for x in cont.children if x.btype == 32 and x.name == "value_f_potentiel")
    blk = next(g for g in f.children if g.btype == 34)
    struct.pack_into("<I", data, blk.payload_off + idx * 4, fbits(POTENTIAL))

    # 能力值同步为 90（显示一致）
    f = next(x for x in cont.children if x.btype == 32 and x.name == "value_f_current_ability")
    blk = next(g for g in f.children if g.btype == 34)
    struct.pack_into("<I", data, blk.payload_off + idx * 4, fbits(float(CAP)))

    # 3) 技能点 & 技能等级
    root = parse_block(bytes(data), 0)
    tdp = next(b for b in walk(root) if b.btype == 16 and b.name == "DYN_procyclist")
    cont = next(c for c in tdp.children if c.btype == 18)
    for fname, value in (("value_i_pcomp", PCOMP), ("value_i_xp", int(dp["value_i_xp"][0]) + 5000)):
        f = next(x for x in cont.children if x.btype == 32 and x.name == fname)
        blk = next(g for g in f.children if g.btype == 34)
        struct.pack_into("<I", data, blk.payload_off, value)

    root = parse_block(bytes(data), 0)
    tsk = next(b for b in walk(root) if b.btype == 16 and b.name == "DYN_procyclist_skilltree")
    cont = next(c for c in tsk.children if c.btype == 18)
    f = next(x for x in cont.children if x.btype == 32 and x.name == "value_i_level")
    blk = next(g for g in f.children if g.btype == 34)
    packed = bytes([SKILL_MAX] * 12)
    words = [struct.unpack("<I", packed[i:i+4])[0] for i in range(0, 12, 4)]
    for i, w in enumerate(words):
        struct.pack_into("<I", data, blk.payload_off + i * 4, w)

    write_cdb(str(path), bytes(data))
    print(f"已强化个人车手: {cyc['gene_sz_firstname'][idx]} {cyc['gene_sz_lastname'][idx]}")
    print(f"  属性全部 {CAP}，上限 {LIMIT_CAP}")
    print(f"  潜力 {POTENTIAL}")
    print(f"  技能点 {PCOMP}，12 项技能等级 {SKILL_MAX}，XP +5000")
    print(f"  备份: {backup.name}")
    print("进游戏后打开技能树页面确认；如显示异常请告知，可用备份还原。")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["status", "buff"])
    ap.add_argument("--save")
    args = ap.parse_args()
    cmd_status(args) if args.action == "status" else cmd_buff(args)


if __name__ == "__main__":
    main()
