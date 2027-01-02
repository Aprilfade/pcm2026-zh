# 交接文档：PCM26 原生 GUI 扩展 / 自有机制（native_ui v0.9.1 → 下一步）

> 写于 2027-01-02 04:30（CST）。把这整份丢给下一个 WorkBuddy 即可。
> 仓库：`D:/Desktop/work/pcm2026-汉化`（git branch `main`，最新提交 `0270e038`，已 push 到 `Aprilfade/pcm2026-zh`）。
> 工作区：`C:/Users/ice/WorkBuddy/2027-01-01-21-13-23`。
> 上一版交接已归档为 `mod-dev/HANDOFF_PROMPT_20270101_archive.md`（提到 waika / skill 等更早任务，仍有参考价值）。
> 硬规则仍以根目录 `AGENTS.md`、`mod-dev/README.md`、`mod-dev/WORKFLOW.md` 为准。

## 0. 一句话状态

`supermod/modules/native_ui.py` 做到 **v0.9.1**：原生 GUI 独立入口/页面、车手页第 9 标签、生涯/多人子导航入口、工具台、续约谈判桌、**成交后一键落盘签约（已验证存档生效）**。
实机验证全部做完并已还原（29 个存档 + 180 个云存档文件 + `~mods` 按 SHA-256 回到基线）；游戏进程已退出，Steam 进程还在（别动它）。
**下一步是用户明确点名的方向：把「自有持久化 + 事件钩子」做起来，跑出我们自己的新机制（不是原生排列组合）。**

---

## 1. 红线（必须守）

- 不碰农场目录（`C:/Users/ice/Documents/Codex/2026-12-27/https-free-pirten-com-keys-https/`）、不碰 `~/.codex`、不碰用户自己的 Codex 桌面应用（`AppData/Local/OpenAI/Codex`）。
- **不发 release**；**不 `git add -A`**（只 add 明确改的文件；`mod-dev/`、`.workbuddy/` 等多为未跟踪/忽略）；提交后 `git push origin main` 可做（前几轮都是 commit + push，未发 release）。
- 不改 `translations/`；不靠修改存档/内存做验证；**允许**按既有流程做实机验证，但必须先备份存档与 `~mods`、测完按 SHA-256 还原，并如实记录现象（尤其断言与崩溃），测不了就写卡点，不许编。
- 目标版本固定 Steam Build **27476508**（`PCM26_shipping_1.12.0.706`）；`build/pcm_cxe_chk.bin` 是校验过 SHA-256 的样本（`3a5c8b49…f5c53648b`）。
- `nego-mod` / `challenge-mod` / `supermod` 互斥，`~mods` 里同一时间只放一个实验包。
- **必须用 Steam 启动游戏**：`"D:/Steam/steam.exe" -applaunch 3936530`；直启 exe 会因无云同步导致「载入游戏」列表为空。启动后主菜单要等 MyNacon 登录超时（约 2–3 分钟静止）才可点。
- 全程自己执行、**不要用 API key 跑别的 CLI**（用户已明确说过「不要用 API key 来跑，你自己来跑，全程你自己来」）；对用户报告只讲事实与证据，不糊弄。

---

## 2. 环境与工具链

| 项 | 说明 |
| --- | --- |
| 系统 | Windows x64 + git bash；命令走 Bash 工具 |
| `py -3.12` | 构建、单测、反汇编脚本（**没有 PIL**） |
| `py -3.10` | 实机驱动脚本（`rt_ui.py` / `hv.py`，依赖 PIL 截图） |
| 构建 | `py -3.12 supermod/build_super.py --module native_ui --out build/native-ui-dist --version 0.9.1` |
| 单测 | `py -3.12 -m unittest tests.test_native_ui`（6 项）；相关全量 `tests.test_nego_mod tests.test_challenge_mod tests.test_supermod tests.test_native_ui`（51 项，约 90s） |
| 栈深校验 | `py -3.12 build/verify_runtime/cfg_depth.py`（所有块 `problems=[]`、终深 0 才算过） |
| 反汇编 | `py -3.12 mod-dev/analysis/vm_disasm.py <start_hex> <end_hex> [--out f]`（CHK VM 偏移；`CODE_BASE=0xF1380`） |
| 外部函数表 | `.agents/skills/pcm26-evidence-manager/references/{external.jsonl,symbols.jsonl,names.txt}`（EXT 编号↔名字） |
| 游戏日志 | `C:/Users/ice/AppData/Roaming/Pro Cycling Manager 2026/Pro Cycling Manager 2026.log`（查 `ASSERT`、`Crash CyaScript`、`Invalid Key`） |
| 存档/云 | `C:/Users/ice/AppData/Roaming/Pro Cycling Manager 2026/Cloud/76561198399095160/`（`Career_2.*` 等 29 个文件） |
| `~mods` | `D:/Steam/steamapps/common/Pro Cycling Manager 2026/PCM/Content/Paks/~mods/`（基线：`PCM26Challenge_P.pak` + `PCMAssets_P.pak`） |
| 诊断脚本 | `C:/Users/ice/WorkBuddy/2027-01-01-21-13-23/ui_survey/`（`scan_calls.py`、`join_scan.py`、`str_ref2.py`、`evo_scan*.py` 等，只读扫描与断点探针写法参考） |

