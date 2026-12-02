#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PCM26 一站式启动器（图形界面）

打开后自动：
  1. 青训/经理模式结算（成长、续约、目标奖励、返老还童）
  2. 个人模式结算（防衰退）
  3. 个人钱包收入入账
然后提供按钮：
  - 状态恢复（2 万）/ 经纪人（30 万）/ 年轻 1 岁（100 万）
  - 启动游戏
"""
from __future__ import annotations

import json
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, scrolledtext

ROOT = Path(__file__).resolve().parents[1]
PY = ROOT / ".venv" / "Scripts" / "python.exe"
GAME_URI = "steam://rungameid/3936530"
WALLET_STATE = ROOT / "build" / "procyclist_wallet.json"


def wallet_balance() -> int:
    try:
        st = json.loads(WALLET_STATE.read_text(encoding="utf-8"))
        return int(st.get("balance", 0))
    except Exception:
        return 0


class Launcher:
    def __init__(self, root: tk.Tk):
        self.root = root
        root.title("PCM26 中文版启动器")
        root.geometry("620x520")
        root.configure(bg="#1b1b24")
        root.resizable(False, False)

        title = tk.Label(root, text="PCM26 中文版  ·  一键启动", font=("Microsoft YaHei UI", 15, "bold"),
                         fg="#f5c542", bg="#1b1b24")
        title.pack(pady=10)

        self.balance_var = tk.StringVar(value="钱包余额：读取中…")
        balance = tk.Label(root, textvariable=self.balance_var, font=("Microsoft YaHei UI", 12),
                           fg="#7dd3fc", bg="#1b1b24")
        balance.pack()

        btn_frame = tk.Frame(root, bg="#1b1b24")
        btn_frame.pack(pady=12)

        def mk(text, cmd, color="#2d6cdf"):
            return tk.Button(btn_frame, text=text, command=cmd, font=("Microsoft YaHei UI", 11, "bold"),
                             bg=color, fg="white", activebackground="#444", width=16, height=2)

        mk("状态恢复 (2万)", self.buy_restore).grid(row=0, column=0, padx=6, pady=4)
        mk("经纪人 (30万)", self.buy_agent).grid(row=0, column=1, padx=6, pady=4)
        mk("年轻1岁 (100万)", self.buy_age).grid(row=0, column=2, padx=6, pady=4)
        mk("启动游戏", self.launch_game, "#22a06b").grid(row=1, column=0, columnspan=3, sticky="ew",
                                                          padx=6, pady=8)

        self.log = scrolledtext.ScrolledText(root, height=13, font=("Consolas", 9),
                                             bg="#111118", fg="#d7d7e0", insertbackground="white")
        self.log.pack(fill="both", expand=True, padx=12, pady=(4, 10))

        self.say("正在执行启动前结算…")
        threading.Thread(target=self.settle, daemon=True).start()

    def say(self, text: str) -> None:
        self.log.insert("end", text + "\n")
        self.log.see("end")

    def refresh_balance(self) -> None:
        self.balance_var.set(f"钱包余额：{wallet_balance():,} 元")

    def run_tool(self, args: list[str]) -> str:
        try:
            out = subprocess.run([str(PY), *args], cwd=str(ROOT), capture_output=True,
                                 text=True, encoding="utf-8", errors="replace", timeout=600)
            text = (out.stdout or "") + (out.stderr or "")
            return text.strip()
        except Exception as e:
            return f"执行失败: {e}"

    def settle(self) -> None:
        for name, args in (
            ("青训/经理模式", ["tools/youth_manager.py", "apply"]),
            ("个人模式", ["tools/pcm2026_procyclist.py", "auto"]),
            ("钱包收入", ["tools/pcm2026_wallet.py", "income"]),
        ):
            self.say(f"—— {name} ——")
            self.say(self.run_tool(args))
        self.root.after(0, self.refresh_balance)

    def buy(self, item: str) -> None:
        self.say(f"—— 购买 {item} ——")
        text = self.run_tool(["tools/pcm2026_wallet.py", "buy", item])
        self.say(text)
        self.refresh_balance()

    def buy_restore(self):
        threading.Thread(target=self.buy, args=("restore",), daemon=True).start()

    def buy_agent(self):
        threading.Thread(target=self.buy, args=("agent",), daemon=True).start()

    def buy_age(self):
        if messagebox.askyesno("确认", "花费 100 万让车手年轻 1 岁？"):
            threading.Thread(target=self.buy, args=("age",), daemon=True).start()

    def launch_game(self) -> None:
        self.say("正在通过 Steam 启动 PCM26…")
        try:
            import os
            os.startfile(GAME_URI)  # noqa: S606
        except Exception:
            subprocess.Popen(["cmd", "/c", "start", "", GAME_URI])
        self.say("已发出启动请求，窗口可以关闭。")


def main() -> None:
    root = tk.Tk()
    Launcher(root)
    root.mainloop()


if __name__ == "__main__":
    main()
