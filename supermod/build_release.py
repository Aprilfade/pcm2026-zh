"""Package and verify the offline PCM26 Super Mod player distribution."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from supermod.core import DEFAULT_PAK, SUPPORTED_STEAM_BUILDID

VERSION = "0.1.0"
PKG_DIRNAME = f"PCM26-Super-Mod-v{VERSION}"
PLAYER_FILES = ("install_super.ps1", "uninstall_super.ps1", "一键安装.bat", "一键卸载.bat", "README.md")


def verify_payload(manifest: bytes, pak: bytes) -> None:
    meta = json.loads(manifest)
    for key, expected in (("version", VERSION), ("framework", "supermod"),
                          ("pak_name", DEFAULT_PAK), ("supported_steam_buildid", SUPPORTED_STEAM_BUILDID)):
        if meta.get(key) != expected:
            raise SystemExit(f"Expected {key}={expected}, got {meta.get(key)!r}")
    if [m["id"] for m in meta.get("modules", [])] != ["challenge", "nego"]:
        raise SystemExit("Release requires both challenge and nego modules")
    if hashlib.sha256(pak).hexdigest() != meta.get("pak_sha256"):
        raise SystemExit(f"manifest pak_sha256 does not match {DEFAULT_PAK}")


def build_release(out_dir: Path, dist_dir: Path) -> dict:
    manifest = (dist_dir / "manifest.json").read_bytes()
    pak = (dist_dir / DEFAULT_PAK).read_bytes()
    verify_payload(manifest, pak)
    payload = f"payload/{DEFAULT_PAK}"
    files = {payload: pak, "manifest.json": manifest, "LICENSE": (ROOT / "LICENSE").read_bytes()}
    files.update({name: (HERE / name).read_bytes() for name in PLAYER_FILES})
    entries = {f"{PKG_DIRNAME}/{name}": data for name, data in sorted(files.items())}

    out_dir.mkdir(parents=True, exist_ok=True)
    zip_path = out_dir / f"{PKG_DIRNAME}.zip"
    sha_path = zip_path.with_suffix(".zip.sha256")
    with tempfile.TemporaryDirectory(dir=out_dir) as tmp:
        archive = Path(tmp) / zip_path.name
        with zipfile.ZipFile(archive, "w") as zf:
            for name, data in entries.items():
                # Fixed timestamps keep the same inputs reproducible across builds.
                zf.writestr(zipfile.ZipInfo(name), data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)

        with zipfile.ZipFile(archive) as zf:
            names = zf.namelist()
            if names != list(entries) or any("\\" in name for name in names):
                raise ValueError("Invalid release ZIP layout")
            actual = {name: zf.read(name) for name in names}
            verify_payload(actual[f"{PKG_DIRNAME}/manifest.json"], actual[f"{PKG_DIRNAME}/{payload}"])
            if actual != entries:
                raise ValueError("Release ZIP readback differs from source files")

        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        checksum = Path(tmp) / sha_path.name
        checksum.write_text(f"{digest}  {zip_path.name}\n", encoding="ascii", newline="\n")
        archive.replace(zip_path)
        checksum.replace(sha_path)
    return {"zip": zip_path, "sha256": sha_path, "digest": digest}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=ROOT / "build" / "releases")
    ap.add_argument("--dist", type=Path, default=ROOT / "build" / "super-dist")
    args = ap.parse_args()
    print(json.dumps(build_release(args.out, args.dist), default=str, indent=2, ensure_ascii=False))
