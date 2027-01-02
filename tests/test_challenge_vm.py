"""Multi-dimensional tests: execute the emitted VM block against a mock DB.

Dimension matrix:
  D1 build integrity / stack (tests/test_challenge_mod.py)
  D2 bytecode semantic execution (this file): run the appended block on a mock DB
     built from deterministic season rows and assert settlement outcomes.
  D3 config dimension: tier combinations via load_config edge cases.
  D4 truth reconciliation: truth computed from the rows must equal interpreter output.
  D5 runtime E2E (manual/游戏内, recorded per minor version).
"""
from __future__ import annotations

import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CMOD = ROOT / "challenge-mod"
TOOLS = ROOT / "tools"
for p in (str(CMOD), str(TOOLS)):
    if p not in sys.path:
        sys.path.insert(0, p)

import vm_asm  # noqa: E402
from vm_asm import CODE_BASE, VM_LEN, decode_linear, read_overlay, unwrap_cxe  # noqa: E402
import build_challenge_mod as bcm  # noqa: E402

CHK_PATH = ROOT / "build" / "pcm_cxe_chk.bin"


def season_db():
    """A fresh season with sparse IDs, another team and results on the tier boundaries."""
    db = load_mock_db(None)
    db["GAM_user"]["rows"] = [{"IDuser": 1, "fkIDteam_duplicate": 16}]
    db["DYN_team"]["rows"] = [{"IDteam": 16, "value_i_budget": 5_000_000}]
    db["DYN_ranking"]["rows"] = [
        {"IDranking": 31, "fkIDitem_type": 3, "fkIDitem": 16,
         "fkIDranking_type": 6, "value_i_points": 1310, "value_i_rank": 1},
    ]
    # 5 stage wins, 15 GC leads and 20 podiums. Exclude the other team's win.
    for i in range(21):
        db["DYN_result_season_team"]["rows"].append({
            "IDresult_season_team": 100 + i, "fkIDteam": 16 if i < 20 else 7,
            "fkIDstage": i + 1, "gene_i_rank_stage": 1 if i < 5 or i == 20 else 3,
            "gene_i_rank_race": 1 if i < 15 else 2,
        })
    for i, stage_rank in enumerate((1, 1, 2, 3, 3, 4, 1)):
        db["DYN_result_season"]["rows"].append({
            "IDresult_season": 200 + i, "fkIDresult_season_team": 100 + i if i < 6 else 120,
            "gene_i_rank_stage_time": stage_rank, "gene_i_rank_race_time": 1 if i == 0 else 2,
        })
    db["GAM_procyclist_data"]["idcol"] = None  # MockVM allocates one-based keys.
    return db


def load_mock_db(path: Path | None) -> dict:
    """Mock DB via the proven season_challenge.load_cols reader."""
    from season_challenge import load_cols
    from cdb import read_cdb, parse_block, walk
    db: dict[str, dict] = {
        "GAM_user": {"idcol": "IDuser", "rows": []},
        "DYN_team": {"idcol": "IDteam", "rows": []},
        "DYN_ranking": {"idcol": "IDranking", "rows": []},
        "DYN_result_season_team": {"idcol": "IDresult_season_team", "rows": []},
        "DYN_result_season": {"idcol": "IDresult_season", "rows": []},
        "GAM_procyclist_data": {"idcol": "IDprocyclist_data", "rows": []},
        "DYN_news": {"idcol": None, "rows": []},
        "DYN_news_tag": {"idcol": None, "rows": []},
    }
    if path is not None and path.exists():
        data = read_cdb(str(path))
        root = parse_block(data, 0)
        for tname in ("GAM_user", "DYN_team", "DYN_ranking", "DYN_result_season_team",
                      "DYN_result_season", "GAM_procyclist_data"):
            cols = load_cols(data, tname)
            n = len(cols.get([c for c in cols if c.startswith("ID")][0], []))
            idc = [c for c in cols if c.startswith("ID")][0]
            for i in range(n):
                if cols[idc][i] == 0xCCCCCCCC:
                    break
                db[tname]["rows"].append({c: cols[c][i] for c in cols})
    return db


