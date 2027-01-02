# PCM 2026 简体中文汉化 & 派蒙助手 & 原生 VM Mod

《Pro Cycling Manager 2026》非官方简体中文补丁，附带一套「派蒙助手」（个人模式赛事悬浮窗、经理模式助手、赛事实时战术面板与一批存档/游戏性研究工具），以及 **原生 VM Mod 体系**：个人模式解约与合同谈判（全部用游戏原生弹窗完成）、经理模式赛季挑战，与正在推进的**超级 Mod 融合框架**（单一载体、模块共存）。

汉化只替换游戏内置的 **Dansk（丹麦语）** 文本列，英文与其他语言保持原样；不改存档、不破解、不绕过 DRM，请使用正版游戏。

| 项目 | 当前状态 |
| --- | --- |
| 汉化版本 | **v0.8.7-preview** |
| 派蒙助手发布包 | **v2.11**（2026-12-07，见 Releases；本地 `dist/` 为构建归档，不进仓库） |
| 原生解约与谈判 Mod | **v1.4.0**（[专章](#独立新-mod个人模式原生解约与合同谈判-v140)，Release `nego-v1.4.0`，已实机验证） |
| 经理模式赛季挑战 Mod | **v2.0.0**（Release `challenge-v2.0.0`，已实机验证） |
| 超级 Mod 融合框架 | **v0.1**（默认 challenge + nego，另有 5 个可选原型；离线 195 项单测与双模块实机 E2E 通过；单一发布包已打包，尚未发布 GitHub Release） |
| 适配游戏 | Steam Build **27476508**（Windows x64） |
| 译文 | 5435 / 5560（97.8%），125 条刻意保留原样 |
| 字体 | 四档图集（sma / nor / big / 4k），1671 个汉字 |
| 安装器 | `Install.cmd` / `Check.cmd` / `Repair.cmd` / `Recover.cmd` / `Uninstall.cmd` |
| 旧版运行验证（新 Build 仅离线验证） | 1080p 主菜单、模组、设置、经理模式主页、赛前简报、比赛 HUD 与比赛菜单；经理模式 3D 比赛内实测 |
| 发布包 | [Releases](https://github.com/Aprilfade/pcm2026-zh/releases) |

---

## 独立新 Mod：个人模式原生解约与合同谈判 v1.4.0

> 这是独立于汉化版本线的功能 Mod，**不装汉化也能用**（装了中文汉化会显示原生中文按钮与角色名）。与派蒙助手互不依赖，和汉化补丁、原装 `PCMAssets_P.pak` **可同装共存**（已实测）。

- **GitHub Release**：<https://github.com/Aprilfade/pcm2026-zh/releases/tag/nego-v1.4.0>
- **下载安装包**：在 Release 页面下载 `PCM26-Nego-Native-v1.4.0.zip`（**不要下载 Source code ZIP**）
- **完整功能与规则文档**：[`nego-mod/README.md`](nego-mod/README.md)

### 它能干什么（全部使用游戏原生弹窗，不弹任何外部窗口）

| 模块 | 功能与规则 | 实机验证 |
| --- | --- | --- |
| **干净解约** | 资料页「概览」合同面板下启用原生隐藏的黄色「解约」按钮：删除明年预合同行（不再出现 Red Bull 赖着不走）、清合同外键转自由身 `119`、同步 `GAM_user` 玩家车队绑定、发解约邮件 | 已实机 + sqlite 落盘核对 |
| **选车队与真实兴趣** | 「续约」开启原生 4 按钮谈判窗，最多 **16 支候选**：当前所在队（在职时第 1 个，可直接谈续约）+ 游戏原生兴趣报价表里的意向车队（显示**真实兴趣值 `value_i_interest`** 与预算）+ 扩充的 24 支世巡/职业队池，自动去重 | 16 支循环切换实测通过 |
| **角色定位谈判** | 7 档原生角色（绝对主将、绝对冲刺主将、主将、冲刺手、重要车手、强力副将、副将），按车手 5 项主属性之和设能力门槛（如绝对主将需 435）；**能力不足车队直接弹窗拒绝**；成交把角色写进合同 `iRole` 列 | 门槛拒绝与 `iRole=1` 落盘均验证 |
| **智能月薪拉锯** | 心理价 `V` = 实力分档 + 预算修正 + 年限修正 + 角色修正 + 兴趣修正；车队还价不超上限 `V`；抬价过狠触发「不满 / 非常不满」扣耐心，让步降价车队 +1 万靠拢回耐心，超长要价耐心耗尽直接谈崩 | 公式数值逐帧核对无误 |
| **签约费博弈与成交** | 车队有隐藏签约费上限（随预算与兴趣变化），玩家可在锁定月薪后继续谈一次性签约费；谈成立即写入合同、换队服、发签约邮件，并从车队预算扣除签约费 | 例：UAE 57 万/月、2 年、角色绝对冲刺主将、签约费 9 万，预算精确扣减落盘 |
| **难度联动（v1.1）** | 选车队窗显示原生全局难度 `难度: N`（只读 EXT 918）；每高 1 级车队**初始耐心 −5（下限 25）**，越高难度越难磨价 | 实机核对：兴趣 110 基础耐心 60 → 难度 4 时显示 40 |
| **谈崩冷却（v1.1）** | 谈崩的同一队在 **30 天**内拒绝重开谈判，点「确定」弹原生拒绝窗显示 `拒绝: N 天`，换其他队不受影响；签约或读档清除（运行期内状态，兴趣 −40 仍落盘） | 实机验证：谈崩同队被拦、切下一队正常进角色页 |
| **原生签约链（v1.3）** | 签约不再手写合同行：把谈妥的车队/月薪/年限/角色写入 0xAFF 并按原生状态 4 调 `EXT 908 GameManager_SignContract`，由原生 `SignContract 0x2d4a80 → ActiveContract 0x2d2d50` 建合同行、置 active、刷新车手合同指针与车队评估；签约前清旧预合同行防重复 | 实机验证：340000 月薪按谈妥值落表，到期 2030、下赛季同步更新，无合同相关 ASSERT |
| **原生工资诉求锚（v1.2）** | 选队页/薪资页显示 `薪资: N`（只读 EXT 990 `GetCyclistWageDemand`），并作为谈判成交价下限；车队原生耐心上限（EXT 802 `GetCyclistContractPatienceCount`）限制初始耐心 ≤ 次数×20 | 实机核对：诉求 247000；当前月薪 316500 |
| **0xAFF 原生报价草稿与续谈（v1.2）** | 谈判进度写入原生 `DYN_contract_cyclist_offer` 状态 9（车队/角色/年限/月薪/耐心），取消或读档后重开「续约」直接回到上次谈价；谈崩/签约自动删除草稿 | 实机验证：月薪 340000 续谈恢复、谈崩后回选队页 |
| **旧合同关闭（v1.2）** | 签约时把旧 current 合同行 `gene_b_active_contract` 置 0 并把到期年收敛到当年，避免原生月薪/品牌估值双计 | 静态+实机签约验证 |
| **谈崩扣兴趣并持久化** | 耐心归零破裂发拒信邮件；若该队在原生兴趣报价表中，其 `value_i_interest` **扣减 40 并写进存档**（实测 Lidl-Trek `179 → 139`），下次再找它谈更吃亏，不靠粗暴拉黑 | 已 sqlite 核对落盘 |
| **一键安装/卸载与状态安全** | 读档自动清空谈判会话状态（挂钩脚本 `PrepareLoadGame`）；模态窗防叠窗，ESC 关窗后重进自动重置恢复；不劫持原生窗口回调；安装前严格校验 BuildID 与 pak SHA256 | 真实目录自动探测安装/卸载/重装通过 |
| **多队并行续谈（v1.4.0）** | 草稿按「车手 + 车队」扫 `DYN_contract_cyclist_offer(0xAFF)` 全表定位，同一车手可并存多队草稿；选队后直接回到该队谈薪页，恢复年限/角色/耐心/月薪报价；谈崩与签约只清理精确匹配的行 | 实机：Decathlon 与 UAE 两份草稿并存、各自恢复互不覆盖 |
| **次年签约读回修正（v1.4.0）** | 9 月签下次年生效合同时，原生把新合同挂在 `fkIDnextcontract(0xB8C)`、`0xB05` 仍指旧合同；改为在 `0xB05/0xB8C` 中找本队新合同行，工资/角色校准、扣签约费、签约费记录、删报价行、签约弹窗全部走完 | 实机：预算 11,026,000→11,001,000、记录行 25000、新合同 `iRole=4` 2029–2030、0xAFF 清零、0 新增 ASSERT |

### 快速安装与使用

1. **完全退出游戏**（Steam 可保持开启），完整解压 `PCM26-Nego-Native-v1.4.0.zip` 到独立目录。
2. 双击 **`一键安装.bat`**（自动探测 Steam 游戏目录；也可 `.\install_nego.ps1 -GamePath "你的游戏路径"`）。
3. 从 Steam 启动游戏进入个人模式 → **车手资料（概览）** → 点合同面板下方的黄色 **「解约」** 或 **「续约」**。
   - 原生四按钮从左到右固定为 **「取消 / 否 / 是 / 确定」**，每个窗口底部都有按钮图例。
   - 自由身期间资料页「竞技状态」显示 `?` 是游戏对无赛季积分行车手的原生兜底显示，无害，签约回车队后恢复。
4. **卸载**：退出游戏后双击包内 **`一键卸载.bat`**（只删除哈希与本 Mod 匹配的 pak 并恢复备份，不碰原版文件和存档）。

### 兼容与安全提醒

- **仅适配 Steam Build `27476508`**（游戏 `1.12.0.706`）；版本不符安装器会拒绝安装（字节码偏移固定，跨版本强装会崩）。
- **会覆盖 VM 脚本 `PCM.cxe`**：独立包 `PCM26Nego_P.pak` 与 `PCM26Challenge_P.pak` 互斥，一次只能装一个；也不要和其他覆盖 `PCM.cxe` 的脚本 mod（如旧 `~mods/PCM26VmPoc_P.pak`）同时放 `~mods`。安装器检测到旧测试包会提示，用 `-Force` 可备份隔离并在卸载时恢复。**超级 Mod 融合框架**已将两个模块装进同一个 pak（已通过离线装配与双模块实机 E2E；单一发布包尚未发布 Release）。
- 与汉化补丁的区别：汉化不修改存档；本 Mod 是在游戏内执行原生数据库操作来解约/签约（和正常游戏内操作一样，**你点了确认并游戏存盘后才会写进存档**），不会在你没点按钮时后台偷改存档。试用建议先用克隆存档。
- 仅限个人离线个人模式；非官方作品，游戏脚本派生内容权利归原厂商，详见 [`docs/RIGHTS_REVIEW.md`](docs/RIGHTS_REVIEW.md)。

---

## 独立新 Mod：经理模式原生赛季挑战 v2.0.0

> 与汉化版本线独立，使用游戏原生弹窗与收件箱通知，实机验证通过（9 类挑战总额 10,100,000 与离线真值逐档吻合、0 ASSERT、未改存档）。

- **GitHub Release**：<https://github.com/Aprilfade/pcm2026-zh/releases/tag/challenge-v2.0.0>
- 挂钩 `New_Main_Page_Dashboard 0x3330F8`，9 类挑战 × 3 档累计奖励（预算 / 排名积分 / 世界排名 / 车队赛段胜 / 总成绩领骑 / 赛段前三 / 车手赛段胜 / 车手登台 / 总成绩黄衫）；12 月结算写预算，6 月发进度通知，年度哨兵防重发。
- 预设 `easy / standard / hard` + 主题变体；`challenge-mod/simulate.py` 用真存档离线预演。详见 [`challenge-mod/README.md`](challenge-mod/README.md) 与 [`challenge-mod/CHANGELOG.md`](challenge-mod/CHANGELOG.md)。

## 超级 Mod 融合框架（v0.1，未发布）

> 所有新 Mod 都做成框架的一个模块，共用单一 `PCM.cxe` 载体，不再产出互斥独立 pak。总纲见 [`HANDOVER.md`](HANDOVER.md) §5.3、[`supermod/README.md`](supermod/README.md) 与 [`supermod/AUTHORING.md`](supermod/AUTHORING.md)。

- **模块注册表**：模块只声明 `build(ctx)`，登记在 `supermod/modules/__init__.py`，框架按模块 id 排序装配。默认包 = `challenge` v2.0.0 + `nego` v1.4.0；另有 5 个 opt-in 原型（`config_tweak` 0.1.0 校验 `GAM_config` 6 个已核实整数列、`skill_assist` 0.1.0 只读 PComp 校验、`training_assist` 0.1.0 训练排程字符串编解码校验、`rider_radar` 0.1.0 只读 5 个车手状态 EXT 并弹原生消息框显示、`rider_edit` 0.1.0 写 `DYN_cyclist` 5 对属性当前值/上限），`config_tweak`/`rider_edit` 写库、其余只读，用 `--module <名字>` 或 `--module all` 启用。
- **统一资源分配器**：环境键 / 字符串槽从 `clean_env_pool` 的**全局游标**切片（1218 槽），撞号不可能；两个旧 Mod 各自从池第 0 位取造成 67 个 env 键重叠的问题就此消失。
- **钩子链与冲突检测**：`wrap` 型包裹钩子自动成链（链尾蹦床重放原指令，`0x3330F8` 最多四环 challenge → config_tweak → skill_assist → training_assist）；`replace` 接管型独占（nego 的 4 个入口）；钩子/字节补丁区间重叠、原字节失配、字符串超长、线性解码错位、分支越界、函数序言被改，任一命中构建直接失败。
- **共享服务层**：`supermod/services.py` 统一收件箱（`news_row`/`news_tag`）、年度哨兵（`sentinel_*`）、预算写入（`budget_set`）与 `db_sync`；challenge 模块已迁移，nego 仍有 3 处私有调用点待迁。
- **当前状态**：全量 **195 项单测**通过（含 127 种模块组合构建、nego 独立构建器逐字节等价对照、安装器 PowerShell 中文路径演练）；默认双模块 `PCM26Super_P.pak`（`6746cd2e…80585d8`）多次构建一致；**实机 E2E 已通过**（`night_super`：经理模式仪表盘 + 个人模式多队续谈草稿恢复并落盘，0 新增 ASSERT）；本地单一发布包 `PCM26-Super-Mod-v0.1.0.zip` 已生成（`c1f5f764…`），**尚未发布 GitHub Release**。

### 实验性原生 GUI 页面 / 独立菜单入口 / 车手资料页扩展标签 / 子导航入口 / 续约谈判桌 / 自有持久化 / 谈判信誉与冷却 / 谈判状态行 / 关键属性与潜力 / 谈判账本与原生同步（native_ui v0.14.0，未发布）

- **独立新菜单入口**：覆写 `header_System.xml` 在系统栏新增第 6 个原生按钮 `PCM26_Entry`（click id 5），点击后以自定义 dialbox 常量 `0x7FFE` 投递原生 `DisplayDialBox`，由 `NewDialbox` 路由到本模块自己的 `PCM26NativePage.xml`；原版设置按钮（id 1 → dialbox 7）与设置页完全不受影响。
- **原生页面**：仍由原生 `BuildComponentFromFile` → `SetInterface(root, 879)` → `cOptionMenu` → `Create_Popup_Background` 构建，原版 5 标签页容器 `Window_Group` 以 `SetComponentVisualState` 隐藏，只展示本模块文案与原生默认 / 取消 / 保存按钮；v0.5.0 起页面自带原生按钮 `PCM26_PageButton`，经 `OptionMenu_OnClickId` 入口钩子切换「概览 ↔ 实现细节」两页文案。
- **车手资料页第 9 个原生标签（v0.3.0）**：在 `GeneratePageRiders` 注册完原版 8 个标签后用原生 `MultiRes_AddStrTab` 追加索引 8 的「PCM26」标签，内容面板为自建原生组件 `PCM26RiderTab.xml`；`TabRiders_OnSelectTab` 入口钩子拦截索引 8（先 `GetThis` 再 `GetData`，写 `data[10]=8` 后跳原函数收尾 `0x3B6069`）绕开 `index < 8` 断言，原版 0–7 走蹦床重放。标签按钮、面板显隐/材质与焦点全部由原版 `TabPanel` 负责。
- **动态数据 + 可点击按钮（v0.4.0 / v0.5.0）**：选中第 9 个标签时读 `data[0]` 车手 ID，调原版 `GetCyclistFullName`（`0x99270`）/`GetComputedAge`（`0x9B58E`）/`GetCyclistAgeAtBeginning`（`0x8A5A6`）/`GetCyclistNextSeasonTeam`（`0x8A174`）把「当前车手 · 年龄」「车手 ID」「年初年龄」「下赛季车队」填进面板，切车手/切回标签自动重绘；面板内嵌 4 个原版 `_Button0`，`TabRiders_OnClickId` 入口钩子按 id 分流：77 切换车手页/说明页、78 打开原版「提议」标签、79 返回原版「概览」标签、80 以 `DisplayDialBox` 直接弹出 PCM26 独立页。
- **生涯页子导航新入口（v0.6.0）**：覆写 `header-career-procyclist.xml`，在子导航栏「国家队」右侧声明第 6 个按钮 `PCM26_SubEntry`（复用原生 `header_SubMenuButton` 模板）；`PageHeader_BuildGameHeader` 钩子写入文案「PCM26 实验」并 `SetButtonBehavior(SystemBar, btn, 81)`，点击经 `MainMenuButtons_OnClickId` 以 `DisplayDialBox(GetCurrentPage(), 0x7FFE)` 打开 PCM26 独立页；所有生涯子页（生涯主页 / 设施 / 赞助商 / 财务 / 国家队）共享该入口。
- **工具台与更多字段（v0.7.0 / v0.8.0）**：独立页「工具台」动态信息——`DateYMD_GetCurrentYear`（EXT `1235`）+ `GetMySeasonTeamId`（ICALL `0x8AA91`）+ `RetrieveTeamName`（ICALL `0x211E3F`）显示「当前赛季：2030 年 · 我的车队：BMW - Memil - SKY」；v0.8.0 再加当前日期（EXT `1235/1236/1237`，`2030 年 9 月 5 日`）与车队余额（`BilanFinance_iGetCurrentBalance`，ICALL `0x2C8A19`，`3874825`），并新增 5 个跨页跳转按钮（生涯主页 / 设施 / 赞助商 / 财务 / 国家队，id 78–82 → `Gui_Post(GLOBAL[12357], 'DisplaySubPage', GLOBAL[12248/12263/12264/12268/12273])`）；非生涯上下文加 `if_ge(teamId,1)` 与 `GLOBAL[10972]==0` 守卫（显示「未进入生涯模式」/「—」，避免 `RetrieveTeamName` 崩溃）。车手面板 7 行，含「当前赛季」与「身高体重」（EXT `1182`/`1183`）；合同到期查库链仍未打通，未显示。
- **多人头部入口（v0.8.0）**：新增 `header-multiplayer.xml` 覆写，在 `Submenus` 后声明同款 `PCM26_SubEntry` 子导航按钮，与生涯页共用 `PageHeader_BuildGameHeader` 钩子（多人游戏页可见「PCM26 实验」；按用户要求未继续回归多人/锦标赛页交互）。
- **续约谈判桌（v0.9.0）**：覆写合同面板 XML 在 `DiscussContract_Group` 内加原生按钮「PCM26 还价」（`SetButtonBehavior(root, btn, 82)`）；点击经 `TabRiders_ContractPanel_OnClickId` 钩子读 `data[0]` 车手，初始化私有 env（`ask=EXT 990 GameManager_GetCyclistWageDemand` 实测 16500、`tries=EXT 802 GetCyclistContractPatienceCount` 实测 3、`floor=ask−4·step`、`wage=ask`、`years=2`、`role=4`）后弹出独立页（mode 2）：标题「PCM26 续约谈判」，显示车手/对方要价/诚意回合/我方报价+年限+角色+综合加成/对方回应；按钮 `提交报价 / 工资- / 工资+ / 年限-1 / 年限+1 / 换角色`。规则：步长按要价分档（5000/2000/1000/500/100），角色≤3 或年限≤2 各 `+step`、角色≥5 或年限≥4 各 `−step`；提交时 `wage+bonus ≥ ask` 即成交，否则扣 1 回合诚意并让对方让一步 `ask=max(ask−step,floor)`，诚意归零谈崩；成交后再改条件自动作废。页面美化：标题下加分隔线、回应行 `bold_14` + `LightYellow Dark`。当前为**只读 + 会话内状态机**（看条件/还价时不写 DB），成交后主按钮变「签约落盘」（v0.9.1）。
- **落盘签约（v0.9.1）**：成交后点「签约落盘」→ `Join_iFind(Join(GLOBAL[10974],0xA01),1,rider)` 找既有报价行（未命中返回 -1，按 `>=1` 判命中），无则 `AcquireOfferId(rider)`（ICALL `0x3A5BEC`）在 `0xAFF` 建行 → `Join_iSet` 写 `0xA04` 工资 / `0xA05` 年限 / `0xA0D` 角色 / `0xA08` 日期（`EXT 1234`）→ `Contract_SetOfferStatus(offerId,5)`→`(4)`（原生 `SignContract` + `TransferValidation`）→ `EXT 177` 同步；成功 `state=3/msg=4` 并锁定调参。退出重载后原版合同面板显示「我们已经签订了下赛季的合同。」（16500 / 2 年 / 重要车手 / 到期 2032）。修复 v0.9.0 `emit_compute_bonus` 同名标签覆盖导致提交分支被跳过的缺陷，新增同名标签防回归单测。
- **重复签约拦截（v0.9.2 / P0）**：再点「PCM26 还价」时先 `Join_iFind(Join(GLOBAL[10974],0xA01),1,rider)` 查报价行，若 `offerId>=1` 且 `Join_iGet(Join(DB,0xA03),1,offerId)==4`（已签约），把按钮文案改成「该车手已签约」并直接返回，拒绝再开谈判桌 / 二次 `SignContract`；对未签约车手打开时还原按钮文案。v0.10.0 会话内实机回归通过（先签约落盘、退出提议面板、再点「PCM26 还价」→ 按钮变「该车手已签约」、未弹谈判桌）。
- **自有持久化 + 日推进事件钩子（v0.10.0）**：借 `GAM_procyclist_data`（表 `0xCBFF` / 键列 `0xCB01` / 值列 `0xCB02`）做键值存储，键统一 `PCM26_` 前缀；首个字段 `PCM26_dayturn_count`（已登记）。工具台/谈判桌显示 `PCM26 持久化:日推进 N`，工具台加「计数 +1」自检按钮（id 83）；新增第 14 个钩子 `day_turn_persist` 挂 `System_CM5_OnDayTurn`（`0x21AF24`，`EXT 915` 之后 / `SaveDatabase` 之前）每次日推进 +1。实机读→写→退出→重载读回闭环通过（0 → 1 → 退出重载 1 → 2）。
- **谈判信誉与冷却（v0.11.0 / 机制①）**：谈崩 → 球队信誉 `PCM26_nego_rep` −1（钳制 −3..+3）+ 该车手冷却 `PCM26_nego_cd_<riderId> = DateYMD_AddDay(今日, 21)`；签约落盘成功 → 信誉 +1；开桌入口读冷却到期日，未到期 → 按钮静态文案「谈判冷却中」且不开桌；开桌时按信誉修正诚意回合（`clamp(tries + clamp(rep,-2,2), 1, 5)`）；持久化行追加「· 谈判信誉 N」。实机通过：谈崩→信誉 −1/冷却→重载读回→按钮「谈判冷却中」不弹桌→新车手诚意 3→2→签约→信誉 0。
- **车手标签第 8 行「谈判状态」（v0.12.0）**：车手资料页 PCM26 标签读本车手冷却到期日与球队信誉，显示 `谈判状态：可谈判` / `冷却中 · 至 2030-9-26` + ` · 信誉 N`（日期用 `DateYMD_GetYear/Month/Day` 解码进 Caption；无 DB 显示「—」）；实机通过（可谈判·信誉0 → 谈崩 → 冷却中·至 2030-9-26·信誉 -1 → 换车手 可谈判·信誉 -1）。
- **车手标签第 9 行「关键属性 + 潜力」（v0.13.0）**：`Join_iGet` 读 `DYN_cyclist` 五维（0xB22/0xB25/0xB2E/0xB34/0xB43）+ `Join_fGet` 读潜力（0xBA1 浮点，`ftoi` 截断）；实机 Bévort `85/73/85/83/80/潜4`、Borgo `85/77/82/82/84/潜4` 与离线存档逐值一致（U23 看板数据读取半壁已验证，枚举待解）。
- **谈判账本 + 原生报价行同步（v0.14.0）**：成交/谈崩累计（`PCM26_nego_deals` / `PCM26_nego_busts`）+ 每车手关系（`PCM26_rel_<riderId>`，成交 +1 / 谈崩 −1，钳 −3..+3），开桌诚意修正改为 `rep + rel`；提交报价时确保 `0xAFF` 报价行存在并让原生 `0xA0C iPatienceTries` 读旧值 +1 写回（同 `OnPropose`），对方接受写 `0xA03=5` / 谈崩写 `0xA03=8` 并 `EXT 177` 同步——原版提议面板随之显示「下赛季之前，我不想再与你讨论签约事宜。」；持久化行增「成交 D · 谈崩 B」，车手标签第 8 行增「关系 N」。实机验证：谈崩 → 信誉 -1/关系 -1/谈崩 1 → 换车手开桌诚意 2 回合 → 接受并签约落盘 → 信誉 0/成交 1 → 退出重载读数保留。
- 共 **14 个 `wrap` 钩子（37953B）**、6 份 XML（`PCM26NativePage.xml` / `PCM26RiderTab.xml` / `header-career-procyclist.xml` / `header-multiplayer.xml` / `header_System.xml` / `sp_career_world_riders_contract.xml`），不改 DLL（仅在点击「签约落盘」、谈崩/签约写信誉、持久化写时按原生链路写 `0xAFF` 报价行 / `GAM_procyclist_data` 自有键），默认构建与 `--module all` 均不含该实验模块；最终实验包 sha256 `89caefff…be2d5`。
- 仅在 `--module native_ui` 显式启用时装入单包 `PCM26Super_P.pak`；Build 27476508 实机确认：独立入口可打开 / 取消 / 重复打开、原版设置页照常；车手资料页出现第 9 个「PCM26」标签、7 行动态字段与 4 个按钮联动正常、独立页工具台动态信息（赛季/车队/日期/余额）与 5 个跨页跳转、切页正常；生涯页与多人页子导航出现「PCM26 实验」；合同面板「PCM26 还价」可打开谈判桌，还价/还价失败再还价/成交/成交作废/综合加成重算逐项通过，取消后工具台无回归；切车手与切子页重建后不重复且按钮仍可用、生涯流程全程无 `Crash CyaScript`；存档与 `~mods` 按 SHA-256 完整还原。详见 [`native-ui/README.md`](native-ui/README.md)。

---

## 汉化 v0.8.7-preview

Steam 更新后中文变成问号，请退出游戏，完整解压新版安装包并运行 `Repair.cmd`。首次安装请运行 `Install.cmd`。在游戏中选择 Dansk。详见[发布说明](docs/RELEASE_NOTES.md)。

## 派蒙助手 v2.1 更新（2026-12-06）

这一版主要解决「换电脑能不能用」和「出问题能不能查」：

| 改进 | 内容 | 状态 |
| --- | --- | --- |
| **存档路径自动检测** | 所有工具统一走 `tools/pcm26_paths.py`：扫描 `%APPDATA%\Pro Cycling Manager 2026\Cloud\*`，自动选「最新 Career 存档」所在账号目录；换电脑/换 Steam 账号不再失效，也支持 `PCM26_CLOUD_DIR` / `PCM26_SAVE` 环境变量覆盖 | 稳定 |
| **启动器更新检查** | 启动 1 秒后后台读取 GitHub 上的 `paimon-assistant/version.json`，发现新版本在右上角显示下载按钮；右上角「检查更新」可手动检查，断网不打扰 | 稳定 |
| **GUI 错误日志** | 所有工具（启动器/悬浮窗/编辑器/助手）的异常统一写入 `build/gui_error.log`（1MB 轮转），线程与 Tk 回调异常也会记录 | 稳定 |
| **内嵌 Python 运行时** | 助手包内置 `runtime/`（Python 3.12 + Pillow + openpyxl，约 56MB），玩家**不用再装 Python**；启动器优先用 `.venv`，没有就用 `runtime/` | 稳定 |
| **工具全量同步** | `paimon-assistant/tools/` 补齐全部 69 个工具脚本，与仓库 `tools/` 一致 | 已同步 |
| **v2.2 修复** | 启动器立绘/图标查找兼容 `tools/assets` 与 `assets` 两种目录，打包后不再回退到代码画的备用图 | 稳定 |
| **v2.3 体验优化** | 启动器：钱包秒读、游戏运行不再弹窗阻塞（自动跳过结算）、右上角「结算/打开日志/关于」 | 稳定 |
| **v2.4 修正** | 删除个人模式 HUD 的「名次」显示——游戏内本来就没有实时名次（冲线才看得到），移除避免误导 | 稳定 |
| **v2.5 排障** | 启动器新增「环境自检」：存档/游戏目录/汉化补丁/运行时/日志一键体检并生成报告；同时检查汉化补丁最新版本 | 稳定 |
| **v2.6 HUD 增强** | 个人模式悬浮窗：暂停/退出比赛自动隐藏、坡度估算（爬坡/下坡提示）、近 120 秒实时功率曲线 | 稳定 |
| **v2.7 真实坡度** | HUD 坡度改为 OCR 读取游戏显示的真实坡度（0.7s 一次，自动定位面板区域），估算兜底；无比赛自动暂停 OCR | 稳定 |
| **v2.8 个性化** | HUD 设置面板（Ctrl+Alt+D/⚙）：体重/心率/告警阈值/功能开关；简洁模式；体力告警音；冲线自动截图 | 稳定 |
| **v2.9 内存剖面坡度** | 解出 1132 个 .cds 舞台剖面；比赛中后台定位内存剖面数组，20m 窗口算坡度（零延迟），陡坡段误差 1~2% | 稳定 |
| **v2.10 体力坡度预测** | 拟合体力消耗模型，按前方剖面坡度模拟到坡顶，显示「坡顶约 X%」 | 稳定 |
| **v2.11 赛后采访** | 剧情层：采访选项影响人气/车队关系，并给下一场内存加成（体力 +3% 等） | 稳定 |

---

## 最新更新（2026-12-04）

本轮更新集中在**经理模式**与**比赛中实时辅助**，全部在实机 3D 比赛中跑过：

| 模块 | 内容 | 状态 |
| --- | --- | --- |
| 经理模式派蒙助手 **v4** | 置顶可滚动小窗：战术建议 / 对手分析 / 首发推荐 / 状态预警 / 阵容缺口 / 重点赛事 / 派蒙挑战 / 赛程 / 合同 / 潜力 / 财务；设置里可调缩放/透明度/板块开关；详细窗口含车队雷达图、转会估值、续约建议 | 稳定 |
| **实事实时战术面板** | 3D 比赛内悬浮窗：全场车手实时排名（服务端车手数组）、集团识别、与领先集团差距（米/秒）、剩余距离（spline 总长）、赛段地形、最后 3km/山地/体力告警 | 稳定（见限制） |
| **AI 驾驶（实验）** | 逆向出比赛中车手指令与按键通道：`P` 暂停、`Ctrl+小键盘 1-9` 选人、`Q/W/T/R` 下指令、`小键盘 8/5` 调发力；尝试了内存写入与按键闭环两种方案 | 实验性，不稳定 |
| 启动器新增按钮 | 第三行新增 `实时战术`（3D 比赛内悬浮窗）与 `AI驾驶`（比赛中自动下指令的控制台程序） | 稳定/实验 |
| 发布包滚动更新 | `PCM26_Paimon_Assistant_v1.4 → v2.0` 共 12 个包（含 exe、tools、config、experimental） | 已同步 |

> 说明：`AI驾驶` 目前只做到了「按键通道验证 + 简单闭环原型」，实机跟车/追击效果不稳定，**不保证赢比赛**。内存改写指令字段会被游戏每帧覆盖（实测），已放弃该路线。详见 [paimon-assistant/README.md](paimon-assistant/README.md)。

---

## 特性（汉化）

- **界面与新闻全中文**：菜单、设置、车队/车手信息、比赛 HUD、新闻、教程、锦标赛名称。
- **保留必须原样的文本**：格式模板（`\ \`）、赛事等级代码（`CWT GT`、`2.2U23`）、键位（`Ctrl + PgUp`）、单位（`Mb`、`ms`）等 125 条保持英文，避免游戏逻辑解析出错。
- **字体覆盖**：DLL 字形映射补丁 + 覆盖式 pak，不修改原版 pak。
- **安全安装**：自动备份原版 DLL 到 `PCM26-ZH-Backup-27476508`，安装前校验游戏版本与文件哈希，版本不匹配会拒绝执行。
- **可回滚**：卸载/恢复/中断恢复都有独立入口，不触碰存档。

---

## 玩家安装（汉化）

1. 从 [Releases](https://github.com/Aprilfade/pcm2026-zh/releases) 下载 `PCM26-ZH-v0.8.7-preview.zip`（**不要**下载 Source code ZIP），完整解压到独立目录。
2. **完全退出游戏**（Steam 可以开着）。
3. 双击 **`Install.cmd`**：自动发现 Steam 游戏目录时确认；否则手动选到游戏根目录（含 `PCM` 的那一层）。
4. 启动游戏 → 设置 → 游戏玩法 → 语言 → 选择 **Dansk（丹麦语）**。
5. 返回主菜单，界面应变为中文；没有变化就重启游戏。
6. 双击 **`Check.cmd`** 可核对安装文件。

详细版见包内 `使用说明.txt` 与 [docs/INSTALL.md](docs/INSTALL.md)。

### 卸载 / 修复

| 场景 | 操作 |
| --- | --- |
| 正常卸载 | 双击 `Uninstall.cmd`，恢复官方原版 DLL |
| Steam 更新后中文变问号 | 双击 `Repair.cmd` |
| 安装中途报错/断电 | 先双击 `Recover.cmd`，必要时 `Uninstall.cmd` |
| 想重装汉化 | 重新双击 `Install.cmd` |

> 游戏更新会覆盖补丁 DLL。版本不匹配时安装器会拒绝，等待对应 Build 的适配版。
> 旧版 DLL 不要复制回新版游戏。

---

## 派蒙助手（可选，非汉化必需）

`paimon-assistant/` 是独立功能包，不参与汉化安装。双击 `PCM26PaimonLauncher.exe`（派蒙图标）使用。

> 助手包已内置 Python 运行时（`runtime/`），**不需要自己安装 Python**；存档路径自动检测；出错看 `build/gui_error.log`。

### 模块一览

| 模块 | 说明 |
| --- | --- |
| **派蒙启动器** | 一键启动游戏、状态恢复、钱包奖励、战报历史、个人主页、赛前检查 |
| **个人模式赛事助手** | 比赛内悬浮窗：速度 / 功率 / W/kg / **坡度（游戏真实值，OCR 读取）** / 心率 / 体力 / 体力预测 / **实时功率曲线** / 挑战进度 / 派蒙解说；暂停/退出自动隐藏；`F9` 隐藏 |
| **战报系统** | 比赛结束自动生成战报 + 功率-时间曲线（5s/30s/1m/5m/20m/40m 最佳平均 W/kg） |
| **经理模式助手 v4** | 经理模式悬浮窗（战术/对手/首发/预警/缺口/重点赛事/挑战/合同/潜力/财务），`F10` 隐藏；设置里调板块 |
| **实事实时战术面板** | 经理模式 3D 比赛内：全场排名/集团/差距/剩余距离/地形/冲刺与进攻提示；`F11` 隐藏 |
| **数据表编辑器** | 通用 CDB 浏览/编辑：任意表、分页、排序、车队筛选、车队统计、批量缩放、双击改单元格 |
| **车手编辑器** | 车手属性/上限/潜力/出生日期/车队/合同（月薪/起止年），批量修改，Excel 导入导出 |
| **个人模式调校** | 成长速度、属性成长、疲劳影响、比赛难度、当前经验（一键预设/恢复原版） |
| **内容增强** | 比赛奖金倍率、赞助预算倍率、赛事声望倍率、合同报价有效期（一键恢复） |
| 属性直接写入 | 带备份/恢复，属性上限 90（超过 99 会被游戏回退，实测 255 → 50 甚至崩溃） |
| 实验性 DLL 补丁 | 速度倍率 / 功率倍率 / 合同年限，默认关闭，见 `experimental/` |

### 快捷键

| 窗口 | 快捷键 |
| --- | --- |
| 个人模式赛事助手 | `F9` 显示/隐藏 |
| 经理模式助手 | `F10` 显示/隐藏 |
| 实事实时战术面板 | `F11` 显示/隐藏 |

### 注意

- 写存档/数据库前**先退出游戏**；所有写入自动备份（`.bak-*`）。
- 属性值请限制在 1~99（比赛内 90 即上限，再高会被回退）。
- 助手读取 `Career_*.cdb` 存档（自动读最新），经理助手与实时战术面板**只读不写**。
- `AI驾驶` 为实验功能：需要游戏窗口可切前台，会模拟按键（`P`/`Ctrl+小键盘`/`Q`/`W`/`T`/`R`/`小键盘 8/5`），不保证稳定，请自行评估风险。
- 仅用于单机模式便利性辅助，请勿用于联机/竞技作弊。

完整说明与目录结构：[paimon-assistant/README.md](paimon-assistant/README.md)

---

## 存档与游戏性研究（可选）

`tools/` 里除汉化构建外，还有一批对 CDB 存档/内存逆向得到的工具。**原则：只写 `.cdb`，绝不改 `.cdi` / `.bkp`**，写前自动备份。

**存档通用**
- `cdb.py` / `extract.py` / `rewrite_riders.py`：CDB 容器、表、字段读写
- `append_row.py`、`trim_table.py`、`truncate_table.py`、`edit_save.py`：加行、删行、改值
- `basedb.py`：世界数据库（OfficialRelease.cdb）按真实列宽读取（u8/u16/u32 混合）

**车队 / 车手 / 合同**
- `buff_team.py`、`add_chinese_riders.py`、`lock_age.py`、`rename_sponsor.py`
- `extend_contracts.py`、`add_rider_contracts.py`、`contract_stats.py`
- 派蒙助手版本：`pcm2026_dbedit.py`（通用编辑器）、`pcm2026_editor.py`（车手编辑 + Excel）
- `docs/HANDOFF_RIDERS.md`：一次车手批量改造的完整记录

**比赛中数据（内存只读）**
- `pcm2026_race_hud.py`：个人模式赛事悬浮窗（功率/体力/战报）
- `pcm2026_manager_race.py`：经理模式实时战术面板（全场排名/集团/剩余距离）
- `pcm2026_manager_assist.py`：经理模式助手（战术/对手/首发/挑战）
- 数据来源：`GameCyclingDLL_Master.dll` 内的比赛对象与车手对象（车手 ID、距离、速度、功率、体力）

**国家队**
- 建队规则：开档时 `STA_country` 世锦赛名额 > 0 的国家各生成一支；`tools/patch_china_slots.py`
- 邀请规则：每年 1/30 邀请**车队中能力最高车手所属国家**的国家队；`tools/set_national_invite.py`
- 完整证据与用法：[docs/NATIONAL_TEAMS.md](docs/NATIONAL_TEAMS.md)

**赛季挑战（元游戏，v1）**
- 每赛季 3 个挑战（易/中/难），完成发奖金、全失败扣款，奖金写入车队预算
- `tools/season_challenge.py`：`init`（建基线+抽挑战）/ `status`（看进度）/ `settle`（结算）
- 挑战池、判定用的数据表与使用流程：[docs/SEASON_CHALLENGES.md](docs/SEASON_CHALLENGES.md)

**个人模式合同（DLL 补丁，实验性）**
- 原版个人模式签约固定 1 年；补丁改为随机 1–5 年
- 原理、注入代码与风险：[docs/GAMEPLAY_CONTRACTS.md](docs/GAMEPLAY_CONTRACTS.md)

**比赛内 AI 驾驶（实验，按键版）**
- `pcm2026_ai_driver.py`：读取比赛状态 → 模拟按键下指令（进攻/领骑/保持/调发力）
- `pcm2026_ai_follow.py` / `pcm2026_ai_rt.py`：按邻近集团速度/差距的闭环控制原型
- `pcm2026_key_test.py`：按键通道验证（`P` 暂停、`Ctrl+小键盘` 选人、`Q/T/W` 生效）
- 已验证：按键注入有效；未解决：策略在真实体力与强对手下不稳定，不保证成绩

这些属于存档/二进制修改，游戏更新会失效，使用前请备份存档。

---

## 仓库结构

```
Install.ps1 / Launcher.ps1      安装器主体与入口分发
Install.cmd / Check.cmd         玩家入口（安装 / 校验）
Repair.cmd / Recover.cmd        更新修复 / 中断恢复
Uninstall.cmd                   卸载还原
New-Release.ps1                 生成发布 zip
使用说明.txt                     给普通玩家的步骤说明
resources.json                  游戏版本、文件哈希、补丁资源清单
translations/zh-CN.json         译文（5435 条，按英文原文 SHA256 校验）
tools/                          CDB 工具、pak 构建、字体图集、DLL 补丁、发布校验、派蒙助手
paimon-assistant/               派蒙助手独立功能包（exe + runtime + tools + config + experimental）
nego-mod/                       个人模式原生解约与合同谈判 VM Mod（v1.4.0）源码、安装/卸载脚本与发布打包
challenge-mod/                  经理模式原生赛季挑战 VM Mod（v2.0.0）源码、配置预设、离线模拟器与构建器
supermod/                       超级 Mod 融合框架（单一载体、模块注册表、统一资源分配器、模块适配器）
HANDOVER.md                     换账号/新会话交接文档（版本规则、测试要求、架构总纲、农场守护）
dist/                           本地构建的派蒙助手发布包 v1.0 ~ v2.1（gitignore，走 Releases）
tests/                          安装/卸载/回滚/恢复、VM 语义解释器、超级 Mod 装配测试
docs/                           安装、构建、适配、发布、国家队与游戏性研究；lanes/ 与两份研究摘要
```

仓库**不包含**游戏 DLL、数据库、纹理、字体文件、解压库或存档。

---

## 开发与构建

### 环境

- Python 3.12 x64（`requirements.txt`）
- 原版游戏与 `PCM/Content` 资源（仅构建机需要）
- Oodle 解压库（提取原版 pak 时需要）

### 构建发布包

```powershell
# 1) 生成 payload（DLL 补丁 + 中文字库 + 覆盖 pak）
.\.venv\Scripts\python.exe tools\build.py

# 2) 打包（含安装器、卸载器、使用说明）
powershell -NoProfile -ExecutionPolicy Bypass -File .\New-Release.ps1 `
    -Version v0.8.7-preview -PayloadPath build\payload
```

产物：`build/releases/PCM26-ZH-v0.8.7-preview.zip` 与 `.sha256`。

### 构建派蒙助手 exe

```powershell
# 用 PyInstaller 打包启动器（派蒙图标）
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --onefile --noconsole `
    --icon tools\assets\paimon.ico --name PCM26PaimonLauncher `
    --distpath dist --workpath build\pyi --specpath build\pyi tools\pcm2026_launcher_gui.py
```

发布包按 `paimon-assistant/` 目录结构压缩为 `dist/PCM26_Paimon_Assistant_v*.zip`。

### 验证

```powershell
# 全量单元测试（安装/卸载/回滚/恢复 + VM 语义解释器 + 超级 Mod 装配/注册表/组合矩阵，195 项）
PYTHONUTF8=1 .venv/Scripts/python.exe -X utf8 -m unittest discover -s tests

# 超级 Mod 单一包（默认 challenge + nego）
PYTHONUTF8=1 .venv/Scripts/python.exe -X utf8 supermod/build_super.py --out build/super-dist

# 可选：启用 opt-in 原型（config_tweak / skill_assist / training_assist）或全部五个模块
PYTHONUTF8=1 .venv/Scripts/python.exe -X utf8 supermod/build_super.py --out build/super-all-dist --module all

# 原有单元测试（安装、重复安装、卸载、回滚、中断恢复）
.\.venv\Scripts\python.exe -m unittest discover -s tests -v

# 发布包校验（zip 结构、脚本一致、pak 内容、非目标语言列、真实安装/卸载）
.\.venv\Scripts\python.exe tools\verify_release.py `
    build\releases\PCM26-ZH-v0.8.7-preview.zip `
    --original-dll <原版DLL路径> --assets <PCM/Content路径>
```

构建阶段会校验：占位符多重集一致、换行数一致、无 NUL / U+FFFD、译文状态合法。

### 适配新的游戏版本

Steam 更新后需要重新定位 DLL 字体补丁（指令编码会变），流程见 [docs/ADAPTING.md](docs/ADAPTING.md)：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Adapt.ps1 -GamePath "D:\Steam\...\Pro Cycling Manager 2026"
```

---

## 已知限制

- 汉化仅适配 **Build 27476508**；游戏更新后需要重新适配，不承诺自动兼容。
- 1440p / 4K 字体图集只做了离线字形校验，未在对应分辨率实际运行验证。
- 少量专有名词、品牌与代码保留英文。
- 游戏性修改（存档/DLL）属于实验性质，更新游戏会失效，且未覆盖所有存档场景。
- **实时战术面板的排名基于服务端车手数组**（约 117~122 人）；若突围集团不在该数组内，与真实领先者的差距可能被低估，请以游戏内集团时间差为准。
- **AI 驾驶为实验功能**：按键注入已验证有效，但策略在真实体力限制与强 AI 对手下不稳定，可能越骑越差；内存侧指令字段会被游戏每帧覆盖，无法直接改写。
- 派蒙助手读取的存档字段随游戏版本变化，换版本后部分功能可能需要重新适配。
- **原生解约与谈判 Mod**、**经理模式赛季挑战 Mod** 均锁定 **Build 27476508**；谈判窗口按钮标签使用原生通用词条（确定/是/否/取消），具体动作含义以窗口底部图例为准。
- **两个独立 VM Mod 包目前互斥**（同覆盖 `PCM.cxe`）；**超级 Mod 融合框架 v0.1** 已通过双模块（challenge + nego）离线装配与实机 E2E，并已离线验证 7 个模块 127 种组合，但单一发布包尚未发布 GitHub Release；5 个 opt-in 原型（`config_tweak` / `skill_assist` / `training_assist` / `rider_radar` / `rider_edit`）尚未实机验证；nego 仍有 3 处私有调用点未迁共享服务层。

---

## 授权与第三方

- 本项目原创工具代码采用 **MIT**（见 `LICENSE`）。
- 游戏资源、游戏文本及翻译涉及的原作品、第三方字体与依赖**不因 MIT 而改变授权**，见 [THIRD_PARTY.md](THIRD_PARTY.md)。
- 游戏 EULA 限制修改与再分发游戏组成部分；公开分发的风险与建议见 [docs/RIGHTS_REVIEW.md](docs/RIGHTS_REVIEW.md)。
- 本项目为非官方作品，与 Nacon / Cyanide 无关，不代表获得授权。

---

## 文档索引

| 文档 | 内容 |
| --- | --- |
| [paimon-assistant/README.md](paimon-assistant/README.md) | 派蒙助手功能、安装、目录与免责 |
| [HANDOVER.md](HANDOVER.md) | 换账号交接、版本/测试硬规则、架构总纲、农场守护 |
| [nego-mod/README.md](nego-mod/README.md) | 原生解约与合同谈判 Mod（v1.4.0）的完整规则、安装卸载、构建与许可说明 |
| [challenge-mod/README.md](challenge-mod/README.md) | 经理模式原生赛季挑战 Mod（v2.0.0）使用与配置 |
| [supermod/README.md](supermod/README.md) | 超级 Mod 融合框架设计、资源分配、钩子链与模块接入步骤 |
| [native-ui/README.md](native-ui/README.md) | 实验性原生 GUI 页面 / 独立菜单入口 / 车手资料页第 9 个原生标签 / 子导航第 6 项 / 续约谈判桌与落盘签约 / 防重复签约 / 自有持久化与日推进事件钩子 / 谈判信誉与冷却 / 谈判状态行 / 关键属性与潜力 / 谈判账本与原生同步（v0.14.0）：XML 模板、14 钩子实现、实机验证与限制 |
| [supermod/AUTHORING.md](supermod/AUTHORING.md) | 新模块作者指南（Module / ctx / 钩子 / 服务层 / 证据纪律 / 测试模板） |
| [supermod/RELEASE_NOTES.md](supermod/RELEASE_NOTES.md) | 超级 Mod v0.1.0 发布说明（未发布） |
| [supermod/CHANGELOG.md](supermod/CHANGELOG.md) | supermod 版本历史（v0.1.0，未发布） |
| [docs/SUPERMOD_ACCEPTANCE.md](docs/SUPERMOD_ACCEPTANCE.md) | 超级 Mod v0.1.0 验收矩阵与待办 |
| [docs/NATIVE_RESEARCH_DIGEST.md](docs/NATIVE_RESEARCH_DIGEST.md) | 原生机制研究总摘要（EXT 表、列号映射、坑与实机结论） |
| [docs/RESEARCH_DIGEST_ALL.md](docs/RESEARCH_DIGEST_ALL.md) | 全量静态研究精编 |
| [docs/INSTALL.md](docs/INSTALL.md) | 安装、卸载、恢复的完整步骤 |
| [docs/BUILD.md](docs/BUILD.md) | 从源码构建 |
| [docs/ADAPTING.md](docs/ADAPTING.md) | 游戏更新后的适配流程 |
| [docs/RELEASING.md](docs/RELEASING.md) | 生成安装包与发布 |
| [docs/VALIDATION.md](docs/VALIDATION.md) | 校验项与验证范围 |
| [docs/RIGHTS_REVIEW.md](docs/RIGHTS_REVIEW.md) | 公开发布风险核查 |
| [docs/NATIONAL_TEAMS.md](docs/NATIONAL_TEAMS.md) | 国家队建队与邀请规则（已实测） |
| [docs/GAMEPLAY_CONTRACTS.md](docs/GAMEPLAY_CONTRACTS.md) | 个人模式合同年限 DLL 补丁 |
| [docs/SEASON_CHALLENGES.md](docs/SEASON_CHALLENGES.md) | 季节挑战系统（赛季目标玩法） |
| [docs/HANDOFF_RIDERS.md](docs/HANDOFF_RIDERS.md) | 存档车手改造记录 |
| [docs/RACE_CRASH_NATIONAL_TEAM.md](docs/RACE_CRASH_NATIONAL_TEAM.md) | 一次国家队插入导致的 3D 崩溃分析 |
| [CHANGELOG.md](CHANGELOG.md) | 更新记录 |

---

## 仓库

- 本仓库：<https://github.com/Aprilfade/pcm2026-zh>
- 发布包：<https://github.com/Aprilfade/pcm2026-zh/releases>
- 上游：<https://github.com/huolianJiao/pcm2026-zh>

欢迎提交 Issue / PR；改动前请读 [CONTRIBUTING.md](CONTRIBUTING.md)。
