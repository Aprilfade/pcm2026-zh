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

二、车手资料页原生扩展标签（v0.3.0 / v0.4.0 / v0.5.0）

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
9. v0.5.0 只读字段：车手页新增「年初年龄」（`GetCyclistAgeAtBeginning(riderId)`
   ICALL 0x8A5A6）与「下赛季车队」（`GetCyclistNextSeasonTeam` ICALL 0x8A174）。
10. v0.5.0 按钮联动：新增 3 个原生按钮——id 78 `Gui_Post(data[12],'SelectTab',7)`
    打开原版「提议」标签、id 79 返回原版「概览」标签（SelectTab 0）、
    id 80 `Gui_Post(GLOBAL[12357],'DisplayDialBox', GetCurrentPage(), 0x7FFE)`
    直接弹出 PCM26 原生独立页。

三、独立页交互（v0.5.0）

11. `PCM26NativePage.xml` 增加原生按钮 `PCM26_PageButton`；`fill_captions` 打开
    页面时初始化 `pcm26_page_mode=0`、设置按钮文案并用
    `SetButtonBehavior(root, btn, 77)` 绑定。
12. `OptionMenu_OnClickId` 入口钩子拦截 id 77：翻转 `pcm26_page_mode` 后重填
    4 个自定义 Caption 与按钮文案（概览页 ↔ 实现细节页），随后跳原函数收尾
    `0x2262CF`；其余 id 经 wrap 链尾重放原指令。

四、生涯页子导航新入口（v0.6.0）

13. 覆写 `PCM/Content/Gui/Components/header-career-procyclist.xml`，在 `Submenus`
    容器之后声明一个原生 Widget：`<Widget WidgetName="header_SubMenuButton"
    Name="PCM26_SubEntry">`，位置 `(452, 72)`（「国家队」按钮右侧）。
14. `PageHeader_BuildGameHeader` 在 `Submenus` 写入 `slot[5]` 之后（`0x3F2D72`）：
    `ComponentFind(root, 'PCM26_SubEntry')` → 写文案「PCM26 实验」→
    `Gui_Post('ButtonFitToText')` → `SetButtonBehavior(SystemBar, btn, 81)`；
    点击经 `MainMenuButtons_OnClickId` id 81 与系统栏入口 id 5 一样投递
    `DisplayDialBox(GetCurrentPage(), 0x7FFE)` 打开 PCM26 原生独立页。

五、工具台与更多车手字段（v0.7.0）

15. 独立页「工具台」页（mode 0）改为动态内容：`DateYMD_GetCurrentYear`（EXT 1235）
    + `GetMySeasonTeamId`（ICALL 0x8AA91）+ `RetrieveTeamName`（ICALL 0x211E3F）
    拼出「当前赛季：<年> 年 · 我的车队：<队名>」；mode 1 仍为实现细节页。
16. 车手面板扩到 7 行：新增「当前赛季」——`DateYMD_GetCurrentYear`（EXT 1235）；
    新增「身高体重」——`GameManager_GetSize`（EXT 1182）/`GameManager_GetWeight`
    （EXT 1183）。面板 7 行：当前车手 / 车手 ID / 当前赛季 / 年初年龄 /
    身高体重 / 下赛季车队 / 提示行。
六、工具台动态信息 / 跨页跳转 / 合同到期 / 多人头部入口（v0.8.0）

17. 工具台补 2 行动态信息：`当前日期：<DateYMD_GetCurrentYear/Month/Day>`
    （EXT 1235 / 1236 / 1237）与 `车队余额：<BilanFinance_iGetCurrentBalance>`
    （ICALL 0x2C8A19，只读 DB 查询）。
18. 工具台新增 5 个跨页跳转按钮（`PCM26_Jump*Button`，click id 78..82）：
    `Gui_Post(GLOBAL[12357], 'DisplaySubPage', GLOBAL[12248/12263/12264/12268/12273])`
    跳生涯主页 / 设施 / 赞助商 / 财务 / 国家队（全局常量来自 `NewSubPage` 分派表）。
19. 合同到期（本轮未落地，留待后续）：`GetCyclistContractYearEnd` 对当前车手返回 0；
    `TabRiders_TopPanel_OnSetRiderId` 的 `data[2]` 基对象不可从页面取得
    （页面 data[2] 为 0，`GetData(data[8])` 触发 Crash CyaScript），
    说明该处理器在当前构建里不是合同显示的实际入口；面板维持 7 行，不加假数据。
20. 新增 `header-multiplayer.xml` 覆写：在 `Submenus` 之后声明同款
    `PCM26_SubEntry` 子导航 Widget，与生涯页共用 `PageHeader_BuildGameHeader`
    钩子；`header-default` 页面的 `header_System` 系统栏入口由既有
    `NewSystemHeader` 两个钩子自动生效（无需额外 XML）。

七、谈判桌「签约落盘」（v0.9.1）

21. 谈判桌成交（state=1）后主按钮改文案为「PCM26 签约落盘」，再点一次即按
    原生 `TabRiders_ContractPanel_OnPropose` 的写库方式落盘：
    - `Join_iFind(Join(GLOBAL[10974], 0xA01), 1, rider)` 查既有报价行，
      没有则 `AcquireOfferId(rider)`（ICALL 0x3A5BEC）建行；
    - `Join_iSet` 写 `0xA04` 工资 / `0xA05` 年限 / `0xA0D` 角色 / `0xA08`
      日期（`DateYMD_GetCurrentDate` EXT 1234，与原生 OnPropose 完全一致）；
    - `Contract_SetOfferStatus(offerId, 5)`（对方接受）→ `(offerId, 4)`：
      原生 `SetOfferStatus` 内部调 `GameManager_SignContract`（EXT 908）与
      `GameManager_TransferValidation`（EXT 1166），合同进入存档。
    - 签约后 state=3，调参按钮锁定；msg 4=签约成功、5=报价行创建失败。
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

from .. import vm_asm as vm
from ..core import BuildError, Module
from ..services import COL_PD_CONST, COL_PD_VALUE, T_PROC_DATA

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

# --- 车手关键属性列（DYN_cyclist，只读；v0.13.0）--------------------------
# 列号证据见 docs/NATIVE_RIDER_EDIT.md（charac/limit 五对）与 M19 篇（birthdate 0xB07）。
RIDER_COL_PLAIN = 0xB22       # charac_i_plain
RIDER_COL_MOUNTAIN = 0xB25    # charac_i_mountain
RIDER_COL_TIMETRIAL = 0xB2E   # charac_i_timetrial
RIDER_COL_SPRINT = 0xB34      # charac_i_sprint
RIDER_COL_HILL = 0xB43        # charac_i_hill
RIDER_COL_POTENTIAL = 0xBA1   # value_f_potentiel（浮点列；Join_fGet 240 读，ftoi 44 截断取整）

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
    ("PCM26_RiderLine4_Caption", "PCM26_RiderLine4_Tag",
     "交互：面板按钮经 TabRiders_OnClickId 钩子接管。"),
    ("PCM26_RiderLine5_Caption", "PCM26_RiderLine5_Tag",
     "说明：所有取数与跳转均调用原版脚本函数。"),
    ("PCM26_RiderLine6_Caption", "PCM26_RiderLine6_Tag",
     "交互：按钮 77 切页，78 原版提议，79 原版概览，80 独立工具台。"),
    ("PCM26_RiderLine7_Caption", "PCM26_RiderLine7_Tag",
     "更多字段：当前赛季 / 年初年龄 / 身高体重 / 下赛季车队。"),
    ("PCM26_RiderLine8_Caption", "PCM26_RiderLine8_Tag",
     "谈判状态：可谈判 / 冷却至（读 GAM_procyclist_data）。"),
    ("PCM26_RiderLine9_Caption", "PCM26_RiderLine9_Tag",
     "关键属性：平路 / 山地 / 计时 / 冲刺 / 丘陵 / 潜力（读 DYN_cyclist）。"),
    ("PCM26_RiderFoot_Caption", "PCM26_RiderFoot_Tag",
     "PCM26 原生 UI 实验 · 只读展示，不写入存档与业务数据。"),
)

# --- 车手资料页动态内容 + 交互按钮（v0.4.0 / v0.5.0） ----------------------
RIDER_BUTTON_NAME = "PCM26_RiderButton"           # XML 内嵌 `_Button0` 控件名
RIDER_BUTTON2_NAME = "PCM26_RiderTabButton"       # 跳原版「提议」标签
RIDER_BUTTON3_NAME = "PCM26_RiderOverviewButton"  # 返回原版「概览」标签
RIDER_BUTTON4_NAME = "PCM26_RiderPageButton"      # 打开 PCM26 原生独立页
RIDER_BUTTON_NAMES = (RIDER_BUTTON_NAME, RIDER_BUTTON2_NAME,
                      RIDER_BUTTON3_NAME, RIDER_BUTTON4_NAME)
RIDER_BUTTON_TAG = "ButtonText_Tag"        # `_Button0` 模板文本 Tag
RIDER_CLICK_ID = 77                        # 切换 车手页 / 实现说明页
RIDER_CLICK_ID_TAB7 = 78                   # 打开原版「提议」标签（索引 7）
RIDER_CLICK_ID_OVERVIEW = 79               # 返回原版「概览」标签（索引 0）
RIDER_CLICK_ID_PAGE = 80                   # 打开 PCM26 原生独立页（DisplayDialBox）
RIDER_ORIGINAL_TAB_CONTRACT = 7
RIDER_ORIGINAL_TAB_OVERVIEW = 0
RIDER_MODE_KEY = "pcm26_rider_mode"        # 私有 env：0=车手页，1=说明页
RIDER_TEXTS = {
    "prefix_rider": "当前车手：",
    "sep": " · ",
    "suffix_age": " 岁",
    "prefix_id": "车手 ID：",
    "prefix_season": "当前赛季：",
    "suffix_year": " 年",
    "prefix_age_begin": "年初年龄：",
    "prefix_body": "身高体重：",
    "unit_cm": " cm · ",
    "unit_kg": " kg",
    "prefix_team": "下赛季车队：",
    "line7_rider": "数据读取自游戏原生车手库（只读）；切换左侧车手后重新进入本标签即可更新。",
    # v0.12.0 第 8 行：谈判状态（本车手冷却 + 球队信誉）
    "nego_prefix": "谈判状态：",
    "nego_ready": "可谈判",
    "nego_cool": "冷却中 · 至 ",
    "nego_rep_sep": " · 信誉 ",
    "nego_none": "—",
    "date_dash": "-",
    "rel_sep": " · 关系 ",
    "line8_info": "谈判状态行：读 PCM26_nego_cd_<车手> 与 PCM26_nego_rep（只读）。",
    # v0.13.0 第 9 行：关键属性 + 潜力（读 DYN_cyclist）
    "attr_prefix": "关键属性：",
    "attr_plain": "平路 ",
    "attr_mountain": "山地 ",
    "attr_timetrial": "计时 ",
    "attr_sprint": "冲刺 ",
    "attr_hill": "丘陵 ",
    "attr_potential": "潜力 ",
    "line9_info": "关键属性行：DYN_cyclist 五维（0xB22/0xB25/0xB2E/0xB34/0xB43）与潜力（0xBA1 浮点）。",
    "line1_info": "原生 LocalTabs 第 9 个标签：标签按钮、面板显隐与材质均由原版 TabPanel 负责。",
    "line2_info": "入口：GeneratePageRiders 在第 8 个原版标签之后以 MultiRes_AddStrTab 追加本页。",
    "line3_info": "路由：TabRiders_OnSelectTab 拦截索引 8；TabRiders_OnClickId 拦截本页按钮点击。",
    "line4_info": "交互：按钮 77 切换页面，78 打开原版「提议」标签，79 返回原版「概览」，80 打开 PCM26 工具台。",
    "line5_info": "更多字段：当前赛季（DateYMD_GetCurrentYear）、年初年龄（0x8A5A6）、身高体重（EXT 1182/1183）。",
    "line6_info": "取数与跳转全部经由原版脚本函数 / 只读 DB 查询，不写入存档与业务数据。",
    "line7_info": "更多入口：系统栏第 6 按钮、生涯子导航「PCM26 实验」、车手面板按钮 80。",
    "btn_rider": "查看实现说明",
    "btn_info": "查看车手数据",
    "btn_tab7": "打开提议标签",
    "btn_tab0": "返回概览标签",
    "btn_page": "打开独立页",
    "msg_select": "SelectTab",
    "msg_display": "DisplayDialBox",
}

# --- 独立页交互（v0.5.0 / v0.7.0 工具台） ------------------------------------
PAGE_BUTTON_NAME = "PCM26_PageButton"
PAGE_CLICK_ID = 77
PAGE_MODE_KEY = "pcm26_page_mode"          # 私有 env：0=工具台，1=实现细节页
PAGE_DETAIL_TEXTS = {
    "page_hero_1": "入口：header_System 第 6 个按钮 → click id 5 → DisplayDialBox(0x7FFE)",
    "page_detail_1": "路由：NewDialbox 拦截 0x7FFE → 原版 NewDialbox_OptionMenu 选用 PCM26NativePage.xml",
    "page_title_1": "交互：OptionMenu_OnClickId 入口钩子拦截 click id 77",
    "page_body_1": "本页由 cOptionMenu 驱动；点击按钮只重填 4 个 Caption，不写任何设置或存档。",
    "page_btn_overview": "查看实现细节",
    "page_btn_detail": "返回工具台",
    "season_prefix": "当前赛季：",
    "season_mid": " 年 · 我的车队：",
    "no_team": "未进入生涯模式",
    "no_wallet": "—",
    "date_prefix": "当前日期：",
    "date_mid1": " 年 ",
    "date_mid2": " 月 ",
    "date_suffix": " 日",
    "wallet_prefix": "车队余额：",
    "date_info": "日期：DateYMD_GetCurrentYear / Month / Day（EXT 1235 / 1236 / 1237）",
    "wallet_info": "余额：BilanFinance_iGetCurrentBalance（ICALL 0x2C8A19，只读 DB 查询）",
    "btn_jump_home": "生涯主页",
    "btn_jump_infra": "设施",
    "btn_jump_sponsor": "赞助商",
    "btn_jump_finance": "财务",
    "btn_jump_nation": "国家队",
    "msg_subpage": "DisplaySubPage",
}

