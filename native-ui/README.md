# 原生 GUI 页面 / 独立菜单入口 / 车手资料页扩展标签（native_ui v0.4.0）

> 实验性模块，**默认不装入**，不进 `--module all`，没有 GitHub Release。目标是验证「用游戏自己的原生 GUI 机制做我们自己的界面」：
> ① 独立新菜单入口 + 独立 dialbox 原生页（v0.2.0）；② 车手资料页（`sp_career_world_riders`）的**第 9 个原生标签**（v0.3.0）；③ 该标签**动态显示当前车手数据**并带**可点击的原生按钮**（v0.4.0）。
>
> 全部能力都走游戏自己的 GUI 链（`BuildComponentFromFile` / `Gui_Post` / `ReplaceLocalizationTag` / 原版 `TabPanel` / 原版 `_Button0` 按钮），**不改 DLL、不写存档**。以下路径与偏移均以 Steam Build **27476508**（`PCM26_shipping_1.12.0.706`）为准，实机验证后存档与 `~mods` 均按 SHA-256 还原。

## 版本进度

| 版本 | 内容 | wrap 钩子 | 追加字节 | 实验包 SHA-256（前 8 位） |
| --- | --- | --- | --- | --- |
| v0.1.0 | 选项页模板换成 `PCM26NativePage.xml`（选项页内附加自建区域） | 2 | 105 | `066216d3` |
| v0.2.0 | 独立菜单入口 `PCM26_Entry` + 独立 dialbox `0x7FFE` + 独立原生页 | 6 | 834 | `6b60e6a8` |
| v0.3.0 | 车手资料页第 9 个原生标签「PCM26」+ 自建面板 `PCM26RiderTab.xml` | 8 | 1316 | `0deae2f8` |
| v0.4.0 | 第 9 个标签动态显示当前车手数据 + 面板内原生按钮（车手页 ↔ 说明页） | 9 | 2184 | `784c2d35` |

## 当前做到了什么

在 Build **27476508**（`PCM26_shipping_1.12.0.706`）上：

### A. 车手资料页原生扩展标签（v0.3.0，v0.4.0 动态化 + 交互）

1. **原生 LocalTabs 第 9 个标签**：车手资料页（世界 → 车手）的 `LocalTabs_Group` 一行原有 8 个原版标签（概览 / 赛季 / 备战程度 / 训练 / 发展 / 最佳成绩 / 经理模式 / 提议，索引 0–7）。我们在 `GeneratePageRiders` 注册完 8 个原版标签之后，以原生 `MultiRes_AddStrTab` 消息追加第 9 个标签「**PCM26**」（索引 8）。
2. **自建原生面板**：标签内容面板是我们自己的组件 XML `PCM26RiderTab.xml`（1590×550，与 `LocalTabs_Group` 的 1590×580 贴合），由原生 `BuildComponentFromFile` 构建；文字用原生 `ReplaceLocalizationTag` 写入 5 个 Caption（标题、3 行内容、脚注），标签按钮、面板显隐（`Hide`/`Show`）、材质切换（`tab-center` 等）、`SetActiveComponent` 全部由原版 `TabPanel` 原生链负责。
3. **选择路由**：`TabRiders_OnSelectTab` 入口有 `index >= 0 && index < 8` 断言。钩子在入口判断 `index == 8`，命中则复刻原函数的前两行（`slot[1]=GetThis()`、`slot[2]=GetData(this)`）后写 `data[10]=8`，渲染动态内容后跳到原函数收尾 `0x3B6069`，完全避开断言；原版 0–7 经链尾蹦床重放原指令，行为不变。
4. **动态车手数据（v0.4.0）**：选中索引 8 时读取页面 `data[0]`（车手 ID），调用原版脚本函数 `GetCyclistFullName`（ICALL `0x99270`，`GameTools.cnc`）与 `GetComputedAge`（ICALL `0x9B58E`）取姓名与年龄，配合 `EXT 50 itoa` 与 `0x1D cat` 拼成「当前车手：<姓名> · <年龄> 岁」「车手 ID：<id>」填入面板；切换左侧车手（原版重入 `OnSelectTab`）或切回本标签时自动重绘。
5. **可点击的原生按钮（v0.4.0）**：`PCM26RiderTab.xml` 内嵌原版 `_Button0` 控件 `PCM26_RiderButton`（240×32）；`rider_add_tab` 中 `SetButtonBehavior(根组件, 按钮, 77)`（ICALL `0x1B3FD1`）绑定点击，按钮文案用 `ReplaceLocalizationTag(btn, 'ButtonText_Tag', …)` 写入。点击 → 页面 `TabRiders_OnClickId(77)` → 入口钩子把私有 env `pcm26_rider_mode` 在 0/1 间切换 → `Gui_Post(data[12], 'SelectTab', 8)` 重投 → `OnSelectTab(8)` 按模式重绘：
   - 模式 0「车手页」：车手数据 3 行；按钮文字「查看实现说明」；
   - 模式 1「说明页」：3 行实现说明；按钮文字「查看车手数据」。
   页面重建（切走子页再回来）时 `rider_add_tab` 会把模式归 0。
