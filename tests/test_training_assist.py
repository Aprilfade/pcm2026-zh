"""Offline training codec, configuration and dashboard checks."""
import json
import tempfile
import unittest
from itertools import combinations
from pathlib import Path
from unittest.mock import Mock

from supermod import vm_asm as vm
from supermod.core import BuildError, ChkImage, Context, DEFAULT_CDKE, DEFAULT_PAK
from supermod.modules.challenge import ChallengeModule
from supermod.modules.nego import NegoModule
from supermod.modules.training_assist import (
    TrainingAssistModule, decode_program, encode_program, load_config,
)

CHK = Path(__file__).resolve().parents[1] / "build" / "pcm_cxe_chk.bin"


def _build(image, out, *modules):
    ctx = Context(image)
    for module in sorted(modules, key=lambda m: m.id):
        ctx.begin(module)
        module.build(ctx)
        ctx.end()
    ctx.assemble(out, version="test")
    return json.loads((out / "manifest.json").read_text(encoding="utf-8"))


class TrainingAssistTests(unittest.TestCase):
    def test_round_trip(self):
        first, second = (3, [0, 0, 0, 0]), (4, [0])
        for text, blocks in (("B0000", [first]), ("I0", [second]), ("B0000I0", [first, second])):
            self.assertEqual(decode_program(text), blocks)
            self.assertEqual(encode_program(blocks), text)
        self.assertEqual(encode_program({3: first[1], 4: second[1]}), "B0000I0")
        self.assertEqual(encode_program([{"block": 4, "slots": [0]}]), "I0")
        # 槽值 0..12（字符 '0'..'9' ':' ';' '<'）与 0 槽块：编解码对称（直接证据范围）。
        self.assertEqual(encode_program([(0, []), (4, [10, 11, 12])]), " K:;<")
        self.assertEqual(decode_program(" K:;<"), [(0, []), (4, [10, 11, 12])])
        self.assertEqual(decode_program(encode_program([(2, list(range(9))), (1, [3, 12])])),
                         [(2, list(range(9))), (1, [3, 12])])

    def test_invalid_programs(self):
        for text in ("B1", "I=", "I>", "J0", "Z", "\x1f", "I\uff10", "\u2603"):
            with self.subTest(text=text), self.assertRaises(BuildError):
                decode_program(text)
        for blocks in ([], [(5, [0])], [(-1, [])], [(True, [])], [(0, [0] * 10)],
                       [(1, [13])], [(1, [-1])], [(1, [False])], [(1, "0")]):
            with self.subTest(blocks=blocks), self.assertRaises(BuildError):
                encode_program(blocks)

    def test_invalid_config(self):
        path = Path(self.enterContext(tempfile.TemporaryDirectory())) / "config.json"
        with self.assertRaises(BuildError):
            load_config(path)
        for text in ('{}', '{"program": 1}', '{"program": "Z"}',
                     '{"program": "", "program": "I0"}', '{"program": "", "extra": 0}'):
            path.write_text(text, encoding="utf-8")
            with self.subTest(text=text), self.assertRaises(BuildError):
                load_config(path)

    def test_empty_program(self):
        self.assertEqual(decode_program(""), [])
        path = Path(self.enterContext(tempfile.TemporaryDirectory())) / "config.json"
        path.write_text('{"program": ""}', encoding="utf-8")
        ctx = Mock()
        TrainingAssistModule(path).build(ctx)
        self.assertEqual(ctx.mock_calls, [])

    @unittest.skipUnless(CHK.is_file(), "needs local pcm_cxe_chk.bin")
    def test_three_modules_and_deterministic_rebuild(self):
        image = ChkImage(CHK.read_bytes())
        out = Path(self.enterContext(tempfile.TemporaryDirectory()))
        again = Path(self.enterContext(tempfile.TemporaryDirectory()))
        meta = _build(image, out, TrainingAssistModule(), NegoModule(), ChallengeModule())
        modules = meta["modules"]
        self.assertEqual([m["id"] for m in modules], ["challenge", "nego", "training_assist"])
        self.assertEqual(len(modules[2]["sids"]), 1)
        for left, right in combinations(modules, 2):
            self.assertTrue(set(left["sids"]).isdisjoint(right["sids"]))
        hook = meta["hooks"]["0x3330f8"]
        self.assertEqual(hook["kind"], "wrap")
        self.assertEqual(hook["chain"], ["challenge/on_dashboard", "training_assist/on_dashboard"])
        code = vm.unwrap_cxe(vm.read_overlay(out / DEFAULT_PAK)[DEFAULT_CDKE])[vm.CODE_BASE:]
        offset = int(hook["trampoline"], 16)
        self.assertEqual(code[offset:offset + 10].hex(), "4aaf38000014fd303300")
        _build(image, again, ChallengeModule(), NegoModule(), TrainingAssistModule())
        self.assertEqual((out / DEFAULT_PAK).read_bytes(), (again / DEFAULT_PAK).read_bytes())
