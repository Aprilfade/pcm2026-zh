"""只读 VM 字节码反汇编器（基于 supermod/vm_asm.py 的指令长度表与 ChkInfo）。

用法: py -3.12 mod-dev/analysis/vm_disasm.py <start_vm_hex> <end_vm_hex> [--out file]
所有偏移均为 VM 代码数组相对偏移；文件位置 = 0xF1380 + VM。
"""
from __future__ import annotations
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'supermod'))
from vm_asm import ChkInfo, VM_LEN, CODE_BASE  # noqa: E402

EXT = [json.loads(l)[1] for l in (ROOT / '.agents/skills/pcm26-evidence-manager/references/external.jsonl').read_text('utf8').splitlines() if l.strip()]


def u32(b, o):
    return struct.unpack_from('<I', b, o)[0]


def u16(b, o):
    return struct.unpack_from('<H', b, o)[0]


class Dis:
    def __init__(self, info: ChkInfo):
        self.info = info
        self.code = info.code

    def ext_name(self, i):
        return EXT[i] if 0 <= i < len(EXT) else f'?EXT_{i}'

    def func_name(self, vm_off: int):
        if 0 <= vm_off < len(self.code) - 5 and self.code[vm_off] == 0x4A:
            return self.info.get_string(u32(self.code, vm_off + 1))
        return ''

    def operand(self, op, b):
        """Best-effort symbolic annotation; no guess presented as proven semantics."""
        v = u32(b, 1) if len(b) >= 5 else 0
        tail = b[5:].hex() if len(b) > 5 else ''
        if op == 0x05:
            return f'STR[{v}]={self.info.get_string(v)!r}'
        if op == 0x02:
            if tail == '04010000':
                return f'LOCAL[{v}] (tail {tail})'
            if tail == '04000000':
                slot = self.info.global_slot(v)
                kind = f'const={slot[1]}' if slot and slot[0] == 2 else f'var={slot}'
                return f'GLOBAL[{v}] ({kind})'
            return f'arg={v} tail={tail}'
        if op in (0x03, 0x0B, 0x17):
            return f'slot[{v}] tail={tail}'
        if op == 0x04:
            return f'IMM {v}'
        if op == 0x0D:
            name = self.func_name(v)
            return f'ICALL 0x{v:X} argc={u16(b, 5)}' + (f' [{name}]' if name else '')
        if op == 0x0F:
            return f'EXT[{v}]={self.ext_name(v)} argc={u16(b, 5)}'
        if op in (0x14, 0x15):
            name = self.func_name(v)
            return f'JMP->0x{v:X}' + (f' [{name}]' if name else '')
        if op == 0x4A:
            return f'FUNC {self.info.get_string(v)!r}'
        if op == 0x49:
            return f'line={v} file={self.info.get_string(u16(b, 5))!r}'
        if op == 0x48:
            return f'line={v}'
        if op in (0x11, 0x12):
            return f'epilogue_arg={v}'
        if op == 0x0E:
            return f'header_arg={v}'
        return f'arg={v}' if len(b) >= 5 else ''

    def lines(self, start: int, end: int) -> list[str]:
        out = []
        p = start
        while p < end:
            op = self.code[p]
            ln = VM_LEN.get(op, 0)
            if not ln or p + ln > len(self.code):
                out.append(f'{p:06X} | {CODE_BASE+p:06X} | !! unknown op {op:02X}')
                p += 1
                continue
            b = self.code[p:p + ln]
            out.append(f'{p:06X} | {CODE_BASE+p:06X} | {b.hex():<20} | {op:02X} {self.operand(op, b)}')
            p += ln
        return out


def main():
    start = int(sys.argv[1], 16)
    end = int(sys.argv[2], 16)
    data = (ROOT / 'build/pcm_cxe_chk.bin').read_bytes()
    dis = Dis(ChkInfo(data))
    lines = dis.lines(start, end)
    text = '\n'.join(lines)
    if '--out' in sys.argv:
        path = Path(sys.argv[sys.argv.index('--out') + 1])
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text + '\n', 'utf8')
        print(f'wrote {len(lines)} lines -> {path}')
    else:
        print(text)


if __name__ == '__main__':
    main()