# --- 工具台跨页跳转按钮（v0.8.0） ------------------------------------------
# click id -> (Widget 名, 目标全局槽, 文案键)；全局槽取值来自 NewSubPage 分派表
PAGE_JUMP_BUTTONS = (
    ("PCM26_JumpHomeButton", 78, 12248, "btn_jump_home"),     # New_Main_Page_Dashboard
    ("PCM26_JumpInfraButton", 79, 12263, "btn_jump_infra"),   # New_Main_Page_Infrastructure
    ("PCM26_JumpSponsorButton", 80, 12264, "btn_jump_sponsor"),  # New_Main_Page_Sponsors
    ("PCM26_JumpFinanceButton", 81, 12268, "btn_jump_finance"),  # New_Main_Page_BilanFinancier
    ("PCM26_JumpNationButton", 82, 12273, "btn_jump_nation"),  # New_Main_Page_SelectNatTeam
)
PAGE_DATE_CAPTION = "PCM26_Date_Caption"
PAGE_DATE_TAG = "PCM26_Date_Tag"
PAGE_WALLET_CAPTION = "PCM26_Wallet_Caption"
PAGE_WALLET_TAG = "PCM26_Wallet_Tag"
PAGE_PERSIST_BUTTON = "PCM26_PersistButton"
PAGE_PERSIST_CLICK_ID = 83
PAGE_PERSIST_BTN_TEXT = "计数 +1"

# --- 生涯页子导航新入口（v0.6.0） -------------------------------------------
CAREER_HEADER_XML_PATH = "PCM/Content/Gui/Components/header-career-procyclist.xml"
CAREER_HEADER_SOURCE = Path(__file__).resolve().parents[1] / "assets" / "header-career-procyclist.xml"
SUBMENU_WIDGET = "PCM26_SubEntry"
SUBMENU_TEMPLATE = "header_SubMenuButton"
SUBMENU_LABEL = "PCM26 实验"
SUBMENU_MSG_FIT = "ButtonFitToText"
SUBMENU_SYSTEMBAR = "SystemBar"
SUBMENU_CLICK_ID = 81

# --- 多人头部新入口（v0.8.0） ------------------------------------------------
MULTI_HEADER_XML_PATH = "PCM/Content/Gui/Components/header-multiplayer.xml"
MULTI_HEADER_SOURCE = Path(__file__).resolve().parents[1] / "assets" / "header-multiplayer.xml"

# --- 合同续约谈判增强（v0.9.0） ----------------------------------------------
# 入口：覆盖 sp_career_world_riders_contract.xml，在 ProposeButton 左侧加一个
# 原生 `_Button0` 控件 PCM26_NegoButton；New_TabRiders_ContractPanel 里把它
# 绑到 root（interface 730 → TabRiders_ContractPanel_OnClickId）的 click id 82。
# 点击后把页面模式置 2 并弹既有 0x7FFE 独立页；独立页复用 PCM26NativePage.xml，
# 在「谈判桌」模式下重绘 6 个 Caption 并把 6 个按钮改作谈判操作。
CONTRACT_XML_NAME = "sp_career_world_riders_contract"
CONTRACT_XML_PATH = f"PCM/Content/Gui/Components/{CONTRACT_XML_NAME}.xml"
CONTRACT_XML_SOURCE = Path(__file__).resolve().parents[1] / "assets" / f"{CONTRACT_XML_NAME}.xml"
NEGO_BUTTON_NAME = "PCM26_NegoButton"
NEGO_BUTTON_TAG = "ButtonText_Tag"
NEGO_BUTTON_LABEL = "PCM26 还价"
NEGO_BUTTON_SIGNED_LABEL = "该车手已签约"   # v0.9.2 P0：已签约(status=4)时拒绝再开谈判桌
NEGO_CLICK_ID = 82
NEGO_PAGE_MODE = 2          # page_mode 的第三态：续约谈判桌

# 谈判状态（全部存私有 env，仅本次运行有效）
NEGO_ENV_KEYS = (
    "pcm26_nego_rider",   # 当前车手 ID
    "pcm26_nego_ask",     # 对方当前要价（€/月）
    "pcm26_nego_floor",   # 我方最低出价（对方心理底线）
    "pcm26_nego_wage",    # 我方当前报价（€/月）
    "pcm26_nego_years",   # 我方年限 1..5
    "pcm26_nego_role",    # 我方角色 0..6
    "pcm26_nego_tries",   # 剩余回合（耐心计数）
    "pcm26_nego_step",    # 每回合让价步长（€/月）
    "pcm26_nego_state",   # 0=进行中 1=对方接受 2=谈崩 3=已签约落盘
    "pcm26_nego_msg",     # 提示码：0 待报价 1 被拒还价 2 接受 3 谈崩 4 已签约 5 写入失败
    "pcm26_nego_bonus",   # 年限/角色综合估值加成（±step）
    "pcm26_nego_offer",   # v0.14.0 当前谈判对应的 0xAFF 报价行 ID（0=未建/失败），供原生同步
)
NEGO_PROBE_KEYS = ()
NEGO_TEXTS = {
    "nego_title": "PCM26 续约谈判",
    "k_prefix": "车手：",
    "sep": " · ",
    "suffix_age": " 岁",
    "id_pre": "（ID ",
    "id_suf": "）",
    "nego_hint": "工资/年限/角色都会影响对方估值；每次提交消耗 1 回合诚意，综合估值达到要价即成交；成交后再点主按钮签约落盘。",
    "nego_body": "PCM26 谈判桌：成交后主按钮变「签约落盘」，按谈妥条件写报价行并调用原生 SignContract 签约。",
    "nego_bonus": " · 综合加成 ",
    "nego_msg0": "等待你的报价。",
    "nego_msg1": "对方不接受，已还价。",
    "nego_msg2": "对方接受了这个报价：再点一次主按钮即可签约写入存档。",
    "nego_msg3": "谈判破裂：对方失去耐心。",
    "nego_msg4": "已签约落盘：合同已写入存档。",
    "nego_msg5": "签约失败：未能创建或写入报价行。",
    "nego_signed_hint": NEGO_BUTTON_SIGNED_LABEL,
    "nego_ask": "对方要价：",
    "nego_pat": " · 诚意还剩：",
    "nego_round_unit": " 回合",
    "nego_offer": "我方报价：",
    "nego_eur": " €/月",
    "nego_years": " · 年限 ",
    "nego_year_unit": " 年",
    "nego_role": " · 角色 ",
    "nego_resp": "对方回应：",
    "btn_submit": "提交报价",
    "btn_sign": "签约落盘",
    "btn_signed": "已签约",
    "btn_wage_down": "工资 -",
    "btn_wage_up": "工资 +",
    "btn_years_down": "年限 -1",
    "btn_years_up": "年限 +1",
    "btn_role_next": "换角色",
    # v0.11.0 谈判信誉/冷却
    "rep_label": " · 谈判信誉 ",
    "nego_cool_hint": "谈判冷却中",
    # v0.14.0 谈判账本（成交/谈崩累计）
    "deals_label": " · 成交 ",
    "busts_label": " · 谈崩 ",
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
ICALL_GET_AGE_AT_BEGINNING = 0x8A5A6  # GetCyclistAgeAtBeginning(riderId) -> int（年初年龄）
ICALL_GET_NEXT_SEASON_TEAM = 0x8A174   # GetCyclistNextSeasonTeam(riderId) -> str（下赛季车队名）
ICALL_GET_CURRENT_PAGE = 0x43AD56      # GetCurrentPage() -> page（DisplayDialBox 第 3 参）
ICALL_GET_MY_SEASON_TEAM_ID = 0x8AA91  # GetMySeasonTeamId() -> int（我的车队 id）
ICALL_RETRIEVE_TEAM_NAME = 0x211E3F    # RetrieveTeamName(teamId) -> str（车队名）
EXT_GET_SIZE = 1182           # GameManager_GetSize(riderId) -> int（身高 cm）
EXT_GET_WEIGHT = 1183         # GameManager_GetWeight(riderId) -> int（体重 kg）
EXT_GET_CURRENT_YEAR = 1235   # DateYMD_GetCurrentYear() -> int
EXT_GET_CURRENT_MONTH = 1236  # DateYMD_GetCurrentMonth() -> int
EXT_GET_CURRENT_DAY = 1237    # DateYMD_GetCurrentDay() -> int
EXT_DATE_CURRENT = 1234       # DateYMD_GetCurrentDate() -> int（原生报价行 0xA08 同款；格式 YYYYMMDD）
EXT_DATE_ADD_DAY = 1241       # DateYMD_AddDay(date, days) -> date（date 先压栈，days 后，见 0x96090 调用点）
EXT_DATE_GET_YEAR = 1242      # DateYMD_GetYear(date) -> int
EXT_DATE_GET_MONTH = 1243     # DateYMD_GetMonth(date) -> int
EXT_DATE_GET_DAY = 1244       # DateYMD_GetDay(date) -> int
EXT_FTOI = 44                 # ftoi(float) -> int
EXT_GET_CONTRACT_WISHES = 801  # GameManager_GetCyclistContractWishes(riderId, criterion) -> float
EXT_GET_CONTRACT_PATIENCE = 802  # GameManager_GetCyclistContractPatienceCount(riderId) -> int
EXT_GET_WAGE_DEMAND = 990     # GameManager_GetCyclistWageDemand(riderId) -> int（原生薪资诉求）
EXT_DB_ADD_ROW = 205          # DB_AddRow(DB, table, 1) -> new row id
EXT_JOIN = 218                # Join(DB, col) -> handle
EXT_JOIN_I_FIND = 235         # Join_iFind(handle, 1, value) -> row id or -1/0
EXT_JOIN_SZ_FIND = 236        # Join_szFind(handle, 1, str) -> row id or -1/0
EXT_JOIN_I_GET = 239          # Join_iGet(handle, 1, key) -> int
EXT_JOIN_F_GET = 240          # Join_fGet(handle, 1, key) -> float
EXT_JOIN_I_SET = 246          # Join_iSet(handle, 1, key, value)
EXT_JOIN_SZ_SET = 248         # Join_szSet(handle, 1, key, str)
ICALL_CONTRACT_SET_STATUS = 0x3A593E  # Contract_SetOfferStatus(offerId, status) → 4 时原生 SignContract
ICALL_ACQUIRE_OFFER_ID = 0x3A5BEC     # AcquireOfferId(riderId) -> offerId（在 0xAFF 建行并初始化）
EXT_DB_SYNC = 177                     # Database_SendSynchronization(GLOBAL[10974])（写库后同步）
ICALL_GET_CONTRACT_ROLE_NAME = 0x3A6CF4  # GetContractRoleName(role) -> 本地化角色名
# 0xAFF DYN_contract_cyclist_offer 列位（按 OnPropose 写库顺序与 PDB 表结构核对）
DB_COL_OFFER_CYCLIST = 0xA01       # fkIDcyclist
DB_COL_OFFER_TEAM = 0xA02          # fkIDteam
DB_COL_OFFER_STATUS = 0xA03        # statut（4=已签约 5=对方接受 6=新建 8=被拒）
DB_COL_OFFER_WAGE = 0xA04          # wage
DB_COL_OFFER_YEARS = 0xA05         # num_years
DB_COL_OFFER_DATE = 0xA08          # date_resolve（OnPropose 写当前日期）
DB_COL_OFFER_PATIENCE = 0xA0C      # patience
DB_COL_OFFER_ROLE = 0xA0D          # iRole（新建行 42 为未报价哨兵）
ICALL_GET_CURRENT_BALANCE = 0x2C8A19  # BilanFinance_iGetCurrentBalance() -> int（只读）
DB_GLOBAL_SLOT = 10972        # GLOBAL[10972]：生涯状态相关对象（余额守卫沿用 v0.8 实测）
DB_ROOT_SLOT = 10974          # GLOBAL[10974]：DB 根对象（原生 Join(DB, col) 的基对象）
# --- P1 自有持久化字段登记（GAM_procyclist_data 键值表；详见 notes.md §17） ----
# 原生已用字符串键如 'Warning_'、空串，整数键 10/21 等；我方统一用 PCM26_ 前缀。
# 只存小整数/位图，按单键或 riderId 索引，写后必须 EXT 177 同步。
PERSIST_TABLE = T_PROC_DATA       # GAM_procyclist_data（0xCBFF，共享服务层登记）
PERSIST_COL_KEY = COL_PD_CONST    # CONSTANT（0xCB01，字符串键）
PERSIST_COL_VALUE = COL_PD_VALUE  # value（0xCB02，整数值）
PERSIST_KEY_DAY_TURNS = "PCM26_dayturn_count"   # 日推进累计次数（事件钩子每次 +1）
PERSIST_ENV_ROW = "pcm26_persist_row"           # 私有 env 暂存行 id（不占帧 slot）
PERSIST_ENV_VAL = "pcm26_persist_val"           # 私有 env 暂存整数值
PERSIST_ENV_KEYS = (PERSIST_ENV_ROW, PERSIST_ENV_VAL)
PERSIST_PREFIX = "PCM26 持久化：日推进 "
# --- v0.11.0 谈判信誉/冷却（同为 GAM_procyclist_data 键值；详见 notes.md §19）----
PERSIST_KEY_NEGO_REP = "PCM26_nego_rep"          # 球队级谈判信誉（int，钳制 -3..+3，缺行=0）
PERSIST_KEY_NEGO_CD_PREFIX = "PCM26_nego_cd_"    # 每车手冷却到期日键前缀 = 前缀 + itoa(riderId)
NEGO_REP_MIN, NEGO_REP_MAX = -3, 3               # 信誉上下限
NEGO_CD_DAYS = 21                                # 谈崩后该车手冷却天数（DateYMD_AddDay）
NEGO_REP_TRIES_MAX = 2                           # 信誉对诚意回合的最大修正（±N）
# --- v0.14.0 谈判账本 + 原生 0xAFF 报价行同步（详见 notes.md §23）----------
PERSIST_KEY_NEGO_DEALS = "PCM26_nego_deals"      # 累计成交笔数（int）
PERSIST_KEY_NEGO_BUSTS = "PCM26_nego_busts"      # 累计谈崩笔数（int）
PERSIST_KEY_REL_PREFIX = "PCM26_rel_"            # 每车手关系分键前缀 = 前缀 + itoa(riderId)
NEGO_REL_MIN, NEGO_REL_MAX = -3, 3               # 车手关系上下限（成交 +1 / 谈崩 -1）
OFFER_STATUS_ACCEPTED = 5                        # 0xA03：对方接受（原生同义）
OFFER_STATUS_BREACH = 8                          # 0xA03：破裂（原生同义）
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
# OptionMenu_OnClickId 入口（LOCAL[1]→GetData→slot[2] 起 54B 全码唯一）
SITE_PAGE_CLICK = (
    0x225CE3,
    "0201000000040100000f6e010000010017020000000401000048280100000200000000"
    "0401000002dd300000040000002a15fb5d2200",
)
# PageHeader_BuildGameHeader: 'Submenus' → slot[5] 写入之后（0x3F2D72 起 26B 全码唯一）
SITE_HEADER_SUB = (
    0x3F2D72,
    "0205000000040100000fc9010000010028170600000004010000",
)
# New_TabRiders_ContractPanel: ProposeButton 绑定存储之后（0x3A2931 起 54B 全码唯一）
SITE_CONTRACT_BIND = (
    0x3A2931,
    "48680000000b0200000004010000040c000000027f0000271b05b71400000248"
    "0d0000040000000f0e02000001000f4c010000030001",
)
# TabRiders_ContractPanel_OnClickId 入口（GetThis .. data 取得，0x3A3664 起 51B 全码唯一）
SITE_CONTRACT_CLICK = (
    0x3A3664,
    "0fe2010000000017010000000401000048120100000201000000040100000f6e"
    "01000001001702000000040100004814010000",
)
# System_CM5_OnDayTurn: EXT 915 GameManager_DayTurn 之后、ICALL 0x203C20 SaveDatabase 之前
# （13B 全码唯一；此时日期已推进，我方持久化写入紧接原生保存落盘）
SITE_DAY_TURN = (0x21AF24, "0148720700000d203c20000000")

# 返回/继续地址
RET_MENU_CLICK = 0x3EAC92
RET_NEW_DIALBOX = 0x4355A2
RET_XML_CHOICE = 0x224188
RET_TITLE_CAPTIONS = 0x2242C5
RET_RIDER_SELECT = 0x3B6069      # TabRiders_OnSelectTab 收尾：50; 11 03000000
RET_RIDER_CLICK = 0x3B1F77       # TabRiders_OnClickId 收尾：50; 11 04000000
RET_PAGE_CLICK = 0x2262CF        # OptionMenu_OnClickId 收尾：50; 11 09000000
RET_CONTRACT_CLICK = 0x3A38BB    # TabRiders_ContractPanel_OnClickId 收尾：50; 11 04000000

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
    PAGE_DATE_CAPTION: PAGE_DATE_TAG,
    PAGE_WALLET_CAPTION: PAGE_WALLET_TAG,
    "PCM26_Persist_Caption": "PCM26_Persist_Tag",
}


