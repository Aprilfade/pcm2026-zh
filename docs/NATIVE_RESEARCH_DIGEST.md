# PCM26 原生研究 · 两批（M/N）结论汇总（给后续 AI 的入口文档）

> 生成时间：2026-12-31 12:45；**16:25 增补（见 §11）**。数据快照：12:24 时 M 2455 篇 / N 1675 篇；**16:20 M 已 3102 篇 / ≈122 MB、EXT 319 个**（running 8 / waiting 28）；N 系列已停，1675 固定。M 仍在跑，篇数会继续涨。
> 16:20 之后新增：45 份「桥接表」`Phase_M*-bridge.md`、EXT 字典原件 `ref-vm-ext-safe.md`、`vm_ext/` 静态调用表、`save_facts/` 存档结构、`A.PAUSE`（A 层暂停）。
> 源目录（下称 `<NATIVE>`）：`C:\Users\ice\Documents\Codex\2026-12-27\https-free-pirten-com-keys-https\work\fish-watch\cli-pair\pcm32\native\`
> 用途：**先读这一份，不要再去 4000+ 篇里全量重扫**。需要原文时按第 10 节定位到单篇。

---

## 0. 三十秒结论

1. **原生新机制唯一实机验证的通路 = VM 脚本层**：`PCM\Content\Paks\~mods\*.pak` 覆盖 `PCM/Content/Scripts/PCM.cxe`。`Mod\Default\` 不行（挂载晚于脚本加载），2026-12-30 实测。
2. **M 批（M01–M45）= EXT 接口字典 + 可达性判定**：295 个去重 EXT（编号/名字/参数个数）、45 路地图。**这是能进 VM 的那类证据。**
3. **N 批（N01–N45）= C++ 原生符号地址簿 + 调用图**：1411 个限定符号、1397 个带 RVA。但只有 12 篇提过 VM、7 篇提过 EXT → **N 不能直接进 VM**，用来校参数顺序、补原生语义。
4. 两批叠加才完整：**M 说「VM 能不能调、几个参数」，N 说「原生怎么算、寄存器怎么排」**。实机落地的只有 nego-mod v1.0.0。
5. A01–A32（机制设计）、integration M01–M06、development D01–D16（JS 离线原型）——**都没进游戏**，别当成交付物。

---

## 1. 数据源与规模

| 数据 | 位置 | 规模 | 备注 |
|---|---|---|---|
| M 批取证 | `<NATIVE>/M01..M45/reports/Phase_M*-*.md` | **3102 篇 / ≈122 MB**（16:20；12:24 时 2455） | 新法：每篇带「VM 可达性」+ EXT 表（3058/3103 篇有）；另 45 份 `Phase_M*-bridge.md` 桥接表 |
| EXT 字典原件 | `<NATIVE>/M01/src/ref-vm-ext-safe.md` | **1574 条 EXT**（编号/名称/实测参数数/示例调用脚本） | 16:12 已在此；同目录 `ref-db-columns-safe.md` |
| EXT 静态调用表 | `pcm32/vm_ext/` | `EXT-295.md`（调用点数/压栈顺序/类型/上下文/可信度）+ 295 个 `Vxxxx/` 明细 + `EXT-60.md`/`EXT-20.md` | 13:11 生成 |
| 桥接表 | `<NATIVE>/M*/reports/Phase_M*-bridge.md`、`BRIDGES.md`、`bridge-index.json` | 45 份、**1203 行**、469 个 EXT | 收口批次；可信度全为候选（见 §11） |
| 存档结构 | `<NATIVE>/save_facts/` | `save_schema.md`（124 表 / 1010 列）、`save_columns.md`、`save_candidates.md` | 导出副本，部分列已遮盖 |
| **桥接对账（已整理）** | `tools/native_digest/bridge_reconciled.json` / `.tsv` / `bridge_query.py` | 1210 行逐行对账 + flags（`reconcile_bridge.py` 可重算） | 见 §13；`NATIVE_RESEARCH_DIGEST` 以外项目可直接 import |
| N 批取证 | `<NATIVE>/N01..N45/reports/Phase_N*-*.md` | **1675 篇 / 13.2 MB** | 旧法：纯 C++ 调用图/控制流，无 VM 层 |
| 每路最新结论 | `<NATIVE>/SUMMARY.md` | 45 段（仅 M） | 每段 = 该路最新一篇的结论摘录 |
| 路地图 | `<NATIVE>/matrix.json` | 45 路主题/状态 | 快速看哪路管什么 |
| 旧结构化事实 | `<NATIVE>/native-facts.json` | 33082 条分支事实（N 旧批次） | 结构化分支/跳转记录 |
| 运行状态 | `<NATIVE>/status.json` | 12:37：running 8 / waiting 35 / paused false | 判断 M 是否还在长 |
| 机制设计 | `<NATIVE>/../A01..A32/` | 32 路 × 3 份（取证/设计/推演） | 全「方案已交付·待整合」，**离线账本** |
| 整合 | `<NATIVE>/../integration/` | 5 份领域文档 | M01 训练成长 / M02 人员合同 / M03 比赛战术 / M04 可见性 / M05 兼容回退 |
| 开发 | `<NATIVE>/../development/` | D01–D16 | 只有 D01/D03/D14 离线自测通过；其余 12 项 + R01 暂停 |

### 报告结构（写解析器前必读）

```markdown
# Phase M09-0043 <标题>
## 结论
[直接] ... / [强推断] ... / [未解决] ... / [假设] ...     ← 每行一条，可正则 ^\s*[-*]?\s*\[(直接|强推断|未解决|假设)\]
## 证据
### 触发时机与调用链
### 数据库读写点
### 核心规则伪代码
### VM 可达性                       ← M 才有（N 仅 12 篇）
| 研究对象 | VM 证据 | 判定 |
| `Name` | EXT 1157，参数数目 3 | [直接] 存在对应名称的 VM 接口 |
## 静态复核
## 未解决
## 本地静态证据索引
```

### 统计（只算 `## 结论` 节内的标记）

| | M 批 | N 批 |
|---|---:|---:|
| 路数 | 45 | 45 |
| 篇数 | 3102（16:20；12:24 为 2455） | 1675 |
| 体积 | ≈122 MB | 13.2 MB |
| [直接] | 6332 | 3390 |
| [强推断] | 2602 | 1313 |
| [未解决] | 3743 | 2063 |
| [假设] | 209 | 2 |
| 有「VM 可达性」节 | 3058 / 3103 篇 | **12 篇** |
| 去重 EXT 编号 | **319**（12:24 为 295；新增 24 个见 §11.2） | 0（7 篇提过 10 个编号，无限定） |
| 具名限定符号 | 1002（结论节） | 1411（全文）/ 769（结论节） |
| 带 RVA 的符号 | — | **1397**（44 路有；26 个同名多址） |
| 两批符号重合 | **374** | — |

---

## 2. 已实机验证的事实（2026-12-30，别推翻重测）

