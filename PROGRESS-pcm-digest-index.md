# PCM 原生研究摘要查询

只读 `docs/NATIVE_RESEARCH_DIGEST.md`。附录 A 是早期快照，§11.2 的 24 条增量单独标来源。附录 B 的 RVA 按原行保留多值，§8 的 10 项按原编号保留。§5、§6 提供主题词，§17、§18 补充后文明确标出的提醒。只索引文档记载，不据此认定调用关系或实机效果。

## 动手前

使用仓库已有的 Python 3.12.10。以下命令在仓库根目录的 PowerShell 运行。固定行段只用于独立核对这份快照。

```powershell
$py = '.\.venv\Scripts\python.exe'
$doc = 'docs/NATIVE_RESEARCH_DIGEST.md'
(Get-FileHash $doc -Algorithm SHA256).Hash
& $py -B -X utf8 -c "from pathlib import Path; import sys; s=Path(sys.argv[1]).read_text(encoding='utf-8').splitlines(); a,b,c,p=s[367:662],s[671:2068],s[2103:2127],s[314:324]; print('A, B, 11.2, 8:',len(a),len(b),len(c),len(p)); print('EXT unique:',len({r.split('|')[1].strip() for r in a+c}),'multi-RVA:',sum('/' in r for r in b),'RVA occurrences:',sum(r.count('0x') for r in b))" $doc
git status --short -- docs/NATIVE_RESEARCH_DIGEST.md tools/native_digest tests/test_digest_index.py PROGRESS-pcm-digest-index.md
& $py -B -X utf8 -m unittest discover -s tests -p test_digest_index.py -v
```

```text
00B7108F4A24E687580FE9B4155C99CA96F30BF1919FE27FBA40E52A0AD9804D
A, B, 11.2, 8: 295 1397 24 10
EXT unique: 319 multi-RVA: 26 RVA occurrences: 1423

----------------------------------------------------------------------
Ran 0 tests in 0.000s

NO TESTS RAN
```

路径限定的 git status 无输出。已有其他工作区改动未动。上面的测试命令退出 1，基线时尚无对应测试。

## 怎样查

新增 `tools/native_digest/digest_query.py` 和同目录 `digest_index.json`。日常查询只读 JSON。更新摘要后可用 `--build` 重建，输出固定放在脚本旁。只用 Python 标准库。索引中的 `source` 是仓库相对路径，`line` 从 1 起算，`sha256_lf` 对去 BOM、换行统一为 LF 的 UTF-8 正文计算，便于跨检出环境核对。本文首尾的 Get-FileHash 核对原文件字节。

- `ext` 保留编号、原名、参数个数、提及次数及文档列出的路号。附录 A 最多列前四路，841 和 932 沿用表内更正。§11.2 没有提及次数，写为 `null`。
- `symbols` 的 `rva` 始终为数组。按十六进制 DLL RVA 精确查找，保留同名多址及同址多名。§8 指出部分地址可能误配，查询只复现附表，使用前仍需核对原报告。
- `pitfalls` 保留 §8 编号和正文，`notes` 另收 §17 两条实机踩坑、§18.1 四条说明和 §18.5 尾段一条提醒。`topics` 收录 90 路主题。关键词命中主题时会显示对应路号和主题，供回查。
- `--name` 按名称子串查找，`--keyword` 同时查名称、编号、地址、路号、主题及上述提醒，两者均忽略大小写。加 `--json` 输出结果数组。没有匹配时返回空数组。

以下命令与输出按顺序对应。

```powershell
$py = '.\.venv\Scripts\python.exe'
$q = 'tools/native_digest/digest_query.py'
& $py -I -B -X utf8 $q --build
& $py -I -B -X utf8 $q --ext 1055
& $py -I -B -X utf8 $q --name computeprogression
& $py -I -B -X utf8 $q --address 0X0045D7D0
& $py -I -B -X utf8 $q --keyword 假阳性
& $py -I -B -X utf8 $q --keyword 绝无匹配xyz --json
```

```text
ext=319 symbols=1397 pitfalls=10 notes=7
附录 A L489  EXT 1055 GameManager_FireStaff(2)  M13  提及 4 次
共 1 条
§11.2 L2127  EXT 1700 ComputeProgression(6)  M19
附录 B L1459  N17 GM2_CGameProcess_Training::ComputeProgressionLevel  RVA 0x45d230 / 0x45d7d0  [多址，可能误配，见 §8 第 2 条]
附录 B L1460  N17 GM2_CGameProcess_Training::PrecomputeProgressionLevel  RVA 0x45d600
共 3 条
附录 B L1458  N17 GM2_CGameProcess_Training::NewLevelTest  RVA 0x45ca60 / 0x45d7d0  [多址，可能误配，见 §8 第 2 条]
附录 B L1459  N17 GM2_CGameProcess_Training::ComputeProgressionLevel  RVA 0x45d230 / 0x45d7d0  [多址，可能误配，见 §8 第 2 条]
共 2 条
§8 L316  2. **RVA 抽取有假阳性**：附录 B 有 26 条多地址，其中部分是「表格相邻函数被同一正则抓到」的假象（如 `NewLevelTest` 的 `0x45d7d0`）。**用前回查原报告**。
共 1 条
[]
```

