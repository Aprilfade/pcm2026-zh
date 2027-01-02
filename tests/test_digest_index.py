"""摘要索引的离线一致性和命令行查询。"""
import json
import subprocess
import sys
import unittest

from tools.native_digest import digest_query as digest


class DigestIndexTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = json.loads(digest.INDEX.read_text(encoding="utf-8"))

    def test_snapshot_matches_source(self):
        self.assertEqual(self.index, digest.build_index())
        ext = self.index["ext"]
        self.assertEqual(len({row["ext"] for row in ext}), 319)
        self.assertEqual(sum(row["section"] == "附录 A" for row in ext), 295)
        self.assertEqual(sum(row["mentions"] is None for row in ext), 24)
        symbols = self.index["symbols"]
        self.assertEqual(len(symbols), 1397)
        self.assertEqual(sum(len(row["rva"]) > 1 for row in symbols), 26)
        self.assertEqual([p["number"] for p in self.index["pitfalls"]], list(range(1, 11)))
        self.assertEqual(len(self.index["notes"]), 7)

    def test_name_and_corrected_ext(self):
        hits = list(digest.search(self.index, name="COMPUTEprogression"))
        self.assertEqual({r["kind"] for r in hits}, {"ext", "symbols"})
        self.assertIn((1700, 6), [(r["ext"], r["argc"]) for r in hits if "ext" in r])
        self.assertEqual(next(digest.search(self.index, ext=841))["name"], "GetIntArrayData")

    def test_keyword(self):
        pit, = digest.search(self.index, keyword="假阳性")
        self.assertEqual((pit["section"], pit["number"]), ("§8", 2))
        staff = next(r for r in digest.search(self.index, keyword="职员") if r.get("ext") == 1055)
        self.assertIn("职员", staff["matched_topics"]["M13"])
        self.assertTrue(any(r["section"] == "§18.1" for r in digest.search(self.index, keyword="压栈")))
        self.assertEqual(list(digest.search(self.index, keyword="__no_such_topic__")), [])

    def test_cli_shared_rva(self):
        output = subprocess.check_output(
            [sys.executable, "-I", "-B", "-X", "utf8", digest.__file__,
             "--rva", "0X0045D7D0", "--json"], encoding="utf-8")
        hits = json.loads(output)
        self.assertEqual({r["name"].split("::")[-1] for r in hits},
                         {"NewLevelTest", "ComputeProgressionLevel"})
        self.assertTrue(all(len(r["rva"]) == 2 and "0x45d7d0" in r["rva"] for r in hits))


if __name__ == "__main__":
    unittest.main()
