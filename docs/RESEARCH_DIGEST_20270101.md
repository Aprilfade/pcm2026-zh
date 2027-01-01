# PCM26 原生机制 · 农场增量精编（W 路，2027-01-01）

> 基线：`docs/RESEARCH_DIGEST_ALL.md`（快照来源清单 SHA-256 `62ed8a4edc1ab0e4868d760ae8f3313c0c1a87b587dfc7c631d6c4ff5f3abbe9`，6,993 文件 / 6,982 独立内容 / 6,615 独立报告 / 407 组，M/N/V/B 四域）。
> 本稿为 **17:26 停机终态**（11:53 初编 3,899 → 12:25 复核 4,199 → 16:45 复编 4,887 → 17:26 终态 4939 篇，覆盖 W01–W20）。农场已停（16:55 起多次 DRAIN，17:26 起不再派发；本稿即终态快照）。
> 范围与红线：纯静态只读；不动存档、不运行游戏、不改 `translations/zh-CN.json` / `resources.json`；未改任何 lane 目录的 queue/progress。

## 〇、四个时点（时间线）

| 时点 | W 路文件 | 篇级确认型 | 发生了什么 |
|---|---:|---:|---|
| 11:53 | 3,899 | 566（14.5%） | 初编：W01–W16；净增量 = 295/295 EXT 参数槽档案 + 119 张施工卡 + 列/落盘边界否定结论 |
| 12:25 | 4,199 | 601（14.3%） | 复核（给 Codex 任务书）：高价值池已空，剩 fn 709 / point 1,405 |
| 16:45 | 4,887 | 739（15.1%） | 复编：官方 Codex 按任务书上了 W17–W20（DRILL/CLOSE/GAPS/REFUTE）+ `FREEZE_LOW_YIELD` + `fnpts` 合并；farm 多次停机/重启后由 PID 53268（16:32）续跑 |
| 17:26 | 4939 | 773（15.7%） | **停机终态**：16:55 DRAIN、17:26 API 永久停用全面停车（DRAIN×2、cap=1）；此后只增 52 篇，全是 point（+48）/fnpts（+4），无新类型 |

## 一、一句话结论

- 12:00 之后的新增主要是**新题池 W17–W20 上线后的产出**（终态车道 77/24/75/9 篇；按条目类型：drill 210 / close 64 / gap 4 / refute 9，跨车道借做）+ 旧池解冻续产；16:55 后 DRAIN、17:26 全面停车，最后 40 分钟只增 52 篇 point/fnpts；**没有任何新的「已闭合」机制链产生**：DRILL 210 篇 209 篇未闭合（另有 1 条「确认」仅是无参点对齐）、CLOSE 64 篇全未闭合（点级仅 1 点闭合到 `pushframe` 读取层）、GAPS 4 篇全未闭合、REFUTE 9 篇全未闭合。
- 但这一轮**有真净增量**：4 篇 GAPS 的「已证/候选/否证」三段（Q5 写者清单为空、config 键 0x3B28 的向量加载点、星级 0x4d9300–0x4d93f8 的边界与异常返回、AI 三函数的偏移/否决条件）；**1 个闭合点** `0x21a473 EXT 1449`（`pushframe[1]→pushframe[5]→pushframe[3]`）；**24 条可引用的反例对象**（W20）；以及一条结构性判断：**DRILL 在现 facts 粒度下永远闭合不了（220/220 条「产生指令」行标未解）**，要闭合必须给这些点补「逐指令反汇编窗口」类事实源。
- 老结论仍成立：界面 `fn-*` 1,189 篇确认型 0（16:03 起仅冻结界面 fn/fnpts，池里 224+404 条不派）；`point-*` 2,131 篇里 28.4% 的「确认型」仍是机械对齐句；EXT 295/295、施工卡 119 张的档案未变。

## 二、口径

- 基线同前：`docs/lanes/SOURCES.tsv`（6,993 行，SHA-256 见上）。本增量 = 基线外两个语料根 + W 路（`pcm32/w/W01..W20`）。
- W 路每篇独立报告，首行 `# Phase Wxx-…`，行首 `[直接]`/`[强推断]`/`[未解决]` 分级，`[直接] 结论：…` 为篇级结论。**「条目」= 文件数，「去重」= 篇级结论去掉引用路径后的文本去重数（4639）。
- 新增车道说明：`W17 DRILL 冲突点下钻`（`drill-<EXT>-<ip>`）、`W18 CLOSE 施工前提`（`close-<路>-card-<n>`）、`W19 GAPS 原生缺口`（`gap-<题>`）、`W20 REFUTE 反例边界`（`refute-<hash>`）；W17–W20 与 W01–W16 共用 worker 与共享池，**条目会被空闲车道借做**（所以 drill/close 也出现在 W01/W09/W11/W13/W15/W19），统计按「条目类型」而不是车道看。
- 等级统计照抄 ALL 口径：按显式等级标记次数统计（不换级、频数非互斥命题数）。全 W 路 62006 条分级行（含证据/静态复核/未解决段）。
- 「确认型」文本分类（不含 候选/未证/未闭合/未见/未解… 等限定词）在新池里语义混杂：drill 的「确认」= 无参对齐、fnpts 的「确认」= 计数一致；**不等于机制闭合**。

## 三、增量盘点（17:26 停机终态）

| 域 | 基线 | 17:26 终态 | 新增 | 计入报告 | 说明 |
|---|---:|---:|---:|---:|---|
| M / N（pcm32/native） | 5,731 | 5,731 | 0 | 0 | 无新文件（A.PAUSE） |
| V（vm_ext） | 298 | 596 | +298 | 0 | 全是机器生成 `facts.md`（295+3），非报告 |
| B（build/） | 964 | 1,472 | +508 | 1 | 507 为基线条目外旧产物；真新增 `research_notes/2027-01-01_nego_v14_实机E2E.md` |
| W（pcm32/w） | 0 | 4939 | +4939 | 4939 | W01–W20；其中 W17–W20 新池 175 篇 |
| 合计 | 6,993 | 12738 | +5745 | +4940 | — |

W 路文件构成（按文件名类型，共 4939）：`point-*` 2,083、`fn-*` 1,189、`case-*` 616、`drill` 210、`EXT<n>` 265、`card-*` 119、`seed` 82、`column-*` 81、`doc-*` 68、`close` 64、`fnpts` 58、`candidate-*` 39、`refute` 9、`gap` 4。

| 组 | 文件 | 独立内容 | 报告 | [直接] | [强推断] | [假设] | [未解决] | 结论去重 | 确认型 | 候选/未证型 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| W01 | 409 | 409 | 409 | 2434 | 1464 | 0 | 971 | 347 | 28 | 381 |
| W02 | 640 | 640 | 640 | 3360 | 1645 | 0 | 1359 | 640 | 58 | 582 |
| W03 | 330 | 330 | 330 | 1659 | 758 | 0 | 691 | 287 | 3 | 327 |
| W04 | 294 | 294 | 294 | 1718 | 965 | 0 | 724 | 280 | 139 | 155 |
| W05 | 450 | 450 | 450 | 2302 | 1317 | 0 | 1030 | 439 | 141 | 309 |
| W06 | 191 | 191 | 191 | 2126 | 1155 | 0 | 557 | 191 | 79 | 112 |
| W07 | 166 | 166 | 166 | 1585 | 1049 | 0 | 487 | 166 | 57 | 109 |
| W08 | 341 | 341 | 341 | 3353 | 1300 | 0 | 1138 | 337 | 0 | 341 |
| W09 | 239 | 239 | 239 | 1383 | 738 | 0 | 559 | 179 | 16 | 223 |
| W10 | 311 | 311 | 311 | 1265 | 783 | 0 | 639 | 311 | 25 | 286 |
| W11 | 249 | 249 | 249 | 1655 | 628 | 0 | 598 | 203 | 15 | 234 |
| W12 | 414 | 414 | 414 | 2104 | 1371 | 0 | 1149 | 414 | 93 | 321 |
| W13 | 216 | 216 | 216 | 1344 | 669 | 0 | 479 | 207 | 64 | 152 |
| W14 | 59 | 59 | 59 | 392 | 220 | 0 | 177 | 59 | 0 | 59 |
| W15 | 186 | 186 | 186 | 1728 | 782 | 0 | 550 | 175 | 18 | 168 |
| W16 | 259 | 259 | 259 | 3288 | 952 | 0 | 896 | 259 | 0 | 259 |
| W17 | 77 | 77 | 77 | 552 | 196 | 0 | 251 | 51 | 20 | 57 |
| W18 | 24 | 24 | 24 | 204 | 51 | 0 | 51 | 24 | 0 | 24 |
| W19 | 75 | 75 | 75 | 564 | 243 | 0 | 279 | 61 | 17 | 58 |
| W20 | 9 | 9 | 9 | 38 | 42 | 0 | 39 | 9 | 0 | 9 |
| 合计 | 4939 | 4939 | 4939 | 33054 | 16328 | 0 | 12624 | 4639 | 773 | 4166 |

| 车道 | 主题 | 条目 | 文件构成 |
|---|---|---:|---|
| W01 | iRole 消费者清单 | 409 | point 147、case 69、fn 69、column 43、drill 30、candidate 21、doc 10、close 9、other 6、fnpts 5 |
| W02 | 签约及解约后落盘路径 | 640 | point 378、case 188、column 20、doc 19、candidate 18、other 10、fnpts 7 |
| W03 | 兴趣和拒绝冷却写入端 | 330 | point 145、case 63、fn 59、doc 39、column 18、other 6 |
| W04 | 只读组参数语义 | 294 | point 198、EXT 73、other 15、fnpts 8 |
| W05 | 写型及比赛内组参数语义 | 450 | point 328、EXT 74、fn 32、other 15、fnpts 1 |
| W06 | 施工卡 A | 191 | fn 68、point 61、card 47、other 15 |
| W07 | 施工卡 B | 166 | fn 66、point 50、card 35、other 15 |
| W08 | 界面函数→EXT→参数索引 | 341 | fn 341 |
| W09 | iRole 消费者清单（备用） | 239 | point 128、case 68、drill 24、fnpts 13、close 6 |
| W10 | 签约及解约后落盘路径（备用） | 311 | case 179、point 132 |
| W11 | 兴趣和拒绝冷却写入端（备用） | 249 | point 88、fn 68、case 49、drill 30、close 9、fnpts 5 |
| W12 | 只读组参数语义（备用） | 414 | point 269、EXT 81、fn 64 |
| W13 | 写型及比赛内组参数语义（备用） | 216 | point 88、fn 65、EXT 37、drill 16、fnpts 7、close 3 |
| W14 | 施工卡 A（备用） | 59 | fn 33、card 13、point 13 |
| W15 | 施工卡 B（备用） | 186 | fn 65、point 51、drill 32、card 24、close 8、fnpts 6 |
| W16 | 界面函数→EXT→参数索引（备用） | 259 | fn 259 |
| W17 | DRILL 冲突点下钻（新题池） | 77 | drill 45、point 27、fnpts 5 |
| W18 | CLOSE 施工前提（新题池） | 24 | close 24 |
| W19 | GAPS 原生缺口（新题池） | 75 | drill 33、point 28、close 5、fnpts 5、gap 4 |
| W20 | REFUTE 反例边界（新题池） | 9 | refute 9 |

新题池（条目按类型跨车道统计）：**drill 210 / 18 EXT 全覆盖**（14 冲突 + 4 矛盾）、**close 64 卡**（= 119 中的 W06 46/47 + W07 18/35）、**gap 4/4**、**refute 9/20**。池余额（停机时）：W18 close 剩 54、W20 refute 剩 10、W08 fn 224 + W16 fn 404 冻结不动。

## 四、分车道精编

每节：摘要 bullets（我据全车道归纳）在前。W04/W05/W12/W13 保留 295 份 EXT 档案逐条；W06/W07/W14/W15 保留 119 张施工卡逐条；W17 按 EXT 汇总 18 条；W18 逐卡 64 条；W20 逐篇 9 条；point/case/fn 只汇总不逐条转写。

== W01 (条目409 去重347)
  [直接] 目标列 `DYN_contract_cyclist.iRole` = 列号 `0x90C`（十进制 2316），存档列存在且有值；`T_DYN_contract_cyclist` 共 2123 行，列类型 INTEGER，记录值 0–6，列号表与存档记录一致。〔Phase_W01-01-morale.md〕
  [强推断] 读者候选只有两处，均来自 M29-0093 摘要：`CMoralTrigger::fRoleCoef@0x23d360`（`0x23d3ef` 载 `[2821,2316,0,0]` → `0x23d41b` AddJoin → `0x23d498` GetIntData 写 EBX，按 0..6 七项跳转表分派、默认返回 1.0）与 `GetAverageMoraleInBus@0x372030`（以 `0x9FF`+`0x90C`+`0x901` 按角色 0..6 调 7 次 ForRole）。〔Phase_W01-01-morale.md、Phase_W01-doc-2226.md〕
  [直接] 409 条中 381 条为候选/未证型；下午新增的 point/fnpts/close/drill 也未带来直接读者（确认型 28 条全是列事实或「EXT/压栈对齐一致」机械句；drill 1 条确认 = EXT 1306 本点无参对齐）。〔Phase_W01-point-*.md〕
  [直接] 覆盖结构：column 43、case 69、point 147、fn 69、candidate 21、doc 10、close 9、drill 30、fnpts 5、other 6（共 409）。
  [强推断] 反例（同名/相邻/同值不能当读写）：`DYN_contract_cyclist_offer.iRole` = `0xA08`（2568），存档列记录为「未出现」；`DYN_contract_cyclist.gene_i_hierarchy` = `0x910`（2320），与 iRole 相邻且同为整数；`STA_impact_moral.gene_strID_title` 等只是名称不同。W20 又有 5 个反例对象针对 EXT 1287/884/1228/1230/1276 读 iRole 的误判。〔Phase_W01-column-22.md、Phase_W01-column-16.md、Phase_W01-column-437.md、Phase_W20-refute-*.md〕
  [直接] 存档列「存在且有值」不等于读者：`DYN_ranking.*` 0x2300–0x2308、`STA_impact_moral.*` 0xE400–0xE416、`STA_ranking_item.*` 0x7E00、`STA_ranking_type.*` 0x7F00、`DYN_cyclist.fkIDcyclist_leader` 0xB9F 等仅被记为列存在，不得列为读者。〔Phase_W01-column-128.md 等〕
  [未解决] 该列写者与消费者全链未闭合；「iRole 写后谁消费」仍是待核问题。〔Phase_W01-doc-333.md〕

== W02 (条目640 去重640)
  [直接] 签约链（摘要先例）：`SignContract@0x2d4a80` 读报价表 `0xAFF`（`0xA01`/`0xA02`/`0xA04`/`0xA05`/`0xA0D` 及旧队 `0xB04`）→ AddRow 建 `0x9FF` 行并写 `0x901`/`0x902`/`0x90f`/`0x904` 等 → `ActiveContract@0x2d2d50` 写 `0x907` active、`0xB05` fkIDcontract、清 `0xB8C` → `UpdateTeamEvaluation@0x440450` → `cAchievements::Complete@0x6ba500`。〔Phase_W02-01-contract.md〕
  [直接] 转会生效链：`LibValidateProcyclistContract@0xdd240` → `0xde308` → `OfficializeProcyclistTransfer@0x2d6050`；建 `DYN_transfer`(0x37FF) 行写 `0x3702` 旧队，新建 `DYN_contract_cyclist` 行时工资取原生薪档、不读谈妥价。〔Phase_W02-01-contract.md〕
  [直接] 建行/删行接口落点：EXT 205 `DB_AddRow` 见于 `AcquireOfferId` 与 `CreateSlotInfo`；EXT 209 `DB_DeleteRow` 与 EXT 210 `DB_DeleteNow` 同见于预合同表更新函数；EXT 177 `Database_SendSynchronization` 见于报价获取与预合同表更新入口。〔Phase_W02-08-EXT205.md、Phase_W02-09-EXT209.md、Phase_W02-10-EXT210.md、Phase_W02-07-EXT177.md〕
  [直接] EXT 1141 `GameManager_NotifyLoadGame` 有 5 处读档通知调用点，未见其直接调用合同激活或磁盘保存函数；EXT 915 `GameManager_DayTurn` 仅一处日期推进调用点，未见合同日结算调用。〔Phase_W02-05-EXT1141.md、Phase_W02-06-EXT915.md〕
  [直接] 边界（坑）：v1.0 只删预合同行，旧合同仍有效——删预合同行 ≠ 当前合同解除；整条链没有「直接写盘/存档提交」证据。640 条中 582 条为候选/未证型；另含 point 378、fnpts 7。〔Phase_W02-09-EXT209.md〕
  [直接] 合同表列号核对：`0x901` fkIDcyclist、`0x902` fkIDteam、`0x907` gene_b_active_contract、`0x90C` iRole、`0x90D` iYearBegin、`0x90E` iYearEnd、`0x90F` fkIDprevteam、`0x910` gene_i_hierarchy、`0xB8C` fkIDnextcontract（ActiveContract 写入集合）；其他表：`DYN_team.value_i_budget` `0x2C36`、`DYN_transfer` `0x3700`/`0x3702`/`0x3703`/`0x3705`、`GAM_config.gene_i_transfert` `0x3B28`、`DYN_team_sponsor.value_i_budget` `0x10A05`、`value_i_budget_next` `0x10A08`。〔Phase_W02-column-9..16.md 等〕
  [未解决] `0xB05` 在存档列记录中标「未出现」，而列参考列有同号 `fkIDcontract`；目标条目存档映射与持久化路径未定。〔Phase_W02-column-27.md〕
  [直接] 存档编码：`gene_b_active_contract` 为 CDB 位打包布尔列（摘要 C①）；v1.2 起签约会失活旧合同并调整结束年，仍未证明独立解约或存档提交路径。〔Phase_W02-doc-2243.md、Phase_W02-doc-2245.md〕
  [直接] 预算/月薪：月薪按月结算并走财务结算链，但签约/解约时是否直接扣减 `DYN_team.value_i_budget`(0x2C36) 无证据。〔Phase_W02-04-budget.md〕

== W03 (条目330 去重287)
  [直接] 兴趣列：`DYN_procyclist_contract_offer.value_i_interest` = `0xDD04`（56580），INTEGER，表 12 行，样本 89/185/179；写者未定位。〔Phase_W03-02-wishes.md、Phase_W03-03-interest.md〕
  [直接] 拒绝冷却列：`DYN_cyclist.iContract_refusal_cooldown` 为 INTEGER，8343 行样本全 0；只追到 `InterSeason@0x2d7c60` → `DecreaseRefusalCooldown@0x2d1550`（递减方向）；W19 gap-Q5 复核：**写入者候选清单为空**，不能把「未找到」升级为「没有」。〔Phase_W03-01-refusal.md、Phase_W03-05-offer.md、Phase_W19-gap-Q5.md〕
  [直接] 耐心计数：`DYN_contract_cyclist_offer.iPatienceTries` = `0xA0C`（2572）；`OnPropose` 读旧值加一写回，`OnRefreshOfferStatus`/`OnRefreshValidate` 与 EXT 802 返回的耐心上限比较，超限即破裂。〔Phase_W03-01-refusal.md〕
  [直接] 报价表列号：`0xA01` fkIDcyclist、`0xA02` fkIDteam、`0xA03` fkIDstatut（状态 8 = 破裂）、`0xA04` finan_i_period_wage、`0xA05` gene_i_num_years、`0xA08` iRole、`0xA0C` iPatienceTries；列参考存在，但存档列记录多标「未出现」。〔Phase_W03-column-17..23.md〕
  [直接] 忠诚/偏好列：`DYN_cyclist.iContract_fidelity` = `0xB88`（2952）、`fkIDcontract_preference_preset` = `0xB89`（2953），列存在且有值；与兴趣的对应关系未证。〔Phase_W03-column-63.md、Phase_W03-column-64.md〕
  [直接] 空表：`DYN_career_precontract_cyclist`、`DYN_career_precontract_news` 都在清单跳过的空表之列。330 条中 327 条为候选/未证型（另含 fn 59）。〔Phase_W03-06-update.md〕
  [直接] 反例：一次提议只让 `iPatienceTries` 加一而 `iContract_refusal_cooldown` 仍为 0 的情形与现有证据相容；`iPatienceTries` 与冷却列分属不同表。〔Phase_W03-01-refusal.md、Phase_W03-05-offer.md〕
  [直接] W20 新增反例对象：EXT 1165/239 同函数共存 ≠ 兴趣列写入者；EXT 1165 表级读写（0xAFF 字段 status/wage/years/iRole/iPatienceTries） ≠ 写兴趣列；EXT 801 读取已有合同愿望 ≠ 生成 value_i_interest；EXT 1141 的 3 个对象（调满意度处理 / 写兴趣列 / 激活合同有效位）。〔Phase_W20-refute-471ae44b8d31bb.md、-99e42cf0556e65.md、-d9c65e82cdc911.md〕

