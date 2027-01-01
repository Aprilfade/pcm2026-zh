"""challenge 模块：把 challenge-mod（经理模式赛季挑战 v2.0.0）接入超级 Mod 框架。

复用原构建器的配置、扫描和奖励判定。模块负责月度流程与 CUSTOMNEWS 正文，
数据库写入交给 services，重放和返回交给框架的钩子链。
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

from .. import services, vm_asm as vm
from ..core import Module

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


_COUNTERS = {
    "budget_ge": "K_BUDG", "points_ge": "K_POINTS", "rank_le": "K_RANK",
    "stage_wins_ge": "K_WINS", "gc_leads_ge": "K_LEADS", "stage_podiums_ge": "K_PODS",
    "rider_stage_wins_ge": "K_WINS_R", "rider_stage_podiums_ge": "K_PODS_R",
    "gc_leader_days_ge": "K_GLDS",
}


def _tier_mark(a, ctx, index, challenge):
    # Every branch must leave exactly one string for cat_list.
    cid = challenge["id"]
    flag = ctx.g(f"KOK{index}")
    end = a.ulabel("mark_end")
    labels = [a.ulabel("mark") for _ in challenge["tiers"]]
    for tier, label in enumerate(labels):
        vm.if_eq(a, flag, tier, label)
    a.string(ctx.s[f"ok_{cid}_{len(labels)}"])
    a.jmp_label(end)
    for tier in reversed(range(len(labels))):
        a.label(labels[tier])
        a.string(ctx.s[f"ok_{cid}_{tier}" if tier else f"no_{cid}"])
        a.jmp_label(end)
    a.label(end)


def _message(a, ctx, progress):
    def text(name):
        return lambda x: x.string(ctx.s[name])

    def number(name):
        return lambda x: (ctx.g(name)(x), x.call(vm.EXT_ITOA, 1))

    items = ([text("phead"), number("K_YEAR")] if progress else
             [text("head"), number("K_TOTAL"), text("tail")])
    for i, ch in enumerate(ctx.cfg["challenges"]):
        if progress or i:
            items.append(text("nl"))
        items.extend((text("l_" + ch["id"]), number(_COUNTERS[ch["type"]])))
        if not progress:
            items.append(lambda x, i=i, ch=ch: _tier_mark(x, ctx, i, ch))
    vm.cat_list(a, items)


def _dashboard(a, m, ctx):
    info, keys, get = ctx.info, ctx.k, ctx.g
    end, progress = a.ulabel("done"), a.ulabel("progress")
    types = {ch["type"] for ch in ctx.cfg["challenges"]}

    def load_team():
        vm.env_set_int(a, keys["K_TEAM"], lambda x: vm.ji(x, info, m.COL_USER_TEAM, lambda y: y.imm(1)))
        vm.if_lt(a, get("K_TEAM"), lambda x: x.imm(1), end)

    def check_year(sentinel):
        services.sentinel_find(a, info, keys["K_ROW"], ctx.s[sentinel], keys["K_SENT"])
        services.sentinel_skip_current(a, info, keys["K_SENT"], get("K_YEAR"), end)

    def scan():
        for key in ("K_RANK", "K_POINTS"):
            vm.env_set_int(a, keys[key], lambda x: x.imm(0))
        if types & {"points_ge", "rank_le"}:
            m.emit_ranking_scan(a, ctx)
        if types & m.RESULT_CHALLENGE_TYPES:
            m.emit_result_counters(a, ctx)
        vm.env_set_int(a, keys["K_BUDG"], lambda x: vm.ji(x, info, services.COL_TEAM_BUDGET, get("K_TEAM")))

    def notify(x, *, progress):
        services.news_row(x, info, keys["K_NEWS"], lambda y: y.imm(m.LOC_NOTICE),
                          lambda y: y.imm(m.LOC_CUSTOM_BODY))
        services.news_tag(x, info, get("K_NEWS"), ctx.s["cust"],
                          lambda y: _message(y, ctx, progress), tag_sid=keys["K_TMP"])

    def finish_settlement(x):
        services.sentinel_write(x, info, ctx.s["sentinel"], get("K_YEAR"), keys["K_SENT"])
        notify(x, progress=False)

    vm.env_set_int(a, keys["K_MONTH"], lambda x: x.call(m.EXT_CURRENT_MONTH, 0))
    vm.if_eq(a, get("K_MONTH"), ctx.cfg.get("progress_month", 6), progress)
    vm.if_ne(a, get("K_MONTH"), ctx.cfg["settle_month"], end)
    vm.env_set_int(a, keys["K_YEAR"], lambda x: x.call(m.EXT_CURRENT_YEAR, 0))
    load_team()
    check_year("sentinel")
    scan()
    vm.env_set_int(a, keys["K_TOTAL"], lambda x: x.imm(0))
    m.emit_challenge_eval(a, ctx)
    vm.env_set_int(a, keys["K_NEW"], lambda x: (get("K_BUDG")(x), get("K_TOTAL")(x), x.add()))
    floor_ok = a.ulabel("floor_ok")
    vm.if_ge(a, get("K_NEW"), lambda x: x.imm(0), floor_ok)
    vm.env_set_int(a, keys["K_NEW"], lambda x: x.imm(0))
    a.label(floor_ok)
    services.budget_set(a, info, get("K_TEAM"), get("K_NEW"), before_sync=finish_settlement)
    a.jmp_label(end)

    # Progress checks the sentinel before the team and never changes the budget.
    a.label(progress)
    vm.env_set_int(a, keys["K_YEAR"], lambda x: x.call(m.EXT_CURRENT_YEAR, 0))
    check_year("psentinel")
    load_team()
    scan()
    notify(a, progress=True)
    services.sentinel_write(a, info, ctx.s["psentinel"], get("K_YEAR"), keys["K_SENT"])
    services.db_sync(a)
    a.label(end)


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

        actx = m.Ctx(ctx.info, keys, strs, cfg)
        for key, text in m.custom_strings(actx).items():
            ctx.set_text(strs[key], text)

        blk = ctx.block("on_dashboard")
        _dashboard(blk, m, actx)
        site = ctx.hook_site(m.HOOK_OFF, m.HOOK_BYTES)
        ctx.handler(site, blk)
