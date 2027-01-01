# 原生 GUI 页面 + 独立菜单入口实验（native_ui v0.2.0）

> 实验性模块，**默认不装入**，不进 `--module all`，没有 GitHub Release。目标是验证「用游戏自己的原生 GUI 机制做一个我们自己的页面，并有一个独立的新菜单入口」，而不是往现有页面硬插一行文本，也不是弹外部窗口。

## 当前做到了什么

在 Build **27476508**（`PCM26_shipping_1.12.0.706`）上：

1. **独立新菜单入口**：覆写系统栏 `PCM/Content/Gui/Components/header_System.xml`，在原有 5 个原生按钮（Home / GameConfig / Settings / Help / Quit，click id 0–4）之外新增第 6 个按钮 `PCM26_Entry`（占用原版空位：组件数组下标 5、click id 5）。
2. **独立 dialbox 路由**：点击新按钮不再走原版设置页，而是以自定义 dialbox 常量 **`0x7FFE`（32766）** 投递原生 `DisplayDialBox` 消息；`NewDialbox` 命中该常量后进入本模块的原生页面构建链。原版按钮（含系统栏 Settings，id 1 → dialbox 7）完全保持原行为。
3. **我们自己的原生页面**：`PCM26NativePage.xml`（1200×900）由原生 `BuildComponentFromFile` → `SetInterface(root, 879)` → `cOptionMenu` → `Create_Popup_Background` 构建；原版设置页的 5 个标签页容器 `Window_Group` 通过 `SetComponentVisualState` 切到自定义隐藏状态 `PCM26Hidden`，页面只展示本模块自己的内容与原生默认 / 取消 / 保存按钮。

当前页面文案（只读展示）：

- 标题：`PCM26 原生独立页`
- 主句：`独立菜单入口 · 独立 dialbox · 不占用原版设置页`
- 说明：`由系统栏新增原生按钮触发，沿用 Gui_CManager 与 BuildComponentFromFile 构建`
- 底部两行：`PCM26 原生页面 · 独立入口已接通`、`Gui_CManager + cOptionMenu 原生接口，独立 dialbox 只读展示`

## 实现原理（全部走原生链）

- **6 个 VM 钩子，全部 `wrap`（链尾蹦床重放原字节），合计追加 834 字节**：

| 位点 | 原字节 | 作用 |
| --- | --- | --- |
| `0x3EA1CE` | 41B | `NewSystemHeader`：`array[5] = ComponentFind(root, 'PCM26_Entry')` |
| `0x3EA335` | 34B | `NewSystemHeader`：`SetButtonBehavior(root, array[5], /*click id*/ 5)` |
| `0x3EA9AE` | 24B | `MainMenuButtons_OnClickId`：click id 5 → `Gui_Post(server, 'DisplayDialBox', GetCurrentPage(), 0x7FFE)`，随后直接返回函数尾 |
| `0x434AB8` | 33B | `NewDialbox`：`LOCAL[0] == 0x7FFE` → 置私有 env 路由标记 `pcm26_native_route=1` 并调用原版 `NewDialbox_OptionMenu(0)` |
| `0x224183` | 5B | `NewDialbox_OptionMenu`：有路由标记时把模板名由 `ho_option` 换成 `PCM26NativePage` |
| `0x2242A9` | 28B | 标题本地化段：有路由标记时改标题文案、隐藏 `Window_Group`、填 4 个自定义 Caption，并清标记 |

- **非本模块路径**：所有条件分支未命中时都跳回各钩子的链尾蹦床，重放原指令后继续，绝不跳回被覆写的钩子入口（实机踩过自跳死循环的坑）。
- **栈平衡**：`fill_captions` 命中本路由时保留 `ReplaceLocalizationTag` 的返回值，交由原版 `0x2242C5` 的 `01 pop` 消费；提前多 pop 一次会触发 `VM_CMemory.cpp(1885) stack 32/50` 断言并崩溃（实机踩过）。
- **不改 DLL**、不注册新 C++ 控件类、不写业务数据或存档；`supermod/core.py` 的 `assemble(extra_files=...)` 让单个 `PCM26Super_P.pak` 同时携带修改后的 `PCM.cxe` 与两份 XML，并逐项回读校验。

## 文件清单