== W04 (条目294 去重280)
  [直接] 车道为只读组 EXT 参数槽：编号种子 15 个（`01-EXT…`–`15-EXT…`）+ `EXT…` 档案 73 个 = 88 个；备用路 W12 另担 81 个，两路合计 169 个只读组 EXT，与 W05+W13 的 126 个写型组合计 295 个（V 记录全集）。
  [直接] 口径提示：汇总表把不少 EXT 标为「压栈已对齐」，逐点复核后 14 个 EXT 被推翻（见各行 ⚠）：1092、1113、1137、1207、1236、1247、1272、1663、236、242、280、81、91、972。这些 EXT 的「对齐」只在少数调用点成立，多数点压栈不足/超出且标前序未解。W17 DRILL 已对其中 210 个异常点下钻，全部止于「产生指令未解」（见 W17）。
  [直接] 共性：槽位类型普遍只能记 `tag4`/未知/推断值，来源以 pushframe / pushglobal / 调用返回候选 / 取值候选 / 整数常量 / 字符串为主；「压栈一致」只说明调用形态，不代表形参已定。
  [直接] EXT 17 ScriptConsoleInsert 有 1 个 VM 显式参数槽，68 个调用点均为 argc=1，推测压栈均为 1，唯一槽的来源均为 pushstr，类型候选为字符串。 〔Phase_W04-EXT17.md〕
  [直接] EXT 81 fmax 有 2 个 VM 显式参数槽，48 个调用点均记录 argc=2。汇总样例按压栈顺序标记类型为未知、浮点。 ⚠ 逐点复核：汇总标记“压栈已对齐”，逐点复核有 13 点一致、22 点不足 1、12 点不足 2、1 点超出 1。差异点均标记前序未解，调用编码仍为 argc=2。 〔Phase_W04-EXT81.md〕
  [直接] EXT 91 getbetween 有 3 个 VM 显式参数槽，51 个调用点均记录 argc=3。汇总样例按压栈顺序标记类型为未知、浮点、浮点。 ⚠ 逐点复核：汇总标记“压栈已对齐”，逐点仅 2 点一致，32 点不足 3、2 点不足 1、9 点超出 1、4 点超出 2、2 点超出 3。差异点均标记前序未解。 〔Phase_W04-EXT91.md〕
  [直接] EXT 214 DB_GetNumRows，参数数为2，汇总记录2个调用点，首个对齐样本的参数来源依次为取值候选、pushglobal[1132]，类型记录依次为未知、槽位tag4。 〔Phase_W04-EXT214.md〕
  [直接] EXT 221 Join_GetNumRows 参数计数为1，仅支持“Join 行数读取”语义候选；槽1来源可为调用返回候选、取值候选或 pushframe 值，类型与正式形参位置未确定。 〔Phase_W04-EXT221.md〕
  [直接] EXT 235 Join_iFind 参数计数为3，仅支持“Join 查找输入”语义候选；槽1至槽3的来源、类型和正式形参位置均未确定。 〔Phase_W04-EXT235.md〕
  [直接] EXT 236 Join_szFind 有 3 个 VM 显式参数槽，10 个调用点均记录 argc=3，汇总样例按压栈顺序标记类型为未知、槽位tag4、槽位tag4。 ⚠ 逐点复核：汇总标记“压栈已对齐”，逐点复核有 8 点一致、1 点不足 1、1 点不足 2，两处差异均标记前序未解，调用编码仍为 argc=3。 〔Phase_W04-EXT236.md〕
  [直接] EXT 239 Join_iGet 的已知参数计数为3，仅支持 Join 结果读取类语义候选；槽1至槽3的具体来源、类型和正式形参位置均未确定。 〔Phase_W04-EXT239.md〕
  [直接] EXT 242 Join_GetListSize 有 3 个 VM 显式参数槽，56 个调用点均记录 argc=3，其中 54 点推测压栈一致，2 点超出 1 且前序未解。 ⚠ 逐点复核：汇总标记“压栈已对齐”，但 ip=0xf9ffb 与 ip=0x3c693a 均记录 CALL EXT 242 argc=3、推测压栈为 4、超出 1，前者含索引表达式，后者含调用返回候选。 〔Phase_W04-EXT242.md〕
  [直接] EXT 255 Join_iListSet，参数数为5，汇总记录8个调用点，对齐样本的类型记录依次为未知、槽位tag4、槽位tag4、槽位tag4、槽位tag4。 〔Phase_W04-EXT255.md〕
  [直接] EXT 258 Join_GetLastTableColumnId 有 1 个 VM 显式参数槽，18 个调用点均记录 argc=1，汇总样例输入来源为 pushframe[3]，类型标记为槽位tag4。 〔Phase_W04-EXT258.md〕
  [直接] EXT 265 Subset_SelectAllColumns 参数计数为2，仅支持“子集全列选择或读取”语义候选；槽1和槽2的类型、来源及正式形参位置均未确定。 〔Phase_W04-EXT265.md〕
  [直接] EXT 280 Operator_szAddCondition 有 4 个 VM 显式参数槽，25 个调用点均记录 argc=4，汇总样例四个槽均标记为槽位tag4。 ⚠ 逐点复核：汇总标记“压栈已对齐”，逐点复核仅 2 点一致、21 点不足 1、2 点不足 3，差异点均标记前序未解，调用编码仍为 argc=4。 〔Phase_W04-EXT280.md〕
  [直接] EXT 282 Query_Execute 参数计数为1，仅支持“查询执行输入”语义候选；槽1来源可为 pushframe 值或取值候选，类型与正式形参位置未确定。 〔Phase_W04-EXT282.md〕
  [直接] EXT 283 Query_ExecuteKeepCondition，参数数为1，汇总记录9个调用点，首个对齐样本为 pushframe[4]，类型记录为槽位tag4。 〔Phase_W04-EXT283.md〕
  [直接] EXT 286 Table_GetNumRows，参数数为2，汇总记录5个调用点，首个对齐样本的参数来源均为取值候选，两个槽的类型记录均为未知。 〔Phase_W04-EXT286.md〕
  [直接] EXT 288 Table_GetRow，参数数为5，汇总记录6个调用点，首个对齐样本的类型记录依次为槽位tag4、整数、整数、槽位tag4、槽位tag4。 〔Phase_W04-EXT288.md〕
  [直接] EXT 290 Query_SelectWhereIntEqual，参数数为3，汇总记录2个调用点，首个对齐样本的三个槽均记录为槽位tag4。 〔Phase_W04-EXT290.md〕
  [直接] EXT 295 Query_SelectWhereIntLessThan，参数数为3，汇总记录5个调用点，首个对齐样本的类型记录依次为槽位tag4、槽位tag4、推断值。 〔Phase_W04-EXT295.md〕
  [直接] EXT 525 EvalFormatedString，参数数为 2，两处调用均有两项推定压栈，数量与 argc 一致。 〔Phase_W04-EXT525.md〕
  [直接] EXT 703 GetCurrentStageID，参数数为0，汇总记录5个调用点，参数来源及类型均标为无参，不存在显式参数槽。 〔Phase_W04-EXT703.md〕
  [直接] EXT 742 CyclistIsMarlouAndHasTypeToShow，索引标注参数数为 1，VM 调用 argc=1，推定压栈数为 1，数量一致且压栈已对齐。 〔Phase_W04-EXT742.md〕
  [直接] EXT 752 CyclistIsRelayerAndHasRoleToShow，索引标注参数数为 1，VM 调用 argc=1，推定压栈数为 1，数量一致且压栈已对齐。 〔Phase_W04-EXT752.md〕
  [直接] EXT 753 CyclistIsAttackingAndHasRoleToShow，索引标注参数数为 1，VM 调用 argc=1，推定压栈数为 1，数量一致且压栈已对齐。 〔Phase_W04-EXT753.md〕
  [直接] EXT 757 DebugAIForceWatchedCyclistAttack，索引标注参数数为 1，VM 调用 argc=1，推定压栈数为 1，数量一致且压栈已对齐。 〔Phase_W04-EXT757.md〕
  [直接] EXT 794 GetNumLeaderTypes，索引标注参数数为 0，VM 调用 argc=0，推定压栈数为 1，超出 1 项且前序未解。 〔Phase_W04-EXT794.md〕
  [直接] EXT 796 GetRiderLeaderType，索引标注参数数为 1，VM 调用 argc=1，推定压栈数为 1，数量一致且压栈已对齐。 〔Phase_W04-EXT796.md〕
  [直接] EXT 810 GameManager_GetCyclistCategory 已知参数计数为2，名称只支持“车手类别读取输入”语义候选；槽1与槽2的来源、类型和正式形参位置均未确定。 〔Phase_W04-06-EXT810.md〕
  [直接] EXT 814 GameManager_fAbilityToStarValue 已知参数计数为1，名称只支持“能力到星级数值读取”语义候选；槽1候选可来自 pushframe[1]、调用返回值或 pushframe[9]，类型与正式形参位置未确定。 〔Phase_W04-05-EXT814.md〕
  [直接] EXT 856 GetSatisfaction，索引标注参数数为 1，VM 调用 argc=1，推定压栈数为 1，数量一致且压栈已对齐。 〔Phase_W04-EXT856.md〕
  [直接] EXT 869 GameManager_GetCyclistTrainingFatigue，参数数为2，汇总记录5个调用点，首个对齐样本的参数来源依次为 pushframe[10]、pushframe[8]，类型记录均为槽位tag4。 〔Phase_W04-EXT869.md〕
  [直接] EXT 915 GameManager_DayTurn，索引标注参数数为 1，VM 调用 argc=1，推定压栈数为 1，数量一致且压栈已对齐。 〔Phase_W04-EXT915.md〕
  [直接] EXT 918 GameManager_GetGlobalDifficultyLevel 已知参数计数为0，名称只支持“全局难度等级读取”语义候选；正式槽位暂无已证实槽1，压栈值只能作为超出来源候选。 〔Phase_W04-07-EXT918.md〕
  [直接] EXT 968 GameManager_IsValidSprintClassif，参数数为3，汇总记录3个调用点，首个对齐样本的三个槽均记录为槽位tag4。 〔Phase_W04-EXT968.md〕
  [直接] EXT 972 GameManager_GetStageType 有 1 个 VM 显式参数槽，25 个调用点均记录 argc=1，汇总样例的输入来源为取值候选，类型标记为未知。 ⚠ 逐点复核：汇总标记“压栈已对齐”，逐点复核有 20 点一致、1 点不足 1、2 点超出 1、2 点超出 2，5 个差异点均标记前序未解。 〔Phase_W04-EXT972.md〕
  [直接] EXT 981 GameManager_GetSprintPos，参数数为 2，两处调用均为 argc=2，推定压栈数分别为 2 和 3，后者超出 1 项且前序未解。 〔Phase_W04-EXT981.md〕
  [直接] EXT 997 GameManager_GetRiderTypeScore，参数数为2，汇总记录10个调用点，明确压栈对齐的样本为 ProCyclistTeam_OnSetTeamID。 〔Phase_W04-EXT997.md〕
  [直接] EXT 1034 GameManager_GetPopularityLocalized 已知参数计数为1，名称只支持“车手人气本地化读取输入”语义候选；槽1候选可来自调用返回值、字符串或 frame 值，类型与正式形参位置未确定。 〔Phase_W04-04-EXT1034.md〕
  [直接] EXT 1037 GameManager_GetNumFinalSelection，参数数为2，汇总记录10个调用点，首个对齐样本为调用返回候选、pushframe[2]。 〔Phase_W04-EXT1037.md〕
  [直接] EXT 1039 GameManager_GetNumTitulaires，参数数为2，汇总记录7个调用点，对齐样本的参数来源依次为 pushframe[15]、pushframe[10]，类型记录均为槽位tag4。 〔Phase_W04-EXT1039.md〕
  [直接] EXT 1045 GameManager_IsNationalTeamsRaces，参数数为1，汇总记录6个调用点，首个对齐样本的参数来源为调用返回候选，类型记录为未知。 〔Phase_W04-EXT1045.md〕
  [直接] EXT 1049 GameManager_IsDetailedSimulationRace，参数数为1，汇总记录3个调用点，首个对齐样本的参数来源为 pushframe[13]，类型记录为槽位tag4。 〔Phase_W04-EXT1049.md〕
  [直接] EXT 1055 GameManager_FireStaff，参数数为2，汇总记录3个调用点，首个对齐样本的参数来源依次为取值候选、pushglobal[9513]，类型记录依次为未知、槽位tag4。 〔Phase_W04-EXT1055.md〕
  [直接] EXT 1056 GameManager_HireStaff，索引标注参数数为 2，VM 调用 argc=2，推定压栈数为 2，数量一致且压栈已对齐。 〔Phase_W04-EXT1056.md〕
  [直接] EXT 1075 GameManager_iGetSponsorConfidence，参数数为2，汇总记录8个调用点，首个对齐样本的参数来源依次为取值候选、pushglobal[9523]，类型记录依次为未知、槽位tag4。 〔Phase_W04-EXT1075.md〕
  [直接] EXT 1081 GameManager_iGetSponsorBudget 已知参数计数为2，名称只支持“赞助商预算读取输入”语义候选；槽1和槽2均缺少确定类型、来源及正式形参位置。 〔Phase_W04-08-EXT1081.md〕
  [直接] EXT 1083 GameManager_iGetSponsorOfferBudget，参数数为 2，两处调用均为 argc=2，推定压栈数均为 3，各超出 1 项，前序未解。 〔Phase_W04-EXT1083.md〕
  [直接] EXT 1092 GameManager_GetTeamSponsorByYear 有 3 个 VM 显式参数槽，13 个调用点均记录 argc=3，汇总样例按压栈顺序标记类型为槽位tag4、推断值、槽位tag4。 ⚠ 逐点复核：汇总标记“压栈已对齐”，逐点复核仅 1 点一致，其余 12 点均推测压栈为 2、不足 1、前序未解，调用编码仍为 argc=3。 〔Phase_W04-EXT1092.md〕
  [直接] EXT 1096 GameManager_iGetTeamBudgetAnnual 已知参数计数为2，名称只支持“年度车队预算读取输入”语义候选；槽1和槽2的类型、来源与正式形参位置均未确定。 〔Phase_W04-09-EXT1096.md〕
  [直接] EXT 1104 GameManager_iGetObjectiveRacePts，参数数为1，汇总记录3个调用点，对齐样本的参数来源为调用返回候选，类型记录为未知。 〔Phase_W04-EXT1104.md〕
  [直接] EXT 1113 GetIsInterSeason 有 1 个 VM 显式参数槽，28 个调用点均记录 argc=1，汇总样例的输入来源为调用返回候选，类型标记为未知。 ⚠ 逐点复核：汇总标记“压栈已对齐”，逐点复核有 27 点一致、1 点超出 2。差异点位于 DashBoardPlanner_OnRefresh@0x31f562，调用编码仍为 argc=1。 〔Phase_W04-EXT1113.md〕
  [直接] EXT 1125 GameManager_GetTrainingCampCost，参数数为2，汇总记录4个调用点，首个对齐样本的参数来源依次为 pushframe[0]、pushglobal[632]，类型记录均为槽位tag4。 〔Phase_W04-EXT1125.md〕
  [直接] EXT 1129 GameManager_CancelStage，索引标注参数数为 1，VM 调用 argc=1，推定压栈数为 1，数量一致且压栈已对齐。 〔Phase_W04-EXT1129.md〕
  [直接] EXT 1133 GameManager_GetIsWorldChampionship，索引标注参数数为 1，两处 VM 调用均为 argc=1，推定压栈数均为 1，数量一致。 〔Phase_W04-EXT1133.md〕
  [直接] EXT 1137 GameManager_GetCalendarPeriodeInfo 有 2 个 VM 显式参数槽，26 个调用点均记录 argc=2，汇总样例按压栈顺序标记类型为未知、槽位tag4。 ⚠ 逐点复核：汇总标记“压栈已对齐”，逐点复核有 8 点一致、14 点超出 1、2 点超出 2、2 点超出 3，差异点均标记前序未解。 〔Phase_W04-EXT1137.md〕
  [直接] EXT 1138 GameManager_GetMaxAllowedFronts，索引标注参数数为 1，VM 调用 argc=1，推定压栈数为 1，数量一致且压栈已对齐。 〔Phase_W04-EXT1138.md〕
  [直接] EXT 1144 GameManager_GetFitnessPalier，参数数为1，汇总记录3个调用点，全部压栈恢复不足1项，唯一参数槽的来源及类型均未知。 〔Phase_W04-EXT1144.md〕
  [直接] EXT 1145 GameManager_GetCyclistFatigue 的已知参数计数为1，名称只支持“车手疲劳读取输入”语义候选；槽1候选的类型、来源与正式形参位置均未确定。 〔Phase_W04-01-EXT1145.md〕
  [直接] EXT 1147 GameManager_GetCyclistFreshness 已知参数计数为1，名称只支持“车手新鲜度读取输入”语义候选；槽1候选可以来自浮点常量或 frame 值，类型与正式形参位置均未确定。 〔Phase_W04-02-EXT1147.md〕
  [直接] EXT 1151 GameManager_FitnessRebuildRanks，索引标注参数数为 0，VM 调用 argc=0，推定压栈数为 0，数量一致且压栈已对齐。 〔Phase_W04-EXT1151.md〕
  [直接] EXT 1187 GameManager_iGetScoutWorkload，参数数为1，汇总记录5个调用点，对齐样本的参数来源为 pushframe[4]，类型记录为槽位tag4。 〔Phase_W04-EXT1187.md〕
  [直接] EXT 1189 GameManager_DecriptFameScoutWorkload，参数数为2，汇总记录4个调用点，首个对齐样本的参数来源依次为 pushframe[4]、pushframe[5]，类型记录均为槽位tag4。 〔Phase_W04-EXT1189.md〕
  [直接] EXT 1192 GameManager_iGetLastDateObservation，索引标注参数数为 1，两处 VM 调用均为 argc=1，推定压栈数均为 1，数量一致。 〔Phase_W04-EXT1192.md〕
  [直接] EXT 1207 GetCyclistCarac 有 3 个 VM 显式参数槽，30 个调用点均记录 argc=3，汇总样例三个槽均标记为槽位tag4。 ⚠ 逐点复核：汇总标记“压栈已对齐”，逐点复核仅 2 点一致，Generic_CustomCompare 内 28 点均推测压栈为 4、超出 1、前序未解，调用编码仍为 argc=3。 〔Phase_W04-EXT1207.md〕
  [直接] EXT 1214 GetCyclistBestCategoryId，索引标注参数数为 1，两处 VM 调用均为 argc=1，推定压栈数分别为 2 和 4，分别超出 1 项和 3 项，前序均未解。 〔Phase_W04-EXT1214.md〕
  [直接] EXT 1215 GetCyclistRankingValue，参数数为3，汇总记录5个调用点，首个对齐样本的三个槽均记录为槽位tag4。 〔Phase_W04-EXT1215.md〕
  [直接] EXT 1223 GameManager_iGetLastStageFinishOfRace，参数数为1，汇总记录10个调用点，首个对齐样本的参数来源为调用返回候选，类型未知。 〔Phase_W04-EXT1223.md〕
  [直接] EXT 1236 DateYMD_GetCurrentMonth 的 VM 显式参数槽数为 0，21 个调用点均记录 argc=0，无输入槽可归类类型或追溯实参来源。 ⚠ 逐点复核：汇总标记“压栈已对齐”，逐点复核有 15 点一致、5 点超出 1、1 点超出 2，6 个差异点均标记前序未解，调用编码仍为 argc=0。 〔Phase_W04-EXT1236.md〕
  [直接] EXT 1247 DateYMD_GetWeekNumber 有 1 个 VM 显式参数槽，27 个调用点均记录 argc=1，汇总样例的输入来源为调用返回候选，类型标记为未知。 ⚠ 逐点复核：汇总标记“压栈已对齐”，逐点复核有 20 点一致、4 点超出 1、3 点超出 2，7 个差异点均标记前序未解，调用编码仍为 argc=1。 〔Phase_W04-EXT1247.md〕
  [直接] EXT 1254 DateYMD_GetMaxDayOfMonth，参数数为1，汇总记录5个调用点，首个对齐样本的参数来源为调用返回候选，类型记录为未知。 〔Phase_W04-EXT1254.md〕
  [直接] EXT 1255 DateYMD_NextWeek，参数数为1，汇总记录6个调用点，首个对齐样本的参数来源为 pushframe[4]，类型记录为槽位tag4。 〔Phase_W04-EXT1255.md〕
  [直接] EXT 1268 Event_GetEventByRep，参数数为3，汇总记录9个调用点，首个对齐样本的类型记录依次为槽位tag4、槽位tag4、整数。 〔Phase_W04-EXT1268.md〕
  [直接] EXT 1272 GameManager_GetKnowledgeTier 有 1 个 VM 显式参数槽，19 个调用点均记录 argc=1，汇总样例输入来源为 pushframe[0]，类型标记为槽位tag4。 ⚠ 逐点复核：汇总标记“压栈已对齐”，逐点复核有 16 点一致、2 点超出 1、1 点超出 2，3 个差异点均标记前序未解，调用编码仍为 argc=1。 〔Phase_W04-EXT1272.md〕
  [直接] EXT 1277 GameManager_GetSkillUse，参数数为1，汇总记录9个调用点，首个对齐样本的参数来源为 pushglobal[1247]，类型记录为槽位tag4。 〔Phase_W04-EXT1277.md〕
  [直接] EXT 1287 GameManager_Moral_iGetCyclistMoral 已知参数计数为1，名称只支持“车手道德读取输入”语义候选；槽1候选可能来自四项压栈值中的一项，类型与正式形参位置未确定。 〔Phase_W04-03-EXT1287.md〕
  [直接] EXT 1460 IRC_GetWindSpeed 已知参数计数为1，名称只支持“风速读取输入”语义候选；槽1候选可来自两个取值候选、字符串或浮点值，类型与正式形参位置未确定。 〔Phase_W04-10-EXT1460.md〕
  [直接] EXT 1494 IRC_GetCyclistCanAttack 已知参数计数为1，名称只支持“车手可攻击状态读取输入”语义候选；槽1候选为取值候选，类型与正式形参位置未确定。 〔Phase_W04-13-EXT1494.md〕
  [直接] EXT 1498 IRC_GetCyclistEffort 已知参数计数为1，名称只支持“车手用力程度读取输入”语义候选；槽1候选可来自取值候选或 pushframe[3]，类型与正式形参位置未确定。 〔Phase_W04-14-EXT1498.md〕
  [直接] EXT 1503 IRC_GetRelayDuration 已知参数计数为1，支持“接力持续时长读取输入”语义候选；槽1来源候选为取值候选或 pushframe[0]，类型与正式形参位置未确定。 〔Phase_W04-15-EXT1503.md〕
  [直接] EXT 1508 IRC_GetCyclistEnergy 已知参数计数为1，名称只支持“车手能量读取输入”语义候选；槽1候选可来自 pushframe[0] 或取值候选，类型与正式形参位置未确定。 〔Phase_W04-11-EXT1508.md〕
  [直接] EXT 1512 IRC_GetCyclistRedEnergy 已知参数计数为1，名称只支持“车手红色能量读取输入”语义候选；槽1候选可来自 pushframe[0] 或取值候选，类型与正式形参位置未确定。 〔Phase_W04-12-EXT1512.md〕
  [直接] EXT 1607 GameOption_EncodeRDC_Effect，索引标注参数数为 1，两处 VM 调用均为 argc=1，推定压栈数分别为 4 和 3，分别超出 3 项和 2 项，前序均未解。 〔Phase_W04-EXT1607.md〕
  [直接] EXT 1662 GetMySeasonTeamU23Id，参数数为0，汇总记录6个调用点，参数来源及类型均标为无参，不存在显式参数槽。 〔Phase_W04-EXT1662.md〕
  [直接] EXT 1663 GetGameMode 的 VM 显式参数槽数为 0，无输入槽可归类类型或追溯实参来源，106 个调用点均记录 argc=0。事实表与调用编码一致。 ⚠ 逐点复核：汇总标记“压栈已对齐”，逐点复核有 91 点一致、5 点推测超出 1、10 点推测超出 2。差异均标记前序未解，调用编码仍为 argc=0。 〔Phase_W04-EXT1663.md〕
  [直接] EXT 1664 GameManager_ReInitAllSeasonProgram，索引标注参数数为 1，两处 VM 调用均为 argc=1，推定压栈数均为 1，数量一致。 〔Phase_W04-EXT1664.md〕
  [直接] EXT 1665 GameManager_GetTeamSeasonProgram，索引标注参数数为 2，VM 调用 argc=2，推定压栈数为 2，数量一致且压栈已对齐。 〔Phase_W04-EXT1665.md〕
  [直接] EXT 1691 Journal_GetStageFavoritesLoc，索引标注参数数为 0，VM 调用 argc=0，推定压栈数为 2，超出 2 项且前序未解。 〔Phase_W04-EXT1691.md〕
  [直接] EXT 1797 ProCyclistTriggers_GetFirstTriggerUp，参数数为0，汇总记录4个调用点，参数来源及类型均标为无参，不存在显式参数槽。 〔Phase_W04-EXT1797.md〕

