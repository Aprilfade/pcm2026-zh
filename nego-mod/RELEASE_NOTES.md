# PCM26 个人模式「原生解约 + 合同谈判」Mod v1.0.0

> 单独的功能性 Mod（与中文汉化版本号相互独立），全部交互窗口均使用**游戏原生弹窗**，已在本机实机跑通并用 sqlite 导出核对存档落盘。

## 适用版本（装前必看）

- **仅适配 Steam Build `27476508`（游戏版本 `1.12.0.706`）**，Windows x64。
- 与 PCM26 中文汉化补丁（`pakchunk99-PCM2026ZH_P.pak`）、原装 `~mods/PCMAssets_P.pak` **可共存**（已实测同时挂载、换队服与中文显示正常）。
- 安装器会自动校验 Steam BuildID、载荷 pak SHA256 和游戏是否正在运行；BuildID 不匹配会拒绝安装，不会硬装搞坏游戏。
- 与同样覆盖 `PCM.cxe` 的旧测试包（`~mods/PCM26VmPoc_P.pak`）不共存；安装器支持用 `-Force` 备份隔离并在卸载时恢复。
- 非官方 Mod，与 Nacon / Cyanide 无关；仅限个人离线个人模式使用。首次使用建议先在克隆存档上体验。

## 实机截图

| 选车队（兴趣 / 预算） | 角色门槛警告 | 月薪拉锯与情绪 |
|---|---|---|
| ![选车队](https://github.com/Aprilfade/pcm2026-zh/releases/download/nego-v1.0.0/01_select_team.jpg) | ![角色门槛警告](https://github.com/Aprilfade/pcm2026-zh/releases/download/nego-v1.0.0/02_role_warning.jpg) | ![月薪拉锯](https://github.com/Aprilfade/pcm2026-zh/releases/download/nego-v1.0.0/03_salary_haggle.jpg) |

| 签约费谈判 | 成交后换队服 / 新合同 | 谈崩扣兴趣 |
|---|---|---|
| ![签约费谈判](https://github.com/Aprilfade/pcm2026-zh/releases/download/nego-v1.0.0/04_bonus_confirm.jpg) | ![签约后资料页](https://github.com/Aprilfade/pcm2026-zh/releases/download/nego-v1.0.0/05_signed_fiche.jpg) | ![谈崩扣兴趣](https://github.com/Aprilfade/pcm2026-zh/releases/download/nego-v1.0.0/06_collapse_interest.jpg) |

## 功能一览

1. **一键安装 / 卸载开关包 + 状态安全**
   - 解压后双击 `一键安装.bat` / `一键卸载.bat`（也可 `install_nego.ps1 -GamePath ...`），只往 `~mods` 写 `PCM26Nego_P.pak`，不改原版 pak/DLL/语言库。
   - 读档自动重置谈判会话状态（挂钩脚本 `PrepareLoadGame`）；原生模态窗防叠窗，ESC 关窗后重进谈判自动重置恢复；非本 Mod 的窗口回调原样放行。
2. **干净解约**
   - 资料页「概览」合同面板下的黄色「解约」：删除明年预合同行、清 `fkIDcontract`/`fkIDnextcontract`、转自由身 119、同步玩家 `GAM_user` 绑定、发解约邮件；自由身期间「竞技状态 `?`」为原生无积分行兜底显示。
3. **原生多轮智能谈判 + 真实兴趣联动**
   - 点「续约」开启四步谈判（选车队 → 角色定位 → 年限 → 月薪拉锯 → 签约费确认成交），全部原生窗口：
     - **选车队**：最多 16 支，来自当前队 + 游戏原生兴趣报价表（真实 `value_i_interest`）+ 24 支扩充世巡/职业队池。
     - **角色定位**：7 档原生角色（绝对主将、绝对冲刺主将、主将、冲刺手、重要车手、强力副将、副将），写入合同 `iRole` 列；能力不达标车队直接弹窗拒绝。
     - **月薪模型**：`V = 实力分档 + 预算修正 + 年限修正 + 角色修正 + 兴趣修正`，车队还价不超过心理上限 `V`，有情绪（不满/非常不满）和耐心（45–100），漫天要价会把耐心作光。
     - **签约费博弈**：隐藏签约费上限 `B_CAP`（随预算与兴趣变化），抬要价挤压耐心，成交从车队预算真实扣款并落盘记录。
     - **谈崩扣兴趣**：耐心归零破裂并发拒信邮件；该车队在原生报价表里的 `value_i_interest` **扣 40 并持久化到存档**（实测 Lidl-Trek 兴趣 `179 → 139` 落盘）。
4. **实机验证落盘数据（示例）**
   - 测试车手 5159 与 UAE 谈成：月薪 `570,000 €/月`、2 年到 `2030`、`iRole=1`（绝对冲刺主将）、签约费 `90,000 €`；存盘后 sqlite 核对新合同行、车手 `fkIDteam=16`、`GAM_user` 绑定 `16`、UAE 预算 `16,285,000 → 16,195,000`、`GAM_procyclist_data` 签约费记录全部落盘；消息中心同时有解约、签约、拒信邮件。

## 安装 / 卸载方法

1. 完全退出游戏（Steam 可保持开启），下载并**完整解压** `PCM26-Nego-Native-v1.0.0.zip`。
2. 双击 `一键安装.bat`。脚本会自动探测 Steam 游戏目录；若手动指定：
   `powershell -NoProfile -ExecutionPolicy Bypass -File .\install_nego.ps1 -GamePath "D:\Steam\steamapps\common\Pro Cycling Manager 2026"`
3. 从 Steam 启动游戏进入个人模式 → **车手资料（概览）** → 点合同面板下方黄色 **「解约」** 或 **「续约」**。
   原生四按钮从左到右为 **「取消 / 否 / 是 / 确定」**，每窗底部有按钮图例。
4. 卸载：退出游戏后双击 `一键卸载.bat`（只删除本 Mod 哈希匹配的 pak 并恢复备份，不碰原版文件和存档）。

## 校验与许可

- 请核对 `PCM26-Nego-Native-v1.0.0.zip.sha256`。
- 压缩包内 `src/` 收录原创 Python 构建脚本（MIT），安装包附 MIT 文本；游戏脚本派生内容与名称归原厂商所有，不授予 MIT。
- 权利与下架风险提示参考主仓库 `docs/RIGHTS_REVIEW.md`；作者不对因修改游戏导致的任何后果承担责任。