6. **页面重建/切换车手/切换子页**：第 9 个标签随 `GeneratePageRiders` 每次构建一次性追加，切车手不会重复追加；切走再切回（车队 → 车手）仍只有 1 个「PCM26」标签且可正常选中。

### B. 独立新菜单入口 + 独立原生页（v0.2.0）

1. **独立新菜单入口**：覆写系统栏 `PCM/Content/Gui/Components/header_System.xml`，在原有 5 个原生按钮（Home / GameConfig / Settings / Help / Quit，click id 0–4）之外新增第 6 个按钮 `PCM26_Entry`（占用原版空位：组件数组下标 5、click id 5）。
2. **独立 dialbox 路由**：点击新按钮以自定义 dialbox 常量 **`0x7FFE`（32766）** 投递原生 `DisplayDialBox` 消息；`NewDialbox` 命中该常量后进入本模块的原生页面构建链。原版按钮（含系统栏 Settings，id 1 → dialbox 7）完全保持原行为。
3. **我们自己的原生页面**：`PCM26NativePage.xml`（1200×900）由原生 `BuildComponentFromFile` → `SetInterface(root, 879)` → `cOptionMenu` → `Create_Popup_Background` 构建；原版设置页的 5 个标签页容器 `Window_Group` 通过 `SetComponentVisualState` 切到自定义隐藏状态 `PCM26Hidden`，页面只展示本模块自己的内容与原生默认 / 取消 / 保存按钮。

独立页当前文案（只读展示）：标题 `PCM26 原生独立页`；主句 `独立菜单入口 · 独立 dialbox · 不占用原版设置页`；说明 `由系统栏新增原生按钮触发，沿用 Gui_CManager 与 BuildComponentFromFile 构建`；底部 `PCM26 原生页面 · 独立入口已接通`、`Gui_CManager + cOptionMenu 原生接口，独立 dialbox 只读展示`。

车手标签面板内容（v0.4.0）：标题 `PCM26 · 车手资料扩展页` 与脚注 `PCM26 原生 UI 实验 · 只读展示，不写入存档与业务数据。` 固定；正文与按钮文字随模式切换：
- **车手页（默认，env `pcm26_rider_mode=0`）**：`当前车手：<GetCyclistFullName(车手ID)> · <GetComputedAge> 岁`、`车手 ID：<data[0]>`、`数据读取自游戏原生车手库（只读）；切换左侧车手后重新进入本标签即可更新。`；按钮 `查看实现说明`。
- **说明页（模式 1）**：三行实现说明（原生 LocalTabs 第 9 个标签 / GeneratePageRiders 追加入口 / OnSelectTab 与 OnClickId 路由）；按钮 `查看车手数据`。

## 实现原理（全部走原生链）

- **9 个 VM 钩子，全部 `wrap`（链尾蹦床重放原字节），合计追加 2184 字节**：

