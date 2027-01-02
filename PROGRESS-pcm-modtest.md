# 两个独立 Mod 的 VM 离线测试

新增 24 项测试，另在两项原有构建测试里补了真实补丁点的断言。只检查工作区内的构建器、合成字节和本地 CHK。没有启动游戏、读取游戏内存或使用真实存档，未实机验证。开始时 nego-mod/build_nego_mod.py 已有其他改动，保留原工作区内容。

## 复现环境和基线

以下 PowerShell 设置让临时目录留在工作区，旧测试的存档查找只能看到不存在的目录。报告只保留测试输出中与结果相关的行。

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONUTF8='1'
$env:TEMP = $env:TMP = $env:TMPDIR = (Resolve-Path -LiteralPath build).Path
$env:APPDATA = Join-Path $env:TEMP 'pcm-modtest-empty'
if (Test-Path -LiteralPath $env:APPDATA) { throw 'test appdata must be absent' }
$env:PCM26_CLOUD_DIR = Join-Path $env:APPDATA 'empty'
$env:PCM26_SAVE = Join-Path $env:APPDATA 'missing.cdb'
```

```text
python -V
Python 3.13.14
.\.venv\Scripts\python.exe -V
Python 3.12.10

python -m unittest
Ran 0 tests in 0.000s
exit=5

.\.venv\Scripts\python.exe -m unittest discover -s tests -v
ERROR: test_s2_full_settlement_matches_truth (test_challenge_vm.TestVMSemantics.test_s2_full_settlement_matches_truth)
TypeError: '>=' not supported between instances of 'NoneType' and 'int'
ERROR: test_s5_missing_ranking_row_degrades (test_challenge_vm.TestVMSemantics.test_s5_missing_ranking_row_degrades)
TypeError: '>' not supported between instances of 'NoneType' and 'NoneType'
ERROR: test_s6_rider_pool_matches_truth (test_challenge_vm.TestVMSemantics.test_s6_rider_pool_matches_truth)
FAIL: test_s4_all_fail_penalty_and_floor (test_challenge_vm.TestVMSemantics.test_s4_all_fail_penalty_and_floor)
AssertionError: None != 0
Ran 203 tests in 1561.686s
FAILED (failures=1, errors=3)
exit=1
```

默认命令原先未进入 tests 目录，已添加 tests/__init__.py。旧挑战测试依赖个人存档，隔离后取不到车队预算。tests/test_challenge_vm.py 现为每个用例构造独立的赛季数据，含 5 胜、15 天领骑、20 次登台以及其他队的成绩和稀疏行键。保留六项结算断言及模拟器按显式参数加载数据的接口。临时构建改用上下文管理，已清理基线测试留下的两个临时输出目录。

在 VM 修复前运行第一批 22 项，按异常分组的输出摘录如下。部分用例当时缺少新校验函数或异常类型不符，不能把失败数量当作缺陷数量。

```text
python -m unittest tests.test_vm_boundaries
2x AssertionError: b'\x01\xff' != b'\x01'
6x struct.error: 'I' format requires 0 <= number <= 4294967295
2x KeyError: 'missing'
4x FAIL: test_label_at_end_or_inside_operand
1x Ran 22 tests in 0.477s
1x FAILED
exit=1
```

## 直接证据和修复

- ChkInfo 固定截取原版代码长度，短段会读入后继数据，扩展段会漏掉追加部分。现在按 0xF137C 的小端长度取代码，拒绝短头和大于剩余输入的长度。两个构建测试都比对完整扩展代码。
- unwrap_cxe 原先会接受压缩流末尾额外加一个字节并同步增大压缩长度的输入。现在验证头、压缩长度、解压长度、流结束和尾随数据。非法 opcode 和残缺指令原先能被普通模式下的断言拦截，现在显式抛出带偏移的 ValueError。
- Asm.finish 原先能把块尾或操作数位置作为标签目标。a.jmp_label('end') 后立即 a.label('end')，基址 0x100 得到 1405010000，恰好跳到末字节之后。后续补测用 a.label("start")、a.raw(b'\x05')、a.jmp_label("start") 得到 misaligned fixup, before: 051400010000，跳转源被前一条指令吞入。现在校验回填源、局部目标、重复或缺失标签和 32 位地址范围，在副本上回填，允许重复换基址。
- VM 写入的地址是块基址加局部标签偏移，以代码段起点为零。两个构建器现在通过 validate_code 检查完整代码中的 0x14、0x15、0x16、0x0D，排除 0x0F 外部索引。原先已有构建后断言，现可直接报告源和目标。挑战原先只比对预期字节，谈判另查起点。check_hook 还要求原始指令恰好 5 字节，避免覆盖操作数或只覆盖长指令的一部分。当前样本未发现原补丁点偏移错误。
- tests/test_supermod.py 的 test_vm_asm_copies_identical 要求三份 VM 文件一致，因此同步了 supermod/vm_asm.py。没有更改其他合并 Mod 实现或版本校验。

两个构建器均绑定 Build 27476508。使用以下 Python 片段核对本地解压样本，输出依次为大小、SHA-256、代码长度、指令数及补丁点原始字节。文件偏移为 0xF1380 加下列 VM 偏移，不涉及原生 RVA。

```python
from pathlib import Path
import sys, hashlib
sys.path.insert(0, "nego-mod")
import vm_asm as vm
b = Path("build/pcm_cxe_chk.bin").read_bytes()
c = vm.ChkInfo(b).code
print("CHK", len(b), hashlib.sha256(b).hexdigest(), hex(len(c)), len(vm.decode_linear(c)))
for offset in (0x427ca4, 0x427e24, 0x4278fe, 0x1f9699, 0x3330f8):
    print(hex(offset), c[offset:offset+5].hex())
