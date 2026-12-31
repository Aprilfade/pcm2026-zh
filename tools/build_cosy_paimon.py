#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用 CosyVoice 生成派蒙剧情/解说，每句 ASR 质检，不合格重生成。"""
from __future__ import annotations

import hashlib
import io
import json
import re
import sys
import urllib.request
import wave
from pathlib import Path

import difflib
import numpy as np
from faster_whisper import WhisperModel

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
sys.path.insert(0, str(ROOT / "tools"))
import pcm26_story as S  # noqa: E402

API = "http://127.0.0.1:8978"
wm = WhisperModel(r"D:\pcm2026-tts\faster-whisper-large-v3", device="cuda", compute_type="float16")


def norm(s: str) -> str:
    return re.sub(r"[^\u4e00-\u9fff]", "", s)


def synth(text: str) -> bytes | None:
    try:
        req = urllib.request.Request(API + "/tts", data=json.dumps({"text": text, "speaker": 0}).encode("utf-8"),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=600) as r:
            return r.read()
    except Exception:
        return None


def score(wav: bytes, text: str):
    tmp = ROOT / "build" / "_cvqc.wav"
    tmp.write_bytes(wav)
    segs, _ = wm.transcribe(str(tmp), language="zh", vad_filter=True, beam_size=5)
    asr = "".join(s.text for s in segs)
    return difflib.SequenceMatcher(None, norm(text), norm(asr)).ratio(), norm(asr)


def dur(wav: bytes) -> float:
    with wave.open(io.BytesIO(wav), "rb") as wf:
        return wf.getnframes() / wf.getframerate()


def best(text: str):
    out = None
    for _ in range(3):
        wav = synth(text)
        if wav is None:
            continue
        d = dur(wav)
        if d < 1.0 or d > 9.0:
            continue
        s, asr = score(wav, text)
        if out is None or s > out[0]:
            out = (s, wav, asr, d)
        if s >= 0.95:
            break
    return out


def main():
    story_dir = ROOT / "build" / "story_voice"
    cm_dir = ROOT / "build" / "commentary_voice"
    story = json.loads((story_dir / "manifest.json").read_text(encoding="utf-8"))
    cm = json.loads((cm_dir / "manifest.json").read_text(encoding="utf-8"))
    texts = [str(t.get("q", "")).strip() for t in S.TEMPLATES if t.get("q")]
    src = (ROOT / "tools" / "pcm2026_race_hud.py").read_text(encoding="utf-8")
    for r in re.findall(r'lines\.append\("(派蒙：[^"]+)"\)', src):
        t = r.replace("派蒙：", "").strip()
        if t and t not in texts:
            texts.append(t)
    print("texts", len(texts), flush=True)
    ok = 0
    for text in texts:
        res = best(text)
        if res is None:
            print("FAIL", text[:14], flush=True)
            continue
        s, wav, asr, d = res
        key = hashlib.md5(("cvq|" + text).encode("utf-8")).hexdigest()[:16]
        is_story = text in [str(t.get("q", "")) for t in S.TEMPLATES]
        if is_story:
            rel = f"cvq_{key}.wav"
            (story_dir / rel).write_bytes(wav)
            story[text] = {"file": rel, "speaker": "paimon"}
        else:
            rel = f"cvq_{key}.wav"
            (cm_dir / rel).write_bytes(wav)
            cm[text] = {"file": rel}
        if s >= 0.8:
            ok += 1
        print(f"{s:.2f} {d:4.1f}s {text[:14]} -> {asr[:22]}", flush=True)
    (story_dir / "manifest.json").write_text(json.dumps(story, ensure_ascii=False, indent=1), encoding="utf-8")
    (cm_dir / "manifest.json").write_text(json.dumps(cm, ensure_ascii=False, indent=1), encoding="utf-8")
    print("done ok", ok, "of", len(texts), flush=True)


if __name__ == "__main__":
    main()