def _check_nodes(root: ET.Element) -> tuple[set[str], set[str]]:
    """公共节点白名单检查，返回 (Name 集合, Tag 集合)。"""
    names: set[str] = set()
    tags: set[str] = set()
    for node in root.iter():
        if node.tag not in ALLOWED_TAGS:
            raise BuildError(f"未登记 XML 节点: {node.tag}")
        if "Name" in node.attrib:
            if node.attrib["Name"] in names:
                raise BuildError(f"XML 控件 Name 重复: {node.attrib['Name']}")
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
    if PAGE_BUTTON_NAME not in names:
        raise BuildError(f"独立页缺少交互按钮 {PAGE_BUTTON_NAME}")
    if PAGE_PERSIST_BUTTON not in names:
        raise BuildError(f"独立页缺少持久化自检按钮 {PAGE_PERSIST_BUTTON}")
    for btn_name, _cid, _gslot, _key in PAGE_JUMP_BUTTONS:
        if btn_name not in names:
            raise BuildError(f"独立页缺少跳转按钮 {btn_name}")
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
    for btn_name in RIDER_BUTTON_NAMES:
        if btn_name not in names:
            raise BuildError(f"标签面板缺少交互按钮 {btn_name}")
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


def validate_career_header_xml(text: str) -> ET.Element:
    """校验覆写的生涯页头部 XML：保留原 5 个子导航按钮容器，追加 PCM26_SubEntry。"""
    root = ET.fromstring(text)
    if root.tag != "header-career-procyclist":
        raise BuildError(f"生涯页头部 XML 根标签应为 header-career-procyclist: {root.tag}")
    names = {n.attrib["Name"] for n in root.iter() if "Name" in n.attrib}
    required = {"SystemBar", "Submenus", "Interruption", SUBMENU_WIDGET}
    if not required <= names:
        raise BuildError(f"生涯页头部缺少必需节点: {sorted(required - names)}")
    widget = next((n for n in root.iter("Widget")
                   if n.attrib.get("Name") == SUBMENU_WIDGET), None)
    if widget is None or widget.attrib.get("WidgetName") != SUBMENU_TEMPLATE:
        raise BuildError(f"{SUBMENU_WIDGET} 应使用 {SUBMENU_TEMPLATE} 模板")
    return root


def validate_multiplayer_header_xml(text: str) -> ET.Element:
    """校验覆写的多人头部 XML：保留 SystemBar/Submenus，追加 PCM26_SubEntry。"""
    root = ET.fromstring(text)
    if root.tag != "header-multiplayer":
        raise BuildError(f"多人头部 XML 根标签应为 header-multiplayer: {root.tag}")
    names = {n.attrib["Name"] for n in root.iter() if "Name" in n.attrib}
    required = {"SystemBar", "Submenus", SUBMENU_WIDGET}
    if not required <= names:
        raise BuildError(f"多人头部缺少必需节点: {sorted(required - names)}")
    widget = next((n for n in root.iter("Widget")
                   if n.attrib.get("Name") == SUBMENU_WIDGET), None)
    if widget is None or widget.attrib.get("WidgetName") != SUBMENU_TEMPLATE:
        raise BuildError(f"{SUBMENU_WIDGET} 应使用 {SUBMENU_TEMPLATE} 模板")
    return root


def validate_contract_xml(text: str) -> ET.Element:
    """校验覆写的合同面板 XML：保留原版节点，DiscussContract_Group 内多一个 PCM26 按钮。"""
    root = ET.fromstring(text)
    if root.tag != CONTRACT_XML_NAME:
        raise BuildError(f"合同面板 XML 根标签应为 {CONTRACT_XML_NAME}: {root.tag}")
    names = {n.attrib["Name"] for n in root.iter() if "Name" in n.attrib}
    required = {"StartContract_Group", "DiscussContract_Group", "InfoSituation",
                "ProposeButton", NEGO_BUTTON_NAME}
    if not required <= names:
        raise BuildError(f"合同面板缺少必需节点: {sorted(required - names)}")
    btn = next((n for n in root.iter("Widget")
                if n.attrib.get("Name") == NEGO_BUTTON_NAME), None)
    if btn is None or btn.attrib.get("WidgetName") != "_Button0":
        raise BuildError(f"{NEGO_BUTTON_NAME} 应使用 _Button0 模板")
    return root


