# 原生 GUI 页面 / 独立菜单入口 / 车手资料页扩展标签 / 生涯子导航入口 / 续约谈判桌与落盘签约 / 自有持久化 / 谈判信誉与冷却 / 谈判状态行 / 关键属性与潜力 / 谈判账本与原生报价行同步（native_ui v0.14.0）
# 原生 GUI 页面 / 独立菜单入口 / 车手资料页扩展标签 / 生涯子导航入口 / 续约谈判桌与落盘签约 / 自有持久化 / 谈判信誉与冷却 / 谈判状态行 / 关键属性与潜力 / 谈判账本与原生报价行同步（native_ui v0.14.0）


> 实验性模块，**默认不装入**，不进 `--module all`，没有 GitHub Release。目标是验证「用游戏自己的原生 GUI 机制做我们自己的界面」：
> 实验性模块，**默认不装入**，不进 `--module all`，没有 GitHub Release。目标是验证「用游戏自己的原生 GUI 机制做我们自己的界面」：
> ① 独立新菜单入口 + 独立 dialbox 原生页（v0.2.0）；② 车手资料页（`sp_career_world_riders`）的**第 9 个原生标签**（v0.3.0）；③ 该标签**动态显示当前车手数据**并带**可点击的原生按钮**（v0.4.0）；④ 更多车手字段 + 面板按钮跳原版标签 / 弹出独立页 + 独立页自身可交互（v0.5.0）；⑤ 生涯页子导航栏第 6 个入口「PCM26 实验」（v0.6.0）；⑥ 独立页工具台动态信息（当前赛季 / 我的车队）+ 车手面板扩到 7 行（v0.7.0）；⑦ 工具台加**当前日期 / 车队余额 / 5 个跨页跳转按钮**（生涯主页 / 设施 / 赞助商 / 财务 / 国家队），非生涯上下文加占位守卫，多人头部模板加同款「PCM26 实验」入口（v0.8.0）；⑧ 合同面板加原生「**PCM26 还价**」按钮，弹出**续约谈判桌**（独立页 mode 2）：以原生工资诉求/耐心为锚的多轮还价、诚意回合、年限/角色综合加成、成交作废与页面美化（v0.9.0）；⑨ 谈判桌**成交后一键落盘签约**（v0.9.1）：按原生 `OnPropose` 写 `0xAFF` 报价行（工资/年限/角色/日期）→ `Contract_SetOfferStatus(5)`（对方接受）→ `Contract_SetOfferStatus(4)`（原生 `SignContract` + `TransferValidation`）；⑩ **已签约防重复拦截**（v0.9.2）：`0xA03==4` 时拒绝再开谈判桌并提示「该车手已签约」；⑪ **自有持久化 + 日推进事件钩子**（v0.10.0）：把 `GAM_procyclist_data`（表 `0xCBFF` / 键列 `0xCB01` / 值列 `0xCB02`）当键值存储读写 `PCM26_` 前缀字段（`PCM26_dayturn_count`），新挂 `System_CM5_OnDayTurn`（`0x21AF24`）每次日推进 +1；工具台/谈判桌新增持久化读数行与「计数 +1」自检按钮；⑫ **谈判信誉与冷却**（v0.11.0）：谈崩 → 球队信誉 `PCM26_nego_rep` −1（钳制 −3..+3）+ 该车手冷却至 `today+21 天`（`PCM26_nego_cd_<riderId>`，`DateYMD_AddDay(1241)`）；签约落盘成功 → 信誉 +1；开桌时冷却未到期则按钮变「谈判冷却中」不开桌，信誉影响诚意回合数（±2，最终 1..5）；工具台/谈判桌持久化行追加「· 谈判信誉 N」；⑬ **车手标签第 8 行「谈判状态」**（v0.12.0）：在车手 PCM26 标签读本车手冷却到期日与球队信誉，显示 `谈判状态：可谈判/冷却中 · 至 2030-9-26 · 信誉 N`（`DateYMD_GetYear/Month/Day 1242/1243/1244` 解码日期到 Caption——Caption 支持动态串，弥补按钮只能静态文案的缺口）；⑭ **车手标签第 9 行「关键属性 + 潜力」**（v0.13.0，机制② 数据读取验证）：`Join_iGet` 读 `DYN_cyclist` 五维（0xB22/0xB25/0xB2E/0xB34/0xB43）+ `Join_fGet` 读潜力（0xBA1 浮点，`ftoi` 截断），实机与离线存档逐值一致；⑮ **谈判账本 + 原生报价行同步**（v0.14.0）：成交/谈崩累计（`PCM26_nego_deals` / `PCM26_nego_busts`）+ 每车手关系（`PCM26_rel_<riderId>`，−3..+3，成交 +1/谈崩 −1）；开桌诚意修正改为 `rep + rel`；提交前确保 `0xAFF` 报价行存在并把 `0xA0C iPatienceTries` 读旧值 +1 写回（同 `OnPropose` 语义），接受写 `0xA03=5`、谈崩写 `0xA03=8` 并 `EXT 177` 同步——原版提议面板同步显示破裂/已签约状态；车手标签第 8 行追加「· 关系 N」。
> ① 独立新菜单入口 + 独立 dialbox 原生页（v0.2.0）；② 车手资料页（`sp_career_world_riders`）的**第 9 个原生标签**（v0.3.0）；③ 该标签**动态显示当前车手数据**并带**可点击的原生按钮**（v0.4.0）；④ 更多车手字段 + 面板按钮跳原版标签 / 弹出独立页 + 独立页自身可交互（v0.5.0）；⑤ 生涯页子导航栏第 6 个入口「PCM26 实验」（v0.6.0）；⑥ 独立页工具台动态信息（当前赛季 / 我的车队）+ 车手面板扩到 7 行（v0.7.0）；⑦ 工具台加**当前日期 / 车队余额 / 5 个跨页跳转按钮**（生涯主页 / 设施 / 赞助商 / 财务 / 国家队），非生涯上下文加占位守卫，多人头部模板加同款「PCM26 实验」入口（v0.8.0）；⑧ 合同面板加原生「**PCM26 还价**」按钮，弹出**续约谈判桌**（独立页 mode 2）：以原生工资诉求/耐心为锚的多轮还价、诚意回合、年限/角色综合加成、成交作废与页面美化（v0.9.0）；⑨ 谈判桌**成交后一键落盘签约**（v0.9.1）：按原生 `OnPropose` 写 `0xAFF` 报价行（工资/年限/角色/日期）→ `Contract_SetOfferStatus(5)`（对方接受）→ `Contract_SetOfferStatus(4)`（原生 `SignContract` + `TransferValidation`）；⑩ **已签约防重复拦截**（v0.9.2）：`0xA03==4` 时拒绝再开谈判桌并提示「该车手已签约」；⑪ **自有持久化 + 日推进事件钩子**（v0.10.0）：把 `GAM_procyclist_data`（表 `0xCBFF` / 键列 `0xCB01` / 值列 `0xCB02`）当键值存储读写 `PCM26_` 前缀字段（`PCM26_dayturn_count`），新挂 `System_CM5_OnDayTurn`（`0x21AF24`）每次日推进 +1；工具台/谈判桌新增持久化读数行与「计数 +1」自检按钮；⑫ **谈判信誉与冷却**（v0.11.0）：谈崩 → 球队信誉 `PCM26_nego_rep` −1（钳制 −3..+3）+ 该车手冷却至 `today+21 天`（`PCM26_nego_cd_<riderId>`，`DateYMD_AddDay(1241)`）；签约落盘成功 → 信誉 +1；开桌时冷却未到期则按钮变「谈判冷却中」不开桌，信誉影响诚意回合数（±2，最终 1..5）；工具台/谈判桌持久化行追加「· 谈判信誉 N」；⑬ **车手标签第 8 行「谈判状态」**（v0.12.0）：在车手 PCM26 标签读本车手冷却到期日与球队信誉，显示 `谈判状态：可谈判/冷却中 · 至 2030-9-26 · 信誉 N`（`DateYMD_GetYear/Month/Day 1242/1243/1244` 解码日期到 Caption——Caption 支持动态串，弥补按钮只能静态文案的缺口）；⑭ **车手标签第 9 行「关键属性 + 潜力」**（v0.13.0，机制② 数据读取验证）：`Join_iGet` 读 `DYN_cyclist` 五维（0xB22/0xB25/0xB2E/0xB34/0xB43）+ `Join_fGet` 读潜力（0xBA1 浮点，`ftoi` 截断），实机与离线存档逐值一致；⑮ **谈判账本 + 原生报价行同步**（v0.14.0）：成交/谈崩累计（`PCM26_nego_deals` / `PCM26_nego_busts`）+ 每车手关系（`PCM26_rel_<riderId>`，−3..+3，成交 +1/谈崩 −1）；开桌诚意修正改为 `rep + rel`；提交前确保 `0xAFF` 报价行存在并把 `0xA0C iPatienceTries` 读旧值 +1 写回（同 `OnPropose` 语义），接受写 `0xA03=5`、谈崩写 `0xA03=8` 并 `EXT 177` 同步——原版提议面板同步显示破裂/已签约状态；车手标签第 8 行追加「· 关系 N」。
>
>
> 全部能力都走游戏自己的 GUI 链（`BuildComponentFromFile` / `Gui_Post` / `ReplaceLocalizationTag` / 原版 `TabPanel` / 原版 `_Button0` / 原版 `cOptionMenu`），**不改 DLL**；v0.9.1 起仅在玩家主动点击「签约落盘」时按原生链路写报价行与合同（见 E 节）。以下路径与偏移均以 Steam Build **27476508**（`PCM26_shipping_1.12.0.706`）为准，实机验证后存档与 `~mods` 均按 SHA-256 还原。
> 全部能力都走游戏自己的 GUI 链（`BuildComponentFromFile` / `Gui_Post` / `ReplaceLocalizationTag` / 原版 `TabPanel` / 原版 `_Button0` / 原版 `cOptionMenu`），**不改 DLL**；v0.9.1 起仅在玩家主动点击「签约落盘」时按原生链路写报价行与合同（见 E 节）。以下路径与偏移均以 Steam Build **27476508**（`PCM26_shipping_1.12.0.706`）为准，实机验证后存档与 `~mods` 均按 SHA-256 还原。


## 版本进度
## 版本进度


| 版本 | 内容 | wrap 钩子 | 追加字节 | 实验包 SHA-256（前 8 位） |
| 版本 | 内容 | wrap 钩子 | 追加字节 | 实验包 SHA-256（前 8 位） |
| --- | --- | --- | --- | --- |
| --- | --- | --- | --- | --- |
| v0.1.0 | 选项页模板换成 `PCM26NativePage.xml`（选项页内附加自建区域） | 2 | 105 | `066216d3` |
| v0.1.0 | 选项页模板换成 `PCM26NativePage.xml`（选项页内附加自建区域） | 2 | 105 | `066216d3` |
| v0.2.0 | 独立菜单入口 `PCM26_Entry` + 独立 dialbox `0x7FFE` + 独立原生页 | 6 | 834 | `6b60e6a8` |
| v0.2.0 | 独立菜单入口 `PCM26_Entry` + 独立 dialbox `0x7FFE` + 独立原生页 | 6 | 834 | `6b60e6a8` |
| v0.3.0 | 车手资料页第 9 个原生标签「PCM26」+ 自建面板 `PCM26RiderTab.xml` | 8 | 1316 | `0deae2f8` |
| v0.3.0 | 车手资料页第 9 个原生标签「PCM26」+ 自建面板 `PCM26RiderTab.xml` | 8 | 1316 | `0deae2f8` |
| v0.4.0 | 第 9 个标签动态显示当前车手数据 + 面板内原生按钮（车手页 ↔ 说明页） | 9 | 2184 | `784c2d35` |
| v0.4.0 | 第 9 个标签动态显示当前车手数据 + 面板内原生按钮（车手页 ↔ 说明页） | 9 | 2184 | `784c2d35` |
| v0.5.0 | 面板补「年初年龄 / 下赛季车队」字段 + 3 个联动按钮（跳原版「提议」「概览」标签、弹 PCM26 独立页）+ 独立页按钮切换概览/实现细节 | 10 | 3821 | `2b260946` |
| v0.5.0 | 面板补「年初年龄 / 下赛季车队」字段 + 3 个联动按钮（跳原版「提议」「概览」标签、弹 PCM26 独立页）+ 独立页按钮切换概览/实现细节 | 10 | 3821 | `2b260946` |
| v0.6.0 | 生涯页子导航第 6 项「PCM26 实验」（覆写 `header-career-procyclist.xml` 声明 Widget，点开 PCM26 独立页；所有生涯子页共享） | 11 | 4041 | `c6a36b31` |
| v0.6.0 | 生涯页子导航第 6 项「PCM26 实验」（覆写 `header-career-procyclist.xml` 声明 Widget，点开 PCM26 独立页；所有生涯子页共享） | 11 | 4041 | `c6a36b31` |
| v0.7.0 | 独立页「工具台」动态信息（当前赛季 / 我的车队）+ 车手面板扩到 7 行（新增当前赛季、身高体重 `GameManager_GetSize/GetWeight`） | 11 | 4450 | `5f21725f` |
| v0.7.0 | 独立页「工具台」动态信息（当前赛季 / 我的车队）+ 车手面板扩到 7 行（新增当前赛季、身高体重 `GameManager_GetSize/GetWeight`） | 11 | 4450 | `5f21725f` |
| v0.8.0 | 工具台加当前日期 / 车队余额 + 5 个跨页跳转按钮（`DisplaySubPage` 跳生涯主页/设施/赞助商/财务/国家队）；非生涯上下文（无队伍/无 DB）占位守卫；新增 `header-multiplayer.xml` 声明「PCM26 实验」入口 | 11 | 5827 | `c3c21b6e` |
| v0.8.0 | 工具台加当前日期 / 车队余额 + 5 个跨页跳转按钮（`DisplaySubPage` 跳生涯主页/设施/赞助商/财务/国家队）；非生涯上下文（无队伍/无 DB）占位守卫；新增 `header-multiplayer.xml` 声明「PCM26 实验」入口 | 11 | 5827 | `c3c21b6e` |
| v0.9.0 | 合同面板加原生「PCM26 还价」按钮 → 独立页「续约谈判桌」mode 2（原生 990 工资诉求 / 802 耐心为锚的多轮还价、诚意回合、年限/角色综合加成、成交作废；页内标题/分隔线/强调色美化；新增合同面板 XML 覆写） | 13 | 18204 | `c826b7e2` |
| v0.9.0 | 合同面板加原生「PCM26 还价」按钮 → 独立页「续约谈判桌」mode 2（原生 990 工资诉求 / 802 耐心为锚的多轮还价、诚意回合、年限/角色综合加成、成交作废；页内标题/分隔线/强调色美化；新增合同面板 XML 覆写） | 13 | 18204 | `c826b7e2` |
| v0.9.1 | 谈判桌成交（state=1）后主按钮变「签约落盘」：`Join_iFind(0xA01,rider)` 找既有报价行，无则 `AcquireOfferId` 建行 → `Join_iSet` 写 0xA04 工资 / 0xA05 年限 / 0xA0D 角色 / 0xA08 日期 → `Contract_SetOfferStatus(5)`→`(4)` 原生签约 → `Database_SendSynchronization`；签约后 state=3 锁定调参；修复 `emit_compute_bonus` 重复展开时同名标签互相覆盖导致提交分支失效的旧缺陷 | 13 | 19567 | `1a9f70de` |
| v0.9.1 | 谈判桌成交（state=1）后主按钮变「签约落盘」：`Join_iFind(0xA01,rider)` 找既有报价行，无则 `AcquireOfferId` 建行 → `Join_iSet` 写 0xA04 工资 / 0xA05 年限 / 0xA0D 角色 / 0xA08 日期 → `Contract_SetOfferStatus(5)`→`(4)` 原生签约 → `Database_SendSynchronization`；签约后 state=3 锁定调参；修复 `emit_compute_bonus` 重复展开时同名标签互相覆盖导致提交分支失效的旧缺陷 | 13 | 19567 | `1a9f70de` |
| v0.9.2 | P0 防重复签约：`contract_nego_click` 入口先查 0xAFF 报价行，若 `offerId>=1` 且 `0xA03==4`（已签约）则将按钮文案改为「该车手已签约」并拒绝再开谈判桌；未签约时还原「PCM26 还价」文案 | 13 | 19829 | `d69ce066` |
| v0.9.2 | P0 防重复签约：`contract_nego_click` 入口先查 0xAFF 报价行，若 `offerId>=1` 且 `0xA03==4`（已签约）则将按钮文案改为「该车手已签约」并拒绝再开谈判桌；未签约时还原「PCM26 还价」文案 | 13 | 19829 | `d69ce066` |
| v0.10.0 | 自有持久化（`GAM_procyclist_data` 0xCBFF 键值表，键前缀 `PCM26_`）+ 日推进事件钩子 `day_turn_persist`（`System_CM5_OnDayTurn` 0x21AF24，EXT 915 之后 / SaveDatabase 之前）；工具台与谈判桌显示 `PCM26 持久化:日推进 N`，新增「计数 +1」自检按钮（id 83：读 → +1 → AddRow/Join_szSet/Join_iSet 写回 → EXT 177 → 重绘） | 14 | 24017 | `0a6a990b` |
| v0.10.0 | 自有持久化（`GAM_procyclist_data` 0xCBFF 键值表，键前缀 `PCM26_`）+ 日推进事件钩子 `day_turn_persist`（`System_CM5_OnDayTurn` 0x21AF24，EXT 915 之后 / SaveDatabase 之前）；工具台与谈判桌显示 `PCM26 持久化:日推进 N`，新增「计数 +1」自检按钮（id 83：读 → +1 → AddRow/Join_szSet/Join_iSet 写回 → EXT 177 → 重绘） | 14 | 24017 | `0a6a990b` |
| v0.11.0 | 谈判信誉/冷却（机制①）：谈崩 → 信誉 `PCM26_nego_rep` −1 + 该车手冷却 `PCM26_nego_cd_<rider>` = `DateYMD_AddDay(today, 21)`；签约落盘 → 信誉 +1（钳制 −3..+3）；开桌入口冷却未到期 → 按钮静态文案「谈判冷却中」不开桌；信誉按 ±2 上限修正诚意回合（最终 1..5）；持久化行追加「· 谈判信誉 N」 | 14 | 28781 | `ef3f7e81` |
| v0.11.0 | 谈判信誉/冷却（机制①）：谈崩 → 信誉 `PCM26_nego_rep` −1 + 该车手冷却 `PCM26_nego_cd_<rider>` = `DateYMD_AddDay(today, 21)`；签约落盘 → 信誉 +1（钳制 −3..+3）；开桌入口冷却未到期 → 按钮静态文案「谈判冷却中」不开桌；信誉按 ±2 上限修正诚意回合（最终 1..5）；持久化行追加「· 谈判信誉 N」 | 14 | 28781 | `ef3f7e81` |
| v0.12.0 | 车手资料页 PCM26 标签新增第 8 行「谈判状态」：读本车手 `PCM26_nego_cd_<rider>` 与 `PCM26_nego_rep`，显示 `可谈判` / `冷却中 · 至 年-月-日` + ` · 信誉 N`（日期用 1242/1243/1244 解码进 Caption；无 DB 显示「—」）；XML 加 Caption、4 个按钮下移至 Y=344 | 14 | 29667 | `d4858ee6` |
| v0.12.0 | 车手资料页 PCM26 标签新增第 8 行「谈判状态」：读本车手 `PCM26_nego_cd_<rider>` 与 `PCM26_nego_rep`，显示 `可谈判` / `冷却中 · 至 年-月-日` + ` · 信誉 N`（日期用 1242/1243/1244 解码进 Caption；无 DB 显示「—」）；XML 加 Caption、4 个按钮下移至 Y=344 | 14 | 29667 | `d4858ee6` |
| v0.13.0 | 车手标签第 9 行「关键属性 + 潜力」：`Join_iGet` 读五维（0xB22/0xB25/0xB2E/0xB34/0xB43）+ `Join_fGet(240)` 读潜力（0xBA1 浮点）→ `ftoi(44)` 截断；XML 加 Line9、按钮下移至 Y=376；机制② U23 看板的数据读取半壁验证通过（枚举仍待解） | 14 | 30311 | `992b29c2` |
| v0.14.0 | 谈判账本 + 原生报价行同步：`PCM26_nego_deals` / `PCM26_nego_busts` 累计成交/谈崩，`PCM26_rel_<riderId>` 车手关系（成交 +1 / 谈崩 −1，钳 −3..+3），诚意修正改用 `rep + rel`；提交时 ensure `0xAFF` 行并 `0xA0C` 读旧值 +1 写回，接受 `0xA03=5`、谈崩 `0xA03=8`，`EXT 177` 同步；持久化行增「成交 D · 谈崩 B」，车手第 8 行增「关系 N」 | 14 | 37953 | `89caefff` |
| v0.13.0 | 车手标签第 9 行「关键属性 + 潜力」：`Join_iGet` 读五维（0xB22/0xB25/0xB2E/0xB34/0xB43）+ `Join_fGet(240)` 读潜力（0xBA1 浮点）→ `ftoi(44)` 截断；XML 加 Line9、按钮下移至 Y=376；机制② U23 看板的数据读取半壁验证通过（枚举仍待解） | 14 | 30311 | `992b29c2` |


