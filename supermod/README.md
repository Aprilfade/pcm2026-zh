# PCM26 超级 Mod v0.1.0

适用于 Windows 版《Pro Cycling Manager 2026》Steam Build **27476508**。
一个 `PCM26Super_P.pak` 同时提供经理模式赛季挑战 v2.0.0 和个人模式合同谈判 v1.4.0。

## 模块清单

| 模块 | 版本 | 构建方式 | 功能 |
| --- | --- | --- | --- |
| `challenge` | v2.0.0 | 默认 | 经理模式赛季挑战 |
| `nego` | v1.4.0 | 默认 | 个人模式合同谈判 |
| `config_tweak` | 0.1.0 | opt-in 原型 | 校验 `GAM_config` 的 6 个整数列 |
| `skill_assist` | 0.1.0 | opt-in 原型 | 只读 PComp 校验 |
| `training_assist` | 0.1.0 | opt-in 原型 | 训练排程字符串编解码与配置校验 |
| `rider_radar` | 0.1.0 | opt-in 原型 | 只读 5 个车手状态 EXT（疲劳/新鲜度/士气/人气/满意），写私有 env 键；`show=1` 弹原生消息框显示 |
| `rider_edit` | 0.1.0 | opt-in 原型 | 把配置车手的 5 属性当前值/上限（`charac_i_*`/`limit_i_*`）写为 0..85 |

模块由 `supermod/modules/__init__.py` 的注册表集中登记（`DEFAULT_MODULES` / `registry()` / `create()` / `all_names()`）；`build_super.py` 查表加载。

`build_super.py` 默认只构建前两个模块；`--module config_tweak|skill_assist|training_assist|rider_radar|rider_edit` 按需启用，`--module all` 构建全部七个模块（默认双模块 pak sha 仍为 `6746cd2e…80585d8`）。启用后加入 `0x3330F8` 的 `wrap` 链，按模块 id 排序（challenge → config_tweak → rider_edit → rider_radar → skill_assist → training_assist）。其中 `config_tweak` 写 `GAM_config`、`rider_edit` 写 `DYN_cyclist` 属性，其余只读。

## 安装与卸载

1. 完全退出游戏。把 ZIP **完整解压到游戏目录之外的可写目录**，不要直接在压缩包里运行。
2. 双击 `一键安装.bat`。脚本自动查找 Steam 库，核对游戏版本和载荷哈希后，将超级 Mod 安装到 `PCM\Content\Paks\~mods`。
3. 若该目录已有 `PCM26Nego_P.pak` 或 `PCM26Challenge_P.pak`，脚本会先备份到解压目录的 `backup`，再移除这两个独立包。不要同时安装其他覆盖 `PCM.cxe` 的 Mod。
4. **保留整个解压目录**，包括 `install_state.json` 和 `backup`。卸载时退出游戏，回到同一目录双击 `一键卸载.bat`，脚本会删除哈希匹配的超级 Mod 并恢复备份。安装和卸载均不改原版 pak 或存档。

若自动定位失败，在解压目录打开 PowerShell，按实际 Steam 库路径执行：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\install_super.ps1 -GamePath "D:\SteamLibrary\steamapps\common\Pro Cycling Manager 2026"
```

卸载可直接运行 `一键卸载.bat`，默认使用安装记录中的路径。若提示版本或哈希不匹配，请保留安装记录和备份，核对游戏版本、安装目录和文件来源，不要强制覆盖。

---

## 1. 为什么必须统一资源分配（实证）

两个独立构建器各自从全局池起点取前 128 / 80 个槽位，会用到同一批
字符串 id，也就是同一批环境变量名（`K_TEAM`、`K_ROWS`……两边内容相同、语义不同）。
直接把两边的字节码拼进一个 `PCM.cxe`，它们的 env 键会互相覆盖。更糟的是两边还各写 4~5 处代码字节、
各自从 `CODE_LEN` 开始追加代码，基址相同必然重叠。

所以框架把「代码位置 / env 键 / 字符串槽 / 原始代码补丁」全部收进一个装配期分配器，
谁和谁撞号在构建时直接 `BuildError`，而不是进游戏后在某个存档里随机炸。

## 2. 核心模型（`supermod/core.py`）

```
Module(id, version) ──build(ctx)──▶ 只申请资源，不碰 Chk 字节
        │
        ├── ctx.alloc_pool(n)        顺序切片 clean_env_pool（全局游标，1218 槽）
        ├── ctx.set_text(sid, text)  原地覆写槽位字符串（≤原串字节数）
        ├── ctx.block(name)          代码块 → 追加到 VM 代码区末尾
        ├── ctx.hook_site(off, expect, kind)  声明钩子位点（校验指令边界 + 原字节）
        ├── ctx.handler(site, blk)   挂处理器（wrap 型自动成链；replace 型独占）
        ├── ctx.patch(off, expect, new)          原始代码等长字节补丁
        └── ctx.patch_jump(off, len, expect, blk, pad)  原始代码内嵌跳转（如调试槽）
