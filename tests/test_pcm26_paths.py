"""只在临时目录内验证 PCM26 的存档路径选择。"""

import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools import pcm26_paths as paths


ROOT = Path(__file__).resolve().parents[1]


class Pcm26PathsTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory(dir=ROOT)))
        self.appdata = self.root / "测试 路径"
        self.game = self.appdata / "Pro Cycling Manager 2026"
        self.cloud = self.game / "Cloud"
        self.home = self.root / "模拟 用户"
        self.env = {"APPDATA": str(self.appdata)}
        self.enterContext(patch.object(os, "environ", self.env))
        self.enterContext(patch.object(Path, "home", return_value=self.home))

    def make_file(self, path: Path, age: int) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
        stamp = 1_700_000_000 - age
        os.utime(path, (stamp, stamp))
        return path

    def deny_stat(self, blocked: Path):
        stat = Path.stat

        def selective_stat(path, *args, **kwargs):
            if path == blocked:
                raise PermissionError
            return stat(path, *args, **kwargs)

        self.enterContext(patch.object(Path, "stat", selective_stat))

    def test_tools_root_for_source_and_frozen_executable(self):
        with patch.object(sys, "frozen", False, create=True):
            self.assertEqual(paths.tools_root(), ROOT)
        exe = self.root / "助手 目录" / "assistant.exe"
        with patch.object(sys, "frozen", True, create=True), patch.object(sys, "executable", str(exe)):
            self.assertEqual(paths.tools_root(), exe.parent)

    def test_appdata_with_spaces_and_chinese(self):
        self.assertEqual(paths.appdata_root(), self.appdata)
        self.assertEqual(paths.appdata_game(), self.game)
        self.assertEqual(paths.mod_dir(), self.game / "Mod")
        self.assertEqual(paths.cloud_root(), self.cloud)

    def test_missing_appdata_and_empty_overrides(self):
        del self.env["APPDATA"]
        roaming = self.home / "AppData" / "Roaming"
        self.assertEqual(paths.appdata_root(), roaming)
        self.env.update(APPDATA="", PCM26_CLOUD_DIR="", PCM26_SAVE="")
        cloud = roaming / "Pro Cycling Manager 2026" / "Cloud"
        save = self.make_file(cloud / "甲" / "Career_1.cdb", 10)
        self.assertEqual(paths.cloud_dir(), save.parent)
        self.assertEqual(paths.latest_career(), save)

    def test_missing_cloud_does_not_create_directories(self):
        self.assertEqual(paths.account_dirs(), [])
        self.assertEqual(paths.cloud_dir(), self.cloud)
        self.assertEqual(paths.latest_career(), self.cloud / "Career_2.cdb")
        self.assertEqual(paths.find_save("absent.cdb"), self.cloud / "Career_2.cdb")
        self.assertFalse(self.appdata.exists())

    def test_empty_cloud_stays_empty(self):
        self.cloud.mkdir(parents=True)
        self.assertEqual(paths.account_dirs(), [])
        self.assertEqual(paths.cloud_dir(), self.cloud)
        self.assertEqual(paths.find_save(), self.cloud / "Career_2.cdb")
        self.assertEqual(list(self.cloud.iterdir()), [])

    def test_cloud_is_a_file(self):
        self.make_file(self.cloud, 10)
        self.assertEqual(paths.account_dirs(), [])
        self.assertEqual(paths.find_save(), self.cloud / "Career_2.cdb")
        self.assertTrue(self.cloud.is_file())

    def test_no_career_in_any_account_falls_back_to_root(self):
        empty = self.cloud / "空账户"
        empty.mkdir(parents=True)
        other = self.cloud / "乙"
        self.make_file(other / "Career_1.cdb.bak", 10)
        self.make_file(other / "归档" / "Career_2.cdb", 20)
        self.make_file(self.cloud / "other.cdb", 5)
        self.assertCountEqual(paths.account_dirs(), [empty, other])
        self.assertEqual(paths.cloud_dir(), self.cloud)
        self.assertEqual(paths.latest_career(), self.cloud / "Career_2.cdb")

    def test_accounts_rank_by_newest_career_only(self):
        older = self.cloud / "A"
        newer = self.cloud / "中文 账户"
        empty = self.cloud / "B"
        empty.mkdir(parents=True)
        self.make_file(older / "Career_2.cdb", 30)
        self.make_file(older / "Career_2.cdb.bak", 1)
        self.make_file(newer / "Career_9.cdb", 60)
        latest = self.make_file(newer / "Career_2.cdb", 10)
        self.assertEqual(paths.account_dirs(), [newer, older, empty])
        self.assertEqual(paths.cloud_dir(), newer)
        self.assertEqual(paths.latest_career(), latest)
        self.assertEqual(paths.find_save(), latest)
        self.assertEqual(paths.describe(), f"cloud_dir={newer} latest={latest}")

    def test_latest_compares_root_and_account_files(self):
        self.make_file(self.cloud / "甲" / "Career_3.cdb", 30)
        direct = self.make_file(self.cloud / "Career_1.cdb", 20)
        self.assertEqual(paths.latest_career(), direct)
        newest = self.make_file(self.cloud / "乙" / "Career_4.cdb", 10)
        self.assertEqual(paths.latest_career(), newest)

    def test_find_save_checks_root_then_accounts_then_latest(self):
        latest = self.make_file(self.cloud / "甲" / "Career_3.cdb", 10)
        exact = self.make_file(self.cloud / "乙" / "Career_1.cdb", 20)
        self.assertEqual(paths.find_save(exact.name), exact)
        direct = self.make_file(self.cloud / exact.name, 30)
        self.assertEqual(paths.find_save(exact.name), direct)
        self.assertEqual(paths.find_save("missing.cdb"), latest)

    def test_cloud_override_limits_search_to_custom_directory(self):
        self.make_file(self.cloud / "甲" / "Career_2.cdb", 1)
        custom = self.root / "自定 目录"
        self.env["PCM26_CLOUD_DIR"] = str(custom)
        self.assertEqual(paths.latest_career(), custom / "Career_2.cdb")
        self.assertFalse(custom.exists())
        direct = self.make_file(custom / "Career_7.cdb", 30)
        self.assertEqual(paths.latest_career(), direct)
        nested = self.make_file(custom / "乙" / "Career_8.cdb", 10)
        self.assertEqual(paths.cloud_root(), custom)
        self.assertEqual(paths.cloud_dir(), custom)
        self.assertEqual(paths.account_dirs(), [nested.parent])
        self.assertEqual(paths.latest_career(), nested)
        self.assertEqual(paths.find_save(), nested)

    def test_explicit_save_wins_even_when_missing(self):
        custom = self.root / "指定 目录"
        self.make_file(custom / "Career_1.cdb", 10)
        target = self.root / "另选 存档.cdb"
        self.env.update(PCM26_CLOUD_DIR=str(custom), PCM26_SAVE=str(target))
        self.assertEqual(paths.cloud_dir(), custom)
        self.assertEqual(paths.latest_career(), target)
        self.assertEqual(paths.find_save("missing.cdb"), target)
        self.assertFalse(target.exists())

    def test_save_override_alone_leaves_account_selection_intact(self):
        auto = self.make_file(self.cloud / "甲" / "Career_1.cdb", 10)
        target = self.make_file(self.root / "指定 存档.cdb", 30)
        self.env["PCM26_SAVE"] = str(target)
        self.assertEqual(paths.cloud_dir(), auto.parent)
        self.assertEqual(paths.latest_career(), target)

    def test_directory_named_like_a_save_is_ignored(self):
        real = self.make_file(self.cloud / "甲" / "Career_1.cdb", 10)
        fake = self.cloud / "乙" / "Career_2.cdb"
        fake.mkdir(parents=True)
        os.utime(fake, (1_700_000_000, 1_700_000_000))
        self.assertEqual(paths.latest_career(), real)
        self.assertEqual(paths.cloud_dir(), real.parent)
        self.assertEqual(paths.find_save(), real)

    def test_unreadable_candidate_does_not_hide_its_sibling(self):
        blocked = self.make_file(self.cloud / "甲" / "Career_1.cdb", 1)
        real = self.make_file(blocked.parent / "Career_3.cdb", 10)
        self.deny_stat(blocked)
        self.assertEqual(paths.latest_career(), real)
        self.assertEqual(paths.find_save(blocked.name), real)

    def test_only_candidate_is_unreadable(self):
        blocked = self.make_file(self.cloud / "甲" / "Career_1.cdb", 1)
        self.deny_stat(blocked)
        self.assertEqual(paths.latest_career(), self.cloud / "Career_2.cdb")
        self.assertEqual(paths.cloud_dir(), self.cloud)

    def test_unreadable_account_does_not_hide_other_accounts(self):
        blocked = self.make_file(self.cloud / "甲" / "Career_1.cdb", 1)
        real = self.make_file(self.cloud / "乙" / "Career_2.cdb", 10)
        self.deny_stat(blocked.parent)
        self.assertEqual(paths.account_dirs(), [real.parent])
        self.assertEqual(paths.cloud_dir(), real.parent)
        self.assertEqual(paths.latest_career(), real)
