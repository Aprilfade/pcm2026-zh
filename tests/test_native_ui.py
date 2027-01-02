"""原生 GUI 扩展模块离线测试（不跑游戏、不碰存档）。"""
from __future__ import annotations

import struct
import tempfile
import unittest
from pathlib import Path

from supermod import modules as reg
from supermod import vm_asm as vm
from supermod.core import BuildError, ChkImage, Context, DEFAULT_CDKE
from supermod.modules.native_ui import (
    ALLOWED_TAGS, CAREER_HEADER_XML_PATH, CONTRACT_XML_PATH, CUSTOM_NAMES, ENTRY_CLICK_ID, ENTRY_COMPONENT,
    EXT_BUILD_COMPONENT, EXT_GET_DATA, EXT_GET_THIS, HEADER_XML_PATH,
    MULTI_HEADER_XML_PATH, OUR_DIALBOX_ID,
    PAGE_BUTTON_NAME, PAGE_CLICK_ID, PAGE_DATE_CAPTION, PAGE_DATE_TAG,
    PAGE_DETAIL_TEXTS, PAGE_JUMP_BUTTONS, PAGE_MODE_KEY, PAGE_WALLET_CAPTION,
    PAGE_WALLET_TAG,
    REQUIRED_NAMES, RET_PAGE_CLICK, RET_RIDER_CLICK, RET_RIDER_SELECT,
    RIDER_BUTTON2_NAME, RIDER_BUTTON3_NAME, RIDER_BUTTON4_NAME, RIDER_BUTTON_NAME,
    RIDER_BUTTON_NAMES, RIDER_CAPTIONS, RIDER_CLICK_ID, RIDER_CLICK_ID_OVERVIEW,
    RIDER_CLICK_ID_PAGE, RIDER_CLICK_ID_TAB7, RIDER_MODE_KEY,
    RIDER_ORIGINAL_TAB_CONTRACT, RIDER_ORIGINAL_TAB_OVERVIEW, RIDER_TAB_INDEX,
    RIDER_TEXTS, RIDER_XML_NAME, RIDER_XML_PAK_PATH, SITE_MENU_CLICK,
    SITE_NEW_DIALBOX, SITE_PAGE_CLICK, SITE_RIDER_CLICK,
    SITE_RIDER_SELECT, SITE_RIDER_TAB, SITE_HEADER_SUB,
    SITE_SYS_BTN, SITE_SYS_COMP, SITE_TITLE_CAPTIONS, SITE_XML_CHOICE,
    SUBMENU_CLICK_ID, SUBMENU_LABEL, SUBMENU_SYSTEMBAR, SUBMENU_WIDGET,
    XML_NAME, XML_PAK_PATH, NativeUIModule, validate_career_header_xml,
    validate_header_xml, validate_multiplayer_header_xml,
    validate_rider_tab_xml, validate_xml,
    DB_COL_OFFER_CYCLIST, DB_COL_OFFER_STATUS, DB_COL_OFFER_PATIENCE,
    OFFER_STATUS_ACCEPTED, OFFER_STATUS_BREACH,
    PERSIST_COL_KEY, PERSIST_COL_VALUE, PERSIST_ENV_KEYS, PERSIST_KEY_DAY_TURNS,
    PERSIST_KEY_NEGO_REP, PERSIST_KEY_NEGO_CD_PREFIX,
    PERSIST_KEY_NEGO_DEALS, PERSIST_KEY_NEGO_BUSTS, PERSIST_KEY_REL_PREFIX,
    PERSIST_PREFIX, PERSIST_TABLE, PAGE_PERSIST_BUTTON, PAGE_PERSIST_CLICK_ID,
    PAGE_PERSIST_BTN_TEXT, SITE_DAY_TURN,
    NEGO_BUTTON_NAME, NEGO_BUTTON_SIGNED_LABEL, NEGO_CLICK_ID, NEGO_ENV_KEYS,
    NEGO_PAGE_MODE, NEGO_TEXTS,
    RET_CONTRACT_CLICK, SITE_CONTRACT_BIND, SITE_CONTRACT_CLICK, validate_contract_xml,
)

ROOT = Path(__file__).resolve().parents[1]
CHK = ROOT / "build" / "pcm_cxe_chk.bin"

SITES = (SITE_SYS_COMP, SITE_SYS_BTN, SITE_MENU_CLICK, SITE_NEW_DIALBOX,
         SITE_XML_CHOICE, SITE_TITLE_CAPTIONS, SITE_RIDER_TAB, SITE_RIDER_SELECT,
         SITE_RIDER_CLICK, SITE_PAGE_CLICK, SITE_HEADER_SUB,
         SITE_CONTRACT_BIND, SITE_CONTRACT_CLICK, SITE_DAY_TURN)

# 业务数据写调用（519 仅写私有 env 路由标记，490 仅投递原生 Gui_Post）
# v0.9.1：page_click 签约落盘用 Join_iSet(246) 写 0xAFF 报价行；
# v0.10.0：day_turn_persist 用 AddRow(205)/Join_szSet(248)/Join_iSet(246) 写自有持久化键值表；
# 其余块仍严格只读。
WRITE_EXTS = {vm.EXT_DB_ADD_ROW, vm.EXT_DB_DELETE_ROW, 209, 210}
ALLOWED_WRITES = {
    "native_ui/page_click": {205, 246, 248, 177},
    "native_ui/day_turn_persist": {205, 248, 246, 177},
}
READONLY_EXTS = {vm.EXT_SET_ENV, vm.EXT_GET_ENV, vm.EXT_ATOI, vm.EXT_ITOA,
                 490, 332, 371, 344, 322, 366, 482,
                 1182, 1183, 1235, 1236, 1237,
                 44, 801, 802, 990, 1234, 1241, 1242, 1243, 1244,
                 218, 235, 236, 239, 240, 246, 205, 248, 177}


