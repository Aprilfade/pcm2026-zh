# PCM26 简中译文离线质检

在副本根目录使用 Windows PowerShell 5.1 和 Python 3.12。检查器只读指定的本地文件，使用标准库，无需安装依赖。报告写到标准输出，参数错误写到标准错误。两个流均用 UTF-8。检查器不保存文件，不导入构建脚本。

## 快速检查

```powershell
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
python -I -B tests/test_check_zh_cn.py -v
python -I -B tools/check_zh_cn.py translations/zh-CN.json
python -I -B tools/check_zh_cn.py translations/zh-CN.json --omit-id-notes --format json
```

第一条 Python 命令用 unittest 跑合成样本和真实译文的只读子进程测试。后两条分别查看完整报告和按内容筛选的 JSON。每次运行后立即读取 `$LASTEXITCODE`。本次真实结果和复现校验见 [QA.md](QA.md)。

### 输入与基准

使用 **无 BOM 的 UTF-8 非空 JSON 数组**。每条需要整数 `idloc`、字符串 `strid`、64 位小写十六进制的 `source_sha256` 和非空字符串 `zh`。路径含中文或空格时用引号。基准应为同版、独立审核过的译文快照，结构相同。当前副本未提供此文件。有合法本地快照时，按实际文件名替换示例路径。

```powershell
python -I -B tools/check_zh_cn.py "translations\zh-CN.json" --baseline "审校 资料\同版基准.json" --format json
```

项目按 `utf-8` 解码后调用 `json.loads`。输入或基准的文件头有 UTF-8 BOM 时，检查器报 `ERROR utf8_bom`，退出码为 1。它只在内存中跳过首个 BOM，继续检查可解析的正文。第二个 BOM 仍导致 JSON 错误。字符串内部的 U+FEFF 属于格式字符。不会自动改写或转码文件。

## 退出码和报告

| 退出码 | 含义 |
|---|---|
| 0 | 没有硬错误，仍需查看 `reviews` |
| 1 | 至少一个硬错误，包括无法读取输入 |
| 2 | 命令行参数错误 |

默认文本和 `--format json` 带统计。JSON 包含汇总 `summary`、待检文件的计数 `coverage`、问题列表 `issues`。待检文件无法可靠建立 ID 索引时 `coverage` 为 `null`。`--omit-id-notes` 只隐藏 `blank_strid` 和 `shared_strid` 两类提示，`omitted_id_notes` 为隐藏数，`reviews` 为仍显示的复核数。硬错误和同一行的内容问题始终保留。

CSV 每项一行，无问题时仅含表头。仅需要更新 [issues.csv](issues.csv) 时执行以下命令。它会覆盖该清单。Windows PowerShell 5.1 的 `>` 可能改写编码，应显式使用无 BOM 的 UTF-8。不要把输出重定向到输入或基准。

```powershell
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$lines = @(python -I -B tools/check_zh_cn.py translations/zh-CN.json --omit-id-notes --format csv)
$status = $LASTEXITCODE
if ($status -ne 0 -or $lines[0] -notlike 'severity,code,*') {
    throw "未覆盖清单，检查器退出码 $status"
}
[System.IO.File]::WriteAllLines((Join-Path (Get-Location).Path 'docs/zh-cn-qa/issues.csv'), [string[]]$lines, [System.Text.UTF8Encoding]::new($false))
```

## 如何判读

