"""Offline tests for challenge-mod native VM builder."""
from __future__ import annotations

import hashlib
import json
import struct
import sys
import tempfile
import unittest
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CMOD = ROOT / "challenge-mod"
sys.path.insert(0, str(CMOD))

import vm_asm  # noqa: E402
from vm_asm import CODE_BASE, CODE_LEN, VM_LEN, decode_linear, read_overlay, unwrap_cxe  # noqa: E402

CHK_PATH = ROOT / "build" / "pcm_cxe_chk.bin"


def abstract_stack_check(modified_chk: bytes, entry: int, code_origin: int = CODE_BASE):
    code_len = struct.unpack_from("<I", modified_chk, 0xF137C)[0]
    code = modified_chk[code_origin:code_origin + code_len]
    offs = []
    p = CODE_LEN
    while p < len(code):
        l = VM_LEN.get(code[p], 0)
        assert l > 0, (hex(p), hex(code[p]))
        offs.append(p)
        p += l
    next_map = {offs[i]: offs[i + 1] for i in range(len(offs) - 1)}

    def effect(op, b):
        if op == 0x01:
            return -1
        if op in (0x02, 0x03, 0x04, 0x05, 0x0B):
            return 1
        if op in (0x0F, 0x0D):
            return 1 - struct.unpack_from("<H", b, 5)[0]
        if op == 0x14:
            return 0
        if op in (0x15, 0x16, 0x17, 0x1D, 0x1E, 0x20, 0x2A, 0x36, 0x27):
            return -1
        if op in (0x1B, 0x48, 0x4A):
            return 0
        raise ValueError((hex(op), b.hex()))

    depths = {entry: 0}
    q = deque([entry])
    visited = set()
    exits = []
    while q:
        off = q.popleft()
        d = depths[off]
        if (off, d) in visited:
            continue
        visited.add((off, d))
        b = code[off:off + VM_LEN[code[off]]]
        nd = d + effect(b[0], b)
        assert nd >= 0, f"stack underflow at {off:#x} ({b.hex()})"
        if b[0] == 0x14:
            t = struct.unpack_from("<I", b, 1)[0]
            succ = [] if (t < CODE_LEN or t >= len(code)) else [t]
            if not succ:
                exits.append(nd)
        elif b[0] in (0x15, 0x16):
            t = struct.unpack_from("<I", b, 1)[0]
            succ = [t] + ([next_map[off]] if off in next_map else [])
        else:
            succ = [next_map[off]] if off in next_map else []
        for s in succ:
            if s < CODE_LEN or s >= len(code):
                exits.append(nd)
                continue
            if s not in depths:
                depths[s] = nd
                q.append(s)
            else:
                assert depths[s] == nd, f"merge depth mismatch at {s:#x}"
    assert all(nd == 0 for nd in exits), f"non-zero exit stack deltas {exits[:5]}"
    return len(visited)


