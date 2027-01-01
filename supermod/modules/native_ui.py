"""独立新菜单入口 + 原生 GUI 页面模块（显式启用，默认不装入）。

全部沿用游戏自己的原生实现，不改 DLL、不注册新 C++ 控件类、不写业务数据：

1. 覆写 `PCM/Content/Gui/Components/header_System.xml`，在系统栏新增原生
   `PCM26_Entry` 按钮（原版仅用 click id 0..4 与组件数组 0..4，5 空闲）。
2. `NewSystemHeader` 把 `PCM26_Entry` 登记到数组 5 并设置 click id 5；
   `MainMenuButtons_OnClickId` 识别 id 5 后以独立 dialbox 常量
   `0x7FFE` 投递原生 `DisplayDialBox` 消息。原版设置按钮（id 1）不变。
3. `NewDialbox` 拦截 `0x7FFE`，置私有 env 路由标记后调用原版
   `NewDialbox_OptionMenu`；该函数内按路由标记选择我们自己的
   `PCM26NativePage.xml`（原版仍为 `ho_option`），并填充自定义 Caption。
4. 页面由原生 `BuildComponentFromFile` → `SetInterface(root, 879)` →
   `cOptionMenu` → `Create_Popup_Background` 与原生默认/取消/保存按钮构建；
   隐藏 `Window_Group` 以区别于原版设置页的 5 个标签页。
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

from .. import vm_asm as vm
from ..core import BuildError, Module

XML_NAME = "PCM26NativePage"
XML_PAK_PATH = f"PCM/Content/Gui/Components/{XML_NAME}.xml"
XML_SOURCE = Path(__file__).resolve().parents[1] / "assets" / f"{XML_NAME}.xml"

HEADER_XML_PATH = "PCM/Content/Gui/Components/header_System.xml"
HEADER_SOURCE = Path(__file__).resolve().parents[1] / "assets" / "header_System.xml"
ENTRY_COMPONENT = "PCM26_Entry"
ENTRY_CLICK_ID = 5
ENTRY_ARRAY_INDEX = 5
OUR_DIALBOX_ID = 0x7FFE
ROUTE_KEY = "pcm26_native_route"

# 已校验的 CHK 常量（Build 27476508，SHA-256 3a5c8b49…）
EXT_COMPONENT_FIND = 371
EXT_REPLACE_LOCALIZATION_TAG = 332
EXT_SET_COMPONENT_VISUAL_STATE = 344
EXT_GUI_POST = 490
ICALL_SET_BUTTON_BEHAVIOR = 0x1B3FD1
ICALL_NEW_DIALBOX_OPTION_MENU = 0x224163
STR_HO_OPTION = 11049            # 'ho_option'
STR_WINDOW_GROUP = 3266          # 'Window_Group'
HIDDEN_STATE = "PCM26Hidden"

# 钩子位点（原字节在 27476508 Chk 中核对；见 native-ui/README.md）
SITE_SYS_COMP = (0x3EA1CE, "0b01000000040100000402000000027f00002702000000000401000005284100000f73010000020019")
SITE_SYS_BTN = (0x3EA335, "48180000000200000000040100000b01000000040100000402000000027f0000271b")
SITE_MENU_CLICK = (0x3EA9AE, "02000000000401000002052f0000040000002a15f8a93e00")
SITE_NEW_DIALBOX = (0x434AB8, "0200000000040100000210300000040000002a15f94a43000b0300000004010000")
SITE_XML_CHOICE = (0x224183, "05292b0000")
SITE_TITLE_CAPTIONS = (0x2242A9, "052c2b00000233160000040000000f0e02000001000f4c0100000300")

# 返回/继续地址
RET_MENU_CLICK = 0x3EAC92
RET_NEW_DIALBOX = 0x4355A2
RET_XML_CHOICE = 0x224188
RET_TITLE_CAPTIONS = 0x2242C5

# XML 节点与属性白名单（取自原版组件模板）
ALLOWED_TAGS = {
    XML_NAME, "Gui_CComponent", "Gui_CBitmap", "Gui_CCaption", "Widget",
    "Size", "Position", "Children", "States", "State", "TextColor", "Sprite",
}
ALLOWED_FONTS = {"light_22", "regular_14", "bold_14"}
ALLOWED_COLORS = {"White Light", "White Main", "White Secondary", "Black Dark", "Black Main", "LightYellow Dark"}
ALLOWED_SPRITES = {
    "white", "separator-1px-header", "icon-premenu-settings",
    "btn-system-preferences-n", "btn-system-preferences-h",
    "btn-system-preferences-p", "btn-system-preferences-d",
}
REQUIRED_NAMES = {"Title1_Caption", "Window_Group", "Default_Button", "Cancel_Button", "Save_Button"}
CUSTOM_NAMES = {
    "PCM26_Hero_Caption": "PCM26_Hero_Tag",
    "PCM26_Detail_Caption": "PCM26_Detail_Tag",
    "PCM26_Title_Caption": "PCM26_Title_Tag",
    "PCM26_Body_Caption": "PCM26_Body_Tag",
}


def validate_xml(text: str) -> ET.Element:
    """静态校验自建 XML 是否符合原版 GUI 描述约定。"""
    root = ET.fromstring(text)
    if root.tag != XML_NAME:
        raise BuildError(f"XML 根标签应为 {XML_NAME}: {root.tag}")
    comp = root.find("Gui_CComponent")
    if comp is None:
        raise BuildError("缺少根 Gui_CComponent")
    size = comp.find("Size")
    if size is None or not size.attrib or "X" not in size.attrib or "Y" not in size.attrib:
        raise BuildError("根组件缺少 Size X/Y")
    children = comp.find("Children")
    if children is None:
        raise BuildError("根组件缺少 Children")
    names = set()
    tags = set()
    for node in root.iter():
        if node.tag not in ALLOWED_TAGS:
            raise BuildError(f"未登记 XML 节点: {node.tag}")
        if "Name" in node.attrib:
            names.add(node.attrib["Name"])
        if "Tag" in node.attrib:
            tags.add(node.attrib["Tag"])
        if "Font" in node.attrib and node.attrib["Font"] not in ALLOWED_FONTS:
            raise BuildError(f"未登记字体: {node.attrib['Font']}")
        if "ChartColor" in node.attrib and node.attrib["ChartColor"] not in ALLOWED_COLORS:
            raise BuildError(f"未登记颜色: {node.attrib['ChartColor']}")
        if "SpriteName" in node.attrib and node.attrib["SpriteName"] not in ALLOWED_SPRITES:
            raise BuildError(f"未登记精灵: {node.attrib['SpriteName']}")
    missing = REQUIRED_NAMES - names
    if missing:
        raise BuildError(f"原生接口 879 必需的命名子节点缺失: {sorted(missing)}")
    for name, tag in CUSTOM_NAMES.items():
        if name not in names or tag not in tags:
            raise BuildError(f"自定义控件 {name}/{tag} 不完整")
    return root


def validate_header_xml(text: str) -> ET.Element:
    """校验覆写的系统栏 XML：保留原版 5 个按钮，新增独立入口。"""
    root = ET.fromstring(text)
    if root.tag != "header_System":
        raise BuildError(f"系统栏 XML 根标签应为 header_System: {root.tag}")
    names = {n.attrib["Name"] for n in root.iter() if "Name" in n.attrib}
    required = {"Home", "GameConfig", "Settings", "Help", "Quit", ENTRY_COMPONENT}
    if not required <= names:
        raise BuildError(f"系统栏缺少必需按钮: {sorted(required - names)}")
    return root


class NativeUIModule(Module):
    id = "native_ui"
    version = "0.2.0"

    def __init__(self):
        # 统一 LF，避免 Windows 检出 CRLF 导致 pak 内容哈希漂移
        self.xml_text = XML_SOURCE.read_text("utf8").replace("\r\n", "\n")
        self.header_text = HEADER_SOURCE.read_text("utf8").replace("\r\n", "\n")
        validate_xml(self.xml_text)
        validate_header_xml(self.header_text)

    def pak_files(self) -> dict[str, bytes]:
        return {
            XML_PAK_PATH: self.xml_text.encode("utf8"),
            HEADER_XML_PATH: self.header_text.encode("utf8"),
        }

    def build(self, ctx):
        (xml_sid, entry_sid, route_sid, title_text,
         hero_name, hero_tag, hero_text,
         detail_name, detail_tag, detail_text,
         bottom_name, bottom_tag, bottom_text,
         body_name, body_tag, body_text,
         window_sid, hidden_sid) = ctx.alloc_pool(18)
        ctx.set_text(xml_sid, XML_NAME)
        ctx.set_text(entry_sid, ENTRY_COMPONENT)
        ctx.set_text(route_sid, ROUTE_KEY)
        ctx.set_text(title_text, "PCM26 原生独立页")
        ctx.set_text(hero_name, "PCM26_Hero_Caption")
        ctx.set_text(hero_tag, "PCM26_Hero_Tag")
        ctx.set_text(hero_text, "独立菜单入口 · 独立 dialbox · 不占用原版设置页")
        ctx.set_text(detail_name, "PCM26_Detail_Caption")
        ctx.set_text(detail_tag, "PCM26_Detail_Tag")
        ctx.set_text(detail_text, "由系统栏新增原生按钮触发，沿用 Gui_CManager 与 BuildComponentFromFile 构建")
        ctx.set_text(bottom_name, "PCM26_Title_Caption")
        ctx.set_text(bottom_tag, "PCM26_Title_Tag")
        ctx.set_text(bottom_text, "PCM26 原生页面 · 独立入口已接通")
        ctx.set_text(body_name, "PCM26_Body_Caption")
        ctx.set_text(body_tag, "PCM26_Body_Tag")
        ctx.set_text(body_text, "Gui_CManager + cOptionMenu 原生接口，独立 dialbox 只读展示")
        ctx.set_text(window_sid, "Window_Group")
        ctx.set_text(hidden_sid, HIDDEN_STATE)

        captions = (
            (hero_name, hero_tag, hero_text),
            (detail_name, detail_tag, detail_text),
            (bottom_name, bottom_tag, bottom_text),
            (body_name, body_tag, body_text),
        )

        # 1) NewSystemHeader: 注册 PCM26_Entry 到数组 5，click id 5
        comp = ctx.block("sys_entry_component")
        comp.frame(1)
        comp.imm(ENTRY_ARRAY_INDEX)
        comp.raw(b"\x27")
        comp.val(0)
        comp.string(entry_sid)
        comp.call(EXT_COMPONENT_FIND, 2)
        comp.raw(b"\x19")
        ctx.handler(ctx.hook_site(SITE_SYS_COMP[0], SITE_SYS_COMP[1], kind="wrap"), comp)

        btn = ctx.block("sys_entry_behavior")
        btn.val(0)
        btn.frame(1)
        btn.imm(ENTRY_ARRAY_INDEX)
        btn.raw(b"\x27\x1b")
        btn.imm(ENTRY_CLICK_ID)
        btn.icall(ICALL_SET_BUTTON_BEHAVIOR, 3)
        btn.pop()
        ctx.handler(ctx.hook_site(SITE_SYS_BTN[0], SITE_SYS_BTN[1], kind="wrap"), btn)

        # 2) MainMenuButtons_OnClickId: id 5 → DisplayDialBox(page, 0x7FFE)
        #    非本模块路径自然落入 wrap 链尾蹦床，重放原 24 字节（绝不跳回被覆写的钩子入口）
        click = ctx.block("menu_entry_click")
        vm.if_eq(click, lambda a: a.val(0), ENTRY_CLICK_ID, "ours")
        click.jmp_label("skip")  # 交由链尾重放
        click.label("ours")
        click.glob(12357)
        click.string(vm.STR_DISPLAY_DIALBOX)
        click.val(2)
        click.imm(OUR_DIALBOX_ID)
        click.call(EXT_GUI_POST, 4)
        click.pop()
        click.jmp(RET_MENU_CLICK)
        click.label("skip")
        ctx.handler(ctx.hook_site(SITE_MENU_CLICK[0], SITE_MENU_CLICK[1], kind="wrap"), click)

        # 3) NewDialbox: 0x7FFE → 置路由标记并调用原版 NewDialbox_OptionMenu
        route = ctx.block("dialbox_route")
        vm.if_eq(route, lambda a: a.val(0), OUR_DIALBOX_ID, "ours")
        route.jmp_label("skip")
        route.label("ours")
        vm.env_set_int(route, route_sid, lambda a: a.imm(1))
        route.frame(3)
        route.imm(0)
        route.raw(b"\x27")
        route.imm(0)
        route.icall(ICALL_NEW_DIALBOX_OPTION_MENU, 1)
        route.raw(b"\x19")
        route.jmp(RET_NEW_DIALBOX)
        route.label("skip")
        ctx.handler(ctx.hook_site(SITE_NEW_DIALBOX[0], SITE_NEW_DIALBOX[1], kind="wrap"), route)

        # 4) NewDialbox_OptionMenu: 按路由标记选 XML（非本路由重放原 05 STR 'ho_option'）
        choice = ctx.block("xml_choice")
        vm.if_eq(choice, lambda a: vm.env_get_int(a, route_sid), 1, "ours")
        choice.jmp_label("skip")
        choice.label("ours")
        choice.string(xml_sid)
        choice.jmp(RET_XML_CHOICE)
        choice.label("skip")
        ctx.handler(ctx.hook_site(SITE_XML_CHOICE[0], SITE_XML_CHOICE[1], kind="wrap"), choice)

        # 5) 标题本地化点：本路由改标题并填自定义 Caption；随后清标记
        fill = ctx.block("fill_captions")
        vm.if_eq(fill, lambda a: vm.env_get_int(a, route_sid), 1, "ours")
        fill.jmp_label("skip")
        fill.label("ours")
        vm.env_set_int(fill, route_sid, lambda a: a.imm(0))
        fill.string(11052)                # 'Title1_Tag'，与 0x2242A9 原指令一致
        fill.string(title_text)
        fill.call(EXT_REPLACE_LOCALIZATION_TAG, 3)
        # 原生接口 879 要求的 Window_Group（原版 5 标签页容器）切到隐藏状态，
        # 页面只展示本模块自己的 Caption；隐藏状态在 XML 的 States 中声明。
        fill.frame(1)
        fill.string(window_sid)
        fill.call(EXT_COMPONENT_FIND, 2)
        fill.string(hidden_sid)
        fill.call(EXT_SET_COMPONENT_VISUAL_STATE, 2)
        fill.pop()
        # 原版 0x2242C5 还有一条 `01 pop` 消费 ReplaceLocalizationTag 的返回值，
        # 因此这里不能提前 pop，否则会弹两次栈。
        for name_sid, tag_sid, text_sid in captions:
            fill.frame(1)
            fill.string(name_sid)
            fill.call(EXT_COMPONENT_FIND, 2)
            fill.string(tag_sid)
            fill.string(text_sid)
            fill.call(EXT_REPLACE_LOCALIZATION_TAG, 3)
            fill.pop()
        fill.jmp(RET_TITLE_CAPTIONS)
        fill.label("skip")
        ctx.handler(ctx.hook_site(SITE_TITLE_CAPTIONS[0], SITE_TITLE_CAPTIONS[1], kind="wrap"), fill)
