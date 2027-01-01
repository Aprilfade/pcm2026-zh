# 给 Codex：W 路研究农场调整任务书（2027-01-01）

> 接续 `docs/codex-farm-redirect-brief-2026-12-31.md`（M/V 期任务书）。本任务书只调 **W 路**（`cli-pair/pcm_w.py` + `pcm32/w/`），目标是**把算力从「再产候选」转到「把候选变成可施工」**。
> 依据：`docs/RESEARCH_DIGEST_20270101.md`（W 路 3,899 篇精编）、`docs/NATIVE_RESEARCH_DIGEST.md` §18、本文件 §0 的复核数据。
> 原则：**不启动游戏、不装包、不写存档、不放宽只读沙箱、不改 `verdict` 的收紧方向**；不动正在跑的控制器进程（改代码 + dry-run，由用户手动 DRAIN→重启）。

## 0. 复核（先看数：结论站得住才改）

快照时间 2027-01-01 12:25，只读统计（`build/digest_20270101/reverify_1221.py`），与精编截稿（11:53）对照：

| 指标 | 11:53 快照 | 12:25 快照 | 变化 |
|---|---:|---:|---|
| W 路文件 | 3,899 | 4,199 | +300（≈10.7 篇/min，8 槽满载） |
| 篇级结论「确认型」 | 566（14.5%） | 601（14.3%） | 占比不升反降 |
| `fn-*`（界面） | 892 / 确认 0 | 1,110 / 确认 0 | **仍 0** |
| `point-*` | 1,737 / 确认 408 | 1,819 / 确认 443 | 24.4%，且抽样全是机械句 |
| `case-*` / `candidate-*` | 616 / 39，确认 0 | 616 / 39，确认 0 | 不变 |
| `EXT<n>` 档案 | 265 / 确认 67 | 265 / 确认 67 | 不变（295 EXT 全覆盖） |
| `card-*`（施工卡） | 119 / 确认 40 | 119 / 确认 40 | 不变 |
| 剩余待办（pending+overflow） | 2,148（fn 839 / point 1,309） | 2,114（fn 709 / point 1,405） | fn 降、point 涨 |

逐条复核结果：

1. **「高价值类型已清零」成立**：12:25 的 pending（1,411）+ overflow（703）里只有 `fn-*` 与 `point-*`，**0 条** `EXT`/`card`/`column`/`doc` 类待办。
2. **「界面 fn 产出 0」成立**：892→1,110 篇，确认型一直 0；模板「不得据名判控件可见」把结论锁死。
3. **「point 的确认型是机械句」成立**：随机抽 8/8 都是「EXT n 对应某某，argc 与压栈一致」这类形状断言；该比例 23.5%→24.4%，不随产量提升。
4. **上稿一处措辞要更正**（已改文档）：精编里写「W09/W10/W11 确认型为 0」不准——11:53 时 W10 是 1 条，12:25 是 15 条；但 15 条全是「唯一先例是 X 在 ip=… 调用 EXT n，只支持调用记录，不支持签约/解约/落盘」这种单点调用记录，仍在「单点=无新知识」结论内。`docs/RESEARCH_DIGEST_20270101.md` 与 `NATIVE_RESEARCH_DIGEST.md` §18.4 已更正。
5. **待办结构在漂移**：fn 在降（839→709）、point 在涨（1,309→1,405）——每篇 fn 报告的 `NEXT:` 又派生 1 个界面 point，形成「低产→派生更多低产」的自我喂料。按 10.7 篇/min，2,114 条 ≈ 3.3 小时 8 槽满载。

**结论**：农场该「换战场」，不是停。已完成的 295/295 EXT 档案 + 119 张卡是净增量；剩下 2,114 条是模板上就不可能闭环的类型。

## 1. 必须保留（红线，不许顺手改）

