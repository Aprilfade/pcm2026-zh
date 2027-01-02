"""Self-contained VM bytecode assembler, Chk helpers and uncompressed v8 pak writer.

All offsets used here are relative to the VM code array (CODE_BASE = 0xF1380 in the
uncompressed Chk blob). No dependency on gitignored build/ scripts.
"""
from __future__ import annotations

import hashlib
import io
import struct
from pathlib import Path

CODE_BASE = 0xF1380
CODE_LEN = 0x47EA6D
CHK_FILE_LEN_FIELD = 0x4
CODE_PTR_FIELD = 0xF1364
CODE_LEN_FIELD = 0xF137C
CODE_PTR_BASE_ORIG = 0x47EA98

STR_BLOB = 0x191A8

# VM instruction lengths (opcode byte + operand bytes)
_RAW_LEN = {
    0: 0, 1: 0, 2: 8, 3: 8, 4: 8, 5: 4, 6: 4, 7: 4, 8: 0, 9: 8, 10: 8, 11: 8,
    12: 0, 13: 6, 14: 4, 15: 6, 16: 8, 17: 4, 18: 4, 19: 6, 20: 4, 21: 4,
    22: 4, 23: 8, 24: 8,
}
for _i in range(0x19, 0x47):
    _RAW_LEN[_i] = 0
_RAW_LEN.update({0x47: 6, 0x48: 4, 0x49: 6, 0x4A: 4})
VM_LEN = {op: _RAW_LEN.get(op, 0) + 1 for op in range(0x58)}

# External function indices
EXT_LOG = 0
EXT_ITOA = 50
EXT_ATOI = 52
EXT_DB_ADD_ROW = 205
EXT_DB_DELETE_ROW = 209
EXT_DB_DELETE_NOW = 210
EXT_DB_IS_KEY = 212
EXT_DB_NUM_ROWS = 214
EXT_JOIN = 218
EXT_JOIN_GET_ROW = 233
EXT_JOIN_I_FIND = 235
EXT_JOIN_SZ_FIND = 236
EXT_JOIN_I_GET = 239
EXT_JOIN_SZ_GET = 241
EXT_JOIN_I_SET = 246
EXT_JOIN_SZ_SET = 248
EXT_DB_SYNC = 177
EXT_SET_ENV = 519
EXT_GET_ENV = 520
EXT_LOCALIZE = 526
EXT_GUI_POST = 490
EXT_GET_THIS = 482
EXT_DATE_YMD_CURRENT_DATE = 1234
EXT_DATE_YMD_CURRENT_YEAR = 1235
EXT_TIME_GET_MS = 697

# Global slots (verified)
GLOB_DB = 0x2ADE
GLOB_ONE = 0x282
GLOB_ZERO = 0x278

# Internal function addresses
ICALL_GET_CURRENT_DIALBOX = 0x43C189
ICALL_ROLE_NAME = 0x3A6CF4

# String IDs
STR_DISPLAY_DIALBOX = 0x2127
STR_MESSAGE_BOX_PARAM = 0x2128
STR_COMBO_RETURN = 0x15F3
STR_SET_RIDER_ID = 0xA4B
STR_NL = 0xDD9
STR_COLON = 0xBFA
STR_COMMA = 0x233
STR_PLUS = 0x9BC
STR_MINUS = 0x82C
STR_DEBUG_PREFIX = 0x838  # short string used in breadcrumbs, not needed for UI

# Role value 0..6 -> native idloc (verified via runtime icall(0x3A6CF4) on Build 27476508)
# 0 绝对主将, 1 绝对冲刺主将, 2 主将, 3 冲刺手, 4 重要车手, 5 强力副将, 6 副将
ROLE_IDLOCS = [521, 16796, 1304, 2910, 16797, 525, 1305]
ROLE_MIN_POWER = [435, 420, 405, 380, 340, 0, 0]
ROLE_POWER_LABELS = [435, 420, 405, 380, 340, 0, 0]


