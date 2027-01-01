# 超级 Mod v0.1.0 使用与实机验证手册

> 适用 Steam Build **27476508**（游戏 1.12.0.706）。本地发布包：`build/releases/PCM26-Super-Mod-v0.1.0.zip`（**尚未发布 GitHub Release**）。
> 设计/构建细节见 [`supermod/README.md`](../supermod/README.md)、[`supermod/RELEASE_NOTES.md`](../supermod/RELEASE_NOTES.md)、[`supermod/AUTHORING.md`](../supermod/AUTHORING.md) 与 [`docs/SUPERMOD_ACCEPTANCE.md`](SUPERMOD_ACCEPTANCE.md)。

## 1. 这是什么

超级 Mod = **一个 `PCM26Super_P.pak`**（覆盖 VM 脚本 `PCM.cxe`），取代互斥的独立包。

- **默认包**（`build_super.py` 默认）：`challenge` v2.0.0（经理模式赛季挑战）+ `nego` v1.4.0（个人模式解约与合同谈判）。
- **opt-in 原型**（默认包不含，需 `--module` 启用；`config_tweak` 写 `GAM_config`、`rider_edit` 写 `DYN_cyclist` 属性，其余只读）：`config_tweak`、`skill_assist`、`training_assist`、`rider_radar`、`rider_edit`。
- 默认双模块 pak 的 SHA-256 为 `6746cd2ea319739b8a917a49f99dbec1b1e2d0d629d2f3483860a03dd80585d8`（多次构建一致）。

## 2. 安装 / 卸载

1. 完全退出游戏，解压 `PCM26-Super-Mod-v0.1.0.zip` 到独立目录（8 个条目：`payload/PCM26Super_P.pak`、`manifest.json`、`install_super.ps1`、`uninstall_super.ps1`、`一键安装.bat`、`一键卸载.bat`、`README.md`、`LICENSE`）。
2. 双击 `一键安装.bat`（等价 `powershell -File install_super.ps1 -GamePath "<游戏目录>"`；不带 `-GamePath` 时自动探测 Steam 库）。
3. 安装器校验：Steam BuildID 必须是 `27476508`、pak 哈希必须等于 `manifest.json` 的 `pak_sha256`、游戏未运行；把已有 `PCM26Nego_P.pak` / `PCM26Challenge_P.pak` 备份到解压目录 `backup/` 后移除，只装 `PCM26Super_P.pak`，并写 `install_state.json`。
4. **保留解压目录**（含 `install_state.json` 与 `backup/`）：卸载时退出游戏后双击 `一键卸载.bat`（或 `install_super.ps1 -Uninstall`），只删除哈希匹配的自家 pak 并恢复备份。

注意：不要与其它覆盖 `PCM.cxe` 的脚本 Mod（如旧 `PCM26VmPoc_P.pak`）同时放进 `~mods`。

## 3. 五个 opt-in 模块怎么用

共同点：在 `supermod/<模块名>.json` 改配置 → 用 `--module <名字>` 重新构建 → 把新的 `PCM26Super_P.pak` 放进 `~mods`。启用后在 `New_Main_Page_Dashboard` 的 `0x3330F8` `wrap` 钩子触发（进生涯/经理主页时；按模块 id 排序串成链）。

