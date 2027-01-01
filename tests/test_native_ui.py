"""原生独立菜单入口 + GUI 页面模块离线测试（不跑游戏、不碰存档）。"""
from __future__ import annotations

import struct
import tempfile
import unittest
from pathlib import Path

from supermod import modules as reg
from supermod import vm_asm as vm
from supermod.core import BuildError, ChkImage, Context, DEFAULT_CDKE
from supermod.modules.native_ui import (
    ALLOWED_TAGS, CUSTOM_NAMES, ENTRY_CLICK_ID, ENTRY_COMPONENT,
    HEADER_XML_PATH, OUR_DIALBOX_ID, REQUIRED_NAMES, SITE_MENU_CLICK,
    SITE_NEW_DIALBOX, SITE_SYS_BTN, SITE_SYS_COMP, SITE_TITLE_CAPTIONS,
    SITE_XML_CHOICE, XML_NAME, XML_PAK_PATH, NativeUIModule,
    validate_header_xml, validate_xml,
)

ROOT = Path(__file__).resolve().parents[1]
CHK = ROOT / "build" / "pcm_cxe_chk.bin"

SITES = (SITE_SYS_COMP, SITE_SYS_BTN, SITE_MENU_CLICK, SITE_NEW_DIALBOX,
         SITE_XML_CHOICE, SITE_TITLE_CAPTIONS)

# 业务数据写调用（519 仅写私有 env 路由标记，490 仅投递原生 Gui_Post）
WRITE_EXTS = {vm.EXT_DB_ADD_ROW, vm.EXT_DB_DELETE_ROW, 177,
              205, 209, 210, 246, 248}