def _instruction_offsets(code: bytes):
    p = 0
    while p < len(code):
        op = code[p]
        size = VM_LEN.get(op)
        if size is None:
            raise ValueError(f"invalid opcode {op:#x} at {p:#x}")
        if p + size > len(code):
            raise ValueError(f"truncated instruction at {p:#x}: opcode {op:#x} needs {size} bytes")
        yield p
        p += size


def decode_linear(code: bytes):
    return [(p, code[p:p + VM_LEN[code[p]]]) for p in _instruction_offsets(code)]


def validate_code(code: bytes) -> set[int]:
    """Check absolute code offsets only on a complete image, never on a fragment."""
    starts = set(_instruction_offsets(code))
    for off in starts:
        if code[off] in (0x14, 0x15, 0x16, 0x0D):
            target = struct.unpack_from("<I", code, off + 1)[0]
            if target not in starts:
                raise ValueError(f"invalid jump/call at {off:#x} to {target:#x}")
    return starts


def check_hook(code: bytes, starts: set[int], off: int, expected: bytes):
    """Only replace a complete five-byte instruction in the original code."""
    if off not in starts or VM_LEN[code[off]] != 5:
        raise ValueError(f"hook at {off:#x} is not a five-byte instruction")
    if code[off:off + 5] != expected:
        raise ValueError(f"unexpected hook bytes at {off:#x}")


class ChkInfo:
    """Reads constant metadata (strings, globals, code) from the original Chk."""

    def __init__(self, data: bytes):
        self.data = data
        if len(data) < CODE_BASE:
            raise ValueError("truncated CHK header")
        code_len = struct.unpack_from("<I", data, CODE_LEN_FIELD)[0]
        if code_len > len(data) - CODE_BASE:
            raise ValueError(f"CHK code length {code_len} exceeds available bytes")
        self.code = data[CODE_BASE:CODE_BASE + code_len]
        self.global_count = struct.unpack_from("<I", data, 0x34)[0]
        self._str_blob_len = struct.unpack_from("<I", data, STR_BLOB - 4)[0]
        mark = data.find(b"\xdd" * 4, STR_BLOB + self._str_blob_len - 16,
                         STR_BLOB + self._str_blob_len + 64)
        assert mark > 0
        self.str_count = struct.unpack_from("<I", data, mark + 4)[0]
        self._str_offs = mark + 8
        self._colg_cache: dict[int, int | None] = {}

    def get_string(self, i: int) -> str:
        if not 0 <= i < self.str_count:
            return ""
        off = struct.unpack_from("<I", self.data, self._str_offs + i * 4)[0]
        start = STR_BLOB + off
        return self.data[start:self.data.find(b"\0", start)].decode("utf-8", "replace")

    def global_slot(self, i: int):
        if not 0 <= i < self.global_count:
            return None
        return struct.unpack_from("<II", self.data, 0x38 + i * 8)

    def col_global(self, col_id: int):
        """Return a global slot holding integer constant col_id, or None."""
        if col_id not in self._colg_cache:
            found = None
            for g in range(self.global_count):
                t, val = self.global_slot(g)
                if t == 2 and val == col_id:
                    found = g
                    break
            self._colg_cache[col_id] = found
        return self._colg_cache[col_id]

    def clean_env_pool(self, count: int) -> list[int]:
        """Pick string IDs that are long literal strings not used by game's SetEnvironmentVariable."""
        rows = decode_linear(self.code)
        used = set()
        for idx, (off, b) in enumerate(rows):
            if b[0] == 0x0F and struct.unpack_from("<I", b, 1)[0] == EXT_SET_ENV:
                argc = struct.unpack_from("<H", b, 5)[0]
                if argc == 2:
                    for j in range(max(0, idx - 8), idx):
                        if rows[j][1][0] == 0x05:
                            used.add(struct.unpack_from("<I", rows[j][1], 1)[0])
        space_sid = None
        pool = []
        for i in range(0x1000, self.str_count):
            s = self.get_string(i)
            if s == " ":
                space_sid = i
            if len(s) > 40 and s.startswith("E:") and i not in used:
                pool.append(i)
        assert len(pool) >= count, f"only {len(pool)} clean env keys"
        if space_sid is None:
            space_sid = pool[0]
        return pool[:count]


