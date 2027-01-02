任务：实现 `docs/SUPERMOD_NEXT_MODULES.md` Top 3「技能点/技能等级只读预览」（只读）；本轮只做 **0-recon 摸底**，不写实现代码。

目标（用户已定）：个人模式车手页/技能相关界面只读显示当前 PComp（`DYN_procyclist.0xDA01 value_i_pcomp`，EXT 1271 `GetProCyclistPcomp(0)`）与若干可证技能等级（EXT 1276 `GetSkillLevel(1)`）。写操作（1270/1275）本轮不碰。

本轮要弄清的（先读 `AGENTS.md`、`docs/SUPERMOD_NEXT_MODULES.md` 技能预览段与逐项要点、`docs/NATIVE_RESEARCH_DIGEST.md` 相关条目、`supermod/AUTHORING.md`、`supermod/modules/skill_assist.py`、`docs/SUPERMOD_ACCEPTANCE.md`）：
1. `skill_assist` 现有 1271 只读范本怎么接的、可复用什么，是否已有个人模式钩子。
2. `0xDA01` 行键与车手 ID 的对应是否已证；未证就写明只能显示 PComp 一个值或不显示。
3. 技能 ID 枚举与 1276 参数含义的证据等级；未证不得猜。
4. 离线单测与实机验证方案（原生购买前后对比 PComp 余额，不写库）。
5. 若判断 Top 3 证据不足，写明理由与替代方案。

产出：补全 `mod-dev/notes/skill/plan.md` —— 改哪些文件、每个函数做什么、验收标准、风险与未证项、实机要确认什么。证据等级按 AGENTS.md 标注。
