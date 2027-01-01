"""超级 Mod 融合框架：资源分配、钩子链、冲突检测、确定性装配、challenge 模块等价性。"""
import ast
import codecs
import hashlib
import json
import os
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from supermod.core import (BuildError, ChkImage, Context, EXPECTED_CHK_SHA256, Module,
                           clean_env_pool_all)
from supermod import build_release, services, vm_asm as vm
from supermod.modules.challenge import ChallengeModule
from supermod.modules.nego import NegoModule

CHK_PATH = ROOT / "build" / "pcm_cxe_chk.bin"
HOOK = 0x3330F8
HOOK_BYTES = "4aaf380000"


class _Dummy(Module):
    id = "demo"


def _tiny_block(ctx, name):
    """一个栈平衡的最小处理器：读一个 env 键再弹掉。"""
    key = ctx.alloc_pool(1)[0]
    a = ctx.block(name)
    vm.env_get_int(a, key)
    a.pop()
    return a


class ReleaseTests(unittest.TestCase):
    package = "PCM26-Super-Mod-v0.1.0"
    pak = "PCM26Super_P.pak"

    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.dist = self.root / "dist"
        self.dist.mkdir()
        self.out = self.root / "发布 目录"
        self.data = b"synthetic supermod pak"
        (self.dist / self.pak).write_bytes(self.data)
        self.meta = dict(version="0.1.0", framework="supermod", supported_steam_buildid="27476508",
                         pak_name=self.pak, pak_sha256=hashlib.sha256(self.data).hexdigest(),
                         modules=[{"id": "challenge"}, {"id": "nego"}])
        (self.dist / "manifest.json").write_text(json.dumps(self.meta), encoding="utf8")

    def test_zip_layout_and_checksums(self):
        (self.dist / "pcm_cxe_chk.modified.bin").write_bytes(b"not for distribution")
        result = build_release.build_release(self.out, self.dist)
        archive = self.out / f"{self.package}.zip"
        self.assertEqual(result["zip"], archive)
        self.assertEqual(result["sha256"], self.out / f"{self.package}.zip.sha256")
        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        self.assertEqual(result["sha256"].read_text("ascii"), f"{digest}  {archive.name}\n")
        files = {"manifest.json": self.dist / "manifest.json", f"payload/{self.pak}": self.dist / self.pak,
                 "LICENSE": ROOT / "LICENSE"}
        for name in ("README.md", "install_super.ps1", "uninstall_super.ps1", "一键安装.bat", "一键卸载.bat"):
            files[name] = ROOT / "supermod" / name
        with zipfile.ZipFile(archive) as zf:
            self.assertCountEqual(zf.namelist(), [f"{self.package}/{name}" for name in files])
            self.assertFalse(any("\\" in name for name in zf.namelist()))
            for name, source in files.items():
                self.assertEqual(zf.read(f"{self.package}/{name}"), source.read_bytes(), name)
            manifest = json.loads(zf.read(f"{self.package}/manifest.json"))
            payload = zf.read(f"{self.package}/payload/{self.pak}")
            self.assertEqual(hashlib.sha256(payload).hexdigest(), manifest["pak_sha256"])
        self.assertEqual(build_release.build_release(self.out, self.dist)["digest"], digest)

    def test_release_rejects_bad_payload_and_single_module(self):
        for change in ({"pak_sha256": "0" * 64}, {"modules": [{"id": "nego"}]},
                       {"supported_steam_buildid": "0"}, {"pak_name": "other.pak"}, {"version": "0.2.0"}):
            with self.subTest(change=change):
                (self.dist / "manifest.json").write_text(json.dumps(self.meta | change), encoding="utf8")
                with self.assertRaises(SystemExit):
                    build_release.build_release(self.out, self.dist)
                self.assertFalse(list(self.out.glob("*.zip*")))

    def test_player_script_encodings(self):
        for action, name in (("install", "一键安装.bat"), ("uninstall", "一键卸载.bat")):
            script = f"{action}_super.ps1"
            raw = (ROOT / "supermod" / script).read_bytes()
            self.assertTrue(raw.startswith(codecs.BOM_UTF8), script)
            self.assertTrue(raw.decode("utf-8-sig").startswith("[CmdletBinding()]"))
            bat = (ROOT / "supermod" / name).read_bytes().decode("ascii")
            self.assertIn(f'-File "%~dp0{script}"', bat)

    def _prepare_install(self):
        with zipfile.ZipFile(build_release.build_release(self.out, self.dist)["zip"]) as zf:
            zf.extractall(self.out)
        self.player = self.out / self.package
        self.state = self.player / "install_state.json"
        steamapps = self.root / "测试 库" / "steamapps"
        self.game = steamapps / "common" / "Pro Cycling Manager 2026"
        self.mods = self.game / "PCM/Content/Paks/~mods"
        self.mods.mkdir(parents=True)
        self.acf = steamapps / "appmanifest_3936530.acf"
        self.acf.write_text('"buildid"  "27476508"', encoding="ascii")

    def _run_script(self, action, *, success=True):
        proc = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                               "-File", str(self.player / f"{action}_super.ps1"), "-GamePath", str(self.game)],
                              capture_output=True, timeout=30)
        self.assertEqual(proc.returncode == 0, success, proc.stdout + proc.stderr)

    @unittest.skipUnless(os.name == "nt", "Windows PowerShell required")
    def test_install_reinstall_restore_and_hash_guards(self):
        self._prepare_install()
        originals = {"PCM26Nego_P.pak": b"nego", "PCM26Challenge_P.pak": b"challenge", "other.pak": b"keep"}
        for name, data in originals.items():
            (self.mods / name).write_bytes(data)
        self._run_script("install")
        state = json.loads(self.state.read_text("utf-8-sig"))
        self.assertEqual(state["pak_sha256"], self.meta["pak_sha256"])
        self._run_script("install")
        self.assertEqual(json.loads(self.state.read_text("utf-8-sig")), state)
        self.assertEqual({p.name: p.read_bytes() for p in self.mods.iterdir()},
                         {self.pak: self.data, "other.pak": b"keep"})
        installed = self.mods / self.pak
        installed.write_bytes(b"replaced")
        self._run_script("uninstall", success=False)
        self.assertEqual(installed.read_bytes(), b"replaced")
        installed.write_bytes(self.data)
        backup = self.player / "backup" / state["backup_id"] / "PCM26Nego_P.pak"
        backup.write_bytes(b"corrupt")
        self._run_script("uninstall", success=False)
        self.assertEqual(installed.read_bytes(), self.data)
        backup.write_bytes(b"nego")
        occupied = self.mods / "PCM26Challenge_P.pak"
        occupied.write_bytes(b"new version")
        self._run_script("uninstall", success=False)
        self.assertEqual(occupied.read_bytes(), b"new version")
        self.assertEqual(installed.read_bytes(), self.data)
        occupied.unlink()
        self._run_script("uninstall")
        self.assertFalse(self.state.exists())
        self.assertEqual({p.name: p.read_bytes() for p in self.mods.iterdir()}, originals)

    @unittest.skipUnless(os.name == "nt", "Windows PowerShell required")
    def test_install_preflight_and_clean_uninstall(self):
        self._prepare_install()
        self.acf.write_text('"buildid" "123"', encoding="ascii")
        self._run_script("install", success=False)
        self.acf.write_text('"buildid" "27476508"', encoding="ascii")
        payload = self.player / "payload" / self.pak
        payload.write_bytes(b"bad")
        self._run_script("install", success=False)
        self.assertFalse(self.state.exists())
        self.assertEqual(list(self.mods.iterdir()), [])
        payload.write_bytes(self.data)
        self._run_script("install")
        self._run_script("uninstall")
        self.assertEqual(list(self.mods.iterdir()), [])


