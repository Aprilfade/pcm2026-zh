"""Package the PCM26Nego release ZIP and SHA256 checksum (forward-slash zip entries)."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import zipfile
from pathlib import Path

from build_nego_mod import VERSION

ROOT = Path(__file__).resolve().parents[1]
TAG = f"nego-v{VERSION}"
PKG_DIRNAME = f"PCM26-Nego-Native-v{VERSION}"


def build_release(out_dir: Path, dist_dir: Path, assets_dir: Path, clean_stage: bool = True) -> dict:
    manifest_src = dist_dir / "manifest.json"
    pak_src = dist_dir / "PCM26Nego_P.pak"
    m = json.loads(manifest_src.read_text(encoding="utf-8"))
    if m.get("version") != VERSION:
        raise SystemExit(f"Expected nego-mod {VERSION}, got manifest version {m.get('version')!r}")
    if hashlib.sha256(pak_src.read_bytes()).hexdigest() != m["pak_sha256"]:
        raise SystemExit("manifest pak_sha256 does not match build/nego-dist/PCM26Nego_P.pak")

    stage_root = out_dir / "stage_nego"
    stage = stage_root / PKG_DIRNAME
    if clean_stage and stage_root.exists():
        shutil.rmtree(stage_root)
    (stage / "payload").mkdir(parents=True)
    (stage / "src").mkdir()
    (stage / "screenshots").mkdir()

    # Payload & metadata
    shutil.copy2(pak_src, stage / "payload" / m["pak_name"])
    (stage / "manifest.json").write_text(
        json.dumps(m, indent=2, ensure_ascii=False), encoding="utf-8")

    # Player scripts (PS1 keep BOM via byte copy; bats ASCII)
    for name in ("install_nego.ps1", "uninstall_nego.ps1", "一键安装.bat", "一键卸载.bat", "README.md"):
        shutil.copy2(ROOT / "nego-mod" / name, stage / name)

    # Source for transparency / reproducibility
    for name in ("vm_asm.py", "build_nego_mod.py"):
        shutil.copy2(ROOT / "nego-mod" / name, stage / "src" / name)
    shutil.copy2(ROOT / "LICENSE", stage / "LICENSE-MIT.txt")

    # Screenshots
    shots = sorted(assets_dir.glob("*.jpg")) if assets_dir.exists() else []
    for p in shots:
        shutil.copy2(p, stage / "screenshots" / p.name)

    zip_path = out_dir / f"{PKG_DIRNAME}.zip"
    sha_path = Path(str(zip_path) + ".sha256")
    if zip_path.exists():
        zip_path.unlink()

    files = sorted((p for p in stage.rglob("*") if p.is_file()), key=lambda p: str(p))
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for p in files:
            rel = p.relative_to(stage_root).as_posix()
            zf.write(p, arcname=rel)

    # Verify archive layout and hashes inside zip
    with zipfile.ZipFile(zip_path, "r") as zf:
        names = zf.namelist()
        assert len(names) == len(files), (len(names), len(files))
        for n in names:
            assert "\\" not in n, f"backslash in zip entry: {n}"
            assert n.startswith(PKG_DIRNAME + "/"), n
        payload_entry = f"{PKG_DIRNAME}/payload/{m['pak_name']}"
        assert hashlib.sha256(zf.read(payload_entry)).hexdigest() == m["pak_sha256"]

    digest = hashlib.sha256(zip_path.read_bytes()).hexdigest()
    sha_path.write_text(f"{digest}  {zip_path.name}\n", encoding="ascii")
    print(json.dumps({
        "tag": TAG,
        "zip": str(zip_path),
        "sha256": digest,
        "size_bytes": zip_path.stat().st_size,
        "entries": len(files),
        "screenshots": [p.name for p in shots],
        "pak_sha256": m["pak_sha256"],
    }, indent=2, ensure_ascii=False))
    return {"zip": zip_path, "sha256": sha_path, "digest": digest}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=ROOT / "build" / "releases")
    ap.add_argument("--dist", type=Path, default=ROOT / "build" / "nego-dist")
    ap.add_argument("--assets", type=Path, default=ROOT / "build" / "release_assets")
    args = ap.parse_args()
    build_release(args.out, args.dist, args.assets)
