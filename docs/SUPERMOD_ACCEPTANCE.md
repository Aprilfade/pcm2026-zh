# PCM26 超级 Mod v0.1.0 验收记录

基线：2027-01-01，Windows / Steam Build **27476508**。
默认发布包 `PCM26Super_P.pak` 仅含 challenge v2.0.0 和 nego v1.4.0。

本表汇总既有记录，未重跑测试。直接证据仅覆盖记录所列包和步骤；强推断有间接依据，假设尚需验证，未解决表示缺少结论或实现。缺少对应记录的细项标「待证」。

## 验收矩阵

| 项目 | 证据 | 等级 |
| --- | --- | --- |
| 全量单测 | 2027-01-01 16:40，`unittest discover -s tests` **195/195 通过**（`build/_utest_after_b26b27.log`，544s）。 | 直接 |
| 模块组合矩阵 | `tests/test_module_combos.py`（2 项）：7 个模块全部 127 个非空子集完整 `assemble` 通过；模块 id 顺序、组合内 SID 两两不相交、`0x3330F8` 链按 id 排序（仅 nego 时不挂链）、127 个组合的 pak SHA-256 两两不同；`load_modules(['all'])` 七模块、默认仍 `['challenge','nego']`。 | 直接 |
| 模块注册表 | `3595ed76`，`tests/test_registry.py`（5 项）：`supermod/modules/__init__.py` 新增 `DEFAULT_MODULES=("challenge","nego")`、`registry()`、`create(name, preset)`、`all_names()`、`UnknownModuleError`；`build_super.load_modules` 改查注册表，默认双模块 pak SHA-256 仍为 `6746cd2e…80585d8`。 | 直接 |
| 共享服务层字节码对照 | `b2994b88`，`tests/test_services_equiv.py`（8 项）：对照 `news_row`、`news_tag`、`sentinel_find`、`sentinel_skip_current`、`sentinel_write`、`db_sync`、`budget_set` 7 个发射器的字节码形状、栈中性、分支语义及调用顺序；常量纠正为 `EXT_JOIN_SZ_FIND=236`、`EXT_JOIN_SZ_GET=241`。 | 直接 |
| 七模块同包 | `tests/test_all_modules.py`（5 项）：challenge + nego + config_tweak + rider_edit + rider_radar + skill_assist + training_assist 同包；`0x3330F8` 六环链按 id 排序（challenge → config_tweak → rider_edit → rider_radar → skill_assist → training_assist），每环跳转与蹦床字节 `4aaf38000014fd303300` 正确；7 个模块 sids 两两不相交；两次构建一致；默认双模块 pak sha 仍 `6746cd2e…80585d8`。`build_super.py` 支持 `--module config_tweak|skill_assist|training_assist|rider_radar|rider_edit` 与 `--module all`。 | 直接 |
| `rider_edit` 属性编辑 | `tests/test_rider_edit.py`（9 项）：配置校验（`rider_id` 正整数/唯一、`enabled` 0/1、10 个 `charac_i_*`/`limit_i_*` 字段、值 0..85、数组/单对象）、禁用零分配、三模块同包 SID 隔离、`0x3330F8` chain、块内 `EXT_JOIN_I_SET`×2 + `EXT_DB_SYNC`×1 + `EXT_JOIN_I_GET`×2、确定性构建。`docs/NATIVE_RIDER_EDIT.md` 取证：表选择器 `0xBFF`（`global[0x377]`）、10 列选择器（`dll_col_map.json` 双证）、`key` 模式写（`global[0x282]=(2,1)`）、`EXT 246` 四参（原写 VM `0x27E929`）。行键=`IDcyclist` 为强推断。 | 直接（列/调用）/ 强推断（行键） |
| `rider_radar` 只读快照 | `tests/test_rider_radar.py`（9 项）：`supermod/modules/rider_radar.py` 配置校验（`rider_id` 正整数 / `enabled` 0/1 / 重复键 / 未知字段）、禁用零分配、三模块同包与 SID 隔离、`0x3330F8` chain、块内 5 个 EXT 调用（1145/1147/1287/1034/856）字节。参数是车手 ID 属**假设**（未实机）；不写库。 | 直接（测试）/ 假设（语义） |
| 训练排程写入取证 | `docs/NATIVE_TRAINING_WRITE.md`：EXT 1297–1302 argc `1/1/2/2/2/3` 与参数顺序、`0xDA08` 原生读/写均为索引模式第 0 行、`EXT 248 Join_szSet` 4 参；`Training::NotifyLoadGame`/`NotifySaveDbServer` 解码/编码链；结论：直接写 `0xDA08` 可能被旧训练对象覆盖，**证据不足，暂不做训练规划器**。 | 直接（编号/调用）/ 未解决（重载时序） |
| `training_assist` 训练排程 | `tests/test_training_assist.py`（5 项）：`supermod/modules/training_assist.py` 与 `supermod/training_assist.json` 覆盖排程字符串编解码、配置校验及 opt-in 接入 `0x3330F8` 的 `wrap` 链。块值 `0..4`、槽数 `0..9`、槽值 `0..12` 对应字符 `'0'..'<'`；`'B0000'` 为块 3、4 个槽，`'I0'` 为块 4、1 个槽。行键与 EXT 1297–1309 参数语义未解决，不写 `DYN_procyclist.value_bitfield_training`（`0xDA08`）。 | 直接 |
| nego 独立构建器等价对照 | `tests/test_nego_module.py`（4 项）：双模块包共 5 个钩子；nego 的 5 个块、4 处字节补丁及 `0x4279D2` 的 `patch_jump`（96 字节，填充 `0x01`）均与 `nego-mod/build_nego_mod.py` 对照相符。nego 的 80 槽 env 池相对 `clean_env_pool` 起点整体平移（67 个具名键 + `BONUS`），与 challenge 池零交集。5 个块经 `Asm.finish(base)` 重定位后逐字节一致；两次构建的双模块 pak SHA-256 均为 `6746cd2e…80585d8`。 | 直接 |
| 三档预设字节等价 | `e3329861`、[框架说明第 4、5 节](../supermod/README.md)：`standard`、`easy`、`hard` 均按拆分后的处理器和蹦床对照 challenge 独立版；nego 按融合槽位和基址逐块对照。不是整包逐字节相同。 | 直接 |
| 双模块 pak 确定性 | 多次 `python supermod/build_super.py --out build/super-dist` 输出 `6746cd2e…80585d8` 完全一致（本机复跑 + `build/_super_*.log`）。 | 直接 |
| 实机 E2E：经理仪表盘 | 双模块 `PCM26Super_P.pak`（`night_super`）：载入 `Career_2` 进入经理仪表盘，`0x3330F8` 链正常，`build/verify_runtime/night_super/05_load.png`，日志无新增 ASSERT。 | 直接 |
| 实机 E2E：个人多队草稿恢复 | 独立包（`night_v14`）截图 22、26：Decathlon/UAE 分别恢复 340000/475000 互不覆盖；双模块包（`night_super`）截图 15–24：续约→角色→年限→薪资→签约费页取消→取消→再续约，直接恢复谈薪页（400000/340000/耐心40/兴趣110），退出后 `0xAFF` 草稿行 ID1（车手5159/队3/状态9/月薪340000/2年/耐心40）落盘。 | 直接 |
| 实机 E2E：原生签约 | 同一记录截图 27–28：UAE 新合同 ID 4，`fkIDnextcontract=4`。该次记录另见报价行残留、签约费记录和通知缺失；修正后的同包复验待证。 | 直接 |
| 实机 E2E：0 新增 ASSERT | 独立包（`night_v14b`）与双模块包（`night_super`，经理+个人两次启动）日志断言与基线一致：仅原版自带 5 条启动项 + folderpath + DirtyFix 两行，无合同/仪表盘/钩链相关新增断言。 | 直接 |
| 双模块同包草稿恢复 | 已实机（`night_super`，见上两行）；另 `0x3330F8`（challenge）与 4 个 nego 钩子共存于同一 pak、同次运行两模式均正常。 | 直接 |
| 安装器：真实 PowerShell 中文路径演练 | `d15685ed` 记录真实 PowerShell 安装、卸载端到端演练，对应 `tests/test_super_installer.py`；中文路径样例和结果待证。 | 直接（演练） |
| 发布 ZIP 校验 | `3a1b2490` 记录离线验证通过。[打包器](../supermod/build_release.py) 回读 ZIP，核对条目、文件内容、版本、Build、模块列表和 pak 哈希，再生成校验文件。 | 直接 |
| 多模块 `wrap` 链 | 默认 `0x3330F8` 链只有 challenge；`config_tweak`、`rider_edit`、`rider_radar`、`skill_assist`、`training_assist`（均为 0.1.0）按需接入（opt-in），按模块 id 排序成六环链；`config_tweak` 写 `GAM_config`、`rider_edit` 写 `DYN_cyclist` 属性，其余只读。 | 直接 |
| 冲突检测 | `e3329861`、框架说明第 2 节：装配时拒绝重复接管 `replace`、钩子与补丁区间重叠、字符串槽越权或超长。 | 直接 |
| **实机：五模块全开包（当时 `--module all`，尚未含 `rider_radar`）+ config_tweak 写 GAM_config** | `night_all`（`--module all` 包 `102e1046…c4f`，2027-01-01 14:09–14:14）：载入 `Career_2` 进生涯主页（四环 wrap 链）正常；退出后存档 `GAM_config` 第 0 行 `gene_i_racePrime` 3→**2**、`gene_i_sprints` 3→**1**，未配置列不变（3/3/3/1）；载入期仅基线断言。截图 `build/verify_runtime/night_all/`。 | 直接 |
| **实机：五模块全开包（同上）+ 完整签约链路** | `night_all`：`ProCyclist_NegoDemo` 续约→Decathlon→重要车手→2 年→谈薪 400000/340000→签约(25000)→弹「提交，把合同交回吧。」→退出。存档：`0xAFF` 报价 0 行、team3 预算 11026000→11001000、`GAM_procyclist_data` 新增 25000、新合同 ID4 team3 340000 2029–2030 `iRole=4`、`fkIDnextcontract=4`；日志 `COMPLETED ACHIEVEMENT`。 | 直接 |
| 实机：退出期断言 | `night_all`/`night_all2` 三次自动运行在退出确认被其它程序抢前台后出现 `DestroySystem END` 后 1 条 `IsValidComponent ... will be deleted`；复验（`night_all2`）：点退出图标后**不点确认静置 30 s** 游戏保持运行且无该断言，与无 PCM26 Mod 基线一致（基线静置 100 s 亦不退出）。疑为前台被抢占下的自动化时序工件；正常手动退出未复现/未证。 | 未解决（低风险） |

