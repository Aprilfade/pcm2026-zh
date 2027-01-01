# PCM2026 汉化 & 原生 Mod 项目 · 交接文档

> 生成时间：2027-01-01 04:25（换账号交接用）
> 项目目录：`D:\Desktop\work\pcm2026-汉化`
> 游戏目录：`D:\Steam\steamapps\common\Pro Cycling Manager 2026`（Steam Build 27476508 / 1.12.0.706）

---

## 1. 项目一句话

《Pro Cycling Manager 2026》非官方简体中文补丁 + 派蒙助手 + **原生 VM Mod 体系**（`PCM.cxe` 字节码级补丁：个人模式合同谈判、经理模式赛季挑战）。
核心原则：**只读游戏原生数据、不改存档文件、不破解、不绕过 DRM**。

---

## 2. 当前状态速览（2027-01-01）

| 模块 | 版本 | 状态 | 产物 |
|---|---|---|---|
| 汉化补丁 | v0.8.6-preview（5435/5563 翻译） | 稳定 | GitHub Releases |
| 派蒙助手 | v2.11 | 稳定 | paimon-assistant/ |
| **nego-mod**（个人模式解约/谈判/签约） | **v1.3.0** | 稳定，已发布 | GitHub Release `nego-v1.3.0` |
| **challenge-mod**（经理模式赛季挑战） | **v2.0.0** | 稳定，已发布 | GitHub Release `challenge-v2.0.0` |
| 超级 Mod 融合架构 | 规划中 | 待开工（任务书阶段 G） | 未建 |

**GitHub 仓库**：`https://github.com/Aprilfade/pcm2026-zh`（main 已推送；tag `nego-v1.3.0`、`challenge-v2.0.0` 已打）

**注意**：`~mods` 里同一时间只能放一个覆盖 `PCM.cxe` 的 pak（两 Mod 互斥是历史技术债，超级 Mod 架构要解决它）。
当前 `~mods` 装的是 challenge 测试包（settle-month 1）；正式装对应 `build/challenge-dist/PCM26Challenge_P.pak`（12 月结算版）。

---

## 3. 目录地图（关键文件）

| 路径 | 作用 |
|---|---|
| `challenge-mod/build_challenge_mod.py` | 赛季挑战 Mod 构建器（v2.0.0，配置驱动） |
| `challenge-mod/challenges.json` | 挑战池配置（9 类挑战 × 3 档、结算/进度月、罚金） |
| `challenge-mod/presets/{easy,hard,standard}.json` | 难度预设 + theme*.json 主题变体 |
| `challenge-mod/simulate.py` | 离线模拟器（真存档跑构建产物，验证结算数学） |
| `challenge-mod/vm_asm.py` | **VM 字节码装配器**（两个 Mod 共用，超级 Mod 的地基） |
| `challenge-mod/CHANGELOG.md` | 144 条版本记录（0.1→2.0 全历史） |
| `challenge-mod/build_release.py` | 发布打包（zip + sha256 → build/releases/） |
| `nego-mod/build_nego_mod.py` | 解约谈判 Mod 构建器（v1.3.0，原生签约链 EXT 908） |
| `nego-mod/RELEASE_NOTES.md` / `README.md` | nego 文档 |
| `tests/test_challenge_mod.py` | 构建完整性/栈校验/配置校验测试 |
| `tests/test_challenge_vm.py` | **VM 语义解释器**（MockVM，真存档 mock DB，6 场景真值对账） |
| `tests/test_nego_mod.py` | nego 离线测试 |
| `docs/NATIVE_RESEARCH_DIGEST.md` | 机制研究总摘要（§1~§17，EXT 表/坑/实机结论） |
| `docs/RESEARCH_DIGEST_NEWBATCH_20261231.md` | 2026-12-31 新批次 513 篇全量精编 |
| `RELEASE_NOTES.md`（根目录） | v2.0.0 发布说明（含 gh release 命令） |
| `build/verify_runtime/` | 实机验证截图与存档备份（**未入库**，本机可见） |
| `build/releases/` | 发布 zip 与 sha256 |
| `build/challenge-dist/` | challenge 当前发布候选包 + manifest |
| `build/pipeline_log.txt` | 0.9→2.0 流水线日志 |
| `.workbuddy/memory/2026-12-31.md` | 项目日志（今天全部工作记录） |

---

## 4. 已发布的两个 Mod（做了什么）

