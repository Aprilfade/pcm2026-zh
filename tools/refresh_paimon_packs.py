#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用最新派蒙模型刷新剧情包(派蒙句)和解说包。"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import wave
from pathlib import Path

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
sys.path.insert(0, str(ROOT / "tools"))
import pcm26_gptsovits as G  # noqa: E402
import pcm26_story as S  # noqa: E402


def dur(p: Path) -> float:
    with wave.open(str(p), "rb") as wf:
        return wf.getnframes() / wf.getframerate()


def main():
    # 剧情：派蒙提问
    story_dir = ROOT / "build" / "story_voice"
    mf = story_dir / "manifest.json"
    manifest = json.loads(mf.read_text(encoding="utf-8")) if mf.exists() else {}
    n = 0
    for t in S.TEMPLATES:
        q = str(t.get("q", "")).strip()
        if not q:
            continue
        p = G.synth(q, 0)
        if p is None:
            print("FAIL story", q[:12], flush=True)
            continue
        key = hashlib.md5(("px|" + q).encode("utf-8")).hexdigest()[:16]
        rel = f"px_{key}.wav"
        (story_dir / rel).write_bytes(p.read_bytes())
        manifest[q] = {"file": rel, "speaker": "paimon"}
        n += 1
    mf.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    print("story paimon", n, flush=True)

    # 解说
    cm_dir = ROOT / "build" / "commentary_voice"
    cmf = cm_dir / "manifest.json"
    cm = json.loads(cmf.read_text(encoding="utf-8")) if cmf.exists() else {}
    src = (ROOT / "tools" / "pcm2026_race_hud.py").read_text(encoding="utf-8")
    raw = re.findall(r'lines\.append\("(派蒙：[^"]+)"\)', src)
    texts = []
    for r in raw:
        t = r.replace("派蒙：", "").strip()
        if t and t not in texts:
            texts.append(t)
    k = 0
    for t in texts:
        p = G.synth(t, 0)
        if p is None:
            print("FAIL cm", t[:12], flush=True)
            continue
        key = hashlib.md5(("cm2|" + t).encode("utf-8")).hexdigest()[:16]
        rel = f"cm2_{key}.wav"
        (cm_dir / rel).write_bytes(p.read_bytes())
        cm[t] = {"file": rel}
        k += 1
    cmf.write_text(json.dumps(cm, ensure_ascii=False, indent=1), encoding="utf-8")
    print("commentary", k, flush=True)


if __name__ == "__main__":
    main()
