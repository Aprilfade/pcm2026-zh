# 原生 GUI 页面 / 独立菜单入口 / 车手资料页扩展标签（native_ui v0.5.0）

> 实验性模块，**默认不装入**，不进 `--module all`，没有 GitHub Release。目标是验证「用游戏自己的原生 GUI 机制做我们自己的界面」：
> ① 独立新菜单入口 + 独立 dialbox 原生页（v0.2.0）；② 车手资料页（`sp_career_world_riders`）的**第 9 个原生标签**（v0.3.0）；③ 该标签**动态显示当前车手数据**并带**可点击的原生按钮**（v0.4.0）；④ 更多车手字段 + 面板按钮跳原版标签 / 弹出独立页 + 独立页自身可交互（v0.5.0）。
>
> 全部能力都走游戏自己的 GUI 链（`BuildComponentFromFile` / `Gui_Post` / `ReplaceLocalizationTag` / 原版 `TabPanel` / 原版 `_Button0` / 原版 `cOptionMenu`），**不改 DLL、不写存档**。以下路径与偏移均以 Steam Build **27476508**（`PCM26_shipping_1.12.0.706`）为准，实机验证后存档与 `~mods` 均按 SHA-256 还原。

## 版本进度

| 版本 | 内容 | wrap 钩子 | 追加字节 | 实验包 SHA-256（前 8 位） |
| --- | --- | --- | --- | --- |
| v0.1.0 | 选项页模板换成 `PCM26NativePage.xml`（选项页内附加自建区域） | 2 | 105 | `066216d3` |
| v0.2.0 | 独立菜单入口 `PCM26_Entry` + 独立 dialbox `0x7FFE` + 独立原生页 | 6 | 834 | `6b60e6a8` |
| v0.3.0 | 车手资料页第 9 个原生标签「PCM26」+ 自建面板 `PCM26RiderTab.xml` | 8 | 1316 | `0deae2f8` |
| v0.4.0 | 第 9 个标签动态显示当前车手数据 + 面板内原生按钮（车手页 ↔ 说明页） | 9 | 2184 | `784c2d35` |
| v0.5.0 | 面板补「年初年龄 / 下赛季车队」字段 + 3 个联动按钮（跳原版「提议」「概览」标签、弹 PCM26 独立页）+ 独立页按钮切换概览/实现细节 | 10 | 3821 | `2b260946` |

## 当前做到了什么

在 Build **27476508**（`PCM26_shipping_1.12.0.706`）上：

### A. 车手资料页原生扩展标签（v0.3.0 → v0.5.0）

1. **原生 LocalTabs 第 9 个标签**：车手资料页（世界 → 车手）的 `LocalTabs_Group` 一行原有 8 个原版标签（概览 / 2030 赛季 / 备战程度 / 训练 / 发展 / 最佳成绩 / 经理模式 / 提议，索引 0–7）。我们在 `GeneratePageRiders` 注册完 8 个原版标签之后，以原生 `MultiRes_AddStrTab` 消息追加第 9 个标签「**PCM26**」（索引 8）。
2. **自建原生面板**：面板 `PCM26RiderTab.xml`（1590×550，与 `LocalTabs_Group` 的 1590×580 贴合）由原生 `BuildComponentFromFile` 构建；文字用原生 `ReplaceLocalizationTag` 写入 7 个 Caption（标题、5 行内容、脚注），标签按钮、面板显隐、材质切换全部由原版 `TabPanel` 负责。
3. **选择路由**：`TabRiders_OnSelectTab` 入口带 `index < 8` 断言。钩子判断 `index == 8`，命中则复刻原函数前两行（`slot[1]=GetThis()`、`slot[2]=GetData(this)`）、写 `data[10]=8`、按 env 模式重绘内容后跳原函数收尾 `0x3B6069`；原版 0–7 经链尾蹦床重放。
4. **动态车手数据（v0.4.0 / v0.5.0）**：选中索引 8 时读取 `data[0]`（车手 ID），调用原版脚本函数填 5 行：
   - `当前车手：<GetCyclistFullName> · <GetComputedAge> 岁`（ICALL `0x99270` / `0x9B58E`）
   - `车手 ID：<data[0]>`
   - `年初年龄：<GetCyclistAgeAtBeginning> 岁`（ICALL `0x8A5A6`，v0.5.0）
   - `下赛季车队：<GetCyclistNextSeasonTeam>`（ICALL `0x8A174`，v0.5.0）
   - 提示行 + 固定脚注；切换左侧车手或切回本标签会自动重绘。
   - 尝试过 `GetCyclistContractYearEnd(riderId, 0/1)`（ICALL `0x9FAA2`）：对当前存档车手返回 `0`（该函数语义为续约/转会相关字段），与顶部原生面板显示的合同到期年（2033）不一致，故未采用。
