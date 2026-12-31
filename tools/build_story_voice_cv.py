#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用 CosyVoice2 生成剧情语音包（混合方案：剧情用 CosyVoice）。"""
from __future__ import annotations

import hashlib
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
OUT = ROOT / "build" / "story_voice"
API = "http://127.0.0.1:8978"
sys.path.insert(0, str(ROOT / "tools"))
import pcm26_story as S  # noqa: E402


def post(payload: dict) -> bytes:
    req = urllib.request.Request(API + "/tts", data=json.dumps(payload).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return r.read()


def synth(text: str, speaker: int) -> bytes:
    return post({"text": text, "speaker": speaker})


def dur_of(data: bytes) -> float:
    import io
    import wave
    with wave.open(io.BytesIO(data), "rb") as wf:
        return wf.getnframes() / wf.getframerate()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = {}
    items = []
    for t in S.TEMPLATES:
        q = str(t.get("q", "")).strip()
        if q:
            items.append((q, 0))
        for o in t.get("options", []):
            txt = str(o.get("text", "")).strip()
            if txt:
                items.append((txt, 1))
    seen = set()
    print("lines", len(items), flush=True)
    for txt, spk in items:
        if txt in seen:
            continue
        seen.add(txt)
        key = hashlib.md5(("cv|" + txt).encode("utf-8")).hexdigest()[:16]
        rel = f"cv_{key}.wav"
        dst = OUT / rel
        if dst.exists() and dst.stat().st_size > 1000:
            manifest[txt] = {"file": rel, "speaker": "paimon" if spk == 0 else "traveler"}
            continue
        try:
            wav = synth(txt, spk)
            d = dur_of(wav)
            if d < 1.2:  # 可能截断，重试一次
                wav = synth(txt, spk)
                d = dur_of(wav)
        except Exception as e:
            print("FAIL", txt[:18], e, flush=True)
            continue
        dst.write_bytes(wav)
        manifest[txt] = {"file": rel, "speaker": "paimon" if spk == 0 else "traveler"}
        print(len(manifest), txt[:16], round(d, 2), flush=True)
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    print("done", len(manifest), flush=True)


if __name__ == "__main__":
    main()