- 版本：**PCM26 shipping 1.12.0.706 / Steam Build 27476508**；解压 Chk sha256 `3a5c8b49ecdc35830886f4d56d00854c1730343e26b8d8b0012e7a6f5c53648b`（nego-mod 构建校验值）。
- `%APPDATA%\Pro Cycling Manager 2026\Mod\Default\` 的 pak：**读档时才挂载**（UE 日志 02:12:50），而 `PCM.cxe` 在启动时（02:11:00）已 `LoadVirtualMachine`、全程只加载一次 → 放这里对脚本**无效**。**Phase 151「Default 早于 InitScripts」在本版本证伪。**
- `PCM\Content\Paks\~mods\`：引擎启动即挂载，早于 DLL InitScripts → **有效入口**。
- 故障注入：把 pak 里的 `PCM.cxe` 换成 zlib(64 个零字节) → 启动直接 `PCM Fatal Error`，反证 `~mods` 的 PCM.cxe 真被加载。
- Phase 153 PoC（把「解约」按钮变可见）**未产生可见效果**：按钮槽 15 挂在 `Popup_sante_info_contrat` 的 slot 10 下，原版 `SetRiderId` 会 Hide slot 10；连 Hide→Show 一起补也没看到 → **静态字节码判断不了 UI 可见性**，需要组件树/布局证据。
- 存档未动（`ProCyclist_2.cdb` 哈希与备份一致）；测试包已从 `~mods` 删除、`Mod\Default` 无残留、游戏已退出。
- 证据：`build/verify_runtime/`（截图、输入脚本 `ui.py`、`shot.py`、备份、`poc2/`）。

### nego-mod v1.0.0（GitHub Release，tag `nego-v1.0.0` = `e7489a26`）

- 补丁点（全部 5 字节 jmp，覆盖原 5 字节伪指令）：`0x427CA4` start、`0x427E24` dial、`0x4278FE` combo、`0x1F9699` on_load（PrepareLoadGame，回落 0x1F969E）；另有 4 处 Hide→Show；在 `0x47EA6D` 代码尾追加 VM 码（≈138 KB），同步改 `0x4`、`0xF1364`、`0xF137C` 三处长度/指针。
- 已用接口：`Join_*`/`Join_iGet`/`Join_iSet`/`Join_iFind`/`DB_AddRow`/`DB_DeleteRow`/`DB_IsKey`/`SetEnvironmentVariable` 等（经 DLL 列注册与实机日志核对）。
- 兼容：**仅 Build 27476508**；与汉化 `pakchunk99-PCM2026ZH_P.pak`、`~mods/PCMAssets_P.pak` 共存正常；**不兼容其他覆盖 `PCM.cxe` 的 mod**。
- 本地状态：`~mods\PCM26Nego_P.pak` 已装（sha `b01dc692…`）；zip `build/releases/PCM26-Nego-Native-v1.0.0.zip`（sha `de313f06…`）；源码 `nego-mod/`（`build_nego_mod.py`、`vm_asm.py`）。

---

## 3. EXT 接口速查（来自 M 批 295 条，括号 = 参数个数）

> 完整 295 条见 **附录 A**。名字前缀 `GameManager_` / `IRC_` 常见；表里保留原名。

### 3.1 写 / 改状态（能改游戏行为，风险自担）

| 分类 | EXT：名称(参数) | 说明 |
|---|---|---|
| 比赛内-努力/指令 | `1590 IRC_SetCyclistEffort(2)`、`1591 IRC_SetCyclistFutureEffort(2)`、`1502 IRC_SetFutureOrderSelected(2)`、`1504 IRC_SetRelayDuration(2)`、`1157 GiveTacticalOrder(3)`、`1158 GiveOrderToTeamMates(3)`、`1160 GiveDefaultOrderFromStatus(4)`、`1580 IRC_InitSimulationStatusAndOrders(2)` | 与只读 `1498 IRC_GetCyclistEffort` / `1503 IRC_GetRelayDuration` 成对 |
| 比赛内-环境/镜头 | `1577 IRC_SetWeather(1)`、`1588 IRC_ToggleWindsock(0)`、`1449 IRC_SetSprintClassification(3)`、`1556 IRC_SetFixedCameraToCheckPoint(1)` | `1683 Map_SendWind(0)`、`1744 Server_SendRaceProgress(2)`、`783 IRS_SendServerDataToClient(1)` 属同步 |
| 赛历/邀请 | `955 InviteTeams(3)`、`962 ChangeInvitationState(3)`、`995 FindBestCalendar(1)`、`989 SetFavorisForStage(1)`、`1129 CancelStage(1)`、`1130 SendNewsStageConfirmation(1)` | M32/M33/M36 |
| 国家队/U23 | `1050 NationalTeamRaceSelect(3)`、`1051 NationalTeamRaceValidate(2)`、`910 CreateU23Team(3)` | M36 |
| 职员 | `1055 FireStaff(2)`、`1056 HireStaff(2)`、`1060 SetTrainerAndExercise(2)` | M13/M14 |
| 赞助/目标 | `1085 SponsorAcceptContract(2)`、`1086 SponsorNewFakeContract(5)`、`1099 iAddObjective(3)`、`1100 RemoveSponsorObjective(1)`、`1101 SetSponsorObjectiveType(3)` | M16/M17 |
| 球探 | `1185 AssignScoutToTerritory(2)`、`1186 AssignScoutToCyclist(3)` | M38 |
| 技能/投资/训练 | `1275 BuySkill(1)`、`1315 NewInvestmentCyclist(2)`、`1270 ProCyclistAddPComp(1)`、`1306 ComputeTrainingProgram(0)`、`1307 ClearTrainingProgram(0)`、`1664 ReInitAllSeasonProgram(1)`、`1673 ResetSeasonProgram(0)` | M18/M19/M27/M32 |
| 流程/读档 | `914 PrepareStage(0)`、`915 DayTurn(1)`、`912 NotifyLoadSavedRace(1)`、`1141 NotifyLoadGame(0)`、`1798 ProCyclistTriggers_SetFlagDown(1)` | 慎用：动全局流程 |
| 调试/作弊位 | `1216 SetDebugCaracValue(3)`、`736 DebugAIForceFall(1)`、`757 DebugAIForceWatchedCyclistAttack(1)` | 测试用 |
| 数据库写 | `205 DB_AddRow(3)`、`206 DB_AddRowSpecificKey(4)`、`209 DB_DeleteRow(4)`、`210 DB_DeleteNow(2)`、`211 DB_DeleteAllRows(2)`、`246 Join_iSet(4)`、`247 Join_fSet(4)`、`248 Join_szSet(4)`、`249 Join_iSetAllRows(2)`、`252 Join_iAdd(4)`、`254 Join_SetListSize(4)`、`255 Join_iListSet(5)`、`177 Database_SendSynchronization(1)` | 写后记得同步 |

### 3.2 只读（查询/显示，风险最低）

| 分类 | EXT：名称(参数) |
|---|---|
| 车手状态 | `1145 GetCyclistFatigue(1)`、`1147 GetCyclistFreshness(1)`、`1144 GetFitnessPalier(1)`、`1148 GetWeeklyProgression(2)`、`1287 Moral_iGetCyclistMoral(1)`、`1034 GetPopularityLocalized(1)`、`1150 GetRationalDayFeeling(1)`、`1409 IRC_GetDayFeelingsInfos(2)`、`1598 IRC_GetCyclistMotivationLOC(1)` |
| 属性/星级 | `810 GetCyclistCategory(2)`、`814 fAbilityToStarValue(1)`、`815 fStarValueToAbility(2)`、`869 GetCyclistTrainingFatigue(2)`、`1205 GetFitnessPeakValues(2)`、`1206 GetCyclistAllPeakCoeffs(2)`、`1207 GetCyclistCarac(3)`、`1215 GetCyclistRankingValue(3)`、`1219 fGetPotentialTypeRider(2)`、`997 GetRiderTypeScore(2)`、`932`（同名）、`1214 GetCyclistBestCategoryId(1)` |
| 比赛内只读 | `1494 GetCyclistCanAttack(1)`、`1493 GetCyclistCanFollowSprinter(1)`、`1498 GetCyclistEffort(1)`、`1499 GetCyclistAttackEffort(1)`、`1500 GetCyclistFutureEffort(1)`、`1503 GetRelayDuration(1)`、`1508 GetCyclistEnergy(1)`、`1510 GetCyclistMaxYellow(1)`、`1512 GetCyclistRedEnergy(1)`、`1515 GetCyclistSpeedValue(1)`、`1523 GetCyclistTTState(1)`、`1526 IsAttackingCyclist(1)`、`1533 IsCyclistAtMaxPowerWanted(1)`、`1546 GetRiderPositionInGroup(1)`、`1421 GetNbGroups(0)`、`1424 GetGroupFromCyclistIndex(1)`、`1429 GetGroupTimeTotalDelay(1)`、`1430 GetNbCyclistsInGroup(1)`、`1433 IsBreakaway(1)`、`1460 GetWindSpeed(1)`、`1575 GetAIActionType(1)`、`1516 GetCyclistOrder(1)` |
| 经营/财政 | `1081 iGetSponsorBudget(2)`、`1083 iGetSponsorOfferBudget(2)`、`1096 iGetTeamBudgetAnnual(2)`、`1075 iGetSponsorConfidence(2)`、`1092 GetTeamSponsorByYear(3)`、`1104 iGetObjectiveRacePts(1)`、`1073 GetObjectiveSuccessRank(1)`、`1125 GetTrainingCampCost(2)`、`856 GetSatisfaction(1)`、`1323 GetTeamInvestmentType(2)` |
| 球探/技能/其他 | `1187 iGetScoutWorkload(1)`、`1188 iGetScoutOnTerritory(2)`、`1190 iGetScoutKnwlLevel(2)`、`1191 iGetGlobalKnwlTerritory(2)`、`1192 iGetLastDateObservation(1)`、`1272 GetKnowledgeTier(1)`、`1276 GetSkillLevel(1)`、`1277 GetSkillUse(1)`、`1278 SkillTree_MentalBonus(0)`、`1271 GetProCyclistPcomp(0)`、`1310 iGetRemainingTarget(1)` |
| 时间/赛历/赛事 | `1234 DateYMD_GetCurrentDate(0)`、`1235 GetCurrentYear(0)`、`1236 GetCurrentMonth(0)`、`1237 GetCurrentDay(0)`、`1241 DateYMD_AddDay(2)`、`1247 GetWeekNumber(1)`、`1251 DiffInDay(3)`、`1113 GetIsInterSeason(1)`、`972 GetStageType(1)`、`973 IsTimeTrialType(1)`、`970 GetStageDistance(1)`、`1045 IsNationalTeamsRaces(1)`、`1049 IsDetailedSimulationRace(1)`、`1032 GetRankingLastUpdate(0)`、`1153 GetVariantCountry(2)`、`1662 GetMySeasonTeamU23Id(0)`、`1663 GetGameMode(0)` |
| 数据库只读 | `214 DB_GetNumRows(2)`、`221 Join_GetNumRows(1)`、`233 Join_GetRow(4)`、`239 Join_iGet(3)`、`240 Join_fGet(3)`、`241 Join_szGet(3)`、`242 Join_GetListSize(3)`、`243 Join_iListGet(4)`、`282 Query_Execute(1)`、`286 Table_GetNumRows(2)`、`212 DB_IsKey(3)` |

---

## 4. 关键原生链（N 批，RVA = 原生 DLL 模块内偏移，**不是** VM 地址）

> 区别：VM 地址形如 `0x427CA4`（PCM.cxe Chk 里的字节码偏移，nego-mod 钩子用）；本节的 RVA 形如 `0x2df000`（`GameCyclingDLL_Master.dll` 的函数偏移）。两套地址别混。

### 4.1 合同 / 续约 / 谈判（nego-mod 最相关）

- **续约判定链**：`GameProcess_Contract::GetInterestEvaluationWithReason_Team` → `ComputeTeamPoints@0x2df000` → `IsRenewal@0x2ddab0`；旁支 `GetContractFidelity`、`GetContractPreferencePreset`（N01）
- **拒绝冷却**：`GameProcess_Contract::InterSeason@0x2d7c60` → `DecreaseRefusalCooldown@0x2d1550`（call `0x2d7d2b`）。**只追到"减"，没追到"加"**（N11）
- **预合同月循环**：`Transfer::MonthTurn@0x470790` → `SendProCyclistPreContractStartNews@0x48d990`（0x4708fb）、`ProcyclistPreContractBuild@0x492c00`（0x4708f3）、`ProcyclistPreContractMonthTurn@0x495920`（0x470905 / 0x470966）；`Build` 在 0x493cd8 调 `ProcyclistPreContractTeamInterest@0x4948a0`；`Contract::DayTurn@0x2cf200` → `SendCareerPreContractVariationMail@0x2e40d0`（N10）
- **接受报价**：`Contract::OfferAcceptedByCyclist@0x2d2090` → `RegSignal_GetCurrentDateYMD::Fire`、`GM2_News::Send@0x251fe0`、`SetParam@0x251e20`；该函数 24 处调用点（N03）
- **生涯阻塞消息**：`BotActor_ProCyclist::ResolveBlockingNews@0xb5da0` → `BotActor::SendBotControlMessage`（ClickOkButton 参数）→ `FinishBlockingNews`（N02）
- **转会生效**：`LibValidateProcyclistContract@0xdd240` → `OfficializeProcyclistTransfer@0x2d6050`（call `0xde308`）（N08）
- **转会 AI 续约/选秀**：`Transfer::AIDraft@0x472cd0`、`ValidateAIRenewal@0x478d70`、`IARenewalU23@0x47a640`、`InterSeason@0x470fe0`、`UpDraftRound@0x4804b0`（N01/N14）
- **工资/排名**：`ComputeWage@0x4e3a60`（8 个调用方）、`GetCyclistRank@0x4d9210`、`ComputeEvalRankingInTeam@0x35c840`（N04）
- **合同激活/旧合同清理**：`Contract::DayTurn@0x2cf200`（N09）
- **车队兴趣→满意度读档**：`Satisfaction::NotifyLoadGame@0x3ced60` 8 处写入、偏移 24 的 16 位写覆盖 24–25（N07）

### 4.2 新闻 / 邮件（要发原生邮件看这）

- `GM2_News::Send@0x251fe0`：两处写 `[rbx+1596]`（0x252a63 / 0x252b43）；`SetParam@0x251e20`（同名异址 `0xc6c60`）
- 模板：N10 三条预合同新闻（上）、`LeaderRequests::SendMetConditionsDuringSeasonNews@0x35d580` → `Send`（0x35e0ba）+ `SetParam`；去重参数 14/15/16（`GAM_procyclist_data.value`）；`SendSponsorObjectiveBlockingNews`；`SendSeasonStartNews`（N41/N31）

### 4.3 训练 / 成长 / 升级

- `Training::NewLevelTest@0x45ca60` → `ComputeProgressionLevel@0x45d230`（另有 `0x45d7d0` 被同时抓到，疑同名重载/相邻抽取，用前回查）；`SetFloatData` 0x45ce36（N18）
- `Training::InitYear`；`ComputeTrainingProgram → SetBlock → GetWeekNumber`（N17）
- `Fitness::InitYear@0x1f8350`（N05）
- `TrainingStages::DayTurn@0x4670f0` → `CharacBonus_Dayturn@0x469d10` → `SetCarac`（N38）
- 潜力：`GenerateNewGens@0x4ab2e0`、`RemoveOldRookies@0x4a7630`、`GetProgressionSlopeZone@0x4e0a60`、`YoungPotentialEvolution@0x4a53a0`、`UpdateTrainingStructure@0x4a9b40`（N14/N19/N40）

### 4.4 士气 / 伤病 / 疲劳 / 比赛日

- `GameProcess_Moral::InsertImpactMoral@0x370500`（5 个 PRG 触发器 + 多调用点）→ `CheckMaxImpact`；`CMoralCyclist::Disable`（N34）
- `ManageInjury@0x33c090`（N21）
- `BashFatigue@0x20ab40`（N20）
- 比赛日感受：N35 的 `iGetRDCPoolValue`（4 档池 + 位提取）、`ComputeMotivation_CheckInRace → ComputeMotivation`、`GetAverageMoraleInBusForRole`

### 4.5 经营 / 赞助 / 球探 / 国家队 / 排名 / 名单

- `GenerateObjectiveRace@0x423a80`（N31）
- `TeamManager::vecStartingYearTeamRanking@0x447c00`（→4×`fGetTeamEvalByRiderType`，类型 3/4/5/6）、`ComputeTeamRankings@0x3a6da0`（N01）
- `NationalTeamRacePreSelectOneTeam@0x37c7f0`、`NationalTeamChoice@0x37bb30`、`MakeNationalTeamsRacesRoster@0x3b3e50`、`iGetMaxCyclistFinalSelection@0x37fd30`（N26）
- `NewInvestmentCyclist@0x345f40`（N45）
- `InitScoutKnwl@0x3d2510 / 0x3d2750`（前者调后者）；`GetKnowledgeTierThreshold`（N30）
- `SkillTree_BuySkill@0x3eb030`（→ `fAdd` + `SendSynchronization`）（N33）
- `UpdateRiderRelations@0x451530`（边界 8/12/13/17/18，阈值 50）、`ChangeTrainerRole`、`FindCoachRelation`（N43）
- `MakeRoster@0x3af320`、`MakeRosterRace3@0x3b1330`、`MakeRosterClassic3@0x3b20e0`、`MakeAIRoster@0x3c6300`、`BuildCyclingPlanningGroup@0x3b6cc0`（N06/N15/N16）
- `SimulatorEngine::PrepareStage@0x3e7f70`、`PrepareRace` → `RegSignal_GetRaceCyclistByTeam::Fire`（0x3e9476）（N44）
- `LibGameManager_DayTurn@0xcce00`；`StarOfTheYear::DayTurn@0x434660`（N32）
- `ClassificationEndStage@0x280d30 → UpdateClassifications@0x283aa0`、`SortStageClassification@0x280b90`、`CleanUpTimeValue@0x2848d0`（N28）
- `CleanUselessDatabaseData@0x25ccf0`（N37）
- 装备：`ScoringMountain@0x314220`、`EquipmentsDayTurn → LaunchAIResearchs / UpdateResearchs`（N36）

### 4.6 数据库访问套路（两边高频）

`DBS_CAccessor::AddJoin / Access / Join / Reset / GetRow / GetNumRows / iGet / iSet / iFind / DeleteRow / DeleteNow / DeleteAllRows / IsKey`、`DBS_CColumn::GetIntData / SetIntData / SetFloatData`、`DBS_CQuery::CreateCondition / Execute`、`DBS_CCondition::AddCondition`。高频记录偏移：`+1596`、`+4192`、`+24/+25` 字节标志、`+32` 有符号比较。

---

## 5. M 45 路速查（主题 / 篇数 / 提及最多的 EXT）

| 路 | 主题 | 篇 | 高频 EXT |
|---|---|---:|---|
| M01 | AI 进攻决策与追击时机 | 71 | 1494 GetCyclistCanAttack(1) · 1526 IsAttackingCyclist(1) · 1499 GetCyclistAttackEffort(1) · 753 CyclistIsAttackingAndHasRoleToShow(1) · 757 DebugAIForceWatchedCyclistAttack(1) |
| M02 | 突围合作与轮换领骑 | 50 | 1503 GetRelayDuration(1) · 1504 SetRelayDuration(2) · 1528 GetCollaborationExplanation(2) · 1529 HasRoleRelayer(1) · 1433 IsBreakaway(1) |
| M03 | 横风阵与赛道风力影响 | 75 | 1460 GetWindSpeed(1) · 1577 SetWeather(1) · 1588 ToggleWindsock(0) · 1683 Map_SendWind(0) |
| M04 | 冲刺火车与终点前选位 | 79 | 1493 GetCyclistCanFollowSprinter(1) · 1522 GetTargetedRiderIndex(2) · 1368 GetMyProCyclistTrainLeaderIndex(0) · 1546 GetRiderPositionInGroup(1) · 1478 GetCyclistCanSprint(1) |
| M05 | 蓝条能量管理与功率分配 | 38 | 792 IRS_GetAiPlus_CyclistPowerSnapshot(2) · 1508 GetCyclistEnergy(1) · 1533 IsCyclistAtMaxPowerWanted(1) · 1590 SetCyclistEffort(2) · 1498 GetCyclistEffort(1) |
| M06 | 集团分组与集团记忆决策 | 66 | 1424 GetGroupFromCyclistIndex(1) · 1421 GetNbGroups(0) · 1430 GetNbCyclistsInGroup(1) · 1535 IsInProCyclistStrategicGroup(1) · 1540 IsStrategicGroupLeader(1) |
| M07 | 摔车、爆胎与赛道随机事件 | 25 | —（无 EXT 映射） |
| M08 | 个人与团队计时赛配合 | 89 | 1523 GetCyclistTTState(1) · 1503 GetRelayDuration(1) · 1504 SetRelayDuration(2) · 1529 HasRoleRelayer(1) · 792 IRS_GetAiPlus_CyclistPowerSnapshot(2) |
| M09 | 比赛战术指令与努力度下发接口 | 42 | 1590 SetCyclistEffort(2) · 1591 SetCyclistFutureEffort(2) · 1157 GiveTacticalOrder(3) · 1158 GiveOrderToTeamMates(3) · 1534 GetSliderEffortAdvice(2) |
| M10 | 模拟比赛引擎与快速模拟规则 | 69 | 1433 IsBreakaway(1) · 1429 GetGroupTimeTotalDelay(1) · 1160 GiveDefaultOrderFromStatus(4) · 1580 InitSimulationStatusAndOrders(2) · 997 GetRiderTypeScore(2) |
| M11 | 财政收支与赛事奖金结算 | 65 | 221 Join_GetNumRows(1) · 239 Join_iGet(3) · 1096 iGetTeamBudgetAnnual(2) · 1663 GetGameMode(0) · 236 Join_szFind(3) |
| M12 | 董事会/经理满意度考核 | 64 | 856 GetSatisfaction(1) · 1073 GetObjectiveSuccessRank(1) · 1104 iGetObjectiveRacePts(1) · 1184 GiveXPBonus(1) · 206 DB_AddRowSpecificKey(4) |
| M13 | 职员团队雇佣与工资 | 50 | 1056 HireStaff(2) · 1055 FireStaff(2) · 233 Join_GetRow(4) · 239 Join_iGet(3) · 246 Join_iSet(4) |
| M14 | 教练分配与训练指导 | 39 | 239 Join_iGet(3) · 246 Join_iSet(4) · 247 Join_fSet(4) · 252 Join_iAdd(4) · 1060 SetTrainerAndExercise(2) |
| M15 | 车队排阵与车队综合管理 | 84 | —（无 EXT 映射） |
| M16 | 赞助商预算与合同生成 | 93 | 1081 iGetSponsorBudget(2) · 1083 iGetSponsorOfferBudget(2) · 1096 iGetTeamBudgetAnnual(2) · 246 Join_iSet(4) · 239 Join_iGet(3) |
| M17 | 赞助商赛季目标生成与达成 | 86 | 1073 GetObjectiveSuccessRank(1) · 1099 iAddObjective(3) · 1104 iGetObjectiveRacePts(1) · 1101 SetSponsorObjectiveType(3) · 1075 iGetSponsorConfidence(2) |
| M18 | 培养投资与属性加成 | 63 | 1315 NewInvestmentCyclist(2) · 1323 GetTeamInvestmentType(2) · 233 Join_GetRow(4) · 221 Join_GetNumRows(1) · 239 Join_iGet(3) |
| M19 | 个人训练排程与时间块 | 62 | 1306 ComputeTrainingProgram(0) · 1307 ClearTrainingProgram(0) · 1247 DateYMD_GetWeekNumber(1) · 254 Join_SetListSize(4) · 255 Join_iListSet(5) |
| M20 | 训练营效果与成本 | 62 | 1125 GetTrainingCampCost(2) · 239 Join_iGet(3) · 246 Join_iSet(4) · 1216 SetDebugCaracValue(3) · 1251 DateYMD_DiffInDay(3) |
| M21 | 体能曲线与峰值目标 | 80 | 1205 GetFitnessPeakValues(2) · 1206 GetCyclistAllPeakCoeffs(2) · 1207 GetCyclistCarac(3) · 84 fclamp(3) · 90 getratio(3) |
| M22 | 潜力、周进步与加点上限 | 33 | —（无 EXT 映射） |
| M23 | 疲劳累积与恢复 | 30 | 1145 GetCyclistFatigue(1) · 869 GetCyclistTrainingFatigue(2) · 1147 GetCyclistFreshness(1) · 1205 GetFitnessPeakValues(2) · 1206 GetCyclistAllPeakCoeffs(2) |
| M24 | 伤病与疾病发生、时长、康复 | 51 | 239 Join_iGet(3) · 246 Join_iSet(4) · 240 Join_fGet(3) · 247 Join_fSet(4) · 221 Join_GetNumRows(1) |
| M25 | 青年车手生成与初始潜力 | 4 | —（无 EXT 映射） |
| M26 | 升级与经验获取 | 21 | —（无 EXT 映射） |
| M27 | 技能树结构与购买消耗 | 56 | 1270 ProCyclistAddPComp(1) · 1271 GetProCyclistPcomp(0) · 1275 BuySkill(1) · 1277 GetSkillUse(1) · 1276 GetSkillLevel(1) |
| M28 | 主将诉求与队友关系 | 37 | —（无 EXT 映射） |
| M29 | 士气与比赛日感受 | 95 | 1150 GetRationalDayFeeling(1) · 1287 Moral_iGetCyclistMoral(1) · 1409 GetDayFeelingsInfos(2) · 1410 Debug_GetDayFeeling(1) · 1247 DateYMD_GetWeekNumber(1) |
| M30 | 车手人气与声望增长 | 20 | 1034 GetPopularityLocalized(1) · 221 Join_GetNumRows(1) · 240 Join_fGet(3) · 247 Join_fSet(4) · 214 DB_GetNumRows(2) |
| M31 | 退役机制与生涯档案 | 35 | 239 Join_iGet(3) · 240 Join_fGet(3) · 1130 SendNewsStageConfirmation(1) · 214 DB_GetNumRows(2) · 246 Join_iSet(4) |
| M32 | 赛历安排与赛事准入 | 79 | 962 ChangeInvitationState(3) · 1136 GetConflictingRaces(4) · 1137 GetCalendarPeriodeInfo(2) · 1134 GetMaxTeamForRace(1) · 995 FindBestCalendar(1) |
| M33 | 比赛报名、邀请与参赛资格 | 39 | 962 ChangeInvitationState(3) · 955 InviteTeams(3) · 915 DayTurn(1) · 1134 GetMaxTeamForRace(1) · 1050 NationalTeamRaceSelect(3) |
| M34 | 赛前阵容准备与号码布分配 | 23 | 914 PrepareStage(0) · 249 Join_iSetAllRows(2) · 282 Query_Execute(1) · 239 Join_iGet(3) · 233 Join_GetRow(4) |
| M35 | 积分、排名与赛果结算 | 84 | 239 Join_iGet(3) · 221 Join_GetNumRows(1) · 205 DB_AddRow(3) · 211 DB_DeleteAllRows(2) · 209 DB_DeleteRow(4) |
| M36 | 国家锦标赛与国家队选拔 | 71 | 1050 NationalTeamRaceSelect(3) · 1051 NationalTeamRaceValidate(2) · 1045 IsNationalTeamsRaces(1) · 1038 GetNumPreSelection(2) · 1153 GetVariantCountry(2) |
| M37 | 途中冲刺积分与年度之星奖项 | 53 | 968 IsValidSprintClassif(3) · 983 GetSprintNumBonus(2) · 978 GetSprintType(2) · 221 Join_GetNumRows(1) · 233 Join_GetRow(4) |
| M38 | 球探派遣与领土观察 | 76 | 1185 AssignScoutToTerritory(2) · 1186 AssignScoutToCyclist(3) · 1190 iGetScoutKnwlLevel(2) · 1191 iGetGlobalKnwlTerritory(2) · 1192 iGetLastDateObservation(1) |
| M39 | 知识与观察度迷雾系统 | 40 | 1272 GetKnowledgeTier(1) |
| M40 | 生涯事件与日常特殊事件 | 73 | —（无 EXT 映射） |
| M41 | 新闻生成、参数标签与投递 | 40 | 280 Operator_szAddCondition(4) · 276 Operator_iAddCondition(4) · 282 Query_Execute(1) · 209 DB_DeleteRow(4) · 283 Query_ExecuteKeepCondition(1) |
| M42 | AI 球队转会引援与选秀模拟 | 34 | —（无 EXT 映射） |
| M43 | 自定义难度与游戏规则系数 | 38 | 918 GetGlobalDifficultyLevel(0) · 1144 GetFitnessPalier(1) · 1151 FitnessRebuildRanks(0) · 736 DebugAIForceFall(1) · 1485 SkillTree_GetFallRisk(0) |
| M44 | 能力评分、星级与档次划分 | 33 | 810 GetCyclistCategory(2) · 809 GetCyclistTypeRiderRank(2) · 997 GetRiderTypeScore(2) · 1214 GetCyclistBestCategoryId(1) · 797 fStarValueToAbility(2) |
| M45 | 读档生命周期与 Mod 挂载点 | 38 | 1141 NotifyLoadGame(0) · 1264 Event_GetEvent(2) · 856 GetSatisfaction(1) · 1797 ProCyclistTriggers_GetFirstTriggerUp(0) · 1798 ProCyclistTriggers_SetFlagDown(1) |

> 8 路无任何 EXT 映射：**M07、M15、M22、M25、M26、M28、M40、M42**（见第 7 节）。

---

## 6. N 45 路速查（首篇主题 / 篇数 / 结论里最硬的符号@RVA）

| 路 | 主题（首篇） | 篇 | 代表符号 |
|---|---|---:|---|
| N01 | 续约身份判定与现有合同的原生调用关系 | 23 | ComputeTeamRankings@0x3a6da0 · ComputeTeamPoints@0x2df000 · IsRenewal@0x2ddab0 |
| N02 | 个人模式合同事件的双调用来源与界面入口初查 | 46 | Tick@0xb3240 · ResolveBlockingNews@0xb5da0 · GetEvent@0x324840 |
| N03 | 谈判接受节点与判定链入口核查 | 20 | BuildJournal@0x34c360 · ComputeInterview@0x351ef0 · OfferAcceptedByCyclist@0x2d2090 |
| N04 | 工资要求入口与薪资分档调用关系 | 35 | GetCyclistCategoryFromRank · GetCyclistRankingValue · GetCyclistRank@0x4d9210 |
| N05 | 合同年限计算与到期处理的原生调用关系 | 40 | InitYear@0x456b90 · BuildRaceCalendar@0x26a810 · CalendarReset@0x263f20 |
| N06 | 签约角色与角色评估的原生调用关系 | 37 | MakeRosterClassic3@0x3b20e0 · FindTeamTacticRoles@0x63cae0 · MakeRoster@0x3af320 |
| N07 | 车队兴趣评估入口与合同偏好调用关系 | 26 | EndStage@0x3cfcf0 · RaceInscription@0x3ce580 · Fire@0xa6900 |
| N08 | 个人模式转会正式生效的原生调用入口 | 27 | AddCyclistToHistory@0x44b600 · ComputeAllTeamValues@0x440b80 · MakeRoster@0x3af320 |
| N09 | 合同激活与旧合同清理的原生入口及调用关系 | 30 | InterSeason@0x35f0c0 · YearTurn_Type · SponsorsInterSeason@0x4012d0 |
| N10 | 预合同逐月变化与通知静态复核 | 70 | ResolveTrigger@0x1bb450 · BuildJournal@0x34c360 · GetQueenStageInfo@0x34fbc0 |
| N11 | 合同忠诚与拒绝冷却静态研究 | 23 | YearTurn_Type · InterSeason@0x35f0c0 · SponsorsInterSeason@0x4012d0 |
| N12 | 转会验证原生调用入口与队伍人数限制线索 | 26 | MakeRoster@0x3af320 · MakeNationalTeamsRacesRoster@0x3b3e50 · MakeRosterClassic3@0x3b20e0 |
| N13 | 预算变化入口与赞助预算计算链 | 49 | ComputeCheckPointsPrizes@0x32c770 · GetPrimes@0x32f380 · GetClassif@0x32fb40 |
| N14 | 青年队续约入口与选秀调用关系 | 39 | GenerateNewGens@0x4ab2e0 · InitLimitCharac@0x2f2c10 · YoungPotentialEvolution@0x4a53a0 |
| N15 | 退役计算与年度退役处理的原生调用关系 | 39 | BuildCyclingPlanningGroup@0x3b6cc0 · RosterYearTurn@0x3b4b00 · BuildCyclistHierarchy@0x3b50b0 |
| N16 | 候选筛选与 AI 球队意向名单的原生调用关系 | 40 | BuildCyclingPlanningGroup@0x3b6cc0 · GetCyclistId@0x4bd200 · RosterPrepareRace@0x3bad00 |
| N17 | 训练年度初始化、安排数据与日推进调用关系 | 35 | Create_ProcyclistTrainingBadWeather@0x341cc0 · Init@0x465e60 · DayTurn@0x1ef5b0 |
| N18 | 个人模式经验奖励与升级计算的原生调用关系 | 27 | NewLevelTest · fGetLevelUpTypeRiderRatio@0x462dc0 · ComputeProgressionLevel |
| N19 | 潜力初始化、属性进步计算与原生调用入口 | 39 | YoungPotentialEvolution@0x4a53a0 · ComputeProgressionLevel · GetCaracProfile@0x1fada0 |
| N20 | 疲劳累积与恢复的原生调用入口 | 36 | PreStage@0x1f9150 · ComputeCyclistDayFeelings@0x2f7330 · fComputeGainPrepa@0x1f4ca0 |
| N21 | 伤病创建入口与可参赛条件的原生调用关系 | 38 | ManageInjury@0x33c090 · SetCyclistInjury@0x338310 · RemoveCyclistInjury@0x339fb0 |
| N22 | 状态变化与赛季目标的原生调用入口 | 40 | m_fnConsoleAction@0x1ff090 · GetNextRaceObjective@0x4d30c0 · InitFitnessPeak@0x1f2ec0 |
| N23 | 车手角色评价与排名处理的原生调用入口 | 36 | UpdateRankings@0x3a4680 · GetCyclistFromRanking · Init@0x39d6f0 |
| N24 | 车队领袖类型与比赛战术规则的双入口 | 32 | ComputeLeadersForCiblage@0x1d33e0 · AITFindTeamTactics@0x649e80 · ComputeRiderCollaborationType@0x5f2900 |
| N25 | 比赛能量循环与补给调用关系复核 | 8 | ComputeMaxPowerToSaveEnergy@0x5e6d90 · OneLoopEnergyValues@0xbe0b0 · GetEnergyRatioWithFreshness@0x68afd0 |
| N26 | 国家队单队预选与名单人数调用关系 | 54 | ChooseChampionshipVariant@0x37ff90 · NationalTeamRacePreSelectOneTeam@0x37c7f0 · CleanRostersColliding@0x3852f0 |
| N27 | 比赛报名入口与车队邀请状态调用关系 | 48 | DayTurn@0x2e8de0 · ResolveInvitationDemands@0x1c7690 · GetCollindingRaces@0x386a30 |
| N28 | 赛段结算入口与排名处理的直接调用关系 | 32 | EndStage@0x355970 · SendEndStageClassificationStat@0x290d50 · UpdateClassificationNormalAndTT@0x283e50 |
| N29 | 积分与赛季排名的原生调用入口初核 | 40 | ComputeCountryPoints@0x3a6160 · GetBestTeammateClassificationRank@0x366530 · SendEndStageClassificationStat@0x290d50 |
| N30 | 球探观察与知识等级更新的原生调用入口复核 | 45 | m_fnConsoleAction@0x358b80 · InitScoutKnwl · SetTerritoryKnwl@0x3df4e0 |
| N31 | 赞助目标与合同事件的原生调用关系 | 39 | GenerateSponsorRaceImportance@0x421d70 · iGetObjectiveSuccessRank@0x426a60 · SendSponsorObjectiveBlockingNews@0x42d780 |
| N32 | 时间推进与跨日事件的首批调用关系 | 42 | DayTurn@0x434660 · Fire@0xa6900 · GetEvent@0x324840 |
| N33 | 个人技能购买与技能等级调用关系 | 33 | InitSkills@0x3ed080 · SkillTree_BuySkill@0x3eb030 · m_fnConsoleAction@0x3ebca0 |
| N34 | 车手士气影响插入与最大影响检查 | 36 | InitMapMoralImpact@0x3698e0 · InsertImpactMoral@0x370500 · Disable@0x231210 |
| N35 | 车手比赛日感受的赛段计算、个人计算与取值调用 | 46 | m_fnConsoleAction@0x2fa520 · ComputeMotivation_CheckInRace@0x2f8730 · ComputeMotivation@0x2f8190 |
| N36 | 装备研发与属性加成静态研究 | 28 | InitEquipements@0x30c960 · ComputeBestEquipment@0x2fed70 · ScoringMountain@0x314220 |
| N37 | 赛历范围构建与不可参赛赛事的调用关系 | 36 | CleanUselessDatabaseData@0x25ccf0 · GetSubscribeRule@0x5043c0 · GetVectorRaceClassFromCategory@0x504100 |
| N38 | 训练营安排判定与车手效果查询的原生调用证据 | 35 | GetCyclistTrainingCaracBonus@0x4eca50 · CharacBonus_Dayturn@0x469d10 · FinishStage@0x4f46e0 |
| N39 | 经理满意度的周推进、目标计算与数据访问 | 46 | SynchronizeObjectiveData@0x362fa0 · InterSeason@0x35f0c0 · GetFirstNonTTStageNumber@0x366ea0 |
| N40 | 青年车手年度生成与潜力成长的原生调用关系 | 49 | UpdateTrainingStructure@0x4a9b40 · GenerateNewGens@0x4ab2e0 · YoungPotentialEvolution@0x4a53a0 |
| N41 | 主将队友诉求的反馈检查与新闻调用 | 48 | SendMetConditionsDuringSeasonNews@0x35d580 · CheckTeammateRequestNews@0x35c260 · SendSeasonStartNews@0x35cc50 |
| N42 | 车手人气等级调用链与变化相关入口 | 32 | UpdateCyclingPopularity@0x28fbd0 · ObjectifCatched@0x38e050 · EndStage@0x355970 |
| N43 | 教练初始分配与训练修正共用关系查找函数 | 41 | UpdateRiderRelations@0x451530 · FindCoachRelation@0x4559a0 · ChangeTrainerRole@0x454ec0 |
| N44 | 模拟比赛与赛前准备的原生调用关系 | 29 | PrepareStage@0x3e7f70 · FindRaceEquipment@0x3154f0 · EquipmentsPreraceInit@0x311e10 |
| N45 | 车手培养投入的车队类型评估、AI 分配与属性加成 | 55 | NewInvestmentCyclist@0x345f40 · ComputeInvestmentCyclistIA@0x348fa0 · AIInvestment@0x347eb0 |

> 完整 1397 条符号→RVA 见 **附录 B**；按路/按地址都能 grep。

---

## 7. M 无 EXT 的 8 路 ↔ N 批对应取证

| M 无 EXT 路 | N 批对应 |
|---|---|
| M07 摔车 | N 批**无**对应（N21 只有伤病/健康） |
| M15 车队管理 | N13 预算、N45 培养投入、N08 车队历史 |
| M22 潜力 | N19 潜力初始化/进步、N40 潜力成长 |
| M25 青训 | N14 选秀/青年队、N40 生成 |
| M26 升级 | N17 训练、N18 经验/升级 |
| M28 主将诉求 | N41 主将诉求/新闻、N23 角色评价 |
| M40 事件 | N02 `GameProcess_Event`、N05 事件初始、N32 跨日事件 |
| M42 转会 AI | N14 选秀、N16 AI 意向名单、N45 AI 投入 |

**用法**：这 8 路在 M 里没 EXT 映射 ≠ 不能做，只是还没人把原生函数对到 EXT 上。N 批给了原生函数和 RVA，去附录 A 用同义名（`manager_`/`GameManager_` 前缀）找候选 EXT 即可。

---

## 8. 坑与禁忌（少踩一个省半天）

1. **同名异址 26 组**，最坑的：`GM2_News::SetParam` `0x251e20`/`0xc6c60`、`CEvent::NewEvent` `0x4c11c0`/`0x4c0e60`、`InitScoutKnwl` `0x3d2510`/`0x3d2750`、`ComputeProgressionLevel` `0x45d230`/`0x45d7d0`、`NewLevelTest` `0x45ca60`/`0x45d7d0`、`DBS_CQuery::SelectTable` `0x7bdea0`/`0x7be0c0`、`CFitnessProfile_OneOff::NotifyRaceEnergySpent` vs `CFitnessProfile::NotifyRaceEnergySpent`。完整 26 组：附录 B 里地址含 `/` 的行。
2. **RVA 抽取有假阳性**：附录 B 有 26 条多地址，其中部分是「表格相邻函数被同一正则抓到」的假象（如 `NewLevelTest` 的 `0x45d7d0`）。**用前回查原报告**。
3. **N 批没有 VM 证据**：别把 N 的函数清单当接口清单；N 只说明"游戏内部这么算"。
4. 报告是 **520 条指令窗口** 的静态片段 + 自我复核，`[未解决]` 常驻（N 2063 / M 3082），不是结论书；`[直接]` 也常仅指"存在这次调用/这条写入"。
5. **Phase 151「Default 先挂」已证伪**；脚本包只放 `~mods`。
6. **别用「Hide→Show」猜 UI 可见性**（Phase 153 的教训）。
7. **PDB 主线 651–685（`CLog` 日志重入等）与玩法无关**，别再投入；`docs/GAMEPLAY_CONTRACTS.md` 的 DLL 补丁路线是另一条线，和 VM 不通用。
8. **A 层（A01–A32）与 D 层（D01–D16）是离线账本/JS 原型**，没进游戏；`development/status.json` 显示多数暂停。
9. **`ref-vm-ext-safe.md` 在 `<NATIVE>/M01/src/`**（16:12 版，1574 条 EXT：编号/名称/实测参数数/示例调用脚本）；同目录还有 `ref-db-columns-safe.md`。12:40 时它不在目录里（`find` 为空），午后已落盘——以后查 EXT 先看它、`pcm32/vm_ext/EXT-295.md`（压栈顺序推断）和本文附录 A。
10. M 还在长（16:21 running 8），**篇数/统计是快照**；只信结论原文，别信旧快照的本数。

---

## 9. 未解决 & 建议的下一步（按性价比）

- **P0（只读 EXT 接进 nego-mod，几乎零风险）**：谈判/选队界面显示 `1145 Fatigue`、`1147 Freshness`、`1287 Moral`、`1034 Popularity`、`814 星级`、`810 档位`、`918 难度`、`1081/1096 预算`、`1460 风速`；按 `918` 调耐心/兴趣系数（M43 CustomOption）。
- **P1（补取证，决定 nego-mod 第二/第三个功能）**：
  1. 签约/解约后处理：A13 `SendSynchronization`、A14 解约后果、利息/士气/预算结算（N 的 `Satisfaction::NotifyLoadGame` 与 4.1 链可当证据起点）；
  2. `iRole` 写后谁消费（M28 `881–883`/`1291–1293`、M15、M09）；
  3. 兴趣表谁写（N01 的 `SaveWishesToDatabase` / `IsRenewal`）；
  4. 月薪是否真按月结算（M11/M19）；
  5. 拒绝冷却的"加"在哪（4.1）。
- **P2**：训练周期里程碑从 D 系列 JS 搬成 VM 模块（`1297–1302`/`1309`/`1296`/`876`/`860`/`866`，另有新看到的 `1700 ComputeProgression(6)`），并进 nego-mod 的同一个 pak（同 PCM.cxe 只能挂一个）。
- **研究侧**：别再加 M/N 新路，先把上面 3 问（签约后处理 / 角色消费 / 兴趣表写者）收口；新路只开"能对到 EXT"的。

---

## 10. 怎么定位/重跑（别全量重扫）

- 想读某路最新一篇：`<NATIVE>/<lane>/reports/` 最后一个文件；M 也可看 `<NATIVE>/SUMMARY.md` 对应段。
- 只看某路压缩摘录：`build/native_digest/Mxx.txt` / `Nxx.txt`（每篇 4 行：标题 + 直接 + 其余 + hex 数）；`latest2*.txt`（每路最近两篇原文结论）；`highlights*.txt`（每路最硬事实）。
- 机器可读：`tools/native_digest/summary.json`（M 每路篇数/统计/EXT）、`summary_n.json`（N）、`n_symbols_rva.json`（1397 符号）、`lanesym_n.json`（N 每路高频名）。
- 重生成（在仓库根目录跑，需 `.venv`）：
  ```powershell
  $P = "C:\Users\ice\Documents\Codex\2026-12-27\https-free-pirten-com-keys-https\work\fish-watch\cli-pair\pcm32\native"
  .\.venv\Scripts\python.exe -I -B -X utf8 tools\native_digest\extract.py   $P   # M：每路摘录 + summary.json（写 build/native_digest/）
  .\.venv\Scripts\python.exe -I -B -X utf8 tools\native_digest\extract_n.py $P   # N 同上
  .\.venv\Scripts\python.exe -I -B -X utf8 tools\native_digest\latest2.py   $P   # 每路最近两篇
  .\.venv\Scripts\python.exe -I -B -X utf8 tools\native_digest\latest2_n.py $P
  .\.venv\Scripts\python.exe -I -B -X utf8 tools\native_digest\highlights.py   $P
  .\.venv\Scripts\python.exe -I -B -X utf8 tools\native_digest\highlights_n.py $P
  .\.venv\Scripts\python.exe -I -B -X utf8 tools\native_digest\_gen_tables.py $P  # 三张表（输出 build/native_digest/_*.txt）
  ```
- 相关旧文档（可按需读，但本文件已含要点）：`docs/native-research-2026-12-31.md`（A/D/整合层状态与六条链）、`docs/native-M-series-deep-read-2026-12-31.md`（M 逐路盘点）、`docs/native-N-series-deep-read-2026-12-31.md`（N 逐路盘点）。

---

## 附录 A：M 批 EXT 全表（295 条，来自各篇「VM 可达性」表）

> 下表是 12:24 快照的 295 条；16:20 已达 **319** 条，新增 24 条列在 §11.2（未并入下表）。全量原始字典见 `<NATIVE>/M01/src/ref-vm-ext-safe.md`（1574 条）。

| EXT | 名称 | 参数 | 提及次数 | 出现路（前 4） |
|---:|---|---:|---:|---|
| 17 | `ScriptConsoleInsert` | 1 | 1 | M08 |
| 19 | `SetDetailedSimulation` | 1 | 2 | M10 |
| 80 | `fmin` | 2 | 1 | M21 |
| 81 | `fmax` | 2 | 1 | M21 |
| 84 | `fclamp` | 3 | 11 | M01,M04,M05,M21 |
| 85 | `iclamp` | 3 | 1 | M05 |
| 90 | `getratio` | 3 | 5 | M01,M21 |
| 91 | `getbetween` | 3 | 5 | M01,M21 |
| 143 | `XML_DeleteChildren` | 1 | 1 | M06 |
| 177 | `Database_SendSynchronization` | 1 | 5 | M20,M36,M41 |
| 205 | `DB_AddRow` | 3 | 10 | M12,M13,M23,M35 |
| 206 | `DB_AddRowSpecificKey` | 4 | 7 | M12,M13,M35,M36 |
| 209 | `DB_DeleteRow` | 4 | 14 | M13,M29,M31,M35 |
| 210 | `DB_DeleteNow` | 2 | 9 | M13,M29,M31,M36 |
| 211 | `DB_DeleteAllRows` | 2 | 9 | M31,M35,M36,M41 |
| 212 | `DB_IsKey` | 3 | 7 | M12,M29,M31,M35 |
| 214 | `DB_GetNumRows` | 2 | 16 | M10,M11,M12,M18 |
| 217 | `Column_GetName` | 3 | 1 | M32 |
| 221 | `Join_GetNumRows` | 1 | 29 | M10,M11,M12,M13 |
| 228 | `Join_Sort` | 2 | 5 | M34,M35 |
| 233 | `Join_GetRow` | 4 | 25 | M11,M13,M18,M20 |
| 235 | `Join_iFind` | 3 | 3 | M36 |
| 236 | `Join_szFind` | 3 | 3 | M11,M13 |
| 237 | `Join_iListFind` | 4 | 1 | M17 |
| 239 | `Join_iGet` | 3 | 56 | M02,M10,M11,M12 |
| 240 | `Join_fGet` | 3 | 9 | M24,M30,M31,M38 |
| 241 | `Join_szGet` | 3 | 9 | M13,M20,M31,M33 |
| 242 | `Join_GetListSize` | 3 | 4 | M19,M20,M33,M35 |
| 243 | `Join_iListGet` | 4 | 3 | M19,M35 |
| 246 | `Join_iSet` | 4 | 43 | M02,M10,M12,M13 |
| 247 | `Join_fSet` | 4 | 10 | M14,M24,M30,M31 |
| 248 | `Join_szSet` | 4 | 3 | M19,M36 |
| 249 | `Join_iSetAllRows` | 2 | 9 | M10,M13,M31,M34 |
| 252 | `Join_iAdd` | 4 | 1 | M14 |
| 254 | `Join_SetListSize` | 4 | 4 | M19,M33 |
| 255 | `Join_iListSet` | 5 | 3 | M19,M34 |
| 258 | `Join_GetLastTableColumnId` | 1 | 3 | M20,M31 |
| 259 | `DatabaseSubset_Clear` | 1 | 1 | M35 |
| 262 | `Subset_SelectTable2` | 2 | 4 | M24,M34,M35 |
| 263 | `Subset_SelectColumn` | 2 | 2 | M24,M35 |
| 264 | `Subset_SelectAllRows` | 2 | 2 | M24,M34 |
| 265 | `Subset_SelectAllColumns` | 2 | 2 | M34,M35 |
| 269 | `Query_Constructor` | 1 | 1 | M41 |
| 271 | `Query_Select` | 2 | 1 | M41 |
| 272 | `Query_SetRootOperator` | 2 | 1 | M33 |
| 273 | `Query_GetRootOperator` | 1 | 1 | M33 |
| 275 | `Operator_Add_OperatorCondition` | 2 | 4 | M13,M33,M41 |
| 276 | `Operator_iAddCondition` | 4 | 18 | M13,M24,M31,M33 |
| 280 | `Operator_szAddCondition` | 4 | 8 | M41 |
| 282 | `Query_Execute` | 1 | 22 | M13,M24,M31,M33 |
| 283 | `Query_ExecuteKeepCondition` | 1 | 7 | M33,M41 |
| 286 | `Table_GetNumRows` | 2 | 7 | M10,M11,M12,M18 |
| 288 | `Table_GetRow` | 5 | 1 | M18 |
| 290 | `Query_SelectWhereIntEqual` | 3 | 3 | M13,M35,M37 |
| 291 | `Query_SelectWhereIntDifferent` | 3 | 1 | M13 |
| 295 | `Query_SelectWhereIntLessThan` | 3 | 1 | M37 |
| 298 | `Query_SelectTable` | 2 | 5 | M24,M35,M41 |
| 301 | `Join_Constructor` | 2 | 1 | M35 |
| 525 | `EvalFormatedString` | 2 | 2 | M41 |
| 703 | `GetCurrentStageID` | 0 | 5 | M29,M35 |
| 718 | `IRS_GetCyclistSplineLine` | 1 | 3 | M01 |
| 726 | `IRS_GetCyclistEffort` | 2 | 7 | M01,M04,M05,M09 |
| 729 | `IRS_GetProCyclistEscapeDistanceInE1` | 0 | 3 | M01,M30 |
| 734 | `IndividualOrder` | 7 | 8 | M04,M09 |
| 736 | `DebugAIForceFall` | 1 | 1 | M43 |
| 742 | `CyclistIsMarlouAndHasTypeToShow` | 1 | 10 | M01,M02 |
| 743 | `CyclistIsElectronAndHasTypeToShow` | 1 | 1 | M01 |
| 744 | `CyclistIsSprinterAndHasTypeToShow` | 1 | 2 | M01,M04 |
| 749 | `CyclistIsPuncherAndHasTypeToShow` | 1 | 1 | M10 |
| 752 | `CyclistIsRelayerAndHasRoleToShow` | 1 | 18 | M02,M08 |
| 753 | `CyclistIsAttackingAndHasRoleToShow` | 1 | 16 | M01 |
| 757 | `DebugAIForceWatchedCyclistAttack` | 1 | 16 | M01 |
| 783 | `IRS_SendServerDataToClient` | 1 | 3 | M08 |
| 785 | `IRS_RequestRiderTTStart` | 1 | 7 | M08 |
| 786 | `IRS_RequestTeamTTStart` | 1 | 8 | M08 |
| 792 | `IRS_GetAiPlus_CyclistPowerSnapshot` | 2 | 35 | M01,M05,M06,M08 |
| 793 | `IRS_GetAiPlus_CyclistTacticSnapshot` | 2 | 7 | M01,M05,M09 |
| 794 | `GetNumLeaderTypes` | 0 | 2 | M01,M09 |
| 795 | `GetLeaderTypeName` | 1 | 2 | M01,M09 |
| 796 | `GetRiderLeaderType` | 1 | 2 | M01,M09 |
| 797 | `GetRiderLeaderTypeBitField` | 1 | 6 | M01,M09,M44 |
| 809 | `GameManager_GetCyclistTypeRiderRank` | 2 | 3 | M44 |
| 810 | `GameManager_GetCyclistCategory` | 2 | 4 | M44 |
| 814 | `GameManager_fAbilityToStarValue` | 1 | 2 | M38,M44 |
| 815 | `GameManager_fStarValueToAbility` | 2 | 1 | M44 |
| 836 | `GameManager_StageDataList_GetVariant` | 2 | 5 | M36 |
| 841 | `GetIntArrayData` | 2 | 1 | M44 |
| 856 | `GetSatisfaction` | 1 | 32 | M12,M45 |
| 869 | `GameManager_GetCyclistTrainingFatigue` | 2 | 8 | M19,M23 |
| 897 | `EquipmentsPreraceInit` | 1 | 1 | M45 |
| 904 | `GameManager_GetEquipmentRatioScore` | 3 | 1 | M45 |
| 910 | `GameManager_CreateU23Team` | 3 | 2 | M32 |
| 912 | `NotifyLoadSavedRace` | 1 | 3 | M45 |
| 914 | `GameManager_PrepareStage` | 0 | 7 | M10,M34 |
| 915 | `GameManager_DayTurn` | 1 | 17 | M12,M20,M21,M32 |
| 918 | `GameManager_GetGlobalDifficultyLevel` | 0 | 2 | M43 |
| 932 | `fn_bRessourceManager_UpdateCdiFile` | 0 | 1 | M44 |
| 955 | `GameManager_InviteTeams` | 3 | 16 | M32,M33,M36 |
| 962 | `GameManager_ChangeInvitationState` | 3 | 29 | M32,M33,M36 |
| 968 | `GameManager_IsValidSprintClassif` | 3 | 4 | M37 |
| 970 | `GameManager_GetStageDistance` | 1 | 1 | M01 |
| 972 | `GameManager_GetStageType` | 1 | 7 | M11,M12,M23,M30 |
| 973 | `GameManager_IsTimeTrialType` | 1 | 2 | M12 |
| 975 | `GameManager_GetStageTypeName` | 1 | 1 | M30 |
| 978 | `GameManager_GetSprintType` | 2 | 3 | M10,M37 |
| 979 | `GameManager_GetSprintName` | 2 | 1 | M10 |
| 981 | `GameManager_GetSprintPos` | 2 | 1 | M10 |
| 983 | `GameManager_GetSprintNumBonus` | 2 | 4 | M37 |
| 989 | `GameManager_SetFavorisForStage` | 1 | 5 | M10,M34 |
| 995 | `GameManager_FindBestCalendar` | 1 | 4 | M32 |
| 997 | `GameManager_GetRiderTypeScore` | 2 | 6 | M10,M44 |
| 1032 | `GameManager_GetRankingLastUpdate` | 0 | 4 | M35 |
| 1034 | `GameManager_GetPopularityLocalized` | 1 | 8 | M30,M32 |
| 1037 | `GameManager_GetNumFinalSelection` | 2 | 6 | M36 |
| 1038 | `GameManager_GetNumPreSelection` | 2 | 7 | M36 |
| 1039 | `GameManager_GetNumTitulaires` | 2 | 3 | M36 |
| 1045 | `GameManager_IsNationalTeamsRaces` | 1 | 24 | M32,M33,M36 |
| 1049 | `GameManager_IsDetailedSimulationRace` | 1 | 1 | M10 |
| 1050 | `GameManager_NationalTeamRaceSelect` | 3 | 31 | M32,M33,M36 |
| 1051 | `GameManager_NationalTeamRaceValidate` | 2 | 30 | M32,M33,M36 |
| 1053 | `GameManager_GetHumanTeam` | 0 | 2 | M08,M13 |
| 1055 | `GameManager_FireStaff` | 2 | 4 | M13 |
| 1056 | `GameManager_HireStaff` | 2 | 10 | M13 |
| 1060 | `GameManager_SetTrainerAndExercise` | 2 | 1 | M14 |
| 1073 | `GameManager_GetObjectiveSuccessRank` | 1 | 21 | M12,M17,M30 |
| 1075 | `GameManager_iGetSponsorConfidence` | 2 | 4 | M17 |
| 1081 | `GameManager_iGetSponsorBudget` | 2 | 6 | M16 |
| 1083 | `GameManager_iGetSponsorOfferBudget` | 2 | 5 | M16 |
| 1085 | `GameManager_SponsorAcceptContract` | 2 | 1 | M16 |
| 1086 | `GameManager_SponsorNewFakeContract` | 5 | 2 | M16 |
| 1092 | `GameManager_GetTeamSponsorByYear` | 3 | 3 | M16,M17 |
| 1096 | `GameManager_iGetTeamBudgetAnnual` | 2 | 9 | M11,M16 |
| 1099 | `GameManager_iAddObjective` | 3 | 7 | M17 |
| 1100 | `GameManager_RemoveSponsorObjective` | 1 | 1 | M17 |
| 1101 | `GameManager_SetSponsorObjectiveType` | 3 | 6 | M17 |
| 1104 | `GameManager_iGetObjectiveRacePts` | 1 | 17 | M12,M17,M30 |
| 1113 | `GetIsInterSeason` | 1 | 5 | M12,M13,M31 |
| 1121 | `StressTestFormatString` | 0 | 1 | M05 |
| 1125 | `GameManager_GetTrainingCampCost` | 2 | 13 | M20 |
| 1129 | `GameManager_CancelStage` | 1 | 3 | M20 |
| 1130 | `GameManager_SendNewsStageConfirmation` | 1 | 6 | M20,M31,M41 |
| 1133 | `GameManager_GetIsWorldChampionship` | 1 | 4 | M36 |
| 1134 | `GameManager_GetMaxTeamForRace` | 1 | 12 | M32,M33 |
| 1136 | `GameManager_GetConflictingRaces` | 4 | 9 | M32,M33 |
| 1137 | `GameManager_GetCalendarPeriodeInfo` | 2 | 10 | M32,M33 |
| 1138 | `GameManager_GetMaxAllowedFronts` | 1 | 1 | M32 |
| 1141 | `GameManager_NotifyLoadGame` | 0 | 14 | M12,M19,M45 |
| 1144 | `GameManager_GetFitnessPalier` | 1 | 2 | M23,M43 |
| 1145 | `GameManager_GetCyclistFatigue` | 1 | 10 | M23,M29 |
| 1147 | `GameManager_GetCyclistFreshness` | 1 | 8 | M05,M23 |
| 1148 | `GetWeeklyProgression` | 2 | 3 | M12,M19 |
| 1150 | `GameManager_GetRationalDayFeeling` | 1 | 12 | M29 |
| 1151 | `GameManager_FitnessRebuildRanks` | 0 | 2 | M21,M43 |
| 1153 | `GameManager_GetVariantCountry` | 2 | 6 | M36 |
| 1154 | `GameManager_GetVariantCountryFromCDS` | 1 | 5 | M36 |
| 1157 | `GiveTacticalOrder` | 3 | 16 | M01,M09,M10 |
| 1158 | `GiveOrderToTeamMates` | 3 | 11 | M04,M09,M10 |
| 1160 | `GiveDefaultOrderFromStatus` | 4 | 10 | M09,M10 |
| 1184 | `GiveXPBonus` | 1 | 3 | M12 |
| 1185 | `GameManager_AssignScoutToTerritory` | 2 | 7 | M13,M38 |
| 1186 | `GameManager_AssignScoutToCyclist` | 3 | 6 | M38 |
| 1187 | `GameManager_iGetScoutWorkload` | 1 | 2 | M38 |
| 1188 | `GameManager_iGetScoutOnTerritory` | 2 | 2 | M38 |
| 1189 | `GameManager_DecriptFameScoutWorkload` | 2 | 1 | M13 |
| 1190 | `GameManager_iGetScoutKnwlLevel` | 2 | 7 | M13,M38 |
| 1191 | `GameManager_iGetGlobalKnwlTerritory` | 2 | 6 | M38 |
| 1192 | `GameManager_iGetLastDateObservation` | 1 | 6 | M38 |
| 1205 | `GetFitnessPeakValues` | 2 | 14 | M21,M23 |
| 1206 | `GetCyclistAllPeakCoeffs` | 2 | 11 | M21,M23 |
| 1207 | `GetCyclistCarac` | 3 | 7 | M08,M20,M21 |
| 1214 | `GetCyclistBestCategoryId` | 1 | 2 | M44 |
| 1215 | `GetCyclistRankingValue` | 3 | 2 | M37,M44 |
| 1216 | `SetDebugCaracValue` | 3 | 4 | M20 |
| 1219 | `GameManager_fGetPotentialTypeRider` | 2 | 1 | M38 |
| 1223 | `GameManager_iGetLastStageFinishOfRace` | 1 | 1 | M10 |
| 1234 | `DateYMD_GetCurrentDate` | 0 | 7 | M10,M11,M12,M19 |
| 1235 | `DateYMD_GetCurrentYear` | 0 | 4 | M10,M12,M36 |
| 1236 | `DateYMD_GetCurrentMonth` | 0 | 1 | M10 |
| 1237 | `DateYMD_GetCurrentDay` | 0 | 1 | M10 |
| 1240 | `DateYMD_AddMonth` | 2 | 1 | M23 |
| 1241 | `DateYMD_AddDay` | 2 | 7 | M11,M20,M23,M31 |
| 1247 | `DateYMD_GetWeekNumber` | 1 | 14 | M12,M19,M29 |
| 1251 | `DateYMD_DiffInDay` | 3 | 4 | M20 |
| 1254 | `DateYMD_GetMaxDayOfMonth` | 1 | 5 | M20,M23 |
| 1255 | `DateYMD_NextWeek` | 1 | 1 | M12 |
| 1263 | `Event_GetEventDate` | 3 | 2 | M31,M32 |
| 1264 | `Event_GetEvent` | 2 | 10 | M16,M31,M45 |
| 1268 | `Event_GetEventByRep` | 3 | 2 | M17,M45 |
| 1270 | `GameManager_ProCyclistAddPComp` | 1 | 8 | M27 |
| 1271 | `GameManager_GetProCyclistPcomp` | 0 | 8 | M27 |
| 1272 | `GameManager_GetKnowledgeTier` | 1 | 2 | M27,M39 |
| 1275 | `GameManager_BuySkill` | 1 | 8 | M27 |
| 1276 | `GameManager_GetSkillLevel` | 1 | 6 | M27 |
| 1277 | `GameManager_GetSkillUse` | 1 | 8 | M27 |
| 1278 | `GameManager_SkillTree_MentalBonus` | 0 | 1 | M19 |
| 1287 | `GameManager_Moral_iGetCyclistMoral` | 1 | 11 | M29 |
| 1294 | `GameManager_GetNextCyclistObjective` | 2 | 1 | M30 |
| 1306 | `GameManager_ComputeTrainingProgram` | 0 | 15 | M19 |
| 1307 | `GameManager_ClearTrainingProgram` | 0 | 15 | M19 |
| 1310 | `GameManager_iGetRemainingTarget` | 1 | 1 | M19 |
| 1315 | `GameManager_NewInvestmentCyclist` | 2 | 20 | M18,M31 |
| 1323 | `GameManager_GetTeamInvestmentType` | 2 | 19 | M18 |
| 1368 | `IRC_GetMyProCyclistTrainLeaderIndex` | 0 | 14 | M04 |
| 1375 | `IRC_IsRaceTimeTrial` | 0 | 3 | M08 |
| 1379 | `IRC_SelectCyclistInWindow` | 5 | 1 | M01 |
| 1387 | `IRC_GetCyclistIDFromIndex` | 1 | 3 | M08 |
| 1388 | `IRC_GetCyclistIndexFromID` | 1 | 3 | M08 |
| 1390 | `IRC_GetTeamNumCyclists` | 1 | 2 | M08 |
| 1393 | `IRC_GetCyclistTeamIndexFromIndex` | 1 | 3 | M08 |
| 1394 | `IRC_GetCyclistIndexInTeam` | 1 | 3 | M08 |
| 1395 | `IRC_GetInTeamSortedCyclistIndexInTeam` | 2 | 1 | M08 |
| 1397 | `IRC_GetCyclistClassificationValue` | 2 | 1 | M35 |
| 1398 | `IRC_GetCyclistClassificationRank` | 2 | 4 | M12,M35 |
| 1409 | `IRC_GetDayFeelingsInfos` | 2 | 9 | M29 |
| 1410 | `IRC_Debug_GetDayFeeling` | 1 | 5 | M29 |
| 1421 | `IRC_GetNbGroups` | 0 | 20 | M06,M10 |
| 1422 | `IRC_GetGroupName` | 1 | 1 | M06 |
| 1424 | `IRC_GetGroupFromCyclistIndex` | 1 | 25 | M06,M08,M10 |
| 1427 | `IRC_GetActiveGroupIndex` | 0 | 1 | M04 |
| 1429 | `IRC_GetGroupTimeTotalDelay` | 1 | 15 | M01,M06,M10 |
| 1430 | `IRC_GetNbCyclistsInGroup` | 1 | 19 | M04,M06,M08 |
| 1433 | `IRC_IsBreakaway` | 1 | 33 | M01,M02,M10,M30 |
| 1434 | `IRC_IsFavoriteGroup` | 1 | 7 | M01,M06,M10 |
| 1435 | `IRC_IsMainGroup` | 1 | 4 | M06 |
| 1445 | `IRC_GetNbSprints` | 0 | 1 | M04 |
| 1446 | `IRC_GetSprintPosition` | 1 | 5 | M04 |
| 1448 | `IRC_GetIsMountainSprint` | 1 | 8 | M01,M04 |
| 1449 | `IRC_SetSprintClassification` | 3 | 1 | M37 |
| 1451 | `IRC_GetCyclistFromSprintRank` | 2 | 3 | M10 |
| 1452 | `IRC_GetCyclistTimeFromSprintRank` | 2 | 2 | M10 |
| 1453 | `IRC_GetSprintDeltaTimeFromCyclist` | 2 | 1 | M01 |
| 1454 | `IRC_GetSprintRankFromCyclist` | 2 | 4 | M10 |
| 1458 | `IRC_GetEndOfRace` | 0 | 1 | M01 |
| 1460 | `IRC_GetWindSpeed` | 1 | 7 | M01,M03 |
| 1466 | `IRC_GetActiveCyclistSplineAngle` | 1 | 1 | M01 |
| 1468 | `IRC_GetCyclistSplinePosition` | 1 | 4 | M01,M04 |
| 1478 | `IRC_GetCyclistCanSprint` | 1 | 7 | M04 |
| 1484 | `IRC_IsStunnedByProCyclistStealthSkill` | 1 | 3 | M01 |
| 1485 | `IRC_SkillTree_GetFallRisk` | 0 | 1 | M43 |
| 1492 | `IRC_SkillTree_getUseNumber` | 1 | 2 | M27 |
| 1493 | `IRC_GetCyclistCanFollowSprinter` | 1 | 28 | M01,M04 |
| 1494 | `IRC_GetCyclistCanAttack` | 1 | 45 | M01,M04,M05 |
| 1498 | `IRC_GetCyclistEffort` | 1 | 17 | M01,M04,M05,M06 |
| 1499 | `IRC_GetCyclistAttackEffort` | 1 | 21 | M01,M05 |
| 1500 | `IRC_GetCyclistFutureEffort` | 1 | 1 | M04 |
| 1502 | `IRC_SetFutureOrderSelected` | 2 | 2 | M09 |
| 1503 | `IRC_GetRelayDuration` | 1 | 41 | M01,M02,M06,M08 |
| 1504 | `IRC_SetRelayDuration` | 2 | 40 | M02,M06,M08 |
| 1508 | `IRC_GetCyclistEnergy` | 1 | 19 | M05 |
| 1510 | `IRC_GetCyclistMaxYellow` | 1 | 1 | M05 |
| 1512 | `IRC_GetCyclistRedEnergy` | 1 | 2 | M05 |
| 1513 | `IRC_HasPowerLimitedByToxins` | 1 | 3 | M01,M05 |
| 1515 | `IRC_GetCyclistSpeedValue` | 1 | 8 | M01,M05,M06 |
| 1516 | `IRC_GetCyclistOrder` | 1 | 9 | M04,M06,M09,M10 |
| 1522 | `IRC_GetTargetedRiderIndex` | 2 | 16 | M04 |
| 1523 | `IRC_GetCyclistTTState` | 1 | 20 | M08 |
| 1525 | `IRC_IsCyclistInTTOrReady` | 1 | 2 | M08 |
| 1526 | `IRC_IsAttackingCyclist` | 1 | 27 | M01 |
| 1528 | `IRC_GetCollaborationExplanation` | 2 | 36 | M01,M02,M06 |
| 1529 | `IRC_HasRoleRelayer` | 1 | 40 | M01,M02,M06,M08 |
| 1533 | `IRC_IsCyclistAtMaxPowerWanted` | 1 | 27 | M01,M04,M05,M08 |
| 1534 | `IRC_GetSliderEffortAdvice` | 2 | 4 | M09 |
| 1535 | `IRC_IsInProCyclistStrategicGroup` | 1 | 12 | M06 |
| 1538 | `IRC_IsGroupControlledByCoopHuman` | 2 | 1 | M06 |
| 1540 | `IRC_IsStrategicGroupLeader` | 1 | 13 | M04,M06 |
| 1546 | `IRC_GetRiderPositionInGroup` | 1 | 18 | M04,M06 |
| 1547 | `IRC_ReceiveLeaderTypes` | 1 | 5 | M01,M08,M09 |
| 1549 | `IRC_ReceiveInRaceCharacBonus` | 1 | 4 | M08 |
| 1550 | `IRC_GetCyclistInRaceCharacBonus` | 2 | 3 | M08 |
| 1556 | `IRC_SetFixedCameraToCheckPoint` | 1 | 1 | M10 |
| 1573 | `IRC_GetInRaceTime` | 1 | 3 | M06 |
| 1575 | `IRC_GetAIActionType` | 1 | 4 | M01 |
| 1577 | `IRC_SetWeather` | 1 | 6 | M03 |
| 1580 | `IRC_InitSimulationStatusAndOrders` | 2 | 9 | M09,M10 |
| 1588 | `IRC_ToggleWindsock` | 0 | 6 | M03 |
| 1590 | `IRC_SetCyclistEffort` | 2 | 22 | M01,M04,M05,M09 |
| 1591 | `IRC_SetCyclistFutureEffort` | 2 | 11 | M04,M09 |
| 1597 | `IRC_GetCyclistDistanceFormStart` | 1 | 1 | M01 |
| 1598 | `IRC_GetCyclistMotivationLOC` | 1 | 2 | M29 |
| 1605 | `GameOption_RoundRDC_Effect` | 1 | 1 | M29 |
| 1606 | `GameOption_DecodeRDC_Effect` | 1 | 1 | M29 |
| 1607 | `GameOption_EncodeRDC_Effect` | 1 | 1 | M29 |
| 1609 | `OptionLibrary_GetIntOption` | 1 | 1 | M19 |
| 1662 | `GetMySeasonTeamU23Id` | 0 | 1 | M32 |
| 1663 | `GetGameMode` | 0 | 8 | M06,M08,M09,M11 |
| 1664 | `GameManager_ReInitAllSeasonProgram` | 1 | 1 | M32 |
| 1665 | `GameManager_GetTeamSeasonProgram` | 2 | 1 | M32 |
| 1673 | `GameManager_ResetSeasonProgram` | 0 | 1 | M32 |
| 1683 | `Map_SendWind` | 0 | 6 | M03 |
| 1687 | `GetProgressionSlopeZone` | 1 | 2 | M12 |
| 1691 | `Journal_GetStageFavoritesLoc` | 0 | 4 | M01,M10 |
| 1744 | `Server_SendRaceProgress` | 2 | 1 | M01 |
| 1797 | `ProCyclistTriggers_GetFirstTriggerUp` | 0 | 6 | M45 |
| 1798 | `ProCyclistTriggers_SetFlagDown` | 1 | 6 | M45 |
| 1799 | `ProCyclistTriggers_GetValue` | 1 | 6 | M45 |

> 更正（2026-12-31，按 `PCM.cxe` 内建 EXT 字典；来源 `vm_ext/index.json` 的 `corrections`）：841 原 M 报告误记作 `GameManager_fGetTeamEvalByRiderType`，实为 `GetIntArrayData`（`GameManager_fGetTeamEvalByRiderType` 是 886，参数 2，只在 N 批 N01-0023 出现）；932 原误记作 `GameManager_GetRiderTypeScore`（后者实为 997）。上表 841/932 两行已按字典改正。

---

## 附录 B：N 批 符号 → RVA 全表（1397 条，按路排序；`/` 表示同名多址）

| 路 | RVA | 符号 |
|---|---|---|
| N01 | 0x12f6b0 | `CTStageDataManager::GetStageData` |
| N01 | 0x15b320 | `RegSignal_GetHumanTeam::Fire` |
| N01 | 0x1afa50 | `GameTools::iGetTeamRanking` |
| N01 | 0x1d4220 | `GM2_CGameProcess_Equipments::ComputeTeamRankingBonuses` |
| N01 | 0x1fba40 | `GM2_CGameProcess_Fitness::GetBestRiderTypesWithCategories` |
| N01 | 0x20a240 | `GM2_CAbstractGameManager::GetCurrentYear` |
| N01 | 0x217ad0 | `GM2_CAbstractGameManager::CompareRegions` |
| N01 | 0x217e60 | `GM2_CAbstractGameManager::IsRegionInTeamTerritories` |
| N01 | 0x226e80 | `GM2_CCommonTools::GetUserConfig` |
| N01 | 0x27e140 | `GM2_CGameProcess_Classification::CreateClassificationVectorsForStage` |
| N01 | 0x280b30 | `GM2_CGameProcess_Classification::GetCyclistFromID` |
| N01 | 0x280b60 | `GM2_CGameProcess_Classification::GetTeamFromID` |
| N01 | 0x280b90 | `GM2_CGameProcess_Classification::SortStageClassification` |
| N01 | 0x280c60 | `GM2_CGameProcess_Classification::SortRaceClassification` |
| N01 | 0x280d30 | `GM2_CGameProcess_Classification::ClassificationEndStage` |
| N01 | 0x281080 | `GM2_CGameProcess_Classification::StoreClassification` |
| N01 | 0x283aa0 | `GM2_CGameProcess_Classification::UpdateClassifications` |
| N01 | 0x283e50 | `GM2_CGameProcess_Classification::UpdateClassificationNormalAndTT` |
| N01 | 0x2848d0 | `GM2_CGameProcess_Classification::CleanUpTimeValue` |
| N01 | 0x284a90 | `GM2_CGameProcess_Classification::UpdateClassificationTeamTimeTrial` |
| N01 | 0x285780 | `GM2_CGameProcess_Classification::ProcessBonusForSpecifiedSourceIn` |
| N01 | 0x286cf0 | `GM2_CGameProcess_Classification::CatchObjective` |
| N01 | 0x28bea0 | `GM2_CGameProcess_Classification::GetDataFromClassificationRank` |
| N01 | 0x28ca50 | `GM2_CGameProcess_Classification::bCyclistFitsInSub25` |
| N01 | 0x28cc70 | `GM2_CGameProcess_Classification::BuildGameDoneMessage` |
| N01 | 0x2ddab0 | `GameProcess_Contract::IsRenewal` |
| N01 | 0x2ddf90 | `GameProcess_Contract::GetContractPreferencePreset` |
| N01 | 0x2de1c0 | `GameProcess_Contract::GetContractFidelity` |
| N01 | 0x2de7f0 | `GameProcess_Contract::GetInterestEvaluationWithReason_Team` |
| N01 | 0x2df000 | `GameProcess_Contract::ComputeTeamPoints` |
| N01 | 0x3a4680 | `GameProcess_Ranking::UpdateRankings` |
| N01 | 0x3a6da0 | `GameProcess_Ranking::ComputeTeamRankings` |
| N01 | 0x3cf6f0 | `GM2_CGameProcess_Satisfaction::ComputeOverallSatisfaction` |
| N01 | 0x405ec0 | `GM2_CGameProcess_Sponsors::PrepareSponsorChanges_AI` |
| N01 | 0x40bf30 | `GM2_CGameProcess_Sponsors::iGetTeamRanking` |
| N01 | 0x41afb0 | `GM2_CGameProcess_Sponsors::iGetTeamMainSponsor` |
| N01 | 0x429560 | `GM2_CGameProcess_SponsorsObjective::UpdateConfidenceObjectiveSeason` |
| N01 | 0x42be40 | `GM2_CGameProcess_SponsorsObjective::fGetObjectiveSeasonTeamRanking` |
| N01 | 0x447c00 | `GM2_CGameProcess_TeamManager::vecStartingYearTeamRanking` |
| N01 | 0x470fe0 | `GameProcess_Transfer::InterSeason` |
| N01 | 0x472cd0 | `GameProcess_Transfer::AIDraft` |
| N01 | 0x478d70 | `GameProcess_Transfer::ValidateAIRenewal` |
| N01 | 0x47a640 | `GameProcess_Transfer::IARenewalU23` |
| N01 | 0x4804b0 | `GameProcess_Transfer::UpDraftRound` |
| N01 | 0x5d4370 | `IRS2_CAbstractCyclist::GetMountainPointsRemainingInRace` |
| N01 | 0x5d5570 | `IRS2_CAbstractCyclist::GetDeltaTimeToFirstCyclist` |
| N01 | 0x5fc1b0 | `IRS2_CNormalCyclist::IsRiderDangerousForMeForPoints` |
| N01 | 0x681d30 | `IRS2_CSprintManager::GetSprint` |
| N01 | 0x6ba280 | `cAchievements::ForwardAchievement` |
| N01 | 0x795830 | `CAssert::fnMessage` |
| N01 | 0x7b3700 / 0x7b3770 | `DBS_CDatabase::Join` |
| N01 | 0x7babe0 / 0x7bad50 | `DBS_CAccessor::Join` |
| N01 | 0x7bacd0 | `DBS_CAccessor::Reset` |
| N01 | 0x7bad50 | `DBS_CAccessor::AddJoin` |
| N01 | 0x7bb3e0 | `DBS_CAccessor::GetNumRows` |
| N01 | 0x7bb490 | `DBS_CAccessor::GetRow` |
| N01 | 0x7bb6f0 | `DBS_CAccessor::AddRow` |
| N01 | 0x7bbb10 | `DBS_CAccessor::iFind` |
| N01 | 0x7bbc70 | `DBS_CAccessor::Access` |
| N01 | 0x7bc020 | `DBS_CAccessor::iGet` |
| N01 | 0x7bc8f0 | `DBS_CAccessor::iSet` |
| N01 | 0x7bdea0 / 0x7be0c0 | `DBS_CQuery::SelectTable` |
| N01 | 0x7be3b0 | `DBS_CQuery::CreateCondition` |
| N01 | 0x7be6e0 | `DBS_CQuery::Execute` |
| N01 | 0x7bf3f0 | `DBS_CDatabaseSubset::SelectTable` |
| N01 | 0x7bf570 | `DBS_CDatabaseSubset::SelectColumn` |
| N01 | 0x7bf700 | `DBS_CDatabaseSubset::SelectAllColumns` |
| N01 | 0x7c15e0 | `DBS_CDatabaseData::SendSynchronization` |
| N01 | 0x7cca50 | `DBS_CCondition::AddCondition` |
| N01 | 0x7d7940 | `DBS_CColumn::GetIntData` |
| N01 | 0x7d8660 | `DBS_CColumn::SetIntData` |
| N01 | 0x8dea0 / 0xa67d0 | `std::to_string` |
| N01 | 0x964e70 | `CTStageData::GetStageType` |
| N01 | 0x9fef20 | `CTSprint::GetAllPoints` |
| N02 | 0x12f620 | `RegSignal_Localize::Fire` |
| N02 | 0x15f630 | `Game_Cycling::s_fn_poGetGame` |
| N02 | 0x1b4080 | `GameTools::CustomOption_iGetImpactFreshness` |
| N02 | 0x1c6400 | `CalendarManager::Build` |
| N02 | 0x1c7410 | `CalendarManager::DayTurn` |
| N02 | 0x1c7690 | `CalendarManager::ResolveInvitationDemands` |
| N02 | 0x1d59f0 | `cEquipmentNews::NotifyYearPresentationDay` |
| N02 | 0x1ebe30 | `CFitnessProfile::GetTrainingOfTheDay` |
| N02 | 0x1ef5b0 | `CFitnessProfile_Career::DayTurn` |
| N02 | 0x1efbd0 | `CFitnessProfile_Career::UpdateFitness` |
| N02 | 0x1f2ec0 | `CFitnessProfile_Career::InitFitnessPeak` |
| N02 | 0x1f5d20 | `CFitnessProfile_ProCyclist::ClearTrainingProgram` |
| N02 | 0x1f7630 | `GM2_CGameProcess_Fitness::DayTurn` |
| N02 | 0x1f8350 | `GM2_CGameProcess_Fitness::InitYear` |
| N02 | 0x1fae30 | `GM2_CGameProcess_Fitness::RefreshRiderTypes` |
| N02 | 0x1faec0 | `GM2_CGameProcess_Fitness::SetCaracValue` |
| N02 | 0x1fb0b0 | `GM2_CGameProcess_Fitness::GetFitnessCarac` |
| N02 | 0x1fc210 | `GM2_CGameProcess_Fitness::ComputeRanks` |
| N02 | 0x1fc590 | `GM2_CGameProcess_Fitness::GenerateTeamRaceParticipate` |
| N02 | 0x1feef0 | `GM2_CGameProcess_Fitness::ClearTeamRaceParticipate` |
| N02 | 0x2032b0 | `GM2_CGameProcess_Fitness::UpdateFitnessObjective` |
| N02 | 0x211f50 | `GM2_CAbstractGameManager::UpdateDate` |
| N02 | 0x21b5c0 | `GM2_CAbstractGameManager::GetNumTeamInDivision` |
| N02 | 0x251fe0 | `GM2_News::Send` |
| N02 | 0x253e40 | `GM2_News::SetNewsSender` |
| N02 | 0x2550e0 | `GM2_News::BuildParamMap` |
| N02 | 0x25a860 | `GM2_CGameProcess_Calendar::CalendarDayTurn` |
| N02 | 0x263f20 | `GM2_CGameProcess_Calendar::CalendarReset` |
| N02 | 0x266610 | `GM2_CGameProcess_Calendar::ResolveWildCard` |
| N02 | 0x26a810 | `GM2_CGameProcess_Calendar::BuildRaceCalendar` |
| N02 | 0x26fc20 | `GM2_CGameProcess_Calendar::SubscribeCyaCup` |
| N02 | 0x2cc9d0 | `RegSignal_GetFormatedDate::Fire` |
| N02 | 0x2fe710 | `GM2_CGameProcess_Equipments::EquipmentsYearTurn` |
| N02 | 0x3028f0 / 0x302c61 | `GM2_CGameProcess_Equipments::YearTurn_Type` |
| N02 | 0x306ec0 | `GM2_CGameProcess_Equipments::GetBrands` |
| N02 | 0x30e510 | `GM2_CGameProcess_Equipments::ComputeResearchTeams` |
| N02 | 0x31da20 | `GM2_CGameProcess_Equipments::OfficializeNewEquipements` |
| N02 | 0x321a20 | `GameProcess_Event::NotifyLoadGame` |
| N02 | 0x321a70 | `GameProcess_Event::InitYear` |
| N02 | 0x321d40 | `GameProcess_Event::UpdateEvent` |
| N02 | 0x3237a0 | `GameProcess_Event::LoadEventInDB` |
| N02 | 0x323970 | `GameProcess_Event::NewEvent` |
| N02 | 0x323b30 | `GameProcess_Event::AddEvent` |
| N02 | 0x323fb0 | `GameProcess_Event::DeleteEvent` |
| N02 | 0x324370 | `GameProcess_Event::GetAllEventDate` |
| N02 | 0x324670 | `GameProcess_Event::IsEventDate` |
| N02 | 0x324840 | `GameProcess_Event::GetEvent` |
| N02 | 0x324dd0 | `GameProcess_Event::ClearMap` |
| N02 | 0x324f20 | `GameProcess_Event::Export` |
| N02 | 0x325d40 | `GameProcess_Event::m_fnConsoleAction` |
| N02 | 0x327840 | `GM2_CGameProcess_Finance::FinanceYearTurn` |
| N02 | 0x33fa40 | `GameProcess_Interruption::InitYear` |
| N02 | 0x33fed0 | `GameProcess_Interruption::DayTurn` |
| N02 | 0x341cc0 | `GameProcess_Interruption::Create_ProcyclistTrainingBadWeather` |
| N02 | 0x35c260 | `GM2_CGameProcess_LeaderRequests::CheckTeammateRequestNews` |
| N02 | 0x378c00 | `GameProcess_NationalTeamsRaces::DayTurn` |
| N02 | 0x37bb30 | `GameProcess_NationalTeamsRaces::NationalTeamChoice` |
| N02 | 0x37f400 | `GameProcess_NationalTeamsRaces::bCountryParticipateNationalTeamsRaces` |
| N02 | 0x3c6300 | `GM2_CGameProcess_RosterSeason::MakeAIRoster` |
| N02 | 0x3ca560 | `GM2_CGameProcess_RosterSeason::RosterDayTurn` |
| N02 | 0x3cd620 | `GM2_CGameProcess_Satisfaction::InitLastDayOfSeason` |
| N02 | 0x3d0f70 | `GM2_CGameProcess_Scout::InitYear` |
| N02 | 0x3d6c50 | `GM2_CGameProcess_Scout::WeekTurn` |
| N02 | 0x3f2dd0 | `CTeamSponsor::iGetRelativelyYear` |
| N02 | 0x400610 | `CTeamSponsor::iGetTeamMainSponsorId` |
| N02 | 0x400e40 | `GM2_CGameProcess_Sponsors::SponsorsInitYear` |
| N02 | 0x4012d0 | `GM2_CGameProcess_Sponsors::SponsorsInterSeason` |
| N02 | 0x401d50 | `GM2_CGameProcess_Sponsors::SponsorsDayTurn` |
| N02 | 0x402730 | `GM2_CGameProcess_Sponsors::SendNewsBudgetEvolution` |
| N02 | 0x407ac0 | `GM2_CGameProcess_Sponsors::CreateSponsorOffer` |
| N02 | 0x40dbe0 | `GM2_CGameProcess_Sponsors::UpdateSponsorDiscovery` |
| N02 | 0x410110 | `GM2_CGameProcess_Sponsors::ComputeSponsorInterest` |
| N02 | 0x413880 | `GM2_CGameProcess_Sponsors::iNbSponsorInterestedNeeded` |
| N02 | 0x413d50 | `GM2_CGameProcess_Sponsors::oGenerateInterestDate` |
| N02 | 0x414040 | `GM2_CGameProcess_Sponsors::SendNewsSponsorOffer` |
| N02 | 0x41a2e0 | `GM2_CGameProcess_Sponsors::PostponeSponsorOffer` |
| N02 | 0x41dcd0 | `GM2_CGameProcess_SponsorsObjective::SponsorDayTurn` |
| N02 | 0x423a80 | `GM2_CGameProcess_SponsorsObjective::GenerateObjectiveRace` |
| N02 | 0x4250f0 | `GM2_CGameProcess_SponsorsObjective::GenerateObjectiveSeasonRanking` |
| N02 | 0x425750 | `GM2_CGameProcess_SponsorsObjective::GenerateObjectiveSeasonWin` |
| N02 | 0x42d780 | `GM2_CGameProcess_SponsorsObjective::SendSponsorObjectiveBlockingNews` |
| N02 | 0x42e170 | `GM2_CGameProcess_SponsorsObjective::SendSponsorObjectiveEffectifNews` |
| N02 | 0x438830 | `GM2_CGameProcess_TeamManager::DayTurn` |
| N02 | 0x43c440 | `GM2_CGameProcess_TeamManager::SendNewsWildCard` |
| N02 | 0x43dfc0 | `GM2_CGameProcess_TeamManager::UpdateDivisionsForNextYear` |
| N02 | 0x444550 | `GM2_CGameProcess_TeamManager::CreateU23Team` |
| N02 | 0x447390 | `GM2_CGameProcess_TeamManager::GetTimePromotionRelegationProjection` |
| N02 | 0x4670f0 | `GM2_CGameProcess_TrainingStages::DayTurn` |
| N02 | 0x469d10 | `GM2_CGameProcess_TrainingStages::CharacBonus_Dayturn` |
| N02 | 0x46bc40 | `GM2_CGameProcess_TrainingStages::StaffProposeStage` |
| N02 | 0x471d70 | `GameProcess_Transfer::EndStage` |
| N02 | 0x496610 | `GameProcess_Transfer::ProcyclistContractEventState` |
| N02 | 0x4a52c0 | `GM2_CGameProcess_YoungRiders::DayTurn` |
| N02 | 0x4a53a0 | `GM2_CGameProcess_YoungRiders::YoungPotentialEvolution` |
| N02 | 0x4b2da0 | `GM2_CGameProcess_Staff::StaffInterSeason` |
| N02 | 0x4c0e60 / 0x4c11c0 | `CEvent::NewEvent` |
| N02 | 0x4c1850 | `CEvent::LoadEvent` |
| N02 | 0x4c2710 | `CEvent::DeleteEvent` |
| N02 | 0x4c2990 | `CEvent::AddOneRep` |
| N02 | 0x4c2ee0 | `CEvent::iGetCurrentRep` |
| N02 | 0x4c3050 | `CEvent::GetNextRep` |
| N02 | 0x4c36d0 | `CEvent::AddInDB` |
| N02 | 0x4c46c0 | `CEvent::ToString` |
| N02 | 0x4c4f60 | `CEvent::eEventToString` |
| N02 | 0x4c82f0 | `CSeasonProgram::GetSingleton` |
| N02 | 0x4c83f0 | `CSeasonProgram::CManager::Init` |
| N02 | 0x4cc300 | `CSeasonProgram::CManager::MakeSeasonPrograms` |
| N02 | 0x4d2540 | `CSeasonProgram::Save` |
| N02 | 0x6ba500 | `cAchievements::Complete` |
| N02 | 0x6ce510 | `cConsoleItem::Split` |
| N02 | 0x6e5ab0 | `Gui_CComponent::GetParent` |
| N02 | 0x6f2d10 | `Timer_CTime::iMakeTime` |
| N02 | 0x6f36a0 | `CDateYMD::CheckDate` |
| N02 | 0x6f3710 | `CDateYMD::AddYear` |
| N02 | 0x6f3950 | `CDateYMD::AddDay` |
| N02 | 0x6f3c60 | `CDateYMD::DiffInDay` |
| N02 | 0x6f4080 | `CDateYMD::GetWeekDay` |
| N02 | 0x6f4150 | `CDateYMD::GetWeekNumber` |
| N02 | 0x6f4300 | `CDateYMD::ToString` |
| N02 | 0x6f4470 | `CMonth::ToString` |
| N02 | 0x6f4770 | `CWeekDay::ToString` |
| N02 | 0x7bb820 | `DBS_CAccessor::DeleteRow` |
| N02 | 0x7bba10 | `DBS_CAccessor::DeleteAllRows` |
| N02 | 0x7bc3f0 | `DBS_CAccessor::fGet` |
| N02 | 0x7bc9e0 | `DBS_CAccessor::iSetAllRows` |
| N02 | 0x7cefa0 | `DBS_CCell::GetFloatData` |
| N02 | 0x7cf160 | `DBS_CCell::GetStringData` |
| N02 | 0x7d84a0 | `DBS_CColumn::SetFloatData` |
| N02 | 0x8de80 | `std::_Xlen_string` |
| N02 | 0x8e080 | `CLog::SetSource` |
| N02 | 0xa1df0 | `BotActor::SendBotVoidMessage` |
| N02 | 0xa1ec0 | `BotActor::SendBotIntMessage` |
| N02 | 0xa1fa0 | `BotActor::SendBotControlMessage` |
| N02 | 0xa2180 | `BotActor::Manage3DBehavior` |
| N02 | 0xa21d0 | `BotActor::ExportResults` |
| N02 | 0xa2700 | `BotActor::Manage_Prerace` |
| N02 | 0xa5cf0 | `PCM_BotPlayer::LogToFile` |
| N02 | 0xa6900 | `RegSignal_GetCurrentDateYMD::Fire` |
| N02 | 0xb3240 | `BotActor_ProCyclist::Tick` |
| N02 | 0xb5da0 | `BotActor_ProCyclist::ResolveBlockingNews` |
| N02 | 0xc5b70 | `Cym5Random::s_fn_poGetRandom` |
| N02 | 0xc63e0 | `RegSignal_GetCurrentYear::Fire` |
| N02 | 0xc6c60 / 0x251e20 | `GM2_News::SetParam` |
| N02 | 0xc6da0 | `CSeasonProgram::Reset` |
| N02 | 0xc7120 | `CEvent::IsFirstRep` |
| N03 | 0x185640 | `cMajorStageTool::GetKeyStage` |
| N03 | 0x185c90 | `cMajorStageTool::IsTomorrowStageMoreImportant` |
| N03 | 0x1aa550 | `GameTools::GetRiderTypeTourScore` |
| N03 | 0x1ba700 | `CalendarEvent_Deadline::ResolveTrigger` |
| N03 | 0x1d5980 | `cEquipmentNews::SendNews` |
| N03 | 0x1d61c0 | `cEquipmentNews::NotifyAvailableProto` |
| N03 | 0x1d69a0 | `cEquipmentNews::NotifyTestOver` |
| N03 | 0x1d6fe0 | `cEquipmentNews::NotifyAvantPremiereProto` |
| N03 | 0x1d79b0 | `cEquipmentNews::NotifyLaunchProto` |
| N03 | 0x1d9e50 | `cEquipmentNews::NotifyHumanRD` |
| N03 | 0x1daec0 | `cEquipmentNews::NotifyNewRDLaunch` |
| N03 | 0x1e6f30 | `cFitnessNews::Trigger` |
| N03 | 0x253b20 | `GM2_News::CheckNews` |
| N03 | 0x2d2090 | `GameProcess_Contract::OfferAcceptedByCyclist` |
| N03 | 0x34bf90 | `cMajorStageTool::GetHandle` |
| N03 | 0x34c360 | `GameProcess_Journal::BuildJournal` |
| N03 | 0x34ccb0 | `GameProcess_Journal::ComputeStagePresTT` |
| N03 | 0x34d240 | `GameProcess_Journal::ComputeStagePresRoad` |
| N03 | 0x34d530 | `GameProcess_Journal::ComputeStagePresRoad_Stage` |
| N03 | 0x34db40 | `GameProcess_Journal::ComputeStagePresRoad_Classic` |
| N03 | 0x34dd60 | `GameProcess_Journal::GetSeasonTargets` |
| N03 | 0x34e8c0 | `GameProcess_Journal::ComputeRoadRaceBet` |
| N03 | 0x34ebb0 | `GameProcess_Journal::ComputeITTRaceBet` |
| N03 | 0x34edc0 / 0x7be6e0 | `GameProcess_Journal::GetCyclistFromRanking` |
| N03 | 0x34f2b0 | `GameProcess_Journal::HasWonAStage` |
| N03 | 0x34f960 | `GameProcess_Journal::ComputePreRaceBet` |
| N03 | 0x34fbc0 | `GameProcess_Journal::GetQueenStageInfo` |
| N03 | 0x350980 | `GameProcess_Journal::GetTimetrialsLoc` |
| N03 | 0x350fd0 | `GameProcess_Journal::ComputeRacePresentation` |
| N03 | 0x351800 | `GameProcess_Journal::GetRandomStageFavorite` |
| N03 | 0x351ef0 | `GameProcess_Journal::ComputeInterview` |
| N03 | 0x4d34b0 | `CSeasonProgram::lstGetRaceAllCyclistObjective` |
| N03 | 0x7bb660 | `DBS_CAccessor::IsKey` |
| N03 | 0x964650 | `CTStageData::GetNonAsphaltSectionDifficulty` |
| N03 | 0xa6ae0 | `RegSignal_GetGameMode::Fire` |
| N04 | 0x1c9ac0 | `GameProcess_Contract::GetRoleFromThresholdWarning` |
| N04 | 0x1c9e90 | `GameProcess_Contract::GetRoleEvaluation` |
| N04 | 0x1ca2e0 / 0x4da8f0 | `CyclistTools::GetCyclistRankingValue` |
| N04 | 0x1ca2e0 | `GM2_CyclistRanks::iComputeRanks` |
| N04 | 0x1dc130 | `cEquipmentNews::GetBestCyclist` |
| N04 | 0x1dfe80 | `cCaracProfile::GetRiderTypesCategories` |
| N04 | 0x1e0780 | `cCaracProfile::GetSecondRiderType` |
| N04 | 0x1e0830 | `cCaracProfile::GetBestRiderTypesWithCategories` |
| N04 | 0x1fada0 | `GM2_CGameProcess_Fitness::GetCaracProfile` |
| N04 | 0x1fb2c0 | `GM2_CGameProcess_Fitness::GetBestRiderType` |
| N04 | 0x26e040 | `GM2_CGameProcess_Calendar::BuildTeamEvals` |
| N04 | 0x2cdb00 | `GameProcess_Contract::Init` |
| N04 | 0x2d3570 | `GameProcess_Contract::OfficializeNewAITransfer` |
| N04 | 0x2d6050 | `GameProcess_Contract::OfficializeProcyclistTransfer` |
| N04 | 0x2dd500 | `GameProcess_Contract::InitContractPreferencesNew` |
| N04 | 0x347eb0 | `GameProcess_InvestmentCyclist::AIInvestment` |
| N04 | 0x35c840 | `GM2_CGameProcess_LeaderRequests::ComputeEvalRankingInTeam` |
| N04 | 0x37c7f0 | `GameProcess_NationalTeamsRaces::NationalTeamRacePreSelectOneTeam` |
| N04 | 0x39d6f0 | `GameProcess_Ranking::Init` |
| N04 | 0x39f010 / 0x7be6e0 | `GameProcess_Ranking::DayTurn` |
| N04 | 0x39fd50 | `GameProcess_Ranking::EndStage` |
| N04 | 0x3a0350 | `GameProcess_Ranking::ClearResultsFromPreviousYear` |
| N04 | 0x3a1090 | `GameProcess_Ranking::LoadCurrentRankings` |
| N04 | 0x3a2b30 | `GameProcess_Ranking::InsertNewResults` |
| N04 | 0x3a6160 | `GameProcess_Ranking::ComputeCountryPoints` |
| N04 | 0x3a7f60 | `GameProcess_Ranking::ComputeContinentalRankings` |
| N04 | 0x3a8cb0 | `GameProcess_Ranking::InsertNewRecord` |
| N04 | 0x3a9230 | `GameProcess_Ranking::InitRankingHistory` |
| N04 | 0x3aa9d0 | `GameProcess_Ranking::CheckRankingHistory` |
| N04 | 0x3abb00 | `GameProcess_Ranking::RecordVictoryBonus` |
| N04 | 0x3ad950 | `GameProcess_Ranking::GetListTTTStages` |
| N04 | 0x3bfdd0 | `GM2_CGameProcess_RosterSeason::MakeTeamCareerNationalRoster` |
| N04 | 0x3c14c0 | `GM2_CGameProcess_RosterSeason::MakeTeamCareerMondialRoster` |
| N04 | 0x48fa50 | `GameProcess_Transfer::SendProCyclistTeamProposalStart` |
| N04 | 0x490790 | `GameProcess_Transfer::SendProCyclistTeamProposalEnd` |
| N04 | 0x4d9210 | `CyclistTools::GetCyclistRank` |
| N04 | 0x4d9270 | `CyclistTools::GetCyclistCategory` |
| N04 | 0x4d9270 / 0x4d92e0 | `CyclistTools::GetCyclistCategoryFromRank` |
| N04 | 0x4db070 | `CyclistTools::LogRiderTypesAndCategories` |
| N04 | 0x4e2f70 / 0x4e3a60 | `GameProcess_Contract::GetGridSalaryFromEvalRank` |
| N04 | 0x4e3a60 | `GameProcess_Contract::ComputeWage` |
| N04 | 0x53db40 | `cRankingHandle::ResponseGetRanking` |
| N04 | 0x53e8d0 | `cRankingHandle::FillStruct` |
| N04 | 0x7bb910 | `DBS_CAccessor::DeleteNow` |
| N04 | 0x7bc720 | `DBS_CAccessor::GetListSize` |
| N04 | 0x7bc770 | `DBS_CAccessor::iListGet` |
| N04 | 0x7bcb90 | `DBS_CAccessor::iAdd` |
| N04 | 0x7be3b0 / 0x7be4f0 | `DBS_CQuery::CreateOperatorCondition` |
| N04 | 0x7d7ab0 | `DBS_CColumn::GetListSize` |
| N04 | 0x7d7c50 | `DBS_CColumn::GetListIntValue` |
| N04 | 0x8e830 | `Net_CArgument::Get_i32Value` |
| N04 | 0xc6620 | `RegSignal_GetProCyclist::Fire` |
| N05 | 0x130f10 | `CTStageDataManager::GetStageFromCDS` |
| N05 | 0x15b1f0 | `RegSignal_TaskProgress::Fire` |
| N05 | 0x1bd240 | `CalendarRace::AnswerSubscriptions` |
| N05 | 0x1be940 | `CalendarRace::GetIsEurope` |
| N05 | 0x1bfbd0 | `CalendarTeam::EvalRace` |
| N05 | 0x1c17b0 | `CalendarTeam::AddRace` |
| N05 | 0x1d14e0 | `cEquipmentValues::GetRandomContractLength` |
| N05 | 0x1f99e0 | `GM2_CGameProcess_Fitness::LoadDataInit` |
| N05 | 0x218710 | `GM2_CAbstractGameManager::GetCountryFromRegion` |
| N05 | 0x21b870 | `GM2_CAbstractGameManager::GetRoster` |
| N05 | 0x25c640 | `GM2_CGameProcess_Calendar::GetTeamRaceParticipationKey` |
| N05 | 0x25c6d0 | `GM2_CGameProcess_Calendar::GetTeamRaceInvitationState` |
| N05 | 0x261070 | `GM2_CGameProcess_Calendar::FillVariants` |
| N05 | 0x2631d0 | `GM2_CGameProcess_Calendar::FindRaceType` |
| N05 | 0x263bb0 | `GM2_CGameProcess_Calendar::UpdateWorldCountry` |
| N05 | 0x269330 | `GM2_CGameProcess_Calendar::InitNationalChampCalendar` |
| N05 | 0x26b360 | `GM2_CGameProcess_Calendar::LookForu23Teamlink` |
| N05 | 0x26b880 | `GM2_CGameProcess_Calendar::InitUnder23Calendar` |
| N05 | 0x26c140 | `GM2_CGameProcess_Calendar::BuildPopularityMap` |
| N05 | 0x26c890 | `GM2_CGameProcess_Calendar::BuildPalmaresMap` |
| N05 | 0x26d9e0 | `GM2_CGameProcess_Calendar::BuildRaceScope` |
| N05 | 0x270890 | `GM2_CGameProcess_Calendar::BuildCalendarForNewU23Team` |
| N05 | 0x271ac0 | `GM2_CGameProcess_Calendar::LateRegister` |
| N05 | 0x272100 | `GM2_CGameProcess_Calendar::AllowRaceforU23` |
| N05 | 0x2727b0 | `GM2_CGameProcess_Calendar::GenerateTeamRaceImportance` |
| N05 | 0x273a50 | `GM2_CGameProcess_Calendar::fGetTeamRaceImportance` |
| N05 | 0x2d0870 | `GameProcess_Contract::ComputeContractLength` |
| N05 | 0x2fd390 | `GM2_CGameProcess_Equipments::EquipmentsInit` |
| N05 | 0x309a00 | `GM2_CGameProcess_Equipments::ComputeContractLength` |
| N05 | 0x340010 | `GameProcess_Interruption::CreateInterruption` |
| N05 | 0x36d940 | `GameProcess_Moral::Init` |
| N05 | 0x36d9d0 | `GameProcess_Moral::InitYear` |
| N05 | 0x3d2510 / 0x3d2750 | `GM2_CGameProcess_Scout::InitScoutKnwl` |
| N05 | 0x3d4340 | `GM2_CGameProcess_Scout::HireTeamScout` |
| N05 | 0x3d5e50 | `GM2_CGameProcess_Scout::TeamScoutAssign` |
| N05 | 0x3f2b50 | `CTeamSponsor::iGetRelativelyCurrentYear` |
| N05 | 0x400d60 | `GM2_CGameProcess_Sponsors::SponsorsInit` |
| N05 | 0x402420 | `GM2_CGameProcess_Sponsors::InitTeamBudgets` |
| N05 | 0x4087f0 | `GM2_CGameProcess_Sponsors::UpdateAllTeamSponsor` |
| N05 | 0x412190 | `GM2_CGameProcess_Sponsors::bCanGetNewSponsor` |
| N05 | 0x41b0f0 | `GM2_CGameProcess_Sponsors::lstGetTeamSponsorByYear` |
| N05 | 0x4475e0 / 0x447ac0 | `GM2_CGameProcess_TeamManager::fGetTeamEvalByRiderType` |
| N05 | 0x456b90 | `GM2_CGameProcess_Training::InitYear` |
| N05 | 0x457940 | `GM2_CGameProcess_Training::InitTrainingStyle` |
| N05 | 0x457fd0 | `GM2_CGameProcess_Training::UpdateTrainingStyle` |
| N05 | 0x45a180 | `GM2_CGameProcess_Training::InitCaracProgressionSaving` |
| N05 | 0x45ef90 | `GM2_CGameProcess_Training::InitTrainingXP` |
| N05 | 0x45f350 | `GM2_CGameProcess_Training::InitProgressionCurve` |
| N05 | 0x45f6e0 | `GM2_CGameProcess_Training::FindTrainingExercise` |
| N05 | 0x460950 | `CProCyclistTrainingData::SetSartingDayOfWeekTurn` |
| N05 | 0x46fb70 | `GameProcess_Transfer::DayTurn` |
| N05 | 0x4927d0 | `GameProcess_Transfer::SetProCyclistContractStateExprired` |
| N05 | 0x4a5270 | `GM2_CGameProcess_YoungRiders::InitYear` |
| N05 | 0x4a7630 | `GM2_CGameProcess_YoungRiders::RemoveOldRookies` |
| N05 | 0x4a8160 | `GM2_CGameProcess_YoungRiders::FallbackTooManyCyclist` |
| N05 | 0x4a9b40 | `GM2_CGameProcess_YoungRiders::UpdateTrainingStructure` |
| N05 | 0x4ab2e0 | `GM2_CGameProcess_YoungRiders::GenerateNewGens` |
| N05 | 0x4e2330 | `ProCyclist::InitProcyclistCalendarPoint` |
| N05 | 0x4e3160 | `GameProcess_Contract::GetWantedContractLength` |
| N05 | 0x4e36d0 | `GameProcess_Contract::GetRandomContractLength` |
| N05 | 0x504100 | `UCI_rules::GetVectorRaceClassFromCategory` |
| N05 | 0x5043c0 | `UCI_rules::GetSubscribeRule` |
| N05 | 0x798120 | `FS::CFileTools::Remove` |
| N05 | 0x7bc940 | `DBS_CAccessor::fSet` |
| N05 | 0x7bca70 | `DBS_CAccessor::fSetAllRows` |
| N05 | 0x7bf9a0 | `DBS_CDatabaseSubset::Clear` |
| N05 | 0x8e020 | `std::_Throw_tree_length_error` |
| N05 | 0xc7220 | `CTStageDataManager::singleton` |
| N06 | 0x127070 | `AutoDebugLogger::EndInRaceServer` |
| N06 | 0x173160 | `Game_Cycling::IsInProCyclistMode` |
| N06 | 0x199c80 | `CRessourceManager::szGetFolderPath` |
| N06 | 0x1fa640 | `GM2_CGameProcess_Fitness::GetCyclistFitness` |
| N06 | 0x1fafb0 | `GM2_CGameProcess_Fitness::GetCarac` |
| N06 | 0x35b3a0 | `GM2_CGameProcess_LeaderRequests::ProcessInit` |
| N06 | 0x35bcc0 | `GM2_CGameProcess_LeaderRequests::Init` |
| N06 | 0x35bd40 | `GM2_CGameProcess_LeaderRequests::UpdateTeamCyclistsSubset` |
| N06 | 0x35cc50 | `GM2_CGameProcess_LeaderRequests::SendSeasonStartNews` |
| N06 | 0x35d580 | `GM2_CGameProcess_LeaderRequests::SendMetConditionsDuringSeasonNews` |
| N06 | 0x35e100 | `GM2_CGameProcess_LeaderRequests::SynchronizePreviousValuesToDB` |
| N06 | 0x3782a0 | `RegSignal_SetRoster::Fire` |
| N06 | 0x37f1c0 | `GameProcess_NationalTeamsRaces::iGetColumnCountryNationalMaxCyclist` |
| N06 | 0x37f240 | `GameProcess_NationalTeamsRaces::iGetColumnCyclistNationalSelection` |
| N06 | 0x3af320 | `GM2_CGameProcess_RosterRace::MakeRoster` |
| N06 | 0x3b0fa0 | `GM2_CGameProcess_RosterRace::MakeRoster1` |
| N06 | 0x3b1330 | `GM2_CGameProcess_RosterRace::MakeRosterRace3` |
| N06 | 0x3b20e0 | `GM2_CGameProcess_RosterRace::MakeRosterClassic3` |
| N06 | 0x3b3120 | `GM2_CGameProcess_RosterRace::MakeRoster4` |
| N06 | 0x3b3660 | `GM2_CGameProcess_RosterRace::LoadRosterFromFile` |
| N06 | 0x3b3e50 | `GM2_CGameProcess_RosterRace::MakeNationalTeamsRacesRoster` |
| N06 | 0x4d2b80 | `CSeasonProgram::lstGetCyclistRaceObjective` |
| N06 | 0x4e0b90 | `PersistentTools::GetManagerSatisfaction` |
| N06 | 0x4e0d50 | `PersistentTools::GetLevel` |
| N06 | 0x5b9ac0 | `IRS2_CSplineActor::GetDistanceToEndOfRaceInKilometers` |
| N06 | 0x5be240 | `IRS2_CAbstractCyclist::IsOrWillBeSoonOnCobble` |
| N06 | 0x5c03c0 | `IRS2_CAbstractRace::HasLeadersForDirtRoads` |
| N06 | 0x5c03f0 | `IRS2_CAbstractRace::HasLeadersForNonAsphalt` |
| N06 | 0x5cfe10 | `IRS2_CAbstractCyclist::GetStrategicGroupCurrentRule` |
| N06 | 0x5d17a0 | `IRS2_CAbstractCyclist::GetFavoriteRatingType` |
| N06 | 0x5d1860 | `IRS2_CAbstractCyclist::UpdateRoleFromTacticUsingSlider` |
| N06 | 0x5d2170 | `IRS2_CAbstractCyclist::UpdateRoleFromTacticUsingPower` |
| N06 | 0x5d2360 | `IRS2_CAbstractCyclist::UpdateRoleUsingPower` |
| N06 | 0x5d64e0 | `IRS2_CAbstractCyclist::IsOnNonAsphalt` |
| N06 | 0x5d6560 | `IRS2_CAbstractCyclist::IsOnCobble` |
| N06 | 0x5d6ca0 | `IRS2_CAbstractCyclist::IsLeaderHardeningOnCobble` |
| N06 | 0x5e5470 | `IRS2_CNormalCyclist::IsSprinter` |
| N06 | 0x5e5530 | `IRS2_CNormalCyclist::IsMarlou` |
| N06 | 0x5e5fd0 | `IRS2_CNormalCyclist::ShouldNotRunInEscape` |
| N06 | 0x5e62d0 / 0x5e6450 | `IRS2_CNormalCyclist::CanLeaderRunInEscape` |
| N06 | 0x5e64f0 | `IRS2_CNormalCyclist::GetWorkTypeToDelayLeader` |
| N06 | 0x5ea390 | `IRS2_CNormalCyclist::CanBeStratGroupLeaderWithTeammates` |
| N06 | 0x5ecf40 | `IRS2_CNormalCyclist::Attack` |
| N06 | 0x5ed5a0 | `IRS2_CNormalCyclist::HasClimbRemaining` |
| N06 | 0x5efaf0 | `IRS2_CNormalCyclist::IsAimingForStageVictory` |
| N06 | 0x5f0850 | `IRS2_CNormalCyclist::GetBlackBoard` |
| N06 | 0x5f0a00 | `IRS2_CNormalCyclist::ShouldCollaborateToDelayLeader` |
| N06 | 0x5f1920 | `IRS2_CNormalCyclist::IsDropped` |
| N06 | 0x5f20b0 | `IRS2_CNormalCyclist::HasMostOfDirectOpponentsAhead` |
| N06 | 0x5f2180 | `IRS2_CNormalCyclist::HasDirectOpponentInGroup` |
| N06 | 0x5f26a0 | `IRS2_CNormalCyclist::ComputeCollaborationType` |
| N06 | 0x5f2900 | `IRS2_CNormalCyclist::ComputeRiderCollaborationType` |
| N06 | 0x5f65a0 | `IRS2_CNormalCyclist::CanHaveBlueManagement` |
| N06 | 0x5f7e20 | `IRS2_CNormalCyclist::CanHardenForBadClimbers` |
| N06 | 0x5f8a90 | `IRS2_CNormalCyclist::LeaderIsTooFarFromEndToEscape` |
| N06 | 0x5f8f70 | `IRS2_CNormalCyclist::ItsAGoodStageToGetExpectedRankAtGC` |
| N06 | 0x5fa430 | `IRS2_CNormalCyclist::AddRaceLeaderType` |
| N06 | 0x5fa470 | `IRS2_CNormalCyclist::SetLeaderTypesBitField` |
| N06 | 0x5fa4f0 | `IRS2_CNormalCyclist::GetTimeAdvanceOnFavoritesGroup` |
| N06 | 0x5fb590 | `IRS2_CNormalCyclist::GetMaxRemainingHoursToHarden` |
| N06 | 0x608f10 | `IRS2_CPeloton::GetFirstCyclistSortedIndex` |
| N06 | 0x60dd00 | `IRS2_CNormalPeloton::NextKmsHaveAClimb` |
| N06 | 0x60de40 | `IRS2_CNormalPeloton::IsInZoneType` |
| N06 | 0x614f00 | `IRS2_CPropertyManager::GetIntProperty` |
| N06 | 0x6270f0 | `IRS2_CAbstractRace::GetStageFavoriteRatingType` |
| N06 | 0x636e10 | `IRS2_CNormalRace::UpdateLoopTypesCommon` |
| N06 | 0x63a180 | `IRS2_CNormalRace::GetRaceLeader` |
| N06 | 0x63a670 | `IRS2_CNormalRace::InitCyclistPositions` |
| N06 | 0x63c750 | `IRS2_CNormalRace::FindTacticRoles` |
| N06 | 0x63cae0 | `IRS2_CNormalRace::FindTeamTacticRoles` |
| N06 | 0x640c40 | `IRS2_CNormalRace::ComputeTeammatesPower` |
| N06 | 0x641bd0 | `IRS2_CNormalRace::StopCyclistWorkInSprintTrain` |
| N06 | 0x6449d0 | `IRS2_CNormalRace::AIUpdatePiloteAndFollowers` |
| N06 | 0x649cb0 | `IRS2_CNormalRace::AIFindTactics` |
| N06 | 0x649e80 | `IRS2_CNormalRace::AITFindTeamTactics` |
| N06 | 0x64e9f0 | `IRS2_CNormalRace::SetCyclistTactic` |
| N06 | 0x650660 | `IRS2_CNormalRace::NormalPower` |
| N06 | 0x6506f0 | `IRS2_CNormalRace::FollowPower` |
| N06 | 0x656230 | `IRS2_CNormalRace::AIStages_ComputeAIStrategies` |
| N06 | 0x658e90 | `IRS2_CNormalRace::AIRaces_ComputeAIStrategies` |
| N06 | 0x65c5e0 | `IRS2_CNormalRace::AIMakeTeamStrategicGroups` |
| N06 | 0x681830 | `IRS2_CSplineActor::CurrentZoneIsEasy` |
| N06 | 0x684260 | `IRS2_CTeam::IsHumanOwned` |
| N06 | 0x684300 | `IRS2_CTeam::FindCyclistWithLeaderType` |
| N06 | 0x68fdd0 | `IRS3_CRoadCyclist::ComputePowerFromForce` |
| N06 | 0x696b00 | `IRS_CBlackboard::FillLeaderInfos` |
| N06 | 0x698270 | `IRS2_CStrategicGroup::Unlock` |
| N06 | 0x6a40d0 | `InRaceServer_CSplineInfo::GetZoneIndex` |
| N06 | 0x6bb100 | `cAchievements::GetRaceLeader` |
| N06 | 0x6bbda0 | `cAchievements::ComputeProCyclistRaceAchievements` |
| N06 | 0x6bca20 | `cAchievements::ComputeRaceAchievements` |
| N06 | 0x6d1020 | `DatabaseUtility::GetRaceLockDate` |
| N06 | 0x788980 | `TiXmlDocument::LoadFile` |
| N06 | 0x7bc810 | `DBS_CAccessor::iListFind` |
| N06 | 0x7bf810 | `DBS_CDatabaseSubset::SelectAllRows` |
| N06 | 0xc66b0 | `RegSignal_CompareRegions::Fire` |
| N06 | 0xfeef0 | `IRS2_CSplineActor::GetRaceDoneRatio` |
| N07 | 0x230490 | `CMoralCyclist::InsertInDB` |
| N07 | 0x230a20 | `CMoralCyclist::RemoveInDB` |
| N07 | 0x230f10 | `CMoralCyclist::SetTimeRevelation` |
| N07 | 0x231090 | `CMoralCyclist::SetTimeRemaining` |
| N07 | 0x231210 | `CMoralCyclist::Disable` |
| N07 | 0x231550 | `CMoralCyclist::bCheckMoral` |
| N07 | 0x2315c0 | `CMoralCyclist::bCheckCyclist` |
| N07 | 0x2319e0 | `CMoralCyclist::ToString` |
| N07 | 0x233290 | `CMoralImpact::ToString` |
| N07 | 0x23cdd0 | `CMoralTrigger::LinkImpactMoral` |
| N07 | 0x23d5f0 | `CMoralTrigger_TRIGIM_PHY_00010::TriggerStart` |
| N07 | 0x23e0d0 | `CMoralTrigger_TRIGIM_PHY_00020::TriggerStart` |
| N07 | 0x23ec00 | `CMoralTrigger_TRIGIM_PRG_00010::TriggerStart` |
| N07 | 0x23fff0 | `CMoralTrigger_TRIGIM_PRG_00020::TriggerStart` |
| N07 | 0x240810 | `CMoralTrigger_TRIGIM_PRG_00110::TriggerStart` |
| N07 | 0x2418a0 | `CMoralTrigger_TRIGIM_PRG_00030::TriggerStart` |
| N07 | 0x242330 | `CMoralTrigger_TRIGIM_PRG_00040::TriggerStart` |
| N07 | 0x2432a0 | `CMoralTrigger_TRIGIM_PRG_00050::TriggerStart` |
| N07 | 0x244200 | `CMoralTrigger_TRIGIM_PRG_00060::TriggerStart` |
| N07 | 0x245660 | `CMoralTrigger_TRIGIM_PRG_00070::TriggerStart` |
| N07 | 0x246820 | `CMoralTrigger_TRIGIM_PRG_00080::TriggerStart` |
| N07 | 0x247e70 | `CMoralTrigger_TRIGIM_PRG_00090::TriggerStart` |
| N07 | 0x2488f0 | `CMoralTrigger_TRIGIM_PRG_00100::TriggerStart` |
| N07 | 0x2493a0 | `CMoralTrigger_TRIGIM_RES_00010::TriggerStart` |
| N07 | 0x24b270 | `CMoralTrigger_TRIGIM_RES_00020::TriggerStart` |
| N07 | 0x24ca90 | `CMoralTrigger_TRIGIM_RES_00030::TriggerStart` |
| N07 | 0x24dea0 | `CMoralTrigger_TRIGIM_RES_00040::TriggerStart` |
| N07 | 0x24ecf0 | `CMoralTrigger_TRIGIM_RES_00050::TriggerStart` |
| N07 | 0x24f330 | `CMoralTrigger_TRIGIM_PRG_00120::TriggerStart` |
| N07 | 0x24fcc0 | `CMoralTrigger_TRIGIM_PRG_00140::TriggerStart` |
| N07 | 0x2cfe90 | `GameProcess_Contract::InitYear` |
| N07 | 0x2d3ff0 | `GameProcess_Contract::OfficializeNewU23Transfer` |
| N07 | 0x2d7c60 | `GameProcess_Contract::InterSeason` |
| N07 | 0x2dd6d0 | `GameProcess_Contract::InitContractPreferencePreset` |
| N07 | 0x2de3e0 | `GameProcess_Contract::ComputeContractPreferencePreset` |
| N07 | 0x2f2b30 | `GM2_CGameProcess_CyclistRandomInit::CyclistRandomInit` |
| N07 | 0x2f49b0 | `GM2_CGameProcess_CyclistRandomInit::InitContractPreferencesOld` |
| N07 | 0x2f8190 | `GameProcess_DayFeelings::ComputeMotivation` |
| N07 | 0x3698e0 | `GameProcess_Moral::InitMapMoralImpact` |
| N07 | 0x3703d0 | `GameProcess_Moral::pGetTriggerImpactMoral` |
| N07 | 0x370500 | `GameProcess_Moral::InsertImpactMoral` |
| N07 | 0x371000 | `GameProcess_Moral::CheckMaxImpact` |
| N07 | 0x371ba0 | `GameProcess_Moral::GetAverageMoraleInBusForRole` |
| N07 | 0x372030 | `GameProcess_Moral::GetAverageMoraleInBus` |
| N07 | 0x372680 | `GameProcess_Moral::Export` |
| N07 | 0x3729b0 | `GameProcess_Moral::m_fnConsoleAction` |
| N07 | 0x3cd870 | `GM2_CGameProcess_Satisfaction::Init` |
| N07 | 0x3ce140 | `GM2_CGameProcess_Satisfaction::MonthturnProcess` |
| N07 | 0x3ce2d0 | `GM2_CGameProcess_Satisfaction::YearTurn` |
| N07 | 0x3ce580 | `GM2_CGameProcess_Satisfaction::RaceInscription` |
| N07 | 0x3ced60 | `GM2_CGameProcess_Satisfaction::NotifyLoadGame` |
| N07 | 0x3cf550 | `GM2_CGameProcess_Satisfaction::SaveToDb` |
| N07 | 0x3cf870 | `GM2_CGameProcess_Satisfaction::GetSubSatisfactionValue` |
| N07 | 0x3cf9b0 | `GM2_CGameProcess_Satisfaction::CreateNewCyclist` |
| N07 | 0x3cfcf0 | `GM2_CGameProcess_Satisfaction::EndStage` |
| N07 | 0x4731d0 | `GameProcess_Transfer::FindAvailableCyclists` |
| N07 | 0x498250 | `GameProcess_Transfer::GetCyclistInterestBase` |
| N07 | 0x4985a0 | `GameProcess_Transfer::GetCyclistInterestValue` |
| N07 | 0x4987f0 | `GameProcess_Transfer::ShiftNationality` |
| N07 | 0x4e3e20 | `cRaceEval::BuildRaceEval` |
| N07 | 0xa6a50 | `RegSignal_GetCurrentStageID::Fire` |
| N07 | 0xc5bc0 | `std::_Ref_count_base::_Decref` |
| N08 | 0x171b30 | `Game_Cycling::GetTeamColor` |
| N08 | 0x1ac6a0 | `GameTools::pGetSubsetCyclistInTeam` |
| N08 | 0x1c5660 | `CalendarTools::GetVecGS2TeamWithSpecialWildCard` |
| N08 | 0x1df4c0 | `cCaracProfile::vecGetQuality` |
| N08 | 0x1e0560 | `cCaracProfile::GetBestRiderType` |
| N08 | 0x345740 | `GameProcess_InvestmentCyclist::vecGetTeamInvestmentType` |
| N08 | 0x3b6cc0 | `GM2_CGameProcess_RosterSeason::BuildCyclingPlanningGroup` |
| N08 | 0x3b9550 | `CPlanifCyclistGroup::ComputeOrientationTour` |
| N08 | 0x3b9ae0 | `CPlanifCyclistGroup::ComputeOrientationSprint` |
| N08 | 0x3b9cc0 | `CPlanifCyclistGroup::ComputeOrientationClassic` |
| N08 | 0x409120 | `GM2_CGameProcess_Sponsors::UpdateTeamSponsor` |
| N08 | 0x437ed0 | `GM2_CGameProcess_Fitness::GetMapCaracManager` |
| N08 | 0x4395f0 | `GM2_CGameProcess_TeamManager::MonthTurn` |
| N08 | 0x4396a0 | `GM2_CGameProcess_TeamManager::InitTeamVector` |
| N08 | 0x43a440 | `GM2_CGameProcess_TeamManager::GetRegionImportanceForTeam` |
| N08 | 0x43b070 | `GM2_CGameProcess_TeamManager::TeamManagerPreInit` |
| N08 | 0x43b090 | `GM2_CGameProcess_TeamManager::TeamManagerInit` |
| N08 | 0x43d110 | `GM2_CGameProcess_TeamManager::TeamManagerIntersaison` |
| N08 | 0x43f9d0 | `GM2_CGameProcess_TeamManager::SaveDataForPreviousYear` |
| N08 | 0x440450 | `GM2_CGameProcess_TeamManager::UpdateTeamEvaluation` |
| N08 | 0x440650 | `GM2_CGameProcess_TeamManager::ComputeTeamValue` |
| N08 | 0x4408b0 | `GM2_CGameProcess_TeamManager::LogMultiTeamValues` |
| N08 | 0x440b80 | `GM2_CGameProcess_TeamManager::ComputeAllTeamValues` |
| N08 | 0x4415f0 | `GM2_CGameProcess_TeamManager::ComputeAllNationalTeamValues` |
| N08 | 0x442020 | `GM2_CGameProcess_TeamManager::ComputeAllTeamEvals_NextYear` |
| N08 | 0x4421f0 | `GM2_CGameProcess_TeamManager::GetBestRiderFromTeam` |
| N08 | 0x4423e0 | `GM2_CGameProcess_TeamManager::GetTeamClass` |
| N08 | 0x443f20 | `GM2_CGameProcess_TeamManager::CreateNewTeam` |
| N08 | 0x446d30 | `GM2_CGameProcess_TeamManager::strFindTeamAbrAvailable` |
| N08 | 0x448840 | `GM2_CGameProcess_TeamManager::AddTeamToHistory` |
| N08 | 0x44b600 | `GM2_CGameProcess_TeamManager::AddCyclistToHistory` |
| N08 | 0x44e300 | `cSquadEval::Insert` |
| N08 | 0x44e5c0 | `cSquadEval::ExportTeamCategories` |
| N08 | 0x44eaf0 | `cSquadEval::ComputeTeamValue` |
| N08 | 0x44ed90 | `cSquadEval::GetTeamsScores` |
| N08 | 0x470790 | `GameProcess_Transfer::MonthTurn` |
| N08 | 0x48df00 | `GameProcess_Transfer::SetProCyclistTeamContractProposal` |
| N08 | 0x4dfd10 | `DateFormat::GetFormattedDate` |
| N08 | 0x4e1d90 | `ProCyclist::GetLevel` |
| N08 | 0x4e7a20 | `SkillTree::GetSkillLevel` |
| N08 | 0x5776d0 | `IRC2_CAbstractRace::InitCyclists` |
| N08 | 0x5a1a50 | `IRC2_CTeamManager::AddTeam` |
| N08 | 0x619600 | `IRS2_CTeamManager::GetStaticClassID` |
| N08 | 0x627070 | `IRS2_CAbstractRace::GetIndexFromTeam` |
| N08 | 0x62bb90 | `IRS2_CAbstractRace::InitFactory` |
| N08 | 0x683200 | `IRS2_CTeam::Init` |
| N08 | 0x685a10 | `IRS2_CTeamManager::Init` |
| N08 | 0x686080 | `IRS2_CTeamManager::Serialize` |
| N08 | 0xa5c80 / 0x1f65e0 | `CLogToFile::LogText` |
| N08 | 0xbd2c0 | `CyaRenderer::SerializationManager::EndArchive` |
| N08 | 0xc62a0 | `RegSignal_GetTeamManager::Fire` |
| N08 | 0xc6d50 | `RegSignal_GetCalendarPeriodeInfo::Fire` |
| N09 | 0x1abe90 | `GameTools::pGetSubsetMainTeam` |
| N09 | 0x1df0d0 | `cCaracProfile::iGetCaracSpeHistory` |
| N09 | 0x1e5160 | `cRiderCaracSpe::Update` |
| N09 | 0x1e6250 | `cRiderCaracSpe::UpdateInterSeason` |
| N09 | 0x1f8a50 | `GM2_CGameProcess_Fitness::InterSeason` |
| N09 | 0x2cca80 | `GameProcess_Event::GetAllEvent` |
| N09 | 0x2cf200 | `GameProcess_Contract::DayTurn` |
| N09 | 0x2d1d00 | `GameProcess_Contract::CleanOldInactiveContracts` |
| N09 | 0x2d2d50 | `GameProcess_Contract::ActiveContract` |
| N09 | 0x304ab0 | `GM2_CGameProcess_Equipments::BrandSwitch` |
| N09 | 0x327c10 | `GM2_CGameProcess_Finance::FinanceInterSeason` |
| N09 | 0x32b690 | `GM2_CGameProcess_Finance::FinancialOperationWithDate` |
| N09 | 0x35f0c0 | `GM2_CGameProcess_ManagerSatisfaction::InterSeason` |
| N09 | 0x3f2940 | `CTeamSponsor::iGetTeamBudgetAnnual` |
| N09 | 0x3f2a70 | `CTeamSponsor::bTeamChangeSponsor` |
| N09 | 0x41df00 | `GM2_CGameProcess_SponsorsObjective::SponsorsInterSeason` |
| N09 | 0x42dd10 | `GM2_CGameProcess_SponsorsObjective::UpdateConfidenceEffectif` |
| N09 | 0x467d70 | `GM2_CGameProcess_TrainingStages::GetTrainingStageObject` |
| N09 | 0x4eb8c0 | `TrainingStages::StagePayHalfCommon` |
| N09 | 0x7d8970 | `DBS_CColumn::SetStringData` |
| N09 | 0x945f0 | `Net_CArgument::Set_i32Value` |
| N10 | 0x1ae030 | `GameTools::iGetLastStageFinishOfRace` |
| N10 | 0x1bb450 | `CalendarEvent_PostDeadline::ResolveTrigger` |
| N10 | 0x1dfc80 | `cCaracProfile::GetRiderTypeScore` |
| N10 | 0x2677c0 | `GM2_CGameProcess_Calendar::ResolveWildCards` |
| N10 | 0x2e1ad0 | `GameProcess_Contract::UpdateInterestCyclsitPreContract` |
| N10 | 0x2e40d0 | `GameProcess_Contract::SendCareerPreContractVariationMail` |
| N10 | 0x378540 | `CEvent::IsLastRep` |
| N10 | 0x48d990 | `GameProcess_Transfer::SendProCyclistPreContractStartNews` |
| N10 | 0x492c00 | `GameProcess_Transfer::ProcyclistPreContractBuild` |
| N10 | 0x4948a0 | `GameProcess_Transfer::ProcyclistPreContractTeamInterest` |
| N10 | 0x495920 | `GameProcess_Transfer::ProcyclistPreContractMonthTurn` |
| N10 | 0x4e7e00 | `SkillTree::SetSkillUse` |
| N10 | 0x703a30 | `Gui_Shell_CManager::SetEnvironmentVariable_Hungarian` |
| N10 | 0x7be1d0 | `DBS_CQuery::SetRootOperator` |
| N10 | 0xc6b30 | `RegSignal_GetMaxTeamForRace::Fire` |
| N11 | 0x2d1550 | `GameProcess_Contract::DecreaseRefusalCooldown` |
| N11 | 0x2dd8c0 | `GameProcess_Contract::InitContractFidelity` |
| N11 | 0xc6470 | `RegSignal_GetCurrentDate::Fire` |
| N12 | 0x22e7e0 | `GM2_CAbstractGameProcess::StartProcess` |
| N12 | 0x22e9d0 | `GM2_CAbstractGameProcess::EndProcess` |
| N12 | 0x38f840 | `GM2_CGameProcess_PrepareTeamsForStage::PrepareStage` |
| N12 | 0x38fb80 | `GM2_CGameProcess_PrepareTeamsForStage::PrepareTeamForStage` |
| N12 | 0x3906c0 | `GM2_CGameProcess_PrepareTeamsForStage::SetFavorisForStage` |
| N12 | 0x391d20 | `GM2_CGameProcess_PrepareTeamsForStage::GetScoreForStageFavoris` |
| N12 | 0x479fd0 | `GameProcess_Transfer::UpdateSubsetCyclistNextSeason` |
| N12 | 0x485f00 | `GameProcess_Transfer::TransferValidation` |
| N13 | 0x1aa200 | `GameTools::iGetAnnualOperatingCosts` |
| N13 | 0x1b17b0 | `GameTools::CustomOption_fGetRacePrimeRatio` |
| N13 | 0x308100 | `GM2_CGameProcess_Equipments::ComputeBudgets` |
| N13 | 0x3091e0 | `GM2_CGameProcess_Equipments::ComputeBrandEvals` |
| N13 | 0x327e90 | `GM2_CGameProcess_Finance::FinanceMonthTurn` |
| N13 | 0x327ef0 | `GM2_CGameProcess_Finance::FinanceDayTurn` |
| N13 | 0x327f70 | `GM2_CGameProcess_Finance::PayMonthlyOperatingCosts` |
| N13 | 0x328510 | `GM2_CGameProcess_Finance::CreateFinanceNews` |
| N13 | 0x328b40 | `GM2_CGameProcess_Finance::GetPlayerStaffSalariesMonthly` |
| N13 | 0x329cf0 | `GM2_CGameProcess_Finance::PayCyclists` |
| N13 | 0x32ad80 / 0x32b3e0 | `GM2_CGameProcess_Finance::GetCyclistsSalariesMonthly` |
| N13 | 0x32b670 | `GM2_CGameProcess_Finance::FinancialOperation` |
| N13 | 0x32c1f0 | `GM2_CGameProcess_Finance::EndStage` |
| N13 | 0x32c770 | `GM2_CGameProcess_Finance::ComputeCheckPointsPrizes` |
| N13 | 0x32d360 | `GM2_CGameProcess_Finance::ComputeStagePrizes` |
| N13 | 0x32d9c0 | `GM2_CGameProcess_Finance::ComputeRacePrizes` |
| N13 | 0x32e410 | `GM2_CGameProcess_Finance::ComputeJerseyWearing` |
| N13 | 0x32ec00 | `GM2_CGameProcess_Finance::SendPrizes` |
| N13 | 0x32f380 | `GM2_CGameProcess_Finance::GetPrimes` |
| N13 | 0x32fb40 | `GM2_CGameProcess_Finance::GetClassif` |
| N13 | 0x3301c0 | `GM2_CGameProcess_Finance::UpdatePrizes` |
| N13 | 0x3310a0 | `GM2_CGameProcess_Finance::m_fnConsoleAction` |
| N13 | 0x331450 | `GM2_CGameProcess_Finance::iGetPlayerStartingFund` |
| N13 | 0x345f40 | `GameProcess_InvestmentCyclist::NewInvestmentCyclist` |
| N13 | 0x3ee560 | `CTeamSponsor::GetSingleton` |
| N13 | 0x3f1550 | `CTeamSponsor::lstGetTeamSponsorContract` |
| N13 | 0x3f2180 | `CTeamSponsor::pGetSponsorTeamContract` |
| N13 | 0x3f2250 | `CTeamSponsor::iComputeSponsorBudget` |
| N13 | 0x3f2510 | `CTeamSponsor::iGetSponsorBudget` |
| N13 | 0x417680 | `GM2_CGameProcess_Sponsors::iGetSponsorOfferBudget` |
| N13 | 0x417ea0 | `GM2_CGameProcess_Sponsors::bNewSponsorPositionIsValid` |
| N13 | 0x418830 | `GM2_CGameProcess_Sponsors::UpdateSponsorBudget` |
| N13 | 0x41dfa0 | `GM2_CGameProcess_SponsorsObjective::EndStage` |
| N13 | 0x41e680 | `GM2_CGameProcess_SponsorsObjective::ResultObjectiveCatched` |
| N13 | 0x41e870 | `GM2_CGameProcess_SponsorsObjective::UpdateObjective` |
| N13 | 0x41fb70 | `GM2_CGameProcess_SponsorsObjective::bObjectifTypeIsCompatible` |
| N13 | 0x41ff00 | `GM2_CGameProcess_SponsorsObjective::iGetSponsorConfidence` |
| N13 | 0x420840 | `GM2_CGameProcess_SponsorsObjective::iGetTeamConfidence` |
| N13 | 0x421120 | `GM2_CGameProcess_SponsorsObjective::iGetRaceVisibilityLevel` |
| N13 | 0x421d70 | `GM2_CGameProcess_SponsorsObjective::GenerateSponsorRaceImportance` |
| N13 | 0x423760 | `GM2_CGameProcess_SponsorsObjective::GenerateSponsorRaceInterest` |
| N13 | 0x42ee40 | `GM2_CGameProcess_SponsorsObjective::iGetConfidenceObjectiveEffectif` |
| N13 | 0x42f860 | `GM2_CGameProcess_SponsorsObjective::iGetYoungConfidenceMatch` |
| N13 | 0x42fb40 | `GM2_CGameProcess_SponsorsObjective::iGetYoungConfidenceExpected` |
| N13 | 0x42fd30 | `GM2_CGameProcess_SponsorsObjective::fGetYoungConfidence` |
| N13 | 0x430380 | `GM2_CGameProcess_SponsorsObjective::iGetNationalityConfidenceMatch` |
| N13 | 0x431140 | `GM2_CGameProcess_SponsorsObjective::iGetNationalityConfidenceExpected` |
| N13 | 0x431360 | `GM2_CGameProcess_SponsorsObjective::fGetNationalityConfidence` |
| N13 | 0x474fa0 | `GameProcess_Transfer::ComputeAITeamProjects` |
| N13 | 0x477590 | `GameProcess_Transfer::ComputeTeamBudgetEvolutions` |
| N13 | 0x48c520 | `GameProcess_Transfer::SendEvoBudgetNews` |
| N13 | 0x4bb7d0 | `GM2_CGameProcess_Staff::HireStaff` |
| N13 | 0x4fe700 | `TransferProjectTeam::SetBudgetEvolutionAndFreezeNextYears` |
| N13 | 0x7bcc20 | `DBS_CAccessor::fAdd` |
| N14 | 0x172120 | `Game_Cycling::Localize` |
| N14 | 0x1b4650 | `GameTools::CustomOption_bRandomPotentialEnabled` |
| N14 | 0x1dcd80 | `cCaracProfile::LoadFromDB` |
| N14 | 0x1dded0 | `cCaracProfile::SetLimit` |
| N14 | 0x1de010 | `cCaracProfile::SetPotential` |
| N14 | 0x1f8c10 | `GM2_CGameProcess_Fitness::InitNewGen` |
| N14 | 0x225f80 | `GM2_CCommonTools::GetCyclistAge` |
| N14 | 0x226ba0 | `GM2_CCommonTools::GetHumanTeamU23` |
| N14 | 0x2f1cf0 | `GM2_CGameProcess_CyclistRandomInit::FillMapBaseCaracs` |
| N14 | 0x2f2a60 | `GM2_CGameProcess_CyclistRandomInit::PreInit` |
| N14 | 0x2f2c10 | `GM2_CGameProcess_CyclistRandomInit::InitLimitCharac` |
| N14 | 0x2f3600 | `GM2_CGameProcess_CyclistRandomInit::InitRandomPotentials` |
| N14 | 0x2f3900 | `GM2_CGameProcess_CyclistRandomInit::InitFavoriteRaces` |
| N14 | 0x47ce40 | `GameProcess_Transfer::AIDraftU23` |
| N14 | 0x4805a0 | `GameProcess_Transfer::FindAvailableCyclistsForDraft` |
| N14 | 0x481690 | `GameProcess_Transfer::FindInterestedAITeamsForDraft` |
| N14 | 0x482950 | `GameProcess_Transfer::AIFinalOpenDraft` |
| N14 | 0x484010 | `GameProcess_Transfer::ComputeTeamRegionsMap` |
| N14 | 0x4a4af0 | `CCountryStructureAndPopularity::iGetStructure2` |
| N14 | 0x4a4b20 | `CCountryStructureAndPopularity::SetVecTypeRiderWeight` |
| N14 | 0x4a5190 | `GM2_CGameProcess_YoungRiders::PreInit` |
| N14 | 0x4a89b0 | `GM2_CGameProcess_YoungRiders::m_fnConsoleAction` |
| N14 | 0x4ad910 | `CCountryStructureAndPopularity::ComputeRegion` |
| N14 | 0x4af7d0 | `CCyclistNewGens::insertDB` |
| N14 | 0x4e0a60 | `PersistentTools::GetProgressionSlopeZone` |
| N14 | 0x6f3bd0 | `CDateYMD::GetMaxDayOfMonth` |
| N14 | 0x704310 | `Gui_Shell_CManager::Eval` |
| N14 | 0x7bc020 / 0x7bc6f0 | `DBS_CAccessor::szGet` |
| N14 | 0x7bceb0 | `DBS_CAccessor::Sort` |
| N14 | 0x7be250 | `DBS_CQuery::AddIntCondition` |
| N14 | 0x7be290 | `DBS_CQuery::AddFloatCondition` |
| N14 | 0x7d8c10 | `DBS_CColumn::SetListSize` |
| N14 | 0x7d8f30 | `DBS_CColumn::SetListIntValue` |
| N14 | 0x9c9c0 | `AnonymousStat::Acc` |
| N15 | 0x15b3b0 | `RegSignal_GetHumanNationalTeam::Fire` |
| N15 | 0x1b1250 | `GameTools::uiGetGameSeed` |
| N15 | 0x1bbf20 | `RegSignal_GetInvitationState::Fire` |
| N15 | 0x1f6a80 | `cCaracProfile::GetAverage` |
| N15 | 0x20a370 | `GM2_CAbstractGameManager::GetCurrentDate` |
| N15 | 0x2d9170 | `GameProcess_Contract::ComputeRetirements` |
| N15 | 0x2d9a30 | `GameProcess_Contract::NewsRetirement` |
| N15 | 0x2da650 | `GameProcess_Contract::ProceedRetirements` |
| N15 | 0x347ad0 | `GameProcess_InvestmentCyclist::ProceedRetirements` |
| N15 | 0x37f850 | `GameProcess_NationalTeamsRaces::iGetMaxNationalCyclist` |
| N15 | 0x3b4b00 | `GM2_CGameProcess_RosterSeason::RosterYearTurn` |
| N15 | 0x3b4e70 | `GM2_CGameProcess_RosterSeason::aiGetCyclistHierarchyLimit` |
| N15 | 0x3b50b0 | `GM2_CGameProcess_RosterSeason::BuildCyclistHierarchy` |
| N15 | 0x3ba2e0 | `GM2_CGameProcess_RosterSeason::RosterInit` |
| N15 | 0x3ba350 | `GM2_CGameProcess_RosterSeason::ProceedCyclistProInscription` |
| N15 | 0x3bad00 | `GM2_CGameProcess_RosterSeason::RosterPrepareRace` |
| N15 | 0x3bc150 | `GM2_CGameProcess_RosterSeason::MakeTeamCareerYoungRoster` |
| N15 | 0x3bdd40 | `GM2_CGameProcess_RosterSeason::MakeTeamCareerNormalRoster` |
| N15 | 0x3c1210 | `GM2_CGameProcess_RosterSeason::SelectNationalChampionshipCriterium` |
| N15 | 0x3c2e10 | `GM2_CGameProcess_RosterSeason::AutoFixRoster` |
| N15 | 0x3c3730 | `GM2_CGameProcess_RosterSeason::m_fnConsoleAction` |
| N15 | 0x3c5f70 | `GM2_CGameProcess_RosterSeason::RosterMonthTurn` |
| N15 | 0x3c93b0 | `GM2_CGameProcess_RosterSeason::iGetOrientationRaceTypeScore` |
| N15 | 0x3ca480 | `GM2_CGameProcess_RosterSeason::GetCyclistNbDayOfRaceforPeriod` |
| N15 | 0x3ca6a0 | `GM2_CGameProcess_RosterSeason::NewsAssistantPres` |
| N15 | 0x4bd200 | `GM2_CRoster::GetCyclistId` |
| N15 | 0x4bd2f0 | `GM2_CRoster::AddCyclist` |
| N15 | 0x4bd350 | `GM2_CRoster::RemoveCyclist` |
| N15 | 0x4d2230 | `CSeasonProgram::pGetCyclistProgram` |
| N15 | 0xc6b70 | `RegSignal_GetRaceCyclistByTeam::Fire` |
| N15 | 0xff340 | `RegSignal_GetRoster::Fire` |
| N16 | 0x2cc990 | `RegSignal_IsHumanTeam::Fire` |
| N16 | 0x379930 | `GameProcess_NationalTeamsRaces::InitTableCyclistNationalSelection` |
| N16 | 0x37a6a0 | `GameProcess_NationalTeamsRaces::InitTableNationalTeam` |
| N16 | 0x37e690 | `GameProcess_NationalTeamsRaces::NationalTeamRacePreSelectHumanTeam` |
| N16 | 0x471480 | `GameProcess_Transfer::InitYear` |
| N16 | 0x481b50 | `GameProcess_Transfer::GenerateTransferWishFromTeamWishDB` |
| N16 | 0x482ea0 | `GameProcess_Transfer::AIDraftDistribution` |
| N16 | 0x4f8fe0 | `TeamRegions::GetRegionImportance` |
| N16 | 0x4f90d0 | `TransferCyclist::CompareTransferScore` |
| N16 | 0x6bab90 | `cAchievements::IsRiderInHumanControlledNationalTeam` |
| N16 | 0xc74d0 | `CPlanifCyclistGroup::Decode` |
| N17 | 0x1ed440 | `CFitnessProfile::GetWeekTrainingTarget` |
| N17 | 0x1f4ca0 | `CFitnessProfile_ProCyclist::fComputeGainPrepa` |
| N17 | 0x1f5630 | `CFitnessProfile_ProCyclist::ComputeTrainingProgram` |
| N17 | 0x1fb230 | `GM2_CGameProcess_Fitness::GetFitnessProfile` |
| N17 | 0x1fb980 | `GM2_CGameProcess_Fitness::GetCyclistTrainingPreparation` |
| N17 | 0x338310 | `GM2_CGameProcess_Injuries::SetCyclistInjury` |
| N17 | 0x33c090 | `GM2_CGameProcess_Injuries::ManageInjury` |
| N17 | 0x340f00 | `GameProcess_Interruption::GetParam` |
| N17 | 0x3413c0 | `GameProcess_Interruption::SetParamOut` |
| N17 | 0x3437b0 | `GameProcess_Interruption::GetParamIn_ProCyclistTrainingNewYear` |
| N17 | 0x343a20 | `GameProcess_Interruption::GetParamOut_ProCyclistTrainingNewYear` |
| N17 | 0x343c90 | `GameProcess_Interruption::SetParamOut_ProCyclistTrainingNewYear` |
| N17 | 0x3eb030 | `GM2_CGameProcess_SkillTree::SkillTree_BuySkill` |
| N17 | 0x3eb4c0 | `GM2_CGameProcess_SkillTree::SkillTree_TrainingFatigueIncrease` |
| N17 | 0x3eb770 | `GM2_CGameProcess_SkillTree::SkillTree_Training_GetBlockTimeSlot` |
| N17 | 0x4545b0 | `GM2_CGameProcess_Trainer::GetCoachTrainingModifier` |
| N17 | 0x454ec0 | `GM2_CGameProcess_Trainer::ChangeTrainerRole` |
| N17 | 0x4559a0 | `GM2_CGameProcess_Trainer::FindCoachRelation` |
| N17 | 0x459e20 | `GM2_CGameProcess_Training::NotifyLoadGame` |
| N17 | 0x45ab60 | `GM2_CGameProcess_Training::GetProgressionColumn` |
| N17 | 0x45ac40 | `GM2_CGameProcess_Training::UpdateCaracProgressionSaving` |
| N17 | 0x45b3d0 | `GM2_CGameProcess_Training::StoreProgression` |
| N17 | 0x45b850 | `GM2_CGameProcess_Training::GetPreviousCaracProgression` |
| N17 | 0x45c640 | `GM2_CGameProcess_Training::GetRiderProgressionBias` |
| N17 | 0x45ca60 / 0x45d7d0 | `GM2_CGameProcess_Training::NewLevelTest` |
| N17 | 0x45d230 / 0x45d7d0 | `GM2_CGameProcess_Training::ComputeProgressionLevel` |
| N17 | 0x45d600 | `GM2_CGameProcess_Training::PrecomputeProgressionLevel` |
| N17 | 0x45db40 | `GM2_CGameProcess_Training::GetProgressionLevelCarac` |
| N17 | 0x45e8c0 | `GM2_CGameProcess_Training::CanProgressOnLevelUp` |
| N17 | 0x45eaa0 | `GM2_CGameProcess_Training::FindGainPot` |
| N17 | 0x460260 | `GM2_CGameProcess_Training::SetTrainerAndExercise` |
| N17 | 0x460460 | `GM2_CGameProcess_Training::m_fnConsoleAction` |
| N17 | 0x4608c0 | `GM2_CGameProcess_Training::GetTrainingData` |
| N17 | 0x461460 | `CProCyclistTrainingData::Save` |
| N17 | 0x4618a0 | `CProCyclistTrainingData::eGetBlock` |
| N17 | 0x461960 | `CProCyclistTrainingData::iGetNbTimeSlot` |
| N17 | 0x461be0 | `CProCyclistTrainingData::SetBlock` |
| N17 | 0x462060 | `CProCyclistTrainingData::SetCopyTimeSlot` |
| N17 | 0x462340 / 0x4629b0 | `CProCyclistTrainingData::bCanSetBlock` |
| N17 | 0x462a80 | `CProCyclistTrainingData::CanBeFollowing` |
| N17 | 0x462cd0 | `CProCyclistTrainingData::iGetRemainingBlock` |
| N17 | 0x462dc0 | `CProCyclistTrainingData::fGetLevelUpTypeRiderRatio` |
| N17 | 0x4632f0 | `CProCyclistTrainingData::iComputeXpEvolution` |
| N17 | 0x463390 | `CProCyclistTrainingData::BuySkill` |
| N17 | 0x463740 | `CProCyclistTrainingData::DecodeTraining` |
| N17 | 0x463c40 | `CProCyclistTrainingData::DecodeCopyTraining` |
| N17 | 0x4642a0 | `CProCyclistTrainingData::EncodeTraining` |
| N17 | 0x464610 | `CProCyclistTrainingData::EncodeCopyTraining` |
| N17 | 0x464a40 | `CProCyclistTrainingData::TypeRiderIdToTimeSlot` |
| N17 | 0x465e60 | `GM2_CGameProcess_TrainingStages::Init` |
| N17 | 0x468180 | `GM2_CGameProcess_TrainingStages::GetTrainingCampCost` |
| N17 | 0x468630 | `GM2_CGameProcess_TrainingStages::GetTrainingCampRequestStaff` |
| N17 | 0x468fa0 | `GM2_CGameProcess_TrainingStages::CancelStage` |
| N17 | 0x4e1740 | `ProCyclist::GetAllXp` |
| N17 | 0x4e1b10 | `ProCyclist::GetCurrentXp` |
| N17 | 0x4e9850 | `TrainingStages::GetCurrentCLMEBonus` |
| N17 | 0x4e9b10 | `TrainingStages::InitStageCommon` |
| N17 | 0x4f0870 | `TrainingStage_Preparation::PostStageDay` |
| N17 | 0x4f1a40 | `TrainingStage_Preparation::ManagePreparationTrainingCamp` |
| N17 | 0x4f3d10 | `TrainingStage_Recup::PostStageDay` |
| N17 | 0x4f46e0 | `TrainingStage_TTT::FinishStage` |
| N17 | 0xc5d50 | `Net_CArgument::Get_f32Value` |
| N17 | 0xc6760 | `RegSignal_GetTrainingCampCost::Fire` |
| N17 | 0xc7310 | `CProCyclistTrainingData::GetDate` |
| N18 | 0x1ddd90 | `cCaracProfile::SetCarac` |
| N18 | 0x1de1b0 | `cCaracProfile::GetDeltaAndLimits` |
| N18 | 0x1e0f50 | `cCaracProfile::fGetPotentialTypeRider` |
| N18 | 0x20ea80 | `GM2_CAbstractGameManager::GetCurrentRaceId` |
| N18 | 0x258190 | `cProcyclistTriggers::NotifyPassUp` |
| N18 | 0x2582e0 | `cProcyclistTriggers::NotifyLevelUp` |
| N18 | 0x258dc0 | `cProcyclistTriggers::GetValue` |
| N18 | 0x2f5ad0 | `std::stoi` |
| N18 | 0x2f6050 | `GameProcess_DayFeelings::GetDayFeelings` |
| N18 | 0x2f6330 | `GameProcess_DayFeelings::ComputeStageDayFeelings` |
| N18 | 0x2f6d20 | `GameProcess_DayFeelings::GetHumanTeams` |
| N18 | 0x2f7330 | `GameProcess_DayFeelings::ComputeCyclistDayFeelings` |
| N18 | 0x2f7d40 | `GameProcess_DayFeelings::ComputeStageReconDayFeeling` |
| N18 | 0x2f8730 | `GameProcess_DayFeelings::ComputeMotivation_CheckInRace` |
| N18 | 0x2f9170 | `GameProcess_DayFeelings::iGetRDCPoolValue` |
| N18 | 0x2fa520 | `GameProcess_DayFeelings::m_fnConsoleAction` |
| N18 | 0x31f730 | `GM2_CGameProcess_Equipments::UpdateRaceEquipments` |
| N18 | 0x3474d0 | `GameProcess_InvestmentCyclist::AddCyclistCaracBonus` |
| N18 | 0x3d8400 | `GM2_CGameProcess_Scout::MakeReport` |
| N18 | 0x4e1920 | `ProCyclist::GetXPBonusWithModifier` |
| N18 | 0x4e21c0 | `ProCyclist::AddPComp` |
| N18 | 0x4e27a0 | `ProCyclist::FindGainPot` |
| N18 | 0x68d1a0 | `IRS3_CRoadCyclist::InitCharacsDayFeelings` |
| N19 | 0x164ee0 | `Game_Cycling::CreateGameManager` |
| N19 | 0x1eb2c0 | `CFitnessProfile::log_energy` |
| N19 | 0x1eb6c0 | `CFitnessProfile::SetSicknessPhase` |
| N19 | 0x1eb760 | `CFitnessProfile::UpdateSickness` |
| N19 | 0x1eb900 | `CFitnessProfile::EndSickness` |
| N19 | 0x1f38e0 | `CFitnessProfile_OneOff::Init` |
| N19 | 0x1f9150 | `GM2_CGameProcess_Fitness::PreStage` |
| N19 | 0x1fab20 | `GM2_CGameProcess_Fitness::GetWeeklyProgression` |
| N19 | 0x1ff090 | `GM2_CGameProcess_Fitness::m_fnConsoleAction` |
| N19 | 0x339fb0 | `GM2_CGameProcess_Injuries::RemoveCyclistInjury` |
| N19 | 0x3417e0 | `GameProcess_Interruption::Resolve` |
| N19 | 0x4aeb00 | `CCyclistNewGens::InitTRPotential` |
| N19 | 0x4e0600 | `PersistentTools::BuildPtmapVector` |
| N19 | 0x4e06d0 | `PersistentTools::FindProgressionSlope` |
| N19 | 0xc6120 | `Net_CArgument::Get_CPointerValue` |
| N20 | 0x127710 | `AutoDebugLogger::EndStage` |
| N20 | 0x1307c0 | `CTStageDataManager::fGetStageFatigueCost` |
| N20 | 0x1b4800 | `GameTools::CustomOption_bRandomFitnessEnabled` |
| N20 | 0x1e8160 | `CFitnessProfile::PeakReached` |
| N20 | 0x1e8280 | `CFitnessProfile::PeakOver` |
| N20 | 0x1e82e0 | `CFitnessProfile::RecordFitPeakHistory` |
| N20 | 0x1e87d0 | `CFitnessProfile::UpdateFitPeakHistory` |
| N20 | 0x1e91d0 | `CFitnessProfile::LoadFromDB` |
| N20 | 0x1ea6b0 | `CFitnessProfile::SaveToDB` |
| N20 | 0x1eb970 | `CFitnessProfile::NotifyRaceEnergySpent` |
| N20 | 0x1ec030 | `CFitnessProfile::ComputeProfile` |
| N20 | 0x1f1e30 | `CFitnessProfile_Career::DailyPeakBonus` |
| N20 | 0x1f1f40 | `CFitnessProfile_Career::FatigueBashOnPeak` |
| N20 | 0x1f2880 | `CFitnessProfile_Career::NotifyEndStage` |
| N20 | 0x1f2c10 | `CFitnessProfile_Career::IsInPeakPreparation` |
| N20 | 0x1f2e50 | `CFitnessProfile_Career::GetPeakCoeffs` |
| N20 | 0x1f3a20 | `CFitnessProfile_OneOff::NotifyRaceEnergySpent` |
| N20 | 0x1f4c80 | `CFitnessProfile_ProCyclist::NotifyEndStage` |
| N20 | 0x1f8250 | `GM2_CGameProcess_Fitness::WeekTurn` |
| N20 | 0x1f8330 | `GM2_CGameProcess_Fitness::PreInit` |
| N20 | 0x1f9940 | `GM2_CGameProcess_Fitness::NotifySaveDbServer` |
| N20 | 0x1fa170 | `GM2_CGameProcess_Fitness::LoadDataPreInit` |
| N20 | 0x1fa6d0 | `GM2_CGameProcess_Fitness::GetCyclistFatigue` |
| N20 | 0x20ab40 | `GM2_CAbstractGameManager::BashFatigue` |
| N20 | 0x335370 | `GM2_CGameProcess_Injuries::CreateInRaceInjury` |
| N20 | 0x3356b0 | `GM2_CGameProcess_Injuries::CreateDebugInjury` |
| N20 | 0x335990 | `GM2_CGameProcess_Injuries::CreateInjuryNews` |
| N20 | 0x335c70 | `GM2_CGameProcess_Injuries::CreateSicknessConfirmedNews` |
| N20 | 0x3377f0 | `GM2_CGameProcess_Injuries::GetInjuryAggravatedVersion` |
| N20 | 0x3379c0 | `GM2_CGameProcess_Injuries::GetInjuryString` |
| N20 | 0x33a820 | `GM2_CGameProcess_Injuries::iLookForInjury` |
| N20 | 0x33b0c0 | `GM2_CGameProcess_Injuries::ComputeRandomInjuryDuration` |
| N20 | 0x33b850 | `GM2_CGameProcess_Injuries::FindRandomInjuryBlessure` |
| N20 | 0x33bbb0 | `GM2_CGameProcess_Injuries::FindRandomHealthProblem` |
| N20 | 0x33ee30 | `GM2_CGameProcess_Injuries::ManageAggravation` |
| N20 | 0x3eb810 | `GM2_CGameProcess_SkillTree::SkillTree_CharismRatioBonus` |
| N20 | 0x452cf0 | `GM2_CGameProcess_Trainer::SendNews` |
| N20 | 0x453a10 | `GM2_CGameProcess_Trainer::GetStyleFromId` |
| N20 | 0x4d2190 | `CSeasonProgram::lstGetCyclistProgram` |
| N20 | 0x4d30c0 | `CSeasonProgram::GetNextRaceObjective` |
| N20 | 0x4e7fc0 | `SkillTree::SetSkillLevel` |
| N20 | 0x5d8e00 | `IRS2_CIndividualNormalInterface::TransferCurrentOrderToFollowerInTrain` |
| N20 | 0x5fc0c0 | `IRS2_CNormalCyclist::FindFollowerInTrain` |
| N20 | 0x641d30 | `IRS2_CNormalRace::ManageSprintTrain` |
| N20 | 0x6be5d0 | `cAchievements::ComputeStageAchievements` |
| N20 | 0xac790 | `ExportFormAndCarac::WriteLogCyclistRace` |
| N21 | 0x16ec80 | `Game_Cycling::GetCurrentStageIdOnClient` |
| N21 | 0x1ae710 | `GameTools::iGetNextStageOfRace` |
| N21 | 0x1f1fc0 | `CFitnessProfile_Career::InjuryBashOnPeak` |
| N21 | 0x1f2a70 | `CFitnessProfile_Career::PeakUpdate` |
| N21 | 0x336080 | `GM2_CGameProcess_Injuries::CreateNewsFromStrID` |
| N21 | 0x336520 | `GM2_CGameProcess_Injuries::CreateNews` |
| N21 | 0x3393d0 | `GM2_CGameProcess_Injuries::GetPhysicianTalent` |
| N21 | 0x7d7e60 | `DBS_CColumn::GetListFloatValue` |
| N21 | 0xfe9a0 | `RegSignal_CyclistWithdrawal::Fire` |
| N22 | 0x1de3f0 | `cCaracProfile::SaveInCyclistHistoryTable` |
| N22 | 0x1de760 | `cCaracProfile::ComputeRiderTypes` |
| N22 | 0x1df2a0 | `cCaracProfile::ComputeRaceCaracsProfile` |
| N22 | 0x1e41a0 | `cFitnessCaracsSet::GetCarac` |
| N22 | 0x1e4940 | `cRiderCaracSpe::ComputeCaracTourAndClassic` |
| N22 | 0x1e7af0 | `CFitnessProfile::Reset` |
| N22 | 0x1e8e80 | `CFitnessProfile::DecodeFitness` |
| N22 | 0x1e8fd0 | `CFitnessProfile::EncodeFitness` |
| N22 | 0x1e90d0 | `CFitnessProfile::EncodeFitnessTarget` |
| N22 | 0x1ef340 | `CFitnessProfile_Career::Init` |
| N22 | 0x1f0240 | `CFitnessProfile_Career::UpdateProgramWeek` |
| N22 | 0x1f4830 | `CFitnessProfile_ProCyclist::WeekTurn` |
| N22 | 0x1f8d40 | `GM2_CGameProcess_Fitness::EndStage` |
| N22 | 0x1f98c0 | `GM2_CGameProcess_Fitness::NotifyLoadGame` |
| N22 | 0x1fa760 | `GM2_CGameProcess_Fitness::GetCyclistPrepa` |
| N22 | 0x1fa7f0 | `GM2_CGameProcess_Fitness::GetCyclistAllPeakCoeffs` |
| N22 | 0x1facb0 | `GM2_CGameProcess_Fitness::NotifyRaceEnergySpent` |
| N22 | 0x1fb190 | `GM2_CGameProcess_Fitness::ComputeRaceCaracsProfile` |
| N22 | 0x1fb350 | `GM2_CGameProcess_Fitness::SaveInCyclistHistoryTable` |
| N22 | 0x1fb750 | `GM2_CGameProcess_Fitness::NotifyEndStage` |
| N22 | 0x1fbc10 | `GM2_CGameProcess_Fitness::CreateNewPro` |
| N22 | 0x1fbe00 | `GM2_CGameProcess_Fitness::CreateNewU23` |
| N22 | 0x1fc1a0 | `GM2_CGameProcess_Fitness::BuildMapRanks` |
| N22 | 0x1fc500 | `GM2_CGameProcess_Fitness::GetBestRank` |
| N22 | 0x226210 | `GM2_CCommonTools::SetRefreshCaracValue` |
| N22 | 0x2ec0f0 | `GameProcess_CyclistObjective::InitVecTeammate` |
| N22 | 0x2ef040 | `GameProcess_CyclistRaceStats::EndStage` |
| N22 | 0x348fa0 | `GameProcess_InvestmentCyclist::ComputeInvestmentCyclistIA` |
| N22 | 0x35fdd0 | `GM2_CGameProcess_ManagerSatisfaction::ComputeObjectives` |
| N22 | 0x41d690 | `GM2_CGameProcess_SponsorsObjective::SponsorsInit` |
| N22 | 0x420dc0 | `GM2_CGameProcess_SponsorsObjective::iGetObjectiveRacePts` |
| N22 | 0x426390 / 0x428d90 | `GM2_CGameProcess_SponsorsObjective::AddObjective` |
| N22 | 0x426a60 | `GM2_CGameProcess_SponsorsObjective::iGetObjectiveSuccessRank` |
| N22 | 0x427420 | `GM2_CGameProcess_SponsorsObjective::iGetConfidenceObjectiveRace` |
| N22 | 0x42b020 | `GM2_CGameProcess_SponsorsObjective::fGetObjectiveSeasonWin` |
| N22 | 0x42c630 | `GM2_CGameProcess_SponsorsObjective::iGetNumObjectiveRaceWinAndfail` |
| N22 | 0x42c900 | `GM2_CGameProcess_SponsorsObjective::fGetObjectiveScoreMultiplier` |
| N22 | 0x42d340 | `GM2_CGameProcess_SponsorsObjective::UpdateConfidenceObjectiveRace` |
| N22 | 0x4b0260 | `CCyclistNewGens::iGetLimit` |
| N22 | 0x4b0300 | `CCyclistNewGens::iGetCarac` |
| N22 | 0x4efea0 | `TrainingStage_Preparation::InitStage` |
| N22 | 0x4f0fe0 | `TrainingStage_Preparation::FinishStage` |
| N22 | 0x61e770 | `IRS2_CAbstractRace::InitRoadCyclists` |
| N22 | 0x623df0 | `IRS2_CAbstractRace::ComputeRecuperation` |
| N22 | 0x628cc0 | `IRS2_CAbstractRace::ComputeProCyclistManagerObjectives` |
| N22 | 0x674b30 | `CSimulatedRace::GenerateFakeGreenConso` |
| N22 | 0x68dc10 | `IRS3_CRoadCyclist::FillCyclistInfoFromDB` |
| N22 | 0x699310 | `IRS2_CAbstractRace::QuickSimulate` |
| N22 | 0x6bfa40 | `cAchievements::ObjectiveCatch` |
| N22 | 0x7b3690 | `DBS_CDatabase::DeleteNow` |
| N22 | 0xc5e30 | `Net_CArgument::Set_f32Value` |
| N23 | 0x39e930 | `GameProcess_Ranking::YearTurn` |
| N23 | 0x3a7ac0 | `GameProcess_Ranking::GetContinentFromItem` |
| N23 | 0x7bd100 | `DBS_CAccessor::Copy` |
| N24 | 0x133a00 | `CTWeatherEngineManager::Create` |
| N24 | 0x1d1560 | `GM2_CGameProcess_Equipments::ComputeBonuses` |
| N24 | 0x1d33e0 | `GM2_CGameProcess_Equipments::ComputeLeadersForCiblage` |
| N24 | 0x1d4ad0 | `GM2_CGameProcess_Equipments::GetWorldRankingLeader` |
| N24 | 0x1e4350 | `cRaceCaracsSet::GetCarac` |
| N24 | 0x345110 | `GameProcess_InvestmentCyclist::iGetNbLeaderImportantCyclist` |
| N24 | 0x4e7720 | `Skill::IsAvailable` |
| N24 | 0x5b9b00 | `IRS3_CRoadCyclist::GetStageRemainingDurationEstimation_H` |
| N24 | 0x5b9b30 | `IRS2_CNormalCyclist::IsOnlyWithTeammates` |
| N24 | 0x5c9f20 | `IRS3_CRoadCyclist::GetEstimatedDelayOnLeaderOnNextStages` |
| N24 | 0x5ce690 | `IRS2_CAbstractCyclist::SetRiderRoleUpdatedFromTactic` |
| N24 | 0x5ceed0 | `IRS2_CAbstractCyclist::SetIsStrategicGroupLeader` |
| N24 | 0x5d5080 | `IRS2_CAbstractCyclist::IsHumanControlled` |
| N24 | 0x5da220 | `IRS2_CIndividualNormalInterface::ManageCyclistRole` |
| N24 | 0x5e53e0 | `IRS2_CNormalCyclist::IsLeader` |
| N24 | 0x5e5410 | `IRS2_CNormalCyclist::IsDangerousLeader` |
| N24 | 0x5e5800 | `IRS2_CNormalCyclist::IsDangerousForPeloton` |
| N24 | 0x5e5ea0 | `IRS2_CNormalCyclist::HasAGoodSprintTrain` |
| N24 | 0x5e6850 | `IRS2_CNormalCyclist::GetWaitForNextGroupEffortCoef` |
| N24 | 0x5e6d90 | `IRS2_CNormalCyclist::ComputeMaxPowerToSaveEnergy` |
| N24 | 0x5ea400 | `IRS2_CNormalCyclist::SetTacticExplanation` |
| N24 | 0x5ea860 | `IRS2_CNormalCyclist::SetLeaderType` |
| N24 | 0x5ea880 | `IRS2_CNormalCyclist::GetLeaderType` |
| N24 | 0x5ea8a0 | `IRS2_CNormalCyclist::IsStunnedByProCyclistStealthSkill` |
| N24 | 0x5eb090 | `IRS2_CNormalCyclist::IsStrategicGroupLeader` |
| N24 | 0x5ec250 | `IRS2_CNormalCyclist::GetAvailableAttackTacticIfCanAttack` |
| N24 | 0x5ec3a0 | `IRS2_CNormalCyclist::CanAttack3` |
| N24 | 0x5ec5b0 | `IRS2_CNormalCyclist::ComputeTimeToReachCyclistByAttacking` |
| N24 | 0x5ecc50 | `IRS2_CNormalCyclist::ChoosePowerForAttack` |
| N24 | 0x5ed6c0 | `IRS2_CNormalCyclist::ItsTooLateForMarlouAttack` |
| N24 | 0x5efba0 | `IRS2_CNormalCyclist::IsStrongFavoriteForStageVictory` |
| N24 | 0x5f0be0 | `IRS2_CNormalCyclist::CatchupFast` |
| N24 | 0x5f1470 | `IRS2_CNormalCyclist::GetDangerousOpponentForGCInBreakaway` |
| N24 | 0x5f1a20 | `IRS2_CNormalCyclist::CanStartBordureSoon` |
| N24 | 0x5f1d70 | `IRS2_CNormalCyclist::CanContinueBordure` |
| N24 | 0x5f8170 | `IRS2_CNormalCyclist::CanLetCyclistTeamWork` |
| N24 | 0x5f8260 | `IRS2_CNormalCyclist::GetLeaderOfBestTeamForGCWeCanLetWork` |
| N24 | 0x5fa040 | `IRS2_CNormalCyclist::IsTacticMountainSprint` |
| N24 | 0x5fc3d0 | `IRS2_CNormalCyclist::IsSurprisedByRider_CantFollowHimYet` |
| N24 | 0x5feb00 | `IRS2_CTimeTrialCyclist::ComputeRemainingSuggestedPowerAvg` |
| N24 | 0x60d950 | `IRS2_CNormalPeloton::NextKmsAreDangerous` |
| N24 | 0x60dff0 | `IRS2_CNormalPeloton::KeepLeadersInFrontToAvoidBreaks` |
| N24 | 0x6106d0 | `IRS2_CNormalPeloton::FindRaton` |
| N24 | 0x614f80 | `IRS2_CPropertyManager::GetFloatProperty` |
| N24 | 0x618e70 | `CRaceInstructions::ConvertNewOrdersToOldOrdersAndTactics` |
| N24 | 0x61e3d0 | `IRS2_CAbstractRace::GetCyclistIndexFromId` |
| N24 | 0x6209c0 | `IRS2_CAbstractRace::ComputeRemainingZoneLength` |
| N24 | 0x627170 | `IRS2_CAbstractRace::GetFavoriteRatingType` |
| N24 | 0x63bcd0 | `IRS2_CNormalRace::AIStages_SetLeaderFinderInfos` |
| N24 | 0x63bd20 | `IRS2_CNormalRace::AIStages_IsLeaderTypeOkForCyclist` |
| N24 | 0x646fa0 | `IRS2_CNormalRace::AIStages_BuildTacticRules` |
| N24 | 0x649c20 | `IRS2_CNormalRace::CyclistHasRule` |
| N24 | 0x64b1e0 | `IRS2_CNormalRace::FindTeamTacticEvent` |
| N24 | 0x64b470 | `IRS2_CNormalRace::AIRaces_BuildTacticRules` |
| N24 | 0x651080 | `IRS2_CNormalRace::LittleFlatRemainingForLeaderToEscape` |
| N24 | 0x651120 | `IRS2_CNormalRace::LastKmsAreNotMountain` |
| N24 | 0x657ec0 | `IRS2_CNormalRace::RemoveLeaderType` |
| N24 | 0x65bda0 | `IRS2_CNormalRace::ReplaceAEDLwithoutLeaderByAMAR` |
| N24 | 0x65bee0 | `IRS2_CNormalRace::ReplaceTeammateProCyclistLeaderType` |
| N24 | 0x662090 | `IRS2_CTeamTimeTrialRace::OneLoopRace` |
| N24 | 0x6629a0 | `IRS2_CTeamTimeTrialRace::FindTacticRoles` |
| N24 | 0x66f430 | `CSimulatedRace::Simulate` |
| N24 | 0x67c350 | `CSimulatedPlayerTeam::ComputeBreakAwayTakeLeaderShirtProba` |
| N24 | 0x67c910 | `CSimulatedPlayerTeam::ConvertNewOrdersToOldOrdersAndTactics` |
| N24 | 0x68b3b0 | `IRS3_CRoadCyclist::ComputePowerToSpendBlueEnergy` |
| N24 | 0x68e460 | `IRS3_CRoadCyclist::ComputeSpeedFromPowerLevel` |
| N24 | 0x68ffc0 | `IRS3_CRoadCyclist::GetMaxPowerAvailable` |
| N24 | 0x696040 | `IRS3_CRoadCyclist::fn_fGetMilanSanRemoLeaderRating` |
| N24 | 0x696240 | `IRS3_CRoadCyclist::fn_fGetCobbleFlatStageLeaderRating` |
| N24 | 0x6962d0 | `IRS3_CRoadCyclist::fn_fGetDirtRoadsFlatStageLeaderRating` |
| N24 | 0x696460 | `IRS3_CRoadCyclist::GetEstimatedFutureDelay` |
| N24 | 0x697550 | `IRS2_CStrategicGroup::s_fn_vInitLeaderTypes` |
| N24 | 0x6980f0 | `IRS2_CStrategicGroup::SetLeader` |
| N24 | 0x6a0ed0 | `CSimulationDefaultStatusAndOrders::GiveOrderToRider` |
| N24 | 0x6dbbf0 | `IXmlFunction::Load` |
| N24 | 0x6de460 | `CXmlFunction_InRaceTactic::Load` |
| N24 | 0x6de490 | `CXmlFunction_InRaceTactic::_Compute` |
| N24 | 0x7eae10 | `cSoundMapping::FindSound` |
| N24 | 0xbe0b0 | `CCyclistRoadPhysio::OneLoopEnergyValues` |
| N24 | 0xbe670 | `CCyclistRoadPhysio::ComputePowerDuration` |
| N24 | 0xfeeb0 | `IRS2_CSplineActor::GetDistanceToEndOfRaceInMeters` |
| N25 | 0x1d2f30 | `GM2_CGameProcess_Equipments::FindRaceWinner` |
| N25 | 0x1d3130 | `GM2_CGameProcess_Equipments::ComputeAttraitForCiblage` |
| N25 | 0x2fe9f0 | `GM2_CGameProcess_Equipments::EquipmentsDayTurn` |
| N25 | 0x2fed10 | `GM2_CGameProcess_Equipments::ComputeBestEquipments` |
| N25 | 0x30ec10 | `GM2_CGameProcess_Equipments::LaunchAIResearchs` |
| N25 | 0x30f130 | `GM2_CGameProcess_Equipments::FindNextResearch` |
| N25 | 0x30f380 | `GM2_CGameProcess_Equipments::FillSubsetModels` |
| N25 | 0x30f640 | `GM2_CGameProcess_Equipments::FindNewModel` |
| N25 | 0x310260 | `GM2_CGameProcess_Equipments::LaunchEquipmentResearchStatus` |
| N25 | 0x311880 | `GM2_CGameProcess_Equipments::UpdateResearchs` |
| N25 | 0x311e10 | `GM2_CGameProcess_Equipments::EquipmentsPreraceInit` |
| N25 | 0x3131e0 | `GM2_CGameProcess_Equipments::ComputeScoringFunctor` |
| N25 | 0x317b20 | `GM2_CGameProcess_Equipments::NotifyAIRaceParticipation` |
| N25 | 0x5ce750 | `IRS2_CAbstractCyclist::SetSensationEnergyGel` |
| N25 | 0x5ce7d0 | `IRS2_CAbstractCyclist::SetPhysioEnergy` |
| N25 | 0x5ce810 | `IRS2_CAbstractCyclist::SetPhysioAnaerobyEnergyRatio` |
| N25 | 0x5ce8d0 | `IRS2_CAbstractCyclist::SetPhysioRedEnergyRatio` |
| N25 | 0x5ce910 | `IRS2_CAbstractCyclist::SetPhysioCurrentPCrEnergy` |
| N25 | 0x5ce9d0 | `IRS2_CAbstractCyclist::SetEnergyDrink` |
| N25 | 0x5e43c0 | `IRS2_CNormalCyclist::IsInOrIsGoingToThePaceLine` |
| N25 | 0x5e4460 | `IRS2_CNormalCyclist::IsInThePaceLine` |
| N25 | 0x5e59c0 | `IRS2_CNormalCyclist::IsRiderWithMostEnergy` |
| N25 | 0x5e6bf0 | `IRS2_CNormalCyclist::GetMaxPowerToSaveEnergy` |
| N25 | 0x5ea5c0 | `IRS2_CNormalCyclist::StartWaterSupply` |
| N25 | 0x5eab60 | `IRS2_CNormalCyclist::GetSensationEnergyGel_Net` |
| N25 | 0x5eabc0 | `IRS2_CNormalCyclist::GetEnergyDrink` |
| N25 | 0x5ebd70 | `IRS2_CNormalCyclist::IsInSupplyZone` |
| N25 | 0x5ed770 | `IRS2_CNormalCyclist::MarlouHasEnoughEnergyToAttack` |
| N25 | 0x608f70 | `IRS2_CPeloton::GetLastCyclistSortedIndex` |
| N25 | 0x61e060 | `IRS2_CAbstractRace::IsCircuit` |
| N25 | 0x629490 | `IRS2_CAbstractRace::GetNextOrCurrentClimb` |
| N25 | 0x62c500 | `IRS2_CAbstractRace::SetEnergyForAll` |
| N25 | 0x62c5f0 | `IRS2_CAbstractRace::SetCyclistEnergy` |
| N25 | 0x66a5e0 | `CSimulatedFeedback::Create` |
| N25 | 0x66a7d0 | `CSimulatedFeedback::AddCyclistBreakAwayFeedback` |
| N25 | 0x66ad50 | `CSimulatedFeedback::CreateCyclistFeedback` |
| N25 | 0x68afd0 | `IRS3_CRoadCyclist::GetEnergyRatioWithFreshness` |
| N25 | 0x68b0d0 | `IRS3_CRoadCyclist::GetEnduranceBlueLossCoeff` |
| N25 | 0x68b150 | `IRS3_CRoadCyclist::GetResistanceRedLossCoeff` |
| N25 | 0x68b1c0 | `IRS3_CRoadCyclist::GetEnduranceBlueRecCoeff` |
| N25 | 0x68b240 | `IRS3_CRoadCyclist::GetResistanceRedRecCoeff` |
| N25 | 0x6a6990 | `TTAStar::AStar::EvaluateTimeRemaining` |
| N25 | 0xbdbe0 | `IRS2_CAbstractRace::s_fn_fGetClampedRandom` |
| N25 | 0xbdc70 | `CCyclistRoadPhysio::RaceOneLoopPhysio` |
| N25 | 0xbdf20 | `CCyclistRoadPhysio::InitEnergy` |
| N25 | 0xbe350 | `CCyclistRoadPhysio::UpdateEnergies` |
| N25 | 0xbe840 | `CCyclistRoadPhysio::GetFormatedGreenEnergy` |
| N25 | 0xbe8d0 | `CCyclistRoadPhysio::GetFormatedBlueEnergy` |
| N25 | 0xbe960 | `CCyclistRoadPhysio::GetFormatedRedEnergy` |
| N26 | 0x1a58c0 | `CStageDataListClassic::GetStageName` |
| N26 | 0x21c340 | `GM2_CAbstractGameManager::SetTeamRaceParticipation` |
| N26 | 0x21de60 | `GM2_CAbstractGameManager::SubscribeTeams` |
| N26 | 0x227470 | `GM2_CCommonTools::SetUserConfig` |
| N26 | 0x378470 | `GameProcess_NationalTeamsRaces::CChampionshipCountry::HaveCooldown` |
| N26 | 0x3784b0 | `GameProcess_NationalTeamsRaces::CChampionshipCountry::HaveCandidateForRace` |
| N26 | 0x378960 | `GameProcess_NationalTeamsRaces::PreInit` |
| N26 | 0x378bb0 | `GameProcess_NationalTeamsRaces::YearTurn` |
| N26 | 0x37e300 | `GameProcess_NationalTeamsRaces::ChangeNationalInvitationState` |
| N26 | 0x37f2c0 | `GameProcess_NationalTeamsRaces::iGetColumnChampionshipHistory` |
| N26 | 0x37f340 | `GameProcess_NationalTeamsRaces::vecGetChampionshipNationalTeamsRaces` |
| N26 | 0x37fd00 | `GameProcess_NationalTeamsRaces::iGetMaxCyclistPreSelection` |
| N26 | 0x37fd30 | `GameProcess_NationalTeamsRaces::iGetMaxCyclistFinalSelection` |
| N26 | 0x37ff30 | `GameProcess_NationalTeamsRaces::iCyclistResponseInvitationPreSelect` |
| N26 | 0x37ff90 | `GameProcess_NationalTeamsRaces::ChooseChampionshipVariant` |
| N26 | 0x381e90 | `GameProcess_NationalTeamsRaces::CleanTableChampionshipHistory` |
| N26 | 0x382290 | `GameProcess_NationalTeamsRaces::iFindLastYearVariantSelected` |
| N26 | 0x382600 | `GameProcess_NationalTeamsRaces::LoadChampionshipVariante` |
| N26 | 0x383910 | `GameProcess_NationalTeamsRaces::SendChampionshipSelectionNews` |
| N26 | 0x3852f0 | `GameProcess_NationalTeamsRaces::CleanRostersColliding` |
| N26 | 0x386a30 | `GameProcess_NationalTeamsRaces::GetCollindingRaces` |
| N26 | 0x387c90 | `GameProcess_NationalTeamsRaces::CChampionshipCountry::AddVariante` |
| N26 | 0x387e30 | `GameProcess_NationalTeamsRaces::CChampionshipCountry::SetCandidateVariant` |
| N26 | 0x3882e0 | `GameProcess_NationalTeamsRaces::CChampionshipCountry::UpdateChampionshipHistory` |
| N26 | 0x388780 | `GameProcess_NationalTeamsRaces::CChampionshipCountry::pGetMostRecentVariant` |
| N26 | 0x388950 | `GameProcess_NationalTeamsRaces::CChampionshipCountry::pGetBestCandidate` |
| N26 | 0x388b00 | `GameProcess_NationalTeamsRaces::CChampionshipCountry::LogAll` |
| N26 | 0x3e90e0 | `GM2_CGameProcess_SimulatorEngine::PrepareRace` |
| N26 | 0x434660 | `GM2_CGameProcess_StarOfTheYear::DayTurn` |
| N26 | 0x673890 | `CSimulatedRace::CheckDYNRaceStatus` |
| N26 | 0xc67b0 | `CTStageData::ToString` |
| N27 | 0x25beb0 | `GM2_CGameProcess_Calendar::RemoveAllParticipations` |
| N27 | 0x2e7620 | `RegSignal_ProceedFinancialOperation::Fire` |
| N27 | 0x2e7ce0 / 0x2e800b | `GM2_CGameProcess_CyclistInvitation::EndStageTurn` |
| N27 | 0x2e8de0 | `GM2_CGameProcess_CyclistInvitation::DayTurn` |
| N27 | 0x2eb490 | `GM2_CGameProcess_CyclistInvitation::iValidateInvitationNegociation` |
| N27 | 0x6f3220 | `Timer_CTime::UpdateSystemTime` |
| N27 | 0x710240 | `Net_CTCPServer::OnAliasRegistrationResult` |
| N27 | 0x723240 | `Net_CServer::OnAliasRegistrationSucceeded` |
| N27 | 0x723e80 | `CyaNet::MessageAliasRegistrationResult::GetStaticClassInfo` |
| N27 | 0x7bdb40 | `DBS_CQuery::ResetCondition` |
| N27 | 0x81d230 | `CyaNet::Message::ToString` |
| N27 | 0x82cb40 | `CyaNet::MessageAliasRegistrationResult::ToString` |
| N27 | 0x946f0 | `CyaNet::Message::GetStaticClassInfo` |
| N27 | 0xc6a00 / 0x21de60 | `RegSignal_SetInvitationState::Fire` |
| N27 | 0xc6a60 | `RegSignal_AddInvitationState::Fire` |
| N28 | 0x1b64f0 | `GM2_CBonusSprint::FillRaceBonusStructure` |
| N28 | 0x20d870 | `GM2_CAbstractGameManager::GetCurrentStageId` |
| N28 | 0x210d40 | `GM2_CAbstractGameManager::IsLastStageOfSeason` |
| N28 | 0x2112a0 | `GM2_CAbstractGameManager::EndStage` |
| N28 | 0x22a340 | `GM2_CGameManager_Multi::EndStage` |
| N28 | 0x290d50 | `GM2_CGameProcess_Classification::SendEndStageClassificationStat` |
| N28 | 0x355970 | `GM2_CGameProcess_Knowledge::EndStage` |
| N28 | 0x38df50 | `GM2_CGameProcess_Popularity::EndStageEscapeCounter` |
| N28 | 0x3e9b70 | `GM2_CGameProcess_SimulatorEngine::EndStage` |
| N28 | 0x3ead80 | `GM2_CGameProcess_SkillTree::EndStage` |
| N28 | 0x4e7c10 | `SkillTree::GetSkillUse` |
| N28 | 0x6bb780 | `cAchievements::ProcessStageResults` |
| N28 | 0x6c6450 | `CStrategyManager::GetStrategyManager` |
| N29 | 0x198a20 | `CRessourceManager::szGetClassificationsPath` |
| N29 | 0x1b66f0 | `GM2_CBonusSprint::LoadRaceBonusStructureFromXml` |
| N29 | 0x1b7860 | `GM2_CBonusSprint::GetBonusValue` |
| N29 | 0x27af30 | `GM2_CGameProcess_Classification::InitStage` |
| N29 | 0x27b6a0 | `GM2_CGameProcess_Classification::CreateClassificationRowsForStage` |
| N29 | 0x280680 | `GM2_CGameProcess_Classification::CreateClassificationRowsForRace` |
| N29 | 0x280970 | `GM2_CGameProcess_Classification::GetCyclistClassified` |
| N29 | 0x28aa00 | `GM2_CGameProcess_Classification::CreatePipoNationalChampions` |
| N29 | 0x28aa80 | `GM2_CGameProcess_Classification::CreatePipoNationalChampion` |
| N29 | 0x28c010 | `GM2_CGameProcess_Classification::iGetRankngVisibility` |
| N29 | 0x28ed10 | `GM2_CGameProcess_Classification::AddRiderEntry` |
| N29 | 0x28f4e0 | `GM2_CGameProcess_Classification::AddTeamEntry` |
| N29 | 0x28fbd0 | `GM2_CGameProcess_Classification::UpdateCyclingPopularity` |
| N29 | 0x2b96d0 | `GM2_CGameProcess_Classification::ExportLastResults` |
| N29 | 0x2ba170 | `GM2_CGameProcess_Classification::ExportToFile` |
| N29 | 0x2def00 | `GameProcess_Contract::GetTeamPointsCategoryRankThresholds` |
| N29 | 0x366530 | `GM2_CGameProcess_ManagerSatisfaction::GetBestTeammateClassificationRank` |
| N29 | 0x4bc6a0 | `CyclistRating::GetFlatStageSprinterRating` |
| N29 | 0x503f30 | `UCI_rules::GetRaceCategory` |
| N29 | 0x54fc50 | `CurrentTournament::GetUserIndexData` |
| N29 | 0x5c0220 | `IRS2_CAbstractCyclist::GetClassificationValue` |
| N29 | 0x5cdef0 | `IRS2_CClassificationInfos::GetValue` |
| N29 | 0x5ce000 | `RegSignal_UpdateClassifications::Fire` |
| N29 | 0x5d5290 | `IRS2_CAbstractCyclist::IsNextPointsSprintLastSprint` |
| N29 | 0x5efa20 | `IRS2_CNormalCyclist::IsNearPointsSprint` |
| N29 | 0x609450 | `IRS2_CPeloton::HasNextSprintStillPointsToGet` |
| N29 | 0x613270 | `IRS3_CRoadPhysicEngine::OneLoop1_Cyclist` |
| N29 | 0x61c5b0 | `IRS2_CAbstractRace::InitClassifications` |
| N29 | 0x620e00 | `IRS2_CAbstractRace::GetNumPointsOnStage` |
| N29 | 0x620f30 | `IRS2_CAbstractRace::AIRaces_FillNextStagesInfos` |
| N29 | 0x622ae0 | `IRS2_CAbstractRace::GetRoadSprintType` |
| N29 | 0x635820 | `IRS2_CNormalRace::OneLoopRace` |
| N29 | 0x66b6a0 | `CSimulatedGroup::AddCyclist` |
| N29 | 0x66b7a0 | `CSimulatedGroup::SetCyclistScores` |
| N29 | 0x677810 | `CSimulatedRace::ResolveCheckPoints` |
| N29 | 0x681880 | `IRS2_CSprint::iRecordCyclist` |
| N29 | 0x681dd0 | `IRS2_CSprintManager::ComputeRemainingMaxBonus` |
| N29 | 0x695320 | `IRS3_CRoadCyclist::fn_fGetRacePointsClassificationRating` |
| N29 | 0x76a180 | `Msh_CInstance::Load` |
| N29 | 0x76f980 | `Msh_CLattice::GetPoints` |
| N29 | 0x797ea0 | `FS::CFileTools::Exists` |
| N29 | 0x798f80 | `C_File::Open` |
| N29 | 0x799540 | `C_File::Close` |
| N29 | 0x799910 | `C_File::Write` |
| N29 | 0x7be230 | `DBS_CQuery::AddOperatorCondition` |
| N29 | 0x956850 | `CTRoute::GetPointSqrDistanceInfToMaxDistance` |
| N29 | 0x956ba0 | `CTRoute::GetClosestRoutePositionFrom2DPosition` |
| N29 | 0xa014e0 | `CTSprintManager::UpdateDebugLayerCulling` |
| N29 | 0xa1bb40 | `CTWallHouseSpline::SubdividePrepare` |
| N29 | 0xaa5d10 | `City::CTCity::SubdividePrepare` |
| N29 | 0xaff930 | `CTCubicBezierCurveLooseGrid::GetPointSqrDistanceInfToMaxDistance` |
| N29 | 0xaffce0 | `CTCubicBezierCurveLooseGrid::GetPointSqrDistanceIsInfToMaxDistance` |
| N29 | 0xb00ab0 | `CTCubicBezierCurve::GetTerraformSqrDistanceToPoint` |
| N29 | 0xb09fe0 | `CTCubicBezierSpline::GetPointSqrDistanceInfToMaxDistance` |
| N29 | 0xb0a220 | `CTCubicBezierSpline::IsInsideExclusionZone` |
| N29 | 0xb13cb0 | `CTGraphExtraction::RemoveBridgePoints` |
| N29 | 0xb237b0 | `CTLandscapePatch::BuildPatchGeometry` |
| N29 | 0xb259f0 | `CTLandscapePatch::SortPoints` |
| N30 | 0x161850 | `Game_Cycling::s_GetKnowledge` |
| N30 | 0x274a10 | `GM2_CGameProcess_Calendar::vecGetImportantTeamCountry` |
| N30 | 0x353e00 | `GM2_CGameProcess_Knowledge::Init` |
| N30 | 0x358040 | `GM2_CGameProcess_Knowledge::GetKnwl` |
| N30 | 0x358210 | `GM2_CGameProcess_Knowledge::AddKnwl` |
| N30 | 0x358370 | `GM2_CGameProcess_Knowledge::GetKnowledgeTierThreshold` |
| N30 | 0x3583b0 | `GM2_CGameProcess_Knowledge::GetKnowledgeTier` |
| N30 | 0x358630 | `GM2_CGameProcess_Knowledge::GetStageTopForBonus` |
| N30 | 0x358930 | `GM2_CGameProcess_Knowledge::CheckJerseyBonus` |
| N30 | 0x358b80 | `GM2_CGameProcess_Knowledge::m_fnConsoleAction` |
| N30 | 0x3d1ed0 | `GM2_CGameProcess_Scout::NotifyLoadGame` |
| N30 | 0x3d6dc0 | `GM2_CGameProcess_Scout::Scouting` |
| N30 | 0x3da510 | `GM2_CGameProcess_Scout::GetTeamScout` |
| N30 | 0x3da6e0 | `GM2_CGameProcess_Scout::mapGetGlobalKnwlTerritory` |
| N30 | 0x3dbfb0 | `GM2_CGameProcess_Scout::iGetGlobalKnwlTerritory` |
| N30 | 0x3dcba0 | `GM2_CGameProcess_Scout::HireScout` |
| N30 | 0x3dcc70 | `GM2_CGameProcess_Scout::FireScout` |
| N30 | 0x3dd160 | `GM2_CGameProcess_Scout::iScoutCyclistKnowledgeLevel` |
| N30 | 0x3dd180 | `GM2_CGameProcess_Scout::iUpScoutCyclistKnowledgeLevel` |
| N30 | 0x3dd490 | `GM2_CGameProcess_Scout::bIsScoutedCyclistMaxKnowledge` |
| N30 | 0x3dd6e0 | `GM2_CGameProcess_Scout::m_fnConsoleAction` |
| N30 | 0x3df470 | `CScout::iGetKnwlLevelValue` |
| N30 | 0x3df4e0 | `CScout::SetTerritoryKnwl` |
| N30 | 0x3dff60 | `CScout::LoadCyclist` |
| N30 | 0x3e06a0 | `CScout::WeekTurn` |
| N30 | 0x3e1160 | `CScout::AssignTerritory` |
| N30 | 0x3e1700 | `CScout::AutoAssignTerritory` |
| N30 | 0x3e1fd0 | `CScout::AssignCyclist` |
| N30 | 0x3e26a0 | `CScout::log` |
| N30 | 0x4e7140 | `Skill::Use` |
| N30 | 0x638ad0 | `IRS2_CNormalRace::InitProCyclists` |
| N31 | 0x1961c0 | `CRessourceManager::szGetTeamMiniShirtPath` |
| N31 | 0x1975f0 | `CRessourceManager::szGetSponsorRaceMiniShirtPath` |
| N31 | 0x1cb330 | `cEquipmentBrand::InsertTeam` |
| N31 | 0x3ee4e0 | `CTeamSponsor::iGetSponsorTeamId` |
| N31 | 0x3fc1d0 | `InitSponsorColumn::SponsorConfidence` |
| N31 | 0x400590 | `CTeamSponsor::pGetTeamMainSponsorContract` |
| N31 | 0x400cd0 | `GM2_CGameProcess_Sponsors::SponsorsPreInit` |
| N31 | 0x40cef0 | `GM2_CGameProcess_Sponsors::NewContract_IA` |
| N31 | 0x412ed0 | `GM2_CGameProcess_Sponsors::iSponsorPercentOfInterest` |
| N31 | 0x4178c0 | `GM2_CGameProcess_Sponsors::fGetSponsorBudgetPercentEvolution` |
| N31 | 0x41af30 | `GM2_CGameProcess_Sponsors::iGetContractId` |
| N31 | 0x41fe00 | `GM2_CGameProcess_SponsorsObjective::DecodeConfidence` |
| N31 | 0x5a1710 | `IRC2_CTeam::GetCyclistSponsorTeamColor` |
| N31 | 0x9fc940 | `CTSprint::GetSponsorDistances` |
| N31 | 0xa04870 | `CTSprintXML::TypeConverter` |
| N31 | 0xa04c40 | `CTSprintXML::HasSponsor` |
| N31 | 0xa04e80 | `CTSprintXML::GetSponsor` |
| N31 | 0xa06820 | `CTSprintXML::CategoryConverter` |
| N32 | 0x1730c0 | `Game_Cycling::StopBot` |
| N32 | 0x259950 | `Process_Bot::DayTurn` |
| N32 | 0x259d50 | `Process_Bot::BackupSaveGame` |
| N32 | 0x2ee840 | `GameProcess_CyclistRaceStats::DayTurn` |
| N32 | 0x31c800 | `GM2_CGameProcess_Equipments::Equipment_DeliveryDay` |
| N32 | 0x344eb0 | `GameProcess_InvestmentCyclist::DayTurn` |
| N32 | 0x347170 | `GameProcess_InvestmentCyclist::UpdateCyclistBonus` |
| N32 | 0x3ea370 | `GM2_CGameProcess_SimulatorEngine::DayTurn` |
| N32 | 0x4670f0 | `TrainingStages::DayTurn` |
| N32 | 0x471210 | `GameProcess_Transfer::YearTurn` |
| N32 | 0x485670 | `GameProcess_Transfer::LogEventTransfer` |
| N32 | 0x4b2e50 | `GM2_CGameProcess_Staff::StaffYearTurn` |
| N32 | 0x4b8ee0 | `GM2_CGameProcess_Staff::DeleteExtraStaff` |
| N32 | 0x4bffd0 | `cSubsatisfaction_RaceQuantity::DayTurn` |
| N33 | 0x161790 | `Game_Cycling::s_GetSkillTree` |
| N33 | 0x3eb8b0 | `GM2_CGameProcess_SkillTree::SkillTree_ConnectionsRankLow` |
| N33 | 0x3ebca0 | `GM2_CGameProcess_SkillTree::m_fnConsoleAction` |
| N33 | 0x3ec6b0 | `GM2_CGameProcess_SkillTree::GetTeamIndice` |
| N33 | 0x3ed080 | `GM2_CGameProcess_SkillTree::InitSkills` |
| N33 | 0x3eded0 | `GM2_CGameProcess_SkillTree::GetSkill` |
| N33 | 0x3edf20 | `GM2_CGameProcess_SkillTree::IsSkillAvailable` |
| N33 | 0x3edf80 | `GM2_CGameProcess_SkillTree::IsSkillInUse` |
| N33 | 0x3edfe0 | `GM2_CGameProcess_SkillTree::UpdateSkills` |
| N33 | 0x3ee270 | `GM2_CGameProcess_SkillTree::UseSkill` |
| N33 | 0x3ee350 | `GM2_CGameProcess_SkillTree::GetGainOfNewObservationCompletion` |
| N33 | 0x4e6ca0 | `Skill::InitForRace` |
| N33 | 0x4e8180 | `SkillTree::GetAllSkill` |
| N33 | 0x4e8f00 | `SkillTree::GetSecondsLeftInitial` |
| N33 | 0x5ff330 | `IRS2_CFallManager::iCheckEvent` |
| N33 | 0x6144e0 | `IRS3_CRoadPhysicEngine::OneLoop2` |
| N33 | 0x615a00 | `IRS2_RaceConsoleItem::m_fnConsoleAction` |
| N33 | 0x644c50 | `IRS2_CNormalRace::FindSpecialRoles` |
| N33 | 0x68ae20 | `IRS3_CRoadCyclist::GetCharac_Downhill` |
| N33 | 0x68aef0 | `IRS3_CRoadCyclist::GetCharac_WithSuperLeadBonus` |
| N33 | 0x68bc10 / 0x693ee0 | `IRS3_CRoadCyclist::ComputeRefCarac` |
| N33 | 0x7b9290 | `DBS_CDatabase::DebugTXTPrint` |
| N34 | 0x368810 | `GameProcess_Moral::InitMapMoralTrigger` |
| N34 | 0x36d170 | `GameProcess_Moral::InitVecMoralCyclist` |
| N34 | 0x36dee0 | `GameProcess_Moral::WeekTurn` |
| N34 | 0x36f400 | `GameProcess_Moral::SendNews` |
| N34 | 0x3702f0 | `GameProcess_Moral::iGetCurrentCyclistMoral` |
| N34 | 0x370d60 | `GameProcess_Moral::DisableImpactMoralForATeam` |
| N34 | 0xab120 | `ExportFormAndCarac::WriteLogCyclistStage` |
| N34 | 0xb02f0 | `ExportTeamFormAndCarac::WriteLogParam` |
| N35 | 0x5cec10 | `IRS2_CAbstractCyclist::SetDayFeelingsDisplayed` |
| N35 | 0x5cec50 | `IRS2_CAbstractCyclist::SetDayFeelingsPrecision` |
| N35 | 0x68d640 | `IRS3_CRoadCyclist::UpdateCharacsDayFeelings` |
| N35 | 0x693bc0 | `IRS3_CRoadCyclist::Serialize` |
| N35 | 0xae89f0 | `CTPathSpline::GetAngleBetweenTooPositions` |
| N36 | 0x1cd3f0 | `cEquipmentBrand::DraftTurn` |
| N36 | 0x1ce150 | `cEquipmentBrand::ChooseResearchTeams` |
| N36 | 0x1d26c0 | `GM2_CGameProcess_Equipments::AddCyclistIfEligible` |
| N36 | 0x1d8cb0 | `cEquipmentNews::NotifyNewRDTeam` |
| N36 | 0x2fdbc0 | `GM2_CGameProcess_Equipments::NotifyLoadGame` |
| N36 | 0x2fed70 | `GM2_CGameProcess_Equipments::ComputeBestEquipment` |
| N36 | 0x2ffa20 | `GM2_CGameProcess_Equipments::LoadDraft` |
| N36 | 0x3001a0 | `GM2_CGameProcess_Equipments::DraftTurn` |
| N36 | 0x300a20 | `GM2_CGameProcess_Equipments::UpdateHumanTeamPropositions` |
| N36 | 0x3018b0 | `GM2_CGameProcess_Equipments::ResolveBrandProposition` |
| N36 | 0x30b0d0 | `GM2_CGameProcess_Equipments::InitBrands` |
| N36 | 0x30bfd0 | `GM2_CGameProcess_Equipments::FillBrandMap` |
| N36 | 0x30c500 | `GM2_CGameProcess_Equipments::FillRandomBrand` |
| N36 | 0x30c960 | `GM2_CGameProcess_Equipments::InitEquipements` |
| N36 | 0x30f560 | `GM2_CGameProcess_Equipments::GetMaxUpEquipment` |
| N36 | 0x310810 | `GM2_CGameProcess_Equipments::GetUnknownModel` |
| N36 | 0x310de0 | `GM2_CGameProcess_Equipments::GetNumDaysForResearch` |
| N36 | 0x310eb0 | `GM2_CGameProcess_Equipments::GetGainMax` |
| N36 | 0x310f30 | `GM2_CGameProcess_Equipments::ValidateEquipement` |
| N36 | 0x313240 | `GM2_CGameProcess_Equipments::ScoringCobble` |
| N36 | 0x314220 | `GM2_CGameProcess_Equipments::ScoringMountain` |
| N36 | 0x316880 | `GM2_CGameProcess_Equipments::NotifyHumanRaceParticipation` |
| N36 | 0x3182d0 | `GM2_CGameProcess_Equipments::FindPreviousTechno` |
| N36 | 0x3187e0 | `GM2_CGameProcess_Equipments::GetBestBrandValue` |
| N36 | 0x318cf0 | `GM2_CGameProcess_Equipments::TriggerDevEnd` |
| N36 | 0x31a6f0 | `GM2_CGameProcess_Equipments::TriggerTestEnd` |
| N36 | 0x31ad70 | `GM2_CGameProcess_Equipments::AiLaunchIteration` |
| N36 | 0x31bfd0 | `GM2_CGameProcess_Equipments::ResearchTeamNewEquipement` |
| N36 | 0x31f020 | `GM2_CGameProcess_Equipments::GetEquipmentRatioScore` |
| N36 | 0x39ab40 | `GM2_CRacePalmaresClassifier::GetWinnerOfRace` |
| N37 | 0x21d500 | `GM2_CAbstractGameManager::SelectTournamentTeams` |
| N37 | 0x25b160 | `GM2_CGameProcess_Calendar::FillImpossibleRace` |
| N37 | 0x25b830 | `GM2_CGameProcess_Calendar::NotifyLoadGame` |
| N37 | 0x25c8d0 | `GM2_CGameProcess_Calendar::GetTeamDoRaceId` |
| N37 | 0x25ccf0 | `GM2_CGameProcess_Calendar::CleanUselessDatabaseData` |
| N37 | 0x275db0 | `GM2_CGameProcess_Calendar::m_fnConsoleAction` |
| N37 | 0x4d22f0 | `CSeasonProgram::GetTeamProgram` |
| N38 | 0x4688c0 | `GM2_CGameProcess_TrainingStages::GetTrainingCampLengthMinMax` |
| N38 | 0x46af80 | `GM2_CGameProcess_TrainingStages::SendNewsStageConfirmation` |
| N38 | 0x46d130 | `GM2_CGameProcess_TrainingStages::HumanTeamHasScheduledRecoStage` |
| N38 | 0x46d6d0 | `GM2_CGameProcess_TrainingStages::RaceIsHumanObjective` |
| N38 | 0x46dbe0 | `GM2_CGameProcess_TrainingStages::FillMassifData` |
| N38 | 0x4e91a0 | `TrainingStages::GetStageDuree` |
| N38 | 0x4ea9e0 | `TrainingStages::FinishStageCommon` |
| N38 | 0x4ec4e0 | `TrainingStages::GetRawCharac` |
| N38 | 0x4eca50 | `TrainingStages::GetCyclistTrainingCaracBonus` |
| N38 | 0x4ee3e0 | `TrainingStage_Intensif::FinishStage` |
| N39 | 0x35ed60 | `GM2_CGameProcess_ManagerSatisfaction::WeekTurn` |
| N39 | 0x362fa0 | `GM2_CGameProcess_ManagerSatisfaction::SynchronizeObjectiveData` |
| N39 | 0x3642f0 | `GM2_CGameProcess_ManagerSatisfaction::SynchronizeBonusData` |
| N39 | 0x365810 | `GM2_CGameProcess_ManagerSatisfaction::NotifyLoadGame` |
| N39 | 0x366ea0 | `GM2_CGameProcess_ManagerSatisfaction::GetFirstNonTTStageNumber` |
| N39 | 0x3676a0 | `GM2_CGameProcess_ManagerSatisfaction::GetNormalStagesCount` |
| N41 | 0x1cc110 | `cEquipmentBrand::ComputeTeamList` |
| N41 | 0x3154f0 | `GM2_CGameProcess_Equipments::FindRaceEquipment` |
| N41 | 0x35b7e0 | `GM2_CGameProcess_LeaderRequests::NotifyLoadGame` |
| N42 | 0x20a3e0 | `GM2_CAbstractGameManager::GetCurrentDateYMD` |
| N42 | 0x38d1f0 | `GM2_CGameProcess_Popularity::PopularityInit` |
| N42 | 0x38db00 | `GM2_CGameProcess_Popularity::PopularityWeekTurn` |
| N42 | 0x38e050 | `GM2_CGameProcess_Popularity::ObjectifCatched` |
| N42 | 0x38e780 | `GM2_CGameProcess_Popularity::GetPopularity` |
| N42 | 0x38f060 | `GM2_CGameProcess_Popularity::GetCyclistPopularityLevel` |
| N42 | 0x38f160 | `GM2_CGameProcess_Popularity::GetPopularityLocalized` |
| N42 | 0x4adc80 | `CCountryStructureAndPopularity::GetRandomFirstLastName` |
| N42 | 0x4baff0 | `GM2_CGameProcess_Staff::FireStaff` |
| N42 | 0x4dea60 | `CyclistTools::fAbilityToStarValue` |
| N42 | 0x4df690 | `CyclistTools::pGetTeamCyclistSubset` |
| N42 | 0x61e010 | `IRS2_CAbstractRace::GetCyclistFromID` |
| N43 | 0x450fe0 | `GM2_CGameProcess_Trainer::Init` |
| N43 | 0x451530 | `GM2_CGameProcess_Trainer::UpdateRiderRelations` |
| N43 | 0x453b30 | `GM2_CGameProcess_Trainer::ChooseInitialTrainer` |
| N43 | 0x455e20 | `GM2_CGameProcess_Trainer::RemoveDeprecatedTrainingLinks` |
| N44 | 0x3e7f70 | `GM2_CGameProcess_SimulatorEngine::PrepareStage` |
| N45 | 0x1b8e00 | `CInvestmentCyclistType::pGetInvestmentType` |
| N45 | 0x1ba360 | `CInvestmentCyclist::ComputeEndDate` |
| N45 | 0x344f50 | `GameProcess_InvestmentCyclist::NotifyLoadGame` |
| N45 | 0x345c20 | `GameProcess_InvestmentCyclist::LoadInvestmentCyclist` |
| N45 | 0x346ed0 | `GameProcess_InvestmentCyclist::ResolveConflict` |
| N45 | 0x347910 | `GameProcess_InvestmentCyclist::vecGetCyclistCaracBonus` |

---

## 附录 C：产物与证据索引

| 路径 | 内容 |
|---|---|
| `docs/NATIVE_RESEARCH_DIGEST.md` | 本文件（入口） |
| `docs/native-research-2026-12-31.md` | 四层流水线（M/A/整合/D）总览与六条可串通链 |
| `docs/native-M-series-deep-read-2026-12-31.md` | M 逐路盘点（题型/结论/EXT 映射） |
| `docs/native-N-series-deep-read-2026-12-31.md` | N 逐路盘点（符号/RVA/链） |
| `docs/native-static-review-2026-12-31.md` | 本次静态复核（EXT-295 顺序审计、新 24 EXT 扫描、桥接对账） |
| `docs/native-bridge-reconciliation-2026-12-31.md` | 桥接表三方对账说明 + 查询方法 |
| `tools/native_digest/` | 扫描/摘要脚本 + `summary*.json`、`n_symbols_rva.json`、`lanesym_n.json`、`vm_ext_scan.py`（+`build/vm_ext_scan.json`）、`reconcile_bridge.py`、`bridge_reconciled.json/.tsv`、`bridge_query.py` |
| `build/native_digest/` | 生成的摘录（`Mxx.txt`/`Nxx.txt`/`latest2*.txt`/`highlights*.txt`），可重生成 |
| `build/verify_runtime/` | 2026-12-30 实机证据（截图、输入脚本、存档备份、`poc2/`） |
| `nego-mod/` | nego-mod v1.0.0 源码与说明（钩子/构建/安装器） |
| `build/mod_vm_poc/`、`build/mod_pak_poc/` | Phase 150–157 的 VM PoC 与 pak 封装脚本/产物 |
| `build/nego-dist/`、`build/releases/` | nego-mod 的 pak 与 Release zip/sha256 |

---

## 11. 16:20 增量：收口批次（bridge）与配套成果

### 11.1 这四个小时发生了什么

- M 批 **2455 → 3102 篇（+647）**；结论标记：直接 6332 / 强推断 2602 / 未解决 3743 / 假设 209；去重 EXT **295 → 319（+24）**。仍在跑：running 8 / waiting 28（16:21 status）。
- 研究切到「**收口**」：`BRIDGE_MODE` 标记 + 45 路各出一份 `Phase_Mxx-bridge.md` + 总表 `BRIDGES.md` + `bridge-index.json`；收口原因：阶段快照 36 路、新证据已归档 7 路、连续两篇无新增候选 2 路。
- **A 层暂停**（`pcm32/A.PAUSE`，13:07）。M25/M42 走「离线替代」（`pcm32/offline-alternates/…/Phase_M25-local.md`、`M42-local.md`），M42 已 `RETIRE`（连续两篇无新增候选）。
- 三项配套落盘：**EXT 字典原件**、**EXT 静态调用表（压栈顺序）**、**存档结构快照**。

### 11.2 新增 24 个 EXT（12:24 → 16:20）

| EXT | 名称 | 参数 | 出现路 |
|---:|---|---:|---|
| 78 | `log` | 1 | M30 |
| 119 | `FileExist` | 1 | M30 |
| 170 | `Database_Load` | 2 | M45 |
| 215 | `DB_IsValidColumnId` | 2 | M04 |
| 220 | `Join_Destructor` | 1 | M13 |
| 222 | `Join_GetDatabase` | 1 | M41 |
| 224 | `Join_GetDesc` | 1 | M04 |
| 226 | `Join_GetDataType` | 1 | M18 |
| 277 | `Operator_fAddCondition` | 4 | M45 |
| 365 | `SetData` | 2 | M34 |
| 519 | `SetEnvironmentVariable` | 2 | M13 |
| 526 | `Localize` | 1 | M13 |
| 737 | `DebugAIForceFlatTire` | 1 | M07 |
| 911 | `GameManager_iGetU23TeamCost` | 1 | M11 |
| 958 | `GameManager_UseFileToCreateRaceRoster` | 1 | M33,M34 |
| 977 | `GameManager_GetNumSprints` | 1 | M09 |
| 1013 | `GameManager_GetSplineDescriptionType` | 3 | M05 |
| 1029 | `GameManager_GetCobblestoneDifficulty` | 2 | M05 |
| 1225 | `GameManager_MakeAIRoster` | 1 | M33,M34 |
| 1296 | `GameManager_GetProgressionValue` | 3 | M19 |
| 1450 | `IRC_SetSprintClassificationForTTT` | 3 | M37 |
| 1455 | `IRC_GetSprintDeltaTimeFromTTTeam` | 2 | M05 |
| 1495 | `IRC_GetCyclistIsInSupplyZone` | 1 | M05 |
| 1700 | `ComputeProgression` | 6 | M19 |

重点：`1700 ComputeProgression(6)` 与 `1296 GetProgressionValue(3)`（M19/M14/M22/M26 提到，升级/成长链）、`1225 MakeAIRoster(1)` + `958 UseFileToCreateRaceRoster(1)`（M33/M34）、`737 DebugAIForceFlatTire(1)`（M07 终于有 EXT 了，虽是调试）、`1495 IRC_GetCyclistIsInSupplyZone(1)`、`1450 IRC_SetSprintClassificationForTTT(3)`、`170 Database_Load(2)`、`519 SetEnvironmentVariable(2)`（nego-mod 已在用）。

### 11.3 桥接表实况 —— 1203 行，**全 是候选**

45 份桥接表：**1203 行 / 469 个 EXT**，每行都有「原生函数 + RVA」，但可信度只有三种：

| 可信度 | 行数 |
|---|---:|
| 词根候选，未证绑定 | 622 |
| 仅同篇，未建立映射 | 344 |
| 同名候选，未证绑定 | 237 |
| **已证绑定** | **0** |

- `寄存器顺序`：**全部「未知」**（1203/1203）。
- `列验证`：488 行有内容（对 `save_schema.md` 做存在性/取值对照），其余「无可定位列」；已见样本多为"列存在且有值"级别，**不构成绑定证明**。
- `BRIDGES.md` 自己写明：同名、同篇、词根命中均不能证明 VM 到原生的绑定。
- **用法**：把它当候选池（按主题挑名字相近的 EXT），不要当授权清单。

### 11.4 EXT 静态调用表（`pcm32/vm_ext/`）

- `EXT-295.md`：**201 项「静态调用，顺序推断」**（给出 pushframe/global/常量的压栈先后 + 类型 + 典型上下文 + 调用点 ip），**94 项「调用已见，参数未解全」**。
- 每项另带 `Vxxxx/Phase_Vxxxx.md` + `facts.md` 明细（295 个 V 目录）。
- 这是目前最接近「参数顺序」的产物：可用来核对 nego-mod 现有 `Join_iGet`/`Join_iSet`/`GM2_News::Send`/`SetParam` 等调用的压栈顺序是否符合原版调用点。

### 11.5 存档结构（`<NATIVE>/save_facts/`）

- `save_schema.md`：**124 张表 / 1010 列**（类型、非空、数值范围、3 个样例值，文本列遮盖）；`save_columns.md` 列字典；`save_candidates.md`（168 KB）报告里"偏移/值 ↔ 真实列"的数值对照候选；`safe/` 为脱敏副本。
- 用法：写表前查列名/取值；bridge 表的「列验证」列就是拿它对出来的。

### 11.6 离线替代（M25 / M42）

- M25-local：青年初始潜力分档拿到具体数——`InitRandomPotentials 0x2f37ea`，读对象 `+0xa8` 浮点，余数分桶增量为 0:+1.5、1–3:+1、4–9:+0.5、10–15:−0.5、16–20:−1、21:−1.5、22–99:0；截断上下界 0.5 / 6；写入 `cCaracProfile::SetPotential`。
- M42：`RETIRE`。

### 11.7 对 nego-mod 的影响

- 成长链 VM 入口成形：`1700 ComputeProgression(6)`、`1296 GetProgressionValue(3)`、`1148 GetWeeklyProgression(2)`、`1306/1307`；配合 §4.3 的 `ComputeProgressionLevel@0x45d230`、`NewLevelTest@0x45ca60`。**顺序未知**，先看 `vm_ext` 里这几项的压栈样本。
- 无新实质突破：`iRole` 消费端、兴趣表写者、签约后同步——桥接表里对应行仍是候选。
- 建议下一步：① 从 `vm_ext/EXT-295.md` 取 `239/233/209/205/246` 等高频 EXT 的压栈顺序，与 nego-mod 已用调用逐一对照；② 从桥接候选池里按 M28/M41/M45/M15 先挑 3–5 行做静态复核，再实机验证；③ 成长链利用新 EXT 做「无副作用只读探测」（先只调 `1296` 读值）。

---

## 12. 12-31 静态复核（只补他们没复核的部分）

> 全文见 `docs/native-static-review-2026-12-31.md`；工具 `tools/native_digest/vm_ext_scan.py`，输出 `build/vm_ext_scan.json`。复核时点（约 16:40）桥接表 1209 行、M 3102 篇。

- **EXT-295 调用点计数**：我的独立解码重扫 **295/295 一致**（全码 78,819 个 ext 调用点 / 1258 个 EXT）。
- **「参数顺序(推)」是样本不是约定**：33 无参 + 161 与多数一致 + 6 与多数不同（仍是真实调用点）+ 95 凑不出完整前序；完整前序占比 `239 Join_iGet` 仅 2.4%（61/2557）、`246 Join_iSet` 0%（0/390）。改代码前查 `build/vm_ext_scan.json` 的 `top` 与样本数。
- **新增 24 个 EXT 首扫**（此前无 V 目录）：15 个有完整/部分前序（`958/737/1450/170/119/365/526/220/222/224/226/977/1013/1029/519`），9 个无（`1700/1296/1225/1495/215/78/277/911/1455`）。**`1700 ComputeProgression(6)` 只在 `ProCyclistCaracUp_OnRefresh/OnClickId`、`1296 GetProgressionValue(3)` 只在 `Popup_Progression_DrawProgression`、`1225 MakeAIRoster(1)` 在 `Dialbox_PlannerValidate_Validate` —— 全是 UI 侧，不是升级/阵容逻辑入口**。`519 SetEnvironmentVariable` 945 点仅 2 点可解且两处顺序相反。
- **桥接表对账**：EXT 编号/名称/参数数 vs 字典 **1209/1209 一致**；列验证 487 行非空 → 438 个列名命中 `save_schema`、3 个未命中（`gene_sz_name_first`/`gene_sz_name_last`/`iPatienceTries`）；**RVA 与 N 字典比 577 一致、1 冲突**：`M20 / 1253 DateYMD_IsLeapYear → CDateYMD::CheckDate @0x6f35c0` vs N 的 `0x6f36a0`（DLL 反汇编：0x6f35c0 是另一个日期辅助函数入口，同表 1241/1259 都写 0x6f36a0 → 该行应作废）。
- **字典调用例可当过滤器**：M41 `1130→TrainingStage_Preparation::RemoveProgramNews`（调用例 `Dialbox_BookStage_Click`）、M41 `525→CAssert::fnFormatString`（调用例 `DashBoardNewsRow_Set`）、M45 `169→SelectTable`（调用例 `FastListForm_BuildTitleJoin`）、M28 `1230→CheckTeammateRequestNews`（无调用例）等明显误配。

---

## 13. 桥接表三方对账（机器可读，直接调用）

> 说明文档：`docs/native-bridge-reconciliation-2026-12-31.md`。产物：`tools/native_digest/bridge_reconciled.json`（1210 行）、`bridge_reconciled.tsv`（grep 用）、`bridge_query.py`（查询/CLI）、`reconcile_bridge.py`（重算，脚本传 `<native>` 目录）。

**对账对象**：45 份 `Phase_M*-bridge.md`（1210 行） × `ref-vm-ext-safe.md`（1574 EXT） × `save_schema.md`（124 表 / 1010 列） × `n_symbols_rva.json`（1397 符号）。

**结果**：

| 项 | 数 |
|---|---:|
| EXT 编号/名称/参数个数 vs 字典 | **1210 / 1210 一致** |
| RVA vs N 符号字典 | match 578 / mismatch **1** / unknown 631 |
| 列验证 | 489 行有声称；431 个列名命中 save_schema；4 个未命中（`gene_sz_name_first`×2、`gene_sz_name_last`、`iPatienceTries`） |
| 可信度分布 | 词根 627 / 仅同篇 344 / 同名 239；**0 已证绑定**；寄存器顺序全为「未知」 |
| flag | 5 行（`rva_conflict` 1：M20/1253；`semantic_mismatch` 4：M41/1130、M41/525、M45/169、M28/1230）；clean 1205 |

**怎么用（直接 import / CLI）**：

```python
import sys; sys.path.insert(0, "tools/native_digest")
from bridge_query import query, load
query(ext=1230); query(native="DeleteTransferNews"); query(lane="M41")
query(flag="rva_conflict"); query(clean=True); load()["stats"]
```

```powershell
.venv\Scripts\python.exe -I -B -X utf8 tools\native_digest\bridge_query.py --ext 991
.venv\Scripts\python.exe -I -B -X utf8 tools\native_digest\bridge_query.py --native TeamEval --lane M15
.venv\Scripts\python.exe -I -B -X utf8 tools\native_digest\bridge_query.py --stats
```

**选取建议**：`clean` → 优先 `rva_check=match`（578 行）且 `columns_verified` 非空（171 行）→ `dict_calls` 与目标子系统相符 → 再看 `confidence`（同名 > 词根 > 仅同篇）。`rva_check=unknown` 不是错的（N 没收录该名）；`dict_calls=无` 不代表不用，只是字典没有示例。
**局限**：候选池，不是授权清单；与 `vm_ext/EXT-295.md` 分工——那张管压栈样本，这张管 EXT↔原生/存列对账。

---

## 15. P1 取证结果（2026-12-31 晚，全文 `docs/p1-evidence-2026-12-31.md`）

五个 P1 问题的静态取证结论（细节/证据行号见全文）：

| 问题 | 结论 | 关键锚点 |
|---|---|---|
| Q1 签约/解约后处理 | 原生有「验证→官方生效」链，v1.0 没走；VM 侧 EXT 909/908/1166 就在游戏自己的合同脚本里 | `LibValidateProcyclistContract 0xdd240 → OfficializeProcyclistTransfer 0x2d6050`；EXT 909 在 `ProCyclist_FicheContract_DialboxReturn`、908/1166 在 `Contract_SetOfferStatus`、1165 在 `Contract_GetOfferStatus` |
| Q2 iRole 消费端 | **士气子系统**：`GetAverageMoraleInBus 0x372030` 选 0x9FF+0x90C(iRole)+0x901，按角色 0..6 调 7 次 `…ForRole`；`CMoralTrigger::fRoleCoef 0x23d360` 0..6 分派、默认 1 | v1.0 写的 iRole 真实生效（影响队内士气/动机权重） |
| Q3 兴趣/报价表写者 | 计算侧清（`GetCyclistInterestBase 0x498250`/`Value 0x4985a0`、`UpdateInterestCyclsitPreContract 0x2e1ad0`）；**新查清 `DYN_contract_cyclist_offer`(0xAFF) 是原生谈判状态表**（status/wage/years/iRole/**iPatienceTries**），由 VM `Contract_*` 脚本 + EXT 908/1165/1166 读写；`DYN_procyclist_contract_offer`(0xDDFF) 写者仍未定位 | 另发现整段原生谈判面板脚本 `TabRiders_ContractPanel_*` / `Contract_*` / `NewProCyclist_FicheContract` |
| Q4 月薪按月结算 | **是**：`GetCyclistsSalariesMonthly 0x32b3e0/0x32ad80` 选 0x9FF+0x904(wage)+0x907(active)+0x90E，`0x32b588/0x32b5ca` 累加；`PayMonthlyOperatingCosts 0x327f70→PayCyclists→FinancialOperationWithDate(2918)` | v1.0 写 0x904 有效；但 active 列实际取值是 255/204/0/NULL（报告说条件=1），且 v1.0 签约没清旧 active 行 → 双计风险待验 |
| Q5 拒绝冷却"加" | 只找到列 `DYN_cyclist.iContract_refusal_cooldown` 与减方 `InterSeason→DecreaseRefusalCooldown 0x2d1550`；**没有加/写证据** | v1.1 冷却只能 mod 自算，不能同步原生 |

**本轮新扫的 EXT 压栈**：`990 GetCyclistWageDemand`(7 点/4 可解，主形态 `pushframe[0]`，调用在 `CustomTeam_RightPanel_OnAddRow`、`NewProCyclist_FicheContract` 等)、`801 GetCyclistContractWishes`(2/1，`frame[0]→frame[5]`)、`908 SignContract`(1)、`909 ValidateProcyclistContract`(1)、`1165 IsAvailableForTransfer`(1)、`1166 TransferValidation`(1)、`1161/1162`(4/6 全 0 参)、`1171 RenewalU23`(1)。

**存档核对**（`tools/cdb_to_sqlite.py` 只读副本）：`DYN_contract_cyclist` 2123 行，`gene_b_active_contract` 分布 `NULL 1851 / 255 225 / 0 43 / 204 4`；两档（ProCyclist_2 备份、NegoDemo）都没有同车手多活跃行（但都没有 v1.0 签约残留，不能据此判安全）。

**v1.2 建议**：A) 接 `DYN_contract_cyclist_offer`(0xAFF) 原生报价状态 + EXT 990 工资锚（推荐）；B) 走原生 909/1166/908（高风险，参数未知）；C) 先补 3 个小取证（active 判定/双计、旧 current 合同残留、0xAFF 的 iPatienceTries 语义）。

---

## 16. C 补证 + nego-mod v1.2（2026-12-31 晚，实机已过）

> 全文见 `docs/p1-evidence-2026-12-31.md`；本节补上 P1 报告里三个 [未解决] 的答案，后续 AI 不必重查。

**C① `gene_b_active_contract` 不是 0/1/255 混值，是 CDB 位打包布尔列**（本轮解 CDB 原始块确认）：字段块类型 34 的 payload = **6 字节头 + ceil(行数/8) 字节 bitmask，LSB-first，1=有效**；`DYN_contract_cyclist` 2123 行中 1765 行有效。此前 `tools/cdb_to_sqlite.py` 的导出把它误读成 `255×225 / 0×43 / 204×4 / NULL×1851`（宽度判断把头字节当数据、且按 272 字节截断补 NULL），**不要再用那份导出判 active 真伪**。native 月薪查询 `GetCyclistsSalariesMonthly 0x32ad80` 对 0x907 的条件是 `active == 1`（模式 0），另一模式按 `iYearEnd >= 当前年`；写 `1` 两种模式都认。

**C② 旧合同双计风险成立**：v1.0 签约只删 0xB8C 预合同行，没有关闭旧 current 合同行（仍 active 且覆盖当年）→ 两种月薪统计模式都可能双计。v1.2 在签约时读车手 `fkIDcontract(0xB05)`，把旧行 `gene_b_active_contract(0x907)` 置 0，并把 `iYearEnd(0x90E)` 收敛到当年。

**C③ 0xAFF 原生谈判状态表语义**（反汇编 `TabRiders_ContractPanel_*` / `Contract_*`）：
- `iPatienceTries(0xA0C)`：`OnPropose` 里「读旧值 +1 写回」；`OnRefreshOfferStatus`/`OnRefreshValidate` 拿它和 **EXT 802 `GameManager_GetCyclistContractPatienceCount(cyclistId)`**（原生耐心次数上限）比较，超限即破裂。
- `fkIDstatut(0xA03)` 枚举：4=`SignContract(908)`+`TransferValidation(1166)`、5=`ContractOfferAcceptedByCyclist(907)`、6=谈判中、8=破裂；mod 自用 **9**（不占原生 4..8）。
- `Contract_SetOfferStatus 0x3a593e` 写状态并按 4/5/8 分流；`Contract_GetOfferStatus 0x3a55e8` 默认 6。
- EXT 990 `GameManager_GetCyclistWageDemand(cyclistId)`：个人模式合同页 `NewProCyclist_FicheContract @0x41ec14` 直接调用，实机返回 **247000**（月薪诉求量级，当前月薪 316500）。

**v1.2 实机结果**（Build 27476508，ProCyclist_2）：选队页/薪资页显示 `薪资: 247000`；初始耐心 40/80（难度 4、PCAP 上限未挤压）；写入 0xAFF 草稿（状态 9，月薪 340000）后取消并重开「续约」→ **直接恢复薪资页（340000/耐心40）**；3 次抬价谈崩 → 草稿删除、重开回选队页、原队 30 天冷却照旧；换 UAE 签到 470000×2 年、角色重要车手，资料页正常刷新。60 个离线测试全过；发布包 `build/releases/PCM26-Nego-Native-v1.2.0.zip`（sha `25340a90…`，pak sha `1987fcee…`），已装在 `~mods`；存档未改动（hash `26a00f1a…` 与备份一致）。

---

## 17. P1 原生签约链破案 + nego-mod v1.3（2026-12-31 晚，实机已过）

> 上一节把「签约改走原生 909/908/1166」列为硬骨头；本节给出逐条指令级结论，后续不必重查。

**EXT 909 `ValidateProcyclistContract(teamId)`**（`LibValidateProcyclistContract 0xdd240`，约 900 条）：
参数经 `Net_CArgument::Get_i32Value` 取出后作为 `0xDDFF.fkIDteam(0xDD01)` 的查询值；`RegSignal_GetProCyclist::Fire` 取当前主角车手；`GetCaracProfile 0x1fada0 → GetGridSalaryFromEvalRank 0x4e3a60` 算原生薪档；`DBS_CAccessor::AddRow` 建 **`DYN_transfer(0x37FF)`** 行（列 0x3701 车手 / 0x3702 旧队 / 0x3703 新队 / 0x3705 日期）；再经 `GM2_News::SetParam 0xc6c60 / SetNewsSender 0x253e40 / Send 0x251fe0` 发原生邮件，最后 **`0xde308 → GameProcess_Contract::OfficializeProcyclistTransfer 0x2d6050`** 建 `DYN_contract_cyclist` 行（工资同样来自 `GetGridSalaryFromEvalRank`，**不读玩家谈妥价**）。调用点在个人模式脚本 `ProCyclist_FicheContract_DialboxReturn @0x41fc45`（参数 `frame[2][7]` = 车队）。→ 这是 P1「0xDDFF 写者」和「原生个人模式提案入口」的答案，但会覆盖谈妥月薪，故本 Mod 不采用。

**EXT 908 `GameManager_SignContract(0xAFF offerRowId)`**（`LibGameManager_SignContract 0xdd0d0`，已实机跑通）：
`IsEventDate 0x324670` → **`GameProcess_Contract::SignContract 0x2d4a80`**：读 `DYN_contract_cyclist_offer(0xAFF)` 的 `0xA01 fkIDcyclist / 0xA02 fkIDteam / 0xA04 finan_i_period_wage / 0xA05 gene_i_num_years / 0xA0D` 与 0xB04 旧队 → `AddRow 0x9FF` 写 `0x901/0x902/0x90f/0x904(读取 0xA04 谈妥工资)/0x90d/0x90e/0x90c/0x910` → **`ActiveContract 0x2d2d50`**（写 0x907 active、0xB05 fkIDcontract、0xB8C、0xB04）→ `UpdateTeamEvaluation 0x440450` → `cAchievements::Complete 0x6ba500`。**这正是 v1.3 采用的签约链**（0xAFF 状态置 4 + 调 908 + 用 0xB05 回读新行校准月薪/角色）。

**EXT 1166 `GameManager_TransferValidation(cyclistId, teamId)`**（`Lib 0xe5310 → 0x485f00`）：**仅经理模式可用**；个人模式主角车手（Id 5159）未标记「可转会」，实机触发 `Process_Transfer.cpp(1958): can't validate a transfer of a not Available cyclist` assert。v1.3 已移除。

