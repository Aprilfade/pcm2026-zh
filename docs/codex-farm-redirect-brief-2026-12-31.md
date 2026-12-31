# 给 Codex：原生研究农场转向任务书（2026-12-31）

> 交给 Codex 直接改代码用。依据：`D:\Desktop\work\pcm2026-汉化\docs\NATIVE_RESEARCH_DIGEST.md`（两批 4130+ 篇结论汇总，含 295 条 EXT 全表与 1397 条符号 RVA 表）。
> 原则：**不启动游戏、不装包、不写存档、不放宽只读沙箱**；但**允许读存档副本**（`%APPDATA%\Pro Cycling Manager 2026\Cloud\<id>\*.cdb` 的拷贝 → 解压 → sqlite），它给的是列名/取值/行数的一手事实，不是运行时行为。研究目标从「继续铺覆盖面」改为「收口 + 桥接 + VM 侧反查 + 存档对表」。

## 0. 现状与问题（为什么改）

- `pcm_native.py` 驱动 M01–M45 共 45 路（`jobs = vm.matrix`）：2501 篇（12:37），running 8 / waiting 35，产出 **295 个去重 EXT**，但 **8 路没有 EXT 映射**（M07/M15/M22/M25/M26/M28/M40/M42）。
- 每篇都是 520 指令窗口的碎片：`[未解决]` 3082 > `[直接]` 4935，四十几路全部带未解决，路路在「续探」、路路未收口。
- 真正的瓶颈不是缺函数，而是：
  1) EXT 的参数个数/压栈顺序大多未知（M 报告最常见的未解决）；
  2) 原生 RVA 与 EXT 没并成一张「桥接表」，没法直接拿去做 VM Mod；
  3) 边际产出在下降——两批 374 个符号重合、合计 1397 个 RVA 已够用。
- 所以：**别再开新道；把 45 路收口成桥接表，把新产能投到 VM 调用点反查。**

## 1. 必须保留（不要动）

- 只读 sandbox（`config.toml` 里 `read-only` / `network_access=false`）、`prompt()` 里「不得写文件、不得访问其他目录/网络/进程/存档」。
- `verdict()` 的硬校验：引用篇号、十六进制只能来自 facts、四节结构、`KEY_DONE` 结尾；**只许加严，不许放宽**。
- 词典只读：`ref-vm-ext-safe.md`、`ref-db-columns-safe.md`。
- 「不能声称实机验证」这句话保留。
- 已收口/归档的产物不删不改。

## 2. 改动清单

### P0-a｜45 路收口：冻结 + 桥接表（改 `pcm_native.py`）

**现状可用机制**：`run()` 里 `(w.d/'RETIRE').exists()` → `方向归档`；`stage()`/`ready()` 见 `RETIRE` 就不派活（已有）。

1. **冻结判据**（满足任一，给该路写 `pcm32/native/Mxx/RETIRE`）：
   - 连续 3 篇报告里**没有该路新的 EXT 编号 / 新参数个数 / 新调用点**；
   - 或该路无 EXT（上述 8 路）且连续 2 篇无新候选；
   - 或该路篇数 ≥ 当前 45 路中位数 ×1.5 且无新 EXT。
   - （判据可先用手工/脚本抽查最近 3 篇 `reports` 文本计数，不必做复杂版；关键是**让路会停**。）
2. **收口轮**：冻结前别直接 RETIRE，先跑一轮「桥接表」——建议在 `prompt()` 里对 `bridge=True` 的路追加一段：
   ```
   本轮只输出《桥接表》，不探新函数。Markdown 表格，列固定：
   | EXT编号 | EXT名称 | 参数个数 | 原生函数 | 原生RVA | 寄存器顺序 | 调用例/来源篇 | 可信度 | 能否进Mod |
   末尾 BRIDGE_DONE。
   ```
   - 新增 `bridge_verdict(ans)`：要求 `BRIDGE_DONE`、含表头、每行 EXT 编号必须出现在 `ref-vm-ext-safe.md`，原生 RVA 必须出现在本路已核实的报告/facts 里，否则判「引用待补」。
   - 产物落 `pcm32/native/Mxx/reports/Phase_Mxx-bridge.md`（或聚合到 `pcm32/native/bridges/Mxx.md`，二者选一，保持可追溯）。

### P0-b｜8 路无 EXT 的改「EXT-first」（改 `prompt()` / `stage()` 的 goal）

对 M07/M15/M22/M25/M26/M28/M40/M42，goal 追加：

> 本轮只做候选 EXT 对照：先在 `ref-vm-ext-safe.md` 列出本路主题的候选 EXT（编号/名称/参数数），再与本路已核实的原生函数做同名/同义对照；对不上就明确写「无候选 EXT」。

目的：别再花几百篇探「没有 VM 出口」的原生窗口。

### P0-c｜暂停 A 路与 D 路

- `pcm32` 的 32 条 A 路（`jobs` in `pcm32.py`）与 `development/` 的 D 路：通过现有暂停/停止机制停派新活，**保留已有产物**。
- 理由：A 是离线设计账本、D 是 JS 离线原型，都不进游戏；等桥接表出来再决定是否恢复。

### P0-d｜存档事实层（允许：只读副本）