笔记与文档（都在仓库里，UTF-8）：
- `native-ui/README.md` —— 面向使用者的完整能力/构建/实机/限制说明（每版更新）
- `mod-dev/notes/native-ui/notes.md` —— 技术笔记，§1–§16（每版追加一节，**接手先读 §15、§16**）
- `mod-dev/notes/native-ui/stages.md` / `handoff.md` —— 阶段条目与交接摘要
- `README.md`（根）—— 项目总览，native_ui 段落随版本更新
- 工作日志：`C:/Users/ice/WorkBuddy/2027-01-01-21-13-23/.workbuddy/memory/2027-01-02.md`

---

## 3. 当前版本（v0.9.1）事实清单

- 发行包：`build/native-ui-dist/PCM26Super_P.pak`
  SHA-256 `1a9f70de6ca8b75673e220b6efde7a88aa7256979763eafa732e1a28167d87f4`；**13 个 `wrap` 钩子 / 19567B / 165 字符串槽 / 6 份 XML**；`appended_bytes=19567`。
- 6 份 XML（`supermod/assets/`，构建为 `pak_files()`）：
  `PCM26NativePage.xml`、`PCM26RiderTab.xml`、`header_System.xml`、`header-career-procyclist.xml`、`header-multiplayer.xml`、`sp_career_world_riders_contract.xml`。
- 能力史：v0.2.0 独立入口 → v0.3.0 车手页第 9 标签 → v0.4.0 动态字段+按钮 → v0.5.0 字段/按钮联动/独立页交互 → v0.6.0 生涯子导航第 6 项「PCM26 实验」→ v0.7.0 工具台动态信息（赛季/车队）+ 车手 7 行 → v0.8.0 日期/余额/5 个跨页跳转/多人头部入口 → v0.9.0 合同面板「PCM26 还价」+ 谈判桌 mode 2 → **v0.9.1 落盘签约**。
- 实机已验证（v0.9.1）：谈判桌成交后点「签约落盘」→ 退出游戏（自动存档，`Career_2.cdb` 8254457→8254733，+276B）→ 重启载入 → 原版合同面板显示 工资 16500 €/月、2 年、到期 31/12/2032、重要车手、反馈「我们已经签订了下赛季的合同。」、报价按钮灰掉、谈判进行中 0 车手；消息里出现「Bévort C.F. 已准备好签约」。
- 已知未修：已签约车手（status=4）再次点「PCM26 还价」目前不拦截，可能二次签约造重复合同（见 §6 P0）。

### 3.1 钩子位点（`native_ui.py` 顶部常量，均全码唯一）

