"""Read-only PCM26 translation checks. Requires only the Python standard library."""

import argparse
from collections import Counter, defaultdict
import csv
from dataclasses import asdict, astuple, dataclass, field, fields
import json
from pathlib import Path
import re
import sys
import unicodedata


REQUIRED = ("idloc", "strid", "source_sha256", "zh")
HASH = re.compile(r"[0-9a-f]{64}")
VARIABLE = re.compile(r"\$[A-Z][A-Z0-9_]*")
# A numbered placeholder can be part of a link label. Other nested braces
# are outside the observed link syntax.
LINK = re.compile(r"#([A-Z][A-Z0-9_]*)\{((?:[^{}]|\{[0-9]+\})*)\}")
PLACEHOLDER = re.compile(
    VARIABLE.pattern
    + r"|(?<!%)%(?:[0-9]+\$)?[-+0-9.]*[dsif](?![A-Za-z])"
    + r"|(?<!\{)\{[0-9]+\}(?!\})"
)
TAG = re.compile(r"<(/?)(style|CheckDatabase|CheckRaces)(?=\s|>)([^<>]*)>")
TAG_START = re.compile(r"</?(?:style|CheckDatabase|CheckRaces)(?![A-Za-z0-9_])")
ESCAPE = re.compile(r'\\[nrt"]')
ID_NOTES = {"blank_strid", "shared_strid"}
CATEGORIES = {
    "same_hash_term": "术语一致性（同摘要异译）",
    "calendar_term": "术语一致性（赛历）",
    "mode_term": "模式名称", "month_term": "月份写法", "legacy_term": "历史用语",
    "month": "月份写法", "career": "模式名称", "calendar": "赛历用语",
    "variable_shape": "疑似变量损坏", "link_shape": "链接结构", "link_index": "链接编号",
    "tag_pair": "标签配对", "escaped_quote": "转义引号", "literal_tab": "制表符写法",
    "format_delta": "基准格式差异", "changed_field": "固定字段变化",
    "added_id": "基准外新增", "missing_id": "基准项缺失",
    "unusual_char": "可疑字符", "invalid_char": "非法字符",
}


class Pairs(list):
    """Keep even repeated JSON object members, distinct from JSON arrays."""


def duplicate_keys(value, path=""):
    if isinstance(value, Pairs):
        seen = set()
        for key, child in value:
            name = f"{path}.{key}" if path else key
            if key in seen:
                yield name
            seen.add(key)
            yield from duplicate_keys(child, name)
    elif isinstance(value, list):
        for i, child in enumerate(value):
            yield from duplicate_keys(child, f"{path}[{i}]")


def reject_constant(token):
    raise ValueError(f"非法 JSON 常量 {token}")


def label(value):
    """Keep diagnostics single-line, including when a key contains a surrogate."""
    return "".join(c if c.isprintable() else ascii(c)[1:-1] for c in value)


@dataclass(frozen=True)
class Issue:
    severity: str
    code: str
    category: str
    catalog: str
    row: int | None
    idloc: int | None
    strid: str
    field: str
    message: str
    suggestion: str
    confidence: str


@dataclass
class Catalog:
    role: str
    count: int = 0
    index: dict[int, tuple[int, dict]] = field(default_factory=dict)
    issues: list[Issue] = field(default_factory=list)
    comparable: bool = False

    def report(self, code, key, message, number=None, row=None, *, review=False,
               suggestion="", confidence=None):
        row = row or {}
        ident = row.get("idloc")
        name = row.get("strid")
        self.issues.append(Issue(
            "REVIEW" if review else "ERROR", code, CATEGORIES.get(code, "结构与字段"),
            self.role, number,
            ident if type(ident) is int else None,
            label(name) if isinstance(name, str) else "", label(key), label(message),
            suggestion or ("按同版资料核对该项" if review else "按输入格式或项目规则修正后复检"),
            confidence or ("中" if review else "高"),
        ))