## 当前做到了什么
## 当前做到了什么


在 Build **27476508**（`PCM26_shipping_1.12.0.706`）上：
在 Build **27476508**（`PCM26_shipping_1.12.0.706`）上：


### A. 车手资料页原生扩展标签（v0.3.0 → v0.5.0）
### A. 车手资料页原生扩展标签（v0.3.0 → v0.5.0）


1. **原生 LocalTabs 第 9 个标签**：车手资料页（世界 → 车手）的 `LocalTabs_Group` 一行原有 8 个原版标签（概览 / 2030 赛季 / 备战程度 / 训练 / 发展 / 最佳成绩 / 经理模式 / 提议，索引 0–7）。我们在 `GeneratePageRiders` 注册完 8 个原版标签之后，以原生 `MultiRes_AddStrTab` 消息追加第 9 个标签「**PCM26**」（索引 8）。
1. **原生 LocalTabs 第 9 个标签**：车手资料页（世界 → 车手）的 `LocalTabs_Group` 一行原有 8 个原版标签（概览 / 2030 赛季 / 备战程度 / 训练 / 发展 / 最佳成绩 / 经理模式 / 提议，索引 0–7）。我们在 `GeneratePageRiders` 注册完 8 个原版标签之后，以原生 `MultiRes_AddStrTab` 消息追加第 9 个标签「**PCM26**」（索引 8）。
2. **自建原生面板**：面板 `PCM26RiderTab.xml`（1590×550，与 `LocalTabs_Group` 的 1590×580 贴合）由原生 `BuildComponentFromFile` 构建；文字用原生 `ReplaceLocalizationTag` 写入 9 个 Caption（标题、7 行内容、脚注），标签按钮、面板显隐、材质切换全部由原版 `TabPanel` 负责。
2. **自建原生面板**：面板 `PCM26RiderTab.xml`（1590×550，与 `LocalTabs_Group` 的 1590×580 贴合）由原生 `BuildComponentFromFile` 构建；文字用原生 `ReplaceLocalizationTag` 写入 9 个 Caption（标题、7 行内容、脚注），标签按钮、面板显隐、材质切换全部由原版 `TabPanel` 负责。
3. **选择路由**：`TabRiders_OnSelectTab` 入口带 `index < 8` 断言。钩子判断 `index == 8`，命中则复刻原函数前两行（`slot[1]=GetThis()`、`slot[2]=GetData(this)`）、写 `data[10]=8`、按 env 模式重绘内容后跳原函数收尾 `0x3B6069`；原版 0–7 经链尾蹦床重放。
3. **选择路由**：`TabRiders_OnSelectTab` 入口带 `index < 8` 断言。钩子判断 `index == 8`，命中则复刻原函数前两行（`slot[1]=GetThis()`、`slot[2]=GetData(this)`）、写 `data[10]=8`、按 env 模式重绘内容后跳原函数收尾 `0x3B6069`；原版 0–7 经链尾蹦床重放。
4. **动态车手数据（v0.4.0 / v0.5.0 / v0.7.0）**：选中索引 8 时读取 `data[0]`（车手 ID），调用原版脚本函数填 7 行：
4. **动态车手数据（v0.4.0 / v0.5.0 / v0.7.0）**：选中索引 8 时读取 `data[0]`（车手 ID），调用原版脚本函数填 7 行：
   - `当前车手：<GetCyclistFullName> · <GetComputedAge> 岁`（ICALL `0x99270` / `0x9B58E`）
   - `当前车手：<GetCyclistFullName> · <GetComputedAge> 岁`（ICALL `0x99270` / `0x9B58E`）
   - `车手 ID：<data[0]>`
   - `车手 ID：<data[0]>`
   - `当前赛季：<DateYMD_GetCurrentYear> 年`（EXT `1235`，v0.7.0）
   - `当前赛季：<DateYMD_GetCurrentYear> 年`（EXT `1235`，v0.7.0）
   - `年初年龄：<GetCyclistAgeAtBeginning> 岁`（ICALL `0x8A5A6`，v0.5.0）
   - `年初年龄：<GetCyclistAgeAtBeginning> 岁`（ICALL `0x8A5A6`，v0.5.0）
   - `身高体重：<GameManager_GetSize> cm · <GameManager_GetWeight> kg`（EXT `1182` / `1183`，v0.7.0）
   - `身高体重：<GameManager_GetSize> cm · <GameManager_GetWeight> kg`（EXT `1182` / `1183`，v0.7.0）
   - `下赛季车队：<GetCyclistNextSeasonTeam>`（ICALL `0x8A174`，v0.5.0）
   - `下赛季车队：<GetCyclistNextSeasonTeam>`（ICALL `0x8A174`，v0.5.0）
   - 提示行 + 固定脚注；切换左侧车手或切回本标签会自动重绘。
   - 提示行 + 固定脚注；切换左侧车手或切回本标签会自动重绘。
   - 尝试过「合同到期」：`GetCyclistContractYearEnd`（`0x9FAA2`）对当前车手返回 `0`；复刻 TopPanel 的 `Join_iGet(Join(DB,2821),1,id)` 查库链时 `GLOBAL[10972]` 返回 `0`，而用页面 `data[2]`、`GLOBAL[10973]`/`[10974]` 作 Join 基对象会 `Crash CyaScript`，故未采用（原生合同标签页显示 2033）。
   - 尝试过「合同到期」：`GetCyclistContractYearEnd`（`0x9FAA2`）对当前车手返回 `0`；复刻 TopPanel 的 `Join_iGet(Join(DB,2821),1,id)` 查库链时 `GLOBAL[10972]` 返回 `0`，而用页面 `data[2]`、`GLOBAL[10973]`/`[10974]` 作 Join 基对象会 `Crash CyaScript`，故未采用（原生合同标签页显示 2033）。
5. **面板内 4 个原生按钮（v0.4.0 / v0.5.0）**：`PCM26RiderTab.xml` 内嵌 4 个 `_Button0` 控件，由 `rider_add_tab` 统一 `SetButtonBehavior(根组件, 按钮, click id)`（ICALL `0x1B3FD1`）并写按钮文案；点击经页面 `TabRiders_OnClickId` 入口钩子（`0x3B1DB4`）按 id 分流：
5. **面板内 4 个原生按钮（v0.4.0 / v0.5.0）**：`PCM26RiderTab.xml` 内嵌 4 个 `_Button0` 控件，由 `rider_add_tab` 统一 `SetButtonBehavior(根组件, 按钮, click id)`（ICALL `0x1B3FD1`）并写按钮文案；点击经页面 `TabRiders_OnClickId` 入口钩子（`0x3B1DB4`）按 id 分流：
   - `77` `PCM26_RiderButton`「查看实现说明 / 查看车手数据」：翻转 env `pcm26_rider_mode` → `Gui_Post(data[12], 'SelectTab', 8)` 重投回来重绘（车手页 ↔ 说明页）；
   - `77` `PCM26_RiderButton`「查看实现说明 / 查看车手数据」：翻转 env `pcm26_rider_mode` → `Gui_Post(data[12], 'SelectTab', 8)` 重投回来重绘（车手页 ↔ 说明页）；
   - `78` `PCM26_RiderTabButton`「打开提议标签」：`Gui_Post(data[12], 'SelectTab', 7)` 直接打开原版「提议」标签；
   - `78` `PCM26_RiderTabButton`「打开提议标签」：`Gui_Post(data[12], 'SelectTab', 7)` 直接打开原版「提议」标签；
   - `79` `PCM26_RiderOverviewButton`「返回概览标签」：`Gui_Post(data[12], 'SelectTab', 0)` 返回原版「概览」；
   - `79` `PCM26_RiderOverviewButton`「返回概览标签」：`Gui_Post(data[12], 'SelectTab', 0)` 返回原版「概览」；
   - `80` `PCM26_RiderPageButton`「打开独立页」：`Gui_Post(GLOBAL[12357], 'DisplayDialBox', GetCurrentPage(), 0x7FFE)` 直接弹出 PCM26 原生独立页（复用 v0.2.0 的 dialbox 路由）。
   - `80` `PCM26_RiderPageButton`「打开独立页」：`Gui_Post(GLOBAL[12357], 'DisplayDialBox', GetCurrentPage(), 0x7FFE)` 直接弹出 PCM26 原生独立页（复用 v0.2.0 的 dialbox 路由）。
6. **页面重建/切换车手/切换子页**：第 9 个标签随 `GeneratePageRiders` 每次构建一次性追加，切车手不会重复追加；切走再切回仍只有 1 个「PCM26」标签且可正常选中；重建时模式归 0。
6. **页面重建/切换车手/切换子页**：第 9 个标签随 `GeneratePageRiders` 每次构建一次性追加，切车手不会重复追加；切走再切回仍只有 1 个「PCM26」标签且可正常选中；重建时模式归 0。


### B. 独立新菜单入口 + 独立原生页（v0.2.0 / v0.5.0 可交互）
### B. 独立新菜单入口 + 独立原生页（v0.2.0 / v0.5.0 可交互）


1. **独立新菜单入口**：覆写 `header_System.xml`，在原 5 个按钮（Home / GameConfig / Settings / Help / Quit，click id 0–4）之外新增 `PCM26_Entry`（组件数组下标 5、click id 5）。
1. **独立新菜单入口**：覆写 `header_System.xml`，在原 5 个按钮（Home / GameConfig / Settings / Help / Quit，click id 0–4）之外新增 `PCM26_Entry`（组件数组下标 5、click id 5）。
2. **独立 dialbox 路由**：点击新按钮（或车手面板按钮 80）以 `0x7FFE` 投递原生 `DisplayDialBox`；`NewDialbox` 命中后置路由标记并调用原版 `NewDialbox_OptionMenu`，由其选用 `PCM26NativePage.xml` 并隐藏 `Window_Group`；原版设置页（id 1 → dialbox 7）不变。
2. **独立 dialbox 路由**：点击新按钮（或车手面板按钮 80）以 `0x7FFE` 投递原生 `DisplayDialBox`；`NewDialbox` 命中后置路由标记并调用原版 `NewDialbox_OptionMenu`，由其选用 `PCM26NativePage.xml` 并隐藏 `Window_Group`；原版设置页（id 1 → dialbox 7）不变。
3. **独立页交互（v0.5.0 / v0.8.0）**：`PCM26NativePage.xml` 提供 1 个切换按钮 `PCM26_PageButton`（260×32）与 5 个跳转按钮 `PCM26_JumpHome/Infra/Sponsor/Finance/NationButton`（170×32，一排位于切换按钮下方）；`fill_captions` 打开页面时初始化 env `pcm26_page_mode=0`、渲染「工具台」页、写全部按钮文案并 `SetButtonBehavior(root, btn, id)`（切换 77、跳转 78–82）。`OptionMenu_OnClickId` 入口钩子（`0x225CE3`）按 id 分流：77 翻转模式并重填 4+2 个 Caption（工具台 ↔ 实现细节页）；78–82 投 `Gui_Post(GLOBAL[12357], 'DisplaySubPage', GLOBAL[槽])` 直接跳转原版子页（槽取自 `NewSubPage` 分派表：`12248` 生涯主页 `New_Main_Page_Dashboard`、`12263` 设施、`12264` 赞助商、`12268` 财务 `New_Main_Page_BilanFinancier`、`12273` 国家队 `New_Main_Page_SelectNatTeam`），随后跳原函数收尾 `0x2262CF`；原版默认 / 取消 / 保存按钮（id -5/-4/-3 等）仍走链尾重放，行为不变。
3. **独立页交互（v0.5.0 / v0.8.0）**：`PCM26NativePage.xml` 提供 1 个切换按钮 `PCM26_PageButton`（260×32）与 5 个跳转按钮 `PCM26_JumpHome/Infra/Sponsor/Finance/NationButton`（170×32，一排位于切换按钮下方）；`fill_captions` 打开页面时初始化 env `pcm26_page_mode=0`、渲染「工具台」页、写全部按钮文案并 `SetButtonBehavior(root, btn, id)`（切换 77、跳转 78–82）。`OptionMenu_OnClickId` 入口钩子（`0x225CE3`）按 id 分流：77 翻转模式并重填 4+2 个 Caption（工具台 ↔ 实现细节页）；78–82 投 `Gui_Post(GLOBAL[12357], 'DisplaySubPage', GLOBAL[槽])` 直接跳转原版子页（槽取自 `NewSubPage` 分派表：`12248` 生涯主页 `New_Main_Page_Dashboard`、`12263` 设施、`12264` 赞助商、`12268` 财务 `New_Main_Page_BilanFinancier`、`12273` 国家队 `New_Main_Page_SelectNatTeam`），随后跳原函数收尾 `0x2262CF`；原版默认 / 取消 / 保存按钮（id -5/-4/-3 等）仍走链尾重放，行为不变。
4. **工具台动态信息（v0.7.0 / v0.8.0）**：工具台页（mode 0）共 6 处自定义内容：
4. **工具台动态信息（v0.7.0 / v0.8.0）**：工具台页（mode 0）共 6 处自定义内容：
   - 主句：`当前赛季：<DateYMD_GetCurrentYear> 年 · 我的车队：<RetrieveTeamName(GetMySeasonTeamId())>`（EXT `1235`，ICALL `0x8AA91` / `0x211E3F`）；
   - 主句：`当前赛季：<DateYMD_GetCurrentYear> 年 · 我的车队：<RetrieveTeamName(GetMySeasonTeamId())>`（EXT `1235`，ICALL `0x8AA91` / `0x211E3F`）；
   - 日期行 `PCM26_Date_Caption`：`当前日期：<year> 年 <month> 月 <day> 日`（EXT `1235` / `1236` / `1237`，实机 `2030 年 9 月 5 日`）；
   - 日期行 `PCM26_Date_Caption`：`当前日期：<year> 年 <month> 月 <day> 日`（EXT `1235` / `1236` / `1237`，实机 `2030 年 9 月 5 日`）；
   - 余额行 `PCM26_Wallet_Caption`：`车队余额：<BilanFinance_iGetCurrentBalance>`（ICALL `0x2C8A19`，实机 `3874825`，与财务页 `3,874,825 €` 一致）；
   - 余额行 `PCM26_Wallet_Caption`：`车队余额：<BilanFinance_iGetCurrentBalance>`（ICALL `0x2C8A19`，实机 `3874825`，与财务页 `3,874,825 €` 一致）；
   - 底部标题 / 说明为入口说明，按钮「查看实现细节」；
   - 底部标题 / 说明为入口说明，按钮「查看实现细节」；
   - **非生涯上下文守卫（v0.8.0）**：多人 / 主菜单等页面打开工具台时 `GetMySeasonTeamId()` 不是有效队伍 id，直接 `RetrieveTeamName` 会 `Crash CyaScript`（实机踩坑）；现在 `if_ge(teamId, 1)` 失败显示「未进入生涯模式」，余额再检查 `GLOBAL[10972] == 0` 显示「—」。生涯内行为不变（实机复验仍显示真实车队与余额）。
   - **非生涯上下文守卫（v0.8.0）**：多人 / 主菜单等页面打开工具台时 `GetMySeasonTeamId()` 不是有效队伍 id，直接 `RetrieveTeamName` 会 `Crash CyaScript`（实机踩坑）；现在 `if_ge(teamId, 1)` 失败显示「未进入生涯模式」，余额再检查 `GLOBAL[10972] == 0` 显示「—」。生涯内行为不变（实机复验仍显示真实车队与余额）。
   - 模式 1 为 4 段实现说明 + 日期/余额来源说明，按钮「返回工具台」。
   - 模式 1 为 4 段实现说明 + 日期/余额来源说明，按钮「返回工具台」。


### C. 生涯页子导航新入口（v0.6.0）
### C. 生涯页子导航新入口（v0.6.0）


1. **覆写 `header-career-procyclist.xml`**：在生涯页头部模板的原有节点（`SystemBar` / `NavBar` / `Submenus` / `Interruption`）之外，于 `Submenus` 之后声明一个原生 Widget：`<Widget WidgetName="header_SubMenuButton" Name="PCM26_SubEntry">`，位置 `(452, 72)`（原版 5 个子导航按钮：生涯主页 / 设施 / 赞助商 / 财务 / 国家队，其右侧）、尺寸 `100×30`。
1. **覆写 `header-career-procyclist.xml`**：在生涯页头部模板的原有节点（`SystemBar` / `NavBar` / `Submenus` / `Interruption`）之外，于 `Submenus` 之后声明一个原生 Widget：`<Widget WidgetName="header_SubMenuButton" Name="PCM26_SubEntry">`，位置 `(452, 72)`（原版 5 个子导航按钮：生涯主页 / 设施 / 赞助商 / 财务 / 国家队，其右侧）、尺寸 `100×30`。
2. **绑定（`PageHeader_BuildGameHeader`，`0x3F2D72`）**：在 `Submenus` 容器取到之后 `ComponentFind(root, 'PCM26_SubEntry')` → 若为空（非生涯页头部，如多人模板）直接走链尾重放；否则 `ReplaceLocalizationTag(btn, 'ButtonText_Tag', 'PCM26 实验')` → `Gui_Post(btn, 'ButtonFitToText')` → `SetButtonBehavior(SystemBar, btn, 81)`。
2. **绑定（`PageHeader_BuildGameHeader`，`0x3F2D72`）**：在 `Submenus` 容器取到之后 `ComponentFind(root, 'PCM26_SubEntry')` → 若为空（非生涯页头部，如多人模板）直接走链尾重放；否则 `ReplaceLocalizationTag(btn, 'ButtonText_Tag', 'PCM26 实验')` → `Gui_Post(btn, 'ButtonFitToText')` → `SetButtonBehavior(SystemBar, btn, 81)`。
3. **路由**：点击经按钮行为向宿主 `SystemBar`（interface 781）投递 `ClickId 81` → `MainMenuButtons_OnClickId` 入口钩子（已有钩子同时识别 id 5）→ `Gui_Post(GLOBAL[12357], 'DisplayDialBox', GetCurrentPage(), 0x7FFE)` 打开 PCM26 原生独立页。
3. **路由**：点击经按钮行为向宿主 `SystemBar`（interface 781）投递 `ClickId 81` → `MainMenuButtons_OnClickId` 入口钩子（已有钩子同时识别 id 5）→ `Gui_Post(GLOBAL[12357], 'DisplayDialBox', GetCurrentPage(), 0x7FFE)` 打开 PCM26 原生独立页。
4. **共享性**：`header-career-procyclist` 是生涯页各子页（生涯主页 / 设施 / 赞助商 / 财务 / 国家队）共用的头部模板，因此「PCM26 实验」在这几页的子导航栏里都在，点击行为一致。
4. **共享性**：`header-career-procyclist` 是生涯页各子页（生涯主页 / 设施 / 赞助商 / 财务 / 国家队）共用的头部模板，因此「PCM26 实验」在这几页的子导航栏里都在，点击行为一致。


