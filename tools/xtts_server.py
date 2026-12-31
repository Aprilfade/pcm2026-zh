#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""XTTS-v2 本地语音克隆服务（在 .venv-tts 里运行）。

POST /tts  {"text": "...", "speaker": 0}
→ 返回 16-bit PCM wav 字节
GET  /health → {"ok": true, "gpu": true, "speakers": [...]}
"""
from __future__ import annotations

import io
import json
import os
import sys
import threading
import time
import wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
REF_DIR = Path(r"D:\pcm2026-tts\ref")
MODEL_DIR = Path(r"D:\pcm2026-tts\xtts_model")
CACHE = ROOT / "build" / "tts_cache"
PORT = 8977

os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")
os.environ.setdefault("HF_HOME", r"D:\pcm2026-tts\hf")
os.environ.setdefault("TORCH_HOME", r"D:\pcm2026-tts\torch")

# 参考音色：文件名即音色名
SPEAKERS = []
for p in sorted(REF_DIR.glob("*.wav")):
    SPEAKERS.append({"name": p.stem, "path": str(p)})

_model = None
_model_lock = threading.Lock()


def get_model():
    global _model
    with _model_lock:
        if _model is None:
            from TTS.api import TTS
            _model = TTS(model_path=str(MODEL_DIR),
                         config_path=str(MODEL_DIR / "config.json"), gpu=True)
    return _model


def synth(text: str, speaker: int = 0) -> bytes:
    api = get_model()
    spk = SPEAKERS[max(0, min(speaker, len(SPEAKERS) - 1))] if SPEAKERS else None
    if spk is None:
        raise RuntimeError("没有参考音频")
    out = CACHE / f"{abs(hash((text, speaker))) & 0xFFFFFFFFFFFFFFFF:x}.wav"
    CACHE.mkdir(parents=True, exist_ok=True)
    if not out.exists():
        api.tts_to_file(text=text, speaker_wav=spk["path"], language="zh-cn", file_path=str(out))
    return out.read_bytes()


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/health"):
            body = json.dumps({
                "ok": True, "gpu": True, "speakers": SPEAKERS,
                "loaded": _model is not None,
            }, ensure_ascii=False).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_response(404)
        self.end_headers()

    def do_POST(self):
        if not self.path.startswith("/tts"):
            self.send_response(404)
            self.end_headers()
            return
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
    print(f"speakers: {[s['name'] for s in SPEAKERS]}", flush=True)
    print("loading model...", flush=True)
    t = time.time()
    try:
        get_model()
        print(f"model ready in {time.time()-t:.1f}s", flush=True)
    except Exception as e:
        print("model load failed:", e, flush=True)
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"listening on {PORT}", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
