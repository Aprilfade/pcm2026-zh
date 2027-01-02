任务：评估「我们能不能自己创造原生 UI」——PCM26 里能不能加我们自己的原生界面（新页面/新对话框/新控件），而不是只在现有界面里改文本、塞数值。本轮只做 **0-recon 摸底**，不写实现代码、不跑游戏。

## 要扫描的材料（都在仓库内，只读）

- `docs/lanes/pdb/*.md`（PDB 报告汇总，GUI 相关在 001-050 等；很大，先 grep 再读段）
- `docs/NATIVE_RESEARCH_DIGEST.md`、`docs/RESEARCH_DIGEST_ALL.md`、`docs/RESEARCH_DIGEST_20270101.md`、`docs/HANDOVER_RESEARCH_REREAD_20270101.md`
- `docs/lanes/M*.md`、`docs/lanes/N*.md`、`docs/lanes/V*.md` 中与界面/GUI/窗口/控件/弹框/Gui_ 相关的篇目
- `supermod/AUTHORING.md`、`supermod/modules/*.py`、`challenge-mod/`、`docs/SUPERMOD_NEXT_MODULES.md`、`docs/SUPERMOD_USAGE.md`
- 检索脚本 `tools/native_digest/`（`bridge_query.py` 等）可用

## 要回答的问题（每一条都要标：直接证据 / 强推断 / 假设 / 未解决，并给出文件:行号）

1. **游戏 UI 到底是几套体系**：自研 `Gui_CManager`/`Gui_CComponent` 体系（`AddWidgetInterface` / `AddCustomComponent` / `SetWidgetInterface`、节点描述文本 Position/Size/Children/Widget）与 UE 的 Slate/UMG 各占什么位置？哪套是 PCM 主 UI？现有证据到哪一步。
2. **现在 supermod 的「显示」靠什么**：env 槽 + 原生 getter 替换文本？换字符串？它离「新 UI」差在哪。
3. **自己造原生 UI 的候选路线**，逐条评估证据与前置未证项：
   - a) 数据驱动：利用游戏自带的 GUI 描述节点（文本/XML 样式）新增组件/页面，或在 PAK 里加 GUI 描述文件；
   - b) 代码钩子：在 VM / 原生 DLL 侧调用 `AddWidgetInterface` / `AddCustomComponent` / `SetWidgetInterface` 等地注册我们自己的组件/页面；
   - c) UE 侧 Slate/UMG 新窗口；
   - d) 最小近似：在现有页面嵌入控件 / 用现有界面消息弹自定义面板。
4. **每条路线的障碍**：是否必须改 DLL 二进制、是否依赖 PAK 布局或签名、是否只读可行、对存档有无写入风险、是否硬绑 Build 27476508。
5. **已有可复用资产**：challenge-mod / nego-mod 的 VM 补丁方式、汉化 DLL 字形映射补丁、supermod 的 wrap/hook 链，各自证明了「能往原生体系里加什么」。
6. **实机验证最小步骤**（备份、安装、看什么、还原）与风险。
7. **结论**：能不能造；最小可行路线是什么；先补哪些证据；如果判定不可行，说清卡在哪一条证据上。

## 产物

写入 `mod-dev/notes/native-ui/` 下四份（已有模板，内容补全）：
- `plan.md`：结论（带证据等级）、可行路线、涉及文件/函数、验收标准、风险与未证项、实机要确认什么
- `notes.md`：查到的静态证据原文、地址、行号
- `handoff.md`：当前状态、下一步第一条指令、未解决
- `stages.md`：追加一行本阶段结果

约束：只读材料，不改实现、不跑游戏、不改存档、不写数据库、不提交。
