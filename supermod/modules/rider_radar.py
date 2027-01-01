"""Opt-in, read-only rider snapshots in five private env keys.

直接证据: docs/NATIVE_RESEARCH_DIGEST.md §3.2 (lines 119, 122) lists
the five read-only EXT IDs below, each with argc=1.
假设: 每个参数都是车手 ID，未实机验证，进游戏前需确认。
未解决: 856 属于经营/财政类 (M12/M45)，可能不接受车手 ID；
1034 的本地化结果是否适合按整数读取也需确认。
"""
from __future__ import annotations

import json
from pathlib import Path

from .. import vm_asm as vm
from ..core import BuildError, Module

DEFAULT_CONFIG = Path(__file__).resolve().parents[1] / "rider_radar.json"
RADAR_EXTS = (
    1145,  # GetCyclistFatigue
    1147,  # GetCyclistFreshness
    1287,  # Moral_iGetCyclistMoral
    1034,  # GetPopularityLocalized
    856,   # GetSatisfaction
)


def load_config(path: Path) -> tuple[int, int]:
    def unique_fields(pairs):
        data = dict(pairs)
        if len(data) != len(pairs):
            raise BuildError("Duplicate rider_radar field")
        return data

    try:
        data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_fields)
    except (OSError, ValueError) as exc:
        raise BuildError(f"Invalid rider_radar file {path}: {exc}") from exc
    if not isinstance(data, dict) or data.keys() != {"rider_id", "enabled"}:
        raise BuildError("Expected exactly the rider_radar fields rider_id and enabled")
    rider_id, enabled = data["rider_id"], data["enabled"]
    # Asm.imm masks to 32 bits; never silently query a different rider.
    if type(rider_id) is not int or not 0 < rider_id <= 0xFFFFFFFF:
        raise BuildError("rider_id requires a positive 32-bit integer")
    if type(enabled) is not int or enabled not in (0, 1):
        raise BuildError("enabled requires integer 0 or 1")
    return rider_id, enabled


class RiderRadarModule(Module):
    id = "rider_radar"
    version = "0.1.0"

    def __init__(self, config: Path | None = None):
        self.rider_id, self.enabled = load_config(config or DEFAULT_CONFIG)

    def build(self, ctx):
        if not self.enabled:
            return
        sids = ctx.alloc_pool(len(RADAR_EXTS))
        a = ctx.block("on_dashboard")
        for sid, ext in zip(sids, RADAR_EXTS, strict=True):
            def emit_value(x, ext=ext):
                x.imm(self.rider_id)
                x.call(ext, 1)

            vm.env_set_int(a, sid, emit_value)
        site = ctx.hook_site(0x3330F8, "4aaf380000", kind="wrap")
        ctx.handler(site, a)
