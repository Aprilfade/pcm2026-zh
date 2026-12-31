# PCM26 经理模式原生赛季挑战 Mod

挂钩经理模式仪表盘 `New_Main_Page_Dashboard`，结算月首次进入时按原生数据自动结算赛季挑战并发奖金；进度月发一次进度通知。全部走原生 DB（DYN_team/DYN_ranking/DYN_result_season(_team)/GAM_procyclist_data/DYN_news），不碰存档文件。

## 特性
- 挑战池配置化（`challenges.json`），铜/银/金三档累计奖励
- 挑战类型：预算/世界排名积分/世界排名/车队赛段胜/车队总成绩领骑天数/车队赛段前三/车手赛段胜/车手登台/总成绩黄衫天数
- 难度预设 `--preset easy|standard|hard`（`presets/`）
- 收件箱中文通知（逐条明细，换行排版）
- 年度哨兵防重发、预算地板 0、排名缺失优雅降级

## 构建/安装
```powershell
python challenge-mod/build_challenge_mod.py            # 12月正式包 -> build/challenge-dist
python challenge-mod/build_challenge_mod.py --preset hard
python challenge-mod/build_release.py                  # 发布 zip
```
把 `build/challenge-dist/PCM26Challenge_P.pak` 放入 `PCM/Content/Paks/~mods/`。与 nego-mod 互斥（同覆盖 PCM.cxe）。

## 适配
Steam Build 27476508（1.12.0.706）。详见 CHANGELOG.md。
