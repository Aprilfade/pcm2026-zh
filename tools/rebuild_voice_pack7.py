#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用 7 段视频的 Whisper 转写重建语音库（切句 + 分说话人）。"""
from __future__ import annotations

import json
import wave
from pathlib import Path

import numpy as np
from sklearn.cluster import KMeans

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
AUDIO = Path(r"D:\pcm2026-tts\audio")
OUT = ROOT / "build" / "voice_pack"

SOURCES = [
    ("m1", "m1.wav", "m1_whisper.json"),
    ("m2", "m2.wav", "m2_whisper.json"),
    ("m3", "m3.wav", "m3_whisper.json"),
    ("m4", "m4.wav", "m4_whisper.json"),
    ("m5", "m5.wav", "m5_whisper.json"),
    ("paimon6", "paimon6.wav", "paimon6_whisper.json"),
    ("paimon7", "paimon7.wav", "paimon7_whisper.json"),
]
SR = 16000


def load_wav(p: Path):
    wf = wave.open(str(p), "rb")
    return np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0, wf.getframerate()


def f0_med(x, a, b):
    seg = x[int(a * SR):int(b * SR)]
    if len(seg) < SR // 40:
        return 0.0
    fr, hop = int(0.04 * SR), int(0.02 * SR)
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


def save(path: Path, x: np.ndarray):
    y = np.clip(x, -1, 1)
    peak = float(np.max(np.abs(y))) or 1.0
    pcm = (y / peak * 0.89 * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.wav"):
        old.unlink()
    items = []
    for tag, wav_name, json_name in SOURCES:
        jp = Path(r"D:\pcm2026-tts") / json_name
        wp = AUDIO / wav_name
        if not jp.exists() or not wp.exists():
            print("skip", tag, flush=True)
            continue
        rows = json.loads(jp.read_text(encoding="utf-8"))
        x, _ = load_wav(wp)
        n = 0
        for r in rows:
            a, b = float(r["start"]), float(r["end"])
            text = str(r.get("text", "")).strip()
            if not text or b - a < 0.8 or b - a > 15:
                continue
            clip = x[max(0, int((a - 0.1) * SR)):min(len(x), int((b + 0.2) * SR))]
            if len(clip) < int(0.6 * SR):
                continue
            f0 = f0_med(x, a, b)
            if not (70 < f0 < 420):
                continue
            n += 1
            fn = f"{tag}_{n:04d}.wav"
            save(OUT / fn, clip)
            items.append({"file": fn, "text": text, "start": round(a, 2), "end": round(b, 2),
                          "dur": round(b - a, 2), "f0": round(f0, 1), "src": tag})
        print(tag, "clips", n, flush=True)
    f0 = np.array([i["f0"] for i in items], dtype=np.float32).reshape(-1, 1)
    km = KMeans(n_clusters=2, n_init=10, random_state=0).fit(f0)
    means = [float(f0[km.labels_ == k].mean()) for k in range(2)]
    paimon_k = int(np.argmax(means))
    for it, lab in zip(items, km.labels_):
        t = it["text"]
        if "派蒙" in t:
            it["speaker"] = "traveler"
        elif "旅行者" in t:
            it["speaker"] = "paimon"
        else:
            it["speaker"] = "paimon" if int(lab) == paimon_k else "traveler"
    manifest = {"threshold": round(float((means[0] + means[1]) / 2), 1), "count": len(items),
                "items": items}
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    from collections import Counter
    c = Counter(i["speaker"] for i in items)
    secs = {s: round(sum(i["dur"] for i in items if i["speaker"] == s)) for s in ("paimon", "traveler")}
    print("total", len(items), c, secs, "f0 means", means, flush=True)


if __name__ == "__main__":
    main()
