# PCM26 原生机制 · 农场增量精编（W 路，2027-01-01）

> 基线：`docs/RESEARCH_DIGEST_ALL.md`（快照来源清单 SHA-256 `62ed8a4edc1ab0e4868d760ae8f3313c0c1a87b587dfc7c631d6c4ff5f3abbe9`，6,993 文件 / 6,982 独立内容 / 6,615 独立报告 / 407 组，M/N/V/B 四域）。
> 本次盘点：2027-01-01 11:53–12:05（农场 `pcm_w.py --run` 仍在跑，运行 8/8、已做 3,675→4,000+；数字是盘点时快照，文件数随后仍会增长）。
> 范围与红线：纯静态只读重读；不动存档、不运行游戏、不改 `translations/zh-CN.json` / `resources.json`；未改任何 lane 目录的 queue/progress。

## 一、一句话结论

- 基线之后的农场增量几乎全部来自 **W 路**（`pcm32/w/W01..W16`，2027-01-01 01:53 起产）：**3,899 篇**，独立内容 3,899、结论去重 3,714；M/N 两路 0 新增，V 只多了 298 份机器生成的 `facts.md` 事实表，`build/` 里只有 1 篇真新增的研究笔记（nego v1.4 实机 E2E，非农场产出）。
- W 路是「按点卡 / 按 EXT 卡 / 按施工卡」的静态复核流水线：**候选/未证型占 85.5%（3,333/3,899）**，确认型 566 条。真正的净增量是三块：**295/295 个 EXT 的参数槽逐点档案**（W04 88 + W05 89 + W12 81 + W13 37）、**119 张施工卡**（W06 47 + W07 35 + W14 13 + W15 24）、**列/写者边界的否定结论**（iRole、兴趣、拒绝冷却、落盘时点）。
- 最重要的「坑」：EXT-295 汇总表的「压栈已对齐」在逐点复核中被 **14 个只读 EXT 推翻**（W04 冲突条），另有 4 个 EXT 记载自相矛盾（W12 未解决）；用汇总表当调用前提前必须先看对应 EXT 的 ⚠ 行。

## 二、口径

- 基线：`docs/RESEARCH_DIGEST_ALL.md` 的来源清单 `docs/lanes/SOURCES.tsv`（6,993 行，SHA-256 见上）。增量盘点 = 该清单之外、两个语料根（A=`pcm32/native`，V=`pcm32/vm_ext`，B=`build/`）加 W 路（`pcm32/w/W01..W16`）的 Markdown 实文件差集；W 路是基线里没有的新域。
- W 路每篇是一份独立报告，第一行固定 `# Phase Wxx-…`，正文分级标记为行首 `[直接]` / `[强推断]` / `[未解决]`，另有一行 `[直接] 结论：…` 作为篇级结论。本精编的「条目」= 文件数，「去重」= 篇级结论去掉引用路径后的去重数（3,714），与 ALL 的去重不是同一把尺子（ALL 是文件内容去重），沿用上一轮 `RESEARCH_DIGEST_NEWBATCH_20261231.md` 的 `== 车道 (条目N 去重N)` 写法。
- 等级统计照抄 ALL 的规则：按显式等级标记次数统计，不擅自换级，频数不是互斥命题数。W 路全 49,035 条分级行（含证据/静态复核/未解决三段的全部标记），无 `[假设]` 行。
- 本精编只做「抽取 + 归并 + 冲突并列」，不是逐句人工核签，也不是实机验证；每条结论后的 `〔文件名〕` 是回查锚点，原文在 `cli-pair/pcm32/w/<车道>/`。

## 三、增量盘点（相对基线快照）

