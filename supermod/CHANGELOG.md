# supermod 更新日志

## v0.1.0（未发布）

按提交时间从早到晚排列，测试数为各节点记录的通过项数。

- `252c016e` 框架核心：`ChkImage`、`Context`、`assemble` 与 8 项校验；接入 `challenge`，单模块 pak `3b9f186c…`（11 项测试）。
- `b7f16d48` 接入 `nego` v1.4.0：4 个 `replace` 钩子、4 处单字节补丁和 `patch_jump`，双模块 pak `6746cd2e…`（109 项）。
- `b895504b` 新增共享服务层 `services.py`，迁移 `challenge`（115 项）。
- `e3329861` 完成冲突检测与 `easy`、`standard`、`hard` 三档预设验收（121 项）。
- `3a1b2490` 生成 v0.1.0 单一发布包，zip `c1f5f764…`（126 项）。
- `d15685ed` 完成安装器 PowerShell 端到端演练（131 项）。
- `257978b3` 新增 opt-in 模块 `config_tweak`（140 项）。
- `f9ca6585` 新增 opt-in 模块 `skill_assist`（148 项）。
- `5b9e76f9` 补充发布说明与验收矩阵。
- `b0c490d6` 新增 opt-in 模块 `training_assist`，加入 `nego` 与独立构建器的等价对照（157 项）。
- `f0a66e15` 支持 `--module` 按需启用模块，完成五模块同包构建（162 项）。
- `3595ed76` 引入模块注册表（167 项）。
- `b2994b88` 增加共享服务层字节码对照（175 项）。
- `cce75b25` 覆盖五模块全部 31 种非空组合构建（177 项）。
- `rider_radar` opt-in 原型（只读 5 个车手状态 EXT 快照）+ `show` 原生弹窗显示；`rider_edit` opt-in 原型（写 `DYN_cyclist` 属性当前值/上限，`docs/NATIVE_RIDER_EDIT.md` 取证）；`docs/NATIVE_TRAINING_WRITE.md` 训练排程写入取证（EXT 1297–1302、0xDA08 原生索引写；证据不足暂不做写模块）；七模块 127 组合（195 项）。

自 `b7f16d48` 起，默认双模块 pak SHA-256 `6746cd2e…80585d8` 全程未变。
已生成本地发布包，未发布 GitHub Release。
