任务：实现 `docs/SUPERMOD_NEXT_MODULES.md` Top 2「外卡/邀请状态只读面板」（只读）；本轮只做 **0-recon 摸底**，不写实现代码。

目标（用户已定）：在仪表盘（`0x3330F8` 的共享 `wrap`，已验经理入口）只读显示本队各场比赛的 `DYN_team_race.0x2D03 fkIDinvitation_state`（3=保留资格，6=排除参赛）。

本轮要弄清的（先读 `AGENTS.md`、`docs/SUPERMOD_NEXT_MODULES.md` 外卡段与逐项要点、`docs/NATIVE_RESEARCH_DIGEST.md` 相关条目、`supermod/AUTHORING.md`、`supermod/modules/*.py`、`supermod/README.md`、`docs/SUPERMOD_ACCEPTANCE.md`）：
1. 仪表盘只读面板在 supermod 里怎么挂（哪个钩子/模块、env 槽位、UI 文案怎么渲染），是否只有一个 `on_dashboard` 链，多个只读模块能否共存。
2. `DYN_team_race` 的筛选：`0x2D01 fkIDteam` + `0x2D02 fkIDrace` 怎么读、怎么唯一匹配；匹配不到/多行时的处理必须写死为「停，不猜」。
3. 仪表盘钩子是否只在经理模式可达、个人模式能否到达；未证就标未解决，并给回退方案（如：只在经理模式启用）。
4. 离线单测怎么写、实机怎么验证（同队两场对照邀请页与名单；只读不改存档）。
5. 若判断 Top 2 证据不足或风险过高，写明理由，并给出替代方案（转 Top 3 技能预览或把该候选降级为研究项）。

产出：按 `mod-dev/notes/waika/plan.md` 现有模板补全 —— 改哪些文件、每个函数做什么、验收标准、风险与未证项、实机要确认什么。证据等级按 AGENTS.md 标注（直接/强推断/假设/未解决）。