READONLY_EXTS = {vm.EXT_SET_ENV, vm.EXT_GET_ENV, vm.EXT_ATOI, vm.EXT_ITOA,
                 490, 332, 371, 344}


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
        self.assertEqual(set(mod.pak_files()), {XML_PAK_PATH, HEADER_XML_PATH})
        for path, blob in mod.pak_files().items():
            self.assertNotIn(b"\r\n", blob)  # 跨平台 LF 归一
        validate_header_xml(mod.header_text)
        bad = mod.xml_text.replace('Name="Window_Group"', 'Name="Renamed"')
        with self.assertRaises(BuildError):
            validate_xml(bad)
        bad2 = mod.xml_text.replace('Font="bold_14"', 'Font="no_such_font"')
        with self.assertRaises(BuildError):
            validate_xml(bad2)
        bad3 = mod.header_text.replace(f'Name="{ENTRY_COMPONENT}"', 'Name="Renamed"')
        with self.assertRaises(BuildError):
            validate_header_xml(bad3)
        self.assertEqual(CUSTOM_NAMES["PCM26_Hero_Caption"], "PCM26_Hero_Tag")
        self.assertIn("Cancel_Button", REQUIRED_NAMES)

    def test_hook_expectations_unique(self):
        code = self.image.code
        for off, expect_hex in SITES:
            b = bytes.fromhex(expect_hex)
            self.assertEqual(code[off:off + len(b)], b, hex(off))
            self.assertEqual(code.count(b), 1, f"钩子窗口不唯一: 0x{off:x}")

    def test_assemble_single_pak_with_two_xml_and_readonly_blocks(self):
        mod = NativeUIModule()
        ctx = self._build(mod)
        with tempfile.TemporaryDirectory() as tmp:
            meta = ctx.assemble(Path(tmp), module_list=["native_ui"],
                                extra_files=mod.pak_files())
            pak_path = Path(tmp) / meta["pak_name"]
            files = vm.read_overlay(pak_path)
            modified = (Path(tmp) / "pcm_cxe_chk.modified.bin").read_bytes()
        self.assertEqual(set(meta["extra_files"]), {XML_PAK_PATH, HEADER_XML_PATH})
        self.assertEqual(set(files), {DEFAULT_CDKE, XML_PAK_PATH, HEADER_XML_PATH})
        self.assertEqual(files[XML_PAK_PATH], mod.xml_text.encode("utf8"))
        self.assertEqual(files[HEADER_XML_PATH], mod.header_text.encode("utf8"))
        self.assertEqual(set(meta["hooks"]), {"0x3ea1ce", "0x3ea335", "0x3ea9ae",
                                              "0x434ab8", "0x224183", "0x2242a9"})
        self.assertTrue(all(h["kind"] == "wrap" for h in meta["hooks"].values()))
        self.assertTrue(all(h["trampoline"] for h in meta["hooks"].values()))
        # 条件钩子一律经 wrap 链尾重放原字节，绝不跳回被覆写的钩子入口
        hook_offsets = {int(k, 16) for k in meta["hooks"]}
        for name, entry in meta["blocks"].items():
            base = int(entry["base"], 16)
            body = modified[vm.CODE_BASE + base:vm.CODE_BASE + base + entry["size"]]
            for off, b in vm.decode_linear(body):
                if b[0] in (0x14, 0x15):
                    self.assertNotIn(struct.unpack_from("<I", b, 1)[0], hook_offsets, (name, hex(off)))

        # xml_choice 命中本路由时压入自建 XML 名后跳回 0x224188
        choice = meta["blocks"]["native_ui/xml_choice"]
        cbody = modified[vm.CODE_BASE + int(choice["base"], 16):
                         vm.CODE_BASE + int(choice["base"], 16) + choice["size"]]
        texts = {s["sid"]: s["text"] for s in meta["modules"][0]["strings"]}
        xml_sid = next(s for s, t in texts.items() if t == XML_NAME)
        self.assertIn(bytes([0x05]) + struct.pack("<I", xml_sid), cbody)
        self.assertIn(bytes([0x14]) + struct.pack("<I", 0x224188), cbody)

        # 所有新代码块只调用白名单 EXT，不碰业务写调用
        for name, entry in meta["blocks"].items():
            base = int(entry["base"], 16)
            body = modified[vm.CODE_BASE + base:vm.CODE_BASE + base + entry["size"]]
            for off, b in vm.decode_linear(body):
                if b[0] == 0x0F:
                    idx = struct.unpack_from("<I", b, 1)[0]
                    self.assertNotIn(idx, WRITE_EXTS, name)
                    self.assertIn(idx, READONLY_EXTS, (name, idx))

        # fill_captions：入口 [Title1_Caption 组件]（深度 1），退出仍为 1
        # （留给原版 0x2242C5 的 `01 pop` 消费 ReplaceLocalizationTag 的返回值）
        fill = meta["blocks"]["native_ui/fill_captions"]
        fbody = modified[vm.CODE_BASE + int(fill["base"], 16):
                         vm.CODE_BASE + int(fill["base"], 16) + fill["size"]]
        depth = 1
        for off, b in vm.decode_linear(fbody):
            op = b[0]
            if op in (0x02, 0x03, 0x04, 0x05, 0x0B):
                depth += 1
            elif op in (0x01, 0x17, 0x15, 0x2A):  # 0x2A eq0: 2 入 1 出
                depth -= 1
            elif op in (0x0F, 0x0D):
                argc = struct.unpack_from("<H", b, 5)[0]
                depth += 1 - argc
            elif op == 0x14 and off == len(fbody) - 5:
                pass
        self.assertEqual(depth, 1, "fill_captions 应把标题替换的返回值留给原版 pop")

        # 系统栏两个 wrap 块精确复刻原版数组读写/SetButtonBehavior 结构
        sc = meta["blocks"]["native_ui/sys_entry_component"]
        sb = bytes(modified[vm.CODE_BASE + int(sc["base"], 16):
                            vm.CODE_BASE + int(sc["base"], 16) + sc["size"]])
        self.assertEqual(sb[:18], bytes.fromhex("0b01000000040100000405000000027f0000"))

        # 独立入口常量与系统栏按钮一致
        self.assertEqual(ENTRY_CLICK_ID, 5)
        self.assertGreater(OUR_DIALBOX_ID, 0x7000)
        self.assertEqual(ENTRY_COMPONENT, "PCM26_Entry")

    def test_default_build_has_no_xml(self):
        ctx = Context(self.image)
        with tempfile.TemporaryDirectory() as tmp:
            meta = ctx.assemble(Path(tmp), module_list=["challenge", "nego"])
            files = vm.read_overlay(Path(tmp) / meta["pak_name"])
        self.assertEqual(set(files), {DEFAULT_CDKE})


if __name__ == "__main__":
    unittest.main()
