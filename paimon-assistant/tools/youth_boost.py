#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PCM26 青训加速：按月给用户 U23（青训）车队车手增加属性。

规则：
- 每过 1 个月（按生涯日期），每项属性 +1
- 属性上限 90（到 90 停止）
- 只作用于用户 U23 车队（DYN_u23_link 里主队对应的 fkIDu23team）的现役车手

用法：
  python tools/youth_boost.py status   # 查看当前状态/下次可加成时间
  python tools/youth_boost.py apply    # 结算（游戏必须关闭）
  python tools/youth_boost.py apply --save <某个存档.cdb>  # 指定存档（测试用）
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

from cdb import read_cdb, write_cdb          # noqa: E402
from extract import table_columns            # noqa: E402
from rewrite_riders import set_int, fbits    # noqa: E402

SAVE_DIR = _pcm_cloud_dir()
STATE = ROOT / "build" / "youth_boost_state.json"
CAP = 90


def decode_date(v: int) -> str:
    return f"{v // 10000:04d}-{v // 100 % 100:02d}-{v % 100:02d}"


def month_index(v: int) -> int:
    return (v // 10000) * 12 + (v // 100 % 100 - 1)


def latest_save() -> Path:
    saves = sorted(SAVE_DIR.glob("Career_*.cdb"), key=lambda p: p.stat().st_mtime)
    if not saves:
        raise SystemExit(f"找不到存档: {SAVE_DIR}")
    return saves[-1]


def load_state() -> dict:
    if STATE.exists():
        try:
            return json.loads(STATE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}


def save_state(st: dict) -> None:
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")


def f(v: int) -> float:
    return struct.unpack("<f", struct.pack("<I", int(v) & 0xFFFFFFFF))[0]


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


def youth_team_and_riders(data: bytes):
    """返回 (u23车队ID, [车手行索引])。"""
    usr = {c["name"]: c["values"] for c in table_columns(data, "GAM_user")}
    main_team = int(usr["fkIDteam_duplicate"][0])
    links = {c["name"]: c["values"] for c in table_columns(data, "DYN_u23_link")}
    u23_team = None
    for i in range(len(links["IDu23_link"])):
        if int(links["fkIDmain_team"][i]) == main_team:
            u23_team = int(links["fkIDu23team"][i])
            break
    if u23_team is None:
        raise SystemExit("你的车队没有 U23 车队（DYN_u23_link 无记录）")
    cyc = {c["name"]: c["values"] for c in table_columns(data, "DYN_cyclist")}
    rows = [i for i in range(len(cyc["IDcyclist"])) if int(cyc["fkIDteam"][i]) == u23_team]
    return main_team, u23_team, rows, cyc


def cmd_status(args) -> None:
    path = Path(args.save) if args.save else latest_save()
    data = read_cdb(str(path))
    cfg = {c["name"]: c["values"] for c in table_columns(data, "GAM_config")}
    cfg = {k: v for k, v in cfg.items() if k != "CONSTANT"}
    cfg = {c["name"]: c["values"] for c in table_columns(data, "GAM_config")}
    date = int(cfg["gene_i_date"][0])
    main_team, u23_team, rows, cyc = youth_team_and_riders(data)
    st = load_state()
    last = st.get("last_date")
    print(f"存档: {path.name}")
    print(f"生涯日期: {decode_date(date)}")
    print(f"主队 ID: {main_team} | U23 车队 ID: {u23_team} | 青训车手: {len(rows)} 人")
    if last:
        months = month_index(date) - month_index(int(last))
        print(f"上次结算: {decode_date(int(last))} | 可结算月份: {max(0, months)} (每项 +{max(0, months)})")
    else:
        print("尚未初始化（首次 apply 只记录日期，不加属性）")
    print("青训名单:")
    for i in rows:
        name = f"{cyc['gene_sz_firstname'][i]} {cyc['gene_sz_lastname'][i]}"
        vals = [int(cyc[c][i]) for c in cyc if c.startswith("charac_i_")]
        print(f"  {name}: 平路 {vals[0]} / 高山 {vals[1]} / 均速 {vals[2]} / 上限 {max(vals)}")


def cmd_apply(args) -> None:
    if game_running():
        raise SystemExit("游戏正在运行，请先退出游戏再结算（游戏运行时写存档会被覆盖）")
    path = Path(args.save) if args.save else latest_save()
    data = bytearray(read_cdb(str(path)))
    cfg = {c["name"]: c["values"] for c in table_columns(data, "GAM_config")}
    date = int(cfg["gene_i_date"][0])
    main_team, u23_team, rows, cyc = youth_team_and_riders(data)
    charcols = [c for c in cyc if c.startswith("charac_i_")]
    st = load_state()
    prev_date = st.get("last_date")
    if prev_date is None or month_index(date) <= month_index(int(prev_date)):
        backup = path.with_suffix(path.suffix + f".bak-youthinit")
        if not backup.exists():
            shutil.copy2(path, backup)
        st = {"save": path.name, "last_date": date, "riders": {}}
        save_state(st)
        print(f"首次初始化：记录日期 {decode_date(date)}，下次结算起每月每项 +1（上限 {CAP}）")
        return

    months = month_index(date) - month_index(int(prev_date))
    if months <= 0:
        print(f"本月已结算（上次 {decode_date(int(prev_date))}），无需再结算")
        return

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = path.with_suffix(path.suffix + f".bak-youth-{stamp}")
    shutil.copy2(path, backup)

    gained = {}
    for i in rows:
        rid = int(cyc["IDcyclist"][i])
        before = [int(cyc[c][i]) for c in charcols]
        after = []
        for c in charcols:
            old = int(cyc[c][i])
            new = min(CAP, old + months)
            set_int(data, "DYN_cyclist", c, i, new)
            after.append(new)
        # 能力值改为平均属性（不超过 90）
        ability = min(CAP, round(sum(after) / len(after)))
        set_int(data, "DYN_cyclist", "value_f_current_ability", i, fbits(float(ability)))
        gained[rid] = {
            "name": f"{cyc['gene_sz_firstname'][i]} {cyc['gene_sz_lastname'][i]}",
            "points": months,
            "before": before,
            "after": after,
        }

    write_cdb(str(path), bytes(data))
    st["last_date"] = date
    st["riders"] = st.get("riders", {}) | {str(k): v for k, v in gained.items()}
    st["history"] = st.get("history", [])[-19:] + [
        {"date": decode_date(date), "months": months, "save": path.name}
    ]
    save_state(st)

    print(f"结算完成：{decode_date(int(prev_date))} → {decode_date(date)}，共 {months} 个月")
    print(f"每项属性 +{months}（上限 {CAP}），青训车手 {len(rows)} 人")
    for rid, g in gained.items():
        print(f"  {g['name']}: 平路 {g['before'][0]} → {g['after'][0]}")
    print(f"已备份存档: {backup.name}")
    print("如游戏开着请确保已退出后再进游戏查看。")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["status", "apply"])
    ap.add_argument("--save", help="指定存档路径（默认取最新 Career_*.cdb）")
    args = ap.parse_args()
    if args.action == "status":
        cmd_status(args)
    else:
        cmd_apply(args)


if __name__ == "__main__":
    main()