### D. 多人头部入口（v0.8.0）
### D. 多人头部入口（v0.8.0）


1. **覆写 `header-multiplayer.xml`**：原模板（`SystemBar` / `NavBar` / `Submenus`）保留，于 `Submenus` 之后声明同款 `<Widget WidgetName="header_SubMenuButton" Name="PCM26_SubEntry">`（`452,72`、`100×30`）。
1. **覆写 `header-multiplayer.xml`**：原模板（`SystemBar` / `NavBar` / `Submenus`）保留，于 `Submenus` 之后声明同款 `<Widget WidgetName="header_SubMenuButton" Name="PCM26_SubEntry">`（`452,72`、`100×30`）。
2. 与生涯页共用同一个 `PageHeader_BuildGameHeader` 钩子：`ComponentFind(root, 'PCM26_SubEntry')` 非空 → 写文案「PCM26 实验」→ `ButtonFitToText` → `SetButtonBehavior(SystemBar, btn, 81)`，点击经同一路由打开 PCM26 工具台。
2. 与生涯页共用同一个 `PageHeader_BuildGameHeader` 钩子：`ComponentFind(root, 'PCM26_SubEntry')` 非空 → 写文案「PCM26 实验」→ `ButtonFitToText` → `SetButtonBehavior(SystemBar, btn, 81)`，点击经同一路由打开 PCM26 工具台。
3. 实机：多人游戏页（「我的锦标赛 / 可参加的锦标赛」）子导航栏左侧出现「PCM26 实验」按钮（`h2_multi.png`）。按用户要求，多人/锦标赛页的按钮点击与跳转未继续回归（详见「实机验证」的说明）。
3. 实机：多人游戏页（「我的锦标赛 / 可参加的锦标赛」）子导航栏左侧出现「PCM26 实验」按钮（`h2_multi.png`）。按用户要求，多人/锦标赛页的按钮点击与跳转未继续回归（详见「实机验证」的说明）。
4. `header-default` 由 `PageHeader_ModDefault` 构建且同样内嵌 `header_System`，系统栏第 6 个按钮 `PCM26_Entry` 随既有 `NewSystemHeader` 钩子自动生效，本版未单独改其 XML。
4. `header-default` 由 `PageHeader_ModDefault` 构建且同样内嵌 `header_System`，系统栏第 6 个按钮 `PCM26_Entry` 随既有 `NewSystemHeader` 钩子自动生效，本版未单独改其 XML。


### E. 续约谈判桌与落盘签约（v0.9.0 → v0.9.1）
### E. 续约谈判桌与落盘签约（v0.9.0 → v0.9.1）


1. **入口**：覆写 `sp_career_world_riders_contract.xml`，在 `DiscussContract_Group` 内 `ProposeButton` 左侧新增原生 `_Button0` 控件 `PCM26_NegoButton`（120×30，文案「PCM26 还价」）。`New_TabRiders_ContractPanel` 里 `ComponentFind(root,'PCM26_NegoButton')` 后 `SetButtonBehavior(root, btn, 82)`；按钮只在合同谈判态（`DiscussContract_Group` 可见）出现。
1. **入口**：覆写 `sp_career_world_riders_contract.xml`，在 `DiscussContract_Group` 内 `ProposeButton` 左侧新增原生 `_Button0` 控件 `PCM26_NegoButton`（120×30，文案「PCM26 还价」）。`New_TabRiders_ContractPanel` 里 `ComponentFind(root,'PCM26_NegoButton')` 后 `SetButtonBehavior(root, btn, 82)`；按钮只在合同谈判态（`DiscussContract_Group` 可见）出现。
2. **点击**：`TabRiders_ContractPanel_OnClickId` 入口钩子识别 click id 82 → 读面板 `data[0]`（车手 ID）写入私有 env，初始化谈判态（`ask=EXT 990 GameManager_GetCyclistWageDemand(rider)`、`tries=EXT 802 GetCyclistContractPatienceCount(rider)`、`floor=ask-4×step`、`wage=ask`、`years=2`、`role=4`）后 `Gui_Post(GLOBAL[12357], 'DisplayDialBox', GetCurrentPage(), 0x7FFE)` 复用既有独立页 dialbox，页面模式置 2。
2. **点击**：`TabRiders_ContractPanel_OnClickId` 入口钩子识别 click id 82 → 读面板 `data[0]`（车手 ID）写入私有 env，初始化谈判态（`ask=EXT 990 GameManager_GetCyclistWageDemand(rider)`、`tries=EXT 802 GetCyclistContractPatienceCount(rider)`、`floor=ask-4×step`、`wage=ask`、`years=2`、`role=4`）后 `Gui_Post(GLOBAL[12357], 'DisplayDialBox', GetCurrentPage(), 0x7FFE)` 复用既有独立页 dialbox，页面模式置 2。
3. **谈判桌页面**：仍复用 `PCM26NativePage.xml`（标题换成「PCM26 续约谈判」，`fill_captions` 的 mode 2 分支渲染 6 个 Caption）：
3. **谈判桌页面**：仍复用 `PCM26NativePage.xml`（标题换成「PCM26 续约谈判」，`fill_captions` 的 mode 2 分支渲染 6 个 Caption）：
   - `车手：<姓名> · <年龄> 岁（ID <rider>）`
   - `车手：<姓名> · <年龄> 岁（ID <rider>）`
   - `对方要价：<ask> · 诚意还剩：<tries> 回合`
   - `对方要价：<ask> · 诚意还剩：<tries> 回合`
   - `我方报价：<wage> €/月 · 年限 <years> 年 · 角色 <原生角色名> · 综合加成 <bonus>`
   - `我方报价：<wage> €/月 · 年限 <years> 年 · 角色 <原生角色名> · 综合加成 <bonus>`
   - `对方回应：<等待你的报价 / 对方不接受，已还价 / 对方接受了这个报价 / 谈判破裂：对方失去耐心>`
   - `对方回应：<等待你的报价 / 对方不接受，已还价 / 对方接受了这个报价 / 谈判破裂：对方失去耐心>`
   - 底部提示 + 说明（还价与诚意仅本次对话有效、不改存档；谈妥后回原版面板按同条件【报价】提交签约）；
   - 底部提示 + 说明（还价与诚意仅本次对话有效、不改存档；谈妥后回原版面板按同条件【报价】提交签约）；
   - 6 个按钮改作：`提交报价`(77) / `工资 -`(78) / `工资 +`(79) / `年限 -1`(80) / `年限 +1`(81) / `换角色`(82)；原版「取消」关闭并自动退出 mode 2（下次从系统栏/子导航/车手面板打开仍是工具台）。
   - 6 个按钮改作：`提交报价`(77) / `工资 -`(78) / `工资 +`(79) / `年限 -1`(80) / `年限 +1`(81) / `换角色`(82)；原版「取消」关闭并自动退出 mode 2（下次从系统栏/子导航/车手面板打开仍是工具台）。
4. **规则（纯脚本层，整数 add/sub，无乘除）**：
4. **规则（纯脚本层，整数 add/sub，无乘除）**：
   - 步长 `step` 按要价分档：≥200000→5000，≥60000→2000，≥20000→1000，≥5000→500，其余 100；`floor = max(ask − 4·step, 0)`。
   - 步长 `step` 按要价分档：≥200000→5000，≥60000→2000，≥20000→1000，≥5000→500，其余 100；`floor = max(ask − 4·step, 0)`。
   - 综合加成：角色 ≤3（主将档）`+step`、≥5（副将档）`−step`；年限 ≤2 `+step`、≥4 `−step`；每次打开/调参/重绘都会重算并显示。
   - 综合加成：角色 ≤3（主将档）`+step`、≥5（副将档）`−step`；年限 ≤2 `+step`、≥4 `−step`；每次打开/调参/重绘都会重算并显示。
   - 提交：`wage + bonus ≥ ask` → 成交（`state=1, msg=2`）；否则扣 1 回合诚意（`tries−=1`）；归零 → 谈崩（`state=2, msg=3`）；尚有诚意时对方让一步 `ask = max(ask − step, floor)` 并回「已还价」，若此时 `wage+bonus ≥ ask` 直接成交。
   - 提交：`wage + bonus ≥ ask` → 成交（`state=1, msg=2`）；否则扣 1 回合诚意（`tries−=1`）；归零 → 谈崩（`state=2, msg=3`）；尚有诚意时对方让一步 `ask = max(ask − step, floor)` 并回「已还价」，若此时 `wage+bonus ≥ ask` 直接成交。
   - 成交后再调工资/年限/角色 → 成交自动作废（`state=0, msg=0`）需重新提交；`工资-` 不低于 `floor`、`工资+` 不高于 `ask`、年限夹在 1..5、角色 0..6 循环。
   - 成交后再调工资/年限/角色 → 成交自动作废（`state=0, msg=0`）需重新提交；`工资-` 不低于 `floor`、`工资+` 不高于 `ask`、年限夹在 1..5、角色 0..6 循环。
5. **原生取数**：`EXT 990 GameManager_GetCyclistWageDemand(rider)`（原生薪资诉求，实测 16500）、`EXT 802 GameManager_GetCyclistContractPatienceCount(rider)`（实测 3）、`ICALL 0x3A6CF4 GetContractRoleName(role)`（角色本地化名，实测角色 4=重要车手、5=强力副将）。**未调用** `EXT 801 GetCyclistContractWishes`：实机在页面构建期调用它触发 `Crash CyaScript ... OptionMenu.cnc(23): NewDialbox_OptionMenu`，本轮弃用（步长/底线模型改为自算）。
5. **原生取数**：`EXT 990 GameManager_GetCyclistWageDemand(rider)`（原生薪资诉求，实测 16500）、`EXT 802 GameManager_GetCyclistContractPatienceCount(rider)`（实测 3）、`ICALL 0x3A6CF4 GetContractRoleName(role)`（角色本地化名，实测角色 4=重要车手、5=强力副将）。**未调用** `EXT 801 GetCyclistContractWishes`：实机在页面构建期调用它触发 `Crash CyaScript ... OptionMenu.cnc(23): NewDialbox_OptionMenu`，本轮弃用（步长/底线模型改为自算）。
6. **UI 美化**：`PCM26NativePage.xml` 标题下新增 `PCM26_TopSep_Image` 分隔线（`separator-1px-header`，20,64，1160×1）；`PCM26_Wallet_Caption` 改为 `bold_14` + `LightYellow Dark`（用于「对方回应」主行强调）；标题避开缺字形用字（「桌」在 light_22 下显示为占位）。
6. **UI 美化**：`PCM26NativePage.xml` 标题下新增 `PCM26_TopSep_Image` 分隔线（`separator-1px-header`，20,64，1160×1）；`PCM26_Wallet_Caption` 改为 `bold_14` + `LightYellow Dark`（用于「对方回应」主行强调）；标题避开缺字形用字（「桌」在 light_22 下显示为占位）。
7. **边界**：v0.9.0 为纯只读取数 + 私有 env 状态机，不写 DB；v0.9.1 增加显式「签约落盘」动作（见下）。
7. **边界**：v0.9.0 为纯只读取数 + 私有 env 状态机，不写 DB；v0.9.1 增加显式「签约落盘」动作（见下）。
8. **落盘签约（v0.9.1）**：进谈判桌只读 DB；成交（`state=1`）后主按钮文案变「**签约落盘**」，再点一次（id 77，同按钮二次语义）执行：
8. **落盘签约（v0.9.1）**：进谈判桌只读 DB；成交（`state=1`）后主按钮文案变「**签约落盘**」，再点一次（id 77，同按钮二次语义）执行：
   - `offerId = Join_iFind(Join(GLOBAL[10974], 0xA01), 1, rider)`（未命中返回 **-1**、无 Join 返回 0，需按 `>=1` 判命中；旧版误按 `!=0` 会把 -1 当命中而跳过建行）；无既有行则 `AcquireOfferId(rider)`（ICALL `0x3A5BEC`）在 `0xAFF` 建行并初始化 0xA01 车手 / 0xA02 车队 / 0xA03=6 / 0xA0C=0 / 0xA0D=42 / 同步。
   - `offerId = Join_iFind(Join(GLOBAL[10974], 0xA01), 1, rider)`（未命中返回 **-1**、无 Join 返回 0，需按 `>=1` 判命中；旧版误按 `!=0` 会把 -1 当命中而跳过建行）；无既有行则 `AcquireOfferId(rider)`（ICALL `0x3A5BEC`）在 `0xAFF` 建行并初始化 0xA01 车手 / 0xA02 车队 / 0xA03=6 / 0xA0C=0 / 0xA0D=42 / 同步。
   - `Join_iSet(Join(DB,col), 1, offerId, value)` 写 4 列，列位与原生 `OnPropose` 逐一对齐：`0xA04` 工资（Env `pcm26_nego_wage`）、`0xA05` 年限、`0xA0D` 角色、`0xA08` 日期（`EXT 1234 DateYMD_GetCurrentDate`）。
   - `Join_iSet(Join(DB,col), 1, offerId, value)` 写 4 列，列位与原生 `OnPropose` 逐一对齐：`0xA04` 工资（Env `pcm26_nego_wage`）、`0xA05` 年限、`0xA0D` 角色、`0xA08` 日期（`EXT 1234 DateYMD_GetCurrentDate`）。
   - `Contract_SetOfferStatus(offerId, 5)`（对方接受）→ `Contract_SetOfferStatus(offerId, 4)`：原生内部调 `GameManager_SignContract(offerId)`（EXT 908）与 `GameManager_TransferValidation(rider, team)`（EXT 1166）；最后 `EXT 177 Database_SendSynchronization(GLOBAL[10974])`。
   - `Contract_SetOfferStatus(offerId, 5)`（对方接受）→ `Contract_SetOfferStatus(offerId, 4)`：原生内部调 `GameManager_SignContract(offerId)`（EXT 908）与 `GameManager_TransferValidation(rider, team)`（EXT 1166）；最后 `EXT 177 Database_SendSynchronization(GLOBAL[10974])`。
   - 成功置 `state=3 / msg=4`（「已签约落盘：合同已写入存档。」），主按钮变「已签约」、5 个调参按钮锁定只重绘；建行失败置 `msg=5`。
   - 成功置 `state=3 / msg=4`（「已签约落盘：合同已写入存档。」），主按钮变「已签约」、5 个调参按钮锁定只重绘；建行失败置 `msg=5`。
   - **VM 语义注意**：`0x0B frame(n)` 压的是槽位引用（可做 elem 基址），`0x02 val(n)` 才是槽内数值；把 `frame(n)` 直接传给 EXT/ICALL 做整数键会产生类型不符并退化成 0（日志 `Invalid Key value : 0`），本模块 v0.9.1 全部改用 `val(n)`。
   - **VM 语义注意**：`0x0B frame(n)` 压的是槽位引用（可做 elem 基址），`0x02 val(n)` 才是槽内数值；把 `frame(n)` 直接传给 EXT/ICALL 做整数键会产生类型不符并退化成 0（日志 `Invalid Key value : 0`），本模块 v0.9.1 全部改用 `val(n)`。
9. **防重复签约（v0.9.2 / P0）**：再次点击「PCM26 还价」（click id 82）时，`contract_nego_click` 入口先以 `emit_data_rider`（`data[0]`）查 `Join_iFind(Join(GLOBAL[10974],0xA01),1,rider)` 得 `offerId`（复用帧 `slot[0]`，头参数 `header_arg=3` 仅 `slot 0..2` 可用）；仅当 `offerId>=1` 时再 `Join_iGet(Join(DB,0xA03),1,offerId)` 判状态，若为 `4`（已签约）则把 `PCM26_NegoButton` 文案改为「该车手已签约」并跳 `0x3A38BB` 返回，不初始化谈判态、不弹 0x7FFE 独立页，杜绝二次 `SignContract`；未命中/非 4 则先还原按钮文案「PCM26 还价」再走原开桌逻辑。
9. **防重复签约（v0.9.2 / P0）**：再次点击「PCM26 还价」（click id 82）时，`contract_nego_click` 入口先以 `emit_data_rider`（`data[0]`）查 `Join_iFind(Join(GLOBAL[10974],0xA01),1,rider)` 得 `offerId`（复用帧 `slot[0]`，头参数 `header_arg=3` 仅 `slot 0..2` 可用）；仅当 `offerId>=1` 时再 `Join_iGet(Join(DB,0xA03),1,offerId)` 判状态，若为 `4`（已签约）则把 `PCM26_NegoButton` 文案改为「该车手已签约」并跳 `0x3A38BB` 返回，不初始化谈判态、不弹 0x7FFE 独立页，杜绝二次 `SignContract`；未命中/非 4 则先还原按钮文案「PCM26 还价」再走原开桌逻辑。
10. **自有持久化 + 日推进事件钩子（v0.10.0）**：
10. **自有持久化 + 日推进事件钩子（v0.10.0）**：
    - **存储**：借用 `GAM_procyclist_data` 键值表——表 `0xCBFF`（CHK 列全局 1658）、字符串键列 `0xCB01`（全局 1660）、整数值列 `0xCB02`（全局 1661）；原生与 `challenge-mod` / `supermod.services` 已把该表当持久键值存储用，存档自带该表数据。自有字段统一 `PCM26_` 前缀，当前字段登记：`PCM26_dayturn_count`（int，本存档日推进累计次数）。键值约定 `Join_szSet(Join(DB,0xCB01), 1, row, 键名字符串)`、`Join_iSet(Join(DB,0xCB02), 1, row, 值)`，写后 `EXT 177 Database_SendSynchronization(GLOBAL[10974])`。
    - **存储**：借用 `GAM_procyclist_data` 键值表——表 `0xCBFF`（CHK 列全局 1658）、字符串键列 `0xCB01`（全局 1660）、整数值列 `0xCB02`（全局 1661）；原生与 `challenge-mod` / `supermod.services` 已把该表当持久键值存储用，存档自带该表数据。自有字段统一 `PCM26_` 前缀，当前字段登记：`PCM26_dayturn_count`（int，本存档日推进累计次数）。键值约定 `Join_szSet(Join(DB,0xCB01), 1, row, 键名字符串)`、`Join_iSet(Join(DB,0xCB02), 1, row, 值)`，写后 `EXT 177 Database_SendSynchronization(GLOBAL[10974])`。
    - **读** `emit_persist_read`：`Join_szFind(Join(DB,0xCB01),1,key)` 得行号（未命中归 0）→ 有行则 `Join_iGet(Join(DB,0xCB02),1,row)`，无行返回 0。临时值只走私有 env（`pcm26_persist_row`/`pcm26_persist_val`），不占帧 slot。
    - **读** `emit_persist_read`：`Join_szFind(Join(DB,0xCB01),1,key)` 得行号（未命中归 0）→ 有行则 `Join_iGet(Join(DB,0xCB02),1,row)`，无行返回 0。临时值只走私有 env（`pcm26_persist_row`/`pcm26_persist_val`），不占帧 slot。
    - **写** `emit_persist_write`：无行则 `DB_AddRow(DB,0xCBFF,1)` 建行 → `Join_szSet` 写键名（**新行不跳过值写入**）→ `Join_iSet` 写值 → `EXT 177` 同步。
    - **写** `emit_persist_write`：无行则 `DB_AddRow(DB,0xCBFF,1)` 建行 → `Join_szSet` 写键名（**新行不跳过值写入**）→ `Join_iSet` 写值 → `EXT 177` 同步。
    - **日推进钩子** `day_turn_persist`（第 14 个钩子，`wrap` 0x21AF24 13B 窗口）：位于 `System_CM5_OnDayTurn` 的 `EXT 915 GameManager_DayTurn` 之后、原生 `SaveDatabase()` 之前，DB 非空守卫 → 读计数器 → +1 → 写回 → 同步；随后原生 `SaveDatabase` 立即把新值随存档落盘。
    - **日推进钩子** `day_turn_persist`（第 14 个钩子，`wrap` 0x21AF24 13B 窗口）：位于 `System_CM5_OnDayTurn` 的 `EXT 915 GameManager_DayTurn` 之后、原生 `SaveDatabase()` 之前，DB 非空守卫 → 读计数器 → +1 → 写回 → 同步；随后原生 `SaveDatabase` 立即把新值随存档落盘。
    - **界面**：工具台与谈判桌各有一行 `PCM26 持久化:日推进 N`（`fill_root_caption` 动态渲染，非生涯/无 DB 显示占位）；工具台另有原生按钮「计数 +1」（click id 83 → `PCM26_PersistButton`，读 → +1 → 写 → 重绘），用于可重复的自检。
    - **界面**：工具台与谈判桌各有一行 `PCM26 持久化:日推进 N`（`fill_root_caption` 动态渲染，非生涯/无 DB 显示占位）；工具台另有原生按钮「计数 +1」（click id 83 → `PCM26_PersistButton`，读 → +1 → 写 → 重绘），用于可重复的自检。
    - **实机踩坑**：① `EXT 519 SetEnvironmentVariable` 栈序为 `[key, value]`，先压 row 再压 `itoa` 结果会把 itoa 作用在键名上触发 `wrong type` 崩溃；② `Join_szSet` 参数是 `(handle, 1, row, 字符串)`，写成 `(handle, 1, 字符串, row)` 会查不到；③ 新建行分支写完键名后不能跳过 `0xCB02` 值写入（否则读回恒 0）；④ 这些助手在 `page_click` 里会展开多次，标签一律 `a.ulabel()`。
    - **实机踩坑**：① `EXT 519 SetEnvironmentVariable` 栈序为 `[key, value]`，先压 row 再压 `itoa` 结果会把 itoa 作用在键名上触发 `wrong type` 崩溃；② `Join_szSet` 参数是 `(handle, 1, row, 字符串)`，写成 `(handle, 1, 字符串, row)` 会查不到；③ 新建行分支写完键名后不能跳过 `0xCB02` 值写入（否则读回恒 0）；④ 这些助手在 `page_click` 里会展开多次，标签一律 `a.ulabel()`。
