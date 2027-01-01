# rider_edit 0.1.0：车手属性静态取证

**直接证据**：`supermod/core.py` 绑定 Build 27476508；本地 `build/pcm_cxe_chk.bin` SHA-256
`3a5c8b49ecdc35830886f4d56d00854c1730343e26b8d8b0012e7a6f5c53648b` 与之相符。
下文 VM 地址相对代码区，文件偏移加 `0xF1380`，不是 DLL RVA。

## 表和列

**直接证据**：`build/schemamap_full.json` 记录 `SETTABLE, 3071, DYN_cyclist, 6443755051`
（VA `0x18013E62B`，RVA `0x13E62B`）。`build/schemamap.txt:71` 同址缺名，以完整映射为准。
Chk `global[0x377]` 为表选择器 `0x0BFF`。下列是列选择器，不是对象内存偏移。

**直接证据**：`build/_scratch/nego33/dll_col_map.json` 中以下十个十进制键逐一对应
`DYN_cyclist_` 加下表列名；当前值集合见 `nego-mod/build_nego_mod.py:73` 的 `CY_POWER_COLS`。

| 当前值 | 选择器（键） | 上限 | 选择器（键） |
| --- | --- | --- | --- |
| `charac_i_plain` | `0xB22` (2850) | `limit_i_plain` | `0xB24` (2852) |
| `charac_i_mountain` | `0xB25` (2853) | `limit_i_mountain` | `0xB27` (2855) |
| `charac_i_timetrial` | `0xB2E` (2862) | `limit_i_timetrial` | `0xB30` (2864) |
| `charac_i_sprint` | `0xB34` (2868) | `limit_i_sprint` | `0xB36` (2870) |
| `charac_i_hill` | `0xB43` (2883) | `limit_i_hill` | `0xB45` (2885) |

**直接证据**：`build/research_notes/2026-12-31_农场1k篇报告可用Mod成果核实速查.md:34`
记载 `value_f_potentiel` (`0xBA1`) 是浮点列，不进入整数白名单。`tools/boost_ai.py:7`
记载当前属性用普通整数；0..85 是模块的输入限制，不证明 VM 会自动截断上限。

## 行定位

- **直接证据**：用 `supermod/vm_asm.py` 的 `decode_linear` 核对 Chk 指令边界，`ChkInfo.global_slot`
  读得 `g[0x282]=(2,1)`。VM `0x8D557`（文件 `0x17E8D7`）取 `g[0x394]=0xB22`，
  `Join/2` 后压 `g[0x282]`、`frame[2]`，`0x8D579` 调 `0f ef000000 0300` (`Join_iGet`)。
- **直接证据**：同表原写 VM `0x27E929`（文件 `0x36FCA9`）依次为 `g[0x2ADE]`、
  `g[0x37C]=0xB04`、`0f da000000 0200`、`g[0x282]`、`frame[10]`、`frame[5]`、
  `0x27E95D: 0f f6000000 0400`、`01`。`build/PDB_Phase156_Report.md:187,234`
  确认四参为 Join、行模式、行参数、整数值；`build/PDB_Phase185_Report.md:15` 记录模式 1 的键检查。
- **强推断**：`nego-mod/build_nego_mod.py:270` 用 `K_RIDER` 读取 `0xB04`，结合上述同表写和
  平路读，取 `IDcyclist` 为行参数，使用 `ji` / `si_col`。`cjoin` 已按列 Join，无须先 Join 表或
  套用 `config_tweak._join_first` 的模式 0、索引 0。原写是车队列，不是属性写的实测。
- **未解决**：Phase 185 第 15 行显示空列或行 -1 会跳过写，外层返回值不表示成功。
  不能保证任意不存在的 ID 都安全命中该分支。只配置目标生涯确有的 ID；不创建行、无索引回退。

## 同步与界面

- **直接证据**：Chk `0x24DFA9` 为 `0f b1000000 0100`，前取 `g[0x2ADE]`，后 `01`；
  `nego-mod/build_nego_mod.py:1114` 附近的 `emit_sign` 也在批写后同步。
- **强推断**：沿用 `supermod/services.py:112` 的 `db_sync`。仪表盘 `0x3330F8` wrap 每次进入
  都比较配置值，差异才写，本批发出写调用才同步一次。未证明同步是必要条件或足以刷新 UI。
- **直接证据**：`nego-mod/build_nego_mod.py:1140` 向 `GetThis()` 发送 `Gui_Post/3`，
  Chk 字符串 `0xA4B` 为 `SetRiderId`。**未解决**：仪表盘的 `this` 未证实是车手资料页，故不发此消息。
  **假设**：重新打开资料页会重读属性；若仍显示旧值，此假设不成立。未启动游戏验证。

**直接证据（实现）**：`supermod/modules/rider_edit.py` 仅显式选用时生效。`supermod/rider_edit.json`
接受单对象或对象数组，每个正整数 `rider_id` 只能出现一次，未配置的列不写。`enabled: 0` 跳过该条，
空数组或全部禁用不分配 SID、不挂钩。默认示例会反复将 5159 的平路上限和当前值设为 85。
