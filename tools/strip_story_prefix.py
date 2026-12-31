#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把剧情语音里“记者：/派蒙：”等前缀去掉后重新生成。"""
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
from faster_whisper import WhisperModel

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
sys.path.insert(0, str(ROOT / "tools"))
import pcm26_gptsovits as G  # noqa: E402

OUT = ROOT / "build" / "story_voice"
wm = WhisperModel(r"D:\pcm2026-tts\faster-whisper-large-v3", device="cuda", compute_type="float16")
norm = lambda s: re.sub(r"[^\u4e00-\u9fff]", "", s)
PREFIX = re.compile(r"^[^：:]{1,10}[：:]\s*")


def score(b: bytes, text: str) -> float:
    tmp = ROOT / "build" / "_sp.wav"
    tmp.write_bytes(b)
    segs, _ = wm.transcribe(str(tmp), language="zh", vad_filter=True, beam_size=5)
    return difflib.SequenceMatcher(None, norm(text), norm("".join(s.text for s in segs))).ratio()


def pcm_best(text: str):
    best = None
    v = G.VOICES[0]
    for temp, top_p in ((0.7, 0.8), (0.5, 0.9), (0.9, 0.8)):
        payload = {"text": text, "text_lang": "zh", "ref_audio_path": str(v["ref"]),
                   "prompt_text": v["prompt"], "prompt_lang": "zh", "text_split_method": "cut5",
                   "media_type": "wav", "streaming_mode": False, "temperature": temp,
                   "top_p": top_p, "top_k": 15}
        try:
            req = urllib.request.Request(G.API + "/tts", data=json.dumps(payload).encode("utf-8"),
                                         headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=300) as r:
                b = G._clean_wav(r.read(), text)
        except Exception:
            continue
        s = score(b, text)
        if best is None or s > best[0]:
            best = (s, b)
        if s >= 0.95:
            break
    return best


def cv_best(text: str):
    best = None
    for _ in range(3):
        try:
            req = urllib.request.Request("http://127.0.0.1:8978/tts",
                                         data=json.dumps({"text": text, "speaker": 1}).encode("utf-8"),
                                         headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=600) as r:
                b = r.read()
        except Exception:
            continue
        with wave.open(io.BytesIO(b), "rb") as wf:
            d = wf.getnframes() / wf.getframerate()
        if d < 0.6 or d > 9:
            continue
        s = score(b, text)
        if best is None or s > best[0]:
            best = (s, b)
        if s >= 0.95:
            break
    return best


def main():
    mf = OUT / "manifest.json"
    man = json.loads(mf.read_text(encoding="utf-8"))
    n = 0
    for text, it in list(man.items()):
        if not PREFIX.match(text):
            continue
        clean = PREFIX.sub("", text).strip()
        spk = it.get("speaker", "paimon")
        r = pcm_best(clean) if spk == "paimon" else cv_best(clean)
        if r is None:
            print("FAIL", text[:14], flush=True)
            continue
        s, b = r
        rel = f"sp_{hashlib.md5(text.encode()).hexdigest()[:12]}.wav"
        (OUT / rel).write_bytes(b)
        man[text] = {"file": rel, "speaker": spk}
        n += 1
        print(f"{s:.2f} {spk[0]} {text[:16]} -> {clean[:16]}", flush=True)
    mf.write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
    print("updated", n, "total", len(man), flush=True)


if __name__ == "__main__":
    main()