def check_text(key, text, report):
    if not isinstance(text, str):
        report("wrong_type", key, "应为字符串")
        return
    if not any(not c.isspace() and unicodedata.category(c) != "Cf" for c in text):
        if key == "zh":
            report("blank", key, "译文为空或仅含空白和格式字符")
        else:
            # The build checks equality with CONSTANT, not whether it is nonempty.
            report("blank_strid", key, "标识为空或仅含空白和格式字符", review=True,
                   suggestion="保留现值，按 ID 核对原标识", confidence="低")
    errors, reviews = set(), set()
    for i, char in enumerate(text):
        category = unicodedata.category(char)
        if category == "Cs":
            errors.add(ord(char))
        elif key == "zh" and (char == "\n" or (char == "\r" and text.startswith("\r\n", i))):
            continue
        elif key == "zh" and char in "\t\r":
            reviews.add(ord(char))
        elif category == "Cc":
            errors.add(ord(char))
        elif category == "Cf" or char == "\ufffd":
            reviews.add(ord(char))
    for points, review in ((errors, False), (reviews, True)):
        if points:
            detail = ", ".join(f"U+{point:04X}" for point in sorted(points))
            report("unusual_char" if review else "invalid_char", key, detail, review=review)


def check_project_text(ident, text, report):
    # Apply the specific assertions from test_project.py only to rows present.
    if not isinstance(text, str):
        return
    if 381 <= ident <= 392 and text != f"{ident - 380}月":
        report("month", "zh", f"月份应为 {ident - 380}月")
    if ident == 1575 and text != "经理模式":
        report("career", "zh", "应为经理模式")
    if ident in (1028, 1029) and r"\t" in text:
        report("literal_tab", "zh", r"含字面量 \t")
    if ident == 1029 and "洲际赛历" not in text:
        report("calendar", "zh", "缺少洲际赛历")


def check_terms(ident, text, report):
    # Context matters. "职业生涯" by itself is explicitly allowed by style.json.
    mode = re.search(r"(?:职业)?生涯模式|职业骑手模式", text)
    if mode and ident != 1575:
        report("mode_term", "zh", f"模式名写作“{mode[0]}”", review=True,
               suggestion="核对所指玩法，车队经营用“经理模式”，个人玩法用“职业车手模式”")
    month = re.search(r"(?<![一二三四五六七八九十每隔])(?:十[一二]?|[一二三四五六七八九])月"
                      r"(?!一次|一度|之内|后|前)", text)
    if month and not 381 <= ident <= 392:
        report("month_term", "zh", f"发现汉字月份候选“{month[0]}”", review=True,
               suggestion="若为日历月份，按项目偏好使用阿拉伯数字，如 8月")
    # Historical revisions in docs/VALIDATION.md, limited to cycling/ranking contexts.
    for pattern, preferred in ((r"(?:自行车|参赛|车队)选手", "车手"),
                               (r"锻炼(?:计划|负荷|强度)", "训练"),
                               (r"前\s*(?:\d+|N|\$[A-Z][A-Z0-9_]*)\s*名次", "前…名")):
        match = re.search(pattern, text)
        if match:
            report("legacy_term", "zh", f"“{match[0]}”与历史修订用语有差异", review=True,
                   suggestion=f"按实际语境核对是否应使用“{preferred}”")


def tag_problem(text):
    stack = []
    if TAG_START.search(TAG.sub("", text)):
        return "标签名后缺少分隔符或结束尖括号"
    for match in TAG.finditer(text):
        closing, name, attrs = match.groups()
        if closing:
            if attrs.strip() or not stack or stack.pop() != name:
                return f"闭合标签 {match[0]} 与当前层不符"
        else:
            stack.append(name)
    if stack:
        return f"未闭合的 <{stack[-1]}> 标签"
    return None


