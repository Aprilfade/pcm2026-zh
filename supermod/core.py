"""超级 Mod 融合框架核心。

单一 PCM.cxe 载体 + 模块注册表 + 统一资源分配器 + 装配期冲突检测。

模块（`Module` 子类）只能在 `build(ctx)` 里通过 `ctx` 拿资源，不允许自己改 Chk 字节：

* 代码块      `ctx.block(name)`      -> Asm；装配时按注册顺序追加到 VM 代码区末尾。
* 钩子 / 链   `ctx.hook_site(off, expect)` + `ctx.handler(site, blk)`；同一处被多个模块
              挂接时自动串成链：钩子跳 -> 处理器1 -> 处理器2 -> ... -> 重放原指令 -> 返回。
* 原始代码补丁 `ctx.patch(off, expect, new)` / `ctx.patch_jump(off, length, expect, blk)`；
              与钩子、其他补丁的字节范围重叠会在装配期报错。
* 资源池      `ctx.alloc_pool(n)` 从全游戏未使用长调试串（clean_env_pool）顺序切片，所有模块
              共用同一游标，天然不撞号；`ctx.set_text(sid, text)` 原地覆写字符串并校验长度上限。

`assemble()` 做完全部校验后产出单一 pak（默认 PCM26Super_P.pak）+ manifest.json。
"""
from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path

from . import vm_asm as vm
from .vm_asm import (
    Asm, ChkInfo, CODE_BASE, CODE_LEN, CHK_FILE_LEN_FIELD, CODE_PTR_FIELD,
    CODE_PTR_BASE_ORIG, CODE_LEN_FIELD, STR_BLOB, decode_linear, wrap_cxe,
    build_pak, read_overlay,
)

EXPECTED_CHK_SHA256 = "3a5c8b49ecdc35830886f4d56d00854c1730343e26b8d8b0012e7a6f5c53648b"
SUPPORTED_STEAM_BUILDID = "27476508"
DEFAULT_PAK = "PCM26Super_P.pak"
DEFAULT_CDKE = "PCM/Content/Scripts/PCM.cxe"


class BuildError(Exception):
    """装配期冲突 / 越界 / 失配。"""


class Module:
    """模块基类。`id` 决定装配顺序（按 id 排序，保证输出与导入顺序无关）。"""
    id = ""
    version = "0.0.0"

    def build(self, ctx):
        raise NotImplementedError


class Site:
    """一个钩子位点。同一偏移只允许一个 Site。

    kind='wrap'    ：包裹型（默认）。可挂多个模块，自动成链；链尾进蹦床重放原指令再跳回 off+len。
    kind='replace' ：接管型。只能挂一个处理器，处理器自己决定去哪（框架不补链尾、无蹦床）。
    """

    def __init__(self, offset: int, expect: bytes, replay: bytes, kind: str = "wrap"):
        self.offset = offset
        self.expect = expect
        self.replay = replay
        self.kind = kind
        self.handlers: list[str] = []

    @property
    def trampoline(self) -> str:
        return f"@trampoline/{self.offset:06x}"


class ChkImage:
    def __init__(self, data: bytes, expected_sha: str = EXPECTED_CHK_SHA256):
        self.data = bytes(data)
        self.sha256 = hashlib.sha256(self.data).hexdigest()
        if self.sha256 != expected_sha:
            raise BuildError(f"原版 Chk 哈希不符: {self.sha256}")
        self.info = ChkInfo(self.data)
        self.code = self.data[CODE_BASE:CODE_BASE + CODE_LEN]
        rows = decode_linear(self.code)
        self.rows = rows
        self.row_len = {off: len(b) for off, b in rows}
        self.offsets = set(self.row_len)

    def window(self, off: int, n: int) -> bytes:
        """从指令边界 off 起覆盖恰好 n 字节的原始字节；不满足边界条件抛 BuildError。"""
        if off not in self.offsets:
            raise BuildError(f"0x{off:x} 不在指令边界")
        pos, taken = off, 0
        while taken < n:
            ln = self.row_len.get(pos)
            if ln is None:
                raise BuildError(f"0x{off:x} 起的 {n} 字节被 0x{pos:x} 处的指令截断")
            taken += ln
            pos += ln
        if taken != n:
            raise BuildError(f"0x{off:x} 处指令组合为 {taken} 字节，不是 {n}")
        return self.code[off:off + n]