**两个实机踩坑（已修进 v1.3）**：
1. `Join_iFind` 未命中返回 **-1**（不是 0），未归一化会让 0xAFF 写入 `row(-1)` 并连锁崩溃；`emit_draft_find_row` 现在统一把 `<1` 归零。
2. 原生 908/ActiveContract 不会删除旧的 `fkIDnextcontract(0xB8C)` 预合同行；不先删会在 `Transfer.cnc(0215)` 报 `GetCyclistNewContractNextYear iNewContractsCount=2`。v1.3 在调 908 前按 v1.0 做法删旧预合同行。

**v1.3 实机结果**：Decathlon 谈判月薪 340000×2 年 → 原生 908 签约 → 合同到期 2030、月薪 340000、下赛季 Decathlon CMA CGM Team，合同相关 ASSERT **0 条**（仅剩游戏原有的 DIRTY FIX / IconTourBehavior 噪音）；60 个离线测试全过；发布包 `build/releases/PCM26-Nego-Native-v1.3.0.zip`（sha `e151224f…`，pak sha `49bc04b5…`，11 张截图），已装在 `~mods`；存档未改动（hash `26a00f1a…`）。

---

## 18. 2027-01-01 W 路增量精编（295/295 EXT 参数槽 + 列/签约边界复核）

