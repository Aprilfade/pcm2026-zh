#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用训练好的 GPT-SoVITS 批量生成剧情语音包（本地 wav + manifest）。"""
from __future__ import annotations

import hashlib
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
OUT = ROOT / "build" / "story_voice"
API = "http://127.0.0.1:9880"
GS = Path(r"D:\pcm2026-tts\GPT-SoVITS")

sys.path.insert(0, str(ROOT / "tools"))
import pcm26_story as S  # noqa: E402

VOICES = {
    "paimon": {
        "gpt": GS / "logs/paimon/weights/paimon-e20.ckpt",
        "sovits": GS / "logs/paimon/weights/paimon_e14_s420.pth",
        "ref": ROOT / "build/voice_pack/paimon7_0138.wav",
        "prompt": "只要五百摩拉,相比刚才那个简直太实惠了,下面也有很多好评。",
    },
    "traveler": {
        "gpt": GS / "logs/traveler/weights/traveler-e24.ckpt",
        "sovits": GS / "logs/traveler/weights/traveler_e18_s324.pth",
        "ref": GS / "dataset/traveler/audio/0000.wav",
        "prompt": "双月之子是一个重新月神的组织",
    },
}


def get(url: str, data: bytes | None = None, timeout: float = 300) -> bytes:
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def switch(voice: dict) -> None:
    for name, path in (("gpt", voice["gpt"]), ("sovits", voice["sovits"])):
        url = API + f"/set_{name}_weights?weights_path=" + urllib.parse.quote(str(path))
        try:
            get(url)
        except Exception as e:
            body = ""
            try:
                body = e.read().decode("utf-8", "replace")[:300]
            except Exception:
                pass
            print("switch fail", name, path, e, body, flush=True)


def synth(text: str, voice: dict) -> bytes:
    payload = {
        "text": text, "text_lang": "zh",
        "ref_audio_path": str(voice["ref"]),
        "prompt_text": voice["prompt"], "prompt_lang": "zh",
        "text_split_method": "cut5", "media_type": "wav",
        "streaming_mode": False, "speed_factor": 1.0,
    }
    return get(API + "/tts", json.dumps(payload).encode("utf-8"))


def collect() -> list:
    lines = []
    for t in S.TEMPLATES:
        q = str(t.get("q", "")).strip()
        if q:
            lines.append((q, "paimon"))
        for o in t.get("options", []):
            txt = str(o.get("text", "")).strip()
            if txt:
                lines.append((txt, "traveler"))
    for f in S.FOLLOWUPS:
        for key in ("text", "q", "title"):
            txt = str(f.get(key, "")).strip() if isinstance(f, dict) else ""
            if txt:
                lines.append((txt, "paimon"))
    seen = set()
    out = []
    for txt, spk in lines:
        if txt and txt not in seen:
            seen.add(txt)
            out.append((txt, spk))
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    items = collect()
    print("lines", len(items), flush=True)
    manifest = {}
    mf = OUT / "manifest.json"
    if mf.exists():
        manifest = json.loads(mf.read_text(encoding="utf-8"))
    by_voice = {}
    for txt, spk in items:
        by_voice.setdefault(spk, []).append(txt)
    for spk, texts in by_voice.items():
        voice = VOICES[spk]
        print("voice", spk, len(texts), flush=True)
        switch(voice)
        for i, txt in enumerate(texts):
            key = hashlib.md5((spk + "|" + txt).encode("utf-8")).hexdigest()[:16]
            rel = f"{spk}_{key}.wav"
            dst = OUT / rel
            if dst.exists() and dst.stat().st_size > 1000:
                manifest[txt] = {"file": rel, "speaker": spk}
                continue
            try:
                wav = synth(txt, voice)
            except Exception as e:
                print("FAIL", txt[:20], e, flush=True)
                continue
            if not wav.startswith(b"RIFF"):
                print("BAD", txt[:20], flush=True)
                continue
            dst.write_bytes(wav)
            manifest[txt] = {"file": rel, "speaker": spk}
            if (i + 1) % 5 == 0:
                print(f"{i+1}/{len(texts)}", flush=True)
    mf.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    print("done", len(manifest), "/", len(items), flush=True)


if __name__ == "__main__":
    main()
