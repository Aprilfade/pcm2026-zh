# 静态复核报告 — 2026-12-31（只补他们没复核的）

> 范围：仅对 Codex M/N 批下午新增/未验证的部分做**独立静态复核**，不重做他们已完成的复核。
> 跳过的部分（他们已复核）：每篇报告 `## 静态复核` 节（有符号/无符号判据、反例、同名异址）、`vm_ext` 各 EXT 的调用点计数、桥接表的 EXT 名/参数个数/列验证、`BRIDGES.md` 结论。
> 本次复核的对象（他们没复核的）：
> ① `vm_ext/EXT-295.md` 的「参数顺序(推)」到底多可靠（全量调用点一致性，不是单点）；
> ② 12:24 之后新增的 **24 个 EXT** 的 VM 调用点与压栈（还没有 `Vxxxx/` 目录，没人碰过）；
> ③ 桥接表 **1209 行** 与 1574 条字典 / 存档结构 / N 批符号 RVA 的三方对账；
> ④ 抽查几个明显可疑的桥接候选（用字典「调用例」打脸）。
> 工具：`tools/native_digest/vm_ext_scan.py`（本轮新写，只读 `build/pcm_cxe_chk.bin`）；输出 `build/vm_ext_scan.json`。
> 数据源：`<NATIVE>` = `C:\Users\ice\Documents\Codex\2026-12-27\...\pcm32\native\`。

---

## 一、方法：独立解码 vs 他们的 facts

- 从 `FUNCS`（6902 个函数入口）逐函数线性解码 VM 字节码（`phase136_vm_disasm` 的 `LEN`/`annotate`，`0x0F` = `CALL EXT idx argc`，`0x48` = line 跳过）。
- 每个 `CALL EXT` 向前收集**连续压栈**（`0x02` 取槽 → `pushglobal/pushframe`；`0x04` 常量 → 整数/浮点），遇到非压栈指令或已够 `argc` 个即停。
- 全码共扫出 **78,819 个 ext 调用点 / 1258 个 EXT**。与 `EXT-295.md` 的调用点数核对：**295/295 完全一致**（说明我的解码器与他们的等价，可以作为独立复核工具）。

---

## 二、复核结果 1：EXT-295「参数顺序(推)」的可靠性 —— 是样本，不是约定

| 项 | 数 |
|---|---:|
| 295 条里「无参」项 | 33（独立扫描：这些 EXT 全部调用点 `argc=0`，一致） |
| 有参项 | 262 |
| 发布顺序 = 全量样本里的多数形态 | **161** |
| 发布顺序 ≠ 多数形态（仍是某真实调用点的形态） | **6** |
| 完全凑不出完整前序（参数经算术/分支生成，无连续压栈） | **95** |

6 个「发布形态不是多数」的：`233 Join_GetRow`、`240 Join_fGet`、`91 getbetween`、`1387 IRC_GetCyclistIDFromIndex`、`301 Join_Constructor`、`1397 IRC_GetCyclistClassificationValue`。
例：`233 Join_GetRow` 发布 `pushframe[1] → pushframe[7] → pushglobal[641] → pushglobal[642]`（来自 `GetRoomForPreSelectedCyclists @0xcfc46`，是真实存在的调用点），但多数是 `pushframe[3] → 常量 → pushglobal[643] → pushglobal[642]`（3/7 个可解点）。

**「顺序可解率」天差地别**（完整前序 / 全部调用点）：

| EXT | 完整/全部 | 说明 |
|---|---:|---|
| 239 Join_iGet | 61 / 2557 = 2.4% | 绝大多数调用点参数来自拼接/分支 |
| 246 Join_iSet | 0 / 390 | 发布行是「仅后缀」，前序完全解不出 |
| 526 Localize | 3534 / 3791 = 93% | 单参、基本都是槽位/全局 |
| 365 SetData | 605 / 607 = 99.7% | 多数 180 次 `frame[0] → frame[1]` |
| 233 Join_GetRow | 7 / 222 = 3% | 有 7 个可解，形态 2 种 |

**结论**：`EXT-295.md` 的「参数顺序(推)」列是**一个真实调用点的压栈样本**，不是该 EXT 的调用约定；对 239 / 233 / 246 这类高频 EXT，95% 以上的调用点根本解不出前序，作者把一个样本写成「顺序推断」容易被误当成规范。**改代码前**先查 `build/vm_ext_scan.json` 里该 EXT 的 `top`（多数形态 + 样本数），样本 < 3 的不要当依据。

---

## 三、复核结果 2：新增 24 个 EXT 的首次调用点/压栈分析（他们还没建 V 目录）

| EXT | 名称 | 调用点 | 完整前序 | 多数压栈形态（样本数） | 首见函数 |
|---:|---|---:|---:|---|---|
| 1700 | ComputeProgression | 2 | 0 | 无（算术生成） | `ProCyclistCaracUp_OnRefresh` / `OnClickId` |
| 1296 | GameManager_GetProgressionValue | 1 | 0 | 无（算术生成） | `Popup_Progression_DrawProgression` |
| 1225 | GameManager_MakeAIRoster | 2 | 0 | 无 | `Dialbox_PlannerValidate_Validate` |
| 958 | GameManager_UseFileToCreateRaceRoster | 1 | 1 | `pushglobal[631]` (1) | `SelectRace_StageList_CheckstartList` |
| 737 | DebugAIForceFlatTire | 1 | 1 | `pushframe[0]` (1) | `I_DebugAIForceFlatTire`（控制台外壳） |
| 1495 | IRC_GetCyclistIsInSupplyZone | 2 | 0 | 无 | `RoadRiderPanel_Loop` / `RoadOrderPanel_Loop` |
| 1450 | IRC_SetSprintClassificationForTTT | 1 | 1 | `frame[1] → frame[5] → frame[3]` (1) | `System_CM5_OnNewSprintEvent` |
| 170 | Database_Load | 2 | 2 | `frame[1] → frame[2]`(1) / `frame[0] → frame[1]`(1) | `DBManager_OnLoadDB` / `_s` |
| 519 | SetEnvironmentVariable | **945** | **2** | 两处且顺序相反 | `GetFormatedSplittingText` / `SetNewsEnvVariable` |
| 215 | DB_IsValidColumnId | 1 | 0 | 无 | — |
| 365 | SetData | 607 | 605 | `frame[0] → frame[1]` (180) | `NewEditableComponent` |
| 526 | Localize | 3791 | 3534 | `pushglobal[7018]` (62)，1521 种形态 | `NewAssistant_*` |
| 78 | log | 1 | 0 | 无 | — |
| 119 | FileExist | 1 | 1 | `frame[0]` (1) | `fileExist` |
| 220 | Join_Destructor | 39 | 20 | `frame[3]` (7) | `GetServerString` |
| 222 | Join_GetDatabase | 11 | 1 | `frame[1]` (1) | `GetTextFromId` |
| 224 | Join_GetDesc | 7 | 4 | `frame[3]` (3) | `Generic_CustomCompare` |
| 226 | Join_GetDataType | 15 | 7 | `frame[3]` (3) | `TextComboBoxDecorator_...` |
| 277 | Operator_fAddCondition | 19 | 0 | 无 | — |
| 911 | GameManager_iGetU23TeamCost | 4 | 0 | 无 | `TeamU23Management_OnCommitValue` |
| 977 | GameManager_GetNumSprints | 8 | 4 | `frame[0]` (2) | `NewStageInfo` |
| 1013 | GameManager_GetSplineDescriptionType | 5 | 1 | `frame[4] → frame[21] → global[176]` | `NewLandmarkContentInfo` |
| 1029 | GameManager_GetCobblestoneDifficulty | 1 | 1 | `frame[4] → frame[13]` | `NewLandmarkContentInfo` |
| 1455 | IRC_GetSprintDeltaTimeFromTTTeam | 2 | 0 | 无 | `TTTRiderPanel_Loop` 等 |

关键三个（成长链相关的）**上下文逐条看过**：

- **`1700 ComputeProgression(6)`**：2 个调用点都在 UI：`ProCyclistCaracUp_OnRefresh`、`ProCyclistCaracUp_OnClickId`（属性成长面板的刷新/点击回调）。参数由 `frame[3]`、三个 `(frame[1]−8/−7/−1)` 算术结果、`frame[4]` 组成，6 参里有一项前序缺失。**是展示侧调用，不是升级逻辑本体**；想拿它改成长，命中面很窄。
- **`1296 GameManager_GetProgressionValue(3)`**：唯一调用点在 `Popup_Progression_DrawProgression`（成长弹窗绘制），前面紧跟 `Join_GetRow(233)` 取行。**纯只读展示**——真要用它读值，也只读得到 UI 当时的行为；无法证明它是写入口。
- **`1225 GameManager_MakeAIRoster(1)`**：2 个调用点，其一在 `Dialbox_PlannerValidate_Validate`（排程校验弹窗），紧挨 internal `0x8aa91`；参数由前置分支压入。仍是 UI 侧，**不能当 AI 阵容生成器本体**。
- **`519 SetEnvironmentVariable(2)`**（nego-mod 在用）：945 个调用点只有 2 个可解，且两处顺序相反（`frame[5]→frame[6]` vs `frame[6]→frame[5]`）。两个都是字符串/槽位，无法据此定 (name, value) 的先后 → **这条线继续靠实机回归兜底**，不能拿静态顺序当证据。
- `365 SetData` / `526 Localize` 是 UI 通用件，调用点成千，跟机制无关。

---

## 四、复核结果 3：桥接表 1209 行三方对账

**对账干净的两项**（说明他们的转录可信）：

- EXT 编号/名称/参数个数 vs `ref-vm-ext-safe.md`（1574 条）：**1209/1209 全一致，0 不一致、0 字典缺失**。
- 「列验证」487 行非空：解析出的列名 **438 个在 `save_schema.md` 命中**；3 个未命中：`gene_sz_name_first`、`gene_sz_name_last`、`iPatienceTries`（多为遮盖/未导出列，不是笔误）。

**RVA vs N 批符号字典**（1397 条）：577 一致、**1 冲突**、630 条 N 未收录。

冲突条（硬伤）：

| 路 | EXT | 原生函数 | 桥接 RVA | N 字典 RVA |
|---|---|---|---|---|
| M20 | 1253 DateYMD_IsLeapYear | CDateYMD::CheckDate | **0x6f35c0** | **0x6f36a0** |

- 同一份 M20 桥接表的另外两行（1241 → 0x6f36a0、1259 → 0x6f36a0）都写 0x6f36a0，**这行自相矛盾**。
- DLL 反汇编核对：`0x6f35c0` 是独立函数入口（`48 89 5C 24 08 57 48 83 EC 30`，`mov [rsp+8],rbx; push rdi; sub rsp,0x30`），`0x6f3bd0` 是 `GetMaxDayOfMonth` 入口（`48 83 EC 38`）。M20-0060 自己描述 0x6f35c0 是「日期校验主函数，内部调 GetMaxDayOfMonth / IsLeapYear」——所以 0x6f35c0 是另一个日期辅助函数，不是 CheckDate。**结论：1253 行把「非 CheckDate 的函数」贴上 CheckDate 的符号名，属误配，建议作废。**

**用字典「调用例」打掉的明显误配候选**（他们只按词根/同名匹配，没看调用例）：

| 路 | EXT（字典名） | 字典调用例 | 桥接给的候选 | 判断 |
|---|---|---|---|---|
| M41 | 1130 GameManager_SendNewsStageConfirmation(1) | `Dialbox_BookStage_Click`（报名弹窗） | `TrainingStage_Preparation::RemoveProgramNews` | 误配（语义、调用方都对不上） |
| M41 | 525 EvalFormatedString(2) | `DashBoardNewsRow_Set`（新闻行渲染） | `CAssert::fnFormatString` | 误配（是对 report/断言格式化） |
| M45 | 169 Database_GetNumTables(1) | `FastListForm_BuildTitleJoin` | `DBS_CDatabaseSubset::SelectTable` | 误配 |
| M45 | 271 Query_Select(2) / 273 Query_GetRootOperator(1) | 无 / `ComputeInterseasonBudget, ComputePodiumRankings` | `DBS_CQuery::CreateCondition` / `DBS_CQuery::Execute` | 没调用例支撑，按 RVA/词根硬凑 |
| M28 | 1230 GameManager_IsHierarchyTeammate(1) | 无 | `CheckTeammateRequestNews` | 仅「Teammate」词根，无证据 |
| M41 | 991 GameManager_DeleteTransferNews(none) | 无 | `LibGameManager_DeleteTransferNews` | 同名，**看起来最像真的一条**（但无调用例佐证） |
| M15 | 808 GameManager_ComputeTeamValue(1) | `GetCustomTeamRank` | `TeamManager::ComputeTeamValue` | 同名，合理候选 |

> **给后续的一个省事规则**：桥接表里凡「候选 EXT 的字典调用例」与目标原生函数**所属子系统不一致**的，直接划掉；剩下再按 RVA 对 N 字典查重。这样 1209 行能砍掉大半，剩下的再进实机。

---

## 五、我的复核小结（哪些可信、哪些别信）

| 项 | 结论 |
|---|---|
| EXT-295 调用点计数 | **可信**（我独立重扫 295/295 一致） |
| EXT-295 「参数顺序(推)」列 | **只能当样本**：33 无参 + 161 多数一致 + 6 与多数不同（仍是真实点） + 95 凑不出前序；239/246 这类可解率 0–2.4% |
| 新增 24 个 EXT 的调用点 | 已首扫：有前序的 15 个（含 365/526/220/224/226 等），无前序的 9 个；`1700/1296/1225` 全是 **UI 侧调用**，不是逻辑入口 |
| 519 SetEnvironmentVariable（nego-mod 在用） | 945 点仅 2 点可解且顺序相反 → **不能拿静态顺序做依据** |
| 桥接表 1209 行 | 字典对账 100% 干净；RVA 1 处错（M20 1253）；列验证 438 命中/3 未命中；另有多条词根误配（见上表） |
| 他们的「列验证/符号核对/计数」 | 我已抽查，**干净**，不用重做 |

## 六、建议的下一步（按性价比）

1. 让 Codex 把桥接表：① 逐行加「字典调用例」列，凡语境不一致的直接删；② RVA 全部回查 `n_symbols_rva.json`（`M20/1253` 先修）；③ 把「寄存器顺序」列删掉（1209 行全是未知，留着误导）。
2. `vm_ext/EXT-295.md` 的「参数顺序(推)」列改成「样本形态(次数/总点数)」，并标注可解率；239/246 这类 <5% 的标红。
3. 新增 24 EXT 里的 `1700/1296/1225`：别再当"训练成长 VM 入口"看待——它们只出现在 UI 回调；成长逻辑的真入口还得从 native 侧（`ComputeProgressionLevel@0x45d230`、`NewLevelTest@0x45ca60`、`GetProgressionLevelCarac`）反推 EXT。
4. nego-mod 里若要用 `519 SetEnvironmentVariable` 的静态顺序，只信实机回归（现有 `SetNewsEnvVariable` 两个调用点顺序相反这一事实，已足以说明"静态顺序"不可依赖）。
