"""Opt-in DYN_cyclist dashboard edits (Build 27476508).

直接证据：DLL 列映射、Chk 同表 key 模式读写及 EXT 246 四参。
强推断：以 IDcyclist 定位属性并在批量写后同步。未解决：资料页即时刷新。
See docs/NATIVE_RIDER_EDIT.md for call sites and limits.
"""
from __future__ import annotations

import json
from pathlib import Path

from .. import services, vm_asm as vm
from ..core import BuildError, Module

DEFAULT_CONFIG = Path(__file__).resolve().parents[1] / "rider_edit.json"

# Emit limits before current values, independent of JSON member order.
FIELDS = {
    "limit_i_plain": 0xB24, "charac_i_plain": 0xB22,
    "limit_i_mountain": 0xB27, "charac_i_mountain": 0xB25,
    "limit_i_timetrial": 0xB30, "charac_i_timetrial": 0xB2E,
    "limit_i_sprint": 0xB36, "charac_i_sprint": 0xB34,
    "limit_i_hill": 0xB45, "charac_i_hill": 0xB43,
}


def load_config(path: Path) -> tuple[tuple[int, tuple[tuple[int, int], ...]], ...]:
    def unique_fields(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise BuildError("Duplicate rider_edit field")
        return result

    try:
        data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_fields)
    except (OSError, ValueError) as exc:
        raise BuildError(f"Invalid rider_edit file {path}: {exc}") from exc

    rows = data if isinstance(data, list) else [data]
    seen = set()
    edits = []
    for row in rows:
        if not isinstance(row, dict):
            raise BuildError("Expected a rider_edit object or list of objects")
        unknown = row.keys() - FIELDS.keys() - {"rider_id", "enabled"}
        if unknown:
            raise BuildError(f"Unknown rider_edit field: {min(unknown)}")
        rider = row.get("rider_id")
        if type(rider) is not int or not 0 < rider <= 0x7FFFFFFF:
            raise BuildError("rider_id requires a positive signed 32-bit integer")
        if rider in seen:
            raise BuildError(f"Duplicate rider_id: {rider}")
        seen.add(rider)
        enabled = row.get("enabled", 1)
        if type(enabled) is not int or enabled not in (0, 1):
            raise BuildError("enabled requires integer 0 or 1")
        fields = []
        for name, col in FIELDS.items():
            if name in row:
                value = row[name]
                if type(value) is not int or not 0 <= value <= 85:
                    raise BuildError(f"{name} requires an integer in [0, 85]")
                fields.append((col, value))
        if enabled:
            if not fields:
                raise BuildError(f"No attributes for rider_id {rider}")
            edits.append((rider, tuple(fields)))
    return tuple(sorted(edits))


class RiderEditModule(Module):
    id = "rider_edit"
    version = "0.1.0"

    def __init__(self, config: Path | None = None):
        self.edits = load_config(config or DEFAULT_CONFIG)

    def build(self, ctx):
        if not self.edits:
            return
        if ctx.info.global_slot(vm.GLOB_ONE) != (2, 1):
            raise BuildError("DYN_cyclist key mode mismatch")
        dirty, = ctx.alloc_pool(1)
        a = ctx.block("on_dashboard")
        done = a.ulabel("done")
        vm.env_set_int(a, dirty, lambda x: x.imm(0))
        for rider, fields in self.edits:
            def key(x, rider=rider):
                x.imm(rider)

            for col, value in fields:
                unchanged = a.ulabel("unchanged")
                vm.if_eq(a, lambda x: vm.ji(x, ctx.info, col, key), value, unchanged)
                vm.si_col(a, ctx.info, col, key, lambda x: x.imm(value))
                vm.env_set_int(a, dirty, lambda x: x.imm(1))
                a.label(unchanged)
        vm.if_eq(a, lambda x: vm.env_get_int(x, dirty), 0, done)
        services.db_sync(a)
        a.label(done)
        site = ctx.hook_site(0x3330F8, "4aaf380000", kind="wrap")
        ctx.handler(site, a)
