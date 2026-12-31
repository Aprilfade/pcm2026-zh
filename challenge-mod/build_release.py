"""Package the challenge-mod release zip."""
import hashlib, json, subprocess, sys, zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "build" / "challenge-dist"
OUT = ROOT / "build" / "releases"
VERSION = json.loads((DIST / "manifest.json").read_text(encoding="utf-8"))["version"]
def main():
    OUT.mkdir(parents=True, exist_ok=True)
    name = f"PCM26-Challenge-Native-{VERSION}.zip"
    zp = OUT / name
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for f in ("PCM26Challenge_P.pak", "manifest.json", "challenges.used.json", "README.md", "CHANGELOG.md"):
            src = DIST / f
            if src.exists():
                z.write(src, f"PCM26-Challenge-Native-{VERSION}/{f}")
        for f in ("build_challenge_mod.py", "vm_asm.py", "challenges.json", "build_release.py",
                  "install_challenge.ps1", "uninstall_challenge.ps1", "一键安装.bat", "一键卸载.bat"):
            src = Path(__file__).resolve().parent / f
            if src.exists():
                z.write(src, f"PCM26-Challenge-Native-{VERSION}/src/{f}")
        for f in ("easy.json", "hard.json"):
            src = Path(__file__).resolve().parent / "presets" / f
            if src.exists():
                z.write(src, f"PCM26-Challenge-Native-{VERSION}/presets/{f}")
    sha = hashlib.sha256(zp.read_bytes()).hexdigest()
    (OUT / (name + ".sha256")).write_text(sha + "  " + name, encoding="utf-8")
    print(json.dumps({"zip": name, "sha256": sha, "bytes": zp.stat().st_size}, indent=1))
if __name__ == "__main__":
    main()
