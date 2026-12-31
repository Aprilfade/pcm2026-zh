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
from tkinter import ttk
from collections import deque
from pathlib import Path

from pcm26_log import install_error_log

try:
    import pcm26_story
except Exception:
    pcm26_story = None

try:
    import pcm26_transfer
except Exception:
    pcm26_transfer = None

try:
    import pcm26_rivals
except Exception:
    pcm26_rivals = None

try:
    import pcm26_cards
except Exception:
    pcm26_cards = None

try:
    import pcm26_training
except Exception:
    pcm26_training = None

try:
    import pcm26_career
except Exception:
    pcm26_career = None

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
                  "slope_ocr": 0, "ocr_interval": 700, "slope_source": "profile",
                  "energy_forecast": 1, "story_delay_s": 10, "story_events": 0, "lock_form": 100, "slope_estimate": 0,
                  "compact": 0, "alert_sound": 1, "auto_screenshot": 1,
                  "alert_energy": 25,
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
        try:
            self.root.update_idletasks()
            self._apply_backdrop()
            # 防止窗口超出屏幕（内容变高后旧坐标会把底部顶出屏幕）
            sw = self.root.winfo_screenwidth()
            sh = self.root.winfo_screenheight()
            w = self.root.winfo_width()
            h = self.root.winfo_height()
            nx = max(0, min(px, sw - w - 8))
            ny = max(0, min(py, sh - h - 48))
            if (nx, ny) != (px, py):
                self.root.geometry(f"+{nx}+{ny}")
        except Exception:
            pass

        outer = tk.Frame(self.root, bg="#2a3f57")
        outer.pack(fill="both", expand=True)
        pad = tk.Frame(outer, bg=BG, padx=13, pady=9)
        pad.pack(fill="both", expand=True, padx=1, pady=1)
        head = tk.Frame(pad, bg=BG)
        head.pack(fill="x")
        tk.Label(head, text="✦ 派蒙赛事助手 ✦", fg=PINK, bg=BG,
                 font=("Microsoft YaHei", 11, "bold")).pack(side="left")
        self.gear = tk.Label(head, text="⚙", fg=BLUE, bg=BG, cursor="hand2",
                             font=("Microsoft YaHei", 11))
        self.gear.pack(side="right")
        self.gear.bind("<Button-1>", lambda e: self.open_settings())

        def section(title):
            f = tk.Frame(pad, bg=BG)
            f.pack(fill="x", pady=(6, 0))
            tk.Frame(f, bg="#23344a", height=1).pack(fill="x", pady=(0, 3))
            tk.Label(f, text=title, fg="#6f8fb0", bg=BG,
                     font=("Microsoft YaHei", 8)).pack(anchor="w")
            return f

        sec_real = section("实时数据")
        self.lbl_speed = tk.Label(pad, text="速度 --", fg=ACCENT, bg=BG,
                                  font=("Microsoft YaHei", 20, "bold"))
        self.lbl_speed.pack(anchor="w", pady=(4, 0))
        self.lbl_power = tk.Label(pad, text="功率 --", fg=FG, bg=BG, font=("Microsoft YaHei", 12))
        self.lbl_power.pack(anchor="w")
        self.lbl_wkg = tk.Label(pad, text="W/kg --   强度 --", fg=FG, bg=BG, font=("Microsoft YaHei", 12))
        self.lbl_wkg.pack(anchor="w")
        self.lbl_hr = tk.Label(pad, text="心率 --", fg=FG, bg=BG, font=("Microsoft YaHei", 12))
        self.lbl_hr.pack(anchor="w")

        sec_race = section("赛况")
        self.lbl_grade = tk.Label(pad, text="坡度估算 --", fg=BLUE, bg=BG,
                                  font=("Microsoft YaHei", 11))
        self.lbl_grade.pack(anchor="w")
        self.lbl_climb = tk.Label(pad, text="", fg=BLUE, bg=BG,
                                  font=("Microsoft YaHei", 11))
        self.lbl_climb.pack(anchor="w")
        self.lbl_role = tk.Label(pad, text="", fg="#9fd0ff", bg=BG,
                                 font=("Microsoft YaHei", 10), wraplength=250, justify="left")
        self.lbl_role.pack(anchor="w")

        sec_energy = section("体力")
        self.lbl_energy = tk.Label(pad, text="体力 --", fg=GREEN, bg=BG, font=("Microsoft YaHei", 12))
        self.lbl_energy.pack(anchor="w")
        self.lbl_eta = tk.Label(pad, text="体力预测 --", fg=BLUE, bg=BG, font=("Microsoft YaHei", 12))
        self.lbl_eta.pack(anchor="w")
        self.lbl_rec = tk.Label(pad, text="恢复 --", fg=BLUE, bg=BG, font=("Microsoft YaHei", 12))
        self.lbl_rec.pack(anchor="w")

        sec_career = section("生涯")
        self.lbl_chal = tk.Label(pad, text="挑战 --", fg="#cfe8ff", bg=BG,
                                 font=("Microsoft YaHei", 10), wraplength=250, justify="left")
        self.lbl_chal.pack(anchor="w", pady=(2, 0))
        self.chart = tk.Canvas(pad, width=250, height=74, bg="#0b1220",
                               highlightthickness=0)
        self.chart.pack(anchor="w", pady=(4, 0))
        self.lbl_say = tk.Label(pad, text="派蒙：别慌，先跟着大集团～（F9 隐藏/显示，Ctrl+Alt+D 菜单）", fg=PINK, bg=BG,
                                font=("Microsoft YaHei", 10), wraplength=250, justify="left")
        self.lbl_say.pack(anchor="w", pady=(6, 0))

        self._hud_order = [sec_real, self.lbl_speed, self.lbl_power, self.lbl_wkg, self.lbl_hr,
                           sec_race, self.lbl_grade, self.lbl_climb, self.lbl_role,
                           sec_energy, self.lbl_energy, self.lbl_eta, self.lbl_rec,
                           sec_career, self.lbl_chal, self.chart, self.lbl_say]
        self._hud_pady = {self.lbl_speed: (4, 0), self.lbl_chal: (2, 0),
                          self.chart: (4, 0), self.lbl_say: (6, 0)}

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
        self.apply_compact()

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
        self._low_beep_done = False
        self.profile_finder = None
        self._profile_thread = None
        self._profile_key = None
        self._interview_done = False
        self._buff_done = False
        self._last_rank = None
        self._rank_ts = 0.0
        self._form_offsets = None
        self._form_ts = 0.0
        self._equip_done = False
        self._settings_win = None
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
        key = self._race_key()
        if key and getattr(self, "_finished_key", None) == key:
            return  # 同一场比赛，数据抖动已结算过
        if key:
            self._finished_key = key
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
        try:
            rank_info = getattr(self, "_last_rank", None)
            # ---- 宿敌 & 状态建议 ----
            rival_msg = ""
            advice = ""
            try:
                field = self._server_field_list()
                pd = self._read_dist()
                if pcm26_story is not None and field and pd is not None:
                    st = pcm26_story.load_state()
                    rival = st.get("rival")
                    if not rival:
                        ids = [r for r, _ in field]
                        picked = None
                        try:
                            if pcm26_rivals is not None:
                                picked = pcm26_rivals.pick(ids, self._stage_type())
                        except Exception:
                            picked = None
                        if picked:
                            rid_p, nm, spec = picked
                            pcm26_story.set_rival(rid_p, nm, spec)
                            rival = {"id": rid_p, "name": nm, "specialty": spec}
                        else:
                            near = sorted(field, key=lambda x: abs(x[1] - pd))
                            pick = next((r for r, d in near if abs(d - pd) > 0.5), None)
                            if pick:
                                nm = self._names().get(str(pick), f"车手{pick}")
                                pcm26_story.set_rival(pick, nm)
                                rival = {"id": pick, "name": nm}
                    if rival:
                        rid = int(rival.get("id") or 0)
                        idx = next((i for i, (r2, _) in enumerate(field) if r2 == rid), None)
                        if idx is not None:
                            d_rival = field[idx][1]
                            rrank = sum(1 for _, d in field if d > d_rival + 1.0) + 1
                            prank = sum(1 for _, d in field if d > pd + 1.0) + 1
                            res = pcm26_story.rival_result(rrank, prank)
                            spec = (rival.get("specialty") or "")
                            rival_msg = (f"宿敌 {res['rival']}{('（'+spec+'）') if spec else ''}："
                                         f"{'赢了' if res['won'] else '输了'}"
                                         f"（第 {prank} vs 第 {rrank}）")
                hist = self._load_race_history()
                if isinstance(hist, list):
                    import datetime as _dt
                    cutoff = time.time() - 7 * 86400
                    recent = 0
                    for h in hist:
                        try:
                            t = _dt.datetime.strptime(str(h.get("time", "")), "%Y-%m-%d %H:%M")
                            if t.timestamp() >= cutoff:
                                recent += 1
                        except Exception:
                            continue
                    if recent >= 5:
                        advice = f"最近 7 天比了 {recent} 场，建议休息一场"
                    elif recent <= 1:
                        advice = f"最近 7 天只有 {recent} 场，可以加练"
            except Exception:
                pass
            metrics = {
                "passed": passed,
                "energy_min": st.get("energy_min"),
                "avg_power": avg_p,
                "max_power": st.get("power_max", 0.0),
                "duration": duration,
                "rank": rank_info[0] if rank_info else None,
                "field": rank_info[1] if rank_info else None,
            }
            # 赛后复盘文本（不弹窗）
            try:
                lines = [f"比赛复盘  {report['time']}", ""]
                if rank_info:
                    lines.append(f"名次：第 {rank_info[0]} / {rank_info[1]}")
                lines.append(f"时长：{duration//3600}h{(duration%3600)//60:02d}m")
                lines.append(f"均功率：{avg_p:.0f}W（{avg_wkg:.2f}W/kg）  峰值：{st['power_max']:.0f}W")
                if st.get("energy_min") is not None:
                    lines.append(f"体力最低：{st['energy_min']:.1f}%")
                role_msg = ""
                try:
                    if pcm26_story is not None and rank_info:
                        role = (pcm26_story.load_state().get("role") or "主将")
                        rev = pcm26_story.role_eval(role, rank_info[0])
                        role_msg = rev.get("msg") or ""
                except Exception:
                    pass
                if pcm26_cards is not None and rank_info:
                    gained = pcm26_cards.award(rank_info[0], True)
                    lines.append(f"车队积分 +{gained}（当前 {pcm26_cards.points()}）")
                if pcm26_career is not None:
                    sal = pcm26_career.settle_race(self._wage())
                    lines.append(f"月薪结算：收入 {sal['income']:,} 支出 {sal['costs']:,} 净 {sal['net']:+,}")
                if pcm26_training is not None:
                    tr = pcm26_training.on_race(rank_info[0] if rank_info else None)
                    msg = tr.get("history", [{}])[-1].get("msg") if tr.get("history") else ""
                    if msg:
                        lines.append("训练：" + msg)
                if role_msg:
                    lines.append("车队：" + role_msg)
                if rival_msg:
                    lines.append("宿敌：" + rival_msg)
                if advice:
                    lines.append("建议：" + advice)
                lines.append("")
                lines.append(f"挑战：{passed}/3  奖励 {reward:,}")
                (ROOT / "build" / "race_review.txt").write_text("\n".join(lines), encoding="utf-8")
            except Exception:
                pass
            if not int(self.cfg.get("story_events", 0)):
                raise RuntimeError("story disabled")
            delay = max(0, int(self.cfg.get("story_delay_s", 10) or 0))
            if delay > 0:
                self.lbl_say.config(text=f"派蒙：赛后采访 {delay} 秒后弹出，可以先看成绩～")
                self.root.after(delay * 1000, lambda: self._show_story_card(metrics, 0))
            else:
                self.root.after(0, self._show_story_card, metrics, 0)
        except Exception:
            pass
        shot = self._auto_screenshot()
        if shot:
            self.lbl_say.config(text=f"派蒙：冲线截图已保存（{shot.name}）")
        if rival_msg or advice or role_msg:
            try:
                self.lbl_say.config(text="派蒙：" + (role_msg + ("；" if role_msg and (rival_msg or advice) else "") + rival_msg + ("；" if rival_msg and advice else "") + advice)[:120])
            except Exception:
                pass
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
        if self.ptr:
            self._start_profile_worker()
        return bool(self.ptr)

    # ------------------------------------------------------------ 剖面坡度
    def _spline_len(self):
        try:
            raw = self.mem.rd(self.base + 0xDF3890, 8)
            if len(raw) != 8:
                return None
            sp = struct.unpack("<Q", raw)[0]
            if not (0x10000 < sp < 0x7FFFFFFFFFFF):
                return None
            raw = self.mem.rd(sp + 0x3C, 4)
            if len(raw) != 4:
                return None
            v = struct.unpack("<f", raw)[0]
            return v if 50 < v < 500000 else None
        except Exception:
            return None

    def _read_dist(self):
        try:
            if not (self.mem and self.ptr):
                return None
            raw = self.mem.rd(self.ptr + 0x2C0, 4)
            if len(raw) != 4:
                return None
            v = struct.unpack("<f", raw)[0]
            return v if 0 <= v < 500000 else None
        except Exception:
            return None

    def _u64(self, addr):
        raw = self.mem.rd(addr, 8)
        return struct.unpack("<Q", raw)[0] if len(raw) == 8 else 0

    def _u16(self, addr):
        raw = self.mem.rd(addr, 2)
        return struct.unpack("<H", raw)[0] if len(raw) == 2 else 0

    def _f32(self, addr):
        raw = self.mem.rd(addr, 4)
        return struct.unpack("<f", raw)[0] if len(raw) == 4 else None

    def _server_field_list(self):
        """返回全场 [(rider_id, dist)]，按距离降序（粗略名次）。"""
        try:
            race = self._u64(self.base + 0xDF51D0)
            if not (0x10000 < race < 0x7FFFFFFFFFFF):
                return []
            best = None
            for off in range(0, 0x40000, 0x1000):
                raw = self.mem.rd(race + off, 0x1000)
                if len(raw) != 0x1000:
                    continue
                i = 0
                while i < 0x1000 - 8:
                    q = struct.unpack_from("<Q", raw, i)[0]
                    if not (0x10000 < q < 0x7FFFFFFFFFFF):
                        i += 8
                        continue
                    if not (1 <= self._u16(q + 0x3E8) <= 60000):
                        i += 8
                        continue
                    start_i = i
                    cnt = 0
                    while i < 0x1000 - 8:
                        q2 = struct.unpack_from("<Q", raw, i)[0]
                        if not (0x10000 < q2 < 0x7FFFFFFFFFFF):
                            break
                        if not (1 <= self._u16(q2 + 0x3E8) <= 60000):
                            break
                        cnt += 1
                        i += 8
                    if cnt >= 20 and (best is None or cnt > best[1]):
                        best = (off + start_i, cnt)
                    i = max(i, start_i + 8)
            if not best:
                return []
            arr_off, cnt = best
            out = []
            for i in range(cnt + 10):
                ptr = self._u64(race + arr_off + i * 8)
                if not (0x10000 < ptr < 0x7FFFFFFFFFFF):
                    break
                rid = self._u16(ptr + 0x3E8)
                if not (1 <= rid <= 60000):
                    break
                d = self._f32(ptr + 0x2C0)
                if d is not None:
                    out.append((rid, d))
            out.sort(key=lambda x: -x[1])
            return out
        except Exception:
            return []

    def _server_field_rank(self):
        """按全场车手距离算名次，返回 (名次, 总人数)。"""
        field = self._server_field_list()
        pd = self._read_dist()
        if not field or pd is None:
            return None
        ahead = sum(1 for _, d in field if d > pd + 1.0)
        return ahead + 1, len(field)

    def _stage_type(self):
        """按剖面爬坡数量判断：mountain / hilly / sprint。"""
        pf = getattr(self, "profile_finder", None)
        if pf is None:
            return "hilly"
        try:
            if hasattr(pf, "d") and hasattr(pf, "e"):
                ds, es = pf.d, pf.e
            else:
                run = pf._read_profile(pf.address)
                ds = [d for d, _ in run]
                es = [e for _, e in run]
            if len(ds) < 10:
                return "hilly"
            climbs = 0
            i = 0
            while i < len(ds) - 1:
                if es[i + 1] > es[i]:
                    j = i
                    while j + 1 < len(ds) and es[j + 1] > es[j]:
                        j += 1
                    if es[j] - es[i] >= 120 and ds[j] - ds[i] >= 500:
                        climbs += 1
                    i = j + 1
                else:
                    i += 1
            if climbs >= 3:
                return "mountain"
            if climbs >= 1:
                return "hilly"
            return "sprint"
        except Exception:
            return "hilly"

    def _team_ids(self):
        """从存档读我方车队所有车手 id（缓存）。"""
        if getattr(self, "_team_cache", None) is not None:
            return self._team_cache
        ids = set()
        try:
            import sys as _sys
            _sys.path.insert(0, str(ROOT / "tools"))
            from cdb import read_cdb
            from extract import table_columns
            import pcm2026_procyclist as P
            data = read_cdb(str(P.latest_procyclist_save()))
            dp, cyc, idx, rid = P.procyclist_info(data)
            team = int(cyc["fkIDteam"][idx])
            cols = {c["name"]: c["values"] for c in table_columns(data, "DYN_cyclist")}
            for i, r in enumerate(cols["IDcyclist"]):
                try:
                    if int(cols["fkIDteam"][i]) == team:
                        ids.add(int(r))
                except Exception:
                    continue
            self._team_cache = ids
            self._team_id = team
        except Exception:
            self._team_cache = set()
        return self._team_cache

    def _server_field_ptrs(self):
        """返回 [(ptr, rider_id)]。"""
        out = []
        try:
            race = self._u64(self.base + 0xDF51D0)
            if not (0x10000 < race < 0x7FFFFFFFFFFF):
                return out
            best = None
            for off in range(0, 0x40000, 0x1000):
                raw = self.mem.rd(race + off, 0x1000)
                if len(raw) != 0x1000:
                    continue
                i = 0
                while i < 0x1000 - 8:
                    q = struct.unpack_from("<Q", raw, i)[0]
                    if not (0x10000 < q < 0x7FFFFFFFFFFF):
                        i += 8
                        continue
                    if not (1 <= self._u16(q + 0x3E8) <= 60000):
                        i += 8
                        continue
                    st = i
                    cnt = 0
                    while i < 0x1000 - 8:
                        q2 = struct.unpack_from("<Q", raw, i)[0]
                        if not (0x10000 < q2 < 0x7FFFFFFFFFFF):
                            break
                        if not (1 <= self._u16(q2 + 0x3E8) <= 60000):
                            break
                        cnt += 1
                        i += 8
                    if cnt >= 20 and (best is None or cnt > best[1]):
                        best = (off + st, cnt)
                    i = max(i, st + 8)
            if not best:
                return out
            arr_off, cnt = best
            for i in range(cnt + 10):
                ptr = self._u64(race + arr_off + i * 8)
                if not (0x10000 < ptr < 0x7FFFFFFFFFFF):
                    break
                rid = self._u16(ptr + 0x3E8)
                if not (1 <= rid <= 60000):
                    break
                out.append((ptr, rid))
            return out
        except Exception:
            return out

    def _game_hwnd(self):
        try:
            u = ctypes.windll.user32
            pid = ctypes.c_ulong(0)
            u.GetWindowThreadProcessId(self._hwnd if False else 0, 0)
            res = []
            def cb(h, l):
                p2 = ctypes.c_ulong(0)
                u.GetWindowThreadProcessId(h, ctypes.byref(p2))
                if p2.value == self.pid and u.IsWindowVisible(h):
                    res.append(h)
                return True
            u.EnumWindows(ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)(cb), 0)
            return res[0] if res else 0
        except Exception:
            return 0

    def _tap(self, vk, ctrl=False):
        u = ctypes.windll.user32
        if ctrl:
            u.keybd_event(0x11, 0, 0, 0)
        u.keybd_event(vk, 0, 0, 0)
        u.keybd_event(vk, 0, 2, 0)
        if ctrl:
            u.keybd_event(0x11, 0, 2, 0)

    def _card_rider_ptrs(self):
        mine = self._team_ids()
        me = self._get_player_id()
        team, foes = [], []
        for ptr, rid in self._server_field_ptrs():
            if rid == me:
                continue
            (team if rid in mine else foes).append(ptr)
        return team, foes

    def _apply_energy_pct(self, ptrs, pct: float, max_pct: float = 0.0) -> int:
        n = 0
        for ptr in ptrs:
            try:
                ph = self._u64(ptr + 0x490)
                if not (0x10000 < ph < 0x7FFFFFFFFFFF):
                    continue
                cur_raw = self.mem.rd(ph + 0x4C, 4)
                mx_raw = self.mem.rd(ph + 0x5C, 4)
                if len(cur_raw) != 4 or len(mx_raw) != 4:
                    continue
                cur = struct.unpack("<f", cur_raw)[0]
                mx = struct.unpack("<f", mx_raw)[0]
                if mx <= 0:
                    continue
                if max_pct:
                    mx = mx * (1.0 + max_pct / 100.0)
                    self.mem.wr(ph + 0x5C, struct.pack("<f", mx))
                cur = max(0.0, min(mx, cur + mx * pct / 100.0))
                self.mem.wr(ph + 0x4C, struct.pack("<f", cur))
                n += 1
            except Exception:
                pass
        return n

    def _use_card(self, card: str) -> None:
        if pcm26_cards is None:
            return
        try:
            pcm26_cards.begin_race(str(self._race_key() or id(self)))
        except Exception:
            pass
        ok, msg = pcm26_cards.use(card)
        if not ok:
            self.lbl_say.config(text="派蒙：" + msg)
            return
        team, foes = self._card_rider_ptrs()
        if card == "supply":
            n = self._apply_energy_pct(team, 15.0)
            msg += f"，{n} 名队友受益"
        elif card == "air":
            n = self._apply_energy_pct(team, 25.0, 5.0)
            msg += f"，{n} 名队友受益"
        elif card == "radio":
            n = self._apply_energy_pct(foes, -5.0)
            msg += f"，{n} 名对手受影响"
        st = pcm26_cards.status()
        self.lbl_say.config(text=f"派蒙：{msg}（剩 {st['left']} 张/场）")

    TACTIC_NAMES = {2: "Follow 跟车", 4: "Control 控场", 11: "Attack 进攻",
                    13: "HardenToAttack 硬顶", 23: "Escape 突围", 26: "Protect 保护"}

    def _intervention_addr(self):
        try:
            import json as _j
            import sys as _s
            _s.path.insert(0, str(ROOT / "build"))
            info = _j.loads((ROOT / "build" / "aidrv_info.json").read_text(encoding="utf-8"))
            import ai_cmd
            dll = ai_cmd.module_base(self.pid, ai_cmd.DLL_NAME)
            return (dll + int(info["tactic_data_rva"])) if dll else 0
        except Exception:
            return 0

    def _clear_intervention(self) -> None:
        addr = self._intervention_addr()
        if addr and self.mem:
            try:
                self.mem.wr(addr, struct.pack("<IIII", 0, 0, 0, 0))
            except Exception:
                pass

    def _intervene(self, rider_id: int, tactic: int) -> None:
        addr = self._intervention_addr()
        if not addr or not self.mem:
            self.lbl_say.config(text="派蒙：AI 干预插件未就绪")
            return
        if pcm26_cards is not None:
            ok, msg = pcm26_cards.use("intervene")
            if not ok:
                self.lbl_say.config(text="派蒙：" + msg)
                return
        try:
            self.mem.wr(addr, struct.pack("<IIII", 0x544D4350, 1, int(rider_id), int(tactic)))
            name = self._names().get(str(rider_id), f"车手{rider_id}")
            self.lbl_say.config(text=f"派蒙：已干预 {name} → {self.TACTIC_NAMES.get(tactic, tactic)}")
        except Exception:
            pass

    def open_intervene_window(self) -> None:
        win = tk.Toplevel(self.root)
        win.title("AI 干预（突围集团）")
        win.configure(bg=BG)
        win.geometry("520x560")
        try:
            win.attributes("-topmost", True)
        except Exception:
            pass
        tk.Label(win, text="AI 干预", fg=PINK, bg=BG,
                 font=("Microsoft YaHei", 13, "bold")).pack(anchor="w", padx=14, pady=(12, 2))
        st = pcm26_cards.status() if pcm26_cards else {"points": 0}
        tk.Label(win, text=f"积分 {st['points']} · 每次 2 分 · 只对「突围/被求值」的车手有效",
                 fg=BLUE, bg=BG, font=("Microsoft YaHei", 9)).pack(anchor="w", padx=14)
        tk.Button(win, text="清除干预", command=lambda: (self._clear_intervention(),
                  self.lbl_say.config(text="派蒙：已清除 AI 干预"), win.destroy()),
                  bg="#c9e6b8", fg="#2f5540", relief="flat",
                  font=("Microsoft YaHei", 9)).pack(anchor="w", padx=14, pady=(6, 0))
        body = tk.Frame(win, bg=BG)
        body.pack(fill="both", expand=True, padx=14, pady=(8, 0))
        field = self._server_field_ptrs()
        rows = []
        for ptr, rid in field:
            d = self._f32(ptr + 0x2C0)
            tac = struct.unpack("<i", self.mem.rd(ptr + 0x6A4, 4))[0] if self.mem else 31
            rows.append((rid, d or 0, tac))
        rows.sort(key=lambda x: -x[1])
        names = self._names()
        for rid, d, tac in rows[:12]:
            nm = names.get(str(rid), f"车手{rid}")
            line = tk.Frame(body, bg=BG)
            line.pack(fill="x", pady=1)
            tk.Label(line, text=f"{nm}   {d/1000:.1f}km  当前战术 {tac}", fg=FG, bg=BG,
                     font=("Microsoft YaHei", 8), anchor="w", width=32).pack(side="left")
            for label, t in (("进攻", 11), ("硬顶", 13), ("跟车", 2)):
                tk.Button(line, text=label, command=lambda r=rid, tt=t: (self._intervene(r, tt), win.destroy()),
                          bg="#7fb8e8", fg="white", relief="flat",
                          font=("Microsoft YaHei", 8), padx=4, pady=1).pack(side="left", padx=2)

    def open_cards_window(self) -> None:
        if pcm26_cards is None:
            return
        win = tk.Toplevel(self.root)
        win.title("车队战术卡")
        win.configure(bg=BG)
        win.geometry("420x380")
        try:
            win.attributes("-topmost", True)
        except Exception:
            pass
        st = pcm26_cards.status()
        tk.Label(win, text="车队战术卡", fg=PINK, bg=BG,
                 font=("Microsoft YaHei", 13, "bold")).pack(anchor="w", padx=14, pady=(12, 2))
        tk.Label(win, text=f"积分 {st['points']} · 本场剩 {st['left']} 张",
                 fg=BLUE, bg=BG, font=("Microsoft YaHei", 10)).pack(anchor="w", padx=14)
        body = tk.Frame(win, bg=BG)
        body.pack(fill="x", padx=14, pady=(10, 0))
        for key, c in pcm26_cards.CARDS.items():
            txt = f"{c['name']}（{c['cost']} 积分）\n{c['desc']}"

            def use(k=key):
                self._use_card(k)
                win.destroy()

            tk.Button(body, text=txt, command=use, bg="#7fb8e8", fg="white",
                      relief="flat", anchor="w", justify="left", wraplength=380,
                      font=("Microsoft YaHei", 9), padx=8, pady=4).pack(fill="x", pady=2)
        tk.Label(win, text="每场最多 2 张；积分靠名次赚（冠军 +5 / 领奖台 +3 / 前十 +2 / 完赛 +1）",
                 fg=BLUE, bg=BG, font=("Microsoft YaHei", 8), wraplength=380,
                 justify="left").pack(anchor="w", padx=14, pady=(8, 0))

    def _send_team_keys(self, kind: str) -> int:
        """用游戏快捷键给队友下指令：attack/pace/rotate/hold。"""
        hwnd = self._game_hwnd()
        if not hwnd:
            self.lbl_say.config(text="派蒙：没找到游戏窗口")
            return 0
        u = ctypes.windll.user32
        k32 = ctypes.windll.kernel32
        try:
            fg = u.GetForegroundWindow()
            tid_fg = u.GetWindowThreadProcessId(ctypes.c_void_p(fg), None)
            tid_my = k32.GetCurrentThreadId()
            u.AttachThreadInput(tid_my, tid_fg, True)
            u.ShowWindow(ctypes.c_void_p(hwnd), 9)
            u.SetForegroundWindow(ctypes.c_void_p(hwnd))
            u.AttachThreadInput(tid_my, tid_fg, False)
        except Exception:
            u.ShowWindow(hwnd, 9)
            u.SetForegroundWindow(hwnd)
        time.sleep(0.2)
        if u.GetForegroundWindow() != hwnd:
            self.lbl_say.config(text="派蒙：切不到游戏窗口，请先点一下游戏")
            return 0
        # 选中队友 1~9
        for vk in (0x61, 0x62, 0x63, 0x64, 0x65, 0x66, 0x67, 0x68, 0x69):
            self._tap(vk, ctrl=True)
            time.sleep(0.03)
        key = {"attack": 0x51, "rotate": 0x52, "pace": 0x54, "hold": 0x57}.get(kind, 0x51)
        self._tap(key)
        name = {"attack": "进攻", "rotate": "轮换领骑", "pace": "持续领骑", "hold": "保持位置"}[kind]
        self.lbl_say.config(text=f"派蒙：已给队友下发「{name}」")
        return 1

    def _send_team_order(self, order: int, label: str = "") -> int:
        """给我方 AI 队友写战术指令：0=正常 1=进攻 2=跟车/等待。"""
        mine = self._team_ids()
        if not mine or not self.mem:
            return 0
        n = 0
        for ptr, rid in self._server_field_ptrs():
            if rid not in mine or rid == self._get_player_id():
                continue
            try:
                self.mem.wr(ptr + 0x3A8, struct.pack("<I", int(order)))
                n += 1
            except Exception:
                pass
        if n:
            self.lbl_say.config(text=f"派蒙：已给 {n} 名队友下发指令「{label or order}」")
        else:
            self.lbl_say.config(text="派蒙：没找到可下指令的队友")
        return n

    def _get_player_id(self):
        try:
            raw = self.mem.rd(self.ptr + 0x3E8, 2)
            return struct.unpack("<H", raw)[0] if len(raw) == 2 else 0
        except Exception:
            return 0

    def _names(self):
        if getattr(self, "_name_cache", None) is None:
            try:
                self._name_cache = json.loads(
                    (ROOT / "build" / "rider_names.json").read_text(encoding="utf-8"))
            except Exception:
                self._name_cache = {}
        return self._name_cache

    def _load_race_history(self):
        try:
            return json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
        except Exception:
            return []

    def _start_profile_worker(self) -> None:
        if getattr(self, "_profile_thread", None):
            return
        if not (self.pid and self.mem):
            return

        def work():
            try:
                import sys
                sys.path.insert(0, str(ROOT / "tools"))
                from pcm26_stage_profile import Mem as PMem, MemProfileFinder
                spline = self._spline_len()
                cache_path = ROOT / "build" / "hud_profile_cache.json"
                try:
                    cache = json.loads(cache_path.read_text(encoding="utf-8"))
                except Exception:
                    cache = {}
                from pcm26_stage_profile import find_cds_by_length, CdsProfileFinder
                key = f"{self.pid}:{self.base}:{spline}"
                if cache.get("key") == key:
                    try:
                        caddr = str(cache.get("addr") or "")
                        if caddr.startswith("cds:"):
                            self.profile_finder = CdsProfileFinder(caddr[4:])
                            return
                        addr = int(caddr, 16)
                        f = MemProfileFinder(PMem(self.pid))
                        f.address = addr
                        if f.slope_at(100.0, 20.0) is not None:
                            self.profile_finder = f
                            return
                    except Exception:
                        pass
                f = MemProfileFinder(PMem(self.pid))
                if f.find(spline):
                    self.profile_finder = f
                    try:
                        cache_path.write_text(json.dumps({
                            "key": key, "addr": hex(f.address),
                            "points": f.points, "length": f.length,
                        }, ensure_ascii=False), encoding="utf-8")
                    except Exception:
                        pass
                    return
                # 内存剖面没找到：按赛道长度匹配 .cds 剖面兜底
                if spline:
                    hit = find_cds_by_length(spline, tol=max(30.0, spline * 0.005))
                    if hit:
                        self.profile_finder = CdsProfileFinder(hit[0])
                        try:
                            cache_path.write_text(json.dumps({
                                "key": key, "addr": f"cds:{hit[0]}",
                                "points": self.profile_finder.points,
                                "length": self.profile_finder.length,
                            }, ensure_ascii=False), encoding="utf-8")
                        except Exception:
                            pass
            except Exception:
                pass

        self._profile_thread = threading.Thread(target=work, daemon=True)
        self._profile_thread.start()

    def _climb_table(self):
        """从比赛对象读爬坡表：[(start, end, length, gain, avg_pct)]"""
        try:
            race = self._u64(self.base + 0xDF51D0)
            if not (0x10000 < race < 0x7FFFFFFFFFFF):
                return []
            climbs = self._u64(race + 0x8D8)
            if not (0x10000 < climbs < 0x7FFFFFFFFFFF):
                return []
            beg = self._u64(climbs + 0x1B8)
            end = self._u64(climbs + 0x1C0)
            n = max(0, min((end - beg) // 20, 300)) if end > beg else 0
            raw = self.mem.rd(beg, n * 20)
            out = []
            for i in range(n):
                st, en, ln, gain, avg = struct.unpack_from("<5f", raw, i * 20)
                out.append((st, en, ln, gain, avg * 100.0))
            return out
        except Exception:
            return []

    def _update_role_hint(self):
        if pcm26_story is None:
            return
        try:
            st = pcm26_story.load_state()
            role = st.get("role") or "主将"
            rival = (st.get("rival") or {})
            rname = rival.get("name") or "对手"
            stype = self._stage_type()
            dist = self._read_dist()
            climbs = self._climb_table()
            near = None
            if dist is not None and climbs:
                near = min((c for c in climbs if c[0] > dist), key=lambda c: c[0], default=None)
            if role == "主将":
                if near and near[0] - dist <= 1500:
                    txt = f"车队指令（主将）：进坡前卡位，盯住 {rname}"
                else:
                    txt = f"车队指令（主将）：保存体力，最后爬坡再发力"
            elif role == "副将":
                if near and near[0] - dist <= 1500:
                    txt = "车队指令（副将）：领骑控速，把主将送到坡前"
                else:
                    txt = f"车队指令（副将）：保护主将，盯防 {rname}"
            else:
                txt = "车队指令（自由人）：找机会突围，注意体力"
            self.lbl_role.config(text=txt)
        except Exception:
            pass

    def _update_climb_hint(self):
        if not int(self.cfg.get("climb_hint", 1)) or not self.ptr:
            return
        dist = self._read_dist()
        if dist is None:
            return
        climbs = self._climb_table()
        if not climbs:
            self.lbl_climb.config(text="")
            return
        # 正在爬坡
        for st, en, ln, gain, avg in climbs:
            if st <= dist <= en:
                left = max(0.0, en - dist)
                self.lbl_climb.config(
                    text=f"爬坡中：剩余 {left/1000:.2f}km，坡度均 {avg:.1f}%，爬升 {gain:.0f}m",
                    fg=WARN)
                return
        # 前方最近爬坡
        nxt = min((c for c in climbs if c[0] > dist), key=lambda c: c[0], default=None)
        if not nxt:
            self.lbl_climb.config(text="")
            return
        st, en, ln, gain, avg = nxt
        ahead = st - dist
        if ahead <= 5500:
            self.lbl_climb.config(
                text=f"前方爬坡：{ahead/1000:.1f}km 后，长 {ln/1000:.1f}km，均 {avg:.1f}%，爬升 {gain:.0f}m",
                fg=(WARN if ahead <= 800 else FG))
        else:
            self.lbl_climb.config(text=f"下一个爬坡：{ahead/1000:.1f}km 后（均 {avg:.1f}%）", fg=BLUE)

    def _race_key(self):
        try:
            return self._u64(self.base + 0xDF51D0) if self.mem else 0
        except Exception:
            return 0

    def _init_form_lock(self):
        if self._form_offsets is not None:
            return
        if not (self.ptr and self.mem) or self.cfg.get("lock_form") is None:
            return
        try:
            target = float(self.cfg.get("lock_form"))
        except Exception:
            return
        offs = []
        for off in (0x820, 0x13D8, 0x1F90):
            raw = self.mem.rd(self.ptr + off, 4)
            if len(raw) != 4:
                return
            v = struct.unpack("<f", raw)[0]
            if not (0.0 <= v <= 150.0):
                return
            offs.append((off, target))
        self._form_offsets = offs

    def _reset_intervention(self):
        try:
            self._clear_intervention()
        except Exception:
            pass

    def _apply_camp(self):
        if getattr(self, "_camp_done", False) or pcm26_career is None:
            return
        if not (self.mem and getattr(self, "_physio", 0)):
            return
        self._camp_done = True
        try:
            if not pcm26_career.consume_camp():
                return
            mx_raw = self.mem.rd(self._physio + BLUE_MAX, 4)
            if len(mx_raw) == 4:
                mx = struct.unpack("<f", mx_raw)[0]
                self.mem.wr(self._physio + BLUE_MAX, struct.pack("<f", mx * 1.03))
        except Exception:
            pass

    def _apply_equipment(self):
        if getattr(self, "_equip_done", False) or pcm26_career is None:
            return
        if not (self.mem and getattr(self, "_physio", 0)):
            return
        self._equip_done = True
        try:
            b = pcm26_career.total_bonus()
            if pcm26_training is not None:
                tb = pcm26_training.bonus()
                for k in list(b):
                    b[k] = b.get(k, 0.0) + tb.get(k, 0.0)
            cur_raw = self.mem.rd(self._physio + BLUE_CUR, 4)
            mx_raw = self.mem.rd(self._physio + BLUE_MAX, 4)
            if len(cur_raw) != 4 or len(mx_raw) != 4:
                return
            cur = struct.unpack("<f", cur_raw)[0]
            mx = struct.unpack("<f", mx_raw)[0]
            if b.get("energy_max_pct"):
                mx = mx * (1.0 + b["energy_max_pct"] / 100.0)
                self.mem.wr(self._physio + BLUE_MAX, struct.pack("<f", mx))
            if b.get("energy_pct"):
                cur = min(mx, cur + mx * b["energy_pct"] / 100.0)
            self.mem.wr(self._physio + BLUE_CUR, struct.pack("<f", cur))
            if b.get("regen_pct"):
                self._regen = {"pct": b["regen_pct"], "until": time.time() + 600.0,
                               "accum": 0.0, "last": time.time()}
        except Exception:
            pass

    def _lock_form(self):
        if not self._form_offsets or not self.ptr:
            return
        now = time.time()
        if now - self._form_ts < 1.0:
            return
        self._form_ts = now
        for off, target in self._form_offsets:
            try:
                self.mem.wr(self.ptr + off, struct.pack("<f", target))
            except Exception:
                pass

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

    # ---------------------------------------------------------------- 体力-坡度联动
    def _fit_energy_model(self):
        """拟合体力变化率(%/s) = k*功率 + c；返回 (k, c) 或 None。"""
        now = time.time()
        hist = [x for x in self.hist if x[3] is not None and now - x[0] <= 150]
        if len(hist) < 30:
            return None
        pairs = []
        for (t0, p0, _, e0), (t1, p1, _, e1) in zip(hist, hist[1:]):
            dt = t1 - t0
            if dt < 0.5 or dt > 8.0:
                continue
            if p0 is None or p1 is None or p0 < 0 or p1 < 0:
                continue
            pairs.append(((p0 + p1) / 2.0, (e1 - e0) / dt))
        if len(pairs) < 15:
            return None
        n = len(pairs)
        sx = sum(x for x, _ in pairs)
        sy = sum(y for _, y in pairs)
        sxx = sum(x * x for x, _ in pairs)
        sxy = sum(x * y for x, y in pairs)
        den = n * sxx - sx * sx
        if abs(den) < 1e-6:
            return None
        k = (n * sxy - sx * sy) / den
        c = (sy - k * sx) / n
        if k >= 0:
            return None
        return k, c

    def _recent_energy_rate(self):
        """最近 45 秒的体力变化率(%/s) 与平均功率。"""
        now = time.time()
        recent = [x for x in self.hist if x[3] is not None and now - x[0] <= 45]
        if len(recent) < 8:
            return None
        dt = recent[-1][0] - recent[0][0]
        if dt <= 2:
            return None
        rate = (recent[-1][3] - recent[0][3]) / dt
        powers = [x[1] for x in recent if x[1] is not None and x[1] >= 0]
        if len(powers) < 5:
            return None
        return rate, sum(powers) / len(powers)

    def _speed_for_power(self, power, grade_pct, scale: float = 1.0):
        """给定功率和坡度，解稳定速度（m/s）。scale 用于按实测速度校准。"""
        m = float(self.cfg.get("weight_kg", 69) or 69)
        cda = float(self.cfg.get("climb_cda", 0.35) or 0.35)
        crr = float(self.cfg.get("climb_crr", 0.005) or 0.005)
        g, rho = 9.81, 1.225
        sin_t = grade_pct / 100.0
        p = max(0.0, power) / max(0.2, scale)

        def f(v):
            return (m * g * sin_t + crr * m * g) * v + 0.5 * rho * cda * v ** 3 - p

        lo, hi = 0.3, 35.0
        for _ in range(28):
            mid = (lo + hi) / 2.0
            if f(mid) > 0:
                hi = mid
            else:
                lo = mid
        return (lo + hi) / 2.0

    def forecast_to_climb(self, pct, dist, power, speed=None):
        """按当前功率 + 前方剖面积分，预测到达坡顶时的体力。"""
        if pct is None or dist is None or power is None:
            return None
        pf = getattr(self, "profile_finder", None)
        if pf is None:
            return None
        try:
            climb = pf.next_climb(dist)
            is_climb = bool(climb)
            if climb:
                start, end, gain, avg = climb
            else:
                start, end, gain, avg = dist, dist + 2000.0, 0.0, 0.0
            if end <= dist + 30:
                return None
            model = self._fit_energy_model()
            k = c = None
            if model:
                k, c = model
            else:
                rr = self._recent_energy_rate()
                if rr:
                    rate_now, p_now = rr
                    if p_now > 55 and rate_now < -1e-5:
                        k = rate_now / (p_now - 50.0)
                        c = -50.0 * k
                if k is None:
                    # 默认模型：200W 约 -0.06%/s
                    k, c = -0.0006, 0.06
                if k >= 0:
                    return None
            cur = float(pct)
            pos = float(dist)
            t = 0.0
            step = 50.0
            # 按当前速度校准空气阻力/滚阻，避免预测速度偏离实际
            scale = 1.0
            try:
                if speed and speed > 2.0 and power > 20:
                    g0 = pf.slope_at(dist) or 0.0
                    m = float(self.cfg.get("weight_kg", 69) or 69)
                    cda = float(self.cfg.get("climb_cda", 0.35) or 0.35)
                    crr = float(self.cfg.get("climb_crr", 0.005) or 0.005)
                    sin_t = g0 / 100.0
                    p_model = (m * 9.81 * sin_t + crr * m * 9.81) * speed + 0.5 * 1.225 * cda * speed ** 3
                    if p_model > 5:
                        scale = max(0.2, min(5.0, power / p_model))
            except Exception:
                scale = 1.0
            while pos < end and t < 5400:
                grade = pf.slope_at(pos) or 0.0
                v = self._speed_for_power(power, grade, scale)
                ds = min(step, end - pos)
                dt = ds / max(1.5, v)
                cur += (k * power + c) * dt
                cur = min(100.0, max(0.0, cur))
                pos += ds
                t += dt
            return cur, t, start, end, gain, avg, is_climb
        except Exception:
            return None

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
        """优先内存剖面（与游戏面板一致）；其次 OCR；最后功率/速度估算。"""
        if not int(self.cfg.get("climb_hint", 1)):
            self.lbl_grade.config(text="")
            return
        dist = self._read_dist()
        pf = getattr(self, "profile_finder", None)
        if pf is not None and dist is not None:
            g = pf.slope_at(dist, 20.0)
            if g is not None and -30.0 <= g <= 30.0:
                self._grade_val = g
                if g >= 1.0:
                    self.lbl_grade.config(text=f"坡度 {g:+.1f}%（爬坡）", fg=WARN)
                elif g <= -1.0:
                    self.lbl_grade.config(text=f"坡度 {g:+.1f}%（下坡）", fg=ACCENT)
                else:
                    self.lbl_grade.config(text=f"坡度 {g:+.1f}%（平路）", fg=FG)
                return
        # 剖面没就绪/异常：不显示瞎猜的数字，等剖面
        if pf is None and int(self.cfg.get("slope_estimate", 0)):
            pass  # 下面走估算
        else:
            self.lbl_grade.config(text="坡度 --（剖面未就绪）", fg=BLUE)
            return
        if int(self.cfg.get("slope_ocr", 1)):
            ocr = self._read_ocr_slope()
            if ocr is not None and not (-30 <= ocr <= 30):
                ocr = None
            prev = getattr(self, "_ocr_prev_slope", None)
            if (ocr is not None and prev is not None
                    and abs(ocr - prev) > 12 and now - getattr(self, "_ocr_prev_ts", 0) < 1.0):
                ocr = None  # 单帧大跳变先不采信
            if ocr is not None:
                self._ocr_prev_slope = ocr
                self._ocr_prev_ts = now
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
            c.create_rectangle(0, 0, w, h, fill="#0b1220", outline="", width=0)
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
                # 面积填充（阶梯半透明感）+ 发光主线
                area = list(pts) + [pts[-2], h - 5, pts[0], h - 5]
                c.create_polygon(*area, fill="#0f2436", outline="")
                c.create_line(*pts, fill="#1b4f72", width=5, smooth=True)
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
                        self._reset_intervention()
                    key_now = self._race_key()
                    if (key_now and getattr(self, "_race_key_cached", None)
                            and key_now != self._race_key_cached):
                        self._finished_key = None
                        self.reset_race()
                    self._race_key_cached = key_now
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
                        fc_text = None
                        if int(self.cfg.get("energy_forecast", 1)):
                            now_ts = time.time()
                            cache = getattr(self, "_fc_cache", None)
                            if cache and now_ts - cache[0] < 1.5:
                                fc_text = cache[1]
                            else:
                                try:
                                    fc = self.forecast_to_climb(pct, self._read_dist(), power, speed)
                                except Exception:
                                    fc = None
                                if fc:
                                    cur, t, start, end, gain, avg, is_climb = fc
                                    left_km = max(0.0, end - (self._read_dist() or 0)) / 1000.0
                                    if is_climb:
                                        fc_text = f"体力预测：坡顶约 {cur:.0f}%（{left_km:.1f}km，约 {t/60:.0f} 分）"
                                    else:
                                        fc_text = f"体力预测：{left_km:.1f}km 后约 {cur:.0f}%（约 {t/60:.0f} 分）"
                                    self._fc_cache = (now_ts, fc_text)
                                    self._fc_low = cur < 20
                        if fc_text:
                            self.lbl_eta.config(text=fc_text, fg=WARN if getattr(self, "_fc_low", False) else BLUE)
                        elif eta is None:
                            self.lbl_eta.config(text="体力预测：节奏平稳", fg=BLUE)
                        else:
                            txt = f"体力预测：还能撑约 {eta:.0f} 分钟" if eta >= 1 else f"体力预测：不到 1 分钟！"
                            self.lbl_eta.config(text=txt, fg=WARN if eta < 2 else BLUE)
                    if now - getattr(self, "_climb_ts", 0) > 2.0:
                        self._climb_ts = now
                        self._update_climb_hint()
                        self._update_role_hint()
                    if now - getattr(self, "_rank_ts", 0) > 2.0:
                        self._rank_ts = now
                        self._last_rank = self._server_field_rank()
                    self._apply_equipment()
                    self._apply_camp()
                    self._init_form_lock()
                    self._lock_form()
                    self._apply_pending_buff()
                    self._apply_regen()
                    self._low_energy_alert(pct)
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
        # 游戏左下角车手面板：坡度在面板第二行（1920x1080 实测 X≈55 Y≈810 W≈220 H≈55）
        rx = x + int(w * 0.028)
        ry = y + int(h * 0.748)
        rw = int(w * 0.116)
        rh = int(h * 0.052)
        script = ROOT / "tools" / "pcm2026_ocr.ps1"
        if not script.is_file():
            return
        try:
            self._ocr_proc = subprocess.Popen(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                 "-File", str(script), "-X", str(rx), "-Y", str(ry),
                 "-W", str(rw), "-H", str(rh),
                 "-IntervalMs", str(int(self.cfg.get("ocr_interval", 700))),
                 "-Scale", "3"],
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
        # 归一化 OCR 的易混字符，然后按「速度, 坡度, ...」取第二个数字
        norm = text.replace("．", ".").replace("，", ".").replace(",", ".").replace(" ", "")
        nums = re.findall(r"-?\d+(?:\.\d+)?", norm)
        if len(nums) >= 2:
            try:
                v = float(nums[1])
            except ValueError:
                v = None
            if v is not None and abs(v) <= 60:
                # 丢小数点："103" → 10.3
                if abs(v) > 30 and abs(v) < 300:
                    v = v / 10.0
                return v
        # 兜底：正文里的小数（1~2 位整数 + 小数）
        for n in re.findall(r"-?\d{1,2}[.]\d", norm):
            try:
                v = float(n)
            except ValueError:
                continue
            if abs(v) <= 30:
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

    # ---------------------------------------------------------------- 设置/紧凑
    def apply_compact(self) -> None:
        """简洁模式：只留速度/功率/心率/体力。"""
        order = getattr(self, "_hud_order", None)
        if order is None:
            return
        for w in order:
            try:
                w.pack_forget()
            except Exception:
                pass
        if int(self.cfg.get("compact", 0)):
            keep = (self.lbl_speed, self.lbl_power, self.lbl_hr, self.lbl_energy)
        else:
            keep = tuple(order)
        for w in keep:
            pady = self._hud_pady.get(w, (0, 0))
            w.pack(anchor="w", pady=pady)
        try:
            self._fit_window()
        except Exception:
            pass

    def _plugin_installed(self) -> bool:
        try:
            dll = Path(r"D:\Steam\steamapps\common\Pro Cycling Manager 2026\PCM\Binaries\Win64\GameCyclingDLL_Master.dll")
            data = dll.read_bytes()
            return b".aidrv" in data
        except Exception:
            return False

    def open_settings(self) -> None:
        if self._settings_win is not None and self._settings_win.winfo_exists():
            self._settings_win.lift()
            return
        win = tk.Toplevel(self.root)
        win.title("赛事助手设置（Ctrl+Alt+D）")
        win.configure(bg=BG)
        win.geometry("520x420")
        win.resizable(False, False)
        try:
            win.attributes("-topmost", True)
        except Exception:
            pass
        self._settings_win = win

        style = ttk.Style(win)
        try:
            style.theme_use("default")
        except Exception:
            pass
        style.configure("TNotebook", background=BG, borderwidth=0)
        style.configure("TNotebook.Tab", background="#1b2635", foreground="#cfe8ff",
                        padding=(16, 6), font=("Microsoft YaHei", 9))
        style.map("TNotebook.Tab",
                  background=[("selected", "#31527a")],
                  foreground=[("selected", "#ffffff")])

        nb = ttk.Notebook(win)
        nb.pack(fill="both", expand=True, padx=10, pady=(10, 4))
        tabs = {}
        for name in ("常规", "显示", "生涯"):
            f = tk.Frame(nb, bg=BG)
            nb.add(f, text=name)
            tabs[name] = f

        vars_ = {}

        def row(parent, text):
            f = tk.Frame(parent, bg=BG)
            f.pack(fill="x", padx=12, pady=4)
            tk.Label(f, text=text, fg=FG, bg=BG, width=15, anchor="w",
                     font=("Microsoft YaHei", 10)).pack(side="left")
            return f

        for key, label, default in (
            ("weight_kg", "体重(kg)", 69.0),
            ("max_hr", "最大心率", 190.0),
            ("alert_energy", "体力告警(%)", 25),
            ("story_delay_s", "采访延迟(秒)", 10),
        ):
            f = row(tabs["常规"], label)
            var = tk.StringVar(value=str(self.cfg.get(key, default)))
            tk.Entry(f, textvariable=var, width=10, bg="#0f1724", fg=FG,
                     insertbackground=FG, relief="flat").pack(side="left", ipady=2)
            vars_[key] = var

        for key, label in (
            ("slope_ocr", "坡度用 OCR 读游戏"),
            ("auto_hide", "暂停/退出自动隐藏"),
            ("show_chart", "显示功率曲线"),
            ("climb_hint", "显示坡度/爬坡"),
            ("compact", "简洁模式"),
            ("alert_sound", "体力低告警音"),
            ("auto_screenshot", "冲线自动截图"),
            ("energy_forecast", "体力-坡度预测"),
            ("story_events", "赛后剧情/采访"),
        ):
            f = row(tabs["显示"], label)
            var = tk.IntVar(value=1 if int(self.cfg.get(key, 1)) else 0)
            tk.Checkbutton(f, variable=var, bg=BG, activebackground=BG, fg=FG,
                           selectcolor="#1b2635", activeforeground=FG).pack(side="left")
            vars_[key] = var

        role_var = tk.StringVar(value=(pcm26_story.load_state().get("role") if pcm26_story else "主将") or "主将")
        role_f = tk.Frame(tabs["生涯"], bg=BG)
        role_f.pack(fill="x", padx=12, pady=(8, 2))
        tk.Label(role_f, text="车队角色", fg=FG, bg=BG, width=15, anchor="w",
                 font=("Microsoft YaHei", 10)).pack(side="left")
        om = tk.OptionMenu(role_f, role_var, "主将", "副将", "自由人")
        om.configure(bg="#1b2635", fg=FG, activebackground="#2a3a4f", highlightthickness=0)
        om.pack(side="left")

        def _role_changed(*_):
            try:
                if pcm26_story is not None:
                    pcm26_story.set_role(role_var.get())
                    self.lbl_say.config(text=f"派蒙：车队角色改为「{role_var.get()}」")
            except Exception:
                pass
        role_var.trace_add("write", _role_changed)

        entries = [("战术卡", self.open_cards_window)]
        if self._plugin_installed():
            entries.append(("AI干预（实验）", self.open_intervene_window))
        if int(self.cfg.get("experimental_teamkeys", 0)):
            entries += [("队友：领骑", lambda: self._send_team_keys("pace")),
                        ("队友：轮换领骑", lambda: self._send_team_keys("rotate")),
                        ("队友：保持", lambda: self._send_team_keys("hold"))]
        entries += [("转会期", self.open_transfer_window),
                    ("经纪人", self.open_agent_window),
                    ("装备商店", self.open_shop_window),
                    ("训练", self.open_training_window),
                    ("财务", self.open_finance_window)]

        menu = tk.Frame(tabs["生涯"], bg=BG)
        menu.pack(fill="x", padx=10, pady=(8, 2))
        for c in range(3):
            menu.columnconfigure(c, weight=1)
        for i, (txt2, cmd) in enumerate(entries):
            tk.Button(menu, text=txt2, command=cmd, bg="#7fb8e8", fg="white",
                      relief="flat", font=("Microsoft YaHei", 9), padx=6, pady=6
                      ).grid(row=i // 3, column=i % 3, sticky="ew", padx=2, pady=2)
        tk.Label(tabs["生涯"], text="车队角色影响赛后评估；战术卡/训练/财务都在这里进。",
                 fg=BLUE, bg=BG, font=("Microsoft YaHei", 8)).pack(anchor="w", padx=12, pady=(6, 0))

        def save():
            try:
                self.cfg["weight_kg"] = max(40.0, min(120.0, float(vars_["weight_kg"].get())))
                self.cfg["max_hr"] = max(120.0, min(230.0, float(vars_["max_hr"].get())))
                self.cfg["alert_energy"] = max(5.0, min(80.0, float(vars_["alert_energy"].get())))
                self.cfg["story_delay_s"] = max(0.0, min(120.0, float(vars_["story_delay_s"].get())))
                for key in ("slope_ocr", "auto_hide", "show_chart", "climb_hint",
                            "compact", "alert_sound", "auto_screenshot", "energy_forecast",
                            "story_events"):
                    self.cfg[key] = int(vars_[key].get())
                CONFIG_PATH.write_text(json.dumps(self.cfg, ensure_ascii=False, indent=1),
                                       encoding="utf-8")
                self.apply_compact()
                self.lbl_say.config(text="派蒙：设置已保存")
            except Exception as e:
                self.lbl_say.config(text=f"保存失败：{e}")
            win.destroy()

        btns = tk.Frame(win, bg=BG)
        btns.pack(fill="x", padx=16, pady=(2, 10))
        tk.Button(btns, text="保存", command=save, bg="#7fb8e8", fg="white",
                  relief="flat", font=("Microsoft YaHei", 10), padx=18, pady=4).pack(side="left")
        tk.Button(btns, text="取消", command=win.destroy, bg="#c9e6b8", fg="#2f5540",
                  relief="flat", font=("Microsoft YaHei", 10), padx=18, pady=4
                  ).pack(side="left", padx=8)
        tk.Label(win, text="F9 隐藏/显示 · Ctrl+Alt+D 打开本菜单", fg=BLUE, bg=BG,
                 font=("Microsoft YaHei", 8)).pack(anchor="w", padx=16, pady=(0, 6))

    def open_transfer_window(self) -> None:
        if pcm26_transfer is None:
            return
        if getattr(self, "_transfer_win", None) and self._transfer_win.winfo_exists():
            self._transfer_win.lift()
            return
        try:
            data = pcm26_transfer.ensure_offers()
        except Exception as e:
            self.lbl_say.config(text=f"派蒙：转会数据读取失败（{e}）")
            return
        player = data.get("player") or {}
        offers = data.get("offers") or []
        blocked = data.get("blocked") or ""
        win = tk.Toplevel(self.root)
        self._transfer_win = win
        win.title("转会期")
        win.configure(bg=BG)
        win.geometry("460x460")
        try:
            win.attributes("-topmost", True)
        except Exception:
            pass
        tk.Label(win, text="转会期", fg=PINK, bg=BG,
                 font=("Microsoft YaHei", 13, "bold")).pack(anchor="w", padx=14, pady=(12, 4))
        next_team = player.get("next_team_name") or ""
        tk.Label(win, text=f"{player.get('rider_name','')}  ·  {player.get('team_name','?')}"
                           f"  ·  {int(player.get('wage') or 0):,} €/月",
                 fg=BLUE, bg=BG, font=("Microsoft YaHei", 9),
                 wraplength=430, justify="left").pack(anchor="w", padx=14)
        if next_team:
            tk.Label(win, text=f"下赛季已签：{next_team}", fg=GREEN, bg=BG,
                     font=("Microsoft YaHei", 9), wraplength=430,
                     justify="left").pack(anchor="w", padx=14)
        if blocked:
            tk.Label(win, text=f"合同期内暂无转会报价（下赛季已签：{blocked}）",
                     fg=WARN, bg=BG, font=("Microsoft YaHei", 10),
                     wraplength=420, justify="left").pack(anchor="w", padx=14, pady=(12, 4))
            tk.Label(win, text="等这份合同到期后再开放转会谈判。",
                     fg=BLUE, bg=BG, font=("Microsoft YaHei", 9)).pack(anchor="w", padx=14)
            return
        tk.Label(win, text="收到的报价：", fg=FG, bg=BG,
                 font=("Microsoft YaHei", 10)).pack(anchor="w", padx=14, pady=(10, 4))

        body = tk.Frame(win, bg=BG)
        body.pack(fill="both", expand=True, padx=14)
        for off in offers:
            txt = (f"{off['team']}  ·  {off['wage']:,}/月  ·  {off['years']} 年  ·  {off['role']}"
                   f"  （签字费 {off['bonus']:,}）")

            def pick(o=off):
                try:
                    pcm26_transfer.choose(o)
                    if pcm26_story is not None:
                        st = pcm26_story.load_state()
                        st["popularity"] = int(st.get("popularity", 0)) + 2
                        st["team_relation"] = int(st.get("team_relation", 0)) - 1
                        pcm26_story.save_state(st)
                    self.lbl_say.config(
                        text=f"派蒙：已和 {o['team']} 达成转会意向（下季生效，待写存档）")
                except Exception as e:
                    self.lbl_say.config(text=f"派蒙：记录失败（{e}）")
                win.destroy()

            tk.Button(body, text=txt, command=pick, bg="#7fb8e8", fg="white",
                      relief="flat", anchor="w", justify="left", wraplength=420,
                      font=("Microsoft YaHei", 9), padx=8, pady=5).pack(fill="x", pady=2)

        tk.Label(win, text="当前只记录意向上季生效；写存档功能还没启用。",
                 fg=BLUE, bg=BG, font=("Microsoft YaHei", 8)).pack(anchor="w", padx=14, pady=(8, 0))

    # ---------------------------------------------------------------- 经纪人/装备
    def open_agent_window(self) -> None:
        if pcm26_career is None:
            return
        win = tk.Toplevel(self.root)
        win.title("经纪人")
        win.configure(bg=BG)
        win.geometry("440x420")
        try:
            win.attributes("-topmost", True)
        except Exception:
            pass
        w = pcm26_career.wallet()
        st = pcm26_story.load_state() if pcm26_story else {}
        pop = int(st.get("popularity", 0))
        team = int(st.get("team_relation", 0))
        tk.Label(win, text="经纪人", fg=PINK, bg=BG, font=("Microsoft YaHei", 13, "bold")).pack(anchor="w", padx=14, pady=(12, 2))
        tk.Label(win, text=f"余额：{int(w.get('balance', 0)):,} €   人气 {pop:+d}   车队 {team:+d}",
                 fg=BLUE, bg=BG, font=("Microsoft YaHei", 9)).pack(anchor="w", padx=14)
        tk.Label(win, text="赞助报价：", fg=FG, bg=BG, font=("Microsoft YaHei", 10)).pack(anchor="w", padx=14, pady=(10, 4))
        body = tk.Frame(win, bg=BG)
        body.pack(fill="x", padx=14)
        for off in pcm26_career.sponsor_offers(pop, team):
            def pick(o=off):
                pcm26_career.accept_sponsor(o)
                if pcm26_story is not None:
                    s2 = pcm26_story.load_state()
                    s2["popularity"] = int(s2.get("popularity", 0)) + 1
                    s2["team_relation"] = int(s2.get("team_relation", 0)) + 1
                    pcm26_story.save_state(s2)
                self.lbl_say.config(text=f"派蒙：签下赞助 {o['name']}，+{o['amount']:,} €")
                win.destroy()
            tk.Button(body, text=f"{off['name']}  ·  {off['amount']:,} €  ·  要求：{off['req']}",
                      command=pick, bg="#7fb8e8", fg="white", relief="flat", anchor="w",
                      wraplength=400, justify="left", font=("Microsoft YaHei", 9),
                      padx=8, pady=5).pack(fill="x", pady=2)

        def exhi():
            r = pcm26_career.exhibition(pop)
            self.lbl_say.config(text=f"派蒙：表演赛安排好了，+{r['amount']:,} €（下一场体力略降）")
            win.destroy()

        tk.Button(win, text="安排一场表演赛（立刻拿钱，下一场体力略降）",
                  command=exhi, bg="#c9e6b8", fg="#2f5540", relief="flat",
                  font=("Microsoft YaHei", 9)).pack(anchor="w", padx=14, pady=(10, 2))
        tk.Label(win, text="赞助/表演赛收入进入钱包，可用于买装备。",
                 fg=BLUE, bg=BG, font=("Microsoft YaHei", 8)).pack(anchor="w", padx=14)

    def _wage(self) -> int:
        if getattr(self, "_wage_cache", None) is not None:
            return self._wage_cache
        try:
            import sys as _s
            _s.path.insert(0, str(ROOT / "tools"))
            import pcm26_transfer
            self._wage_cache = int(pcm26_transfer.read_player().get("wage") or 0)
        except Exception:
            self._wage_cache = 0
        return self._wage_cache

    def open_training_window(self) -> None:
        if pcm26_training is None:
            return
        win = tk.Toplevel(self.root)
        win.title("训练")
        win.configure(bg=BG)
        win.geometry("440x430")
        try:
            win.attributes("-topmost", True)
        except Exception:
            pass
        st = pcm26_training.status()
        tk.Label(win, text="训练计划", fg=PINK, bg=BG,
                 font=("Microsoft YaHei", 13, "bold")).pack(anchor="w", padx=14, pady=(12, 2))
        tk.Label(win, text=f"当前：{st['plan_name']} · 进度 {st['sessions']}/{st['need']}"
                           + ("（教练 +50%）" if st["coach"] else ""),
                 fg=BLUE, bg=BG, font=("Microsoft YaHei", 9)).pack(anchor="w", padx=14)
        b = st.get("buff") or {}
        if b:
            tk.Label(win, text=f"训练成果：{b.get('name')}（剩 {b.get('races_left')} 场）",
                     fg=GREEN, bg=BG, font=("Microsoft YaHei", 9)).pack(anchor="w", padx=14)
        try:
            import pcm26_attributes as AT
            info = AT.read_attributes()
            txt = "  ".join(f"{AT.LABELS.get(k, k)} {v}" for k, v in info["attrs"].items())
            tk.Label(win, text="当前属性：" + txt, fg=FG, bg=BG, wraplength=400,
                     justify="left", font=("Microsoft YaHei", 8)).pack(anchor="w", padx=14, pady=(4, 0))
            pend = pcm26_training.pending()
            if pend:
                ptxt = "  ".join(f"{AT.LABELS.get(k, k)} +{v}" for k, v in pend.items())
                tk.Label(win, text="待写入成长：" + ptxt + "（游戏退出后自动写入）",
                         fg=WARN, bg=BG, wraplength=400, justify="left",
                         font=("Microsoft YaHei", 8)).pack(anchor="w", padx=14)
        except Exception:
            pass
        body = tk.Frame(win, bg=BG)
        body.pack(fill="x", padx=14, pady=(10, 0))
        for key, p in pcm26_training.PLANS.items():
            txt = f"{p['name']}：{p['desc']}"

            def pick(k=key, w=win):
                pcm26_training.choose(k)
                self.lbl_say.config(text=f"派蒙：训练计划改为「{pcm26_training.PLANS[k]['name']}」")
                w.destroy()

            tk.Button(body, text=txt, command=pick, bg="#7fb8e8", fg="white",
                      relief="flat", anchor="w", justify="left", wraplength=400,
                      font=("Microsoft YaHei", 9), padx=8, pady=4).pack(fill="x", pady=2)
        tk.Label(win, text="每场比赛算 1 次训练课，4 次结算一次训练成果，生效 5 场。",
                 fg=BLUE, bg=BG, font=("Microsoft YaHei", 8)).pack(anchor="w", padx=14, pady=(8, 0))

    def open_finance_window(self) -> None:
        if pcm26_career is None:
            return
        win = tk.Toplevel(self.root)
        win.title("财务")
        win.configure(bg=BG)
        win.geometry("460x460")
        try:
            win.attributes("-topmost", True)
        except Exception:
            pass
        w = pcm26_career.wallet()
        fin = pcm26_career.finance()
        wage = self._wage()
        income = wage // 4
        costs = 12500 + 5000 + int(income * 0.15) + (75000 if fin.get("coach") else 0)
        tk.Label(win, text="财务", fg=PINK, bg=BG, font=("Microsoft YaHei", 13, "bold")).pack(anchor="w", padx=14, pady=(12, 2))
        tk.Label(win, text=f"余额 {int(w.get('balance', 0)):,} €   月薪 {wage:,} €", fg=BLUE, bg=BG,
                 font=("Microsoft YaHei", 9)).pack(anchor="w", padx=14)
        tk.Label(win, text=f"每场结算：收入 {income:,}  支出 {costs:,}  净 {income-costs:+,}",
                 fg=FG, bg=BG, font=("Microsoft YaHei", 9)).pack(anchor="w", padx=14, pady=(4, 0))

        def line(text, cmd, color="#7fb8e8", fg="white"):
            tk.Button(win, text=text, command=cmd, bg=color, fg=fg, relief="flat",
                      anchor="w", justify="left", font=("Microsoft YaHei", 9),
                      padx=8, pady=4).pack(fill="x", padx=14, pady=2)

        def toggle_coach():
            pcm26_career.set_coach(not fin.get("coach"))
            self.lbl_say.config(text="派蒙：私人教练已" + ("订阅" if not fin.get("coach") else "取消") + "（每场 75,000 €）")
            win.destroy()

        def buy_camp():
            if pcm26_career.wallet().get("balance", 0) < 800000:
                self.lbl_say.config(text="派蒙：钱不够（需要 800,000）")
                return
            pcm26_career.wallet_add(-800000, "高原训练营")
            pcm26_career.buy_camp()
            self.lbl_say.config(text="派蒙：高原训练营已安排，下一场体力上限 +3%")
            win.destroy()

        def donate():
            if pcm26_career.wallet().get("balance", 0) < 500000:
                self.lbl_say.config(text="派蒙：钱不够")
                return
            pcm26_career.wallet_add(-500000, "慈善捐赠")
            if pcm26_story is not None:
                st = pcm26_story.load_state()
                st["popularity"] = int(st.get("popularity", 0)) + 5
                st["team_relation"] = int(st.get("team_relation", 0)) + 1
                pcm26_story.save_state(st)
            self.lbl_say.config(text="派蒙：捐赠完成，人气 +5、车队关系 +1")
            win.destroy()

        def luxury():
            if pcm26_career.wallet().get("balance", 0) < 1500000:
                self.lbl_say.config(text="派蒙：钱不够")
                return
            pcm26_career.wallet_add(-1500000, "豪车/房产")
            if pcm26_story is not None:
                st = pcm26_story.load_state()
                st["popularity"] = int(st.get("popularity", 0)) + 3
                pcm26_story.save_state(st)
            self.lbl_say.config(text="派蒙：买了豪车，人气 +3")
            win.destroy()

        line(("私人教练：已订阅（每场 75,000 €）" if fin.get("coach") else "订阅私人教练（每场 75,000 €）"), toggle_coach)
        line("高原训练营 800,000 € → 下一场体力上限 +3%", buy_camp)
        line("慈善捐赠 500,000 € → 人气 +5 / 车队 +1", donate, "#c9e6b8", "#2f5540")
        line("豪车/房产 1,500,000 € → 人气 +3", luxury, "#c9e6b8", "#2f5540")
        line("立即结算一场月薪（1/4 月）", lambda: (self._settle_salary(), win.destroy()), "#3d5a75")

    def _settle_salary(self) -> None:
        if pcm26_career is None:
            return
        r = pcm26_career.settle_race(self._wage())
        self.lbl_say.config(text=f"派蒙：月薪结算 收入 {r['income']:,} 支出 {r['costs']:,} 净 {r['net']:+,}")

    def open_shop_window(self) -> None:
        if pcm26_career is None:
            return
        win = tk.Toplevel(self.root)
        win.title("装备商店")
        win.configure(bg=BG)
        win.geometry("460x460")
        try:
            win.attributes("-topmost", True)
        except Exception:
            pass
        w = pcm26_career.wallet()
        eq = pcm26_career.equipment()
        tk.Label(win, text="装备商店", fg=PINK, bg=BG, font=("Microsoft YaHei", 13, "bold")).pack(anchor="w", padx=14, pady=(12, 2))
        tk.Label(win, text=f"余额：{int(w.get('balance', 0)):,} €", fg=BLUE, bg=BG,
                 font=("Microsoft YaHei", 9)).pack(anchor="w", padx=14)
        body = tk.Frame(win, bg=BG)
        body.pack(fill="x", padx=14, pady=(8, 0))
        for item in pcm26_career.ITEMS:
            owned = item["id"] in eq.get("owned", [])
            txt = f"{item['name']}  ·  {item['price']:,} €{'（已拥有）' if owned else ''}\n{item['desc']}"

            def buy(i=item):
                r = pcm26_career.buy(i["id"])
                self.lbl_say.config(text="派蒙：" + r["msg"])
                win.destroy()

            tk.Button(body, text=txt, command=buy, bg=("#3d5a75" if owned else "#7fb8e8"),
                      fg="white", relief="flat", anchor="w", justify="left",
                      wraplength=420, font=("Microsoft YaHei", 9), padx=8, pady=4).pack(fill="x", pady=2)
        bonus = pcm26_career.total_bonus()
        tk.Label(win, text=f"当前装备加成：体力上限 +{bonus.get('energy_max_pct',0):.1f}%  "
                           f"恢复 +{bonus.get('regen_pct',0):.1f}%  体力 +{bonus.get('energy_pct',0):.1f}%",
                 fg=GREEN, bg=BG, font=("Microsoft YaHei", 9)).pack(anchor="w", padx=14, pady=(8, 0))

    # ---------------------------------------------------------------- 剧情/采访
    def _show_story_card(self, metrics, depth=0):
        """赛后剧情卡：采访或阈值后续事件，最多连续 2 张。"""
        if pcm26_story is None or depth > 1:
            return
        if not int(self.cfg.get("story_events", 0)):
            return
        if depth == 0 and getattr(self, "_interview_done", False):
            return
        if depth == 0:
            self._interview_done = True
        try:
            state = pcm26_story.load_state()
            card = pcm26_story.pick_card(state, metrics)
            if not card:
                return
            pop = int(state.get("popularity", 0))
            team = int(state.get("team_relation", 0))
        except Exception:
            return
        title = "赛后采访" if card.get("kind") == "interview" else "车队/剧情"
        try:
            win = tk.Toplevel(self.root)
            win.title(title)
            win.configure(bg=BG)
            win.geometry("400x340")
            win.resizable(False, False)
            try:
                win.attributes("-topmost", True)
                win.update_idletasks()
                sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
                win.geometry(f"+{(sw - 400) // 2}+{(sh - 340) // 2}")
                win.lift()
                win.focus_force()
            except Exception:
                pass
            tk.Label(win, text=title, fg=PINK, bg=BG,
                     font=("Microsoft YaHei", 12, "bold")).pack(anchor="w", padx=14, pady=(12, 4))
            tk.Label(win, text=f"人气 {pop:+d}   车队关系 {team:+d}", fg=BLUE, bg=BG,
                     font=("Microsoft YaHei", 9)).pack(anchor="w", padx=14)
            tk.Label(win, text=card["q"], fg=FG, bg=BG, wraplength=360, justify="left",
                     font=("Microsoft YaHei", 10)).pack(anchor="w", padx=14, pady=(10, 8))

            def choose(opt):
                try:
                    pcm26_story.apply_choice(state, card, opt)
                    st2 = pcm26_story.load_state()
                    self.lbl_say.config(
                        text=f"派蒙：记录好了（人气 {st2.get('popularity',0):+d}，"
                             f"车队 {st2.get('team_relation',0):+d}），{opt.get('note','')}")
                except Exception:
                    pass
                win.destroy()
                if depth == 0:
                    try:
                        self.root.after(2500, lambda: self._show_story_card(metrics, depth + 1))
                    except Exception:
                        pass

            for opt in card["options"]:
                tk.Button(win, text=opt["text"], command=lambda o=opt: choose(o),
                          bg="#7fb8e8", fg="white", relief="flat", anchor="w",
                          font=("Microsoft YaHei", 10), padx=10, pady=5,
                          wraplength=340, justify="left").pack(fill="x", padx=14, pady=2)
            def later():
                try:
                    pcm26_story.postpone(state, card)
                    self.lbl_say.config(text="派蒙：采访先记着，下次再聊～")
                except Exception:
                    pass
                win.destroy()

            tk.Button(win, text="稍后再说（下次再弹）", command=later,
                      bg="#c9e6b8", fg="#2f5540", relief="flat",
                      font=("Microsoft YaHei", 9)).pack(anchor="w", padx=14, pady=(8, 2))
            tk.Label(win, text="选择影响人气/车队关系，并给下一场加成",
                     fg=BLUE, bg=BG, font=("Microsoft YaHei", 8)).pack(anchor="w", padx=14)
        except Exception:
            pass

    def _apply_pending_buff(self) -> None:
        if pcm26_story is None or getattr(self, "_buff_done", False):
            return
        if not (self.mem and getattr(self, "_physio", 0)):
            return
        self._buff_done = True
        try:
            pending = pcm26_story.take_pending()
            if not pending:
                return
            cur_raw = self.mem.rd(self._physio + BLUE_CUR, 4)
            mx_raw = self.mem.rd(self._physio + BLUE_MAX, 4)
            if len(cur_raw) != 4 or len(mx_raw) != 4:
                return
            cur = struct.unpack("<f", cur_raw)[0]
            mx = struct.unpack("<f", mx_raw)[0]
            notes = []
            pct = float(pending.get("energy_pct") or 0)
            if abs(pct) >= 0.01:
                cur = max(0.0, min(mx, cur + mx * pct / 100.0))
                notes.append(f"体力 {pct:+.0f}%")
            max_pct = float(pending.get("energy_max_pct") or 0)
            if abs(max_pct) >= 0.01:
                mx = max(1.0, mx * (1.0 + max_pct / 100.0))
                self.mem.wr(self._physio + BLUE_MAX, struct.pack("<f", mx))
                cur = max(0.0, min(mx, cur + mx * max_pct / 100.0))
                notes.append(f"体力上限 {max_pct:+.0f}%")
            self.mem.wr(self._physio + BLUE_CUR, struct.pack("<f", cur))
            regen = float(pending.get("regen_pct") or 0)
            if abs(regen) >= 0.01:
                self._regen = {"pct": regen, "until": time.time() + 600.0,
                               "accum": 0.0, "last": time.time()}
                notes.append(f"恢复 {regen:+.0f}%")
            if notes:
                self.lbl_say.config(
                    text=f"派蒙：本场加成 {' / '.join(notes)}（{pending.get('note','采访')}）")
        except Exception:
            pass

    def _apply_regen(self) -> None:
        rg = getattr(self, "_regen", None)
        if not rg or time.time() > rg["until"] or not self._physio:
            return
        now = time.time()
        dt = now - rg.get("last", now)
        if dt < 0.5:
            return
        rg["last"] = now
        try:
            mx_raw = self.mem.rd(self._physio + BLUE_MAX, 4)
            cur_raw = self.mem.rd(self._physio + BLUE_CUR, 4)
            if len(mx_raw) != 4 or len(cur_raw) != 4:
                return
            mx = struct.unpack("<f", mx_raw)[0]
            cur = struct.unpack("<f", cur_raw)[0]
            # regen_pct 表示 10 分钟内均匀恢复的百分比
            add = mx * (rg["pct"] / 100.0) * (dt / 600.0)
            cur = max(0.0, min(mx, cur + add))
            self.mem.wr(self._physio + BLUE_CUR, struct.pack("<f", cur))
        except Exception:
            pass

    def _auto_screenshot(self) -> None:
        if not int(self.cfg.get("auto_screenshot", 1)):
            return
        try:
            from PIL import ImageGrab
            out_dir = ROOT / "build" / "screenshots"
            out_dir.mkdir(parents=True, exist_ok=True)
            path = out_dir / f"race_{time.strftime('%Y%m%d_%H%M%S')}.png"
            ImageGrab.grab().save(path)
            return path
        except Exception:
            return None

    def _low_energy_alert(self, pct) -> None:
        if not int(self.cfg.get("alert_sound", 1)):
            return
        threshold = float(self.cfg.get('alert_energy', 25) or 25)
        if pct is None or pct > threshold or self._low_beep_done:
            return
        self._low_beep_done = True
        try:
            import winsound
            winsound.PlaySound("SystemExclamation",
                               winsound.SND_ALIAS | winsound.SND_ASYNC)
        except Exception:
            pass

    def start_hide_hotkey(self) -> None:
        threading.Thread(target=self._hide_hotkey_loop, daemon=True).start()

    def _hide_hotkey_loop(self) -> None:
        try:
            user32 = ctypes.WinDLL("user32", use_last_error=True)
            user32.RegisterHotKey.restype = wt.BOOL
            user32.RegisterHotKey(None, 9, 0x4000, 0x78)   # F9
            user32.RegisterHotKey(None, 10, 0x0003, 0x44)  # Ctrl+Alt+D
            msg = wt.MSG()
            while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
                if msg.message == 0x0312:
                    if msg.wParam == 9:
                        self.root.after(0, self._toggle_visible)
                    elif msg.wParam == 10:
                        self.root.after(0, self.open_settings)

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

    def _fit_window(self) -> None:
        try:
            self.root.update_idletasks()
            w = self.root.winfo_reqwidth()
            h = self.root.winfo_reqheight() + 26
            x = self.root.winfo_x()
            y = self.root.winfo_y()
            sw = self.root.winfo_screenwidth()
            sh = self.root.winfo_screenheight()
            x = max(0, min(x, sw - w - 8))
            y = max(0, min(y, sh - h - 48))
            self.root.geometry(f"{w}x{h}+{x}+{y}")
        except Exception:
            pass

    def _apply_backdrop(self) -> None:
        """Win11 亚克力(毛玻璃) + 圆角，走 DWM 合成器，几乎不耗 CPU。"""
        try:
            u = ctypes.windll.user32
            dwm = ctypes.windll.dwmapi
            hwnd = u.GetParent(self.root.winfo_id()) or self.root.winfo_id()
            corner = ctypes.c_int(2)  # DWMWCP_ROUND
            dwm.DwmSetWindowAttribute(ctypes.c_void_p(hwnd), 33, ctypes.byref(corner), 4)

            class ACCENT(ctypes.Structure):
                _fields_ = [("AccentState", ctypes.c_int), ("AccentFlags", ctypes.c_int),
                            ("GradientColor", ctypes.c_uint), ("AnimationId", ctypes.c_int)]

            class DATA(ctypes.Structure):
                _fields_ = [("Attribute", ctypes.c_int), ("Data", ctypes.c_void_p),
                            ("SizeOfData", ctypes.c_size_t)]

            accent = ACCENT(4, 2, 0xCC0B1220, 0)  # ACCENT_ENABLE_ACRYLICBLURBEHIND
            data = DATA(19, ctypes.cast(ctypes.pointer(accent), ctypes.c_void_p),
                        ctypes.sizeof(accent))
            u.SetWindowCompositionAttribute(ctypes.c_void_p(hwnd), ctypes.byref(data))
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
    def _start_profile_worker(self) -> None:
        if getattr(self, "_profile_thread", None):
            return
        if not (self.pid and self.mem):
            return

        def work():
            try:
                import sys
                sys.path.insert(0, str(ROOT / "tools"))
                from pcm26_stage_profile import Mem as PMem, MemProfileFinder
                spline = self._spline_len()
                cache_path = ROOT / "build" / "hud_profile_cache.json"
                try:
                    cache = json.loads(cache_path.read_text(encoding="utf-8"))
                except Exception:
                    cache = {}
                from pcm26_stage_profile import find_cds_by_length, CdsProfileFinder
                key = f"{self.pid}:{self.base}:{spline}"
                if cache.get("key") == key:
                    try:
                        caddr = str(cache.get("addr") or "")
                        if caddr.startswith("cds:"):
                            self.profile_finder = CdsProfileFinder(caddr[4:])
                            return
                        addr = int(caddr, 16)
                        f = MemProfileFinder(PMem(self.pid))
                        f.address = addr
                        if f.slope_at(100.0, 20.0) is not None:
                            self.profile_finder = f
                            return
                    except Exception:
                        pass
                f = MemProfileFinder(PMem(self.pid))
                if f.find(spline):
                    self.profile_finder = f
                    try:
                        cache_path.write_text(json.dumps({
                            "key": key, "addr": hex(f.address),
                            "points": f.points, "length": f.length,
                        }, ensure_ascii=False), encoding="utf-8")
                    except Exception:
                        pass
                    return
                # 内存剖面没找到：按赛道长度匹配 .cds 剖面兜底
                if spline:
                    hit = find_cds_by_length(spline, tol=max(30.0, spline * 0.005))
                    if hit:
                        self.profile_finder = CdsProfileFinder(hit[0])
                        try:
                            cache_path.write_text(json.dumps({
                                "key": key, "addr": f"cds:{hit[0]}",
                                "points": self.profile_finder.points,
                                "length": self.profile_finder.length,
                            }, ensure_ascii=False), encoding="utf-8")
                        except Exception:
                            pass
            except Exception:
                pass

        self._profile_thread = threading.Thread(target=work, daemon=True)
        self._profile_thread.start()

    def _climb_table(self):
        """从比赛对象读爬坡表：[(start, end, length, gain, avg_pct)]"""
        try:
            race = self._u64(self.base + 0xDF51D0)
            if not (0x10000 < race < 0x7FFFFFFFFFFF):
                return []
            climbs = self._u64(race + 0x8D8)
            if not (0x10000 < climbs < 0x7FFFFFFFFFFF):
                return []
            beg = self._u64(climbs + 0x1B8)
            end = self._u64(climbs + 0x1C0)
            n = max(0, min((end - beg) // 20, 300)) if end > beg else 0
            raw = self.mem.rd(beg, n * 20)
            out = []
            for i in range(n):
                st, en, ln, gain, avg = struct.unpack_from("<5f", raw, i * 20)
                out.append((st, en, ln, gain, avg * 100.0))
            return out
        except Exception:
            return []

    def _update_role_hint(self):
        if pcm26_story is None:
            return
        try:
            st = pcm26_story.load_state()
            role = st.get("role") or "主将"
            rival = (st.get("rival") or {})
            rname = rival.get("name") or "对手"
            stype = self._stage_type()
            dist = self._read_dist()
            climbs = self._climb_table()
            near = None
            if dist is not None and climbs:
                near = min((c for c in climbs if c[0] > dist), key=lambda c: c[0], default=None)
            if role == "主将":
                if near and near[0] - dist <= 1500:
                    txt = f"车队指令（主将）：进坡前卡位，盯住 {rname}"
                else:
                    txt = f"车队指令（主将）：保存体力，最后爬坡再发力"
            elif role == "副将":
                if near and near[0] - dist <= 1500:
                    txt = "车队指令（副将）：领骑控速，把主将送到坡前"
                else:
                    txt = f"车队指令（副将）：保护主将，盯防 {rname}"
            else:
                txt = "车队指令（自由人）：找机会突围，注意体力"
            self.lbl_role.config(text=txt)
        except Exception:
            pass

    def _update_climb_hint(self):
        if not int(self.cfg.get("climb_hint", 1)) or not self.ptr:
            return
        dist = self._read_dist()
        if dist is None:
            return
        climbs = self._climb_table()
        if not climbs:
            self.lbl_climb.config(text="")
            return
        # 正在爬坡
        for st, en, ln, gain, avg in climbs:
            if st <= dist <= en:
                left = max(0.0, en - dist)
                self.lbl_climb.config(
                    text=f"爬坡中：剩余 {left/1000:.2f}km，坡度均 {avg:.1f}%，爬升 {gain:.0f}m",
                    fg=WARN)
                return
        # 前方最近爬坡
        nxt = min((c for c in climbs if c[0] > dist), key=lambda c: c[0], default=None)
        if not nxt:
            self.lbl_climb.config(text="")
            return
        st, en, ln, gain, avg = nxt
        ahead = st - dist
        if ahead <= 5500:
            self.lbl_climb.config(
                text=f"前方爬坡：{ahead/1000:.1f}km 后，长 {ln/1000:.1f}km，均 {avg:.1f}%，爬升 {gain:.0f}m",
                fg=(WARN if ahead <= 800 else FG))
        else:
            self.lbl_climb.config(text=f"下一个爬坡：{ahead/1000:.1f}km 后（均 {avg:.1f}%）", fg=BLUE)

    def _race_key(self):
        try:
            return self._u64(self.base + 0xDF51D0) if self.mem else 0
        except Exception:
            return 0

    def _init_form_lock(self):
        if self._form_offsets is not None:
            return
        if not (self.ptr and self.mem) or self.cfg.get("lock_form") is None:
            return
        try:
            target = float(self.cfg.get("lock_form"))
        except Exception:
            return
        offs = []
        for off in (0x820, 0x13D8, 0x1F90):
            raw = self.mem.rd(self.ptr + off, 4)
            if len(raw) != 4:
                return
            v = struct.unpack("<f", raw)[0]
            if not (0.0 <= v <= 150.0):
                return
            offs.append((off, target))
        self._form_offsets = offs

    def _reset_intervention(self):
        try:
            self._clear_intervention()
        except Exception:
            pass

    def _apply_camp(self):
        if getattr(self, "_camp_done", False) or pcm26_career is None:
            return
        if not (self.mem and getattr(self, "_physio", 0)):
            return
        self._camp_done = True
        try:
            if not pcm26_career.consume_camp():
                return
            mx_raw = self.mem.rd(self._physio + BLUE_MAX, 4)
            if len(mx_raw) == 4:
                mx = struct.unpack("<f", mx_raw)[0]
                self.mem.wr(self._physio + BLUE_MAX, struct.pack("<f", mx * 1.03))
        except Exception:
            pass

    def _apply_equipment(self):
        if getattr(self, "_equip_done", False) or pcm26_career is None:
            return
        if not (self.mem and getattr(self, "_physio", 0)):
            return
        self._equip_done = True
        try:
            b = pcm26_career.total_bonus()
            if pcm26_training is not None:
                tb = pcm26_training.bonus()
                for k in list(b):
                    b[k] = b.get(k, 0.0) + tb.get(k, 0.0)
            cur_raw = self.mem.rd(self._physio + BLUE_CUR, 4)
            mx_raw = self.mem.rd(self._physio + BLUE_MAX, 4)
            if len(cur_raw) != 4 or len(mx_raw) != 4:
                return
            cur = struct.unpack("<f", cur_raw)[0]
            mx = struct.unpack("<f", mx_raw)[0]
            if b.get("energy_max_pct"):
                mx = mx * (1.0 + b["energy_max_pct"] / 100.0)
                self.mem.wr(self._physio + BLUE_MAX, struct.pack("<f", mx))
            if b.get("energy_pct"):
                cur = min(mx, cur + mx * b["energy_pct"] / 100.0)
            self.mem.wr(self._physio + BLUE_CUR, struct.pack("<f", cur))
            if b.get("regen_pct"):
                self._regen = {"pct": b["regen_pct"], "until": time.time() + 600.0,
                               "accum": 0.0, "last": time.time()}
        except Exception:
            pass

    def _lock_form(self):
        if not self._form_offsets or not self.ptr:
            return
        now = time.time()
        if now - self._form_ts < 1.0:
            return
        self._form_ts = now
        for off, target in self._form_offsets:
            try:
                self.mem.wr(self.ptr + off, struct.pack("<f", target))
            except Exception:
                pass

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

    # ---------------------------------------------------------------- 体力-坡度联动
    def _fit_energy_model(self):
        """拟合体力变化率(%/s) = k*功率 + c；返回 (k, c) 或 None。"""
        now = time.time()
        hist = [x for x in self.hist if x[3] is not None and now - x[0] <= 150]
        if len(hist) < 30:
            return None
        pairs = []
        for (t0, p0, _, e0), (t1, p1, _, e1) in zip(hist, hist[1:]):
            dt = t1 - t0
            if dt < 0.5 or dt > 8.0:
                continue
            if p0 is None or p1 is None or p0 < 0 or p1 < 0:
                continue
            pairs.append(((p0 + p1) / 2.0, (e1 - e0) / dt))
        if len(pairs) < 15:
            return None
        n = len(pairs)
        sx = sum(x for x, _ in pairs)
        sy = sum(y for _, y in pairs)
        sxx = sum(x * x for x, _ in pairs)
        sxy = sum(x * y for x, y in pairs)
        den = n * sxx - sx * sx
        if abs(den) < 1e-6:
            return None
        k = (n * sxy - sx * sy) / den
        c = (sy - k * sx) / n
        if k >= 0:
            return None
        return k, c

    def _recent_energy_rate(self):
        """最近 45 秒的体力变化率(%/s) 与平均功率。"""
        now = time.time()
        recent = [x for x in self.hist if x[3] is not None and now - x[0] <= 45]
        if len(recent) < 8:
            return None
        dt = recent[-1][0] - recent[0][0]
        if dt <= 2:
            return None
        rate = (recent[-1][3] - recent[0][3]) / dt
        powers = [x[1] for x in recent if x[1] is not None and x[1] >= 0]
        if len(powers) < 5:
            return None
        return rate, sum(powers) / len(powers)

    def _speed_for_power(self, power, grade_pct, scale: float = 1.0):
        """给定功率和坡度，解稳定速度（m/s）。scale 用于按实测速度校准。"""
        m = float(self.cfg.get("weight_kg", 69) or 69)
        cda = float(self.cfg.get("climb_cda", 0.35) or 0.35)
        crr = float(self.cfg.get("climb_crr", 0.005) or 0.005)
        g, rho = 9.81, 1.225
        sin_t = grade_pct / 100.0
        p = max(0.0, power) / max(0.2, scale)

        def f(v):
            return (m * g * sin_t + crr * m * g) * v + 0.5 * rho * cda * v ** 3 - p

        lo, hi = 0.3, 35.0
        for _ in range(28):
            mid = (lo + hi) / 2.0
            if f(mid) > 0:
                hi = mid
            else:
                lo = mid
        return (lo + hi) / 2.0

    def forecast_to_climb(self, pct, dist, power, speed=None):
        """按当前功率 + 前方剖面积分，预测到达坡顶时的体力。"""
        if pct is None or dist is None or power is None:
            return None
        pf = getattr(self, "profile_finder", None)
        if pf is None:
            return None
        try:
            climb = pf.next_climb(dist)
            is_climb = bool(climb)
            if climb:
                start, end, gain, avg = climb
            else:
                start, end, gain, avg = dist, dist + 2000.0, 0.0, 0.0
            if end <= dist + 30:
                return None
            model = self._fit_energy_model()
            k = c = None
            if model:
                k, c = model
            else:
                rr = self._recent_energy_rate()
                if rr:
                    rate_now, p_now = rr
                    if p_now > 55 and rate_now < -1e-5:
                        k = rate_now / (p_now - 50.0)
                        c = -50.0 * k
                if k is None:
                    # 默认模型：200W 约 -0.06%/s
                    k, c = -0.0006, 0.06
                if k >= 0:
                    return None
            cur = float(pct)
            pos = float(dist)
            t = 0.0
            step = 50.0
            # 按当前速度校准空气阻力/滚阻，避免预测速度偏离实际
            scale = 1.0
            try:
                if speed and speed > 2.0 and power > 20:
                    g0 = pf.slope_at(dist) or 0.0
                    m = float(self.cfg.get("weight_kg", 69) or 69)
                    cda = float(self.cfg.get("climb_cda", 0.35) or 0.35)
                    crr = float(self.cfg.get("climb_crr", 0.005) or 0.005)
                    sin_t = g0 / 100.0
                    p_model = (m * 9.81 * sin_t + crr * m * 9.81) * speed + 0.5 * 1.225 * cda * speed ** 3
                    if p_model > 5:
                        scale = max(0.2, min(5.0, power / p_model))
            except Exception:
                scale = 1.0
            while pos < end and t < 5400:
                grade = pf.slope_at(pos) or 0.0
                v = self._speed_for_power(power, grade, scale)
                ds = min(step, end - pos)
                dt = ds / max(1.5, v)
                cur += (k * power + c) * dt
                cur = min(100.0, max(0.0, cur))
                pos += ds
                t += dt
            return cur, t, start, end, gain, avg, is_climb
        except Exception:
            return None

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
        """优先内存剖面（与游戏面板一致）；其次 OCR；最后功率/速度估算。"""
        if not int(self.cfg.get("climb_hint", 1)):
            self.lbl_grade.config(text="")
            return
        dist = self._read_dist()
        pf = getattr(self, "profile_finder", None)
        if pf is not None and dist is not None:
            g = pf.slope_at(dist, 20.0)
            if g is not None and -30.0 <= g <= 30.0:
                self._grade_val = g
                if g >= 1.0:
                    self.lbl_grade.config(text=f"坡度 {g:+.1f}%（爬坡）", fg=WARN)
                elif g <= -1.0:
                    self.lbl_grade.config(text=f"坡度 {g:+.1f}%（下坡）", fg=ACCENT)
                else:
                    self.lbl_grade.config(text=f"坡度 {g:+.1f}%（平路）", fg=FG)
                return
        # 剖面没就绪/异常：不显示瞎猜的数字，等剖面
        if pf is None and int(self.cfg.get("slope_estimate", 0)):
            pass  # 下面走估算
        else:
            self.lbl_grade.config(text="坡度 --（剖面未就绪）", fg=BLUE)
            return
        if int(self.cfg.get("slope_ocr", 1)):
            ocr = self._read_ocr_slope()
            if ocr is not None and not (-30 <= ocr <= 30):
                ocr = None
            prev = getattr(self, "_ocr_prev_slope", None)
            if (ocr is not None and prev is not None
                    and abs(ocr - prev) > 12 and now - getattr(self, "_ocr_prev_ts", 0) < 1.0):
                ocr = None  # 单帧大跳变先不采信
            if ocr is not None:
                self._ocr_prev_slope = ocr
                self._ocr_prev_ts = now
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
            c.create_rectangle(0, 0, w, h, fill="#0b1220", outline="", width=0)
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
                # 面积填充（阶梯半透明感）+ 发光主线
                area = list(pts) + [pts[-2], h - 5, pts[0], h - 5]
                c.create_polygon(*area, fill="#0f2436", outline="")
                c.create_line(*pts, fill="#1b4f72", width=5, smooth=True)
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
                        self._reset_intervention()
                    key_now = self._race_key()
                    if (key_now and getattr(self, "_race_key_cached", None)
                            and key_now != self._race_key_cached):
                        self._finished_key = None
                        self.reset_race()
                    self._race_key_cached = key_now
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
                        fc_text = None
                        if int(self.cfg.get("energy_forecast", 1)):
                            now_ts = time.time()
                            cache = getattr(self, "_fc_cache", None)
                            if cache and now_ts - cache[0] < 1.5:
                                fc_text = cache[1]
                            else:
                                try:
                                    fc = self.forecast_to_climb(pct, self._read_dist(), power, speed)
                                except Exception:
                                    fc = None
                                if fc:
                                    cur, t, start, end, gain, avg, is_climb = fc
                                    left_km = max(0.0, end - (self._read_dist() or 0)) / 1000.0
                                    if is_climb:
                                        fc_text = f"体力预测：坡顶约 {cur:.0f}%（{left_km:.1f}km，约 {t/60:.0f} 分）"
                                    else:
                                        fc_text = f"体力预测：{left_km:.1f}km 后约 {cur:.0f}%（约 {t/60:.0f} 分）"
                                    self._fc_cache = (now_ts, fc_text)
                                    self._fc_low = cur < 20
                        if fc_text:
                            self.lbl_eta.config(text=fc_text, fg=WARN if getattr(self, "_fc_low", False) else BLUE)
                        elif eta is None:
                            self.lbl_eta.config(text="体力预测：节奏平稳", fg=BLUE)
                        else:
                            txt = f"体力预测：还能撑约 {eta:.0f} 分钟" if eta >= 1 else f"体力预测：不到 1 分钟！"
                            self.lbl_eta.config(text=txt, fg=WARN if eta < 2 else BLUE)
                    if now - getattr(self, "_climb_ts", 0) > 2.0:
                        self._climb_ts = now
                        self._update_climb_hint()
                        self._update_role_hint()
                    if now - getattr(self, "_rank_ts", 0) > 2.0:
                        self._rank_ts = now
                        self._last_rank = self._server_field_rank()
                    self._apply_equipment()
                    self._apply_camp()
                    self._init_form_lock()
                    self._lock_form()
                    self._apply_pending_buff()
                    self._apply_regen()
                    self._low_energy_alert(pct)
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
        # 游戏左下角车手面板：坡度在面板第二行（1920x1080 实测 X≈55 Y≈810 W≈220 H≈55）
        rx = x + int(w * 0.028)
        ry = y + int(h * 0.748)
        rw = int(w * 0.116)
        rh = int(h * 0.052)
        script = ROOT / "tools" / "pcm2026_ocr.ps1"
        if not script.is_file():
            return
        try:
            self._ocr_proc = subprocess.Popen(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                 "-File", str(script), "-X", str(rx), "-Y", str(ry),
                 "-W", str(rw), "-H", str(rh),
                 "-IntervalMs", str(int(self.cfg.get("ocr_interval", 700))),
                 "-Scale", "3"],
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
        # 归一化 OCR 的易混字符，然后按「速度, 坡度, ...」取第二个数字
        norm = text.replace("．", ".").replace("，", ".").replace(",", ".").replace(" ", "")
        nums = re.findall(r"-?\d+(?:\.\d+)?", norm)
        if len(nums) >= 2:
            try:
                v = float(nums[1])
            except ValueError:
                v = None
            if v is not None and abs(v) <= 60:
                # 丢小数点："103" → 10.3
                if abs(v) > 30 and abs(v) < 300:
                    v = v / 10.0
                return v
        # 兜底：正文里的小数（1~2 位整数 + 小数）
        for n in re.findall(r"-?\d{1,2}[.]\d", norm):
            try:
                v = float(n)
            except ValueError:
                continue
            if abs(v) <= 30:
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

    # ---------------------------------------------------------------- 设置/紧凑
    def _plugin_installed(self) -> bool:
        try:
            dll = Path(r"D:\Steam\steamapps\common\Pro Cycling Manager 2026\PCM\Binaries\Win64\GameCyclingDLL_Master.dll")
            data = dll.read_bytes()
            return b".aidrv" in data
        except Exception:
            return False

    def open_settings(self) -> None:
        if self._settings_win is not None and self._settings_win.winfo_exists():
            self._settings_win.lift()
            return
        win = tk.Toplevel(self.root)
        win.title("赛事助手设置（Ctrl+Alt+D）")
        win.configure(bg=BG)
        win.geometry("540x720")
        win.resizable(False, False)
        self._settings_win = win

        def row(text):
            f = tk.Frame(win, bg=BG)
            f.pack(fill="x", padx=16, pady=3)
            tk.Label(f, text=text, fg=FG, bg=BG, width=14, anchor="w",
                     font=("Microsoft YaHei", 10)).pack(side="left")
            return f

        vars_ = {}
        for key, label, default in (
            ("weight_kg", "体重(kg)", 69.0),
            ("max_hr", "最大心率", 190.0),
            ("alert_energy", "体力告警(%)", 25),
            ("story_delay_s", "采访延迟(秒)", 10),
        ):
            f = row(label)
            var = tk.StringVar(value=str(self.cfg.get(key, default)))
            tk.Entry(f, textvariable=var, width=10, bg="#0f1724", fg=FG,
                     insertbackground=FG, relief="flat").pack(side="left", ipady=2)
            vars_[key] = var
        for key, label in (
            ("show_chart", "显示功率曲线"),
            ("climb_hint", "显示坡度"),
            ("slope_ocr", "坡度用 OCR 读游戏"),
            ("auto_hide", "暂停/退出自动隐藏"),
            ("compact", "简洁模式"),
            ("alert_sound", "体力低告警音"),
            ("auto_screenshot", "冲线自动截图"),
            ("energy_forecast", "体力-坡度预测"),
            ("story_events", "赛后剧情/采访"),
        ):
            f = row(label)
            var = tk.IntVar(value=1 if int(self.cfg.get(key, 1)) else 0)
            tk.Checkbutton(f, variable=var, bg=BG, activebackground=BG, fg=FG,
                                    selectcolor="#1b2635", activeforeground=FG
                                    ).pack(side="left")
            vars_[key] = var

        def save():
            try:
                self.cfg["weight_kg"] = max(40.0, min(120.0, float(vars_["weight_kg"].get())))
                self.cfg["max_hr"] = max(120.0, min(230.0, float(vars_["max_hr"].get())))
                self.cfg["alert_energy"] = max(5.0, min(80.0, float(vars_["alert_energy"].get())))
                self.cfg["story_delay_s"] = max(0.0, min(120.0, float(vars_["story_delay_s"].get())))
                for key in ("show_chart", "climb_hint", "slope_ocr", "auto_hide",
                            "compact", "alert_sound", "auto_screenshot", "energy_forecast",
                            "story_events"):
                    self.cfg[key] = int(vars_[key].get())
                CONFIG_PATH.write_text(json.dumps(self.cfg, ensure_ascii=False, indent=1),
                                       encoding="utf-8")
                self.apply_compact()
                self.lbl_say.config(text="派蒙：设置已保存（下次启动仍生效）")
            except Exception as e:
                self.lbl_say.config(text=f"保存失败：{e}")
            win.destroy()

        btns = tk.Frame(win, bg=BG)
        btns.pack(fill="x", padx=16, pady=12)
        tk.Button(btns, text="保存", command=save, bg="#7fb8e8", fg="white",
                  relief="flat", font=("Microsoft YaHei", 10), padx=18, pady=4).pack(side="left")
        tk.Button(btns, text="取消", command=win.destroy, bg="#c9e6b8", fg="#2f5540",
                  relief="flat", font=("Microsoft YaHei", 10), padx=18, pady=4
                  ).pack(side="left", padx=8)
        menu = tk.Frame(win, bg=BG)
        menu.pack(fill="x", padx=14, pady=(8, 2))
        entries = [("战术卡", self.open_cards_window),
                   ("队友：领骑", lambda: self._send_team_keys("pace")),
                   ("队友：轮换领骑", lambda: self._send_team_keys("rotate")),
                   ("队友：保持", lambda: self._send_team_keys("hold")),
                   ("转会期", self.open_transfer_window),
                   ("经纪人", self.open_agent_window),
                   ("装备商店", self.open_shop_window)]
        for c in range(3):
            menu.columnconfigure(c, weight=1)
        for i, (txt2, cmd) in enumerate(entries):
            tk.Button(menu, text=txt2, command=cmd, bg="#7fb8e8", fg="white",
                      relief="flat", font=("Microsoft YaHei", 9), padx=6, pady=4
                      ).grid(row=i // 3, column=i % 3, sticky="ew", padx=2, pady=2)
        tk.Label(win, text="提示：Ctrl+Alt+D 打开这个菜单，F9 隐藏/显示", fg=BLUE, bg=BG,
                 font=("Microsoft YaHei", 9)).pack(anchor="w", padx=16)

    # ---------------------------------------------------------------- 转会窗口
    def open_transfer_window(self) -> None:
        if pcm26_transfer is None:
            return
        if getattr(self, "_transfer_win", None) and self._transfer_win.winfo_exists():
            self._transfer_win.lift()
            return
        try:
            data = pcm26_transfer.ensure_offers()
        except Exception as e:
            self.lbl_say.config(text=f"派蒙：转会数据读取失败（{e}）")
            return
        player = data.get("player") or {}
        offers = data.get("offers") or []
        blocked = data.get("blocked") or ""
        win = tk.Toplevel(self.root)
        self._transfer_win = win
        win.title("转会期")
        win.configure(bg=BG)
        win.geometry("460x460")
        try:
            win.attributes("-topmost", True)
        except Exception:
            pass
        tk.Label(win, text="转会期", fg=PINK, bg=BG,
                 font=("Microsoft YaHei", 13, "bold")).pack(anchor="w", padx=14, pady=(12, 4))
        next_team = player.get("next_team_name") or ""
        tk.Label(win, text=f"{player.get('rider_name','')}  ·  {player.get('team_name','?')}"
                           f"  ·  {int(player.get('wage') or 0):,} €/月",
                 fg=BLUE, bg=BG, font=("Microsoft YaHei", 9),
                 wraplength=430, justify="left").pack(anchor="w", padx=14)
        if next_team:
            tk.Label(win, text=f"下赛季已签：{next_team}", fg=GREEN, bg=BG,
                     font=("Microsoft YaHei", 9), wraplength=430,
                     justify="left").pack(anchor="w", padx=14)
        if blocked:
            tk.Label(win, text=f"合同期内暂无转会报价（下赛季已签：{blocked}）",
                     fg=WARN, bg=BG, font=("Microsoft YaHei", 10),
                     wraplength=420, justify="left").pack(anchor="w", padx=14, pady=(12, 4))
            tk.Label(win, text="等这份合同到期后再开放转会谈判。",
                     fg=BLUE, bg=BG, font=("Microsoft YaHei", 9)).pack(anchor="w", padx=14)
            return
        tk.Label(win, text="收到的报价：", fg=FG, bg=BG,
                 font=("Microsoft YaHei", 10)).pack(anchor="w", padx=14, pady=(10, 4))

        body = tk.Frame(win, bg=BG)
        body.pack(fill="both", expand=True, padx=14)
        for off in offers:
            txt = (f"{off['team']}  ·  {off['wage']:,}/月  ·  {off['years']} 年  ·  {off['role']}"
                   f"  （签字费 {off['bonus']:,}）")

            def pick(o=off):
                try:
                    pcm26_transfer.choose(o)
                    if pcm26_story is not None:
                        st = pcm26_story.load_state()
                        st["popularity"] = int(st.get("popularity", 0)) + 2
                        st["team_relation"] = int(st.get("team_relation", 0)) - 1
                        pcm26_story.save_state(st)
                    self.lbl_say.config(
                        text=f"派蒙：已和 {o['team']} 达成转会意向（下季生效，待写存档）")
                except Exception as e:
                    self.lbl_say.config(text=f"派蒙：记录失败（{e}）")
                win.destroy()

            tk.Button(body, text=txt, command=pick, bg="#7fb8e8", fg="white",
                      relief="flat", anchor="w", justify="left", wraplength=420,
                      font=("Microsoft YaHei", 9), padx=8, pady=5).pack(fill="x", pady=2)

        tk.Label(win, text="当前只记录意向上季生效；写存档功能还没启用。",
                 fg=BLUE, bg=BG, font=("Microsoft YaHei", 8)).pack(anchor="w", padx=14, pady=(8, 0))

    # ---------------------------------------------------------------- 剧情/采访
    def _show_story_card(self, metrics, depth=0):
        """赛后剧情卡：采访或阈值后续事件，最多连续 2 张。"""
        if pcm26_story is None or depth > 1:
            return
        if not int(self.cfg.get("story_events", 0)):
            return
        if depth == 0 and getattr(self, "_interview_done", False):
            return
        if depth == 0:
            self._interview_done = True
        try:
            state = pcm26_story.load_state()
            card = pcm26_story.pick_card(state, metrics)
            if not card:
                return
            pop = int(state.get("popularity", 0))
            team = int(state.get("team_relation", 0))
        except Exception:
            return
        title = "赛后采访" if card.get("kind") == "interview" else "车队/剧情"
        try:
            win = tk.Toplevel(self.root)
            win.title(title)
            win.configure(bg=BG)
            win.geometry("400x340")
            win.resizable(False, False)
            try:
                win.attributes("-topmost", True)
                win.update_idletasks()
                sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
                win.geometry(f"+{(sw - 400) // 2}+{(sh - 340) // 2}")
                win.lift()
                win.focus_force()
            except Exception:
                pass
            tk.Label(win, text=title, fg=PINK, bg=BG,
                     font=("Microsoft YaHei", 12, "bold")).pack(anchor="w", padx=14, pady=(12, 4))
            tk.Label(win, text=f"人气 {pop:+d}   车队关系 {team:+d}", fg=BLUE, bg=BG,
                     font=("Microsoft YaHei", 9)).pack(anchor="w", padx=14)
            tk.Label(win, text=card["q"], fg=FG, bg=BG, wraplength=360, justify="left",
                     font=("Microsoft YaHei", 10)).pack(anchor="w", padx=14, pady=(10, 8))

            def choose(opt):
                try:
                    pcm26_story.apply_choice(state, card, opt)
                    st2 = pcm26_story.load_state()
                    self.lbl_say.config(
                        text=f"派蒙：记录好了（人气 {st2.get('popularity',0):+d}，"
                             f"车队 {st2.get('team_relation',0):+d}），{opt.get('note','')}")
                except Exception:
                    pass
                win.destroy()
                if depth == 0:
                    try:
                        self.root.after(2500, lambda: self._show_story_card(metrics, depth + 1))
                    except Exception:
                        pass

            for opt in card["options"]:
                tk.Button(win, text=opt["text"], command=lambda o=opt: choose(o),
                          bg="#7fb8e8", fg="white", relief="flat", anchor="w",
                          font=("Microsoft YaHei", 10), padx=10, pady=5,
                          wraplength=340, justify="left").pack(fill="x", padx=14, pady=2)
            def later():
                try:
                    pcm26_story.postpone(state, card)
                    self.lbl_say.config(text="派蒙：采访先记着，下次再聊～")
                except Exception:
                    pass
                win.destroy()

            tk.Button(win, text="稍后再说（下次再弹）", command=later,
                      bg="#c9e6b8", fg="#2f5540", relief="flat",
                      font=("Microsoft YaHei", 9)).pack(anchor="w", padx=14, pady=(8, 2))
            tk.Label(win, text="选择影响人气/车队关系，并给下一场加成",
                     fg=BLUE, bg=BG, font=("Microsoft YaHei", 8)).pack(anchor="w", padx=14)
        except Exception:
            pass

    def _apply_pending_buff(self) -> None:
        if pcm26_story is None or getattr(self, "_buff_done", False):
            return
        if not (self.mem and getattr(self, "_physio", 0)):
            return
        self._buff_done = True
        try:
            pending = pcm26_story.take_pending()
            if not pending:
                return
            cur_raw = self.mem.rd(self._physio + BLUE_CUR, 4)
            mx_raw = self.mem.rd(self._physio + BLUE_MAX, 4)
            if len(cur_raw) != 4 or len(mx_raw) != 4:
                return
            cur = struct.unpack("<f", cur_raw)[0]
            mx = struct.unpack("<f", mx_raw)[0]
            notes = []
            pct = float(pending.get("energy_pct") or 0)
            if abs(pct) >= 0.01:
                cur = max(0.0, min(mx, cur + mx * pct / 100.0))
                notes.append(f"体力 {pct:+.0f}%")
            max_pct = float(pending.get("energy_max_pct") or 0)
            if abs(max_pct) >= 0.01:
                mx = max(1.0, mx * (1.0 + max_pct / 100.0))
                self.mem.wr(self._physio + BLUE_MAX, struct.pack("<f", mx))
                cur = max(0.0, min(mx, cur + mx * max_pct / 100.0))
                notes.append(f"体力上限 {max_pct:+.0f}%")
            self.mem.wr(self._physio + BLUE_CUR, struct.pack("<f", cur))
            regen = float(pending.get("regen_pct") or 0)
            if abs(regen) >= 0.01:
                self._regen = {"pct": regen, "until": time.time() + 600.0,
                               "accum": 0.0, "last": time.time()}
                notes.append(f"恢复 {regen:+.0f}%")
            if notes:
                self.lbl_say.config(
                    text=f"派蒙：本场加成 {' / '.join(notes)}（{pending.get('note','采访')}）")
        except Exception:
            pass

    def _apply_regen(self) -> None:
        rg = getattr(self, "_regen", None)
        if not rg or time.time() > rg["until"] or not self._physio:
            return
        now = time.time()
        dt = now - rg.get("last", now)
        if dt < 0.5:
            return
        rg["last"] = now
        try:
            mx_raw = self.mem.rd(self._physio + BLUE_MAX, 4)
            cur_raw = self.mem.rd(self._physio + BLUE_CUR, 4)
            if len(mx_raw) != 4 or len(cur_raw) != 4:
                return
            mx = struct.unpack("<f", mx_raw)[0]
            cur = struct.unpack("<f", cur_raw)[0]
            # regen_pct 表示 10 分钟内均匀恢复的百分比
            add = mx * (rg["pct"] / 100.0) * (dt / 600.0)
            cur = max(0.0, min(mx, cur + add))
            self.mem.wr(self._physio + BLUE_CUR, struct.pack("<f", cur))
        except Exception:
            pass

    def _auto_screenshot(self) -> None:
        if not int(self.cfg.get("auto_screenshot", 1)):
            return
        try:
            from PIL import ImageGrab
            out_dir = ROOT / "build" / "screenshots"
            out_dir.mkdir(parents=True, exist_ok=True)
            path = out_dir / f"race_{time.strftime('%Y%m%d_%H%M%S')}.png"
            ImageGrab.grab().save(path)
            return path
        except Exception:
            return None

    def _low_energy_alert(self, pct) -> None:
        if not int(self.cfg.get("alert_sound", 1)):
            return
        threshold = float(self.cfg.get('alert_energy', 25) or 25)
        if pct is None or pct > threshold or self._low_beep_done:
            return
        self._low_beep_done = True
        try:
            import winsound
            winsound.PlaySound("SystemExclamation",
                               winsound.SND_ALIAS | winsound.SND_ASYNC)
        except Exception:
            pass

    def start_hide_hotkey(self) -> None:
        threading.Thread(target=self._hide_hotkey_loop, daemon=True).start()

    def _hide_hotkey_loop(self) -> None:
        try:
            user32 = ctypes.WinDLL("user32", use_last_error=True)
            user32.RegisterHotKey.restype = wt.BOOL
            user32.RegisterHotKey(None, 9, 0x4000, 0x78)   # F9
            user32.RegisterHotKey(None, 10, 0x0003, 0x44)  # Ctrl+Alt+D
            msg = wt.MSG()
            while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
                if msg.message == 0x0312:
                    if msg.wParam == 9:
                        self.root.after(0, self._toggle_visible)
                    elif msg.wParam == 10:
                        self.root.after(0, self.open_settings)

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

    def _fit_window(self) -> None:
        try:
            self.root.update_idletasks()
            w = self.root.winfo_reqwidth()
            h = self.root.winfo_reqheight() + 26
            x = self.root.winfo_x()
            y = self.root.winfo_y()
            sw = self.root.winfo_screenwidth()
            sh = self.root.winfo_screenheight()
            x = max(0, min(x, sw - w - 8))
            y = max(0, min(y, sh - h - 48))
            self.root.geometry(f"{w}x{h}+{x}+{y}")
        except Exception:
            pass

    def _apply_backdrop(self) -> None:
        """Win11 亚克力(毛玻璃) + 圆角，走 DWM 合成器，几乎不耗 CPU。"""
        try:
            u = ctypes.windll.user32
            dwm = ctypes.windll.dwmapi
            hwnd = u.GetParent(self.root.winfo_id()) or self.root.winfo_id()
            corner = ctypes.c_int(2)  # DWMWCP_ROUND
            dwm.DwmSetWindowAttribute(ctypes.c_void_p(hwnd), 33, ctypes.byref(corner), 4)

            class ACCENT(ctypes.Structure):
                _fields_ = [("AccentState", ctypes.c_int), ("AccentFlags", ctypes.c_int),
                            ("GradientColor", ctypes.c_uint), ("AnimationId", ctypes.c_int)]

            class DATA(ctypes.Structure):
                _fields_ = [("Attribute", ctypes.c_int), ("Data", ctypes.c_void_p),
                            ("SizeOfData", ctypes.c_size_t)]

            accent = ACCENT(4, 2, 0xCC0B1220, 0)  # ACCENT_ENABLE_ACRYLICBLURBEHIND
            data = DATA(19, ctypes.cast(ctypes.pointer(accent), ctypes.c_void_p),
                        ctypes.sizeof(accent))
            u.SetWindowCompositionAttribute(ctypes.c_void_p(hwnd), ctypes.byref(data))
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