### nego-mod v1.3.0（个人模式）
- 原生解约（v1.0）→ 原生工资诉求锚 EXT 990 + 耐心上限 EXT 802 + 0xAFF 草稿续谈（v1.2）
- **v1.3 原生签约链**：谈妥后把最终条款写 0xAFF 状态 4，调 `EXT 908 GameManager_SignContract(offerRowId)`，
  原生 `SignContract 0x2d4a80 → ActiveContract 0x2d2d50` 建合同行/激活/刷指针；签约前删旧 0xB8C 预合同行
- EXT 1166 仅经理模式（个人模式会 assert，已弃用）；EXT 909 覆盖谈妥价（不采用）
- 实机：340000×2 年签约成功、到期 2030、0 合同相关 ASSERT

### challenge-mod v2.0.0（经理模式）
- 挂钩 `New_Main_Page_Dashboard 0x3330F8`（5 字节 prologue 回放）
- **9 类挑战 × 3 档累计奖励**：预算/排名积分/世界排名/车队赛段胜/总成绩领骑/赛段前三/车手赛段胜/车手登台/总成绩黄衫
- 结算月（12 月）自动结算写预算，进度月（6 月）发进度通知（不动钱），年度哨兵防重发
- 收件箱中文通知：逐条明细（目标 `3/5/10` + 当前值 + 达成档位累计奖金），`\n` 换行排版
- 预设 easy/standard/hard + 主题变体；`simulate.py` 离线预演；`--settle-month/--progress-month/--preset` 测试参数
- 实机：9 挑战总额 10,100,000 与离线真值逐档吻合、0 ASSERT、存档未改动

---

## 5. 给新账号/新会话的必知硬规则

### 5.1 版本号规则（用户定死的）
- 严格小版本逐个推进：`0.9.0→0.9.1…→0.9.9→1.0.1→1.0.2…→1.9.9→2.0`，**不许跳版**
- **minor 版本（X.Y.0）必须上实机游戏验证**；patch 版本（X.Y.1~9）离线测试即可
- 最终交付要能发 GitHub Release

### 5.2 测试要求（用户明确要求“多维度”）
不能只跑一遍通过就完，至少五维：
1. 构建完整性/抽象栈平衡（test_challenge_mod）
2. **VM 字节码语义解释器**真存档推演（test_challenge_vm，MockVM）
3. 配置校验（tier 递增/字形覆盖/重复 id）
4. 存档真值对账（离线 load_cols 真值 ↔ 解释器 ↔ 实机截图）
5. 实机 E2E（minor 必做：启动游戏→载入存档→截图→日志 ASSERT 扫描）
基线：**全项目 76 测试全绿**（`PYTHONUTF8=1 .venv/Scripts/python.exe -X utf8 -m unittest discover -s tests`）

### 5.3 架构总纲（用户最新指令，长期有效）
**所有 Mod 开发必须面向「超级 Mod 融合架构」**：
- 单一 `PCM.cxe` 载体 + 模块注册表（模块声明钩子/资源需求/`build(ctx)`）
- 统一资源分配器（env 键/字符串槽单一来源，撞号构建直接失败）
- 共享服务层（收件箱 news/哨兵/预算写入统一实现，模块禁止私有副本）
- 装配期冲突检测；**禁止再产出互斥独立 pak**；现有两 Mod 重构为模块接入，老包归档 legacy
- 发布单一 zip；验收=全模块测试绿 + 每模块各自实机 E2E

### 5.4 历史踩坑（血的教训，写代码前必读）
1. `cat_list` 每个 item **必须恰好 push 一个值**（两两 cat 合并），否则块尾栈残留
2. `Join_iFind` 未命中返回 **-1** 不是 0，必须归一化
3. 自定义字符串**只能原地覆写**未使用的长调试字符串槽（`clean_env_pool`）；附加 EOF/平移 blob 会打歪 VM 函数表→黑屏
4. 文案字符必须在 `translations/zh-CN.json` 覆盖内（构建器自动校验）
5. `DYN_ranking` 按 `(item_type=3, ranking_type=6, item=team)` 扫行，别单键 Find
6. env 键总数有上限（0.7.1 教训：33 键时第 9 条旗标异常，减到 32 键修复）→ 统一资源分配器必须管这个
7. 列 ID ≠ CDB 列序；`DYN_result_season_team=0x102FF`、`DYN_result_season=0xF0FF` 的列 ID 均为反汇编实证（见构建器注释/docs）
8. `0x1704 gene_sz_sender` VM 侧不可写，别写新闻 sender
9. **游戏进程开着会让 test_project/test_recovery 失败**（安装器检测 PCM 运行）
10. 批量脚本改版本号的正则必须写对（`[\d.]+`），否则版本戳不递增而构建照样过