@unittest.skipUnless(CHK_PATH.exists(), "local original pcm_cxe_chk.bin not available")
class TestChallengeConfig(unittest.TestCase):
    def setUp(self):
        import build_challenge_mod as bcm
        self.bcm = bcm

    def _cfg(self, **kw):
        import copy
        cfg = copy.deepcopy(self.bcm.DEFAULT_CONFIG)
        cfg.update(kw)
        return cfg

    def test_default_config_valid(self):
        cfg = self.bcm.load_config(None)  # missing file -> defaults
        self.assertGreaterEqual(len(cfg["challenges"]), 1)
        for ch in cfg["challenges"]:
            self.assertIn(ch["type"], self.bcm.CHALLENGE_TYPES)

    def test_rejects_unknown_type(self):
        cfg = self._cfg()
        cfg["challenges"][0]["type"] = "nope_ge"
        import json, tempfile
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "c.json"
            p.write_text(json.dumps(cfg), encoding="utf-8")
            with self.assertRaises(ValueError):
                self.bcm.load_config(p)

    def test_rejects_glyph_not_in_font(self):
        import json, tempfile
        cfg = self._cfg()
        cfg["challenges"][0]["label"] = "镕:"  # rare char, not covered by the patch
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "c.json"
            p.write_text(json.dumps(cfg), encoding="utf-8")
            with self.assertRaises(ValueError):
                self.bcm.load_config(p)

    def test_rejects_duplicate_id_and_missing_field(self):
        import json, tempfile
        cfg = self._cfg()
        cfg["challenges"].append(dict(cfg["challenges"][0]))
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "c.json"
            p.write_text(json.dumps(cfg), encoding="utf-8")
            with self.assertRaises(ValueError):
                self.bcm.load_config(p)
        cfg = self._cfg()
        del cfg["challenges"][0]["reward"]
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "c.json"
            p.write_text(json.dumps(cfg), encoding="utf-8")
            with self.assertRaises(ValueError):
                self.bcm.load_config(p)

    def test_sentinel_precedes_scans(self):
        import json, tempfile
        # v0.4 hardening: the year-sentinel lookup must run before the ranking/result
        # scans so an already-settled year never pays for them.
        cfg = self.bcm.load_config(None)
        with tempfile.TemporaryDirectory() as td:
            out_dir = Path(td)
            ctx = self.bcm.make_context(vm_asm.ChkInfo(CHK_PATH.read_bytes()), self.bcm.load_config(cfg))
            meta = self.bcm.assemble_pak(ctx, out_dir)
            pak = out_dir / meta["pak_name"]
            chk = unwrap_cxe(read_overlay(pak)["PCM/Content/Scripts/PCM.cxe"])
            code = chk[CODE_BASE:CODE_BASE + CODE_LEN + meta["appended_bytes"]]
            rows = decode_linear(code)
            sent_off = min((off for off, b in rows if off >= CODE_LEN and b[0] == 0x0F
                            and struct.unpack_from("<I", b, 1)[0] == 236), default=None)
            scan_off = min((off for off, b in rows if off >= CODE_LEN and b[0] == 0x0F
                            and struct.unpack_from("<I", b, 1)[0] == 221), default=None)
            self.assertIsNotNone(sent_off)
            self.assertIsNotNone(scan_off)
            self.assertLess(sent_off, scan_off)

    def test_result_only_pool_skips_ranking(self):
        import json, tempfile
        cfg = self._cfg(challenges=[
            {"id": "w", "type": "stage_wins_ge", "target": 1, "reward": 100, "label": "赛段胜:"},
        ])
        with tempfile.TemporaryDirectory() as td:
            out_dir = Path(td)
            ctx = self.bcm.make_context(vm_asm.ChkInfo(CHK_PATH.read_bytes()), self.bcm.load_config(cfg))
            meta = self.bcm.assemble_pak(ctx, out_dir)
            pak = out_dir / meta["pak_name"]
            chk = unwrap_cxe(read_overlay(pak)["PCM/Content/Scripts/PCM.cxe"])
            code = chk[CODE_BASE:CODE_BASE + CODE_LEN + meta["appended_bytes"]]
            rows = decode_linear(code)
            rank_slots = {ctx.info.col_global(c) for c in (0x2303, 0x2304)}
            budget_slot = ctx.info.col_global(0x2C36)
            used = {struct.unpack_from("<I", b, 1)[0] for off, b in rows
                    if off >= CODE_LEN and b[0] == 0x02}
            self.assertTrue(rank_slots.isdisjoint(used), "ranking columns must not be read")
            self.assertIn(budget_slot, used, "budget column must still be read")

    def test_tier_config(self):
        import json, tempfile
        # ascending targets enforced
        cfg = self._cfg(challenges=[
            {"id": "w", "type": "stage_wins_ge",
             "tiers": [{"target": 5, "reward": 100}, {"target": 3, "reward": 200}],
             "label": "赛段胜:"},
        ])
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "c.json"
            p.write_text(json.dumps(cfg), encoding="utf-8")
            with self.assertRaises(ValueError):
                self.bcm.load_config(p)
        # single target/reward normalizes to one tier
        cfg = self._cfg(challenges=[
            {"id": "w", "type": "stage_wins_ge", "target": 3, "reward": 100, "label": "赛段胜:"},
        ])
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "c.json"
            p.write_text(json.dumps(cfg), encoding="utf-8")
            cfg2 = self.bcm.load_config(p)
            self.assertEqual(cfg2["challenges"][0]["tiers"], [{"target": 3, "reward": 100}])
        # tiered pool builds and stack-checks
        cfg = self._cfg(challenges=[
            {"id": "w", "type": "stage_wins_ge",
             "tiers": [{"target": 1, "reward": 100}, {"target": 2, "reward": 200},
                       {"target": 3, "reward": 300}], "label": "赛段胜:"},
            {"id": "r", "type": "rank_le",
             "tiers": [{"target": 20, "reward": 50}, {"target": 5, "reward": 60}],
             "label": "世界前20/5:"},
        ])
        with tempfile.TemporaryDirectory() as td:
            out_dir = Path(td)
            ctx = self.bcm.make_context(vm_asm.ChkInfo(CHK_PATH.read_bytes()), self.bcm.load_config(cfg))
            meta = self.bcm.assemble_pak(ctx, out_dir)
            pak = out_dir / meta["pak_name"]
            chk = unwrap_cxe(read_overlay(pak)["PCM/Content/Scripts/PCM.cxe"])
            self.assertGreater(abstract_stack_check(chk, int(meta["hook"]["block"], 16)), 50)
            info2 = vm_asm.ChkInfo(chk)
            self.assertEqual(info2.get_string(ctx.s["ok_w_2"]), " 达成+300")

    def test_presets_build(self):
        for name in ("easy", "hard"):
            cfgp = ROOT / "challenge-mod" / "presets" / f"{name}.json"
            cfg = self.bcm.load_config(cfgp)
            with tempfile.TemporaryDirectory() as td:
                ctx = self.bcm.make_context(vm_asm.ChkInfo(CHK_PATH.read_bytes()), cfg)
                meta = self.bcm.assemble_pak(ctx, Path(td))
                self.assertEqual(meta["version"], self.bcm.VERSION)

    def test_custom_pool_builds(self):
        import json, tempfile
        cfg = self._cfg(challenges=[
            {"id": "w", "type": "stage_wins_ge", "target": 2, "reward": 100, "label": "赛段胜:"},
            {"id": "b", "type": "budget_ge", "target": 1, "reward": 200, "label": "预算:"},
        ], penalty=50)
        with tempfile.TemporaryDirectory() as td:
            out_dir = Path(td)
            ctx = self.bcm.make_context(vm_asm.ChkInfo(CHK_PATH.read_bytes()), self.bcm.load_config(cfg))
            meta = self.bcm.assemble_pak(ctx, out_dir)
            self.assertEqual(meta["rules"], self.bcm.load_config(cfg))
            self.assertEqual(meta["rules"]["challenges"][0]["type"], "stage_wins_ge")


