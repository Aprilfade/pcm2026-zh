# PCM26 研究增补 · 2027-01-01 尾段（12:50–21:20，W 路之外的文档整合）

> 配套：`docs/RESEARCH_DIGEST_20270101.md`（W 路 4,939 篇，17:26 停机终态）、`docs/NATIVE_RESEARCH_DIGEST.md` §18（§18.5 为 W17–W20 首批）。
> 范围：12:50 之后**不在 W 路**里、此前没读过的文档，逐篇读完并按主题重组：`docs/NATIVE_TRAINING_WRITE.md`、`docs/NATIVE_RIDER_EDIT.md`、`docs/SUPERMOD_NEXT_MODULES.md`、`build/research_notes/2027-01-01_谈薪参考_只读实机验收.md`、`mod-dev/notes/{waika,skill,native-ui}/{plan,notes,handoff}.md`（`coach`/`training` 两目录为 33–94 B 空壳，无内容）。
> 性质：二次整理，不替代原文；每条保留原文的 `[直接]`/`[强推断]`/`[未解决]` 等级与关键词（地址/列号/EXT 号）。
> 环境事实（先记）：农场 16:55 起 DRAIN、17:26 起 API 永久停用全面停车（`DRAIN×2`、`cap=1`），W 路归档 **4,939 篇**（16:45 的 4,887 之后只增 52 篇：`point` +48 / `fnpts` +4，无新类型）；`mod-dev/` 成为新的 Mod 开发区（隔离副本 + `dev_stage.py` 分阶段会话），本文件 2.1/2.4–2.6 的 0-recon 都出自那里。

## 1. 总览

| 主题 | 一句话结论 | 状态 | 原文 |
|---|---|---|---|
| 谈薪参考（nego 只读增强） | EXT 990 薪资诉求 + EXT 1096 年预算 显示在谈判页；实机通过 | **已实现+实机**（`--salary-reference` 包 sha `fe1a95a7…`） | `build/research_notes/2027-01-01_谈薪参考_只读实机验收.md` |
| rider_edit（属性编辑 opt-in） | 写 `DYN_cyclist` 5 对 charac/limit 列，键 `IDcyclist`（强推断），异值才写+DB_SYNC | 已实现（9 项单测）；**待实机**（行键、刷新） | `docs/NATIVE_RIDER_EDIT.md` |
| 训练排程写入取证 | 6 个 EXT（1297–1302）与 `0xDA08` 存储/编解码已定位；**直写列会被旧向量覆盖（强推断）**，不做写入 | 结论性否定，只留笔记 | `docs/NATIVE_TRAINING_WRITE.md` |
| 外卡追踪 `waika`（Top2） | `DYN_team_race` 0x2D01/02/03(3=保留,6=排除)/04；仪表盘入口可静态到；双键唯一匹配才显示 | 0-recon（未实现）；下一步先验 `0x2ADC` 句柄/索引与显示容量 | `mod-dev/notes/waika/` |
| 技能预览 `skill`（Top3） | 1276 参数=技能标识、返回等级（强推断，槽 0x4E4 证据最强）；行键 0xDA01↔IDcyclist 未解决 | 0-recon；只保留原生 PComp，暂不做等级 | `mod-dev/notes/skill/` |
| 原生 UI `native-ui` | **强推断**可在无障碍选项页用 VM 多挂一行 `_TitleOption`（复用原版模板+挂载，不改 DLL）；独立窗口/新页面未证 | 0-recon；已起 1-impl 会话（21:14，未验收） | `mod-dev/notes/native-ui/` |
| 候选机制清单 | 9 个候选 + Top3（谈薪/外卡/技能）；7 模块已接入（challenge/nego/config_tweak/skill_assist/training_assist/rider_radar/rider_edit） | 文档 | `docs/SUPERMOD_NEXT_MODULES.md` |

## 2. 逐主题要点

### 2.1 谈薪参考（唯一实机新增功能）

