'''Compare the dual-module payload with the standalone negotiation builder.'''
import hashlib
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from supermod.core import ChkImage, Context
from supermod.modules.challenge import ChallengeModule
from supermod.modules.nego import NegoModule
from supermod.vm_asm import CODE_BASE

with patch.object(sys, 'path', [str(ROOT / 'nego-mod'), *sys.path]):
    import build_nego_mod as standalone

CHK_PATH = ROOT / 'build' / 'pcm_cxe_chk.bin'
PAK_SHA256 = '6746cd2ea319739b8a917a49f99dbec1b1e2d0d629d2f3483860a03dd80585d8'
BLOCKS = {'start', 'layoff', 'on_load', 'dial', 'combo'}


def build_pair(image, out):
    ctx = Context(image)
    nego = NegoModule()
    with patch.object(nego.m, 'build_full_blocks', wraps=nego.m.build_full_blocks) as emit:
        for module in (ChallengeModule(), nego):
            ctx.begin(module)
            module.build(ctx)
            ctx.end()
        emit.assert_called_once()
        actual = emit.call_args.args[0]
    ctx.assemble(out)
    meta = json.loads((out / 'manifest.json').read_bytes())
    digest = hashlib.sha256((out / meta['pak_name']).read_bytes()).hexdigest()
    return meta, actual, digest


@unittest.skipUnless(CHK_PATH.is_file(), 'needs local pcm_cxe_chk.bin')
class NegoModuleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = ChkImage(CHK_PATH.read_bytes())
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            cls.meta, cls.actual, cls.digest = build_pair(cls.image, out)
            cls.code = (out / 'pcm_cxe_chk.modified.bin').read_bytes()[CODE_BASE:]

        info = standalone.ChkInfo(cls.image.data)
        cls.original = standalone.make_context(info)
        cls.challenge, cls.nego = cls.meta['modules']
        cursor = len(cls.challenge['sids'])
        pool = info.clean_env_pool(cursor + 80)
        cls.reserved = pool[cursor:]
        # SIDs are sparse: the constant displacement is in pool indices, not SID values.
        shift = dict(zip(pool[:80], cls.reserved, strict=True))
        keys = {name: shift[sid] for name, sid in cls.original.k.items()}
        cls.reference = standalone.Ctx(info, keys, cls.original.space_sid,
                                       shift[cls.original.bonus_const_sid])

    def test_manifest_and_patches(self):
        self.assertEqual([m['id'] for m in self.meta['modules']], ['challenge', 'nego'])
        blocks = self.meta['blocks']
        names = {f'nego/{name}' for name in BLOCKS}
        self.assertCountEqual(self.nego['blocks'], names)
        self.assertEqual({k for k in blocks if k.startswith('nego/')}, names)

        hooks = self.meta['hooks']
        expected = {
            0x3330F8: ('wrap', '4aaf380000', 'challenge/on_dashboard'),
            0x427CA4: ('replace', '4899010000', 'nego/start'),
            0x427E24: ('replace', '48b3010000', 'nego/dial'),
            0x4278FE: ('replace', '486b010000', 'nego/combo'),
            0x1F9699: ('replace', '481b000000', 'nego/on_load'),
        }
        self.assertEqual(set(hooks), {hex(off) for off in expected})
        for off, (kind, original, target) in expected.items():
            with self.subTest(hook=hex(off)):
                site = hooks[hex(off)]
                self.assertEqual((site['kind'], site['expect'], site['chain']), (kind, original, [target]))
                self.assertEqual(site['trampoline'] is not None, kind == 'wrap')
                self.assertEqual(self.code[off:off + 5], struct.pack('<BI', 0x14, int(blocks[target]['base'], 16)))

        patches = self.meta['patches']
        self.assertEqual([p['module'] for p in patches], ['nego'] * 5)
        changes = {0x425D28: '3e', 0x426975: '3e', 0x4277B3: '3e', 0x4279C2: '0f'}
        self.assertEqual({int(p['offset'], 16): p['new'] for p in patches if p['kind'] == 'bytes'}, changes)
        for off, new in changes.items():
            self.assertEqual(self.code[off], int(new, 16), hex(off))

        jump, = (p for p in patches if p['kind'] == 'jump')
        start, end = 0x4279D2, 0x427A32
        self.assertEqual((jump['offset'], jump['length'], jump['target'], jump['pad']),
                         (hex(start), 96, 'nego/layoff', '0x1'))
        layoff = int(blocks['nego/layoff']['base'], 16)
        self.assertEqual(self.code[start:end], struct.pack('<BI', 0x14, layoff) + b'\x01' * 91)
        # The next intentional write is the start hook.
        self.assertEqual(self.code[end:0x427CA4], self.image.code[end:0x427CA4])

    def test_env_translation(self):
        self.assertEqual(self.nego['sids'], self.reserved)
        self.assertTrue(set(self.challenge['sids']).isdisjoint(self.reserved))
        # Of 80 reserved slots, 67 are named keys and BONUS is a separate literal.
        self.assertEqual(len(self.original.k), 67)
        candidates = {f'K_{kind}{i}' for kind in ('TID', 'TIN') for i in range(16)}
        self.assertTrue(candidates.union({'K_WDEM', 'K_PCAP', 'K_OFF', 'K_ROWS'}) <= self.actual.k.keys())
        self.assertEqual(list(self.actual.k.items()), list(self.reference.k.items()))
        self.assertEqual(self.actual.bonus_const_sid, self.reference.bonus_const_sid)
        self.assertEqual(self.actual.space_sid, self.original.space_sid)
        self.assertEqual(len({*self.actual.k.values(), self.actual.bonus_const_sid}), len(self.original.k) + 1)

    def test_relocated_blocks(self):
        # Re-emit with independently shifted keys; finish(base) resolves local jumps
        # at the final address, so every byte (including operands) must match.
        blocks = standalone.build_full_blocks(self.reference)
        self.assertEqual(set(blocks), BLOCKS)
        for name, block in blocks.items():
            with self.subTest(block=name):
                entry = self.meta['blocks'][f'nego/{name}']
                base = int(entry['base'], 16)
                expected = bytes(block.finish(base))
                self.assertEqual(entry['size'], len(expected))
                self.assertEqual(self.code[base:base + entry['size']], expected)

    def test_deterministic_pak(self):
        with tempfile.TemporaryDirectory() as tmp:
            meta, _, digest = build_pair(self.image, Path(tmp))
        self.assertEqual(self.digest, self.meta['pak_sha256'])
        self.assertEqual(digest, meta['pak_sha256'])
        self.assertEqual(digest, self.digest)
        self.assertEqual(digest, PAK_SHA256)


if __name__ == '__main__':
    unittest.main()