| 域 | 基线文件 | 盘点文件 | 新增 | 计入报告 | 说明 |
|---|---:|---:|---:|---:|---|
| M（pcm32/native 主路） | 5,641 报告 + 90 桥接 | 相同 | 0 | 0 | 无新文件（M 路已停，A.PAUSE） |
| N | 含在 A 的 5,731 内 | 相同 | 0 | 0 | 无新文件 |
| V（vm_ext） | 298 | 596 | +298 | 0 | 新增全是机器生成的 `facts.md` 事实表（295+3 份 `facts-2/3`），不是研究文章 |
| B（build/） | 964 | 1,472 | +508 | 1 | 507 份是既存但不在基线条目里的构建/依赖产物（`dist_fast*` 许可证、`pcm-recon/node_modules`、`releases/`、`PCM26-Pirten-1230/` 摘要等，mtime 多为 12 月）；真新增只有 `build/research_notes/2027-01-01_nego_v14_实机E2E.md`（非农场） |
| W（pcm32/w 新域） | 0 | 3,899 | +3,899 | 3,899 | 16 路 W01–W16，全部 01-01 01:53 之后产出 |
| 合计 | 6,993 | 11,698 | +4,705 | +3,900 | 新增 md 里只有 3,900 份算报告（W 3,899 + B 1） |

W 路文件构成（按文件名前缀，共 3,899）：`point-*` 1,737、`fn-*` 892、`case-*` 616、`EXT<n>` 265、`card-*` 119、编号种子 82（W04/W05 的 EXT 参数种子 30 + W06/W07 的施工卡种子 30 + W01–W03 主题种子 22）、`column-*` 81、`doc-*` 68、`candidate-*` 39。单点型（point/case/candidate）**2,392 条（61.3%）**，EXT 级 325、施工卡 119、界面函数 892。

W 路分级统计（按源文显式等级标记次数）：

| 组 | 文件 | 独立内容 | 报告 | [直接] | [强推断] | [假设] | [未解决] | 结论去重 | 确认型 | 候选/未证型 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| W01 | 305 | 305 | 305 | 1628 | 1175 | 0 | 670 | 252 | 8 | 297 |
| W02 | 599 | 599 | 599 | 2893 | 1554 | 0 | 1270 | 599 | 58 | 541 |
| W03 | 306 | 306 | 306 | 1568 | 710 | 0 | 643 | 263 | 3 | 303 |
| W04 | 237 | 237 | 237 | 1391 | 832 | 0 | 610 | 235 | 89 | 148 |
| W05 | 406 | 406 | 406 | 1993 | 1161 | 0 | 908 | 398 | 132 | 274 |
| W06 | 161 | 161 | 161 | 1957 | 1061 | 0 | 494 | 161 | 79 | 82 |
| W07 | 138 | 138 | 138 | 1404 | 974 | 0 | 431 | 138 | 57 | 81 |
| W08 | 314 | 314 | 314 | 3201 | 1242 | 0 | 1084 | 310 | 0 | 314 |
| W09 | 137 | 137 | 137 | 575 | 444 | 0 | 274 | 102 | 0 | 137 |
| W10 | 256 | 256 | 256 | 1001 | 646 | 0 | 512 | 256 | 1 | 255 |
| W11 | 147 | 147 | 147 | 814 | 346 | 0 | 294 | 110 | 0 | 147 |
| W12 | 386 | 386 | 386 | 1964 | 1303 | 0 | 1093 | 386 | 93 | 293 |
| W13 | 131 | 131 | 131 | 709 | 450 | 0 | 262 | 128 | 46 | 85 |
| W14 | 33 | 33 | 33 | 257 | 166 | 0 | 125 | 33 | 0 | 33 |
| W15 | 84 | 84 | 84 | 1011 | 524 | 0 | 275 | 84 | 0 | 84 |
| W16 | 259 | 259 | 259 | 3288 | 952 | 0 | 896 | 259 | 0 | 259 |
| 合计 | 3899 | 3899 | 3899 | 25654 | 13540 | 0 | 9841 | 3714 | 566 | 3333 |

「确认型」= 篇级结论原文不含 候选/未证/尚未/尚无/仅能/无法/未建立/未定位/未出现… 等限定词；「候选/未证型」= 含这些限定词。它只是文本分类，不等于真值。

W 路车道总览：

