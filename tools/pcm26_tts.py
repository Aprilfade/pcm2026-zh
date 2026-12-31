#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""语音播报：用一个常驻的 PowerShell + System.Speech 进程念中文，
不弹窗口，不阻塞 HUD。"""
from __future__ import annotations

import subprocess
import threading
import time
from pathlib import Path

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
WORKER = ROOT / "build" / "tts_worker.ps1"

PS = r"""
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Add-Type -AssemblyName System.Speech
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
try { $s.SelectVoice('Microsoft Huihui Desktop') } catch { }
$s.Rate = 1
$s.Volume = 100
$enc = New-Object System.Text.UTF8Encoding($false)
$reader = New-Object System.IO.StreamReader([Console]::OpenStandardInput(), $enc)
while ($true) {
  $line = $reader.ReadLine()
  if ($line -eq $null) { break }
  if ($line.Trim().Length -gt 0) {
    try {
      if ($line.Trim().StartsWith('<speak')) { $s.SpeakSsml($line) }
      else { $s.Speak($line) }
    } catch { }
  }
}
"""


class TTS:
    def __init__(self, paimon: bool = False) -> None:
        self.paimon = bool(paimon)
        self.proc = None
        self.lock = threading.Lock()
        self.last = {}
        self.enabled = True

    def start(self) -> bool:
        if self.proc is not None:
            return True
        try:
            WORKER.parent.mkdir(parents=True, exist_ok=True)
            WORKER.write_text(PS, encoding="utf-8")
            self.proc = subprocess.Popen(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                 "-WindowStyle", "Hidden", "-File", str(WORKER)],
                stdin=subprocess.PIPE,
                stdout=open(ROOT / "build" / "tts_worker.out.log", "ab"),
                stderr=subprocess.STDOUT,
                creationflags=0x08000000, text=True, encoding="utf-8", bufsize=1,
            )
            return True
        except Exception:
            self.proc = None
            return False

    def say(self, text: str, key: str = "", cooldown: float = 8.0) -> None:
        if not self.enabled or not text or self.proc is None:
            return
        now = time.time()
        if key:
            if now - self.last.get(key, 0) < cooldown:
                return
            self.last[key] = now

        def work():
            try:
                line = text.strip()
                if self.paimon:
                    line = ("<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' "
                            "xml:lang='zh-CN'><prosody pitch='+25%' rate='+8%'>"
                            + line + "</prosody></speak>")
                with self.lock:
                    self.proc.stdin.write(line + "\n")
                    self.proc.stdin.flush()
            except Exception:
                pass

        threading.Thread(target=work, daemon=True).start()

    def stop(self) -> None:
        try:
            if self.proc:
                self.proc.stdin.close()
                self.proc.terminate()
        except Exception:
            pass
        self.proc = None