class Asm:
    def __init__(self):
        self.buf = bytearray()
        self.labels = {}
        self.fixups = []
        self._uid = 0

    def ulabel(self, prefix="L"):
        self._uid += 1
        return f"{prefix}_{self._uid}"

    # primitives
    def imm(self, v: int):
        self.buf += bytes([0x04]) + struct.pack("<I", v & 0xFFFFFFFF) + bytes.fromhex("027f0000")

    def glob(self, g: int):
        self.buf += bytes([0x02]) + struct.pack("<I", g) + bytes.fromhex("04000000")

    def val(self, i: int):
        self.buf += bytes([0x02]) + struct.pack("<I", i) + bytes.fromhex("04010000")

    def frame(self, i: int):
        self.buf += bytes([0x0B]) + struct.pack("<I", i) + bytes.fromhex("04010000")

    def store(self, i: int):
        self.buf += bytes([0x17]) + struct.pack("<I", i) + bytes.fromhex("04010000")

    def elem(self, arr_slot: int, idx: int):
        self.frame(arr_slot)
        self.imm(idx)
        self.buf += bytes([0x27, 0x1B])

    def string(self, sid: int):
        self.buf += bytes([0x05]) + struct.pack("<I", sid)

    def raw(self, b: bytes):
        self.buf += b

    def pop(self):
        self.buf += b"\x01"

    def cat(self):
        self.buf += b"\x1d"

    def add(self):
        self.buf += b"\x1e"

    def sub(self):
        self.buf += b"\x20"

    def eq0(self):
        self.buf += b"\x2a"

    def ge(self):
        self.buf += b"\x36"

    def not_bool(self):
        # logical NOT: 0x28 in some scripts; avoid unknown opcodes, use label branches instead
        raise NotImplementedError

    def label(self, name: str):
        if name in self.labels:
            raise ValueError(f"duplicate label {name!r}")
        self.labels[name] = len(self.buf)

    def jfalse(self, name: str):
        self.buf += bytes([0x15])
        self.fixups.append((len(self.buf), name))
        self.buf += b"\x00" * 4

    def jtrue(self, name: str):
        # jump-if-false to skip-label then unconditional jump (portable, no extra opcode assumptions)
        sk = self.ulabel("jt_sk")
        self.jfalse(sk)
        self.jmp_label(name)
        self.label(sk)

    def jmp(self, target_abs: int):
        self.buf += bytes([0x14]) + struct.pack("<I", target_abs)

    def jmp_label(self, name: str):
        self.buf += bytes([0x14])
        self.fixups.append((len(self.buf), name))
        self.buf += b"\x00" * 4

    def call(self, idx: int, argc: int):
        self.buf += bytes([0x0F]) + struct.pack("<I", idx) + struct.pack("<H", argc)

    def icall(self, target: int, argc: int):
        self.buf += bytes([0x0D]) + struct.pack("<I", target) + struct.pack("<H", argc)

    def loc(self, idloc: int):
        self.imm(idloc)
        self.call(EXT_LOCALIZE, 1)

    def finish(self, base: int) -> bytes:
        if not 0 <= base < 1 << 32 or base + len(self.buf) > 1 << 32:
            raise ValueError(f"block at {base:#x} exceeds 32-bit code space")
        if not self.fixups:
            return bytes(self.buf)
        starts = set(_instruction_offsets(self.buf))
        out = self.buf.copy()
        for pos, name in self.fixups:
            if pos - 1 not in starts or self.buf[pos - 1] not in (0x14, 0x15):
                raise ValueError(f"invalid jump fixup at {pos:#x}")
            target = self.labels.get(name)
            if target not in starts:
                raise ValueError(f"label {name!r} does not name a local instruction")
            struct.pack_into("<I", out, pos, base + target)
        return bytes(out)