def check_markup(text, report):
    # The mixed-case example in this catalog appears in a multiplication formula.
    # Keep both operands even when the separator is an unspaced ASCII x.
    scan = re.sub(r"(\$[A-Z][A-Z_0-9]*)x(?=\$[A-Z])", r"\1×", text)
    odd = re.search(r"＄[A-Z]|[$]\s+[A-Z][A-Z_0-9]+|\$[A-Z][A-Z_0-9]*[a-z]+|\$\$[A-Z]", scan)
    if odd:
        report("variable_shape", "zh", f"变量边界可疑“{odd[0]}”", review=True,
               suggestion="核对美元符号、变量名和邻接字符，不凭词频更名")

    # Allow literal labels, multiple variables and URLs inside links.
    leftover = re.sub(r"\{\{[0-9]+\}\}|\{[0-9]+\}", "", LINK.sub("", text))
    broken = re.search(r"#[A-Z][A-Z_0-9]*(?=\s*\$|$)|[{}｛｝]", leftover)
    links = LINK.findall(text)
    if (broken and ("#" in text or "＃" in text or "$" in text)) or any(
            not body.strip() or body.strip() == "$" for _, body in links):
        report("link_shape", "zh", "井号链接的前缀、花括号或内容不完整", review=True,
               suggestion="核对 #名称{内容} 的边界和链接文字")
    for tag, body in links:
        target = re.fullmatch(r"(CYCLIST|TEAM|RACE)([0-9]*)", tag)
        if not target:
            continue
        for name in re.finditer(r"(?<![$A-Za-z0-9_])(\$?)(CYCLIST|TEAM|RACE)(?:FIRST)?NAME"
                                r"([0-9]*)(?![A-Za-z0-9_])", body):
            if name[2] != target[1]:
                continue
            if not name[1]:
                report("variable_shape", "zh", f"#{tag} 中的 {name[0]} 未带美元符号", review=True,
                       suggestion="确认该名称是显示文字还是变量，再决定是否补 $")
                break
            if name[3] != target[2]:
                report("link_index", "zh", f"#{tag} 内出现 {name[0]}，编号不同", review=True,
                       suggestion="对照同版模板确认链接目标与显示名称的编号")
                break
    problem = tag_problem(text)
    if problem:
        report("tag_pair", "zh", problem, review=True,
               suggestion="检查 style 和 Check 标签的起止位置及嵌套顺序")
    if text.count(r'\"') % 2:
        report("escaped_quote", "zh", "转义双引号数量为奇数", review=True,
               suggestion="检查引号是否跨条目，确认需要成对后再补齐")


# Only compare specific wording alternatives with matching source digests and
# identical surrounding text. Different UI contexts often need different labels.
TERM_PAIRS = (
    ("赛道剖面", "路线剖面", "核对教程标题和路线图标签是否指同一视图，若相同则统一名称"),
    ("特别致谢", "特别鸣谢", "确认是否为同一类致谢标题，再决定是否统一措辞"),
    ("项目经理", "项目主管", "核对职员表中的岗位职责，避免把不同职务合并"),
)


def check_consistency(catalog):
    if not catalog.comparable:
        return
    labels = {}
    variants = defaultdict(dict)
    ordered = sorted(catalog.index.items())
    for ident, (_, row) in ordered:
        text = row.get("zh")
        if isinstance(text, str) and text in ("赛历", "车队赛历"):
            labels.setdefault(text, ident)
    for ident, (number, row) in ordered:
        text = row.get("zh")
        digest = row.get("source_sha256")
        if not isinstance(text, str):
            continue
        calendar = re.search(r"(?:车队|赛事|巡回赛)日历", text)
        if calendar:
            term = "车队赛历" if calendar[0] == "车队日历" else "赛历"
            if term in labels:
                catalog.report("calendar_term", "zh",
                               f"本条“{calendar[0]}”，ID {labels[term]} 的界面标签为“{term}”",
                               number, row, review=True, confidence="中" if term == "车队赛历" else "低",
                               suggestion="确认是否指同一赛事列表，若相同则统一“赛历”，日期控件保留“日历”")
        if not isinstance(digest, str) or not HASH.fullmatch(digest):
            continue
        for first, second, suggestion in TERM_PAIRS:
            if (first in text) == (second in text):
                continue
            word = first if first in text else second
            group = variants[digest, first, text.replace(word, first)]
            if word in group:
                continue
            if group:
                other, peer = next(iter(group.items()))
                catalog.report("same_hash_term", "zh",
                               f"与 ID {peer} 源摘要相同，除“{word}”与“{other}”外文本一致",
                               number, row, review=True, suggestion=suggestion)
            group[word] = ident


