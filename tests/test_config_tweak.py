"""Offline coverage for the opt-in GAM_config module and its shared dashboard hook."""
import hashlib
import json
import struct
import sys
import tempfile
import unittest
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from supermod import vm_asm as vm
from supermod.core import BuildError, ChkImage, Context, DEFAULT_CDKE, DEFAULT_PAK
from supermod.modules.challenge import ChallengeModule
from supermod.modules.config_tweak import ConfigTweakModule, load_config
from supermod.modules.nego import NegoModule

CHK_PATH = ROOT / "build" / "pcm_cxe_chk.bin"
MODULES = ("challenge", "config_tweak", "nego")


def _build(out):
    ctx = Context(ChkImage(CHK_PATH.read_bytes()))
    for module in sorted((ChallengeModule(), NegoModule(), ConfigTweakModule()), key=lambda m: m.id):
        ctx.begin(module)
        module.build(ctx)
        ctx.end()
    ctx.assemble(out, version="test")
    meta = json.loads((out / "manifest.json").read_text("utf-8"))
    sha = hashlib.sha256((out / DEFAULT_PAK).read_bytes()).hexdigest()
    return meta, sha


@unittest.skipUnless(CHK_PATH.exists(), "needs local pcm_cxe_chk.bin")
class ConfigTweakBuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = Path(cls.enterClassContext(tempfile.TemporaryDirectory()))
        cls.meta, cls.sha = _build(cls.out)
        cls.overlay = vm.read_overlay(cls.out / DEFAULT_PAK)

    def test_three_modules_in_one_pak(self):
        self.assertEqual([m["id"] for m in self.meta["modules"]], list(MODULES))
        self.assertEqual(list(self.out.glob("*.pak")), [self.out / DEFAULT_PAK])
        self.assertEqual(list(self.overlay), [DEFAULT_CDKE])
        chk = vm.unwrap_cxe(self.overlay[DEFAULT_CDKE])
        self.assertEqual(hashlib.sha256(chk).hexdigest(), self.meta["modified_chk_sha256"])
        self.assertEqual(self.meta["hooks"]["0x427ca4"]["chain"], ["nego/start"])
        start = int(self.meta["blocks"]["nego/start"]["base"], 16)
        self.assertEqual(struct.unpack_from("<BI", chk, vm.CODE_BASE + 0x427CA4), (0x14, start))

    def test_dashboard_wrap_chain_and_trampoline(self):
        hook = self.meta["hooks"]["0x3330f8"]
        chain = ["challenge/on_dashboard", "config_tweak/on_dashboard"]
        self.assertEqual(hook["kind"], "wrap")
        self.assertEqual(hook["chain"], chain)
        self.assertEqual(hook["expect"], "4aaf380000")
        code = vm.unwrap_cxe(self.overlay[DEFAULT_CDKE])[vm.CODE_BASE:]
        jump = 0x3330F8
        for name in chain:
            block = self.meta["blocks"][name]
            base = int(block["base"], 16)
            self.assertEqual(code[jump:jump + 5], struct.pack("<BI", 0x14, base), name)
            jump = base + block["size"] - 5
        trampoline = int(hook["trampoline"], 16)
        self.assertEqual(code[jump:jump + 5], struct.pack("<BI", 0x14, trampoline))
        replay = bytes.fromhex("4aaf380000") + struct.pack("<BI", 0x14, 0x3330FD)
        self.assertEqual(code[trampoline:trampoline + len(replay)], replay)

    def test_env_pools_are_pairwise_disjoint(self):
        pools = {m["id"]: set(m["sids"]) for m in self.meta["modules"]}
        self.assertEqual(len(pools["config_tweak"]), 1)
        for left, right in combinations(MODULES, 2):
            with self.subTest(left=left, right=right):
                self.assertTrue(pools[left] and pools[right])
                self.assertEqual(pools[left] & pools[right], set())

    def test_three_module_build_is_deterministic(self):
        with tempfile.TemporaryDirectory() as tmp:
            meta, sha = _build(Path(tmp))
        self.assertEqual(self.sha, self.meta["pak_sha256"])
        self.assertEqual(sha, meta["pak_sha256"])
        self.assertEqual(sha, self.sha)


class LoadConfigTests(unittest.TestCase):
    def setUp(self):
        self.path = Path(self.enterContext(tempfile.TemporaryDirectory())) / "config.json"

    def test_integer_bounds(self):
        for field, col, low, high in (
            ("gene_i_racePrime", 0x3B24, 0, 5),
            ("gene_i_sponsorsGoal", 0x3B25, 0, 3),
            ("gene_i_timeTrial", 0x3B26, 0, 3),
            ("gene_i_sprints", 0x3B27, 0, 3),
            ("gene_i_transfert", 0x3B28, 0, 3),
            ("gene_i_caracProgressSpeed", 0x3B2E, 2, 5),
        ):
            for value in (low - 1, low, high, high + 1):
                with self.subTest(field=field, value=value):
                    self.path.write_text(json.dumps({field: value}), encoding="utf-8")
                    if low <= value <= high:
                        self.assertEqual(load_config(self.path), ((col, value),))
                    else:
                        with self.assertRaisesRegex(BuildError, "requires an integer"):
                            load_config(self.path)

    def test_unknown_field_rejected(self):
        self.path.write_text('{"gene_i_unknown": 1}', encoding="utf-8")
        with self.assertRaisesRegex(BuildError, "Unknown GAM_config field"):
            load_config(self.path)

    def test_float_field_rejected_even_with_integer_value(self):
        self.path.write_text('{"gene_f_example": 1}', encoding="utf-8")
        with self.assertRaisesRegex(BuildError, "Unsupported float field"):
            load_config(self.path)

    def test_duplicate_key_rejected(self):
        self.path.write_text('{"gene_i_sprints": 1, "gene_i_sprints": 2}', encoding="utf-8")
        with self.assertRaisesRegex(BuildError, "Duplicate GAM_config field"):
            load_config(self.path)

    def test_non_integer_values_rejected(self):
        for value in (True, False, 1.0, 1.5, "1", None, [], {}):
            with self.subTest(value=value):
                self.path.write_text(json.dumps({"gene_i_sprints": value}), encoding="utf-8")
                with self.assertRaisesRegex(BuildError, "requires an integer"):
                    load_config(self.path)


if __name__ == "__main__":
    unittest.main()