实机来源：`night_v14`/`night_v14b`（独立 `PCM26Nego_P.pak`，见 `build/research_notes/2027-01-01_nego_v14_实机E2E.md`）、`night_super`（双模块 `PCM26Super_P.pak`，截图在 `build/verify_runtime/night_super/`）与 `night_all`（五模块全开包，见 `build/research_notes/2027-01-01_night_all_五模块实机E2E.md`，截图在 `build/verify_runtime/night_all/`）；测试与构建日志在 `build/_utest_*.log`、`build/_super_*.log`。

## 发布校验值

| 来源 | SHA-256 |
| --- | --- |
| `build/super-dist/manifest.json` 中的 `pak_sha256` | `6746cd2ea319739b8a917a49f99dbec1b1e2d0d629d2f3483860a03dd80585d8` |
| `build/releases/PCM26-Super-Mod-v0.1.0.zip.sha256` | `c1f5f764b212ea9bd00362bbd588b8a2d5e8d0c1599a5be3c438d4204143c5ee` |

## 待办清单

- [ ] 跨月、跨季复核草稿有效性、次年合同生效和挑战年度重置。
- [x] `config_tweak` 实机写入并落盘（`night_all`：racePrime 3→2、sprints 3→1）
- [ ] `skill_assist` / `training_assist` / `rider_radar` / `rider_edit` 单独实机（`rider_radar` EXT 参数是否车手 ID、`rider_edit` 的 `IDcyclist` 行键先确认；`rider_edit` 写后资料页是否即时刷新）
- [ ] 训练排程写入后续：`docs/NATIVE_TRAINING_WRITE.md` 的下一步（周起点/技能槽数/写后时序闭合后再做写模块）
- [ ] 正常手动（非自动化）退出复验 `IsValidComponent` 断言是否复现（自动化静置复验：不退出、无断言，与基线一致）
- [ ] 将 nego 私有调用点（`emit_news`、预算扣款、奖金记录）迁移到共享服务层，保留处理器字节对照。