## 测试和边界

新增 `tests/test_digest_index.py`。重建前后也比较了 JSON 的原始字节。最后两次故意给出错误参数，退出 2 符合预期。

```powershell
& $py -B -X utf8 -m unittest discover -s tests -p test_digest_index.py -v
$index = 'tools/native_digest/digest_index.json'
$before = (Get-FileHash $index).Hash
& $py -I -B -X utf8 $q --build
"Index SHA256 $before"
"Identical rebuild $($before -eq (Get-FileHash $index).Hash)"
& $py -I -B -X utf8 $q --keyword 职员 | Select-String 'EXT 1055 '
& $py -I -B -X utf8 $q --rva 251E20
& $py -I -B -X utf8 $q --rva 0x251e --json
& $py -I -B -X utf8 $q --rva 0xzz 2>&1 | Select-Object -Last 1
"Exit $LASTEXITCODE"
& $py -I -B -X utf8 $q --keyword '  ' 2>&1 | Select-Object -Last 1
"Exit $LASTEXITCODE"
```

```text
test_cli_shared_rva (test_digest_index.DigestIndexTests.test_cli_shared_rva) ... ok
test_keyword (test_digest_index.DigestIndexTests.test_keyword) ... ok
test_name_and_corrected_ext (test_digest_index.DigestIndexTests.test_name_and_corrected_ext) ... ok
test_snapshot_matches_source (test_digest_index.DigestIndexTests.test_snapshot_matches_source) ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.675s

OK
ext=319 symbols=1397 pitfalls=10 notes=7
Index SHA256 1C75C9295F6C28AB02F718744E4B9B8A6A180F1350861A107554FE9926E98886
Identical rebuild True

附录 A L489  EXT 1055 GameManager_FireStaff(2)  M13  提及 4 次  [M13 职员团队雇佣与工资]
附录 B L888  N02 GM2_News::SetParam  RVA 0xc6c60 / 0x251e20  [多址，可能误配，见 §8 第 2 条]
共 1 条
[]
digest_query.py: error: argument --rva/--address: 请输入十六进制 RVA，例如 0x251e20
Exit 2
digest_query.py: error: 名称或关键词不能为空
Exit 2
```

## 逐条回查

用独立的行段和正则抽取地址，逐一检查每个地址返回的行号集合。另将每条 EXT 拼回原表行，核对已有符号快照和提醒正文。

```powershell
@'
import json, re
from collections import defaultdict
from tools.native_digest import digest_query as d
db = json.loads(d.INDEX.read_text(encoding='utf-8'))
src = d.DOCUMENT.read_text(encoding='utf-8-sig').splitlines()
old = json.loads(d.INDEX.with_name('n_symbols_rva.json').read_text(encoding='utf-8'))
assert {r['name']: dict(lane=r['lane'], rva=r['rva']) for r in db['symbols']} == old
assert len(db['topics']) == 90
for e in db['ext']:
    cells = [str(e['ext']), chr(96)+e['name']+chr(96), str(e['argc'])]
    if e['mentions'] is not None:
        cells.append(str(e['mentions']))
    cells.append(','.join(e['lanes']))
    assert src[e['line']-1] == '| ' + ' | '.join(cells) + ' |'
    assert all(k in db['topics'] for k in e['lanes'])
    hit, = d.search(db, ext=e['ext'])
    assert hit['line'] == e['line']
for p in db['pitfalls'] + db['notes']:
    assert src[p['line']-1].endswith(p['text'])
print('EXT round trips=319, topics=90, pitfalls+notes=17, existing symbol table matches')
expected = defaultdict(set)
for n in range(672, 2069):
    for address in re.findall('0x[0-9a-f]+', src[n-1]):
        expected[int(address, 16)].add(n)
for address, lines in expected.items():
    assert {r['line'] for r in d.search(db, rva=address)} == lines
print('RVA round trips:', len(expected), 'addresses,', sum(map(len, expected.values())), 'references')
'@ | .\.venv\Scripts\python.exe -B -X utf8 -
```

```text
EXT round trips=319, topics=90, pitfalls+notes=17, existing symbol table matches
RVA round trips: 1412 addresses, 1423 references
```

## 仓库回归

全套测试有查找本机存档的分支。两次都给子进程设置仓库内空的临时目录和 APPDATA，使用模拟数据，结束后由 TemporaryDirectory 清理。仅打印汇总与失败用例名，避免带出本机路径。

