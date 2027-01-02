"""nego 模块：把 nego-mod v1.4.0 接入超级 Mod 框架。

该适配器负责资源平移、可选谈薪参考文案、块登记和原始代码装配。
具体 VM 代码仍由 ``nego-mod/build_nego_mod.py`` 生成。
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

from ..core import BuildError, Module

ROOT = Path(__file__).resolve().parents[2]
_BUILDER = None


def _load_builder():
    global _BUILDER
    if _BUILDER is not None:
        return _BUILDER
    path = ROOT / "nego-mod" / "build_nego_mod.py"
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location("pcm_nego_builder", path)
    if spec is None or spec.loader is None:
        raise BuildError(f"无法加载 nego 构建器: {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    _BUILDER = mod
    return mod


class NegoModule(Module):
    id = "nego"
    version = "1.4.0"

    def __init__(self, *, salary_reference: bool = False):
        self.salary_reference = salary_reference
        self.m = _load_builder()
        if self.m.VERSION != self.version:
            raise BuildError(f"nego 构建器版本不符: {self.m.VERSION}")

    def build(self, ctx):
        m = self.m

        # This is the exact index layout used by nego-mod.make_context().
        # The allocated slice is the only change: every pool[i] is shifted by
        # the supermod cursor, so challenge and nego cannot reuse a key.
        pool = ctx.alloc_pool(80)
        base_names = [
            "K_STEP", "K_RIDER", "K_CAND", "K_NCAND", "K_TEAM", "K_INT", "K_BUDG",
            "K_ROLE", "K_YEARS", "K_POW", "K_VAL", "K_PASK", "K_TOFF", "K_PAT",
            "K_MOOD", "K_BON", "K_BASK", "K_BCAP", "K_SAL", "K_TOUCHMS", "K_LASTACT",
            "K_LASTACTMS", "K_LOOPK", "K_TMP", "K_CURT", "K_TMP2", "K_CKEY",
            "K_DIFF", "K_REJT", "K_REJD", "K_CDAY",
        ]
        keys = {name: pool[i] for i, name in enumerate(base_names)}
        off0 = len(base_names)
        for i in range(m.MAX_CANDS):
            keys[f"K_TID{i}"] = pool[off0 + i]
            keys[f"K_TIN{i}"] = pool[off0 + m.MAX_CANDS + i]
        bonus_const_sid = pool[70]
        keys["K_WDEM"] = pool[63]
        keys["K_PCAP"] = pool[64]
        keys["K_OFF"] = pool[65]
        keys["K_ROWS"] = pool[66]
        space_sid = next(i for i in range(ctx.info.str_count)
                         if ctx.info.get_string(i) == " ")
        slots = [*keys.values(), space_sid, bonus_const_sid]
        if len({ctx.info.get_string(s).casefold() for s in slots}) != len(slots):
            raise BuildError("Negotiation environment keys and string literals must be distinct")

        labels = None
        if self.salary_reference:
            # Reserved, unused literals between K_ROWS (66) and BONUS (70).
            labels = (pool[67], pool[68], pool[69])
            if set(labels).intersection(slots):
                raise BuildError("谈薪参考文案与已有槽位冲突")
            ctx.set_text(labels[0], "原生薪资诉求（推断为月薪量级，非签约底价）")
            ctx.set_text(labels[1], "车队年预算（非剩余工资额度）")
            ctx.set_text(labels[2], "谈判估价用预算")

        nego_ctx = m.Ctx(ctx.info, keys, space_sid, bonus_const_sid, reference_labels=labels)
        blocks = m.build_full_blocks(nego_ctx)
        for name in ("start", "layoff", "on_load", "dial", "combo"):
            if name not in blocks:
                raise BuildError(f"nego 构建器缺少代码块: {name}")
            ctx.adopt(name, blocks[name])

        # All four nego entry points are complete replacement handlers. Their
        # blocks already decide their own continuation, so Context must not add
        # a chain tail or trampoline.
        for off, expect, name in (
            (0x427CA4, "4899010000", "start"),
            (0x427E24, "48b3010000", "dial"),
            (0x4278FE, "486b010000", "combo"),
            (0x1F9699, "481b000000", "on_load"),
        ):
            site = ctx.hook_site(off, expect, kind="replace")
            ctx.handler(site, blocks[name])

        # Preserve the exact original byte as the expectation for every patch.
        # These addresses are byte patches inside the original instruction
        # stream, so they intentionally do not require an instruction boundary.
        for off, new_hex in (
            (0x425D28, "3e"),
            (0x426975, "3e"),
            (0x4277B3, "3e"),
            (0x4279C2, "0f"),
        ):
            expect = ctx.image.code[off:off + 1].hex()
            ctx.patch(off, expect, new_hex)

        layoff_start = 0x4279D2
        layoff_length = 0x427A32 - layoff_start
        layoff_expect = ctx.image.code[layoff_start:layoff_start + layoff_length].hex()
        ctx.patch_jump(layoff_start, layoff_length, layoff_expect, blocks["layoff"], pad_byte=0x01)