5. **面板内 4 个原生按钮（v0.4.0 / v0.5.0）**：`PCM26RiderTab.xml` 内嵌 4 个 `_Button0` 控件，由 `rider_add_tab` 统一 `SetButtonBehavior(根组件, 按钮, click id)`（ICALL `0x1B3FD1`）并写按钮文案；点击经页面 `TabRiders_OnClickId` 入口钩子（`0x3B1DB4`）按 id 分流：
   - `77` `PCM26_RiderButton`「查看实现说明 / 查看车手数据」：翻转 env `pcm26_rider_mode` → `Gui_Post(data[12], 'SelectTab', 8)` 重投回来重绘（车手页 ↔ 说明页）；
   - `78` `PCM26_RiderTabButton`「打开提议标签」：`Gui_Post(data[12], 'SelectTab', 7)` 直接打开原版「提议」标签；
   - `79` `PCM26_RiderOverviewButton`「返回概览标签」：`Gui_Post(data[12], 'SelectTab', 0)` 返回原版「概览」；
   - `80` `PCM26_RiderPageButton`「打开独立页」：`Gui_Post(GLOBAL[12357], 'DisplayDialBox', GetCurrentPage(), 0x7FFE)` 直接弹出 PCM26 原生独立页（复用 v0.2.0 的 dialbox 路由）。
6. **页面重建/切换车手/切换子页**：第 9 个标签随 `GeneratePageRiders` 每次构建一次性追加，切车手不会重复追加；切走再切回仍只有 1 个「PCM26」标签且可正常选中；重建时模式归 0。

### B. 独立新菜单入口 + 独立原生页（v0.2.0 / v0.5.0 可交互）

1. **独立新菜单入口**：覆写 `header_System.xml`，在原 5 个按钮（Home / GameConfig / Settings / Help / Quit，click id 0–4）之外新增 `PCM26_Entry`（组件数组下标 5、click id 5）。
2. **独立 dialbox 路由**：点击新按钮（或车手面板按钮 80）以 `0x7FFE` 投递原生 `DisplayDialBox`；`NewDialbox` 命中后置路由标记并调用原版 `NewDialbox_OptionMenu`，由其选用 `PCM26NativePage.xml` 并隐藏 `Window_Group`；原版设置页（id 1 → dialbox 7）不变。
3. **独立页交互（v0.5.0）**：`PCM26NativePage.xml` 新增原生按钮 `PCM26_PageButton`（240×32 区域，位于主句下方）；`fill_captions` 打开页面时初始化 env `pcm26_page_mode=0`、写按钮文案「查看实现细节」并 `SetButtonBehavior(root, btn, 77)`。点击 → `OptionMenu_OnClickId` 入口钩子（`0x225CE3`）拦截 id 77 → 翻转模式并重填 4 个自定义 Caption 与按钮文案（概览页 ↔ 实现细节页），随后跳原函数收尾 `0x2262CF`；原版默认 / 取消 / 保存按钮（id -5/-4/-3 等）仍走链尾重放，行为不变。

## 实现原理（全部走原生链）

- **10 个 VM 钩子，全部 `wrap`（链尾蹦床重放原字节），合计追加 3821 字节**：

