# mod-dev — PCM26 mod 开发工作区

给自动化开发/测试用的**隔离工作目录**，与项目根目录其它部分完全分开：在这里改代码、跑测试、出包，验收过再人工挑 diff 合回主仓。

## 目录

| 路径 | 说明 |
|---|---|
| `base/` | 干净母版：从项目根拷来的 `nego-mod/`、`challenge-mod/`、`supermod/`、`tests/`、`tools/`、`translations/`、`LICENSE`、`AGENTS.md`、`build/pcm_cxe_chk.bin`。**只读参照，不在里面直接改。** |
| `lanes/<L>/` | 每条开发 lane 一份从 `base/` 复制的工作副本，改这里 |
| `new_lane.py` | 复制新副本：`py -3.12 mod-dev/new_lane.py W01` |

`lanes/` 和 `base/` 不进 git（已加 `.gitignore`）。

## 冒烟验证（在 lane 目录里跑，约 80 秒）

```powershell
cd mod-dev\lanes\<L>
py -3.12 -m unittest tests.test_nego_mod tests.test_challenge_mod tests.test_supermod
```

当前基线：**45 项全过**（`base/` 副本已验证自洽）。也可单跑 `tests.test_challenge_vm`、`tests.test_supermod` 等。

## 规则（写进 lane 任务卡时照抄）

1. 只改当前 lane 目录内的文件；**禁止**碰项目根目录本体（`D:\Desktop\work\pcm2026-汉化` 下的 `mod-dev/` 之外）、`build/`、`dist/`、`packs/`、存档目录。
2. 不运行游戏、不调游戏进程、不读写游戏内存/存档；验证只跑离线测试与构建脚本。
3. 不联网、不装包；用系统里现成的 `py -3.12`。
4. mod 目标版本固定：Steam Build `27476508`（1.12.0.706）；`vm_asm.py` 的字节码偏移硬编码，改动必须先过 `EXPECTED_CHK_SHA256` 与现有单测。
5. `nego-mod`、`challenge-mod`、`supermod` 都覆盖 `PCM.cxe`，彼此互斥；别改出同时装两个的包。
6. 交付：改动文件清单 + 改了什么 + 测试输出（`Ran N tests ... OK`）+ 是否还能构建出 pak。
7. 合回主仓由人工做：先看 lane 的 diff，再拷回主仓对应文件并重跑项目根 `tests/`。

## 人工确认（自动化终止线）

能自动完成到：改代码 → 单测过 → `build_*.py` 出包。
**进游戏确认**（按钮在、不崩、数值对）必须人工做，不要写入任务卡，也不要让模型声称已测过。
