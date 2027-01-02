# PCM26 存档路径边界测试

`tests/test_pcm26_paths.py` 新增 17 个 unittest 用例。每个用例在仓库根目录下创建独立的 `TemporaryDirectory`，只用空文件和固定的修改时间模拟存档。用例临时替换 `os.environ` 和 `Path.home()`，用 `Path.stat` 模拟访问被拒绝。

`tools/pcm26_paths.py` 修了以下问题。

- 所有账户都没有有效 Career 文件时，`cloud_dir()` 以前会取一个空账户。现在按函数说明返回 Cloud 根目录，`latest_career()` 的占位路径也回到根目录下的 `Career_2.cdb`。查询不会创建它。
- 匹配 `Career_*.cdb` 的目录、无法查询文件状态的候选曾经可能被当成存档。现在只取能确认是普通文件的候选，按名称查找遇到访问错误也会继续。
- 检查某个账户目录失败时，以前会丢掉整个账户列表。现在只跳过出错的目录。

保留原有优先级。指定 `PCM26_CLOUD_DIR` 会限定搜索范围，`PCM26_SAVE` 直接指定 `latest_career()` 的结果，即使文件尚不存在。`find_save(name)` 先查根目录的同名文件，再按账户顺序查，找不到才回退到最新存档。测试还覆盖了缺失、空白或被文件占用的 Cloud，中文和空格路径，多账户排序，根目录与账户的候选比较，APPDATA 回退，以及源码和打包模式下的工具目录。

只改了上述工具、专项测试和这份记录。未动助手包内的副本，未运行游戏，未读写真实存档，未实机验证。

## 专项结果

Python 3.12.10。开始时没有同名测试文件，命令和输出如下。

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_pcm26_paths.py -v
```

```text
Ran 0 tests in 0.000s

NO TESTS RAN
```

补测试后、改工具前，先跑 12 个，再加到 16 个。改完工具后重跑 16 个，最后补上空 Cloud 用例并固定同名目录的时间，再跑 17 个。下面是同一命令的摘要，省略逐项日志与路径。

```powershell
.\.venv\Scripts\python.exe -X utf8 -B -m unittest discover -s tests -p test_pcm26_paths.py -v
```

```text
Ran 12 tests in 1.500s
FAILED (failures=2, errors=1)

Ran 16 tests in 1.654s
FAILED (failures=4, errors=1)

Ran 16 tests in 2.700s
OK

Ran 17 tests in 2.047s
OK
```

为让修复前后使用完全相同的 17 个用例，还把 Git 中的原版加载到内存回测。没有切换工作区文件。

```powershell
@'
from pathlib import Path
import subprocess, sys, types, unittest
source = subprocess.check_output(["git", "show", "HEAD:tools/pcm26_paths.py"])
old = types.ModuleType("tools.pcm26_paths")
old.__file__ = str(Path("tools/pcm26_paths.py").resolve())
sys.modules[old.__name__] = old
exec(compile(source, old.__file__, "exec"), old.__dict__)
suite = unittest.defaultTestLoader.discover("tests", pattern="test_pcm26_paths.py")
assert sys.modules["test_pcm26_paths"].paths is old
result = unittest.TestResult()
suite.run(result)
for test, _ in result.failures:
    print("FAIL", test._testMethodName)
for test, details in result.errors:
    print("ERROR", test._testMethodName, details.splitlines()[-1].split(":")[0])
print(f"run={result.testsRun} failures={len(result.failures)} errors={len(result.errors)}")
sys.exit(not result.wasSuccessful())
'@ | .\.venv\Scripts\python.exe -X utf8 -B -
exit $LASTEXITCODE
```

```text
FAIL test_directory_named_like_a_save_is_ignored
FAIL test_no_career_in_any_account_falls_back_to_root
FAIL test_only_candidate_is_unreadable
FAIL test_unreadable_account_does_not_hide_other_accounts
ERROR test_unreadable_candidate_does_not_hide_its_sibling PermissionError
run=17 failures=4 errors=1
```

## 隔离检查

倒序执行用例，逐个检查环境和 `Path.home` 恢复情况，并统计临时目录残留及以下 Python 审计事件中指向目录外的字符串路径。审计只覆盖列出的事件。

```powershell
@'
import os, sys, unittest
from pathlib import Path
from unittest.mock import patch
suite = unittest.defaultTestLoader.discover("tests", pattern="test_pcm26_paths.py")
case = sys.modules["test_pcm26_paths"].Pcm26PathsTests
tests = list(unittest.defaultTestLoader.loadTestsFromTestCase(case))
roots, outside = [], []
def audit(event, args):
    if event == "tempfile.mkdtemp":
        roots.append(Path(args[0]))
    if event in ("os.scandir", "os.listdir", "os.utime", "os.mkdir", "os.remove", "os.rmdir", "open"):
        if isinstance(args[0], str) and not any(Path(args[0]).is_relative_to(d) for d in roots):
            outside.append(event)
sys.addaudithook(audit)
env = {key: "unused" for key in ("APPDATA", "PCM26_SAVE", "PCM26_CLOUD_DIR")}
with patch.object(os, "environ", env), patch.object(Path, "home", side_effect=AssertionError) as home:
    result = unittest.TestResult()
    for test in reversed(tests):
        test.run(result)
        assert os.environ is env and Path.home is home
