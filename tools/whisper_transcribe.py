#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用 Whisper large-v3（本地）转写派蒙/旅行者语音，输出带时间戳的句子。"""
from __future__ import annotations

import json
import wave
from pathlib import Path

import numpy as np
import torch
from transformers import WhisperForConditionalGeneration, WhisperProcessor, pipeline

MODEL = Path(r"D:\pcm2026-tts\whisper-large-v3")
AUDIO = Path(r"D:\pcm2026-tts\audio")


def load(path: Path) -> np.ndarray:
    wf = wave.open(str(path), "rb")
    assert wf.getframerate() == 16000 and wf.getnchannels() == 1
    x = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    return x


def main():
    device = 0 if torch.cuda.is_available() else -1
    dtype = torch.float16 if device == 0 else torch.float32
    print("loading whisper...", flush=True)
    model = WhisperForConditionalGeneration.from_pretrained(
        str(MODEL), torch_dtype=dtype, low_cpu_mem_usage=True,
    )
    processor = WhisperProcessor.from_pretrained(str(MODEL))
    asr = pipeline(
        "automatic-speech-recognition",
        model=model, tokenizer=processor.tokenizer,
        feature_extractor=processor.feature_extractor,
        chunk_length_s=30, stride_length_s=5,
        device=device, torch_dtype=dtype,
    )
    for name in ("paimon6.wav", "paimon7.wav"):
        p = AUDIO / name
        if not p.exists():
            continue
        print("transcribing", name, flush=True)
        x = load(p)
        out = asr(x, return_timestamps=True, generate_kwargs={"language": "zh", "task": "transcribe"})
        chunks = out.get("chunks") or []
        rows = []
        for c in chunks:
            ts = c.get("timestamp") or (0, 0)
            a = float(ts[0] or 0)
            b = float(ts[1] if ts[1] is not None else a + 2)
            text = (c.get("text") or "").strip()
            if text and b > a:
                rows.append({"start": round(a, 2), "end": round(b, 2), "text": text})
        dst = Path(r"D:\pcm2026-tts") / (name.replace(".wav", "_whisper.json"))
        dst.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
        print(name, "segments", len(rows), flush=True)
        for r in rows[:5]:
            print("  ", r, flush=True)


if __name__ == "__main__":
    main()