- `catalog` 指 `input` 或 `baseline`。`row` 从 1 开始，表示数组中的第几条，文件级错误无条目号。重复对象键所在行不采信任何一个重复值。CSV 中可能被表格程序当作公式的字符串会加单引号。
- CSV 的 `code` 是规则代码，`category` 为中文类别，`evidence` 对应 JSON 的 `message`，`suggestion` 是建议。保留原始 `idloc` 与 `strid` 方便定位。若原标识为空则不补写。
- `confidence` 描述证据强弱。高表示可直接核对的格式条件或基准差异，中表示有相同摘要和用词对照等证据，低表示界面语境有待确认。是否属于硬错误由 `severity` 单独决定。
- **ERROR** 包含非法 UTF-8、JSON 解析失败、顶层类型错误或空数组、条目非对象、重复对象键、缺少必填字段、附带 `source`、字段类型不符、重复 `idloc`、哈希格式不符、空译文及非法字符。ID 要求整数，排除布尔值。哈希须完整匹配 `[0-9a-f]{64}`。
- **REVIEW** 包含空白 `strid`、不同 ID 共用非空标识、附加字段、可疑格式字符和新增 ID。外文、赛事代码、单位、占位符及相同哈希本身不触发警告。
- 字符串中的孤立代理码位和控制字符为硬错误。译文允许 LF 与 CRLF，实际制表符和单独 CR 转人工复核。Unicode 格式字符和 U+FFFD 也转复核。仅含空白或格式字符的译文仍报空译文。
- 对出现的指定 ID 复用项目文本规则。381–392 对应 1月到 12月，1575 为“经理模式”，1028、1029 禁止字面量 `\t`，1029 还应包含“洲际赛历”。

## 内容复核

对待检译文检查模式、月份和部分历史用词。仅在存在对应标签时提示赛事语境的“日历”。同摘要的用语对限于“赛道剖面／路线剖面”“特别致谢／特别鸣谢”“项目经理／项目主管”，还要求上下文文字相同。ID 顺序用于选择一条记录展示差异，不表示哪一条正确。

格式检查识别 `$NAME`、`#名称{内容}`、`style`、`CheckDatabase`、`CheckRaces` 和转义引号等。会检查部分链接编号和标签嵌套，允许没有变量的链接文字。没有独立基准时无法判断一个完整变量是否丢失，也无法从哈希还原英文。新内容提示均为人工复核，详见 [QA.md](QA.md)。

## 对比规则

两侧均执行结构和指定 ID 的项目规则。用语、局部标记和同摘要差异提示针对待检文件。按 `idloc` 对齐，允许调整条目顺序和修改 `zh`。基准 ID 消失报 `ERROR missing_id`，当前新增报 `REVIEW added_id`。改号会同时体现为缺失与新增。同 ID 的 `strid` 和 `source_sha256` 必须逐字相等，空标识也不可擅改。变化报 `ERROR changed_field`。

元数据匹配、摘要格式正确且双方译文均为字符串时，比较变量、链接及其参数、已知标签、字面量 `\n`、`\r`、`\t`、`\"`、实际换行和制表符的次数。实际 LF 和 CRLF 均计一次换行。也识别部分 `%s`、`%d`、`%1$02d`、`{0}` 格式。链接内单独统计参数，例如 `#A{0}` 是数字文字，`#A{{0}}` 含编号参数。只调整参数顺序或改纯文字标签不会报警。改变链接绑定或次数会报 `REVIEW format_delta`，箭头表示从基准到当前的次数变化。需要人工核对修改意图。

| `summary.comparison` | 能得出的结论 |
|---|---|
| `not_requested` | 无基准。只做单文件检查，无法认证格式正确的摘要、标识原值、缺失的整条记录或完整消失的占位符 |
| `skipped_invalid_index` | 请求了对比，但一侧不可读、重复 ID、重复对象键或索引无效。检查错误后重试，避免把无法解析的条目判为漏项 |
| `compared` | 完成按 ID 对齐。仍需看 `errors` 和复核项，无法证明基准来源或两份文件共同内容正确 |

## 集成建议

1. 在离线审校流程中分开运行上述 unittest 和完整 JSON 检查。限制测试入口为 `tests/test_check_zh_cn.py`，原项目全套测试会涉及安装、包和其他模块。先检查退出码，再解析报告。
2. 退出码 1 时保留错误明细并阻止继续交付，2 时修正调用参数。返回 0 时按 `code`、`idloc`、`field` 复核新增差异，尤其是 `format_delta`。完整报告保留标识提示，过滤后的 CSV 适合分发给审校人员。
3. 需要验证不可改字段时，显式传入独立同版基准并检查 `comparison` 为 `compared`。记录版本、输入与基准 SHA256、Python 版本和调用参数。相同文件自比只验证读取路径。不要从 ID 间隙、非汉字或行数推断 125 条保留项。