| 车道 | 主题 | 条目 | 文件构成 |
|---|---|---:|---|
| W01 | iRole 消费者清单 | 305 | point 118、case 69、column 43、fn 38、candidate 21、doc 10、other 6 |
| W02 | 签约及解约后落盘路径 | 599 | point 344、case 188、column 20、doc 19、candidate 18、other 10 |
| W03 | 兴趣和拒绝冷却写入端 | 306 | point 145、case 63、doc 39、fn 35、column 18、other 6 |
| W04 | 只读组参数语义 | 237 | point 149、EXT 73、other 15 |
| W05 | 写型及比赛内组参数语义 | 406 | point 297、EXT 74、fn 20、other 15 |
| W06 | 施工卡 A | 161 | point 61、card 47、fn 38、other 15 |
| W07 | 施工卡 B | 138 | point 50、fn 38、card 35、other 15 |
| W08 | 界面函数→EXT→参数索引 | 314 | fn 314 |
| W09 | iRole 消费者清单（备用） | 137 | point 69、case 68 |
| W10 | 签约及解约后落盘路径（备用） | 256 | case 179、point 77 |
| W11 | 兴趣和拒绝冷却写入端（备用） | 147 | point 61、case 49、fn 37 |
| W12 | 只读组参数语义（备用） | 386 | point 269、EXT 81、fn 36 |
| W13 | 写型及比赛内组参数语义（备用） | 131 | point 60、EXT 37、fn 34 |
| W14 | 施工卡 A（备用） | 33 | card 13、point 13、fn 7 |
| W15 | 施工卡 B（备用） | 84 | fn 36、card 24、point 24 |
| W16 | 界面函数→EXT→参数索引（备用） | 259 | fn 259 |

## 四、分车道精编

每节：首几行是摘要（我据全车道归纳），随后是该车道的条目结论。EXT 级与施工卡级条目逐条保留（原文清洗 + 注记），单点/case 类条目只汇总数量与样例，不逐条转写。

== W01 (条目305 去重252)
  [直接] 目标列 `DYN_contract_cyclist.iRole` = 列号 `0x90C`（十进制 2316），存档列存在且有值；`T_DYN_contract_cyclist` 共 2123 行，列类型 INTEGER，记录值 0–6，列号表与存档记录一致。〔Phase_W01-01-morale.md〕
  [强推断] 读者候选只有两处，均来自 M29-0093 摘要：`CMoralTrigger::fRoleCoef@0x23d360`（`0x23d3ef` 载 `[2821,2316,0,0]` → `0x23d41b` AddJoin → `0x23d498` GetIntData 写 EBX，按 0..6 七项跳转表分派、默认返回 1.0）与 `GetAverageMoraleInBus@0x372030`（以 `0x9FF`+`0x90C`+`0x901` 按角色 0..6 调 7 次 ForRole）。〔Phase_W01-01-morale.md、Phase_W01-doc-2226.md〕
  [直接] 305 条中 297 条为候选/未证型（确认型 8 条）；全车道没有一条点取得「直接读取 iRole」的证据：`Join_iGet`/`Join_GetRow`/`Join_szGet`/`Subset_SelectTable2`/`Join_GetNumRows`/`Query_Execute`/`Operator_iAddCondition`/`DateYMD_GetCurrentMonth` 等调用点均被明确判为未确认直接读取。〔Phase_W01-point-0x43187c.md 等 point 条目〕
  [直接] 覆盖结构：column 43、case 69、point 118、fn 38、candidate 21、doc 10、其他 6（共 305）。
  [强推断] 反例（同名/相邻/同值不能当读写）：`DYN_contract_cyclist_offer.iRole` = `0xA08`（2568），存档列记录为「未出现」；`DYN_contract_cyclist.gene_i_hierarchy` = `0x910`（2320），与 iRole 相邻且同为整数；`STA_impact_moral.gene_strID_title` 等只是名称不同，下划线拼写对照只用于辨异。〔Phase_W01-column-22.md、Phase_W01-column-16.md、Phase_W01-column-437.md〕
  [直接] 存档列「存在且有值」不等于读者：`DYN_ranking.*` 0x2300–0x2308、`STA_impact_moral.*` 0xE400–0xE416、`STA_ranking_item.*` 0x7E00、`STA_ranking_type.*` 0x7F00、`DYN_cyclist.fkIDcyclist_leader` 0xB9F 等仅被记为列存在，不得列为读者。〔Phase_W01-column-128.md 等〕
  [未解决] 该列写者与消费者全链未闭合；「iRole 写后谁消费」仍是待核问题。〔Phase_W01-doc-333.md〕

