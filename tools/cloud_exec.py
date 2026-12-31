#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SSH 远程执行助手（密码从环境变量 CLOUD_PW 读取）。"""
from __future__ import annotations

import os
import sys

import paramiko

HOST = os.environ.get("CLOUD_HOST", "connect.westc.seetacloud.com")
PORT = int(os.environ.get("CLOUD_PORT", "27419"))
USER = os.environ.get("CLOUD_USER", "root")


def main():
    pw = os.environ.get("CLOUD_PW", "")
    cmd = " ".join(sys.argv[1:])
    if not cmd:
        print("usage: cloud_exec.py <command>")
        return 2
    cli = paramiko.SSHClient()
    cli.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    cli.connect(HOST, port=PORT, username=USER, password=pw, timeout=20)
    stdin, stdout, stderr = cli.exec_command(cmd, timeout=600)
    out = stdout.read().decode("utf-8", "replace")
    err = stderr.read().decode("utf-8", "replace")
    code = stdout.channel.recv_exit_status()
    print(out, end="")
    if err:
        print("[stderr]", err, end="")
    print(f"[exit {code}]")
    cli.close()
    return code


if __name__ == "__main__":
    raise SystemExit(main())