== W05 (条目450 去重439)
  [直接] 车道为写型及比赛内组 EXT 参数槽：编号种子 15 个 + `EXT…` 档案 74 个 = 89 个；备用路 W13 另担 37 个，合计 126 个写型组 EXT（与 W04+W12 的 169 个只读组合计 295）。
  [直接] 全部写型 EXT 的副作用均标「未定」：名称只给出语义候选（如 `IRC_SetCyclistEffort`、`SetDetailedSimulation`、`Map_SendWind`、`ProCyclistTriggers_SetFlagDown`、`Database_SendSynchronization`、`DB_AddRow`/`DB_DeleteRow`/`DB_DeleteNow`/`DB_DeleteAllRows`），不得据名断言写入目标。
  [直接] 压栈异常的写型点（只能列前提）：1446（两调用点压栈 2 超 1）、1492（压栈 3 超 2）、1523（压栈 3 超 2）、1573（Chrono_Init 点压栈超 1）。
  [直接] 新增 fnpts 1 条结论：EXT 1395 双槽、1424 单槽两个调用点 argc 与压栈逐点对齐，但写型及副作用均未获证实。〔Phase_W05-fnpts-0x20999.md〕
  [直接] EXT 19 记录名为 SetDetailedSimulation，参数数为1。唯一槽位的类型候选为 tag4，来源可见 pushglobal[632] 或 pushframe[2]，不能写成正式形参类型。 〔Phase_W05-EXT19.md〕
  [直接] EXT 177 标识为 Database_SendSynchronization，参数数为1。数据库同步对象或比赛内组同步状态只是名称导出的语义候选，正式类型和写入目标未确定。 〔Phase_W05-EXT177.md〕
  [直接] EXT 205 记录名为 DB_AddRow，参数数为3。典型三槽类型候选均为 tag4，来源候选为 global[10973]、global[1668]、global[642]，不能写成正式形参类型。 〔Phase_W05-EXT205.md〕
  [直接] EXT 206 记录名为 DB_AddRowSpecificKey，参数数为4。观察到的四项槽位候选依次为 tag4、未知、tag4、未知，不能写成正式形参类型。 〔Phase_W05-EXT206.md〕
  [直接] EXT 209 记录名为 DB_DeleteRow，参数数为4。四个槽位的类型候选均为 tag4，不能写成正式形参类型。 〔Phase_W05-EXT209.md〕
  [直接] EXT 210 的记录名为 DB_DeleteNow，参数数为 2；两个实际压栈槽的类型候选只能记为 tag4 标记值，不能上升为正式形参类型。 〔Phase_W05-EXT210.md〕
  [直接] EXT 211 记录名为 DB_DeleteAllRows，参数数为2。两个槽位的类型候选均为 tag4，代表来源观察到 frame 与 global 组合，不能写成正式形参类型。 〔Phase_W05-EXT211.md〕
  [直接] EXT 246 标识为 Join_iSet，参数数为4。加入集合或比赛内组成员写入只是名称导出的语义候选，正式形参顺序、类型和写入目标未确定。 〔Phase_W05-EXT246.md〕
  [直接] EXT 247 记录名为 Join_fSet，参数数为4。观察到的四项槽位候选依次为未知、tag4、tag4、浮点，不能提升为正式形参类型。 〔Phase_W05-EXT247.md〕
  [直接] EXT 248 标识为 Join_szSet，参数数为4。加入集合或比赛内组集合操作只是名称导出的语义候选，正式形参顺序、类型和写入目标未确定。 〔Phase_W05-EXT248.md〕
  [直接] EXT 249 记录名为 Join_iSetAllRows，参数数为2。压栈序列候选为调用返回候选→整数，槽1类型未知，槽2类型候选为整数，不能写成正式形参。 〔Phase_W05-EXT249.md〕
  [直接] EXT 252 记录名为 Join_iAdd，参数数为4。四槽类型候选依次为未知、tag4、未知与整数，不能写成正式形参类型。 〔Phase_W05-EXT252.md〕
  [直接] EXT 254 记录名为 Join_SetListSize，参数数为4。四槽类型候选依次为未知、tag4、tag4与推断值候选，不能写成正式形参类型。 〔Phase_W05-EXT254.md〕
  [直接] EXT 259 标识为 DatabaseSubset_Clear，参数数为1。清除数据库子集或比赛内组子集只是名称导出的语义候选，正式类型和写入目标未确定。 〔Phase_W05-EXT259.md〕
  [直接] EXT 272 标识为 Query_SetRootOperator，参数数为2。设置根操作对象或比赛内组操作上下文只是名称导出的语义候选，正式形参顺序、类型和写入目标未确定。 〔Phase_W05-EXT272.md〕
  [直接] EXT 275 标识为 Operator_Add_OperatorCondition，参数数为2。添加操作条件或比赛内组条件只是名称导出的语义候选，正式形参顺序、类型和写入目标未确定。 〔Phase_W05-EXT275.md〕
  [直接] EXT 276 标识为 Operator_iAddCondition，参数数为4。添加比赛条件或国家队赛事条件只是名称与调用语境导出的语义候选，正式形参顺序、类型和写入目标未确定。 〔Phase_W05-EXT276.md〕
  [直接] EXT 718 IRS_GetCyclistSplineLine 记录参数数为1；参数槽候选为2，类型候选为未知，来源候选为取值候选；写型与副作用未定。 〔Phase_W05-EXT718.md〕
  [直接] EXT 729 IRS_GetProCyclistEscapeDistanceInE1 记录参数数为0；参数槽、类型候选和来源候选均为无参，副作用未定。 〔Phase_W05-EXT729.md〕
  [直接] EXT 783 记录名为 IRS_SendServerDataToClient，参数数为1。唯一槽位的类型候选为未知，来源可见调用返回候选、pushframe[0] 或取值候选，不能写成正式形参类型。 〔Phase_W05-EXT783.md〕
  [直接] EXT 786 IRS_RequestTeamTTStart 记录参数数为1；来源候选为调用返回候选，类型候选为未知，参数槽和副作用未定。 〔Phase_W05-EXT786.md〕
  [直接] EXT 793 IRS_GetAiPlus_CyclistTacticSnapshot 记录参数数为2；来源候选为取值候选→pushframe[0]，类型候选含未知，槽位候选含tag4，副作用未定。 〔Phase_W05-EXT793.md〕
  [直接] EXT 912 NotifyLoadSavedRace 记录参数数为1；参数槽候选为2，槽位标记为tag4，来源候选为pushglobal[11175]，类型与副作用未定。 〔Phase_W05-EXT912.md〕
  [直接] EXT 955 标识为 GameManager_InviteTeams，参数数为3。邀请队伍或比赛内组操作只是名称导出的语义候选，正式形参顺序、类型和写入目标未确定。 〔Phase_W05-08-EXT955.md〕
  [直接] EXT 962 标识为 GameManager_ChangeInvitationState，参数数为3。邀请状态变更只是名称导出的语义候选，正式形参顺序、类型和写入目标未确定。 〔Phase_W05-09-EXT962.md〕
  [直接] EXT 1050 标识为 GameManager_NationalTeamRaceSelect，参数数为3。国家队赛事选择写入只是名称导出的语义候选，正式形参顺序、类型和写入目标未确定。 〔Phase_W05-10-EXT1050.md〕
  [直接] EXT 1051 标识为 GameManager_NationalTeamRaceValidate，参数数为2。国家队赛事校验或布尔验证只是名称和对照记录导出的语义候选，正式形参顺序、类型和写入目标未确定。 〔Phase_W05-11-EXT1051.md〕
  [直接] EXT 1099 标识为 GameManager_iAddObjective，参数数为3。新增目标或比赛内目标数据写入只是名称导出的语义候选，正式形参顺序、类型和写入目标未确定。 〔Phase_W05-12-EXT1099.md〕
  [直接] EXT 1100 标识为 GameManager_RemoveSponsorObjective，参数数为1。移除赞助商目标只是名称导出的语义候选，正式类型和写入目标未确定。 〔Phase_W05-13-EXT1100.md〕
  [直接] EXT 1101 标识为 GameManager_SetSponsorObjectiveType，参数数为3。设置赞助商目标类型只是名称导出的语义候选，正式形参顺序、类型和写入目标未确定。 〔Phase_W05-14-EXT1101.md〕
  [直接] EXT 1130 GameManager_SendNewsStageConfirmation 记录参数数为1；来源候选为pushframe[10]，槽位候选为tag4，类型候选未提供，副作用未定。 〔Phase_W05-EXT1130.md〕
  [直接] EXT 1141 记录名为 GameManager_NotifyLoadGame，参数数为0。参数槽、类型候选与来源均为空，不能写成正式形参类型。 〔Phase_W05-EXT1141.md〕
  [直接] EXT 1157 标识为 GiveTacticalOrder，参数数为 3。战术命令或比赛内订单写入只是名称导出的语义候选，正式形参顺序、类型和写入目标未确定。 〔Phase_W05-03-EXT1157.md〕
  [直接] EXT 1158 标识为 GiveOrderToTeamMates，参数数为3。队友订单或比赛内组指令写入只是名称导出的语义候选，正式形参顺序、类型和写入目标未确定。 〔Phase_W05-04-EXT1158.md〕
  [直接] EXT 1160 GiveDefaultOrderFromStatus 记录参数数为4；来源候选链为pushframe[1]→取值候选→取值候选→pushframe[3]，槽位候选链含tag4→未知→未知→tag4，副作用未定。 〔Phase_W05-EXT1160.md〕
  [直接] EXT 1184 GiveXPBonus 记录参数数为1；参数槽候选为2，槽位标记为tag4；来源候选为pushframe[10]或取值候选，类型候选未提供，副作用未定。 〔Phase_W05-EXT1184.md〕
  [直接] EXT 1185 记录名为 GameManager_AssignScoutToTerritory，参数数为2。第一槽类型候选为 tag4，第二槽类型候选为未知，不能写成正式形参类型。 〔Phase_W05-EXT1185.md〕
  [直接] EXT 1240 记录名为 DateYMD_AddMonth，参数数为2。观察到的槽位候选依次为未知与 tag4，不能写成正式形参类型。 〔Phase_W05-EXT1240.md〕
  [直接] EXT 1241 标识为 DateYMD_AddDay，参数数为2。日期加日或比赛内日期上下文变化只是名称导出的语义候选，正式形参顺序、类型和写入目标未确定。 〔Phase_W05-EXT1241.md〕
  [直接] EXT 1275 标识为 GameManager_BuySkill，参数数为1。购买技能或技能选择写入只是名称导出的语义候选，正式类型和写入目标未确定。 〔Phase_W05-15-EXT1275.md〕
  [直接] EXT 1375 IRC_IsRaceTimeTrial 记录参数数为0；参数槽、类型候选和来源候选均为无参，副作用未定。 〔Phase_W05-EXT1375.md〕
  [直接] EXT 1387 标识为 IRC_GetCyclistIDFromIndex，参数数为1。由索引取得骑手标识只是名称导出的查询语义候选，正式类型、返回约束和副作用未确定。 〔Phase_W05-EXT1387.md〕
  [直接] EXT 1388 记录名为 IRC_GetCyclistIndexFromID，参数数为1。唯一槽位的类型候选为 tag4，来源可见 pushframe 或取值候选，不能写成正式形参类型。 〔Phase_W05-EXT1388.md〕
  [直接] EXT 1393 记录名为 IRC_GetCyclistTeamIndexFromIndex，参数数为1。唯一槽位的类型候选为 tag4，来源可见 pushframe 或取值候选，不能写成正式形参类型。 〔Phase_W05-EXT1393.md〕
  [直接] EXT 1394 记录名为 IRC_GetCyclistIndexInTeam，参数数为1。唯一槽位的类型候选为未知，来源主要记录为取值候选，不能写成正式形参类型。 〔Phase_W05-EXT1394.md〕
  [直接] EXT 1395 记录名为 IRC_GetInTeamSortedCyclistIndexInTeam，参数数为2。两槽类型候选依次为未知与 tag4，常见来源为取值候选和 pushframe，不能写成正式形参类型。 〔Phase_W05-EXT1395.md〕
  [直接] EXT 1397 记录名为 IRC_GetCyclistClassificationValue，参数数为2。两个槽位的类型候选均为 tag4，典型来源为 pushframe[0] 与 pushframe[4]，不能写成正式形参类型。 〔Phase_W05-EXT1397.md〕
  [直接] EXT 1398 记录名为 IRC_GetCyclistClassificationRank，参数数为2。两个槽位类型候选均为 tag4，来源候选依次为 pushframe[0] 与 pushframe[4]，不能写成正式形参类型。 〔Phase_W05-EXT1398.md〕
  [直接] EXT 1409 IRC_GetDayFeelingsInfos 记录参数数为2；参数槽候选为tag4→tag4，来源候选一处为pushframe[0]→pushframe[2]，另一处为取值候选与pushframe[3]，类型和副作用未定。 〔Phase_W05-EXT1409.md〕
  [直接] EXT 1410 IRC_Debug_GetDayFeeling 记录参数数为1；来源候选为调用返回候选，类型候选为未知，参数槽与副作用未定。 〔Phase_W05-EXT1410.md〕
  [直接] EXT 1421 记录名为 IRC_GetNbGroups，参数数为0。参数槽与类型候选均为空，来源也没有可归入参数的项。 〔Phase_W05-EXT1421.md〕
  [直接] EXT 1422 记录名为 IRC_GetGroupName，参数数为1。唯一槽位的类型候选为 tag4，来源可见 pushframe、整数常量或取值候选，不能写成正式形参类型。 〔Phase_W05-EXT1422.md〕
  [直接] EXT 1424 标识为 IRC_GetGroupFromCyclistIndex，参数数为1。由骑手索引取得组标识只是名称导出的查询语义候选，正式类型、返回约束和副作用未确定。 〔Phase_W05-EXT1424.md〕
  [直接] EXT 1429 记录名为 IRC_GetGroupTimeTotalDelay，参数数为1。唯一槽位的类型候选为 tag4，代表来源可见 pushframe，不能写成正式形参类型。 〔Phase_W05-EXT1429.md〕
  [直接] EXT 1430 记录名为 IRC_GetNbCyclistsInGroup，参数数为1。唯一槽位的类型候选为 tag4，来源可见 pushframe、取值候选或调用返回候选，不能写成正式形参类型。 〔Phase_W05-EXT1430.md〕
  [直接] EXT 1435 记录名为 IRC_IsMainGroup，参数数为1。唯一槽位的类型候选为 tag4，来源可见 pushframe 或整数常量，不能写成正式形参类型。 〔Phase_W05-EXT1435.md〕
  [直接] EXT 1446 IRC_GetSprintPosition 记录参数数为1；槽位候选为tag4，但两个调用点均压栈2并超出1，来源候选分别为索引表达式→pushframe[3]与索引表达式→取值候选，类型和副作用未定。 〔Phase_W05-EXT1446.md〕
  [直接] EXT 1448 记录名为 IRC_GetIsMountainSprint，参数数为1。唯一槽位的类型候选为 tag4，来源可见 pushframe 或减表达式，不能写成正式形参类型。 〔Phase_W05-EXT1448.md〕
  [直接] EXT 1449 IRC_SetSprintClassification 记录参数数为3；来源候选链为pushframe[1]→pushframe[5]→pushframe[3]，槽位候选链为tag4→tag4→tag4，类型候选未提供，副作用未定。 〔Phase_W05-EXT1449.md〕
  [直接] EXT 1453 IRC_GetSprintDeltaTimeFromCyclist 记录参数数为2；类型候选为未知→未知；来源候选一处为取值候选→取值候选，另一处为加表达式→取值候选；参数槽与副作用未定。 〔Phase_W05-EXT1453.md〕
  [直接] EXT 1454 IRC_GetSprintRankFromCyclist 记录参数数为2；类型候选为未知→未知；来源候选一处为取值候选→取值候选，另一处为加表达式→取值候选；参数槽与副作用未定。 〔Phase_W05-EXT1454.md〕
  [直接] EXT 1458 记录名为 IRC_GetEndOfRace，参数数为0。参数槽与类型候选均为空，来源也没有可归入参数的项。 〔Phase_W05-EXT1458.md〕
  [直接] EXT 1468 记录名为 IRC_GetCyclistSplinePosition，参数数为1。唯一参数槽的类型只能记为未知候选，常见来源是取值候选。 〔Phase_W05-EXT1468.md〕
  [直接] EXT 1478 IRC_GetCyclistCanSprint 记录参数数为1；来源候选为取值候选，类型候选为未知，参数槽与副作用未定。 〔Phase_W05-EXT1478.md〕
  [直接] EXT 1484 IRC_IsStunnedByProCyclistStealthSkill 记录参数数为1；来源候选为pushframe[4]，槽位候选为tag4，类型候选未提供，副作用未定。 〔Phase_W05-EXT1484.md〕
  [直接] EXT 1492 IRC_SkillTree_getUseNumber 记录参数数为1；调用点均压栈3并超出2，来源候选包含取值候选、pushstr[2050]、pushframe[0]或pushglobal[1244]；类型候选包含未知与字符串，槽位候选含tag4，副作用未定。 〔Phase_W05-EXT1492.md〕
  [直接] EXT 1499 IRC_GetCyclistAttackEffort 记录参数数为1；来源候选为取值候选，类型候选为未知，参数槽与副作用未定。 〔Phase_W05-EXT1499.md〕
  [直接] EXT 1502 标识为 IRC_SetFutureOrderSelected，参数数为2。未来订单选择状态写入只是名称导出的语义候选，正式形参顺序、类型和写入目标未确定。 〔Phase_W05-06-EXT1502.md〕
  [直接] EXT 1504 标识为 IRC_SetRelayDuration，参数数为2。接力持续时长写入只是名称导出的语义候选，正式形参顺序、类型和写入目标未确定。 〔Phase_W05-05-EXT1504.md〕
  [直接] EXT 1510 记录名为 IRC_GetCyclistMaxYellow，参数数为1。唯一槽位的类型候选为 tag4，来源可见 pushframe[0] 或取值候选，不能写成正式形参类型。 〔Phase_W05-EXT1510.md〕
  [直接] EXT 1516 记录名为 IRC_GetCyclistOrder，参数数为1。唯一槽位的类型候选为未知，来源可见取值候选或 pushframe，不能写成正式形参类型。 〔Phase_W05-EXT1516.md〕
  [直接] EXT 1522 IRC_GetTargetedRiderIndex 记录参数数为2；来源候选一处为取值候选→pushglobal[71]，另一处为pushframe[0]→pushframe[2]；类型候选含未知，槽位候选含tag4，副作用未定。 〔Phase_W05-EXT1522.md〕
  [直接] EXT 1523 IRC_GetCyclistTTState 记录参数数为1；两个调用点均压栈3并超出2，来源候选链为pushframe[1]→pushstr[2364]→取值候选，候选标记含槽位tag4、字符串与未知，副作用未定。 〔Phase_W05-EXT1523.md〕
  [直接] EXT 1525 记录名为 IRC_IsCyclistInTTOrReady，参数数为1。唯一槽位的类型候选为 tag4，来源可见 pushframe[0] 或取值候选，不能写成正式形参类型。 〔Phase_W05-EXT1525.md〕
  [直接] EXT 1534 对应 IRC_GetSliderEffortAdvice，参数数为 2。参数槽与来源候选为 pushframe[3]→pushframe[13]，类型候选为 tag4→tag4，不能升格为正式形参或确定类型。 〔Phase_W05-EXT1534.md〕
  [直接] EXT 1540 记录名为 IRC_IsStrategicGroupLeader，参数数为1。唯一槽位的类型候选为 tag4，来源可见 pushframe 或调用返回候选，不能写成正式形参类型。 〔Phase_W05-EXT1540.md〕
  [直接] EXT 1546 对应 IRC_GetRiderPositionInGroup，参数数为 1。参数槽记录为 0x4edd1:取值候选，候选值未知，类型候选只能写未知，来源候选为 RiderPelotonPosition_RefreshDisplay 调用点，不能升格为正式形参。 〔Phase_W05-EXT1546.md〕
  [直接] EXT 1547 对应 IRC_ReceiveLeaderTypes，参数数为 1。参数槽候选为 pushframe[0]，类型候选为 tag4，来源候选为 System_CM5_OnSendLeaderTypes 调用点，不能升格为正式形参。 〔Phase_W05-EXT1547.md〕
  [直接] EXT 1549 对应 IRC_ReceiveInRaceCharacBonus，参数数为 1。参数槽候选为 pushframe[0]，类型候选为 tag4，来源候选为 System_CM5_OnReceiveInRaceCharacBonus 调用点，不能升格为正式形参。 〔Phase_W05-EXT1549.md〕
  [直接] EXT 1550 对应 IRC_GetCyclistInRaceCharacBonus，参数数为 2。来源候选记录为 pushframe[1]→取值候选，类型候选记录为 tag4→未知，第二项的具体槽位与类型不能升格为正式形参。 〔Phase_W05-EXT1550.md〕
  [直接] EXT 1556 IRC_SetFixedCameraToCheckPoint 记录参数数为 1；参数槽候选为槽位tag4，来源候选为 pushframe[6]；类型未定，记录中的数值 3 不能直接解释为类型。 〔Phase_W05-EXT1556.md〕
  [直接] EXT 1573 IRC_GetInRaceTime 记录参数数为1；来源候选为pushglobal[201]，槽位候选为tag4，类型候选未提供；Chrono_Init调用点额外出现索引表达式并压栈超出1，副作用未定。 〔Phase_W05-EXT1573.md〕
  [直接] EXT 1575 记录名为 IRC_GetAIActionType，参数数为1。唯一槽位的类型候选为未知，来源可见取值候选或 pushframe，不能写成正式形参类型。 〔Phase_W05-EXT1575.md〕
  [直接] EXT 1577 标识为 IRC_SetWeather，参数数为1。天气设置值写入只是名称导出的语义候选，正式类型和写入目标未确定。 〔Phase_W05-07-EXT1577.md〕
  [直接] EXT 1590 标识为 IRC_SetCyclistEffort，参数数为 2。设置骑手努力值是名称导出的写型语义候选，正式形参顺序、类型和写入目标均未确定。 〔Phase_W05-01-EXT1590.md〕
  [直接] EXT 1591 标识为 IRC_SetCyclistFutureEffort，参数数为 2。“未来努力值”或预设努力量只是名称导出的语义候选，正式形参顺序、类型和写入目标未确定。 〔Phase_W05-02-EXT1591.md〕
  [直接] EXT 1597 对应 IRC_GetCyclistDistanceFormStart，参数数为 1。参数槽未给出具体槽位，仅有调用返回候选且值未知，类型候选为未知，来源候选为 Inrace_Info_Popup_EventPanel_OnSendInRaceInfo 调用点。 〔Phase_W05-EXT1597.md〕
  [直接] EXT 1683 Map_SendWind 记录参数数为0；参数槽、类型候选和来源候选均无，两个调用点均无参且压栈(推)=0一致，副作用未定。 〔Phase_W05-EXT1683.md〕
  [直接] EXT 1798 记录名为 ProCyclistTriggers_SetFlagDown，参数数为1。唯一槽位的类型候选为 tag4，典型来源为 pushglobal[12800]，不能写成正式形参类型。 〔Phase_W05-EXT1798.md〕

