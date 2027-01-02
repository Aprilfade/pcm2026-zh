# PCM26 译文格式核对

本轮离线核对了 5435 条译文，5345 条一致，39 条数量不同，另有 51 条仅顺序不同，原文匹配失败 0 条。90 条都是严格比对的差异，尚不能据此认定为游戏显示错误。没有发现能确定的格式笔误，未改 `translations/zh-CN.json`，未运行游戏。

## 手改译文后怎么查

在仓库根目录运行以下命令。`tools/check_translation_format.py` 只用 Python 标准库和已有的 `tools/check_zh_cn.py` 里的变量、链接、标签规则。已有工具的基准比较使用两份中文的计数，这次新增的工具直接比较英文与当前译文的有序序列。

~~~powershell
.\.venv\Scripts\python.exe -B tools\check_translation_format.py
~~~

`translations/zh-CN.json` 只有原文摘要。默认英文来自 `tools/build.py` 生成的本地 `build/catalog.json` 的 `source` 字段，不使用其中缓存的中文。这个文件不随 Git 分发。也可以显式给出路径，原文文件须为包含 `idloc`、`strid`、`source` 的 JSON 对象数组。

~~~powershell
.\.venv\Scripts\python.exe -B tools\check_translation_format.py translations\zh-CN.json --source build\catalog.json
~~~

按 `idloc` 对齐后核对 `strid` 和原文 SHA-256，避免拿错版本。退出码 0 表示一致，1 表示有格式差异，2 表示输入有误或有译文无法核对。仅本次核对的 5435 条计入分母，另外 125 条保留原文的记录不在译文文件里。

逐条输出编号和原因。先比较每个格式项的次数，完全相同再查顺序。如果同时缺少和多出格式项，还会指出首处差异。位置从 1 数起，链接起点、终点和内部变量分别计数。字面 `\n` 和实际 LF 分开计。内部比较变量名、链接名和完整标签，允许链接显示文字翻译。诊断省略可自由填写的文本和属性。

## 改动前的盘点

用 `.\.venv\Scripts\python.exe -B -` 从标准输入执行只读统计。以下为输出摘录，前五列依次为目录条数、目录唯一编号数、译文条数、译文唯一编号数、匹配条数。

~~~text
5560 5560 5435 5435 5435 Counter({'translated': 5435, 'preserved': 125})
metadata mismatches 0 0
changed since catalog 0
~~~

1813 条英文含格式项，其余 3622 条也检查了译文是否多出格式项。原文有 3594 个 `$` 变量、814 个 `#` 链接、46 个标签、1141 个字面 `\n`、336 个 `\"` 和 18 个 `\t`。译文对应的 `\"` 为 230 个，`\t` 为 10 个。两侧都没有实际换行符。98 个百分号都用于普通百分比，未见 printf 或 `{0}` 类编号占位符。后两种语法用合成样本测试，避免将 `% to` 错识别为 printf。

~~~powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_check_zh_cn.py
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_project.py -k test_catalog_rules
~~~

~~~text
Ran 39 tests in 40.853s
OK
exit=0
Ran 1 test in 0.027s
OK
exit=0
~~~

## 90 条差异的完整编号

以下按原因分组，每个编号只列一次。没有条目少了变量、链接、标签或换行。逐条核对后，链接名和链接内的变量组合也一致。

| 数量差异 | 条数 | idloc |
|---|---:|---|
| 少 2 个 `\"` | 29 | 130、2216、2217、2218、2361、4001、11682、11688、16419、16420、16469、16501、16962、18028、18029、18081、18640、18644、18645、18646、18647、18648、18682、18692、18730、19081、19082、19113、19345 |
| 少 4 个 `\"` | 5 | 2214、10160、18632、19253、19270 |
| 少 6 个 `\"` | 2 | 10158、18707 |
| 少 8 个 `\"` | 1 | 16301 |
| 少 8 个 `\"` 和 5 个 `\t` | 1 | 1028 |
| 少 3 个 `\t` | 1 | 1029 |

38 条共少 106 个转义双引号。21 条的中文弯双引号数量与少掉的数量相同，3 条有部分弯双引号，14 条没有弯双引号。标点取舍需结合译意判断。1028、1029 共少 8 个制表符，`tools/pcm2026_release.py` 对这两条有专门处理，`tests/test_project.py` 要求中文不含字面 `\t`，因此保留现状。1028 同时涉及两类转义，按一条计算。

