"""Offline fixtures for the read-only document checker."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from tools import check_doc_numbers as checker


class DocNumbersTests(unittest.TestCase):
    def put(self, name, data):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if not isinstance(data, str):
            data = json.dumps(data)
        path.write_text(data, encoding="utf-8")

    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory(dir=checker.ROOT)))
        self.put("translations/zh-CN.json", [{"idloc": 2, "zh": "甲"}, {"idloc": 8, "zh": "乙"}])
        self.put("resources.json", {"one": "abc"})
        self.put("paimon-assistant/version.json", {"version": "3.10"})
        self.put("Install.ps1", "$backup=Join-Path $game 'PCM26-ZH-Backup-12345678'")
        self.put("tools/build.py", "BUILD_IDS = {'old':'99999999','new':'12345678'}\n"
                 "manifest.update(version='1.0.0-preview',game_build=game_build)\n"
                 "raise RuntimeError('never import this file')")
        self.put("tools/more/sub.py", "")
        for mod in ("nego", "challenge"):
            self.put(f"{mod}-mod/build_{mod}_mod.py", 'VERSION = "1.2.3"')
        self.put("README.md", "| 派蒙助手发布包 | **v3.10**（2026-12-07） |\n"
                 "| 译文 | 2 / 3（66.7%），1 条刻意保留原样 |\n"
                 "汉化版本 **v1.0.0-preview**\n## 派蒙助手 v1.1 更新（2025-01-01）\n"
                 "## 特性\nSteam Build **12345678**")
        self.put("AGENTS.md", "`tools/` 约 1 个 .py，1 项受管资源\n")
        self.put("docs/nested/notes.md", "完整包包含 2 条译文，备份 PCM26-ZH-Backup-12345678")
        self.manifest = dict(game_build="12345678", version="1.0.0-preview",
                             translated_rows=2, catalog_rows=3, preserved_rows=1)

    def snapshot(self):
        return {p: (p.stat().st_mtime_ns, p.read_bytes()) for p in self.root.rglob("*") if p.is_file()}

    def test_matching_files_are_unchanged(self):
        before = self.snapshot()
        report = checker.check(self.root)
        self.assertEqual(report["differences"], [])
        self.assertEqual(report["documents"], 3)
        self.assertEqual(report["checks"]["覆盖率"], 1)
        self.assertEqual(report["checks"]["构建号"], 2)
        self.assertEqual(report["checks"]["助手"], 1)
        self.assertEqual(self.snapshot(), before)

    def test_nested_docs_and_multiple_claims_on_one_line(self):
        self.put("docs/nested/notes.md", "无关 2026\n完整包包含 1,234 条译文，2 项资源\n"
                 "构建号：99999999，派蒙助手版本 v3.1\n"
                 "`tools/` 共 10 个 Python 脚本\n")
        rows = checker.check(self.root)["differences"]
        self.assertEqual({(r["line"], r["metric"], r["stated"], r["expected"]) for r in rows}, {
            (2, "译文", "1234", "2"), (2, "资源", "2", "1"),
            (3, "构建号", "99999999", "12345678"), (3, "助手", "v3.1", "v3.10"),
            (4, "工具脚本", "10", "1"),
        })
        self.assertTrue(all(r["file"] == "docs/nested/notes.md" for r in rows))

    def test_old_manifest_cannot_override_arithmetic(self):
        self.put("build/payload/manifest.json", dict(self.manifest, game_build="99999999", preserved_rows=9))
        self.put("AGENTS.md", "译文：2 / 4 (50%)，1 条刻意保留原文")
        rows = checker.check(self.root)["differences"]
        self.assertEqual([(r["kind"], r["expected"]) for r in rows], [("推算", "3"), ("推算", "67%")])

    def test_samples_and_empty_counts_are_not_translation_totals(self):
        self.put("docs/zh-cn-qa/reviews/sample.md",
                 "空白译文 0/5,435，空译文 0 条。\n其中 40 组、92 条译文不完全相同。\n"
                 "## 26 条译文的批量复核\n译文条数：5,435\n本次核对了 5,436 条译文。\n")
        rows = checker.check(self.root, history=True)["differences"]
        self.assertEqual([(r["line"], r["stated"]) for r in rows if r["metric"] == "译文"],
                         [(4, "5435"), (5, "5436")])

    def test_separate_preserved_statement_after_ratio(self):
        self.put("README.md", "译文：2/3（66.7%）\n1 条保持英文")
        self.put("AGENTS.md", "工具脚本数量：2")
        rows = checker.check(self.root)["differences"]
        self.assertEqual([(r["metric"], r["expected"]) for r in rows], [("工具脚本", "1")])

    def test_unrecognized_installer_target_is_an_input_error(self):
        self.put("Install.ps1", "$backup = Join-Path $game 'PCM26-ZH-Backup-87654321'")
        with self.assertRaisesRegex(ValueError, "BUILD_IDS"):
            checker.check(self.root)

    def test_current_manifest_takes_precedence(self):
        self.put("build/payload/manifest.json", self.manifest)
        self.put("README.md", "译文：2 / 4（50.00%），2 条保留原文")
        rows = checker.check(self.root)["differences"]
        self.assertEqual({r["expected"] for r in rows}, {"3", "66.67%", "1"})
        self.assertTrue(all(r["kind"] == "偏差" for r in rows))
        self.put("build/payload/manifest.json", dict(self.manifest, catalog_rows=9))
        with self.assertRaisesRegex(ValueError, "manifest"):
            checker.check(self.root)

    def test_history_examples_and_comparisons(self):
        self.put("docs/VALIDATION.md", "# 当前\n与 Build 99999999 相同\n# v0.7 旧版\nBuild 99999999")
        self.put("docs/lanes/old.md", "Build 99999999")
        self.put("docs/RELEASING.md", "输出 `PCM26-ZH-v0.9.0-preview.zip`")
        rows = checker.check(self.root)["differences"]
        self.assertEqual([(r["kind"], r["stated"]) for r in rows], [("示例", "v0.9.0-preview")])
        rows = checker.check(self.root, history=True)["differences"]
        self.assertEqual(sum(r["kind"] == "历史" for r in rows), 3)

    def test_cli_status_and_json(self):
        with patch.object(checker, "ROOT", self.root), patch("sys.argv", ["check", "--format", "json"]):
            with redirect_stdout(io.StringIO()):
                self.assertEqual(checker.main(), 0)
            self.put("AGENTS.md", "助手：v2.0")
            with redirect_stdout(io.StringIO()) as out:
                self.assertEqual(checker.main(), 1)
            self.assertEqual(json.loads(out.getvalue())["differences"][0]["expected"], "v3.10")
            self.put("translations/zh-CN.json", [{"idloc": 2, "zh": "甲"}] * 2)
            with redirect_stderr(io.StringIO()) as err:
                self.assertEqual(checker.main(), 2)
            self.assertIn("idloc", err.getvalue())


if __name__ == "__main__":
    unittest.main()
