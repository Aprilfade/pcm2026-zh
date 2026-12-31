# native_digest — pcm32/native M/N 两批报告的摘要脚本

配合 `docs/NATIVE_RESEARCH_DIGEST.md` 使用。全部在仓库根目录跑，输出落到 `build/native_digest/`（已 gitignore）。

```powershell
$P = "C:\Users\ice\Documents\Codex\2026-12-27\https-free-pirten-com-keys-https\work\fish-watch\cli-pair\pcm32\native"
.\.venv\Scripts\python.exe -I -B -X utf8 tools\native_digest\extract.py    $P   # M：每路摘录 + summary.json
.\.venv\Scripts\python.exe -I -B -X utf8 tools\native_digest\extract_n.py  $P   # N：每路摘录 + summary_n.json
.\.venv\Scripts\python.exe -I -B -X utf8 tools\native_digest\latest2.py    $P   # M：每路最近两篇结论
.\.venv\Scripts\python.exe -I -B -X utf8 tools\native_digest\latest2_n.py  $P
.\.venv\Scripts\python.exe -I -B -X utf8 tools\native_digest\highlights.py   $P
.\.venv\Scripts\python.exe -I -B -X utf8 tools\native_digest\highlights_n.py $P
.\.venv\Scripts\python.exe -I -B -X utf8 tools\native_digest\_gen_tables.py $P  # 三张表（输出 build/native_digest/_*.txt）
```

- 报告结构：`## 结论` 下每行 `[直接] / [强推断] / [未解决] / [假设]`；M 另有 `### VM 可达性` 表（`| 对象 | EXT n，参数数目 k | 判定 |`）。
- `summary.json` 的 `exts` 字段：`{EXT编号: [名称, 参数个数, 提及次数]}`；`summary_n.json` 的 `titles` 是该路全部报告标题。
- 快照数据（`summary*.json`、`n_symbols_rva.json`、`lanesym_n.json`）放在本目录，免重跑即可查。
- 重新生成后如需更新 `docs/NATIVE_RESEARCH_DIGEST.md` 的附录，用 `_gen_tables.py` 的 `_mrows/_nrows/_extrows` 加上新的 `_symrows` 替换对应占位符。


## 对账与查询工具（2026-12-31 新增）

- `vm_ext_scan.py`：扫 `build/pcm_cxe_chk.bin` 的 `CALL EXT` 调用点与连续压栈，输出 `build/vm_ext_scan.json`（每个 EXT：调用点数、完整前序数、多数模式、样本函数）；已验证与 Codex `EXT-295.md` 的调用点数 295/295 一致。
- `reconcile_bridge.py "<native>"`：桥接表 × EXT 字典 × save_schema × N 符号字典三方对账，输出 `bridge_reconciled.json`（逐行 + flags）和 `bridge_reconciled.tsv`。
- `bridge_query.py`：`query(ext=…, native=…, lane=…, flag=…, clean=True)` 或 CLI（`--ext/--native/--lane/--flag/--clean/--stats`），给后续 AI/项目直接调用。
