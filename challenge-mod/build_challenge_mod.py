"""PCM26 经理模式「赛季挑战」原生 VM Mod 构建器（v0.3，配置驱动）。

纯离线构建：读取原版 PCM.cxe Chk（build/pcm_cxe_chk.bin），挂钩经理模式仪表盘
New_Main_Page_Dashboard 入口 0x3330F8，在游戏内直接判定并发放赛季挑战奖金。

机制（全部走原生 DB，无需离线 CLI / 启动器）：
  - 挑战池由 challenge-mod/challenges.json 配置（类型/阈值/奖金/文案），构建期校验；
  - 结算月首次进入仪表盘时按原生数据结算：车队预算 0x2C36、车队世界排名/积分
    DYN_ranking、车队赛段成绩 DYN_result_season_team（0x102FF：0x10205=fkIDteam、
    0x10206=fkIDstage、0x10201=rank_stage、0x10203=rank_race，均由游戏 VM 脚本
    反汇编证实）；
  - 奖金直接写进车队预算；全败扣罚金（合计为 0 时）；
  - 用 GAM_procyclist_data(0xCBFF) 的键值行记录已结算年份，防重复发放；
  - 向游戏收件箱写 DYN_news + DYN_news_tag（$CUSTOMNEWS 中文正文，含逐条挑战数值）。

用法：
  python challenge-mod/build_challenge_mod.py [--config challenges.json]
      [--settle-month N] [--out DIR]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
from pathlib import Path

from vm_asm import (
    Asm, ChkInfo, CODE_BASE, CODE_LEN, CODE_PTR_BASE_ORIG, CODE_PTR_FIELD,
    CODE_LEN_FIELD, CHK_FILE_LEN_FIELD,     GLOB_DB, GLOB_ONE, GLOB_ZERO,
    EXT_ITOA, EXT_DB_ADD_ROW, EXT_JOIN, EXT_JOIN_I_FIND, EXT_JOIN_SZ_FIND,
    EXT_JOIN_I_GET, EXT_JOIN_I_SET, EXT_JOIN_SZ_SET, EXT_DB_SYNC,
    STR_BLOB,
    env_get_int, env_set_int, if_eq, if_ne, if_ge, if_lt,
    cat_list, cjoin, si_col, sz_col, ji, build_pak, read_overlay, wrap_cxe,
    decode_linear,
)

EXPECTED_CHK_SHA256 = "3a5c8b49ecdc35830886f4d56d00854c1730343e26b8d8b0012e7a6f5c53648b"
SUPPORTED_STEAM_BUILDID = "27476508"
VERSION = "2.0.0"

# Hook: New_Main_Page_Dashboard entry, 5-byte prologue `4a af380000`
HOOK_OFF = 0x3330F8
HOOK_BYTES = "4aaf380000"
HOOK_CONTINUE = 0x3330FD
REPLAY = bytes.fromhex(HOOK_BYTES)

EXT_CURRENT_DATE = 1234
EXT_CURRENT_YEAR = 1235
EXT_CURRENT_MONTH = 1236
EXT_JOIN_GET_NUM_ROWS = 221
DEFAULT_SETTLE_MONTH = 12

COL_USER_TEAM = 0x4108        # GAM_user.fkIDteam_duplicate (row 1)
COL_TEAM_BUDGET = 0x2C36      # DYN_team.value_i_budget
COL_RANK_ITEM_TYPE = 0x2301   # DYN_ranking.fkIDitem_type (3 = team)
COL_RANK_ITEM = 0x2302        # DYN_ranking.fkIDitem
COL_RANK_POINTS = 0x2303      # DYN_ranking.value_i_points
COL_RANK_RANK = 0x2304        # DYN_ranking.value_i_rank
COL_RANK_TYPE = 0x2306        # DYN_ranking.fkIDranking_type (6 = world)

# DYN_result_season_team = table 0x102FF (per-team-per-stage season results).
# Column IDs verified from game VM scripts (Briefing_RankingType_OnUpdateResults,
# GetResultSeasonValueColumnFromRankColumn, ResultRankingListForm_*):
#   0x10205 fkIDteam, 0x10206 fkIDstage, 0x10201 rank_stage, 0x10202 value_stage,
#   0x10203 rank_race (team GC rank after that stage), 0x10204 value_race.
T_RST = 0x102FF
COL_RST_TEAM = 0x10205        # fkIDteam
COL_RST_STAGE = 0x10206       # fkIDstage
COL_RST_RANK_STAGE = 0x10201  # gene_i_rank_stage (team classification on the stage)
COL_RST_VALUE_STAGE = 0x10202
COL_RST_RANK_RACE = 0x10203   # gene_i_rank_race (team GC rank after the stage)
COL_RST_VALUE_RACE = 0x10204

# DYN_result_season = table 0xF0FF (per-cyclist-per-stage season results).
# Column IDs verified from game VM scripts (Briefing_RankingType_OnUpdateResults:
# f001==lastStage filter; f017 joined to DYN_result_season_team; ranking columns
# from ClassificationTypeToResultSeasonRankColumn/GetResultSeasonValueColumnFromRankColumn):
#   0xF001 fkIDstage, 0xF002 fkIDcyclist, 0xF017 fkIDresult_season_team,
#   0xF005 rank_stage_time, 0xF006 rank_race_time.
COL_RST2_STAGE = 0xF001
COL_RST2_CYCLIST = 0xF002
COL_RST2_FK_TEAMROW = 0xF017
COL_RST2_RANK_STAGE = 0xF005
COL_RST2_RANK_RACE = 0xF006

T_PROC_DATA = 0xCBFF          # GAM_procyclist_data (key/value store)
COL_PD_CONST = 0xCB01
COL_PD_VALUE = 0xCB02

T_NEWS = 0x17FF
COL_N_TITLE = 0x170B          # gene_strID_formatedObject
COL_N_BODY = 0x170C           # gene_strID_formated_string
COL_N_SENDER = 0x1704         # gene_sz_sender (not writable from VM; omit)
COL_N_TYPE = 0x1703           # fkIDnews_type
COL_N_DATE = 0x1705           # gene_i_date
T_NEWS_TAG = 0x18FF
COL_T_NEWS = 0x1801
COL_T_NAME = 0x1802
COL_T_VALUE = 0x1803
COL_T_BIT = 0x1804
LOC_NOTICE = 16927            # 通知
LOC_CUSTOM_BODY = 10278       # "$CUSTOMNEWS"

# Challenge types understood by the builder.
CHALLENGE_TYPES = {
    "budget_ge",           # DYN_team.value_i_budget >= target
    "points_ge",           # DYN_ranking.value_i_points (world) >= target
    "rank_le",             # DYN_ranking.value_i_rank (world) in [1, target]
    "stage_wins_ge",       # count(DYN_result_season_team: fkIDteam=team, rank_stage==1)
    "gc_leads_ge",         # count(... rank_race==1)
    "stage_podiums_ge",    # count(... 1<=rank_stage<=3)
    "rider_stage_wins_ge",    # count(DYN_result_season: team rider, rank_stage_time==1)
    "rider_stage_podiums_ge", # count(... 1<=rank_stage_time<=3)
    "gc_leader_days_ge",      # count(... rank_race_time==1, GC leader days)
}
RESULT_CHALLENGE_TYPES = {"stage_wins_ge", "gc_leads_ge", "stage_podiums_ge",
                          "rider_stage_wins_ge", "rider_stage_podiums_ge", "gc_leader_days_ge"}

DEFAULT_CONFIG = {
    "settle_month": 12,
    "progress_month": 6,
    "penalty": 500_000,
    "challenges": [
        {"id": "budget", "type": "budget_ge", "target": 5_000_000, "reward": 300_000, "label": "预算达标:"},
        {"id": "points", "type": "points_ge", "target": 3_000, "reward": 1_000_000, "label": "排名积分:"},
        {"id": "rank", "type": "rank_le", "target": 10, "reward": 2_000_000, "label": "世界前十:"},
        {"id": "wins", "type": "stage_wins_ge", "target": 5, "reward": 800_000, "label": "赛段胜:"},
        {"id": "leads", "type": "gc_leads_ge", "target": 15, "reward": 500_000, "label": "总成绩领骑:"},
        {"id": "pods", "type": "stage_podiums_ge", "target": 20, "reward": 600_000, "label": "赛段前三:"},
    ],
}


def _allowed_chars() -> set[str]:
    import json as _json
    data = _json.loads((Path(__file__).resolve().parents[1] / "translations" / "zh-CN.json")
                       .read_text(encoding="utf-8"))
    allowed = set("\n\r\t ")
    for it in data:
        allowed.update(it.get("zh") or "")
    return allowed


def load_config(path: Path | dict | None) -> dict:
    """Load + validate the challenge pool config. Raises ValueError on bad input."""
    import copy as _copy
    if isinstance(path, dict):
        cfg = _copy.deepcopy(path)
    elif path is not None and path.exists():
        cfg = json.loads(path.read_text(encoding="utf-8"))
    else:
        cfg = json.loads(json.dumps(DEFAULT_CONFIG))
    if not isinstance(cfg.get("challenges"), list) or not cfg["challenges"]:
        raise ValueError("config.challenges must be a non-empty list")
    if not isinstance(cfg.get("penalty"), int) or cfg["penalty"] < 0:
        raise ValueError("config.penalty must be a non-negative int")
    month = cfg.get("settle_month", DEFAULT_SETTLE_MONTH)
    if not isinstance(month, int) or not 1 <= month <= 12:
        raise ValueError("config.settle_month must be 1..12")
    pmonth = cfg.get("progress_month", 6)
    if not isinstance(pmonth, int) or not 1 <= pmonth <= 12:
        raise ValueError("config.progress_month must be 1..12")
    if pmonth == month:
        raise ValueError("config.progress_month must differ from settle_month")
    ids = set()
    for ch in cfg["challenges"]:
        if not isinstance(ch, dict):
            raise ValueError("each challenge must be an object")
        if ch.get("type") not in CHALLENGE_TYPES:
            raise ValueError(f"challenge type {ch.get('type')!r} not supported; "
                             f"known: {sorted(CHALLENGE_TYPES)}")
        for k in ("id", "label"):
            if k not in ch:
                raise ValueError(f"challenge {ch.get('id')!r} missing field {k!r}")
        if not isinstance(ch["id"], str) or not ch["id"].replace("_", "").isalnum():
            raise ValueError(f"challenge id {ch['id']!r} must be alphanumeric/underscore")
        if ch["id"] in ids:
            raise ValueError(f"duplicate challenge id {ch['id']!r}")
        ids.add(ch["id"])
        # tiers: either {target, reward} (single tier) or {tiers: [1..3 ascending]}
        if "tiers" in ch:
            tiers = ch["tiers"]
        elif isinstance(ch.get("target"), int) and isinstance(ch.get("reward"), int):
            tiers = [{"target": ch["target"], "reward": ch["reward"]}]
        else:
            raise ValueError(f"challenge {ch['id']!r} needs 'tiers' or 'target'+'reward'")
        if not isinstance(tiers, list) or not 1 <= len(tiers) <= 3:
            raise ValueError(f"challenge {ch['id']!r} tiers must be a list of 1..3 entries")
        norm = []
        prev = None
        # rank_le: lower rank is better -> targets must strictly DESCEND;
        # every other type: targets must strictly ASCEND.
        desc = ch["type"] == "rank_le"
        for t in tiers:
            if not isinstance(t, dict) or not isinstance(t.get("target"), int) \
                    or not isinstance(t.get("reward"), int):
                raise ValueError(f"challenge {ch['id']!r} tier entries need int target/reward")
            if t["reward"] < 0 or t["target"] < 0:
                raise ValueError(f"challenge {ch['id']!r} tier target/reward must be >= 0")
            if t["target"] > 0x7FFFFFFF or t["reward"] > 0x7FFFFFFF:
                raise ValueError(f"challenge {ch['id']!r} tier target/reward exceeds int32")
            if prev is not None:
                if desc and t["target"] >= prev:
                    raise ValueError(f"challenge {ch['id']!r} rank_le tier targets must strictly descend")
                if not desc and t["target"] <= prev:
                    raise ValueError(f"challenge {ch['id']!r} tier targets must strictly ascend")
            prev = t["target"]
            norm.append({"target": t["target"], "reward": t["reward"]})
        ch["tiers"] = norm
        if not isinstance(ch["label"], str) or not ch["label"]:
            raise ValueError(f"challenge {ch['id']!r} label must be a non-empty string")
        if len(ch["label"].encode("utf-8")) > 60:
            raise ValueError(f"challenge {ch['id']!r} label too long (max 60 bytes)")
        allowed = _allowed_chars()
        missing = sorted({c for c in ch["label"] if ord(c) < 0x20 or (ord(c) > 0x7e and c not in allowed)})
        if missing:
            raise ValueError(f"challenge {ch['id']!r} label has glyphs not covered by the "
                             f"font patch: {missing!r}")
    return cfg


class Ctx:
    def __init__(self, info: ChkInfo, keys: dict[str, int], strs: dict[str, int], cfg: dict):
        self.info = info
        self.k = keys
        self.s = strs
        self.cfg = cfg

    def g(self, name):
        return lambda a: env_get_int(a, self.k[name])


def make_context(info: ChkInfo, cfg: dict) -> Ctx:
    n = len(cfg["challenges"])
    pool = info.clean_env_pool(128)
    names = ["K_TEAM", "K_BUDG", "K_RANK", "K_POINTS", "K_MONTH", "K_YEAR",
             "K_TOTAL", "K_SENT", "K_ROW", "K_NEWS", "K_TMP", "K_TMP2", "K_NEW",
             "K_RANKROW", "K_IDX", "K_ROWS", "K_FOUND", "K_WINS", "K_LEADS", "K_PODS"]
    names += ["K_WINS_R", "K_PODS_R", "K_GLDS"]
    names += ["KOK%d" % i for i in range(n)]
    keys = {n_: pool[i] for i, n_ in enumerate(names)}
    # pool[70] holds the sentinel key string; pool[71..] are repointed to custom strings.
    strs = {"sentinel": pool[70], "psentinel": pool[69], "cust": pool[71], "sender": pool[72],
            "head": pool[73], "tail": pool[74], "sep": pool[75], "nl": pool[76 + 5 * n],
            "phead": pool[77 + 5 * n]}
    for i, ch in enumerate(cfg["challenges"]):
        strs["l_" + ch["id"]] = pool[76 + i]
        strs["no_" + ch["id"]] = pool[76 + n + i]
        for t in range(len(ch["tiers"])):
            strs["ok_%s_%d" % (ch["id"], t + 1)] = pool[76 + 2 * n + i * 3 + t]
    assert 76 + 5 * n <= len(pool), "env string pool too small for this challenge count"
    return Ctx(info, keys, strs, cfg)


def custom_strings(ctx: Ctx) -> dict[str, str]:
    out = {"cust": "CUSTOMNEWS", "sender": "board@team.com",
           "head": "赛季挑战结算：", "tail": " EUR，已计入车队预算", "sep": "；",
           "nl": "\n", "phead": "赛季挑战进度"}
    for ch in ctx.cfg["challenges"]:
        targets = "/".join(str(t_["target"]) for t_ in ch["tiers"])
        base = ch["label"].rstrip(":：")
        out["l_" + ch["id"]] = f"{base} {targets}:"
        out["no_" + ch["id"]] = " 未达成"
        cum = 0
        for t, tier in enumerate(ch["tiers"], 1):
            cum += tier["reward"]
            out["ok_%s_%d" % (ch["id"], t)] = " 达成+" + format(cum, ",")
    return out


def emit_find_row(a: Asm, ctx: Ctx, col: int, value_emit):
    """K_ROW = row id matching col == value, normalized to 0 when missing (0/-1)."""
    cjoin(a, ctx.info, col)
    a.glob(GLOB_ONE)
    value_emit(a)
    a.call(EXT_JOIN_I_FIND, 3)
    a.store(0)
    ok = a.ulabel("fr_ok")
    if_ge(a, lambda a2: a2.val(0), lambda a2: a2.imm(1), ok)
    a.imm(0)
    a.store(0)
    a.label(ok)
    env_set_int(a, ctx.k["K_ROW"], lambda a2: a2.val(0))


def emit_find_str_row(a: Asm, ctx: Ctx, col: int, sid: int):
    """K_ROW = row id matching string col == string(sid), normalized to 0."""
    cjoin(a, ctx.info, col)
    a.glob(GLOB_ONE)
    a.string(sid)
    a.call(EXT_JOIN_SZ_FIND, 3)
    a.store(0)
    ok = a.ulabel("fsr_ok")
    if_ge(a, lambda a2: a2.val(0), lambda a2: a2.imm(1), ok)
    a.imm(0)
    a.store(0)
    a.label(ok)
    env_set_int(a, ctx.k["K_ROW"], lambda a2: a2.val(0))


def ji_idx(a: Asm, info: ChkInfo, col: int, idx_emit):
    """Join_iGet by zero-based row index (ref=0), unlike ji() which uses row id (ref=1)."""
    cjoin(a, info, col)
    a.glob(GLOB_ZERO)
    idx_emit(a)
    a.call(EXT_JOIN_I_GET, 3)


def if_eq_emit(a: Asm, e1, e2, target_label: str):
    e1(a)
    e2(a)
    a.eq0()
    a.jtrue(target_label)


def if_ne_emit(a: Asm, e1, e2, target_label: str):
    eq_l, end_l = a.ulabel("ne_eq"), a.ulabel("ne_end")
    e1(a)
    e2(a)
    a.eq0()
    a.jfalse(eq_l)
    a.jmp_label(end_l)
    a.label(eq_l)
    a.jmp_label(target_label)
    a.label(end_l)


def emit_add_env(a: Asm, ctx: Ctx, name: str, delta: int):
    env_set_int(a, ctx.k[name],
                lambda a2: (env_get_int(a2, ctx.k[name]), a2.imm(delta), a2.add()))


def emit_news(a: Asm, ctx: Ctx):
    """Write native inbox news with a CUSTOMNEWS tag containing settlement details."""
    info = ctx.info

    def _add_news(a2):
        a2.glob(GLOB_DB)
        a2.imm(T_NEWS)
        a2.glob(GLOB_ONE)
        a2.call(EXT_DB_ADD_ROW, 3)
    env_set_int(a, ctx.k["K_NEWS"], _add_news)
    KN = ctx.g("K_NEWS")
    si_col(a, info, COL_N_TITLE, KN, lambda a2: a2.imm(LOC_NOTICE))
    si_col(a, info, COL_N_BODY, KN, lambda a2: a2.imm(LOC_CUSTOM_BODY))
    si_col(a, info, COL_N_TYPE, KN, lambda a2: a2.imm(6))
    si_col(a, info, COL_N_DATE, KN, lambda a2: a2.call(EXT_CURRENT_DATE, 0))

    def _add_tag(a2):
        a2.glob(GLOB_DB)
        a2.imm(T_NEWS_TAG)
        a2.glob(GLOB_ONE)
        a2.call(EXT_DB_ADD_ROW, 3)
    env_set_int(a, ctx.k["K_TMP"], _add_tag)
    KT = ctx.g("K_TMP")
    si_col(a, info, COL_T_NEWS, KT, KN)
    sz_col(a, info, COL_T_NAME, KT, lambda a2: a2.string(ctx.s["cust"]))

    def _body(a2):
        # cat_list merges items pairwise: EVERY item must push exactly one value,
        # otherwise the block tail keeps stack residue (caught by the stack checker).
        items = [lambda x: x.string(ctx.s["head"]),
                 lambda x: (env_get_int(x, ctx.k["K_TOTAL"]), x.call(EXT_ITOA, 1)),
                 lambda x: x.string(ctx.s["tail"])]
        value_names = {
            "budget_ge": "K_BUDG", "points_ge": "K_POINTS", "rank_le": "K_RANK",
            "stage_wins_ge": "K_WINS", "gc_leads_ge": "K_LEADS", "stage_podiums_ge": "K_PODS",
            "rider_stage_wins_ge": "K_WINS_R", "rider_stage_podiums_ge": "K_PODS_R",
            "gc_leader_days_ge": "K_GLDS",
        }
        for i, ch in enumerate(ctx.cfg["challenges"]):
            vn = value_names[ch["type"]]
            flag = ctx.k["KOK%d" % i]
            n_t = len(ch["tiers"])
            if i > 0:
                items.append(lambda x: x.string(ctx.s["nl"]))
            items.append(lambda x, s="l_" + ch["id"]: x.string(ctx.s[s]))
            items.append(lambda x, n=vn: (env_get_int(x, ctx.k[n]), x.call(EXT_ITOA, 1)))

            def _mark(x, cid=ch["id"], fl=flag, n_t=n_t):
                # flag = highest achieved tier (0..n_t); each branch leaf pushes
                # exactly one string so cat_list pairing stays balanced.
                end = x.ulabel("nb_end")
                labels = []
                for t in range(0, n_t):
                    lb = x.ulabel("nb_t%d" % t)
                    labels.append(lb)
                    if_eq(x, lambda y, f=fl: env_get_int(y, f), t, lb)
                x.string(ctx.s["ok_%s_%d" % (cid, n_t)])
                x.jmp_label(end)
                for t in range(n_t - 1, -1, -1):
                    x.label(labels[t])
                    x.string(ctx.s[("no_" + cid) if t == 0 else ("ok_%s_%d" % (cid, t))])
                    x.jmp_label(end)
                x.label(end)
            items.append(_mark)
        cat_list(a2, items)
    sz_col(a, info, COL_T_VALUE, KT, _body)
    si_col(a, info, COL_T_BIT, KT, lambda a2: a2.imm(0))


def emit_result_counters(a: Asm, ctx: Ctx):
    """Scan DYN_result_season_team rows for the career team, filling K_WINS/K_LEADS/K_PODS."""
    info = ctx.info
    env_set_int(a, ctx.k["K_WINS"], lambda a2: a2.imm(0))
    env_set_int(a, ctx.k["K_LEADS"], lambda a2: a2.imm(0))
    env_set_int(a, ctx.k["K_PODS"], lambda a2: a2.imm(0))
    r_top, r_next, r_done = a.ulabel("rs_top"), a.ulabel("rs_next"), a.ulabel("rs_done")
    env_set_int(a, ctx.k["K_ROWS"], lambda a2: (cjoin(a2, info, COL_RST_TEAM),
                                                a2.call(EXT_JOIN_GET_NUM_ROWS, 1)))
    env_set_int(a, ctx.k["K_IDX"], lambda a2: a2.imm(0))
    a.label(r_top)
    if_ge(a, ctx.g("K_IDX"), ctx.g("K_ROWS"), r_done)
    if_ne_emit(a, lambda a2: ji_idx(a2, info, COL_RST_TEAM, ctx.g("K_IDX")), ctx.g("K_TEAM"), r_next)
    env_set_int(a, ctx.k["K_TMP"], lambda a2: ji_idx(a2, info, COL_RST_RANK_STAGE, ctx.g("K_IDX")))
    w_skip = a.ulabel("rs_ws")
    if_ne(a, ctx.g("K_TMP"), 1, w_skip)
    emit_add_env(a, ctx, "K_WINS", 1)
    a.label(w_skip)
    p_skip = a.ulabel("rs_ps")
    if_lt(a, ctx.g("K_TMP"), lambda a2: a2.imm(1), p_skip)
    if_ge(a, ctx.g("K_TMP"), lambda a2: a2.imm(4), p_skip)
    emit_add_env(a, ctx, "K_PODS", 1)
    a.label(p_skip)
    env_set_int(a, ctx.k["K_TMP2"], lambda a2: ji_idx(a2, info, COL_RST_RANK_RACE, ctx.g("K_IDX")))
    l_skip = a.ulabel("rs_ls")
    if_ne(a, ctx.g("K_TMP2"), 1, l_skip)
    emit_add_env(a, ctx, "K_LEADS", 1)
    a.label(l_skip)
    a.label(r_next)
    env_set_int(a, ctx.k["K_IDX"], lambda a2: (ctx.g("K_IDX")(a2), a2.imm(1), a2.add()))
    a.jmp_label(r_top)
    a.label(r_done)

    # Rider scan over DYN_result_season (0xF0FF): rows whose team-results row
    # (fkIDresult_season_team 0xF017 -> DYN_result_season_team.fkIDteam) belongs
    # to the career team. Columns verified from game VM scripts.
    needs_rider = any(ch["type"] in ("rider_stage_wins_ge", "rider_stage_podiums_ge",
                                     "gc_leader_days_ge") for ch in ctx.cfg["challenges"])
    if needs_rider:
        env_set_int(a, ctx.k["K_WINS_R"], lambda a2: a2.imm(0))
        env_set_int(a, ctx.k["K_PODS_R"], lambda a2: a2.imm(0))
        env_set_int(a, ctx.k["K_GLDS"], lambda a2: a2.imm(0))
        q_top, q_next, q_done = a.ulabel("rr_top"), a.ulabel("rr_next"), a.ulabel("rr_done")
        env_set_int(a, ctx.k["K_ROWS"], lambda a2: (cjoin(a2, info, COL_RST2_CYCLIST),
                                                    a2.call(EXT_JOIN_GET_NUM_ROWS, 1)))
        env_set_int(a, ctx.k["K_IDX"], lambda a2: a2.imm(0))
        a.label(q_top)
        if_ge(a, ctx.g("K_IDX"), ctx.g("K_ROWS"), q_done)
        # team-results row id of this rider row; invalid (<1) rows are skipped
        env_set_int(a, ctx.k["K_TMP2"], lambda a2: ji_idx(a2, info, COL_RST2_FK_TEAMROW, ctx.g("K_IDX")))
        if_lt(a, ctx.g("K_TMP2"), lambda a2: a2.imm(1), q_next)
        if_ne_emit(a, lambda a2: ji(a2, info, COL_RST_TEAM, ctx.g("K_TMP2")), ctx.g("K_TEAM"), q_next)
        env_set_int(a, ctx.k["K_TMP"], lambda a2: ji_idx(a2, info, COL_RST2_RANK_STAGE, ctx.g("K_IDX")))
        rw_skip = a.ulabel("rr_ws")
        if_ne(a, ctx.g("K_TMP"), 1, rw_skip)
        emit_add_env(a, ctx, "K_WINS_R", 1)
        a.label(rw_skip)
        rp_skip = a.ulabel("rr_ps")
        if_lt(a, ctx.g("K_TMP"), lambda a2: a2.imm(1), rp_skip)
        if_ge(a, ctx.g("K_TMP"), lambda a2: a2.imm(4), rp_skip)
        emit_add_env(a, ctx, "K_PODS_R", 1)
        a.label(rp_skip)
        env_set_int(a, ctx.k["K_TMP2"], lambda a2: ji_idx(a2, info, COL_RST2_RANK_RACE, ctx.g("K_IDX")))
        gl_skip = a.ulabel("rr_ls")
        if_ne(a, ctx.g("K_TMP2"), 1, gl_skip)
        emit_add_env(a, ctx, "K_GLDS", 1)
        a.label(gl_skip)
        a.label(q_next)
        env_set_int(a, ctx.k["K_IDX"], lambda a2: (ctx.g("K_IDX")(a2), a2.imm(1), a2.add()))
        a.jmp_label(q_top)
        a.label(q_done)


def emit_challenge_eval(a: Asm, ctx: Ctx):
    """Evaluate every configured challenge, adding rewards into K_TOTAL."""
    counters = {
        "budget_ge": lambda a2, c=ctx: c.g("K_BUDG")(a2),
        "points_ge": lambda a2, c=ctx: c.g("K_POINTS")(a2),
        "rank_le": lambda a2, c=ctx: c.g("K_RANK")(a2),
        "stage_wins_ge": lambda a2, c=ctx: c.g("K_WINS")(a2),
        "gc_leads_ge": lambda a2, c=ctx: c.g("K_LEADS")(a2),
        "stage_podiums_ge": lambda a2, c=ctx: c.g("K_PODS")(a2),
        "rider_stage_wins_ge": lambda a2, c=ctx: c.g("K_WINS_R")(a2),
        "rider_stage_podiums_ge": lambda a2, c=ctx: c.g("K_PODS_R")(a2),
        "gc_leader_days_ge": lambda a2, c=ctx: c.g("K_GLDS")(a2),
    }
    for i, ch in enumerate(ctx.cfg["challenges"]):
        flag = ctx.k["KOK%d" % i]
        env_set_int(a, flag, lambda a2: a2.imm(0))
        # Tiered rewards: every achieved tier adds its reward; flag holds the
        # highest achieved tier (1-based, 0 = nothing reached).
        for t, tier in enumerate(ch["tiers"], 1):
            skip = a.ulabel("ev_%s_t%d" % (ch["id"], t))
            if ch["type"] == "rank_le":
                if_lt(a, ctx.g("K_RANK"), lambda a2: a2.imm(1), skip)
                if_ge(a, ctx.g("K_RANK"), lambda a2, tt=tier["target"]: a2.imm(tt + 1), skip)
            else:
                if_lt(a, counters[ch["type"]], lambda a2, tt=tier["target"]: a2.imm(tt), skip)
            emit_add_env(a, ctx, "K_TOTAL", tier["reward"])
            env_set_int(a, flag, lambda a2, tt=t: a2.imm(tt))
            a.label(skip)
    pen_ok = a.ulabel("sc_pen_ok")
    if_ne(a, ctx.g("K_TOTAL"), 0, pen_ok)
    env_set_int(a, ctx.k["K_TOTAL"], lambda a2: a2.imm(-ctx.cfg["penalty"]))
    a.label(pen_ok)


def emit_ranking_scan(a: Asm, ctx: Ctx):
    """Scan DYN_ranking for the career team's world-ranking row (K_RANK/K_POINTS)."""
    info = ctx.info
    env_set_int(a, ctx.k["K_ROWS"], lambda a2: (cjoin(a2, info, COL_RANK_ITEM_TYPE),
                                                a2.call(EXT_JOIN_GET_NUM_ROWS, 1)))
    env_set_int(a, ctx.k["K_IDX"], lambda a2: a2.imm(0))
    env_set_int(a, ctx.k["K_FOUND"], lambda a2: a2.imm(0))
    l_top, l_next, l_hit, l_done = [a.ulabel(x) for x in ("rk_top", "rk_next", "rk_hit", "rk_done")]
    a.label(l_top)
    if_ge(a, ctx.g("K_IDX"), ctx.g("K_ROWS"), l_done)
    if_ne(a, lambda a2: ji_idx(a2, info, COL_RANK_ITEM_TYPE, ctx.g("K_IDX")), 3, l_next)
    if_ne(a, lambda a2: ji_idx(a2, info, COL_RANK_TYPE, ctx.g("K_IDX")), 6, l_next)
    if_ne_emit(a, lambda a2: ji_idx(a2, info, COL_RANK_ITEM, ctx.g("K_IDX")), ctx.g("K_TEAM"), l_next)
    a.jmp_label(l_hit)
    a.label(l_next)
    env_set_int(a, ctx.k["K_IDX"], lambda a2: (ctx.g("K_IDX")(a2), a2.imm(1), a2.add()))
    a.jmp_label(l_top)
    a.label(l_hit)
    env_set_int(a, ctx.k["K_RANKROW"], ctx.g("K_IDX"))
    env_set_int(a, ctx.k["K_FOUND"], lambda a2: a2.imm(1))
    a.label(l_done)
    have_rank = a.ulabel("sc_have_rank")
    if_eq(a, ctx.g("K_FOUND"), 0, have_rank)
    env_set_int(a, ctx.k["K_RANK"], lambda a2: ji_idx(a2, info, COL_RANK_RANK, ctx.g("K_RANKROW")))
    env_set_int(a, ctx.k["K_POINTS"], lambda a2: ji_idx(a2, info, COL_RANK_POINTS, ctx.g("K_RANKROW")))
    a.label(have_rank)