| 位点 | 原字节 | 作用 |
| --- | --- | --- |
| `0x3EA1CE` | 41B | `NewSystemHeader`：`array[5] = ComponentFind(root, 'PCM26_Entry')` |
| `0x3EA335` | 34B | `NewSystemHeader`：`SetButtonBehavior(root, array[5], /*click id*/ 5)` |
| `0x3EA9AE` | 24B | `MainMenuButtons_OnClickId`：click id 5 → `Gui_Post(server, 'DisplayDialBox', GetCurrentPage(), 0x7FFE)`，随后直接返回函数尾 |
| `0x434AB8` | 33B | `NewDialbox`：`LOCAL[0] == 0x7FFE` → 置私有 env 路由标记 `pcm26_native_route=1` 并调用原版 `NewDialbox_OptionMenu(0)` |
| `0x224183` | 5B | `NewDialbox_OptionMenu`：有路由标记时把模板名由 `ho_option` 换成 `PCM26NativePage` |
| `0x2242A9` | 28B | 标题本地化段：有路由标记时改标题文案、隐藏 `Window_Group`、填 4 个自定义 Caption，并清标记 |
| `0x3B38EC` | 25B | `GeneratePageRiders`：第 8 个 `AddLocaTab` 之后、`SetTabSize` 之前 → `BuildComponentFromFile('PCM26RiderTab')`、5×`ReplaceLocalizationTag`、按钮文案 + `SetButtonBehavior(root, PCM26_RiderButton, 77)` + env 模式归零、`Gui_Post(data[12], 'MultiRes_AddStrTab', 'PCM26', comp, 'PCM26')` 追加第 9 个标签 |
| `0x3B5F0F` | 60B | `TabRiders_OnSelectTab` 入口：`index == 8` → `slot[1]=GetThis()`、`slot[2]=GetData(slot[1])`、`data[10]=8`、按 env 模式重绘正文与按钮（车手页调 ICALL `0x99270`/`0x9B58E`）→ 跳 `0x3B6069`（原函数收尾）；其余走链尾蹦床 |
| `0x3B1DB4` | 60B | `TabRiders_OnClickId` 入口：`LOCAL[0] == 77` → `GetThis`/`GetData`、翻转 env `pcm26_rider_mode`、`Gui_Post(data[12], 'SelectTab', 8)` 回来重绘 → 跳 `0x3B1F77`（原函数收尾）；其余走链尾蹦床 |

- **9 个代码块**（`manifest.json` 里基址/大小）：`sys_entry_component` 46B、`sys_entry_behavior` 51B、`menu_entry_click` 84B、`dialbox_route` 109B、`xml_choice` 59B、`fill_captions` 290B、`rider_add_tab` 388B、`rider_select_tab` 573B、`rider_click` 229B。
- **非本模块路径**：所有条件分支未命中时都跳回各钩子的链尾蹦床，重放原指令后继续，绝不跳回被覆写的钩子入口（实机踩过自跳死循环的坑）。
- **栈平衡**：`fill_captions` 命中本路由时保留 `ReplaceLocalizationTag` 的返回值，交由原版 `0x2242C5` 的 `01 pop` 消费；`rider_add_tab` 入口/出口均在栈深 0；`rider_select_tab` 两个分支（本路径落 `0x3B6069`、原路径走蹦床）与 `rider_click`（本路径落 `0x3B1F77`、原路径走蹦床）均栈深 0。
- **入口变量初始化**：`TabRiders_OnSelectTab` / `TabRiders_OnClickId` 的钩子都覆盖了入口 `GetThis→slot[1]`、`GetData→slot[2]` 两行，本模块分支必须先自己 `GetThis` 再 `GetData`；否则 `slot[1]` 未初始化会让 `GetData` 收到垃圾指针，实机表现为 `Crash CyaScript in current call ... TabRiders.cnc(669)`（已修）。
- **按钮点击路由**：`SetButtonBehavior(host=GeneratePageRiders slot[2] 根组件, btn, 77)` 使 77 号点击与页面级 `OnClickId` 同链（原版仅用 id 0/1/24），`TabRiders_OnClickId` 入口钩子先于原版判断并截走 77；重投 `Gui_Post(data[12], 'SelectTab', 8)` 复用原版 `TabPanel_SelectTab → QuietSelectTab + 监听者 SelectTab → TabRiders_OnSelectTab(8)` 链回来重绘，无需自造事件。
- **不改 DLL**、不注册新 C++ 控件类、不写业务数据或存档；`supermod/core.py` 的 `assemble(extra_files=...)` 让单个 `PCM26Super_P.pak` 同时携带修改后的 `PCM.cxe` 与 3 份 XML，并逐项回读校验。
- **资源槽**：v0.3.0 新增 18 个字符串槽，v0.4.0 再加 14 个（env 键 `pcm26_rider_mode`、11 个动态/按钮文案、按钮名与 `ButtonText_Tag`），累计 50 个字符串槽；全部在严格 `set_text` 长度上限内。

## 文件清单