== W02 (条目599 去重599)
  [直接] 签约链（摘要先例）：`SignContract@0x2d4a80` 读报价表 `0xAFF`（`0xA01`/`0xA02`/`0xA04`/`0xA05`/`0xA0D` 及旧队 `0xB04`）→ AddRow 建 `0x9FF` 行并写 `0x901`/`0x902`/`0x90f`/`0x904` 等 → `ActiveContract@0x2d2d50` 写 `0x907` active、`0xB05` fkIDcontract、清 `0xB8C` → `UpdateTeamEvaluation@0x440450` → `cAchievements::Complete@0x6ba500`。〔Phase_W02-01-contract.md〕
  [直接] 转会生效链：`LibValidateProcyclistContract@0xdd240` → `0xde308` → `OfficializeProcyclistTransfer@0x2d6050`；建 `DYN_transfer`(0x37FF) 行写 `0x3702` 旧队，新建 `DYN_contract_cyclist` 行时工资取原生薪档、不读谈妥价。〔Phase_W02-01-contract.md〕
  [直接] 建行/删行接口落点：EXT 205 `DB_AddRow` 见于 `AcquireOfferId` 与 `CreateSlotInfo`；EXT 209 `DB_DeleteRow` 与 EXT 210 `DB_DeleteNow` 同见于预合同表更新函数；EXT 177 `Database_SendSynchronization` 见于报价获取与预合同表更新入口。〔Phase_W02-08-EXT205.md、Phase_W02-09-EXT209.md、Phase_W02-10-EXT210.md、Phase_W02-07-EXT177.md〕
  [直接] EXT 1141 `GameManager_NotifyLoadGame` 有 5 处读档通知调用点，未见其直接调用合同激活或磁盘保存函数；EXT 915 `GameManager_DayTurn` 仅一处日期推进调用点，未见合同日结算调用。〔Phase_W02-05-EXT1141.md、Phase_W02-06-EXT915.md〕
  [直接] 边界（坑）：v1.0 只删预合同行，旧合同仍有效——删预合同行 ≠ 当前合同解除；整条链没有「直接写盘/存档提交」证据。599 条中 541 条为候选/未证型。〔Phase_W02-09-EXT209.md〕
  [直接] 合同表列号核对：`0x901` fkIDcyclist、`0x902` fkIDteam、`0x907` gene_b_active_contract、`0x90C` iRole、`0x90D` iYearBegin、`0x90E` iYearEnd、`0x90F` fkIDprevteam、`0x910` gene_i_hierarchy、`0xB8C` fkIDnextcontract（ActiveContract 写入集合）；其他表：`DYN_team.value_i_budget` `0x2C36`、`DYN_transfer` `0x3700`/`0x3702`/`0x3703`/`0x3705`、`GAM_config.gene_i_transfert` `0x3B28`、`DYN_team_sponsor.value_i_budget` `0x10A05`、`value_i_budget_next` `0x10A08`。〔Phase_W02-column-9..16.md 等〕
  [未解决] `0xB05` 在存档列记录中标「未出现」，而列参考列有同号 `fkIDcontract`；目标条目存档映射与持久化路径未定。〔Phase_W02-column-27.md〕
  [直接] 存档编码：`gene_b_active_contract` 为 CDB 位打包布尔列（摘要 C①）；v1.2 起签约会失活旧合同并调整结束年，仍未证明独立解约或存档提交路径。〔Phase_W02-doc-2243.md、Phase_W02-doc-2245.md〕
  [直接] 预算/月薪：月薪按月结算并走财务结算链，但签约/解约时是否直接扣减 `DYN_team.value_i_budget`(0x2C36) 无证据。〔Phase_W02-04-budget.md〕

