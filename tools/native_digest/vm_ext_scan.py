"""静态扫描 PCM.cxe Chk 的 VM 字节码：统计每个 EXT 的 CALL 点与连续压栈顺序。
只读 build/pcm_cxe_chk.bin；不运行游戏。用法：python tools/native_digest/vm_ext_scan.py [out.json]
输出按 EXT 聚合：调用点数、完整前序数、压栈模式计数（含样本调用点）。
"""
import json
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "build"))
import phase136_vm_disasm as D  # noqa: E402  提供 code / LEN / annotate / EXT_NAMES
import phase136_vm_functions as F  # noqa: E402  提供 FUNCS（start/end/name）


def push_label(addr, op, b):
    if op == 0x02:
        idx = struct.unpack_from("<I", b, 1)[0]
        ref = b[6]
        if ref == 0:
            return "pushglobal[%d]" % idx
        if ref == 1:
            return "pushframe[%d]" % idx
        return "pushvar(r%d)[%d]" % (ref, idx)
    if op == 0x04:
        typ = b[5]
        return "push常量(浮点)" if typ == 3 else "push常量(整数)"
    return None


def scan():
    per = defaultdict(lambda: {"name": None, "sites": 0, "complete": 0,
                               "patterns": Counter(), "samples": {}})
    for fn in F.FUNCS:
        p, end = fn["start"], fn["end"]
        ins = []
        while p < end:
            op = D.code[p]
            ln = D.LEN.get(op, 1)
            if ln <= 0:
                break
            ins.append((p, op, D.code[p:p + ln]))
            p += ln
        for i, (a, op, b) in enumerate(ins):
            if op != 0x0F:
                continue
            idx, argc = struct.unpack_from("<IH", b, 1)
            pushes = []
            j = i - 1
            while j >= 0 and len(pushes) < argc:
                o2 = ins[j][1]
                if o2 == 0x48:  # line marker: skip
                    j -= 1
                    continue
                lab = push_label(ins[j][0], o2, ins[j][2])
                if lab is None:
                    break
                pushes.append(lab)
                j -= 1
            pushes.reverse()
            e = per[idx]
            e["name"] = D.EXT_NAMES[idx] if idx < len(D.EXT_NAMES) else "?"
            e["sites"] += 1
            if len(pushes) == argc:
                e["complete"] += 1
                key = " → ".join(pushes)
                e["patterns"][key] += 1
                if key not in e["samples"]:
                    e["samples"][key] = {"ip": hex(a), "func": fn["name"]}
    out = {}
    for idx in sorted(per):
        e = per[idx]
        top = e["patterns"].most_common(3)
        out[str(idx)] = {
            "name": e["name"], "sites": e["sites"], "complete": e["complete"],
            "top": [[k, v] for k, v in top], "distinct_patterns": len(e["patterns"]),
            "samples": {k: e["samples"][k] for k, _ in top},
        }
    return out


if __name__ == "__main__":
    out = scan()
    dst = Path(sys.argv[1] if len(sys.argv) > 1 else "build/vm_ext_scan.json")
    dst.write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
    tot = sum(v["sites"] for v in out.values())
    print("EXTS with call sites:", len(out), "calls:", tot, "->", dst)
