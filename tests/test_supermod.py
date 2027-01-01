"""超级 Mod 融合框架：资源分配、钩子链、冲突检测、确定性装配、challenge 模块等价性。"""
import hashlib
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from supermod.core import (BuildError, ChkImage, Context, EXPECTED_CHK_SHA256, Module,
                           clean_env_pool_all)
from supermod import vm_asm as vm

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

    def test_challenge_nego_same_package_and_disjoint_pool(self):
        from supermod.modules.challenge import ChallengeModule
        from supermod.modules.nego import NegoModule

        ctx = self._build_modules([ChallengeModule(), NegoModule()])
        with tempfile.TemporaryDirectory() as tmp:
            meta = ctx.assemble(Path(tmp), version="test")

        modules = {item["id"]: item for item in meta["modules"]}
        self.assertEqual(set(modules), {"challenge", "nego"})
        challenge_n = 78 + 5 * len(ChallengeModule().cfg["challenges"])
        pool = clean_env_pool_all(self.image.info)
        self.assertEqual(modules["challenge"]["sids"], pool[:challenge_n])
        self.assertEqual(modules["nego"]["sids"], pool[challenge_n:challenge_n + 80])
        self.assertTrue(set(modules["challenge"]["sids"]).isdisjoint(modules["nego"]["sids"]))

        self.assertEqual(len(meta["hooks"]), 5)
        self.assertEqual(meta["hooks"]["0x3330f8"]["chain"], ["challenge/on_dashboard"])
        self.assertIsNotNone(meta["hooks"]["0x3330f8"]["trampoline"])
        for off, name in (("0x427ca4", "start"), ("0x427e24", "dial"),
                          ("0x4278fe", "combo"), ("0x1f9699", "on_load")):
            hook = meta["hooks"][off]
            self.assertEqual(hook["kind"], "replace")
            self.assertEqual(hook["chain"], [f"nego/{name}"])
            self.assertIsNone(hook["trampoline"])

        self.assertEqual([p["offset"] for p in meta["patches"]],
                         ["0x425d28", "0x426975", "0x4277b3", "0x4279c2", "0x4279d2"])
        self.assertEqual(meta["patches"][-1]["length"], 0x427A32 - 0x4279D2)
        self.assertEqual(meta["patches"][-1]["target"], "nego/layoff")
        self.assertEqual(meta["patches"][-1]["pad"], "0x1")

    def test_challenge_nego_build_is_deterministic(self):
        from supermod.modules.challenge import ChallengeModule
        from supermod.modules.nego import NegoModule

        results = []
        for _ in range(2):
            ctx = self._build_modules([ChallengeModule(), NegoModule()])
            with tempfile.TemporaryDirectory() as tmp:
                out = Path(tmp)
                meta = ctx.assemble(out, version="test")
                results.append((meta["pak_sha256"], (out / "manifest.json").read_bytes()))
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
        import importlib.util
        sys.path.insert(0, str(ROOT / "challenge-mod"))
        spec = importlib.util.spec_from_file_location("bcm_ref", ROOT / "challenge-mod" / "build_challenge_mod.py")
        bcm = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bcm)

        from supermod.modules.challenge import ChallengeModule
        module = ChallengeModule()
        ctx = self._ctx()
        ctx.begin(module)
        module.build(ctx)
        ctx.end()
        with tempfile.TemporaryDirectory() as tmp:
            meta = ctx.assemble(Path(tmp), version=module.version)
            # 原独立构建器的块（含尾部重放+返回）
            ref_ctx = bcm.make_context(vm.ChkInfo(self.raw), module.cfg)
            ref_block = bytes(bcm.build_on_dashboard(ref_ctx).finish(vm.CODE_LEN))
            mine = meta["blocks"]["challenge/on_dashboard"]
            self.assertEqual(int(mine["base"], 16), vm.CODE_LEN)
            chk = (Path(tmp) / "pcm_cxe_chk.modified.bin").read_bytes()
            body = chk[vm.CODE_BASE + int(mine["base"], 16):
                       vm.CODE_BASE + int(mine["base"], 16) + mine["size"]]
            tail = bytes.fromhex(bcm.HOOK_BYTES) + bytes([0x14]) + struct.pack("<I", bcm.HOOK_CONTINUE)
            self.assertEqual(ref_block[-len(tail):], tail)
            self.assertEqual(body[:-5], ref_block[:-len(tail)])
            # 蹦床正好是原尾部那 10 字节
            tr = meta["trampolines"]["@trampoline/3330f8"]
            self.assertEqual(chk[vm.CODE_BASE + int(tr["base"], 16):
                                 vm.CODE_BASE + int(tr["base"], 16) + 10], tail)
            # 字符串槽与键：和原构建器选到的池位完全一致
            pool = clean_env_pool_all(self.image.info)
            self.assertEqual(meta["modules"][0]["sids"], pool[:78 + 5 * len(module.cfg["challenges"])])
            self.assertEqual(meta["modules"][0]["version"], bcm.VERSION)


if __name__ == "__main__":
    unittest.main()
