"""Offline checks on synthetic data and the read-only translation catalog."""

from codecs import BOM_UTF8
from contextlib import redirect_stdout
import csv
from hashlib import sha256
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "check_zh_cn.py"
REAL = Path("translations") / "zh-CN.json"
spec = importlib.util.spec_from_file_location("check_zh_cn", SCRIPT)
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


def row(ident=1, **fields):
    return {"idloc": ident, "strid": f"KEY_{ident}", "source_sha256": "a0" * 32,
            "zh": "测试", **fields}


def invoke(current, baseline=None, fmt="json", *, omit_id_notes=False,
           paths=("test.json", "base.json")):
    """Run the real CLI parser and reader against an explicit in-memory file map."""
    files = {Path(paths[0]): current}
    args = [paths[0], "--format", fmt]
    if omit_id_notes:
        args.append("--omit-id-notes")
    if baseline is not None:
        files[Path(paths[1])] = baseline
        args.extend(["--baseline", paths[1]])

    def read(path):
        value = files[path]
        if isinstance(value, OSError):
            raise value
        if isinstance(value, bytes):
            return value
        return json.dumps(value).encode("utf-8")

    output = io.StringIO()
    with patch.object(Path, "read_bytes", autospec=True, side_effect=read) as reader:
        with redirect_stdout(output):
            status = checker.main(args)
        if [call.args[0] for call in reader.call_args_list] != list(files):
            raise AssertionError("Unexpected paths or number of reads")
    return status, output.getvalue()