== W03 (条目306 去重263)
  [直接] 兴趣列：`DYN_procyclist_contract_offer.value_i_interest` = `0xDD04`（56580），INTEGER，表 12 行，样本 89/185/179；写者未定位。〔Phase_W03-02-wishes.md、Phase_W03-03-interest.md〕
  [直接] 拒绝冷却列：`DYN_cyclist.iContract_refusal_cooldown` 为 INTEGER，8343 行样本全 0；只追到 `InterSeason@0x2d7c60` → `DecreaseRefusalCooldown@0x2d1550`（递减方向），增加/初始化写入点缺证。〔Phase_W03-01-refusal.md、Phase_W03-05-offer.md〕
  [直接] 耐心计数：`DYN_contract_cyclist_offer.iPatienceTries` = `0xA0C`（2572）；`OnPropose` 读旧值加一写回，`OnRefreshOfferStatus`/`OnRefreshValidate` 与 EXT 802 返回的耐心上限比较，超限即破裂。〔Phase_W03-01-refusal.md〕
  [直接] 报价表列号：`0xA01` fkIDcyclist、`0xA02` fkIDteam、`0xA03` fkIDstatut（状态 8 = 破裂）、`0xA04` finan_i_period_wage、`0xA05` gene_i_num_years、`0xA08` iRole、`0xA0C` iPatienceTries；列参考存在，但存档列记录多标「未出现」。〔Phase_W03-column-17..23.md〕
  [直接] 忠诚/偏好列：`DYN_cyclist.iContract_fidelity` = `0xB88`（2952）、`fkIDcontract_preference_preset` = `0xB89`（2953），列存在且有值；与兴趣的对应关系未证。〔Phase_W03-column-63.md、Phase_W03-column-64.md〕
  [直接] 空表：`DYN_career_precontract_cyclist`、`DYN_career_precontract_news` 都在清单跳过的空表之列。306 条中 303 条为候选/未证型。〔Phase_W03-06-update.md〕
  [直接] 反例：一次提议只让 `iPatienceTries` 加一而 `iContract_refusal_cooldown` 仍为 0 的情形与现有证据相容——耐心次数写回不足以证明拒绝冷却同列增加；`iPatienceTries` 与冷却列分属不同表。〔Phase_W03-01-refusal.md、Phase_W03-05-offer.md〕

== W04 (条目237 去重235)
  [直接] 车道为只读组 EXT 参数槽：编号种子 15 个（`01-EXT…`–`15-EXT…`）+ `EXT…` 档案 73 个 = 88 个；备用路 W12 另担 81 个，两路合计 169 个只读组 EXT，与 W05+W13 的 126 个写型组合计 295 个（V 记录全集）。
  [直接] 口径提示：汇总表把不少 EXT 标为「压栈已对齐」，逐点复核后 14 个 EXT 被推翻（见各行 ⚠）：1092、1113、1137、1207、1236、1247、1272、1663、236、242、280、81、91、972。这些 EXT 的「对齐」只在少数调用点成立，多数点压栈不足/超出且标前序未解。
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

== W05 (条目406 去重398)
  [直接] 车道为写型及比赛内组 EXT 参数槽：编号种子 15 个 + `EXT…` 档案 74 个 = 89 个；备用路 W13 另担 37 个，合计 126 个写型组 EXT（与 W04+W12 的 169 个只读组合计 295）。
  [直接] 全部写型 EXT 的副作用均标「未定」：名称只给出语义候选（如 `IRC_SetCyclistEffort`、`SetDetailedSimulation`、`Map_SendWind`、`ProCyclistTriggers_SetFlagDown`、`Database_SendSynchronization`、`DB_AddRow`/`DB_DeleteRow`/`DB_DeleteNow`/`DB_DeleteAllRows`），不得据名断言写入目标。
  [直接] 压栈异常的写型点（只能列前提）：1446（两调用点压栈 2 超 1）、1492（压栈 3 超 2）、1523（压栈 3 超 2）、1573（Chrono_Init 点压栈超 1）。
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

== W06 (条目161 去重161)
  [直接] 47 张施工卡（每卡合并 5 条桥接行，按函数+调用点+EXT 去重），另有 fn 索引 38、point 卡 61；共 161 条。
  [直接] 施工卡结论只给「前提」：推定压栈数量与 argc 一致的点可列静态可施工，超出/不足/前序未解的点只能列前提与边界；不含可执行脚本。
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

