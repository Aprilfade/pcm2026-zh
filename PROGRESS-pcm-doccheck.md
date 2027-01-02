# 文档里的数字和仓库实值

本轮只新增只读检查器、离线测试和本记录，保留已有工作区改动。检查范围为根目录的 README.md、AGENTS.md 和 docs 下的 Markdown。检查器只输出报告，不修改被检查的文件。

## 动手前的快照

用 Python 3.12.10 统计文档、译文和工具。对文档与数据源按相对路径和文件内容计算汇总摘要，便于复查。工作区有并行改动，最初看到 tools 顶层有 176 个 Python 文件，取下面这份基线时已是 177 个。

```powershell
$OutputEncoding=[System.Text.UTF8Encoding]::new($false)
@'
from pathlib import Path as P
import json,re,collections
def read(name): return P(name).read_text(encoding='utf-8-sig')
import hashlib
docs=[P('README.md'),P('AGENTS.md'),*sorted(P('docs').rglob('*.md'))]
files=docs+[P(s) for s in ('translations/zh-CN.json','resources.json','paimon-assistant/version.json','tools/build.py','Install.ps1','nego-mod/build_nego_mod.py','challenge-mod/build_challenge_mod.py')]
h=hashlib.sha256()
for p in files:
    h.update(p.as_posix().encode()+b'\0'+hashlib.sha256(p.read_bytes()).digest())
print('docs',len(docs),'inputs',len(files),'sha256',h.hexdigest())
z=json.loads(read('translations/zh-CN.json'))
print('rows/unique/nonempty',len(z),len({r['idloc'] for r in z}),sum(bool(r['zh'].strip()) for r in z))
print('resources',len(json.loads(read('resources.json'))),'assistant',json.loads(read('paimon-assistant/version.json'))['version'])
print('tools top/recursive',len(list(P('tools').glob('*.py'))),len(list(P('tools').rglob('*.py'))))
print('script/test/progress',[P(s).exists() for s in ('tools/check_doc_numbers.py','tests/test_doc_numbers.py','PROGRESS-pcm-doccheck.md')])
'@ | .\.venv\Scripts\python.exe -B -X utf8 -
```

```text
docs 594 inputs 601 sha256 30cc0eca9fa3eed5028dc18ac3602339eb86641f4cf03a46bfa30979b21d10ab
rows/unique/nonempty 5435 5435 5435
resources 14 assistant 3.0
tools top/recursive 177 190
script/test/progress [False, False, False]
```

本地 build/payload/manifest.json 的构建号是 26869579，和当前安装器不同。译文文件只有已译行，不能据此证明保留项的数量和身份。

## 怎么读这份清单

`tools/check_doc_numbers.py` 只用 Python 标准库，按脚本所在位置确定仓库根目录。它读取数据和构建脚本里的声明，不导入构建模块，不执行安装器。默认输出文本，`--format json` 输出结构化结果。退出码 0 表示没找到差异，1 表示清单非空，2 表示输入或参数有问题。

默认核对当前文档。docs/lanes、docs/zh-cn-qa/reviews、文件名以横线分隔年月日结尾的报告，以及已识别的历史段落可以用 `--include-history` 加入。脚本按关键词、单位和项目常用格式匹配，未覆盖任意自然语言改写。行号从 1 开始，同一行的不同指标各算一处。

本次默认有 17 处差异，其中 6 处是直接对照文件的偏差，2 处需要复核统计范围，2 处依赖推算，另外 7 处是同一旧汉化版本的发布示例。

- AGENTS.md 中的汉化、助手、两个 Mod 版本和两处构建号与现值有差异。安装器备份目录指向 27476508，构建器的 BUILD_IDS 也收录了它。构建器同时保留旧版条目，不能把所有受支持版本都当成当前目标。
- README 标明助手**发布包** v2.11。本机 paimon-assistant/version.json 写 v3.0，两个启动器源码里的 APP_VERSION 为 2.7。这里选版本元数据作本地对照，未联网核实实际发布包、也未核实可执行文件版本。脚本数量按 tools 顶层所有 .py 文件计，含本检查器，不含子目录和助手副本。“约 175”只标为复核。
- 实数是 5,435 条非空译文，idloc 唯一。若沿用 README 声明的 125 条保留项，合计 5,560，覆盖率 97.8%。AGENTS.md 的 5,563 和 97.7% 彼此算术相符，和这套合计口径相差 3 条，不能据此认定漏译。只有 build/payload/manifest.json 的构建号和汉化版本都相符，且计数自洽时才使用其中的保留数。
- docs/RELEASING.md 的命令、包名和标签示例仍用 v0.7.0-preview。历史版本说明保留原意，不自动修订。

