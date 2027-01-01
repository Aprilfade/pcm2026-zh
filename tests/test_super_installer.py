"""Windows end-to-end tests for the packaged Super Mod installer."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import time
import unittest
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RELEASE = ROOT / "build" / "releases" / "PCM26-Super-Mod-v0.1.0.zip"
PACKAGE = "PCM26-Super-Mod-v0.1.0"


@unittest.skipUnless(os.name == "nt", "Windows PowerShell required")
class SuperInstallerE2ETests(unittest.TestCase):
    """Exercise the real release scripts against an isolated fake Steam tree."""

    def setUp(self):
        if not RELEASE.is_file():
            self.skipTest(f"release ZIP not found: {RELEASE}")
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "PCM 中文测试" / "Steam"
        self.root.mkdir(parents=True)
        self.release_dir = self.root / "发布 包"
        self.release_dir.mkdir()
        with zipfile.ZipFile(RELEASE) as archive:
            archive.extractall(self.release_dir)
        self.player = self.release_dir / PACKAGE
        self.state = self.player / "install_state.json"

        steamapps = self.root / "steamapps"
        self.game = steamapps / "common" / "Pro Cycling Manager 2026"
        self.mods = self.game / "PCM" / "Content" / "Paks" / "~mods"
        self.mods.mkdir(parents=True)
        (self.game / "PCM.exe").write_bytes(b"fake PCM executable")
        (steamapps / "appmanifest_3936530.acf").write_text(
            '"AppState"\n{\n\t"buildid"\t"27476508"\n}\n',
            encoding="ascii",
        )
        self.originals = {
            "PCMAssets_P.pak": b"original assets pak",
            "PCM26Nego_P.pak": b"original nego pak",
            "PCM26Challenge_P.pak": b"original challenge pak",
        }
        for name, data in self.originals.items():
            (self.mods / name).write_bytes(data)

        manifest = json.loads((self.player / "manifest.json").read_text("utf-8-sig"))
        self.payload = self.player / "payload" / manifest["pak_name"]
        self.payload_bytes = self.payload.read_bytes()
        self.payload_sha = hashlib.sha256(self.payload_bytes).hexdigest()
        self.assertEqual(manifest["pak_sha256"], self.payload_sha)

    def tearDown(self):
        self.temp.cleanup()

    def run_script(self, script: str, *, success: bool = True):
        proc = subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(self.player / script),
                "-GamePath",
                str(self.game),
            ],
            capture_output=True,
            timeout=30,
        )
        output = (proc.stdout + proc.stderr).decode("utf-8", errors="replace")
        self.assertEqual(proc.returncode == 0, success, output)
        return output

    def test_install_uninstall_restores_real_release_state(self):
        self.run_script("install_super.ps1")

        installed = self.mods / "PCM26Super_P.pak"
        self.assertEqual(installed.read_bytes(), self.payload_bytes)
        self.assertTrue(self.state.is_file())
        state = json.loads(self.state.read_text("utf-8-sig"))
        self.assertEqual(state["game_path"], str(self.game.resolve()))
        self.assertEqual(state["pak_name"], "PCM26Super_P.pak")
        self.assertEqual(state["pak_sha256"], self.payload_sha)
        self.assertEqual(
            {item["name"] for item in state["backups"]},
            {"PCM26Nego_P.pak", "PCM26Challenge_P.pak"},
        )
        backup_dir = self.player / "backup" / state["backup_id"]
        self.assertEqual(
            {path.name: path.read_bytes() for path in backup_dir.iterdir()},
            {
                "PCM26Nego_P.pak": self.originals["PCM26Nego_P.pak"],
                "PCM26Challenge_P.pak": self.originals["PCM26Challenge_P.pak"],
            },
        )
        self.assertFalse((self.mods / "PCM26Nego_P.pak").exists())
        self.assertFalse((self.mods / "PCM26Challenge_P.pak").exists())
        self.assertEqual((self.mods / "PCMAssets_P.pak").read_bytes(), self.originals["PCMAssets_P.pak"])

        self.run_script("uninstall_super.ps1")
        self.assertFalse(installed.exists())
        self.assertFalse(self.state.exists())
        self.assertEqual(
            {path.name: path.read_bytes() for path in self.mods.iterdir()},
            self.originals,
        )

    def test_buildid_mismatch_rejects_without_touching_mods(self):
        acf = self.game.parent.parent / "appmanifest_3936530.acf"
        acf.write_text('"buildid" "12345678"', encoding="ascii")

        self.run_script("install_super.ps1", success=False)
        self.assertFalse(self.state.exists())
        self.assertEqual(
            {path.name: path.read_bytes() for path in self.mods.iterdir()},
            self.originals,
        )

    def test_payload_hash_mismatch_rejects_without_touching_mods(self):
        self.payload.write_bytes(b"tampered release payload")

        self.run_script("install_super.ps1", success=False)
        self.assertFalse(self.state.exists())
        self.assertEqual(
            {path.name: path.read_bytes() for path in self.mods.iterdir()},
            self.originals,
        )

    def test_running_pcm_rejects_install(self):
        fake_pcm = Path(self.temp.name) / "PCM.exe"
        shutil.copy2(
            Path(os.environ["WINDIR"]) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe",
            fake_pcm,
        )
        process = subprocess.Popen(
            [str(fake_pcm), "-NoProfile", "-Command", "Start-Sleep -Seconds 30"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0),
        )
        try:
            time.sleep(0.5)
            self.run_script("install_super.ps1", success=False)
            self.assertFalse(self.state.exists())
            self.assertEqual(
                {path.name: path.read_bytes() for path in self.mods.iterdir()},
                self.originals,
            )
        finally:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)

    def test_mismatched_same_name_pak_is_not_deleted(self):
        fake = self.mods / "PCM26Super_P.pak"
        fake.write_bytes(b"unrelated file using the mod name")

        self.run_script("install_super.ps1", success=False)
        self.assertEqual(fake.read_bytes(), b"unrelated file using the mod name")
        self.assertFalse(self.state.exists())

        self.run_script("uninstall_super.ps1", success=False)
        self.assertEqual(fake.read_bytes(), b"unrelated file using the mod name")


if __name__ == "__main__":
    unittest.main()
