"""原生 GUI 页面示例模块（显式启用，默认不装入）。

做法完全沿用游戏自己的实现，不改 DLL、不注册新 C++ 控件类、不写业务数据：

1. 新增 XML 描述文件 `PCM/Content/Gui/Components/PCM26NativePage.xml`，由原生
   `BuildComponentFromFile` 加载，`Gui_CManager`/`Gui_CComponent` 负责构建与渲染。
2. 复用原版 `ho_option` 的原生页面接口 `SetInterface(root, 879)` 与 `cOptionMenu`
   数据对象（70 个 int 槽），因此模态背景、标签页、按钮、取消与关闭全部走原生链。
3. `NewDialbox_OptionMenu` 的模板名由 `ho_option` 换成 `PCM26NativePage`，并在
   标题本地化后填充我们自定义的两个 Caption Tag；菜单按钮行为完全不变。
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

from .. import vm_asm as vm
from ..core import BuildError, Module

XML_NAME = "PCM26NativePage"
XML_PAK_PATH = f"PCM/Content/Gui/Components/{XML_NAME}.xml"
XML_SOURCE = Path(__file__).resolve().parents[1] / "assets" / f"{XML_NAME}.xml"

# 已校验的 CHK 常量（Build 27476508，SHA-256 3a5c8b49…）
EXT_COMPONENT_FIND = 371
EXT_REPLACE_LOCALIZATION_TAG = 332
STR_HO_OPTION = 11049            # 'ho_option'

# 钩子位点（原字节在 27476508 Chk 中核对；见 native-ui/README.md）
SITE_XML_CHOICE = (0x224183, "05292b0000", 0x224188)
SITE_FILL_CAPTIONS = (0x2242BE, "0f4c0100000300", None)

# XML 节点与属性白名单（取自原版组件模板）
ALLOWED_TAGS = {
    XML_NAME, "Gui_CComponent", "Gui_CBitmap", "Gui_CCaption", "Widget",
    "Size", "Position", "Children", "States", "State", "TextColor", "Sprite",
}
ALLOWED_FONTS = {"light_22", "regular_14", "bold_14"}
ALLOWED_COLORS = {"White Light", "White Main", "White Secondary", "Black Dark", "Black Main", "LightYellow Dark"}
ALLOWED_SPRITES = {"white", "separator-1px-header", "icon-premenu-settings"}
REQUIRED_NAMES = {"Title1_Caption", "Window_Group", "Default_Button", "Cancel_Button", "Save_Button"}
CUSTOM_NAMES = {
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


class NativeUIModule(Module):
    id = "native_ui"
    version = "0.1.0"

    def __init__(self):
        # 统一 LF，避免 Windows 检出 CRLF 导致 pak 内容哈希漂移
        self.xml_text = XML_SOURCE.read_text("utf8").replace("\r\n", "\n")
        validate_xml(self.xml_text)

    def pak_files(self) -> dict[str, bytes]:
        return {XML_PAK_PATH: self.xml_text.encode("utf8")}

    def build(self, ctx):
        # 7 个字符串槽：XML 名、两组控件 Name/Tag、两段展示文案
        (xml_sid, title_name, title_tag, title_text,
         body_name, body_tag, body_text) = ctx.alloc_pool(7)
        ctx.set_text(xml_sid, XML_NAME)
        ctx.set_text(title_name, "PCM26_Title_Caption")
        ctx.set_text(title_tag, "PCM26_Title_Tag")
        ctx.set_text(title_text, "PCM26 原生页面 · GUI XML 模板加载")
        ctx.set_text(body_name, "PCM26_Body_Caption")
        ctx.set_text(body_tag, "PCM26_Body_Tag")
        ctx.set_text(body_text, "Gui_CManager + cOptionMenu 原生接口，只读展示")

        # 把 ho_option 模板名换成我们的 XML 根名；同为 5 字节单条 STR，栈差不变
        choice = ctx.block("xml_choice")
        choice.string(xml_sid)
        choice.jmp(SITE_XML_CHOICE[2])
        s = ctx.hook_site(SITE_XML_CHOICE[0], SITE_XML_CHOICE[1], kind="replace")
        ctx.handler(s, choice)

        # 标题本地化完成后填充我们自定义的两个 Caption Tag（wrap 链尾重放原 7 字节）
        fill = ctx.block("fill_captions")
        for name_sid, tag_sid, text_sid in ((title_name, title_tag, title_text),
                                            (body_name, body_tag, body_text)):
            fill.frame(1)
            fill.string(name_sid)
            fill.call(EXT_COMPONENT_FIND, 2)
            fill.string(tag_sid)
            fill.string(text_sid)
            fill.call(EXT_REPLACE_LOCALIZATION_TAG, 3)
            fill.pop()
        s = ctx.hook_site(SITE_FILL_CAPTIONS[0], SITE_FILL_CAPTIONS[1], kind="wrap")
        ctx.handler(s, fill)