| 文件 | 作用 |
| --- | --- |
| `supermod/modules/native_ui.py` | 实验模块：XML 白名单校验（3 份）、50 个字符串槽、9 个 `wrap` 钩子 |
| `supermod/assets/PCM26NativePage.xml` | 独立原生 GUI 页面模板（1200×900） |
| `supermod/assets/header_System.xml` | 覆写的系统栏 XML：原 5 按钮 + 新增 `PCM26_Entry` |
| `supermod/assets/PCM26RiderTab.xml` | 车手资料页第 9 个标签的自建原生面板（1590×550，5 Caption + 1 分隔线 + `_Button0` 按钮 `PCM26_RiderButton`） |
| `supermod/core.py` | `assemble(extra_files=...)` 单包附加资源与回读校验、长 `replace` 钩子 `0x01` 补齐 |
| `supermod/build_super.py` | 收集模块 `pak_files()` 并传给 `assemble()` |
| `supermod/modules/__init__.py` | 注册 `native_ui`，列入 `EXPERIMENTAL_MODULES` |
| `tests/test_native_ui.py` | 5 项离线单测（opt-in、XML schema 含车手面板/按钮负例、钩子唯一性、单包回读与栈/调用审计、默认包无 XML） |
| `mod-dev/analysis/` | 只读 CHK 反汇编器、XML 提取器与入口分派链反汇编 |

## 构建

```powershell
py -3.12 supermod/build_super.py --module native_ui --out build/native-ui-dist --version 0.4.0
```

构建产物 `PCM26Super_P.pak` 与 `manifest.json`。已验证的最终实验包（v0.4.0）：

- SHA-256：`784c2d3535cf93af978e2752d5f233442078180de786e9868bed1f0785adde3d`
- 原版 Chk SHA-256：`3a5c8b49ecdc35830886f4d56d00854c1730343e26b8d8b0012e7a6f5c53648b`
- `extra_files`：`PCM/Content/Gui/Components/PCM26NativePage.xml`、`PCM/Content/Gui/Components/PCM26RiderTab.xml`、`PCM/Content/Gui/Components/header_System.xml`
- `appended_bytes`：2184（重复构建哈希一致）

全量离线测试（50 项）：

```powershell
py -3.12 -m unittest tests.test_nego_mod tests.test_challenge_mod tests.test_supermod tests.test_native_ui -v
```

## 实机验证与还原

在用户授权下按备份 / 安装 / 截图 / 还原流程完成 Build 27476508 实机验证：

### v0.4.0 动态车手数据 + 面板按钮（`build/verify_runtime/rider_tab_v04_20270101/`）

- 通过 Steam 启动（`steam.exe -silent` 后 `steam.exe -applaunch 3936530`）→ 载入 `Career_2` → 世界 → 车手 → 点「PCM26」：面板显示当前车手动态数据 `当前车手:Carl-Frederik Bévort · 26 岁`、`车手 ID:15270`、提示行，下方出现原生按钮「查看实现说明」（`v5_riders.png`、`v6_pcm26.png`）；
- 点击「查看实现说明」→ 切到说明页（三行实现说明 + 按钮变「查看车手数据」），再点一次切回车手页（`v7_btn1.png`、`v8_btn2.png`）；
- 切换左侧车手为 Borgo Alessandro → 面板自动重绘为 `当前车手:Alessandro Borgo · 25 岁`、`车手 ID:10120`，标签保持选中（`v9_borgo.png`）；
- 切回「概览」再点「PCM26」→ 仍按当前车手重绘（`v10_overview.png`、`v11_pcm26_again.png`）；切「车队」子页再回车手页（页面重建）→ 9 个标签仍在、点「PCM26」显示车手页（模式归 0），按钮仍可切换（`v13_riders_back.png`、`v14_pcm26_rebuilt.png`、`v15_btn_rebuilt.png`）；
- 全程日志 `Crash CyaScript` 计数 0，仅有启动期既有 `Gui_VM_Manager` / `AnonymousStat` 断言与存档列表的文件夹断言；
- 退出后核对还原：29 个存档未变、180 个云存档文件 `changed=0 added=[] removed=[]`、`~mods` 还原为 `PCM26Challenge_P.pak`（`C8A59BB4…30593EB`）+ `PCMAssets_P.pak` 未动、实验包已移除。最终包 `784c2d35…5adde3d`（2184B，9 钩子，3 份 XML）。脚本 `build/verify_runtime/rider_tab_v04_20270101/rt_backup.py`。

### v0.3.0 车手资料页扩展标签（`build/verify_runtime/rider_tab_20270101/`）