```powershell
@'
import os, subprocess, sys, tempfile
from pathlib import Path
with tempfile.TemporaryDirectory(dir=Path.cwd()) as root:
    env = dict(os.environ, APPDATA=root, TEMP=root, TMP=root, TMPDIR=root)
    result = subprocess.run([sys.executable, '-B', '-X', 'utf8', '-m', 'unittest',
                             'discover', '-s', 'tests', '-v'], env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding='utf8', errors='replace')
    for line in result.stdout.splitlines():
        if line.startswith(('Ran ', 'OK', 'FAILED', 'FAIL: ', 'ERROR: ')):
            print(line)
    sys.exit(result.returncode)
'@ | .\.venv\Scripts\python.exe -B -X utf8 -
```

新增文件前启动的基线，退出 1。

```text
ERROR: test_s2_full_settlement_matches_truth (test_challenge_vm.TestVMSemantics.test_s2_full_settlement_matches_truth)
ERROR: test_s5_missing_ranking_row_degrades (test_challenge_vm.TestVMSemantics.test_s5_missing_ranking_row_degrades)
ERROR: test_s6_rider_pool_matches_truth (test_challenge_vm.TestVMSemantics.test_s6_rider_pool_matches_truth)
FAIL: test_s4_all_fail_penalty_and_floor (test_challenge_vm.TestVMSemantics.test_s4_all_fail_penalty_and_floor)
Ran 203 tests in 1609.217s
FAILED (failures=1, errors=3)
```

本次代码和测试写完后启动的回归，退出 0。

```text
Ran 257 tests in 1655.773s
OK
```

两轮测试运行期间工作区有并行改动，包括 `tests/test_challenge_vm.py` 和其他新增测试。两次发现的测试集合不同。本次只新增了 4 个索引测试，未改动挑战模块及其测试，基线异常消失的原因未单独验证。

## 补测和收尾

在内存中构造三种错误输入，检查生成器拒绝异常数据。再切换到子目录查询更正过的 EXT 932。

```powershell
@'
from unittest.mock import Mock
from tools.native_digest import digest_query as d
text = d.DOCUMENT.read_text(encoding='utf-8-sig')
for before, after in [('| 19 |', '| 17 |'), ('0x12f6b0', 'bad-rva'), ('## 8. ', '## 88. ')]:
    source = Mock()
    source.read_text.return_value = text.replace(before, after)
    try:
        d.build_index(source)
    except ValueError as e:
        print(e)
    else:
        raise AssertionError(before)
'@ | .\.venv\Scripts\python.exe -B -X utf8 -
Push-Location tools
try { & ..\.venv\Scripts\python.exe -I -B -X utf8 native_digest/digest_query.py --ext 932 }
finally { Pop-Location }
```

```text
L369 重复 EXT 17
L672 RVA 格式有误
缺少标题 ## 8.
附录 A L464  EXT 932 fn_bRessourceManager_UpdateCdiFile(0)  M44  提及 1 次
共 1 条
```

最后检查摘要原始字节、索引、交付文件及最小测试。

```powershell
$doc = 'docs/NATIVE_RESEARCH_DIGEST.md'
(Get-FileHash $doc -Algorithm SHA256).Hash
git diff --exit-code -- $doc
"Source diff exit $LASTEXITCODE"
git status --short -- $doc tools/native_digest tests/test_digest_index.py PROGRESS-pcm-digest-index.md
(Get-FileHash tools/native_digest/digest_index.json -Algorithm SHA256).Hash
.\.venv\Scripts\python.exe -B -X utf8 -m unittest discover -s tests -p test_digest_index.py -v
```

```text
00B7108F4A24E687580FE9B4155C99CA96F30BF1919FE27FBA40E52A0AD9804D
Source diff exit 0
?? PROGRESS-pcm-digest-index.md
?? tests/test_digest_index.py
?? tools/native_digest/digest_index.json
?? tools/native_digest/digest_query.py
1C75C9295F6C28AB02F718744E4B9B8A6A180F1350861A107554FE9926E98886
test_cli_shared_rva (test_digest_index.DigestIndexTests.test_cli_shared_rva) ... ok
test_keyword (test_digest_index.DigestIndexTests.test_keyword) ... ok
test_name_and_corrected_ext (test_digest_index.DigestIndexTests.test_name_and_corrected_ext) ... ok
test_snapshot_matches_source (test_digest_index.DigestIndexTests.test_snapshot_matches_source) ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.443s

OK
```

源文档 SHA-256 与基线一致，索引 SHA-256 与重建前一致。只做了离线验证，未启动游戏，未读取真实存档，未实机验证。改动留在工作区，未提交、未推送。

TASK_DONE