== W06 (条目191 去重191)
  [直接] 47 张施工卡（每卡合并 5 条桥接行，按函数+调用点+EXT 去重），另有 fn 索引 68、point 卡 61；共 191 条（下午 fn 由 38 增至 68）。
  [直接] 施工卡结论只给「前提」：推定压栈数量与 argc 一致的点可列静态可施工，超出/不足/前序未解的点只能列前提与边界；W18 CLOSE 已对其中 46 张做前提闭合，仅 1 个点闭合到 pushframe 层（见 W18）。
  [直接] 施工卡：前五条桥接记录合并为一张施工卡，按所属函数、调用点及 EXT 编号去重后共有两个独立 VM 调用点，分别对应 EXT 246 Join_iSet 和 EXT 239 Join_iGet。 〔Phase_W06-card-031.md〕
  [直接] 施工卡：前五条桥接记录合并为一张施工卡，按所属函数、调用点及 EXT 编号去重后共有三个独立 VM 调用点，分别对应 EXT 241 Join_szGet、EXT 239 Join_iGet 和 EXT 248 Join_szSet。 〔Phase_W06-card-033.md〕
  [直接] 施工卡：前五条桥接记录合并为一张施工卡，共有五个独立 VM 调用点，分别对应 EXT 796、EXT 1448、EXT 729、EXT 1744 和 EXT 1433。 〔Phase_W06-card-035.md〕
  [直接] 施工卡：前五条桥接记录合并为一张施工卡，共有五个独立 VM 调用点，其中 EXT 794、EXT 1460、EXT 1466 的前序压栈未解全，EXT 1528、EXT 1503 的推定压栈数量与调用参数数量一致。 〔Phase_W06-card-037.md〕
  [直接] 施工卡：前五条桥接记录合并为一张施工卡，共有五个独立 VM 调用点，其中 EXT 1588、EXT 1577、EXT 1683、EXT 1430 的推定压栈数量一致，EXT 1460 的前序压栈超出 3 项且未解全。 〔Phase_W06-card-039.md〕
  [直接] 施工卡：前五条桥接记录合并为一张公路赛车手面板施工卡，共有五个独立 VM 调用点，EXT 1591、EXT 726 为双参数调用，EXT 1540、EXT 1468、EXT 1516 为单参数调用，五处推定压栈数量均一致。 〔Phase_W06-card-041.md〕
  [直接] 施工卡：前五条桥接记录合并为一张施工卡，共有五个独立 VM 调用点，EXT 744、EXT 1448、EXT 1546 为单参数调用，EXT 734 为七参数调用，EXT 1522 为双参数调用，五处推定压栈数量均一致。 〔Phase_W06-card-043.md〕
  [直接] 施工卡：前五条桥接记录合并为一张公路赛车手进攻与用力程度施工卡，共有五个独立 VM 调用点，EXT 1494、EXT 1498、EXT 1499 为单参数调用，EXT 1590、EXT 726 为双参数调用，五处推定压栈数量均一致。 〔Phase_W06-card-045.md〕
  [直接] 施工卡：前五条桥接记录合并为一张车手状态与 AIPlus 信息施工卡，共有五个独立 VM 调用点，EXT 1147 的前序压栈超出 2 项且未解全，EXT 1515、EXT 792、EXT 793、EXT 1533 的推定压栈数量均一致。 〔Phase_W06-card-047.md〕
  [直接] 施工卡：前五条桥接记录合并为一张公路赛车手面板控制与车群选择施工卡，共有五个独立 VM 调用点，EXT 1498、EXT 1535、EXT 1540、EXT 1424 为单参数调用，EXT 1538 为双参数调用，五处推定压栈数量均一致。 〔Phase_W06-card-049.md〕
  [直接] 施工卡：前五条桥接记录合并为一张赛中车手状态与计时信息施工卡，共有五个独立 VM 调用点，EXT 1515、EXT 1529、EXT 1573、EXT 1546 为单参数调用，EXT 792 为双参数调用，五处推定压栈数量均一致。 〔Phase_W06-card-051.md〕
  [直接] 施工卡：前五条桥接记录合并为一张车手面板控制与索引查询施工卡，共有五个独立 VM 调用点，EXT 1525、EXT 783、EXT 1387、EXT 1394、EXT 1424 均为单参数调用，五处推定压栈数量均一致。 〔Phase_W06-card-053.md〕
  [直接] 施工卡：前五条桥接记录合并为一张车手面板、赛事排名与功率信息施工卡，共有五个独立 VM 调用点，EXT 1523、EXT 1390、EXT 1053 的前序压栈候选超出，EXT 1504 的前序压栈候选不足，仅 EXT 792 的推定压栈数量一致。 〔Phase_W06-card-055.md〕
  [直接] 施工卡：前五条桥接记录合并为一张赛中事件与初始化处理施工卡，共有五个独立 VM 调用点，EXT 786、EXT 1549、EXT 1547、EXT 17 为单参数调用，EXT 1375 为无参数调用，五处推定压栈数量均一致。 〔Phase_W06-card-057.md〕
  [直接] 施工卡：前五条桥接记录合并为一张赛事模式、战术指令与用力建议施工卡，共有五个独立 VM 调用点，EXT 1663、EXT 793、EXT 1534 的推定压栈数量一致，EXT 1580 不足 1 项，EXT 1157 不足 2 项。 〔Phase_W06-card-059.md〕
  [直接] 施工卡：前五条桥接记录合并为一张领骑类型、战术指令与赛程准备施工卡，共有五个独立 VM 调用点，EXT 1547、EXT 1234、EXT 914 的推定压栈数量一致，EXT 794 超出 1 项，EXT 1158 不足 2 项。 〔Phase_W06-card-061.md〕
  [直接] 施工卡：前五条桥接记录合并为一张赛季统计、地图镜头与赛段信息施工卡，共有五个独立 VM 调用点，EXT 1237、EXT 1236 为无参数调用，EXT 1556、EXT 989、EXT 1223 为单参数调用，五处推定压栈数量均一致。 〔Phase_W06-card-063.md〕
  [直接] 施工卡：前五条桥接记录合并为一张计时赛排名、多人游戏创建与赛前战术施工卡，共有五个独立 VM 调用点，EXT 979、EXT 249 的推定压栈数量一致，EXT 1580 不足 1 项，EXT 1049 超出 4 项，EXT 1157 不足 2 项。 〔Phase_W06-card-065.md〕
  [直接] 施工卡：前五条桥接记录合并为一张默认战术指令、计时赛排名与热门车手信息施工卡，共有五个独立 VM 调用点，EXT 1160、EXT 1451、EXT 1452 的推定压栈数量一致，EXT 1434 超出 1 项，EXT 1691 超出 2 项。 〔Phase_W06-card-067.md〕
  [直接] 施工卡：A 合并前五条桥接行，覆盖 Join_GetRow、DateYMD_AddDay、GetGameMode、Join_szFind、DB_GetNumRows 五个静态调用点，分别核对动作候选、压栈前提与调用先例。 〔Phase_W06-card-069.md〕
  [直接] 施工卡：A 汇总五条桥接行，覆盖 Join_GetNumRows、DB_AddRowSpecificKey、GiveXPBonus、GetIsInterSeason、GameManager_GetStageType 五个静态调用点。 〔Phase_W06-card-071.md〕
  [直接] 施工卡：A 汇总五条桥接行，覆盖 GetSatisfaction、DB_GetNumRows、GetWeeklyProgression、GameManager_IsTimeTrialType、IRC_GetCyclistClassificationRank 五个静态调用点。 〔Phase_W06-card-073.md〕
  [直接] 施工卡：A 汇总五条桥接行，覆盖 DB_DeleteRow、DB_DeleteNow、Operator_iAddCondition、DB_AddRowSpecificKey、GetIsInterSeason 五个静态调用点，其中前两点位于同一函数。 〔Phase_W06-card-075.md〕
  [直接] 施工卡：A 汇总五条桥接行，覆盖解雇、聘用、关联行批量设置、关联查找及玩家队伍查询五类动作候选，前四点推定压栈对齐，第五点超出 2 项且前序未解。 〔Phase_W06-card-077.md〕
  [直接] 施工卡：A 合并五条桥接行，包含训练设置调用点一个、队伍选择管理调用点四个，五点均有对应的 VM 静态调用记录及推定压栈对齐证据。 〔Phase_W06-card-079.md〕
  [直接] 施工卡：A 合并五条桥接行，包含队伍选择管理相关查询调用点四个、助手计划事件调用点一个，三点推定压栈对齐，两点各缺一项且前序未解。 〔Phase_W06-card-081.md〕
  [直接] 施工卡：A 合并五条桥接行，涵盖赞助报价预算、关联列表查找、事件获取、年度队伍赞助商及赞助商信心查询候选，三点推定压栈对齐，一点超出一项，一点缺少一项。 〔Phase_W06-card-083.md〕
  [直接] 施工卡：A 合并五条桥接行，涵盖车手投资、表取行、表行数查询、队伍投资类型查询及关联取行五类动作候选，五点推定压栈项数均与 argc 一致。 〔Phase_W06-card-085.md〕
  [直接] 施工卡：A 合并五条桥接行，涵盖训练周编号获取、训练计划计算、训练计划清除、关联列表计数及整数取值五类动作候选，五点推定压栈项数均与 argc 一致。 〔Phase_W06-card-087.md〕
  [直接] 施工卡：A 合并五条桥接行，涵盖车手属性获取、预订确认消息发送、训练营费用查询、月份最大日数获取及数据库同步五类动作候选，五点推定压栈项数均与 argc 一致。 〔Phase_W06-card-089.md〕
  [直接] 施工卡：A 合并五条桥接行，涵盖训练营取消、日期推进、调试属性设置、车手属性获取及体能峰值获取五类动作候选，四点推定压栈对齐，一点缺少两项且前序未解。 〔Phase_W06-card-091.md〕
  [直接] 施工卡：A 合并五条桥接行，涵盖最小值计算、体能排名重建、日期推进、车手潜力查询及每周变化查询五类动作候选，三点推定压栈对齐，一点缺少两项，一点超出两项。 〔Phase_W06-card-093.md〕
  [直接] 施工卡：A 合并五条桥接行，涵盖日期按月偏移、日期按日偏移、车手疲劳度查询、体能档位查询及车手新鲜度查询五类动作候选，三点推定压栈对齐，一点缺少一项，一点超出两项。 〔Phase_W06-card-095.md〕
  [直接] 施工卡：A 合并五条桥接行，涵盖关联浮点取值、子集选表、查询执行、筛选查询选表及车手潜力查询五类动作候选，四点推定压栈对齐，一点超出两项且前序未解。 〔Phase_W06-card-097.md〕
  [直接] 施工卡：A 合并五条桥接行，涵盖子集全列选择、关联行数查询、子集选表、子集选列及查询构造五类动作候选，五点均有静态调用记录，推定压栈数量全部对齐。 〔Phase_W06-card-099.md〕
  [直接] 施工卡：A 合并五条桥接行，涵盖技能等级查询、职业车手 PComp 查询、技能购买、知识等级查询及职业车手 PComp 增量调整五类动作候选，四点推定压栈对齐，一点缺少一项且前序未解。 〔Phase_W06-card-101.md〕
  [直接] 施工卡：A 合并五条桥接行，涵盖队友子集查询执行、整数限幅、查询根操作符获取、当前日期获取及当前月份获取五类动作候选，五点推定压栈项数均与 argc 一致。 〔Phase_W06-card-103.md〕
  [直接] 施工卡：A 合并五条桥接行，涵盖关联行数查询、列表整数读取、列表整数设置、查询选择及整数条件添加五类动作候选，三点推定压栈对齐，两点各缺一项且前序未解。 〔Phase_W06-card-105.md〕
  [直接] 施工卡：A 合并五条桥接行，涵盖车手疲劳度查询、数据库键检查、RDC 效果解码、当前赛段 ID 获取及 RDC 效果取整五类动作候选，三点推定压栈对齐，两点分别超出两项和三项。 〔Phase_W06-card-107.md〕
  [直接] 施工卡：A 合并五条桥接行，涵盖关联浮点取值、赛段类型查询、车手下一目标获取、人气本地化查询及 E1 突围距离获取五类动作候选，三点推定压栈对齐，一点缺少一项，一点超出两项。 〔Phase_W06-card-109.md〕
  [直接] 施工卡：A 合并五条桥接行，涵盖事件获取、预订确认消息发送、关联浮点设置、数据库全部行删除及单行删除五类动作候选，五点推定压栈项数均与 argc 一致。 〔Phase_W06-card-111.md〕
  [直接] 施工卡：A 合并五条桥接行，涵盖查询执行、日期按日偏移、关联表列标识获取、数据库键检查及关联结果全部行整数设置五类动作候选，五点推定压栈项数均与 argc 一致。 〔Phase_W06-card-113.md〕
  [直接] 施工卡：A 合并五条桥接行，涵盖国家队赛事判断、事件日期获取、国家队赛事选择、日历周期信息获取及 U23 队伍创建五类动作候选，五点推定压栈项数均与 argc 一致。 〔Phase_W06-card-115.md〕
  [直接] 施工卡：A 合并五条桥接行，涵盖赛事队伍数量上限查询、允许的 Fronts 数量上限查询、日期推进、列名获取及关联列表大小设置五类动作候选，四点推定压栈对齐，一点缺少一项且前序未解。 〔Phase_W06-card-117.md〕
  [直接] 施工卡：A 合并五条桥接行，涵盖冲刺排名设置、冲刺奖励数量查询、能力值转星级、关联浮点取值及球探区域指派五类动作候选，四点推定压栈对齐，一点超出一项且前序未解。 〔Phase_W06-card-131.md〕
  [直接] 施工卡：A 合并五条桥接行，涵盖转会查询根操作符设置、操作符条件添加、关联浮点取值、当前年份获取及关联字符串取值五类动作候选，五点推定压栈项数均与 argc 一致。 〔Phase_W06-card-139.md〕
  [直接] 施工卡：A 合并五条桥接行，涵盖车手最佳类别 ID 获取、车手领袖类型位字段查询、CDI 文件更新、事件获取及职业车手首个 TriggerUp 获取五类动作候选，四点推定压栈对齐，一点超出一项且前序未解。 〔Phase_W06-card-147.md〕