class ServiceTests(unittest.TestCase):
    """Execute isolated snippets without a local Chk or career data."""

    def setUp(self):
        if __package__:
            from .test_challenge_vm import MockVM, load_mock_db
        else:
            from test_challenge_vm import MockVM, load_mock_db

        self.info = SimpleNamespace(global_count=0, get_string=lambda sid: f"s{sid}",
                                    col_global=lambda col: None)
        self.db = load_mock_db(None)
        self.db["GAM_procyclist_data"]["idcol"] = None  # MockVM assigns one-based IDs
        self.machine = MockVM(b"", 0, self.db, self.info, month=7, year=2026)

    def _run(self, emit, *args, **kwargs):
        a = vm.Asm()
        emit(a, self.info, *args, **kwargs)
        a.jmp(vm.CODE_LEN)
        self.machine.code = a.finish(0)
        arity = {50: 1, 52: 1, 177: 1, 205: 3, 218: 2, 236: 3, 239: 3,
                 246: 4, 248: 4, 519: 2, 520: 1, 1234: 0}
        for _, insn in vm.decode_linear(self.machine.code):
            if insn[0] == 0x0F:
                ext, argc = struct.unpack_from("<IH", insn, 1)
                self.assertEqual(argc, arity[ext], f"EXT {ext}")

        marker = object()
        self.machine.stack = [marker]
        with patch.object(self.machine, "_ext", wraps=self.machine._ext) as calls:
            self.machine.run(max_steps=500, stop_at=vm.CODE_LEN)
        self.assertEqual(self.machine.stack, [marker])
        return [(ext, values) for (ext, values), _ in calls.call_args_list
                if ext not in (50, 52, 519, 520)]

    def test_news_row(self):
        self.db["DYN_news"]["rows"].append({})
        args = (11, lambda a: a.imm(101), lambda a: a.imm(202))
        calls = self._run(services.news_row, *args)
        self.assertEqual(self.machine.env["s11"], "2")
        self.assertEqual(calls, [
            (205, ["DB", 0x17FF, 1]),
            (218, ["DB", 0x170B]), (246, [1, 1, 2, 101]),
            (218, ["DB", 0x170C]), (246, [1, 1, 2, 202]),
            (218, ["DB", 0x1703]), (246, [1, 1, 2, 6]),
            (218, ["DB", 0x1705]), (1234, []), (246, [1, 1, 2, 20260701]),
        ])
        self._run(services.news_row, *args, news_type=9)
        self.assertEqual(self.db["DYN_news"]["rows"][-1]["fkIDnews_type"], 9)

    def test_news_tag(self):
        args = (lambda a: a.imm(42), 12, lambda a: a.string(13))
        self.assertEqual(self._run(services.news_tag, *args, bit=3), [
            (205, ["DB", 0x18FF, 1]),
            (218, ["DB", 0x1801]), (246, [1, 1, 1, 42]),
            (218, ["DB", 0x1802]), (248, [1, 1, 1, "s12"]),
            (218, ["DB", 0x1803]), (248, [1, 1, 1, "s13"]),
            (218, ["DB", 0x1804]), (246, [1, 1, 1, 3]),
        ])
        self._run(services.news_tag, *args, tag_sid=14)
        self.assertEqual(self.machine.env["s14"], "2")
        self.assertEqual(self.db["DYN_news_tag"]["rows"][-1]["bit"], 0)

    def test_sentinel_create_then_reuse(self):
        rows = self.db["GAM_procyclist_data"]["rows"]
        rows.append({"CONSTANT": "other", "value": 1})
        self.assertEqual(self._run(services.sentinel_find, 21, 22, 23), [
            (218, ["DB", 0xCB01]), (236, [1, 1, "s22"]),
        ])
        self.assertEqual(self.machine.env, {"s21": "0", "s23": "0"})
        self.assertEqual(self._run(services.sentinel_write, 22, lambda a: a.imm(2026), 23), [
            (205, ["DB", 0xCBFF, 1]),
            (218, ["DB", 0xCB01]), (248, [1, 1, 2, "s22"]),
            (218, ["DB", 0xCB02]), (246, [1, 1, 2, 2026]),
        ])
        self.assertEqual(self.machine.env["s23"], "2")
        self.machine.env.clear()
        self._run(services.sentinel_find, 21, 22, 23)
        self.assertEqual(self.machine.env, {"s21": "2", "s23": "2"})
        self.assertEqual(self._run(services.sentinel_write, 22, lambda a: a.imm(2027), 23), [
            (218, ["DB", 0xCB02]), (246, [1, 1, 2, 2027]),
        ])
        self.assertEqual(rows, [{"CONSTANT": "other", "value": 1}, {"CONSTANT": "s22", "value": 2027}])

    def test_sentinel_skip_current(self):
        def guarded(a, info, year):
            done = a.ulabel("done")
            services.sentinel_skip_current(a, info, 23, lambda x: x.imm(year), done)
            services.db_sync(a)
            a.label(done)

        self.assertEqual(self._run(guarded, 2026), [(177, ["DB"])])
        self.machine.env["s23"] = "1"
        self.db["GAM_procyclist_data"]["rows"].append({"value": 2026})
        read = [(218, ["DB", 0xCB02]), (239, [1, 1, 1])]
        self.assertEqual(self._run(guarded, 2026), read)
        self.assertEqual(self._run(guarded, 2027), read + [(177, ["DB"])])

    def test_budget_set_and_sync(self):
        self.db["DYN_team"]["rows"].append({"IDteam": 41})
        calls = self._run(services.budget_set, lambda a: a.imm(41), lambda a: a.imm(7654))
        self.assertEqual(calls, [
            (218, ["DB", 0x2C36]), (246, [1, 1, 41, 7654]), (177, ["DB"]),
        ])

    def test_modules_do_not_redeclare_service_ids(self):
        reserved = {0x17FF, 0x170B, 0x170C, 0x1703, 0x1705, 0x18FF, 0x1801, 0x1802,
                    0x1803, 0x1804, 0xCBFF, 0xCB01, 0xCB02, 0x2C36}
        for path in (ROOT / "supermod" / "modules").rglob("*.py"):
            for node in ast.walk(ast.parse(path.read_text("utf8"))):
                if isinstance(node, ast.Constant) and isinstance(node.value, int):
                    self.assertNotIn(node.value, reserved, f"{path.name}:{node.lineno}: use services")


