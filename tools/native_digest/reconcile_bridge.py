"""桥接表三方对账：bridge × EXT字典 × 存档结构 × N批符号RVA。

用法（仓库根目录）：
    python -I -B tools/native_digest/reconcile_bridge.py "<native 目录>"
输入：<native>/M*/reports/Phase_M*-bridge.md、<native>/M01/src/ref-vm-ext-safe.md、
      <native>/save_facts/save_schema.md、本目录 n_symbols_rva.json
输出：tools/native_digest/bridge_reconciled.json（逐行 + flags）
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
NATIVE = Path(sys.argv[1])
OUT = HERE / "bridge_reconciled.json"

# 手工复核确认的误配/错误（见 docs/native-static-review-2026-12-31.md）
MANUAL = {
    ("M20", "1253"): ("rva_conflict", "桥接 RVA 0x6f35c0 与 N 字典 CheckDate 0x6f36a0 冲突；0x6f35c0 实为另一日期辅助函数"),
    ("M41", "1130"): ("semantic_mismatch", "字典调用例 Dialbox_BookStage_Click；候选 TrainingStage_Preparation::RemoveProgramNews 语义不符"),
    ("M41", "525"): ("semantic_mismatch", "字典调用例 DashBoardNewsRow_Set；候选 CAssert::fnFormatString 不符"),
    ("M45", "169"): ("semantic_mismatch", "字典调用例 FastListForm_BuildTitleJoin；候选 SelectTable 不符"),
    ("M28", "1230"): ("semantic_mismatch", "无字典调用例；仅 Teammate 词根 → CheckTeammateRequestNews"),
}


def load_dictionary(path):
    d = {}
    for ln in path.read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.match(r"^EXT (\d+) \| (.*?) \| 参数:(\S+) \| 调用例:(.*)$", ln)
        if m:
            d.setdefault(int(m.group(1)), {"name": m.group(2).strip(), "argc": m.group(3).strip(),
                                           "calls": m.group(4).strip()})
    return d


def load_save_schema(path):
    cols = {}
    table = None
    for ln in path.read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.match(r"^## (T_\S+) 行数 (\d+)", ln)
        if m:
            table = m.group(1)
            continue
        if table and ln.startswith("| ") and not ln.startswith("| 列"):
            cells = [c.strip() for c in ln.strip("|").split("|")]
            if cells and re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", cells[0]):
                cols.setdefault(cells[0], []).append(table)
    return cols


def parse_bridge(native):
    rows = []
    for lane in sorted(p.name for p in native.glob("M??")):
        f = native / lane / "reports" / ("Phase_%s-bridge.md" % lane)
        if not f.exists():
            continue
        hdr = None
        for ln in f.read_text(encoding="utf-8", errors="replace").splitlines():
            if ln.startswith("| EXT编号"):
                hdr = [c.strip() for c in ln.strip("|").split("|")]
                continue
            if hdr and ln.startswith("|") and not ln.startswith("|---"):
                cells = [c.strip() for c in ln.strip("|").split("|")]
                if len(cells) >= len(hdr):
                    rows.append((lane, dict(zip(hdr, cells))))
    return rows


def main():
    dic = load_dictionary(NATIVE / "M01" / "src" / "ref-vm-ext-safe.md")
    cols = load_save_schema(NATIVE / "save_facts" / "save_schema.md")
    symb = json.loads((HERE / "n_symbols_rva.json").read_text(encoding="utf-8"))

    out = []
    stats = {"rows": 0, "dict_ok": 0, "name_mismatch": 0, "argc_mismatch": 0,
             "rva_match": 0, "rva_mismatch": 0, "rva_unknown": 0,
             "col_rows": 0, "col_found": 0, "col_missing": 0, "flags": {}}
    for lane, r in parse_bridge(NATIVE):
        stats["rows"] += 1
        try:
            ext = int(r["EXT编号"])
        except ValueError:
            continue
        de = dic.get(ext)
        name_ok = bool(de and de["name"] == r["EXT名称"])
        argc_ok = bool(de and de["argc"] == r["参数个数"])
        stats["dict_ok"] += int(bool(de))
        stats["name_mismatch"] += int(not name_ok)
        stats["argc_mismatch"] += int(not argc_ok)
        m = re.search(r"0x[0-9a-fA-F]+", r.get("原生RVA", ""))
        rva_int = int(m.group(0), 16) if m else None
        fn = r.get("原生函数", "").strip("` ")
        rva_flag = "unknown"
        nv = symb.get(fn)
        if nv and len(nv["rva"]) == 1 and rva_int is not None:
            rva_flag = "match" if int(nv["rva"][0], 16) == rva_int else "mismatch"
        stats["rva_" + rva_flag] += 1
        claim = r.get("列验证", "")
        col_found, col_missing = [], []
        if claim and claim != "无可定位列":
            stats["col_rows"] += 1
            for c in re.findall(r"\.([A-Za-z_][A-Za-z0-9_]*)", claim):
                (col_found if c in cols else col_missing).append(c)
            stats["col_found"] += len(set(col_found))
            stats["col_missing"] += len(set(col_missing))
        flag, note = MANUAL.get((lane, r["EXT编号"]), ("", ""))
        if rva_flag == "mismatch" and not flag:
            flag, note = "rva_conflict", "桥接 RVA 与 N 批符号字典不一致"
        if flag:
            stats["flags"][flag] = stats["flags"].get(flag, 0) + 1
        out.append({
            "lane": lane, "ext": ext, "ext_name": r["EXT名称"], "argc": r["参数个数"],
            "native_func": fn, "native_rva": ("0x%x" % rva_int) if rva_int else None,
            "register_order": r.get("寄存器顺序", ""), "confidence": r.get("可信度", ""),
            "source": r.get("调用例/来源篇", ""),
            "dict_calls": (de["calls"] if de else None),
            "rva_check": rva_flag,
            "columns_claimed": claim or "无可定位列",
            "columns_verified": sorted(set(col_found)), "columns_missing": sorted(set(col_missing)),
            "flag": flag, "flag_note": note,
        })
    OUT.write_text(json.dumps({"stats": stats, "rows": out}, ensure_ascii=False, indent=0), encoding="utf-8")
    print(json.dumps(stats, ensure_ascii=False))


if __name__ == "__main__":
    main()