| 块 | 位点 | 作用 | 返回/继续 |
| --- | --- | --- | --- |
| `sys_entry_component` | `0x3EA1CE` | `NewSystemHeader` 数组[5] = `PCM26_Entry` | 链尾原指令 |
| `sys_entry_behavior` | `0x3EA335` | `SetButtonBehavior(SystemBar, entry, 5)` | 链尾 |
| `menu_entry_click` | `0x3EA9AE` | 系统栏 click id 5 / 子导航 81 → `DisplayDialBox(GetCurrentPage(),0x7FFE)` | `RET_MENU_CLICK=0x3EAC92` |
| `dialbox_route` | `0x434AB8` | `NewDialbox` 拦 0x7FFE → 改走 `NewDialbox_OptionMenu(0)` | `RET_NEW_DIALBOX=0x4355A2` |
| `xml_choice` | `0x224183` | 路由标记=1 时压 `PCM26NativePage` 名 | `RET_XML_CHOICE=0x224188` |
| `fill_captions` | `0x2242A9` | 独立页标题/6 Caption 填充 + 绑定 6 按钮（工具台/细节/谈判桌三模式，`page_mode` 0/1/2） | `RET_TITLE_CAPTIONS=0x2242C5`（端点栈深 1） |
| `rider_add_tab` | `0x3B38EC` | `GeneratePageRiders` 追加第 9 个标签（`MultiRes_AddStrTab`，面板 `PCM26RiderTab`） | 链尾 |
| `rider_select_tab` | `0x3B5F0F` | `TabRiders_OnSelectTab` 拦截 index 8（`data[10]=8` 后跳收尾），按 `pcm26_rider_mode` 渲染车手页/说明页 | `RET_RIDER_SELECT=0x3B6069` |
| `rider_click` | `0x3B1DB4` | 车手页 click 77 翻模式 / 78 原版「提议」标签(7) / 79 概览(0) / 80 弹独立页 | `RET_RIDER_CLICK=0x3B1F77` |
| `page_click` | `0x225CE3` | `OptionMenu_OnClickId`：独立页 77 切页、78–82 跳子页、谈判桌全部逻辑（含签约落盘） | `RET_PAGE_CLICK=0x2262CF` |
| `header_submenu_entry` | `0x3F2D72` | `PageHeader_BuildGameHeader` 找 `PCM26_SubEntry` 写文案/绑 81 | 链尾 |
| `contract_nego_bind` | `0x3A2931` | `New_TabRiders_ContractPanel` 找 `PCM26_NegoButton` 绑 click 82 + 写文案 | 链尾 |
| `contract_nego_click` | `0x3A3664` | `TabRiders_ContractPanel_OnClickId` id 82：读 `data[0]` 车手 → 初始化 11 个 env → 弹 0x7FFE | `RET_CONTRACT_CLICK=0x3A38BB` |

- 常量：`OUR_DIALBOX_ID=0x7FFE`、`RIDER_TAB_INDEX=8`、`ENTRY_CLICK_ID=5`、`SUBMENU_CLICK_ID=81`、`NEGO_CLICK_ID=82`、`PAGE_CLICK_ID=77`、`RIDER_CLICK_ID=77/78/79/80`、`page_mode` 0=工具台 1=细节 2=谈判桌、`pcm26_rider_mode` 0/1。
- 谈判 env 键（`NEGO_ENV_KEYS`，11 个）：`pcm26_nego_{rider,ask,floor,wage,years,role,tries,step,state,msg,bonus}`；`state` 0 进行中 / 1 对方接受 / 2 谈崩 / 3 已签约；`msg` 0 待报价 / 1 被拒还价 / 2 接受 / 3 谈崩 / 4 已签约 / 5 写入失败。
- 谈判规则（`page_click` 内，整数 add/sub 无乘除）：`step` 按 ask 分档 ≥200000→5000 / ≥60000→2000 / ≥20000→1000 / ≥5000→500 / else 100；`floor=max(ask-4*step,0)`；`bonus`：role≤3 或 years≤2 各 `+step`、role≥5 或 years≥4 各 `-step`；提交 `wage+bonus ≥ ask` → 成交（state=1,msg=2），否则 tries-1、对方让一步 `ask=max(ask-step,floor)`、msg=1，tries==0 → 谈崩（state=2,msg=3）；成交后调参 → `reopen_if_accepted` 作废成交态（state=0,msg=0）。
- 关键 EXT / ICALL（`native_ui.py` 顶部都有命名常量，勿硬编码）：
  - EXT：371 ComponentFind、332 ReplaceLocalizationTag、344 SetComponentVisualState、490 Gui_Post、322 BuildComponentFromFile、366 GetData、482 GetThis、519/520 env、50 itoa、52 atoi、218 Join、235 Join_iFind、239 Join_iGet、246 Join_iSet、177 Database_SendSynchronization、990 GetCyclistWageDemand、802 GetCyclistContractPatienceCount、1234 DateYMD_GetCurrentDate、1235/1236/1237 年/月/日、1182/1183 Size/Weight；**不要用 801**（页面构建期调用会崩）。
  - ICALL：`0x1B3FD1` SetButtonBehavior、`0x224163` NewDialbox_OptionMenu、`0x43AD56` GetCurrentPage、`0x99270` GetCyclistFullName、`0x9B58E` GetComputedAge、`0x8A5A6` GetCyclistAgeAtBeginning、`0x8A174` GetCyclistNextSeasonTeam、`0x8AA91` GetMySeasonTeamId、`0x211E3F` RetrieveTeamName、`0x3A593E` Contract_SetOfferStatus、`0x3A5BEC` AcquireOfferId、`0x3A6CF4` GetContractRoleName、`0x2C8A19` BilanFinance_iGetCurrentBalance。