def clean_env_pool_all(info: ChkInfo) -> list[int]:
    """与 vm_asm.ChkInfo.clean_env_pool 同口径，但返回全部候选（不分片）。"""
    rows = decode_linear(info.code)
    used = set()
    for idx, (_off, b) in enumerate(rows):
        if b[0] == 0x0F and struct.unpack_from("<I", b, 1)[0] == vm.EXT_SET_ENV:
            argc = struct.unpack_from("<H", b, 5)[0]
            if argc == 2:
                for j in range(max(0, idx - 8), idx):
                    if rows[j][1][0] == 0x05:
                        used.add(struct.unpack_from("<I", rows[j][1], 1)[0])
    out = []
    for i in range(0x1000, info.str_count):
        s = info.get_string(i)
        if len(s) > 40 and s.startswith("E:") and i not in used:
            out.append(i)
    return out


class Context:
    def __init__(self, image: ChkImage):
        self.image = image
        self.info = image.info
        self.pool_all = clean_env_pool_all(image.info)
        self._cursor = 0
        self.blocks: dict[str, Asm] = {}
        self._block_meta: dict[str, dict] = {}
        self.sites: dict[int, Site] = {}
        self.patches: list[dict] = []
        self.texts: dict[int, str] = {}
        self.module_meta: dict[str, dict] = {}
        self._stack: list[str] = []

    # ---- module lifecycle -------------------------------------------------
    def begin(self, module: Module):
        import re
        if not re.fullmatch(r"[a-z][a-z0-9_]*", module.id or ""):
            raise BuildError(f"模块 id 非法: {module.id!r}")
        if module.id in self.module_meta:
            raise BuildError(f"模块重复注册: {module.id}")
        self._stack.append(module.id)
        self.module_meta[module.id] = dict(id=module.id, version=module.version,
                                           blocks=[], hooks=[], patches=[], sids=[], strings=[])

    def end(self):
        self._stack.pop()

    @property
    def module(self) -> str:
        if not self._stack:
            raise BuildError("build() 之外不能申请资源")
        return self._stack[-1]

    def _meta(self) -> dict:
        return self.module_meta[self.module]

    # ---- resources ---------------------------------------------------------
    def alloc_pool(self, n: int) -> list[int]:
        """顺序切片 n 个 clean_env_pool 槽位；全模块共用游标，撞号不可能。"""
        if n <= 0:
            raise BuildError("alloc_pool 需要正整数")
        if self._cursor + n > len(self.pool_all):
            raise BuildError(f"资源池不足: 需要 {self._cursor + n}，只有 {len(self.pool_all)}")
        out = self.pool_all[self._cursor:self._cursor + n]
        self._cursor += n
        self._meta()["sids"].extend(out)
        return out

    def set_text(self, sid: int, text: str):
        """原地覆写一个已分配槽位的字符串（不得越界，长度上限=原串字节数）。"""
        if sid not in self._meta()["sids"]:
            raise BuildError(f"字符串槽 {sid} 不属于模块 {self.module}")
        cap = len(self.info.get_string(sid))
        raw = text.encode("utf-8")
        if len(raw) > cap:
            raise BuildError(f"字符串超长: {text!r} 需要 {len(raw)} > 槽位 {cap}")
        self.texts[sid] = text
        self._meta()["strings"].append(dict(sid=sid, text=text, cap=cap))

    def block(self, name: str) -> Asm:
        key = f"{self.module}/{name}"
        if key in self.blocks:
            raise BuildError(f"代码块重名: {key}")
        a = Asm()
        self.blocks[key] = a
        self._block_meta[key] = dict(module=self.module, name=name)
        self._meta()["blocks"].append(key)
        return a

    def adopt(self, name: str, asm: Asm) -> Asm:
        """登记一个由外部构建器创建的代码块。

        外部块必须先登记才能作为处理器使用。这里不改写块体，尤其不会
        自动追加链尾。`replace` 钩子可直接使用完整的外部处理器。
        """
        if not name:
            raise BuildError("外部代码块必须有名称")
        # External builders carry their own identical Asm class.  Accept the
        # small protocol used by the assembler instead of requiring class
        # identity with supermod.vm_asm.Asm.
        if not isinstance(asm, Asm) and not (hasattr(asm, "finish") and hasattr(asm, "buf")):
            raise BuildError("外部代码块必须是 Asm")
        key = f"{self.module}/{name}"
        if key in self.blocks:
            raise BuildError(f"代码块重名: {key}")
        if any(existing is asm for existing in self.blocks.values()):
            raise BuildError("同一个外部 Asm 不能重复登记")
        self.blocks[key] = asm
        self._block_meta[key] = dict(module=self.module, name=name)
        self._meta()["blocks"].append(key)
        return asm

    def hook_site(self, offset: int, expect_hex: str, kind: str = "wrap") -> Site:
        if kind not in ("wrap", "replace"):
            raise BuildError(f"未知钩子类型 {kind}")
        expect = bytes.fromhex(expect_hex)
        replay = self.image.window(offset, len(expect))
        if replay != expect:
            raise BuildError(f"钩子 0x{offset:x} 原字节失配: 实际 {replay.hex()} 期望 {expect_hex}")
        site = self.sites.get(offset)
        if site is None:
            site = Site(offset, expect, replay, kind)
            self.sites[offset] = site
        elif site.expect != expect or site.kind != kind:
            raise BuildError(f"钩子 0x{offset:x} 被以不同原字节/类型重复声明")
        self._meta()["hooks"].append(dict(offset=hex(offset), expect=expect_hex, kind=kind))
        return site

    def handler(self, site: Site, blk: Asm, name: str | None = None):
        """把代码块登记为该钩子链的一环；装配时块尾自动补 `jmp 下一环`。

        blk 可以来自 `ctx.block()`，也可以是外部构建器（如 challenge-mod）返回的 Asm；
        后者需给 name，框架把它纳入本模块资源清单。
        """
        key = None
        for k, a in self.blocks.items():
            if a is blk:
                key = k
                break
        if key is None:
            if not name:
                raise BuildError("外部 Asm 作为处理器时必须给 name")
            self.adopt(name, blk)
            key = f"{self.module}/{name}"
        if key in site.handlers:
            raise BuildError(f"同一处理器重复挂接: {key}")
        if site.kind == "replace" and site.handlers:
            raise BuildError(f"接管型钩子 0x{site.offset:x} 只能挂一个处理器")
        site.handlers.append(key)
        if site.kind == "wrap":
            blk.raw(b"\x14\x00\x00\x00\x00")
            blk._cross = getattr(blk, "_cross", [])
            blk._cross.append((len(blk.buf) - 4, ("chain", site.offset, len(site.handlers) - 1)))

    def _block_name(self, blk: Asm) -> str:
        for key, a in self.blocks.items():
            if a is blk:
                return key
        raise BuildError("处理器必须是 ctx.block() 创建的代码块")

    def patch(self, offset: int, expect_hex: str, new_hex: str, note: str = ""):
        expect = bytes.fromhex(expect_hex)
        new = bytes.fromhex(new_hex)
        if len(new) != len(expect):
            raise BuildError("patch 必须等长")
        if self.image.code[offset:offset + len(expect)] != expect:
            raise BuildError(f"patch 0x{offset:x} 原字节失配")
        self.patches.append(dict(kind="bytes", offset=offset, length=len(expect),
                                 expect=expect_hex, new=new_hex, note=note, module=self.module))
        self._meta()["patches"].append(dict(offset=hex(offset), length=len(expect), note=note))

    def patch_jump(self, offset: int, length: int, expect_hex: str, blk: Asm,
                   pad_byte: int = 0x01, note: str = ""):
        """在原始代码空闲/调试槽里放 `jmp block + 填充`，覆盖长度固定。"""
        expect = bytes.fromhex(expect_hex)
        if len(expect) != length:
            raise BuildError("patch_jump expect 长度与 length 不符")
        if self.image.code[offset:offset + length] != expect:
            raise BuildError(f"patch_jump 0x{offset:x} 原字节失配")
        name = self._block_name(blk)
        self.patches.append(dict(kind="jump", offset=offset, length=length, expect=expect_hex,
                                 target=name, pad=pad_byte, note=note, module=self.module))
        self._meta()["patches"].append(dict(offset=hex(offset), length=length, note=note))

    # ---- assembly ----------------------------------------------------------
    def assemble(self, out_dir: Path, version: str = "0.1.0", pak_name: str = DEFAULT_PAK,
                 module_list: list[str] | None = None,
                 extra_files: dict[str, bytes] | None = None) -> dict:
        image = self.image
        original = image.data
        modified = bytearray(original)
        code = memoryview(modified)[CODE_BASE:CODE_BASE + CODE_LEN]

        # 1) 占用区间冲突检查（钩子 / 字节补丁 / 跳转补丁）
        occupied: list[tuple[int, int, str]] = []
        for site in self.sites.values():
            if not site.handlers:
                raise BuildError(f"钩子 0x{site.offset:x} 没有处理器")
            occupied.append((site.offset, site.offset + len(site.expect), f"hook@{site.offset:x}"))
        for p in self.patches:
            occupied.append((p["offset"], p["offset"] + p["length"], f"patch@{p['offset']:x}"))
        occupied.sort()
        for i in range(1, len(occupied)):
            a0, a1, na = occupied[i - 1]
            b0, b1, nb = occupied[i]
            if b0 < a1:
                raise BuildError(f"代码占用冲突: {na} [{a0:x},{a1:x}) 与 {nb} [{b0:x},{b1:x})")

        # 2) 尺寸与基址（模块块按注册顺序，蹦床按偏移排序追加在后）
        order = list(self.blocks)
        sizes = {k: len(self.blocks[k].finish(0)) for k in order}
        tramp_order = [s.trampoline for s in sorted(self.sites.values(), key=lambda s: s.offset)
                       if s.kind == "wrap"]
        for name in tramp_order:
            sizes[name] = len(self._trampoline_bytes(self.sites[int(name.split('/')[1], 16)]))
        bases: dict[str, int] = {}
        cur = CODE_LEN
        for k in order + tramp_order:
            bases[k] = cur
            cur += sizes[k]

        # 3) 目标地址解析
        def resolve(sym) -> int:
            if sym[0] == "block":
                return bases[sym[1]]
            if sym[0] == "chain":
                _, off, idx = sym
                site = self.sites[off]
                if idx + 1 < len(site.handlers):
                    return bases[site.handlers[idx + 1]]
                return bases[site.trampoline]
            raise BuildError(f"未知符号 {sym!r}")

        # 4) 完成各块（本地标签 + 跨块 fixup）
        appended = bytearray()
        for k in order:
            blk = self.blocks[k]
            data = bytearray(blk.finish(bases[k]))
            for pos, sym in getattr(blk, "_cross", []):
                struct.pack_into("<I", data, pos, resolve(sym))
            appended += data
        for name in tramp_order:
            site = self.sites[int(name.split('/')[1], 16)]
            appended += self._trampoline_bytes(site)

        # 5) 写钩子与补丁
        for site in self.sites.values():
            jump = bytes([0x14]) + struct.pack("<I", bases[site.handlers[0]])
            if len(jump) > len(site.expect):
                raise BuildError(f"钩子 0x{site.offset:x} 空间不足")
            code[site.offset:site.offset + len(site.expect)] = (
                jump + bytes([0x01]) * (len(site.expect) - len(jump)))
        for p in self.patches:
            if p["kind"] == "bytes":
                raw = bytes.fromhex(p["new"])
            else:
                target = bases[p["target"]]
                raw = bytes([0x14]) + struct.pack("<I", target)
                if len(raw) > p["length"]:
                    raise BuildError(f"patch_jump 0x{p['offset']:x} 覆盖空间不足")
                raw += bytes([p["pad"]]) * (p["length"] - len(raw))
            code[p["offset"]:p["offset"] + p["length"]] = raw

        # 6) 原地覆写字符串槽
        for sid, text in self.texts.items():
            off = struct.unpack_from("<I", original, self.info._str_offs + sid * 4)[0]
            start = STR_BLOB + off
            cap = len(self.info.get_string(sid))
            raw = text.encode("utf-8")
            modified[start:start + cap + 1] = raw + b"\0" * (cap + 1 - len(raw))

        # 7) 拼接 + 头部字段
        CODE_END = CODE_BASE + CODE_LEN
        out = bytearray(bytes(modified[:CODE_END]) + bytes(appended) + bytes(modified[CODE_END:]))
        delta = len(appended)
        struct.pack_into("<I", out, CHK_FILE_LEN_FIELD, len(out))
        struct.pack_into("<I", out, CODE_PTR_FIELD, CODE_PTR_BASE_ORIG + delta)
        struct.pack_into("<I", out, CODE_LEN_FIELD, CODE_LEN + delta)

        # 8) 线性解码与分支目标自检（同各独立构建器的硬校验）
        new_code_len = CODE_LEN + delta
        mod_code = bytes(out[CODE_BASE:CODE_BASE + new_code_len])
        rows = decode_linear(mod_code)
        row_map = dict(rows)
        if len(row_map) != len(rows):
            raise BuildError("线性解码错位")
        for off, b in rows:
            op = b[0]
            if op in (0x14, 0x15, 0x16, 0x0D):
                if struct.unpack_from("<I", b, 1)[0] not in row_map:
                    raise BuildError(f"分支/调用目标越界: 0x{off:x} op 0x{op:02x}")
        import re
        pat = re.compile(rb"\x4a....\x49......\x0e", re.S)
        touched = [(a, b) for a, b, _ in occupied]

        def _untouched(starts):
            return {s for s in starts if not any(s < b and a < s + 11 for a, b in touched)}

        if _untouched(m.start() for m in pat.finditer(mod_code) if m.start() < CODE_LEN) != \
                _untouched(m.start() for m in pat.finditer(image.code)):
            raise BuildError("原版函数序言模式被改动")

        # 9) 产物
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "pcm_cxe_chk.modified.bin").write_bytes(bytes(out))
        cxe = wrap_cxe(bytes(out), 9)
        pak_path = out_dir / pak_name
        pak_files = {DEFAULT_CDKE: cxe}
        if extra_files:
            for name, blob in extra_files.items():
                if name == DEFAULT_CDKE or not name.startswith("PCM/Content/"):
                    raise BuildError(f"非法附加资源路径: {name}")
                pak_files[name] = blob
        pak_sha = build_pak(pak_path, pak_files)
        overlay = read_overlay(pak_path)
        if overlay[DEFAULT_CDKE] != cxe:
            raise BuildError("pak 回读不一致")
        for name, blob in (extra_files or {}).items():
            if overlay.get(name) != blob:
                raise BuildError(f"附加资源回读不一致: {name}")
        mods = module_list or list(self.module_meta)
        meta = {
            "pak_name": pak_name,
            "pak_sha256": pak_sha,
            "framework": "supermod",
            "version": version,
            "appended_bytes": delta,
            "original_chk_sha256": image.sha256,
            "modified_chk_sha256": hashlib.sha256(bytes(out)).hexdigest(),
            "supported_steam_buildid": SUPPORTED_STEAM_BUILDID,
            "insns": len(rows),
            "extra_files": sorted(extra_files or {}),
            "blocks": {k: dict(base=hex(bases[k]), size=sizes[k]) for k in order},
            "trampolines": {k: dict(base=hex(bases[k]), site=hex(self.sites[int(k.split('/')[1], 16)].offset))
                            for k in tramp_order},
            "hooks": {hex(s.offset): dict(expect=s.expect.hex(), kind=s.kind, chain=s.handlers,
                                          trampoline=(hex(bases[s.trampoline]) if s.kind == "wrap" else None))
                      for s in sorted(self.sites.values(), key=lambda s: s.offset)},
            "patches": [{k: (hex(v) if isinstance(v, int) and k != "length" else v)
                         for k, v in p.items() if k != "expect"} for p in self.patches],
            "modules": [self.module_meta[m] for m in mods if m in self.module_meta],
        }
        (out_dir / "manifest.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), "utf8")
        return meta

    def _trampoline_bytes(self, site: Site) -> bytes:
        """重放钩子处被覆盖的原始指令，再跳回钩子后一条指令。"""
        return site.replay + bytes([0x14]) + struct.pack("<I", site.offset + len(site.expect))
