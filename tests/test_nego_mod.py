"""Offline tests for nego-mod VM mod builder and release scripts.

Skips full binary build tests when local original pcm_cxe_chk.bin is absent.
"""
from __future__ import annotations

import ast
import hashlib
import json
import re
import runpy
import struct
import sys
import tempfile
import unittest
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NEGO_DIR = ROOT / "nego-mod"
sys.path.insert(0, str(NEGO_DIR))

import vm_asm  # noqa: E402
from vm_asm import (  # noqa: E402
    CODE_BASE, CODE_LEN, VM_LEN, decode_linear, read_overlay, unwrap_cxe,
)

CHK_PATH = ROOT / "build" / "pcm_cxe_chk.bin"


def abstract_stack_check(modified_chk: bytes, appended_bases: dict[str, int]):
    """Verify stack depth consistency on all paths of every appended block."""
    code_len = struct.unpack_from("<I", modified_chk, 0xF137C)[0]
    code = modified_chk[CODE_BASE:CODE_BASE + code_len]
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
        if op == 0x0F:
            return 1 - struct.unpack_from("<H", b, 5)[0]
        if op == 0x0D:
            return 1 - struct.unpack_from("<H", b, 5)[0]
        if op == 0x14:
            return 0
        if op in (0x15, 0x16):
            return -1
        if op == 0x17:
            return -1
        if op in (0x1D, 0x1E, 0x20, 0x2A, 0x36):
            return -1
        if op == 0x27:
            return -1
        if op in (0x1B, 0x48):
            return 0
        raise ValueError((hex(op), b.hex()))

    total_states = 0
    for bname, entry in appended_bases.items():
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
            if nd < 0:
                return False, f"{bname}: stack underflow at {off:#x} (bytes {b.hex()})"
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
                elif depths[s] != nd:
                    return False, f"{bname}: merge depth mismatch at {s:#x}"
        total_states += len(visited)
        bad = [nd for nd in exits if nd != 0]
        if bad:
            return False, f"{bname}: non-zero stack exit deltas {bad[:5]}"
    return True, f"ok ({total_states} states)"


class TestReleaseScriptFiles(unittest.TestCase):
    def test_release_cannot_relabel_an_older_pak(self):
        import build_nego_mod as bnm

        release = runpy.run_path(str(NEGO_DIR / "build_release.py"))
        self.assertEqual(release["TAG"], f"nego-v{bnm.VERSION}")
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "manifest.json").write_text('{"version":"0.0.0"}', encoding="utf-8")
            with self.assertRaisesRegex(SystemExit, "manifest version"):
                release["build_release"](root, root, root)

    def test_ps1_bom_and_bat_ascii(self):
        for name in ("install_nego.ps1", "uninstall_nego.ps1"):
            raw = (NEGO_DIR / name).read_bytes()
            self.assertTrue(raw.startswith(b"\xef\xbb\xbf"), f"{name} must be UTF-8 with BOM")
            text = raw.decode("utf-8-sig")
            self.assertIn("Assert-GameNotRunning", text)
            self.assertIn("manifest.json", text)
        for name in ("一键安装.bat", "一键卸载.bat"):
            raw = (NEGO_DIR / name).read_bytes()
            raw.decode("ascii")  # raises if non-ASCII
            self.assertIn("powershell", raw.decode("ascii"))

    def test_builder_ast_no_nested_or_missing_lambdas(self):
        for py in (NEGO_DIR / "vm_asm.py", NEGO_DIR / "build_nego_mod.py"):
            src = py.read_text(encoding="utf-8")
            self.assertNotIn("lambda a: lambda", src)
            tree = ast.parse(src)
            tc = self

            class V(ast.NodeVisitor):
                def visit_Lambda(self, node):
                    tc.assertFalse(isinstance(node.body, ast.Lambda),
                                   f"nested lambda at line {node.lineno}")
                    self.generic_visit(node)

                def visit_Call(self, node):
                    if isinstance(node.func, ast.Name) and node.func.id == "cat_list" and len(node.args) >= 2:
                        lst = node.args[1]
                        if isinstance(lst, ast.List):
                            for elt in lst.elts:
                                tc.assertIsInstance(elt, (ast.Lambda, ast.Name),
                                                    f"non-lambda item in cat_list line {node.lineno}")
                    self.generic_visit(node)

            V().visit(tree)