== W07 (条目166 去重166)
  [直接] 35 张施工卡（合并 5 条桥接行），另有 fn 66、point 50；共 166 条。W18 CLOSE 覆盖其中 18 张。
  [直接] 施工卡：合并前五条桥接记录，覆盖球探选秀回合、赛中车手信息初始化、下一场比赛数据同步、车手横向位置及 AIPlus 高亮行五个静态调用点，推断压栈数量均一致。 〔Phase_W07-card-034.md〕
  [直接] 施工卡：合并前五条桥接记录，覆盖领袖类型接收、视口状态查询、窗口内车手选择、突围集团判定及赛段热门信息五个静态调用点，前三点推断压栈对齐，后两点分别超出 1 项和 2 项。 〔Phase_W07-card-036.md〕
  [直接] 施工卡：合并前五条桥接记录，覆盖公路赛指令面板的冲刺资格、进攻资格、当前出力、未来出力及出力设置五个静态调用点，推断压栈数量均一致。 〔Phase_W07-card-040.md〕
  [直接] 施工卡：合并前五条桥接记录，覆盖合同谈判限幅、跟随冲刺手资格、列车领队索引、冲刺次数及最大目标功率状态五个静态调用点，第一点与第五点推断压栈对齐，其余三点分别超出 2、2、1 项。 〔Phase_W07-card-042.md〕
  [直接] 施工卡：合并前五条桥接记录，覆盖活动集团索引、冲刺位置、队友战术指令、毒素限制功率及目标奖励整数限幅五个静态调用点，前两点各超出 1 项，第三点缺 2 项，后两点推断压栈对齐。 〔Phase_W07-card-044.md〕
  [直接] 施工卡：合并前五条桥接记录，覆盖车手能量、黄色能量上限、红色能量、合同谈判浮点限幅及格式字符串压力测试五个静态调用点，推断压栈数量均一致。 〔Phase_W07-card-046.md〕
  [直接] 施工卡：合并前五条桥接记录，覆盖集团总时间差、集团车手数量、集团名称、主集团判定及协作说明五个静态调用点，推断压栈数量均一致。 〔Phase_W07-card-048.md〕
  [直接] 施工卡：合并前五条桥接记录，覆盖出发名单 XML 子节点清理、热门集团判定、摔车风险查询、车手属性获取及集团人数查询五个静态调用点，第一、第四、第五点推断压栈对齐，第二、第三点各超出 1 项。 〔Phase_W07-card-052.md〕
  [直接] 施工卡：合并前五条桥接记录，覆盖队内排序车手索引、车手标识转索引、车手所属车队索引、轮换领骑时长及游戏模式查询五个静态调用点，推断压栈数量均一致。 〔Phase_W07-card-054.md〕
  [直接] 施工卡：合并前五条桥接记录，覆盖最大目标功率状态、轮换领骑角色、领骑角色调试颜色条件、赛中车手属性加成及计时赛出发请求五个静态调用点，推断压栈数量均一致。 〔Phase_W07-card-056.md〕
  [直接] 施工卡：合并前五条桥接记录，覆盖个人指令、领袖类型位字段、领袖类型名称、车手领袖类型及依据状态下达默认指令五个静态调用点，推断压栈数量均一致。 〔Phase_W07-card-060.md〕
  [直接] 施工卡：合并前五条桥接记录，覆盖新闻数据行数、车手类型调试颜色条件、冲刺点位置、详细模拟设置及突围集团判定五个静态调用点，推断压栈数量均一致。 〔Phase_W07-card-066.md〕
  [直接] 施工卡：合并前五条桥接记录，覆盖车队年度预算查询、当前日期获取、数据库增行、表行数查询及游戏加载通知五个静态调用点，第一点推断压栈超出 2 项，其余四点推断压栈对齐。 〔Phase_W07-card-070.md〕
  [直接] 施工卡：合并前五条桥接记录，覆盖赞助商目标达成排名、赛事目标积分、日期回合推进、数据库增行及关联结果行数查询五个静态调用点，推断压栈数量均一致。 〔Phase_W07-card-074.md〕
  [直接] 施工卡：合并前五条桥接记录，覆盖赞助商赛事目标达成排名、目标类型设置、目标移除、目标新增及赛事目标积分查询五个静态调用点，推断压栈数量均一致。 〔Phase_W07-card-084.md〕
  [直接] 施工卡：合并前五条桥接记录，覆盖新闻数据行数、当前日期获取、关联列表大小设置、游戏加载通知及技能树精神加成五个静态调用点，推断压栈数量均一致。 〔Phase_W07-card-086.md〕
  [直接] 施工卡：合并前五条桥接记录，覆盖整数选项读取、车手训练疲劳查询、每周进展查询、剩余目标查询及关联列表项设置五个静态调用点，推断压栈数量均一致。 〔Phase_W07-card-088.md〕
  [直接] 施工卡：合并前五条桥接记录，覆盖关联数据行获取、日期天数差计算、日期增加天数、关联列表大小查询及关联末表列标识获取五个静态调用点，推断压栈数量均一致。 〔Phase_W07-card-090.md〕
  [直接] 施工卡：合并前五条桥接记录，覆盖车手竞技状态峰值系数、赛事 HUD 浮点取最大值、公路赛指令面板比例计算、截图工具滑块区间换算及合同谈判浮点限幅五个静态调用点，推断压栈数量均一致。 〔Phase_W07-card-092.md〕
  [直接] 施工卡：合并前五条桥接行，覆盖四个 VM 函数、五个外部调用点，施工对象为调用位置、参数数量与候选压栈来源的静态核对。 〔Phase_W07-card-094.md〕
  [直接] 施工卡：领队请求与可用队友卡片列表，合并五条桥接行，覆盖两个 VM 函数及五个外部调用点，核对事件、技能等级及 Join 操作的静态证据。 〔Phase_W07-card-104.md〕
  [直接] 施工卡：载入游戏对话框删除处理、当日状态获取及训练起始周计算，合并五条桥接行，覆盖四个 VM 函数和五个外部调用点。 〔Phase_W07-card-106.md〕
  [直接] 施工卡：游戏选项编码、车手动机、当日状态、士气及选包数据设置，合并五条桥接行，覆盖五个 VM 函数及五个外部调用点，其中三点候选压栈数量一致，两点超出三项且前序未解。 〔Phase_W07-card-108.md〕
  [直接] 施工卡：载入游戏删除处理、赛事 UCI 条件、国家队事件日期、车手面板字段及休赛期判断，合并五条桥接行，覆盖五个 VM 函数和五个外部调用点，候选压栈数量全部对齐。 〔Phase_W07-card-112.md〕
  [直接] 施工卡：车队邀请、邀请状态变更、赛季 U23 车队标识获取及赛季计划重置与重新初始化，合并五条桥接行，覆盖三个 VM 函数和五个外部调用点，候选压栈数量全部对齐。 〔Phase_W07-card-114.md〕
  [直接] 施工卡：比赛信息面板子集选表与选列、参赛车手列表计数与取值、赛事结果子集清理，合并五条桥接行，覆盖三个 VM 函数和五个外部调用点，候选压栈数量全部对齐。 〔Phase_W07-card-124.md〕
  [直接] 施工卡：车手分类成绩与名次获取、车队邀请、邀请状态变更及正式参赛车手人数获取，合并五条桥接行，覆盖四个 VM 函数和五个外部调用点，候选压栈数量全部对齐。 〔Phase_W07-card-126.md〕
  [直接] 施工卡：国家队最终入选与预选人数获取、器材投资相关指定键增行、比赛 HUD 整数查找及世锦赛判断，合并五条桥接行，覆盖四个 VM 函数和五个外部调用点，候选压栈数量全部对齐。 〔Phase_W07-card-128.md〕
  [直接] 施工卡：地区球探获取、球探知识等级、车手考察指派、球探工作负荷及地区总体知识水平，合并五条桥接行，覆盖两个 VM 函数和五个外部调用点，其中两点候选压栈数量一致，三点前序未解。 〔Phase_W07-card-132.md〕
  [直接] 施工卡：国家队事件日期获取、预订确认消息、装备商数据清理、比赛数据库同步及比赛信息面板查询构造，合并五条桥接行，覆盖五个 VM 函数和五个外部调用点，候选压栈数量全部对齐。 〔Phase_W07-card-134.md〕
  [直接] 施工卡：转会预合同日期处理、转入车手查询与条件构造、雷达容器浮点取小，合并五条桥接行，覆盖三个 VM 函数和五个外部调用点，其中一点候选压栈数量一致，四点输入不足且前序未解。 〔Phase_W07-card-140.md〕
  [直接] 施工卡：球探选秀回合提案、能力星级转换、自定义比较及初始化处理，合并五条桥接行，覆盖三个 VM 函数和五个外部调用点，候选压栈数量全部对齐。 〔Phase_W07-card-142.md〕
  [直接] 施工卡：转会预合同数据清理、年度赞助商获取、字符串筛选条件、车手体能档位及全局难度获取，合并五条桥接行，覆盖五个 VM 函数和五个外部调用点，其中一点候选压栈数量一致，三点不足，一点超出。 〔Phase_W07-card-144.md〕
  [直接] 施工卡：车手排名值获取、星级转能力值、选项整数数组读取、车手类型排名与类别获取，合并五条桥接行，覆盖四个 VM 函数和五个外部调用点，其中一点候选压栈数量一致，一点不足，三点超出。 〔Phase_W07-card-146.md〕
  [直接] 施工卡：游戏载入通知、已保存比赛载入通知、国家队赛事事件获取、职业车手升级标志处理及赛前装备初始化，合并五条桥接行，覆盖五个 VM 函数和五个外部调用点，候选压栈数量全部对齐。 〔Phase_W07-card-148.md〕

== W08 (条目341 去重337)
  [直接] 341 条 `fn-*` 全部为「界面入口候选」，无一条确认控件可见或界面事件来源（确认型 0）。
  [直接] 覆盖 331 个不同函数、78 个不同 EXT 编号；每条记录该函数内全部 `CALL EXT` 的 ip、argc 与压栈对齐。
  [直接] 16:03 起界面 `fn-*` 仅剩 224 条（W16 404 条）在池里被冻结、不派发（`FREEZE_LOW_YIELD`），本路自 341 篇后不再增长。

== W09 (条目239 去重179)
  [直接] 239 条：case 68、point 128，另借做 drill 24 / close 6 / fnpts 13；无新增 iRole 直接读者，与源路 W01 结论一致。
  [直接] case 条目只确认某函数存在某 EXT 调用先例（如 EXT 1387 `IRC_GetCyclistIDFromIndex`、EXT 1547 `IRC_ReceiveLeaderTypes`、EXT 1540），不将 EXT 与 iRole 绑定。

== W10 (条目311 去重311)
  [直接] 311 条（case 179、point 132）中 286 条为候选/未证型；25 条非候选全是单点调用先例（「唯一先例是 X 在 ip=… 调用 EXT n，只支持调用记录，不支持签约/解约/落盘」）。
  [直接] 代表条目：`New_TransfertFilterRow@0x2e0284` 的 `ip=0x2e07f1` 记录 EXT 242 三参调用，与签约链的连接未获证。〔Phase_W10-point-0x2e07f1.md〕
  [直接] 备路补完 W02 同域未覆盖的 tab 筛选/合同面板点，未产生新事实。

== W11 (条目249 去重203)
  [直接] 249 条（case 49、point 88、fn 68，另借做 close 9 / drill 30 / fnpts 5）中 234 条候选/未证型；未新增兴趣或拒绝冷却写入证据。
  [直接] 重申列事实：`DYN_procyclist_contract_offer.value_i_interest` 存档有值；`DYN_contract_cyclist_offer.iPatienceTries` 在对照存档记录中未出现。

== W12 (条目414 去重414)
  [直接] 只读组备路：81 个 `EXT…` 档案 + fn 64 + point 269 = 414 条；与 W04 合并后覆盖 169 个只读组 EXT（无重复），全库 295/295。
  [未解决] 4 处 EXT 记载自相矛盾（见下方 ⚠ 未解决）：1270（参数记 1 但压栈 0 不足 1）、1306（无参与数字 1 并存）、1323、1605（调用例与调用点记录不能统一）。
  [直接] EXT 80 名称记录为 fmin，参数数记录为2。来源候选包括调用返回候选、浮点常量与 frame 槽。类型候选出现未知标记与浮点，均只作候选。 〔Phase_W12-EXT80.md〕
  [直接] EXT 84 名称记录为 fclamp，参数数记录为3。来源候选包括 pushframe、取值候选、调用返回候选与 pushglobal。类型候选出现浮点常量，均只作候选。 〔Phase_W12-EXT84.md〕
  [直接] EXT 85 名称记录为 iclamp，参数数记录为3。来源候选包括 pushframe、整数常量、减表达式、索引表达式、pushglobal 与调用返回候选。类型候选出现整数和推断值标记，均只作候选。 〔Phase_W12-EXT85.md〕
  [直接] EXT 90 名称记录为 getratio，参数数记录为 3。来源候选包括 pushframe[4]、pushglobal、取值候选，类型候选包括浮点、整数、字符串，均不得升格为正式形参类型。 〔Phase_W12-EXT90.md〕
  [直接] EXT 212 名称记录为 DB_IsKey，参数数记录为3。来源候选包括 pushglobal[10972]、pushglobal[8881]、pushframe[0]、其他 frame 槽与取值候选。类型候选只见槽位tag4标记，未见具体数值或字符串类型标签。 〔Phase_W12-EXT212.md〕
  [直接] EXT 217 Column_GetName 登记参数数为 3，调用点 argc=3，推定压栈数为 2，缺少一项来源，三个参数槽尚未完全对齐。 〔Phase_W12-EXT217.md〕
  [直接] EXT 228 Join_Sort 记录参数:2，来源主序列候选为调用返回候选后接 pushglobal[652] 或 pushglobal[653]，类型候选为未知、tag4，不能推出正式形参。 〔Phase_W12-EXT228.md〕
  [直接] EXT 233 Join_GetRow 记录参数:4，来源候选序列为调用返回候选、pushframe 或表达式或整数常量、pushglobal[641/643]、pushglobal[642]，类型候选为未知、tag4、tag4、tag4。 〔Phase_W12-EXT233.md〕
  [直接] EXT 237 名称记录为 Join_iListFind，参数数记录为4。来源候选包括调用返回候选、pushglobal、pushframe 与取值候选。类型候选仅见首槽未知标记和其余槽位tag4，未见具体类型标签。 〔Phase_W12-EXT237.md〕
  [直接] EXT 240 Join_fGet 记录参数:3，主来源候选为调用返回候选、pushglobal[642]、pushglobal[1554]，类型候选为未知、tag4、tag4，不能推出正式形参。 〔Phase_W12-EXT240.md〕
  [直接] EXT 241 Join_szGet 记录参数:3，来源序列候选为调用返回候选、pushglobal[642]、pushframe[4]，类型候选为未知、tag4、tag4，不能将候选当正式类型。 〔Phase_W12-EXT241.md〕
  [直接] EXT 243 Join_iListGet 记录参数:4，主来源候选为调用返回候选、pushglobal[642]、pushframe 槽、pushframe 槽，类型候选为未知、tag4、tag4、tag4。 〔Phase_W12-EXT243.md〕
  [直接] EXT 262 Subset_SelectTable2 被记录为两参数，槽位证据为 tag4→tag4。pushframe[6] 与 pushglobal[7991] 仅是来源候选，不能推出固定类型或正式形参。 〔Phase_W12-EXT262.md〕
  [直接] EXT 263 Subset_SelectColumn 记录参数:2，槽位证据为 tag4→tag4。来源候选通常为 pushframe 槽后接 pushglobal 值，另有取值候选变体，不能推出正式类型或形参。 〔Phase_W12-EXT263.md〕
  [直接] EXT 264 名称记录为 Subset_SelectAllRows，参数数记录为2。来源候选包括 pushframe[0]、pushframe[1]、pushglobal[8881] 与取值候选。类型候选只见槽位tag4标记，未见具体数值或字符串类型标签。 〔Phase_W12-EXT264.md〕
  [直接] EXT 269 Query_Constructor 记录参数:1，显式槽位为 tag4。来源以 pushframe 槽为主，另有取值候选，类型只能保留 tag4 候选，不能推出正式形参。 〔Phase_W12-EXT269.md〕
  [直接] EXT 271 Query_Select 记录参数:2，但槽位未对齐，压栈(推)=1不足1，现有来源只有调用返回候选，类型为未知且不能补写第二槽。 〔Phase_W12-EXT271.md〕
  [直接] EXT 273 Query_GetRootOperator 记录参数:1，显式槽位类型候选为 tag4，来源为 pushframe 槽，不能推出正式形参或固定帧索引。 〔Phase_W12-EXT273.md〕
  [直接] EXT 291 Query_SelectWhereIntDifferent 登记参数数为 3，两个调用点均为 argc=3，推定压栈数均为 3，参数数量一致，来源存在差异。 〔Phase_W12-EXT291.md〕
  [直接] EXT 298 Query_SelectTable 登记参数数为 2，三个调用点均为 argc=2，推定压栈数均与之相符。 〔Phase_W12-EXT298.md〕
  [直接] EXT 301 名称记录为 Join_Constructor，参数数记录为2。来源候选包括 pushglobal、pushstr、调用返回候选、取值候选与 pushframe。类型候选出现字符串推送与槽位tag4标记，均只作候选。 〔Phase_W12-EXT301.md〕
  [直接] EXT 734 IndividualOrder 登记参数数为 7，两个调用点均为 argc=7，推定压栈数均为 7，参数数量对齐，来源及类型证据存在差异。 〔Phase_W12-EXT734.md〕
  [直接] EXT 736 DebugAIForceFall 登记参数数为 1，调用点 argc=1，推定压栈数为 1，唯一参数槽来自 pushframe[0]，类型记录为槽位tag4。 〔Phase_W12-EXT736.md〕
  [直接] EXT 743 CyclistIsElectronAndHasTypeToShow 登记参数数为 1，调用点 argc=1，推定压栈数为 1，唯一参数槽来源为取值候选，类型未知。 〔Phase_W12-EXT743.md〕
  [直接] EXT 744 CyclistIsSprinterAndHasTypeToShow 登记参数数为 1，调用点 argc=1，推定压栈数为 1，唯一参数槽来源为取值候选，类型未知。 〔Phase_W12-EXT744.md〕
  [直接] EXT 749 CyclistIsPuncherAndHasTypeToShow 登记参数数为 1，调用点 argc=1，推定压栈数为 1，唯一参数槽来源为取值候选，类型未知。 〔Phase_W12-EXT749.md〕
  [直接] EXT 795 GetLeaderTypeName 登记参数数为 1，调用点 argc=1，推定压栈数为 1，唯一参数槽来自 pushframe[0]，类型记录为槽位tag4。 〔Phase_W12-EXT795.md〕
  [直接] EXT 797 GetRiderLeaderTypeBitField 登记参数数为 1，调用点 argc=1，推定压栈数为 1，唯一参数槽来源为取值候选，类型未知。 〔Phase_W12-EXT797.md〕
  [直接] EXT 809 GameManager_GetCyclistTypeRiderRank 登记参数数为 2，调用点 argc=2，推定压栈数为 3，超出一项，两个参数槽归属未对齐。 〔Phase_W12-EXT809.md〕
  [直接] EXT 815 名称记录为 GameManager_fStarValueToAbility，参数数记录为2。来源候选包括 pushframe[17] 与 pushglobal[631]、pushglobal[632]。类型候选仅见槽位tag4，未见具体类型标签。 〔Phase_W12-EXT815.md〕
  [直接] EXT 836 GameManager_StageDataList_GetVariant 登记参数数为 2，两个调用点均为 argc=2，推定压栈数均为 2，参数数量对齐，第二槽来源存在差异。 〔Phase_W12-EXT836.md〕
  [直接] EXT 841 名称记录为 GetIntArrayData，参数数记录为2。来源候选包括索引表达式、取值候选与整数常量。类型候选出现推断值、未知与整数标记，均只作候选。 〔Phase_W12-EXT841.md〕
  [直接] EXT 897 名称记录为 EquipmentsPreraceInit，参数数记录为1。来源候选包括调用返回候选与 pushframe[3]，类型候选仅见未知标记，未见具体类型标签。 〔Phase_W12-EXT897.md〕
  [直接] EXT 904 名称记录为 GameManager_GetEquipmentRatioScore，参数数记录为3。来源候选包括 pushframe、取值候选、pushstr、pushglobal 与调用返回候选。类型候选仅见槽位tag4和字符串推送，均只作候选。 〔Phase_W12-EXT904.md〕
  [直接] EXT 914 GameManager_PrepareStage 登记参数数为 0，三个调用点均为 argc=0，推定压栈数均为 0，无显式参数槽及对应类型候选。 〔Phase_W12-EXT914.md〕
  [直接] EXT 970 名称记录为 GameManager_GetStageDistance，参数数记录为1。来源候选包括 pushframe、pushstr 与槽位tag4，字符串仅作类型线索。 〔Phase_W12-EXT970.md〕
  [直接] EXT 973 GameManager_IsTimeTrialType 登记参数数为 1，两个调用点均为 argc=1，推定压栈数均为 1，唯一参数槽来源均为调用返回候选。 〔Phase_W12-EXT973.md〕
  [直接] EXT 975 GameManager_GetStageTypeName 登记参数数为 1，两个调用点均为 argc=1，推定压栈数均为 1，唯一参数槽来源均为调用返回候选，具体类型未知。 〔Phase_W12-EXT975.md〕
  [直接] EXT 978 GameManager_GetSprintType 登记参数数为 2，两个调用点均为 argc=2，其中一个推定压栈数为 2，另一个仅为 1，缺少一项来源。 〔Phase_W12-EXT978.md〕
  [直接] EXT 979 名称记录为 GameManager_GetSprintName，参数数记录为2。来源候选包括取值候选、加表达式、pushframe、索引表达式、整数常量、调用返回候选与字符串推送。类型候选仅见未知到推断值线索，均只作候选。 〔Phase_W12-EXT979.md〕
  [直接] EXT 983 GameManager_GetSprintNumBonus 登记参数数为 2，调用点 argc=2，推定压栈数为 3，超出一项，两个参数槽归属未对齐。 〔Phase_W12-EXT983.md〕
  [直接] EXT 995 GameManager_FindBestCalendar 登记参数数为 1，调用点 argc=1，推定压栈数为 1，唯一参数槽来自 pushframe[5]，类型记录为槽位tag4。 〔Phase_W12-EXT995.md〕
  [直接] EXT 1032 GameManager_GetRankingLastUpdate 登记参数数为 0，两个调用点均为 argc=0，无显式参数槽及对应类型候选，其中一个调用点推定压栈超出 1 项。 〔Phase_W12-EXT1032.md〕
  [直接] EXT 1038 名称记录为 GameManager_GetNumPreSelection，参数数记录为2。来源候选包括调用返回候选、pushframe、pushstr 与取值候选。类型候选仅见首槽未知标记和槽位tag4，均只作候选。 〔Phase_W12-EXT1038.md〕
  [直接] EXT 1053 名称记录为 GameManager_GetHumanTeam，参数数记录为0。参数槽、来源与具体类型候选均未记录，不能据名称推定返回值或副作用。 〔Phase_W12-EXT1053.md〕
  [直接] EXT 1073 GameManager_GetObjectiveSuccessRank 登记参数数为 1，两个调用点均为 argc=1，推定压栈数均为 1，唯一参数槽均来自帧槽，帧槽编号不同。 〔Phase_W12-EXT1073.md〕
  [直接] EXT 1085 GameManager_SponsorAcceptContract 登记参数数为 2，调用点 argc=2，推定压栈数为 2，参数来源依次为取值候选及帧槽 5，压栈已对齐。 〔Phase_W12-EXT1085.md〕
  [直接] EXT 1086 GameManager_SponsorNewFakeContract 登记参数数为 5，调用点 argc=5，推定压栈数为 2，缺少三项来源，五个参数槽尚未对齐。 〔Phase_W12-EXT1086.md〕
  [直接] EXT 1121 StressTestFormatString 登记参数数为 0，调用点 argc=0，推定压栈数为 0，无显式参数槽及对应类型候选。 〔Phase_W12-EXT1121.md〕
  [直接] EXT 1134 GameManager_GetMaxTeamForRace 登记参数数为 1，两个调用点均为 argc=1，推定压栈数均为 1，唯一参数槽来源均为调用返回候选，具体类型未知。 〔Phase_W12-EXT1134.md〕
  [直接] EXT 1136 GameManager_GetConflictingRaces 登记参数数为 4，两个调用点均为 argc=4，推定压栈数均为 2，各缺少两项来源，参数槽归属未对齐。 〔Phase_W12-EXT1136.md〕
  [直接] EXT 1148 GetWeeklyProgression 登记参数数为 2，两个调用点均为 argc=2，推定压栈数均为 2，来源依次为帧槽及全局槽，具体槽号存在差异。 〔Phase_W12-EXT1148.md〕
  [直接] EXT 1150 GameManager_GetRationalDayFeeling 登记参数数为 1，调用点 argc=1，推定压栈数为 1，唯一参数槽来源为调用返回候选，类型未知。 〔Phase_W12-EXT1150.md〕
  [直接] EXT 1153 GameManager_GetVariantCountry 登记参数数为 2，调用点 argc=2，推定压栈数为 2，两个参数槽均来自取值候选，具体类型均未知。 〔Phase_W12-EXT1153.md〕
  [直接] EXT 1154 GameManager_GetVariantCountryFromCDS 登记参数数为 1，两个调用点均为 argc=1，推定压栈数均为 3，各超出两项，唯一参数槽的来源尚未确证。 〔Phase_W12-EXT1154.md〕
  [直接] EXT 1188 名称记录为 GameManager_iGetScoutOnTerritory，参数数记录为2。来源候选包括取值候选与 pushframe[0]。类型候选记录为未知，未见具体类型标签。 〔Phase_W12-EXT1188.md〕
  [直接] EXT 1190 名称记录为 GameManager_iGetScoutKnwlLevel，参数数记录为2。来源候选包括 pushframe[18]、pushframe[0] 与调用返回候选。类型候选仅见槽位tag4与未知返回候选，均只作候选。 〔Phase_W12-EXT1190.md〕
  [直接] EXT 1191 GameManager_iGetGlobalKnwlTerritory 登记参数数为 2，三个调用点均为 argc=2，但推定压栈数均为 4，超出 2 项，参数槽归属未对齐。 〔Phase_W12-EXT1191.md〕
  [直接] EXT 1205 GetFitnessPeakValues 登记参数数为 2，两个调用点均为 argc=2，推定压栈数均为 2，首槽来源不同，次槽均来自 pushframe[0]。 〔Phase_W12-EXT1205.md〕
  [直接] EXT 1206 GetCyclistAllPeakCoeffs 登记参数数为 2，两个调用点均为 argc=2，推定压栈数均为 2，首槽来源不同，次槽均来自 pushframe[0]。 〔Phase_W12-EXT1206.md〕
  [直接] EXT 1219 名称记录为 GameManager_fGetPotentialTypeRider，参数数记录为2。来源候选包括索引表达式、pushframe[0]、pushglobal、取值候选、字符串推送、拼接表达式与加表达式。类型候选仅见推断值、槽位tag4和字符串线索，均只作候选。 〔Phase_W12-EXT1219.md〕
  [直接] EXT 1234 DateYMD_GetCurrentDate 记录参数:0，槽位与类型均为无参，正常调用不提供来源值，不能补写正式形参。 〔Phase_W12-EXT1234.md〕
  [直接] EXT 1235 DateYMD_GetCurrentYear 记录参数:0，槽位与类型均为无参，正常调用不提供来源值，不能补写正式形参。 〔Phase_W12-EXT1235.md〕
  [直接] EXT 1237 名称记录为 DateYMD_GetCurrentDay，参数数记录为0。参数槽、来源与具体类型候选均未记录，不能据名称推定返回值或副作用。 〔Phase_W12-EXT1237.md〕
  [直接] EXT 1251 名称记录为 DateYMD_DiffInDay，参数数记录为3。来源候选包括 pushframe[6]、pushframe[7]、pushglobal[632]、取值候选与调用返回候选。类型候选出现整数常量和字符串推送，均只作候选。 〔Phase_W12-EXT1251.md〕
  [直接] EXT 1263 名称记录为 Event_GetEventDate，参数数记录为3。来源候选包括 pushframe、pushglobal 与调用返回候选。类型候选仅见槽位tag4标记，未见具体类型标签。 〔Phase_W12-EXT1263.md〕
  [直接] EXT 1264 名称记录为 Event_GetEvent，参数数记录为2。来源候选是 frame 槽与 global 槽，frame 索引和 global 索引均有变化。类型候选仅见槽位tag4标记，未见具体类型标签。 〔Phase_W12-EXT1264.md〕
  [直接] EXT 1270 GameManager_ProCyclistAddPComp 的参数槽计数可直接记为 1；类型候选、参数值来源与副作用均未确定。 ⚠ 未解决：参数记录给出 1，但 VM 点同时记录压栈(推)=0 不足1 前序未解；两者只能并列保留，不能补造缺失的前序。 〔Phase_W12-EXT1270.md〕
  [直接] EXT 1271 名称记录为 GameManager_GetProCyclistPcomp，参数数记录为0。参数槽、来源与具体类型候选均未记录，不能据名称推定返回值或副作用。 〔Phase_W12-EXT1271.md〕
  [直接] EXT 1276 名称记录为 GameManager_GetSkillLevel，参数数记录为1。来源候选包括 pushglobal、取值候选、pushframe、字符串推送、拼接表达式与零比较。类型候选仅见槽位tag4及字符串推送线索，均只作候选。 〔Phase_W12-EXT1276.md〕
  [直接] EXT 1278 GameManager_SkillTree_MentalBonus 登记参数数为 0，三个调用点均为 argc=0，无显式参数槽及对应类型候选，但仅一个调用点压栈对齐，另两个均超出 3 项。 〔Phase_W12-EXT1278.md〕
  [直接] EXT 1294 名称记录为 GameManager_GetNextCyclistObjective，参数数记录为2。来源候选包括 pushframe、pushglobal[9381] 与调用返回候选。类型候选仅见槽位tag4，未见具体类型标签。 〔Phase_W12-EXT1294.md〕
  [直接] EXT 1306 GameManager_ComputeTrainingProgram 的参数槽直接证据指向 0；类型候选、参数值来源与副作用均未确定；另有未标注数字 1，含义未解。 ⚠ 未解决：一处记录参数:0，另一处同项出现数字1但同时标为无参，VM 点又记录 argc=0；数字1的列义未明，不能强行统一。 〔Phase_W12-EXT1306.md〕
  [直接] EXT 1310 名称记录为 GameManager_iGetRemainingTarget，参数数记录为1。来源候选包括 pushglobal[9465]、pushglobal[9466]、pushframe[12]与字符串推送。类型候选仅见槽位tag4和字符串线索，均只作候选。 〔Phase_W12-EXT1310.md〕
  [直接] EXT 1315 名称记录为 GameManager_NewInvestmentCyclist，参数数记录为2。来源候选包括取值候选、调用返回候选与 pushframe。类型候选记录为未知，未见具体类型标签。 〔Phase_W12-EXT1315.md〕
  [直接] EXT 1323 GameManager_GetTeamInvestmentType 的参数槽可直接确认记录为 2；类型候选为槽位tag4对应未知，参数来源仅有 pushframe[5] 取值候选，副作用未确定。 ⚠ 未解决：一处记录调用例为无，另有 VM 点记录 NewAssistant_MaterialInvestment_DialogImportance 调用 EXT 1323；调用例字段与调用点记录不能直接统一。 〔Phase_W12-EXT1323.md〕
  [直接] EXT 1605 GameOption_RoundRDC_Effect 的参数槽可直接确认记录为 1；类型候选为未知、字符串、字符串与槽位tag4的链式记录；来源仅有取值候选链，副作用未确定。 ⚠ 未解决：一处记录调用例为无，另有 VM 点记录 Window_GameOptions_OnCommitValue 调用 EXT 1605；同时参数:1与未对齐、压栈超出3并存，调用例和栈状态均不能直接统一。 〔Phase_W12-EXT1605.md〕
  [直接] EXT 1606 GameOption_DecodeRDC_Effect 登记参数数为 1，同一函数内两个调用点均为 argc=1，推定压栈数均为 1，唯一参数槽来源均为调用返回候选，具体类型未知。 〔Phase_W12-EXT1606.md〕
  [直接] EXT 1609 名称记录为 OptionLibrary_GetIntOption，参数数记录为1。来源候选包括 pushglobal、pushframe、取值候选、调用返回候选与索引表达式。类型候选出现浮点常量和字符串推送，均只作候选。 〔Phase_W12-EXT1609.md〕
  [直接] EXT 1687 名称记录为 GetProgressionSlopeZone，参数数记录为1。来源候选为 pushframe[0]，类型候选仅见槽位tag4，未见具体类型标签。 〔Phase_W12-EXT1687.md〕
  [直接] EXT 1799 名称记录为 ProCyclistTriggers_GetValue，参数数记录为1。来源候选为 pushglobal，global 索引在样本中变化。类型候选仅见槽位tag4，未见具体类型标签。 〔Phase_W12-EXT1799.md〕

