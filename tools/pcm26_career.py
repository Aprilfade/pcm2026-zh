#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""经纪人/市场 + 装备商店（个人模式生涯层）。

钱：build/procyclist_wallet.json 的 balance
经纪人：按人气/车队关系给赞助合同、安排表演赛
装备：奖金买轮组/车架/头盔，永久生效，小幅度加成
"""
from __future__ import annotations

import json
import time
from pathlib import Path

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
WALLET = ROOT / "build" / "procyclist_wallet.json"
AGENT = ROOT / "build" / "agent_state.json"
EQUIP = ROOT / "build" / "equipment.json"

# 装备：价格 + 加成（energy_max_pct / regen_pct / energy_pct）
ITEMS = [
    {"id": "wheels_aero", "name": "空气动力学轮组", "price": 180000,
     "bonus": {"energy_max_pct": 1.5}, "desc": "平路/冲刺省力，体力上限 +1.5%"},
    {"id": "wheels_light", "name": "轻量爬坡轮组", "price": 200000,
     "bonus": {"regen_pct": 2.0}, "desc": "爬坡恢复更快，恢复 +2%"},
    {"id": "frame_aero", "name": "气动车架", "price": 260000,
     "bonus": {"energy_max_pct": 2.0}, "desc": "高速巡航省力，体力上限 +2%"},
    {"id": "frame_light", "name": "轻量车架", "price": 280000,
     "bonus": {"regen_pct": 2.5}, "desc": "爬坡更轻，恢复 +2.5%"},
    {"id": "helmet_aero", "name": "计时头盔", "price": 90000,
     "bonus": {"energy_max_pct": 1.0}, "desc": "计时赛省力，体力上限 +1%"},
    {"id": "helmet_vent", "name": "通风头盔", "price": 80000,
     "bonus": {"energy_pct": 1.0}, "desc": "热天更舒服，开场体力 +1%"},
    {"id": "wheels_pro", "name": "旗舰气动轮组", "price": 2000000,
     "bonus": {"energy_max_pct": 3.0}, "desc": "职业车队同款，体力上限 +3%"},
    {"id": "frame_pro", "name": "旗舰轻量车架", "price": 3000000,
     "bonus": {"regen_pct": 4.0}, "desc": "顶级爬坡车架，恢复 +4%"},
    {"id": "tt_pro", "name": "定制计时车", "price": 2500000,
     "bonus": {"energy_pct": 2.0}, "desc": "平路/计时赛专用，开场体力 +2%"},
]


def _read(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _write(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def wallet() -> dict:
    d = _read(WALLET, {})
    d.setdefault("balance", 0)
    d.setdefault("last_date", 0)
    d.setdefault("log", [])
    return d


def wallet_add(amount: int, reason: str) -> dict:
    d = wallet()
    d["balance"] = int(d.get("balance", 0)) + int(amount)
    d.setdefault("log", []).append({
        "time": time.strftime("%Y-%m-%d %H:%M"), "amount": int(amount), "reason": reason,
    })
    d["log"] = d["log"][-200:]
    _write(WALLET, d)
    return d


def agent() -> dict:
    d = _read(AGENT, {})
    d.setdefault("sponsors", [])
    d.setdefault("exhibitions", [])
    return d


def sponsor_offers(popularity: int, team_relation: int) -> list:
    try:
        import pcm26_media
        mult = pcm26_media.multiplier()
    except Exception:
        mult = 1.0
    base = int((60000 + max(0, popularity) * 15000 + max(0, team_relation) * 10000) * mult)
    return [
        {"name": "能量饮料品牌", "amount": base, "req": "本赛季 3 场前十"},
        {"name": "自行车配件商", "amount": int(base * 0.7), "req": "本赛季 1 场领奖台"},
        {"name": "本地经销商", "amount": int(base * 0.4), "req": "完赛 10 场"},
    ]


def accept_sponsor(offer: dict) -> dict:
    d = agent()
    d["sponsors"].append({"time": time.strftime("%Y-%m-%d %H:%M"),
                          "name": offer["name"], "amount": offer["amount"]})
    _write(AGENT, d)
    wallet_add(int(offer["amount"]), "赞助：" + offer["name"])
    return agent()


def exhibition(popularity: int) -> dict:
    """安排一场表演赛：立刻拿钱 + 人气，下一场体力略降。"""
    d = agent()
    try:
        import pcm26_media
        mult = pcm26_media.multiplier()
    except Exception:
        mult = 1.0
    amount = int((40000 + max(0, popularity) * 8000) * mult)
    d["exhibitions"].append({"time": time.strftime("%Y-%m-%d %H:%M"), "amount": amount})
    _write(AGENT, d)
    wallet_add(amount, "表演赛出场费")
    return {"amount": amount}


def equipment() -> dict:
    d = _read(EQUIP, {})
    d.setdefault("owned", [])
    return d


def buy(item_id: str) -> dict:
    item = next((i for i in ITEMS if i["id"] == item_id), None)
    if not item:
        return {"ok": False, "msg": "没有这件装备"}
    eq = equipment()
    if item_id in eq["owned"]:
        return {"ok": False, "msg": "已经拥有"}
    w = wallet()
    if int(w.get("balance", 0)) < item["price"]:
        return {"ok": False, "msg": "钱不够"}
    wallet_add(-item["price"], "购买：" + item["name"])
    eq["owned"].append(item_id)
    _write(EQUIP, eq)
    return {"ok": True, "msg": f"已购买 {item['name']}"}


FINANCE = ROOT / "build" / "career_finance.json"


def finance() -> dict:
    d = _read(FINANCE, {})
    d.setdefault("coach", False)
    d.setdefault("camp", False)
    return d


def set_coach(on: bool) -> dict:
    d = finance()
    d["coach"] = bool(on)
    _write(FINANCE, d)
    return d


def buy_camp() -> dict:
    d = finance()
    d["camp"] = True
    _write(FINANCE, d)
    return d


def consume_camp() -> bool:
    d = finance()
    if not d.get("camp"):
        return False
    d["camp"] = False
    _write(FINANCE, d)
    return True


def settle_race(wage: int) -> dict:
    """每场比赛结算四分之一个月工资与固定支出。"""
    wage = int(wage or 0)
    income = wage // 4
    living = 12500
    upkeep = 5000
    share = int(income * 0.15)
    coach = 75000 if finance().get("coach") else 0
    costs = living + upkeep + share + coach
    net = income - costs
    wallet_add(net, "月薪结算（1/4 月）")
    return {"income": income, "costs": costs, "net": net, "coach": coach}


def total_bonus() -> dict:
    eq = equipment()
    out = {"energy_max_pct": 0.0, "regen_pct": 0.0, "energy_pct": 0.0}
    for iid in eq.get("owned", []):
        item = next((i for i in ITEMS if i["id"] == iid), None)
        if not item:
            continue
        for k, v in item.get("bonus", {}).items():
            out[k] = out.get(k, 0.0) + float(v)
    return out