| 模块 | 配置 | 生效 | 写库？ | 实机 |
| --- | --- | --- | --- | --- |
| `config_tweak` | `supermod/config_tweak.json` | 把 `GAM_config`（表 `0x3BFF`）第 0 行的整数列改为指定档位（仅当值不同才写），随后 `DB_SYNC` | **是**（唯一写库的 opt-in） | 已验（见 §4） |
| `skill_assist` | `supermod/skill_assist.json`：`{"snapshot_pcomp": 0/1}` | 个人车手单人模式（`IsInProCyclistSoloMode`）下把 `EXT 1271 GetProCyclistPcomp` 结果写入私有 env 键 | 否（只读） | 未单独验 |
| `training_assist` | `supermod/training_assist.json`：`{"program": "B0000I0"}` | 校验排程编码合法，把总槽数写入私有 env 键 | 否（不写 `0xDA08`） | 未单独验 |
| `rider_radar` | `supermod/rider_radar.json`：`{"rider_id": 5159, "enabled": 1, "show": 1}` | 对配置的车手 ID 调 5 个只读 EXT（`1145` 疲劳 / `1147` 新鲜度 / `1287` 士气 / `1034` 人气 / `856` 满意），结果写入 5 个私有 env 键；`show=1` 时再弹原生消息框显示 5 个数值 | 否（只读） | 未验（参数是车手 ID 属**假设**） |
| `rider_edit` | `supermod/rider_edit.json`：`{"rider_id": 5159, "charac_i_plain": 85, "limit_i_plain": 85}`（或数组多车手） | 进生涯主页时对配置车手按主键写 `DYN_cyclist` 的 `charac_i_*`（当前值）/`limit_i_*`（上限），值 0..85，不同才写，末尾 `DB_SYNC` | **是**（写车手属性列） | 未验 |

### config_tweak

`supermod/config_tweak.json` 是「列名 → 档位」的对象（默认 `{"gene_i_racePrime": 2, "gene_i_sprints": 1}`），允许的列与范围（来自 `config_tweak.py` 的 `FIELDS`，逐列证据偏移见其注释）：

| 字段 | 列 | 范围 | 含义（游戏设置项） |
| --- | --- | --- | --- |
| `gene_i_racePrime` | `0x3B24` | 0–5 | 奖金倍率档 |
| `gene_i_sponsorsGoal` | `0x3B25` | 0–3 | 赞助目标难度 |
| `gene_i_timeTrial` | `0x3B26` | 0–3 | 计时赛难度 |
| `gene_i_sprints` | `0x3B27` | 0–3 | 冲刺难度 |
| `gene_i_transfert` | `0x3B28` | 0–3 | 转会档位 |
| `gene_i_caracProgressSpeed` | `0x3B2E` | 2–5 | 车手成长速度 |

- 省略的列保持不动（不会写）。`gene_f_*` 浮点列**未解决**（原版走 EXT 247 浮点写，整数位模式未证实）→ 配置里出现会直接 `BuildError` 拒绝。
- 写入方式：对 `GAM_config` 先 `Join_GetNumRows` 确认表非空（不建行），再按 `0x281` 索引模式 `Join(0x3BFF, 1, 0)` 取第 0 行、`Join_iGet` 比较、不同则 `Join_iSet` 写回，最后 `DB_SYNC`。
- 改完重跑：`python supermod/build_super.py --out build/super-dist --module challenge --module nego --module config_tweak`。

### skill_assist

- 配置唯一字段 `snapshot_pcomp`，整数 `0` 或 `1`；`0` 时不占资源、不挂钩子。
- 启用时：若 `IsInProCyclistSoloMode` 为真（`icall 0x92E5C`），调用 `EXT 1271`（0 参）读当前 PComp，经 `itoa` 写入 1 个私有 env 键。
- **未解决**：`DYN_procyclist.value_i_pcomp (0xDA01)` 的行键、`EXT 1270` 参数语义、技能 ID 枚举（1275/1276）→ 不做加点/买技能/写库。

### rider_radar

- 配置 `rider_id`（正整数）+ `enabled`（0/1）+ `show`（0/1；默认 1）。`enabled=0` 时不占槽不挂钩；`show=0` 只写环境键不弹框；`show=1` 在仪表盘写完后弹一个原生消息框（标签：疲劳/新鲜度/士气/人气/满意度）。
- [直接] EXT 1145/1147/1287/1034 的编号与 argc=1 来自 `docs/NATIVE_RESEARCH_DIGEST.md` §3.2；[假设] 参数是车手 ID；[未解决] `856` 属经营类、`1034` 的返回是否适合按整数读，进游戏前需要确认。只读不写库。