| 仅顺序不同 | 条数 | idloc |
|---|---:|---|
| 命名变量顺序变化，链接名顺序一致 | 43 | 795、991、1220、1289、1581、9471、9565、9619、9623、9787、9905、9969、9972、9983、9990、9992、10223、10224、10284、10305、10391、10403、10410、10551、10606、10609、10619、10620、10643、11458、11459、11482、16266、16412、16413、16434、16810、17008、18241、18318、18327、18328、18455 |
| 命名变量和链接名顺序都变化 | 5 | 9624、9982、10319、10557、16835 |
| 仅转义双引号相对于链接的位置变化 | 3 | 10687、10689、18101 |

48 条命名变量换序可能来自中英文语序差异。静态核对无法判断译文语义，未自动调换位置。没有发现格式项跨行移动。

## 运行结果

默认命令的实际输出摘录如下。程序列出 90 行编号和原因后汇总。

~~~text
idloc=130 数量或类型不同，缺少 \"×2
idloc=795 顺序不同，原文第1项（变量）移至译文第4项
idloc=1028 数量或类型不同，缺少 \"×8、\t×5
idloc=1029 数量或类型不同，缺少 \t×3
rows=5435 checked=5435 ok=5345 count=39 order=51 issues=90 invalid=0
exit=1
~~~

另用 `.\.venv\Scripts\python.exe -B -` 独立提取当前原文实际出现的变量、链接边界、标签和反斜杠序列，逐条断言提取结果与工具相同，再用排序后的列表区分数量和顺序差异。独立统计输出如下。

~~~text
profile Counter({False: 3622, True: 1813})
source Counter({'variable': 3594, 'escape': 1495, 'link': 814, 'end': 814, 'tag': 46})
independent Counter({'ok': 5345, 'order': 51, 'count': 39})
~~~

又在 `tools` 目录下用显式路径调用工具。用 Python 从上面两张表解析各组编号，与程序逐条输出做集合比较，并按引号、制表符数量及变量、链接名顺序复算分组。

~~~powershell
..\.venv\Scripts\python.exe -B check_translation_format.py ../translations/zh-CN.json --source ../build/catalog.json
~~~

~~~text
report groups: [29, 5, 2, 1, 1, 1, 43, 5, 3]
report matches CLI: 90 unique IDs
rows=5435 checked=5435 ok=5345 count=39 order=51 issues=90 invalid=0
~~~

缺少原文文件时也做了实测。

~~~powershell
.\.venv\Scripts\python.exe -B tools\check_translation_format.py --source .\build\fmtcheck-missing-catalog.json
~~~

~~~text
输入错误，无法读取原文目录（默认 build/catalog.json，可用 --source 指定）（FileNotFoundError）
missing=2
~~~

## 测试

`tests/test_translation_format.py` 用合成数据覆盖重复、缺失、额外项、同数换序、同类改名、链接内外移动、转义与实际控制符、原文错版、重复编号、无效文件和输出脱敏。最后补测了改错变量名的情况，避免提示里只有两项同类计数却找不到改错的位置。以下为仓库根目录执行的命令和结果摘录。

~~~powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_translation_format.py -v
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v -k test_translation_format -k test_check_zh_cn -k test_catalog_rules
git diff --exit-code -- translations/zh-CN.json
git status --short -- tools/check_translation_format.py tests/test_translation_format.py translations/zh-CN.json PROGRESS-pcm-fmtcheck.md
~~~

~~~text
Ran 12 tests in 5.811s
OK
exit=0
Ran 52 tests in 41.902s
OK
exit=0
diff=0
?? PROGRESS-pcm-fmtcheck.md
?? tests/test_translation_format.py
?? tools/check_translation_format.py
~~~

第一次全库测试在会话中断后无法取回结果，未计入验证。重跑时工作区的赛季测试已改用模拟数据。用仓库内的临时目录隔离测试进程的 `TEMP`、`TMP`、`TMPDIR`、`APPDATA`、`LOCALAPPDATA`，未接触真实存档。全库测试在最后补充变量改名定位提示和对应测试之前启动，最终版本另跑了上面的 52 个译文相关测试，两次结果有重叠。

~~~powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
~~~

~~~text
Ran 259 tests in 1590.672s
OK
exit=0
~~~

TASK_DONE