> 全文 `docs/RESEARCH_DIGEST_20270101.md`（农场 W 路逐车道精编；16:45 复编覆盖 W01–W20 共 4,887 篇）。§18.1–18.4 为 11:53 初编快照（3,899 篇，W01–W16）；**16:45 复编新增 §18.5（W17–W20 首批：DRILL / CLOSE / GAPS / REFUTE）**。本节只收会改变主摘要结论或写法的条目；其余一律回全文查。

### 18.1 EXT 参数槽覆盖与「压栈已对齐」冲突（**坑，先看这条**）

- W04/W05/W12/W13 对 V 记录的 **295 个 EXT 全部**做了逐点参数槽档案（只读组 169 = W04 88 + W12 81；写型及比赛内组 126 = W05 89 + W13 37），无遗漏、无重复 EXT。
- **EXT-295 汇总表里的「压栈已对齐」不可当调用前提**：逐点复核在 14 个只读 EXT 上推翻它——1092（13 点里仅 1 点一致，12 点不足 1）、1207（30 点里 28 点超 1）、280（21 点不足 1）、91（32 点不足 3）、81（22 点不足 1 / 12 点不足 2）、242（2 点均超 1）、236（1 点不足 1 / 1 点不足 2）、972（5 点异常）、1236（6 点异常）、1247（7 点异常）、1272（3 点异常）、1663（5 点超 1 / 10 点超 2）、1113（1 点超 2）、1137（14 点超 1 / 2 点超 2 / 2 点超 3）。这些差异点都标「前序未解」。
- 4 个 EXT 源记载自相矛盾（未解决）：1270（参数记 1 但压栈 0 不足 1）、1306（无参与数字 1 并存）、1323、1605（调用例与调用点记录不能统一）。
- 槽位类型至今只有 `tag4` / 未知 / 推断值 / 整数 / 浮点 / 字符串候选，**不足以定正式形参类型**；「压栈一致」只说明调用形态。写型组 126 个 EXT 的副作用**全部**标「未定」。

