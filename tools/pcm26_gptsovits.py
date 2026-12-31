#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""GPT-SoVITS 实时语音客户端：本地 API（9880）+ 按角色切权重 + 缓存。"""
from __future__ import annotations

import hashlib
import json
import subprocess
import threading
import time
import urllib.parse
import urllib.request
import winsound
from pathlib import Path

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
GS = Path(r"D:\pcm2026-tts\GPT-SoVITS")
PY = Path(r"D:\pcm2026-tts\.venv-gs\Scripts\python.exe")
API = "http://127.0.0.1:9880"
CACHE = ROOT / "build" / "tts_sovits_cache"
CFG = GS / "GPT_SoVITS" / "configs" / "tts_infer_local.yaml"

VOICES = {
    0: {
        "name": "paimon",
        "gpt": GS / "logs/paimon/weights/paimon-e16.ckpt",
        "sovits": GS / "logs/paimon/weights/paimon_e12_s2220.pth",
        "ref": ROOT / "build/voice_pack/paimon6_0027.wav",
        "prompt": "",
    },
    1: {
        "name": "traveler",
        "gpt": GS / "logs/traveler/weights/traveler-e12.ckpt",
        "sovits": GS / "logs/traveler/weights/traveler_e18_s4644.pth",
        "ref": GS / "dataset/traveler/audio/0000.wav",
        "prompt": "双月之子是一个重新月神的组织",
    },
}

_lock = threading.Lock()
_state = {"proc": None, "speaker": None, "started_at": 0}


def _get(path: str, timeout: float = 5.0) -> bytes:
    with urllib.request.urlopen(API + path, timeout=timeout) as r:
        return r.read()


def server_up() -> bool:
    try:
        _get("/docs", 2.0)
        return True
    except Exception:
        return False


def _free_port(start: int = 9880, end: int = 9890) -> int:
    import socket
    for p in range(start, end):
        s = socket.socket()
        try:
            s.bind(("127.0.0.1", p))
            return p
        except OSError:
            continue
        finally:
            s.close()
    return start


def start_server(wait: float = 120.0) -> bool:
    global API
    with _lock:
        if server_up():
            return True
        port = _free_port()
        API = f"http://127.0.0.1:{port}"
        try:
            env = dict(__import__("os").environ)
            env["PYTHONPATH"] = str(GS) + ";" + str(GS / "GPT_SoVITS")
            env["PATH"] = r"D:\pcm2026-tts\bin;" + env.get("PATH", "")
            log = open(ROOT / "build" / "gptsovits_server.log", "ab")
            _state["proc"] = subprocess.Popen(
                [str(PY), "-u", "api_v2.py", "-a", "127.0.0.1", "-p", str(port), "-c", str(CFG)],
                cwd=str(GS), env=env, stdout=log, stderr=subprocess.STDOUT,
                creationflags=0x08000000,
            )
        except Exception:
            return False
    end = time.time() + wait
    while time.time() < end:
        if server_up():
            return True
        time.sleep(3)
    return False


def stop_server() -> None:
    try:
        import psutil  # noqa: F401
    except Exception:
        pass
    try:
        proc = _state.get("proc")
        if proc is not None and proc.poll() is None:
            proc.terminate()
    except Exception:
        pass
    try:
        subprocess.run(["taskkill", "/F", "/IM", "python.exe", "/FI", "WINDOWTITLE eq api_v2*"], creationflags=0x08000000,
                       capture_output=True)
    except Exception:
        pass


def _switch(speaker: int) -> bool:
    if _state.get("speaker") == speaker:
        return True
    v = VOICES[speaker]
    try:
        _get("/set_gpt_weights?weights_path=" + urllib.parse.quote(str(v["gpt"])))
        _get("/set_sovits_weights?weights_path=" + urllib.parse.quote(str(v["sovits"])))
        _state["speaker"] = speaker
        return True
    except Exception:
        return False