def validate_rows(catalog, rows):
    catalog.count = len(rows)
    catalog.comparable = True
    names = {}
    for number, obj in enumerate(rows, 1):
        if not isinstance(obj, Pairs):
            catalog.report("row_type", "", "条目应为对象", number)
            catalog.comparable = False
            continue
        duplicates = list(duplicate_keys(obj))
        if duplicates:
            for key in duplicates:
                catalog.report("duplicate_key", key, "同一对象内的键重复", number)
            # Do not silently use a first/last value or infer missing IDs.
            catalog.comparable = False
            continue
        row = dict(obj)

        def report(code, key, message, **options):
            catalog.report(code, key, message, number, row, **options)

        for key in REQUIRED:
            if key not in row:
                report("missing_field", key, "缺少必填字段")
        for key in row:
            if key == "source":
                report("source_present", key, "项目测试禁止在译文中附带 source")
            elif key not in REQUIRED:
                report("extra_field", key, "需要确认额外字段", review=True)
        for key in ("strid", "zh"):
            if key in row:
                check_text(key, row[key], report)
        if "source_sha256" in row:
            digest = row["source_sha256"]
            if not isinstance(digest, str) or not HASH.fullmatch(digest):
                report("bad_hash", "source_sha256", "应为 64 位小写十六进制")

        ident = row.get("idloc")
        if type(ident) is not int:  # bool is an int subclass in Python.
            if "idloc" in row:
                report("wrong_type", "idloc", "应为整数")
            catalog.comparable = False
            continue
        if ident in catalog.index:
            first = catalog.index[ident][0]
            report("duplicate_id", "idloc", f"与第 {first} 条重复")
            catalog.comparable = False
        else:
            catalog.index[ident] = (number, row)
        name = row.get("strid")
        if isinstance(name, str) and name.strip():
            first_id = names.setdefault(name, ident)
            if first_id != ident:
                report("shared_strid", "strid", f"与 idloc={first_id} 同名", review=True,
                       suggestion="分别按 ID 核对，勿按标识合并", confidence="低")
        check_project_text(ident, row.get("zh"), report)
        if catalog.role == "input" and isinstance(row.get("zh"), str):
            check_terms(ident, row["zh"], report)
            check_markup(row["zh"], report)
    if catalog.role == "input":
        check_consistency(catalog)


def read_catalog(path, role):
    catalog = Catalog(role)
    try:
        data = path.read_bytes().decode("utf-8")
        if data.startswith("\ufeff"):
            # Project readers use utf-8 + json.loads, which rejects a BOM.
            # Strip one in memory only so unrelated errors are still visible.
            catalog.report("utf8_bom", "", "文件头含 UTF-8 BOM，项目读取时会失败",
                           suggestion="核对文件编码，项目需要无 BOM 的 UTF-8")
            data = data[1:]
        rows = json.loads(data, object_pairs_hook=Pairs, parse_constant=reject_constant)
        if type(rows) is not list or not rows:
            catalog.report("root", "", "顶层应为非空数组")
        else:
            validate_rows(catalog, rows)
    except OSError as exc:
        catalog.report("read_error", "", f"读取失败 ({type(exc).__name__})")
    except UnicodeDecodeError as exc:
        catalog.report("encoding", "", f"非法 UTF-8，字节偏移 {exc.start}")
    except json.JSONDecodeError as exc:
        catalog.report("invalid_json", "", f"行 {exc.lineno} 列 {exc.colno}，{exc.msg}")
    except (ValueError, RecursionError) as exc:
        catalog.comparable = False
        catalog.report("invalid_json", "", str(exc))
    return catalog


def format_tokens(text):
    """Count occurrences, not order. Preserve the binding of variables to links."""
    tokens = Counter()
    start = 0
    for link in LINK.finditer(text):
        # Scan outside and inside links separately: #TAG{0} has a numeric
        # label, while #TAG{{0}} has a numbered argument.
        tokens.update(PLACEHOLDER.findall(text, start, link.start()))
        tag, body = link.groups()
        args = PLACEHOLDER.findall(body)
        tokens.update(args)
        binding = " ".join(sorted(args))
        tokens[f"#{tag}{{{binding}}}"] += 1
        start = link.end()
    tokens.update(PLACEHOLDER.findall(text, start))
    tokens.update(" ".join(m[0].split()) for m in TAG.finditer(text))
    tokens.update(ESCAPE.findall(text))
    tokens.update({"LF": text.count("\n"), "TAB": text.count("\t")})
    return tokens


