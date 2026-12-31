#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CosyVoice2 本地克隆语音服务（在 .venv-cv310 里运行）。

POST /tts {"text": "...", "speaker": 0|1} → wav
GET  /health
"""
from __future__ import annotations
import sys as _sys, os as _os
_log = open(r"D:\Desktop\work\pcm2026-汉化\build\cosyvoice_boot.log", "a", encoding="utf-8", buffering=1)
_sys.stdout = _log; _sys.stderr = _log
print("=== boot ===")

import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
MODEL = Path(r"D:\pcm2026-tts\CosyVoice2-0.5B")
CVROOT = Path(r"D:\pcm2026-tts\CosyVoice-main")
CACHE = ROOT / "build" / "tts_cache_cv"
PORT = int(os.environ.get("COSY_PORT", "8978"))

sys.path.insert(0, str(CVROOT))
sys.path.insert(0, str(CVROOT / "third_party" / "Matcha-TTS"))

SPEAKERS = [
    {
        "name": "paimon",
        "wav": str(ROOT / "build" / "voice_pack" / "m2_0099.wav"),
        "text": "说起来,在稻妻的祭典上,大家都有佩戴面具的传统呢",
    },
    {
        "name": "traveler",
        "wav": str(ROOT / "build" / "voice_pack" / "m2_0063.wav"),
        "text": "那么,之前派蒙说要写的少女派蒙的快乐,刚好可以拿去投稿啦",
    },
]

_model = None
_lock = threading.Lock()


def get_model():
    global _model
    with _lock:
        if _model is None:
            from cosyvoice.cli.cosyvoice import CosyVoice2
            _model = CosyVoice2(str(MODEL), load_jit=False, load_trt=False, load_vllm=False, fp16=True)
    return _model


def synth(text: str, speaker: int) -> bytes:
    import torchaudio
    cv = get_model()
    spk = SPEAKERS[max(0, min(speaker, len(SPEAKERS) - 1))]
    import hashlib
    key = int(hashlib.md5(f"{text}|{speaker}".encode("utf-8")).hexdigest()[:16], 16)
    out = CACHE / f"{key:x}.wav"
    CACHE.mkdir(parents=True, exist_ok=True)
    if not out.exists():
        chunks = list(cv.inference_zero_shot(text, spk["text"], spk["wav"], stream=False))
        if not chunks:
            raise RuntimeError("empty result")
        torchaudio.save(str(out), chunks[0]["tts_speech"], cv.sample_rate, encoding="PCM_S", bits_per_sample=16)
    return out.read_bytes()


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/health"):
            body = json.dumps({"ok": True, "loaded": _model is not None,
                               "speakers": [s["name"] for s in SPEAKERS]},
                              ensure_ascii=False).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_response(404); self.end_headers()

    def do_POST(self):
        if not self.path.startswith("/tts"):
            self.send_response(404); self.end_headers(); return
        try:
            n = int(self.headers.get("Content-Length", "0") or 0)
            data = json.loads(self.rfile.read(n).decode("utf-8", "replace") or "{}")
            text = str(data.get("text", ""))[:200]
            speaker = int(data.get("speaker", 0) or 0)
            if not text.strip():
                raise RuntimeError("empty text")
            wav = synth(text, speaker)
            self.send_response(200)
            self.send_header("Content-Type", "audio/wav")
            self.send_header("Content-Length", str(len(wav)))
            self.end_headers()
            self.wfile.write(wav)
        except Exception as e:
            body = json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False).encode()
            self.send_response(500)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(body)

    def log_message(self, *args):
        pass


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    print("loading CosyVoice2...", flush=True)
    t = time.time()
    get_model()
    print(f"ready in {time.time()-t:.1f}s, speakers {[s['name'] for s in SPEAKERS]}", flush=True)
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"listening on {PORT}", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()