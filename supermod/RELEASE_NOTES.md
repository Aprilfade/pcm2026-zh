# PCM26 超级 Mod v0.1.0 发布说明

## 版本与内容

**仅适用于 Windows 版《Pro Cycling Manager 2026》Steam Build 27476508。**

`PCM26Super_P.pak` 同时包含经理模式赛季挑战（challenge v2.0.0）和个人模式合同谈判（nego v1.4.0）。
这个单一 pak 取代原来互斥的两个独立包，两个模式之间无需换包。

## 安装与卸载

1. 完全退出游戏，将 `PCM26-Super-Mod-v0.1.0.zip` 完整解压到游戏目录以外的可写目录。
2. 双击 `一键安装.bat`。安装器自动定位 Steam 库，核对游戏版本和载荷哈希。
3. 如果发现 `PCM26Challenge_P.pak` 或 `PCM26Nego_P.pak`，安装器会先备份到解压目录的 `backup`，再移除独立包。
4. 检查 `PCM\Content\Paks\~mods`：覆盖 `PCM.cxe` 的包只留 `PCM26Super_P.pak`，不要叠加其他同类 Mod。

**卸载：** 保留整个解压目录，包括 `install_state.json` 和 `backup`。退出游戏后，在原解压目录双击 `一键卸载.bat`，脚本会删除哈希匹配的超级 Mod 并恢复备份。
安装和卸载均不改原版 pak 或存档。遇到版本或哈希不匹配时，请保留备份并核对版本和文件来源，不要强制覆盖。

## 已知限制

- 个人模式的实机记录限于 nego 独立包的多队续谈草稿恢复和一次原生签约。其他路径、签约后处理及双模块同包签约全链路仍待验。
- nego 的私有调用点尚未迁入共享服务层。
- `config_tweak` 0.1.0 和 `skill_assist` 0.1.0 是需显式启用的原型（opt-in），均未进入默认发布包。浮点列写入尚未解决。

## 验收摘要

- 当前全量单测共 148 项。实机记录显示 0 新增 ASSERT，范围仅限上述独立包场景，详见[验收矩阵](../docs/SUPERMOD_ACCEPTANCE.md)。
- `PCM26Super_P.pak` SHA-256：`6746cd2ea319739b8a917a49f99dbec1b1e2d0d629d2f3483860a03dd80585d8`
- `PCM26-Super-Mod-v0.1.0.zip` SHA-256：`c1f5f764b212ea9bd00362bbd588b8a2d5e8d0c1599a5be3c438d4204143c5ee`