### 18.2 列证据更新（列号/写者）

- **iRole**：`DYN_contract_cyclist.iRole` = `0x90C`（2316），`T_DYN_contract_cyclist` 2123 行、取值 0–6、INTEGER。全 W 路（W01+W09 共 442 篇）**0 条确证直接读取**；读者候选只有两处（强推断）：`CMoralTrigger::fRoleCoef@0x23d360`（`0x23d3ef` 载 `[2821,2316,0,0]` → AddJoin → `0x23d498` GetIntData，按 0..6 七项跳转表分派、默认返回 1.0）与 `GetAverageMoraleInBus@0x372030`（`0x9FF`+`0x90C`+`0x901` × 7 次 ForRole）。反例：`DYN_contract_cyclist_offer.iRole`=`0xA08`（2568，存档列记录「未出现」）、`DYN_contract_cyclist.gene_i_hierarchy`=`0x910`（2320，相邻同型）、`STA_impact_moral.gene_strID_*`（名称不同）。
- **兴趣列**：`DYN_procyclist_contract_offer.value_i_interest` = `0xDD04`（56580），INTEGER，表 12 行，样本 89/185/179；**写者仍未定位**。`DYN_contract_cyclist_offer` 各列（`0xA01` fkIDcyclist、`0xA02` fkIDteam、`0xA03` fkIDstatut（8=破裂）、`0xA04` finan_i_period_wage、`0xA05` gene_i_num_years、`0xA08` iRole、`0xA0C` iPatienceTries）列参考存在但存档列记录多标「未出现」。
- **拒绝冷却**：`DYN_cyclist.iContract_refusal_cooldown` 为 INTEGER，8343 行样本全 0；只追到 `InterSeason@0x2d7c60` → `DecreaseRefusalCooldown@0x2d1550`（递减），无增加/初始化写入点。反例：`OnPropose` 只让 `iPatienceTries(0xA0C)` 读旧值 +1 写回，与冷却列分属不同表，不能把耐心计数当冷却。
- **耐心上限**：`OnRefreshOfferStatus`/`OnRefreshValidate` 拿 `iPatienceTries` 与 EXT 802 返回的耐心上限比较，超限即破裂（补足 §16/N11 的递减侧）。
- 其他：`DYN_cyclist.iContract_fidelity`=`0xB88`（2952）、`fkIDcontract_preference_preset`=`0xB89`（2953）；`DYN_career_precontract_cyclist`、`DYN_career_precontract_news` 在清单跳过的空表之列。

