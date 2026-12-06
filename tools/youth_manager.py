#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PCM26 青训管理器：成长曲线 / 自动续约 / 自动提拔 / 青训目标奖励

在 youth_boost 的基础上扩展：
- 每月青训队员每项属性 +1（上限 90），只作用于用户 U23 车队
- 自动续约：合同剩余 <=1 年时自动延长到 career_year+5（防止被挖走）
- 自动提拔：属性达到阈值且年龄达标时调入主队（防止青年合同到期流失）
- 青训目标：青训车手单项属性达到 72/78/84/90 时奖励车队预算（每档每人仅一次）
- 成长记录：每次结算记录属性最大值，形成成长曲线

用法：
  python tools/youth_manager.py status
  python tools/youth_manager.py apply
  python tools/youth_manager.py apply --save <存档.cdb>   # 测试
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
STATE = ROOT / "build" / "youth_manager_state.json"
CAP = 90
RENEW_YEARS = 5
PROMOTE_CAP = 90          # 达到该属性则考虑提拔
PROMOTE_AGE = 19
REJUV_AGE = 33            # 达到该年龄自动返老还童
REJUV_TO = 27             # 返老还童后的年龄
# 目标奖励：属性阈值 -> 奖金（每人每档一次）
GOALS = [(72, 250_000), (78, 500_000), (84, 1_000_000), (90, 2_000_000)]