@unittest.skipUnless(CHK_PATH.exists(), "local original pcm_cxe_chk.bin not available")
class TestChallengeBuilder(unittest.TestCase):
    def test_build_integrity_and_stack(self):
        import build_challenge_mod as bcm

        with tempfile.TemporaryDirectory() as td:
            out_dir = Path(td)
            cfg = bcm.load_config(None)
            ctx = bcm.make_context(vm_asm.ChkInfo(CHK_PATH.read_bytes()), cfg)
            meta = bcm.assemble_pak(ctx, out_dir)
            pak = out_dir / meta["pak_name"]
            self.assertEqual(hashlib.sha256(pak.read_bytes()).hexdigest(), meta["pak_sha256"])
            overlay = read_overlay(pak)
            chk = unwrap_cxe(overlay["PCM/Content/Scripts/PCM.cxe"])
            self.assertEqual(hashlib.sha256(chk).hexdigest(), meta["modified_chk_sha256"])
            self.assertEqual(struct.unpack_from("<I", chk, 0x4)[0], len(chk))

            self.assertEqual(struct.unpack_from("<I", chk, bcm.STR_BLOB - 4)[0],
                             struct.unpack_from("<I", CHK_PATH.read_bytes(), bcm.STR_BLOB - 4)[0])
            code = chk[CODE_BASE:CODE_BASE + CODE_LEN + meta["appended_bytes"]]
            rows = decode_linear(code)
            self.assertEqual(len(rows), len(dict(rows)))
            self.assertEqual(bytes(chk[CODE_BASE + bcm.HOOK_OFF:CODE_BASE + bcm.HOOK_OFF + 5]),
                             bytes([0x14]) + struct.pack("<I", int(meta["hook"]["block"], 16)))

            ext_calls = [(struct.unpack_from("<I", b, 1)[0], struct.unpack_from("<H", b, 5)[0])
                         for off, b in rows if b[0] == 0x0F and off >= CODE_LEN]
            self.assertIn((1236, 0), ext_calls)
            self.assertIn((1235, 0), ext_calls)
            self.assertIn((236, 3), ext_calls)
            self.assertIn((221, 1), ext_calls)
            # DYN_result_season_team scan: rank_stage/rank_race/team columns must resolve
            # to real global slots and be referenced by the appended block.
            for col in (0x10205, 0x10201, 0x10203):
                g = ctx.info.col_global(col)
                self.assertIsNotNone(g, f"column {col:#x} must map to a global slot")
                self.assertTrue(any(b[0] == 0x02 and struct.unpack_from("<I", b, 1)[0] == g
                                    for off, b in rows if off >= CODE_LEN),
                                f"global slot {g} for {col:#x} must be used in the block")
            self.assertGreater(abstract_stack_check(chk, int(meta["hook"]["block"], 16)), 50)

            # custom strings patched and readable
            info2 = vm_asm.ChkInfo(chk)
            self.assertEqual(info2.get_string(ctx.s["cust"]), "CUSTOMNEWS")
            self.assertEqual(info2.code, code)
            self.assertEqual(bcm.HOOK_OFF, 0x3330F8)
            self.assertEqual(code[0x3330F8:0x3330FD], struct.pack("<BI", 0x14, CODE_LEN))
            self.assertEqual(code[:0x3330F8], ctx.info.code[:0x3330F8])
            self.assertEqual(code[0x3330FD:CODE_LEN], ctx.info.code[0x3330FD:])
            self.assertEqual(code[-10:], bytes.fromhex("4aaf380000 14fd303300"))

            self.assertEqual(info2.get_string(ctx.s["sender"]), "board@team.com")
            self.assertEqual(info2.get_string(ctx.s["sentinel"]), ctx.info.get_string(ctx.s["sentinel"]))
            for key, text in bcm.custom_strings(ctx).items():
                self.assertEqual(info2.get_string(ctx.s[key]), text,
                                 f"custom string {key} must be patched")
            self.assertEqual(meta["rules"], bcm.load_config(None))


if __name__ == "__main__":
    unittest.main()