TABLE_OF_COL = {
    0x4108: "GAM_user", 0x2C36: "DYN_team",
    0x2301: "DYN_ranking", 0x2302: "DYN_ranking", 0x2303: "DYN_ranking",
    0x2304: "DYN_ranking", 0x2306: "DYN_ranking",
    0x10205: "DYN_result_season_team", 0x10206: "DYN_result_season_team",
    0x10201: "DYN_result_season_team", 0x10203: "DYN_result_season_team",
    0xF001: "DYN_result_season", 0xF002: "DYN_result_season", 0xF005: "DYN_result_season",
    0xF006: "DYN_result_season", 0xF008: "DYN_result_season", 0xF009: "DYN_result_season",
    0xF007: "DYN_result_season", 0xF00E: "DYN_result_season", 0xF010: "DYN_result_season",
    0xF012: "DYN_result_season", 0xF017: "DYN_result_season",
    0xCB01: "GAM_procyclist_data", 0xCB02: "GAM_procyclist_data",
    0x170B: "DYN_news", 0x170C: "DYN_news", 0x1703: "DYN_news", 0x1705: "DYN_news",
    0x1801: "DYN_news_tag", 0x1802: "DYN_news_tag", 0x1803: "DYN_news_tag", 0x1804: "DYN_news_tag",
}
TABLE_ID_OF = {0x17FF: "DYN_news", 0x18FF: "DYN_news_tag", 0xCBFF: "GAM_procyclist_data"}
COL_NAME = {
    0x4108: "fkIDteam_duplicate", 0x2C36: "value_i_budget",
    0x2301: "fkIDitem_type", 0x2302: "fkIDitem", 0x2303: "value_i_points",
    0x2304: "value_i_rank", 0x2306: "fkIDranking_type",
    0x10205: "fkIDteam", 0x10206: "fkIDstage", 0x10201: "gene_i_rank_stage",
    0x10203: "gene_i_rank_race",
    0xF001: "fkIDstage", 0xF002: "fkIDcyclist", 0xF005: "gene_i_rank_stage_time",
    0xF006: "gene_i_rank_race_time", 0xF008: "gene_i_rank_stage_mountain",
    0xF009: "gene_i_rank_stage_young", 0xF007: "gene_i_rank_stage_points",
    0xF00E: "gene_i_rank_race_points", 0xF010: "gene_i_rank_race_mountain",
    0xF012: "gene_i_rank_race_young", 0xF017: "fkIDresult_season_team",
    0xCB01: "CONSTANT", 0xCB02: "value",
    0x170B: "gene_strID_formatedObject", 0x170C: "gene_strID_formated_string",
    0x1703: "fkIDnews_type", 0x1705: "gene_i_date",
    0x1801: "fkIDnews", 0x1802: "name", 0x1803: "value", 0x1804: "bit",
}


