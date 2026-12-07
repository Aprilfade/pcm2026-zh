#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""个人模式剧情层 v2：赛后采访 + 后续剧情 + 人气/车队关系阈值事件。

状态存 build/career_story.json：
  popularity     人气
  team_relation  车队关系
  pending        下一场生效的 Buff（如 {"energy_pct": 3, "note": "..."}）
  history        事件历史（含 template id，避免连续重复）
"""
from __future__ import annotations

import json
import time
from pathlib import Path

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
STATE_PATH = ROOT / "build" / "career_story.json"

DEFAULT = {
    "popularity": 0,
    "team_relation": 0,
    "pending": None,
    "history": [],
    "postponed": [],
    "rival": None,
    "role": "主将",
}

# 采访模板：when(metrics, state) 决定是否适用；priority 越大越优先
TEMPLATES = [
    {
        "id": "win",
        "priority": 100,
        "when": lambda m, s: m.get("rank") == 1,
        "q": "记者：拿下冠军！最后是怎么甩开他们的？",
        "options": [
            {"text": "今天状态就是最好，没人能跟住", "pop": 3, "team": 1,
             "buff": {"energy_pct": 5}, "note": "冠军气场"},
            {"text": "队友把我送到最佳位置", "pop": 2, "team": 3,
             "buff": {"energy_pct": 3}, "note": "团队至上"},
            {"text": "运气站在我这边", "pop": 1, "team": 0,
             "buff": {"energy_pct": 3}, "note": "低调"},
        ],
    },
    {
        "id": "podium",
        "priority": 90,
        "when": lambda m, s: m.get("rank") is not None and 2 <= m["rank"] <= 3,
        "q": "记者：站上领奖台了，对这个结果满意吗？",
        "options": [
            {"text": "满意，但下次想赢", "pop": 2, "team": 1,
             "buff": {"energy_pct": 4}, "note": "野心勃勃"},
            {"text": "全靠队友", "pop": 1, "team": 3,
             "buff": {"energy_pct": 2}, "note": "车队高兴"},
            {"text": "差一点，有点遗憾", "pop": 0, "team": 0,
             "buff": {"energy_pct": 3}, "note": "不甘心"},
        ],
    },
    {
        "id": "top10",
        "priority": 80,
        "when": lambda m, s: m.get("rank") is not None and 4 <= m["rank"] <= 10,
        "q": "记者：前十，符合你的预期吗？",
        "options": [
            {"text": "还有提升空间", "pop": 1, "team": 1,
             "buff": {"energy_pct": 3}, "note": "继续努力"},
            {"text": "这个名次可以接受", "pop": 0, "team": 0,
             "buff": {"energy_pct": 2}, "note": ""},
            {"text": "我应该更好", "pop": 1, "team": -1,
             "buff": {"energy_pct": 4}, "note": "对自己不满"},
        ],
    },
    {
        "id": "strong",
        "priority": 30,
        "when": lambda m, s: m.get("passed", 0) >= 2 and (m.get("rank") is None or m["rank"] <= 10),
        "q": "记者：今天状态很猛，赛前就计划这么打？",
        "options": [
            {"text": "是，我今天就是来赢的", "pop": 2, "team": 0,
             "buff": {"energy_pct": 4}, "note": "信心爆棚，下一场更有劲"},
            {"text": "队友给了很大帮助", "pop": 1, "team": 2,
             "buff": {"energy_pct": 2}, "note": "车队关系变好"},
            {"text": "运气好而已", "pop": 0, "team": 0, "buff": {}, "note": "低调处理"},
        ],
    },
    {
        "id": "exhausted",
        "priority": 25,
        "when": lambda m, s: m.get("energy_min") is not None and m["energy_min"] <= 15,
        "q": "记者：最后你几乎榨干了体力，值得吗？",
        "options": [
            {"text": "为车队拼了，值得", "pop": 1, "team": 3,
             "buff": {"energy_pct": 1}, "note": "车队很感动"},
            {"text": "下次会留点体力", "pop": 0, "team": 1,
             "buff": {"energy_pct": 2}, "note": "更聪明的分配"},
            {"text": "不想谈这个", "pop": -1, "team": 0, "buff": {}, "note": "记者不满意"},
        ],
    },
    {
        "id": "weak",
        "priority": 20,
        "when": lambda m, s: (m.get("rank") is not None and m["rank"] > 30) or (m.get("rank") is None and m.get("passed", 0) == 0),
        "q": "记者：这场几乎没什么表现，问题出在哪？",
        "options": [
            {"text": "强硬：是战术问题，不是我的状态", "pop": 2, "team": -2,
             "buff": {"energy_pct": 3}, "note": "舆论站你这边，车队不高兴"},
            {"text": "谦虚：对手很强，我尽力了", "pop": 1, "team": 1,
             "buff": {"energy_pct": 1}, "note": "车队和媒体都舒服"},
            {"text": "沉默离场", "pop": -1, "team": 0, "buff": {}, "note": "没留下印象"},
        ],
    },
    {
        "id": "midfield",
        "priority": 18,
        "when": lambda m, s: m.get("rank") is not None and 11 <= m["rank"] <= 30,
        "q": "记者：中游完赛，这场有什么收获？",
        "options": [
            {"text": "保住了体力，后面还有机会", "pop": 0, "team": 1,
             "buff": {"energy_pct": 3}, "note": "留力"},
            {"text": "这场就是来干活的", "pop": 0, "team": 2,
             "buff": {"energy_pct": 2}, "note": "团队贡献"},
            {"text": "没什么好说的", "pop": -1, "team": 0, "buff": {}, "note": ""},
        ],
    },
    {
        "id": "transfer",
        "priority": 15,
        "when": lambda m, s: len(s.get("history") or []) >= 2,
        "q": "记者：有传言说你和车队在谈新合同，是真的吗？",
        "options": [
            {"text": "我在考虑其他车队", "pop": 2, "team": -3,
             "buff": {"energy_pct": 2}, "note": "转会传闻让你更受关注"},
            {"text": "我只想专注比赛", "pop": 1, "team": 2,
             "buff": {"energy_pct": 1}, "note": "车队放心了"},
            {"text": "无可奉告", "pop": 0, "team": 0, "buff": {}, "note": "记者有点失望"},
        ],
    },
    {
        "id": "teammate",
        "priority": 12,
        "when": lambda m, s: m.get("passed", 0) >= 1,
        "q": "记者：有队友说最后阶段你没等他们，你怎么回应？",
        "options": [
            {"text": "我按自己的节奏骑", "pop": 1, "team": -2,
             "buff": {"energy_pct": 3}, "note": "自我优先，车队有意见"},
            {"text": "下次会配合团队", "pop": 0, "team": 2,
             "buff": {"energy_pct": 1}, "note": "车队满意"},
            {"text": "这是误会", "pop": 0, "team": 0, "buff": {}, "note": "糊弄过去"},
        ],
    },
    {
        "id": "fans",
        "priority": 10,
        "when": lambda m, s: s.get("popularity", 0) >= 4,
        "q": "记者：看台上很多你的粉丝，想对他们说什么？",
        "options": [
            {"text": "谢谢支持，我会更拼", "pop": 2, "team": 0,
             "buff": {"energy_pct": 3}, "note": "粉丝热情高涨"},
            {"text": "希望车队也听到", "pop": 1, "team": -1,
             "buff": {"energy_pct": 2}, "note": "有点施压的意思"},
            {"text": "简单挥手", "pop": 0, "team": 0, "buff": {}, "note": ""},
        ],
    },
    {
        "id": "media",
        "priority": 8,
        "when": lambda m, s: s.get("popularity", 0) <= -2,
        "q": "记者：媒体最近对你批评很多，你怎么看？",
        "options": [
            {"text": "用成绩说话", "pop": 2, "team": 1,
             "buff": {"energy_pct": 4}, "note": "憋着一股劲"},
            {"text": "他们说得有道理", "pop": -1, "team": 0,
             "buff": {"energy_pct": 1}, "note": "低调"},
            {"text": "不回应", "pop": 0, "team": 0, "buff": {}, "note": ""},
        ],
    },
]

# 阈值后续剧情（采访后可能触发）
FOLLOWUPS = [
    {
        "id": "team_pressure",
        "when": lambda m, s: s.get("team_relation", 0) <= -3,
        "q": "车队经理找你谈话：最近你对媒体说的话让赞助商不高兴。",
        "options": [
            {"text": "我道歉，专心比赛", "pop": -1, "team": 3, "buff": {}, "note": "车队关系缓和"},
            {"text": "我说的都是事实", "pop": 2, "team": -2, "buff": {"energy_pct": 2}, "note": "关系更僵"},
        ],
    },
    {
        "id": "captain_offer",
        "when": lambda m, s: s.get("team_relation", 0) >= 5 and s.get("popularity", 0) >= 3,
        "q": "车队决定：下一场让你当主将，队友全力配合。",
        "options": [
            {"text": "我接受，不会让大家失望", "pop": 2, "team": 2,
             "buff": {"energy_max_pct": 3}, "note": "主将待遇：体力上限 +3%"},
            {"text": "我更想自由发挥", "pop": 1, "team": -1,
             "buff": {"energy_pct": 3}, "note": "保持自由"},
        ],
    },
    {
        "id": "sponsor",
        "when": lambda m, s: s.get("popularity", 0) >= 6,
        "q": "赞助商想签你做代言，但要占用训练时间。",
        "options": [
            {"text": "签，曝光更重要", "pop": 3, "team": -1,
             "buff": {"energy_pct": 1}, "note": "人气大涨"},
            {"text": "拒绝，专注训练", "pop": -1, "team": 2,
             "buff": {"regen_pct": 5}, "note": "专注训练：赛后恢复更好"},
        ],
    },
]


def load_state() -> dict:
    try:
        data = json.loads(STATE_PATH.read_text(encoding="utf-8"))
        for k, v in DEFAULT.items():
            data.setdefault(k, v)
        return data
    except Exception:
        return dict(DEFAULT)


def save_state(state: dict) -> None:
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")


def _recent_ids(state: dict, n: int = 3) -> list[str]:
    return [h.get("id") for h in (state.get("history") or [])[-n:] if h.get("id")]


def set_role(role: str) -> dict:
    state = load_state()
    if role in ("主将", "副将", "自由人"):
        state["role"] = role
        save_state(state)
    return state


def role_target(role: str) -> int:
    return {"主将": 10, "副将": 30, "自由人": 20}.get(role, 30)


def role_eval(role: str, rank) -> dict:
    """按角色目标评估名次，返回 {ok, delta, msg}。"""
    if rank is None:
        return {"ok": None, "delta": 0, "msg": ""}
    target = role_target(role)
    ok = rank <= target
    state = load_state()
    state["team_relation"] = int(state.get("team_relation", 0)) + (1 if ok else -1)
    save_state(state)
    msg = (f"角色：{role}（目标前 {target}）→ 第 {rank}，"
           f"{'完成任务' if ok else '未达标'}")
    return {"ok": ok, "delta": 1 if ok else -1, "msg": msg}


def set_rival(rid: int, name: str, specialty: str = "") -> dict:
    state = load_state()
    state["rival"] = {"id": int(rid), "name": name, "specialty": specialty}
    save_state(state)
    return state


def rival_result(rival_rank: int, player_rank: int) -> dict:
    """记录与宿敌的胜负，返回更新后的状态。"""
    state = load_state()
    rival = state.get("rival") or {}
    won = player_rank < rival_rank
    state["popularity"] = int(state.get("popularity", 0)) + (2 if won else -1)
    state["team_relation"] = int(state.get("team_relation", 0)) + (1 if won else 0)
    state.setdefault("rival_history", []).append({
        "time": time.strftime("%Y-%m-%d %H:%M"),
        "rival": rival.get("name", ""),
        "player_rank": player_rank,
        "rival_rank": rival_rank,
        "won": won,
    })
    state["rival_history"] = state["rival_history"][-30:]
    save_state(state)
    return {"won": won, "rival": rival.get("name", "")}


def postpone(state: dict, card: dict) -> None:
    """把卡放进待办，下次再弹。"""
    state.setdefault("postponed", []).append(card)
    save_state(state)


def pick_card(state: dict, metrics: dict) -> dict | None:
    """选一张卡：优先未处理的「稍后再看」，再看阈值剧情/采访模板。"""
    queued = state.get("postponed") or []
    if queued:
        card = queued.pop(0)
        save_state(state)
        return card
    recent = _recent_ids(state, 3)
    for ev in FOLLOWUPS:
        if ev["id"] in recent:
            continue
        try:
            if ev["when"](metrics, state):
                return {"kind": "followup", "id": ev["id"], "q": ev["q"], "options": ev["options"]}
        except Exception:
            continue
    cands = []
    for t in TEMPLATES:
        if t["id"] in recent:
            continue
        try:
            if t["when"](metrics, state):
                cands.append(t)
        except Exception:
            continue
    cands.sort(key=lambda t: -t.get("priority", 0))
    if not cands:
        return None
    t = cands[0]
    return {"kind": "interview", "id": t["id"], "q": t["q"], "options": t["options"]}


def apply_choice(state: dict, card: dict, option: dict) -> dict:
    state["popularity"] = int(state.get("popularity", 0)) + int(option.get("pop", 0))
    state["team_relation"] = int(state.get("team_relation", 0)) + int(option.get("team", 0))
    buff = option.get("buff") or {}
    if buff:
        state["pending"] = {
            "energy_pct": float(buff.get("energy_pct", 0)),
            "energy_max_pct": float(buff.get("energy_max_pct", 0)),
            "regen_pct": float(buff.get("regen_pct", 0)),
            "note": option.get("note", ""),
            "time": time.strftime("%Y-%m-%d %H:%M"),
        }
    state.setdefault("history", []).append({
        "time": time.strftime("%Y-%m-%d %H:%M"),
        "id": card.get("id", ""),
        "kind": card.get("kind", ""),
        "q": card.get("q", ""),
        "choice": option.get("text", ""),
        "pop": option.get("pop", 0),
        "team": option.get("team", 0),
    })
    state["history"] = state["history"][-100:]
    save_state(state)
    return state


def take_pending() -> dict | None:
    state = load_state()
    pending = state.get("pending")
    if not pending:
        return None
    state["pending"] = None
    save_state(state)
    return pending


if __name__ == "__main__":
    print(json.dumps(load_state(), ensure_ascii=False, indent=1))