== W13 (条目216 去重207)
  [直接] 写型组备路：37 个 `EXT…` 档案 + fn 65 + point 88 + drill 16 + close 3 + fnpts 7 = 216 条；与 W05 合并覆盖 126 个写型组 EXT（无重复）。
  [直接] EXT 143 XML_DeleteChildren 记录为单参数。可直接列出的槽位候选是 pushframe[3]，槽位tag4 只能作为标签候选，具体数据类型与实际副作用未定。 〔Phase_W13-EXT143.md〕
  [直接] EXT 726 IRS_GetCyclistEffort 记录为双参数。参数槽候选为 pushframe[2] 与 push常量(整数)，槽位tag4到整数的对应只能作为类型候选，未给出更具体类型。 〔Phase_W13-EXT726.md〕
  [直接] EXT 785 IRS_RequestRiderTTStart 记录为单参数。槽位候选是 pushframe[1]，槽位tag4只能作为标签候选，具体数据类型未定。 〔Phase_W13-EXT785.md〕
  [直接] EXT 792 IRS_GetAiPlus_CyclistPowerSnapshot 记录为双参数。一个槽位来源候选为取值候选到 pushframe[0]，另一个为未知到槽位tag4候选，实际类型未定。 〔Phase_W13-EXT792.md〕
  [直接] EXT 910 GameManager_CreateU23Team 记录为三参数。三个参数位置的来源候选依次为调用返回候选、取值候选、取值候选，三者类型均记录为未知，具体槽号未定。 〔Phase_W13-EXT910.md〕
  [直接] EXT 932 fn_bRessourceManager_UpdateCdiFile 记录为零参数。参数槽、类型候选和参数来源均为空，现有记录不支持额外入参。 〔Phase_W13-EXT932.md〕
  [直接] EXT 989 GameManager_SetFavorisForStage 记录为参数:1。可直接支持的参数槽候选是 pushframe[3]，TournamentHeaderListener_Loop 处还有槽位tag4 记录。tag4 只能作为标签候选，不能据此定型。 〔Phase_W13-EXT989.md〕
  [直接] EXT 1060 GameManager_SetTrainerAndExercise 记录为双参数，参数槽只能列候选。一个取值候选明确指向 pushframe[0]，另一个记录为未知并带槽位tag4，二者具体类型均未定。 〔Phase_W13-EXT1060.md〕
  [直接] EXT 1186 GameManager_AssignScoutToCyclist 的参数数量记录为 3。槽位只能列候选，现有记录仅有未对齐、调用返回候选与未知，未给出可定名槽号。类型候选保持未知，来源候选为调用返回值，另外两项仍缺。 〔Phase_W13-EXT1186.md〕
  [直接] EXT 1216 SetDebugCaracValue 的记录参数数为3。槽位仅能保留调用位置候选，现有记录标出未对齐和调用返回候选，未给出可确认槽号。类型候选为未知，单一来源候选为调用返回值，另两项仍缺。 〔Phase_W13-EXT1216.md〕
  [直接] EXT 1307 GameManager_ClearTrainingProgram 记录为零参数。参数槽、类型候选和参数来源均为空，现有记录不支持额外入参。 〔Phase_W13-EXT1307.md〕
  [直接] EXT 1368 IRC_GetMyProCyclistTrainLeaderIndex 记录为零参数。调用前出现零比较与取值候选，类型候选为布尔候选到未知，但这些前序值不能据此定为 EXT 参数。 〔Phase_W13-EXT1368.md〕
  [直接] EXT 1379 IRC_SelectCyclistInWindow 记录为五参数。来源候选依次为 push常量(整数)、取值候选、取值候选、取值候选、取值候选，类型候选依次为整数、未知、未知、未知、未知。 〔Phase_W13-EXT1379.md〕
  [直接] EXT 1390 IRC_GetTeamNumCyclists 记录为单参数。可直接列出的槽位候选是 pushframe[5]，槽位tag4 只能作为标签候选。另两处调用显示索引表达式与取值候选，但压栈超出，具体槽位和类型仍未定。 〔Phase_W13-EXT1390.md〕
  [直接] EXT 1427 IRC_GetActiveGroupIndex 记录为零参数。索引表达式与推断值出现在调用前序，不能据此列为参数槽，类型只能保留未知。 〔Phase_W13-EXT1427.md〕
  [直接] EXT 1433 IRC_IsBreakaway 记录为单参数。可直接列出的槽位候选是 pushframe[3]，槽位tag4 只能作为标签候选。StageProfile_OnRefreshPeloton 两处调用与该候选一致，BreakawayGroupStatus_ForwardLoop 处仍有索引表达式和取值候选未解。 〔Phase_W13-EXT1433.md〕
  [直接] EXT 1434 IRC_IsFavoriteGroup 记录为单参数。前序出现零比较与取值候选，布尔候选到未知仅能作为类型和来源候选，具体参数槽未定。 〔Phase_W13-EXT1434.md〕
  [直接] EXT 1445 IRC_GetNbSprints 记录为零参数。pushframe[1]与槽位tag4只出现在调用前序候选中，不能据此列为参数槽，类型仍未定。 〔Phase_W13-EXT1445.md〕
  [直接] EXT 1451 IRC_GetCyclistFromSprintRank 记录为双参数。槽位只能列候选，现有记录指向两个加表达式产生的推断值，另一调用点还包含一个取值候选。具体数据类型未定。 〔Phase_W13-EXT1451.md〕
  [直接] EXT 1452 IRC_GetCyclistTimeFromSprintRank 记录为双参数。两个来源候选均为加表达式产生的推断值，具体槽位和数据类型未定。 〔Phase_W13-EXT1452.md〕
  [直接] EXT 1466 IRC_GetActiveCyclistSplineAngle 记录为单参数。前序列出取值候选、pushstr[2050]、push常量(浮点)和另一取值候选，类型候选为未知、字符串、浮点、未知，但不能据此前序值确定正式参数槽。 〔Phase_W13-EXT1466.md〕
  [直接] EXT 1485 IRC_SkillTree_GetFallRisk，名录标注参数数为 0，调用点 argc=0，显式实参槽数一致为 0。 〔Phase_W13-EXT1485.md〕
  [直接] EXT 1493 IRC_GetCyclistCanFollowSprinter，名录参数数为 1，调用点 argc=1，显式实参槽数一致为 1，推算压栈 3 项，超出 2 项。 〔Phase_W13-EXT1493.md〕
  [直接] EXT 1500 IRC_GetCyclistFutureEffort 记录为单参数。槽位只能列取值候选，未给出具体槽号，类型记录为未知。 〔Phase_W13-EXT1500.md〕
  [直接] EXT 1513 IRC_HasPowerLimitedByToxins 记录为单参数。槽位只能列取值候选，未给出具体槽号，类型记录为未知。 〔Phase_W13-EXT1513.md〕
  [直接] EXT 1515 IRC_GetCyclistSpeedValue 记录为单参数。AIPlus_Box_PowerInfo_Update 路径的槽位候选是 pushframe[0]，槽位tag4只能作为标签候选。RoadRiderStatus_Refresh 路径有取值候选与 pushstr[2050]，但压栈超出，类型仍未定。 〔Phase_W13-EXT1515.md〕
  [直接] EXT 1526 IRC_IsAttackingCyclist，名录参数数为 1，调用点 argc=1，推算压栈 1 项，显式实参槽数一致，压栈已对齐。 〔Phase_W13-EXT1526.md〕
  [直接] EXT 1528 IRC_GetCollaborationExplanation 记录为双参数。RoadIndirectOrderPanel_UpdateOrders 路径的槽位候选为 pushframe[2] 加未知槽位tag4，另一处调用显示 pushframe[3] 与 pushframe[20]，因此具体槽位和类型均未定。 〔Phase_W13-EXT1528.md〕
  [直接] EXT 1529 IRC_HasRoleRelayer，名录参数数为 1，调用点 argc=1，推算压栈 1 项，唯一显式实参槽来源为 pushframe[3]，压栈已对齐。 〔Phase_W13-EXT1529.md〕
  [直接] EXT 1533 IRC_IsCyclistAtMaxPowerWanted，名录参数数为 1，调用点 argc=1，推算压栈 1 项，唯一显式实参槽来源为 pushframe[0]，压栈已对齐。 〔Phase_W13-EXT1533.md〕
  [直接] EXT 1535 IRC_IsInProCyclistStrategicGroup 记录为单参数。RoadRiderPanelManagerCommon_GetControlState 路径的槽位候选是 pushframe[1]，槽位tag4只能作为标签候选。另一处调用使用 pushframe[3]，具体类型仍未定。 〔Phase_W13-EXT1535.md〕
  [直接] EXT 1538 IRC_IsGroupControlledByCoopHuman 记录为双参数。RoadRiderPanelManager_Loop 路径的槽位候选为 pushframe[6] 加未知槽位tag4，另一处调用使用 pushframe[0] 与 pushframe[1]，具体类型均未定。 〔Phase_W13-EXT1538.md〕
  [直接] EXT 1580 IRC_InitSimulationStatusAndOrders 记录为双参数。槽位只能列候选，现有记录包含一个调用返回候选，另一个槽位仍缺。类型候选为未知。 〔Phase_W13-EXT1580.md〕
  [直接] EXT 1588 IRC_ToggleWindsock 记录为零参数。参数槽、类型候选和参数来源均为空，现有记录不支持额外入参。 〔Phase_W13-EXT1588.md〕
  [直接] EXT 1598 IRC_GetCyclistMotivationLOC，名录参数数为 1，调用点 argc=1，推算压栈 1 项，唯一显式实参槽来源为调用返回候选，压栈已对齐。 〔Phase_W13-EXT1598.md〕
  [直接] EXT 1673 GameManager_ResetSeasonProgram 记录为零参数。参数槽、类型候选和参数来源均为空，现有记录不支持额外入参。 〔Phase_W13-EXT1673.md〕
  [直接] EXT 1744 Server_SendRaceProgress，名录参数数为 2，调用点 argc=2，推算压栈 2 项，依次为 pushframe[4] 与取值候选，压栈已对齐。 〔Phase_W13-EXT1744.md〕

== W14 (条目59 去重59)
  [直接] 备用施工卡 13 张（W06 同域）+ fn 33 + point 13 = 59 条；确认型 0，与源卡同样只给前提与边界。
  [直接] 施工卡：合并前五条桥接行，覆盖四个 VM 函数、五个静态调用点，分别登记国家队赛事选择、查询根运算符设置、查询执行、日历周期信息获取、列表大小获取动作候选。 〔Phase_W14-card-119.md〕
  [直接] 施工卡：合并前五条桥接行，登记赛段准备、关联结果排序、子集全行选择、赛段热门选手设置、子集表选择五项动作候选。 〔Phase_W14-card-121.md〕
  [直接] 施工卡：合并前五条桥接行，登记新增行、删除全部行、关联结果排序、删除单行、指定键新增行五项动作候选，覆盖五个 VM 静态调用点。 〔Phase_W14-card-123.md〕
  [直接] 施工卡：合并前五条桥接行，登记数据库键检查、当前赛段编号获取、查询选表、整数相等条件筛选、排名最后更新时间获取五项动作候选，四点压栈对齐，一点前序未解。 〔Phase_W14-card-125.md〕
  [直接] 施工卡：合并前五条桥接行，登记删除全部行、发送数据库同步、国家队赛事判断、即时删除、国家队赛事选择五项动作候选，五点均记录推定压栈对齐。 〔Phase_W14-card-127.md〕
  [直接] 施工卡：合并前五条桥接行，登记当前年份获取、国家队赛事确认、从 CDS 获取变体所属国家、获取变体所属国家、从赛段数据列表获取变体五项动作候选，三点压栈对齐，两点前序未解。 〔Phase_W14-card-129.md〕
  [直接] 施工卡：合并前五条桥接行，登记车手类型潜力获取、最近观察日期获取、了解程度等级获取、事件获取、按 Rep 获取事件五项动作候选，四点压栈对齐，一点前序未解。 〔Phase_W14-card-133.md〕
  [直接] 施工卡：合并前五条桥接行，登记添加运算符条件、添加字符串条件、查询选择、格式化字符串求值、查询选表五项动作候选，三点压栈对齐，两点各缺一项。 〔Phase_W14-card-135.md〕
  [直接] 施工卡：合并前五条桥接行，登记关联结果整数取值、游戏模式获取、子集选表、子集选列、子集选择全部列五项动作候选，覆盖三个 VM 函数，五点均记录推定压栈对齐。 〔Phase_W14-card-137.md〕
  [直接] 施工卡：合并前五条桥接行，登记关联结果取行、关联对象构造、事件获取、当前月份获取、当前日获取五项动作候选，覆盖三个 VM 函数，五点均记录推定压栈对齐。 〔Phase_W14-card-141.md〕
  [直接] 施工卡：合并前五条桥接行，登记星级转换为能力值、清空数据库子集、发送数据库同步、指定键新增行、删除单行五项动作候选，覆盖三个 VM 函数，五点均记录推定压栈对齐。 〔Phase_W14-card-143.md〕
  [直接] 施工卡：合并前五条桥接行，登记体能排名重建、调试强制 AI 摔车、摔车风险获取、能力值转换为星级、车手类型评分获取五项动作候选，四点压栈对齐，一点前序未解。 〔Phase_W14-card-145.md〕
  [直接] 施工卡：合并前三条桥接行，登记职业车手触发器取值、满意度获取、装备比率评分获取三项动作候选，覆盖三个 VM 函数，三点均记录推定压栈对齐。 〔Phase_W14-card-149.md〕