class MockVM:
    """Executes the appended block with a mocked EXT surface."""

    def __init__(self, chk: bytes, entry: int, db: dict, info: vm_asm.ChkInfo, month=1, year=2026):
        self.code = chk[CODE_BASE:]  # offsets are CODE_BASE-relative
        self.entry = entry
        self.db = db
        self.info = info
        self.month = month
        self.year = year
        self.env: dict[str, str] = {}
        self.stack: list = []
        self.frames = [0] * 16
        self.join_col = 0
        self.join_table = None
        self.synced = 0
        self.glob_rt = {}
        for g in range(info.global_count):
            t, v = info.global_slot(g)
            self.glob_rt[g] = v if t == 2 else None
        self.glob_rt[vm_asm.GLOB_DB] = "DB"
        self.glob_rt[vm_asm.GLOB_ONE] = 1
        self.glob_rt[vm_asm.GLOB_ZERO] = 0

    # -- DB helpers ------------------------------------------------------
    def _rows(self, tname):
        return self.db[tname]["rows"]

    def _rowid(self, tname, idx):
        idcol = self.db[tname]["idcol"]
        if idcol:
            return self._rows(tname)[idx].get(idcol, idx + 1)
        return idx + 1

    def _find_row_index(self, tname, col, key):
        for i, r in enumerate(self._rows(tname)):
            if r.get(col) == key:
                return i
        return -1

    # -- execution -------------------------------------------------------
    def run(self, max_steps: int = 2_000_000, *, stop_at: int = bcm.HOOK_CONTINUE) -> None:
        off = self.entry
        steps = 0
        while steps < max_steps:
            steps += 1
            op = self.code[off]
            ln = VM_LEN[op]
            b = self.code[off:off + ln]
            u32 = struct.unpack_from("<I", b, 1)[0] if ln >= 5 else 0
            nxt = off + ln
            if op == 0x01:
                self.stack.pop()
            elif op == 0x02:
                ref = b[6]
                if ref == 0:
                    v = self.glob_rt.get(u32)
                    self.stack.append(0 if v is None else v)
                else:
                    self.stack.append(self.frames[u32 & 0xF])
            elif op in (0x03,):
                self.stack.append(self.frames[u32 & 0xF])
            elif op == 0x04:
                # ASSUMPTION: const >= 2^31 is interpreted as signed int32 (the
                # penalty write relies on this; real-VM signedness unverified).
                self.stack.append(u32 - (1 << 32) if u32 >= (1 << 31) else u32)
            elif op == 0x05:
                self.stack.append(self.info.get_string(u32))
            elif op == 0x0B:
                self.stack.append(self.frames[u32 & 0xF])
            elif op == 0x17:
                self.frames[u32 & 0xF] = self.stack.pop()
            elif op == 0x1D:  # cat
                r = self.stack.pop(); l = self.stack.pop()
                self.stack.append(str(l) + str(r))
            elif op == 0x1E:  # add
                r = self.stack.pop(); l = self.stack.pop()
                self.stack.append(int(l) + int(r))
            elif op == 0x20:  # sub
                r = self.stack.pop(); l = self.stack.pop()
                self.stack.append(int(l) - int(r))
            elif op == 0x27 and self.code[nxt] == 0x1B:  # Asm.elem: index + dereference
                idx = self.stack.pop()
                self.stack.append(self.stack.pop()[idx])
                nxt += 1
            elif op == 0x2A:  # eq: pop2 -> bool
                r = self.stack.pop(); l = self.stack.pop()
                self.stack.append(1 if l == r else 0)
            elif op == 0x36:  # ge: pop2 -> bool
                r = self.stack.pop(); l = self.stack.pop()
                self.stack.append(1 if int(l) >= int(r) else 0)
            elif op == 0x14:
                nxt = struct.unpack_from("<I", b, 1)[0]
            elif op == 0x15:  # jfalse
                t = struct.unpack_from("<I", b, 1)[0]
                if not self.stack.pop():
                    nxt = t
            elif op == 0x16:  # jtrue
                t = struct.unpack_from("<I", b, 1)[0]
                if self.stack.pop():
                    nxt = t
            elif op in (0x0D, 0x0F):
                argc = struct.unpack_from("<H", b, 5)[0]
                args = self.stack[-argc:] if argc else []
                if argc:
                    del self.stack[-argc:]
                ret = self._ext(u32, args) if op == 0x0F else self._icall(u32, args)
                if ret is not None:
                    self.stack.append(ret)
            elif op in (0x48, 0x4A, 0x4B):
                pass
            else:
                raise AssertionError(f"unsupported opcode {op:#x} at {off:#x}")
            if op == 0x14 and nxt == stop_at:
                return  # tail jump back into the game function
            off = nxt
        raise AssertionError(f"VM exceeded {max_steps} steps at {off:#x}")

    def _icall(self, target: int, args: list):
        raise AssertionError(f"unmocked internal call {target:#x}")

    def _ext(self, ext: int, a: list):
        if ext == 218:      # Join(db, col)
            col = a[1]
            self.join_col = COL_NAME.get(col, col)
            self.join_table = TABLE_OF_COL.get(col)
            assert self.join_table, f"join col {col:#x} unmapped"
            return 1
        if ext == 221:      # GetNumRows
            return len(self._rows(self.join_table))
        if ext == 235:      # I_Find(db, ref, value)
            i = self._find_row_index(self.join_table, self.join_col, a[2])
            return self._rowid(self.join_table, i) if i >= 0 else -1
        if ext == 236:      # SZ_Find
            i = self._find_row_index(self.join_table, self.join_col, a[2])
            return self._rowid(self.join_table, i) if i >= 0 else -1
        if ext == 239:      # I_Get(db, ref, key)
            tname = self.join_table
            rows = self._rows(tname)
            if a[1] == 0:   # index
                return rows[a[2]].get(self.join_col, 0) if 0 <= a[2] < len(rows) else 0
            idx = self._find_row_index(tname, self.db[tname]["idcol"], a[2]) \
                if self.db[tname]["idcol"] else a[2] - 1
            return rows[idx].get(self.join_col, 0) if 0 <= idx < len(rows) else 0
        if ext in (246, 248):  # I_Set / SZ_Set(db, ref, key, value)
            tname = self.join_table
            rows = self._rows(tname)
            if self.db[tname]["idcol"]:
                idx = self._find_row_index(tname, self.db[tname]["idcol"], a[2])
            else:
                idx = a[2] - 1
            assert 0 <= idx < len(rows), f"{tname}: row {a[2]} missing"
            rows[idx][self.join_col] = a[3]
            return 1
        if ext == 50:       # itoa
            return str(int(a[0]))
        if ext == 52:       # atoi
            return int(str(a[0]).strip() or "0")
        if ext == 519:      # SetEnv
            self.env[a[0]] = a[1]
            return 1
        if ext == 520:      # GetEnv
            return self.env.get(a[0], "")
        if ext == 1234:
            return self.year * 10000 + self.month * 100 + 1
        if ext == 1235:
            return self.year
        if ext == 1236:
            return self.month
        if ext == 205:      # AddRow(db, table_id, 1)
            tname = TABLE_ID_OF[a[1]]
            self.db[tname]["rows"].append({})
            return len(self._rows(tname))
        if ext == 177:      # DBSync
            self.synced += 1
            return 1
        raise AssertionError(f"unmocked ext {ext}")


