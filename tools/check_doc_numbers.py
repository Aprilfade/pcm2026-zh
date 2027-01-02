"""只读核对 README.md、AGENTS.md 和 docs/**/*.md 中的项目数字。

从仓库根目录运行 python tools/check_doc_numbers.py [--format json]。
退出码 0 表示未发现差异，1 表示有差异或待复核项，2 表示输入不可用。
"""

import argparse
import ast
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
VERSION = r"\d+(?:\.\d+)+(?:-[a-zA-Z0-9]+(?:\.\d+)*)?"
NUMBER = r"(?:\d{1,3}(?:,\d{3})+|\d+)"
PUNCTUATION = str.maketrans("：（），|:", " (),  ", "*`")
TRANSLATION = r"(?<!空)(?<!空白)(?<!缺失)(?:译文|已翻译)"
PRESERVED = re.compile(rf"({NUMBER})条(?:(?:刻意|特意)?保留(?:原文|原样)|必须原样|保持英文)")
RATIO = re.compile(rf"{TRANSLATION}({NUMBER})/({NUMBER})(?:[ (]?(\d+(?:\.\d+)?)%)?")
TRANSLATED = re.compile(
    rf"{TRANSLATION}(?:共|计)?\(?({NUMBER})条|{TRANSLATION}条数({NUMBER})"
    rf"|(?:包含|共计|总计|合计|收录|全表|共有|共|核对了?|已有)({NUMBER})条译文"
    rf"|^[-#]*({NUMBER})条译文(?=$|[.,。；、])"
)
ARCHIVES = ("docs/lanes/", "docs/zh-cn-qa/reviews/")
DATED_REPORT = re.compile(r"-\d{4}-\d{2}-\d{2}\.md$")


def read(path):
    try:
        return path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        raise ValueError(f"无法读取 {path.name}（{type(exc).__name__}）") from exc


def load(path):
    try:
        return json.loads(read(path))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path.name} 第 {exc.lineno} 行 JSON 无效") from exc


def single(pattern, path):
    values = set(re.findall(pattern, read(path), re.M))
    if len(values) != 1:
        raise ValueError(f"{path.name} 中没有唯一的目标值")
    return values.pop()


def facts(root):
    """读取文件里的声明，不导入或执行构建脚本。"""
    rows = load(root / "translations/zh-CN.json")
    if not isinstance(rows, list) or not rows or any(
        not isinstance(r, dict) or type(r.get("idloc")) is not int
        or not isinstance(r.get("zh"), str) or not r["zh"].strip() for r in rows
    ) or len({r["idloc"] for r in rows}) != len(rows):
        raise ValueError("zh-CN.json 需要非空译文和唯一整数 idloc")
    resources = load(root / "resources.json")
    if not isinstance(resources, dict) or not resources:
        raise ValueError("resources.json 应为非空资源映射")
    assistant = load(root / "paimon-assistant/version.json")
    version = assistant.get("version") if isinstance(assistant, dict) else None
    if not isinstance(version, str) or not re.fullmatch("v?" + VERSION, version):
        raise ValueError("paimon-assistant/version.json 缺少有效版本")

    # BUILD_IDS 也收录旧 DLL。以安装器实际使用的备份目录确定当前目标。
    build = single(r"(?i)^\s*\$backup\s*=.*?PCM26-ZH-Backup-(\d+)", root / "Install.ps1")
    builder = root / "tools/build.py"
    tree = ast.parse(read(builder))
    ids = [ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
           and any(isinstance(t, ast.Name) and t.id == "BUILD_IDS" for t in n.targets)]
    if len(ids) != 1 or not isinstance(ids[0], dict) or build not in ids[0].values():
        raise ValueError("安装器的构建号和 tools/build.py 的 BUILD_IDS 不一致")
    patch = single(rf"""manifest\.update\(\s*version\s*=\s*['"]({VERSION})['"]""", builder)
    tools = sum(p.is_file() for p in (root / "tools").glob("*.py"))
    result = {
        "译文": (str(len(rows)), "translations/zh-CN.json"),
        "资源": (str(len(resources)), "resources.json"),
        "助手": ("v" + version.removeprefix("v"), "paimon-assistant/version.json"),
        "汉化": ("v" + patch, "tools/build.py manifest.update"),
        "构建号": (build, "Install.ps1 备份目录 + tools/build.py BUILD_IDS"),
        "工具脚本": (str(tools), "tools/*.py 顶层，含检查器"),
    }
    for key, folder in [("谈判 Mod", "nego"), ("挑战 Mod", "challenge")]:
        path = f"{folder}-mod/build_{folder}_mod.py"
        value = single(rf"""^VERSION\s*=\s*['"]({VERSION})['"]""", root / path)
        result[key] = ("v" + value, path)

    manifest = root / "build/payload/manifest.json"
    if manifest.is_file():
        data = load(manifest)
        if isinstance(data, dict) and (data.get("game_build"), data.get("version")) == (build, patch):
            kept = data.get("preserved_rows")
            if (type(kept) is not int or kept < 0 or data.get("translated_rows") != len(rows)
                    or data.get("catalog_rows") != len(rows) + kept):
                raise ValueError("同版 manifest.json 计数与译文或清单合计不符")
            result["保留"] = (str(kept), "build/payload/manifest.json")
    return result