- `[直接]` 调用点：`NewProCyclist_FicheContract` 的 `0x41EC0D` 调 `GetMyProCyclist 0x8AABF`，`0x41EC14`（文件 `0x50FF94`）`0fde0300000100` = EXT 990(1)；`BilanFinance_CreateFinanceGraph` 的 `0x2C5946→0x8AA91(内调 EXT 1053 0x8AAA7)`、`0x2C594D` 压 1 调 `1239 AddYear`、`0x2C5964`（文件 `0x3B6CE4`）`0f480400000200` = EXT 1096(2)，顺序=车队、YMD；另两处 `0x2BD1A2`、`0x3A11F3`。
- `[直接]` 实现：`nego` 的 `build_full_blocks/start` 从 `frame[2][0]` 取 `K_RIDER`，用 990 读入 `K_WDEM`；`emit_show_team`/`emit_show_salary` 拼参考文本；`supermod/build_super.py --salary-reference` 显式开关。pak `build/super-salary-20270101/PCM26Super_P.pak` sha256 `fe1a95a7fd6103dd25b37d30d97b33a49b90164ba15df9bb814f8f7fbc3ee690`；69 tests / 197 tests OK。
- `[直接]` 实机两轮（`night_salary_20270101`、`night_salary_resume_20270101`）：现合同 316500 €/月、原生合同页 247000 €；Decathlon 诉求 247000 / 年预算 11026000，UAE 诉求 247000 / 年预算 16285000；恢复草稿报价 400000/车队月薪 340000/耐心 40/兴趣 110；存档 29/29 还原。
- `[强推断]` 990 返回的是「月薪量级」，不是签约底价；1096 年预算 ≠ 剩余工资额度（实现按当前日期 1234() 传，未照抄财政图里的 +1 年）。
- `[未解决]` 个人模式菜单未找到财政页 → 财政页/跨年未实机；退出期 `IsValidComponent` 断言仍待定性；两轮都出现进入概览时的 DIRTY FIX / IconTourBehavior 断言（谈判阶段无新断言）。
- `[强推断]` 坑：游戏退出自动保存会改 `DYN_cyclist` 能力字段（5159 平路 90→85；早期 `.after` 也是 85，疑载入期限制，未隔离）。

### 2.2 rider_edit（车手属性编辑，opt-in）

- `[直接]` 表 `DYN_cyclist`（SETTABLE 3071，VA `0x18013E62B` / RVA `0x13E62B`；`build/schemamap_full.json` 比 `schemamap.txt:71` 全）；表选择器 `global[0x377]=0x0BFF`。
- `[直接]` 5 对列选择器：`charac_i_plain 0xB22`/`limit_i_plain 0xB24`、`mountain 0xB25/0xB27`、`timetrial 0xB2E/0xB30`、`sprint 0xB34/0xB36`、`hill 0xB43/0xB45`（十进制 2850/2852/2853/2855/2862/2864/2868/2870/2883/2885）；`value_f_potentiel 0xBA1` 是浮点列不进白名单；0..85 是模块输入限制（不证明 VM 截断）。
- `[直接]` 行键：`global[0x282]=(2,1)`；平路读 VM `0x8D557`（`g[0x394]=0xB22`，Join/2，`0x8D579` 调 `0fef0000000300`=Join_iGet）；同表原写 VM `0x27E929`（`g[0x2ADE]`、`g[0x37C]=0xB04`、`0x27E95D: 0ff60000000400` 4 参 Join）——Phase156 记录 4 参为 Join/行模式/行参数/整数值。
- `[强推断]` 行参数 = `IDcyclist`（`K_RIDER` 读 `0xB04`）；`cjoin` 已按列 Join，无须再 Join 表。
- `[直接]` 同步：VM `0x24DFA9` 为 `0fb10000000100`（`g[0x2ADE]` 后 `01`）；批写后 `db_sync`（`supermod/services.py:112`），仅差异才写。
- `[未解决]` 空列或行 -1 会跳过写、外层返回值不表示成功；仪表盘 `this` 未必是车手资料页 → 不发 `SetRiderId`（Chk 串 `0xA4B`）；资料页即时刷新未证（假设重开会重读）；实机未做。
- 实现：`supermod/modules/rider_edit.py` 仅显式选用；`rider_edit.json` 单对象或数组，`rider_id` 正整数且唯一，未配置列不写，`enabled:0` 跳过。

