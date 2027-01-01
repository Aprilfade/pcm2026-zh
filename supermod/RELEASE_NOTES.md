# PCM26 超级 Mod v0.1.0 发布说明

## 版本与内容

**仅适用于 Windows 版《Pro Cycling Manager 2026》Steam Build 27476508。**

`PCM26Super_P.pak` 同时包含经理模式赛季挑战（challenge v2.0.0）和个人模式合同谈判（nego v1.4.0）。
这个单一 pak 取代原来互斥的两个独立包，两个模式之间无需换包。

源码另有五个 opt-in 原型（均为 0.1.0）：`config_tweak` 校验 `GAM_config` 的 6 个整数列，`skill_assist` 只读校验 PComp，`training_assist` 校验训练排程编码与配置，`rider_radar` 只读 5 个车手状态 EXT 写私有 env 键（`show=1` 弹原生消息框显示），`rider_edit` 把配置车手的 5 属性当前值/上限写为 0..85。五个原型均不在默认发布包内，启用后按模块 id 排序接入 `0x3330F8` 的 `wrap` 链；`config_tweak`、`rider_edit` 写库，其余只读（`rider_radar` 的 EXT 参数是否为车手 ID 属假设，未实机）。

## 安装与卸载

1. 完全退出游戏，将 `PCM26-Super-Mod-v0.1.0.zip` 完整解压到游戏目录以外的可写目录。
2. 双击 `一键安装.bat`。安装器自动定位 Steam 库，核对游戏版本和载荷哈希。
3. 如果发现 `PCM26Challenge_P.pak` 或 `PCM26Nego_P.pak`，安装器会先备份到解压目录的 `backup`，再移除独立包。
4. 检查 `PCM\Content\Paks\~mods`：覆盖 `PCM.cxe` 的包只留 `PCM26Super_P.pak`，不要叠加其他同类 Mod。

**卸载：** 保留整个解压目录，包括 `install_state.json` 和 `backup`。退出游戏后，在原解压目录双击 `一键卸载.bat`，脚本会删除哈希匹配的超级 Mod 并恢复备份。
安装和卸载均不改原版 pak 或存档。遇到版本或哈希不匹配时，请保留备份并核对版本和文件来源，不要强制覆盖。

## 已知限制

- 原生签约已在 nego 独立包验证。双模块同包的完整签约链路及跨月、跨季行为仍待实机验证。
- nego 的 `emit_news`、预算扣款和奖金记录等私有调用点尚未迁入共享服务层。
- 五个原型均待实机验证；`build_super.py --module <name>` 或 `--module all` 可启用它们（默认发布包不含）。浮点列写入未解决；训练排程的行键与 EXT 1297–1309 参数语义未明确，不写入 `DYN_procyclist.value_bitfield_training`（`0xDA08`）。

## 验收摘要

- 全量单测 **195/195 通过**（新增 `rider_radar` 9 项、`rider_edit` 9 项；七模块 127 种组合构建 2 项）。另有 `docs/NATIVE_TRAINING_WRITE.md` 训练排程写入取证（EXT 1297–1302 argc/语义、0xDA08 原生索引写），结论：直接写 `0xDA08` 证据不足，暂不做训练规划器。默认双模块 pak 两次构建哈希一致，以下发布校验值不变。
- 双模块包已实机验证经理仪表盘、个人多队续谈草稿恢复及落盘。独立包与双模块包的已测场景均为 0 新增 ASSERT，详见[验收矩阵](../docs/SUPERMOD_ACCEPTANCE.md)。
- `PCM26Super_P.pak` SHA-256：`6746cd2ea319739b8a917a49f99dbec1b1e2d0d629d2f3483860a03dd80585d8`
- `PCM26-Super-Mod-v0.1.0.zip` SHA-256：`c1f5f764b212ea9bd00362bbd588b8a2d5e8d0c1599a5be3c438d4204143c5ee`
