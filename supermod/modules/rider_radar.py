"""Opt-in, read-only rider snapshots in five private env keys.

When ``show`` is enabled, the same five pool slots are also used for labels in
the native message box.  A clean pool slot is normally long enough; if one is
not, that row keeps its numeric value and omits only the label.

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


def load_config(path: Path) -> tuple[int, int, int]:
    def unique_fields(pairs):
        data = dict(pairs)
        if len(data) != len(pairs):
            raise BuildError("Duplicate rider_radar field")
        return data

    try:
        data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_fields)
    except (OSError, ValueError) as exc:
        raise BuildError(f"Invalid rider_radar file {path}: {exc}") from exc
    if not isinstance(data, dict) or data.keys() != {"rider_id", "enabled", "show"}:
        raise BuildError("Expected exactly the rider_radar fields rider_id, enabled and show")
    rider_id, enabled, show = data["rider_id"], data["enabled"], data["show"]
    # Asm.imm masks to 32 bits; never silently query a different rider.
    if type(rider_id) is not int or not 0 < rider_id <= 0xFFFFFFFF:
        raise BuildError("rider_id requires a positive 32-bit integer")
    if type(enabled) is not int or enabled not in (0, 1):
        raise BuildError("enabled requires integer 0 or 1")
    if type(show) is not int or show not in (0, 1):
        raise BuildError("show requires integer 0 or 1")
    return rider_id, enabled, show


class RiderRadarModule(Module):
    id = "rider_radar"
    version = "0.1.0"

    def __init__(self, config: Path | None = None):
        self.rider_id, self.enabled, self.show = load_config(config or DEFAULT_CONFIG)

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
        if self.show:
            labels = ("疲劳", "新鲜度", "士气", "人气", "满意度")
            label_sids = []
            for sid, label in zip(sids, labels, strict=True):
                if len(label.encode("utf-8")) <= len(ctx.info.get_string(sid)):
                    ctx.set_text(sid, label)
                    label_sids.append(sid)
                else:
                    label_sids.append(None)

            def emit_number(x, sid):
                vm.env_get_int(x, sid)
                x.call(vm.EXT_ITOA, 1)

            def emit_text(x):
                parts = []
                for index, (sid, label_sid) in enumerate(zip(sids, label_sids, strict=True)):
                    if index:
                        parts.append(lambda y: y.string(vm.STR_NL))
                    if label_sid is not None:
                        parts.extend((
                            lambda y, label_sid=label_sid: y.string(label_sid),
                            lambda y: y.string(vm.STR_COLON),
                        ))
                    parts.append(lambda y, sid=sid: emit_number(y, sid))
                vm.cat_list(x, parts)

            vm.emit_open_box(a, emit_text, 1)
        site = ctx.hook_site(0x3330F8, "4aaf380000", kind="wrap")
        ctx.handler(site, a)
