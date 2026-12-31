# AGENTS.md — PCM 2026 汉化 & 派蒙助手

> 本文件供 Codex 及其他编码 Agent 自动读取。若与 `README.md` / `docs/` 冲突，以文档为准并更新本文件。

## 项目一句话

《Pro Cycling Manager 2026》非官方简体中文补丁 + 派蒙助手（个人模式赛事悬浮窗、经理模式助手、实时战术面板、存档/游戏性研究工具）。
汉化只替换游戏内 **Dansk（丹麦语）** 文本列，英文及其他语言保持原样；不改存档、不破解、不绕过 DRM。

## 关键版本

- 汉化：**v0.8.6-preview**；助手：**v2.11**
- 适配游戏：Steam Build **26869579**（Windows x64）
- 译文：5435 / 5563（97.7%），125 条刻意保留原文
- 环境：Windows x64、**Python 3.12 x64**、Windows PowerShell 5.1

## 目录地图

| 路径 | 内容 |
|---|---|
| `tools/` | 主工具集（约 175 个 .py）；`build.py` 为构建入口；`pcm26_paths.py` 统一存档路径探测 |
| `translations/zh-CN.json` | 译文（`idloc`、`strid`、`source_sha256` 必须保留） |
| `resources.json` | 当前游戏版本的资源/补丁位置绑定（**不能只改哈希绕过版本检查**） |
| `docs/` | `BUILD.md`、`VALIDATION.md`、`INSTALL.md`、`ADAPTING.md`、`RELEASING.md` 等 |
| `nego-mod/` | 个人模式原生解约与合同谈判 VM Mod（v1.3.0，覆盖 `PCM.cxe`，与 `challenge-mod/` 互斥） |
| `challenge-mod/` | 经理模式原生赛季挑战 VM Mod（v0.1.0，覆盖 `PCM.cxe`，见 `challenge-mod/README.md`） |
| `tests/` | `test_project.py`、`test_recovery.py`、`test_nego_mod.py`、`test_challenge_mod.py`（unittest） |
| `paimon-assistant/` | 助手源码、工具副本、`README.md`（v2.x 功能与限制） |
| `unreal/` | UE 资源/工程相关 |
| `build/`、`build-*/`、`dist/`、`packs/` | 构建产物与缓存（已 gitignore，不入库） |
| `docs/lachis-editor-zh` | 存档编辑器相关文档 |

## 构建（见 docs/BUILD.md）

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe tools\build.py --game "D:\SteamLibrary\steamapps\common\Pro Cycling Manager 2026" --oodle "D:\Tools\oodle-data-shared.dll"
```

- 构建严格校验原版 DLL 与 14 项资源 SHA256；**不会覆盖游戏文件**，产物在 `build/payload`。
- `build` 已存在时构建会拒绝覆盖：先改名保存再重跑。
- 可额外传 `--original-dll "…\GameCyclingDLL_Master.original.dll"`（需持有经校验的原版备份）。
- 不支持 `python -O`（会禁用完整性断言）。
- 字体：Microsoft YaHei UI 粗体，0.68 比例；字体文件不随源码分发。
- Oodle 解压 DLL：需自行准备有权使用的 64 位库（导出 `OodleLZ_Decompress`），用 `--oodle` 指定；**项目不附带、不自动下载**。

安装：
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Install.ps1 -GamePath "D:\SteamLibrary\steamapps\common\Pro Cycling Manager 2026"
```

## 测试

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## 硬性约束（务必遵守）

1. 汉化只替换丹麦语文本列；不修改存档、不破解、不绕过 DRM。
2. 保留 125 条必须原样的文本（格式模板、赛事等级代码、键位、单位等）。
3. 不修改原版 pak；字体以 DLL 字形映射补丁 + 覆盖 pak 方式实现。
4. 安装前自动备份原版 DLL 到 `PCM26-ZH-Backup-26869579`，版本不匹配会拒绝执行。
5. `resources.json` 只对应当前游戏版本；新版本需重新分析 DLL 补丁位置与资源结构。
6. 文件编码统一 UTF-8（Windows 控制台显示乱码时用 `[System.IO.File]::ReadAllText(path,[Text.Encoding]::UTF8)`）。
7. 大文件/二进制不入库：`build/`、`build-*/`、`.venv*/`、`dist/`、`*.dll|*.pdb|*.pak|*.zip` 已在 `.gitignore`。
8. 不运行游戏、不篡改游戏运行内存/存档来做验证（静态/离线验证优先）。

## 路径与存档

- 存档路径统一由 `tools/pcm26_paths.py` 探测：扫描 `%APPDATA%\Pro Cycling Manager 2026\Cloud\*`，自动选最新 Career 账户；
- 可用环境变量覆盖：`PCM26_CLOUD_DIR`、`PCM26_SAVE`。
- 游戏目录示例：`D:\Steam\steamapps\common\Pro Cycling Manager 2026`（以本机实际为准）。

## 逆向分析子项目（只读静态）

- 目录：`build\` 下（被 gitignore，**仅本机可见/不随仓库**）：
  - `build\CODEX_HANDOFF_Phase135.md` — 总快照（PCM26 主动解约/FireStaff 脚本链）
  - `build\PDB_Phase1..135_Report.md` — 各阶段证据报告
  - `build\pcm_cxe_chk.bin` — 解压后的 Chk（代码/全局/外函数表），可由脚本重新生成
- 工作纪律：纯静态、只读；不运行游戏、不用外部调试器、不调用游戏原生接口、不修改存档/数据。
- 结论必须标注：直接证据 / 强推断 / 假设 / 未解决；不要猜表名/列名；不要只凭数值相等下结论。

## 常见任务指引

- 改译文：编辑 `translations/zh-CN.json` 的 `zh`，保留 `idloc`/`strid`/`source_sha256`。
- 原生机制研究：先读 `docs/NATIVE_RESEARCH_DIGEST.md`（M/N 两批结论 + 295 条 EXT 表 + 1397 条符号 RVA 表 + 坑 + 桥接对账），**别全量重扫** `pcm32/native` 的 4000+ 篇；摘录脚本在 `tools/native_digest/`；桥接候选直接调 `tools/native_digest/bridge_query.py`（数据 `bridge_reconciled.json`/`.tsv`）。
- 新增游戏性工具：放到 `tools/`，存档路径用 `pcm26_paths.py`，错误日志写 `build/gui_error.log`。
- 发布：见 `docs/RELEASING.md` 与 `New-Release.ps1` / `Publish-Release.ps1`；`dist/` 与 exe 不入库（走 GitHub Releases）。
- 助手功能与限制：见 `paimon-assistant/README.md`（AI 驾驶为实验性，不保证稳定）。

## 变更后检查

```powershell
git status --short
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```
