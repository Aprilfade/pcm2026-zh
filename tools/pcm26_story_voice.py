#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""剧情语音包播放：文本 → 本地 wav，零延迟。"""
from __future__ import annotations

import json
import threading
import time
import winsound
from pathlib import Path

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
DIR = ROOT / "build" / "story_voice"
MANIFEST = DIR / "manifest.json"

_cache = {"mtime": 0, "map": {}}


def _load() -> dict:
    try:
        mt = MANIFEST.stat().st_mtime
    except Exception:
        return {}
    if _cache["mtime"] == mt:
        return _cache["map"]
    try:
        d = json.loads(MANIFEST.read_text(encoding="utf-8"))
    except Exception:
        return {}
    _cache["mtime"] = mt
    _cache["map"] = d
    return d


def has(text: str) -> bool:
    return text in _load()


def path_for(text: str) -> Path | None:
    it = _load().get(text)
    if not it:
        return None
    p = DIR / it["file"]
    return p if p.exists() else None


def play(text: str) -> bool:
    p = path_for(text)
    if p is None:
        return False
    try:
        winsound.PlaySound(None, 0)
        winsound.PlaySound(str(p), winsound.SND_FILENAME | winsound.SND_ASYNC)
        return True
    except Exception:
        return False


def stop() -> None:
    try:
        winsound.PlaySound(None, 0)
    except Exception:
        pass


def count() -> int:
    return len(_load())
