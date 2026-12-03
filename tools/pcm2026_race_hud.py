#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PCM26 派蒙赛事助手：透明置顶悬浮窗，实时显示速度/功率/心率/体力 + 派蒙解说。

数据来源：pcm2026_race_power2 补丁记录的玩家车手指针（slot2，倍率 1.0 中性）
用法：游戏进入比赛后运行本程序（或从启动器启动）。
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import json
import asyncio
import random
import re
import struct
import subprocess
import sys
import threading
import time
import tkinter as tk
from pathlib import Path

from PIL import ImageGrab

ROOT = Path(__file__).resolve().parents[1]
POWER_STATE = ROOT / "build" / "race_power2_state.json"
PROC = 0x0400 | 0x0008 | 0x0010 | 0x0020

BG = "#101826"
FG = "#eaf2ff"
ACCENT = "#7fd3ff"
WARN = "#ff9b6a"
GREEN = "#8ff0a4"
PINK = "#ffd1e8"

SPEED_OFF = 0x2BC
POWER_OFF = 0x4B4
PHYSIO_OFF = 0x490
BLUE_CUR, BLUE_MAX = 0x4C, 0x5C
HR_OFF = 0x1C
SLOPE_BOX = (0, 795, 430, 850)  # 左下角车手面板：速度/坡度/风 那一行


def game_info():
    try:
        out = subprocess.check_output(
            ["powershell", "-NoProfile", "-Command",
             "$p=Get-Process PCM-Win64-Shipping -ErrorAction SilentlyContinue|Select-Object -First 1;"
             "if($p){$m=$p.Modules|Where-Object{$_.ModuleName -like 'GameCyclingDLL*'}|Select-Object -First 1;"
             "Write-Output \"$($p.Id) $($m.BaseAddress.ToString('x'))\"}else{Write-Output ''}"],
            timeout=15, stderr=subprocess.DEVNULL,
            creationflags=0x08000000,  # CREATE_NO_WINDOW：不弹控制台窗口
        ).decode().strip()
    except Exception:
        return None
    if not out:
        return None
    try:
        pid, base = out.split()
        return int(pid), int(base, 16)
    except Exception:
        return None


class Mem:
    def __init__(self, pid: int):
        self.k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self.k32.OpenProcess.restype = wt.HANDLE
        self.h = self.k32.OpenProcess(PROC, False, pid)

    def rd(self, addr: int, n: int) -> bytes:
        b = ctypes.create_string_buffer(n)
        g = ctypes.c_size_t(0)
        self.k32.ReadProcessMemory(self.h, ctypes.c_void_p(addr), b, n, ctypes.byref(g))
        return b.raw[:g.value]

    def wr(self, addr: int, blob: bytes) -> bool:
        old = ctypes.c_ulong(0)
        self.k32.VirtualProtectEx(self.h, ctypes.c_void_p(addr), len(blob), 0x04, ctypes.byref(old))
        g = ctypes.c_size_t(0)
        ok = bool(self.k32.WriteProcessMemory(self.h, ctypes.c_void_p(addr), blob, len(blob), ctypes.byref(g)))
        self.k32.VirtualProtectEx(self.h, ctypes.c_void_p(addr), len(blob), old.value, ctypes.byref(old))
        return ok