def coverage(catalog):
    """Describe observable shapes. Never count a digest group as a source text."""
    if not catalog.comparable:
        return None
    texts = []
    by_hash = defaultdict(list)
    for _, row in catalog.index.values():
        text = row.get("zh")
        if not isinstance(text, str):
            continue
        texts.append(text)
        digest = row.get("source_sha256")
        if isinstance(digest, str) and HASH.fullmatch(digest):
            by_hash[digest].append(text)
    repeated = [group for group in by_hash.values() if len(group) > 1]
    variants = [group for group in repeated if len(set(group)) > 1]
    format_variants = 0
    for group in variants:
        first = format_tokens(group[0])
        if any(format_tokens(text) != first for text in group[1:]):
            format_variants += 1
    result = dict(text_rows=len(texts), repeated_hash_groups=len(repeated),
                  repeated_hash_rows=sum(map(len, repeated)), variant_groups=len(variants),
                  variant_rows=sum(map(len, variants)), format_variant_groups=format_variants)
    for name, pattern in (("variables", VARIABLE), ("links", LINK), ("tags", TAG), ("escapes", ESCAPE)):
        counts = [len(pattern.findall(text)) for text in texts]
        result[name] = {"rows": sum(bool(count) for count in counts), "occurrences": sum(counts)}
    return result


def token_diff(before, after):
    changes = []
    for token in sorted(before.keys() | after.keys()):
        if before[token] != after[token]:
            changes.append(f"{token} {before[token]}→{after[token]}")
    return "，".join(changes)


def matching_metadata(old, new):
    return (isinstance(old.get("strid"), str) and old["strid"] == new.get("strid")
            and isinstance(old.get("source_sha256"), str) and HASH.fullmatch(old["source_sha256"])
            and old["source_sha256"] == new.get("source_sha256")
            and all(isinstance(row.get("zh"), str) for row in (old, new)))


def compare(current, baseline):
    if not (current.comparable and baseline.comparable):
        return "skipped_invalid_index"
    for ident, (number, old) in baseline.index.items():
        if ident not in current.index:
            baseline.report("missing_id", "idloc", "当前译文缺少此基准项", number, old)
            continue
        pos, new = current.index[ident]
        for key in ("strid", "source_sha256"):
            if key in old and key in new and old[key] != new[key]:
                current.report("changed_field", key, f"与基准第 {number} 条不同", pos, new)
        if matching_metadata(old, new) and old["zh"] != new["zh"]:
            diff = token_diff(format_tokens(old["zh"]), format_tokens(new["zh"]))
            if diff:
                current.report("format_delta", "zh", f"基准第 {number} 条→当前，{diff}",
                               pos, new, review=True, confidence="高",
                               suggestion="核对变量次数、链接绑定、标签及换行变化是否经确认")
    for ident, (number, row) in current.index.items():
        if ident not in baseline.index:
            current.report("added_id", "idloc", "基准中无此项，需核对版本", number, row, review=True)
    return "compared"


def print_csv(issues):
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow("evidence" if f.name == "message" else f.name for f in fields(Issue))
    for issue in issues:
        # Avoid handing spreadsheet programs formulas from untrusted JSON keys.
        writer.writerow(
            "'" + v if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@")) else v
            for v in astuple(issue)
        )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path, help="translation JSON (UTF-8 without BOM)")
    parser.add_argument("--baseline", type=Path, help="same-version reference in the same format")
    parser.add_argument("--omit-id-notes", action="store_true",
                        help="omit blank/shared strid advisories only, retaining all errors")
    parser.add_argument("--format", choices=("text", "json", "csv"), default="text")
    args = parser.parse_args(argv)
    current = read_catalog(args.catalog, "input")
    baseline = read_catalog(args.baseline, "baseline") if args.baseline else None
    comparison = compare(current, baseline) if baseline else "not_requested"
    issues = current.issues + (baseline.issues if baseline else [])
    total = len(issues)
    if args.omit_id_notes:
        issues = [i for i in issues if i.code not in ID_NOTES]
    errors = sum(issue.severity == "ERROR" for issue in issues)
    summary = dict(rows=current.count, baseline_rows=baseline.count if baseline else None,
                   comparison=comparison, errors=errors, reviews=len(issues) - errors)
    if args.omit_id_notes:
        summary["omitted_id_notes"] = total - len(issues)
    if args.format == "json":
        print(json.dumps(dict(summary=summary, coverage=coverage(current),
                              issues=[asdict(i) for i in issues]), ensure_ascii=False))
    elif args.format == "csv":
        print_csv(issues)
    else:
        for i in issues:
            print(f"{i.severity} {i.code} {i.catalog} row={i.row} idloc={i.idloc} "
                  f"{i.strid} {i.field} {i.message}")
        print(" ".join(f"{key}={value}" for key, value in summary.items()))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