### 2.3 训练排程写入取证（`docs/NATIVE_TRAINING_WRITE.md`，结论=不做写入）

- `[直接]` 列：`DYN_procyclist` 表 `0xDAFF`、`value_bitfield_training 0xDA08`。
- `[直接]` 6 个 EXT（包装器 RVA）：1297 `eGetProcyclistTrainingBlock(日期)` (ED050，1×6，VM 例 33245C)、1298 `iGetProcyclistTrainingBlockNbTimeSlot(日期)` (ED250，1×2，3326BE)、1299 `eGetProcyclistTrainingTimeSlot(日期,槽下标)` (ED530，2×3，332776)、1300 `eGetProcyclistTrainingCopyTimeSlot(块类型,槽下标)` (ED800，2×2，41BA2F；**首参不是日期**)、1301 `SetProcyclistTrainingBlock(日期,块类型)` (EDA40，2×2，4149B2/416570)、1302 `SetProcyclistTrainingTimeSlot(日期,槽下标,槽值)` (EDD30，3×2，41C6B8/41D1BF)。
- `[直接]` 值域检查：块 0..4（EDBE6）、槽值 0..12（EDEA5）、日期 YMD（EDACA CheckDate，EDAD3 拆年月日）；`SetBlock 461BE0`、`SetTimeSlot` 写字节。
- `[直接]` 存储两端：读 = `Training::NotifyLoadGame 459E48`（限模式 2，取常量池 `DA08` → `45A05E Access` → `GetStringData` → `DecodeTraining 463740`，是 `DecodeTraining` 唯一 E8 直调）；写 = `Training::NotifySaveDbServer 45A11A` → `Save 461460` → `EncodeTraining 4642A0` → `46156A Access` → `461585 SetStringData`。`globals[4AB]=(2,DA08)` 但代码无读取该 global。
- `[强推断]` **Dashboard 直接改 `0xDA08` 会在下次保存被内存旧向量覆盖**：Compute/Clear（`0x1F5630/0x1F5D20`）不调 DecodeTraining；VM 410000–41FFFF 无 EXT 177 同步。
- `[未解决]` 训练编辑是否必须显式同步、`DYN_procyclist` 主键列名、周范围/首组日期校验、拒绝时如何避免半写；未闭合前不注册规划器。

### 2.4 外卡追踪 `waika`（0-recon，Top2 候选；未实现）

