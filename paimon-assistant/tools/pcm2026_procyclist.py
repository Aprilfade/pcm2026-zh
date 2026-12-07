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
import json
import shutil
import struct
import sys
from datetime import datetime
from pathlib import Path

from pcm26_paths import (cloud_dir as _pcm_cloud_dir,
                         latest_career as _pcm_latest_career,
                         appdata_game as _pcm_appdata_game)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from cdb import read_cdb, write_cdb, parse_block, walk      # noqa: E402
from extract import table_columns                            # noqa: E402

SAVE_DIR = _pcm_cloud_dir()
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
    """静默检测游戏进程（Toolhelp 快照，不弹命令行窗口）。"""
    import ctypes
    import ctypes.wintypes as wt
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    TH32CS_SNAPPROCESS = 0x00000002

    class PE32(ctypes.Structure):
        _fields_ = [("dwSize", wt.DWORD), ("cntUsage", wt.DWORD), ("th32ProcessID", wt.DWORD),
                    ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", wt.DWORD),
                    ("cntThreads", wt.DWORD), ("th32ParentProcessID", wt.DWORD),
                    ("pcPriClassBase", wt.LONG), ("dwFlags", wt.DWORD),
                    ("szExeFile", wt.WCHAR * 260)]

    k32.CreateToolhelp32Snapshot.restype = wt.HANDLE
    k32.CreateToolhelp32Snapshot.argtypes = [wt.DWORD, wt.DWORD]
    k32.Process32FirstW.argtypes = [wt.HANDLE, ctypes.POINTER(PE32)]
    k32.Process32NextW.argtypes = [wt.HANDLE, ctypes.POINTER(PE32)]
    snap = k32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if not snap:
        return False
    pe = PE32()
    pe.dwSize = ctypes.sizeof(PE32)
    try:
        ok = k32.Process32FirstW(snap, ctypes.byref(pe))
        while ok:
            if (pe.szExeFile or "").lower() == "pcm-win64-shipping.exe":
                return True
            ok = k32.Process32NextW(snap, ctypes.byref(pe))
        return False
    finally:
        k32.CloseHandle(snap)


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


STATE = ROOT / "build" / "procyclist_manager_state.json"
DEFAULTS = {"growth": False, "cap": CAP, "rejuv_age": 30, "rejuv_to": 26, "last_date": 0}


def load_state() -> dict:
    if STATE.exists():
        try:
            st = json.loads(STATE.read_text(encoding="utf-8"))
            return {**DEFAULTS, **st}
        except Exception:
            pass
    return dict(DEFAULTS)


def save_state(st: dict) -> None:
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")


def career_date(data: bytes) -> int:
    cfg = {c["name"]: c["values"] for c in table_columns(data, "GAM_config") if c["name"] != "CONSTANT"}
    return int(cfg["gene_i_date"][0])


def month_index(v: int) -> int:
    return (v // 10000) * 12 + (v // 100 % 100 - 1)


def decode_date(v: int) -> str:
    return f"{v // 10000:04d}-{v // 100 % 100:02d}-{v % 100:02d}"


def cmd_config(args) -> None:
    st = load_state()
    if args.growth is not None:
        st["growth"] = args.growth == "on"
    if args.cap is not None:
        st["cap"] = max(50, min(99, args.cap))
    if args.rejuv_age is not None:
        st["rejuv_age"] = args.rejuv_age
    if args.rejuv_to is not None:
        st["rejuv_to"] = args.rejuv_to
    save_state(st)
    print("配置已更新:")
    print(f"  每月自动成长: {'开启' if st['growth'] else '关闭'}")
    print(f"  成长上限: {st['cap']}")
    print(f"  返老还童: {st['rejuv_age']} 岁 → {st['rejuv_to']} 岁")
    print(f"  状态文件: {STATE}")


def cmd_auto(args) -> None:
    if game_running() and not getattr(args, "force", False):
        raise SystemExit("游戏正在运行。请先退回到主菜单（或在主菜单界面重开启动器），急用可加 --force；否则请退出游戏再结算")
    path = Path(args.save) if args.save else latest_procyclist_save()
    data = bytearray(read_cdb(str(path)))
    st = load_state()
    date = career_date(data)
    year = date // 10000
    dp, cyc, idx, rid = procyclist_info(data)
    table = find_table(data, "DYN_cyclist")
    name = f"{cyc['gene_sz_firstname'][idx]} {cyc['gene_sz_lastname'][idx]}"
    birth = int(cyc["gene_i_birthdate"][idx])
    age = year - birth // 10000
    prev = st.get("last_date") or 0
    months = max(0, month_index(date) - month_index(int(prev))) if prev else 0

    print(f"存档: {path.name} | 车手: {name} | 日期: {decode_date(date)} | 年龄: {age}")
    print(f"上次结算: {decode_date(int(prev)) if prev else '无'} | 间隔月份: {months}")
    if not prev:
        st["last_date"] = date
        save_state(st)
        print("已初始化结算日期（首次只记录日期，下次起生效）")
        return

    changed = False
    backup = None
    if months > 0:
        backup = path.with_suffix(path.suffix + f".bak-pcauto-{datetime.now():%Y%m%d-%H%M%S}")
        shutil.copy2(path, backup)

    # 成长
    if st["growth"] and months > 0:
        charcols = [c for c in cyc if c.startswith("charac_i_")]
        for c in charcols:
            col = byte_column(data, table, c)
            if not col:
                continue
            v = col[1][idx]
            set_byte_column(data, table, c, idx, min(int(st["cap"]), v + months))
        print(f"自动成长: {len([c for c in cyc if c.startswith('charac_i_')])} 项属性 +{months}（上限 {st['cap']}）")
        changed = True
    elif months > 0:
        print("自动成长: 已关闭（仅做防衰退检查）")

    # 防衰退/防退役：年龄达到阈值自动回到巅峰年龄
    if age >= int(st["rejuv_age"]):
        new_birth = (year - int(st["rejuv_to"])) * 10000 + (birth % 10000)
    # 重新解析以写生日（值列是 u32 数组）
    root = parse_block(bytes(data), 0)
    t2 = next(b for b in walk(root) if b.btype == 16 and b.name == "DYN_cyclist")
    cont = next(c for c in t2.children if c.btype == 18)
    if age >= int(st["rejuv_age"]):
        fb = next(x for x in cont.children if x.btype == 32 and x.name == "gene_i_birthdate")
        blk = next(g for g in fb.children if g.btype == 34)
        struct.pack_into("<I", data, blk.payload_off + idx * 4, (year - int(st["rejuv_to"])) * 10000 + (birth % 10000))
        print(f"返老还童: {age} 岁 → {st['rejuv_to']} 岁（防属性衰退/退役）")
        changed = True

    if changed:
        write_cdb(str(path), bytes(data))
    st["last_date"] = date
    save_state(st)
    if backup and changed:
        print(f"已备份: {backup.name}")
    if not changed:
        print("无需改动")



def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["status", "buff", "auto", "config"])
    ap.add_argument("--save")
    ap.add_argument("--growth", choices=["on", "off"])
    ap.add_argument("--cap", type=int)
    ap.add_argument("--rejuv-age", type=int, dest="rejuv_age")
    ap.add_argument("--rejuv-to", type=int, dest="rejuv_to")
    ap.add_argument("--force", action="store_true", help="游戏运行中（主菜单）也强制写入")
    args = ap.parse_args()
    if args.action == "status":
        cmd_status(args)
    elif args.action == "buff":
        cmd_buff(args)
    elif args.action == "config":
        cmd_config(args)
    else:
        cmd_auto(args)


if __name__ == "__main__":
    main()