@unittest.skipUnless(CHK_PATH.exists(), "needs local pcm_cxe_chk.bin")
class SuperModTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = CHK_PATH.read_bytes()
        cls.image = ChkImage(cls.raw)

    def _ctx(self):
        return Context(self.image)

    def test_vm_asm_copies_identical(self):
        base = (ROOT / "supermod" / "vm_asm.py").read_text("utf8").replace("\r\n", "\n")
        for other in ("challenge-mod", "nego-mod"):
            text = (ROOT / other / "vm_asm.py").read_text("utf8").replace("\r\n", "\n")
            self.assertEqual(text, base, other)

    def test_pool_matches_vm_asm(self):
        pool = clean_env_pool_all(self.image.info)
        self.assertGreater(len(pool), 1000)
        self.assertEqual(pool[:128], self.image.info.clean_env_pool(128))

    def test_two_modules_chain_on_same_hook(self):
        class A(Module):
            id = "demo_a"

            def build(self, ctx):
                site = ctx.hook_site(HOOK, HOOK_BYTES)
                ctx.handler(site, _tiny_block(ctx, "h1"))

        class B(Module):
            id = "demo_b"

            def build(self, ctx):
                site = ctx.hook_site(HOOK, HOOK_BYTES)
                ctx.handler(site, _tiny_block(ctx, "h1"))

        ctx = self._ctx()
        for m in sorted([B(), A()], key=lambda x: x.id):
            ctx.begin(m)
            m.build(ctx)
            ctx.end()
        with tempfile.TemporaryDirectory() as tmp:
            meta = ctx.assemble(Path(tmp), version="test")
            hook = meta["hooks"][hex(HOOK)]
            self.assertEqual(hook["chain"], ["demo_a/h1", "demo_b/h1"])
            chk = (Path(tmp) / "pcm_cxe_chk.modified.bin").read_bytes()
            code_base = vm.CODE_BASE
            # 钩子：jmp 第一环
            site_bytes = chk[code_base + HOOK:code_base + HOOK + 5]
            self.assertEqual(site_bytes[0], 0x14)
            self.assertEqual(struct.unpack_from("<I", site_bytes, 1)[0],
                             int(meta["blocks"]["demo_a/h1"]["base"], 16))
            # 第一环尾：jmp 第二环；第二环尾：jmp 蹦床；蹦床：原指令 + jmp 回 0x3330FD
            a_base = int(meta["blocks"]["demo_a/h1"]["base"], 16)
            b_base = int(meta["blocks"]["demo_b/h1"]["base"], 16)
            tr_base = int(meta["trampolines"]["@trampoline/3330f8"]["base"], 16)
            end_a = a_base + meta["blocks"]["demo_a/h1"]["size"] - 5
            self.assertEqual(chk[code_base + end_a], 0x14)
            self.assertEqual(struct.unpack_from("<I", chk, code_base + end_a + 1)[0], b_base)
            end_b = b_base + meta["blocks"]["demo_b/h1"]["size"] - 5
            self.assertEqual(chk[code_base + end_b], 0x14)
            self.assertEqual(struct.unpack_from("<I", chk, code_base + end_b + 1)[0], tr_base)
            tr = chk[code_base + tr_base:code_base + tr_base + 10]
            self.assertEqual(tr[:5], bytes.fromhex(HOOK_BYTES))
            self.assertEqual(tr[5], 0x14)
            self.assertEqual(struct.unpack_from("<I", tr, 6)[0], HOOK + 5)
            # 资源池切片互不重叠且连续
            mods = {m["id"]: m for m in meta["modules"]}
            self.assertEqual(mods["demo_a"]["sids"], clean_env_pool_all(self.image.info)[:1])
            self.assertEqual(mods["demo_b"]["sids"], clean_env_pool_all(self.image.info)[1:2])

    def test_replace_hook_single_owner(self):
        class T(Module):
            id = "demo_take"

            def build(self, ctx):
                site = ctx.hook_site(0x427CA4, "4899010000", kind="replace")
                a = ctx.block("entry")
                a.jmp(0x427CA9)  # 处理器自己决定去向，框架不补链尾
                ctx.handler(site, a)

        ctx = self._ctx()
        m = T()
        ctx.begin(m)
        m.build(ctx)
        ctx.end()
        with tempfile.TemporaryDirectory() as tmp:
            meta = ctx.assemble(Path(tmp), version="test")
            hook = meta["hooks"]["0x427ca4"]
            self.assertEqual(hook["kind"], "replace")
            self.assertIsNone(hook["trampoline"])
            self.assertEqual([k for k in meta["trampolines"]], [])
            chk = (Path(tmp) / "pcm_cxe_chk.modified.bin").read_bytes()
            off = vm.CODE_BASE + 0x427CA4
            self.assertEqual(chk[off], 0x14)
            self.assertEqual(struct.unpack_from("<I", chk, off + 1)[0],
                             int(meta["blocks"]["demo_take/entry"]["base"], 16))

    def test_adopt_external_asm_for_replace_does_not_add_tail(self):
        class T(Module):
            id = "demo_adopt"

            def build(self, ctx):
                site = ctx.hook_site(0x427CA4, "4899010000", kind="replace")
                a = vm.Asm()
                a.jmp(0x427CA9)
                ctx.adopt("entry", a)
                ctx.handler(site, a)

        ctx = self._ctx()
        m = T()
        ctx.begin(m)
        m.build(ctx)
        ctx.end()
        with tempfile.TemporaryDirectory() as tmp:
            meta = ctx.assemble(Path(tmp), version="test")
            # The adopted block is emitted exactly as built. A replace hook
            # must not receive the five-byte wrap-chain marker.
            self.assertEqual(meta["blocks"]["demo_adopt/entry"]["size"], 5)
            self.assertEqual(meta["hooks"]["0x427ca4"]["trampoline"], None)

    def _build_modules(self, modules):
        ctx = self._ctx()
        for module in sorted(modules, key=lambda item: item.id):
            ctx.begin(module)
            module.build(ctx)
            ctx.end()
        return ctx

    @contextmanager
    def _building_second(self, first, second):
        """Inject a conflicting request while the second real module still owns the context."""
        ctx = self._build_modules([first])
        ctx.begin(second)
        try:
            second.build(ctx)
            yield ctx
        finally:
            ctx.end()

    def test_challenge_nego_different_hook_expect_rejected(self):
        with self._building_second(ChallengeModule(), NegoModule()) as ctx:
            # Both windows match the original image, but only one can be replayed.
            longer = self.image.window(HOOK, 5 + self.image.row_len[HOOK + 5])
            with self.assertRaisesRegex(BuildError, "0x3330f8.*重复声明"):
                ctx.hook_site(HOOK, longer.hex())

    def test_challenge_nego_second_replace_handler_rejected(self):
        with self._building_second(NegoModule(), ChallengeModule()) as ctx:
            site = ctx.hook_site(0x427CA4, "4899010000", kind="replace")
            block = ctx.block("second_start")
            block.jmp(0x427CA9)
            with self.assertRaisesRegex(BuildError, "0x427ca4.*只能挂一个处理器"):
                ctx.handler(site, block)

    def test_challenge_nego_partial_patch_overlap_rejected(self):
        with self._building_second(ChallengeModule(), NegoModule()) as ctx:
            ctx.patch(HOOK + 4, "00", "01")
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            with self.assertRaisesRegex(BuildError, "代码占用冲突.*hook@3330f8.*patch@3330fc"):
                ctx.assemble(out)
            self.assertEqual(list(out.iterdir()), [])

    def test_challenge_nego_shared_pool_overflow_rejected(self):
        with self._building_second(ChallengeModule(), NegoModule()) as ctx:
            used = sum(len(m["sids"]) for m in ctx.module_meta.values())
            remaining = len(ctx.pool_all) - used
            with self.assertRaisesRegex(BuildError, "资源池不足"):
                ctx.alloc_pool(remaining + 1)
            self.assertEqual(ctx.alloc_pool(remaining), ctx.pool_all[used:])

    def test_challenge_nego_utf8_slot_overflow_rejected(self):
        with self._building_second(ChallengeModule(), NegoModule()) as ctx:
            sid = ctx.module_meta["nego"]["sids"][-1]
            cap = len(ctx.info.get_string(sid).encode("utf8"))
            text = "汉" + "a" * (cap - 3)
            ctx.set_text(sid, text)
            with self.assertRaisesRegex(BuildError, "字符串超长"):
                ctx.set_text(sid, text + "a")
            self.assertEqual(ctx.texts[sid], text)

    def test_challenge_nego_dashboard_calls_shared_emitters(self):
        expected = {"news_row": 2, "news_tag": 2, "sentinel_find": 2,
                    "sentinel_write": 2, "budget_set": 1}
        spies = {name: self.enterContext(patch.object(services, name, wraps=getattr(services, name)))
                 for name in expected}
        ctx = self._build_modules([ChallengeModule(), NegoModule()])
        dashboard = ctx.blocks["challenge/on_dashboard"]
        for name, spy in spies.items():
            calls = [call for call in spy.call_args_list if call.args[0] is dashboard]
            self.assertEqual(len(calls), expected[name], name)

    def _assert_dual_manifest(self, meta, challenge):
        modules = {item["id"]: item for item in meta["modules"]}
        self.assertEqual(set(modules), {"challenge", "nego"})
        challenge_n = 78 + 5 * len(challenge.cfg["challenges"])
        pool = self.image.info.clean_env_pool(challenge_n + 80)
        self.assertEqual(modules["challenge"]["sids"], pool[:challenge_n])
        self.assertEqual(modules["nego"]["sids"], pool[challenge_n:challenge_n + 80])
        self.assertTrue(set(modules["challenge"]["sids"]).isdisjoint(modules["nego"]["sids"]))

        self.assertEqual(set(meta["hooks"]),
                         {"0x1f9699", "0x3330f8", "0x4278fe", "0x427ca4", "0x427e24"})
        self.assertEqual(meta["hooks"]["0x3330f8"]["kind"], "wrap")
        self.assertEqual(meta["hooks"]["0x3330f8"]["chain"], ["challenge/on_dashboard"])
        self.assertIsNotNone(meta["hooks"]["0x3330f8"]["trampoline"])
        for off, name in (("0x427ca4", "start"), ("0x427e24", "dial"),
                          ("0x4278fe", "combo"), ("0x1f9699", "on_load")):
            hook = meta["hooks"][off]
            self.assertEqual(hook["kind"], "replace")
            self.assertEqual(hook["chain"], [f"nego/{name}"])
            self.assertIsNone(hook["trampoline"])

        self.assertEqual([p["module"] for p in meta["patches"]], ["nego"] * 5)
        self.assertEqual([(p["offset"], p["kind"], p.get("new")) for p in meta["patches"]], [
            ("0x425d28", "bytes", "3e"), ("0x426975", "bytes", "3e"),
            ("0x4277b3", "bytes", "3e"), ("0x4279c2", "bytes", "0f"),
            ("0x4279d2", "jump", None),
        ])
        self.assertEqual(meta["patches"][-1]["length"], 0x427A32 - 0x4279D2)
        self.assertEqual(meta["patches"][-1]["target"], "nego/layoff")
        self.assertEqual(meta["patches"][-1]["pad"], "0x1")

    def test_challenge_nego_same_package_and_disjoint_pool(self):
        for preset in ("standard", "easy", "hard"):
            with self.subTest(preset=preset), tempfile.TemporaryDirectory() as tmp:
                challenge, nego = ChallengeModule(preset=preset), NegoModule()
                preset_path = ROOT / "challenge-mod" / "presets" / f"{preset}.json"
                self.assertEqual(challenge.cfg, challenge.m.load_config(preset_path))
                ctx = self._build_modules([challenge, nego])
                out = Path(tmp)
                ctx.assemble(out, version="test")
                meta = json.loads((out / "manifest.json").read_text("utf8"))
                self._assert_dual_manifest(meta, challenge)
                chk = (out / "pcm_cxe_chk.modified.bin").read_bytes()
                self._assert_challenge_equivalence(challenge, meta, chk)
                self._assert_nego_equivalence(nego, meta, chk)

    def test_challenge_nego_build_is_deterministic(self):
        results = []
        for _ in range(2):
            ctx = self._build_modules([ChallengeModule(), NegoModule()])
            with tempfile.TemporaryDirectory() as tmp:
                out = Path(tmp)
                meta = ctx.assemble(out, version="test")
                sha = hashlib.sha256((out / meta["pak_name"]).read_bytes()).hexdigest()
                self.assertEqual(sha, meta["pak_sha256"])
                results.append((sha, (out / "manifest.json").read_bytes()))
        self.assertEqual(results[0], results[1])

    def test_replace_hook_second_owner_rejected(self):
        class T1(Module):
            id = "demo_t1"

            def build(self, ctx):
                site = ctx.hook_site(0x427CA4, "4899010000", kind="replace")
                a = ctx.block("entry")
                a.jmp(0x427CA9)
                ctx.handler(site, a)

        class T2(Module):
            id = "demo_t2"

            def build(self, ctx):
                site = ctx.hook_site(0x427CA4, "4899010000", kind="replace")
                a = ctx.block("entry")
                a.jmp(0x427CA9)
                ctx.handler(site, a)

        ctx = self._ctx()
        m1, m2 = T1(), T2()
        ctx.begin(m1); m1.build(ctx); ctx.end()
        ctx.begin(m2)
        with self.assertRaises(BuildError):
            m2.build(ctx)

    def test_conflicting_patch_rejected(self):
        class M(Module):
            id = "demo_patch"

            def build(self, ctx):
                site = ctx.hook_site(HOOK, HOOK_BYTES)
                ctx.handler(site, _tiny_block(ctx, "h1"))
                ctx.patch(HOOK, HOOK_BYTES, HOOK_BYTES)

        ctx = self._ctx()
        m = M()
        ctx.begin(m)
        m.build(ctx)
        ctx.end()
        with tempfile.TemporaryDirectory() as tmp, self.assertRaises(BuildError):
            ctx.assemble(Path(tmp))

    def test_wrong_expect_and_boundary_rejected(self):
        ctx = self._ctx()
        ctx.begin(_Dummy())
        with self.assertRaises(BuildError):
            ctx.hook_site(HOOK, "0000000000")
        with self.assertRaises(BuildError):
            ctx.hook_site(HOOK + 1, HOOK_BYTES)
        with self.assertRaises(BuildError):
            ctx.hook_site(0x13, "00")

    def test_string_slot_overflow_rejected(self):
        class M(Module):
            id = "demo_str"

            def build(self, ctx):
                sid = ctx.alloc_pool(1)[0]
                ctx.set_text(sid, "短字符串")
                ctx.set_text(sid, "长" * 200)

        ctx = self._ctx()
        m = M()
        ctx.begin(m)
        with self.assertRaises(BuildError):
            m.build(ctx)

    def test_alloc_pool_exhaustion(self):
        ctx = self._ctx()
        ctx.begin(_Dummy())
        total = len(clean_env_pool_all(self.image.info))
        self.assertEqual(len(ctx.alloc_pool(total)), total)
        with self.assertRaises(BuildError):
            ctx.alloc_pool(1)

    def test_deterministic(self):
        class M(Module):
            id = "demo_det"

            def build(self, ctx):
                site = ctx.hook_site(HOOK, HOOK_BYTES)
                ctx.handler(site, _tiny_block(ctx, "h1"))

        shas = []
        for _ in range(2):
            ctx = self._ctx()
            m = M()
            ctx.begin(m)
            m.build(ctx)
            ctx.end()
            with tempfile.TemporaryDirectory() as tmp:
                meta = ctx.assemble(Path(tmp))
                shas.append(meta["pak_sha256"])
        self.assertEqual(shas[0], shas[1])

    def test_challenge_module_equivalence(self):
        """超级 Mod 里 challenge 模块的处理器 = 原独立构建器的块体；链尾蹦床 = 原重放+返回。"""
        module = ChallengeModule()
        ctx = self._build_modules([module])
        with tempfile.TemporaryDirectory() as tmp:
            meta = ctx.assemble(Path(tmp), version=module.version)
            chk = (Path(tmp) / "pcm_cxe_chk.modified.bin").read_bytes()
        self._assert_challenge_equivalence(module, meta, chk)
        pool = clean_env_pool_all(self.image.info)
        self.assertEqual(meta["modules"][0]["sids"], pool[:78 + 5 * len(module.cfg["challenges"])])

    def _assert_challenge_equivalence(self, module, meta, chk):
        bcm = module.m
        self.assertEqual(meta["modules"][0]["version"], bcm.VERSION)
        ref_ctx = bcm.make_context(vm.ChkInfo(self.raw), module.cfg)
        ref_block = bytes(bcm.build_on_dashboard(ref_ctx).finish(vm.CODE_LEN))
        mine = meta["blocks"]["challenge/on_dashboard"]
        self.assertEqual(int(mine["base"], 16), vm.CODE_LEN)
        start = vm.CODE_BASE + vm.CODE_LEN
        body = chk[start:start + mine["size"]]
        # The wrap handler must jump to the relocated replay + return sequence.
        tr = int(meta["trampolines"]["@trampoline/3330f8"]["base"], 16)
        tail = bytes.fromhex(bcm.HOOK_BYTES) + struct.pack("<BI", 0x14, bcm.HOOK_CONTINUE)
        self.assertEqual(ref_block[-len(tail):], tail)
        self.assertEqual(body, ref_block[:-len(tail)] + struct.pack("<BI", 0x14, tr))
        self.assertEqual(chk[vm.CODE_BASE + tr:vm.CODE_BASE + tr + len(tail)], tail)

    def _assert_nego_equivalence(self, module, meta, chk):
        # Only relocate the standalone builder's pool and final block addresses.
        info = vm.ChkInfo(self.raw)
        nego = next(m for m in meta["modules"] if m["id"] == "nego")
        with patch.object(info, "clean_env_pool", return_value=nego["sids"]):
            ref_ctx = module.m.make_context(info)
        blocks = module.m.build_full_blocks(ref_ctx)
        self.assertEqual(set(nego["blocks"]), {f"nego/{name}" for name in blocks})
        for name, block in blocks.items():
            entry = meta["blocks"][f"nego/{name}"]
            base = int(entry["base"], 16)
            start = vm.CODE_BASE + base
            self.assertEqual(chk[start:start + entry["size"]], bytes(block.finish(base)), name)


if __name__ == "__main__":
    unittest.main()