### rider_edit

- 可配置 5 对列（列名↔选择器）：`charac_i_plain` `0xB22` / `limit_i_plain` `0xB24`、`charac_i_mountain` `0xB25` / `limit_i_mountain` `0xB27`、`charac_i_timetrial` `0xB2E` / `limit_i_timetrial` `0xB30`、`charac_i_sprint` `0xB34` / `limit_i_sprint` `0xB36`、`charac_i_hill` `0xB43` / `limit_i_hill` `0xB45`；值 0..85（先写上限、再写当前值）；浮点潜力 `0xBA1` 不写。
- 行键：`IDcyclist`（`key` 模式 Join，`global[0x282]=1`），对不存在的车手行不创建。证据与未解决项见 `docs/NATIVE_RIDER_EDIT.md`。写后 `DB_SYNC`；**未解决**：车手资料页是否即时刷新（可能需重开车手页）。

### training_assist

- 配置唯一字段 `program`（字符串）：每组 = 头字符 `chr(32 + 块值*10 + 槽数)` + `槽数` 个槽字符 `chr(48 + 槽值)`；块值 0–4、槽数 0–9、槽值 0–12（字符 `'0'`..`'<'`）。例：`'B0000'` = 块 3、4 槽全 0；`'I0'` = 块 4、1 槽值 0。空字符串 = 不启用。
- 启用时在 `0x3330F8` 把 `program` 的总槽数写入 1 个私有 env 键；**不写** `DYN_procyclist.value_bitfield_training (0xDA08)`（行键与 EXT 1297–1309 参数语义未解决）。

## 4. 构建命令

```powershell
# 默认双模块（challenge + nego）→ build/super-dist，sha 应为 6746cd2e…80585d8
PYTHONUTF8=1 .venv/Scripts/python.exe -X utf8 supermod/build_super.py --out build/super-dist

# 启用 opt-in（--module 可重复）
PYTHONUTF8=1 .venv/Scripts/python.exe -X utf8 supermod/build_super.py --out build/super-all-dist --module all

# challenge 预设 / 自定义版本、pak 名
... --preset easy|standard|hard  --version 0.1.0  --pak-name PCM26Super_P.pak
```

注册表在 `supermod/modules/__init__.py`（`DEFAULT_MODULES` / `registry()` / `create()` / `all_names()`）；`--module all` = challenge + nego + config_tweak + rider_edit + rider_radar + skill_assist + training_assist（七模块）。注意：`build/super-all-dist/PCM26Super_P.pak` 的 SHA-256 `102e1046…c4f` 是**加 `rider_radar`/`rider_edit` 之前的旧包**，换模块后需重新构建。

## 5. 实机验证清单（维护者照做）

准备：`build/verify_runtime/overnight.ps1 -Action backup -Tag night_xxx` 备份存档与 `~mods` 中的 `PCM26*.pak`（校验 SHA256）；通关后 `-Action restore -Tag night_xxx` 还原，并把 `~mods` 还原为原状。

| 步骤 | 预期 | 已验 |
| --- | --- | --- |
| 装默认双模块包，经理模式载入 `Career_2` 进生涯主页 | 仪表盘 `0x3330F8` 链正常，无新增 ASSERT | 是（`night_super`） |
| 个人模式载入 `ProCyclist_NegoDemo` → 车手 → 续约（`0x3330F8` 之外的 nego 钩子） | 选队→角色→年限→谈薪→签约弹窗，草稿可恢复 | 是（`night_super` 草稿恢复；`night_v14b` 独立包签约全链路） |
| **五模块全开包** + 经理 `Career_2` | 生涯主页正常；退出后 `GAM_config` 对应列被改写并落盘 | **是（`night_all`，见下）** |
| **五模块全开包** + 个人 `ProCyclist_NegoDemo` 完整签约 | 弹「提交，把合同交回吧。」；退出后报价行清零、预算扣签约费、记录行写入、新合同 `iRole` 校准、`fkIDnextcontract` 指向新合同 | **是（`night_all`，见下）** |
| 日志断言 | 仅基线：启动 5 条（1 条 stat + 2 条 fnPostMessage + 2 条 fnGetId）、`folderpath does not exist`、车手页 `DIRTY FIX` 两行 | 基本是，退出期见下注 |

