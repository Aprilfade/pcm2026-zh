# supermod 新模块作者指南

所有新 Mod 都写成 `supermod` 的 `Module` 子类。各模块共用一个 `PCM.cxe` 载体，
由框架装配为单一 `PCM26Super_P.pak`。不要直接改 Chk 字节，也不要另产互斥 pak。

## 最小骨架

在 `supermod/modules/<id>.py` 定义模块，配置放在 `supermod/<id>.json`。
下面的 `demo` 只在仪表盘写一个私有环境键，配置示例为 `{"enabled": 1}`。

```python
import json
from pathlib import Path

from .. import vm_asm as vm
from ..core import Module, BuildError

DEFAULT_CONFIG = Path(__file__).resolve().parents[1] / "demo.json"

def load_config(path):
    def unique_fields(pairs):
        data = dict(pairs)
        if len(data) != len(pairs):
            raise BuildError("demo 字段重复")
        return data

    try:
        data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_fields)
    except (OSError, ValueError) as exc:
        raise BuildError(f"无法读取配置 {path}: {exc}") from exc
    if not isinstance(data, dict) or data.keys() != {"enabled"}:
        raise BuildError("demo 仅允许 enabled 字段且不可缺省")
    value = data["enabled"]
    if type(value) is not int or not 0 <= value <= 1:
        raise BuildError("enabled 必须是整数 0 或 1")
    return value

class DemoModule(Module):
    id = "demo"
    version = "0.1.0"

    def __init__(self, config: Path | None = None):
        self.enabled = load_config(config or DEFAULT_CONFIG)

    def build(self, ctx):
        if not self.enabled:
            return
        sid, = ctx.alloc_pool(1)
        a = ctx.block("on_dashboard")
        vm.env_set_int(a, sid, lambda x: x.imm(1))
        site = ctx.hook_site(0x3330F8, "4aaf380000", kind="wrap")
        ctx.handler(site, a)
```

`id` 必须唯一并匹配 `[a-z][a-z0-9_]*`。配置严格校验唯一字段、类型和范围，非法一律抛 `BuildError`。
参见 `config_tweak.load_config` 和 `skill_assist.load_config`。禁用时应在申请任何资源前返回。

## Context 速查

只在 `build(self, ctx)` 中申请资源。偏移相对 Chk 代码区，`expect_hex` 必须匹配原字节。

| 调用 | 约定 |
| --- | --- |
| `ctx.alloc_pool(n)` | 从全局游标顺序分配 n 个 SID，返回列表；n 为正整数。 |
| `ctx.block(name)` | 创建并登记 `Asm`，清单名为 `<id>/<name>`。 |
| `ctx.adopt(name, asm)` | 登记并返回外部 `Asm`，不改块体。 |
| `ctx.hook_site(offset, expect_hex, kind="wrap")` | 声明或复用指令边界上的位点；也可选 `kind="replace"`。同址须同字节、同类型。 |
| `ctx.handler(site, asm)` | 将已登记的块挂到位点，写完块体后再调用。 |
| `ctx.patch(offset, expect_hex, new_hex)` | 等长替换原字节；补丁之间及补丁与钩子之间不得重叠。 |
| `ctx.patch_jump(offset, length, expect_hex, asm, pad_byte=0x01)` | 在固定窗口写 5 字节跳转到已登记块，余下填充；原字节数须等于 length。 |
| `ctx.set_text(sid, text)` | 只覆写本模块已分配的常量池字符串槽，UTF-8 字节数不得超过原槽容量。 |

环境键不得硬编码、跨模块借用或撞号。全局游标隔离 SID，池不足或越权写槽会构建失败。
自行组合键名时还要检查实际字符串，撞号必须抛 `BuildError` 使构建失败，参见 `nego.py` 的 `casefold()` 检查。

## 钩子与栈

- `wrap` 自动成链。框架在每块末尾补 `jmp 下一环`，链尾蹦床重放原指令再跳回 `offset + len(expect)`。处理器应平衡栈并落到块尾。
- 上例的 `0x3330F8` 仪表盘位点在现有四个处理器均启用时，按模块 id 排序为 `challenge → config_tweak → skill_assist → training_assist`，重放后跳回 `0x3330FD`。
- `replace` 独占，只能挂一个处理器；没有自动跳转或蹦床，所有出口由处理器决定。参见 `supermod/modules/nego.py` 的 `start` 等四个入口。
- `if_lt` / `if_ge` 的实参顺序都是 `(a, emit_lhs, emit_rhs, target_label)`，先左后右。`0x48` 是行号伪指令，无栈效果。
- 双 lambda 拼接栈操作时，每个值回调只压一个值；例如 `si_col` 先压行键再压列值，不要在外层重复压栈。

## 共享服务与证据

优先复用 `supermod/services.py`，由模块提供 SID，不再复制私有实现。

- 收件箱：`news_row` 新建消息，`news_tag` 附加标签。标题和正文传本地化整数 ID。
- 年度哨兵：`sentinel_find` 查行，`sentinel_skip_current` 跳过当年已处理项，成功后 `sentinel_write` 复用或新建行。
- 预算：`budget_set` 写最终金额并同步一次。消息和哨兵不自动同步，成组写完后调用 `db_sync`，避免重复同步。
- 反例：`nego-mod/build_nego_mod.py` 仍私有实现 `emit_news`、签约预算扣款、奖金记录三处，新模块不要照搬。

**硬规则：** 列号、行键、EXT 参数逐项注明来源（构建号、原指令偏移或研究记录）和等级：直接证据 / 强推断 / 假设 / 未解决。
同一构建里也不允许猜行键。未证实的写入一律不实现，并在模块 docstring 标注「未解决」。
例如 `training_assist.py` 已确认排程编码，但 `0xDA08` 行键和 EXT 1297–1309 参数未解决，所以只统计槽数，不写库。

## 注册与离线测试

1. 在 `supermod/modules/__init__.py` 的 `registry()` 内导入模块并添加工厂，如 `"demo": DemoModule`。opt-in 模块不加入默认包，保留 `DEFAULT_MODULES = ("challenge", "nego")`。
2. `python supermod/build_super.py --module <id>` 只加载指定模块；重复 `--module` 组合构建，`--module all` 加载全部。省略参数才用默认包。
3. 新建 `tests/test_<id>.py`，沿用 `tests/test_skill_assist.py` 的 `_build(image, out, *modules)`：按 id 排序，逐个 `ctx.begin`、`module.build`、`ctx.end`，最后 `ctx.assemble` 并读取清单。
4. 构建测试类加 `@unittest.skipUnless(CHK.is_file(), "needs local pcm_cxe_chk.bin")`；配置错误和禁用零分配测试不依赖 Chk。
5. 校验同包只有一个 pak 和一个 `PCM.cxe`、各模块 SID 两两不相交、链顺序和逐跳目标、仪表盘蹦床字节 `4aaf38000014fd303300`。调换传入顺序重建，清单和 pak 字节应完全一致。
6. 同步 `tests/test_module_combos.py` 的 `ALL_IDS` 和链预期，测试会自动枚举全部 `2^N - 1` 种非空组合（5 个模块为 31 种，6 个为 63 种）。
