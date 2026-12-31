# PCM26-Challenge-Native v2.0.0 发布说明

经理模式原生赛季挑战 Mod（覆盖 PCM.cxe，与 nego-mod 互斥）
适配 Steam Build 27476508（1.12.0.706）

## 功能
- 9 类挑战 × 铜/银/金三档累计奖励：预算/世界排名积分/世界排名/车队赛段胜/总成绩领骑/赛段前三/车手赛段胜/车手登台/总成绩黄衫
- 结算月自动结算写预算，进度月发进度通知；年度哨兵防重发
- 预设 easy/standard/hard + 主题变体（presets/）
- 收件箱中文通知，逐条明细换行排版
- 离线模拟器 simulate.py（真存档预演结算）

## 质量
- 76 项离线测试（含 VM 字节码语义解释器 + 真实存档真值对账）
- minor 版本逐个实机 E2E（1.0.1 / 2.0.0 见 build/verify_runtime/challenge/ 截图）
- 发布包 PCM26Challenge_P.pak pak_sha256=c8a59bb427ea97ff…

## 安装
将 pak 复制到 `PCM/Content/Paks/~mods/`。卸载删除该文件即可。
GitHub Release 命令：
```
gh release create challenge-v2.0.0 build/releases/PCM26-Challenge-Native-2.0.0.zip build/releases/PCM26-Challenge-Native-2.0.0.zip.sha256 --title "PCM26-Challenge-Native v2.0.0" --notes-file RELEASE_NOTES.md
```