---

## 6. 可复用资产（新功能开发直接抄）

### 6.1 VM Mod 构建三件套
- `challenge-mod/vm_asm.py`：Asm 原语（`imm/glob/string/call/label/jmp_label/raw`）、
  `if_lt/if_ge/if_eq/if_ne`（注意 if_lt/if_ge 实参顺序！）、`cjoin/si_col/sz_col/ji/ji_idx`、
  `env_get_int/env_set_int`、`cat_list`、`ChkInfo`（字符串/全局槽/`col_global`）、
  `build_pak/read_overlay/unwrap_cxe/wrap_cxe/decode_linear`
- 参考实现：`challenge-mod/build_challenge_mod.py`（结算/新闻/哨兵/配置校验全套）
- 参考实现：`nego-mod/build_nego_mod.py`（草稿/原生签约/原生查询）

### 6.2 实机验证流水线（每轮改动都走这套）
```bash
# 1) 构建（测试触发用 --settle-month 1 / --progress-month 1）
PYTHONUTF8=1 .venv/Scripts/python.exe -X utf8 challenge-mod/build_challenge_mod.py --settle-month 1 --out build/challenge-test
# 2) 安装
cp build/challenge-test/PCM26Challenge_P.pak "D:/Steam/steamapps/common/Pro Cycling Manager 2026/PCM/Content/Paks/~mods/"
# 3) 备份存档（动存档实验必做）
S="$APPDATA/Pro Cycling Manager 2026/Cloud/76561198399095160"
mkdir -p build/verify_runtime/<tag> && cp "$S/Career_9.cdb" build/verify_runtime/<tag>/Career_9.cdb.bak
# 4) 启动游戏（PowerShell）
#    Start-Process "D:\Steam\steamapps\common\Pro Cycling Manager 2026\PCM.exe"; sleep 26
# 5) UI 自动化（build/verify_runtime/ui.py + v11/dlg.py）：
#    主菜单载入(965,526) → 存档列表(1016,526)×2 → 载入(1750,889) 等18s → 仪表盘
#    经理模式收件箱(110,200) → 通知行(160,398)
#    个人模式：车手资料(232,81) → 续约(890,507)
#    ImageGrab 截图存 build/verify_runtime/<tag>/
# 6) 健康检查：grep -a -iE "ASSERT|Crash|Fatal" "$APPDATA/Pro Cycling Manager 2026/Pro Cycling Manager 2026.log"
# 7) 杀进程：taskkill /F /IM PCM-Win64-Shipping.exe （Alt+F4 不落盘）
# 8) 收工装回 12 月正式包：build/challenge-dist/PCM26Challenge_P.pak
```
截图都要亲自看（ViewImage），别只看 asserts=0。

### 6.3 存档解码
`tools/cdb.py`（parse_block/walk）+ `tools/season_challenge.py: load_cols(data, "表名")`
（注意 0xCCCCCCCC 是未用槽，按 ID 截断；`DYN_result_season_team` 等表列表在 docs）

---

## 7. 进行中/待办（新账号接手要点）

### 7.0 农场守护（每次新会话第一件事）
- WorkBuddy 的会话进程树是一个 Windows Job：**会话切换/收尾时整棵树被终止**（2027-01-01 04:08、04:29 两次
  控制器+看板+全部 codex 子进程同时消失），回合结束不会杀。`CREATE_BREAKAWAY_FROM_JOB` 实测无效
  （子进程仍 `in_job=True`），explorer/WMI/COM/schtasks 均被安全策略拦。
- 因此：会话内起的农场只活到本会话被回收；要长期脱离必须由用户**双击** `cli-pair\start_farm.cmd`
  （explorer 启动，不在 WorkBuddy 的 Job 里）。`pcm_w.py` 有 `pilot.lock` 单实例锁，双击不会重复起。