assert len(roots) == len(tests) and all(p.parent == Path.cwd() for p in roots)
print(f"run={result.testsRun} passed={result.wasSuccessful()} restored=True")
print(f"fixtures={len(roots)} remaining={sum(p.exists() for p in roots)} outside={len(outside)}")
assert result.wasSuccessful() and not outside and not any(p.exists() for p in roots)
'@ | .\.venv\Scripts\python.exe -X utf8 -B -
exit $LASTEXITCODE
```

```text
run=17 passed=True restored=True
fixtures=17 remaining=0 outside=0
```

## 全套测试

两次都从工作区内的临时目录提供用户目录、临时目录和存档环境变量。首次运行时，已有的 VM 测试会从 APPDATA 探测存档，不能直接用本机环境运行。两次都在同一套隔离设置下执行下面的命令，输出只摘录测试名和统计行。

```powershell
@'
import os, subprocess, sys, tempfile
from pathlib import Path
with tempfile.TemporaryDirectory(dir=".") as tmp:
    root = Path(tmp).resolve()
    for key in ("TEMP", "TMP", "TMPDIR", "APPDATA", "LOCALAPPDATA", "USERPROFILE", "HOME"):
        os.environ[key] = str(root)
    os.environ["PCM26_CLOUD_DIR"] = str(root / "Cloud")
    os.environ["PCM26_SAVE"] = str(root / "Cloud" / "Career_2.cdb")
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    run = subprocess.run([sys.executable, "-X", "utf8", "-B", "-m", "unittest",
                          "discover", "-s", "tests", "-v"], capture_output=True, encoding="utf-8", errors="replace")
    for line in run.stderr.splitlines():
        if line.startswith(("Ran ", "FAILED (", "OK", "FAIL: ", "ERROR: ")):
            print(line)
    sys.exit(run.returncode)
'@ | .\.venv\Scripts\python.exe -X utf8 -B -
exit $LASTEXITCODE
```

改动前的全套基线如下。

```text
ERROR: test_s2_full_settlement_matches_truth (test_challenge_vm.TestVMSemantics.test_s2_full_settlement_matches_truth)
ERROR: test_s5_missing_ranking_row_degrades (test_challenge_vm.TestVMSemantics.test_s5_missing_ranking_row_degrades)
ERROR: test_s6_rider_pool_matches_truth (test_challenge_vm.TestVMSemantics.test_s6_rider_pool_matches_truth)
ERROR: test_install_preflight_and_clean_uninstall (test_supermod.ReleaseTests.test_install_preflight_and_clean_uninstall)
ERROR: test_install_reinstall_restore_and_hash_guards (test_supermod.ReleaseTests.test_install_reinstall_restore_and_hash_guards)
FAIL: test_s4_all_fail_penalty_and_floor (test_challenge_vm.TestVMSemantics.test_s4_all_fail_penalty_and_floor)
Ran 203 tests in 1617.279s
FAILED (failures=1, errors=5)
```

运行期间工作区另有其他测试增改，包括 `tests/test_challenge_vm.py`。全套前后收集的用例不同，路径修复的对照以上面相同的 17 个用例为准。第二次使用相同的 Python 参数和环境，改用 `subprocess.Popen` 逐行显示模块进度。

```text
ERROR: test_install_preflight_and_clean_uninstall (test_supermod.ReleaseTests.test_install_preflight_and_clean_uninstall)
Ran 257 tests in 1759.287s
FAILED (errors=1)
```

这条安装预检错误在基线也有。沿用上面的临时目录和环境设置，分别用以下命令复跑单个用例和所在的整个测试类。两次都通过。全套只保留了错误名和汇总，无法据此确定报错原因。未重新跑第三轮全套，不能把复跑结果算作整套通过。

```powershell
.\.venv\Scripts\python.exe -X utf8 -B -m unittest discover -s tests -p test_supermod.py -k test_install_preflight_and_clean_uninstall -v
.\.venv\Scripts\python.exe -X utf8 -B -m unittest discover -s tests -p test_supermod.py -k ReleaseTests -v
```

```text
test_install_preflight_and_clean_uninstall (test_supermod.ReleaseTests.test_install_preflight_and_clean_uninstall) ... ok
Ran 1 test in 30.168s
OK

test_install_preflight_and_clean_uninstall (test_supermod.ReleaseTests.test_install_preflight_and_clean_uninstall) ... ok
test_install_reinstall_restore_and_hash_guards (test_supermod.ReleaseTests.test_install_reinstall_restore_and_hash_guards) ... ok
Ran 5 tests in 68.370s
OK
```

## 工作区检查

`git diff --check -- tools/pcm26_paths.py` 没有输出，退出码为 0。以下只列本次涉及的文件，未提交或推送。

```powershell
git status --short -- tools/pcm26_paths.py tests/test_pcm26_paths.py PROGRESS-pcm-pathstests.md
```

```text
 M tools/pcm26_paths.py
?? PROGRESS-pcm-pathstests.md
?? tests/test_pcm26_paths.py
```

TASK_DONE