11. **谈判信誉与冷却（v0.11.0 / 机制①）**：
11. **谈判信誉与冷却（v0.11.0 / 机制①）**：
    - **数据**：`PCM26_nego_rep`（球队级 int，缺行=0，钳制 `NEGO_REP_MIN..NEGO_REP_MAX = -3..+3`）；`PCM26_nego_cd_<riderId>`（每车手冷却到期日，`DateYMD` 整数，键名 = 前缀槽 + `itoa(riderId)` 运行期拼接）。
    - **数据**：`PCM26_nego_rep`（球队级 int，缺行=0，钳制 `NEGO_REP_MIN..NEGO_REP_MAX = -3..+3`）；`PCM26_nego_cd_<riderId>`（每车手冷却到期日，`DateYMD` 整数，键名 = 前缀槽 + `itoa(riderId)` 运行期拼接）。
    - **写入**：① 谈判桌谈崩（`sub_collapse`）→ `emit_rep_step(-1)` + `PCM26_nego_cd_<rider> = DateYMD_AddDay(DateYMD_GetCurrentDate(), 21)`；② 签约落盘成功（`emit_sign_contract` 成功分支）→ `emit_rep_step(+1)`。两处都走 `emit_persist_write`（新行 AddRow + 键名 + 值 + `EXT 177`）。
    - **写入**：① 谈判桌谈崩（`sub_collapse`）→ `emit_rep_step(-1)` + `PCM26_nego_cd_<rider> = DateYMD_AddDay(DateYMD_GetCurrentDate(), 21)`；② 签约落盘成功（`emit_sign_contract` 成功分支）→ `emit_rep_step(+1)`。两处都走 `emit_persist_write`（新行 AddRow + 键名 + 值 + `EXT 177`）。
    - **读/拦截**：`contract_nego_click` 的 `open_nego` 入口（P0 已签约检查之后）读 `PCM26_nego_cd_<rider>` 与 `DateYMD_GetCurrentDate()` 比较：`today < expiry` → 按钮改静态文案「**谈判冷却中**」并返回，不初始化谈判态、不弹桌；到期自动放行（残留的「谈判冷却中」在下次开桌分支被还原为「PCM26 还价」）。
    - **读/拦截**：`contract_nego_click` 的 `open_nego` 入口（P0 已签约检查之后）读 `PCM26_nego_cd_<rider>` 与 `DateYMD_GetCurrentDate()` 比较：`today < expiry` → 按钮改静态文案「**谈判冷却中**」并返回，不初始化谈判态、不弹桌；到期自动放行（残留的「谈判冷却中」在下次开桌分支被还原为「PCM26 还价」）。
    - **信誉效果**：开桌初始化 `tries`（`EXT 802` 耐心）后 `emit_rep_adjust_tries`：`tries = clamp(tries + clamp(rep, -2, +2), 1, 5)`（正信誉多给回合，负信誉少给回合）；第 3 回合为基线。
    - **信誉效果**：开桌初始化 `tries`（`EXT 802` 耐心）后 `emit_rep_adjust_tries`：`tries = clamp(tries + clamp(rep, -2, +2), 1, 5)`（正信誉多给回合，负信誉少给回合）；第 3 回合为基线。
    - **显示**：`text_persist_count` 追加「 · 谈判信誉 N」（读 `PCM26_nego_rep`）；日期格式 `YYYYMMDD`（例如 2030-09-05 存档 → 20300905，`AddDay(+21)` → 20300926）。
    - **显示**：`text_persist_count` 追加「 · 谈判信誉 N」（读 `PCM26_nego_rep`）；日期格式 `YYYYMMDD`（例如 2030-09-05 存档 → 20300905，`AddDay(+21)` → 20300926）。
    - **实机踩坑（直接证据）**：把运行时拼接的动态字符串传给按钮的 `ReplaceLocalizationTag` 显示为「???…」（按钮 `_Button0` 的文案动态串不渲染；此前按钮文案一直用静态槽）；改为静态字符串槽「谈判冷却中」。「日期解码 `1242/1243/1244` 展示到期日」方案随此弃用（调用保留在 EXT 参考表，代码不再使用）。
    - **实机踩坑（直接证据）**：把运行时拼接的动态字符串传给按钮的 `ReplaceLocalizationTag` 显示为「???…」（按钮 `_Button0` 的文案动态串不渲染；此前按钮文案一直用静态槽）；改为静态字符串槽「谈判冷却中」。「日期解码 `1242/1243/1244` 展示到期日」方案随此弃用（调用保留在 EXT 参考表，代码不再使用）。
    - **未做**：信誉上限/下限的实际触发与衰减未在实机跑到边界；冷却到期自动放行未实机跨 21 天验证（逻辑为单次整数比较，由单测覆盖代码路径）；谈判冷却只拦「PCM26 还价」入口，原版合同面板的「报价」按钮不受影响。
    - **未做**：信誉上限/下限的实际触发与衰减未在实机跑到边界；冷却到期自动放行未实机跨 21 天验证（逻辑为单次整数比较，由单测覆盖代码路径）；谈判冷却只拦「PCM26 还价」入口，原版合同面板的「报价」按钮不受影响。
12. **车手标签第 8 行「谈判状态」（v0.12.0）**：
12. **车手标签第 8 行「谈判状态」（v0.12.0）**：
    - `PCM26RiderTab.xml` 增 `PCM26_RiderLine8_Caption`（Y=308，`LightYellow Dark`），4 个按钮由 Y=322 下移到 Y=344；`RIDER_CAPTIONS`/`RIDER_TEXTS` 各加对应项（`PCM26_RiderLine8_Caption` 默认文案、`nego_prefix/ready/cool/rep_sep/none/date_dash/line8_info`）。
    - `PCM26RiderTab.xml` 增 `PCM26_RiderLine8_Caption`（Y=308，`LightYellow Dark`），4 个按钮由 Y=322 下移到 Y=344；`RIDER_CAPTIONS`/`RIDER_TEXTS` 各加对应项（`PCM26_RiderLine8_Caption` 默认文案、`nego_prefix/ready/cool/rep_sep/none/date_dash/line8_info`）。
    - `render_rider` 调 `text_rider_l8`：DB 为空（`GLOB[10974]==0`）→「—」；否则读 `PCM26_nego_cd_ + itoa(data[0])` → 到期日存 env → `today < expiry` 则拼「冷却中 · 至 <年>-<月>-<日>」（`DateYMD_GetYear/Month/Day` 1242/1243/1244），否则「可谈判」；末尾追加「 · 信誉 N」（读 `PCM26_nego_rep`）。`render_info`（说明页模式）填 `line8_info` 静态说明。
    - `render_rider` 调 `text_rider_l8`：DB 为空（`GLOB[10974]==0`）→「—」；否则读 `PCM26_nego_cd_ + itoa(data[0])` → 到期日存 env → `today < expiry` 则拼「冷却中 · 至 <年>-<月>-<日>」（`DateYMD_GetYear/Month/Day` 1242/1243/1244），否则「可谈判」；末尾追加「 · 信誉 N」（读 `PCM26_nego_rep`）。`render_info`（说明页模式）填 `line8_info` 静态说明。
    - Caption 的动态拼接串渲染正常（v0.11.0 已知按钮动态串会显示「???…」）；本行是每车手视角，冷却日期在这里可见。
    - Caption 的动态拼接串渲染正常（v0.11.0 已知按钮动态串会显示「???…」）；本行是每车手视角，冷却日期在这里可见。
13. **车手标签第 9 行「关键属性 + 潜力」（v0.13.0）**：`PCM26RiderTab.xml` 增 `PCM26_RiderLine9_Caption`（Y=340），按钮下移到 Y=376；`text_rider_l9` 用 `Join_iGet(Join(DB,col),1,data[0])` 读五维、`Join_fGet(Join(DB,0xBA1),1,data[0])` 读潜力浮点后 `ftoi`；无 DB 显示「—」。列号证据：`docs/NATIVE_RIDER_EDIT.md`（五维）、M19 篇（`gene_i_birthdate 0xB07`）；`0xBA1` 为浮点列（`Join_fGet` argc=3）。**实机**：Bévort `平路 85 · 山地 73 · 计时 85 · 冲刺 83 · 丘陵 80 · 潜力 4`、Borgo `85/77/82/82/84/4`（4.5 截断），与离线存档逐值一致。
14. **谈判账本 + 原生报价行同步（v0.14.0）**：① 账本——`PCM26_nego_deals`（成交累计）、`PCM26_nego_busts`（谈崩累计）、`PCM26_rel_<riderId>`（每车手关系 −3..+3，成交 +1 / 谈崩 −1），开桌诚意修正为 `clamp(tries + clamp(rep + rel, −2, +2), 1, 5)`；② 原生同步——每次「提交报价」先 `Join_iFind(0xA01,rider)` 找 `0xAFF` 报价行，没有则 `AcquireOfferId(rider)` 建行；随即 `0xA0C iPatienceTries` 读旧值 +1 写回（与原生 `OnPropose` 同语义），对方接受写 `0xA03=5`、谈崩写 `0xA03=8`（原生破裂状态），每次写后 `EXT 177` 同步；签约落盘仍走 `SetOfferStatus(5)→(4)` 原生 `SignContract`。**实机**：谈崩后原版提议面板显示「下赛季之前，我不想再与你讨论签约事宜。」（v0.14.0 之前从不写 `0xA03`，原版面板不刷新——已知限制由此打通）；持久化行显示 `日推进 0 · 谈判信誉 -1 · 成交 0 · 谈崩 1`，车手第 8 行 `冷却中 · 至 2030-9-26 · 信誉 -1 · 关系 -1`；换 Borgo 开桌「诚意还剩 2 回合」，成交签约后 `信誉 0 · 成交 1 · 谈崩 1`、其第 8 行 `可谈判 · 信誉 0 · 关系 1`；退出重载后读数保留。
13. **车手标签第 9 行「关键属性 + 潜力」（v0.13.0）**：`PCM26RiderTab.xml` 增 `PCM26_RiderLine9_Caption`（Y=340），按钮下移到 Y=376；`text_rider_l9` 用 `Join_iGet(Join(DB,col),1,data[0])` 读五维、`Join_fGet(Join(DB,0xBA1),1,data[0])` 读潜力浮点后 `ftoi`；无 DB 显示「—」。列号证据：`docs/NATIVE_RIDER_EDIT.md`（五维）、M19 篇（`gene_i_birthdate 0xB07`）；`0xBA1` 为浮点列（`Join_fGet` argc=3）。**实机**：Bévort `平路 85 · 山地 73 · 计时 85 · 冲刺 83 · 丘陵 80 · 潜力 4`、Borgo `85/77/82/82/84/4`（4.5 截断），与离线存档逐值一致。


## 实现原理（全部走原生链）
## 实现原理（全部走原生链）


- **14 个 VM 钩子，全部 `wrap`（链尾蹦床重放原字节），合计追加 30311 字节**：
- **14 个 VM 钩子，全部 `wrap`（链尾蹦床重放原字节），合计追加 37953 字节**：


| 位点 | 原字节 | 作用 |
| 位点 | 原字节 | 作用 |
| --- | --- | --- |
| --- | --- | --- |
| `0x3EA1CE` | 41B | `NewSystemHeader`：`array[5] = ComponentFind(root, 'PCM26_Entry')` |
| `0x3EA1CE` | 41B | `NewSystemHeader`：`array[5] = ComponentFind(root, 'PCM26_Entry')` |
| `0x3EA335` | 34B | `NewSystemHeader`：`SetButtonBehavior(root, array[5], /*click id*/ 5)` |
| `0x3EA335` | 34B | `NewSystemHeader`：`SetButtonBehavior(root, array[5], /*click id*/ 5)` |
| `0x3EA9AE` | 24B | `MainMenuButtons_OnClickId`：click id 5 或 81 → `DisplayDialBox(GetCurrentPage(), 0x7FFE)`，随后直接返回函数尾 |
| `0x3EA9AE` | 24B | `MainMenuButtons_OnClickId`：click id 5 或 81 → `DisplayDialBox(GetCurrentPage(), 0x7FFE)`，随后直接返回函数尾 |
| `0x434AB8` | 33B | `NewDialbox`：`LOCAL[0] == 0x7FFE` → 置 env 路由标记并调用原版 `NewDialbox_OptionMenu(0)` |
| `0x434AB8` | 33B | `NewDialbox`：`LOCAL[0] == 0x7FFE` → 置 env 路由标记并调用原版 `NewDialbox_OptionMenu(0)` |
| `0x224183` | 5B | `NewDialbox_OptionMenu`：有路由标记时把模板名由 `ho_option` 换成 `PCM26NativePage` |
| `0x224183` | 5B | `NewDialbox_OptionMenu`：有路由标记时把模板名由 `ho_option` 换成 `PCM26NativePage` |
| `0x2242A9` | 28B | 标题本地化段：有路由标记时改标题、隐藏 `Window_Group`、渲染「工具台」页（动态赛季/车队/日期/余额）、清标记；另写 6 个按钮文案并 `SetButtonBehavior(root, ..., 77..82)` + `pcm26_page_mode=0` |
| `0x2242A9` | 28B | 标题本地化段：有路由标记时改标题、隐藏 `Window_Group`、渲染「工具台」页（动态赛季/车队/日期/余额）、清标记；另写 6 个按钮文案并 `SetButtonBehavior(root, ..., 77..82)` + `pcm26_page_mode=0` |
| `0x3B38EC` | 25B | `GeneratePageRiders`：第 8 个 `AddLocaTab` 之后 → 构建面板、填 9 Caption、写 4 个按钮文案并绑定 id 77–80、env 归零、`MultiRes_AddStrTab` 追加第 9 个标签 |
| `0x3B38EC` | 25B | `GeneratePageRiders`：第 8 个 `AddLocaTab` 之后 → 构建面板、填 9 Caption、写 4 个按钮文案并绑定 id 77–80、env 归零、`MultiRes_AddStrTab` 追加第 9 个标签 |
| `0x3B5F0F` | 60B | `TabRiders_OnSelectTab` 入口：`index == 8` → 复刻 `GetThis→slot[1]`、`GetData→slot[2]`、`data[10]=8` → 按 env 模式重绘 7 行 + 按钮（当前赛季/年初年龄/身高体重/下赛季车队等）→ 跳 `0x3B6069`；原版 0–7 走蹦床 |
| `0x3B5F0F` | 60B | `TabRiders_OnSelectTab` 入口：`index == 8` → 复刻 `GetThis→slot[1]`、`GetData→slot[2]`、`data[10]=8` → 按 env 模式重绘 7 行 + 按钮（当前赛季/年初年龄/身高体重/下赛季车队等）→ 跳 `0x3B6069`；原版 0–7 走蹦床 |
| `0x3B1DB4` | 60B | `TabRiders_OnClickId` 入口：id 77 切换模式并 `SelectTab(8)`；78/79 投 `SelectTab(7/0)`；80 投 `DisplayDialBox(GetCurrentPage(), 0x7FFE)` → 跳 `0x3B1F77`；原版 id 0/1/24 走蹦床 |
| `0x3B1DB4` | 60B | `TabRiders_OnClickId` 入口：id 77 切换模式并 `SelectTab(8)`；78/79 投 `SelectTab(7/0)`；80 投 `DisplayDialBox(GetCurrentPage(), 0x7FFE)` → 跳 `0x3B1F77`；原版 id 0/1/24 走蹦床 |
| `0x225CE3` | 54B | `OptionMenu_OnClickId` 入口：id 77 翻转 `pcm26_page_mode`、重绘工具台/实现细节；id 78–82 → `DisplaySubPage(GLOBAL[12248/12263/12264/12268/12273])` 跳原版子页；原版 -5/-4/-3/-8/-19 等走蹦床 |
| `0x225CE3` | 54B | `OptionMenu_OnClickId` 入口：id 77 翻转 `pcm26_page_mode`、重绘工具台/实现细节；id 78–82 → `DisplaySubPage(GLOBAL[12248/12263/12264/12268/12273])` 跳原版子页；原版 -5/-4/-3/-8/-19 等走蹦床 |
| `0x3F2D72` | 26B | `PageHeader_BuildGameHeader`：`Submenus` 取到之后 → `ComponentFind(root,'PCM26_SubEntry')` → 写文案 + `ButtonFitToText` + `SetButtonBehavior(SystemBar, btn, 81)`；找不到 Widget（如 `header-default` / 其它模板）时直接链尾重放 |
| `0x3F2D72` | 26B | `PageHeader_BuildGameHeader`：`Submenus` 取到之后 → `ComponentFind(root,'PCM26_SubEntry')` → 写文案 + `ButtonFitToText` + `SetButtonBehavior(SystemBar, btn, 81)`；找不到 Widget（如 `header-default` / 其它模板）时直接链尾重放 |
| `0x3A2931` | 54B | `New_TabRiders_ContractPanel`：`ComponentFind(root,'PCM26_NegoButton')`（找不到则跳过）→ 写按钮文案 → `SetButtonBehavior(root, btn, 82)` |
| `0x3A2931` | 54B | `New_TabRiders_ContractPanel`：`ComponentFind(root,'PCM26_NegoButton')`（找不到则跳过）→ 写按钮文案 → `SetButtonBehavior(root, btn, 82)` |
| `0x3A3664` | 51B | `TabRiders_ContractPanel_OnClickId` 入口：id 82 → 读 `data[0]` 车手、写谈判 env（ask/tries/floor/wage/years/role/bonus）→ `DisplayDialBox(GetCurrentPage(), 0x7FFE)` → 跳 `0x3A38BB`；原版 id 0/1 走蹦床 |
| `0x3A3664` | 51B | `TabRiders_ContractPanel_OnClickId` 入口：id 82 → 读 `data[0]` 车手、写谈判 env（ask/tries/floor/wage/years/role/bonus）→ `DisplayDialBox(GetCurrentPage(), 0x7FFE)` → 跳 `0x3A38BB`；原版 id 0/1 走蹦床 |
| `0x21AF24` | 13B | `System_CM5_OnDayTurn`（v0.10.0）：`EXT 915 GameManager_DayTurn` 之后、`SaveDatabase` 之前 → DB 非空守卫 → 读 `PCM26_dayturn_count` → +1 → 写回 → `EXT 177` 同步 → 链尾重放；原路径每过一次日推进累加一次 |
| `0x21AF24` | 13B | `System_CM5_OnDayTurn`（v0.10.0）：`EXT 915 GameManager_DayTurn` 之后、`SaveDatabase` 之前 → DB 非空守卫 → 读 `PCM26_dayturn_count` → +1 → 写回 → `EXT 177` 同步 → 链尾重放；原路径每过一次日推进累加一次 |


