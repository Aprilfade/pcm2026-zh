"""Offline package checks for every nonempty SuperMod module subset."""
import tempfile
import unittest
from itertools import combinations
from pathlib import Path

from supermod.build_super import load_modules
from supermod.core import ChkImage, Context

CHK = Path(__file__).resolve().parents[1] / "build" / "pcm_cxe_chk.bin"
ALL_IDS = ["challenge", "config_tweak", "nego", "rider_edit", "rider_radar", "skill_assist", "training_assist"]


@unittest.skipUnless(CHK.is_file(), "needs local pcm_cxe_chk.bin")
class ModuleComboTests(unittest.TestCase):
    def test_load_modules(self):
        self.assertCountEqual([module.id for module in load_modules(["all"], None)], ALL_IDS)
        self.assertEqual([module.id for module in load_modules(None, None)], ["challenge", "nego"])

    def test_nonempty_subsets(self):
        image = ChkImage(CHK.read_bytes())
        hashes = {}
        for size in range(1, len(ALL_IDS) + 1):
            for names in combinations(ALL_IDS, size):
                with self.subTest(names=names):
                    ctx = Context(image)
                    modules = load_modules(list(names), None)
                    for module in sorted(modules, key=lambda module: module.id):
                        ctx.begin(module)
                        module.build(ctx)
                        ctx.end()
                    with tempfile.TemporaryDirectory() as tmp:
                        meta = ctx.assemble(Path(tmp))

                    ids = [entry["id"] for entry in meta["modules"]]
                    self.assertEqual(ids, sorted(names))
                    hashes[tuple(ids)] = meta["pak_sha256"]
                    for left, right in combinations(meta["modules"], 2):
                        self.assertTrue(set(left["sids"]).isdisjoint(right["sids"]),
                                        (left["id"], right["id"]))

                    chain = [f"{name}/on_dashboard" for name in ids if name != "nego"]
                    if chain:
                        hook = meta["hooks"]["0x3330f8"]
                        self.assertEqual(hook["kind"], "wrap")
                        self.assertEqual(hook["chain"], chain)
                    else:
                        self.assertNotIn("0x3330f8", meta["hooks"])

        self.assertEqual(len(hashes), 2 ** len(ALL_IDS) - 1)
        for left, right in combinations(hashes, 2):
            self.assertNotEqual(hashes[left], hashes[right], (left, right))