- `[直接]` 表 `DYN_team_race`：表 `0x2DFF`、ID `0x2D00`；列 `fkIDteam 0x2D01`(g `0x5C1`)、`fkIDrace 0x2D02`(`0x5C2`)、`fkIDinvitation_state 0x2D03`(`0x5C3`)、`gene_ilist_roster 0x2D04`(`0x5C5`)；历史 DLL RVA `0x149ECC / 0x149F24 / 0x149F7C / 0x14A02C`（CheckColumn 0x139110）。
- `[直接]` 原生日历读法：`Main_Page_Team_Calendar_FillNewStateTable 0x34051F–0x34053F` 用 `0x5C1` Join + `GetMySeasonTeamId()` → EXT 276；同式 `CreateFilteredRaceSubset 0x340D13–0x340D33`；辅助 `0x8AA91` 于 `0x8AAA7` 调 `0f1d0400000000` = EXT 1053 `GetHumanTeam()`。`CustomFieldPageTeamBestRank_Select 0xE462F/0xE4674` 用 `0x5C1/0x5C2`、同 `0x2ADC`、ref=1、frame4 行键。`iGetInvitationState 0x342C28` 分支，假支 `0x342C7B–0x342CA6` 用 `0x2ADC`+`0x5C3`+218(2)+ref=1+frame0+239(3)。
- `[直接]` **句柄坑**：`InitDatabases 0x21363C/0x213653` 分别从 frame1/2 写 `0x2ADE`/`0x2ADC`；共享 `vm.cjoin` 固定 `0x2ADE`，原生日历两键读用 `0x2ADC` —— 两者来源不同，不能互换。
- `[直接]` `FindTeamRaceKey 0x8B336`：`0x8B356` 用 `0x2ADC` 建子集，`0x8B458–0x8B4BB` 赛事、车队双条件，`0x8B4FC` 行数 0 → -1；`0x8B557–0x8B5C8` 非 1 报 `too many rows for query...`（运行时行为未核）。
- `[直接]` 值：3 保留资格、6 排除参赛（M33-0006 记录写 3/写 6 为直接；中文释义属强推断）；`native 写 6 还清空 0x2D04` —— 单改状态不等价。
- `[直接]` 仪表盘入口：`0x3330F8` = `4aaf380000`；`0x33311D` BuildComponentFromFile(`sp_career_dashboard`)、`0x33315C` SetInterface、`0x33317B` SetData；`0x3332D6` 调 EXT 1663 存 frame2；`0x3332F4/0x333409` 比较 `global 0x1E13`（=1）→ 真支 Squad/Planner（`0x333342/0x333457`），假支 ProcyclistPalmares/ProcyclistTraining（`0x333392/0x3334A7`）；`FireDoAction 0x8812F` 同判据（`STA_gamemode_Career` 0x88185 / `STA_gamemode_ProCyclist` 0x881E4）；`IsInProCyclistSoloMode 0x92E8E` 比较 `0x1E12`(2)。
- `[未解决]` 入口早于原版模式查询，个人模式是否到达/返回值可靠；`0x2ADC` 上 ref=0 的跨列索引对齐与错误返回；显示容量（单框是否装得下全量）、弹框互斥、赛名映射（需另证赛事键→本地化名）。
- 方案要点：只读；先验 `0x2ADC` 句柄上的双键匹配（ref=1 行键），无唯一匹配即整次放弃；`emit_open_box` 示例；模块名 `waika`，挂 `on_dashboard` wrap（`0x3330F8`），默认不随 `--module all` 装。

### 2.5 技能预览 `skill`（0-recon，Top3 候选；未实现）

- `[直接]` EXT 1271 共 5 处调用（均 `0ff70400000000`）：`PageFooter_OnSkillUpdate 0x3E9F1C`、`ProCyclist_SkillTree_Refresh 0x42E8EE`、`ClickId 0x42F172`、`Skill_SetSkillButtonState 0x43032B / 0x43040D`。
- `[直接]` 原生余额显示：技能树 `Refresh 0x42E8B0`，`0x42E8EE` 读 1271 → frame2；`0x42E959` 取它、`0x42E962 itoa`、`0x42E969 ReplaceLocalizationTag 332(3)` 写 `SkillPointsValue_Tag`；`0x42E797` 建页与 `0x42F1C4` ClickId 也有调 Refresh(1) 的分支。
- `[直接]` **候选钩子 `0x42E971` = `484d000000`（5 字节）**，在原生 pop 之后、下一条 `0x42E976`；若用 7 字节 EXT 窗口切片替换会缩短代码（`core.py` 的 wrap 应取 5 字节行号指令）。
- `[直接]` EXT 1276 共 15 处（`0ffc0400000100`），前一条均为 glob；7 个槽初值与资源串：`0x4E4=1 icon-fitness`、`0x4E3=2 icon-mentalstrength`、`0x4E1=4 icon-charisma`、`0x4DC=9 icon-observation`、`0x4DB=11 icon-technic`、`0x4DA=12 icon-stealth`、`0x4D9=13 icon-superlead`；训练页 `0x41969E` 用 1276(槽 `0x4E4`) 后接 `SkillLevelValue_Tag` 显示；`SetMaterialFromSkill 0x4306A1` 同槽比较（`0x4306D8` 等）。
- `[强推断]` 1276 参数 = 技能标识、返回等级（槽 `0x4E4` 证据最强）；图标串只是资源标识。
- `[直接]` 表：`0xDAFF SetTable DYN_procyclist`、`0xDA01 CheckColumn value_i_pcomp`（DLL RVA 0x14386F）；`globals[0x4A9]` 初值 `0xDA01`，但未见直接读该槽的指令。
- `[未解决]` `0xDA01` 行键与 `IDcyclist` 的关联（禁止猜 0/1/首行/车手 ID）；7 槽→命名行（`0xD700 IDskilltree` / `0xD70C gene_strID_skill_name` → Localize）逐项对应；1270(加/减点)/1275(购买) 语义与双扣风险（禁用）。

