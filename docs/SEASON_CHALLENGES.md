# 赛季挑战系统（v1）

给经理模式加一层"赛季目标"玩法：每个赛季随机 3 个挑战（易 / 中 / 难），
完成拿奖金，全部失败扣款。奖金直接写进**车队预算**（游戏里预算页面可见）。

全部基于现有存档框架：读取比赛结果、车队/车手世界排名、车手能力、预算，
结算时只修改 `DYN_team.value_i_budget`，不碰 `.cdi` / `.bkp`。

## 使用流程

> 游戏必须先完全退出；每步都会自动备份 `.cdb`。

```powershell
cd D:\Desktop\work\pcm2026-汉化

# 1) 赛季初（1 月最好；中途开始会按剩余月份缩放目标）
.\.venv\Scripts\python.exe tools\season_challenge.py init --save "<Career_X.cdb>"

# 2) 随时查看进度
.\.venv\Scripts\python.exe tools\season_challenge.py status --save "<Career_X.cdb>"

# 3) 赛季末（12 月、进入下一赛季之前）结算
.\.venv\Scripts\python.exe tools\season_challenge.py settle --save "<Career_X.cdb>"
```

状态保存在 `build/challenges/<存档名>-<赛季>.json`，同一赛季只能结算一次。

## 挑战池

| 难度 | 挑战 | 判定数据 |
| --- | --- | --- |
| 易 | 赛季赢得 3 个赛段 | `DYN_result_season_team.gene_i_rank_stage == 1` |
| 易 | 赛季登上领奖台 10 次 | `rank_stage <= 3` |
| 易 | 车队赛季积分增加 3000 | `DYN_ranking (item_type=3, ranking_type=6)` 积分变化 |
| 易 | 赛季末预算不低于 500 万 | `DYN_team.value_i_budget` |
| 中 | 赛季赢得 8 个赛段 | 同上 |
| 中 | 赢得 1 个总冠军/单日赛冠军 | `rank_race == 1` 且该赛段是赛事最后一站（`STA_race.fkIDlast_stage`） |
| 中 | 队内车手进入世界排名前 50 | `DYN_ranking (1,6)` 名次 |
| 中 | 车队世界排名进入前 10 | `DYN_ranking (3,6)` 名次 |
| 难 | 赛季赢得 15 个赛段 | 同赛段判定 |
| 难 | 队内车手进入世界排名前 10 | 同车手排名 |
| 难 | 车队世界排名保持第 1 | 同车队排名 |
| 难 | 一名 23 岁以下车手能力提升 3 | 基线快照对比 `value_f_current_ability` |

奖金：易 30 万、中 100 万、难 200 万 EUR；三个全部失败扣 50 万。
中途 `init` 时，赛段/领奖台/积分/成长类目标按剩余月份等比缩放（最少 1）。

## 为什么必须在赛季内结算

`DYN_result_season` / `DYN_result_season_team` 只保存**当前赛季**成绩，
跨年后会被清空，所以要在 12 月、进入新赛季前执行 `settle`。
`status` 可以随时跑，不影响存档。

## 已知限制 / 后续

- v1 只在预算上给反馈，不做游戏内新闻推送（后续可复用 `DYN_news` + `DYN_news_tag`
  模板给董事会消息）。
- 挑战池目前 12 个，后续可以加：单日经典赛成绩、青年车手名次、国家锦标赛、
  连胜、零伤病等。
- 结算是"离线"的：需要你在赛季末手动跑一次，不会自动触发。


## 游戏内显示（收件箱通知）

系统会把消息直接写进游戏的**消息（收件箱）**，标题为「通知」，发件人
`board@team.com`，正文是中文的挑战列表 / 进度 / 结算结果。实现方式：

- 主题用 `LOC 16927`（通知）
- 正文用 `LOC 10278 NewsTransferSummary`，它的内容就是 `$CUSTOMNEWS` 占位符，
  把任意文本写进同一条消息的 `CUSTOMNEWS` 标签即可原样显示
- 通过向存档追加 `DYN_news` + `DYN_news_tag` 行实现（`tools/news_inject.py`），
  不修改 pak/DLL，也不触碰 `.cdi` / `.bkp`

`init` 会发"挑战已生成"，`settle` 会发"结算结果"；也可以随时手动发当前进度：

```powershell
.\.venv\Scripts\python.exe tools\season_challenge.py notify --save "<Career_X.cdb>"
```

注意：字体图集只包含译文里出现过的字符，工具会自动去掉不在图集里的字符
（例如 `【】` 不在图集里，`「」：，。（）` 都有）。

