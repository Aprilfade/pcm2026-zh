"""Source-based format checks use only small synthetic catalogs."""

from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools import check_translation_format as fmt


class FormatTests(unittest.TestCase):
    def test_actual_loc_syntax(self):
        source = r'<style color=Yellow_Light>#TEAM1{$TEAMNAME1}\n\t\"$VALUE%\"</style>'
        zh = r'<style color=Yellow_Light>#TEAM1{车队 $TEAMNAME1}\n\t\"$VALUE%\"</style>'
        self.assertEqual(fmt.compare(source, zh), ("ok", ""))
        self.assertEqual([kind for kind, _ in fmt.tokens(source)], [
            "tag", "link", "variable", "end", "escape", "escape", "escape",
            "variable", "escape", "tag",
        ])

    def test_percentages_and_escaped_literals(self):
        self.assertEqual(list(fmt.tokens("10% to 80% done, $100, 50%！")), [])
        self.assertEqual(list(fmt.tokens("%%s {{0}}")), [
            ("escape", "%%"), ("escape", "{{"), ("escape", "}}"),
        ])
        self.assertEqual(fmt.compare("%%s {{0}}", "%s {0}")[0], "count")

    def test_printf_and_brace_formats(self):
        values = ["%s", "%d", "%1$s", "%02d", "%.2f", "%*.*f", "%llu", "{0}", "{1:N2}"]
        self.assertEqual([v for _, v in fmt.tokens(" ".join(values))], values)
        for old, new in [("%d", "%s"), ("{0}", "{1}"), ("%04d", "%4d"),
                         ("{0:N2}", "{0:N1}"), ("%2$s", "%1$s")]:
            with self.subTest(old=old):
                self.assertEqual(fmt.compare(old, new)[0], "count")

    def test_duplicates_missing_and_new_tokens(self):
        self.assertEqual(fmt.compare("%d%d%d", "%d"), ("count", "数量或类型不同，缺少 %d×2"))
        self.assertIn("多出 {0}×1", fmt.compare("plain", "译文{0}")[1])
        self.assertEqual(fmt.compare("$A $B", "$A $A")[0], "count")

    def test_rename_locates_the_first_changed_token_without_echoing_values(self):
        kind, reason = fmt.compare("$A $B %d", "$A $C %d")
        self.assertEqual(kind, "count")
        self.assertIn("首处差异在第2项", reason)
        self.assertNotIn("$", reason)
        self.assertNotIn("12345", fmt.compare("%12345d", "%d")[1])

    def test_cross_kind_order_including_repetitions(self):
        for source, zh in [("%s %d", "%d %s"), ("{1}{0}", "{0}{1}"),
                           (r"\n$A", r"$A\n"), (r"\n\t", r"\t\n"), ("$A $B", "$B $A")]:
            with self.subTest(source=source):
                self.assertEqual(fmt.compare(source, zh)[0], "order")
        self.assertIn("第2项（%s）移至译文第3项", fmt.compare("%s%s%d", "%s%d%s")[1])

    def test_decoded_controls_are_distinct_from_literal_escapes(self):
        self.assertIn(r"缺少 \n×1，多出 LF×1", fmt.compare(r"\n", "\n")[1])
        self.assertEqual(fmt.compare("\r\n", "\n")[0], "count")
        self.assertEqual(fmt.compare("\t", r"\t")[0], "count")
        self.assertEqual(list(fmt.tokens(r"\\n")), [("escape", r"\\")])
        self.assertEqual(fmt.compare(r"\\n", r"\n")[0], "count")
        for escape in [r'\"', r"\r", r"\x20", r"\u0020", r"\0", r"\\"]:
            with self.subTest(escape=escape):
                self.assertEqual(fmt.compare(escape, "")[0], "count")

    def test_link_label_binding_and_markup(self):
        self.assertEqual(fmt.compare("#TEAM{0}", "#TEAM{队名}")[0], "ok")
        self.assertEqual(fmt.compare("#TEAM{{0}}", "#TEAM{队名}")[0], "count")
        self.assertEqual(fmt.compare("#TEAM{$NAME}", "#TEAM{队名}$NAME")[0], "order")
        self.assertEqual(fmt.compare("#TEAM{$NAME}", "#TEAM{$NAME")[0], "count")
        self.assertEqual(fmt.compare("#TEAM1{$NAME}", "#TEAM2{$NAME}")[0], "count")
        self.assertEqual(fmt.compare("<style type=b>x</style>", "<style type=i>字</style>")[0],
                         "count")


class CommandTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory(dir=fmt.ROOT)))
        self.zh = root / "译文.json"
        self.source = root / "原文.json"

    def run_check(self, translations, catalog):
        for path, rows in [(self.zh, translations), (self.source, catalog)]:
            if rows is not None:
                data = rows if isinstance(rows, bytes) else json.dumps(rows).encode()
                path.write_bytes(data)
        before = {p: p.read_bytes() for p in (self.zh, self.source) if p.exists()}
        output = StringIO()
        with redirect_stdout(output), redirect_stderr(output):
            code = fmt.main([str(self.zh), "--source", str(self.source)])
        for path, content in before.items():
            self.assertEqual(path.read_bytes(), content)
        return code, output.getvalue()

    @staticmethod
    def pair(ident, source, zh):
        common = dict(idloc=ident, strid="SYNTHETIC_LABEL")
        return (dict(common, zh=zh, source_sha256=sha256(source.encode()).hexdigest()),
                dict(common, source=source, zh="ignore cached translation"))

    def test_joins_on_id_and_ignores_preserved_sources(self):
        a, first = self.pair(1, "Hi %s", "你好 %s")
        b, second = self.pair(2, "{0}", "第{0}名")
        _, unused = self.pair(3, "%d", "%d")
        code, report = self.run_check([a, b], [second, unused, first])
        self.assertEqual(code, 0)
        self.assertIn("rows=2 checked=2 ok=2 count=0 order=0 issues=0 invalid=0", report)

    def test_lists_all_differences_without_text_or_identifiers(self):
        a, first = self.pair(7, "$ORIGINAL_NAME $B", "example_text $B $ORIGINAL_NAME")
        b, second = self.pair(13, r'\"', "example_text $OTHER_NAME")
        code, report = self.run_check([a, b], [first, second])
        self.assertEqual(code, 1)
        self.assertIn("idloc=7 顺序不同", report)
        self.assertIn(r'idloc=13 数量或类型不同，缺少 \"×1', report)
        self.assertIn("count=1 order=1 issues=2 invalid=0", report)
        for text in ["example_text", "ORIGINAL_NAME", "OTHER_NAME", "SYNTHETIC_LABEL",
                     a["source_sha256"], str(self.zh)]:
            self.assertNotIn(text, report)

    def test_invalid_reference_does_not_mask_other_differences(self):
        a, first = self.pair(1, "original", "译文")
        b, second = self.pair(2, "{1}", "{0}")
        for bad in [dict(first, strid="wrong"), dict(first, source="changed"),
                    dict(first, source=None), dict(first, idloc=99)]:
            with self.subTest(bad=bad):
                code, report = self.run_check([a, b], [bad, second])
                self.assertEqual(code, 2)
                self.assertIn("idloc=1 ", report)
                self.assertIn("idloc=2 数量", report)
                self.assertIn("issues=1 invalid=1", report)

    def test_missing_source_and_malformed_files_fail_closed(self):
        a, first = self.pair(4, "x", "x")
        for rows, catalog in [([a], None), ([a, a], [first]), ([a], [first, first]),
                              (b'[{"idloc":1,"idloc":2}]', [first]), (b'[bad', [first]),
                              (b'\xff', [first]), ([dict(a, idloc=True)], [first]),
                              ([], [first]), ([dict(a, zh=None)], [first]), ([a], {})]:
            with self.subTest(rows=rows):
                code, report = self.run_check(rows, catalog)
                self.assertEqual(code, 2)
                self.assertNotIn(str(self.source), report)


if __name__ == "__main__":
    unittest.main()
