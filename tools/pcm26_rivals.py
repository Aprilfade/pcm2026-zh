#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""现实世界顶级车手池：按类型选宿敌。

匹配方式：把存档里的车手名做「去重音 + 小写 + 去标点」归一化后比对。
"""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
NAMES_CACHE = ROOT / "build" / "rider_names.json"

# 类型 -> 车手（按优先级）。名字按 PCM 数据库写法（含变音符号也可）
RIVALS = {
    "gc": [
        "Tadej Pogačar", "Jonas Vingegaard", "Remco Evenepoel", "Primož Roglič",
        "João Almeida", "Juan Ayuso", "Carlos Rodríguez", "David Gaudu",
        "Jai Hindley", "Ben O'Connor", "Adam Yates", "Simon Yates",
    ],
    "climber": [
        "Tadej Pogačar", "Jonas Vingegaard", "Adam Yates", "Simon Yates",
        "Thymen Arensman", "Santiago Buitrago", "Jai Hindley", "Ben O'Connor",
        "Carlos Rodríguez", "David Gaudu", "Louis Meintjes",
    ],
    "sprinter": [
        "Jasper Philipsen", "Tim Merlier", "Jonathan Milan", "Olav Kooij",
        "Biniam Girmay", "Dylan Groenewegen", "Fabio Jakobsen", "Mads Pedersen",
        "Arnaud De Lie", "Phil Bauhaus", "Sam Bennett", "Jordi Meeus",
    ],
    "tt": [
        "Remco Evenepoel", "Filippo Ganna", "Stefan Küng", "Joshua Tarling",
        "Wout van Aert", "Tadej Pogačar", "Jonas Vingegaard", "Edoardo Affini",
    ],
    "classics": [
        "Mathieu van der Poel", "Wout van Aert", "Mads Pedersen", "Tadej Pogačar",
        "Thomas Pidcock", "Jasper Stuyven", "Julian Alaphilippe", "Matej Mohorič",
        "Stefan Küng", "Christophe Laporte",
    ],
    "allrounder": [
        "Wout van Aert", "Mathieu van der Poel", "Thomas Pidcock",
        "Mads Pedersen", "Tadej Pogačar", "Julian Alaphilippe",
    ],
}

SPECIALTY_LABEL = {
    "gc": "GC", "climber": "爬坡", "sprinter": "冲刺", "tt": "计时",
    "classics": "古典", "allrounder": "全能",
}


def norm(name: str) -> str:
    s = unicodedata.normalize("NFKD", name or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[^a-z ]", " ", s.lower())
    return " ".join(s.split())


_CACHE = None


def _index():
    """归一化名 -> 车手 id。"""
    global _CACHE
    if _CACHE is not None:
        return _CACHE
    try:
        names = json.loads(NAMES_CACHE.read_text(encoding="utf-8"))
    except Exception:
        names = {}
    idx = {}
    for rid, nm in names.items():
        n = norm(nm)
        if n:
            idx.setdefault(n, []).append(int(rid))
    _CACHE = idx
    return idx


def find_id(name: str):
    idx = _index()
    hit = idx.get(norm(name))
    return hit[0] if hit else None


ORDER = {
    "mountain": ["climber", "gc", "allrounder", "classics", "tt", "sprinter"],
    "hilly": ["gc", "classics", "climber", "allrounder", "tt", "sprinter"],
    "sprint": ["sprinter", "classics", "gc", "allrounder", "tt", "climber"],
    "tt": ["tt", "gc", "allrounder", "classics", "climber", "sprinter"],
    "classics": ["classics", "allrounder", "sprinter", "gc", "climber", "tt"],
}


def pick(field_ids, stage_type: str = "hilly", used_ids=()):
    """从在场车手里挑一个宿敌，返回 (rid, name, specialty) 或 None。"""
    present = set(int(x) for x in field_ids)
    order = list(ORDER.get(stage_type, ORDER["hilly"]))
    for t in ("gc", "climber", "sprinter", "classics", "tt", "allrounder"):
        if t not in order:
            order.append(t)
    for t in order:
        for nm in RIVALS[t]:
            rid = find_id(nm)
            if rid and rid in present and rid not in used_ids:
                return rid, nm, SPECIALTY_LABEL[t]
    return None
