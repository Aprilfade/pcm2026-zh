#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SFTP 上传文件到云主机（密码从 CLOUD_PW 读取）。"""
from __future__ import annotations

import os
import sys
import time

import paramiko

HOST = os.environ.get("CLOUD_HOST", "connect.westc.seetacloud.com")
PORT = int(os.environ.get("CLOUD_PORT", "27419"))
USER = os.environ.get("CLOUD_USER", "root")


def main():
    local, remote = sys.argv[1], sys.argv[2]
    pw = os.environ.get("CLOUD_PW", "")
    tr = paramiko.Transport((HOST, PORT))
    tr.connect(username=USER, password=pw)
    sftp = paramiko.SFTPClient.from_transport(tr)
    total = os.path.getsize(local)
    last = [0.0, time.time()]

    def cb(done, _total):
        now = time.time()
        if done - last[0] > 20 * 1024 * 1024 or done == total:
            speed = (done - last[0]) / max(1e-6, now - last[1]) / 1e6
            print(f"{done/1e6:.0f}/{total/1e6:.0f} MB  {speed:.1f} MB/s", flush=True)
            last[0] = done
            last[1] = now

    t0 = time.time()
    sftp.put(local, remote, callback=cb)
    print(f"done in {time.time()-t0:.1f}s", flush=True)
    sftp.close()
    tr.close()


if __name__ == "__main__":
    main()
