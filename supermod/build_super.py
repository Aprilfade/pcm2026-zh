"""超级 Mod 构建入口：装配所有已接入模块，产出单一包 + manifest。

用法：
    python supermod/build_super.py --out build/super-dist [--module challenge|nego] [--preset hard]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from supermod.core import ChkImage, Context, DEFAULT_PAK, EXPECTED_CHK_SHA256  # noqa: E402


def load_modules(names: list[str], preset: str | None) -> list:
    out = []
    for name in names:
        if name == "challenge":
            from supermod.modules.challenge import ChallengeModule
            out.append(ChallengeModule(preset=preset))
        elif name == "nego":
            from supermod.modules.nego import NegoModule  # noqa: F401
            out.append(NegoModule())
        else:
            raise SystemExit(f"未知模块: {name}")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chk", type=Path, default=ROOT / "build" / "pcm_cxe_chk.bin")
    ap.add_argument("--out", type=Path, default=ROOT / "build" / "super-dist")
    ap.add_argument("--module", action="append", default=None, help="可重复；默认全部已接入模块")
    ap.add_argument("--preset", choices=("easy", "standard", "hard"), default=None)
    ap.add_argument("--pak-name", default=DEFAULT_PAK)
    ap.add_argument("--version", default="0.1.0")
    args = ap.parse_args()

    raw = args.chk.read_bytes()
    if hashlib.sha256(raw).hexdigest() != EXPECTED_CHK_SHA256:
        raise SystemExit("原版 Chk 哈希不符")
    modules = load_modules(args.module or ["challenge", "nego"], args.preset)
    image = ChkImage(raw)
    ctx = Context(image)
    for m in sorted(modules, key=lambda x: x.id):
        ctx.begin(m)
        m.build(ctx)
        ctx.end()
    meta = ctx.assemble(args.out, version=args.version, pak_name=args.pak_name)
    print(json.dumps({k: meta[k] for k in ("pak_name", "pak_sha256", "version", "appended_bytes",
                                           "hooks", "patches")}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
