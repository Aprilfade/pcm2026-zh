"""超级 Mod 构建入口：装配所有已接入模块，产出单一包 + manifest。

用法：
    python supermod/build_super.py --out build/super-dist [--module NAME ...] [--preset hard]
    --module 可重复：challenge、nego（默认这两项）、config_tweak、skill_assist、training_assist、
    rider_radar、rider_edit；native_ui 为实验性原生 GUI 页面，仅显式选中时装入，不进 all。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from supermod import modules as module_registry  # noqa: E402
from supermod.core import ChkImage, Context, DEFAULT_PAK, EXPECTED_CHK_SHA256  # noqa: E402


def load_modules(names: list[str] | None, preset: str | None) -> list:
    names = names or list(module_registry.DEFAULT_MODULES)
    if "all" in names:
        explicit = [n for n in names if n != "all"]
        names = list(dict.fromkeys([*module_registry.all_names(), *explicit]))
    out = []
    for name in names:
        try:
            out.append(module_registry.create(name, preset))
        except module_registry.UnknownModuleError:
            raise SystemExit(f"未知模块: {name}") from None
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chk", type=Path, default=ROOT / "build" / "pcm_cxe_chk.bin")
    ap.add_argument("--out", type=Path, default=ROOT / "build" / "super-dist")
    ap.add_argument("--module", action="append", default=None, help="可重复；默认 challenge + nego，all 启用全部模块")
    ap.add_argument("--preset", choices=("easy", "standard", "hard"), default=None)
    ap.add_argument("--pak-name", default=DEFAULT_PAK)
    ap.add_argument("--version", default="0.1.0")
    args = ap.parse_args()

    raw = args.chk.read_bytes()
    if hashlib.sha256(raw).hexdigest() != EXPECTED_CHK_SHA256:
        raise SystemExit("原版 Chk 哈希不符")
    modules = load_modules(args.module, args.preset)
    image = ChkImage(raw)
    ctx = Context(image)
    for m in sorted(modules, key=lambda x: x.id):
        ctx.begin(m)
        m.build(ctx)
        ctx.end()
    extra_files: dict[str, bytes] = {}
    for m in modules:
        getter = getattr(m, "pak_files", None)
        if getter is None:
            continue
        for path, blob in getter().items():
            if path in extra_files and extra_files[path] != blob:
                raise SystemExit(f"多个模块提供不同内容的附加资源: {path}")
            extra_files[path] = blob
    meta = ctx.assemble(args.out, version=args.version, pak_name=args.pak_name,
                        extra_files=extra_files)
    print(json.dumps({k: meta[k] for k in ("pak_name", "pak_sha256", "version", "appended_bytes",
                                           "hooks", "patches")}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