def compact(line):
    # 数字之间的分隔符必须保留，避免把版本和日期、分母和百分比拼成一个数。
    line = line.translate(PUNCTUATION)
    return re.sub(r"(?<!\d)\s+|\s+(?!\d)", "", line)


def documents(root, history):
    docs = sorted((root / "docs").rglob("*.md"))
    if not docs:
        raise ValueError("docs/ 下没有 Markdown 文档")
    for path in [root / "README.md", root / "AGENTS.md", *docs]:
        name = path.relative_to(root).as_posix()
        archived = name.startswith(ARCHIVES) or bool(DATED_REPORT.search(name))
        if history or not archived:
            yield name, lines_to_check(name, read(path), archived, history)


def lines_to_check(name, text, archived, history):
    past = archived
    first_heading = True
    for number, raw in enumerate(text.splitlines(), 1):
        if name == "docs/VALIDATION.md" and raw.startswith("# "):
            past = not first_heading  # 第一节之后是以前各版的验证记录
            first_heading = False
        if name == "README.md" and raw.startswith("## "):
            past = bool(re.search(r"v\d+\.\d+.*更新|最新更新（\d{4}-", raw))
        if not re.search(r"\d", raw):
            continue
        historical = past or bool(re.search(r"^\d{4}-\d{2}-\d{2}\s+.*验证|\.md`?\s*记载", raw))
        if history or not historical:
            yield number, compact(raw), historical


def claims(line):
    """只取带有明确单位、字段名或包名的数值。"""
    ratio = RATIO.search(line)
    if ratio:
        yield "译文", ratio[1]
        yield "总数", ratio[2]
        if ratio[3]:
            yield "覆盖率", ratio[3] + "%"
    elif "译文" in line or "已翻译" in line:
        for match in TRANSLATED.finditer(line):
            yield "译文", match[match.lastindex]
    for match in PRESERVED.finditer(line):
        yield "保留", match[1]
    for value in re.findall(rf"({NUMBER})(?:项|个)(?:受管)?资源", line):
        yield "资源", value
    if "工具脚本数量" in line:
        for value in re.findall(rf"工具脚本数量({NUMBER})", line):
            yield "工具脚本", value
    elif "tools/" in line and "paimon-assistant/tools/" not in line:
        for value in re.findall(rf"({NUMBER})(?:个|份)(?:\.py|(?:Python|工具)?脚本)", line, re.I):
            yield "工具脚本", value
    for match in re.finditer(r"(?:Build(?:ID)?(?:必须是)?|构建号|PCM26-ZH-Backup-)(\d{6,10})(?!\d)", line, re.I):
        if not line[:match.start()].removesuffix("Steam").endswith(("与", "从", "旧", "对比")):
            yield "构建号", match[1]
    for value in re.findall(rf"(?<!模式)助手(?:发布包|版本)?v?({VERSION})(?![\d.~～])", line):
        yield "助手", "v" + value
    for value in re.findall(rf"(?:汉化(?:版本)?|PCM26-ZH-|-Version|gittag|gitpushorigin)v({VERSION})", line):
        yield "汉化", "v" + value
    for key, title in [("谈判 Mod", "谈判"), ("挑战 Mod", "赛季挑战")]:
        for value in re.findall(rf"{title}(?:VM)?Mod\(?v({VERSION})", line, re.I):
            yield key, "v" + value