### 18.3 签约/解约落盘边界（与 §16/§17 对照）

- **建行/删行/同步的静态落点已核**：EXT 205 `DB_AddRow` 见于 `AcquireOfferId`、`CreateSlotInfo`；EXT 209 `DB_DeleteRow`、EXT 210 `DB_DeleteNow` 同见于「预合同表更新函数」；EXT 177 `Database_SendSynchronization` 见于报价获取与预合同表更新入口；EXT 1141 `GameManager_NotifyLoadGame` 有 5 处读档通知调用点（均未直接调合同激活或磁盘保存）；EXT 915 `GameManager_DayTurn` 仅 1 处日期推进点。
- **落盘时点仍无直接证据**：599 篇里 541 篇为候选/未证；v1.0 只删预合同行不解除旧合同（与 §16「签约未清旧合同激活行」互证）；v1.2 起签约会失活旧合同并调结束年，仍未证明独立解约路径。
- **0xB05 在校验层不一致**：W02 记录 `0xB05` 在存档列记录标「未出现」而列参考有同号（fkIDcontract）——与 v1.4.0 实机发现「EXT 908 后 0xB05 仍指旧合同、新合同行在 0xB8C」一致，读新行要以 0xB8C→0xB05 二选一（见 `build/research_notes/2027-01-01_nego_v14_实机E2E.md`）。
- 合同表列号：`0x901` fkIDcyclist、`0x902` fkIDteam、`0x907` gene_b_active_contract（CDB 位打包布尔列）、`0x90C` iRole、`0x90D` iYearBegin、`0x90E` iYearEnd、`0x90F` fkIDprevteam、`0x910` gene_i_hierarchy、`0xB8C` fkIDnextcontract（ActiveContract 写入集合）、`DYN_team.value_i_budget`=`0x2C36`、`DYN_transfer` `0x3700/0x3702/0x3703/0x3705`、`GAM_config.gene_i_transfert`=`0x3B28`、`DYN_team_sponsor.value_i_budget`/`value_i_budget_next`=`0x10A05`/`0x10A08`。