class CatalogTests(unittest.TestCase):
    def run_check(self, current, baseline=None, *, errors=0, reviews=0):
        status, output = invoke(current, baseline)
        report = json.loads(output)
        self.assertEqual(status, int(errors > 0), output)
        self.assertEqual(report["summary"]["errors"], errors, output)
        self.assertEqual(report["summary"]["reviews"], reviews, output)
        self.assertEqual(len(report["issues"]), errors + reviews)
        return report

    def test_foreign_text_codes_placeholders_and_newlines_are_allowed(self):
        rows = [row(i, zh=text) for i, text in enumerate(
            ["UCI", "A", "1.Pro", "km/h", "%s %d", "Équipe", "A\nB\r\nC", "车手🚲"], 1)]
        result = self.run_check(rows)
        self.assertEqual(result["summary"]["rows"], len(rows))
        self.assertEqual(result["summary"]["comparison"], "not_requested")

    def test_unreadable_invalid_utf8_and_malformed_json(self):
        for value, code in [(FileNotFoundError(), "read_error"), (b"\xff", "encoding"),
                            (b"[", "invalid_json"), (b"[NaN]", "invalid_json"),
                            (b"[Infinity]", "invalid_json"), (b"\xff\xfe[\x00]\x00", "encoding")]:
            with self.subTest(value=value):
                issues = self.run_check(value, errors=1)["issues"]
                self.assertEqual(issues[0]["code"], code)

    def test_utf8_bom_is_a_build_error_but_does_not_hide_body_diagnostics(self):
        body = json.dumps([row(zh="车队")], ensure_ascii=False).encode("utf-8")
        for role, args in (("input", (BOM_UTF8 + body, [row()])),
                           ("baseline", ([row()], BOM_UTF8 + body))):
            with self.subTest(role=role):
                data = self.run_check(*args, errors=1)
                self.assertEqual(data["summary"]["comparison"], "compared")
                issue, = data["issues"]
                self.assertEqual((issue["catalog"], issue["code"], issue["row"]),
                                 (role, "utf8_bom", None))
        duplicate = json.dumps([row(), row()]).encode("utf-8")
        for raw, code in ((b"[]", "root"), (BOM_UTF8 + body, "invalid_json"),
                          (duplicate, "duplicate_id")):
            with self.subTest(code=code):
                data = self.run_check(BOM_UTF8 + raw, [row(3)], errors=2)
                self.assertEqual([i["code"] for i in data["issues"]], ["utf8_bom", code])
                self.assertEqual(data["summary"]["comparison"], "skipped_invalid_index")

    def test_chinese_paths_spaces_and_punctuation_reach_the_reader_intact(self):
        paths = (r"中文 目录\待检 [甲].json", r"中文 目录\基准 (乙).json")
        status, output = invoke([row(strid="条目甲")], [row(strid="条目乙")], paths=paths)
        self.assertEqual(status, 1)
        issue, = json.loads(output)["issues"]
        self.assertEqual((issue["code"], issue["strid"]), ("changed_field", "条目甲"))

    def test_structure_and_missing_fields(self):
        for value in ([], {}, "text", 42):
            with self.subTest(value=value):
                self.assertEqual(self.run_check(value, errors=1)["issues"][0]["code"], "root")
        bad = self.run_check([None, 3, [], {}], errors=7)["issues"]
        self.assertEqual([x["code"] for x in bad[:3]], ["row_type"] * 3)
        self.assertEqual({x["field"] for x in bad[3:]}, {"idloc", "strid", "source_sha256", "zh"})

    def test_duplicate_json_keys_including_escapes_and_nested_objects(self):
        for data, key in [(br'[{"idloc":2,"idloc":3}]', "idloc"),
                          (br'[{"zh":"a","\u007ah":"b"}]', "zh"),
                          (br'[{"extra":[{"q":1,"q":1}]}]', "extra[0].q")]:
            with self.subTest(key=key):
                issue = self.run_check(data, errors=1)["issues"][0]
                self.assertEqual((issue["code"], issue["field"], issue["row"]),
                                 ("duplicate_key", key, 1))

    def test_idloc_rejects_bool_and_non_integers_without_crashing(self):
        for value in (True, False, None, 1.0, "1", [], {}):
            with self.subTest(value=value):
                issue = self.run_check([row(1), row(value)], errors=1)["issues"][0]
                self.assertEqual((issue["code"], issue["field"]), ("wrong_type", "idloc"))

    def test_duplicate_id_and_shared_strid_have_different_severities(self):
        issues = self.run_check([row(), row(1, strid="OTHER"), row(8, strid="KEY_1")],
                                errors=1, reviews=1)["issues"]
        self.assertEqual([(i["code"], i["severity"], i["row"]) for i in issues],
                         [("duplicate_id", "ERROR", 2), ("shared_strid", "REVIEW", 3)])

    def test_hash_is_exact_lowercase_hex(self):
        for value in (None, 7, False, {}, [], "A" * 64, "a" * 63, "a" * 65, "g" * 64,
                      "a" * 64 + "\n", "１" * 64):
            with self.subTest(value=value):
                issues = self.run_check([row(source_sha256=value)], errors=1)["issues"]
                self.assertEqual(issues[0]["code"], "bad_hash")

    def test_text_types_and_blank_values(self):
        for key in ("strid", "zh"):
            for value in (False, None, [], {}, 1):
                with self.subTest(key=key, value=value):
                    issue = self.run_check([row(**{key: value})], errors=1)["issues"][0]
                    self.assertEqual((issue["field"], issue["code"]), (key, "wrong_type"))
        for value in ("", " \u3000 ", "\n\r\n"):
            issue = self.run_check([row(zh=value)], errors=1)["issues"][0]
            self.assertEqual(issue["code"], "blank")
        self.run_check([row(zh="\u200b")], errors=1, reviews=1)

    def test_blank_strid_is_reviewable_but_still_immutable(self):
        items = [row(1, strid=""), row(2, strid=""), row(3, strid="  ")]
        issues = self.run_check(items, reviews=3)["issues"]
        self.assertEqual([i["code"] for i in issues], ["blank_strid"] * 3)
        changes = self.run_check([row()], items[:1], errors=1, reviews=1)["issues"]
        self.assertEqual((changes[0]["code"], changes[0]["field"]), ("changed_field", "strid"))

    def test_prohibited_source_and_unknown_metadata(self):
        issues = self.run_check([row(source=None, tag="x")], errors=1, reviews=1)["issues"]
        self.assertEqual([(i["severity"], i["code"]) for i in issues],
                         [("ERROR", "source_present"), ("REVIEW", "extra_field")])

    def test_controls_surrogates_and_formatting(self):
        for char in ("\0", "\x01", "\x1b", "\x7f", "\x85", "\ud800", "\udfff"):
            with self.subTest(point=ord(char)):
                issue = self.run_check([row(zh="A" + char)], errors=1)["issues"][0]
                self.assertEqual(issue["code"], "invalid_char")
                self.assertIn(f"U+{ord(char):04X}", issue["message"])
        self.run_check([row(strid="K\n2")], errors=1)
        for char in ("\t", "\r", "\ufeff", "\u200b", "\u202e", "\ufffd"):
            with self.subTest(point=ord(char)):
                issue = self.run_check([row(zh="A" + char)], reviews=1)["issues"][0]
                self.assertEqual(issue["code"], "unusual_char")

    def test_known_project_rules_only_on_present_rows(self):
        months = [row(i, zh=f"{i - 380}月") for i in range(381, 393)]
        self.run_check(months + [row(1575, zh="经理模式"), row(1029, zh="洲际赛历")])
        broken = [row(381, zh="一月"), row(392), row(1575), row(1028, zh=r"a\tb"), row(1029)]
        issues = self.run_check(broken, errors=5)["issues"]
        self.assertEqual([i["code"] for i in issues],
                         ["month", "month", "career", "literal_tab", "calendar"])
        self.run_check([row(1028, zh="a\tb")], reviews=1)
        self.run_check([row(11, zh=r"A\n\t- B")])

    def test_order_and_zh_are_mutable(self):
        result = self.run_check([row(7, zh="更改"), row()], [row(), row(7)])
        self.assertEqual(result["summary"]["comparison"], "compared")

    def test_baseline_differences_are_located_on_correct_side(self):
        current = [row(9), row(2, strid="changed", source_sha256="b" * 64)]
        base = [row(2), row(3)]
        issues = self.run_check(current, base, errors=3, reviews=1)["issues"]
        self.assertEqual({(i["code"], i["catalog"], i["row"], i["idloc"], i["field"])
                          for i in issues}, {
            ("changed_field", "input", 2, 2, "strid"),
            ("changed_field", "input", 2, 2, "source_sha256"),
            ("missing_id", "baseline", 2, 3, "idloc"),
            ("added_id", "input", 1, 9, "idloc"),
        })

    def test_id_renumbering_is_loss_and_addition_not_an_inferred_match(self):
        changed = [row(8, strid="KEY_1")]
        issues = self.run_check(changed, [row()], errors=1, reviews=1)["issues"]
        self.assertEqual({i["code"] for i in issues}, {"missing_id", "added_id"})
        self.run_check([row(), row(2)], [row()], reviews=1)

    def test_ambiguous_input_or_baseline_cannot_produce_invented_differences(self):
        for bad in ([row(), row()], [row(None)], b"{", br'[{"idloc":1,"idloc":2}]'):
            for target, base in ((bad, [row(2)]), ([row(2)], bad)):
                with self.subTest(target=target):
                    report = self.run_check(target, base, errors=1)
                    self.assertEqual(report["summary"]["comparison"], "skipped_invalid_index")
                    self.assertEqual(report["issues"][0]["catalog"],
                                     "input" if target is bad else "baseline")

    def test_no_baseline_cannot_authenticate_metadata_or_infer_omissions(self):
        edited = [row(70001, strid="改名", source_sha256="d" * 64, zh="标题")]
        data = self.run_check(edited)
        self.assertEqual(data["summary"]["comparison"], "not_requested")
        self.assertIsNone(data["summary"]["baseline_rows"])
        self.assertEqual(data["coverage"]["variables"]["occurrences"], 0)
        base = [row(70001, zh="标题 $NAME"), row(7)]
        data = self.run_check(edited, base, errors=3)
        self.assertEqual([(i["code"], i["field"]) for i in data["issues"]],
                         [("changed_field", "strid"), ("changed_field", "source_sha256"),
                          ("missing_id", "idloc")])
        failure = self.run_check(edited, FileNotFoundError(), errors=1)
        self.assertEqual(failure["summary"]["comparison"], "skipped_invalid_index")

    def test_omit_notes_cannot_mask_metadata_changes_or_duplicate_ids(self):
        for current, expected in (([row(strid="")], "changed_field"),
                                  ([row(strid=""), row(strid="")], "duplicate_id")):
            status, output = invoke(current, [row()], omit_id_notes=True)
            self.assertEqual(status, 1)
            data = json.loads(output)
            self.assertEqual(data["summary"]["omitted_id_notes"], len(current))
            issue, = data["issues"]
            self.assertEqual((issue["severity"], issue["code"]), ("ERROR", expected))

    def test_csv_has_header_and_does_not_echo_translation_or_formulas(self):
        status, output = invoke([row()], fmt="csv")
        self.assertEqual(status, 0)
        self.assertEqual(len(output.splitlines()), 1)
        status, output = invoke([row(strid="=1,2", zh="内容\x00")], fmt="csv")
        self.assertEqual(status, 1)
        record, = csv.DictReader(io.StringIO(output))
        self.assertEqual(record["strid"], "'=1,2")
        self.assertEqual(record["idloc"], "1")
        self.assertNotIn("内容", output)

    def test_default_text_reports_counts(self):
        status, output = invoke([row(zh="")], fmt="text")
        self.assertEqual(status, 1)
        self.assertIn("ERROR blank input row=1 idloc=1", output)
        self.assertIn("errors=1 reviews=0", output)

    def test_style_hints_require_context(self):
        report = self.run_check([row(1, zh="生涯模式与职业骑手模式"),
                                 row(2, zh="十一月的比赛"), row(3, zh="目标为前 $RANK 名次"),
                                 row(4, zh="参赛选手的锻炼计划")], reviews=5)
        self.assertEqual([i["code"] for i in report["issues"]],
                         ["mode_term", "month_term"] + ["legacy_term"] * 3)
        self.run_check([row(zh="职业生涯中的锻炼机会。经理模式，职业车手模式。"),
                        row(2, zh="每隔一月一次，提前一个月，8月至10月，前10名。")])

    def test_calendar_uses_existing_label_not_date_picker(self):
        self.run_check([row(zh="车队日历")])
        report = self.run_check([row(1, zh="车队赛历"), row(2, zh="仅显示车队日历"),
                                 row(3, zh="点击日历栏的日期"), row(4, zh="顶部日历")], reviews=1)
        issue, = report["issues"]
        self.assertEqual((issue["idloc"], issue["code"]), (2, "calendar_term"))
        self.assertIn("ID 1", issue["message"])

    def test_consistency_requires_digest_and_matching_context(self):
        rows = [row(9, zh="路线剖面"), row(5, zh="赛道剖面"), row(10, zh="路线剖面"),
                row(11, zh="路线剖面图"), row(12, zh="赛道剖面", source_sha256="d" * 64),
                row(13, zh="瑞士"), row(14, zh="环瑞士赛"), row(15, zh="总成绩"), row(16, zh="GC")]
        for items in (rows, rows[::-1]):
            issue, = self.run_check(items, reviews=1)["issues"]
            self.assertEqual((issue["idloc"], issue["code"]), (9, "same_hash_term"))
            self.assertIn("ID 5", issue["message"])

    def test_actual_link_and_style_shapes_are_allowed(self):
        examples = [
            "#CYCLIST1{$CYCLISTFIRSTNAME1 $CYCLISTNAME1} #RACE{$RACENAME（$NBSTAGES 个赛段）}",
            "#CONTRACT{此处查看合同} #URL{https://example.invalid} #TEAM{$TEAMNAME} #TEAM{TEAM}",
            r'<style color=Yellow_Light>$VALUE%</style>\n\t- \"争取前10名\"',
            "<style type=b><style color=Yellow_Light>颜色</style></style>",
            "<CheckDatabase> (……) </CheckDatabase> <CheckRaces> (……) </CheckRaces>",
            r"成绩 > 规则\n-> 选择3级 => 100%  甲 < 乙  :)  1）  2）",
            "$BASEPOINTSx$MULTIPLIER= $FINALPOINTS，x$MULTIPLIER，$100，GC，$TEAM1的车队",
            "第 {0} 场，$TEAMNAME，99% 与 %s，#1",
        ]
        self.run_check([row(i, zh=value) for i, value in enumerate(examples, 1)])

    def test_local_syntax_hints_do_not_assert_source_damage(self):
        cases = {
            "variable_shape": ["＄TEAMNAME", "$ NAME", "$TEAMNAMEfoo", "$$DATE",
                               "#TEAM{TEAMNAME}", "#CYCLIST2{$CYCLISTFIRSTNAME2 CYCLISTNAME2}"],
            "link_shape": ["#TEAM{$TEAMNAME", "#TEAM$TEAMNAME}", "#TEAM{}", "#TEAM{$}", "TEAM{$TEAMNAME}",
                           "#CYCLIST{甲}}", "＃TEAM｛甲｝"],
            "link_index": ["#CYCLIST1{$CYCLISTFIRSTNAME1 $CYCLISTNAME2}", "#RACE2{$RACENAME}"],
            "tag_pair": ["<style type=b>内容", "错误</style>", "<style缺口",
                         "<CheckDatabase></CheckRaces>", "<style><CheckRaces></style></CheckRaces>"],
            "escaped_quote": [r'\"单边引号'],
        }
        for code, examples in cases.items():
            for value in examples:
                with self.subTest(value=value):
                    issue, = self.run_check([row(zh=value)], reviews=1)["issues"]
                    self.assertEqual((issue["severity"], issue["code"]), ("REVIEW", code))
                    self.assertTrue(issue["suggestion"])

    def test_baseline_reordered_placeholders_and_literal_labels(self):
        base = row(zh=r"#TEAM{$TEAMNAME} $RANK $RANK\n#CONTRACT{合同}，20%")
        edited = row(zh=r"50%，#CONTRACT{查看合同}\n$RANK #TEAM{$TEAMNAME} $RANK")
        self.run_check([edited], [base])
        self.run_check([row(zh="价格 20% 至 30%")], [row(zh="调整至 40%")])

    def test_retained_codes_keys_units_and_format_templates(self):
        examples = ["GC", "1.Pro", "2.UWT", "Ctrl+F1", "Échap", "km/h", "W/kg", "99%",
                    "%1$s %2$02d:%3$02d %%", "{0} / {1}", "$BASEPOINTSx$MULTIPLIER",
                    "#TEAM{$TEAMNAME} #RACE1{$RACENAME1}", "$VALUE {{0}}"]
        items = [row(i, zh=t) for i, t in enumerate(examples, 1)]
        self.run_check(items)
        self.run_check(items, items[::-1])
        self.run_check([row(zh="{1} %2$02d {0} %1$s")], [row(zh="%1$s %2$02d {0} {1}")])
        self.run_check([row(zh="#TEAM{文字}")], [row(zh="#TEAM{0}")])

    def test_link_argument_swap_is_detected_even_when_global_counts_match(self):
        for a, b in (("%s", "%d"), ("{0}", "{1}"), ("%1$s", "$NAME")):
            with self.subTest(a=a, b=b):
                base = row(zh=f"#A{{{a}}} #B{{{b}}}")
                edit = row(zh=f"#A{{{b}}} #B{{{a}}}")
                issue, = self.run_check([edit], [base], reviews=1)["issues"]
                self.assertEqual(issue["code"], "format_delta")
                self.assertIn(f"#A{{{a}}} 1→0", issue["message"])

    def test_baseline_counts_repeats_and_checks_binding(self):
        cases = [(r"$A $A $B", r"$B $A", "$A 2→1"),
                 ("$NAME", "$NAME1", "$NAME1 0→1"),
                 ("#A{$X} #B{$Y}", "#A{$Y} #B{$X}", "#A{$X} 1→0"),
                 ("<style type=b>甲</style>", "甲", "<style type=b> 1→0"),
                 (r"甲\n乙\n丙", r"甲\n乙丙", r"\n 2→1"),
                 ("甲\n乙", r"甲\n乙", "LF 1→0"),
                 (r"甲\t乙", "甲 乙", r"\t 1→0"),
                 (r"甲\r\n乙", r"甲\n乙", r"\r 1→0"),
                 ("{0} / {0}", "{0}", "{0} 2→1"),
                 ("用时 %1$02d:%2$02d", "用时 %1$02d:%1$02d", "%2$02d 1→0"),
                 ("编号 {0} %s %s %%", "编号 {0} %s %%", "%s 2→1")]
        for before, after, detail in cases:
            with self.subTest(before=before):
                issue, = self.run_check([row(zh=after)], [row(zh=before)], reviews=1)["issues"]
                self.assertEqual((issue["code"], issue["confidence"]), ("format_delta", "高"))
                self.assertIn(detail, issue["message"])

    def test_format_comparison_skips_changed_or_invalid_identity(self):
        for edits in ({"source_sha256": "f" * 64}, {"strid": "OTHER"}):
            issue, = self.run_check([row(**edits)], [row(zh="$A")], errors=1)["issues"]
            self.assertEqual(issue["code"], "changed_field")
        self.run_check([row(source_sha256="bad")], [row(source_sha256="bad", zh="$NAME")],
                       errors=2)

    def test_content_csv_has_evidence_and_excludes_only_weak_id_notes(self):
        sample = [row(strid=""), row(2, strid="K"), row(3, strid="K")]
        status, csv_text = invoke(sample, fmt="csv", omit_id_notes=True)
        self.assertEqual((status, len(csv_text.splitlines())), (0, 1))
        status, csv_text = invoke(sample + [row(4, zh=""), row(5, zh="#TEAM{")],
                                  fmt="csv", omit_id_notes=True)
        self.assertEqual(status, 1)
        issues = list(csv.DictReader(io.StringIO(csv_text)))
        self.assertEqual([i["code"] for i in issues], ["blank", "link_shape"])
        for issue in issues:
            for key in ("idloc", "strid", "category", "code", "evidence", "suggestion", "confidence"):
                self.assertTrue(issue[key])

    def test_coverage_counts_occurrences_not_just_distinct_tokens(self):
        data = [row(1, zh=r'#TEAM{$TEAMNAME} $TEAMNAME\n<style type=b>标题</style>'),
                row(2, zh=r'#TEAM{车队}\n\n'), row(3, zh="GC", source_sha256="b" * 64)]
        result = self.run_check(data)["coverage"]
        self.assertEqual((result["text_rows"], result["repeated_hash_groups"],
                          result["repeated_hash_rows"]), (3, 1, 2))
        self.assertEqual((result["variant_groups"], result["format_variant_groups"]), (1, 1))
        self.assertEqual(result["variables"], {"rows": 1, "occurrences": 2})
        self.assertEqual(result["links"], {"rows": 2, "occurrences": 2})
        self.assertEqual(result["tags"], {"rows": 1, "occurrences": 2})
        self.assertEqual(result["escapes"], {"rows": 2, "occurrences": 3})
        self.assertIsNone(self.run_check([row(), row()], errors=1)["coverage"])

    def test_omitting_id_notes_keeps_content_evidence_on_blank_strid(self):
        status, output = invoke([row(1, strid="", zh="特别致谢"), row(2, strid="", zh="特别鸣谢")],
                                omit_id_notes=True)
        data = json.loads(output)
        issue, = data["issues"]
        self.assertEqual(status, 0)
        self.assertEqual(data["summary"]["omitted_id_notes"], 2)
        self.assertEqual((issue["idloc"], issue["strid"], issue["code"]), (2, "", "same_hash_term"))