== W07 (条目138 去重138)
  [直接] 35 张施工卡（合并 5 条桥接行），另有 fn 38、point 50；共 138 条。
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

== W08 (条目314 去重310)
  [直接] 314 条 `fn-*` 全部为「界面入口候选」，无一条确认控件可见或界面事件来源（确认型 0）。
  [直接] 覆盖 304 个不同函数、78 个不同 EXT 编号；每条记录该函数内全部 `CALL EXT` 的 ip、argc 与压栈对齐（例：`Phase_W08-fn-0x105dd6.md` 记录两处 EXT 1315 与一处数据库同步点；`Phase_W08-fn-0x103482.md` 一处 EXT 221）。
  [直接] 用途：界面函数 → EXT 的反查索引；可配合 W02/W06/W07 的先例做施工前定位，但不得据函数名判可见性。

== W09 (条目137 去重102)
  [直接] 137 条（case 68、point 69）全为候选/未证型，无新增 iRole 直接读者，与源路 W01 结论一致。
  [直接] case 条目只确认某函数存在某 EXT 调用先例（如 EXT 1387 `IRC_GetCyclistIDFromIndex`、EXT 1547 `IRC_ReceiveLeaderTypes`、EXT 1540），不将 EXT 与 iRole 绑定。

== W10 (条目256 去重256)
  [直接] 256 条（case 179、point 77）中 255 条为候选/未证型，无新增落盘证据。
  [直接] 唯一非候选条目只是调用先例：`New_TransfertFilterRow@0x2e0284` 的 `ip=0x2e07f1` 记录 EXT 242 三参调用，与签约链的连接未获证。〔Phase_W10-point-0x2e07f1.md〕
  [直接] 备路补完 W02 同域未覆盖的 tab 筛选/合同面板点，未产生新事实。

== W11 (条目147 去重110)
  [直接] 147 条（case 49、point 61、fn 37）全为候选/未证型；未新增兴趣或拒绝冷却写入证据。
  [直接] 重申列事实：`DYN_procyclist_contract_offer.value_i_interest` 存档有值；`DYN_contract_cyclist_offer.iPatienceTries` 在对照存档记录中未出现。

== W12 (条目386 去重386)
  [直接] 只读组备路：81 个 `EXT…` 档案 + fn 36 + point 269 = 386 条；与 W04 合并后覆盖 169 个只读组 EXT（无重复），全库 295/295。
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

== W13 (条目131 去重128)
  [直接] 写型组备路：37 个 `EXT…` 档案 + fn 34 + point 60 = 131 条；与 W05 合并覆盖 126 个写型组 EXT（无重复）。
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

== W14 (条目33 去重33)
  [直接] 备用施工卡 13 张（W06 同域）+ fn 7 + point 13 = 33 条；确认型 0，与源卡同样只给前提与边界。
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

== W15 (条目84 去重84)
  [直接] 备用施工卡 24 张（W07 同域）+ fn 36 + point 24 = 84 条；确认型 0。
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
  [直接] 259 条 `fn-*` 全为界面入口候选（确认型 0）；覆盖 256 个函数、76 个 EXT；与 W08 同域。

## 五、跨车道汇总与坑

