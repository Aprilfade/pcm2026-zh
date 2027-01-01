"""Offline checks for the opt-in rider radar and dashboard wrap chain."""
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
from supermod.modules.rider_radar import RiderRadarModule, load_config

CHK = Path(__file__).resolve().parents[1] / "build" / "pcm_cxe_chk.bin"


def _build(image, out):
    ctx = Context(image)
    for module in (ChallengeModule(), NegoModule(), RiderRadarModule()):
        ctx.begin(module)
        module.build(ctx)
        ctx.end()
    ctx.assemble(out, version="test")
    return json.loads((out / "manifest.json").read_text(encoding="utf-8"))


@unittest.skipUnless(CHK.is_file(), "needs local pcm_cxe_chk.bin")
class RiderRadarBuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = Path(cls.enterClassContext(tempfile.TemporaryDirectory()))
        cls.image = ChkImage(CHK.read_bytes())
        cls.meta = _build(cls.image, cls.out)
        cls.overlay = vm.read_overlay(cls.out / DEFAULT_PAK)
        cls.code = vm.unwrap_cxe(cls.overlay[DEFAULT_CDKE])[vm.CODE_BASE:]

    def test_three_modules_in_one_pak_with_disjoint_pools(self):
        self.assertEqual(list(self.out.glob("*.pak")), [self.out / DEFAULT_PAK])
        self.assertEqual(list(self.overlay), [DEFAULT_CDKE])
        pools = {m["id"]: set(m["sids"]) for m in self.meta["modules"]}
        self.assertEqual(set(pools), {"challenge", "nego", "rider_radar"})
        self.assertEqual(len(pools["rider_radar"]), 5)
        for left, right in combinations(pools, 2):
            with self.subTest(left=left, right=right):
                self.assertTrue(pools[left] and pools[right])
                self.assertTrue(pools[left].isdisjoint(pools[right]))

    def test_dashboard_wrap_chain_and_trampoline(self):
        hook = self.meta["hooks"]["0x3330f8"]
        self.assertEqual(hook["kind"], "wrap")
        self.assertEqual(hook["chain"], ["challenge/on_dashboard", "rider_radar/on_dashboard"])
        jump = 0x3330F8
        for name in hook["chain"]:
            block = self.meta["blocks"][name]
            base = int(block["base"], 16)
            self.assertEqual(struct.unpack_from("<BI", self.code, jump), (0x14, base))
            jump = base + block["size"] - 5
        trampoline = int(hook["trampoline"], 16)
        self.assertEqual(struct.unpack_from("<BI", self.code, jump), (0x14, trampoline))
        self.assertEqual(self.code[trampoline:trampoline + 10], bytes.fromhex("4aaf38000014fd303300"))

    def test_five_rider_queries_and_message_box(self):
        module = next(m for m in self.meta["modules"] if m["id"] == "rider_radar")
        self.assertEqual(module["patches"], [])
        self.assertEqual(module["blocks"], ["rider_radar/on_dashboard"])
        block = self.meta["blocks"]["rider_radar/on_dashboard"]
        pos = int(block["base"], 16)
        tail = pos + block["size"] - 5
        for sid, ext in zip(module["sids"], (1145, 1147, 1287, 1034, 856), strict=True):
            self.assertEqual(struct.unpack_from("<BI", self.code, pos), (0x05, sid))
            self.assertEqual(struct.unpack_from("<BII", self.code, pos + 5), (0x04, 5159, 0x7F02))
            pos += 14
            for call, argc in ((ext, 1), (vm.EXT_ITOA, 1), (vm.EXT_SET_ENV, 2)):
                self.assertEqual(struct.unpack_from("<BIH", self.code, pos), (0x0F, call, argc))
                pos += 7
            self.assertEqual(self.code[pos], 0x01)
            pos += 1
        ops = [op for _, op in vm.decode_linear(self.code[pos:tail])]
        posts = [op for op in ops if op.startswith(struct.pack("<BI", 0x0F, vm.EXT_GUI_POST))]
        self.assertEqual(posts, [struct.pack("<BIH", 0x0F, vm.EXT_GUI_POST, n) for n in (4, 5)])
        self.assertNotIn(struct.pack("<BI", 0x05, vm.STR_SET_RIDER_ID), ops)
        self.assertEqual(ops.count(struct.pack("<BI", 0x05, vm.STR_NL)), 4)
        self.assertEqual(ops.count(struct.pack("<BI", 0x05, vm.STR_COLON)), 5)
        reads = [i for i, op in enumerate(ops) if op == struct.pack("<BIH", 0x0F, vm.EXT_GET_ENV, 1)]
        for i, sid in zip(reads, module["sids"], strict=True):
            self.assertEqual(ops[i - 1], struct.pack("<BI", 0x05, sid))
            self.assertEqual(ops[i + 1], struct.pack("<BIH", 0x0F, vm.EXT_ATOI, 1))
            self.assertEqual(ops[i + 2], struct.pack("<BIH", 0x0F, vm.EXT_ITOA, 1))

    def test_deterministic_rebuild(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            self.assertEqual(_build(self.image, out), self.meta)
            self.assertEqual((out / DEFAULT_PAK).read_bytes(), (self.out / DEFAULT_PAK).read_bytes())


class RiderRadarConfigTests(unittest.TestCase):
    def setUp(self):
        self.path = Path(self.enterContext(tempfile.TemporaryDirectory())) / "config.json"

    def test_registered_opt_in_defaults(self):
        self.assertNotIn("rider_radar", DEFAULT_MODULES)
        module = create("rider_radar")
        self.assertIsInstance(module, RiderRadarModule)
        self.assertEqual((module.rider_id, module.enabled, module.show), (5159, 1, 1))

    def test_disabled_allocates_nothing(self):
        self.path.write_text('{"rider_id": 1, "enabled": 0, "show": 1}', encoding="utf-8")
        ctx = Mock()
        RiderRadarModule(self.path).build(ctx)
        self.assertEqual(ctx.mock_calls, [])

    def test_invalid_values_rejected(self):
        for field, bounds in (("rider_id", (0, -1, 2**32)), ("enabled", (-1, 2)), ("show", (-1, 2))):
            for value in (*bounds, True, False, 1.0, "1", None, [], {}):
                with self.subTest(field=field, value=value):
                    data = {"rider_id": 5159, "enabled": 1, "show": 1}
                    data[field] = value
                    self.path.write_text(json.dumps(data), encoding="utf-8")
                    with self.assertRaises(BuildError):
                        load_config(self.path)

    def test_invalid_file_or_fields_rejected(self):
        with self.assertRaises(BuildError):
            RiderRadarModule(self.path)
        for text in ("{", "[]", "{}", "null", '{"rider_id": 1}', '{"enabled": 1}',
                     '{"rider_id": 1, "enabled": 1}',
                     '{"rider_id": 1, "enabled": 1, "show": 1, "extra": 0}',
                     '{"rider_id": 1, "rider_id": 2, "enabled": 1, "show": 1}',
                     '{"rider_id": 1, "enabled": 0, "enabled": 1, "show": 1}',
                     '{"rider_id": 1, "enabled": 1, "show": 1, "show": 0}'):
            with self.subTest(text=text):
                self.path.write_text(text, encoding="utf-8")
                with self.assertRaises(BuildError):
                    load_config(self.path)

    def test_show_zero_does_not_emit_gui_post(self):
        self.path.write_text('{"rider_id": 5159, "enabled": 1, "show": 0}', encoding="utf-8")
        ctx = Mock()
        ctx.alloc_pool.return_value = list(range(5))
        ctx.block.return_value = vm.Asm()
        RiderRadarModule(self.path).build(ctx)
        ctx.set_text.assert_not_called()
        ops = vm.decode_linear(ctx.block.return_value.finish(0))
        calls = [struct.unpack_from("<I", op, 1)[0] for _, op in ops if op[0] == 0x0F]
        self.assertEqual(calls.count(vm.EXT_SET_ENV), 5)
        self.assertNotIn(vm.EXT_GET_ENV, calls)
        self.assertNotIn(vm.EXT_GUI_POST, calls)