```

```text
CHK 6486476 3a5c8b49ecdc35830886f4d56d00854c1730343e26b8d8b0012e7a6f5c53648b 0x47ea6d 845179
0x427ca4 4899010000
0x427e24 48b3010000
0x4278fe 486b010000
0x1f9699 481b000000
0x3330f8 4aaf380000
```

## 新增用例

tests/test_vm_boundaries.py 按路径加载两份 vm_asm.py，避免同名导入缓存。以下每个方法由 TestNegoVM 和 TestChallengeVM 各执行一次，共 24 项，不依赖本地 CHK。

| 方法 | 覆盖边界 |
| --- | --- |
| test_exact_instruction_lengths | 空串，1、5、7、9 字节指令拼接和精确结束 |
| test_every_truncated_operand | 四种多字节指令逐字节截短 |
| test_invalid_opcode_at_start_and_after_operand | 0x58、0xff，首字节和非零偏移 |
| test_chk_respects_declared_code_length | 代码尾额外字节、声明过长和短头 |
| test_cxe_exact_stream_length | 正常往返、错头、压缩和解压长度、截断、损坏和尾随数据 |
| test_forward_backward_rebase_and_absolute_jump | 正反向标签，重复换基址，固定地址不变 |
| test_jtrue_skip_and_last_u32_address | 条件跳过、最大合法地址、负基址和溢出 |
| test_missing_or_duplicate_label | 缺失和重名标签 |
| test_label_at_end_or_inside_operand | 块尾、操作数内部目标 |
| test_fixup_source_inside_operand | 回填源错位 |
| test_complete_code_targets | 四种跳转或内部调用的首尾、越界、指令内部和外部索引 |
| test_hook_offset_width_and_expected_bytes | 末条合法钩子、偏移 ±1、负数、越界、文件偏移混用、错宽度和错原字节 |

另在 tests/test_nego_mod.py 检查四个跳转目标、相邻字节和解约槽填充范围，在 tests/test_challenge_mod.py 检查 0x3330F8 前后原代码不变、末尾重放和跳回 0x3330FD。

## 修复后验证

```text
python -m unittest -v tests.test_challenge_vm
Ran 6 tests in 12.074s
OK
exit=0

python -m unittest tests.test_vm_boundaries tests.test_nego_mod tests.test_challenge_mod
Ran 38 tests in 74.949s
OK
exit=0

.\.venv\Scripts\python.exe -m unittest discover -s tests -p 'test_vm_boundaries.py'
Ran 24 tests in 0.012s
OK
exit=0

git diff --check -- nego-mod/ challenge-mod/ supermod/vm_asm.py tests/test_challenge_vm.py tests/test_nego_mod.py tests/test_challenge_mod.py
diff-check=0
```

Git 对挑战构建器和测试有 CRLF 转 LF 提示，保留了文件原换行风格。工作区同期有其他测试文件加入，全套数量会随发现时点变化。网关中断前的两次全套回归未能取回结果，以下记录恢复后重新执行的默认命令。

```text
python -m unittest
