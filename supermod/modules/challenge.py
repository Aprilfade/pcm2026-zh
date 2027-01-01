"""challenge 模块：把 challenge-mod（经理模式赛季挑战 v2.0.0）接入超级 Mod 框架。

适配方式（不改 challenge-mod 一行代码，直接复用它的构建函数）：
* 资源：按原 make_context 的同一布局向框架申请 `76 + 5n` 个池槽位；键与字符串槽的索引
  完全照旧，所以单模块装配时语义与原独立构建器一致；
* 代码块：`build_on_dashboard` 产出的 Asm 去掉尾部的「重放原指令 + jmp 回钩子后」，改由框架
  的钩子链统一补链尾（单模块时链尾即蹦床：重放同一串原指令再跳回 0x3330FD，字节等价）；
* 钩子：0x3330F8 / 原字节 4aaf380000。
"""
from __future__ import annotations

import importlib.util
import struct
import sys
from pathlib import Path
from types import SimpleNamespace

from ..core import BuildError, Module

ROOT = Path(__file__).resolve().parents[2]
_BUILDER = None


def _load_builder():
    global _BUILDER
    if _BUILDER is not None:
        return _BUILDER
    path = ROOT / "challenge-mod" / "build_challenge_mod.py"
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location("pcm_challenge_builder", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    _BUILDER = mod
    return mod


class _AdapterCtx:
    def __init__(self, info, keys, strs, cfg, env_get_int):
        self.info = info
        self.k = keys
        self.s = strs
        self.cfg = cfg
        self._get = env_get_int

    def g(self, name):
        return lambda a: self._get(a, self.k[name])


class ChallengeModule(Module):
    id = "challenge"

    def __init__(self, config: Path | None = None, preset: str | None = None,
                 settle_month: int | None = None, progress_month: int | None = None):
        self.m = _load_builder()
        self.version = self.m.VERSION
        cfg_path = config or (ROOT / "challenge-mod" / "challenges.json")
        if preset and preset != "standard":
            cfg_path = ROOT / "challenge-mod" / "presets" / f"{preset}.json"
        cfg = self.m.load_config(cfg_path)
        if settle_month is not None:
            cfg["settle_month"] = settle_month
        if progress_month is not None:
            cfg["progress_month"] = progress_month
        self.cfg = cfg

    def build(self, ctx):
        m, cfg = self.m, self.cfg
        n = len(cfg["challenges"])
        need = 78 + 5 * n
        pool = ctx.alloc_pool(need)

        names = ["K_TEAM", "K_BUDG", "K_RANK", "K_POINTS", "K_MONTH", "K_YEAR",
                 "K_TOTAL", "K_SENT", "K_ROW", "K_NEWS", "K_TMP", "K_TMP2", "K_NEW",
                 "K_RANKROW", "K_IDX", "K_ROWS", "K_FOUND", "K_WINS", "K_LEADS", "K_PODS"]
        names += ["K_WINS_R", "K_PODS_R", "K_GLDS"]
        names += ["KOK%d" % i for i in range(n)]
        keys = {name: pool[i] for i, name in enumerate(names)}

        strs = {"sentinel": pool[70], "psentinel": pool[69], "cust": pool[71], "sender": pool[72],
                "head": pool[73], "tail": pool[74], "sep": pool[75], "nl": pool[76 + 5 * n],
                "phead": pool[77 + 5 * n]}
        for i, ch in enumerate(cfg["challenges"]):
            strs["l_" + ch["id"]] = pool[76 + i]
            strs["no_" + ch["id"]] = pool[76 + n + i]
            for t in range(len(ch["tiers"])):
                strs["ok_%s_%d" % (ch["id"], t + 1)] = pool[76 + 2 * n + i * 3 + t]

        for key, text in m.custom_strings(SimpleNamespace(cfg=cfg)).items():
            ctx.set_text(strs[key], text)

        actx = _AdapterCtx(ctx.info, keys, strs, cfg, m.env_get_int)
        blk = m.build_on_dashboard(actx)
        replay = bytes.fromhex(m.HOOK_BYTES)
        tail = replay + bytes([0x14]) + struct.pack("<I", m.HOOK_CONTINUE)
        if bytes(blk.buf[-len(tail):]) != tail:
            raise BuildError("challenge 处理器尾不是预期的重放+返回")
        del blk.buf[-len(tail):]

        site = ctx.hook_site(m.HOOK_OFF, m.HOOK_BYTES)
        ctx.handler(site, blk, name="on_dashboard")