## 直接运行

```powershell
.\.venv\Scripts\python.exe -B -X utf8 tools/check_doc_numbers.py
"exit=$LASTEXITCODE"
```

```text
扫描 30 份文档，核对 75 处，差异 17 处
默认略过归档与旧版记录，可用 --include-history 一并核对。
  译文 5435（translations/zh-CN.json）
  资源 14（resources.json）
  助手 v3.0（paimon-assistant/version.json）
  汉化 v0.8.7-preview（tools/build.py manifest.update）
  构建号 27476508（Install.ps1 备份目录 + tools/build.py BUILD_IDS）
  工具脚本 178（tools/*.py 顶层，含检查器）
  谈判 Mod v1.4.0（nego-mod/build_nego_mod.py）
  挑战 Mod v2.0.0（challenge-mod/build_challenge_mod.py）
  保留 125（README.md:15 声明，未经同版清单验证）
  总数 5560（译文 + 保留）
README.md:10 [复核] 助手  文档 v2.11 → 对照 v3.0（paimon-assistant/version.json）
AGENTS.md:12 [偏差] 助手  文档 v2.11 → 对照 v3.0（paimon-assistant/version.json）
AGENTS.md:12 [偏差] 汉化  文档 v0.8.6-preview → 对照 v0.8.7-preview（tools/build.py manifest.update）
AGENTS.md:13 [偏差] 构建号  文档 26869579 → 对照 27476508（Install.ps1 备份目录 + tools/build.py BUILD_IDS）
AGENTS.md:14 [推算] 总数  文档 5563 → 对照 5560（译文 + 保留）
AGENTS.md:14 [推算] 覆盖率  文档 97.7% → 对照 97.8%（译文 / 总数，按文档精度四舍五入）
AGENTS.md:21 [复核] 工具脚本  文档 175 → 对照 178（tools/*.py 顶层，含检查器）
AGENTS.md:25 [偏差] 谈判 Mod  文档 v1.3.0 → 对照 v1.4.0（nego-mod/build_nego_mod.py）
AGENTS.md:26 [偏差] 挑战 Mod  文档 v0.1.0 → 对照 v2.0.0（challenge-mod/build_challenge_mod.py）
AGENTS.md:64 [偏差] 构建号  文档 26869579 → 对照 27476508（Install.ps1 备份目录 + tools/build.py BUILD_IDS）
docs/RELEASING.md:25 [示例] 汉化  文档 v0.7.0-preview → 对照 v0.8.7-preview（tools/build.py manifest.update）
docs/RELEASING.md:28 [示例] 汉化  文档 v0.7.0-preview → 对照 v0.8.7-preview（tools/build.py manifest.update）
docs/RELEASING.md:33 [示例] 汉化  文档 v0.7.0-preview → 对照 v0.8.7-preview（tools/build.py manifest.update）
docs/RELEASING.md:41 [示例] 汉化  文档 v0.7.0-preview → 对照 v0.8.7-preview（tools/build.py manifest.update）
docs/RELEASING.md:51 [示例] 汉化  文档 v0.7.0-preview → 对照 v0.8.7-preview（tools/build.py manifest.update）
docs/RELEASING.md:52 [示例] 汉化  文档 v0.7.0-preview → 对照 v0.8.7-preview（tools/build.py manifest.update）
docs/RELEASING.md:58 [示例] 汉化  文档 v0.7.0-preview → 对照 v0.8.7-preview（tools/build.py manifest.update）
exit=1
```

加上归档再跑一遍，对 JSON 的结果做汇总。历史差异只提供对照，不算进上面 17 处。

```powershell
$OutputEncoding=[System.Text.UTF8Encoding]::new($false)
@'
from collections import Counter
import json, subprocess, sys
r=subprocess.run([sys.executable,'-B','-X','utf8','tools/check_doc_numbers.py','--include-history','--format','json'],capture_output=True,encoding='utf-8')
d=json.loads(r.stdout)
print('exit',r.returncode,'documents',d['documents'],'checks',sum(d['checks'].values()))
print(Counter(m['kind'] for m in d['differences']))
print(Counter(m['metric'] for m in d['differences'] if m['kind']=='历史'))
'@ | .\.venv\Scripts\python.exe -B -X utf8 -
```

```text
exit 1 documents 594 checks 380
Counter({'历史': 298, '示例': 7, '偏差': 6, '复核': 2, '推算': 2})
Counter({'构建号': 264, '汉化': 17, '助手': 16, '谈判 Mod': 1})
```

## 回归和只读验证

