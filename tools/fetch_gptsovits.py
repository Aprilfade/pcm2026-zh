#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""通过 jsDelivr 下载 GPT-SoVITS 源码（避开 GitHub 直连/代理限速）。"""
from __future__ import annotations

import json
import os
import time
import urllib.request
from pathlib import Path

REPO = "RVC-Boss/GPT-SoVITS"
BRANCH = "main"
OUT = Path(r"D:\pcm2026-tts\GPT-SoVITS")
TREE_API = f"https://data.jsdelivr.com/v1/packages/gh/{REPO}@{BRANCH}"
CDN = f"https://cdn.jsdelivr.net/gh/{REPO}@{BRANCH}/"
KEEP = {".py", ".json", ".yaml", ".yml", ".txt", ".md", ".toml", ".ini", ".cfg", ".bat", ".sh", ".cff"}
SKIP_DIRS = {"docs", "api", ".github", "webui", "tools/uvr5/uvr5_weights"}


def get(url: str, timeout: int = 30) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def walk(files, prefix=""):
    for f in files:
        name = f.get("name", "")
        path = prefix + name
        if f.get("type") == "directory":
            yield from walk(f.get("files") or [], path + "/")
        else:
            yield path, int(f.get("size") or 0)


def main():
    tree = json.loads(get(TREE_API).decode("utf-8", "replace"))
    files = list(walk(tree.get("files") or []))
    todo = []
    for path, size in files:
        ext = os.path.splitext(path)[1].lower()
        if ext not in KEEP:
            continue
        if any(path.startswith(d + "/") or path.startswith(d) for d in SKIP_DIRS):
            continue
        if size > 3_000_000:
            continue
        todo.append((path, size))
    print("text files:", len(todo), "total MB:", round(sum(s for _, s in todo) / 1e6, 1), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    ok = 0
    for i, (path, size) in enumerate(todo):
        dst = OUT / path
        dst.parent.mkdir(parents=True, exist_ok=True)
        if dst.exists() and dst.stat().st_size == size:
            ok += 1
            continue
        for attempt in range(3):
            try:
                dst.write_bytes(get(CDN + path, 60))
                ok += 1
                break
            except Exception as e:
                if attempt == 2:
                    print("FAIL", path, e, flush=True)
                time.sleep(1)
        if (i + 1) % 40 == 0:
            print(f"{i+1}/{len(todo)}", flush=True)
    print("done", ok, "/", len(todo), flush=True)


if __name__ == "__main__":
    main()