- 构建校验（`validate_*_xml`）：白名单标签/字体/颜色/精灵、必需 Name/Tag、**控件 Name 去重**、根标签名与模板名。

### 3.2 落盘签约的写库链（v0.9.1，`page_click` 的 `nego_sign` 分支）

1. `offerId = Join_iFind(Join(GLOBAL[10974], 0xA01), 1, rider)`：**未命中返回 -1，无 Join 返回 0，命中才是 ≥1**（判命中用 `if_ge(..., 1)`）。
2. 没有行则 `AcquireOfferId(rider)`（ICALL `0x3A5BEC`）：内部 `DB_AddRow(DB, 0xAFF, 1)` 建行并初始化 0xA01 车手 / 0xA02 车队 / 0xA03=6 / 0xA0C=0 / 0xA0D=42，末尾 `EXT 177` 同步。
3. `Join_iSet(Join(GLOBAL[10974], col), 1, offerId, value)` 写 4 列（与原生 `OnPropose` 0x3A3D0D 逐列一致）：
   - `0xA04` 工资 ← env `pcm26_nego_wage`
   - `0xA05` 年限 ← env `pcm26_nego_years`
   - `0xA0D` 角色 ← env `pcm26_nego_role`（**0xA0D 才是 iRole，0xA08 是 date_resolve**；旧文档曾写反，已改）
   - `0xA08` 日期 ← `EXT 1234 DateYMD_GetCurrentDate()`
4. `Contract_SetOfferStatus(offerId, 5)`（对方接受 → `GameManager_ContractOfferAcceptedByCyclist`）→ `Contract_SetOfferStatus(offerId, 4)`（`GameManager_SignContract(offerId)` + `TransferValidation(rider, team)`）。
5. `EXT 177 Database_SendSynchronization(GLOBAL[10974])`。
6. 成功 `state=3 / msg=4`；建行失败 `msg=5`。`state==3` 时 5 个调参按钮走 `guard_signed` 只重绘；主按钮文案三态「提交报价 / 签约落盘 / 已签约」。

状态语义（`Contract_SetOfferStatus` 0x3A593E 反汇编）：4=已签约（→SignContract）、5=对方接受（→ContractOfferAcceptedByCyclist）、6=新建默认、8=被拒；`0xA0D=42` 是 `Contract_HasProposed` 的「未报价」哨兵。`OnRefreshOfferStatus`（0x3A4C96）≈ 算出是否可接受 → SetOfferStatus(5)；玩家确认后 SetOfferStatus(4)。`0xAFF` 其余列：0xA01 车手、0xA02 车队、0xA03 状态、0xA0C 耐心。
源函数位点：`TabRiders_ContractPanel_OnPropose` 0x3A3D0D、`AcquireOfferId` 0x3A5BEC、`Contract_SetOfferStatus` 0x3A593E、`Contract_GetOfferStatus` 0x3A55E8、`Contract_HasProposed` 0x3A56D6、`OnSetRiderId` 0x3A2B90、`TabRiders_ContractPanel_OnClickId` 0x3A3644（收尾 0x3A38BB）。

### 3.3 VM 层踩过的坑（**必背，否则重蹈覆辙**）

