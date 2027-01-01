"""Offline checks of the opt-in skill snapshot and the assembled dashboard chain."""
import json
import struct
import tempfile
import unittest
from itertools import combinations
from pathlib import Path
from unittest.mock import Mock

from supermod import vm_asm as vm
from supermod.core import BuildError, ChkImage, Context, DEFAULT_CDKE, DEFAULT_PAK
from supermod.modules.challenge import ChallengeModule
from supermod.modules.config_tweak import ConfigTweakModule
from supermod.modules.nego import NegoModule
from supermod.modules.skill_assist import SkillAssistModule, load_config

CHK = Path(__file__).resolve().parents[1] / "build" / "pcm_cxe_chk.bin"


def _build(image, out, *modules):
    ctx = Context(image)
    for module in sorted(modules, key=lambda m: m.id):
        ctx.begin(module)
        module.build(ctx)
        ctx.end()
    ctx.assemble(out, version="test")
    return json.loads((out / "manifest.json").read_text(encoding="utf-8"))


@unittest.skipUnless(CHK.is_file(), "needs local pcm_cxe_chk.bin")
class SkillAssistBuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = Path(cls.enterClassContext(tempfile.TemporaryDirectory()))
        cls.image = ChkImage(CHK.read_bytes())
        cls.meta = _build(cls.image, cls.out, SkillAssistModule(), NegoModule(), ChallengeModule())
        cls.overlay = vm.read_overlay(cls.out / DEFAULT_PAK)
        cls.code = vm.unwrap_cxe(cls.overlay[DEFAULT_CDKE])[vm.CODE_BASE:]

    def test_three_modules_in_one_pak(self):
        self.assertEqual([m["id"] for m in self.meta["modules"]], ["challenge", "nego", "skill_assist"])
        self.assertEqual(list(self.out.glob("*.pak")), [self.out / DEFAULT_PAK])
        self.assertEqual(list(self.overlay), [DEFAULT_CDKE])
        self.assertEqual(self.meta["hooks"]["0x427ca4"]["chain"], ["nego/start"])
        start = int(self.meta["blocks"]["nego/start"]["base"], 16)
        self.assertEqual(struct.unpack_from("<BI", self.code, 0x427CA4), (0x14, start))

    def assert_dashboard(self, meta, code, chain):
        hook = meta["hooks"]["0x3330f8"]
        self.assertEqual(hook["kind"], "wrap")
        self.assertEqual(hook["chain"], chain)
        jump = 0x3330F8
        for name in chain:
            block = meta["blocks"][name]
            base = int(block["base"], 16)
            self.assertEqual(struct.unpack_from("<BI", code, jump), (0x14, base), name)
            jump = base + block["size"] - 5
        trampoline = int(hook["trampoline"], 16)
        self.assertEqual(struct.unpack_from("<BI", code, jump), (0x14, trampoline))
        self.assertEqual(code[trampoline:trampoline + 10], bytes.fromhex("4aaf38000014fd303300"))

    def test_dashboard_wrap_chain_and_trampoline(self):
        self.assert_dashboard(self.meta, self.code, ["challenge/on_dashboard", "skill_assist/on_dashboard"])

    def test_only_solo_mode_reads_pcomp_and_sets_one_env_key(self):
        module = next(m for m in self.meta["modules"] if m["id"] == "skill_assist")
        sid, = module["sids"]
        self.assertEqual(module["patches"], [])
        self.assertEqual(module["strings"], [])
        self.assertEqual(module["blocks"], ["skill_assist/on_dashboard"])
        block = self.meta["blocks"][module["blocks"][0]]
        base = int(block["base"], 16)
        tail = base + block["size"] - 5
        self.assertEqual(self.image.info.get_string(0xF3E), "IsInProCyclistSoloMode")
        self.assertEqual(self.image.code[0x92E5C:0x92E61], bytes.fromhex("4a3e0f0000"))
        # Match the original mode check up to the relocated jfalse operand.
        expected = self.image.code[0x1B275:0x1B287] + struct.pack("<I", tail)
        expected += struct.pack("<BI", 0x05, sid)
        for ext, argc in ((1271, 0), (vm.EXT_ITOA, 1), (vm.EXT_SET_ENV, 2)):
            expected += struct.pack("<BIH", 0x0F, ext, argc)
        self.assertEqual(self.code[base:tail], expected + b"\x01")

    def test_four_module_pools_and_chain(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            meta = _build(self.image, out, NegoModule(), ChallengeModule(),
                          SkillAssistModule(), ConfigTweakModule())
            code = vm.unwrap_cxe(vm.read_overlay(out / DEFAULT_PAK)[DEFAULT_CDKE])[vm.CODE_BASE:]
        pools = {m["id"]: set(m["sids"]) for m in meta["modules"]}
        self.assertEqual(set(pools), {"challenge", "nego", "config_tweak", "skill_assist"})
        self.assertEqual(len(pools["skill_assist"]), 1)
        for left, right in combinations(pools, 2):
            with self.subTest(left=left, right=right):
                self.assertTrue(pools[left] and pools[right])
                self.assertTrue(pools[left].isdisjoint(pools[right]))
        self.assert_dashboard(meta, code, ["challenge/on_dashboard", "config_tweak/on_dashboard",
                                          "skill_assist/on_dashboard"])

    def test_deterministic_rebuild(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            meta = _build(self.image, out, ChallengeModule(), NegoModule(), SkillAssistModule())
            self.assertEqual(meta, self.meta)
            self.assertEqual((out / DEFAULT_PAK).read_bytes(), (self.out / DEFAULT_PAK).read_bytes())


class SkillAssistConfigTests(unittest.TestCase):
    def setUp(self):
        self.path = Path(self.enterContext(tempfile.TemporaryDirectory())) / "config.json"

    def test_disabled_allocates_nothing(self):
        self.path.write_text('{"snapshot_pcomp": 0}', encoding="utf-8")
        ctx = Mock()
        SkillAssistModule(self.path).build(ctx)
        self.assertEqual(ctx.mock_calls, [])

    def test_switch_accepts_only_integer_zero_or_one(self):
        for value in (0, 1, -1, 2, True, False, 1.0, "1", None, [], {}):
            with self.subTest(value=value):
                self.path.write_text(json.dumps({"snapshot_pcomp": value}), encoding="utf-8")
                if type(value) is int and value in (0, 1):
                    self.assertEqual(load_config(self.path), value)
                else:
                    with self.assertRaises(BuildError):
                        load_config(self.path)

    def test_invalid_file_or_fields_rejected(self):
        with self.assertRaises(BuildError):
            SkillAssistModule(self.path)
        for text in ("{", "[]", "{}", "null", '{"buy_skill": 1}',
                     '{"snapshot_pcomp": 1, "add_pcomp": 1}',
                     '{"snapshot_pcomp": 0, "snapshot_pcomp": 1}'):
            with self.subTest(text=text):
                self.path.write_text(text, encoding="utf-8")
                with self.assertRaises(BuildError):
                    SkillAssistModule(self.path)