| 位点 | 原字节 | 作用 |
| --- | --- | --- |
| `0x3EA1CE` | 41B | `NewSystemHeader`：`array[5] = ComponentFind(root, 'PCM26_Entry')` |
| `0x3EA335` | 34B | `NewSystemHeader`：`SetButtonBehavior(root, array[5], /*click id*/ 5)` |
| `0x3EA9AE` | 24B | `MainMenuButtons_OnClickId`：click id 5 → `DisplayDialBox(GetCurrentPage(), 0x7FFE)`，随后直接返回函数尾 |
| `0x434AB8` | 33B | `NewDialbox`：`LOCAL[0] == 0x7FFE` → 置 env 路由标记并调用原版 `NewDialbox_OptionMenu(0)` |
| `0x224183` | 5B | `NewDialbox_OptionMenu`：有路由标记时把模板名由 `ho_option` 换成 `PCM26NativePage` |
| `0x2242A9` | 28B | 标题本地化段：有路由标记时改标题、隐藏 `Window_Group`、填 4 个自定义 Caption、清标记；v0.5.0 另写独立页按钮文案 + `SetButtonBehavior(root, PCM26_PageButton, 77)` + `pcm26_page_mode=0` |
| `0x3B38EC` | 25B | `GeneratePageRiders`：第 8 个 `AddLocaTab` 之后 → 构建面板、填 7 Caption、写 4 个按钮文案并绑定 id 77–80、env 归零、`MultiRes_AddStrTab` 追加第 9 个标签 |
| `0x3B5F0F` | 60B | `TabRiders_OnSelectTab` 入口：`index == 8` → 复刻 `GetThis→slot[1]`、`GetData→slot[2]`、`data[10]=8` → 按 env 模式重绘 5 行 + 按钮 → 跳 `0x3B6069`；原版 0–7 走蹦床 |
| `0x3B1DB4` | 60B | `TabRiders_OnClickId` 入口：id 77 切换模式并 `SelectTab(8)`；78/79 投 `SelectTab(7/0)`；80 投 `DisplayDialBox(GetCurrentPage(), 0x7FFE)` → 跳 `0x3B1F77`；原版 id 0/1/24 走蹦床 |
| `0x225CE3` | 54B | `OptionMenu_OnClickId` 入口：id 77 → 翻转 `pcm26_page_mode`、重填 4 Caption + 按钮文案 → 跳 `0x2262CF`；原版 -5/-4/-3/-8/-19 等走蹦床 |

- **10 个代码块**（`manifest.json` 基址/大小）：`sys_entry_component` 46B、`sys_entry_behavior` 51B、`menu_entry_click` 84B、`dialbox_route` 109B、`xml_choice` 59B、`fill_captions` 405B、`rider_add_tab` 724B、`rider_select_tab` 798B、`rider_click` 535B、`page_click` 596B。
- **非本模块路径**：条件分支未命中时都落入各钩子链尾蹦床，重放原指令后继续，绝不跳回被覆写的钩子入口。
- **栈平衡**：`fill_captions` 命中本路由时仍保留 `ReplaceLocalizationTag` 返回值给原版 `0x2242C5` 的 `01 pop`；`rider_add_tab`/`rider_select_tab`/`rider_click`/`page_click` 入口出口均栈深 0（单测逐条指令校验）。
- **入口变量初始化**：`TabRiders_OnSelectTab` / `TabRiders_OnClickId` / `OptionMenu_OnClickId` 的钩子覆盖了 `GetThis→slot[1]`、`GetData→slot[2]` 一带的原指令，本模块分支一律先自己 `GetThis`（EXT 482）再取数；否则 `slot[1]` 未初始化会让 `GetData` 收到垃圾指针（v0.3.0 实机踩过 `Crash CyaScript ... TabRiders.cnc(669)`）。
- **只读边界**：新增 ICALL 全部是取数/导航（`0x99270` 姓名、`0x9B58E` 年龄、`0x8A5A6` 年初年龄、`0x8A174` 下赛季车队、`0x43AD56` GetCurrentPage），EXT 只调用 `GetThis`/`GetData`/`ComponentFind`/`ReplaceLocalizationTag`/`SetComponentVisualState`/`BuildComponentFromFile`/`Gui_Post`/`itoa`/`atoi`/`cat`/私有 env 读写；无 DB 写、无存档写。
- **资源槽**：v0.3.0 18 槽 + v0.4.0 14 槽 + v0.5.0 43 槽（`RIDER_TEXTS` 扩充、按钮名、env 键、独立页细节文案），累计 **75 个字符串槽**，全部在严格 `set_text` 长度上限内。

## 文件清单

