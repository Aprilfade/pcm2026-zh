# supermod · 超级 Mod 融合框架

所有 PCM26 原生 VM Mod 从现在起都做成这个框架里的一个**模块**，最终只出一个 `PCM26Super_P.pak`，
模块之间共享资源、互不排斥。对应 `HANDOVER.md §5.3 架构总纲`。

当前状态（2027-01-01）：

| 项 | 状态 |
|---|---|
| 核心（载体/注册表/分配器/冲突检测/装配） | 已实现并测试（`tests/test_supermod.py` 11 项） |
| `challenge` 模块（经理模式赛季挑战 v2.0.0） | 已接入，装配结果与原独立构建器**字节等价**（块体一致、链尾蹦床=原重放+返回） |
| `nego` 模块（个人模式合同谈判 v1.4.0） | 待接入（等 v1.4 阶段 B/C 收尾，见 §5） |
| 单一发布包 | `python supermod/build_super.py --out build/super-dist` |

---

## 1. 为什么必须统一资源分配（实证）

两个现有 Mod 各自调 `clean_env_pool(128)`，取到的都是全局池的**前 128 / 前 67 个槽位** —— 同一批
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

## 3. 产物

`build/super-dist/`：`PCM26Super_P.pak`、`manifest.json`、`pcm_cxe_chk.modified.bin`。
manifest 记录：每个模块的块（基址/大小）、槽位、字符串、钩子（链/蹦床）、补丁，以及总包 sha256。

## 4. challenge 模块（已接入）

`supermod/modules/challenge.py` 不改 challenge-mod 一行代码：复用它的 `load_config`、`custom_strings`、
`build_on_dashboard`。资源按原 `make_context` 的同一布局申请 `78 + 5n` 个槽位，所以：

* 单模块装配时处理器块体 == 独立构建器块体去掉尾 10 字节；
* 蹦床 == 原尾部那 10 字节（`4aaf380000` + `jmp 0x3330FD`）→ 运行时语义完全一致；
* 单模块包 `build/super-dist` 已生成（sha `3b9f186c…`）。

## 5. 接入 nego（下一阶段，顺序固定）

1. 等 v1.4 收尾（中转站 Codex 正在做阶段 B：草稿按 车手+车队 扫行、删行、失败路径测试）。
2. `supermod/modules/nego.py`：
   - 资源：`K_*` 键 + 24 支候选 ×3 组槽位 + 字符串槽，全部走 `ctx.alloc_pool`（不再自带 `pool[0..]` 起点）；
   - 4 个钩子 `0x427CA4 / 0x427E24 / 0x4278FE / 0x1F9699` 用 `kind="replace"`；
   - 4 处显示按钮字节补丁 → `ctx.patch`；
   - 花名册 `0x4279D2..0x427A32` 的 15 字节槽 → `ctx.patch_jump`；
   - 各块互相跳转（`EPILOGUE_ONCLICK` 等常量）保持不变。
3. 给框架补一条「跨模块共享服务层」：收件箱 news 行、年度哨兵、预算写入抽到 `supermod/services.py`，
   challenge / nego 各改一次调用点；新模块禁止再抄私有副本。
4. 验收：全量单测绿 + 两个模块各自实机 E2E + 双模块同包实机 E2E（进游戏：经理模式结算不炸 + 个人模式续约流程可用）。
5. 旧的 `PCM26Challenge_P.pak` / `PCM26Nego_P.pak` 归档为 legacy，不再发新包。

## 6. 依赖

`supermod/vm_asm.py` 当前是 challenge-mod / nego-mod 同名文件的第三份拷贝（测试断言三份内容一致）。
下一阶段收敛为单一真身，两个旧构建器改为从 `supermod` 导入。
