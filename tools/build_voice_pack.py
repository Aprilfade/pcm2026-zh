#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把派蒙/旅行者语音视频切成短句，按音高区分说话人，生成语音库。"""
from __future__ import annotations

import json
import wave
from pathlib import Path

import numpy as np
import vosk

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
AUDIO = Path(r"D:\pcm2026-tts\audio")
OUT = ROOT / "build" / "voice_pack"
MODEL = r"D:\pcm_voice\model"
SR = 16000


def load_wav(path: Path):
    wf = wave.open(str(path), "rb")
    sr = wf.getframerate()
    x = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    return x, sr


def transcribe(x: np.ndarray):
    m = vosk.Model(MODEL)
    rec = vosk.KaldiRecognizer(m, SR)
    rec.SetWords(True)
    words = []
    step = SR  # 1 秒
    for i in range(0, len(x), step):
        chunk = (x[i:i + step] * 32767).astype(np.int16).tobytes()
        if rec.AcceptWaveform(chunk):
            words += json.loads(rec.Result()).get("result", [])
    words += json.loads(rec.FinalResult()).get("result", [])
    return words


def median_f0(x: np.ndarray, a: float, b: float) -> float:
    seg = x[int(a * SR):int(b * SR)]
    if len(seg) < SR // 20:
        return 0.0
    fr = int(0.04 * SR)
    hop = int(0.02 * SR)
    vals = []
    for i in range(0, max(0, len(seg) - fr), hop):
        w = seg[i:i + fr]
        if np.sqrt(np.mean(w * w)) < 0.012:
            continue
        w = w - w.mean()
        ac = np.correlate(w, w, "full")[fr - 1:]
        lo, hi = int(SR / 400), int(SR / 80)
        if hi >= len(ac):
            continue
        p = lo + int(np.argmax(ac[lo:hi]))
        if p > 0:
            vals.append(SR / p)
    return float(np.median(vals)) if vals else 0.0


def trim(seg: np.ndarray, thresh: float = 0.01) -> np.ndarray:
    idx = np.where(np.abs(seg) > thresh)[0]
    if len(idx) == 0:
        return seg[:0]
    a = max(0, idx[0] - int(0.05 * SR))
    b = min(len(seg), idx[-1] + int(0.15 * SR))
    return seg[a:b]


def save_wav(path: Path, x: np.ndarray, sr: int = SR):
    y = np.clip(x, -1, 1)
    peak = float(np.max(np.abs(y))) or 1.0
    y = y / peak * 0.89
    pcm = (y * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    items = []
    for src in ("paimon6.wav", "paimon7.wav"):
        p = AUDIO / src
        if not p.exists():
            continue
        print("loading", src, flush=True)
        x, sr = load_wav(p)
        print("transcribing", src, flush=True)
        words = transcribe(x)
        print("words", len(words), flush=True)
        segs = []
        cur = []
        for w in words:
            if cur and w["start"] - cur[-1]["end"] > 0.55:
                segs.append(cur)
                cur = []
            cur.append(w)
        if cur:
            segs.append(cur)
        n = 0
        for s in segs:
            a, b = float(s[0]["start"]), float(s[-1]["end"])
            dur = b - a
            if dur < 0.7 or dur > 18:
                continue
            clip = trim(x[int(a * SR):int(b * SR)])
            if len(clip) < int(0.5 * SR):
                continue
            f0 = median_f0(x, a, b)
            if not (70 < f0 < 420):
                continue
            n += 1
            name = f"{src.split('.')[0]}_{n:04d}.wav"
            save_wav(OUT / name, clip)
            items.append({
                "file": name, "text": "".join(w["word"] for w in s),
                "start": round(a, 2), "end": round(b, 2),
                "dur": round(dur, 2), "f0": round(f0, 1), "src": src,
            })
        print(src, "clips", n, flush=True)

    f0s = np.array([it["f0"] for it in items], dtype=np.float32)
    lo, hi = np.percentile(f0s, [25, 75])
    thr = float((lo + hi) / 2)
    for it in items:
        it["speaker"] = "paimon" if it["f0"] >= thr else "traveler"
    manifest = {"threshold": round(thr, 1), "count": len(items), "items": items}
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    print("speakers:", {s: sum(1 for i in items if i["speaker"] == s) for s in ("paimon", "traveler")}, flush=True)
    print("threshold", thr, flush=True)


if __name__ == "__main__":
    main()
