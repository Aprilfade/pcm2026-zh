# PCM26 原生机制 · 累计研究摘要

**6,993 个文件，11 个重复件，6,982 份独立内容，其中独立报告 6,615 篇**。按 M、N、V、PDB 编号、补遗顺序归档，共 407 组。

[45 域](#domains) · [未解决 Top](#open) · [N 与历史分段](#history) · [两份基线及冲突](lanes/BASELINES.md) · [V 与 EXT](lanes/BRIDGES.md) · [全量来源](lanes/SOURCES.tsv)

## 口径

快照以来源清单 SHA-256 `62ed8a4edc1ab0e4868d760ae8f3313c0c1a87b587dfc7c631d6c4ff5f3abbe9` 标识。A 是 pcm32/native；V 是其同级 vm_ext；B 是项目 build。全量逐文件读入、按段落和标记自动抽取，另对机制、指令及冲突做专题复核；不是逐句人工核签，也不是实机验证。

原件 SHA 与去 BOM、CRLF 转 LF 后的内容 SHA 并列；仅后者相同才合并。不合并措辞、路径脱敏或断点有差异的记录。L 为源文件物理行号。归档保留原结论及未决段，旧格式补录章节首段、证据和后续，转义链接并遮去本机路径、会话和账号。原文中的异常控制符记作 ⟦U+码位⟧，如 J-ITER-00026:L50，不推测原应为何字符。

| 组 | 文件 | 独立内容 | 报告 | [直接] | [强推断] | [假设] | [未解决] |
|---|---:|---:|---:|---:|---:|---:|---:|
| M | 4056 | 4056 | 3966 | 8996 | 3538 | 287 | 5139 |
| N | 1675 | 1675 | 1675 | 3446 | 1329 | 2 | 2095 |
| V | 298 | 298 | 295 | 295 | 0 | 0 | 0 |
| B | 964 | 953 | 679 | 1527 | 467 | 9 | 274 |
| 合计 | 6993 | 6982 | 6615 | 14264 | 5334 | 298 | 7508 |

其余独立内容：桥接 90、总表 3、交接 6、补充 1、资料 17、迭代 245、未完成 5。显式等级按结论区方括号/方头括号次数统计，直接证据并入直接，排除可识别的分级说明。D、英文标题、混合标注、无标记和单独的后续段不擅自换级。频数不是互斥命题数。

PDB 早期按员工报告计第 1 篇；索引所列 138、139、140、144、146、147、149 无标准报告，不补造。附录 M 是工作台迭代，非原生 M。专题 V 只计专篇，三张汇表不叠加。

## 版本与对照

- 旧证据库 26869579：DLL `1ab4170a56541b1e3ae3a97c519997e5911cac38eff5e43f502bf06254f26e0e`，PDB GUID `35c633fb-40c2-4b97-a168-d33a3331c43c`，Age 1。B 各篇以自身版本为准。
- M/N 证据索引样本 27476508：DLL `0f636ec26f95839a75ea0868389c9f9405f2ac7a618d3977fe45058e385398d4`。原生 RVA、文件位置和 VM 偏移分列；跨版等址不等于实现不变。
- 244 份 B 记录有已被新批次覆盖的函数，逐篇标出具名依据；同名多址或地址有异单列。对照旧表 295 个 EXT、1397 个符号，13 个名址对需区别。新批次摘录：全文相符 503、基线截断，前缀相符 1。
- 线性解码 Chk，V 对应 12,232 个静态点；桥接候选 1532 行。存在脚本调用不等于原生绑定已证。**与旧结论冲突**：挂载时序、Join 调用点、CheckDate 多址、签约入口名和旧 EXT 编号，见[双方证据](lanes/BASELINES.md#changes)。

<a id="domains"></a>

## 45 域

每域列一条可回查的直接观察；未解决栏限定于所引路径。点域名查看全部报告和小结。建议均为设计假设。

| 域 | 已确认规则 | 未解决项 | 可做 Mod 的机会 |
|---|---|---|---|
| [M01 AI 进攻决策与追击时机](lanes/M01.md#summary) | [直接] CanContinueAttack 检查两个浮点值、状态 11/12 和两类 Marlou 否决条件。 [Phase_M01-0001](lanes/M01.md#p-c5bfc0bb7e4b0b) | [未解决] 继续进攻的门槛不能替代首次发动公式；两项浮点量的单位未定。 | [假设] 按已证否决条件做进攻复盘，不输出成功率。 |
| [M02 突围合作与轮换领骑](lanes/M02.md#summary) | [直接] SetBreakawayVisibility_TV 遍历集团成员，按分支计算浮点值并间接调用。 [Phase_M02-0001](lanes/M02.md#p-6bc71e9e02418f) | [未解决] 可见性分支不等于停止轮换的阈值。 | [假设] 分别展示突围曝光与领骑事件。 |
| [M03 横风阵与赛道风力影响](lanes/M03.md#summary) | [直接] SynchronizeWithClients 将风力对象序列化，再向 VM 传递缓冲区。 [Phase_M03-0001](lanes/M03.md#p-9b697caca6180c) | [未解决] 传输链不证明横风分裂判定、角度或单位。 | [假设] 叠加风向与路段，先校验坐标系。 |
| [M04 冲刺火车与终点前选位](lanes/M04.md#summary) | [直接] CanTrainReturnForStageVictory 的布尔结果控制后续冲刺点查询。 [Phase_M04-0001](lanes/M04.md#p-a9a8f38a21dfab) | [未解决] 该调用点不能解释完整队列、距离和换位规则。 | [假设] 显示冲刺点与回接条件的分步记录。 |
| [M05 蓝条能量管理与功率分配](lanes/M05.md#summary) | [直接] 0x5fcad0 经跟随限功率、延迟估计和随机调用，向对象 +0xad4 写单精度值。 [Phase_M05-0001](lanes/M05.md#p-e6de5763deb5b1) | [未解决] 对象内写入是否等于界面蓝条，尚缺消费链。 | [假设] 对照功率限制与体能读数的时间线。 |
| [M06 集团分组与集团记忆决策](lanes/M06.md#summary) | [直接] Simplify 按浮点比较、索引及关联整数筛选，再调用 RemoveState 删除节点状态。 [Phase_M06-0001](lanes/M06.md#p-8bd6da9e153953) | [未解决] 图状态删除与集团实际分裂、合并的对应关系未定。 | [假设] 按状态移除原因回放集团变化。 |
| [M07 摔车、爆胎与赛道随机事件](lanes/M07.md#summary) | [直接] InitFactory 分别查询无事件、摔车和爆胎管理器的类标识。 [Phase_M07-0001](lanes/M07.md#p-e69bfaf59f6ec4) | [未解决] 工厂注册不能给出发生概率和难度系数。 | [假设] 按事件类型做频率统计，单列观察样本数。 |
| [M08 个人与团队计时赛配合](lanes/M08.md#summary) | [直接] FindSpecialRoles 逐车检查，经 UpdateRoleUsingSlider 转入功率路径。 [Phase_M08-0001](lanes/M08.md#p-611d4e18233b6a) | [未解决] 滑杆到实际出力的换算及个人、团体差异仍需拆分。 | [假设] 比较计时赛角色与实际功率。 |
| [M09 比赛战术指令与努力度下发接口](lanes/M09.md#summary) | [直接] 指令 6、7、8 各有攻击分支；第三参数按有符号正数归一化开关。 [Phase_M09-0001](lanes/M09.md#p-1700767abb67f8) | [未解决] 普通位设置与队友联动并非所有指令的通用语义。 | [假设] 在战术回放标出开关变化和联动。 |
| [M10 模拟比赛引擎与快速模拟规则](lanes/M10.md#summary) | [直接] QuickSimulate 的一条分支先调用 Simulate，再生成模拟消耗数据。 [Phase_M10-0001](lanes/M10.md#p-ec6043b4197cab) | [未解决] 分支先后不证明快速模拟与逐帧比赛共用概率分布。 | [假设] 对照两种赛果的消耗统计。 |
| [M11 财政收支与赛事奖金结算](lanes/M11.md#summary) | [直接] 财政控制台处理金额符号，调用带日期的财政操作及数据库同步。 [Phase_M11-0001](lanes/M11.md#p-001dee2f01aad8) | [未解决] 控制台路径不证明赛事奖金来源；月薪另见 M11-0039 与基线 §16。 | [假设] 将工资、主动调整与奖金分账展示。 |
| [M12 董事会/经理满意度考核](lanes/M12.md#summary) | [直接] ComputeObjectives 包含整数读取、结果等于 1 的判断及内部状态清零。 [Phase_M12-0001](lanes/M12.md#p-d02d09a5504b1e) | [未解决] 清零的对象状态不是完整满意度权重。 | [假设] 按周追踪目标与满意度的变化。 |
| [M13 职员团队雇佣与工资](lanes/M13.md#summary) | [直接] ComputeCoachCaracsWage 有批量遍历与 ConvertToStaff 两处直接调用。 [Phase_M13-0001](lanes/M13.md#p-3233b8cf9b7d85) | [未解决] 工资计算与雇佣资格、实际扣款须分开。 | [假设] 比较教练转换前后薪资，不提交雇佣。 |
| [M14 教练分配与训练指导](lanes/M14.md#summary) | [直接] GetCoachTrainingModifier 和 ChangeTrainerRole 都调用 FindCoachRelation。 [Phase_M14-0001](lanes/M14.md#p-f1d89a641186b2) | [未解决] 同一查询入口不能推出修正系数或训练净收益。 | [假设] 列出教练分配关系及缺失项。 |
| [M15 车队排阵与车队综合管理](lanes/M15.md#summary) | [直接] LogMultiTeamValues 在特定条件下遍历节点并记录车队评价。 [Phase_M15-0001](lanes/M15.md#p-d77b0f74aadbf6) | [未解决] 记录评价不代表阵容优先级或决策权重。 | [假设] 并列展示车队评价与实际参赛阵容。 |
| [M16 赞助商预算与合同生成](lanes/M16.md#summary) | [直接] InitTeamBudgets 对年度运营成本做单精度乘法、截断、千位及边界处理，再更新赞助预算。 [Phase_M16-0001](lanes/M16.md#p-ef04b5af315ed3) | [未解决] 初始化路径不代表每次续约报价；另核对 J 专项。 | [假设] 提供逐步取整的预算预览。 |
| [M17 赞助商赛季目标生成与达成](lanes/M17.md#summary) | [直接] iGetObjectiveRacePts 的正常返回为 1、2、3，GenerateObjectiveRace 使用其结果。 [Phase_M17-0001](lanes/M17.md#p-554631231a4ead) | [未解决] 返回分档不能直接当作最终奖励或权重。 | [假设] 标注赞助目标的候选档与达成记录。 |
| [M18 培养投资与属性加成](lanes/M18.md#summary) | [直接] NotifyLoadGame 逐行取键，LoadInvestmentCyclist 先检查键有效性。 [Phase_M18-0001](lanes/M18.md#p-dcf56ee59f2753) | [未解决] 加载有效性与投资加成的可叠加性是两个问题。 | [假设] 只读核查培养投资与记录关联缺口。 |
| [M19 个人训练排程与时间块](lanes/M19.md#summary) | [直接] Save 在 0x46153f 调用 EncodeTraining，入口 0x4642a0。 [Phase_M19-0001](lanes/M19.md#p-272f83914ff487) | [未解决] 编码入口不提供训练排程和覆盖时机的全部约束。 | [假设] 对照保存与读档后的周计划。 |
| [M20 训练营效果与成本](lanes/M20.md#summary) | [直接] GetTrainingStageObject 按 2、1、9、8 及默认分支分派；日推进有按日期付款路径。 [Phase_M20-0001](lanes/M20.md#p-e80d5b444a9d08) | [未解决] 分派值的业务枚举、付款周期及 EXT 1253 映射需分证。 | [假设] 列明训练营日期、付款与未定项。 |
| [M21 体能曲线与峰值目标](lanes/M21.md#summary) | [直接] CreateNewU23 有按键检查、条件新增、体能档案复位及峰值初始化链。 [Phase_M21-0001](lanes/M21.md#p-c5f31fd0dc1210) | [未解决] U23 初始化不代表所有生涯阶段重算峰值。 | [假设] 展示初始化后峰值与周曲线的差异。 |
| [M22 潜力、周进步与加点上限](lanes/M22.md#summary) | [直接] NewLevelTest 比较阈值计数，上升或下降分别传 1 或 0 调 ComputeProgressionLevel，相等跳过。 [Phase_M22-0001](lanes/M22.md#p-6140aa31033471) | [未解决] 阈值变化方向不直接给出周增长概率或属性上限。 | [假设] 按跨档方向解释能力变化。 |
| [M23 疲劳累积与恢复](lanes/M23.md#summary) | [直接] SkillTree_TrainingFatigueIncrease 有四组分段分支和共用清零返回路径。 [Phase_M23-0001](lanes/M23.md#p-59ecf6de922d80) | [未解决] 该分支不等于总疲劳或日恢复公式。 | [假设] 区分技能、训练、赛段疲劳来源。 |
| [M24 伤病与疾病发生、时长、康复](lanes/M24.md#summary) | [直接] FindRandomInjuryBlessure 先判门槛，再按约 0.4、0.7、0.9 分档，计算时长并设置伤病。 [Phase_M24-0001](lanes/M24.md#p-2514756b9c2082) | [未解决] 分档边界不等于无条件受伤概率。 | [假设] 按档展示历史时长，不预测个体发病率。 |
| [M25 青年车手生成与初始潜力](lanes/M25.md#summary) | [直接] PreInit 依选项决定是否调用 InitRandomPotentials，两路均调用 InitLimitCharac。 [Phase_M25-0001](lanes/M25.md#p-b931ed76946e62) | [未解决] 共用上限初始化不证明所有新车手使用相同潜力分布。 | [假设] 展示随机潜力开关对初始化路径的影响。 |
| [M26 升级与经验获取](lanes/M26.md#summary) | [直接] 0xeeab0 读取两个整数并查询 fGetLevelUpTypeRiderRatio，成功时写出单精度结果。 [Phase_M26-0001](lanes/M26.md#p-8f044f645b393a) | [未解决] 返回值与实际经验奖励的换算未由这一调用证明。 | [假设] 将升级比例读数与经验流水分栏。 |
| [M27 技能树结构与购买消耗](lanes/M27.md#summary) | [直接] SkillTree_BuySkill 读取等级并请求加 1，再按技能 4、2、6、3 分支。 [Phase_M27-0001](lanes/M27.md#p-37c3f1b887a4b5) | [未解决] 请求加级不证明扣点已完成或全部先决条件。 | [假设] 购买前列出等级变化及已证前置条件。 |
| [M28 主将诉求与队友关系](lanes/M28.md#summary) | [直接] LeaderRequests::Init 调用 UpdateTeamCyclistsSubset，清空子集后重建查询。 [Phase_M28-0001](lanes/M28.md#p-c2bb4269a10659) | [未解决] 子集筛选与诉求是否满足、是否发信不能等同。 | [假设] 追踪诉求、队友变化与通知时间。 |
| [M29 士气与比赛日感受](lanes/M29.md#summary) | [直接] GameProcess_Moral::PreRace 展现有序查找、缺键分支和对象内写入。 [Phase_M29-0001](lanes/M29.md#p-dcac5f4c22cd97) | [未解决] 不能仅凭字段值把士气等同于比赛日感受。 | [假设] 分项呈现士气事件与比赛日状态。 |
| [M30 车手人气与声望增长](lanes/M30.md#summary) | [直接] GetCyclistPopularityLevel 把浮点值分为 0 至 9；本地化路径以等级索引取值。 [Phase_M30-0001](lanes/M30.md#p-041e0d5a446d6c) | [未解决] 显示等级不能反算每项赛事的人气增量。 | [假设] 显示跨档历史和原始值来源。 |
| [M31 退役机制与生涯档案](lanes/M31.md#summary) | [直接] 合同过程 ProceedRetirements 有条件地调用投资过程的同名函数。 [Phase_M31-0001](lanes/M31.md#p-37aa29819c99ed) | [未解决] 这条清理路径不证明退役判定、全部归档次序。 | [假设] 列出退役前的合同和投资关联。 |
| [M32 赛历安排与赛事准入](lanes/M32.md#summary) | [直接] FillVariants 遍历国家队锦标赛集合，逐项调用 UpdateWorldCountry。 [Phase_M32-0001](lanes/M32.md#p-6826313bb4706c) | [未解决] 更新举办信息与准入规则分属不同证据。 | [假设] 将赛历冲突与准入提示分开。 |
| [M33 比赛报名、邀请与参赛资格](lanes/M33.md#summary) | [直接] iValidateInvitationNegociation 读取浮点量，进行三档选择和阈值比较。 [Phase_M33-0001](lanes/M33.md#p-d704bdb7ea6f09) | [未解决] 返回分支到最终邀请状态还需核对消费者。 | [假设] 显示报名状态的逐步变更。 |
| [M34 赛前阵容准备与号码布分配](lanes/M34.md#summary) | [直接] PrepareStage 包含 PrepareTeamForStage 调用，前者可见 195 条指令。 [Phase_M34-0001](lanes/M34.md#p-5c40faf5df3c35) | [未解决] 下游窗口不足以还原完整号码分配。 | [假设] 先做阵容完整性与号码重复检查。 |
| [M35 积分、排名与赛果结算](lanes/M35.md#summary) | [直接] ClassificationEndStage 经前置检查后更新、存储分类成绩，随后处理成就和同步。 [Phase_M35-0001](lanes/M35.md#p-a2c8139f88b162) | [未解决] 先后关系不说明全部计分系数或并列规则。 | [假设] 把赛段结果、存储成绩和总榜分开核对。 |
| [M36 国家锦标赛与国家队选拔](lanes/M36.md#summary) | [直接] 单队预选中，国家队信号结果与计算值相等时调用 ChangeNationalInvitationState。 [Phase_M36-0001](lanes/M36.md#p-dbbdebdd25a55f) | [未解决] 相等分支不是最终名单或完整资格判定。 | [假设] 按预选、响应和邀请状态分阶段展示。 |
| [M37 途中冲刺积分与年度之星奖项](lanes/M37.md#summary) | [直接] GetBonusValue 按条件和下标读整数，未命中或超过上界返回 0。 [Phase_M37-0001](lanes/M37.md#p-6eac6df8eb52bc) | [未解决] 零值不区分缺失与实际零奖励，也不能推出年度奖项规则。 | [假设] 奖励明细标出缺行和越界。 |
| [M38 球探派遣与领土观察](lanes/M38.md#summary) | [直接] CScout::log 遍历对象记录、选择等级标签、读取姓名并格式化文本。 [Phase_M38-0001](lanes/M38.md#p-8888f9d92ebafb) | [未解决] 日志展示不是球探派遣及观测值更新证据。 | [假设] 对照派遣记录与已知度的变化。 |
| [M39 知识与观察度迷雾系统](lanes/M39.md#summary) | [直接] Knowledge::EndStage 两条 AddKnwl 分支分别传入基数和三倍基数。 [Phase_M39-0001](lanes/M39.md#p-f1f92f18f4fbaa) | [未解决] 传入量不等于最终净增量，须核查限幅与后处理。 | [假设] 对照请求增量与观测前后差值。 |
| [M40 生涯事件与日常特殊事件](lanes/M40.md#summary) | [直接] GetAllEventDate 收集满足日期条件的事件指针，供多个日推进及一个月推进函数使用。 [Phase_M40-0001](lanes/M40.md#p-5970265d29b557) | [未解决] 候选集不保证每个事件都被执行或只执行一次。 | [假设] 列出事件日期与实际触发记录。 |
| [M41 新闻生成、参数标签与投递](lanes/M41.md#summary) | [直接] GM2_News::Send 调用 CheckNews，通过后进入新增记录和整数写入。 [Phase_M41-0001](lanes/M41.md#p-21acb94abd15dc) | [未解决] 写入与收件箱实际呈现、标签替换分别验收。 | [假设] 跟踪通知去重、日期和缺失标签。 |
| [M42 AI 球队转会引援与选秀模拟](lanes/M42.md#summary) | [直接] FindAvailableCyclists 直接调用 GetCyclistInterestBase，后者入口 0x498250。 [Phase_M42-0001](lanes/M42.md#p-b5bef25cb099b0) | [未解决] 基础兴趣不等于最终签约概率或选秀决定。 | [假设] 将候选、兴趣、报价和签约分栏。 |
| [M43 自定义难度与游戏规则系数](lanes/M43.md#summary) | [直接] CustomOption_bRandomFitnessEnabled 控制 OneOff::Init 是否进入随机取值。 [Phase_M43-0001](lanes/M43.md#p-51168ebe9e7a87) | [未解决] 单场随机开关不证明生涯难度的统一乘数。 | [假设] 注明各项选项的生效模式与时点。 |
| [M44 能力评分、星级与档次划分](lanes/M44.md#summary) | [直接] GetCyclistCategoryFromRank 用两个整数查询，阈值含等号，正常返回 1 至 12。 [Phase_M44-0001](lanes/M44.md#p-f796ddd804884d) | [未解决] 等级与星级显示的对应、缺键回退应独立验证。 | [假设] 提供临界值与缺键说明。 |
| [M45 读档生命周期与 Mod 挂载点](lanes/M45.md#summary) | [直接] Training::NotifyLoadGame 有条件检查、配置读取、字符串解码及内存状态更新。 [Phase_M45-0001](lanes/M45.md#p-d07bbdeca2c642) | [未解决] 子系统加载不是通用挂载入口；Default 时序见冲突表。 | [假设] 检查读档前后状态差异和已验证挂载点。 |

<a id="open"></a>

## 未解决 Top 清单

按原未决、限制与后续段落涉及的独立报告数降序；同篇同主题只计一次，主题间有交叉。这是历史问题的覆盖面，不将措辞匹配等同于当前仍有这么多个缺陷。

1. [未解决] 对象、字段或枚举身份：5434 篇。[Phase_M01-0001:L101](lanes/M01.md#p-c5bfc0bb7e4b0b)、[Phase_M01-0002:L13](lanes/M01.md#p-976b4014c1da24)、[Phase_M01-0003:L143](lanes/M01.md#p-4ec94e7d469e71)。
2. [未解决] 调用关系及参数：5376 篇。[Phase_M01-0001:L301](lanes/M01.md#p-c5bfc0bb7e4b0b)、[Phase_M01-0002:L69](lanes/M01.md#p-976b4014c1da24)、[Phase_M01-0003:L5](lanes/M01.md#p-4ec94e7d469e71)。
3. [未解决] 读写及落盘时序：5119 篇。[Phase_M01-0001:L101](lanes/M01.md#p-c5bfc0bb7e4b0b)、[Phase_M01-0002:L88](lanes/M01.md#p-976b4014c1da24)、[Phase_M01-0003:L111](lanes/M01.md#p-4ec94e7d469e71)。
4. [未解决] 执行路径、分支或窗口不全：4898 篇。[Phase_M01-0001:L202](lanes/M01.md#p-c5bfc0bb7e4b0b)、[Phase_M01-0002:L433](lanes/M01.md#p-976b4014c1da24)、[Phase_M01-0003:L13](lanes/M01.md#p-4ec94e7d469e71)。
5. [未解决] 数值规则与单位：4610 篇。[Phase_M01-0001:L11](lanes/M01.md#p-c5bfc0bb7e4b0b)、[Phase_M01-0002:L88](lanes/M01.md#p-976b4014c1da24)、[Phase_M01-0003:L111](lanes/M01.md#p-4ec94e7d469e71)。
6. [未解决] VM 可达性与绑定：4453 篇。[Phase_M01-0001:L281](lanes/M01.md#p-c5bfc0bb7e4b0b)、[Phase_M01-0002:L456](lanes/M01.md#p-976b4014c1da24)、[Phase_M01-0003:L388](lanes/M01.md#p-4ec94e7d469e71)。
7. [未解决] 实机、UI 和游戏效果：4173 篇。[Phase_M01-0001:L312](lanes/M01.md#p-c5bfc0bb7e4b0b)、[Phase_M01-0002:L478](lanes/M01.md#p-976b4014c1da24)、[Phase_M01-0003:L410](lanes/M01.md#p-4ec94e7d469e71)。
8. [未解决] 时点、周期和先后：3741 篇。[Phase_M01-0001:L301](lanes/M01.md#p-c5bfc0bb7e4b0b)、[Phase_M01-0002:L69](lanes/M01.md#p-976b4014c1da24)、[Phase_M01-0003:L13](lanes/M01.md#p-4ec94e7d469e71)。

### 历史问题的闭环边界

- 报价如何转为工资：[Phase_221:L9](lanes/pdb/201-250.md#p-02c6603904d035) 原列未决。[直接] [Phase_222:L4](lanes/pdb/201-250.md#p-b3c72678646091)、L9、L11 给出报价行、0xA04 → 0x904 与 0xA0D → 0x90C；EXT 908 一参，原脚本点 0x3a5a9f。只闭合签约路径，不声称所有签约都会立刻付款。
- 何时激活：[Phase_222:L14](lanes/pdb/201-250.md#p-b3c72678646091) 原列分支未决。[直接] [Phase_223:L5](lanes/pdb/201-250.md#p-b582948f18bc6c) 至 L7 分开 0x907 置 1 与置 0，激活与待生效链接不同；[未解决] 不把该证据扩大为完整赛历规则。
- 个人模式正式生效：[Phase_N08-0001:L11](lanes/N08.md#p-ea55d5ea3a96a6) 原列未闭环。[直接] [Phase_N08-0001:L5](lanes/N08.md#p-ea55d5ea3a96a6)、原脚本 0x41fc45 和[指令表](lanes/BRIDGES.md#签约入口复核)定位 EXT 909 到 0x2d6050。[未解决] 月度提案到玩家确认的全路由不能只靠这条边。
- 战术参数：[Phase_M09-0001:L5](lanes/M09.md#p-1700767abb67f8) [强推断] 首参对象键；L11 的布尔化是 [直接]，不能反推首参类型，也不能把开关当滑杆。
- 日期辅助函数：[Phase_M20-0060:L257](lanes/M20.md#p-ae50f84b4fc256) [未解决] EXT 1253 是否到达其中任一 CheckDate。字典名、相近地址与日期词根均不足以闭环。

<a id="history"></a>

## N 专题与历史分段

- [N01 · 续约身份判定与现有合同的原生调用关系](lanes/N01.md#summary)：23 份。
- [N02 · 个人模式合同事件的双调用来源与界面入口初查](lanes/N02.md#summary)：46 份。
- [N03 · 谈判接受节点与判定链入口核查](lanes/N03.md#summary)：20 份。
- [N04 · 工资要求入口与薪资分档调用关系](lanes/N04.md#summary)：35 份。
- [N05 · 合同年限计算与到期处理的原生调用关系](lanes/N05.md#summary)：40 份。
- [N06 · 签约角色与角色评估的原生调用关系](lanes/N06.md#summary)：37 份。
- [N07 · 车队兴趣评估入口与合同偏好调用关系](lanes/N07.md#summary)：26 份。
- [N08 · 个人模式转会正式生效的原生调用入口](lanes/N08.md#summary)：27 份。
- [N09 · 合同激活与旧合同清理的原生入口及调用关系](lanes/N09.md#summary)：30 份。
- [N10 · 预合同逐月变化与通知静态复核](lanes/N10.md#summary)：70 份。
- [N11 · 合同忠诚与拒绝冷却静态研究](lanes/N11.md#summary)：23 份。
- [N12 · 转会验证原生调用入口与队伍人数限制线索](lanes/N12.md#summary)：26 份。
- [N13 · 预算变化入口与赞助预算计算链](lanes/N13.md#summary)：49 份。
- [N14 · 青年队续约入口与选秀调用关系](lanes/N14.md#summary)：39 份。
- [N15 · 退役计算与年度退役处理的原生调用关系](lanes/N15.md#summary)：39 份。
- [N16 · 候选筛选与 AI 球队意向名单的原生调用关系](lanes/N16.md#summary)：40 份。
- [N17 · 训练年度初始化、安排数据与日推进调用关系](lanes/N17.md#summary)：35 份。
- [N18 · 个人模式经验奖励与升级计算的原生调用关系](lanes/N18.md#summary)：27 份。
- [N19 · 潜力初始化、属性进步计算与原生调用入口](lanes/N19.md#summary)：39 份。
- [N20 · 疲劳累积与恢复的原生调用入口](lanes/N20.md#summary)：36 份。
- [N21 · 伤病创建入口与可参赛条件的原生调用关系](lanes/N21.md#summary)：38 份。
- [N22 · 状态变化与赛季目标的原生调用入口](lanes/N22.md#summary)：40 份。
- [N23 · 车手角色评价与排名处理的原生调用入口](lanes/N23.md#summary)：36 份。
- [N24 · 车队领袖类型与比赛战术规则的双入口](lanes/N24.md#summary)：32 份。
- [N25 · 比赛能量循环与补给调用关系复核](lanes/N25.md#summary)：8 份。
- [N26 · 国家队单队预选与名单人数调用关系](lanes/N26.md#summary)：54 份。
- [N27 · 比赛报名入口与车队邀请状态调用关系](lanes/N27.md#summary)：48 份。
- [N28 · 赛段结算入口与排名处理的直接调用关系](lanes/N28.md#summary)：32 份。
- [N29 · 积分与赛季排名的原生调用入口初核](lanes/N29.md#summary)：40 份。
- [N30 · 球探观察与知识等级更新的原生调用入口复核](lanes/N30.md#summary)：45 份。
- [N31 · 赞助目标与合同事件的原生调用关系](lanes/N31.md#summary)：39 份。
- [N32 · 时间推进与跨日事件的首批调用关系](lanes/N32.md#summary)：42 份。
- [N33 · 个人技能购买与技能等级调用关系](lanes/N33.md#summary)：33 份。
- [N34 · 车手士气影响插入与最大影响检查](lanes/N34.md#summary)：36 份。
- [N35 · 车手比赛日感受的赛段计算、个人计算与取值调用](lanes/N35.md#summary)：46 份。
- [N36 · 装备研发与属性加成静态研究](lanes/N36.md#summary)：28 份。
- [N37 · 赛历范围构建与不可参赛赛事的调用关系](lanes/N37.md#summary)：36 份。
- [N38 · 训练营安排判定与车手效果查询的原生调用证据](lanes/N38.md#summary)：35 份。
- [N39 · 经理满意度的周推进、目标计算与数据访问](lanes/N39.md#summary)：46 份。
- [N40 · 青年车手年度生成与潜力成长的原生调用关系](lanes/N40.md#summary)：49 份。
- [N41 · 主将队友诉求的反馈检查与新闻调用](lanes/N41.md#summary)：48 份。
- [N42 · 车手人气等级调用链与变化相关入口](lanes/N42.md#summary)：32 份。
- [N43 · 教练初始分配与训练修正共用关系查找函数](lanes/N43.md#summary)：41 份。
- [N44 · 模拟比赛与赛前准备的原生调用关系](lanes/N44.md#summary)：29 份。
- [N45 · 车手培养投入的车队类型评估、AI 分配与属性加成](lanes/N45.md#summary)：55 份。
- [V-index · VM 外部函数汇表](lanes/V-index.md#summary)：3 份。
- [001-050 · 员工过程同时实现 HireStaff 和 FireStaff。原报告 L33、34 分列入口，不能用解雇接口替代招聘。](lanes/pdb/001-050.md#summary)：55 份。
- [051-100 · 旧 Chk 记录起点为文件偏移 0xF1384，报告排除了 4/8/12/16 四种固定宽度；列为文件偏移，不是原生 RVA。](lanes/pdb/051-100.md#summary)：50 份。
- [101-150 · 961 个接口、4,498 条方法注册与 6,904 个函数头对齐。L30 区分回调确认和取消（8 不进入 FireStaff）。](lanes/pdb/101-150.md#summary)：46 份。
- [151-200 · 已挂载包的权重排序与挂载时序是两个问题。静态 Mount 权重规则见 L8–10；时序冲突另列。](lanes/pdb/151-200.md#summary)：56 份。
- [201-250 · ActiveContract 将 0x907 置 1、写回车手 0xB05 并清 0xB8C。未激活路径另走 L6；角色数据流见 Phase_222:L11。](lanes/pdb/201-250.md#summary)：50 份。
- [251-300 · ComputePhysicianWage 按 1E04 分支，闭区间 7–10、5–7、3–5 或 1–3 中的整数写 1E08。](lanes/pdb/251-300.md#summary)：50 份。
- [301-350 · 排序方向 −1 存到 +520；有效比较分支按方向相乘再右移，不能仅由界面行号推定行键。](lanes/pdb/301-350.md#summary)：50 份。
- [351-400 · 三职注册监听后按列 1 请求排序；滚动面板再区分相对行及原行，越界取键为 0。](lanes/pdb/351-400.md#summary)：50 份。
- [401-450 · CAR_SCOUT 对应 NEW_ACHIEVEMENT_1_26，Complete 先查 +58。存在映射不证明运行时发奖。](lanes/pdb/401-450.md#summary)：54 份。
- [451-500 · GameCyclingDLL_Initialize 在 0x91555 取 0xBA43F0 写对象首槽；此处不是业务数据的写回。](lanes/pdb/451-500.md#summary)：50 份。
- [501-550 · NotifyAddRow 递增 +14，并在 0x7CB33B 请求扩展 +90，须区别表行和关联容器。](lanes/pdb/501-550.md#summary)：50 份。
- [551-600 · 关系新闻分别按 r8 教练键、r9 车手键取值，报告给出 810 与 B84 两个选择器。](lanes/pdb/551-600.md#summary)：50 份。
- [601-650 · 同版静态摘录中行键 1 名称为“多日赛车手”。先连接 +1FB8 再连接 +1F88；年度处理顺序仍属强推断。](lanes/pdb/601-650.md#summary)：51 份。
- [651-700 · 普通返回后按 AL 分到 0x795064 或 0x7952BD 清零。异常传播时的重入标志不能沿用这两个结果。](lanes/pdb/651-700.md#summary)：35 份。
- [附录-补遗 · 两条月薪路径按不同合同条件筛选；原断点没有把“改激活标志即可排除年度成本”列为已证规则。](lanes/pdb/附录-补遗.md#summary)：6 份。
- [附录-J · 报价路径先判位置，再折算金额；零返回本身不能判定位置无效。](lanes/pdb/附录-J.md#summary)：51 份。
- [附录-K · 核对的普通车手分派中，战术 11 可请求角色 0/1，12 可请求 2/3。请求不等于已经执行动作。](lanes/pdb/附录-K.md#summary)：83 份。
- [附录-M · 工作台索引异步补齐时链接顺序与直接加载一致；焦点可见性问题另有断言。这不是游戏机制或 A/M 车道。](lanes/pdb/附录-M.md#summary)：119 份。
- [附录-历史 · 旧索引只反映当时 158–564 的连续区间（32 份原报告、375 份断点），不是本次总数。](lanes/pdb/附录-历史.md#summary)：1 份。
- [附录-工作台 · 此组规定档案检索与展示边界，不将工作台维护记录解释为游戏实测。](lanes/pdb/附录-工作台.md#summary)：5 份。
- [附录-资料 · 保留旧项目说明及操作指引作溯源，无新增原生判定。](lanes/pdb/附录-资料.md#summary)：2 份。
