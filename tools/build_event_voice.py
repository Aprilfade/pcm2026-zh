#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""预生成比赛固定提示语音。"""
from __future__ import annotations

import hashlib
import json
import sys
import wave
from pathlib import Path

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
OUT = ROOT / "build" / "event_voice"
sys.path.insert(0, str(ROOT / "tools"))
import pcm26_gptsovits as G  # noqa: E402

ITEMS = [
    ("出发吧，跟紧我", 1),
    ("体力偏低，注意补给", 0),
    ("前方三百米开始爬坡", 0),
]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    man = {}
    for text, spk in ITEMS:
        p = G.synth(text, spk)
        if p is None:
            print("FAIL", text, flush=True)
            continue
        rel = f"ev_{hashlib.md5(text.encode('utf-8')).hexdigest()[:12]}.wav"
        (OUT / rel).write_bytes(p.read_bytes())
        man[text] = {"file": rel, "speaker": "paimon" if spk == 0 else "traveler"}
        with wave.open(str(OUT / rel), "rb") as wf:
            print(text, round(wf.getnframes() / wf.getframerate(), 2), flush=True)
    (OUT / "manifest.json").write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
    print("done", len(man), flush=True)


if __name__ == "__main__":
    main()
