"""桥接表对账数据查询（给后续 AI / 其他项目直接调用）。

数据文件：tools/native_digest/bridge_reconciled.json（由 reconcile_bridge.py 生成）
用法：
    import sys; sys.path.insert(0, "tools/native_digest")
    from bridge_query import load, query
    rows = query(ext=1230)                 # 按 EXT 编号
    rows = query(native="DeleteTransferNews")  # 按原生函数名（子串，不区分大小写）
    rows = query(lane="M41")               # 按路
    rows = query(flag="rva_conflict")      # 只取被人工/规则标记的问题行
    rows = query(clean=True)               # 只取无 flag 的行
CLI：
    python -I -B tools/native_digest/bridge_query.py --ext 991
    python -I -B tools/native_digest/bridge_query.py --native TeamEval --lane M15
    python -I -B tools/native_digest/bridge_query.py --flag rva_conflict
    python -I -B tools/native_digest/bridge_query.py --stats
"""
import argparse
import json
from pathlib import Path

_DATA = Path(__file__).resolve().parent / "bridge_reconciled.json"
_CACHE = None


def load():
    global _CACHE
    if _CACHE is None:
        _CACHE = json.loads(_DATA.read_text(encoding="utf-8"))
    return _CACHE


def query(ext=None, native=None, lane=None, flag=None, clean=False):
    rows = load()["rows"]
    if ext is not None:
        rows = [r for r in rows if r["ext"] == int(ext)]
    if native:
        n = native.lower()
        rows = [r for r in rows if n in r["native_func"].lower()]
    if lane:
        rows = [r for r in rows if r["lane"] == lane]
    if flag:
        rows = [r for r in rows if r["flag"] == flag]
    if clean:
        rows = [r for r in rows if not r["flag"]]
    return rows


def fmt(r):
    extra = []
    if r["rva_check"] in ("match", "mismatch"):
        extra.append("rva=%s" % r["rva_check"])
    if r["columns_verified"]:
        extra.append("cols:" + ",".join(r["columns_verified"][:3]))
    if r["flag"]:
        extra.append("FLAG=%s(%s)" % (r["flag"], r["flag_note"][:40]))
    return "%s EXT %s %s(%s) -> %s %s | %s | 调用例:%s | %s" % (
        r["lane"], r["ext"], r["ext_name"], r["argc"], r["native_func"], r["native_rva"],
        r["confidence"], r["dict_calls"], " ".join(extra) if extra else "-")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ext"); ap.add_argument("--native"); ap.add_argument("--lane")
    ap.add_argument("--flag"); ap.add_argument("--clean", action="store_true")
    ap.add_argument("--stats", action="store_true")
    a = ap.parse_args()
    if a.stats:
        print(json.dumps(load()["stats"], ensure_ascii=False, indent=1)); return
    rows = query(a.ext, a.native, a.lane, a.flag, a.clean)
    for r in rows:
        print(fmt(r))
    print("-- %d rows" % len(rows))


if __name__ == "__main__":
    main()
