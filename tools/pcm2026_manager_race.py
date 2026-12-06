#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PCM26 经理模式 · 实时战术面板（原型）

在 3D 比赛里读取我方车手的实时状态：
- 8 名首发：距离位置、体力 %、功率 W、速度
- 队内排序（谁在最前 / 谁落后）
- 派蒙实时提示：主将状态、体力告警、进攻/掉队提醒

数据来源（已逆向）：
- 比赛对象：GameCyclingDLL + 0xDF3858
- 比赛对象 +0xD0 起的车手指针数组（游戏跟踪的车手列表）
- 车辆对象：+0x28C 车手ID、+0x14 距离(m)、+0xDC 体力、+0x1A8 功率
快捷键：F11 显示/隐藏
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import json
import struct
import subprocess
import sys
import threading
import time
import tkinter as tk
from pathlib import Path

from pcm26_log import install_error_log

install_error_log("manager_race")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import pcm2026_manager_assist as MA                          # noqa: E402

POS_FILE = ROOT / "build" / "manager_race_panel_position.json"

BG = "#0f151f"
CARD = "#19222f"
EDGE = "#2c3d52"
TEXT = "#dbe7f3"
DIM = "#8fa3ba"
BLUE = "#7fc6ff"
GREEN = "#8fe3b0"
YELLOW = "#f5d78a"
WARN = "#ff8a5c"
PINK = "#f5a9b8"

GLOBAL_RACE = 0xDF3858
GLOBAL_SPLINE = 0xDF3890
GLOBAL_SERVER = 0xDF51D0
RACE_LIST_OFF = 0xD0
RACE_ID_OFF = 0xB18
SPLINE_LENGTH_OFF = 0x3C
MINFO = None


def f32(mem, addr):
    r = mem.rd(addr, 4)
    return struct.unpack("<f", r)[0] if len(r) == 4 else None


def u16(mem, addr):
    r = mem.rd(addr, 2)
    return struct.unpack("<H", r)[0] if len(r) == 2 else 0


def u32(mem, addr):
    r = mem.rd(addr, 4)
    return struct.unpack("<I", r)[0] if len(r) == 4 else 0


def u64(mem, addr):
    r = mem.rd(addr, 8)
    return struct.unpack("<Q", r)[0] if len(r) == 8 else 0


class Proc:
    def __init__(self):
        import ctypes.wintypes as wt
        self.k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self.pid = None
        self.base = None
        self.h = None
        self.refresh()

    def refresh(self) -> bool:
        try:
            pid = int(subprocess.check_output(
                ["powershell", "-NoProfile", "-Command",
                 "(Get-Process PCM-Win64-Shipping -ErrorAction SilentlyContinue | Select-Object -First 1).Id"],
                creationflags=0x08000000, stderr=subprocess.DEVNULL).decode().strip())
        except Exception:
            pid = 0
        if not pid:
            self.pid = None
            return False
        if pid != self.pid:
            self.pid = pid
            self.h = self.k32.OpenProcess(0x0400 | 0x0010 | 0x0020 | 0x0008, False, pid)
            self.base = self._module_base()
        return self.h is not None and self.base is not None

    def _module_base(self):
        class ME(ctypes.Structure):
            _fields_ = [("dwSize", wt.DWORD), ("th32ModuleID", wt.DWORD), ("th32ProcessID", wt.DWORD),
                        ("GlblcntUsage", wt.DWORD), ("ProccntUsage", wt.DWORD),
                        ("modBaseAddr", ctypes.c_void_p), ("modBaseSize", wt.DWORD),
                        ("hModule", wt.HMODULE), ("szModule", wt.WCHAR * 256), ("szExePath", wt.WCHAR * 260)]
        th = self.k32.CreateToolhelp32Snapshot(0x8 | 0x10, self.pid)
        me = ME()
        me.dwSize = ctypes.sizeof(ME)
        if not self.k32.Module32FirstW(th, ctypes.byref(me)):
            return None
        while True:
            if "GameCyclingDLL" in me.szModule:
                return me.modBaseAddr
            if not self.k32.Module32NextW(th, ctypes.byref(me)):
                return None

    def rd(self, addr, n):
        b = ctypes.create_string_buffer(n)
        g = ctypes.c_size_t(0)
        if not self.k32.ReadProcessMemory(self.h, ctypes.c_void_p(addr), b, n, ctypes.byref(g)):
            return b""
        return b.raw[:g.value]


