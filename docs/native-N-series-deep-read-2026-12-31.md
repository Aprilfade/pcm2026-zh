# N 系列（N01–N45）全量通读报告 — 2026-12-31

> 来源：`C:\Users\ice\Documents\Codex\2026-12-27\https-free-pirten-com-keys-https\work\fish-watch\cli-pair\pcm32\native\N01..N45\reports\`
> 同一标准：全部 1675 篇报告逐篇程序化抽取结论，再通读每路最近两篇的结论原文、每路 9 条最具体的 [直接] 事实，以及全量符号/RVA 抽取。
> 抽取脚本与中间产物：`build/native_digest/extract_n.py`、`latest2_n.py`、`highlights_n.py`、`N*.txt`、`latest2_n.txt`、`highlights_n.txt`、`n_symbols_rva.json`、`summary_n.json`。

## 一、总量与质量

| 项 | 数值 |
|---|---|
| N 路数 | 45（N01–N45），全部有报告 |
| 报告数 | **1675 篇**（N25 最少 8 篇，N10 最多 70 篇） |
| 原始体积 | 13.2 MB（约 218 万字符） |
| 结论节标记 | **[直接] 3390 / [强推断] 1313 / [未解决] 2063 / [假设] 2**（全文含证据节：25735 / 5639 / 15307 / 3670） |
| 具名限定符号 | **1411 个**，其中 **1397 个带到 RVA**；26 个同名多址 |
| 有「VM 可达性」节 | **12 篇**（N01-0023、N02-0045/46、N08-0027、N27-0047/48、N30-0045、N35-0046、N39-0044/45/46、N41-0048） |
| 提到 EXT 编号 | **7 篇**（EXT 886/1272/1273/214/1359/5/1409/973/228/229 等，全部是"存在同名接口"式备注） |

**一句话定性：N 批是纯 C++ 静态调用图/控制流取证，没有 VM 层。**
M 批每篇都带「结论 → VM 可达性 → EXT 编号/参数数」表；N 批 1675 篇里只有 12 篇有那一节，而且是零星补注。
两批符号重合 374 个（N 结论节 769 个限定符号中约 49% 也在 M 结论里），M 结论节有 1002 个限定符号。

## 二、N 批到底攒下了什么

1. **一本 1397 条「C++ 全限定名 → RVA」的原生符号地址簿**（`build/native_digest/n_symbols_rva.json`）。
   函数族覆盖：`GameProcess_Contract/Transfer/Journal/Interruption/Event`、`GM2_CGameProcess_*`（Fitness/Training/TrainingStages/RosterRace/RosterSeason/YoungRiders/CyclistRandomInit/Injuries/Knowledge/Scout/SponsorsObjective/ManagerSatisfaction/LeaderRequests/Trainer/SkillTree/Equipments/SimulatorEngine/Finance/Classification/Ranking/TeamManager/NationalTeamsRaces/InvestmentCyclist…）、`BotActor_ProCyclist`、`DBS_*` 数据访问族、`RegSignal_*`。
2. **调用边**：报告的核心内容是「谁调用谁、调用点 ip 是多少」。例如
   - 预合同月推进：`Transfer::MonthTurn 0x470790` → `SendProCyclistPreContractStartNews 0x48d990`（call 0x4708fb）、`ProcyclistPreContractBuild 0x492c00`（0x4708f3）、`ProcyclistPreContractMonthTurn 0x495920`（0x470905 / 0x470966）；`Build` 再在 0x493cd8 调 `ProcyclistPreContractTeamInterest 0x4948a0`；`Contract::DayTurn 0x2cf200` → `SendCareerPreContractVariationMail 0x2e40d0`。
   - 接受报价：`Contract::OfferAcceptedByCyclist 0x2d2090` → `RegSignal_GetCurrentDateYMD::Fire`、`GM2_News::Send 0x251fe0`、`SetParam 0x251e20`（另有同名异址 0xc6c60）。
   - 主将诉求反馈：`LeaderRequests::SendMetConditionsDuringSeasonNews 0x35d580` → `GM2_News::Send 0x251fe0`（call 0x35e0ba）、`SetParam 0x251e20`；`GAM_procyclist_data.value` 参数 14/15/16 控去重。
   - 续约身份与球队积分：`Contract::GetInterestEvaluationWithReason_Team` → `ComputeTeamPoints 0x2df000` → `IsRenewal 0x2ddab0`；`GetContractFidelity`、`GetContractPreferencePreset`。
   - 拒绝冷却：`Contract::InterSeason` → `DecreaseRefusalCooldown 0x2d1550`（call 0x2d7d2b）。
   - 升级：`Training::NewLevelTest` → `ComputeProgressionLevel 0x45d7d0`（call 0x45cf88）；`NewLevelTest` 内有 `DBS_CColumn::SetFloatData`（0x45ce36）、`iAdd`。
   - 训练计划：`CFitnessProfile_ProCyclist::ComputeTrainingProgram` → `CProCyclistTrainingData::SetBlock` → `CDateYMD::GetWeekNumber`。
   - 士气：5 个 `PRG_00xx` 原生触发器 + 多个调用点 → `GameProcess_Moral::InsertImpactMoral 0x370500` → `CheckMaxImpact`、`CMoralCyclist::Disable`。
   - 读档：`GM2_CGameProcess_Satisfaction::NotifyLoadGame 0x3ced60`（偏移 24/25/32 复合写入）；`Satisfaction::EndStage`、`RaceInscription` 各带查询条件链。
3. **数据库访问套路**：每篇都标出 `DBS_CAccessor::AddJoin/Access/GetRow/iGet/iSet/DeleteRow/DeleteNow/DeleteAllRows/IsKey`、`DBS_CColumn::SetIntData/SetFloatData/GetIntData`、`DBS_CQuery::CreateCondition/Execute`、`DBS_CCondition::AddCondition` 的调用点；高频偏移反复出现——`+1596`、`+4192`、`+25` 字节标志、`+32` 有符号比较，说明源码层是同一套记录结构。
4. **别名陷阱**：`GM2_News::SetParam` 有 0x251e20 / 0xc6c60 两址；`CEvent::NewEvent` 有 0x4c11c0 / 0x4c0e60；`GM2_CGameProcess_Scout::InitScoutKnwl` 有 0x3d2510 / 0x3d2750（且前者调用后者）；`CFitnessProfile_OneOff::NotifyRaceEnergySpent` 与 `CFitnessProfile::NotifyRaceEnergySpent` 同名异址。调用按名字反查时会被这些坑到。

## 三、45 路逐路盘点

| 路 | 篇 | 主题（首篇 → 末篇） | 最硬的落点 |
|---|---:|---|---|
| N01 | 23 | 续约身份/球队积分 → 赛季车队排名关联查询 | `ComputeTeamRankings 0x3a6da0`；`vecStartingYearTeamRanking 0x447c00` → 4×`fGetTeamEvalByRiderType`（3/4/5/6） |
| N02 | 46 | 个人模式合同事件/界面入口 → 生涯阻塞消息 | `ProcyclistContractEventState 0x496610`（来源 `BotActor_ProCyclist::Tick`、`Transfer::EndStage`）；`ResolveBlockingNews 0xb5da0` → `BotActor::SendBotControlMessage`（ClickOkButton 参数） |
| N03 | 20 | 谈判接受/新闻投递 → `GM2_News::Send` 内部写入 | `OfferAcceptedByCyclist 0x2d2090`（24 调用点）；`Send 0x251fe0` 两处 `[rbx+1596]` 写入（0x252a63/0x252b43） |
| N04 | 35 | 工资要求/薪资分档 → 队内排名评估 | `ComputeWage 0x4e3a60`（8 个调用方）；`GetCyclistRank 0x4d9210`；`ComputeEvalRankingInTeam 0x35c840` |
| N05 | 40 | 合同年限/到期 → 年度体能初始化 | `GM2_CGameProcess_Fitness::InitYear 0x1f8350`（偏移 24/25 检查、`[r12+48]=1`） |
| N06 | 37 | 签约角色/角色评估 → 名单状态写入 | `MakeRoster 0x3af320`、`MakeRosterRace3 0x3b1330`、`MakeRosterClassic3 0x3b20e0`；`AITFindTeamTactics`、`FindTeamTacticRoles`（21 处调 `UpdateRoleFromTacticUsingPower`） |
| N07 | 26 | 车队兴趣评估 → 满意度读档 | `Satisfaction::NotifyLoadGame`（8 写入、偏移 24 的 16 位写覆盖 24–25）；`RaceInscription` → `BuildRaceEval`（0x3ce7b8） |
| N08 | 27 | 转会生效/车队历史 | `LibValidateProcyclistContract 0xdd240` → `OfficializeProcyclistTransfer 0x2d6050`（call 0xde308）；`AddCyclistToHistory 0x44b600`（`DeleteAllRows` 后重建） |
| N09 | 30 | 合同激活/旧合同清理 → 年度初始化 | `Fitness::InitYear`、`FinanceInterSeason`、`StaffInterSeason`（0x4b2dc3 / 0x4b2df7 / 0x4b2e42） |
| N10 | 70 | 预合同逐月变化与通知 → 日历邮件/日志 | 见上（`MonthTurn 0x470790` 链）；`Journal::BuildJournal 0x34c360` → `ComputeRacePresentation 0x350fd0`、`GetQueenStageInfo 0x34fbc0` |
| N11 | 23 | 合同忠诚/拒绝冷却 → 赞助目标跨赛季 | `DecreaseRefusalCooldown 0x2d1550`；`SponsorsInterSeason 0x4012d0`、`ManagerSatisfaction::InterSeason 0x35f0c0` |
| N12 | 26 | 转会验证/人数限制 → 赛段准备边界 | `LibGameManager_TransferValidation` → `TransferValidation`（call 0xe5382）；`MakeNationalTeamsRacesRoster 0x3b3e50` |
| N13 | 49 | 预算/赞助预算 → 赛事奖金 | `CTeamSponsor::iGetSponsorBudget`；`FinanceYearTurn`、`ComputeRacePrizes`、月薪两组 |
| N14 | 39 | 青年队续约/选秀 → 青年车手记录 | `GenerateNewGens`、`RemoveOldRookies 0x4a7630`、`InitLimitCharac` → `GetProgressionSlopeZone 0x4e0a60` |
| N15 | 39 | 退役/年度退役 → AI 阵容 | `ProceedRetirements` → `DeleteAllRows/DeleteNow/iSetAllRows`；`MakeAIRoster 0x3c6300` |
| N16 | 40 | 候选筛选/AI 意向 → 赛季 AI 阵容 | `AIDraft`（选秀可用车手 + 意向球队）；`BuildCyclingPlanningGroup 0x3b6cc0`；`AutoFixRoster` → `RemoveCyclist` |
| N17 | 35 | 训练年度初始化 → 训练阶段 | `Training::InitYear`；`ComputeTrainingProgram → SetBlock → GetWeekNumber`；`TrainingStages::Init 0x465e60` |
| N18 | 27 | 经验奖励/升级 → 升级进展判定 | `NewLevelTest 0x45ca60 → ComputeProgressionLevel 0x45d7d0`；`fGetLevelUpTypeRiderRatio → TypeRiderIdToTimeSlot`；`CanProgressOnLevelUp` |
| N19 | 39 | 潜力初始化/属性进步 | `GetProgressionValue`（`xmm6` 写入 `[rsi]`、`[rbx]`、`[rbx+16]`）；`YoungPotentialEvolution` |
| N20 | 36 | 疲劳累积/恢复 | `BashFatigue 0x20ab40`（3 处 `comiss`/`jbe`）；`fGetStageFatigueCost`；`PreStage → GetFitnessProfile` |
| N21 | 38 | 伤病创建/恢复 | `ManageInjury 0x33c090`；`SetCyclistInjury → SetIntData`；`RemoveCyclistInjury → DeleteRow`；`CreateInRaceInjury` |
| N22 | 40 | 状态变化/赛季目标 | `CFitnessProfile_Career::PeakUpdate → IsInPeakPreparation`；`lstGetCyclistRaceObjective → lstGetCyclistProgram`；`iAddObjective` |
| N23 | 36 | 角色评价/排名 | `GetRoleEvaluation`；`Ranking::UpdateRankings`、`AddVictory`、`GetListTTTStages`（22 调用点） |
| N24 | 32 | 领袖类型/战术规则/世界排名领袖 | `AIFindTactics → AITFindTeamTactics`（call 0x649e38）；`FindTacticRoles → FindTeamTacticRoles`（0x63c8fb）；`ComputeLeadersForCiblage 0x1d33e0` |
| N25 | 8 | 比赛能量循环/补给 | `RaceOneLoopPhysio → OneLoopEnergyValues`；`GetEnergyRatioWithFreshness`；`ComputeMaxPowerToSaveEnergy`；`NotifyRaceEnergySpent`（`[rax+25]`/`[rax+32]`） |
| N26 | 54 | 国家队预选 | `NationalTeamRacePreSelectOneTeam 0x37c7f0`；`NationalTeamChoice 0x37bb30`（10 调用点）；`iGetMaxCyclistFinalSelection 0x37fd30` |
| N27 | 48 | 比赛报名/邀请 → 赛段结束财务 | `SubscribeTeams → RegSignal_SetInvitationState::Fire`；`ResolveInvitationDemands`（7+8 调用点）；`EndStageTurn → RegSignal_ProceedFinancialOperation::Fire`（列 4611 候选） |
| N28 | 32 | 赛段结算/分类统计 | `ClassificationEndStage 0x280d30 → UpdateClassifications 0x283aa0`；`StoreClassification → SortStageClassification 0x280b90`；`CleanUpTimeValue 0x2848d0` |
| N29 | 40 | 积分/赛季排名 | `Ranking::Init → ComputeCountryPoints`；`CreateClassificationRowsForStage 0x27b6a0` |
| N30 | 45 | 球探观察/知识等级 | `InitScoutKnwl`（双 RVA 互调）；`m_fnConsoleAction` 内置 `setAll`/`getTier` 字符比较，`getTier` 取 1–5 → `GetKnowledgeTierThreshold`，列 2957 候选 |
| N31 | 39 | 赞助目标/合同事件 | `GenerateObjectiveRace 0x423a80`；`iGetConfidenceObjectiveRace → iGetObjectiveRacePts`（0x427926）；`UpdateConfidenceObjectiveSeason → SetIntData`（0x42995d）；`SendSponsorObjectiveBlockingNews → GM2_News::Send` |
| N32 | 42 | 时间推进/跨日事件 | `LibGameManager_DayTurn 0xcce00`；`CalendarDayTurn → CalendarManager::DayTurn`；`SponsorsDayTurn` 四处日期调用；`StarOfTheYear::DayTurn 0x434660` |
| N33 | 33 | 技能购买/技能等级 | `SkillTree_BuySkill → fAdd + SendSynchronization`；`InitSkills`（20 字节等距重复布局）；`InitProcyclistCalendarPoint → GetSkillLevel` |
| N34 | 36 | 士气影响 | 5 个 PRG 触发器 → `InsertImpactMoral 0x370500` → `CheckMaxImpact` / `CMoralCyclist::Disable` / `GetWeekNumber` |
| N35 | 46 | 比赛日感受/RDC | `iGetRDCPoolValue`（4 档池 + 位提取 + 边界）；`ComputeMotivation_CheckInRace → ComputeMotivation`；`GetAverageMoraleInBusForRole` |
| N36 | 28 | 装备研发 | `EquipmentsPreraceInit → ComputeScoringFunctor`；`EquipmentsDayTurn → LaunchAIResearchs / UpdateResearchs`；`ScoringMountain 0x314220` |
| N37 | 36 | 赛历 | `CalendarReset → BuildRaceScope → UCI_rules::GetVectorRaceClassFromCategory`；`AllowRaceforU23 → GetSubscribeRule`；`CleanUselessDatabaseData 0x25ccf0` |
| N38 | 35 | 训练营 | `TrainingStages::DayTurn → CharacBonus_Dayturn → Fitness::SetCaracValue → cCaracProfile::SetCarac`；`CancelStage`、`FinishStage`/`GetStageDuree` |
| N39 | 46 | 经理满意度/目标 | `SynchronizeObjectiveData`（IsKey/AddRow/SetIntData）、`SynchronizeBonusData`；`GetNoTTObjectiveLocId`；`EvaluateObjectives`（常量 1.5） |
| N40 | 49 | 青年车手生成/潜力 | `GenerateNewGens 0x4ab2e0`（常量 4/5/6/7 连续比较）、`UpdateTrainingStructure 0x4a9b40`、`FallbackTooManyCyclist`、`InitFavoriteRaces` |
| N41 | 48 | 主将队友诉求/新闻 | `CheckTeammateRequestNews → lstGetCyclistRaceObjective`、`SendSeasonStartNews → GM2_News::Send`、`SendMetConditionsDuringSeasonNews → Send/SetParam`（0x35e0ba） |
| N42 | 32 | 人气等级 | `UpdateCyclingPopularity 0x28fbd0`（`cmp ebx,edi` + `jle` 共同目标 0x29013e；`[rax+16]` 字节清零 0x2903ee）；`EndStage → AddKnwl` |
| N43 | 41 | 教练分配/关系 | `ChangeTrainerRole`、`FindCoachRelation`（→ `AddCondition`+`Execute` 间距 14 字节）、`RemoveDeprecatedTrainingLinks`、`UpdateRiderRelations 0x451530`（边界 8/12/13/17/18，阈值 50） |
| N44 | 29 | 模拟比赛/赛前准备 | `SimulatorEngine::PrepareStage 0x3e7f70` / `PrepareRace` → `RegSignal_GetRaceCyclistByTeam::Fire`（0x3e9476）；`SetFavorisForStage`；`CFitnessProfile_OneOff::NotifyRaceEnergySpent` |
| N45 | 55 | 车手培养投入 | `NewInvestmentCyclist 0x345f40`（偏移 1596/4192 写、索引 8 上界）；`AIInvestment → vecGetTeamInvestmentType`；`ComputeInvestmentCyclistIA → GetBestRiderType` |

## 四、N 与 M 的关系：互补但不重叠用途

| | N 批（旧法） | M 批（新法） |
|---|---|---|
| 输出 | 符号/RVA + 调用边 + 控制流片段 | 同一函数对应的 **EXT 编号、参数个数、参数寄存器顺序** + 可达性判定 |
| 能直接进 VM Mod？ | **不能**（无 EXT 映射） | 能（有 EXT 映射即可试） |
| 强项 | 知道「游戏自己怎么写、谁调谁、写哪一列」 | 知道「VM 脚本有没有对应入口、几个参数」 |
| 覆盖率 | 1411 符号 / 1397 RVA，45 路全有报告 | 2455 篇，400+ EXT，8 路无 EXT 映射 |

**交叉价值**：374 个符号两批都出现。对同一函数，N 给原生调用图和寄存器参数顺序，M 给 EXT 编号和参数个数 —— 这正是"EXT 参数顺序对不对"最缺的一环（M 的「未解决」里最常见的一句就是"字典没给参数名/压栈顺序"）。N 批的寄存器顺序（如 N01-0023 里 `fGetTeamEvalByRiderType` 的 rcx/edx/xmm0）可以直接拿来校 EXT 的调用约定。

M 里 8 路没有 EXT 映射，N 批对应的取证：

| M 无 EXT 路 | N 批对应取证 |
|---|---|
| M07 摔车 | N 批无直接对应（N21 只有伤病/健康问题） |
| M15 车队管理 | N08 车队历史、N13 预算、N45 培养投入 |
| M22 潜力 | N19 潜力初始化/进步、N40 潜力成长 |
| M25 青训 | N14 选秀/青年队、N40 生成 |
| M26 升级 | N18 经验/升级、N17 训练 |
| M28 主将诉求 | N41 主将诉求/新闻、N23 角色评价 |
| M40 事件 | N02 `GameProcess_Event`、N05 `CEvent`/`Event::InitYear`、N32 跨日事件 |
| M42 转会 AI | N16 AI 意向名单/选秀、N45 AI 投入、N14 选秀 |

## 五、对 nego-mod（续约/解约/谈判 Mod）的可用点

1. **现成的"系统该发什么邮件"模板**：`SendProCyclistPreContractStartNews 0x48d990`、`SendCareerPreContractVariationMail 0x2e40d0`、`OfferAcceptedByCyclist 0x2d2090`（→ `GM2_News::Send 0x251fe0` + `SetParam 0x251e20`）、`SendMetConditionsDuringSeasonNews 0x35d580`（call 0x35e0ba，去重参数 14/15/16）。nego-mod 现在是自己拼 `CUSTOMNEWS`，要升级成原生参数邮件（头像/金额/链接参数），这些函数就是参数顺序与消息类型的现成范本。
2. **原生"拒绝冷却"机制**：`Contract::InterSeason → DecreaseRefusalCooldown 0x2d1550`（call 0x2d7d2b）——这是 AI 拒谈后冷却的递减点；nego-mod 若要做"谈崩后有代价"，先得确认哪条路径在涨冷却、涨多少（N11 只追到递减侧）。
3. **读档同步点对照**：`Satisfaction::NotifyLoadGame 0x3ced60` 与 nego-mod 的 `0x1F9699 PrepareLoadGame` 同属"读档逐子系统点亮"那一批。N07 把偏移 24/25/32 的写入顺序给全了，可用来判断 nego-mod 在后处理里改满意度/士气字段是否会被原版回写覆盖。
4. **续约身份判定链**：`IsRenewal 0x2ddab0`、`ComputeTeamPoints 0x2df000`、`GetContractFidelity`、`GetContractPreferencePreset`——nego-mod 现在自己判定"是否续约对象"，这套原生符号可以拿来核对语义是否一致。
5. **不要指望**：N 批没有任何"VM 能调用它"的证据（只有 12 篇提过 VM，全部是"存在同名 EXT，但参数顺序未知"）。要进 Mod 必须回 M 的 EXT 表，N 只负责"这个原生函数到底怎么算"。

## 六、结论

- N 批不是"没价值"，但价值形态和 M 不同：**它是一本原生地址与调用图词典，不是 VM 施工图**。45 路全部有内容，1397 个函数地址，13.2 MB 原始文本压成 1.36 MB 可检索摘录。
- 它最大的用处有三个：**校 EXT 参数约定**（374 个重合符号）、**补 M 8 路无 EXT 的原生底**、**给消息/财务/训练/士气/技能这些链提供调用顺序**。
- 两批合起来才是完整的：N 给"游戏内部怎么算"，M 给"脚本层能不能调用、几个参数"，nego-mod 给"实机里能跑的那个 pak"。缺哪一块都只能用猜。