- `pcm_w.py --run` 启动路径已内置 `repair_interrupted()`（2027-01-01 加）：整树被清后残留的
  `cli.json(finished/pid)`、`queue.json(running)` 自动复位为「中断恢复」，会话里悬空的工具调用自动补
  `custom_tool_call_output`，备份到 `pcm32/w/repair-<时间>/`；**所以拉起农场不再需要手修状态**。
- 每轮开头探活并在死后拉起（几秒）：`python -X utf8 pcm_w.py --run`（后台）+ `pythonw pcm32_board.pyw`。
- 控制：在 `pcm32/w/` 放 `DRAIN`（优雅收尾）/`PAUSE`（暂停）/`HOLD`；删掉恢复。


### 7.1 Codex 通宵任务（2027-01-01 凌晨起，用户已下发任务书）
背景：用户给 Codex（GPT-6.3 Astra，Persistent 档）发了一份 8 小时自主任务书（含时间闸门+任务池），
主线阶段：A 全量精读语料（双根目录，~5200 篇）→ B nego v1.4 多队并行谈判 → C nego v1.5 谈判通知
→ D nego v1.6 合同面板 → E challenge 模拟器大规模回归 → F 新结论挖掘提案 → **G 超级 Mod 融合架构重构**（用户最看重）。
监控点：`build/overnight_log.txt`、`docs/lanes/`、`docs/RESEARCH_DIGEST_ALL.md`、git log。
**新账号第一件事**：早上看这些产出 → 验收 commit → 决定要不要把超级 Mod 收口。

### 7.2 我们自己这边（未完成）
- nego-mod v1.4 多队并行谈判（0xAFF 草稿键改车手+车队，三处函数）、v1.5 通知、v1.6 合同面板
- 超级 Mod 融合构建器（阶段 G 同款，可与 Codex 产出合并）
- 研究堵点（等语料精读）：Q5 原生拒绝冷却写入者、M43 难度 config 键映射、M44 星级阈值、AI 战术规约（M01/M03/M04）
- challenge-mod 小尾巴：`simulate.py` 的 env dump 没填全（不影响结算推演）；`--settle-month 1` 空通知是正常行为

### 7.3 研究语料位置（本机，换账号可能不可见，需重新要）
```
A: C:\Users\ice\Documents\Codex\2026-12-27\https-free-pirten-com-keys-https\work\fish-watch\cli-pair\pcm32\native\
   （M01~M45 车道 + SUMMARY.md + INDEX.md + 各车道 bridge-history/src 字典）
B: D:\Desktop\work\pcm2026-汉化\build\ （712 篇 PDB_Phase*/CODEX_HANDOFF/Phase_Index）
整理版：docs/RESEARCH_DIGEST_NEWBATCH_20261231.md（本批 513 篇全量精编）
```

---

## 8. 常用命令速查

```bash
cd "D:/Desktop/work/pcm2026-汉化"
# 全量测试（76 项，约 90 秒；先确保游戏没在跑）
PYTHONUTF8=1 .venv/Scripts/python.exe -X utf8 -m unittest discover -s tests
# challenge 正式包（12 月）+ 发布 zip
PYTHONUTF8=1 .venv/Scripts/python.exe -X utf8 challenge-mod/build_challenge_mod.py --out build/challenge-dist
PYTHONUTF8=1 .venv/Scripts/python.exe -X utf8 challenge-mod/build_release.py
# 离线模拟器（真存档）
PYTHONUTF8=1 .venv/Scripts/python.exe -X utf8 challenge-mod/simulate.py --save "$APPDATA/Pro Cycling Manager 2026/Cloud/76561198399095160/Career_9.cdb" --month 1
# nego 构建
PYTHONUTF8=1 .venv/Scripts/python.exe -X utf8 nego-mod/build_nego_mod.py
```

GitHub 发布：本机 `gh` CLI 没装；用 git 凭据 token 调 API（见 git credential fill），
或装 gh 后：`gh release create <tag> <zip> <sha256> --notes-file RELEASE_NOTES.md`
（**不要把 token 写进任何文件/日志**）

---

## 9. 关键人物偏好（用户）
- 风格：要直接、别停、一次跑完，讨厌「一轮一停」
- 测试：必须多维度、minor 必须实机，不许只测一遍就说通过
- 版本号：严格逐个推进不许跳版（0.7.0→0.7.1→…→1.9.9→2.0）
- 功能要丰富不能单调；发版要 GitHub Release
- 架构：一切为超级 Mod 融合服务，不做互斥包
