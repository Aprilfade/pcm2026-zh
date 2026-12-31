#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CosyVoice 长对话：按分句合成 + 每句 ASR 质检，避免长句跑偏。"""
from __future__ import annotations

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
OUT = ROOT / "build" / "dialogue_cosy"
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / "tools"))
import make_dialogue as D  # noqa: E402

API = "http://127.0.0.1:8978"
wm = WhisperModel(r"D:\pcm2026-tts\faster-whisper-large-v3", device="cuda", compute_type="float16")
norm = lambda s: re.sub(r"[^\u4e00-\u9fff]", "", s)


def synth(text: str, spk: int) -> bytes | None:
    try:
        req = urllib.request.Request(API + "/tts", data=json.dumps({"text": text, "speaker": spk}).encode("utf-8"),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=600) as r:
            return r.read()
    except Exception:
        return None


def read_bytes(b: bytes):
    with wave.open(io.BytesIO(b), "rb") as wf:
        sr = wf.getframerate()
        x = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    return sr, x


def score(b: bytes, text: str) -> float:
    tmp = ROOT / "build" / "_dlg.wav"
    tmp.write_bytes(b)
    segs, _ = wm.transcribe(str(tmp), language="zh", vad_filter=True, beam_size=5)
    asr = "".join(s.text for s in segs)
    return difflib.SequenceMatcher(None, norm(text), norm(asr)).ratio()


def clauses(text: str):
    parts = [p for p in re.split(r"[，。！？、；：,]", text) if len(norm(p)) >= 2]
    return parts or [text]


def synth_clause(text: str, spk: int):
    best = None
    for _ in range(3):
        b = synth(text, spk)
        if b is None:
            continue
        sr, x = read_bytes(b)
        d = len(x) / sr
        if d < 0.5 or d > 8:
            continue
        s = score(b, text)
        if best is None or s > best[0]:
            best = (s, x, sr, d)
        if s >= 0.95:
            break
    return best


def main():
    parts = []
    sr0 = None
    for i, (spk, text) in enumerate(D.LINES, 1):
        chunks = []
        sr = None
        min_score = 1.0
        for c in clauses(text):
            r = synth_clause(c, spk)
            if r is None:
                continue
            s, x, sr, d = r
            min_score = min(min_score, s)
            chunks.append(x)
        if not chunks:
            print("FAIL", text, flush=True)
            continue
        gap = np.zeros(int(0.12 * sr), dtype=np.float32)
        seq = []
        for x in chunks:
            seq.append(x); seq.append(gap)
        y = np.concatenate(seq)
        if sr0 is None:
            sr0 = sr
        parts.append(y)
        name = f"{i:02d}_{'派蒙' if spk == 0 else '旅行者'}.wav"
        with wave.open(str(OUT / name), "wb") as wf:
            wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
            wf.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes())
        print(f"{i:02d} min={min_score:.2f} {len(y)/sr:4.1f}s {text[:18]}", flush=True)
    if not parts or sr0 is None:
        print("no audio", flush=True)
        return
    gap = np.zeros(int(0.4 * sr0), dtype=np.float32)
    seq = []
    for x in parts:
        seq.append(x); seq.append(gap)
    y = np.concatenate(seq)
    y = y / (float(np.max(np.abs(y))) or 1.0) * 0.95
    out = OUT / "dialogue_cosy.wav"
    with wave.open(str(out), "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr0)
        wf.writeframes((y * 32767).astype(np.int16).tobytes())
    print("total", round(len(y) / sr0, 1), "s ->", out, flush=True)


if __name__ == "__main__":
    main()