def month_index(v: int) -> int:
    return (v // 10000) * 12 + (v // 100 % 100 - 1)


def decode_date(v: int) -> str:
    return f"{v // 10000:04d}-{v // 100 % 100:02d}-{v % 100:02d}"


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


def load_tables(data: bytes):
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
    con = {c["name"]: c["values"] for c in table_columns(data, "DYN_contract_cyclist")}
    cfg = {c["name"]: c["values"] for c in table_columns(data, "GAM_config")}
    team = {c["name"]: c["values"] for c in table_columns(data, "DYN_team")}
    return main_team, u23_team, cyc, con, cfg, team


def rider_rows(cyc, u23_team):
    return [i for i in range(len(cyc["IDcyclist"])) if int(cyc["fkIDteam"][i]) == u23_team]


def contract_of(con, cyc, i):
    cid = int(cyc["fkIDcontract"][i])
    for ci in range(len(con["IDcontract_cyclist"])):
        if int(con["IDcontract_cyclist"][ci]) == cid:
            return ci
    return None


def age_of(birth: int, year: int) -> int:
    return year - birth // 10000


def cmd_status(args) -> None:
    path = Path(args.save) if args.save else latest_save()
    data = read_cdb(str(path))
    main_team, u23_team, cyc, con, cfg, team = load_tables(data)
    date = int(cfg["gene_i_date"][0])
    year = date // 10000
    rows = rider_rows(cyc, u23_team)
    st = load_state()
    last = st.get("last_date")
    print(f"存档: {path.name} | 生涯日期: {decode_date(date)}")
    print(f"主队 {main_team} / U23 车队 {u23_team} | 青训车手: {len(rows)} 人")
    if last:
        months = month_index(date) - month_index(int(last))
        print(f"上次结算: {decode_date(int(last))} | 待结算月份: {max(0, months)}")
    else:
        print("尚未初始化（首次 apply 只记录日期）")
    print(f"{'姓名':22s} {'年龄':>3s} {'最高属性':>6s} {'合同到期':>8s} {'成长记录'}")
    hist = st.get("history", {})
    for i in rows:
        name = f"{cyc['gene_sz_firstname'][i]} {cyc['gene_sz_lastname'][i]}"
        vals = [int(cyc[c][i]) for c in cyc if c.startswith("charac_i_")]
        mx = max(vals)
        ci = contract_of(con, cyc, i)
        end = int(con["iYearEnd"][ci]) if ci is not None else "?"
        h = hist.get(str(int(cyc["IDcyclist"][i])), [])
        curve = " → ".join(str(x.get("max", "?")) for x in h[-6:]) if h else "-"
        age = age_of(int(cyc["gene_i_birthdate"][i]), year)
        flag = "  ⚠即将返老还童" if age >= REJUV_AGE - 1 else ""
        print(f"{name:22s} {age:>3d} {mx:>6d} {str(end):>8s} {curve}{flag}")


def cmd_apply(args) -> None:
    if game_running() and not getattr(args, "force", False):
        raise SystemExit("游戏正在运行。请先退回到主菜单（或在主菜单界面重开启动器），急用可加 --force；否则请退出游戏再结算")
    path = Path(args.save) if args.save else latest_save()
    data = bytearray(read_cdb(str(path)))
    main_team, u23_team, cyc, con, cfg, team = load_tables(data)
    date = int(cfg["gene_i_date"][0])
    year = date // 10000
    charcols = [c for c in cyc if c.startswith("charac_i_")]
    rows = rider_rows(cyc, u23_team)
    st = load_state()
    prev = st.get("last_date")
    if prev is None or month_index(date) <= month_index(int(prev)):
        st = {"save": path.name, "last_date": date, "riders": {},
              "goals": st.get("goals", {}), "history": st.get("history", {})}
        save_state(st)
        print(f"初始化：记录日期 {decode_date(date)}，下次起每月 +1（上限 {CAP}）")
        return

    months = month_index(date) - month_index(int(prev))
    if months <= 0:
        print("本月已结算，无需操作")
        return

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = path.with_suffix(path.suffix + f".bak-youth-{stamp}")
    shutil.copy2(path, backup)

    hist = st.get("history", {})
    riders_log = st.get("riders", {})
    goals = st.get("goals", {})
    rewards = 0
    renewed = []
    promoted = []

    # 队伍预算行
    team_idx = {int(team["IDteam"][i]): i for i in range(len(team["IDteam"]))}
    budget_idx = team_idx.get(main_team)

    for i in rows:
        rid = int(cyc["IDcyclist"][i])
        before = [int(cyc[c][i]) for c in charcols]
        after = []
        for c in charcols:
            old = int(cyc[c][i])
            new = min(CAP, old + months)
            set_int(data, "DYN_cyclist", c, i, new)
            after.append(new)
        ability = min(CAP, round(sum(after) / len(after)))
        set_int(data, "DYN_cyclist", "value_f_current_ability", i, fbits(float(ability)))
        name = f"{cyc['gene_sz_firstname'][i]} {cyc['gene_sz_lastname'][i]}"

        # 成长记录
        h = hist.get(str(rid), [])
        h.append({"date": decode_date(date), "max": max(after), "plain": after[0]})
        hist[str(rid)] = h[-60:]
        riders_log[str(rid)] = {"name": name, "points": months, "before": before, "after": after}

        # 自动续约
        ci = contract_of(con, cyc, i)
        if ci is not None:
            end = int(con["iYearEnd"][ci])
            if end <= year + 1:
                set_int(data, "DYN_contract_cyclist", "iYearEnd", ci, year + RENEW_YEARS)
                renewed.append((name, end, year + RENEW_YEARS))

        # 青训目标奖励（每档每人一次）
        mx = max(after)
        for threshold, amount in GOALS:
            key = f"{rid}:{threshold}"
            if mx >= threshold and key not in goals:
                goals[key] = {"date": decode_date(date), "rider": name, "threshold": threshold, "amount": amount}
                rewards += amount

        # 自动提拔（属性封顶且年龄达标 -> 调入主队）
        age = age_of(int(cyc["gene_i_birthdate"][i]), year)
        if mx >= PROMOTE_CAP and age >= PROMOTE_AGE:
            set_int(data, "DYN_cyclist", "fkIDteam", i, main_team)
            if ci is not None:
                set_int(data, "DYN_contract_cyclist", "fkIDteam", ci, main_team)
            promoted.append((name, mx, age))

    # 自动返老还童：主队 + U23 队里年龄达到阈值的车手，改回 REJUV_TO 岁
    rejuv = []
    for i in range(len(cyc["IDcyclist"])):
        team_id = int(cyc["fkIDteam"][i])
        if team_id not in (main_team, u23_team):
            continue
        birth = int(cyc["gene_i_birthdate"][i])
        age = age_of(birth, year)
        if age >= REJUV_AGE:
            new_birth = (year - REJUV_TO) * 10000 + (birth % 10000)
            set_int(data, "DYN_cyclist", "gene_i_birthdate", i, new_birth)
            rejuv.append((f"{cyc['gene_sz_firstname'][i]} {cyc['gene_sz_lastname'][i]}", age, REJUV_TO))

    if rewards and budget_idx is not None:
        old_budget = int(team["value_i_budget"][budget_idx])
        set_int(data, "DYN_team", "value_i_budget", budget_idx, old_budget + rewards)

    write_cdb(str(path), bytes(data))
    st.update({"last_date": date, "riders": riders_log, "goals": goals, "history": hist,
               "history_log": (st.get("history_log", [])[-19:] + [
                   {"date": decode_date(date), "months": months, "rewards": rewards}])})
    save_state(st)

    print(f"结算：{decode_date(int(prev))} → {decode_date(date)}（{months} 个月）")
    print(f"青训车手 {len(rows)} 人：每项 +{months}（上限 {CAP}）")
    for rid, g in riders_log.items():
        print(f"  {g['name']}: 平路 {g['before'][0]} → {g['after'][0]} | 最高 {max(g['after'])}")
    if renewed:
        print("自动续约（防挖角）：")
        for name, old, new in renewed:
            print(f"  {name}: 合同 {old} → {new}")
    if promoted:
        print("自动提拔到主队：")
        for name, mx, age in promoted:
            print(f"  {name}: 最高属性 {mx}，{age} 岁 → 主队")
    if rejuv:
        print("自动返老还童（防退役）：")
        for name, old_age, new_age in rejuv:
            print(f"  {name}: {old_age} 岁 → {new_age} 岁")
    if rewards:
        print(f"青训目标奖励：+{rewards:,} 预算已加入车队")
    print(f"已备份存档: {backup.name}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["status", "apply"])
    ap.add_argument("--save")
    ap.add_argument("--force", action="store_true", help="游戏运行中（主菜单）也强制写入")
    args = ap.parse_args()
    cmd_status(args) if args.action == "status" else cmd_apply(args)


if __name__ == "__main__":
    main()
