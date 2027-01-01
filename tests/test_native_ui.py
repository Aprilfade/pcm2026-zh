"""原生 GUI 页面模块离线测试（不跑游戏、不碰存档）。"""
from __future__ import annotations

import struct
import tempfile
import unittest
from pathlib import Path

from supermod import modules as reg
from supermod import vm_asm as vm
from supermod.core import BuildError, ChkImage, Context, DEFAULT_CDKE
from supermod.modules.native_ui import (
    ALLOWED_TAGS, CUSTOM_NAMES, REQUIRED_NAMES, SITE_FILL_CAPTIONS,
    SITE_XML_CHOICE, XML_NAME, XML_PAK_PATH, NativeUIModule, validate_xml,
)

ROOT = Path(__file__).resolve().parents[1]
CHK = ROOT / "build" / "pcm_cxe_chk.bin"

WRITE_EXTS = {vm.EXT_SET_ENV, vm.EXT_DB_ADD_ROW, vm.EXT_DB_DELETE_ROW, 177,
              205, 209, 210, 246, 248, 490}
READONLY_EXTS = {vm.EXT_SET_ENV, vm.EXT_GET_ENV, vm.EXT_ATOI, vm.EXT_ITOA,
                 490, 332, 371}  # 519 仅写模块私有 env 标记，不改业务数据


class NativeUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = CHK.read_bytes()
        cls.image = ChkImage(cls.raw)

    def _build(self, mod):
        ctx = Context(self.image)
        ctx.begin(mod)
        mod.build(ctx)
        ctx.end()
        return ctx

    def test_opt_in_only(self):
        self.assertNotIn("native_ui", reg.DEFAULT_MODULES)
        self.assertNotIn("native_ui", reg.all_names())
        self.assertIn("native_ui", reg.registry())

    def test_xml_schema_and_required_children(self):
        mod = NativeUIModule()
        root = validate_xml(mod.xml_text)
        self.assertEqual(root.tag, XML_NAME)
        self.assertEqual(mod.pak_files().keys(), {XML_PAK_PATH})
        self.assertNotIn(b"\r\n", mod.pak_files()[XML_PAK_PATH])  # 跨平台 LF 归一
        bad = mod.xml_text.replace('Name="Window_Group"', 'Name="Renamed"')
        with self.assertRaises(BuildError):
            validate_xml(bad)
        bad2 = mod.xml_text.replace('Font="bold_14"', 'Font="no_such_font"')
        with self.assertRaises(BuildError):
            validate_xml(bad2)
        for tag in ALLOWED_TAGS:
            self.assertIsInstance(tag, str)
        self.assertEqual(CUSTOM_NAMES["PCM26_Title_Caption"], "PCM26_Title_Tag")
        self.assertIn("Cancel_Button", REQUIRED_NAMES)

    def test_hook_expectations_unique(self):
        code = self.image.code
        for off, expect_hex, _ in (SITE_XML_CHOICE, SITE_FILL_CAPTIONS):
            b = bytes.fromhex(expect_hex)
            self.assertEqual(code[off:off + len(b)], b, hex(off))
            if off == SITE_XML_CHOICE[0]:
                self.assertEqual(code.count(b), 1, f"替换窗口不唯一: 0x{off:x}")

    def test_assemble_single_pak_with_xml_and_readonly_blocks(self):
        mod = NativeUIModule()
        ctx = self._build(mod)
        with tempfile.TemporaryDirectory() as tmp:
            meta = ctx.assemble(Path(tmp), module_list=["native_ui"],
                                extra_files=mod.pak_files())
            pak_path = Path(tmp) / meta["pak_name"]
            files = vm.read_overlay(pak_path)
            modified = (Path(tmp) / "pcm_cxe_chk.modified.bin").read_bytes()
        self.assertEqual(meta["extra_files"], [XML_PAK_PATH])
        self.assertEqual(set(files), {DEFAULT_CDKE, XML_PAK_PATH})
        self.assertEqual(files[XML_PAK_PATH], mod.xml_text.encode("utf8"))
        self.assertEqual(set(meta["modules"][0]["id"] for _ in [0]), {"native_ui"})
        self.assertEqual(set(meta["hooks"]), {"0x224183", "0x2242be"})
        self.assertEqual(meta["hooks"]["0x224183"]["kind"], "replace")

        # xml_choice 为 5B 替换，压入 1 个 STR SID，与原 05 292b0000 栈差一致
        choice = meta["blocks"]["native_ui/xml_choice"]
        cbody = modified[vm.CODE_BASE + int(choice["base"], 16):
                         vm.CODE_BASE + int(choice["base"], 16) + choice["size"]]
        self.assertEqual(cbody[:5], bytes([0x05]) + struct.pack("<I", meta["modules"][0]["sids"][0]))
        self.assertEqual(cbody[5:10], bytes([0x14]) + struct.pack("<I", 0x224188))

        # 每个新代码块栈深中性（不改变调用点栈状态），且无业务写入调用
        for name, entry in meta["blocks"].items():
            if name == "native_ui/xml_choice":
                continue
            base = int(entry["base"], 16)
            body = modified[vm.CODE_BASE + base:vm.CODE_BASE + base + entry["size"]]
            rows = vm.decode_linear(body)
            depth = 0
            for off, b in rows:
                op = b[0]
                if op in (0x02, 0x03, 0x04, 0x05, 0x0B):
                    depth += 1
                elif op in (0x01, 0x17, 0x15):
                    depth -= 1
                elif op in (0x0F, 0x0D):
                    idx = struct.unpack_from("<I", b, 1)[0]
                    argc = struct.unpack_from("<H", b, 5)[0]
                    if op == 0x0F:
                        self.assertNotIn(idx, WRITE_EXTS - {vm.EXT_SET_ENV, 490}, name)
                        self.assertIn(idx, READONLY_EXTS, (name, idx))
                    depth += 1 - argc
                elif op == 0x14 and off == len(body) - 5:
                    pass  # 块尾 jumps: jmp 标签或绝对返回，不计入本块栈差
            self.assertEqual(depth, 0, name)

    def test_default_build_has_no_xml(self):
        ctx = Context(self.image)
        with tempfile.TemporaryDirectory() as tmp:
            meta = ctx.assemble(Path(tmp), module_list=["challenge", "nego"])
            files = vm.read_overlay(Path(tmp) / meta["pak_name"])
        self.assertEqual(set(files), {DEFAULT_CDKE})


if __name__ == "__main__":
    unittest.main()
