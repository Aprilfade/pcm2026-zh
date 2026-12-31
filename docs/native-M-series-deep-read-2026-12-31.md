# M 系列全量通读结果（2026-12-31）

读法：对 `pcm32/native/M01–M45/reports` 下 **2455 篇** `Phase_Mxx-*.md` 全部程序化抽取（每篇的标题、结论段落里的
[直接]/[强推断]/[未解决]/[假设] 条目、`### VM 可达性` 节的 EXT 表和结论）；每路读最近两篇结论原文；
每路另抽 8 条最具体的 [直接] 事实；并把每路涉及的 EXT 字典条目（编号/名称/参数数）全量汇总。
未逐字读的只有 93MB 里的"证据"表格原始反汇编行（每篇主体）。

汇总：2455 篇 = **4935 [直接] / 2072 [强推断] / 3082 [未解决] / 163 [假设]**；
每篇平均 2.0 条直接、1.3 条未解决；45 路最新两篇全部仍带 [未解决]（收尾工作如常）。

## 1. 每路盘点（主题 → 代表机制/地址 → 关键 EXT（参数量））

| 路 | 篇 | 已确认要点（示例） | 关键 EXT |
|---|---:|---|---|
| M01 AI 进攻 | 71 | `CanContinueAttack` 0x5ec7b0（两浮点检查+状态 11/12+Marlou 否决）；`CanAttackIfStrongMarlou` 0x5ebfe0（eCheckAttackConditions 返回 11 才 AL=1）；`ChoosePowerForAttack` 0x5ecc50；`Attack` 0x5ecf40（终点 3km 候选、160 参数）；`IsAimingForStageVictory` 0x5efaf0（掩码 0x689c、属性 11/8） | 1494 CanAttack(1)、1526 IsAttacking(1)、1499 AttackEffort(1)、1528 CollabExplain(2)、753/757/742 显示类 |
| M02 突围 | 50 | `GetPelotonEfficiency` 0x5e8da0（218 条，÷[+0x4c4] 后 MINSS）；`GetWantedPower` 0x5e7ae0（状态 6/11 才计算，与虚槽 0x250 比较）；轮换/合作 | 1503 GetRelayDuration(1)、**1504 SetRelayDuration(2)**、1529、1433、752 |
| M03 横风 | 75 | 风力参与集团形态：`ComputePelotonShape→ComputeWindLateral→InRace_CWind::GetSpeed`；`SeparateCyclists` 0x5703a0；`s_InitWattsRange` 0x68edf0；`SetTeamsThatCanBordureOnStage` | 1460 GetWindSpeed(1)、**1577 SetWeather(1)**、1588 ToggleWindsock(0)、1683 Map_SendWind(0) |
| M04 冲刺 | 79 | GetChapatteCoeff1/3（阈值候选 60、1）；`ComputeMinMountainSprintDist` 0x5f9e00；`ComputeDistanceToStartJobForSprint` 0x5e85c0（1500/750/350、60/40/20）；`eCheckAttackConditions` 八参（返回 11 保留，其余→31） | 1493 CanFollowSprinter(1)、1478 CanSprint(1)、1522 TargetRiderIndex(2)、1368 TrainLeaderIndex(0)、1546 PositionInGroup(1) |
| M05 蓝条/能量 | 38 | `GetMaxPowerToSaveEnergy` 0x5e6bf0→`ComputeMaxPowerToSaveEnergy`（六档 50/80/90/100/130/200）；`NotifyRaceEnergySpent` 0x1facb0 / 0x1eb970 / OneOff 0x1f3a20；**能量公式本体未定** | 1508 GetCyclistEnergy(1)、1512 RedEnergy(1)、1590 SetEffort(2)、792 PowerSnapshot(2) |
| M06 集团/记忆 | 66 | GroupMemoryGraph（Simplify/Remove/Update/UpdateGroup 0x604430/AddChild/UpdateLeafs 0x604870/FindFirstNodeWithState）；`GetPeloton` 0x571900；AddCyclist 未取体 | 1421 NbGroups(0)、1424 GroupFromIndex(1)、1430 NbInGroup(1)、1535/1540/1546/1429 |
| M07 摔车爆胎 | 25 | `iCheckEvent`、`GetSeriousFall` 0x5ffcf0、`s_GetSkillTree` 0x161790（偏 1184 浮点，阈值候选 85，maxss 取大参与权重）；`iReturnOk` 冷却候选 30 | 无（未映射） |
| M08 ITT/TTT | 89 | `UpdateEnergies` 0xbe350 → `s_SpendYellowPower` 0xbef20（48 条，阈 80，下界 0 上界 [+0x5c]，内层 0xb3e48a 未定）；`ComputeIdealPowers`、`GetWeakestRiderToTakeTimeinTTT`；角色 20/21/28–32 | 1523 TTState(1)、1503/1504、786/785 RequestTTStart、1375 IsRaceTimeTrial(0) |
| M09 战术指令 | 42 | `AIStages_BuildTacticRules` 0x646fa0（2139 条）→ 0x6543d0 共 35 处调用（规则四参：rcx 目标/rdx 规则/xmm2 浮点/r9 标签）；角色位替换 0x65bee0 → `SetLeaderTypesBitField`；`GiveOrderToRider` 0x6a0ed0 / `GiveOrderToTeamMates` 0x6a1a60 / `UpdateRaceInstructions` 0x6a2c70；SliderEffortAdvice 链 | 1157 GiveTacticalOrder(3)、1158 GiveOrderToTeamMates(3)、1590/1591 SetEffort、1502 FutureOrder(2)、734 IndividualOrder(7)、1160 DefaultOrder(4)、1534 Advice(2)、1580 InitSimOrders(2) |
| M10 模拟引擎 | 69 | `AddToCyclistScores`/`SetCyclistScores`（16 字节记录 +8 浮点评分），`SplitGroupAndComputeTime` 0x67a3a0，CreateBreakAway/CreatePunchers，`Simulate` | 997 GetRiderTypeScore(2)、989 SetFavorisForStage(1)、1454 SprintRank(2) |
| M11 财政 | 65 | `FinanceDayTurn`/`PayMonthlyOperatingCosts` 0x327f70、`UpdatePrizes` 0x3301c0（5 处调用）、`SendPrizes→0x32eeb6`、FinancialOperationWithDate、GetPrimes | 1096 iGetTeamBudgetAnnual(2)、1234 CurrentDate(0)、1663 GetGameMode(0)、1235 |
| M12 董事会 | 64 | `ComputeObjectives` 0x35fdd0、`GetNormalStagesCount` 0x3676a0、阈值 75、13×5 遍历结构 | 856 GetSatisfaction(1)、1073 ObjectiveSuccessRank(1)、1104 ObjectiveRacePts(1)、1184 GiveXPBonus(1)、1141 |
| M13 职员 | 50 | `ComputeCoachCaracsWage` 0x4b3080、`ComputeScoutWage` 0x4b3700、`StaffInit` 0x4b2b90、0x4b70fe 写立即数 0x77=119 | 1056 HireStaff(2)、1055 FireStaff(2)、1190 iGetScoutKnwlLevel(2)、1185 |
| M14 教练 | 39 | `FindCoachRelation`；`ChooseInitialTrainer` 阈值 8；`ChangeTrainerRole`：列 2054 +1 → 列 2845 写入 | 1060 SetTrainerAndExercise(2)、239/246/247/252 Join 系 |
| M15 车队管理 | 84 | `TeamManagerInit/Intersaison`、次年车队评价重算、`AddTeamToHistory`、`CreateNewTeam`（381 条）、`UpdateDivisionsForNextYear`、SaveDataForPreviousYear 体未取 | 无（未映射） |
| M16 赞助预算 | 93 | `iGetTeamBudgetAnnual→iGetSponsorBudget`（1月1日）、`iGetSponsorOfferBudget`（无效返回 0）、`UpdateSponsorBudget`、`SponsorsInitYear→InitTeamBudgets`、`UpdateAllTeamSponsor`；预算×比例→截断到千位→SetParam→Send | 1081 iGetSponsorBudget(2)、1083 OfferBudget(2)、1096、1085 AcceptContract(2)、1086 NewFakeContract(5)、1092 |
| M17 赞助目标 | 86 | `iGetConfidenceObjectiveRace`（列表值 1–4 → 平方加权）；`DecodeConfidence`；`UpdateConfidenceObjectiveRace` 0x42d340（4 字节分量各限 0–200）；`UpdateConfidenceEffectif` 0x42dd10 | 1073、1075 Confidence(2)、1099 iAddObjective(3)、1100 Remove(1)、1101 SetType(3)、1104 |
| M18 培养投资 | 63 | `vecGetTeamInvestmentType` 0x345740、`ComputeEndDate` 0x1ba360、`AddCyclistCaracBonus` 0x3474d0、`ResolveConflict`、`DayTurn→UpdateCyclistBonus` | 1315 NewInvestmentCyclist(2)、1323 TeamInvestmentType(2)、1324 |
| M19 训练排程 | 62 | `EncodeTraining` 0x4642a0、`EncodeCopyTraining` 0x464610、`Save` 0x461460、`DecodeTraining`、`CanBeFollowing` 0x462a80；`iGetRemainingBlock`（32 字节记录）；`bCanSetBlock`（周号→32 字节记录）；0x45a180 写 0xba09/0xb82 | **1306 ComputeTrainingProgram(0)、1307 ClearTrainingProgram(0)**、1297–1302、1309 XP演化(1)、1310 RemainingTarget(1) |
| M20 训练营 | 62 | `GetTrainingCampCost` 0x468180、`HumanTeamHasScheduledRecoStage` 0x46d130、`SendNewsStageConfirmation→SetParam/Send`、`0x469156→SetIntData` | 1125 GetTrainingCampCost(2)、1128、1129 Cancel(1)、1130 SendNews(1) |
| M21 体能曲线 | 80 | `CreateNewU23` 0x1fbe00、`ComputeRanks` 0x1fc210、`BuildMapRanks` 0x1fc1a0（固定 8 个类型）、`LoadDataPreInit`、`InterSeason` 0x1f8a50、`UpdateProgramWeek`（7 项周配置） | 1205 GetFitnessPeakValues(2)、1206 AllPeakCoeffs(2)、1207 GetCyclistCarac(3)、1142、1151 FitnessRebuildRanks(0) |
| M22 潜力/进步 | 33 | `ComputeProgressionLevel` 0x45d230（普通/上限两条，索引 0–13；**上限 85 边界**）；`PrecomputeProgressionLevel` 0x45d600；`GetWeeklyProgression` 0x1fab20；`fGetLevelUpTypeRiderRatio`（298 条） | 无（未映射） |
| M23 疲劳 | 30 | `GetEnergyRatioWithFreshness`（蓝/红条消耗恢复）、`FatigueBashOnPeak`/`DailyPeakBonus`/`GetPeakCoeffs`、`BashFatigue`、`fGetStageFatigueCost`、`CustomOption_iGetImpactFreshness` | 1145 GetCyclistFatigue(1)、869 TrainingFatigue(2)、1147 Freshness(1)、1144 FitnessPalier(1) |
| M24 伤病 | 51 | `FindRandomInjuryBlessure`、`ComputeRandomInjuryDuration`（212 条，三调用者）、`ComputeRandomSicknessPhaseDuration`（290 条，3 阶段）、`ManageInjury`（列 4356/4354）、`RemoveCyclistInjury`（删行、列 2835） | Join/DB 系为主（239/246/240/247/221…） |
| M25 青训 | 4 | `PreInit→GenerateNewGens×2`（year−1、year）；`InitRandomPotentials`（7 档→SetPotential）；`InitLimitCharac`（50–85 闭区间检查）；`YoungPotentialEvolution` | 无（被拦截） |
| M26 升级/XP | 21 | `CanProgressOnLevelUp` 0x45e8c0、`NewLevelTest` 0x45ca60（508 条）、`fGetLevelUpTypeRiderRatio`（3 处调用）、`ComputeProgressionLevel→NotifyLevelUp` | 无（未映射） |
| M27 技能树 | 56 | `BuySkill`、`SkillTree_BuySkill`（262 条）、`UseSkill`、`SkillTree_Training_GetBlockTimeSlot` 0x3eb770、`CharismRatioBonus` 0x3eb810、`UpdateSkills` 0x3edfe0（模式 2 才更新）；触发位掩码（键 6→64 等） | 1275 BuySkill(1)、1276 GetSkillLevel(1)、1277 GetSkillUse(1)、1270/1271 PComp、1492 SkillTree_getUseNumber(1)、1272 |
| M28 主将诉求 | 37 | `Init→UpdateTeamCyclistsSubset`、`ComputeEvalRankingInTeam`、`CheckTeammateRequestNews`、`SynchronizePreviousValuesToDB`、`SendSeasonStartNews`；INTERNO 标签写 | 无映射（`1141` 仅提及） |
| M29 士气 | 95 | `PRG_00050::TriggerStart` 0x2432a0→`InsertImpactMoral`（赛事分类列 31264=6）；DayFeelings；Moral 导出 | 1150 GetRationalDayFeeling(1)、1287 Moral(1)、1409 GetDayFeelingsInfos(2)、1598 MotivationLOC(1)、1605 RoundRDC_Effect(1) |
| M30 人气/声望 | 20 | `GetPopularityLocalized→GetCyclistPopularityLevel→GetPopularity`；等级 0–9；0xb08/0xb09；`PopularityInit`；`AddPopularity` | 1034 GetPopularityLocalized(1) |
| M31 退役 | 35 | `ComputeRetirements←Init/InterSeason`；`ProceedRetirements←InitYear`；`NewsRetirement→GM2_News::Send`；`ProceedRetirements`→Investment 同名 | Join/DB 系 + 1130、1315 |
| M32 赛历 | 79 | `ResolveWildCards`（列 **11525** 排序候选、**11523** 邀请状态写 7/9）；`BuildRaceScope`、`LookForu23Teamlink`、`RemoveAllParticipations`、`CalendarReset`（级别 10/11/12/20） | 962 ChangeInvitationState(3)、955 InviteTeams(3)、995 FindBestCalendar(1)、1134 MaxTeamForRace(1)、1136 ConflictingRaces(4)、1137、1664/1665/1673 |
| M33 报名/邀请 | 39 | `SetTeamRaceParticipation` 0x21c340（第 4 参 3）；`ResolveInvitationDemands` 0x1c7690（列 11523 写 3 与 6） | 1050 NationalTeamRaceSelect(3)、1051 Validate(2)、1045、962 |
| M34 阵容/号码布 | 23 | `GiveDossard`/`GiveDossardRace`（2 处 SetIntData）；`PrepareTeamForStage`（3 处 iSetAllRows）；`GetScoreForStageFavoris` | 914 PrepareStage(0)、989 SetFavorisForStage(1)、249 iSetAllRows(2) |
| M35 积分/排名 | 84 | `CreateClassificationRowsForRace` 0x280680、`SortStageClassification`、`InsertNewRecord`、`ComputeCountryPoints`、`InitRankingHistory`、`InsertNewResults`、`YearTurn`（5 组 PrepareSubset+DeleteAllRows）；列 8966、阈值 250 | 1032 GetRankingLastUpdate(0)、1215 GetCyclistRankingValue(3)、1398 ClassificationRank(2) |
| M36 国家队 | 71 | `ChooseChampionshipVariant`、`pGetBestCandidate` 0x388950、`iGetColumnCyclistNationalSelection`（4 映射）、`MakeNationalTeamsRacesRoster` 0x3b3e50（329 条） | 1037 GetNumFinalSelection(2)、1038 PreSelection(2)、1050/1051、1153/1154 VariantCountry、1133、1045 |
| M37 冲刺积分/年度之星 | 53 | `CalculateSprintValues` 0x1b7d80、`GetMaxBonusValue` 0x1b7bb0、`IsCyclistInTop20` 0x4379e0、`GetTypeFromString` 0x1b76d0、`StarOfTheYear::DayTurn` | 968 IsValidSprintClassif(3)、983 GetSprintNumBonus(2)、978 GetSprintType(2)、1449 SetSprintClassification(3) |
| M38 球探 | 76 | `InitScoutKnwl` 链、`WeekTurn`（偶数周）→`Scout::WeekTurn/Scouting`、`SetTerritoryKnwl`（16 字节记录）、`HireScout`、`MakeReport`（49421→iUpScoutCyclistKnowledgeLevel）、`AutoAssignTerritory` | 1185 AssignScoutToTerritory(2)、1186 AssignScoutToCyclist(3)、1187 Workload(1)、1188 OnTerritory(2)、1190 iGetScoutKnwlLevel(2)、1191 GlobalKnwlTerritory(2)、1192 LastDateObservation(1) |
| M39 知识迷雾 | 40 | `EndStage→AddKnwl`（基数/×3/×/3）、`GetKnwl`、`GetKnowledgeTier`、`CheckJerseyBonus`（=1 才继续）、阈值列 2957；控制台 0–32767 | 1272 GetKnowledgeTier(1)（+1273 阈值） |
| M40 事件/中断 | 73 | `UpdateEvent→NewEvent(−19)→AddEvent`；`LoadEventInDB`；`AddInDB`（GAM_calendar_event）；`SetParamOut`（1→ProCyclistTrainingNewYear）、`GetParam` 0x340f00；`GameProcess_Interruption` | 无（未映射） |
| M41 新闻 | 40 | `FillMap`（`$` 与 `#` 两种标签起始符）；`SetNewsSender/GetTeamSuffix`；`Send`（0x253041 SetIntData 4）；`CheckDeleteOldNews`；`DeleteTransferNews` | 525 EvalFormatedString(2)、177 Sync(1)、280/276/282 Query 系 |
| M42 转会 AI | 34 | `GetCyclistInterestBase` 0x498250、`SendCareerAllAIInterestedCyclistsNews` 0x487630、`ComputeAITeamProjects` 0x474fa0、`YearTurn`（3 处 DeleteAllRows）、`InterSeason→IARenewalU23`、`AIDraft`；列 49156 DYN_u23_link_value_i_wanted_squad | 无（暂停） |
| M43 自定义难度 | 38 | CustomOption 系列：`bRandomPotentialEnabled`、`fGetFallRatio`、`fGetPunctureFrequency`、`fGetCoeffDApts`、`fGetRDCEffect`、`EndResImpact_Tours`（列 15153 `GAM_config_gene_f_EndResImpact_Tours`）、`GetTimeTrialDifficulty`、`iGetShift` | 918 GetGlobalDifficultyLevel(0)、1144、1151、1485 SkillTree_GetFallRisk(0)、1605 RoundRDC_Effect(1) |
| M44 评分/星级 | 33 | `GetCyclistCategory`、`GetCyclistCategoryFromRank`、`fAbilityToStarValue` 0x4dea60、`GetRiderTypesCategories` 0x1dfe80、`GetBestRiderTypesWithCategories` 0x1e0830、`GetAverage`（27 条，零键）、`GetRiderTypeScore`（7 类型） | 810 GetCyclistCategory(2)、809 TypeRiderRank(2)、997/932 GetRiderTypeScore(2)、1214 BestCategoryId(1)、797/815 StarValueToAbility(2)、814 fAbilityToStarValue(1)、841 fGetTeamEvalByRiderType(2)、1215 |
| M45 读档/挂载 | 38 | 各子系统 `NotifyLoadGame` 序列：Training 0x459e20、Investment 0x344f50、Scout 0x3d1ed0、Equipments/Satisfaction/Calendar/Event/Fitness/SkillTree/Trigger…；`cProcyclistTriggers::NotifyLoadGame`；训练解码与内存状态替换 | 1141 GameManager_NotifyLoadGame(0)、1264 Event_GetEvent(2)、1797–1799 Triggers(0/1/1)、912 NotifyLoadSavedRace(1)、897、904 |

