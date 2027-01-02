"""从本地摘要重建 digest_index.json，或只读该索引进行查询。

python tools/native_digest/digest_query.py --build
python tools/native_digest/digest_query.py --name FireStaff
python tools/native_digest/digest_query.py --rva 0x251e20
python tools/native_digest/digest_query.py --keyword 假阳性 --json
"""
import argparse
import hashlib
import json
import re
from pathlib import Path

SOURCE = "docs/NATIVE_RESEARCH_DIGEST.md"
DOCUMENT = Path(__file__).resolve().parents[2] / SOURCE
INDEX = Path(__file__).with_name("digest_index.json")
GROUPS = ("ext", "symbols", "pitfalls", "notes")


def section(lines, heading):
    """按小节定位，保留从 1 开始的源行号。"""
    start = next((i for i, line in enumerate(lines) if line.startswith(heading)), None)
    if start is None:
        raise ValueError(f"缺少标题 {heading}")
    for i in range(start + 1, len(lines)):
        if lines[i].startswith("#"):
            break
        yield i + 1, lines[i]


def table(lines, heading):
    rows = [(n, s.strip()) for n, s in section(lines, heading) if s.lstrip().startswith("|")]
    if len(rows) < 3 or not rows[1][1].startswith("|---"):
        raise ValueError(f"{heading} 表格缺失或格式有误")
    for n, row in rows[2:]:
        yield n, [cell.strip() for cell in row.strip("|").split("|")]


def build_index(path=DOCUMENT):
    text = path.read_text(encoding="utf-8-sig")
    lines = text.splitlines()
    topics = {}
    for heading in ("## 5. ", "## 6. "):
        for _, (lane, topic, *_) in table(lines, heading):
            topics[lane] = topic

    ext = []
    seen = set()
    for heading, source in (("## 附录 A", "附录 A"), ("### 11.2 ", "§11.2")):
        for line, cells in table(lines, heading):
            if source == "附录 A":
                number, name, argc, mentions, lanes = cells
                mentions = int(mentions)
            else:
                number, name, argc, lanes = cells
                mentions = None
            number = int(number)
            if number in seen:
                raise ValueError(f"L{line} 重复 EXT {number}")
            seen.add(number)
            ext.append(dict(ext=number, name=name.strip("`"), argc=int(argc),
                            mentions=mentions, lanes=[k.strip() for k in lanes.split(",")],
                            section=source, line=line))

    symbols = []
    for line, (lane, addresses, name) in table(lines, "## 附录 B"):
        rva = [value.strip() for value in addresses.split("/")]
        if not all(re.fullmatch(r"0x[0-9a-fA-F]+", value) for value in rva):
            raise ValueError(f"L{line} RVA 格式有误")
        symbols.append(dict(name=name.strip("`"), lane=lane, rva=rva,
                            section="附录 B", line=line))

    def numbered(heading, source):
        return [dict(number=int(m[1]), text=m[2], section=source, line=n)
                for n, s in section(lines, heading)
                if (m := re.fullmatch(r"(\d+)\.\s+(.+)", s))]

    pitfalls = numbered("## 8. ", "§8")
    if not pitfalls or [p["number"] for p in pitfalls] != list(range(1, len(pitfalls) + 1)):
        raise ValueError("§8 坑列表缺失或编号不连续")
    # 后文的实机踩坑、参数槽冲突及尾段提醒单列，保留 §8 原编号。
    notes = numbered("## 17. ", "§17")
    notes.extend(dict(text=s[2:], section="§18.1", line=n)
                 for n, s in section(lines, "### 18.1 ") if s.startswith("- "))
    notes.extend(dict(text=s, section="§18.5", line=n)
                 for n, s in section(lines, "### 18.5 ") if "坑：" in s)

    return dict(source=SOURCE, sha256_lf=hashlib.sha256(text.encode()).hexdigest(),
                topics=topics, ext=ext, symbols=symbols, pitfalls=pitfalls, notes=notes)


def search(index, *, name=None, rva=None, keyword=None, ext=None):
    """名称和关键词为不分大小写的子串，RVA 和 EXT 编号按整数精确匹配。"""
    name = name.casefold() if name else None
    keyword = keyword.casefold() if keyword else None
    for group in GROUPS:
        for row in index[group]:
            if ext is not None and row.get("ext") != ext:
                continue
            if name and name not in row.get("name", "").casefold():
                continue
            if rva is not None and not any(int(a, 16) == rva for a in row.get("rva", [])):
                continue
            hit = {"kind": group, **row}
            if keyword:
                lanes = [row["lane"]] if "lane" in row else row.get("lanes", [])
                topics = {k: index["topics"][k] for k in lanes
                          if keyword in index["topics"].get(k, "").casefold()}
                fields = [row.get("name", ""), row.get("text", ""), *row.get("rva", []), *lanes]
                if "ext" in row:
                    fields.append(f"EXT {row['ext']}")
                if topics:
                    hit["matched_topics"] = topics
                elif not any(keyword in field.casefold() for field in fields):
                    continue
            yield hit


def format_hit(row):
    if "ext" in row:
        body = f"EXT {row['ext']} {row['name']}({row['argc']})  {','.join(row['lanes'])}"
        if row["mentions"] is not None:
            body += f"  提及 {row['mentions']} 次"
    elif "rva" in row:
        body = f"{row['lane']} {row['name']}  RVA {' / '.join(row['rva'])}"
        if len(row["rva"]) > 1:
            body += "  [多址，可能误配，见 §8 第 2 条]"
    else:
        body = row["text"]
        if "number" in row:
            body = f"{row['number']}. {body}"
    for lane, topic in row.get("matched_topics", {}).items():
        body += f"  [{lane} {topic}]"
    return f"{row['section']} L{row['line']}  {body}"


def parse_rva(value):
    if not re.fullmatch(r"(?:0[xX])?[0-9a-fA-F]+", value):
        raise argparse.ArgumentTypeError("请输入十六进制 RVA，例如 0x251e20")
    return int(value, 16)


def main():
    parser = argparse.ArgumentParser(description="离线查询 PCM26 摘要，行号对应 " + SOURCE)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--build", action="store_true", help="从摘要重建同目录 digest_index.json")
    mode.add_argument("--name", help="EXT 名称或符号名的子串，忽略大小写")
    mode.add_argument("--ext", type=int, help="十进制 EXT 编号")
    mode.add_argument("--rva", "--address", type=parse_rva, help="精确 DLL RVA，十六进制，可省略 0x")
    mode.add_argument("--keyword", help="搜索名称、编号、地址、路号、主题、坑和补充提醒")
    parser.add_argument("--json", action="store_true", help="以 JSON 输出查询结果")
    args = parser.parse_args()
    if any(value is not None and not value.strip() for value in (args.name, args.keyword)):
        parser.error("名称或关键词不能为空")
    try:
        if args.build:
            index = build_index()
            INDEX.write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n",
                             encoding="utf-8", newline="\n")
            counts = {key: len(index[key]) for key in GROUPS}
            print(json.dumps(counts) if args.json else " ".join(f"{k}={v}" for k, v in counts.items()))
            return
        index = json.loads(INDEX.read_text(encoding="utf-8"))
        hits = list(search(index, name=args.name, ext=args.ext, rva=args.rva, keyword=args.keyword))
    except (OSError, ValueError) as exc:
        parser.error(f"{exc}（可用 --build 从摘要重建索引）")
    if args.json:
        print(json.dumps(hits, ensure_ascii=False, indent=2))
    else:
        for hit in hits:
            print(format_hit(hit))
        print(f"共 {len(hits)} 条")


if __name__ == "__main__":
    main()