- `0x0B frame(n)` 压的是**槽位引用**（做 `elem` 基址用），`0x02 val(n)` 才是**槽内数值**；把 `frame(n)` 直接给 EXT/ICALL 当整数参数 → `Net_CArgument` 报 `wrong type / Very bad type`，值退化成 0 → 日志 `Invalid Key value : 0 on join …`。**整数参数一律 `a.val(n)`**。
- `Join_iSet/Get/Find` 签名 `(join, 1, key, value)`；`Join_iFind` 未命中 **-1**（不是 0）。`Join_iSet` 外层返回值不表示写入成功，别拿它判成败。
- 同名标签覆盖：`Asm.label(name)` 后写覆盖前写；同块内多次展开含固定标签名的辅助函数，会让先展开的 jmp 全部指到后一份副本（v0.9.0 `emit_compute_bonus` 曾因此让提交分支整段跳过，v0.9.1 修复并加单测 `test_no_duplicate_asm_labels`）。**任何会展开多次的辅助函数，标签必须 `a.ulabel()` 生成**。
- `EXT 801 GetCyclistContractWishes` 在页面构建期调用 → `Crash CyaScript ... OptionMenu.cnc(23)`；弃用，步长/底线自算。
- 标题/文案有缺字形风险（`light_22` 下「桌」显示占位）：文案里少用生僻/异体；`set_text` 有字节上限（超了构建报 `字符串超长`，中文 3 字节/字，上限约 160B 量级）。
- `fill_captions` 末端必须把 `ReplaceLocalizationTag` 的返回值留栈（端点深度 1，交原版 0x2242C5 的 pop）。
- 非生涯上下文 `RetrieveTeamName` 会崩：必须 `if_ge(teamId,1)` + `GLOBAL[10972]==0` 守卫。
- `DisplaySubPage` 跳转：`Gui_Post(GLOBAL[12357], 'DisplaySubPage', GLOBAL[12248|12263|12264|12268|12273])`（生涯主页/设施/赞助商/财务/国家队，对应 PageManager 0/6/7/11/19）。
- 合同面板 `data[0]`=rider、`data[1]`=offerId（`Join_iFind` 结果）、`data[2]`=HasProposed、`data[4][1..3]`=当前工资/年限/角色、`data[12]`=TabPanel；`TabRiders_OnSelectTab` 里 `data[10]`=当前标签索引（写 8 绕过 `index<8` 断言）。`OptionMenu_OnClickId` 帧 `header_arg=8`，slot 0..7 可用（`pclick` 用 slot1=this、slot3=临时）。
- 原生 UI 里「动态 `BuildComponentFromFile('header_SubMenuButton')`」克隆的按钮**不可命中**，必须在 XML 里声明 `<Widget WidgetName="header_SubMenuButton" Name="…">` 才生效。
- 实机温和断言（不阻断）：`TransferValidation : can't validate a transfer of a not Available cyclist (Id : 15270)` 是 `SignContract` 无条件调用自带；`COMPLETED ACHIEVEMENT CAR_SIGNCONTRACT` 出现即 SignContract 跑到了。日志里 `GetCyclistNewContractNextYear _iCyclistId=10120 signed iNewContractsCount=2` 曾出现过（与本次 15270 无关，怀疑旧存档数据；但**重修同一车手可能造重复合同**，见 §6 P0）。
- 游戏退出时会自动存档（点右上电源→确定→退出）；强杀进程**不会**存档。要验证持久化必须走正常退出再重启载入。

---

## 4. 构建与离线测试命令

```bash
cd "D:/Desktop/work/pcm2026-汉化"
py -3.12 supermod/build_super.py --module native_ui --out build/native-ui-dist --version 0.9.1   # 出包+manifest
sha256sum build/native-ui-dist/PCM26Super_P.pak
py -3.12 -m unittest tests.test_native_ui                                     # 6 项
py -3.12 -m unittest tests.test_nego_mod tests.test_challenge_mod tests.test_supermod tests.test_native_ui  # 51 项
py -3.12 build/verify_runtime/cfg_depth.py                                     # 各块 problems=[]
```

`tests/test_native_ui.py` 已覆盖：13 个钩子窗口唯一性、6 份 XML 正/负例、`pak_files()` 与 manifest 对齐、每块栈深（`_depths`/`_cfg_check`）、EXT/ICALL 序列与计数、字符串槽字面量、**仅 `page_click` 允许写调用 `{246,177}`**、同名标签去重回测。改 `native_ui.py` 后同步改断言是常态。

