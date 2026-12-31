#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 PCM 的 .cdb 存档导出为 SQLite（每张 CDB 表对应一个 SQLite 表）。

兼容两种存档布局：
  - 新版本（1.12）：数值列 4 字节/行
  - 旧版本（1.3.x）：部分数值列 1 字节/行
按「payload 字节数 / 行数」自动判断宽度。

用法:
  python tools/cdb_to_sqlite.py "路径\\ProCyclist_2.cdb"
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import struct
import sys
import time
from pathlib import Path

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
sys.path.insert(0, str(ROOT / "tools"))

from cdb import read_cdb, parse_block, walk  # noqa: E402

FMT = {1: "B", 2: "H", 4: "I", 8: "Q"}


def q(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def table_rows(tbl) -> int:
    for c in tbl.children:
        if c.btype == 17:
            return 0  # placeholder, patched by caller with data
    return 0


def decode_table(data: bytes, tbl):
    rows = 0
    for c in tbl.children:
        if c.btype == 17:
            rows = struct.unpack_from("<I", data, c.payload_off)[0]
            break
    container = next((c for c in tbl.children if c.btype == 18), None)
    if container is None:
        return rows, []
    out = []
    for f in container.children:
        if f.btype != 32 or not f.name:
            continue
        kids = {g.btype: g for g in f.children}
        if 34 not in kids:
            continue
        lens_blk = kids.get(34)
        blob_blk = kids.get(35)
        payload_bytes = lens_blk.payload_end - lens_blk.payload_off
        try:
            if blob_blk is not None and rows:
                # 字符串列：长度数组 + blob
                lens = struct.unpack_from(f"<{rows}I", data, lens_blk.payload_off)
                size = struct.unpack_from("<I", data, blob_blk.payload_off)[0]
                raw = data[blob_blk.payload_off + 4: blob_blk.payload_off + 4 + size]
                vals, off = [], 0
                for ln in lens:
                    if ln <= 0:
                        vals.append("")
                        continue
                    vals.append(raw[off:off + ln - 1].decode("utf-8", "replace"))
                    off += ln
                out.append((f.name, "TEXT", vals))
                continue
            # 数值列：按宽度解码
            width = 0
            for w in (4, 2, 1, 8):
                if rows and payload_bytes >= rows * w and payload_bytes // rows == w:
                    width = w
                    break
            if width == 0:
                if rows:
                    width = 4 if payload_bytes >= rows * 4 else 1
                else:
                    continue
            n = min(rows, payload_bytes // width)
            fmt = FMT[width]
            vals = list(struct.unpack_from(f"<{n}{fmt}", data, lens_blk.payload_off))
            if len(vals) < rows:
                vals += [None] * (rows - len(vals))
            out.append((f.name, "INTEGER", vals))
        except Exception:
            continue
    return rows, out


def export(src: Path, dst: Path) -> dict:
    data = read_cdb(str(src))
    root = parse_block(data, 0)
    tables = []
    seen = set()
    for b in walk(root):
        if b.btype == 16 and b.name and b.name not in seen:
            seen.add(b.name)
            tables.append(b)

    if dst.exists():
        dst.unlink()
    conn = sqlite3.connect(str(dst))
    cur = conn.cursor()
    cur.execute("PRAGMA journal_mode=WAL")
    cur.execute("PRAGMA synchronous=OFF")

    total_rows = 0
    exported = []
    skipped = []
    for tbl in tables:
        name = tbl.name
        try:
            rows, cols = decode_table(data, tbl)
        except BaseException:
            skipped.append(name)
            continue
        if not cols:
            skipped.append(name)
            continue
        colnames, used = [], set()
        for cname, _, _ in cols:
            nm = cname
            k = 2
            while nm in used:
                nm = f"{cname}_{k}"
                k += 1
            used.add(nm)
            colnames.append(nm)
        tabsql = q(f"T_{name}")
        defs = ", ".join(q(n) + (" TEXT" if t == "TEXT" else " INTEGER")
                         for n, (_, t, _) in zip(colnames, cols))
        cur.execute(f"CREATE TABLE {tabsql} ({defs})")
        placeholders = ", ".join("?" for _ in cols)
        for start in range(0, rows, 1000):
            end = min(start + 1000, rows)
            batch = []
            for i in range(start, end):
                row = []
                for _, _, vals in cols:
                    v = vals[i] if i < len(vals) else None
                    if isinstance(v, int) and not (-2**63 <= v <= 2**63 - 1):
                        v = str(v)
                    row.append(v)
                batch.append(row)
            cur.executemany(f"INSERT INTO {tabsql} VALUES ({placeholders})", batch)
        total_rows += rows
        exported.append((name, rows, len(cols)))

    cur.execute("CREATE TABLE IF NOT EXISTS cdb_meta (key TEXT PRIMARY KEY, value TEXT)")
    meta = {
        "source": str(src),
        "size_bytes": str(src.stat().st_size),
        "exported_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "tables": str(len(exported)),
        "rows": str(total_rows),
    }
    cur.executemany("INSERT INTO cdb_meta VALUES (?,?)", list(meta.items()))
    conn.commit()
    conn.close()

    manifest = {
        "source": str(src),
        "output": str(dst),
        "size_bytes": dst.stat().st_size,
        "tables": len(exported),
        "rows": total_rows,
        "skipped": skipped,
        "detail": [{"table": n, "rows": r, "cols": c} for n, r, c in exported],
    }
    dst.with_suffix(".manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    return manifest


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cdb")
    ap.add_argument("-o", "--output", default="")
    args = ap.parse_args()
    src = Path(args.cdb)
    if not src.exists():
        print("找不到文件:", src)
        return 1
    dst = Path(args.output) if args.output else \
        ROOT / "build" / "exports" / (src.stem + ".sqlite")
    dst.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    m = export(src, dst)
    print(f"导出完成: {dst}")
    print(f"  表数量: {m['tables']}   总行数: {m['rows']}   大小: {m['size_bytes']/1048576:.1f} MB")
    print(f"  耗时: {time.time()-t0:.1f}s")
    if m["skipped"]:
        print(f"  跳过: {len(m['skipped'])} 张（{'、'.join(m['skipped'][:8])}…）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