# --- high-level emit helpers (stack-neutral unless noted) ---

def env_get_int(a: Asm, key_sid: int):
    a.string(key_sid)
    a.call(EXT_GET_ENV, 1)
    a.call(EXT_ATOI, 1)


def env_set_int(a: Asm, key_sid: int, emit_int):
    a.string(key_sid)
    emit_int(a)
    a.call(EXT_ITOA, 1)
    a.call(EXT_SET_ENV, 2)
    a.pop()


def if_eq(a: Asm, emit_val, const_v: int, target_label: str):
    emit_val(a)
    a.imm(const_v)
    a.eq0()
    a.jtrue(target_label)


def if_ne(a: Asm, emit_val, const_v: int, target_label: str):
    eq_l, end_l = a.ulabel("ne_eq"), a.ulabel("ne_end")
    emit_val(a)
    a.imm(const_v)
    a.eq0()
    a.jfalse(eq_l)
    a.jmp_label(end_l)
    a.label(eq_l)
    a.jmp_label(target_label)
    a.label(end_l)


def if_ge(a: Asm, emit_lhs, emit_rhs, target_label: str):
    """Branch to target if lhs >= rhs."""
    emit_lhs(a)
    emit_rhs(a)
    a.ge()
    a.jtrue(target_label)


def if_lt(a: Asm, emit_lhs, emit_rhs, target_label: str):
    """Branch to target if lhs < rhs (implemented as not(lhs >= rhs))."""
    ge_l, end_l = a.ulabel("lt_ge"), a.ulabel("lt_end")
    emit_lhs(a)
    emit_rhs(a)
    a.ge()
    a.jfalse(ge_l)
    a.jmp_label(end_l)
    a.label(ge_l)
    a.jmp_label(target_label)
    a.label(end_l)


def if_truthy(a: Asm, emit_val, target_label: str):
    emit_val(a)
    a.jtrue(target_label)


def cat_list(a: Asm, emitters):
    for idx, e in enumerate(emitters):
        e(a)
        if idx > 0:
            a.cat()


# --- DB helpers ---

def cjoin(a: Asm, info: ChkInfo, col: int):
    a.glob(GLOB_DB)
    g = info.col_global(col)
    if g is not None:
        a.glob(g)
    else:
        a.imm(col)
    a.call(EXT_JOIN, 2)


def si_col(a: Asm, info: ChkInfo, col: int, key_emit, val_emit):
    cjoin(a, info, col)
    a.glob(GLOB_ONE)
    key_emit(a)
    val_emit(a)
    a.call(EXT_JOIN_I_SET, 4)
    a.pop()


def sz_col(a: Asm, info: ChkInfo, col: int, key_emit, val_str_emit):
    cjoin(a, info, col)
    a.glob(GLOB_ONE)
    key_emit(a)
    val_str_emit(a)
    a.call(EXT_JOIN_SZ_SET, 4)
    a.pop()


def ji(a: Asm, info: ChkInfo, col: int, key_emit):
    """Join_iGet(col, key) -> pushes int."""
    cjoin(a, info, col)
    a.glob(GLOB_ONE)
    key_emit(a)
    a.call(EXT_JOIN_I_GET, 3)


def jsz(a: Asm, info: ChkInfo, col: int, key_emit):
    """Join_szGet(col, key) -> pushes string."""
    cjoin(a, info, col)
    a.glob(GLOB_ONE)
    key_emit(a)
    a.call(EXT_JOIN_SZ_GET, 3)


def band_value(a: Asm, val_emit, bands, default_val: int):
    """bands: list of (threshold, value) evaluated from highest threshold down; stack-neutral."""
    end_l = a.ulabel("band_end")
    for th, val in bands:
        nxt = a.ulabel("band_next")
        if_lt(a, val_emit, lambda a, t=th: a.imm(t), nxt)
        a.imm(val)
        a.jmp_label(end_l)
        a.label(nxt)
    a.imm(default_val)
    a.label(end_l)