---

## 5. 实机验证 SOP（v0.9.1 实测有效的步骤）

目录模板：新建 `build/verify_runtime/<tag>/`，从 `nego_v091_20270102/` 拷 `rt_backup.py`、`rt_ui.py`、`hv.py`（`hv.py` 用 py3.10 或 `rt_ui.py` 均可，`rt_ui.py` 带窗口聚焦 guard 更稳）。

```bash
cd "D:/Desktop/work/pcm2026-汉化/build/verify_runtime/nego_v091_20270102"
py -3.12 rt_backup.py baseline      # 应输出 cloud diff=0、saves diff=[]、mods=基线两包
py -3.12 rt_backup.py backup        # 备份 29 个存档 + 装实验包（断言基线干净，不能跑第二次）
```
启动与操作（**点击必须用 `py -3.10 rt_ui.py click x y [wait]` / `shot name`，3.12 没 PIL**）：
1. `"D:/Steam/steam.exe" -applaunch 3936530` → 等 ~150s → `py -3.10 rt_ui.py shot m1` 看到主菜单。
2. 载入上次存档 `click 960 402` → 等 3s → `click 1230 560` → 等 25s+。
3. 车手页：点顶栏地球图标 `click 330 47`（等 2s）；左侧已选中 Bévort 15270（不是就点左侧 `128 309`）。
4. `click 1696 384`（第 9 个「PCM26」标签）→ `click 720 746`（面板「打开提议标签」）。
5. 合同面板：`click 1098 915`（「PCM26 还价」按钮）→ 谈判桌弹出。
6. 谈判桌：主按钮（提交报价/签约落盘）`click 533 450`；调参按钮行在 y≈497（工资- 402..570、工资+ 590..750、年限-1 790..930、年限+1 950..1090、换角色 1110..1270，以实际截图为准）；对话框「取消」`click 1240 816`。
7. 退出游戏：`click 1888 16`（右上电源）→ `click 1199 529`（确定）；**若对话框不响应点击就发 Enter：`py -3.10 rt_ui.py key 13 2`**。退出时游戏自动存档（`Career_2.cdb/cdi` 更新）。
8. 验证持久化：重新 `-applaunch` 载入 → 再走 3–5 → `shot`；查日志断言；`py -3.12 rt_backup.py status` 看哪些存档变了。
9. 收尾：`py -3.12 rt_backup.py restore` → `py -3.12 rt_backup.py baseline`（必须 saves diff=[]、cloud diff=0、mods 回到 `PCM26Challenge_P.pak`+`PCMAssets_P.pak`）。
10. 游戏若残留进程：`taskkill //F //IM "PCM-Win64-Shipping.exe"`。

注意：实机目录里已有带 `.bak` 的备份与 `saves.json`，**同一目录不要重复 backup**；下一轮新建目录并拷三个脚本（`rt_backup.py` 里 `PREV = HERE.parent / "native_menu_20270101"` 是核对基线用，别动）。
截图证据命名惯例见 `nego_v091_20270102/`：`q1_nego.png`（谈判桌）、`q2_submit.png`（接受）、`q3_sign.png`（已签约）、`s6_contract.png`（退出重载后合同面板）；`hv.py`/`rt_ui.py` 产出 `*_v.jpg` / `*_small.png` 缩略。

---

## 6. 下一步待办（按优先级）

### P0 加固（小、建议先做）
- **拦重复签约**：`contract_nego_click`（id 82 入口）或 `contract_nego_bind` 里先 `Join_iFind(Join(GLOBAL[10974],0xA01),1,rider)`，若 `offerId≥1` 且 `Join_iGet(Join(GLOBAL[10974],0xA03),1,offerId)==4`：提示「该车手已签约」并拒绝再开谈判桌（否则可二次 SignContract 造重复合同；日志曾见 `GetCyclistNewContractNextYear … count=2` 断言）。

