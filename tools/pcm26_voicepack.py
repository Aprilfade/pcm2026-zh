#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""原声语音库：从视频切出来的派蒙/旅行者台词，按关键词挑选播放。"""
from __future__ import annotations

import json
import random
import re
from pypinyin import lazy_pinyin
import threading
import time
import winsound
from pathlib import Path

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
PACK = ROOT / "build" / "voice_pack"
MANIFEST = PACK / "manifest.json"

_lock = threading.Lock()
_cache = {"mtime": 0, "items": [], "by_speaker": {}}

# 关键词表：目标台词里的词 → 台词库里可能出现的词
KEYS = {
    "体力": ["体力", "累", "休息", "补给", "撑住", "加油"],
    "补给": ["补给", "吃", "喝", "体力"],
    "爬坡": ["坡", "山", "爬", "上坡"],
    "下坡": ["下坡", "滑", "冲"],
    "冲刺": ["冲", "冲刺", "加速", "快"],
    "最后": ["最后", "终点", "冲线", "结束"],
    "注意": ["小心", "注意", "危险", "当心"],
    "稳住": ["稳住", "别急", "冷静", "慢"],
    "加油": ["加油", "努力", "坚持", "一起"],
    "出发": ["出发", "走吧", "开始", "上路"],
}


def _norm(s: str) -> str:
    return re.sub(r"[^\u4e00-\u9fffa-zA-Z0-9]", "", s or "")


def _py(s: str) -> str:
    try:
        return "".join(lazy_pinyin(_norm(s)))
    except Exception:
        return ""


def load() -> list:
    try:
        mt = MANIFEST.stat().st_mtime
    except Exception:
        return []
    with _lock:
        if _cache["mtime"] == mt:
            return _cache["items"]
        try:
            d = json.loads(MANIFEST.read_text(encoding="utf-8"))
        except Exception:
            return []
        items = []
        for it in d.get("items", []):
            p = PACK / it["file"]
            if p.exists():
                it = dict(it)
                it["_path"] = str(p)
                it["_py"] = _py(it.get("text", ""))
                # 文本线索修正说话人：派蒙叫“旅行者”，荧叫“派蒙”
                if "paimeng" in it["_py"]:
                    it["speaker"] = "traveler"
                elif "lvxing" in it["_py"]:
                    it["speaker"] = "paimon"
                items.append(it)
        _cache["mtime"] = mt
        _cache["items"] = items
        _cache["by_speaker"] = {
            "paimon": [i for i in items if i["speaker"] == "paimon"],
            "traveler": [i for i in items if i["speaker"] == "traveler"],
        }
        return items


def count() -> dict:
    load()
    return {k: len(v) for k, v in _cache["by_speaker"].items()}


def _score(query: str, item: dict) -> float:
    q, t = _norm(query), _norm(item.get("text", ""))
    qp, tp = _py(query), item.get("_py", "")
    best = 0.0
    for kw, alts in KEYS.items():
        if kw in q:
            for a in alts:
                if a in t or _py(a) in tp:
                    best = max(best, 0.72)
    # 拼音公共子串（容忍同音错字）
    for n in range(min(len(qp), 10), 3, -1):
        for i in range(0, len(qp) - n + 1):
            if qp[i:i + n] in tp:
                best = max(best, 0.45 + 0.04 * n)
    # 汉字公共子串
    for n in range(min(len(q), 8), 1, -1):
        for i in range(0, len(q) - n + 1):
            if q[i:i + n] in t:
                best = max(best, 0.5 + 0.04 * n)
    return best


def pick(text: str, speaker: str = "paimon") -> dict | None:
    items = load()
    if not items:
        return None
    pool = _cache["by_speaker"].get(speaker) or items
    # 优先 1~6 秒、能量适中的短句
    cand = [i for i in pool if 1.0 <= i["dur"] <= 7.0] or pool
    scored = sorted(((_score(text, i), i) for i in cand), key=lambda x: -x[0])
    if scored and scored[0][0] >= 0.55:
        return scored[0][1]
    # 没有匹配就随机一句（保持音色真实）
    return random.choice(cand)


_speaking = {"until": 0.0}


def speak(text: str, speaker: str = "paimon") -> bool:
    it = pick(text, speaker)
    if not it:
        return False
    try:
        winsound.PlaySound(None, 0)
        winsound.PlaySound(it["_path"], winsound.SND_FILENAME | winsound.SND_ASYNC)
        _speaking["until"] = time.time() + float(it.get("dur", 2))
        return True
    except Exception:
        return False


def stop() -> None:
    try:
        winsound.PlaySound(None, 0)
    except Exception:
        pass


def search(word: str, speaker: str | None = None, limit: int = 5) -> list:
    load()
    pool = _cache["by_speaker"].get(speaker, []) if speaker else _cache["items"]
    hits = [i for i in pool if word in _norm(i["text"])]
    return hits[:limit]
