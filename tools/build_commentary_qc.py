#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""带 ASR 质检的解说语音包生成：多参数重试，取识别相似度最高的一条。"""
from __future__ import annotations

import io
import json
import re
import sys
import urllib.request
import wave
from pathlib import Path

import numpy as np
import torch
from transformers import WhisperForConditionalGeneration, WhisperProcessor

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
OUT = ROOT / "build" / "commentary_voice"
sys.path.insert(0, str(ROOT / "tools"))

import pcm26_gptsovits as G  # noqa: E402

WHISPER = Path(r"D:\pcm2026-tts\whisper-large-v3")


def transcribe(model, proc, wav_bytes: bytes) -> str:
    with wave.open(io.BytesIO(wav_bytes), "rb") as wf:
        sr = wf.getframerate()
        x = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    x = np.interp(np.arange(0, len(x), sr / 16000), np.arange(len(x)), x).astype(np.float32)
    feats = proc(x, sampling_rate=16000, return_tensors="pt").input_features
    with torch.no_grad():
        ids = model.generate(feats, language="zh", task="transcribe", max_new_tokens=64)
    return proc.batch_decode(ids, skip_special_tokens=True)[0]


def sim(a: str, b: str) -> float:
    import difflib
    a = re.sub(r"[^\u4e00-\u9fff]", "", a)
    b = re.sub(r"[^\u4e00-\u9fff]", "", b)
    return difflib.SequenceMatcher(None, a, b).ratio()


def synth_once(text: str, temperature: float, top_p: float) -> bytes | None:
    v = G.VOICES[0]
    payload = {
        "text": text, "text_lang": "zh",
        "ref_audio_path": str(v["ref"]), "prompt_text": v["prompt"], "prompt_lang": "zh",
        "text_split_method": "cut5", "media_type": "wav", "streaming_mode": False,
        "speed_factor": 1.0, "temperature": temperature, "top_p": top_p, "top_k": 15,
    }
    try:
        req = urllib.request.Request(
            G.API + "/tts", data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=300) as r:
            data = r.read()
    except Exception:
        return None
    if not data.startswith(b"RIFF"):
        return None
    return G._clean_wav(data, text)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    src = (ROOT / "tools" / "pcm2026_race_hud.py").read_text(encoding="utf-8")
    raw = re.findall(r'lines\.append\("(派蒙：[^"]+)"\)', src)
    texts = []
    for r in raw:
        t = r.replace("派蒙：", "").strip()
        if t and t not in texts:
            texts.append(t)
    print("lines", len(texts), flush=True)
    model = WhisperForConditionalGeneration.from_pretrained(str(WHISPER), torch_dtype=torch.float32, low_cpu_mem_usage=True)
    proc = WhisperProcessor.from_pretrained(str(WHISPER))
    manifest = {}
    params = [(0.7, 0.8), (0.5, 0.9), (0.9, 0.8), (0.3, 0.9), (0.6, 0.7)]
    for text in texts:
        best = None
        for temp, top_p in params:
            data = synth_once(text, temp, top_p)
            if data is None:
                continue
            with wave.open(io.BytesIO(data), "rb") as wf:
                dur = wf.getnframes() / wf.getframerate()
            asr = transcribe(model, proc, data)
            s = sim(text, asr)
            cand = (s, dur, temp, data, asr)
            if best is None or s > best[0] or (s == best[0] and abs(dur - best[1]) < abs(dur - best[1])):
                best = cand
            if s >= 0.90:
                break
        if best is None:
            print("FAIL", text[:14], flush=True)
            continue
        s, dur, temp, data, asr = best
        key = __import__("hashlib").md5(text.encode("utf-8")).hexdigest()[:16]
        rel = f"cm_{key}.wav"
        (OUT / rel).write_bytes(data)
        manifest[text] = {"file": rel}
        print(f"{s:.2f} {dur:4.1f}s t={temp} | {text[:14]} -> {asr[:22]}", flush=True)
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    print("done", len(manifest), flush=True)


if __name__ == "__main__":
    main()