def build_and_unwrap(cfg: dict):
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        out_dir = Path(td)
        raw = CHK_PATH.read_bytes()
        ctx = bcm.make_context(vm_asm.ChkInfo(raw), bcm.load_config(cfg))
        meta = bcm.assemble_pak(ctx, out_dir)
        pak = out_dir / meta["pak_name"]
        chk = unwrap_cxe(read_overlay(pak)["PCM/Content/Scripts/PCM.cxe"])
    return chk, ctx, meta


def news_text(db: dict) -> str:
    """Reconstruct the CUSTOMNEWS body written by the block."""
    tags = db["DYN_news_tag"]["rows"]
    return "\n".join(str(r.get("value", "")) for r in tags if r.get("name") == "CUSTOMNEWS")


@unittest.skipUnless(CHK_PATH.exists(), "needs local pcm_cxe_chk.bin")
class TestVMSemantics(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.chk, cls.ctx, cls.meta = build_and_unwrap(bcm.DEFAULT_CONFIG)
        cls.info2 = vm_asm.ChkInfo(cls.chk)

    def _run(self, db, month=12):
        entry = int(self.meta["hook"]["block"], 16)
        vm = MockVM(self.chk, entry, db, self.info2, month=month, year=2026)
        vm.run()
        return vm

    def _budget(self, db, team=16):
        for r in db["DYN_team"]["rows"]:
            if r.get("IDteam") == team:
                return r.get("value_i_budget")
        return None

    def _sentinel_year(self, db):
        key = self.info2.get_string(self.ctx.s["sentinel"])
        for r in db["GAM_procyclist_data"]["rows"]:
            if r.get("CONSTANT") == key:
                return r.get("value")
        return None

    def test_s1_wrong_month_noop(self):
        db = season_db()
        before = self._budget(db)
        vm = self._run(db, month=1)
        self.assertEqual(self._budget(db), before)
        self.assertEqual(db["DYN_news"]["rows"], [])
        self.assertEqual(db["DYN_news_tag"]["rows"], [])

    def test_s2_full_settlement_matches_truth(self):
        db = season_db()
        team_rows = [r for r in db["DYN_result_season_team"]["rows"] if r["fkIDteam"] == 16]
        truth_wins = sum(1 for r in team_rows if r["gene_i_rank_stage"] == 1)
        truth_leads = sum(1 for r in team_rows if r["gene_i_rank_race"] == 1)
        truth_pods = sum(1 for r in team_rows if 1 <= r["gene_i_rank_stage"] <= 3)
        # truth for the default pool (tiers in DEFAULT_CONFIG)
        tiers = {ch["id"]: ch["tiers"] for ch in bcm.load_config(None)["challenges"]}
        before = self._budget(db)
        vals = {"budget": before, "points": 1310, "rank": 1,
                "wins": truth_wins, "leads": truth_leads, "pods": truth_pods}
        expected = 0
        for cid, tl in tiers.items():
            for t in tl:
                if cid in ("rank",):
                    if 1 <= vals[cid] <= t["target"]:
                        expected += t["reward"]
                elif vals[cid] >= t["target"]:
                    expected += t["reward"]
        vm = self._run(db, month=12)
        self.assertEqual(self._budget(db) - before, expected)
        self.assertEqual(self._sentinel_year(db), 2026)
        text = news_text(db)
        self.assertIn("赛季挑战结算", text)
        self.assertIn(f"赛段胜 5:{truth_wins}", text)
        self.assertIn(f"总成绩领骑 15:{truth_leads}", text)
        self.assertIn(f"赛段前三 20:{truth_pods}", text)
        self.assertEqual(vm.synced, 1)

    def test_s3_sentinel_blocks_reentry(self):
        db = season_db()
        self._run(db, month=12)
        before = self._budget(db)
        nnews = len(db["DYN_news"]["rows"])
        self._run(db, month=12)
        self.assertEqual(self._budget(db), before)
        self.assertEqual(len(db["DYN_news"]["rows"]), nnews)

    def test_s4_all_fail_penalty_and_floor(self):
        db = season_db()
        for r in db["DYN_team"]["rows"]:
            r["value_i_budget"] = 1000
        for r in db["DYN_ranking"]["rows"]:
            if r.get("fkIDranking_type") == 6:
                r["value_i_rank"] = 99
                r["value_i_points"] = 0
        db["DYN_result_season_team"]["rows"] = []
        before = self._budget(db)
        self._run(db, month=12)
        # everything failed -> -penalty, floor clamps budget to 0
        self.assertEqual(self._budget(db), 0)
        text = news_text(db)
        self.assertIn(str(-bcm.DEFAULT_CONFIG["penalty"]), text.replace(",", ""))

    def test_s5_missing_ranking_row_degrades(self):
        db = season_db()
        db["DYN_ranking"]["rows"] = []
        before = self._budget(db)
        self._run(db, month=12)
        # rank/points challenges fail, budget+results still settle
        self.assertGreater(self._budget(db), before)



    def test_s6_rider_pool_matches_truth(self):
        import copy
        cfg = copy.deepcopy(bcm.DEFAULT_CONFIG)
        cfg["challenges"] = [
            {"id": "rw", "type": "rider_stage_wins_ge",
             "tiers": [{"target": 2, "reward": 500000}], "label": "车手赛段胜:"},
            {"id": "rp", "type": "rider_stage_podiums_ge",
             "tiers": [{"target": 5, "reward": 300000}], "label": "车手登台:"},
            {"id": "gl", "type": "gc_leader_days_ge",
             "tiers": [{"target": 1, "reward": 400000}], "label": "总成绩黄衫:"},
        ]
        chk, ctx, meta = build_and_unwrap(cfg)
        info2 = vm_asm.ChkInfo(chk)
        db = season_db()
        # truth from the fixture: rider rows whose team-results row belongs to team 16
        teammap = {r["IDresult_season_team"]: r["fkIDteam"]
                   for r in db["DYN_result_season_team"]["rows"]}
        rw = rp = gl = 0
        for r in db["DYN_result_season"]["rows"]:
            if teammap.get(r.get("fkIDresult_season_team")) != 16:
                continue
            s, rc = r.get("gene_i_rank_stage_time"), r.get("gene_i_rank_race_time")
            if s == 1:
                rw += 1
            if 1 <= s <= 3:
                rp += 1
            if rc == 1:
                gl += 1
        before = self._budget(db)
        entry = int(meta["hook"]["block"], 16)
        vm = MockVM(chk, entry, db, info2, month=12, year=2026)
        vm.run()
        names = {n: info2.get_string(sid) for n, sid in ctx.k.items()}
        self.assertEqual(int(vm.env[names["K_WINS_R"]]), rw)
        self.assertEqual(int(vm.env[names["K_PODS_R"]]), rp)
        self.assertEqual(int(vm.env[names["K_GLDS"]]), gl)
        text = news_text(db)
        self.assertIn(f"车手赛段胜 2:{rw}", text)
        self.assertIn(f"总成绩黄衫 1:{gl}", text)
        expected = (500000 if rw >= 2 else 0) + (300000 if rp >= 5 else 0) + (400000 if gl >= 1 else 0)
        self.assertEqual(self._budget(db) - before, expected)

if __name__ == "__main__":
    unittest.main()