- 通过 **Steam** 启动（`D:\Steam\steam.exe -applaunch 3936530`；直启 exe 时 Steam 未连上，主菜单存档列表为空，无法载入存档）；
- 载入 `Career_2` → 世界 → 车手：车手资料页标签行出现 9 个标签，原版 8 个 + 行尾第 9 个「**PCM26**」；
- 点击「PCM26」：标签变橙色选中，显示自建面板（标题 `PCM26 · 车手资料扩展页`、分隔线、三行说明、底部脚注，全部可见不遮挡不裁切，`n4_globe.png` / `r2_pcm26.png` / `r4_pcm26_again.png`）；
- 切回原版标签（概览 / 最佳成绩）原版内容照常显示（`r3_back_overview.png`、`r5_bestresults.png`），再次点「PCM26」可反复切换（`r6_pcm26_third.png`）；
- 切换左侧车手（Bévort → Borgo Alessandro）后标签仍为 9 个且「PCM26」保持选中不重复追加（`r7_other_rider.png`、`r7_tabs.png`）；切到「车队」子页再回「车手」页（页面重建）后标签仍为 9 个，再点「PCM26」正常显示面板（`r9_tabs.png`、`r10_pcm26_after_rebuild.png`）；
- 日志无 `Crash CyaScript`、无 `Fatal`；新增 ASSERT 仅为存档数据既有的 `GetCyclistNewContractNextYear ... iNewContractsCount=2`（浏览车手合同时产生，与本特性无关），启动期既有 `Gui_VM_Manager` 断言不变。
- 调试记录：初版钩子直接 `val(1)` 读 `slot[1]` → `GetData` 收垃圾指针 → `Crash CyaScript ... TabRiders.cnc(669)`（`n4_globe` 点击后的 `r1_click_pcm26.png` 场景），改为先 `GetThis`（EXT 482）再 `GetData` 后通过（见上）；修复前后实验包 SHA-256 分别为 `0e286cda…c390c2`（失败）与 `0deae2f8…4c4347`（通过）。

### v0.2.0 独立入口（`build/verify_runtime/native_menu_20270101/`）

- 单人游戏 → 经理模式 → 选择车队页面，顶部系统栏可见新增的第 6 个按钮；点击后日志出现 `DisplayDialBox(32766)` 与 `Done`，打开我们的原生独立页（标题 `PCM26 原生独立页`，原版 5 标签页内容隐藏，4 段自定义文案、原生按钮齐全），无遮挡、无裁切；
- 点「取消」正常关闭回到选择车队；再次点击入口可重复打开；
- 点击系统栏原版「设置」按钮（id 1）仍打开原版设置页（标题 `设置`、5 个标签页与选项、无自定义文案），日志 `DisplayDialBox(7) : Dialbox_Options`；取消可关闭；
- 退出后 29 个存档（及快照内全部 180 个云存档文件）与 `~mods` 均按 SHA-256 完整还原。

修复版两次实机后，退出游戏并按 SHA-256 核对还原：29 个存档无变化、180 个云存档文件无增减无改动（`cloud changed=0 added=[] removed=[]`）、`~mods` 还原为 `PCM26Challenge_P.pak`（`C8A59BB4…30593EB`）+ `PCMAssets_P.pak`（未动），实验包已移除。

## 安装注意（自行尝试时）

- 只适用 Steam Build **27476508**；构建器会校验原版 Chk 哈希，不符直接失败。
- `PCM26Super_P.pak` 与 `nego-mod` / `challenge-mod` 的独立 pak 互斥，安装前请先移走冲突 pak 并备份存档与 `~mods`。
- 本模块会覆写系统栏 XML（影响所有使用 `header_System` 的页面），且占用 click id 5 / dialbox 32766、车手资料页标签索引 8；与其他修改系统栏、dialbox 分派或 `GeneratePageRiders`/`TabRiders_OnSelectTab` 的 Mod 可能冲突。
- 仅实验用途，不建议覆盖正式使用的 Mod 包。

## 已知限制与下一步

- 独立页（`PCM26NativePage`）上的自定义 Caption 仍为只读展示，尚未给独立页接自定义交互按钮（默认 / 取消 / 保存仍是原版行为）；车手标签面板已带 1 个可用按钮（v0.4.0）。
- `Window_Group` 只是视觉隐藏，原版选项页数据对象 `cOptionMenu` 仍由原生链创建。
- 入口按钮出现在所有使用 `header_System` 的页面（包括选择车队等带顶部系统栏的界面）。
- 车手标签面板目前显示姓名、年龄、车手 ID 与固定提示；未展示车队/合同/能力等更多字段，按钮为 2 模式切换（车手页 / 说明页），未做写入或跳转其它页面。
- 下一步：车手面板接入更多原生字段（车队、合同、能力）、复用同一按钮机制给独立页与其它页面加入口、评估在非 `header_System` 页面的入口。