def add_totals(actual, readme):
    """缺同版清单时，仅用 README 的保留项声明做跨文档和算术核对。"""
    if "保留" not in actual:
        for number, line, historical in readme:
            if not historical and (kept := PRESERVED.search(line)):
                actual["保留"] = (kept[1].replace(",", ""), f"README.md:{number} 声明，未经同版清单验证")
                break
    if "保留" in actual:
        total = int(actual["译文"][0]) + int(actual["保留"][0])
        actual["总数"] = (str(total), "译文 + 保留")


def check(root, history=False):
    actual = facts(root)
    inferred = "保留" not in actual
    counts = Counter()
    differences = []
    scanned = 0
    for name, lines in documents(root, history):
        scanned += 1
        if name == "README.md":
            lines = list(lines)
            add_totals(actual, lines)
        for number, line, historical in lines:
            for key, stated in claims(line):
                stated = stated.replace(",", "")
                if key == "覆盖率" and "总数" in actual:
                    percentage = Decimal(actual["译文"][0]) * 100 / int(actual["总数"][0])
                    rounded = percentage.quantize(Decimal(stated[:-1]), rounding=ROUND_HALF_UP)
                    expected, source = f"{rounded}%", "译文 / 总数，按文档精度四舍五入"
                elif key in actual:
                    expected, source = actual[key]
                else:
                    raise ValueError(f"{name}:{number} 缺少同版清单或 README 保留项声明")
                counts[key] += 1
                if stated == expected:
                    continue
                kind = "偏差"
                if historical:
                    kind = "历史"
                elif inferred and key in ("总数", "保留", "覆盖率"):
                    kind = "推算"
                elif key == "汉化" and name == "docs/RELEASING.md":
                    kind = "示例"
                elif (key == "助手" and "发布包" in line) or (key == "工具脚本" and "约" in line):
                    kind = "复核"
                differences.append(dict(file=name, line=number, kind=kind, metric=key,
                                        stated=stated, expected=expected, source=source))
    return dict(documents=scanned, checks=dict(counts), references=actual, differences=differences)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--include-history", action="store_true", help="另将归档和旧版记录与现值对照")
    args = parser.parse_args()
    try:
        report = check(ROOT, args.include_history)
    except (ValueError, SyntaxError, OSError) as exc:
        print(f"检查失败：{exc}", file=sys.stderr)
        return 2
    items = report["differences"]
    if args.format == "json":
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"扫描 {report['documents']} 份文档，核对 {sum(report['checks'].values())} 处，差异 {len(items)} 处")
        if not args.include_history:
            print("默认略过归档与旧版记录，可用 --include-history 一并核对。")
        for key, (value, source) in report["references"].items():
            print(f"  {key} {value}（{source}）")
        for item in items:
            print("{file}:{line} [{kind}] {metric}  文档 {stated} → 对照 {expected}（{source}）".format(**item))
    return int(bool(items))


if __name__ == "__main__":
    sys.exit(main())