`tests/test_doc_numbers.py` 在仓库内的临时目录中构造小样本。首次试跑中发现括号消失会拼接日期和版本、分母和百分比，已保留数字之间的分隔符。人工复查归档时还发现译文样本数、空译文计数可能被当成总数，已加区分并覆盖“核对了 5,436 条译文”这种写法。

```powershell
.\.venv\Scripts\python.exe -B -X utf8 -m unittest discover -s tests -p test_doc_numbers.py -v
"exit=$LASTEXITCODE"
```

```text
test_cli_status_and_json (test_doc_numbers.DocNumbersTests.test_cli_status_and_json) ... ok
test_current_manifest_takes_precedence (test_doc_numbers.DocNumbersTests.test_current_manifest_takes_precedence) ... ok
test_history_examples_and_comparisons (test_doc_numbers.DocNumbersTests.test_history_examples_and_comparisons) ... ok
test_matching_files_are_unchanged (test_doc_numbers.DocNumbersTests.test_matching_files_are_unchanged) ... ok
test_nested_docs_and_multiple_claims_on_one_line (test_doc_numbers.DocNumbersTests.test_nested_docs_and_multiple_claims_on_one_line) ... ok
test_old_manifest_cannot_override_arithmetic (test_doc_numbers.DocNumbersTests.test_old_manifest_cannot_override_arithmetic) ... ok
test_samples_and_empty_counts_are_not_translation_totals (test_doc_numbers.DocNumbersTests.test_samples_and_empty_counts_are_not_translation_totals) ... ok
test_separate_preserved_statement_after_ratio (test_doc_numbers.DocNumbersTests.test_separate_preserved_statement_after_ratio) ... ok
test_unrecognized_installer_target_is_an_input_error (test_doc_numbers.DocNumbersTests.test_unrecognized_installer_target_is_an_input_error) ... ok

----------------------------------------------------------------------
Ran 9 tests in 1.345s

OK
exit=0
```

重跑开头的基线命令，输出如下。

```text
docs 594 inputs 601 sha256 7271634731b615b0a1d643b28eda7c1f5eeed9d6e1dab43894c69b59782e81bc
rows/unique/nonempty 5435 5435 5435
resources 14 assistant 3.0
tools top/recursive 178 192
script/test/progress [True, True, True]
```

两次大快照跨过了工作区里的其他修改。两个 Mod 构建文件在初次记录之后有变化，本轮没有改它们。为单独验证检查器是否写文件，我将本地构建清单也加入比对，连续运行默认和全量两种模式，比较前后 602 个文件的修改时间和内容摘要。

```powershell
git diff --name-only -- README.md AGENTS.md docs/ translations/zh-CN.json resources.json tools/build.py Install.ps1 paimon-assistant/version.json nego-mod/build_nego_mod.py challenge-mod/build_challenge_mod.py
git status --short -- PROGRESS-pcm-doccheck.md tools/check_doc_numbers.py tests/test_doc_numbers.py
$OutputEncoding=[System.Text.UTF8Encoding]::new($false)
@'
from pathlib import Path as P
import hashlib, subprocess, sys
files=[P('README.md'),P('AGENTS.md'),*sorted(P('docs').rglob('*.md'))]
files += [P(s) for s in ('translations/zh-CN.json','resources.json','paimon-assistant/version.json','tools/build.py','Install.ps1','nego-mod/build_nego_mod.py','challenge-mod/build_challenge_mod.py','build/payload/manifest.json')]
def snapshot():
    return {f:(f.stat().st_mtime_ns,hashlib.sha256(f.read_bytes()).digest()) for f in files}
a=snapshot()
print('newer than initial log', [p.as_posix() for p in files if p.stat().st_mtime_ns>P('PROGRESS-pcm-doccheck.md').stat().st_mtime_ns][:12])
for options in ([],['--include-history','--format','json']):
    r=subprocess.run([sys.executable,'-B','-X','utf8','tools/check_doc_numbers.py',*options],stdout=subprocess.DEVNULL)
    print('exit', r.returncode)
b=snapshot()
print('checked', len(a), 'changed',sum(a[f]!=b[f] for f in files))
'@ | .\.venv\Scripts\python.exe -B -X utf8 -
```

```text
warning: in the working copy of 'challenge-mod/build_challenge_mod.py', CRLF will be replaced by LF the next time Git touches it
challenge-mod/build_challenge_mod.py
nego-mod/build_nego_mod.py
?? PROGRESS-pcm-doccheck.md
?? tests/test_doc_numbers.py
?? tools/check_doc_numbers.py
newer than initial log ['nego-mod/build_nego_mod.py', 'challenge-mod/build_challenge_mod.py']
exit 1
exit 1
checked 602 changed 0
```