### 2.6 原生 UI `native-ui`（0-recon；结论=最强路线是 b1+d 混合）

- `[强推断]` **可在现有选项页用 VM 多挂一行原生控件**：`_TitleOption` 模板 + `BuildComponentFromFile`/`NewComponent`/`MountComponent` 原版先例齐全，首选无障碍选项页（有完整标题行先例），预计不改 DLL。
- `[直接]` 调用链（VM / 文件偏移）：`NewDialbox 43481A` → `434AEC` NewDialbox_OptionMenu；`224188` `0f420100000100` BuildComponentFromFile（SID 2B29 → 串 `ho_option`）；`OptionMenu_BuildContent 224DDE` → `225200` OptionMenu_CreateTab；`OptionMenu_CreateTab 225097` → `225200` NewTabAccessibility；`NewTabAccessibility 22984F`：`229878` `0f340100000100` NewComponent、`2298D4` NewTitleOption、`2298E4` MountComponent、`22995A` NewDropdownOption、`22996A` MountComponent、`22999E` `0fb60100000300` MultiRes_StretchTo。
- `[直接]` `NewTitleOption 227289`：`2272A9` BuildComponentFromFile（SID 2B40=`_TitleOption`）、`2272CC` ComponentFind（2B41=`Option_Caption`）、`2272E1` Localize（2B42=`Option_Tag`，15 字节 `00 05 42 2b 00 00 02 00 00 00 00 04 01 00 00`）、`2272E8` ReplaceLocalizationTag(3)；`OptionMenu_MountComponent 2271FA`：`227222` MountComponent、`22724C` MultiRes_MoveTo、`227262` MultiRes_RelPosYUnderCompoment；`RefreshAll 22699D` → `226A5E` SafeDeleteComponent；`Destroy 226FAF` → `2270CC` DeleteIntArray、`227189` Subset_Destructor；`NewButtonOption 2285BB` → `22864E` SetButtonBehavior。其他 SID：2B44=`_DescriptionOption`、2B52=`_DropdownOption`、C71=`inrace_info_popup`（`New_Inrace_Info_Popup 68DC4` → `68DE9` BuildComponentFromFile、`68E31` AddInterface、`68F14` ComponentFind）。
- `[直接]` 外部函数静态调用点数（同 CHK，845,179 条指令）：306 NewObject 810、307 NewContainer 10、308 NewComponent 71（argc 1）、309 0 / 310 4 / 311 3 / 314 4、322 BuildComponentFromFile 332、336–341 各 0（含 **337 SetWidgetInterface 0**）、348 DeleteComponent 6、349 SetInterface 124、351 AddInterface 313、354/355/510 各 0、371 ComponentFind 3696、412 MountComponent 3276、413 MountComponentWithId 0、414 UnmountComponent 8、490 Gui_Post 12849。
- `[直接]` 资源侧：`pakchunk1-Windows.pak` 的 `PCM/Content/Gui/Components/` 下 `_DescriptionOption.xml`(21913)、`_DropdownOption.xml`(21915)、`_TitleOption.xml`(21998)、`ho_option.xml`(22065)、`inrace_info_popup.xml`(22067)；`all_nor.xml`(3197) 是 TextureAtlas。
- `[未解决]` 模板 XML 正文未取到、pak 清单无 Build 绑定、覆盖优先级/后缀拼接/缓存/签名；选项、员工、消息框以外的渲染宿主与 UMG 归属；独立窗口/新页面/新控件类型（需 DLL 改动，暂缓）；父子所有权/卸载/焦点/重复挂载。
- `[直接]` **DLL 散列三组互不相等、禁止平移地址**：26869579 历史 `1ab4170a…`；27476508 的 M/N 索引 `0f636ec2…`；汉化原版 `0x7321bcef…`（本地 `build-fix-27476508/GameCyclingDLL_Master.original.dll` 实算相符）；Chk `3a5c8b49…` 三者共用（27476508 目标基线）。
- 状态：21:14 已起 `native-ui-1-impl` 会话（`mod-dev/dev-runs/native-ui-1-impl-20270101-211438`），未验收。

