# mod-dev 开发流程（分阶段短会话）

一个阶段 = 一个全新 codex 会话。上下文不跨阶段携带，靠 `notes/<task>/` 下的文件交接。
目的是谁也背不动 2.7M token 的对话记录：阶段越短，每轮延迟越稳，失败也只需重跑该阶段。

## 阶段划分

| 阶段 | 干什么 | 产物 |
|---|---|---|
| `0-recon` 摸底 | 读 AGENTS.md、docs、相关模块与现有钩子，定方案 | `plan.md`：改哪些文件、怎么验收、风险 |
| `1-impl` 实现 | 写代码 + 离线单测循环（编译/测试失败就地修） | 改动文件 + 测试通过；commit |
| `2-build` 出包 | `build_super.py` 出 pak，校验 manifest/sha | pak 路径与 sha |
| `3-verify` 实机 | 备份 → 装包 → 启动 → 截图对照 → 还原 | `notes.md` 里记数值/路径；截图路径 |
| `4-wrap` 收尾 | 整理交付、写 `build/research_notes/` 报告、handoff | 交付说明 |

小任务可以合并（如 recon+impl），但**实现和实机分开**、**别让一个会话跑完所有阶段**。

## 上下文纪律（写进每阶段提示词）

1. 新会话只信 `notes/<task>/{plan,notes,handoff}.md` 和仓库现状，不假设记得上一轮。
2. 大输出（表格、日志、测试详情）写文件，屏幕只打摘要 ≤ 40 行。
3. **图片**：只看最新一张；看完立刻把结论写成文字（数值、字段名、坐标、行号）记进 `notes.md`，不在对话里堆图。
4. 每阶段结束更新 `handoff.md`（当前状态 / 下一步第一条指令 / 未解决）并向 `stages.md` 追加一行。
5. 测试绿了就 `git add <明确路径>` + commit，**只提交本轮改的文件**，不 `git add -A`。

## 用法

```powershell
py -3.12 mod-dev/dev_stage.py <task> 0-recon  <prompt.md>
py -3.12 mod-dev/dev_stage.py <task> 1-impl   <prompt.md>
py -3.12 mod-dev/dev_stage.py <task> 2-build  <prompt.md>
py -3.12 mod-dev/dev_stage.py <task> 3-verify <prompt.md>
py -3.12 mod-dev/dev_stage.py <task> 4-wrap   <prompt.md>
```

`dev_stage.py` 会在提示词前自动加统一纪律段，并把状态放到：
- `mod-dev/notes/<task>/{plan.md,notes.md,handoff.md,stages.md}`（跨会话记忆）
- `mod-dev/dev-runs/<task>-<阶段>-<时间>/`（prompt / stdout.log / last.md / pid.txt）

## 硬红线（不变）

- 只改任务相关文件；不碰存档、不改汉化、不发 release、不 push、不碰农场目录。
- 实机先备份（`build/verify_runtime/overnight.ps1`），测完还原 `~mods` 与存档。
- 进游戏验证失败就如实写卡点，不许编造“已测过”。
- 固定 Build `27476508`；未注明证据等级的列号/行键/EXT 参数不得进入实现。
