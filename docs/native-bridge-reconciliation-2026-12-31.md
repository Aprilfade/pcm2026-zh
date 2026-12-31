# 桥接表三方对账（可复用数据）— 2026-12-31

> 对象：Codex 收口批次的 45 份 `Phase_M*-bridge.md`（截至 16:40 共 **1210 行**）。
> 对账：**桥接行 × EXT 字典（1574 条） × 存档结构 save_schema（124 表/1010 列） × N 批符号 RVA 字典（1397 条）**。
> 产物：`tools/native_digest/bridge_reconciled.json`（全字段）、`bridge_reconciled.tsv`（grep 用）、`bridge_query.py`（查询/CLI）、`reconcile_bridge.py`（重算）。

## 1. 字段说明（JSON 每行）

| 字段 | 含义 |
|---|---|
| `lane` / `ext` / `ext_name` / `argc` | 路、EXT 编号/名称/参数个数（直接来自桥接表） |
| `native_func` / `native_rva` | 桥接表给的原生函数与 RVA |
| `confidence` | 桥接表原值：`词根候选，未证绑定`(627) / `仅同篇，未建立映射`(344) / `同名候选，未证绑定`(239) |
| `source` | 调用例/来源篇（如 `M41-0043 L117`） |
| `dict_calls` | 字典 `ref-vm-ext-safe.md` 里的「调用例」；无则 `无` |
| `rva_check` | `match`(578) / `mismatch`(1) / `unknown`(631：N 字典未收录或多址) |
| `columns_claimed` / `columns_verified` / `columns_missing` | 桥接表「列验证」原文，及其中在 `save_schema.md` 命中的列、未命中的列 |
| `flag` / `flag_note` | 本次复核标记：`rva_conflict`(1) / `semantic_mismatch`(4) / 空=clean(1205) |

## 2. 对账结果（1210 行）

| 对账项 | 结果 |
|---|---|
| EXT 编号/名称/参数个数 vs 字典 | **1210 / 1210 全一致**（0 缺、0 名差、0 参数差） |
| RVA vs N 批符号字典 | **578 一致 / 1 冲突 / 631 N 未收录**（未收录≠错，只是 N 没追到） |
| 列验证 | 489 行有声称；解析出 **431 个列名命中 `save_schema`**、**4 个未命中**（`gene_sz_name_first`×2、`gene_sz_name_last`×1、`iPatienceTries`×1，疑遮盖/未导出） |
| 可信度分布 | 全部仍是候选：词根 627 / 仅同篇 344 / 同名 239；**0 条已证绑定**；寄存器顺序 1210 行全是「未知」 |
| 问题行（flag） | **5 行**（1 条 RVA 冲突 + 4 条语义误配） |

### 5 条问题行

| flag | 路/EXT | EXT（参数） | 桥接候选 | 依据 |
|---|---|---|---|---|
| rva_conflict | M20 1253 | DateYMD_IsLeapYear(none) | CDateYMD::CheckDate `0x6f35c0` | N 字典 CheckDate=`0x6f36a0`；同表 1241/1259 也是 `0x6f36a0`；DLL 实测 `0x6f35c0` 为另一日期校验函数（调 GetMaxDayOfMonth@0x6f3bd0）。**该行作废** |
| semantic_mismatch | M41 1130 | GameManager_SendNewsStageConfirmation(1) | TrainingStage_Preparation::RemoveProgramNews `0x4f1cb0` | 字典调用例 `Dialbox_BookStage_Click`（报名弹窗），语义、调用方均不符 |
| semantic_mismatch | M41 525 | EvalFormatedString(2) | CAssert::fnFormatString `0x7961f0` | 字典调用例 `DashBoardNewsRow_Set`（新闻行渲染），不符 |
| semantic_mismatch | M45 169 | Database_GetNumTables(1) | DBS_CDatabaseSubset::SelectTable `0x7bf3f0` | 字典调用例 `FastListForm_BuildTitleJoin, bHasContentOnDB`，不符 |
| semantic_mismatch | M28 1230 | GameManager_IsHierarchyTeammate(1) | GM2_CGameProcess_LeaderRequests::CheckTeammateRequestNews `0x35c260` | 无字典调用例，仅「Teammate」词根 |

## 3. 怎么直接用（给后续 AI / 其他项目）

```python
import sys; sys.path.insert(0, "tools/native_digest")
from bridge_query import query, load

query(ext=1230)                     # 按 EXT
query(native="DeleteTransferNews")  # 按原生函数名（子串、忽略大小写）
query(lane="M41")                   # 按路
query(flag="rva_conflict")          # 只看问题行
query(clean=True)                   # 只要无 flag 的
load()["stats"]                     # 总统计
```

命令行：

```
.venv\Scripts\python.exe -I -B -X utf8 tools\native_digest\bridge_query.py --ext 991
... --native TeamEval --lane M15
... --flag semantic_mismatch
... --stats
```

要 grep 直接看 `tools/native_digest/bridge_reconciled.tsv`（制表符分隔，首行表头）。

重算（数据源变了再跑）：

```
.venv\Scripts\python.exe -I -B -X utf8 tools\native_digest\reconcile_bridge.py "<native 目录>"
```

## 4. 使用建议与局限

- **它仍是候选池，不是授权清单**：1210 行没有一条 `已证绑定`；`rva_check=match`（578 行）只能说明桥接 RVA 与 N 字典一致，不说明 VM 能调到。
- 推荐过滤顺序：`flag 为空` → 优先 `rva_check=match`（578）或 `columns_verified` 非空（171 行两者兼有）→ 看 `dict_calls` 是否与目标子系统相符 → 再看 `confidence`（同名 > 词根 > 仅同篇）。
- `rva_check=unknown` 的 631 行不是错的，只是 N 批 1397 条符号字典里没有这个函数名/多址；需要时回原 M 篇看 `原生RVA` 的出处。
- `dict_calls=无` 不代表该 EXT 不用，只是字典没给示例调用脚本；这类只能靠原生侧函数体语义或实机验。
- 本表不替代 `vm_ext/EXT-295.md`：那张表管「EXT 调用点与压栈样本」，本表管「EXT ↔ 原生函数 ↔ 存列的候选与对账」。