def _depths(body: bytes):
    """线性走一遍指令，按已确认的操作码净栈差统计深度（不含分支汇合）。"""
    depth = 0
    min_depth = 0
    for off, b in vm.decode_linear(body):
        op = b[0]
        if op in (0x02, 0x03, 0x04, 0x05, 0x0B):
            depth += 1
        elif op in (0x01, 0x17, 0x2A, 0x15, 0x36):  # pop / store / eq / cond-jump / ge(2入1出)
            depth -= 1
        elif op == 0x1D:                       # cat: 2 入 1 出
            depth -= 1
        elif op == 0x27:                       # elem-ref: 2 入 1 出
            depth -= 1
        elif op == 0x19:                       # store-elem: 2 出
            depth -= 2
        elif op in (0x0F, 0x0D):
            argc = struct.unpack_from("<H", b, 5)[0]
            depth += 1 - argc
        min_depth = min(min_depth, depth)
    return depth, min_depth


def _cfg_check(base_abs: int, body: bytes, start_depth: int = 0):
    """控制流级栈深传播：返回 ({外部跳转目标: 深度}, 问题列表)。"""
    ins = vm.decode_linear(body)
    by_off = {}
    for off, b in ins:
        by_off[off] = b
    n = len(body)
    depth = {}
    problems = []
    work = [(0, start_depth)]
    ends = {}
    while work:
        off, d = work.pop()
        while True:
            if off >= n:
                ends[off] = d
                break
            if off in depth:
                if depth[off] != d:
                    problems.append((off, depth[off], d))
                break
            if off not in by_off:
                problems.append((off, d, "not-boundary"))
                break
            depth[off] = d
            b = by_off[off]
            op = b[0]
            if op in (0x02, 0x03, 0x04, 0x05, 0x0B):
                dl = 1
            elif op in (0x01, 0x17, 0x2A, 0x36, 0x1D, 0x27, 0x1E, 0x20, 0x15):
                dl = -1
            elif op == 0x19:
                dl = -2
            elif op in (0x0F, 0x0D):
                dl = 1 - struct.unpack_from("<H", b, 5)[0]
            else:
                dl = 0
            nd = d + dl
            nxt = off + len(b)
            if op == 0x14:
                tgt = struct.unpack_from("<I", b, 1)[0]
                if base_abs <= tgt < base_abs + n:
                    off, d = tgt - base_abs, nd
                    continue
                ends[tgt] = nd
                break
            if op == 0x15:
                tgt = struct.unpack_from("<I", b, 1)[0]
                if base_abs <= tgt < base_abs + n:
                    work.append((tgt - base_abs, nd))
                else:
                    ends[tgt] = nd
                off, d = nxt, nd
                continue
            off, d = nxt, nd
    return ends, problems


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
        self.assertEqual(set(mod.pak_files()),
                         {XML_PAK_PATH, HEADER_XML_PATH, RIDER_XML_PAK_PATH,
                          CAREER_HEADER_XML_PATH, MULTI_HEADER_XML_PATH,
                          CONTRACT_XML_PATH})
        for path, blob in mod.pak_files().items():
            self.assertNotIn(b"\r\n", blob)  # 跨平台 LF 归一
        validate_header_xml(mod.header_text)
        validate_career_header_xml(mod.career_text)
        validate_multiplayer_header_xml(mod.multi_text)
        cr = validate_contract_xml(mod.contract_text)
        self.assertEqual(cr.tag, "sp_career_world_riders_contract")
        self.assertIn(f'WidgetName="_Button0" Name="{NEGO_BUTTON_NAME}"', mod.contract_text)
        self.assertIn('Name="ProposeButton"', mod.contract_text)
        with self.assertRaises(BuildError):
            validate_contract_xml(mod.contract_text.replace(
                f'Name="{NEGO_BUTTON_NAME}"', 'Name="Renamed"'))
        with self.assertRaises(BuildError):
            validate_contract_xml(mod.contract_text.replace(
                f'WidgetName="_Button0" Name="{NEGO_BUTTON_NAME}"',
                f'WidgetName="_Button1" Name="{NEGO_BUTTON_NAME}"'))
        for key, text in NEGO_TEXTS.items():
            self.assertTrue(text.strip(), key)
        self.assertEqual(len(NEGO_ENV_KEYS), len(set(NEGO_ENV_KEYS)))
        self.assertEqual(NEGO_CLICK_ID, 82)
        self.assertEqual(NEGO_PAGE_MODE, 2)
        self.assertIn(f'WidgetName="header_SubMenuButton" Name="{SUBMENU_WIDGET}"',
                      mod.career_text)
        self.assertIn(f'WidgetName="header_SubMenuButton" Name="{SUBMENU_WIDGET}"',
                      mod.multi_text)
        with self.assertRaises(BuildError):
            validate_multiplayer_header_xml(mod.multi_text.replace(
                f'Name="{SUBMENU_WIDGET}"', 'Name="Renamed"'))
        with self.assertRaises(BuildError):
            validate_multiplayer_header_xml(mod.multi_text.replace(
                'header-multiplayer', 'other-header'))
        with self.assertRaises(BuildError):
            validate_career_header_xml(mod.career_text.replace(
                f'Name="{SUBMENU_WIDGET}"', 'Name="Renamed"'))
        with self.assertRaises(BuildError):
            validate_career_header_xml(mod.career_text.replace(
                'WidgetName="header_SubMenuButton"', 'WidgetName="_Button0"'))
        rr = validate_rider_tab_xml(mod.rider_text)
        self.assertEqual(rr.tag, RIDER_XML_NAME)
        bad = mod.xml_text.replace('Name="Window_Group"', 'Name="Renamed"')
        with self.assertRaises(BuildError):
            validate_xml(bad)
        bad2 = mod.xml_text.replace('Font="bold_14"', 'Font="no_such_font"')
        with self.assertRaises(BuildError):
            validate_xml(bad2)
        bad3 = mod.header_text.replace(f'Name="{ENTRY_COMPONENT}"', 'Name="Renamed"')
        with self.assertRaises(BuildError):
            validate_header_xml(bad3)
        # 车手标签面板：缺 Caption / 按钮 / 字体未登记 / 根标签不符都要被拒
        cap_name = RIDER_CAPTIONS[0][0]
        with self.assertRaises(BuildError):
            validate_rider_tab_xml(mod.rider_text.replace(f'Name="{cap_name}"', 'Name="Renamed"'))
        with self.assertRaises(BuildError):
            validate_rider_tab_xml(mod.rider_text.replace('Font="regular_14"', 'Font="no_such_font"'))
        with self.assertRaises(BuildError):
            validate_rider_tab_xml(mod.rider_text.replace(RIDER_XML_NAME, "OtherRoot", 2))
        with self.assertRaises(BuildError):
            validate_rider_tab_xml(mod.rider_text.replace(f'Name="{RIDER_BUTTON_NAME}"', 'Name="OtherBtn"'))
        for name, tag, text in RIDER_CAPTIONS:
            self.assertIn(f'Name="{name}"', mod.rider_text)
            self.assertIn(f'Tag="{tag}"', mod.rider_text)
            self.assertTrue(text.strip())
        for btn_name in RIDER_BUTTON_NAMES:
            self.assertIn(f'WidgetName="_Button0" Name="{btn_name}"', mod.rider_text)
        self.assertIn(f'WidgetName="_Button0" Name="{PAGE_BUTTON_NAME}"', mod.xml_text)
        with self.assertRaises(BuildError):
            validate_xml(mod.xml_text.replace(f'Name="{PAGE_BUTTON_NAME}"', 'Name="OtherPageBtn"'))
        # v0.4.0/v0.5.0 动态文案表：键齐全
        for key in ("prefix_rider", "sep", "suffix_age", "prefix_id",
                    "prefix_season", "suffix_year", "prefix_age_begin",
                    "prefix_body", "unit_cm", "unit_kg", "prefix_team",
                    "line7_rider",
                    "nego_prefix", "nego_ready", "nego_cool", "nego_rep_sep",
                    "nego_none", "date_dash", "rel_sep", "line8_info",
                    "attr_prefix", "attr_plain", "attr_mountain", "attr_timetrial",
                    "attr_sprint", "attr_hill", "attr_potential", "line9_info",
                    "line1_info", "line2_info", "line3_info", "line4_info",
                    "line5_info", "line6_info", "line7_info",
                    "btn_rider", "btn_info", "btn_tab7", "btn_tab0", "btn_page",
                    "msg_select", "msg_display"):
            self.assertIn(key, RIDER_TEXTS)
            self.assertTrue(RIDER_TEXTS[key].strip())
        for key in ("page_hero_1", "page_detail_1", "page_title_1", "page_body_1",
                    "page_btn_overview", "page_btn_detail",
                    "season_prefix", "season_mid", "date_prefix", "date_mid1",
                    "date_mid2", "date_suffix", "wallet_prefix", "date_info",
                    "wallet_info", "msg_subpage",
                    "btn_jump_home", "btn_jump_infra", "btn_jump_sponsor",
                    "btn_jump_finance", "btn_jump_nation"):
            self.assertIn(key, PAGE_DETAIL_TEXTS)
            self.assertTrue(PAGE_DETAIL_TEXTS[key].strip())
        self.assertIn(f'Name="{PAGE_DATE_CAPTION}"', mod.xml_text)
        self.assertIn(f'Tag="{PAGE_DATE_TAG}"', mod.xml_text)
        # 控件 Name 不得重复（v0.8.0 踩过重复声明 JumpHomeButton 的坑）
        with self.assertRaises(BuildError):
            validate_xml(mod.xml_text.replace(
                '<Widget WidgetName="_Button0" Name="PCM26_JumpInfraButton">',
                '<Widget WidgetName="_Button0" Name="PCM26_JumpHomeButton">'))
        self.assertIn(f'Name="{PAGE_WALLET_CAPTION}"', mod.xml_text)
        self.assertIn(f'Tag="{PAGE_WALLET_TAG}"', mod.xml_text)
        for btn_name, _cid, _gslot, _key in PAGE_JUMP_BUTTONS:
            self.assertIn(f'WidgetName="_Button0" Name="{btn_name}"', mod.xml_text)
        # 5 个跨页跳转按钮 click id 78..82 + 目标全局槽来自 NewSubPage 分派表
        self.assertEqual([(c, g) for _n, c, g, _k in PAGE_JUMP_BUTTONS],
                         [(78, 12248), (79, 12263), (80, 12264), (81, 12268), (82, 12273)])
        self.assertIn(f'Name="{PAGE_DATE_CAPTION}"', mod.xml_text)
        self.assertEqual(RIDER_MODE_KEY, "pcm26_rider_mode")
        self.assertEqual(PAGE_MODE_KEY, "pcm26_page_mode")
        self.assertEqual(PAGE_CLICK_ID, 77)
        self.assertEqual(RIDER_CLICK_ID, 77)
        self.assertEqual(RIDER_CLICK_ID_TAB7, 78)
        self.assertEqual(RIDER_CLICK_ID_OVERVIEW, 79)
        self.assertEqual(RIDER_CLICK_ID_PAGE, 80)
        self.assertEqual(RIDER_ORIGINAL_TAB_CONTRACT, 7)
        self.assertEqual(RIDER_ORIGINAL_TAB_OVERVIEW, 0)
        self.assertEqual((RIDER_BUTTON2_NAME, RIDER_BUTTON3_NAME, RIDER_BUTTON4_NAME),
                         ("PCM26_RiderTabButton", "PCM26_RiderOverviewButton",
                          "PCM26_RiderPageButton"))
        self.assertEqual(CUSTOM_NAMES["PCM26_Hero_Caption"], "PCM26_Hero_Tag")
        self.assertIn("Cancel_Button", REQUIRED_NAMES)

    def test_hook_expectations_unique(self):
        code = self.image.code
        for off, expect_hex in SITES:
            b = bytes.fromhex(expect_hex)
            self.assertEqual(code[off:off + len(b)], b, hex(off))
            self.assertEqual(code.count(b), 1, f"钩子窗口不唯一: 0x{off:x}")

    def test_assemble_single_pak_with_three_xml_and_readonly_blocks(self):
        mod = NativeUIModule()
        ctx = self._build(mod)
        with tempfile.TemporaryDirectory() as tmp:
            meta = ctx.assemble(Path(tmp), module_list=["native_ui"],
                                extra_files=mod.pak_files())
            pak_path = Path(tmp) / meta["pak_name"]
            files = vm.read_overlay(pak_path)
            modified = (Path(tmp) / "pcm_cxe_chk.modified.bin").read_bytes()
        self.assertEqual(set(meta["extra_files"]),
                         {XML_PAK_PATH, HEADER_XML_PATH, RIDER_XML_PAK_PATH,
                          CAREER_HEADER_XML_PATH, MULTI_HEADER_XML_PATH,
                          CONTRACT_XML_PATH})
        self.assertEqual(set(files),
                         {DEFAULT_CDKE, XML_PAK_PATH, HEADER_XML_PATH, RIDER_XML_PAK_PATH,
                          CAREER_HEADER_XML_PATH, MULTI_HEADER_XML_PATH,
                          CONTRACT_XML_PATH})
        self.assertEqual(files[XML_PAK_PATH], mod.xml_text.encode("utf8"))
        self.assertEqual(files[HEADER_XML_PATH], mod.header_text.encode("utf8"))
        self.assertEqual(files[RIDER_XML_PAK_PATH], mod.rider_text.encode("utf8"))
        self.assertEqual(files[CAREER_HEADER_XML_PATH], mod.career_text.encode("utf8"))
        self.assertEqual(files[MULTI_HEADER_XML_PATH], mod.multi_text.encode("utf8"))
        self.assertEqual(files[CONTRACT_XML_PATH], mod.contract_text.encode("utf8"))
        self.assertEqual(set(meta["hooks"]), {"0x3ea1ce", "0x3ea335", "0x3ea9ae",
                                              "0x434ab8", "0x224183", "0x2242a9",
                                              "0x3b38ec", "0x3b5f0f", "0x3b1db4",
                                              "0x225ce3", "0x3f2d72",
                                              "0x3a2931", "0x3a3664", "0x21af24"})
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

        def block_bytes(name):
            entry = meta["blocks"][name]
            base = int(entry["base"], 16)
            return modified[vm.CODE_BASE + base:vm.CODE_BASE + base + entry["size"]]

        # xml_choice 命中本路由时压入自建 XML 名后跳回 0x224188
        choice = meta["blocks"]["native_ui/xml_choice"]
        cbody = block_bytes("native_ui/xml_choice")
        texts = {s["sid"]: s["text"] for s in meta["modules"][0]["strings"]}
        self.assertIn("PCM26RiderTab", texts.values())
        xml_sid = next(s for s, t in texts.items() if t == XML_NAME)
        self.assertIn(bytes([0x05]) + struct.pack("<I", xml_sid), cbody)
        self.assertIn(bytes([0x14]) + struct.pack("<I", 0x224188), cbody)
        self.assertEqual(len(cbody), choice["size"])

        # 所有新代码块只调用白名单 EXT；业务写调用仅在 ALLOWED_WRITES 登记的两处
        write_users = {}
        for name, entry in meta["blocks"].items():
            base = int(entry["base"], 16)
            body = modified[vm.CODE_BASE + base:vm.CODE_BASE + base + entry["size"]]
            for off, b in vm.decode_linear(body):
                if b[0] == 0x0F:
                    idx = struct.unpack_from("<I", b, 1)[0]
                    if idx in (205, 246, 248, 177):
                        write_users.setdefault(name, set()).add(idx)
                    else:
                        self.assertNotIn(idx, WRITE_EXTS, name)
                    self.assertIn(idx, READONLY_EXTS, (name, idx))
        self.assertEqual(write_users, ALLOWED_WRITES)

        # fill_captions：入口 [Title1_Caption 组件]（深度 1），退出仍为 1
        # （留给原版 0x2242C5 的 `01 pop` 消费 ReplaceLocalizationTag 的返回值）
        fbody = block_bytes("native_ui/fill_captions")
        f_ends, f_probs = _cfg_check(int(meta["blocks"]["native_ui/fill_captions"]["base"], 16),
                                     fbody, start_depth=1)
        self.assertEqual(f_probs, [])
        self.assertEqual(f_ends, {0x2242C5: 1, int(meta["trampolines"]["@trampoline/2242a9"]["base"], 16): 1})

        # 系统栏两个 wrap 块精确复刻原版数组读写/SetButtonBehavior 结构
        sb = block_bytes("native_ui/sys_entry_component")
        self.assertEqual(sb[:18], bytes.fromhex("0b01000000040100000405000000027f0000"))

        # 车手标签：GeneratePageRiders 追加块栈平衡，收起时 0 深度进蹦床
        abody = block_bytes("native_ui/rider_add_tab")
        self.assertEqual(_depths(abody), (0, 0))
        aops = [b[0] for _, b in vm.decode_linear(abody)]
        # 7 Caption + 4 按钮文案 + 4 次行为绑定查找；外加 BuildComponent、env 归零(2)、Gui_Post(1)
        n_btn = len(RIDER_BUTTON_NAMES)
        self.assertEqual(n_btn, 4)
        self.assertEqual(aops.count(0x0F),
                         1 + len(RIDER_CAPTIONS) * 2 + n_btn * 2 + n_btn + 2 + 1)
        a_ext = [struct.unpack_from("<I", b, 1)[0] for _, b in vm.decode_linear(abody)
                 if b[0] == 0x0F]
        self.assertEqual(a_ext[0], EXT_BUILD_COMPONENT)
        self.assertEqual(a_ext[-1], 490)
        # AddStrTab 投递前 5 个压栈：host / msg / caption / comp / key
        self.assertEqual(a_ext.count(371), len(RIDER_CAPTIONS) + n_btn * 2)
        self.assertEqual(a_ext.count(332), len(RIDER_CAPTIONS) + n_btn)
        # v0.4.0/v0.5.0：4 个按钮各自 SetButtonBehavior
        a_icall = [struct.unpack_from("<I", b, 1)[0] for _, b in vm.decode_linear(abody)
                   if b[0] == 0x0D]
        self.assertEqual(a_icall, [0x1B3FD1] * n_btn)
        # 4 个自建 click id 均已进代码块
        for cid in (RIDER_CLICK_ID, RIDER_CLICK_ID_TAB7,
                    RIDER_CLICK_ID_OVERVIEW, RIDER_CLICK_ID_PAGE):
            self.assertIn(bytes([0x04]) + struct.pack("<I", cid), abody)
        # 末尾自动链尾跳转 + 在块内不跳回任何钩子入口
        self.assertEqual(struct.unpack_from("<I", abody, len(abody) - 4)[0],
                         int(meta["trampolines"]["@trampoline/3b38ec"]["base"], 16))

        # OnSelectTab 分支块：栈平衡；拦截 index 8 后跳到原函数收尾
        sbody = block_bytes("native_ui/rider_select_tab")
        s_ends, s_probs = _cfg_check(
            int(meta["blocks"]["native_ui/rider_select_tab"]["base"], 16), sbody)
        self.assertEqual(s_probs, [])
        self.assertEqual(set(s_ends.values()), {0})
        self.assertIn(bytes([0x04]) + struct.pack("<I", RIDER_TAB_INDEX) + b"\x02\x7f\x00\x00",
                      sbody)
        self.assertIn(bytes([0x14]) + struct.pack("<I", RET_RIDER_SELECT), sbody)
        s_ext = [struct.unpack_from("<I", b, 1)[0] for _, b in vm.decode_linear(sbody)
                 if b[0] == 0x0F]
        # 必须先 GetThis → slot[1] 再 GetData，否则 slot[1] 未初始化会 Crash CyaScript
        self.assertEqual(s_ext[:4], [EXT_GET_THIS, EXT_GET_DATA, 520, 52])
        # 两种模式各 9 Caption + 1 按钮 → 20 组 ComponentFind/ReplaceLocalizationTag
        self.assertEqual(s_ext.count(371), 20)
        self.assertEqual(s_ext.count(332), 20)
        # v0.12.0 第 8 行谈判状态：读冷却键（218/236/239）+ 信誉键；日期比较/解码 1234/1242/1243/1244
        for ext_id in (236, 239, 1234, 1242, 1243, 1244):
            self.assertIn(ext_id, s_ext)
        # v0.13.0 第 9 行关键属性：五维 Join_iGet + 潜力 Join_fGet(240)→ftoi(44)
        for ext_id in (218, 239, 240, 44):
            self.assertIn(ext_id, s_ext)
        for col in (0xB22, 0xB25, 0xB2E, 0xB34, 0xB43, 0xBA1):
            self.assertIn(bytes([0x04]) + struct.pack("<I", col) + b"\x02\x7f\x00\x00", sbody)
        s_icall = [struct.unpack_from("<I", b, 1)[0] for _, b in vm.decode_linear(sbody)
                   if b[0] == 0x0D]
        # 车手页分支：姓名 + 年龄 + 年初年龄 + 下赛季车队（说明页分支无取数）
        self.assertEqual(s_icall, [0x99270, 0x9B58E, 0x8A5A6, 0x8A174])
        # 动态文案字面量已进字符串槽
        for key in ("prefix_rider", "suffix_age", "prefix_id", "prefix_age_begin",
                    "prefix_team", "btn_rider", "btn_info",
                    "btn_tab7", "btn_tab0", "btn_page", "msg_display",
                    "nego_prefix", "nego_ready", "nego_cool", "nego_rep_sep",
                    "nego_none", "date_dash", "rel_sep",
                    "attr_prefix", "attr_plain", "attr_mountain", "attr_timetrial",
                    "attr_sprint", "attr_hill", "attr_potential"):
            self.assertIn(RIDER_TEXTS[key], texts.values())

        # TabRiders_OnClickId 分支块：id 77..80；78/79 投 SelectTab(7/0)；80 投 DisplayDialBox
        cbody2 = block_bytes("native_ui/rider_click")
        self.assertEqual(_depths(cbody2), (0, 0))
        for cid in (RIDER_CLICK_ID, RIDER_CLICK_ID_TAB7,
                    RIDER_CLICK_ID_OVERVIEW, RIDER_CLICK_ID_PAGE):
            self.assertIn(bytes([0x04]) + struct.pack("<I", cid) + b"\x02\x7f\x00\x00",
                          cbody2)
        for idx in (RIDER_TAB_INDEX, RIDER_ORIGINAL_TAB_CONTRACT,
                    RIDER_ORIGINAL_TAB_OVERVIEW):
            self.assertIn(bytes([0x04]) + struct.pack("<I", idx) + b"\x02\x7f\x00\x00",
                          cbody2)
        self.assertIn(bytes([0x14]) + struct.pack("<I", RET_RIDER_CLICK), cbody2)
        c_ext = [struct.unpack_from("<I", b, 1)[0] for _, b in vm.decode_linear(cbody2)
                 if b[0] == 0x0F]
        self.assertEqual(c_ext, [EXT_GET_THIS, EXT_GET_DATA, 520, 52, 50, 519, 50, 519, 490,
                                 EXT_GET_THIS, EXT_GET_DATA, 490,
                                 EXT_GET_THIS, EXT_GET_DATA, 490,
                                 50, 519, 490])   # v0.9.0：开页前把 page_mode 归 0
        c_icall = [struct.unpack_from("<I", b, 1)[0] for _, b in vm.decode_linear(cbody2)
                   if b[0] == 0x0D]
        self.assertEqual(c_icall, [0x43AD56])
        self.assertEqual(struct.unpack_from("<I", cbody2, len(cbody2) - 4)[0],
                         int(meta["trampolines"]["@trampoline/3b1db4"]["base"], 16))

        # OptionMenu_OnClickId 分支块：独立页 id 77 切换模式并重填 4 Caption
        pbody = block_bytes("native_ui/page_click")
        p_ends, p_probs = _cfg_check(int(meta["blocks"]["native_ui/page_click"]["base"], 16), pbody)
        self.assertEqual(p_probs, [])
        self.assertEqual(set(p_ends.values()), {0})
        self.assertIn(RET_PAGE_CLICK, p_ends)
        self.assertIn(bytes([0x04]) + struct.pack("<I", PAGE_CLICK_ID) + b"\x02\x7f\x00\x00",
                      pbody)
        self.assertIn(bytes([0x14]) + struct.pack("<I", RET_PAGE_CLICK), pbody)
        p_ext = [struct.unpack_from("<I", b, 1)[0] for _, b in vm.decode_linear(pbody)
                 if b[0] == 0x0F]
        self.assertEqual(p_ext[:2], [520, 52])   # 入口先读 page_mode env
        self.assertIn(519, p_ext)                # 谈判桌各动作写回 env
        # v0.9.1 签约落盘：5 次 Join（查行/4 列写）、1 次 Join_iFind、4 次 Join_iSet、1 次当前日期；
        # v0.10.0 持久化：自检写路径（查行 1 + szSet 1 + iSet 1 = 3 次 Join、1 次 szFind）；
        # v0.14.0：账本（rel / deals / busts）+ 原生报价行同步（0xA0C 耐心累加、0xA03 5/8）
        # 写 8 处 = 自检 1 + 谈崩 rep/rel/busts/cd 4 + 签约 rep/rel/deals 3
        self.assertEqual(p_ext.count(218), 80)
        self.assertEqual(p_ext.count(235), 2)    # 找报价行：签约落盘 + 提交前 ensure
        self.assertEqual(p_ext.count(236), 31)
        self.assertEqual(p_ext.count(239), 24)   # 键值读 + 状态/耐心直读
        self.assertEqual(p_ext.count(246), 15)   # 键值写 8 + 签约 4 列写 + 状态写 2 + 耐心写 1 附近
        self.assertEqual(p_ext.count(248), 8)
        self.assertEqual(p_ext.count(205), 8)
        self.assertEqual(p_ext.count(1234), 2)   # 签约日期 + 冷却 AddDay 的今日
        self.assertEqual(p_ext.count(1241), 1)   # DateYMD_AddDay：冷却到期日 today+21
        self.assertEqual(p_ext.count(177), 12)   # 8 处键值写同步 + 状态写 2 + 提交同步 1 + 签约落盘 1
        p_icall = [struct.unpack_from("<I", b, 1)[0] for _, b in vm.decode_linear(pbody)
                   if b[0] == 0x0D]
        self.assertEqual(p_icall.count(0x3A5BEC), 2)   # AcquireOfferId：首提交建行 + 签约兜底
        self.assertEqual(p_icall.count(0x3A593E), 2)   # SetOfferStatus 5 → 4（原生 SignContract）
        self.assertIn(bytes([0x04]) + struct.pack("<I", 5) + b"\x02\x7f\x00\x00", pbody)
        self.assertIn(bytes([0x04]) + struct.pack("<I", 4) + b"\x02\x7f\x00\x00", pbody)
        # 报价行列号与原生 OnPropose 对齐：0xA04 工资 / 0xA05 年限 / 0xA0D 角色 / 0xA08 日期 / 0xA0C 耐心
        for col in (0xA04, 0xA05, 0xA0D, 0xA08, DB_COL_OFFER_PATIENCE):
            self.assertIn(bytes([0x04]) + struct.pack("<I", col) + b"\x02\x7f\x00\x00", pbody)
        # v0.14.0 原生状态同步：0xA03 写 5（对方接受）/ 8（破裂）
        for st in (OFFER_STATUS_ACCEPTED, OFFER_STATUS_BREACH):
            self.assertIn(bytes([0x04]) + struct.pack("<I", st) + b"\x02\x7f\x00\x00", pbody)
        # 0xA01 只作为 Join_iFind 的查找列出现（v0.14.0：签约落盘 + 提交前 ensure 两处），不直接改写户籍列
        self.assertEqual(pbody.count(bytes([0x04]) + struct.pack("<I", 0xA01) + b"\x02\x7f\x00\x00"), 2)
        # 工具台 / 细节 / 谈判桌三条渲染路径都在：ComponentFind / Replace 计数放宽为范围
        self.assertGreaterEqual(p_ext.count(371), 26)
        self.assertGreaterEqual(p_ext.count(332), 26)
        for _bn, click_id, gslot, _key in PAGE_JUMP_BUTTONS:
            self.assertIn(bytes([0x04]) + struct.pack("<I", click_id) + b"\x02\x7f\x00\x00",
                          pbody)
            self.assertIn(bytes([0x02]) + struct.pack("<I", gslot) + b"\x04\x00\x00\x00",
                          pbody)
        self.assertIn(PAGE_DETAIL_TEXTS["msg_subpage"], texts.values())
        self.assertEqual(struct.unpack_from("<I", pbody, len(pbody) - 4)[0],
                         int(meta["trampolines"]["@trampoline/225ce3"]["base"], 16))
        for key in ("page_hero_1", "page_detail_1", "page_title_1", "page_body_1",
                    "page_btn_overview", "page_btn_detail",
                    "season_prefix", "season_mid", "date_prefix", "date_mid1",
                    "date_mid2", "date_suffix", "wallet_prefix", "date_info",
                    "wallet_info"):
            self.assertIn(PAGE_DETAIL_TEXTS[key], texts.values())
        # fill_captions 动态读取赛季/我的车队/日期/余额，并绑定 1+5 个按钮行为
        f_ext = [struct.unpack_from("<I", b, 1)[0] for _, b in vm.decode_linear(fbody)
                 if b[0] == 0x0F]
        for ext_id in (1235, 1236, 1237):
            self.assertIn(ext_id, f_ext)
        f_icall = [struct.unpack_from("<I", b, 1)[0] for _, b in vm.decode_linear(fbody)
                   if b[0] == 0x0D]
        self.assertEqual(f_icall.count(0x1B3FD1), 14)   # 工具台 6+自检 1 + 谈判桌 6+自检 1
        self.assertEqual(f_icall.count(0x8AA91), 3)
        self.assertEqual(f_icall.count(0x211E3F), 1)
        self.assertEqual(f_icall.count(0x2C8A19), 1)
        self.assertEqual(f_icall.count(0x99270), 1)    # 谈判桌：GetCyclistFullName
        self.assertEqual(f_icall.count(0x9B58E), 1)    # 谈判桌：GetComputedAge
        self.assertEqual(f_icall.count(0x3A6CF4), 1)   # 谈判桌：GetContractRoleName
        # 非生涯上下文守卫：if_ge(GetMySeasonTeamId(), 1) 与 GLOBAL[10972]==0 守卫
        self.assertIn(bytes([0x02]) + struct.pack("<I", 10972) + b"\x04\x00\x00\x00", fbody)
        self.assertIn(PAGE_DETAIL_TEXTS["no_team"], texts.values())
        self.assertIn(PAGE_DETAIL_TEXTS["no_wallet"], texts.values())

        # 生涯页子导航入口块：查找 XML 里声明的 PCM26_SubEntry → 写文案 → 绑到 SystemBar
        hbody = block_bytes("native_ui/header_submenu_entry")
        self.assertEqual(_depths(hbody), (0, 0))
        h_ext = [struct.unpack_from("<I", b, 1)[0] for _, b in vm.decode_linear(hbody)
                 if b[0] == 0x0F]
        self.assertEqual(h_ext, [371, 332, 490, 371])
        h_icall = [struct.unpack_from("<I", b, 1)[0] for _, b in vm.decode_linear(hbody)
                   if b[0] == 0x0D]
        self.assertEqual(h_icall, [0x1B3FD1])
        self.assertIn(bytes([0x04]) + struct.pack("<I", SUBMENU_CLICK_ID) + b"\x02\x7f\x00\x00",
                      hbody)
        # 非生涯头部（找不到 Widget）时直接跳链尾，不对空组件调方法
        self.assertIn(bytes([0x15]), hbody)
        for val in (SUBMENU_WIDGET, SUBMENU_SYSTEMBAR, SUBMENU_LABEL, "ButtonFitToText"):
            self.assertIn(val, texts.values())
        self.assertEqual(struct.unpack_from("<I", hbody, len(hbody) - 4)[0],
                         int(meta["trampolines"]["@trampoline/3f2d72"]["base"], 16))

        # 合同面板绑定块：找 PCM26_NegoButton → 绑 click 82 → 写按钮文案
        cbind_body = block_bytes("native_ui/contract_nego_bind")
        cb_ends, cb_probs = _cfg_check(
            int(meta["blocks"]["native_ui/contract_nego_bind"]["base"], 16), cbind_body)
        self.assertEqual(cb_probs, [])
        self.assertEqual(set(cb_ends.values()), {0})
        cb_ext = [struct.unpack_from("<I", b, 1)[0] for _, b in vm.decode_linear(cbind_body)
                  if b[0] == 0x0F]
        self.assertEqual(cb_ext, [371, 371, 371, 332])
        cb_icall = [struct.unpack_from("<I", b, 1)[0] for _, b in vm.decode_linear(cbind_body)
                    if b[0] == 0x0D]
        self.assertEqual(cb_icall, [0x1B3FD1])
        self.assertIn(bytes([0x04]) + struct.pack("<I", NEGO_CLICK_ID) + b"\x02\x7f\x00\x00",
                      cbind_body)
        self.assertEqual(struct.unpack_from("<I", cbind_body, len(cbind_body) - 4)[0],
                         int(meta["trampolines"]["@trampoline/3a2931"]["base"], 16))

        # 合同面板点击块：id 82 → 写谈判态 env → 弹 0x7FFE 独立页 → 跳原函数收尾
        cclick_body = block_bytes("native_ui/contract_nego_click")
        cc_ends, cc_probs = _cfg_check(
            int(meta["blocks"]["native_ui/contract_nego_click"]["base"], 16), cclick_body)
        self.assertEqual(cc_probs, [])
        self.assertEqual(set(cc_ends.values()), {0})
        self.assertIn(RET_CONTRACT_CLICK, cc_ends)
        cc_ext = [struct.unpack_from("<I", b, 1)[0] for _, b in vm.decode_linear(cclick_body)
                  if b[0] == 0x0F]
        self.assertIn(990, cc_ext)      # 工资诉求
        self.assertIn(802, cc_ext)      # 耐心
        self.assertIn(490, cc_ext)      # Gui_Post DisplayDialBox
        # v0.9.2 P0 重复签约拦截：Join(0xA01) + Join_iFind + Join(0xA03) + Join_iGet，
        # 命中 status=4 时把按钮文案改成「该车手已签约」并直接返回，不弹谈判桌；
        # v0.11.0 信誉/冷却：+2 读（冷却到期日键 + 信誉键）→ 218=6、236=2、239=3；
        # 冷却拦截分支多 1 次 ComponentFind + ReplaceLocalizationTag（371/332 各 3），
        # 日期比较 1234（到期日 AddDay 结果存在 slot[0]，静态文案槽「谈判冷却中」）
        # v0.14.0：emit_rep_adjust_tries 增读车手关系键（PCM26_rel_<rider>）→ 218=8、236=3、239=4
        self.assertEqual(cc_ext.count(218), 8)
        self.assertEqual(cc_ext.count(235), 1)
        self.assertEqual(cc_ext.count(236), 3)
        self.assertEqual(cc_ext.count(239), 4)
        self.assertEqual(cc_ext.count(371), 3)
        self.assertEqual(cc_ext.count(332), 3)
        self.assertEqual(cc_ext.count(1234), 1)
        self.assertIn(NEGO_TEXTS["nego_cool_hint"], texts.values())
        for col in (DB_COL_OFFER_CYCLIST, DB_COL_OFFER_STATUS):
            self.assertIn(bytes([0x04]) + struct.pack("<I", col) + b"\x02\x7f\x00\x00",
                          cclick_body)
        self.assertIn(bytes([0x04]) + struct.pack("<I", 4) + b"\x02\x7f\x00\x00",
                      cclick_body)
        self.assertIn(NEGO_BUTTON_SIGNED_LABEL, texts.values())
        cc_icall = [struct.unpack_from("<I", b, 1)[0] for _, b in vm.decode_linear(cclick_body)
                    if b[0] == 0x0D]
        self.assertEqual(cc_icall, [0x43AD56])   # GetCurrentPage
        self.assertIn(bytes([0x04]) + struct.pack("<I", NEGO_CLICK_ID) + b"\x02\x7f\x00\x00",
                      cclick_body)
        self.assertIn(bytes([0x14]) + struct.pack("<I", RET_CONTRACT_CLICK), cclick_body)
        self.assertEqual(struct.unpack_from("<I", cclick_body, len(cclick_body) - 4)[0],
                         int(meta["trampolines"]["@trampoline/3a3664"]["base"], 16))
        # 谈判文案 / env 键字面量进字符串槽
        for key in ("nego_title", "nego_msg0", "nego_msg1", "nego_msg2", "nego_msg3",
                    "nego_msg4", "nego_msg5", "nego_signed_hint", "btn_submit",
                    "btn_sign", "btn_signed",
                    "btn_wage_down", "btn_wage_up",
                    "btn_years_down", "btn_years_up", "btn_role_next",
                    "rep_label", "nego_cool_hint",
                    "deals_label", "busts_label"):
            self.assertIn(NEGO_TEXTS[key], texts.values())
        for key in NEGO_ENV_KEYS:
            self.assertIn(key, texts.values())

        # v0.10.0 自有持久化：独立页三处渲染都读 GAM_procyclist_data 键值行
        for block_name in ("native_ui/fill_captions", "native_ui/page_click"):
            body = block_bytes(block_name)
            exts = [struct.unpack_from("<I", b, 1)[0] for _, b in vm.decode_linear(body)
                    if b[0] == 0x0F]
            self.assertIn(236, exts, block_name)   # Join_szFind
            self.assertIn(239, exts, block_name)   # Join_iGet
        for key in (PERSIST_KEY_DAY_TURNS, PERSIST_KEY_NEGO_REP, PERSIST_KEY_NEGO_CD_PREFIX,
                    PERSIST_KEY_NEGO_DEALS, PERSIST_KEY_NEGO_BUSTS, PERSIST_KEY_REL_PREFIX,
                    PERSIST_PREFIX, *PERSIST_ENV_KEYS,
                    "PCM26_Persist_Caption", "PCM26_Persist_Tag"):
            self.assertIn(key, texts.values())
        self.assertIn('Name="PCM26_Persist_Caption"', mod.xml_text)
        self.assertIn('Tag="PCM26_Persist_Tag"', mod.xml_text)
        self.assertIn(f'WidgetName="_Button0" Name="{PAGE_PERSIST_BUTTON}"', mod.xml_text)
        self.assertEqual(PAGE_PERSIST_CLICK_ID, 83)
        self.assertIn(PAGE_PERSIST_BTN_TEXT, texts.values())
        self.assertIn(bytes([0x04]) + struct.pack("<I", PAGE_PERSIST_CLICK_ID) + b"\x02\x7f\x00\x00",
                      block_bytes("native_ui/page_click"))

        # 日推进事件钩子：EXT 915 之后、SaveDatabase 之前；栈平衡，写自有键值表并同步
        dbody = block_bytes("native_ui/day_turn_persist")
        d_ends, d_probs = _cfg_check(
            int(meta["blocks"]["native_ui/day_turn_persist"]["base"], 16), dbody)
        self.assertEqual(d_probs, [])
        self.assertEqual(set(d_ends.values()), {0})
        for ext_id in (236, 205, 248, 246, 239, 177, 519, 520, 50, 52):
            self.assertIn(ext_id, [struct.unpack_from("<I", b, 1)[0]
                                   for _, b in vm.decode_linear(dbody) if b[0] == 0x0F])
        for col in (PERSIST_TABLE, PERSIST_COL_KEY, PERSIST_COL_VALUE):
            self.assertIn(bytes([0x04]) + struct.pack("<I", col) + b"\x02\x7f\x00\x00",
                          dbody)
        self.assertEqual(struct.unpack_from("<I", dbody, len(dbody) - 4)[0],
                         int(meta["trampolines"]["@trampoline/21af24"]["base"], 16))

        # 系统栏入口点击块同时识别 id 5 与子导航 id 81
        mbody = block_bytes("native_ui/menu_entry_click")
        self.assertEqual(_depths(mbody), (0, 0))
        self.assertIn(bytes([0x04]) + struct.pack("<I", SUBMENU_CLICK_ID) + b"\x02\x7f\x00\x00",
                      mbody)

        # 独立入口常量与系统栏按钮一致
        self.assertEqual(ENTRY_CLICK_ID, 5)
        self.assertGreater(OUR_DIALBOX_ID, 0x7000)
        self.assertEqual(ENTRY_COMPONENT, "PCM26_Entry")
        self.assertEqual(RIDER_TAB_INDEX, 8)

    def test_no_duplicate_asm_labels(self):
        """同一代码块内不得有同名标签：Asm.label 会覆盖，导致前一次展开的 jmp 落到后一份副本。"""
        seen = []
        orig = vm.Asm.label

        def label(self, name):
            if name in self.labels:
                seen.append(name)
            return orig(self, name)

        vm.Asm.label = label
        try:
            self._build(NativeUIModule())
        finally:
            vm.Asm.label = orig
        self.assertEqual(seen, [])

    def test_default_build_has_no_xml(self):
        ctx = Context(self.image)
        with tempfile.TemporaryDirectory() as tmp:
            meta = ctx.assemble(Path(tmp), module_list=["challenge", "nego"])
            files = vm.read_overlay(Path(tmp) / meta["pak_name"])
        self.assertEqual(set(files), {DEFAULT_CDKE})


if __name__ == "__main__":
    unittest.main()
