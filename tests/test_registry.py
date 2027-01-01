"""Registry selection and offline SuperMod package checks."""
import hashlib
import tempfile
import unittest
from pathlib import Path

from supermod import build_super, modules
from supermod.core import ChkImage, Context, DEFAULT_PAK

CHK = Path(__file__).resolve().parents[1] / "build" / "pcm_cxe_chk.bin"
ALL_IDS = ("challenge", "nego", "config_tweak", "skill_assist", "training_assist", "rider_radar", "rider_edit")


class RegistryTests(unittest.TestCase):
    def test_factories(self):
        self.assertEqual(modules.all_names(), ALL_IDS)
        for name in ALL_IDS:
            with self.subTest(name=name):
                self.assertEqual(modules.create(name).id, name)

    def test_unknown_module(self):
        with self.assertRaises(KeyError):
            modules.create("missing")
        with self.assertRaisesRegex(SystemExit, "^未知模块: missing$"):
            build_super.load_modules(["all", "missing"], None)

    def test_selection(self):
        for names, expected in (
            (None, ["challenge", "nego"]),
            (["all"], list(ALL_IDS)),
            (["nego", "all", "all"], list(ALL_IDS)),
            (["nego", "nego"], ["nego", "nego"]),
        ):
            with self.subTest(names=names):
                self.assertEqual([m.id for m in build_super.load_modules(names, None)], expected)


@unittest.skipUnless(CHK.is_file(), "needs local pcm_cxe_chk.bin")
class RegistryBuildTests(unittest.TestCase):
    def setUp(self):
        self.out = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def build(self, names):
        ctx = Context(ChkImage(CHK.read_bytes()))
        for module in sorted(build_super.load_modules(names, None), key=lambda m: m.id):
            ctx.begin(module)
            module.build(ctx)
            ctx.end()
        return ctx.assemble(self.out)

    def test_all_modules(self):
        meta = self.build(["all"])
        self.assertTrue((self.out / DEFAULT_PAK).is_file())
        self.assertCountEqual([m["id"] for m in meta["modules"]], ALL_IDS)
        self.assertEqual(meta["hooks"]["0x3330f8"]["chain"], [
            "challenge/on_dashboard",
            "config_tweak/on_dashboard",
            "rider_edit/on_dashboard",
            "rider_radar/on_dashboard",
            "skill_assist/on_dashboard",
            "training_assist/on_dashboard",
        ])

    def test_default_pak_sha256(self):
        self.build(None)
        self.assertEqual(
            hashlib.sha256((self.out / DEFAULT_PAK).read_bytes()).hexdigest(),
            "6746cd2ea319739b8a917a49f99dbec1b1e2d0d629d2f3483860a03dd80585d8",
        )