class CommandLineTests(unittest.TestCase):
    """Exercise the actual interpreter, argument handling and redirected byte streams."""

    def cli(self, *args, status=0):
        proc = subprocess.run([sys.executable, "-I", "-B", SCRIPT, *args], cwd=ROOT,
                              capture_output=True, timeout=30)
        self.assertEqual(proc.returncode, status, (proc.stdout[:300], proc.stderr))
        if status == 2:
            self.assertEqual(proc.stdout, b"")
            self.assertIn(b"usage:", proc.stderr)
            return proc.stderr.decode("utf-8")
        self.assertEqual(proc.stderr, b"")
        self.assertFalse(proc.stdout.startswith(BOM_UTF8))
        return proc.stdout.decode("utf-8")

    def test_cli_exit_codes_and_utf8_errors(self):
        self.cli(status=2)
        self.assertIn("错格式", self.cli(REAL, "--format", "错格式", status=2))
        missing = Path("不存在的目录") / "中文 译文.json"
        data = json.loads(self.cli(missing, "--format", "json", status=1))
        self.assertEqual(data["issues"][0]["code"], "read_error")
        self.assertIn("ERROR read_error baseline", self.cli(REAL, "--baseline", missing, status=1))
        csv_text = self.cli(missing, "--format", "csv", status=1)
        issue, = csv.DictReader(io.StringIO(csv_text))
        self.assertEqual(issue["severity"], "ERROR")
        self.assertIn("errors=0", self.cli(REAL))

    @unittest.skipUnless(sys.platform == "win32", "Windows path normalization")
    def test_windows_unicode_path_arguments_with_real_file(self):
        # Win32 resolves the parent component before opening the existing file.
        # This exercises Unicode argv and file I/O without creating any fixtures.
        current = Path("待检 目录") / ".." / REAL
        base = Path("基准 目录") / ".." / REAL
        data = json.loads(self.cli(current, "--baseline", base, "--format", "json",
                                   "--omit-id-notes"))
        result = data["summary"]
        self.assertEqual(result["comparison"], "compared")
        self.assertEqual(result["rows"], result["baseline_rows"])
        self.assertGreater(result["rows"], 0)
        self.assertFalse(any(i["code"] in {"changed_field", "missing_id", "added_id",
                                            "format_delta"} for i in data["issues"]))

    def test_real_inputs_are_unchanged_on_success_and_failure(self):
        style = REAL.with_name("style.json")

        def snapshot():
            return {p: (p.stat().st_mtime_ns, sha256(p.read_bytes()).hexdigest())
                    for p in (ROOT / REAL, ROOT / style)}

        before = snapshot()
        self.cli(REAL, "--format", "json")
        self.assertEqual(before, snapshot())
        # The style object is deliberately not a catalog. Check the failure path too.
        data = json.loads(self.cli(REAL, "--baseline", style, "--format", "json", status=1))
        self.assertEqual(data["summary"]["comparison"], "skipped_invalid_index")
        self.assertIn(("baseline", "root"), [(i["catalog"], i["code"]) for i in data["issues"]])
        self.assertEqual(before, snapshot())

    def test_real_reports_are_repeatable_and_consistent(self):
        outputs = {}
        for fmt in ("json", "csv", "text"):
            args = (REAL, "--omit-id-notes", "--format", fmt)
            outputs[fmt] = self.cli(*args)
            self.assertEqual(outputs[fmt], self.cli(*args))
        report = json.loads(outputs["json"])
        summary = report["summary"]
        self.assertEqual(summary["rows"], len(json.loads((ROOT / REAL).read_text(encoding="utf-8"))))
        self.assertEqual(summary["comparison"], "not_requested")
        self.assertEqual(summary["errors"], 0)
        self.assertEqual(summary["reviews"], len(report["issues"]))
        for key, value in summary.items():
            self.assertIn(f"{key}={value}", outputs["text"].splitlines()[-1].split())
        csv_rows = list(csv.DictReader(io.StringIO(outputs["csv"])))
        self.assertEqual(len(csv_rows), len(report["issues"]))
        for item, issue in zip(csv_rows, report["issues"]):
            expected = {k: str(v) for k, v in issue.items()}
            expected["evidence"] = expected.pop("message")
            self.assertEqual(item, expected)


if __name__ == "__main__":
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    unittest.main()
