"""Shared, stack-neutral VM writes. Modules supply their own allocated SIDs.

Each value emitter pushes exactly one value. Only budget_set and db_sync
flush writes, so a caller can group the news and sentinel of a single event.
"""
from __future__ import annotations

from collections.abc import Callable

# Build 27476508: supermod/vm_asm.py owns EXT indices and global slots.
# cjoin/ji/si_col/sz_col resolve column globals and use row-key addressing.
from .vm_asm import (
    Asm, ChkInfo, EXT_DATE_YMD_CURRENT_DATE, EXT_DB_ADD_ROW, EXT_DB_SYNC,
    EXT_JOIN_SZ_FIND, GLOB_DB, GLOB_ONE, cjoin, env_get_int, env_set_int,
    if_eq, if_ge, if_ne, ji, si_col, sz_col,
)

Emit = Callable[[Asm], object]

# challenge-mod/build_challenge_mod.py: emit_news, emit_news_progress;
# nego-mod/build_nego_mod.py: emit_news. Sender (0x1704) is not writable.
T_NEWS = 0x17FF
COL_N_TITLE, COL_N_BODY, COL_N_TYPE, COL_N_DATE = 0x170B, 0x170C, 0x1703, 0x1705
T_NEWS_TAG = 0x18FF
COL_T_NEWS, COL_T_NAME, COL_T_VALUE, COL_T_BIT = 0x1801, 0x1802, 0x1803, 0x1804

# challenge: emit_find_str_row / build_on_dashboard; nego: emit_sign.
T_PROC_DATA = 0xCBFF  # GAM_procyclist_data
COL_PD_CONST, COL_PD_VALUE = 0xCB01, 0xCB02
COL_TEAM_BUDGET = 0x2C36  # DYN_team.value_i_budget


def _new_row(a: Asm, table: int, key_sid: int | None) -> Emit:
    """Store AddRow's result and return an emitter that reloads it."""
    def add(x):
        x.glob(GLOB_DB)
        x.imm(table)
        x.glob(GLOB_ONE)
        x.call(EXT_DB_ADD_ROW, 3)

    if key_sid is None:
        add(a)
        a.store(1)
        return lambda x: x.val(1)
    env_set_int(a, key_sid, add)
    return lambda x: env_get_int(x, key_sid)


def news_row(a: Asm, info: ChkInfo, key_sid: int, title_emit: Emit, body_emit: Emit,
             news_type: int = 6):
    """Create an inbox row; title and body are integer localization IDs."""
    row = _new_row(a, T_NEWS, key_sid)
    si_col(a, info, COL_N_TITLE, row, title_emit)
    si_col(a, info, COL_N_BODY, row, body_emit)
    si_col(a, info, COL_N_TYPE, row, lambda x: x.imm(news_type))
    si_col(a, info, COL_N_DATE, row, lambda x: x.call(EXT_DATE_YMD_CURRENT_DATE, 0))


def news_tag(a: Asm, info: ChkInfo, row_emit: Emit, name_sid: int, value_emit: Emit,
             bit: int = 0, *, tag_sid: int | None = None):
    """Attach a string tag. Reserve frame[1] as in nego, or supply an env scratch SID."""
    tag = _new_row(a, T_NEWS_TAG, tag_sid)
    si_col(a, info, COL_T_NEWS, tag, row_emit)
    sz_col(a, info, COL_T_NAME, tag, lambda x: x.string(name_sid))
    sz_col(a, info, COL_T_VALUE, tag, value_emit)
    si_col(a, info, COL_T_BIT, tag, lambda x: x.imm(bit))


def sentinel_find(a: Asm, info: ChkInfo, key_sid: int, const_sid: int, row_sid: int):
    """Find CONSTANT; normalize misses to 0 in scratch key_sid and persistent row_sid.

    Uses frame[0] like challenge's emit_find_str_row. No DB write on a read.
    """
    cjoin(a, info, COL_PD_CONST)
    a.glob(GLOB_ONE)
    a.string(const_sid)
    a.call(EXT_JOIN_SZ_FIND, 3)
    a.store(0)
    found = a.ulabel('sent_found')
    if_ge(a, lambda x: x.val(0), lambda x: x.imm(1), found)
    a.imm(0)
    a.store(0)
    a.label(found)
    env_set_int(a, key_sid, lambda x: x.val(0))
    if row_sid != key_sid:
        env_set_int(a, row_sid, lambda x: env_get_int(x, key_sid))


def sentinel_skip_current(a: Asm, info: ChkInfo, row_sid: int, year_emit: Emit, target: str):
    """Branch only if a previous lookup found a row for this year."""
    missing = a.ulabel('sent_missing')
    row = lambda x: env_get_int(x, row_sid)
    if_eq(a, row, 0, missing)
    ji(a, info, COL_PD_VALUE, row)
    year_emit(a)
    a.eq0()
    a.jtrue(target)
    a.label(missing)


def sentinel_write(a: Asm, info: ChkInfo, const_sid: int, year_emit: Emit, row_sid: int):
    """Reuse sentinel_find's row, creating and naming it only on a miss."""
    have_row = a.ulabel('sent_exists')
    row = lambda x: env_get_int(x, row_sid)
    if_ne(a, row, 0, have_row)
    _new_row(a, T_PROC_DATA, row_sid)
    sz_col(a, info, COL_PD_CONST, row, lambda x: x.string(const_sid))
    a.label(have_row)
    si_col(a, info, COL_PD_VALUE, row, year_emit)


def db_sync(a: Asm):
    a.glob(GLOB_DB)
    a.call(EXT_DB_SYNC, 1)
    a.pop()


def budget_set(a: Asm, info: ChkInfo, team_emit: Emit, amount_emit: Emit, *,
               before_sync: Emit | None = None):
    """Write the final amount and sync once, after any stack-neutral companion writes."""
    si_col(a, info, COL_TEAM_BUDGET, team_emit, amount_emit)
    if before_sync is not None:
        before_sync(a)
    db_sync(a)