```

### 2.1 钩子：两种形态

| kind | 语义 | 多模块共享 | 装配方式 |
|---|---|---|---|
| `wrap`（默认） | 包裹原指令：处理器跑完后**重放被覆盖的原指令**再跳回 `off+len` | 可，按模块 id 排序成链 | 钩子 → H1 → H2 → … → 蹦床（原指令 + jmp off+5） |
| `replace` | 接管型：处理器自己决定去向，不返回（nego 的 4 个钩子都是这种） | 不可，第二个声明直接报错 | 钩子 → H1，H1 自带出口 |

### 2.2 装配期硬校验（任何一个不过就拒绝出包）

1. 原版 Chk SHA256 = `3a5c8b49…`（Build 27476508）
2. 钩子必须落在**指令边界**，覆盖 `len(expect)` 字节后也正好是边界，且原字节 == expect
3. 钩子 / 补丁的字节区间两两不重叠
4. 字符串覆写不超槽位容量；槽位必须属于本模块
5. 全代码区线性解码无错位；所有分支/调用目标落在指令起点
6. 原版函数序言模式（`4a....49......0e`）在未被本包改动的区域保持不变
7. pak 回读 == 生成的 `PCM.cxe`

## 3. 从源码构建与打包

在项目根目录运行（需已校验的 `build/pcm_cxe_chk.bin`）：

```powershell
python supermod/build_super.py
python supermod/build_release.py
```

`build/super-dist/`：`PCM26Super_P.pak`、`manifest.json`、`pcm_cxe_chk.modified.bin`。
manifest 记录：每个模块的块（基址/大小）、槽位、字符串、钩子（链/蹦床）、补丁，以及总包 sha256。
打包器仅收录双模块包、清单、安装与卸载脚本、本文档和许可证；回读校验后输出
`build/releases/PCM26-Super-Mod-v0.1.0.zip` 和同名 `.zip.sha256`，不上传。

## 4. challenge 模块（已接入）

`supermod/modules/challenge.py` 复用独立构建器的配置、扫描和奖励判定，收件箱、年度哨兵及预算写入由 `services.py` 发射。资源按原 `make_context` 的布局申请 `78 + 5n` 个槽位。
`standard`、`easy`、`hard` 三档双模块装配均核对以下字节：

* 处理器块体等于独立构建器块体去掉尾 10 字节，再追加跳向蹦床的指令；
* 蹦床等于原尾部的 10 字节（`4aaf380000` + `jmp 0x3330FD`）。

## 5. nego 模块（已接入）

`supermod/modules/nego.py` 在 challenge 之后申请独立的 80 个槽位，沿用 `nego-mod` 的五个处理器块。
四个接管型钩子位于 `0x427CA4 / 0x427E24 / 0x4278FE / 0x1F9699`，另有四处按钮字节补丁和一处花名册跳转补丁。
测试按融合后的槽位和基址逐块对照独立构建器输出。

### 谈薪参考（可选，只读）

在项目根目录构建带参考值的双模块包，默认构建保持原样。

```powershell
py -3.12 supermod/build_super.py --salary-reference --out build/super-salary
```

个人模式进入「车手资料 → 概览 → 续约」，选队和谈薪弹窗均显示以下两行。中文标签使用现有汉化字体。

- 原生薪资诉求取自 EXT 990，按月薪量级理解属于强推断，不能当作签约底价。
- 车队年预算取自 EXT 1096，使用当前候选车队和 EXT 1234 的游戏日期。它是全年的预算总额，不能当作剩余工资额度。选队页另列「谈判估价用预算」，该值沿用原有估价规则，可能含兜底值。

指定 `--module` 时须包含 `nego`。参考值只参与显示。查看后可在选队页取消。原有谈判仍会在首次确认年限、调整报价等操作时保存草稿。

## 6. 依赖

`supermod/vm_asm.py` 当前是 challenge-mod / nego-mod 同名文件的第三份拷贝（测试断言三份内容一致）。
下一阶段收敛为单一真身，两个旧构建器改为从 `supermod` 导入。