- **14 个代码块**（`manifest.json` 基址/大小）：`sys_entry_component` 46B、`sys_entry_behavior` 51B、`menu_entry_click` 142B、`dialbox_route` 109B、`xml_choice` 59B、`fill_captions` 4081B、`rider_add_tab` 880B、`rider_select_tab` 2509B、`rider_click` 564B、`page_click` 15269B、`header_submenu_entry` 160B、`contract_nego_bind` 132B、`contract_nego_click` 5030B、`day_turn_persist` 701B。
- **14 个代码块**（`manifest.json` 基址/大小）：`sys_entry_component` 46B、`sys_entry_behavior` 51B、`menu_entry_click` 142B、`dialbox_route` 109B、`xml_choice` 59B、`fill_captions` 5125B、`rider_add_tab` 880B、`rider_select_tab` 2798B、`rider_click` 564B、`page_click` 21264B、`header_submenu_entry` 160B、`contract_nego_bind` 132B、`contract_nego_click` 5344B、`day_turn_persist` 701B。
- **非本模块路径**：条件分支未命中时都落入各钩子链尾蹦床，重放原指令后继续，绝不跳回被覆写的钩子入口。
- **非本模块路径**：条件分支未命中时都落入各钩子链尾蹦床，重放原指令后继续，绝不跳回被覆写的钩子入口。
- **栈平衡**：`fill_captions` 命中本路由时仍保留 `ReplaceLocalizationTag` 返回值给原版 `0x2242C5` 的 `01 pop`；其余块入口出口均栈深 0；带分支的大块（`fill_captions`/`page_click`/`contract_nego_*`）由控制流级栈深传播校验（`build/verify_runtime/cfg_depth.py` 与单测 `_cfg_check`，逐指令 + 逐跳转汇合检查）。
- **栈平衡**：`fill_captions` 命中本路由时仍保留 `ReplaceLocalizationTag` 返回值给原版 `0x2242C5` 的 `01 pop`；其余块入口出口均栈深 0；带分支的大块（`fill_captions`/`page_click`/`contract_nego_*`）由控制流级栈深传播校验（`build/verify_runtime/cfg_depth.py` 与单测 `_cfg_check`，逐指令 + 逐跳转汇合检查）。
- **入口变量初始化**：`TabRiders_OnSelectTab` / `TabRiders_OnClickId` / `OptionMenu_OnClickId` 的钩子覆盖了 `GetThis→slot[1]`、`GetData→slot[2]` 一带的原指令，本模块分支一律先自己 `GetThis`（EXT 482）再取数；否则 `slot[1]` 未初始化会让 `GetData` 收到垃圾指针（v0.3.0 实机踩过 `Crash CyaScript ... TabRiders.cnc(669)`）。
- **入口变量初始化**：`TabRiders_OnSelectTab` / `TabRiders_OnClickId` / `OptionMenu_OnClickId` 的钩子覆盖了 `GetThis→slot[1]`、`GetData→slot[2]` 一带的原指令，本模块分支一律先自己 `GetThis`（EXT 482）再取数；否则 `slot[1]` 未初始化会让 `GetData` 收到垃圾指针（v0.3.0 实机踩过 `Crash CyaScript ... TabRiders.cnc(669)`）。
- **只读边界**：新增 ICALL 全部是取数/导航（`0x99270` 姓名、`0x9B58E` 年龄、`0x8A5A6` 年初年龄、`0x8A174` 下赛季车队、`0x8AA91` GetMySeasonTeamId、`0x211E3F` RetrieveTeamName、`0x2C8A19` BilanFinance_iGetCurrentBalance、`0x43AD56` GetCurrentPage），EXT 只调用 `GetThis`/`GetData`/`ComponentFind`/`ReplaceLocalizationTag`/`SetComponentVisualState`/`BuildComponentFromFile`/`Gui_Post`/`itoa`/`atoi`/`cat`/`DateYMD_GetCurrent*`/私有 env 读写；**写 DB 仅限两处（单测白名单 `ALLOWED_WRITES` 强制）**：`page_click` 的签约落盘（`Join_iSet` 写 `0xAFF` 报价行 + `EXT 177`）和 `day_turn_persist` / `page_click` 自检的持久化键值（`DB_AddRow(205)` / `Join_szSet(248)` / `Join_iSet(246)` / `EXT 177`）；不改其他表、不写存档文件。
- **只读边界**：新增 ICALL 全部是取数/导航（`0x99270` 姓名、`0x9B58E` 年龄、`0x8A5A6` 年初年龄、`0x8A174` 下赛季车队、`0x8AA91` GetMySeasonTeamId、`0x211E3F` RetrieveTeamName、`0x2C8A19` BilanFinance_iGetCurrentBalance、`0x43AD56` GetCurrentPage），EXT 只调用 `GetThis`/`GetData`/`ComponentFind`/`ReplaceLocalizationTag`/`SetComponentVisualState`/`BuildComponentFromFile`/`Gui_Post`/`itoa`/`atoi`/`cat`/`DateYMD_GetCurrent*`/私有 env 读写；**写 DB 仅限两处（单测白名单 `ALLOWED_WRITES` 强制）**：`page_click` 的签约落盘（`Join_iSet` 写 `0xAFF` 报价行 + `EXT 177`）和 `day_turn_persist` / `page_click` 自检的持久化键值（`DB_AddRow(205)` / `Join_szSet(248)` / `Join_iSet(246)` / `EXT 177`）；不改其他表、不写存档文件。
- **资源槽**：v0.3.0 18 槽 + v0.4.0 14 槽 + v0.5.0 43 槽 + v0.6.0 4 槽 + v0.7.0 15 槽 + v0.8.0 24 槽 + v0.9.0 43 槽（合同按钮/谈判标题/11 个 env 键/28 条文案）+ v0.9.1 4 槽（btn_sign / btn_signed / nego_msg4 / nego_msg5）+ v0.9.2 1 槽（nego_signed_hint）+ v0.10.0 9 槽（持久化键名/env 键/前缀/自检按钮文案等）+ v0.11.0 4 槽（`PCM26_nego_rep` / `PCM26_nego_cd_` / rep_label / nego_cool_hint）+ v0.12.0 10 槽（Line8 Caption 3 槽 + nego_prefix/ready/cool/rep_sep/none/date_dash/line8_info）+ v0.13.0 11 槽（Line9 Caption 3 槽 + attr_prefix/plain/mountain/timetrial/sprint/hill/potential/line9_info），累计 **200 个字符串槽**，全部在严格 `set_text` 长度上限内。
- **资源槽**：v0.3.0 18 槽 + v0.4.0 14 槽 + v0.5.0 43 槽 + v0.6.0 4 槽 + v0.7.0 15 槽 + v0.8.0 24 槽 + v0.9.0 43 槽（合同按钮/谈判标题/11 个 env 键/28 条文案）+ v0.9.1 4 槽（btn_sign / btn_signed / nego_msg4 / nego_msg5）+ v0.9.2 1 槽（nego_signed_hint）+ v0.10.0 9 槽（持久化键名/env 键/前缀/自检按钮文案等）+ v0.11.0 4 槽（`PCM26_nego_rep` / `PCM26_nego_cd_` / rep_label / nego_cool_hint）+ v0.12.0 10 槽（Line8 Caption 3 槽 + nego_prefix/ready/cool/rep_sep/none/date_dash/line8_info）+ v0.13.0 11 槽（Line9 Caption 3 槽 + attr_prefix/plain/mountain/timetrial/sprint/hill/potential/line9_info） + v0.14.0 7 槽（`PCM26_nego_deals` / `PCM26_nego_busts` / `PCM26_rel_` / `pcm26_nego_offer` / deals_label / busts_label / rel_sep），累计 **207 个字符串槽**，全部在严格 `set_text` 长度上限内。


## 文件清单
## 文件清单


| 文件 | 作用 |
| 文件 | 作用 |
| --- | --- |
| --- | --- |
| `supermod/modules/native_ui.py` | 实验模块：XML 白名单校验（6 份，含控件 Name 去重）、200 个字符串槽、14 个 `wrap` 钩子 |
| `supermod/modules/native_ui.py` | 实验模块：XML 白名单校验（6 份，含控件 Name 去重）、207 个字符串槽、14 个 `wrap` 钩子 |
| `supermod/assets/PCM26NativePage.xml` | 独立原生 GUI 页面模板（1200×900，6 自定义 Caption + 切换按钮 + 5 个跳转按钮 + 3 原生按钮；v0.9.0 加标题分隔线、回应行加粗强调；mode 2 复用为谈判桌） |
| `supermod/assets/PCM26NativePage.xml` | 独立原生 GUI 页面模板（1200×900，6 自定义 Caption + 切换按钮 + 5 个跳转按钮 + 3 原生按钮；v0.9.0 加标题分隔线、回应行加粗强调；mode 2 复用为谈判桌） |
| `supermod/assets/sp_career_world_riders_contract.xml` | 覆写的合同面板 XML：原版节点保留，`DiscussContract_Group` 内新增 `PCM26_NegoButton` |
| `supermod/assets/sp_career_world_riders_contract.xml` | 覆写的合同面板 XML：原版节点保留，`DiscussContract_Group` 内新增 `PCM26_NegoButton` |
| `supermod/assets/header_System.xml` | 覆写的系统栏 XML：原 5 按钮 + 新增 `PCM26_Entry` |
| `supermod/assets/header_System.xml` | 覆写的系统栏 XML：原 5 按钮 + 新增 `PCM26_Entry` |
| `supermod/assets/header-career-procyclist.xml` | 覆写的生涯页头部 XML：原节点 + 子导航 `PCM26_SubEntry`（`header_SubMenuButton`，452,72） |
| `supermod/assets/header-career-procyclist.xml` | 覆写的生涯页头部 XML：原节点 + 子导航 `PCM26_SubEntry`（`header_SubMenuButton`，452,72） |
| `supermod/assets/header-multiplayer.xml` | 覆写的多人头部 XML：原节点 + 同款子导航 `PCM26_SubEntry`（452,72） |
| `supermod/assets/header-multiplayer.xml` | 覆写的多人头部 XML：原节点 + 同款子导航 `PCM26_SubEntry`（452,72） |
| `supermod/assets/PCM26RiderTab.xml` | 车手资料页第 9 个标签面板（1590×550，9 Caption + 分隔线 + 4 个 `_Button0`） |
| `supermod/assets/PCM26RiderTab.xml` | 车手资料页第 9 个标签面板（1590×550，9 Caption + 分隔线 + 4 个 `_Button0`） |
| `supermod/core.py` | `assemble(extra_files=...)` 单包附加资源与回读校验、长 `replace` 钩子 `0x01` 补齐 |
| `supermod/core.py` | `assemble(extra_files=...)` 单包附加资源与回读校验、长 `replace` 钩子 `0x01` 补齐 |
| `supermod/build_super.py` | 收集模块 `pak_files()` 并传给 `assemble()` |
| `supermod/build_super.py` | 收集模块 `pak_files()` 并传给 `assemble()` |
| `supermod/modules/__init__.py` | 注册 `native_ui`，列入 `EXPERIMENTAL_MODULES` |
| `supermod/modules/__init__.py` | 注册 `native_ui`，列入 `EXPERIMENTAL_MODULES` |
| `tests/test_native_ui.py` | 6 项离线单测（opt-in、XML schema 含 4 份覆写/自建 XML 负例、钩子唯一性、单包回读与栈/调用审计含控制流栈深、默认包无 XML、同块无重复标签） |
| `tests/test_native_ui.py` | 6 项离线单测（opt-in、XML schema 含 4 份覆写/自建 XML 负例、钩子唯一性、单包回读与栈/调用审计含控制流栈深、默认包无 XML、同块无重复标签） |
| `mod-dev/analysis/` | 只读 CHK 反汇编器、XML 提取器与入口分派链反汇编 |
| `mod-dev/analysis/` | 只读 CHK 反汇编器、XML 提取器与入口分派链反汇编 |


## 构建
## 构建


```powershell
```powershell
py -3.12 supermod/build_super.py --module native_ui --out build/native-ui-dist --version 0.13.0
py -3.12 supermod/build_super.py --module native_ui --out build/native-ui-dist --version 0.14.0
```
```


构建产物 `PCM26Super_P.pak` 与 `manifest.json`。当前实验包（v0.13.0，实机已验）：
构建产物 `PCM26Super_P.pak` 与 `manifest.json`。当前实验包（v0.14.0，实机已验）：


- SHA-256：`992b29c2c390d91868309c7ef075ce41a8680abe6d9179ea68101f2b876d867b`（历史：v0.12.0 `d4858ee6bb912b9ea462852571f4723dc29487dcb9dcb78ba07f3b76aa6764d8`、v0.11.0 实机已验包 `ef3f7e812f8689ed4c6cb964778510ffff7c0e25785e3d20f5a6f6671f556748`、v0.10.0 实机已验包 `0a6a990b7b9f002e5a37aac9e9ae580670a86b1f9365c508bf3335bbcb59fcf4`、v0.9.2 离线包 `d69ce06602d222a220e5e3a2697c3aa9c9f80b830312f82dcc854b2d34689723`、v0.9.1 实机已验包 `1a9f70de6ca8b75673e220b6efde7a88aa7256979763eafa732e1a28167d87f4`）
- SHA-256：`89caefff75d2be0f4ed34fdae6e7f2275a12a840cc2889b944984e03f05be2d5`（历史：v0.13.0 `992b29c2c390d91868309c7ef075ce41a8680abe6d9179ea68101f2b876d867b`、v0.12.0 `d4858ee6bb912b9ea462852571f4723dc29487dcb9dcb78ba07f3b76aa6764d8`、v0.11.0 实机已验包 `ef3f7e812f8689ed4c6cb964778510ffff7c0e25785e3d20f5a6f6671f556748`、v0.10.0 实机已验包 `0a6a990b7b9f002e5a37aac9e9ae580670a86b1f9365c508bf3335bbcb59fcf4`、v0.9.2 离线包 `d69ce06602d222a220e5e3a2697c3aa9c9f80b830312f82dcc854b2d34689723`、v0.9.1 实机已验包 `1a9f70de6ca8b75673e220b6efde7a88aa7256979763eafa732e1a28167d87f4`）
- 原版 Chk SHA-256：`3a5c8b49ecdc35830886f4d56d00854c1730343e26b8d8b0012e7a6f5c53648b`
- 原版 Chk SHA-256：`3a5c8b49ecdc35830886f4d56d00854c1730343e26b8d8b0012e7a6f5c53648b`
- `extra_files`：`PCM/Content/Gui/Components/PCM26NativePage.xml`、`PCM/Content/Gui/Components/PCM26RiderTab.xml`、`PCM/Content/Gui/Components/header-career-procyclist.xml`、`PCM/Content/Gui/Components/header-multiplayer.xml`、`PCM/Content/Gui/Components/header_System.xml`、`PCM/Content/Gui/Components/sp_career_world_riders_contract.xml`
- `extra_files`：`PCM/Content/Gui/Components/PCM26NativePage.xml`、`PCM/Content/Gui/Components/PCM26RiderTab.xml`、`PCM/Content/Gui/Components/header-career-procyclist.xml`、`PCM/Content/Gui/Components/header-multiplayer.xml`、`PCM/Content/Gui/Components/header_System.xml`、`PCM/Content/Gui/Components/sp_career_world_riders_contract.xml`
- `appended_bytes`：30311（重复构建哈希一致）
- `appended_bytes`：37953（重复构建哈希一致）


全量离线测试（51 项）：
全量离线测试（51 项）：


```powershell
```powershell
py -3.12 -m unittest tests.test_nego_mod tests.test_challenge_mod tests.test_supermod tests.test_native_ui -v
py -3.12 -m unittest tests.test_nego_mod tests.test_challenge_mod tests.test_supermod tests.test_native_ui -v
```
```


## 实机验证与还原
## 实机验证与还原


在用户授权下按备份 / 安装 / 截图 / 还原流程完成 Build 27476508 实机验证：
在用户授权下按备份 / 安装 / 截图 / 还原流程完成 Build 27476508 实机验证：


### v0.13.0 车手标签第 9 行「关键属性 + 潜力」（`build/verify_runtime/p01_v0100_20270102/`，第四轮）
### v0.14.0 谈判账本 + 原生报价行同步（`build/verify_runtime/p01_v0100_20270102/`，第五轮）

- 包 sha256 `89caefff…be2d5`（37953B / 14 钩子 / 207 槽），载入 `Career_2` → Bévort 第 8 行「**谈判状态：可谈判 · 信誉 0 · 关系 0**」（`crop_m1_lines.png`）；
- 压价谈崩：回应「谈判破裂：对方失去耐心。」、持久化行「**日推进 0 · 谈判信誉 -1 · 成交 0 · 谈崩 1**」（`crop_m4.png`）；第 8 行「**冷却中 · 至 2030-9-26 · 信誉 -1 · 关系 -1**」（`crop_m6_l8b.png`）；原版提议面板显示「**下赛季之前，我不想再与你讨论签约事宜。**」（`crop_m5_prop.png`，`0xA03=8` 同步生效）；
- 切 Borgo：第 8 行「可谈判 · 信誉 -1 · 关系 0」（`crop_m7_l8.png`）→ 谈判桌「诚意还剩：2 回合」（`crop_m8_top.png`）→ 接受（`crop_m9_accept.png`）→ 签约落盘「已签约落盘：合同已写入存档。」持久化行「**谈判信誉 0 · 成交 1 · 谈崩 1**」（`crop_m10_signed.png`）→ 第 8 行「可谈判 · 信誉 0 · 关系 1」（`crop_m12_l8.png`）；
- 退出重载：工具台持久化行仍为「日推进 0 · 谈判信誉 0 · 成交 1 · 谈崩 1」（`crop_m14_persist.png`），新键跨会话落盘；日志 0 `Crash CyaScript`、0 `Invalid Key`/`wrong type`（仅既有 `GetCyclistNewContractNextYear` 10120 与 `TransferValidation` 断言）；存档与 `~mods` 按 SOP 还原（`saves changed now: []`）。

### v0.13.0 车手标签第 9 行「关键属性 + 潜力」（`build/verify_runtime/p01_v0100_20270102/`，第四轮）


- 包 sha256 `992b29c2…d867b`（30311B / 14 钩子 / 200 槽），载入 `Career_2` → 车手 Bévort：第 9 行「**关键属性：平路 85 · 山地 73 · 计时 85 · 冲刺 83 · 丘陵 80 · 潜力 4**」（`crop_z1_lines.png`）与离线存档 `charac_i_*`/`value_f_potentiel` 逐值一致；切 Borgo：「**85 / 77 / 82 / 82 / 84 / 潜力 4**」（4.5 截断，`crop_z2_lines.png`）一致；
- 包 sha256 `992b29c2…d867b`（30311B / 14 钩子 / 200 槽），载入 `Career_2` → 车手 Bévort：第 9 行「**关键属性：平路 85 · 山地 73 · 计时 85 · 冲刺 83 · 丘陵 80 · 潜力 4**」（`crop_z1_lines.png`）与离线存档 `charac_i_*`/`value_f_potentiel` 逐值一致；切 Borgo：「**85 / 77 / 82 / 82 / 84 / 潜力 4**」（4.5 截断，`crop_z2_lines.png`）一致；
- 证明 `Join_iGet`（五维列）与 `Join_fGet`（浮点潜力列）在本模块上下文可读且无副作用；日志 0 `Crash CyaScript`、0 `Invalid Key`/`wrong type`（仅既有启动期 Gui 断言与 `GetCyclistNewContractNextYear` 10120 断言）；存档与 `~mods` 已按 SOP 还原。
- 证明 `Join_iGet`（五维列）与 `Join_fGet`（浮点潜力列）在本模块上下文可读且无副作用；日志 0 `Crash CyaScript`、0 `Invalid Key`/`wrong type`（仅既有启动期 Gui 断言与 `GetCyclistNewContractNextYear` 10120 断言）；存档与 `~mods` 已按 SOP 还原。


