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
CHARACTERS = {
    "reporter": {"name": "林岚", "role": "记者", "start": 0},
    "agent": {"name": "老陈", "role": "经纪人", "start": 0},
    "teammate": {"name": "阿凯", "role": "队友", "start": 0},
}

ARCS = {
    "rookie": {
        "name": "新秀崛起",
        "stages": [
            {
                "id": "r1",
                "when": lambda m, st: True,
                "q": "记者林岚：听说你是从青训营临时提上来的，这个赛季想证明什么？",
                "options": [
                    {"text": "是，我要证明自己配得上这个位置", "pop": 2, "team": 0,
                     "char": {"reporter": 1}, "note": "气势",
                     "schedule": [{"after": 2, "card": {
                         "kind": "consequence", "id": "media_pressure",
                         "q": "林岚：你上次说“配得上”，队里有人觉得你太张扬，你怎么回应？",
                         "options": [
                             {"text": "我道歉，先做好团队的事", "pop": -1, "team": 2, "char": {"reporter": -1}},
                             {"text": "我说的是事实，成绩会证明", "pop": 2, "team": -1, "char": {"reporter": 2}},
                         ],
                     }}]},
                    {"text": "先做好副将，跟住车队节奏", "pop": 0, "team": 2,
                     "char": {"teammate": 1, "reporter": -1}},
                ],
            },
            {
                "id": "r2",
                "when": lambda m, st: st.get("race_seq", 0) >= 3 or (m.get("rank") or 99) <= 10,
                "q": "教练：这场给你自由开火权，你想怎么跑？",
                "options": [
                    {"text": "我自己争成绩", "pop": 1, "team": -1, "buff": {"energy_pct": 3},
                     "char": {"teammate": -1}, "note": "自由开火"},
                    {"text": "按车队安排，先保主将", "team": 2, "buff": {"energy_pct": 2},
                     "char": {"teammate": 1}, "note": "团队优先"},
                ],
            },
            {
                "id": "r3",
                "when": lambda m, st: (m.get("rank") == 1) or st.get("race_seq", 0) >= 6,
                "q": "队报：据说车队在考虑让你当主将，你自己怎么想？",
                "options": [
                    {"text": "我准备好了", "pop": 2, "team": 1, "char": {"reporter": 1},
                     "buff": {"energy_pct": 3}, "note": "主将宣言"},
                    {"text": "再等等，我还需要成长", "pop": 0, "team": 2,
                     "char": {"teammate": 1, "agent": -1}},
                ],
            },
            {
                "id": "r4",
                "when": lambda m, st: int(st.get("popularity", 0)) >= 5 or st.get("race_seq", 0) >= 9,
                "q": "经纪人老陈：有车队开出报价，年薪翻倍，你想听吗？",
                "options": [
                    {"text": "留下，这里是我起步的地方", "team": 3, "pop": 1,
                     "char": {"teammate": 2, "agent": -1}},
                    {"text": "听听报价，但别急着答复", "pop": 2, "team": -1,
                     "char": {"agent": 2}},
                ],
            },
        ],
    },
}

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
    {
        "id": "dominate",
        "priority": 95,
        "when": lambda m, s: m.get("rank") == 1 and m.get("passed", 0) >= 3,
        "q": "记者：今天几乎一路领先，是不是太轻松了？",
        "options": [
            {"text": "今天腿感特别好", "pop": 2, "team": 0,
             "buff": {"energy_pct": 4}, "note": "状态火热"},
            {"text": "队友控场控得好", "pop": 1, "team": 3,
             "buff": {"energy_pct": 2}, "note": "团队默契"},
            {"text": "对手没发挥出来", "pop": 1, "team": 0,
             "buff": {"energy_pct": 3}, "note": "谦虚"},
        ],
    },
    {
        "id": "comeback",
        "priority": 85,
        "when": lambda m, s: m.get("rank") is not None and m["rank"] <= 5
        and m.get("passed", 0) >= 2 and (m.get("energy_min") or 100) <= 25,
        "q": "记者：从后面一路追上来，最后那段怎么撑住的？",
        "options": [
            {"text": "不想放弃，就一直追", "pop": 3, "team": 1,
             "buff": {"energy_pct": 5}, "note": "斗志拉满"},
            {"text": "队友帮我挡住了风", "pop": 1, "team": 2,
             "buff": {"energy_pct": 3}, "note": "感谢队友"},
            {"text": "其实腿已经到极限了", "pop": 0, "team": 0,
             "buff": {"regen_pct": 3}, "note": "需要恢复"},
        ],
    },
    {
        "id": "sprint_loss",
        "priority": 75,
        "when": lambda m, s: m.get("rank") is not None and 2 <= m["rank"] <= 5
        and m.get("passed", 0) == 0,
        "q": "记者：冲刺差了一点，问题出在哪？",
        "options": [
            {"text": "启动晚了半拍", "pop": 0, "team": 0,
             "buff": {"energy_pct": 3}, "note": "总结教训"},
            {"text": "队友带得有点早", "pop": -1, "team": -1,
             "buff": {"energy_pct": 2}, "note": "有点抱怨"},
            {"text": "下次我会更早卡位", "pop": 2, "team": 1,
             "buff": {"energy_pct": 4}, "note": "下次更强"},
        ],
    },
    {
        "id": "climb_king",
        "priority": 70,
        "when": lambda m, s: m.get("rank") is not None and m["rank"] <= 10
        and m.get("passed", 0) >= 1 and (m.get("energy_min") or 100) <= 30,
        "q": "记者：今天爬坡表现很抢眼，是特意准备的吗？",
        "options": [
            {"text": "赛前专门练了爬坡", "pop": 2, "team": 1,
             "buff": {"energy_pct": 4}, "note": "训练见效"},
            {"text": "只是跟着节奏走", "pop": 0, "team": 0,
             "buff": {"energy_pct": 2}, "note": "低调"},
            {"text": "坡上还有提升空间", "pop": 1, "team": 0,
             "buff": {"energy_pct": 3}, "note": "继续打磨"},
        ],
    },
    {
        "id": "injury_scare",
        "priority": 60,
        "when": lambda m, s: (m.get("energy_min") is not None and m["energy_min"] <= 8),
        "q": "队医：最后那下差点摔车，身体没事吧？",
        "options": [
            {"text": "没事，擦破点皮", "pop": 0, "team": 1,
             "buff": {"regen_pct": 5}, "note": "轻微擦伤"},
            {"text": "有点疼，但能坚持", "pop": 1, "team": 0,
             "buff": {"energy_pct": 2}, "note": "硬撑"},
            {"text": "需要休息两天", "pop": -1, "team": -1,
             "buff": {"regen_pct": 8}, "note": "休整"},
        ],
    },
    {
        "id": "contract_talk",
        "priority": 55,
        "when": lambda m, s: s.get("popularity", 0) >= 5,
        "q": "经纪人：有支车队开出高薪，你怎么想？",
        "options": [
            {"text": "现在只想专注比赛", "pop": 1, "team": 2,
             "buff": {"energy_pct": 3}, "note": "专注"},
            {"text": "听听条件也不错", "pop": 2, "team": -2,
             "buff": {"energy_pct": 2}, "note": "心动了"},
            {"text": "我不会离开这支车队", "pop": 1, "team": 3,
             "buff": {"energy_pct": 2}, "note": "忠诚"},
        ],
    },
    {
        "id": "young_mentor",
        "priority": 45,
        "when": lambda m, s: s.get("team_relation", 0) >= 4,
        "q": "年轻队友：哥，能教我怎么在集团里跟车吗？",
        "options": [
            {"text": "跟住我，我带你", "pop": 1, "team": 2,
             "buff": {"energy_pct": 2}, "note": "提携新人"},
            {"text": "多看多学，别急", "pop": 0, "team": 1,
             "buff": {"energy_pct": 1}, "note": "耐心指导"},
            {"text": "现在没空，比赛要紧", "pop": -1, "team": -1,
             "buff": {"energy_pct": 3}, "note": "专注自己"},
        ],
    },
    {
        "id": "rest_day",
        "priority": 20,
        "when": lambda m, s: s.get("popularity", 0) >= 3,
        "q": "派蒙：难得休息一天，要不要出去逛逛？",
        "options": [
            {"text": "去吃点好的", "pop": 1, "team": 0,
             "buff": {"regen_pct": 6}, "note": "好好放松"},
            {"text": "还是在家躺着", "pop": 0, "team": 0,
             "buff": {"regen_pct": 8}, "note": "彻底休息"},
            {"text": "去车队看看队友", "pop": 0, "team": 2,
             "buff": {"energy_pct": 2}, "note": "维护关系"},
        ],
    },
    {
        "id": "team_conflict",
        "priority": 65,
        "when": lambda m, s: s.get("team_relation", 0) <= -2,
        "q": "队友：你今天为什么不给我带风？",
        "options": [
            {"text": "我当时也没体力了", "pop": 0, "team": 1,
             "buff": {"energy_pct": 2}, "note": "解释清楚"},
            {"text": "战术安排就是这样", "pop": 1, "team": -2,
             "buff": {"energy_pct": 3}, "note": "坚持战术"},
            {"text": "对不起，下次我来带", "pop": -1, "team": 3,
             "buff": {"energy_pct": 1}, "note": "缓和关系"},
        ],
    },
    {
        "id": "injury",
        "priority": 88,
        "when": lambda m, s: (m.get("energy_min") is not None and m["energy_min"] <= 3),
        "q": "队医：检查结果出来了，膝盖有积液，下一场要不要休战？",
        "options": [
            {"text": "休战，先把伤养好", "pop": -1, "team": 0,
             "buff": {"regen_pct": 10}, "note": "彻底恢复"},
            {"text": "带伤上，我能坚持", "pop": 2, "team": 1,
             "buff": {"energy_pct": 2}, "note": "硬汉形象"},
            {"text": "打封闭，继续比", "pop": 1, "team": 2,
             "buff": {"energy_pct": 5}, "note": "风险很高"},
        ],
    },
    {
        "id": "transfer_window",
        "priority": 50,
        "when": lambda m, s: s.get("popularity", 0) >= 7,
        "q": "经纪人：转会窗快关了，有两支车队在等你答复。",
        "options": [
            {"text": "留队，我在这里很好", "pop": 1, "team": 3,
             "buff": {"energy_pct": 2}, "note": "忠诚"},
            {"text": "听听他们的报价", "pop": 2, "team": -1,
             "buff": {"energy_pct": 3}, "note": "待价而沽"},
            {"text": "我想去更大的车队", "pop": 3, "team": -3,
             "buff": {"energy_pct": 4}, "note": "野心勃勃"},
        ],
    },
    {
        "id": "giro_week3",
        "priority": 40,
        "when": lambda m, s: (m.get("field") or 0) >= 140
        and (m.get("energy_min") is not None and m["energy_min"] <= 25),
        "q": "记者：大环赛第三周了，身体还扛得住吗？",
        "options": [
            {"text": "还能撑，就差最后一周", "pop": 2, "team": 1,
             "buff": {"energy_pct": 4}, "note": "意志坚定"},
            {"text": "每天都是硬撑", "pop": 1, "team": 0,
             "buff": {"regen_pct": 4}, "note": "实话实说"},
            {"text": "我已经看到终点了", "pop": 2, "team": 0,
             "buff": {"energy_pct": 3}, "note": "信心十足"},
        ],
    },
    {
        "id": "vuelta_wind",
        "priority": 35,
        "when": lambda m, s: (m.get("field") or 0) >= 120
        and m.get("passed", 0) >= 2,
        "q": "记者：今天横风把集团撕裂了，你是怎么顶住的？",
        "options": [
            {"text": "提前抢到好位置", "pop": 2, "team": 1,
             "buff": {"energy_pct": 3}, "note": "经验老到"},
            {"text": "队友一直护着我", "pop": 1, "team": 2,
             "buff": {"energy_pct": 2}, "note": "团队功劳"},
            {"text": "其实差点被甩掉", "pop": 0, "team": 0,
             "buff": {"energy_pct": 2}, "note": "惊险过关"},
        ],
    },
    {
        "id": "transfer_rumor",
        "priority": 48,
        "when": lambda m, s: s.get("popularity", 0) >= 2
        and not any(h.get("id") in ("transfer_rumor", "transfer_offer", "transfer_decide")
                    for h in (s.get("history") or [])[-8:]),
        "q": "记者：听说有车队在打听你的合同，是真的吗？",
        "options": [
            {"text": "现在只专注比赛", "pop": 1, "team": 2,
             "buff": {"energy_pct": 2}, "note": "表态忠诚"},
            {"text": "只是传闻而已", "pop": 0, "team": 0,
             "buff": {"energy_pct": 1}, "note": "低调"},
            {"text": "确实有接触", "pop": 2, "team": -1,
             "buff": {"energy_pct": 3}, "note": "话题升温"},
        ],
    },
    {
        "id": "transfer_offer",
        "priority": 52,
        "when": lambda m, s: any(h.get("id") == "transfer_rumor" for h in (s.get("history") or [])[-6:])
        and not any(h.get("id") in ("transfer_offer", "transfer_decide")
                    for h in (s.get("history") or [])[-6:]),
        "q": "经纪人：对方正式报价了，年薪翻倍，你怎么考虑？",
        "options": [
            {"text": "拒绝，我留下", "pop": 1, "team": 3,
             "buff": {"energy_pct": 3}, "note": "忠诚加分"},
            {"text": "再谈谈条件", "pop": 2, "team": -1,
             "buff": {"energy_pct": 2}, "note": "待价而沽"},
            {"text": "我接受", "pop": 3, "team": -3,
             "buff": {"energy_pct": 4}, "note": "震动车队"},
        ],
    },
    {
        "id": "transfer_decide",
        "priority": 54,
        "when": lambda m, s: any(h.get("id") == "transfer_offer" for h in (s.get("history") or [])[-6:])
        and not any(h.get("id") == "transfer_decide" for h in (s.get("history") or [])[-6:]),
        "q": "车队老板：决定了吗？要走我们不会拦你。",
        "options": [
            {"text": "我留下，一起拿冠军", "pop": 2, "team": 4,
             "buff": {"energy_pct": 4}, "note": "全队振奋"},
            {"text": "好聚好散", "pop": 1, "team": 0,
             "buff": {"energy_pct": 2}, "note": "体面离开"},
            {"text": "我要新的挑战", "pop": 3, "team": -2,
             "buff": {"energy_pct": 3}, "note": "新的开始"},
        ],
    },
    {
        "id": "retire",
        "priority": 6,
        "when": lambda m, s: m.get("rank") is None,
        "q": "记者：怎么退赛了？是身体原因还是战术安排？",
        "options": [
            {"text": "身体不舒服，先保重", "pop": 0, "team": 1,
             "buff": {"regen_pct": 6}, "note": "休整"},
            {"text": "战术放弃，保存体力", "pop": 1, "team": 0,
             "buff": {"energy_pct": 3}, "note": "留力下一场"},
            {"text": "机械故障，没办法", "pop": 0, "team": 0,
             "buff": {"regen_pct": 3}, "note": "运气不好"},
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
    # 剧情弧里「之后才发生」的后果
    scheduled = state.get("scheduled") or []
    if scheduled:
        seq = int(state.get("race_seq", 0))
        due = [x for x in scheduled if int(x.get("due", 0)) <= seq]
        if due:
            due.sort(key=lambda x: int(x.get("due", 0)))
            item = due[0]
            scheduled.remove(item)
            state["scheduled"] = scheduled
            save_state(state)
            card = dict(item.get("card") or {})
            card["kind"] = card.get("kind") or "consequence"
            card["id"] = card.get("id") or "consequence"
            card["arc"] = item.get("arc", "")
            card["stage"] = item.get("stage", -1)
            return card

    # 剧情弧：按阶段推进
    arcs_state = state.setdefault("arcs", {})
    for arc_id, arc in ARCS.items():
        stage = int(arcs_state.get(arc_id, 0))
        if stage >= len(arc["stages"]):
            continue
        st = arc["stages"][stage]
        try:
            if not st["when"](metrics, state):
                continue
        except Exception:
            continue
        return {
            "kind": "arc", "id": st["id"], "arc": arc_id, "stage": stage,
            "arc_name": arc["name"], "q": st["q"], "options": st["options"],
        }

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
    # 角色好感
    chars = state.setdefault("characters", {})
    for who, delta in (option.get("char") or {}).items():
        chars[who] = int(chars.get(who, 0)) + int(delta)
    # 延迟后果
    if option.get("schedule"):
        seq = int(state.get("race_seq", 0))
        scheduled = state.setdefault("scheduled", [])
        for item in option["schedule"]:
            scheduled.append({
                "due": seq + int(item.get("after", 1)),
                "card": item.get("card") or {},
                "arc": card.get("arc", ""),
                "stage": card.get("stage", -1),
            })
    # 剧情弧推进
    if card.get("kind") == "arc" and card.get("arc"):
        arcs_state = state.setdefault("arcs", {})
        cur = int(arcs_state.get(card["arc"], 0))
        arcs_state[card["arc"]] = max(cur, int(card.get("stage", cur)) + 1)
    state["race_seq"] = int(state.get("race_seq", 0)) + 1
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


def save_recon_card(state: dict, card: dict) -> None:
    """把采访卡留给 Recon 回答，而不是在游戏里弹窗。"""
    state["recon_card"] = {
        "card": card,
        "time": time.strftime("%Y-%m-%d %H:%M"),
    }
    save_state(state)


def clear_recon_card(state: dict) -> None:
    state.pop("recon_card", None)
    save_state(state)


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