**做法**：本地脚本（不进 lane 沙箱）把一份存档副本导出成 sqlite（已现成：`tools/cdb_to_sqlite.py <副本.cdb> -o out.sqlite`，1 秒，2026-12-31 实测 124 张表 / 239,034 行 / 11.5 MB；`DYN_contract_cyclist` 2123 行 11 列、`DYN_cyclist_fitness` 1800 行、`DYN_team` 88 行、`DYN_news` 216 行）。然后从库里生成两份文本给 lane 当事实：

1. `save_schema.md`：每张表 → 列名/类型/行数/3 行样例（数值给 min/max）。**只为文本，lane 只读**。
2. `save_columns.md`：把报告里出现过的「偏移候选 / 列 ID 候选」按表-列名汇总，能对上的标「存档列存在且有值」，对不上的标「未在存档出现」。这张表是给桥接表加「列验证」一栏用的。

**能直接解决的事**（当前研究里反复出现的未解决）：
- 列名/语义/单位/范围（`DYN_contract_cyclist` 实测列：`fkIDcyclist/fkIDteam/fkIDprevteam/finan_i_period_wage/iYearBegin/iYearEnd/gene_b_active_contract/iRole`；`DYN_cyclist_fitness`：`value_f_FIT/value_f_freshness/value_f_fat_phy/peak_value/...`）；
- 「查列（0x9FF 等表号 / 4192 偏移）是否存在、是否在当前存档有值」；
- 「某机制写进去的列，存档里是否真的变了」——**读存档副本对比**（前后两份副本 diff），不算实机、不碰运行中的游戏；
- 「谁消费某字段」的下限判断：列在存档中有值且在多张表间有外键命名关系 → 至少能排除「死列」。

**不能解决**：函数行为、调用顺序、UI 可见性、参数压栈——这些仍然只能回 M/N/V 三路证据。

**节奏**：先导出一份 `save_schema.md` 作为公共事实（一次就够），后续每个需要「列验证」的桥接表再按需 diff 第二份副本。

**边界**：只读副本（先拷出 `%APPDATA%\...\Cloud\<id>\*.cdb` 再解压；**不要**在游戏运行时直接读原文件，也不写任何 `.cdb`）；存档里的玩家名/账号等敏感串不写进报告与提交。

### P1｜新开 V 系列：VM 调用点反查（真正缺的一块）

- 新文件 `pcm_vm_ext.py`（复用 `pcm_native` 的 control/guard/rate/verdict 骨架），**jobs = EXT 列表**（先 60 个高频/关键 EXT，再全量 295；清单见 DIGEST 附录 A）。
- 每路 facts 不是原生反汇编窗口，而是「该 EXT 在 `PCM.cxe` VM 字节码里的调用点」：调用点 ip、所在函数、压栈序列（`push`/`pushstr`/`pusharg` 等）、`ref` 表里的调用示例。
- 每路报告必须回答：
  1) 该 EXT 的调用点数 + 代表调用点（函数名/RVA/ip）；
  2) 由压栈序列推参数个数/顺序/类型（标「推」）；
  3) 该 EXT 是被现有 VM 代码实际调用，还是只有定义；
  4) 最小调用范式（伪代码）。
- 收口同样用桥接表：`EXT | 调用点数 | 参数顺序(推) | 类型(推) | 典型上下文 | 可信度`。
- **不要**让 V 路碰原生 DLL 侧（那是 N 已做完的）；V 只管 PCM.cxe 里的调用约定。

### P1-b｜词典路径

- 目前本地 `find` 不到 `ref-vm-ext-safe.md`（Codex 运行环境里它存在）。任务书只在 Codex 侧生效，别假设本仓库有。

## 3. 明确不做

- ❌ 启动游戏、装 `~mods` 包、写/改存档、读运行中的存档原文件——用户暂不考虑实机（个人电脑不能挂游戏）。**读副本存档是允许的**（见 P0-d）。
- ❌ 放宽 sandbox 到可写、开网络。
- ❌ 新开机制设计（A）/ 离线原型（D）。
- ❌ 为凑篇数重跑已归档的路。
- ❌ 把 N 批里「存在同名函数」写成「VM 可达」——N 批 1675 篇里只有 12 篇提过 VM，不能混。

## 4. 完成判据（Codex 自查/评审用）

1. 45 路各出一份桥接表，且每行的 EXT 编号都能在 `ref-vm-ext-safe.md` 对上；
2. 8 路无 EXT 的路：每路给出候选 EXT 或明确写「无候选」；
3. `verdict`/`bridge_verdict` 的拒绝用例回归通过（无引用、地址不在 facts、缺章节、错结尾）；
4. 只读沙箱与词典约束未改；游戏未被启动、存档未被写入；
5. （P1）V 系列首路跑通，至少 20 个 EXT 给出调用点与参数顺序推断表；
6. （P0-d）产出一份 `save_schema.md`（列名/行数/样例），桥接表里「列验证」一栏已对过存档。

## 5. 可直接粘给 Codex 的开场

> 读 `D:\Desktop\work\pcm2026-汉化\docs\NATIVE_RESEARCH_DIGEST.md`（现状与 295 条 EXT 全表）和 `docs\codex-farm-redirect-brief-2026-12-31.md`，按任务书改 pcm32 研究农场：
> 先做 P0（45 路收口成桥接表 + 8 路 EXT-first + 暂停 A/D），再做 P1（新开 V 系列做 PCM.cxe 里 EXT 调用点/参数顺序反查）。
> 全程纯静态：不改只读沙箱、不开游戏、不读存档、不加网络；`verdict` 只能加严不能放宽。