### 18.4 W 路噪声提示

- 3,899 篇里篇级结论「确认型」只有 566 篇（14.5%），「候选/未证型」3,333 篇（85.5%）；单点类（point/case/candidate）2,392 篇（61.3%）几乎全是模板化「候选/未建立关系」。W08/W16（界面→EXT）、W14、W09、W11 确认型为 **0**；W10 仅 1 条，且只是单点调用先例（与签约链连接未获证）。
- 可用的增量集中在：EXT 级 325 份（295 EXT 档案 + 施工卡种子）、施工卡 119 张、列/落盘边界的否定结论与反例。下一轮喂料/派单若追求密度，应少派单点复核，多派 EXT 级与施工卡级。

### 18.5 16:45 复编：W17–W20 首批（DRILL / CLOSE / GAPS / REFUTE）

> 12:49–12:56 官方 Codex 按 `docs/codex-farm-adjust-brief-2027-01-01.md` 改了 `pcm_w.py`：新开 W17–W20 四池、`FREEZE_LOW_YIELD`（16:03 起只冻结界面 `fn-/fnpts-`，`point-*` 解冻）、`fnpts` 按函数合并。16:45 快照 W01–W20 共 **4,887 篇**（确认型 739 / 15.1%）。

**新池首轮结果（全部头条为「未闭合」）**