| 文件 | 作用 |
| --- | --- |
| `supermod/modules/native_ui.py` | 实验模块：XML 白名单校验（3 份）、75 个字符串槽、10 个 `wrap` 钩子 |
| `supermod/assets/PCM26NativePage.xml` | 独立原生 GUI 页面模板（1200×900，4 自定义 Caption + `PCM26_PageButton` + 3 原生按钮） |
| `supermod/assets/header_System.xml` | 覆写的系统栏 XML：原 5 按钮 + 新增 `PCM26_Entry` |
| `supermod/assets/PCM26RiderTab.xml` | 车手资料页第 9 个标签面板（1590×550，7 Caption + 分隔线 + 4 个 `_Button0`） |
| `supermod/core.py` | `assemble(extra_files=...)` 单包附加资源与回读校验、长 `replace` 钩子 `0x01` 补齐 |
| `supermod/build_super.py` | 收集模块 `pak_files()` 并传给 `assemble()` |
| `supermod/modules/__init__.py` | 注册 `native_ui`，列入 `EXPERIMENTAL_MODULES` |
| `tests/test_native_ui.py` | 5 项离线单测（opt-in、XML schema 含负例、10 钩子唯一性、单包回读与栈/调用审计、默认包无 XML） |
| `mod-dev/analysis/` | 只读 CHK 反汇编器、XML 提取器与入口分派链反汇编 |

## 构建

```powershell
py -3.12 supermod/build_super.py --module native_ui --out build/native-ui-dist --version 0.5.0
```

构建产物 `PCM26Super_P.pak` 与 `manifest.json`。已验证的最终实验包（v0.5.0）：

- SHA-256：`2b26094656dc2452d7a37c9f2fd6f48b7600c53acd29d8d9871eaece43e14781`
- 原版 Chk SHA-256：`3a5c8b49ecdc35830886f4d56d00854c1730343e26b8d8b0012e7a6f5c53648b`
- `extra_files`：`PCM/Content/Gui/Components/PCM26NativePage.xml`、`PCM/Content/Gui/Components/PCM26RiderTab.xml`、`PCM/Content/Gui/Components/header_System.xml`
- `appended_bytes`：3821（重复构建哈希一致）

全量离线测试（50 项）：

```powershell
py -3.12 -m unittest tests.test_nego_mod tests.test_challenge_mod tests.test_supermod tests.test_native_ui -v
```

## 实机验证与还原

在用户授权下按备份 / 安装 / 截图 / 还原流程完成 Build 27476508 实机验证：

### v0.5.0 动态字段 + 按钮联动 + 独立页交互（`build/verify_runtime/rider_tab_v05_20270101/`）

- Steam 启动 → 载入 `Career_2` → 世界 → 车手 → 点「PCM26」：面板显示 `当前车手：Carl-Frederik Bévort · 26 岁`、`车手 ID：15270`、`年初年龄：22 岁`、`下赛季车队：Bahrain Victorious`、提示行，下方 4 个原生按钮 `查看实现说明` / `打开提议标签` / `返回概览标签` / `打开独立页` 全部显示正常（`y5_pcm26.png`）；
- 点按钮 77 → 切到说明页（5 行实现说明，按钮变「查看车手数据」），再点切回车手页（`y6_info.png`、`y7_backrider.png`）；
- 点按钮 78 → 原版「提议」标签被选中并显示原版合同提议内容（`y8_tab7.png`）；再点「PCM26」→ 点按钮 79 → 原版「概览」标签被选中并显示原版概览（`y10_tab0.png`）；
- 点按钮 80 → 直接弹出 PCM26 原生独立页（标题 `PCM26 原生独立页`、4 段自定义文案、`查看实现细节` 按钮、原生默认/取消/保存），点独立页按钮 → 切到实现细节页（4 段说明 + 按钮变「返回概览页」），再点切回概览（`y12_dialbox.png`、`y13_pagedetail.png`、`y14_pageover.png`）；点「取消」关闭回到车手 PCM26 面板（`y15_cancel.png`）；
- 全程日志 `Crash CyaScript` 计数 0，无新增 ASSERT（启动期既有 `Gui_VM_Manager` 断言不变）；
- 退出后核对还原：29 个存档未变、180 个云存档文件 `changed=0 added=[] removed=[]`、`~mods` 还原为 `PCM26Challenge_P.pak`（`C8A59BB4…30593EB`）+ `PCMAssets_P.pak` 未动、实验包已移除。