def emit_news_progress(a: Asm, ctx: Ctx):
    """Mid-season progress news: one line per challenge, no money moved."""
    info = ctx.info
    value_names = {
        "budget_ge": "K_BUDG", "points_ge": "K_POINTS", "rank_le": "K_RANK",
        "stage_wins_ge": "K_WINS", "gc_leads_ge": "K_LEADS", "stage_podiums_ge": "K_PODS",
        "rider_stage_wins_ge": "K_WINS_R", "rider_stage_podiums_ge": "K_PODS_R",
        "gc_leader_days_ge": "K_GLDS",
    }

    def _add_news(a2):
        a2.glob(GLOB_DB); a2.imm(T_NEWS); a2.glob(GLOB_ONE); a2.call(EXT_DB_ADD_ROW, 3)
    env_set_int(a, ctx.k["K_NEWS"], _add_news)
    KN = ctx.g("K_NEWS")
    si_col(a, info, COL_N_TITLE, KN, lambda a2: a2.imm(LOC_NOTICE))
    si_col(a, info, COL_N_BODY, KN, lambda a2: a2.imm(LOC_CUSTOM_BODY))
    si_col(a, info, COL_N_TYPE, KN, lambda a2: a2.imm(6))
    si_col(a, info, COL_N_DATE, KN, lambda a2: a2.call(EXT_CURRENT_DATE, 0))

    def _add_tag(a2):
        a2.glob(GLOB_DB); a2.imm(T_NEWS_TAG); a2.glob(GLOB_ONE); a2.call(EXT_DB_ADD_ROW, 3)
    env_set_int(a, ctx.k["K_TMP"], _add_tag)
    KT = ctx.g("K_TMP")
    si_col(a, info, COL_T_NEWS, KT, KN)
    sz_col(a, info, COL_T_NAME, KT, lambda a2: a2.string(ctx.s["cust"]))

    def _body(a2):
        items = [lambda x: x.string(ctx.s["phead"]),
                 lambda x: (env_get_int(x, ctx.k["K_YEAR"]), x.call(EXT_ITOA, 1))]
        for i, ch in enumerate(ctx.cfg["challenges"]):
            vn = value_names[ch["type"]]
            items.append(lambda x: x.string(ctx.s["nl"]))
            items.append(lambda x, s="l_" + ch["id"]: x.string(ctx.s[s]))
            items.append(lambda x, n=vn: (env_get_int(x, ctx.k[n]), x.call(EXT_ITOA, 1)))
        cat_list(a2, items)
    sz_col(a, info, COL_T_VALUE, KT, _body)
    si_col(a, info, COL_T_BIT, KT, lambda a2: a2.imm(0))


