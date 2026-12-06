#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PCM26 派蒙赛事助手：透明置顶悬浮窗。

显示：速度 / 功率 / W/kg / 心率 / 强度区间 / 体力 / 体力预测 / 挑战进度 / 派蒙解说
比赛结束后生成战报（build/race_report.json）并按挑战完成数发放钱包奖励。

数据来源：pcm2026_race_power2 补丁记录的玩家车手指针（slot2，倍率 1.0 中性）
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import json
import random
import re
import struct
import subprocess
import sys
import threading
import time
import tkinter as tk
from collections import deque
from pathlib import Path

from pcm26_log import install_error_log

install_error_log("race_hud")

ROOT = Path(__file__).resolve().parents[1]
SPEED_STATE = ROOT / "build" / "race_speed2_state.json"
POWER_STATE = ROOT / "build" / "race_power2_state.json"
CONFIG_PATH = ROOT / "build" / "hud_config.json"
REPORT_PATH = ROOT / "build" / "race_report.json"
HISTORY_PATH = ROOT / "build" / "race_history.json"
POS_PATH = ROOT / "build" / "hud_position.json"
WALLET_PATH = ROOT / "build" / "procyclist_wallet.json"
PROC = 0x0400 | 0x0008 | 0x0010 | 0x0020

BG = "#101826"
FG = "#eaf2ff"
ACCENT = "#7fd3ff"
WARN = "#ff9b6a"
GREEN = "#8ff0a4"
PINK = "#ffd1e8"
BLUE = "#9ad8ff"

SPEED_OFF = 0x2BC
POWER_OFF = 0x4B4
PHYSIO_OFF = 0x490
BLUE_CUR, BLUE_MAX = 0x4C, 0x5C
HR_OFF = 0x1C
WEIGHT_OFF = 0x574  # 车手体重（float, kg），实测玩家=70.0

DEFAULT_CONFIG = {"weight_kg": 69.0, "max_hr": 190.0, "reward_per_challenge": 20000,
                  "chal_avg_power": 100.0, "chal_max_power": 300.0, "chal_hr_ratio": 0.9,
                  "lock_hr": None, "lock_energy": None, "energy_comp": 0.0,
                  "show_chart": 1, "chart_seconds": 120, "climb_hint": 1,
                  "slope_ocr": 1, "ocr_interval": 700,
                  "auto_hide": 1, "climb_cda": 0.35, "climb_crr": 0.004}


def load_config() -> dict:
    cfg = dict(DEFAULT_CONFIG)
    err = ""
    try:
        if CONFIG_PATH.exists():
            cfg.update(json.loads(CONFIG_PATH.read_text(encoding="utf-8-sig")))
    except Exception as e:
        err = f"{type(e).__name__}: {e}"
    try:
        (ROOT / "build" / "hud_debug.json").write_text(
            json.dumps({"path": str(CONFIG_PATH), "exists": CONFIG_PATH.exists(),
                        "cfg": cfg, "err": err}, ensure_ascii=False, indent=1), encoding="utf-8")
    except Exception:
        pass
    return cfg


