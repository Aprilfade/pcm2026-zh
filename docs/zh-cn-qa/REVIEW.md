# PCM26 简中质检交付独立复核

**通过。** [QA.md](QA.md) 和 [USAGE.md](USAGE.md) 的验收命令、当前回归用例及已声明的限制与副本相符。39 项测试全部通过，真实译文 5,435 条，0 个硬错误。未复现需要修复的缺陷。仅新增本报告，保留检查器、测试、清单及原资料。

## 执行记录

在副本根目录使用 Windows PowerShell 5.1.26100.10248、Python 3.12.10。先读两份文档，再核对源码和清单。运行了以下命令，输出仅在内存中比对。

```powershell
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
python -I -B tests/test_check_zh_cn.py -v
python -I -B tools/check_zh_cn.py translations/zh-CN.json
python -I -B tools/check_zh_cn.py translations/zh-CN.json --format json
python -I -B tools/check_zh_cn.py translations/zh-CN.json --omit-id-notes --format json
$lines = @(python -I -B tools/check_zh_cn.py translations/zh-CN.json --omit-id-notes --format csv)
Get-FileHash -LiteralPath translations/zh-CN.json,issues.csv -Algorithm SHA256
```

- 测试输出为 `Ran 39 tests in 3.096s`、`OK`，退出 0，无跳过。文件头 BOM、链接参数换绑、双花括号、字面量 `\r` 和中文错误参数的回归案例均通过。
- 真实扫描均退出 0。完整 JSON 为 `rows=5435, errors=0, reviews=35, comparison=not_requested, baseline_rows=null`。过滤后隐藏 29 项，余 6 项。覆盖统计与 QA 一致，包括 3,594 个美元变量、814 个链接、46 个标签和 1,381 个转义序列。
- 另用 `python -I -B -` 通过标准库 subprocess 捕获原始字节。以同一译文分别指定 `--format text`、`--format json`、`--format csv`，带与不带 `--omit-id-notes` 各跑两次。12 次退出 0，标准错误均为空，六组各自逐字节一致。两组 CSV 的 11 个字段与相应 JSON 全部相符，文本汇总一致。

| 原始标准输出 | 字节 | 实测 SHA256，与 QA 一致 |
|---|---:|---|
| 完整 JSON | 11,314 | b699621d11f04b75a09156890ff09bc42954b752b82ed06321d08b583a9c8231 |
| 过滤 JSON | 2,928 | 683d54bb96ac1da4e984e92f2fa6e51032eab693dba708bfc3e2d756960810b2 |
| 过滤 CSV | 1,650 | fbb972b711c3d4b91fda6a9a3489adf091ccf8c887a0182a62eab1c010039aa0 |

过滤 CSV 含表头共 7 行，与 [issues.csv](issues.csv) 字节相同。QA 的 PowerShell 字符串比对也通过。未执行 USAGE 中覆盖清单的写入步骤。

## 退出码与基准

以下为子进程实测参数，命令前缀均为 `python -I -B tools/check_zh_cn.py`。

| 追加参数 | 退出码 | 输出摘要 |
|---|---:|---|
| `translations/zh-CN.json --baseline translations/zh-CN.json --omit-id-notes --format json` | 0 | compared，两侧各 5,435 条，无差异。隐藏两侧共 58 项标识提示，保留输入侧 6 项术语提示 |
| `translations/zh-CN.json --baseline translations/style.json --omit-id-notes --format json` | 1 | baseline 报 root，skipped_invalid_index |
| `translations/zh-CN.json --baseline "不存在的目录/中文 译文.json" --omit-id-notes --format json` | 1 | baseline 报 read_error，skipped_invalid_index，无虚构增删 |
| `"不存在的目录/中文 译文.json" --omit-id-notes --format json` | 1 | input 报 read_error，coverage 为 null。另测 text、csv 均能输出诊断 |
| 不传参数，或传 `translations/zh-CN.json --format 错格式` | 2 | 标准输出为空，标准错误可按 UTF-8 解码，非法参数保留中文 |

复用测试中的内存读取器做对照。删掉整行和另一行的完整变量后，无基准时无提示，有合成基准时分别报 missing_id 和 format_delta。再更改标识及合法摘要后报两项 changed_field 和一项 missing_id，跳过该行格式推断。重复 ID 的基准会跳过对比。链接内重排参数及 CRLF 换 LF 未误报，交换两个链接中的参数报一项 format_delta，退出 0。

## 只读性与待人工确认项

- 对比执行前后 12 份已有文件的大小、UTC 修改时间和 SHA256，全部相同。独立进程成功与失败后也逐次比对了译文、样式和清单。译文 1,312,186 字节，SHA256 为 `f09c9f2dc525d8ec77822edb546aad7547648828755f7dd30b924c7f69af7d03`。
- 按数组位置回查 35 项的 ID 和标识。28 个空标识及 18190、18267 共用标识均属实，只作提示。过滤后 ID 5000 的术语项仍在。项目指定的 15 个 ID 均存在且满足规则。日期控件相关文本 3874、16946，乘法表达式 18110，缩写 18480 和不同语境的 31、19719 均未触发提示。
- 清单中 4 项中置信、2 项低置信。4571／2378、5000／4223、19564／18190 三对同摘要且仅所列措辞不同。16943／805、19585／1338、19607／805 三对“日历／赛历”摘要不同。六项均有文本依据，是否统一取决于界面或岗位语境，优先确认 19585 和 1338 是否指同一列表。

## 未验证项

副本缺少独立同版基准、完整非空源项索引和已确认的保留清单。自比仅验证读入和对齐，无法据此认证元数据原值、源文占位符完整性或 125 条保留范围。Windows 中文路径成功样例含会被归一化消去的目录段，未测最终文件名为中文的磁盘文件。仅复测当前版本，未回放历史修复前的失败次数。全程离线，未执行原项目套件、构建、安装、服务或游戏，未验证实际渲染。
