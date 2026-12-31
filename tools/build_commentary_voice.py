#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""预生成比赛解说语音包：从 HUD 里提取解说词，批量合成。"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import wave
from pathlib import Path

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
OUT = ROOT / "build" / "commentary_voice"
sys.path.insert(0, str(ROOT / "tools"))
import pcm26_gptsovits as G  # noqa: E402


def dur_of(p: Path) -> float:
    with wave.open(str(p), "rb") as wf:
        return wf.getnframes() / wf.getframerate()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    src = (ROOT / "tools" / "pcm2026_race_hud.py").read_text(encoding="utf-8")
    raw = re.findall(r'lines\.append\("(派蒙：[^"]+)"\)', src)
    texts = []
    for r in raw:
        t = r.replace("派蒙：", "").strip()
        if t and t not in texts:
            texts.append(t)
    print("commentary lines", len(texts), flush=True)
    manifest = {}
    for t in texts:
        key = hashlib.md5(t.encode("utf-8")).hexdigest()[:16]
        rel = f"cm_{key}.wav"
        dst = OUT / rel
        if not (dst.exists() and dst.stat().st_size > 1000):
            p = G.synth(t, 0)
            if p is None:
                print("FAIL", t[:14], flush=True)
                continue
            data = p.read_bytes()
            dst.write_bytes(data)
            d = dur_of(dst)
            if d < 1.2 or d > 7.0:
                # 重试一次
                p.unlink(missing_ok=True)
                p = G.synth(t, 0)
                if p is None:
                    continue
                dst.write_bytes(p.read_bytes())
            d = dur_of(dst)
        else:
            d = dur_of(dst)
        manifest[t] = {"file": rel}
        print(t[:16], round(d, 2), flush=True)
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    print("done", len(manifest), flush=True)


if __name__ == "__main__":
    main()
