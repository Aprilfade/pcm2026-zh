"""Offline VM format, relocation and hook checks with no game data."""
import importlib.util
import struct
import unittest
from pathlib import Path


def load_vm(directory):
    # Both standalone builders use the name vm_asm. Avoid the first import
    # silently supplying the module for both suites.
    path = Path(__file__).resolve().parents[1] / directory / "vm_asm.py"
    spec = importlib.util.spec_from_file_location(directory + ".vm_asm", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class VMBoundaries:
    def test_exact_instruction_lengths(self):
        self.assertEqual(self.vm.decode_linear(b""), [])
        code = bytes.fromhex("01 05 ffffffff 0f 78563412 ffff 04 00000000 027f0000")
        self.assertEqual(self.vm.decode_linear(code), [
            (0, b"\x01"), (1, code[1:6]), (6, code[6:13]), (13, code[13:22]),
        ])

    def test_every_truncated_operand(self):
        for op, size in ((0x14, 5), (0x0D, 7), (0x0F, 7), (0x04, 9)):
            for available in range(1, size):
                with self.subTest(op=op, available=available):
                    code = bytes([1, op]) + bytes(available - 1)
                    with self.assertRaisesRegex(ValueError, "truncated.*0x1"):
                        self.vm.decode_linear(code)

    def test_invalid_opcode_at_start_and_after_operand(self):
        for prefix, op in ((b"", 0x58), (b"\x05" + b"\xff" * 4, 0xFF)):
            with self.subTest(op=op):
                with self.assertRaisesRegex(ValueError, f"opcode {op:#x} at {len(prefix):#x}"):
                    self.vm.decode_linear(prefix + bytes([op]))

    def test_chk_respects_declared_code_length(self):
        vm = self.vm
        data = bytearray(vm.CODE_BASE) + b"\x01\xff"
        data[vm.STR_BLOB:vm.STR_BLOB + 4] = b"\xdd" * 4  # empty string table
        struct.pack_into("<I", data, vm.CODE_LEN_FIELD, 1)
        self.assertEqual(vm.ChkInfo(bytes(data)).code, b"\x01")
        struct.pack_into("<I", data, vm.CODE_LEN_FIELD, 3)
        with self.assertRaisesRegex(ValueError, "code length"):
            vm.ChkInfo(bytes(data))
        with self.assertRaises(ValueError):
            vm.ChkInfo(bytes(data[:vm.CODE_BASE - 1]))

    def test_cxe_exact_stream_length(self):
        blob = self.vm.wrap_cxe(b"abc")
        self.assertEqual(self.vm.unwrap_cxe(blob), b"abc")
        extra = bytearray(blob + b"\x00")
        struct.pack_into("<I", extra, 8, len(extra) - 12)
        wrong_raw = bytearray(blob)
        struct.pack_into("<I", wrong_raw, 4, 2)
        short_stream = bytearray(blob[:-1])
        struct.pack_into("<I", short_stream, 8, len(short_stream) - 12)
        for bad in (blob[:11], blob[:-1], wrong_raw, extra, short_stream,
                    bytes(4) + blob[4:], blob[:12] + bytes(len(blob) - 12)):
            with self.subTest(length=len(bad)), self.assertRaises(ValueError):
                self.vm.unwrap_cxe(bad)

    def test_forward_backward_rebase_and_absolute_jump(self):
        a = self.vm.Asm()
        a.label("start")
        a.jfalse("tail")
        a.jmp_label("start")
        a.label("tail")
        a.jmp(0x1234)
        for base in (0, 0x100, 0):
            self.assertEqual(a.finish(base), struct.pack(
                "<BIBIBI", 0x15, base + 10, 0x14, base, 0x14, 0x1234))

    def test_jtrue_skip_and_last_u32_address(self):
        a = self.vm.Asm()
        a.label("first")
        a.jtrue("first")
        a.pop()
        self.assertEqual(a.finish(0xfffffff5), bytes.fromhex("15 ffffffff 14 f5ffffff 01"))
        for base in (-1, 0xfffffff6, 1 << 32):
            with self.subTest(base=base), self.assertRaises(ValueError):
                a.finish(base)

    def test_missing_or_duplicate_label(self):
        a = self.vm.Asm()
        a.jmp_label("missing")
        with self.assertRaisesRegex(ValueError, "missing"):
            a.finish(0)
        a.label("missing")
        a.pop()
        with self.assertRaisesRegex(ValueError, "missing"):
            a.label("missing")

    def test_label_at_end_or_inside_operand(self):
        for prefix, suffix in ((b"", b""), (b"\x05", bytes(4))):
            with self.subTest(prefix=prefix):
                a = self.vm.Asm()
                a.jmp_label("bad")
                a.raw(prefix)
                a.label("bad")
                a.raw(suffix)
                with self.assertRaisesRegex(ValueError, "bad"):
                    a.finish(0x100)

    def test_fixup_source_inside_operand(self):
        a = self.vm.Asm()
        a.label("start")
        a.raw(b"\x05")  # Missing operand consumes the following jump opcode.
        a.jmp_label("start")
        with self.assertRaisesRegex(ValueError, "fixup"):
            a.finish(0x100)

    def test_complete_code_targets(self):
        # 0x0f carries an external index, never a code target.
        ext = bytes.fromhex("0f ffffffff 0000")
        for op in (0x14, 0x15, 0x16, 0x0D):
            tail = bytes(2) if op == 0x0D else b""
            end = len(ext) + 5 + len(tail)
            for target in (0, 7, 1, 8, end, end + 1, 0xffffffff):
                with self.subTest(op=op, target=target):
                    code = ext + struct.pack("<BI", op, target) + tail
                    if target in (0, 7):
                        self.assertEqual(self.vm.validate_code(code), {0, 7})
                    else:
                        with self.assertRaisesRegex(ValueError, f"0x7.*{target:#x}"):
                            self.vm.validate_code(code)

    def test_hook_offset_width_and_expected_bytes(self):
        hook = bytes.fromhex("4a af380000")
        # The first copy is hidden inside a nine-byte operand.
        code = b"\x04" + hook + bytes(3) + hook
        starts = self.vm.validate_code(code)
        self.vm.check_hook(code, starts, 9, hook)
        for off, expected in ((-5, hook), (1, hook), (8, hook), (10, hook),
                              (len(code), hook), (0, code[:5]), (9, hook[:-1]),
                              (9, bytes(5)), (self.vm.CODE_BASE + 9, hook)):
            with self.subTest(off=off, expected=expected), self.assertRaises(ValueError):
                self.vm.check_hook(code, starts, off, expected)


class TestNegoVM(VMBoundaries, unittest.TestCase):
    vm = load_vm("nego-mod")


class TestChallengeVM(VMBoundaries, unittest.TestCase):
    vm = load_vm("challenge-mod")


if __name__ == "__main__":
    unittest.main()