### 2.7 其他（只索引，未逐条重述）

- `docs/SUPERMOD_NEXT_MODULES.md`：已接入 7 模块（challenge、nego，opt-in：config_tweak、skill_assist、training_assist、rider_radar、rider_edit；`--module all` 六环链）；候选 9 项 + Top3（谈薪参考/外卡只读/技能预览）；「不建议先做」：1157/1158/1590/1591 比赛指令与努力度、1270/1275 技能购买、0xDA08 排程写入。
- `build/research_notes/2027-01-01_质量升档研究.md`、`2027-01-01_交接词.md`（农场停机与凭据运营，非机制）；`docs/SUPERMOD_USAGE.md`/`ACCEPTANCE.md`（使用/验收手册类）。
- `mod-dev/notes/coach/`、`mod-dev/notes/training/`：33–94 B 空壳（20:06 起的 0-recon 被手动终止，无产出）；`mod-dev/dev-runs/*/prompt.md` 为任务书。

## 3. 与主摘要 / W 路精编的对接（回填建议）

1. **新增表/列号**（`NATIVE_RESEARCH_DIGEST` 附录可用）：`DYN_team_race` 0x2D01 fkIDteam / 0x2D02 fkIDrace / 0x2D03 fkIDinvitation_state / 0x2D04 gene_ilist_roster；`DYN_procyclist` 0xDAFF 表 / 0xDA01 value_i_pcomp / 0xDA08 value_bitfield_training；`DYN_cyclist` 0xB22/0xB24、0xB25/0xB27、0xB2E/0xB30、0xB34/0xB36、0xB43/0xB45（charac/limit 五对）。
2. **新增 EXT 参数证据**：1297 argc1、1298 argc1、1299 argc2、1300 argc2、1301 argc2、1302 argc3（`NATIVE_TRAINING_WRITE` 表）；990(1)、1096(2)、1053(0)、1663(0)、1271(0)、1276(1)；与 W04/W12 EXT 参数槽档案可交叉（W04 覆盖 1271/1276 等）。
3. **坑（补进 §18 / 主摘要「坑与禁忌」）**：
   - 三组 DLL 散列不同（`1ab4170a` / `0f636ec2` / `7321bcef`），地址不得跨版本平移；Chk 可共用。
   - `0x2ADC`（原生日历/两键读）与 `0x2ADE`（共享 `cjoin`）不是同一个句柄来源。
   - `Dashboard 改 0xDA08` 可能被旧向量在保存时覆盖（强推断）；`Join` 写返回 0 不代表成功、行 -1/空列跳过写。
   - 技能树 1276 返回的「等级」与 7 个槽初值只是候选，不得做成枚举白名单；图标英文串不是技能名。
   - `native-ui` 的候选钩子是 5 字节 `484d000000`（`0x42E971`），别拿 7 字节 EXT 切片当 hook。
   - 退出期 `IsValidComponent` 断言、谈判前 DIRTY FIX/IconTourBehavior 断言：未定性，别当新回归。
4. **可落地下一步**（与 W17 的 DRILL 结论一致：缺指令窗口→现在有 `decode_linear` 逐指令手段）：外卡（补 `0x2ADC` 索引对齐+容量）、技能（`0x4E4→IDskilltree/0xD70C` 逐项闭合）、native-ui（模板 XML 正文/挂载参数）。

## 4. 未纳入本文件者

- `docs/RESEARCH_DIGEST_20270101.md`（W 路 4,939 篇）与 `docs/NATIVE_RESEARCH_DIGEST.md` §18 已是独立交付，不重复。
- `build/research_notes/2027-01-01_pirten*.txt`（申诉/日志证据，凭据运营）、`mod-dev/HANDOFF_PROMPT.md`、`mod-dev/WORKFLOW.md`、`dev-runs/*/prompt.md`（流程/任务书）、`docs/lanes/*`（基线归档，未变）。
