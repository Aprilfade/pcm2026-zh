"""离线对照英文原文，按出现顺序检查 PCM26 译文中的变量、链接和转义。"""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

if __package__:
    from .check_zh_cn import LINK, TAG, VARIABLE
else:
    from check_zh_cn import LINK, TAG, VARIABLE


ROOT = Path(__file__).resolve().parents[1]
TRANSLATIONS = ROOT / "translations" / "zh-CN.json"
CATALOG = ROOT / "build" / "catalog.json"

# Work on decoded JSON. A literal backslash pair consumes both characters,
# so the second one cannot start a spurious \n. Space after % is prose in LOC.
TOKEN = re.compile(
    rf"(?P<variable>{VARIABLE.pattern})"
    rf"|(?P<tag>{TAG.pattern})"
    r"""|(?P<escape>\\(?:x[0-9a-fA-F]{2}|u[0-9a-fA-F]{4}|U[0-9a-fA-F]{8}|[\\/'"abfnrtv0])|%%|\{\{|\}\})"""
    r"|(?P<control>[\x00-\x1f])"
    r"|(?P<printf>%(?:[0-9]+\$)?[-+#0]*+(?:[0-9]+|\*)?(?:\.(?:[0-9]+|\*))?"
    r"(?:hh|ll|[hlLjzt])?[diuoxXfFeEgGaAcspn](?![a-zA-Z]))"
    r"|(?P<brace>\{[0-9]+(?:![rsa])?(?:, *-?[0-9]+)?(?::[^{}\r\n]*)?\})"
)


def tokens(text):
    """Keep link boundaries so moving a variable outside its label is visible."""
    def scan(start, end):
        for match in TOKEN.finditer(text, start, end):
            yield match.lastgroup, match[0]

    start = 0
    for link in LINK.finditer(text):
        yield from scan(start, link.start())
        yield "link", link[1]
        # #TEAM{0} contains a numeric label, #TEAM{{0}} a numbered argument.
        yield from scan(*link.span(2))
        yield "end", "}"
        start = link.end()
    yield from scan(start, len(text))


LABEL = {"variable": "变量", "link": "链接起点", "end": "链接终点", "tag": "标签",
         "escape": "转义", "control": "控制符", "printf": "printf", "brace": "编号占位符"}


def label(token):
    # Never print free text, variable names, link targets or markup attributes.
    kind, value = token
    if kind == "escape" and len(value) == 2:
        return value
    if kind == "control":
        return {"\n": "LF", "\r": "CR", "\t": "TAB"}.get(value, "控制符")
    if kind == "printf" and not re.search(r"[0-9]{4}", value):
        return value
    if kind == "brace" and re.fullmatch(r"\{[0-9]{1,3}\}", value):
        return value
    return LABEL[kind]


def counts(delta):
    totals = Counter()
    for token, n in delta.items():
        totals[label(token)] += n
    return "、".join(f"{name}×{n}" for name, n in totals.items())


def compare(source, zh):
    expected, actual = list(tokens(source)), list(tokens(zh))
    if expected == actual:
        return "ok", ""
    pos = next((i for i, (a, b) in enumerate(zip(expected, actual)) if a != b),
               min(len(expected), len(actual)))
    before, after = Counter(expected), Counter(actual)
    if before != after:
        reasons = []
        if missing := before - after:
            reasons.append("缺少 " + counts(missing))
        if extra := after - before:
            reasons.append("多出 " + counts(extra))
        if missing and extra:
            reasons.append(f"首处差异在第{pos + 1}项")
        return "count", "数量或类型不同，" + "，".join(reasons)

    # The equal prefix has already consumed the same occurrences on both sides.
    moved = actual.index(expected[pos], pos + 1)
    return "order", (f"顺序不同，原文第{pos + 1}项（{label(expected[pos])}）"
                     f"移至译文第{moved + 1}项")


def unique_fields(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def read_rows(path, name):
    try:
        rows = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_fields)
    except OSError as exc:
        raise ValueError(f"无法读取{name}（{type(exc).__name__}）") from None
    except json.JSONDecodeError as exc:
        raise ValueError(f"{name} JSON 无效，行 {exc.lineno} 列 {exc.colno}") from None
    except (ValueError, RecursionError):
        raise ValueError(f"{name}须为 UTF-8 JSON，字段不可重复") from None
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"{name}须为非空数组")
    index = {}
    for n, row in enumerate(rows, 1):
        if not isinstance(row, dict) or type(row.get("idloc")) is not int:
            raise ValueError(f"{name}第{n}条缺少整数 idloc")
        ident = row["idloc"]
        if ident in index:
            raise ValueError(f"{name} idloc={ident} 重复")
        index[ident] = row
    return index


def check_row(row, original):
    if original is None:
        return "invalid", "找不到对应原文"
    if not isinstance(row.get("strid"), str) or original.get("strid") != row["strid"]:
        return "invalid", "strid 缺失或与原文不符"
    source, zh = original.get("source"), row.get("zh")
    if not isinstance(source, str) or not isinstance(zh, str):
        return "invalid", "source 或 zh 缺失或不是字符串"
    try:
        digest = sha256(source.encode("utf-8")).hexdigest()
    except UnicodeEncodeError:
        return "invalid", "原文含无效 Unicode"
    if row.get("source_sha256") != digest:
        return "invalid", "source_sha256 缺失或与原文不符"
    return compare(source, zh)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     epilog="退出码 0 一致，1 有格式差异，2 输入错误或原文无法核对。")
    parser.add_argument("translations", type=Path, nargs="?", default=TRANSLATIONS,
                        help="待检查译文，默认 translations/zh-CN.json")
    parser.add_argument("--source", type=Path, default=CATALOG,
                        help="原文 JSON 数组（idloc、strid、source），默认 build/catalog.json")
    args = parser.parse_args(argv)
    try:
        current = read_rows(args.translations, "译文")
        catalog = read_rows(args.source, "原文目录（默认 build/catalog.json，可用 --source 指定）")
    except ValueError as exc:
        print(f"输入错误，{exc}", file=sys.stderr)
        return 2

    totals = Counter()
    for ident, row in current.items():
        result, reason = check_row(row, catalog.get(ident))
        totals[result] += 1
        if reason:
            print(f"idloc={ident} {reason}")
    issues = totals["count"] + totals["order"]
    print(f"rows={len(current)} checked={len(current) - totals['invalid']} ok={totals['ok']} "
          f"count={totals['count']} order={totals['order']} issues={issues} invalid={totals['invalid']}")
    return 2 if totals["invalid"] else int(issues > 0)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