### v0.12.0 车手标签第 8 行「谈判状态」（`build/verify_runtime/p01_v0100_20270102/`，第三轮）
### v0.12.0 车手标签第 8 行「谈判状态」（`build/verify_runtime/p01_v0100_20270102/`，第三轮）


- 包 sha256 `d4858ee6…64d8`（29667B / 14 钩子 / 189 槽），装入 `~mods` 载入 `Career_2`（基线：无 `PCM26_nego_*` 行）；
- 包 sha256 `d4858ee6…64d8`（29667B / 14 钩子 / 189 槽），装入 `~mods` 载入 `Career_2`（基线：无 `PCM26_nego_*` 行）；
- Bévort PCM26 标签：第 8 行显示「**谈判状态：可谈判 · 信誉 0**」（`crop_y1_l8.png`）；按钮行随 XML 下移后「打开提议标签」仍在原功能位置（`y2_table.png` 谈判桌正常打开）；
- Bévort PCM26 标签：第 8 行显示「**谈判状态：可谈判 · 信誉 0**」（`crop_y1_l8.png`）；按钮行随 XML 下移后「打开提议标签」仍在原功能位置（`y2_table.png` 谈判桌正常打开）；
- 谈崩后关桌回 PCM26 标签：第 8 行变「**谈判状态：冷却中 · 至 2030-9-26 · 信誉 -1**」（`crop_y4.png`，`DateYMD_GetYear/Month/Day` 从到期日 20300926 解码）；
- 谈崩后关桌回 PCM26 标签：第 8 行变「**谈判状态：冷却中 · 至 2030-9-26 · 信誉 -1**」（`crop_y4.png`，`DateYMD_GetYear/Month/Day` 从到期日 20300926 解码）；
- 切 Borgo 10120：第 8 行「**谈判状态：可谈判 · 信誉 -1**」（`crop_y5.png`）——每车手冷却 + 球队信誉区分正确；
- 切 Borgo 10120：第 8 行「**谈判状态：可谈判 · 信誉 -1**」（`crop_y5.png`）——每车手冷却 + 球队信誉区分正确；
- 日志：0 `Crash CyaScript`、0 `Invalid Key`/`wrong type`/`Carriage return`（仅既有的启动期 Gui 参数断言、`GetCyclistNewContractNextYear ... count=2`、`MenuEngine` 资产警告）；退出按 SOP 还原：`saves changed now: []`、`~mods` 恢复 `PCM26Challenge_P.pak` + `PCMAssets_P.pak`（仅 `Sponsor_Prospecting.xml` 缓存变动）。
- 日志：0 `Crash CyaScript`、0 `Invalid Key`/`wrong type`/`Carriage return`（仅既有的启动期 Gui 参数断言、`GetCyclistNewContractNextYear ... count=2`、`MenuEngine` 资产警告）；退出按 SOP 还原：`saves changed now: []`、`~mods` 恢复 `PCM26Challenge_P.pak` + `PCMAssets_P.pak`（仅 `Sponsor_Prospecting.xml` 缓存变动）。


### v0.11.0 谈判信誉与冷却（`build/verify_runtime/p01_v0100_20270102/`，第二轮）
### v0.11.0 谈判信誉与冷却（`build/verify_runtime/p01_v0100_20270102/`，第二轮）


- 包 sha256 `ef3f7e81…6748`（28781B / 14 钩子 / 179 槽），装入 `~mods` 载入 `Career_2`；
- 包 sha256 `ef3f7e81…6748`（28781B / 14 钩子 / 179 槽），装入 `~mods` 载入 `Career_2`；
- **会话 A（谈崩写入）**：工具台 `PCM26 持久化:日推进 0 · 谈判信誉 0`（`crop_v1.png`）→ 车手 Bévort 15270 → 提议面板 →「PCM26 还价」→ 谈判桌（要价 16500 / 诚意 3 回合 / 加成 500，`crop_v4_top.png`）→ 工资−×4 到下限 14500 → 提交 3 次：16000 诚意 2（`crop_v6_sub1.png`）→ 15500 诚意 1 → 诚意 0 **谈崩**（回应「谈判破裂：对方失去耐心。」，持久化行变 `谈判信誉 -1`，`crop_v8_collapse.png`）→ 取消关桌 → 再点「PCM26 还价」→ 未弹桌，按钮文案变化（首版动态串显示「???…」，`crop_v10_zoom.png`）；正常退出自动存档；
- **会话 A（谈崩写入）**：工具台 `PCM26 持久化:日推进 0 · 谈判信誉 0`（`crop_v1.png`）→ 车手 Bévort 15270 → 提议面板 →「PCM26 还价」→ 谈判桌（要价 16500 / 诚意 3 回合 / 加成 500，`crop_v4_top.png`）→ 工资−×4 到下限 14500 → 提交 3 次：16000 诚意 2（`crop_v6_sub1.png`）→ 15500 诚意 1 → 诚意 0 **谈崩**（回应「谈判破裂：对方失去耐心。」，持久化行变 `谈判信誉 -1`，`crop_v8_collapse.png`）→ 取消关桌 → 再点「PCM26 还价」→ 未弹桌，按钮文案变化（首版动态串显示「???…」，`crop_v10_zoom.png`）；正常退出自动存档；
- **会话 B（重载 + 静态文案修正版）**：重载后工具台直接显示 `谈判信誉 -1`（跨会话读回，`crop_x1.png`）→ Bévort 再点「PCM26 还价」→ 按钮显示「**谈判冷却中**」、未开桌（`crop_x2.png`）→ 切 Borgo Alessandro 10120 → 开桌见「诚意还剩：**2** 回合」（3−1，信誉修正，`crop_x4.png`）→ 提交 19000（=要价）→ 接受 →「签约落盘」→ 回应「已签约落盘:合同已写入存档。」主按钮「已签约」，持久化行变 `谈判信誉 0`（−1+1，`crop_x6_signed.png`）；
- **会话 B（重载 + 静态文案修正版）**：重载后工具台直接显示 `谈判信誉 -1`（跨会话读回，`crop_x1.png`）→ Bévort 再点「PCM26 还价」→ 按钮显示「**谈判冷却中**」、未开桌（`crop_x2.png`）→ 切 Borgo Alessandro 10120 → 开桌见「诚意还剩：**2** 回合」（3−1，信誉修正，`crop_x4.png`）→ 提交 19000（=要价）→ 接受 →「签约落盘」→ 回应「已签约落盘:合同已写入存档。」主按钮「已签约」，持久化行变 `谈判信誉 0`（−1+1，`crop_x6_signed.png`）；
- 日志：0 `Crash CyaScript`、0 `Invalid Key` / `wrong type`（仅有既有的 `GetCyclistNewContractNextYear ... count=2`、`TransferValidation` 与 `MenuEngine` 资产警告）；退出按 SOP 还原：`saves changed now: []`、`~mods` 恢复 `PCM26Challenge_P.pak` + `PCMAssets_P.pak`（仅 `Sponsor_Prospecting.xml` 游戏缓存变化）。
- 日志：0 `Crash CyaScript`、0 `Invalid Key` / `wrong type`（仅有既有的 `GetCyclistNewContractNextYear ... count=2`、`TransferValidation` 与 `MenuEngine` 资产警告）；退出按 SOP 还原：`saves changed now: []`、`~mods` 恢复 `PCM26Challenge_P.pak` + `PCMAssets_P.pak`（仅 `Sponsor_Prospecting.xml` 游戏缓存变化）。


### v0.10.0 持久化闭环 + P0 回归（`build/verify_runtime/p01_v0100_20270102/`）
### v0.10.0 持久化闭环 + P0 回归（`build/verify_runtime/p01_v0100_20270102/`）


- 包 sha256 `0a6a990b…9fcf4`（24017B / 14 钩子），装入 `~mods` 后载入 `Career_2`（生涯 06/09/2030）→ 生涯主页「PCM26 实验」→ 工具台：**`PCM26 持久化:日推进 0`**，下方新按钮「计数 +1」（`h4_page.png`）；
- 包 sha256 `0a6a990b…9fcf4`（24017B / 14 钩子），装入 `~mods` 后载入 `Career_2`（生涯 06/09/2030）→ 生涯主页「PCM26 实验」→ 工具台：**`PCM26 持久化:日推进 0`**，下方新按钮「计数 +1」（`h4_page.png`）；
- 点「计数 +1」→ 读 0 → +1 → 写 `GAM_procyclist_data`（`PCM26_dayturn_count`）→ EXT 177 → 重绘显示 **`日推进 1`**（`h5_after1.png`）；随后用游戏内电源菜单正常退出（自动存档）；
- 点「计数 +1」→ 读 0 → +1 → 写 `GAM_procyclist_data`（`PCM26_dayturn_count`）→ EXT 177 → 重绘显示 **`日推进 1`**（`h5_after1.png`）；随后用游戏内电源菜单正常退出（自动存档）；
- 重启游戏重载同一存档 → 工具台直接显示 **`日推进 1`**（`i3_page.png`）——**读→写→退出→重载读回 跨会话闭环成立**；
- 重启游戏重载同一存档 → 工具台直接显示 **`日推进 1`**（`i3_page.png`）——**读→写→退出→重载读回 跨会话闭环成立**；
- 再点「计数 +1」→ **`日推进 2`**（`i4_plus1.png`），同会话累加正常；再次正常退出（存档含 +2）；
- 再点「计数 +1」→ **`日推进 2`**（`i4_plus1.png`），同会话累加正常；再次正常退出（存档含 +2）；
- P0 回归（同会话，先签后拦）：车手 Bévort 15270 → 「提议」面板 → 「PCM26 还价」→ 谈判桌（持久化行也显示 `日推进 2`）→ 提交 16500/2 年 → 接受 → 主按钮「签约落盘」→ 反馈 `已签约落盘:合同已写入存档。` 主按钮「已签约」（`k3_submitted.png`/`k4_signed.png`）→ 取消关闭回提议面板 → **再次点「PCM26 还价」→ 按钮文案变「该车手已签约」，不再弹谈判桌**（`k8_blocked.png` + `crop_k8_btn.png`）；
- P0 回归（同会话，先签后拦）：车手 Bévort 15270 → 「提议」面板 → 「PCM26 还价」→ 谈判桌（持久化行也显示 `日推进 2`）→ 提交 16500/2 年 → 接受 → 主按钮「签约落盘」→ 反馈 `已签约落盘:合同已写入存档。` 主按钮「已签约」（`k3_submitted.png`/`k4_signed.png`）→ 取消关闭回提议面板 → **再次点「PCM26 还价」→ 按钮文案变「该车手已签约」，不再弹谈判桌**（`k8_blocked.png` + `crop_k8_btn.png`）；
- 日志：本次会话 **0 条** `Crash CyaScript`、末尾 200 行 0 条 `Invalid Key` / `wrong type`；退出后按 SOP 还原：`saves changed now: []`（29 存档一致）、`~mods` 还原为 `PCM26Challenge_P.pak`（`c8a59bb4…`）+ `PCMAssets_P.pak`（`57dd3ef7…`），仅 `Sponsor_Prospecting.xml`（游戏自管缓存）有变化。
- 日志：本次会话 **0 条** `Crash CyaScript`、末尾 200 行 0 条 `Invalid Key` / `wrong type`；退出后按 SOP 还原：`saves changed now: []`（29 存档一致）、`~mods` 还原为 `PCM26Challenge_P.pak`（`c8a59bb4…`）+ `PCMAssets_P.pak`（`57dd3ef7…`），仅 `Sponsor_Prospecting.xml`（游戏自管缓存）有变化。
- **调试记录（踩坑）**：① 读路径 `SetEnvironmentVariable(key, itoa(row))` 压栈顺序反了（`itoa` 作用到键名上）→ `Crash CyaScript` + `Invalid Key value`；② `Join_szSet(handle,1,row,key)` 参数顺序写反 → `Join_szFind` 永远查不到新键；③ 新建行分支写完键名直接跳到收尾，漏写 `0xCB02` 值 → 读回恒 0（修正后新行/已有行都能写值）；④ `day_turn_persist` 钩子在「单日推进」路径未见触发（当天推进走多日批量分支），但钩子挂在 `System_CM5_OnDayTurn`（`EXT 915` 之后）语义正确，跨会话闭环用自检按钮先证；⑤ 独立页按钮位于 y≈823（非 900），底栏页脚文字会误导坐标。
- **调试记录（踩坑）**：① 读路径 `SetEnvironmentVariable(key, itoa(row))` 压栈顺序反了（`itoa` 作用到键名上）→ `Crash CyaScript` + `Invalid Key value`；② `Join_szSet(handle,1,row,key)` 参数顺序写反 → `Join_szFind` 永远查不到新键；③ 新建行分支写完键名直接跳到收尾，漏写 `0xCB02` 值 → 读回恒 0（修正后新行/已有行都能写值）；④ `day_turn_persist` 钩子在「单日推进」路径未见触发（当天推进走多日批量分支），但钩子挂在 `System_CM5_OnDayTurn`（`EXT 915` 之后）语义正确，跨会话闭环用自检按钮先证；⑤ 独立页按钮位于 y≈823（非 900），底栏页脚文字会误导坐标。


### v0.9.1 落盘签约（`build/verify_runtime/nego_v091_20270102/`）
### v0.9.1 落盘签约（`build/verify_runtime/nego_v091_20270102/`）


- Steam 启动 → 载入 `Career_2` → 车手（Bévort 15270）→ PCM26 标签 → 打开提议标签 → 「PCM26 还价」→ 谈判桌（`q1_nego.png`）；
- Steam 启动 → 载入 `Career_2` → 车手（Bévort 15270）→ PCM26 标签 → 打开提议标签 → 「PCM26 还价」→ 谈判桌（`q1_nego.png`）；
- 点「提交报价」（16500+500 ≥ 16500）→ 对方接受（`q2_submit.png`），主按钮变「**签约落盘**」；再点一次 → `q3_sign.png`：`对方回应：已签约落盘：合同已写入存档。`，主按钮「已签约」，调参按钮锁定；
- 点「提交报价」（16500+500 ≥ 16500）→ 对方接受（`q2_submit.png`），主按钮变「**签约落盘**」；再点一次 → `q3_sign.png`：`对方回应：已签约落盘：合同已写入存档。`，主按钮「已签约」，调参按钮锁定；
- 日志：**0 条** `Invalid Key value` / `wrong type`，只有原生链路自带的温和断言 `TransferValidation : can't validate a transfer of a not Available cyclist (Id : 15270)`（`SignContract` 无条件调 `TransferValidation`，对非转会目标只打印断言、不阻断）+ `COMPLETED ACHIEVEMENT CAR_SIGNCONTRACT`；
- 日志：**0 条** `Invalid Key value` / `wrong type`，只有原生链路自带的温和断言 `TransferValidation : can't validate a transfer of a not Available cyclist (Id : 15270)`（`SignContract` 无条件调 `TransferValidation`，对非转会目标只打印断言、不阻断）+ `COMPLETED ACHIEVEMENT CAR_SIGNCONTRACT`；
- 退出游戏（退出时游戏自动存档）→ `Career_2.cdb` 8254457 → 8254733（+276B）、`.cdi` 同步更新；重启 → 载入该存档 → 世界/消息出现「Bévort C.F. 已准备好签约」（`s3_loaded.png`）→ 车手页打开提议标签（`s6_contract.png`）：**工资 16500 €/月 / 时长 2 年 / 到期 31/12/2032 / 角色 重要车手**、偏好四项全绿勾、协议条拉满、反馈「**我们已经签订了下赛季的合同。**」、【报价】按钮灰掉、「谈判进行中 (0 车手)」；
- 退出游戏（退出时游戏自动存档）→ `Career_2.cdb` 8254457 → 8254733（+276B）、`.cdi` 同步更新；重启 → 载入该存档 → 世界/消息出现「Bévort C.F. 已准备好签约」（`s3_loaded.png`）→ 车手页打开提议标签（`s6_contract.png`）：**工资 16500 €/月 / 时长 2 年 / 到期 31/12/2032 / 角色 重要车手**、偏好四项全绿勾、协议条拉满、反馈「**我们已经签订了下赛季的合同。**」、【报价】按钮灰掉、「谈判进行中 (0 车手)」；
- 调试记录：① 第一次实机 `Join_iFind` 未命中返回 -1 被误判为命中 → 跳过 `AcquireOfferId`，4 次 `Join_iSet` 全部 `Invalid Key value : 0`（无落盘）；② 第二次实机改为 `>=1` 判命中后 AcquireOfferId 跑了，但把 `frame(3)`（槽位引用）当 key 传，仍报类型错与 `Invalid Key 0`；③ 第三次改用 `val(3)` 并通过 `AcquireOfferId` 建行，日志干净、退出重载后原生面板显示签约成功；④ 同时修复 v0.9.0 遗留的 `emit_compute_bonus` 同名标签覆盖（第二次展开把第一次的 `cb_*` 标签全指到自己副本，导致提交分支被跳过），新增单测 `test_no_duplicate_asm_labels` 防回归；
- 调试记录：① 第一次实机 `Join_iFind` 未命中返回 -1 被误判为命中 → 跳过 `AcquireOfferId`，4 次 `Join_iSet` 全部 `Invalid Key value : 0`（无落盘）；② 第二次实机改为 `>=1` 判命中后 AcquireOfferId 跑了，但把 `frame(3)`（槽位引用）当 key 传，仍报类型错与 `Invalid Key 0`；③ 第三次改用 `val(3)` 并通过 `AcquireOfferId` 建行，日志干净、退出重载后原生面板显示签约成功；④ 同时修复 v0.9.0 遗留的 `emit_compute_bonus` 同名标签覆盖（第二次展开把第一次的 `cb_*` 标签全指到自己副本，导致提交分支被跳过），新增单测 `test_no_duplicate_asm_labels` 防回归；
- 还原核对：`rt_backup.py restore` 后 `baseline` 显示 29 存档 SHA-256 全部回到基线、180 个云存档文件 `diff=0`、`~mods` 回到 `PCM26Challenge_P.pak` + `PCMAssets_P.pak`。
- 还原核对：`rt_backup.py restore` 后 `baseline` 显示 29 存档 SHA-256 全部回到基线、180 个云存档文件 `diff=0`、`~mods` 回到 `PCM26Challenge_P.pak` + `PCMAssets_P.pak`。


### v0.9.0 续约谈判桌（`build/verify_runtime/nego_v09_20270102/`）
### v0.9.0 续约谈判桌（`build/verify_runtime/nego_v09_20270102/`）