@unittest.skipUnless(CHK_PATH.exists(), "local original pcm_cxe_chk.bin not available")
class TestFullBuilderOffline(unittest.TestCase):
    def test_full_build_static_integrity_and_stack_balance(self):
        import build_nego_mod as bnm

        with tempfile.TemporaryDirectory() as td:
            out_dir = Path(td)
            raw = CHK_PATH.read_bytes()
            info = vm_asm.ChkInfo(raw)
            ctx = bnm.make_context(info)
            blocks = bnm.build_full_blocks(ctx)
            hooks = [
                (0x427CA4, "4899010000", "start"),
                (0x427E24, "48b3010000", "dial"),
                (0x4278FE, "486b010000", "combo"),
                (0x1F9699, "481b000000", "on_load"),
            ]
            import io, contextlib
            _buf = io.StringIO()
            with contextlib.redirect_stdout(_buf):
                meta = bnm.assemble_pak(
                    ctx, blocks, hooks, out_dir, "PCM26Nego_P.pak", True,
                    extra_meta={"version": bnm.VERSION},
                )
            pak = out_dir / "PCM26Nego_P.pak"
            self.assertTrue(pak.exists())
            self.assertEqual(
                hashlib.sha256(pak.read_bytes()).hexdigest(),
                meta["pak_sha256"],
            )
            overlay = read_overlay(pak)
            self.assertEqual(list(overlay.keys()), ["PCM/Content/Scripts/PCM.cxe"])
            chk_bytes = unwrap_cxe(overlay["PCM/Content/Scripts/PCM.cxe"])
            self.assertEqual(
                hashlib.sha256(chk_bytes).hexdigest(),
                meta["modified_chk_sha256"],
            )

            code = chk_bytes[CODE_BASE:CODE_BASE + CODE_LEN + meta["appended_bytes"]]
            rows = decode_linear(code)
            row_map = dict(rows)
            self.assertEqual(len(rows), len(row_map))
            self.assertEqual(vm_asm.ChkInfo(chk_bytes).code, code)
            for off, expected, name in hooks:
                with self.subTest(hook=name):
                    self.assertEqual(info.code[off:off + 5], bytes.fromhex(expected))
                    target = int(meta["bases"][name], 16)
                    self.assertEqual(row_map[off], struct.pack("<BI", 0x14, target))
                    self.assertEqual(code[off + 5:off + 10], info.code[off + 5:off + 10])
            self.assertEqual(row_map[0x4279D2], struct.pack("<BI", 0x14, int(meta["bases"]["layoff"], 16)))
            self.assertEqual(code[0x4279D7:0x427A32], b"\x01" * (0x427A32 - 0x4279D7))
            self.assertEqual(code[0x427A32:0x427A3B], info.code[0x427A32:0x427A3B])


            # v1.1: read-only EXT wiring (difficulty argc=0, date diff argc=3)
            ext_calls = [(struct.unpack_from("<I", b, 1)[0], struct.unpack_from("<H", b, 5)[0])
                         for off, b in rows if b[0] == 0x0F and off >= CODE_LEN]
            self.assertIn((918, 0), ext_calls, "difficulty EXT 918 must be called with argc=0")
            self.assertIn((1251, 3), ext_calls, "DiffInDay EXT 1251 must be called with argc=3")
            # v1.2: native negotiation anchors (wage demand argc=1, patience count argc=1)
            self.assertIn((990, 1), ext_calls, "wage demand EXT 990 must be called with argc=1")
            self.assertIn((802, 1), ext_calls, "patience count EXT 802 must be called with argc=1")
            self.assertIn((908, 1), ext_calls, "native SignContract EXT 908 must be called with offerRowId")
            self.assertIn((221, 1), ext_calls, "draft scan must read the join row count")
            self.assertIn((233, 4), ext_calls, "draft scan must resolve row keys by index")
            self.assertNotIn(1166, {ext for ext, _ in ext_calls})
            for off, b in rows:
                if b[0] in (0x14, 0x15, 0x16):
                    self.assertIn(struct.unpack_from("<I", b, 1)[0], row_map)
                elif b[0] == 0x0D:
                    self.assertIn(struct.unpack_from("<I", b, 1)[0], row_map)

            pat = re.compile(rb"\x4a....\x49......\x0e", re.S)
            orig_starts = {m.start() for m in pat.finditer(info.code)}
            new_starts = {m.start() for m in pat.finditer(code) if m.start() < CODE_LEN}
            self.assertEqual(new_starts, orig_starts)

            ok, msg = abstract_stack_check(
                chk_bytes, {k: int(v, 16) for k, v in meta["bases"].items()}
            )
            self.assertTrue(ok, msg)


if __name__ == "__main__":
    unittest.main()
