# PCM26 超级 Mod v0.1.0 验收记录

基线：2027-01-01，提交 `f9ca6585`，Windows / Steam Build **27476508**。
默认发布包 `PCM26Super_P.pak` 仅含 challenge v2.0.0 和 nego v1.4.0。

本表汇总既有记录，未重跑测试。直接证据仅覆盖记录所列包和步骤；强推断有间接依据，假设尚需验证，未解决表示缺少结论或实现。缺少对应记录的细项标「待证」。

## 验收矩阵

| 项目 | 证据 | 等级 |
| --- | --- | --- |
| 全量单测 | 148 项：2027-01-01 全量复跑 `unittest discover -s tests` **148/148 通过**（`build/_utest_after_b11.log`，175s）；此前 131 项（`_utest_after_b9.log`）、config_tweak 9 项、skill_assist 8 项亦各自单独复跑通过。 | 直接 |
| 三档预设字节等价 | `e3329861`、[框架说明第 4、5 节](../supermod/README.md)：`standard`、`easy`、`hard` 均按拆分后的处理器和蹦床对照 challenge 独立版；nego 按融合槽位和基址逐块对照。不是整包逐字节相同。 | 直接 |
| 双模块 pak 确定性 | 多次 `python supermod/build_super.py --out build/super-dist` 输出 `6746cd2e…80585d8` 完全一致（本机复跑 + `build/_super_*.log`）。 | 直接 |
| 实机 E2E：经理仪表盘 | 双模块 `PCM26Super_P.pak`（`night_super`）：载入 `Career_2` 进入经理仪表盘，`0x3330F8` 链正常，`build/verify_runtime/night_super/05_load.png`，日志无新增 ASSERT。 | 直接 |
| 实机 E2E：个人多队草稿恢复 | 独立包（`night_v14`）截图 22、26：Decathlon/UAE 分别恢复 340000/475000 互不覆盖；双模块包（`night_super`）截图 15–24：续约→角色→年限→薪资→签约费页取消→取消→再续约，直接恢复谈薪页（400000/340000/耐心40/兴趣110），退出后 `0xAFF` 草稿行 ID1（车手5159/队3/状态9/月薪340000/2年/耐心40）落盘。 | 直接 |
| 实机 E2E：原生签约 | 同一记录截图 27–28：UAE 新合同 ID 4，`fkIDnextcontract=4`。该次记录另见报价行残留、签约费记录和通知缺失；修正后的同包复验待证。 | 直接 |
| 实机 E2E：0 新增 ASSERT | 独立包（`night_v14b`）与双模块包（`night_super`，经理+个人两次启动）日志断言与基线一致：仅原版自带 5 条启动项 + folderpath + DirtyFix 两行，无合同/仪表盘/钩链相关新增断言。 | 直接 |
| 双模块同包草稿恢复 | 已实机（`night_super`，见上两行）；另 `0x3330F8`（challenge）与 4 个 nego 钩子共存于同一 pak、同次运行两模式均正常。 | 直接 |
| 安装器：真实 PowerShell 中文路径演练 | `d15685ed` 记录真实 PowerShell 安装、卸载端到端演练，对应 `tests/test_super_installer.py`；中文路径样例和结果待证。 | 直接（演练） |
| 发布 ZIP 校验 | `3a1b2490` 记录离线验证通过。[打包器](../supermod/build_release.py) 回读 ZIP，核对条目、文件内容、版本、Build、模块列表和 pak 哈希，再生成校验文件。 | 直接 |
| 多模块 `wrap` 链 | `257978b3` 记录启用 `config_tweak` 后形成两环链；默认清单的仪表盘链只有 challenge，不含该原型。 | 直接 |
| 冲突检测 | `e3329861`、框架说明第 2 节：装配时拒绝重复接管 `replace`、钩子与补丁区间重叠、字符串槽越权或超长。 | 直接 |

实机来源：`night_v14`/`night_v14b`（独立 `PCM26Nego_P.pak`，见 `build/research_notes/2027-01-01_nego_v14_实机E2E.md`）与 `night_super`（双模块 `PCM26Super_P.pak`，截图在 `build/verify_runtime/night_super/`）；测试与构建日志在 `build/_utest_*.log`、`build/_super_*.log`。

## 发布校验值

| 来源 | SHA-256 |
| --- | --- |
| `build/super-dist/manifest.json` 中的 `pak_sha256` | `6746cd2ea319739b8a917a49f99dbec1b1e2d0d629d2f3483860a03dd80585d8` |
| `build/releases/PCM26-Super-Mod-v0.1.0.zip.sha256` | `c1f5f764b212ea9bd00362bbd588b8a2d5e8d0c1599a5be3c438d4204143c5ee` |

## 待办清单

- [x] 双模块同包：经理仪表盘 + 个人多队草稿恢复 + 草稿落盘（`night_super`）
- [ ] 双模块同包补跑：完整签约链路（读回/签约费/报价清理/弹窗）——独立包已验证（`night_v14b`）
- [ ] 跨月、跨季复核草稿有效性、次年合同生效和挑战年度重置。
- [ ] 分别实机验证 opt-in 原型 `config_tweak` 0.1.0 和 `skill_assist` 0.1.0；后者目前仅做只读 PComp 校验，浮点列写入未解决。
- [ ] 将 nego 私有调用点迁移到共享服务层，保留处理器字节对照。
- [ ] 完善服务层抽象，明确收件箱、年度哨兵和预算写入的共享接口及模块边界。
- [ ] 补齐全量单测报告、双模块重复构建哈希对照和 PowerShell 中文路径演练记录。
