#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""为新增剧情卡生成语音：派蒙 GPT，旅行者 CosyVoice，逐句质检。"""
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
import pcm26_gptsovits as G  # noqa: E402

OUT = ROOT / "build" / "story_voice"
wm = WhisperModel(r"D:\pcm2026-tts\faster-whisper-large-v3", device="cuda", compute_type="float16")
norm = lambda s: re.sub(r"[^\u4e00-\u9fff]", "", s)


def score(b: bytes, text: str) -> float:
    tmp = ROOT / "build" / "_sv.wav"
    tmp.write_bytes(b)
    segs, _ = wm.transcribe(str(tmp), language="zh", vad_filter=True, beam_size=5)
    return difflib.SequenceMatcher(None, norm(text), norm("".join(s.text for s in segs))).ratio()


def cv(text: str) -> bytes | None:
    try:
        req = urllib.request.Request("http://127.0.0.1:8978/tts",
                                     data=json.dumps({"text": text, "speaker": 1}).encode("utf-8"),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=600) as r:
            return r.read()
    except Exception:
        return None


def pcm_synth(text: str):
    best = None
    for temp, top_p in ((0.7, 0.8), (0.5, 0.9), (0.9, 0.8)):
        v = G.VOICES[0]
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


def dur(b: bytes) -> float:
    with wave.open(io.BytesIO(b), "rb") as wf:
        return wf.getnframes() / wf.getframerate()


def main():
    mf = OUT / "manifest.json"
    man = json.loads(mf.read_text(encoding="utf-8"))
    todo = []
    for t in S.TEMPLATES:
        q = str(t.get("q", "")).strip()
        if q and q not in man:
            todo.append((q, 0))
        for o in t.get("options", []):
            txt = str(o.get("text", "")).strip()
            if txt and txt not in man:
                todo.append((txt, 1))
    print("todo", len(todo), flush=True)
    for text, spk in todo:
        if spk == 0:
            r = pcm_synth(text)
            if r is None:
                print("FAIL p", text[:14], flush=True)
                continue
            s, b = r
            rel = f"nq_{hashlib.md5(text.encode()).hexdigest()[:12]}.wav"
        else:
            best = None
            for _ in range(3):
                b = cv(text)
                if b is None:
                    continue
                d = dur(b)
                if d < 0.7 or d > 9:
                    continue
                sc = score(b, text)
                if best is None or sc > best[0]:
                    best = (sc, b)
                if sc >= 0.95:
                    break
            if best is None:
                print("FAIL t", text[:14], flush=True)
                continue
            s, b = best
            rel = f"nt_{hashlib.md5(text.encode()).hexdigest()[:12]}.wav"
        (OUT / rel).write_bytes(b)
        man[text] = {"file": rel, "speaker": "paimon" if spk == 0 else "traveler"}
        print(f"{s:.2f} {'P' if spk==0 else 'T'} {text[:16]}", flush=True)
    mf.write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
    print("total", len(man), flush=True)


if __name__ == "__main__":
    main()