# --- native message box helpers ---

def emit_open_box(a: Asm, text_emit, mode: int):
    a.glob(0x3045)
    a.string(STR_DISPLAY_DIALBOX)
    a.call(EXT_GET_THIS, 0)
    a.glob(0x3009)
    a.call(EXT_GUI_POST, 4)
    a.pop()
    a.icall(ICALL_GET_CURRENT_DIALBOX, 0)
    a.string(STR_MESSAGE_BOX_PARAM)
    a.call(EXT_GET_THIS, 0)
    text_emit(a)
    a.imm(mode)
    a.call(EXT_GUI_POST, 5)
    a.pop()


def emit_post_next(a: Asm, action_code: int, magic: int):
    a.call(EXT_GET_THIS, 0)
    a.string(STR_COMBO_RETURN)
    a.imm(action_code)
    a.imm(magic)
    a.call(EXT_GUI_POST, 4)
    a.pop()


# --- pak + cxe helpers ---

def wrap_cxe(chk: bytes, level: int = 9) -> bytes:
    import zlib
    comp = zlib.compress(chk, level)
    return struct.pack("<III", 0xFFFFFFFF, len(chk), len(comp)) + comp


def unwrap_cxe(blob: bytes) -> bytes:
    import zlib
    if len(blob) < 12:
        raise ValueError("truncated CXE header")
    magic, raw_size, comp_size = struct.unpack_from("<III", blob, 0)
    if magic != 0xFFFFFFFF or comp_size != len(blob) - 12:
        raise ValueError("invalid CXE header or compressed length")
    stream = zlib.decompressobj()
    try:
        raw = stream.decompress(blob[12:], raw_size + 1)
    except zlib.error as exc:
        raise ValueError("invalid CXE compressed data") from exc
    if not stream.eof or stream.unused_data or len(raw) != raw_size:
        raise ValueError("invalid CXE stream or decompressed length")
    return raw


def _fstring(text: str) -> bytes:
    b = text.encode("utf-8") + b"\0"
    return struct.pack("<i", len(b)) + b


def _entry(offset: int, blob: bytes) -> bytes:
    return struct.pack("<qqqI20sBI", offset, len(blob), len(blob), 0,
                       hashlib.sha1(blob).digest(), 0, 0)


def build_pak(path: Path, files: dict[str, bytes]) -> str:
    data = bytearray()
    records = []
    for name, blob in sorted(files.items()):
        offset = len(data)
        record = _entry(offset, blob)
        data.extend(_entry(0, blob))
        data.extend(blob)
        records.append(_fstring(name) + record)
    index = _fstring("../../../") + struct.pack("<i", len(records)) + b"".join(records)
    offset = len(data)
    data.extend(index)
    data.extend(b"\0" * 17 + struct.pack("<IIqq", 0x5A6F12E1, 8, offset, len(index))
                + hashlib.sha1(index).digest() + b"\0" * 160)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return hashlib.sha256(data).hexdigest()


def read_overlay(path: Path) -> dict[str, bytes]:
    data = path.read_bytes()
    footer = data[-221:]
    magic, version, index_off, index_size = struct.unpack_from("<IIqq", footer, 17)
    assert magic == 0x5A6F12E1 and version == 8 and footer[16] == 0
    index = data[index_off:index_off + index_size]
    assert hashlib.sha1(index).digest() == footer[41:61]
    f = io.BytesIO(index)

    def text():
        n = struct.unpack("<i", f.read(4))[0]
        assert 0 < n < 4096
        return f.read(n)[:-1].decode("utf-8")

    assert text() == "../../../"
    count = struct.unpack("<i", f.read(4))[0]
    files = {}
    for _ in range(count):
        name = text()
        off, size, usize, compression, digest, flags, block = struct.unpack(
            "<qqqI20sBI", f.read(53))
        assert compression == 0 and flags == 0 and size == usize
        blob = data[off + 53:off + 53 + size]
        assert hashlib.sha1(blob).digest() == digest
        files[name] = blob
    return files
