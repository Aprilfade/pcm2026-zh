# V-index · VM 外部函数汇表

[总汇总](../RESEARCH_DIGEST_ALL.md) · [对照](BASELINES.md) · [桥接](BRIDGES.md) · [小结](#summary)

3 个文件，3 份独立内容。结论区明确标记：[直接] 0，[强推断] 0，[假设] 0，[未解决] 0。粗体 L 是原始文件物理行号；引文内部的 L 和地址沿用作者编号。未标级内容不自动加级。

<a id="p-c578607bedcaea"></a>

### EXT-20 | 静态调用汇表 | 结论条目

`V/EXT-20.md` · 总表 · 26 行 · SHA-256 `2f91bd70db7b324032637f7c73487a8c478a8295b66bce169f5e845f99b4806c`

- **L1** # PCM.cxe 静态调用表（20 项）
- **L3** 仅列代表点的压栈先后。ip 相对代码段，完整点位见 V编号/facts*.md。
- **L5** | EXT | 调用点数 | 参数顺序(推) | 类型(推) | 典型上下文 | 可信度 |
- **L6** |---|---|---|---|---|---|
- **L7** | 239 Join_iGet | 2557 | 调用返回候选 → pushglobal[643] → pushframe[3] | 未知 → 槽位tag4 → 槽位tag4 | HUD_Race_DatabaseSync ip=0x16925 | 压栈已对齐 |
- **L8** | 1494 IRC_GetCyclistCanAttack | 1 | 取值候选 | 未知 | RoadOrderPanel_Loop ip=0x2d6ce | 压栈已对齐 |
- **L9** | 246 Join_iSet | 390 | 调用返回候选 → pushglobal[641] → push常量(整数) → push常量(整数) | 未知 → 槽位tag4 → 整数 → 整数 | CMConstructor ip=0x897c2 | 压栈已对齐 |
- **L10** | 1503 IRC_GetRelayDuration | 2 | 取值候选 | 未知 | TTTRiderPanel_Loop ip=0x42034 | 压栈已对齐 |
- **L11** | 1504 IRC_SetRelayDuration | 1 | 未对齐 未知 | 未知 | TTRiderPanelManager_GiveOrder ip=0x3d9c8 | 仍缺 2 项 |
- **L12** | 1529 IRC_HasRoleRelayer | 1 | pushframe[3] | 槽位tag4 | BreakawayCyclistStatus_SetValue ip=0x629aa | 压栈已对齐 |
- **L13** | 1528 IRC_GetCollaborationExplanation | 2 | 取值候选 → pushframe[2] | 未知 → 槽位tag4 | RoadIndirectOrderPanel_UpdateOrders ip=0x31dce | 压栈已对齐 |
- **L14** | 792 IRS_GetAiPlus_CyclistPowerSnapshot | 1 | 取值候选 → pushframe[0] | 未知 → 槽位tag4 | AIPlus_Content_UpdateCyclist ip=0x47c994 | 压栈已对齐 |
- **L15** | 1433 IRC_IsBreakaway | 3 | pushframe[3] | 槽位tag4 | StageProfile_OnRefreshPeloton ip=0x16f85a | 压栈已对齐 |
- **L16** | 856 GetSatisfaction | 1 | pushframe[4] | 槽位tag4 | CustomFieldStatisfaction_Select ip=0xd981f | 压栈已对齐 |
- **L17** | 1050 GameManager_NationalTeamRaceSelect | 1 | pushframe[4] → pushframe[3] → pushframe[5] | 槽位tag4 → 槽位tag4 → 槽位tag4 | Main_Page_SelectNatTeam_OnDialBoxReturn ip=0x2e964a | 压栈已对齐 |
- **L18** | 1051 GameManager_NationalTeamRaceValidate | 2 | 未对齐 pushframe[10] → pushframe[12] → 零比较 | 槽位tag4 → 槽位tag4 → 布尔候选 | DashBoardNewsExtended_OnValidateButtonClick ip=0x3170d9 | 仍缺 1 项归属（超出） |
- **L19** | 221 Join_GetNumRows | 451 | 调用返回候选 | 未知 | HUD_Race_DatabaseSync ip=0x1686a | 压栈已对齐 |
- **L20** | 962 GameManager_ChangeInvitationState | 5 | pushframe[6] → 取值候选 → pushglobal[7979] | 槽位tag4 → 未知 → 槽位tag4 | CustomFieldCheckBoxCalendar_Click ip=0xd77d2 | 压栈已对齐 |
- **L21** | 1493 IRC_GetCyclistCanFollowSprinter | 1 | 未对齐 调用返回候选 → 零比较 → 取值候选 | 未知 → 布尔候选 → 未知 | RoadIndirectOrderPanel_UpdateOrders ip=0x31f89 | 仍缺 2 项归属（超出） |
- **L22** | 1526 IRC_IsAttackingCyclist | 1 | 取值候选 | 未知 | RoadIndirectOrderPanel_UpdateOrders ip=0x321d1 | 压栈已对齐 |
- **L23** | 1533 IRC_IsCyclistAtMaxPowerWanted | 1 | pushframe[0] | 槽位tag4 | ActionPictos_UpdateCyclist ip=0x51255 | 压栈已对齐 |
- **L24** | 233 Join_GetRow | 222 | 调用返回候选 → pushframe[2] → pushglobal[643] → pushglobal[642] | 未知 → 槽位tag4 → 槽位tag4 → 槽位tag4 | Viewport_InitCyclistInfo ip=0x1a939 | 压栈已对齐 |
- **L25** | 1424 IRC_GetGroupFromCyclistIndex | 29 | 取值候选 | 未知 | Viewport_GoToNextGroup ip=0x1a63b | 压栈已对齐 |
- **L26** | 1045 GameManager_IsNationalTeamsRaces | 6 | 调用返回候选 | 未知 | InfoBar_OnSetCyclist ip=0x54eaf | 压栈已对齐 |

<a id="p-59f12777aaef2d"></a>

### EXT-60 | 静态调用汇表 | 结论条目

`V/EXT-60.md` · 总表 · 66 行 · SHA-256 `62437d7bf0ff6d02df309b63376a2c11fc32096234a18ecc33286272204e5e89`

- **L1** # PCM.cxe 静态调用表（60 项）
- **L3** 仅列代表点的压栈先后。ip 相对代码段，完整点位见 V编号/facts*.md。
- **L5** | EXT | 调用点数 | 参数顺序(推) | 类型(推) | 典型上下文 | 可信度 |
- **L6** |---|---|---|---|---|---|
- **L7** | 239 Join_iGet | 2557 | 调用返回候选 → pushglobal[643] → pushframe[3] | 未知 → 槽位tag4 → 槽位tag4 | HUD_Race_DatabaseSync ip=0x16925 | 压栈已对齐 |
- **L8** | 1494 IRC_GetCyclistCanAttack | 1 | 取值候选 | 未知 | RoadOrderPanel_Loop ip=0x2d6ce | 压栈已对齐 |
- **L9** | 246 Join_iSet | 390 | 调用返回候选 → pushglobal[641] → push常量(整数) → push常量(整数) | 未知 → 槽位tag4 → 整数 → 整数 | CMConstructor ip=0x897c2 | 压栈已对齐 |
- **L10** | 1503 IRC_GetRelayDuration | 2 | 取值候选 | 未知 | TTTRiderPanel_Loop ip=0x42034 | 压栈已对齐 |
- **L11** | 1504 IRC_SetRelayDuration | 1 | 未对齐 未知 | 未知 | TTRiderPanelManager_GiveOrder ip=0x3d9c8 | 仍缺 2 项 |
- **L12** | 1529 IRC_HasRoleRelayer | 1 | pushframe[3] | 槽位tag4 | BreakawayCyclistStatus_SetValue ip=0x629aa | 压栈已对齐 |
- **L13** | 1528 IRC_GetCollaborationExplanation | 2 | 取值候选 → pushframe[2] | 未知 → 槽位tag4 | RoadIndirectOrderPanel_UpdateOrders ip=0x31dce | 压栈已对齐 |
- **L14** | 792 IRS_GetAiPlus_CyclistPowerSnapshot | 1 | 取值候选 → pushframe[0] | 未知 → 槽位tag4 | AIPlus_Content_UpdateCyclist ip=0x47c994 | 压栈已对齐 |
- **L15** | 1433 IRC_IsBreakaway | 3 | pushframe[3] | 槽位tag4 | StageProfile_OnRefreshPeloton ip=0x16f85a | 压栈已对齐 |
- **L16** | 856 GetSatisfaction | 1 | pushframe[4] | 槽位tag4 | CustomFieldStatisfaction_Select ip=0xd981f | 压栈已对齐 |
- **L17** | 1050 GameManager_NationalTeamRaceSelect | 1 | pushframe[4] → pushframe[3] → pushframe[5] | 槽位tag4 → 槽位tag4 → 槽位tag4 | Main_Page_SelectNatTeam_OnDialBoxReturn ip=0x2e964a | 压栈已对齐 |
- **L18** | 1051 GameManager_NationalTeamRaceValidate | 2 | 未对齐 pushframe[10] → pushframe[12] → 零比较 | 槽位tag4 → 槽位tag4 → 布尔候选 | DashBoardNewsExtended_OnValidateButtonClick ip=0x3170d9 | 仍缺 1 项归属（超出） |
- **L19** | 221 Join_GetNumRows | 451 | 调用返回候选 | 未知 | HUD_Race_DatabaseSync ip=0x1686a | 压栈已对齐 |
- **L20** | 962 GameManager_ChangeInvitationState | 5 | pushframe[6] → 取值候选 → pushglobal[7979] | 槽位tag4 → 未知 → 槽位tag4 | CustomFieldCheckBoxCalendar_Click ip=0xd77d2 | 压栈已对齐 |
- **L21** | 1493 IRC_GetCyclistCanFollowSprinter | 1 | 未对齐 调用返回候选 → 零比较 → 取值候选 | 未知 → 布尔候选 → 未知 | RoadIndirectOrderPanel_UpdateOrders ip=0x31f89 | 仍缺 2 项归属（超出） |
- **L22** | 1526 IRC_IsAttackingCyclist | 1 | 取值候选 | 未知 | RoadIndirectOrderPanel_UpdateOrders ip=0x321d1 | 压栈已对齐 |
- **L23** | 1533 IRC_IsCyclistAtMaxPowerWanted | 1 | pushframe[0] | 槽位tag4 | ActionPictos_UpdateCyclist ip=0x51255 | 压栈已对齐 |
- **L24** | 233 Join_GetRow | 222 | 调用返回候选 → pushframe[2] → pushglobal[643] → pushglobal[642] | 未知 → 槽位tag4 → 槽位tag4 → 槽位tag4 | Viewport_InitCyclistInfo ip=0x1a939 | 压栈已对齐 |
- **L25** | 1424 IRC_GetGroupFromCyclistIndex | 29 | 取值候选 | 未知 | Viewport_GoToNextGroup ip=0x1a63b | 压栈已对齐 |
- **L26** | 1045 GameManager_IsNationalTeamsRaces | 6 | 调用返回候选 | 未知 | InfoBar_OnSetCyclist ip=0x54eaf | 压栈已对齐 |
- **L27** | 282 Query_Execute | 349 | pushframe[7] | 槽位tag4 | New_Inrace_Info_Popup_ProfilePanel ip=0x6cb98 | 压栈已对齐 |
- **L28** | 1590 IRC_SetCyclistEffort | 4 | 取值候选 → pushframe[1] | 未知 → 槽位tag4 | RoadRiderPanelManager_GiveOrder ip=0x228f6 | 压栈已对齐 |
- **L29** | 1073 GameManager_GetObjectiveSuccessRank | 2 | pushframe[20] | 槽位tag4 | SponsorGeneral_OnUpdateRaceObjectives ip=0x2c14a8 | 压栈已对齐 |
- **L30** | 1499 IRC_GetCyclistAttackEffort | 1 | 取值候选 | 未知 | RoadOrderPanel_UpdateCyclist ip=0x2cc82 | 压栈已对齐 |
- **L31** | 1315 GameManager_NewInvestmentCyclist | 4 | 取值候选 → 取值候选 | 未知 → 未知 | Assistant_MaterialInvestment_DialogResult_OnClickId ip=0x105ece | 压栈已对齐 |
- **L32** | 1421 IRC_GetNbGroups | 6 | 无参 | 无参 | Viewport_GoToNextGroup ip=0x1a5b7 | 压栈已对齐 |
- **L33** | 1523 IRC_GetCyclistTTState | 2 | 未对齐 pushframe[1] → pushstr[2364] → 取值候选 | 槽位tag4 → 字符串 → 未知 | ITTRiderPanel_Loop ip=0x3f8a7 | 仍缺 2 项归属（超出） |
- **L34** | 1323 GameManager_GetTeamInvestmentType | 1 | pushframe[5] → 取值候选 | 槽位tag4 → 未知 | NewAssistant_MaterialInvestment_DialogImportance ip=0x101d7d | 压栈已对齐 |
- **L35** | 1430 IRC_GetNbCyclistsInGroup | 9 | pushframe[0] | 槽位tag4 | GroupPanel_UpdateGroup ip=0x39435 | 压栈已对齐 |
- **L36** | 1508 IRC_GetCyclistEnergy | 3 | pushframe[0] | 槽位tag4 | AIPlus_Box_Energybar_Update ip=0xecdd | 压栈已对齐 |
- **L37** | 276 Operator_iAddCondition | 1040 | pushframe[5] → pushframe[2] → pushglobal[657] → pushframe[3] | 槽位tag4 → 槽位tag4 → 槽位tag4 → 槽位tag4 | Operator_AddConditionNationalTeamRace ip=0x8bb7a | 压栈已对齐 |
- **L38** | 752 CyclistIsRelayerAndHasRoleToShow | 1 | 取值候选 | 未知 | GetCyclistTypeDebugColor ip=0x48313 | 压栈已对齐 |
- **L39** | 1546 IRC_GetRiderPositionInGroup | 1 | 取值候选 | 未知 | RiderPelotonPosition_RefreshDisplay ip=0x4edd2 | 压栈已对齐 |
- **L40** | 915 GameManager_DayTurn | 1 | pushglobal[632] | 槽位tag4 | System_CM5_OnDayTurn ip=0x21af1d | 压栈已对齐 |
- **L41** | 1104 GameManager_iGetObjectiveRacePts | 3 | 调用返回候选 | 未知 | SponsorObjectiveTab_iGetTotalPoints ip=0x2ae351 | 压栈已对齐 |
- **L42** | 1498 IRC_GetCyclistEffort | 4 | 取值候选 | 未知 | RoadOrderPanel_UpdateCyclist ip=0x2ccab | 压栈已对齐 |
- **L43** | 214 DB_GetNumRows | 2 | 取值候选 → pushglobal[1132] | 未知 → 槽位tag4 | DashBoardNews_OnRefresh ip=0x312068 | 压栈已对齐 |
- **L44** | 753 CyclistIsAttackingAndHasRoleToShow | 1 | 取值候选 | 未知 | GetCyclistTypeDebugColor ip=0x48239 | 压栈已对齐 |
- **L45** | 757 DebugAIForceWatchedCyclistAttack | 1 | pushframe[0] | 槽位tag4 | I_DebugAIAttack ip=0x2029c5 | 压栈已对齐 |
- **L46** | 955 GameManager_InviteTeams | 3 | pushglobal[7564] → pushglobal[632] → pushglobal[632] | 槽位tag4 → 槽位tag4 → 槽位tag4 | ChooseTeamOneOff_Init ip=0x27edb1 | 压栈已对齐 |
- **L47** | 1157 GiveTacticalOrder | 1 | 未对齐 调用返回候选 | 未知 | StrategyPlayer_OnClickId ip=0x467652 | 仍缺 2 项 |
- **L48** | 1522 IRC_GetTargetedRiderIndex | 2 | 取值候选 → pushglobal[71] | 未知 → 槽位tag4 | UpdateTrainCyclistTarget ip=0x1f6c2 | 压栈已对齐 |
- **L49** | 1306 GameManager_ComputeTrainingProgram | 1 | 无参 | 无参 | ProCyclist_Training_OnClickId ip=0x41c3d8 | 压栈已对齐 |
- **L50** | 1307 GameManager_ClearTrainingProgram | 1 | 无参 | 无参 | ProCyclist_Training_OnClickId ip=0x41c448 | 压栈已对齐 |
- **L51** | 1429 IRC_GetGroupTimeTotalDelay | 9 | pushframe[0] | 槽位tag4 | GroupPanel_UpdateGroup ip=0x3948e | 压栈已对齐 |
- **L52** | 209 DB_DeleteRow | 7 | pushglobal[10974] → pushglobal[1132] → pushglobal[642] → pushframe[0] | 槽位tag4 → 槽位tag4 → 槽位tag4 → 槽位tag4 | DeleteNewsWithTags ip=0xa3505 | 压栈已对齐 |
- **L53** | 1141 GameManager_NotifyLoadGame | 5 | 无参 | 无参 | GameManager_FireDoAction ip=0x8841e | 压栈已对齐 |
- **L54** | 1205 GetFitnessPeakValues | 2 | pushframe[3] → pushframe[0] | 槽位tag4 → 槽位tag4 | PeakDetails_SetCyclistID ip=0x1420a6 | 压栈已对齐 |
- **L55** | 1247 DateYMD_GetWeekNumber | 27 | 调用返回候选 | 未知 | bCanFireScout ip=0x293973 | 压栈已对齐 |
- **L56** | 1368 IRC_GetMyProCyclistTrainLeaderIndex | 1 | 未对齐 零比较 → 取值候选 | 布尔候选 → 未知 | RoadOrderPanel_Init ip=0x2c589 | 仍缺 2 项归属（超出） |
- **L57** | 1125 GameManager_GetTrainingCampCost | 4 | pushframe[0] → pushglobal[632] | 槽位tag4 → 槽位tag4 | GetTrainingCampCost ip=0x962a6 | 压栈已对齐 |
- **L58** | 1540 IRC_IsStrategicGroupLeader | 5 | pushframe[7] | 槽位tag4 | RoadRiderPanelManager_Loop ip=0x1e212 | 压栈已对齐 |
- **L59** | 1134 GameManager_GetMaxTeamForRace | 2 | 调用返回候选 | 未知 | NewListTeam ip=0x278ac6 | 压栈已对齐 |
- **L60** | 1150 GameManager_GetRationalDayFeeling | 1 | 调用返回候选 | 未知 | NewDialbox_ProcyclistInscriptionSkillUse ip=0x252072 | 压栈已对齐 |
- **L61** | 1535 IRC_IsInProCyclistStrategicGroup | 2 | pushframe[1] | 槽位tag4 | RoadRiderPanelManagerCommon_GetControlState ip=0x23b47 | 压栈已对齐 |
- **L62** | 84 fclamp | 19 | pushframe[3] → push常量(浮点) → push常量(浮点) | 槽位tag4 → 浮点 → 浮点 | MoveCyclistPosX ip=0xadd16 | 压栈已对齐 |
- **L63** | 1158 GiveOrderToTeamMates | 1 | 未对齐 调用返回候选 | 未知 | StrategyPlayer_CopyLeaderTactics ip=0x469631 | 仍缺 2 项 |
- **L64** | 1206 GetCyclistAllPeakCoeffs | 2 | pushframe[4] → pushframe[0] | 槽位tag4 → 槽位tag4 | PeakDetails_SetCyclistID ip=0x1420c5 | 压栈已对齐 |
- **L65** | 1287 GameManager_Moral_iGetCyclistMoral | 1 | 未对齐 调用返回候选 → pushglobal[641] → pushframe[23] → pushframe[12] | 未知 → 槽位tag4 → 槽位tag4 → 槽位tag4 | Effectif_Info_GetInfoCyclist ip=0x2e4fab | 仍缺 3 项归属（超出） |
- **L66** | 1591 IRC_SetCyclistFutureEffort | 4 | 取值候选 → pushframe[1] | 未知 → 槽位tag4 | RoadRiderPanelManager_GiveOrder ip=0x228c1 | 压栈已对齐 |

<a id="p-fc01aaabaaf7e9"></a>

### EXT-295 | 静态调用汇表 | 结论条目

`V/EXT-295.md` · 总表 · 301 行 · SHA-256 `9eddb641d00a5565da876351b8a77f657cf944b313c02fb8f6b78638f1d8a3e8`

- **L1** # PCM.cxe 静态调用表（295 项）
- **L3** 仅列代表点的压栈先后。ip 相对代码段，完整点位见 V编号/facts*.md。
- **L5** | EXT | 调用点数 | 参数顺序(推) | 类型(推) | 典型上下文 | 可信度 |
- **L6** |---|---|---|---|---|---|
- **L7** | 239 Join_iGet | 2557 | 调用返回候选 → pushglobal[643] → pushframe[3] | 未知 → 槽位tag4 → 槽位tag4 | HUD_Race_DatabaseSync ip=0x16925 | 压栈已对齐 |
- **L8** | 1494 IRC_GetCyclistCanAttack | 1 | 取值候选 | 未知 | RoadOrderPanel_Loop ip=0x2d6ce | 压栈已对齐 |
- **L9** | 246 Join_iSet | 390 | 调用返回候选 → pushglobal[641] → push常量(整数) → push常量(整数) | 未知 → 槽位tag4 → 整数 → 整数 | CMConstructor ip=0x897c2 | 压栈已对齐 |
- **L10** | 1503 IRC_GetRelayDuration | 2 | 取值候选 | 未知 | TTTRiderPanel_Loop ip=0x42034 | 压栈已对齐 |
- **L11** | 1504 IRC_SetRelayDuration | 1 | 未对齐 未知 | 未知 | TTRiderPanelManager_GiveOrder ip=0x3d9c8 | 仍缺 2 项 |
- **L12** | 1529 IRC_HasRoleRelayer | 1 | pushframe[3] | 槽位tag4 | BreakawayCyclistStatus_SetValue ip=0x629aa | 压栈已对齐 |
- **L13** | 1528 IRC_GetCollaborationExplanation | 2 | 取值候选 → pushframe[2] | 未知 → 槽位tag4 | RoadIndirectOrderPanel_UpdateOrders ip=0x31dce | 压栈已对齐 |
- **L14** | 792 IRS_GetAiPlus_CyclistPowerSnapshot | 1 | 取值候选 → pushframe[0] | 未知 → 槽位tag4 | AIPlus_Content_UpdateCyclist ip=0x47c994 | 压栈已对齐 |
- **L15** | 1433 IRC_IsBreakaway | 3 | pushframe[3] | 槽位tag4 | StageProfile_OnRefreshPeloton ip=0x16f85a | 压栈已对齐 |
- **L16** | 856 GetSatisfaction | 1 | pushframe[4] | 槽位tag4 | CustomFieldStatisfaction_Select ip=0xd981f | 压栈已对齐 |
- **L17** | 1050 GameManager_NationalTeamRaceSelect | 1 | pushframe[4] → pushframe[3] → pushframe[5] | 槽位tag4 → 槽位tag4 → 槽位tag4 | Main_Page_SelectNatTeam_OnDialBoxReturn ip=0x2e964a | 压栈已对齐 |
- **L18** | 1051 GameManager_NationalTeamRaceValidate | 2 | 未对齐 pushframe[10] → pushframe[12] → 零比较 | 槽位tag4 → 槽位tag4 → 布尔候选 | DashBoardNewsExtended_OnValidateButtonClick ip=0x3170d9 | 仍缺 1 项归属（超出） |
- **L19** | 221 Join_GetNumRows | 451 | 调用返回候选 | 未知 | HUD_Race_DatabaseSync ip=0x1686a | 压栈已对齐 |
- **L20** | 962 GameManager_ChangeInvitationState | 5 | pushframe[6] → 取值候选 → pushglobal[7979] | 槽位tag4 → 未知 → 槽位tag4 | CustomFieldCheckBoxCalendar_Click ip=0xd77d2 | 压栈已对齐 |
- **L21** | 1493 IRC_GetCyclistCanFollowSprinter | 1 | 未对齐 调用返回候选 → 零比较 → 取值候选 | 未知 → 布尔候选 → 未知 | RoadIndirectOrderPanel_UpdateOrders ip=0x31f89 | 仍缺 2 项归属（超出） |
- **L22** | 1526 IRC_IsAttackingCyclist | 1 | 取值候选 | 未知 | RoadIndirectOrderPanel_UpdateOrders ip=0x321d1 | 压栈已对齐 |
- **L23** | 1533 IRC_IsCyclistAtMaxPowerWanted | 1 | pushframe[0] | 槽位tag4 | ActionPictos_UpdateCyclist ip=0x51255 | 压栈已对齐 |
- **L24** | 233 Join_GetRow | 222 | 调用返回候选 → pushframe[2] → pushglobal[643] → pushglobal[642] | 未知 → 槽位tag4 → 槽位tag4 → 槽位tag4 | Viewport_InitCyclistInfo ip=0x1a939 | 压栈已对齐 |
- **L25** | 1424 IRC_GetGroupFromCyclistIndex | 29 | 取值候选 | 未知 | Viewport_GoToNextGroup ip=0x1a63b | 压栈已对齐 |
- **L26** | 1045 GameManager_IsNationalTeamsRaces | 6 | 调用返回候选 | 未知 | InfoBar_OnSetCyclist ip=0x54eaf | 压栈已对齐 |
- **L27** | 282 Query_Execute | 349 | pushframe[7] | 槽位tag4 | New_Inrace_Info_Popup_ProfilePanel ip=0x6cb98 | 压栈已对齐 |
- **L28** | 1590 IRC_SetCyclistEffort | 4 | 取值候选 → pushframe[1] | 未知 → 槽位tag4 | RoadRiderPanelManager_GiveOrder ip=0x228f6 | 压栈已对齐 |
- **L29** | 1073 GameManager_GetObjectiveSuccessRank | 2 | pushframe[20] | 槽位tag4 | SponsorGeneral_OnUpdateRaceObjectives ip=0x2c14a8 | 压栈已对齐 |
- **L30** | 1499 IRC_GetCyclistAttackEffort | 1 | 取值候选 | 未知 | RoadOrderPanel_UpdateCyclist ip=0x2cc82 | 压栈已对齐 |
- **L31** | 1315 GameManager_NewInvestmentCyclist | 4 | 取值候选 → 取值候选 | 未知 → 未知 | Assistant_MaterialInvestment_DialogResult_OnClickId ip=0x105ece | 压栈已对齐 |
- **L32** | 1421 IRC_GetNbGroups | 6 | 无参 | 无参 | Viewport_GoToNextGroup ip=0x1a5b7 | 压栈已对齐 |
- **L33** | 1523 IRC_GetCyclistTTState | 2 | 未对齐 pushframe[1] → pushstr[2364] → 取值候选 | 槽位tag4 → 字符串 → 未知 | ITTRiderPanel_Loop ip=0x3f8a7 | 仍缺 2 项归属（超出） |
- **L34** | 1323 GameManager_GetTeamInvestmentType | 1 | pushframe[5] → 取值候选 | 槽位tag4 → 未知 | NewAssistant_MaterialInvestment_DialogImportance ip=0x101d7d | 压栈已对齐 |
- **L35** | 1430 IRC_GetNbCyclistsInGroup | 9 | pushframe[0] | 槽位tag4 | GroupPanel_UpdateGroup ip=0x39435 | 压栈已对齐 |
- **L36** | 1508 IRC_GetCyclistEnergy | 3 | pushframe[0] | 槽位tag4 | AIPlus_Box_Energybar_Update ip=0xecdd | 压栈已对齐 |
- **L37** | 276 Operator_iAddCondition | 1040 | pushframe[5] → pushframe[2] → pushglobal[657] → pushframe[3] | 槽位tag4 → 槽位tag4 → 槽位tag4 → 槽位tag4 | Operator_AddConditionNationalTeamRace ip=0x8bb7a | 压栈已对齐 |
- **L38** | 752 CyclistIsRelayerAndHasRoleToShow | 1 | 取值候选 | 未知 | GetCyclistTypeDebugColor ip=0x48313 | 压栈已对齐 |
- **L39** | 1546 IRC_GetRiderPositionInGroup | 1 | 取值候选 | 未知 | RiderPelotonPosition_RefreshDisplay ip=0x4edd2 | 压栈已对齐 |
- **L40** | 915 GameManager_DayTurn | 1 | pushglobal[632] | 槽位tag4 | System_CM5_OnDayTurn ip=0x21af1d | 压栈已对齐 |
- **L41** | 1104 GameManager_iGetObjectiveRacePts | 3 | 调用返回候选 | 未知 | SponsorObjectiveTab_iGetTotalPoints ip=0x2ae351 | 压栈已对齐 |
- **L42** | 1498 IRC_GetCyclistEffort | 4 | 取值候选 | 未知 | RoadOrderPanel_UpdateCyclist ip=0x2ccab | 压栈已对齐 |
- **L43** | 214 DB_GetNumRows | 2 | 取值候选 → pushglobal[1132] | 未知 → 槽位tag4 | DashBoardNews_OnRefresh ip=0x312068 | 压栈已对齐 |
- **L44** | 753 CyclistIsAttackingAndHasRoleToShow | 1 | 取值候选 | 未知 | GetCyclistTypeDebugColor ip=0x48239 | 压栈已对齐 |
- **L45** | 757 DebugAIForceWatchedCyclistAttack | 1 | pushframe[0] | 槽位tag4 | I_DebugAIAttack ip=0x2029c5 | 压栈已对齐 |
- **L46** | 955 GameManager_InviteTeams | 3 | pushglobal[7564] → pushglobal[632] → pushglobal[632] | 槽位tag4 → 槽位tag4 → 槽位tag4 | ChooseTeamOneOff_Init ip=0x27edb1 | 压栈已对齐 |
- **L47** | 1157 GiveTacticalOrder | 1 | 未对齐 调用返回候选 | 未知 | StrategyPlayer_OnClickId ip=0x467652 | 仍缺 2 项 |
- **L48** | 1522 IRC_GetTargetedRiderIndex | 2 | 取值候选 → pushglobal[71] | 未知 → 槽位tag4 | UpdateTrainCyclistTarget ip=0x1f6c2 | 压栈已对齐 |
- **L49** | 1306 GameManager_ComputeTrainingProgram | 1 | 无参 | 无参 | ProCyclist_Training_OnClickId ip=0x41c3d8 | 压栈已对齐 |
- **L50** | 1307 GameManager_ClearTrainingProgram | 1 | 无参 | 无参 | ProCyclist_Training_OnClickId ip=0x41c448 | 压栈已对齐 |
- **L51** | 1429 IRC_GetGroupTimeTotalDelay | 9 | pushframe[0] | 槽位tag4 | GroupPanel_UpdateGroup ip=0x3948e | 压栈已对齐 |
- **L52** | 209 DB_DeleteRow | 7 | pushglobal[10974] → pushglobal[1132] → pushglobal[642] → pushframe[0] | 槽位tag4 → 槽位tag4 → 槽位tag4 → 槽位tag4 | DeleteNewsWithTags ip=0xa3505 | 压栈已对齐 |
- **L53** | 1141 GameManager_NotifyLoadGame | 5 | 无参 | 无参 | GameManager_FireDoAction ip=0x8841e | 压栈已对齐 |
- **L54** | 1205 GetFitnessPeakValues | 2 | pushframe[3] → pushframe[0] | 槽位tag4 → 槽位tag4 | PeakDetails_SetCyclistID ip=0x1420a6 | 压栈已对齐 |
- **L55** | 1247 DateYMD_GetWeekNumber | 27 | 调用返回候选 | 未知 | bCanFireScout ip=0x293973 | 压栈已对齐 |
- **L56** | 1368 IRC_GetMyProCyclistTrainLeaderIndex | 1 | 未对齐 零比较 → 取值候选 | 布尔候选 → 未知 | RoadOrderPanel_Init ip=0x2c589 | 仍缺 2 项归属（超出） |
- **L57** | 1125 GameManager_GetTrainingCampCost | 4 | pushframe[0] → pushglobal[632] | 槽位tag4 → 槽位tag4 | GetTrainingCampCost ip=0x962a6 | 压栈已对齐 |
- **L58** | 1540 IRC_IsStrategicGroupLeader | 5 | pushframe[7] | 槽位tag4 | RoadRiderPanelManager_Loop ip=0x1e212 | 压栈已对齐 |
- **L59** | 1134 GameManager_GetMaxTeamForRace | 2 | 调用返回候选 | 未知 | NewListTeam ip=0x278ac6 | 压栈已对齐 |
- **L60** | 1150 GameManager_GetRationalDayFeeling | 1 | 调用返回候选 | 未知 | NewDialbox_ProcyclistInscriptionSkillUse ip=0x252072 | 压栈已对齐 |
- **L61** | 1535 IRC_IsInProCyclistStrategicGroup | 2 | pushframe[1] | 槽位tag4 | RoadRiderPanelManagerCommon_GetControlState ip=0x23b47 | 压栈已对齐 |
- **L62** | 84 fclamp | 19 | pushframe[3] → push常量(浮点) → push常量(浮点) | 槽位tag4 → 浮点 → 浮点 | MoveCyclistPosX ip=0xadd16 | 压栈已对齐 |
- **L63** | 1158 GiveOrderToTeamMates | 1 | 未对齐 调用返回候选 | 未知 | StrategyPlayer_CopyLeaderTactics ip=0x469631 | 仍缺 2 项 |
- **L64** | 1206 GetCyclistAllPeakCoeffs | 2 | pushframe[4] → pushframe[0] | 槽位tag4 → 槽位tag4 | PeakDetails_SetCyclistID ip=0x1420c5 | 压栈已对齐 |
- **L65** | 1287 GameManager_Moral_iGetCyclistMoral | 1 | 未对齐 调用返回候选 → pushglobal[641] → pushframe[23] → pushframe[12] | 未知 → 槽位tag4 → 槽位tag4 → 槽位tag4 | Effectif_Info_GetInfoCyclist ip=0x2e4fab | 仍缺 3 项归属（超出） |
- **L66** | 1591 IRC_SetCyclistFutureEffort | 4 | 取值候选 → pushframe[1] | 未知 → 槽位tag4 | RoadRiderPanelManager_GiveOrder ip=0x228c1 | 压栈已对齐 |
- **L67** | 205 DB_AddRow | 15 | pushglobal[10973] → pushglobal[1668] → pushglobal[642] | 槽位tag4 → 槽位tag4 → 槽位tag4 | CreateSlotInfo ip=0x93f36 | 压栈已对齐 |
- **L68** | 247 Join_fSet | 25 | 调用返回候选 → pushglobal[642] → pushglobal[1554] → push常量(浮点) | 未知 → 槽位tag4 → 槽位tag4 → 浮点 | Dialbox_ChoosePack_OnClickId ip=0x2448fc | 压栈已对齐 |
- **L69** | 742 CyclistIsMarlouAndHasTypeToShow | 1 | 取值候选 | 未知 | GetCyclistTypeDebugColor ip=0x483ed | 压栈已对齐 |
- **L70** | 1056 GameManager_HireStaff | 1 | pushframe[7] → pushframe[5] | 槽位tag4 → 槽位tag4 | StaffNew_OnClickId ip=0x2215a4 | 压栈已对齐 |
- **L71** | 1137 GameManager_GetCalendarPeriodeInfo | 26 | 调用返回候选 → pushglobal[11599] | 未知 → 槽位tag4 | CustomFieldCheckBoxCalendar_Select ip=0xd6b79 | 压栈已对齐 |
- **L72** | 1145 GameManager_GetCyclistFatigue | 5 | pushframe[4] | 槽位tag4 | FitnessProgression_Fatigue_Select ip=0xd9177 | 压栈已对齐 |
- **L73** | 1160 GiveDefaultOrderFromStatus | 1 | pushframe[1] → 取值候选 → 取值候选 → pushframe[3] | 槽位tag4 → 未知 → 未知 → 槽位tag4 | StrategyPlayer_ReInitOrders ip=0x469474 | 压栈已对齐 |
- **L74** | 1264 Event_GetEvent | 38 | pushframe[1] → pushglobal[233] | 槽位tag4 → 槽位tag4 | 名称省略 ip=0xd166f | 压栈已对齐 |
- **L75** | 210 DB_DeleteNow | 25 | pushglobal[10974] → pushglobal[1132] | 槽位tag4 → 槽位tag4 | RemoveImportanteNews ip=0xa2f90 | 压栈已对齐 |
- **L76** | 211 DB_DeleteAllRows | 12 | pushframe[2] → pushglobal[1143] | 槽位tag4 → 槽位tag4 | DeleteNewsWithTags ip=0xa34d4 | 压栈已对齐 |
- **L77** | 240 Join_fGet | 154 | 调用返回候选 → pushglobal[642] → pushglobal[1554] | 未知 → 槽位tag4 → 槽位tag4 | NewRoadRiderPanelManager ip=0x1d71b | 压栈已对齐 |
- **L78** | 241 Join_szGet | 635 | 调用返回候选 → pushglobal[642] → pushframe[4] | 未知 → 槽位tag4 → 槽位tag4 | AIPlus_Box_TacticalLeader_Update ip=0x108f8 | 压栈已对齐 |
- **L79** | 249 Join_iSetAllRows | 20 | 调用返回候选 → push常量(整数) | 未知 → 整数 | WindowMulti_CreateGame_Click ip=0x1e8c6c | 压栈已对齐 |
- **L80** | 1096 GameManager_iGetTeamBudgetAnnual | 3 | 未对齐 调用返回候选 | 未知 | BilanFinance_CreateFinanceGraph ip=0x2c5964 | 仍缺 1 项 |
- **L81** | 1136 GameManager_GetConflictingRaces | 2 | 未对齐 调用返回候选 → pushglobal[632] | 未知 → 槽位tag4 | Main_Page_Team_Calendar_UpdateInvitationConflicts ip=0x343491 | 仍缺 2 项 |
- **L82** | 1409 IRC_GetDayFeelingsInfos | 2 | pushframe[0] → pushframe[2] | 槽位tag4 → 槽位tag4 | UpdateDayFeelings ip=0x29b25 | 压栈已对齐 |
- **L83** | 1516 IRC_GetCyclistOrder | 10 | 取值候选 | 未知 | UpdateTrainCyclistTarget ip=0x1f64a | 压栈已对齐 |
- **L84** | 1580 IRC_InitSimulationStatusAndOrders | 2 | 未对齐 调用返回候选 | 未知 | Wizard_Inscriptions_LeaveTab ip=0x4559bd | 仍缺 1 项 |
- **L85** | 280 Operator_szAddCondition | 25 | pushframe[4] → pushframe[3] → pushglobal[667] → pushframe[0] | 槽位tag4 → 槽位tag4 → 槽位tag4 → 槽位tag4 | SearchField_UpdateQuery ip=0x1a1f54 | 压栈已对齐 |
- **L86** | 734 IndividualOrder | 2 | pushframe[0] → pushframe[1] → pushframe[2] → pushframe[3] → pushframe[4] → pushframe[5] → pushframe[6] | 槽位tag4 → 槽位tag4 → 槽位tag4 → 槽位tag4 → 槽位tag4 → 槽位tag4 → 槽位tag4 | I_IndividualOrder ip=0x202786 | 压栈已对齐 |
- **L87** | 786 IRS_RequestTeamTTStart | 1 | 调用返回候选 | 未知 | Inrace_OnRequestRiderTTStart ip=0x209318 | 压栈已对齐 |
- **L88** | 869 GameManager_GetCyclistTrainingFatigue | 5 | pushframe[10] → pushframe[8] | 槽位tag4 → 槽位tag4 | Dashboard_ProcyclistTraining_OnRefresh ip=0x331b07 | 压栈已对齐 |
- **L89** | 1034 GameManager_GetPopularityLocalized | 1 | 未对齐 调用返回候选 → pushstr[17693] → pushframe[0] | 未知 → 字符串 → 槽位tag4 | PopupCyclist_TopPanel_SetRiderId ip=0x428b2a | 仍缺 2 项归属（超出） |
- **L90** | 1147 GameManager_GetCyclistFreshness | 4 | 未对齐 push常量(浮点) → pushframe[4] | 浮点 → 槽位tag4 | CustomFieldFitnessFraicheur_Select ip=0xd9589 | 仍缺 1 项归属（超出） |
- **L91** | 1270 GameManager_ProCyclistAddPComp | 1 | 未对齐 未知 | 未知 | ProCyclist_SkillTree_ClickId ip=0x42f1ae | 仍缺 1 项 |
- **L92** | 1271 GameManager_GetProCyclistPcomp | 5 | 无参 | 无参 | PageFooter_OnSkillUpdate ip=0x3e9f1c | 压栈已对齐 |
- **L93** | 1275 GameManager_BuySkill | 1 | pushframe[0] | 槽位tag4 | ProCyclist_SkillTree_ClickId ip=0x42f197 | 压栈已对齐 |
- **L94** | 1277 GameManager_GetSkillUse | 9 | pushglobal[1247] | 槽位tag4 | CustomFieldContactPointsSpender_Select ip=0xd12a4 | 压栈已对齐 |
- **L95** | 1448 IRC_GetIsMountainSprint | 3 | pushframe[3] | 槽位tag4 | NewStageInfo ip=0x4b38a | 压栈已对齐 |
- **L96** | 1515 IRC_GetCyclistSpeedValue | 2 | pushframe[0] | 槽位tag4 | AIPlus_Box_PowerInfo_Update ip=0xf7e9 | 压栈已对齐 |
- **L97** | 1663 GetGameMode | 106 | 无参 | 无参 | GameManager_FireStateEnter ip=0x88de4 | 压栈已对齐 |
- **L98** | 206 DB_AddRowSpecificKey | 16 | pushglobal[10972] → 取值候选 → pushglobal[642] → 取值候选 | 槽位tag4 → 未知 → 槽位tag4 → 未知 | NewAssistant_MaterialInvestment_DialogResult ip=0x104c0e | 压栈已对齐 |
- **L99** | 212 DB_IsKey | 55 | pushglobal[10972] → pushglobal[8881] → pushframe[0] | 槽位tag4 → 槽位tag4 → 槽位tag4 | GetTTTRule ip=0x8b86a | 压栈已对齐 |
- **L100** | 283 Query_ExecuteKeepCondition | 9 | pushframe[4] | 槽位tag4 | FastListForm_FilterByIntEqual ip=0xb65fb | 压栈已对齐 |
- **L101** | 286 Table_GetNumRows | 5 | 取值候选 → 取值候选 | 未知 → 未知 | FieldPanel_OnRefresh ip=0xb8872 | 压栈已对齐 |
- **L102** | 726 IRS_GetCyclistEffort | 2 | pushframe[2] → push常量(整数) | 槽位tag4 → 整数 | RoadRiderPanelManager_LoadSave ip=0x23e71 | 压栈已对齐 |
- **L103** | 785 IRS_RequestRiderTTStart | 1 | pushframe[1] | 槽位tag4 | Inrace_OnRequestRiderTTStart ip=0x209336 | 压栈已对齐 |
- **L104** | 793 IRS_GetAiPlus_CyclistTacticSnapshot | 1 | 取值候选 → pushframe[0] | 未知 → 槽位tag4 | AIPlus_Content_UpdateCyclist ip=0x47c9be | 压栈已对齐 |
- **L105** | 914 GameManager_PrepareStage | 3 | 无参 | 无参 | ChooseTeamOneOff_Init ip=0x27edbe | 压栈已对齐 |
- **L106** | 972 GameManager_GetStageType | 25 | 取值候选 | 未知 | BuildRaceData ip=0x175b6 | 压栈已对齐 |
- **L107** | 1038 GameManager_GetNumPreSelection | 9 | 调用返回候选 → pushframe[2] | 未知 → 槽位tag4 | GetRoomForPreSelectedCyclists ip=0xcfdda | 压栈已对齐 |
- **L108** | 1099 GameManager_iAddObjective | 1 | pushframe[0] → pushframe[3] → pushframe[2] | 槽位tag4 → 槽位tag4 → 槽位tag4 | SponsorObjectiveTab_iAddObjectiveDatabaseRow ip=0x2adcaf | 压栈已对齐 |
- **L109** | 1185 GameManager_AssignScoutToTerritory | 3 | pushframe[4] → 取值候选 | 槽位tag4 → 未知 | ScoutingDiscovery_Info_OnNamedClick ip=0x3c15a0 | 压栈已对齐 |
- **L110** | 1190 GameManager_iGetScoutKnwlLevel | 5 | pushframe[18] → pushframe[0] | 槽位tag4 → 槽位tag4 | ScoutingDiscovery_Info_OnSetTerritory ip=0x3c0c5f | 压栈已对齐 |
- **L111** | 1207 GetCyclistCarac | 30 | pushframe[0] → pushframe[1] → pushglobal[631] | 槽位tag4 → 槽位tag4 → 槽位tag4 | CyclistCharac_OnSetCyclistCharacId ip=0x1d52f3 | 压栈已对齐 |
- **L112** | 1234 DateYMD_GetCurrentDate | 213 | 无参 | 无参 | CreateSubsetNextRaceFromCyclist ip=0x90731 | 压栈已对齐 |
- **L113** | 1241 DateYMD_AddDay | 133 | pushframe[4] → 减表达式 | 槽位tag4 → 推断值 | GetRaceLockDate ip=0x9b4ed | 压栈已对齐 |
- **L114** | 1434 IRC_IsFavoriteGroup | 1 | 未对齐 零比较 → 取值候选 | 布尔候选 → 未知 | BreakawayGroupStatus_ForwardLoop ip=0x614c2 | 仍缺 1 项归属（超出） |
- **L115** | 1460 IRC_GetWindSpeed | 1 | 未对齐 取值候选 → pushstr[2050] → push常量(浮点) → 取值候选 | 未知 → 字符串 → 浮点 → 未知 | RoadRiderStatus_Refresh ip=0x374e5 | 仍缺 3 项归属（超出） |
- **L116** | 1478 IRC_GetCyclistCanSprint | 1 | 取值候选 | 未知 | RoadOrderPanel_Loop ip=0x2d45f | 压栈已对齐 |
- **L117** | 797 GetRiderLeaderTypeBitField | 1 | 取值候选 | 未知 | InRaceCyclistInfo_Init ip=0x47827 | 压栈已对齐 |
- **L118** | 997 GameManager_GetRiderTypeScore | 10 | 取值候选 → pushframe[10] | 未知 → 槽位tag4 | ProCyclistTeam_OnSetTeamID ip=0x4063f0 | 压栈已对齐 |
- **L119** | 1037 GameManager_GetNumFinalSelection | 10 | 调用返回候选 → pushframe[2] | 未知 → 槽位tag4 | GetRoomForPreSelectedCyclists ip=0xcfd2d | 压栈已对齐 |
- **L120** | 1081 GameManager_iGetSponsorBudget | 5 | 取值候选 → pushframe[3] | 未知 → 槽位tag4 | SetSponsorCardBehavior ip=0x2b804b | 压栈已对齐 |
- **L121** | 1101 GameManager_SetSponsorObjectiveType | 1 | 取值候选 → 取值候选 → 取值候选 | 未知 → 未知 → 未知 | SponsorObjectiveRaceRow_OnComboBoxReturnID ip=0x2b0e0b | 压栈已对齐 |
- **L122** | 1130 GameManager_SendNewsStageConfirmation | 1 | pushframe[10] | 槽位tag4 | Dialbox_BookStage_Click ip=0x236c25 | 压栈已对齐 |
- **L123** | 1153 GameManager_GetVariantCountry | 1 | 取值候选 → 取值候选 | 未知 → 未知 | SelectRace_StageList_RefreshDisplay ip=0x2864ea | 压栈已对齐 |
- **L124** | 1186 GameManager_AssignScoutToCyclist | 3 | 未对齐 调用返回候选 | 未知 | CustomFieldScoutObservation_OnClickId ip=0xefad3 | 仍缺 2 项 |
- **L125** | 1191 GameManager_iGetGlobalKnwlTerritory | 3 | 未对齐 取值候选 → pushstr[5781] → 取值候选 → 取值候选 | 未知 → 字符串 → 未知 → 未知 | ScoutingTerritoryBehavior_OnRefreshDisplay ip=0x1db91f | 仍缺 2 项归属（超出） |
- **L126** | 1192 GameManager_iGetLastDateObservation | 2 | 调用返回候选 | 未知 | CustomFieldScoutObservation_OnFormSelect ip=0xef812 | 压栈已对齐 |
- **L127** | 1276 GameManager_GetSkillLevel | 15 | pushglobal[1243] | 槽位tag4 | NewRoadOrderPanel ip=0x2b7e3 | 压栈已对齐 |
- **L128** | 1577 IRC_SetWeather | 1 | 取值候选 | 未知 | ScreenshotTools_OnComboReturnId ip=0xae697 | 压栈已对齐 |
- **L129** | 1588 IRC_ToggleWindsock | 2 | 无参 | 无参 | Viewport_ForwardKeyDown ip=0x183d4 | 压栈已对齐 |
- **L130** | 1683 Map_SendWind | 2 | 无参 | 无参 | Create_New_Map ip=0x17a494 | 压栈已对齐 |
- **L131** | 1797 ProCyclistTriggers_GetFirstTriggerUp | 4 | 无参 | 无参 | System_CM5_OnInRaceRelease ip=0x217c9d | 压栈已对齐 |
- **L132** | 1798 ProCyclistTriggers_SetFlagDown | 7 | pushglobal[12800] | 槽位tag4 | NewDialbox_ProCyclistLevelUp ip=0x23bd09 | 压栈已对齐 |
- **L133** | 1799 ProCyclistTriggers_GetValue | 6 | pushglobal[12801] | 槽位tag4 | ProCyclistCaracUp_OnRefresh ip=0x23d655 | 压栈已对齐 |
- **L134** | 90 getratio | 65 | pushframe[4] → push常量(浮点) → push常量(浮点) | 槽位tag4 → 浮点 → 浮点 | RoadOrderPanel_UpdateCyclist ip=0x2cce0 | 压栈已对齐 |
- **L135** | 91 getbetween | 51 | 调用返回候选 → push常量(浮点) → push常量(浮点) | 未知 → 浮点 → 浮点 | RaceIncident_Loop ip=0x5cc99 | 压栈已对齐 |
- **L136** | 177 Database_SendSynchronization | 74 | pushglobal[10972] | 槽位tag4 | HUD_Race_Loop ip=0x164e3 | 压栈已对齐 |
- **L137** | 228 Join_Sort | 267 | 调用返回候选 → pushglobal[653] | 未知 → 槽位tag4 | HUD_Race_DatabaseSync ip=0x168a1 | 压栈已对齐 |
- **L138** | 298 Query_SelectTable | 3 | pushframe[4] → 取值候选 | 槽位tag4 → 未知 | FastListForm_BuildFilterQuery ip=0xb63fa | 压栈已对齐 |
- **L139** | 703 GetCurrentStageID | 5 | 无参 | 无参 | DashBoard_OnRefresh ip=0x33377d | 压栈已对齐 |
- **L140** | 836 GameManager_StageDataList_GetVariant | 2 | 取值候选 → pushframe[5] | 未知 → 槽位tag4 | VariantSelector_SetStageList ip=0x28adf7 | 压栈已对齐 |
- **L141** | 989 GameManager_SetFavorisForStage | 3 | pushframe[3] | 槽位tag4 | TournamentHeaderListener_Loop ip=0x3edcff | 压栈已对齐 |
- **L142** | 1083 GameManager_iGetSponsorOfferBudget | 2 | 未对齐 pushstr[6099] → 取值候选 → 取值候选 | 字符串 → 未知 → 未知 | SponsorProspecting_OnComboBoxReturnID ip=0x2b52ab | 仍缺 1 项归属（超出） |
- **L143** | 1113 GetIsInterSeason | 28 | 调用返回候选 | 未知 | CustomFieldScoutObservation_OnFormSelect ip=0xef7c4 | 压栈已对齐 |
- **L144** | 1154 GameManager_GetVariantCountryFromCDS | 2 | 未对齐 pushframe[2] → pushstr[2632] → pushframe[0] | 槽位tag4 → 字符串 → 槽位tag4 | newStageProfileNameFromCDS ip=0x16a128 | 仍缺 2 项归属（超出） |
- **L145** | 1254 DateYMD_GetMaxDayOfMonth | 5 | 调用返回候选 | 未知 | Dialbox_MyNaconConnect_OnComboBoxReturnID ip=0x25790d | 压栈已对齐 |
- **L146** | 1410 IRC_Debug_GetDayFeeling | 1 | 调用返回候选 | 未知 | New_Inrace_Info_Popup_RiderPanel_TeamTileRow ip=0x75633 | 压栈已对齐 |
- **L147** | 1446 IRC_GetSprintPosition | 2 | 未对齐 索引表达式 → pushframe[3] | 推断值 → 槽位tag4 | NewStageInfo ip=0x4b417 | 仍缺 1 项归属（超出） |
- **L148** | 1547 IRC_ReceiveLeaderTypes | 1 | pushframe[0] | 槽位tag4 | System_CM5_OnSendLeaderTypes ip=0x21a591 | 压栈已对齐 |
- **L149** | 242 Join_GetListSize | 56 | 调用返回候选 → pushglobal[642] → pushframe[0] | 未知 → 槽位tag4 → 槽位tag4 | GetCyclistFavoriteRace ip=0x8a70a | 压栈已对齐 |
- **L150** | 254 Join_SetListSize | 8 | 调用返回候选 → pushframe[2] → pushframe[3] → 减表达式 | 未知 → 槽位tag4 → 槽位tag4 → 推断值 | Tools_iListRemoveItem ip=0x975cd | 压栈已对齐 |
- **L151** | 262 Subset_SelectTable2 | 762 | pushframe[6] → pushglobal[7991] | 槽位tag4 → 槽位tag4 | New_Inrace_Info_Popup_ProfilePanel ip=0x6caae | 压栈已对齐 |
- **L152** | 275 Operator_Add_OperatorCondition | 102 | pushframe[5] → pushglobal[664] | 槽位tag4 → 槽位tag4 | ComputePodiumRankings ip=0x7e796 | 压栈已对齐 |
- **L153** | 810 GameManager_GetCyclistCategory | 1 | 未对齐 拼接表达式 → 取值候选 → pushframe[23] | 推断值 → 未知 → 槽位tag4 | TabRiders_TopPanel_OnSetRiderId ip=0x3b56c7 | 仍缺 1 项归属（超出） |
- **L154** | 968 GameManager_IsValidSprintClassif | 3 | pushframe[0] → pushframe[10] → pushglobal[7331] | 槽位tag4 → 槽位tag4 → 槽位tag4 | InfoRace_StagePanel_BuildSprintBody ip=0x3d9651 | 压栈已对齐 |
- **L155** | 983 GameManager_GetSprintNumBonus | 1 | 未对齐 加表达式 → pushframe[1] → pushframe[12] | 推断值 → 槽位tag4 → 槽位tag4 | RankingComponent_SendSprintEventInfo ip=0x59292 | 仍缺 1 项归属（超出） |
- **L156** | 995 GameManager_FindBestCalendar | 1 | pushframe[5] | 槽位tag4 | ChooseTeamCareer_CreateAndInitCustomTeam ip=0x27e9b5 | 压栈已对齐 |
- **L157** | 1032 GameManager_GetRankingLastUpdate | 2 | 无参 | 无参 | GetTooltipFromWorldRankingRow ip=0xf32ff | 压栈已对齐 |
- **L158** | 1055 GameManager_FireStaff | 3 | 取值候选 → pushglobal[9513] | 未知 → 槽位tag4 | StaffCoach_OnDialBoxReturn ip=0x29003c | 压栈已对齐 |
- **L159** | 1075 GameManager_iGetSponsorConfidence | 8 | 取值候选 → pushglobal[9523] | 未知 → 槽位tag4 | SponsorCard_OnRefreshDisplay ip=0x2b84b8 | 压栈已对齐 |
- **L160** | 1133 GameManager_GetIsWorldChampionship | 2 | pushframe[3] | 槽位tag4 | New_Inrace_Info_Popup_RiderPanel ip=0x71ea8 | 压栈已对齐 |
- **L161** | 1216 SetDebugCaracValue | 2 | 未对齐 调用返回候选 | 未知 | DebugCaracModifier_OnUpdateValue ip=0xb0e94 | 仍缺 2 项 |
- **L162** | 1235 DateYMD_GetCurrentYear | 156 | 无参 | 无参 | GetFormatedTrainingCampOuverture ip=0x96038 | 压栈已对齐 |
- **L163** | 1251 DateYMD_DiffInDay | 50 | pushframe[6] → pushframe[7] → pushglobal[632] | 槽位tag4 → 槽位tag4 → 槽位tag4 | CustomFieldTrainingStage_Duree_Select ip=0xd47e2 | 压栈已对齐 |
- **L164** | 1398 IRC_GetCyclistClassificationRank | 4 | pushframe[0] → pushframe[4] | 槽位tag4 → 槽位tag4 | RiderRanking_UpdateCyclist ip=0x63fd2 | 压栈已对齐 |
- **L165** | 1435 IRC_IsMainGroup | 4 | pushframe[0] | 槽位tag4 | Inrace_Info_Popup_ProfilePanel_Tile_OnSetInraceGroup ip=0x6fc0a | 压栈已对齐 |
- **L166** | 1454 IRC_GetSprintRankFromCyclist | 2 | 取值候选 → 取值候选 | 未知 → 未知 | ITTRiderPanel_Loop ip=0x3febb | 压栈已对齐 |
- **L167** | 1468 IRC_GetCyclistSplinePosition | 17 | 取值候选 | 未知 | RoadTeamManagerSortModeByGroup ip=0x20373 | 压栈已对齐 |
- **L168** | 1534 IRC_GetSliderEffortAdvice | 1 | pushframe[3] → pushframe[13] | 槽位tag4 → 槽位tag4 | BreakawayCyclistStatus_SetValue ip=0x6244d | 压栈已对齐 |
- **L169** | 1549 IRC_ReceiveInRaceCharacBonus | 1 | pushframe[0] | 槽位tag4 | System_CM5_OnReceiveInRaceCharacBonus ip=0x21a7c4 | 压栈已对齐 |
- **L170** | 1575 IRC_GetAIActionType | 5 | 取值候选 | 未知 | RoadRiderPanel_Loop ip=0x283ca | 压栈已对齐 |
- **L171** | 1691 Journal_GetStageFavoritesLoc | 1 | 未对齐 pushframe[4] → pushstr[2108] | 槽位tag4 → 字符串 | BuildStageFavorite ip=0x46a416 | 仍缺 2 项归属（超出） |
- **L172** | 235 Join_iFind | 191 | 调用返回候选 → pushglobal[641] → push常量(整数) | 未知 → 槽位tag4 → 整数 | NewHUD_Race ip=0x11ec1 | 压栈已对齐 |
- **L173** | 236 Join_szFind | 10 | 调用返回候选 → pushglobal[642] → pushframe[0] | 未知 → 槽位tag4 → 槽位tag4 | GetServerString ip=0x9ff3c | 压栈已对齐 |
- **L174** | 243 Join_iListGet | 75 | 调用返回候选 → pushglobal[642] → pushframe[0] → pushframe[1] | 未知 → 槽位tag4 → 槽位tag4 → 槽位tag4 | GetCyclistFavoriteRace ip=0x8a770 | 压栈已对齐 |
- **L175** | 248 Join_szSet | 47 | 调用返回候选 → pushglobal[642] → pushframe[10] → pushframe[0] | 未知 → 槽位tag4 → 槽位tag4 → 槽位tag4 | CreateSlotInfo ip=0x93f7f | 压栈已对齐 |
- **L176** | 255 Join_iListSet | 8 | 调用返回候选 → pushframe[2] → pushframe[3] → pushframe[5] → pushframe[4] | 未知 → 槽位tag4 → 槽位tag4 → 槽位tag4 → 槽位tag4 | Tools_iListAddItem ip=0x9784a | 压栈已对齐 |
- **L177** | 258 Join_GetLastTableColumnId | 18 | pushframe[3] | 槽位tag4 | Generic_CustomCompare ip=0x9176b | 压栈已对齐 |
- **L178** | 290 Query_SelectWhereIntEqual | 2 | pushframe[4] → pushframe[0] → pushframe[1] | 槽位tag4 → 槽位tag4 → 槽位tag4 | FastListForm_FilterByIntEqual ip=0xb65e5 | 压栈已对齐 |
- **L179** | 718 IRS_GetCyclistSplineLine | 2 | 取值候选 | 未知 | MoveCyclistPosX ip=0xadc2c | 压栈已对齐 |
- **L180** | 729 IRS_GetProCyclistEscapeDistanceInE1 | 1 | 无参 | 无参 | ProCyclistTeamStrategy_OnRefresh ip=0x5dd01 | 压栈已对齐 |
- **L181** | 783 IRS_SendServerDataToClient | 4 | 调用返回候选 | 未知 | NewRoadRiderPanelManager ip=0x1d342 | 压栈已对齐 |
- **L182** | 809 GameManager_GetCyclistTypeRiderRank | 1 | 未对齐 拼接表达式 → 取值候选 → pushframe[23] | 推断值 → 未知 → 槽位tag4 | TabRiders_TopPanel_OnSetRiderId ip=0x3b5678 | 仍缺 1 项归属（超出） |
- **L183** | 912 NotifyLoadSavedRace | 2 | pushglobal[11175] | 槽位tag4 | HUD_Race_Destroy ip=0x121fa | 压栈已对齐 |
- **L184** | 978 GameManager_GetSprintType | 2 | pushframe[0] → pushframe[16] | 槽位tag4 → 槽位tag4 | InfoRace_StagePanel_BuildSprintBody ip=0x3d94b0 | 压栈已对齐 |
- **L185** | 1039 GameManager_GetNumTitulaires | 7 | pushframe[15] → pushframe[10] | 槽位tag4 → 槽位tag4 | DashBoardNewsExtended_OnValidateButtonClick ip=0x316ea4 | 压栈已对齐 |
- **L186** | 1092 GameManager_GetTeamSponsorByYear | 13 | pushframe[9] → 加表达式 → pushframe[2] | 槽位tag4 → 推断值 → 槽位tag4 | SponsorProjection_SetSponsor ip=0x2bcbbd | 压栈已对齐 |
- **L187** | 1129 GameManager_CancelStage | 1 | 取值候选 | 未知 | TrainingStages_Suivi_DialBoxReturn ip=0x337890 | 压栈已对齐 |
- **L188** | 1148 GetWeeklyProgression | 2 | pushframe[3] → pushglobal[9740] | 槽位tag4 → 槽位tag4 | FitnessProgression_Forme_Select ip=0xd8fc2 | 压栈已对齐 |
- **L189** | 1184 GiveXPBonus | 2 | pushframe[10] | 槽位tag4 | NewDialbox_ProCyclistReward ip=0x23f320 | 压栈已对齐 |
- **L190** | 1375 IRC_IsRaceTimeTrial | 1 | 无参 | 无参 | newStageProfileFromRaceId ip=0x169551 | 压栈已对齐 |
- **L191** | 1387 IRC_GetCyclistIDFromIndex | 43 | 取值候选 | 未知 | AIPlus_Box_TacticalLeader_Update ip=0x10898 | 压栈已对齐 |
- **L192** | 1388 IRC_GetCyclistIndexFromID | 12 | pushframe[3] | 槽位tag4 | Viewport_InitCyclistInfo ip=0x1a957 | 压栈已对齐 |
- **L193** | 1393 IRC_GetCyclistTeamIndexFromIndex | 9 | pushframe[0] | 槽位tag4 | Viewport_PickCyclist ip=0x19d91 | 压栈已对齐 |
- **L194** | 1394 IRC_GetCyclistIndexInTeam | 11 | 取值候选 | 未知 | RoadRiderPanelManager_Loop ip=0x1df8c | 压栈已对齐 |
- **L195** | 1451 IRC_GetCyclistFromSprintRank | 2 | 加表达式 → 加表达式 | 推断值 → 推断值 | TTRankingComponent_RefreshDisplay ip=0x5c334 | 压栈已对齐 |
- **L196** | 1484 IRC_IsStunnedByProCyclistStealthSkill | 1 | pushframe[4] | 槽位tag4 | Viewport_Loop ip=0x18d43 | 压栈已对齐 |
- **L197** | 1513 IRC_HasPowerLimitedByToxins | 2 | 取值候选 | 未知 | ITTRiderPanel_Loop ip=0x3fad0 | 压栈已对齐 |
- **L198** | 1550 IRC_GetCyclistInRaceCharacBonus | 1 | pushframe[1] → 取值候选 | 槽位tag4 → 未知 | InRaceCaracs_SetCyclistIdAndIndex ip=0x38b7c | 压栈已对齐 |
- **L199** | 1573 IRC_GetInRaceTime | 2 | pushglobal[201] | 槽位tag4 | Chrono_Loop ip=0x573cb | 压栈已对齐 |
- **L200** | 19 SetDetailedSimulation | 3 | pushglobal[632] | 槽位tag4 | NewMultiplayerHome ip=0x1e12b3 | 压栈已对齐 |
- **L201** | 263 Subset_SelectColumn | 284 | pushframe[2] → pushglobal[892] | 槽位tag4 → 槽位tag4 | GetTeamNumCyclist ip=0x8abe5 | 压栈已对齐 |
- **L202** | 264 Subset_SelectAllRows | 57 | pushframe[0] → pushglobal[8881] | 槽位tag4 → 槽位tag4 | UpdateTeamPreparationSubset ip=0x8f49e | 压栈已对齐 |
- **L203** | 265 Subset_SelectAllColumns | 645 | pushframe[6] → pushglobal[7991] | 槽位tag4 → 槽位tag4 | New_Inrace_Info_Popup_ProfilePanel ip=0x6cacd | 压栈已对齐 |
- **L204** | 525 EvalFormatedString | 2 | pushframe[8] → push常量(整数) | 槽位tag4 → 整数 | CustomFieldFormatedNewsObject_Select ip=0xd44b8 | 压栈已对齐 |
- **L205** | 744 CyclistIsSprinterAndHasTypeToShow | 1 | 取值候选 | 未知 | GetCyclistTypeDebugColor ip=0x484c7 | 压栈已对齐 |
- **L206** | 794 GetNumLeaderTypes | 1 | 未对齐 索引表达式 | 推断值 | NewAIPLus_Highlighter ip=0x47dedf | 仍缺 1 项归属（超出） |
- **L207** | 795 GetLeaderTypeName | 1 | pushframe[0] | 槽位tag4 | NewAIPlus_HighlighterLine ip=0x47e628 | 压栈已对齐 |
- **L208** | 796 GetRiderLeaderType | 1 | 取值候选 | 未知 | NewInRaceCyclistInfo ip=0x47204 | 压栈已对齐 |
- **L209** | 814 GameManager_fAbilityToStarValue | 20 | pushframe[1] | 槽位tag4 | CustomCompareAbility ip=0x9171a | 压栈已对齐 |
- **L210** | 910 GameManager_CreateU23Team | 1 | 调用返回候选 → 取值候选 → 取值候选 | 未知 → 未知 → 未知 | TeamU23Management_OnClickId ip=0x25b67c | 压栈已对齐 |
- **L211** | 918 GameManager_GetGlobalDifficultyLevel | 1 | 未对齐 pushframe[0] → pushstr[5781] | 槽位tag4 → 字符串 | PageFooter_OnDatabaseSync ip=0x3e856c | 仍缺 2 项归属（超出） |
- **L212** | 973 GameManager_IsTimeTrialType | 2 | 调用返回候选 | 未知 | GetTippingMode ip=0x450fc5 | 压栈已对齐 |
- **L213** | 1053 GameManager_GetHumanTeam | 4 | 无参 | 无参 | GetMySeasonTeamId ip=0x8aaa7 | 压栈已对齐 |
- **L214** | 1086 GameManager_SponsorNewFakeContract | 1 | 未对齐 调用返回候选 → 取值候选 | 未知 → 未知 | SponsorProspecting_OnClickId ip=0x2b6da9 | 仍缺 3 项 |
- **L215** | 1144 GameManager_GetFitnessPalier | 3 | 未对齐 未知 | 未知 | GetPreSeasonFormattedEffect ip=0xd539c | 仍缺 1 项 |
- **L216** | 1151 GameManager_FitnessRebuildRanks | 1 | 无参 | 无参 | ChooseTeamCareer_CreateAndInitCustomTeam ip=0x27e995 | 压栈已对齐 |
- **L217** | 1187 GameManager_iGetScoutWorkload | 5 | pushframe[4] | 槽位tag4 | CustomFieldScoutBonus_Select ip=0xf020c | 压栈已对齐 |
- **L218** | 1188 GameManager_iGetScoutOnTerritory | 4 | 取值候选 → 取值候选 | 未知 → 未知 | ScoutingTerritoryBehavior_OnRefreshDisplay ip=0x1db963 | 压栈已对齐 |
- **L219** | 1214 GetCyclistBestCategoryId | 2 | 未对齐 pushstr[16042] → 取值候选 | 字符串 → 未知 | TabRiders_TopPanel_OnSetRiderId ip=0x3b57ad | 仍缺 1 项归属（超出） |
- **L220** | 1215 GetCyclistRankingValue | 5 | pushframe[0] → pushglobal[8460] → pushglobal[1285] | 槽位tag4 → 槽位tag4 → 槽位tag4 | GetNumCyclistVictories ip=0x9b80e | 压栈已对齐 |
- **L221** | 1263 Event_GetEventDate | 6 | pushframe[1] → pushglobal[243] → pushframe[3] | 槽位tag4 → 槽位tag4 → 槽位tag4 | Main_Page_SelectNatTeam_GetCurrentNationalState ip=0x2ebf6e | 压栈已对齐 |
- **L222** | 1268 Event_GetEventByRep | 9 | pushframe[4] → pushglobal[250] → push常量(整数) | 槽位tag4 → 槽位tag4 → 整数 | SponsorsState_FieldBuilder_OnBuildField ip=0xfcc7a | 压栈已对齐 |
- **L223** | 1272 GameManager_GetKnowledgeTier | 19 | pushframe[0] | 槽位tag4 | InRaceCaracs_SetCyclistIdAndIndex ip=0x38a17 | 压栈已对齐 |
- **L224** | 1390 IRC_GetTeamNumCyclists | 3 | pushframe[5] | 槽位tag4 | ProCyclistTeamStrategy_UpdateStrategy ip=0x5e4df | 压栈已对齐 |
- **L225** | 1452 IRC_GetCyclistTimeFromSprintRank | 1 | 加表达式 → 加表达式 | 推断值 → 推断值 | TTRankingComponent_RefreshDisplay ip=0x5c37a | 压栈已对齐 |
- **L226** | 1492 IRC_SkillTree_getUseNumber | 2 | 未对齐 取值候选 → pushstr[2050] → pushframe[0] | 未知 → 字符串 → 槽位tag4 | RoadOrderPanel_ProCyclistSkill_ButtonState ip=0x2e7b9 | 仍缺 2 项归属（超出） |
- **L227** | 1502 IRC_SetFutureOrderSelected | 3 | 取值候选 → pushframe[0] | 未知 → 槽位tag4 | RoadRiderPanel_SetSelected ip=0x2a3c0 | 压栈已对齐 |
- **L228** | 1512 IRC_GetCyclistRedEnergy | 5 | pushframe[0] | 槽位tag4 | AIPlus_Box_Energybar_Update ip=0xeb8b | 压栈已对齐 |
- **L229** | 1525 IRC_IsCyclistInTTOrReady | 4 | pushframe[0] | 槽位tag4 | CanControlTTRider ip=0x3e015 | 压栈已对齐 |
- **L230** | 1598 IRC_GetCyclistMotivationLOC | 1 | 调用返回候选 | 未知 | CustomFieldMotivation_Select ip=0xeaf74 | 压栈已对齐 |
- **L231** | 1687 GetProgressionSlopeZone | 6 | pushframe[0] | 槽位tag4 | TabRiders_InfoPanel_OnSetRiderId ip=0x397c6e | 压栈已对齐 |
- **L232** | 17 ScriptConsoleInsert | 68 | pushstr[4270] | 字符串 | fnScriptConsoleInit ip=0xa62e6 | 压栈已对齐 |
- **L233** | 80 fmin | 39 | 调用返回候选 → push常量(浮点) | 未知 → 浮点 | RaceEnergyBar_UpdateEnergyBar ip=0x4df85 | 压栈已对齐 |
- **L234** | 81 fmax | 48 | 取值候选 → push常量(浮点) | 未知 → 浮点 | HUD_Race_Loop ip=0x165c1 | 压栈已对齐 |
- **L235** | 85 iclamp | 14 | pushframe[1] → push常量(整数) → 减表达式 | 槽位tag4 → 整数 → 推断值 | putBAfterAInArray ip=0x1f145 | 压栈已对齐 |
- **L236** | 143 XML_DeleteChildren | 2 | pushframe[3] | 槽位tag4 | StartlistEditor_OnLoadStartList ip=0x233131 | 压栈已对齐 |
- **L237** | 217 Column_GetName | 1 | 未对齐 调用返回候选 → push常量(整数) | 未知 → 整数 | NewFastListFormExt ip=0x110c45 | 仍缺 1 项 |
- **L238** | 237 Join_iListFind | 27 | 调用返回候选 → pushglobal[643] → pushframe[9] → pushframe[0] | 未知 → 槽位tag4 → 槽位tag4 → 槽位tag4 | CreateSubsetNextRaceFromCyclist ip=0x90983 | 压栈已对齐 |
- **L239** | 252 Join_iAdd | 3 | 调用返回候选 → pushglobal[642] → 取值候选 → push常量(整数) | 未知 → 槽位tag4 → 未知 → 整数 | Dialbox_StaffProlonger_OnClickId ip=0x2238c7 | 压栈已对齐 |
- **L240** | 259 DatabaseSubset_Clear | 124 | pushframe[2] | 槽位tag4 | GetTeamNumCyclist ip=0x8ac19 | 压栈已对齐 |
- **L241** | 269 Query_Constructor | 345 | pushframe[6] | 槽位tag4 | New_Inrace_Info_Popup_ProfilePanel ip=0x6cae3 | 压栈已对齐 |
- **L242** | 271 Query_Select | 714 | 未对齐 调用返回候选 | 未知 | New_Inrace_Info_Popup_ProfilePanel ip=0x6cb1a | 仍缺 1 项 |
- **L243** | 272 Query_SetRootOperator | 229 | pushframe[7] → pushglobal[665] | 槽位tag4 → 槽位tag4 | New_Inrace_Info_Popup_ProfilePanel ip=0x6cb39 | 压栈已对齐 |
- **L244** | 273 Query_GetRootOperator | 110 | pushframe[4] | 槽位tag4 | ComputePodiumRankings ip=0x7e72e | 压栈已对齐 |
- **L245** | 288 Table_GetRow | 6 | pushframe[2] → push常量(整数) → push常量(整数) → pushglobal[641] → pushglobal[642] | 槽位tag4 → 整数 → 整数 → 槽位tag4 → 槽位tag4 | FindTeamRaceKey ip=0x8b601 | 压栈已对齐 |
- **L246** | 291 Query_SelectWhereIntDifferent | 2 | pushframe[4] → pushframe[0] → pushframe[1] | 槽位tag4 → 槽位tag4 → 槽位tag4 | FastListForm_FilterByIntDifferent ip=0xb6729 | 压栈已对齐 |
- **L247** | 295 Query_SelectWhereIntLessThan | 5 | pushframe[6] → pushframe[0] → 加表达式 | 槽位tag4 → 槽位tag4 → 推断值 | FastListForm_FilterByIntBetween ip=0xb68bc | 压栈已对齐 |
- **L248** | 301 Join_Constructor | 18 | pushglobal[10973] → pushstr[4180] | 槽位tag4 → 字符串 | GetServerString ip=0x9ffb8 | 压栈已对齐 |
- **L249** | 736 DebugAIForceFall | 1 | pushframe[0] | 槽位tag4 | I_DebugAIForceFall ip=0x2027f5 | 压栈已对齐 |
- **L250** | 743 CyclistIsElectronAndHasTypeToShow | 1 | 取值候选 | 未知 | GetCyclistTypeDebugColor ip=0x4845a | 压栈已对齐 |
- **L251** | 749 CyclistIsPuncherAndHasTypeToShow | 1 | 取值候选 | 未知 | GetCyclistTypeDebugColor ip=0x486e8 | 压栈已对齐 |
- **L252** | 815 GameManager_fStarValueToAbility | 4 | pushframe[17] → pushglobal[631] | 槽位tag4 → 槽位tag4 | Tab_Transferts_PreContract_FilterSearch ip=0x2dd769 | 压栈已对齐 |
- **L253** | 841 GetIntArrayData | 5 | 未对齐 索引表达式 → 取值候选 → push常量(整数) | 推断值 → 未知 → 整数 | NewDialbox_OptionMenu ip=0x22474e | 仍缺 1 项归属（超出） |
- **L254** | 897 EquipmentsPreraceInit | 4 | 调用返回候选 | 未知 | System_CM5_OnSimulateRace ip=0x21b0e3 | 压栈已对齐 |
- **L255** | 904 GameManager_GetEquipmentRatioScore | 13 | pushframe[0] → pushframe[4] → pushframe[2] | 槽位tag4 → 槽位tag4 → 槽位tag4 | SommeEquipmentEval_GetRatio ip=0xdb658 | 压栈已对齐 |
- **L256** | 932 fn_bRessourceManager_UpdateCdiFile | 1 | 无参 | 无参 | SaveDatabase ip=0x203e03 | 压栈已对齐 |
- **L257** | 970 GameManager_GetStageDistance | 7 | pushframe[1] | 槽位tag4 | LobbyNextRace_DatabaseSync ip=0x1f501a | 压栈已对齐 |
- **L258** | 975 GameManager_GetStageTypeName | 2 | 调用返回候选 | 未知 | SendNextStageStat ip=0x3e9fce | 压栈已对齐 |
- **L259** | 979 GameManager_GetSprintName | 6 | 取值候选 → 加表达式 | 未知 → 推断值 | NewTTRankingComponent ip=0x5bcdd | 压栈已对齐 |
- **L260** | 981 GameManager_GetSprintPos | 2 | 取值候选 → pushframe[4] | 未知 → 槽位tag4 | LandmarkManager_ComputeNextLandmarkEvent ip=0x7fcd9 | 压栈已对齐 |
- **L261** | 1049 GameManager_IsDetailedSimulationRace | 3 | pushframe[13] | 槽位tag4 | NotifyRaceStart ip=0x207b1b | 压栈已对齐 |
- **L262** | 1060 GameManager_SetTrainerAndExercise | 3 | 取值候选 → pushframe[0] | 未知 → 槽位tag4 | CustomFieldCyclistComboBox_OnComboBoxReturnID ip=0xc5512 | 压栈已对齐 |
- **L263** | 1085 GameManager_SponsorAcceptContract | 1 | 取值候选 → pushframe[5] | 未知 → 槽位tag4 | SponsorProspecting_OnDialboxReleased ip=0x2b7024 | 压栈已对齐 |
- **L264** | 1100 GameManager_RemoveSponsorObjective | 1 | pushframe[0] | 槽位tag4 | SponsorObjectiveTab_RemoveObjectiveDatabaseRow ip=0x2add24 | 压栈已对齐 |
- **L265** | 1121 StressTestFormatString | 1 | 无参 | 无参 | UnitTesting_OnClick ip=0x4455bf | 压栈已对齐 |
- **L266** | 1138 GameManager_GetMaxAllowedFronts | 1 | 调用返回候选 | 未知 | NewMonthly_Calendar ip=0x3383df | 压栈已对齐 |
- **L267** | 1189 GameManager_DecriptFameScoutWorkload | 4 | pushframe[4] → pushframe[5] | 槽位tag4 → 槽位tag4 | CustomFieldScoutWorkbar_Select ip=0xeff22 | 压栈已对齐 |
- **L268** | 1219 GameManager_fGetPotentialTypeRider | 12 | 未对齐 索引表达式 → pushframe[0] → pushglobal[9081] | 推断值 → 槽位tag4 → 槽位tag4 | Radar_AddPotCyclist ip=0x1d3eab | 仍缺 1 项归属（超出） |
- **L269** | 1223 GameManager_iGetLastStageFinishOfRace | 10 | 调用返回候选 | 未知 | Viewport_InitCyclistInfo ip=0x1a9fe | 压栈已对齐 |
- **L270** | 1236 DateYMD_GetCurrentMonth | 21 | 无参 | 无参 | GetNormalizedDate ip=0x9b89e | 压栈已对齐 |
- **L271** | 1237 DateYMD_GetCurrentDay | 10 | 无参 | 无参 | GetNormalizedDate ip=0x9b889 | 压栈已对齐 |
- **L272** | 1240 DateYMD_AddMonth | 16 | 调用返回候选 → pushglobal[10614] | 未知 → 槽位tag4 | New_Popup_Progression ip=0x1627c2 | 压栈已对齐 |
- **L273** | 1255 DateYMD_NextWeek | 6 | pushframe[4] | 槽位tag4 | StaffScout_OnFieldBuilderClickId ip=0x2928bd | 压栈已对齐 |
- **L274** | 1278 GameManager_SkillTree_MentalBonus | 3 | 无参 | 无参 | NewDialbox_ProcyclistInscriptionSkillUse ip=0x252079 | 压栈已对齐 |
- **L275** | 1294 GameManager_GetNextCyclistObjective | 4 | pushframe[0] → pushglobal[9381] | 槽位tag4 → 槽位tag4 | Generic_CustomCompare ip=0x9234d | 压栈已对齐 |
- **L276** | 1310 GameManager_iGetRemainingTarget | 4 | pushglobal[9465] | 槽位tag4 | ProCyclist_Training_OnRefresh ip=0x41bbac | 压栈已对齐 |
- **L277** | 1379 IRC_SelectCyclistInWindow | 1 | push常量(整数) → 取值候选 → 取值候选 → 取值候选 → 取值候选 | 整数 → 未知 → 未知 → 未知 → 未知 | Viewport_MouseMove ip=0x19312 | 压栈已对齐 |
- **L278** | 1395 IRC_GetInTeamSortedCyclistIndexInTeam | 10 | 取值候选 → pushframe[2] | 未知 → 槽位tag4 | RoadTeamManagerSortMode ip=0x1ecf3 | 压栈已对齐 |
- **L279** | 1397 IRC_GetCyclistClassificationValue | 6 | pushframe[0] → pushframe[4] | 槽位tag4 → 槽位tag4 | RiderRanking_UpdateCyclist ip=0x63fab | 压栈已对齐 |
- **L280** | 1422 IRC_GetGroupName | 6 | pushframe[4] | 槽位tag4 | displayGroup ip=0x1e601 | 压栈已对齐 |
- **L281** | 1427 IRC_GetActiveGroupIndex | 1 | 未对齐 索引表达式 | 推断值 | BreakawayGroupStatus_ForwardLoop ip=0x613eb | 仍缺 1 项归属（超出） |
- **L282** | 1445 IRC_GetNbSprints | 1 | 未对齐 pushframe[1] | 槽位tag4 | RoadRiderPanelManager_SendSprintEventInfo ip=0x25a9d | 仍缺 1 项归属（超出） |
- **L283** | 1449 IRC_SetSprintClassification | 1 | pushframe[1] → pushframe[5] → pushframe[3] | 槽位tag4 → 槽位tag4 → 槽位tag4 | System_CM5_OnNewSprintEvent ip=0x21a473 | 压栈已对齐 |
- **L284** | 1453 IRC_GetSprintDeltaTimeFromCyclist | 2 | 取值候选 → 取值候选 | 未知 → 未知 | ITTRiderPanel_Loop ip=0x3ff1a | 压栈已对齐 |
- **L285** | 1458 IRC_GetEndOfRace | 9 | 无参 | 无参 | BreakawayGroupStatus_ForwardLoop ip=0x61461 | 压栈已对齐 |
- **L286** | 1466 IRC_GetActiveCyclistSplineAngle | 1 | 未对齐 取值候选 → pushstr[2050] → push常量(浮点) → 取值候选 | 未知 → 字符串 → 浮点 → 未知 | RoadRiderStatus_Refresh ip=0x37481 | 仍缺 3 项归属（超出） |
- **L287** | 1485 IRC_SkillTree_GetFallRisk | 1 | 未对齐 取值候选 | 未知 | RaceKamikazeSlider_ShowSlider ip=0x4d618 | 仍缺 1 项归属（超出） |
- **L288** | 1500 IRC_GetCyclistFutureEffort | 2 | 取值候选 | 未知 | RoadOrderPanel_UpdateCyclist ip=0x2cc36 | 压栈已对齐 |
- **L289** | 1510 IRC_GetCyclistMaxYellow | 5 | pushframe[0] | 槽位tag4 | AIPlus_Box_Energybar_Update ip=0xea52 | 压栈已对齐 |
- **L290** | 1538 IRC_IsGroupControlledByCoopHuman | 2 | 取值候选 → pushframe[6] | 未知 → 槽位tag4 | RoadRiderPanelManager_Loop ip=0x1e3b5 | 压栈已对齐 |
- **L291** | 1556 IRC_SetFixedCameraToCheckPoint | 3 | pushframe[6] | 槽位tag4 | StageInfo_FocusOnNextSprint ip=0x4bb4d | 压栈已对齐 |
- **L292** | 1597 IRC_GetCyclistDistanceFormStart | 1 | 调用返回候选 | 未知 | Inrace_Info_Popup_EventPanel_OnSendInRaceInfo ip=0x6b25f | 压栈已对齐 |
- **L293** | 1605 GameOption_RoundRDC_Effect | 1 | 未对齐 取值候选 → pushstr[2050] → pushstr[11546] → pushframe[1] | 未知 → 字符串 → 字符串 → 槽位tag4 | Window_GameOptions_OnCommitValue ip=0x24964c | 仍缺 3 项归属（超出） |
- **L294** | 1606 GameOption_DecodeRDC_Effect | 2 | 调用返回候选 | 未知 | Window_GameOptions_SetPreference ip=0x24cbfb | 压栈已对齐 |
- **L295** | 1607 GameOption_EncodeRDC_Effect | 2 | 未对齐 pushframe[3] → pushstr[11577] → 取值候选 | 槽位tag4 → 字符串 → 未知 | Window_GameOptions_SaveOption ip=0x24e465 | 仍缺 2 项归属（超出） |
- **L296** | 1609 OptionLibrary_GetIntOption | 40 | pushglobal[10927] | 槽位tag4 | ShowPauseAtStartOfRace ip=0x11a06 | 压栈已对齐 |
- **L297** | 1662 GetMySeasonTeamU23Id | 6 | 无参 | 无参 | CustomFieldCheckBoxCalendar_Click ip=0xd7707 | 压栈已对齐 |
- **L298** | 1664 GameManager_ReInitAllSeasonProgram | 2 | 调用返回候选 | 未知 | Dialbox_PlannerValidate_Validate ip=0x251e9b | 压栈已对齐 |
- **L299** | 1665 GameManager_GetTeamSeasonProgram | 1 | 调用返回候选 → pushframe[1] | 未知 → 槽位tag4 | CyclistSeasonProgram_GetTeamSeasonProgram ip=0xa1b | 压栈已对齐 |
- **L300** | 1673 GameManager_ResetSeasonProgram | 2 | 无参 | 无参 | Dialbox_PlannerValidate_Validate ip=0x251e32 | 压栈已对齐 |
- **L301** | 1744 Server_SendRaceProgress | 1 | pushframe[4] → 取值候选 | 槽位tag4 → 未知 | RaceNotifier_Loop ip=0x63257 | 压栈已对齐 |

<a id="summary"></a>

## 小结

### 已确认规则

三张调用汇表有交集，未作为三批独立调用点相加；参数个数回对字典，类型和顺序保留原等级。

### 关键函数 RVA

[未解决] 本组无可核对的具名原生 RVA 对；VM 指令地址、Chk 文件偏移和裸值不代填。

### EXT 桥接状态

[未解决] 未按明确编号检出可核对的 EXT 绑定；函数同名或 VM 调用点不构成注册证明。

### 未解决项清单

原件未单列可提取的未决项，不能解释为全部闭环。
