任务：评估 `docs/SUPERMOD_NEXT_MODULES.md` 候选「教练与周报」（1060 `SetTrainerAndExercise(2)` / 1148 `GetWeeklyProgression(2)`，周报只读走仪表盘）；本轮只做 **0-recon 摸底**，不写实现代码。

目标：弄清能否在仪表盘只读展示周进步（1148 模式 0 为加权差、1 为单项差是直接证据），并评估写侧（1060）风险是否足够低到以后再做。

本轮要弄清的（先读 `AGENTS.md`、`docs/SUPERMOD_NEXT_MODULES.md` 教练与周报段、`docs/NATIVE_RESEARCH_DIGEST.md` 相关条目、`supermod/AUTHORING.md`、`supermod/modules/*.py`、`docs/SUPERMOD_ACCEPTANCE.md`）：
1. 1148 两个参数的证据等级（车手 ID？周偏移？模式？）；未证不得猜。
2. 1148 所需上下文（当前日期/赛季周）从哪来，仪表盘钩子是否具备。
3. 1060 的参数与「换教练/训练项」的写入语义是否已证；风险点（写库、存档一致性、界面刷新）。
4. 离线单测方案与实机验证方案（换教练前后两周对照训练页；只读不改库）。
5. 结论：做只读周报是否可行；若证据不足写明理由并降级为研究项。

产出：补全 `mod-dev/notes/coach/plan.md`（改哪些文件、函数、验收标准、风险与未证项、实机要确认什么），证据等级按 AGENTS.md 标注。
