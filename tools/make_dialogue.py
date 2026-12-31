#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成派蒙与旅行者的长对话语音。"""
from __future__ import annotations

import sys
import wave
from pathlib import Path

import numpy as np

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
sys.path.insert(0, str(ROOT / "tools"))
import pcm26_gptsovits as G  # noqa: E402

OUT = ROOT / "build" / "dialogue"
OUT.mkdir(parents=True, exist_ok=True)

LINES = [
    (0, "旅行者，最后十公里了，你还好吗？"),
    (1, "还行，腿有点沉，但还能撑。"),
    (0, "后面那个集团追上来了，差距只有十五秒！"),
    (1, "别慌，我按自己的节奏来。"),
    (0, "前面就是最后一个爬坡了，要不要现在进攻？"),
    (1, "再等一会，等他们先动。"),
    (0, "有人进攻了！是那个穿黄衫的！"),
    (1, "跟上他，别让他拉开。"),
    (0, "你的心率已经一百八了，悠着点！"),
    (1, "没事，这个强度我还顶得住。"),
    (0, "坡顶了！下坡路段，抓紧恢复！"),
    (1, "给我一块能量胶。"),
    (0, "给！最后三公里，保存体力准备冲刺！"),
    (1, "好，终点见。"),
    (0, "加油啊旅行者，我相信你！"),
]


def read(p: Path):
    with wave.open(str(p), "rb") as wf:
        sr = wf.getframerate()
        x = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    return sr, x


def main():
    parts = []
    sr0 = None
    for i, (spk, text) in enumerate(LINES, 1):
        best = None
        for _ in range(3):
            p = G.synth(text, spk)
            if p is None:
                continue
            sr, x = read(p)
            d = len(x) / sr
            if sr0 is None:
                sr0 = sr
            if best is None or d > best[0]:
                best = (d, x, sr)
            if d >= 1.2:
                break
        if best is None:
            print("FAIL", text, flush=True)
            continue
        d, x, sr = best
        name = f"{i:02d}_{'派蒙' if spk == 0 else '旅行者'}.wav"
        with wave.open(str(OUT / name), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            wf.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
        parts.append(x)
        print(f"{i:02d} {'派蒙' if spk == 0 else '旅行者'}: {text} ({d:.1f}s)", flush=True)
    if not parts:
        return
    gap = np.zeros(int(0.4 * sr0), dtype=np.float32)
    seq = []
    for x in parts:
        seq.append(x)
        seq.append(gap)
    y = np.concatenate(seq)
    peak = float(np.max(np.abs(y))) or 1.0
    y = (y / peak * 0.95)
    with wave.open(str(OUT / "dialogue.wav"), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr0)
        wf.writeframes((y * 32767).astype(np.int16).tobytes())
    print("total", round(len(y) / sr0, 1), "s ->", OUT / "dialogue.wav", flush=True)


if __name__ == "__main__":
    main()