- **W17 DRILL 冲突点下钻**：210 篇，覆盖 **18/18** 个冲突/矛盾 EXT（14 冲突 + 4 矛盾；81×35、91×49、280×23、1207×28、1092×12、1137×18、1663×15、1247×7、1236×6、972×5、1272×3、236×2、242×2、1113×1、1270×1、1306×1、1323×1、1605×1）。209 篇「未闭合」+ 1 篇「确认」（`Phase_W01-drill-1306-0x41c3d8.md`：EXT 1306 该点 argc=0、推定压栈 0，仅限本点无参对齐）。**结构性结论：210 篇共 220 条「产生指令」行，220/220 标「未解」**——`vm_ext/V*/facts.md` 只有压栈摘要（pushframe / pushglobal / 调用返回候选 / 常量），没有前序指令本身。要继续闭合，必须给这些点补「调用前逐指令反汇编窗口」或「全局槽/帧槽写者索引」类事实源；同一 facts 重派 DRILL 不会再出结果。
- **W18 CLOSE 施工前提**：64 篇（W06 卡 46/47、W07 卡 18/35；余 54 张在池），全「未闭合」。点级：**已闭合仅 1 点**——`Phase_W18-close-W06-card-131.md`：`ip=0x21a473 CALL EXT 1449(IRC_SetSprintClassification) argc=3`，直接来源链 `0x21a458:pushframe[1]` → `0x21a461:pushframe[5]` → `0x21a46a:pushframe[3]` → `0x21a473`；前提是「仅闭合直接压栈来源，改值前仍须另证取参顺序及类型」。部分闭合 222 处，其余未解。原因固定：计数一致 ≠ 槽位来源/类型，取值候选与调用返回候选缺来源指令。
- **W19 GAPS 原生缺口（4 题，唯一有已证/否证三段的新池）**：
  - **Q5 拒绝冷却写入者**：已证 `DYN_cyclist.iContract_refusal_cooldown` 与递减 `InterSeason@0x2d7c60 → DecreaseRefusalCooldown@0x2d1550`（0x2d7d2b）；**写入者候选穷尽清单为空**；否证：不能把「未找到」升级为「没有」。
  - **M43 难度 config 键**：已证 `GAM_config.gene_i_transfert` = 15144（0x3B28）存在且有值，`0x1b2278` 做含 0x3B28 的向量加载；候选读点 `0x1b22a6` / `0x1b230d` / `0x1b2322`，局部槽 `[rbp+0x7f]`；否证：不能把 15140 的已证整数读取路径归给 15144。
  - **M44 星级阈值**：已证 `0x4d9300` 比较 `[rax+0x20]` 与第二参、`0x4d9356` 比较序列中间元素与第一参、`0x4d9386` 无符号 `>11` 判越界（**索引等于 11 不触发**）、正常返回 1–12；候选 `0x4d9430` 档次减一作索引（0–11）；否证：**返回 12 不唯一**（`0x4d93f8` 异常路径同样返回 12）。
  - **AI 战术规约**：已证 `CanContinueAttack` 两次浮点检查 + 状态 11/12 + 两条 Marlou 否决（`+0x6a4` 对 11、`+0x72c` 对 20、`+0x734` 浮点比较）；`SynchronizeWithClients` 序列化天气/风力并设缓冲区，`+0xf9==0` 时**跳过 VMCall**；`CanTrainReturnForStageVictory` 读 `+0x488`、关联 `+0x2f4==1`、车手 `+0xac4` 的 0x10 位、`+0x608` 有符号 ≥2。否证：攻击人数上限不是所有状态必经（11/12 绕过）；序列化 ≠ 已调 VM；核心返回非零不足以保证执行 eTrainReturn（`0x5ba73a` 后仍独立检查 AL）。
- **W20 REFUTE 反例边界**：9 篇（池 20，余 10）、**24 个反例对象**（每篇 2–5 个），每条 `反例对象 | 反例依据（地址/列号） | 适用范围`。四类误判：① iRole 读列（EXT 1287/884/1228/1230/1276、`pushglobal[1249]` 当列号、报价列 0xA08 当合同列、`gene_i_hierarchy` 0x910）；② 兴趣列写者（EXT 801 读取≠生成、1165/239 共存≠写列、表级读写≠字段写入）；③ 合同/存档（EXT 1263 日期查询≠生成预合同记录/写兴趣列/事件类型；EXT 1141 满意度/写兴趣/激活有效位）；④ 跨链混接（士气↔角色系数↔N23）。通用边界：同名、相邻、同值、重复引用同一调用点均不构成证据；「存档未出现」只限样本覆盖。

**对下一轮派单的直接含义**：闭不上的根因在事实源粒度，不在题面；建议下一批任务改喂「调用点前 N 条逐指令窗口 + 帧槽/全局槽写者索引」facts，再派 DRILL/CLOSE；`fn` 维持冻结，`refute`/`close` 余量可自然跑完（`close` 余 54、`refute` 余 10）。

> **17:26 停机终态**：16:55 DRAIN、17:26 API 永久停用全面停车；W 路归档 **4,939 篇**（较 16:45 只 +52：point +48 / fnpts +4，无新类型）。终态精编已更新 `docs/RESEARCH_DIGEST_20270101.md`（§〇 新增 17:26 行、全部表数字刷新）。
> **尾段（12:50–21:20）W 路之外的文档**——谈薪参考实机、rider_edit、训练排程写入取证、外卡/技能/原生 UI 三份 0-recon——整合在 `docs/RESEARCH_DIGEST_20270101_SUPPLEMENT.md`（新增列号 `DYN_team_race 0x2D01–0x2D04`、`DYN_procyclist 0xDA01/0xDA08`、`DYN_cyclist 0xB22..0xB45` 五对；EXT 1297–1302/990/1096/1053/1271/1276 参数；坑：三组 DLL 散列不可混用、`0x2ADC`≠`0x2ADE`、直改 0xDA08 会被旧向量覆盖、native-ui 钩子 0x42E971 是 5 字节）。
