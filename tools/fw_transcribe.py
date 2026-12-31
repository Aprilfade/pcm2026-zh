#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用 faster-whisper (GPU) 批量转写语音视频。"""
from __future__ import annotations

import json
import time
from pathlib import Path

from faster_whisper import WhisperModel

ROOT = Path(r"D:\pcm2026-tts")
MODEL = ROOT / "faster-whisper-large-v3"
AUDIO = ROOT / "audio"

JOBS = [
    ("m1.wav", "m1_whisper.json"),
    ("m2.wav", "m2_whisper.json"),
    ("m3.wav", "m3_whisper.json"),
    ("m4.wav", "m4_whisper.json"),
    ("m5.wav", "m5_whisper.json"),
    ("paimon6.wav", "paimon6_whisper.json"),
    ("paimon7.wav", "paimon7_whisper.json"),
]


def main():
    model = WhisperModel(str(MODEL), device="cuda", compute_type="float16")
    for wav_name, out_name in JOBS:
        wav = AUDIO / wav_name
        if not wav.exists():
            continue
        out = ROOT / out_name
        if out.exists() and out.stat().st_size > 100:
            print("skip", out_name, flush=True)
            continue
        t0 = time.time()
        segments, info = model.transcribe(str(wav), language="zh", vad_filter=True, beam_size=5)
        rows = []
        for s in segments:
            text = (s.text or "").strip()
            if text and s.end > s.start:
                rows.append({"start": round(float(s.start), 2), "end": round(float(s.end), 2), "text": text})
        out.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
        print(wav_name, "segments", len(rows), "took", round(time.time() - t0, 1), "s", flush=True)


if __name__ == "__main__":
    main()
