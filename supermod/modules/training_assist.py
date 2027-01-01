"""Opt-in training slot count, private env only.

直接证据: header = chr(32 + block * 10 + count), slot = chr(48 + value).
未解决: DYN_procyclist.value_bitfield_training (0xDA08) row key and
EXT 1297-1309 argument semantics. No database writes.
"""
from __future__ import annotations

import json
from pathlib import Path

from .. import vm_asm as vm
from ..core import BuildError, Module

DEFAULT_CONFIG = Path(__file__).resolve().parents[1] / "training_assist.json"


def encode_program(blocks) -> str:
    if isinstance(blocks, dict):
        blocks = [blocks] if "block" in blocks else list(blocks.items())
    if not isinstance(blocks, (list, tuple)) or not blocks:
        raise BuildError("Expected a nonempty sequence of training blocks")
    parts = []
    for item in blocks:
        if isinstance(item, dict) and item.keys() == {"block", "slots"}:
            item = item["block"], item["slots"]
        if not isinstance(item, (list, tuple)) or len(item) != 2:
            raise BuildError("Expected a block and its slots")
        block, slots = item
        if type(block) is not int or not 0 <= block <= 4:
            raise BuildError("Training block must be an integer in [0, 4]")
        if not isinstance(slots, (list, tuple)) or len(slots) > 9:
            raise BuildError("Expected at most nine training slots")
        if any(type(s) is not int or not 0 <= s <= 12 for s in slots):
            raise BuildError("Training slots must be integers in [0, 12]")
        parts.append(chr(32 + block * 10 + len(slots)))
        parts.extend(chr(48 + s) for s in slots)
    return "".join(parts)


def decode_program(text: str) -> list[tuple[int, list[int]]]:
    if not isinstance(text, str):
        raise BuildError("program must be a string")
    blocks = []
    pos = 0
    while pos < len(text):
        code = ord(text[pos]) - 32
        block, count = divmod(code, 10)
        pos += 1
        # 头字符 chr(32 + block*10 + count)：block 0..4、count 0..9（直接证据）。
        if code < 0 or not 0 <= block <= 4 or not 0 <= count <= 9:
            raise BuildError(f"Invalid training header at {pos - 1}")
        slots = text[pos:pos + count]
        # 槽字符 chr(48 + slot)：slot 0..12 → '0'..'9'、':'、';'、'<'（直接证据）。
        if len(slots) != count or any(not '0' <= s <= '<' for s in slots):
            raise BuildError(f"Invalid or incomplete training slots at {pos}")
        blocks.append((block, [ord(s) - 48 for s in slots]))
        pos += count
    return blocks


def load_config(path: Path) -> str:
    def unique_fields(pairs):
        data = dict(pairs)
        if len(data) != len(pairs):
            raise BuildError("Duplicate training_assist field")
        return data

    try:
        data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_fields)
    except (OSError, ValueError) as exc:
        raise BuildError(f"Invalid training_assist file {path}: {exc}") from exc
    if not isinstance(data, dict) or data.keys() != {"program"}:
        raise BuildError("Expected only the training_assist field program")
    decode_program(data["program"])
    return data["program"]


class TrainingAssistModule(Module):
    id = "training_assist"
    version = "0.1.0"

    def __init__(self, config: Path | None = None):
        self.program = load_config(config or DEFAULT_CONFIG)

    def build(self, ctx):
        total_slots = sum(len(slots) for _, slots in decode_program(self.program))
        if not total_slots:
            return
        sid, = ctx.alloc_pool(1)
        a = ctx.block("on_dashboard")
        vm.env_set_int(a, sid, lambda x: x.imm(total_slots))
        site = ctx.hook_site(0x3330F8, "4aaf380000", kind="wrap")
        ctx.handler(site, a)