## 2. 读完后的结论（相对上一版的修正/加强）

1. **上版"45 路 44 路带未解决"没错，但低估了存量**：2455 篇里 4935 条 [直接] 是实打实的具名结论（函数、RVA、常量、调用边、列候选）。量产式取值链路（DB 访问器、列候选、常量阈值、调用链）都已成形；缺的是"跨篇拼装 + 实机验证"。
2. **EXT 字典映射比 matrix.json 写的丰富数倍**：45 路共触达 400+ 个 EXT 编号，其中很多是**写型**：
   - 比赛内控制：`1590 IRC_SetCyclistEffort(2)`、`1591 SetFutureEffort(2)`、`1157 GiveTacticalOrder(3)`、`1158 GiveOrderToTeamMates(3)`、`1502 SetFutureOrderSelected(2)`、`1504 SetRelayDuration(2)`、`1577 SetWeather(1)`、`1588 ToggleWindsock(0)`、`1449 SetSprintClassification(3)`。
   - 经营：`962 ChangeInvitationState(3)`、`955 InviteTeams(3)`、`1050/1051` 国家队、`1099/1100/1101` 赞助目标、`1185/1186` 球探指派、`1060 SetTrainerAndExercise(2)`、`1055/1056` Fire/HireStaff、`1275 BuySkill(1)`、`1315 NewInvestmentCyclist(2)`、`1306/1307 Compute/ClearTrainingProgram(0)`。
3. **最硬的两个"数值公式"仍在半途**：蓝条/能量公式（M05/M08 只到外层：阈值 80、档位 50/80/90/100/130/200）与成长公式（M22 有 85 上限、14 项索引，公式体未取）。这两块还是靠旧 Phase 565–606 的资料补。
4. **M45 读档梦境**：每个子系统都有自己的 `NotifyLoadGame`，`EXT 1141` 是脚本层的读档通知——但 `PrepareLoadGame`（nego-mod 用来清状态的那个）仍是更靠前的挂钩点；M45 没给出全序，只是把组件逐个点亮。
5. **无 EXT 的 8 路**（M07 摔车、M15 车队管理、M22 潜力、M25 青训、M26 升级、M28 主将诉求、M40 事件、M42 转会AI）：研究里没连到 VM 接口——不等于没有，但**按现状不能写进 VM Mod**。
