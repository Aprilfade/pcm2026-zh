# 国家队机制（已确认）

PCM2026 的国家队不是每国一支，而是**开档时生成约 25 支**。

## 1. 建队规则

开档时，`STA_country.gene_i_num_cyclist_WC > 0`（世锦赛公路名额大于 0）的国家
各生成一支国家队。

- 原版基础库：25 个国家有名额。
- `DYN_national_team` 在任何官方数据库里都是 **0 行**，行由游戏在开档时生成；
  往 official.cdb 里插行会被清空重建，插不进去。
- 实测：新开档生成的国家队集合 = WC>0 的国家集合（Career_4 验证，26 支 = 25 + 中国）。

**要让新开档有中国**：给中国的 WC 名额设 >0。见 `tools/patch_china_slots.py`
（当前三个数据包都设成 WC 8 / WC_ITT 2 / EC 0 / EC_ITT 0，与哈萨克斯坦等亚洲国家一致，
不设欧锦赛名额）。

## 2. 邀请规则（关键）

经理模式每年 **1 月 30 日**发一条"新国家队"邀请消息，**邀请你执教的车队里
能力值最高的车手所属国家**的国家队。邀请消息出现时，
`GAM_user.fkIDteam_national_duplicate` 会**立即**写成该国家队，所以在
接受/拒绝之前就已经确定。

判定依据是 `DYN_cyclist.value_f_current_ability`（当前能力，不是潜力）。
与以下因素**无关**：国家世界排名、国家队评估值、车队国籍、经理国籍、
车队里该国籍的人数、随机数。

验证数据（5 个存档 / 赛季）：

| 存档 / 时间 | 队内能力最高车手 | 国籍 | 实际邀请 |
| --- | --- | --- | --- |
| Career_1 2027 | Ashlin Barry 73.8 | 美国 | 美国 |
| Career_1 2030 | Paul Seixas 82.0 | 法国 | 法国 |
| Career_4 2026 | Tadej Pogacar | 斯洛文尼亚 | 斯洛文尼亚 |
| 测试 A：Pogacar 保持斯洛文尼亚，其余 29 人改中国 | Pogacar | 斯洛文尼亚 | 斯洛文尼亚 |
| 测试 B：只把 Pogacar 改中国 | Pogacar | 中国 | 中国 |

## 3. 指定某支国家队

在 **30/01 之前**，把目标国家的国籍给队内能力最高的车手：

```powershell
# 先看会改谁
.\.venv\Scripts\python.exe tools\set_national_invite.py --save <Career_X.cdb> --country China --dry-run

# 执行（自动备份，只写 .cdb）
.\.venv\Scripts\python.exe tools\set_national_invite.py --save <Career_X.cdb> --country China
```

之后推进到 30/01，邀请就是中国。如果换回原名次，下次邀请会按新的队内第一车手国籍走。

如果不想改车手国籍、只想直接执教某国家队，也可以直接写
`GAM_user.fkIDteam_national_duplicate`（.cdb 与 .cdi 都含 GAM_user，两处都要改），
但这样不会收到邀请消息。

## 4. 往存档里追加一支国家队（旧方法，参考）

1. `tools/append_row.py` 在 `DYN_national_team` 末尾追加一行（IDnational_team、
   fkIDcountry、gene_sz_name、gene_sz_abbreviation、prerace_i_team=0xFFFFFFFF、
   fkIDrace、value_f_current_evaluation）。
2. `STA_country.fkIDnational_team` 指向新行。
3. 填 `gene_i_num_cyclist_WC/EC` 名额。
4. 需要执教时把 `GAM_user.fkIDteam_national_duplicate` 指向新行。

注意：必须真正**追加**一行（行数 +1、数组多一项、哨兵保留末尾），复用哨兵行会被
游戏丢弃；游戏重存会重置名额字段，名额要最后补齐。