- 只读沙箱（`config.toml` `read-only` / `network_access=false`）与 `prompt()` 的「不得写文件、不得访问其他目录/网络/进程/存档」。
- `verdict()` / `validate()` 的硬校验只许加严：`KEY_DONE` 结尾、引用行必须出现在 facts、`EXT n` 必须在 facts、地址必须来自本批。
- 词典只读：`ref-vm-ext-safe.md`、`ref-db-columns-safe.md`、`save_columns.md`、`save_schema.md`、`EXT-295.md`。
- 已产出 4,199 篇、295 份 EXT 档案、119 张卡、各 lane 的 `queue.json` 的 `history`/`done` 不删不改；不重做 done。
- 「不能声称实机验证」这句话保留。

## 2. 问题一句话

高价值池（EXT 参数槽、施工卡、列/落盘边界）已 100% 做完且无剩余；剩余 2,114 条全是「候选/未证」模板产能，且 fn 每产一篇还会再多派生一个界面 point。

## 3. P0：止血（改 `pcm_w.py`，30 分钟内可上）

### P0-1｜fn 池只留「有信息量」的子集

- 位置：`plan()` 里 W08 的 fn 生成循环（`for f in sorted(functions,key=score): ... jobs['W08'].append(item)`）。
- 改法：仅当以下任一成立才生成 item，其余函数不入池：
  - `len({s.ext for s in functions[f]}) >= 2`（一函数多 EXT），或
  - `any(s.ext in WRITE for s in functions[f])`（含写型/比赛内组 EXT）。
- 连带要改：`require(sum(len(j.index) for j in jobs['W08']+src.extra['W08']) == sum(map(len,src.calls.values())), 'index coverage')` 会因过滤失败 → 改成只对过滤后函数集合断言（或删掉该 `require`，把覆盖数打进日志）。
- W16 镜像池由 `split_pool()` 自动缩小，不必另改。
- overflow 里剩余的 W08 269 + W16 434 条 fn：**不删**，按 P0-3 冻结。

### P0-2｜界面路不再派生 point

- 位置：`enqueue_leads()` 里 `follow = extension(dest, item, idx)` 之后。
- 改法：`if TYPES.get(dest) == '界面': continue`（W08/W16 的 `NEXT:`/`CROSS:` 不再入 point 队列）。
- 依据：12:25 时 W08 pending 674 / W16 pending 442 绝大多数是界面 point；这是「低产→派生更多低产」的主源。

### P0-3｜冻结低产类（不动数据，可回滚）

- 新常量：`FREEZE_LOW_YIELD = True`（或读环境变量 `PCM_W_FREEZE=1`），命中即跳过派发（不置 hold、保持原状态，重启可逆）：
  - `key` 以 `point-` 开头，或 `key` 以 `fn-` 开头；**且** `TYPES[k]` 为 `界面`（W08/W16）。
- 落点（三处都要改，否则会空转或复发）：
  1. `head(k)`：`pending.sort(...)` 之后**跳过**冻结项，只返回第一个非冻结条目；`POOL[k]` 弹出同理。
     - 注意：不要给 `origin` 塞新值——`pending.sort(key=lambda e:('seed','cross','overflow','NEXT').index(e['origin']))` 会 `ValueError`。
     - 冻结项不要从 `pending` 里真正丢弃（那是队列状态）；如要挪走，必须落到新键 `s['frozen']`，不能丢。
  2. `eligible(k,now)`：`bool(s['pending'] or POOL[k] or share(k))` 要与冻结口径一致（只剩冻结项时应判「不可派」），否则调度会反复调用 `head()` 空转，且看板会把该路误显示为「共享候补」。
  3. `share(k)`：备路借料时也跳过冻结项，避免 W09–W16 把冻结条目又捡回去。
- 验收：重启后看板仍显示这些条目（不丢）但不派发；空出的槽转去跑 P2 新题池（见 §5），或落 `等新证据`。

## 4. P1｜point 按函数合并（改 `extension()`）

