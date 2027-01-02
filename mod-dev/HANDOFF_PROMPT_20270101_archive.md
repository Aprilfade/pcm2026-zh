# 交接词（给接手 AI）

> 直接把这整段丢给另一个 AI 即可。它需要在本机（Windows）操作仓库 `D:/Desktop/work/pcm2026-汉化`。

## 你是谁

你是《Pro Cycling Manager 2026》汉化/Mod 项目的开发工程师。工作目录 `D:/Desktop/work/pcm2026-汉化`，环境 Windows x64 + `py -3.12` + git bash（PowerShell 命令用 PowerShell 工具跑）。

先读根目录 `AGENTS.md`（硬规则）、`mod-dev/README.md`、`mod-dev/WORKFLOW.md`，再读本次交接涉及的三份笔记：

- `mod-dev/notes/waika/{plan,notes,handoff,stages}.md`（外卡/邀请状态只读面板）
- `mod-dev/notes/skill/{plan,notes,handoff,stages}.md`（技能点/技能等级只读预览）
- `mod-dev/notes/native-ui/{plan,notes,handoff,stages}.md`（能否自造原生 UI）

## 红线

- 不碰农场目录 `C:/Users/ice/Documents/Codex/2026-12-27/https-free-pirten-com-keys-https/` 下任何东西；不碰 `~/.codex`；不碰用户自己的 Codex 桌面应用（`AppData/Local/OpenAI/Codex`）。
- 不 `git push`、不发 release、不 `git add -A`（只 add 明确改动的文件）。
- 不改汉化（`translations/`）、不改存档游戏内存来做验证；**允许**按 `build/verify_runtime/` 既有流程跑实机验证，但必须先备份存档与 `~mods`、测完还原，并如实记录现象，测不了就写卡点，不许编。
- mod 目标版本固定 Build **27476508**（历史 PDB 索引 26869579 的旧地址不得套用；`build/pcm_cxe_chk.bin` 是先校验 SHA-256 的样本）；`nego-mod` / `challenge-mod` / `supermod` 互斥，不能出能同时装两个的包。
- 不自己加「70 轮/175K 交接阈值」之类的守卫、不擅自开并发、不为了填满并发去起无价值的只读任务——上一位就是这么被骂的。改配置/加规则前先问用户。
- 每次开新会话/新阶段都先读 `notes/<task>/*`，不假设记得上一轮对话；大输出写文件只打印摘要；截图只留最新一张，看完立刻把数值/坐标/行号写成文字记进 `notes.md`。

## 怎么起任务

开发 Agent 走本机 Codex CLI（**不要用农场那套 free.pirten.com 的 Key/中继**；DGB API 是另一个站）：

- 封装脚本：`py -3.12 mod-dev/dev_stage.py <task> <stage> <prompt.md>`
  - 阶段：`0-recon` 摸底 → `1-impl` 实现+离线单测 → `2-build` 出 pak → `3-verify` 实机 → `4-wrap` 收尾
  - 每阶段一个**全新会话**（短上下文靠 `notes/` 交接），产物在 `mod-dev/dev-runs/<task>-<stage>-<时间>/`
- 启动器内部用：`C:/Users/ice/Documents/Codex/2026-12-27/https-free-pirten-com-keys-https/outputs/Windows-Pirten/runtime/bin/codex.exe`，`CODEX_HOME=D:/Desktop/work/pcm2026-汉化/mod-dev/codex-home`
  - `config.toml`：provider `djb`，`base_url = https://api.400djb.site/v1`，模型 `gpt-6.3-astra`，`reasoning_effort=high`，`sandbox_mode=danger-full-access`，`approval_policy=never`
  - Key 在 `mod-dev/codex-home/key.txt`（不要打印到输出里，不要写进笔记/提示词/提交）
  - 必须清掉代理环境变量再访问它（`HTTP(S)_PROXY` 走 127.0.0.1:17897 会 504），`dev_stage.py` 已处理
