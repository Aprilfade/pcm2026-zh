"""Offline integration checks for the full and default SuperMod packages."""
import hashlib
import struct
import tempfile
import unittest
from itertools import combinations
from pathlib import Path

from supermod import build_super, vm_asm as vm
from supermod.core import ChkImage, Context, DEFAULT_CDKE, DEFAULT_PAK

CHK = Path(__file__).resolve().parents[1] / "build" / "pcm_cxe_chk.bin"
ALL_IDS = ["challenge", "config_tweak", "nego", "rider_edit", "rider_radar", "skill_assist", "training_assist"]
DEFAULT_SHA256 = "6746cd2ea319739b8a917a49f99dbec1b1e2d0d629d2f3483860a03dd80585d8"


def _build(out, names):
    ctx = Context(ChkImage(CHK.read_bytes()))
    for module in sorted(build_super.load_modules(names, None), key=lambda m: m.id):
        ctx.begin(module)
        module.build(ctx)
        ctx.end()
    return ctx.assemble(out)


@unittest.skipUnless(CHK.is_file(), "needs local pcm_cxe_chk.bin")
class AllModulesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = Path(cls.enterClassContext(tempfile.TemporaryDirectory()))
        cls.meta = _build(cls.out, ["all"])

    def test_load_modules(self):
        pair = ["challenge", "nego"]
        for names, expected in ((None, pair), (pair, pair), (["all"], ALL_IDS), (ALL_IDS, ALL_IDS)):
            with self.subTest(names=names):
                ids = [m.id for m in build_super.load_modules(names, None)]
                self.assertCountEqual(ids, expected)

    def test_one_pak_with_disjoint_sids(self):
        self.assertEqual(list(self.out.glob("*.pak")), [self.out / DEFAULT_PAK])
        modules = self.meta["modules"]
        self.assertEqual([m["id"] for m in modules], ALL_IDS)
        for left, right in combinations(modules, 2):
            with self.subTest(left=left["id"], right=right["id"]):
                self.assertTrue(set(left["sids"]).isdisjoint(right["sids"]))

    def test_dashboard_wrap_chain_and_trampoline(self):
        overlay = vm.read_overlay(self.out / DEFAULT_PAK)
        code = vm.unwrap_cxe(overlay[DEFAULT_CDKE])[vm.CODE_BASE:]
        hook = self.meta["hooks"]["0x3330f8"]
        self.assertEqual(hook["kind"], "wrap")
        self.assertEqual(hook["chain"], [
            "challenge/on_dashboard",
            "config_tweak/on_dashboard",
            "rider_edit/on_dashboard",
            "rider_radar/on_dashboard",
            "skill_assist/on_dashboard",
            "training_assist/on_dashboard",
        ])
        jump = 0x3330F8
        for name in hook["chain"]:
            block = self.meta["blocks"][name]
            base = int(block["base"], 16)
            self.assertEqual(struct.unpack_from("<BI", code, jump), (0x14, base), name)
            jump = base + block["size"] - 5
        trampoline = int(hook["trampoline"], 16)
        self.assertEqual(struct.unpack_from("<BI", code, jump), (0x14, trampoline))
        self.assertEqual(code[trampoline:trampoline + 10], bytes.fromhex("4aaf38000014fd303300"))

    def test_explicit_rebuild_is_byte_identical(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            _build(out, ALL_IDS)
            self.assertEqual((out / DEFAULT_PAK).read_bytes(), (self.out / DEFAULT_PAK).read_bytes())

    def test_default_pak_sha256(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            meta = _build(out, None)
            self.assertEqual([m["id"] for m in meta["modules"]], ["challenge", "nego"])
            self.assertEqual(hashlib.sha256((out / DEFAULT_PAK).read_bytes()).hexdigest(), DEFAULT_SHA256)
