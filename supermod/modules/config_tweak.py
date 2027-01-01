"""Opt-in GAM_config overrides for the dashboard wrap chain (Build 27476508).

The JSON object maps exact column names to integer tiers. Omitted columns
are untouched. This prototype is not part of the default two-module pack.
"""
from __future__ import annotations

import json
from pathlib import Path

from .. import services, vm_asm as vm
from ..core import BuildError, Module

DEFAULT_CONFIG = Path(__file__).resolve().parents[1] / "config_tweak.json"
T_CONFIG = 0x3BFF
EXT_JOIN_GET_NUM_ROWS = 221
GLOB_BY_INDEX = 0x281

# 2026-12-31 research_notes quick reference, section 1; Chk code offsets
# below point to the column loads in Window_GameOptions_SaveOption.
# BuildDifficultyOption (0x24AF66) passes counts 6/4 to NewDropdownOption;
# OnComboBoxReturnID (0x248CE8) stores the zero-based selections unchanged.
# Growth: restrict to tools/pcm2026_procyclist_tuning.py presets, not a
# claim about engine limits. The original fallback at 0x24D4BA is 2.
FIELDS = {
    "gene_i_racePrime": (0x3B24, 0, 5),           # 0x24D966
    "gene_i_sponsorsGoal": (0x3B25, 0, 3),        # 0x24D9B2
    "gene_i_timeTrial": (0x3B26, 0, 3),           # 0x24DA96
    "gene_i_sprints": (0x3B27, 0, 3),             # 0x24DAE2
    "gene_i_transfert": (0x3B28, 0, 3),           # 0x24D9FE
    "gene_i_caracProgressSpeed": (0x3B2E, 2, 5),  # 0x24DEBE
}


def load_config(path: Path) -> tuple[tuple[int, int], ...]:
    def unique_fields(pairs):
        result = {}
        for name, value in pairs:
            if name in result:
                raise BuildError(f"Duplicate GAM_config field: {name}")
            result[name] = value
        return result

    try:
        data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_fields)
    except (OSError, ValueError) as exc:
        raise BuildError(f"Invalid config_tweak file {path}: {exc}") from exc
    if not isinstance(data, dict) or not data:
        raise BuildError("Expected a non-empty GAM_config object")
    for name, value in data.items():
        # 0x3B23 / 0x3B2B use EXT 247 at the original float writes, not
        # EXT 246. Integer bit-pattern compatibility is unresolved.
        if name.startswith("gene_f_"):
            raise BuildError(f"Unsupported float field (integer write unresolved): {name}")
        if name not in FIELDS:
            raise BuildError(f"Unknown GAM_config field: {name}")
        _, low, high = FIELDS[name]
        if type(value) is not int or not low <= value <= high:
            raise BuildError(f"{name} requires an integer in [{low}, {high}]")
    return tuple((col, data[name]) for name, (col, _, _) in FIELDS.items() if name in data)


def _join_first(a, info, col):
    # Match the original index-mode arguments, not ji/si_col's key mode.
    vm.cjoin(a, info, col)
    a.glob(GLOB_BY_INDEX)
    a.imm(0)


class ConfigTweakModule(Module):
    id = "config_tweak"
    version = "0.1.0"

    def __init__(self, config: Path | None = None):
        self.settings = load_config(config or DEFAULT_CONFIG)

    def build(self, ctx):
        if ctx.info.global_slot(GLOB_BY_INDEX) != (2, 0):
            raise BuildError("GAM_config index mode mismatch")
        dirty, = ctx.alloc_pool(1)
        a = ctx.block("on_dashboard")
        done = a.ulabel("done")

        # Table Join + GetNumRows as at 0x217D62. Never create a row or
        # pick one from an ambiguous table.
        vm.cjoin(a, ctx.info, T_CONFIG)
        a.call(EXT_JOIN_GET_NUM_ROWS, 1)
        a.imm(1)
        a.eq0()
        a.jfalse(done)
        vm.env_set_int(a, dirty, lambda x: x.imm(0))
        for col, value in self.settings:
            unchanged = a.ulabel("unchanged")
            _join_first(a, ctx.info, col)
            a.call(vm.EXT_JOIN_I_GET, 3)
            a.imm(value)
            a.eq0()
            a.jtrue(unchanged)
            _join_first(a, ctx.info, col)
            a.imm(value)
            a.call(vm.EXT_JOIN_I_SET, 4)
            a.pop()
            vm.env_set_int(a, dirty, lambda x: x.imm(1))
            a.label(unchanged)
        vm.if_eq(a, lambda x: vm.env_get_int(x, dirty), 0, done)
        services.db_sync(a)  # Original SaveOption sync: 0x24DFA9.
        a.label(done)
        site = ctx.hook_site(0x3330F8, "4aaf380000", kind="wrap")
        ctx.handler(site, a)
