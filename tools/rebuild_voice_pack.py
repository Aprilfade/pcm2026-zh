#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用 Whisper 的时间戳重建语音库（准确文本 + 说话人判定）。"""
from __future__ import annotations

import json
import wave
from pathlib import Path

import numpy as np

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
AUDIO = Path(r"D:\pcm2026-tts\audio")
OUT = ROOT / "build" / "voice_pack"
SR = 16000


def load_wav(path: Path):
    wf = wave.open(str(path), "rb")
    return np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0, wf.getframerate()


def median_f0(x: np.ndarray, a: float, b: float) -> float:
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


def save_wav(path: Path, x: np.ndarray):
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
    for name in ("paimon6", "paimon7"):
        seg_file = Path(r"D:\pcm2026-tts") / f"{name}_whisper.json"
        if not seg_file.exists():
            continue
        rows = json.loads(seg_file.read_text(encoding="utf-8"))
        x, _ = load_wav(AUDIO / f"{name}.wav")
        n = 0
        for r in rows:
            a, b = float(r["start"]), float(r["end"])
            text = str(r.get("text", "")).strip()
            if not text or b - a < 0.8 or b - a > 20:
                continue
            clip = x[max(0, int((a - 0.12) * SR)):min(len(x), int((b + 0.2) * SR))]
            if len(clip) < int(0.6 * SR):
                continue
            n += 1
            fn = f"{name}_{n:04d}.wav"
            save_wav(OUT / fn, clip)
            items.append({"file": fn, "text": text, "start": round(a, 2), "end": round(b, 2),
                          "dur": round(b - a, 2), "f0": round(median_f0(x, a, b), 1), "src": name})
        print(name, "clips", n, flush=True)

    # 说话人：文本线索优先，其次按音高聚类
    f0s = np.array([i["f0"] for i in items if i["f0"] > 0], dtype=np.float32)
    thr = float((np.percentile(f0s, 25) + np.percentile(f0s, 75)) / 2) if len(f0s) else 260.0
    for it in items:
        t = it["text"]
        if "派蒙" in t:
            it["speaker"] = "traveler"
        elif "旅行者" in t:
            it["speaker"] = "paimon"
        else:
            it["speaker"] = "paimon" if it["f0"] >= thr else "traveler"
    manifest = {"threshold": round(thr, 1), "count": len(items),
                "speakers": {s: sum(1 for i in items if i["speaker"] == s) for s in ("paimon", "traveler")},
                "items": items}
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    print("done", manifest["count"], manifest["speakers"], "thr", thr, flush=True)
    for it in items[:6]:
        print(" ", it["speaker"], it["dur"], it["text"][:20], flush=True)


if __name__ == "__main__":
    main()
