# PCM 2026 简体中文汉化

《Pro Cycling Manager 2026》非官方简体中文补丁，附带一批存档/游戏性研究工具。

只替换游戏内置的 **Dansk（丹麦语）** 文本列，英文与其他语言保持原样；不改存档、不破解、不绕过 DRM，请使用正版游戏。

| 项目 | 当前状态 |
| --- | --- |
| 版本 | **v0.8.6-preview** |
| 适配游戏 | Steam Build **26869579**（Windows x64） |
| 译文 | 5435 / 5563（97.7%），125 条刻意保留原样 |
| 字体 | 四档图集（sma / nor / big / 4k），1673 个汉字、25095 个字形 |
| 安装器 | `Install.cmd` / `Check.cmd` / `Repair.cmd` / `Recover.cmd` / `Uninstall.cmd` |
| 运行验证 | 1080p 主菜单、模组、设置、经理模式主页、赛前简报、比赛 HUD 与比赛菜单 |
| 发布包 | [Releases](https://github.com/Aprilfade/pcm2026-zh/releases)（预发布） |

---

## 特性

- **界面与新闻全中文**：菜单、设置、车队/车手信息、比赛 HUD、新闻、教程、锦标赛名称。
- **保留必须原样的文本**：格式模板（`\ \`）、赛事等级代码（`CWT GT`、`2.2U23`）、键位（`Ctrl + PgUp`）、单位（`Mb`、`ms`）等 125 条保持英文，避免游戏逻辑解析出错。
- **字体覆盖**：DLL 字形映射补丁 + 覆盖式 pak，不修改原版 pak。
- **安全安装**：自动备份原版 DLL 到 `PCM26-ZH-Backup-26869579`，安装前校验游戏版本与文件哈希，版本不匹配会拒绝执行。
- **可回滚**：卸载/恢复/中断恢复都有独立入口，不触碰存档。

---

## 玩家安装

1. 从 [Releases](https://github.com/Aprilfade/pcm2026-zh/releases) 下载 `PCM26-ZH-v0.8.6-preview.zip`（**不要**下载 Source code ZIP），完整解压到独立目录。
2. **完全退出游戏**（Steam 可以开着）。
3. 双击 **`Install.cmd`**：自动发现 Steam 游戏目录时确认；否则手动选到游戏根目录（含 `PCM` 的那一层）。
4. 启动游戏 → 设置 → 游戏玩法 → 语言 → 选择 **Dansk（丹麦语）**。
5. 返回主菜单，界面应变为中文；没有变化就重启游戏。
6. 双击 **`Check.cmd`** 可核对安装文件。

详细版见包内 `使用说明.txt` 与 [docs/INSTALL.md](docs/INSTALL.md)。

### 卸载 / 修复

| 场景 | 操作 |
| --- | --- |
| 正常卸载 | 双击 `Uninstall.cmd`，恢复官方原版 DLL |
| Steam 更新后中文变问号 | 双击 `Repair.cmd` |
| 安装中途报错/断电 | 先双击 `Recover.cmd`，必要时 `Uninstall.cmd` |
| 想重装汉化 | 重新双击 `Install.cmd` |

> 游戏更新会覆盖补丁 DLL。版本不匹配时安装器会拒绝，等待对应 Build 的适配版。
> 旧版 DLL 不要复制回新版游戏。

---

## 存档与游戏性研究（可选，非汉化必需）

`tools/` 里除汉化构建外，还有一批对 CDB 存档格式逆向得到的工具。**原则：只写 `.cdb`，绝不改 `.cdi` / `.bkp`**，写前自动备份。

**存档通用**
- `cdb.py` / `extract.py` / `rewrite_riders.py`：CDB 容器、表、字段读写
- `append_row.py`、`trim_table.py`、`truncate_table.py`、`edit_save.py`：加行、删行、改值
- `basedb.py`：世界数据库（OfficialRelease.cdb）按真实列宽读取（u8/u16/u32 混合）

**车队 / 车手 / 合同**
- `buff_team.py`、`add_chinese_riders.py`、`lock_age.py`、`rename_sponsor.py`
- `extend_contracts.py`、`add_rider_contracts.py`、`contract_stats.py`
- `docs/HANDOFF_RIDERS.md`：一次车手批量改造的完整记录

**国家队**
- 建队规则：开档时 `STA_country` 世锦赛名额 > 0 的国家各生成一支；`tools/patch_china_slots.py`
- 邀请规则：每年 1/30 邀请**车队中能力最高车手所属国家**的国家队；`tools/set_national_invite.py`
- 完整证据与用法：[docs/NATIONAL_TEAMS.md](docs/NATIONAL_TEAMS.md)

**赛季挑战（元游戏，v1）**
- 每赛季 3 个挑战（易/中/难），完成发奖金、全失败扣款，奖金写入车队预算
- `tools/season_challenge.py`：`init`（建基线+抽挑战）/ `status`（看进度）/ `settle`（结算）
- 挑战池、判定用的数据表与使用流程：[docs/SEASON_CHALLENGES.md](docs/SEASON_CHALLENGES.md)

**个人模式合同（DLL 补丁，实验性）**
- 原版个人模式签约固定 1 年；补丁改为随机 1–5 年
- 原理、注入代码与风险：[docs/GAMEPLAY_CONTRACTS.md](docs/GAMEPLAY_CONTRACTS.md)

这些属于存档/二进制修改，游戏更新会失效，使用前请备份存档。

---

## 仓库结构

```
Install.ps1 / Launcher.ps1      安装器主体与入口分发
Install.cmd / Check.cmd         玩家入口（安装 / 校验）
Repair.cmd / Recover.cmd        更新修复 / 中断恢复
Uninstall.cmd                   卸载还原
New-Release.ps1                 生成发布 zip
使用说明.txt                     给普通玩家的步骤说明
resources.json                  游戏版本、文件哈希、补丁资源清单
translations/zh-CN.json         译文（5435 条，按英文原文 SHA256 校验）
tools/                          CDB 工具、pak 构建、字体图集、DLL 补丁、发布校验
tests/                          安装/卸载/回滚/恢复测试
docs/                           安装、构建、适配、发布、国家队与游戏性研究
```

仓库**不包含**游戏 DLL、数据库、纹理、字体文件、解压库或存档。

---

## 开发与构建

### 环境

- Python 3.12 x64（`requirements.txt`）
- 原版游戏与 `PCM/Content` 资源（仅构建机需要）
- Oodle 解压库（提取原版 pak 时需要）

### 构建发布包

```powershell
# 1) 生成 payload（DLL 补丁 + 中文字库 + 覆盖 pak）
.\.venv\Scripts\python.exe tools\build.py

# 2) 打包（含安装器、卸载器、使用说明）
powershell -NoProfile -ExecutionPolicy Bypass -File .\New-Release.ps1 `
    -Version v0.8.6-preview -PayloadPath build\payload
```

产物：`build/releases/PCM26-ZH-v0.8.6-preview.zip` 与 `.sha256`。

### 验证

```powershell
# 单元测试（安装、重复安装、卸载、回滚、中断恢复）
.\.venv\Scripts\python.exe -m unittest discover -s tests -v

# 发布包校验（zip 结构、脚本一致、pak 内容、非目标语言列、真实安装/卸载）
.\.venv\Scripts\python.exe tools\verify_release.py `
    build\releases\PCM26-ZH-v0.8.6-preview.zip `
    --original-dll <原版DLL路径> --assets <PCM/Content路径>
```

构建阶段会校验：占位符多重集一致、换行数一致、无 NUL / U+FFFD、译文状态合法。

### 适配新的游戏版本

Steam 更新后需要重新定位 DLL 字体补丁（指令编码会变），流程见 [docs/ADAPTING.md](docs/ADAPTING.md)：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Adapt.ps1 -GamePath "D:\Steam\...\Pro Cycling Manager 2026"
```

---

## 已知限制

- 仅适配 **Build 26869579**；游戏更新后需要重新适配，不承诺自动兼容。
- 1440p / 4K 字体图集只做了离线字形校验，未在对应分辨率实际运行验证。
- 少量专有名词、品牌与代码保留英文。
- 游戏性修改（存档/DLL）属于实验性质，更新游戏会失效，且未覆盖所有存档场景。

---

## 授权与第三方

- 本项目原创工具代码采用 **MIT**（见 `LICENSE`）。
- 游戏资源、游戏文本及翻译涉及的原作品、第三方字体与依赖**不因 MIT 而改变授权**，见 [THIRD_PARTY.md](THIRD_PARTY.md)。
- 游戏 EULA 限制修改与再分发游戏组成部分；公开分发的风险与建议见 [docs/RIGHTS_REVIEW.md](docs/RIGHTS_REVIEW.md)。
- 本项目为非官方作品，与 Nacon / Cyanide 无关，不代表获得授权。

---

## 文档索引

| 文档 | 内容 |
| --- | --- |
| [docs/INSTALL.md](docs/INSTALL.md) | 安装、卸载、恢复的完整步骤 |
| [docs/BUILD.md](docs/BUILD.md) | 从源码构建 |
| [docs/ADAPTING.md](docs/ADAPTING.md) | 游戏更新后的适配流程 |
| [docs/RELEASING.md](docs/RELEASING.md) | 生成安装包与发布 |
| [docs/VALIDATION.md](docs/VALIDATION.md) | 校验项与验证范围 |
| [docs/RIGHTS_REVIEW.md](docs/RIGHTS_REVIEW.md) | 公开发布风险核查 |
| [docs/NATIONAL_TEAMS.md](docs/NATIONAL_TEAMS.md) | 国家队建队与邀请规则（已实测） |
| [docs/GAMEPLAY_CONTRACTS.md](docs/GAMEPLAY_CONTRACTS.md) | 个人模式合同年限 DLL 补丁 |
| [docs/SEASON_CHALLENGES.md](docs/SEASON_CHALLENGES.md) | 季节挑战系统（赛季目标玩法） |
| [docs/HANDOFF_RIDERS.md](docs/HANDOFF_RIDERS.md) | 存档车手改造记录 |
| [docs/RACE_CRASH_NATIONAL_TEAM.md](docs/RACE_CRASH_NATIONAL_TEAM.md) | 一次国家队插入导致的 3D 崩溃分析 |
| [CHANGELOG.md](CHANGELOG.md) | 更新记录 |

---

## 仓库

- 本仓库：<https://github.com/Aprilfade/pcm2026-zh>
- 发布包：<https://github.com/Aprilfade/pcm2026-zh/releases>
- 上游：<https://github.com/huolianJiao/pcm2026-zh>

欢迎提交 Issue / PR；改动前请读 [CONTRIBUTING.md](CONTRIBUTING.md)。