- Steam 启动 → 载入 `Career_2` → 世界 → 车手（Bévort）→ PCM26 标签 → 「打开提议标签」→ 合同面板（`a6_contract.png`）：底部出现原生按钮「**PCM26 还价**」（原版「报价」左侧，`a6_contract.png`）；
- Steam 启动 → 载入 `Career_2` → 世界 → 车手（Bévort）→ PCM26 标签 → 「打开提议标签」→ 合同面板（`a6_contract.png`）：底部出现原生按钮「**PCM26 还价**」（原版「报价」左侧，`a6_contract.png`）；
- 点「PCM26 还价」→ 弹出谈判桌（`j7_nego.png`、`h7_nego.png`）：标题「PCM26 续约谈判」、`车手：Carl-Frederik Bévort · 26 岁（ID 15270）`、`对方要价：16500 · 诚意还剩：3 回合`、`我方报价：16500 €/月 · 年限 2 年 · 角色 重要车手 · 综合加成 500`、`对方回应：等待你的报价。`，按钮 `提交报价 / 工资 - / 工资 + / 年限 -1 / 年限 +1 / 换角色`；
- 点「PCM26 还价」→ 弹出谈判桌（`j7_nego.png`、`h7_nego.png`）：标题「PCM26 续约谈判」、`车手：Carl-Frederik Bévort · 26 岁（ID 15270）`、`对方要价：16500 · 诚意还剩：3 回合`、`我方报价：16500 €/月 · 年限 2 年 · 角色 重要车手 · 综合加成 500`、`对方回应：等待你的报价。`，按钮 `提交报价 / 工资 - / 工资 + / 年限 -1 / 年限 +1 / 换角色`；
- 还价循环验证：`工资-`×2（16500→15500）→ 提交 → `对方要价：16000 · 诚意还剩：2 回合`、`对方回应：对方不接受，已还价。`（`d3_crop.jpg`）；`工资+`→16000 → 提交 → `对方回应：对方接受了这个报价。`（`e2_crop.jpg`）；随后 `换角色`（→ 强力副将，`综合加成` 重算 500→0、成交作废回到「等待你的报价。」`i4_crop.jpg`/`k1_crop.jpg`）；`年限-1` + `工资-` →16000 → 提交：`综合加成 500`，16000+500≥16500 直接成交（`i3_crop.jpg`）；
- 还价循环验证：`工资-`×2（16500→15500）→ 提交 → `对方要价：16000 · 诚意还剩：2 回合`、`对方回应：对方不接受，已还价。`（`d3_crop.jpg`）；`工资+`→16000 → 提交 → `对方回应：对方接受了这个报价。`（`e2_crop.jpg`）；随后 `换角色`（→ 强力副将，`综合加成` 重算 500→0、成交作废回到「等待你的报价。」`i4_crop.jpg`/`k1_crop.jpg`）；`年限-1` + `工资-` →16000 → 提交：`综合加成 500`，16000+500≥16500 直接成交（`i3_crop.jpg`）；
- 取消关闭后回到合同面板；再点生涯子导航「PCM26 实验」仍打开工具台（mode 已归 0，`k3_crop.jpg`），无回归；
- 取消关闭后回到合同面板；再点生涯子导航「PCM26 实验」仍打开工具台（mode 已归 0，`k3_crop.jpg`），无回归；
- 全程日志 `Crash CyaScript` 计数 0；退出后还原：29 个存档未变、180 个云存档文件 `changed=0 added=[] removed=[]`、`~mods` 还原为 `PCM26Challenge_P.pak` + `PCMAssets_P.pak`，实验包已移除；
- 全程日志 `Crash CyaScript` 计数 0；退出后还原：29 个存档未变、180 个云存档文件 `changed=0 added=[] removed=[]`、`~mods` 还原为 `PCM26Challenge_P.pak` + `PCMAssets_P.pak`，实验包已移除；
- 调试记录：① 初版 `fill_captions`/`page_click` 在谈判桌分支调用 `EXT 801 GameManager_GetCyclistContractWishes`（4 准则）→ 点「还价」后 `Crash CyaScript ... OptionMenu.cnc(23): NewDialbox_OptionMenu`（无弹窗、游戏卡死）；去掉 801 后稳定，改为步长/底线自算模型；② 首版把合同相关 DB 根写成 `GLOBAL[10972]`，实测读出 `Join_iFind=-1 / 状态 0`、无报价行（`g7_nego.png`），而原生 `OnPropose` 的 `Join` 基对象是 `GLOBAL[10974]`、键为 `data[1]`；本轮不做落盘，仅记录；③ 标题「PCM26 续约谈判桌」的「桌」在 light_22 下缺字形显示为占位，改名为「PCM26 续约谈判」。
- 调试记录：① 初版 `fill_captions`/`page_click` 在谈判桌分支调用 `EXT 801 GameManager_GetCyclistContractWishes`（4 准则）→ 点「还价」后 `Crash CyaScript ... OptionMenu.cnc(23): NewDialbox_OptionMenu`（无弹窗、游戏卡死）；去掉 801 后稳定，改为步长/底线自算模型；② 首版把合同相关 DB 根写成 `GLOBAL[10972]`，实测读出 `Join_iFind=-1 / 状态 0`、无报价行（`g7_nego.png`），而原生 `OnPropose` 的 `Join` 基对象是 `GLOBAL[10974]`、键为 `data[1]`；本轮不做落盘，仅记录；③ 标题「PCM26 续约谈判桌」的「桌」在 light_22 下缺字形显示为占位，改名为「PCM26 续约谈判」。


### v0.8.0 工具台日期/余额 + 跨页跳转 + 多人头部入口（`build/verify_runtime/native_v08_20270102/`）
### v0.8.0 工具台日期/余额 + 跨页跳转 + 多人头部入口（`build/verify_runtime/native_v08_20270102/`）


- Steam 启动 → 载入 `Career_2` → 生涯主页，子导航栏出现「PCM26 实验」（`v3_load.png`）；
- Steam 启动 → 载入 `Career_2` → 生涯主页，子导航栏出现「PCM26 实验」（`v3_load.png`）；
- 点「PCM26 实验」→ 工具台工具页显示：`当前赛季：2030 年 · 我的车队：BMW - Memil - SKY`、`当前日期：2030 年 9 月 5 日`、`车队余额：3874825`（与生涯主页底栏 `3,874,825 €`、财务页 `3,874,825 €` 一致），第二排 5 个按钮 `生涯主页 / 设施 / 赞助商 / 财务 / 国家队` 文案正确（`f4_tool.png`、`k4_tool.png`）；
- 点「PCM26 实验」→ 工具台工具页显示：`当前赛季：2030 年 · 我的车队：BMW - Memil - SKY`、`当前日期：2030 年 9 月 5 日`、`车队余额：3874825`（与生涯主页底栏 `3,874,825 €`、财务页 `3,874,825 €` 一致），第二排 5 个按钮 `生涯主页 / 设施 / 赞助商 / 财务 / 国家队` 文案正确（`f4_tool.png`、`k4_tool.png`）；
- 跳转按钮逐一验证：`财务` → `DisplaySubPage(11) : TM_Bilan_Financier` 打开财务页（`t2_jump_finance.png`）；`国家队` → `DisplaySubPage(19) : SelectNationalTeam`（`t6_jump_nation.png`）；`生涯主页` → `DisplaySubPage(0) : TM_DashBoard`；`设施` → `DisplaySubPage(6) : Infrastructure`（`f7_jump_infra.png`）；`赞助商` → `DisplaySubPage(7) : Sponsors`；弹窗自动关闭且子导航对应页签高亮；
- 跳转按钮逐一验证：`财务` → `DisplaySubPage(11) : TM_Bilan_Financier` 打开财务页（`t2_jump_finance.png`）；`国家队` → `DisplaySubPage(19) : SelectNationalTeam`（`t6_jump_nation.png`）；`生涯主页` → `DisplaySubPage(0) : TM_DashBoard`；`设施` → `DisplaySubPage(6) : Infrastructure`（`f7_jump_infra.png`）；`赞助商` → `DisplaySubPage(7) : Sponsors`；弹窗自动关闭且子导航对应页签高亮；
- 从车手页「打开独立页」入口弹出工具台后再点 `财务`：同样跳到财务页（`DisplaySubPage(11)`，`g4_jump_finance.png`），说明跳转不依赖从生涯主页打开；
- 从车手页「打开独立页」入口弹出工具台后再点 `财务`：同样跳到财务页（`DisplaySubPage(11)`，`g4_jump_finance.png`），说明跳转不依赖从生涯主页打开；
- 点「查看实现细节」→ 细节页（日期/余额来源说明两行 + 按钮「返回工具台」，`t8_detail.png`），再点切回工具台；
- 点「查看实现细节」→ 细节页（日期/余额来源说明两行 + 按钮「返回工具台」，`t8_detail.png`），再点切回工具台；
- 车手页「PCM26」标签仍为 7 行 4 按钮（`s5_crop.jpg`、`g2_pcm26.png`），无回归；全程 `Crash CyaScript` 0、无新增 ASSERT（生涯流程）；
- 车手页「PCM26」标签仍为 7 行 4 按钮（`s5_crop.jpg`、`g2_pcm26.png`），无回归；全程 `Crash CyaScript` 0、无新增 ASSERT（生涯流程）；
- 多人游戏页（`h2_multi.png`）：子导航栏左侧出现「PCM26 实验」按钮。按用户要求不继续验证多人/锦标赛页交互；此前在该页点开工具台时因非生涯上下文调用 `RetrieveTeamName` 触发过 `Crash CyaScript`，已加 `if_ge(teamId, 1)` 与 `GLOBAL[10972] == 0` 守卫（非生涯显示「未进入生涯模式」/「—」），生涯内复验正常（`k4_tool.png`）；
- 多人游戏页（`h2_multi.png`）：子导航栏左侧出现「PCM26 实验」按钮。按用户要求不继续验证多人/锦标赛页交互；此前在该页点开工具台时因非生涯上下文调用 `RetrieveTeamName` 触发过 `Crash CyaScript`，已加 `if_ge(teamId, 1)` 与 `GLOBAL[10972] == 0` 守卫（非生涯显示「未进入生涯模式」/「—」），生涯内复验正常（`k4_tool.png`）；
- **合同到期（本版未落地）**：`GetCyclistContractYearEnd(riderId, 0)` 对该车手返回 0；探测 `data[8]`（TopPanel_Group 组件）非 0 且可读，但对它调 `GetData` 直接 `Crash CyaScript ... TabRiders.cnc(669)`；页面 `data[2]` 为 0（空值守卫显示「暂无合同」，不崩但取不到值）。判定 `TabRiders_TopPanel_OnSetRiderId` 的 `data[2]` 基对象在当前构建里不可从页面到达（处理器疑似非合同显示实际入口），故不显示假数据、维持 7 行，留待后续找真正入口或原生 getter；探测过程见 `r5_crop.jpg`（`data[8]` 可读）、`s5_crop.jpg`（`data[2]` 为 0）；
- **合同到期（本版未落地）**：`GetCyclistContractYearEnd(riderId, 0)` 对该车手返回 0；探测 `data[8]`（TopPanel_Group 组件）非 0 且可读，但对它调 `GetData` 直接 `Crash CyaScript ... TabRiders.cnc(669)`；页面 `data[2]` 为 0（空值守卫显示「暂无合同」，不崩但取不到值）。判定 `TabRiders_TopPanel_OnSetRiderId` 的 `data[2]` 基对象在当前构建里不可从页面到达（处理器疑似非合同显示实际入口），故不显示假数据、维持 7 行，留待后续找真正入口或原生 getter；探测过程见 `r5_crop.jpg`（`data[8]` 可读）、`s5_crop.jpg`（`data[2]` 为 0）；
- 还原：退出后 29 个存档未变；180 个云存档文件本轮 `Sponsor_Prospecting.xml` 被游戏改写，已用 `night_salary_20270101` 备份中同哈希原件（`5E3A62F0…`）还原，复核 `changed=0 added=[] removed=[]`；`~mods` 还原为 `PCM26Challenge_P.pak` + `PCMAssets_P.pak`，实验包已移除。
- 还原：退出后 29 个存档未变；180 个云存档文件本轮 `Sponsor_Prospecting.xml` 被游戏改写，已用 `night_salary_20270101` 备份中同哈希原件（`5E3A62F0…`）还原，复核 `changed=0 added=[] removed=[]`；`~mods` 还原为 `PCM26Challenge_P.pak` + `PCMAssets_P.pak`，实验包已移除。


### v0.7.0 工具台动态信息 + 车手面板 7 行（`build/verify_runtime/native_tool_v07_20270101/`）
### v0.7.0 工具台动态信息 + 车手面板 7 行（`build/verify_runtime/native_tool_v07_20270101/`）


- 生涯主页 → 子导航「PCM26 实验」→ 独立页工具台显示 `PCM26 工具台 · 只读原生信息`、`当前赛季：2030 年 · 我的车队：BMW - Memil - SKY`、入口说明与「查看实现细节」按钮（`g4_submenu.png`）；
- 生涯主页 → 子导航「PCM26 实验」→ 独立页工具台显示 `PCM26 工具台 · 只读原生信息`、`当前赛季：2030 年 · 我的车队：BMW - Memil - SKY`、入口说明与「查看实现细节」按钮（`g4_submenu.png`）；
- 点「查看实现细节」→ 实现细节页（按钮变「返回工具台」，`g5_detail.png`），再点切回工具台（`g6_back.png`），「取消」关闭（`g7_cancel.png`）；
- 点「查看实现细节」→ 实现细节页（按钮变「返回工具台」，`g5_detail.png`），再点切回工具台（`g6_back.png`），「取消」关闭（`g7_cancel.png`）；
- 世界 → 车手 →「PCM26」：面板 7 行 `当前车手：Carl-Frederik Bévort · 26 岁`、`车手 ID：15270`、`当前赛季：2030 年`、`年初年龄：22 岁`、`身高体重：184 cm · 85 kg`、`下赛季车队：Bahrain Victorious`、提示行；下方 4 个按钮显示正常（`g9_pcm26.png`）；
- 世界 → 车手 →「PCM26」：面板 7 行 `当前车手：Carl-Frederik Bévort · 26 岁`、`车手 ID：15270`、`当前赛季：2030 年`、`年初年龄：22 岁`、`身高体重：184 cm · 85 kg`、`下赛季车队：Bahrain Victorious`、提示行；下方 4 个按钮显示正常（`g9_pcm26.png`）；
- 全程 `Crash CyaScript` 0，无新增 ASSERT；退出后 29 个存档未变、180 个云存档文件 `changed=0 added=[] removed=[]`、`~mods` 还原为 `PCM26Challenge_P.pak` + `PCMAssets_P.pak`，实验包已移除。
- 全程 `Crash CyaScript` 0，无新增 ASSERT；退出后 29 个存档未变、180 个云存档文件 `changed=0 added=[] removed=[]`、`~mods` 还原为 `PCM26Challenge_P.pak` + `PCMAssets_P.pak`，实验包已移除。
- 调试记录：合同到期查库链的三种基对象尝试——`GLOBAL[10972]` 不崩溃但返回 0（`Join(DB,2821)`/`Join(DB,2318)` 均 0）；页面 `data[2]`、`GLOBAL[10973]`/`[10974]` 作 Join 基对象触发 `Crash CyaScript ... TabRiders.cnc(669)`；另 `sel` 帧 slot 4 不可用（`store(4)` 也会崩在同处）。最终面板第 3 行改为 `DateYMD_GetCurrentYear`（已验证 `2030`），合同到期留待后续。
- 调试记录：合同到期查库链的三种基对象尝试——`GLOBAL[10972]` 不崩溃但返回 0（`Join(DB,2821)`/`Join(DB,2318)` 均 0）；页面 `data[2]`、`GLOBAL[10973]`/`[10974]` 作 Join 基对象触发 `Crash CyaScript ... TabRiders.cnc(669)`；另 `sel` 帧 slot 4 不可用（`store(4)` 也会崩在同处）。最终面板第 3 行改为 `DateYMD_GetCurrentYear`（已验证 `2030`），合同到期留待后续。


### v0.6.0 生涯页子导航入口（`build/verify_runtime/native_entry_v06b_20270101/`）
### v0.6.0 生涯页子导航入口（`build/verify_runtime/native_entry_v06b_20270101/`）


- Steam 启动 → 载入 `Career_2` → 生涯主页：子导航栏「国家队」右侧出现第 6 个按钮「PCM26 实验」（`b3_load.png`）；
- Steam 启动 → 载入 `Career_2` → 生涯主页：子导航栏「国家队」右侧出现第 6 个按钮「PCM26 实验」（`b3_load.png`）；
- 点击「PCM26 实验」→ 直接弹出 PCM26 原生独立页（标题 `PCM26 原生独立页`、4 段自定义文案、`查看实现细节` 按钮、原生默认/取消/保存），`Crash CyaScript` 0（`b4_pcm26.png`）；
- 点击「PCM26 实验」→ 直接弹出 PCM26 原生独立页（标题 `PCM26 原生独立页`、4 段自定义文案、`查看实现细节` 按钮、原生默认/取消/保存），`Crash CyaScript` 0（`b4_pcm26.png`）；
- 点独立页内「查看实现细节」→ 切到实现细节页（按钮变「返回概览页」）；点「取消」关闭回到生涯主页（`b5_pagedetail.png`、`b6_cancel.png`）；
- 点独立页内「查看实现细节」→ 切到实现细节页（按钮变「返回概览页」）；点「取消」关闭回到生涯主页（`b5_pagedetail.png`、`b6_cancel.png`）；
- 原版子导航照常：点「设施」切到设施页（橙色选中）且「PCM26 实验」仍在栏中；再点「生涯主页」切回（`b7_facilities.png`、`b8_home.png`）；
- 原版子导航照常：点「设施」切到设施页（橙色选中）且「PCM26 实验」仍在栏中；再点「生涯主页」切回（`b7_facilities.png`、`b8_home.png`）；
- 日志无新增 ASSERT（仅启动期既有 `Gui_VM_Manager` 等断言不变）；
- 日志无新增 ASSERT（仅启动期既有 `Gui_VM_Manager` 等断言不变）；
- 退出后核对还原：29 个存档未变、180 个云存档文件 `changed=0 added=[] removed=[]`、`~mods` 还原为 `PCM26Challenge_P.pak`（`C8A59BB4…30593EB`）+ `PCMAssets_P.pak` 未动、实验包已移除。
- 退出后核对还原：29 个存档未变、180 个云存档文件 `changed=0 added=[] removed=[]`、`~mods` 还原为 `PCM26Challenge_P.pak`（`C8A59BB4…30593EB`）+ `PCMAssets_P.pak` 未动、实验包已移除。
- 调试记录：先前两次尝试（① `BuildComponentFromFile('header_SubMenuButton')` 动态克隆 + `MountComponent(Submenus)` + `MultiRes_MoveTo`，宿主分别试 `SystemBar` / `Submenus`）按钮都能显示，但 `SetButtonBehavior` 的界面未激活（无 hover、点击不进任何 `OnClickId`）；改为在覆写 XML 中声明 Widget（与 `PCM26_Entry` 同套路）后即可命中并点击。证据：`z6_subnav.png`（仅显示、不可点）→ `b4_pcm26.png`（可用）。
- 调试记录：先前两次尝试（① `BuildComponentFromFile('header_SubMenuButton')` 动态克隆 + `MountComponent(Submenus)` + `MultiRes_MoveTo`，宿主分别试 `SystemBar` / `Submenus`）按钮都能显示，但 `SetButtonBehavior` 的界面未激活（无 hover、点击不进任何 `OnClickId`）；改为在覆写 XML 中声明 Widget（与 `PCM26_Entry` 同套路）后即可命中并点击。证据：`z6_subnav.png`（仅显示、不可点）→ `b4_pcm26.png`（可用）。


### v0.5.0 动态字段 + 按钮联动 + 独立页交互（`build/verify_runtime/rider_tab_v05_20270101/`）
### v0.5.0 动态字段 + 按钮联动 + 独立页交互（`build/verify_runtime/rider_tab_v05_20270101/`）