1. **EXT 参数槽覆盖**：295 个 V 记录 EXT 全部有 EXT 级参数槽档案（W04 88 + W05 89 + W12 81 + W13 37 = 295，按 EXT 编号去重）。只读组 169、写型/比赛内组 126。
2. **汇总表与逐点复核冲突（14 个只读 EXT）**：1092（仅 1 点一致，13 点不足 1）、1207（仅 2 点一致，28 点超 1）、280（2 一致 / 21 不足 1 / 2 不足 3）、91（2 一致 / 32 不足 3 / 2 不足 1 / 9 超 1 / 4 超 2 / 2 超 3）、81（13 一致 / 22 不足 1 / 12 不足 2 / 1 超 1）、242（2 点均超 1）、236（8 一致 / 1 不足 1 / 1 不足 2）、972（20 一致 / 1 不足 1 / 2 超 1 / 2 超 2）、1236（15 一致 / 5 超 1 / 1 超 2）、1247（20 一致 / 4 超 1 / 3 超 2）、1272（16 一致 / 2 超 1 / 1 超 2）、1663（91 一致 / 5 超 1 / 10 超 2）、1113（27 一致 / 1 超 2）、1137（8 一致 / 14 超 1 / 2 超 2 / 2 超 3）。**一律不得用「压栈已对齐」当调用前提**。
3. **记载自相矛盾（4 个 EXT，未解决）**：1270（参数记 1 但压栈 0 不足 1）、1306（无参与数字 1 并存，列义未明）、1323（调用例「无」却有调用点）、1605（调用例「无」却有调用点，且参数 1 与压栈超 3 并存）。
4. **列证据**：`DYN_contract_cyclist.iRole` = 0x90C / 2316（2123 行，0–6），读者候选仅 `CMoralTrigger::fRoleCoef@0x23d360`（七项跳转表 + 默认 1.0）与 `GetAverageMoraleInBus@0x372030`（0x9FF+0x90C+0x901 × 7），**全 W 路 0 条确证直接读取**；兴趣列 `value_i_interest` = 0xDD04 / 56580（12 行，89/185/179）写者未定位；拒绝冷却 `iContract_refusal_cooldown`（8343 行全 0）只有递减侧 `DecreaseRefusalCooldown@0x2d1550`；`iPatienceTries` 0xA0C 读+1 写回、上限来自 EXT 802；报价表列 0xA01–0xA0C 在存档列记录多标「未出现」。
5. **签约/解约落盘边界**：建行/删行/同步接口的落点清楚（EXT 205 `AcquireOfferId`/`CreateSlotInfo`；209/210 预合同表更新函数；177 报价获取与预合同更新入口；1141 五处读档通知），但「落盘/存档提交」仍无直接证据；v1.0 只删预合同行不解除旧合同。0xB05 在存档列记录标「未出现」而列参考有同号（fkIDcontract）。
6. **跨路一致性**：W09–W16 是 W01–W08 的同域备路（`MIRROR`），未发现与源路相反的结论；W08/W16、W14、W09、W11 确认型为 0，W10 只有 1 条且仅是单点调用先例（`Phase_W10-point-0x2e07f1.md`，与签约链连接未获证），镜路只是把同域剩余点/卡补完。
7. **产量结构提示**：单点类（`point-*`/`case-*`/`candidate-*`）共 2,392 条（61.3%），几乎全是模板化「候选/未建立关系」；下一轮若要提纯，应收紧单点条目的产出（或只保留否证/反例），把预算投在 EXT 级与施工卡级。

## 六、对主摘要的回填（已写入 `docs/NATIVE_RESEARCH_DIGEST.md` §18）

- §18.1 EXT 参数槽覆盖 295/295 与 14 个「压栈已对齐」冲突清单、4 个自相矛盾 EXT。
- §18.2 列证据更新：iRole 读者候选仅两处且无确证；兴趣 0xDD04 写者未定位；冷却列 0x8343 行全 0 只有递减；iPatienceTries 0xA0C 读+1 写回 + EXT 802 上限。
- §18.3 签约/解约边界：DB_AddRow/DeleteRow/DeleteNow 落点、SendSynchronization、NotifyLoadGame 五处、落盘时点无直接证据、0xB05 存档映射未定。
- §18.4 坑：由「汇总表 压栈已对齐」改为「必须看对应 EXT 的逐点复核」。

## 七、出处

- W 路原文：`C:\Users\ice\Documents\Codex\2026-12-27\https-free-pirten-com-keys-https\work\fish-watch\cli-pair\pcm32\w\<Wxx>\Phase_*.md`
- 盘点/解析脚本与中间数据（本机，已 gitignore）：`build/digest_20270101/`（`inventory.py`、`parse_w.py`、`stats.py`、`extract.py`、`build_digest.py`）
- 基线：`docs/RESEARCH_DIGEST_ALL.md`、`docs/lanes/`；上一轮单批格式参考：`docs/RESEARCH_DIGEST_NEWBATCH_20261231.md`