| 文件 | 作用 |
| --- | --- |
| `supermod/modules/native_ui.py` | 实验模块：XML 白名单校验、18 个字符串槽、6 个 `wrap` 钩子 |
| `supermod/assets/PCM26NativePage.xml` | 自定义原生 GUI 页面模板（1200×900） |
| `supermod/assets/header_System.xml` | 覆写的系统栏 XML：原 5 按钮 + 新增 `PCM26_Entry` |
| `supermod/core.py` | `assemble(extra_files=...)` 单包附加资源与回读校验、长 `replace` 钩子 `0x01` 补齐 |
| `supermod/build_super.py` | 收集模块 `pak_files()` 并传给 `assemble()` |
| `supermod/modules/__init__.py` | 注册 `native_ui`，列入 `EXPERIMENTAL_MODULES` |
| `tests/test_native_ui.py` | 5 项离线单测（opt-in、XML schema、钩子唯一性、单包回读与栈/调用审计、默认包无 XML） |
| `mod-dev/analysis/` | 只读 CHK 反汇编器、XML 提取器与入口分派链反汇编 |

## 构建

```powershell
py -3.12 supermod/build_super.py --module native_ui --out build/native-ui-dist
```

构建产物 `PCM26Super_P.pak` 与 `manifest.json`。已验证的最终实验包：

- SHA-256：`6b60e6a8c65bba63f8e3a85b27b39efdcae70543bbe8c9e13e08d42c07f5c7d4`
- 原版 Chk SHA-256：`3a5c8b49ecdc35830886f4d56d00854c1730343e26b8d8b0012e7a6f5c53648b`
- `extra_files`：`PCM/Content/Gui/Components/PCM26NativePage.xml`、`PCM/Content/Gui/Components/header_System.xml`
- `appended_bytes`：834

全量离线测试（50 项）：

```powershell
py -3.12 -m unittest tests.test_nego_mod tests.test_challenge_mod tests.test_supermod tests.test_native_ui -v
```

## 实机验证与还原

在用户授权下按备份 / 安装 / 截图 / 还原流程完成 Build 27476508 实机验证：

- 单人游戏 → 经理模式 → 选择车队页面，顶部系统栏可见新增的第 6 个按钮；点击后日志出现 `DisplayDialBox(32766)` 与 `Done`，打开我们的原生独立页（标题 `PCM26 原生独立页`，原版 5 标签页内容隐藏，4 段自定义文案、原生按钮齐全），无遮挡、无裁切；
- 点「取消」正常关闭回到选择车队；再次点击入口可重复打开；
- 点击系统栏原版「设置」按钮（id 1）仍打开原版设置页（标题 `设置`、5 个标签页与选项、无自定义文案），日志 `DisplayDialBox(7) : Dialbox_Options`；取消可关闭；
- 游戏日志中启动阶段既有 ASSERT（`AnonymousStat.cpp(0540)`、`Gui_VM_Manager.cpp(1908/3096)`）与改动无关；打开独立页与原版设置页之后无任何新增 ASSERT / Crash / Fatal，也无 `Load ... failed`；
- 退出游戏后，29 个存档（以及快照内全部 180 个云存档文件）与 `~mods` 中的 `PCM26Challenge_P.pak` 均按 SHA-256 完整还原，`PCMAssets_P.pak` 未动。证据截图：`build/verify_runtime/native_menu_20270101/r2_entry.png`、`r2_reopen.png`、`r2_orig_settings.png`、`r2_team.png`。

## 安装注意（自行尝试时）

- 只适用 Steam Build **27476508**；构建器会校验原版 Chk 哈希，不符直接失败。
- `PCM26Super_P.pak` 与 `nego-mod` / `challenge-mod` 的独立 pak 互斥，安装前请先移走冲突 pak 并备份存档与 `~mods`。
- 本模块会覆写系统栏 XML（影响所有使用 `header_System` 的页面），且占用 click id 5 / dialbox 32766；与其他修改系统栏或 dialbox 分派的 Mod 可能冲突。
- 仅实验用途，不建议覆盖正式使用的 Mod 包。

## 已知限制与下一步

- 自定义 Caption 为只读展示，尚未实现自定义交互按钮回调（默认 / 取消 / 保存仍是原版行为）。
- `Window_Group` 只是视觉隐藏，原版选项页数据对象 `cOptionMenu` 仍由原生链创建。
- 入口按钮出现在所有使用 `header_System` 的页面（包括选择车队等带顶部系统栏的界面）。
- 下一步：为独立页添加自定义交互控件与回调，并评估在非 `header_System` 页面（如单人游戏左侧竖栏）提供入口。