== W15 (条目186 去重175)
  [直接] 备用施工卡 24 张（W07 同域）+ fn 65 + point 51 + drill 32 + close 8 + fnpts 6 = 186 条；确认型 18 条均为机械对齐句。
  [直接] 施工卡：前五条桥接行合并为一张备用卡，第一条与第三条重复，去重后共四个静态调用点，涉及三个存档列，动作候选为技能树已用值写入、赛事奖金配置读取、模组名称读取与写入。 〔Phase_W15-card-032.md〕
  [直接] 施工卡：五条桥接行合成一张备用卡，覆盖四个 VM 函数、五个静态调用点，动作候选包括设置领骑时长、判定领骑角色、判定两类调试颜色显示条件及判定突围状态。 〔Phase_W15-card-038.md〕
  [直接] 施工卡：五条桥接行合成一张备用卡，覆盖五个 VM 函数及五个调用点，动作候选为获取车手指令、获取集团数量、获取领骑时长、获取游戏模式及设置领骑时长。 〔Phase_W15-card-050.md〕
  [直接] 施工卡：五条桥接行合成一张备用卡，覆盖四个 VM 函数及五个静态调用点，动作候选为设置车手用力值、设置未来用力值、获取车手用力值、获取车手指令及设置未来指令选中状态。 〔Phase_W15-card-058.md〕
  [直接] 施工卡：五条桥接行合成一张备用卡，覆盖五个 VM 函数及五个静态调用点，动作候选为获取表行数、获取集团总时间差、获取 Join 行数、获取车手冲刺排名及获取冲刺类型。 〔Phase_W15-card-062.md〕
  [直接] 施工卡：五条桥接行合成一张备用卡，覆盖五个 VM 函数及五个静态调用点，动作候选为获取车手类型评分、获取当前年份、按车手索引获取所属集团、获取车手指令及获取集团数量。 〔Phase_W15-card-064.md〕
  [直接] 施工卡：五条桥接行合成一张备用卡，覆盖五个 VM 函数及五个静态调用点，动作候选为向队友下达指令、获取当前日期、获取表行数、获取 Join 行数及获取赛段类型。 〔Phase_W15-card-068.md〕
  [直接] 施工卡：五条桥接行合成一张备用卡，覆盖五个 VM 函数及五个静态调用点，动作候选为获取周编号、获取当前年份、推算下一周、获取成长斜率区间及判定数据库键有效性。 〔Phase_W15-card-072.md〕
  [直接] 施工卡：五条桥接行合成一张备用卡，覆盖五个 VM 函数及五个静态调用点，动作候选为执行查询、获取 Join 行、添加运算条件、指派球探至区域及获取球探区域认知等级。 〔Phase_W15-card-076.md〕
  [直接] 施工卡：五条桥接行合成一张备用卡，覆盖五个 VM 函数及五个静态调用点，动作候选为处理球探工作量、整数不等筛选、整数相等筛选、浮点值设置及整数值累加。 〔Phase_W15-card-078.md〕
  [直接] 施工卡：五条桥接行合成一张备用卡，集中于 MenuServer_OnManageTeamSelection 的五个静态调用点，动作候选为整数值设置、清理数据库子集、选择数据表、选择全部列及构造查询。 〔Phase_W15-card-080.md〕
  [直接] 施工卡：五条桥接行合成一张备用卡，覆盖四个 VM 函数及五个静态调用点，动作候选为接受赞助合同、获取赞助商预算、按年份获取车队赞助商、新建模拟赞助合同及获取车队年度预算。 〔Phase_W15-card-082.md〕
  [直接] 施工卡：五条桥接行合成一张备用卡，覆盖五个 VM 函数及五个静态调用点，动作候选为获取车手训练疲劳值、设置浮点值、选择子集列、添加整数条件及选择子集全部行。 〔Phase_W15-card-096.md〕
  [直接] 施工卡：五条桥接行合成一张备用卡，覆盖三个 VM 函数及五个静态调用点，动作候选为清除职业车手触发标志、获取 PComp、购买技能、读取关联整数值及增加 PComp。 〔Phase_W15-card-098.md〕
  [直接] 施工卡：五条桥接行合成一张备用卡，覆盖两个 VM 函数及五个静态调用点，动作候选为获取查询根运算符、执行查询、设置查询选择项、添加整数条件及获取技能使用信息。 〔Phase_W15-card-100.md〕
  [直接] 施工卡：五条桥接行合成一张备用卡，覆盖两个 VM 函数及五个静态调用点，动作候选为获取技能使用次数、选择数据表、选择全部列、构造查询及设置查询根运算符。 〔Phase_W15-card-102.md〕
  [直接] 施工卡：五条桥接行合成一张备用卡，覆盖五个 VM 函数及五个静态调用点，动作候选为获取赛段类型名称、获取目标达成排名、获取赛事目标积分、判定突围状态及新建车手投资事项。 〔Phase_W15-card-110.md〕
  [直接] 施工卡：五条桥接行合成一张备用卡，覆盖五个 VM 函数及五个静态调用点，动作候选为确认国家队赛事、获取冲突赛事、获取本地化人气信息、查找最佳赛历及获取车队赛季计划。 〔Phase_W15-card-116.md〕
  [直接] 施工卡：五条桥接行合成一张备用卡，覆盖五个 VM 函数及五个静态调用点，动作候选为邀请车队、修改邀请状态、获取查询根运算符、判定国家队赛事及添加整数条件。 〔Phase_W15-card-118.md〕
  [直接] 施工卡：五条桥接行合成一张备用卡，覆盖五个 VM 函数及五个静态调用点，动作候选为添加运算条件、确认国家队赛事、获取冲突赛事、保留条件执行查询及获取赛事参赛车队数量上限。 〔Phase_W15-card-120.md〕
  [直接] 施工卡：五条桥接行合成一张备用卡，覆盖五个 VM 函数及五个静态调用点，动作候选为选择子集全部列、批量设置关联行整数值、设置整数列表项、构造关联对象及选择子集单列。 〔Phase_W15-card-122.md〕
  [直接] 施工卡：五条桥接行合成一张备用卡，覆盖四个 VM 函数及五个静态调用点，动作候选为判定冲刺分类有效性、获取冲刺类型、获取车手排名值、整数小于筛选及整数相等筛选。 〔Phase_W15-card-130.md〕
  [直接] 施工卡：五条桥接行合成一张备用卡，覆盖三个 VM 函数及五个静态调用点，动作候选为保留条件执行查询、获取关联列表长度、读取整数列表项、获取关联行数及排序关联结果。 〔Phase_W15-card-136.md〕
  [直接] 施工卡：五条桥接行合成一张备用卡，集中于 Page_Transferts_GetArrivalCyclist 的五个静态调用点，动作候选为构造查询、获取查询根运算符、执行查询、判定赛季间歇期及获取当前日期。 〔Phase_W15-card-138.md〕

== W16 (条目259 去重259)
  [直接] 259 条 `fn-*` 全为界面入口候选（确认型 0）；覆盖 256 个函数、76 个 EXT；与 W08 同域。16:03 起池里剩余 404 条 fn 冻结不派。

== W17 (条目77 去重51)
  [直接] 新题池 W17 = DRILL 冲突点下钻（`drill-<EXT>-<ip>`，任务书写于 `docs/codex-farm-adjust-brief-2027-01-01.md` P2）：本路 45 篇，加上借做本池的 W01/W09/W11/W13/W15/W19，**全池 210 篇覆盖全部 18 个冲突/矛盾 EXT**（14 冲突 + 4 矛盾；分布：81×35、91×49、280×23、1207×28、1092×12、1137×18、1663×15、1247×7、1236×6、972×5、1272×3、236×2、242×2、1113×1、1270×1、1306×1、1323×1、1605×1）。
  [直接] 210 篇头条：209 篇「未闭合」+ 1 篇「确认」（`Phase_W01-drill-1306-0x41c3d8.md`：EXT 1306 该点 argc=0、推定压栈 0，对齐一致，仅限本点无参调用）。
  [直接] 下钻在现有 facts 粒度下闭合不了：210 篇共 220 条「产生指令」行，**220/220 含「未解」**——`vm_ext/V*/facts.md` 只给压栈摘要（pushframe / pushglobal / 调用返回候选 / 常量），没有前序指令本身。例：EXT 1092 点 0x107599（推测压栈 2 < argc 3，不足 1）：0x107589 指令未解（调用返回候选）、0x107590 为 pushframe[3]，缺 1 项的产生指令/ip/值来源全未解〔Phase_W17-drill-1092-0x107599.md〕；EXT 1137 点 0x33dea2（超出 1）：0x33de7e 为调用返回候选、0x33de98 取值候选、0x33de99 为 pushglobal[11600]，归属未解〔Phase_W01-drill-1137-0x33dea2.md〕。
  [强推断] 结论（对下一轮派单）：要让 14 条「压栈已对齐」冲突真正闭合，必须换事实源——给这些点加「调用前逐指令反汇编窗口」（像 M 批的 520 指令窗），或把 `pushframe/pushglobal` 的写者指令索引纳入 facts；继续用同一 facts 重派 DRILL 只会重复「未解」。
  [直接] EXT 81：35 个异常点已下钻（W01 6、W09 4、W11 4、W15 5、W17 11、W19 5）；头条 未闭合 35。样例：未闭合：本点推定压栈仅1项，不足1，前序未解，无法确认两槽值来源。 〔Phase_W01-drill-81-0x1222d9.md〕
  [直接] EXT 91：49 个异常点已下钻（W01 8、W09 8、W11 8、W13 1、W15 7、W17 9、W19 8）；头条 未闭合 49。样例：未闭合：本点推定压栈为0项，不足3，三项参数的前序产生指令均未解。 〔Phase_W01-drill-91-0x165054.md〕
  [直接] EXT 236：2 个异常点已下钻（W01 1、W11 1）；头条 未闭合 2。样例：未闭合：本点编码要求3项参数，推测压栈1项，不足2，前序未解，无法确认三项参数来源及对齐。 〔Phase_W01-drill-236-0x31656d.md〕
  [直接] EXT 242：2 个异常点已下钻（W09 1、W13 1）；头条 未闭合 2。样例：未闭合：本点推定压栈4，调用编码参数数为3，超出1，前序未解。汇总的“压栈已对齐”与本点记录冲突。 〔Phase_W09-drill-242-0xf9ffb.md〕
  [直接] EXT 280：23 个异常点已下钻（W01 2、W09 4、W11 4、W13 2、W15 2、W17 4、W19 5）；头条 未闭合 23。样例：未闭合：本点编码要求4项参数，推测压栈3项，不足1，前序未解，无法确认四项参数来源及对齐。 〔Phase_W01-drill-280-0x2a2dbf.md〕
  [直接] EXT 972：5 个异常点已下钻（W01 1、W15 1、W17 2、W19 1）；头条 未闭合 5。样例：未闭合：本点推定压栈3项，参数1项，超出2，前序未解，无法确定唯一实参的产生指令及值来源。 〔Phase_W01-drill-972-0xe2e5c.md〕
  [直接] EXT 1092：12 个异常点已下钻（W01 1、W11 1、W13 1、W15 3、W17 5、W19 1）；头条 未闭合 12。样例：未闭合：本点编码要求3项参数，推测压栈2项，不足1，前序未解，汇总对齐记载存在冲突。 〔Phase_W01-drill-1092-0x262715.md〕
  [直接] EXT 1113：1 个异常点已下钻（W19 1）；头条 未闭合 1。样例：未闭合：本点编码要求一个参数，推测压栈三项，超出两项，实际取参来源及前序未解。 〔Phase_W19-drill-1113-0x31f647.md〕
  [直接] EXT 1137：18 个异常点已下钻（W01 2、W11 3、W13 2、W15 4、W17 4、W19 3）；头条 未闭合 18。样例：未闭合：本点编码要求2项参数，推测压栈3项，超出1，前序未解，无法确定实际参数归属。 〔Phase_W01-drill-1137-0x33dea2.md〕
  [直接] EXT 1207：28 个异常点已下钻（W01 4、W09 3、W11 4、W13 5、W15 4、W17 4、W19 4）；头条 未闭合 28。样例：未闭合：本点编码要求3项参数，推测压栈4项，超出1，前序未解，实际参数归属无法确定。 〔Phase_W01-drill-1207-0x91924.md〕
  [直接] EXT 1236：6 个异常点已下钻（W01 1、W09 1、W11 1、W15 1、W17 1、W19 1）；头条 未闭合 6。样例：未闭合：本点编码要求0项参数，推测压栈1项，超出1，前序未解，额外栈项归属无法确定。 〔Phase_W01-drill-1236-0x426fa6.md〕
  [直接] EXT 1247：7 个异常点已下钻（W01 1、W09 1、W11 1、W13 1、W15 1、W17 1、W19 1）；头条 未闭合 7。样例：未闭合：本点编码要求1项参数，推测压栈3项，超出2，前序未解，实际参数来源无法确定。 〔Phase_W01-drill-1247-0x415735.md〕
  [直接] EXT 1270：1 个异常点已下钻（W17 1）；头条 未闭合 1。样例：未闭合：本点推定压栈0，参数数为1，不足1，前序未解，无法确认实参来源及类型。 〔Phase_W17-drill-1270-0x42f1ae.md〕
  [直接] EXT 1272：3 个异常点已下钻（W13 1、W15 1、W19 1）；头条 未闭合 3。样例：未闭合：本点推测压栈为3，超出2，前序未解，实际参数及两项超出候选的归属无法确定。 〔Phase_W13-drill-1272-0xc2ad8.md〕
  [直接] EXT 1306：1 个异常点已下钻（W01 1）；头条 确认 1。样例：确认：本点参数0项，推定压栈0项，对齐一致。确认范围仅限本点无参调用及压栈对齐。 〔Phase_W01-drill-1306-0x41c3d8.md〕
  [直接] EXT 1323：1 个异常点已下钻（W15 1）；头条 未闭合 1。样例：未闭合：本点推定压栈2与参数数2一致，第二个取值候选的产生指令未解，正式槽位类型无法确认。 〔Phase_W15-drill-1323-0x101d7d.md〕
  [直接] EXT 1605：1 个异常点已下钻（W11 1）；头条 未闭合 1。样例：未闭合：本点推定压栈4，声明参数1，超出3，前序未解，无法确定唯一实参的来源及类型。 〔Phase_W11-drill-1605-0x24964c.md〕
  [直接] EXT 1663：15 个异常点已下钻（W01 2、W09 2、W11 2、W13 2、W15 2、W17 3、W19 2）；头条 未闭合 15。样例：未闭合：本点编码要求0项参数，推测压栈1项，超出1，前序未解，额外栈项归属无法确定。 〔Phase_W01-drill-1663-0x1600da.md〕