class NativeUIModule(Module):
    id = "native_ui"
    version = "0.14.0"

    def __init__(self):
        # 统一 LF，避免 Windows 检出 CRLF 导致 pak 内容哈希漂移
        self.xml_text = XML_SOURCE.read_text("utf8").replace("\r\n", "\n")
        self.header_text = HEADER_SOURCE.read_text("utf8").replace("\r\n", "\n")
        self.rider_text = RIDER_XML_SOURCE.read_text("utf8").replace("\r\n", "\n")
        self.career_text = CAREER_HEADER_SOURCE.read_text("utf8").replace("\r\n", "\n")
        self.multi_text = MULTI_HEADER_SOURCE.read_text("utf8").replace("\r\n", "\n")
        self.contract_text = CONTRACT_XML_SOURCE.read_text("utf8").replace("\r\n", "\n")
        validate_xml(self.xml_text)
        validate_header_xml(self.header_text)
        validate_rider_tab_xml(self.rider_text)
        validate_career_header_xml(self.career_text)
        validate_multiplayer_header_xml(self.multi_text)
        validate_contract_xml(self.contract_text)

    def pak_files(self) -> dict[str, bytes]:
        return {
            XML_PAK_PATH: self.xml_text.encode("utf8"),
            HEADER_XML_PATH: self.header_text.encode("utf8"),
            RIDER_XML_PAK_PATH: self.rider_text.encode("utf8"),
            CAREER_HEADER_XML_PATH: self.career_text.encode("utf8"),
            MULTI_HEADER_XML_PATH: self.multi_text.encode("utf8"),
            CONTRACT_XML_PATH: self.contract_text.encode("utf8"),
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
        ctx.set_text(hero_text, "PCM26 工具台 · 只读原生信息")
        ctx.set_text(detail_name, "PCM26_Detail_Caption")
        ctx.set_text(detail_tag, "PCM26_Detail_Tag")
        ctx.set_text(detail_text, "由系统栏新增原生按钮触发，沿用 Gui_CManager 与 BuildComponentFromFile 构建")
        ctx.set_text(bottom_name, "PCM26_Title_Caption")
        ctx.set_text(bottom_tag, "PCM26_Title_Tag")
        ctx.set_text(bottom_text, "入口：系统栏第 6 按钮 / 生涯子导航「PCM26 实验」/ 车手面板按钮 80")
        ctx.set_text(body_name, "PCM26_Body_Caption")
        ctx.set_text(body_tag, "PCM26_Body_Tag")
        ctx.set_text(body_text, "页面按钮可在 工具台 与 实现细节 之间切换；数据取自原生 getter（只读）。")
        ctx.set_text(window_sid, "Window_Group")
        ctx.set_text(hidden_sid, HIDDEN_STATE)

        captions = (
            (hero_name, hero_tag, hero_text),
            (detail_name, detail_tag, detail_text),
            (bottom_name, bottom_tag, bottom_text),
            (body_name, body_tag, body_text),
        )

        # --- 车手资料页扩展标签（v0.3.0）：新字符串槽 -------------------------
        (rider_xml_sid, rider_msg_sid, rider_label_sid) = ctx.alloc_pool(3)
        ctx.set_text(rider_xml_sid, RIDER_XML_NAME)
        ctx.set_text(rider_msg_sid, RIDER_TAB_MSG)
        ctx.set_text(rider_label_sid, RIDER_TAB_LABEL)
        cap_sids = ctx.alloc_pool(len(RIDER_CAPTIONS) * 3)
        rider_caps = [cap_sids[i:i + 3] for i in range(0, len(cap_sids), 3)]
        for (name, tag, text), slots in zip(RIDER_CAPTIONS, rider_caps):
            ctx.set_text(slots[0], name)
            ctx.set_text(slots[1], tag)
            ctx.set_text(slots[2], text)

        r_l1_name, r_l1_tag = rider_caps[1][0], rider_caps[1][1]
        r_l2_name, r_l2_tag = rider_caps[2][0], rider_caps[2][1]
        r_l3_name, r_l3_tag = rider_caps[3][0], rider_caps[3][1]
        r_l4_name, r_l4_tag = rider_caps[4][0], rider_caps[4][1]
        r_l5_name, r_l5_tag = rider_caps[5][0], rider_caps[5][1]
        r_l6_name, r_l6_tag = rider_caps[6][0], rider_caps[6][1]
        r_l7_name, r_l7_tag = rider_caps[7][0], rider_caps[7][1]
        r_l8_name, r_l8_tag = rider_caps[8][0], rider_caps[8][1]
        r_l9_name, r_l9_tag = rider_caps[9][0], rider_caps[9][1]

        # --- v0.4.0/v0.5.0：动态文案 / 按钮 / 模式 env 字符串槽 --------------
        lit_keys = list(RIDER_TEXTS)
        lit_sids = ctx.alloc_pool(len(lit_keys) + 3)
        rider_lits = dict(zip(lit_keys, lit_sids))
        r_btn_name, r_btn_tag, r_mode_key = lit_sids[-3:]
        for key, text in RIDER_TEXTS.items():
            ctx.set_text(rider_lits[key], text)
        ctx.set_text(r_btn_name, RIDER_BUTTON_NAME)
        ctx.set_text(r_btn_tag, RIDER_BUTTON_TAG)
        ctx.set_text(r_mode_key, RIDER_MODE_KEY)

        # --- v0.5.0：车手面板额外按钮 + 独立页交互字符串槽 -------------------
        (r_btn2_name, r_btn3_name, r_btn4_name,
         page_btn_name, page_mode_key,
         pg_hero1, pg_detail1, pg_title1, pg_body1,
         pg_btn_overview, pg_btn_detail,
         submenu_widget_sid, submenu_label_sid, submenu_fit_sid,
         submenu_bar_sid, pg_season_prefix, pg_season_mid) = ctx.alloc_pool(17)
        ctx.set_text(r_btn2_name, RIDER_BUTTON2_NAME)
        ctx.set_text(r_btn3_name, RIDER_BUTTON3_NAME)
        ctx.set_text(r_btn4_name, RIDER_BUTTON4_NAME)
        ctx.set_text(page_btn_name, PAGE_BUTTON_NAME)
        ctx.set_text(page_mode_key, PAGE_MODE_KEY)
        ctx.set_text(submenu_widget_sid, SUBMENU_WIDGET)
        ctx.set_text(submenu_label_sid, SUBMENU_LABEL)
        ctx.set_text(submenu_fit_sid, SUBMENU_MSG_FIT)
        ctx.set_text(submenu_bar_sid, SUBMENU_SYSTEMBAR)
        ctx.set_text(pg_season_prefix, PAGE_DETAIL_TEXTS["season_prefix"])
        ctx.set_text(pg_season_mid, PAGE_DETAIL_TEXTS["season_mid"])
        for sid, key in zip((pg_hero1, pg_detail1, pg_title1, pg_body1),
                            ("page_hero_1", "page_detail_1", "page_title_1", "page_body_1")):
            ctx.set_text(sid, PAGE_DETAIL_TEXTS[key])
        page_detail = (pg_hero1, pg_detail1, pg_title1, pg_body1)
        ctx.set_text(pg_btn_overview, PAGE_DETAIL_TEXTS["page_btn_overview"])
        ctx.set_text(pg_btn_detail, PAGE_DETAIL_TEXTS["page_btn_detail"])

        # --- v0.8.0：工具台日期/余额/跨页跳转字符串槽 --------------------------
        (pd_date_name, pd_date_tag, pd_wallet_name, pd_wallet_tag,
         pd_date_pre, pd_date_m1, pd_date_m2, pd_date_suf, pd_wallet_pre,
         pd_date_info, pd_wallet_info, pd_msg_subpage,
         pd_no_team, pd_no_wallet) = ctx.alloc_pool(14)
        ctx.set_text(pd_date_name, PAGE_DATE_CAPTION)
        ctx.set_text(pd_date_tag, PAGE_DATE_TAG)
        ctx.set_text(pd_wallet_name, PAGE_WALLET_CAPTION)
        ctx.set_text(pd_wallet_tag, PAGE_WALLET_TAG)
        for sid, key in ((pd_date_pre, "date_prefix"), (pd_date_m1, "date_mid1"),
                         (pd_date_m2, "date_mid2"), (pd_date_suf, "date_suffix"),
                         (pd_wallet_pre, "wallet_prefix"), (pd_date_info, "date_info"),
                         (pd_wallet_info, "wallet_info"), (pd_msg_subpage, "msg_subpage"),
                         (pd_no_team, "no_team"), (pd_no_wallet, "no_wallet")):
            ctx.set_text(sid, PAGE_DETAIL_TEXTS[key])
        jump_sids = ctx.alloc_pool(len(PAGE_JUMP_BUTTONS) * 2)
        jump_btns = []
        for i, (btn_name, click_id, gslot, label_key) in enumerate(PAGE_JUMP_BUTTONS):
            name_sid, label_sid = jump_sids[i * 2], jump_sids[i * 2 + 1]
            ctx.set_text(name_sid, btn_name)
            ctx.set_text(label_sid, PAGE_DETAIL_TEXTS[label_key])
            jump_btns.append((name_sid, click_id, gslot, label_sid))

        # --- v0.9.0：续约谈判字符串槽 ---------------------------------------
        (nego_btn_name_sid, nego_btn_tag_sid, nego_btn_label_sid,
         nego_title_sid) = ctx.alloc_pool(4)
        ctx.set_text(nego_btn_name_sid, NEGO_BUTTON_NAME)
        ctx.set_text(nego_btn_tag_sid, NEGO_BUTTON_TAG)
        ctx.set_text(nego_btn_label_sid, NEGO_BUTTON_LABEL)
        ctx.set_text(nego_title_sid, NEGO_TEXTS["nego_title"])
        nego_key_sids = ctx.alloc_pool(len(NEGO_ENV_KEYS))
        nego_keys = dict(zip(NEGO_ENV_KEYS, nego_key_sids))
        for key, sid in nego_keys.items():
            ctx.set_text(sid, key)
        nego_lit_list = ctx.alloc_pool(len(NEGO_TEXTS))
        nego_lit = dict(zip(NEGO_TEXTS, nego_lit_list))
        for key, sid in nego_lit.items():
            ctx.set_text(sid, NEGO_TEXTS[key])

        # --- v0.10.0：自有持久化键值表 + 日推进钩子字符串槽 -------------------
        (persist_name_sid, persist_tag_sid, persist_key_sid,
         persist_row_sid, persist_val_sid, persist_prefix_sid,
         persist_btn_name_sid, persist_btn_sid,
         persist_btn_nego_sid, persist_rep_key_sid,
         persist_cd_prefix_sid,
         persist_deals_key_sid, persist_busts_key_sid,
         persist_rel_prefix_sid) = ctx.alloc_pool(14)
        ctx.set_text(persist_name_sid, "PCM26_Persist_Caption")
        ctx.set_text(persist_tag_sid, "PCM26_Persist_Tag")
        ctx.set_text(persist_key_sid, PERSIST_KEY_DAY_TURNS)
        ctx.set_text(persist_row_sid, PERSIST_ENV_ROW)
        ctx.set_text(persist_val_sid, PERSIST_ENV_VAL)
        ctx.set_text(persist_prefix_sid, PERSIST_PREFIX)
        ctx.set_text(persist_btn_name_sid, PAGE_PERSIST_BUTTON)
        ctx.set_text(persist_btn_sid, PAGE_PERSIST_BTN_TEXT)
        ctx.set_text(persist_btn_nego_sid, "自用计数")
        ctx.set_text(persist_rep_key_sid, PERSIST_KEY_NEGO_REP)
        ctx.set_text(persist_cd_prefix_sid, PERSIST_KEY_NEGO_CD_PREFIX)
        ctx.set_text(persist_deals_key_sid, PERSIST_KEY_NEGO_DEALS)
        ctx.set_text(persist_busts_key_sid, PERSIST_KEY_NEGO_BUSTS)
        ctx.set_text(persist_rel_prefix_sid, PERSIST_KEY_REL_PREFIX)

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

        # 2) MainMenuButtons_OnClickId: id 5（系统栏按钮）或 id 81（生涯子导航按钮）
        #    → DisplayDialBox(GetCurrentPage(), 0x7FFE)
        #    非本模块路径自然落入 wrap 链尾蹦床，重放原 24 字节（绝不跳回被覆写的钩子入口）
        click = ctx.block("menu_entry_click")
        vm.if_eq(click, lambda a: a.val(0), ENTRY_CLICK_ID, "ours")
        vm.if_eq(click, lambda a: a.val(0), SUBMENU_CLICK_ID, "ours")
        click.jmp_label("skip")  # 交由链尾重放
        click.label("ours")
        vm.env_set_int(click, page_mode_key, lambda a: a.imm(0))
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

        # --- v0.7.0 独立页工具台助手 -----------------------------------------
        def fill_root_caption(a, name_sid, tag_sid, emit_text):
            """根组件(slot[1]) 树内找 Caption → 写 Tag → ReplaceLocalizationTag。"""
            a.frame(1)
            a.string(name_sid)
            a.call(EXT_COMPONENT_FIND, 2)
            a.string(tag_sid)
            emit_text(a)
            a.call(EXT_REPLACE_LOCALIZATION_TAG, 3)
            a.pop()

        # --- v0.10.0：自有持久化读写（GAM_procyclist_data 键值表） ------------
        # 所有标签一律 ulabel：下列助手会在多个块内展开多次（同名 label 会覆盖前一次 jmp）。
        def emit_persist_find_row(a, key_emit=None):
            """pcm26_persist_row = Join_szFind(Join(DB,0xCB01), 1, key)，未命中归一 0。

            key_emit(x) 负责压入键名字符串；缺省用 persist_key_sid（PCM26_dayturn_count）。
            """
            def find_row(x):
                x.glob(DB_ROOT_SLOT)
                x.imm(PERSIST_COL_KEY)
                x.call(EXT_JOIN, 2)
                x.glob(vm.GLOB_ONE)
                if key_emit is None:
                    x.string(persist_key_sid)
                else:
                    key_emit(x)
                x.call(EXT_JOIN_SZ_FIND, 3)

            # 注意 SetEnvironmentVariable 的栈序是 [key:string, value:string]，
            # 必须先压 key 再压 row id；反过来会让 itoa 作用在 key 上触发 wrong type 崩溃。
            vm.env_set_int(a, persist_row_sid, find_row)
            row = lambda x: vm.env_get_int(x, persist_row_sid)
            have = a.ulabel("psf_have")
            vm.if_ge(a, row, lambda x: x.imm(1), have)
            vm.env_set_int(a, persist_row_sid, lambda x: x.imm(0))
            a.label(have)

        def emit_persist_read(a, key_emit=None):
            """压入持久化小整数（无行返回 0）；调用前须保证 DB 非空。"""
            emit_persist_find_row(a, key_emit)
            row = lambda x: vm.env_get_int(x, persist_row_sid)
            zero, done = a.ulabel("pr_zero"), a.ulabel("pr_done")
            vm.if_eq(a, row, 0, zero)
            a.glob(DB_ROOT_SLOT)
            a.imm(PERSIST_COL_VALUE)
            a.call(EXT_JOIN, 2)
            a.glob(vm.GLOB_ONE)
            row(a)
            a.call(EXT_JOIN_I_GET, 3)
            a.jmp_label(done)
            a.label(zero)
            a.imm(0)
            a.label(done)

        def emit_persist_write(a, value_emit, key_emit=None):
            """按单键写小整数；无行则 DB_AddRow + 写 0xCB01 字符串键；末尾 EXT 177 同步。"""
            emit_persist_find_row(a, key_emit)
            row = lambda x: vm.env_get_int(x, persist_row_sid)
            have, done = a.ulabel("pw_have"), a.ulabel("pw_done")
            vm.if_ge(a, row, lambda x: x.imm(1), have)

            def add_row(x):
                x.glob(DB_ROOT_SLOT)
                x.imm(PERSIST_TABLE)
                x.glob(vm.GLOB_ONE)
                x.call(EXT_DB_ADD_ROW, 3)

            vm.env_set_int(a, persist_row_sid, add_row)
            # Join_szSet(join, 1, key=row_id, value=键名字符串)：与 services.sz_col 一致，
            # 不可把键名当 key、row 当 value（否则 Join_szFind 永远查不到该字段）。
            a.glob(DB_ROOT_SLOT)
            a.imm(PERSIST_COL_KEY)
            a.call(EXT_JOIN, 2)
            a.glob(vm.GLOB_ONE)
            row(a)
            if key_emit is None:
                a.string(persist_key_sid)
            else:
                key_emit(a)
            a.call(EXT_JOIN_SZ_SET, 4)
            a.pop()
            # 不跳 done：新行也要继续往下写 0xCB02 数值（v0.10.0 实机踩坑）
            a.label(have)
            a.glob(DB_ROOT_SLOT)
            a.imm(PERSIST_COL_VALUE)
            a.call(EXT_JOIN, 2)
            a.glob(vm.GLOB_ONE)
            row(a)
            value_emit(a)
            a.call(EXT_JOIN_I_SET, 4)
            a.pop()
            a.label(done)
            a.glob(DB_ROOT_SLOT)
            a.call(EXT_DB_SYNC, 1)
            a.pop()

        # --- v0.11.0 谈判信誉/冷却键发射器 ------------------------------------
        def emit_rep_key(x):
            """球队级信誉键 PCM26_nego_rep。"""
            x.string(persist_rep_key_sid)

        def emit_cd_key_from_nego_rider(x):
            """每车手冷却键 PCM26_nego_cd_<riderId>（谈判桌会话内 rider 在 nego env）。"""
            x.string(persist_cd_prefix_sid)
            nego_get("pcm26_nego_rider")(x)
            x.call(vm.EXT_ITOA, 1)
            x.cat()

        # --- v0.14.0 谈判账本键发射器 -----------------------------------------
        def emit_deals_key(x):
            """累计成交键 PCM26_nego_deals。"""
            x.string(persist_deals_key_sid)

        def emit_busts_key(x):
            """累计谈崩键 PCM26_nego_busts。"""
            x.string(persist_busts_key_sid)

        def emit_rel_key_from_nego_rider(x):
            """每车手关系键 PCM26_rel_<riderId>（谈判桌会话内 rider 在 nego env）。"""
            x.string(persist_rel_prefix_sid)
            nego_get("pcm26_nego_rider")(x)
            x.call(vm.EXT_ITOA, 1)
            x.cat()

        def emit_clamped_step(a, delta, key_emit, lo, hi):
            """按单键读 → +delta → 钳制 [lo, hi] → 写回（写后 EXT 177 由 persist_write 负责）。"""
            vm.env_set_int(a, persist_val_sid,
                           lambda x: emit_persist_read(x, key_emit=key_emit))

            def add_delta(x):
                vm.env_get_int(x, persist_val_sid)
                if delta >= 0:
                    x.imm(delta)
                    x.add()
                else:
                    x.imm(-delta)
                    x.sub()

            vm.env_set_int(a, persist_val_sid, add_delta)
            l_lo, l_norm, l_write = a.ulabel("cs_lo"), a.ulabel("cs_norm"), a.ulabel("cs_w")
            vm.if_lt(a, lambda x: vm.env_get_int(x, persist_val_sid),
                     lambda x: x.imm(lo), l_lo)
            vm.if_lt(a, lambda x: vm.env_get_int(x, persist_val_sid),
                     lambda x: x.imm(hi + 1), l_norm)
            vm.env_set_int(a, persist_val_sid, lambda x: x.imm(hi))
            a.jmp_label(l_write)
            a.label(l_lo)
            vm.env_set_int(a, persist_val_sid, lambda x: x.imm(lo))
            a.jmp_label(l_write)
            a.label(l_norm)
            a.label(l_write)
            emit_persist_write(a, lambda x: vm.env_get_int(x, persist_val_sid),
                               key_emit=key_emit)

        def emit_rep_step(a, delta):
            """谈判信誉 += delta 后钳制到 [NEGO_REP_MIN, NEGO_REP_MAX] 并写回。"""
            emit_clamped_step(a, delta, emit_rep_key, NEGO_REP_MIN, NEGO_REP_MAX)

        def emit_rel_step(a, delta):
            """车手关系 += delta 后钳制到 [NEGO_REL_MIN, NEGO_REL_MAX] 并写回（v0.14.0）。"""
            emit_clamped_step(a, delta, emit_rel_key_from_nego_rider,
                              NEGO_REL_MIN, NEGO_REL_MAX)

        def emit_counter_bump(a, key_emit):
            """累计计数 +1（成交/谈崩账本，v0.14.0）。"""
            vm.env_set_int(a, persist_val_sid,
                           lambda x: emit_persist_read(x, key_emit=key_emit))
            emit_persist_write(a, lambda x: (vm.env_get_int(x, persist_val_sid),
                                             x.imm(1), x.add()),
                               key_emit=key_emit)

        def text_persist_count(a):
            """PCM26 持久化：日推进 N · 谈判信誉 R · 成交 D · 谈崩 B（无 DB 显示占位）。"""
            a.string(persist_prefix_sid)
            no_db, done = a.ulabel("pt_nodb"), a.ulabel("pt_done")
            vm.if_eq(a, lambda x: x.glob(DB_ROOT_SLOT), 0, no_db)
            emit_persist_read(a)
            a.call(vm.EXT_ITOA, 1)
            a.cat()
            a.string(nego_lit["rep_label"])
            a.cat()
            emit_persist_read(a, key_emit=emit_rep_key)
            a.call(vm.EXT_ITOA, 1)
            a.cat()
            a.string(nego_lit["deals_label"])
            a.cat()
            emit_persist_read(a, key_emit=emit_deals_key)
            a.call(vm.EXT_ITOA, 1)
            a.cat()
            a.string(nego_lit["busts_label"])
            a.cat()
            emit_persist_read(a, key_emit=emit_busts_key)
            a.call(vm.EXT_ITOA, 1)
            a.cat()
            a.jmp_label(done)
            a.label(no_db)
            a.string(pd_no_wallet)
            a.cat()
            a.label(done)

        # --- v0.14.0 原生 0xAFF 报价行同步（0xA0C 耐心 / 0xA03 状态）----------
        def emit_offer_ensure(a):
            """保证当前 nego 车手有 0xAFF 报价行；offerId 存私有 env pcm26_nego_offer。

            先 Join_iFind(0xA01, rider)；未命中则 AcquireOfferId(rider) 建行（ICALL 0x3A5BEC）。
            """
            vm.env_set_int(a, nego_keys["pcm26_nego_offer"], lambda x: x.imm(0))
            have = a.ulabel("oe_have")

            def find_offer(x):
                x.glob(DB_ROOT_SLOT)
                x.imm(DB_COL_OFFER_CYCLIST)
                x.call(EXT_JOIN, 2)
                x.imm(1)
                nego_get("pcm26_nego_rider")(x)
                x.call(EXT_JOIN_I_FIND, 3)

            vm.env_set_int(a, nego_keys["pcm26_nego_offer"], find_offer)
            vm.if_ge(a, lambda x: vm.env_get_int(x, nego_keys["pcm26_nego_offer"]),
                     lambda x: x.imm(1), have)
            vm.env_set_int(a, nego_keys["pcm26_nego_offer"],
                           lambda x: (nego_get("pcm26_nego_rider")(x),
                                      x.icall(ICALL_ACQUIRE_OFFER_ID, 1)))
            a.label(have)

        def emit_offer_patience_inc(a):
            """原生 0xA0C iPatienceTries 读旧值 +1 写回（与原生 OnPropose 同语义）。"""
            offer = lambda x: vm.env_get_int(x, nego_keys["pcm26_nego_offer"])
            skip = a.ulabel("pi_skip")
            vm.if_lt(a, offer, lambda x: x.imm(1), skip)

            def read_pat(x):
                x.glob(DB_ROOT_SLOT)
                x.imm(DB_COL_OFFER_PATIENCE)
                x.call(EXT_JOIN, 2)
                x.glob(vm.GLOB_ONE)
                offer(x)
                x.call(EXT_JOIN_I_GET, 3)

            vm.env_set_int(a, persist_val_sid, read_pat)
            a.glob(DB_ROOT_SLOT)
            a.imm(DB_COL_OFFER_PATIENCE)
            a.call(EXT_JOIN, 2)
            a.glob(vm.GLOB_ONE)
            offer(a)
            vm.env_get_int(a, persist_val_sid)
            a.imm(1)
            a.add()
            a.call(EXT_JOIN_I_SET, 4)
            a.pop()
            a.label(skip)

        def emit_offer_sync(a):
            """写后同步（EXT 177 Database_SendSynchronization）。"""
            a.glob(DB_ROOT_SLOT)
            a.call(EXT_DB_SYNC, 1)
            a.pop()

        def emit_offer_status_write(a, status):
            """写 0xA03 状态（5=对方接受 / 8=破裂，原生同义）并同步 DB。"""
            skip = a.ulabel("ow_skip")
            vm.if_lt(a, lambda x: vm.env_get_int(x, nego_keys["pcm26_nego_offer"]),
                     lambda x: x.imm(1), skip)
            a.glob(DB_ROOT_SLOT)
            a.imm(DB_COL_OFFER_STATUS)
            a.call(EXT_JOIN, 2)
            a.glob(vm.GLOB_ONE)
            vm.env_get_int(a, nego_keys["pcm26_nego_offer"])
            a.imm(status)
            a.call(EXT_JOIN_I_SET, 4)
            a.pop()
            emit_offer_sync(a)
            a.label(skip)

        def text_page_detail(a):
            """当前赛季：<年> 年 · 我的车队：<RetrieveTeamName(id)>（非生涯/无队伍时显示占位）。

            多人/主菜单等非生涯上下文里 GetMySeasonTeamId() 不是有效队伍 id，
            直接调 RetrieveTeamName 会 Crash CyaScript（v0.8.0 实机踩坑），
            因此先用 if_ge(id, 1) 守卫，失败显示「未进入生涯模式」。
            """
            a.string(pg_season_prefix)
            a.call(EXT_GET_CURRENT_YEAR, 0)
            a.call(vm.EXT_ITOA, 1)
            a.cat()
            a.string(pg_season_mid)
            a.cat()
            has_team, team_done = a.ulabel("has_team"), a.ulabel("team_done")
            vm.if_ge(a, lambda x: x.icall(ICALL_GET_MY_SEASON_TEAM_ID, 0),
                     lambda x: x.imm(1), has_team)
            a.string(pd_no_team)
            a.cat()
            a.jmp_label(team_done)
            a.label(has_team)
            a.icall(ICALL_GET_MY_SEASON_TEAM_ID, 0)
            a.icall(ICALL_RETRIEVE_TEAM_NAME, 1)
            a.cat()
            a.label(team_done)

        def text_page_date(a):
            """当前日期：<年> 年 <月> 月 <日> 日（EXT 1235 / 1236 / 1237）。"""
            a.string(pd_date_pre)
            a.call(EXT_GET_CURRENT_YEAR, 0)
            a.call(vm.EXT_ITOA, 1)
            a.cat()
            a.string(pd_date_m1)
            a.cat()
            a.call(EXT_GET_CURRENT_MONTH, 0)
            a.call(vm.EXT_ITOA, 1)
            a.cat()
            a.string(pd_date_m2)
            a.cat()
            a.call(EXT_GET_CURRENT_DAY, 0)
            a.call(vm.EXT_ITOA, 1)
            a.cat()
            a.string(pd_date_suf)
            a.cat()

        def text_page_wallet(a):
            """车队余额：BilanFinance_iGetCurrentBalance()（只读 DB 查询）。

            非生涯上下文（多人 / 主菜单）没有经理 DB：GetMySeasonTeamId() < 1 或
            GLOBAL[10972] == 0 时显示占位，避免 Join 空 DB 崩溃。
            """
            a.string(pd_wallet_pre)
            team_ok, no_db, done = (a.ulabel("wallet_team_ok"),
                                    a.ulabel("wallet_no_db"), a.ulabel("wallet_done"))
            vm.if_ge(a, lambda x: x.icall(ICALL_GET_MY_SEASON_TEAM_ID, 0),
                     lambda x: x.imm(1), team_ok)
            a.string(pd_no_wallet)
            a.cat()
            a.jmp_label(done)
            a.label(team_ok)
            vm.if_eq(a, lambda x: x.glob(DB_GLOBAL_SLOT), 0, no_db)
            a.icall(ICALL_GET_CURRENT_BALANCE, 0)
            a.call(vm.EXT_ITOA, 1)
            a.cat()
            a.jmp_label(done)
            a.label(no_db)
            a.string(pd_no_wallet)
            a.cat()
            a.label(done)

        def set_page_btn(a, text_sid):
            a.frame(1)
            a.string(page_btn_name)
            a.call(EXT_COMPONENT_FIND, 2)
            a.string(r_btn_tag)
            a.string(text_sid)
            a.call(EXT_REPLACE_LOCALIZATION_TAG, 3)
            a.pop()

        def render_page_overview(a):
            fill_root_caption(a, hero_name, hero_tag, lambda x: x.string(hero_text))
            fill_root_caption(a, detail_name, detail_tag, text_page_detail)
            fill_root_caption(a, pd_date_name, pd_date_tag, text_page_date)
            fill_root_caption(a, pd_wallet_name, pd_wallet_tag, text_page_wallet)
            fill_root_caption(a, persist_name_sid, persist_tag_sid, text_persist_count)
            fill_root_caption(a, bottom_name, bottom_tag, lambda x: x.string(bottom_text))
            fill_root_caption(a, body_name, body_tag, lambda x: x.string(body_text))
            set_page_btn(a, pg_btn_overview)

        # --- v0.9.0 续约谈判助手 ----------------------------------------------
        def nego_get(key):
            """返回 emit 函数：压入谈判 env 整数。"""
            sid = nego_keys[key]
            return lambda a: vm.env_get_int(a, sid)

        def emit_step(a):
            """按当前要价档位压入让价步长（€/月）。"""
            end = a.ulabel("step_end")
            for th, stp in ((200000, 5000), (60000, 2000), (20000, 1000), (5000, 500)):
                nxt = a.ulabel("step_nxt")
                vm.if_lt(a, nego_get("pcm26_nego_ask"), lambda x, t=th: x.imm(t), nxt)
                a.imm(stp)
                a.jmp_label(end)
                a.label(nxt)
            a.imm(100)
            a.label(end)

        def emit_sub_step(a, base_key, op):
            nego_get(base_key)(a)
            emit_step(a)
            if op == "sub":
                a.sub()
            else:
                a.add()

        def emit_floor(a):
            """floor = max(ask - 4*step, 0)（无乘除，四连减）。"""
            zero_l, end_l = a.ulabel("flr0"), a.ulabel("flre")

            def four_step(x):
                emit_step(x)
                for _ in range(3):
                    emit_step(x)
                    x.add()

            vm.if_lt(a, nego_get("pcm26_nego_ask"), four_step, zero_l)
            nego_get("pcm26_nego_ask")(a)
            for _ in range(4):
                emit_step(a)
                a.sub()
            a.jmp_label(end_l)
            a.label(zero_l)
            a.imm(0)
            a.label(end_l)

        def emit_bonus_add(a, sign):
            def emit(x):
                nego_get("pcm26_nego_bonus")(x)
                emit_step(x)
                if sign > 0:
                    x.add()
                else:
                    x.sub()

            vm.env_set_int(a, nego_keys["pcm26_nego_bonus"], emit)

        def emit_bonus_reset(a):
            vm.env_set_int(a, nego_keys["pcm26_nego_bonus"], lambda x: x.imm(0))

        def emit_compute_bonus(a):
            """按当前年限/角色重算综合加成（±step）。

            注意：本函数会在 page_click 块内展开两次（sub_open 与 nego_redraw），
            标签必须用 ulabel 生成唯一名；固定名会被后一次 label() 覆盖，导致
            前一次展开里的 jmp 全部解析到后一份副本上（v0.9.0 曾踩此坑）。
            """
            rneg, rdone = a.ulabel("cb_rneg"), a.ulabel("cb_rdone")
            yneg, ydone = a.ulabel("cb_yneg"), a.ulabel("cb_ydone")
            emit_bonus_reset(a)
            vm.if_ge(a, nego_get("pcm26_nego_role"), lambda x: x.imm(5), rneg)
            vm.if_ge(a, nego_get("pcm26_nego_role"), lambda x: x.imm(4), rdone)
            emit_bonus_add(a, 1)
            a.jmp_label(rdone)
            a.label(rneg)
            emit_bonus_add(a, -1)
            a.label(rdone)
            vm.if_ge(a, nego_get("pcm26_nego_years"), lambda x: x.imm(4), yneg)
            vm.if_ge(a, nego_get("pcm26_nego_years"), lambda x: x.imm(3), ydone)
            emit_bonus_add(a, 1)
            a.jmp_label(ydone)
            a.label(yneg)
            emit_bonus_add(a, -1)
            a.label(ydone)

        def emit_wage_plus_bonus(a):
            nego_get("pcm26_nego_wage")(a)
            nego_get("pcm26_nego_bonus")(a)
            a.add()

        def reopen_if_accepted(a):
            """已成交后再改条件：作废成交态，回到可提交状态。"""
            ok, done = a.ulabel("ra_ok"), a.ulabel("ra_done")
            vm.if_eq(a, nego_get("pcm26_nego_state"), 1, ok)
            a.jmp_label(done)
            a.label(ok)
            vm.env_set_int(a, nego_keys["pcm26_nego_state"], lambda x: x.imm(0))
            vm.env_set_int(a, nego_keys["pcm26_nego_msg"], lambda x: x.imm(0))
            a.label(done)

        def guard_signed(a):
            """已签约落盘（state=3）后锁定调参：改条件按钮只重绘，不再改数。"""
            vm.if_eq(a, nego_get("pcm26_nego_state"), 3, "nego_redraw")

        def emit_rep_adjust_tries(a):
            """v0.11.0：按谈判信誉修正诚意回合（v0.14.0 起叠加车手关系）。

            tries = clamp(tries + clamp(rep + rel, -NEGO_REP_TRIES_MAX, +NEGO_REP_TRIES_MAX), 1, 5)
            rep/rel 先读入 persist_val，再覆写为未钳制的 tries+delta，最后写回 nego tries env。
            """
            def clamp_rep(x):
                l_lo, l_hi, l_end = x.ulabel("rad_lo"), x.ulabel("rad_hi"), x.ulabel("rad_end")
                vm.if_lt(x, lambda y: vm.env_get_int(y, persist_val_sid),
                         lambda y: y.imm(-NEGO_REP_TRIES_MAX), l_lo)
                vm.if_ge(x, lambda y: vm.env_get_int(y, persist_val_sid),
                         lambda y: y.imm(NEGO_REP_TRIES_MAX), l_hi)
                vm.env_get_int(x, persist_val_sid)
                x.jmp_label(l_end)
                x.label(l_lo)
                x.imm(-NEGO_REP_TRIES_MAX)
                x.jmp_label(l_end)
                x.label(l_hi)
                x.imm(NEGO_REP_TRIES_MAX)
                x.label(l_end)

            def tries_plus_delta(x):
                nego_get("pcm26_nego_tries")(x)
                clamp_rep(x)
                x.add()

            vm.env_set_int(a, persist_val_sid,
                           lambda x: emit_persist_read(x, key_emit=emit_rep_key))
            # v0.14.0：车手关系也计入（rep + rel）；两键均缺行时为 0
            vm.env_set_int(a, persist_val_sid,
                           lambda x: (vm.env_get_int(x, persist_val_sid),
                                      emit_persist_read(x, key_emit=emit_rel_key_from_nego_rider),
                                      x.add()))
            vm.env_set_int(a, persist_val_sid, tries_plus_delta)
            l_low, l_high, l_done = a.ulabel("rat_low"), a.ulabel("rat_high"), a.ulabel("rat_done")
            vm.if_lt(a, lambda y: vm.env_get_int(y, persist_val_sid),
                     lambda y: y.imm(1), l_low)
            vm.if_ge(a, lambda y: vm.env_get_int(y, persist_val_sid),
                     lambda y: y.imm(5), l_high)
            vm.env_set_int(a, nego_keys["pcm26_nego_tries"],
                           lambda y: vm.env_get_int(y, persist_val_sid))
            a.jmp_label(l_done)
            a.label(l_low)
            vm.env_set_int(a, nego_keys["pcm26_nego_tries"], lambda y: y.imm(1))
            a.jmp_label(l_done)
            a.label(l_high)
            vm.env_set_int(a, nego_keys["pcm26_nego_tries"], lambda y: y.imm(5))
            a.label(l_done)

        def emit_sign_contract(a):
            """成交后落盘（v0.9.1）：复刻原生 OnPropose 写库 + 原生 SetOfferStatus 签约。

            1) offerId = Join_iFind(Join(GLOBAL[10974], 0xA01), 1, rider)；
               没有既有报价行则 AcquireOfferId(rider)（ICALL 0x3A5BEC）建行。
            2) Join_iSet 写 0xA04 工资 / 0xA05 年限 / 0xA0D 角色 / 0xA08 日期
               （DateYMD_GetCurrentDate，与原生 OnPropose 完全同列同源）。
            3) Contract_SetOfferStatus(offerId, 5) 对方接受 →
               Contract_SetOfferStatus(offerId, 4)：原生内部 GameManager_SignContract
               + GameManager_TransferValidation，合同进入存档。
            成功 state=3 / msg=4；建行失败 msg=5（状态保持，可重试）。
            """
            have, fail, done = a.ulabel("sg_have"), a.ulabel("sg_fail"), a.ulabel("sg_done")
            a.glob(DB_ROOT_SLOT)
            a.imm(DB_COL_OFFER_CYCLIST)
            a.call(EXT_JOIN, 2)
            a.imm(1)
            nego_get("pcm26_nego_rider")(a)
            a.call(EXT_JOIN_I_FIND, 3)        # 未命中返回 -1；无 Join 返回 0；行 ID >= 1
            a.store(3)                        # slot[3] = 既有/新建报价行 ID
            # 注意：0x0B frame(n) 压的是槽位引用，0x02 val(n) 才是槽内数值；
            # 传给 EXT/ICALL 做整数键必须用 val(n)。
            vm.if_ge(a, lambda x: x.val(3), lambda x: x.imm(1), have)
            nego_get("pcm26_nego_rider")(a)
            a.icall(ICALL_ACQUIRE_OFFER_ID, 1)
            a.store(3)
            vm.if_lt(a, lambda x: x.val(3), lambda x: x.imm(1), fail)
            a.label(have)
            for col, key in ((DB_COL_OFFER_WAGE, "pcm26_nego_wage"),
                             (DB_COL_OFFER_YEARS, "pcm26_nego_years"),
                             (DB_COL_OFFER_ROLE, "pcm26_nego_role")):
                a.glob(DB_ROOT_SLOT)
                a.imm(col)
                a.call(EXT_JOIN, 2)
                a.imm(1)
                a.val(3)
                nego_get(key)(a)
                a.call(EXT_JOIN_I_SET, 4)
                a.pop()
            a.glob(DB_ROOT_SLOT)
            a.imm(DB_COL_OFFER_DATE)
            a.call(EXT_JOIN, 2)
            a.imm(1)
            a.val(3)
            a.call(EXT_DATE_CURRENT, 0)
            a.call(EXT_JOIN_I_SET, 4)
            a.pop()
            a.val(3)
            a.imm(5)
            a.icall(ICALL_CONTRACT_SET_STATUS, 2)
            a.pop()
            a.val(3)
            a.imm(4)
            a.icall(ICALL_CONTRACT_SET_STATUS, 2)
            a.pop()
            a.glob(DB_ROOT_SLOT)              # 写后同步（同 AcquireOfferId 尾部）
            a.call(EXT_DB_SYNC, 1)
            a.pop()
            vm.env_set_int(a, nego_keys["pcm26_nego_state"], lambda x: x.imm(3))
            vm.env_set_int(a, nego_keys["pcm26_nego_msg"], lambda x: x.imm(4))
            # v0.11.0：签约落盘成功 → 球队谈判信誉 +1（钳制 -3..+3，写 GAM_procyclist_data）
            emit_rep_step(a, 1)
            # v0.14.0：账本——该车手关系 +1、累计成交 +1
            emit_rel_step(a, 1)
            emit_counter_bump(a, emit_deals_key)
            a.jmp_label(done)
            a.label(fail)
            vm.env_set_int(a, nego_keys["pcm26_nego_msg"], lambda x: x.imm(5))
            a.label(done)

        def text_nego_hero(a):
            a.string(nego_lit["k_prefix"])
            nego_get("pcm26_nego_rider")(a)
            a.icall(ICALL_GET_CYCLIST_FULLNAME, 1)
            a.cat()
            a.string(nego_lit["sep"])
            a.cat()
            nego_get("pcm26_nego_rider")(a)
            a.icall(ICALL_GET_COMPUTED_AGE, 1)
            a.call(vm.EXT_ITOA, 1)
            a.cat()
            a.string(nego_lit["suffix_age"])
            a.cat()
            a.string(nego_lit["id_pre"])
            a.cat()
            nego_get("pcm26_nego_rider")(a)
            a.call(vm.EXT_ITOA, 1)
            a.cat()
            a.string(nego_lit["id_suf"])
            a.cat()

        def text_nego_ask_line(a):
            a.string(nego_lit["nego_ask"])
            nego_get("pcm26_nego_ask")(a)
            a.call(vm.EXT_ITOA, 1)
            a.cat()
            a.string(nego_lit["nego_pat"])
            a.cat()
            nego_get("pcm26_nego_tries")(a)
            a.call(vm.EXT_ITOA, 1)
            a.cat()
            a.string(nego_lit["nego_round_unit"])
            a.cat()

        def text_nego_offer_line(a):
            a.string(nego_lit["nego_offer"])
            nego_get("pcm26_nego_wage")(a)
            a.call(vm.EXT_ITOA, 1)
            a.cat()
            a.string(nego_lit["nego_eur"])
            a.cat()
            a.string(nego_lit["nego_years"])
            a.cat()
            nego_get("pcm26_nego_years")(a)
            a.call(vm.EXT_ITOA, 1)
            a.cat()
            a.string(nego_lit["nego_year_unit"])
            a.cat()
            a.string(nego_lit["nego_role"])
            a.cat()
            nego_get("pcm26_nego_role")(a)
            a.icall(ICALL_GET_CONTRACT_ROLE_NAME, 1)
            a.cat()
            a.string(nego_lit["nego_bonus"])
            a.cat()
            nego_get("pcm26_nego_bonus")(a)
            a.call(vm.EXT_ITOA, 1)
            a.cat()

        def text_nego_resp_line(a):
            a.string(nego_lit["nego_resp"])
            l1, l2, l3 = a.ulabel("rp1"), a.ulabel("rp2"), a.ulabel("rp3")
            l4, l5 = a.ulabel("rp4"), a.ulabel("rp5")
            done = a.ulabel("rpd")
            vm.if_eq(a, nego_get("pcm26_nego_msg"), 1, l1)
            vm.if_eq(a, nego_get("pcm26_nego_msg"), 2, l2)
            vm.if_eq(a, nego_get("pcm26_nego_msg"), 3, l3)
            vm.if_eq(a, nego_get("pcm26_nego_msg"), 4, l4)
            vm.if_eq(a, nego_get("pcm26_nego_msg"), 5, l5)
            a.string(nego_lit["nego_msg0"])
            a.jmp_label(done)
            a.label(l1)
            a.string(nego_lit["nego_msg1"])
            a.jmp_label(done)
            a.label(l2)
            a.string(nego_lit["nego_msg2"])
            a.jmp_label(done)
            a.label(l3)
            a.string(nego_lit["nego_msg3"])
            a.jmp_label(done)
            a.label(l4)
            a.string(nego_lit["nego_msg4"])
            a.jmp_label(done)
            a.label(l5)
            a.string(nego_lit["nego_msg5"])
            a.label(done)
            a.cat()

        def text_nego_probe(a):
            a.string(nego_lit["nego_body"])

        def set_btn_label(a, name_sid, text_sid):
            a.frame(1)
            a.string(name_sid)
            a.call(EXT_COMPONENT_FIND, 2)
            a.string(r_btn_tag)
            a.string(text_sid)
            a.call(EXT_REPLACE_LOCALIZATION_TAG, 3)
            a.pop()

        def bind_page_buttons(a):
            """在页面根组件（slot[1]）上绑定 6 个按钮行为（77 + 78..82）。"""
            a.frame(1)
            a.frame(1)
            a.string(page_btn_name)
            a.call(EXT_COMPONENT_FIND, 2)
            a.imm(PAGE_CLICK_ID)
            a.icall(ICALL_SET_BUTTON_BEHAVIOR, 3)
            a.pop()
            for btn_name_sid, click_id, _gslot, _label_sid in jump_btns:
                a.frame(1)
                a.frame(1)
                a.string(btn_name_sid)
                a.call(EXT_COMPONENT_FIND, 2)
                a.imm(click_id)
                a.icall(ICALL_SET_BUTTON_BEHAVIOR, 3)
                a.pop()
            # 持久化自检按钮（click id 83），仅在工具台模式生效
            a.frame(1)
            a.frame(1)
            a.string(persist_btn_name_sid)
            a.call(EXT_COMPONENT_FIND, 2)
            a.imm(PAGE_PERSIST_CLICK_ID)
            a.icall(ICALL_SET_BUTTON_BEHAVIOR, 3)
            a.pop()

        def label_tool_buttons(a):
            for btn_name_sid, _cid, _gs, label_sid in jump_btns:
                set_btn_label(a, btn_name_sid, label_sid)
            set_btn_label(a, persist_btn_name_sid, persist_btn_sid)

        def label_nego_buttons(a):
            # 主按钮三态文案：state=1 可签约 → 「签约落盘」；state=3 已签约 → 「已签约」；
            # 其余（0 进行中 / 2 谈崩）→ 「提交报价」。
            l_sign, l_signed, l_done = a.ulabel("lb_sg"), a.ulabel("lb_sd"), a.ulabel("lb_dn")
            vm.if_eq(a, nego_get("pcm26_nego_state"), 1, l_sign)
            vm.if_eq(a, nego_get("pcm26_nego_state"), 3, l_signed)
            set_btn_label(a, page_btn_name, nego_lit["btn_submit"])
            a.jmp_label(l_done)
            a.label(l_sign)
            set_btn_label(a, page_btn_name, nego_lit["btn_sign"])
            a.jmp_label(l_done)
            a.label(l_signed)
            set_btn_label(a, page_btn_name, nego_lit["btn_signed"])
            a.label(l_done)
            keys = ("btn_wage_down", "btn_wage_up", "btn_years_down",
                    "btn_years_up", "btn_role_next")
            for (btn_name_sid, _cid, _gs, _ls), key in zip(jump_btns, keys):
                set_btn_label(a, btn_name_sid, nego_lit[key])
            set_btn_label(a, persist_btn_name_sid, persist_btn_nego_sid)

        def render_nego(a):
            fill_root_caption(a, hero_name, hero_tag, text_nego_hero)
            fill_root_caption(a, detail_name, detail_tag, text_nego_ask_line)
            fill_root_caption(a, pd_date_name, pd_date_tag, text_nego_offer_line)
            fill_root_caption(a, pd_wallet_name, pd_wallet_tag, text_nego_resp_line)
            fill_root_caption(a, persist_name_sid, persist_tag_sid, text_persist_count)
            fill_root_caption(a, bottom_name, bottom_tag,
                              lambda x: x.string(nego_lit["nego_hint"]))
            fill_root_caption(a, body_name, body_tag, text_nego_probe)
            label_nego_buttons(a)

        # 5) 标题本地化点：本路由改标题并填自定义 Caption；随后清标记
        fill = ctx.block("fill_captions")
        vm.if_eq(fill, lambda a: vm.env_get_int(a, route_sid), 1, "ours")
        fill.jmp_label("skip")
        fill.label("ours")
        vm.env_set_int(fill, route_sid, lambda a: a.imm(0))
        fill.string(11052)                # 'Title1_Tag'，与 0x2242A9 原指令一致
        vm.if_eq(fill, lambda a: vm.env_get_int(a, page_mode_key), NEGO_PAGE_MODE, "t_nego")
        fill.string(title_text)
        fill.jmp_label("t_done")
        fill.label("t_nego")
        fill.string(nego_title_sid)
        fill.label("t_done")
        fill.call(EXT_REPLACE_LOCALIZATION_TAG, 3)
        # 原生接口 879 要求的 Window_Group（原版 5 标签页容器）切到隐藏状态，
        # 页面只展示本模块自己的 Caption；隐藏状态在 XML 的 States 中声明。
        fill.frame(1)
        fill.string(window_sid)
        fill.call(EXT_COMPONENT_FIND, 2)
        fill.string(hidden_sid)
        fill.call(EXT_SET_COMPONENT_VISUAL_STATE, 2)
        fill.pop()
        # v0.9.0：谈判桌模式（page_mode==2，由合同面板 PCM26 还价按钮预置）
        vm.if_eq(fill, lambda a: vm.env_get_int(a, page_mode_key), NEGO_PAGE_MODE, "nego")
        # 原版 0x2242C5 还有一条 `01 pop` 消费标题 ReplaceLocalizationTag 的返回值，
        # 该返回值在整个分支里一直留在栈底，最后交给 RET_TITLE_CAPTIONS 的 pop。
        render_page_overview(fill)
        label_tool_buttons(fill)
        bind_page_buttons(fill)
        vm.env_set_int(fill, page_mode_key, lambda a: a.imm(0))
        fill.jmp(RET_TITLE_CAPTIONS)
        fill.label("nego")
        render_nego(fill)
        bind_page_buttons(fill)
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

        def text_rider_l3(a):
            """当前赛季：DateYMD_GetCurrentYear()（EXT 1235）。"""
            a.string(rider_lits["prefix_season"])
            a.call(EXT_GET_CURRENT_YEAR, 0)
            a.call(vm.EXT_ITOA, 1)
            a.cat()
            a.string(rider_lits["suffix_year"])
            a.cat()

        def text_rider_l4(a):
            """年初年龄：GetCyclistAgeAtBeginning(riderId) -> int。"""
            a.string(rider_lits["prefix_age_begin"])
            push_rider_id(a)
            a.icall(ICALL_GET_AGE_AT_BEGINNING, 1)
            a.call(vm.EXT_ITOA, 1)
            a.cat()
            a.string(rider_lits["suffix_age"])
            a.cat()

        def text_rider_l5(a):
            """身高体重：GameManager_GetSize / GameManager_GetWeight。"""
            a.string(rider_lits["prefix_body"])
            push_rider_id(a)
            a.call(EXT_GET_SIZE, 1)
            a.call(vm.EXT_ITOA, 1)
            a.cat()
            a.string(rider_lits["unit_cm"])
            a.cat()
            push_rider_id(a)
            a.call(EXT_GET_WEIGHT, 1)
            a.call(vm.EXT_ITOA, 1)
            a.cat()
            a.string(rider_lits["unit_kg"])
            a.cat()

        def text_rider_l6(a):
            """下赛季车队：GetCyclistNextSeasonTeam(riderId) -> str。"""
            a.string(rider_lits["prefix_team"])
            push_rider_id(a)
            a.icall(ICALL_GET_NEXT_SEASON_TEAM, 1)
            a.cat()

        def emit_rider_rel_key(x):
            """车手页每车手关系键 PCM26_rel_<data[0]>（v0.14.0）。"""
            x.string(persist_rel_prefix_sid)
            push_rider_id(x)
            x.call(vm.EXT_ITOA, 1)
            x.cat()

        def text_rider_l8(a):
            """谈判状态（v0.12.0；v0.14.0 追加关系分）：本车手冷却到期日 + 球队信誉 + 车手关系。

            冷却键 = PCM26_nego_cd_ + itoa(当前车手 data[0])；到期日 > 今日显示「冷却中 · 至 年-月-日」，
            否则「可谈判」；末尾追加「 · 信誉 N」。无 DB（非生涯上下文）显示占位「—」。
            """
            a.string(rider_lits["nego_prefix"])
            nodb, done = a.ulabel("rn_nodb"), a.ulabel("rn_done")
            cool, after = a.ulabel("rn_cool"), a.ulabel("rn_after")
            vm.if_eq(a, lambda x: x.glob(DB_ROOT_SLOT), 0, nodb)

            def cd_key(x):
                x.string(persist_cd_prefix_sid)
                push_rider_id(x)
                x.call(vm.EXT_ITOA, 1)
                x.cat()

            vm.env_set_int(a, persist_val_sid,
                           lambda x: emit_persist_read(x, key_emit=cd_key))
            vm.if_lt(a, lambda x: x.call(EXT_DATE_CURRENT, 0),
                     lambda x: vm.env_get_int(x, persist_val_sid), cool)
            a.string(rider_lits["nego_ready"])
            a.cat()
            a.jmp_label(after)
            a.label(cool)
            a.string(rider_lits["nego_cool"])
            a.cat()
            for fn in (EXT_DATE_GET_YEAR, EXT_DATE_GET_MONTH, EXT_DATE_GET_DAY):
                if fn != EXT_DATE_GET_YEAR:
                    a.string(rider_lits["date_dash"])
                    a.cat()
                vm.env_get_int(a, persist_val_sid)
                a.call(fn, 1)
                a.call(vm.EXT_ITOA, 1)
                a.cat()
            a.label(after)
            a.string(rider_lits["nego_rep_sep"])
            a.cat()
            emit_persist_read(a, key_emit=emit_rep_key)
            a.call(vm.EXT_ITOA, 1)
            a.cat()
            # v0.14.0：追加本车手关系分（PCM26_rel_<riderId>）
            a.string(rider_lits["rel_sep"])
            a.cat()
            emit_persist_read(a, key_emit=emit_rider_rel_key)
            a.call(vm.EXT_ITOA, 1)
            a.cat()
            a.jmp_label(done)
            a.label(nodb)
            a.string(rider_lits["nego_none"])
            a.cat()
            a.label(done)

        def text_rider_l9(a):
            """关键属性 + 潜力（v0.13.0）：DYN_cyclist 五维整型列 + 潜力浮点列，全部只读。

            五维 Join_iGet(Join(DB,col),1,riderId)；潜力 Join_fGet 后 ftoi 截断取整（如 4.5 → 4）。
            DB 为空（非生涯上下文）显示「—」。
            """
            a.string(rider_lits["attr_prefix"])
            nodb, done = a.ulabel("ra_nodb"), a.ulabel("ra_done")
            vm.if_eq(a, lambda x: x.glob(DB_ROOT_SLOT), 0, nodb)

            def push_join(col):
                a.glob(DB_ROOT_SLOT)
                a.imm(col)
                a.call(EXT_JOIN, 2)
                a.glob(vm.GLOB_ONE)
                push_rider_id(a)

            first = [True]
            for col, key in ((RIDER_COL_PLAIN, "attr_plain"),
                             (RIDER_COL_MOUNTAIN, "attr_mountain"),
                             (RIDER_COL_TIMETRIAL, "attr_timetrial"),
                             (RIDER_COL_SPRINT, "attr_sprint"),
                             (RIDER_COL_HILL, "attr_hill")):
                if not first[0]:
                    a.string(rider_lits["sep"])
                    a.cat()
                first[0] = False
                a.string(rider_lits[key])
                a.cat()
                push_join(col)
                a.call(EXT_JOIN_I_GET, 3)
                a.call(vm.EXT_ITOA, 1)
                a.cat()
            a.string(rider_lits["sep"])
            a.cat()
            a.string(rider_lits["attr_potential"])
            a.cat()
            push_join(RIDER_COL_POTENTIAL)
            a.call(EXT_JOIN_F_GET, 3)
            a.call(EXT_FTOI, 1)
            a.call(vm.EXT_ITOA, 1)
            a.cat()
            a.jmp_label(done)
            a.label(nodb)
            a.string(rider_lits["nego_none"])
            a.cat()
            a.label(done)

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
            fill_caption(a, r_l3_name, r_l3_tag, text_rider_l3)
            fill_caption(a, r_l4_name, r_l4_tag, text_rider_l4)
            fill_caption(a, r_l5_name, r_l5_tag, text_rider_l5)
            fill_caption(a, r_l6_name, r_l6_tag, text_rider_l6)
            fill_caption(a, r_l7_name, r_l7_tag, lambda x: x.string(rider_lits["line7_rider"]))
            fill_caption(a, r_l8_name, r_l8_tag, text_rider_l8)
            fill_caption(a, r_l9_name, r_l9_tag, text_rider_l9)
            set_button_text(a, "btn_rider")

        def render_info(a):
            fill_caption(a, r_l1_name, r_l1_tag, lambda x: x.string(rider_lits["line1_info"]))
            fill_caption(a, r_l2_name, r_l2_tag, lambda x: x.string(rider_lits["line2_info"]))
            fill_caption(a, r_l3_name, r_l3_tag, lambda x: x.string(rider_lits["line3_info"]))
            fill_caption(a, r_l4_name, r_l4_tag, lambda x: x.string(rider_lits["line4_info"]))
            fill_caption(a, r_l5_name, r_l5_tag, lambda x: x.string(rider_lits["line5_info"]))
            fill_caption(a, r_l6_name, r_l6_tag, lambda x: x.string(rider_lits["line6_info"]))
            fill_caption(a, r_l7_name, r_l7_tag, lambda x: x.string(rider_lits["line7_info"]))
            fill_caption(a, r_l8_name, r_l8_tag, lambda x: x.string(rider_lits["line8_info"]))
            fill_caption(a, r_l9_name, r_l9_tag, lambda x: x.string(rider_lits["line9_info"]))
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
        # v0.4.0/v0.5.0：按钮默认文案 + 原生按钮行为（host = 根组件 slot[2]）+ 模式归零
        addtab.frame(1)
        addtab.string(r_btn_name)
        addtab.call(EXT_COMPONENT_FIND, 2)
        addtab.string(r_btn_tag)
        addtab.string(rider_lits["btn_rider"])
        addtab.call(EXT_REPLACE_LOCALIZATION_TAG, 3)
        addtab.pop()
        for btn_name_sid, text_key in ((r_btn2_name, "btn_tab7"),
                                       (r_btn3_name, "btn_tab0"),
                                       (r_btn4_name, "btn_page")):
            addtab.frame(1)
            addtab.string(btn_name_sid)
            addtab.call(EXT_COMPONENT_FIND, 2)
            addtab.string(r_btn_tag)
            addtab.string(rider_lits[text_key])
            addtab.call(EXT_REPLACE_LOCALIZATION_TAG, 3)
            addtab.pop()
        for btn_name_sid, click_id in zip(
                (r_btn_name, r_btn2_name, r_btn3_name, r_btn4_name),
                (RIDER_CLICK_ID, RIDER_CLICK_ID_TAB7,
                 RIDER_CLICK_ID_OVERVIEW, RIDER_CLICK_ID_PAGE)):
            addtab.frame(2)               # host = GeneratePageRiders 根组件（slot[2]）
            addtab.frame(1)
            addtab.string(btn_name_sid)
            addtab.call(EXT_COMPONENT_FIND, 2)
            addtab.imm(click_id)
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

        # 8) TabRiders_OnClickId: 自建按钮 click id 77..80
        #    77 切换 车手页/说明页 并重投 SelectTab(8)；
        #    78/79 直接 Gui_Post(data[12], 'SelectTab', 7/0) 打开原版标签；
        #    80 以原生 DisplayDialBox 弹出 PCM26 独立页。
        #    原路径（id 0/1/24 等）经链尾重放原 60 字节后回到 0x3B1DF0。
        rclick = ctx.block("rider_click")
        vm.if_eq(rclick, lambda a: a.val(0), RIDER_CLICK_ID, "ours")
        vm.if_eq(rclick, lambda a: a.val(0), RIDER_CLICK_ID_TAB7, "tab7")
        vm.if_eq(rclick, lambda a: a.val(0), RIDER_CLICK_ID_OVERVIEW, "tab0")
        vm.if_eq(rclick, lambda a: a.val(0), RIDER_CLICK_ID_PAGE, "page")
        rclick.jmp_label("skip")

        def load_rider_data(a):
            a.call(EXT_GET_THIS, 0)
            a.store(1)
            a.val(1)
            a.call(EXT_GET_DATA, 1)       # data = GetData(GetThis())
            a.store(2)

        def post_select_tab(a, index):
            a.frame(2)
            a.imm(12)
            a.raw(b"\x27\x1b")            # host = data[12] (TabPanel)
            a.string(rider_lits["msg_select"])
            a.imm(index)
            a.call(EXT_GUI_POST, 3)
            a.pop()
            a.jmp(RET_RIDER_CLICK)

        rclick.label("ours")
        load_rider_data(rclick)
        vm.if_eq(rclick, lambda a: vm.env_get_int(a, r_mode_key), 0, "to_info")
        vm.env_set_int(rclick, r_mode_key, lambda a: a.imm(0))
        rclick.jmp_label("toggled")
        rclick.label("to_info")
        vm.env_set_int(rclick, r_mode_key, lambda a: a.imm(1))
        rclick.label("toggled")
        post_select_tab(rclick, RIDER_TAB_INDEX)

        rclick.label("tab7")
        load_rider_data(rclick)
        post_select_tab(rclick, RIDER_ORIGINAL_TAB_CONTRACT)

        rclick.label("tab0")
        load_rider_data(rclick)
        post_select_tab(rclick, RIDER_ORIGINAL_TAB_OVERVIEW)

        rclick.label("page")
        vm.env_set_int(rclick, page_mode_key, lambda a: a.imm(0))
        rclick.glob(12357)
        rclick.string(rider_lits["msg_display"])
        rclick.icall(ICALL_GET_CURRENT_PAGE, 0)
        rclick.imm(OUR_DIALBOX_ID)
        rclick.call(EXT_GUI_POST, 4)
        rclick.pop()
        rclick.jmp(RET_RIDER_CLICK)

        rclick.label("skip")
        ctx.handler(ctx.hook_site(SITE_RIDER_CLICK[0], SITE_RIDER_CLICK[1], kind="wrap"), rclick)

        # 9) OptionMenu_OnClickId: 独立页按钮 id 77 → 翻转 pcm26_page_mode → 重填 4 Caption
        #    原路径（-5/-4/-3 等原版按钮 id）经链尾重放 54 字节后回到 0x225D19。
        pclick = ctx.block("page_click")
        vm.if_eq(pclick, lambda a: vm.env_get_int(a, page_mode_key), NEGO_PAGE_MODE, "nego")
        vm.if_eq(pclick, lambda a: a.val(0), PAGE_CLICK_ID, "ours")
        for _btn_name_sid, click_id, _gslot, _label_sid in jump_btns:
            vm.if_eq(pclick, lambda a: a.val(0), click_id, f"jump_{click_id}")
        vm.if_eq(pclick, lambda a: a.val(0), PAGE_PERSIST_CLICK_ID, "persist_inc")
        pclick.jmp_label("skip")
        pclick.label("ours")
        vm.if_eq(pclick, lambda a: vm.env_get_int(a, page_mode_key), 0, "to_detail")
        vm.env_set_int(pclick, page_mode_key, lambda a: a.imm(0))
        pclick.jmp_label("redraw")
        pclick.label("to_detail")
        vm.env_set_int(pclick, page_mode_key, lambda a: a.imm(1))
        pclick.label("redraw")
        pclick.call(EXT_GET_THIS, 0)
        pclick.store(1)
        vm.if_eq(pclick, lambda a: vm.env_get_int(a, page_mode_key), 0, "draw_overview")
        for (name_sid, tag_sid, _text_sid), detail_sid in zip(captions, page_detail):
            pclick.frame(1)
            pclick.string(name_sid)
            pclick.call(EXT_COMPONENT_FIND, 2)
            pclick.string(tag_sid)
            pclick.string(detail_sid)
            pclick.call(EXT_REPLACE_LOCALIZATION_TAG, 3)
            pclick.pop()
        fill_root_caption(pclick, pd_date_name, pd_date_tag, lambda x: x.string(pd_date_info))
        fill_root_caption(pclick, pd_wallet_name, pd_wallet_tag, lambda x: x.string(pd_wallet_info))
        fill_root_caption(pclick, persist_name_sid, persist_tag_sid, text_persist_count)
        set_page_btn(pclick, pg_btn_detail)
        pclick.jmp_label("done")
        pclick.label("draw_overview")
        render_page_overview(pclick)
        pclick.label("done")
        pclick.jmp(RET_PAGE_CLICK)
        for _btn_name_sid, click_id, gslot, _label_sid in jump_btns:
            pclick.label(f"jump_{click_id}")
            pclick.glob(12357)
            pclick.string(pd_msg_subpage)
            pclick.glob(gslot)
            pclick.call(EXT_GUI_POST, 3)
            pclick.pop()
            pclick.jmp(RET_PAGE_CLICK)

        # 持久化自检按钮：读 → +1 → 写 GAM_procyclist_data → EXT 177 → 重绘读数
        pclick.label("persist_inc")
        pclick.call(EXT_GET_THIS, 0)
        pclick.store(1)
        vm.if_eq(pclick, lambda a: a.glob(DB_ROOT_SLOT), 0, "persist_inc_done")

        vm.env_set_int(pclick, persist_val_sid, emit_persist_read)
        emit_persist_write(pclick, lambda a: (vm.env_get_int(a, persist_val_sid),
                                              a.imm(1), a.add()))
        render_page_overview(pclick)
        pclick.jmp(RET_PAGE_CLICK)
        pclick.label("persist_inc_done")
        pclick.jmp(RET_PAGE_CLICK)

        # --- v0.9.0 谈判桌模式点击分发（page_mode==2） ------------------------
        def emit_wage_minus_step(x):
            emit_sub_step(x, "pcm26_nego_wage", "sub")

        def emit_wage_plus_step(x):
            emit_sub_step(x, "pcm26_nego_wage", "add")

        def emit_ask_minus_step(x):
            emit_sub_step(x, "pcm26_nego_ask", "sub")

        def emit_dec(x, key):
            nego_get(key)(x)
            x.imm(1)
            x.sub()

        def emit_inc(x, key):
            nego_get(key)(x)
            x.imm(1)
            x.add()

        pclick.label("nego")
        pclick.call(EXT_GET_THIS, 0)
        pclick.store(1)
        vm.if_eq(pclick, lambda a: a.val(0), PAGE_CLICK_ID, "nego_submit")
        vm.if_eq(pclick, lambda a: a.val(0), 78, "nego_wage_down")
        vm.if_eq(pclick, lambda a: a.val(0), 79, "nego_wage_up")
        vm.if_eq(pclick, lambda a: a.val(0), 80, "nego_years_down")
        vm.if_eq(pclick, lambda a: a.val(0), 81, "nego_years_up")
        vm.if_eq(pclick, lambda a: a.val(0), 82, "nego_role_next")
        # 其它按钮（原版取消 / 保存等）：退出谈判模式后交还原版处理
        vm.env_set_int(pclick, page_mode_key, lambda a: a.imm(0))
        pclick.jmp_label("skip")

        pclick.label("nego_wage_down")
        guard_signed(pclick)
        reopen_if_accepted(pclick)
        vm.if_ge(pclick, emit_wage_minus_step, nego_get("pcm26_nego_floor"), "wd_do")
        vm.env_set_int(pclick, nego_keys["pcm26_nego_wage"], nego_get("pcm26_nego_floor"))
        pclick.jmp_label("nego_redraw")
        pclick.label("wd_do")
        vm.env_set_int(pclick, nego_keys["pcm26_nego_wage"], emit_wage_minus_step)
        pclick.jmp_label("nego_redraw")

        pclick.label("nego_wage_up")
        guard_signed(pclick)
        reopen_if_accepted(pclick)
        vm.if_ge(pclick, nego_get("pcm26_nego_ask"), emit_wage_plus_step, "wu_do")
        vm.env_set_int(pclick, nego_keys["pcm26_nego_wage"], nego_get("pcm26_nego_ask"))
        pclick.jmp_label("nego_redraw")
        pclick.label("wu_do")
        vm.env_set_int(pclick, nego_keys["pcm26_nego_wage"], emit_wage_plus_step)
        pclick.jmp_label("nego_redraw")

        pclick.label("nego_years_down")
        guard_signed(pclick)
        reopen_if_accepted(pclick)
        vm.if_ge(pclick, nego_get("pcm26_nego_years"), lambda a: a.imm(2), "yd_do")
        pclick.jmp_label("nego_redraw")
        pclick.label("yd_do")
        vm.env_set_int(pclick, nego_keys["pcm26_nego_years"],
                       lambda a: emit_dec(a, "pcm26_nego_years"))
        pclick.jmp_label("nego_redraw")

        pclick.label("nego_years_up")
        guard_signed(pclick)
        reopen_if_accepted(pclick)
        vm.if_lt(pclick, nego_get("pcm26_nego_years"), lambda a: a.imm(5), "yu_do")
        pclick.jmp_label("nego_redraw")
        pclick.label("yu_do")
        vm.env_set_int(pclick, nego_keys["pcm26_nego_years"],
                       lambda a: emit_inc(a, "pcm26_nego_years"))
        pclick.jmp_label("nego_redraw")

        pclick.label("nego_role_next")
        guard_signed(pclick)
        reopen_if_accepted(pclick)
        vm.if_lt(pclick, nego_get("pcm26_nego_role"), lambda a: a.imm(6), "rn_do")
        vm.env_set_int(pclick, nego_keys["pcm26_nego_role"], lambda a: a.imm(0))
        pclick.jmp_label("nego_redraw")
        pclick.label("rn_do")
        vm.env_set_int(pclick, nego_keys["pcm26_nego_role"],
                       lambda a: emit_inc(a, "pcm26_nego_role"))
        pclick.jmp_label("nego_redraw")

        pclick.label("nego_submit")
        vm.if_eq(pclick, nego_get("pcm26_nego_state"), 0, "sub_open")
        vm.if_eq(pclick, nego_get("pcm26_nego_state"), 1, "nego_sign")
        pclick.jmp_label("nego_redraw")
        pclick.label("sub_open")
        # v0.14.0：同步原生报价行——确保 0xAFF 行存在并累加 0xA0C 耐心（每次提交 +1，同 OnPropose）
        emit_offer_ensure(pclick)
        emit_offer_patience_inc(pclick)
        emit_offer_sync(pclick)
        emit_compute_bonus(pclick)
        vm.if_ge(pclick, emit_wage_plus_bonus, nego_get("pcm26_nego_ask"), "sub_accept")
        vm.env_set_int(pclick, nego_keys["pcm26_nego_tries"],
                       lambda a: emit_dec(a, "pcm26_nego_tries"))
        vm.if_lt(pclick, nego_get("pcm26_nego_tries"), lambda a: a.imm(1), "sub_collapse")
        # 对方让一步：ask = max(ask - step, floor)
        vm.if_ge(pclick, emit_ask_minus_step, nego_get("pcm26_nego_floor"), "cnt_do")
        vm.env_set_int(pclick, nego_keys["pcm26_nego_ask"], nego_get("pcm26_nego_floor"))
        pclick.jmp_label("cnt_done")
        pclick.label("cnt_do")
        vm.env_set_int(pclick, nego_keys["pcm26_nego_ask"], emit_ask_minus_step)
        pclick.label("cnt_done")
        vm.env_set_int(pclick, nego_keys["pcm26_nego_msg"], lambda a: a.imm(1))
        vm.if_ge(pclick, emit_wage_plus_bonus, nego_get("pcm26_nego_ask"), "sub_accept")
        pclick.jmp_label("nego_redraw")
        pclick.label("sub_accept")
        # v0.14.0：同步原生 0xA03=5（对方接受）
        emit_offer_status_write(pclick, OFFER_STATUS_ACCEPTED)
        vm.env_set_int(pclick, nego_keys["pcm26_nego_state"], lambda a: a.imm(1))
        vm.env_set_int(pclick, nego_keys["pcm26_nego_msg"], lambda a: a.imm(2))
        pclick.jmp_label("nego_redraw")
        pclick.label("sub_collapse")
        # v0.14.0：同步原生 0xA03=8（破裂，原生同义）
        emit_offer_status_write(pclick, OFFER_STATUS_BREACH)
        vm.env_set_int(pclick, nego_keys["pcm26_nego_state"], lambda a: a.imm(2))
        vm.env_set_int(pclick, nego_keys["pcm26_nego_msg"], lambda a: a.imm(3))
        # v0.11.0：谈崩 → 球队谈判信誉 -1（钳制 -3..+3）+ 该车手冷却到期日 = today + NEGO_CD_DAYS
        emit_rep_step(pclick, -1)
        # v0.14.0：账本——该车手关系 -1、累计谈崩 +1
        emit_rel_step(pclick, -1)
        emit_counter_bump(pclick, emit_busts_key)
        vm.env_set_int(pclick, persist_val_sid, lambda a: (
            a.call(EXT_DATE_CURRENT, 0),
            a.imm(NEGO_CD_DAYS),
            a.call(EXT_DATE_ADD_DAY, 2)))
        emit_persist_write(pclick, lambda a: vm.env_get_int(a, persist_val_sid),
                           key_emit=emit_cd_key_from_nego_rider)
        pclick.jmp_label("nego_redraw")
        pclick.label("nego_sign")
        emit_sign_contract(pclick)
        pclick.jmp_label("nego_redraw")
        pclick.label("nego_redraw")
        emit_compute_bonus(pclick)
        render_nego(pclick)
        pclick.jmp(RET_PAGE_CLICK)

        pclick.label("skip")
        ctx.handler(ctx.hook_site(SITE_PAGE_CLICK[0], SITE_PAGE_CLICK[1], kind="wrap"), pclick)

        # 10) PageHeader_BuildGameHeader: 绑定子导航新入口 PCM26_SubEntry
        #     该 Widget 声明在我们覆写的 header-career-procyclist.xml 中（452,72），
        #     由原版模板 header_SubMenuButton 实例化，天然可命中；这里只写文案并绑定
        #     行为到 SystemBar（interface 781 → MainMenuButtons_OnClickId id 81）。
        hsub = ctx.block("header_submenu_entry")
        hsub.frame(3)                     # header-career-procyclist 根组件
        hsub.string(submenu_widget_sid)
        hsub.call(EXT_COMPONENT_FIND, 2)
        hsub.store(9)
        vm.if_eq(hsub, lambda a: a.frame(9), 0, "skip")   # 非生涯头部（如多人）无此 Widget
        hsub.frame(9)
        hsub.string(r_btn_tag)
        hsub.string(submenu_label_sid)
        hsub.call(EXT_REPLACE_LOCALIZATION_TAG, 3)
        hsub.pop()
        hsub.frame(9)
        hsub.string(submenu_fit_sid)
        hsub.call(EXT_GUI_POST, 2)
        hsub.pop()
        hsub.frame(3)
        hsub.string(submenu_bar_sid)
        hsub.call(EXT_COMPONENT_FIND, 2)  # host = SystemBar
        hsub.frame(9)
        hsub.imm(SUBMENU_CLICK_ID)
        hsub.icall(ICALL_SET_BUTTON_BEHAVIOR, 3)
        hsub.pop()
        hsub.label("skip")
        ctx.handler(ctx.hook_site(SITE_HEADER_SUB[0], SITE_HEADER_SUB[1], kind="wrap"), hsub)

        # 11) New_TabRiders_ContractPanel: 把 PCM26 还价按钮绑到合同面板 click id 82
        #     （host = 合同面板根组件 slot[1]，原版 ProposeButton 同款绑定方式）
        cbind = ctx.block("contract_nego_bind")

        def emit_nego_button(x):
            x.frame(1)
            x.string(nego_btn_name_sid)
            x.call(EXT_COMPONENT_FIND, 2)

        vm.if_eq(cbind, emit_nego_button, 0, "skip")
        cbind.frame(1)                    # host = 合同面板根组件（slot[1]）
        emit_nego_button(cbind)
        cbind.imm(NEGO_CLICK_ID)
        cbind.icall(ICALL_SET_BUTTON_BEHAVIOR, 3)
        cbind.pop()
        emit_nego_button(cbind)
        cbind.string(nego_btn_tag_sid)
        cbind.string(nego_btn_label_sid)
        cbind.call(EXT_REPLACE_LOCALIZATION_TAG, 3)
        cbind.pop()
        cbind.label("skip")
        ctx.handler(ctx.hook_site(SITE_CONTRACT_BIND[0], SITE_CONTRACT_BIND[1], kind="wrap"), cbind)

        # 12) TabRiders_ContractPanel_OnClickId: click id 82 →
        #     先查 0xAFF 报价行状态，已签约（0xA03 == 4）则拒绝再开谈判桌并把
        #     按钮文案改为「该车手已签约」（P0 防重复 SignContract）；否则初始化谈判态弹独立页。
        cclick = ctx.block("contract_nego_click")
        vm.if_eq(cclick, lambda a: a.val(0), NEGO_CLICK_ID, "ours")
        cclick.jmp_label("skip")
        cclick.label("ours")
        cclick.call(EXT_GET_THIS, 0)
        cclick.store(1)
        cclick.val(1)
        cclick.call(EXT_GET_DATA, 1)
        cclick.store(2)

        def emit_data_rider(x):
            x.frame(2)
            x.imm(0)
            x.raw(b"\x27\x1b")

        def set_nego_button_text(x, text_sid):
            """this(slot[1]) 树内找 PCM26_NegoButton → 写按钮文案。"""
            x.frame(1)
            x.string(nego_btn_name_sid)
            x.call(EXT_COMPONENT_FIND, 2)
            x.string(nego_btn_tag_sid)
            x.string(text_sid)
            x.call(EXT_REPLACE_LOCALIZATION_TAG, 3)
            x.pop()

        def emit_offer_id(x):
            x.glob(DB_ROOT_SLOT)
            x.imm(DB_COL_OFFER_CYCLIST)
            x.call(EXT_JOIN, 2)
            x.imm(1)
            emit_data_rider(x)
            x.call(EXT_JOIN_I_FIND, 3)      # 未命中 -1，无 Join 0，命中 >=1

        def emit_offer_status(x):
            x.glob(DB_ROOT_SLOT)
            x.imm(DB_COL_OFFER_STATUS)
            x.call(EXT_JOIN, 2)
            x.imm(1)
            x.val(0)                         # slot[0] = offerId（id 已判定，可复用）
            x.call(EXT_JOIN_I_GET, 3)

        # header_arg=3 → 帧内仅 slot 0..2 可用，复用 slot[0] 存 offerId，不越界
        emit_offer_id(cclick)
        cclick.store(0)
        vm.if_ge(cclick, lambda a: a.val(0), lambda a: a.imm(1), "chk_status")
        cclick.jmp_label("open_nego")
        cclick.label("chk_status")
        vm.if_eq(cclick, emit_offer_status, 4, "already_signed")
        cclick.jmp_label("open_nego")
        cclick.label("already_signed")
        set_nego_button_text(cclick, nego_lit["nego_signed_hint"])
        cclick.jmp(RET_CONTRACT_CLICK)
        cclick.label("open_nego")
        # v0.11.0：谈崩冷却拦截——读 PCM26_nego_cd_<rider>（到期日）与今日比较；
        # 未到期则把按钮文案改成「谈判冷却中（至 y-m-d）」并直接返回，不初始化谈判态。
        def emit_cd_key_from_data(x):
            x.string(persist_cd_prefix_sid)
            emit_data_rider(x)
            x.call(vm.EXT_ITOA, 1)
            x.cat()

        emit_persist_read(cclick, key_emit=emit_cd_key_from_data)
        cclick.store(0)                   # slot[0] = 冷却到期日（offerId 已用完，可复用）
        vm.if_lt(cclick, lambda a: a.call(EXT_DATE_CURRENT, 0),
                 lambda a: a.val(0), "cool_blocked")
        # 未在冷却：还原按钮文案，避免同一面板实例上一位已签约车手留下的提示残留
        set_nego_button_text(cclick, nego_btn_label_sid)

        vm.env_set_int(cclick, nego_keys["pcm26_nego_rider"], emit_data_rider)
        vm.env_set_int(cclick, page_mode_key, lambda a: a.imm(NEGO_PAGE_MODE))
        vm.env_set_int(cclick, nego_keys["pcm26_nego_ask"],
                       lambda a: (nego_get("pcm26_nego_rider")(a),
                                  a.call(EXT_GET_WAGE_DEMAND, 1)))
        vm.env_set_int(cclick, nego_keys["pcm26_nego_tries"],
                       lambda a: (nego_get("pcm26_nego_rider")(a),
                                  a.call(EXT_GET_CONTRACT_PATIENCE, 1)))
        # v0.11.0：按球队谈判信誉修正诚意回合（±2 上限，最终钳制 1..5 回合）
        emit_rep_adjust_tries(cclick)
        vm.env_set_int(cclick, nego_keys["pcm26_nego_floor"], emit_floor)
        vm.env_set_int(cclick, nego_keys["pcm26_nego_wage"], nego_get("pcm26_nego_ask"))
        vm.env_set_int(cclick, nego_keys["pcm26_nego_years"], lambda a: a.imm(2))
        vm.env_set_int(cclick, nego_keys["pcm26_nego_role"], lambda a: a.imm(4))
        vm.env_set_int(cclick, nego_keys["pcm26_nego_state"], lambda a: a.imm(0))
        vm.env_set_int(cclick, nego_keys["pcm26_nego_msg"], lambda a: a.imm(0))
        emit_compute_bonus(cclick)
        cclick.glob(12357)
        cclick.string(rider_lits["msg_display"])
        cclick.icall(ICALL_GET_CURRENT_PAGE, 0)
        cclick.imm(OUR_DIALBOX_ID)
        cclick.call(EXT_GUI_POST, 4)
        cclick.pop()
        cclick.jmp(RET_CONTRACT_CLICK)
        # v0.11.0：冷却拦截分支——按钮文案用静态字符串槽（动态拼接串塞进按钮会显示成「???…」），不开桌
        cclick.label("cool_blocked")
        set_nego_button_text(cclick, nego_lit["nego_cool_hint"])
        cclick.jmp(RET_CONTRACT_CLICK)
        cclick.label("skip")
        ctx.handler(ctx.hook_site(SITE_CONTRACT_CLICK[0], SITE_CONTRACT_CLICK[1], kind="wrap"), cclick)

        # 13) System_CM5_OnDayTurn（v0.10.0 事件钩子 + 自有持久化写）：
        #     挂在 EXT 915 GameManager_DayTurn 之后、原生 SaveDatabase 之前；
        #     读 PCM26_dayturn_count → +1 → 写 GAM_procyclist_data(0xCBFF) → EXT 177。
        #     header_arg=1 仅 slot[0] 可用，故全部用私有 env 暂存，不 store 帧槽。
        day = ctx.block("day_turn_persist")
        vm.if_eq(day, lambda a: a.glob(DB_ROOT_SLOT), 0, "skip")
        vm.env_set_int(day, persist_val_sid, emit_persist_read)
        emit_persist_write(day, lambda a: (vm.env_get_int(a, persist_val_sid),
                                           a.imm(1), a.add()))
        day.label("skip")
        ctx.handler(ctx.hook_site(SITE_DAY_TURN[0], SITE_DAY_TURN[1], kind="wrap"), day)