class Panel:
    def __init__(self):
        self.proc = Proc()
        self.visible = True
        self.career = None
        self.roster = {}
        self.team_name = ""
        self.last = []
        self._prev = {}
        self.root = tk.Tk()
        self.root.title("派蒙 · 实时战术")
        self.root.configure(bg=BG)
        self.root.attributes("-topmost", True)
        self.root.geometry("420x330+1450+80")
        self._load_pos()
        self._build()
        threading.Thread(target=self._hotkey_loop, daemon=True).start()
        self._update()

    def _build(self):
        head = tk.Frame(self.root, bg=BG, padx=8, pady=4)
        head.pack(fill="x")
        tk.Label(head, text="⚡ 派蒙 · 实时战术", fg=PINK, bg=BG,
                 font=("Microsoft YaHei", 11, "bold")).pack(side="left")
        tk.Label(head, text="F11", fg=DIM, bg=BG, font=("Microsoft YaHei", 7)).pack(side="right")
        self.info = tk.Label(self.root, text="等待比赛…", fg=DIM, bg=BG, anchor="w",
                             font=("Microsoft YaHei", 8), justify="left")
        self.info.pack(fill="x", padx=8)
        self.sub = tk.Label(self.root, text="", fg=BLUE, bg=BG, anchor="w",
                            font=("Microsoft YaHei", 8), justify="left")
        self.sub.pack(fill="x", padx=8)
        self.rows = tk.Frame(self.root, bg=BG)
        self.rows.pack(fill="both", expand=True, padx=6, pady=4)
        self.labels = []
        for _ in range(8):
            lbl = tk.Label(self.rows, text="", fg=TEXT, bg=CARD, anchor="w",
                           font=("Consolas", 9), padx=4, pady=1)
            lbl.pack(fill="x", pady=1)
            self.labels.append(lbl)
        self.advice = tk.Label(self.root, text="", fg=YELLOW, bg=BG, anchor="w",
                               font=("Microsoft YaHei", 9), justify="left", wraplength=400)
        self.advice.pack(fill="x", padx=8, pady=(0, 6))
        self.root.bind("<ButtonPress-1>", self._drag_start)
        self.root.bind("<B1-Motion>", self._drag_move)
        self.root.protocol("WM_DELETE_WINDOW", self.root.destroy)

    def _load_pos(self):
        try:
            if POS_FILE.exists():
                p = json.loads(POS_FILE.read_text(encoding="utf-8"))
                self.root.geometry(f"+{int(p.get('x', 1450))}+{int(p.get('y', 80))}")
        except Exception:
            pass

    def _save_pos(self):
        try:
            POS_FILE.write_text(json.dumps({"x": self.root.winfo_x(), "y": self.root.winfo_y()}),
                                encoding="utf-8")
        except Exception:
            pass

    def _drag_start(self, e):
        self._drag = (e.x_root - self.root.winfo_x(), e.y_root - self.root.winfo_y())

    def _drag_move(self, e):
        if hasattr(self, "_drag"):
            self.root.geometry(f"+{e.x_root - self._drag[0]}+{e.y_root - self._drag[1]}")

    def _load_career(self):
        try:
            self.career = MA.Career(MA.latest_save())
            self.roster = {r["id"]: r for r in self.career.roster(self.career.player_team)}
            self.team_name = self.career.teams.get(self.career.player_team, {}).get("name", "")
        except Exception:
            pass

    # ---------------------------------------------------------------- 数据
    def _server_field(self):
        """从服务端比赛对象读取全场车手。返回 [(ptr, id, dist, speed, power, energy)]"""
        p = self.proc
        race = u64(p, p.base + GLOBAL_SERVER)
        if not (0x10000 < race < 0x7FFFFFFFFFFF):
            return [], None, None
        id_set = set(self.roster.keys()) if self.roster else set()
        # 动态找全场数组：连续指针，其目标对象 +0x3E8 是合法车手ID
        best = None
        for off in range(0, 0x40000, 0x1000):
            raw = p.rd(race + off, 0x1000)
            if len(raw) != 0x1000:
                continue
            i = 0
            while i < 0x1000 - 8:
                q = struct.unpack_from("<Q", raw, i)[0]
                if not (0x10000 < q < 0x7FFFFFFFFFFF):
                    i += 8
                    continue
                rid = u16(p, q + 0x3E8)
                if not (1 <= rid <= 60000):
                    i += 8
                    continue
                start_i = i
                cnt = 0
                while i < 0x1000 - 8:
                    q2 = struct.unpack_from("<Q", raw, i)[0]
                    if not (0x10000 < q2 < 0x7FFFFFFFFFFF):
                        break
                    rid2 = u16(p, q2 + 0x3E8)
                    if not (1 <= rid2 <= 60000):
                        break
                    cnt += 1
                    i += 8
                if cnt >= 20 and (best is None or cnt > best[1]):
                    best = (off + start_i, cnt)
                i = max(i, start_i + 8)
        if not best:
            return [], None, None
        arr_off = best[0]
        spline = u64(p, p.base + GLOBAL_SPLINE)
        total = f32(p, spline + SPLINE_LENGTH_OFF) if 0x10000 < spline < 0x7FFFFFFFFFFF else None
        race_id = u32(p, race + RACE_ID_OFF) or None
        out = []
        for i in range(best[1] + 10):
            ptr = u64(p, race + arr_off + i * 8)
            if not (0x10000 < ptr < 0x7FFFFFFFFFFF):
                break
            rid = u16(p, ptr + 0x3E8)
            if not (1 <= rid <= 60000):
                break
            dist = f32(p, ptr + 0x2C0)
            sp = f32(p, ptr + 0x2BC)
            pw = f32(p, ptr + 0x4B4)
            en = None
            ph = u64(p, ptr + 0x490)
            if 0x10000 < ph < 0x7FFFFFFFFFFF:
                cur = f32(p, ph + 0x4C)
                mx = f32(p, ph + 0x5C)
                if cur is not None and mx:
                    en = max(0.0, min(100.0, cur / mx * 100))
            if dist is None or not (-10 <= dist <= 300000):
                continue
            out.append((ptr, rid, dist, sp, pw, en))
        return out, total, race_id

    def snapshot(self):
        """返回 (全场车手列表, 总长, 比赛ID)。"""
        p = self.proc
        if not p.refresh():
            return [], None, None
        return self._server_field()

    def _update(self):
        try:
            self.tick()
        except Exception:
            pass
        self.root.after(500, self._update)

    def tick(self):
        if not self.career:
            self._load_career()
        field, total, race_id = self.snapshot()
        if not field:
            self.info.config(text="等待进入比赛…（需要 3D 比赛画面）")
            for lbl in self.labels:
                lbl.config(text="", fg=TEXT, bg=CARD)
            self.advice.config(text="")
            return
        terrain = ""
        if self.career and race_id:
            prof = self.career.race_profile(race_id)
            terrain = prof.get("name", "")
            self._terrain_weights = prof.get("weights", {})
        # 全场排序
        field.sort(key=lambda x: -x[2])
        n = len(field)
        ranks = {}
        for i, (ptr, rid, dist, sp, pw, en) in enumerate(field):
            ranks[rid] = i + 1
        leader = field[0]
        remaining = (total - leader[2]) if total and total > leader[2] else None
        mine = [r for r in field if r[1] in self.roster]
        mine.sort(key=lambda x: -x[2])
        # 集团划分（间距 > 15m 视为新集团）
        groups = []
        for r in field:
            if not groups or groups[-1][-1][2] - r[2] > 15:
                groups.append([r])
            else:
                groups[-1].append(r)
        leader_team = ""
        if self.career:
            r0 = self.career.riders_by_id.get(leader[1]) if hasattr(self.career, "riders_by_id") else None
            if r0:
                leader_team = self.career.teams.get(r0["team"], {}).get("name", "")
        my_group_idx = None
        for gi, g in enumerate(groups):
            if any(r[1] in self.roster for r in g):
                my_group_idx = gi
                break
        info = f"{self.team_name} · 全场 {n} 人"
        if terrain:
            info += f" · {terrain}"
        if remaining is not None:
            info += f" · 剩 {remaining/1000:.1f}km"
        self.info.config(text=info)
        if self.career:
            lr = next((r for r in self.career.riders if r["id"] == leader[1]), None)
            lname = f"{lr['first']} {lr['last']}" if lr else "?"
            lteam = self.career.teams.get(lr["team"], {}).get("name", "") if lr else ""
        else:
            lname, lteam = "?", ""
        gtxt = f"集团 {len(groups)} 个"
        if my_group_idx is not None:
            g = groups[my_group_idx]
            gtxt += f" · 我方在 {my_group_idx + 1} 集团（{len(g)} 人）"
        self.sub.config(text=f"领先：{lname}（{lteam}） · {gtxt}")
        now = time.time()
        for i, (ptr, rid, dist, sp, pw, en) in enumerate(mine[:8]):
            gap = leader[2] - dist
            st = ""
            prev = self._prev.get(rid)
            if prev is not None and now - prev[0] < 3:
                st = "↑" if dist - prev[1] > 0.5 else "↓"
            self._prev[rid] = (now, dist)
            en_txt = f"{en:3.0f}%" if en is not None else "--"
            color = TEXT
            if en is not None and en < 25:
                color = WARN
            elif en is not None and en < 45:
                color = YELLOW
            star = "★" if rid == max(self.roster, key=lambda k: self.roster[k]["ability"]) else " "
            self.labels[i].config(
                text=f"{star}#{ranks.get(rid, 0):3d} {self.roster[rid]['first'][:9]:<9}"
                     f" {pw or 0:4.0f}W {en_txt:>5} 差{gap:6.0f}m{st}",
                fg=color, bg=(CARD if i else "#22304a"))
        for i in range(len(mine), 8):
            self.labels[i].config(text="", fg=TEXT, bg=CARD)

        # 战术提示
        w = getattr(self, "_terrain_weights", {}) or {}
        is_sprint = w.get("sprint", 0) > 0 and w.get("sprint", 0) >= max(w.values(), default=0)
        is_mountain = w.get("mountain", 0) > 0 and w.get("mountain", 0) >= max(w.values(), default=0)
        advice = []
        best = mine[0] if mine else None
        # 集团差距判断
        if my_group_idx is not None and my_group_idx > 0:
            lead_dist = leader[2]
            mg = groups[my_group_idx]
            gap_m = lead_dist - mg[0][2]
            if gap_m > 500:
                advice.append(f"🚴 我方在 {my_group_idx + 1} 集团，落后 {gap_m:.0f}m —— 需要组织追赶！")
            elif gap_m > 200:
                advice.append(f"🚴 我方在 {my_group_idx + 1} 集团，落后 {gap_m:.0f}m，可以接上")
        elif my_group_idx == 0:
            near = leader[2] - best[2] if best else 0
            if near < 15:
                advice.append("🎯 我方在领先集团！保存体力等冲刺/进攻时机")
        if best:
            gap = leader[2] - best[2]
            lspeed = leader[3] or 10.0
            secs = gap / max(1.0, lspeed)
            advice.append(f"我们最好第 {ranks.get(best[1], 0)} 名，落后领先 {gap:.0f}m（≈{secs:.0f}s）")
        low = [r for r in mine if r[5] is not None and r[5] < 30]
        if low:
            advice.append(f"⚠ 体力剩 {low[0][5]:.0f}%，快收着骑！")
        if remaining is not None and remaining < 1000:
            advice.append("⚡ 最后 1km，全力冲刺！")
        elif remaining is not None and remaining < 3000:
            advice.append("⚡ 最后 3km，冲刺手卡位准备！" if is_sprint else "⚡ 最后 3km，卡位/找机会！")
        elif is_mountain and remaining is not None and remaining < 8000:
            advice.append("⛰ 山地赛段，主将找机会进攻")
        attackers = [r for r in mine if (r[4] or 0) > 350]
        if attackers:
            advice.append(f"⚡ {self.roster[attackers[0][1]]['last']} 功率 {attackers[0][4]:.0f}W —— 进攻/领骑中")
        self.advice.config(text="\n".join(advice[:4]))

    # ---------------------------------------------------------------- 热键
    def _hotkey_loop(self):
        try:
            user32 = ctypes.WinDLL("user32", use_last_error=True)
            if not user32.RegisterHotKey(None, 22, 0x4000, 0x7A):  # F11
                return
            msg = wt.MSG()
            while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
                if msg.message == 0x0312:
                    self.root.after(0, self._toggle)
        except Exception:
            pass

    def _toggle(self):
        self._save_pos()
        if self.visible:
            self.root.withdraw()
        else:
            self.root.deiconify()
            self.root.attributes("-topmost", True)
        self.visible = not self.visible

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    Panel().run()