### 已完成的实机：`night_all`（2027-01-01 14:09–14:14，五模块全开包 `102e1046…`）

- **config_tweak 生效并落盘**：载入 `Career_2` 进生涯主页后退出；存档 `GAM_config` 第 0 行 `gene_i_racePrime` **3 → 2**、`gene_i_sprints` **3 → 1**，未配置的 `sponsorsGoal/timeTrial/transfert/caracProgressSpeed` 保持原值（3/3/3/1）。启动断言仅基线。
- **五模块同包完整签约链路通过**：`ProCyclist_NegoDemo` → 续约 → Decathlon CMA CGM Team（预算 11,026,000、兴趣 110）→ 角色「重要车手」→ 2 年 → 谈薪 400000/340000 → 签约确认（签约费 25000）→ 弹窗「提交，把合同交回吧。」→ 确定 → 退出。存档核对：
  - `DYN_contract_cyclist_offer` 报价行 **0**（签约行已清）；
  - `DYN_team` id 3 预算 **11,026,000 → 11,001,000**（−25000）；
  - `GAM_procyclist_data` 新增行 value **25000**；
  - 新合同 `IDcontract_cyclist=4`：team 3、月薪 **340000**、`iRole=4`（重要车手）、2029–2030；车手 `fkIDcontract=1`、`fkIDnextcontract=4`；
  - 日志出现 `COMPLETED ACHIEVEMENT`（签约成就）。
- **退出期额外断言（复验后仍未定性）**：三次自动化运行里，退出确认点击前前台被其它桌面程序抢走（`steamwebhelper.exe` / `WorkBuddy-app.exe` / `GamePP.exe`），随后游戏自行退出并保存，日志末尾在 `DestroySystem END` 之后多 1 条 `Gui_Component.cpp(0444) IsValidComponent ... will be deleted`。
- **复验（`night_all2`，14:19–14:30）**：五模块包载入 `Career_2` → 点退出图标 → **不点确认静置 30 s**：游戏保持运行、无该断言，与**无任何 PCM26 Mod 的基线**行为一致（基线同样静置 100 s 不退出）。故断言出现在「退出对话框打开期间前台被反复抢占 / 重新置前」的自动化时序下，与 Mod 逻辑无关的可能性大；**正常手动退出是否复现仍待证**（记为未解决，不影响功能结论）。

## 6. 已知限制

- 五个 opt-in 原型中，`skill_assist` / `training_assist` / `rider_radar` / `rider_edit` 尚未实机；`config_tweak` 仅验过默认配置两列。`rider_radar` 的 EXT 参数语义是假设、`rider_edit` 的行键是强推断，上机前先确认。
- `config_tweak` 浮点列（`gene_f_*`）未解决、被拒绝；`training_assist`/`skill_assist` 未做任何写库。
- nego 仍有 3 处私有调用点未迁共享服务层（`emit_news`、签约预算扣款、奖金记录）。
- 尚未发布 GitHub Release；发布前建议补完「正常确认退出复验」与「opt-in 四原型各自实机」。
- 训练排程写入：`docs/NATIVE_TRAINING_WRITE.md` 已查清 EXT 1297–1302（argc 1/1/2/2/2/3）与 `0xDA08` 原生索引读写的证据，但直接写列可能被旧训练对象覆盖、写后重载时序未闭环 → 暂不做「训练规划器」写模块。
- 与独立包 `PCM26Nego_P.pak` / `PCM26Challenge_P.pak` 互斥（安装器负责备份/恢复）。