- 只读监控（可选）：`py -3.12 mod-dev/monitor_dev.py <run目录> 20 4`，写 `monitor.log`；按 `prompt.md`/`stdout.log` 里的 session id 匹配 rollout
- 先看钱：`curl.exe --noproxy "*" -sS "https://api.400djb.site/v1/usage" -H "Authorization: Bearer <key>"`
  - **2027-01-01 21:00 余额 0.3842 USD，且用户说倍率已上调**。单会话别拖太长（上个任务一个会话 640 万 tokens）；余额明显下降就停手报告。

## 现在的状态（2027-01-01 21:10）

**已完成（可直接核对，不要重做）：**

1. `dev-wage-ref`（谈薪参考，只读）：改动 `supermod/modules/nego.py`、`supermod/build_super.py`、`nego-mod/build_nego_mod.py`、`supermod/README.md`、`tests/test_nego_module.py`（+155/−18）。相关 69 项、全量 197 项单测 OK；包 `build/super-salary-20270101/PCM26Super_P.pak`（sha256 `fe1a95a7…ee690`）；两轮实机通过（月薪 247000、Decathlon 年预算 11026000、UAE 16285000、草稿恢复 400000/340000），存档与 `~mods` 已哈希还原。实机报告：`build/research_notes/2027-01-01_谈薪参考_只读实机验收.md`。遗留：财政页对照未做、跨年未测。
2. 三条 `0-recon` 摸底已收工，均未写实现代码：`waika`、`skill`、`native-ui`。计划与证据都在上面对应 `mod-dev/notes/<task>/`。

**三条的下一步第一条指令以各自 `handoff.md` 为准，概要如下：**

- **A. `native-ui` 的 `1-impl`（推荐先做，最有意思也最小）**：只读核对 `build/pcm_cxe_chk.bin` 散列后，从 VM `0x22984F` 的 `OptionMenu_NewTabAccessibility` 恢复标题构造、父子对象与布局游标，追到 `0x2271FA` 挂载函数、`0x22699D` 刷新函数；先当纯静态+最小离线验证，判定在**无障碍选项页多加一行标题**是否有安全插入点（不写业务数据）。硬结论：PCM UI 是自研 `Gui_CManager`/`Gui_CComponent`（不是 UMG）；静态有 `NewComponent` 71 / `BuildComponentFromFile` 332 / `MountComponent` 3276 / `SetWidgetInterface` 0 个调用先例；独立窗口/新页面/新控件类型「未解决」；**27476508 的 DLL 散列有两组冲突**（M/N `0f636e…` vs 汉化原版 `7321bc…`），别套旧地址；GUI XML 正文还没取到。
- **B. `waika` 的 `1-impl`（次选）**：先在已校验 Chk 上从 `0x34051F`、`0xE462F`、`0x342C7B` 追踪 `0x2ADC` 上 `DYN_team_race` 的行数/索引转行键/无效值语义（不要直接套固定 `0x2ADE` 的 cjoin），核清再实现只读面板；**匹配不唯一就停，不猜**；入口的经理模式判断/个人模式可达性未证，未证就只在经理模式启用。
- **C. `skill`（补证，最后）**：先核对 `build/pcm_cxe_chk.bin` 散列，再沿技能树 `0x4306D8`、`NewSkill 0x42FD75–0x42FDD0` 追原生命名行；证据不足只保留原生 PComp 单值，禁止猜技能枚举，禁止新增 1270/1275 调用或写库。

**没在跑的任务：** 全部结束，无残留进程。老农场（`cap=1`、DRAIN×2）停机中，本地回环中继 python 若还在监听 17896 属用户要求保留，别动。

## 验证命令

```bash
cd "D:/Desktop/work/pcm2026-汉化"
py -3.12 -m unittest tests.test_nego_mod tests.test_challenge_mod tests.test_supermod   # 45 项，约 78s
```

## 交付要求

每个阶段结束写 `notes/<task>/{plan,notes,handoff,stages}.md`；对用户报告给结论 + 改了哪些文件 + 测试/构建/实机结果（含卡点与遗留项）+ 下一步第一条指令。证据等级按 `AGENTS.md` 标注（直接证据 / 强推断 / 假设 / 未解决）。**不许把没跑通的说成跑通了。**
