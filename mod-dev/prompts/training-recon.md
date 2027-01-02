任务：评估 `docs/SUPERMOD_NEXT_MODULES.md` 候选「排程预览」（`DYN_procyclist.0xDA08 value_bitfield_training` 排程字符串，新个人训练页只读；编辑需独立确认钩子）以及 `docs/NATIVE_TRAINING_WRITE.md` 的「下一步」；本轮只做 **0-recon 摸底**，不写实现代码。

目标：弄清训练排程只读展示的可行路径与所需证据，以及 `docs/NATIVE_TRAINING_WRITE.md` 记的周起点/技能槽数/写后时序这几个未闭合点现在的状态。

本轮要弄清的（先读 `AGENTS.md`、`docs/SUPERMOD_NEXT_MODULES.md` 排程预览段、`docs/NATIVE_TRAINING_WRITE.md`、`docs/NATIVE_RESEARCH_DIGEST.md`、`supermod/modules/training_assist.py`、`supermod/AUTHORING.md`、`docs/SUPERMOD_ACCEPTANCE.md`）：
1. `0xDA08` 行键与车手 ID 的对应是否已证；排程字符串的编码规则现有结论到哪一步。
2. `training_assist` 现有编解码范围、可复用点、缺什么。
3. 只读展示挂在哪个钩子（训练页是否已验证可达？仪表盘行不行？）。
4. 离线单测方案与实机验证方案。
5. 结论：只读预览是否可做；写入侧还差哪些证据（列出具体待证项，别泛泛）。

产出：补全 `mod-dev/notes/training/plan.md`，证据等级按 AGENTS.md 标注。