def build_on_dashboard(ctx: Ctx) -> Asm:
    a = Asm()
    info = ctx.info
    cfg = ctx.cfg
    end = a.ulabel("sc_done")

    types = {ch["type"] for ch in cfg["challenges"]}
    needs_ranking = bool(types & {"points_ge", "rank_le"})
    needs_budget = "budget_ge" in types
    needs_results = bool(types & RESULT_CHALLENGE_TYPES)

    # Settlement month only (overridable for offline testing)
    env_set_int(a, ctx.k["K_MONTH"], lambda a2: a2.call(EXT_CURRENT_MONTH, 0))
    l_prog = a.ulabel("sc_progress")
    if_eq(a, ctx.g("K_MONTH"), cfg.get("progress_month", 6), l_prog)
    if_ne(a, ctx.g("K_MONTH"), cfg["settle_month"], end)
    env_set_int(a, ctx.k["K_YEAR"], lambda a2: a2.call(EXT_CURRENT_YEAR, 0))

    # Career team id
    env_set_int(a, ctx.k["K_TEAM"], lambda a2: ji(a2, info, COL_USER_TEAM, lambda x: x.imm(1)))
    if_lt(a, ctx.g("K_TEAM"), lambda a2: a2.imm(1), end)

    # Sentinel: if a GAM_procyclist_data row already holds year == current year, skip.
    # (Cheap string lookup first, so an already-settled year never pays for the scans.)
    emit_find_str_row(a, ctx, COL_PD_CONST, ctx.s["sentinel"])
    env_set_int(a, ctx.k["K_SENT"], ctx.g("K_ROW"))
    sent_ok = a.ulabel("sc_sent_ok")
    if_eq(a, ctx.g("K_SENT"), 0, sent_ok)
    if_eq_emit(a, lambda a2: ji(a2, info, COL_PD_VALUE, ctx.g("K_SENT")), ctx.g("K_YEAR"), end)
    a.label(sent_ok)

    # Scan DYN_ranking rows for (item_type=3, ranking_type=6, item=team). When the
    # ranking row is missing, degrade gracefully: rank/points read as 0 (challenges
    # that need them just fail) instead of aborting the whole settlement.
    env_set_int(a, ctx.k["K_RANK"], lambda a2: a2.imm(0))
    env_set_int(a, ctx.k["K_POINTS"], lambda a2: a2.imm(0))
    if needs_ranking:
        emit_ranking_scan(a, ctx)

    # Team stage results (only needed when the pool uses result challenges)
    if needs_results:
        emit_result_counters(a, ctx)

    # Evaluate challenges
    env_set_int(a, ctx.k["K_BUDG"], lambda a2: ji(a2, info, COL_TEAM_BUDGET, ctx.g("K_TEAM")))
    env_set_int(a, ctx.k["K_TOTAL"], lambda a2: a2.imm(0))
    emit_challenge_eval(a, ctx)

    # Pay into team budget (floor 0)
    env_set_int(a, ctx.k["K_NEW"], lambda a2: (ctx.g("K_BUDG")(a2), ctx.g("K_TOTAL")(a2), a2.add()))
    floor_ok = a.ulabel("sc_floor_ok")
    if_ge(a, ctx.g("K_NEW"), lambda a2: a2.imm(0), floor_ok)
    env_set_int(a, ctx.k["K_NEW"], lambda a2: a2.imm(0))
    a.label(floor_ok)
    si_col(a, info, COL_TEAM_BUDGET, ctx.g("K_TEAM"), ctx.g("K_NEW"))

    # Persist sentinel (reuse existing row or create new)
    have_sent = a.ulabel("sc_have_sent")
    if_ne(a, ctx.g("K_SENT"), 0, have_sent)

    def _add_pd(a2):
        a2.glob(GLOB_DB)
        a2.imm(T_PROC_DATA)
        a2.glob(GLOB_ONE)
        a2.call(EXT_DB_ADD_ROW, 3)
    env_set_int(a, ctx.k["K_SENT"], _add_pd)
    sz_col(a, info, COL_PD_CONST, ctx.g("K_SENT"), lambda a2: a2.string(ctx.s["sentinel"]))
    a.label(have_sent)
    si_col(a, info, COL_PD_VALUE, ctx.g("K_SENT"), ctx.g("K_YEAR"))

    emit_news(a, ctx)
    a.glob(GLOB_DB)
    a.call(EXT_DB_SYNC, 1)
    a.pop()

    a.jmp_label(end)

    # ---- mid-season progress branch (no money) ----
    a.label(l_prog)
    env_set_int(a, ctx.k["K_YEAR"], lambda a2: a2.call(EXT_CURRENT_YEAR, 0))
    emit_find_str_row(a, ctx, COL_PD_CONST, ctx.s["psentinel"])
    env_set_int(a, ctx.k["K_SENT"], ctx.g("K_ROW"))
    p_sent = a.ulabel("sc_p_sent")
    if_eq(a, ctx.g("K_SENT"), 0, p_sent)
    if_eq_emit(a, lambda a2: ji(a2, info, COL_PD_VALUE, ctx.g("K_SENT")), ctx.g("K_YEAR"), end)
    a.label(p_sent)
    env_set_int(a, ctx.k["K_TEAM"], lambda a2: ji(a2, info, COL_USER_TEAM, lambda x: x.imm(1)))
    if_lt(a, ctx.g("K_TEAM"), lambda a2: a2.imm(1), end)
    types = {ch["type"] for ch in cfg["challenges"]}
    env_set_int(a, ctx.k["K_RANK"], lambda a2: a2.imm(0))
    env_set_int(a, ctx.k["K_POINTS"], lambda a2: a2.imm(0))
    if types & {"points_ge", "rank_le"}:
        emit_ranking_scan(a, ctx)
    if types & RESULT_CHALLENGE_TYPES:
        emit_result_counters(a, ctx)
    env_set_int(a, ctx.k["K_BUDG"], lambda a2: ji(a2, info, COL_TEAM_BUDGET, ctx.g("K_TEAM")))
    emit_news_progress(a, ctx)
    have_ps = a.ulabel("sc_have_ps")
    if_ne(a, ctx.g("K_SENT"), 0, have_ps)
    def _add_pd2(a2):
        a2.glob(GLOB_DB); a2.imm(T_PROC_DATA); a2.glob(GLOB_ONE); a2.call(EXT_DB_ADD_ROW, 3)
    env_set_int(a, ctx.k["K_SENT"], _add_pd2)
    sz_col(a, info, COL_PD_CONST, ctx.g("K_SENT"), lambda a2: a2.string(ctx.s["psentinel"]))
    a.label(have_ps)
    si_col(a, info, COL_PD_VALUE, ctx.g("K_SENT"), ctx.g("K_YEAR"))
    a.glob(GLOB_DB)
    a.call(EXT_DB_SYNC, 1)
    a.pop()

    a.label(end)
    a.raw(REPLAY)
    a.jmp(HOOK_CONTINUE)
    return a