def game_info():
    try:
        out = subprocess.check_output(
            ["powershell", "-NoProfile", "-Command",
             "$p=Get-Process PCM-Win64-Shipping -ErrorAction SilentlyContinue|Select-Object -First 1;"
             "if($p){$m=$p.Modules|Where-Object{$_.ModuleName -like 'GameCyclingDLL*'}|Select-Object -First 1;"
             "Write-Output \"$($p.Id) $($m.BaseAddress.ToString('x'))\"}else{Write-Output ''}"],
            timeout=15, stderr=subprocess.DEVNULL,
            creationflags=0x08000000,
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
        self.cfg = load_config()
        self.root = tk.Tk()
        self.root.title("派蒙赛事助手")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", 0.87)
        self.root.configure(bg=BG)
        px, py = 40, 120
        try:
            if POS_PATH.exists():
                pos = json.loads(POS_PATH.read_text(encoding="utf-8"))
                px, py = int(pos.get("x", px)), int(pos.get("y", py))
        except Exception:
            pass
        self.root.geometry(f"+{px}+{py}")

        pad = tk.Frame(self.root, bg=BG, padx=14, pady=10)
        pad.pack(fill="both", expand=True)
        tk.Label(pad, text="✦ 派蒙赛事助手 ✦", fg=PINK, bg=BG,
                 font=("Microsoft YaHei", 11, "bold")).pack(anchor="w")

        self.lbl_speed = tk.Label(pad, text="速度 --", fg=ACCENT, bg=BG,
                                  font=("Microsoft YaHei", 18, "bold"))
        self.lbl_speed.pack(anchor="w", pady=(6, 0))
        self.lbl_power = tk.Label(pad, text="功率 --", fg=FG, bg=BG, font=("Microsoft YaHei", 12))
        self.lbl_power.pack(anchor="w")
        self.lbl_wkg = tk.Label(pad, text="W/kg --   强度 --", fg=FG, bg=BG, font=("Microsoft YaHei", 12))
        self.lbl_wkg.pack(anchor="w")
        self.lbl_grade = tk.Label(pad, text="坡度估算 --", fg=BLUE, bg=BG,
                                  font=("Microsoft YaHei", 11))
        self.lbl_grade.pack(anchor="w")
        self.lbl_hr = tk.Label(pad, text="心率 --", fg=FG, bg=BG, font=("Microsoft YaHei", 12))
        self.lbl_hr.pack(anchor="w")
        self.lbl_energy = tk.Label(pad, text="体力 --", fg=GREEN, bg=BG, font=("Microsoft YaHei", 12))
        self.lbl_energy.pack(anchor="w")
        self.lbl_eta = tk.Label(pad, text="体力预测 --", fg=BLUE, bg=BG, font=("Microsoft YaHei", 12))
        self.lbl_eta.pack(anchor="w")
        self.lbl_rec = tk.Label(pad, text="恢复 --", fg=BLUE, bg=BG, font=("Microsoft YaHei", 12))
        self.lbl_rec.pack(anchor="w")
        self.lbl_chal = tk.Label(pad, text="挑战 --", fg="#cfe8ff", bg=BG,
                                 font=("Microsoft YaHei", 10), wraplength=250, justify="left")
        self.lbl_chal.pack(anchor="w", pady=(4, 0))
        self.chart = tk.Canvas(pad, width=250, height=74, bg="#0b1220",
                               highlightthickness=0)
        self.chart.pack(anchor="w", pady=(4, 0))
        self.lbl_say = tk.Label(pad, text="派蒙：别慌，先跟着大集团～（F9 隐藏/显示）", fg=PINK, bg=BG,
                                font=("Microsoft YaHei", 10), wraplength=250, justify="left")
        self.lbl_say.pack(anchor="w", pady=(6, 0))

        for w in (self.root, pad):
            w.bind("<Button-1>", self._start)
            w.bind("<B1-Motion>", self._drag)
        self.root.bind("<ButtonRelease-1>", lambda e: self._save_pos())
        self.root.bind("<Button-3>", lambda e: (self._save_pos(), self.root.destroy()))

        self.pid = 0
        self.base = 0
        self.mem = None
        self.ptr = 0
        self._last_probe = 0.0
        self._lost_since = None
        self.last_say = 0.0
        self._cfg_reload = time.time()
        self.start_hide_hotkey()
        self._ocr_proc = None
        self._ocr_slope = None
        self._ocr_ts = 0.0
        self._ocr_last_try = 0.0
        if int(self.cfg.get("slope_ocr", 1)):
            self._start_ocr_worker()
        self.reset_race()

    # ---------------------------------------------------------------- 比赛统计
    def reset_race(self) -> None:
        self.wkg_all = []
        self.wkg_max = 0.0
        self.stats = {
            "power_sum": 0.0, "power_n": 0, "power_max": 0.0,
            "hr_sum": 0.0, "hr_n": 0, "hr_max": 0.0,
            "energy_min": None, "t_start": None, "t_last": None,
        }
        self.hist = deque(maxlen=300)  # (t, power, hr, energy_pct)
        self.rec_hist = []             # (时间, 体力%, 功率) 用于恢复状态/阈值
        self.wkg_all = []              # (相对秒, W/kg, 功率) 整场采样
        self.wkg_max = 0.0
        self._rec_log_path = ROOT / "build" / "rec_log.csv"
        try:
            if not self._rec_log_path.exists():
                self._rec_log_path.write_text("t,power,pct,rate,status\n", encoding="utf-8")
        except Exception:
            pass
        self.report_done = False
        secs = int(self.cfg.get("chart_seconds", 120) or 120)
        self.curve = deque(maxlen=max(60, secs * 5))
        self._grade_ema = None
        self._freeze_sig = None
        self._freeze_t = None
        self._pause_hidden = False
        self._pause_hold = False
        self._idle_since = None
        self._idle_hidden = False
        self._chart_last = 0.0

    def power_profile(self) -> dict:
        """整场最佳平均 W/kg：5s/30s/1min/5min/20min/40min。"""
        data = self.wkg_all
        out = {}
        if len(data) < 10:
            return out
        times = [x[0] for x in data]
        vals = [x[1] for x in data]
        for dur in (5, 30, 60, 300, 1200, 2400):
            best = 0.0
            j = 0
            ssum = 0.0
            for i in range(len(data)):
                ssum += vals[i]
                while times[i] - times[j] > dur:
                    ssum -= vals[j]
                    j += 1
                span = times[i] - times[j]
                if span > 0.5:
                    avg = ssum / max(1, i - j + 1)
                    if avg > best:
                        best = avg
            out[str(dur)] = round(best, 2)
        return out

    def finish_race(self) -> None:
        if self.report_done:
            return
        self.report_done = True
        st = self.stats
        if not st["t_start"] or st["power_n"] <= 0:
            return
        duration = int((st["t_last"] or st["t_start"]) - st["t_start"])
        avg_p = st["power_sum"] / st["power_n"]
        avg_hr = st["hr_sum"] / st["hr_n"] if st["hr_n"] else 0.0
        avg_wkg = avg_p / max(1.0, float(self.cfg["weight_kg"]))
        c_avg = float(self.cfg.get("chal_avg_power", 100))
        c_max = float(self.cfg.get("chal_max_power", 300))
        c_hr = float(self.cfg["max_hr"]) * float(self.cfg.get("chal_hr_ratio", 0.9))
        challenges = [
            {"name": f"平均功率 ≥ {c_avg:.0f}W", "ok": avg_p >= c_avg, "value": f"{avg_p:.0f}W"},
            {"name": f"最高功率 ≥ {c_max:.0f}W", "ok": st["power_max"] >= c_max, "value": f"{st['power_max']:.0f}W"},
            {"name": f"心率不超过 {c_hr:.0f}", "ok": st["hr_max"] <= c_hr, "value": f"{st['hr_max']:.0f}bpm"},
        ]
        passed = sum(1 for c in challenges if c["ok"])
        reward = int(passed * float(self.cfg["reward_per_challenge"]))
        profile = self.power_profile()
        try:
            (ROOT / "build" / "power_profile.json").write_text(
                json.dumps({"time": time.strftime("%Y-%m-%d %H:%M"), "profile": profile},
                           ensure_ascii=False, indent=1), encoding="utf-8")
        except Exception:
            pass
        report = {
            "time": time.strftime("%Y-%m-%d %H:%M"),
            "power_profile": profile,
            "duration_s": duration,
            "avg_power": round(avg_p, 1),
            "max_power": round(st["power_max"], 1),
            "avg_wkg": round(avg_wkg, 2),
            "avg_hr": round(avg_hr, 1),
            "max_hr": round(st["hr_max"], 1),
            "energy_min_pct": round(st["energy_min"], 1) if st["energy_min"] is not None else None,
            "challenges": challenges,
            "passed": passed,
            "reward": reward,
        }
        try:
            REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
        except Exception:
            pass
        try:
            hist = []
            if HISTORY_PATH.exists():
                hist = json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
            hist.append(report)
            HISTORY_PATH.write_text(json.dumps(hist[-200:], ensure_ascii=False, indent=1), encoding="utf-8")
        except Exception:
            pass
        # 发奖励到钱包
        if reward:
            try:
                wallet = {}
                if WALLET_PATH.exists():
                    wallet = json.loads(WALLET_PATH.read_text(encoding="utf-8"))
                wallet["balance"] = int(wallet.get("balance", 0)) + reward
                wallet.setdefault("log", []).append({
                    "time": time.strftime("%Y-%m-%d %H:%M"),
                    "text": f"比赛挑战奖励 +{reward:,}（{passed}/3 挑战完成）",
                })
                WALLET_PATH.write_text(json.dumps(wallet, ensure_ascii=False, indent=1), encoding="utf-8")
            except Exception:
                pass
        if profile:
            self.lbl_say.config(text="派蒙：整场 W/kg 最佳——" + "  ".join(
                f"{k}s:{v}" for k, v in profile.items()))
        self.root.after(0, self._show_report, report)
        self._make_report_card(report)

    def _make_report_card(self, report: dict) -> None:
        """生成战报卡片图片（build/report_card.png）。"""
        try:
            from PIL import Image, ImageDraw, ImageFont
            W, H = 640, 420
            img = Image.new("RGBA", (W, H), (16, 24, 38, 255))
            d = ImageDraw.Draw(img)
            # 派蒙头像
            paimon = ROOT / "tools" / "assets" / "paimon_en.png"
            if paimon.exists():
                pi = Image.open(paimon).convert("RGBA")
                pi.thumbnail((170, 260))
                img.alpha_composite(pi, (20, 120))
            # 边框
            d.rounded_rectangle((8, 8, W - 9, H - 9), 16, outline=(127, 211, 255, 255), width=2)
            try:
                f_title = ImageFont.truetype("msyh.ttc", 26)
                f_big = ImageFont.truetype("msyh.ttc", 34)
                f_mid = ImageFont.truetype("msyh.ttc", 20)
            except Exception:
                f_title = f_big = f_mid = ImageFont.load_default()
            d.text((210, 24), "PCM26 · 派蒙战报", font=f_title, fill=(255, 209, 232, 255))
            d.text((210, 70), report.get("time", ""), font=f_mid, fill=(200, 220, 240, 255))
            lines = [
                f"时长 {report.get('duration_s', 0)} 秒",
                f"平均功率 {report.get('avg_power', 0):.0f}W（{report.get('avg_wkg', 0):.2f}W/kg）",
                f"最高功率 {report.get('max_power', 0):.0f}W",
                f"平均心率 {report.get('avg_hr', 0):.0f} bpm / 最高 {report.get('max_hr', 0):.0f}",
                f"最低体力 {report.get('energy_min_pct')}%",
                f"挑战 {report.get('passed', 0)}/3 完成 · 奖励 +{report.get('reward', 0):,} 元",
            ]
            y = 110
            for ln in lines:
                d.text((210, y), ln, font=f_mid, fill=(234, 242, 255, 255))
                y += 34
            # 挑战结果
            y += 6
            for c in report.get("challenges", []):
                mark = "√" if c.get("ok") else "×"
                color = (143, 240, 164, 255) if c.get("ok") else (255, 155, 106, 255)
                d.text((210, y), f"{mark} {c.get('name')}（{c.get('value')}）", font=f_mid, fill=color)
                y += 30
            out = ROOT / "build" / "report_card.png"
            img.convert("RGB").save(out, format="PNG")
            self.lbl_say.config(text="派蒙：战报卡片已生成（build/report_card.png）")
        except Exception:
            pass

    def _show_report(self, report: dict) -> None:
        msg = (f"比赛结束！时长 {report['duration_s']}s，"
               f"平均 {report['avg_power']:.0f}W（{report['avg_wkg']:.2f}W/kg），"
               f"最高 {report['max_power']:.0f}W，挑战 {report['passed']}/3，奖励 {report['reward']:,}")
        self.lbl_say.config(text="派蒙：" + msg[:120])

    # ---------------------------------------------------------------- 数据读取
    def connect(self) -> bool:
        now = time.time()
        if self.mem and self.ptr:
            raw = self.mem.rd(self.ptr + SPEED_OFF, 4)
            if len(raw) == 4:
                self._lost_since = None
                return True
        if now - self._last_probe < 2.0:
            return False
        self._last_probe = now
        info = game_info()
        if not info:
            self.mem = None
            self._mark_lost()
            return False
        pid, base = info
        if pid != self.pid:
            self.pid, self.base = pid, base
            self.mem = Mem(pid)
            self.ptr = 0
            self.reset_race()
        def _valid(addr: int) -> bool:
            if not (0x10000 < addr < 0x7FFFFFFFFFFF):
                return False
            for off, lo, hi in ((SPEED_OFF, 0.0, 40.0), (0x4B4, 0.0, 3000.0)):
                raw = self.mem.rd(addr + off, 4)
                if len(raw) != 4:
                    return False
                v = struct.unpack("<f", raw)[0]
                if not (lo <= v <= hi):
                    return False
            return True

        # 1) 优先 power2 的 slot2（玩家指针）
        try:
            st = json.loads(POWER_STATE.read_text(encoding="utf-8"))
            self.mem.wr(self.base + int(st["flag"], 16), b"\x01")
            raw = self.mem.rd(self.base + int(st["slot2"], 16), 8)
            if len(raw) == 8:
                cand = struct.unpack("<Q", raw)[0]
                if _valid(cand):
                    self.ptr = cand
        except Exception:
            pass
        # 2) 回退：speed2 的 slotA（只记录玩家）
        if not self.ptr or not _valid(self.ptr):
            try:
                st = json.loads(SPEED_STATE.read_text(encoding="utf-8"))
                raw = self.mem.rd(self.base + int(st["slotA"], 16), 8)
                if len(raw) == 8:
                    cand = struct.unpack("<Q", raw)[0]
                    if _valid(cand):
                        self.ptr = cand
            except Exception:
                pass
        return bool(self.ptr)

    def _mark_lost(self) -> None:
        if self._lost_since is None:
            self._lost_since = time.time()
        elif time.time() - self._lost_since > 8 and self.stats["power_n"] > 30:
            self.finish_race()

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
        self._physio = physio
        if not (0x10000 < physio < 0x7FFFFFFFFFFF):
            return None
        cur = m.rd(physio + BLUE_CUR, 4)
        mx = m.rd(physio + BLUE_MAX, 4)
        hr = m.rd(physio + HR_OFF, 4)
        e = struct.unpack("<f", cur)[0] if len(cur) == 4 else None
        em = struct.unpack("<f", mx)[0] if len(mx) == 4 else None
        h = struct.unpack("<f", hr)[0] if len(hr) == 4 else None
        wraw = m.rd(self.ptr + WEIGHT_OFF, 4)
        w = struct.unpack("<f", wraw)[0] if len(wraw) == 4 else None
        if w is not None and not (40.0 <= w <= 120.0):
            w = None
        return speed, power, h, e, em, w

    # ---------------------------------------------------------------- 强度/预测
    def zone(self, hr) -> str:
        if hr is None:
            return "--"
        pct = hr / max(1.0, float(self.cfg["max_hr"]))
        if pct < 0.65:
            return "恢复"
        if pct < 0.75:
            return "耐力"
        if pct < 0.85:
            return "节奏"
        if pct < 0.92:
            return "阈值"
        return "无氧"

    def update_stats(self, power, hr, pct, now) -> None:
        st = self.stats
        if st["t_start"] is None:
            st["t_start"] = now
        st["t_last"] = now
        if power is not None and power >= 0:
            st["power_sum"] += power
            st["power_n"] += 1
            st["power_max"] = max(st["power_max"], power)
        if hr is not None and hr > 0:
            st["hr_sum"] += hr
            st["hr_n"] += 1
            st["hr_max"] = max(st["hr_max"], hr)
        if pct is not None:
            st["energy_min"] = pct if st["energy_min"] is None else min(st["energy_min"], pct)
        self.hist.append((now, power, hr, pct))

    def recovery_status(self, pct, power):
        """估算恢复状态与恢复功率阈值（只看功率/体力变化，与心率无关）。"""
        now = time.time()
        if pct is None:
            return None, None
        self.rec_hist.append((now, pct, power if power is not None else 0.0))
        self.rec_hist = [x for x in self.rec_hist if now - x[0] <= 20]
        if len(self.rec_hist) < 8:
            return None, None
        old_t, old_pct, _ = self.rec_hist[0]
        dt = now - old_t
        if dt < 6:
            return None, None
        rate = (pct - old_pct) / dt
        if rate > 0.02:
            status = "恢复中"
        elif rate < -0.02:
            status = "消耗中"
        else:
            status = "持平"
        thr = None
        if len(self.rec_hist) >= 14 and dt > 10:
            mid = len(self.rec_hist) // 2
            early = self.rec_hist[:mid]
            late = self.rec_hist[mid:]
            pct_early = sum(x[1] for x in early) / len(early)
            pct_late = sum(x[1] for x in late) / len(late)
            r = (pct_late - pct_early) / max(1.0, late[-1][0] - early[-1][0])
            avg_power = sum(x[2] for x in self.rec_hist) / len(self.rec_hist)
            if abs(r) < 0.01:
                thr = avg_power
        last = getattr(self, "_rec_last_log", 0)
        if now - last >= 2.0:
            self._rec_last_log = now
            try:
                with open(self._rec_log_path, "a", encoding="utf-8") as f:
                    f.write(f"{self.stats.get('t_start') and (now - self.stats['t_start']):.0f},"
                            f"{(power or 0):.1f},{pct:.2f},{rate:.4f},{status}\n")
            except Exception:
                pass
        return status, thr

    def eta_minutes(self, pct):
        if pct is None or len(self.hist) < 20:
            return None
        recent = [h for h in self.hist if time.time() - h[0] <= 30 and h[3] is not None]
        if len(recent) < 10:
            return None
        dt = recent[-1][0] - recent[0][0]
        if dt <= 1:
            return None
        drop = recent[0][3] - recent[-1][3]
        if drop <= 0.01:
            return None
        rate = drop / dt  # %/s
        return pct / rate / 60.0

    def challenge_line(self) -> str:
        st = self.stats
        if st["power_n"] <= 0:
            return "挑战：均功180W / 最高600W / 心率≤90%"
        avg_p = st["power_sum"] / st["power_n"]
        c_avg = float(self.cfg.get("chal_avg_power", 100))
        c_max = float(self.cfg.get("chal_max_power", 300))
        lim = float(self.cfg["max_hr"]) * float(self.cfg.get("chal_hr_ratio", 0.9))
        parts = [
            f"均功 {avg_p:.0f}/{c_avg:.0f}{'✓' if avg_p >= c_avg else ''}",
            f"峰值 {st['power_max']:.0f}/{c_max:.0f}{'✓' if st['power_max'] >= c_max else ''}",
        ]
        if st["hr_n"]:
            parts.append(f"心率 {st['hr_max']:.0f}≤{lim:.0f}{'✓' if st['hr_max'] <= lim else ''}")
        parts.append(f"峰值 {self.wkg_max:.2f}W/kg")
        return "挑战：" + "  ".join(parts)

    # ------------------------------------------------------------ 坡度/曲线
    def update_grade(self, speed, power, now):
        """优先 OCR 读游戏显示的坡度；失败时用功率/速度估算。"""
        if not int(self.cfg.get("climb_hint", 1)):
            self.lbl_grade.config(text="")
            return
        if int(self.cfg.get("slope_ocr", 1)):
            ocr = self._read_ocr_slope()
            if ocr is not None:
                self._ocr_slope = ocr
                self._ocr_ts = now
                if ocr >= 1.0:
                    self.lbl_grade.config(text=f"坡度 {ocr:+.1f}%（爬坡）", fg=WARN)
                elif ocr <= -1.0:
                    self.lbl_grade.config(text=f"坡度 {ocr:+.1f}%（下坡）", fg=ACCENT)
                else:
                    self.lbl_grade.config(text=f"坡度 {ocr:+.1f}%（平路）", fg=FG)
                # OCR 进程挂了则重启
                if self._ocr_proc is not None and self._ocr_proc.poll() is not None:
                    if now - self._ocr_last_try > 10:
                        self._ocr_last_try = now
                        self._start_ocr_worker()
                return
        try:
            if speed is None or power is None or speed < 2.0 or power < 20:
                self.lbl_grade.config(text="坡度估算 --（速度/功率过低）", fg=BLUE)
                self._grade_ema = None
                return
            m = float(self.cfg.get("weight_kg", 69) or 69)
            cda = float(self.cfg.get("climb_cda", 0.35) or 0.35)
            crr = float(self.cfg.get("climb_crr", 0.004) or 0.004)
            v = speed
            p_drive = max(0.0, power) * 0.97
            p_aero = 0.5 * 1.225 * cda * v ** 3
            p_rr = crr * m * 9.81 * v
            est = (p_drive - p_aero - p_rr) / (m * 9.81 * v) * 100.0
            est = max(-25.0, min(25.0, est))
            self._grade_ema = est if self._grade_ema is None else self._grade_ema * 0.8 + est * 0.2
            g = self._grade_ema
            if g >= 2.0:
                self.lbl_grade.config(text=f"坡度估算 ≈ +{g:.1f}%（爬坡）", fg=WARN)
            elif g <= -2.0:
                self.lbl_grade.config(text=f"坡度估算 ≈ {g:.1f}%（下坡）", fg=ACCENT)
            else:
                self.lbl_grade.config(text=f"坡度估算 ≈ {g:+.1f}%（平路）", fg=FG)
        except Exception:
            pass

    def update_chart(self, power, now):
        if not int(self.cfg.get("show_chart", 1)):
            return
        if power is not None and power >= 0:
            self.curve.append((now, power))
        if now - self._chart_last < 0.6:
            return
        self._chart_last = now
        c = self.chart
        try:
            c.delete("all")
            w, h = 250, 74
            c.create_rectangle(0, 0, w, h, fill="#0b1220", outline="")
            if not self.curve:
                c.create_text(w / 2, h / 2, text="功率曲线（比赛开始后显示）",
                              fill="#4a6070", font=("Microsoft YaHei", 9))
                return
            peak = max(pl for _, pl in self.curve)
            maxp = max(300.0, min(1200.0, peak * 1.1))
            for watts in (0, int(maxp / 2), int(maxp)):
                y = h - 5 - (watts / maxp) * (h - 14)
                c.create_line(66, y, w - 3, y, fill="#1c2a3a")
                c.create_text(3, y, text=f"{watts}", anchor="w", fill="#4a6070",
                              font=("Consolas", 7))
            t0 = self.curve[0][0]
            span = max(1.0, now - t0)
            pts = []
            for t, pl in self.curve:
                x = 66 + (t - t0) / span * (w - 69)
                y = h - 5 - (min(pl, maxp) / maxp) * (h - 14)
                pts.extend([x, y])
            if len(pts) >= 4:
                c.create_line(*pts, fill=ACCENT, width=2, smooth=True)
            recent = [pl for t, pl in self.curve if now - t <= 30]
            avg30 = sum(recent) / len(recent) if recent else 0
            c.create_text(w - 3, 6, text=f"30s {avg30:.0f}W", anchor="ne",
                          fill=WARN, font=("Consolas", 8))
            c.create_text(69, 6, text=f"{int(span)}s", anchor="nw",
                          fill="#4a6070", font=("Consolas", 8))
        except Exception:
            pass

    # ---------------------------------------------------------------- 解说
    def say(self, now, speed, power, hr, pct):
        prev = getattr(self, "_prev", None)
        lines = []
        if prev:
            dspeed = (speed or 0) - prev[0]
            dpower = (power or 0) - prev[1]
            if dspeed >= 1.5:
                lines.append("派蒙：加速了！有人在带节奏？")
            elif dspeed <= -1.5:
                lines.append("派蒙：速度掉了，是不是被卡位了？")
            if dpower >= 120:
                lines.append("派蒙：功率猛拉！稳住呼吸～")
            elif dpower <= -120 and (power or 0) < 100:
                lines.append("派蒙：收着踩了，留体力等关键时刻～")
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
        if not lines or now - self.last_say < 6:
            return
        self.last_say = now
        self.lbl_say.config(text=random.choice(lines))

    # ---------------------------------------------------------------- 主循环
    def tick(self) -> None:
        if time.time() - getattr(self, "_cfg_reload", 0) > 5:
            self._cfg_reload = time.time()
            self.cfg = load_config()
        try:
            if self.connect():
                data = self.read()
                if data:
                    if getattr(self, "_idle", False):
                        self._idle = False
                        self.reset_race()
                    speed, power, hr, e, em, weight = data
                    if power is not None and power < 0:
                        power = 0.0
                    # ---- 数据锁定（只写数据，不碰代码）----
                    lock_hr = self.cfg.get("lock_hr")
                    if lock_hr and getattr(self, "_physio", 0):
                        try:
                            val = struct.pack("<f", float(lock_hr))
                            self.mem.wr(self._physio + 0x1C, val)
                            self.mem.wr(self._physio + 0x20, val)
                            hr = float(lock_hr)
                        except Exception:
                            pass
                    comp = float(self.cfg.get("energy_comp") or 0)
                    prev_e = getattr(self, "_prev_e", None)
                    if comp > 0 and prev_e is not None and em and e is not None:
                        lost = prev_e - e
                        if 0 < lost < 200:
                            e = min(float(em), e + lost * min(0.9, comp))
                            try:
                                self.mem.wr(self._physio + 0x4C, struct.pack("<f", e))
                            except Exception:
                                pass
                    self._prev_e = e
                    lock_energy = self.cfg.get("lock_energy")
                    if lock_energy is not None and em:
                        try:
                            if str(lock_energy).lower() == "full":
                                target = float(em)
                            else:
                                target = float(em) * float(lock_energy) / 100.0
                            self.mem.wr(self._physio + 0x4C, struct.pack("<f", target))
                            e = target
                        except Exception:
                            pass
                    now = time.time()
                    self._idle_since = None
                    if (int(self.cfg.get("slope_ocr", 1))
                            and self._ocr_proc is None
                            and now - self._ocr_last_try > 5):
                        self._ocr_last_try = now
                        self._start_ocr_worker()
                    if self._idle_hidden:
                        self.root.deiconify()
                        self.root.attributes("-topmost", True)
                        self._idle_hidden = False
                    self._pause_hold = False
                    pct = None
                    if e is not None and em:
                        pct = max(0.0, min(100.0, e / em * 100.0))
                    if speed is not None:
                        self.lbl_speed.config(text=f"速度 {speed * 3.6:5.1f} km/h")
                    if power is not None:
                        self.lbl_power.config(text=f"功率 {power:5.0f} W")
                    zone = self.zone(hr)
                    wkg = None
                    wt_kg = float(self.cfg["weight_kg"])
                    if power is not None:
                        wkg = power / max(1.0, wt_kg)
                        self.lbl_wkg.config(text=f"W/kg {wkg:4.2f}（{wt_kg:.0f}kg）   强度 {zone}")
                        if wkg > self.wkg_max:
                            self.wkg_max = wkg
                        if self.stats.get("t_start"):
                            self.wkg_all.append((now - self.stats["t_start"], wkg, power))
                    if hr is not None:
                        color = WARN if hr >= 170 else FG
                        self.lbl_hr.config(text=f"心率 {hr:5.0f} bpm", fg=color)
                    if pct is not None:
                        color = WARN if pct <= 25 else GREEN
                        bar = "█" * int(pct / 10) + "░" * (10 - int(pct / 10))
                        self.lbl_energy.config(text=f"体力 {bar} {pct:4.1f}%", fg=color)
                        status, thr = self.recovery_status(pct, power)
                        if status:
                            txt = f"恢复 {status}"
                            if thr is not None and thr > 0:
                                txt += f"（阈值≈{thr:.0f}W）"
                            self.lbl_rec.config(text=txt, fg=(GREEN if status == "恢复中" else (WARN if status == "消耗中" else FG)))
                        else:
                            self.lbl_rec.config(text="恢复 --", fg=BLUE)
                        eta = self.eta_minutes(pct)
                        if eta is None:
                            self.lbl_eta.config(text="体力预测：节奏平稳", fg=BLUE)
                        else:
                            txt = f"体力预测：还能撑约 {eta:.0f} 分钟" if eta >= 1 else f"体力预测：不到 1 分钟！"
                            self.lbl_eta.config(text=txt, fg=WARN if eta < 2 else BLUE)
                    self.update_stats(power, hr, pct, now)
                    self.lbl_chal.config(text=self.challenge_line())
                    self.say(now, speed, power, hr, pct)
                    try:
                        self.update_grade(speed, power, now)
                    except Exception:
                        pass
                    try:
                        self.update_chart(power, now)
                    except Exception:
                        pass
                    # 暂停检测：数据完全冻结 6 秒 → 自动隐藏；恢复变化 → 重新显示
                    try:
                        if int(self.cfg.get("auto_hide", 1)):
                            sig = (round(speed or 0, 2), round(power or 0, 1),
                                   round(hr or 0, 0),
                                   round(pct, 1) if pct is not None else None)
                            if sig == self._freeze_sig:
                                if self._freeze_t is None:
                                    self._freeze_t = now
                                elif (now - self._freeze_t > 6
                                      and not self._pause_hold
                                      and not self._pause_hidden):
                                    self.root.withdraw()
                                    self._pause_hidden = True
                            else:
                                self._freeze_sig = sig
                                self._freeze_t = None
                                if self._pause_hidden:
                                    self.root.deiconify()
                                    self.root.attributes("-topmost", True)
                                    self._pause_hidden = False
                    except Exception:
                        pass
            else:
                self._idle = True
                self._prev_e = None
                for lb, txt in (
                    (self.lbl_speed, "派蒙：等待比赛开始…"),
                    (self.lbl_power, "功率 --"),
                    (self.lbl_wkg, "W/kg --   强度 --"),
                    (self.lbl_hr, "心率 --"),
                    (self.lbl_energy, "体力 --"),
                    (self.lbl_eta, "体力预测 --"),
                    (self.lbl_rec, "恢复 --"),
                    (self.lbl_chal, "挑战 --"),
                    (self.lbl_grade, "坡度 --"),
                ):
                    try:
                        lb.config(text=txt)
                    except Exception:
                        pass
                self._mark_lost()
                try:
                    if self._idle_since is None:
                        self._idle_since = time.time()
                    elif (int(self.cfg.get("auto_hide", 1))
                          and time.time() - self._idle_since > 3
                          and not self._idle_hidden):
                        self.root.withdraw()
                        self._idle_hidden = True
                    if self._ocr_proc is not None and time.time() - self._idle_since > 10:
                        self.stop_ocr_worker()
                except Exception:
                    pass
        except Exception:
            pass
        self.root.after(200, self.tick)

    # ------------------------------------------------------------ 坡度 OCR
    def _game_client_rect(self):
        """返回游戏窗口客户区屏幕坐标 (x, y, w, h)；找不到返回 None。"""
        try:
            import ctypes.wintypes as _wt
            u = ctypes.WinDLL("user32", use_last_error=True)
            p = self.pid
            if not p:
                info = game_info()
                if not info:
                    return None
                p, _ = info
            found = []

            def cb(hwnd, lparam):
                pid = _wt.DWORD()
                u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                if pid.value == p and u.IsWindowVisible(hwnd):
                    r = _wt.RECT()
                    u.GetClientRect(hwnd, ctypes.byref(r))
                    area = (r.right - r.left) * (r.bottom - r.top)
                    if area > 0:
                        found.append((area, hwnd, r))
                return True

            u.EnumWindows(ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p,
                                             ctypes.c_void_p)(cb), 0)
            if not found:
                return None
            found.sort(reverse=True)
            _, hwnd, r = found[0]
            pt = _wt.POINT(0, 0)
            u.ClientToScreen(hwnd, ctypes.byref(pt))
            return (pt.x, pt.y, r.right - r.left, r.bottom - r.top)
        except Exception:
            return None

    def _start_ocr_worker(self) -> None:
        rect = self._game_client_rect()
        if not rect:
            return
        x, y, w, h = rect
        # 游戏左下角车手面板：坡度在面板第二行（按 1920x1080 实测坐标换算比例）
        rx, ry = x, y + int(h * 0.745)
        rw, rh = int(w * 0.19), int(h * 0.082)
        script = ROOT / "tools" / "pcm2026_ocr.ps1"
        if not script.is_file():
            return
        try:
            self._ocr_proc = subprocess.Popen(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                 "-File", str(script), "-X", str(rx), "-Y", str(ry),
                 "-W", str(rw), "-H", str(rh),
                 "-IntervalMs", str(int(self.cfg.get("ocr_interval", 700)))],
                creationflags=0x08000000,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            self._ocr_proc = None

    def _read_ocr_slope(self):
        """读 build/hud_ocr.json，解析坡度数字。"""
        path = ROOT / "build" / "hud_ocr.json"
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        except Exception:
            return None
        ts = float(data.get("ts", 0)) / 1000.0
        if time.time() - ts > 3.0:
            return None
        text = str(data.get("text", ""))
        # 优先：km/h 后面的数字（坡度所在位置）
        m = re.search(r"km\s*/\s*h\s*(-?\d+(?:[.,]\d+)?)", text, re.I)
        if m:
            try:
                return float(m.group(1).replace(",", "."))
            except ValueError:
                pass
        # 兜底：1~2 位小数的数字（排除速度/心率等大数）
        nums = re.findall(r"-?\d{1,2}[.,]\d", text)
        for n in nums:
            v = float(n.replace(",", "."))
            if abs(v) <= 25:
                return v
        return None

    def stop_ocr_worker(self) -> None:
        proc = getattr(self, "_ocr_proc", None)
        if proc and proc.poll() is None:
            try:
                proc.terminate()
            except Exception:
                pass
        self._ocr_proc = None

    def start_hide_hotkey(self) -> None:
        threading.Thread(target=self._hide_hotkey_loop, daemon=True).start()

    def _hide_hotkey_loop(self) -> None:
        try:
            user32 = ctypes.WinDLL("user32", use_last_error=True)
            user32.RegisterHotKey.restype = wt.BOOL
            if not user32.RegisterHotKey(None, 9, 0x4000, 0x78):  # F9
                return
            msg = wt.MSG()
            while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
                if msg.message == 0x0312:
                    self.root.after(0, self._toggle_visible)
        except Exception:
            pass

    def _toggle_visible(self) -> None:
        try:
            if self.root.state() == "withdrawn":
                self.root.deiconify()
                self.root.attributes("-topmost", True)
                self._pause_hidden = False
                self._pause_hold = True
                self._idle_hidden = False
            else:
                self.root.withdraw()
        except Exception:
            pass

    def _start(self, e):
        self._x, self._y = e.x_root, e.y_root

    def _drag(self, e):
        dx, dy = e.x_root - self._x, e.y_root - self._y
        self._x, self._y = e.x_root, e.y_root
        gx, gy = self.root.winfo_x() + dx, self.root.winfo_y() + dy
        self.root.geometry(f"+{gx}+{gy}")

    def _save_pos(self) -> None:
        try:
            POS_PATH.write_text(json.dumps({"x": self.root.winfo_x(), "y": self.root.winfo_y()}),
                                encoding="utf-8")
        except Exception:
            pass

    def run(self) -> None:
        try:
            self.tick()
            self.root.mainloop()
        finally:
            self.stop_ocr_worker()


def acquire_single_instance() -> bool:
    try:
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.CreateMutexW.restype = wt.HANDLE
        k32.CreateMutexW(None, False, "PCM26_PaimonRaceHUD")
        if ctypes.get_last_error() == 183:
            return False
    except Exception:
        pass
    return True


if __name__ == "__main__":
    if not acquire_single_instance():
        sys.exit(0)
    HUD().run()