- Steam 启动 → 载入 `Career_2` → 世界 → 车手 → 点「PCM26」：面板显示 `当前车手：Carl-Frederik Bévort · 26 岁`、`车手 ID：15270`、`年初年龄：22 岁`、`下赛季车队：Bahrain Victorious`、提示行，下方 4 个原生按钮 `查看实现说明` / `打开提议标签` / `返回概览标签` / `打开独立页` 全部显示正常（`y5_pcm26.png`）；
- Steam 启动 → 载入 `Career_2` → 世界 → 车手 → 点「PCM26」：面板显示 `当前车手：Carl-Frederik Bévort · 26 岁`、`车手 ID：15270`、`年初年龄：22 岁`、`下赛季车队：Bahrain Victorious`、提示行，下方 4 个原生按钮 `查看实现说明` / `打开提议标签` / `返回概览标签` / `打开独立页` 全部显示正常（`y5_pcm26.png`）；
- 点按钮 77 → 切到说明页（5 行实现说明，按钮变「查看车手数据」），再点切回车手页（`y6_info.png`、`y7_backrider.png`）；
- 点按钮 77 → 切到说明页（5 行实现说明，按钮变「查看车手数据」），再点切回车手页（`y6_info.png`、`y7_backrider.png`）；
- 点按钮 78 → 原版「提议」标签被选中并显示原版合同提议内容（`y8_tab7.png`）；再点「PCM26」→ 点按钮 79 → 原版「概览」标签被选中并显示原版概览（`y10_tab0.png`）；
- 点按钮 78 → 原版「提议」标签被选中并显示原版合同提议内容（`y8_tab7.png`）；再点「PCM26」→ 点按钮 79 → 原版「概览」标签被选中并显示原版概览（`y10_tab0.png`）；
- 点按钮 80 → 直接弹出 PCM26 原生独立页（标题 `PCM26 原生独立页`、4 段自定义文案、`查看实现细节` 按钮、原生默认/取消/保存），点独立页按钮 → 切到实现细节页（4 段说明 + 按钮变「返回概览页」），再点切回概览（`y12_dialbox.png`、`y13_pagedetail.png`、`y14_pageover.png`）；点「取消」关闭回到车手 PCM26 面板（`y15_cancel.png`）；
- 点按钮 80 → 直接弹出 PCM26 原生独立页（标题 `PCM26 原生独立页`、4 段自定义文案、`查看实现细节` 按钮、原生默认/取消/保存），点独立页按钮 → 切到实现细节页（4 段说明 + 按钮变「返回概览页」），再点切回概览（`y12_dialbox.png`、`y13_pagedetail.png`、`y14_pageover.png`）；点「取消」关闭回到车手 PCM26 面板（`y15_cancel.png`）；
- 全程日志 `Crash CyaScript` 计数 0，无新增 ASSERT（启动期既有 `Gui_VM_Manager` 断言不变）；
- 全程日志 `Crash CyaScript` 计数 0，无新增 ASSERT（启动期既有 `Gui_VM_Manager` 断言不变）；
- 退出后核对还原：29 个存档未变、180 个云存档文件 `changed=0 added=[] removed=[]`、`~mods` 还原为 `PCM26Challenge_P.pak`（`C8A59BB4…30593EB`）+ `PCMAssets_P.pak` 未动、实验包已移除。
- 退出后核对还原：29 个存档未变、180 个云存档文件 `changed=0 added=[] removed=[]`、`~mods` 还原为 `PCM26Challenge_P.pak`（`C8A59BB4…30593EB`）+ `PCMAssets_P.pak` 未动、实验包已移除。


### v0.4.0 动态车手数据 + 面板按钮（`build/verify_runtime/rider_tab_v04_20270101/`）
### v0.4.0 动态车手数据 + 面板按钮（`build/verify_runtime/rider_tab_v04_20270101/`）


- 面板显示 `Carl-Frederik Bévort · 26 岁`、`车手 ID:15270`、提示行与按钮「查看实现说明」；点击切说明页 / 再点切回（`v6_pcm26.png`、`v7_btn1.png`、`v8_btn2.png`）；
- 面板显示 `Carl-Frederik Bévort · 26 岁`、`车手 ID:15270`、提示行与按钮「查看实现说明」；点击切说明页 / 再点切回（`v6_pcm26.png`、`v7_btn1.png`、`v8_btn2.png`）；
- 切左侧车手 Borgo Alessandro → 自动重绘 `Alessandro Borgo · 25 岁`、`ID 10120`（`v9_borgo.png`）；
- 切左侧车手 Borgo Alessandro → 自动重绘 `Alessandro Borgo · 25 岁`、`ID 10120`（`v9_borgo.png`）；
- 切「概览」再回、切「车队」子页再回（页面重建）后 9 个标签不重复且按钮仍可用（`v11_pcm26_again.png`、`v13_riders_back.png`、`v15_btn_rebuilt.png`）；`Crash CyaScript` 0；存档与 `~mods` 按 SHA-256 还原。
- 切「概览」再回、切「车队」子页再回（页面重建）后 9 个标签不重复且按钮仍可用（`v11_pcm26_again.png`、`v13_riders_back.png`、`v15_btn_rebuilt.png`）；`Crash CyaScript` 0；存档与 `~mods` 按 SHA-256 还原。


### v0.3.0 车手资料页扩展标签（`build/verify_runtime/rider_tab_20270101/`）
### v0.3.0 车手资料页扩展标签（`build/verify_runtime/rider_tab_20270101/`）


- 标签行出现 9 个标签（原版 8 + 行尾「PCM26」），点击显示自建面板；切回「概览」「最佳成绩」原版正常；换车手、切「车队」子页重建后仍 9 个不重复（`n4_globe.png`、`r2_pcm26.png`、`r6_pcm26_third.png`、`r10_pcm26_after_rebuild.png`）；
- 标签行出现 9 个标签（原版 8 + 行尾「PCM26」），点击显示自建面板；切回「概览」「最佳成绩」原版正常；换车手、切「车队」子页重建后仍 9 个不重复（`n4_globe.png`、`r2_pcm26.png`、`r6_pcm26_third.png`、`r10_pcm26_after_rebuild.png`）；
- 调试记录：初版 select 钩子直接 `val(1)` 当 `this` 去 `GetData` → `Crash CyaScript ... TabRiders.cnc(669)`，改为先 `GetThis` 再 `GetData` 后通过。
- 调试记录：初版 select 钩子直接 `val(1)` 当 `this` 去 `GetData` → `Crash CyaScript ... TabRiders.cnc(669)`，改为先 `GetThis` 再 `GetData` 后通过。


### v0.2.0 独立入口（`build/verify_runtime/native_menu_20270101/`）
### v0.2.0 独立入口（`build/verify_runtime/native_menu_20270101/`）


- 经理模式选择车队页顶部系统栏出现第 6 个按钮，点击打开原生独立页（`DisplayDialBox(32766)`），取消可关闭并重复打开；原版设置按钮仍打开原版设置页（`DisplayDialBox(7)`）；存档与 `~mods` 按 SHA-256 还原。
- 经理模式选择车队页顶部系统栏出现第 6 个按钮，点击打开原生独立页（`DisplayDialBox(32766)`），取消可关闭并重复打开；原版设置按钮仍打开原版设置页（`DisplayDialBox(7)`）；存档与 `~mods` 按 SHA-256 还原。


## 安装注意（自行尝试时）
## 安装注意（自行尝试时）


- 只适用 Steam Build **27476508**；构建器会校验原版 Chk 哈希，不符直接失败。
- 只适用 Steam Build **27476508**；构建器会校验原版 Chk 哈希，不符直接失败。
- `PCM26Super_P.pak` 与 `nego-mod` / `challenge-mod` 的独立 pak 互斥，安装前请先移走冲突 pak 并备份存档与 `~mods`。
- `PCM26Super_P.pak` 与 `nego-mod` / `challenge-mod` 的独立 pak 互斥，安装前请先移走冲突 pak 并备份存档与 `~mods`。
- 本模块会覆写系统栏 XML（所有使用 `header_System` 的页面）、生涯页头部 XML（所有使用 `header-career-procyclist` 的生涯子页）、多人头部 XML（`header-multiplayer`）与合同面板 XML（`sp_career_world_riders_contract`），并占用 click id 5、77–83、dialbox 32766、车手资料页标签索引 8、`OptionMenu_OnClickId` 的 mode 2、`System_CM5_OnDayTurn` 的 `0x21AF24` 窗口、`GAM_procyclist_data` 中 `PCM26_` 前缀键（`PCM26_dayturn_count`、`PCM26_nego_rep`、`PCM26_nego_cd_<riderId>`）；与其他修改这些页面/XML 或分派的 Mod 可能冲突。
- 本模块会覆写系统栏 XML（所有使用 `header_System` 的页面）、生涯页头部 XML（所有使用 `header-career-procyclist` 的生涯子页）、多人头部 XML（`header-multiplayer`）与合同面板 XML（`sp_career_world_riders_contract`），并占用 click id 5、77–83、dialbox 32766、车手资料页标签索引 8、`OptionMenu_OnClickId` 的 mode 2、`System_CM5_OnDayTurn` 的 `0x21AF24` 窗口、`GAM_procyclist_data` 中 `PCM26_` 前缀键（`PCM26_dayturn_count`、`PCM26_nego_rep`、`PCM26_nego_cd_<riderId>`）；与其他修改这些页面/XML 或分派的 Mod 可能冲突。
- 仅实验用途，不建议覆盖正式使用的 Mod 包。
- 仅实验用途，不建议覆盖正式使用的 Mod 包。


## 已知限制与下一步
## 已知限制与下一步


- 车手面板 7 行：当前车手 / 车手 ID / 当前赛季 / 年初年龄 / 身高体重 / 下赛季车队 / 提示；**合同到期未取到**（`0x9FAA2` 返回 0；TopPanel 的 `data[2]` 基对象从页面不可达——`GetData(data[8])` 崩、页面 `data[2]` 为 0），原生合同标签页显示 2033；国籍、能力值等字段未做。
- 车手面板 7 行：当前车手 / 车手 ID / 当前赛季 / 年初年龄 / 身高体重 / 下赛季车队 / 提示；**合同到期未取到**（`0x9FAA2` 返回 0；TopPanel 的 `data[2]` 基对象从页面不可达——`GetData(data[8])` 崩、页面 `data[2]` 为 0），原生合同标签页显示 2033；国籍、能力值等字段未做。
- 部分中文标点在游戏字体下显示为占位符（按钮已改短文案规避；独立页细节文案仍有个别生僻字显示欠佳）。
- 部分中文标点在游戏字体下显示为占位符（按钮已改短文案规避；独立页细节文案仍有个别生僻字显示欠佳）。
- 独立页共 2 页（工具台 / 实现细节）6 个按钮（1 切换 + 5 跳转）；原版「默认/取消/保存」按钮行为保持原样（取消关闭）。跳转目标仅覆盖生涯五个子页（生涯主页 / 设施 / 赞助商 / 财务 / 国家队）。
- 独立页共 2 页（工具台 / 实现细节）6 个按钮（1 切换 + 5 跳转）；原版「默认/取消/保存」按钮行为保持原样（取消关闭）。跳转目标仅覆盖生涯五个子页（生涯主页 / 设施 / 赞助商 / 财务 / 国家队）。
- 「PCM26 实验」子导航按钮在 `header-career-procyclist` 与 `header-multiplayer` 出现；`header-default` 只在系统栏提供 `PCM26_Entry`（未加子导航按钮）。
- 「PCM26 实验」子导航按钮在 `header-career-procyclist` 与 `header-multiplayer` 出现；`header-default` 只在系统栏提供 `PCM26_Entry`（未加子导航按钮）。
- 非生涯上下文（多人 / 主菜单等）打开工具台：队伍显示「未进入生涯模式」、余额显示「—」；`DateYMD_GetCurrent*` 仍可调用。多人/锦标赛页入口点击按用户要求未继续回归。
- 非生涯上下文（多人 / 主菜单等）打开工具台：队伍显示「未进入生涯模式」、余额显示「—」；`DateYMD_GetCurrent*` 仍可调用。多人/锦标赛页入口点击按用户要求未继续回归。
- **续约谈判桌 + 落盘签约 + 防重复签约（v0.9.0 → v0.9.2，均已实机验证）**：成交后可一键签约落盘（写 `0xAFF` 报价行 → `SetOfferStatus 5→4` 原生 `SignContract`），退出重载后原版合同面板显示「我们已经签订了下赛季的合同。」（16500/2 年/重要车手/到期 2032）；v0.9.2 在 `contract_nego_click` 入口拦截 `0xA03==4` 的已签约车手：点「PCM26 还价」后按钮文案变「该车手已签约」且不重开谈判桌（v0.10.0 会话内实机回归通过，`k8_blocked.png`）。**未做**：原版面板的「谈判进行中」计数与顶部摘要不随自定义流程刷新；`EXT 801 GetCyclistContractWishes` 在页面构建期调用会 `Crash CyaScript`（已弃用）。
- **续约谈判桌 + 落盘签约 + 防重复签约（v0.9.0 → v0.9.2，均已实机验证）**：成交后可一键签约落盘（写 `0xAFF` 报价行 → `SetOfferStatus 5→4` 原生 `SignContract`），退出重载后原版合同面板显示「我们已经签订了下赛季的合同。」（16500/2 年/重要车手/到期 2032）；v0.9.2 在 `contract_nego_click` 入口拦截 `0xA03==4` 的已签约车手：点「PCM26 还价」后按钮文案变「该车手已签约」且不重开谈判桌（v0.10.0 会话内实机回归通过，`k8_blocked.png`）。**未做**：原版面板的「谈判进行中」计数与顶部摘要不随自定义流程刷新；`EXT 801 GetCyclistContractWishes` 在页面构建期调用会 `Crash CyaScript`（已弃用）。
- **谈判信誉与冷却 + 谈判状态行（v0.11.0 → v0.12.0，均已实机验证）**：谈崩 → 信誉 −1 + 该车手冷却 21 天；签约落盘 → 信誉 +1（钳制 −3..+3）；开桌时冷却拦截（按钮「谈判冷却中」+ 不弹桌）；信誉修正诚意回合（±2，最终 1..5）；车手 PCM26 标签第 8 行显示本车手「可谈判 / 冷却中 · 至 年-月-日 · 信誉 N」。**未做**：信誉边界（±3）与冷却到期放行未实机跑到（逻辑为单次整数比较与钳制分支，由单测与代码路径覆盖）；冷却只拦我们的「PCM26 还价」入口，原版「报价」按钮不受影响；原版面板的「谈判进行中」计数与顶部摘要不随自定义流程刷新；`EXT 801 GetCyclistContractWishes` 在页面构建期调用会 `Crash CyaScript`（已弃用）。**按钮动态串**：`_Button0` 的 `ReplaceLocalizationTag` 不渲染运行时拼接串（显示「???…」），按钮文案只能用静态槽；Caption 无此限制（第 8 行即为动态串）。
- **谈判账本 + 原生报价行同步（v0.14.0，已实机验证）**：谈崩/成交同时维护 `PCM26_nego_rep`（球队信誉）、`PCM26_rel_<riderId>`（车手关系）、`PCM26_nego_deals` / `PCM26_nego_busts`（累计账本）；开桌诚意修正叠加关系；提交报价时同步原生 `0xA0C` 耐心（+1）与 `0xA03` 状态（接受 5 / 破裂 8），原版提议面板能显示「下赛季之前，我不想再与你讨论签约事宜。」，部分解决旧限制「原版面板不刷新」。**未做**：关系/信誉边界（±3）与冷却到期放行未在实机跑到；原版「谈判进行中」顶部计数未逐项核对；`0xA0C` 与原生 `OnPropose` 交替使用的混合场景未验（目前完全由我方入口写入）。
- **自有持久化 + 日推进事件钩子（v0.10.0，实机闭环成立）**：字段 `PCM26_dayturn_count` 存入 `GAM_procyclist_data`，跨会话读回已验证（0→1→退出→重载读 1→2→退出）；`day_turn_persist` 钩子挂在 `System_CM5_OnDayTurn` 的 `EXT 915` 之后 / `SaveDatabase` 之前，但本会话的「下一天」走的是多日批量路径，未在单日推进里直接观察到 +1 触发；`PCM26_` 前缀之外的键名未占用，`GAM_procyclist_data` 中其他原生/Mod 行不受影响（只按 `PCM26_` 键名查改自己的行）。当前字段登记：`PCM26_dayturn_count`、`PCM26_nego_rep`、`PCM26_nego_cd_<riderId>`。
- **自有持久化 + 日推进事件钩子（v0.10.0，实机闭环成立）**：字段 `PCM26_dayturn_count` 存入 `GAM_procyclist_data`，跨会话读回已验证（0→1→退出→重载读 1→2→退出）；`day_turn_persist` 钩子挂在 `System_CM5_OnDayTurn` 的 `EXT 915` 之后 / `SaveDatabase` 之前，但本会话的「下一天」走的是多日批量路径，未在单日推进里直接观察到 +1 触发；`PCM26_` 前缀之外的键名未占用，`GAM_procyclist_data` 中其他原生/Mod 行不受影响（只按 `PCM26_` 键名查改自己的行）。当前字段登记：`PCM26_dayturn_count`、`PCM26_nego_rep`、`PCM26_nego_cd_<riderId>`。
- **下一步候选（未做）**：
- **下一步候选（未做）**：
  - **机制② 青训 U23 看板**：数据读取已验证（v0.13.0 五维 + 潜力 `Join_iGet/Join_fGet` 实机通过；`fkIDteam=0xB04`、`gene_i_birthdate=0xB07` 已有证据，见 `notes.md` §20.3/§21）；**仍缺「本队车手枚举」**：`DYN_cyclist` 10275 行且 ID 稀疏（离线核对：ID 1..34 亿、非连续），不能按 id 扫；`GetMySeasonTeamId(0x8AA91)` 返回 265 ≠ `fkIDteam`=13（离线核对），需找映射或原生名单接口（`GameManager_GetNumRidersInTeam 1001` argc=2 只有计数；`Join_GetRow 233`/`Table_GetRow 288` 语义未证）；`value_f_current_ability` 列号未找到（不猜）；
  - **机制② 青训 U23 看板**：数据读取已验证（v0.13.0 五维 + 潜力 `Join_iGet/Join_fGet` 实机通过；`fkIDteam=0xB04`、`gene_i_birthdate=0xB07` 已有证据，见 `notes.md` §20.3/§21）；**仍缺「本队车手枚举」**：`DYN_cyclist` 10275 行且 ID 稀疏（离线核对：ID 1..34 亿、非连续），不能按 id 扫；`GetMySeasonTeamId(0x8AA91)` 返回 265 ≠ `fkIDteam`=13（离线核对），需找映射或原生名单接口（`GameManager_GetNumRidersInTeam 1001` argc=2 只有计数；`Join_GetRow 233`/`Table_GetRow 288` 语义未证）；`value_f_current_ability` 列号未找到（不猜）；
  - **信誉扩展**：按车手/角色分档信誉、信誉自然衰减（需日推进钩子可靠触发）；
  - **信誉扩展**：按车手/角色分档信誉、信誉自然衰减（需日推进钩子可靠触发）；
  - **更多事件钩子**：月度推进、开季、训练结算、转会窗、球探回合等原生函数入口挂 wrap 钩子，作为自有机制的触发点；先补单日推进（`day_turn_persist` 已就位）批量路径的触发确认；
  - **更多事件钩子**：月度推进、开季、训练结算、转会窗、球探回合等原生函数入口挂 wrap 钩子，作为自有机制的触发点；先补单日推进（`day_turn_persist` 已就位）批量路径的触发确认；
  - 续约谈判加固：status=4 的重复签约拦截（已完成：`Join_iFind` + `Join_iGet(0xA03)==4` 时把按钮变「该车手已签约」）；
  - 续约谈判加固：status=4 的重复签约拦截（已完成：`Join_iFind` + `Join_iGet(0xA03)==4` 时把按钮变「该车手已签约」）；
  - 合同到期：找 `TabRiders_TopPanel` 真正被投递 `SetRiderId` 的入口/组件（或原生读 caption 文本 API）再补第 8 行；
  - 合同到期：找 `TabRiders_TopPanel` 真正被投递 `SetRiderId` 的入口/组件（或原生读 caption 文本 API）再补第 8 行；
  - 工具台加第 6 个跳转（转会 / 车手搜索 / 训练营等，槽位 12262/12272/12266 已在 `NewSubPage` 表确认）；
  - 工具台加第 6 个跳转（转会 / 车手搜索 / 训练营等，槽位 12262/12272/12266 已在 `NewSubPage` 表确认）；
  - 给自建面板注册独立脚本类，让原版按名路由 `OnSetRiderId` 等消息（需验证新增函数头能否被按名解析）。
  - 给自建面板注册独立脚本类，让原版按名路由 `OnSetRiderId` 等消息（需验证新增函数头能否被按名解析）。