def assemble_pak(ctx: Ctx, out_dir: Path, pak_name: str = "PCM26Challenge_P.pak") -> dict:
    original = ctx.info.data
    assert hashlib.sha256(original).hexdigest() == EXPECTED_CHK_SHA256
    assert bytes(original[CODE_BASE + HOOK_OFF:CODE_BASE + HOOK_OFF + 5]) == REPLAY

    block = build_on_dashboard(ctx)
    base = CODE_LEN
    appended = block.finish(base)
    assert len(appended) > 0
    delta = len(appended)

    # Overwrite unused long debug-path string slots IN PLACE (same byte length, no section
    # shift): every string offset, absolute pointer and VM builtin name table stays valid.
    modified = bytearray(original)
    for key, text in custom_strings(ctx).items():
        sid = ctx.s[key]
        off = struct.unpack_from("<I", original, ctx.info._str_offs + sid * 4)[0]
        start = STR_BLOB + off
        cap = len(ctx.info.get_string(sid))
        raw = text.encode("utf-8")
        assert len(raw) <= cap, (key, len(raw), cap)
        modified[start:start + cap + 1] = raw + b"\0" * (cap + 1 - len(raw))

    code = memoryview(modified)[CODE_BASE:CODE_BASE + CODE_LEN]
    code[HOOK_OFF:HOOK_OFF + 5] = bytes([0x14]) + struct.pack("<I", base)
    out = bytearray(bytes(modified[:CODE_BASE + CODE_LEN]) + appended + bytes(modified[CODE_BASE + CODE_LEN:]))
    struct.pack_into("<I", out, CHK_FILE_LEN_FIELD, len(out))
    struct.pack_into("<I", out, CODE_PTR_FIELD, CODE_PTR_BASE_ORIG + delta)
    struct.pack_into("<I", out, CODE_LEN_FIELD, CODE_LEN + delta)

    new_code_len = CODE_LEN + delta
    mod_code = bytes(out[CODE_BASE:CODE_BASE + new_code_len])
    rows = decode_linear(mod_code)
    row_map = dict(rows)
    assert len(row_map) == len(rows), "linear decode desync"
    for off, b in rows:
        op = b[0]
        if op in (0x14, 0x15, 0x16, 0x0D):
            assert struct.unpack_from("<I", b, 1)[0] in row_map, (hex(off), op)

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "pcm_cxe_chk.modified.bin").write_bytes(bytes(out))
    (out_dir / "challenges.used.json").write_text(
        json.dumps(ctx.cfg, indent=2, ensure_ascii=False), encoding="utf-8")
    cxe = wrap_cxe(bytes(out), 9)
    pak_path = out_dir / pak_name
    pak_sha = build_pak(pak_path, {"PCM/Content/Scripts/PCM.cxe": cxe})
    assert read_overlay(pak_path)["PCM/Content/Scripts/PCM.cxe"] == cxe
    meta = {
        "pak_name": pak_name,
        "pak_sha256": pak_sha,
        "appended_bytes": delta,
        "hook": {"off": hex(HOOK_OFF), "orig": HOOK_BYTES, "block": hex(base)},
        "original_chk_sha256": EXPECTED_CHK_SHA256,
        "modified_chk_sha256": hashlib.sha256(bytes(out)).hexdigest(),
        "supported_steam_buildid": SUPPORTED_STEAM_BUILDID,
        "insns": len(rows),
        "version": VERSION,
        "mod_name": "PCM26 经理模式原生赛季挑战",
        "rules": ctx.cfg,
    }
    (out_dir / "manifest.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(meta, indent=2, ensure_ascii=False))
    return meta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chk", type=Path, default=Path(__file__).resolve().parents[1] / "build" / "pcm_cxe_chk.bin")
    ap.add_argument("--config", type=Path, default=Path(__file__).resolve().parent / "challenges.json")
    ap.add_argument("--preset", choices=("easy", "standard", "hard"), default=None,
                    help="use challenge-mod/presets/<name>.json instead of --config")
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--settle-month", type=int, default=None, help="override settlement month for testing")
    ap.add_argument("--progress-month", type=int, default=None, help="override progress month for testing")
    args = ap.parse_args()
    raw = args.chk.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == EXPECTED_CHK_SHA256
    cfg_path = args.config
    if args.preset and args.preset != "standard":
        cfg_path = Path(__file__).resolve().parent / "presets" / f"{args.preset}.json"
    cfg = load_config(cfg_path)
    if args.settle_month is not None:
        if not 1 <= args.settle_month <= 12:
            raise SystemExit("--settle-month must be 1..12")
        cfg["settle_month"] = args.settle_month
    if args.progress_month is not None:
        if not 1 <= args.progress_month <= 12:
            raise SystemExit("--progress-month must be 1..12")
        cfg["progress_month"] = args.progress_month
    info = ChkInfo(raw)
    ctx = make_context(info, cfg)
    out_dir = args.out or (Path(__file__).resolve().parents[1] / "build" / "challenge-dist")
    assemble_pak(ctx, out_dir)


if __name__ == "__main__":
    main()
