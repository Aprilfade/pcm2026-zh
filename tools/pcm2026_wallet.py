#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PCM26 个人模式「个人钱包」：比赛收入 + 自我投资消费

游戏内个人模式没有消费系统，本工具通过存档实现：
- 每次结算（按生涯月份）发放收入：合同月薪 + 比赛补贴
- 消费：
    restore  状态恢复（疲劳清零、体能/锐度拉满） 2 万
    age      年轻 1 岁（年龄 -1）                   100 万
    agent    经纪人（声望拉满 + 当前合同薪资 +50%，吸引更强车队） 30 万

用法：
  python tools/pcm2026_wallet.py status
  python tools/pcm2026_wallet.py income              # 结算收入（需游戏关闭）
  python tools/pcm2026_wallet.py buy restore|age|agent
  python tools/pcm2026_wallet.py add 500000          # 手动加钱（调试）
"""
from __future__ import annotations

import json
import shutil
import struct
import sys
from datetime import datetime
from pathlib import Path

from pcm26_log import install_error_log

install_error_log("wallet")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from cdb import read_cdb, write_cdb, parse_block, walk      # noqa: E402
from extract import table_columns                            # noqa: E402
from rewrite_riders import set_int                            # noqa: E402
import pcm2026_procyclist as P                               # noqa: E402

STATE = ROOT / "build" / "procyclist_wallet.json"
INITIAL = 1_000_000
MONTH_BONUS = 20_000          # 每月比赛补贴（叠加合同月薪）
PRICES = {"restore": 20_000, "age": 1_000_000, "agent": 300_000}


def fbits(x: float) -> int:
    return struct.unpack("<I", struct.pack("<f", x))[0]


def load() -> dict:
    if STATE.exists():
        try:
            return json.loads(STATE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"balance": INITIAL, "last_date": 0, "log": [], "initialized": False}


def save(st: dict) -> None:
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")


def add_log(st: dict, text: str) -> None:
    st.setdefault("log", []).append({"time": datetime.now().strftime("%Y-%m-%d %H:%M"), "text": text})
    st["log"] = st["log"][-50:]


def income_save(st: dict) -> None:
    """发放按月收入。"""
    data = bytearray(read_cdb(str(P.latest_procyclist_save())))
    date = P.career_date(data)
    months = 1 if not st.get("initialized") else max(0, P.month_index(date) - P.month_index(int(st.get("last_date") or date)))
    st["initialized"] = True
    st["last_date"] = date
    if months <= 0:
        return
    dp, cyc, idx, rid = P.procyclist_info(data)
    # 合同月薪
    con = {c["name"]: c["values"] for c in table_columns(data, "DYN_contract_cyclist")}
    cid = int(cyc["fkIDcontract"][idx])
    wage = 0
    for i in range(len(con["IDcontract_cyclist"])):
        if int(con["IDcontract_cyclist"][i]) == cid:
            wage = int(con["finan_i_period_wage"][i])
            break
    monthly = wage // 12 + MONTH_BONUS
    gained = monthly * months
    st["balance"] += gained
    add_log(st, f"结算 {months} 个月收入 +{gained:,}（月薪 {wage//12:,} + 补贴 {MONTH_BONUS:,}）")


def cmd_status(args) -> None:
    st = load()
    print(f"个人钱包余额: {st['balance']:,} 元")
    print(f"最近收入结算日期: {st.get('last_date') or '未初始化'}")
    print("\n消费选项:")
    for k, v in PRICES.items():
        print(f"  {k:8s} {v:>10,} 元  ({ {'restore':'状态恢复','age':'年轻1岁','agent':'经纪人'}[k] })")
    print("\n最近记录:")
    for item in st.get("log", [])[-8:]:
        print(f"  {item['time']}  {item['text']}")


def cmd_income(args) -> None:
    if P.game_running():
        raise SystemExit("游戏正在运行，请先退出（收入结算需要写存档日期）")
    st = load()
    income_save(st)
    save(st)
    print(f"当前余额: {st['balance']:,} 元（结算日期 {st.get('last_date')}）")


def get_save_data() -> tuple[Path, bytearray]:
    path = P.latest_procyclist_save()
    data = bytearray(read_cdb(str(path)))
    return path, data


def cmd_buy(args) -> None:
    if P.game_running() and not getattr(args, "force", False):
        raise SystemExit("游戏正在运行。请先退回到主菜单（不要停在已载入的存档里），"
                         "或等退出游戏后再购买；急用可加 --force 强制写入（可能被游戏覆盖）")
    item = args.item
    if item not in PRICES:
        raise SystemExit(f"未知商品: {item}")
    st = load()
    price = PRICES[item]
    if st["balance"] < price:
        raise SystemExit(f"余额不足：需要 {price:,}，当前 {st['balance']:,}")

    path, data = get_save_data()
    dp, cyc, idx, rid = P.procyclist_info(data)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = path.with_suffix(path.suffix + f".bak-wallet-{stamp}")
    shutil.copy2(path, backup)

    if item == "restore":
        fit = {c["name"]: c["values"] for c in table_columns(data, "DYN_cyclist_fitness")}
        fi = next((i for i in range(len(fit["IDcyclist"])) if int(fit["IDcyclist"][i]) == rid), None)
        if fi is None:
            raise SystemExit("找不到 fitness 行")
        for col, val in (("value_f_FIT", 100.0), ("value_f_prepa", 100.0), ("value_f_freshness", 100.0),
                         ("value_f_fat_phy", 0.0), ("peak_value", 100.0)):
            if col in fit and fi < len(fit[col]):
                set_int(data, "DYN_cyclist_fitness", col, fi, fbits(val))
        msg = "状态恢复：疲劳清零、体能/锐度/备战 100"

    elif item == "age":
        year = P.career_date(data) // 10000
        birth = int(cyc["gene_i_birthdate"][idx])
        new_birth = (birth // 10000 + 1) * 10000 + (birth % 10000)
        set_int(data, "DYN_cyclist", "gene_i_birthdate", idx, new_birth)
        msg = f"年轻 1 岁：{year - birth//10000} 岁 → {year - new_birth//10000} 岁"

    else:  # agent
        if "gene_f_popularity" in cyc:
            pop = [struct.unpack("<f", struct.pack("<I", int(v) & 0xFFFFFFFF))[0] for v in cyc["gene_f_popularity"]]
            pop_max = max([p for p in pop if 0 <= p <= 100] or [100])
            set_int(data, "DYN_cyclist", "gene_f_popularity", idx, fbits(max(pop_max, 100.0)))
        con = {c["name"]: c["values"] for c in table_columns(data, "DYN_contract_cyclist")}
        cid = int(cyc["fkIDcontract"][idx])
        ci = next((i for i in range(len(con["IDcontract_cyclist"])) if int(con["IDcontract_cyclist"][i]) == cid), None)
        if ci is not None:
            wage = int(con["finan_i_period_wage"][ci])
            set_int(data, "DYN_contract_cyclist", "finan_i_period_wage", ci, int(wage * 1.5))
            msg = f"经纪人：声望拉满 + 当前合同薪资 {wage:,} → {int(wage*1.5):,}（下赛季报价提升）"
        else:
            msg = "经纪人：声望拉满"

    write_cdb(str(path), bytes(data))
    st["balance"] -= price
    add_log(st, msg)
    save(st)
    print(f"[购买] {msg}")
    print(f"花费 {price:,} 元，余额 {st['balance']:,} 元")
    print(f"备份: {backup.name}")


def cmd_add(args) -> None:
    st = load()
    st["balance"] += int(args.amount)
    add_log(st, f"手动增加 {int(args.amount):,}")
    save(st)
    print(f"余额: {st['balance']:,}")


def main() -> None:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["status", "income", "buy", "add"])
    ap.add_argument("item", nargs="?")
    ap.add_argument("amount", nargs="?", type=float)
    ap.add_argument("--force", action="store_true", help="游戏运行中时强制写入（请先回到主菜单）")
    args = ap.parse_args()
    if args.action == "status":
        cmd_status(args)
    elif args.action == "income":
        cmd_income(args)
    elif args.action == "buy":
        if not args.item:
            raise SystemExit("用法: buy restore|age|agent")
        cmd_buy(args)
    else:
        if args.amount is None:
            raise SystemExit("用法: add <金额>")
        cmd_add(args)


if __name__ == "__main__":
    main()
