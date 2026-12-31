#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PCM26 助手一键启动/停止/状态。"""
from __future__ import annotations

import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
PY = ROOT / ".venv" / "Scripts" / "pythonw.exe"
TOOLS = ROOT / "tools"
PID_FILE = ROOT / "build" / "launcher_pids.json"
HUD = TOOLS / "pcm2026_race_hud.py"


def _hud_pids() -> list[int]:
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "Get-CimInstance Win32_Process -Filter \"Name='pythonw.exe'\" | "
             "Where-Object { $_.CommandLine -like '*pcm2026_race_hud*' } | "
             "Sort-Object CreationDate | Select-Object -ExpandProperty ProcessId"],
            capture_output=True, text=True, timeout=20, creationflags=0x08000000).stdout
    except Exception:
        return []
    return [int(x) for x in out.split() if x.strip().isdigit()]


def _alive(port: int) -> bool:
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{port}/docs", timeout=2)
        return True
    except Exception:
        return False


def start(game: bool = False) -> None:
    pids = _hud_pids()
    if pids:
        print(f"HUD 已在运行: {pids}")
    else:
        p = subprocess.Popen([str(PY), str(HUD)], cwd=str(ROOT),
                             creationflags=0x08000000)
        print(f"HUD 已启动 pid={p.pid}")
        time.sleep(4)
        pids = _hud_pids()
        if len(pids) > 1:
            keep = pids[-1]
            for pid in pids[:-1]:
                subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True, creationflags=0x08000000)
            print(f"清理了 {len(pids) - 1} 个重复 HUD 实例")
    PID_FILE.write_text(json.dumps({"hud": _hud_pids()}, ensure_ascii=False), encoding="utf-8")
    if game:
        try:
            import webbrowser
            webbrowser.open("steam://rungameid/3936530")
            print("正在启动 PCM26")
        except Exception as e:
            print("启动游戏失败:", e)
    print("手机第二屏：https://127.0.0.1:8443 （首次需信任证书）")


def stop() -> None:
    for pid in _hud_pids():
        subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True, creationflags=0x08000000)
        print(f"已停止 HUD pid={pid}")
    try:
        sys.path.insert(0, str(TOOLS))
        import pcm26_gptsovits as gs
        if gs.server_up():
            gs.stop_server()
            print("已停止 GPT-SoVITS")
    except Exception:
        pass
    try:
        import pcm26_voice as v
        if v.stop_server():
            print("已停止 CosyVoice")
    except Exception:
        pass
    PID_FILE.unlink(missing_ok=True)


def status() -> None:
    print("HUD 进程:", _hud_pids() or "未运行")
    for name, port in (("GPT-SoVITS", 9880), ("CosyVoice", 8978)):
        print(f"{name} ({port}):", "在线" if _alive(port) else "离线")
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader"],
                             capture_output=True, text=True, timeout=10).stdout.strip()
        print("GPU 显存:", out)
    except Exception:
        pass


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "start"
    if cmd == "start":
        start("--game" in sys.argv)
    elif cmd == "stop":
        stop()
    elif cmd == "status":
        status()
    else:
        print("用法: pcm26_launcher.py [start|stop|status] [--game]")
