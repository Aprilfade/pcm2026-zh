#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 voice_pack 的句子整理成 GPT-SoVITS 训练集（每角色一个目录）。"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
PACK = ROOT / "build" / "voice_pack"
OUT = Path(r"D:\pcm2026-tts\GPT-SoVITS\dataset")
FF = Path(r"D:\Desktop\work\pcm2026-汉化\.venv\Lib\site-packages\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v9.0.2.exe")


def main():
    manifest = json.loads((PACK / "manifest.json").read_text(encoding="utf-8"))
    items = manifest["items"]
    for speaker in ("paimon", "traveler"):
        d = OUT / speaker
        audio = d / "audio"
        audio.mkdir(parents=True, exist_ok=True)
        rows = []
        n = 0
        for it in items:
            if it["speaker"] != speaker:
                continue
            text = (it.get("text") or "").strip()
            if not text or len(text) < 3 or len(text) > 80:
                continue
            if not (1.0 <= float(it["dur"]) <= 12.0):
                continue
            src = PACK / it["file"]
            dst = audio / f"{n:04d}.wav"
            try:
                subprocess.run([str(FF), "-hide_banner", "-y", "-i", str(src), "-ar", "32000", "-ac", "1",
                                str(dst)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except Exception:
                continue
            rows.append(f"{dst}|{speaker}|zh|{text}")
            n += 1
        (d / "list.txt").write_text("\n".join(rows), encoding="utf-8")
        print(speaker, "clips", n, "total sec", round(sum(float(i["dur"]) for i in items if i["speaker"] == speaker), 1), flush=True)


if __name__ == "__main__":
    main()
