#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用最新派蒙模型 + ASR 质检重生成剧情(派蒙)和解说语音包。"""
from __future__ import annotations

import hashlib
import io
import json
import re
import sys
import urllib.request
import wave
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
sys.path.insert(0, str(ROOT / "tools"))
import pcm26_gptsovits as G  # noqa: E402
import pcm26_story as S  # noqa: E402

ATTEMPTS = [(0.7, 0.8), (0.5, 0.9), (0.9, 0.8), (0.3, 0.9)]
model = WhisperModel(r"D:\pcm2026-tts\faster-whisper-large-v3", device="cuda", compute_type="float16")


def norm(s: str) -> str:
    return re.sub(r"[^\u4e00-\u9fff]", "", s)


def score(wav: bytes, text: str) -> tuple:
    import difflib
    with wave.open(io.BytesIO(wav), "rb") as wf:
        tmp = ROOT / "build" / "_qc.wav"
        tmp.write_bytes(wav)
    segs, _ = model.transcribe(str(tmp), language="zh", vad_filter=True, beam_size=5)
    asr = "".join(s.text for s in segs)
    return difflib.SequenceMatcher(None, norm(text), norm(asr)).ratio(), norm(asr)


def synth_attempt(text: str, temperature: float, top_p: float) -> bytes | None:
    v = G.VOICES[0]
    payload = {
        "text": text, "text_lang": "zh",
        "ref_audio_path": str(v["ref"]), "prompt_text": v["prompt"], "prompt_lang": "zh",
        "text_split_method": "cut5", "media_type": "wav", "streaming_mode": False,
        "speed_factor": 1.0, "temperature": temperature, "top_p": top_p, "top_k": 15,
    }
    try:
        req = urllib.request.Request(G.API + "/tts", data=json.dumps(payload).encode("utf-8"),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=300) as r:
            data = r.read()
    except Exception:
        return None
    if not data.startswith(b"RIFF"):
        return None
    return G._clean_wav(data, text)


def best(text: str):
    out = None
    for temp, top_p in ATTEMPTS:
        wav = synth_attempt(text, temp, top_p)
        if wav is None:
            continue
        s, asr = score(wav, text)
        if out is None or s > out[0]:
            out = (s, wav, asr, temp)
        if s >= 0.98:
            break
    return out


def main():
    story_dir = ROOT / "build" / "story_voice"
    cm_dir = ROOT / "build" / "commentary_voice"
    story_mf = story_dir / "manifest.json"
    cm_mf = cm_dir / "manifest.json"
    story = json.loads(story_mf.read_text(encoding="utf-8")) if story_mf.exists() else {}
    cm = json.loads(cm_mf.read_text(encoding="utf-8")) if cm_mf.exists() else {}
    texts = [str(t.get("q", "")).strip() for t in S.TEMPLATES if t.get("q")]
    src = (ROOT / "tools" / "pcm2026_race_hud.py").read_text(encoding="utf-8")
    for r in re.findall(r'lines\.append\("(派蒙：[^"]+)"\)', src):
        t = r.replace("派蒙：", "").strip()
        if t and t not in texts:
            texts.append(t)
    print("texts", len(texts), flush=True)
    for text in texts:
        res = best(text)
        if res is None:
            print("FAIL", text[:14], flush=True)
            continue
        s, wav, asr, temp = res
        key = hashlib.md5(("qc|" + text).encode("utf-8")).hexdigest()[:16]
        if text in [str(t.get("q", "")) for t in S.TEMPLATES]:
            rel = f"pq_{key}.wav"
            (story_dir / rel).write_bytes(wav)
            story[text] = {"file": rel, "speaker": "paimon"}
        else:
            rel = f"cq_{key}.wav"
            (cm_dir / rel).write_bytes(wav)
            cm[text] = {"file": rel}
        print(f"{s:.2f} t={temp} {text[:16]} -> {asr[:20]}", flush=True)
    story_mf.write_text(json.dumps(story, ensure_ascii=False, indent=1), encoding="utf-8")
    cm_mf.write_text(json.dumps(cm, ensure_ascii=False, indent=1), encoding="utf-8")
    print("done", flush=True)


if __name__ == "__main__":
    main()
