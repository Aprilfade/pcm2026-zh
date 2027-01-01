"""Opt-in, read-only PComp diagnostics (Build 27476508).

直接证据: M27 and the 2026-12-31 quick reference identify EXT 1271
GetProCyclistPcomp(0). In solo Pro Cyclist mode, snapshot_pcomp=1
copies the balance to one private env key. Zero emits no hook or key.
未解决: DYN_procyclist.value_i_pcomp (0xDA01) row key, EXT 1270
argument semantics and skill IDs for 1275/1276. No guessed row lookup,
point adjustment, skill purchase or database sync.
"""
from __future__ import annotations

import json
from pathlib import Path

from .. import vm_asm as vm
from ..core import BuildError, Module

DEFAULT_CONFIG = Path(__file__).resolve().parents[1] / "skill_assist.json"
ICALL_IS_IN_PROCYCLIST_SOLO_MODE = 0x92E5C
EXT_GET_PROCYCLIST_PCOMP = 1271


def load_config(path: Path) -> int:
    def unique_fields(pairs):
        result = {}
        for name, value in pairs:
            if name in result:
                raise BuildError(f"Duplicate skill_assist field: {name}")
            result[name] = value
        return result

    try:
        data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_fields)
    except (OSError, ValueError) as exc:
        raise BuildError(f"Invalid skill_assist file {path}: {exc}") from exc
    if not isinstance(data, dict) or data.keys() != {"snapshot_pcomp"}:
        raise BuildError("Expected only the skill_assist field snapshot_pcomp")
    value = data["snapshot_pcomp"]
    if type(value) is not int or not 0 <= value <= 1:
        raise BuildError("snapshot_pcomp requires an integer in [0, 1]")
    return value


class SkillAssistModule(Module):
    id = "skill_assist"
    version = "0.1.0"

    def __init__(self, config: Path | None = None):
        self.snapshot_pcomp = load_config(config or DEFAULT_CONFIG)

    def build(self, ctx):
        if not self.snapshot_pcomp:
            return
        snapshot, = ctx.alloc_pool(1)
        a = ctx.block("on_dashboard")
        done = a.ulabel("done")
        # Mirror the original solo-mode check at Chk 0x1B275.
        a.icall(ICALL_IS_IN_PROCYCLIST_SOLO_MODE, 0)
        a.glob(0x277)
        a.eq0()
        a.jfalse(done)
        vm.env_set_int(a, snapshot, lambda x: x.call(EXT_GET_PROCYCLIST_PCOMP, 0))
        a.label(done)
        site = ctx.hook_site(0x3330F8, "4aaf380000", kind="wrap")
        ctx.handler(site, a)
