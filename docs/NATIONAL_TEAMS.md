# 国家队机制与"加入中国"

PCM2026 的国家队不是每国一支，而是**开档时生成约 25 支**，之后
GameProcess_NationalTeamsRaces::PreInit 调用 InitTableNationalTeam
建表；赛季更替（YearTurn）只重置选拔状态，不重建列表。

## 数据位置

| 表 | 作用 |
|---|---|
| STA_country.fkIDnational_team | 国家 → 国家队实体 |
| STA_country.gene_i_num_cyclist_WC / _WC_ITT | 世锦赛公路/计时赛名额 |
| STA_country.gene_i_num_cyclist_EC / _EC_ITT | 欧锦赛公路/计时赛名额 |
| DYN_national_team | 国家队实体（ID、国别、名称、缩写、评估） |
| DYN_ranking（kIDitem_type=4，kIDranking_type=5） | 国家世界排名，决定哪些国家会建队 |
| GAM_user.fkIDteam_national_duplicate | 经理当前执教的国家队 |

实测：邀请池按国家世界排名取前 ~25 名；中国排名第 19 左右但历史上
名额字段为 0，且 DYN_national_team 里没有中国的行，所以永远不会收到邀请。
只改名额字段不会建队；只改经理指针而不存在对应行会**卡死加载**。

## 往存档里加一支国家队（已实测可行）

1. 用 	ools/append_row.py 在 DYN_national_team 末尾追加一行：
   IDnational_team、kIDcountry、gene_sz_name、gene_sz_abbreviation、
   prerace_i_team=0xFFFFFFFF、kIDrace、alue_f_current_evaluation。
2. 把 STA_country.fkIDnational_team 指向新行。
3. 填 gene_i_num_cyclist_WC/EC 名额。
4. 把 GAM_user.fkIDteam_national_duplicate 指向新行（教练本人国家队）。

注意：游戏重存时会**重置名额字段**，所以名额要在最后一步补齐；而
"复用哨兵行"的做法会被游戏丢弃，必须真正追加一行（行数 +1、数组
多一项、哨兵保留在末尾）。追加后每次保存都能存活。

## 新开档

开档时列表会重建，存档里追加的行会被清掉。要让新档自带中国，需要让
中国在基础库里的国家排名进入前 25（DYN_ranking 国家积分）——目前
基础库里中国只有 2 名车手，还没有可靠数据改动方案。
