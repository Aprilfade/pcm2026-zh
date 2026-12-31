# PCM26 原生研究全景 × nego-mod 串通清单（2026-12-31）

> 资料来源
> - Codex 原生研究：`C:\Users\ice\Documents\Codex\2026-12-27\https-free-pirten-com-keys-https\work\fish-watch\cli-pair\pcm32\native`（`INDEX.md` / `SUMMARY.md` / `matrix.json` / `status.json` / `native-facts.json` / `M01–M45` / `N01–N45`）
> - 机制设计：同目录 `..\mechanisms\`（`INDEX.md` / `README.md` / `A01–A32`）
> - 整合：`..\integration\`；开发：`..\development\`
> - 本仓库：`nego-mod/`（v1.0.0，Git tag `nego-v1.0.0` = `e7489a26`）
> - 本仓库既有研究：`build/PDB_Phase607..685_Report.md`、`build/PCM26_Research/`（上一轮已总结）

---

## 0. 一句话结论

Codex 那套研究是**三截没接上的流水线**：M01–M45 在 DLL 里做片段级静态取证（2330 篇，绝大多数没闭环）；
A01–A32 据此设计了 32 份"独立账本"式扩展方案（全部"方案已交付·待整合"）；D01–D16 用 JS 做了第一项玩法（训练周期与成长里程碑）的离线原型（大部分因暂停没跑完）。
它们都**没有进游戏**；而真正在游戏里活着的是 `nego-mod`（VM 脚本 Mod，已发布 GitHub release 并装进 `~mods`）。
**能"串通"的桥只有一座：原生 VM 外部函数表（EXT）+ 脚本钩子 + 数据库表**。按这个桥筛选，现在就能往 nego-mod 上加的是"读型 EXT 做状态展示 / 难度联动"；想加"写"型新机制（角色联动排阵、赞助目标、状态同步）还缺几段静态取证。

---

## 1. 研究资产盘点

### 1.1 M01–M45 原生取证（主线，`native/`）

- 规模：`status.json` 记录 **total 2330 篇**（扫描时 2312 个 `Phase_Mxx-*.md`），**8 路在跑、34 路排队**（2026-12-31 11:50）。
- 结构：每路是一个主题 lane，每轮回答**一个**微问题，读约 **520 条指令**的窗口；每份报告含结论（[直接]/[强推断]/[未解决]）、调用链、数据库读写点、"VM 可达性"小节。
- `matrix.json` 是人工写的 45 路地图：主题 + 符号正则 + 可做的 Mod 想法 + 已知 VM EXT。
- `SUMMARY.md` 是 45 路**最新一篇**的摘录（每路当前问题）。
- 现状（从 SUMMARY 统计）：45/45 路最新报告都有 [直接] 结论；**44/45 路含 [未解决]**。即"路路有进展、路路没收口"。
- 另：`N01–N45`（1675 篇，N 批次，合同/转会/排名/青训等旧主题）；`native-facts.json` 是 N 批次的 33082 条分支级事实、587 个函数。

45 路主题（INDEX.md）：
- 比赛内：M01 AI 进攻/追击，M02 突围合作，M03 横风阵，M04 冲刺火车，M05 蓝条/功率，M06 集团分组与记忆，M07 摔车爆胎，M08 ITT/TTT，M09 战术指令/努力度，M10 模拟引擎
- 经营：M11 财政/奖金，M12 董事会满意度，M13 职员雇佣，M14 教练分配，M15 排阵/车队管理，M16 赞助预算/合同，M17 赞助目标
- 成长：M18 培养投资，M19 训练排程/时间块，M20 训练营，M21 体能与峰值，M22 潜力/周进步，M23 疲劳，M24 伤病/疾病，M25 青训生成，M26 升级/XP，M27 技能树，M28 主将诉求，M29 士气，M30 人气/声望，M31 退役
- 赛事：M32 赛历，M33 报名/邀请，M34 赛前名单/号码布，M35 积分/排名/结算，M36 国家锦标赛，M37 途中冲刺/年度之星
- 其他：M38 球探/领土，M39 知识迷雾，M40 生涯事件，M41 新闻/参数标签，M42 AI 转会/选秀，M43 自定义难度/规则系数，M44 能力评分/星级，M45 读档生命周期与 Mod 挂载点

状态备注：`status.json` 里 M15/M16/M21/M29/M35/M36/M38/M40 标"静态研究中"，M25"疑似凭据拦截"（本路隔离），M42"账号或限额暂停"；其余"排队·续探"。

### 1.2 机制设计 A01–A32（`mechanisms/`）

- 每路三件套：`001-原生规则取证` → `002-扩展机制设计` → `003-合成场景推演`，部分有 `004–007-缺口追踪`。
- 状态：32/32 `plan.json` 为 **"方案已交付 · 待整合"**（INDEX 里 A18/A24 的"连接断开"是旧状态）。
- 五组主题：训练疲劳成长（A05/A06/A17/A18/A19/A20/A21）、合同招募经营（A02/A04/A12/A13/A14/A15/A16/A31）、比赛战术（A07/A22/A23/A24/A25/A26）、汉化/可见性/反馈（A03/A08/A10/A11/A27/A28/A30）、资源兼容/回退/集成（A01/A09/A29/A32）。
- 关键特征：**全部是"独立账本/默认关闭/不改原生数据"的原创玩法层**（拿不准原生字段就不写）。它们刻意不是"游戏内机制补丁"，与 nego-mod 的真写入路线不同。
- `mechanisms/README.md` 写明目标："第一项要验证的玩法是可选的『训练周期与成长里程碑』。这是研究目标，**尚未接入游戏**。所有设计都要能在关闭后回到原生规则。"

### 1.3 整合与开发（`integration/`、`development/`）

- integration M01–M06：已把 A 路材料整合为 5 份领域文档（`integration/M06/src/M01..M05.md`，合计 ~3500 行，状态"已整合·引用已核对"），分别对应 训练成长 / 人员合同 / 比赛战术 / 可见性反馈 / 兼容回退。
- development D01–D16（+R01）：第一项玩法（训练周期与成长里程碑）的 **JS 离线原型**（如 `D01/src/d01.js` + `d01.test.js`）。状态：`D01/D03/D14 离线自测通过`，`D02 缺真实测试通过记录`，其余 12 个 + R01 **本地暂停**（2026-12-30 23:05 paused）。纯离线，无游戏接口。

---

## 2. 已经能串起来的几条链

| 链 | 涉及 lane | 现在能闭合到哪 | 断在哪 |
|---|---|---|---|
| 训练 → XP → 升级 → 评分 | M14/M19/M22/M26/M27 + 旧 Phase 565–606（公式/阈值）+ A05/A06/A17/A19/A20 + D01–D16 | 周训→XP→NewLevelTest→评分/属性候选的调用链、经验阈值、教练修正都能对上；D 系列已有离线规则 | 真实升级通知→属性/评分刷新时序；VM 侧调用点；D 系列没搬进游戏 |
| 合同 → 兴趣 → 预算 → 新闻 | A02/A04/A12/A13/A14/A15/A16/A31 + M16/M41/M11 + N01 批次 + **nego-mod** | nego-mod 已实证：合同表 0x9FF 读写、兴趣表 0xDDFF 读/写（-40 持久化）、预算 0x2C36 扣款、邮件落盘 | 签约/解约后的状态同步（A13）、角色联排阵（M28/M15）、赞助目标联动（M17） |
| 比赛内战术/体力 | M01–M09 + K 专项（旧仓库） + EXT 1157/1508/1512/1590/1528 | 原生 EXT 读/写接口已知（努力度、能量、协作、战术指令） | 各 lane 的函数级细节大多 [未解决] |
| 规则开关/难度 | M43（CustomOption 系列）+ EXT 918 | 原生自定义难度开关是"金矿"（难度、随机潜力、DApts 系数等读取函数齐全） | 无 mod 对接 |
| 读档/挂载/版本 | M45 + A01/A09/A29 + 本机实测（2026-12-30） | `~mods` 在启动时挂载并覆盖 `PCM.cxe`（已实机证）；`Mod\Default` 晚于脚本加载（实测无效）；`PrepareLoadGame` 可挂钩 | 子系统 NotifyLoadGame 顺序仍未汇总 |
| 车手状态展示 | M44（星级/评分）+ M21（Forme/Freshness 1142/1147）+ M23（疲劳 1145）+ M29（士气 1287–1290） | 全部是**只读 EXT**，协议已知 | 无人用 |

---

## 3. nego-mod v1.0.0 现状（核对）

- 位置：`nego-mod/`；构建产物 `build/nego-dist/PCM26Nego_P.pak`（sha256 `b01dc692…`，1303130 B）；发布包 `build/releases/PCM26-Nego-Native-v1.0.0.zip`（sha256 `de313f06…`）。
- GitHub：Release `PCM26 原生解约与合同谈判 Mod v1.0.0`（tag `nego-v1.0.0` → `e7489a26`），含 zip、sha256、6 张截图；本地 `~mods\PCM26Nego_P.pak` 已装且哈希一致。
- 改动点（`build_nego_mod.py`）：4 处 Hide→Show（0x425D28/0x426975/0x4277B3/0x4279C2 一带）+ 4 个钩子（0x427CA4 OnClick、0x427E24 Dial、0x4278FE Combo、0x1F9699 PrepareLoadGame）+ 在 0x47EA6D 后追加 138,423 字节 VM 码。
- 用到的 EXT：`218 Join / 233 Join_GetRow / 235 Join_iFind / 239 Join_iGet / 246 Join_iSet / 205 DB_AddRow / 209 DB_DeleteRow / 210 DB_DeleteNow / 212 DB_IsKey / 214 DB_GetNumRows / 177 DB_Sync / 519 SetEnv / 520 GetEnv / 526 Localize / 490 Gui_Post / 482 GetThis / 1234 当前日期 / 1235 当前年 / 697 ms / 50 itoa / 52 atoi`
- 写到的表：`0x9FF DYN_contract_cyclist`、`0xDDFF DYN_procyclist_contract_offer`（兴趣 0xDD04）、`0xCBFF GAM_procyclist_data`、`DYN_team` 预算 0x2C36、`GAM_user`、`DYN_news`。
- 兼容：仅 Build 27476508；与汉化 pakchunk99、`~mods/PCMAssets_P.pak` 共存；与任何其它覆盖 `PCM.cxe` 的 pak 互斥（一个游戏只能挂一个）。

---

## 4. 能跟 nego-mod 配套的"新东西"

### 4.1 P0｜即插即用（只读 EXT，无需新取证）

| 新功能 | 依据 | 用到的接口/表 |
|---|---|---|
| 谈判/车手资料页展示"状态" | M21/M23/M29/M44 | EXT `1142 GetCyclistForme(1)`、`1147 GetCyclistFreshness(1)`、`1145 GetCyclistFatigue(1)`、`1287 Moral_iGetCyclistMoral(1)`、`814 fAbilityToStarValue`、`871 iGetLevelFromAbilityAndAge` |
| 难度/规则联动报价 | M43 + EXT 918 | `918 GetGlobalDifficultyLevel(0)`；M43 列出的 `CustomOption_*` 系列（难度、随机潜力、DApts 系数等） |
| 兴趣/预算交叉校验 | M16 | EXT `1081 iGetSponsorBudget(2)`（只读）、`1096 iGetTeamBudgetAnnual(2)` |
| 邮件富文本升级 | M41 | `GM2_News::SetParam/Send` 参数标签（把 nego 现在的纯文本"CUSTOMNEWS"升级为带头像/金额/链接） |

> 这些不改任何写协议，最坏也就是读不到值；建议先做这一层，把 nego-mod 的谈判界面变"有信息量"。

### 4.2 P1｜签了/解了之后要补的原生动作（需 1–2 轮取证 + 实机）

| 新功能 | 依据 | 待证 |
|---|---|---|
| 签约角色联动车队排阵/主将诉求 | M28（EXT `881–883`、`1291–1293 Add/Remove/GetProCyclistRaceTeammate`）、M15、M09 | `iRole` 写完后谁读它（排阵/主将诉求/战术角色） |
| 赞助商赛季目标联动"合同承诺" | M17（EXT `1099 iAddObjective`、`1100 RemoveSponsorObjective`、`1101 SetSponsorObjectiveType`、`1104 iGetObjectiveRacePts`） | 目标生成时机与权重（M17 仍"静态研究中"） |
| 人员变化后的状态同步 | A13（`SendSynchronization`；EXT `177 DB_Sync` 已用）、A14 | 签约/解约后是否需要刷新训练/教练关系/球队评价 |
| 谈崩/被拒的士气后果 | M29 | 士气写入路径（EXT 1287–1290 目前可读） |
| 薪资月结验证 | M11 + M19 | 新合同月薪是否真的按 `finan_i_period_wage` 月结 |

### 4.3 P2｜要动"新模块"的

- **训练周期与成长里程碑**（Codex 的第一项玩法）：目前只是 A/D 的离线 JS 账本，要装进游戏就得写成第二个 VM 模块——最好直接合进 nego-mod 的 pak（同 `PCM.cxe` 只能一个）。所需的 EXT：`1297–1302`（训练块/时段读写）、`1309 iGetTrainingXpEvolution`、`1296 GetProgressionValue`、`876 bGainCaracOnLevelUp`、`860 BuildCaracsFromTR_AGE`、`866 UpdateFitnessObjectiveCyclist`、`1275/1276 BuySkill/GetSkillLevel`。
- 别急着碰：M15/M16/M17/M29/M35/M36/M38/M40 还标"静态研究中"，M25"疑似凭据拦截"，M42"账号或限额暂停"。

---

## 5. 还缺的原生机制（按优先级）

1. **"VM 可达性"收口**：45 路最新报告 44 路含 [未解决]，其中多数就卡在"这个原生函数能否从脚本调用 / 经哪个 EXT / 参数顺序"。这是所有后续写型功能的前置。
2. **签约/解约后处理**：A13 的"状态同步"、A14 的"解约后果"（违约金/预算/新闻/士气）、M45 的 NotifyLoadGame 顺序——决定 nego-mod 现在是不是"只改了表、没通知系统"。
3. **角色（iRole）的消费端**：M28/M15/M09——决定"合同里谈的角色"能不能真的让车队排阵/战术按角色用你。
4. **兴趣/报价表的写者**：N01 批与 A04 提到 `SaveWishesToDatabase`、`GameProcess_Contract::ComputeTeamPoints/IsRenewal`、`IARenewalU23`——兴趣值何时被游戏自己改，才能让"谈崩扣兴趣"长在原生逻辑上。
5. **训练里程碑的实机载体**：D 系列离线账本 → VM 模块的迁移方案。

---

## 6. 工程注意

- 所有偏移/哈希绑定 **Build 27476508**（原始 chk SHA `3a5c8b49…`）；Steam 一换版就重定位。
- 覆盖入口是 `PCM\Content\Paks\~mods\`（启动时挂载，早于 DLL 的 `InitScripts`）；`%APPDATA%\...\Mod\Default` 晚于脚本加载，**不能**用于覆盖 `PCM.cxe`（2026-12-30 实测）。
- 同 `PCM.cxe` 只能一个覆盖 pak：新功能要么合进 `PCM26Nego_P.pak` 的追加区，要么另出，但需互斥安装。
- 别把 Codex A/D 的"独立账本"当游戏机制——它们明确不改原生数据、不接游戏界面。