def _clean_wav(data: bytes, text: str) -> bytes:
    """裁掉尾部静音/幻觉语音，按文本长度设上限。"""
    try:
        import io
        import wave
        import numpy as np
        with wave.open(io.BytesIO(data), "rb") as wf:
            sr = wf.getframerate()
            ch = wf.getnchannels()
            sw = wf.getsampwidth()
            raw = wf.readframes(wf.getnframes())
        if sw != 2:
            return data
        x = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        if ch == 2:
            x = x.reshape(-1, 2).mean(axis=1)
        hop = int(0.02 * sr)
        n = len(x) // hop
        if n < 5:
            return data
        rms = np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(axis=1) + 1e-12)
        thr = max(0.012, float(np.percentile(rms, 30)))
        voiced = rms > thr
        idx = np.where(voiced)[0]
        if len(idx) == 0:
            return data
        end = (idx[-1] + 1) * hop + int(0.25 * sr)
        exp = max(1.8, len(text) * 0.30 + 0.5)
        dur = len(x) / float(sr)
        if dur > exp * 1.6:
            start = int(0.8 * exp * sr / hop)
            gap = 0
            need = max(2, int(0.18 * sr / hop))
            for i in range(start, n):
                if not voiced[i]:
                    gap += 1
                    if gap >= need:
                        end = min(end, (i - gap + 1) * hop)
                        break
                else:
                    gap = 0
        end = min(end, int(exp * 1.7 * sr), len(x))
        y = x[:end]
        peak = float(np.abs(y).max()) or 1.0
        pcm = (y / peak * 0.89 * 32767).astype(np.int16)
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            wf.writeframes(pcm.tobytes())
        return buf.getvalue()
    except Exception:
        return data


def _tts_text(text: str) -> str:
    import re
    return re.sub(r"^[^：:]{1,10}[：:]\s*", "", text.strip())


def _dur_bytes(data: bytes) -> float:
    import io
    import wave
    try:
        with wave.open(io.BytesIO(data), "rb") as wf:
            return wf.getnframes() / float(wf.getframerate() or 1)
    except Exception:
        return 0.0


def _dur_path(path: Path) -> float:
    try:
        return _dur_bytes(path.read_bytes())
    except Exception:
        return 0.0


def _expected(text: str) -> float:
    return max(1.2, len(text) * 0.27 + 0.5)


def _valid(data: bytes, text: str) -> bool:
    d = _dur_bytes(data)
    exp = _expected(text)
    return (0.45 * exp) <= d <= (1.9 * exp + 0.8)


def synth(text: str, speaker: int = 0) -> Path | None:
    if not server_up():
        if not start_server():
            return None
    if not _switch(speaker):
        time.sleep(0.8)
        _switch(speaker)
    v = VOICES[speaker]
    text = _tts_text(text)
    key = hashlib.md5(f"{speaker}|{text}".encode("utf-8")).hexdigest()
    out = CACHE / f"{key}.wav"
    CACHE.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.stat().st_size > 1000:
        if _valid(out.read_bytes(), text):
            return out
        try:
            out.unlink()
        except Exception:
            pass
    best = None
    for temp, top_p in ((0.7, 0.8), (0.5, 0.9), (0.85, 0.8)):
        payload = {
            "text": text, "text_lang": "zh",
            "ref_audio_path": str(v["ref"]), "prompt_text": v["prompt"], "prompt_lang": "zh",
            "text_split_method": "cut5", "media_type": "wav", "streaming_mode": False,
            "speed_factor": 1.0, "temperature": temp, "top_p": top_p, "top_k": 15,
        }
        try:
            req = urllib.request.Request(API + "/tts", data=json.dumps(payload).encode("utf-8"),
                                         headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=300) as r:
                data = r.read()
        except Exception:
            continue
        if not data.startswith(b"RIFF"):
            continue
        data = _clean_wav(data, text)
        if _valid(data, text):
            out.write_bytes(data)
            return out
        if best is None:
            best = data
    if best is None:
        return None
    out.write_bytes(best)
    return out


def speak(text: str, speaker: int = 0) -> bool:
    p = synth(text, speaker)
    if p is None:
        return False
    try:
        winsound.PlaySound(str(p), winsound.SND_FILENAME)
        return True
    except Exception:
        return False


def status() -> dict:
    return {"server": server_up(), "speaker": _state.get("speaker"), "cache": len(list(CACHE.glob("*.wav"))) if CACHE.exists() else 0}