- 现状：`extension(k,parent,idx)` 一 ip 一条（`key='point-'+ip`），同函数 N 个 ip → N 篇（W02 615 篇里 360 point + 188 case 是同一批函数反复叙述）。
- 改法：
  - `key = 'fnpts-' + fnaddr`（fnaddr 取 CALL 行里的函数地址 `@0x…`）；
  - `rows` = 该函数内**全部** CALL 正行 + 原 `others[:12]` + 同 EXT 的其他调用点；
  - `goal` 写成「按函数核查 N 个点：ip1 EXT a / ip2 EXT b …。逐点给对齐判断，只交付一条<该路类型>」。
- `enqueue_leads()` 的去重（`done`/`pending`/`CLAIMED`）逻辑不变（key 变了自然生效）。
- 单测（`test_pcm_w.py`）补 3 项：同函数两 ip → 1 个 key；不同函数不合并；已 done 的 `fnpts-*` 不再入队。

## 5. P2｜换战场：新开 4 个题池（推荐 W17–W20）

> 目的：把算力从「再产 2,000 条候选」转到「把已有候选变成可施工」。池子来源都已在盘上，不要重新发明数据源。

### W17 DRILL｜冲突 / 矛盾 EXT 的「前序未解」下钻

- 固定清单（12:25 复核）：
  - 逐点复核推翻汇总「压栈已对齐」的 **14 个只读 EXT**：`1092, 1113, 1137, 1207, 1236, 1247, 1272, 1663, 236, 242, 280, 81, 91, 972`
  - 源记载自相矛盾的 **4 个 EXT**：`1270, 1306, 1323, 1605`
  - 细节在 `pcm32/w/W04/Phase_W04-EXT<n>.md` 的 `⚠ 逐点复核` 行、`pcm32/w/W12/Phase_W12-EXT<n>.md` 的 `⚠ 未解决` 行。
- 粒度：每个 EXT 的每个异常点（超出 / 不足 / 前序未解）1 篇；每篇只拿该 CALL 行往上 **60 行左右** 的 facts。
- 必答四问：① 前序多出的项属于哪条产生指令（给 ip + 指令 + 值来源）；② 与 argc 的对齐结论（一致 / 不足 N / 超出 N）；③ 能否定槽位类型（能/不能 + 理由）；④ 还缺什么。
- 新 `drill_verdict`（只加严）：至少 2 个 `0x` 地址来自本批 facts；`EXT n` 必须在 facts；结论行不得出现「绑定 / 实机」；缺项判「引用待补」。

### W18 CLOSE｜施工卡「前提闭合」

- 输入：119 张施工卡（W06 47 + W07 35 + W14 13 + W15 24），只筛卡内「推定压栈一致 / 对齐」的点。
- 粒度：1 卡 1 篇（卡内多点可续篇）；每篇对每个一致点给三选一：**已闭合**（有来源指令链）/ **部分闭合** / **未解**，并写「可用于 Mod 的最短前提」。
- 硬校验：每点必须带本批 facts 里的 `ip=0x…` 与 `CALL EXT n argc=k`，否则拒绝。

### W19 GAPS｜主摘要 §9 老堵点定向（4 题各 1 篇起，可续篇但要附缺口清单）

1. **Q5 原生拒绝冷却写入者**：列 `DYN_cyclist.iContract_refusal_cooldown`（8343 行全 0）+ 已知递减 `InterSeason 0x2d7c60 → DecreaseRefusalCooldown 0x2d1550`；要候选写者函数（名+地址）或「穷尽清单」。
2. **M43 难度 config 键映射**：如 `GAM_config.gene_i_transfert = 0x3B28` 这类 config 键 → 难度选项。
3. **M44 星级阈值**：`GetCyclistCategoryFromRank` 的等号边界 → 星级映射。
4. **AI 战术规约**：M01 `CanContinueAttack`、M03 `SynchronizeWithClients`、M04 `CanTrainReturnForStageVictory` 所在规约的条件面。

每篇必须引用本批 facts 内的地址，给「已证 / 候选 / 否证」三段。

### W20 REFUTE｜反例提纯（低优先，先跑 20 篇验收）

