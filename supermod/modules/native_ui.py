"""原生 GUI 扩展模块（显式启用，默认不装入）。

全部沿用游戏自己的原生实现，不改 DLL、不注册新 C++ 控件类、不写业务数据：

一、独立新菜单入口 + 原生页面（v0.2.0）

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

二、车手资料页原生扩展标签（v0.3.0 / v0.4.0）

5. `GeneratePageRiders` 在原版 8 个标签（索引 0..7）注册完毕后追加第 9 个
   原生标签：`BuildComponentFromFile('PCM26RiderTab')` 自建面板 +
   `Gui_Post(data[12], 'MultiRes_AddStrTab', caption, panel, key)`，
   由原生 TabPanel 负责标签按钮、挂载与显隐。
6. 原版 `TabRiders_OnSelectTab` 带 `index < 8` 断言；索引 8 在入口被拦截，
   只写 `data[10]=8` 后直接走原函数收尾，原版 0..7 路径经 wrap 链尾重放。
7. v0.4.0 面板动态内容：选中第 9 个标签时读取 `data[0]`（车手 ID），
   经原生 `GetCyclistFullName`（ICALL 0x99270）/`GetComputedAge`（ICALL 0x9B58E）
   取姓名与年龄，用 `ReplaceLocalizationTag` 重填 5 个 Caption。
8. v0.4.0 面板交互按钮：`PCM26RiderTab.xml` 内嵌原版 `_Button0` 控件
   `PCM26_RiderButton`，`SetButtonBehavior(root, btn, 77)` 绑定；点击经页面
   `TabRiders_OnClickId` 入口钩子拦截 id 77 → 切换私有 env 模式 → 重投
   `Gui_Post(data[12], 'SelectTab', 8)` 回到 OnSelectTab 重绘（车手页 / 说明页）。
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

# --- 车手资料页扩展标签（v0.3.0） -------------------------------------------
RIDER_XML_NAME = "PCM26RiderTab"
RIDER_XML_PAK_PATH = f"PCM/Content/Gui/Components/{RIDER_XML_NAME}.xml"
RIDER_XML_SOURCE = Path(__file__).resolve().parents[1] / "assets" / f"{RIDER_XML_NAME}.xml"
RIDER_TAB_INDEX = 8          # 原版 8 个 LocalTab 为 0..7，追加在末尾
RIDER_TAB_LABEL = "PCM26"
RIDER_TAB_MSG = "MultiRes_AddStrTab"
RIDER_CAPTIONS = (
    ("PCM26_RiderTitle_Caption", "PCM26_RiderTitle_Tag", "PCM26 · 车手资料扩展页"),
    ("PCM26_RiderLine1_Caption", "PCM26_RiderLine1_Tag",
     "原生 LocalTabs 第 9 个标签，标签按钮与内容显隐均由原生 TabPanel 负责。"),
    ("PCM26_RiderLine2_Caption", "PCM26_RiderLine2_Tag",
     "入口：GeneratePageRiders 在原版 8 个标签之后追加本页。"),
    ("PCM26_RiderLine3_Caption", "PCM26_RiderLine3_Tag",
     "路由：TabRiders_OnSelectTab 拦截索引 8，原版 8 个标签保持不变。"),
    ("PCM26_RiderFoot_Caption", "PCM26_RiderFoot_Tag",
     "PCM26 原生 UI 实验 · 只读展示，不写入存档与业务数据。"),
)

# --- 车手资料页动态内容 + 交互按钮（v0.4.0） --------------------------------
RIDER_BUTTON_NAME = "PCM26_RiderButton"    # XML 内嵌 `_Button0` 控件名
RIDER_BUTTON_TAG = "ButtonText_Tag"        # `_Button0` 模板文本 Tag
RIDER_CLICK_ID = 77                        # 页面 click id 0/1/24 之外的空闲 id
RIDER_MODE_KEY = "pcm26_rider_mode"        # 私有 env：0=车手页，1=说明页
RIDER_TEXTS = {
    "prefix_rider": "当前车手：",
    "sep": " · ",
    "suffix_age": " 岁",
    "prefix_id": "车手 ID：",
    "line3_rider": "数据读取自游戏原生车手库（只读）；切换左侧车手后重新进入本标签即可更新。",
    "line1_info": "原生 LocalTabs 第 9 个标签：标签按钮、面板显隐与材质均由原版 TabPanel 负责。",
    "line2_info": "入口：GeneratePageRiders 在第 8 个原版标签之后以 MultiRes_AddStrTab 追加本页。",
    "line3_info": "路由：TabRiders_OnSelectTab 拦截索引 8；TabRiders_OnClickId 拦截本页按钮点击。",
    "btn_rider": "查看实现说明",
    "btn_info": "查看车手数据",
    "msg_select": "SelectTab",
}

# 已校验的 CHK 常量（Build 27476508，SHA-256 3a5c8b49…）
EXT_COMPONENT_FIND = 371
EXT_REPLACE_LOCALIZATION_TAG = 332
EXT_SET_COMPONENT_VISUAL_STATE = 344
EXT_GUI_POST = 490
EXT_BUILD_COMPONENT = 322
EXT_GET_DATA = 366
EXT_GET_THIS = 482               # 0F E2 01 ... GetThis argc=0（TabRiders_OnSelectTab 入口同款）
ICALL_SET_BUTTON_BEHAVIOR = 0x1B3FD1
ICALL_NEW_DIALBOX_OPTION_MENU = 0x224163
ICALL_GET_CYCLIST_FULLNAME = 0x99270   # GameTools.cnc GetCyclistFullName(riderId) -> str
ICALL_GET_COMPUTED_AGE = 0x9B58E       # GameTools.cnc GetComputedAge(riderId) -> int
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
# GeneratePageRiders 第 8 个 AddLocaTab 之后、SetTabSize 之前：
#   frame(3); imm(12); 27; 1b; STR 'SetTabSize'(5B)
SITE_RIDER_TAB = (0x3B38EC, "0b0300000004010000040c000000027f0000271b058c0c0000")
# TabRiders_OnSelectTab 入口（GetThis .. LOCAL[0] 压栈，止于断言比较之前）
SITE_RIDER_SELECT = (
    0x3B5F0F,
    "0fe20100000000170100000004010000489e0200000201000000040100000f6e0100000100"
    "17020000000401000048a0020000020000000004010000",
)
# TabRiders_OnClickId 入口（GetThis / GetData 之后、data 空值判断之前，60B 全码唯一）
SITE_RIDER_CLICK = (
    0x3B1DB4,
    "0fe2010000000017010000000401000048270000000201000000040100000f6e0100000100"
    "1702000000040100004829000000020200000004010000",
)

# 返回/继续地址
RET_MENU_CLICK = 0x3EAC92
RET_NEW_DIALBOX = 0x4355A2
RET_XML_CHOICE = 0x224188
RET_TITLE_CAPTIONS = 0x2242C5
RET_RIDER_SELECT = 0x3B6069      # TabRiders_OnSelectTab 收尾：50; 11 03000000
RET_RIDER_CLICK = 0x3B1F77       # TabRiders_OnClickId 收尾：50; 11 04000000

# XML 节点与属性白名单（取自原版组件模板）
BASE_TAGS = {
    "Gui_CComponent", "Gui_CBitmap", "Gui_CCaption", "Widget",
    "Size", "Position", "Children", "States", "State", "TextColor", "Sprite",
}
ALLOWED_TAGS = BASE_TAGS | {XML_NAME, RIDER_XML_NAME}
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


def _check_nodes(root: ET.Element) -> tuple[set[str], set[str]]:
    """公共节点白名单检查，返回 (Name 集合, Tag 集合)。"""
    names: set[str] = set()
    tags: set[str] = set()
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
    return names, tags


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
    names, tags = _check_nodes(root)
    missing = REQUIRED_NAMES - names
    if missing:
        raise BuildError(f"原生接口 879 必需的命名子节点缺失: {sorted(missing)}")
    for name, tag in CUSTOM_NAMES.items():
        if name not in names or tag not in tags:
            raise BuildError(f"自定义控件 {name}/{tag} 不完整")
    return root


def validate_rider_tab_xml(text: str) -> ET.Element:
    """校验车手资料页扩展标签的自建面板 XML。"""
    root = ET.fromstring(text)
    if root.tag != RIDER_XML_NAME:
        raise BuildError(f"XML 根标签应为 {RIDER_XML_NAME}: {root.tag}")
    comp = root.find("Gui_CComponent")
    if comp is None:
        raise BuildError("缺少根 Gui_CComponent")
    size = comp.find("Size")
    if size is None or "X" not in size.attrib or "Y" not in size.attrib:
        raise BuildError("标签面板缺少 Size X/Y")
    if comp.find("Children") is None:
        raise BuildError("标签面板缺少 Children")
    names, tags = _check_nodes(root)
    for name, tag, _text in RIDER_CAPTIONS:
        if name not in names or tag not in tags:
            raise BuildError(f"标签面板控件 {name}/{tag} 不完整")
    if RIDER_BUTTON_NAME not in names:
        raise BuildError(f"标签面板缺少交互按钮 {RIDER_BUTTON_NAME}")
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
    version = "0.4.0"

    def __init__(self):
        # 统一 LF，避免 Windows 检出 CRLF 导致 pak 内容哈希漂移
        self.xml_text = XML_SOURCE.read_text("utf8").replace("\r\n", "\n")
        self.header_text = HEADER_SOURCE.read_text("utf8").replace("\r\n", "\n")
        self.rider_text = RIDER_XML_SOURCE.read_text("utf8").replace("\r\n", "\n")
        validate_xml(self.xml_text)
        validate_header_xml(self.header_text)
        validate_rider_tab_xml(self.rider_text)

    def pak_files(self) -> dict[str, bytes]:
        return {
            XML_PAK_PATH: self.xml_text.encode("utf8"),
            HEADER_XML_PATH: self.header_text.encode("utf8"),
            RIDER_XML_PAK_PATH: self.rider_text.encode("utf8"),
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

        # --- 车手资料页扩展标签（v0.3.0）：新字符串槽 -------------------------
        (rider_xml_sid, rider_msg_sid, rider_label_sid,
         r_title_name, r_title_tag, r_title_text,
         r_l1_name, r_l1_tag, r_l1_text,
         r_l2_name, r_l2_tag, r_l2_text,
         r_l3_name, r_l3_tag, r_l3_text,
         r_foot_name, r_foot_tag, r_foot_text) = ctx.alloc_pool(18)
        ctx.set_text(rider_xml_sid, RIDER_XML_NAME)
        ctx.set_text(rider_msg_sid, RIDER_TAB_MSG)
        ctx.set_text(rider_label_sid, RIDER_TAB_LABEL)
        rider_caps = (
            (r_title_name, r_title_tag, r_title_text),
            (r_l1_name, r_l1_tag, r_l1_text),
            (r_l2_name, r_l2_tag, r_l2_text),
            (r_l3_name, r_l3_tag, r_l3_text),
            (r_foot_name, r_foot_tag, r_foot_text),
        )
        for (name, tag, text), slots in zip(RIDER_CAPTIONS, rider_caps):
            ctx.set_text(slots[0], name)
            ctx.set_text(slots[1], tag)
            ctx.set_text(slots[2], text)

        # --- v0.4.0：动态文案 / 按钮 / 模式 env 字符串槽 ---------------------
        lit_keys = list(RIDER_TEXTS)
        lit_sids = ctx.alloc_pool(len(lit_keys) + 3)
        rider_lits = dict(zip(lit_keys, lit_sids))
        r_btn_name, r_btn_tag, r_mode_key = lit_sids[-3:]
        for key, text in RIDER_TEXTS.items():
            ctx.set_text(rider_lits[key], text)
        ctx.set_text(r_btn_name, RIDER_BUTTON_NAME)
        ctx.set_text(r_btn_tag, RIDER_BUTTON_TAG)
        ctx.set_text(r_mode_key, RIDER_MODE_KEY)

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

        # --- v0.4.0 车手页动态重绘助手 -------------------------------------
        def push_rider_id(a):
            """压入当前页面 data[0]（车手 ID）。data 位于 slot[2]。"""
            a.frame(2)
            a.imm(0)
            a.raw(b"\x27\x1b")

        def fill_caption(a, name_sid, tag_sid, emit_text):
            """this( slot[1] ) 树内找 Caption → ReplaceLocalizationTag。"""
            a.frame(1)
            a.string(name_sid)
            a.call(EXT_COMPONENT_FIND, 2)
            a.string(tag_sid)
            emit_text(a)
            a.call(EXT_REPLACE_LOCALIZATION_TAG, 3)
            a.pop()

        def text_rider_l1(a):
            a.string(rider_lits["prefix_rider"])
            push_rider_id(a)
            a.icall(ICALL_GET_CYCLIST_FULLNAME, 1)
            a.cat()
            a.string(rider_lits["sep"])
            a.cat()
            push_rider_id(a)
            a.icall(ICALL_GET_COMPUTED_AGE, 1)
            a.call(vm.EXT_ITOA, 1)
            a.cat()
            a.string(rider_lits["suffix_age"])
            a.cat()

        def text_rider_l2(a):
            a.string(rider_lits["prefix_id"])
            push_rider_id(a)
            a.call(vm.EXT_ITOA, 1)
            a.cat()

        def set_button_text(a, text_key):
            a.frame(1)
            a.string(r_btn_name)
            a.call(EXT_COMPONENT_FIND, 2)
            a.string(r_btn_tag)
            a.string(rider_lits[text_key])
            a.call(EXT_REPLACE_LOCALIZATION_TAG, 3)
            a.pop()

        def render_rider(a):
            fill_caption(a, r_l1_name, r_l1_tag, text_rider_l1)
            fill_caption(a, r_l2_name, r_l2_tag, text_rider_l2)
            fill_caption(a, r_l3_name, r_l3_tag, lambda x: x.string(rider_lits["line3_rider"]))
            set_button_text(a, "btn_rider")

        def render_info(a):
            fill_caption(a, r_l1_name, r_l1_tag, lambda x: x.string(rider_lits["line1_info"]))
            fill_caption(a, r_l2_name, r_l2_tag, lambda x: x.string(rider_lits["line2_info"]))
            fill_caption(a, r_l3_name, r_l3_tag, lambda x: x.string(rider_lits["line3_info"]))
            set_button_text(a, "btn_info")

        # 6) GeneratePageRiders: 8 个原版标签注册完后追加第 9 个原生标签
        #    comp = BuildComponentFromFile('PCM26RiderTab') → 填 Caption →
        #    Gui_Post(data[12], 'MultiRes_AddStrTab', 'PCM26', comp, 'PCM26')
        #    slot[1] 在原函数中未被使用，这里只作临时暂存。
        addtab = ctx.block("rider_add_tab")
        addtab.string(rider_xml_sid)
        addtab.call(EXT_BUILD_COMPONENT, 1)
        addtab.store(1)
        for name_sid, tag_sid, text_sid in rider_caps:
            addtab.frame(1)
            addtab.string(name_sid)
            addtab.call(EXT_COMPONENT_FIND, 2)
            addtab.string(tag_sid)
            addtab.string(text_sid)
            addtab.call(EXT_REPLACE_LOCALIZATION_TAG, 3)
            addtab.pop()
        # v0.4.0：按钮默认文案 + 原生按钮行为（host = 根组件 slot[2]）+ 模式归零
        addtab.frame(1)
        addtab.string(r_btn_name)
        addtab.call(EXT_COMPONENT_FIND, 2)
        addtab.string(r_btn_tag)
        addtab.string(rider_lits["btn_rider"])
        addtab.call(EXT_REPLACE_LOCALIZATION_TAG, 3)
        addtab.pop()
        addtab.frame(2)                   # host = GeneratePageRiders 的根组件（slot[2]）
        addtab.frame(1)
        addtab.string(r_btn_name)
        addtab.call(EXT_COMPONENT_FIND, 2)
        addtab.imm(RIDER_CLICK_ID)
        addtab.icall(ICALL_SET_BUTTON_BEHAVIOR, 3)
        addtab.pop()
        vm.env_set_int(addtab, r_mode_key, lambda a: a.imm(0))
        addtab.frame(3)
        addtab.imm(12)
        addtab.raw(b"\x27\x1b")           # host = data[12] (TabPanel)
        addtab.string(rider_msg_sid)      # 'MultiRes_AddStrTab'
        addtab.string(rider_label_sid)    # 标签文字 'PCM26'
        addtab.frame(1)                   # 自建面板组件
        addtab.string(rider_label_sid)    # 标签 key
        addtab.call(EXT_GUI_POST, 5)
        addtab.pop()
        ctx.handler(ctx.hook_site(SITE_RIDER_TAB[0], SITE_RIDER_TAB[1], kind="wrap"), addtab)

        # 7) TabRiders_OnSelectTab: 索引 8 走自建标签分支；原版 0..7 经链尾重放
        #    入口前两行被钩子覆盖前，slot[1]/slot[2] 尚未写入：
        #    先 GetThis → slot[1]，再 GetData(slot[1]) → slot[2]，与原版 668/669 行等价。
        #    v0.4.0：随后按 env 模式重绘面板（0=车手数据页，1=实现说明页）。
        sel = ctx.block("rider_select_tab")
        vm.if_eq(sel, lambda a: a.val(0), RIDER_TAB_INDEX, "ours")
        sel.jmp_label("skip")
        sel.label("ours")
        sel.call(EXT_GET_THIS, 0)
        sel.store(1)
        sel.val(1)
        sel.call(EXT_GET_DATA, 1)         # data = GetData(GetThis())
        sel.store(2)
        sel.frame(2)
        sel.imm(10)
        sel.raw(b"\x27")                  # &data[10]
        sel.imm(RIDER_TAB_INDEX)
        sel.raw(b"\x19")                  # data[10] = 8
        vm.if_eq(sel, lambda a: vm.env_get_int(a, r_mode_key), 1, "mode_info")
        render_rider(sel)
        sel.jmp_label("rendered")
        sel.label("mode_info")
        render_info(sel)
        sel.label("rendered")
        sel.jmp(RET_RIDER_SELECT)
        sel.label("skip")
        ctx.handler(ctx.hook_site(SITE_RIDER_SELECT[0], SITE_RIDER_SELECT[1], kind="wrap"), sel)

        # 8) TabRiders_OnClickId: 自建按钮 click id 77 → 切换模式 → 重投 SelectTab(8)
        #    原路径（id 0/1/24 等）经链尾重放原 60 字节后回到 0x3B1DF0。
        rclick = ctx.block("rider_click")
        vm.if_eq(rclick, lambda a: a.val(0), RIDER_CLICK_ID, "ours")
        rclick.jmp_label("skip")
        rclick.label("ours")
        rclick.call(EXT_GET_THIS, 0)
        rclick.store(1)
        rclick.val(1)
        rclick.call(EXT_GET_DATA, 1)      # data = GetData(GetThis())
        rclick.store(2)
        vm.if_eq(rclick, lambda a: vm.env_get_int(a, r_mode_key), 0, "to_info")
        vm.env_set_int(rclick, r_mode_key, lambda a: a.imm(0))
        rclick.jmp_label("toggled")
        rclick.label("to_info")
        vm.env_set_int(rclick, r_mode_key, lambda a: a.imm(1))
        rclick.label("toggled")
        rclick.frame(2)
        rclick.imm(12)
        rclick.raw(b"\x27\x1b")           # host = data[12] (TabPanel)
        rclick.string(rider_lits["msg_select"])
        rclick.imm(RIDER_TAB_INDEX)
        rclick.call(EXT_GUI_POST, 3)
        rclick.pop()
        rclick.jmp(RET_RIDER_CLICK)
        rclick.label("skip")
        ctx.handler(ctx.hook_site(SITE_RIDER_CLICK[0], SITE_RIDER_CLICK[1], kind="wrap"), rclick)