class HUD:
    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("派蒙赛事助手")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", 0.86)
        self.root.configure(bg=BG)
        self.root.geometry("+40+120")

        pad = tk.Frame(self.root, bg=BG, padx=14, pady=10)
        pad.pack(fill="both", expand=True)

        tk.Label(pad, text="✦ 派蒙赛事助手 ✦", fg=PINK, bg=BG,
                 font=("Microsoft YaHei", 11, "bold")).pack(anchor="w")

        self.lbl_speed = tk.Label(pad, text="速度 --", fg=ACCENT, bg=BG,
                                  font=("Microsoft YaHei", 18, "bold"))
        self.lbl_speed.pack(anchor="w", pady=(6, 0))
        self.lbl_power = tk.Label(pad, text="功率 --", fg=FG, bg=BG,
                                  font=("Microsoft YaHei", 12))
        self.lbl_power.pack(anchor="w")
        self.lbl_hr = tk.Label(pad, text="心率 --", fg=FG, bg=BG,
                               font=("Microsoft YaHei", 12))
        self.lbl_hr.pack(anchor="w")
        self.lbl_energy = tk.Label(pad, text="体力 --", fg=GREEN, bg=BG,
                                   font=("Microsoft YaHei", 12))
        self.lbl_energy.pack(anchor="w")
        self.lbl_group = tk.Label(pad, text="集团 --", fg=FG, bg=BG,
                                  font=("Microsoft YaHei", 12))
        self.lbl_group.pack(anchor="w")
        self.lbl_say = tk.Label(pad, text="派蒙：别慌，先跟着大集团～", fg=PINK, bg=BG,
                                font=("Microsoft YaHei", 10), wraplength=230, justify="left")
        self.lbl_say.pack(anchor="w", pady=(8, 0))

        # 拖动
        for w in (self.root, pad):
            w.bind("<Button-1>", self._start)
            w.bind("<B1-Motion>", self._drag)
        # 关闭：右键
        self.root.bind("<Button-3>", lambda e: self.root.destroy())

        self.pid = 0
        self.base = 0
        self.mem = None
        self.ptr = 0
        self.state = None
        self.say_until = 0.0
        self.last_say = 0.0
        self.slope = None
        self.wind = None
        self.irc2 = 0
        self.irc2_scan_started = False

    # ------------------------------------------------------------- OCR（坡度）
    def start_ocr(self) -> None:
        self.slope = None
        threading.Thread(target=self._ocr_loop, daemon=True).start()

    def _ocr_loop(self) -> None:
        try:
            from winsdk.windows.media.ocr import OcrEngine
            from winsdk.windows.graphics.imaging import BitmapDecoder
            from winsdk.windows.storage.streams import InMemoryRandomAccessStream, DataWriter
        except Exception:
            return
        engine = OcrEngine.try_create_from_user_profile_languages()
        if engine is None:
            return
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        async def ocr_bytes(png: bytes):
            stream = InMemoryRandomAccessStream()
            writer = DataWriter(stream)
            writer.write_bytes(png)
            await writer.store_async()
            writer.detach_stream()
            stream.seek(0)
            decoder = await BitmapDecoder.create_async(stream)
            bmp = await decoder.get_software_bitmap_async()
            result = await engine.recognize_async(bmp)
            return result.text

        while True:
            try:
                img = ImageGrab.grab(bbox=SLOPE_BOX)
                import io
                buf = io.BytesIO()
                img.save(buf, format="PNG")
                text = loop.run_until_complete(ocr_bytes(buf.getvalue()))
                nums = re.findall(r"-?\d+(?:\.\d+)?", text or "")
                speed_now = getattr(self, "_speed_kmh", None)
                cands = []
                for tok in nums:
                    try:
                        v = float(tok)
                    except ValueError:
                        continue
                    if not (-25.0 <= v <= 25.0):
                        continue
                    if speed_now is not None and abs(v - speed_now) < 1.5:
                        continue
                    cands.append(v)
                if cands:
                    # 坡度：带小数点/负号的优先，取绝对值较小者
                    dec = [v for v in cands if abs(v - round(v)) > 1e-6 or v < 0]
                    slope_pool = dec if dec else cands
                    slope_pool.sort(key=abs)
                    slope = slope_pool[0]
                    self.slope = slope
                    # 风：剩下的整数（0~99），取与坡度不同的值
                    wind = None
                    for v in cands:
                        if v != slope and 0 <= v <= 99 and abs(v - round(v)) < 1e-6:
                            wind = v
                            break
                    if wind is not None:
                        self.wind = wind
            except Exception:
                pass
            time.sleep(1.0)

    # ------------------------------------------------------- 找 IRC2 界面对象
    def _scan_irc2(self) -> None:
        try:
            import numpy as np
            m = self.mem
            if not (m and self.ptr):
                return
            power = struct.unpack("<f", m.rd(self.ptr + POWER_OFF, 4))[0]
            vt = self.base + 0xC04BF0
            hits = []
            addr = 0

            class MBI(ctypes.Structure):
                _fields_ = [("BaseAddress", ctypes.c_ulonglong), ("AllocationBase", ctypes.c_ulonglong),
                            ("AllocationProtect", wt.DWORD), ("__a1", wt.DWORD),
                            ("RegionSize", ctypes.c_ulonglong), ("State", wt.DWORD),
                            ("Protect", wt.DWORD), ("Type", wt.DWORD), ("__a2", wt.DWORD)]

            while True:
                mbi = MBI()
                if not m.k32.VirtualQueryEx(m.h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
                    break
                size = int(mbi.RegionSize)
                if size and mbi.State == 0x1000 and mbi.Protect in (0x04, 0x20, 0x40, 0x02, 0x80) \
                        and 0x1000 <= size < 64 * 1024 * 1024:
                    blob = m.rd(addr, size)
                    n = len(blob) // 8
                    if n > 8:
                        arr = np.frombuffer(blob[:n * 8], dtype="<u8")
                        for i in np.nonzero(arr == np.uint64(vt))[0][:400]:
                            hits.append(addr + int(i) * 8)
                addr += size
                if addr > 0x7FFFFFFFFFFFFF or len(hits) > 3000:
                    break
            best = None
            for obj in hits:
                b = m.rd(obj + 0x1a8, 4)
                if len(b) == 4:
                    pv = struct.unpack("<f", b)[0]
                    if pv > 0:
                        d = abs(pv - power)
                        if best is None or d < best[0]:
                            best = (d, obj)
            if best:
                self.irc2 = best[1]
        except Exception:
            pass

    def _start(self, e):
        self._x, self._y = e.x_root, e.y_root

    def _drag(self, e):
        dx, dy = e.x_root - self._x, e.y_root - self._y
        self._x, self._y = e.x_root, e.y_root
        gx, gy = self.root.winfo_x() + dx, self.root.winfo_y() + dy
        self.root.geometry(f"+{gx}+{gy}")

    def connect(self) -> bool:
        now = time.time()
        if self.mem and self.ptr and now - getattr(self, "_last_probe", 0) < 2.0:
            # 已知指针，先验证还能读
            raw = self.mem.rd(self.ptr + SPEED_OFF, 4)
            if len(raw) == 4:
                return True
        if now - getattr(self, "_last_probe", 0) < 2.0:
            return False
        self._last_probe = now
        info = game_info()
        if not info:
            self.mem = None
            self.ptr = 0
            return False
        pid, base = info
        if pid != self.pid:
            self.pid, self.base = pid, base
            self.mem = Mem(pid)
            self.ptr = 0
        if self.state is None and POWER_STATE.exists():
            try:
                self.state = json.loads(POWER_STATE.read_text(encoding="utf-8"))
                self.mem.wr(self.base + int(self.state["flag"], 16), b"\x01")
            except Exception:
                self.state = None
        if not self.ptr and self.state:
            raw = self.mem.rd(self.base + int(self.state["slot2"], 16), 8)
            if len(raw) == 8:
                cand = struct.unpack("<Q", raw)[0]
                if 0x10000 < cand < 0x7FFFFFFFFFFF:
                    self.ptr = cand
        return self.ptr != 0

    def read(self):
        if not (self.mem and self.ptr):
            return None
        m = self.mem
        raw = m.rd(self.ptr + SPEED_OFF, 4)
        speed = struct.unpack("<f", raw)[0] if len(raw) == 4 else None
        raw = m.rd(self.ptr + POWER_OFF, 4)
        power = struct.unpack("<f", raw)[0] if len(raw) == 4 else None
        ph_raw = m.rd(self.ptr + PHYSIO_OFF, 8)
        if len(ph_raw) != 8:
            return None
        physio = struct.unpack("<Q", ph_raw)[0]
        if not (0x10000 < physio < 0x7FFFFFFFFFFF):
            return None
        cur = m.rd(physio + BLUE_CUR, 4)
        mx = m.rd(physio + BLUE_MAX, 4)
        hr = m.rd(physio + HR_OFF, 4)
        e = struct.unpack("<f", cur)[0] if len(cur) == 4 else None
        em = struct.unpack("<f", mx)[0] if len(mx) == 4 else None
        h = struct.unpack("<f", hr)[0] if len(hr) == 4 else None
        return speed, power, h, e, em

    def say(self, now, speed, power, hr, pct):
        prev = getattr(self, "_prev", None)
        lines = []
        if prev:
            dspeed = (speed or 0) - prev[0]
            dpower = (power or 0) - prev[1]
            if dspeed >= 1.5:
                lines.append("派蒙：加速了！有人在带节奏还是你自己冲？")
            elif dspeed <= -1.5:
                lines.append("派蒙：速度掉了，是不是被卡位了？")
            if dpower >= 120:
                lines.append("派蒙：功率猛拉！稳住呼吸～")
            elif dpower <= -120 and (power or 0) < 100:
                lines.append("派蒙：收着踩了，留着体力等关键时刻～")
        self._prev = (speed or 0, power or 0)
        if speed is not None:
            if speed * 3.6 >= 55:
                lines.append("派蒙：这速度飞起来了！稳住别飘～")
            elif speed * 3.6 <= 20:
                lines.append("派蒙：怎么慢下来了？前面有人摔车吗？")
        if power is not None:
            if power >= 320:
                lines.append("派蒙：功率爆表，冲就完事了！")
            elif power <= 60:
                lines.append("派蒙：现在很悠闲嘛，跟车省点力气。")
        if hr is not None:
            if hr >= 175:
                lines.append("派蒙：心率快爆了！深呼吸，稳住节奏！")
            elif hr >= 160:
                lines.append("派蒙：心率很高了，注意别拉爆自己！")
            elif hr <= 105:
                lines.append("派蒙：心率很稳，状态不错～")
        if pct is not None and pct <= 25:
            lines.append("派蒙：体力快见底了！快找地方跟车、吃能量胶！")
        sl = getattr(self, "slope", None)
        if sl is not None:
            if sl >= 5:
                lines.append("派蒙：上坡了！配速稳住，别拉爆！")
            elif sl >= 2:
                lines.append("派蒙：开始爬坡，注意节奏～")
            elif sl <= -4:
                lines.append("派蒙：下坡！注意速度和安全！")
        if not lines:
            return
        if now - self.last_say < 6:
            return
        self.last_say = now
        self.lbl_say.config(text=random.choice(lines))

    def tick(self) -> None:
        try:
            if self.connect():
                data = self.read()
                if data:
                    speed, power, hr, e, em = data
                    if speed is not None:
                        self.lbl_speed.config(text=f"速度 {speed * 3.6:5.1f} km/h")
                    if power is not None:
                        self.lbl_power.config(text=f"功率 {power:5.0f} W")
                    if hr is not None:
                        color = WARN if hr >= 170 else FG
                        self.lbl_hr.config(text=f"心率 {hr:5.0f} bpm", fg=color)
                    pct = None
                    if e is not None and em:
                        pct = max(0.0, min(100.0, e / em * 100.0))
                        color = WARN if pct <= 25 else GREEN
                        self.lbl_energy.config(text=f"体力 {pct:5.1f}%", fg=color)
                        bar = "█" * int(pct / 10) + "░" * (10 - int(pct / 10))
                        self.lbl_energy.config(text=f"体力 {bar} {pct:4.1f}%", fg=color)
                    if isinstance(speed, float):
                        self._speed_kmh = speed * 3.6
                    if self.slope is not None or getattr(self, "wind", None) is not None:
                        sl = self.slope if self.slope is not None else 0.0
                        color = WARN if sl >= 4 else (ACCENT if sl <= -3 else FG)
                        w = getattr(self, "wind", None)
                        wtxt = f"  风 {w:.0f}" if w is not None else ""
                        self.lbl_slope.config(text=f"坡度 {sl:+.1f}%{wtxt}", fg=color)
                    self.say(time.time(), speed, power, hr, pct)
                if self.mem and self.ptr and not self.irc2 and not self.irc2_scan_started:
                    self.irc2_scan_started = True
                    threading.Thread(target=self._scan_irc2, daemon=True).start()
                if self.irc2:
                    raw = self.mem.rd(self.irc2 + 0x178, 4)
                    ldr = self.mem.rd(self.irc2 + 0x17c, 4)
                    if len(raw) == 4:
                        gi = struct.unpack("<i", raw)[0]
                        lead = struct.unpack("<i", ldr)[0] if len(ldr) == 4 else 0
                        self.lbl_group.config(
                            text=f"集团 {gi}" + ("（领骑）" if lead else ""),
                            fg=ACCENT if lead else FG)
            else:
                self.lbl_speed.config(text="等待游戏进入比赛…")
        except Exception:
            pass
        self.root.after(200, self.tick)

    def run(self) -> None:
        self.tick()
        self.root.mainloop()


def acquire_single_instance() -> bool:
    """用命名互斥量保证只运行一个悬浮窗实例。"""
    try:
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.CreateMutexW.restype = ctypes.wintypes.HANDLE
        k32.CreateMutexW(None, False, "PCM26_PaimonRaceHUD")
        err = ctypes.get_last_error()
        if err == 183:  # ERROR_ALREADY_EXISTS
            return False
    except Exception:
        pass
    return True


if __name__ == "__main__":
    if not acquire_single_instance():
        sys.exit(0)
    HUD().run()