- 输入：W 路 7,608 条 `[强推断] 反例`（12:25 计），优先 lane：W01→iRole、W03→兴趣/冷却、W02/W10→签约落盘。
- 产出：`反例对象 | 反例依据（地址/列号） | 适用范围` 一条一款；同对象归并。
- 目的：沉淀「不能怎么用」的一页清单（例如 iRole 不能用 `DYN_contract_cyclist_offer.iRole 0xA08`、`gene_i_hierarchy 0x910` 顶替）。

### 池子挂载方式（二选一，推荐 A）

- **A（推荐）**：新开车道 `W17`–`W20`，扩 `TITLES/TYPES/CHECKS`（`prepare_state` 里 `for k in TITLES` 会自动建 progress）；`MIRROR` 不必扩（新题池不再分镜路）；`pcm32_board.pyw` 的车道行与排序同步补齐。
- **B（省事）**：W17/W18 挂进现有 `W04/W05/W06/W07` 池，用 `drill-*` / `close-*` 前缀 key；W19/W20 仍建议单独池（否则类型校验会打架）。

## 6. P3｜任务模板要改，否则下轮还是 0（改 `prompt()`）

- 现在的模板措辞（「不得据名判控件可见」「只交付一条X」「仅列为…候选」）**已经把结论锁死**，所以 fn / 列 / 单点注定 0 确认。新题池要允许判定：
  - 结论行允许 `[直接] 结论：确认|否证|未闭合：…`，但**必须**跟「地址链」与「反例边界」；
  - 写明终止条件：「找不到前序产生指令 → 写未解，不猜」；
  - 沿用现有反例条款：同名 / 相邻 / 同值不得当绑定。
- `validate` 相应加严：`drill_verdict` / `close_verdict` 必须含 ≥2 个本批地址、`EXT n` 清单、结论词 ∈ {确认, 否证, 未闭合}。

## 7. 明确不做

- ❌ 放宽 sandbox / 开网络 / 写存档 / 启动游戏 / 实机验证。
- ❌ 删旧产物、重跑 done、改词典 / 索引 / `EXT-295.md`。
- ❌ 把「压栈已对齐」当派单或施工前提（题面必须写 ⚠ 引用冲突条）。
- ❌ 给 W08/W16 再加新函数；不再新开「界面 fn」池。
- ❌ 动正在跑的控制器 / 看板进程（由用户手动 DRAIN→重启；Codex 只改代码 + dry-run）。

## 8. 完成判据（Codex 自查）

1. `test_pcm_w.py` 全绿，新增 ≥5 项：fn 过滤、界面不派生 point、冻结门控、`fnpts-*` 合并、`drill_verdict`/`close_verdict` 拒绝用例。
2. dry-run（`python -X utf8 pcm_w.py --check` 或等价）输出并贴进报告：
   - 过滤后 fn 池函数数（应远小于 304）；
   - 界面 point 派生数 = 0；
   - W17 条目数（14+4 个 EXT 的异常点总数）；
   - W18 条目数（一致点条数）；
   - W19 = 4；W20 首批 ≥ 20。
3. W17/W18/W19 各跑出 1 篇样例，`validate` 通过，结论含地址链，样例贴进 `build/` 或提交说明。
4. `repair_interrupted()` / pilot.lock 行为不变；重启后不重做已有 done。
5. 不动 4,199 篇已产出、295 份 EXT 档案、119 张卡。

## 9. 可直接粘给 Codex 的开场

> 读 `D:\Desktop\work\pcm2026-汉化\docs\codex-farm-adjust-brief-2027-01-01.md`（先看 §0 复核数），再读 `docs\RESEARCH_DIGEST_20270101.md` 与 `docs\NATIVE_RESEARCH_DIGEST.md` §18。按任务书改 `cli-pair\pcm_w.py`：P0 冻结 fn/point 与界面路派生、P1 单点按函数合并、P2 新开 W17 DRILL / W18 CLOSE / W19 GAPS / W20 REFUTE、P3 改模板与 verdict（只加严）。全程只读沙箱、不启动游戏、不写存档、不改 translations/resources；先出 dry-run 数字，再跑 1 篇样例；**不要动正在运行的控制器进程**。