### v0.4.0 动态车手数据 + 面板按钮（`build/verify_runtime/rider_tab_v04_20270101/`）

- 面板显示 `Carl-Frederik Bévort · 26 岁`、`车手 ID:15270`、提示行与按钮「查看实现说明」；点击切说明页 / 再点切回（`v6_pcm26.png`、`v7_btn1.png`、`v8_btn2.png`）；
- 切左侧车手 Borgo Alessandro → 自动重绘 `Alessandro Borgo · 25 岁`、`ID 10120`（`v9_borgo.png`）；
- 切「概览」再回、切「车队」子页再回（页面重建）后 9 个标签不重复且按钮仍可用（`v11_pcm26_again.png`、`v13_riders_back.png`、`v15_btn_rebuilt.png`）；`Crash CyaScript` 0；存档与 `~mods` 按 SHA-256 还原。

### v0.3.0 车手资料页扩展标签（`build/verify_runtime/rider_tab_20270101/`）

- 标签行出现 9 个标签（原版 8 + 行尾「PCM26」），点击显示自建面板；切回「概览」「最佳成绩」原版正常；换车手、切「车队」子页重建后仍 9 个不重复（`n4_globe.png`、`r2_pcm26.png`、`r6_pcm26_third.png`、`r10_pcm26_after_rebuild.png`）；
- 调试记录：初版 select 钩子直接 `val(1)` 当 `this` 去 `GetData` → `Crash CyaScript ... TabRiders.cnc(669)`，改为先 `GetThis` 再 `GetData` 后通过。

### v0.2.0 独立入口（`build/verify_runtime/native_menu_20270101/`）

- 经理模式选择车队页顶部系统栏出现第 6 个按钮，点击打开原生独立页（`DisplayDialBox(32766)`），取消可关闭并重复打开；原版设置按钮仍打开原版设置页（`DisplayDialBox(7)`）；存档与 `~mods` 按 SHA-256 还原。

## 安装注意（自行尝试时）

- 只适用 Steam Build **27476508**；构建器会校验原版 Chk 哈希，不符直接失败。
- `PCM26Super_P.pak` 与 `nego-mod` / `challenge-mod` 的独立 pak 互斥，安装前请先移走冲突 pak 并备份存档与 `~mods`。
- 本模块会覆写系统栏 XML（影响所有使用 `header_System` 的页面），并占用 click id 5 / 77–80、dialbox 32766、车手资料页标签索引 8；与其他修改系统栏、dialbox 分派、`TabRiders_OnClickId` 或 `OptionMenu_OnClickId` 的 Mod 可能冲突。
- 仅实验用途，不建议覆盖正式使用的 Mod 包。

## 已知限制与下一步

- 车手页字段仍为只读展示；`GetCyclistContractYearEnd` 未取到与原生顶部面板一致的合同到期年（返回 0），改用年初年龄 + 下赛季车队。
- 部分中文标点在相册/按钮字体下显示为占位符（如「提议/概览」按钮文字已改为短文案规避）。
- 独立页按钮仅切换 2 页文案；原版「默认/取消/保存」按钮行为保持原样（取消关闭）。
- **下一步候选（未做）**：
  - 生涯主页第 6 张卡 / 子导航第 6 项：曾做 v0.6.0 试验——用 `BuildComponentFromFile('header_SubMenuButton')` + `ReplaceLocalizationTag('ButtonText_Tag','PCM26 实验')` + `MountComponent(Submenus, btn)` + `MultiRes_MoveTo(btn, 335, 0)` 能让第 6 个子导航按钮在生涯主页子导航栏正常显示（`build/verify_runtime/native_entry_v06_20270101/z6_subnav.png`），但 `SetButtonBehavior(SystemBar, btn, 81)` 宿主绑定未生效（无 hover、点击不进 `MainMenuButtons_OnClickId`，疑似 SystemBar 的按钮表已满/需改为绑定 `HeaderSubpageButtonList` 对象并挂 `HeaderSubpageButtonList_OnClickId`），已回退，仅保留结论；
  - 给自建面板注册独立脚本类，让原版按名路由 `OnSetRiderId` 等消息（未验证按名解析新增函数头）。
