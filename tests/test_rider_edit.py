"""Offline checks for the opt-in rider attribute editor."""
import json
import struct
import tempfile
import unittest
from itertools import combinations
from pathlib import Path
from unittest.mock import Mock

from supermod import vm_asm as vm
from supermod.core import BuildError, ChkImage, Context, DEFAULT_CDKE, DEFAULT_PAK
from supermod.modules import DEFAULT_MODULES, create
from supermod.modules.challenge import ChallengeModule
from supermod.modules.nego import NegoModule
from supermod.modules.rider_edit import FIELDS, RiderEditModule, load_config

CHK = Path(__file__).resolve().parents[1] / "build" / "pcm_cxe_chk.bin"


def _build(image, out):
    ctx = Context(image)
    for module in (ChallengeModule(), NegoModule(), RiderEditModule()):
        ctx.begin(module)
        module.build(ctx)
        ctx.end()
    ctx.assemble(out, version="test")
    return json.loads((out / "manifest.json").read_text(encoding="utf-8"))


class RiderEditConfigTests(unittest.TestCase):
    def setUp(self):
        self.path = Path(self.enterContext(tempfile.TemporaryDirectory())) / "config.json"

    def test_registered_opt_in_defaults(self):
        self.assertNotIn("rider_edit", DEFAULT_MODULES)
        module = create("rider_edit")
        self.assertIsInstance(module, RiderEditModule)
        self.assertEqual(module.edits, ((5159, ((0xB24, 85), (0xB22, 85))),))

    def test_accepts_list_and_skips_disabled(self):
        self.path.write_text(json.dumps([
            {"rider_id": 5159, "charac_i_plain": 80, "enabled": 1},
            {"rider_id": 7, "limit_i_hill": 70, "enabled": 0},
            {"rider_id": 9, "charac_i_sprint": 60},
        ]), encoding="utf-8")
        self.assertEqual(load_config(self.path), ((9, ((0xB34, 60),)), (5159, ((0xB22, 80),))))

    def test_empty_list_is_noop(self):
        self.path.write_text("[]", encoding="utf-8")
        self.assertEqual(load_config(self.path), ())

    def test_all_disabled_is_empty(self):
        self.path.write_text(json.dumps([{"rider_id": 5159, "charac_i_plain": 80, "enabled": 0}]), encoding="utf-8")
        self.assertEqual(load_config(self.path), ())
        ctx = Mock()
        RiderEditModule(self.path).build(ctx)
        self.assertEqual(ctx.mock_calls, [])

    def test_invalid_values_rejected(self):
        base = {"rider_id": 5159, "charac_i_plain": 85}
        for field, values in (
            ("rider_id", (0, -1, 2 ** 31, True, "1", None)),
            ("enabled", (-1, 2, True, "1")),
            ("charac_i_plain", (-1, 86, True, 85.0, "85")),
        ):
            for value in values:
                with self.subTest(field=field, value=value):
                    data = dict(base)
                    data[field] = value
                    self.path.write_text(json.dumps(data), encoding="utf-8")
                    with self.assertRaises(BuildError):
                        load_config(self.path)

    def test_invalid_file_or_fields_rejected(self):
        with self.assertRaises(BuildError):
            RiderEditModule(self.path)
        for text in ("{", "null", '{"rider_id": 1}', '{"rider_id": 1, "enabled": 1}',
                     '{"rider_id": 1, "charac_i_potential": 80}',
                     '{"rider_id": 1, "charac_i_plain": 80, "extra": 0}',
                     '{"rider_id": 1, "charac_i_plain": 80, "rider_id": 2}',
                     '[{"rider_id": 1, "charac_i_plain": 80}, {"rider_id": 1, "charac_i_hill": 70}]',
                     '[1, 2]'):
            with self.subTest(text=text):
                self.path.write_text(text, encoding="utf-8")
                with self.assertRaises(BuildError):
                    load_config(self.path)


@unittest.skipUnless(CHK.is_file(), "needs local pcm_cxe_chk.bin")
class RiderEditBuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = Path(cls.enterClassContext(tempfile.TemporaryDirectory()))
        cls.image = ChkImage(CHK.read_bytes())
        cls.meta = _build(cls.image, cls.out)
        cls.overlay = vm.read_overlay(cls.out / DEFAULT_PAK)
        cls.code = vm.unwrap_cxe(cls.overlay[DEFAULT_CDKE])[vm.CODE_BASE:]

    def test_pools_and_chain(self):
        pools = {m["id"]: set(m["sids"]) for m in self.meta["modules"]}
        self.assertEqual(set(pools), {"challenge", "nego", "rider_edit"})
        self.assertEqual(len(pools["rider_edit"]), 1)
        for left, right in combinations(pools, 2):
            self.assertTrue(pools[left].isdisjoint(pools[right]))
        hook = self.meta["hooks"]["0x3330f8"]
        self.assertEqual(hook["kind"], "wrap")
        self.assertEqual(hook["chain"], ["challenge/on_dashboard", "rider_edit/on_dashboard"])
        jump = 0x3330F8
        for name in hook["chain"]:
            block = self.meta["blocks"][name]
            self.assertEqual(struct.unpack_from("<BI", self.code, jump), (0x14, int(block["base"], 16)))
            jump = int(block["base"], 16) + block["size"] - 5
        trampoline = int(hook["trampoline"], 16)
        self.assertEqual(struct.unpack_from("<BI", self.code, jump), (0x14, trampoline))
        self.assertEqual(self.code[trampoline:trampoline + 10], bytes.fromhex("4aaf38000014fd303300"))

    def test_block_writes_two_columns_and_syncs(self):
        block = self.meta["blocks"]["rider_edit/on_dashboard"]
        base = int(block["base"], 16)
        ops = [op for _, op in vm.decode_linear(self.code[base:base + block["size"]])]
        calls = [struct.unpack_from("<I", op, 1)[0] for op in ops if op[0] == 0x0F]
        self.assertEqual(calls.count(vm.EXT_JOIN_I_SET), 2)
        self.assertEqual(calls.count(vm.EXT_DB_SYNC), 1)
        self.assertEqual(calls.count(vm.EXT_JOIN_I_GET), 2)
        # Default config targets rider 5159 twice with value 85 (0x55): each field
        # emits the rider key once for the compare and once for the write.
        self.assertEqual(ops.count(struct.pack("<BII", 0x04, 5159, 0x7F02)), 4)
        self.assertEqual(ops.count(struct.pack("<BII", 0x04, 85, 0x7F02)), 4)
        self.assertEqual(len(FIELDS), 10)

    def test_deterministic_rebuild(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            self.assertEqual(_build(self.image, out), self.meta)
            self.assertEqual((out / DEFAULT_PAK).read_bytes(), (self.out / DEFAULT_PAK).read_bytes())


if __name__ == "__main__":
    unittest.main()
