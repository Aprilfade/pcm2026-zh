# 交接词：PCM 2026 汉化 · 农场增量研究文章重读与整合

> 交接时间：2027-01-01 11:47
> 你接手的任务：把后台农场在上一轮精编截止之后新产出的研究文章重新读一遍，并按既有格式整合成新的精编文档。

## 一、项目背景（30 秒版）

《Pro Cycling Manager 2026》非官方简体中文补丁 + 原生 VM Mod 项目。核心原则：**只读游戏原生数据、不改存档、不破解、不绕 DRM**。项目目录：`D:\Desktop\work\pcm2026-汉化`。

目前有一个持续运行的"研究农场"（多个 codex 子进程车道并行反汇编研究游戏机制），每隔一段时间由 AI 把产出精编成摘要文档。上一轮精编（513 篇，覆盖 M01~M45）是 2026-12-31 晚完成的，此后农场仍在继续出稿——**你现在的任务就是处理这批"多出来的"增量**。

## 二、开工前必读（按顺序）

1. `AGENTS.md`（项目根）—— 项目硬规则与目录地图
2. `HANDOVER.md` §7.0「农场守护」+ §7.3「研究语料位置」—— 农场运维与语料路径
3. `.workbuddy/memory/2027-01-01.md` 与 `2026-12-31.md` —— 近两天全部工作记录（重点看"农场"与"digest"相关条目）
4. **`docs/RESEARCH_DIGEST_ALL.md` —— 最新基准（2027-01-01 01:50 中转站 Codex 通宵任务阶段 A 产出，快照 SHA `62ed8a4e…`，6,993 文件 / 6,615 独立报告 / 407 组，M/N/V/B 四域）**
5. `docs/RESEARCH_DIGEST_NEWBATCH_20261231.md` —— 上一轮单批精编（M01~M45，513 篇），仅作格式参考
6. `docs/NATIVE_RESEARCH_DIGEST.md` —— 机制研究总摘要（§1~§17），你整合后可能需要回写更新它

### 昨晚中转站 Codex 实际进度（2027-01-01 查证）

- 00:52 通宵任务开工（8h 闸门至 08:52）→ 00:59 阶段 0（读代码）→ **01:50 阶段 A 完成**（全量精读，提交 `7a8962e2`，`build/overnight_log.txt` 仅 4 条日志）
- **阶段 B~F 在 overnight_log 中无记录，未按通宵任务书跑完**；后续 nego v1.4.0 / supermod 是通过手动中继派单（Pirten 路 b1~b3，OmniAI 路 b4~b6）逐段完成并验收的（git: `d0f67b9e`/`252c016e`/`b7f16d48`/`b895504b`）
- 查 OmniAI 路状态：`cli-pair/omni30/driver.log`（b6 双模块冲突验收加固，11:49 起新会话运行中）；Pirten 路：`cli-pair/nego30/driver.log`

## 三、语料与农场位置

- 农场根：`C:\Users\ice\Documents\Codex\2026-12-27\https-free-pirten-com-keys-https\work\fish-watch\cli-pair\`
  - 车道产出：`pcm32\native\`（M01~M45 各车道目录 + `SUMMARY.md` + `INDEX.md`）
  - W 路车道：`pcm32\w\`（W01~W16+，每车道独立目录）；进度看板快照：`pcm32\w\progress.md`
  - 农场控制：在 `pcm32\w\` 放 `DRAIN`（优雅收尾）/ `PAUSE`（暂停）/ `HOLD`，删掉即恢复
- 第二语料根：`D:\Desktop\work\pcm2026-汉化\build\`（712 篇 PDB_Phase*/CODEX_HANDOFF/Phase_Index）

## 四、第一步：农场守护（HANDOVER §7.0 明文要求，每次新会话第一件事）

1. 先探活：看 `pcm32\w\progress.md` 时间戳是否在推进、controller.log 是否有新派发记录。
2. 若农场已死（WorkBuddy 会话进程树是 Windows Job，会话回收会整树清掉），拉起：
   ```bash
   python -X utf8 pcm_w.py --run    # 后台运行，自带 repair_interrupted()，不需要手修状态
   pythonw pcm32_board.pyw          # 看板
   ```
3. **如果本次会话结束/切换，农场会跟着被杀**。要长期脱离必须让用户**双击** `cli-pair\start_farm.cmd`（explorer 启动，不在 Job 里；`pcm_w.py` 有 pilot.lock 单实例锁，不会重复起）。记得提醒用户。

## 五、正题：盘点增量 → 重读 → 精编整合

1. **盘点**：以 `docs/RESEARCH_DIGEST_ALL.md` 开头声明的快照哈希（来源清单 SHA `62ed8a4e…`）为基线，统计其后农场新增产出的文章数（对比各车道实际文件数与该快照清单；农场 04:20 快照 total 758 且持续增长）。先盘清楚增量规模再动手。
2. **重读**：只读沙箱原则不变；verdict/结论类条目要带硬校验（地址、EXT 编号、寄存器顺序必须有出处），不确定的标"候选/未证"，不脑补。
3. **整合产出**：
   - 增量精编写入 `docs/RESEARCH_DIGEST_20270101.md`（沿用既有格式：`== 车道 (条目N 去重N)` + `[直接]` 条目；RESEARCH_DIGEST_ALL.md 的四域/等级统计口径也照抄）
   - 如发现可回填主摘要的机制结论（EXT 表新绑定、调用点确认、坑），同步更新 `docs/NATIVE_RESEARCH_DIGEST.md` 对应章节
   - 去重规则沿用既有：同一结论多篇重复只保留最完整表述，跨车道冲突要并列标注
4. **收尾**：git 提交（git status 先看仓库状态，别混入 build/ 产物）+ 推送 origin/main，并在 `.workbuddy/memory/2027-01-01.md` 追加一条工作记录（时间、盘点数、产出路径）。

## 六、红线（违反任何一条就停手问人）

- 不改存档文件、不破解、不绕过 DRM
- 不动 `translations/zh-CN.json`、`resources.json`（哈希绑定不能碰）
- 农场是别人的活流水线：不要 DRAIN/PAUSE 除非确认无人依赖在跑的批次；不要手改 lane 目录里的 queue.json/progress.json（交给 repair 机制）
- 中继会话（OmniAI/Pirten）有 80 轮上限，接近上限主动写自包含任务书换新会话

## 七、卡住了找谁

- 上一轮精编的做法直接抄：`docs/RESEARCH_DIGEST_NEWBATCH_20261231.md`
- 农场运维细节：`HANDOVER.md` §7.0；历史踩坑：`.workbuddy/memory/2027-01-01.md`（进程树被杀、WMI/schtasks 被拦、start_farm.cmd 兜底等都有记录）
