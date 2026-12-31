#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""派蒙克隆语音客户端：调用本地 XTTS 服务合成，然后用 Windows 播放。"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import threading
import time
import urllib.request
import winsound
from pathlib import Path

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
TTS_PY = ROOT / ".venv-tts" / "Scripts" / "python.exe"
TTS_PY310 = ROOT / ".venv-cv310" / "Scripts" / "python.exe"
SERVER = ROOT / "tools" / "xtts_server.py"
SERVER_CV = ROOT / "tools" / "cosyvoice_server.py"
CACHE = ROOT / "build" / "tts_cache"
PORT = 8977
PORT_CV = 8978
_lock = threading.Lock()
_starting = False


def _port_alive(port: int, timeout: float = 1.5) -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8", "replace")).get("ok", False)
    except Exception:
        return False


def active_port() -> int:
    for p in range(PORT_CV, PORT_CV + 10):
        if _port_alive(p):
            return p
    return 0


def _health(timeout: float = 1.5) -> bool:
    return bool(active_port())


def start_server() -> bool:
    global _starting
    with _lock:
        if _health():
            return True
        if _starting:
            return False
        _starting = True
    try:
        env = dict(os.environ)
        env["HF_ENDPOINT"] = "https://hf-mirror.com"
        env["HF_HOME"] = r"D:\pcm2026-tts\hf"
        env["TORCH_HOME"] = r"D:\pcm2026-tts\torch"
        import socket
        port = PORT_CV
        for p in range(PORT_CV, PORT_CV + 10):
            s = socket.socket()
            try:
                s.bind(("127.0.0.1", p))
                port = p
                break
            except OSError:
                continue
            finally:
                s.close()
        env["COSY_PORT"] = str(port)
        if not TTS_PY310.exists():
            return False
        subprocess.Popen(
            [str(TTS_PY310), "-u", str(SERVER_CV)],
            cwd=r"D:\pcm2026-tts\CosyVoice-main", env=env,
            creationflags=0x08000000,
            stdout=open(ROOT / "build" / "cosyvoice_server.log", "ab"),
            stderr=subprocess.STDOUT,
        )
        return True
    except Exception:
        return False
    finally:
        _starting = False


def stop_server() -> bool:
    try:
        import subprocess
        out = subprocess.run(
            ["wmic", "process", "where", "commandline like '%cosyvoice_server%'", "get", "processid"],
            capture_output=True, text=True, timeout=15, creationflags=0x08000000).stdout
        pids = [x.strip() for x in out.splitlines() if x.strip().isdigit()]
        for pid in pids:
            subprocess.run(["taskkill", "/PID", pid, "/F"], capture_output=True, creationflags=0x08000000)
        return bool(pids)
    except Exception:
        return False


def wait_ready(timeout: float = 240.0) -> bool:
    end = time.time() + timeout
    while time.time() < end:
        if _health(2.0):
            return True
        time.sleep(2)
    return False


def synthesize(text: str, speaker: int = 0, timeout: float = 120.0) -> Path | None:
    port = active_port()
    if not port:
        return None
    payload = json.dumps({"text": text, "speaker": speaker}).encode("utf-8")
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}/tts", data=payload,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = r.read()
    except Exception:
        return None
    if not data.startswith(b"RIFF"):
        return None
    CACHE.mkdir(parents=True, exist_ok=True)
    out = CACHE / (hashlib.md5(text.encode("utf-8")).hexdigest() + ".wav")
    out.write_bytes(data)
    return out


def speak(text: str, speaker: int = 0) -> bool:
    """合成并异步播放；失败返回 False。"""
    if not _health():
        if not start_server():
            return False
        if not wait_ready():
            return False
    path = synthesize(text, speaker)
    if path is None:
        return False
    try:
        winsound.PlaySound(str(path), winsound.SND_FILENAME)
        return True
    except Exception:
        return False


def status() -> dict:
    p = active_port()
    return {"engine": ("cosyvoice" if p == PORT_CV else ("xtts" if p == PORT else "none")),
            "server": bool(p), "cache": len(list(CACHE.glob("*.wav"))) if CACHE.exists() else 0}


class Voice:
    """语音播报：优先本地 XTTS 克隆，失败回退 SAPI。"""

    def __init__(self, sapi=None, xtts: bool = False, speaker: int = 0, sovits: bool = False) -> None:
        self.sapi = sapi
        self.xtts = bool(xtts)
        self.sovits = bool(sovits)
        self.speaker = int(speaker)
        self.q = []
        self.lock = threading.Lock()
        self.worker = None

    def say(self, text: str, key: str = "", cooldown: float = 8.0, speaker: int | None = None) -> None:
        text = (text or "").strip()
        if not text:
            return
        try:
            import pcm26_event_voice as _ev
            if _ev.play(text):
                return
        except Exception:
            pass
        if not self.xtts:
            if self.sapi is not None:
                self.sapi.say(text, key, cooldown)
            return
        prio = 3 if key in ("low", "climb", "start", "report") else 0
        with self.lock:
            self.q.append((prio, text, int(self.speaker if speaker is None else speaker)))
            self.q.sort(key=lambda x: -x[0])
            if self.worker is None or not self.worker.is_alive():
                self.worker = threading.Thread(target=self._run, daemon=True)
                self.worker.start()

    def start(self) -> None:
        if self.xtts:
            threading.Thread(target=start_server, daemon=True).start()

    def stop(self) -> None:
        if self.sapi is not None and hasattr(self.sapi, "stop"):
            try:
                self.sapi.stop()
            except Exception:
                pass

    def _run(self) -> None:
        while True:
            with self.lock:
                if not self.q:
                    self.worker = None
                    return
                _prio, text, speaker = self.q.pop(0)
            ok = False
            if self.sovits:
                try:
                    import pcm26_gptsovits as _gs
                    ok = _gs.speak(text, speaker)
                except Exception:
                    ok = False
            if not ok:
                ok = speak(text, speaker)
            if not ok and self.sapi is not None:
                self.sapi.say(text)
