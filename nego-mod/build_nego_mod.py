"""PCM26 个人模式「解约 + 原生谈判 + 兴趣/角色/签字费」VM Mod 构建器。

纯离线构建：只读取本地原版解压后的 PCM.cxe Chk 数据（--chk），不运行游戏、不改游戏文件。
输出 ~mods 覆盖 pak（默认 PCM26Nego_P.pak）与 manifest.json。

--diag 模式：构建诊断包，点资料页「续约」（槽14）弹出原生窗口打印接口实测值。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import struct
from pathlib import Path

from vm_asm import (
    Asm, ChkInfo, CODE_BASE, CODE_LEN, CODE_PTR_BASE_ORIG, CODE_PTR_FIELD,
    CODE_LEN_FIELD, CHK_FILE_LEN_FIELD, GLOB_DB, GLOB_ONE, GLOB_ZERO,
    EXT_ITOA, EXT_DB_ADD_ROW, EXT_DB_DELETE_ROW, EXT_DB_DELETE_NOW,
    EXT_DB_IS_KEY, EXT_JOIN, EXT_JOIN_GET_ROW, EXT_JOIN_I_FIND, EXT_JOIN_I_GET, EXT_DB_SYNC,
    EXT_GUI_POST, EXT_GET_THIS, EXT_LOCALIZE,
    EXT_DATE_YMD_CURRENT_DATE, EXT_DATE_YMD_CURRENT_YEAR, EXT_TIME_GET_MS,
    ICALL_ROLE_NAME, ROLE_IDLOCS, ROLE_MIN_POWER, STR_SET_RIDER_ID,
    STR_NL, STR_COLON, STR_COMMA, STR_PLUS, STR_MINUS,
    build_pak, read_overlay, wrap_cxe, check_hook, validate_code, env_get_int, env_set_int,
    if_eq, if_ne, if_ge, if_lt, cat_list, cjoin, si_col, sz_col, ji, jsz,
    band_value, emit_open_box, emit_post_next,
)

EXPECTED_CHK_SHA256 = "3a5c8b49ecdc35830886f4d56d00854c1730343e26b8d8b0012e7a6f5c53648b"
SUPPORTED_STEAM_BUILDID = "27476508"

EPILOGUE_ONCLICK = 0x427E08
EPILOGUE_COMBO = 0x427956
BODY_COMBO_FALLBACK = 0x427903
EPILOGUE_DIAL = 0x427EB7
BODY_DIAL_FALLBACK = 0x427E29
BODY_LOAD_CONTINUE = 0x1F969E  # PrepareLoadGame hook at 0x1F9699 + 5

MAGIC_PARAM = 77777
EXT_JOIN_GET_NUM_ROWS = 221
VERSION = "1.4.0"

# v1.1: read-only EXT used for negotiation context (arg signatures verified statically)
EXT_GET_DIFFICULTY = 918    # GameManager_GetGlobalDifficultyLevel argc=0 -> int (native PageFooter uses itoa on it)
EXT_DATE_DIFF_DAY = 1251    # DateYMD_DiffInDay(dateA, dateB, 0) -> int days (DLL: CDateYMD::DiffInDay(ecx,edx,r8b))
COLLAPSE_COOLDOWN_DAYS = 30  # after a collapse the same team refuses talks for N days
DIFF_PAT_STEP = 5            # initial patience -= 5 * difficulty level
PAT_FLOOR = 25

# v1.2: native negotiation anchors + native offer-draft row (DYN_contract_cyclist_offer 0xAFF)
EXT_GET_WAGE_DEMAND = 990      # GameManager_GetCyclistWageDemand(cyclistId) -> int (native salary demand)
EXT_TEAM_BUDGET_ANNUAL = 1096  # GameManager_iGetTeamBudgetAnnual(teamId, dateYMD)
EXT_GET_PATIENCE_COUNT = 802   # GameManager_GetCyclistContractPatienceCount(cyclistId) -> int (max tries)
EXT_SIGN_CONTRACT = 908        # GameManager_SignContract(offerRowId 0xAFF) -> GameProcess_Contract::SignContract 0x2d4a80
EXT_TRANSFER_VALIDATION = 1166 # manager-mode only: asserts "not Available cyclist" in personal mode, do NOT call
PAT_POINTS_PER_TRY = 20        # initial patience capped at tries * 20 when native cap > 0
T_OFFER_ROW = 0xAFF            # DYN_contract_cyclist_offer
COL_OC_CYCLIST = 0xA01
COL_OC_TEAM = 0xA02
COL_OC_STATUS = 0xA03
COL_OC_WAGE = 0xA04
COL_OC_YEARS = 0xA05
COL_OC_ROLE = 0xA08
COL_OC_PATIENCE = 0xA0C
COL_OC_DATE = 0xA0D
OFFER_STATUS_DRAFT = 9         # outside the native 4..8 enum: marks a mod-owned draft row
OFFER_STATUS_SIGN = 4          # native 0xAFF status that drives Contract_SetOfferStatus -> EXT 908

# Column IDs (verified against DLL + sqlite + global slots)
COL_TEAM_BUDGET = 0x2C36
COL_TEAM_NAME = 0x2C01
CY_POWER_COLS = [0xB22, 0xB25, 0xB2E, 0xB34, 0xB43]
T_CONTRACT = 0x9FF
COL_C_FK_CYCLIST = 0x901
COL_C_FK_TEAM = 0x902
COL_C_WAGE = 0x904
COL_C_ACTIVE = 0x907
COL_C_ROLE = 0x90C
COL_C_YBEG = 0x90D
COL_C_YEND = 0x90E

# DYN_procyclist_contract_offer (0xDDFF)
T_OFFER = 0xDDFF
COL_O_FKTEAM = 0xDD01
COL_O_INTEREST = 0xDD04

# GAM_procyclist_data (0xCBFF)
T_PROC_DATA = 0xCBFF
COL_PD_CONST = 0xCB01
COL_PD_VALUE = 0xCB02

MAX_CANDS = 16

# Static expanded pool (24 teams): (teamId, fallbackBudgetIfZero)
STATIC_POOL = [
    (16, 16285000), (33, 13136000), (14, 12905000), (2, 12548000), (3, 11026000),
    (37, 8327000), (10, 6293000), (97, 5641000), (42, 4857000), (99, 4731000),
    (107, 3041000), (11, 12000000), (5, 10000000), (9, 9500000), (13, 10000000),
    (20, 9000000), (125, 9000000), (15, 7500000), (34, 4031000), (6, 8000000),
    (12, 7500000), (81, 1114000), (60, 825000), (35, 3500000),
]

POWER_BANDS = [
    (440, 480000), (420, 360000), (400, 270000), (380, 200000),
    (360, 150000), (340, 115000), (320, 85000),
]
BUDGET_BANDS = [(15000000, 80000), (12000000, 20000), (9000000, 0)]
INT_VAL_BANDS = [(180, 50000), (150, 30000), (120, 15000), (90, 0), (60, -10000)]
PAT_INIT_BANDS = [(180, 100), (150, 85), (120, 70), (90, 60)]
ROLE_DELTA = {0: 100000, 1: 90000, 2: 60000, 3: 25000, 4: 0, 5: -20000, 6: -35000}
BON_CAP_BUD_BANDS = [(15000000, 220000), (12000000, 150000), (9000000, 90000), (6000000, 50000)]
BON_CAP_INT_BANDS = [(180, 80000), (150, 40000), (120, 20000)]
BON_INIT_BANDS = [(150000, 50000), (100000, 35000), (60000, 25000)]

# Action codes for deferred ComboBoxReturnID dispatcher
ACT_TEAM_PREV = 101
ACT_TEAM_NEXT = 102
ACT_TEAM_OK = 103
ACT_ROLE_NEXT = 104
ACT_ROLE_PREV = 105
ACT_ROLE_OK = 106
ACT_WARN_ACK = 107
ACT_YEARS_NEXT = 109
ACT_YEARS_PREV = 110
ACT_YEARS_OK = 111
ACT_SAL_RAISE = 113
ACT_SAL_LOWER = 114
ACT_SAL_CONFIRM = 115
ACT_BON_RAISE = 116
ACT_BON_LOWER = 117
ACT_BON_BACK = 118
ACT_BON_SIGN = 119


class Ctx:
    def __init__(self, info: ChkInfo, keys: dict[str, int], space_sid: int, bonus_const_sid: int,
                 *, reference_labels: tuple[int, int, int] | None = None):
        self.info = info
        self.k = keys
        self.space_sid = space_sid
        self.bonus_const_sid = bonus_const_sid
        self.reference_labels = reference_labels

    def g(self, name):
        return lambda a: env_get_int(a, self.k[name])

    def s(self, name, emit):
        return lambda a: env_set_int(a, self.k[name], emit)


def push_switch_int(a: Asm, emit_key, mapping: dict[int, int], default_val: int):
    """Push mapping[k] onto stack by emit_key() value, else default_val. Stack delta = +1."""
    end = a.ulabel("sw_end")
    for kv, vv in mapping.items():
        nxt = a.ulabel("sw_nxt")
        if_ne(a, emit_key, kv, nxt)
        a.imm(vv)
        a.jmp_label(end)
        a.label(nxt)
    a.imm(default_val)
    a.label(end)


def push_band(a: Asm, val_emit, bands, default_val: int):
    """Stack delta = +1."""
    band_value(a, val_emit, bands, default_val)


def emit_cand_tid(a: Asm, ctx: Ctx, idx: int):
    env_get_int(a, ctx.k[f"K_TID{idx}"])


def append_candidate(a: Asm, ctx: Ctx, value_emit_t, value_emit_i):
    """If K_NCAND < 16, append candidate (assumed deduped) at index NCAND; NCAND += 1."""
    end = a.ulabel("app_done")
    for idx in range(MAX_CANDS):
        nxt = a.ulabel("app_nxt")
        if_ne(a, ctx.g("K_NCAND"), idx, nxt)
        env_set_int(a, ctx.k[f"K_TID{idx}"], value_emit_t)
        env_set_int(a, ctx.k[f"K_TIN{idx}"], value_emit_i)
        a.jmp_label(end)
        a.label(nxt)
    a.label(end)
    env_set_int(a, ctx.k["K_NCAND"],
                lambda a: (env_get_int(a, ctx.k["K_NCAND"]), a.imm(1), a.add()))


def emit_add_dedup_candidate(a: Asm, ctx: Ctx, t_emit, i_emit):
    """Append candidate if not already in list and NCAND < 16. t_emit/i_emit must be pure reads."""
    dup_found = a.ulabel("dup_found")
    add_go = a.ulabel("add_go")
    skip_l = a.ulabel("add_skip")
    if_lt(a, ctx.g("K_NCAND"), lambda a: a.imm(MAX_CANDS), add_go)
    a.jmp_label(skip_l)
    a.label(add_go)
    for j in range(MAX_CANDS):
        skip_cmp = a.ulabel("dc_skip")
        do_cmp = a.ulabel("do_cmp")
        if_ge(a, ctx.g("K_NCAND"), lambda a, j=j: a.imm(j + 1), do_cmp)
        a.jmp_label(skip_cmp)
        a.label(do_cmp)
        emit_cand_tid(a, ctx, j)
        t_emit(a)
        a.eq0()
        a.jtrue(dup_found)
        a.label(skip_cmp)
    append_candidate(a, ctx, t_emit, i_emit)
    a.jmp_label(skip_l)
    a.label(dup_found)
    a.label(skip_l)


def emit_resolve_budget(a: Asm, ctx: Ctx):
    """Compute budget for K_TEAM into K_BUDG (DB 0x2C36 if >0 else static fallback)."""
    env_set_int(a, ctx.k["K_BUDG"], lambda a: ji(a, ctx.info, COL_TEAM_BUDGET, ctx.g("K_TEAM")))
    use_fb, done = a.ulabel("bud_fb"), a.ulabel("bud_done")
    if_eq(a, ctx.g("K_BUDG"), 0, use_fb)
    a.jmp_label(done)
    a.label(use_fb)

    def emit_fb_budget(a2):
        end_b = a2.ulabel("fb_end")
        for tid, fb in STATIC_POOL:
            nxt = a2.ulabel("fb_nxt")
            if_ne(a2, ctx.g("K_TEAM"), tid, nxt)
            a2.imm(fb)
            a2.jmp_label(end_b)
            a2.label(nxt)
        a2.imm(8000000)
        a2.label(end_b)

    env_set_int(a, ctx.k["K_BUDG"], emit_fb_budget)
    a.label(done)


def emit_sync_cur_cand(a: Asm, ctx: Ctx):
    """Set K_TEAM = TID[K_CAND], K_INT = TIN[K_CAND], then resolve K_BUDG."""
    def emit_cur(arr_name):
        def _e(a2):
            end_i = a2.ulabel("cc_end")
            for idx in range(MAX_CANDS - 1):
                nxt = a2.ulabel("cc_nxt")
                if_ne(a2, ctx.g("K_CAND"), idx, nxt)
                env_get_int(a2, ctx.k[f"{arr_name}{idx}"])
                a2.jmp_label(end_i)
                a2.label(nxt)
            env_get_int(a2, ctx.k[f"{arr_name}{MAX_CANDS - 1}"])
            a2.label(end_i)
        return _e

    env_set_int(a, ctx.k["K_TEAM"], emit_cur("K_TID"))
    env_set_int(a, ctx.k["K_INT"], emit_cur("K_TIN"))
    emit_resolve_budget(a, ctx)


def emit_store_cur_interest(a: Asm, ctx: Ctx):
    """Persist K_INT into TIN[K_CAND]."""
    end = a.ulabel("sct_done")
    for idx in range(MAX_CANDS):
        nxt = a.ulabel("sct_nxt")
        if_ne(a, ctx.g("K_CAND"), idx, nxt)
        env_set_int(a, ctx.k[f"K_TIN{idx}"], ctx.g("K_INT"))
        a.jmp_label(end)
        a.label(nxt)
    a.label(end)


def emit_build_candidates(a: Asm, ctx: Ctx):
    """Build up to 16 deduped candidates: current team -> native offer teams -> static pool."""
    env_set_int(a, ctx.k["K_NCAND"], lambda a: a.imm(0))
    # current team from DYN_cyclist.fkIDteam (0xB04)
    env_set_int(a, ctx.k["K_CURT"], lambda a: ji(a, ctx.info, 0xB04, ctx.g("K_RIDER")))
    cur_ok, cur_done = a.ulabel("cur_ok"), a.ulabel("cur_done")
    if_ge(a, ctx.g("K_CURT"), lambda a: a.imm(1), cur_ok)
    a.jmp_label(cur_done)
    a.label(cur_ok)
    # exclude free-agent pseudo team 119
    l_not119, l_skip119 = a.ulabel("n119"), a.ulabel("s119")
    if_eq(a, ctx.g("K_CURT"), 119, l_skip119)
    a.jmp_label(l_not119)
    a.label(l_skip119)
    a.jmp_label(cur_done)
    a.label(l_not119)
    env_set_int(a, ctx.k["K_TID0"], ctx.g("K_CURT"))
    env_set_int(a, ctx.k["K_TIN0"], lambda a: a.imm(110))
    env_set_int(a, ctx.k["K_NCAND"], lambda a: a.imm(1))
    a.label(cur_done)

    # scan offer table keys 1..80 with DB_IsKey guard
    env_set_int(a, ctx.k["K_LOOPK"], lambda a: a.imm(1))
    loop_top, loop_body, loop_next, loop_end = [a.ulabel(x) for x in ("ltop", "lbody", "lnext", "lend")]
    a.label(loop_top)
    if_lt(a, ctx.g("K_LOOPK"), lambda a: a.imm(81), loop_body)
    a.jmp_label(loop_end)
    a.label(loop_body)
    is_key = a.ulabel("is_key")
    a.glob(GLOB_DB)
    a.imm(T_OFFER)
    env_get_int(a, ctx.k["K_LOOPK"])
    a.call(EXT_DB_IS_KEY, 3)
    a.jtrue(is_key)
    a.jmp_label(loop_next)
    a.label(is_key)
    t_emit = lambda a2: ji(a2, ctx.info, COL_O_FKTEAM, ctx.g("K_LOOPK"))
    t_pos, t_notfree = a.ulabel("t_pos"), a.ulabel("t_nf")
    if_ge(a, t_emit, lambda a: a.imm(1), t_pos)
    a.jmp_label(loop_next)
    a.label(t_pos)
    if_ne(a, t_emit, 119, t_notfree)
    a.jmp_label(loop_next)
    a.label(t_notfree)
    i_emit = lambda a2: ji(a2, ctx.info, COL_O_INTEREST, ctx.g("K_LOOPK"))
    emit_add_dedup_candidate(a, ctx, t_emit, i_emit)
    a.label(loop_next)
    env_set_int(a, ctx.k["K_LOOPK"],
                lambda a: (env_get_int(a, ctx.k["K_LOOPK"]), a.imm(1), a.add()))
    a.jmp_label(loop_top)
    a.label(loop_end)

    for tid, _fb in STATIC_POOL:
        emit_add_dedup_candidate(
            a, ctx,
            lambda a2, tid=tid: a2.imm(tid),
            lambda a2: a2.imm(95),
        )


def get_team_name(a: Asm, ctx: Ctx, team_emit):
    a.glob(GLOB_DB)
    a.imm(COL_TEAM_NAME)
    a.call(EXT_JOIN, 2)
    a.glob(GLOB_ONE)
    team_emit(a)
    a.call(241, 3)


def sum_power(a: Asm, ctx: Ctx):
    ji(a, ctx.info, CY_POWER_COLS[0], ctx.g("K_RIDER"))
    for c in CY_POWER_COLS[1:]:
        ji(a, ctx.info, c, ctx.g("K_RIDER"))
        a.add()


def emit_role_name(a: Asm, ctx: Ctx):
    # Verified internal helper GetContractRoleName(role) -> localized string on stack
    ctx.g("K_ROLE")(a)
    a.icall(ICALL_ROLE_NAME, 1)


def if_eq_emit(a: Asm, e1, e2, target_label: str):
    e1(a)
    e2(a)
    a.eq0()
    a.jtrue(target_label)


def if_ne_emit(a: Asm, e1, e2, target_label: str):
    e1(a)
    e2(a)
    a.eq0()
    a.jfalse(target_label)


ACT_BACK_TEAM = 120
ACT_BACK_ROLE = 121
ACT_CDOWN_ACK = 122  # v1.1: cooldown notice dismissed -> back to team select


# --- clean layoff (PoC29 semantics, stored in appended code so cave not needed) ---

def emit_clean_layoff_body(a: Asm, ctx: Ctx):
    """Clobbers VM frame slots 0..3 (same as original PoC29 cave handler)."""
    info = ctx.info
    rider = ctx.g("K_RIDER")
    env_set_int(a, ctx.k["K_RIDER"], lambda a2: a2.elem(2, 0))
    # frame[3] = riderId for compact PoC29 body reuse
    a.elem(2, 0)
    a.store(3)
    K3 = lambda a: a.val(3)
    # nextK in frame[1]
    ji(a, info, 0xB8C, K3)
    a.store(1)
    skip_del = a.ulabel("skip_next_del")
    a.val(1)
    a.jfalse(skip_del)
    a.glob(GLOB_DB)
    a.glob(0x35B)
    a.glob(GLOB_ONE)
    a.val(1)
    a.call(EXT_DB_DELETE_ROW, 4)
    a.pop()
    a.glob(GLOB_DB)
    a.glob(0x35B)
    a.call(EXT_DB_DELETE_NOW, 2)
    a.pop()
    a.label(skip_del)

    def s_c(col, vf):
        si_col(a, info, col, K3, vf)

    s_c(0xB04, lambda a: a.imm(119))
    s_c(0xB05, lambda a: a.glob(GLOB_ZERO))
    s_c(0xB8C, lambda a: a.glob(GLOB_ZERO))
    # GAM_user key 1 col 0x697 -> 119
    a.glob(GLOB_DB)
    a.glob(0x697)
    a.call(EXT_JOIN, 2)
    a.glob(GLOB_ONE)
    a.glob(GLOB_ONE)
    a.imm(119)
    a.call(246, 4)
    a.pop()
    # news row
    a.glob(GLOB_DB)
    a.imm(0x17FF)
    a.glob(GLOB_ONE)
    a.call(EXT_DB_ADD_ROW, 3)
    a.store(0)
    KN = lambda a: a.val(0)
    si_col(a, info, 0x170B, KN, lambda a: a.imm(10349))
    si_col(a, info, 0x170C, KN, lambda a: a.imm(10348))
    si_col(a, info, 0x1703, KN, lambda a: a.imm(6))
    si_col(a, info, 0x1705, KN, lambda a: a.call(EXT_DATE_YMD_CURRENT_DATE, 0))

    def tag(name_sid, val_fn, bit):
        a.glob(GLOB_DB)
        a.imm(0x18FF)
        a.glob(GLOB_ONE)
        a.call(EXT_DB_ADD_ROW, 3)
        a.store(1)
        KT = lambda a: a.val(1)
        si_col(a, info, 0x1801, KT, KN)
        sz_col(a, info, 0x1802, KT, lambda a: a.string(name_sid))
        sz_col(a, info, 0x1803, KT, val_fn)
        si_col(a, info, 0x1804, KT, lambda a, b=bit: a.imm(b))

    tag(0x839, lambda a: (K3(a), a.call(EXT_ITOA, 1)), 3)
    tag(0x83A, lambda a: (cjoin(a, info, 0xB02), a.glob(GLOB_ONE), K3(a), a.call(241, 3)), 1)
    tag(0x83B, lambda a: (cjoin(a, info, 0xB01), a.glob(GLOB_ONE), K3(a), a.call(241, 3)), 1)
    a.glob(GLOB_DB)
    a.call(EXT_DB_SYNC, 1)
    a.pop()
    a.elem(2, 15)
    a.string(0x838)  # 'Hide'
    a.call(EXT_GUI_POST, 2)
    a.pop()


def emit_news(a: Asm, ctx: Ctx, title_id: int, body_id: int):
    info = ctx.info
    done = a.ulabel("news_done")
    a.glob(GLOB_DB)
    a.imm(0x17FF)
    a.glob(GLOB_ONE)
    a.call(EXT_DB_ADD_ROW, 3)
    a.store(2)
    KN = lambda a: a.val(2)
    if_lt(a, KN, lambda x: x.imm(1), done)
    si_col(a, info, 0x170B, KN, lambda a: a.imm(title_id))
    si_col(a, info, 0x170C, KN, lambda a: a.imm(body_id))
    si_col(a, info, 0x1703, KN, lambda a: a.imm(6))
    si_col(a, info, 0x1705, KN, lambda a: a.call(EXT_DATE_YMD_CURRENT_DATE, 0))

    def tag(name_sid, val_fn, bit):
        a.glob(GLOB_DB)
        a.imm(0x18FF)
        a.glob(GLOB_ONE)
        a.call(EXT_DB_ADD_ROW, 3)
        a.store(1)
        KT = lambda a: a.val(1)
        if_lt(a, KT, lambda x: x.imm(1), done)
        si_col(a, info, 0x1801, KT, KN)
        sz_col(a, info, 0x1802, KT, lambda a: a.string(name_sid))
        sz_col(a, info, 0x1803, KT, val_fn)
        si_col(a, info, 0x1804, KT, lambda a, b=bit: a.imm(b))

    rider = ctx.g("K_RIDER")
    tag(0x839, lambda a: (rider(a), a.call(EXT_ITOA, 1)), 3)
    tag(0x83A, lambda a: (cjoin(a, info, 0xB02), a.glob(GLOB_ONE), rider(a), a.call(241, 3)), 1)
    tag(0x83B, lambda a: (cjoin(a, info, 0xB01), a.glob(GLOB_ONE), rider(a), a.call(241, 3)), 1)
    a.label(done)


# --- diagnostic build ---

def build_diag(ctx: Ctx):
    a = Asm()
    end = a.ulabel("diag_end")
    rider = ctx.g("K_RIDER")
    env_set_int(a, ctx.k["K_RIDER"], lambda a2: a2.elem(2, 0))

    out = []

    def S(sid):
        out.append(lambda a, sid=sid: a.string(sid))

    def L(lid):
        out.append(lambda a, lid=lid: a.loc(lid))

    def N(em):
        out.append(lambda a, em=em: (em(a), a.call(EXT_ITOA, 1)))

    def T(fn):
        out.append(fn)

    L(18176); S(STR_NL)
    N(rider); S(STR_COLON); N(lambda a: sum_power(a, ctx)); S(ctx.space_sid)
    N(lambda a: ji(a, ctx.info, 0xB04, rider)); S(STR_COLON)
    N(lambda a: ji(a, ctx.info, COL_C_ROLE, lambda a2: ji(a2, ctx.info, 0xB05, rider)))
    S(STR_NL)

    # offer row key 1 columns
    for col in (0xDD01, 0xDD02, 0xDD03, 0xDD04, 0xDD05, 0xDD09):
        N(lambda a, c=col: ji(a, ctx.info, c, lambda a2: a2.imm(1)))
        S(STR_COMMA)
    S(STR_NL)

    # Join_iFind for team 16 + read interest at found key
    def emit_ifind16(a):
        cjoin(a, ctx.info, COL_O_FKTEAM)
        a.glob(GLOB_ONE)
        a.imm(16)
        a.call(EXT_JOIN_I_FIND, 3)
    N(emit_ifind16); S(STR_COLON); N(lambda a: ji(a, ctx.info, COL_O_INTEREST, emit_ifind16))
    S(STR_COMMA)
    N(lambda a: (a.glob(GLOB_DB), a.imm(T_OFFER), a.imm(1), a.call(EXT_DB_IS_KEY, 3)))
    N(lambda a: (a.glob(GLOB_DB), a.imm(T_OFFER), a.imm(9999), a.call(EXT_DB_IS_KEY, 3)))
    S(STR_NL)

    # GAM_procyclist_data row 10: CONSTANT and value
    T(lambda a: jsz(a, ctx.info, COL_PD_CONST, lambda a2: a2.imm(10)))
    S(STR_COLON)
    N(lambda a: ji(a, ctx.info, COL_PD_VALUE, lambda a2: a2.imm(10)))
    S(STR_NL)

    # TimeGetTimeInMs
    N(lambda a: a.call(EXT_TIME_GET_MS, 0))
    S(STR_NL)

    # role names via icall roles 0,1,2
    for r in (0, 1, 2):
        T(lambda a, r=r: (a.imm(r), a.icall(ICALL_ROLE_NAME, 1)))
        S(STR_COMMA)
    S(STR_NL)

    # bonus write test into GAM_procyclist_data (cloned save only!)
    ktmp = ctx.k["K_TMP2"]
    env_set_int(a, ktmp, lambda a2: (a2.glob(GLOB_DB), a2.imm(T_PROC_DATA), a2.glob(GLOB_ONE), a2.call(EXT_DB_ADD_ROW, 3)))
    sz_col(a, ctx.info, COL_PD_CONST, lambda a2: env_get_int(a2, ktmp), lambda a2: a2.string(ctx.bonus_const_sid))
    si_col(a, ctx.info, COL_PD_VALUE, lambda a2: env_get_int(a2, ktmp), lambda a2: a2.imm(12345))
    N(lambda a: env_get_int(a, ktmp)); S(STR_COLON)
    N(lambda a: ji(a, ctx.info, COL_PD_VALUE, lambda a2: env_get_int(a2, ktmp)))

    emit_open_box(a, lambda a: cat_list(a, out), 1)
    a.label(end)
    a.jmp(EPILOGUE_ONCLICK)
    return {"start": a}


# --- full negotiation screens & model ---

def emit_cand_pos_str(a: Asm, ctx: Ctx):
    env_get_int(a, ctx.k["K_CAND"])
    a.imm(1)
    a.add()
    a.call(EXT_ITOA, 1)


def emit_itoa_env(a: Asm, ctx: Ctx, name: str):
    env_get_int(a, ctx.k[name])
    a.call(EXT_ITOA, 1)


def salary_reference_parts(ctx: Ctx):
    """Text only. Preserve the standalone dialog byte for byte unless opted in.

    Build 27476508 直接证据: 0x41EC0D GetMyProCyclist → 0x41EC14 EXT 990.
    start already stores EXT 990(K_RIDER) in K_WDEM. 月薪量级为强推断。
    0x2C5946..0x2C5964: GetMySeasonTeamId, AddYear(CurrentDate(), 1),
    EXT 1096. Here use the displayed candidate (emit_sync_cur_cand) and
    today's YMD, not the finance graph's projection or K_BUDG fallback.
    """
    if ctx.reference_labels is None:
        return [lambda a: a.loc(4095), lambda a: a.string(STR_COLON),
                lambda a: emit_itoa_env(a, ctx, "K_WDEM")]

    demand, annual, _ = ctx.reference_labels

    def annual_budget(a):
        ctx.g("K_TEAM")(a)
        a.call(EXT_DATE_YMD_CURRENT_DATE, 0)
        a.call(EXT_TEAM_BUDGET_ANNUAL, 2)
        a.call(EXT_ITOA, 1)

    return [lambda a: a.string(demand), lambda a: a.string(STR_COLON),
            lambda a: emit_itoa_env(a, ctx, "K_WDEM"), lambda a: a.string(STR_NL),
            lambda a: a.string(annual), lambda a: a.string(STR_COLON), annual_budget]


def emit_show_team(a: Asm, ctx: Ctx, end_label: str):
    emit_sync_cur_cand(a, ctx)
    env_set_int(a, ctx.k["K_STEP"], lambda a: a.imm(1))

    def txt(a):
        cat_list(a, [
            lambda a: a.loc(18724), lambda a: a.string(STR_NL),  # 合同谈判
            lambda a: a.loc(356), lambda a: a.string(STR_COLON),  # 车队:
            lambda a: get_team_name(a, ctx, ctx.g("K_TEAM")),
            lambda a: a.string(ctx.space_sid),
            lambda a: emit_cand_pos_str(a, ctx),
            lambda a: a.string(STR_COMMA),  # visual separator between i and N (comma ok)
            lambda a: emit_itoa_env(a, ctx, "K_NCAND"),
            lambda a: a.string(STR_NL),
            lambda a: a.string(ctx.reference_labels[2]) if ctx.reference_labels else a.loc(1942),
            lambda a: a.string(STR_COLON),
            lambda a: emit_itoa_env(a, ctx, "K_BUDG"),
            lambda a: a.string(STR_NL),
            lambda a: a.loc(6404), lambda a: a.string(STR_COLON),  # 兴趣
            lambda a: emit_itoa_env(a, ctx, "K_INT"),
            lambda a: a.string(STR_NL),
            lambda a: a.loc(1677), lambda a: a.string(STR_COLON),  # v1.1 难度
            lambda a: emit_itoa_env(a, ctx, "K_DIFF"),
            lambda a: a.string(STR_NL),
        ] + salary_reference_parts(ctx) + [
            lambda a: a.string(STR_NL),
            lambda a: a.loc(786), lambda a: a.string(STR_COLON), lambda a: a.loc(232),  # 确定:选择车队
            lambda a: a.string(STR_COMMA),
            lambda a: a.loc(4083), lambda a: a.string(STR_COLON), lambda a: a.loc(1412), lambda a: a.string(STR_PLUS),  # 是:更换+
            lambda a: a.string(STR_COMMA),
            lambda a: a.loc(1388), lambda a: a.string(STR_COLON), lambda a: a.loc(1412), lambda a: a.string(STR_MINUS),  # 否:更换-
            lambda a: a.string(STR_COMMA),
            lambda a: a.loc(322),  # 取消
        ])
    emit_open_box(a, txt, 1 | 2 | 4 | 8)


def emit_role_min_power(a: Asm, ctx: Ctx):
    push_switch_int(a, ctx.g("K_ROLE"), {i: ROLE_MIN_POWER[i] for i in range(7)}, 0)


def emit_show_role(a: Asm, ctx: Ctx, end_label: str):
    env_set_int(a, ctx.k["K_STEP"], lambda a: a.imm(2))

    def txt(a):
        cat_list(a, [
            lambda a: a.loc(356), lambda a: a.string(STR_COLON),
            lambda a: get_team_name(a, ctx, ctx.g("K_TEAM")),
            lambda a: a.string(STR_NL),
            lambda a: a.loc(2025), lambda a: a.string(STR_COLON),  # 角色: 名称
            lambda a: emit_role_name(a, ctx),
            lambda a: a.string(STR_NL),
            lambda a: a.loc(4065), lambda a: a.string(STR_COLON),  # 能力: 当前, 该角色门槛
            lambda a: emit_itoa_env(a, ctx, "K_POW"),
            lambda a: a.string(STR_COMMA),
            lambda a: (emit_role_min_power(a, ctx), a.call(EXT_ITOA, 1)),
            lambda a: a.string(STR_NL),
            lambda a: a.loc(786), lambda a: a.string(STR_COLON), lambda a: a.loc(840),  # 确定:下一步
            lambda a: a.string(STR_COMMA),
            lambda a: a.loc(4083), lambda a: a.string(STR_COLON), lambda a: a.loc(2025), lambda a: a.string(STR_PLUS),
            lambda a: a.string(STR_COMMA),
            lambda a: a.loc(1388), lambda a: a.string(STR_COLON), lambda a: a.loc(2025), lambda a: a.string(STR_MINUS),
            lambda a: a.string(STR_COMMA),
            lambda a: a.loc(322), lambda a: a.string(STR_COLON), lambda a: a.loc(232),  # 取消:选择车队
        ])
    emit_open_box(a, txt, 1 | 2 | 4 | 8)


def emit_show_years(a: Asm, ctx: Ctx, end_label: str):
    env_set_int(a, ctx.k["K_STEP"], lambda a: a.imm(3))

    def txt(a):
        cat_list(a, [
            lambda a: a.loc(356), lambda a: a.string(STR_COLON),
            lambda a: get_team_name(a, ctx, ctx.g("K_TEAM")),
            lambda a: a.string(STR_NL),
            lambda a: a.loc(2025), lambda a: a.string(STR_COLON),
            lambda a: emit_role_name(a, ctx),
            lambda a: a.string(STR_NL),
            lambda a: a.loc(447), lambda a: a.string(STR_COLON),  # 期限
            lambda a: emit_itoa_env(a, ctx, "K_YEARS"),
            lambda a: a.string(ctx.space_sid), lambda a: a.loc(2039),
            lambda a: a.string(STR_NL),
            lambda a: a.loc(786), lambda a: a.string(STR_COLON), lambda a: a.loc(840),  # 确定:下一步
            lambda a: a.string(STR_COMMA),
            lambda a: a.loc(4083), lambda a: a.string(STR_COLON), lambda a: a.loc(447), lambda a: a.string(STR_PLUS),
            lambda a: a.string(STR_COMMA),
            lambda a: a.loc(1388), lambda a: a.string(STR_COLON), lambda a: a.loc(447), lambda a: a.string(STR_MINUS),
            lambda a: a.string(STR_COMMA),
            lambda a: a.loc(322), lambda a: a.string(STR_COLON), lambda a: a.loc(2025),  # 取消:角色
        ])
    emit_open_box(a, txt, 1 | 2 | 4 | 8)


def clamp_toff_to_val(a: Asm, ctx: Ctx):
    ok = a.ulabel("clamp_tok")
    if_ge(a, ctx.g("K_VAL"), ctx.g("K_TOFF"), ok)
    env_set_int(a, ctx.k["K_TOFF"], ctx.g("K_VAL"))
    a.label(ok)


def clamp_bon_to_cap(a: Asm, ctx: Ctx):
    ok = a.ulabel("clamp_bok")
    if_ge(a, ctx.g("K_BCAP"), ctx.g("K_BON"), ok)
    env_set_int(a, ctx.k["K_BON"], ctx.g("K_BCAP"))
    a.label(ok)


def emit_add_env_int(a: Asm, ctx: Ctx, name: str, emit_delta):
    """K_name += emit_delta()."""
    def _val(a):
        env_get_int(a, ctx.k[name])
        emit_delta(a)
        a.add()
    env_set_int(a, ctx.k[name], _val)


def emit_init_negotiation(a: Asm, ctx: Ctx):
    env_set_int(a, ctx.k["K_VAL"], lambda a: band_value(a, ctx.g("K_POW"), POWER_BANDS, 55000))
    emit_add_env_int(a, ctx, "K_VAL", lambda a: band_value(a, ctx.g("K_BUDG"), BUDGET_BANDS, -45000))
    emit_add_env_int(a, ctx, "K_VAL", lambda a: push_switch_int(
        a, ctx.g("K_YEARS"), {1: -30000, 3: 25000, 4: 25000, 5: 25000}, 0))
    emit_add_env_int(a, ctx, "K_VAL", lambda a: push_switch_int(a, ctx.g("K_ROLE"), ROLE_DELTA, 0))
    emit_add_env_int(a, ctx, "K_VAL", lambda a: band_value(a, ctx.g("K_INT"), INT_VAL_BANDS, -20000))

    vok = a.ulabel("v_floor_ok")
    if_ge(a, ctx.g("K_VAL"), lambda a: a.imm(40000), vok)
    env_set_int(a, ctx.k["K_VAL"], lambda a: a.imm(40000))
    a.label(vok)

    # v1.2: native salary demand anchors the meeting point (EXT 990, 0 = no data)
    wd_ok = a.ulabel("wdem_ok")
    if_ge(a, ctx.g("K_VAL"), ctx.g("K_WDEM"), wd_ok)
    env_set_int(a, ctx.k["K_VAL"], ctx.g("K_WDEM"))
    a.label(wd_ok)

    env_set_int(a, ctx.k["K_TOFF"], lambda a: (ctx.g("K_VAL")(a), a.imm(20000), a.sub()))
    env_set_int(a, ctx.k["K_PASK"], lambda a: (ctx.g("K_VAL")(a), a.imm(40000), a.add()))
    env_set_int(a, ctx.k["K_PAT"], lambda a: band_value(a, ctx.g("K_INT"), PAT_INIT_BANDS, 45))
    # v1.1: difficulty makes teams stingier with patience: K_PAT -= DIFF_PAT_STEP * K_DIFF (floor PAT_FLOOR)
    def emit_diff_pat(a):
        ctx.g("K_DIFF")(a)
        for _ in range(DIFF_PAT_STEP - 1):
            ctx.g("K_DIFF")(a)
            a.add()
    env_set_int(a, ctx.k["K_PAT"], lambda a: (ctx.g("K_PAT")(a), emit_diff_pat(a), a.sub()))
    pat_floor_ok = a.ulabel("pat_floor_ok")
    if_ge(a, ctx.g("K_PAT"), lambda a: a.imm(PAT_FLOOR), pat_floor_ok)
    env_set_int(a, ctx.k["K_PAT"], lambda a: a.imm(PAT_FLOOR))
    a.label(pat_floor_ok)
    # v1.2: native patience cap (EXT 802 tries) caps the haggling budget at tries * 20
    def emit_pcap_budget(a2):
        ctx.g("K_PCAP")(a2)
        for _ in range(PAT_POINTS_PER_TRY - 1):
            ctx.g("K_PCAP")(a2)
            a2.add()
    pcap_skip = a.ulabel("pcap_skip")
    if_lt(a, ctx.g("K_PCAP"), lambda a2: a2.imm(1), pcap_skip)
    env_set_int(a, ctx.k["K_TMP"], emit_pcap_budget)
    pcap_ok = a.ulabel("pcap_ok")
    if_ge(a, ctx.g("K_TMP"), ctx.g("K_PAT"), pcap_ok)
    env_set_int(a, ctx.k["K_PAT"], ctx.g("K_TMP"))
    a.label(pcap_ok)
    a.label(pcap_skip)
    env_set_int(a, ctx.k["K_MOOD"], lambda a: a.imm(0))

    env_set_int(a, ctx.k["K_BCAP"], lambda a: band_value(a, ctx.g("K_BUDG"), BON_CAP_BUD_BANDS, 20000))
    emit_add_env_int(a, ctx, "K_BCAP", lambda a: band_value(a, ctx.g("K_INT"), BON_CAP_INT_BANDS, 0))
    env_set_int(a, ctx.k["K_BON"], lambda a: band_value(a, ctx.g("K_BCAP"), BON_INIT_BANDS, 15000))


def emit_salary_header(a: Asm, ctx: Ctx):
    l_ag, l_m2, l_m1, l_def, l_end = [a.ulabel(x) for x in ("hag", "hm2", "hm1", "hd", "he")]
    if_ge(a, ctx.g("K_TOFF"), ctx.g("K_PASK"), l_ag)
    if_eq(a, ctx.g("K_MOOD"), 2, l_m2)
    if_eq(a, ctx.g("K_MOOD"), 1, l_m1)
    a.jmp_label(l_def)
    a.label(l_ag); a.loc(18146); a.jmp_label(l_end)
    a.label(l_m2); a.loc(1194); a.jmp_label(l_end)
    a.label(l_m1); a.loc(1195); a.jmp_label(l_end)
    a.label(l_def); a.loc(9985)
    a.label(l_end)


def emit_mood_header(a: Asm, ctx: Ctx, offer_key: str, ask_key: str):
    l_ag, l_m2, l_m1, l_def, l_end = [a.ulabel(x) for x in ("mag", "mm2", "mm1", "md", "me")]
    if_ge(a, ctx.g(offer_key), ctx.g(ask_key), l_ag)
    if_eq(a, ctx.g("K_MOOD"), 2, l_m2)
    if_eq(a, ctx.g("K_MOOD"), 1, l_m1)
    a.jmp_label(l_def)
    a.label(l_ag); a.loc(18146); a.jmp_label(l_end)
    a.label(l_m2); a.loc(1194); a.jmp_label(l_end)
    a.label(l_m1); a.loc(1195); a.jmp_label(l_end)
    a.label(l_def); a.loc(9985)
    a.label(l_end)


def emit_save_salary_round(a: Asm, ctx: Ctx):
    """Settle an accepted ask before saving the bid that the player will see."""
    after_ag = a.ulabel("after_ag")
    if_lt(a, ctx.g("K_TOFF"), ctx.g("K_PASK"), after_ag)
    env_set_int(a, ctx.k["K_TOFF"], ctx.g("K_PASK"))
    env_set_int(a, ctx.k["K_MOOD"], lambda a: a.imm(0))
    a.label(after_ag)
    emit_draft_save(a, ctx, "K_TOFF")


def emit_show_salary(a: Asm, ctx: Ctx, end_label: str):
    env_set_int(a, ctx.k["K_STEP"], lambda a: a.imm(4))

    def txt(a):
        cat_list(a, [
            lambda a: emit_mood_header(a, ctx, "K_TOFF", "K_PASK"),
            lambda a: a.string(STR_NL),
            lambda a: a.loc(356), lambda a: a.string(STR_COLON),
            lambda a: get_team_name(a, ctx, ctx.g("K_TEAM")),
            lambda a: a.string(STR_NL),
            lambda a: a.loc(11620), lambda a: emit_itoa_env(a, ctx, "K_PASK"),
            lambda a: a.string(STR_NL),
            lambda a: a.loc(4123), lambda a: a.string(STR_COLON),
            lambda a: emit_itoa_env(a, ctx, "K_TOFF"),
            lambda a: a.string(STR_NL),
        ] + salary_reference_parts(ctx) + [
            lambda a: a.string(STR_NL),
            lambda a: a.loc(16749), lambda a: a.string(STR_COLON),
            lambda a: emit_itoa_env(a, ctx, "K_PAT"),
            lambda a: a.string(STR_COMMA),
            lambda a: a.loc(6404), lambda a: a.string(STR_COLON),
            lambda a: emit_itoa_env(a, ctx, "K_INT"),
            lambda a: a.string(STR_NL),
            lambda a: a.loc(786), lambda a: a.string(STR_COLON), lambda a: a.loc(4124),
            lambda a: a.string(STR_COMMA),
            lambda a: a.loc(4083), lambda a: a.string(STR_COLON), lambda a: a.loc(4123), lambda a: a.string(STR_PLUS),
            lambda a: a.string(STR_COMMA),
            lambda a: a.loc(1388), lambda a: a.string(STR_COLON), lambda a: a.loc(4123), lambda a: a.string(STR_MINUS),
            lambda a: a.string(STR_COMMA),
            lambda a: a.loc(322),
        ])
    emit_open_box(a, txt, 1 | 2 | 4 | 8)


def emit_show_bonus(a: Asm, ctx: Ctx, end_label: str):
    env_set_int(a, ctx.k["K_STEP"], lambda a: a.imm(5))

    def txt(a):
        cat_list(a, [
            lambda a: emit_mood_header(a, ctx, "K_BON", "K_BASK"),
            lambda a: a.string(STR_NL),
            lambda a: a.loc(356), lambda a: a.string(STR_COLON),
            lambda a: get_team_name(a, ctx, ctx.g("K_TEAM")),
            lambda a: a.string(STR_NL),
            lambda a: a.loc(4123), lambda a: a.string(STR_COLON),
            lambda a: emit_itoa_env(a, ctx, "K_SAL"),
            lambda a: a.string(STR_NL),
            lambda a: a.loc(4124), lambda a: a.string(STR_COLON),
            lambda a: emit_itoa_env(a, ctx, "K_BON"),
            lambda a: a.string(STR_NL),
            lambda a: a.loc(11620), lambda a: emit_itoa_env(a, ctx, "K_BASK"),
            lambda a: a.string(STR_NL),
            lambda a: a.loc(16749), lambda a: a.string(STR_COLON),
            lambda a: emit_itoa_env(a, ctx, "K_PAT"),
            lambda a: a.string(STR_COMMA),
            lambda a: a.loc(447), lambda a: a.string(STR_COLON),
            lambda a: emit_itoa_env(a, ctx, "K_YEARS"),
            lambda a: a.string(ctx.space_sid), lambda a: a.loc(2039),
            lambda a: a.string(STR_NL),
            lambda a: a.loc(786), lambda a: a.string(STR_COLON), lambda a: a.loc(4699),
            lambda a: a.string(STR_COMMA),
            lambda a: a.loc(4083), lambda a: a.string(STR_COLON), lambda a: a.loc(4124), lambda a: a.string(STR_PLUS),
            lambda a: a.string(STR_COMMA),
            lambda a: a.loc(1388), lambda a: a.string(STR_COLON), lambda a: a.loc(4124), lambda a: a.string(STR_MINUS),
            lambda a: a.string(STR_COMMA),
            lambda a: a.loc(322), lambda a: a.string(STR_COLON), lambda a: a.loc(4123),
        ])
    emit_open_box(a, txt, 1 | 2 | 4 | 8)


def emit_join_ifind_team(a: Asm, ctx: Ctx):
    cjoin(a, ctx.info, COL_O_FKTEAM)
    a.glob(GLOB_ONE)
    ctx.g("K_TEAM")(a)
    a.call(EXT_JOIN_I_FIND, 3)


def emit_require_key(a: Asm, table: int, row, miss: str):
    if_lt(a, row, lambda x: x.imm(1), miss)
    a.glob(GLOB_DB)
    a.imm(table)
    row(a)
    a.call(EXT_DB_IS_KEY, 3)
    a.jfalse(miss)


def emit_check_offer(a: Asm, ctx: Ctx, status: int, miss: str):
    row = ctx.g("K_TMP2")
    if status == OFFER_STATUS_SIGN:
        env_set_int(a, ctx.k["K_TMP2"], ctx.g("K_OFF"))
        emit_require_key(a, T_OFFER_ROW, row, miss)
    else:
        if_lt(a, row, lambda x: x.imm(1), miss)
    if_ne(a, lambda x: ji(x, ctx.info, COL_OC_STATUS, row), status, miss)
    if_ne_emit(a, lambda x: ji(x, ctx.info, COL_OC_CYCLIST, row), ctx.g("K_RIDER"), miss)
    if_ne_emit(a, lambda x: ji(x, ctx.info, COL_OC_TEAM, row), ctx.g("K_TEAM"), miss)


def emit_draft_find_valid(a: Asm, ctx: Ctx):
    """Resolve one mod draft by rider and team, never a native offer or a row index."""
    top, nxt, missing, done = [a.ulabel('draft_' + k) for k in ('scan', 'next', 'miss', 'done')]
    env_set_int(a, ctx.k['K_ROWS'], lambda x: (cjoin(x, ctx.info, T_OFFER_ROW),
                                               x.call(EXT_JOIN_GET_NUM_ROWS, 1)))
    env_set_int(a, ctx.k['K_LOOPK'], lambda x: x.imm(0))
    a.label(top)
    if_ge(a, ctx.g('K_LOOPK'), ctx.g('K_ROWS'), missing)

    def key(x):
        # Chk 0x1beb97: Join_GetRow(join, index, 0, 1), unlike Join_iGet's order.
        cjoin(x, ctx.info, T_OFFER_ROW)
        ctx.g('K_LOOPK')(x)
        x.glob(GLOB_ZERO)
        x.glob(GLOB_ONE)
        x.call(EXT_JOIN_GET_ROW, 4)
    env_set_int(a, ctx.k['K_TMP2'], key)
    emit_check_offer(a, ctx, OFFER_STATUS_DRAFT, nxt)
    a.jmp_label(done)
    a.label(nxt)
    emit_add_env_int(a, ctx, 'K_LOOPK', lambda x: x.imm(1))
    a.jmp_label(top)
    a.label(missing)
    env_set_int(a, ctx.k["K_TMP2"], lambda a2: a2.imm(0))
    a.label(done)


def emit_draft_save(a: Asm, ctx: Ctx, wage_key: str, status: int = OFFER_STATUS_DRAFT):
    """Upsert the offer row used as draft (status 9) or native sign input (status 4)."""
    info = ctx.info
    emit_draft_find_valid(a, ctx)
    env_set_int(a, ctx.k["K_OFF"], ctx.g("K_TMP2"))
    have, added, done = [a.ulabel("draft_" + k) for k in ("have", "added", "done")]
    if_ne(a, ctx.g("K_OFF"), 0, have)
    # A failed count cannot establish that this rider/team has no existing draft.
    if_lt(a, ctx.g("K_ROWS"), lambda x: x.imm(0), done)

    def _add(a2):
        a2.glob(GLOB_DB)
        a2.imm(T_OFFER_ROW)
        a2.glob(GLOB_ONE)
        a2.call(EXT_DB_ADD_ROW, 3)
    env_set_int(a, ctx.k["K_OFF"], _add)
    if_ge(a, ctx.g("K_OFF"), lambda x: x.imm(1), added)
    env_set_int(a, ctx.k["K_OFF"], lambda x: x.imm(0))
    a.jmp_label(done)
    a.label(added)
    si_col(a, info, COL_OC_CYCLIST, ctx.g("K_OFF"), ctx.g("K_RIDER"))
    a.label(have)
    si_col(a, info, COL_OC_STATUS, ctx.g("K_OFF"), lambda a2, s=status: a2.imm(s))
    si_col(a, info, COL_OC_TEAM, ctx.g("K_OFF"), ctx.g("K_TEAM"))
    si_col(a, info, COL_OC_WAGE, ctx.g("K_OFF"), ctx.g(wage_key))
    si_col(a, info, COL_OC_YEARS, ctx.g("K_OFF"), ctx.g("K_YEARS"))
    si_col(a, info, COL_OC_ROLE, ctx.g("K_OFF"), ctx.g("K_ROLE"))
    si_col(a, info, COL_OC_PATIENCE, ctx.g("K_OFF"), ctx.g("K_PAT"))
    si_col(a, info, COL_OC_DATE, ctx.g("K_OFF"), lambda a2: a2.call(EXT_DATE_YMD_CURRENT_DATE, 0))
    a.glob(GLOB_DB)
    a.call(EXT_DB_SYNC, 1)
    a.pop()
    a.label(done)


def emit_draft_delete(a: Asm, ctx: Ctx, *, signed=False):
    """Only the exact row just passed to EXT 908 may be deleted in state 4."""
    done = a.ulabel("dd_done")
    if signed:
        emit_check_offer(a, ctx, OFFER_STATUS_SIGN, done)
    else:
        emit_draft_find_valid(a, ctx)
        if_eq(a, ctx.g("K_TMP2"), 0, done)
    a.glob(GLOB_DB)
    a.imm(T_OFFER_ROW)
    a.glob(GLOB_ONE)
    ctx.g("K_TMP2")(a)
    a.call(EXT_DB_DELETE_ROW, 4)
    a.pop()
    a.glob(GLOB_DB)
    a.imm(T_OFFER_ROW)
    a.call(EXT_DB_DELETE_NOW, 2)
    a.pop()
    a.glob(GLOB_DB)
    a.call(EXT_DB_SYNC, 1)
    a.pop()
    a.label(done)
    env_set_int(a, ctx.k["K_OFF"], lambda a2: a2.imm(0))


def emit_collapse(a: Asm, ctx: Ctx, end_label: str):
    info = ctx.info
    emit_draft_delete(a, ctx)
    env_set_int(a, ctx.k["K_CURT"], ctx.g("K_INT"))
    env_set_int(a, ctx.k["K_TMP2"], lambda a: emit_join_ifind_team(a, ctx))

    skip_db = a.ulabel("skip_int_db")
    if_lt(a, ctx.g("K_TMP2"), lambda x: x.imm(1), skip_db)
    if_ne_emit(a, lambda a2: ji(a2, info, COL_O_FKTEAM, ctx.g("K_TMP2")), ctx.g("K_TEAM"), skip_db)
    env_set_int(a, ctx.k["K_INT"], lambda a2: ji(a2, info, COL_O_INTEREST, ctx.g("K_TMP2")))
    env_set_int(a, ctx.k["K_INT"], lambda a2: (ctx.g("K_INT")(a2), a2.imm(40), a2.sub()))
    i_ok = a.ulabel("i_pos_ok")
    if_ge(a, ctx.g("K_INT"), lambda a2: a2.imm(0), i_ok)
    env_set_int(a, ctx.k["K_INT"], lambda a2: a2.imm(0))
    a.label(i_ok)
    si_col(a, info, COL_O_INTEREST, ctx.g("K_TMP2"), ctx.g("K_INT"))
    emit_store_cur_interest(a, ctx)
    a.glob(GLOB_DB)
    a.call(EXT_DB_SYNC, 1)
    a.pop()
    a.label(skip_db)
    env_set_int(a, ctx.k["K_REJT"], ctx.g("K_TEAM"))
    env_set_int(a, ctx.k["K_REJD"], lambda a: a.call(EXT_DATE_YMD_CURRENT_DATE, 0))

    env_set_int(a, ctx.k["K_STEP"], lambda a: a.imm(0))
    emit_news(a, ctx, 18147, 10039)

    def txt(a):
        cat_list(a, [
            lambda a: a.loc(18147), lambda a: a.string(STR_NL),
            lambda a: a.loc(356), lambda a: a.string(STR_COLON),
            lambda a: get_team_name(a, ctx, ctx.g("K_TEAM")),
            lambda a: a.string(STR_NL),
            lambda a: a.loc(6404), lambda a: a.string(STR_COLON),
            lambda a: emit_itoa_env(a, ctx, "K_CURT"),
            lambda a: a.string(STR_MINUS),
            lambda a: emit_itoa_env(a, ctx, "K_INT"),
            lambda a: a.string(STR_NL),
            lambda a: a.loc(1194),
        ])
    emit_open_box(a, txt, 1)
    env_set_int(a, ctx.k["K_TEAM"], lambda a: a.imm(0))
    a.jmp_label(end_label)


def emit_contract_yend(a: Asm):
    a.call(EXT_DATE_YMD_CURRENT_YEAR, 0)


def emit_contract_yend_plus(a: Asm, ctx: Ctx):
    a.call(EXT_DATE_YMD_CURRENT_YEAR, 0)
    ctx.g("K_YEARS")(a)
    a.add()


def emit_sign(a: Asm, ctx: Ctx, end_label: str):
    info = ctx.info
    rider = ctx.g("K_RIDER")
    team = ctx.g("K_TEAM")

    def require_rider_contract(row, miss):
        emit_require_key(a, T_CONTRACT, row, miss)
        if_ne_emit(a, lambda x: ji(x, info, COL_C_FK_CYCLIST, row), rider, miss)

    # Reserve the exact offer before making any changes to existing contracts.
    emit_draft_save(a, ctx, "K_SAL", status=OFFER_STATUS_SIGN)
    emit_check_offer(a, ctx, OFFER_STATUS_SIGN, end_label)

    # v1.2: close the rider's current contract row (deactivate + trim end year to this year)
    # so native payroll/brand-eval queries don't count both old and new contract.
    env_set_int(a, ctx.k["K_TMP"], lambda a2: ji(a2, info, 0xB05, rider))
    no_old = a.ulabel("sign_no_old")
    require_rider_contract(ctx.g("K_TMP"), no_old)
    si_col(a, info, COL_C_ACTIVE, ctx.g("K_TMP"), lambda a2: a2.glob(GLOB_ZERO))
    env_set_int(a, ctx.k["K_TMP2"], lambda a2: (
        ji(a2, info, COL_C_YEND, ctx.g("K_TMP")), a2.call(EXT_DATE_YMD_CURRENT_YEAR, 0), a2.sub()))
    old_y_skip = a.ulabel("sign_old_y_skip")
    if_ge(a, ctx.g("K_TMP2"), lambda a2: a2.imm(0), old_y_skip)
    a.jmp_label(no_old)
    a.label(old_y_skip)
    si_col(a, info, COL_C_YEND, ctx.g("K_TMP"), lambda a2: a2.call(EXT_DATE_YMD_CURRENT_YEAR, 0))
    a.label(no_old)

    # remove old next-year pre-contract row (0xB8C) first: native 908/ActiveContract does
    # not delete it, and leaving it triggers "GetCyclistNewContractNextYear iNewContractsCount=2".
    env_set_int(a, ctx.k["K_TMP2"], lambda a2: ji(a2, info, 0xB8C, rider))
    no_next = a.ulabel("sign_no_next")
    require_rider_contract(ctx.g("K_TMP2"), no_next)
    a.glob(GLOB_DB); a.glob(0x35B); a.glob(GLOB_ONE); ctx.g("K_TMP2")(a); a.call(EXT_DB_DELETE_ROW, 4); a.pop()
    a.glob(GLOB_DB); a.glob(0x35B); a.call(EXT_DB_DELETE_NOW, 2); a.pop()
    a.glob(GLOB_DB); a.call(EXT_DB_SYNC, 1); a.pop()
    a.label(no_next)

    # v1.3: native signing chain. Populate 0xAFF with final negotiated terms + native
    # status 4, then call EXT 908 GameManager_SignContract(offerRowId) -> native
    # GameProcess_Contract::SignContract 0x2d4a80 (creates 0x9FF row, calls ActiveContract
    # 0x2d2d50 to set active/0xB05/0xB04/0xB8C, achievements, team evaluation).
    ctx.g("K_OFF")(a)
    a.call(EXT_SIGN_CONTRACT, 1)
    a.pop()
    # EXT 908 may schedule next season without replacing the current contract.
    # Check the newly populated next slot first, even on a same-team renewal.
    current, found = a.ulabel("sign_current"), a.ulabel("sign_found")
    ck = ctx.g("K_CKEY")

    def read_signed_contract(pointer, miss):
        env_set_int(a, ctx.k["K_CKEY"], lambda x: ji(x, info, pointer, rider))
        require_rider_contract(ck, miss)
        if_ne_emit(a, lambda x: ji(x, info, COL_C_FK_TEAM, ck), team, miss)

    read_signed_contract(0xB8C, current)
    a.jmp_label(found)  # a future contract need not be active yet
    a.label(current)
    read_signed_contract(0xB05, end_label)
    if_eq(a, lambda x: ji(x, info, COL_C_ACTIVE, ck), 0, end_label)
    a.label(found)
    si_col(a, info, COL_C_WAGE, ck, ctx.g("K_SAL"))
    si_col(a, info, COL_C_ROLE, ck, ctx.g("K_ROLE"))
    # Keep the current user team until a scheduled transfer takes effect.
    skip_binding = a.ulabel("sign_skip_binding")
    if_ne_emit(a, lambda x: ji(x, info, 0xB04, rider), team, skip_binding)
    # NOTE: EXT 1166 TransferValidation is manager-mode only -- personal-mode procyclist
    # is not flagged "available for transfer" and calling it asserts in Process_Transfer.cpp.
    a.glob(GLOB_DB); a.glob(0x697); a.call(EXT_JOIN, 2)
    a.glob(GLOB_ONE); a.imm(1); team(a); a.call(246, 4); a.pop()
    a.label(skip_binding)

    # bonus deduction on team budget (when nonzero) + GAM_procyclist_data record row
    env_set_int(a, ctx.k["K_TMP2"], lambda a2: ji(a2, info, COL_TEAM_BUDGET, team))
    skip_bud = a.ulabel("skip_bud_ded")
    if_eq(a, ctx.g("K_TMP2"), 0, skip_bud)
    env_set_int(a, ctx.k["K_TMP2"], lambda a2: (ctx.g("K_TMP2")(a2), ctx.g("K_BON")(a2), a2.sub()))
    bfl = a.ulabel("bud_floor_ok")
    if_ge(a, ctx.g("K_TMP2"), lambda a2: a2.imm(0), bfl)
    env_set_int(a, ctx.k["K_TMP2"], lambda a2: a2.imm(0))
    a.label(bfl)
    si_col(a, info, COL_TEAM_BUDGET, team, ctx.g("K_TMP2"))
    a.label(skip_bud)

    def new_proc_data_row(a2):
        a2.glob(GLOB_DB); a2.imm(T_PROC_DATA); a2.glob(GLOB_ONE); a2.call(EXT_DB_ADD_ROW, 3)
    env_set_int(a, ctx.k["K_TMP2"], new_proc_data_row)
    skip_record = a.ulabel("skip_bonus_record")
    if_lt(a, ctx.g("K_TMP2"), lambda x: x.imm(1), skip_record)
    sz_col(a, info, COL_PD_CONST, ctx.g("K_TMP2"), lambda a2: a2.string(ctx.bonus_const_sid))
    si_col(a, info, COL_PD_VALUE, ctx.g("K_TMP2"), ctx.g("K_BON"))
    a.label(skip_record)

    a.glob(GLOB_DB); a.call(EXT_DB_SYNC, 1); a.pop()
    # v1.2: signing consumes the draft offer row
    emit_draft_delete(a, ctx, signed=True)
    # v1.1: signing clears any rejection cooldown record
    env_set_int(a, ctx.k["K_REJT"], lambda a2: a2.imm(0))
    env_set_int(a, ctx.k["K_REJD"], lambda a2: a2.imm(0))
    emit_news(a, ctx, 4699, 4102)

    def txt(a):
        cat_list(a, [
            lambda a: a.loc(4102), lambda a: a.string(STR_NL),
            lambda a: a.loc(356), lambda a: a.string(STR_COLON),
            lambda a: get_team_name(a, ctx, team),
            lambda a: a.string(STR_NL),
            lambda a: a.loc(4123), lambda a: a.string(STR_COLON), lambda a: emit_itoa_env(a, ctx, "K_SAL"),
            lambda a: a.string(STR_NL),
            lambda a: a.loc(4124), lambda a: a.string(STR_COLON), lambda a: emit_itoa_env(a, ctx, "K_BON"),
            lambda a: a.string(STR_NL),
            lambda a: a.loc(2025), lambda a: a.string(STR_COLON), lambda a: emit_role_name(a, ctx),
            lambda a: a.string(STR_NL),
            lambda a: a.loc(447), lambda a: a.string(STR_COLON), lambda a: emit_itoa_env(a, ctx, "K_YEARS"),
            lambda a: a.string(ctx.space_sid), lambda a: a.loc(2039),
        ])
    emit_open_box(a, txt, 1)
    env_set_int(a, ctx.k["K_STEP"], lambda a: a.imm(0))
    env_set_int(a, ctx.k["K_TEAM"], lambda a: a.imm(0))
    a.call(EXT_GET_THIS, 0)
    a.string(STR_SET_RIDER_ID)
    rider(a)
    a.call(EXT_GUI_POST, 3)
    a.pop()
    a.jmp_label(end_label)


def emit_role_warning(a: Asm, ctx: Ctx, end_label: str):
    env_set_int(a, ctx.k["K_STEP"], lambda a: a.imm(20))

    def txt(a):
        cat_list(a, [
            lambda a: a.loc(1195), lambda a: a.string(STR_COLON),
            lambda a: emit_role_name(a, ctx),
            lambda a: a.string(STR_NL),
            lambda a: a.loc(356), lambda a: a.string(STR_COLON),
            lambda a: get_team_name(a, ctx, ctx.g("K_TEAM")),
            lambda a: a.string(STR_NL),
            lambda a: a.loc(4065), lambda a: a.string(STR_COLON),
            lambda a: emit_itoa_env(a, ctx, "K_POW"),
            lambda a: a.string(STR_COMMA),
            lambda a: (emit_role_min_power(a, ctx), a.call(EXT_ITOA, 1)),
            lambda a: a.string(STR_NL),
            lambda a: a.loc(786),
        ])
    emit_open_box(a, txt, 1)
    a.jmp_label(end_label)


# --- v1.1: collapse cooldown helpers ---

def emit_cool_remaining(a: Asm, ctx: Ctx):
    """K_CDAY = remaining cooldown days (0..COLLAPSE_COOLDOWN_DAYS) for (K_REJT, K_REJD)."""
    def emit_days_since(a2):
        a2.call(EXT_DATE_YMD_CURRENT_DATE, 0)
        env_get_int(a2, ctx.k["K_REJD"])
        a2.glob(GLOB_ZERO)
        a2.call(EXT_DATE_DIFF_DAY, 3)

    env_set_int(a, ctx.k["K_CDAY"], emit_days_since)
    c_ok = a.ulabel("cday_pos")
    if_ge(a, ctx.g("K_CDAY"), lambda a: a.imm(0), c_ok)
    env_set_int(a, ctx.k["K_CDAY"], lambda a: (a.imm(0), ctx.g("K_CDAY")(a), a.sub()))
    a.label(c_ok)
    env_set_int(a, ctx.k["K_CDAY"], lambda a: (a.imm(COLLAPSE_COOLDOWN_DAYS), ctx.g("K_CDAY")(a), a.sub()))
    nz = a.ulabel("cday_nz")
    if_ge(a, ctx.g("K_CDAY"), lambda a: a.imm(1), nz)
    env_set_int(a, ctx.k["K_CDAY"], lambda a: a.imm(0))
    a.label(nz)


def emit_show_cooldown(a: Asm, ctx: Ctx, end_label: str):
    """Team refuses to reopen talks until the cooldown ends (native box, step 21 -> ACT_CDOWN_ACK)."""
    env_set_int(a, ctx.k["K_STEP"], lambda a2: a2.imm(21))

    def txt(a2):
        cat_list(a2, [
            lambda a: a.loc(356), lambda a: a.string(STR_COLON),
            lambda a: get_team_name(a, ctx, ctx.g("K_TEAM")),
            lambda a: a.string(STR_NL),
            lambda a: a.loc(4704), lambda a: a.string(STR_COLON),
            lambda a: emit_itoa_env(a, ctx, "K_CDAY"),
            lambda a: a.string(ctx.space_sid), lambda a: a.loc(1294),
            lambda a: a.string(STR_NL),
            lambda a: a.loc(786),
        ])
    emit_open_box(a, txt, 1)
    a.jmp_label(end_label)


def build_dial_router(ctx: Ctx):
    a = Asm()
    end = a.ulabel("dial_end")
    st_labels = {s: a.ulabel(f"dial_s{s}") for s in (1, 2, 3, 4, 5, 20, 21)}
    for s, lbl in st_labels.items():
        if_eq(a, ctx.g("K_STEP"), s, lbl)
    a.jmp(BODY_DIAL_FALLBACK)

    def emit_dial_step(st, btn_map):
        a.label(st_labels[st])
        ans_labels = {ans: a.ulabel(f"s{st}_ans{ans}") for ans in btn_map}
        for ans, lbl in ans_labels.items():
            if_eq(a, lambda a: a.val(0), ans, lbl)
        # unmapped answer code -> release state and run native handler
        env_set_int(a, ctx.k["K_STEP"], lambda a: a.imm(0))
        a.jmp(BODY_DIAL_FALLBACK)
        for ans, act in btn_map.items():
            a.label(ans_labels[ans])
            env_set_int(a, ctx.k["K_STEP"], lambda a: a.imm(0))
            if act is None:
                env_set_int(a, ctx.k["K_TEAM"], lambda a: a.imm(0))
                a.jmp_label(end)
            else:
                emit_post_next(a, act, MAGIC_PARAM)
                a.jmp_label(end)

    emit_dial_step(1, {1: ACT_TEAM_OK, 2: ACT_TEAM_NEXT, 4: ACT_TEAM_PREV, 8: None})
    emit_dial_step(2, {1: ACT_ROLE_OK, 2: ACT_ROLE_NEXT, 4: ACT_ROLE_PREV, 8: ACT_BACK_TEAM})
    emit_dial_step(3, {1: ACT_YEARS_OK, 2: ACT_YEARS_NEXT, 4: ACT_YEARS_PREV, 8: ACT_BACK_ROLE})
    emit_dial_step(4, {1: ACT_SAL_CONFIRM, 2: ACT_SAL_RAISE, 4: ACT_SAL_LOWER, 8: None})
    emit_dial_step(5, {1: ACT_BON_SIGN, 2: ACT_BON_RAISE, 4: ACT_BON_LOWER, 8: ACT_BON_BACK})
    emit_dial_step(20, {1: ACT_WARN_ACK, 2: ACT_WARN_ACK, 4: ACT_WARN_ACK, 8: ACT_WARN_ACK})
    emit_dial_step(21, {1: ACT_CDOWN_ACK, 2: ACT_CDOWN_ACK, 4: ACT_CDOWN_ACK, 8: ACT_CDOWN_ACK})

    a.label(end)
    a.jmp(EPILOGUE_DIAL)
    return a


def build_combo_dispatcher(ctx: Ctx):
    a = Asm()
    end = a.ulabel("combo_end")
    body = a.ulabel("combo_body")
    if_eq(a, lambda a: a.val(1), MAGIC_PARAM, body)
    a.jmp(BODY_COMBO_FALLBACK)
    a.label(body)

    acts = [
        ACT_TEAM_PREV, ACT_TEAM_NEXT, ACT_TEAM_OK, ACT_ROLE_NEXT, ACT_ROLE_PREV, ACT_ROLE_OK,
        ACT_WARN_ACK, ACT_YEARS_NEXT, ACT_YEARS_PREV, ACT_YEARS_OK, ACT_SAL_RAISE, ACT_SAL_LOWER,
        ACT_SAL_CONFIRM, ACT_BON_RAISE, ACT_BON_LOWER, ACT_BON_BACK, ACT_BON_SIGN,
        ACT_BACK_TEAM, ACT_BACK_ROLE, ACT_CDOWN_ACK,
    ]
    lbl = {c: a.ulabel(f"act_{c}") for c in acts}
    for c in acts:
        if_eq(a, lambda a: a.val(0), c, lbl[c])
    a.jmp_label(end)

    # candidate prev / next / confirm
    a.label(lbl[ACT_TEAM_PREV])
    env_set_int(a, ctx.k["K_CAND"], lambda a: (ctx.g("K_CAND")(a), a.imm(1), a.sub()))
    pw = a.ulabel("cand_prev_ok")
    if_ge(a, ctx.g("K_CAND"), lambda a: a.imm(0), pw)
    env_set_int(a, ctx.k["K_CAND"], lambda a: (ctx.g("K_NCAND")(a), a.imm(1), a.sub()))
    a.label(pw)
    emit_show_team(a, ctx, end)
    a.jmp_label(end)

    a.label(lbl[ACT_TEAM_NEXT])
    env_set_int(a, ctx.k["K_CAND"], lambda a: (ctx.g("K_CAND")(a), a.imm(1), a.add()))
    nw = a.ulabel("cand_next_ok")
    if_lt(a, ctx.g("K_CAND"), ctx.g("K_NCAND"), nw)
    env_set_int(a, ctx.k["K_CAND"], lambda a: a.imm(0))
    a.label(nw)
    emit_show_team(a, ctx, end)
    a.jmp_label(end)

    a.label(lbl[ACT_TEAM_OK])
    emit_sync_cur_cand(a, ctx)
    # v1.1: the team you just collapsed with refuses to reopen talks during cooldown
    not_in_cd = a.ulabel("cool_ok")
    if_eq(a, ctx.g("K_REJT"), 0, not_in_cd)
    if_ne_emit(a, ctx.g("K_REJT"), ctx.g("K_TEAM"), not_in_cd)
    if_eq(a, ctx.g("K_REJD"), 0, not_in_cd)
    emit_cool_remaining(a, ctx)
    if_eq(a, ctx.g("K_CDAY"), 0, not_in_cd)
    emit_show_cooldown(a, ctx, end)
    a.jmp_label(end)
    a.label(not_in_cd)
    fresh = a.ulabel('new_negotiation')
    emit_draft_find_valid(a, ctx)
    env_set_int(a, ctx.k["K_OFF"], ctx.g("K_TMP2"))
    if_eq(a, ctx.g('K_TMP2'), 0, fresh)
    for key, col in [('K_YEARS', COL_OC_YEARS), ('K_ROLE', COL_OC_ROLE)]:
        env_set_int(a, ctx.k[key], lambda x: ji(x, ctx.info, col, ctx.g('K_TMP2')))
    emit_init_negotiation(a, ctx)
    for key, col in [('K_PAT', COL_OC_PATIENCE), ('K_TOFF', COL_OC_WAGE)]:
        env_set_int(a, ctx.k[key], lambda x: ji(x, ctx.info, col, ctx.g('K_TMP2')))
    # Only the team's bid is stored. A lower recomputed ask must not cut that bid.
    ask_ok = a.ulabel("resume_ask_ok")
    if_ge(a, ctx.g("K_PASK"), ctx.g("K_TOFF"), ask_ok)
    env_set_int(a, ctx.k["K_PASK"], ctx.g("K_TOFF"))
    a.label(ask_ok)
    emit_show_salary(a, ctx, end)
    a.jmp_label(end)
    a.label(fresh)
    emit_show_role(a, ctx, end)
    a.jmp_label(end)
    a.label(lbl[ACT_BACK_TEAM])
    emit_show_team(a, ctx, end)
    a.jmp_label(end)
    a.label(lbl[ACT_BACK_ROLE])
    emit_show_role(a, ctx, end)
    a.jmp_label(end)

    # role prev / next / confirm (with power threshold check)
    a.label(lbl[ACT_ROLE_NEXT])
    env_set_int(a, ctx.k["K_ROLE"], lambda a: (ctx.g("K_ROLE")(a), a.imm(1), a.add()))
    rn_ok = a.ulabel("role_next_ok")
    if_lt(a, ctx.g("K_ROLE"), lambda a: a.imm(7), rn_ok)
    env_set_int(a, ctx.k["K_ROLE"], lambda a: a.imm(0))
    a.label(rn_ok)
    emit_show_role(a, ctx, end)
    a.jmp_label(end)

    a.label(lbl[ACT_ROLE_PREV])
    env_set_int(a, ctx.k["K_ROLE"], lambda a: (ctx.g("K_ROLE")(a), a.imm(1), a.sub()))
    rp_ok = a.ulabel("role_prev_ok")
    if_ge(a, ctx.g("K_ROLE"), lambda a: a.imm(0), rp_ok)
    env_set_int(a, ctx.k["K_ROLE"], lambda a: a.imm(6))
    a.label(rp_ok)
    emit_show_role(a, ctx, end)
    a.jmp_label(end)

    a.label(lbl[ACT_ROLE_OK])
    warn_l = a.ulabel("role_warn")
    if_lt(a, ctx.g("K_POW"), lambda a: emit_role_min_power(a, ctx), warn_l)
    emit_show_years(a, ctx, end)
    a.jmp_label(end)
    a.label(warn_l)
    emit_role_warning(a, ctx, end)

    a.label(lbl[ACT_WARN_ACK])
    emit_show_role(a, ctx, end)
    a.jmp_label(end)
    a.label(lbl[ACT_CDOWN_ACK])
    emit_show_team(a, ctx, end)
    a.jmp_label(end)

    # years next / prev / confirm
    a.label(lbl[ACT_YEARS_NEXT])
    env_set_int(a, ctx.k["K_YEARS"], lambda a: (ctx.g("K_YEARS")(a), a.imm(1), a.add()))
    yn_ok = a.ulabel("yr_next_ok")
    if_lt(a, ctx.g("K_YEARS"), lambda a: a.imm(6), yn_ok)
    env_set_int(a, ctx.k["K_YEARS"], lambda a: a.imm(1))
    a.label(yn_ok)
    emit_show_years(a, ctx, end)
    a.jmp_label(end)

    a.label(lbl[ACT_YEARS_PREV])
    env_set_int(a, ctx.k["K_YEARS"], lambda a: (ctx.g("K_YEARS")(a), a.imm(1), a.sub()))
    yp_ok = a.ulabel("yr_prev_ok")
    if_ge(a, ctx.g("K_YEARS"), lambda a: a.imm(1), yp_ok)
    env_set_int(a, ctx.k["K_YEARS"], lambda a: a.imm(5))
    a.label(yp_ok)
    emit_show_years(a, ctx, end)
    a.jmp_label(end)

    a.label(lbl[ACT_YEARS_OK])
    emit_init_negotiation(a, ctx)
    emit_draft_save(a, ctx, "K_TOFF")
    emit_show_salary(a, ctx, end)
    a.jmp_label(end)

    # salary raise +30k
    a.label(lbl[ACT_SAL_RAISE])
    emit_add_env_int(a, ctx, "K_PASK", lambda a: a.imm(30000))
    a30_agree = a.ulabel("a30_agree")
    if_ge(a, ctx.g("K_TOFF"), ctx.g("K_PASK"), a30_agree)
    env_set_int(a, ctx.k["K_TMP"], lambda a: (ctx.g("K_PASK")(a), ctx.g("K_VAL")(a), a.sub()))
    m_high, m_mid, m_done = a.ulabel("m_high"), a.ulabel("m_mid"), a.ulabel("m_done")
    if_ge(a, ctx.g("K_TMP"), lambda a: a.imm(120000), m_high)
    if_ge(a, ctx.g("K_TMP"), lambda a: a.imm(60000), m_mid)
    # mild (<60k over V): +20k team counter capped V, patience -10
    emit_add_env_int(a, ctx, "K_TOFF", lambda a: a.imm(20000))
    clamp_toff_to_val(a, ctx)
    emit_add_env_int(a, ctx, "K_PAT", lambda a: a.imm(-10))
    env_set_int(a, ctx.k["K_MOOD"], lambda a: a.imm(0))
    a.jmp_label(m_done)
    a.label(m_mid)
    emit_add_env_int(a, ctx, "K_PAT", lambda a: a.imm(-15))
    env_set_int(a, ctx.k["K_MOOD"], lambda a: a.imm(1))
    a.jmp_label(m_done)
    a.label(m_high)
    emit_add_env_int(a, ctx, "K_PAT", lambda a: a.imm(-25))
    env_set_int(a, ctx.k["K_MOOD"], lambda a: a.imm(2))
    a.label(m_done)
    col30, keep30 = a.ulabel("col30"), a.ulabel("keep30")
    if_ge(a, lambda a: a.imm(0), ctx.g("K_PAT"), col30)
    a.jmp_label(keep30)
    a.label(col30)
    emit_collapse(a, ctx, end)
    a.label(keep30)
    a.label(a30_agree)
    emit_save_salary_round(a, ctx)
    emit_show_salary(a, ctx, end)
    a.jmp_label(end)

    # salary lower -30k
    a.label(lbl[ACT_SAL_LOWER])
    emit_add_env_int(a, ctx, "K_PASK", lambda a: a.imm(-30000))
    min_ok = a.ulabel("smin_ok")
    if_ge(a, ctx.g("K_PASK"), lambda a: a.imm(20000), min_ok)
    env_set_int(a, ctx.k["K_PASK"], lambda a: a.imm(20000))
    a.label(min_ok)
    ag31 = a.ulabel("sag31")
    if_ge(a, ctx.g("K_TOFF"), ctx.g("K_PASK"), ag31)
    emit_add_env_int(a, ctx, "K_TOFF", lambda a: a.imm(10000))
    clamp_toff_to_val(a, ctx)
    emit_add_env_int(a, ctx, "K_PAT", lambda a: a.imm(5))
    p_ok = a.ulabel("p_cap_ok")
    if_ge(a, lambda a: a.imm(100), ctx.g("K_PAT"), p_ok)
    env_set_int(a, ctx.k["K_PAT"], lambda a: a.imm(100))
    a.label(p_ok)
    env_set_int(a, ctx.k["K_MOOD"], lambda a: a.imm(0))
    a.label(ag31)
    emit_save_salary_round(a, ctx)
    emit_show_salary(a, ctx, end)
    a.jmp_label(end)

    # confirm salary -> lock K_SAL = K_TOFF, align bonus ask to current offer, show bonus step
    a.label(lbl[ACT_SAL_CONFIRM])
    env_set_int(a, ctx.k["K_SAL"], ctx.g("K_TOFF"))
    env_set_int(a, ctx.k["K_BASK"], ctx.g("K_BON"))
    env_set_int(a, ctx.k["K_MOOD"], lambda a: a.imm(0))
    emit_draft_save(a, ctx, "K_TOFF")
    emit_show_bonus(a, ctx, end)
    a.jmp_label(end)

    # bonus raise +50k (cap K_BCAP hidden ceiling)
    a.label(lbl[ACT_BON_RAISE])
    emit_add_env_int(a, ctx, "K_BASK", lambda a: a.imm(50000))
    bag_now = a.ulabel("bag_now")
    if_ge(a, ctx.g("K_BON"), ctx.g("K_BASK"), bag_now)
    env_set_int(a, ctx.k["K_TMP"], lambda a: (ctx.g("K_BASK")(a), ctx.g("K_BCAP")(a), a.sub()))
    bc_high, bc_mid, bc_done = a.ulabel("bch"), a.ulabel("bcm"), a.ulabel("bcd")
    if_ge(a, ctx.g("K_TMP"), lambda a: a.imm(100000), bc_high)
    if_ge(a, ctx.g("K_TMP"), lambda a: a.imm(1), bc_mid)
    # mild: within bonus cap -> team +20k capped cap, patience -5
    emit_add_env_int(a, ctx, "K_BON", lambda a: a.imm(20000))
    clamp_bon_to_cap(a, ctx)
    emit_add_env_int(a, ctx, "K_PAT", lambda a: a.imm(-5))
    env_set_int(a, ctx.k["K_MOOD"], lambda a: a.imm(0))
    a.jmp_label(bc_done)
    a.label(bc_mid)
    emit_add_env_int(a, ctx, "K_PAT", lambda a: a.imm(-15))
    env_set_int(a, ctx.k["K_MOOD"], lambda a: a.imm(1))
    a.jmp_label(bc_done)
    a.label(bc_high)
    emit_add_env_int(a, ctx, "K_PAT", lambda a: a.imm(-25))
    env_set_int(a, ctx.k["K_MOOD"], lambda a: a.imm(2))
    a.label(bc_done)
    bcol, bkeep = a.ulabel("bcol"), a.ulabel("bkeep")
    if_ge(a, lambda a: a.imm(0), ctx.g("K_PAT"), bcol)
    a.jmp_label(bkeep)
    a.label(bcol)
    emit_collapse(a, ctx, end)
    a.label(bkeep)
    a.label(bag_now)
    emit_draft_save(a, ctx, "K_TOFF")
    emit_show_bonus(a, ctx, end)
    a.jmp_label(end)

    # bonus lower -30k (min 0), team +15k toward ask capped cap
    a.label(lbl[ACT_BON_LOWER])
    emit_add_env_int(a, ctx, "K_BASK", lambda a: a.imm(-30000))
    bmin_ok = a.ulabel("bmin_ok")
    if_ge(a, ctx.g("K_BASK"), lambda a: a.imm(0), bmin_ok)
    env_set_int(a, ctx.k["K_BASK"], lambda a: a.imm(0))
    a.label(bmin_ok)
    bag31 = a.ulabel("bag31")
    if_ge(a, ctx.g("K_BON"), ctx.g("K_BASK"), bag31)
    emit_add_env_int(a, ctx, "K_BON", lambda a: a.imm(15000))
    clamp_bon_to_cap(a, ctx)
    emit_add_env_int(a, ctx, "K_PAT", lambda a: a.imm(5))
    bp_cap = a.ulabel("bp_cap_ok")
    if_ge(a, lambda a: a.imm(100), ctx.g("K_PAT"), bp_cap)
    env_set_int(a, ctx.k["K_PAT"], lambda a: a.imm(100))
    a.label(bp_cap)
    env_set_int(a, ctx.k["K_MOOD"], lambda a: a.imm(0))
    a.label(bag31)
    emit_draft_save(a, ctx, "K_TOFF")
    emit_show_bonus(a, ctx, end)
    a.jmp_label(end)

    a.label(lbl[ACT_BON_BACK])
    emit_show_salary(a, ctx, end)
    a.jmp_label(end)

    a.label(lbl[ACT_BON_SIGN])
    emit_sign(a, ctx, end)

    a.label(end)
    a.jmp(EPILOGUE_COMBO)
    return a


def build_full_blocks(ctx: Ctx):
    blocks = {}

    # slot 14 click -> fresh negotiation (resets stale state so never stuck)
    a = Asm()
    env_set_int(a, ctx.k["K_STEP"], lambda a: a.imm(0))
    env_set_int(a, ctx.k["K_TEAM"], lambda a: a.imm(0))
    env_set_int(a, ctx.k["K_OFF"], lambda a: a.imm(0))
    env_set_int(a, ctx.k["K_RIDER"], lambda a: a.elem(2, 0))
    env_set_int(a, ctx.k["K_YEARS"], lambda a: a.imm(2))
    env_set_int(a, ctx.k["K_ROLE"], lambda a: a.imm(4))
    env_set_int(a, ctx.k["K_CAND"], lambda a: a.imm(0))
    env_set_int(a, ctx.k["K_POW"], lambda a: sum_power(a, ctx))
    env_set_int(a, ctx.k["K_DIFF"], lambda a: a.call(EXT_GET_DIFFICULTY, 0))
    env_set_int(a, ctx.k["K_WDEM"], lambda a: (ctx.g("K_RIDER")(a), a.call(EXT_GET_WAGE_DEMAND, 1)))
    env_set_int(a, ctx.k["K_PCAP"], lambda a: (ctx.g("K_RIDER")(a), a.call(EXT_GET_PATIENCE_COUNT, 1)))
    emit_build_candidates(a, ctx)

    end = a.ulabel("start_end")
    # The selected team is part of the key, so resume only after ACT_TEAM_OK.
    if_eq(a, ctx.g('K_NCAND'), 0, end)
    emit_show_team(a, ctx, end)
    a.label(end)
    a.jmp(EPILOGUE_ONCLICK)
    blocks["start"] = a

    # slot 15 layoff -> clean layoff + clear nego state
    a = Asm()
    env_set_int(a, ctx.k["K_STEP"], lambda a: a.imm(0))
    env_set_int(a, ctx.k["K_TEAM"], lambda a: a.imm(0))
    emit_clean_layoff_body(a, ctx)
    a.jmp(EPILOGUE_ONCLICK)
    blocks["layoff"] = a

    # PrepareLoadGame hook at 0x1F9699 (5-byte instruction 48 1b000000 replayed then jmp back)
    a = Asm()
    for name in ("K_STEP", "K_TEAM", "K_CAND", "K_NCAND", "K_RIDER", "K_DIFF", "K_REJT", "K_REJD", "K_CDAY",
                 "K_WDEM", "K_PCAP", "K_OFF"):
        env_set_int(a, ctx.k[name], lambda a: a.imm(0))
    a.raw(bytes.fromhex("481b000000"))
    a.jmp(BODY_LOAD_CONTINUE)
    blocks["on_load"] = a

    blocks["dial"] = build_dial_router(ctx)
    blocks["combo"] = build_combo_dispatcher(ctx)
    return blocks


# --- finalize ---

def assemble_pak(ctx: Ctx, blocks: dict[str, Asm], hook_specs, out_dir: Path,
                 pak_name: str, patch_layoff_slot: bool, extra_meta=None, show_buttons: bool | None = None):
    original = ctx.info.data
    assert hashlib.sha256(original).hexdigest() == EXPECTED_CHK_SHA256
    modified = bytearray(original)
    code = memoryview(modified)[CODE_BASE:CODE_BASE + CODE_LEN]

    if show_buttons is None:
        show_buttons = patch_layoff_slot
    if show_buttons:
        code[0x425D28] = 0x3E
        code[0x426975] = 0x3E
        code[0x4277B3] = 0x3E
        code[0x4279C2] = 0x0F

    bases = {}
    cur = CODE_LEN
    for key in sorted(blocks):
        data = blocks[key].finish(cur)
        bases[key] = cur
        cur += len(data)

    orig_offsets = validate_code(ctx.info.code)
    for off, exp_hex, name in hook_specs:
        check_hook(code, orig_offsets, off, bytes.fromhex(exp_hex))
    if patch_layoff_slot:
        assert 0x4279D2 in orig_offsets and 0x427A32 in orig_offsets
        assert BODY_LOAD_CONTINUE in orig_offsets

    appended = bytearray()
    for key in sorted(blocks):
        appended += blocks[key].finish(bases[key])

    if patch_layoff_slot:
        layoff_addr = bases["layoff"]
        block15 = bytes([0x14]) + struct.pack("<I", layoff_addr)
        p_handler, p_next = 0x4279D2, 0x427A32
        block15 += b"\x01" * (p_next - p_handler - len(block15))
        code[p_handler:p_next] = block15

    for off, _exp, name in hook_specs:
        s = CODE_BASE + off
        modified[s:s + 5] = bytes([0x14]) + struct.pack("<I", bases[name])

    CODE_END = CODE_BASE + CODE_LEN
    out = bytearray(bytes(modified[:CODE_END]) + bytes(appended) + bytes(modified[CODE_END:]))
    delta = len(appended)
    struct.pack_into("<I", out, CHK_FILE_LEN_FIELD, len(out))
    struct.pack_into("<I", out, CODE_PTR_FIELD, CODE_PTR_BASE_ORIG + delta)
    struct.pack_into("<I", out, CODE_LEN_FIELD, CODE_LEN + delta)

    new_code_len = CODE_LEN + delta
    mod_code = bytes(out[CODE_BASE:CODE_BASE + new_code_len])
    insns = len(validate_code(mod_code))

    pat = re.compile(rb"\x4a....\x49......\x0e", re.S)
    orig_starts = {m.start() for m in pat.finditer(ctx.info.code)}
    new_starts = {m.start() for m in pat.finditer(mod_code) if m.start() < CODE_LEN}
    assert new_starts == orig_starts, "function prologue pattern changed"

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "pcm_cxe_chk.modified.bin").write_bytes(bytes(out))
    cxe = wrap_cxe(bytes(out), 9)
    pak_path = out_dir / pak_name
    pak_sha = build_pak(pak_path, {"PCM/Content/Scripts/PCM.cxe": cxe})
    assert read_overlay(pak_path)["PCM/Content/Scripts/PCM.cxe"] == cxe
    meta = {
        "pak_name": pak_name,
        "pak_sha256": pak_sha,
        "appended_bytes": delta,
        "bases": {k: hex(v) for k, v in bases.items()},
        "original_chk_sha256": EXPECTED_CHK_SHA256,
        "modified_chk_sha256": hashlib.sha256(bytes(out)).hexdigest(),
        "supported_steam_buildid": SUPPORTED_STEAM_BUILDID,
        "insns": insns,
    }
    if extra_meta:
        meta.update(extra_meta)
    (out_dir / "manifest.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(meta, indent=2, ensure_ascii=False))
    return meta


def make_context(info: ChkInfo) -> Ctx:
    pool = info.clean_env_pool(80)
    space_sid = next(i for i in range(info.str_count) if info.get_string(i) == " ")
    base_names = [
        "K_STEP", "K_RIDER", "K_CAND", "K_NCAND", "K_TEAM", "K_INT", "K_BUDG",
        "K_ROLE", "K_YEARS", "K_POW", "K_VAL", "K_PASK", "K_TOFF", "K_PAT",
        "K_MOOD", "K_BON", "K_BASK", "K_BCAP", "K_SAL", "K_TOUCHMS", "K_LASTACT",
        "K_LASTACTMS", "K_LOOPK", "K_TMP", "K_CURT", "K_TMP2", "K_CKEY",
        "K_DIFF", "K_REJT", "K_REJD", "K_CDAY",
    ]
    keys = {name: pool[i] for i, name in enumerate(base_names)}
    off0 = len(base_names)
    for i in range(MAX_CANDS):
        keys[f"K_TID{i}"] = pool[off0 + i]
        keys[f"K_TIN{i}"] = pool[off0 + MAX_CANDS + i]
    bonus_const_sid = pool[70]
    keys["K_WDEM"] = pool[63]
    keys["K_PCAP"] = pool[64]
    keys["K_OFF"] = pool[65]
    keys["K_ROWS"] = pool[66]
    slots = [*keys.values(), space_sid, bonus_const_sid]
    if len({info.get_string(s).casefold() for s in slots}) != len(slots):
        raise ValueError("Negotiation environment keys and string literals must be distinct")
    return Ctx(info, keys, space_sid, bonus_const_sid)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chk", type=Path, default=Path(__file__).resolve().parents[1] / "build" / "pcm_cxe_chk.bin")
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--diag", action="store_true")
    args = ap.parse_args()

    raw = args.chk.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == EXPECTED_CHK_SHA256
    info = ChkInfo(raw)
    ctx = make_context(info)
    out_dir = args.out or (Path(__file__).resolve().parents[1] / "build" / "nego-dist")
    if args.diag:
        blocks = build_diag(ctx)
        assemble_pak(ctx, blocks, [(0x427CA4, "4899010000", "start")],
                     out_dir / "diag", "PCM26Nego_P.pak", False, show_buttons=True)
    else:
        blocks = build_full_blocks(ctx)
        hooks = [
            (0x427CA4, "4899010000", "start"),
            (0x427E24, "48b3010000", "dial"),
            (0x4278FE, "486b010000", "combo"),
            (0x1F9699, "481b000000", "on_load"),
        ]
        assemble_pak(ctx, blocks, hooks, out_dir, "PCM26Nego_P.pak", True, extra_meta={
            "version": VERSION,
            "mod_name": "PCM26 个人模式原生解约与合同谈判",
            "role_idlocs": ROLE_IDLOCS,
            "role_min_power": ROLE_MIN_POWER,
            "max_candidates": MAX_CANDS,
        })


if __name__ == "__main__":
    main()
