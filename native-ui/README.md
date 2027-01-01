# 原生 GUI 页面实验（native_ui v0.1.0）

> 实验性模块，**默认不装入**，不进 `--module all`，没有 GitHub Release。目标是验证「用游戏自己的原生 GUI 机制做一个我们自己的页面」，而不是往现有页面硬插一行文本，也不是弹外部窗口。

## 当前做到了什么

在 Build **27476508**（`PCM26_shipping_1.12.0.706`）上，新增一份游戏原生 GUI 描述 XML，由游戏自己的加载器构建出设置页界面，并在底部增加一条分隔线与两行自定义文案：

- `PCM26 原生页面 · GUI XML 模板加载`
- `Gui_CManager + cOptionMenu 原生接口，只读展示`

原版 5 个标签页（游戏玩法 / 视频 / 图形 / 音频 / 无障碍设置）、色盲等原生选项、默认 / 取消 / 保存三个按钮，以及模态背景与关闭行为，**全部保持原版实现**。自定义区域当前为只读展示，没有新增交互按钮。

## 实现原理（全部走原生链）

1. 新增 `PCM/Content/Gui/Components/PCM26NativePage.xml`，沿用目标版真实组件 XML 语法（`Gui_CComponent` / `Gui_CCaption` / `Gui_CBitmap` / `Widget` / `Size` / `Position` / `Children`）。
2. 保留原版 `ho_option` 原生页面接口 `SetInterface(root, 879)` 与 `cOptionMenu` 数据对象所必需的命名节点：`Title1_Caption`、`Window_Group`、`Default_Button`、`Cancel_Button`、`Save_Button`。
3. 只打 **2 个 VM 钩子**（合计追加 105 字节）：
   - `0x224183` `replace`（5B，`05292b0000`）：把 `NewDialbox_OptionMenu` 传给 `BuildComponentFromFile` 的模板名由 `ho_option` 换成 `PCM26NativePage`；同为单条 `STR`，栈平衡不变。
   - `0x2242BE` `wrap`（7B，`0f4c0100000300`）：在原版标题本地化完成后，用 `EXT 371 ComponentFind` + `EXT 332 ReplaceLocalizationTag` 填充两个自定义 Caption 的 Tag 文案；链尾蹦床重放原 7 字节。
4. 不改 DLL、不注册新 C++ 控件类、不改主菜单按钮行为、不改存档或游戏内存来验证；`supermod/core.py` 扩展 `assemble(extra_files=...)`，让单个 `PCM26Super_P.pak` 同时携带修改后的 `PCM.cxe` 与附加 XML，并逐项回读校验。

## 文件清单

| 文件 | 作用 |
| --- | --- |
| `supermod/modules/native_ui.py` | 实验模块：XML 白名单校验、7 个字符串槽、2 个钩子 |
| `supermod/assets/PCM26NativePage.xml` | 自定义原生 GUI 页面模板（1200×900） |
| `supermod/core.py` | `assemble(extra_files=...)` 单包附加资源与回读校验、长 `replace` 钩子 `0x01` 补齐 |
| `supermod/build_super.py` | 收集模块 `pak_files()` 并传给 `assemble()` |
| `supermod/modules/__init__.py` | 注册 `native_ui`，列入 `EXPERIMENTAL_MODULES` |
| `tests/test_native_ui.py` | 5 项离线单测（opt-in、XML schema、钩子唯一性、单包回读、默认包无 XML） |
| `mod-dev/analysis/` | 只读 CHK 反汇编器、XML 提取器与候选插入点校验报告 |

## 构建

```powershell
py -3.12 supermod/build_super.py --module native_ui --out build/native-ui-dist
```

构建产物 `PCM26Super_P.pak` 与 `manifest.json`。已验证的最终实验包：

- SHA-256：`066216d3a236de98346abc477c96d8d04f505fd15d12e64716310bbfe25d42ae`
- 原版 Chk SHA-256：`3a5c8b49ecdc35830886f4d56d00854c1730343e26b8d8b0012e7a6f5c53648b`
- `extra_files`：`PCM/Content/Gui/Components/PCM26NativePage.xml`
- `appended_bytes`：105

全量离线测试（50 项）：

```powershell
py -3.12 -m unittest tests.test_nego_mod tests.test_challenge_mod tests.test_supermod tests.test_native_ui -v
```

## 实机验证与还原

在用户授权下按备份 / 安装 / 截图 / 还原流程做过两轮实机：

- 第一轮（4-hook 版）确认原生加载器成功读取 `PCM26NativePage.xml` 并渲染底部文案；
- 收紧为最终 2-hook 版后再次确认渲染正常，取消重开无异常、无串页、无崩溃；
- 游戏日志中的 `AnonymousStat.cpp(0540)`、`Gui_VM_Manager.cpp(1908/3096)` ASSERT 出现在启动阶段、打开设置页之前，属既有现象；打开设置页后无新增 ASSERT / Crash / Fatal，也无 `Load ... failed`；
- 退出游戏后，29 个存档与 `~mods` 中的 `PCM26Challenge_P.pak` 均按 SHA-256 完整还原，`PCMAssets_P.pak` 未动。

## 安装注意（自行尝试时）

- 只适用 Steam Build **27476508**；构建器会校验原版 Chk 哈希，不符直接失败。
- `PCM26Super_P.pak` 与 `nego-mod` / `challenge-mod` 的独立 pak 互斥，安装前请先移走冲突 pak 并备份存档与 `~mods`。
- 仅实验用途，不建议覆盖正式使用的 Mod 包。

## 已知限制与下一步

- 当前是「在 `NewDialbox_OptionMenu` 内换 XML 模板」，**不是独立的新菜单入口 / 新 dialbox ID / 新页面接口**；主菜单按钮仍进入原版设置页。
- 自定义 Caption 为只读展示，尚未实现自定义交互按钮回调。
- 下一步：研究与实现**独立新菜单入口**（新原生导航项与独立 dialbox 分派）。