== W18 (条目24 去重24)
  [直接] 新题池 W18 = CLOSE 施工前提（`close-<路>-card-<n>`）：本路 24 篇，全池 **64 篇覆盖 119 张施工卡中的 64 张**（W06 卡 46/47、W07 卡 18/35；其余 54 张仍在 W18 overflow，未做）。
  [直接] 64 篇头条全部「未闭合」；点级：**已闭合仅 1 点**——`Phase_W18-close-W06-card-131.md`：`ip=0x21a473 CALL EXT 1449 argc=3`，直接来源链 `0x21a458:pushframe[1]` → `0x21a461:pushframe[5]` → `0x21a46a:pushframe[3]` → `0x21a473`；前提：仅闭合直接压栈来源，改值前仍须另证取参顺序与类型。其余 **部分闭合 222 处**、未解为多数。
  [直接] 卡结论模式：「计数一致不能证明槽位来源及参数类型」——「压栈一致」只等于形态对齐；闭合到「取参顺序+类型」的链路仍缺指令级证据。
  [直接] 反例提醒（卡级）：不能用汇总「压栈已对齐」代替本点核对（W15-close-W06-card-075 引用 EXT 1113 的冲突条：27 一致/1 超 2，差异点 DashBoardPlanner_OnRefresh@0x31f562，不得移用于本点）。
  [直接] 未闭合：两点均有调用返回候选，压栈数量一致不能证明槽位来源及参数类型。 〔Phase_W18-close-W06-card-031.md〕
  [直接] 未闭合：三处均标记数量一致，但均存在调用返回候选，缺少确定返回值来源的前序产生指令，参数类型未解。 〔Phase_W18-close-W06-card-033.md〕
  [直接] 未闭合：五点压栈计数一致，三点含候选来源，两点仅明确帧槽读取指令，均缺少完整的值来源及参数类型证据。 〔Phase_W01-close-W07-card-034.md〕
  [直接] 未闭合：五处调用点均有记录，0x47203、0x63256 存在取值候选，帧槽赋值来源及零参数调用的隐式依赖尚未确定。 〔Phase_W18-close-W06-card-035.md〕
  [直接] 未闭合：三点计数一致，均为部分闭合。两点可定位帧槽读取指令，一点可定位整数常量并含四个取值候选，完整参数来源及类型未解。 〔Phase_W11-close-W07-card-036.md〕
  [直接] 未闭合：两处均标记数量一致，但 0x31dc4、0x42033 仍为取值候选，缺少确定来源的前序产生指令，槽位类型未解。 〔Phase_W18-close-W06-card-037.md〕
  [直接] 未闭合：0xae696 仍为取值候选，0x3942c 所读帧槽的赋值来源未定，0x37cbe、0x17a494 仅能确认零显式参数形式。 〔Phase_W18-close-W06-card-039.md〕
  [直接] 未闭合：五个调用点的压栈计数均一致，但每点均有取值候选，实际产生指令及参数类型未解，均为部分闭合。 〔Phase_W15-close-W07-card-040.md〕
  [直接] 未闭合：0x228b7、0x2197c 仍为取值候选，四处帧槽读取缺少赋值来源，0x23e68 的整数常量不能证明其他槽位的类型。 〔Phase_W18-close-W06-card-041.md〕
  [直接] 未闭合：两点压栈计数一致，直接压栈指令均有记录，但帧槽赋值来源及参数类型未解，无法确认完整施工前提。 〔Phase_W01-close-W07-card-042.md〕
  [直接] 未闭合：0x484c6、0x4edd1、0x1f6b8 均为取值候选，帧槽及全局量的压栈记录缺少上游赋值和参数类型证据。 〔Phase_W18-close-W06-card-043.md〕
  [直接] 未闭合：两点压栈计数均一致，EXT 1513 的取值来源未解，EXT 85 的三个压栈位置已知，但帧槽类型及常量具体值未解。 〔Phase_W09-close-W07-card-044.md〕
  [直接] 未闭合：0x2d6cd、0x2ccaa、0x2cc81、0x228ec 均为取值候选，缺少前序产生指令，两处帧槽读取的赋值来源及参数类型未解。 〔Phase_W18-close-W06-card-045.md〕
  [直接] 未闭合：0x47c98a、0x47c9b4 均为取值候选，缺少前序产生指令，四处帧槽读取的赋值来源及参数类型尚未确定。 〔Phase_W18-close-W06-card-047.md〕
  [直接] 未闭合：五个调用点均为部分闭合。四个单参点已定位帧槽读取指令，双参点仍有取值候选，各点的上游赋值来源及参数类型未解。 〔Phase_W15-close-W07-card-048.md〕
  [直接] 未闭合：0x2ccaa、0x1e3ab 均为取值候选，缺少前序产生指令，四处帧槽读取的赋值来源及参数类型尚未确定。 〔Phase_W18-close-W06-card-049.md〕
  [直接] 未闭合：0x47c98a、0x4edd1 均为取值候选，缺少前序产生指令，三处帧槽读取及一处全局量读取的赋值来源和参数类型尚未确定。 〔Phase_W18-close-W06-card-051.md〕
  [直接] 未闭合：三点计数一致，均为部分闭合。全部直接取值指令可定位，帧槽及全局槽的前序定义、实际值类型未解。 〔Phase_W11-close-W07-card-052.md〕
  [直接] 未闭合：0x40815、0x1df8b 为取值候选，0x1d33b 为调用返回候选，均缺少确定来源的前序产生指令，两处帧槽读取的赋值来源及参数类型未解。 〔Phase_W18-close-W06-card-053.md〕
  [直接] 未闭合：五点压栈计数均一致，四点部分闭合、一点未解。取值候选、减表达式操作数、帧槽类型及零参数调用的上下文依赖仍缺少完整证明。 〔Phase_W09-close-W07-card-054.md〕
  [直接] 未闭合：0x47c98a 仍为取值候选，缺少前序产生指令，0x47c98b 仅确认帧槽读取，两项压栈数量一致不能证明参数来源及类型。 〔Phase_W18-close-W06-card-055.md〕
  [直接] 未闭合：五点推定压栈数量均一致，四点部分闭合，一点未解。帧槽值的前序来源及类型缺失，取值候选尚未确证。 〔Phase_W19-close-W07-card-056.md〕
  [直接] 未闭合：0x209311 仍为调用返回候选，两处帧槽读取缺少赋值来源，字符串索引及零显式参数记录均不足以确定完整调用语义。 〔Phase_W18-close-W06-card-057.md〕
  [直接] 未闭合：0xf501a 仅确认零显式参数编码，0x47c9be 缺少候选值的前序产生指令，0x6244d 已定位两条帧槽压栈指令但参数类型未定。 〔Phase_W18-close-W06-card-059.md〕
  [直接] 未闭合：五点计数一致，三点部分闭合，两点唯一来源为取值候选而未解，均缺完整槽位类型证据。 〔Phase_W11-close-W07-card-060.md〕
  [直接] 未闭合：0x21a588 已定位帧槽压栈指令，但赋值来源及参数类型未解，0x108ccd、0x27ffac 仅能确认零显式参数形式。 〔Phase_W18-close-W06-card-061.md〕
  [直接] 未闭合：0x17b6dd 仍为取值候选，两处帧槽读取缺少赋值来源，两个零显式参数调用的上下文依赖未定，EXT 1236 存在汇总与逐点复核冲突。 〔Phase_W18-close-W06-card-063.md〕
  [直接] 未闭合：0x5bf45 为取值候选，0x1e8c5c 为调用返回候选，均缺少确定来源的前序产生指令，0x5bf63 的加表达式操作数来源亦未解。 〔Phase_W18-close-W06-card-065.md〕
  [直接] 未闭合：五点压栈计数一致，三点含取值候选，其余两点仅明确全局槽或帧槽读取指令，均缺少完整的值来源及参数类型证据。 〔Phase_W01-close-W07-card-066.md〕
  [直接] 未闭合：三点推测压栈数量均与编码一致，但取值候选、加表达式操作数及槽位类型尚未闭合，三点均判部分闭合。 〔Phase_W15-close-W06-card-067.md〕
  [直接] 未闭合：本卡5点计数一致，4个有参点存在候选来源或类型缺口，1个零参数点仅能确认显式入参数量，均不足以确认完整Mod施工前提。 〔Phase_W01-close-W06-card-069.md〕
  [直接] 未闭合：四个调用点均为部分闭合。两个零参点的调用上下文未解，EXT 205 的全局槽值来源及类型未解，EXT 286 的两个来源均为取值候选。 〔Phase_W15-close-W07-card-070.md〕
  [直接] 未闭合：五点推测压栈数量均一致，三点部分闭合，两点未解。现有证据不足以确认全部实参来源及槽位类型。 〔Phase_W13-close-W06-card-071.md〕
  [直接] 未闭合：0x31205e 为取值候选，0x450fbe 为调用返回候选，均缺少确定来源的前序产生指令，四处帧槽读取及两处全局量读取的赋值来源和参数类型尚未确定。 〔Phase_W18-close-W06-card-073.md〕
  [直接] 未闭合：五点计数一致，三点部分闭合，两点唯一来源为调用返回候选而未解，均缺完整槽位类型证据。 〔Phase_W11-close-W07-card-074.md〕
  [直接] 未闭合：五点推测压栈数量均与编码一致，四点部分闭合，一点未解。直接取值记录能够定位部分槽位来源，参数类型及完整传递关系仍缺证据。 〔Phase_W15-close-W06-card-075.md〕
  [直接] 未闭合：本卡4点计数一致，3点存在候选来源，另1点可定位两条帧槽读取指令，但槽内赋值及类型未解，均判部分闭合。 〔Phase_W01-close-W06-card-077.md〕
  [直接] 未闭合：五点推测压栈数量均一致，三点部分闭合，两点未解。全部调用点均存在未确定来源，无法确认完整实参类型及消费关系。 〔Phase_W13-close-W06-card-079.md〕
  [直接] 未闭合：三处调用均已定位直接压栈指令，但帧槽及全局量的上游赋值来源、参数类型和消费顺序尚未确定。 〔Phase_W18-close-W06-card-081.md〕
  [直接] 未闭合：三点推测压栈数量均与编码一致，三点均判部分闭合。取值候选、槽位类型及整数常量具体值尚未全部确定。 〔Phase_W15-close-W06-card-083.md〕
  [直接] 未闭合：五点压栈计数一致，三点仅明确帧槽读取指令，两点仅有候选来源，均缺少完整的值来源及参数类型证据。 〔Phase_W01-close-W07-card-084.md〕
  [直接] 未闭合：本卡5点计数一致，3点部分闭合，2点仅有取值候选、来源未解。计数一致不能证明参数类型及完整来源。 〔Phase_W01-close-W06-card-085.md〕
  [直接] 未闭合：五个调用点均为部分闭合。EXT 214 存在取值候选，EXT 254 存在调用返回候选，三个零参点的调用上下文未解，计数一致不能证明施工条件齐全。 〔Phase_W15-close-W07-card-086.md〕
  [直接] 未闭合：0x413ff1、0xf1293、0xf1314 均为取值候选，缺少前序产生指令，两处零显式参数调用的上下文依赖未定，EXT 1247、EXT 242 存在汇总与逐点复核冲突。 〔Phase_W18-close-W06-card-087.md〕
  [直接] 未闭合：五点计数一致，均为部分闭合。四点可定位全部直接取值指令，一点含调用返回候选，各点完整值来源及槽位类型未解。 〔Phase_W11-close-W07-card-088.md〕
  [直接] 未闭合：五点推测压栈数量均一致，四点可定位至少一条明确的压栈指令，一点仅有调用返回候选，均缺完整参数类型及来源链证据。 〔Phase_W19-close-W06-card-089.md〕
  [直接] 未闭合：五点压栈计数均一致，均为部分闭合。四点存在候选来源，另一点仅确认帧槽读取位置，各点均缺少完整的参数来源及类型证明。 〔Phase_W09-close-W07-card-090.md〕
  [直接] 未闭合：四个调用点推测压栈数量均一致，其中1点取值来源未解，3点可定位压栈指令但槽位类型及前序赋值未解，数量一致不足以确认参数来源完全闭合。 〔Phase_W11-close-W06-card-091.md〕
  [直接] 未闭合：五点推定压栈数量均一致，帧槽值的前序来源、取值候选或参数类型仍有未解项，五点均判部分闭合。 〔Phase_W19-close-W07-card-092.md〕
  [直接] 未闭合：三个调用点均部分闭合。压栈数量与调用编码一致，零参数点的调用上下文及其余两点的槽值来源、类型仍未解。 〔Phase_W09-close-W06-card-093.md〕
  [直接] 未闭合：三点推测压栈数量均一致，三点均部分闭合，完整实参来源、类型及消费关系尚未确定。 〔Phase_W13-close-W06-card-095.md〕
  [直接] 未闭合：0x1d702 为调用返回候选，0xb63f9 为取值候选，均缺少确定来源的前序产生指令，三处帧槽读取及三处全局量读取的赋值来源和参数类型尚未确定。 〔Phase_W18-close-W06-card-097.md〕
  [直接] 未闭合：五点推测压栈数量均一致，四点有明确压栈指令记录，一点仅有调用返回候选，均缺完整槽位类型及来源链证据。 〔Phase_W19-close-W06-card-099.md〕
  [直接] 未闭合：四点推测压栈数量均一致，三个单参数点的槽位类型及前序赋值未解，零参数点的调用上下文及栈变化未解，均不足以确认完整施工前提。 〔Phase_W11-close-W06-card-101.md〕
  [直接] 未闭合：本卡5点计数一致，3个有参点的赋值来源或类型未解，2个零参数点仅能确认显式入参数量，均判部分闭合。 〔Phase_W01-close-W06-card-103.md〕
  [直接] 未闭合：三处推算压栈数量均标为一致，但均存在调用返回候选，缺少确定的返回值产生指令，无法据此确认参数来源及类型。 〔Phase_W18-close-W06-card-105.md〕
  [直接] 未闭合：三个调用点均为部分闭合，压栈计数一致，参数来源、类型或调用上下文仍有缺口。 〔Phase_W15-close-W06-card-109.md〕
  [直接] 未闭合：五点压栈推计均与参数数量一致，三点可定位全部直接取值指令，两点仍含候选来源，五点均缺完整槽位类型证据。 〔Phase_W11-close-W06-card-111.md〕
  [直接] 未闭合：五点压栈计数一致，三点有明确的直接压栈指令，两点含候选来源，尚不能确认全部槽位的值来源及类型。 〔Phase_W01-close-W06-card-113.md〕
  [直接] 未闭合：五点计数一致，三点部分闭合，两点全部来源为候选而未解，均缺完整槽位类型证据。 〔Phase_W11-close-W06-card-115.md〕
  [直接] 未闭合：四点压栈计数均一致，其中两点未解、两点部分闭合，均缺少完整的参数类型及来源证明。 〔Phase_W09-close-W06-card-117.md〕
  [直接] 未闭合：0x21a473 的三个直接压栈来源明确，其余三个调用点均有候选来源，四处计数一致均不能证明参数类型。 〔Phase_W18-close-W06-card-131.md〕
  [直接] 未闭合：五点均记载推定压栈数量一致，槽位类型、候选来源或调用效果仍有未解项，五点均判部分闭合。 〔Phase_W19-close-W06-card-139.md〕
  [直接] 未闭合：四点计数均一致，EXT 797 的取值来源未解，EXT 1264 的槽位类型未解，EXT 932 与 EXT 1797 仅确认零显式参数，施工条件尚未闭合。 〔Phase_W09-close-W06-card-147.md〕

== W19 (条目75 去重61)
  [直接] 新题池 W19 = GAPS 原生缺口：4 题各 1 篇（gap-AI / gap-Q5 / gap-config / gap-star），头条全「未闭合」，但每篇给「已证 / 候选 / 否证」三段——是目前「主摘要 §9 老堵点」能拿到的最硬表态。本路其余 71 条是借做（drill 33 / close 5 / fnpts 5 / point 28）。
  [直接] gap-Q5（拒绝冷却写入者）：已证 `DYN_cyclist.iContract_refusal_cooldown` 列与递减函数 `DecreaseRefusalCooldown@0x2d1550`、调用点 `InterSeason@0x2d7c60→0x2d7d2b`；**写入者候选的穷尽清单为空**；否证：不能把「未找到」升级为「没有」。〔Phase_W19-gap-Q5.md〕
  [直接] gap-config（难度 config 键）：已证 `GAM_config.gene_i_transfert` 存档列 15144（0x3B28）存在且有值，`0x1b2278` 执行包含 0x3B28 的向量加载；候选 15144 → `0x1b22a6`/`0x1b230d`/`0x1b2322`、局部槽 `[rbp+0x7f]`；否证：不能把 15140 的已证整数读取路径归给 15144（地址与局部槽各不相同）。〔Phase_W19-gap-config.md〕
  [直接] gap-star（星级阈值）：已证 `0x4d9300` 比较节点键 `[rax+0x20]` 与第二参、`0x4d9356` 比较序列中间元素与第一参、`0x4d9386` 用无符号大于 11 判越界（索引等于 11 不触发）、正常返回 1–12；候选 `0x4d9430` 将档次减一作序列索引（0–11）；否证：返回 12 不能唯一证明命中第十二档（`0x4d93f8` 异常路径也返回 12）。〔Phase_W19-gap-star.md〕
  [直接] gap-AI（AI 战术规约）：已证 ① `CanContinueAttack` 两次浮点检查 + 状态 11/12 检查 + 两条 Marlou 否决路径（`+0x6a4` 对 11、`+0x72c` 对 20、`+0x734` 浮点比较）；② `SynchronizeWithClients` 入口指针通过后做天气/风力序列化并设缓冲区，`+0xf9` 为零时跳过 VMCall；③ `CanTrainReturnForStageVictory` 读 `+0x488` 指针，检查关联 `+0x2f4==1`、车手 `+0xac4` 的 0x10 位、`+0x608` 有符号值 ≥2；否证 ① 攻击人数上限不是所有状态必经（11/12 绕过）② 完成序列化 ≠ 已调 VM ③ 核心返回非零不足以保证执行 eTrainReturn（0x5ba73a 后仍有独立 AL 检查）。〔Phase_W19-gap-AI.md〕

== W20 (条目9 去重9)
  [直接] 新题池 W20 = REFUTE 反例边界（`refute-<hash>`）：9 篇（首池 20 条，已做 9、余 10），每篇 2–5 个反例对象、合计 **24 个对象**；头条全「未闭合」；每条 `反例对象 | 反例依据（地址/列号） | 适用范围`，专抓「同名/同值/相邻/调用共存 → 推定读写或业务行为」的误判。
  [强推断] 24 个对象集中在四类误判：① **iRole 读列**（EXT 1287/884/1228/1230/1276 读 0x90C、把 `pushglobal[1249]` 当列号、报价列 0xA08 当合同列 0x90C、`gene_i_hierarchy` 0x910 与 iRole 同表相邻）；② **兴趣列写者**（EXT 801 读取 ≠ 生成；EXT 1165/239 调用共存 ≠ 写兴趣列；表级读写 ≠ 字段写入）；③ **合同/存档**（EXT 1263 日期查询 ≠ 生成预合同记录/写兴趣列/事件类型；EXT 1141 调满意度处理/写兴趣/激活有效位）；④ **跨链混接**（士气查询 ↔ 角色系数读取链 ↔ N23 排名消费）。
  [强推断] 反例边界（示例，逐篇摘）：同名、相邻、同值、重复引用同一调用点均不构成读写/调用/字段身份的证据；「存档未出现某列」只限本批样本覆盖，不能断言该列不存在或从未被读取；「读取成功/存档有值」不能倒推生成者或写入时机。〔Phase_W20-refute-901d987df5f308.md、-99e42cf0556e65.md、-866d523a1f0bb5.md〕
  [强推断] 未闭合：EXT 1263 事件日期查询静态可达，预合同记录生成、兴趣列写回、车手签约或解约及落盘行为均未闭合，前序未解。 反例对象 3 个：EXT 1263 生成预合同记录；EXT 1263 写回兴趣列或提交存档；EXT 1263 查询的事件属于车手签约或解约 〔Phase_W20-refute-3c391b7241fa26.md〕
  [强推断] 未闭合：EXT 1165 参与谈判状态表读写，Contract_GetOfferStatus 同时存在 EXT 1165 调用例及 EXT 239 调用点，两者与兴趣列写入的关联未闭合。 反例对象 2 个：将 EXT 1165 或 EXT 239 认作兴趣列写入者；将 EXT 1165 的谈判状态表读写等同于兴趣列写入 〔Phase_W20-refute-471ae44b8d31bb.md〕
  [强推断] 未闭合：EXT 1228 与 EXT 1230 名称均包含 Hierarchy，合同表存在独立的角色列和层级列，两接口实际读取哪一列未闭合。 反例对象 2 个：EXT 1228、EXT 1230 读取合同角色列 iRole；EXT 1228、EXT 1230 读取合同层级列 gene_i_hierarchy 〔Phase_W20-refute-5817eb31a24a4f.md〕
  [强推断] 未闭合：EXT 1287 士气查询可达，目标列读取、跨链消费及参数来源未闭合，前序未解。 反例对象 5 个：士气查询直接读取 iRole；平均士气分组与角色系数读取链相连；N23 排名处理消费 iRole；候选 22 的主将字段或合同角色字段读取；候选 240、372 的队友表或合同表目标列读取 〔Phase_W20-refute-866d523a1f0bb5.md〕
  [强推断] 未闭合：报价角色列与合同角色列的表名、列号不同，本批存档记录仅见合同角色列有值，报价角色列与合同角色读取、分组的关联未闭合。 反例对象 3 个：报价角色列与合同角色列等同（队友、指令场景合并）；报价角色列作为合同角色读取来源（士气、排名、主将场景合并）；报价角色列参与合同角色分组 〔Phase_W20-refute-901d987df5f308.md〕
  [强推断] 未闭合：EXT 801 读取已有合同愿望供评价使用，目标列存在且有值，但其数值生成者、写入时机及与该接口的关联未闭合。 反例对象 2 个：将 EXT 801 认作 value_i_interest 的生成者；将 EXT 801 评价读取时机认作 value_i_interest 写入时机 〔Phase_W20-refute-99e42cf0556e65.md〕
  [强推断] 未闭合：EXT 884 的排名名称及主将诉求调用例不足以证明其调用 N23 或读取 iRole，实际读取列未闭合。 反例对象 2 个：EXT 884 调用 N23 角色评价；EXT 884 读取合同角色列（排名、主将场景合并） 〔Phase_W20-refute-aa7dd8edb08fc3.md〕
  [强推断] 未闭合：EXT 1276 技能查询可达，合同页面与主将请求入口共用该接口不足以证明读取合同 iRole，pushglobal[1249] 与列号 2316 的数据关联未闭合。 反例对象 2 个：EXT 1276 读取合同 iRole（合同页面、主将请求入口合并）；将 pushglobal[1249] 认作合同 iRole 列号 〔Phase_W20-refute-bea6819a47e71c.md〕
  [强推断] 未闭合：EXT 1141 零参数调用可达，其与满意度处理、报价兴趣列写入、合同有效位写入及存档提交的关联未闭合。 反例对象 3 个：EXT 1141 调用满意度处理函数；EXT 1141 写入报价兴趣列；EXT 1141 激活合同并写入有效位 〔Phase_W20-refute-d9c65e82cdc911.md〕

## 五、跨车道汇总与坑（17:26 停机终态）

1. **EXT 参数槽覆盖**：295/295 EXT 有参数槽档案（W04 88 + W05 89 + W12 81 + W13 37）。汇总表「压栈已对齐」被 14 个只读 EXT 逐点推翻（1092、1113、1137、1207、1236、1247、1272、1663、236、242、280、81、91、972）；4 个自相矛盾（1270、1306、1323、1605）。**一律不得用「压栈已对齐」当调用前提**。
2. **DRILL 无法在现 facts 上闭合（新，结构性）**：210 篇 drill 的 220 条「产生指令」行 220/220 标未解（facts 只有 push 摘要）。要继续做，必须给冲突点补「调用前逐指令反汇编窗口 / 全局槽写者索引」；否则 DRILL 已到顶。
3. **CLOSE 到不了「可施工」**：64 张卡 64 篇全未闭合，点级 已闭合 1（`0x21a473 EXT 1449`，仅 pushframe 读取层）/ 部分闭合 222；原因固定：计数一致 ≠ 类型，取值候选/调用返回候选无来源指令。
4. **GAPS 4 题（已证/否证是关键增量）**：Q5 写入者候选清单为空；config 15144(0x3B28) → `0x1b2278` 向量加载 + 读点候选 0x1b22a6/0x1b230d/0x1b2322；star 0x4d9300/0x4d9356/0x4d9386（>11 越界，等于 11 不触发）、正常返回 1–12、0x4d9430 减一作索引、0x4d93f8 异常也返 12；AI 三函数偏移与三条否证（见 W19 节）。
5. **REFUTE 24 条反例对象**：四类误判（iRole 读列、兴趣列写者、合同/存档、跨链混接），信息见 W20 节。
6. **列/落盘结论不变**：iRole 0x90C/2316 无确证直接读者（W17–W20 没改变），兴趣 0xDD04 写者未定位，冷却列只有递减 0x2d1550，iPatienceTries 0xA0C 读+1 写回 + EXT 802 上限，落盘时点无边证据，0xB05 存档映射未定。
7. **产量结构**：fn 1,189 篇 0 确认（界面 fn+fnpts 池冻结）；point 2,131 篇、确认型 28.4% 全为机械对齐句；新池 4 类头条 287 篇中 0 篇机制级确认。下一轮若还要「闭合」，方向是**升级事实源**（指令窗口/槽写者索引），不是再多派同类题。

## 六、对主摘要的回填（已写入 `docs/NATIVE_RESEARCH_DIGEST.md` §18；本次新增 §18.5）

- §18.1–18.4 为 11:53 快照（EXT 参数槽、列证据、签约落盘边界、W 路噪声提示）——不变。
- §18.5：16:45 复编要点（W17–W20 首批：DRILL 结构性结论、CLOSE 1 点闭合、GAPS 4 题已证/否证、REFUTE 24 对象）。

## 七、出处

- W 路原文：`cli-pair\pcm32\w\<Wxx>\Phase_*.md`（W01–W20）
- 中间数据与脚本（本机、已 ignore）：`build/digest_20270101/`（`inventory.py`、`parse_w.py`、`stats.py`、`build_digest2.py`、`recheck_1645.py`、`cardstat.py`）
- 调整任务书：`docs/codex-farm-adjust-brief-2027-01-01.md`（12:23，W17–W20 定义见其 P2）
- 基线：`docs/RESEARCH_DIGEST_ALL.md`、`docs/lanes/`