### P1 用户点名的方向：自有持久化 + 事件钩子 → 自有新机制
- **自有持久化**（必须先做通）：借游戏会自己写盘的表存自定义数值，候选 `GAM_*` 设置/全局统计类表（先用 `DB_GetNumRows`/`Join_iGet` 之类只读探明表 id 与可用列；避开 AI 扫描/清理表）。规矩：字段登记（表 id/列 id/含义）、只存小整数/位图、按 riderId 或单键、写后 `EXT 177`。实验顺序：读→写→退出重载→读回（同 SOP）。拿到后可用于：谈判冷却、信誉、承诺、青训评分等跨会话状态。
- **事件钩子**：在「日/月推进、开季、训练结算、转会窗、球探回合」等原生函数入口挂 `wrap` 钩子（先只读触发，再写状态）。找函数的方法：`mod-dev/analysis/vm_disasm.py` + `funcs.tsv`/`symbols.jsonl` + 字符串/调用点扫描（参考 `ui_survey/` 里的 `scan_calls.py`、`join_scan.py`、`str_ref2.py` 写法）；挂点必须全码唯一（`test_hook_expectations_unique` 模式）。
- **第一个组合机制建议二选一**（用户已听我提过，等他定）：
  1. **谈判信誉 / 冷却**：谈崩进冷却（天数由日推进钩子递减）、爽约/反悔扣信誉、信誉影响 `ask` 折扣；状态存自有持久化；与现有谈判桌天然衔接（ask 初值 × 信誉系数）。
  2. **青训 U23 看板**：独立页看板 + 一键训练重点（原生 `865` 类 setter），月度成长结算由事件钩子驱动。
- 开工前先写 `mod-dev/notes/native-ui/notes.md` 新 §17 记录本轮依据与设计，小步构建 + 单测 + 实机。

### P2 其他候选（旧列表，未做）
- 合同到期行：找 `TabRiders_TopPanel` 真正被投递 `SetRiderId` 的入口/组件（或原生读 caption 文本 API）再补车手面板第 8 行。
- 工具台加第 6 个跳转（转会/车手搜索/训练营；`NewSubPage` 表候选槽位 12262/12272/12266）。
- 给自建面板注册独立脚本类，让原版按名路由 `OnSetRiderId` 等消息（验证新增函数头能否按名解析）。
- `header-default` 未单独加子导航按钮（只在系统栏有 `PCM26_Entry`）。
- 多人/锦标赛页交互（用户说不用管，勿主动做）。

---

## 7. 接手第一小时建议

1. `git log --oneline -6` 看 `0270e038`（v0.9.1）、`9babe1dd`（v0.9.0）、`3de519a4`（v0.8.0）的 diff；读 `native-ui/README.md` 的 E 节与「已知限制」、`mod-dev/notes/native-ui/notes.md` §15–§16。
2. `py -3.12 -m unittest tests.test_native_ui`（应 6 项 OK）+ `py -3.12 build/verify_runtime/cfg_depth.py`（全块 problems=[]）确认环境可复现。
3. 做 P0「拦重复签约」（改 `contract_nego_*` + 单测 + 实机可选回归）；同时开始 P1 的**自有持久化只读探表**（反汇编/找一张会写盘的小表）。
4. 每轮结束照旧：构建 → 单测 → cfg_depth → 实机（备份/截图/还原）→ 更新 `native-ui/README.md`、根 README、notes/stages/handoff、工作日志 → `git add` 明确文件 → commit → push（不发 release）。

## 8. 交接时现场状态（已确认）

- 游戏进程：已退出；Steam 进程：仍在运行（用户可能还在用，别杀）。
- `~mods`：已还原为 `PCM26Challenge_P.pak`（`C8A59BB4…30593EB`）+ `PCMAssets_P.pak`（`57DD3EF7…68EB43B`）。
- 存档：29 个 `Career_?.{cdb,cdi,bkp}` 全部回到基线 SHA-256；云存档 180 文件与基线一致。
- `build/native-ui-dist/` 当前内容是 v0.9.1 包（`1a9f70de…d1570cb`）。
- 未提交的旧改动仍在工作区（`.gitignore`、`nego-mod/build_nego_mod.py`、`supermod/README.md`、`supermod/build_super.py`、`supermod/modules/nego.py`、`tests/test_nego_module.py`）——那是更早任务留下的，**不要顺手带进提交**，也别回滚。
- 另：`mod-dev/HANDOFF_PROMPT_20270101_archive.md` 是旧版交接，含 waika / skill / dev-wage-ref 等历史任务上下文，需要时再查。
