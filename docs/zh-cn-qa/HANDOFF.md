# PCM26 汉化质检 3/3 交接

**独立副本的静态验收已完成。** Windows PowerShell 5.1、Python 3.12.10 下 39 项 unittest 全部通过。真实译文 5,435 条，退出码 0，硬错误 0 项。默认 35 项复核含 28 个空标识、1 对同名标识和 6 项术语差异。无需重做前两阶段。

## 从这里复核

先读 [QA.md](QA.md) 的失败记录和验证边界，再按 [USAGE.md](USAGE.md) 运行。以下两条命令均只读。

```powershell
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
python -I -B tests/test_check_zh_cn.py -v
python -I -B tools/check_zh_cn.py translations/zh-CN.json --omit-id-notes --format json
```

检查器现在为文件头 BOM 单独报错，并在内存中继续检查可解析的正文。修复了 Windows 中文参数报错的编码、链接中不同占位符换绑漏报、部分数字花括号误报和字面量 `\r` 漏计。保留退出码 0、1、2 和原有复核分级。

两种筛选设置下，文本、JSON 和 CSV 各跑两次，输出逐字节一致。过滤后的 [issues.csv](issues.csv) 与上阶段相同，未重写。六份原资料 SHA256 未变。译文 SHA256 为 `f09c9f2dc525d8ec77822edb546aad7547648828755f7dd30b924c7f69af7d03`。

## 仍需外部证据的事项

- 清单的 6 项需结合界面语境判断。优先看 19585 `TeamCalendarOnly` 与 1338 `TeamCalendar`。两条标识相关，源摘要不同，静态资料不能证明指向同一列表。
- 副本没有同版独立基准。未核实元数据原值、源文占位符完整性或 125 条保留集合。只有得到同版已审译文后才能做独立版本对比。逐项核实保留范围另需保留清单和完整源项索引。
- Windows 已验中文参数、含空格的路径和路径归一化。为遵守六文件限制，没有另建磁盘上实际以中文命名的样本。

## 约束

只在此副本使用 `python -I -B`。可写范围限于检查器、对应测试、QA.md、issues.csv、USAGE.md 和本交接。原资料只读，未改译文或正式项目。禁止联网、服务、游戏、安装、导入构建脚本、存档、二进制、凭据和外部项目。副本无 Git 元数据。只执行独立测试，避免原套件触发安装与包操作。
