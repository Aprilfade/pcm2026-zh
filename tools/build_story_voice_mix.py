#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""混合剧情语音包：派蒙用 GPT-SoVITS（干净），旅行者用 CosyVoice。"""
from __future__ import annotations

import hashlib
import json
import sys
import urllib.request
import wave
from pathlib import Path

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
OUT = ROOT / "build" / "story_voice"
CV_API = "http://127.0.0.1:8978"
sys.path.insert(0, str(ROOT / "tools"))
import pcm26_story as S  # noqa: E402
import pcm26_gptsovits as G  # noqa: E402


def cv_synth(text: str, speaker: int = 1) -> bytes:
    req = urllib.request.Request(CV_API + "/tts", data=json.dumps({"text": text, "speaker": speaker}).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return r.read()


def dur(data: bytes) -> float:
    import io
    with wave.open(io.BytesIO(data), "rb") as wf:
        return wf.getnframes() / wf.getframerate()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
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
    manifest = {}
    for txt, spk in items:
        if txt in seen:
            continue
        seen.add(txt)
        key = hashlib.md5((f"mix{spk}|" + txt).encode("utf-8")).hexdigest()[:16]
        rel = f"mx_{key}.wav"
        dst = OUT / rel
        if spk == 0:
            p = G.synth(txt, 0)
            if p is None:
                print("FAIL", txt[:14], flush=True)
                continue
            data = p.read_bytes()
        else:
            try:
                data = cv_synth(txt, 1)
            except Exception as e:
                print("FAIL", txt[:14], e, flush=True)
                continue
            if dur(data) < 1.2:
                try:
                    data = cv_synth(txt, 1)
                except Exception:
                    pass
        dst.write_bytes(data)
        manifest[txt] = {"file": rel, "speaker": "paimon" if spk == 0 else "traveler"}
        print(spk, round(dur(data), 2), txt[:16], flush=True)
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    print("done", len(manifest), flush=True)


if __name__ == "__main__":
    main()
