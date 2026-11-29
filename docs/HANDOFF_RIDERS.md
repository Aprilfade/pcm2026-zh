# 自己动手：把 30 名"刘"姓中国车手加进游戏

## 文件

- `riders-30.csv`：30 名车手的完整数值（可导入 Excel 或编辑器）
- 数值规则：
  - 29 人姓 `Liu`，名见 CSV，属性随机 80–85，综合能力 80–85，潜力 87–92
  - 最后一行 `LKY Kai`：14 项属性全部 **85**，综合能力 **85**，潜力 92
  - 生日统一 `20130101`（2031 赛季 = 18 岁）
  - 地区必须是中国（`fkIDregion = 2501`）

## 用 LachisEditor 的做法

1. **完全关闭 PCM2026**（游戏运行时退出会用它内存里的数据覆盖存档，改动会丢）
2. 打开 LachisEditor，载入要改的数据（生涯存档 `Career_2.cdb` 或基础库 `OfficialRelease.cdb`）
3. 打开 `DYN_cyclist` 表
4. 两种做法任选：
   - **改现有车手**（推荐，保证显示）：筛 `fkIDregion = 2501`，挑 30 个，把上表的值填进去
   - **加新行**：需要同时满足 fkIDteam / 合同等关联，否则游戏加载时会跳过、不显示
5. 关键字段对应：
   | 界面 | 字段 |
   |---|---|
   | 姓 / 名 | `gene_sz_lastname` / `gene_sz_firstname` |
   | 显示名 | `gene_sz_firstlastname` |
   | 生日 | `gene_i_birthdate`（20130101） |
   | 国籍地区 | `fkIDregion` = 2501 |
   | 14 项属性 | `charac_i_*`（plain/mountain/medium_mountain/downhilling/cobble/timetrial/prologue/sprint/acceleration/endurance/resistance/recuperation/hill/baroudeur） |
   | 属性上限 | `limit_i_*` = 85 |
   | 综合能力 | `value_f_current_ability` = 85.0（浮点） |
   | 潜力 | `value_f_potentiel` = 92.0（浮点） |
6. 保存 → 导出/打包成 CDB → 放回对应位置

## 之前尝试为什么没显示

1. **插入新车手**：存档里确实写进去了（10757 → 10787 行），但游戏加载时会关联体能/赛季状态等辅助表，缺这些行的车手被跳过，界面上看不到。
2. **改写已有车手**：字段确实改了（年龄、属性、名字都验证过），但如果游戏当时没完全退出，或者载入的是旧存档，就会看到旧数据。

结论：**改现有车手 + 改之前确认游戏进程已退出**是最稳的。

## 存档现状（需要先清理的话）

`Career_2.cdb` 里还留着两个东西：
- 之前插入的 30 名"隐形"车手（id 18881–18910，游戏不显示）
- 后来被改写的 30 名现役中国车手（名字/属性/年龄已改）

如果想从干净状态开始，用备份回滚：

```powershell
$cloud = "C:\Users\ice\AppData\Roaming\Pro Cycling Manager 2026\Cloud\76561198399095160"
Copy-Item "$cloud\Career_2.cdb.bak-before-riders" "$cloud\Career_2.cdb" -Force
```

（`bak-before-riders` 是第一次插车手之前的状态，国家队的中国改动都在）
